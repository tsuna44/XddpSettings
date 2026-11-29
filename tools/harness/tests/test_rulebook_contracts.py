#!/usr/bin/env python3
"""test_rulebook_contracts.py — rulebook の書く側（工程2 Step B3・close Step C3.5）が書く見出しが、
テンプレートにあることを確かめる unittest（トークン0）。

B3 の候補の表（共通の見出し・repo 別の見出し）と、knowledge agent の宛先の表（repo 別）・cross の規則に
書いた `## N. …` が、それぞれの種類のテンプレートの `## ` 見出しと一致すること。
"""
import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
CC = REPO_ROOT / "ClaudeCode" / ".claude"
TEMPLATES = CC / "skills" / "xddp-common" / "templates"
ANALYSIS = CC / "skills" / "xddp-02-analysis" / "SKILL.md"
KNOWLEDGE = CC / "agents" / "xddp-close-knowledge-agent.md"

HEADING_REF = re.compile(r"`## ([^`]+)`")


def _template_headings(name: str) -> set:
    text = (TEMPLATES / name).read_text(encoding="utf-8")
    return {line[3:].strip() for line in text.splitlines() if line.startswith("## ")}


def _section(text: str, start: str, end_re: str) -> str:
    i = text.index(start)
    m = re.compile(end_re, re.M).search(text, i + len(start))
    return text[i:m.start() if m else len(text)]


def _table_column(block: str, header_name: str) -> list:
    rows = [ln for ln in block.splitlines() if ln.lstrip().startswith("|")]
    header = [c.strip() for c in rows[0].strip().strip("|").split("|")]
    idx = header.index(header_name)
    out = []
    for row in rows[2:]:
        cells = [c.strip() for c in row.strip().strip("|").split("|")]
        if len(cells) > idx:
            out.append(cells[idx])
    return out


SHARED = _template_headings("project-rulebook-template.md")
REPO = _template_headings("project-rulebook-repo-template.md")
CROSS = _template_headings("project-rulebook-cross-template.md")


class TestStepB3Targets(unittest.TestCase):
    def setUp(self):
        self.block = _section(ANALYSIS.read_text(encoding="utf-8"), "## Step B3:", r"^## Step C")

    def _refs(self, column: str) -> list:
        refs = []
        for cell in _table_column(self.block, column):
            refs.extend(HEADING_REF.findall(cell))
        return refs

    def test_shared_column_headings_exist(self):
        refs = self._refs("共通の見出し")
        self.assertTrue(refs)
        for h in refs:
            self.assertIn(h, SHARED, h)

    def test_repo_column_headings_exist(self):
        refs = self._refs("repo 別の見出し")
        self.assertTrue(refs)
        for h in refs:
            self.assertIn(h, REPO, h)


class TestKnowledgeAgentTargets(unittest.TestCase):
    def setUp(self):
        self.block = _section(KNOWLEDGE.read_text(encoding="utf-8"), "### Step C3.5:", r"^### Step C3\.6")

    def test_repo_column_headings_exist(self):
        refs = []
        for cell in _table_column(self.block, "repo 別（`project-rulebook-{repo}.md`）"):
            refs.extend(HEADING_REF.findall(cell))
        self.assertTrue(refs)
        for h in refs:
            self.assertIn(h, REPO, h)

    def test_cross_rule_headings_exist(self):
        rule = _section(self.block, "**cross の規則:**", r"^\*\*テーマの照合")
        refs = HEADING_REF.findall(rule)
        self.assertTrue(refs)
        for h in refs:
            self.assertIn(h, CROSS, h)


if __name__ == "__main__":
    unittest.main()
