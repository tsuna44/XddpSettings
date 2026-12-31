"""
tm_tests.py — TSP §4.1 から、TM のテストケース列と CRS §3.1 のテスト列を書く（工程10c）

標準ライブラリと xddp-common/scripts/md_tables.py だけに依存する。

Usage:
  python3 tm_tests.py sync --cr-path C --cr CR --repos r1,r2[,cross] --today YYYY-MM-DD

sync:
  読む: `{C}/09_test-spec/{repo}/TSP-{CR}.md`（cross は `cross/TSP-{CR}-cross.md`）の §4.1。セルが ○ を含む TC を、その SP の TC とする。
  書く: `{C}/03_change-requirements/TM-{CR}.md` §1 のテストケース列。`{repo}/TC-001` の形で `, ` 区切り。
        並びは、行のリポジトリ → --repos の順のほかのリポジトリ（cross は最後）。TC が無ければ `-`。
        `CRS-{CR}.md` §3.1 のテスト列。どれかの TSP に TC があれば ✅、無ければ ⬜。
  列の内容が変わったファイルだけを書き、版数を 0.1 上げて変更履歴を1行足す。
  stdout の JSON: {"ok", "tm_changed", "crs_changed", "uncovered", "missing_tsp", "errors"}
    uncovered    CRS §3.1 の SP のうち、どの TSP にも TC の無いもの
    missing_tsp  TSP の無いリポジトリ（飛ばして続ける）
    errors       失敗の理由（終了コード 1 のとき）

Exit codes: 0 = 成功／1 = TM・CRS が無い、TSP が1つも無い、TSP に §4.1 の表が無い、TM・CRS に対象の表・列が無い
（どれも、何も書かない）／2 = 使用法エラー
"""

import argparse
import json
import re
import sys
from pathlib import Path

SKILLS_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(SKILLS_ROOT / "xddp-common" / "scripts"))
import md_tables as mt  # noqa: E402

TC_COL_RE = re.compile(r"^TC-\S+$")
TM_HISTORY = "テストケース列を更新（TSP-{cr}より）"
CRS_HISTORY = "TM更新に伴い Section 3.1 のテスト列を更新"


class SyncError(Exception):
    """入力の誤り。何も書かずに終える。"""


def _read(path: Path) -> list:
    if not path.is_file():
        raise SyncError(f"ファイルがありません: {path}")
    return path.read_text(encoding="utf-8").split("\n")


def _table(path: Path, lines: list, rx, level: int, key: str):
    sec = mt.find_section(lines, rx, level, key)
    t = sec and mt.table_in(lines, *sec)
    if not t:
        raise SyncError(f"「{'#' * level} {key}」の表がありません: {path}")
    return t


def _col(path: Path, header: list, name: str) -> int:
    c = mt.col(header, name)
    if c is None:
        raise SyncError(f"表に「{name}」の列がありません: {path}")
    return c


def _row(line: str, width: int) -> list:
    cells = [c.strip() for c in mt.split_row(line)]
    return cells + [""] * (width - len(cells))


def _sp(cell: str, sp_re) -> str:
    m = sp_re.search(cell)
    return m.group(0) if m else ""


def tsp_path(cr_path: Path, cr: str, repo: str) -> Path:
    name = f"TSP-{cr}-cross.md" if repo == "cross" else f"TSP-{cr}.md"
    return cr_path / "09_test-spec" / repo / name


def read_matrix(path: Path, sp_re) -> dict:
    """TSP §4.1 の {SP: [TC]}（TC は列の順）。"""
    lines = _read(path)
    _, header, rows = _table(path, lines, mt.H3_NUM_RE, 3, "4.1")
    tc_cols = [(k, h.strip()) for k, h in enumerate(header) if TC_COL_RE.match(h.strip())]
    out = {}
    for r in rows:
        cells = _row(lines[r], len(header))
        sp = _sp(cells[0], sp_re)
        if sp:
            tcs = out.setdefault(sp, [])
            tcs.extend(tc for k, tc in tc_cols if "○" in cells[k] and tc not in tcs)
    return out


