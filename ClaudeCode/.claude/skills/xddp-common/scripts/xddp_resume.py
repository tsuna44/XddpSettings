"""
xddp_resume.py — 工程の再開の記録（作業の単位ごとの記録・照合・成果物の退避）

工程の作業を単位（成果物1つの作成、AI レビュー1回、修正1回、人レビューのゲート等）に分け、終わるたびに
`{CR_PATH}/.step-resume-{STEP}.json` へ残す。再実行で「続きから」を選んだとき、記録のある単位を飛ばすために使う。
記録の無い単位は、ファイルがあっても終わっていないとみなす（工程5・6a で、AI レビューが済んだ成果物を除く。recover）。飛ばすかどうかの決まりは
`procedures/step-entry.md`・`procedures/resume-units.md` にあり、本スクリプトは記録と照合だけを行う。

Usage（digest 以外のサブコマンドに --cr-path CR_PATH --step STEP を付ける）:
  python3 xddp_resume.py init --profile NAME --mode MODE [--flow normal|merged]
  python3 xddp_resume.py begin --unit UNIT [--outputs FILE...] [--notes-stdin]
  python3 xddp_resume.py done --unit UNIT [--outputs FILE...] [--inputs PATH...] [--notes-stdin]
  python3 xddp_resume.py refresh --files FILE...
  python3 xddp_resume.py status [--profile NAME] [--mode MODE] [--flow FLOW]
  python3 xddp_resume.py drop [--unit UNIT...] [--unit-prefix PREFIX...]
  python3 xddp_resume.py backup [--copy] --files FILE...
  python3 xddp_resume.py recover [--unfinished]
  python3 xddp_resume.py check-reviews
  python3 xddp_resume.py clear
  python3 xddp_resume.py digest --base DIR --files-stdin

パスは CR フォルダからの相対パスか絶対パス。記録には相対パスで残す。
進捗表の工程 4b・6b・8 の作業は、工程 4a・6a・7 の記録に残す。STEP に 4b・6b・8 を渡すと、4a・6a・7 に読み替えて実行し、
stderr に ⚠️ を出す。init・clear は、正しい記録を消さないよう、読み替えずに終了コード 2 で止める。

サブコマンド:
  init     空の記録を作る（前の記録は消す）。行った後の状態を status と同じ形で返す
  begin    書き換える単位の始めに、書き換える前の SHA-256 と、単位の途中の値（--notes-stdin）を残す。まだ無いファイルも渡せる。
           begin だけの単位でもう一度呼ぶと、値を渡したときは値だけを置き換え、書き換える前の SHA-256 は変えない
           （前に渡さなかったファイルだけを足す）
  done     終わった単位の出力・入力の SHA-256 と、後の手順が使う値（--notes-stdin。JSON オブジェクト）を残す。
           値を渡さなければ、begin で残した値を引き継ぐ。
           --inputs にフォルダを渡すと、直下の .md の一覧と内容を残す（サブフォルダは見ない）
  refresh  工程自身が後から書き換えたファイルの、記録の SHA-256 を今の値にする（begin だけの単位の、書き換える前の値は変えない）
  status   記録の中身と、記録の後の変化を返す
  drop     名前が UNIT と同じ単位と、PREFIX で始まる単位の記録を取り消し、取り消した単位（dropped）と行った後の状態を返す
  backup   ファイルを退避先へ移す（--copy なら写す。無いファイルは飛ばす。記録は要らない）。退避先は、工程4 以降の
           {工程}/{repo}/… のファイルは {工程}/{repo}/work/backup/{日時}/、それ以外は {工程}/work/backup/{日時}/
  recover  工程5・6a の、漏れた記録をレビューファイルから補い、補った単位（recovered）と行った後の状態を返す。
           --unfinished を付けると、unfinished_reviews のうち記録が1つも無いレビューだけを、修正 `#f{n}` の途中（begin）として
           記録する（工程2〜6a・9。工程5・6a では、漏れた成果物の単位も補う）。ほかの単位は変えない
  clear    記録を消す（無くても成功）
  check-reviews  終わっていない AI レビュー（下の unfinished_reviews）が無いかを確かめる。人レビューのゲートを通らずに工程を
           終える経路が使う。あれば終了コード 3 で、stderr に一覧を出す。記録は変えない
  digest   標準入力のファイル（1行に1つ。DIR からの相対パスか絶対パス）の名前と内容から、1つの SHA-256 を返す。
           並び順・重複によらない。無いファイルは「無い」として数える。CR フォルダの外も指定できる

ゲートの前のスナップショット（`.gate-snapshot.json`。xddp_gate_snapshot.py）は、ある間はゲートが開いたままとみなされる。
その工程のものを、次のときに消す: done で単位 `gate:{ラベル}` を記録した（ラベルも同じもの）、drop・finish_spo で `gate:` を
取り消した（単位の記録が無くても）、読める記録があるときの init、記録を消した（工程の完了時・clear）。

status の出力:
  done            終わった単位（終わった順）。出力のファイルが1つでも無くなっている単位は入れない
  begun           begin だけで done の無い単位（begin のときにあった出力が無くなっている単位は入れない）
  changed_since_begin  begun の単位ごとの、begin の後に変わった・できた出力（{単位: [ファイル]}）
  notes           done・begun の単位が残した値（{単位: 値}）
  inputs_changed  単位が使った資料のうち、記録の後に変わった・増えた・減ったもの（「CR プロファイル」「開発モード」を含む）
  outputs_changed 単位の出力のうち、記録の後に変わったもの（無くなったファイルは入れない）
  flow_changed    手順の経路（--flow）が記録と違う
  unfinished_reviews  終わっていない AI レビュー・修正（記録が1つも無いものを含む。[{"review", "round", "next"}]）。ループ全体の単位
                  `review:{レビューファイル}` が done でなく、次のどれかに当たるもの。`gate:` の単位が done なら空
                  - 未対応の 🔴・🟡 があり、ループが上限の回で書く印の行が無い（修正が done の cross は除く）
                  - 最後の記録が修正 `#f{n}` で、レビュー回数が n 以下（cross は除く）
                  - 成果物ができていて、レビューの記録が1つも無く、レビューファイルに未対応の 🔴・🟡 が残り、印の行が無い
                    （工程4a・5・6a の cross と、控えの欄 old_reviews が無い前の版の記録は除く。控えと同じ古いレビューも除く。
                    工程5・6a では、成果物の単位の記録が漏れていても、ファイルがそろっていればできているとみなす）
                  cross は工程4a・5・6a のもの（修正の後にレビューをしない）。確かめられない条件は当たらないとし、stderr に ⚠️ を出す
  broken          記録が読めない（単位が1つも無いものとして扱う。init するまで上書きしない）
  同じファイルを複数の単位が書く・使うときは最後の記録と比べる。begin だけの単位が書き換えた出力は比べない。

Output: 成功時は stdout に JSON 1オブジェクト（{"ok": true, ...}）。check-reviews の終了コード 3 では "ok": false。
Exit codes: 0=成功（記録が無い・壊れているときの status も 0）／1=実行時の誤り（CR フォルダが無い・記録が無いか壊れている・
  done の出力が無い・書き込めない等）／2=引数の誤り／
  3=終わっていない AI レビューがある（check-reviews だけ。記録が無い・壊れているときは 0）

呼び出し元（import する）: `xddp_progress.py`（entry と、工程の完了時の記録の削除、未対応の指摘の数）、`xddp_gate_message.py write`
  （unfinished_reviews）、`specout_bfs.py finish-record`（工程4a の
  `spo:{repo}` の取り消しと記録。finish_spo）、`artifact_lint.py --resume-round`（工程4a の漏れた記録を補う。fill_specout_gaps）
"""

