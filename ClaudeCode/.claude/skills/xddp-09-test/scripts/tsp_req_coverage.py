"""
tsp_req_coverage.py — 要求書（REQ）の「4.2 結合テスト」のテスト要求と、テスト仕様書（TSP）の
「3.5 要求書のテスト要求」の対応を照合する（工程9 の網羅の検査）

標準ライブラリのみに依存する。節の解析は xddp-common/scripts/md_sections.py を使う。

Usage:
  python3 tsp_req_coverage.py check --cr-path C --cr CR

出力（stdout の JSON 1オブジェクト）:
  REQUIREMENTS  `{C}/01_requirements/REQ-{CR}.md` の、見出しの文字列（norm 後）が `4.2 結合テスト` の節
                （xddp_req_assist.py の check-draft と同じ見つけ方）の中の見出しのうち、最も浅い段の見出しの
                一覧。値は `REQ 4.2 {小見出し}`。見出しが無く、プレースホルダー（`{…}`）を含む行・引用・空行・
                水平線（`---`・`***`・`___`）・HTML コメント・コードフェンスの行・「なし」以外の本文があれば
                `REQ 4.2` の1件。それも無ければ空。
  TSP_FILES     照合した TSP。`{C}/09_test-spec/{dir}/TSP-{CR}.md`（`{dir}` は cross 以外）と
                `{C}/09_test-spec/cross/TSP-{CR}-cross.md` のうち、あるもの。
  MISSING       REQUIREMENTS のうち、どの TSP の「3.5 要求書のテスト要求」の表の「対応するテスト要求」列にも
                現れないもの（norm で比べる。セルの中の `<br>` は複数の値の区切り、バッククォートは無視する）。
  UNKNOWN_REFS  [{"tsp_file", "tc", "ref"}]。3.5 の「対応するテスト要求」のうち、REQUIREMENTS に無いもの。
  WARNINGS      REQ が無い・4.2 の節が無い・TSP が1つも無い・TSP に 3.5 の節が無い・3.5 に表も「なし」も無い・
                3.5 の表に「対応するテスト要求」の列が無い 等。止めずに返す。

終了コード: 0 = MISSING・UNKNOWN_REFS がともに空（WARNINGS はあってよい）
            1 = どちらかが空でない
            2 = 使用法エラー（argparse 既定）
"""

import argparse
import json
import re
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
SKILLS_ROOT = SCRIPT_DIR.parent.parent
sys.path.insert(0, str(SKILLS_ROOT / "xddp-common" / "scripts"))
from md_sections import (  # noqa: E402
    CODE_SPAN_RE, PLACEHOLDER_RE, find_section, headings, norm, section_range, tables,
)

REQ_SECTION = "4.2 結合テスト"
REQ_PREFIX = "REQ 4.2"
TSP_SECTION = "3.5 要求書のテスト要求"
REF_COLUMN = "対応するテスト要求"
TC_COLUMN = "TC番号"
NONE_WORDS = {"なし", "（なし）", "(なし)", "- なし", "* なし"}
HR_RE = re.compile(r"^\s*([-*_])(\s*\1){2,}\s*$")


def _read_lines(path: Path):
    return path.read_text(encoding="utf-8").split("\n")


def _has_body(lines, start, end) -> bool:
    """見出しの無い 4.2 に、数えるべき本文があるか。"""
    in_comment = False
    for i in range(start, end):
        line = lines[i]
        s = line.strip()
        if in_comment:
            if "-->" in s:
                in_comment = False
            continue
        if s.startswith("<!--"):
            if "-->" not in s:
                in_comment = True
            continue
        if not s or s.startswith(">") or s.startswith("```") or HR_RE.match(s):
            continue
        if norm(s) in NONE_WORDS:
            continue
        if PLACEHOLDER_RE.search(CODE_SPAN_RE.sub("", s)):
            continue
        return True
    return False


