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


if __name__ == "__main__":
    unittest.main()
