"""
xddp_resume.py — 工程の再開の記録（作業の単位ごとの記録・照合・成果物の退避）

工程の作業を単位（成果物1つの作成、AI レビュー1回、修正1回、人レビューのゲート等）に分け、終わるたびに
`{CR_PATH}/.step-resume-{STEP}.json` へ残す。再実行で「続きから」を選んだとき、記録のある単位を飛ばすために使う。
記録の無い単位は、ファイルがあっても終わっていないとみなす。飛ばすかどうかの決まりは
`procedures/step-entry.md`・`procedures/resume-units.md` にあり、本スクリプトは記録と照合だけを行う。

Usage（どのサブコマンドにも --cr-path CR_PATH --step STEP を付ける）:
  python3 xddp_resume.py init --profile NAME --mode MODE [--flow normal|merged]
  python3 xddp_resume.py begin --unit UNIT --outputs FILE...
  python3 xddp_resume.py done --unit UNIT [--outputs FILE...] [--inputs PATH...] [--notes-stdin]
  python3 xddp_resume.py refresh --files FILE...
  python3 xddp_resume.py status [--profile NAME] [--mode MODE] [--flow FLOW]
  python3 xddp_resume.py drop --unit-prefix PREFIX...
  python3 xddp_resume.py backup --files FILE...

パスは CR フォルダからの相対パスか絶対パス。記録には相対パスで残す。

サブコマンド:
  init     空の記録を作る（前の記録は消す）。行った後の状態を status と同じ形で返す
  begin    既にある成果物を書き換える単位の始めに、書き換える前の SHA-256 を残す
  done     終わった単位の出力・入力の SHA-256 と、後の手順が使う値（--notes-stdin。JSON オブジェクト）を残す。
           --inputs にフォルダを渡すと、直下の .md の一覧と内容を残す（サブフォルダは見ない）
  refresh  工程自身が後から書き換えたファイルの、記録の SHA-256 を今の値にする
  status   記録の中身と、記録の後の変化を返す
  drop     名前が PREFIX で始まる単位の記録を取り消し、取り消した単位（dropped）と行った後の状態を返す
  backup   ファイルを {工程のフォルダ}/work/backup/{日時}/ へ移す（無いファイルは飛ばす。記録は要らない）

status の出力:
  done            終わった単位（終わった順）。出力のファイルが1つでも無くなっている単位は入れない
  begun           begin だけで done の無い単位（出力が無くなっている単位は入れない）
  notes           終わった単位が残した値（{単位: 値}）
  inputs_changed  単位が使った資料のうち、記録の後に変わった・増えた・減ったもの（「CR プロファイル」「開発モード」を含む）
  outputs_changed 単位の出力のうち、記録の後に変わったもの（無くなったファイルは入れない）
  flow_changed    手順の経路（--flow）が記録と違う
  broken          記録が読めない（単位が1つも無いものとして扱う。init するまで上書きしない）
  同じファイルを複数の単位が書く・使うときは最後の記録と比べる。begin だけの単位の出力は比べない。

Output: 成功時は stdout に JSON 1オブジェクト（{"ok": true, ...}）。
Exit codes: 0=成功（記録が無い・壊れているときの status も 0）／1=実行時の誤り（CR フォルダが無い・記録が無いか壊れている・
  done の出力が無い・書き込めない等）／2=引数の誤り

呼び出し元（import する）: `xddp_progress.py`（entry と、工程の完了時の記録の削除）
"""

import argparse
import datetime
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

RECORD_VERSION = 1
RECORD_PREFIX = ".step-resume-"
FLOWS = ("normal", "merged")
PROFILE_LABEL = "CR プロファイル"
MODE_LABEL = "開発モード"
BACKUP_DIR = Path("work") / "backup"


class ResumeError(Exception):
    """実行時の誤り（終了コード 1）。"""


class UsageError(Exception):
    """引数の誤り（終了コード 2）。"""


def record_path(cr_path, step: str) -> Path:
    return Path(cr_path) / f"{RECORD_PREFIX}{step}.json"


def _sha256(path: Path):
    if not path.is_file():
        return None
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def rel_path(cr_path, raw: str) -> str:
    """CR フォルダからの相対パス（/ 区切り）。CR フォルダの外は UsageError。"""
    root = Path(os.path.abspath(cr_path))
    p = Path(raw)
    p = Path(os.path.normpath(p if p.is_absolute() else root / p))
    for base, target in ((root, p), (root.resolve(), p.resolve())):
        try:
            rel = target.relative_to(base).as_posix()
        except ValueError:
            continue
        if rel != ".":
            return rel
    raise UsageError(f"CR フォルダの中のファイルを指定してください: {raw}")


def _dir_files(root: Path, rel: str) -> dict:
    d = root / rel
    if not d.is_dir():
        return {}
    return {f"{rel}/{p.name}": _sha256(p) for p in sorted(d.glob("*.md")) if p.is_file()}


