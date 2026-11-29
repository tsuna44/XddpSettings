#!/usr/bin/env python3
"""test_hypotheses_check_contract.py — 影響仮説の確認の候補の作成と変わる事実の抜き出しの呼び出しが、
共通プロシージャ "## Hypotheses Check"（`xddp-common/procedures/hypotheses-check.md`）の1か所にだけあることを
確かめる unittest（トークン0）。

Step A-Prelim と Specout Finish がそれぞれ書くと、片方だけ直して引数が食い違うおそれがあるため。
呼び出しの行は、スクリプトのパスを `scripts/` 付きで書いた行とする（説明の文は対象外）。
`--stage specout` を付けない工程6 の `specout_fieldtrace.py candidates` は対象外。
"""
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
CC = REPO_ROOT / "ClaudeCode" / ".claude"
OWNER = CC / "skills" / "xddp-common" / "procedures" / "hypotheses-check.md"


def _is_candidates_call(line: str) -> bool:
    return "scripts/specout_fieldtrace.py candidates" in line and "--stage specout" in line


def _is_elements_call(line: str) -> bool:
    return "scripts/impact_hypotheses.py elements" in line


def _files_with(pred) -> set:
    found = set()
    for base in (CC / "skills", CC / "agents"):
        for p in base.rglob("*.md"):
            if any(pred(ln) for ln in p.read_text(encoding="utf-8").splitlines()):
                found.add(p)
    return found


class HypothesesCheckContractTest(unittest.TestCase):
    def test_candidates_call_only_in_hypotheses_check(self):
        self.assertEqual(_files_with(_is_candidates_call), {OWNER})

    def test_elements_call_only_in_hypotheses_check(self):
        self.assertEqual(_files_with(_is_elements_call), {OWNER})


if __name__ == "__main__":
    unittest.main()
