"""
xddp_progress.py — progress.md 更新 CLI

XDDPのprogress.mdは「工程進捗」Markdownテーブル（列: #, 工程, 担当, 状態, 詳細ステップ,
成果物, 完了日）と「## 備考・メモ」セクション（⚠️ 行＝一時的な警告・平文行＝恒久的な履歴）で
状態を管理する。本スクリプトはこのテーブル・セクションの読み書きを決定的に行い、
LLM は結果JSONを確認するだけでよいようにする。

Usage:
  python3 xddp_progress.py update --cr-path CR_PATH --step STEP --state STATE [--detail DETAIL] [--artifact-link LINK]
                                  [--next-command TEXT] [--keep-notes]
  python3 xddp_progress.py entry --cr-path CR_PATH --step STEP [--profile NAME] [--mode MODE] [--flow normal|merged]
  python3 xddp_progress.py accept-prev --cr-path CR_PATH --step STEP
  python3 xddp_progress.py note-add --cr-path CR_PATH --step STEP --text TEXT
  python3 xddp_progress.py note-remove --cr-path CR_PATH (--step STEP | --review-file FILE)
  python3 xddp_progress.py history-add --cr-path CR_PATH --step STEP (--text TEXT | --text-stdin)
  python3 xddp_progress.py show --cr-path CR_PATH --step STEP
  python3 xddp_progress.py close-state --cr-path CR_PATH --state STATE [--detail DETAIL]
  python3 xddp_progress.py set-profile --cr-path CR_PATH --profile NAME
  python3 xddp_progress.py check-in-progress --cr-path CR_PATH

update:
  --next-command は「## 次に実行すべきコマンド」のコードブロックの中身を置き換える（節が無ければ警告して続ける）。
  --keep-notes を付けると、✅ 完了 にしても `⚠️ 工程{STEP}:` の行を消さない。
  再開できる工程（RESUMABLE_STEPS）を ✅ にするとき、最終レビューの後に変わった成果物があれば、「## 備考・メモ」に 📝 の履歴を1行足す。
  再開できる工程を ✅・⏭️ にすると、その工程の再開の記録（xddp_resume.py）と、ゲートの前のスナップショットを消す。
  工程7・9 を ✅ 完了 にするとき、「## 工程{STEP} …（リポジトリ別）」の表に残った「🔄 進行中」「⏳ 未着手」を「✅ 完了」にする
  （成果物がある欄だけ。REPO_TABLE_EVIDENCE。自由文の付いた値は変えない）。直した欄を repo_rows_closed に返す。
  表の直しに失敗しても、⚠️ を出して工程の更新は行う。

entry:
  工程の始めの確かめに使う値を返す（progress.md は変えない）。self＝自分の状態、prev_incomplete＝表で上にある工程のうち
  ✅・⏭️ でないもの、prev_open_findings＝実際の前の工程のレビューファイルに残る未対応の 🔴・🟡 の数（工程8 以降は数えない）、
  gate_waiting＝人レビュー待ちのゲートのラベル（--flow merged では常に null）、req＝要求書の有無・次のコマンド・
  `⚠️ 工程1:` の行、resume＝xddp_resume.py status の内容（終わっていない AI レビューの unfinished_reviews を含む）と supported・available、
  recoverable（状態が 🔄 のとき、レビューファイルから記録の漏れを補える単位。書くのは xddp_resume.py recover）。
  gate_reopenable＝gate_waiting があり、再開の記録が壊れておらず、手順の経路も元の資料も変わっていない（尋ねずにゲートを開き直せる）。
  prev_summary＝prev_incomplete（詳細ステップは入れない）と prev_open_findings を1行にした文（どちらも空なら空文字）、
  prev_accepted＝prev_summary が、accept-prev の形の履歴のうち、この工程の最後の1行の対象と同じ（日付は比べない）。
  Exit codes: 0=成功／1=progress.md か工程の行が無い

accept-prev:
  前の工程の残りを人が承知したことを、「## 備考・メモ」に1行残す:
  `📝 工程{STEP}: 前の工程が残ったまま、承知で開始（{日付}。対象: {prev_summary}）`（工程を ✅ 完了にしても消えない）。
  残りが無いか、prev_accepted が true なら書かない（added は null）。
  Exit codes: 0=成功／1=progress.md か工程の行が無い

note-add:
  「## 備考・メモ」に `⚠️ 工程{STEP}: {TEXT}` を1行足す。同じ行が既にあれば足さず、progress.md も書き換えない
  （added は null、existing に既にある行）。「未解決指摘あり（FILE）」は、FILE が絶対パス・CR フォルダからの相対パス・ワークスペースからの相対パスのどれでも同じとみなす。
  Exit codes: 0=足した・既にあった／1=progress.md が無い

note-remove:
  --step は `⚠️ 工程{STEP}:` の行をすべて、--review-file は工程によらず「未解決指摘あり（FILE）」の行だけを消す。
  Exit codes: 2=--step と --review-file の両方・どちらも無い

history-add:
  「## 備考・メモ」に平文の履歴を1行足す（工程を ✅ 完了にしても消えない）。文は --text の値、または --text-stdin のときの
  標準入力（UTF-8）の全文（どちらか一方を必ず指定する）。どちらの経路でも、前後の空白・改行を除き、文中の改行（CR・LF）を
  空白に置き換えて1行にする。自由文（引用符・`$`・バッククォートを含みうる文）は --text-stdin と引用符付きのヒアドキュメントで渡す。
  Exit codes: 0=書き込んだ／1=progress.md が無い／2=使用法の誤り（--text と --text-stdin の両方・どちらも無い・文が空）

`close-state` は「## 工程進捗」テーブル（工程1〜11専用）とは別枠の `xddp-close` 自身の実行状態
（`## xddp-close 進捗` セクション）を管理する（xddp-close はテーブルに行を持たないため）。

Output: 成功時は stdout に JSON 1オブジェクト（{"ok": true, ...}）。
        失敗時は exit code 非0 + stderr にメッセージ。
"""

