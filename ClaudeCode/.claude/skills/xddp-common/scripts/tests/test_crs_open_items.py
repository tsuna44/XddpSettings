import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import crs_open_items as mod  # noqa: E402

HEADER = """# 変更要求仕様書

## 1. 変更概要

| 項目 | 内容 |
|------|------|
| 変更理由 | テスト用 |

## 2. 要求と仕様（USDM）

### ＜機能要求＞

"""

SAMPLE_S5 = """
## 5. 未決事項

| # | 項目 | 内容 | 対応期限 |
|---|------|------|----------|
| Q1 | {項目名} | {確認が必要な内容} | {YYYY-MM-DD} |

## 7. 変更履歴

| 版数 | 日付 | 変更者 | 変更内容 |
|------|------|--------|----------|
| 1.0 | 2026-11-29 | AI | 初版 |
"""


def ur_block(ur_status="確定", sr_status="確定", sp_status="確定", sp_status_line=True):
    sp_line = f"  - **ステータス：** {sp_status}\n" if sp_status_line else ""
    return f"""#### CR-T-UR-001 タイトル1

- **ステータス：** {ur_status}
- **理由：** 理由1

##### ＜要求グループ1＞

###### CR-T-SR-001-001 SRタイトル

- **ステータス：** {sr_status}
- **理由：** 理由

**＜仕様グループ1＞**

- **CR-T-SP-001-001.010**: 仕様1
  - **Before：** なし
  - **After：** 仕様1を行う
{sp_line}  - **懸念・検討事項：** 懸念メモ
"""


class CrsOpenItemsTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def run_list(self, text=None, path=None):
        if path is None:
            path = self.dir / "CRS-CR-T.md"
            path.write_text(text, encoding="utf-8")
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = mod.main(["list", "--crs-file", str(path)])
        data = json.loads(out.getvalue()) if out.getvalue().strip() else None
        return code, data, out.getvalue(), err.getvalue()

    def test_01_all_fixed_sample_s5(self):
        code, data, _, _ = self.run_list(HEADER + ur_block() + SAMPLE_S5)
        self.assertEqual(code, 0)
        self.assertEqual(data["open_count"], 0)
        self.assertEqual(data["section5"], [])

    def test_02_sp_open(self):
        code, data, _, _ = self.run_list(HEADER + ur_block(sp_status="❓ 未決") + SAMPLE_S5)
        self.assertEqual(code, 1)
        self.assertEqual(len(data["items"]), 1)
        item = data["items"][0]
        self.assertEqual(item["class"], "open")
        self.assertEqual(item["id"], "CR-T-SP-001-001.010")
        self.assertEqual(item["level"], "SP")
        self.assertEqual(item["kenen"], "懸念メモ")

    def test_03_sr_review(self):
        code, data, _, _ = self.run_list(HEADER + ur_block(sr_status="🔍 要検討") + SAMPLE_S5)
        self.assertEqual(code, 1)
        self.assertEqual(data["items"][0]["class"], "review")
        self.assertEqual(data["items"][0]["level"], "SR")

    def test_04_ur_concern_only(self):
        code, data, _, _ = self.run_list(HEADER + ur_block(ur_status="⚠️ 懸念あり") + SAMPLE_S5)
        self.assertEqual(code, 0)
        self.assertEqual(data["open_count"], 0)
        self.assertEqual(len(data["concerns"]), 1)
        self.assertEqual(data["concerns"][0]["id"], "CR-T-UR-001")

    def test_05_unfilled_template_status(self):
        code, data, _, _ = self.run_list(
            HEADER + ur_block(sp_status="確定 / 🔍 要検討 / ⚠️ 懸念あり / ❓ 未決") + SAMPLE_S5)
        self.assertEqual(code, 1)
        self.assertEqual(data["items"][0]["class"], "unfilled")

    def test_06_no_status_line(self):
        code, data, _, _ = self.run_list(HEADER + ur_block(sp_status_line=False) + SAMPLE_S5)
        self.assertEqual(code, 0)
        self.assertEqual(data["unset"], ["CR-T-SP-001-001.010"])

    def test_07_real_s5_row(self):
        s5 = SAMPLE_S5.replace("| Q1 | {項目名} | {確認が必要な内容} | {YYYY-MM-DD} |",
                               "| Q1 | 上限値 | 上限を100にするか200にするか | 2026-12-01 |")
        code, data, _, _ = self.run_list(HEADER + ur_block() + s5)
        self.assertEqual(code, 1)
        self.assertEqual(data["open_count"], 1)
        self.assertEqual(data["section5"],
                         [{"no": "Q1", "title": "上限値", "content": "上限を100にするか200にするか",
                           "deadline": "2026-12-01"}])

    def test_08_one_level_pattern_sp_open(self):
        block = """#### CR-T-UR-002 1階層

- **ステータス：** 確定

**＜仕様グループ＞**

- **CR-T-SP-002-001.010**: 仕様2
  - **Before：** なし
  - **After：** する
  - **ステータス：** ❓ 未決
"""
        code, data, _, _ = self.run_list(HEADER + block + SAMPLE_S5)
        self.assertEqual(code, 1)
        self.assertEqual([i["id"] for i in data["items"]], ["CR-T-SP-002-001.010"])

    def test_09_new_dev_mode_spec(self):
        block = """#### CR-T-UR-003 新規

- **ステータス：** 確定

**＜仕様グループ＞**

- **CR-T-SP-003-001.010**: 仕様3
  - **仕様：** する
  - **ステータス：** ❓ 未決
"""
        code, data, _, _ = self.run_list(HEADER + block + SAMPLE_S5)
        self.assertEqual(code, 1)
        self.assertEqual(data["open_count"], 1)

    def test_10_h4_without_ur_id_stops(self):
        block = """#### 対象外の宣言

###### CR-T-SR-009-001 対象外SR

- **ステータス：** ❓ 未決
"""
        code, _, out, err = self.run_list(HEADER + block + SAMPLE_S5)
        self.assertEqual((code, out), (2, ""))
        self.assertIn("この見出しを CR-T-UR-009 にして", err)

    def test_10b_orphan_sp_stops(self):
        code, _, out, err = self.run_list(HEADER + "- **CR-T-SP-001-001.020**: 早い\n\n" + ur_block() + SAMPLE_S5)
        self.assertEqual((code, out), (2, ""))
        self.assertIn("CR-T-SP-001-001.020", err)

    def test_11_missing_file(self):
        code, data, out, err = self.run_list(path=self.dir / "nope.md")
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("nope.md", err)

    def test_12_empty_s5_row(self):
        s5 = SAMPLE_S5.replace("| Q1 | {項目名} | {確認が必要な内容} | {YYYY-MM-DD} |",
                               "| - | なし | - | - |")
        code, data, _, _ = self.run_list(HEADER + ur_block() + s5)
        self.assertEqual(code, 0)
        self.assertEqual(data["section5"], [])

    def _s5(self, row):
        return SAMPLE_S5.replace("| Q1 | {項目名} | {確認が必要な内容} | {YYYY-MM-DD} |", row)

    def test_12b_none_sentence_row_not_counted(self):
        for title in ("（未決事項なし）", "(未決事項なし)", "特になし", "未決事項：なし", "未決事項はありません", "未決なし"):
            with self.subTest(title=title):
                row = f"| — | {title} | Q1〜Q7 はすべて決定済み（変更履歴 1.4〜1.6）。 | — |"
                code, data, _, _ = self.run_list(HEADER + ur_block() + self._s5(row))
                self.assertEqual((code, data["open_count"], data["section5"]), (0, 0, []))

    def test_12c_real_rows_still_counted(self):
        for row in ("| Q1 | なし | 番号のある行 | — |", "| — | 再送の要否 | 決まっていない | — |",
                    "| — | 通知なし | 通知しない場合の扱い | — |"):
            with self.subTest(row=row):
                code, data, _, _ = self.run_list(HEADER + ur_block() + self._s5(row))
                self.assertEqual((code, data["open_count"]), (1, 1))

    def test_13_ur_without_category(self):
        text = HEADER.replace("### ＜機能要求＞\n", "") + ur_block() + SAMPLE_S5
        code, data, out, err = self.run_list(text)
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertTrue(err)

    def test_usage_error(self):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = mod.main(["list"])
        self.assertEqual(code, 2)
        self.assertEqual(out.getvalue(), "")

    def test_order_follows_crs(self):
        code, data, _, _ = self.run_list(
            HEADER + ur_block(ur_status="🔍 要検討", sr_status="❓ 未決", sp_status="❓ 未決") + SAMPLE_S5)
        self.assertEqual(code, 1)
        self.assertEqual([i["level"] for i in data["items"]], ["UR", "SR", "SP"])
        self.assertEqual(data["open_count"], 3)


if __name__ == "__main__":
    unittest.main()
