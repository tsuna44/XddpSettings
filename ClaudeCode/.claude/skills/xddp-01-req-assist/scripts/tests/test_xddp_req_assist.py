import io
import json
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import xddp_req_assist as mod  # noqa: E402

REAL_KINDS = mod.KINDS_DIR
DEFECT = json.loads((REAL_KINDS / "defect.json").read_text(encoding="utf-8"))

REQ_OK = """# 要求書

**文書番号：** CR-1

---

## 4. テスト要求

### 4.1 単体テスト

> 記入ガイド {これは見ない}

### 4.2 結合テスト

#### 対策の確認（再現テスト環境）

| 項目 | 内容 |
|---|---|
| 確認環境 | 検証機A |
| 確認する人 | 人 |
| 合否基準 | （未決） |

> 引用の中の {プレースホルダー} は見ない

## 5. 既知の影響部位（任意）

{ここは検査の対象外}
"""


def run(argv):
    """(exit_code, json)。"""
    args = mod.build_parser().parse_args(argv)
    buf = io.StringIO()
    code = 0
    with redirect_stdout(buf):
        try:
            args.func(args)
        except SystemExit as e:
            code = e.code or 0
    return code, json.loads(buf.getvalue())


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.ws = self.root / "ws"
        self.ws.mkdir()
        self.cr = self.ws / "xddp" / "CR-1"
        (self.cr / "01_requirements" / "req-assist").mkdir(parents=True)
        self.kinds = self.root / "kinds"
        shutil.copytree(REAL_KINDS, self.kinds)
        self._patch = mock.patch.object(mod, "KINDS_DIR", self.kinds)
        self._patch.start()

    def tearDown(self):
        self._patch.stop()
        self._tmp.cleanup()

    def set_mode(self, mode):
        (self.cr / "progress.md").write_text(
            f"**CR番号：** CR-1  \n**開発モード：** {mode}  \n", encoding="utf-8")

    def write_kind(self, name, doc):
        (self.kinds / f"{name}.json").write_text(
            doc if isinstance(doc, str) else json.dumps(doc, ensure_ascii=False), encoding="utf-8")

    def cr_args(self, sub):
        return [sub, "--workspace-root", str(self.ws), "--cr-path", str(self.cr)]


class TestBuiltin(Base):
    def test_builtin_definitions_validate(self):
        self._patch.stop()
        try:
            code, out = run(["validate"])
        finally:
            self._patch.start()
        self.assertEqual(code, 0, out)
        self.assertTrue(out["ok"])
        self.assertEqual([k["name"] for k in out["kinds"]], ["defect"])

    def test_resolve_modes(self):
        for m in ("change", "new"):
            code, out = run(["resolve", "--mode", m])
            self.assertEqual((code, out["kind"]), (0, None), m)
        code, out = run(["resolve", "--mode", "defect", "--cr", "CR-1"])
        self.assertEqual(code, 0)
        kind = out["kind"]
        self.assertEqual(kind["input"]["file"], "DEF-CR-1.md")
        self.assertEqual(kind["report"]["file"], "RCA-CR-1.md")
        self.assertTrue(Path(kind["input"]["template"]).is_absolute())
        self.assertTrue(Path(kind["report"]["template"]).is_file())

    def test_resolve_unknown_mode_fails(self):
        code, _ = run(["resolve", "--mode", "port"])
        self.assertEqual(code, 1)


class TestBrokenDefinitions(Base):
    def test_other_broken_definition_only_warns(self):
        self.write_kind("broken", "{not json")
        code, out = run(["resolve", "--mode", "change"])
        self.assertEqual((code, out["kind"]), (0, None))
        self.assertTrue(out["warnings"])
        code, out = run(["resolve", "--mode", "defect"])
        self.assertEqual(code, 0)
        self.assertIsNotNone(out["kind"])

    def test_broken_matching_definition_fails(self):
        doc = dict(DEFECT)
        doc["unknown_key"] = 1
        self.write_kind("defect", doc)
        code, out = run(["resolve", "--mode", "defect"])
        self.assertEqual(code, 1)
        self.assertTrue(out["errors"])
        code, out = run(["resolve", "--mode", "change"])
        self.assertEqual(code, 0)
        self.assertTrue(out["warnings"])

    def test_duplicate_mode_fails(self):
        doc = dict(DEFECT)
        doc["name"] = "defect2"
        self.write_kind("defect2", doc)
        code, out = run(["resolve", "--mode", "defect"])
        self.assertEqual(code, 1)
        code, out = run(["validate"])
        self.assertEqual(code, 1)
        self.assertTrue(any("2つ以上" in e for e in out["errors"]))

    def test_validate_stop_item_must_be_in_report_template(self):
        doc = json.loads(json.dumps(DEFECT))
        doc["stop_decision"]["item"] = "存在しない項目"
        self.write_kind("defect", doc)
        code, out = run(["validate"])
        self.assertEqual(code, 1)
        self.assertTrue(any("stop_decision" in e for k in out["kinds"] for e in k["errors"]))

    def test_validate_agent_contract(self):
        agents = self.root / "agents"
        agents.mkdir()
        (agents / "xddp-req-assist-defect-agent.md").write_text(
            "### Inputs (provided by the caller)\n- `MODE`: x\n", encoding="utf-8")
        shutil.copy(mod.AGENTS_DIR / f"{mod.DRAFT_AGENT}.md", agents)
        with mock.patch.object(mod, "AGENTS_DIR", agents):
            code, out = run(["validate"])
        self.assertEqual(code, 1)
        errs = [e for k in out["kinds"] for e in k["errors"]]
        self.assertTrue(any("`REPORT_FILE`" in e for e in errs), errs)


