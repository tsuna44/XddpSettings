import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import artifact_lint as mod  # noqa: E402

MODULE_SPEC_OK = """---
version: "1.0.0"
last-updated-cr: "CR-2026-900"
last-verified-cr: "CR-2026-900"
source: spo
module: "sensor-reader"
repo: "device-svc"
module-dir: ""
has_insights: false
---

# spec
"""

MODULE_SPEC_MISSING_MODULE = """---
version: "1.0.0"
last-updated-cr: "CR-2026-900"
last-verified-cr: "CR-2026-900"
source: spo
repo: "device-svc"
has_insights: false
---

# spec
"""

OVERVIEW_OK = """---
version: "1.0.0"
last-updated-cr: "CR-2026-900"
last-verified-cr: "CR-2026-900"
source: spo
repo: "device-svc"
has_insights: false
---

# overview
"""

USE_CASE_DESCRIPTION_MISSING_RELATED = """---
version: "1.0.0"
last-updated-cr: "CR-2026-900"
last-verified-cr: "CR-2026-900"
source: ai-inferred
has_insights: false
---

# description
"""

NO_FRONTMATTER = "# no frontmatter\n\nsome content\n"

MERMAID_OK = """# doc

```mermaid
sequenceDiagram
  A->>B: hello
```
"""

MERMAID_MISSING_KEYWORD = """# doc

```mermaid
A --> B
```
"""

MERMAID_EMPTY = """# doc

```mermaid
```
"""

MERMAID_UNBALANCED = """# doc

```mermaid
graph TD
  A[Start --> B[End]
```
"""

MERMAID_BROKEN_ARROW = """# doc

```mermaid
graph TD
  A -> B
```
"""

MERMAID_DOTTED_EDGE = """# doc

```mermaid
graph TD
  A -.-> B
  C -. label .-> D
```
"""

TABLE_MISMATCH = """# doc

| a | b | c |
|---|---|---|
| 1 | 2 |
"""

TABLE_OK = """# doc

| a | b | c |
|---|---|---|
| 1 | 2 | 3 |
"""


