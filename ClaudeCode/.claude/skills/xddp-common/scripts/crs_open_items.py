"""
crs_open_items.py — CRS の未決・要検討の項目と「5. 未決事項」の行を列挙し、一覧のファイルを書く CLI

CRS（変更要求仕様書）の UR・SR・SP のステータスと「5. 未決事項」の表を `crs_model.parse_crs_md` で
読み、意味の判断なしに分類・列挙する決定的処理。`list` は、工程3・5・6 の人レビューゲートで `xddp_gate_message.py` が、
工程4 の完了の報告、工程7 の開始時、`/xddp-status` では共通プロシージャ「Check Open Items」が呼ぶ。`write` は、CRS を書き換えた後の
共通プロシージャ「Regenerate CRS Excel」が呼ぶ。

Usage:
  python3 crs_open_items.py list --crs-file CRS_PATH
  python3 crs_open_items.py write --cr-path CR_PATH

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

list の出力（stdout に JSON 1オブジェクト。終了コード 0・1 のとき）:
  {
    "ok": true,
    "open_count": N,
    "items":    [{"id", "level", "title", "class", "status", "kenen"}, ...],  # open・review・unfilled（CRS の出現順）
    "concerns": [{"id", "level", "title", "status", "kenen"}, ...],           # concern（参考。数えない）
    "section5": [{"no", "title", "content", "deadline"}, ...],
    "unset":    ["ID", ...],                                                  # unset・unknown（参考。数えない）
    "ids":      ["ID か Q番号", ...],                                         # items・section5 の順（「#」が空の行は入れない）
    "note":     "人に示す完成した文",                                         # open_count が 0 なら空文字列。下の案内を含む
    "list_file": "PATH" | null                                                # write が書く一覧。無い・今の CRS と違うなら null
  }

工程4 の前の案内（`note` の2行目と、write が書く progress.md の行の末尾）:
  既存の処理に左右される未決は残せることを伝える。open_count が1以上、progress.md の工程4a の状態が `⬜` で始まる、
  開発モードが `new` でない（`xddp_config.resolve_dev_mode`）、の全部を満たすときだけ入れる。
  progress.md が無い・読めない、工程の表・工程4a の行が無いときは入れない（エラーにもしない）。
  CR フォルダは、list では CRS_PATH の2つ上とみなす。一覧のファイルには入れない（中身を CRS だけから決めるため）

write の動き（CR 番号は CR_PATH のフォルダ名）:
  1. `{CR_PATH}/03_change-requirements/open-items-{CR}.md` に全件を書く（0件でも書く）。中身は CRS だけから決まり、
     同じなら書き換えない（人レビューのゲートの変更検出に掛からないようにするため）
  2. `{CR_PATH}/progress.md` の「## 備考・メモ」の `❓ 未決の項目:` の行（常に1行以下。件数・一覧へのリンク・反映の方法）を今の件数にする。0件なら消す。
     progress.md が無い・書けないときは stderr に ⚠️ を出し、終了コードは 0 のまま
  stdout に `❓ 未決の項目: N 件。一覧: PATH`（0件なら `未決の項目はありません`）

list の終了コード:
  0 : open_count が 0
  1 : open_count が 1 以上
  2 : 下と同じ
write の終了コード:
  0 : 一覧を書いた（件数によらない）
  2 : 下と同じ、または一覧を書けない（このとき progress.md も変えない）
終了コード 2:
  使用法の誤り、ファイルが無い・読めない、parse_crs_md が例外を投げた（親の無い UR・SR・SP 等）
      （stderr にメッセージ。stdout には何も出さない）
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import crs_model  # noqa: E402
import xddp_config  # noqa: E402
import xddp_progress  # noqa: E402

STATUS_WORDS = ("未決", "要検討", "懸念あり", "確定")
EMPTY_VALUES = {"", "-", "—", "なし", "（なし）", "該当なし"}
COUNTED_CLASSES = ("open", "review", "unfilled")
CRS_DIR = "03_change-requirements"
PROGRESS_LINE_PREFIX = "❓ 未決の項目:"
VERSION_RE = re.compile(r"^\*\*版数[：:]\*\*\s*(\S+)", re.MULTILINE)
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


def _one_line(value) -> str:
    return re.sub(r"\s*(?:\r\n|\r|\n)\s*", " ", str(value or "").strip())


def _item_line(item: dict) -> str:
    status = "ステータス未記入" if item["class"] == "unfilled" else _one_line(item["status"])
    kenen = _one_line(item["kenen"])
    return f"- {item['id']}（{status}）{_one_line(item['title'])}" + (f"：{kenen}" if kenen else "")


def _row_text(row: dict) -> str:
    """「5. 未決事項」の1行の `{no}：{title} — {content}`。空とみなす欄は区切りごと省く。"""
    no, title, content = (_one_line(row[k]) for k in ("no", "title", "content"))
    body = " — ".join(v for v in (title, content) if v not in EMPTY_VALUES)
    return "：".join(v for v in (no, body) if v not in EMPTY_VALUES)


def build_ids(data: dict) -> list:
    return [i["id"] for i in data["items"]] + [
        _one_line(r["no"]) for r in data["section5"] if _one_line(r["no"]) not in EMPTY_VALUES]


def can_defer(cr_path: Path) -> bool:
    """既存の処理に左右される未決を、工程4 の後まで残せるか（工程4a が未着手で、新規開発でない）。"""
    try:
        lines = (cr_path / "progress.md").read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return False
    # xddp_progress._find_row は表・行が無いと終了コード 1 で止まるので使わない（list の 1 は「未決あり」）
    rows = (xddp_progress._split_row(line) for line in lines if line.startswith("|"))
    state = next((r[3] for r in rows if len(r) > 3 and r[0] == "4a"), "")
    if not state.startswith("⬜"):
        return False
    try:
        config = xddp_config.find_config(cr_path.resolve())
        root = config.parent if config else cr_path
        return xddp_config.resolve_dev_mode(root, cr_path)["DEVELOPMENT_MODE"] != "new"
    except (OSError, UnicodeDecodeError):
        return False


def build_note(data: dict, cr: str, defer: bool) -> str:
    if data["open_count"] == 0:
        return ""
    guide = ("既存の処理に左右される未決は、今決めずに残せます。工程4 で母体を調べた後に決めて、"
             f"`/xddp-revise {cr} req` で反映できます。")
    return "\n".join(
        [f"⚠️ 変更要求仕様書に未決の項目が {data['open_count']} 件あります（決めるのは人です）:"]
        + ([guide] if defer else [])
        + [_item_line(i) for i in data["items"]]
        + [f"- 未決事項 {_row_text(r)}" for r in data["section5"]])


def render_list(data: dict, crs_path: Path) -> str:
    """一覧のファイルの本文。CRS の内容だけから決まる（日時等を入れない）。"""
    cr = crs_path.stem[len("CRS-"):]
    m = VERSION_RE.search(crs_path.read_text(encoding="utf-8"))
    version = f"（版数 {m.group(1)}）" if m else ""
    lines = [
        f"# 未決の項目（{cr}）", "",
        f"> {crs_path.name}{version}からスクリプトが作った一覧。直接編集しない。CRS を直した後は、次に作り直すまで前の内容のまま。",
        f"> 決まったものは `/xddp-revise {cr} req` で CRS に反映できる。", "",
    ]
    if data["open_count"] == 0:
        return "\n".join(lines + ["未決の項目はありません。"]) + "\n"
    rows = []
    for r in data["section5"]:
        deadline = _one_line(r["deadline"])
        rows.append(f"- {_row_text(r)}" + (f"（対応期限: {deadline}）" if deadline not in EMPTY_VALUES else ""))
    lines += [f"全 {data['open_count']} 件", "",
              f"## 要求・仕様（{len(data['items'])} 件）", "",
              *([_item_line(i) for i in data["items"]] or ["（なし）"]), "",
              f"## 5. 未決事項（{len(rows)} 件）", "", *(rows or ["（なし）"])]
    return "\n".join(lines) + "\n"


def list_path_of(crs_path: Path) -> Path:
    return crs_path.with_name(f"open-items-{crs_path.stem[len('CRS-'):]}.md")


def current_list_file(data: dict, crs_path: Path):
    """一覧のファイルが今の CRS から作った内容と同じならそのパス。無い・違う・読めないなら None。"""
    if not crs_path.stem.startswith("CRS-"):
        return None
    path = list_path_of(crs_path)
    try:
        return str(path) if path.read_text(encoding="utf-8") == render_list(data, crs_path) else None
    except (OSError, UnicodeDecodeError):
        return None


def _write_text(path: Path, text: str) -> None:
    """書きかけを残さないよう、同じフォルダの一時ファイルに書いてから置き換える。"""
    tmp = path.with_name(f".{path.name}.tmp")
    try:
        tmp.write_text(text, encoding="utf-8", newline="\n")
        os.replace(tmp, path)
    except OSError:
        tmp.unlink(missing_ok=True)
        raise


def update_progress_line(progress: Path, count: int, link: str, cr: str, defer: bool) -> None:
    """progress.md の `❓ 未決の項目:` の行を今の件数にする（0件なら消す）。変わらなければ書かない。"""
    text = progress.read_text(encoding="utf-8")
    lines = text.split("\n")
    new = f"{PROGRESS_LINE_PREFIX} {count} 件（[一覧]({link})）。決まったら `/xddp-revise {cr} req` で反映" if count else None
    if new is not None and defer:
        new += "。既存の処理に左右されるものは、今決めずに残し、工程4 で母体を調べた後に決めてよい"
    start, end = xddp_progress._find_section_bounds(lines, xddp_progress.NOTES_HEADING)
    at = next((i for i in range(start or 0, end or 0) if lines[i].strip().startswith(PROGRESS_LINE_PREFIX)), None)
    xddp_progress._remove_note_lines(lines, lambda line: line.startswith(PROGRESS_LINE_PREFIX))
    if new is not None:
        if at is None:
            _, at = xddp_progress._ensure_notes_section(lines)
        lines.insert(at, new)
    result = "\n".join(lines)
    if result != text:
        _write_text(progress, result if result.endswith("\n") else result + "\n")


def cmd_write(cr_path: Path) -> int:
    cr = cr_path.resolve().name
    crs_path = cr_path / CRS_DIR / f"CRS-{cr}.md"
    if not crs_path.is_file():
        print(f"error: CRS ファイルが見つかりません: {crs_path}", file=sys.stderr)
        return 2
    out = list_path_of(crs_path)
    try:
        data = collect(str(crs_path))
        text = render_list(data, crs_path)
        if not out.is_file() or out.read_bytes() != text.encode("utf-8"):
            _write_text(out, text)
    except (OSError, UnicodeDecodeError, ValueError) as e:
        print(f"error: 未決の一覧を作れませんでした: {e}", file=sys.stderr)
        return 2
    count = data["open_count"]
    try:
        update_progress_line(cr_path / "progress.md", count, f"{CRS_DIR}/{out.name}", cr, can_defer(cr_path))
    except (OSError, UnicodeDecodeError) as e:
        print(f"⚠️ progress.md に未決の件数を書けませんでした: {e}", file=sys.stderr)
    print(f"{PROGRESS_LINE_PREFIX} {count} 件。一覧: {out}" if count else "未決の項目はありません")
    return 0


def main(argv=None) -> int:
    parser = _Parser(description="CRS の未決・要検討の項目と「5. 未決事項」の行を列挙する、一覧のファイルを書く",
                     epilog=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd")
    p_list = sub.add_parser("list", help="未決の項目を JSON で列挙する")
    p_list.add_argument("--crs-file", required=True, help="CRS Markdown のパス")
    p_write = sub.add_parser("write", help="一覧のファイルと progress.md の件数の行を書く")
    p_write.add_argument("--cr-path", required=True, help="CR フォルダのパス")
    try:
        args = parser.parse_args(argv)
    except _UsageError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if args.cmd == "write":
        return cmd_write(Path(args.cr_path))
    if args.cmd != "list":
        parser.print_usage(sys.stderr)
        print("error: サブコマンド list か write を指定してください", file=sys.stderr)
        return 2
    path = Path(args.crs_file)
    if not path.is_file():
        print(f"error: CRS ファイルが見つかりません: {path}", file=sys.stderr)
        return 2
    try:
        result = collect(str(path))
        cr_path = path.resolve().parent.parent
        note = build_note(result, cr_path.name, can_defer(cr_path))
        result.update(ids=build_ids(result), note=note, list_file=current_list_file(result, path))
    except (OSError, UnicodeDecodeError, ValueError) as e:
        print(f"error: CRS を読めませんでした: {e}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["open_count"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
