import io
import json
import re
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import xddp_resume as mod  # noqa: E402

REQ = "01_requirements/REQ-CR-1.md"
ANA = "02_analysis/ANA-CR-1.md"
CRS = "03_change-requirements/CRS-CR-1.md"
REVIEW = "03_change-requirements/review/03_change-requirements-review.md"
LOOP = f"review:{REVIEW}"


class ResumeTestBase(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmpdir.cleanup)
        self.cr = Path(self.tmpdir.name) / "CR-1"
        for rel in (REQ, ANA, CRS, REVIEW):
            self.write(rel, rel)

    def write(self, rel, text):
        p = self.cr / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def raw(self, command, *argv, step="3", stdin=None):
        out, err = io.StringIO(), io.StringIO()
        fake = mock.Mock(buffer=io.BytesIO((stdin or "").encode("utf-8")))
        with redirect_stdout(out), redirect_stderr(err), mock.patch.object(sys, "stdin", fake):
            code = mod.main([command, "--cr-path", str(self.cr), "--step", step, *argv])
        return code, out.getvalue(), err.getvalue()

    def run_ok(self, command, *argv, **kw):
        code, out, err = self.raw(command, *argv, **kw)
        self.assertEqual(code, 0, err)
        return json.loads(out)


class ResumeTestCase(ResumeTestBase):
    def init(self, *argv):
        return self.run_ok("init", "--profile", "full", "--mode", "change", *argv)

    def done(self, unit, outputs=(CRS, REVIEW), inputs=(), **kw):
        argv = ["--unit", unit, "--outputs", *outputs]
        if inputs:
            argv += ["--inputs", *inputs]
        return self.run_ok("done", *argv, **kw)

    def make_crs(self):
        self.init()
        self.done("crs", [CRS], ["01_requirements/", ANA])

    # --- ゲートのスナップショットを消す ---

    def snap(self, step="3", label="Step B2"):
        self.write(mod.GATE_SNAPSHOT, json.dumps({"step": step, "label": label}))

    def assertOpen(self, is_open):
        self.assertEqual((self.cr / mod.GATE_SNAPSHOT).exists(), is_open)

    def test_gate_done_closes_the_same_gate_only(self):
        self.init()
        self.snap()
        self.done("crs", [CRS])
        self.done("gate:Step X")
        self.assertEqual(self.raw("done", "--unit", "gate:Step B2", "--outputs", "nai.md")[0], 1)
        self.assertOpen(True)
        self.done("gate:Step B2")
        self.assertOpen(False)

    def test_drop_gate_closes_even_without_the_unit(self):
        self.make_crs()
        for argv, is_open in ((["--unit", "crs"], True), (["--unit-prefix", "review:", "final:"], True),
                              (["--unit-prefix", "review:", "gate:"], False), (["--unit", "gate:Step B2"], False)):
            with self.subTest(argv=argv):
                self.snap()
                self.run_ok("drop", *argv)
                self.assertOpen(is_open)

    def test_init_closes_only_with_a_readable_record(self):
        self.snap()
        self.init()
        self.assertOpen(True)
        mod.record_path(self.cr, "3").write_text("{", encoding="utf-8")
        self.init()
        self.assertOpen(True)
        self.init()
        self.assertOpen(False)

    def test_remove_closes_the_step_without_a_record(self):
        for step, is_open in (("2", True), ("3", False)):
            self.snap(step)
            self.assertFalse(mod.remove(self.cr, "3"))
            self.assertOpen(is_open)
        self.write(mod.GATE_SNAPSHOT, "{")
        mod.remove(self.cr, "3")
        self.assertOpen(True)

    # --- 記録と照合 ---

    def test_status_without_record(self):
        s = self.run_ok("status")
        self.assertFalse(s["exists"])
        self.assertEqual((s["done"], s["begun"]), ([], []))

    def test_done_order_and_unchanged(self):
        self.make_crs()
        self.done(f"{LOOP}#r1")
        s = self.run_ok("status")
        self.assertEqual(s["done"], ["crs", f"{LOOP}#r1"])
        self.assertEqual((s["inputs_changed"], s["outputs_changed"]), ([], []))

    def test_absolute_paths_are_recorded_as_relative(self):
        self.init()
        self.done("crs", [str(self.cr / CRS)], [str(self.cr / "01_requirements") + "/"])
        data = json.loads((self.cr / ".step-resume-3.json").read_text(encoding="utf-8"))
        self.assertEqual(list(data["units"][0]["outputs"]), [CRS])
        self.assertEqual(list(data["units"][0]["input_dirs"]), ["01_requirements"])

    def test_same_file_compared_with_last_record(self):
        self.make_crs()
        self.write(CRS, "修正役が直した")
        self.done(f"{LOOP}#f1")
        self.assertEqual(self.run_ok("status")["outputs_changed"], [])
        self.write(CRS, "人が直した")
        self.assertEqual(self.run_ok("status")["outputs_changed"], [CRS])

    def test_output_then_input_is_reported_as_input(self):
        self.init("--flow", "merged")
        self.done("ana", [ANA], ["01_requirements/"])
        self.done("crs", [CRS], ["01_requirements/", ANA])
        self.done(f"{LOOP}#r1")
        self.write(ANA, "CRS の後に直した")
        s = self.run_ok("status")
        self.assertEqual((s["inputs_changed"], s["outputs_changed"]), ([ANA], []))

    def test_begun_unit_outputs_are_not_compared(self):
        self.make_crs()
        self.done(f"{LOOP}#r1")
        self.run_ok("begin", "--unit", f"{LOOP}#f1", "--outputs", CRS, REVIEW)
        self.write(CRS, "書きかけ")
        s = self.run_ok("status")
        self.assertEqual(s["begun"], [f"{LOOP}#f1"])
        self.assertEqual(s["outputs_changed"], [])
        self.done(f"{LOOP}#f1")
        s = self.run_ok("status")
        self.assertEqual((s["done"][-1], s["begun"]), (f"{LOOP}#f1", []))

    def test_refresh_updates_every_record(self):
        self.make_crs()
        self.done(f"{LOOP}#r1")
        self.write(CRS, "工程が書いた")
        self.assertEqual(self.run_ok("refresh", "--files", CRS)["refreshed"], [CRS])
        self.assertEqual(self.run_ok("status")["outputs_changed"], [])
        self.run_ok("drop", "--unit-prefix", "review:")
        self.assertEqual(self.run_ok("status")["outputs_changed"], [])

    def test_missing_output_makes_unit_not_done(self):
        self.make_crs()
        self.done(f"{LOOP}#r1")
        self.run_ok("begin", "--unit", f"{LOOP}#f1", "--outputs", CRS, REVIEW)
        (self.cr / REVIEW).unlink()  # 出力が2つの単位は、1つ無くなっても終わっていない
        s = self.run_ok("status")
        self.assertEqual((s["done"], s["begun"]), (["crs"], []))
        (self.cr / CRS).unlink()
        s = self.run_ok("status")
        self.assertEqual((s["done"], s["outputs_changed"]), ([], []))

    def test_available(self):
        def available():
            return mod.compute_status(self.cr, "3")[1]
        self.assertFalse(available())
        self.init()
        self.assertFalse(available())
        self.done("crs", [CRS])
        self.done("rulebook", [])
        self.assertTrue(available())
        (self.cr / CRS).unlink()
        self.assertEqual(self.run_ok("status")["done"], ["rulebook"])
        self.assertFalse(available())

    def test_input_dir_changed_added_removed(self):
        self.write("01_requirements/OLD.md", "old")
        self.make_crs()
        self.write("01_requirements/refs/sub.md", "サブフォルダは見ない")
        self.write("01_requirements/memo.txt", ".md 以外は見ない")
        self.assertEqual(self.run_ok("status")["inputs_changed"], [])
        self.write(REQ, "変えた")
        self.write("01_requirements/NEW.md", "足した")
        (self.cr / "01_requirements/OLD.md").unlink()
        self.assertEqual(self.run_ok("status")["inputs_changed"],
                         ["01_requirements/NEW.md", "01_requirements/OLD.md", REQ])

    def test_profile_mode_flow(self):
        self.make_crs()
        s = self.run_ok("status", "--profile", "quick", "--mode", "new", "--flow", "merged")
        self.assertEqual(s["inputs_changed"], ["CR プロファイル", "開発モード"])
        self.assertTrue(s["flow_changed"])
        s = self.run_ok("status")
        self.assertEqual((s["inputs_changed"], s["flow_changed"]), ([], False))
        s = self.run_ok("status", "--profile", "full", "--mode", "change", "--flow", "normal")
        self.assertEqual((s["inputs_changed"], s["flow_changed"]), ([], False))

    def test_notes(self):
        self.init()
        self.run_ok("done", "--unit", "gate:Step B2", "--outputs", CRS, REVIEW, "--notes-stdin",
                    stdin='{"changed": true}')
        self.assertEqual(self.run_ok("status")["notes"], {"gate:Step B2": {"changed": True}})

    # --- init・drop・壊れた記録 ---

    def test_init_and_drop_return_status(self):
        self.make_crs()
        self.done(f"{LOOP}#r1")
        self.done("gate:Step B2")
        s = self.run_ok("drop", "--unit-prefix", "crs", "review:", "nothing:")
        self.assertEqual(s["dropped"], ["crs", f"{LOOP}#r1"])
        self.assertEqual(s["done"], ["gate:Step B2"])
        s = self.init()
        self.assertEqual((s["exists"], s["done"], s["notes"]), (True, [], {}))

    def test_broken_record(self):
        path = self.cr / ".step-resume-3.json"
        for text in ("{", "[]", '{"version": 1, "units": [{"unit": "crs"}]}'):
            with self.subTest(text=text):
                path.write_text(text, encoding="utf-8")
                s = self.run_ok("status", "--flow", "merged")
                self.assertEqual((s["broken"], s["exists"], s["done"], s["flow_changed"]), (True, True, [], False))
                self.assertEqual(self.raw("done", "--unit", "crs", "--outputs", CRS)[0], 1)
                self.assertEqual(path.read_text(encoding="utf-8"), text)
        self.init()
        self.assertFalse(self.run_ok("status")["broken"])

    def test_remove(self):
        self.assertFalse(mod.remove(self.cr, "3"))
        self.init()
        self.assertTrue(mod.remove(self.cr, "3"))
        self.assertFalse((self.cr / ".step-resume-3.json").exists())

    # --- 退避 ---

    def test_backup_moves_and_skips_missing(self):
        r = self.run_ok("backup", "--files", ANA, CRS, REVIEW, "02_analysis/none.md")
        self.assertEqual(r["moved"], [ANA, CRS, REVIEW])
        self.assertEqual(len(r["backup"]), 2)
        self.assertRegex(r["backup"][1], r"^03_change-requirements/work/backup/\d{8}-\d{6}$")
        self.assertFalse((self.cr / CRS).exists())
        moved = self.cr / r["backup"][1] / "review/03_change-requirements-review.md"
        self.assertEqual(moved.read_text(encoding="utf-8"), REVIEW)
        self.assertEqual(self.run_ok("backup", "--files", CRS)["moved"], [])

    def test_backup_twice_does_not_overwrite(self):
        a = self.run_ok("backup", "--files", CRS)["backup"][0]
        self.write(CRS, "2回目")
        b = self.run_ok("backup", "--files", CRS)["backup"][0]
        self.assertNotEqual(a, b)
        self.assertEqual((self.cr / a / "CRS-CR-1.md").read_text(encoding="utf-8"), CRS)

    def test_backup_area(self):
        """工程4 以降はリポジトリの下、工程2・3 と工程の直下のファイルは工程の下に退避する。"""
        cases = (("04_specout/repo-a/review/r.md", "04_specout/repo-a", "review/r.md"),
                 ("05_architecture/cross/DSN-CR-1-cross.md", "05_architecture/cross", "DSN-CR-1-cross.md"),
                 ("07_coding/CODING-CR-1-repo-a.md", "07_coding", "CODING-CR-1-repo-a.md"),
                 (REVIEW, "03_change-requirements", "review/03_change-requirements-review.md"))
        for rel, area, below in cases:
            self.write(rel, rel)
        r = self.run_ok("backup", "--copy", "--files", *(c[0] for c in cases))
        self.assertEqual((r["moved"], r["copied"]), ([], [c[0] for c in cases]))
        stamp = r["backup"][0].rsplit("/", 1)[1]
        self.assertEqual(r["backup"], sorted(f"{area}/work/backup/{stamp}" for _rel, area, _below in cases))
        for rel, area, below in cases:
            with self.subTest(rel=rel):
                self.assertEqual((self.cr / rel).read_text(encoding="utf-8"), rel)
                self.assertEqual((self.cr / area / "work/backup" / stamp / below).read_text(encoding="utf-8"), rel)

    # --- begin の値・変化、名前を指定した取り消し ---

    def test_begin_notes(self):
        self.init()
        self.run_ok("begin", "--unit", "scope", "--notes-stdin", stdin='{"a": 1}')
        self.assertEqual(self.run_ok("status")["notes"], {"scope": {"a": 1}})
        self.run_ok("begin", "--unit", "scope", "--notes-stdin", stdin='{"a": 2}')
        self.assertEqual(self.run_ok("status")["notes"], {"scope": {"a": 2}})
        self.done("scope", [])  # 値を渡さなければ begin の値を引き継ぐ
        s = self.run_ok("status")
        self.assertEqual((s["done"], s["notes"]), (["scope"], {"scope": {"a": 2}}))
        self.run_ok("begin", "--unit", "scope", "--notes-stdin", stdin='{"a": 3}')
        self.run_ok("done", "--unit", "scope", "--notes-stdin", stdin='{"a": 4}')
        self.assertEqual(self.run_ok("status")["notes"], {"scope": {"a": 4}})

    def test_begin_again_keeps_hash_before_writing(self):
        self.init()
        self.run_ok("begin", "--unit", "x", "--outputs", CRS)
        self.write(CRS, "書きかけ")
        self.run_ok("begin", "--unit", "x", "--outputs", CRS, ANA, "--notes-stdin", stdin='{"a": 1}')
        self.write(ANA, "書きかけ")
        s = self.run_ok("status")
        self.assertEqual(s["changed_since_begin"], {"x": [ANA, CRS]})
        self.run_ok("begin", "--unit", "x", "--outputs", CRS)  # 値を渡さなければ、残した値も変えない
        self.assertEqual(self.run_ok("status")["notes"], {"x": {"a": 1}})

    def test_begun_unit_does_not_hide_human_edits(self):
        """begin の前からの人の直しは、その単位がまだ書き換えていないファイルなら outputs_changed に出る。"""
        self.init()
        self.done("tsp:a", [CRS])
        self.done("tsp:b", [ANA])
        self.write(ANA, "人が直した")
        self.run_ok("begin", "--unit", "coverage", "--outputs", CRS, ANA)
        self.write(CRS, "工程が直した")
        s = self.run_ok("status")
        self.assertEqual((s["changed_since_begin"], s["outputs_changed"]), ({"coverage": [CRS]}, [ANA]))
        self.done("coverage", [CRS])
        s = self.run_ok("status")
        self.assertEqual((s["changed_since_begin"], s["outputs_changed"]), ({}, [ANA]))

    def test_begun_unit_whose_output_does_not_exist_yet(self):
        memo = "07_coding/CODING-CR-1-a.md"
        self.init()
        self.run_ok("begin", "--unit", "code:a", "--outputs", memo)
        s, available = mod.compute_status(self.cr, "3")
        self.assertEqual((s["begun"], s["changed_since_begin"], available), (["code:a"], {"code:a": []}, True))
        self.write(memo, "書きかけ")
        self.assertEqual(self.run_ok("status")["changed_since_begin"], {"code:a": [memo]})
        self.run_ok("begin", "--unit", "crs", "--outputs", CRS)
        (self.cr / CRS).unlink()  # begin のときにあった出力が無くなった単位は続けられない
        self.assertEqual(self.run_ok("status")["begun"], ["code:a"])

    def test_refresh_keeps_hash_before_writing(self):
        self.init()
        self.done("chd", [CRS])
        self.run_ok("begin", "--unit", "x", "--outputs", CRS)
        self.write(CRS, "直した")
        self.assertEqual(self.run_ok("refresh", "--files", CRS)["refreshed"], [CRS])
        self.assertEqual(self.run_ok("status")["changed_since_begin"], {"x": [CRS]})

    def test_drop_by_name(self):
        self.init()
        for unit in ("chd:app/a.md", "chd:app-ui/a.md", "chd:app", "tm"):
            self.done(unit, [CRS if unit != "chd:app-ui/a.md" else ANA])
        self.write(ANA, "人が直した")
        s = self.run_ok("drop", "--unit", "chd:app", "tm", "--unit-prefix", "chd:app/")
        self.assertEqual((s["dropped"], s["done"]), (["chd:app/a.md", "chd:app", "tm"], ["chd:app-ui/a.md"]))
        self.assertEqual(s["outputs_changed"], [ANA])  # 取り消していない単位の変化は残る
        self.assertEqual(self.raw("drop")[0], 2)

    # --- clear・digest ---

    def test_clear(self):
        self.assertFalse(self.run_ok("clear")["removed"])
        self.init()
        self.assertTrue(self.run_ok("clear")["removed"])
        self.assertFalse(self.run_ok("status")["exists"])

    def digest(self, *files):
        out, err = io.StringIO(), io.StringIO()
        fake = mock.Mock(buffer=io.BytesIO("\n".join(map(str, files)).encode("utf-8")))
        with redirect_stdout(out), redirect_stderr(err), mock.patch.object(sys, "stdin", fake):
            self.assertEqual(mod.main(["digest", "--base", str(self.cr), "--files-stdin"]), 0, err.getvalue())
        return json.loads(out.getvalue())["digest"]

    def test_digest(self):
        outside = Path(self.tmpdir.name) / "repo/src/a.c"
        outside.parent.mkdir(parents=True)
        outside.write_text("a", encoding="utf-8")
        first = self.digest(CRS, outside)
        self.assertEqual(self.digest(outside, self.cr / CRS, CRS), first)  # 並び順・重複・絶対パスによらない
        self.assertNotEqual(self.digest(CRS), first)
        self.assertNotEqual(self.digest(CRS, outside, "none.md"), first)
        outside.write_text("b", encoding="utf-8")
        second = self.digest(CRS, outside)
        self.assertNotEqual(second, first)
        outside.unlink()
        self.assertNotIn(self.digest(CRS, outside), (first, second))

    # --- 終了コード ---

    def test_exit_code_1(self):
        self.assertEqual(self.raw("begin", "--unit", "crs", "--outputs", CRS)[0], 1)
        self.assertEqual(self.raw("done", "--unit", "crs", "--outputs", CRS)[0], 1)
        self.init()
        code, _, err = self.raw("done", "--unit", "crs", "--outputs", "03_change-requirements/none.md")
        self.assertEqual(code, 1)
        self.assertIn("none.md", err)
        self.assertEqual(self.run_ok("status")["done"], [])
        self.cr = self.cr / "none"
        self.assertEqual(self.raw("status")[0], 1)

    def test_exit_code_2(self):
        self.init()
        self.assertEqual(self.raw("done", "--unit", "crs", "--outputs", "../outside.md")[0], 2)
        self.assertEqual(self.raw("done", "--unit", "x", "--notes-stdin", stdin="not json")[0], 2)
        self.assertEqual(self.raw("backup", "--files", "progress.md")[0], 2)
        with self.assertRaises(SystemExit) as cm:
            self.raw("init", "--profile", "full")
        self.assertEqual(cm.exception.code, 2)



