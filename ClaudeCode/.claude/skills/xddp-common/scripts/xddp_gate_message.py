"""
xddp_gate_message.py — 人レビューのゲートの案内を組み立て、ファイルに書く CLI

共通プロシージャ「Human Review Gate」が呼ぶ。案内（見る成果物・重点確認箇所・未決の項目・修正方法）を
`{CR_PATH}/review-request.md` に書き、`{CR_PATH}/progress.md` の「## 備考・メモ」にリンクを1行置く。

Usage:
  python3 xddp_gate_message.py write --cr-path CR_PATH --step STEP --label LABEL
                                     [--revise-command TEXT] [--open-items]
                                     [--crs-views html,excel] [--resume] [--accept-unfinished] < 案内の部品
  python3 xddp_gate_message.py clear --cr-path CR_PATH

標準入力（案内の部品）: 行全体が目印の行で区切る。無い部品は目印ごと書かない。`[[artifacts]]` だけは必須。
  [[intro]]      標準の案内文の直後に置く文
  [[artifacts]]  成果物の一覧
  [[option]]     修正方法の後に置く文
  [[redo]]       --resume のとき、「作り直す」で何をするかの文（無ければ既定の文。--resume が無ければ使わない）

write の動き:
  0. 標準入力を読む前に、STEP の再開の記録に、終わっていない AI レビュー・修正（記録が1つも無いものを含む。xddp_resume.py の
     unfinished_reviews）が無いかを見る。あれば、案内を書かずに（前のものは消す）終了コード 3 で止める。
     --resume（止まっていたゲートの続き）・--accept-unfinished（人が「行わずに進む」と答えた）では止めず、
     案内の1行目を、終わっていないことを知らせる文にする。記録が無い・読めないときは止めない。
     --resume では、1行目の次に、前回の続きであることと「作り直す」の入力の案内も入れる
  1. `xddp_review_brief.py generate` で `{CR_PATH}/.review-brief.md` を作り、重点確認箇所と目安時間を案内に入れる
  2. --open-items なら、`crs_open_items.py list` の `note`（未決の全件）を [[intro]] の後に入れる
  3. --crs-views なら、CRS の見やすい形式（HTML・Excel）の場所と使い方を [[artifacts]] の後に入れる
     （知らない名前・ファイルが無い形式は、stderr に ⚠️ を出して入れない）
  4. `{CR_PATH}/review-request.md` に書く
  5. progress.md の `📋 人レビューの案内:` の行（常に1行以下）を書く。工程9 では、再開の記録を読めて、終わっていない
     AI レビューが無ければ、リポジトリ別の進捗表の「レビュー」に残った未完了の値も直す（xddp_progress.close_repo_rows）
  6. stdout の1行目にファイルの場所、空行の後に、各行の先頭へ `>` を付けた案内を出す
  1・2・5 が失敗しても、stderr に ⚠️ を出して続ける（2 の失敗は案内にも ⚠️ を入れる）。

clear の動き: `review-request.md` と progress.md のその行を消す。無ければ何もしない。

終了コード:
  0 : write は案内を書いた、clear は消し終えた（progress.md の失敗は stderr の ⚠️ だけ）
  2 : 使用法の誤り、[[artifacts]] が無い・空、CR フォルダが無い、案内のファイルを書けない・消せない
  3 : write で、AI のレビューと修正が終わっていない（案内は書いていない。ゲートを開かない）
"""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS_DIR))

import crs_open_items  # noqa: E402
import xddp_progress  # noqa: E402
import xddp_resume  # noqa: E402

MESSAGE_FILE = "review-request.md"
PROGRESS_LINE_PREFIX = "📋 人レビューの案内:"
PART_NAMES = ("intro", "artifacts", "option", "redo")
RESUMED_NOTE = ("ℹ️ 前回の続きです。別のセッションで同じ案内が開いていれば、どちらか一方だけで答えてください。\n"
                "この工程を始めからやり直すときは「**作り直す**」と入力してください: {redo}")
