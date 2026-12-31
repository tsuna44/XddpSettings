#!/usr/bin/env python3
"""test_smoke_full.py — smoke_full の純ロジック unittest（LLM 非起動・トークン0）。

構造性質抽出・予算積算・上限判定・ゴールデン照合・--phase 解決・config ロードを検証する。
実 LLM 起動経路（_invoke_phase）はモックせず対象外（3.5 step 0 スパイクで別途確認）。
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import smoke_full as sf  # noqa: E402

# run_phase() の既定保持先（DEBUG_RUNS_ROOT。`{OS の一時ディレクトリ}/xddp-smoke/debug-runs` か
# `SMOKE_DEBUG_RUNS_ROOT`）へテストが書き込まないよう、テストプロセス専用の一時ディレクトリへ
# 差し替える（テスト対象は unittest 用の一時 OS temp が片付けるため放置してよい）。
sf.DEBUG_RUNS_ROOT = Path(tempfile.mkdtemp(prefix="test-debug-runs-"))


class TestBudgetTracker(unittest.TestCase):
    def test_accumulates_cost_and_tokens(self):
        b = sf.BudgetTracker(budget_usd=1.0)
        b.add_response({"usage": {"input_tokens": 100, "output_tokens": 50},
                        "total_cost_usd": 0.2, "_phase": "02"})
        b.add_response({"usage": {"input_tokens": 10, "output_tokens": 5},
                        "total_cost_usd": 0.1, "_phase": "03"})
        snap = b.snapshot()
        self.assertAlmostEqual(snap["total_cost_usd"], 0.3)
        self.assertEqual(snap["input_tokens"], 110)
        self.assertEqual(snap["output_tokens"], 55)
        self.assertEqual(snap["phases_run"], 2)

    def test_raises_when_over_budget(self):
        b = sf.BudgetTracker(budget_usd=0.25)
        b.add_response({"usage": {}, "total_cost_usd": 0.2, "_phase": "02"})
        with self.assertRaises(sf.BudgetExceeded):
            b.add_response({"usage": {}, "total_cost_usd": 0.1, "_phase": "03"})

    def test_can_start_respects_remaining_budget(self):
        b = sf.BudgetTracker(budget_usd=1.0)
        b.add_response({"usage": {}, "total_cost_usd": 0.8, "_phase": "02"})
        self.assertTrue(b.can_start(0.1))
        self.assertFalse(b.can_start(0.5))  # 残0.2 < 0.5

    def test_can_start_respects_max_phases(self):
        b = sf.BudgetTracker(budget_usd=100.0, max_phases=1)
        self.assertTrue(b.can_start(0.1))
        b.add_response({"usage": {}, "total_cost_usd": 0.1, "_phase": "02"})
        self.assertFalse(b.can_start(0.1))  # 工程数上限に到達

    # --- 上限なし（第三者エンドポイント・計測のみ）--------------------------------

    def test_unlimited_never_raises(self):
        b = sf.BudgetTracker(budget_usd=None)
        for _ in range(5):
            b.add_response({"usage": {"input_tokens": 1000, "output_tokens": 500},
                            "total_cost_usd": 99.0, "_phase": "02"})
        self.assertTrue(b.unlimited)
        self.assertAlmostEqual(b.snapshot()["total_cost_usd"], 495.0)  # 積算はする
        self.assertEqual(b.snapshot()["input_tokens"], 5000)

    def test_unlimited_still_respects_max_phases(self):
        """USD 上限を外しても工程数上限は暴走防止として効く。"""
        b = sf.BudgetTracker(budget_usd=None, max_phases=2)
        self.assertTrue(b.can_start(0.1))
        b.add_response({"usage": {}, "_phase": "02"})
        b.add_response({"usage": {}, "_phase": "03"})
        self.assertFalse(b.can_start(0.1))

    def test_unlimited_snapshot_is_json_serializable(self):
        snap = sf.BudgetTracker(budget_usd=None).snapshot()
        self.assertIsNone(json.loads(json.dumps(snap))["budget_usd"])

    # --- 計測（extract_usage・未報告の可視化）------------------------------------

    def test_extract_usage_collects_all_token_kinds(self):
        u = sf.extract_usage({"usage": {"input_tokens": 10, "output_tokens": 5,
                                        "cache_creation_input_tokens": 3,
                                        "cache_read_input_tokens": 7},
                              "total_cost_usd": 0.5, "duration_ms": 1500,
                              "num_turns": 4})
        self.assertEqual(u["total_tokens"], 25)
        self.assertEqual(u["cost_usd"], 0.5)
        self.assertEqual(u["duration_ms"], 1500)
        self.assertEqual(u["num_turns"], 4)
        self.assertTrue(u["reported"])

    def test_extract_usage_marks_unreported(self):
        """usage もコストも返さないエンドポイントは reported=False で記録する。"""
        u = sf.extract_usage({"_phase": "02"})
        self.assertEqual(u["total_tokens"], 0)
        self.assertEqual(u["cost_usd"], 0.0)
        self.assertFalse(u["reported"])
        self.assertNotIn("duration_ms", u)

    def test_tracker_counts_unreported_phases(self):
        b = sf.BudgetTracker(budget_usd=None)
        b.add_response({"usage": {"input_tokens": 1}, "_phase": "02"})
        b.add_response({"_phase": "03"})
        b.add_response({"_phase": "04"})
        self.assertEqual(b.snapshot()["unreported_phases"], 2)

    def test_history_records_per_phase_tokens(self):
        b = sf.BudgetTracker(budget_usd=None)
        b.add_response({"usage": {"input_tokens": 10, "output_tokens": 5},
                        "total_cost_usd": 0.1, "_phase": "02"})
        h = b.snapshot()["history"][0]
        self.assertEqual(h["phase"], "02")
        self.assertEqual(h["input_tokens"], 10)
        self.assertEqual(h["output_tokens"], 5)
        self.assertAlmostEqual(h["cumulative_usd"], 0.1)


class TestStructuralProperties(unittest.TestCase):
    def _write(self, text):
        d = Path(tempfile.mkdtemp())
        f = d / "artifact.md"
        f.write_text(text, encoding="utf-8")
        return f

    def test_extracts_headings_ids_frontmatter(self):
        f = self._write(
            "---\nversion: 1\nsource: x\n---\n"
            "# Title\n## 4. トレーサビリティ\n"
            "CR-2026-001-SP-001-001.001 と CR-2026-001-UR-003 を含む。SP-001 と UR-004 も。\n"
            "| a | b |\n| - | - |\n")
        p = sf.extract_structural_properties(f, cr="CR-2026-001")
        self.assertIn("4. トレーサビリティ", p["headings"])
        self.assertIn("CR-2026-001-SP-001-001.001", p["ids"])
        self.assertIn("CR-2026-001-UR-003", p["ids"])
        self.assertNotIn("SP-001", p["ids"])     # 接頭辞なし・枝番なしは拾わない
        self.assertNotIn("UR-004", p["ids"])
        self.assertEqual(sf.extract_structural_properties(f)["ids"], [])  # cr なしは空
        self.assertIn("version", p["frontmatter_keys"])
        self.assertIn("source", p["frontmatter_keys"])
        self.assertEqual(p["unreplaced_tokens"], [])

    def test_detects_unreplaced_tokens(self):
        f = self._write("# T\n未置換 {CR_PATH} と {SP_ID} が残る\n")
        p = sf.extract_structural_properties(f)
        self.assertEqual(p["unreplaced_tokens"], ["{CR_PATH}", "{SP_ID}"])

    def test_excludes_review_subdir_and_brief(self):
        d = Path(tempfile.mkdtemp())
        (d / "ANA.md").write_text("# 要求分析メモ\nCR-2026-001-UR-001 を含む\n", encoding="utf-8")
        (d / "review").mkdir()
        (d / "review" / "ana-review.md").write_text(
            "# レビュー概要\nCR-2026-001-SR-999-001 総評\n", encoding="utf-8")
        (d / ".review-brief.md").write_text("# ブリーフ\nCR-2026-001-UR-888\n", encoding="utf-8")
        p = sf.extract_structural_properties(d, cr="CR-2026-001")
        self.assertIn("要求分析メモ", p["headings"])
        self.assertNotIn("レビュー概要", p["headings"])   # review/ 除外
        self.assertIn("CR-2026-001-UR-001", p["ids"])
        self.assertNotIn("CR-2026-001-SR-999-001", p["ids"])  # review/ の ID は拾わない
        self.assertNotIn("CR-2026-001-UR-888", p["ids"])      # .review-brief.md も除外

    def test_excludes_spo_backup(self):
        d = Path(tempfile.mkdtemp())
        (d / "SPO.md").write_text("# スペックアウト資料\nCR-1-SP-001-001.010\n", encoding="utf-8")
        (d / "work" / "spo-backup").mkdir(parents=True)
        (d / "work" / "spo-backup" / "SPO-20261014.md").write_text(
            "# 退避\n{SIDE_EFFECTS_DFD_PLACEHOLDER}\nCR-1-UR-777\n", encoding="utf-8")
        p = sf.extract_structural_properties(d, cr="CR-1")
        self.assertEqual(p["unreplaced_tokens"], [])      # 退避した SPO のプレースホルダーは拾わない
        self.assertNotIn("退避", p["headings"])
        self.assertIn("CR-1-SP-001-001.010", p["ids"])    # CR の形を仮定しない
        self.assertNotIn("CR-1-UR-777", p["ids"])


class TestCompareToGolden(unittest.TestCase):
    def test_pass_when_matches(self):
        actual = {"headings": ["A", "B"],
                  "unreplaced_tokens": [], "frontmatter_keys": ["version"]}
        golden = {"required_headings": ["A"],
                  "frontmatter_keys": ["version"]}
        self.assertEqual(sf.compare_to_golden(actual, golden), [])

    def test_flags_missing_heading(self):
        actual = {"headings": ["A"], "unreplaced_tokens": []}
        golden = {"required_headings": ["A", "B"]}
        vs = sf.compare_to_golden(actual, golden)
        self.assertTrue(any("必須見出し" in v for v in vs))

    def test_flags_unreplaced_tokens(self):
        actual = {"headings": [], "unreplaced_tokens": ["{CR}"]}
        vs = sf.compare_to_golden(actual, {})
        self.assertTrue(any("未置換トークン" in v for v in vs))

    def test_ignores_golden_ids(self):
        # ID はシードの CRS から求める（trace_ids）。古いゴールデンに ids が残っていても照合しない。
        actual = {"headings": [], "ids": [], "unreplaced_tokens": []}
        golden = {"ids": ["SP-001"]}
        self.assertEqual(sf.compare_to_golden(actual, golden), [])


# CRS 構造チェック（L2: UR の理由が空。error）のみを踏む最小 CRS フィクスチャ。
CRS_WITH_ERROR = """### ＜機能要求＞

#### CR-2026-970-UR-001 テスト用UR
"""

# CRS 構造チェックで warning（L9: 要求グループ名が ＜＞ 表記でない）のみを踏み、
# error は一切踏まない CRS フィクスチャ。
CRS_WITH_WARNING_ONLY = """### ＜機能要求＞

#### CR-2026-970-UR-001 テスト用UR
- **理由：** テスト目的

##### 要求グループ名（ブラケットなし）

###### CR-2026-970-SR-001-001 テスト用SR
- **理由：** テストSR理由

**＜仕様グループA＞**
- **CR-2026-970-SP-001-001.001**：テストSP
  - **Before：** なし
  - **After：** 新しい振る舞い
"""


class TestLintCrsIfPresent(unittest.TestCase):
    """CRS 構造チェックの流用（3.1(a)。plan Section 3.4 テストケース1〜3）。"""

    def _write_crs(self, ws: Path, phase: str, text: str) -> None:
        crs_dir = ws / "xddp" / "CR-2026-970" / "03_change-requirements"
        crs_dir.mkdir(parents=True)
        (crs_dir / "CRS-CR-2026-970.md").write_text(text, encoding="utf-8")

    def test_lint_crs_if_present_detects_error_issue(self):
        ws = Path(tempfile.mkdtemp())
        self._write_crs(ws, "03", CRS_WITH_ERROR)
        violations = sf.lint_crs_if_present(ws, "03")
        self.assertTrue(violations)
        self.assertTrue(any("L2" in v for v in violations))

    def test_lint_crs_if_present_skips_warning_issue(self):
        ws = Path(tempfile.mkdtemp())
        self._write_crs(ws, "04", CRS_WITH_WARNING_ONLY)
        violations = sf.lint_crs_if_present(ws, "04")
        self.assertEqual(violations, [])  # warning のみは advisory 扱い（8論点2）

    def test_lint_crs_if_present_noop_for_non_crs_phase(self):
        ws = Path(tempfile.mkdtemp())
        self._write_crs(ws, "02", CRS_WITH_ERROR)  # CRS があっても phase02 は対象外
        violations = sf.lint_crs_if_present(ws, "02")
        self.assertEqual(violations, [])


class TestExtractTemplateHeadings(unittest.TestCase):
    """テンプレート H2 見出し抽出（3.2 手順1。plan Section 3.4 テストケース4）。"""

    def test_extract_template_headings_extracts_h2_only(self):
        ws = Path(tempfile.mkdtemp())
        template = ws / "template.md"
        template.write_text(
            "# タイトル\n"
            "## 0. 参照した既存ドキュメント\n"
            "### 見出し3（対象外）\n"
            "## 1. 要求の整理\n"
            "本文\n"
            "## 2. 要求レベル分類\n",
            encoding="utf-8")
        headings = sf.extract_template_headings(template)
        self.assertEqual(headings,
                          ["0. 参照した既存ドキュメント", "1. 要求の整理", "2. 要求レベル分類"])


class TestVerifyGoldenRequiredHeadings(unittest.TestCase):
    """golden required_headings ⊆ テンプレート H2 見出し の突合検証
    （3.2 手順3。plan Section 3.4 テストケース5〜6）。"""

    def _fixture(self, *, required_headings, template_headings):
        repo_root = Path(tempfile.mkdtemp())
        golden_dir = Path(tempfile.mkdtemp())
        template_path = (repo_root / "ClaudeCode" / ".claude" / "skills"
                          / sf.PHASE_TEMPLATE_MAP["02"])
        template_path.parent.mkdir(parents=True)
        template_path.write_text(
            "\n".join(f"## {h}" for h in template_headings), encoding="utf-8")
        (golden_dir / "phase02-single.json").write_text(
            json.dumps({"required_headings": required_headings}), encoding="utf-8")
        return repo_root, golden_dir

    def test_verify_golden_required_headings_subset_ok(self):
        repo_root, golden_dir = self._fixture(
            required_headings=["1. 要求の整理"],
            template_headings=["0. 参照した既存ドキュメント", "1. 要求の整理"])
        violations = sf.verify_golden_required_headings(
            "02", golden_dir=golden_dir, repo_root=repo_root)
        self.assertEqual(violations, [])

    def test_verify_golden_required_headings_detects_orphan(self):
        repo_root, golden_dir = self._fixture(
            required_headings=["1. 要求の整理", "存在しない見出し"],
            template_headings=["0. 参照した既存ドキュメント", "1. 要求の整理"])
        violations = sf.verify_golden_required_headings(
            "02", golden_dir=golden_dir, repo_root=repo_root)
        self.assertTrue(violations)
        self.assertTrue(any("存在しない見出し" in v for v in violations))


class TestPhaseResolution(unittest.TestCase):
    def test_single_phase(self):
        self.assertEqual(sf.resolve_phase("02", multi=False), "phase02-single")

    def test_multi_phase(self):
        self.assertEqual(sf.resolve_phase("04", multi=True), "phase04-multi")

    def test_close_label(self):
        self.assertEqual(sf.resolve_phase("close", multi=False), "phaseClose-single")

    def test_unknown_phase_raises(self):
        with self.assertRaises(ValueError):
            sf.resolve_phase("01", multi=False)  # init は --all 専用

    def test_multi_on_non_cross_phase_raises(self):
        with self.assertRaises(ValueError):
            sf.resolve_phase("02", multi=True)

    def test_quick_profile_appends_suffix(self):
        self.assertEqual(sf.resolve_phase("04", multi=False, profile="quick"),
                         "phase04-single-quick")

    def test_quick_profile_defaults_to_full_when_omitted(self):
        self.assertEqual(sf.resolve_phase("04", multi=False), "phase04-single")

    def test_quick_on_unsupported_phase_raises(self):
        with self.assertRaises(ValueError):
            sf.resolve_phase("09", multi=False, profile="quick")

    def test_quick_multi_combines_when_phase_in_both_sets(self):
        # 04 は MULTI_PHASES と QUICK_PHASES の唯一の交差点（cross SPO レビューが quick でも
        # 経路として存在するため意味のある組み合わせ）。
        self.assertEqual(sf.resolve_phase("04", multi=True, profile="quick"),
                         "phase04-multi-quick")

    def test_multi_supported_on_05_and_06(self):
        # 05（cross DSN）・06（cross CHD）も cross 生成が絡む工程のため multi 版シードを持つ。
        self.assertEqual(sf.resolve_phase("05", multi=True), "phase05-multi")
        self.assertEqual(sf.resolve_phase("06", multi=True), "phase06-multi")

    def test_multi_supported_on_09(self):
        # 09 は cross CHD から cross TSP を生成する分岐を持つため multi 版シードを持つ。
        self.assertEqual(sf.resolve_phase("09", multi=True), "phase09-multi")

    def test_multi_phases_have_seeds(self):
        # MULTI_PHASES に載せた工程はシード実在が前提。
        missing = [p for p in sorted(sf.MULTI_PHASES)
                   if not (sf.SEEDS_ROOT / sf.resolve_phase(p, multi=True)).is_dir()]
        self.assertEqual(missing, [])

    def test_quick_multi_on_05_and_06(self):
        self.assertEqual(sf.resolve_phase("05", multi=True, profile="quick"),
                         "phase05-multi-quick")
        self.assertEqual(sf.resolve_phase("06", multi=True, profile="quick"),
                         "phase06-multi-quick")

    def test_unknown_profile_raises(self):
        with self.assertRaises(ValueError):
            sf.resolve_phase("04", multi=False, profile="bogus")


class TestResolveArtifactDir(unittest.TestCase):
    """close フェーズの成果物ディレクトリ解決（DOCS_DIR 特別扱い。レビュー指摘#1/#3再発防止）。"""

    def setUp(self):
        self.ws = Path(tempfile.mkdtemp())

    def test_close_without_override_uses_docs_dir(self):
        (self.ws / "baseline_docs").mkdir()
        (self.ws / "xddp.config.md").write_text("```\nDOCS_DIR: baseline_docs\n```\n", encoding="utf-8")
        result = sf.resolve_artifact_dir(self.ws, "close", cfg={})
        self.assertEqual(result, self.ws / "baseline_docs")

    def test_close_with_explicit_glob_override_takes_priority(self):
        (self.ws / "baseline_docs").mkdir()
        (self.ws / "xddp" / "CR-2026-001").mkdir(parents=True)
        (self.ws / "xddp.config.md").write_text("```\nDOCS_DIR: baseline_docs\n```\n", encoding="utf-8")
        cfg = {"phase_artifacts": {"close": "xddp/CR-*"}}
        result = sf.resolve_artifact_dir(self.ws, "close", cfg=cfg)
        self.assertEqual(result, self.ws / "xddp" / "CR-2026-001")

    def test_missing_docs_dir_key_defaults_to_baseline_docs(self):
        (self.ws / "baseline_docs").mkdir()
        (self.ws / "xddp.config.md").write_text("# no DOCS_DIR key here\n", encoding="utf-8")
        result = sf.resolve_artifact_dir(self.ws, "close", cfg={})
        self.assertEqual(result, self.ws / "baseline_docs")

    def test_nonexistent_docs_dir_falls_back_to_workspace_root(self):
        (self.ws / "xddp.config.md").write_text("```\nDOCS_DIR: baseline_docs\n```\n", encoding="utf-8")
        result = sf.resolve_artifact_dir(self.ws, "close", cfg={})
        self.assertEqual(result, Path(self.ws))

    def test_other_phases_unaffected(self):
        (self.ws / "xddp" / "CR-2026-001" / "02_analysis").mkdir(parents=True)
        result = sf.resolve_artifact_dir(self.ws, "02", cfg={})
        self.assertEqual(result, self.ws / "xddp" / "CR-2026-001" / "02_analysis")


