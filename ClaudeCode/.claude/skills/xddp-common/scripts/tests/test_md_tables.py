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


SP3 = "CR-T-SP-001-001.030"


class TmConflictsTest(unittest.TestCase):
    def run_(self, rows1, rows2, repos=("r1", "r2"), touched=None):
        lines = ["## 1. 対応表", "", "| SP ID | リポジトリ | 変更ファイル |", "|---|---|---|",
                 *(f"| {s} | {r} | {f} |" for s, r, f in rows1), "",
                 "## 2. 衝突", "", "| ファイルパス | 修正SP一覧 | 衝突リスク | 備考 |", "|---|---|---|---|", *rows2, "",
                 "## 3. 次"]
        got = mod.sync_tm_conflicts(lines, RX, list(repos), touched)
        at = lines.index("## 2. 衝突") + 4
        self.assertEqual(lines[-2:], ["", "## 3. 次"])
        return got, lines[at:-2]

    BOTH = [(SP1, "r1", "a.py"), (SP2, "r1", "`a.py`"), (SP1, "r2", "a.py"), (SP3, "r2", "a.py")]

    def test_same_name_in_two_repos_is_split(self):
        got, rows = self.run_(self.BOTH, [f"| a.py | {SP1}, {SP2}, {SP3} | ⚠️ 要確認 | メモ |"], touched={("r1", "a.py")})
        self.assertEqual(rows, [f"| r1: a.py | {SP1}, {SP2} | ⚠️ 要確認 | - |", f"| r2: a.py | {SP1}, {SP3} | ⚠️ 要確認 | - |"])
        self.assertEqual([(c["repo"], c["sp_ids"]) for c in got], [("r1", [SP1, SP2]), ("r2", [SP1, SP3])])

    def test_merges_repo_row_and_bare_row_and_keeps_note(self):
        rows2 = ["| x.py | 手で書いた | - | - |", f"| r1: `a.py` | {SP1} | ✅ 問題なし | 調整済み |", f"| a.py | {SP1}, {SP2} | ⚠️ 要確認 | - |"]
        _, rows = self.run_(self.BOTH[:2], rows2, touched={("r1", "a.py")})
        self.assertEqual(rows, [rows2[0], f"| r1: a.py | {SP1}, {SP2} | ✅ 問題なし | 調整済み |"])

    def test_bare_row_note_is_kept_when_only_one_repo_has_the_file(self):
        _, rows = self.run_(self.BOTH[:2], [f"| `a.py` | {SP1} | ✅ 問題なし | 調整済み |"])
        self.assertEqual(rows, [f"| r1: a.py | {SP1}, {SP2} | ✅ 問題なし | 調整済み |"])

    def test_single_repo_has_no_prefix(self):
        _, rows = self.run_(self.BOTH[:2], ["| （なし） | - | - | - |"], repos=("r1", "cross"))
        self.assertEqual(rows, [f"| a.py | {SP1}, {SP2} | ⚠️ 要確認 | - |"])

    def test_resolved_conflict_is_removed(self):
        got, rows = self.run_(self.BOTH[:1], [f"| r1: a.py | {SP1}, {SP2} | ⚠️ 要確認 | - |"], touched={("r1", "a.py")})
        self.assertEqual((got, rows), ([], ["| （なし） | - | - | - |"]))

    def test_none_row_is_kept_as_is(self):
        none = "| （なし） | 衝突なし（全SPが異なるファイルを修正） | — | — |"
        self.assertEqual(self.run_(self.BOTH[:1], [none])[1], [none])


if __name__ == "__main__":
    unittest.main()