import argparse
import datetime
import glob
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import md_tables  # noqa: E402
import xddp_resume  # noqa: E402

PROGRESS_TABLE_HEADER = "| # | 工程 | 担当 | 状態 | 詳細ステップ | 成果物 | 完了日 |"
NOTES_HEADING = "## 備考・メモ"
CLOSE_STATE_HEADING = "## xddp-close 進捗"
LAST_UPDATED_PREFIX = "**最終更新：**"
COMPLETE_STATE = "✅ 完了"
NEXT_COMMAND_HEADING = "## 次に実行すべきコマンド"
FINISHED_EMOJI = ("✅", "⏭️")
# 前の工程の残りを人が承知した履歴（accept-prev が書き、entry が読む）
ACCEPTED_LINE = "📝 工程{step}: 前の工程が残ったまま、承知で開始（{date}。対象: {summary}）"
ACCEPTED_RE = r"📝 工程{step}: 前の工程が残ったまま、承知で開始（\d+-\d+-\d+。対象: (.*)）$"
# 続きから再開できる工程（作業の単位を xddp_resume.py で記録する工程）
RESUMABLE_STEPS = ("2", "3", "4a", "5", "6a", "7", "9")
# リポジトリ別の進捗表の残りを直す工程・列 → 「終わった」と言える成果物（無ければ直さない）
REPO_TABLE_EVIDENCE = {
    "7": {"状態": "07_coding/CODING-{cr}-{repo}.md"},
    "9": {"生成": "09_test-spec/{repo}/TSP-*.md", "レビュー": "09_test-spec/{repo}/review/*review*.md"},
}
# 上の形によらない行（工程, 行の名前）
REPO_ROW_EVIDENCE = {("7", "cross/検証"): "08_code-review/VERIFY-{cr}-cross.md"}
REPO_ROW_UNFINISHED = ("🔄 進行中", "⏳ 未着手")


def _err(msg: str) -> None:
    print(msg, file=sys.stderr)
    sys.exit(1)


def _progress_path(cr_path: str) -> Path:
    return Path(cr_path) / "progress.md"


def _read(path: Path) -> list:
    if not path.exists():
        _err(f"progress.md が見つかりません: {path}")
    return path.read_text(encoding="utf-8").split("\n")


def _write(path: Path, lines: list) -> None:
    text = "\n".join(lines)
    if not text.endswith("\n"):
        text += "\n"
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def _today() -> str:
    return datetime.date.today().isoformat()


def _split_row(line: str) -> list:
    if "|" not in line:
        return []
    parts = line.split("|")
    return [p.strip() for p in parts[1:-1]]


def _join_row(cells: list) -> str:
    return "| " + " | ".join(cells) + " |"


