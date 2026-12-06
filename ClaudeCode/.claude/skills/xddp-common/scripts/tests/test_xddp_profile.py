import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "xddp_profile.py"
BUILTIN_DIR = Path(__file__).resolve().parent.parent.parent / "profiles"

# 今の quick・full の設定値（各スキルの CR_PROFILE = quick の分岐が使っていた値）
EXPECTED = {
    "quick": {
        "2": {"STEP_MERGE_CRS": True, "STEP_REVIEW_ROUNDS": 1},
        "3": {"MERGED_INTO_2": True},
        "4a": {"STEP_REVIEW_ROUNDS": 1, "STEP_LIGHT_REVIEW": True, "STEP_SPO_DETAIL": "brief",
               "STEP5_CROSS_ONLY": True},
        "5": {"STEP_CROSS_ONLY": True, "SPO_DETAIL": "brief"},
        "6a": {"STEP_REVIEW_ROUNDS": 1, "STEP_LIGHT_REVIEW": True, "STEP_LIGHT_DOC": True,
               "STEP_REGRESSION_MAX_DISTANCE": 1},
        "9": {"STEP_LIGHT_REVIEW": True},
    },
    "full": {
        "2": {"STEP_MERGE_CRS": False, "STEP_REVIEW_ROUNDS": ""},
        "3": {"MERGED_INTO_2": False},
        "4a": {"STEP_REVIEW_ROUNDS": "", "STEP_LIGHT_REVIEW": False, "STEP_SPO_DETAIL": "full",
               "STEP5_CROSS_ONLY": False},
        "5": {"STEP_CROSS_ONLY": False, "SPO_DETAIL": "full"},
        "6a": {"STEP_REVIEW_ROUNDS": "", "STEP_LIGHT_REVIEW": False, "STEP_LIGHT_DOC": False,
               "STEP_REGRESSION_MAX_DISTANCE": ""},
        "9": {"STEP_LIGHT_REVIEW": False},
    },
}

# 今の工程2 7b（quick）・工程3 Step B（full）の CRS の次の文書
EXPECTED_CRS_NEXT = {
    ("quick", "change"): "SPO", ("quick", "new"): "CHD",
    ("full", "change"): "SPO", ("full", "new"): "DSN",
}


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self._tmp.name)
        self.cr = self.ws / "xddp" / "CR-1"
        self.cr.mkdir(parents=True)

    def tearDown(self):
        self._tmp.cleanup()

    def run_cli(self, *args, expect=0):
        p = subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True)
        self.assertEqual(p.returncode, expect, p.stdout + p.stderr)
        return p

    def js(self, *args, expect=0):
        return json.loads(self.run_cli(*args, expect=expect).stdout)

    def set_progress(self, name):
        (self.cr / "progress.md").write_text(
            f"**タイトル：** t  \n**CRプロファイル：** {name}  \n", encoding="utf-8")

    def set_config(self, body):
        (self.ws / "xddp.config.md").write_text(f"```yaml\n{body}\n```\n", encoding="utf-8")

    def custom(self, name, doc):
        d = self.ws / "xddp-profiles"
        d.mkdir(exist_ok=True)
        (d / f"{name}.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")

    def step(self, step):
        return self.js("step", "--workspace-root", str(self.ws), "--cr-path", str(self.cr), "--step", step)

    def validate(self, name=None, expect=0):
        args = ["validate", "--workspace-root", str(self.ws)]
        if name:
            args += ["--name", name]
        return self.js(*args, expect=expect)

    def snapshot(self, name, *extra, expect=0):
        return self.js("snapshot", "--workspace-root", str(self.ws), "--cr-path", str(self.cr),
                       "--name", name, *extra, expect=expect)

    def fit(self, x):
        return self.js("fit-check", "--workspace-root", str(self.ws), "--cr-path", str(self.cr),
                       "--seed-direct-files", str(x))