REDO_DEFAULT = "作り直す（今の成果物は `work/backup/` に退避する。人の修正は引き継がれない）"
CRS_VIEWS_HEAD = "- 見やすい形式（CRS の「2. 要求と仕様」・未決事項・気づき・付記・変更履歴を写したもの。それ以外の章は CRS で確認する）:"
# 形式の名前 → (CRS フォルダの中のファイル名, 案内の行)。案内にはこの順で出す
CRS_VIEWS = {
    "html": ("CRS-{cr}-view.html", (
        "  - （HTML）`{path}`（ブラウザで開く。絞り込み・検索・指摘の入力ができる）",
        "    - 指摘を書いたら、`/xddp-crs-view {cr}` に続けて「指摘を.md出力」か「指摘をコピー」の内容を貼り付ける。"
        "取り込んだ後、`/xddp-revise {cr} req` で CRS に反映する")),
    "excel": ("CRS-{cr}.xlsx", (
        "  - （Excel）`{path}`",
        "    - 直したら、保存してから「レビュー完了」と入力する。CRS に取り込むかを確認する")),
}
OPEN_ITEMS_FAILED = "⚠️ 未決の項目を確認できませんでした（crs_open_items.py の実行に失敗）。"


def _warn(msg: str) -> None:
    print(f"⚠️ {msg}", file=sys.stderr)


def parse_parts(text: str) -> dict:
    """目印の行で区切った部品を返す。目印の前の文・同じ目印の繰り返しは ValueError。"""
    markers = {f"[[{name}]]": name for name in PART_NAMES}
    parts, current = {}, None
    for line in text.splitlines():
        name = markers.get(line.rstrip())
        if name is not None:
            if name in parts:
                raise ValueError(f"目印が2回あります: [[{name}]]")
            current = parts[name] = []
        elif current is not None:
            current.append(line.rstrip())
        elif line.strip():
            raise ValueError(f"目印の行より前に文があります: {line.strip()[:40]}")
    return {name: "\n".join(lines).strip("\n") for name, lines in parts.items() if any(lines)}


def _run_script(name: str, args: list) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPTS_DIR / name), *args], capture_output=True,
                          encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8"})


def _json_with(stdout: str, key: str):
    """stdout が key を持つ JSON オブジェクトならその辞書、それ以外は None。"""
    try:
        data = json.loads(stdout)
    except ValueError:
        return None
    return data if isinstance(data, dict) and key in data else None


def make_brief(cr_path: Path, step: str):
    r = _run_script("xddp_review_brief.py", [
        "generate", "--root", str(cr_path), "--step", step,
        "--baseline", str(cr_path / f".phase-baseline-{step}.json"), "--out", str(cr_path / ".review-brief.md")])
    data = _json_with(r.stdout, "brief_path") if r.returncode == 0 else None
    if data is None:
        _warn(f"レビューブリーフを作れませんでした: {r.stderr.strip()}")
    return data


def open_items_note(cr_path: Path) -> str:
    crs = cr_path / crs_open_items.CRS_DIR / f"CRS-{cr_path.resolve().name}.md"
    r = _run_script("crs_open_items.py", ["list", "--crs-file", str(crs)])
    # 終了コード 1 は「未決あり」だが、捕まえていない例外でも 1 になるので、JSON の有無でも確かめる
    data = _json_with(r.stdout, "note") if r.returncode in (0, 1) else None
    if data is None:
        _warn(f"未決の項目を確認できませんでした: {r.stderr.strip()}")
        return OPEN_ITEMS_FAILED
    return data["note"]