def _find_table_bounds(lines: list):
    header_idx = None
    for i, line in enumerate(lines):
        if line.strip() == PROGRESS_TABLE_HEADER:
            header_idx = i
            break
    if header_idx is None:
        _err("工程進捗テーブルが見つかりません（ヘッダ行不一致）。テンプレートが変更されていないか確認してください。")
    start = header_idx + 2  # ヘッダ行の次（区切り行）の、さらに次から
    end = start
    while end < len(lines) and lines[end].strip().startswith("|"):
        end += 1
    return start, end


def _find_row(lines: list, step: str):
    start, end = _find_table_bounds(lines)
    for i in range(start, end):
        cells = _split_row(lines[i])
        if cells and cells[0] == step:
            return i, cells
    return None, None


def close_repo_rows(lines: list, cr_path: Path, step: str, review_only=False) -> list:
    """リポジトリ別の進捗表に残った定型の未完了の値を「✅ 完了」にする。直した [{"repo", "column"}] を返す。

    成果物（REPO_TABLE_EVIDENCE）がある欄だけを直す。review_only なら「レビュー」の列だけ。例外のとき lines は変わらない。
    """
    cr_path = Path(cr_path)
    at = next((i for i, l in enumerate(lines) if l.startswith(f"## 工程{step} ") and "リポジトリ別" in l), None)
    if at is None:
        return []
    header, closed, rows = None, [], {}
    for i in range(at + 1, len(lines)):
        if lines[i].startswith("## "):
            break
        cells = _split_row(lines[i])
        if header is None:
            header = cells or None
            continue
        if not cells or len(cells) != len(header):
            continue
        repo, done = cells[0], []
        for n, column in enumerate(header):
            pattern = REPO_TABLE_EVIDENCE[step].get(column)
            if pattern is None or cells[n] not in REPO_ROW_UNFINISHED or (review_only and column != "レビュー"):
                continue
            pattern = REPO_ROW_EVIDENCE.get((step, repo), pattern)
            if any(cr_path.glob(pattern.format(cr=glob.escape(cr_path.resolve().name), repo=glob.escape(repo)))):
                cells[n] = COMPLETE_STATE
                done.append({"repo": repo, "column": column})
        if not done:
            continue
        if "完了日" in header and cells[header.index("完了日")] == "-" and not any(
                c.startswith(("🔄", "⏳")) for c in cells):
            cells[header.index("完了日")] = _today()
        rows[i] = _join_row(cells)
        closed += done
    for i, row in rows.items():
        lines[i] = row
    return closed


def _update_last_updated(lines: list) -> None:
    for i, line in enumerate(lines):
        if line.startswith(LAST_UPDATED_PREFIX):
            lines[i] = f"{LAST_UPDATED_PREFIX} {_today()}"
            return


def _find_section_bounds(lines: list, heading: str):
    start = None
    for i, line in enumerate(lines):
        if line.strip() == heading:
            start = i + 1
            break
    if start is None:
        return None, None
    end = start
    while end < len(lines) and not (lines[end].strip().startswith("## ") or lines[end].strip() == "---"):
        end += 1
    return start, end


def _ensure_notes_section(lines: list):
    start, end = _find_section_bounds(lines, NOTES_HEADING)
    if start is not None:
        return start, end
    if lines and lines[-1].strip() != "":
        lines.append("")
    lines.append("---")
    lines.append("")
    lines.append(NOTES_HEADING)
    lines.append("")
    start = len(lines)
    return start, start


def _warning_prefix(step: str) -> str:
    return f"⚠️ 工程{step}:"


def _remove_note_lines(lines: list, matches) -> int:
    start, end = _find_section_bounds(lines, NOTES_HEADING)
    if start is None:
        return 0
    removed = 0
    i = start
    while i < end:
        if matches(lines[i].strip()):
            del lines[i]
            end -= 1
            removed += 1
        else:
            i += 1
    return removed


def _remove_warning_lines(lines: list, step: str) -> int:
    prefix = _warning_prefix(step)
    return _remove_note_lines(lines, lambda line: line.startswith(prefix))


UNRESOLVED_NOTE_RE = re.compile(r"^⚠️ 工程[^:]+: 未解決指摘あり（(.+)）$")