class ArtifactLintTestCase(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.root = Path(self.tmpdir.name) / "latest-specs"
        self.root.mkdir()

    def tearDown(self):
        self.tmpdir.cleanup()

    def _run(self, path: Path, doc_type: str = "SPEC"):
        parser = mod.build_parser()
        args = parser.parse_args(["--file", str(path), "--doc-type", doc_type])
        buf = io.StringIO()
        with redirect_stdout(buf):
            args.func(args)
        return json.loads(buf.getvalue())

    def test_module_spec_ok_no_missing_keys(self):
        p = self.root / "device-svc" / "sensor-reader" / "spec.md"
        p.parent.mkdir(parents=True)
        p.write_text(MODULE_SPEC_OK, encoding="utf-8")
        result = self._run(p)
        self.assertTrue(result["frontmatter"]["applicable"])
        self.assertEqual(result["frontmatter"]["missing_keys"], [])

    def test_module_spec_missing_module_key_detected(self):
        p = self.root / "device-svc" / "sensor-reader" / "spec.md"
        p.parent.mkdir(parents=True)
        p.write_text(MODULE_SPEC_MISSING_MODULE, encoding="utf-8")
        result = self._run(p)
        self.assertIn("module", result["frontmatter"]["missing_keys"])
        self.assertNotIn("repo", result["frontmatter"]["missing_keys"])

    def test_overview_does_not_require_module(self):
        p = self.root / "device-svc" / "overview" / "architecture.md"
        p.parent.mkdir(parents=True)
        p.write_text(OVERVIEW_OK, encoding="utf-8")
        result = self._run(p)
        self.assertEqual(result["frontmatter"]["missing_keys"], [])
        self.assertNotIn("module", result["frontmatter"]["required_keys"])

    def test_module_spec_requires_module_dir_but_structure_does_not(self):
        p = self.root / "device-svc" / "sensor-reader" / "spec.md"
        p.parent.mkdir(parents=True)
        p.write_text(MODULE_SPEC_OK.replace('module-dir: ""\n', ""), encoding="utf-8")
        self.assertIn("module-dir", self._run(p)["frontmatter"]["missing_keys"])
        s = p.parent / "structure.md"
        s.write_text(MODULE_SPEC_OK.replace('module-dir: ""\n', ""), encoding="utf-8")
        self.assertNotIn("module-dir", self._run(s)["frontmatter"]["required_keys"])

    def test_survey_work_area_path_is_read_as_latest_specs(self):
        # survey (c) の作業場所（{XDDP_DIR}/survey/{repo}/specs-work/latest-specs/{repo}/）でも同じ必須キー
        work = Path(self.tmpdir.name) / "xddp" / "survey" / "device-svc" / "specs-work" / "latest-specs" / "device-svc"
        arch = work / "overview" / "architecture.md"
        arch.parent.mkdir(parents=True)
        arch.write_text(OVERVIEW_OK, encoding="utf-8")
        r = self._run(arch)["frontmatter"]
        self.assertEqual(r["missing_keys"], [])
        self.assertNotIn("module", r["required_keys"])
        spec = work / "sensor-reader" / "spec.md"
        spec.parent.mkdir(parents=True)
        spec.write_text(MODULE_SPEC_MISSING_MODULE, encoding="utf-8")
        missing = self._run(spec)["frontmatter"]["missing_keys"]
        self.assertIn("module", missing)
        self.assertIn("module-dir", missing)

    def test_11_templates_have_all_required_keys(self):
        # 工程11 のテンプレートのフロントマターが、そのパスの必須キーをすべて持つ（A4-24 の型）
        tdir = Path(__file__).resolve().parents[3] / "xddp-11-specs" / "templates"
        paths = {
            "11_module-spec-template.md": "r/m/spec.md", "11_module-structure-template.md": "r/m/structure.md",
            "11_module-state-machine-template.md": "r/m/state-machine.md",
            "11_module-sequence-template.md": "r/m/sequences/main-seq.md",
            "11_overview-architecture-template.md": "r/overview/architecture.md",
            "11_overview-data-model-template.md": "r/overview/data-model.md",
            "11_overview-deployment-template.md": "r/overview/deployment.md",
            "11_system-use-case-description-template.md": "system/use-cases/u/description.md",
            "11_cross-interface-spec-template.md": "cross/interfaces/i/spec.md",
            "11_cross-interface-schema-template.md": "cross/interfaces/i/schema.md",
        }
        for tpl, rel in paths.items():
            text = (tdir / tpl).read_text(encoding="utf-8")
            keys = set(mod.docs_layout.parse_frontmatter(text))
            missing = [k for k in mod._required_keys_for_path(rel) if k not in keys]
            self.assertEqual(missing, [], tpl)

    def test_use_case_description_requires_related_modules(self):
        p = self.root / "system" / "use-cases" / "foo" / "description.md"
        p.parent.mkdir(parents=True)
        p.write_text(USE_CASE_DESCRIPTION_MISSING_RELATED, encoding="utf-8")
        result = self._run(p)
        self.assertIn("related-modules", result["frontmatter"]["missing_keys"])

    def _interface_spec(self, breaking_line):
        p = self.root / "cross" / "interfaces" / "alert-event" / "spec.md"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(
            '---\nversion: "1.0.0"\nlast-updated-cr: "CR-1"\nlast-verified-cr: "CR-1"\nsource: spo\n'
            f'interface: "alert-event"\n{breaking_line}provider: "a"\naffected-repos:\n  - "b"\n'
            "has_insights: true\n---\n\n# spec\n", encoding="utf-8")
        return self._run(p)

    def test_interface_breaking_true_false_ok(self):
        for line in ("breaking: true\n", "breaking: false\n", 'breaking: "true"\n'):
            result = self._interface_spec(line)
            self.assertNotIn("invalid_values", result["frontmatter"], line)

    def test_interface_breaking_other_value_reported(self):
        result = self._interface_spec("breaking: yes\n")
        self.assertEqual(result["frontmatter"]["invalid_values"],
                         [{"key": "breaking", "value": "yes", "allowed": ["true", "false"]}])

    def test_interface_breaking_missing_is_missing_key_only(self):
        result = self._interface_spec("")
        self.assertIn("breaking", result["frontmatter"]["missing_keys"])
        self.assertNotIn("invalid_values", result["frontmatter"])

    def _insights_spec(self, rel: str, value: str, section: bool):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        body = "## 9. 気づき・提案メモ\n\nなし\n" if section else ""
        p.write_text('---\nversion: "1.0.0"\nlast-updated-cr: "CR-1"\nlast-verified-cr: "CR-1"\nsource: spo\n'
                     f'module: "m"\nrepo: "r"\nhas_insights: {value}\n---\n\n# spec\n\n{body}', encoding="utf-8")
        return self._run(p)["frontmatter"]

    def test_insights_match(self):
        fm = self._insights_spec("r/m/spec.md", "true", True)
        self.assertNotIn("insights_mismatch", fm)
        self.assertNotIn("insights_expected_mismatch", fm)
        fm = self._insights_spec("r/m/sequences/main-seq.md", "false", False)
        self.assertNotIn("insights_mismatch", fm)
        self.assertNotIn("insights_expected_mismatch", fm)

    def test_insights_mismatch(self):
        fm = self._insights_spec("r/m/spec.md", "true", False)
        self.assertEqual(fm["insights_mismatch"], {"has_insights": True, "has_section": False})
        fm = self._insights_spec("r/m/structure.md", "false", True)
        self.assertEqual(fm["insights_mismatch"], {"has_insights": False, "has_section": True})

    def test_insights_expected_mismatch(self):
        fm = self._insights_spec("r/m/spec.md", "false", False)
        self.assertNotIn("insights_mismatch", fm)
        self.assertEqual(fm["insights_expected_mismatch"], {"has_insights": False, "expected": True})

    def test_non_spec_doc_type_skips_frontmatter(self):
        p = self.root / "device-svc" / "sensor-reader" / "spec.md"
        p.parent.mkdir(parents=True)
        p.write_text(MODULE_SPEC_MISSING_MODULE, encoding="utf-8")
        result = self._run(p, doc_type="CHD")
        self.assertFalse(result["frontmatter"]["applicable"])

    def test_no_frontmatter_file_skips_check(self):
        p = self.root / "plan.md"
        p.write_text(NO_FRONTMATTER, encoding="utf-8")
        result = self._run(p)
        self.assertFalse(result["frontmatter"]["applicable"])

    def test_mermaid_ok_no_issues(self):
        p = self.root / "doc.md"
        p.write_text(MERMAID_OK, encoding="utf-8")
        result = self._run(p, doc_type="SPEC")
        self.assertEqual(result["mermaid"][0]["issues"], [])

    def test_mermaid_missing_keyword_detected(self):
        p = self.root / "doc.md"
        p.write_text(MERMAID_MISSING_KEYWORD, encoding="utf-8")
        result = self._run(p)
        self.assertTrue(any("図種別キーワード" in i for i in result["mermaid"][0]["issues"]))

    def test_mermaid_empty_block_detected(self):
        p = self.root / "doc.md"
        p.write_text(MERMAID_EMPTY, encoding="utf-8")
        result = self._run(p)
        self.assertTrue(any("空です" in i for i in result["mermaid"][0]["issues"]))

    def test_mermaid_unbalanced_brackets_detected(self):
        p = self.root / "doc.md"
        p.write_text(MERMAID_UNBALANCED, encoding="utf-8")
        result = self._run(p)
        self.assertTrue(any("角括弧" in i for i in result["mermaid"][0]["issues"]))

    def test_mermaid_broken_arrow_detected(self):
        p = self.root / "doc.md"
        p.write_text(MERMAID_BROKEN_ARROW, encoding="utf-8")
        result = self._run(p)
        self.assertTrue(any("エッジ記法" in i for i in result["mermaid"][0]["issues"]))

    def test_mermaid_dotted_edge_not_flagged(self):
        """flowchart 内の `-.->` / `-. label .->`（点線エッジ）は正当な記法であり誤検出しない。"""
        p = self.root / "doc.md"
        p.write_text(MERMAID_DOTTED_EDGE, encoding="utf-8")
        result = self._run(p)
        # エッジ記法の issue が出ていないこと
        self.assertFalse(any("エッジ記法" in i for i in result["mermaid"][0]["issues"]))

    def test_mermaid_broken_arrow_still_detected_with_dotted_edge_present(self):
        """同じ図に点線エッジと破損単矢印が混在する場合、破損のみを検出する。"""
        mixed = """# doc

```mermaid
graph TD
  A -.-> B
  C -> D
```
"""
        p = self.root / "doc.md"
        p.write_text(mixed, encoding="utf-8")
        result = self._run(p)
        issues = result["mermaid"][0]["issues"]
        self.assertTrue(any("エッジ記法" in i and "C -> D" in i for i in issues))
        self.assertFalse(any("エッジ記法" in i and "-.->" in i for i in issues))

    def test_table_column_mismatch_detected(self):
        p = self.root / "doc.md"
        p.write_text(TABLE_MISMATCH, encoding="utf-8")
        result = self._run(p)
        self.assertEqual(len(result["tables"]), 1)
        self.assertIn("列数", result["tables"][0]["issue"])

    def test_table_ok_no_issues(self):
        p = self.root / "doc.md"
        p.write_text(TABLE_OK, encoding="utf-8")
        result = self._run(p)
        self.assertEqual(result["tables"], [])

    # -- PLAN-20260808 不具合1・二次被害B（GFM のパイプエスケープ）--------

    def test_table_lint_accepts_escaped_pipe(self):
        """GFM の正規のエスケープ `\\|` を含む3列テーブルを列数不一致として報告しない。"""
        p = self.root / "doc.md"
        p.write_text(
            "# T\n\n"
            "| 項目 | 内容 | 備考 |\n"
            "|---|---|---|\n"
            r"| A | `expire_flags \|= FLAG` | `\b(a\|b)\b` |" "\n",
            encoding="utf-8",
        )
        result = self._run(p)
        self.assertEqual(result["tables"], [])

    def test_table_lint_still_detects_real_mismatch(self):
        """非回帰: 本当に列数が違うテーブルは従来どおり検出される。"""
        p = self.root / "doc.md"
        p.write_text(
            "# T\n\n"
            "| 項目 | 内容 | 備考 |\n"
            "|---|---|---|\n"
            r"| A | `x \|= y` | 追加 | 余分 |" "\n",
            encoding="utf-8",
        )
        result = self._run(p)
        self.assertEqual(len(result["tables"]), 1)
        self.assertIn("列数", result["tables"][0]["issue"])

    def test_table_lint_backslash_terminated_cell_without_padding(self):
        """`\\` 終端セルの直後にパディング無しで区切りが続く記法の現在の判定を固定する
        （GFM ではエスケープとして解釈されるため1列扱いになる。望ましさの主張ではなく挙動固定）。"""
        p = self.root / "doc.md"
        p.write_text(
            "# T\n\n"
            "| 項目 | 内容 |\n"
            "|---|---|\n"
            "| C:\\| 次 |\n",
            encoding="utf-8",
        )
        result = self._run(p)
        self.assertEqual(len(result["tables"]), 1)
        self.assertIn("1列", result["tables"][0]["issue"])

    def test_files_mode_returns_array(self):
        p1 = self.root / "a.md"
        p1.write_text(TABLE_OK, encoding="utf-8")
        p2 = self.root / "b.md"
        p2.write_text(TABLE_MISMATCH, encoding="utf-8")
        parser = mod.build_parser()
        args = parser.parse_args(["--files", f"{p1},{p2}", "--doc-type", "SPEC"])
        buf = io.StringIO()
        with redirect_stdout(buf):
            args.func(args)
        result = json.loads(buf.getvalue())
        self.assertEqual(len(result["results"]), 2)

    def test_missing_file_errors(self):
        parser = mod.build_parser()
        args = parser.parse_args(["--file", str(self.root / "nope.md"), "--doc-type", "SPEC"])
        with self.assertRaises(SystemExit):
            args.func(args)


# ── CRS 構造チェック（L1〜L16）用フィクスチャ ──────────────────────────────────
# ID 形式は形式 B（CR 名前空間先頭。例 CR-2026-970-UR-001）。

CRS_CLEAN = """## 2. 要求と仕様（USDM）

### ＜機能要求＞

#### CR-2026-970-UR-001 検索したい

- **理由：** 業務効率化のため

##### ＜検索条件のグループ＞

- **分割軸：** 構成分割

###### CR-2026-970-SR-001-001 条件を保存する

- **理由：** 再利用のため

**＜プリセット仕様＞**

- **CR-2026-970-SP-001-001.001**: 保存する
  - **Before：** なし
  - **After：** 検索条件をプリセットに保存する
  - **理由：** UI簡略化
"""

CRS_L1_NOISE = """### ＜機能要求＞
#### CR-2026-970-UR-001 T
- **理由：** r
###### CR-2026-970-SR-001-001 s
- **理由：** r
**＜g＞**
- **CR-2026-970-SP-001-001.001**: t
  - **Before：** なし
  - **After：** ボタン等を表示する
"""

CRS_L2_UR_NO_REASON = """### ＜機能要求＞
#### CR-2026-970-UR-001 T
- **理由：**
###### CR-2026-970-SR-001-001 s
- **理由：** r
**＜g＞**
- **CR-2026-970-SP-001-001.001**: t
  - **Before：** なし
  - **After：** 保存する
"""

CRS_L3_SR_NO_REASON = """### ＜機能要求＞
#### CR-2026-970-UR-001 T
- **理由：** r
###### CR-2026-970-SR-001-001 s
- **理由：**
**＜g＞**
- **CR-2026-970-SP-001-001.001**: t
  - **Before：** なし
  - **After：** 保存する
"""

CRS_L3_FORCED_TWO_LAYER = """### ＜機能要求＞
#### CR-2026-970-UR-001 T
- **理由：** r
##### ＜要求グループ＞
- **分割軸：** 構成分割
###### CR-2026-970-SR-001-001 s
- **理由：**
**＜g＞**
- **CR-2026-970-SP-001-001.001**: t
  - **Before：** なし
  - **After：** 保存する
"""

CRS_L4_EMPTY_SPEC_GROUP = """### ＜機能要求＞
#### CR-2026-970-UR-001 T
- **理由：** r
###### CR-2026-970-SR-001-001 s
- **理由：** r
**＜空グループ＞**
"""

CRS_L4_SP_PRESENT = """### ＜機能要求＞
#### CR-2026-970-UR-001 T
- **理由：** r
###### CR-2026-970-SR-001-001 s
- **理由：** r
**＜充足グループ＞**
- **CR-2026-970-SP-001-001.001**: t
  - **Before：** なし
  - **After：** 保存する
"""

CRS_L5_THREE_LEVEL_SR = """### ＜機能要求＞
#### CR-2026-970-UR-001 T
- **理由：** r
###### CR-2026-970-SR-001-001-001 s
- **理由：** r
**＜g＞**
- **CR-2026-970-SP-001-001.001**: t
  - **Before：** なし
  - **After：** 保存する
"""

CRS_L6_DUP_BODY = """### ＜機能要求＞
#### CR-2026-970-UR-001 T
- **理由：** r
###### CR-2026-970-SR-001-001 s
- **理由：** r
**＜g＞**
- **CR-2026-970-SP-001-001.001**: t
  - **Before：** 旧処理をする
  - **After：** 新処理をする
- **CR-2026-970-SP-001-001.002**: u
  - **Before：** 旧処理をする
  - **After：** 新処理をする
"""

CRS_L7_DUP_ID = """### ＜機能要求＞
#### CR-2026-970-UR-001 T
- **理由：** r
###### CR-2026-970-SR-001-001 s
- **理由：** r
**＜g＞**
- **CR-2026-970-SP-001-001.001**: t
  - **Before：** なし
  - **After：** aする
- **CR-2026-970-SP-001-001.001**: u
  - **Before：** なし
  - **After：** bする
"""

CRS_L8_NO_CATEGORY = """#### CR-2026-970-UR-001 T
- **理由：** r
###### CR-2026-970-SR-001-001 s
- **理由：** r
**＜g＞**
- **CR-2026-970-SP-001-001.001**: t
  - **Before：** なし
  - **After：** 保存する
"""

CRS_L9_BAD_GROUP_NAME = """### ＜機能要求＞
#### CR-2026-970-UR-001 T
- **理由：** r
##### 要求グループ：旧式
- **分割軸：** 構成分割
###### CR-2026-970-SR-001-001 s
- **理由：** r
**＜プリセット仕様＞**
- **CR-2026-970-SP-001-001.001**: t
  - **Before：** なし
  - **After：** 保存する
"""

CRS_L10_NEGATION = """### ＜機能要求＞
#### CR-2026-970-UR-001 T
- **理由：** r
###### CR-2026-970-SR-001-001 s
- **理由：** r
**＜g＞**
- **CR-2026-970-SP-001-001.001**: t
  - **Before：** なし
  - **After：** エラーを表示しない
"""

CRS_L11_BAD_AXIS = """### ＜機能要求＞
#### CR-2026-970-UR-001 T
- **理由：** r
##### ＜要求グループ＞
- **分割軸：** てきとう分割
###### CR-2026-970-SR-001-001 s
- **理由：** r
**＜g＞**
- **CR-2026-970-SP-001-001.001**: t
  - **Before：** なし
  - **After：** 保存する
"""

CRS_L11_PLACEHOLDER_AXIS = """### ＜機能要求＞
#### CR-2026-970-UR-001 T
- **理由：** r
##### ＜要求グループ＞
- **分割軸：** {時系列分割／構成分割／状態分割／共通分割 から1つを選択}
###### CR-2026-970-SR-001-001 s
- **理由：** r
**＜g＞**
- **CR-2026-970-SP-001-001.001**: t
  - **Before：** なし
  - **After：** 保存する
"""

CRS_L12_H7_HEADING = """### ＜機能要求＞
#### CR-2026-970-UR-001 T
- **理由：** r
###### CR-2026-970-SR-001-001 s
- **理由：** r
####### ＜g＞
####### CR-2026-970-SP-001-001.001 t
- **Before：** なし
- **After：** 保存する
"""

# L13: CR プレフィクスを欠く旧形式 ID（種別プレフィクスが先頭）。厳格化で黙殺される代わりに error 化する。
CRS_L13_UR_NO_CR = """### ＜機能要求＞
#### UR-001 T
- **理由：** r
###### CR-2026-970-SR-001-001 s
- **理由：** r
**＜g＞**
- **CR-2026-970-SP-001-001.001**: t
  - **Before：** なし
  - **After：** 保存する
"""

CRS_L13_SP_NO_CR = """### ＜機能要求＞
#### CR-2026-970-UR-001 T
- **理由：** r
###### CR-2026-970-SR-001-001 s
- **理由：** r
**＜g＞**
- **SP-001-001.001**: t
  - **Before：** なし
  - **After：** 保存する
"""


class CrsLintTestCase(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.root = Path(self.tmpdir.name)

    def tearDown(self):
        self.tmpdir.cleanup()

    def _run_crs(self, content, doc_type="CRS"):
        p = self.root / "CRS.md"
        p.write_text(content, encoding="utf-8")
        parser = mod.build_parser()
        args = parser.parse_args(["--file", str(p), "--doc-type", doc_type])
        buf = io.StringIO()
        with redirect_stdout(buf):
            args.func(args)
        return json.loads(buf.getvalue())

    def _checks(self, result):
        """crs.issues を {check: level} の dict にまとめる（重複 check はレベルで代表）。"""
        out = {}
        for it in result["crs"]["issues"]:
            out.setdefault(it["check"], it["level"])
        return out

    def test_clean_crs_no_issues(self):
        result = self._run_crs(CRS_CLEAN)
        self.assertTrue(result["crs"]["applicable"])
        self.assertEqual(result["crs"]["issues"], [])
        # 新形式（CR プレフィクス付き）は L13 を発火しない（no-fire）
        self.assertNotIn("L13", self._checks(result))

    # ── L15（親の無い UR・SR・SP）──
    ORPHANS = ("### ＜機能要求＞\n\n- **CR-T-SP-001-001.010**: 早い\n  - **After：** x\n\n"
               "###### CR-T-SR-002-001 早い\n\n- **CR-T-SP-002-001.010**: 下\n  - **After：** y\n\n"
               "#### CR-T-UR-001 一つめ\n\n- **理由：** r\n")

    def _of(self, content, check):
        return [i for i in self._run_crs(content)["crs"]["issues"] if i["check"] == check]

    def test_l15_matches_parse_error(self):
        got = self._of("## 2. 要求と仕様（USDM）\n\n" + self.ORPHANS, "L15")
        # 親の無い SR の下の SP は挙がらない
        self.assertEqual([(i["level"], i["id"]) for i in got],
                         [("error", "CR-T-SP-001-001.010"), ("error", "CR-T-SR-002-001")])
        with self.assertRaises(ValueError) as cm:
            mod.crs_model.parse_crs_md(str(self.root / "CRS.md"))
        for i in got:
            self.assertIn("- " + i["message"], str(cm.exception).split("\n"))

    def test_l15_ur_before_first_category(self):
        ur = "#### CR-T-UR-001 一つめ\n\n- **理由：** r\n\n"
        self.assertEqual([i["id"] for i in self._of(ur + "### ＜機能要求＞\n", "L15")], ["CR-T-UR-001"])
        checks = self._checks(self._run_crs(ur))      # カテゴリが0件なら L8 だけ
        self.assertIn("L8", checks)
        self.assertNotIn("L15", checks)

    def test_l15_h4_without_ur_id(self):
        text = "### ＜機能要求＞\n\n#### 対象外の宣言\n\n###### CR-T-SR-009-001 x\n\n- **理由：** r\n"
        issues = self._run_crs(text)["crs"]["issues"]
        self.assertEqual([(i["check"], i["id"]) for i in issues], [("L15", "対象外の宣言")])   # ID の空の L2 も出ない
        fixed = text.replace("対象外の宣言", "CR-T-UR-009 x を今回の CR の対象外にしたい\n\n- **理由：** r")
        self.assertEqual(self._run_crs(fixed)["crs"]["issues"], [])

    # ── L16（未決事項が空なのに本文に残る未決）──
    PENDING_HEAD = "\n## 5. 未決事項\n\n| # | 項目 | 内容 | 対応期限 |\n|---|---|---|---|\n"

    def _l16(self, body="", pending="\n（なし）\n", status="確定", kenen="", tail=""):
        sp = (f"  - **ステータス：** {status}\n" + (f"  - **懸念・検討事項：** {kenen}\n" if kenen else ""))
        text = ("## 1. 変更概要\n\n概要\n\n" + CRS_CLEAN + sp + "\n## 4. 影響範囲（暫定）\n\n" + body
                + (self.PENDING_HEAD + pending if pending is not None else "") + tail)
        lines = text.split("\n")
        return [lines[int(i["id"][:-2]) - 1].strip() for i in self._of(text, "L16")]

    def test_l16_body_left(self):
        row = "| a.c | 未決（工程5で決める） |"
        self.assertEqual(self._l16(row + "\n| b.c | 値は未定 |\n"), [row, "| b.c | 値は未定 |"])
        self.assertEqual(self._l16("| a.c | 変更 |\n"), [])
        for empty in ("| Q1 | {項目名} | {確認が必要な内容} | {YYYY-MM-DD} |\n", "| - | 特になし | - | - |\n"):
            self.assertEqual(self._l16(row + "\n", pending=empty), [row])
        self.assertEqual(self._l16(row + "\n", pending="| Q1 | 値 | 未決 | - |\n"), [])
        self.assertEqual(self._l16(row + "\n", pending=None), [])
        self.assertEqual({i["level"] for i in self._of("## 4. 影響\n\n未決\n" + self.PENDING_HEAD, "L16")}, {"warning"})

    def test_l16_excluded_lines(self):
        self.assertEqual(self._l16("> 未決\n\n```\n未決\n```\n"), [])
        self.assertEqual(self._l16(tail="\n## 6. 気づき・提案メモ\n\n未決\n\n## 7. 変更履歴\n\n未決を決めた\n"), [])
        for status in ("❓ 未決", "🔍 要検討", "確定 / 🔍 要検討 / ⚠️ 懸念あり / ❓ 未決"):
            with self.subTest(status):
                self.assertEqual(self._l16(status=status, kenen="値は未決\n    - 型も未決"), [])
        self.assertEqual(self._l16(kenen="値は未決\n    - 型も未決"), ["- **懸念・検討事項：** 値は未決", "- 型も未決"])
        self.assertEqual(self._l16(status="❓ 未決", kenen="値は未決\n  - **備考：** 型は未定"), ["- **備考：** 型は未定"])

    def test_l16_works_with_orphans(self):
        text = "## 2. 要求と仕様（USDM）\n\n" + self.ORPHANS + "\n## 4. 影響\n\n未決\n" + self.PENDING_HEAD
        self.assertEqual(len(self._of(text, "L16")), 1)

    def test_ur_without_cr_prefix_is_l13_only(self):
        issues = self._run_crs("### ＜機能要求＞\n\n#### UR-001 一つめ\n")["crs"]["issues"]
        self.assertEqual([i["check"] for i in issues], ["L13"])

    def test_l13_outside_section2(self):
        got = self._of(CRS_CLEAN + "\n## 6. 気づき\n\n- **SP-009-001.010**: 外\n", "L13")
        self.assertEqual([i["id"] for i in got], ["SP-009-001.010"])

    def test_section2_title_does_not_matter(self):
        self.assertEqual(CRS_CLEAN.count("## 2. 要求と仕様（USDM）"), 1)
        for text in (CRS_CLEAN, CRS_CLEAN + "\n#### 宣言\n"):
            old = text.replace("## 2. 要求と仕様（USDM）", "## 2. USDM 要求仕様")
            self.assertEqual(self._run_crs(text)["crs"], self._run_crs(old)["crs"])

    def test_non_crs_doc_type_skips(self):
        result = self._run_crs(CRS_CLEAN, doc_type="ANA")
        self.assertFalse(result["crs"]["applicable"])
        self.assertNotIn("issues", result["crs"])

    def test_l1_noise_term_warning(self):
        checks = self._checks(self._run_crs(CRS_L1_NOISE))
        self.assertEqual(checks.get("L1"), "warning")

    def test_l2_ur_reason_error(self):
        checks = self._checks(self._run_crs(CRS_L2_UR_NO_REASON))
        self.assertEqual(checks.get("L2"), "error")

    def test_l3_sr_reason_warning(self):
        checks = self._checks(self._run_crs(CRS_L3_SR_NO_REASON))
        self.assertEqual(checks.get("L3"), "warning")

    def test_l3_forced_two_layer_excluded(self):
        checks = self._checks(self._run_crs(CRS_L3_FORCED_TWO_LAYER))
        self.assertNotIn("L3", checks)

    def test_l4_empty_spec_group_error(self):
        # #23 fire: SP を持たない仕様グループ（太字行）→ L4 発火（太字仕様グループ検出漏れによる沈黙を検出）
        checks = self._checks(self._run_crs(CRS_L4_EMPTY_SPEC_GROUP))
        self.assertEqual(checks.get("L4"), "error")

    def test_l4_sp_present_no_error(self):
        # #23 no-fire: SP を1件以上持つ仕様グループ → L4 非発火（SPリスト項目検出漏れによる過剰発火を検出）
        checks = self._checks(self._run_crs(CRS_L4_SP_PRESENT))
        self.assertNotIn("L4", checks)

    def test_l5_three_level_sr_error(self):
        checks = self._checks(self._run_crs(CRS_L5_THREE_LEVEL_SR))
        self.assertEqual(checks.get("L5"), "error")

    def test_l6_dup_body_warning(self):
        checks = self._checks(self._run_crs(CRS_L6_DUP_BODY))
        self.assertEqual(checks.get("L6"), "warning")

    def test_l6_dup_body_new_mode_warning(self):
        # new モードでは SP は **仕様：** で記述される
        fixture = """### ＜機能要求＞
#### CR-2026-970-UR-001 T
- **理由：** r
###### CR-2026-970-SR-001-001 s
- **理由：** r
**＜g＞**
- **CR-2026-970-SP-001-001.001**: t
  - **仕様：** 新規処理を実装する
- **CR-2026-970-SP-001-001.002**: u
  - **仕様：** 新規処理を実装する
"""
        checks = self._checks(self._run_crs(fixture))
        self.assertEqual(checks.get("L6"), "warning")

    def test_l6_new_mode_distinct_specs_no_warning(self):
        fixture = """### ＜機能要求＞
#### CR-2026-970-UR-001 T
- **理由：** r
###### CR-2026-970-SR-001-001 s
- **理由：** r
**＜g＞**
- **CR-2026-970-SP-001-001.001**: t
  - **仕様：** 処理Aを実装する
- **CR-2026-970-SP-001-001.002**: u
  - **仕様：** 処理Bを実装する
"""
        self.assertNotIn("L6", self._checks(self._run_crs(fixture)))

    def test_l6_new_mode_placeholder_specs_no_warning(self):
        # new モードで仕様が未編集プレースホルダの場合は重複判定から除外する
        fixture = """### ＜機能要求＞
#### CR-2026-970-UR-001 T
- **理由：** r
###### CR-2026-970-SR-001-001 s
- **理由：** r
**＜g＞**
- **CR-2026-970-SP-001-001.001**: t
  - **仕様：** {実現する仕様・動作}
- **CR-2026-970-SP-001-001.002**: u
  - **仕様：** {実現する仕様・動作}
"""
        self.assertNotIn("L6", self._checks(self._run_crs(fixture)))

    def test_l6_placeholder_after_not_flagged(self):
        # 未編集テンプレート（After が {…} プレースホルダ）の SP は L6 重複と判定しない
        result = self._run_crs(CRS_CLEAN)  # After は実文言だが単一SP
        self.assertNotIn("L6", self._checks(result))
        placeholder = (
            "### ＜機能要求＞\n"
            "#### CR-2026-970-UR-001 T\n- **理由：** r\n"
            "###### CR-2026-970-SR-001-001 s\n- **理由：** r\n"
            "**＜g＞**\n"
            "- **CR-2026-970-SP-001-001.001**: t\n  - **Before：** なし\n  - **After：** {変更後の仕様}\n"
            "- **CR-2026-970-SP-001-001.002**: u\n  - **Before：** なし\n  - **After：** {変更後の仕様}\n"
        )
        self.assertNotIn("L6", self._checks(self._run_crs(placeholder)))

    def test_l7_dup_id_error(self):
        checks = self._checks(self._run_crs(CRS_L7_DUP_ID))
        self.assertEqual(checks.get("L7"), "error")

    def test_l8_no_category_error(self):
        checks = self._checks(self._run_crs(CRS_L8_NO_CATEGORY))
        self.assertEqual(checks.get("L8"), "error")

    def test_l9_bad_group_name_warning(self):
        # #21 fire: 要求グループ（H5）が ＜＞ 表記でない → L9 発火。req_groups 登録移設が失われると沈黙する回帰を検出
        checks = self._checks(self._run_crs(CRS_L9_BAD_GROUP_NAME))
        self.assertEqual(checks.get("L9"), "warning")

    def test_l10_negation_warning(self):
        checks = self._checks(self._run_crs(CRS_L10_NEGATION))
        self.assertEqual(checks.get("L10"), "warning")

    def test_l11_bad_axis_warning(self):
        checks = self._checks(self._run_crs(CRS_L11_BAD_AXIS))
        self.assertEqual(checks.get("L11"), "warning")

    def test_l11_placeholder_axis_excluded(self):
        checks = self._checks(self._run_crs(CRS_L11_PLACEHOLDER_AXIS))
        self.assertNotIn("L11", checks)

    def test_l12_h7_heading_error(self):
        # 新体系では H7 見出し（#######）は使用しない。旧構文の残存を検出する
        checks = self._checks(self._run_crs(CRS_L12_H7_HEADING))
        self.assertEqual(checks.get("L12"), "error")

    def test_clean_crs_has_no_h7(self):
        # CRS_CLEAN（新体系）に H7 が残っていないこと（L12 が発火しない）
        self.assertNotIn("L12", self._checks(self._run_crs(CRS_CLEAN)))

    def test_l13_ur_sr_sp_without_cr_prefix_error(self):
        # CR プレフィクスを欠く UR 見出し（`#### UR-001`）を黙殺せず error 化する（fail-loud fire）
        result = self._run_crs(CRS_L13_UR_NO_CR)
        checks = self._checks(result)
        self.assertEqual(checks.get("L13"), "error")
        # 黙って消えず ident が報告される
        l13_ids = [it["id"] for it in result["crs"]["issues"] if it["check"] == "L13"]
        self.assertIn("UR-001", l13_ids)

    def test_l13_sp_item_without_cr_prefix_error(self):
        # CR プレフィクスを欠く SP 項目（`- **SP-001-001.001**：`）を error 化する（fail-loud fire）
        result = self._run_crs(CRS_L13_SP_NO_CR)
        checks = self._checks(result)
        self.assertEqual(checks.get("L13"), "error")
        l13_ids = [it["id"] for it in result["crs"]["issues"] if it["check"] == "L13"]
        self.assertIn("SP-001-001.001", l13_ids)

    def test_l14_strikethrough_in_section2_warns(self):
        # やめた要素を取り消し線で残した2つの形（項目全体・ID だけ）のどちらも warning
        whole = CRS_CLEAN + "- ~~**CR-2026-970-SP-001-001.002**: 削除する~~\n"
        id_only = CRS_CLEAN + "- **~~CR-2026-970-SP-001-001.002~~**: 削除する\n"
        for content in (whole, id_only):
            with self.subTest(content=content.splitlines()[-1]):
                l14 = [it for it in self._run_crs(content)["crs"]["issues"] if it["check"] == "L14"]
                self.assertEqual(len(l14), 1)
                self.assertEqual(l14[0]["level"], "warning")

    def test_l14_no_fire_outside_section2_or_in_code(self):
        # §2 の外（変更履歴等）・コードスパンの中・フェンスの中の `~~` では出ない
        content = (
            "# CRS\n\n## 1. 変更概要\n\n~~旧い説明~~\n\n"
            + CRS_CLEAN
            + "\n`a ~~ b` の記法\n\n```\n~~fenced~~\n```\n\n~~~\nfenced by tilde\n~~~\n"
            + "\n## 7. 変更履歴\n\n| 版 | 内容 |\n|---|---|\n| 1.1 | ~~SP~~ を削除 |\n"
        )
        self.assertNotIn("L14", self._checks(self._run_crs(content)))

    def test_l14_no_fire_on_clean_and_template(self):
        self.assertNotIn("L14", self._checks(self._run_crs(CRS_CLEAN)))
        template = (Path(__file__).resolve().parents[3]
                    / "xddp-03-req" / "templates" / "03_change-req-spec-template.md")
        self.assertNotIn("L14", self._checks(self._run_crs(template.read_text(encoding="utf-8"))))


# ── ANA §0 degraded mode 注記チェック（A1）用フィクスチャ ──────────────────────

ANA_DEGRADED_SOURCE_WITH_NOTE = """# ANA

## 0. 参照した既存ドキュメント

承認済み知識ハブへの昇格が未完了のため、作業中の最新仕様置き場（`latest-specs/`）から直接参照（degraded mode）

| 出典ファイル | 種別 | 状態 | 今回の要求に関係する内容の要約 |
|---|---|---|---|
| /ws/xddp/latest-specs/device-svc/sensor-reader/spec.md | 仕様 | 参照済 | 関連あり |

## 1. 要求の整理

本文
"""

ANA_DEGRADED_SOURCE_MISSING_NOTE = """# ANA

## 0. 参照した既存ドキュメント

| 出典ファイル | 種別 | 状態 | 今回の要求に関係する内容の要約 |
|---|---|---|---|
| /ws/xddp/latest-specs/device-svc/sensor-reader/spec.md | 仕様 | 参照済 | 関連あり |

## 1. 要求の整理

本文
"""

ANA_NORMAL_SOURCE_NO_NOTE = """# ANA

## 0. 参照した既存ドキュメント

| 出典ファイル | 種別 | 状態 | 今回の要求に関係する内容の要約 |
|---|---|---|---|
| /ws/baseline_docs/device-svc/specs/sensor-reader/spec.md | 仕様 | 参照済 | 関連あり |

## 1. 要求の整理

本文
"""

ANA_NO_SECTION0 = """# ANA

## 1. 要求の整理

本文
"""

ANA_NONE_MODE = """# ANA

## 0. 参照した既存ドキュメント

参照なし（初回 CR）

## 1. 要求の整理

本文
"""

ANA_DEGRADED_SOURCE_WITH_SPACED_NOTE = """# ANA

## 0. 参照した既存ドキュメント

承認済み知識ハブへの昇格が未完了のため、作業中の最新仕様置き場から直接参照（degraded  mode）

| 出典ファイル | 種別 | 状態 | 今回の要求に関係する内容の要約 |
|---|---|---|---|
| /ws/xddp/latest-specs/device-svc/sensor-reader/spec.md | 仕様 | 参照済 | 関連あり |

## 1. 要求の整理

本文
"""

# 要約列（テーブル本体、テーブル直前の注記段落の外）に "degraded mode" という語がそのまま
# （半角スペース区切りのみで）出現するケース。_crs_normalize は空白類のみを除去するため、
# 探索範囲をセクション全体のままにすると（旧設計）この行も「注記あり」と誤って判定してしまう
# （false negative）。探索範囲をテーブル直前の段落に限定した新設計であれば、この行は無視され
# 正しく「注記なし」として検出される。この差を検証することが本フィクスチャの目的であるため、
# "degraded" と "mode" の間に日本語の助詞など、正規化後も連結を妨げる文字を挟んではならない。
ANA_DEGRADED_SOURCE_MARKER_ONLY_IN_SUMMARY_COLUMN = """# ANA

## 0. 参照した既存ドキュメント

| 出典ファイル | 種別 | 状態 | 今回の要求に関係する内容の要約 |
|---|---|---|---|
| /ws/xddp/latest-specs/device-svc/sensor-reader/spec.md | 仕様 | 参照済 | 旧仕様（degraded mode）からの移行に関連 |

## 1. 要求の整理

本文
"""


class AnaLintTestCase(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.root = Path(self.tmpdir.name)

    def tearDown(self):
        self.tmpdir.cleanup()

    def _run_ana(self, content, doc_type="ANA"):
        p = self.root / "ANA.md"
        p.write_text(content, encoding="utf-8")
        parser = mod.build_parser()
        args = parser.parse_args(["--file", str(p), "--doc-type", doc_type])
        buf = io.StringIO()
        with redirect_stdout(buf):
            args.func(args)
        return json.loads(buf.getvalue())

    def test_degraded_source_with_note_no_issue(self):
        result = self._run_ana(ANA_DEGRADED_SOURCE_WITH_NOTE)
        self.assertTrue(result["ana"]["applicable"])
        self.assertEqual(result["ana"]["issues"], [])

    def test_degraded_source_missing_note_flagged(self):
        result = self._run_ana(ANA_DEGRADED_SOURCE_MISSING_NOTE)
        issues = result["ana"]["issues"]
        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0]["check"], "A1")
        self.assertEqual(issues[0]["level"], "error")

    def test_normal_source_no_note_required(self):
        result = self._run_ana(ANA_NORMAL_SOURCE_NO_NOTE)
        self.assertEqual(result["ana"]["issues"], [])

    def test_missing_section0_flagged(self):
        result = self._run_ana(ANA_NO_SECTION0)
        issues = result["ana"]["issues"]
        self.assertEqual(len(issues), 1)
        self.assertIn("見出し", issues[0]["message"])

    def test_none_mode_no_table_no_issue(self):
        result = self._run_ana(ANA_NONE_MODE)
        self.assertEqual(result["ana"]["issues"], [])

    def test_whitespace_variant_marker_recognized(self):
        result = self._run_ana(ANA_DEGRADED_SOURCE_WITH_SPACED_NOTE)
        self.assertEqual(result["ana"]["issues"], [])

    def test_marker_words_in_summary_column_not_treated_as_note(self):
        # 要約列の自由記述に「degraded」「mode」に相当する語が偶発的に現れても、
        # 注記段落（テーブル直前）を対象範囲としているため、注記なしとして正しく検出される
        result = self._run_ana(ANA_DEGRADED_SOURCE_MARKER_ONLY_IN_SUMMARY_COLUMN)
        issues = result["ana"]["issues"]
        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0]["check"], "A1")

    def test_degraded_source_relative_path_flagged(self):
        content = """# ANA

## 0. 参照した既存ドキュメント

| 出典ファイル | 種別 | 状態 | 今回の要求に関係する内容の要約 |
|---|---|---|---|
| latest-specs/device-svc/sensor-reader/spec.md | 仕様 | 参照済 | 関連あり |

## 1. 要求の整理

本文
"""
        result = self._run_ana(content)
        issues = result["ana"]["issues"]
        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0]["check"], "A1")

    def test_degraded_source_relative_path_with_note_no_issue(self):
        content = """# ANA

## 0. 参照した既存ドキュメント

承認済み知識ハブへの昇格が未完了のため、作業中の最新仕様置き場（`latest-specs/`）から直接参照（degraded mode）

| 出典ファイル | 種別 | 状態 | 今回の要求に関係する内容の要約 |
|---|---|---|---|
| latest-specs/device-svc/sensor-reader/spec.md | 仕様 | 参照済 | 関連あり |

## 1. 要求の整理

本文
"""
        self.assertEqual(self._run_ana(content)["ana"]["issues"], [])

    def test_not_applicable_for_other_doc_type(self):
        result = self._run_ana(ANA_DEGRADED_SOURCE_MISSING_NOTE, doc_type="CRS")
        self.assertFalse(result["ana"]["applicable"])
        self.assertNotIn("issues", result["ana"])


