import io
import json
import subprocess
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

    def test_note_and_ids_and_list_file(self):
        s5 = self._s5("| Q1 | 上限値 | 100か200か | 2026-12-01 |\n| — | 再送の要否 | 決まっていない | — |")
        text = HEADER + ur_block(sr_status="確定 / ❓ 未決", sp_status="❓ 未決") + s5
        _, data, _, _ = self.run_list(text)
        self.assertEqual(data["ids"], ["CR-T-SR-001-001", "CR-T-SP-001-001.010", "Q1"])
        self.assertEqual(data["note"].split("\n"), [
            "⚠️ 変更要求仕様書に未決の項目が 4 件あります（決めるのは人です）:",
            "- CR-T-SR-001-001（ステータス未記入）SRタイトル",
            "- CR-T-SP-001-001.010（❓ 未決）仕様1：懸念メモ",
            "- 未決事項 Q1：上限値 — 100か200か",
            "- 未決事項 再送の要否 — 決まっていない"])
        self.assertIsNone(data["list_file"])
        _, data, _, _ = self.run_list(HEADER + ur_block() + SAMPLE_S5)
        self.assertEqual((data["note"], data["ids"]), ("", []))


PROGRESS = """# 進捗

| # | 工程 | 担当 | 状態 | 詳細ステップ | 成果物 | 完了日 |
|---|---|---|---|---|---|---|
| 4a | スペックアウト | AI | 🔄 進行中 | - | - | - |
| 5 | 実装方式検討 | AI | ⬜ 未着手 | - | - | - |

## 備考・メモ

⚠️ 工程4a: 何かの警告

## 次に実行すべきコマンド

`/x`
"""


class WriteTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cr = Path(self.tmp.name) / "CR-T"
        self.dir = self.cr / "03_change-requirements"
        self.dir.mkdir(parents=True)
        self.crs = self.dir / "CRS-CR-T.md"
        self.out = self.dir / "open-items-CR-T.md"
        self.progress = self.cr / "progress.md"
        self.progress.write_text(PROGRESS, encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def run_main(self, module, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = module.main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def write(self, text=None):
        if text is not None:
            self.crs.write_text(text, encoding="utf-8")
        return self.run_main(mod, "write", "--cr-path", str(self.cr))

    def run_script(self, name, *argv):
        script = Path(mod.__file__).resolve().parent / name
        p = subprocess.run([sys.executable, str(script), *map(str, argv)], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(p.returncode, 0, p.stderr)
        return p.stdout

    def lines_in_progress(self):
        return [l for l in self.progress.read_text(encoding="utf-8").split("\n") if l.startswith("❓")]

    def open_crs(self, long="懸念メモ"):
        s5 = SAMPLE_S5.replace("| Q1 | {項目名} | {確認が必要な内容} | {YYYY-MM-DD} |",
                               "| Q1 | 上限値 | 100か200か | 2026-12-01 |\n| Q2 | 再送 | — | — |")
        head = HEADER.replace("## 1.", "**版数：** 1.2\n\n## 1.", 1)
        return head + ur_block(sr_status="確定 / ❓ 未決", sp_status="❓ 未決").replace("懸念メモ", long) + s5

    def test_writes_all_items_and_progress_line(self):
        long = "長い懸念" * 200
        code, out, err = self.write(self.open_crs(long))
        self.assertEqual((code, out, err), (0, f"❓ 未決の項目: 4 件。一覧: {self.out}\n", ""))
        text = self.out.read_text(encoding="utf-8")
        for part in ("# 未決の項目（CR-T）", "CRS-CR-T.md（版数 1.2）から", "`/xddp-revise CR-T req`", "全 4 件",
                     "## 要求・仕様（2 件）", "- CR-T-SR-001-001（ステータス未記入）SRタイトル\n",
                     f"- CR-T-SP-001-001.010（❓ 未決）仕様1：{long}\n", "## 5. 未決事項（2 件）",
                     "- Q1：上限値 — 100か200か（対応期限: 2026-12-01）\n", "- Q2：再送\n"):
            self.assertIn(part, text)
        self.assertEqual(self.lines_in_progress(),
                         ["❓ 未決の項目: 4 件（[一覧](03_change-requirements/open-items-CR-T.md)）。決まったら `/xddp-revise CR-T req` で反映"])
        notes = self.progress.read_text(encoding="utf-8").split("## 備考・メモ")[1].split("## 次に")[0]
        self.assertIn("❓ 未決の項目", notes)
        self.assertEqual([p.name for p in self.dir.iterdir() if p.name.startswith(".")], [])

    def test_value_with_newline_is_one_line(self):
        self.assertEqual(mod._item_line({"id": "X", "class": "open", "status": "❓ 未決", "title": "a\nb",
                                         "kenen": "c\r\n  d"}), "- X（❓ 未決）a b：c d")

    def test_one_side_empty(self):
        self.write(HEADER + ur_block(sp_status="❓ 未決") + SAMPLE_S5)
        self.assertIn("## 5. 未決事項（0 件）\n\n（なし）\n", self.out.read_text(encoding="utf-8"))

    def test_rerun_is_noop_and_count_changes_replace_the_line(self):
        self.write(self.open_crs())
        before = (self.out.stat().st_mtime_ns, self.out.read_bytes(), self.progress.stat().st_mtime_ns)
        self.write()
        self.assertEqual((self.out.stat().st_mtime_ns, self.out.read_bytes(), self.progress.stat().st_mtime_ns), before)
        self.write(HEADER + ur_block(sp_status="❓ 未決") + SAMPLE_S5)
        self.assertEqual(self.lines_in_progress(),
                         ["❓ 未決の項目: 1 件（[一覧](03_change-requirements/open-items-CR-T.md)）。決まったら `/xddp-revise CR-T req` で反映"])

    def test_zero_clears_the_line_and_the_old_list(self):
        self.write(self.open_crs())
        code, out, _ = self.write(HEADER + ur_block() + SAMPLE_S5)
        self.assertEqual((code, out), (0, "未決の項目はありません\n"))
        text = self.out.read_text(encoding="utf-8")
        self.assertIn("未決の項目はありません。", text)
        self.assertNotIn("Q1", text)
        self.assertEqual(self.lines_in_progress(), [])
        self.assertEqual(self.progress.read_text(encoding="utf-8"), PROGRESS)

    def test_progress_missing_or_without_notes(self):
        self.progress.unlink()
        code, _, err = self.write(self.open_crs())
        self.assertEqual(code, 0)
        self.assertIn("⚠️ progress.md", err)
        self.assertTrue(self.out.is_file())
        self.progress.write_text("# 進捗\n", encoding="utf-8")
        self.write()
        self.assertIn("## 備考・メモ\n\n❓ 未決の項目: 4 件", self.progress.read_text(encoding="utf-8"))

    def test_unreadable_crs_changes_nothing(self):
        self.write(self.open_crs())
        before = (self.out.read_bytes(), self.progress.read_bytes())
        code, out, err = self.write(HEADER + "- **CR-T-SP-001-001.020**: 早い\n\n" + ur_block() + SAMPLE_S5)
        self.assertEqual((code, out), (2, ""))
        self.assertTrue(err)
        self.assertEqual((self.out.read_bytes(), self.progress.read_bytes()), before)
        self.crs.unlink()
        self.assertEqual(self.write()[0], 2)

    def test_list_file_only_when_current(self):
        def list_file():
            return json.loads(self.run_main(mod, "list", "--crs-file", str(self.crs))[1])["list_file"]
        self.crs.write_text(self.open_crs(), encoding="utf-8")
        self.assertIsNone(list_file())
        self.write()
        self.assertEqual(list_file(), str(self.out))
        self.crs.write_text(self.open_crs("変えた"), encoding="utf-8")
        self.assertIsNone(list_file())

    def test_line_survives_completion_and_is_not_a_warning(self):
        self.write(self.open_crs())
        self.run_script("xddp_progress.py", "update", "--cr-path", self.cr, "--step", "4a", "--state", "✅ 完了")
        self.run_script("xddp_progress.py", "note-remove", "--cr-path", self.cr, "--step", "4a")
        self.assertEqual(len(self.lines_in_progress()), 1)
        self.assertNotIn("⚠️ 工程4a", self.progress.read_text(encoding="utf-8"))
        out = self.run_script("xddp_progress.py", "entry", "--cr-path", self.cr, "--step", "5")
        self.assertNotIn("未決の項目", out)

    def test_resumed_gate_sees_no_change(self):
        self.write(self.open_crs())
        snap = self.cr / ".gate-snapshot.json"
        self.run_script("xddp_gate_snapshot.py", "snapshot", "--root", self.cr, "--out", snap)
        self.write()
        out = self.run_script("xddp_gate_snapshot.py", "diff", "--snapshot", snap, "--only", "03_change-requirements")
        self.assertFalse(json.loads(out)["changed"])

    GUIDE = ("既存の処理に左右される未決は、今決めずに残せます。工程4 で母体を調べた後に決めて、"
             "`/xddp-revise CR-T req` で反映できます。")
    LINE = "❓ 未決の項目: 4 件（[一覧](03_change-requirements/open-items-CR-T.md)）。決まったら `/xddp-revise CR-T req` で反映"
    LINE_GUIDE = "。既存の処理に左右されるものは、今決めずに残し、工程4 で母体を調べた後に決めてよい"

    def set_progress(self, state="⬜ 未着手", mode="change", config=None):
        mode_line = f"**開発モード：** {mode}  \n\n" if mode else ""
        self.progress.write_text(mode_line + PROGRESS.replace("🔄 進行中", state), encoding="utf-8")
        cfg = self.cr.parent / "xddp.config.md"
        cfg.write_text(f"```yaml\nDEVELOPMENT_MODE: {config}\n```\n" if config else "# config\n", encoding="utf-8")

    def list_and_write(self, text=None):
        self.write(text or self.open_crs())
        code, out, _ = self.run_main(mod, "list", "--crs-file", str(self.crs))
        return code, json.loads(out)["note"], self.lines_in_progress()

    def test_guide_before_step4(self):
        for mode, config in (("change", None), ("defect", None), ("change", "new"), (None, "change"), (None, None)):
            with self.subTest(mode=mode, config=config):
                self.set_progress(mode=mode, config=config)
                code, note, lines = self.list_and_write()
                self.assertEqual((code, lines), (1, [self.LINE + self.LINE_GUIDE]))
                self.assertEqual(note.split("\n")[1], self.GUIDE)
                self.assertEqual(len(note.split("\n")), 6)

    def test_no_guide_after_step4_or_in_new_mode(self):
        cases = [dict(state=s) for s in ("✅ 完了", "🔄 進行中", "👀 レビュー待ち", "⏭️ スキップ")]
        for case in cases + [dict(mode="new"), dict(mode="new", config="change"), dict(mode=None, config="new")]:
            with self.subTest(**case):
                self.set_progress(**case)
                code, note, lines = self.list_and_write()
                self.assertEqual((code, lines), (1, [self.LINE]))
                self.assertNotIn("今決めず", note)

    def test_no_guide_without_open_items(self):
        self.set_progress()
        self.assertEqual(self.list_and_write(HEADER + ur_block() + SAMPLE_S5), (0, "", []))

    def test_no_guide_when_progress_is_unusable(self):
        broken = {"無い": None, "UTF-8 でない": b"\xff\xfe| 4a |", "表が無い": "# 進捗\n".encode(),
                  "4a の行が無い": PROGRESS.replace("| 4a |", "| 4x |").encode()}
        for name, data in broken.items():
            with self.subTest(name):
                self.progress.unlink(missing_ok=True)
                if data is not None:
                    self.progress.write_bytes(data)
                self.assertEqual(self.write(self.open_crs())[0], 0)
                code, out, _ = self.run_main(mod, "list", "--crs-file", str(self.crs))
                self.assertEqual(code, 1)
                self.assertNotIn("今決めず", json.loads(out)["note"])

    def test_guide_goes_away_after_step4_and_never_enters_the_list(self):
        self.set_progress()
        self.list_and_write()
        before = self.out.read_bytes()
        self.run_script("xddp_progress.py", "update", "--cr-path", self.cr, "--step", "4a", "--state", "🔄 進行中")
        self.assertEqual(self.list_and_write()[2], [self.LINE])
        self.assertEqual(self.out.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