class TestReadDocsDirFromConfig(unittest.TestCase):
    def setUp(self):
        self.ws = Path(tempfile.mkdtemp())

    def test_reads_docs_dir_value(self):
        (self.ws / "xddp.config.md").write_text("```\nDOCS_DIR: custom_docs\n```\n", encoding="utf-8")
        self.assertEqual(sf._read_docs_dir_from_config(self.ws), "custom_docs")

    def test_missing_file_returns_default(self):
        self.assertEqual(sf._read_docs_dir_from_config(self.ws), "baseline_docs")

    def test_missing_key_returns_default(self):
        (self.ws / "xddp.config.md").write_text("no key here\n", encoding="utf-8")
        self.assertEqual(sf._read_docs_dir_from_config(self.ws), "baseline_docs")


class TestConfigLoader(unittest.TestCase):
    def test_reads_budget(self):
        d = Path(tempfile.mkdtemp())
        cfg_path = d / "smoke_config.md"
        cfg_path.write_text(
            "- `SMOKE_TOKEN_BUDGET`: 3.5\n- `SMOKE_MAX_PHASES`: 12\n",
            encoding="utf-8")
        cfg = sf.load_smoke_config(cfg_path)
        self.assertEqual(cfg["SMOKE_TOKEN_BUDGET"], 3.5)
        self.assertEqual(cfg["SMOKE_MAX_PHASES"], 12)

    def test_reads_calibrate_budget(self):
        d = Path(tempfile.mkdtemp())
        cfg_path = d / "smoke_config.md"
        cfg_path.write_text("- `SMOKE_CALIBRATE_BUDGET`: 2.5\n", encoding="utf-8")
        cfg = sf.load_smoke_config(cfg_path)
        self.assertEqual(cfg["SMOKE_CALIBRATE_BUDGET"], 2.5)

    def test_strips_inline_comment(self):
        d = Path(tempfile.mkdtemp())
        cfg_path = d / "smoke_config.md"
        cfg_path.write_text(
            "- `SMOKE_TOKEN_BUDGET`: 0.0   # ← 校正ランで確定（USD）\n"
            "- `SMOKE_MAX_PHASES`: 13       # --all 暴走防止\n",
            encoding="utf-8")
        cfg = sf.load_smoke_config(cfg_path)
        self.assertEqual(cfg["SMOKE_TOKEN_BUDGET"], 0.0)
        self.assertEqual(cfg["SMOKE_MAX_PHASES"], 13)

    def test_calibrate_budget_defaults_absent(self):
        cfg = sf.load_smoke_config(Path("/nonexistent/smoke_config.md"))
        self.assertNotIn("SMOKE_CALIBRATE_BUDGET", cfg)

    def test_missing_file_returns_defaults(self):
        cfg = sf.load_smoke_config(Path("/nonexistent/smoke_config.md"))
        self.assertNotIn("SMOKE_TOKEN_BUDGET", cfg)


class TestEffectiveBudget(unittest.TestCase):
    def test_cli_budget_wins(self):
        cfg = {"SMOKE_TOKEN_BUDGET": 1.0, "SMOKE_CALIBRATE_BUDGET": 2.0}
        self.assertEqual(sf.resolve_effective_budget("assert", cfg, 5.0), 5.0)

    def test_assert_prefers_token_budget(self):
        cfg = {"SMOKE_TOKEN_BUDGET": 1.0, "SMOKE_CALIBRATE_BUDGET": 2.0}
        self.assertEqual(sf.resolve_effective_budget("assert", cfg, None), 1.0)

    def test_assert_falls_back_to_calibrate(self):
        cfg = {"SMOKE_TOKEN_BUDGET": 0.0, "SMOKE_CALIBRATE_BUDGET": 2.0}
        self.assertEqual(sf.resolve_effective_budget("assert", cfg, None), 2.0)

    def test_harvest_prefers_calibrate_budget(self):
        cfg = {"SMOKE_TOKEN_BUDGET": 1.0, "SMOKE_CALIBRATE_BUDGET": 2.0}
        self.assertEqual(sf.resolve_effective_budget("harvest", cfg, None), 2.0)

    def test_all_zero_returns_zero(self):
        self.assertEqual(sf.resolve_effective_budget("assert", {}, None), 0.0)


class TestResolveModel(unittest.TestCase):
    def test_override_wins(self):
        self.assertEqual(sf.resolve_model("04", {"models": {"04": "haiku"}}, "sonnet"),
                         "sonnet")

    def test_config_model(self):
        self.assertEqual(sf.resolve_model("04", {"models": {"04": "haiku"}}, None),
                         "haiku")

    def test_default_sonnet(self):
        self.assertEqual(sf.resolve_model("04", {"models": {}}, None), "sonnet")


class TestResolveAuthEnv(unittest.TestCase):
    """認証変数の解決。`ANTHROPIC_BASE_URL` の有無で探索順が切り替わる。"""

    def setUp(self):
        self._orig_oauth = os.environ.pop("CLAUDE_CODE_OAUTH_TOKEN", None)
        self._orig_key = os.environ.pop("ANTHROPIC_API_KEY", None)
        self._orig_auth_token = os.environ.pop("ANTHROPIC_AUTH_TOKEN", None)
        # 実行者のシェルに BASE_URL が export されていても既定順（Anthropic 公式）を検証できるよう退避
        self._orig_base_url = os.environ.pop("ANTHROPIC_BASE_URL", None)

    def tearDown(self):
        if self._orig_oauth is not None:
            os.environ["CLAUDE_CODE_OAUTH_TOKEN"] = self._orig_oauth
        else:
            os.environ.pop("CLAUDE_CODE_OAUTH_TOKEN", None)
        if self._orig_key is not None:
            os.environ["ANTHROPIC_API_KEY"] = self._orig_key
        else:
            os.environ.pop("ANTHROPIC_API_KEY", None)
        if self._orig_auth_token is not None:
            os.environ["ANTHROPIC_AUTH_TOKEN"] = self._orig_auth_token
        else:
            os.environ.pop("ANTHROPIC_AUTH_TOKEN", None)
        if self._orig_base_url is not None:
            os.environ["ANTHROPIC_BASE_URL"] = self._orig_base_url
        else:
            os.environ.pop("ANTHROPIC_BASE_URL", None)

    def test_all_unset_returns_none(self):
        self.assertIsNone(sf._resolve_auth_env())

    def test_oauth_token_only(self):
        os.environ["CLAUDE_CODE_OAUTH_TOKEN"] = "tok"
        self.assertEqual(sf._resolve_auth_env(), {"CLAUDE_CODE_OAUTH_TOKEN": "tok"})

    def test_api_key_only(self):
        os.environ["ANTHROPIC_API_KEY"] = "key"
        self.assertEqual(sf._resolve_auth_env(), {"ANTHROPIC_API_KEY": "key"})

    def test_auth_token_only(self):
        os.environ["ANTHROPIC_AUTH_TOKEN"] = "bearer-tok"
        self.assertEqual(sf._resolve_auth_env(), {"ANTHROPIC_AUTH_TOKEN": "bearer-tok"})

    def test_all_set_prefers_oauth_token(self):
        os.environ["CLAUDE_CODE_OAUTH_TOKEN"] = "tok"
        os.environ["ANTHROPIC_API_KEY"] = "key"
        os.environ["ANTHROPIC_AUTH_TOKEN"] = "bearer-tok"
        self.assertEqual(sf._resolve_auth_env(), {"CLAUDE_CODE_OAUTH_TOKEN": "tok"})

    def test_api_key_and_auth_token_prefers_api_key(self):
        os.environ["ANTHROPIC_API_KEY"] = "key"
        os.environ["ANTHROPIC_AUTH_TOKEN"] = "bearer-tok"
        self.assertEqual(sf._resolve_auth_env(), {"ANTHROPIC_API_KEY": "key"})

    # --- 第三者エンドポイント（ANTHROPIC_BASE_URL 設定時）の探索順 -----------------

    def test_base_url_set_prefers_auth_token_over_oauth(self):
        """OAuth トークンが export 済みでも、第三者エンドポイントへは送らない（資格情報保護）。"""
        os.environ["ANTHROPIC_BASE_URL"] = "https://api.ai.sakura.ad.jp"
        os.environ["CLAUDE_CODE_OAUTH_TOKEN"] = "tok"
        os.environ["ANTHROPIC_AUTH_TOKEN"] = "bearer-tok"
        self.assertEqual(sf._resolve_auth_env(), {"ANTHROPIC_AUTH_TOKEN": "bearer-tok"})

    def test_base_url_set_falls_back_to_api_key(self):
        os.environ["ANTHROPIC_BASE_URL"] = "https://api.ai.sakura.ad.jp"
        os.environ["CLAUDE_CODE_OAUTH_TOKEN"] = "tok"
        os.environ["ANTHROPIC_API_KEY"] = "key"
        self.assertEqual(sf._resolve_auth_env(), {"ANTHROPIC_API_KEY": "key"})

    def test_base_url_set_with_only_oauth_returns_none(self):
        """OAuth しか無い状態で第三者エンドポイントを指定したら exit 5 相当（誤送信より停止）。"""
        os.environ["ANTHROPIC_BASE_URL"] = "https://api.ai.sakura.ad.jp"
        os.environ["CLAUDE_CODE_OAUTH_TOKEN"] = "tok"
        self.assertIsNone(sf._resolve_auth_env())

    def test_blank_base_url_uses_default_order(self):
        os.environ["ANTHROPIC_BASE_URL"] = "   "
        os.environ["CLAUDE_CODE_OAUTH_TOKEN"] = "tok"
        self.assertEqual(sf._resolve_auth_env(), {"CLAUDE_CODE_OAUTH_TOKEN": "tok"})


class TestProviderResolution(unittest.TestCase):
    """第三者 Anthropic 互換エンドポイントの解決（BASE_URL 正規化・実モデル・ゴールデン分離）。"""

    def test_normalize_strips_full_messages_endpoint(self):
        self.assertEqual(
            sf.normalize_base_url("https://api.ai.sakura.ad.jp/v1/messages"),
            "https://api.ai.sakura.ad.jp")

    def test_normalize_strips_trailing_slashes(self):
        self.assertEqual(sf.normalize_base_url("https://example.test/v1/messages/"),
                         "https://example.test")
        self.assertEqual(sf.normalize_base_url("https://example.test/"),
                         "https://example.test")

    def test_normalize_keeps_bare_v1_path(self):
        """末尾 `/v1` 単独は剥がさない（CLI の連結規則を実測確認していないため保守側）。"""
        self.assertEqual(sf.normalize_base_url("https://example.test/v1"),
                         "https://example.test/v1")

    def test_normalize_empty(self):
        self.assertEqual(sf.normalize_base_url(None), "")
        self.assertEqual(sf.normalize_base_url("  "), "")

    def test_effective_model_resolves_alias(self):
        env = {"ANTHROPIC_DEFAULT_SONNET_MODEL": "preview/Kimi-K2.6"}
        self.assertEqual(sf.resolve_effective_model("sonnet", env), "preview/Kimi-K2.6")

    def test_effective_model_passthrough_when_not_overridden(self):
        self.assertEqual(sf.resolve_effective_model("sonnet", {}), "sonnet")
        self.assertEqual(sf.resolve_effective_model("preview/Kimi-K2.6", {}),
                         "preview/Kimi-K2.6")

    def test_provider_slug_is_filesystem_safe(self):
        slug = sf.provider_slug("https://api.ai.sakura.ad.jp/v1/messages", "sonnet",
                                {"ANTHROPIC_DEFAULT_SONNET_MODEL": "preview/Kimi-K2.6"})
        self.assertEqual(slug, "api.ai.sakura.ad.jp__preview-Kimi-K2.6")
        self.assertNotIn("/", slug)

    def test_golden_dir_flat_without_base_url(self):
        """Anthropic 公式は従来どおり平坦配置（既存の校正済みゴールデンを維持）。"""
        self.assertEqual(sf.resolve_golden_dir(Path("/g"), "sonnet", {}), Path("/g"))

    def test_golden_dir_separated_for_third_party(self):
        env = {"ANTHROPIC_BASE_URL": "https://api.ai.sakura.ad.jp",
               "ANTHROPIC_DEFAULT_SONNET_MODEL": "preview/Kimi-K2.6"}
        self.assertEqual(
            sf.resolve_golden_dir(Path("/g"), "sonnet", env),
            Path("/g") / "providers" / "api.ai.sakura.ad.jp__preview-Kimi-K2.6")

    def test_golden_dir_separates_by_model(self):
        """同一エンドポイントでもモデルが違えば別プロファイル（ゴールデン混線の防止）。"""
        base = {"ANTHROPIC_BASE_URL": "https://api.ai.sakura.ad.jp"}
        a = sf.resolve_golden_dir(Path("/g"), "sonnet",
                                  {**base, "ANTHROPIC_DEFAULT_SONNET_MODEL": "m-a"})
        b = sf.resolve_golden_dir(Path("/g"), "haiku",
                                  {**base, "ANTHROPIC_DEFAULT_HAIKU_MODEL": "m-b"})
        self.assertNotEqual(a, b)

    def test_describe_provider_reports_endpoint_and_auth_var(self):
        p = sf.describe_provider({"ANTHROPIC_AUTH_TOKEN": "secret"},
                                 {"ANTHROPIC_BASE_URL": "https://api.ai.sakura.ad.jp/v1/messages"})
        self.assertEqual(p["endpoint"], "https://api.ai.sakura.ad.jp")
        self.assertTrue(p["third_party"])
        self.assertEqual(p["auth_var"], "ANTHROPIC_AUTH_TOKEN")

    def test_describe_provider_does_not_leak_secrets(self):
        p = sf.describe_provider({"ANTHROPIC_AUTH_TOKEN": "secret"}, {})
        self.assertNotIn("secret", json.dumps(p))
        self.assertEqual(p["endpoint"], "anthropic-default")
        self.assertFalse(p["third_party"])