import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import md_tables  # noqa: E402

RECORD_VERSION = 1
RECORD_STEPS = {"4b": "4a", "6b": "6a", "8": "7"}  # 進捗表の工程 → その作業を残す記録の工程
RECORD_PREFIX = ".step-resume-"
GATE_PREFIX = "gate:"
GATE_SNAPSHOT = ".gate-snapshot.json"
FLOWS = ("normal", "merged")
PROFILE_LABEL = "CR プロファイル"
MODE_LABEL = "開発モード"
BACKUP_DIR = Path("work") / "backup"
# 直下のフォルダがリポジトリではない工程のフォルダ
SINGLE_AREA_DIRS = ("01_requirements", "02_analysis", "03_change-requirements")


class ResumeError(Exception):
    """実行時の誤り（終了コード 1）。"""


class RecordError(ResumeError):
    """再開の記録が無い・読めない。"""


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
        raise RecordError(f"再開の記録が読めません。init で作り直してください: {record_path(cr_path, step)}")
    if data is None:
        raise RecordError(f"再開の記録がありません。先に init を実行してください: {record_path(cr_path, step)}")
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


def _close_gate(cr_path, step: str, label=None) -> None:
    """開いているとみなされるゲートのスナップショットを消す（step のもの。label を渡せば、そのゲートのものだけ）。"""
    path = Path(cr_path) / GATE_SNAPSHOT
    try:
        snapshot = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(snapshot, dict) and snapshot.get("step") == step and label in (None, snapshot.get("label")):
            path.unlink()
    except (FileNotFoundError, ValueError):
        return
    except OSError as e:
        print(f"⚠️ ゲートのスナップショットを消せませんでした: {e}", file=sys.stderr)


def _drops_gate(names, prefixes) -> bool:
    return any(n.startswith(GATE_PREFIX) for n in names) or any(
        p.startswith(GATE_PREFIX) or GATE_PREFIX.startswith(p) for p in prefixes)


def remove(cr_path, step: str) -> bool:
    _close_gate(cr_path, step)
    path = record_path(cr_path, step)
    if not path.exists():
        return False
    path.unlink()
    return True


def _alive(root: Path, unit: dict) -> bool:
    """出力がそろっているか。begin のときに無かった出力（SHA-256 が None）は、今も無くてよい。"""
    return all((root / rel).is_file() for rel, sha in unit["outputs"].items() if sha is not None)


def _changed_outputs(root: Path, unit: dict) -> list:
    return sorted(rel for rel, sha in unit["outputs"].items() if _sha256(root / rel) != sha)


def _compare(root: Path, units: list) -> tuple:
    """(inputs_changed, outputs_changed)。units は記録の順。"""
    last = {}  # 相対パス → (種類, SHA-256)
    dirs = {}  # フォルダ → 記録した時のファイルの一覧
    skip = set()
    for u in units:
        if u["state"] == "begun":
            skip.update(_changed_outputs(root, u))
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


def _next_work(kind: str, state: str, n: int, one_pass: bool) -> str:
    """終わっていないレビューの続きに行うこと（kind・state・n は最後の記録）。"""
    if kind == "f" and state == "done":
        return f"{n + 1}回目のレビューを行う"
    if kind == "f":
        return f"{n}回目のレビューの指摘の修正をやり直" + ("す" if one_pass else f"し、{n + 1}回目のレビューを行う")
    text = f"{n}回目のレビューの未対応の指摘を確かめ、修正を行う"
    return text if one_pass else (f"{text}（上限の回なら、残った指摘の印を書いて終える）。"
                                  f"そのレビューの後に成果物が変わっていれば、{n + 1}回目のレビューから行う")