class TestCrCommands(Base):
    def test_info_without_kind(self):
        self.set_mode("change")
        code, out = run(self.cr_args("info"))
        self.assertEqual((code, out["KIND"], out["DEVELOPMENT_MODE"]), (0, None, "change"))

    def test_info_with_kind_and_reference_docs(self):
        self.set_mode("defect")
        assist = self.cr / "01_requirements" / "req-assist"
        for name in ("DEF-CR-1.md", "RCA-CR-1.md", "ticket.md", ".hidden"):
            (assist / name).write_text("x", encoding="utf-8")
        (assist / "rca").mkdir()
        code, out = run(self.cr_args("info"))
        self.assertEqual(code, 0, out)
        self.assertEqual(out["KIND"], "defect")
        self.assertEqual(out["ASSIST_AGENT"], "xddp-req-assist-defect-agent")
        self.assertEqual(out["DOCUMENT_TYPE"], "RCA")
        self.assertEqual(out["REFERENCE_DOCS"], [str(assist / "ticket.md")])
        self.assertEqual(out["REVIEW_OUTPUT_FILE"], str(assist / "review" / "rca-review.md"))
        self.assertEqual(out["REQ_FILE"], str(self.cr / "01_requirements" / "REQ-CR-1.md"))
        self.assertEqual(out["STOP_DECISION"], {"item": "直すかどうか", "stop_answer": "直さない"})

    def test_check_input(self):
        self.set_mode("defect")
        code, out = run(self.cr_args("check-input"))
        self.assertEqual((code, out["exists"]), (0, False))
        tpl = (mod.SKILL_DIR / DEFECT["input"]["template"]).read_text(encoding="utf-8")
        inp = self.cr / "01_requirements" / "req-assist" / "DEF-CR-1.md"
        inp.write_text(tpl, encoding="utf-8")
        code, out = run(self.cr_args("check-input"))
        self.assertEqual(code, 0)
        self.assertTrue(out["exists"])
        self.assertIn("1. 不具合の概要", out["unfilled_sections"])
        self.assertNotIn("8. 既知の疑わしい箇所（任意）", out["unfilled_sections"])
        self.assertNotIn("9. 変更履歴", out["unfilled_sections"])

    def test_check_input_without_kind_fails(self):
        self.set_mode("change")
        code, out = run(self.cr_args("check-input"))
        self.assertEqual(code, 1)
        self.assertTrue(out["errors"])

    def req(self, text):
        (self.cr / "01_requirements" / "REQ-CR-1.md").write_text(text, encoding="utf-8")

    def test_check_draft_ok(self):
        self.set_mode("defect")
        self.req(REQ_OK)
        code, out = run(self.cr_args("check-draft"))
        self.assertEqual(code, 0, out)
        self.assertTrue(out["ok"])

    def test_check_draft_missing_heading(self):
        self.set_mode("defect")
        self.req(REQ_OK.replace("#### 対策の確認（再現テスト環境）", "#### 別の見出し"))
        code, out = run(self.cr_args("check-draft"))
        self.assertEqual(code, 1)
        self.assertEqual(len(out["missing"]), 1)
        self.assertEqual(out["errors"], [])

    def test_check_draft_heading_outside_section(self):
        self.set_mode("defect")
        text = REQ_OK.replace("#### 対策の確認（再現テスト環境）\n", "") + "\n### 対策の確認（再現テスト環境）\n"
        self.req(text)
        code, out = run(self.cr_args("check-draft"))
        self.assertEqual(code, 1)

    def test_check_draft_placeholder(self):
        self.set_mode("defect")
        self.req(REQ_OK.replace("| 確認環境 | 検証機A |", "| 確認環境 | {環境} |"))
        code, out = run(self.cr_args("check-draft"))
        self.assertEqual(code, 1)
        self.assertEqual([p["text"] for p in out["placeholders"]], ["{環境}"])

    def test_check_draft_without_req_fails(self):
        self.set_mode("defect")
        code, out = run(self.cr_args("check-draft"))
        self.assertEqual(code, 1)
        self.assertTrue(out["errors"])


if __name__ == "__main__":
    unittest.main()
