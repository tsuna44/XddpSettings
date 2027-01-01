import datetime
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import xddp_progress as mod  # noqa: E402

SAMPLE = """# 進捗管理

**CR番号：** CR-2026-999
**タイトル：** テスト用CR
**開始日：** 2026-01-01
**最終更新：** 2026-01-01

---

## 工程進捗

| # | 工程 | 担当 | 状態 | 詳細ステップ | 成果物 | 完了日 |
|---|------|------|------|------------|--------|--------|
| 1 | 要求書作成 | 人 | ✅ 完了 | - | [REQ.md](../REQ.md) | 2026-01-01 |
| 2 | 要求分析・整理 | AI | 🔄 進行中 | Step A: 分析中 | - | - |
| 4a | スペックアウト | AI | ⬜ 未着手 | - | - | - |

---

## 次に実行すべきコマンド

```
/xddp-02-analysis CR-2026-999
```

---

## 備考・メモ

既存の恒久メモ。

---

## 気づき・提案メモ
"""


class ProgressUpdateTestCase(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.cr_path = Path(self.tmpdir.name)
        (self.cr_path / "progress.md").write_text(SAMPLE, encoding="utf-8", newline="\n")

    def tearDown(self):
        self.tmpdir.cleanup()

    def _run(self, argv):
        parser = mod.build_parser()
        args = parser.parse_args(argv)
        args.func(args)

    def _run_check_in_progress(self):
        import io
        from contextlib import redirect_stdout
        parser = mod.build_parser()
        args = parser.parse_args(["check-in-progress", "--cr-path", str(self.cr_path)])
        buf = io.StringIO()
        with redirect_stdout(buf):
            args.func(args)
        return json.loads(buf.getvalue())

    def _write_progress(self, text):
        (self.cr_path / "progress.md").write_text(text, encoding="utf-8", newline="\n")

    def test_update_in_progress_keeps_dash_completed_date(self):
        self._run([
            "update", "--cr-path", str(self.cr_path), "--step", "4a",
            "--state", "🔄 進行中", "--detail", "Step A: Discovery中",
        ])
        text = (self.cr_path / "progress.md").read_text(encoding="utf-8")
        self.assertIn("| 4a | スペックアウト | AI | 🔄 進行中 | Step A: Discovery中 | - | - |", text)
        today = datetime.date.today().isoformat()
        self.assertIn(f"**最終更新：** {today}", text)

    def test_update_complete_sets_completed_date_and_artifact_link(self):
        self._run([
            "update", "--cr-path", str(self.cr_path), "--step", "2",
            "--state", "✅ 完了", "--detail", "-", "--artifact-link", "[ANA.md](ANA.md)",
        ])
        text = (self.cr_path / "progress.md").read_text(encoding="utf-8")
        today = datetime.date.today().isoformat()
        self.assertIn(f"| 2 | 要求分析・整理 | AI | ✅ 完了 | - | [ANA.md](ANA.md) | {today} |", text)

    def test_update_complete_removes_matching_warning_lines_only(self):
        self._run(["note-add", "--cr-path", str(self.cr_path), "--step", "2", "--text", "未解決指摘あり"])
        self._run(["note-add", "--cr-path", str(self.cr_path), "--step", "4a", "--text", "別工程の警告"])
        self._run([
            "update", "--cr-path", str(self.cr_path), "--step", "2",
            "--state", "✅ 完了", "--detail", "-",
        ])
        text = (self.cr_path / "progress.md").read_text(encoding="utf-8")
        self.assertNotIn("⚠️ 工程2: 未解決指摘あり", text)
        self.assertIn("⚠️ 工程4a: 別工程の警告", text)

    def test_update_artifact_link_applies_even_when_not_complete(self):
        self._run([
            "update", "--cr-path", str(self.cr_path), "--step", "4a",
            "--state", "🔄 進行中", "--detail", "Step C': TM生成中",
            "--artifact-link", "[TM.md](TM.md)",
        ])
        text = (self.cr_path / "progress.md").read_text(encoding="utf-8")
        self.assertIn("| 4a | スペックアウト | AI | 🔄 進行中 | Step C': TM生成中 | [TM.md](TM.md) | - |", text)

    def test_update_artifact_link_dash_clears_existing_link(self):
        self._run([
            "update", "--cr-path", str(self.cr_path), "--step", "4a",
            "--state", "🔄 進行中", "--detail", "-",
            "--artifact-link", "[DSN.md](05_architecture/DSN.md)",
        ])
        seeded = (self.cr_path / "progress.md").read_text(encoding="utf-8")
        self.assertIn(
            "| 4a | スペックアウト | AI | 🔄 進行中 | - | [DSN.md](05_architecture/DSN.md) | - |",
            seeded,
        )
        self._run([
            "update", "--cr-path", str(self.cr_path), "--step", "4a",
            "--state", "⬜ 未着手", "--detail", "-", "--artifact-link", "-",
        ])
        text = (self.cr_path / "progress.md").read_text(encoding="utf-8")
        self.assertIn("| 4a | スペックアウト | AI | ⬜ 未着手 | - | - | - |", text)
        self.assertNotIn("05_architecture/DSN.md", text)

    def test_update_without_artifact_link_preserves_existing_link(self):
        self._run([
            "update", "--cr-path", str(self.cr_path), "--step", "4a",
            "--state", "🔄 進行中", "--detail", "Step C': TM生成中",
            "--artifact-link", "[TM.md](03_change-requirements/TM.md)",
        ])
        self._run([
            "update", "--cr-path", str(self.cr_path), "--step", "4a",
            "--state", "✅ 完了", "--detail", "-",
        ])
        text = (self.cr_path / "progress.md").read_text(encoding="utf-8")
        today = datetime.date.today().isoformat()
        self.assertIn(
            f"| 4a | スペックアウト | AI | ✅ 完了 | - | [TM.md](03_change-requirements/TM.md) | {today} |",
            text,
        )

    def test_update_without_detail_preserves_existing_detail(self):
        self._run([
            "update", "--cr-path", str(self.cr_path), "--step", "2",
            "--state", "🔁 差し戻し",
        ])
        text = (self.cr_path / "progress.md").read_text(encoding="utf-8")
        self.assertIn("| 2 | 要求分析・整理 | AI | 🔁 差し戻し | Step A: 分析中 | - | - |", text)

    def test_update_artifact_link_rejects_non_markdown_link_format(self):
        with self.assertRaises(SystemExit):
            self._run([
                "update", "--cr-path", str(self.cr_path), "--step", "4a",
                "--state", "✅ 完了", "--detail", "-",
                "--artifact-link", "04_specout/SPO.md",
            ])

    def test_update_artifact_link_rejects_unnecessary_dotdot_inside_cr_path(self):
        (self.cr_path / "04_specout").mkdir()
        (self.cr_path / "04_specout" / "SPO.md").write_text("x", encoding="utf-8")
        # `../{CR_PATH名}/...` は一度外へ出て同じ CR_PATH へ戻るため、CR_PATH 配下を指す
        # にもかかわらず `../` を使っている不正なケースに相当する。
        rel = f"../{self.cr_path.name}/04_specout/SPO.md"
        with self.assertRaises(SystemExit):
            self._run([
                "update", "--cr-path", str(self.cr_path), "--step", "4a",
                "--state", "✅ 完了", "--detail", "-",
                "--artifact-link", f"[SPO.md]({rel})",
            ])

    def test_update_artifact_link_allows_dotdot_outside_cr_path(self):
        outside = self.cr_path.parent / f"sibling-{id(self)}"
        outside.mkdir()
        self.addCleanup(lambda: __import__("shutil").rmtree(outside, ignore_errors=True))
        (outside / "overview.md").write_text("x", encoding="utf-8")
        rel = f"../{outside.name}/overview.md"
        self._run([
            "update", "--cr-path", str(self.cr_path), "--step", "4a",
            "--state", "✅ 完了", "--detail", "-",
            "--artifact-link", f"[overview.md]({rel})",
        ])
        text = (self.cr_path / "progress.md").read_text(encoding="utf-8")
        self.assertIn(f"[overview.md]({rel})", text)

    def test_update_artifact_link_missing_target_warns_but_does_not_fail(self):
        import io
        from contextlib import redirect_stderr

        buf = io.StringIO()
        with redirect_stderr(buf):
            self._run([
                "update", "--cr-path", str(self.cr_path), "--step", "4a",
                "--state", "✅ 完了", "--detail", "-",
                "--artifact-link", "[SPO.md](04_specout/SPO.md)",
            ])
        self.assertIn("リンク先が存在しません", buf.getvalue())

    def test_update_artifact_link_rejects_on_skip_out_of_scope_state(self):
        with self.assertRaises(SystemExit):
            self._run([
                "update", "--cr-path", str(self.cr_path), "--step", "4a",
                "--state", "⏭️ スキップ（対象外）", "--detail", "-",
                "--artifact-link", "[SPO.md](04_specout/SPO.md)",
            ])

    def test_update_unknown_step_errors(self):
        with self.assertRaises(SystemExit):
            self._run([
                "update", "--cr-path", str(self.cr_path), "--step", "99",
                "--state", "✅ 完了", "--detail", "-",
            ])

    def test_note_add_and_remove(self):
        self._run(["note-add", "--cr-path", str(self.cr_path), "--step", "4a", "--text", "件数不一致"])
        text = (self.cr_path / "progress.md").read_text(encoding="utf-8")
        self.assertIn("⚠️ 工程4a: 件数不一致", text)
        self._run(["note-remove", "--cr-path", str(self.cr_path), "--step", "4a"])
        text = (self.cr_path / "progress.md").read_text(encoding="utf-8")
        self.assertNotIn("⚠️ 工程4a: 件数不一致", text)

    def _note_add(self, step, text):
        import io
        from contextlib import redirect_stdout
        buf = io.StringIO()
        with redirect_stdout(buf):
            self._run(["note-add", "--cr-path", str(self.cr_path), "--step", step, "--text", text])
        return json.loads(buf.getvalue())

    def _warnings(self):
        text = (self.cr_path / "progress.md").read_text(encoding="utf-8")
        return [line for line in text.split("\n") if line.startswith("⚠️ 工程")]

    def test_note_add_same_line_is_not_repeated(self):
        self.assertEqual(self._note_add("4a", "件数不一致"), {"ok": True, "added": "⚠️ 工程4a: 件数不一致"})
        before = (self.cr_path / "progress.md").read_bytes()
        self.assertEqual(self._note_add("4a", "件数不一致"),
                         {"ok": True, "added": None, "existing": "⚠️ 工程4a: 件数不一致"})
        self.assertEqual((self.cr_path / "progress.md").read_bytes(), before)

    def test_note_add_review_file_path_forms_are_same(self):
        rel = "02_analysis/review/02_analysis-review.md"
        self._note_add("2", f"未解決指摘あり（{rel}）")
        for path in (f"xddp/{self.cr_path.name}/{rel}", f"{self.cr_path}/{rel}"):
            self.assertIsNone(self._note_add("2", f"未解決指摘あり（{path}）")["added"])
        self.assertEqual(self._warnings(), [f"⚠️ 工程2: 未解決指摘あり（{rel}）"])

    def test_note_add_different_lines_are_kept(self):
        for step, text in (("2", "未解決指摘あり（r/a.md）"), ("3", "未解決指摘あり（r/a.md）"),
                           ("2", "未解決指摘あり（r/b.md）"), ("2", "別の文")):
            self.assertIsNotNone(self._note_add(step, text)["added"])
        self.assertEqual(len(self._warnings()), 4)

    def test_note_add_ignores_same_text_outside_notes(self):
        self._write_progress("# p\n\n⚠️ 工程2: x\n\n## 備考・メモ\n")
        self.assertEqual(self._note_add("2", "x")["added"], "⚠️ 工程2: x")
        self.assertEqual(len(self._warnings()), 2)

    def test_note_add_again_after_complete(self):
        self._note_add("2", "x")
        self._run(["update", "--cr-path", str(self.cr_path), "--step", "2", "--state", "✅ 完了", "--detail", "-"])
        self.assertEqual(self._warnings(), [])
        self.assertIsNotNone(self._note_add("2", "x")["added"])

    def test_history_add_survives_complete_transition(self):
        self._run([
            "history-add", "--cr-path", str(self.cr_path), "--step", "4a",
            "--text", "re-discover 実施（2026-01-02）追加エントリポイント: foo",
        ])
        self._run([
            "update", "--cr-path", str(self.cr_path), "--step", "4a",
            "--state", "✅ 完了", "--detail", "-",
        ])
        text = (self.cr_path / "progress.md").read_text(encoding="utf-8")
        self.assertIn("re-discover 実施（2026-01-02）追加エントリポイント: foo", text)

    def _run_history_stdin(self, stdin_text, extra=()):
        import io
        from contextlib import redirect_stdout, redirect_stderr
        parser = mod.build_parser()
        args = parser.parse_args(
            ["history-add", "--cr-path", str(self.cr_path), "--step", "4a", *extra])
        fake = io.TextIOWrapper(io.BytesIO(stdin_text.encode("utf-8")), encoding="utf-8")
        old = sys.stdin
        sys.stdin = fake
        try:
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                args.func(args)
        finally:
            sys.stdin = old

    def test_history_add_text_stdin_keeps_shell_metacharacters(self):
        body = "判定エンジンの確認が失敗（error: can't open \"$HOME/x\" `py`）\n戻り方: 再実行"
        self._run_history_stdin("  " + body + "\n", ["--text-stdin"])
        text = (self.cr_path / "progress.md").read_text(encoding="utf-8")
        self.assertIn(
            "判定エンジンの確認が失敗（error: can't open \"$HOME/x\" `py`） 戻り方: 再実行", text)
        self._run(["update", "--cr-path", str(self.cr_path), "--step", "4a",
                   "--state", "✅ 完了", "--detail", "-"])
        text = (self.cr_path / "progress.md").read_text(encoding="utf-8")
        self.assertIn("戻り方: 再実行", text)

    def test_history_add_text_and_stdin_are_exclusive(self):
        with self.assertRaises(SystemExit) as cm:
            self._run_history_stdin("x", ["--text", "y", "--text-stdin"])
        self.assertEqual(cm.exception.code, 2)

    def test_history_add_requires_text_or_stdin(self):
        with self.assertRaises(SystemExit) as cm:
            self._run_history_stdin("x")
        self.assertEqual(cm.exception.code, 2)

    def test_history_add_empty_stdin_is_usage_error(self):
        before = (self.cr_path / "progress.md").read_text(encoding="utf-8")
        with self.assertRaises(SystemExit) as cm:
            self._run_history_stdin(" \n \n", ["--text-stdin"])
        self.assertEqual(cm.exception.code, 2)
        self.assertEqual((self.cr_path / "progress.md").read_text(encoding="utf-8"), before)

    def test_close_state_creates_section_and_updates(self):
        self._run([
            "close-state", "--cr-path", str(self.cr_path),
            "--state", "🔄 進行中", "--detail", "Step C: 昇格処理中",
        ])
        text = (self.cr_path / "progress.md").read_text(encoding="utf-8")
        self.assertIn("## xddp-close 進捗", text)
        self.assertIn("**状態：** 🔄 進行中", text)
        self.assertIn("**詳細ステップ：** Step C: 昇格処理中", text)

        self._run([
            "close-state", "--cr-path", str(self.cr_path), "--state", "⏸ 中断",
        ])
        text = (self.cr_path / "progress.md").read_text(encoding="utf-8")
        self.assertIn("**状態：** ⏸ 中断", text)
        self.assertIn("**詳細ステップ：** Step C: 昇格処理中", text)
        self.assertEqual(text.count("## xddp-close 進捗"), 1)

    def test_show_returns_row_as_json(self):
        parser = mod.build_parser()
        args = parser.parse_args(["show", "--cr-path", str(self.cr_path), "--step", "1"])
        import io
        from contextlib import redirect_stdout
        buf = io.StringIO()
        with redirect_stdout(buf):
            args.func(args)
        result = json.loads(buf.getvalue())
        self.assertEqual(result["state"], "✅ 完了")
        self.assertEqual(result["completed_date"], "2026-01-01")

    def test_missing_file_errors(self):
        empty_dir = Path(self.tmpdir.name) / "nope"
        with self.assertRaises(SystemExit):
            self._run(["show", "--cr-path", str(empty_dir), "--step", "1"])

    def test_set_profile_inserts_header_when_missing(self):
        # SAMPLE（モジュール冒頭のフィクスチャ）には `**CRプロファイル：**` 行がない
        # （§3.3 以前に生成された旧形式 progress.md を模す）。
        self._run(["set-profile", "--cr-path", str(self.cr_path), "--profile", "quick"])
        text = (self.cr_path / "progress.md").read_text(encoding="utf-8")
        self.assertIn("**CRプロファイル：** quick", text)
        lines = text.split("\n")
        title_idx = next(i for i, line in enumerate(lines) if line.startswith("**タイトル：**"))
        self.assertTrue(lines[title_idx + 1].startswith("**CRプロファイル：**"))

    def test_set_profile_replaces_existing_header(self):
        profiled = SAMPLE.replace(
            "**タイトル：** テスト用CR\n",
            "**タイトル：** テスト用CR\n**CRプロファイル：** full\n",
        )
        (self.cr_path / "progress.md").write_text(profiled, encoding="utf-8", newline="\n")
        parser = mod.build_parser()
        args = parser.parse_args([
            "set-profile", "--cr-path", str(self.cr_path), "--profile", "quick",
        ])
        import io
        from contextlib import redirect_stdout
        buf = io.StringIO()
        with redirect_stdout(buf):
            args.func(args)
        result = json.loads(buf.getvalue())
        self.assertEqual(result["old_profile"], "full")
        self.assertEqual(result["new_profile"], "quick")
        text = (self.cr_path / "progress.md").read_text(encoding="utf-8")
        self.assertIn("**CRプロファイル：** quick", text)
        self.assertNotIn("**CRプロファイル：** full", text)

    def test_set_profile_invalid_value_errors(self):
        for bad in ("Quick", "my profile", "a_b"):
            with self.assertRaises(SystemExit):
                self._run(["set-profile", "--cr-path", str(self.cr_path), "--profile", bad])

    def test_set_profile_accepts_custom_name(self):
        self._run(["set-profile", "--cr-path", str(self.cr_path), "--profile", "my-profile-2"])
        text = (self.cr_path / "progress.md").read_text(encoding="utf-8")
        self.assertIn("**CRプロファイル：** my-profile-2", text)

    def test_check_in_progress_detects_active_table_row(self):
        # SAMPLE の工程2行 (🔄 進行中) がそのまま該当する
        result = self._run_check_in_progress()
        self.assertTrue(result["in_progress"])
        self.assertTrue(result["table_in_progress"])
        self.assertEqual(result["last_active_step"], "2")
        self.assertFalse(result["close_progress_in_progress"])

    def test_check_in_progress_last_active_step_is_the_last_matching_row(self):
        multi = SAMPLE.replace(
            "| 4a | スペックアウト | AI | ⬜ 未着手 | - | - | - |",
            "| 4a | スペックアウト | AI | 👀 レビュー待ち | Step A3 | - | - |",
        )
        self._write_progress(multi)
        result = self._run_check_in_progress()
        self.assertEqual(result["last_active_step"], "4a")

    def test_check_in_progress_all_terminal_and_no_sections_is_not_in_progress(self):
        terminal = SAMPLE.replace(
            "| 2 | 要求分析・整理 | AI | 🔄 進行中 | Step A: 分析中 | - | - |",
            "| 2 | 要求分析・整理 | AI | ✅ 完了 | - | - | 2026-01-01 |",
        )
        self._write_progress(terminal)
        result = self._run_check_in_progress()
        self.assertFalse(result["in_progress"])
        self.assertFalse(result["table_in_progress"])
        self.assertIsNone(result["last_active_step"])
        self.assertFalse(result["close_progress_in_progress"])

    def test_check_in_progress_close_progress_paused_without_cr_close(self):
        terminal = SAMPLE.replace(
            "| 2 | 要求分析・整理 | AI | 🔄 進行中 | Step A: 分析中 | - | - |",
            "| 2 | 要求分析・整理 | AI | ✅ 完了 | - | - | 2026-01-01 |",
        ) + "\n---\n\n## xddp-close 進捗\n\n**状態：** ⏸ 中断\n**詳細ステップ：** Step C: 昇格処理中\n\n"
        self._write_progress(terminal)
        result = self._run_check_in_progress()
        self.assertTrue(result["in_progress"])
        self.assertFalse(result["table_in_progress"])
        self.assertTrue(result["close_progress_in_progress"])

    def test_check_in_progress_excludes_close_progress_when_cr_closed(self):
        closed = SAMPLE.replace(
            "| 2 | 要求分析・整理 | AI | 🔄 進行中 | Step A: 分析中 | - | - |",
            "| 2 | 要求分析・整理 | AI | ✅ 完了 | - | - | 2026-01-01 |",
        ) + "\n---\n\n## xddp-close 進捗\n\n**状態：** ⏸ 中断\n**詳細ステップ：** Step C: 昇格処理中\n\n---\n\n## CR クローズ\n\n**完了日：** 2026-01-02\n"
        self._write_progress(closed)
        result = self._run_check_in_progress()
        self.assertFalse(result["in_progress"])
        self.assertFalse(result["close_progress_in_progress"])

    def test_check_in_progress_table_and_close_progress_both_true_independently(self):
        # xddp-close Step C0-4 後に /xddp-11-specs を再実行した直後の正規ウィンドウ
        # （条件(a)(b)が同時に真になるケース。AIレビュー指摘 #5）
        both = SAMPLE + "\n---\n\n## xddp-close 進捗\n\n**状態：** 🔄 進行中\n**詳細ステップ：** Step C: 昇格処理中\n\n"
        self._write_progress(both)
        result = self._run_check_in_progress()
        self.assertTrue(result["table_in_progress"])
        self.assertTrue(result["close_progress_in_progress"])
        self.assertTrue(result["in_progress"])

    def test_check_in_progress_extracts_close_progress_detail(self):
        terminal = SAMPLE.replace(
            "| 2 | 要求分析・整理 | AI | 🔄 進行中 | Step A: 分析中 | - | - |",
            "| 2 | 要求分析・整理 | AI | ✅ 完了 | - | - | 2026-01-01 |",
        ) + "\n---\n\n## xddp-close 進捗\n\n**状態：** ⏸ 中断\n**詳細ステップ：** Step C: 昇格処理中\n\n"
        self._write_progress(terminal)
        result = self._run_check_in_progress()
        self.assertEqual(result["close_progress_detail"], "Step C: 昇格処理中")

    def test_check_in_progress_missing_progress_md_errors(self):
        empty_dir = Path(self.tmpdir.name) / "nope"
        with self.assertRaises(SystemExit):
            self._run(["check-in-progress", "--cr-path", str(empty_dir)])

    def test_check_in_progress_corrupted_table_header_errors(self):
        corrupted = SAMPLE.replace(
            "| # | 工程 | 担当 | 状態 | 詳細ステップ | 成果物 | 完了日 |",
            "| # | 工程 | 担当 | 状態 |",
        )
        self._write_progress(corrupted)
        with self.assertRaises(SystemExit):
            self._run(["check-in-progress", "--cr-path", str(self.cr_path)])



class RepoRowsTestCase(unittest.TestCase):
    """リポジトリ別の進捗表に残った未完了の値。"""

    HEAD = ("# 進捗管理\n\n" + mod.PROGRESS_TABLE_HEADER + "\n|---|---|---|---|---|---|---|\n"
            "| 7 | コーディング | AI | 🔄 進行中 | - | - | - |\n| 9 | テスト設計 | AI | 🔄 進行中 | - | - | - |\n\n"
            "## 備考・メモ\n\n")
    T7 = ("## 工程7 コーディング進捗（リポジトリ別）\n| リポジトリ | 状態 | 完了日 |\n|---|---|---|\n"
          "| a | 🔄 進行中 | - |\n| b | ⏳ 未着手 | - |\n| cross/検証 | ⏳ 未着手 | - |\n\n")
    T9 = ("## 工程9 テスト仕様書進捗（リポジトリ別）\n| リポジトリ | 生成 | レビュー | 完了日 |\n|---|---|---|---|\n"
          "| a | ✅ 完了 | 🔄 進行中 | - |\n| b | ✅ 完了 | ⏳ 未着手 | 2026-01-01 |\n"
          "| c | 🔄 人の判断待ち（🔴 1 件） | ⏳ 未着手 | - |\n| d | ⏳ 未着手 | — | - |\n")

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.cr = Path(tmp.name) / "CR-T"
        self.progress = self.cr / "progress.md"
        for rel in ("07_coding/CODING-CR-T-a.md", "07_coding/CODING-CR-T-x-b.md", "08_code-review/VERIFY-CR-T-cross.md",
                    "09_test-spec/a/TSP-CR-T.md", *(f"09_test-spec/{r}/review/09_test-spec-review.md" for r in "abc")):
            (self.cr / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.cr / rel).write_text("x", encoding="utf-8")
        self.progress.write_text(self.HEAD + self.T7 + self.T9, encoding="utf-8")

    def _update(self, step, state="✅ 完了"):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            args = mod.build_parser().parse_args(["update", "--cr-path", str(self.cr), "--step", step, "--state", state])
            args.func(args)
        return json.loads(out.getvalue()), err.getvalue(), self.progress.read_text(encoding="utf-8")

    def test_step9(self):
        today = datetime.date.today().isoformat()
        out, _, text = self._update("9")
        self.assertEqual(out["repo_rows_closed"], [{"repo": r, "column": "レビュー"} for r in "abc"])
        self.assertIn(f"| a | ✅ 完了 | ✅ 完了 | {today} |", text)
        self.assertIn("| b | ✅ 完了 | ✅ 完了 | 2026-01-01 |", text)
        self.assertIn("| c | 🔄 人の判断待ち（🔴 1 件） | ✅ 完了 | - |", text)
        self.assertIn("| d | ⏳ 未着手 | — | - |", text)
        self.assertIn(self.T7, text)

    def test_step7_uses_exact_repo_name_and_cross_row(self):
        out, _, text = self._update("7")
        self.assertEqual([c["repo"] for c in out["repo_rows_closed"]], ["a", "cross/検証"])
        self.assertIn("| b | ⏳ 未着手 | - |", text)
        self.assertIn(self.T9, text)

    def test_other_states_and_no_table(self):
        for state in ("🔄 進行中", "👀 レビュー待ち", "🔁 差し戻し"):
            out, _, text = self._update("9", state)
            self.assertEqual(out["repo_rows_closed"], [])
            self.assertIn(self.T9, text)
        self.progress.write_text(self.HEAD, encoding="utf-8")
        self.assertEqual(self._update("9")[0]["repo_rows_closed"], [])

    def test_failure_does_not_stop_update(self):
        with mock.patch.object(mod, "close_repo_rows", side_effect=OSError("x")):
            out, err, text = self._update("9")
        self.assertTrue(out["ok"])
        self.assertIn("⚠️ リポジトリ別の進捗表を直せませんでした", err)
        self.assertIn("| 9 | テスト設計 | AI | ✅ 完了 |", text)


class DevelopmentModeHeaderTestCase(unittest.TestCase):
    """テンプレートから作った progress.md（`**開発モード：**` 行あり）で各サブコマンドが動くこと。"""

    TEMPLATE = (Path(__file__).resolve().parents[3]
                / "xddp-01-init" / "templates" / "00_progress-management-template.md")

    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.cr_path = Path(self.tmpdir.name)
        text = self.TEMPLATE.read_text(encoding="utf-8")
        for k, v in (("{CR番号}", "CR-1"), ("{変更タイトル}", "t"), ("{CRプロファイル}", "full"),
                     ("{開発モード}", "defect"), ("{YYYY-MM-DD}", "2026-12-06")):
            text = text.replace(k, v)
        (self.cr_path / "progress.md").write_text(text, encoding="utf-8", newline="\n")

    def tearDown(self):
        self.tmpdir.cleanup()

    def _run(self, argv):
        import io
        from contextlib import redirect_stdout
        args = mod.build_parser().parse_args(argv)
        buf = io.StringIO()
        with redirect_stdout(buf):
            args.func(args)
        return buf.getvalue()

    def test_template_has_development_mode_line(self):
        self.assertIn("**開発モード：** {開発モード}", self.TEMPLATE.read_text(encoding="utf-8"))

    def test_subcommands_work_and_keep_mode_line(self):
        cp = str(self.cr_path)
        self._run(["update", "--cr-path", cp, "--step", "1", "--state", "🔄 進行中", "--detail", "Step 2: 調査中"])
        self._run(["history-add", "--cr-path", cp, "--step", "1", "--text", "調査を始めた"])
        shown = json.loads(self._run(["show", "--cr-path", cp, "--step", "1"]))
        self.assertEqual(shown["state"], "🔄 進行中")
        self._run(["set-profile", "--cr-path", cp, "--profile", "quick"])
        self.assertTrue(json.loads(self._run(["check-in-progress", "--cr-path", cp]))["in_progress"])
        text = (self.cr_path / "progress.md").read_text(encoding="utf-8")
        self.assertEqual(text.count("**開発モード：** defect"), 1)
        self.assertIn("**CRプロファイル：** quick", text)


if __name__ == "__main__":
    unittest.main()
