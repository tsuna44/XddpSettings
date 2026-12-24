"""
crs_open_items.py — CRS の未決・要検討の項目と「5. 未決事項」の行を列挙する CLI

CRS（変更要求仕様書）の UR・SR・SP のステータスと「5. 未決事項」の表を `crs_model.parse_crs_md` で
読み、意味の判断なしに分類・列挙する決定的処理。工程3・5・6 の人レビューゲート、工程4 の完了の報告、
工程7 の開始時、`/xddp-status` が共通プロシージャ「Check Open Items」経由で呼ぶ。

Usage:
  python3 crs_open_items.py list --crs-file CRS_PATH

ステータスの分類（上から順に判定）:
  unfilled : `未決`・`要検討`・`懸念あり`・`確定` のうち2つ以上を含む（テンプレートの選択肢が残っている）
  open     : `未決` を含む
  review   : `要検討` を含む
  concern  : `懸念あり` を含む
  fixed    : `確定` を含む
  unset    : 空（ステータスの行が無い場合を含む）
  unknown  : それ以外

「5. 未決事項」の行のうち、いずれかのセルに `{` を含む行（見本の行）と、全てのセルが空とみなす値
（空文字列・`-`・`—`・`なし`・`（なし）`・`該当なし`）の行、「#」が空とみなす値で「項目」が
「なし」を表す文だけの行（`（未決事項なし）`・`特になし` 等）は数えない。「#」に番号がある行は項目名によらず数える。

open_count = 分類が open・review・unfilled の項目の数 ＋ 「5. 未決事項」の行の数

Output（stdout に JSON 1オブジェクト。終了コード 0・1 のとき）:
  {
    "ok": true,
    "open_count": N,
    "items":    [{"id", "level", "title", "class", "status", "kenen"}, ...],  # open・review・unfilled（CRS の出現順）
    "concerns": [{"id", "level", "title", "status", "kenen"}, ...],           # concern（参考。数えない）
    "section5": [{"no", "title", "content", "deadline"}, ...],
    "unset":    ["ID", ...]                                                   # unset・unknown（参考。数えない）
  }

Exit codes:
  0 : open_count が 0
  1 : open_count が 1 以上
  2 : 使用法の誤り、ファイルが無い・読めない、parse_crs_md が例外を投げた（親の無い UR・SR・SP 等）
      （stderr にメッセージ。stdout には何も出さない）
"""

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import crs_model  # noqa: E402

STATUS_WORDS = ("未決", "要検討", "懸念あり", "確定")
EMPTY_VALUES = {"", "-", "—", "なし", "（なし）", "該当なし"}
COUNTED_CLASSES = ("open", "review", "unfilled")
# 「項目」が「なし」を表す文だけの行（例: （未決事項なし）・特になし）
NONE_TITLE_RE = re.compile(r"^[（(]?\s*(未決(事項)?\s*[は：:]?\s*)?(特に)?(なし|無し|ありません|該当なし)\s*[）)]?$")


class _UsageError(Exception):
    pass


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        raise _UsageError(message)


def classify_status(status: str) -> str:
    s = (status or "").strip()
    if not s:
        return "unset"
    hits = [w for w in STATUS_WORDS if w in s]
    if len(hits) >= 2:
        return "unfilled"
    if "未決" in s:
        return "open"
    if "要検討" in s:
        return "review"
    if "懸念あり" in s:
        return "concern"
    if "確定" in s:
        return "fixed"
    return "unknown"


def _iter_items(urs):
    """CRS の出現順に (level, id, title, status, kenen) を返す。"""
    for ur in urs:
        yield "UR", ur.ur_id, ur.title, ur.status, ur.kenen
        for sp in ur.direct_sp_list:
            yield "SP", sp.sp_id, sp.title, sp.status, sp.kenen
        for sr in ur.sr_list:
            yield "SR", sr.sr_id, sr.title, sr.status, sr.kenen
            for sp in sr.sp_list:
                yield "SP", sp.sp_id, sp.title, sp.status, sp.kenen


def _is_real_pending_row(row) -> bool:
    cells = [str(c) for c in row]
    if any("{" in c for c in cells):
        return False
    if all(c.strip() in EMPTY_VALUES for c in cells):
        return False
    if cells[0].strip() in EMPTY_VALUES and NONE_TITLE_RE.match(cells[1].strip()):
        return False
    return True


def collect(crs_path: str) -> dict:
    data = crs_model.parse_crs_md(crs_path)
    items, concerns, unset = [], [], []
    for level, item_id, title, status, kenen in _iter_items(data["urs"]):
        cls = classify_status(status)
        if cls in COUNTED_CLASSES:
            items.append({"id": item_id, "level": level, "title": title,
                          "class": cls, "status": status, "kenen": kenen})
        elif cls == "concern":
            concerns.append({"id": item_id, "level": level, "title": title,
                             "status": status, "kenen": kenen})
        elif cls in ("unset", "unknown"):
            unset.append(item_id)
    section5 = [
        {"no": r[0], "title": r[1], "content": r[2], "deadline": r[3]}
        for r in data["pending"] if _is_real_pending_row(r)
    ]
    return {
        "ok": True,
        "open_count": len(items) + len(section5),
        "items": items,
        "concerns": concerns,
        "section5": section5,
        "unset": unset,
    }


def main(argv=None) -> int:
    parser = _Parser(description="CRS の未決・要検討の項目と「5. 未決事項」の行を列挙する（終了コード: 0=未決なし／1=未決あり／2=エラー）",
                     epilog=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd")
    p_list = sub.add_parser("list", help="未決の項目を JSON で列挙する")
    p_list.add_argument("--crs-file", required=True, help="CRS Markdown のパス")
    try:
        args = parser.parse_args(argv)
    except _UsageError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if args.cmd != "list":
        parser.print_usage(sys.stderr)
        print("error: サブコマンド list を指定してください", file=sys.stderr)
        return 2
    path = Path(args.crs_file)
    if not path.is_file():
        print(f"error: CRS ファイルが見つかりません: {path}", file=sys.stderr)
        return 2
    try:
        result = collect(str(path))
    except (OSError, UnicodeDecodeError, ValueError) as e:
        print(f"error: CRS を読めませんでした: {e}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["open_count"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