def _valid(data) -> bool:
    if not isinstance(data, dict) or data.get("version") != RECORD_VERSION:
        return False
    units = data.get("units")
    if not isinstance(units, list):
        return False
    for u in units:
        if not isinstance(u, dict) or not isinstance(u.get("unit"), str):
            return False
        if u.get("state") not in ("begun", "done"):
            return False
        if not all(isinstance(u.get(k), dict) for k in ("outputs", "inputs", "input_dirs")):
            return False
        if not all(isinstance(v, dict) for v in u["input_dirs"].values()):
            return False
    return True


def load(cr_path, step: str):
    """(記録, 壊れているか)。無ければ (None, False)、壊れていれば (None, True)。"""
    path = record_path(cr_path, step)
    if not path.exists():
        return None, False
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return None, True
    return (data, False) if _valid(data) else (None, True)


def _load_for_write(cr_path, step: str) -> dict:
    data, broken = load(cr_path, step)
    if broken:
        raise ResumeError(f"再開の記録が読めません。init で作り直してください: {record_path(cr_path, step)}")
    if data is None:
        raise ResumeError(f"再開の記録がありません。先に init を実行してください: {record_path(cr_path, step)}")
    return data


def _save(cr_path, step: str, data: dict) -> None:
    path = record_path(cr_path, step)
    tmp = path.with_name(path.name + ".tmp")
    try:
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.write("\n")
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink()


def remove(cr_path, step: str) -> bool:
    path = record_path(cr_path, step)
    if not path.exists():
        return False
    path.unlink()
    return True


def _alive(root: Path, unit: dict) -> bool:
    return all((root / rel).is_file() for rel in unit["outputs"])


def _compare(root: Path, units: list) -> tuple:
    """(inputs_changed, outputs_changed)。units は記録の順。"""
    last = {}  # 相対パス → (種類, SHA-256)
    dirs = {}  # フォルダ → 記録した時のファイルの一覧
    skip = set()
    for u in units:
        if u["state"] == "begun":
            skip.update(u["outputs"])
            continue
        # 出力が無くなった単位は作り直すので、その入力の変化は示さない
        if _alive(root, u):
            for d, files in u["input_dirs"].items():
                dirs[d] = set(files)
                for rel, sha in files.items():
                    last[rel] = ("in", sha)
            for rel, sha in u["inputs"].items():
                last[rel] = ("in", sha)
        for rel, sha in u["outputs"].items():
            last[rel] = ("out", sha)
    ins, outs = set(), set()
    for rel, (kind, sha) in last.items():
        if rel in skip:
            continue
        now = _sha256(root / rel)
        if now == sha:
            continue
        if kind == "in":
            ins.add(rel)
        elif now is not None:
            outs.add(rel)
    for d, files in dirs.items():
        ins.update(rel for rel in _dir_files(root, d) if rel not in files and rel not in last)
    return sorted(ins), sorted(outs)


def compute_status(cr_path, step: str, profile=None, mode=None, flow=None) -> tuple:
    """(status の出力〔ok を除く〕, 続きから始められる単位があるか)。"""
    root = Path(cr_path)
    data, broken = load(cr_path, step)
    out = {"exists": data is not None or broken, "broken": broken, "flow_changed": False,
           "done": [], "begun": [], "notes": {}, "inputs_changed": [], "outputs_changed": []}
    if data is None:
        return out, False
    units = data["units"]
    alive = [u for u in units if _alive(root, u)]
    out["done"] = [u["unit"] for u in alive if u["state"] == "done"]
    out["begun"] = [u["unit"] for u in alive if u["state"] == "begun"]
    out["notes"] = {u["unit"]: u["notes"] for u in alive if u["state"] == "done" and u.get("notes") is not None}
    ins, outs = _compare(root, units)
    head = [label for label, key, now in ((PROFILE_LABEL, "profile", profile), (MODE_LABEL, "mode", mode))
            if now is not None and data.get(key) != now]
    out["inputs_changed"] = head + ins
    out["outputs_changed"] = outs
    out["flow_changed"] = flow is not None and data.get("flow") != flow
    # 出力を持つ単位がすべて消えていれば、出力の無い単位だけが残っていても続きは無い
    with_outputs = any(u["outputs"] for u in units)
    available = any(u["outputs"] for u in alive) if with_outputs else bool(alive)
    return out, available


def _check_cr_path(cr_path) -> Path:
    root = Path(cr_path)
    if not root.is_dir():
        raise ResumeError(f"CR フォルダが見つかりません: {root}")
    return root


def _put(data: dict, unit: dict) -> None:
    data["units"] = [u for u in data["units"] if u["unit"] != unit["unit"]] + [unit]


def cmd_init(args) -> dict:
    _save(args.cr_path, args.step, {
        "version": RECORD_VERSION, "step": args.step, "profile": args.profile, "mode": args.mode,
        "flow": args.flow, "units": []})
    return compute_status(args.cr_path, args.step)[0]


def cmd_begin(args) -> dict:
    root = Path(args.cr_path)
    outputs = {rel: _sha256(root / rel) for rel in (rel_path(root, f) for f in args.outputs)}
    data = _load_for_write(root, args.step)
    _put(data, {"unit": args.unit, "state": "begun", "outputs": outputs, "inputs": {}, "input_dirs": {},
                "notes": None})
    _save(root, args.step, data)
    return {"unit": args.unit}


