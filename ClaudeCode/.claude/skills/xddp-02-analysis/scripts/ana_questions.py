"""
ana_questions.py — 要求分析メモ（ANA）§3 の質問の行を列挙し、人の回答と、本文に反映したかを扱う CLI

ANA の「## 3.」で始まる見出しから次の「## 」見出しの前までを §3 とし、§3 の最初の表を読む。
表には `#`・`確認要否`・`回答` の列が要る。`回答` 以外のセルに `{` を含む行（テンプレートの見本の行）は除く。
意味の判断を含まない決定的処理。`/xddp-02-analysis` が呼ぶ（Step B・B1.5・B1.6・B2）。

「確認要否」の値: `要確認`（未回答）／`回答済`（人が答えた）／`解釈A採用`（根拠があり尋ねない）。後ろに補足が続いてもよい。
「回答がある」とは、`回答` のセルが空・`未回答`・`—` のどれでもないこと。

本文に反映した回答は、ANA と同じフォルダの `work/ana-answers.json` に残す（{"answers": {"3": "解釈B"}}）。
無い・読めないときは、何も反映していないとみなす。

Usage:
  python3 ana_questions.py list           --ana-file ANA_PATH
  python3 ana_questions.py answer         --ana-file ANA_PATH --no N (--text TEXT | --text-stdin)
  python3 ana_questions.py sync           --ana-file ANA_PATH
  python3 ana_questions.py mark-reflected --ana-file ANA_PATH --nos N[,N...]

list:
  `確認要否` のセルが `要確認` か `回答済` で始まる行を列挙する。回答が無い行は answered=false。
  Output（stdout に JSON。終了コード 0・1 のとき）:
    {"ok": true, "unanswered_count": N, "pending": ["3", "7"],
     "questions": [{"no", "ur", "point", "a", "b", "answer", "answered"}, ...]}
    pending は、本文に未反映の回答の #（sync の pending と同じ）。list はファイルを変えない。
  Exit codes: 0=未回答なし（該当の行が無い場合を含む）／1=未回答あり／
              2=使用法の誤り・ファイルが無い・§3 や表や列が無い（stderr にメッセージ）

answer:
  `#` の列が --no と一致する行の `回答` のセルを、回答の文で置き換える。`確認要否` の先頭の `要確認` は `回答済` に変える
  （続く補足は残す。他の行・セル・表の外は変えない）。反映の記録にその # があれば消す（同じ答えでも、もう一度反映する）。
  回答の文は --text の値、または --text-stdin のときの標準入力の全文（どちらか一方を必ず指定する）。
  どちらの経路でも、前後の空白・改行を除き、文中の `|` を `\\|` に、改行（CR・LF）を空白に置き換える。
  Output（stdout に JSON）: {"ok": true, "no": "N", "answer": "…"}
  Exit codes: 0=書き込んだ／2=使用法の誤り・ファイルが無い・§3 や列が無い・--no の行が無い・回答が空
              （終了コード 2 のときファイルは変えない）

sync:
  回答があるのに `確認要否` が `要確認` で始まる行を `回答済` に直し（直す行が無ければ ANA を書き換えない）、
  回答がある行（`確認要否` の値によらない）のうち、反映の記録に無いか、記録と回答の文が違う行を返す。
  Output（stdout に JSON）: {"ok": true, "synced": ["3"], "pending": ["3", "7"]}
  Exit codes: 0=成功（該当なしを含む）／2=使用法の誤り・ファイルが無い・§3 や表や列が無い（ファイルは変えない）

mark-reflected:
  --nos の行の今の回答の文を、反映の記録に書く。
  Output（stdout に JSON）: {"ok": true, "marked": ["3", "7"]}
  Exit codes: 0=書き込んだ／2=使用法の誤り・ファイルが無い・# の行が無い・回答が無い（何も書かない）
"""

import argparse
import json
import re
import sys
from pathlib import Path

UNANSWERED_VALUES = {"", "未回答", "—"}
ASK_LABEL = "要確認"
ANSWERED_LABEL = "回答済"
REFLECTED_FILE = Path("work") / "ana-answers.json"
REQUIRED_COLUMNS = ("#", "確認要否", "回答")
SECTION3_RE = re.compile(r"^## 3\.")
H2_RE = re.compile(r"^## ")
CELL_SPLIT_RE = re.compile(r"(?<!\\)\|")


class AnaError(Exception):
    pass


class _UsageError(Exception):
    pass


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        raise _UsageError(message)


def _raw_segments(line: str) -> list:
    """表の行を `|` で分割した生の区切り（先頭・末尾の外側を含む）を返す。"""
    return CELL_SPLIT_RE.split(line.rstrip("\n"))


def _cells(line: str) -> list:
    segs = _raw_segments(line)
    return [c.strip().replace("\\|", "|") for c in segs[1:-1]]