class TestBuiltinValues(Base):
    def test_step_values_match_current_behaviour(self):
        for profile, steps in EXPECTED.items():
            self.set_progress(profile)
            for step, expected in steps.items():
                out = self.step(step)
                self.assertEqual(out.pop("PROFILE_WARNINGS"), [], (profile, step))
                out.pop("CRS_NEXT_DOC", None)
                self.assertEqual(out, expected, (profile, step))

    def test_crs_next_doc(self):
        for (profile, mode), expected in EXPECTED_CRS_NEXT.items():
            self.set_progress(profile)
            self.set_config(f"DEVELOPMENT_MODE: {mode}")
            for step in ("2", "3"):
                self.assertEqual(self.step(step)["CRS_NEXT_DOC"], expected, (profile, mode, step))

    def test_crs_next_doc_uses_cr_development_mode(self):
        # config は new でも、CR の開発モード行が defect なら工程4を通る（SPO）
        self.set_config("DEVELOPMENT_MODE: new")
        (self.cr / "progress.md").write_text(
            "**タイトル：** t  \n**CRプロファイル：** full  \n**開発モード：** defect  \n", encoding="utf-8")
        out = self.step("2")
        self.assertEqual(out["CRS_NEXT_DOC"], "SPO")
        self.assertEqual(out["PROFILE_WARNINGS"], [])
        (self.cr / "progress.md").write_text(
            "**タイトル：** t  \n**CRプロファイル：** full  \n**開発モード：** new  \n", encoding="utf-8")
        self.set_config("DEVELOPMENT_MODE: change")
        self.assertNotEqual(self.step("2")["CRS_NEXT_DOC"], "SPO")

    def test_no_variables_leak_across_steps(self):
        allowed = {
            "2": {"STEP_MERGE_CRS", "STEP_REVIEW_ROUNDS", "CRS_NEXT_DOC"},
            "3": {"MERGED_INTO_2", "CRS_NEXT_DOC"},
            "4a": {"STEP_REVIEW_ROUNDS", "STEP_LIGHT_REVIEW", "STEP_SPO_DETAIL", "STEP5_CROSS_ONLY"},
            "5": {"STEP_CROSS_ONLY", "SPO_DETAIL"},
            "6a": {"STEP_REVIEW_ROUNDS", "STEP_LIGHT_REVIEW", "STEP_LIGHT_DOC", "STEP_REGRESSION_MAX_DISTANCE"},
            "9": {"STEP_LIGHT_REVIEW"},
        }
        self.set_progress("quick")
        for step, keys in allowed.items():
            self.assertEqual(set(self.step(step)), keys | {"PROFILE_WARNINGS"}, step)

    def test_unknown_step_is_usage_error(self):
        self.run_cli("step", "--workspace-root", str(self.ws), "--cr-path", str(self.cr), "--step", "7",
                     expect=2)

    def test_builtins_validate(self):
        out = self.validate()
        self.assertTrue(out["ok"])
        self.assertEqual([p["name"] for p in out["profiles"]], ["full", "quick"])

    def test_fit_check_reproduces_current_judgement(self):
        self.set_progress("quick")
        self.assertFalse(self.fit(5)["triggered"])
        out = self.fit(6)
        self.assertTrue(out["triggered"])
        self.assertEqual((out["when"], out["threshold"], out["suggest"]), ("over", 5, "full"))
        self.assertTrue(out["defer_step5"])
        self.assertTrue(out["changes"])
        self.set_progress("full")
        self.assertFalse(self.fit(6)["triggered"])
        out = self.fit(5)
        self.assertTrue(out["triggered"])
        self.assertEqual((out["when"], out["suggest"]), ("under", "quick"))
        self.assertFalse(out["defer_step5"])


class TestNameResolution(Base):
    def test_from_progress_config_default(self):
        args = ("name", "--workspace-root", str(self.ws), "--cr-path", str(self.cr))
        self.assertEqual(self.js(*args), {"CR_PROFILE": "full", "PROFILE_WARNINGS": []})
        self.set_config("CR_PROFILE: quick")
        self.assertEqual(self.js(*args)["CR_PROFILE"], "quick")
        self.set_progress("full")
        self.assertEqual(self.js(*args)["CR_PROFILE"], "full")

    def test_unknown_name_falls_back_to_full_with_warning(self):
        self.set_progress("nosuch")
        out = self.js("name", "--workspace-root", str(self.ws), "--cr-path", str(self.cr))
        self.assertEqual(out["CR_PROFILE"], "full")
        self.assertTrue(out["PROFILE_WARNINGS"])
        out = self.step("4a")
        self.assertEqual(out["STEP_SPO_DETAIL"], "full")
        self.assertTrue(out["PROFILE_WARNINGS"])

    def test_broken_snapshot_falls_back_to_full(self):
        self.set_progress("quick")
        (self.cr / "profile.json").write_text("{not json", encoding="utf-8")
        out = self.step("6a")
        self.assertEqual(out["STEP_LIGHT_DOC"], False)
        self.assertTrue(out["PROFILE_WARNINGS"])
        (self.cr / "profile.json").write_text(json.dumps({"name": "x", "steps": {"7": {}}}), encoding="utf-8")
        self.assertTrue(self.step("6a")["PROFILE_WARNINGS"])

    def test_invalid_custom_falls_back(self):
        self.custom("bad", {"name": "bad", "steps": {"4a": {"spo_detail": "tiny"}}})
        self.set_progress("bad")
        out = self.step("4a")
        self.assertEqual(out["STEP_SPO_DETAIL"], "full")
        self.assertTrue(any("tiny" in w for w in out["PROFILE_WARNINGS"]))