def _rel_to_cr(raw: str, cr_path: Path) -> str:
    """レビューファイルのパスを CR フォルダからの相対パスに直す。

    LLM が書くので、絶対パス・CR フォルダからの相対パス・ワークスペースからの相対パスのどれもありうる。
    """
    root = Path(os.path.abspath(cr_path))
    p = Path(os.path.normpath(raw.strip().strip("`")))
    if p.is_absolute():
        for base, target in ((root, p), (root.resolve(), p.resolve())):
            try:
                return target.relative_to(base).as_posix()
            except ValueError:
                continue
    if root.name in p.parts:
        idx = len(p.parts) - 1 - p.parts[::-1].index(root.name)
        return Path(*p.parts[idx + 1:]).as_posix()
    return p.as_posix()


def _code_block_bounds(lines: list, heading: str):
    """見出しの節の最初のコードブロックの中身の範囲 (start, end)。節が無ければ None、ブロックが無ければ (節の終わり, None)。"""
    start, end = _find_section_bounds(lines, heading)
    if start is None:
        return None
    fences = [i for i in range(start, end) if lines[i].strip().startswith("```")]
    if len(fences) < 2:
        return end, None
    return fences[0] + 1, fences[1]


def _set_next_command(lines: list, text: str) -> bool:
    bounds = _code_block_bounds(lines, NEXT_COMMAND_HEADING)
    if bounds is None:
        return False
    start, end = bounds
    command = " ".join(text.split())
    if end is None:
        lines[start:start] = ["```", command, "```", ""]
    else:
        lines[start:end] = [command]
    return True


def _next_command(lines: list) -> str:
    bounds = _code_block_bounds(lines, NEXT_COMMAND_HEADING)
    if bounds is None or bounds[1] is None:
        return ""
    return "\n".join(line.strip() for line in lines[bounds[0]:bounds[1]] if line.strip())


ARTIFACT_LINK_RE = re.compile(r"^\[([^\]]+)\]\(([^)]+)\)$")
ARTIFACT_LINK_CLEAR = "-"
SKIP_OUT_OF_SCOPE_STATE = "⏭️ スキップ（対象外）"


def _validate_artifact_link(link: str, state: str, cr_path: Path) -> list:
    """ARTIFACT_LINK の書式規約を検証する。

    書式違反・スキップ状態との矛盾は fail-loud（stderr表示 + exit 1）で停止させる。
    リンク先の実在チェックのみ warning（先行更新でファイルがまだ無いケースがあるため）。
    """
    if link == ARTIFACT_LINK_CLEAR:
        return []
    if state == SKIP_OUT_OF_SCOPE_STATE:
        _err(
            f"ARTIFACT_LINK 検証エラー: STATE が `{SKIP_OUT_OF_SCOPE_STATE}` の行に "
            f"ARTIFACT_LINK を付与できません（対象外工程は成果物を持たない）: {link}"
        )
    m = ARTIFACT_LINK_RE.match(link)
    if not m:
        _err(
            "ARTIFACT_LINK 検証エラー: `[表示名](progress.md からの相対パス)` の "
            f"Markdown リンク形式ではありません（`-` は例外）: {link}"
        )
    rel_path = m.group(2)
    cr_path_resolved = cr_path.resolve()
    if rel_path.startswith("../"):
        resolved = (cr_path / rel_path).resolve()
        try:
            resolved.relative_to(cr_path_resolved)
        except ValueError:
            pass  # CR_PATH の外を指す正当なケース
        else:
            _err(
                "ARTIFACT_LINK 検証エラー: `{CR_PATH}` 配下を指しているのに `../` で "
                f"始まっています（不要な `../` を除去してください）: {link}"
            )
    else:
        resolved = (cr_path / rel_path).resolve()
    warnings = []
    if not resolved.exists():
        warnings.append(f"ARTIFACT_LINK のリンク先が存在しません（先行更新の可能性）: {rel_path}")
    return warnings