def _is_separator(line: str) -> bool:
    cells = _cells(line)
    return bool(cells) and all(re.fullmatch(r":?-+:?", c) for c in cells)


def find_table(lines: list) -> dict:
    """§3 の最初の表を探す。戻り値: {"header": [...], "rows": [(line_index, cells), ...]}"""
    start = None
    for i, line in enumerate(lines):
        if SECTION3_RE.match(line):
            start = i + 1
            break
    if start is None:
        raise AnaError("ANA に「## 3.」の見出し（曖昧性・不明点の抽出）がありません")
    end = len(lines)
    for i in range(start, len(lines)):
        if H2_RE.match(lines[i]):
            end = i
            break
    i = start
    while i < end and not lines[i].strip().startswith("|"):
        i += 1
    if i >= end:
        raise AnaError("ANA §3 に表がありません")
    header = _cells(lines[i])
    missing = [c for c in REQUIRED_COLUMNS if c not in header]
    if missing:
        raise AnaError("ANA §3 の表に次の列がありません: " + ", ".join(missing))
    i += 1
    if i < end and _is_separator(lines[i]):
        i += 1
    rows = []
    while i < end and lines[i].strip().startswith("|"):
        rows.append((i, _cells(lines[i])))
        i += 1
    return {"header": header, "rows": rows}


def _get(cells: list, header: list, name: str) -> str:
    idx = header.index(name) if name in header else -1
    return cells[idx] if 0 <= idx < len(cells) else ""


def _get_any(cells: list, header: list, names: tuple) -> str:
    for n in names:
        if n in header:
            return _get(cells, header, n)
    return ""


def _real_rows(table: dict):
    answer_col = table["header"].index("回答")
    for line_idx, cells in table["rows"]:
        if any("{" in c for i, c in enumerate(cells) if i != answer_col):
            continue
        yield line_idx, cells


def list_questions(lines: list, pending: list) -> dict:
    table = find_table(lines)
    header = table["header"]
    questions = []
    for _, cells in _real_rows(table):
        if not _get(cells, header, "確認要否").startswith((ASK_LABEL, ANSWERED_LABEL)):
            continue
        answer = _get(cells, header, "回答")
        questions.append({
            "no": _get(cells, header, "#"),
            "ur": _get(cells, header, "該当UR"),
            "point": _get(cells, header, "曖昧な点"),
            "a": _get_any(cells, header, ("想定される解釈A", "解釈A")),
            "b": _get_any(cells, header, ("想定される解釈B", "解釈B")),
            "answer": answer,
            "answered": answer not in UNANSWERED_VALUES,
        })
    return {
        "ok": True,
        "unanswered_count": sum(1 for q in questions if not q["answered"]),
        "pending": pending,
        "questions": questions,
    }


def normalize_answer(text: str) -> str:
    t = text.strip()
    t = t.replace("\r\n", " ").replace("\r", " ").replace("\n", " ")
    t = t.replace("|", "\\|")
    return t


def _mark_answered(segs: list, header: list) -> bool:
    """「確認要否」の先頭の `要確認` を `回答済` に変える（続く補足は残す）。変えたら True。"""
    col = header.index("確認要否") + 1
    if col >= len(segs) - 1 or not segs[col].strip().startswith(ASK_LABEL):
        return False
    segs[col] = segs[col].replace(ASK_LABEL, ANSWERED_LABEL, 1)
    return True


def _join(segs: list, line: str) -> str:
    return "|".join(segs) + ("\n" if line.endswith("\n") else "")


def write_answer(lines: list, no: str, text: str) -> tuple:
    """回答を書き込んだ新しい行のリストと、書き込んだ回答の文を返す。"""
    answer = normalize_answer(text)
    if not answer:
        raise AnaError("回答が空です")
    table = find_table(lines)
    header = table["header"]
    target = None
    for line_idx, cells in _real_rows(table):
        if _get(cells, header, "#") == no:
            target = line_idx
            break
    if target is None:
        raise AnaError(f"ANA §3 の表に # が {no} の行がありません")
    line = lines[target]
    segs = _raw_segments(line)
    col = header.index("回答") + 1  # segs[0] は先頭の `|` より前
    if col >= len(segs) - 1:
        raise AnaError(f"# {no} の行に「回答」のセルがありません")
    segs[col] = f" {answer} "
    _mark_answered(segs, header)
    new_lines = list(lines)
    new_lines[target] = _join(segs, line)
    return new_lines, answer


def answered_rows(lines: list) -> list:
    """回答がある行の [(行の位置, #, 回答), ...]。"""
    table = find_table(lines)
    header = table["header"]
    rows = [(i, _get(cells, header, "#"), _get(cells, header, "回答")) for i, cells in _real_rows(table)]
    return [r for r in rows if r[2] not in UNANSWERED_VALUES]


