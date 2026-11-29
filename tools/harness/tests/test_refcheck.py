#!/usr/bin/env python3
"""test_refcheck.py — refcheck の検査A〜I 検出ロジックの unittest（トークン0）。

正例（実リポジトリ = 現状クリーン）と異常系フィクスチャ（tests/fixtures/badrepo）で
各検査の検出・非検出を固定する。検査I は一時ディレクトリに git リポジトリを作って確かめる。
"""
import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import refcheck  # noqa: E402

FIXTURES = Path(__file__).resolve().parent / "fixtures"
BADREPO = FIXTURES / "badrepo"
# 実リポジトリルート（tools/harness/tests → 3つ上）
REPO_ROOT = Path(__file__).resolve().parents[3]


def _errors(vs):
    return [v for v in vs if v["severity"] == "error"]


def _warnings(vs):
    return [v for v in vs if v["severity"] == "warning"]


def _msgs(vs, check=None, severity=None):
    return [v["message"] for v in vs
            if (check is None or v["check"] == check)
            and (severity is None or v["severity"] == severity)]


class TestNormalizeHeading(unittest.TestCase):
    def test_strips_trailing_parenthetical(self):
        self.assertEqual(
            refcheck.normalize_heading("## Regenerate CRS Excel (UR-016)"),
            "Regenerate CRS Excel")

    def test_strips_fullwidth_parenthetical(self):
        self.assertEqual(
            refcheck.normalize_heading("## レビュー（最大 N 回）"), "レビュー")

    def test_plain_heading_unchanged(self):
        self.assertEqual(refcheck.normalize_heading("## Load Config"), "Load Config")


class TestCheckA(unittest.TestCase):
    def setUp(self):
        self.vs = refcheck.run(BADREPO, checks="A")

    def test_detects_missing_heading(self):
        errs = _errors(self.vs)
        self.assertTrue(any("Missing Heading" in m for m in _msgs(errs, "A")),
                        f"got: {_msgs(errs, 'A')}")

    def test_resolves_good_and_normalized_headings(self):
        # "Good Heading" と正規化一致する "Numbered Section (X-01)" は違反にならない
        self.assertFalse(any("Good Heading" in m for m in _msgs(self.vs, "A")))
        self.assertFalse(any("Numbered Section" in m for m in _msgs(self.vs, "A")))


class TestCheckB(unittest.TestCase):
    def setUp(self):
        self.vs = refcheck.run(BADREPO, checks="B")

    def test_missing_agent_is_error(self):
        self.assertTrue(
            any("demo-missing-agent" in m for m in _msgs(_errors(self.vs), "B")))

    def test_name_frontmatter_mismatch_is_error(self):
        self.assertTrue(
            any("demo-wrongname" in m or "demo-badname-agent" in m
                for m in _msgs(_errors(self.vs), "B")))

    def test_skill_name_frontmatter_mismatch_is_error(self):
        self.assertTrue(
            any("demo-skill-wrongname" in m or "demo.badname" in m
                for m in _msgs(_errors(self.vs), "B")))

    def test_skill_name_frontmatter_match_is_not_error(self):
        # demo.skill / demo.common は name: がディレクトリ名と完全一致するフィクスチャ。
        # メッセージ文字列のフィルタではなく、対象関数を該当パスに限定して直接呼び出し、
        # 戻り値が空リストであることを直接確認する（検査が実際に発火した上で
        # 「合格」を返していることを保証し、未配線でも通ってしまう空虚な検査を避ける）。
        good_paths = [p for p in refcheck.discover_skill_md(BADREPO / "ClaudeCode/.claude/skills")
                      if p.name == "SKILL.md" and p.parent.name in ("demo.skill", "demo.common")]
        self.assertEqual(len(good_paths), 2)
        self.assertEqual(
            refcheck.check_skill_name_frontmatter(good_paths, BADREPO), [])

    def test_skill_name_frontmatter_missing_is_warning_not_error(self):
        self.assertTrue(
            any("demo.noname" in m for m in _msgs(_warnings(self.vs), "B")))
        self.assertFalse(
            any("demo.noname" in m for m in _msgs(_errors(self.vs), "B")))

    def test_unknown_key_is_warning_not_error(self):
        self.assertTrue(
            any("BOGUS_KEY" in m for m in _msgs(_warnings(self.vs), "B")))
        self.assertFalse(
            any("BOGUS_KEY" in m for m in _msgs(_errors(self.vs), "B")))


