# PLAN-20261223-crs-review-readability

作成日: 2026-12-23  
ステータス: **実装完了**（3.1・3.2 は 2026-12-24、3.3〜3.10 は 2026-12-25。`make smoke-full` とスキルを通した確認は未実施）

---

## 1. 背景・目的

通し評価（CR-2026-910）の F-07・F-10 に対応する（出どころ: `~/xddp-eval/fullrun-20261220/FINDINGS.md`）。
どちらも「人が CRS を見やすい形でレビューしたい」という希望。

- **F-07:** 工程3 の人のゲートの時点で Excel・HTML が無く、案内も Markdown だけ。
- **F-10:** Excel で UR の本文が C 列だけに入り、縦に長く伸びる。UR は C〜E 列、SR は D〜E 列を結合したい。

パスは特に書かない限り `ClaudeCode/.claude/` から。

### 1.1. 調査結果

| 事実 | 根拠 |
|---|---|
| 工程3 は「Step B2 人のゲート」の後の「Step C」で Excel を作る | `skills/xddp-03-req/SKILL.md` |
| CRS を直接見せる人のゲートは工程3 だけ。工程4・5・6 のゲートは SPO・DSN・CHD が対象で、CRS の更新と Excel の再生成はその後 | 各 SKILL.md の Human Review Gate と「Regenerate CRS Excel」の位置 |
| ゲートのスナップショットは案内の直前に取る。**その前に Excel・HTML を作れば「変更あり」にはならない**（FINDINGS の注意は、待っている間に作った場合に当てはまる） | `skills/xddp-common/procedures/human-review-gate.md` 手順2.5 |
| `/xddp-revise {CR} req` は Excel を作り直さない | 「Regenerate CRS Excel」の呼び出し元は工程2〜6・feedback・investigate だけ（grep） |
| 今の Excel には、行の高さが足りず文が切れる行がある。CR-2026-910 では SP の Before・After の5行が 45pt 固定で、必要な高さは 90〜165pt（全角2・半角1、1行 15pt での見積もり） | `crs_md2excel.py` の `add_sp_rows`（`row_h=45`）。評価の CRS から作った Excel で計算。**FINDINGS に無い、新しく見つかった問題** |
| UR の説明（426 字）は C 列だけで約21行、C〜E 列の結合で約6行になる | 同上 |
| Excel は、結合セルを含む行の高さを自動調整しない。結合だけを入れると本文が切れて見える | Microsoft の説明（[KB 212010](https://support.microsoft.com/kb/212010)、[行の高さの調整](https://learn.microsoft.com/en-us/office/troubleshoot/excel/wrap-text-not-adjust-row-height)） |
| 同じ内容の Excel でも、保存するたびにファイルのハッシュが変わる。人が直したかどうかは、ファイルのハッシュでは決められない | openpyxl 3.1.5 で同じ内容を2回保存して確認 |
| 結合しても `/xddp-excel2md` の読み取りは変わらない | UR・SR の行を結合した Excel を作り、`excel_dump.py` の出力が結合前と完全に一致することを確認（74 行）。FINDINGS で未確認だった点 |

### 1.2. 方針

- ゲートの前に Excel と HTML を作り、案内に載せる。CRS を更新する他の工程でも、Excel と HTML を一緒に作り直す。
- Excel は結合と同時に、行の高さをスクリプトが計算して必ず設定する。
- **人が Excel に書いた修正を失わない。** スクリプトが「前に作った後で直されたか」を内容で照合し、直された Excel は上書きの前に必ず退避する。取り込むかを人に尋ねるのは、工程が CRS を書き換える前の場所（工程3 のゲートの前後、`/xddp-revise req` の修正の前）だけにする。人が CRS も直していたときは、違いを示して人に選んでもらう。

### 1.3. 人が決めたこと（2026-12-24）

**決定:** D1 は (c) Excel と HTML の両方、D2 は (a) 今回は CRS だけ。

| # | 論点 | 案 | 推奨 |
|---|---|---|---|
| D1 | ゲートの前に作るもの | (a) Excel だけ／(b) HTML だけ／(c) 両方 | **(c)**。HTML は標準ライブラリだけで作れ、指摘の入力もできる。Excel は openpyxl が無い環境では作れない。どちらも AI を使わず、トークンは増えない |
| D2 | ANA・DSN・CHD・TSP の見やすい形式 | (a) 今回は CRS だけ／(b) 広げる | **(a)**。要望の事実があるのは CRS だけ |

---

## 2. 変更対象ファイル

| ファイル | 変更種別 | 概要 |
|---|---|---|
| `skills/xddp-md2excel/scripts/crs_md2excel.py`・`tests/test_crs_md2excel.py` | 修正 | セルの結合、行の高さの計算、直された Excel の照合と退避、docstring |
| `skills/xddp-excel2md/scripts/excel_dump.py`・`tests/test_excel_dump.py` | 修正 | 読むシートを名前で選ぶ。結合した Excel を読めること |
| `skills/xddp-crs-view/scripts/crs_view.py`・`tests/test_crs_view.py` | 修正 | HTML に出していない項目を足す |
| `skills/xddp-common/scripts/xddp_review_brief.py`・`tests/test_xddp_review_brief.py` | 修正 | 確認用の Excel・HTML をレビューブリーフの対象から外す |
| `skills/xddp-md2excel/SKILL.md` | 修正 | スクリプトの ⚠️ を人に示す |
| `skills/xddp-excel2md/SKILL.md` | 修正 | CRS も変わっていれば違いを人に選んでもらう。取り込んだ Excel の写しを残し、「取り込み済み」を記録する |
| `skills/xddp-crs-view/SKILL.md` | 修正 | 指摘の表を貼り付けられたときの分岐 |
| `skills/xddp-common/procedures/regenerate-crs-excel.md` | 修正 | HTML も作る。案内に足す文を返す。⚠️ を人に示す |
| `skills/xddp-common/procedures/check-crs-excel-edits.md` | 追加 | 直された Excel を取り込むかを人に尋ねる共通手順 |
| `skills/xddp-common/procedures/resume-units.md` | 修正 | 「単位の名前」の表に `excel-import` を足し、飛ばす判定に使わないことを書く（3.5） |
| `skills/xddp-common/SKILL.md` | 修正 | 「## Procedures Index」の2行 |
| `skills/xddp-03-req/SKILL.md` | 修正 | 「## Step B1.9」を足す。ゲートの案内。ゲートの後の確認。CRS を作り直すときに取り消す名前 |
| `skills/xddp-revise/SKILL.md` | 修正 | `req` のとき、修正の前に確かめ、最後に作り直す |
| `README.md` | 修正 | 3.10 |
| `CLAUDE.md` | 修正 | 「スキル配下のファイル」の、中間ファイルの置き場所と、レビューブリーフの対象外の説明 |

`human-review-gate.md`・`xddp_gate_snapshot.py` は変えない。

---

## 3. 変更内容

### 3.1. `crs_md2excel.py`: 見た目

1. **結合:** `add_ur_row` の全行で C〜E、`add_sr_row` の全行で D〜E を `ws.merge_cells` する。値は今と同じ左端のセルに書く。結合する前に全セルへ罫線・塗りを付ける今の書き方は変えない。
2. **行の高さ:** 行ごとに必要な高さを計算して設定する関数を足す。
   ```python
   def fit_row_height(ws, row, spans, minimum=15.0):
       """spans = [(列, 幅)]。結合した列は幅の合計を渡す。Excel の上限 409pt で止める。"""
   ```
   - 1行に入る文字数は、全角・Ambiguous を2、それ以外を1として列幅から求める。改行ごとに切り上げて行数を出し、1行 15pt を掛ける。
   - 今の固定値（見出し 20、UR・SR のタイトル 40、SP の Before・After・仕様 45 等）は最小値として残す。
   - UR・SR だけでなく、本文を書く全部の行と「変更履歴」シート（今は 50 固定）に使う。
   - SP のタイトル行は今 `wrap=False`（折り返さない）なので、折り返すように変えてから使う。高さだけ増やしても文は見えないため。
   - 409pt を超える行があれば、stdout に `⚠️ 高さの上限を超えて文が切れる行: {ID。ID の無い行はシート名と行番号}` を出す。
3. SP の行・未決事項等の表は結合しない（列がすべて使われているため）。
4. docstring の「Excel row structure」の UR・SR の節に、次の1行ずつを足す。
   - `UR 3〜4行セット` の下: `全行で C〜E を結合する（値は C）`
   - `SR 3〜4行セット` の下: `全行で D〜E を結合する（値は D）`

**理由:** UR・SR の行は右側の列が空いており、結合すれば縦の長さが減る。Excel は結合した行の高さを自動で調整しないので、高さの計算を同時に入れる。

### 3.2. `crs_md2excel.py`: 直された Excel の照合と退避

- **記録:** Excel を書いたら、全シートのセルの値とコメントから求めたハッシュ、元の CRS のハッシュ、書式の版（見た目を変えたら上げる定数）を `{出力先のフォルダ}/work/crs-excel-state.json` に書く。書式は含めないので、開いて保存しただけ・列幅を変えただけでは「直された」にならない。
- **生成（今と同じ呼び方）:** 出力先に Excel が既にあるときは、次のようにする。
  | 今ある Excel | 動き |
  |---|---|
  | 記録と内容が違う、または記録が無い・読めない | `work/crs-excel-edits/CRS-{CR}-{YYYYMMDD-HHMMSS}.xlsx` に写してから作り直し、stdout に `⚠️ 直された Excel を退避しました: {パス}` を出す。写せなければ、上書きせずに終了コード 1 |
  | 記録と同じで、これから書く内容・書式の版も同じ | Excel は書き換えない（`Unchanged: {パス}  (rows: N)`）。CRS のハッシュが変わっていれば、記録だけ直す |
  | 記録と同じで、これから書く内容か書式の版が違う | 退避せずに作り直す |
- **`--check-edits XLSX --crs CRS_MD`:** 何も書かずに `{"exists": …, "edited": …, "crs_changed": …}` を出す。`edited` の決め方は上の表と同じ。`crs_changed` は、Excel を作った後で CRS も変わったか（記録が無い・読めないときは true）。
- **`--mark-imported XLSX --crs CRS_MD`:** Excel を `work/crs-excel-edits/` に写してから、今の Excel と CRS の内容を記録に書き、写しのパスを出す。写せなければ記録せずに終了コード 1。取り込みで読まれないもの（セルのコメント、「変更履歴」シート）が、次の生成で消えないようにするため。

**理由:** 照合と退避をスクリプトに置くと、Excel を作り直すすべての経路（工程2〜6、`/xddp-feedback`・`/xddp-investigate`・`/xddp-revise`・`/xddp-md2excel`）で人の修正が残る。同じ内容なら書き換えないのは、続きから始めたとき（PLAN-20261223-step-entry-and-resume）にゲートの前で作り直しても、「変更あり」と判定されないようにするため。

### 3.3. `procedures/regenerate-crs-excel.md`

見出し「## Regenerate CRS Excel (UR-016)」は変えない（呼び出し元を変えずに済ませるため）。

**説明文**
**変更前:** `CRS Markdown から確認用 Excel を再生成する共通手順。`
**変更後:** `CRS Markdown から確認用の Excel と HTML を再生成する共通手順。`

**Input の後に足す:**
```
**Output:**（作れたものの分だけ。どちらも作れなければ空。使わない呼び出し元は無視してよい）
- `CRS_VIEWS_TEXT`: ゲートの成果物の一覧に足す文
- `CRS_VIEWS_NOTE`: ゲートの修正方法に足す文
```

**手順4 の末尾**
**変更前:** `工程は止めない。手順 5 は行わない。`
**変更後:** `工程は止めない。手順 5 は行わず、手順 6 へ進む。`

**手順5**
**変更前:** `5. Report output path and UR/SR/SP counts from script stdout.`
**変更後:**
```
5. Report output path and UR/SR/SP counts from script stdout.
   stdout に ⚠️ で始まる行があれば、そのまま人に示す。「直された Excel を退避しました」のときは、続けて
   「Excel に書いた修正は CRS に入っていません。取り込むときは `/xddp-excel2md {CR} {退避先のパス}` を実行してください。退避した後に CRS も変わっているので、取り込む差分を確かめてください」と伝える。
6. HTML を作る。Run via Bash:
   `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-crs-view/scripts/crs_view.py {CRS_PATH} --format html --out {CR_PATH}/03_change-requirements/CRS-{CR}-view.html`
   失敗したら、エラーに続けて「⚠️ HTML を作り直せませんでした。CRS-{CR}-view.html は前の版のままです（まだ無ければ作られていません）」と人に伝える。工程は止めない。
7. 今回作れたもの（Excel は `Unchanged` を含む）だけを使って Output を組み立てる。
   `CRS_VIEWS_TEXT`:
   - 見やすい形式（CRS の「2. 要求と仕様」・未決事項・気づき・付記・変更履歴を写したもの。それ以外の章は CRS で確認する）:
     - （HTML）`{CR_PATH}/03_change-requirements/CRS-{CR}-view.html`（ブラウザで開く。絞り込み・検索・指摘の入力ができる）
     - （Excel）`{EXCEL_PATH}`
   `CRS_VIEWS_NOTE`:
   - （HTML）HTML で指摘を書いた場合: `/xddp-crs-view {CR}` に続けて、「指摘を.md出力」か「指摘をコピー」の内容を貼り付ける。レビューファイルに取り込んだ後、`/xddp-revise {CR} req` で CRS に反映する
   - （Excel）Excel を直した場合: 保存してから「レビュー完了」と入力する。CRS に取り込むかを確認する
```

**理由:** Excel だけを作り直すと、HTML が工程3 の時点のまま残り、古い仕様を最新と思って読むおそれがある。

### 3.4. `procedures/check-crs-excel-edits.md`（追加）

```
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
```

**理由:** 人が Excel を直したつもりで、反映されないまま進むのを防ぐ。工程4〜6 等では、Excel を作り直す前に CRS が書き換わっている。そこで古い Excel を取り込むと新しい CRS の内容を戻してしまうので、尋ねずに退避と案内だけにする。

### 3.5. 工程3（`xddp-03-req/SKILL.md`）

**変更前:** Step B（レビュー）→ B2（人のゲート → 最終レビュー）→ C（Excel）→ D

**変更後:** Step B → **B1.9（Excel の確認〔続きからのときだけ〕→ Excel・HTML）** → B2（人のゲート → **Excel の確認** → 最終レビュー）→ C（Excel・HTML）→ D

「## Step B2: Human Review Gate」の前に足す:
```
## Step B1.9: Generate Review Views

Let `EXCEL_IMPORTED_BEFORE` = 単位 `excel-import` が `DONE_UNITS` にあれば true、無ければ false（最初から始めるときは false）。
単位 `excel-import` は飛ばす判定に使わない。記録があっても、下と Step B2 の Excel の確認は行う。
単位 `gate:Step B2` が `done` なら、この Step の残りを行わない（Excel の確認は Step B2 で行う）。

（`ENTRY_ACTION` が `resume` か `resume_gate` のときだけ行う）
Read `~/.claude/skills/xddp-common/procedures/check-crs-excel-edits.md`, apply "## Check CRS Excel Edits" with:
  CR_PATH: {CR_PATH}, CR: {CR}
→ let `EXCEL_IMPORTED`. true なら `EXCEL_IMPORTED_BEFORE` = true とし、下の「取り込みの記録」を行う。

Read `~/.claude/skills/xddp-common/procedures/regenerate-crs-excel.md`, apply "## Regenerate CRS Excel" with:
  CR_PATH: {CR_PATH}
  CR: {CR}
→ let `CRS_VIEWS_TEXT`, `CRS_VIEWS_NOTE`.

**取り込みの記録**（Excel を取り込んだ直後に行う。途中で止まっても、取り込んだ CRS の最終レビューを忘れないため）:
`xddp_resume.py` で、`drop --cr-path {CR_PATH} --step 3 --unit-prefix final:`、続けて `done --cr-path {CR_PATH} --step 3 --unit excel-import --outputs {CR_PATH}/03_change-requirements/CRS-{CR}.md` を実行する（`--inputs` は付けない）。
```
（`ENTRY_ACTION` と単位の記録は PLAN-20261223-step-entry-and-resume が足す。止まっている間に直された Excel を、ここの作り直しで退避する前に尋ねるため。最初から始めるときは CRS を作り直した後なので尋ねず、退避と案内だけにする。`--inputs` に ANA を渡すと、ANA の記録が今の内容に変わり、止まっている間に ANA が変わったことの警告が次の再開で出なくなるため、付けない）

「## Step B2」のゲートの呼び出し（`RESUMABLE`・`RESUME`・`GATE_OUTPUTS` の3行は再開に使うので、そのまま残す）:
**変更前:**
```
    - AIレビュー結果: `{CR_PATH}/03_change-requirements/review/03_change-requirements-review.md`
  REVISE_COMMAND: `/xddp-revise {CR} req`
  RESUMABLE: true
  RESUME: （`ENTRY_ACTION` = `resume_gate` の場合）true ／（それ以外）false
  GATE_OUTPUTS: [{CR_PATH}/03_change-requirements/CRS-{CR}.md, {CR_PATH}/03_change-requirements/review/03_change-requirements-review.md]
→ let `CHANGED`.
```
**変更後:**
```
    - AIレビュー結果: `{CR_PATH}/03_change-requirements/review/03_change-requirements-review.md`
    {CRS_VIEWS_TEXT}
  REVISE_COMMAND: `/xddp-revise {CR} req`
  RESUMABLE: true
  RESUME: （`ENTRY_ACTION` = `resume_gate` の場合）true ／（それ以外）false
  GATE_OUTPUTS: [{CR_PATH}/03_change-requirements/CRS-{CR}.md, {CR_PATH}/03_change-requirements/review/03_change-requirements-review.md]
  （CRS_VIEWS_NOTE が空でない場合のみ追加）OPTION_NOTE: {CRS_VIEWS_NOTE}
→ let `CHANGED`.

Read `~/.claude/skills/xddp-common/procedures/check-crs-excel-edits.md`, apply "## Check CRS Excel Edits" with:
  CR_PATH: {CR_PATH}, CR: {CR}
→ let `EXCEL_IMPORTED`. true なら「## Step B1.9」の「取り込みの記録」を行う。
（続きからで、`gate:Step B2` が `done` のためゲートを開かなかったときも行う）
`EXCEL_IMPORTED` か `EXCEL_IMPORTED_BEFORE` が true なら `CHANGED` = true とする。
（最終レビューの単位が `done` なら、最終レビューは飛ばす。新しく取り込んだときは、上の記録で `done` が取り消されているので行う）
```

「## Step -0.5: Step Entry」の、単位 `crs` を始めるときに取り消す名前:
**変更前:** ``` `drop --unit-prefix` に渡す名前は `crs review: gate: final:` ```
**変更後:** ``` `drop --unit-prefix` に渡す名前は `crs review: gate: final: excel-import` ```
（CRS を作り直したときに、前の取り込みの記録が残って、最終レビューが余分に走らないようにするため）

「## Step C」は、見出しと本文を変えない。内容が同じなら Excel は書き換わらず、取り込まなかった Excel はここで退避されて、CRS と同じ内容に戻る。

取り込まなかったときの `CHANGED` は変えない。Excel だけの変更でも true になり、最終レビューが1回多く走ることがある（今と同じ動き。害が無いので、ゲートの共通手順は変えない）。

**理由:** 人が CRS を読むのは B2 なので、その前に作る。取り込んだ CRS は、まだ AI レビューを受けていないので最終レビューを通す。

`procedures/resume-units.md`「単位の名前」の表の `rulebook` の行の後に足す:
```
| `excel-import` | 人が直した確認用 Excel の CRS への取り込み（工程3）。飛ばす判定には使わない |
```
同じ表の下の説明:
**変更前:** ``` `ana`・`crs`・`rulebook` は工程2・3 の単位。 ```
**変更後:** ``` `ana`・`crs`・`rulebook`・`excel-import` は工程2・3 の単位。`excel-import` には決まり1・2 を当てない（Excel の確認は毎回行い、取り込んだかは記録の有無だけで決める）。 ```
（決まり1・2 をそのまま当てると、続きからのときに Excel の確認が飛ばされ、直した Excel が尋ねずに退避されるため。取り込んでいないのに取り込み済みと読まれるのも防ぐ）

### 3.6. `/xddp-revise {CR} req`

「## 2. Load review items」の前に足す:
```
## 1b. Check CRS Excel Edits (DOC_TYPE = req only)

If `DOC_TYPE` is `req`:
Read `~/.claude/skills/xddp-common/procedures/check-crs-excel-edits.md`, apply "## Check CRS Excel Edits" with:
  CR_PATH: {CR_PATH}, CR: {CR}
→ let `EXCEL_IMPORTED`.
`EXCEL_IMPORTED` が true なら、「## 2.」で反映する指摘が無いときも止まらず、「## 3.」〜「## 5.」を飛ばして「## 5.5.」へ進む。
（レビューファイルが無いとき〔Case B〕は、「ほかに直す箇所が無ければ『なし』と入力してください」と添える）
```
「## 2. Load review items」の Case A（取り込んだときに、ここで止まらないようにする）。ID を指定したとき:
**変更前:** ``If no items remain after filtering: report "指定された ID に該当する未対応指摘が見つかりませんでした" and stop.``
**変更後:**
```
If no items remain after filtering: report "指定された ID に該当する未対応指摘が見つかりませんでした".
    `EXCEL_IMPORTED` が true なら（`DOC_TYPE` = `req` のときだけ）「## 3.」〜「## 5.」を飛ばして「## 5.5.」へ進む。それ以外は stop.
```
未対応の指摘が無いとき:
**変更前:** ``If OPEN_ITEMS is empty: 本ファイルの「## 5.7. Align progress.md」の手順を行い、report "未対応の指摘はありません" and stop.``
**変更後:**
```
If OPEN_ITEMS is empty and `EXCEL_IMPORTED` is true（`DOC_TYPE` = `req` のときだけ）: 「## 3.」〜「## 5.」を飛ばして「## 5.5.」へ進む。
Else if OPEN_ITEMS is empty: 本ファイルの「## 5.7. Align progress.md」の手順を行い、report "未対応の指摘はありません" and stop.
```

「## 5.5. Propagate CRS Changes (DOC_TYPE = req only)」の後に足す:
```
## 5.6. Regenerate CRS Views (DOC_TYPE = req only)

If `DOC_TYPE` is `req`:
Read `~/.claude/skills/xddp-common/procedures/regenerate-crs-excel.md`, apply "## Regenerate CRS Excel" with:
  CR_PATH: {CR_PATH}
  CR: {CR}
```

**理由:** 直した CRS と Excel・HTML がずれないようにする。取り込みを先に行うのは、修正の後では、古い Excel が修正を戻してしまうため。

### 3.7. 単体のスキル

`xddp-md2excel/SKILL.md`「## 1. Generate Excel」の `If errors occur, …` の前に足す:
```
stdout に ⚠️ で始まる行があれば、そのまま人に示す（直された Excel の退避先、文が切れる行）。
```
同「## 2. Save and report」
**変更前:** ``Get counts from script stdout (`Generated: ... (rows: N)`).``
**変更後:** ``Get counts from script stdout (`Generated: ... (rows: N)`、内容が同じで書き換えなかったときは `Unchanged: ... (rows: N)`).``

`excel_dump.py` が読むシート
**変更前:** `ws = wb.active`（保存した時に開いていたシート）
**変更後:** 「変更要求仕様書」シートがあればそれを、無ければ `wb.active` を読む。

`xddp-excel2md/SKILL.md`「## 3. Detect changes from previous Markdown CRS」の末尾に足す:
```
CRS が既にあるときは、Excel を作った後で CRS も変わったかを確かめる。
- `EXCEL_PATH` が `{CR_PATH}/03_change-requirements/CRS-{CR}.xlsx` なら、「## 1.」と同じ Python で
  `~/.claude/skills/xddp-md2excel/scripts/crs_md2excel.py --check-edits {EXCEL_PATH} --crs {CR_PATH}/03_change-requirements/CRS-{CR}.md` を実行し、`crs_changed` を見る。失敗したら true とする。
- それ以外のパス（退避した Excel 等）なら true とする。
true なら、見つけた違いを Excel と CRS の内容を並べて示し、どれを取り込むかを人に選んでもらう。「## 4.」では選ばれたものだけを反映する。
```

同「## 4. Update CRS Markdown」の末尾に足す:
```
- `EXCEL_PATH` が `{CR_PATH}/03_change-requirements/CRS-{CR}.xlsx` なら、更新が終わった後に、「## 1.」と同じ Python で
  `~/.claude/skills/xddp-md2excel/scripts/crs_md2excel.py --mark-imported {EXCEL_PATH} --crs {CR_PATH}/03_change-requirements/CRS-{CR}.md` を実行し、写しのパスを人に示す。失敗したら ⚠️ と stderr を示して続ける。
```

`xddp-crs-view/SKILL.md`「## Step 1: Render」の前に足す:
```
引数か人の発言に `## 2. 指摘事項と対応内容` の表が含まれていれば、Step 1・2 を行わず、「## エクスポートした .md の取り込み手順」へ進む。
```

**理由:** 「## 1.」の Excel の形の説明は、docstring（3.1 の 4）だけに書き、二重に持たない。`/xddp-crs-view` は今、貼り付けられた表があっても HTML を作る流れしか書いていない。`/xddp-excel2md` は Excel と今の CRS の違いが、どちらの修正によるものかを見分けられないので、両方が変わっていれば人が選ぶ。読むシートを名前で選ぶのは、人が「変更履歴」シートを開いたまま保存すると、違うシートを読むため。

### 3.8. `crs_view.py`（HTML の中身）

`render_html` に次を足す。値は今と同じく `e()` でエスケープする。
- SR の「説明」（UR と同じ形で、理由の後）
- 本文の後に、未決事項・気づき・付記A〜C・変更履歴の表（`parse_crs_md` が既に返している `pending`・`notes`・`scope_out`・`impl_ref`・`exist_proc`・`history`。行が無いものは出さない）

**理由:** 今の HTML には UR・SR・SP しか無く、SR の説明も出ない。人がこれだけでレビューすると、未決事項等を見落とす。

### 3.9. `xddp_review_brief.py`

`03_change-requirements/` 直下の `CRS-*.xlsx` と `CRS-*-view.html` を、走査から外す（件数・重点確認箇所・目安時間のどれにも入れない）。

**理由:** ゲートの前に作ると、CRS と同じ「（要確認）」等が HTML でも数えられ、重点確認箇所と目安時間が二重になる。

### 3.10. 索引と説明

`xddp-common/SKILL.md`「## Procedures Index」
**変更前:** ``- `regenerate-crs-excel.md` — Regenerate CRS Excel (UR-016): CRS Markdown → Excel 再生成``
**変更後:**
```
- `regenerate-crs-excel.md` — Regenerate CRS Excel (UR-016): CRS Markdown → Excel・HTML 再生成
- `check-crs-excel-edits.md` — Check CRS Excel Edits: 人が直した Excel を CRS に取り込むかの確認
```

`README.md`
- `/xddp-03-req` の行: 「AI レビューループ後に人レビューゲートで停止する」の後に「（ゲートの前に、確認用の Excel・HTML を作って案内する。人が Excel を直していれば、取り込むかを尋ねる）」を足す。成果物に `CRS-{CR}.xlsx`・`CRS-{CR}-view.html` を足す。
- `/xddp-revise` の行: `req` の説明に「最後に Excel・HTML を作り直す」を足す。
- `/xddp-crs-view` の行: 「指摘の表を続けて貼り付けると、レビューファイルに取り込む」を足す。
- `/xddp-excel2md` の行: 「Excel を作った後に CRS も変わっていれば、違いを示して取り込むものを人に選んでもらう。取り込んだ Excel の写しを残す」を足す。
- `/xddp-md2excel` の行: 「前に作った Excel を人が直していれば、退避してから作り直す」を足す。
- 冒頭の注記「CRS更新のたびに自動実行される」: HTML も一緒に作られることを足す。
- 「決定的処理スクリプト」の表: `crs_md2excel.py` に照合・退避と呼び出し元（「## Check CRS Excel Edits」・`/xddp-excel2md`）、`crs_view.py` に呼び出し元「## Regenerate CRS Excel」、`xddp_review_brief.py` に確認用の Excel・HTML を対象にしないこと、`excel_dump.py` に「変更要求仕様書」シートを読むことを足す（今の「全セル」の説明も直す）。
- `work/crs-additions/` 等を並べた表: `work/crs-excel-state.json`（記録）と `work/crs-excel-edits/`（直された Excel の退避）の行を足す。

`CLAUDE.md`「スキル配下のファイル」の「中間ファイルを出す工程は、…」の項
**変更前:** 「CRS で書き換えた SP の下流ごとの記録と、直す前の退避は `03_change-requirements/work/crs-rewrites/` に置く」
**変更後:** 「CRS で書き換えた SP の下流ごとの記録と、直す前の退避は `03_change-requirements/work/crs-rewrites/`、人が直した確認用 Excel の退避は `03_change-requirements/work/crs-excel-edits/`（照合の記録は `03_change-requirements/work/crs-excel-state.json`）に置く」

同じ項の `xddp_review_brief.py` がレビューの対象から外すものの列挙に、「確認用の `03_change-requirements/CRS-{CR}.xlsx`・`CRS-{CR}-view.html`」を足す。

---

## 4. 影響範囲

- 影響する工程: 3、`/xddp-revise req`、`/xddp-md2excel`・`/xddp-excel2md`・`/xddp-crs-view`。工程2（`merge_crs`）・4〜6・`/xddp-feedback`・`/xddp-investigate` は、手順の文は変わらないが、Excel の見た目が変わり、HTML も作り直され、直された Excel は退避される
- ゲートの共通手順（`human-review-gate.md`）と `xddp_gate_snapshot.py` は変えないので、他の工程のゲートと工程11 の「変更あり」の判定は変わらない
- `/xddp-excel2md` を単体で使うときも、CRS が変わっていれば（退避した Excel 等、標準の場所以外の Excel では必ず）どれを取り込むかを尋ねるようになる
- 工程2〜6・9 のレビューブリーフから、確認用の Excel・HTML が外れる
- 後方互換性: セルの位置は変わらない。以前に作った Excel も `/xddp-excel2md` で読める。記録が無い Excel は、最初の1回だけ「直された」と扱う（人の修正を失わない側に倒す）
- 残る弱点: セルのコメントと「変更履歴」シートの修正は `/xddp-excel2md` では取り込めない（写した Excel には残る）。409pt を超える文は Excel では切れる（⚠️ で知らせる。HTML では読める）。TM 等、Excel・HTML に出ない章は CRS で見る（案内に書く）
- 評価での回避策（CR フォルダの外に作る `review-views/`）は要らなくなる
- 実装の順: PLAN-20261223-step-entry-and-resume の後（工程3 が重なり、`ENTRY_ACTION` を使う）。3.1・3.2 は単独で先に実装できる

---

## 5. 確認項目

- [x] unittest: 結合の範囲（UR・SR の3行・4行の両方）、値の位置、行の高さ（長文・改行・SP のタイトル・409pt の上限と ⚠️）
- [x] unittest: 結合した Excel の `excel_dump.py` の出力が、結合前と同じ。「変更履歴」シートを開いたまま保存しても「変更要求仕様書」を読む
- [x] unittest: HTML に SR の説明・未決事項・気づき・付記・変更履歴が出る（エスケープを含む）
- [x] unittest: レビューブリーフに `CRS-*.xlsx`・`CRS-*-view.html` が入らない
- [x] unittest: 照合と退避（値を直した・コメントを足した → 退避／開いて保存しただけ → 退避しない／記録が無い・壊れている → 退避／同じ内容 → ファイルが書き換わらない／書式の版だけ違う → 作り直す／退避できない → 上書きしない／`--mark-imported` は写しを残し、その後の生成では退避しない／`crs_changed` が、CRS だけ変えた・記録が無いときに true）
- [ ] 工程3 のゲートで Excel だけを直す・Excel と Markdown の両方を直す: どちらも取り込むかを尋ね、取り込めば最終レビューが走る。両方を直したときは、違いを示して選ばせ、Markdown の修正が黙って戻らない。取り込まなければ退避される
- [ ] Excel を直した後の `/xddp-revise {CR} req`: 修正の前に尋ねる。未対応の指摘が無くても、指定した ID に該当する指摘が無くても尋ね、取り込めば派生と作り直しまで進む。取り込まなければ、今と同じく止まる
- [ ] 続きから始めたとき、Excel に触っていなければ尋ねず、`CHANGED` も false のまま。ゲートを抜けた後に止まって直した Excel も、一度取り込んで止まった後にもう一度直した Excel も、取り込むかを尋ねる。取り込んだ後にゲート待ちや最終レビューの前で止まっても、次に最終レビューが走る
- [ ] Excel を取り込んだ後に止まり、CRS のファイルが無くなって作り直したとき、前の取り込みの記録が残らない
- [ ] HTML の指摘を `/xddp-crs-view {CR}` に貼り付けて、レビューファイルに入る
- [x] CR-2026-910 の CRS で作り、**実際の Excel で開いて**文が切れないことを人が見る（2026-12-24 に人が確認）
- [ ] 実際の Excel で開いて保存しただけでは「直された」にならない（openpyxl での保存し直しは unittest で確認済み）
- [ ] openpyxl の無い Python で、⚠️ を出して HTML だけで進み、案内に Excel の行が出ない。Excel が無ければ、直されたかの確認では ⚠️ を出さない
- [x] `make test` と同じ内容（全 unittest と refcheck。2026-12-25）
- [ ] `make smoke-full PHASE=03`
- [ ] CLAUDE.md の記述と整合する。特定ドメインへの偏りが無い

---

## 6. レビュー

AIレビュー結果: [plans/review/PLAN-20261223-crs-review-readability-review.md](review/PLAN-20261223-crs-review-readability-review.md)

---

## 7. 承認

| 項目 | 内容 |
|---|---|
| 承認者 | tsuna44 |
| 承認日 | 2026-12-24 |
| 備考 | 実装の記録（2026-12-24）: 3.1・3.2 と、その分の README・CLAUDE.md（3.10 の `crs_md2excel.py`・`/xddp-md2excel` の行、`work/` の表、置き場所の説明）を実装した。3.3〜3.9 と 3.10 の残りは未実装。それまでの間、`regenerate-crs-excel.md`・`xddp-md2excel/SKILL.md` には stdout の ⚠️（退避・文が切れる行）を人に示す指示が無い。承認後の修正（2026-12-24、人の了解済み）: 実装済みの PLAN-20261223-step-entry-and-resume に合わせ、3.5 のゲートの変更前・変更後、取り消す名前、単位の表を直した。承認後の修正（2026-12-25、人の了解済み）: 3.5 の取り込みの記録から `--inputs` を外し、3.6 に「## 2.」の Case A の変更を足した。続けて、5回目のレビューの #21（ID 指定で該当なしのときも止まらない）・#22（`excel-import` を飛ばす判定に使わない）を 3.5・3.6・5章に反映した。実装の記録（2026-12-25）: 3.3〜3.9 と 3.10 の残りを実装した。プランの文との違いは、3.5 の Step B1.9 で、`ENTRY_ACTION` の条件が Excel の確認だけに掛かることが分かるように文を足したことと、`regenerate-crs-excel.md` の「成果物の位置付け」に HTML を足したこと。5章の未チェックの項目は、スキルを通した確認が要るもの |
