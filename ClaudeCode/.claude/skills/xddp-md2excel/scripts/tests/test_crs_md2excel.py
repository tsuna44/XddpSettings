import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

try:
    import openpyxl
except ImportError:
    openpyxl = None

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

if openpyxl is not None:
    import crs_md2excel as mod  # noqa: E402
    from crs_md2excel import build_excel_from_md, parse_crs_md  # noqa: E402

UR_BLOCK_START = "【ユーザ要求】"  # add_ur_row()が全UR行セットの
                                    # 1行目・列Aに出力する固定ラベル。行ブロックの境界マーカーとして使う。

CRS_TEXT_NORMAL = """# 変更要求仕様書

## 2. 要求と仕様（USDM）

### ＜機能要求＞

#### CR-2026-970-UR-001 通常のUR

##### ＜要求グループ＞

###### CR-2026-970-SR-001-001 通常のSR

**＜仕様グループ＞**

- **CR-2026-970-SP-001-001.001**: 通常のSP

## 3. トレーサビリティマトリクス（TM）
"""

CRS_TEXT_ORPHAN_SR = """# 変更要求仕様書

## 2. 要求と仕様（USDM）

### ＜機能要求＞

#### CR-2026-970-UR-001 通常のUR

##### ＜要求グループ＞

###### CR-2026-970-SR-001-001 通常のSR

**＜仕様グループ＞**

- **CR-2026-970-SP-001-001.001**: 通常のSP

#### 本CRの対象範囲を限定する（形式的なURを持たないスコープ宣言）

###### CR-2026-970-SR-999-001 スコープ除外の宣言（親URなし）

## 3. トレーサビリティマトリクス（TM）
"""


CRS_TEXT_WITH_REASON = """# 変更要求仕様書

## 2. 要求と仕様（USDM）

### ＜機能要求＞

#### CR-2026-970-UR-001 通常のUR

##### ＜要求グループ＞

###### CR-2026-970-SR-001-001 通常のSR

**＜仕様グループ＞**

- **CR-2026-970-SP-001-001.001**: 通常のSP
  - **Before：** 旧処理をする
  - **After：** 新処理をする
  - **理由：** 保守性向上のため
  - **備考：** 制約なし

## 3. トレーサビリティマトリクス（TM）
"""


CRS_TEXT_WITH_SPEC_ONLY = """# 変更要求仕様書

## 2. 要求と仕様（USDM）

### ＜機能要求＞

#### CR-2026-970-UR-001 新規開発のUR

##### ＜要求グループ＞

###### CR-2026-970-SR-001-001 新規開発のSR

**＜仕様グループ＞**

- **CR-2026-970-SP-001-001.001**: 新規SP
  - **仕様：** 新しい処理を実装する
  - **備考：** 制約なし

## 3. トレーサビリティマトリクス（TM）
"""


CRS_TEXT_WITH_REQ_GROUP_AXIS = """# 変更要求仕様書

## 2. 要求と仕様（USDM）

### ＜機能要求＞

#### CR-2026-970-UR-001 通常のUR

##### ＜画面別＞

- **分割軸：** 画面

###### CR-2026-970-SR-001-001 通常のSR

**＜仕様グループ＞**

- **CR-2026-970-SP-001-001.001**: 通常のSP

## 3. トレーサビリティマトリクス（TM）
"""


CRS_TEXT_WITH_SPEC_GROUPS = """# 変更要求仕様書

## 2. 要求と仕様（USDM）

### ＜機能要求＞

#### CR-2026-970-UR-001 通常のUR

##### ＜要求グループ＞

###### CR-2026-970-SR-001-001 通常のSR

**＜仕様グループA＞**

- **CR-2026-970-SP-001-001.001**: SP1

**＜仕様グループB＞**

- **CR-2026-970-SP-001-001.002**: SP2

## 3. トレーサビリティマトリクス（TM）
"""


CRS_TEXT_WITH_KENEN = """# 変更要求仕様書

## 2. 要求と仕様（USDM）

### ＜機能要求＞

#### CR-2026-970-UR-001 懸念ありのUR

- **懸念・検討事項：** UR懸念事項

##### ＜要求グループ＞

###### CR-2026-970-SR-001-001 懸念ありのSR

- **懸念・検討事項：** SR懸念事項

**＜仕様グループ＞**

- **CR-2026-970-SP-001-001.001**: 通常のSP

## 3. トレーサビリティマトリクス（TM）
"""