def crs_views_text(cr_path: Path, names: str) -> str:
    """names（カンマ区切り）の形式の場所と使い方。載せられる形式が無ければ空。"""
    wanted = {n.strip() for n in names.split(",") if n.strip()}
    for name in sorted(wanted - CRS_VIEWS.keys()):
        _warn(f"--crs-views の知らない名前を読み飛ばしました: {name}")
    cr, lines = cr_path.resolve().name, []
    for name, (file_name, texts) in CRS_VIEWS.items():
        if name not in wanted:
            continue
        path = cr_path / crs_open_items.CRS_DIR / file_name.format(cr=cr)
        if path.is_file():
            lines += [t.format(cr=cr, path=path) for t in texts]
        else:
            _warn(f"案内に入れる CRS の見やすい形式のファイルがありません: {path}")
    return "\n".join([CRS_VIEWS_HEAD, *lines]) if lines else ""


def unfinished_reviews(cr_path: Path, step: str) -> list:
    """STEP の再開の記録にある、終わっていない AI レビュー・修正（記録が無い・読めないときは空）。"""
    try:
        return xddp_resume.compute_status(cr_path, xddp_resume.RECORD_STEPS.get(step, step))[0]["unfinished_reviews"]
    except (OSError, ValueError) as e:
        _warn(f"AI のレビューと修正が終わったかを確かめられませんでした: {e}")
        return []


def headline(unfinished: list) -> str:
    if not unfinished:
        return "✅ AIレビューが完了しました。続いて人によるレビューをお願いします。"
    files = "、".join(i["review"] for i in unfinished)
    return (f"⚠️ AI のレビューと修正が終わっていないまま、人のレビューに進んでいます（{files}）。"
            "このレビューファイルの未対応の指摘も確かめてください。")


def build_message(parts: dict, open_note: str, views: str, brief, revise_command: str, unfinished=(),
                  resumed: bool = False) -> str:
    blocks = [headline(list(unfinished)),
              RESUMED_NOTE.format(redo=parts.get("redo") or REDO_DEFAULT) if resumed else "",
              parts.get("intro", ""), open_note, parts["artifacts"], views]
    if brief is not None:
        blocks.append(f"📋 レビューブリーフを生成しました: {brief['brief_path']}")
        if brief["top"]:
            blocks.append(f"⚠️ 重点確認箇所トップ{len(brief['top'])}:")
            blocks += [f"- {t['file']}: {t['marker_type']}（{t['location']}）" for t in brief["top"]]
        blocks.append(f"推奨レビュー時間の目安: 約 {brief['est_total_min']} 分")
    how = ["**修正方法：**", "- 直接ファイルを編集する"]
    if revise_command:
        how.append(f"- AIに修正を依頼する場合: {revise_command}")
    how.append(parts.get("option", ""))
    end = ["レビューと修正が完了したら「**レビュー完了**」と入力してください。",
           "変更がなければそのまま「**レビュー完了**」と入力してください。"]
    return "\n\n".join("\n".join(b for b in group if b) for group in (blocks, how, end))


def update_progress_line(cr_path: Path, new) -> None:
    """progress.md の案内の行を new にする（None なら消す）。変わらなければ書かない。"""
    progress = cr_path / "progress.md"
    try:
        text = progress.read_text(encoding="utf-8")
        lines = text.split("\n")
        xddp_progress._remove_note_lines(lines, lambda line: line.startswith(PROGRESS_LINE_PREFIX))
        if new is not None:
            start, at = xddp_progress._ensure_notes_section(lines)
            while at > start and not lines[at - 1].strip():  # 書く・消すを繰り返しても空行を増やさない
                at -= 1
            lines.insert(at, new)
        result = "\n".join(lines)
        if result != text:
            crs_open_items._write_text(progress, result if result.endswith("\n") else result + "\n")
    except (OSError, UnicodeDecodeError) as e:
        _warn(f"progress.md の人レビューの案内の行を直せませんでした: {e}")


def close_review_cells(cr_path: Path, step: str) -> None:
    """リポジトリ別の進捗表の「レビュー」に残った未完了の値を直す。再開の記録を読めなければ何もしない。"""
    progress = cr_path / "progress.md"
    try:
        if xddp_resume.load(cr_path, step)[0] is None:
            return
        lines = progress.read_text(encoding="utf-8").split("\n")
        if xddp_progress.close_repo_rows(lines, cr_path, step, review_only=True):
            crs_open_items._write_text(progress, "\n".join(lines))
    except (OSError, ValueError) as e:
        _warn(f"progress.md のリポジトリ別の進捗表を直せませんでした: {e}")