def _unfinished_reviews(root: Path, step: str, alive: list) -> list:
    """始めた記録があるのに終わっていない AI レビュー・修正。条件は docstring の unfinished_reviews。alive は記録の順。"""
    if any(u["state"] == "done" and u["unit"].startswith(GATE_PREFIX) for u in alive):
        return []
    loops, finished = {}, set()
    for u in alive:
        m = REVIEW_UNIT_RE.fullmatch(u["unit"])
        if m and m.group(2):
            loops.setdefault(m.group(1), []).append((m.group(2), int(m.group(3)), u["state"]))
        elif m and u["state"] == "done":
            finished.add(m.group(1))
    out = []
    for review, units in loops.items():
        if review in finished:
            continue
        kind, n, state = ([u for u in units if u[2] == "begun"] or units)[-1]
        one_pass = step in ONE_PASS_CROSS_STEPS and review.split("/")[1:2] == ["cross"]
        try:
            text = (root / review).read_text(encoding="utf-8")
            findings = open_findings(root / review)
            count = _review_mark(root / review)["round"]
        except (OSError, ValueError) as e:
            print(f"⚠️ レビューファイルを読めないため、AI レビューが終わったかを確かめられません: {review}: {e}", file=sys.stderr)
            continue
        if findings is None or count is None:
            print(f"⚠️ 指摘の表かレビュー回数が見つからないため、AI レビューが終わったかを十分に確かめられません: {review}",
                  file=sys.stderr)
        left = any(findings or ()) and not UNRESOLVED_MARK_RE.search(text) and not (
            one_pass and (kind, state) == ("f", "done"))
        unreviewed = not one_pass and kind == "f" and count is not None and count <= n
        if left or unreviewed:
            out.append({"review": review, "round": n, "next": _next_work(kind, state, n, one_pass)})
    return out


def _unrecorded_reviews(root: Path, step: str, data: dict, alive: list) -> list:
    """成果物はできているのに、記録が1つも無いまま未対応の指摘が残る AI レビュー。条件は docstring の unfinished_reviews。
    [{"review", "round", "unit": 成果物の単位, "files": 成果物, "leaked": その単位の記録も漏れているか}]"""
    old = data.get("old_reviews")
    if step not in REVIEW_GLOBS or not isinstance(old, dict) or any(
            u["state"] == "done" and u["unit"].startswith(GATE_PREFIX) for u in alive):
        return []
    names = {u["unit"] for u in data["units"]}
    recorded = {m.group(1) for m in map(REVIEW_UNIT_RE.fullmatch, names) if m}
    made = {u["unit"]: list(u["outputs"]) for u in alive if u["state"] == "done"}
    out = []
    for rel in _review_files(root, step):
        if rel in recorded or rel in old and old[rel] is None or (
                step in ONE_PASS_CROSS_STEPS and rel.split("/")[1] == "cross"):
            continue
        unit = _artifact_unit(rel)
        files, leaked = made.get(unit), False
        if files is None and step in RECOVER_DIRS and unit not in names and (step != "6a" or "batch-plan" in made):
            files, leaked = _artifact_files(root, step, rel), True
        if not files:
            continue
        try:
            text = (root / rel).read_text(encoding="utf-8")
            findings, mark = open_findings(root / rel), _review_mark(root / rel)
        except (OSError, ValueError) as e:
            print(f"⚠️ レビューファイルを読めないため、AI レビューが終わったかを確かめられません: {rel}: {e}", file=sys.stderr)
            continue
        if any(findings or ()) and mark["round"] and old.get(rel) != mark and REVIEW_BY_AI_RE.search(text) \
                and not UNRESOLVED_MARK_RE.search(text):
            out.append({"review": rel, "round": mark["round"], "unit": unit, "files": files, "leaked": leaked})
    return out


def final_review_changes(cr_path, step: str) -> list:
    """最終レビュー（単位 `final:{ラベル}:{レビューファイル}#r{n}`）の後に変わった成果物。レビューファイルごとに、n が最も大きいものと
    比べる。工程自身が書き換えて記録した内容（refresh、後から done にした単位の出力）と同じなら変わったとしない。人の答えの後に
    記録する `gate:`・`final:` は、直した後の内容を持つので、見ない。記録が無い・読めないときは空。"""
    root = Path(cr_path)
    data, _ = load(cr_path, step)
    last = {}  # レビューファイル → (回数, 記録の順番)
    units = data["units"] if data is not None else []
    for i, u in enumerate(units):
        m = FINAL_ROUND_RE.fullmatch(u["unit"])
        if m and u["state"] == "done" and int(m.group(2)) >= last.get(m.group(1), (0, 0))[0]:
            last[m.group(1)] = (int(m.group(2)), i)
    changed = set()
    for review, (_, i) in last.items():
        for rel, sha in units[i]["outputs"].items():
            now = _sha256(root / rel)
            if rel == review or now == sha or any(
                    u["state"] == "done" and u["outputs"].get(rel) == now and now is not None
                    and not u["unit"].startswith((GATE_PREFIX, "final:")) for u in units[i + 1:]):
                continue
            changed.add(rel)
    return sorted(changed)


def unfinished_lines(items: list) -> list:
    """終わっていないレビューを人と AI に示す行。"""
    return [f"- {i['review']}: {i['next']}" for i in items]


def compute_status(cr_path, step: str, profile=None, mode=None, flow=None) -> tuple:
    """(status の出力〔ok を除く〕, 続きから始められる単位があるか)。"""
    root = Path(cr_path)
    data, broken = load(cr_path, step)
    out = {"exists": data is not None or broken, "broken": broken, "flow_changed": False,
           "done": [], "begun": [], "changed_since_begin": {}, "notes": {}, "inputs_changed": [], "outputs_changed": [],
           "unfinished_reviews": []}
    if data is None:
        return out, False
    units = data["units"]
    alive = [u for u in units if _alive(root, u)]
    out["done"] = [u["unit"] for u in alive if u["state"] == "done"]
    out["begun"] = [u["unit"] for u in alive if u["state"] == "begun"]
    out["changed_since_begin"] = {u["unit"]: _changed_outputs(root, u) for u in alive if u["state"] == "begun"}
    out["notes"] = {u["unit"]: u["notes"] for u in alive if u.get("notes") is not None}
    ins, outs = _compare(root, units)
    head = [label for label, key, now in ((PROFILE_LABEL, "profile", profile), (MODE_LABEL, "mode", mode))
            if now is not None and data.get(key) != now]
    out["inputs_changed"] = head + ins
    out["outputs_changed"] = outs
    out["unfinished_reviews"] = _unfinished_reviews(root, step, alive) + [
        {"review": r["review"], "round": r["round"], "next": _next_work("f", "begun", r["round"], False)}
        for r in _unrecorded_reviews(root, step, data, alive)]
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