def find_requirements(req_file: Path, warnings: list):
    if not req_file.is_file():
        warnings.append(f"REQ がありません: {req_file}")
        return []
    lines = _read_lines(req_file)
    heads = headings(lines)
    pos = find_section(lines, heads, REQ_SECTION)
    if pos is None:
        warnings.append(f"REQ に「{REQ_SECTION}」の節がありません: {req_file}")
        return []
    start, end = section_range(lines, heads, pos)
    level = heads[pos][1]
    subs = [h for h in heads if start <= h[0] < end and h[1] > level]
    if subs:
        top = min(h[1] for h in subs)
        return [f"{REQ_PREFIX} {norm(h[2])}" for h in subs if h[1] == top]
    return [REQ_PREFIX] if _has_body(lines, start, end) else []


def find_tsp_files(cr_path: Path, cr: str):
    base = cr_path / "09_test-spec"
    found = []
    if base.is_dir():
        for d in sorted(p for p in base.iterdir() if p.is_dir() and p.name != "cross"):
            f = d / f"TSP-{cr}.md"
            if f.is_file():
                found.append(f)
    cross = base / "cross" / f"TSP-{cr}-cross.md"
    if cross.is_file():
        found.append(cross)
    return found


def _split_refs(cell: str):
    out = []
    for part in re.split(r"<br\s*/?>", cell, flags=re.IGNORECASE):
        v = norm(part.replace("`", ""))
        if v:
            out.append(v)
    return out


def read_tsp_refs(tsp_file: Path, warnings: list):
    """[(tc, ref)]。"""
    lines = _read_lines(tsp_file)
    heads = headings(lines)
    pos = find_section(lines, heads, TSP_SECTION)
    if pos is None:
        warnings.append(f"TSP に「{TSP_SECTION}」の節がありません: {tsp_file}")
        return []
    start, end = section_range(lines, heads, pos)
    tbls = tables(lines, start, end)
    if not tbls:
        if not any(norm(lines[i]) in NONE_WORDS for i in range(start, end)):
            warnings.append(f"TSP の「{TSP_SECTION}」に表も「なし」もありません: {tsp_file}")
        return []
    pairs, seen_column = [], False
    for t in tbls:
        header = [norm(c) for c in t["header"]]
        if REF_COLUMN not in header:
            continue
        seen_column = True
        ri = header.index(REF_COLUMN)
        ti = header.index(TC_COLUMN) if TC_COLUMN in header else 0
        for _, cells in t["rows"]:
            ref_cell = cells[ri] if ri < len(cells) else ""
            tc = cells[ti] if ti < len(cells) else ""
            for ref in _split_refs(ref_cell):
                pairs.append((tc, ref))
    if not seen_column:
        warnings.append(f"TSP の「{TSP_SECTION}」の表に「{REF_COLUMN}」の列がありません: {tsp_file}")
    return pairs


def check(cr_path: Path, cr: str) -> dict:
    warnings = []
    reqs = find_requirements(cr_path / "01_requirements" / f"REQ-{cr}.md", warnings)
    tsps = find_tsp_files(cr_path, cr)
    if not tsps:
        warnings.append(f"TSP が1つもありません: {cr_path / '09_test-spec'}")
    req_set = {norm(r) for r in reqs}
    covered, unknown = set(), []
    for f in tsps:
        for tc, ref in read_tsp_refs(f, warnings):
            if ref in req_set:
                covered.add(ref)
            else:
                unknown.append({"tsp_file": str(f), "tc": tc, "ref": ref})
    missing = [r for r in reqs if norm(r) not in covered]
    return {
        "REQUIREMENTS": reqs,
        "TSP_FILES": [str(f) for f in tsps],
        "MISSING": missing,
        "UNKNOWN_REFS": unknown,
        "WARNINGS": warnings,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="REQ の 4.2 結合テストのテスト要求と、TSP の 3.5 の対応を照合する",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="終了コード: 0=MISSING・UNKNOWN_REFS がともに空 / 1=どちらかが空でない / 2=使用法エラー",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("check", help="照合して JSON を出す")
    p.add_argument("--cr-path", required=True, help="CR フォルダのパス")
    p.add_argument("--cr", required=True, help="CR 番号")
    args = parser.parse_args(argv)
    res = check(Path(args.cr_path), args.cr)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 1 if res["MISSING"] or res["UNKNOWN_REFS"] else 0


if __name__ == "__main__":
    sys.exit(main())
