import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import xddp_config as mod  # noqa: E402

MINIMAL_CONFIG = """# XDDP プロジェクト設定

```
XDDP_DIR: xddp
```

```
REPOS:
  repo-a: ../repo-a
  repo-b: ../repo-b
```
"""

FULL_CONFIG = """# XDDP プロジェクト設定

```
XDDP_DIR: my-xddp
DOCS_DIR: my-docs
```

```
DEVELOPMENT_MODE: new
CR_PROFILE: quick
```

```
REPOS:
  repo-a: ../repo-a
```

```
SPECOUT_EXCLUDE_PATTERNS: tests/,vendor/
SPECOUT_INCLUDE_EXTENSIONS: .py
SPECOUT_MAX_WAVE_DEPTH: 5
```

```
SPECOUT_BACKEND: rg
SPECOUT_BACKEND.repo-a: ctags
```

```
VERIFY_LINT_COMMAND: ruff check .
VERIFY_LINT_COMMAND.repo-a: golangci-lint run
VERIFY_TOOL_TIMEOUT_SEC: 120
```

```
VCS_TYPE: bogus
VCS_AUTO_BRANCH: false
```

```
TEST_FRAMEWORK_REPOS:
  repo-a: pytest
```

```
# 1エントリの例（コメントのため無視される）:
# REPOS:
#   my-app: ../my-app
# SPECOUT_MAX_AFFECTED_FILES: 999
```
"""


class ParseRawTestCase(unittest.TestCase):
    def test_parses_simple_and_nested_keys(self):
        raw = mod.parse_raw(MINIMAL_CONFIG)
        self.assertEqual(raw["XDDP_DIR"], "xddp")
        self.assertEqual(raw["REPOS"], {"repo-a": "../repo-a", "repo-b": "../repo-b"})

    def test_ignores_commented_lines(self):
        raw = mod.parse_raw(FULL_CONFIG)
        self.assertNotIn("SPECOUT_MAX_AFFECTED_FILES", raw)
        # コメント化された REPOS: ブロックが実値を上書きしていないこと
        self.assertEqual(raw["REPOS"], {"repo-a": "../repo-a"})

    def test_parses_dot_suffix_override_keys(self):
        raw = mod.parse_raw(FULL_CONFIG)
        self.assertEqual(raw["SPECOUT_BACKEND.repo-a"], "ctags")
        self.assertEqual(raw["VERIFY_LINT_COMMAND.repo-a"], "golangci-lint run")