class TestPhaseCommand(unittest.TestCase):
    """工程ラベル → 実スラッシュコマンド（引数込み）の正準化（plan §7 リスク是正）。"""

    def test_init_includes_cr_and_title(self):
        c = sf._phase_command("01", "CR-2026-970", "T")
        self.assertEqual(c, "/xddp-01-init CR-2026-970 T")

    def test_numbered_phase_full_name_and_cr(self):
        self.assertEqual(sf._phase_command("02", "CR-2026-970", "T"),
                         "/xddp-02-analysis CR-2026-970")
        self.assertEqual(sf._phase_command("04", "CR-2026-970", "T"),
                         "/xddp-04-specout CR-2026-970")

    def test_close_command(self):
        self.assertEqual(sf._phase_command("close", "CR-2026-970", "T"),
                         "/xddp-close CR-2026-970")

    def test_every_label_has_full_hyphenated_command(self):
        # 全工程で `/xddp-NN-xxx`（バレ名 `/xddp-NN` ではない）を渡すこと（空振り再発防止）。
        for label in ["01", *sf.PHASE_LABELS]:
            cmd = sf.PHASE_COMMANDS[label]
            self.assertTrue(cmd.startswith("/xddp-"))
            if label != "close":
                # 数値工程は3セグメント以上（/xddp-NN-name。name 自体にハイフンを含む
                # 場合（例: /xddp-10-test-run）はさらに増えるため、下限のみ検査する）
                segments = cmd[1:].split("-")
                self.assertGreaterEqual(len(segments), 3, f"{label}: {cmd}")


class TestInvokePhaseCommand(unittest.TestCase):
    """_invoke_phase が正しい argv（実コマンド名・権限バイパス・母体 add-dir）を組むこと。"""

    def _run_invoke(self, phase, *, with_multi):
        temp = Path(tempfile.mkdtemp())
        ws = temp / "ws"
        ws.mkdir()
        if with_multi:
            (temp / "multi").mkdir()
        home = Path(tempfile.mkdtemp())

        class _Proc:
            stdout = "{}"
            returncode = 0
        with mock.patch("smoke_full.subprocess.run", return_value=_Proc()) as run:
            sf._invoke_phase(phase, ws, "sonnet", home, {})
        return run.call_args

    def test_uses_full_command_and_skip_permissions(self):
        ca = self._run_invoke("04", with_multi=False)
        argv = ca.args[0]
        self.assertIn("--dangerously-skip-permissions", argv)
        self.assertEqual(argv[-1], f"/xddp-04-specout {sf.HARVEST_CR}")

    def test_adds_multi_dir_when_present(self):
        ca = self._run_invoke("04", with_multi=True)
        argv = ca.args[0]
        self.assertIn("--add-dir", argv)
        # 可変長 --add-dir がプロンプトを飲み込まないよう、値の直後は option であること。
        ai = argv.index("--add-dir")
        self.assertTrue(argv[ai + 2].startswith("--"))     # add-dir 値の次は別オプション
        self.assertEqual(argv[-1], f"/xddp-04-specout {sf.HARVEST_CR}")  # prompt は末尾に残る
        self.assertEqual(argv[-2], "--dangerously-skip-permissions")

    def test_no_multi_dir_when_absent(self):
        ca = self._run_invoke("04", with_multi=False)
        self.assertNotIn("--add-dir", ca.args[0])


class TestInvokePhaseEnvPassthrough(unittest.TestCase):
    """_invoke_phase が Anthropic互換の第三者エンドポイント向け環境変数を転送すること。"""

    def _run_invoke(self, *, env_overrides, auth_env):
        temp = Path(tempfile.mkdtemp())
        ws = temp / "ws"
        ws.mkdir()
        home = Path(tempfile.mkdtemp())

        class _Proc:
            stdout = "{}"
            returncode = 0
        # patch.dict は元の os.environ を丸ごと退避し、with を抜けたら（途中の pop も含めて）
        # 完全復元するため、ホスト側に既存値があっても安全にテストできる。
        to_clear = [k for k in sf.PASSTHROUGH_ENV_KEYS if k not in env_overrides]
        with mock.patch.dict(os.environ, env_overrides, clear=False):
            for k in to_clear:
                os.environ.pop(k, None)
            with mock.patch("smoke_full.subprocess.run", return_value=_Proc()) as run:
                sf._invoke_phase("04", ws, "sonnet", home, auth_env)
        return run.call_args

    def test_passes_base_url_and_default_sonnet_model(self):
        ca = self._run_invoke(
            env_overrides={
                "ANTHROPIC_BASE_URL": "https://api.ai.sakura.ad.jp/v1/messages",
                "ANTHROPIC_DEFAULT_SONNET_MODEL": "preview/Kimi-K2.7-Code",
            },
            auth_env={"ANTHROPIC_AUTH_TOKEN": "bearer-tok"})
        env = ca.kwargs["env"]
        self.assertEqual(env["ANTHROPIC_BASE_URL"], "https://api.ai.sakura.ad.jp")
        self.assertEqual(env["ANTHROPIC_DEFAULT_SONNET_MODEL"], "preview/Kimi-K2.7-Code")
        self.assertEqual(env["ANTHROPIC_AUTH_TOKEN"], "bearer-tok")

    def test_disables_background_tasks(self):
        ca = self._run_invoke(env_overrides={}, auth_env={})
        self.assertEqual(ca.kwargs["env"]["CLAUDE_CODE_DISABLE_BACKGROUND_TASKS"], "1")

    def test_unset_keys_are_not_forwarded(self):
        ca = self._run_invoke(env_overrides={}, auth_env={})
        env = ca.kwargs["env"]
        for key in sf.PASSTHROUGH_ENV_KEYS:
            self.assertNotIn(key, env)


class TestStageWorkspace(unittest.TestCase):
    """隔離ステージング（plan 4.1）。実 setup.sh は subprocess をモック。"""

    def _make_seed(self, name):
        root = Path(tempfile.mkdtemp())
        seeds = root / "seeds"
        seed = seeds / name
        (seed / "xddp").mkdir(parents=True)
        (seed / "xddp.config.md").write_text("REPOS:\n  svc-a: ../multi/svc-a\n",
                                              encoding="utf-8")
        multi = root / "multi"
        (multi / "svc-a" / "src").mkdir(parents=True)
        (multi / "svc-a" / "src" / "mod_a.py").write_text("x=1\n", encoding="utf-8")
        (multi / "svc-b" / "src").mkdir(parents=True)
        return root, seed, multi

    def test_single_variant_stages_ws_home_and_motherbase(self):
        root, seed, multi = self._make_seed("phase02-single")
        temp = Path(tempfile.mkdtemp())
        with mock.patch("smoke_full.subprocess.run") as run:
            home, ws = sf.stage_workspace(seed, temp, repo_root=root, multi_src=multi)
        self.assertTrue((ws / "xddp.config.md").exists())          # seed 複製
        self.assertTrue((temp / "multi" / "svc-a" / "src" / "mod_a.py").exists())  # 母体同伴
        self.assertTrue((temp / "multi" / "svc-b").exists())
        self.assertTrue(home.is_dir())                              # home 生成
        self.assertEqual(ws, temp / "ws")
        setup_calls = [c for c in run.call_args_list if c.args and c.args[0][0] == "bash"]
        self.assertEqual(len(setup_calls), 1)                       # setup.sh 起動
        # setup.sh は隔離 HOME で起動される
        self.assertEqual(setup_calls[0].kwargs["env"]["HOME"], str(home))

    def test_multi_variant_skips_motherbase(self):
        root, seed, multi = self._make_seed("phase04-multi")
        temp = Path(tempfile.mkdtemp())
        with mock.patch("smoke_full.subprocess.run"):
            home, ws = sf.stage_workspace(seed, temp, repo_root=root, multi_src=multi)
        self.assertFalse((temp / "multi").exists())  # multi 版は母体内包 → 同伴なし

    def test_missing_seed_creates_empty_ws(self):
        root = Path(tempfile.mkdtemp())
        temp = Path(tempfile.mkdtemp())
        with mock.patch("smoke_full.subprocess.run"):
            home, ws = sf.stage_workspace(root / "seeds" / "phase01-single", temp,
                                          repo_root=root, multi_src=root / "nope")
        self.assertTrue(ws.is_dir())              # init は空 ws から起動
        self.assertEqual(list(ws.iterdir()), [])


def _repo_with_failing_setup():
    """`setup.sh` が必ず失敗する仮のリポジトリを作る。"""
    root = Path(tempfile.mkdtemp())
    (root / "ClaudeCode").mkdir()
    (root / "ClaudeCode" / "setup.sh").write_text(
        "echo 'copy failed' >&2\nexit 3\n", encoding="utf-8")
    return root


class TestStagingFailure(unittest.TestCase):
    """setup.sh の失敗で止まり、LLM を起動しない（偽の setup.sh を実際に動かす）。"""

    def _invoke_must_not_run(self, *args, **kwargs):
        self.fail("スキルの配置に失敗したのに LLM を起動した")

    def test_stage_workspace_raises_with_exit_code_and_stderr(self):
        with self.assertRaises(sf.StagingError) as cm:
            sf.stage_workspace(Path("/none"), Path(tempfile.mkdtemp()),
                               repo_root=_repo_with_failing_setup(), multi_src=Path("/none"))
        self.assertIn("exit 3", str(cm.exception))
        self.assertIn("copy failed", str(cm.exception))

    def test_run_phase_returns_invoke_error(self):
        with mock.patch.dict("os.environ", {"SMOKE_NO_KEEP_TMP": "1"}):
            r = sf.run_phase("02", budget=sf.BudgetTracker(1.0), mode="harvest",
                             seeds_root=Path("/none"), golden_dir=Path("/none"),
                             multi_src=Path("/none"), repo_root=_repo_with_failing_setup(),
                             invoke=self._invoke_must_not_run)
        self.assertEqual(r["status"], "invoke_error")
        self.assertIn("copy failed", r["error"])

    def test_harvest_chain_stops_before_first_phase(self):
        out = Path(tempfile.mkdtemp()) / "seeds"
        results = sf.run_harvest_chain(
            budget=sf.BudgetTracker(1.0), model_resolver=lambda p: "sonnet",
            seeds_out=out, base_config=Path("/none"), multi_src=Path("/none"),
            repo_root=_repo_with_failing_setup(), invoke=self._invoke_must_not_run)
        self.assertEqual([r["status"] for r in results], ["invoke_error"])
        self.assertIn("copy failed", results[0]["error"])
        self.assertFalse(out.exists())


import shutil as _shutil
import subprocess as _subprocess
import io as _io
from contextlib import redirect_stderr as _redirect_stderr

HAS_GIT = _shutil.which("git") is not None


class TestResolveDebugRunsRoot(unittest.TestCase):
    """隔離ワークスペースの置き場所（リポジトリ・ホームの外）。"""

    def setUp(self):
        base = Path(tempfile.mkdtemp()).resolve()
        self.repo = base / "repo"
        self.home = base / "home"
        self.tmp = base / "systmp"
        for d in (self.repo, self.home, self.tmp):
            d.mkdir()
        self.default = self.tmp / "xddp-smoke" / "debug-runs"

    def _resolve(self, env, temp_root=None):
        err = _io.StringIO()
        with _redirect_stderr(err):
            got = sf.resolve_debug_runs_root(env, self.repo, self.home,
                                             temp_root or self.tmp)
        return got, err.getvalue()

    def test_default_is_outside_repo_and_home(self):
        got, err = self._resolve({})
        self.assertEqual(got, self.default)
        self.assertEqual(err, "")

    def test_env_under_repo_falls_back(self):
        got, err = self._resolve({sf.DEBUG_RUNS_ENV: str(self.repo / "runs")})
        self.assertEqual(got, self.default)
        self.assertIn("⚠️", err)

    def test_env_under_home_falls_back(self):
        got, err = self._resolve({sf.DEBUG_RUNS_ENV: str(self.home / "runs")})
        self.assertEqual(got, self.default)
        self.assertIn("⚠️", err)

    def test_env_elsewhere_is_used(self):
        other = self.tmp.parent / "elsewhere"
        got, err = self._resolve({sf.DEBUG_RUNS_ENV: str(other)})
        self.assertEqual(got, other)
        self.assertEqual(err, "")

    def test_symlink_into_repo_falls_back(self):
        link = self.tmp.parent / "link-to-repo"
        link.symlink_to(self.repo)
        got, _ = self._resolve({sf.DEBUG_RUNS_ENV: str(link / "runs")})
        self.assertEqual(got, self.default)

    def test_relative_path_into_repo_falls_back(self):
        cwd = os.getcwd()
        os.chdir(self.repo)
        try:
            got, _ = self._resolve({sf.DEBUG_RUNS_ENV: "./runs"})
        finally:
            os.chdir(cwd)
        self.assertEqual(got, self.default)

    def test_default_under_home_is_kept_with_warning(self):
        tmp_in_home = self.home / "tmp"
        tmp_in_home.mkdir()
        got, err = self._resolve({}, temp_root=tmp_in_home)
        self.assertEqual(got, tmp_in_home / "xddp-smoke" / "debug-runs")
        self.assertIn("⚠️", err)