def cmd_update(args) -> None:
    path = _progress_path(args.cr_path)
    lines = _read(path)
    idx, cells = _find_row(lines, args.step)
    if idx is None:
        _err(f"ステップ番号 {args.step} の行が見つかりません")
    if len(cells) != 7:
        _err(f"工程進捗テーブルの列数が想定と異なります（{len(cells)}列): {lines[idx]}")
    link_warnings = []
    if args.artifact_link:
        link_warnings = _validate_artifact_link(args.artifact_link, args.state, Path(args.cr_path))
    cells[3] = args.state
    if args.detail is not None:
        cells[4] = args.detail
    if args.artifact_link:
        cells[5] = args.artifact_link
    cells[6] = _today() if args.state == COMPLETE_STATE else "-"
    lines[idx] = _join_row(cells)
    _update_last_updated(lines)
    removed = 0
    if args.state == COMPLETE_STATE and not args.keep_notes:
        removed = _remove_warning_lines(lines, args.step)
    if args.next_command and not _set_next_command(lines, args.next_command):
        link_warnings.append(f"「{NEXT_COMMAND_HEADING}」の節が無いため、次のコマンドを書けませんでした: {args.next_command}")
    if args.step in RESUMABLE_STEPS and args.state == COMPLETE_STATE:
        try:
            changed = xddp_resume.final_review_changes(args.cr_path, args.step)
        except (OSError, ValueError):
            changed = []
        if changed:
            _, end = _ensure_notes_section(lines)
            lines.insert(end, f"📝 工程{args.step}: 最終レビューの後に変わった成果物があります（AI レビューを通っていません）: "
                              + "、".join(changed))
    repo_rows_closed = []
    if args.state == COMPLETE_STATE and args.step in REPO_TABLE_EVIDENCE:
        try:
            repo_rows_closed = close_repo_rows(lines, Path(args.cr_path), args.step)
        except (OSError, ValueError) as e:
            link_warnings.append(f"リポジトリ別の進捗表を直せませんでした: {e}")
    _write(path, lines)
    if args.step in RESUMABLE_STEPS and args.state.startswith(FINISHED_EMOJI):
        try:
            xddp_resume.remove(args.cr_path, args.step)
        except OSError as e:
            link_warnings.append(f"再開の記録を消せませんでした: {e}")
    for w in link_warnings:
        print(f"⚠️ {w}", file=sys.stderr)
    print(json.dumps({
        "ok": True, "step": args.step, "state": args.state, "detail": cells[4],
        "warning_lines_removed": removed, "repo_rows_closed": repo_rows_closed,
    }, ensure_ascii=False))


def _note_key(line: str, cr_path: Path) -> str:
    """⚠️ の行が同じかを比べる値。「未解決指摘あり（FILE）」は、FILE の書き方の違いをそろえる。"""
    line = line.strip()
    m = UNRESOLVED_NOTE_RE.match(line)
    return line[:m.start(1)] + _rel_to_cr(m.group(1), cr_path) if m else line


def cmd_note_add(args) -> None:
    path = _progress_path(args.cr_path)
    lines = _read(path)
    start, end = _ensure_notes_section(lines)
    text = f"⚠️ 工程{args.step}: {args.text}"
    cr_path = Path(args.cr_path)
    key = _note_key(text, cr_path)
    existing = next((l.strip() for l in lines[start:end] if _note_key(l, cr_path) == key), None)
    if existing is not None:
        print(json.dumps({"ok": True, "added": None, "existing": existing}, ensure_ascii=False))
        return
    lines.insert(end, text)
    _write(path, lines)
    print(json.dumps({"ok": True, "added": text}, ensure_ascii=False))


def cmd_note_remove(args) -> None:
    path = _progress_path(args.cr_path)
    lines = _read(path)
    if args.review_file is not None:
        cr_path = Path(args.cr_path)
        target = _rel_to_cr(args.review_file, cr_path)

        def matches(line):
            m = UNRESOLVED_NOTE_RE.match(line)
            return bool(m) and _rel_to_cr(m.group(1), cr_path) == target

        removed = _remove_note_lines(lines, matches)
    else:
        removed = _remove_warning_lines(lines, args.step)
    _write(path, lines)
    print(json.dumps({"ok": True, "removed_count": removed}, ensure_ascii=False))


def _history_text(args) -> str:
    if (args.text is None) == (not args.text_stdin):
        print("error: --text と --text-stdin のどちらか一方を指定してください", file=sys.stderr)
        sys.exit(2)
    if args.text_stdin:
        raw = sys.stdin.buffer.read().decode("utf-8")
    else:
        raw = args.text
    text = re.sub(r"[ \t]*(?:\r\n|\r|\n)[ \t]*", " ", raw.strip())
    if not text:
        print("error: 履歴の文が空です", file=sys.stderr)
        sys.exit(2)
    return text


def cmd_history_add(args) -> None:
    text = _history_text(args)
    path = _progress_path(args.cr_path)
    lines = _read(path)
    start, end = _ensure_notes_section(lines)
    lines.insert(end, text)
    _write(path, lines)
    print(json.dumps({"ok": True, "added": text}, ensure_ascii=False))