def sync(cr_path: Path, cr: str, repos: list, today: str) -> dict:
    sp_re = re.compile(rf"(?<![0-9A-Za-z]){re.escape(cr)}-SP-\d+(?:[-.]\d+)*")
    repos = [r for r in repos if r != "cross"] + (["cross"] if "cross" in repos else [])
    missing = [r for r in repos if not tsp_path(cr_path, cr, r).is_file()]
    if len(missing) == len(repos):
        raise SyncError(f"TSP が1つもありません: {', '.join(repos)}")
    matrix = {r: read_matrix(tsp_path(cr_path, cr, r), sp_re) for r in repos if r not in missing}

    tm_path = cr_path / "03_change-requirements" / f"TM-{cr}.md"
    tm = _read(tm_path)
    _, header, rows = _table(tm_path, tm, mt.H2_NUM_RE, 2, "1")
    c_sp, c_repo, c_tc = (_col(tm_path, header, n) for n in ("SP ID", "リポジトリ", "テストケース"))
    tm_changed = False
    for r in rows:
        cells = _row(tm[r], len(header))
        sp, own = _sp(cells[c_sp], sp_re), cells[c_repo].strip("`")
        if not sp:
            continue
        order = sorted(matrix, key=lambda x: x != own)   # 行のリポジトリを先頭にする（ほかの順は変えない）
        value = ", ".join(f"{repo}/{tc}" for repo in order for tc in matrix[repo].get(sp, [])) or "-"
        if cells[c_tc] != value:
            cells[c_tc] = value
            tm[r] = mt.join_row(cells)
            tm_changed = True

    crs_path = cr_path / "03_change-requirements" / f"CRS-{cr}.md"
    crs = _read(crs_path)
    _, header, rows = _table(crs_path, crs, mt.H3_NUM_RE, 3, "3.1")
    c_sp, c_test = (_col(crs_path, header, n) for n in ("仕様ID", "テスト"))
    crs_changed, uncovered = False, []
    for r in rows:
        cells = _row(crs[r], len(header))
        sp = _sp(cells[c_sp], sp_re)
        if not sp:
            continue
        covered = any(m.get(sp) for m in matrix.values())
        if not covered and sp not in uncovered:
            uncovered.append(sp)
        value = "✅" if covered else "⬜"
        if cells[c_test] != value:
            cells[c_test] = value
            crs[r] = mt.join_row(cells)
            crs_changed = True

    for path, lines, changed, text in ((tm_path, tm, tm_changed, TM_HISTORY.format(cr=cr)),
                                       (crs_path, crs, crs_changed, CRS_HISTORY)):
        if changed:
            mt.add_history(lines, text, today)
            path.write_text("\n".join(lines), encoding="utf-8")
    return {"ok": True, "tm_changed": tm_changed, "crs_changed": crs_changed,
            "uncovered": uncovered, "missing_tsp": missing, "errors": []}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="TM のテストケース列と CRS §3.1 のテスト列の更新",
                                     epilog="終了コード: 0=成功 1=入力の誤り（何も書かない） 2=使用法エラー")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("sync", help="TSP §4.1 から TM・CRS を更新する")
    p.add_argument("--cr-path", required=True)
    p.add_argument("--cr", required=True)
    p.add_argument("--repos", required=True, help="リポジトリ名のカンマ区切り（cross を含めてよい）")
    p.add_argument("--today", required=True)
    args = parser.parse_args(argv)
    repos = list(dict.fromkeys(r.strip() for r in args.repos.split(",") if r.strip()))
    if not repos:
        parser.error("--repos にリポジトリ名がありません")
    try:
        res, code = sync(Path(args.cr_path), args.cr, repos, args.today), 0
    except (SyncError, OSError, UnicodeDecodeError) as e:
        res, code = {"ok": False, "tm_changed": False, "crs_changed": False,
                     "uncovered": [], "missing_tsp": [], "errors": [str(e)]}, 1
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main())
