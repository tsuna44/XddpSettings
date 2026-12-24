"""
arch_sp_funcmap.py — CRS の SP-ID と funcmap の機能ID を照合する CLI（工程5 の SP-ID 照合チェック）

CRS（変更要求仕様書）の SP（リスト項目）の ID と、SPO の funcmap（`SPO-{CR}-funcmap.md`）の「機能ID」列の SP-ID を比べ、
過不足を JSON で出す。意味の判断を含まない決定的処理。

SP-ID は、工程4 の SPO 検査 F1 と同じ関数（`xddp-common/scripts/` の `crs_model.py` の `crs_sp_ids`・`artifact_lint.py` の `funcmap_sp_ids`）で読む。

Usage:
  python3 arch_sp_funcmap.py --crs CRS_PATH --funcmap FUNCMAP_PATH

Output（stdout。終了コード 0 のとき）:
  {"ok": true, "crs_count": N, "funcmap_table": bool, "funcmap_count": M,
   "missing": ["CRS にあって funcmap に無い ID", ...],   # CRS の出現順
   "extra":   ["funcmap にあって CRS に無い ID", ...]}   # funcmap の出現順
  funcmap に「機能ID」列の表が無いとき: funcmap_table は false、missing は CRS の全 SP-ID、extra は空。
  CRS から SP を1つも読めないとき: crs_count は 0、missing は空、extra は funcmap の全 SP-ID（照合できないかは呼び出し元が crs_count で判断する）。

Exit codes: 0=照合した（過不足の有無によらない）／2=使用法の誤り・ファイルが無い・読めない（stderr にメッセージ）
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "xddp-common" / "scripts"))

import artifact_lint  # noqa: E402
import crs_model  # noqa: E402


def compare(crs_path: str, funcmap_path: str) -> dict:
    crs = crs_model.crs_sp_ids(Path(crs_path).read_text(encoding="utf-8").split("\n"))
    has_table, fm = artifact_lint.funcmap_sp_ids(Path(funcmap_path).read_text(encoding="utf-8").split("\n"))
    return {"ok": True, "crs_count": len(crs), "funcmap_table": has_table, "funcmap_count": len(fm),
            "missing": [i for i in crs if i not in fm], "extra": [i for i in fm if i not in crs]}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="CRS の SP-ID と funcmap の機能ID を照合する",
                                     epilog=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--crs", required=True)
    parser.add_argument("--funcmap", required=True)
    args = parser.parse_args(argv)
    try:
        result = compare(args.crs, args.funcmap)
    except (OSError, UnicodeDecodeError) as e:
        print(f"error: 読めませんでした: {e}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