SPO_SUMMARY_OK = """# SPO

## 4. データ仕様・副作用・フロー

### 4.1 外部副作用一覧（必須）

| 識別子 | ファイルパス | 副作用種別 | 対象 | 備考 |
|---|---|---|---|---|
| save_preset | src/a.c | ファイルI/O | preset.dat | |

### 4.2 データフロー図（DFD）（必須）

```mermaid
graph LR
    A --> B
```

## 5. 影響範囲の分析

### 5.1 直接影響箇所

| ファイルパス | 識別子 | 影響種別 | モジュール | 説明 |
|---|---|---|---|---|
| src/a.c | save_preset | 変更必要 | mod | x |

### 5.5 テスト可能性

| ファイルパス | テストファイル | テスト有無 | テスト可能性 | 備考 |
|---|---|:---:|---|---|
| src/a.c | t.c | ✅ あり | DI可能 | |

### 5.6 非機能特性・実装制約の観察

観察なし

### 5.7 既知制約との照合

対象外（code-knowledge 未整備）

### 5.8 影響仮説
<!-- 書き手: スクリプト -->

> 全量は `SPO-{CR番号}-hypotheses.md`。

影響仮説は作っていない（下調べの影響仮説のファイルが無い）

---

## 6. 機能ソースコード対応表
"""

