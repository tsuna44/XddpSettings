"""
xddp_gate_snapshot.py — Human Review Gate の CHANGED 機械判定（snapshot / diff）

CR フォルダ全体（{CR_PATH} 配下一括）のファイル群について mtime + SHA-256 のスナップショットを
取得し（snapshot）、レビュー完了後に再計算したハッシュとの差分（diff）により、人がファイルを
直接編集したかどうかを機械的に判定する。git 非依存（成果物が git 管理外のワークスペースでも
動作させるため）。差分判定は SHA-256 の一致/不一致で行う（mtime のみだと touch で誤検出するため）。

Usage:
  python3 xddp_gate_snapshot.py snapshot --root CR_PATH --out OUT_JSON [--step STEP --label LABEL] [--resume true|false] [--extra-file FILE]...
  python3 xddp_gate_snapshot.py diff --snapshot OUT_JSON [--step STEP --label LABEL] [--only DIR]

snapshot の --step・--label は、どの工程のどのゲートのものかを残す。
再開できる工程（xddp_progress.RESUMABLE_STEPS）では、同じ工程・同じゲートのスナップショットがある間は、ゲートが開いたままとみなし、
取り直さずに残す（{"kept": true}。取り直すと、待っている間の人の直しが「変更なし」になる）。ゲートを抜けた・作り直す・工程が
終わったときに、xddp_resume.py が消す。
--resume true（止まっていたゲートの続き）で、残せるスナップショットが無いときは、何も書かない
（{"kept": false, "reason": "no-matching-snapshot"}。後の diff が changed: true を返す）。
diff に --step・--label を渡すと、スナップショットが無い・読めない・別のゲートのものであるときに、エラーにせず
{"changed": true, "reason": "no-matching-snapshot"} を返す（止まっていたゲートの再開用。安全側に倒す）。
--only は、CR フォルダからの相対パスか絶対パスのフォルダの中だけを比べる。
OS・Office が作るファイル（`.DS_Store`・`~$` で始まるもの）と、制御ファイル（レビューブリーフ・人レビューの案内・ベースライン・
再開の記録・progress.md・計測のファイル）は比べない。

Output: 成功時は stdout に JSON 1オブジェクト（{"ok": true, ...}）。
        失敗時は exit code 非0 + stderr にメッセージ。
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import xddp_progress  # noqa: E402


def _err(msg: str) -> None:
    print(msg, file=sys.stderr)
    sys.exit(1)


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _is_control_file(path: Path, root: Path) -> bool:
    if path.parent != root:
        return False
    name = path.name
    if name in (".review-brief.md", "review-request.md", "progress.md", "metrics.jsonl"):
        return True
    if name.startswith((".phase-baseline-", ".phase-metrics-")) and name.endswith(".json"):
        return True
    if name.startswith(".step-resume-"):
        return True
    return False


def _is_os_file(name: str) -> bool:
    return name == ".DS_Store" or name.startswith("~$")


def _scan(root: Path, exclude_abs: set) -> dict:
    files = {}
    for p in sorted(root.rglob("*")):
        if p.is_dir():
            continue
        if p.resolve() in exclude_abs:
            continue
        if _is_control_file(p, root) or _is_os_file(p.name):
            continue
        rel = p.relative_to(root).as_posix()
        files[rel] = {"mtime": p.stat().st_mtime, "sha256": _sha256(p)}
    return files


def cmd_snapshot(args) -> None:
    root = Path(args.root)
    if not root.exists():
        _err(f"root ディレクトリが見つかりません: {root}")
    out_path = Path(args.out)
    if args.step in xddp_progress.RESUMABLE_STEPS:
        kept = _load_matching(out_path, args.step, args.label) is not None
        if kept or args.resume == "true":
            print(json.dumps({"ok": True, "kept": kept, "out": str(out_path),
                              **({} if kept else {"reason": "no-matching-snapshot"})}, ensure_ascii=False))
            return
    exclude_abs = {out_path.resolve()}
    files = _scan(root, exclude_abs)
    extra_files = list(args.extra_file or [])
    for ef in extra_files:
        ef_path = Path(ef)
        if not ef_path.exists():
            _err(f"extra-file が見つかりません: {ef}")
        files[f"extra:{ef}"] = {"mtime": ef_path.stat().st_mtime, "sha256": _sha256(ef_path)}
    snapshot = {"root": str(root.resolve()), "step": args.step, "label": args.label,
                "extra_files": extra_files, "files": files}
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(snapshot, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(json.dumps({"ok": True, "file_count": len(files), "out": str(out_path)}, ensure_ascii=False))


def _load_matching(snap_path: Path, step, label):
    """step・label が同じスナップショット。無い・読めない・違えば None。"""
    try:
        snapshot = json.loads(snap_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(snapshot, dict) or (snapshot.get("step"), snapshot.get("label")) != (step, label):
        return None
    return snapshot


def _only_prefix(root: Path, only: str) -> str:
    p = Path(only)
    if p.is_absolute():
        try:
            p = p.resolve().relative_to(root.resolve())
        except ValueError:
            _err(f"--only は CR フォルダの中のフォルダを指定してください: {only}")
    return p.as_posix().rstrip("/") + "/"


def cmd_diff(args) -> None:
    snap_path = Path(args.snapshot)
    if args.step is not None or args.label is not None:
        snapshot = _load_matching(snap_path, args.step, args.label)
        if snapshot is None:
            print(json.dumps({"ok": True, "changed": True, "changed_files": [],
                              "reason": "no-matching-snapshot"}, ensure_ascii=False))
            return
    else:
        if not snap_path.exists():
            _err(f"スナップショットファイルが見つかりません: {snap_path}")
        snapshot = json.loads(snap_path.read_text(encoding="utf-8"))
    root = Path(snapshot["root"])
    if not root.exists():
        _err(f"root ディレクトリが見つかりません: {root}")
    exclude_abs = {snap_path.resolve()}
    current = _scan(root, exclude_abs)
    for ef in snapshot.get("extra_files", []):
        ef_path = Path(ef)
        if ef_path.exists():
            current[f"extra:{ef}"] = {"mtime": ef_path.stat().st_mtime, "sha256": _sha256(ef_path)}
    old_files = {rel: meta for rel, meta in snapshot["files"].items()
                 if not _is_os_file(Path(rel).name) and not _is_control_file(Path(rel), Path())}
    if args.only:
        prefix = _only_prefix(root, args.only)
        current = {rel: meta for rel, meta in current.items() if rel.startswith(prefix)}
        old_files = {rel: meta for rel, meta in old_files.items() if rel.startswith(prefix)}
    changed_files = set()
    for rel, meta in current.items():
        if rel not in old_files or meta["sha256"] != old_files[rel]["sha256"]:
            changed_files.add(rel)
    for rel in old_files:
        if rel not in current:
            changed_files.add(rel)
    result = sorted(changed_files)
    print(json.dumps({"ok": True, "changed": len(result) > 0, "changed_files": result}, ensure_ascii=False))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_snapshot = sub.add_parser("snapshot")
    p_snapshot.add_argument("--root", required=True)
    p_snapshot.add_argument("--out", required=True)
    p_snapshot.add_argument("--extra-file", action="append", default=[])
    p_snapshot.add_argument("--step", default=None)
    p_snapshot.add_argument("--label", default=None)
    p_snapshot.add_argument("--resume", choices=("true", "false"), default="false")
    p_snapshot.set_defaults(func=cmd_snapshot)

    p_diff = sub.add_parser("diff")
    p_diff.add_argument("--snapshot", required=True)
    p_diff.add_argument("--step", default=None)
    p_diff.add_argument("--label", default=None)
    p_diff.add_argument("--only", default=None)
    p_diff.set_defaults(func=cmd_diff)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    try:
        args.func(args)
    except SystemExit:
        raise
    except Exception as e:  # noqa: BLE001 — CLI境界でのエラーはstderrへ集約する
        _err(f"予期しないエラーが発生しました: {e}")


if __name__ == "__main__":
    main()