class TestFindAncestorMemoryFiles(unittest.TestCase):
    def test_finds_claude_md_in_ancestors(self):
        base = Path(tempfile.mkdtemp()).resolve()
        (base / "CLAUDE.md").write_text("x", encoding="utf-8")
        (base / "a" / ".claude").mkdir(parents=True)
        (base / "a" / ".claude" / "CLAUDE.md").write_text("x", encoding="utf-8")
        ws = base / "a" / "b" / "ws"
        ws.mkdir(parents=True)
        found = sf.find_ancestor_memory_files(ws)
        self.assertIn(base / "CLAUDE.md", found)
        self.assertIn(base / "a" / ".claude" / "CLAUDE.md", found)

    def test_empty_when_none(self):
        base = Path(tempfile.mkdtemp()).resolve()
        ws = base / "ws"
        ws.mkdir()
        found = [f for f in sf.find_ancestor_memory_files(ws) if base in f.parents]
        self.assertEqual(found, [])

    def test_run_phase_reports_memory_file_advisory(self):
        base = Path(tempfile.mkdtemp()).resolve()
        (base / "CLAUDE.md").write_text("x", encoding="utf-8")
        runs = base / "runs"
        root = base / "root"
        seed = root / "seeds" / "phase02-single" / "xddp"
        seed.mkdir(parents=True)

        def _invoke(phase, ws, model, home, auth_env):
            return {"usage": {}, "total_cost_usd": 0.0, "_phase": phase}
        with mock.patch.object(sf, "DEBUG_RUNS_ROOT", runs), \
                mock.patch("smoke_full.subprocess.run"), \
                _redirect_stderr(_io.StringIO()):
            r = sf.run_phase("02", budget=sf.BudgetTracker(1.0), mode="harvest",
                             seeds_root=root / "seeds", golden_dir=root / "golden",
                             multi_src=root / "none", invoke=_invoke)
        self.assertTrue(any("smoke に読み込まれる CLAUDE.md がある" in a
                            and str(base / "CLAUDE.md") in a
                            for a in r.get("advisories", [])))


def _git(repo, *args):
    return _subprocess.run(["git", "-C", str(repo), *args], capture_output=True,
                           text=True, check=False).stdout.strip()


@unittest.skipUnless(HAS_GIT, "git が無い環境")
class TestStageWorkspaceGit(unittest.TestCase):
    """写した母体を git のリポジトリにする（実 git を使う。setup.sh は起動しない）。"""

    def _stage(self, seed, multi):
        temp = Path(tempfile.mkdtemp())
        err = _io.StringIO()
        with _redirect_stderr(err):
            home, ws = sf.stage_workspace(seed, temp, repo_root=seed, multi_src=multi,
                                          run_setup=False)
        return temp, ws, err.getvalue()

    def test_single_motherbase_is_git_repo(self):
        root = Path(tempfile.mkdtemp())
        seed = root / "seeds" / "phase04-single"
        (seed / "xddp").mkdir(parents=True)
        multi = root / "multi"
        (multi / "svc-a" / "src" / "__pycache__").mkdir(parents=True)
        (multi / "svc-a" / "src" / "mod_a.py").write_text("x=1\n", encoding="utf-8")
        (multi / "svc-a" / "src" / "__pycache__" / "mod_a.pyc").write_bytes(b"\0")
        temp, ws, _ = self._stage(seed, multi)
        svc = temp / "multi" / "svc-a"
        self.assertTrue((svc / ".git").is_dir())
        self.assertEqual(_git(svc, "rev-parse", "--abbrev-ref", "HEAD"), "main")
        self.assertEqual(_git(svc, "rev-list", "--count", "HEAD"), "1")
        self.assertEqual(_git(svc, "status", "--porcelain"), "")
        self.assertEqual(_git(svc, "config", "--local", "user.name"), sf.SMOKE_GIT_NAME)
        self.assertFalse((svc / "src" / "__pycache__").exists())
        self.assertFalse((ws / ".git").exists())

    def _multi_seed(self, repos_lines):
        root = Path(tempfile.mkdtemp())
        seed = root / "seeds" / "phase04-multi"
        (seed / "xddp").mkdir(parents=True)
        for name in ("svc-a", "svc-b"):
            (seed / name / "src").mkdir(parents=True)
            (seed / name / "src" / "m.py").write_text("x=1\n", encoding="utf-8")
        (seed / "xddp.config.md").write_text(
            "# cfg\n\n```yaml\nREPOS:\n" + repos_lines + "```\n", encoding="utf-8")
        return root, seed

    def test_multi_repos_become_git_repos(self):
        root, seed = self._multi_seed("  svc-a: ./svc-a\n  svc-b: ./svc-b\n")
        temp, ws, _ = self._stage(seed, root / "none")
        for name in ("svc-a", "svc-b"):
            self.assertTrue((ws / name / ".git").is_dir())
            self.assertEqual(_git(ws / name, "status", "--porcelain"), "")
        self.assertFalse((ws / ".git").exists())
        self.assertFalse((temp / "multi").exists())

    def test_multi_quick_seed_is_multi(self):
        root = Path(tempfile.mkdtemp())
        seed = root / "seeds" / "phase04-multi-quick"
        (seed / "svc-a").mkdir(parents=True)
        (seed / "xddp.config.md").write_text("REPOS:\n  svc-a: ./svc-a\n", encoding="utf-8")
        multi = root / "multi"
        (multi / "svc-a").mkdir(parents=True)
        temp, ws, _ = self._stage(seed, multi)
        self.assertTrue((ws / "svc-a" / ".git").is_dir())
        self.assertFalse((temp / "multi").exists())

    def test_multi_repos_dot_is_skipped_with_warning(self):
        root, seed = self._multi_seed("  svc-a: .\n  svc-b: ./svc-b\n")
        temp, ws, err = self._stage(seed, root / "none")
        self.assertFalse((ws / ".git").exists())
        self.assertTrue((ws / "svc-b" / ".git").is_dir())
        self.assertIn("⚠️", err)

    def test_failed_commit_leaves_no_git_dir(self):
        repo = Path(tempfile.mkdtemp()) / "svc-a"
        repo.mkdir()
        (repo / "m.py").write_text("x=1\n", encoding="utf-8")
        real_run = _subprocess.run

        def _run(cmd, *a, **kw):
            if "commit" in cmd:
                return _subprocess.CompletedProcess(cmd, 1, "", "boom")
            return real_run(cmd, *a, **kw)
        err = _io.StringIO()
        with mock.patch("smoke_full.subprocess.run", side_effect=_run), _redirect_stderr(err):
            ok = sf._init_motherbase_git(repo, repo.parent)
        self.assertFalse(ok)
        self.assertFalse((repo / ".git").exists())
        self.assertIn("⚠️", err.getvalue())


class TestInjectAgentModels(unittest.TestCase):
    def _home_with_agent(self, body):
        home = Path(tempfile.mkdtemp())
        agents = home / ".claude" / "agents"
        agents.mkdir(parents=True)
        (agents / "foo.md").write_text(body, encoding="utf-8")
        return home, agents

    def test_injects_model_and_preserves_keys(self):
        home, agents = self._home_with_agent(
            "---\nname: foo\ndescription: bar\n---\n# Foo\n")
        changed = sf.inject_agent_models(home, {"*": "haiku"})
        self.assertEqual(changed, ["foo.md"])
        text = (agents / "foo.md").read_text(encoding="utf-8")
        self.assertIn("model: haiku", text)
        self.assertIn("name: foo", text)
        self.assertIn("description: bar", text)

    def test_replaces_existing_model(self):
        home, agents = self._home_with_agent(
            "---\nname: foo\nmodel: sonnet\n---\n")
        sf.inject_agent_models(home, {"foo": "haiku"})
        text = (agents / "foo.md").read_text(encoding="utf-8")
        self.assertIn("model: haiku", text)
        self.assertNotIn("model: sonnet", text)

    def test_empty_map_is_noop(self):
        home, agents = self._home_with_agent("---\nname: foo\n---\n")
        self.assertEqual(sf.inject_agent_models(home, {}), [])
        self.assertNotIn("model:", (agents / "foo.md").read_text(encoding="utf-8"))


class TestRunPhase(unittest.TestCase):
    """工程ランナー（plan 4.3）。stage_workspace の subprocess と _invoke_phase をモック。"""

    def _fixture(self, *, with_golden=False, golden_props=None):
        root = Path(tempfile.mkdtemp())
        seeds = root / "seeds"
        seed = seeds / "phase02-single"
        art = seed / "xddp" / "CR-2026-001" / "02_analysis"
        art.mkdir(parents=True)
        (art / "ANA.md").write_text(
            "---\nversion: 1\n---\n# タイトル\n## 4. 分析\nUR-001 を含む。\n",
            encoding="utf-8")
        golden = root / "golden"
        if with_golden:
            golden.mkdir(parents=True)
            import json as _json
            (golden / "phase02-single.json").write_text(
                _json.dumps(golden_props or {}), encoding="utf-8")
        return root, seeds, golden

    def _stub_invoke(self, cost=0.01):
        calls = []

        def _invoke(phase, ws, model, home, auth_env):
            calls.append(phase)
            return {"usage": {"input_tokens": 10, "output_tokens": 5},
                    "total_cost_usd": cost, "_phase": phase}
        return _invoke, calls

    def test_harvest_generates_only_no_golden(self):
        root, seeds, golden = self._fixture()
        invoke, calls = self._stub_invoke()
        b = sf.BudgetTracker(1.0)
        with mock.patch("smoke_full.subprocess.run"):
            r = sf.run_phase("02", budget=b, mode="harvest", seeds_root=seeds,
                             golden_dir=golden, multi_src=root / "none", invoke=invoke)
        self.assertEqual(r["status"], "harvested")
        self.assertIn("properties", r)
        self.assertFalse((golden / "phase02-single.json").exists())  # 書き込まない
        self.assertEqual(calls, ["02"])

    def test_assert_golden_missing_stops_without_invoking(self):
        root, seeds, golden = self._fixture()
        invoke, calls = self._stub_invoke()
        b = sf.BudgetTracker(1.0)
        with mock.patch("smoke_full.subprocess.run"), \
             mock.patch("smoke_full.compare_to_golden") as cmp:
            r = sf.run_phase("02", budget=b, mode="assert", seeds_root=seeds,
                             golden_dir=golden, multi_src=root / "none", invoke=invoke)
        self.assertEqual(r["status"], "golden_missing")
        self.assertEqual(calls, [])          # 未起動＝無駄な消費なし
        cmp.assert_not_called()              # 偽赤を作らない

    def test_assert_passes_when_golden_matches(self):
        root, seeds, golden = self._fixture(
            with_golden=True, golden_props={"required_headings": ["4. 分析"]})
        invoke, _ = self._stub_invoke()
        b = sf.BudgetTracker(1.0)
        with mock.patch("smoke_full.subprocess.run"):
            r = sf.run_phase("02", budget=b, mode="assert", seeds_root=seeds,
                             golden_dir=golden, multi_src=root / "none", invoke=invoke)
        self.assertEqual(r["status"], "ok")
        self.assertEqual(r["violations"], [])

    def test_assert_flags_violations(self):
        root, seeds, golden = self._fixture(
            with_golden=True, golden_props={"required_headings": ["存在しない見出し"]})
        invoke, _ = self._stub_invoke()
        b = sf.BudgetTracker(1.0)
        with mock.patch("smoke_full.subprocess.run"):
            r = sf.run_phase("02", budget=b, mode="assert", seeds_root=seeds,
                             golden_dir=golden, multi_src=root / "none", invoke=invoke)
        self.assertEqual(r["status"], "violations")
        self.assertTrue(r["violations"])

    def test_assert_merges_crs_lint_violations(self):
        """assert 経路で lint_crs_if_present() の結果が compare_to_golden() の violations に
        合流することを検証する（3.1 ステップ3 の run_phase() 配線）。"""
        root = Path(tempfile.mkdtemp())
        seeds = root / "seeds"
        crs_dir = seeds / "phase03-single" / "xddp" / "CR-2026-970" / "03_change-requirements"
        crs_dir.mkdir(parents=True)
        (crs_dir / "CRS-CR-2026-970.md").write_text(CRS_WITH_ERROR, encoding="utf-8")
        golden = root / "golden"
        golden.mkdir(parents=True)
        (golden / "phase03-single.json").write_text("{}", encoding="utf-8")
        invoke, _ = self._stub_invoke()
        b = sf.BudgetTracker(1.0)
        with mock.patch("smoke_full.subprocess.run"):
            r = sf.run_phase("03", budget=b, mode="assert", seeds_root=seeds,
                             golden_dir=golden, multi_src=root / "none", invoke=invoke)
        self.assertEqual(r["status"], "violations")
        self.assertTrue(any("L2" in v for v in r["violations"]))

    def test_invoke_error_skips_golden(self):
        # is_error 応答（セッション上限等）ではゴールデンを書かず invoke_error を返す。
        root, seeds, golden = self._fixture()

        def _invoke(phase, ws, model, home, auth_env):
            return {"is_error": True, "_returncode": 1,
                    "result": "You've hit your session limit", "total_cost_usd": 0.0}
        b = sf.BudgetTracker(1.0)
        with mock.patch("smoke_full.subprocess.run"):
            r = sf.run_phase("02", budget=b, mode="update-golden", seeds_root=seeds,
                             golden_dir=golden, multi_src=root / "none", invoke=_invoke)
        self.assertEqual(r["status"], "invoke_error")
        self.assertFalse((golden / "phase02-single.json").exists())  # 偽ゴールデンを書かない

    def test_update_golden_writes_file(self):
        root, seeds, golden = self._fixture()
        invoke, _ = self._stub_invoke()
        b = sf.BudgetTracker(1.0)
        with mock.patch("smoke_full.subprocess.run"):
            r = sf.run_phase("02", budget=b, mode="update-golden", seeds_root=seeds,
                             golden_dir=golden, multi_src=root / "none", invoke=invoke)
        self.assertEqual(r["status"], "golden_written")
        self.assertTrue((golden / "phase02-single.json").exists())

    def test_update_golden_preserves_handwritten_keys(self):
        """update-golden は抽出対象外の手書きキー（required_headings）を引き継ぎ、
        ids は書き出さず、既存の ids も引き継がない。"""
        root, seeds, golden = self._fixture(
            with_golden=True, golden_props={"required_headings": ["4. 分析"],
                                            "ids": ["OLD-999"]})
        invoke, _ = self._stub_invoke()
        b = sf.BudgetTracker(1.0)
        with mock.patch("smoke_full.subprocess.run"):
            r = sf.run_phase("02", budget=b, mode="update-golden", seeds_root=seeds,
                             golden_dir=golden, multi_src=root / "none", invoke=invoke)
        self.assertEqual(r["status"], "golden_written")
        import json as _json
        written = _json.loads((golden / "phase02-single.json").read_text(encoding="utf-8"))
        self.assertEqual(written["required_headings"], ["4. 分析"])  # 手書きキーは保持
        self.assertNotIn("ids", written)  # ids は書かず、古い ids も引き継がない

    def test_update_golden_recovers_from_corrupt_json(self):
        """壊れた golden（不正 JSON）に対しても update-golden は例外送出せず、
        警告を出したうえで props のみ（全置換相当）で書き出す（#32 の回帰防止）。"""
        root, seeds, golden = self._fixture()
        golden.mkdir(parents=True, exist_ok=True)
        (golden / "phase02-single.json").write_text("{not valid json", encoding="utf-8")
        invoke, _ = self._stub_invoke()
        b = sf.BudgetTracker(1.0)
        with mock.patch("smoke_full.subprocess.run"):
            r = sf.run_phase("02", budget=b, mode="update-golden", seeds_root=seeds,
                             golden_dir=golden, multi_src=root / "none", invoke=invoke)
        self.assertEqual(r["status"], "golden_written")
        import json as _json
        written = _json.loads((golden / "phase02-single.json").read_text(encoding="utf-8"))
        self.assertNotIn("required_headings", written)  # 壊れた旧golden由来のキーは引き継がれない

    def test_calibrate_counts_false_failure(self):
        root, seeds, golden = self._fixture(
            with_golden=True, golden_props={"required_headings": ["存在しない見出し"]})
        invoke, _ = self._stub_invoke()
        b = sf.BudgetTracker(1.0)
        with mock.patch("smoke_full.subprocess.run"):
            r = sf.run_phase("02", budget=b, mode="calibrate", seeds_root=seeds,
                             golden_dir=golden, multi_src=root / "none", invoke=invoke)
        self.assertEqual(r["status"], "calibrated")
        self.assertTrue(r["false_failure"])

    def test_budget_exceeded_raises(self):
        root, seeds, golden = self._fixture()
        invoke, _ = self._stub_invoke(cost=2.0)
        b = sf.BudgetTracker(0.5)
        with mock.patch("smoke_full.subprocess.run"):
            with self.assertRaises(sf.BudgetExceeded):
                sf.run_phase("02", budget=b, mode="harvest", seeds_root=seeds,
                             golden_dir=golden, multi_src=root / "none", invoke=invoke)

    def test_budget_skip_when_cannot_start(self):
        root, seeds, golden = self._fixture()
        invoke, calls = self._stub_invoke()
        b = sf.BudgetTracker(0.01)  # 残 0.01 < est 0.10
        with mock.patch("smoke_full.subprocess.run"):
            r = sf.run_phase("02", budget=b, mode="harvest", seeds_root=seeds,
                             golden_dir=golden, multi_src=root / "none", invoke=invoke)
        self.assertEqual(r["status"], "budget_skip")
        self.assertEqual(calls, [])

    def test_multi_variant_resolves_multi_seed(self):
        root = Path(tempfile.mkdtemp())
        seeds = root / "seeds"
        art = seeds / "phase04-multi" / "xddp" / "CR-2026-001" / "04_specout"
        art.mkdir(parents=True)
        (art / "SPO.md").write_text("# SPO\n", encoding="utf-8")
        golden = root / "golden"
        invoke, _ = self._stub_invoke()
        b = sf.BudgetTracker(1.0)
        with mock.patch("smoke_full.subprocess.run"):
            r = sf.run_phase("04", variant="multi", budget=b, mode="harvest",
                             seeds_root=seeds, golden_dir=golden,
                             multi_src=root / "none", invoke=invoke)
        self.assertEqual(r["seed"], "phase04-multi")
        self.assertEqual(r["status"], "harvested")

    def _fixture04(self):
        root = Path(tempfile.mkdtemp())
        seeds = root / "seeds"
        art = seeds / "phase04-single" / "xddp" / "CR-2026-001" / "04_specout"
        art.mkdir(parents=True)
        (art / "SPO.md").write_text("# SPO\n", encoding="utf-8")
        golden = root / "golden"
        return root, seeds, golden

    def test_gate_stop_resumes_and_merges_usage(self):
        """Step 0.5 ゲート停止（gate-stop）を検出したら _resume_phase を1回呼び、
        usage/cost_usd が両呼び出しの合算値になり、budget へ2回計上されること。"""
        root, seeds, golden = self._fixture04()
        gate_resp = {"stop_reason": "end_turn", "result": sf.GATE_MARKER,
                     "session_id": "sess-123",
                     "usage": {"input_tokens": 10, "output_tokens": 5},
                     "total_cost_usd": 0.01}
        complete_resp = {"usage": {"input_tokens": 100, "output_tokens": 50},
                         "total_cost_usd": 0.20, "_phase": "04"}

        def _invoke(phase, ws, model, home, auth_env):
            return dict(gate_resp)
        resume_calls = []

        def _resume(session_id, ws, model, phase, home, auth_env):
            resume_calls.append(session_id)
            return dict(complete_resp)

        b = sf.BudgetTracker(1.0)
        with mock.patch("smoke_full.subprocess.run"), \
             mock.patch("smoke_full._resume_phase", side_effect=_resume) as resume_mock, \
             mock.patch.object(b, "add_response", wraps=b.add_response) as add_resp:
            r = sf.run_phase("04", budget=b, mode="harvest", seeds_root=seeds,
                             golden_dir=golden, multi_src=root / "none", invoke=_invoke)
        resume_mock.assert_called_once()
        self.assertEqual(resume_calls, ["sess-123"])
        self.assertEqual(add_resp.call_count, 2)
        self.assertEqual(r["usage"]["input_tokens"], 110)
        self.assertEqual(r["usage"]["output_tokens"], 55)
        self.assertAlmostEqual(r["cost_usd"], 0.21)
        self.assertEqual(r["status"], "harvested")

    def test_resume_failure_reports_invoke_error(self):
        """resume 後の応答が invoke_error 相当なら、resume 応答由来のエラーが反映されること。"""
        root, seeds, golden = self._fixture04()
        gate_resp = {"stop_reason": "end_turn", "result": sf.GATE_MARKER,
                     "session_id": "sess-456", "usage": {}, "total_cost_usd": 0.0}
        failed_resume = {"is_error": True, "_returncode": 1,
                         "result": "You've hit your session limit", "usage": {},
                         "total_cost_usd": 0.0}

        def _invoke(phase, ws, model, home, auth_env):
            return dict(gate_resp)

        b = sf.BudgetTracker(1.0)
        with mock.patch("smoke_full.subprocess.run"), \
             mock.patch("smoke_full._resume_phase", return_value=dict(failed_resume)):
            r = sf.run_phase("04", budget=b, mode="harvest", seeds_root=seeds,
                             golden_dir=golden, multi_src=root / "none", invoke=_invoke)
        self.assertEqual(r["status"], "invoke_error")
        self.assertIn("session limit", r["error"])

    def test_non_specout_phase_ignores_gate_marker(self):
        """phase 04 以外は gate-stop 相当の文言があっても _resume_phase を呼ばない（限定の非回帰）。"""
        root = Path(tempfile.mkdtemp())
        seeds = root / "seeds"
        art = seeds / "phase02-single" / "xddp" / "CR-2026-001" / "02_analysis"
        art.mkdir(parents=True)
        (art / "ANA.md").write_text("# タイトル\n", encoding="utf-8")
        golden = root / "golden"
        gate_like_resp = {"stop_reason": "end_turn", "result": sf.GATE_MARKER,
                          "session_id": "sess-789", "usage": {}, "total_cost_usd": 0.0}

        def _invoke(phase, ws, model, home, auth_env):
            return dict(gate_like_resp)

        b = sf.BudgetTracker(1.0)
        with mock.patch("smoke_full.subprocess.run"), \
             mock.patch("smoke_full._resume_phase") as resume_mock:
            r = sf.run_phase("02", budget=b, mode="harvest", seeds_root=seeds,
                             golden_dir=golden, multi_src=root / "none", invoke=_invoke)
        resume_mock.assert_not_called()
        self.assertEqual(r["status"], "harvested")

    def test_normal_completion_does_not_resume(self):
        """phase 04 で gate-stop でない（通常完走）場合、_resume_phase を呼ばず
        budget.add_response は1回だけ呼ばれること。"""
        root, seeds, golden = self._fixture04()
        invoke, _ = self._stub_invoke()
        b = sf.BudgetTracker(1.0)
        with mock.patch("smoke_full.subprocess.run"), \
             mock.patch("smoke_full._resume_phase") as resume_mock, \
             mock.patch.object(b, "add_response", wraps=b.add_response) as add_resp:
            r = sf.run_phase("04", budget=b, mode="harvest", seeds_root=seeds,
                             golden_dir=golden, multi_src=root / "none", invoke=invoke)
        resume_mock.assert_not_called()
        self.assertEqual(add_resp.call_count, 1)
        self.assertEqual(r["status"], "harvested")

    def test_first_response_invoke_error_skips_resume(self):
        """phase 04 で1回目応答が invoke_error 相当なら、`not _invoke_failed(resp)` ガードにより
        _resume_phase を呼ばず、resume 追加前と同一の早期 return を通ること。"""
        root, seeds, golden = self._fixture04()
        failed_resp = {"is_error": True, "_returncode": 1,
                       "result": "You've hit your session limit", "usage": {},
                       "total_cost_usd": 0.0}

        def _invoke(phase, ws, model, home, auth_env):
            return dict(failed_resp)

        b = sf.BudgetTracker(1.0)
        with mock.patch("smoke_full.subprocess.run"), \
             mock.patch("smoke_full._resume_phase") as resume_mock:
            r = sf.run_phase("04", budget=b, mode="harvest", seeds_root=seeds,
                             golden_dir=golden, multi_src=root / "none", invoke=_invoke)
        resume_mock.assert_not_called()
        self.assertEqual(r["status"], "invoke_error")
        self.assertIn("session limit", r["error"])