SPO_FUNCMAP_OK = """# funcmap

| 機能ID／仕様項目 | リポジトリ | ファイルパス | クラス／関数名 | 現行シグネチャ（概略） | 直接呼び出し元数 | 影響種別 | 行番号 | 備考 |
|---|---|---|---|---|:---:|---|---|---|
| CR-2026-970-SP-001-001.001 | repoA | src/a.c | save_preset | int save_preset(void) | 3 | 変更必要 | 10 | |
"""

SPO_COUNTS_OK = """# counts

| 初期シンボル | 直接呼び出し元数 | 発見ファイル |
|---|---|---|
| `save_preset` | 3 | `a.c`, `b.c`, `c.c` |
"""


SPO_RUNS_ADOPTED = json.dumps({"cr": "CR-2026-970", "repo": "repoA", "runs": [
    {"run": "initial", "origin": "specout", "adopted": True, "adopted_by": "specout", "adopted_on": "2026-10-13"},
    {"run": "arch-b", "origin": "architect-agent", "adopted": False, "adopted_by": None, "adopted_on": None},
]})
SPO_RUNS_UNADOPTED = json.dumps({"cr": "CR-2026-970", "repo": "repoA", "runs": [
    {"run": "initial", "origin": "specout", "adopted": False, "adopted_by": None, "adopted_on": None},
]})


class SpIdReaderTestCase(unittest.TestCase):
    """funcmap の SP-ID を読む公開関数（SPO 検査 F1 と工程5 の arch_sp_funcmap.py が共有する）。"""

    FUNCMAP = """# funcmap

| 機能ID／仕様項目 | ファイルパス |
|---|---|
| {機能ID} | {パス} |
| CR-T-SP-001-001.010 | a.c |
| CR-T-SP-001-001.010 | b.c |
| `CR-T-SP-002-001.010` | c.c |
"""

    def test_funcmap_sp_ids(self):
        self.assertEqual(mod.funcmap_sp_ids(self.FUNCMAP.split("\n")),
                         (True, ["CR-T-SP-001-001.010", "CR-T-SP-002-001.010"]))

    def test_funcmap_sp_ids_no_table(self):
        self.assertEqual(mod.funcmap_sp_ids(["# funcmap", "", "| a | b |", "|---|---|", "| x | y |"]), (False, []))


