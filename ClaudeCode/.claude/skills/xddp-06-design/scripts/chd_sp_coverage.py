"""
chd_sp_coverage.py — CRS×CHD トレーサビリティマトリクスの SP カバレッジ照合 CLI

CRS の SP（リスト項目）の ID（`EXPECTED_SP_IDS`。SPO 検査 F1・工程5 と同じく
`xddp-common/scripts/artifact_lint.py` の `crs_sp_ids` で読む）と、各リポジトリの CHD
（変更設計書）「## 4. トレーサビリティマトリクス」に記載された SP-ID（変更ファイル列が `-` でない行、
`COVERED_SP_IDS`）を突き合わせ、欠落 SP-ID（`MISSING`）を JSON で出力する。CHD ファイルの解決は
`xddp-common/SKILL.md`「## Discover CHD Files」と同じロジック（インデックスファイルの
「## 2. UR別ファイル一覧」テーブルから内容ファイルを辿る。`cross` は分割対象外の単一ファイル）を
機械実装したもの。

Usage:
  python3 chd_sp_coverage.py --crs CRS_PATH --design-dir DESIGN_DIR --repos repo1,repo2[,cross] --cr CR
  python3 chd_sp_coverage.py --crs CRS_PATH --design-dir DESIGN_DIR --repos repo1,repo2 --cr CR --list-only

Output: 成功時は stdout に JSON 1オブジェクト（{"ok": true, ...}）。
        失敗時は exit code 非0 + stderr にメッセージ。
"""

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "xddp-common" / "scripts"))

import artifact_lint  # noqa: E402
import chd_files  # noqa: E402


def _sp_id_re(cr: str) -> "re.Pattern":
    """CR 値からフル SP-ID パターンを構築する（CR の内部構造を仮定しない）。

    形式 B（CR 名前空間先頭）では SP-ID は `{CR}-SP-XXX-YYY.ZZZ`（例
    `CR-2026-970-SP-001-001.010`）。`re.escape(cr)` により CR がどんな形式でも
    安全に扱える。旧短縮形 `SP-001-001.001`（CR プレフィクスなし）はマッチせず、
    新形式厳格化（決定 1）により検出対象外となる。
    """
    return re.compile(rf"{re.escape(cr)}-SP-\d+-\d+\.\d+")


# CHD の内容ファイルの解決と表の行の分割は xddp-common/scripts/chd_files.py にある。
# chd_regression.py・chd_cochange.py・tools/harness/smoke_full.py がこのモジュールの名前で使うので残す。
CHD_INDEX_TABLE_HEADING = chd_files.CHD_INDEX_TABLE_HEADING
TM_HEADING = chd_files.TM_HEADING
MD_LINK_RE = chd_files.MD_LINK_RE
_split_row = chd_files.split_row
_find_table_start = chd_files.find_table_start
resolve_chd_content_files = chd_files.resolve_chd_content_files


def _err(msg: str) -> None:
    print(msg, file=sys.stderr)
    sys.exit(1)


def _split(raw: str) -> list:
    return [s.strip() for s in raw.split(",") if s.strip()]


def extract_expected_sp_ids(crs_path: Path, cr: str) -> list:
    """CRS の SP（リスト項目）の ID を返す。SPO 検査 F1・工程5 と同じ読み方（artifact_lint.crs_sp_ids）。"""
    if not crs_path.exists():
        _err(f"CRS ファイルが見つかりません: {crs_path}")
    return sorted(artifact_lint.crs_sp_ids(crs_path.read_text(encoding="utf-8").split("\n")))


def extract_covered_sp_ids(content_file: Path, cr: str) -> list:
    if not content_file.exists():
        return []
    lines = content_file.read_text(encoding="utf-8").split("\n")
    start = _find_table_start(lines, TM_HEADING)
    if start is None:
        return []
    sp_id_re = _sp_id_re(cr)
    covered = []
    i = start
    while i < len(lines) and lines[i].strip().startswith("|"):
        cells = _split_row(lines[i])
        if len(cells) >= 3:
            sp_id, changed_file = cells[0], cells[2]
            if changed_file != "-" and sp_id_re.fullmatch(sp_id):
                covered.append(sp_id)
        i += 1
    return covered


def cmd_run(args) -> None:
    design_dir = Path(args.design_dir)
    repos = _split(args.repos)
    by_repo = {}
    covered_all = set()
    for repo in repos:
        index_file, content_files = resolve_chd_content_files(design_dir, repo, args.cr)
        repo_covered = set()
        for cf in content_files:
            repo_covered.update(extract_covered_sp_ids(Path(cf), args.cr))
        covered_all.update(repo_covered)
        by_repo[repo] = {
            "chd_index": str(index_file) if index_file else None,
            "content_files": [str(f) for f in content_files],
            "covered": sorted(repo_covered),
        }

    if args.list_only:
        print(json.dumps({"ok": True, "by_repo": by_repo}, ensure_ascii=False))
        return

    if not args.crs:
        _err("--crs は --list-only 指定時以外は必須です")
    expected = extract_expected_sp_ids(Path(args.crs), args.cr)
    missing = sorted(set(expected) - covered_all)
    print(json.dumps({
        "ok": True,
        "expected": expected,
        "covered": sorted(covered_all),
        "missing": missing,
        "by_repo": by_repo,
    }, ensure_ascii=False))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--crs", required=False, default=None)
    parser.add_argument("--design-dir", required=True)
    parser.add_argument("--repos", required=True)
    parser.add_argument("--cr", required=True)
    parser.add_argument("--list-only", action="store_true")
    parser.set_defaults(func=cmd_run)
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