def cmd_write(args) -> int:
    cr_path = Path(args.cr_path)
    unfinished = unfinished_reviews(cr_path, args.step)
    if unfinished and not (args.resume or args.accept_unfinished):
        _remove_message(cr_path)
        print("\n".join(["AI のレビューと修正が終わっていないため、案内を書きませんでした:",
                         *xddp_resume.unfinished_lines(unfinished),
                         "ゲートを開かず、これを行ってから、もう一度ゲートの手順を始めから行ってください。"]), file=sys.stderr)
        return 3
    parts = parse_parts(sys.stdin.buffer.read().decode("utf-8"))
    if "artifacts" not in parts:
        raise ValueError("[[artifacts]] が無いか空です")
    if not cr_path.is_dir():
        raise ValueError(f"CR フォルダが見つかりません: {cr_path}")
    note = open_items_note(cr_path) if args.open_items else ""
    message = build_message(parts, note, crs_views_text(cr_path, args.crs_views),
                            make_brief(cr_path, args.step), args.revise_command.strip(), unfinished, args.resume)
    out = cr_path / MESSAGE_FILE
    crs_open_items._write_text(out, (
        f"# 人レビューの案内（工程{args.step} {args.label}）\n\n"
        f"> スクリプトが作った案内。直接編集しない。\n\n{message}\n"))
    update_progress_line(
        cr_path, f"{PROGRESS_LINE_PREFIX} [{MESSAGE_FILE}]({MESSAGE_FILE})（工程{args.step} {args.label}）")
    if args.step == "9" and not unfinished:
        close_review_cells(cr_path, args.step)
    print(f"📄 人レビューの案内の全文: {out}\n")
    for line in message.split("\n"):
        print(f"> {line}".rstrip())
    return 0


def _remove_message(cr_path: Path) -> None:
    (cr_path / MESSAGE_FILE).unlink(missing_ok=True)
    if (cr_path / "progress.md").exists():
        update_progress_line(cr_path, None)


def cmd_clear(args) -> int:
    cr_path = Path(args.cr_path)
    if not cr_path.is_dir():
        raise ValueError(f"CR フォルダが見つかりません: {cr_path}")
    _remove_message(cr_path)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="人レビューのゲートの案内を組み立て、ファイルに書く",
                                     epilog=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    p_write = sub.add_parser("write", help="案内を review-request.md に書く")
    p_write.add_argument("--cr-path", required=True, help="CR フォルダのパス")
    p_write.add_argument("--step", required=True, help="progress.md の工程の番号（例: 3・4a）")
    p_write.add_argument("--label", required=True, help="ゲートの名前（例: Step B2）")
    p_write.add_argument("--revise-command", default="", help="AI に修正を頼むコマンドの案内")
    p_write.add_argument("--open-items", action="store_true", help="CRS の未決の全件を案内に入れる")
    p_write.add_argument("--crs-views", default="", help="案内に入れる CRS の見やすい形式（html・excel のカンマ区切り）")
    p_write.add_argument("--resume", action="store_true", help="止まっていたゲートの続き（終わっていないレビューがあっても止めない）")
    p_write.add_argument("--accept-unfinished", action="store_true",
                         help="AI のレビューと修正が終わっていないまま進むと、人が答えた（止めない）")
    p_write.set_defaults(func=cmd_write)
    p_clear = sub.add_parser("clear", help="案内のファイルと progress.md の行を消す")
    p_clear.add_argument("--cr-path", required=True, help="CR フォルダのパス")
    p_clear.set_defaults(func=cmd_clear)
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (OSError, ValueError) as e:  # UnicodeDecodeError は ValueError に含まれる
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