CRS_TEXT_ONE_LAYER = """# 変更要求仕様書

## 2. 要求と仕様（USDM）

### ＜機能要求＞

#### CR-2026-970-UR-001 1階層パターンのUR

**＜仕様グループ＞**

- **CR-2026-970-SP-001-001.001**: 1階層パターンのSP

## 3. トレーサビリティマトリクス（TM）
"""


@unittest.skipIf(openpyxl is None, "openpyxl not installed")
class CrsMd2ExcelTestCase(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.root = Path(self.tmpdir.name)

    def tearDown(self):
        self.tmpdir.cleanup()

    def _build(self, text):
        md_path = self.root / "CRS-TEST.md"
        md_path.write_text(text, encoding="utf-8")
        out_path = self.root / "out.xlsx"
        build_excel_from_md(str(md_path), str(out_path))
        wb = openpyxl.load_workbook(out_path)
        return wb.active

    def test_normal_ur_sr_sp_hierarchy_is_parsed(self):
        md_path = self.root / "CRS-TEST.md"
        md_path.write_text(CRS_TEXT_NORMAL, encoding="utf-8")
        data = parse_crs_md(str(md_path))
        self.assertEqual(len(data["urs"]), 1)
        ur = data["urs"][0]
        self.assertEqual(ur.ur_id, "CR-2026-970-UR-001")
        self.assertEqual(len(ur.sr_list), 1)
        sr = ur.sr_list[0]
        self.assertEqual(sr.sr_id, "CR-2026-970-SR-001-001")
        self.assertEqual(len(sr.sp_list), 1)
        self.assertEqual(sr.sp_list[0].sp_id, "CR-2026-970-SP-001-001.001")

    def test_requirement_group_h5_does_not_create_ghost_ur(self):
        # 新体系では要求グループが H5（##### ＜…＞）。旧 h5 フォールバックが残っていると
        # 要求グループ見出しを幽霊 UR 行として Excel に出力する回帰（#10）を検出する。
        md_path = self.root / "CRS-TEST.md"
        md_path.write_text(CRS_TEXT_NORMAL, encoding="utf-8")  # 要求グループ ＜要求グループ＞ を含む
        data = parse_crs_md(str(md_path))
        self.assertEqual(len(data["urs"]), 1)
        self.assertEqual(data["urs"][0].ur_id, "CR-2026-970-UR-001")
        # 要求グループ名が UR タイトルとして混入していないこと
        self.assertNotIn("要求グループ", data["urs"][0].title)

    def test_h4_without_ur_id_stops_and_keeps_previous_file(self):
        md_path, out_path = self.root / "CRS-TEST.md", self.root / "out.xlsx"
        md_path.write_text(CRS_TEXT_ORPHAN_SR, encoding="utf-8")
        out_path.write_bytes(b"previous")
        script = Path(__file__).resolve().parent.parent / "crs_md2excel.py"
        r = subprocess.run([sys.executable, str(script), str(md_path), str(out_path)],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 1)
        self.assertIn("CR-2026-970-UR-999", r.stderr)
        self.assertNotIn("Traceback", r.stderr)
        self.assertEqual(out_path.read_bytes(), b"previous")

    def test_sp_reason_is_parsed(self):
        md_path = self.root / "CRS-TEST.md"
        md_path.write_text(CRS_TEXT_WITH_REASON, encoding="utf-8")
        data = parse_crs_md(str(md_path))
        sp = data["urs"][0].sr_list[0].sp_list[0]
        self.assertEqual(sp.reason, "保守性向上のため")
        self.assertEqual(sp.biko, "制約なし")

    def test_sp_reason_row_between_after_and_biko(self):
        ws = self._build(CRS_TEXT_WITH_REASON)
        # D列（■ ラベル）の出現順を収集
        d_labels = [ws.cell(r, 4).value for r in range(1, ws.max_row + 1)]
        after_idx = d_labels.index("■ After")
        reason_idx = d_labels.index("■ 理由")
        biko_idx = d_labels.index("■ 備考")
        self.assertLess(after_idx, reason_idx)
        self.assertLess(reason_idx, biko_idx)
        # 理由行のE列に本文が出力されていること
        reason_row = reason_idx + 1  # d_labels は0始まり・行番号は1始まり
        self.assertEqual(ws.cell(reason_row, 5).value, "保守性向上のため")

    def test_sp_spec_only_is_parsed(self):
        md_path = self.root / "CRS-TEST.md"
        md_path.write_text(CRS_TEXT_WITH_SPEC_ONLY, encoding="utf-8")
        data = parse_crs_md(str(md_path))
        sp = data["urs"][0].sr_list[0].sp_list[0]
        self.assertEqual(sp.spec, "新しい処理を実装する")
        self.assertEqual(sp.before, "")
        self.assertEqual(sp.after, "")

    def test_sp_spec_only_outputs_single_spec_row(self):
        ws = self._build(CRS_TEXT_WITH_SPEC_ONLY)
        d_labels = [ws.cell(r, 4).value for r in range(1, ws.max_row + 1)]
        # Before/After 行は出力されず、仕様行のみが出力される
        self.assertNotIn("■ Before", d_labels)
        self.assertNotIn("■ After", d_labels)
        spec_idx = d_labels.index("■ 仕様")
        spec_row = spec_idx + 1
        self.assertEqual(ws.cell(spec_row, 5).value, "新しい処理を実装する")
        # 備考行も引き続き出力される
        biko_idx = d_labels.index("■ 備考")
        self.assertLess(spec_idx, biko_idx)

    def test_category_and_req_group_axis_appear_in_excel(self):
        ws = self._build(CRS_TEXT_WITH_REQ_GROUP_AXIS)
        col_a = [ws.cell(r, 1).value for r in range(1, ws.max_row + 1)]
        col_b = [ws.cell(r, 2).value for r in range(1, ws.max_row + 1)]
        cat_row = col_a.index("【カテゴリ】")
        self.assertEqual(col_b[cat_row], "機能要求")

        req_group_row = next(r for r in range(1, ws.max_row + 1) if ws.cell(r, 2).value == "【要求グループ】")
        self.assertEqual(ws.cell(req_group_row, 3).value, "画面別")
        self.assertEqual(ws.cell(req_group_row, 4).value, "分割軸: 画面")

        ur_row = next(r for r in range(1, ws.max_row + 1) if ws.cell(r, 1).value == UR_BLOCK_START)
        self.assertLess(cat_row + 1, ur_row)
        self.assertLess(ur_row, req_group_row)

    def test_spec_group_banner_appears_before_grouped_sps(self):
        ws = self._build(CRS_TEXT_WITH_SPEC_GROUPS)
        rows_with_a = [r for r in range(1, ws.max_row + 1) if ws.cell(r, 4).value == "仕様グループA"]
        rows_with_b = [r for r in range(1, ws.max_row + 1) if ws.cell(r, 4).value == "仕様グループB"]
        self.assertEqual(len(rows_with_a), 1)
        self.assertEqual(len(rows_with_b), 1)

        sp_title_rows = [r for r in range(1, ws.max_row + 1) if ws.cell(r, 3).value in ("SP1", "SP2")]
        self.assertEqual(len(sp_title_rows), 2)
        self.assertLess(rows_with_a[0], sp_title_rows[0])
        self.assertLess(sp_title_rows[0], rows_with_b[0])
        self.assertLess(rows_with_b[0], sp_title_rows[1])

    def test_ur_and_sr_concern_is_output(self):
        ws = self._build(CRS_TEXT_WITH_KENEN)
        col_values = [
            (ws.cell(r, 2).value, ws.cell(r, 3).value)
            for r in range(1, ws.max_row + 1)
        ]
        self.assertIn(("懸念・検討事項", "UR懸念事項"), col_values)

        col_values_sr = [
            (ws.cell(r, 3).value, ws.cell(r, 4).value)
            for r in range(1, ws.max_row + 1)
        ]
        self.assertIn(("懸念・検討事項", "SR懸念事項"), col_values_sr)

    def test_one_layer_pattern_sp_is_not_dropped(self):
        ws = self._build(CRS_TEXT_ONE_LAYER)
        sp_id_cells = [ws.cell(r, 3).value for r in range(1, ws.max_row + 1)]
        self.assertIn("CR-2026-970-SP-001-001.001", sp_id_cells)
        # SR ブロックが存在しないこと（1階層パターンなので【システム要求】行は出ない）
        block_labels = [ws.cell(r, 1).value for r in range(1, ws.max_row + 1)]
        self.assertNotIn("【システム要求】", block_labels)

    # ── 見た目 ──

    def _merged(self, ws):
        return {str(m) for m in ws.merged_cells.ranges}

    def _find(self, ws, col, value):
        return next(r for r in range(1, ws.max_row + 1) if ws.cell(r, col).value == value)

    def test_ur_and_sr_rows_are_merged(self):
        for text, rows in ((CRS_TEXT_NORMAL, 3), (CRS_TEXT_WITH_KENEN, 4)):   # 懸念の無い UR・SR と、ある UR・SR
            with self.subTest(rows=rows):
                ws = self._build(text)
                ur, sr = self._find(ws, 1, "【ユーザ要求】"), self._find(ws, 1, "【システム要求】")
                expected = {f"C{ur + i}:E{ur + i}" for i in range(rows)} | {f"D{sr + i}:E{sr + i}" for i in range(rows)}
                self.assertEqual(self._merged(ws), expected)
                self.assertTrue(ws.cell(ur, 3).value)
                self.assertTrue(ws.cell(sr, 4).value)

    def test_line_count(self):
        self.assertEqual(mod._line_count("a" * 10, 11), 1)
        self.assertEqual(mod._line_count("a" * 11, 11), 2)
        self.assertEqual(mod._line_count("あ" * 6, 11), 2)
        self.assertEqual(mod._line_count("a\n\nb", 11), 3)

    def test_height_grows_with_text_and_keeps_minimum(self):
        long = CRS_TEXT_WITH_REASON.replace("旧処理をする", "旧" * 180).replace("通常のSP", "題" * 40)
        ws = self._build(long)
        before, after = self._find(ws, 4, "■ Before"), self._find(ws, 4, "■ After")
        self.assertEqual(ws.row_dimensions[before].height, 150)   # 360 / 36.5 → 10行
        self.assertEqual(ws.row_dimensions[after].height, 45)     # 今までの固定値が最小値
        self.assertEqual(ws.row_dimensions[before - 1].height, 45)  # SP のタイトル。80 / 31 → 3行
        self.assertTrue(ws.cell(before - 1, 3).alignment.wrap_text)

    def test_merged_width_is_used_for_height(self):
        ws = self._build(CRS_TEXT_NORMAL.replace("通常のUR", "通常のUR\n\n- **理由：** " + "理" * 100))
        self.assertEqual(ws.row_dimensions[self._find(ws, 2, "理由")].height, 30)   # 200 / 116.5 → 2行

    def test_history_sheet_height(self):
        wb = openpyxl.Workbook()
        mod.add_history_sheet(wb, [("1.0", "2026-01-01", "AI", "変" * 200)])
        self.assertEqual(mod._fit_sheet(wb["変更履歴"]), [])
        self.assertEqual(wb["変更履歴"].row_dimensions[2].height, 105)   # 400 / 64 → 7行

    def test_too_long_rows_are_capped_and_reported(self):
        for target in ("旧処理をする", "通常のSP"):
            with self.subTest(target=target):
                out = self._generate(CRS_TEXT_WITH_REASON.replace(target, "長" * 1200))
                self.assertIn("⚠️ 高さの上限を超えて文が切れる行: CR-2026-970-SP-001-001.001\n", out)
                ws = openpyxl.load_workbook(self.out).active
                self.assertEqual(max(d.height for d in ws.row_dimensions.values()), 409)

    def test_too_long_row_without_id_is_reported_by_row(self):
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "変更要求仕様書"
        mod.set_column_widths(ws)
        mod.add_sp_rows(ws, 1, "CR-1-SP-001-001.001", "t", "b", "a")
        mod.add_pending_section(ws, 4, [(1, "項目", "長" * 1200, "")])
        self.assertEqual(mod._row_labels(ws, mod._fit_sheet(ws)), ["変更要求仕様書 5行目"])

    # ── 人が直した Excel の照合と退避 ──

    @property
    def md(self):
        return self.root / "CRS-X.md"

    @property
    def out(self):
        return self.root / "CRS-X.xlsx"

    def _generate(self, text=CRS_TEXT_NORMAL):
        self.md.write_text(text, encoding="utf-8")
        buf = io.StringIO()
        with redirect_stdout(buf):
            mod.main([str(self.md), str(self.out)])
        return buf.getvalue()

    def _json(self, option):
        buf = io.StringIO()
        with redirect_stdout(buf):
            mod.main([option, str(self.out), "--crs", str(self.md)])
        return json.loads(buf.getvalue())

    def _backups(self):
        return sorted((self.root / "work" / "crs-excel-edits").glob("*"))

    def _edit(self, change):
        wb = openpyxl.load_workbook(self.out)
        change(wb)
        wb.save(self.out)

    def test_value_and_comment_edits_are_backed_up(self):
        def value(wb): wb.active["C3"] = "人が直した"
        def comment(wb): wb.active["C3"].comment = openpyxl.comments.Comment("指摘", "人")
        for i, change in enumerate((value, comment), 1):
            with self.subTest(change=change.__name__):
                self._generate()
                self._edit(change)
                edited = self.out.read_bytes()
                self.assertTrue(self._json("--check-edits")["edited"])
                self.assertEqual(len(self._backups()), i - 1)   # 調べるだけでは書かない
                out = self._generate()
                self.assertIn("⚠️ 直された Excel を退避しました: ", out)
                self.assertEqual(len(self._backups()), i)
                self.assertIn(edited, [b.read_bytes() for b in self._backups()])
                self.assertFalse(self._json("--check-edits")["edited"])

    def test_resave_and_format_change_are_not_edits(self):
        self._generate()
        def restyle(wb):
            wb.active.column_dimensions["C"].width = 60
            wb.active = wb.worksheets[-1]
        self._edit(restyle)
        self.assertEqual(self._json("--check-edits"), {"exists": True, "edited": False, "crs_changed": False})
        self._generate(CRS_TEXT_WITH_REASON)
        self.assertEqual(self._backups(), [])

    def test_missing_or_broken_record_is_treated_as_edited(self):
        state = self.root / "work" / "crs-excel-state.json"
        for i, breaker in enumerate((state.unlink, lambda: state.write_text("{", encoding="utf-8"),
                                     lambda: state.write_text("[]", encoding="utf-8"),
                                     lambda: self.out.write_bytes(b"broken")), 1):
            with self.subTest(i=i):
                self._generate()
                breaker()
                self.assertTrue(self._json("--check-edits")["edited"])
                self._generate()
                self.assertEqual(len(self._backups()), i)

    def test_same_content_is_not_rewritten(self):
        self.assertTrue(self._generate().startswith("Generated: "))
        before = self.out.read_bytes()
        # Excel に出ない章だけが変わっても書き換えず、CRS の記録だけを直す
        out = self._generate(CRS_TEXT_NORMAL + "\n本文の追記\n")
        self.assertTrue(out.startswith("Unchanged: "), out)
        self.assertRegex(out, r"\(rows: \d+\)")
        self.assertEqual(self.out.read_bytes(), before)
        self.assertFalse(self._json("--check-edits")["crs_changed"])

    def test_format_version_change_rewrites_without_backup(self):
        self._generate()
        with mock.patch.object(mod, "FORMAT_VERSION", mod.FORMAT_VERSION + 1):
            self.assertTrue(self._generate().startswith("Generated: "))
        self.assertEqual(self._backups(), [])

    def test_backup_failure_does_not_overwrite(self):
        self._generate()
        self._edit(lambda wb: wb.active.__setitem__("C3", "人が直した"))
        edited = self.out.read_bytes()
        with mock.patch.object(mod.shutil, "copy2", side_effect=PermissionError("denied")):
            with self.assertRaises(SystemExit) as cm:
                self._generate(CRS_TEXT_WITH_REASON)
        self.assertIn("denied", str(cm.exception.code))
        self.assertEqual(self.out.read_bytes(), edited)
        self.assertEqual(list((self.root / "work").glob("tmp-*")), [])   # 一時ファイルを残さない

    def test_mark_imported_keeps_copy_and_stops_backup(self):
        self._generate()
        self._edit(lambda wb: wb.active.__setitem__("C3", "人が直した"))
        edited = self.out.read_bytes()
        self.md.write_text(CRS_TEXT_WITH_REASON, encoding="utf-8")   # 取り込みで CRS が変わった
        result = self._json("--mark-imported")
        self.assertEqual(Path(result["backup"]).read_bytes(), edited)
        self.assertEqual(self._json("--check-edits"), {"exists": True, "edited": False, "crs_changed": False})
        self.assertNotIn("退避", self._generate(CRS_TEXT_WITH_REASON))
        self.assertEqual(len(self._backups()), 1)

    def test_mark_imported_records_nothing_when_copy_fails(self):
        self._generate()
        self._edit(lambda wb: wb.active.__setitem__("C3", "人が直した"))
        with mock.patch.object(mod.shutil, "copy2", side_effect=PermissionError("denied")):
            with self.assertRaises(SystemExit):
                self._json("--mark-imported")
        self.assertTrue(self._json("--check-edits")["edited"])

    def test_crs_changed(self):
        self._generate()
        self.md.write_text(CRS_TEXT_WITH_REASON, encoding="utf-8")
        self.assertEqual(self._json("--check-edits"), {"exists": True, "edited": False, "crs_changed": True})
        (self.root / "work" / "crs-excel-state.json").unlink()
        self.assertTrue(self._json("--check-edits")["crs_changed"])

    def test_check_edits_without_excel(self):
        self.md.write_text(CRS_TEXT_NORMAL, encoding="utf-8")
        self.assertEqual(self._json("--check-edits"), {"exists": False, "edited": False, "crs_changed": True})


if __name__ == "__main__":
    unittest.main()