class SpoLintTestCase(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.cr = Path(self.tmpdir.name) / "CR-2026-970"

    def tearDown(self):
        self.tmpdir.cleanup()

    def _setup(self, summary=SPO_SUMMARY_OK, funcmap=SPO_FUNCMAP_OK, counts=SPO_COUNTS_OK,
               crs=CRS_CLEAN, repo="repoA", runs=SPO_RUNS_ADOPTED):
        d = self.cr / "04_specout" / repo
        (d / "work").mkdir(parents=True, exist_ok=True)
        if runs is not None:
            (d / "ripple").mkdir(parents=True, exist_ok=True)
            (d / "ripple" / "runs.json").write_text(runs, encoding="utf-8")
        (self.cr / "03_change-requirements").mkdir(parents=True, exist_ok=True)
        spo = d / "SPO-CR-2026-970.md"
        spo.write_text(summary, encoding="utf-8")
        if funcmap is not None:
            (d / "SPO-CR-2026-970-funcmap.md").write_text(funcmap, encoding="utf-8")
        if counts is not None:
            (d / "work" / "SPO-CR-2026-970-funcmap-counts.md").write_text(counts, encoding="utf-8")
        if crs is not None:
            (self.cr / "03_change-requirements" / "CRS-CR-2026-970.md").write_text(crs, encoding="utf-8")
        return spo

    def _run(self, spo, doc_type="SPO"):
        args = mod.build_parser().parse_args(["--file", str(spo), "--doc-type", doc_type])
        buf = io.StringIO()
        with redirect_stdout(buf):
            args.func(args)
        return json.loads(buf.getvalue())

    def _checks(self, spo):
        return [(i["check"], i["level"]) for i in self._run(spo)["spo"]["issues"]]

    def test_clean_no_issue(self):
        self.assertEqual(self._checks(self._setup()), [])

    def test_not_applicable_for_other_doc_type(self):
        r = self._run(self._setup(), doc_type="CRS")
        self.assertFalse(r["spo"]["applicable"])

    def test_f1_missing_sp_row(self):
        fm = SPO_FUNCMAP_OK.replace("CR-2026-970-SP-001-001.001", "CR-2026-970-SP-009-009.009")
        self.assertIn(("F1", "error"), self._checks(self._setup(funcmap=fm)))

    def test_f1_crs_missing_warning(self):
        self.assertEqual(self._checks(self._setup(crs=None)), [("F1", "warning")])

    def test_f1_backquoted_id_ok(self):
        # 機能ID をバッククォートで囲んでも、CRS の SP がそろっていれば F1 の error を出さない
        fm = SPO_FUNCMAP_OK.replace("| CR-2026-970-SP-001-001.001 |", "| `CR-2026-970-SP-001-001.001` |")
        self.assertNotIn("F1", [c for c, _ in self._checks(self._setup(funcmap=fm))])

    def test_f2_blank_error(self):
        fm = SPO_FUNCMAP_OK.replace("| 3 |", "|  |")
        self.assertIn(("F2", "error"), self._checks(self._setup(funcmap=fm)))

    def test_f2_mismatch_error(self):
        fm = SPO_FUNCMAP_OK.replace("| 3 |", "| 4 |")
        self.assertIn(("F2", "error"), self._checks(self._setup(funcmap=fm)))

    def test_f2_confirmed_ok(self):
        fm = SPO_FUNCMAP_OK.replace("| 3 |", "| 5(確認済) |")
        self.assertEqual(self._checks(self._setup(funcmap=fm)), [])

    def test_f2_no_counts_row_requires_new_notation(self):
        counts = SPO_COUNTS_OK.replace("save_preset", "other")
        self.assertIn(("F2", "error"), self._checks(self._setup(counts=counts)))
        fm = SPO_FUNCMAP_OK.replace("| 3 |", "| 0(新) |")
        self.assertEqual(self._checks(self._setup(funcmap=fm, counts=counts)), [])

    def test_f2_no_counts_file_only_filled(self):
        self.assertEqual(self._checks(self._setup(counts=None)), [])
        fm = SPO_FUNCMAP_OK.replace("| 3 |", "|  |")
        self.assertIn(("F2", "error"), self._checks(self._setup(funcmap=fm, counts=None)))

    def test_f3_confirm_needed_error(self):
        fm = SPO_FUNCMAP_OK.replace("| 3 |", "| 確認要 |")
        self.assertIn(("F3", "error"), self._checks(self._setup(funcmap=fm)))

    def test_f4_kind_mismatch_error(self):
        fm = SPO_FUNCMAP_OK.replace("変更必要", "参照のみ")
        self.assertIn(("F4", "error"), self._checks(self._setup(funcmap=fm)))

    def test_f4_identifier_missing_in_51_error(self):
        fm = SPO_FUNCMAP_OK.replace("save_preset", "other_fn")
        self.assertIn(("F4", "error"), self._checks(self._setup(funcmap=fm, counts=SPO_COUNTS_OK)))

    # -- 未測定（`—`）: counts に行が無い識別子 ------------------------------------------------

    def _fm_row(self, name, count, kind):
        return SPO_FUNCMAP_OK.replace("| save_preset | int save_preset(void) | 3 | 変更必要 |",
                                      f"| {name} | int {name}(void) | {count} | {kind} |")

    def test_unmeasured_both_dash_without_51_row_is_exempt(self):
        fm = self._fm_row("other_fn", "—", "—")
        self.assertEqual(self._checks(self._setup(funcmap=fm)), [])

    def test_unmeasured_with_51_row_and_matching_kind_is_ok(self):
        counts = SPO_COUNTS_OK.replace("save_preset", "other")
        fm = self._fm_row("save_preset", "—", "変更必要")
        self.assertEqual(self._checks(self._setup(funcmap=fm, counts=counts)), [])

    def test_unmeasured_with_kind_but_no_51_row_is_f4_only(self):
        fm = self._fm_row("other_fn", "—", "変更必要")
        self.assertEqual(self._checks(self._setup(funcmap=fm)), [("F4", "error")])

    def test_unmeasured_dash_kind_with_51_row_is_f4(self):
        counts = SPO_COUNTS_OK.replace("save_preset", "other")
        fm = self._fm_row("save_preset", "—", "—")
        self.assertEqual(self._checks(self._setup(funcmap=fm, counts=counts)), [("F4", "error")])

    # -- 直接呼び出し元が 0 件: counts の値が 0 の識別子 ------------------------------------------

    def _counts_with(self, name, value):
        return SPO_COUNTS_OK + f"| `{name}` | {value} | （なし） |\n"

    def test_zero_count_with_dash_kind_without_51_row_is_exempt(self):
        fm = self._fm_row("other_fn", "0", "—")
        self.assertEqual(self._checks(self._setup(funcmap=fm, counts=self._counts_with("other_fn", 0))), [])

    def test_zero_count_with_kind_but_no_51_row_is_f4(self):
        fm = self._fm_row("other_fn", "0", "変更必要")
        self.assertEqual(self._checks(self._setup(funcmap=fm, counts=self._counts_with("other_fn", 0))),
                         [("F4", "error")])

    def test_nonzero_count_without_51_row_is_f4(self):
        fm = self._fm_row("other_fn", "1", "—")
        self.assertEqual(self._checks(self._setup(funcmap=fm, counts=self._counts_with("other_fn", 1))),
                         [("F4", "error")])

    def test_dash_for_identifier_in_counts_is_f2(self):
        fm = self._fm_row("save_preset", "—", "変更必要")
        self.assertEqual(self._checks(self._setup(funcmap=fm)), [("F2", "error")])

    def test_similar_dash_marks_are_treated_as_unmeasured(self):
        for mark in ("-", "–", "ー", "―"):
            with self.subTest(mark=mark):
                fm = self._fm_row("other_fn", mark, mark)
                self.assertEqual(self._checks(self._setup(funcmap=fm)), [])

    def test_unmeasured_without_counts_file_is_not_exempt_from_f4(self):
        fm = self._fm_row("other_fn", "—", "—")
        self.assertEqual(self._checks(self._setup(funcmap=fm, counts=None)), [("F4", "error")])

    def test_summary_template_placeholder_only_on_diagram_line(self):
        # テンプレートの図の行（プレースホルダーだけの行）を置換すれば、注記を含めてプレースホルダーが残らない
        tpl = (Path(__file__).resolve().parents[3] / "xddp-04-specout" / "templates"
               / "04_specout-summary-template.md").read_text(encoding="utf-8")
        replaced = "\n".join("```mermaid\ngraph LR\n    A --> B\n```" if ln.strip() == mod.SPO_DFD_PLACEHOLDER else ln
                             for ln in tpl.split("\n"))
        self.assertNotIn(mod.SPO_DFD_PLACEHOLDER, replaced)

    def test_funcmap_missing_warning_and_s_checks_still_run(self):
        spo = self._setup(summary=SPO_SUMMARY_OK.replace("### 5.7", "### 5.97"), funcmap=None)
        self.assertEqual(sorted(self._checks(spo)), [("F0", "warning"), ("S5", "warning")])

    def _assert_only_f4_skipped(self, runs):
        # 採用した波紋調査なし: §5.1 に識別子の行が無くても F4 は検査対象外。F1〜F3・S1〜S5 は今どおり
        fm = self._fm_row("other_fn", "—", "変更必要")
        spo = self._setup(funcmap=fm, counts=None)
        self.assertEqual(self._checks(spo), [("F4", "error")])
        spo = self._setup(funcmap=fm, counts=None, runs=runs)
        if runs is None:
            (spo.parent / "ripple" / "runs.json").unlink()
        r = self._run(spo)["spo"]
        self.assertEqual(r["issues"], [])
        self.assertEqual([(c["check"], c["applicable"]) for c in r["checks_skipped"]], [("F4", False)])
        fm_bad = fm.replace("| — | 変更必要 |", "|  | 変更必要 |").replace("CR-2026-970-SP-001-001.001", "CR-2026-970-SP-009-009.009")
        spo = self._setup(funcmap=fm_bad, counts=None, summary=SPO_SUMMARY_OK.replace("### 5.7", "### 5.97"), runs=runs)
        self.assertEqual(sorted(self._checks(spo)), [("F1", "error"), ("F2", "error"), ("S5", "warning")])

    def test_runs_json_missing_skips_only_f4(self):
        self._assert_only_f4_skipped(None)

    def test_runs_json_without_adopted_run_skips_only_f4(self):
        self._assert_only_f4_skipped(SPO_RUNS_UNADOPTED)

    def test_runs_json_empty_runs_skips_only_f4(self):
        self._assert_only_f4_skipped(json.dumps({"cr": "CR-2026-970", "repo": "repoA", "runs": []}))

    def test_runs_json_invalid_is_treated_as_missing(self):
        for text in ("{not json", "[]", '{"runs": {"run": "initial", "adopted": true}}',
                     '{"runs": [{"run": "initial", "adopted": "true"}]}'):
            with self.subTest(text=text):
                self._assert_only_f4_skipped(text)

    def test_runs_json_with_adopted_run_checks_f4(self):
        fm = self._fm_row("other_fn", "—", "変更必要")
        r = self._run(self._setup(funcmap=fm, counts=None, runs=SPO_RUNS_ADOPTED))["spo"]
        self.assertEqual([(i["check"], i["level"]) for i in r["issues"]], [("F4", "error")])
        self.assertNotIn("F4", [c["check"] for c in r.get("checks_skipped", [])])

    def test_no_ripple_marker_alone_does_not_skip_f4(self):
        # 採用した調査があれば work/no-ripple.json の有無によらず F4 を検査する
        fm = self._fm_row("other_fn", "—", "変更必要")
        spo = self._setup(funcmap=fm, counts=None)
        (spo.parent / "work" / "no-ripple.json").write_text('{"repo": "repoA"}', encoding="utf-8")
        self.assertEqual(self._checks(spo), [("F4", "error")])

    def test_funcmap_missing_message_asks_for_rerun(self):
        r = self._run(self._setup(funcmap=None))["spo"]
        msg = next(i["message"] for i in r["issues"] if i["check"] == "F0")
        self.assertIn("/xddp-04-specout {CR} を再実行", msg)
        self.assertNotIn("document モード", msg)

    def test_cross_skips_f_checks(self):
        spo = self._setup(repo="cross", funcmap=None)
        r = self._run(spo)["spo"]
        self.assertEqual(r["issues"], [])
        self.assertEqual([c["check"] for c in r["checks_skipped"]], ["F1", "F2", "F3", "F4", "S1", "S2", "S3", "S4", "S5", "S6", "S7"])
        self.assertTrue(all(c["applicable"] is False for c in r["checks_skipped"]))
        # cross は §5.8 が無くても S6 を出さない
        spo = self._setup(repo="cross", funcmap=None, summary=SPO_SUMMARY_OK.replace("### 5.8", "### 5.98"))
        self.assertEqual(self._run(spo)["spo"]["issues"], [])

    def test_cross_template_has_no_s_issues(self):
        # cross のテンプレートは §4.1・§4.2・§5.5〜§5.7 を持たない
        tpl = (Path(mod.__file__).resolve().parents[2] / "xddp-04-specout" / "templates"
               / "04_specout-cross-repo-template.md").read_text(encoding="utf-8")
        self.assertNotIn(mod.SPO_DFD_PLACEHOLDER, tpl)
        self.assertEqual(self._run(self._setup(repo="cross", funcmap=None, summary=tpl))["spo"]["issues"], [])
        # 同じ内容でも、リポジトリごとの SPO なら S1〜S5 を出す
        checks = {c for c, _ in self._checks(self._setup(summary=tpl))}
        self.assertLessEqual({"S1", "S2", "S3", "S4", "S5"}, checks)

    def test_cross_folder_above_cr_is_not_cross(self):
        # CR より上のフォルダの名前が cross でも、リポジトリごとの SPO は検査する
        self.cr = Path(self.tmpdir.name) / "cross" / "CR-2026-970"
        spo = self._setup(summary=SPO_SUMMARY_OK.replace("### 4.1", "### 4.91"),
                          funcmap=SPO_FUNCMAP_OK.replace("SP-001-001.001", "SP-009-009.009"))
        r = self._run(spo)["spo"]
        self.assertEqual(r["checks_skipped"], [])
        self.assertLessEqual({"F1", "S1"}, {i["check"] for i in r["issues"]})

    def test_relative_path_gives_same_result(self):
        spo = self._setup(funcmap=SPO_FUNCMAP_OK.replace("SP-001-001.001", "SP-009-009.009"))
        want = self._run(spo)
        self.assertIn("F1", {i["check"] for i in want["spo"]["issues"]})
        cwd = os.getcwd()
        try:
            for base in (self.cr.parent, spo.parent.parent, spo.parent):
                os.chdir(base)
                got = self._run(spo.relative_to(base))
                self.assertEqual((got["spo"], got["ids"]), (want["spo"], want["ids"]), base)
        finally:
            os.chdir(cwd)

    # -- --resume-round（工程4a の再開の記録の漏れを補う） ----------------------------------------

    def _resume(self, spo, *argv):
        args = mod.build_parser().parse_args(["--file", str(spo), "--doc-type", "SPO", *argv])
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            args.func(args)
        return json.loads(out.getvalue()), err.getvalue()

    def test_resume_round_fills_only_when_given(self):
        import xddp_resume
        spo = self._setup()
        self._setup(repo="cross", funcmap=None)
        review = spo.parent / "review" / "04_specout-review.md"
        review.parent.mkdir()
        review.write_text("**レビュー回数：** 1回目  \n", encoding="utf-8")
        with redirect_stdout(io.StringIO()):
            xddp_resume.main(["init", "--cr-path", str(self.cr), "--step", "4a", "--profile", "full", "--mode", "change"])
        record = self.cr / ".step-resume-4a.json"
        before = record.read_text(encoding="utf-8")
        for argv in ([], ["--cross-gate", "warn"], ["--cross-gate", "off"]):
            r, _ = self._resume(spo, *argv)
            self.assertNotIn("resume_record", r)
        self.assertEqual(record.read_text(encoding="utf-8"), before)
        r, err = self._resume(spo, "--resume-round", "2")
        self.assertEqual((r["ok"], r["resume_record"]["recorded"], err),
                         (True, ["review:04_specout/repoA/review/04_specout-review.md#f1"], ""))
        cross = self.cr / "04_specout" / "cross" / "SPO-CR-2026-970.md"
        self.assertEqual(self._resume(cross, "--resume-round", "2")[0]["resume_record"]["recorded"], [])

    def test_resume_round_failure_does_not_change_result(self):
        spo = self._setup()
        want, _ = self._resume(spo)
        got, err = self._resume(spo, "--resume-round", "1")          # 再開の記録が無い
        self.assertEqual(got.pop("resume_record")["recorded"], [])
        self.assertEqual(got, want)
        self.assertIn("⚠️", err)

    # -- F2・F4 の名前の照合（修飾名・種別の注記） ------------------------------------------------

    def test_symbol_keys(self):
        self.assertEqual(mod._spo_symbol_keys("AlertEvent"), ["AlertEvent"])
        self.assertEqual(mod._spo_symbol_keys("`AlertEvent（データ型）`"), ["AlertEvent（データ型）", "AlertEvent"])
        self.assertEqual(mod._spo_symbol_keys("Dispatcher.raise_alert"), ["Dispatcher.raise_alert", "raise_alert"])
        self.assertEqual(mod._spo_symbol_keys("ns::Motor::start"), ["ns::Motor::start", "start"])
        self.assertEqual(mod._spo_plain_name("Foo.bar (method)"), "Foo.bar")

    def test_f2_qualified_name_matches_plain_count(self):
        fm = self._fm_row("Dispatcher.save_preset", "3", "変更必要")
        self.assertEqual(self._checks(self._setup(funcmap=fm)), [])
        fm = self._fm_row("Dispatcher.save_preset", "5", "変更必要")
        self.assertIn(("F2", "error"), self._checks(self._setup(funcmap=fm)))

    def test_f2_annotated_name_matches_count(self):
        fm = self._fm_row("save_preset（関数）", "3", "変更必要")
        self.assertEqual(self._checks(self._setup(funcmap=fm)), [])

    def test_f2_exact_name_has_priority(self):
        counts = self._counts_with("Preset.save_preset", 7)
        fm = self._fm_row("Preset.save_preset", "7", "変更必要")
        self.assertEqual(self._checks(self._setup(funcmap=fm, counts=counts)), [])
        fm = self._fm_row("Preset.save_preset", "3", "変更必要")
        self.assertIn(("F2", "error"), self._checks(self._setup(funcmap=fm, counts=counts)))

    def test_f4_qualified_name_matches_51_plain(self):
        fm = self._fm_row("Preset::save_preset", "3", "変更必要")
        self.assertEqual(self._checks(self._setup(funcmap=fm)), [])
        fm = self._fm_row("Preset::save_preset", "3", "参照のみ")
        self.assertEqual(self._checks(self._setup(funcmap=fm)), [("F4", "error")])

    def _summary_with_file_scope(self, path="src/a.c"):
        return SPO_SUMMARY_OK.replace("| src/a.c | save_preset | 変更必要 | mod | x |\n",
                                      f"| src/a.c | save_preset | 変更必要 | mod | x |\n| {path} | （関数の外） | 参照のみ | mod | y |\n")

    def test_f4_type_seed_with_file_scope_row_is_exempt(self):
        fm = self._fm_row("PresetRecord", "2", "—")
        counts = self._counts_with("PresetRecord", 2)
        self.assertEqual(self._checks(self._setup(summary=self._summary_with_file_scope(), funcmap=fm, counts=counts)), [])
        fm = self._fm_row("PresetRecord（データ型）", "2", "—")
        self.assertEqual(self._checks(self._setup(summary=self._summary_with_file_scope(), funcmap=fm, counts=counts)), [])

    def test_f4_type_seed_without_same_file_scope_row_is_f4(self):
        fm = self._fm_row("PresetRecord", "2", "—")
        counts = self._counts_with("PresetRecord", 2)
        self.assertEqual(self._checks(self._setup(funcmap=fm, counts=counts)), [("F4", "error")])
        summary = self._summary_with_file_scope(path="src/other.c")
        self.assertEqual(self._checks(self._setup(summary=summary, funcmap=fm, counts=counts)), [("F4", "error")])

    def test_f4_type_row_is_compared(self):
        counts = self._counts_with("PresetRecord", 2)
        summary = self._summary_with_file_scope().replace(
            "| src/a.c | （関数の外） |", "| src/a.c | PresetRecord | 変更必要 | mod | z |\n| src/a.c | （関数の外） |")
        for kind, want in (("変更必要", []), ("—", [("F4", "error")])):
            spo = self._setup(summary=summary, funcmap=self._fm_row("PresetRecord", "2", kind), counts=counts)
            self.assertEqual(self._checks(spo), want, kind)

    def test_f4_type_seed_with_kind_is_not_exempt(self):
        fm = self._fm_row("PresetRecord", "2", "変更必要")
        counts = self._counts_with("PresetRecord", 2)
        self.assertEqual(self._checks(self._setup(summary=self._summary_with_file_scope(), funcmap=fm, counts=counts)),
                         [("F4", "error")])

    def test_f4_qualified_method_is_not_exempt_but_plain_function_is(self):
        counts = self._counts_with("load_preset", 2)
        summary = self._summary_with_file_scope()
        for name in ("Preset.load_preset", "Preset::load_preset"):
            with self.subTest(name=name):
                fm = self._fm_row(name, "2", "—")
                self.assertEqual(self._checks(self._setup(summary=summary, funcmap=fm, counts=counts)), [("F4", "error")])
        # 既知の限界: 素の関数名は型・クラスと区別できないので通る
        fm = self._fm_row("load_preset", "2", "—")
        self.assertEqual(self._checks(self._setup(summary=summary, funcmap=fm, counts=counts)), [])

    def test_f4_exemptions_1_and_2_use_normalized_names(self):
        fm = self._fm_row("Foo（クラス）", "—", "—")
        self.assertEqual(self._checks(self._setup(funcmap=fm)), [])
        fm = self._fm_row("Foo（クラス）", "0", "—")
        self.assertEqual(self._checks(self._setup(funcmap=fm, counts=self._counts_with("Foo", 0))), [])

    def test_f4_same_method_name_in_other_class_known_limit(self):
        # 既知の限界: 素の名前へ落ちて §5.1 の同名の行（別クラスでも）に当たれば通る
        fm = self._fm_row("Other.save_preset", "3", "変更必要").replace("| src/a.c |", "| src/z.c |")
        self.assertEqual(self._checks(self._setup(funcmap=fm)), [])

    # -- S7（影響仮説・下調べ索引の ID）と、SPO 本文の ids ------------------------------------

    def _s7(self, spo):
        return [i for i in self._run(spo)["spo"]["issues"] if i["check"] == "S7"]

    def _ids(self, spo):
        return [(i["check"], i["level"], i["id"]) for i in self._run(spo)["ids"]["issues"]]

    def _summary_with(self, text):
        return SPO_SUMMARY_OK.replace("## 6. 機能ソースコード対応表", text + "\n\n## 6. 機能ソースコード対応表")

    def test_ids_body_full_id_passes_short_id_is_i1_not_s7(self):
        spo = self._setup(summary=self._summary_with("CR-2026-970-SP-001-001.001 は書ける"))
        self.assertEqual(self._ids(spo), [])
        spo = self._setup(summary=self._summary_with("`SP-001-001.001`、SP-001-001.001。"))
        self.assertEqual(self._ids(spo), [("I1", "error", "SP-001-001.001")])
        self.assertEqual(self._s7(spo), [])

    def test_ids_body_unresolvable_ids_are_errors(self):
        spo = self._setup(summary=self._summary_with("SP-001.001 と CR-2026-970-SP-001-001.001〜CR-2026-970-SP-002.001"))
        self.assertEqual(self._ids(spo), [("I1", "error", "SP-001.001"), ("I3", "error", "CR-2026-970-SP-002.001")])

    def test_s7_checks_hypotheses_and_prelim_index(self):
        spo = self._setup()
        (spo.parent / "SPO-CR-2026-970-hypotheses.md").write_text(
            "| H-001 | CRS SP-001.001 | CR-2026-970-SP-001-001.001・.020 |\n", encoding="utf-8")
        (spo.parent / "work" / "prelim-index.md").write_text("| a.c | CR-2026-970-SP-009-001.001 |\n", encoding="utf-8")
        issues = self._s7(spo)
        self.assertEqual([i["id"] for i in issues],
                         ["SP-001.001", "SP-001-001.001・.020", "CR-2026-970-SP-009-001.001"])
        self.assertEqual({i["level"] for i in issues}, {"error"})
        for issue, head in zip(issues, ("SPO-CR-2026-970-hypotheses.md: [I1]", "SPO-CR-2026-970-hypotheses.md: [I2]",
                                        "prelim-index.md: [I3]")):
            self.assertTrue(issue["message"].startswith(head), issue["message"])
        self.assertEqual(self._ids(spo), [])

    def test_s7_mermaid_block(self):
        spo = self._setup()
        (spo.parent / "SPO-CR-2026-970-hypotheses.md").write_text(
            "```mermaid\ngraph LR\n  A[SP-001-001.001]\n```\n\n```\nSP-009-009.009\n```\n", encoding="utf-8")
        self.assertEqual([i["id"] for i in self._s7(spo)], ["SP-001-001.001"])

    def test_quote_lines_skipped_only_in_hypotheses_and_prelim_index(self):
        spo = self._setup(summary=self._summary_with("> 例: CR-2026-970-SP-001-001.009"))
        self.assertEqual(self._ids(spo), [("I3", "error", "CR-2026-970-SP-001-001.009")])
        spo = self._setup()
        (spo.parent / "SPO-CR-2026-970-hypotheses.md").write_text(
            "> 由来の例: CR-2026-970-SP-001-001.008\n\n| H-001 | CR-2026-970-SP-001-001.009 |\n", encoding="utf-8")
        (spo.parent / "work" / "prelim-index.md").write_text("> 例 SP-007-007.007\n", encoding="utf-8")
        self.assertEqual([i["id"] for i in self._s7(spo)], ["CR-2026-970-SP-001-001.009"])

    def test_ids_number_shapes(self):
        crs = CRS_CLEAN + "- **CR-2026-970-SP-0001.0010**: 足す\n"
        spo = self._setup(crs=crs, summary=self._summary_with(
            "CR-2026-970-SP-0001.0010 と CR-2026-970-SP-001-001.0010 と CR-2026-970-SP-001-001.001."))
        self.assertEqual(self._ids(spo), [("I3", "error", "CR-2026-970-SP-001-001.0010")])

    def test_ids_ascii_boundary(self):
        spo = self._setup(summary=self._summary_with("根拠はSP-002.010。XSP-003.010・TSP-001・v1.SP-1 は対象外"))
        self.assertEqual(self._ids(spo), [("I1", "error", "SP-002.010")])

    def test_ids_runs_without_funcmap(self):
        spo = self._setup(funcmap=None, summary=self._summary_with("SP-002.010"))
        self.assertEqual(self._ids(spo), [("I1", "error", "SP-002.010")])

    def test_crs_missing_warning_once(self):
        spo = self._setup(crs=None, funcmap=None, summary=self._summary_with("SP-002.010"))
        (spo.parent / "work" / "prelim-index.md").write_text("| a.c | SP-001.001 |\n", encoding="utf-8")
        self.assertEqual(self._ids(spo), [("I1", "error", "SP-002.010"), ("I3", "warning", "")])
        self.assertEqual([(i["level"], i["id"]) for i in self._s7(spo)], [("error", "SP-001.001")])

    def test_s7_template_notes_do_not_trigger(self):
        tdir = Path(__file__).resolve().parents[3] / "xddp-04-specout" / "templates"
        spo = self._setup()
        for name, dest in (("04_specout-hypotheses-template.md", spo.parent / "SPO-CR-2026-970-hypotheses.md"),
                           ("04_specout-prelim-index-template.md", spo.parent / "work" / "prelim-index.md")):
            dest.write_text((tdir / name).read_text(encoding="utf-8"), encoding="utf-8")
        self.assertEqual(self._s7(spo), [])

    def _s58(self, body):
        start = SPO_SUMMARY_OK.index("> 全量は")
        end = SPO_SUMMARY_OK.index("---\n\n## 6.")
        head = SPO_SUMMARY_OK[:start] + "> 全量は `SPO-{CR番号}-hypotheses.md`。\n\n"
        return head + body + "\n" + SPO_SUMMARY_OK[end:]

    def test_s6_section_missing_empty_placeholder(self):
        self.assertIn(("S6", "warning"),
                      self._checks(self._setup(summary=SPO_SUMMARY_OK.replace("### 5.8", "### 5.98"))))
        header = "| 仮説ID | 変わる事実 | 使う側 | 由来 | 判定 | 資料 | 根拠 |\n|---|---|---|---|---|---|---|\n"
        self.assertIn(("S6", "warning"), self._checks(self._setup(summary=self._s58(header))))
        placeholder = header + "| {仮説ID} | {変わる事実} | {使う側} | {由来} | {判定} | {資料} | {根拠} |\n"
        self.assertIn(("S6", "warning"), self._checks(self._setup(summary=self._s58(placeholder))))
        filled = header + "| H-001 | F-001 | `b.c::g` | コード | 関係あり | なし | b.c:3 で {a, b} を写す |\n"
        self.assertEqual(self._checks(self._setup(summary=self._s58(filled))), [])
        self.assertEqual(self._checks(self._setup(summary=self._s58(mod.impact_hypotheses.NO_HYPOTHESES_LINE))), [])
        summary = mod.impact_hypotheses.SPO_SUMMARY_PREFIX + "2 件（関係あり 0・関係なし 2）。全量は `x`。"
        self.assertEqual(self._checks(self._setup(summary=self._s58(summary))), [])
        self.assertIn(("S6", "warning"), self._checks(self._setup(summary=self._s58("あとで書く。"))))

    def test_s1_missing_and_empty(self):
        no_sec = SPO_SUMMARY_OK.replace("### 4.1", "### 4.9")
        self.assertIn(("S1", "error"), self._checks(self._setup(summary=no_sec)))
        empty = SPO_SUMMARY_OK.replace("| save_preset | src/a.c | ファイルI/O | preset.dat | |\n", "")
        self.assertIn(("S1", "error"), self._checks(self._setup(summary=empty)))
        none = empty.replace("### 4.2", "副作用なし\n\n### 4.2")
        self.assertNotIn(("S1", "error"), self._checks(self._setup(summary=none)))

    def test_s2_no_graph_and_placeholder(self):
        no_graph = SPO_SUMMARY_OK.replace("graph LR", "graph TB")
        self.assertIn(("S2", "error"), self._checks(self._setup(summary=no_graph)))
        ph = SPO_SUMMARY_OK.replace("```mermaid\ngraph LR\n    A --> B\n```", "{SIDE_EFFECTS_DFD_PLACEHOLDER}")
        self.assertEqual([c for c in self._checks(self._setup(summary=ph)) if c[0] == "S2"],
                         [("S2", "error"), ("S2", "error")])

    def test_s3_blank_testability_warning(self):
        s = SPO_SUMMARY_OK.replace("DI可能", "")
        self.assertIn(("S3", "warning"), self._checks(self._setup(summary=s)))

    def test_s4_empty_warning(self):
        s = SPO_SUMMARY_OK.replace("観察なし", "")
        self.assertIn(("S4", "warning"), self._checks(self._setup(summary=s)))

    def test_s5_empty_warning(self):
        s = SPO_SUMMARY_OK.replace("対象外（code-knowledge 未整備）", "")
        self.assertIn(("S5", "warning"), self._checks(self._setup(summary=s)))


class IdsTestCase(unittest.TestCase):
    CR = "CR-2026-970"
    SKILLS = Path(__file__).resolve().parents[3]

    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.cr = self._cr_dir(self.CR)

    def tearDown(self):
        self.tmpdir.cleanup()

    def _cr_dir(self, name, crs=CRS_CLEAN):
        d = Path(self.tmpdir.name) / "xddp" / name
        (d / "03_change-requirements").mkdir(parents=True)
        (d / "01_requirements" / "req-assist").mkdir(parents=True)
        if crs is not None:
            self._write(d / "03_change-requirements" / f"CRS-{name}.md", crs.replace("CR-2026-970", name))
        return d

    def _write(self, path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def _ids(self, path, doc_type):
        r = mod.lint_file(path, doc_type)["ids"]
        self.assertTrue(r["applicable"])
        return [(i["check"], i["level"], i["id"]) for i in r["issues"]]

    def _errs(self, path, doc_type):
        return [(c, i) for c, level, i in self._ids(path, doc_type) if level == "error"]

    def _crs(self, body="", history=""):
        path = self.cr / "03_change-requirements" / f"CRS-{self.CR}.md"
        return self._write(path, CRS_CLEAN + f"\n## 5. 未決事項\n\n{body}\n\n## 7. 変更履歴\n\n{history}\n")

    def _chd(self, body):
        return self._write(self.cr / "06_design" / "repoA" / f"CHD-{self.CR}.md", "# CHD\n\n" + body + "\n")

    def test_i1_body_and_history(self):
        got = self._errs(self._crs("根拠: SR-001-001・SP-001-001.020", "| 1.1 | SP-001-003.010 を足した |"), "CRS")
        self.assertEqual(got, [("I1", "SR-001-001"), ("I1", "SP-001-001.020"), ("I1", "SP-001-003.010")])

    def test_i1_does_not_repeat_l13(self):
        crs = CRS_CLEAN + "- **SP-001-001.002**: 足す\n\n###### SR-001-002 直す\n\n#### UR-002 使いたい\n"
        r = mod.lint_file(self._write(self.cr / "03_change-requirements" / f"CRS-{self.CR}.md", crs), "CRS")
        self.assertIn("L13", [i["check"] for i in r["crs"]["issues"]])
        self.assertEqual(r["ids"]["issues"], [])

    def test_i3_sp_item_outside_section2_is_not_in_crs(self):
        crs = self._crs("- **CR-2026-970-SP-009-001.010**: 2章の外の項目")
        self.assertEqual(self._errs(crs, "CRS"), [("I3", "CR-2026-970-SP-009-001.010")])

    def test_i1_full_ids_and_placeholders_pass(self):
        self.assertEqual(self._errs(self._chd(
            "CR-2026-970-SP-001-001.001・`CR-2026-970-UR-001`・{CR番号}-UR-001・{CR番号}-SP-XXX-YYY.ZZZ"), "CHD"), [])

    def test_cr_name_not_ending_with_ascii(self):
        d = self._cr_dir("CR-2026-決済")
        p = self._write(d / "06_design" / "CHD.md",
                        "CR-2026-決済-SP-001-001.001 と CR-2026-決済-SP-009-009.009 と SP-001-001.001\n")
        self.assertEqual(self._errs(p, "CHD"), [("I1", "SP-001-001.001"), ("I3", "CR-2026-決済-SP-009-009.009")])

    def test_i1_boundary(self):
        self.assertEqual(self._errs(self._chd("根拠はSP-001.001。TSP-001、v1.SP-1"), "CHD"), [("I1", "SP-001.001")])

    def test_i1_cr_part_omitted(self):
        self.assertEqual(self._errs(self._chd("`CR-2026-970-UR-001`・`-SR-001-001`、-UR-02\n\n- UR-001 は…"), "CHD"),
                         [("I1", "-SR-001-001"), ("I1", "-UR-02"), ("I1", "UR-001")])

    def test_code_blocks(self):
        body = ("```\nSP-001.001\n```\n\n```python\nSP-001.002\n```\n\n`SP-001.003`\n\n"
                "```mermaid\nclassDiagram\n  note for A \"CRS SP-001.004\"\n```\n\nSP-001.005\n\n```c\nSP-001.006\n```\n")
        self.assertEqual([i for _, i in self._errs(self._chd(body), "CHD")], ["SP-001.003", "SP-001.004", "SP-001.005"])

    def test_history_heading_inside_code_block_is_not_a_section(self):
        body = "```\n## 変更履歴\n```\n\nCR-2026-970-SP-009-009.009"
        self.assertEqual(self._errs(self._chd(body), "CHD"), [("I3", "CR-2026-970-SP-009-009.009")])

    def test_mermaid_block_i2_i3(self):
        body = ("```mermaid\ngraph LR\n  A[CR-2026-970-SP-001-001.001・.020]\n  B[CR-2026-970-SP-009-009.009]\n"
                "  C[CR-2026-970-SR-001-001]\n```\n")
        self.assertEqual(self._errs(self._chd(body), "CHD"),
                         [("I2", "SP-001-001.001・.020"), ("I3", "CR-2026-970-SP-009-009.009")])

    def test_i2_shapes(self):
        full = "CR-2026-970-SP-001-001.001"
        for text in (f"{full}・.020", f"{full}、.020", f"{full} / .020", f"`{full}`・`.020`", f"**{full}**・**.020**"):
            with self.subTest(text=text):
                self.assertEqual([c for c, _ in self._errs(self._chd(text), "CHD")], ["I2"])
        self.assertEqual(self._errs(self._chd(f"{full}・CR-2026-970-SR-001-001"), "CHD"), [])

    def test_same_id_is_one_issue_with_all_lines(self):
        issues = mod.lint_file(self._chd("SP-001.001 と SP-001.001\n\nSP-001.001"), "CHD")["ids"]["issues"]
        self.assertEqual(len(issues), 1)
        self.assertIn("（L3・L5）", issues[0]["message"])

    def test_i3_crs_body_and_history(self):
        crs = self._crs("CR-2026-970-SR-1 と CR-2026-970-SR-001-001", "CR-2026-970-SP-001-009.010「保存」を削除（不要）")
        self.assertEqual(self._errs(crs, "CRS"), [("I3", "CR-2026-970-SR-1")])

    def test_i3_deleted_id_in_downstream_is_silent(self):
        self._crs(history="CR-2026-970-SP-001-009.010「保存」を削除（不要）")
        self.assertEqual(self._ids(self._chd("CR-2026-970-SP-001-009.010"), "CHD"), [])

    def test_i3_requirement_ids_allowed(self):
        crs = self._crs("要求書 CR-2026-970-UR-01 に対応する")
        self._write(self.cr / "01_requirements" / "req-assist" / "x.md", "CR-2026-970-UR-01\n")
        self.assertEqual(self._errs(crs, "CRS"), [("I3", "CR-2026-970-UR-01")])
        self._write(self.cr / "01_requirements" / "REQ-CR-2026-970.md", "| CR-2026-970-UR-01 | 足す |\n")
        self.assertEqual(self._errs(crs, "CRS"), [])

    def test_i1_requirement_ids_need_exact_match(self):
        crs = self._crs("要求書 UR-01 に対応する")
        req = self.cr / "01_requirements" / "REQ-CR-2026-970.md"
        for text, want in (("UR-01 足す", []), ("CR-2026-970-UR-01 足す", [("I1", "UR-01")]), ("UR-012 足す", [("I1", "UR-01")])):
            with self.subTest(text=text):
                self._write(req, text)
                self.assertEqual(self._errs(crs, "CRS"), want)

    def test_i3_other_cr_ids_ignored(self):
        self.assertEqual(self._errs(self._chd("CR-2026-001-SP-001-001.010"), "CHD"), [])
        d = self._cr_dir("2026-970")
        p = self._write(d / "06_design" / "CHD.md", "CR-2026-970-SP-001-009.010 と 2026-970-SP-001-009.010\n")
        self.assertEqual(self._errs(p, "CHD"), [("I3", "2026-970-SP-001-009.010")])

    def test_i3_downstream_doc_types(self):
        for doc_type, rel in (("CHD", "06_design/repoA/CHD.md"), ("TSP", "09_test-spec/repoA/TSP.md"),
                              ("DSN", "05_architecture/repoA/DSN.md"), ("SPO", "04_specout/cross/SPO-CR-2026-970-cross.md")):
            with self.subTest(doc_type=doc_type):
                p = self._write(self.cr / rel, "SP-001-001.001 と CR-2026-970-SP-009-009.009\n")
                self.assertEqual(self._errs(p, doc_type), [("I1", "SP-001-001.001"), ("I3", "CR-2026-970-SP-009-009.009")])

    def test_crs_missing(self):
        d = self._cr_dir("CR-2026-971", crs=None)
        self._write(d / "01_requirements" / "REQ.md", "UR-01\n")
        p = self._write(d / "06_design" / "CHD.md", "UR-01 と SP-001.001 と CR-2026-971-SP-001-001.010\n")
        self.assertEqual(self._ids(p, "CHD"), [("I1", "error", "SP-001.001"), ("I3", "warning", "")])

    def test_spec_outside_cr_skips_i3(self):
        p = self._write(Path(self.tmpdir.name) / "xddp" / "latest-specs" / "repoA" / "spec.md", "# s\n\nUR-01 と CR-2026-970-SP-9\n")
        r = mod.lint_file(p, "SPEC")["ids"]
        self.assertEqual([(i["check"], i["id"]) for i in r["issues"]], [("I1", "UR-01")])
        self.assertEqual([s["check"] for s in r["checks_skipped"]], ["I3"])

    def test_not_applicable_doc_types(self):
        p = self._chd("SP-1")
        for doc_type in ("ANA", "REQ", "PLAN", "RCA"):
            self.assertEqual(mod.lint_file(p, doc_type)["ids"], {"applicable": False})

    def test_templates_have_no_short_ids(self):
        names = [n for d in ("xddp-03-req", "xddp-05-arch", "xddp-06-design", "xddp-09-test", "xddp-10-test-run", "xddp-04-specout")
                 for n in sorted((self.SKILLS / d / "templates").glob("*.md"))]
        self.assertGreater(len(names), 10)
        for path in names:
            with self.subTest(path=path.name):
                quotes = path.name in ("04_specout-hypotheses-template.md", "04_specout-prelim-index-template.md")
                ctx = mod._id_context(path)
                self.assertEqual(mod._id_form_issues(mod._read_lines(path), ctx, skip_quotes=quotes), [])

    def _complete(self, text, base=""):
        path = self.cr / "06_design" / "repoA" / "CHD.md"
        lines, counts = mod.complete_sp_ids(text.split("\n"), path, base.split("\n"))
        return "\n".join(lines), counts

    def test_complete_sp_ids(self):
        got, counts = self._complete("SP-001-001.001 と `-SP-001-001.001`\n\n```mermaid\nA[SP-001-001.001]\n```")
        full = "CR-2026-970-SP-001-001.001"
        self.assertEqual(got, f"{full} と `{full}`\n\n```mermaid\nA[{full}]\n```")
        self.assertEqual(counts, {"SP-001-001.001": 3})

    def test_complete_sp_ids_leaves_others(self):
        for text in ("SP-009-009.009", "UR-001・SR-001-001", "CR-2026-001-SP-001-001.001", "SP-001-001.0010",
                     "CR-2026-970-SP-001-001.001", "```\nSP-001-001.001\n```"):
            self.assertEqual(self._complete(text), (text, {}), text)
        self.assertEqual(self._complete("a SP-001-001.001\nb", "a SP-001-001.001"), ("a SP-001-001.001\nb", {}))

    def test_complete_sp_ids_abbreviation_head_only(self):
        self.assertEqual(self._complete("SP-001-001.001・.020")[0], "CR-2026-970-SP-001-001.001・.020")

    def test_complete_sp_ids_skips_requirement_and_ana_ids(self):
        for rel in ("01_requirements/REQ.md", f"02_analysis/ANA-{self.CR}.md"):
            p = self._write(self.cr / rel, "SP-001-001.001\n")
            self.assertEqual(self._complete("SP-001-001.001")[1], {}, rel)
            p.unlink()

    def test_complete_sp_ids_without_crs(self):
        (self.cr / "03_change-requirements" / f"CRS-{self.CR}.md").unlink()
        self.assertEqual(self._complete("SP-001-001.001"), ("SP-001-001.001", {}))


class CrossScopeLintTest(unittest.TestCase):
    """cross DSN の「### 3.1. SP との対応」の検査（X1〜X3）。"""

    CR = IdsTestCase.CR
    setUp, tearDown = IdsTestCase.setUp, IdsTestCase.tearDown
    _cr_dir, _write = IdsTestCase._cr_dir, IdsTestCase._write

    def _dsn(self, *rows, repo="cross"):
        table = "### 3.1. SP との対応\n\n| SP ID | 扱い | インタフェース・理由 |\n|---|---|---|\n" + "\n".join(rows)
        return self._write(self.cr / "05_architecture" / repo / f"DSN-{self.CR}-cross.md",
                           "# DSN\n\n" + (table if rows else "") + "\n")

    def _x(self, path, doc_type="DSN"):
        r = mod.lint_file(path, doc_type)["cross_scope"]
        self.assertTrue(r["applicable"])
        self.assertTrue(all(i["level"] == "warning" for i in r["issues"]))
        return [(i["check"], i["id"]) for i in r["issues"]]

    def _sps(self):
        return sorted(mod.crs_model.crs_ids(CRS_CLEAN.split("\n"))["sp"])

    def test_x_clean_and_missing(self):
        sps = self._sps()
        rows = [f"| {sp} | 扱う | `GET /x/{{id}}` |" for sp in sps]
        self.assertEqual(self._x(self._dsn(*rows)), [])
        self.assertEqual(self._x(self._dsn()), [("X1", "")])
        other = f"| {self.CR}-SP-009-009.010 | 扱う | a |"
        self.assertEqual(self._x(self._dsn(other, *rows[1:])), [("X1", sps[0])])

    def test_x2_x3(self):
        sps = self._sps()
        rest = [f"| {sp} | 扱う | a |" for sp in sps[1:]]
        for row, want in ((f"| {sps[0]} | 影響なし | a |", "X2"), (f"| {sps[0]} | 扱う | |", "X3"),
                          (f"| {sps[0]} | 扱う | {{インタフェース名、または理由}} |", "X3")):
            self.assertEqual(self._x(self._dsn(row, *rest)), [(want, sps[0])])
        both = [f"| {sps[0]} | 扱う | a |", f"| {sps[0]} | 及ぶと確認できず | a |"]
        self.assertEqual(self._x(self._dsn(*both, *rest)), [("X2", sps[0])])

    def test_x1_skipped_without_crs(self):
        d = self._cr_dir("CR-2026-971", crs=None)
        r = mod.lint_file(self._write(d / "05_architecture" / "cross" / "DSN.md", "# x\n"), "DSN")["cross_scope"]
        self.assertEqual(r["issues"], [])
        self.assertEqual([s["check"] for s in r["checks_skipped"]], ["X1"])

    def test_not_applicable(self):
        self.assertEqual(mod.lint_file(self._dsn(repo="repoA"), "DSN")["cross_scope"], {"applicable": False})
        self.assertEqual(mod.lint_file(self._dsn(), "CHD")["cross_scope"], {"applicable": False})



class CrossGateTestCase(unittest.TestCase):
    CR = "CR-2026-970"

    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.cr = Path(self.tmpdir.name) / self.CR
        self.spo = self._spo("repoA")
        self._spo("repoB")

    def tearDown(self):
        self.tmpdir.cleanup()

    def _spo(self, repo, name=None):
        d = self.cr / "04_specout" / repo
        d.mkdir(parents=True, exist_ok=True)
        p = d / (name or f"SPO-{self.CR}.md")
        p.write_text("# SPO\n", encoding="utf-8")
        return p

    def _cross(self):
        return self._spo("cross", f"SPO-{self.CR}-cross.md")

    def _table(self, row):
        rows = ["| repoA | ✅ 完了 | ✅ 完了 | - |"] + ([f"| cross | — | {row} | - |"] if row is not None else [])
        return "\n".join([mod.STEP4A_TABLE_HEADING, "| リポジトリ | Discovery | Document | 完了日 |", "|---|---|---|---|", *rows, "", ""])

    def _progress(self, *rows):
        (self.cr / "progress.md").write_text("# 進捗\n\n" + "".join(self._table(r) for r in rows), encoding="utf-8")

    def _main(self, *extra, target=None, doc_type="SPO"):
        argv = ["artifact_lint.py", *(target or ["--file", str(self.spo)]), "--doc-type", doc_type, *extra]
        out, err, code, old = io.StringIO(), io.StringIO(), 0, sys.argv
        sys.argv = argv
        try:
            with redirect_stdout(out), redirect_stderr(err):
                mod.main()
        except SystemExit as e:
            code = e.code
        finally:
            sys.argv = old
        return code, json.loads(out.getvalue()) if out.getvalue() else None, err.getvalue()

    def _assert_gate(self, status, *extra, code=0, target=None):
        c, r, err = self._main(*extra, target=target)
        self.assertEqual((c, r["ok"], r["cross_gate"]["status"]), (code, code == 0, status))
        self.assertEqual("cross SPO が未作成" in err, code == 3)
        return r["cross_gate"]

    def test_missing_stops_by_default(self):
        for row in ("⏳ 未着手", "🔄 進行中", "✅ 完了"):
            with self.subTest(row=row):
                self._progress(row)
                for extra in ((), ("--cross-gate", "stop")):
                    gate = self._assert_gate("missing", *extra, code=3)
                    self.assertEqual((gate["cr"], gate["cross_row"]), (self.CR, row))

    def test_missing_warn_continues(self):
        self._progress("⏳ 未着手")
        self._assert_gate("missing", "--cross-gate", "warn")

    def test_not_checked(self):
        self._progress("⏳ 未着手")
        for kw in ({"extra": ("--cross-gate", "off")}, {"doc_type": "CRS"}, {"target": ["--files", str(self.spo)]}):
            with self.subTest(kw=kw):
                extra = kw.pop("extra", ())
                code, r, _ = self._main(*extra, **kw)
                self.assertEqual((code, r["ok"]), (0, True))
                self.assertNotIn("cross_gate", json.dumps(r))

    def test_cross_exists(self):
        self._cross()
        self._assert_gate("ok")          # 表が無い
        self._progress("✅ 完了")
        self._assert_gate("ok")

    def test_stale_never_stops(self):
        self._cross()
        for row in ("⏳ 未着手", "🔄 進行中", "⏭️ 作成なし", None):
            with self.subTest(row=row):
                self._progress(row)
                self._assert_gate("stale")
                self._assert_gate("stale", "--cross-gate", "warn")

    def test_decided_not_to_create(self):
        self._progress("⏭️ 作成なし（リポジトリ間の依存を検出せず）")
        self._assert_gate("ok")

    def test_no_table_counts_repos(self):
        self._assert_gate("missing", code=3)
        (self.cr / "progress.md").write_text("# 進捗\n", encoding="utf-8")
        self._assert_gate("missing", code=3)
        (self.cr / "04_specout" / "repoB" / f"SPO-{self.CR}.md").unlink()
        self._assert_gate("not_applicable")

    def test_not_applicable_targets(self):
        self._progress("⏳ 未着手")
        outside = Path(self.tmpdir.name) / f"SPO-{self.CR}.md"
        outside.write_text("# SPO\n", encoding="utf-8")
        for p in (self._cross(), outside, self._spo("repoA", f"SPO-{self.CR}-hypotheses.md")):
            with self.subTest(p=p):
                self._assert_gate("not_applicable", target=["--file", str(p)])

    def test_last_table_wins(self):
        self._progress("⏳ 未着手", "⏭️ 作成なし")
        self._assert_gate("ok")
        self._progress("⏭️ 作成なし", "⏳ 未着手")
        self._assert_gate("missing", code=3)

    def test_table_without_cross_row(self):
        self._progress(None)
        self.assertIsNone(self._assert_gate("missing", code=3)["cross_row"])

    def test_files_with_gate_is_usage_error(self):
        self.assertEqual(self._main("--cross-gate", "stop", target=["--files", str(self.spo)])[0], 2)


if __name__ == "__main__":
    unittest.main()