SPO_A, SPO_B = "04_specout/a/SPO-CR-1.md", "04_specout/b/SPO-CR-1.md"
FM_A = "04_specout/a/SPO-CR-1-funcmap.md"
CROSS = "04_specout/cross/SPO-CR-1-cross.md"
REV_A, REV_B = mod.specout_review("a"), mod.specout_review("b")


MARK = "⚠️ 未解決の重大指摘あり。人間の判断が必要です。"
CRITICAL, MINOR, HINT = "🔴 重大", "🟡 軽微", "🔵 提案"


class ReviewTestBase(ResumeTestBase):
    def start(self, step, *argv):
        self.run_ok("init", "--profile", "full", "--mode", "change", *argv, step=step)

    def review(self, count=1, rows=(), tail="", rel=REVIEW, status="⬜ 未対応"):
        head = f"**レビュー実施日：** 2026-01-01  \n**レビュアー：** AI  \n**レビュー回数：** {count}回目  \n\n" if count else ""
        table = "".join(f"| {i} | {s} | x | y | | {status} |\n" for i, s in enumerate(rows, 1))
        self.write(rel, f"{head}## 2. 指摘事項と対応内容\n\n| # | 重要度 | 場所 | 指摘内容 | 対応内容 | 対応状況 |\n"
                        f"|---|---|---|---|---|---|\n{table}\n{tail}\n")