class BuildBundleTestCase(unittest.TestCase):
    def test_defaults_when_config_minimal(self):
        raw = mod.parse_raw(MINIMAL_CONFIG)
        bundle, warnings = mod.build_bundle(raw, Path("/ws"))
        self.assertEqual(bundle["XDDP_DIR"], "xddp")
        self.assertEqual(bundle["DOCS_DIR"], "baseline_docs")
        self.assertEqual(bundle["DEVELOPMENT_MODE"], "change")
        self.assertEqual(bundle["CR_PROFILE"], "full")
        self.assertEqual(bundle["MIN_COVERAGE"], 80)
        self.assertEqual(bundle["VCS_TYPE"], "auto")
        self.assertEqual(bundle["VCS_AUTO_BRANCH"], True)
        self.assertEqual(bundle["REPOS_KEYS"], ["repo-a", "repo-b"])
        self.assertTrue(bundle["IS_MULTI"])
        self.assertEqual(bundle["DOCS"], str(Path("/ws") / "baseline_docs"))
        self.assertEqual(warnings, [])

    def test_alias_output_names(self):
        raw = mod.parse_raw(FULL_CONFIG)
        bundle, _ = mod.build_bundle(raw, Path("/ws"))
        self.assertEqual(bundle["EXCLUDE_PATTERNS"], "tests/,vendor/")
        self.assertEqual(bundle["INCLUDE_EXTENSIONS"], ".py")
        self.assertEqual(bundle["MAX_WAVE_DEPTH"], 5)
        self.assertNotIn("SPECOUT_EXCLUDE_PATTERNS", bundle)
        self.assertNotIn("SPECOUT_INCLUDE_EXTENSIONS", bundle)
        self.assertNotIn("SPECOUT_MAX_WAVE_DEPTH", bundle)

    def test_repo_override_dicts(self):
        raw = mod.parse_raw(FULL_CONFIG)
        bundle, _ = mod.build_bundle(raw, Path("/ws"))
        self.assertEqual(bundle["SPECOUT_BACKEND"], "rg")
        self.assertEqual(bundle["SPECOUT_BACKEND_OVERRIDES"], {"repo-a": "ctags"})
        self.assertEqual(bundle["VERIFY_LINT_COMMAND_OVERRIDES"], {"repo-a": "golangci-lint run"})
        self.assertEqual(bundle["VERIFY_BUILD_COMMAND_OVERRIDES"], {})
        self.assertEqual(bundle["VERIFY_TOOL_TIMEOUT_SEC"], 120)

    def test_invalid_vcs_type_falls_back_to_none_with_warning(self):
        raw = mod.parse_raw(FULL_CONFIG)
        bundle, warnings = mod.build_bundle(raw, Path("/ws"))
        self.assertEqual(bundle["VCS_TYPE"], "none")
        self.assertTrue(any("VCS_TYPE" in w for w in warnings))

    def test_specout_seed_gate_default_and_override(self):
        bundle, _ = mod.build_bundle(mod.parse_raw(MINIMAL_CONFIG), Path("/ws"))
        self.assertEqual(bundle["SPECOUT_SEED_GATE"], "true")
        raw = mod.parse_raw(MINIMAL_CONFIG + "\n```\nSPECOUT_SEED_GATE: false\n```\n")
        bundle, _ = mod.build_bundle(raw, Path("/ws"))
        self.assertEqual(bundle["SPECOUT_SEED_GATE"], "false")
        self.assertIn("SPECOUT_SEED_GATE", [d["key"] for d in mod.KEY_DOCS])

    def test_specout_slicer_keys_defaults_and_docs(self):
        bundle, _ = mod.build_bundle(mod.parse_raw(MINIMAL_CONFIG), Path("/ws"))
        expected = {
            "SPECOUT_WAVE_HIT_BUDGET": 10000, "SPECOUT_LLM_HIT_BUDGET": 160, "SPECOUT_SLICE": "auto",
            "SPECOUT_SLICE_IGNORE_CALLS": "", "SPECOUT_SLICE_H_AS": "auto", "SPECOUT_SLICE_PYTHON_BIN": "",
        }
        documented = [d["key"] for d in mod.KEY_DOCS]
        for key, value in expected.items():
            self.assertEqual(bundle[key], value, key)
            self.assertIn(key, documented)
        raw = mod.parse_raw(MINIMAL_CONFIG + "\n```\nSPECOUT_WAVE_HIT_BUDGET: 3000\nSPECOUT_SLICE: off\n```\n")
        bundle, _ = mod.build_bundle(raw, Path("/ws"))
        self.assertEqual(bundle["SPECOUT_WAVE_HIT_BUDGET"], 3000)
        self.assertEqual(bundle["SPECOUT_SLICE"], "off")

    def test_specout_callslot_keys_defaults_and_docs(self):
        bundle, _ = mod.build_bundle(mod.parse_raw(MINIMAL_CONFIG), Path("/ws"))
        documented = [d["key"] for d in mod.KEY_DOCS]
        for key, value in {"SPECOUT_CALLSLOT_MAX_PER_FIELD": 30, "SPECOUT_CALLSLOT_MAX_WAVE_DEPTH": 2}.items():
            self.assertEqual(bundle[key], value, key)
            self.assertIn(key, documented)
        raw = mod.parse_raw(MINIMAL_CONFIG + "\n```\nSPECOUT_CALLSLOT_MAX_PER_FIELD: 0\nSPECOUT_CALLSLOT_MAX_WAVE_DEPTH: 3\n```\n")
        bundle, _ = mod.build_bundle(raw, Path("/ws"))
        self.assertEqual(bundle["SPECOUT_CALLSLOT_MAX_PER_FIELD"], 0)
        self.assertEqual(bundle["SPECOUT_CALLSLOT_MAX_WAVE_DEPTH"], 3)
        bundle, warnings = mod.build_bundle({"SPECOUT_CALLSLOT_MAX_PER_FIELD": "many"}, Path("/ws"))
        self.assertEqual(bundle["SPECOUT_CALLSLOT_MAX_PER_FIELD"], 30)
        self.assertTrue(any("SPECOUT_CALLSLOT_MAX_PER_FIELD" in w for w in warnings))

    def test_specout_doc_keys_are_removed(self):
        bundle, _ = mod.build_bundle(mod.parse_raw(MINIMAL_CONFIG), Path("/ws"))
        documented = [d["key"] for d in mod.KEY_DOCS]
        for key in ("SPECOUT_DOC_LINE_BUDGET", "SPECOUT_DOC_MAX_MODULES", "SPECOUT_DOC_PARALLEL"):
            self.assertNotIn(key, bundle)
            self.assertNotIn(key, documented)

    def test_max_wave_depth_default_is_six(self):
        bundle, _ = mod.build_bundle(mod.parse_raw(MINIMAL_CONFIG), Path("/ws"))
        self.assertEqual(bundle["MAX_WAVE_DEPTH"], 6)

    def test_bool_key_false(self):
        raw = mod.parse_raw(FULL_CONFIG)
        bundle, _ = mod.build_bundle(raw, Path("/ws"))
        self.assertEqual(bundle["VCS_AUTO_BRANCH"], False)

    def test_test_framework_repos_dict(self):
        raw = mod.parse_raw(FULL_CONFIG)
        bundle, _ = mod.build_bundle(raw, Path("/ws"))
        self.assertEqual(bundle["TEST_FRAMEWORK_REPOS"], {"repo-a": "pytest"})

    def test_invalid_int_falls_back_to_default_with_warning(self):
        raw = {"MIN_COVERAGE": "not-a-number"}
        bundle, warnings = mod.build_bundle(raw, Path("/ws"))
        self.assertEqual(bundle["MIN_COVERAGE"], 80)
        self.assertTrue(any("MIN_COVERAGE" in w for w in warnings))