def _begun(data: dict, name: str):
    """begin だけで done の無い、同じ名前の単位（無ければ None）。"""
    return next((u for u in data["units"] if u["unit"] == name and u["state"] == "begun"), None)


def cmd_init(args) -> dict:
    data = {"version": RECORD_VERSION, "step": args.step, "profile": args.profile, "mode": args.mode,
            "flow": args.flow, "units": []}
    if args.step in REVIEW_GLOBS:
        root = Path(args.cr_path)
        data["old_reviews"] = {}
        _note_old_reviews(root, data, _review_files(root, args.step))
    # 記録が無い・壊れているときの init は、ゲート待ちの「続きから」でも行われるので、スナップショットを残す
    had_record = load(args.cr_path, args.step)[0] is not None
    _save(args.cr_path, args.step, data)
    if had_record:
        _close_gate(args.cr_path, args.step)
    return compute_status(args.cr_path, args.step)[0]


def cmd_begin(args) -> dict:
    root = Path(args.cr_path)
    outputs = {rel: _sha256(root / rel) for rel in (rel_path(root, f) for f in args.outputs)}
    notes = _read_notes() if args.notes_stdin else None
    data = _load_for_write(root, args.step)
    before = _begun(data, args.unit)
    if before is not None:
        outputs = {**outputs, **before["outputs"]}
        notes = before.get("notes") if notes is None else notes
    elif args.step in REVIEW_GLOBS:
        _note_old_reviews(root, data, [r for r in _review_files(root, args.step) if _artifact_unit(r) == args.unit])
    _put(data, {"unit": args.unit, "state": "begun", "outputs": outputs, "inputs": {}, "input_dirs": {},
                "notes": notes})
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
    before = _begun(data, args.unit)
    if notes is None and before is not None:
        notes = before.get("notes")
    _put(data, {"unit": args.unit, "state": "done", "outputs": outputs, "inputs": inputs,
                "input_dirs": input_dirs, "notes": notes})
    _save(root, args.step, data)
    if args.unit.startswith(GATE_PREFIX):
        _close_gate(root, args.step, args.unit[len(GATE_PREFIX):])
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
            if u["state"] == "begun":
                continue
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
    names = {n for n in args.unit if n}
    prefixes = tuple(p for p in args.unit_prefix if p)
    if not names and not prefixes:
        raise UsageError("--unit か --unit-prefix に、取り消す単位を指定してください")
    dropped = [u["unit"] for u in data["units"] if u["unit"] in names or u["unit"].startswith(prefixes)]
    data["units"] = [u for u in data["units"] if u["unit"] not in dropped]
    if args.step in REVIEW_GLOBS:
        root = Path(args.cr_path)
        _note_old_reviews(root, data, _dropped_reviews(root, args.step, names, prefixes))
    _save(args.cr_path, args.step, data)
    if _drops_gate(names, prefixes):
        _close_gate(args.cr_path, args.step)
    return {"dropped": dropped, **compute_status(args.cr_path, args.step)[0]}


def _backup_area(rel: Path) -> Path:
    """退避先を置くフォルダ（工程のフォルダか、その下のリポジトリのフォルダ）。"""
    if len(rel.parts) == 2 or rel.parts[0] in SINGLE_AREA_DIRS:
        return Path(rel.parts[0])
    return Path(*rel.parts[:2])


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
    areas = sorted({_backup_area(rel) for rel in rels})
    base = stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    n = 1
    while any((root / area / BACKUP_DIR / stamp).exists() for area in areas):
        n += 1
        stamp = f"{base}-{n}"
    for rel in rels:
        area = _backup_area(rel)
        dst = root / area / BACKUP_DIR / stamp / rel.relative_to(area)
        dst.parent.mkdir(parents=True, exist_ok=True)
        if args.copy:
            shutil.copy2(str(root / rel), str(dst))
        else:
            shutil.move(str(root / rel), str(dst))
    files = [rel.as_posix() for rel in rels]
    return {"backup": [(area / BACKUP_DIR / stamp).as_posix() for area in areas],
            "moved": [] if args.copy else files, "copied": files if args.copy else []}


def cmd_clear(args) -> dict:
    return {"removed": remove(args.cr_path, args.step)}


def cmd_digest(args) -> dict:
    base = Path(os.path.abspath(args.base))
    if not base.is_dir():
        raise ResumeError(f"フォルダが見つかりません: {base}")
    entries = {}
    for line in sys.stdin.buffer.read().decode("utf-8").splitlines():
        if not line.strip():
            continue
        path = Path(os.path.normpath(base / line))  # 絶対パスならそのまま
        name = path.relative_to(base) if path.is_relative_to(base) else path
        entries[name.as_posix()] = _sha256(path)
    text = json.dumps(sorted(entries.items()), ensure_ascii=False)
    return {"digest": hashlib.sha256(text.encode("utf-8")).hexdigest(), "files": len(entries)}


# -- 工程4a（スクリプトが記録する単位） ----------------------------------------------------------
# 照合（_compare）はファイルごとに最後の記録とだけ比べる。人が直した成果物を今の内容で記録すると、直しが outputs_changed から
# 消えて AI レビューを通らなくなるので、直しを隠す記録はしない。

