r"""
md_sections.py — Markdown の節・見出し・プレースホルダーの解析（共通ライブラリ）

`xddp_req_assist.py`（xddp-01-req-assist）と `tsp_req_coverage.py`（xddp-09-test）が import して使う。
コマンドラインからは使わない。標準ライブラリのみに依存する。

関数:
  headings(lines)                    [(idx, level, text)]。コードフェンスの中の行は見出しとみなさない。
  section_range(lines, heads, pos)   heads[pos] の節の本文の (start, end)。同じか浅い段の次の見出しの手前まで。
  placeholders(lines, start, end)    [{"line", "text"}]。`{…}` の残り。コードフェンス・引用（`>`）・
                                     コードスパン（`…`）の中は見ない。line は 1 始まり。
  norm(text)                         前後の空白を除き、連続する空白を1つにした文字列。
  find_section(lines, heads, title)  見出しの文字列（norm 後）が title（norm 後）と一致する最初の見出しの
                                     heads の位置。無ければ None。
  split_row(line)                    表の行のセルの一覧（前後の空白を除く。`\|` はセルの区切りにしない）。
  join_row(cells)                    セルの一覧から表の行の文字列を作る。
  tables(lines, start, end)          [start, end) の中の表の一覧。各要素は {"header": [...], "header_idx",
                                     "rows": [(idx, [cells])]}（区切りの行は除く）。コードフェンスの中は見ない。
"""

import re

HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
PLACEHOLDER_RE = re.compile(r"\{[^{}\n]+\}")
CODE_SPAN_RE = re.compile(r"`[^`\n]*`")


def headings(lines):
    """[(idx, level, text)]。コードフェンスの中は除く。"""
    out, fence = [], False
    for i, line in enumerate(lines):
        if line.strip().startswith("```"):
            fence = not fence
            continue
        if fence:
            continue
        m = HEADING_RE.match(line)
        if m:
            out.append((i, len(m.group(1)), m.group(2)))
    return out


def section_range(lines, heads, pos):
    """heads[pos] の節の本文の (start, end)。"""
    idx, level, _ = heads[pos]
    end = len(lines)
    for j in range(pos + 1, len(heads)):
        if heads[j][1] <= level:
            end = heads[j][0]
            break
    return idx + 1, end


def placeholders(lines, start, end):
    found, fence = [], False
    for i in range(start, end):
        line = lines[i]
        if line.strip().startswith("```"):
            fence = not fence
            continue
        if fence or line.lstrip().startswith(">"):
            continue
        body = CODE_SPAN_RE.sub("", line)
        for m in PLACEHOLDER_RE.finditer(body):
            found.append({"line": i + 1, "text": m.group(0)})
    return found


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip())


def find_section(lines, heads, title):
    want = norm(title)
    return next((k for k, h in enumerate(heads) if norm(h[2]) == want), None)


_SEP_CELL_RE = re.compile(r"^:?-+:?$")


def split_row(line: str):
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|") and not body.endswith("\\|"):
        body = body[:-1]
    cells, cur, i = [], [], 0
    while i < len(body):
        ch = body[i]
        if ch == "\\" and i + 1 < len(body) and body[i + 1] == "|":
            cur.append("\\|")
            i += 2
            continue
        if ch == "|":
            cells.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
        i += 1
    cells.append("".join(cur).strip())
    return cells


def join_row(cells) -> str:
    return "| " + " | ".join(cells) + " |"


def _is_sep(cells) -> bool:
    return bool(cells) and all(_SEP_CELL_RE.match(c.replace(" ", "")) for c in cells)


def tables(lines, start, end):
    out, cur, fence = [], None, False
    for i in range(start, end):
        line = lines[i]
        if line.strip().startswith("```"):
            fence = not fence
            cur = None
            continue
        if fence or not line.lstrip().startswith("|"):
            cur = None
            continue
        cells = split_row(line)
        if cur is None:
            cur = {"header": cells, "header_idx": i, "rows": []}
            out.append(cur)
        elif _is_sep(cells):
            continue
        else:
            cur["rows"].append((i, cells))
    return out