class TestCheckBFixerParams(unittest.TestCase):
    """検査B の FIXER_PARAMS の照合（check_b_fixer_params）。"""

    AGENT_FULL = (
        "---\nname: demo-fixer\n---\n"
        "### Inputs (provided by the caller)\n"
        "- `CR_NUMBER`\n"
        "- `TODAY`\n"
        "### Optional Inputs\n"
        "- `REVIEW_FILE` (optional): review\n"
        "- `FIX_STRATEGY` (optional): strategy\n"
        "- `ADDITIONAL_FIXES` (optional): fixes\n"
        "- `DIGEST_REF` (optional): digest\n"
    )

    def _run(self, skill_text: str, agent_text: str | None = None):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            agents = root / "agents"
            agents.mkdir()
            (agents / "demo-fixer.md").write_text(
                agent_text if agent_text is not None else self.AGENT_FULL, encoding="utf-8")
            skill = root / "skills" / "demo" / "SKILL.md"
            skill.parent.mkdir(parents=True)
            skill.write_text(skill_text, encoding="utf-8")
            return refcheck.check_b_fixer_params([skill], agents, root)

    def _skill(self, params: str, lets: str = "") -> str:
        return (
            lets
            + "Read review-loop.md, apply \"## Review Loop\" with:\n"
            + "  FIXER_AGENT: demo-fixer\n"
            + "  FIXER_PARAMS:\n"
            + params
            + "  PROGRESS_CR_PATH: {CR_PATH}\n"
        )

    def test_defined_keys_pass(self):
        vs = self._run(self._skill(
            "    CR_NUMBER: {CR}\n    REVIEW_FILE: {R}\n"
            "    （要約がある場合のみ追加）DIGEST_REF: {D}\n"))
        self.assertEqual(vs, [])

    def test_undefined_key_is_error(self):
        vs = self._run(self._skill("    CR_NUMBER: {CR}\n    BOGUS_FIX_KEY: x\n"))
        self.assertTrue(any("BOGUS_FIX_KEY" in m for m in _msgs(_errors(vs), "B")))

    def test_undefined_conditional_key_is_error(self):
        vs = self._run(self._skill("    （ある場合のみ追加）BOGUS_COND_KEY: x\n"))
        self.assertTrue(any("BOGUS_COND_KEY" in m for m in _msgs(_errors(vs), "B")))

    def test_block_ends_at_outer_indent(self):
        # PROGRESS_CR_PATH は FIXER_PARAMS と同じインデントなので照合しない
        vs = self._run(self._skill("    CR_NUMBER: {CR}\n"))
        self.assertFalse(any("PROGRESS_CR_PATH" in m for m in _msgs(vs, "B")))

    def test_expand_uses_let_block(self):
        lets = "Let `SHARED` =\n  CR_NUMBER: {CR}\n  BOGUS_SHARED_KEY: x\n（説明）\n\n"
        vs = self._run(self._skill("    {SHARED を展開}\n", lets))
        errs = _msgs(_errors(vs), "B")
        self.assertTrue(any("BOGUS_SHARED_KEY" in m for m in errs))
        self.assertFalse(any("CR_NUMBER" in m for m in errs))

    def test_expand_with_selection_uses_let_block(self):
        lets = "Let `PATHS` =\n  TODAY: x\n\n"
        vs = self._run(self._skill("    {PATHS の TODAY を展開}\n", lets))
        self.assertEqual(vs, [])

    def test_expand_without_let_is_warning(self):
        vs = self._run(self._skill("    {MISSING_SHARED を展開}\n"))
        self.assertTrue(any("MISSING_SHARED" in m for m in _msgs(_warnings(vs), "B")))
        self.assertEqual(_errors(vs), [])

    def test_agent_without_review_loop_keys_is_error(self):
        agent = self.AGENT_FULL.replace("- `FIX_STRATEGY` (optional): strategy\n", "").replace(
            "- `ADDITIONAL_FIXES` (optional): fixes\n", "")
        vs = self._run(self._skill("    CR_NUMBER: {CR}\n"), agent)
        errs = _msgs(_errors(vs), "B")
        self.assertTrue(any("FIX_STRATEGY" in m for m in errs))
        self.assertTrue(any("ADDITIONAL_FIXES" in m for m in errs))

    def test_missing_agent_is_error(self):
        vs = self._run(self._skill("    CR_NUMBER: {CR}\n").replace("demo-fixer", "demo-nofixer"))
        self.assertTrue(any("demo-nofixer" in m for m in _msgs(_errors(vs), "B")))

    def test_real_repo_has_no_fixer_params_findings(self):
        skills = refcheck.discover_skill_md(REPO_ROOT / "ClaudeCode/.claude/skills")
        vs = refcheck.check_b_fixer_params(skills, REPO_ROOT / "ClaudeCode/.claude/agents", REPO_ROOT)
        self.assertEqual(vs, [])


