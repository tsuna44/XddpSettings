import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

try:
    import openpyxl
except ImportError:
    openpyxl = None

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

if openpyxl is not None:
    from excel_dump import dump  # noqa: E402


@unittest.skipIf(openpyxl is None, "openpyxl not installed")
class TestExcelDump(unittest.TestCase):
    def _write_and_dump(self, rows, merges=()):
        wb = openpyxl.Workbook()
        ws = wb.active
        for row in rows:
            ws.append(row)
        for cells in merges:
            ws.merge_cells(cells)
        with tempfile.TemporaryDirectory() as tmp_dir:
            excel_path = Path(tmp_dir) / "test.xlsx"
            wb.save(excel_path)
            buf = io.StringIO()
            with redirect_stdout(buf):
                dump(str(excel_path))
            return buf.getvalue()

    def test_empty_cell_becomes_empty_string(self):
        output = self._write_and_dump([["a", None, "c"]])
        self.assertEqual(output, "a\t\tc\n")

    def test_merged_cells_do_not_change_output(self):
        # crs_md2excel.py は UR の行で C〜E、SR の行で D〜E を結合する
        rows = [["【ユーザ要求】", "UR", "題", None, None, "確定"], ["【システム要求】", None, "SR", "題", None, "確定"]]
        self.assertEqual(self._write_and_dump(rows, ["C1:E1", "D2:E2"]), self._write_and_dump(rows))

    def test_reads_crs_sheet_even_if_history_is_active(self):
        wb = openpyxl.Workbook()
        wb.active.title = "変更要求仕様書"
        wb.active.append(["本文"])
        history = wb.create_sheet("変更履歴")
        history.append(["履歴"])
        wb.active = 1
        with tempfile.TemporaryDirectory() as tmp_dir:
            excel_path = Path(tmp_dir) / "test.xlsx"
            wb.save(excel_path)
            buf = io.StringIO()
            with redirect_stdout(buf):
                dump(str(excel_path))
        self.assertEqual(buf.getvalue(), "本文\n")

    def test_multiple_rows_and_columns(self):
        output = self._write_and_dump([["a1", "b1"], ["a2", "b2"]])
        self.assertEqual(output, "a1\tb1\na2\tb2\n")


if __name__ == "__main__":
    unittest.main()