SPECOUT_STEP = "4a"
SPECOUT_DIR = "04_specout"
CROSS_UNIT = "cross-spo"
CROSS_REVIEW = f"{SPECOUT_DIR}/cross/review/04_specout-cross-review.md"
# cross-propagation.md が cross SPO の末尾に足す監査記録の見出し
CROSS_AUDIT_HEADING = "## 追加探索の実施記録"
# LLM の欄が書き直されたときに取り消す単位（名前, 名前の先頭）。xddp-04-specout/SKILL.md「取り消す範囲」の表の1・2行目と同じにする
SPO_DROP_SCOPES = {
    "document": ((CROSS_UNIT, "hypotheses", "crs-update"), ("review:{repo_review}", "review:{cross_review}", "gate:", "final:")),
    "propagation": (("hypotheses", "crs-update"), ("review:{repo_review}", "gate:", "final:")),
}
REVIEW_COUNT_RE = re.compile(r"レビュー回数[^0-9\n]*(\d+)")


def specout_review(repo: str) -> str:
    return f"{SPECOUT_DIR}/{repo}/review/04_specout-review.md"


def specout_outputs(cr_path, repo: str) -> list:
    """`SPO(repo)`（SPO・funcmap・modules/ 配下の .md のうちある物）の、CR フォルダからの相対パス。"""
    root = Path(cr_path)
    d = root / SPECOUT_DIR / repo
    files = [p for p in sorted(d.glob("SPO-*.md")) if not p.name.endswith("-hypotheses.md")]
    files += sorted((d / "modules").rglob("*.md"))
    return [p.relative_to(root).as_posix() for p in files if p.is_file()]


def _cross_spo(root: Path):
    """cross SPO の相対パス（無ければ None）。"""
    found = sorted((root / SPECOUT_DIR / "cross").glob("SPO-*-cross.md"))
    return found[0].relative_to(root).as_posix() if found else None


def cross_sha(cr_path) -> str:
    """cross SPO の SHA-256（無ければ空文字列）。伝播が末尾に足す監査記録と、残りの末尾の空白・改行は除いて求める。"""
    root = Path(cr_path)
    rel = _cross_spo(root)
    if rel is None:
        return ""
    lines = (root / rel).read_text(encoding="utf-8").split("\n")
    end = next((i for i, ln in enumerate(lines) if ln.startswith(CROSS_AUDIT_HEADING)), len(lines))
    return hashlib.sha256("\n".join(lines[:end]).rstrip().encode("utf-8")).hexdigest()


def _changed_files(cr_path) -> set:
    """記録の後に変わったファイル（出力・入力とも）。"""
    st = compute_status(cr_path, SPECOUT_STEP)[0]
    return set(st["outputs_changed"]) | set(st["inputs_changed"])


def specout_changed(cr_path, repo: str) -> list:
    """`SPO(repo)` のうち、最後の記録から変わっているもの（仕上げの前に呼べば、人の直し）。"""
    _load_for_write(cr_path, SPECOUT_STEP)
    return sorted(set(specout_outputs(cr_path, repo)) & _changed_files(cr_path))


def finish_spo(cr_path, repo: str, scope: str, changed: list, llm_rewrite: bool) -> dict:
    """SPO の仕上げの成功を記録する。LLM の欄が書き直されていれば、取り消し（SPO_DROP_SCOPES）と記録を1回の保存で行う
    （記録だけが残って止まると、書き直された SPO のレビューが飛ばされるため）。書き直されず、仕上げの前に人の直し（changed）が
    あれば記録しない。`cross_sha` は、cross SPO が仕上げの後に作り直されたかを fill_specout_gaps が見分けるために残す。"""
    root = Path(cr_path)
    unit = f"spo:{repo}"
    data = _load_for_write(root, SPECOUT_STEP)
    if changed and not llm_rewrite:
        return {"unit": unit, "result": "not_recorded", "changed": sorted(changed), "dropped": [],
                "status": compute_status(root, SPECOUT_STEP)[0]}
    outputs = {rel: _sha256(root / rel) for rel in specout_outputs(root, repo)}
    if not outputs:
        raise ResumeError(f"SPO がありません（{unit} を記録しませんでした）: {SPECOUT_DIR}/{repo}")
    before = next((u for u in data["units"] if u["unit"] == unit), None)
    notes = {"cross_sha": cross_sha(root)} if scope == "document" else (before or {}).get("notes")
    dropped = []
    if llm_rewrite:
        names, prefixes = SPO_DROP_SCOPES[scope]
        prefixes = tuple(p.format(repo_review=specout_review(repo), cross_review=CROSS_REVIEW) for p in prefixes)
        dropped = [u["unit"] for u in data["units"] if u["unit"] in names or u["unit"].startswith(prefixes)]
        data["units"] = [u for u in data["units"] if u["unit"] not in dropped]
        _note_old_reviews(root, data, _dropped_reviews(root, SPECOUT_STEP, set(names), prefixes))
    _put(data, {"unit": unit, "state": "done", "outputs": outputs, "inputs": {}, "input_dirs": {}, "notes": notes})
    _save(root, SPECOUT_STEP, data)
    if llm_rewrite and _drops_gate(names, prefixes):
        _close_gate(root, SPECOUT_STEP)
    return {"unit": unit, "result": "recorded", "changed": [], "dropped": dropped,
            "status": compute_status(root, SPECOUT_STEP)[0]}


def _cross_gap_reason(root: Path, data: dict, cross_row, inputs: list) -> str:
    """`cross-spo` を補えない理由（補えるなら空）。"""
    units = data["units"]
    rel = _cross_spo(root)
    if any(u["unit"] == CROSS_UNIT for u in units):
        return "記録がある"
    if rel is None or not (cross_row or "").startswith("✅"):
        return "cross SPO が無いか、progress.md の cross 行が ✅ でない"
    before = [u["notes"]["cross_sha"] for u in units
              if u["unit"].startswith("spo:") and "cross_sha" in (u.get("notes") or {})]
    if not before or cross_sha(root) in before:
        return "SPO の仕上げの後に cross SPO が作られたと確かめられない"
    if any(u["unit"].startswith("review:") and set(inputs) & set(u["outputs"]) for u in units):
        return "入力になる SPO のレビューの記録がある"
    if {rel, *inputs} & _changed_files(root):
        return "記録の後に直された SPO がある"
    return ""