class UnfinishedReviewTestCase(ReviewTestBase):
    def setUp(self):
        super().setUp()
        self.start("3")

    def mark(self, command, suffix, rel=REVIEW, step="3"):
        self.run_ok(command, "--unit", f"review:{rel}{suffix}", "--outputs", rel, step=step)

    def nexts(self, step="3"):
        return [i["next"] for i in self.run_ok("status", step=step)["unfinished_reviews"]]

    def test_skipped_fix_without_begin(self):
        self.review(1, [CRITICAL])
        self.mark("done", "#r1")
        item, = self.run_ok("status")["unfinished_reviews"]
        self.assertEqual((item["review"], item["round"]), (REVIEW, 1))
        self.assertTrue(item["next"].startswith("1回目のレビューの未対応の指摘を確かめ、修正を行う（上限の回"))
        self.assertIn("変わっていれば、2回目のレビューから", item["next"])
        self.review(3, [MINOR])                                  # 後のレビューが回数を進めても、未対応が残れば当たる
        self.assertEqual(len(self.nexts()), 1)
        for rows, tail, status in (([HINT], "", "⬜ 未対応"), ([], "", ""), ([CRITICAL], MARK, "⬜ 未対応"),
                                   ([CRITICAL], MARK + "  ", "⬜ 未対応"), ([CRITICAL], "", "✅ 対応済")):
            with self.subTest(rows=rows, tail=tail, status=status):
                self.review(1, rows, tail, status=status)
                self.assertEqual(self.nexts(), [])

    def test_similar_text_is_not_the_mark(self):
        self.mark("done", "#r1")
        for tail in (MARK + "（#20 は推奨）", "注: " + MARK, "⚠️ 未解決の重大指摘あり"):
            with self.subTest(tail=tail):
                self.review(1, [CRITICAL], tail)
                self.assertEqual(len(self.nexts()), 1)

    def test_fix_round_against_review_count(self):
        for command, text in (("begin", "1回目のレビューの指摘の修正をやり直し、2回目のレビューを行う"),
                              ("done", "2回目のレビューを行う")):
            with self.subTest(command=command):
                self.start("3")
                self.review(1)
                self.mark("done", "#r1")
                self.mark(command, "#f1")
                self.assertEqual(self.nexts(), [text])
                self.review(2)
                self.assertEqual(self.nexts(), [])

    def test_out_of_scope(self):
        self.review(1, [CRITICAL])
        self.assertEqual(self.nexts(), [])                       # 単位が無い
        self.mark("done", "#r1")
        self.assertEqual(len(self.nexts()), 1)
        self.mark("done", "")                                    # ループ全体が終わった
        self.assertEqual(self.nexts(), [])
        self.run_ok("drop", "--unit", LOOP)
        self.assertEqual(len(self.nexts()), 1)
        self.run_ok("done", "--unit", "gate:Step B2")            # ゲートを抜けた
        self.assertEqual(self.nexts(), [])

    def test_unit_without_its_output_is_ignored(self):
        self.review(1, [CRITICAL])
        self.run_ok("begin", "--unit", LOOP + "#f1", "--outputs", CRS, REVIEW)
        self.assertEqual(len(self.nexts()), 1)
        (self.cr / CRS).unlink()
        out = self.run_ok("status")
        self.assertEqual((out["begun"], out["unfinished_reviews"]), ([], []))

    def test_cross(self):
        for step, folder in (("4a", "04_specout"), ("5", "05_architecture"), ("6a", "06_design")):
            rel = f"{folder}/cross/review/x-cross-review.md"
            with self.subTest(step=step):
                self.start(step)
                self.review(1, [CRITICAL], rel=rel)
                self.mark("done", "#r1", rel, step)
                self.assertEqual(self.nexts(step), ["1回目のレビューの未対応の指摘を確かめ、修正を行う"])
                self.mark("begin", "#f1", rel, step)
                self.assertEqual(self.nexts(step), ["1回目のレビューの指摘の修正をやり直す"])
                self.review(1, [CRITICAL], rel=rel, status="✅ 対応済")
                self.assertEqual(self.nexts(step), [])
                self.review(1, [CRITICAL], rel=rel)              # 直さなかった行は残してよい
                self.mark("done", "#f1", rel, step)
                self.assertEqual(self.nexts(step), [])
        rel = "09_test-spec/cross/review/09_test-spec-review.md"  # 工程9 の cross は修正の後にレビューがある
        self.start("9")
        self.review(1, rel=rel)
        self.mark("done", "#f1", rel, "9")
        self.assertEqual(self.nexts("9"), ["2回目のレビューを行う"])

    def test_unreadable_review_does_not_stop(self):
        self.mark("done", "#f1")
        for content in ("表も回数も無い\n".encode(), b"\xff\xfe\xff"):
            with self.subTest(content=content):
                (self.cr / REVIEW).write_bytes(content)
                code, out, err = self.raw("check-reviews")
                self.assertEqual((code, json.loads(out)["unfinished_reviews"]), (0, []))
                self.assertIn("⚠️", err)

    def test_check_reviews(self):
        record = self.cr / ".step-resume-2.json"
        self.assertEqual(self.raw("check-reviews", step="2")[0], 0)      # 記録が無い
        self.start("2", "--flow", "merged")
        self.review(1, [CRITICAL])
        self.mark("done", "#r1", step="2")
        before = record.read_bytes()
        code, out, err = self.raw("check-reviews", step="2")
        self.assertEqual((code, json.loads(out)["ok"]), (3, False))
        self.assertIn(REVIEW, err)
        self.assertEqual(record.read_bytes(), before)
        self.review(2)
        self.mark("done", "#r2", step="2")
        self.mark("done", "", step="2")
        self.assertEqual(self.raw("check-reviews", step="2")[:2], (0, '{"ok": true, "unfinished_reviews": []}\n'))
        record.write_text("{", encoding="utf-8")
        code, _, err = self.raw("check-reviews", step="2")
        self.assertEqual(code, 0)
        self.assertIn("⚠️", err)

    def test_dropped_loop_is_not_recovered(self):
        self.start("5")
        a, b = (f"05_architecture/{r}/review/05_architecture-review.md" for r in "ab")
        for r, rel in (("a", a), ("b", b)):
            files = [f"05_architecture/{r}/DSN-CR-1{x}.md" for x in ("", "-approach-A", "-comparison")]
            for f in files:
                self.write(f, f)
            self.run_ok("done", "--unit", f"dsn:{r}", "--outputs", *files, step="5")
            self.review(1, [CRITICAL], rel=rel)
            self.mark("begin", "#f1", rel, "5")
        self.assertEqual(len(self.nexts("5")), 2)
        out = self.run_ok("drop", "--unit-prefix", f"review:{a}#", step="5")
        self.assertEqual([i["review"] for i in out["unfinished_reviews"]], [b])
        out = self.run_ok("recover", step="5")
        self.assertEqual((out["recovered"], out["begun"]), ([], [f"review:{b}#f1"]))
        # 途中で cross DSN だけを作る経路に変わったとき: 残った repo ごとの記録を取り消すと通る
        self.run_ok("drop", "--unit-prefix", f"review:{b}", step="5")
        self.assertEqual(self.raw("check-reviews", step="5")[0], 0)

    def test_refresh_before_dropping_the_refresh_unit(self):
        """工程6a: refresh:Step B が書き換えたファイルは、refresh してから取り消せば「変わった成果物」に出ない。"""
        chds = [f"06_design/a/CHD-CR-1-UR-00{i}.md" for i in (1, 2)]
        reviews = [f"06_design/a/review/06_design-review-CR-1-UR-00{i}.md" for i in (1, 2)]
        self.start("6a")
        for chd, review in zip(chds, reviews):
            self.write(chd, "first")
            self.review(1, [CRITICAL], rel=review)
            self.run_ok("done", "--unit", f"review:{review}#r1", "--outputs", chd, review, step="6a")
        for unit in ("cochange:a", "regression:a"):
            self.run_ok("done", "--unit", unit, step="6a")
        self.write(chds[0], "rewritten by refresh")
        self.review(2, [CRITICAL], rel=reviews[0])
        self.run_ok("done", "--unit", "refresh:Step B", "--outputs", chds[0], reviews[0], step="6a")
        self.write(chds[1], "human edit")
        self.assertEqual(self.run_ok("status", step="6a")["outputs_changed"], [chds[1]])
        self.run_ok("refresh", "--files", chds[0], reviews[0], step="6a")
        out = self.run_ok("drop", "--unit", "refresh:Step B", step="6a")
        self.assertEqual(out["outputs_changed"], [chds[1]])
        self.assertEqual(out["done"], [*(f"review:{r}#r1" for r in reviews), "cochange:a", "regression:a"])
        self.assertEqual(len(out["unfinished_reviews"]), 2)


