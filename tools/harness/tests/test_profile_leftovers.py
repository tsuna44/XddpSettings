"""CR プロファイルを定義表に移した後、スキル・エージェントにプロファイル名での分岐が残っていないことを確かめる。

スキル・エージェントはプロファイル名（full/quick）ではなく、"## Resolve Step Profile" で受け取る
工程ごとの設定値（STEP_* 等）で分岐する。語「quick」が残ってよいのは、組み込みの定義名としての例示と
xddp.config.md テンプレートの説明だけ。
"""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3] / "ClaudeCode" / ".claude"
SKILLS = ROOT / "skills"
AGENTS = ROOT / "agents"

# プロファイル名での分岐・旧い引数名・旧い状態の文字列
FORBIDDEN = [
    (re.compile(r"CR_PROFILE`?\s*[=≠]\s*`?(quick|full)"), "CR_PROFILE の名前での分岐"),
    (re.compile(r"`CR_PROFILE: (quick|full)`"), "CR_PROFILE の名前での分岐"),
    (re.compile(r"If CR_PROFILE"), "CR_PROFILE の名前での分岐"),
    (re.compile(r"QUICK_PROFILE"), "旧い引数名 QUICK_PROFILE"),
    (re.compile(r"（quick:"), "旧い状態の文字列"),
]

# 語「quick」が残ってよい行: ファイル（ROOT からの相対パス）→ 行が含む文字列のどれか
QUICK_ALLOWED = {
    "skills/xddp-common/SKILL.md": ["組み込みの `full`・`quick` と"],
    "skills/xddp-set-profile/SKILL.md": ["組み込みの full・quick か独自の定義", "組み込みの `full`・`quick`、"],
    "skills/xddp-01-init/SKILL.md": ["組み込みの full・quick か独自の定義", "組み込みの `full`・`quick`、"],
    "skills/xddp-01-init/templates/xddp.config.md": [
        "組み込みの `full`・`quick` と",
        "- `quick`: 工程2+3を統合",
        "CR_PROFILE: quick（または /xddp-01-init --profile quick）",
        "`full`・`quick` は名乗れない",
        '"name": "quick-strict-review"',
        '"base": "quick"',
        '"description": "quick だが',
        '"suggest": "quick"',
        "が `brief`（組み込みの `quick` 等）のときは",
    ],
}

STEP_VAR_RE = re.compile(
    r"\b(STEP_(MERGE_CRS|REVIEW_ROUNDS|LIGHT_REVIEW|LIGHT_DOC|SPO_DETAIL|CROSS_ONLY|REGRESSION_MAX_DISTANCE)"
    r"|MERGED_INTO_2|CRS_NEXT_DOC|STEP5_CROSS_ONLY)\b"
)


def md_files():
    for base in (SKILLS, AGENTS):
        yield from sorted(base.rglob("*.md"))


class TestProfileLeftovers(unittest.TestCase):
    def test_no_branch_on_profile_name(self):
        found = []
        for path in md_files():
            for no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                for pat, why in FORBIDDEN:
                    if pat.search(line):
                        found.append(f"{path.relative_to(ROOT)}:{no}: {why}: {line.strip()[:100]}")
        self.assertEqual(found, [], "\n".join(found))

    def test_quick_only_in_allowed_lines(self):
        found = []
        for path in md_files():
            rel = path.relative_to(ROOT).as_posix()
            allowed = QUICK_ALLOWED.get(rel, [])
            for no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if "quick" in line.lower() and not any(a in line for a in allowed):
                    found.append(f"{rel}:{no}: {line.strip()[:100]}")
        self.assertEqual(found, [], "\n".join(found))

    def test_no_constant_review_rounds_override(self):
        found = []
        for path in sorted(SKILLS.rglob("*.md")):
            for no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if "MAX_ROUNDS_OVERRIDE: `1`" in line:
                    found.append(f"{path.relative_to(ROOT)}:{no}")
        self.assertEqual(found, [], "\n".join(found))

    def test_step_variables_come_from_resolve_step_profile(self):
        missing = []
        for path in sorted(SKILLS.glob("*/SKILL.md")):
            if path.parent.name == "xddp-common":
                continue
            text = path.read_text(encoding="utf-8")
            if STEP_VAR_RE.search(text) and 'apply "## Resolve Step Profile"' not in text:
                missing.append(path.relative_to(ROOT).as_posix())
        self.assertEqual(missing, [], "STEP_* 等を使うのに ## Resolve Step Profile を呼んでいない: " + ", ".join(missing))

    def test_builtin_profiles_exist(self):
        for name in ("full", "quick"):
            self.assertTrue((SKILLS / "xddp-common" / "profiles" / f"{name}.json").is_file(), name)


if __name__ == "__main__":
    unittest.main()
