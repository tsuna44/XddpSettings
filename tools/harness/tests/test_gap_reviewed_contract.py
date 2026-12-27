#!/usr/bin/env python3
"""test_gap_reviewed_contract.py — 追加下調べが関係なしと判断したファイルの一覧が、`assemble-spo` の出力から
document agent まで渡ることを、手順書とエージェント定義の両方で確かめる unittest（トークン0）。

片方だけを直すと、読んだファイルが SPO でまた「読んでいない」と書かれるため。
"""
import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
CC = REPO_ROOT / "ClaudeCode" / ".claude"
FINISH = CC / "skills" / "xddp-common" / "procedures" / "specout-finish.md"
AGENT = CC / "agents" / "xddp-specout-document-agent.md"


class GapReviewedContractTest(unittest.TestCase):
    def test_finish_keeps_and_passes_the_list(self):
        text = FINISH.read_text(encoding="utf-8")
        kept = re.search(r"stdout の `sections_written`.*?を保持する。", text, re.S)
        self.assertIsNotNone(kept)
        self.assertIn("`gap_reviewed_files`", kept.group(0))
        block = text[text.index("### document agent の起動と lint"):]
        self.assertRegex(block, r"(?m)^GAP_REVIEWED_FILES: \{gap_reviewed_files")

    def test_agent_declares_the_input(self):
        text = AGENT.read_text(encoding="utf-8")
        inputs = text[text.index("### Inputs (provided by the caller)"):text.index("## SPO サマリーの LLM 担当欄")]
        self.assertRegex(inputs, r"(?m)^- `GAP_REVIEWED_FILES`")


if __name__ == "__main__":
    unittest.main()