TRACE_CR = "CR-2026-970"

# 追跡照合のシード CRS（§2 に UR・SR・SP。§7 変更履歴に旧 ID）。
CRS_TRACE = """# 変更要求仕様書

## 1. 文書概要

## 2. 要求と仕様（USDM）

### ＜機能要求＞

#### CR-2026-970-UR-001 テスト用UR
- **理由：** テスト目的

##### ＜要求グループ＞

###### CR-2026-970-SR-001-001 テスト用SR
- **理由：** テストSR理由

**＜仕様グループA＞**

- **CR-2026-970-SP-001-001.001**：範囲外の値を拒否する

## 7. 変更履歴

- CR-2026-970-SP-009-009.009 を削除した
"""

# §2 の見出しが無い CRS（SP は CRS_SP_ITEM_RE の形）。
CRS_NO_SEC2 = """# 変更要求仕様書

#### CR-2026-970-UR-001 テスト用UR
- **理由：** テスト目的

- **CR-2026-970-SP-001-001.001**：範囲外の値を拒否する
"""

# §2 に形式B の SP があるが、SP の行が CRS_SP_ITEM_RE の形でない CRS。
CRS_SP_BAD_FORMAT = """# 変更要求仕様書

## 2. 要求と仕様（USDM）

#### CR-2026-970-UR-001 テスト用UR

- CR-2026-970-SP-001-001.001：範囲外の値を拒否する
"""

# §2 に SP が無い CRS（UR・SR だけ）。
CRS_NO_SP = """# 変更要求仕様書

## 2. 要求と仕様（USDM）

#### CR-2026-970-UR-001 テスト用UR

###### CR-2026-970-SR-001-001 テスト用SR
"""

# 行全体を取り消し線にした SP（002）と、印だけを付けた SP（003）を持つ CRS。
CRS_STRUCK = CRS_TRACE.replace(
    "- **CR-2026-970-SP-001-001.001**：範囲外の値を拒否する\n",
    "- **CR-2026-970-SP-001-001.001**：範囲外の値を拒否する\n"
    "- ~~**CR-2026-970-SP-001-001.002**：古い仕様~~\n"
    "- **CR-2026-970-SP-001-001.003**：~~古い仕様~~ ~~廃止~~\n")


def _funcmap(*sps):
    rows = "".join(f"| {sp} | svc-a | src/a.py |\n" for sp in sps)
    return ("# 機能マップ\n\n| 機能ID／仕様項目 | リポジトリ | ファイルパス |\n"
            "|---|---|---|\n" + rows)


def _chd_index(cr=TRACE_CR):
    return (f"# 変更設計書\n\n## 2. UR別ファイル一覧\n\n| UR | ファイル |\n|---|---|\n"
            f"| {cr}-UR-001 | [CHD]({'CHD-' + cr + '-UR-001.md'}) |\n")


def _chd_content(*rows):
    body = "".join(f"| {sp} | 仕様 | {changed} |\n" for sp, changed in rows)
    return ("# 変更設計書\n\n## 4. トレーサビリティマトリクス\n\n"
            "| SP-ID | 仕様名 | 変更ファイル |\n|---|---|---|\n" + body)


def _tsp(rows, sec2=""):
    body = "".join(f"| {sp} | 概要 | ○ | {state} |\n" for sp, state in rows)
    return ("# テスト仕様書\n\n## 2. テスト方針\n\n" + sec2 + "\n\n## 4. 網羅性マトリックス\n\n"
            "### 4.1 SP網羅マトリックス（SP × TC）\n\n"
            "| SP番号 | SP概要 | TC-001 | 網羅状況 |\n|---|---|---|---|\n" + body
            + "\n## 5. 気づき・提案メモ\n")


class TestIdRegex(unittest.TestCase):
    def test_formb_matches_whole_id_only(self):
        r = sf._formb_id_re(TRACE_CR)
        self.assertEqual(r.findall("CR-2026-970-SP-001-001.001 を見る"),
                         ["CR-2026-970-SP-001-001.001"])
        self.assertEqual(r.findall("CR-2026-970-funcmap"), [])
        self.assertEqual(r.findall("CR-2026-970-SP-001-001 は枝番なし"), [])
        self.assertEqual(r.findall("crs-scope-CR-2026-970-UR-001.md"), [])
        self.assertEqual(r.findall("CR-2026-970-UR-001 と CR-2026-970-SR-001-002"),
                         ["CR-2026-970-UR-001", "CR-2026-970-SR-001-002"])

    def test_formb_does_not_assume_cr_shape(self):
        r = sf._formb_id_re("PRJ_X-12")
        self.assertEqual(r.findall("PRJ_X-12-SP-001-001.001"), ["PRJ_X-12-SP-001-001.001"])

    def test_formb_matches_when_japanese_follows(self):
        r = sf._formb_id_re(TRACE_CR)
        self.assertEqual(r.findall("CR-2026-970-SP-001-001.001を拒否"),
                         ["CR-2026-970-SP-001-001.001"])

    def test_bare_id_re(self):
        self.assertEqual(sf.BARE_ID_RE.findall("CR-2026-970-SP-001-001.001"), [])
        self.assertEqual(sf.BARE_ID_RE.findall("CRS SP-001-001.001"), ["SP-001-001.001"])
        self.assertEqual(sf.BARE_ID_RE.findall("UR-001を見る"), ["UR-001"])


class TestFindArtifactDir(unittest.TestCase):
    def setUp(self):
        self.ws = Path(tempfile.mkdtemp())

    def test_glob_match_and_none(self):
        self.assertIsNone(sf.find_artifact_dir(self.ws, "04"))
        d = self.ws / "xddp" / TRACE_CR / "04_specout"
        d.mkdir(parents=True)
        self.assertEqual(sf.find_artifact_dir(self.ws, "04"), d)

    def test_close_depends_on_docs_dir(self):
        self.assertIsNone(sf.find_artifact_dir(self.ws, "close"))
        (self.ws / "baseline_docs").mkdir()
        self.assertEqual(sf.find_artifact_dir(self.ws, "close"), self.ws / "baseline_docs")