class TestBaseExpansion(Base):
    def test_keywise_merge_and_null_override(self):
        self.custom("strict", {
            "name": "strict", "base": "quick",
            "steps": {"4a": {"review_rounds": None, "light_review": False}},
        })
        self.set_progress("strict")
        out = self.step("4a")
        self.assertEqual(out["STEP_SPO_DETAIL"], "brief")  # 引き継ぎ
        self.assertEqual(out["STEP_REVIEW_ROUNDS"], "")    # null で上書き
        self.assertFalse(out["STEP_LIGHT_REVIEW"])
        self.assertEqual(self.step("6a")["STEP_REVIEW_ROUNDS"], 1)  # 他の工程は引き継ぎ
        self.assertEqual(self.fit(6)["suggest"], "full")  # fit_check も引き継ぎ

    def test_fit_check_replace_and_null(self):
        self.custom("a", {"name": "a", "base": "quick",
                          "fit_check": {"when": "over", "seed_direct_files": 9, "suggest": "full"}})
        self.set_progress("a")
        self.assertFalse(self.fit(9)["triggered"])
        self.assertTrue(self.fit(10)["triggered"])
        self.custom("b", {"name": "b", "base": "quick", "fit_check": None})
        self.set_progress("b")
        out = self.fit(100)
        self.assertFalse(out["triggered"])
        self.assertIsNone(out["suggest"])

    def test_depth_and_cycle(self):
        prev = "quick"
        for i in range(1, 6):
            self.custom(f"d{i}", {"name": f"d{i}", "base": prev})
            prev = f"d{i}"
        self.assertTrue(self.validate("d5")["ok"])  # 5段
        self.custom("d6", {"name": "d6", "base": "d5"})
        out = self.validate("d6", expect=1)
        self.assertTrue(any("5 段" in e for e in out["profiles"][0]["errors"]))
        self.custom("c1", {"name": "c1", "base": "c2"})
        self.custom("c2", {"name": "c2", "base": "c1"})
        out = self.validate("c1", expect=1)
        self.assertTrue(any("循環" in e for e in out["profiles"][0]["errors"]))

    def test_name_and_description_not_inherited(self):
        self.custom("n", {"name": "n", "base": "quick"})
        out = self.run_cli("describe", "--workspace-root", str(self.ws), "--name", "n").stdout
        self.assertTrue(out.startswith("n"))
        self.assertNotIn("小規模な変更向け", out)


