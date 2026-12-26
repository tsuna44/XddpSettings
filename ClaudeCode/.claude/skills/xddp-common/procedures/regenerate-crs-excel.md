# Regenerate CRS Excel (UR-016)

> xddp-common の共通プロシージャ。呼び出し元スキルから apply される。

## Regenerate CRS Excel (UR-016)

CRS Markdown から確認用の Excel・HTML と未決の一覧を再生成する共通手順。各スキルの「Excel再生成」ステップから apply して使用する。

**Input:**
- `CR_PATH`: CRフォルダのパス
- `CR`: CR番号
- `MD2EXCEL_PYTHON_BIN`（暗黙。呼び出し元が `## CR Resolution` 経由で解決済みの値をそのまま参照する。
  `DEVELOPMENT_MODE` 等と同じ扱いのため、apply 呼び出し時に明示的に渡す必要はない）

**Output:**（作れたものの分だけ。どちらも作れなければ空。使わない呼び出し元は無視してよい）
- `CRS_VIEWS_TEXT`: ゲートの成果物の一覧に足す文
- `CRS_VIEWS_NOTE`: ゲートの修正方法に足す文

**Process:**
1. Let `CRS_PATH` = `{CR_PATH}/03_change-requirements/CRS-{CR}.md`.
2. Let `EXCEL_PATH` = `{CR_PATH}/03_change-requirements/CRS-{CR}.xlsx`.
3. Run via Bash:
   - `MD2EXCEL_PYTHON_BIN` が設定されている場合: `"{MD2EXCEL_PYTHON_BIN}" ~/.claude/skills/xddp-md2excel/scripts/crs_md2excel.py {CRS_PATH} {EXCEL_PATH}`
   - 未設定の場合（デフォルト）: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-md2excel/scripts/crs_md2excel.py {CRS_PATH} {EXCEL_PATH}`
4. If `crs_md2excel.py` not found: tell the user to run `setup.sh`. If errors: display to user. Only when the error is `ModuleNotFoundError: No module named 'openpyxl'` and `MD2EXCEL_PYTHON_BIN` is unset, additionally suggest configuring it in `xddp.config.md`「## 5. 実行環境設定」.
   スクリプトが失敗したら、エラーに続けて「⚠️ Excel を作り直せませんでした。{EXCEL_PATH} は前の版のままです（まだ無ければ作られていません）」と人に伝える。工程は止めない。手順 5 は行わず、手順 6 へ進む。
5. Report output path and UR/SR/SP counts from script stdout.
   stdout に ⚠️ で始まる行があれば、そのまま人に示す。「直された Excel を退避しました」のときは、続けて
   「Excel に書いた修正は CRS に入っていません。取り込むときは `/xddp-excel2md {CR} {退避先のパス}` を実行してください。退避した後に CRS も変わっているので、取り込む差分を確かめてください」と伝える。
6. HTML と、未決の一覧を作る。Run via Bash（1回で両方を実行する）:
   `PY=$(command -v python3 || command -v python); "$PY" ~/.claude/skills/xddp-crs-view/scripts/crs_view.py {CRS_PATH} --format html --out {CR_PATH}/03_change-requirements/CRS-{CR}-view.html; echo "HTML_EXIT=$?"; "$PY" ~/.claude/skills/xddp-common/scripts/crs_open_items.py write --cr-path {CR_PATH}; echo "OPEN_ITEMS_EXIT=$?"`
   `HTML_EXIT` が 0 でなければ、エラーに続けて「⚠️ HTML を作り直せませんでした。CRS-{CR}-view.html は前の版のままです（まだ無ければ作られていません）」と人に伝える。工程は止めない。
   `OPEN_ITEMS_EXIT` が 0 なら、「未決の項目」の行をそのまま人に示す（⚠️ の行があれば、それも示す）。0 でなければ、エラーに続けて「⚠️ 未決の一覧を作り直せませんでした。open-items-{CR}.md は前の版のままです（まだ無ければ作られていません）」と人に伝える。工程は止めない。
7. 今回作れたもの（Excel は `Unchanged` を含む）だけを使って Output を組み立てる。
   `CRS_VIEWS_TEXT`:
   - 見やすい形式（CRS の「2. 要求と仕様」・未決事項・気づき・付記・変更履歴を写したもの。それ以外の章は CRS で確認する）:
     - （HTML）`{CR_PATH}/03_change-requirements/CRS-{CR}-view.html`（ブラウザで開く。絞り込み・検索・指摘の入力ができる）
     - （Excel）`{EXCEL_PATH}`
   `CRS_VIEWS_NOTE`:
   - （HTML）HTML で指摘を書いた場合: `/xddp-crs-view {CR}` に続けて、「指摘を.md出力」か「指摘をコピー」の内容を貼り付ける。レビューファイルに取り込んだ後、`/xddp-revise {CR} req` で CRS に反映する
   - （Excel）Excel を直した場合: 保存してから「レビュー完了」と入力する。CRS に取り込むかを確認する

> **Design policy:** The sole definition of the Excel format is in `~/.claude/skills/xddp-md2excel/SKILL.md` and `~/.claude/skills/xddp-md2excel/scripts/crs_md2excel.py`.
> This skill does not define its own format; it always delegates to xddp-md2excel to prevent format divergence by generation path.
> To change the format, modify only xddp-md2excel/SKILL.md and crs_md2excel.py.
> **成果物の位置付け:** `CRS-{CR}.xlsx`・`CRS-{CR}-view.html`・`open-items-{CR}.md` は人間向け確認ツール（一時生成物）。xddp-close の DOCS_DIR 昇格対象外。