UNRECORDED = {  # 工程 → (成果物の単位, 成果物, レビューファイル)
    "2": ("ana", ["02_analysis/ANA-CR-1.md"], "02_analysis/review/02_analysis-review.md"),
    "3": ("crs", [CRS], REVIEW),
    "4a": ("spo:a", ["04_specout/a/SPO-CR-1.md"], "04_specout/a/review/04_specout-review.md"),
    "5": ("dsn:a", [f"05_architecture/a/DSN-CR-1{x}.md" for x in ("", "-approach-A")],
          "05_architecture/a/review/05_architecture-review.md"),
    "6a": ("chd:a/CHD-CR-1-UR-001.md", ["06_design/a/CHD-CR-1-UR-001.md"],
           "06_design/a/review/06_design-review-CR-1-UR-001.md"),
    "9": ("tsp:a", ["09_test-spec/a/TSP-CR-1.md"], "09_test-spec/a/review/09_test-spec-review.md"),
}


class UnrecordedReviewTestCase(ReviewTestBase):
    """記録が1つも無いまま飛ばされた AI レビュー。"""

    def setUp(self):
        super().setUp()
        (self.cr / REVIEW).unlink()

    def make(self, step, leaked=False, rows=(CRITICAL,), count=1, **kw):
        unit, files, review = UNRECORDED[step]
        self.start(step)
        for f in files:
            self.write(f, f)
        if step == "6a":
            self.run_ok("done", "--unit", "batch-plan", step=step)
        if not leaked:
            self.run_ok("done", "--unit", unit, "--outputs", *files, step=step)
        self.review(count, rows, rel=review, **kw)
        return unit, files, review

    def reviews(self, step):
        return [i["review"] for i in self.run_ok("status", step=step)["unfinished_reviews"]]

    def record(self, step):
        return (self.cr / f".step-resume-{step}.json").read_bytes()

    def test_found_and_recorded(self):
        for step in UNRECORDED:
            with self.subTest(step):
                unit, files, review = self.make(step, count=2)
                before = self.record(step)
                code, _, err = self.raw("check-reviews", step=step)
                self.assertEqual((code, self.reviews(step)), (3, [review]))
                self.assertIn("2回目のレビューの指摘の修正をやり直し、3回目のレビューを行う", err)
                self.assertEqual(self.record(step), before)     # 判定は記録を変えない
                out = self.run_ok("recover", "--unfinished", step=step)
                self.assertEqual((out["recovered"], out["begun"]), ([f"review:{review}#f2"], [f"review:{review}#f2"]))
                self.assertEqual([i["review"] for i in out["unfinished_reviews"]], [review])
                self.assertEqual(self.run_ok("recover", "--unfinished", step=step)["recovered"], [])
                self.assertEqual(out["outputs_changed"], [])
                # 今回の対象でない・レビューを飛ばす設定: 取り消せば止まり続けない
                self.run_ok("drop", "--unit-prefix", f"review:{review}#", step=step)
                self.assertEqual(self.raw("check-reviews", step=step)[0], 0)
                # 次の回のレビューがまた記録なしで止まれば見つかる
                self.review(3, [CRITICAL], rel=review)
                self.assertEqual(self.reviews(step), [review])

    def test_merged_crs_and_cross_tsp(self):
        self.start("2")
        self.run_ok("done", "--unit", "crs", "--outputs", CRS, step="2")
        self.review(1, [CRITICAL])
        self.assertEqual(self.reviews("2"), [REVIEW])
        self.start("9")
        tsp, review = "09_test-spec/cross/TSP-CR-1-cross.md", "09_test-spec/cross/review/09_test-spec-cross-review.md"
        self.write(tsp, tsp)
        self.run_ok("done", "--unit", "tsp:cross", "--outputs", tsp, step="9")
        self.review(1, [CRITICAL], rel=review)
        self.assertEqual(self.reviews("9"), [review])

    def test_one_pass_cross_is_out_of_scope(self):
        for step, unit, rel in (("4a", "cross-spo", "04_specout/cross/review/04_specout-cross-review.md"),
                                ("5", "cross-dsn", "05_architecture/cross/review/05_architecture-cross-review.md"),
                                ("6a", "cross-chd", "06_design/cross/review/06_design-cross-review.md")):
            self.start(step)
            self.run_ok("done", "--unit", unit, "--outputs", CRS, step=step)
            self.review(1, [CRITICAL], rel=rel)
            self.assertEqual(self.reviews(step), [])

    def test_finished_flows_do_not_stop(self):
        for step in UNRECORDED:
            with self.subTest(step):
                self.make(step, tail=MARK)
                self.assertEqual(self.reviews(step), [])        # 上限の回まで行った印がある
                self.make(step, rows=())
                self.assertEqual(self.reviews(step), [])        # 記録だけが漏れた
                _, files, review = self.make(step, leaked=True)
                self.run_ok("done", "--unit", f"review:{review}", "--outputs", *files, review, step=step)
                self.assertEqual(self.reviews(step), [])        # ループ全体が done
                self.make(step)
                self.run_ok("done", "--unit", "gate:Step B2", step=step)
                self.assertEqual(self.reviews(step), [])
                self.make(step, status="✅ 対応済")
                self.assertEqual(self.reviews(step), [])

    def test_old_reviews(self):
        for step in UNRECORDED:
            with self.subTest(step):
                unit, files, review = self.make(step)
                self.start(step)                                # 作り直し。前のレビューファイルが残っている
                if step == "6a":
                    self.run_ok("done", "--unit", "batch-plan", step=step)
                self.assertEqual(self.reviews(step), [])
                self.run_ok("done", "--unit", unit, "--outputs", *files, step=step)
                self.assertEqual(self.reviews(step), [])
                path = self.cr / f".step-resume-{step}.json"    # 控えの欄が無い前の版の記録
                data = json.loads(path.read_text(encoding="utf-8"))
                del data["old_reviews"]
                path.write_text(json.dumps(data), encoding="utf-8")
                self.assertEqual(self.reviews(step), [])
                self.assertEqual(self.run_ok("recover", "--unfinished", step=step)["recovered"], [])

    def test_leaked_artifact_record(self):
        for step in UNRECORDED:
            with self.subTest(step):
                unit, files, review = self.make(step, leaked=True)
                if step not in ("5", "6a"):
                    self.assertEqual(self.reviews(step), [])
                    continue
                self.assertEqual(self.reviews(step), [review])
                out = self.run_ok("recover", "--unfinished", step=step)
                self.assertEqual(out["recovered"], [unit, f"review:{review}#f1"])
                self.assertIn(unit, out["done"])
                # 続きのレビューを終えた後に止まっても、引数の無い recover がその記録を除かない
                self.review(2, (), rel=review)
                for suffix in ("#f1", "#r2", ""):
                    self.run_ok("done", "--unit", f"review:{review}{suffix}", "--outputs", *files, review, step=step)
                out = self.run_ok("recover", step=step)
                self.assertEqual((out["recovered"], out["unfinished_reviews"]), ([], []))
                self.assertIn(f"review:{review}", out["done"])

    def test_leaked_artifact_needs_files_and_batch_plan(self):
        _, files, _ = self.make("5", leaked=True)
        (self.cr / files[1]).unlink()
        self.assertEqual(self.reviews("5"), [])
        self.make("6a", leaked=True)
        self.run_ok("drop", "--unit", "batch-plan", step="6a")
        self.assertEqual(self.reviews("6a"), [])

    def test_leaked_cross_record(self):
        """cross の単位も漏れているとき: --unfinished は触れず、次の続きからで引数の無い recover が補う。"""
        self.make("5", leaked=True)
        cross = "05_architecture/cross/DSN-CR-1-cross.md"
        self.write(cross, cross)
        self.assertNotIn("cross-dsn", self.run_ok("recover", "--unfinished", step="5")["done"])
        out = self.run_ok("recover", step="5")
        self.assertEqual(out["recovered"], ["cross-dsn"])
        self.assertEqual(self.run_ok("recover", "--unfinished", step="5")["recovered"], [])
        self.assertEqual(len(out["begun"]), 1)

    def test_only_the_skipped_review_is_recorded(self):
        self.start("5")
        names = {r: f"05_architecture/{r}/review/05_architecture-review.md" for r in "abc"}
        for r, rel in names.items():
            files = [f"05_architecture/{r}/DSN-CR-1{x}.md" for x in ("", "-approach-A")]
            for f in files:
                self.write(f, f)
            self.run_ok("done", "--unit", f"dsn:{r}", "--outputs", *files, step="5")
            self.review(1, [] if r == "b" else [CRITICAL], rel=rel)     # b は記録だけが漏れた正しいレビュー
        self.run_ok("done", "--unit", "review:05_architecture/cross/review/05_architecture-cross-review.md", step="5")
        before = self.run_ok("status", step="5")["done"]
        out = self.run_ok("recover", "--unfinished", step="5")
        self.assertEqual(out["done"], before)
        self.assertEqual(out["begun"], [f"review:{names[r]}#f1" for r in "ac"])
        self.run_ok("drop", "--unit-prefix", f"review:{names['c']}", step="5")      # c は今回の対象外
        self.review(2, (), rel=names["a"])
        for suffix in ("#f1", "#r2", ""):
            self.run_ok("done", "--unit", f"review:{names['a']}{suffix}", "--outputs", names["a"], step="5")
        self.assertEqual(self.raw("check-reviews", step="5")[0], 0)

    def test_unreadable_review_does_not_hide_others(self):
        self.start("4a")
        for r in "ab":
            self.write(f"04_specout/{r}/SPO-CR-1.md", r)
            self.run_ok("done", "--unit", f"spo:{r}", "--outputs", f"04_specout/{r}/SPO-CR-1.md", step="4a")
            self.review(1, [CRITICAL], rel=f"04_specout/{r}/review/04_specout-review.md")
        (self.cr / "04_specout/a/review/04_specout-review.md").write_bytes(b"\xff\xfe\xff")
        code, _, err = self.raw("check-reviews", step="4a")
        self.assertEqual(code, 3)
        self.assertIn("⚠️", err)
        self.assertIn("04_specout/b/review", err)
        self.review(None, [CRITICAL], rel="04_specout/b/review/04_specout-review.md")
        self.assertEqual(self.reviews("4a"), [])        # 回数を読めない

    def test_specout_rewrite_notes_the_old_review(self):
        _, files, review = self.make("4a")
        self.write(files[0], "rewritten")
        mod.finish_spo(self.cr, "a", "document", [], True)
        self.assertEqual(self.reviews("4a"), [])

    def test_specout_gap_filling_after_recording(self):
        _, _, review = self.make("4a")
        self.run_ok("recover", "--unfinished", step="4a")
        mod.fill_specout_gaps(self.cr, "a", 2, "")
        self.assertIn(f"review:{review}#f1", self.run_ok("status", step="4a")["done"])


