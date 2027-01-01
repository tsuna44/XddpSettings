import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import xddp_progress as mod  # noqa: E402
import xddp_resume  # noqa: E402

NAMES = [("1", "要求書作成"), ("2", "要求分析・整理"), ("3", "変更要求仕様書作成"), ("4a", "スペックアウト"),
         ("4b", "変更要求仕様書更新"), ("5", "実装方式検討"), ("6a", "変更設計書作成"), ("6b", "TM生成"),
         ("7", "コーディング"), ("8", "静的検証"), ("9", "テスト設計")]
DONE, TODO, SKIP = "✅ 完了", "⬜ 未着手", "⏭️ スキップ（対象外）"
REVIEW_HEAD = """# レビュー結果

## 2. 指摘事項と対応内容

| # | 重要度 | 場所 | 指摘内容 | 対応内容 | 対応状況 |
|---|--------|------|----------|----------|----------|
"""
REVIEW_TAIL = """
### 重要度の定義

| 記号 | 重要度 | 定義 |
|---|---|---|
| 🔴 | 重大 | ⬜ 未対応 という語があっても数えない |

## 3. 修正確認

| # | 重要度 | 対応状況 |
|---|---|---|
| 1 | 🔴 重大 | ⬜ 未対応 |
"""


class EntryTestCase(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmpdir.cleanup)
        self.cr = Path(self.tmpdir.name) / "xddp" / "CR-1"
        self.cr.mkdir(parents=True)

    def progress(self, states=None, notes=(), command="/xddp-02-analysis CR-1", details=None):
        states, details = states or {}, details or {}
        rows = [f"| {n} | {name} | AI | {states.get(n, TODO)} | {details.get(n, '-')} | - | - |" for n, name in NAMES]
        text = "\n".join([
            "# 進捗管理", "", "**最終更新：** 2026-01-01", "", "## 工程進捗", "", mod.PROGRESS_TABLE_HEADER,
            "|---|---|---|---|---|---|---|", *rows, "", "---", "", "## 次に実行すべきコマンド", "", "```", command, "```",
            "", "---", "", "## 備考・メモ", "", *notes, "", "---", ""])
        (self.cr / "progress.md").write_text(text, encoding="utf-8")

    def text(self):
        return (self.cr / "progress.md").read_text(encoding="utf-8")

    def write(self, rel, text="x"):
        p = self.cr / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def review(self, rel, *rows):
        body = "".join(f"| {i} | {sev} | 場所 | 指摘 a\\|b | 対応 | {st} |\n" for i, (sev, st) in enumerate(rows, 1))
        self.write(rel, REVIEW_HEAD + body + REVIEW_TAIL)

    def run_cmd(self, command, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            args = mod.build_parser().parse_args([command, "--cr-path", str(self.cr), *argv])
            args.func(args)
        self.stderr = err.getvalue()
        return json.loads(out.getvalue())

    def entry(self, step, *argv):
        return self.run_cmd("entry", "--step", step, *argv)

    # --- 前の工程 ---

    def test_prev_incomplete(self):
        self.progress({"1": DONE, "2": "👀 レビュー待ち", "3": SKIP, "4a": "🔄 進行中", "4b": DONE},
                      details={"2": "Step B2: 人レビュー待ち"})
        before = self.text()
        r = self.entry("5")
        self.assertEqual([(p["step"], p["state"]) for p in r["prev_incomplete"]],
                         [("2", "👀 レビュー待ち"), ("4a", "🔄 進行中")])
        self.assertEqual(r["prev_incomplete"][0]["detail"], "Step B2: 人レビュー待ち")
        self.assertEqual(r["self"], {"state": TODO, "detail": "-"})
        self.assertEqual(self.text(), before)

    def test_missing_row_exits_1(self):
        self.progress()
        with self.assertRaises(SystemExit) as cm:
            self.entry("99")
        self.assertEqual(cm.exception.code, 1)

    def test_open_findings_counts_only_open_critical_and_minor(self):
        self.progress({"1": DONE, "2": DONE})
        self.review("02_analysis/review/02_analysis-review.md",
                    ("🔴 重大", "⬜ 未対応"), ("🟡 軽微", "⬜ 未対応"), ("🟡 軽微", "⬜ 未対応"), ("🔵 提案", "⬜ 未対応"),
                    ("🔴 重大", "✅ 対応済"), ("🔴 重大", "✅ 対応済／⬜ 未対応／➖ 対応不要"))
        self.review("02_analysis/work/backup/20260101-000000/review/02_analysis-review.md", ("🔴 重大", "⬜ 未対応"))
        self.assertEqual(self.entry("3")["prev_open_findings"],
                         [{"file": "02_analysis/review/02_analysis-review.md", "critical": 1, "minor": 2}])

    def test_open_findings_all_repos_and_cross_of_nearest_step(self):
        self.progress()
        self.review("04_specout/repo-a/review/04_specout-review.md", ("🔴 重大", "⬜ 未対応"))
        self.review("04_specout/cross/review/04_specout-cross-review.md", ("🟡 軽微", "⬜ 未対応"))
        self.review("04_specout/repo-b/review/04_specout-review.md", ("🟡 軽微", "✅ 対応済"))
        self.review("04_specout/repo-a/work/x-review.md", ("🔴 重大", "⬜ 未対応"))
        self.review("03_change-requirements/review/03_change-requirements-review.md", ("🔴 重大", "⬜ 未対応"))
        self.assertEqual([f["file"] for f in self.entry("5")["prev_open_findings"]],
                         ["04_specout/cross/review/04_specout-cross-review.md",
                          "04_specout/repo-a/review/04_specout-review.md"])

    def test_open_findings_follow_skipped_steps(self):
        rel = "03_change-requirements/review/03_change-requirements-review.md"
        self.review(rel, ("🔴 重大", "⬜ 未対応"))
        self.progress({"1": DONE, "2": DONE, "3": DONE, "4a": SKIP, "4b": SKIP, "5": SKIP})
        self.assertEqual([f["file"] for f in self.entry("6a")["prev_open_findings"]], [rel])
        self.progress({"1": DONE, "2": DONE, "3": "⏭️ スキップ（工程2に統合）"})
        self.assertEqual([f["file"] for f in self.entry("4a")["prev_open_findings"]], [rel])

    def test_open_findings_empty_for_step_9(self):
        self.progress()
        self.review("06_design/repo-a/review/06_design-review-CR-1-UR-001.md", ("🔴 重大", "⬜ 未対応"))
        self.assertEqual(len(self.entry("7")["prev_open_findings"]), 1)
        self.assertEqual(self.entry("9")["prev_open_findings"], [])

    def test_accept_prev(self):
        rel = "04_specout/a/review/04_specout-review.md"
        states = {n: DONE for n in ("1", "2", "3", "4a")}
        other = "📝 工程6a: 前の工程が残ったまま、承知で開始（2026-01-01。対象: 工程4b 変更要求仕様書更新 🔄 進行中）"

        def setup(state="🔄 進行中", detail="-", *more, notes=()):
            self.progress({**states, "4b": state}, details={"4b": detail}, notes=notes)
            self.review(rel, ("🔴 重大", "⬜ 未対応"), *more)

        def notes():
            return [x for x in self.text().splitlines() if x.startswith("📝")]

        setup(notes=[other])
        r = self.entry("5")
        summary = f"工程4b 変更要求仕様書更新 🔄 進行中、{rel} 🔴1件・🟡0件"
        self.assertEqual((r["prev_summary"], r["prev_accepted"]), (summary, False))
        line = self.run_cmd("accept-prev", "--step", "5")["added"]
        self.assertRegex(line, r"^📝 工程5: 前の工程が残ったまま、承知で開始（\d{4}-\d\d-\d\d。対象: ")
        self.assertIn(summary, line)
        self.assertTrue(self.entry("5")["prev_accepted"])
        self.assertFalse(self.entry("6a")["prev_accepted"])
        self.assertIsNone(self.run_cmd("accept-prev", "--step", "5")["added"])       # 重ねて書かない
        self.run_cmd("update", "--step", "5", "--state", DONE)
        self.assertEqual(notes(), [other, line])                                     # 完了しても残る
        setup("🔄 進行中", "別の詳細", notes=[line])
        self.assertTrue(self.entry("5")["prev_accepted"])
        setup("👀 レビュー待ち", notes=[line])
        self.assertFalse(self.entry("5")["prev_accepted"])
        setup("🔄 進行中", "-", ("🟡 軽微", "⬜ 未対応"), notes=[line])
        self.assertFalse(self.entry("5")["prev_accepted"])
        setup(notes=[line, line.replace("🔴1件", "🔴2件")])                          # 最後の1行だけを見る
        self.assertFalse(self.entry("5")["prev_accepted"])
        setup(notes=[line, "📝 工程5: 前の工程が残ったまま、承知で開始（人が直した）"])  # 形が合わない行は読み飛ばす
        self.assertTrue(self.entry("5")["prev_accepted"])
        self.review("04_specout/b/review/04_specout-review.md", ("🟡 軽微", "⬜ 未対応"))
        self.assertFalse(self.entry("5")["prev_accepted"])

    def test_accept_prev_without_leftovers(self):
        self.progress({"1": DONE, "2": DONE})
        before = self.text()
        r = self.entry("3")
        self.assertEqual((r["prev_summary"], r["prev_accepted"]), ("", False))
        self.assertIsNone(self.run_cmd("accept-prev", "--step", "3")["added"])
        self.assertEqual(self.text(), before)
        with self.assertRaises(SystemExit) as cm:
            self.run_cmd("accept-prev", "--step", "99")
        self.assertEqual(cm.exception.code, 1)

    # --- ゲート・再開 ---

    def test_gate_reopenable(self):
        crs, ana = "03_change-requirements/CRS-CR-1.md", "02_analysis/ANA-CR-1.md"
        self.write(crs)
        self.write(ana)
        now = ("--profile", "full", "--mode", "change", "--flow", "normal")
        self.progress({"3": "👀 レビュー待ち"}, details={"3": "Step B2: 人レビュー待ち"})
        self.assertTrue(self.entry("3", *now)["gate_reopenable"])                    # 記録の無いゲート待ち
        self.assertFalse(self.entry("3", "--flow", "merged")["gate_reopenable"])
        base = ["--cr-path", str(self.cr), "--step", "3"]
        with redirect_stdout(io.StringIO()):
            xddp_resume.main(["init", *base, "--profile", "full", "--mode", "change"])
            xddp_resume.main(["done", *base, "--unit", "crs", "--outputs", crs, "--inputs", ana])
        self.write(crs, "人の直し")
        self.assertTrue(self.entry("3", *now)["gate_reopenable"])
        self.assertFalse(self.entry("3", "--profile", "quick")["gate_reopenable"])
        self.write(ana, "資料の変更")
        self.assertFalse(self.entry("3", *now)["gate_reopenable"])
        self.write(ana)
        record = self.cr / ".step-resume-3.json"
        saved = record.read_text(encoding="utf-8")
        record.write_text(saved.replace('"normal"', '"merged"'), encoding="utf-8")
        r = self.entry("3", *now)
        self.assertEqual((r["resume"]["flow_changed"], r["gate_reopenable"]), (True, False))
        record.write_text("{", encoding="utf-8")
        self.assertFalse(self.entry("3", *now)["gate_reopenable"])
        record.write_text(saved, encoding="utf-8")
        self.progress({"3": "🔄 進行中"}, details={"3": "作り直し中"})
        self.assertFalse(self.entry("3", *now)["gate_reopenable"])

    def test_gate_waiting(self):
        crs = "03_change-requirements/CRS-CR-1.md"
        self.write(crs)
        self.progress({"3": "👀 レビュー待ち"}, details={"3": "Step B2: 人レビュー待ち"})
        self.assertEqual(self.entry("3")["gate_waiting"], "Step B2")
        self.assertIsNone(self.entry("3", "--flow", "merged")["gate_waiting"])
        with redirect_stdout(io.StringIO()):
            base = ["--cr-path", str(self.cr), "--step", "3"]
            xddp_resume.main(["init", *base, "--profile", "full", "--mode", "change"])
            xddp_resume.main(["done", *base, "--unit", "gate:Step B2", "--outputs", crs])
        self.assertIsNone(self.entry("3")["gate_waiting"])
        self.progress({"3": "🔄 進行中"}, details={"3": "Step B2: 人レビュー待ち"})
        self.assertIsNone(self.entry("3")["gate_waiting"])

    def test_completion_leaves_changes_after_the_final_review(self):
        crs, review = "03_change-requirements/CRS-CR-1.md", "03_change-requirements/review/03_change-requirements-review.md"
        base = ["--cr-path", str(self.cr), "--step", "3"]
        for state, change, expected in ((DONE, True, 1), (DONE, False, 0), (SKIP, True, 0)):
            with self.subTest(state=state, change=change):
                self.write(crs)
                self.write(review)
                self.progress({"3": "🔄 進行中"})
                with redirect_stdout(io.StringIO()):
                    xddp_resume.main(["init", *base, "--profile", "full", "--mode", "change"])
                    xddp_resume.main(["done", *base, "--unit", f"final:Step B2:{review}#r2", "--outputs", crs, review])
                if change:
                    self.write(crs, "見直さずに直した")
                self.run_cmd("update", "--step", "3", "--state", state)
                line = f"📝 工程3: 最終レビューの後に変わった成果物があります（AI レビューを通っていません）: {crs}"
                self.assertEqual(self.text().count(line), expected)
                self.assertFalse((self.cr / ".step-resume-3.json").exists())

    def test_resume_contents(self):
        self.write("03_change-requirements/CRS-CR-1.md")
        self.progress()
        base = ["--cr-path", str(self.cr), "--step", "3"]
        self.assertEqual(self.entry("3")["resume"], {
            "supported": True, "available": False, "exists": False, "broken": False, "flow_changed": False,
            "done": [], "begun": [], "changed_since_begin": {}, "notes": {}, "inputs_changed": [], "outputs_changed": [],
            "unfinished_reviews": [], "recoverable": []})
        with redirect_stdout(io.StringIO()):
            xddp_resume.main(["init", *base, "--profile", "full", "--mode", "change"])
        self.assertFalse(self.entry("3")["resume"]["available"])
        with redirect_stdout(io.StringIO()):
            xddp_resume.main(["done", *base, "--unit", "crs", "--outputs", "03_change-requirements/CRS-CR-1.md"])
        r = self.entry("3", "--profile", "quick", "--mode", "change", "--flow", "merged")["resume"]
        self.assertEqual((r["available"], r["done"], r["inputs_changed"], r["flow_changed"]),
                         (True, ["crs"], ["CR プロファイル"], True))
        self.assertEqual(self.entry("3")["resume"]["inputs_changed"], [])
        (self.cr / "03_change-requirements/CRS-CR-1.md").unlink()
        self.assertFalse(self.entry("3")["resume"]["available"])
        self.assertTrue(self.entry("4a")["resume"]["supported"])
        self.assertFalse(self.entry("4b")["resume"]["supported"])

    def test_unfinished_reviews(self):
        base = ["--cr-path", str(self.cr), "--step", "3"]
        review = "03_change-requirements/review/03_change-requirements-review.md"
        self.review(review, ("🔴 重大", "⬜ 未対応"))
        with redirect_stdout(io.StringIO()):
            xddp_resume.main(["init", *base, "--profile", "full", "--mode", "change"])
            xddp_resume.main(["done", *base, "--unit", f"review:{review}#r1", "--outputs", review])
        self.progress({"3": "🔄 進行中"})
        self.assertEqual([i["review"] for i in self.entry("3")["resume"]["unfinished_reviews"]], [review])

    def test_recoverable(self):
        base = ["--cr-path", str(self.cr), "--step", "5"]
        review = "05_architecture/a/review/05_architecture-review.md"
        with redirect_stdout(io.StringIO()):
            xddp_resume.main(["init", *base, "--profile", "full", "--mode", "change"])
        for x in ("", "-approach-A", "-comparison"):
            self.write(f"05_architecture/a/DSN-CR-1{x}.md")
        self.review(review, ("🔴 重大", "⬜ 未対応"))
        text = (self.cr / review).read_text(encoding="utf-8")
        self.write(review, "**レビュー実施日：** 2026-01-01  \n**レビュアー：** AI  \n**レビュー回数：** 1回目  \n\n" + text)
        self.progress({"5": "🔄 進行中"})

        def snapshot():
            return {p: p.read_bytes() for p in self.cr.rglob("*") if p.is_file()}

        before = snapshot()
        r = self.entry("5")["resume"]
        self.assertEqual((r["available"], r["recoverable"], r["done"]), (True, ["dsn:a", f"review:{review}#f1"], []))
        self.assertEqual(snapshot(), before)
        for state in (TODO, DONE, "👀 レビュー待ち"):
            self.progress({"5": state})
            r = self.entry("5")["resume"]
            self.assertEqual((r["available"], r["recoverable"]), (False, []))
        self.progress({"5": "🔄 進行中"})
        (self.cr / review).write_bytes(b"\xff\xfe\xff")
        r = self.entry("5")["resume"]                                    # 読めなくても entry は止まらない
        self.assertEqual((r["available"], r["recoverable"]), (False, []))
        self.assertIn("⚠️", self.stderr)

    def test_req(self):
        note = "⚠️ 工程1: 試行で入れた一時的な変更が 1 件片付いていません"
        self.progress(notes=["ℹ️ 工程1: 案内", note, "⚠️ 工程2: 別"], command="/xddp-01-req-assist CR-1")
        self.write("01_requirements/req-assist/DEF-CR-1.md")
        self.assertEqual(self.entry("2")["req"],
                         {"exists": False, "next_command": "/xddp-01-req-assist CR-1", "notes": [note]})
        self.write("01_requirements/REQ-CR-1.md")
        self.assertTrue(self.entry("2")["req"]["exists"])

    # --- update・note-remove ---

    def test_keep_notes(self):
        note = "⚠️ 工程1: 片付いていません"
        self.progress(notes=[note])
        self.run_cmd("update", "--step", "1", "--state", DONE, "--keep-notes")
        self.assertIn(note, self.text())
        self.run_cmd("update", "--step", "1", "--state", DONE)
        self.assertNotIn(note, self.text())

    def test_next_command(self):
        self.progress(command="/xddp-01-req-assist CR-1")
        self.run_cmd("update", "--step", "2", "--state", DONE, "--next-command", "/xddp-03-req CR-1")
        self.assertIn("```\n/xddp-03-req CR-1\n```", self.text())
        self.assertNotIn("/xddp-01-req-assist", self.text())
        self.run_cmd("update", "--step", "2", "--state", DONE)
        self.assertEqual(self.entry("2")["req"]["next_command"], "/xddp-03-req CR-1")

    def test_next_command_without_section_warns(self):
        self.progress()
        p = self.cr / "progress.md"
        p.write_text(self.text().replace("## 次に実行すべきコマンド", "## 別の節"), encoding="utf-8")
        self.run_cmd("update", "--step", "2", "--state", DONE, "--next-command", "/xddp-03-req CR-1")
        self.assertIn("次のコマンドを書けませんでした", self.stderr)
        self.assertIn("| 2 | 要求分析・整理 | AI | ✅ 完了 |", self.text())

    def test_next_command_without_code_block(self):
        self.progress()
        p = self.cr / "progress.md"
        p.write_text(self.text().replace("```\n/xddp-02-analysis CR-1\n```\n", ""), encoding="utf-8")
        self.run_cmd("update", "--step", "2", "--state", DONE, "--next-command", "/xddp-03-req CR-1")
        self.assertEqual(self.entry("2")["req"]["next_command"], "/xddp-03-req CR-1")

    def test_finishing_removes_resume_record(self):
        self.progress()
        for step, state, removed in (("2", "🔄 進行中", False), ("2", DONE, True),
                                     ("3", "⏭️ スキップ（工程2に統合）", True), ("4a", DONE, True), ("4b", DONE, False),
                                     ("5", DONE, True), ("6a", DONE, True), ("6b", DONE, False),
                                     ("7", "🔄 進行中", False), ("8", DONE, False), ("7", DONE, True), ("9", DONE, True)):
            with self.subTest(step=step, state=state):
                record = self.cr / f".step-resume-{step}.json"
                record.write_text("{}", encoding="utf-8")
                self.run_cmd("update", "--step", step, "--state", state)
                self.assertEqual(not record.exists(), removed)

    def test_note_remove_review_file(self):
        rel = "03_change-requirements/review/03_change-requirements-review.md"
        keep = ["⚠️ 工程2: 未解決指摘あり（02_analysis/review/02_analysis-review.md）",
                f"⚠️ 工程4a: 波紋調査の申告を見送り（{rel}）", f"📝 履歴: 未解決指摘あり（{rel}）"]
        same = [f"⚠️ 工程2: 未解決指摘あり（{self.cr / rel}）", f"⚠️ 工程3: 未解決指摘あり（{rel}）",
                f"⚠️ 工程3: 未解決指摘あり（xddp/CR-1/{rel}）"]
        for target in (rel, str(self.cr / rel)):
            with self.subTest(target=target):
                self.progress(notes=keep + same)
                self.assertEqual(self.run_cmd("note-remove", "--review-file", target)["removed_count"], 3)
                for line in keep:
                    self.assertIn(line, self.text())
                for line in same:
                    self.assertNotIn(line, self.text())

    def test_note_remove_requires_exactly_one_target(self):
        self.progress()
        for argv in ([], ["--step", "2", "--review-file", "x.md"]):
            with self.subTest(argv=argv), self.assertRaises(SystemExit) as cm:
                self.run_cmd("note-remove", *argv)
            self.assertEqual(cm.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