def cmd_close_state(args) -> None:
    path = _progress_path(args.cr_path)
    lines = _read(path)
    start, end = _find_section_bounds(lines, CLOSE_STATE_HEADING)
    if start is None:
        if lines and lines[-1].strip() != "":
            lines.append("")
        lines.append(CLOSE_STATE_HEADING)
        lines.append("")
        start = len(lines)
        end = start
    detail = args.detail
    if detail is None:
        for i in range(start, end):
            m = re.match(r"^\*\*詳細ステップ：\*\*\s*(.*)$", lines[i].strip())
            if m:
                detail = m.group(1)
                break
        if detail is None:
            detail = "-"
    new_block = [f"**状態：** {args.state}", f"**詳細ステップ：** {detail}", ""]
    lines[start:end] = new_block
    _write(path, lines)
    print(json.dumps({"ok": True, "state": args.state, "detail": detail}, ensure_ascii=False))


def cmd_show(args) -> None:
    path = _progress_path(args.cr_path)
    lines = _read(path)
    idx, cells = _find_row(lines, args.step)
    if idx is None:
        _err(f"ステップ番号 {args.step} の行が見つかりません")
    print(json.dumps({
        "ok": True, "step": cells[0], "phase": cells[1], "owner": cells[2],
        "state": cells[3], "detail": cells[4], "artifact": cells[5],
        "completed_date": cells[6],
    }, ensure_ascii=False))


# 工程 → (成果物のフォルダ, {repo} の階層があるか)。レビューの指摘を工程の間で引き継ぐ範囲だけを持つ
REVIEW_DIRS = {
    "2": ("02_analysis", False),
    "3": ("03_change-requirements", False),
    "4a": ("04_specout", True),
    "5": ("05_architecture", True),
    "6a": ("06_design", True),
}
CODING_STEP = "7"  # この工程より後の始めでは、前の工程の指摘を数えない（コーディング・検証には指摘の表が無い）
GATE_WAITING_RE = re.compile(r"^(.+?):\s*人レビュー待ち$")


def _prev_open_findings(cr_path: Path, prev_steps: list) -> list:
    if CODING_STEP in prev_steps:
        return []
    for step in reversed(prev_steps):
        if step not in REVIEW_DIRS:
            continue
        folder, per_repo = REVIEW_DIRS[step]
        files = sorted((cr_path / folder).glob(("*/" if per_repo else "") + "review/*review*.md"))
        if not files:
            continue
        out = []
        for f in files:
            critical, minor = xddp_resume.open_findings(f) or (0, 0)
            if critical or minor:
                out.append({"file": f.relative_to(cr_path).as_posix(), "critical": critical, "minor": minor})
        return out
    return []


def _notes(lines: list) -> list:
    start, end = _find_section_bounds(lines, NOTES_HEADING)
    return [] if start is None else [line.strip() for line in lines[start:end]]


def _prev_status(cr_path: Path, lines: list, step: str) -> tuple:
    """(工程 step の行, 前の工程の残り〔entry の prev_* のキー〕)。"""
    start, end = _find_table_bounds(lines)
    rows = [c for c in (_split_row(line) for line in lines[start:end]) if len(c) >= 5]
    idx = next((i for i, c in enumerate(rows) if c[0] == step), None)
    if idx is None:
        _err(f"ステップ番号 {step} の行が見つかりません")
    incomplete = [{"step": c[0], "name": c[1], "state": c[3], "detail": c[4]}
                  for c in rows[:idx] if not c[3].startswith(FINISHED_EMOJI)]
    findings = _prev_open_findings(cr_path, [c[0] for c in rows[:idx]])
    summary = "、".join([f"工程{p['step']} {p['name']} {p['state']}" for p in incomplete]
                       + [f"{f['file']} 🔴{f['critical']}件・🟡{f['minor']}件" for f in findings])
    accepted = [m.group(1) for m in map(re.compile(ACCEPTED_RE.format(step=re.escape(step))).match, _notes(lines)) if m]
    return rows[idx], {"prev_incomplete": incomplete, "prev_open_findings": findings, "prev_summary": summary,
                       "prev_accepted": bool(summary) and accepted[-1:] == [summary]}