def _fix_gap_reason(root: Path, data: dict, review: str, n: int) -> str:
    """`review:{review}#f{n}`（n 回目の修正）を補えない理由（補えるなら空）。"""
    if n < 1:
        return "1回目のレビュー"
    path = root / review
    m = REVIEW_COUNT_RE.search(path.read_text(encoding="utf-8")) if path.is_file() else None
    if m is None or int(m.group(1)) != n:
        return f"レビューファイルの「レビュー回数」が {n} でない"
    for u in data["units"]:
        if u["unit"] == f"review:{review}":
            return "レビューループ全体の記録がある"
        later = re.fullmatch(re.escape(f"review:{review}") + r"#([rf])(\d+)", u["unit"])
        if later and (int(later.group(2)) > n or (later.group(1) == "f" and int(later.group(2)) == n
                                                  and u["state"] == "done")):
            return "記録がある"
    return ""


def fill_specout_gaps(cr_path, repo: str, review_round: int, cross_row) -> dict:
    """工程4a の repo ごとのレビューループで、`review_round` 回目のレビューの直前に、漏れた記録（`cross-spo` と、前の回の修正
    `#f{n}`）を補う。`#f{n}` を記録しても続きは次の回のレビューから始まるので、人の直しもレビューされる。"""
    root = Path(cr_path)
    data = _load_for_write(root, SPECOUT_STEP)
    if any(u["unit"].startswith("gate:") for u in data["units"]):
        return {"recorded": [], "skipped": [{"unit": "*", "reason": "人レビューのゲートの記録がある"}]}
    scope = next((u.get("notes") or {} for u in data["units"] if u["unit"] == "scope"), {})
    spos = [p for p in sorted((root / SPECOUT_DIR).glob("*/SPO-*.md"))
            if p.parent.name != "cross" and not p.name.endswith(("-funcmap.md", "-hypotheses.md"))]
    repos = scope.get("repos")
    inputs = [p.relative_to(root).as_posix() for p in spos if not isinstance(repos, list) or p.parent.name in repos]
    review = specout_review(repo)
    n = review_round - 1
    fix_unit = f"review:{review}#f{n}"
    recorded, skipped = [], []

    def put(unit, outputs, inputs_, notes):
        _put(data, {"unit": unit, "state": "done", "outputs": {r: _sha256(root / r) for r in outputs},
                    "inputs": {r: _sha256(root / r) for r in inputs_}, "input_dirs": {}, "notes": notes})
        recorded.append(unit)

    reason = _cross_gap_reason(root, data, cross_row, inputs)
    if reason:
        skipped.append({"unit": CROSS_UNIT, "reason": reason})
    else:
        put(CROSS_UNIT, [_cross_spo(root)], inputs, {"has_cross": True})
    reason = _fix_gap_reason(root, data, review, n)
    if reason:
        skipped.append({"unit": fix_unit, "reason": reason})
    else:
        put(fix_unit, [*specout_outputs(root, repo), review], [], (_begun(data, fix_unit) or {}).get("notes"))
    if recorded:
        _save(root, SPECOUT_STEP, data)
    return {"recorded": recorded, "skipped": skipped}


# -- 工程5・6a（レビューファイルから、漏れた記録を補う） ------------------------------------------
# AI レビューは成果物ができた後に始まるので、レビューファイルがあれば成果物はできている。レビューの後の修正が済んだかは
# 分からないので、続きは必ず次の回のレビュー（未対応の指摘があれば、その前の修正）から始まるように記録する。
# 作り直す前の古いレビューを証拠にしないよう、init・drop・begin が、その時点のレビューを old_reviews に控える。

OPEN_FINDING = "⬜ 未対応"
REVIEW_UNIT_RE = re.compile(r"review:(.+?)(?:#([rf])(\d+))?")
# ループが上限の回まで行い、指摘が残ったときに書く行（procedures/review-loop.md・工程4a）。補足の付いた似た文は数えない
UNRESOLVED_MARK_RE = re.compile(r"^⚠️ 未解決の重大指摘あり。人間の判断が必要です。[ \t]*$", re.MULTILINE)
ONE_PASS_CROSS_STEPS = ("4a", "5", "6a")  # cross のレビューが「## Cross Artifact Review」（修正の後にレビューをしない）の工程
FINAL_ROUND_RE = re.compile(r"final:.+:([^:]+)#r(\d+)")
RECOVER_DIRS = {"5": "05_architecture", "6a": "06_design"}
# 工程のレビューファイル（工程2 は、CRS をまとめて作る経路のものを含む）
REVIEW_GLOBS = {
    "2": ("02_analysis/review/02_analysis-review.md", "03_change-requirements/review/03_change-requirements-review.md"),
    "3": ("03_change-requirements/review/03_change-requirements-review.md",),
    "4a": (f"{SPECOUT_DIR}/*/review/*review*.md",),
    **{step: (f"{folder}/*/review/*review*.md",) for step, folder in RECOVER_DIRS.items()},
    "9": ("09_test-spec/*/review/*review*.md",),
}
REVIEW_DATE_RE = re.compile(r"レビュー実施日[：:]\**[ \t]*([^\n]*?)[ \t]*$", re.MULTILINE)
REVIEW_BY_AI_RE = re.compile(r"レビュアー[：:]\**[ \t]*AI")


def open_findings(path: Path):
    """レビューファイルの「## 2.」の表で、対応状況が ⬜ 未対応 の (🔴 の数, 🟡 の数)。表が無ければ None。"""
    lines = path.read_text(encoding="utf-8").split("\n")
    sec = md_tables.find_section(lines, md_tables.H2_NUM_RE, 2, "2")
    critical = minor = 0
    if not sec:
        return None
    severity = status = None
    in_table = found = False
    for i in range(sec[0] + 1, sec[1]):
        if not md_tables.is_table_line(lines[i]):
            in_table = False
            continue
        cells = md_tables.split_row(lines[i])
        if not in_table:  # 表のヘッダー（「重要度の定義」の表には対応状況の列が無い）
            in_table = True
            severity, status = md_tables.col(cells, "重要度"), md_tables.col(cells, "対応状況")
            found = found or (severity is not None and status is not None)
            continue
        if severity is None or status is None or max(severity, status) >= len(cells):
            continue
        # 「✅ 対応済／⬜ 未対応／…」のままのテンプレートの行は数えない
        if not cells[status].startswith(OPEN_FINDING) or "／" in cells[status]:
            continue
        if cells[severity].startswith("🔴"):
            critical += 1
        elif cells[severity].startswith("🟡"):
            minor += 1
    return (critical, minor) if found else None