def _read_notes() -> dict:
    try:
        notes = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    except ValueError as e:
        raise UsageError(f"--notes-stdin の値が JSON ではありません: {e}")
    if not isinstance(notes, dict):
        raise UsageError("--notes-stdin には JSON のオブジェクトを渡してください")
    return notes


def cmd_done(args) -> dict:
    root = Path(args.cr_path)
    outputs = {rel: _sha256(root / rel) for rel in (rel_path(root, f) for f in args.outputs)}
    inputs, input_dirs = {}, {}
    for f in args.inputs:
        rel = rel_path(root, f)
        if (root / rel).is_dir():
            input_dirs[rel] = _dir_files(root, rel)
        else:
            inputs[rel] = _sha256(root / rel)
    notes = _read_notes() if args.notes_stdin else None
    data = _load_for_write(root, args.step)
    missing = [rel for rel, sha in outputs.items() if sha is None]
    if missing:
        raise ResumeError(f"出力のファイルがありません（{args.unit} を記録しませんでした）: {', '.join(missing)}")
    _put(data, {"unit": args.unit, "state": "done", "outputs": outputs, "inputs": inputs,
                "input_dirs": input_dirs, "notes": notes})
    _save(root, args.step, data)
    return {"unit": args.unit}


def cmd_refresh(args) -> dict:
    root = Path(args.cr_path)
    rels = [rel_path(root, f) for f in args.files]
    data = _load_for_write(root, args.step)
    refreshed = set()
    for rel in rels:
        sha = _sha256(root / rel)
        if sha is None:
            raise ResumeError(f"ファイルがありません: {rel}")
        for u in data["units"]:
            for files in (u["outputs"], u["inputs"], *u["input_dirs"].values()):
                if rel in files:
                    files[rel] = sha
                    refreshed.add(rel)
    _save(root, args.step, data)
    return {"refreshed": sorted(refreshed)}


def cmd_status(args) -> dict:
    return compute_status(args.cr_path, args.step, args.profile, args.mode, args.flow)[0]


def cmd_drop(args) -> dict:
    data = _load_for_write(args.cr_path, args.step)
    prefixes = tuple(p for p in args.unit_prefix if p)
    if not prefixes:
        raise UsageError("--unit-prefix が空です")
    dropped = [u["unit"] for u in data["units"] if u["unit"].startswith(prefixes)]
    data["units"] = [u for u in data["units"] if u["unit"] not in dropped]
    _save(args.cr_path, args.step, data)
    return {"dropped": dropped, **compute_status(args.cr_path, args.step)[0]}


def cmd_backup(args) -> dict:
    root = Path(args.cr_path)
    rels = []
    for f in args.files:
        rel = Path(rel_path(root, f))
        if len(rel.parts) < 2:
            raise UsageError(f"工程のフォルダの中のファイルを指定してください: {f}")
        if (root / rel).is_dir():
            raise UsageError(f"フォルダは退避できません: {f}")
        if (root / rel).exists() and rel not in rels:
            rels.append(rel)
    tops = sorted({rel.parts[0] for rel in rels})
    base = stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    n = 1
    while any((root / top / BACKUP_DIR / stamp).exists() for top in tops):
        n += 1
        stamp = f"{base}-{n}"
    for rel in rels:
        dst = root / rel.parts[0] / BACKUP_DIR / stamp / Path(*rel.parts[1:])
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(root / rel), str(dst))
    return {"backup": [(Path(top) / BACKUP_DIR / stamp).as_posix() for top in tops],
            "moved": [rel.as_posix() for rel in rels]}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    def add(name, func):
        p = sub.add_parser(name)
        p.add_argument("--cr-path", required=True)
        p.add_argument("--step", required=True)
        p.set_defaults(func=func)
        return p

    p = add("init", cmd_init)
    p.add_argument("--profile", required=True)
    p.add_argument("--mode", required=True)
    p.add_argument("--flow", choices=FLOWS, default="normal")

    p = add("begin", cmd_begin)
    p.add_argument("--unit", required=True)
    p.add_argument("--outputs", nargs="+", required=True)

    p = add("done", cmd_done)
    p.add_argument("--unit", required=True)
    p.add_argument("--outputs", nargs="*", default=[])
    p.add_argument("--inputs", nargs="*", default=[])
    p.add_argument("--notes-stdin", action="store_true")

    p = add("refresh", cmd_refresh)
    p.add_argument("--files", nargs="+", required=True)

    p = add("status", cmd_status)
    p.add_argument("--profile", default=None)
    p.add_argument("--mode", default=None)
    p.add_argument("--flow", choices=FLOWS, default=None)

    p = add("drop", cmd_drop)
    p.add_argument("--unit-prefix", nargs="+", required=True)

    p = add("backup", cmd_backup)
    p.add_argument("--files", nargs="+", required=True)
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        _check_cr_path(args.cr_path)
        result = args.func(args)
    except UsageError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    except (ResumeError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    print(json.dumps({"ok": True, **result}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
