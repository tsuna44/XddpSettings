"""
chd_files.py — CHD（変更設計書）の内容ファイルの解決と Markdown の表の行の分割（import 専用のライブラリ）

`xddp-common/SKILL.md`「## Discover CHD Files」と同じロジック（インデックスファイルの
「## 2. UR別ファイル一覧」の表のリンクから内容ファイルを辿る。`cross` は分割しない単一ファイル）を
機械実装したもの。CLI は持たない。

呼び出し元（import する）:
  - `xddp-06-design/scripts/chd_sp_coverage.py`（名前 `resolve_chd_content_files`・`_split_row`・
    `_find_table_start`・`TM_HEADING`・`CHD_INDEX_TABLE_HEADING` をそのまま公開し直す。
    `chd_regression.py`・`chd_cochange.py`・`tools/harness/smoke_full.py` はその名前で使う）
  - `xddp-common/scripts/crs_dropped_refs.py`
"""

import re
from pathlib import Path

CHD_INDEX_TABLE_HEADING = "## 2. UR別ファイル一覧"
TM_HEADING = "## 4. トレーサビリティマトリクス"
MD_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")


def split_row(line: str) -> list:
    r"""Markdown の表の行をセルへ分割する。

    GFM ではセル内の `|` を `\|` でエスケープできる。CHD のトレーサビリティマトリクスの
    `仕様名` 列には CRS の SP タイトル由来のコード断片（C のビット OR・正規表現の選択）が
    入りうるため、エスケープを区切りとして数えない（数えると以降の列がずれる）。
    """
    if "|" not in line:
        return []
    return [p.strip().replace(r"\|", "|") for p in re.split(r"(?<!\\)\|", line)[1:-1]]


def find_table_start(lines: list, heading: str):
    """heading 行の直後から、最初に `|` で始まる行（表の行）のインデックスを返す。

    heading と表の間にガイダンスの引用文・空行が挟まってもよい。次の見出し（`## `・`### ` 等、
    階層によらない）に達しても表が無ければ None を返す（下位の節〔§4.1・§7.1〕の表を上位の節の
    表として読まないため）。
    """
    for i, line in enumerate(lines):
        if line.strip() == heading:
            j = i + 1
            while j < len(lines):
                s = lines[j].strip()
                if s.startswith("|"):
                    return j
                if re.match(r"#{1,6} ", s):
                    return None
                j += 1
            return None
    return None


def resolve_chd_content_files(design_dir: Path, repo: str, cr: str):
    """(インデックスファイル, 内容ファイルの一覧) を返す。

    `cross` は `{design_dir}/cross/CHD-{cr}-cross.md` の単一ファイル（無ければ (None, [])）。
    それ以外はインデックス `{design_dir}/{repo}/CHD-{cr}.md` の「## 2. UR別ファイル一覧」の表の
    リンク先（インデックスが無ければ (インデックスのパス, [])）。
    """
    if repo == "cross":
        f = design_dir / "cross" / f"CHD-{cr}-cross.md"
        if not f.exists():
            return None, []
        return f, [f]
    index_file = design_dir / repo / f"CHD-{cr}.md"
    if not index_file.exists():
        return index_file, []
    lines = index_file.read_text(encoding="utf-8").split("\n")
    start = find_table_start(lines, CHD_INDEX_TABLE_HEADING)
    content_files = []
    if start is not None:
        i = start
        while i < len(lines) and lines[i].strip().startswith("|"):
            for cell in split_row(lines[i]):
                for m in MD_LINK_RE.finditer(cell):
                    content_files.append((index_file.parent / m.group(1).strip()).resolve())
            i += 1
    return index_file, content_files