def _review_files(root: Path, step: str) -> list:
    """工程のフォルダにあるレビューファイルの相対パス（cross を含む）。"""
    return [p.relative_to(root).as_posix() for pattern in REVIEW_GLOBS[step] for p in sorted(root.glob(pattern))]


def _review_mark(path: Path) -> dict:
    """レビューを見分けるしるし（回数と実施日）。中身は対応状況の更新等でも変わるので、SHA-256 は使わない。"""
    text = path.read_text(encoding="utf-8")
    count, date = REVIEW_COUNT_RE.search(text), REVIEW_DATE_RE.search(text)
    return {"round": int(count.group(1)) if count else None, "date": date.group(1) if date else ""}


def _note_old_reviews(root: Path, data: dict, rels) -> None:
    """レビューを old_reviews に控える。読めなければ None を控える（後で読めても証拠にしない）。前の版の記録には足さない。"""
    if not isinstance(data.get("old_reviews"), dict):
        return
    for rel in rels:
        if not (root / rel).is_file():
            continue
        try:
            data["old_reviews"][rel] = _review_mark(root / rel)
        except (OSError, ValueError) as e:
            data["old_reviews"][rel] = None
            print(f"⚠️ レビューファイルを読めません（再開の証拠には使いません）: {rel}: {e}", file=sys.stderr)


def _artifact_unit(review: str):
    """レビューファイルが見る成果物を作る単位（決まった名前でないファイルは None）。工程4a・5・6a の cross は扱わない。"""
    area, *middle, _, name = review.split("/")
    repo = middle[0] if middle else None
    if repo is None:
        return {"02_analysis": "ana", "03_change-requirements": "crs"}.get(area)
    if area == "06_design" and name.startswith("06_design-review-"):
        return f"chd:{repo}/CHD-{name.removeprefix('06_design-review-')}"
    if (area, repo, name) == ("09_test-spec", "cross", "09_test-spec-cross-review.md"):
        return "tsp:cross"
    kind = {(SPECOUT_DIR, "04_specout-review.md"): "spo", ("05_architecture", "05_architecture-review.md"): "dsn",
            ("09_test-spec", "09_test-spec-review.md"): "tsp"}.get((area, name))
    return f"{kind}:{repo}" if kind else None


def _dropped_reviews(root: Path, step: str, names: set, prefixes: tuple) -> list:
    """取り消しの指定に当たるレビューファイル（単位の記録が無いものも含む）。"""
    out = []
    for rel in _review_files(root, step):
        unit = f"review:{rel}"
        if any(n.split("#")[0] == unit for n in names) or any(unit.startswith(p) or p.startswith(unit) for p in prefixes):
            out.append(rel)
    return out


def _dsn_files(folder: Path) -> list:
    """`DSN(repo)`（索引・案・比較）。索引とレビューの対象（比較か案A）がそろっていなければ空。"""
    for index in sorted(folder.glob("DSN-*.md")):
        approaches = sorted(folder.glob(f"{index.stem}-approach-*.md"))
        comparison = folder / f"{index.stem}-comparison.md"
        if comparison.is_file() or folder / f"{index.stem}-approach-A.md" in approaches:
            return [index, *approaches, *([comparison] if comparison.is_file() else [])]
    return []


def _artifact_files(root: Path, step: str, review: str) -> list:
    """工程5・6a のレビューが見る成果物の相対パス（そろっていなければ空）。"""
    folder, unit = (root / review).parent.parent, _artifact_unit(review)
    if unit is None:
        return []
    files = _dsn_files(folder) if step == "5" else [folder / unit.rpartition("/")[2]]
    return [p.relative_to(root).as_posix() for p in files if p.is_file()]


def _evidence(root: Path, step: str, old: dict) -> list:
    """証拠にするレビューの (成果物の単位, 出力の相対パス, レビューファイル, 回数)。"""
    out = []
    for rel in _review_files(root, step):
        if rel.split("/")[1] == "cross" or rel in old and old[rel] is None:  # 控えたときに読めなかったもの
            continue
        files = _artifact_files(root, step, rel)
        if not files:
            continue
        mark = _review_mark(root / rel)
        if not mark["round"] or old.get(rel) == mark:
            continue
        if REVIEW_BY_AI_RE.search((root / rel).read_text(encoding="utf-8")):
            out.append((_artifact_unit(rel), files, rel, mark["round"]))
    return out


