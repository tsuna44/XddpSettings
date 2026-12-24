---
name: xddp-md2excel
description: CRS Markdown から USDM 形式の Excel を生成する（UR-017/018/020）。「ExcelファイルをCRSから生成して」「変更要求仕様書のExcelを出力して」などで起動する。
argument-hint: "[CR番号]"
---

You are executing **XDDP CRS → Excel Generation** (Markdown → Excel).

**Arguments:** $ARGUMENTS = [CR_NUMBER] (optional)
- CR_NUMBER: optional; auto-detected from XDDP_DIR if omitted

---

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## CR Resolution" with $ARGUMENTS → let `CR`, `REST_ARGS`.

(xddp.config.md lookup done in xddp-common/SKILL.md; reuse WORKSPACE_ROOT, XDDP_DIR, MD2EXCEL_PYTHON_BIN.)
Let `CRS_PATH` = `{WORKSPACE_ROOT}/{XDDP_DIR}/{CR}/03_change-requirements/CRS-{CR}.md`
Let `OUT_PATH`  = `{WORKSPACE_ROOT}/{XDDP_DIR}/{CR}/03_change-requirements/CRS-{CR}.xlsx`

---

## 1. Generate Excel

`~/.claude/skills/xddp-md2excel/scripts/crs_md2excel.py` handles all of: Markdown parsing, Excel generation, and change history sheet output.

Run via Bash:

If `MD2EXCEL_PYTHON_BIN` is set:
```bash
"{MD2EXCEL_PYTHON_BIN}" ~/.claude/skills/xddp-md2excel/scripts/crs_md2excel.py {CRS_PATH} {OUT_PATH}
```
Else（デフォルト）:
```bash
PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-md2excel/scripts/crs_md2excel.py {CRS_PATH} {OUT_PATH}
```

stdout に ⚠️ で始まる行があれば、そのまま人に示す（直された Excel の退避先、文が切れる行）。
If errors occur, display them directly to the user.
If `~/.claude/skills/xddp-md2excel/scripts/crs_md2excel.py` is not found, tell the user to run `setup.sh`.

---

## 2. Save and report

Report in Japanese: output path and UR/SR/SP counts.
Get counts from script stdout (`Generated: ... (rows: N)`、内容が同じで書き換えなかったときは `Unchanged: ... (rows: N)`).
Individual UR/SR/SP counts may be derived from `parse_crs_md()` output if needed.