class TestTraceIds(unittest.TestCase):
    """ID の追跡照合（trace_ids）。シードと成果物を同じ一時ディレクトリに置く。"""

    def _ws(self, crs=CRS_TRACE, cr=TRACE_CR):
        ws = Path(tempfile.mkdtemp())
        if crs is not None:
            d = ws / "xddp" / cr / "03_change-requirements"
            d.mkdir(parents=True)
            (d / f"CRS-{cr}.md").write_text(crs, encoding="utf-8")
        return ws

    def _put(self, ws, rel, text):
        f = ws / "xddp" / TRACE_CR / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")

    def _mkart(self, ws, phase):
        (ws / sf.DEFAULT_PHASE_ARTIFACT_GLOB[phase].replace("CR-*", TRACE_CR)).mkdir(
            parents=True, exist_ok=True)
        return ws

    def _trace(self, ws, phase, seed_name=None):
        return sf.trace_ids(phase, seed_name or f"phase{phase}-single", ws, ws)

    def test_expected_ids_from_section2_only(self):
        ws = self._ws()
        cr, ids = sf.expected_ids_from_seed(ws)
        self.assertEqual(cr, TRACE_CR)
        self.assertEqual(ids, {"CR-2026-970-UR-001", "CR-2026-970-SR-001-001",
                               "CR-2026-970-SP-001-001.001"})  # §7 の旧 ID は入らない

    # --- strict（04・06・09）-----------------------------------------------------

    def test_04_funcmap_present_passes(self):
        ws = self._ws()
        self._put(ws, "04_specout/svc-a/SPO-CR-2026-970-funcmap.md",
                  _funcmap("CR-2026-970-SP-001-001.001"))
        self._put(ws, "04_specout/svc-a/SPO-CR-2026-970.md",
                  "CR-2026-970-UR-001 CR-2026-970-SR-001-001\n")
        v, a = self._trace(ws, "04")
        self.assertEqual(v, [])
        self.assertEqual(a, [])

    def test_04_funcmap_missing_sp_is_violation(self):
        ws = self._ws()
        self._put(ws, "04_specout/svc-a/SPO-CR-2026-970-funcmap.md", _funcmap("CR-2026-970-SP-001-001.002"))
        # CRS の写し・中間ファイルに SP があっても欄に無ければ違反
        self._put(ws, "04_specout/svc-a/crs-scope-CR-2026-970-UR-001.md", "CR-2026-970-SP-001-001.001\n")
        self._put(ws, "04_specout/svc-a/work/x.md", "CR-2026-970-SP-001-001.001\n")
        v, _ = self._trace(ws, "04")
        self.assertEqual(len(v), 1)
        self.assertIn("funcmap", v[0])
        self.assertIn("CR-2026-970-SP-001-001.001", v[0])

    def test_04_bare_sp_in_funcmap_is_violation(self):
        ws = self._ws()
        self._put(ws, "04_specout/svc-a/SPO-CR-2026-970-funcmap.md", _funcmap("SP-001-001.001"))
        v, a = self._trace(ws, "04")
        self.assertTrue(any("strict" in x for x in v))
        self.assertTrue(any("CR の接頭辞の無い ID" in x for x in a))

    def test_04_cross_funcmap_not_read(self):
        ws = self._ws()
        self._put(ws, "04_specout/cross/SPO-CR-2026-970-funcmap.md", _funcmap("CR-2026-970-SP-001-001.001"))
        v, _ = self._trace(ws, "04")
        self.assertTrue(v)

    def test_06_chd_section4(self):
        ws = self._ws()
        self._put(ws, "06_design/svc-a/CHD-CR-2026-970.md", _chd_index())
        self._put(ws, "06_design/svc-a/CHD-CR-2026-970-UR-001.md",
                  _chd_content(("CR-2026-970-SP-001-001.001", "src/a.py")))
        v, _ = self._trace(ws, "06")
        self.assertEqual(v, [])

    def test_06_chd_unchanged_row_is_violation(self):
        ws = self._ws()
        self._put(ws, "06_design/svc-a/CHD-CR-2026-970.md", _chd_index())
        self._put(ws, "06_design/svc-a/CHD-CR-2026-970-UR-001.md",
                  _chd_content(("CR-2026-970-SP-001-001.001", "-")))
        v, _ = self._trace(ws, "06")
        self.assertTrue(any("CHD §4" in x for x in v))

    def test_06_cross_chd_counts(self):
        ws = self._ws()
        self._put(ws, "06_design/cross/CHD-CR-2026-970-cross.md",
                  _chd_content(("CR-2026-970-SP-001-001.001", "proto/x")))
        v, _ = self._trace(ws, "06")
        self.assertEqual(v, [])

    def test_09_tsp_matrix(self):
        ws = self._ws()
        self._put(ws, "09_test-spec/svc-a/TSP-CR-2026-970.md",
                  _tsp([("CR-2026-970-SP-001-001.001", "✅ 1件")]))
        v, _ = self._trace(ws, "09")
        self.assertEqual(v, [])

    def test_09_cross_mark_row_is_violation(self):
        ws = self._ws()
        self._put(ws, "09_test-spec/svc-a/TSP-CR-2026-970.md",
                  _tsp([("CR-2026-970-SP-001-001.001", "❌ 未カバー")]))
        v, _ = self._trace(ws, "09")
        self.assertTrue(any("TSP §4.1" in x for x in v))

    def test_09_excluded_in_section2_is_advisory(self):
        ws = self._ws()
        self._put(ws, "09_test-spec/svc-a/TSP-CR-2026-970.md",
                  _tsp([], sec2="- CR-2026-970-SP-001-001.001 は手動確認のため対象外"))
        v, a = self._trace(ws, "09")
        self.assertEqual(v, [])
        self.assertTrue(any("TSP §4.1 に無く §2 にある SP" in x for x in a))

    def test_no_section2_heading_skips_advisory_but_keeps_strict(self):
        for phase in ("04", "09"):
            ws = self._mkart(self._ws(crs=CRS_NO_SEC2), phase)
            v, a = self._trace(ws, phase)
            self.assertTrue(any("strict" in x for x in v), phase)  # crs_model.crs_sp_ids の全文で期待値を求める
            self.assertTrue(any("§2 から ID を取れない" in x for x in a), phase)
        ws = self._mkart(self._ws(crs=CRS_NO_SEC2), "06")
        v, a = self._trace(ws, "06")
        self.assertTrue(any("strict" in x for x in v))  # 全文へのフォールバック
        self.assertTrue(any("§2 から ID を取れない" in x for x in a))

    def test_expected_sp_zero_is_advisory(self):
        for phase in ("04", "09"):
            ws = self._mkart(self._ws(crs=CRS_SP_BAD_FORMAT), phase)
            v, a = self._trace(ws, phase)
            self.assertEqual(v, [], phase)
            self.assertTrue(any("SP を列挙できないため" in x for x in a), phase)
        ws = self._mkart(self._ws(crs=CRS_NO_SP), "06")
        v, a = self._trace(ws, "06")
        self.assertEqual(v, [])
        self.assertTrue(any("SP を列挙できないため" in x for x in a))

    def test_struck_sps(self):
        # 04: 行全体の取り消し線（002）は期待値に入らず、印だけの SP（003）は入る
        ws = self._ws(crs=CRS_STRUCK)
        self._put(ws, "04_specout/svc-a/SPO-CR-2026-970-funcmap.md", _funcmap("CR-2026-970-SP-001-001.001"))
        v, _ = self._trace(ws, "04")
        self.assertEqual(len(v), 1)
        self.assertIn("CR-2026-970-SP-001-001.003", v[0])
        self.assertNotIn("CR-2026-970-SP-001-001.002", v[0])
        # 06: 04 と同じ SP 項目（crs_model.crs_sp_ids）なので、項目全体を消した .002 は入らない
        self.assertEqual(sf._expected_strict_sps("06", CRS_STRUCK.split("\n"), TRACE_CR),
                         {"CR-2026-970-SP-001-001.001", "CR-2026-970-SP-001-001.003"})
        # 09: 印だけの SP を §2 の理由つきで外すと advisory、理由なしで外すと違反
        ws = self._ws(crs=CRS_STRUCK)
        self._put(ws, "09_test-spec/svc-a/TSP-CR-2026-970.md",
                  _tsp([("CR-2026-970-SP-001-001.001", "✅ 1件")],
                       sec2="- CR-2026-970-SP-001-001.003 は廃止のため対象外"))
        v, a = self._trace(ws, "09")
        self.assertEqual(v, [])
        self.assertTrue(any("CR-2026-970-SP-001-001.003" in x for x in a))
        ws = self._ws(crs=CRS_STRUCK)
        self._put(ws, "09_test-spec/svc-a/TSP-CR-2026-970.md",
                  _tsp([("CR-2026-970-SP-001-001.001", "✅ 1件")]))
        v, _ = self._trace(ws, "09")
        self.assertTrue(any("CR-2026-970-SP-001-001.003" in x for x in v))

    # --- advisory ----------------------------------------------------------------

    def test_advisory_missing_ur_sr_and_bare_ids(self):
        ws = self._ws()
        self._put(ws, "05_architecture/svc-a/DSN-CR-2026-970.md",
                  "CR-2026-970-SP-001-001.001 と UR-001 を見る\n")
        v, a = self._trace(ws, "05")
        self.assertEqual(v, [])
        missing = [x for x in a if "成果物に無い" in x]
        self.assertEqual(len(missing), 1)
        self.assertIn("CR-2026-970-SR-001-001", missing[0])
        self.assertNotIn("CR-2026-970-UR-001", missing[0])  # 接頭辞なしで書かれていれば追跡とみなす
        self.assertTrue(any("CR の接頭辞の無い ID: ['UR-001']" in x for x in a))

    def test_advisory_skips_crs_scope_and_work(self):
        ws = self._ws()
        self._put(ws, "05_architecture/svc-a/crs-scope-CR-2026-970-UR-001.md", CRS_TRACE)
        self._put(ws, "05_architecture/svc-a/work/x.md", CRS_TRACE)
        self._put(ws, "05_architecture/svc-a/DSN.md", "# 方式\n")
        _, a = self._trace(ws, "05")
        self.assertTrue(any("成果物に無い" in x and "CR-2026-970-UR-001" in x for x in a))

    # --- 照合できない場合 -----------------------------------------------------------

    def test_artifact_dir_missing(self):
        ws = self._ws()
        v, a = self._trace(ws, "04")
        self.assertEqual(v, ["成果物ディレクトリが無い: xddp/CR-*/04_specout"])
        self.assertEqual(a, [])
        v, a = self._trace(ws, "05")
        self.assertEqual(v, [])
        self.assertEqual(a, ["成果物ディレクトリが無い: xddp/CR-*/05_architecture"])

    def test_seed_without_cr_or_crs(self):
        for phase in ("04", "06", "09"):
            ws = self._mkart(self._ws(crs=None), phase)
            v, a = self._trace(ws, phase)
            self.assertTrue(any("CR ディレクトリまたは CRS が無い" in x for x in v), phase)
        for phase in ("05", "07", "10", "11"):
            ws = self._mkart(self._ws(crs=None), phase)
            v, a = self._trace(ws, phase)
            self.assertEqual(v, [], phase)
            self.assertTrue(any("CR ディレクトリまたは CRS が無い" in x for x in a), phase)
        for phase in ("02", "03"):
            self.assertEqual(self._trace(self._ws(crs=None), phase), ([], []))

    def test_excluded_seed(self):
        ws = self._ws()
        self.assertEqual(self._trace(ws, "05", "phase05-single-quick"), ([], []))
        _, a = self._trace(ws, "05", "phase05-multi-quick")
        self.assertTrue(any("成果物ディレクトリが無い" in x for x in a))


class TestRunPhaseIdTrace(unittest.TestCase):
    """run_phase での追跡照合の配線（モード・ゴールデンの書き出し・status）。"""

    def _fixture(self, seed_name, *, golden_props=None, artifacts=None, crs=CRS_TRACE):
        root = Path(tempfile.mkdtemp())
        seeds = root / "seeds"
        seed = seeds / seed_name
        d = seed / "xddp" / TRACE_CR / "03_change-requirements"
        d.mkdir(parents=True)
        (d / f"CRS-{TRACE_CR}.md").write_text(crs, encoding="utf-8")
        for rel, text in (artifacts or {}).items():
            f = seed / "xddp" / TRACE_CR / rel
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(text, encoding="utf-8")
        golden = root / "golden"
        golden.mkdir()
        if golden_props is not None:
            (golden / f"{seed_name}.json").write_text(json.dumps(golden_props), encoding="utf-8")
        return root, seeds, golden

    def _run(self, phase, mode, root, seeds, golden, variant="single"):
        def _invoke(phase, ws, model, home, auth_env):
            return {"usage": {"input_tokens": 1}, "total_cost_usd": 0.0, "_phase": phase}
        with mock.patch("smoke_full.subprocess.run"):
            return sf.run_phase(phase, variant=variant, budget=sf.BudgetTracker(1.0), mode=mode,
                                seeds_root=seeds, golden_dir=golden,
                                multi_src=root / "none", invoke=_invoke)

    def test_assert_strict_violation_and_advisory(self):
        root, seeds, golden = self._fixture(
            "phase04-single", golden_props={},
            artifacts={"04_specout/svc-a/SPO-CR-2026-970-funcmap.md": _funcmap()})
        r = self._run("04", "assert", root, seeds, golden)
        self.assertEqual(r["status"], "violations")
        self.assertTrue(any("funcmap" in v for v in r["violations"]))
        self.assertTrue(any("成果物に無い" in a for a in r["advisories"]))

    def test_assert_advisory_only_is_ok(self):
        root, seeds, golden = self._fixture(
            "phase05-single", golden_props={},
            artifacts={"05_architecture/svc-a/DSN.md": "# 方式\n"})
        r = self._run("05", "assert", root, seeds, golden)
        self.assertEqual(r["status"], "ok")
        self.assertTrue(r["advisories"])

    def test_calibrate_advisory_not_false_failure(self):
        root, seeds, golden = self._fixture(
            "phase05-single", golden_props={},
            artifacts={"05_architecture/svc-a/DSN.md": "# 方式\n"})
        r = self._run("05", "calibrate", root, seeds, golden)
        self.assertFalse(r["false_failure"])
        self.assertTrue(r["advisories"])

    def test_assert_missing_artifact_dir(self):
        root, seeds, golden = self._fixture("phase04-single", golden_props={})
        r = self._run("04", "assert", root, seeds, golden)
        self.assertEqual(r["status"], "violations")
        self.assertIn("成果物ディレクトリが無い: xddp/CR-*/04_specout", r["violations"])
        root, seeds, golden = self._fixture("phase05-single", golden_props={})
        r = self._run("05", "assert", root, seeds, golden)
        self.assertIn("成果物ディレクトリが無い: xddp/CR-*/05_architecture", r["advisories"])

    def test_assert_multi_quick_is_traced(self):
        root, seeds, golden = self._fixture("phase05-multi-quick", golden_props={})
        r = self._run("05", "assert", root, seeds, golden, variant="multi-quick")
        self.assertTrue(any("成果物ディレクトリが無い" in a for a in r["advisories"]))

    def test_update_golden_strict_violation_does_not_write(self):
        prev = {"required_headings": ["X"]}
        root, seeds, golden = self._fixture(
            "phase04-single", golden_props=prev,
            artifacts={"04_specout/svc-a/SPO-CR-2026-970-funcmap.md": _funcmap()})
        r = self._run("04", "update-golden", root, seeds, golden)
        self.assertEqual(r["status"], "violations")
        self.assertEqual(json.loads((golden / "phase04-single.json").read_text(encoding="utf-8")), prev)

    def test_update_golden_advisory_only_writes(self):
        root, seeds, golden = self._fixture(
            "phase04-single",
            artifacts={"04_specout/svc-a/SPO-CR-2026-970-funcmap.md":
                       _funcmap("CR-2026-970-SP-001-001.001")})
        r = self._run("04", "update-golden", root, seeds, golden)
        self.assertEqual(r["status"], "golden_written")
        self.assertTrue(any("成果物に無い" in a for a in r["advisories"]))
        written = json.loads((golden / "phase04-single.json").read_text(encoding="utf-8"))
        self.assertNotIn("ids", written)

    def test_update_golden_missing_artifact_dir_does_not_write(self):
        cases = [("02", "single", "phase02-single"), ("05", "single", "phase05-single"),
                 ("05", "single-quick", "phase05-single-quick"),
                 ("close", "single", "phaseClose-single"), ("04", "single", "phase04-single")]
        for phase, variant, seed_name in cases:
            prev = {"required_headings": ["X"]}
            root, seeds, golden = self._fixture(seed_name, golden_props=prev)
            r = self._run(phase, "update-golden", root, seeds, golden, variant=variant)
            self.assertEqual(r["status"], "violations", seed_name)
            self.assertEqual(len(r["violations"]), 1, seed_name)
            self.assertIn("成果物ディレクトリが無いためゴールデンを書き出さない", r["violations"][0])
            self.assertEqual(r["advisories"], [], seed_name)
            self.assertEqual(
                json.loads((golden / f"{seed_name}.json").read_text(encoding="utf-8")), prev)


PAD_LEDGER = """# 文書化済みファイル台帳 — CR-2026-970 / svc-a

| ファイルパス | モジュール | モジュールディレクトリ | 工程 | 関係する振る舞い（CRS） |
|---|---|---|---|---|
| src/mod_a2.py | mod_a2 | src | 下調べ | CR-2026-970-UR-001 |
| rules/batch.py | rules | rules | 下調べ | CR-2026-970-UR-001 |
"""

PAD_MADE = """```
check_batch
  └─ ループ: values の各 v
       └─ 条件: v is None
```
"""
PAD_NA_BODY = "対象外\n"
PAD_TEMPLATE_BODY = """> アルゴリズム・制御構造の詳細。

```
{PADをテキスト・インデント形式で記述}
{処理名}
  ├─ 条件: {条件式}
```
"""


def _spo_integrated(pad_by_module: dict) -> str:
    parts = ["# スペックアウト資料（サマリー）\n\n## 2. 全体アーキテクチャ図\n\n図\n"]
    for letter, (mod, body) in zip("AB", pad_by_module.items()):
        parts.append(f"\n## 2.{letter}. {mod}\n\n### 2.{letter}.8 モジュール内ダイアグラム\n\n"
                     f"#### 2.{letter}.8.3 データ構造\n\n表\n\n"
                     f"#### 2.{letter}.8.4 PAD（問題分析図）\n\n"
                     "> テンプレートの説明\n\n" + body +
                     f"\n#### 2.{letter}.8.5 タイミング図\n\n対象外\n")
    parts.append("\n## 3. モジュール間シーケンス図\n\n図\n")
    return "".join(parts)