def cmd_accept_prev(args) -> None:
    path = _progress_path(args.cr_path)
    lines = _read(path)
    prev = _prev_status(Path(args.cr_path), lines, args.step)[1]
    added = None
    if prev["prev_summary"] and not prev["prev_accepted"]:
        added = ACCEPTED_LINE.format(step=args.step, date=_today(), summary=prev["prev_summary"])
        _, end = _ensure_notes_section(lines)
        lines.insert(end, added)
        _write(path, lines)
    print(json.dumps({"ok": True, "added": added}, ensure_ascii=False))


def cmd_entry(args) -> None:
    cr_path = Path(args.cr_path)
    lines = _read(_progress_path(args.cr_path))
    own, prev = _prev_status(cr_path, lines, args.step)
    resume, available = xddp_resume.compute_status(cr_path, args.step, args.profile, args.mode, args.flow)
    recoverable = []
    if own[3].startswith("🔄"):
        try:
            recoverable = xddp_resume.recoverable_units(cr_path, args.step)
        except (OSError, ValueError) as e:
            print(f"⚠️ 再開の記録の漏れを確かめられませんでした: {e}", file=sys.stderr)
    gate = GATE_WAITING_RE.match(own[4]) if own[3].startswith("👀") and args.flow != "merged" else None
    if gate and f"gate:{gate.group(1)}" in resume["done"]:
        gate = None
    print(json.dumps({
        "ok": True, "step": args.step,
        "self": {"state": own[3], "detail": own[4]},
        **prev,
        "gate_waiting": gate.group(1) if gate else None,
        "gate_reopenable": bool(gate) and not (resume["broken"] or resume["flow_changed"] or resume["inputs_changed"]),
        "req": {"exists": any(p.is_file() for p in (cr_path / "01_requirements").glob("*.md")),
                "next_command": _next_command(lines),
                "notes": [n for n in _notes(lines) if n.startswith(_warning_prefix("1"))]},
        "resume": {"supported": args.step in RESUMABLE_STEPS, "available": available or bool(recoverable), **resume,
                   "recoverable": recoverable},
    }, ensure_ascii=False))


CR_PROFILE_PREFIX = "**CRプロファイル：**"
PROFILE_NAME_RE = re.compile(r"^[a-z0-9-]+$")
TITLE_PREFIX = "**タイトル：**"


def cmd_set_profile(args) -> None:
    # 定義があるかの検査は呼び出し元が xddp_profile.py validate で行う。ここでは名前の書式だけを見る
    if not PROFILE_NAME_RE.match(args.profile):
        _err(f"--profile は小文字・数字・ハイフンだけの名前を指定してください: {args.profile}")
    path = _progress_path(args.cr_path)
    lines = _read(path)
    old_profile = None
    for i, line in enumerate(lines):
        if line.startswith(CR_PROFILE_PREFIX):
            old_profile = line[len(CR_PROFILE_PREFIX):].strip()
            lines[i] = f"{CR_PROFILE_PREFIX} {args.profile}  "
            break
    if old_profile is None:
        # 旧形式の progress.md（ヘッダ行が未生成）向けフォールバック: タイトル行の直後に挿入する
        for i, line in enumerate(lines):
            if line.startswith(TITLE_PREFIX):
                lines.insert(i + 1, f"{CR_PROFILE_PREFIX} {args.profile}  ")
                old_profile = "full"  # 未設定時のデフォルト解決規則（CR Resolution）と一致させる
                break
        if old_profile is None:
            _err("progress.md にタイトル行が見つからず、CRプロファイル行を挿入できません")
    _update_last_updated(lines)
    _write(path, lines)
    print(json.dumps({"ok": True, "old_profile": old_profile, "new_profile": args.profile}, ensure_ascii=False))


ACTIVE_TABLE_EMOJI = ("🔄", "👀", "🔁", "⏸")
CLOSE_PROGRESS_ACTIVE_STATES = ("⏸ 中断", "🔄 進行中")
CR_CLOSE_HEADING = "## CR クローズ"