class FinalReviewChangesTestCase(ResumeTestBase):
    """最終レビューの後に変わった成果物（final_review_changes）。"""

    def setUp(self):
        super().setUp()
        self.run_ok("init", "--profile", "full", "--mode", "change")
        self.final("#r3")

    def final(self, suffix):
        self.run_ok("done", "--unit", f"final:Step B2（A: b）:{REVIEW}{suffix}", "--outputs", CRS, REVIEW)

    def changes(self):
        return mod.final_review_changes(self.cr, "3")

    def test_changed(self):
        self.assertEqual(self.changes(), [])
        self.write(REVIEW, "対応状況だけの更新")
        self.assertEqual(self.changes(), [])
        self.write(CRS, "見直さずに直した")
        self.assertEqual(self.changes(), [CRS])
        self.final("")                          # 人の答えの後の記録は、直した後の内容を持つ
        self.run_ok("done", "--unit", "gate:Step B2（2）", "--outputs", CRS)
        self.assertEqual(self.changes(), [CRS])
        self.final("#r10")                      # 見直した（回数は数として比べる）
        self.assertEqual(self.changes(), [])
        self.write(CRS, "done の後に直した")
        self.assertEqual(self.changes(), [CRS])

    def test_written_by_the_step_itself(self):
        self.write(CRS, "a")
        self.run_ok("refresh", "--files", CRS)
        self.assertEqual(self.changes(), [])
        self.write(CRS, "b")
        self.run_ok("done", "--unit", "crs", "--outputs", CRS)
        self.assertEqual(self.changes(), [])

    def test_no_record(self):
        mod.remove(self.cr, "3")
        self.assertEqual(self.changes(), [])