def _module_doc(body: str) -> str:
    return ("# モジュール資料\n\n## 4. モジュール内ダイアグラム\n\n"
            "### 4.4 PAD（問題分析図）\n\n> 説明\n\n" + body +
            "\n### 4.5 タイミング図\n\n対象外\n\n## 5. 変更履歴\n")


class TestCheckPadExpectations(unittest.TestCase):
    """`check_pad_expectations`（advisory。0トークン）。"""

    def _ws(self, *, spo=None, modules=None, ledger=PAD_LEDGER, specout=True):
        ws = Path(tempfile.mkdtemp())
        d = ws / "xddp" / TRACE_CR / "04_specout" / "svc-a"
        if not specout:
            (ws / "xddp" / TRACE_CR).mkdir(parents=True)
            return ws
        d.mkdir(parents=True)
        if ledger is not None:
            (d / "work").mkdir()
            (d / "work" / "documented-files.md").write_text(ledger, encoding="utf-8")
        if spo is not None:
            (d / f"SPO-{TRACE_CR}.md").write_text(spo, encoding="utf-8")
        if modules is not None:
            (d / "modules").mkdir()
            for name, text in modules.items():
                (d / "modules" / f"{name}-spo.md").write_text(text, encoding="utf-8")
        return ws

    def _check(self, ws, seed="phase04-single"):
        return sf.check_pad_expectations(seed, ws, {})

    def test_integrated_ok(self):
        ws = self._ws(spo=_spo_integrated({"mod_a2": PAD_NA_BODY, "rules": PAD_MADE}))
        self.assertEqual(self._check(ws), [])
        self.assertEqual(self._check(ws, "phase04-single-quick"), [])

    def test_split_ok(self):
        ws = self._ws(modules={"mod_a2": _module_doc(PAD_NA_BODY), "rules": _module_doc(PAD_MADE)})
        self.assertEqual(self._check(ws), [])

    def test_make_expected_but_na(self):
        ws = self._ws(spo=_spo_integrated({"mod_a2": PAD_NA_BODY, "rules": PAD_NA_BODY}))
        a = self._check(ws)
        self.assertEqual(len(a), 1)
        self.assertIn("svc-a/rules 期待=作る 実際=対象外", a[0])

    def test_na_expected_but_made(self):
        ws = self._ws(modules={"mod_a2": _module_doc(PAD_MADE), "rules": _module_doc(PAD_MADE)})
        a = self._check(ws)
        self.assertEqual(len(a), 1)
        self.assertIn("svc-a/src 期待=対象外 実際=作る", a[0])

    def test_na_with_reason_line(self):
        body = "対象外\n\n分岐が1つだけで、入れ子が無いため。\n"
        ws = self._ws(spo=_spo_integrated({"mod_a2": body, "rules": PAD_MADE}))
        self.assertEqual(self._check(ws), [])

    def test_template_placeholder_is_unfilled(self):
        ws = self._ws(spo=_spo_integrated({"mod_a2": PAD_NA_BODY, "rules": PAD_TEMPLATE_BODY}))
        a = self._check(ws)
        self.assertEqual(len(a), 1)
        self.assertIn("実際=未記入", a[0])

    def test_empty_body_is_unknown(self):
        ws = self._ws(spo=_spo_integrated({"mod_a2": PAD_NA_BODY, "rules": ""}))
        a = self._check(ws)
        self.assertEqual(len(a), 1)
        self.assertIn("実際=不明", a[0])
        self.assertTrue(a[0].endswith("（空））"), a[0])

    def test_text_without_na_is_unknown(self):
        body = "check_batch はループの中で分岐する。\n"
        ws = self._ws(spo=_spo_integrated({"mod_a2": PAD_NA_BODY, "rules": body}))
        a = self._check(ws)
        self.assertEqual(len(a), 1)
        self.assertIn("実際=不明", a[0])
        self.assertIn("check_batch はループの中で分岐する。", a[0])

    def test_ledger_dir_with_trailing_slash(self):
        ledger = PAD_LEDGER.replace("| src | 下調べ", "| src/ | 下調べ").replace(
            "| rules | 下調べ", "| `./rules/` | 下調べ")
        ws = self._ws(ledger=ledger, spo=_spo_integrated({"mod_a2": PAD_NA_BODY, "rules": PAD_MADE}))
        self.assertEqual(self._check(ws), [])

    def test_module_not_documented(self):
        ledger = "\n".join(PAD_LEDGER.splitlines()[:-1]) + "\n"
        ws = self._ws(ledger=ledger, spo=_spo_integrated({"mod_a2": PAD_NA_BODY}))
        a = self._check(ws)
        self.assertEqual(len(a), 1)
        self.assertIn("資料にされていない: svc-a/rules", a[0])

    def test_pad_section_missing(self):
        spo = _spo_integrated({"mod_a2": PAD_NA_BODY}) + "\n## 2.B. rules\n\n本文\n"
        ws = self._ws(spo=spo)
        a = self._check(ws)
        self.assertEqual(len(a), 1)
        self.assertIn("PAD の節が無い: svc-a/rules", a[0])

    def test_no_specout_dir(self):
        a = self._check(self._ws(specout=False))
        self.assertEqual(a, ["PAD の検査をしない: 台帳が無い: svc-a"])

    def test_no_ledger(self):
        a = self._check(self._ws(ledger=None, spo=_spo_integrated({"rules": PAD_MADE})))
        self.assertEqual(a, ["PAD の検査をしない: 台帳が無い: svc-a"])

    def test_seed_not_in_table(self):
        ws = self._ws(spo=_spo_integrated({"mod_a2": PAD_MADE, "rules": PAD_NA_BODY}))
        self.assertEqual(self._check(ws, "phase04-multi"), [])
        self.assertEqual(self._check(ws, "phase05-single"), [])


class TestRunPhasePadCheck(unittest.TestCase):
    """run_phase での PAD の検査の配線（呼ぶ位置・advisory だけに入ること）。"""

    _fixture = TestRunPhaseIdTrace._fixture
    _run = TestRunPhaseIdTrace._run

    def test_update_golden_strict_violation_keeps_pad_advisory(self):
        prev = {"required_headings": ["X"]}
        root, seeds, golden = self._fixture(
            "phase04-single", golden_props=prev,
            artifacts={
                "04_specout/svc-a/SPO-CR-2026-970-funcmap.md": _funcmap(),
                "04_specout/svc-a/work/documented-files.md": PAD_LEDGER,
                f"04_specout/svc-a/SPO-{TRACE_CR}.md":
                    _spo_integrated({"mod_a2": PAD_NA_BODY, "rules": PAD_NA_BODY}),
            })
        r = self._run("04", "update-golden", root, seeds, golden)
        self.assertEqual(r["status"], "violations")
        self.assertEqual(json.loads((golden / "phase04-single.json").read_text(encoding="utf-8")), prev)
        self.assertTrue(any("PAD が期待と違う: svc-a/rules" in a for a in r["advisories"]),
                        r["advisories"])
        self.assertFalse(any("PAD" in v for v in r["violations"]))

    def test_non_04_phase_has_no_pad_advisory(self):
        root, seeds, golden = self._fixture(
            "phase05-single", golden_props={},
            artifacts={"05_architecture/svc-a/DSN.md": "# 方式\n"})
        r = self._run("05", "assert", root, seeds, golden)
        self.assertFalse(any("PAD" in a for a in r["advisories"]))


class TestIsSpecoutGateStop(unittest.TestCase):
    """`_is_specout_gate_stop`（純関数）。"""

    def test_matches_stop_reason_and_marker(self):
        resp = {"stop_reason": "end_turn", "result": f"...{sf.GATE_MARKER}..."}
        self.assertTrue(sf._is_specout_gate_stop(resp))

    def test_false_when_stop_reason_differs(self):
        resp = {"stop_reason": "max_turns", "result": sf.GATE_MARKER}
        self.assertFalse(sf._is_specout_gate_stop(resp))

    def test_false_when_marker_absent(self):
        resp = {"stop_reason": "end_turn", "result": "completed normally"}
        self.assertFalse(sf._is_specout_gate_stop(resp))


class TestMergeUsage(unittest.TestCase):
    """`_merge_usage`（純関数）。"""

    def test_sums_token_keys_and_cost(self):
        a = {"input_tokens": 10, "output_tokens": 5,
             "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0,
             "total_tokens": 15, "cost_usd": 0.01, "reported": True}
        b = {"input_tokens": 100, "output_tokens": 50,
             "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0,
             "total_tokens": 150, "cost_usd": 0.20, "reported": True}
        out = sf._merge_usage(a, b)
        self.assertEqual(out["input_tokens"], 110)
        self.assertEqual(out["output_tokens"], 55)
        self.assertEqual(out["total_tokens"], 165)
        self.assertAlmostEqual(out["cost_usd"], 0.21)

    def test_reported_is_or_not_sum(self):
        base = {k: 0 for k in sf.USAGE_TOKEN_KEYS}
        a = {**base, "cost_usd": 0.0, "reported": True}
        b = {**base, "cost_usd": 0.0, "reported": False}
        self.assertTrue(sf._merge_usage(a, b)["reported"])
        self.assertTrue(sf._merge_usage(b, a)["reported"])
        self.assertFalse(sf._merge_usage(b, dict(b))["reported"])

    def test_extra_keys_present_in_both_are_summed(self):
        base = {k: 0 for k in sf.USAGE_TOKEN_KEYS}
        a = {**base, "cost_usd": 0.0, "reported": True, "num_turns": 6, "duration_ms": 1000}
        b = {**base, "cost_usd": 0.0, "reported": True, "num_turns": 2, "duration_ms": 500}
        out = sf._merge_usage(a, b)
        self.assertEqual(out["num_turns"], 8)
        self.assertEqual(out["duration_ms"], 1500)

    def test_extra_keys_present_in_only_one_side_are_kept_as_is(self):
        base = {k: 0 for k in sf.USAGE_TOKEN_KEYS}
        a = {**base, "cost_usd": 0.0, "reported": True, "num_turns": 6}
        b = {**base, "cost_usd": 0.0, "reported": True}
        out_a_only = sf._merge_usage(a, b)
        out_b_only = sf._merge_usage(b, a)
        self.assertEqual(out_a_only["num_turns"], 6)
        self.assertEqual(out_b_only["num_turns"], 6)

    def test_extra_keys_absent_in_both_are_omitted(self):
        base = {k: 0 for k in sf.USAGE_TOKEN_KEYS}
        a = {**base, "cost_usd": 0.0, "reported": True}
        b = {**base, "cost_usd": 0.0, "reported": True}
        out = sf._merge_usage(a, b)
        for k in sf.USAGE_EXTRA_KEYS:
            self.assertNotIn(k, out)


class TestRunHarvestChain(unittest.TestCase):
    """連鎖ハーベスト（plan 5.1）。setup.sh(subprocess) と _invoke_phase をモック。"""

    def _base_config(self):
        d = Path(tempfile.mkdtemp())
        cfg = d / "xddp.config.md"
        cfg.write_text("REPOS:\n  svc-a: ../multi/svc-a\n", encoding="utf-8")
        return cfg

    def _stub_invoke(self, cost=0.01, write=False):
        calls = []

        def _invoke(phase, ws, model, home, auth_env):
            calls.append((phase, str(ws)))
            if write:
                (Path(ws) / f"out-{phase}.txt").write_text("x", encoding="utf-8")
            return {"usage": {"input_tokens": 10, "output_tokens": 5},
                    "total_cost_usd": cost, "_phase": phase}
        return _invoke, calls

    def test_chain_invokes_all_phases_in_one_ws(self):
        out = Path(tempfile.mkdtemp()) / "seeds"
        invoke, calls = self._stub_invoke()
        b = sf.BudgetTracker(100.0)
        with mock.patch("smoke_full.subprocess.run"):
            results = sf.run_harvest_chain(
                budget=b, model_resolver=lambda p: "sonnet",
                seeds_out=out, base_config=self._base_config(),
                multi_src=Path("/none"), invoke=invoke)
        self.assertEqual([p for p, _ in calls], sf.HARVEST_SINGLE_CHAIN)
        ws_paths = {ws for _, ws in calls}
        self.assertEqual(len(ws_paths), 1)  # 全工程が同一 ws を使い回す
        self.assertTrue(all(r["status"] == "harvested" for r in results))

    def test_snapshots_skip_init_and_capture_entry_state(self):
        out = Path(tempfile.mkdtemp()) / "seeds"
        invoke, _ = self._stub_invoke(write=True)
        b = sf.BudgetTracker(100.0)
        with mock.patch("smoke_full.subprocess.run"):
            sf.run_harvest_chain(
                budget=b, model_resolver=lambda p: "sonnet",
                seeds_out=out, base_config=self._base_config(),
                multi_src=Path("/none"), invoke=invoke)
        self.assertFalse((out / "phase01-single").exists())   # init は seed 無し
        # phase02 の入口＝01 完了後（out-01 あり・out-02 なし＝起動前スナップショット）
        self.assertTrue((out / "phase02-single" / "out-01.txt").exists())
        self.assertFalse((out / "phase02-single" / "out-02.txt").exists())
        # phase03 の入口＝02 まで完了
        self.assertTrue((out / "phase03-single" / "out-02.txt").exists())
        # close の入口＝11 まで完了
        self.assertTrue((out / "phaseClose-single" / "out-11.txt").exists())

    def test_snapshot_contains_config_not_multi_or_home(self):
        out = Path(tempfile.mkdtemp()) / "seeds"
        invoke, _ = self._stub_invoke()
        b = sf.BudgetTracker(100.0)
        with mock.patch("smoke_full.subprocess.run"):
            sf.run_harvest_chain(
                budget=b, model_resolver=lambda p: "sonnet",
                seeds_out=out, base_config=self._base_config(),
                multi_src=Path("/none"), invoke=invoke)
        seed = out / "phase02-single"
        self.assertTrue((seed / "xddp.config.md").exists())   # 起点 config を継承
        self.assertFalse((seed / "multi").exists())           # 母体は含めない
        self.assertFalse((seed / "home").exists())            # home は含めない

    def test_budget_exceeded_raises(self):
        out = Path(tempfile.mkdtemp()) / "seeds"
        invoke, _ = self._stub_invoke(cost=2.0)
        b = sf.BudgetTracker(0.5)
        with mock.patch("smoke_full.subprocess.run"):
            with self.assertRaises(sf.BudgetExceeded):
                sf.run_harvest_chain(
                    budget=b, model_resolver=lambda p: "sonnet",
                    seeds_out=out, base_config=self._base_config(),
                    multi_src=Path("/none"), invoke=invoke)

    def test_budget_skip_stops_chain(self):
        out = Path(tempfile.mkdtemp()) / "seeds"
        invoke, calls = self._stub_invoke()
        b = sf.BudgetTracker(0.05)  # 残 0.05 < est 0.10 → 先頭で起動不可
        with mock.patch("smoke_full.subprocess.run"):
            results = sf.run_harvest_chain(
                budget=b, model_resolver=lambda p: "sonnet",
                seeds_out=out, base_config=self._base_config(),
                multi_src=Path("/none"), invoke=invoke)
        self.assertEqual(calls, [])                       # 一切起動しない
        self.assertEqual(results[-1]["status"], "budget_skip")