def _recover(root: Path, step: str, data: dict) -> list:
    """漏れた記録を data に補い、補った単位の名前を返す。決まりは procedures/resume-units.md「漏れた記録」。"""
    old = data.get("old_reviews")
    if step not in RECOVER_DIRS or not isinstance(old, dict) or any(u["unit"].startswith("gate:") for u in data["units"]):
        return []
    done = {u["unit"] for u in data["units"] if u["state"] == "done"}
    last = {rel: sha for u in data["units"] if u["state"] == "done" for rel, sha in u["outputs"].items()}
    artifacts, fixes, removed = [], [], set()

    def unit(name, state, outputs):
        return {"unit": name, "state": state, "outputs": outputs, "inputs": {}, "input_dirs": {}, "notes": None}

    def now(rels):
        return {rel: _sha256(root / rel) for rel in rels}

    for name, files, review, n in _evidence(root, step, old):
        loop = f"review:{review}"
        units = [(u["unit"], u["state"], re.fullmatch(r"#([rf])(\d+)", u["unit"][len(loop):]))
                 for u in data["units"] if u["unit"].startswith(loop)]
        if name not in done:
            if step == "6a" and "batch-plan" not in done:
                continue
            # 今の内容で記録すると、記録の後の人の直しが見えなくなる。残った「レビュー済み」で飛ばさないよう、すべて除く
            artifacts.append(unit(name, "done", now(files)))
            removed |= {u for u, _, _ in units}
        else:
            if any(state == "done" and (m is None or int(m.group(2)) >= n)
                   or state == "begun" and m and m.group(1) == "f" and int(m.group(2)) >= n for _, state, m in units):
                continue
            removed |= {u for u, state, _ in units if state == "begun"}
        findings = open_findings(root / review)
        outputs = now([*files, review])
        if findings == (0, 0):
            fixes.append(unit(f"{loop}#f{n}", "done", {**outputs, **{r: last[r] for r in outputs if r in last}}))
        else:
            fixes.append(unit(f"{loop}#f{n}", "begun", outputs))

    kind, cross_unit = ("dsn", "cross-dsn") if step == "5" else ("chd", "cross-chd")
    folder = root / RECOVER_DIRS[step] / "cross"
    cross = [p.relative_to(root).as_posix() for p in sorted(folder.glob(f"{kind.upper()}-*-cross.md"))]
    if cross and cross_unit not in done and any(u.startswith(f"{kind}:") for u in [*done, *(a["unit"] for a in artifacts)]):
        artifacts.insert(0, unit(cross_unit, "done", now(cross)))
        removed |= {u["unit"] for u in data["units"] if u["unit"].startswith(f"review:{RECOVER_DIRS[step]}/cross/")}
    data["units"] = [u for u in data["units"] if u["unit"] not in removed]
    for u in [*artifacts, *fixes]:
        _put(data, u)
    return [u["unit"] for u in [*artifacts, *fixes]]


def recoverable_units(cr_path, step: str) -> list:
    """補える単位の名前（書かない）。"""
    data, _ = load(cr_path, step)
    return _recover(Path(cr_path), step, data) if data is not None else []


def _record_unfinished(root: Path, step: str, data: dict) -> list:
    """記録の無い、終わっていないレビューの修正 `#f{n}` を begin の状態で足す。漏れた成果物の単位も足す（足さないと、続きを終えた後に
    引数の無い recover が、そのレビューの記録を除いてしまう）。ほかの単位は変えない。足した単位の名前を返す。"""
    added = []
    for r in _unrecorded_reviews(root, step, data, [u for u in data["units"] if _alive(root, u)]):
        units = [(r["unit"], "done", r["files"])] if r["leaked"] else []
        for name, state, files in [*units, (f"review:{r['review']}#f{r['round']}", "begun", [*r["files"], r["review"]])]:
            _put(data, {"unit": name, "state": state, "outputs": {rel: _sha256(root / rel) for rel in files},
                        "inputs": {}, "input_dirs": {}, "notes": None})
            added.append(name)
    return added


def cmd_recover(args) -> dict:
    root = Path(args.cr_path)
    data = _load_for_write(root, args.step)
    if args.unfinished:
        added = _record_unfinished(root, args.step, data)
        if added:
            _save(root, args.step, data)
        return {"recovered": added, **compute_status(root, args.step)[0]}
    try:
        recovered = _recover(root, args.step, data)
    except ValueError as e:
        raise ResumeError(f"レビューファイルを読めないため、補いませんでした: {e}")
    if recovered:
        _save(root, args.step, data)
    return {"recovered": recovered, **compute_status(root, args.step)[0]}


def cmd_check_reviews(args) -> dict:
    out = compute_status(args.cr_path, args.step)[0]
    if out["broken"]:
        print("⚠️ 再開の記録が読めないため、AI レビューが終わったかを確かめられません", file=sys.stderr)
    return {"unfinished_reviews": out["unfinished_reviews"]}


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
    p.add_argument("--outputs", nargs="*", default=[])
    p.add_argument("--notes-stdin", action="store_true")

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
    p.add_argument("--unit", nargs="+", default=[])
    p.add_argument("--unit-prefix", nargs="+", default=[])

    p = add("backup", cmd_backup)
    p.add_argument("--copy", action="store_true")
    p.add_argument("--files", nargs="+", required=True)

    p = add("recover", cmd_recover)
    p.add_argument("--unfinished", action="store_true",
                   help="記録の無い、終わっていない AI レビューだけを、修正の途中として記録する（工程2〜6a・9）")
    add("check-reviews", cmd_check_reviews)

    add("clear", cmd_clear)

    p = sub.add_parser("digest")
    p.add_argument("--base", required=True)
    p.add_argument("--files-stdin", action="store_true", required=True)
    p.set_defaults(func=cmd_digest)
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    given = getattr(args, "step", None)
    step = RECORD_STEPS.get(given, given)
    try:
        if args.func is not cmd_digest:
            _check_cr_path(args.cr_path)
        if step != given:
            if args.func in (cmd_init, cmd_clear):
                raise UsageError(f"工程{given} の作業は工程{step} の記録に残します。"
                                 f"工程{step} の記録を作り直す・消すときだけ、--step {step} で実行してください")
            args.step = step
            print(f"⚠️ 工程{given} の作業は工程{step} の記録に残します（--step {step} として実行しました）", file=sys.stderr)
        result = args.func(args)
    except UsageError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    except (ResumeError, OSError) as e:
        hint = f"（--step {step}）" if step != given and isinstance(e, RecordError) else ""
        print(f"error: {e}{hint}", file=sys.stderr)
        return 1
    unfinished = result["unfinished_reviews"] if args.func is cmd_check_reviews else []
    print(json.dumps({"ok": not unfinished, **result}, ensure_ascii=False))
    if unfinished:
        print("\n".join(["AI のレビューと修正が終わっていません:", *unfinished_lines(unfinished)]), file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