class TestCheckC(unittest.TestCase):
    def setUp(self):
        self.vs = refcheck.run(BADREPO, checks="C")

    def test_unmentioned_control_placeholder_warned(self):
        self.assertTrue(
            any("UNMENTIONED_CTRL" in m for m in _msgs(_warnings(self.vs), "C")))

    def test_domain_examples_excluded(self):
        joined = " ".join(_msgs(self.vs, "C"))
        self.assertNotIn("{DB}", joined)
        self.assertNotIn("{GPIO}", joined)

    def test_check_c_never_errors(self):
        self.assertEqual(_errors(refcheck.run(BADREPO, checks="C")), [])


class TestCheckD(unittest.TestCase):
    def setUp(self):
        skills_dir = BADREPO / "ClaudeCode/.claude/skills"
        skill_files = refcheck.discover_skill_md(skills_dir)
        # フィクスチャスクリプト名を対象集合に注入
        self.vs = refcheck.check_d_script_wiring(
            skill_files, skills_dir, BADREPO,
            deterministic_scripts={"demo_tool.py"})

    def test_undefined_subcommand_is_error(self):
        self.assertTrue(
            any("bogus-sub" in m for m in _msgs(_errors(self.vs), "D")),
            f"got: {_msgs(self.vs, 'D')}")

    def test_undefined_flag_is_error(self):
        self.assertTrue(
            any("--badflag" in m for m in _msgs(_errors(self.vs), "D")))

    def test_valid_calls_not_flagged(self):
        # run --path/--mode・stat --path は有効なので違反にならない
        for m in _msgs(self.vs, "D"):
            self.assertNotIn("未定義フラグ --mode", m)
            self.assertNotIn("未定義フラグ --path", m)


REVIEWERREPO = FIXTURES / "reviewerrepo"


class TestCheckEReviewerChecklists(unittest.TestCase):
    """検査E: reviewer チェックリストの実在・構造整合。"""

    @classmethod
    def setUpClass(cls):
        cls.vs = refcheck.run(REVIEWERREPO, checks="E")

    def test_missing_checklist_file_is_error(self):
        self.assertTrue(any("SPO.md が無い" in m
                            for m in _msgs(self.vs, "E", "error")))

    def test_missing_required_heading_is_error(self):
        self.assertTrue(any("Primary Checklist" in m
                            for m in _msgs(self.vs, "E", "error")))

    def test_downstream_origin_mismatch_is_error(self):
        self.assertTrue(any("一致しない" in m
                            for m in _msgs(self.vs, "E", "error")))

    def test_missing_downstream_heading_is_error(self):
        self.assertTrue(any("次工程チェックリストを持つ型だが" in m
                            for m in _msgs(self.vs, "E", "error")))

    def test_stray_file_is_warning_not_error(self):
        self.assertTrue(any("STRAY" in v["file"]
                            for v in self.vs if v["severity"] == "warning"))
        self.assertFalse(any("STRAY" in v["file"]
                             for v in self.vs if v["severity"] == "error"))

    def test_valid_file_not_flagged(self):
        self.assertFalse(any("ANA.md" in v["file"] for v in self.vs))

    def test_noop_when_reviewer_agent_absent(self):
        self.assertEqual(refcheck.run(BADREPO, checks="E"), [])


