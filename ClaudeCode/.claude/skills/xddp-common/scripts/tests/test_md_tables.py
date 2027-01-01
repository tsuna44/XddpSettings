import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import md_tables as mod  # noqa: E402
from crs_dropped_refs import id_re  # noqa: E402

RX = id_re("CR-T")
SP1 = "CR-T-SP-001-001.010"
SP2 = "CR-T-SP-001-001.020"


def dsn(*rows, head="| SP ID | 扱い | インタフェース・理由 |", title="### 3.1. SP との対応"):
    return ["## 3. インタフェース設計", "", "| インタフェース | 種類 |", "|---|---|", "| a | 関数 |", "",
            title, "", "> 説明", "", head, "|---|---|---|", *rows, "", "## 4. 実装依存順序"]


class CrossScopeTest(unittest.TestCase):
    def rows(self, lines):
        return [(r["sp_id"], r["scope"], r["note"]) for r in mod.cross_scope_rows(lines, RX)]

    def test_rows(self):
        lines = dsn(f"| {SP1} | 扱う | a |", f"| `{SP2}` | `及ぶと確認できず` | 理由 |")
        self.assertEqual(self.rows(lines), [(SP1, "扱う", "a"), (SP2, "及ぶと確認できず", "理由")])
        self.assertIn(SP1, lines[mod.cross_scope_rows(lines, RX)[0]["line"]])

    def test_missing_section_table_or_column(self):
        self.assertEqual(self.rows(["## 3. インタフェース設計", "| SP ID | 扱い | インタフェース・理由 |"]), [])
        self.assertEqual(self.rows(["### 3.1. SP との対応", "", "本文", "", "## 4. x", f"| {SP1} | 扱う | a |"]), [])
        self.assertEqual(self.rows(dsn(f"| {SP1} | 扱う | a |", head="| SP ID | 扱い | 備考 |")), [])

    def test_short_row_and_row_without_id(self):
        self.assertEqual(self.rows(dsn(f"| {SP1} |", "| {CR番号}-SP-XXX-YYY.ZZZ | 扱う | a |")), [(SP1, "", "")])

    def test_scope_drops_invalid_and_conflicting(self):
        self.assertEqual(list(mod.cross_scope(dsn(f"| {SP1} | 影響なし | a |", f"| {SP2} | 扱う | b |"), RX)), [SP2])
        self.assertEqual(mod.cross_scope(dsn(f"| {SP1} | 扱う | a |", f"| {SP1} | 及ぶと確認できず | b |"), RX), {})
        same = mod.cross_scope(dsn(f"| {SP1} | 扱う | a |", f"| {SP1} | 扱う | b |"), RX)
        self.assertEqual(same[SP1]["note"], "a")

    def test_template_has_the_table(self):
        tpl = Path(__file__).resolve().parents[3] / "xddp-05-arch/templates/05_design-approach-memo-cross-template.md"
        text = tpl.read_text(encoding="utf-8").replace("{CR番号}-SP-XXX-YYY.ZZZ", SP1)
        self.assertEqual([r["sp_id"] for r in mod.cross_scope_rows(text.split("\n"), RX)], [SP1])


if __name__ == "__main__":
    unittest.main()