class TestBuildTasks(unittest.TestCase):
    def _ns(self, **kw):
        import argparse
        d = {"all": False, "phase": None, "multi": False, "profile": "full"}
        d.update(kw)
        return argparse.Namespace(**d)

    def test_all_includes_init_and_multi(self):
        tasks = sf._build_tasks(self._ns(all=True))
        self.assertIn(("01", "single"), tasks)
        self.assertIn(("04", "multi"), tasks)
        self.assertIn(("11", "multi"), tasks)
        self.assertIn(("close", "single"), tasks)
        # MULTI_PHASES の工程は single と multi の両方
        self.assertIn(("04", "single"), tasks)

    def test_phase_single(self):
        self.assertEqual(sf._build_tasks(self._ns(phase="02")), [("02", "single")])

    def test_phase_multi(self):
        self.assertEqual(sf._build_tasks(self._ns(phase="04", multi=True)),
                         [("04", "multi")])

    def test_phase_quick_appends_suffix(self):
        self.assertEqual(sf._build_tasks(self._ns(phase="04", profile="quick")),
                         [("04", "single-quick")])

    def test_profile_absent_from_namespace_defaults_to_full(self):
        # getattr フォールバック（既存呼び出し元が profile を持たない場合の後方互換）。
        import argparse
        ns = argparse.Namespace(all=False, phase="02", multi=False)
        self.assertEqual(sf._build_tasks(ns), [("02", "single")])


class TestMainExitCodes(unittest.TestCase):
    """main の分岐・exit コード表を固定する（plan 4.5。実 LLM 起動なし）。"""

    # main() の describe_provider() は os.environ を直接参照するため（_resolve_auth_env と
    # 異なりモック不可）、実行者のシェルに ANTHROPIC_BASE_URL 等が export されていると
    # 既定エンドポイント前提のテスト（exit 6 等）が third-party 分岐へ誤って流れる。
    # クラス全体で退避・空にして決定的にする（TestResolveAuthEnv の setUp/tearDown と同様の対処）。
    _ISOLATED_ENV_KEYS = ("ANTHROPIC_BASE_URL", *sf.MODEL_ALIAS_ENV_KEYS.values())

    def setUp(self):
        self._orig_env = {k: os.environ.pop(k, None) for k in self._ISOLATED_ENV_KEYS}

    def tearDown(self):
        for k, v in self._orig_env.items():
            if v is not None:
                os.environ[k] = v
            else:
                os.environ.pop(k, None)

    def _run(self, argv, *, cfg=None, claude=True, auth=True, run_phase_ret=None,
             run_phase_side=None, harvest_chain_ret=None):
        cfg = cfg if cfg is not None else {}
        patches = [
            mock.patch("smoke_full.claude_available", return_value=claude),
            mock.patch("smoke_full._resolve_auth_env",
                       return_value=({"CLAUDE_CODE_OAUTH_TOKEN": "t"} if auth else None)),
            mock.patch("smoke_full.load_smoke_config", return_value=cfg),
        ]
        if run_phase_side is not None:
            patches.append(mock.patch("smoke_full.run_phase", side_effect=run_phase_side))
        elif run_phase_ret is not None:
            patches.append(mock.patch("smoke_full.run_phase", return_value=run_phase_ret))
        if harvest_chain_ret is not None:
            patches.append(mock.patch("smoke_full.run_harvest_chain",
                                      return_value=harvest_chain_ret))
        import contextlib
        import io
        with contextlib.ExitStack() as stack:
            for p in patches:
                stack.enter_context(p)
            stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
            stack.enter_context(contextlib.redirect_stderr(io.StringIO()))
            return sf.main(argv)

    def test_no_target_returns_2(self):
        self.assertEqual(self._run([]), 2)

    def test_bad_phase_returns_2(self):
        self.assertEqual(self._run(["--phase", "01"]), 2)  # init は --all 専用

    def test_all_with_quick_profile_returns_2(self):
        self.assertEqual(self._run(["--all", "--profile", "quick"]), 2)

    def test_quick_on_unsupported_phase_returns_2(self):
        self.assertEqual(self._run(["--phase", "09", "--profile", "quick"]), 2)

    def test_missing_quick_seed_returns_2(self):
        # resolve_phase 自体は成功する組み合わせでも、シードディレクトリが実在しなければ
        # stage_workspace の空ワークスペースフォールバックへ流さず起動前に停止する。
        with tempfile.TemporaryDirectory() as empty_root:
            with mock.patch("smoke_full.SEEDS_ROOT", Path(empty_root)):
                rc = self._run(["--phase", "04", "--profile", "quick"])
        self.assertEqual(rc, 2)

    def test_claude_missing_returns_3(self):
        self.assertEqual(self._run(["--all"], claude=False), 3)

    def test_auth_missing_returns_5(self):
        self.assertEqual(self._run(["--all"], auth=False), 5)

    def test_no_budget_returns_6(self):
        self.assertEqual(self._run(["--all"], cfg={}), 6)

    def test_calibrate_budget_passes_gate_for_harvest(self):
        # --phase NN --harvest（単一工程ハーベスト）は run_phase 経路（seed 既存前提）。
        rc = self._run(["--phase", "04", "--harvest"],
                       cfg={"SMOKE_CALIBRATE_BUDGET": 2.0},
                       run_phase_ret={"seed": "s", "mode": "harvest", "model": "m",
                                      "status": "harvested", "cost_usd": 0.0})
        self.assertEqual(rc, 0)

    def test_all_harvest_routes_to_chain(self):
        # --all --harvest は連鎖ハーベスト（run_harvest_chain）へ結線される。
        rc = self._run(["--all", "--harvest"], cfg={"SMOKE_CALIBRATE_BUDGET": 2.0},
                       harvest_chain_ret=[{"seed": "phase02-single", "mode": "harvest",
                                           "model": "m", "status": "harvested",
                                           "cost_usd": 0.0}])
        self.assertEqual(rc, 0)

    def test_cli_budget_passes_gate(self):
        rc = self._run(["--phase", "02", "--budget", "1.0"], cfg={},
                       run_phase_ret={"seed": "s", "mode": "assert", "model": "m",
                                      "status": "ok", "cost_usd": 0.0})
        self.assertEqual(rc, 0)

    def test_violations_return_1(self):
        rc = self._run(["--phase", "02", "--budget", "1.0"],
                       run_phase_ret={"seed": "s", "mode": "assert", "model": "m",
                                      "status": "violations", "violations": ["x"],
                                      "cost_usd": 0.0})
        self.assertEqual(rc, 1)

    def test_golden_missing_returns_8(self):
        rc = self._run(["--phase", "02", "--budget", "1.0"],
                       run_phase_ret={"seed": "s", "mode": "assert", "model": "m",
                                      "status": "golden_missing",
                                      "golden_path": "/x.json"})
        self.assertEqual(rc, 8)

    def test_budget_exceeded_returns_7(self):
        def _boom(*a, **k):
            raise sf.BudgetExceeded("over")
        rc = self._run(["--phase", "02", "--budget", "1.0"], run_phase_side=_boom)
        self.assertEqual(rc, 7)

    def test_invoke_error_returns_9(self):
        rc = self._run(["--phase", "02", "--budget", "1.0"],
                       run_phase_ret={"seed": "s", "mode": "update-golden",
                                      "model": "m", "status": "invoke_error",
                                      "error": "session limit", "cost_usd": 0.0})
        self.assertEqual(rc, 9)

    def test_no_exit_4_anymore(self):
        # 旧 exit 4（校正完了後に有効化）は撤去済み。予算供給で通常経路に入る。
        rc = self._run(["--phase", "02", "--budget", "1.0"],
                       run_phase_ret={"seed": "s", "mode": "assert", "model": "m",
                                      "status": "ok", "cost_usd": 0.0})
        self.assertNotEqual(rc, 4)

    # --- 第三者エンドポイント時のゴールデン分離（G2）------------------------------

    def _capture_run_phase_kwargs(self, env):
        """main が run_phase へ渡す kwargs を、指定 env の下で捕捉する。"""
        captured = {}

        def _capture(phase, **kw):
            captured.update(kw)
            return {"seed": "s", "mode": "assert", "model": kw.get("model"),
                    "status": "ok", "cost_usd": 0.0}

        with mock.patch.dict(os.environ, env, clear=False):
            for key in ("ANTHROPIC_BASE_URL", *sf.MODEL_ALIAS_ENV_KEYS.values()):
                if key not in env:
                    os.environ.pop(key, None)
            self._run(["--phase", "02", "--budget", "1.0"], run_phase_side=_capture)
        return captured

    def test_golden_dir_is_flat_for_anthropic_default(self):
        captured = self._capture_run_phase_kwargs({})
        self.assertEqual(captured["golden_dir"], sf.GOLDEN_ROOT)

    def test_golden_dir_is_profile_scoped_for_third_party(self):
        captured = self._capture_run_phase_kwargs({
            "ANTHROPIC_BASE_URL": "https://api.ai.sakura.ad.jp",
            "ANTHROPIC_DEFAULT_SONNET_MODEL": "preview/Kimi-K2.6"})
        self.assertEqual(
            captured["golden_dir"],
            sf.GOLDEN_ROOT / sf.GOLDEN_PROVIDERS_SUBDIR
            / "api.ai.sakura.ad.jp__preview-Kimi-K2.6")

    # --- 第三者エンドポイントの予算ガード（上限なし・計測のみ）--------------------

    def _capture_budget(self, env, argv):
        """main が生成する BudgetTracker を捕捉する（予算ガード適用有無の検証）。"""
        captured = {}

        def _capture(phase, **kw):
            captured["budget"] = kw.get("budget")
            return {"seed": "s", "mode": "assert", "model": kw.get("model"),
                    "status": "ok", "cost_usd": 0.0}

        with mock.patch.dict(os.environ, env, clear=False):
            if "ANTHROPIC_BASE_URL" not in env:
                os.environ.pop("ANTHROPIC_BASE_URL", None)
            rc = self._run(argv, run_phase_side=_capture)
        return rc, captured.get("budget")

    def test_third_party_runs_without_budget_config(self):
        """第三者エンドポイントは予算未供給でも exit 6 にならず、上限なしで起動する。"""
        rc, budget = self._capture_budget(
            {"ANTHROPIC_BASE_URL": "https://api.ai.sakura.ad.jp"}, ["--phase", "02"])
        self.assertEqual(rc, 0)
        self.assertIsNotNone(budget)
        self.assertTrue(budget.unlimited)

    def test_third_party_honors_explicit_budget(self):
        """--budget を明示すれば第三者でも上限が付く（気にしたい人向けの逃げ道）。"""
        rc, budget = self._capture_budget(
            {"ANTHROPIC_BASE_URL": "https://api.ai.sakura.ad.jp"},
            ["--phase", "02", "--budget", "3.0"])
        self.assertEqual(rc, 0)
        self.assertFalse(budget.unlimited)
        self.assertEqual(budget.budget_usd, 3.0)

    def test_anthropic_default_still_requires_budget(self):
        """公式エンドポイントの実効予算ゲート（exit 6）は従来どおり維持する。"""
        rc, _ = self._capture_budget({}, ["--phase", "02"])
        self.assertEqual(rc, 6)

    def test_third_party_still_capped_by_max_phases(self):
        """USD 上限を外しても SMOKE_MAX_PHASES は暴走防止として渡る。"""
        with mock.patch.dict(os.environ,
                             {"ANTHROPIC_BASE_URL": "https://x.test"}, clear=False):
            captured = {}

            def _capture(phase, **kw):
                captured["budget"] = kw.get("budget")
                return {"seed": "s", "mode": "assert", "model": "m",
                        "status": "ok", "cost_usd": 0.0}
            self._run(["--phase", "02"], cfg={"SMOKE_MAX_PHASES": 13},
                      run_phase_side=_capture)
        self.assertEqual(captured["budget"].max_phases, 13)


class TestPrintReportProvider(unittest.TestCase):
    """レポートにエンドポイント・実モデルが載ること（G6。violations の切り分けに必要）。"""

    def _report(self, results, provider, as_json):
        import contextlib
        import io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            sf._print_report(results, sf.BudgetTracker(1.0), as_json, provider)
        return buf.getvalue()

    def test_text_report_shows_endpoint_and_effective_model(self):
        out = self._report(
            [{"seed": "phase02-single", "mode": "assert", "model": "sonnet",
              "effective_model": "preview/Kimi-K2.6", "status": "ok", "cost_usd": 0.0}],
            {"endpoint": "https://api.ai.sakura.ad.jp", "third_party": True,
             "auth_var": "ANTHROPIC_AUTH_TOKEN"}, False)
        self.assertIn("endpoint=https://api.ai.sakura.ad.jp", out)
        self.assertIn("auth=ANTHROPIC_AUTH_TOKEN", out)
        self.assertIn("model=sonnet→preview/Kimi-K2.6", out)

    def test_text_report_omits_arrow_when_no_override(self):
        out = self._report(
            [{"seed": "phase02-single", "mode": "assert", "model": "sonnet",
              "effective_model": "sonnet", "status": "ok", "cost_usd": 0.0}],
            {"endpoint": "anthropic-default", "third_party": False,
             "auth_var": "CLAUDE_CODE_OAUTH_TOKEN"}, False)
        self.assertIn("model=sonnet ", out)
        self.assertNotIn("→", out)

    def test_json_report_includes_provider(self):
        out = self._report(
            [{"seed": "s", "mode": "assert", "model": "sonnet", "status": "ok"}],
            {"endpoint": "https://api.ai.sakura.ad.jp", "third_party": True,
             "auth_var": "ANTHROPIC_AUTH_TOKEN"}, True)
        self.assertEqual(json.loads(out)["provider"]["endpoint"],
                         "https://api.ai.sakura.ad.jp")

    def test_report_without_provider_is_unchanged(self):
        out = self._report(
            [{"seed": "s", "mode": "assert", "model": "sonnet", "status": "ok"}],
            None, True)
        self.assertNotIn("provider", json.loads(out))

    def test_text_report_shows_tokens_and_unreported_warning(self):
        import contextlib
        import io
        b = sf.BudgetTracker(None)
        b.add_response({"_phase": "02"})  # usage 未報告
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            sf._print_report(
                [{"seed": "phase02-single", "mode": "assert", "model": "sonnet",
                  "status": "ok", "cost_usd": 0.0,
                  "usage": sf.extract_usage({"_phase": "02"})}], b, False, None)
        out = buf.getvalue()
        self.assertIn("上限なし（計測のみ）", out)
        self.assertIn("累積トークン:", out)
        self.assertIn("エンドポイントが usage/コストを返しませんでした", out)


class TestWriteMetrics(unittest.TestCase):
    """計測 JSONL（--metrics-out）の追記。"""

    def _results(self):
        return [
            {"phase": "02", "seed": "phase02-single", "variant": "single",
             "mode": "assert", "model": "sonnet",
             "effective_model": "preview/Kimi-K2.6", "status": "ok",
             "usage": sf.extract_usage({"usage": {"input_tokens": 10,
                                                  "output_tokens": 5},
                                        "total_cost_usd": 0.0})},
            {"phase": "03", "seed": "phase03-single", "mode": "assert",
             "model": "sonnet", "status": "golden_missing"},  # 未起動 → 書かない
        ]

    def test_writes_one_line_per_invoked_phase(self):
        out = Path(tempfile.mkdtemp()) / "sub" / "metrics.jsonl"
        n = sf.write_metrics(
            out, self._results(),
            {"endpoint": "https://api.ai.sakura.ad.jp"}, timestamp="2026-08-16T10:00:00")
        self.assertEqual(n, 1)
        rows = [json.loads(x) for x in out.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["phase"], "02")
        self.assertEqual(rows[0]["effective_model"], "preview/Kimi-K2.6")
        self.assertEqual(rows[0]["input_tokens"], 10)
        self.assertEqual(rows[0]["endpoint"], "https://api.ai.sakura.ad.jp")
        self.assertEqual(rows[0]["timestamp"], "2026-08-16T10:00:00")

    def test_appends_across_runs(self):
        out = Path(tempfile.mkdtemp()) / "metrics.jsonl"
        sf.write_metrics(out, self._results(), None, timestamp="t1")
        sf.write_metrics(out, self._results(), None, timestamp="t2")
        rows = [json.loads(x) for x in out.read_text(encoding="utf-8").splitlines()]
        self.assertEqual([r["timestamp"] for r in rows], ["t1", "t2"])

    def test_no_usage_writes_nothing(self):
        out = Path(tempfile.mkdtemp()) / "metrics.jsonl"
        self.assertEqual(sf.write_metrics(out, [{"seed": "s"}], None), 0)
        self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()