def sync_labels(lines: list) -> tuple:
    """回答がある `要確認` の行を `回答済` に直した行のリストと、直した # の一覧を返す。"""
    header = find_table(lines)["header"]
    new_lines, synced = list(lines), []
    for idx, no, _ in answered_rows(lines):
        segs = _raw_segments(lines[idx])
        if _mark_answered(segs, header):
            new_lines[idx] = _join(segs, lines[idx])
            synced.append(no)
    return new_lines, synced


def load_reflected(ana_path: Path) -> dict:
    try:
        data = json.loads((ana_path.parent / REFLECTED_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    answers = data.get("answers") if isinstance(data, dict) else None
    return answers if isinstance(answers, dict) else {}


def pending_nos(ana_path: Path, lines: list) -> list:
    """回答があるのに、反映の記録に無いか、記録と回答の文が違う行の # の一覧。"""
    reflected = load_reflected(ana_path)
    return [no for _, no, answer in answered_rows(lines) if reflected.get(no) != answer]


def save_reflected(ana_path: Path, answers: dict) -> None:
    path = ana_path.parent / REFLECTED_FILE
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"answers": answers}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except OSError as e:
        raise AnaError(f"反映の記録を書けませんでした: {e}")


def mark_reflected(ana_path: Path, lines: list, raw_nos: str) -> list:
    nos = list(dict.fromkeys(n.strip() for n in raw_nos.split(",") if n.strip()))
    if not nos:
        raise AnaError("--nos に # を指定してください")
    current = {no: answer for _, no, answer in answered_rows(lines)}
    missing = [n for n in nos if n not in current]
    if missing:
        raise AnaError("ANA §3 に行が無いか、回答がありません: # " + ", ".join(missing))
    save_reflected(ana_path, {**load_reflected(ana_path), **{n: current[n] for n in nos}})
    return nos


def _read_lines(path: Path) -> list:
    if not path.is_file():
        raise AnaError(f"ANA ファイルが見つかりません: {path}")
    try:
        return path.read_text(encoding="utf-8").splitlines(keepends=True)
    except (OSError, UnicodeDecodeError) as e:
        raise AnaError(f"ANA を読めませんでした: {e}")


def main(argv=None) -> int:
    parser = _Parser(description="ANA §3 の質問の行の列挙、回答の書き込み、反映の記録",
                     epilog=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd")
    p_list = sub.add_parser("list", help="「要確認」「回答済」の行と、未反映の回答の # を JSON で返す")
    p_list.add_argument("--ana-file", required=True)
    p_ans = sub.add_parser("answer", help="指定した行に回答を書く")
    p_ans.add_argument("--ana-file", required=True)
    p_ans.add_argument("--no", required=True, help="# の列の値")
    p_ans.add_argument("--text", help="回答の文")
    p_ans.add_argument("--text-stdin", action="store_true", help="回答の文を標準入力から読む")
    p_sync = sub.add_parser("sync", help="「確認要否」を回答に合わせ、本文に未反映の回答の # を返す")
    p_sync.add_argument("--ana-file", required=True)
    p_mark = sub.add_parser("mark-reflected", help="指定した行の今の回答を、反映済みとして記録する")
    p_mark.add_argument("--ana-file", required=True)
    p_mark.add_argument("--nos", required=True, help="# の列の値（カンマ区切り）")
    try:
        args = parser.parse_args(argv)
    except _UsageError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if args.cmd is None:
        parser.print_usage(sys.stderr)
        print("error: サブコマンド（list・answer・sync・mark-reflected）を指定してください", file=sys.stderr)
        return 2
    path = Path(args.ana_file)
    try:
        lines = _read_lines(path)
        if args.cmd == "list":
            result = list_questions(lines, pending_nos(path, lines))
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0 if result["unanswered_count"] == 0 else 1
        if args.cmd == "sync":
            new_lines, synced = sync_labels(lines)
            if synced:
                path.write_text("".join(new_lines), encoding="utf-8")
            print(json.dumps({"ok": True, "synced": synced, "pending": pending_nos(path, new_lines)},
                             ensure_ascii=False))
            return 0
        if args.cmd == "mark-reflected":
            print(json.dumps({"ok": True, "marked": mark_reflected(path, lines, args.nos)}, ensure_ascii=False))
            return 0
        if (args.text is None) == (not args.text_stdin):
            print("error: --text と --text-stdin のどちらか一方を指定してください", file=sys.stderr)
            return 2
        text = sys.stdin.read() if args.text_stdin else args.text
        new_lines, answer = write_answer(lines, args.no.strip(), text)
        reflected = load_reflected(path)
        if reflected.pop(args.no.strip(), None) is not None:  # ANA より先に消す（間で止まっても反映が抜けない）
            save_reflected(path, reflected)
        path.write_text("".join(new_lines), encoding="utf-8")
        print(json.dumps({"ok": True, "no": args.no.strip(), "answer": answer}, ensure_ascii=False))
        return 0
    except AnaError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