class SpecoutRecordTestCase(ResumeTestBase):
    """工程4a の、スクリプトが記録する単位（finish_spo・fill_specout_gaps）。"""

    def setUp(self):
        super().setUp()
        self.cr = Path(self.tmpdir.name) / "work space" / "folder"      # 空白を含み、CR 番号と違うフォルダ名
        for rel in (SPO_A, FM_A, "04_specout/a/modules/m/x-spo.md", "04_specout/a/SPO-CR-1-hypotheses.md", SPO_B):
            self.write(rel, rel)
        self.sdone("scope", stdin='{"repos": ["a", "b"]}', init=True)

    def sdone(self, unit, outputs=(), inputs=(), stdin=None, init=False):
        if init:
            self.run_ok("init", "--profile", "full", "--mode", "change", step="4a")
        argv = ["--unit", unit, "--outputs", *outputs] + (["--inputs", *inputs] if inputs else [])
        self.run_ok("done", *argv, *(["--notes-stdin"] if stdin else []), step="4a", stdin=stdin)

    def status(self):
        return self.run_ok("status", step="4a")

    def finish(self, repo, scope="document", changed=None, rewrite=False):
        changed = mod.specout_changed(self.cr, repo) if changed is None else changed
        return mod.finish_spo(self.cr, repo, scope, changed, rewrite)

    def fill(self, repo="a", n=1, row="✅ 完了"):
        return mod.fill_specout_gaps(self.cr, repo, n, row)

    def test_rewritten_spo_closes_the_gate(self):
        for rewrite in (False, True):
            self.write(mod.GATE_SNAPSHOT, '{"step": "4a", "label": "Step A3"}')
            self.finish("a", rewrite=rewrite)
            self.assertEqual((self.cr / mod.GATE_SNAPSHOT).exists(), not rewrite)

    def test_outputs_of_spo(self):
        self.assertEqual(sorted(mod.specout_outputs(self.cr, "a")),
                         sorted([SPO_A, FM_A, "04_specout/a/modules/m/x-spo.md"]))

    def test_first_finish_records(self):
        r = self.finish("a")
        self.assertEqual((r["result"], r["dropped"], r["status"]["done"]), ("recorded", [], ["scope", "spo:a"]))
        self.assertEqual(r["status"]["notes"]["spo:a"], {"cross_sha": ""})

    def test_human_edit_is_kept_without_previous_spo_record(self):
        # レビューの記録だけがある SPO を人が直した: 記録しない（直しが outputs_changed に残る）
        self.write(REV_A, "r")
        self.sdone(f"review:{REV_A}", [SPO_A, REV_A])
        self.write(SPO_A, "human")
        r = self.finish("a")
        self.assertEqual((r["result"], r["status"]["outputs_changed"]), ("not_recorded", [SPO_A]))

    def test_ai_fix_is_not_a_human_edit(self):
        self.finish("a")
        self.write(SPO_A, "fixed by AI")
        self.write(REV_A, "r")
        self.sdone(f"review:{REV_A}#f1", [SPO_A, REV_A])
        self.assertEqual(self.finish("a")["result"], "recorded")

    def test_rewrite_drops_and_records_at_once(self):
        self.write(CROSS, "c")
        for unit, outs in ((f"review:{REV_A}", [SPO_A]), (f"review:{REV_B}", [SPO_B]), ("cross-spo", [CROSS]),
                           (f"review:{mod.CROSS_REVIEW}#r1", [CROSS]), ("gate:Step A3", [SPO_A])):
            self.sdone(unit, outs)
        self.write(SPO_A, "rewritten")
        with mock.patch.object(mod, "_save", wraps=mod._save) as save:
            r = self.finish("a", changed=[SPO_A], rewrite=True)
        self.assertEqual(save.call_count, 1)
        self.assertEqual(r["status"]["done"], ["scope", f"review:{REV_B}", "spo:a"])
        self.assertEqual(sorted(r["dropped"]), sorted(["cross-spo", f"review:{REV_A}", f"review:{mod.CROSS_REVIEW}#r1",
                                                       "gate:Step A3"]))

    def test_propagation_scope_keeps_cross_and_its_sha(self):
        self.finish("a")
        self.write(CROSS, "c")
        self.sdone("cross-spo", [CROSS], [SPO_A])
        self.write(SPO_A, "rewritten")
        r = self.finish("a", scope="propagation", rewrite=True)
        self.assertEqual(r["dropped"], [])
        self.assertIn("cross-spo", r["status"]["done"])
        self.assertEqual(r["status"]["notes"]["spo:a"], {"cross_sha": ""})

    def test_drop_scopes_match_skill_table(self):
        skill = (Path(mod.__file__).resolve().parents[2] / "xddp-04-specout" / "SKILL.md").read_text(encoding="utf-8")
        for scope, head in (("document", "| Step A-Document で"), ("propagation", "| 伝播の後の仕上げで")):
            row = next(ln for ln in skill.split("\n") if ln.startswith(head)).split("|")
            table = [[c.strip("`") for c in re.findall(r"`[^`]+`", row[i])] for i in (2, 3)]
            names, prefixes = mod.SPO_DROP_SCOPES[scope]
            prefixes = [p.format(repo_review="{その repo のレビューファイル}", cross_review="{cross のレビューファイル}")
                        for p in prefixes]
            self.assertEqual(table, [list(names), prefixes], scope)

    def test_cross_sha_ignores_audit_note(self):
        self.assertEqual(mod.cross_sha(self.cr), "")
        self.write(CROSS, "# c\n\nbody\n")
        sha = mod.cross_sha(self.cr)
        self.write(CROSS, "# c\n\nbody\n\n\n" + mod.CROSS_AUDIT_HEADING + "（自動追記・Step A-cross-propagate）\n- x\n")
        self.assertEqual(mod.cross_sha(self.cr), sha)
        self.write(CROSS, "# c\n\nbody2\n")
        self.assertNotEqual(mod.cross_sha(self.cr), sha)
        # 見出しは cross-propagation.md と同じ
        doc = (Path(mod.__file__).resolve().parents[2] / "xddp-04-specout" / "cross-propagation.md").read_text(encoding="utf-8")
        self.assertIn(mod.CROSS_AUDIT_HEADING, doc)

    # cross-spo を補う
    def _made_cross(self):
        self.finish("a")
        self.finish("b")
        self.write(CROSS, "made after finish")

    def test_fill_cross_spo(self):
        self._made_cross()
        self.assertEqual(self.fill()["recorded"], ["cross-spo"])
        st = self.status()
        self.assertEqual((st["notes"]["cross-spo"], st["outputs_changed"], st["inputs_changed"]), ({"has_cross": True}, [], []))
        self.assertEqual(self.fill()["recorded"], [])
        self.write(SPO_B, "x")
        self.assertEqual(self.status()["inputs_changed"], [SPO_B])       # 入力は対象の repo の SPO

    def test_fill_cross_spo_refuses(self):
        def refused(prepare, row="✅ 完了"):
            self.sdone("scope", stdin='{"repos": ["a", "b"]}', init=True)
            for rel in (SPO_A, SPO_B):
                self.write(rel, rel)
            (self.cr / CROSS).unlink(missing_ok=True)
            prepare()
            before = self.status()
            self.assertEqual(self.fill(row=row)["recorded"], [])
            self.assertEqual(self.status(), before)

        def not_remade():                                               # 仕上げの後に作り直されていない（監査記録だけ足された）
            self.write(CROSS, "old")
            self.finish("a"), self.finish("b")
            self.write(CROSS, "old\n\n" + mod.CROSS_AUDIT_HEADING + "\n- x\n")

        def begun():
            self._made_cross()
            self.run_ok("begin", "--unit", "cross-spo", "--notes-stdin", step="4a", stdin='{"keep_previous": "yes"}')

        def reviewed():
            self._made_cross()
            self.sdone(f"review:{REV_B}#r1", [SPO_B])

        def edited():
            self._made_cross()
            self.write(SPO_B, "human")

        def gated():
            self._made_cross()
            self.sdone("gate:Step A3", [SPO_A])

        refused(self._made_cross, row="🔄 進行中")
        refused(self._made_cross, row=None)
        for prepare in (not_remade, begun, reviewed, edited, gated, lambda: self.write(CROSS, "no spo record")):
            refused(prepare)

    # 前の回の修正を補う
    def test_fill_previous_fix(self):
        self.finish("a")
        unit = f"review:{REV_A}#f1"
        self.write(REV_A, "**レビュー回数：** 1回目  ")
        self.assertEqual(self.fill(n=1)["recorded"], [])                 # 1回目のレビューの前
        self.assertEqual(self.fill(n=3)["recorded"], [])                 # 回数が合わない
        self.write(SPO_A, "fixed")
        self.assertEqual(self.fill(n=2)["recorded"], [unit])
        self.assertEqual(self.status()["outputs_changed"], [])
        self.assertEqual(self.fill(n=2)["recorded"], [])
        self.run_ok("begin", "--unit", unit, "--outputs", SPO_A, step="4a")
        self.assertEqual(self.fill(n=2)["recorded"], [unit])             # begin だけなら補う
        self.sdone(f"review:{REV_A}#r2", [SPO_A])
        self.run_ok("drop", "--unit", unit, step="4a")
        self.assertEqual(self.fill(n=2)["recorded"], [])                 # 後の記録がある

    def test_cross_spo_commands_in_skill_run(self):
        """SKILL.md に書いた `cross-spo` の記録のコマンドが、空白を含むパスでもそのまま動く。"""
        skills = Path(mod.__file__).resolve().parents[2]
        text = (skills / "xddp-04-specout" / "SKILL.md").read_text(encoding="utf-8")
        commands = re.findall(r"```bash\n(PY=.*--unit cross-spo.*)\n```", text)
        self.assertEqual(len(commands), 2)
        self.write(CROSS, "c")
        for command, has_cross in zip(commands, (True, False)):
            command = re.sub(r"\{各 repo の [^\n]*? を空白区切り\}", f'"{SPO_A}" "{SPO_B}"', command)
            command = command.replace("{CR_PATH}", str(self.cr)).replace("{CR}", "CR-1")
            command = command.replace("~/.claude/skills/xddp-common/scripts/xddp_resume.py", f'"{mod.__file__}"')
            r = subprocess.run(["sh", "-c", command], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            data = json.loads((self.cr / ".step-resume-4a.json").read_text(encoding="utf-8"))
            unit = next(u for u in data["units"] if u["unit"] == "cross-spo")
            self.assertEqual((unit["notes"], sorted(unit["outputs"]), sorted(unit["inputs"])),
                             ({"has_cross": has_cross}, [CROSS] if has_cross else [], [SPO_A, SPO_B]))

    def test_errors_without_record(self):
        self.run_ok("clear", step="4a")
        for call in (lambda: self.finish("a"), self.fill, lambda: mod.specout_changed(self.cr, "a")):
            self.assertRaises(mod.ResumeError, call)


DSN_FILES = [f"05_architecture/a/DSN-CR-1{x}.md" for x in ("", "-approach-A", "-comparison")]
DSN_REVIEW = "05_architecture/a/review/05_architecture-review.md"
DSN_LOOP = f"review:{DSN_REVIEW}"
DSN_CROSS = "05_architecture/cross/DSN-CR-1-cross.md"
DSN_CROSS_REVIEW = "05_architecture/cross/review/05_architecture-cross-review.md"
CHD = "06_design/a/CHD-CR-1-UR-001.md"
CHD_REVIEW = "06_design/a/review/06_design-review-CR-1-UR-001.md"
OPEN, FIXED = ("🔴 重大", "⬜ 未対応"), ("🔴 重大", "✅ 対応済")


class RecoverTestCase(ResumeTestBase):
    """工程5・6a の漏れた記録を、レビューファイルから補う（recover）。"""

    def review(self, rel=DSN_REVIEW, count="1回目", *rows, date="2026-01-02", by="AI（別コンテキスト）", table=True):
        text = (f"# レビュー結果\n\n**レビュー実施日：** {date}  \n**レビュアー：** {by}  \n**レビュー回数：** {count}  \n\n"
                "## 2. 指摘事項と対応内容\n\n")
        if table:
            text += "| # | 重要度 | 場所 | 指摘内容 | 対応内容 | 対応状況 |\n|---|---|---|---|---|---|\n"
            text += "".join(f"| {i} | {sev} | x | x | x | {st} |\n" for i, (sev, st) in enumerate(rows, 1))
        self.write(rel, text)

    def start(self, step="5"):
        self.step = step
        self.run_ok("init", "--profile", "full", "--mode", "change", step=step)

    def dsn(self):
        for rel in DSN_FILES:
            self.write(rel, rel)

    def rec(self, command, unit, outputs):
        return self.run_ok(command, "--unit", unit, "--outputs", *outputs, step=self.step)

    def recover(self):
        """計算だけの結果と書いた結果が同じで、計算だけではファイルが変わらないことも見る。"""
        path = self.cr / f".step-resume-{self.step}.json"
        before = path.read_bytes()
        expected = mod.recoverable_units(self.cr, self.step)
        self.assertEqual(path.read_bytes(), before)
        r = self.run_ok("recover", step=self.step)
        self.assertEqual(r["recovered"], expected)
        if not expected:
            self.assertEqual(path.read_bytes(), before)
        return r

    def data(self):
        return json.loads((self.cr / f".step-resume-{self.step}.json").read_text(encoding="utf-8"))

    # --- 補う単位と状態 ---

    def test_step5_all_missing(self):
        self.start()
        self.dsn()
        self.assertEqual(self.recover()["recovered"], [])                # レビューがまだ無い
        self.review(DSN_REVIEW, "2回目", FIXED, ("🔵 提案", "⬜ 未対応"))
        r = self.recover()
        self.assertEqual(r["recovered"], ["dsn:a", f"{DSN_LOOP}#f2"])
        self.assertEqual((r["done"], r["begun"], r["outputs_changed"]), (["dsn:a", f"{DSN_LOOP}#f2"], [], []))
        self.assertEqual(sorted(self.data()["units"][0]["outputs"]), sorted(DSN_FILES))
        self.assertEqual(self.recover()["recovered"], [])                # 2度目は何もしない

    def test_open_findings_or_unreadable_table_leave_fix_begun(self):
        for rows, table in (((OPEN,), True), ((("🟡 軽微", "⬜ 未対応"),), True), ((), False)):
            with self.subTest(rows=rows, table=table):
                self.start()
                self.run_ok("drop", "--unit-prefix", "dsn:", step="5")
                self.cr.joinpath(DSN_REVIEW).unlink(missing_ok=True)
                self.start()
                self.dsn()
                self.review(DSN_REVIEW, "1回目", *rows, table=table)
                r = self.recover()
                self.assertEqual((r["done"], r["begun"]), (["dsn:a"], [f"{DSN_LOOP}#f1"]))

    def test_step5_needs_complete_set(self):
        self.start()
        self.review()
        self.assertEqual(self.recover()["recovered"], [])
        self.write(DSN_FILES[0], "index")
        self.assertEqual(self.recover()["recovered"], [])
        self.write(DSN_FILES[1], "A")                                    # 案が1つなら比較は無い
        self.assertEqual(self.recover()["recovered"], ["dsn:a", f"{DSN_LOOP}#f1"])

    def test_step6a_needs_batch_plan(self):
        unit = f"chd:{CHD.removeprefix('06_design/')}"
        self.start("6a")
        self.write(CHD, "chd")
        self.review(CHD_REVIEW)
        self.assertEqual(self.recover()["recovered"], [])
        self.write("06_design/a/CHD-CR-1.md", "index")
        self.rec("done", "batch-plan", ["06_design/a/CHD-CR-1.md"])
        self.assertEqual(self.recover()["recovered"], [unit, f"review:{CHD_REVIEW}#f1"])

    def test_later_records_are_kept(self):
        for command, unit, added in (("done", "", False), ("done", "#r1", False), ("done", "#r2", False), ("done", "#f1", False),
                                     ("begin", "#f1", False), ("begin", "#r2", True), ("begin", "#r1", True)):
            with self.subTest(command=command, unit=unit):
                self.cr.joinpath(DSN_REVIEW).unlink(missing_ok=True)
                self.start()
                self.dsn()
                self.rec("done", "dsn:a", DSN_FILES)
                self.review()
                self.rec(command, DSN_LOOP + unit, [DSN_REVIEW])
                r = self.recover()
                self.assertEqual(r["recovered"], [f"{DSN_LOOP}#f1"] if added else [])
                if added:                                                # begin だけの記録は残さない
                    self.assertEqual((r["done"], r["begun"]), (["dsn:a", f"{DSN_LOOP}#f1"], []))

    def test_older_round_records_do_not_block(self):
        self.start()
        self.dsn()
        self.rec("done", "dsn:a", DSN_FILES)
        self.rec("done", f"{DSN_LOOP}#f1", DSN_FILES)
        self.rec("begin", f"{DSN_LOOP}#r2", [DSN_REVIEW])
        self.review(DSN_REVIEW, "2回目", OPEN)
        r = self.recover()
        self.assertEqual((r["done"], r["begun"]), (["dsn:a", f"{DSN_LOOP}#f1"], [f"{DSN_LOOP}#f2"]))

    # --- 人の直し ---

    def test_human_edit_is_reported_when_artifact_was_recorded(self):
        for rows in ((), (OPEN,)):
            with self.subTest(rows=rows):
                self.cr.joinpath(DSN_REVIEW).unlink(missing_ok=True)
                self.start()
                self.dsn()
                self.rec("done", "dsn:a", DSN_FILES)
                self.review(DSN_REVIEW, "1回目", *rows)
                self.write(DSN_FILES[1], "human")
                before = self.run_ok("status", step="5")["outputs_changed"]
                self.assertEqual(before, [DSN_FILES[1]])
                r = self.recover()
                self.assertEqual(r["recovered"], [f"{DSN_LOOP}#f1"])
                if not rows:
                    self.assertEqual(r["outputs_changed"], [DSN_FILES[1]])
                else:                                                    # begin だけの単位は今の値を持ち、修正から始まる
                    self.assertEqual(r["begun"], [f"{DSN_LOOP}#f1"])

    def test_reviewed_records_are_removed_with_missing_artifact(self):
        self.start()
        self.dsn()
        self.review()
        self.rec("begin", "dsn:a", DSN_FILES)
        self.review(DSN_REVIEW, "1回目", date="2026-01-03")
        self.rec("done", f"{DSN_LOOP}#r1", [DSN_REVIEW])                 # 出力がレビューファイルだけの記録
        self.rec("done", DSN_LOOP, [DSN_REVIEW])
        self.write(DSN_FILES[1], "human")
        r = self.recover()
        self.assertEqual((r["done"], r["begun"]), (["dsn:a", f"{DSN_LOOP}#f1"], []))

    # --- cross ---

    def test_cross(self):
        self.start()
        self.dsn()
        self.write(DSN_CROSS, "cross")
        self.review(DSN_CROSS_REVIEW)
        self.assertEqual(self.recover()["recovered"], [])                # repo の成果物の記録も証拠も無い
        self.rec("done", f"review:{DSN_CROSS_REVIEW}#r1", [DSN_CROSS_REVIEW])
        self.review()
        r = self.recover()
        self.assertEqual(r["done"], ["cross-dsn", "dsn:a", f"{DSN_LOOP}#f1"])

    def test_cross_recorded_keeps_its_review(self):
        self.start()
        self.dsn()
        self.write(DSN_CROSS, "cross")
        self.review(DSN_CROSS_REVIEW)
        self.rec("done", "cross-dsn", [DSN_CROSS])
        self.rec("done", f"review:{DSN_CROSS_REVIEW}#r1", [DSN_CROSS_REVIEW])
        self.review()
        self.assertIn(f"review:{DSN_CROSS_REVIEW}#r1", self.recover()["done"])

    # --- 古いレビュー ---

    def test_old_review_after_init(self):
        self.dsn()
        self.review(DSN_REVIEW, "2回目", OPEN)
        self.start()
        self.assertEqual(self.recover()["recovered"], [])
        self.review(DSN_REVIEW, "2回目", FIXED)                          # 対応状況だけが変わった
        self.assertEqual(self.recover()["recovered"], [])
        self.review(DSN_REVIEW, "1回目", date="2026-01-03")
        self.assertEqual(self.recover()["recovered"], ["dsn:a", f"{DSN_LOOP}#f1"])

    def test_old_review_after_drop_and_begin(self):
        def drop_unit():
            self.run_ok("drop", "--unit", f"{DSN_LOOP}#r1", step="5")

        def drop_prefix():
            self.run_ok("drop", "--unit-prefix", DSN_LOOP, step="5")

        def drop_folder():
            self.run_ok("drop", "--unit-prefix", "review:05_architecture/", step="5")

        def begin():
            self.rec("begin", "dsn:a", DSN_FILES)

        for remake in (drop_unit, drop_prefix, drop_folder, begin):
            with self.subTest(remake=remake.__name__):
                self.cr.joinpath(DSN_REVIEW).unlink(missing_ok=True)
                self.start()
                self.dsn()
                self.review()
                remake()
                self.assertEqual(self.recover()["recovered"], [])
                self.review(DSN_REVIEW, "2回目")
                self.assertEqual(self.recover()["recovered"], ["dsn:a", f"{DSN_LOOP}#f2"])

    def test_second_begin_keeps_new_review_as_evidence(self):
        self.start()
        self.dsn()
        self.rec("begin", "dsn:a", DSN_FILES)
        self.review()
        self.rec("begin", "dsn:a", DSN_FILES)
        self.assertEqual(self.recover()["recovered"], ["dsn:a", f"{DSN_LOOP}#f1"])

    def test_unreadable_review(self):
        bad = self.cr / DSN_REVIEW
        self.dsn()
        self.review()
        bad.write_bytes(b"\xff\xfe\xff")
        for command, argv in (("init", ["--profile", "full", "--mode", "change"]),
                              ("begin", ["--unit", "dsn:a", "--outputs", *DSN_FILES]),
                              ("drop", ["--unit-prefix", DSN_LOOP])):
            code, _, err = self.raw(command, *argv, step="5")
            self.assertEqual(code, 0, err)
            self.assertIn("⚠️", err)
        self.step = "5"
        self.assertEqual(self.data()["old_reviews"], {DSN_REVIEW: None})
        self.assertEqual(self.recover()["recovered"], [])
        self.review()                                                    # 後で読めても証拠にしない
        self.assertEqual(self.recover()["recovered"], [])

    def test_unreadable_new_review_stops_recover_only(self):
        self.start()
        self.dsn()
        self.review()
        (self.cr / DSN_REVIEW).write_bytes(b"\xff\xfe\xff")
        before = self.data()
        code, _, err = self.raw("recover", step="5")
        self.assertNotEqual(code, 0)
        self.assertIn("補いませんでした", err)
        self.assertEqual(self.data(), before)

    # --- 補わない記録 ---

    def test_not_recovered(self):
        self.start()
        self.dsn()
        self.review(by="山田")                                           # 人が書いたレビュー
        self.assertEqual(self.recover()["recovered"], [])
        self.review(count="")
        self.assertEqual(self.recover()["recovered"], [])
        self.review()
        data = self.data()
        path = self.cr / ".step-resume-5.json"
        old = {k: v for k, v in data.items() if k != "old_reviews"}      # 前の版の記録
        path.write_text(json.dumps(old), encoding="utf-8")
        self.assertEqual(self.recover()["recovered"], [])
        self.rec("begin", "dsn:a", DSN_FILES)
        self.assertNotIn("old_reviews", self.data())
        path.write_text(json.dumps(data), encoding="utf-8")
        self.rec("done", "gate:Step B2", DSN_FILES)
        self.assertEqual(self.recover()["recovered"], [])

    def test_other_steps(self):
        for step in ("2", "3", "4a", "7", "9"):
            self.start(step)
            self.assertEqual("old_reviews" in self.data(), step != "7")   # 控えは AI レビューのある工程すべて
            self.assertEqual(self.recover()["recovered"], [])

    def test_review_count_notations(self):
        for count, n in (("2回目（最後）", 2), ("3回目（REVIEW_ROUND: 3）。前回の指摘 2 件", 3), ("4", 4)):
            with self.subTest(count=count):
                self.cr.joinpath(DSN_REVIEW).unlink(missing_ok=True)
                self.start()
                self.dsn()
                self.review(DSN_REVIEW, count)
                self.assertEqual(self.recover()["recovered"], ["dsn:a", f"{DSN_LOOP}#f{n}"])


class RecordStepTestCase(ResumeTestBase):
    """進捗表の工程 4b・6b・8 を渡されても、4a・6a・7 の記録に残す。"""
    PAIRS = (("4b", "4a"), ("6b", "6a"), ("8", "7"))
    INIT = ("--profile", "full", "--mode", "change")

    def files(self):
        return {p.name: p.read_bytes() for p in self.cr.glob(".step-resume-*")}

    def test_commands_use_record_step(self):
        for given, step in self.PAIRS:
            with self.subTest(given=given):
                self.run_ok("init", *self.INIT, step=step)
                for command, argv in (("backup", ["--copy", "--files", CRS]), ("begin", ["--unit", "u", "--outputs", CRS]),
                                      ("done", ["--unit", "u", "--outputs", CRS]), ("refresh", ["--files", CRS]),
                                      ("status", []), ("recover", []), ("drop", ["--unit", "x"])):
                    code, out, err = self.raw(command, *argv, step=given)
                    self.assertEqual(code, 0, err)
                    self.assertIn(f"⚠️ 工程{given} の作業は工程{step} の記録に残します（--step {step} として実行しました）", err)
                    json.loads(out)
                    self.assertNotIn(f".step-resume-{given}.json", self.files())
                self.assertEqual(self.run_ok("status", step=step)["done"], ["u"])

    def test_init_and_clear_stop(self):
        for given, step in self.PAIRS:
            self.run_ok("init", *self.INIT, step=step)
            before = self.files()
            for command, argv in (("init", self.INIT), ("clear", ())):
                with self.subTest(given=given, command=command):
                    code, out, err = self.raw(command, *argv, step=given)
                    self.assertEqual((code, out), (2, ""))
                    self.assertIn(f"--step {step} で実行してください", err)
                    self.assertEqual(self.files(), before)

    def test_missing_or_broken_record_tells_right_step(self):
        argv = ("--unit", "u", "--outputs", CRS)
        for prepare in (lambda: None, lambda: self.write(".step-resume-6a.json", "{")):
            prepare()
            code, _, err = self.raw("begin", *argv, step="6b")
            self.assertEqual(code, 1)
            self.assertIn("（--step 6a）", err)
            code, _, err = self.raw("begin", *argv, step="6a")
            self.assertEqual(code, 1)
            self.assertNotIn("（--step", err)

    def test_other_steps_are_silent(self):
        for step in ("2", "3", "4a", "5", "6a", "7", "9", "10"):
            with self.subTest(step=step):
                for command, argv in (("init", self.INIT), ("done", ("--unit", "u", "--outputs", CRS)), ("status", ())):
                    code, _, err = self.raw(command, *argv, step=step)
                    self.assertEqual((code, err), (0, ""))
                self.assertIn(f".step-resume-{step}.json", self.files())


if __name__ == "__main__":
    unittest.main()
