import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import xddp_gate_message as mod  # noqa: E402
import xddp_resume  # noqa: E402
from test_crs_open_items import HEADER, ur_block  # noqa: E402

PROGRESS = """# 進捗管理

| # | 工程 | 担当 | 状態 | 詳細ステップ | 成果物 | 完了日 |
|---|---|---|---|---|---|---|
| 1 | 要求書作成 | 人 | ✅ 完了 | - | - | - |
| 2 | 要求分析・整理 | AI | ✅ 完了 | - | - | - |
| 3 | 変更要求仕様書作成 | AI | 👀 レビュー待ち | Step B2: 人レビュー待ち | - | - |

## 備考・メモ

⚠️ 工程2: 残り
"""
S5 = "\n## 5. 未決事項\n\n| # | 項目 | 内容 | 対応期限 |\n|---|---|---|---|\n| Q1 | 期限 | いつまでか | - |\n"
END = ("レビューと修正が完了したら「**レビュー完了**」と入力してください。\n"
       "変更がなければそのまま「**レビュー完了**」と入力してください。")


class GateMessageTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.cr = Path(tmp.name) / "CR-T"
        (self.cr / "03_change-requirements").mkdir(parents=True)
        self.crs = self.cr / "03_change-requirements" / "CRS-CR-T.md"
        self.crs.write_text(HEADER + ur_block() + S5, encoding="utf-8")
        self.progress = self.cr / "progress.md"
        self.progress.write_text(PROGRESS, encoding="utf-8")
        self.file = self.cr / "review-request.md"

    def run_main(self, argv, stdin=""):
        out, err = io.StringIO(), io.StringIO()
        fake = mock.Mock(buffer=io.BytesIO(stdin.encode("utf-8")))
        with redirect_stdout(out), redirect_stderr(err), mock.patch.object(sys, "stdin", fake):
            try:
                code = mod.main(argv)
            except SystemExit as e:
                code = e.code
        return code, out.getvalue(), err.getvalue()

    def write(self, stdin="[[artifacts]]\n- 成果物: `a.md`\n", *extra):
        return self.run_main(["write", "--cr-path", str(self.cr), "--step", "3", "--label", "Step B2", *extra], stdin)

    def test_full_message_has_the_fixed_form_and_order(self):
        parts = "[[intro]]\n警告1\n\n警告2 `$HOME` $(x)\n[[artifacts]]\n- 成果物: `a.md`\n  - AIレビュー: `b.md`\n[[option]]\n**図が必要な場合：**\n`/x --detail`\n"
        with mock.patch.object(mod, "make_brief", return_value={
                "brief_path": "p/.review-brief.md", "est_total_min": 7,
                "top": [{"file": "a.md", "marker_type": "確信度", "location": "3行目"}]}):
            code, out, err = self.write(parts, "--revise-command", "`/xddp-revise CR-T req`", "--open-items")
        self.assertEqual((code, err), (0, ""))
        body = (
            "✅ AIレビューが完了しました。続いて人によるレビューをお願いします。\n"
            "警告1\n\n警告2 `$HOME` $(x)\n"
            "⚠️ 変更要求仕様書に未決の項目が 1 件あります（決めるのは人です）:\n"
            "- 未決事項 Q1：期限 — いつまでか\n"
            "- 成果物: `a.md`\n  - AIレビュー: `b.md`\n"
            "📋 レビューブリーフを生成しました: p/.review-brief.md\n"
            "⚠️ 重点確認箇所トップ1:\n- a.md: 確信度（3行目）\n"
            "推奨レビュー時間の目安: 約 7 分\n\n"
            "**修正方法：**\n- 直接ファイルを編集する\n"
            "- AIに修正を依頼する場合: `/xddp-revise CR-T req`\n"
            "**図が必要な場合：**\n`/x --detail`\n\n" + END)
        self.assertEqual(self.file.read_text(encoding="utf-8"),
                         f"# 人レビューの案内（工程3 Step B2）\n\n> スクリプトが作った案内。直接編集しない。\n\n{body}\n")
        first, blank, *lines = out.splitlines()
        self.assertEqual((first, blank), (f"📄 人レビューの案内の全文: {self.file}", ""))
        self.assertTrue(all(line.startswith(">") for line in lines))
        self.assertEqual([line[2:] for line in lines], body.split("\n"))

    def test_only_artifacts(self):
        code, out, _ = self.write()
        self.assertEqual(code, 0)
        text = self.file.read_text(encoding="utf-8")
        self.assertIn("レビューブリーフを生成しました", text)
        self.assertTrue((self.cr / ".review-brief.md").exists())
        self.assertNotIn("AIに修正を依頼", text)
        self.assertNotIn("未決", text)
        self.assertIn("- 直接ファイルを編集する\n\nレビューと修正", text)

    def test_blank_optional_part_is_ignored(self):
        self.assertEqual(self.write("[[intro]]\n\n[[artifacts]]\n- a\n[[option]]\n\n")[0], 0)
        self.assertIn("お願いします。\n- a\n", self.file.read_text(encoding="utf-8"))

    def test_bad_input_writes_nothing(self):
        for text in ("", "[[intro]]\nx\n", "[[artifacts]]\n\n", "前の文\n[[artifacts]]\n- a\n",
                     "[[artifacts]]\n- a\n[[artifacts]]\n- b\n"):
            with self.subTest(text=text):
                code, out, err = self.write(text)
                self.assertEqual((code, out), (2, ""))
                self.assertIn("error:", err)
                self.assertFalse(self.file.exists())
        self.assertEqual(self.progress.read_text(encoding="utf-8"), PROGRESS)

    def resume(self, *argv, step="3"):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(xddp_resume.main([argv[0], "--cr-path", str(self.cr), "--step", step, *argv[1:]]), 0)

    def unfinished(self, rel="03_change-requirements/review/r.md", step="3"):
        path = self.cr / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("**レビュー回数：** 1回目\n\n## 2. 指摘\n\n| # | 重要度 | 対応状況 |\n|---|---|---|\n"
                        "| 1 | 🔴 重大 | ⬜ 未対応 |\n", encoding="utf-8")
        self.resume("init", "--profile", "full", "--mode", "change", step=step)
        self.resume("done", "--unit", f"review:{rel}#r1", "--outputs", rel, step=step)
        return rel

    def test_unfinished_review_stops_the_gate(self):
        self.assertEqual(self.write()[0], 0)                     # 前の案内と progress.md の行がある
        rel = self.unfinished()
        for stdin in ("[[artifacts]]\n- a\n", "[[intro]]\n部品の誤り\n"):
            with self.subTest(stdin=stdin):
                code, out, err = self.write(stdin)
                self.assertEqual((code, out), (3, ""))
                self.assertIn(f"- {rel}: 1回目のレビューの", err)
                self.assertIn("ゲートを開かず", err)
                self.assertFalse(self.file.exists())
                self.assertEqual(self.progress.read_text(encoding="utf-8").rstrip(), PROGRESS.rstrip())
        self.resume("done", "--unit", f"review:{rel}", "--outputs", rel)
        self.assertEqual(self.write()[0], 0)                     # 続きが済めば通る
        self.assertIn("✅ AIレビューが完了しました", self.file.read_text(encoding="utf-8"))

    def test_unfinished_review_is_told_when_going_on(self):
        rel = self.unfinished()
        for option in ("--resume", "--accept-unfinished"):
            with self.subTest(option=option):
                self.assertEqual(self.write("[[artifacts]]\n- a\n", option)[0], 0)
                text = self.file.read_text(encoding="utf-8")
                self.assertIn(f"⚠️ AI のレビューと修正が終わっていないまま、人のレビューに進んでいます（{rel}）。", text)
                self.assertNotIn("AIレビューが完了しました", text)

    def test_resumed_gate_offers_redo(self):
        parts = "[[artifacts]]\n- a\n[[redo]]\nSPO の仕上げからやり直す\n"
        self.assertEqual(self.write(parts)[0], 0)
        text = self.file.read_text(encoding="utf-8")
        self.assertNotIn("前回の続き", text)
        self.assertNotIn("SPO の仕上げ", text)
        self.assertEqual(self.write(parts, "--resume")[0], 0)
        text = self.file.read_text(encoding="utf-8")
        self.assertLess(text.index("✅ AIレビューが完了しました"), text.index("ℹ️ 前回の続きです"))
        self.assertLess(text.index("と入力してください: SPO の仕上げからやり直す\n"), text.index("- a\n"))
        self.unfinished()
        self.assertEqual(self.write("[[artifacts]]\n- a\n", "--resume")[0], 0)
        text = self.file.read_text(encoding="utf-8")
        self.assertLess(text.index("⚠️ AI のレビューと修正が終わっていない"), text.index("ℹ️ 前回の続きです"))
        self.assertIn(f"「**作り直す**」と入力してください: {mod.REDO_DEFAULT}\n", text)

    def test_review_without_any_record(self):
        rel, crs = "03_change-requirements/review/03_change-requirements-review.md", "03_change-requirements/CRS-CR-1.md"
        self.resume("init", "--profile", "full", "--mode", "change")
        path = self.cr / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("**レビュアー：** AI  \n**レビュー回数：** 1回目  \n\n## 2. 指摘\n\n| # | 重要度 | 対応状況 |\n|---|---|---|\n"
                        "| 1 | 🔴 重大 | ⬜ 未対応 |\n", encoding="utf-8")
        (self.cr / crs).write_text("crs", encoding="utf-8")
        self.resume("done", "--unit", "crs", "--outputs", crs)
        code, _, err = self.write("[[artifacts]]\n- a\n")
        self.assertEqual(code, 3)
        self.assertIn(f"- {rel}: 1回目のレビューの指摘の修正をやり直し", err)
        for option in ("--resume", "--accept-unfinished"):
            self.assertEqual(self.write("[[artifacts]]\n- a\n", option)[0], 0)
            self.assertIn(f"終わっていないまま、人のレビューに進んでいます（{rel}）", self.file.read_text(encoding="utf-8"))

    def test_second_gate_is_not_stopped_by_the_first(self):
        self.unfinished()
        self.resume("done", "--unit", "gate:Step B2")
        self.assertEqual(self.write()[0], 0)

    def test_broken_or_dropped_record_does_not_stop(self):
        rel = self.unfinished()
        self.resume("drop", "--unit-prefix", f"review:{rel}#")
        self.assertEqual(self.write()[0], 0)
        (self.cr / ".step-resume-3.json").write_text("{", encoding="utf-8")
        self.assertEqual(self.write()[0], 0)

    def gate9(self, *extra, step="9"):
        return self.run_main(["write", "--cr-path", str(self.cr), "--step", step, "--label", "L", *extra],
                             "[[artifacts]]\n- a\n")

    def test_step9_closes_leftover_review_cells(self):
        for step, name in (("9", "工程9"), ("6a", "工程6a")):
            self.progress.write_text(PROGRESS + f"\n## {name} 進捗（リポジトリ別）\n| リポジトリ | 生成 | レビュー | 完了日 |\n"
                                     "|---|---|---|---|\n| a | ⏳ 未着手 | 🔄 進行中 | - |\n", encoding="utf-8")
            before = "| a | ⏳ 未着手 | 🔄 進行中 | - |"
            for d in ("09_test-spec/a/review", "06_design/a/review"):
                (self.cr / d).mkdir(parents=True, exist_ok=True)
                (self.cr / d / "x-review.md").write_text("x", encoding="utf-8")
            record = self.cr / f".step-resume-{step}.json"
            self.assertEqual(self.gate9(step=step)[0], 0)  # 記録が無い
            self.assertIn(before, self.progress.read_text(encoding="utf-8"))
            record.write_text("{", encoding="utf-8")  # 記録が壊れている
            self.assertEqual(self.gate9(step=step)[0], 0)
            self.assertIn(before, self.progress.read_text(encoding="utf-8"))
            with mock.patch.object(xddp_resume, "load", return_value=({"units": []}, False)):
                item = [{"review": "09_test-spec/a/review/x-review.md", "next": "n", "round": 1}]
                with mock.patch.object(mod, "unfinished_reviews", return_value=item):
                    for extra, code in (((), 3), (("--resume",), 0), (("--accept-unfinished",), 0)):
                        self.assertEqual(self.gate9(*extra, step=step)[0], code)
                        self.assertIn(before, self.progress.read_text(encoding="utf-8"))
                self.assertEqual(self.gate9(step=step)[0], 0)
            after = "| a | ⏳ 未着手 | ✅ 完了 | - |" if step == "9" else before
            self.assertIn(after, self.progress.read_text(encoding="utf-8"))

    def test_step9_without_progress_still_writes(self):
        self.progress.unlink()
        with mock.patch.object(xddp_resume, "load", return_value=({"units": []}, False)):
            code, out, err = self.gate9()
        self.assertEqual(code, 0)
        self.assertIn("リポジトリ別の進捗表を直せませんでした", err)
        self.assertTrue(self.file.is_file())

    def test_missing_cr_folder_and_unwritable_file(self):
        for cmd in ("write", "clear"):
            argv = [cmd, "--cr-path", str(self.cr / "none")] + (["--step", "3", "--label", "L"] if cmd == "write" else [])
            self.assertEqual(self.run_main(argv, "[[artifacts]]\n- a\n")[0], 2)
        self.file.mkdir()
        self.assertEqual(self.write()[0], 2)
        self.assertEqual(self.progress.read_text(encoding="utf-8"), PROGRESS)

    def test_open_items_zero(self):
        self.crs.write_text(HEADER + ur_block(), encoding="utf-8")
        code, out, err = self.write("[[artifacts]]\n- a\n", "--open-items")
        self.assertEqual((code, err), (0, ""))
        self.assertNotIn("未決", out)

    def test_open_items_unreadable(self):
        self.crs.unlink()
        code, out, err = self.write("[[artifacts]]\n- a\n", "--open-items")
        self.assertEqual(code, 0)
        self.assertIn(f"> {mod.OPEN_ITEMS_FAILED}", out)
        self.assertIn("⚠️ 未決の項目を確認できませんでした", err)

    def test_open_items_uncaught_exception_is_not_read_as_open(self):
        crashed = subprocess.CompletedProcess([], 1, "", "Traceback ...")
        with mock.patch.object(mod, "_run_script", return_value=crashed):
            code, out, _ = self.write("[[artifacts]]\n- a\n", "--open-items")
        self.assertEqual(code, 0)
        self.assertIn(mod.OPEN_ITEMS_FAILED, self.file.read_text(encoding="utf-8"))

    def test_crs_views(self):
        folder = self.cr / "03_change-requirements"
        html, excel = folder / "CRS-CR-T-view.html", folder / "CRS-CR-T.xlsx"
        head = "- 見やすい形式（CRS の「2. 要求と仕様」・未決事項・気づき・付記・変更履歴を写したもの。それ以外の章は CRS で確認する）:\n"
        t_html = (f"  - （HTML）`{html}`（ブラウザで開く。絞り込み・検索・指摘の入力ができる）\n"
                  "    - 指摘を書いたら、`/xddp-crs-view CR-T` に続けて「指摘を.md出力」か「指摘をコピー」の内容を貼り付ける。"
                  "取り込んだ後、`/xddp-revise CR-T req` で CRS に反映する\n")
        t_excel = (f"  - （Excel）`{excel}`\n"
                   "    - 直したら、保存してから「レビュー完了」と入力する。CRS に取り込むかを確認する\n")
        html.touch()
        excel.touch()
        for names, expected, warning in (
                ("html,excel", head + t_html + t_excel, ""), (" excel , html ", head + t_html + t_excel, ""),
                ("html", head + t_html, ""), ("excel", head + t_excel, ""), ("", "", ""),
                ("html,xlsx", head + t_html, "知らない名前を読み飛ばしました: xlsx")):
            with self.subTest(names=names):
                code, _, err = self.write("[[artifacts]]\n- a\n", "--crs-views", names)
                self.assertEqual(code, 0)
                self.assertIn(f"\n- a\n{expected}📋 レビューブリーフ", self.file.read_text(encoding="utf-8"))
                self.assertIn(warning, err) if warning else self.assertEqual(err, "")
        excel.unlink()
        _, _, err = self.write("[[artifacts]]\n- a\n", "--crs-views", "html,excel")
        self.assertIn(f"- a\n{head}{t_html}📋", self.file.read_text(encoding="utf-8"))
        self.assertIn(str(excel), err)
        html.unlink()
        self.assertEqual(self.write("[[artifacts]]\n- a\n", "--crs-views", "html,excel")[0], 0)
        self.assertNotIn("見やすい形式", self.file.read_text(encoding="utf-8"))

    def test_brief_failure_does_not_stop_the_gate(self):
        (self.cr / ".phase-baseline-3.json").write_text("{", encoding="utf-8")
        code, out, err = self.write()
        self.assertEqual(code, 0)
        self.assertIn("⚠️ レビューブリーフを作れませんでした", err)
        self.assertNotIn("レビューブリーフ", self.file.read_text(encoding="utf-8"))
        self.assertIn(END, self.file.read_text(encoding="utf-8"))

    def test_progress_missing_or_unreadable(self):
        for broken in (b"\xff\xfe\x00", None):
            with self.subTest(broken=broken):
                self.progress.unlink()
                if broken:
                    self.progress.write_bytes(broken)
                code, _, err = self.write()
                self.assertEqual(code, 0)
                self.assertIn("progress.md", err)
                self.assertTrue(self.file.exists())
                if broken is None:
                    self.assertFalse(self.progress.exists())

    def test_one_progress_line_and_clear_restores(self):
        self.write()
        self.write()
        text = self.progress.read_text(encoding="utf-8")
        line = "📋 人レビューの案内: [review-request.md](review-request.md)（工程3 Step B2）"
        self.assertEqual(text.count(mod.PROGRESS_LINE_PREFIX), 1)
        self.assertIn(line, text.splitlines())
        self.assertIn("⚠️ 工程2: 残り", text)
        for _ in range(2):  # 無いときに実行してもよい
            self.assertEqual(self.run_main(["clear", "--cr-path", str(self.cr)]), (0, "", ""))
            self.assertFalse(self.file.exists())
            self.assertEqual(self.progress.read_text(encoding="utf-8"), PROGRESS)
        self.progress.unlink()
        self.assertEqual(self.run_main(["clear", "--cr-path", str(self.cr)]), (0, "", ""))

    def test_line_is_not_counted_as_a_leftover_of_the_previous_step(self):
        import xddp_progress

        def entry():
            out = io.StringIO()
            with redirect_stdout(out), mock.patch.object(sys, "argv", [
                    "xddp_progress.py", "entry", "--cr-path", str(self.cr), "--step", "3",
                    "--profile", "full", "--mode", "change", "--flow", "normal"]):
                xddp_progress.main()
            return json.loads(out.getvalue())
        before = entry()
        self.write()
        self.assertEqual(entry(), before)


if __name__ == "__main__":
    unittest.main()