def cmd_check_in_progress(args) -> None:
    path = _progress_path(args.cr_path)
    lines = _read(path)

    start, end = _find_table_bounds(lines)
    last_active_step = None
    for i in range(start, end):
        cells = _split_row(lines[i])
        if len(cells) >= 4 and cells[3].startswith(ACTIVE_TABLE_EMOJI):
            last_active_step = cells[0]

    has_cr_close = any(line.strip() == CR_CLOSE_HEADING for line in lines)
    close_progress_state = None
    close_progress_detail = None
    if not has_cr_close:
        cstart, cend = _find_section_bounds(lines, CLOSE_STATE_HEADING)
        if cstart is not None:
            for i in range(cstart, cend):
                m_state = re.match(r"^\*\*状態：\*\*\s*(.*)$", lines[i].strip())
                if m_state:
                    close_progress_state = m_state.group(1)
                    continue
                m_detail = re.match(r"^\*\*詳細ステップ：\*\*\s*(.*)$", lines[i].strip())
                if m_detail:
                    close_progress_detail = m_detail.group(1)

    table_in_progress = last_active_step is not None
    close_progress_in_progress = close_progress_state in CLOSE_PROGRESS_ACTIVE_STATES

    print(json.dumps({
        "ok": True,
        "in_progress": table_in_progress or close_progress_in_progress,
        "table_in_progress": table_in_progress,
        "last_active_step": last_active_step,
        "close_progress_in_progress": close_progress_in_progress,
        "close_progress_state": close_progress_state,
        "close_progress_detail": close_progress_detail,
    }, ensure_ascii=False))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_update = sub.add_parser("update")
    p_update.add_argument("--cr-path", required=True)
    p_update.add_argument("--step", required=True)
    p_update.add_argument("--state", required=True)
    p_update.add_argument("--detail", default=None,
                           help="省略時は既存の詳細ステップを変更しない（例: 🔁 差し戻し時に状態のみ更新する場合）")
    p_update.add_argument("--artifact-link", default=None)
    p_update.add_argument("--next-command", default=None,
                          help="「## 次に実行すべきコマンド」に書くコマンド。省略時は変えない")
    p_update.add_argument("--keep-notes", action="store_true",
                          help="✅ 完了 にしても ⚠️ 工程{STEP}: の行を消さない")
    p_update.set_defaults(func=cmd_update)

    p_entry = sub.add_parser("entry")
    p_entry.add_argument("--cr-path", required=True)
    p_entry.add_argument("--step", required=True)
    p_entry.add_argument("--profile", default=None)
    p_entry.add_argument("--mode", default=None)
    p_entry.add_argument("--flow", choices=xddp_resume.FLOWS, default=None)
    p_entry.set_defaults(func=cmd_entry)

    p_accept_prev = sub.add_parser("accept-prev")
    p_accept_prev.add_argument("--cr-path", required=True)
    p_accept_prev.add_argument("--step", required=True)
    p_accept_prev.set_defaults(func=cmd_accept_prev)

    p_note_add = sub.add_parser("note-add")
    p_note_add.add_argument("--cr-path", required=True)
    p_note_add.add_argument("--step", required=True)
    p_note_add.add_argument("--text", required=True)
    p_note_add.set_defaults(func=cmd_note_add)

    p_note_remove = sub.add_parser("note-remove")
    p_note_remove.add_argument("--cr-path", required=True)
    target = p_note_remove.add_mutually_exclusive_group(required=True)
    target.add_argument("--step")
    target.add_argument("--review-file")
    p_note_remove.set_defaults(func=cmd_note_remove)

    p_history_add = sub.add_parser("history-add")
    p_history_add.add_argument("--cr-path", required=True)
    p_history_add.add_argument("--step", required=True)
    p_history_add.add_argument("--text", default=None)
    p_history_add.add_argument("--text-stdin", action="store_true",
                               help="履歴の文を標準入力（UTF-8）から読む（--text と排他）")
    p_history_add.set_defaults(func=cmd_history_add)

    p_close_state = sub.add_parser("close-state")
    p_close_state.add_argument("--cr-path", required=True)
    p_close_state.add_argument("--state", required=True)
    p_close_state.add_argument("--detail", default=None)
    p_close_state.set_defaults(func=cmd_close_state)

    p_show = sub.add_parser("show")
    p_show.add_argument("--cr-path", required=True)
    p_show.add_argument("--step", required=True)
    p_show.set_defaults(func=cmd_show)

    p_set_profile = sub.add_parser("set-profile")
    p_set_profile.add_argument("--cr-path", required=True)
    p_set_profile.add_argument("--profile", required=True)
    p_set_profile.set_defaults(func=cmd_set_profile)

    p_check_in_progress = sub.add_parser("check-in-progress")
    p_check_in_progress.add_argument("--cr-path", required=True)
    p_check_in_progress.set_defaults(func=cmd_check_in_progress)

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