class TestCheckF(unittest.TestCase):
    """検査F: デプロイ対象における設計根拠・変更履歴記述の検出。"""

    def _write(self, root: Path, rel: str, content: str) -> Path:
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        return p

    def test_detects_plan_reference_as_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            f = self._write(root, "ClaudeCode/.claude/skills/demo.skill/SKILL.md",
                            "See PLAN-20260913 for details.\n")
            vs = refcheck.check_f_history_leakage([f], root)
            self.assertTrue(any(v["severity"] == "error" and "PLAN-" in v["message"]
                                for v in vs), vs)

    def test_detects_old_step_reference_as_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            f = self._write(root, "ClaudeCode/.claude/skills/demo.skill/SKILL.md",
                            "旧 Step A did something that is now removed.\n")
            vs = refcheck.check_f_history_leakage([f], root)
            self.assertTrue(any(v["severity"] == "error" for v in vs), vs)

    def test_history_phrase_is_warning_only_and_does_not_fail_exit_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            f = self._write(root, "ClaudeCode/.claude/skills/demo.skill/SKILL.md",
                            "従来は手動で行っていた。\n")
            vs = refcheck.check_f_history_leakage([f], root)
            self.assertTrue(any(v["severity"] == "warning" for v in vs), vs)
            self.assertFalse(any(v["severity"] == "error" for v in vs), vs)

    def test_templates_dir_excluded(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            f = self._write(root, "ClaudeCode/.claude/skills/demo.skill/templates/t.md",
                            "PLAN-20260913 example content.\n")
            vs = refcheck.check_f_history_leakage([f], root)
            self.assertEqual(vs, [])

    def test_scripts_dir_excluded(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            f = self._write(root, "ClaudeCode/.claude/skills/demo.skill/scripts/notes.md",
                            "PLAN-20260913 internal note.\n")
            vs = refcheck.check_f_history_leakage([f], root)
            self.assertEqual(vs, [])

    def test_plan_review_skill_excluded(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            f = self._write(root, "ClaudeCode/.claude/skills/xddp-plan-review/SKILL.md",
                            "Example: PLAN-20260531-foo.md\n")
            vs = refcheck.check_f_history_leakage([f], root)
            self.assertEqual(vs, [])

    def test_adr_reference_not_flagged(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            f = self._write(root, "ClaudeCode/.claude/skills/demo.skill/SKILL.md",
                            "設計根拠は ADR-0016 を参照。\n")
            vs = refcheck.check_f_history_leakage([f], root)
            self.assertEqual(vs, [])

    def test_run_default_checks_include_f(self):
        self.assertIn("F", "ABCDEF")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write(root, "ClaudeCode/.claude/skills/demo.skill/SKILL.md",
                        "See PLAN-20260913 for details.\n")
            vs = refcheck.run(root)
            self.assertTrue(any(v["check"] == "F" for v in vs), vs)


class TestCheckG(unittest.TestCase):
    """検査G: xddp-common/procedures/ と「## Procedures Index」の整合。"""

    def _write(self, root: Path, rel: str, content: str) -> Path:
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        return p

    def _base_skill_md(self, indexed_items: str) -> str:
        return (
            "---\ndescription: demo\n---\n\n# XDDP Common Logic\n\n"
            "## Load Config\n\nbody\n\n"
            "## Procedures Index\n\n"
            f"{indexed_items}\n"
        )

    def test_missing_from_index_is_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write(root, "ClaudeCode/.claude/skills/xddp-common/SKILL.md",
                        self._base_skill_md(""))
            self._write(root, "ClaudeCode/.claude/skills/xddp-common/procedures/foo-bar.md",
                        "# Foo Bar\n\n> scope note\n\n## Foo Bar\n\nbody\n")
            vs = refcheck.check_g_procedures_index(root)
            self.assertTrue(any("foo-bar.md" in v["message"] and "記載されていない" in v["message"]
                                for v in vs), vs)

    def test_stale_index_entry_is_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write(root, "ClaudeCode/.claude/skills/xddp-common/SKILL.md",
                        self._base_skill_md("- `ghost.md` — Ghost: not real"))
            (root / "ClaudeCode/.claude/skills/xddp-common/procedures").mkdir(parents=True)
            vs = refcheck.check_g_procedures_index(root)
            self.assertTrue(any("ghost.md" in v["message"] and "実在しない" in v["message"]
                                for v in vs), vs)

    def test_multiple_h2_headings_is_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write(root, "ClaudeCode/.claude/skills/xddp-common/SKILL.md",
                        self._base_skill_md("- `foo-bar.md` — Foo Bar: desc"))
            self._write(root, "ClaudeCode/.claude/skills/xddp-common/procedures/foo-bar.md",
                        "# Foo Bar\n\n> scope\n\n## Foo Bar\n\nbody\n\n## Extra Heading\n\nmore\n")
            vs = refcheck.check_g_procedures_index(root)
            self.assertTrue(any("1ファイル1見出し" in v["message"] for v in vs), vs)

    def test_filename_mismatch_is_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write(root, "ClaudeCode/.claude/skills/xddp-common/SKILL.md",
                        self._base_skill_md("- `wrong-name.md` — Foo Bar: desc"))
            self._write(root, "ClaudeCode/.claude/skills/xddp-common/procedures/wrong-name.md",
                        "# Foo Bar\n\n> scope\n\n## Foo Bar\n\nbody\n")
            vs = refcheck.check_g_procedures_index(root)
            self.assertTrue(any("kebab-case" in v["message"] for v in vs), vs)

    def test_clean_case_no_violations(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write(root, "ClaudeCode/.claude/skills/xddp-common/SKILL.md",
                        self._base_skill_md("- `foo-bar.md` — Foo Bar: desc"))
            self._write(root, "ClaudeCode/.claude/skills/xddp-common/procedures/foo-bar.md",
                        "# Foo Bar\n\n> scope\n\n## Foo Bar\n\nbody\n")
            vs = refcheck.check_g_procedures_index(root)
            self.assertEqual(vs, [])

    def test_no_index_heading_but_files_exist_is_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write(root, "ClaudeCode/.claude/skills/xddp-common/SKILL.md",
                        "---\ndescription: demo\n---\n\n## Load Config\n\nbody\n")
            self._write(root, "ClaudeCode/.claude/skills/xddp-common/procedures/foo-bar.md",
                        "# Foo Bar\n\n> scope\n\n## Foo Bar\n\nbody\n")
            vs = refcheck.check_g_procedures_index(root)
            self.assertTrue(any("Procedures Index」が無い" in v["message"] for v in vs), vs)


class TestCheckH(unittest.TestCase):
    """検査H: code-knowledge の宛先のパスを宛先ルーティング表以外が書いていないか。"""

    def _check(self, rel: str, content: str):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            p = root / "ClaudeCode/.claude" / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding="utf-8")
            return refcheck.check_h_knowledge_paths([p], root)

    def test_detects_copied_paths(self):
        for line in ("`{KNOW_DIR}/code-knowledge/_flows/{DOMAIN}-{VAR_NAME}-callgraph.md`",
                     "`{KNOW}/_flows/{DOMAIN}-{FLOW_NAME}-sequence.md`",
                     "`{KNOW}/{MODULE}/constraints.md` に書く",
                     "| 2.4 | 常に | 軸2 | `_constants/{DOMAIN}-constants.md` |"):
            with self.subTest(line=line):
                vs = self._check("skills/demo/SKILL.md", line + "\n")
                self.assertEqual([v["check"] for v in _errors(vs)], ["H"], vs)

    def test_detects_cochange_path(self):
        line = "`{KNOW}/_cochange/{MODULE}.md` に書く\n"
        vs = self._check("skills/demo/SKILL.md", line)
        self.assertEqual([v["check"] for v in _errors(vs)], ["H"], vs)
        self.assertEqual(self._check("skills/xddp-rules/code-knowledge-boundary.md", line), [])

    def test_ignores_directory_names_boundary_and_templates(self):
        self.assertEqual(self._check("agents/demo.md", "`_structures/` と `_flows/` の直下\n"), [])
        line = "`{KNOW}/_flows/{DOMAIN}-{FLOW_NAME}-sequence.md`\n"
        self.assertEqual(self._check("skills/xddp-rules/code-knowledge-boundary.md", line), [])
        self.assertEqual(self._check("skills/demo/templates/t.md", line), [])


HAS_GIT = shutil.which("git") is not None
SKILL = "ClaudeCode/.claude/skills/demo/SKILL.md"
OTHER = "ClaudeCode/.claude/skills/other/SKILL.md"


def _git_env():
    return {k: v for k, v in os.environ.items() if k not in refcheck.GIT_ENV_DROP}


@unittest.skipUnless(HAS_GIT, "git コマンドが無い")
class TestCheckI(unittest.TestCase):
    """検査I: HEAD から消えた見出しへの参照の残り（warning）。"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name).resolve()

    def tearDown(self):
        self._tmp.cleanup()

    def _git(self, cwd: Path, *args):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                        "-c", "commit.gpgsign=false", *args],
                       cwd=cwd, env=_git_env(), check=True, capture_output=True)

    def _write(self, rel: str, content: str, root=None) -> Path:
        p = (root or self.root) / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        return p

    def _commit(self, files: dict, root=None):
        root = root or self.root
        if not (root / ".git").exists():
            self._git(root, "init", "-q")
        for rel, content in files.items():
            self._write(rel, content, root)
        self._git(root, "add", "-A")
        self._git(root, "commit", "-q", "-m", "base")

    def _run(self, root=None):
        root = root or self.root
        files = sorted((root / "ClaudeCode/.claude/skills").rglob("*.md"))
        return refcheck.check_i_lost_headings(files, root)

    def _main_exit(self):
        with contextlib.redirect_stdout(io.StringIO()):
            return refcheck.main(["--root", str(self.root), "--checks", "I"])

    def test_lost_step_heading_with_reference_is_warning(self):
        self._commit({SKILL: "## Step A: Do\n\n手順10: Step B3 を実行する。\n\n## Step B3: Extract\n\nbody\n"})
        self._write(SKILL, "## Step A: Do\n\n手順10: Step B3 を実行する。\nbody\n")
        vs = self._run()
        self.assertEqual(len(vs), 1, vs)
        self.assertEqual(vs[0]["severity"], "warning")
        self.assertEqual(vs[0]["line"], 3)
        self.assertIn("Step B3", vs[0]["message"])
        # refcheck の exit code は 0（warning のみ）
        self.assertEqual(self._main_exit(), 0)

    def test_renamed_step_heading_not_flagged(self):
        self._commit({SKILL: "## Step A: Generate X\n\nStep A を見る。\n"})
        self._write(SKILL, "## Step A: Generate Y\n\nStep A を見る。\n")
        self.assertEqual(self._run(), [])

    def test_merged_step_headings_not_flagged(self):
        self._commit({SKILL: "## Step C2: a\n\n## Step C3: b\n\nStep C3 を参照。\n"})
        self._write(SKILL, "## Step C2, C3: ab\n\nStep C3 を参照。\n")
        self.assertEqual(self._run(), [])

    def test_heading_and_reference_both_removed_not_flagged(self):
        self._commit({SKILL: "## Step A: x\n\nStep B を参照。\n\n## Step B: y\n"})
        self._write(SKILL, "## Step A: x\n\n参照なし。\n")
        self.assertEqual(self._run(), [])

    def test_lost_plain_heading_with_reference_is_warning(self):
        self._commit({SKILL: "## Load Things\n\nbody\n\n## Use\n\napply \"## Load Things\"\n"})
        self._write(SKILL, "## Use\n\napply \"## Load Things\"\n")
        vs = self._run()
        self.assertEqual(len(vs), 1, vs)
        self.assertIn("## Load Things", vs[0]["message"])

    def test_plain_heading_moved_to_other_file_not_flagged(self):
        self._commit({SKILL: "## Load Things\n\nbody\n\n## Use\n\n`## Load Things` を使う。\n",
                      OTHER: "## Other\n"})
        self._write(SKILL, "## Use\n\n`## Load Things` を使う。\n")
        self._write(OTHER, "## Other\n\n## Load Things\n\nbody\n")
        self.assertEqual(self._run(), [])

    def test_new_file_skipped(self):
        self._commit({OTHER: "## Other\n"})
        self._write(SKILL, "Step Z を参照。\n## Load Things を参照。\n")
        self.assertEqual(self._run(), [])

    def test_heading_in_code_fence_not_a_heading(self):
        # HEAD のフェンスの中の `## Step B3` は見出しではないので、消えても指摘しない
        self._commit({SKILL: "## Step A: x\n\n```\n## Step B3: example\n```\n\nStep B3 を参照。\n"})
        self._write(SKILL, "## Step A: x\n\nStep B3 を参照。\n")
        self.assertEqual(self._run(), [])
        # 作業ツリーのフェンスの中の `## Step B3` は見出しとみなさず、参照として数える
        self._commit({SKILL: "## Step A: x\n\n## Step B3: y\n\nStep B3 を参照。\n"})
        self._write(SKILL, "## Step A: x\n\n```\n## Step B3: y\n```\n\nStep B3 を参照。\n")
        vs = self._run()
        self.assertEqual(len(vs), 1, vs)
        self.assertIn("4行・7行", vs[0]["message"])

    def test_label_boundaries(self):
        self._commit({SKILL: "## Step B3: x\n\n## Step 4: y\n\nStep B3-review と Step 4a と Step 4.5 を参照。\n"})
        self._write(SKILL, "Step B3-review と Step 4a と Step 4.5 を参照。\n")
        self.assertEqual(self._run(), [])

    def test_plain_heading_trailing_parenthetical_normalized(self):
        self._commit({SKILL: "## X (UR-016)\n\nbody\n\n## Use\n\napply \"## X\"\n"})
        self._write(SKILL, "## Use\n\napply \"## X\"\n")
        vs = self._run()
        self.assertEqual(len(vs), 1, vs)

    def test_unchanged_file_not_checked(self):
        self._commit({SKILL: "## Use\n\nStep Q を参照。\n"})
        self.assertEqual(self._run(), [])

    def test_root_is_subdirectory_of_other_repo_skips(self):
        self._commit({"sub/" + SKILL: "## Step B3: x\n\nStep B3 を参照。\n"})
        self._write("sub/" + SKILL, "Step B3 を参照。\n")
        self.assertEqual(self._run(self.root / "sub"), [])

    def test_deleted_file_skipped(self):
        self._commit({SKILL: "## Step B3: x\n\nStep B3 を参照。\n", OTHER: "## Other\n"})
        (self.root / SKILL).unlink()
        self.assertEqual(self._run(), [])
        self.assertEqual(self._main_exit(), 0)


class TestCheckINoRepo(unittest.TestCase):
    """検査I: git リポジトリでなければ（git が無くても）検査I 全体を飛ばす。"""

    def test_not_a_git_repo_skips(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            p = root / SKILL
            p.parent.mkdir(parents=True)
            p.write_text("Step Z を参照。\n", encoding="utf-8")
            self.assertEqual(refcheck.check_i_lost_headings([p], root), [])


class TestDeterministicScripts(unittest.TestCase):
    def test_xddp_config_registered(self):
        self.assertIn("xddp_config.py", refcheck.DETERMINISTIC_SCRIPTS)


class TestRealRepoClean(unittest.TestCase):
    """回帰ガード: 現行リポジトリは refcheck エラー0（参照整合が保たれている）。"""

    def test_no_errors_in_real_repo(self):
        vs = refcheck.run(REPO_ROOT)
        errs = _errors(vs)
        self.assertEqual(
            errs, [],
            "実リポジトリに参照整合エラー: "
            + "; ".join(f"{v['check']} {v['file']}:{v['line']} {v['message']}"
                        for v in errs))


if __name__ == "__main__":
    unittest.main()