class CliTestCase(unittest.TestCase):
    def test_load_exit_3_when_config_not_found(self):
        with tempfile.TemporaryDirectory() as tmp:
            parser = mod.build_parser()
            args = parser.parse_args(["load", "--start-dir", tmp])
            with self.assertRaises(SystemExit) as cm:
                args.func(args)
            self.assertEqual(cm.exception.code, 3)

    def test_load_finds_config_upward_and_prints_json(self):
        import io
        from contextlib import redirect_stdout

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "xddp.config.md").write_text(MINIMAL_CONFIG, encoding="utf-8")
            sub = root / "repo-a" / "src"
            sub.mkdir(parents=True)
            parser = mod.build_parser()
            args = parser.parse_args(["load", "--start-dir", str(sub)])
            buf = io.StringIO()
            with redirect_stdout(buf):
                args.func(args)
            bundle = json.loads(buf.getvalue())
            self.assertEqual(bundle["WORKSPACE_ROOT"], str(root.resolve()))
            self.assertEqual(bundle["REPOS_KEYS"], ["repo-a", "repo-b"])

    def test_list_keys_does_not_require_config_file(self):
        import io
        from contextlib import redirect_stdout

        parser = mod.build_parser()
        args = parser.parse_args(["load", "--list-keys"])
        buf = io.StringIO()
        with redirect_stdout(buf):
            args.func(args)
        keys = json.loads(buf.getvalue())
        self.assertTrue(any(k["key"] == "XDDP_DIR" for k in keys))



class DevelopmentModeTestCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self._tmp.name)
        self.cr = self.ws / "xddp" / "CR-1"

    def tearDown(self):
        self._tmp.cleanup()

    def config(self, mode):
        (self.ws / "xddp.config.md").write_text(f"```\nDEVELOPMENT_MODE: {mode}\n```\n", encoding="utf-8")

    def progress(self, mode_line):
        self.cr.mkdir(parents=True, exist_ok=True)
        (self.cr / "progress.md").write_text(
            "**CR番号：** CR-1  \n**CRプロファイル：** full  \n" + mode_line + "**開始日：** 2026-12-06  \n",
            encoding="utf-8")

    def resolve(self):
        return mod.resolve_dev_mode(self.ws, self.cr)

    def test_build_bundle_accepts_defect(self):
        raw = mod.parse_raw("```\nDEVELOPMENT_MODE: defect\n```\n")
        bundle, warnings = mod.build_bundle(raw, Path("/ws"))
        self.assertEqual(bundle["DEVELOPMENT_MODE"], "defect")
        self.assertFalse(any("DEVELOPMENT_MODE" in w for w in warnings))

    def test_build_bundle_invalid_value_falls_back_to_change(self):
        raw = mod.parse_raw("```\nDEVELOPMENT_MODE: port\n```\n")
        bundle, warnings = mod.build_bundle(raw, Path("/ws"))
        self.assertEqual(bundle["DEVELOPMENT_MODE"], "change")
        self.assertTrue(any("DEVELOPMENT_MODE" in w for w in warnings))

    def test_progress_line_wins(self):
        self.config("new")
        self.progress("**開発モード：** defect  \n")
        self.assertEqual(self.resolve(), {"DEVELOPMENT_MODE": "defect", "SOURCE": "progress", "WARNINGS": []})

    def test_no_line_uses_config(self):
        self.config("new")
        self.progress("")
        self.assertEqual(self.resolve(), {"DEVELOPMENT_MODE": "new", "SOURCE": "config", "WARNINGS": []})

    def test_invalid_line_falls_back_to_config_with_warning(self):
        self.config("new")
        self.progress("**開発モード：** fix  \n")
        out = self.resolve()
        self.assertEqual((out["DEVELOPMENT_MODE"], out["SOURCE"]), ("new", "config"))
        self.assertEqual(len(out["WARNINGS"]), 1)

    def test_invalid_config_falls_back_to_change_with_warning(self):
        self.config("port")
        out = self.resolve()
        self.assertEqual((out["DEVELOPMENT_MODE"], out["SOURCE"]), ("change", "default"))
        self.assertEqual(len(out["WARNINGS"]), 1)

    def test_no_config_no_progress(self):
        self.assertEqual(self.resolve(), {"DEVELOPMENT_MODE": "change", "SOURCE": "default", "WARNINGS": []})

    def test_unreadable_progress_warns_and_continues(self):
        self.config("new")
        self.cr.mkdir(parents=True)
        (self.cr / "progress.md").write_bytes(b"\xff\xfe\x00bad")
        out = self.resolve()
        self.assertEqual((out["DEVELOPMENT_MODE"], out["SOURCE"]), ("new", "config"))
        self.assertEqual(len(out["WARNINGS"]), 1)

    def test_cli_exit_0_without_config(self):
        import subprocess
        p = subprocess.run([sys.executable, str(Path(mod.__file__)), "cr-mode",
                            "--workspace-root", str(self.ws), "--cr-path", str(self.cr)],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(json.loads(p.stdout)["DEVELOPMENT_MODE"], "change")

    def test_cli_missing_cr_path_is_usage_error(self):
        import subprocess
        p = subprocess.run([sys.executable, str(Path(mod.__file__)), "cr-mode",
                            "--workspace-root", str(self.ws)], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)


if __name__ == "__main__":
    unittest.main()
