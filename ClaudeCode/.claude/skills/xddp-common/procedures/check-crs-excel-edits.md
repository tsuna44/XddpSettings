# Check CRS Excel Edits

> xddp-common の共通プロシージャ。呼び出し元スキルから apply される。

## Check CRS Excel Edits

確認用 Excel を人が直していれば、CRS に取り込むかを尋ねる。CRS を書き換える前、かつ「## Regenerate CRS Excel」の前に使う。

**Input:** `CR_PATH`、`CR`（`MD2EXCEL_PYTHON_BIN` は「## Regenerate CRS Excel」と同じ扱い）
**Output:** `EXCEL_IMPORTED`（true/false）

**Process:**
1. `{CR_PATH}/03_change-requirements/CRS-{CR}.xlsx` が無ければ、`EXCEL_IMPORTED` = false で返す。
   あれば Run via Bash（Python の選び方は「## Regenerate CRS Excel」と同じ）:
   `… ~/.claude/skills/xddp-md2excel/scripts/crs_md2excel.py --check-edits {CR_PATH}/03_change-requirements/CRS-{CR}.xlsx --crs {CR_PATH}/03_change-requirements/CRS-{CR}.md`
   失敗したら「⚠️ Excel が直されたかを確かめられませんでした」と stderr を示し、`EXCEL_IMPORTED` = false で返す。
2. `edited` が false なら `EXCEL_IMPORTED` = false で返す。
3. 人に尋ね、答えを待つ:
   > Excel（CRS-{CR}.xlsx）が直されていますが、CRS（Markdown）にはまだ入っていません。
   > （`crs_changed` が true のときだけ）Excel を作った後に CRS も変わっています。取り込むときは、違いを1つずつ示すので、どちらを採るか選んでください。
   > 1. 取り込む（「変更要求仕様書」シートのセルの値だけ。セルのコメントと「変更履歴」シートは取り込まれませんが、直した Excel の写しは残します）
   > 2. 取り込まない（直した Excel は、次に作り直すときに退避して残します）
4. `1` なら、Read `~/.claude/skills/xddp-excel2md/SKILL.md` し、引数 `{CR} {CR_PATH}/03_change-requirements/CRS-{CR}.xlsx` でその手順を行う。終わったら `EXCEL_IMPORTED` = true で返す。
   `2` なら `EXCEL_IMPORTED` = false で返す。
