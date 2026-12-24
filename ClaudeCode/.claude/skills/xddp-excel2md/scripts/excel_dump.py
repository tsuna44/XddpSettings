"""
excel_dump.py — Excelファイルの「変更要求仕様書」シートの全セルをタブ区切りテキストとして標準出力にダンプする

「変更要求仕様書」シートが無ければ、保存した時に開いていたシートを読む。

xddp-excel2md/SKILL.md から、人が編集したExcel（USDM形式のCRS）の内容を読み取るために呼び出される。

Usage: python excel_dump.py <EXCEL_PATH>
"""
import sys

import openpyxl

SHEET_NAME = "変更要求仕様書"


def dump(excel_path: str) -> None:
    wb = openpyxl.load_workbook(excel_path, data_only=True)
    ws = wb[SHEET_NAME] if SHEET_NAME in wb.sheetnames else wb.active
    for row in ws.iter_rows():
        print("\t".join("" if c.value is None else str(c.value) for c in row))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("Usage: python excel_dump.py <EXCEL_PATH>")
    dump(sys.argv[1])