class TestValidationRules(Base):
    def errors(self, name, doc, expect=1):
        self.custom(name, doc)
        out = self.validate(name, expect=expect)
        return out["profiles"][0]["errors"], out["profiles"][0]["warnings"]

    def test_name_rules(self):
        e, _ = self.errors("full", {"name": "full"})
        self.assertTrue(any("組み込み" in x for x in e))
        e, _ = self.errors("x1", {"name": "x2"})
        self.assertTrue(any("ファイル名" in x for x in e))
        e, _ = self.errors("x3", {"name": "X3"})
        self.assertTrue(e)
        d = self.ws / "xddp-profiles"
        (d / "Bad.json").write_text(json.dumps({"name": "Bad"}), encoding="utf-8")
        self.assertFalse(self.validate(expect=1)["ok"])

    def test_unknown_keys_and_values(self):
        for doc in (
            {"name": "k", "extra": 1},
            {"name": "k", "steps": {"7": {}}},
            {"name": "k", "steps": {"4a": {"nope": True}}},
            {"name": "k", "steps": {"4a": {"spo_detail": "tiny"}}},
            {"name": "k", "steps": {"6a": {"light_doc": 1}}},
            {"name": "k", "steps": {"6a": {"review_rounds": 0}}},
            {"name": "k", "steps": {"6a": {"review_rounds": True}}},
            {"name": "k", "steps": {"5": {"run": "skip"}}},
            {"name": "k", "steps": {"2": {"merge_crs": None}}},
        ):
            e, _ = self.errors("k", doc)
            self.assertTrue(e, doc)

    def test_fit_check_rules(self):
        for fc in (
            {"when": "sometimes", "seed_direct_files": 5, "suggest": "full"},
            {"when": "over", "seed_direct_files": -1, "suggest": "full"},
            {"when": "over", "seed_direct_files": 5},
            {"when": "over", "seed_direct_files": 5, "suggest": "nosuch"},
            {"when": "over", "seed_direct_files": 5, "suggest": "f"},
            {"when": "over", "seed_direct_files": 5, "suggest": "full", "x": 1},
        ):
            e, _ = self.errors("f", {"name": "f", "base": "quick", "fit_check": fc})
            self.assertTrue(e, fc)

    def test_direction_rule(self):
        # 今が run・切替先が cross-only の over は通していない向き
        e, _ = self.errors("r", {"name": "r", "fit_check": {"when": "over", "seed_direct_files": 5,
                                                              "suggest": "quick"}})
        self.assertTrue(any("cross-only" in x for x in e))
        # under なら向きは問わない
        self.errors("u", {"name": "u", "fit_check": {"when": "under", "seed_direct_files": 5,
                                                     "suggest": "quick"}}, expect=0)

    def test_warnings(self):
        _, w = self.errors("w", {"name": "w", "steps": {"2": {"review_rounds": 2}}}, expect=0)
        self.assertTrue(any("merge_crs" in x for x in w))
        self.set_progress("w")
        out = self.step("2")
        self.assertEqual(out["STEP_REVIEW_ROUNDS"], "")
        self.assertTrue(out["PROFILE_WARNINGS"])
        (self.ws / "xddp" / "quick").mkdir()
        out = self.validate("quick")
        self.assertTrue(any("CR フォルダ" in x for x in out["profiles"][0]["warnings"]))


class TestSnapshot(Base):
    def test_snapshot_is_used_after_definition_changes(self):
        self.custom("mine", {"name": "mine", "base": "quick", "steps": {"9": {"light_review": False}}})
        self.set_progress("mine")
        out = self.snapshot("mine")
        self.assertFalse(out["same"])  # 写しが無い
        self.assertEqual(out["old_name"], "mine")
        self.assertEqual(out["changes"], [])
        snap = json.loads((self.cr / "profile.json").read_text(encoding="utf-8"))
        self.assertNotIn("base", snap)
        self.assertEqual(snap["fit_check"]["suggest_profile"]["fit_check"]["suggest"], "quick")
        self.assertNotIn("suggest_profile", snap["fit_check"]["suggest_profile"]["fit_check"])
        # 定義を書き換えても消しても、写しの値のまま
        self.custom("mine", {"name": "mine", "steps": {"9": {"light_review": True}}})
        self.assertFalse(self.step("9")["STEP_LIGHT_REVIEW"])
        (self.ws / "xddp-profiles" / "mine.json").unlink()
        out = self.step("4a")
        self.assertEqual(out["STEP_SPO_DETAIL"], "brief")
        self.assertEqual(out["PROFILE_WARNINGS"], [])
        self.assertTrue(self.fit(6)["defer_step5"])

    def test_same_and_dry_run(self):
        self.set_progress("quick")
        self.snapshot("quick")
        out = self.snapshot("quick", "--dry-run")
        self.assertTrue(out["same"])
        self.assertFalse(out["written"])
        out = self.snapshot("full", "--dry-run")
        self.assertFalse(out["same"])
        self.assertEqual(out["old_name"], "quick")
        self.assertTrue(out["changes"])
        self.assertEqual(json.loads((self.cr / "profile.json").read_text(encoding="utf-8"))["name"], "quick")
        # 同じ名前でも中身が変われば same は false
        self.custom("q2", {"name": "q2", "base": "quick"})
        self.snapshot("q2")
        self.custom("q2", {"name": "q2", "base": "quick", "steps": {"9": {"light_review": False}}})
        out = self.snapshot("q2", "--dry-run")
        self.assertEqual(out["old_name"], "q2")
        self.assertFalse(out["same"])
        self.assertEqual(len(out["changes"]), 1)

    def test_invalid_definition_is_not_written(self):
        self.custom("bad", {"name": "bad", "steps": {"4a": {"x": 1}}})
        out = self.snapshot("bad", expect=1)
        self.assertFalse(out["ok"])
        self.assertFalse((self.cr / "profile.json").exists())


if __name__ == "__main__":
    unittest.main()
