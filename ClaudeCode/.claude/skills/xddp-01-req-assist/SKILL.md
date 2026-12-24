---
name: xddp-01-req-assist
description: XDDP 工程1 要求書作成支援: 開発モードに種別のある CR（例: defect＝不具合の修正）で、入力（不具合報告等）から AI が見立てを書き、人と会話しながら母体を調べ（観測のための一時的な変更・ビルドは人が了解したものだけ AI が行う）、原因を人が確定したらまとめ、人と対策の方向性を決め、AI レビューと人の確定の後に要求書（REQ）を下書きする。途中で止めても再実行で続きから始められる。人が REQ を仕上げて工程1を完了にする。「不具合の原因を調べて」「調査の続きをして」「要求書の下書きを作って」「req-assist して」などで起動する。
argument-hint: "[CR番号]"
---

You are orchestrating **XDDP Step 01 — Requirements Assist（要求書作成支援）**.

**Arguments:** $ARGUMENTS = [CR_NUMBER]（省略可）。CR 番号の後に置く語は無い。どこから始めるかは対話で尋ねる。

---

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## CR Resolution" with $ARGUMENTS → let `CR`, `REST_ARGS`.
Let `TODAY` = today's date (YYYY-MM-DD).

(xddp.config.md lookup done in xddp-common/SKILL.md; reuse WORKSPACE_ROOT, XDDP_DIR, REPOS_MAP, DEVELOPMENT_MODE.)
Let `CR_PATH` = `{WORKSPACE_ROOT}/{XDDP_DIR}/{CR}`.
Let `RA` = `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-01-req-assist/scripts/xddp_req_assist.py`
（以下 `{RA} {サブコマンド}` は Bash で `{RA} {サブコマンド} --workspace-root {WORKSPACE_ROOT} --cr-path {CR_PATH} …` を実行する意味。出力は JSON）。

本スキルは種別名で分岐しない。種別ごとに違う値（入力・報告のパス、調査エージェント、報告の種別、REQ に必ず置く小見出し、
直すかどうかの決まった値と引き継ぎの値）はすべて `info` から受け取る。

会話（2b・2d）はこのスキル自身が人と行う。母体の変更とコマンドの実行は、中身を示して人が会話で了解したものだけ行う。
原因の確定とすべての判断は人が行う。

## Step 0: Resolve the kind

### Refresh Info

Run `{RA} info` → 出力の各キーを同じ名前の変数にする（`KIND`・`ASSIST_AGENT`・`DOCUMENT_TYPE`・`INPUT_FILE`・`REPORT_FILE`・
`REPORT_TEMPLATE_FILE`・`FLOW_FILE`・`FLOW_TEMPLATE_FILE`・`HISTORY_FILE`・`DETAIL_FILES`・`TRIALS_DIR`・`TRIAL_FILES`・`WORK_DIR`・
`REFS_DIR`・`REFERENCE_DOCS_READABLE`・`REFERENCE_DOCS_LARGE`・`KNOWLEDGE`・`TIDY_SUGGEST_LINES`・`REVIEW_OUTPUT_FILE`・`REQ_FILE`・
`REQ_REQUIRED`・`STOP_DECISION`・`CASE_FILE`・`CASE_TEMPLATE_FILE`・`WARNINGS`）。
- If the script is not found: tell the user to run `setup.sh` and stop.
- 終了コード 1（この CR の開発モードに対応する種別の定義の誤り）: 出力の `errors` を表示して停止する。
- `WARNINGS` が空でなければ、各行を ⚠️ で表示して続ける（同じ警告は1回の実行で1度だけ示す）。
- `KIND` が null なら「この開発モード（{DEVELOPMENT_MODE}）には要求書作成支援がありません。`REQ-{CR}.md` を直接編集してください」と伝えて停止する。

Let `REPO_PATHS` = `REPOS_MAP` の全 repo を `{repo}: {WORKSPACE_ROOT からの絶対パス}` の一覧にしたもの
（原因の場所は工程1の時点では絞れないため、全 repo を渡す）。
Let `REQ_TEMPLATE_FILE` = `~/.claude/skills/xddp-01-init/templates/01_req-template.md`.
Let `ASSIST_PARAMS` =
  CR_NUMBER: {CR}
  CR_PATH: {CR_PATH}
  INPUT_FILE: {INPUT_FILE}
  REFERENCE_DOCS_READABLE: {REFERENCE_DOCS_READABLE}
  REFERENCE_DOCS_LARGE: {REFERENCE_DOCS_LARGE}
  REPORT_FILE: {REPORT_FILE}
  TEMPLATE_FILE: {REPORT_TEMPLATE_FILE}
  FLOW_FILE: {FLOW_FILE}
  FLOW_TEMPLATE_FILE: {FLOW_TEMPLATE_FILE}
  HISTORY_FILE: {HISTORY_FILE}
  DETAIL_FILES: {DETAIL_FILES}
  TRIAL_FILES: {TRIAL_FILES}
  KNOWLEDGE: {KNOWLEDGE}
  REPO_PATHS: {REPO_PATHS}
  TODAY: {TODAY}
Let `REVIEW_REFERENCE_FILES` = [{INPUT_FILE}, {REFERENCE_DOCS_READABLE の各パス}, {FLOW_FILE}（あれば）, {HISTORY_FILE}（あれば）,
{DETAIL_FILES の各パス}, {TRIAL_FILES の各パス}]（`REFERENCE_DOCS_LARGE` は渡さない。報告の §10 の記述で見る）。

以下で「`info` を取り直す」は、この「### Refresh Info」をもう一度行うこと（2b で作った詳細ファイル・試行・参照資料を後の Step に渡すため）。

## Step 0.5: Choose where to start

Run `{RA} state` → let `STATE`（出力の JSON）。
- `STATE.warnings` があれば ⚠️ で示す。
- `STATE.changes_counts` の `ledger`・`unrecorded`・`not_cleaned` のどれかが1以上なら、件数を示す
  （「試行で入れた一時的な変更が片付いていません: {ledger} 件／台帳に無い変更: {unrecorded} 件／台帳で片付け済みなのに残る変更: {not_cleaned} 件。片付けは人が行います」）。
- `STATE.ask` が false（S0）: `START` = Step 1。
- それ以外: 今の状態（`STATE.state`。下の表）を一言で示し、`STATE.options` の `label` を選択肢にして、どこから始めるかを尋ねる。
  `STATE.stop_decided` が true のときは、選択肢は「検討に戻る（直すかを決め直す）」と中止だけになる。

| `STATE.state` | 示す言葉 |
|---|---|
| S1 | 報告がありません（REQ か試行だけがある） |
| S2 | 見立て済み |
| S3 | 調査中 |
| SH | 保留（再発の監視） |
| S4 | まとめ済み（方向性は未決定） |
| S5 | 方向性の検討済み（未確定） |
| S6 | 判断を確定済み |
| RQ | REQ を下書き済み |

選んだ `id` で次のとおり始める（`START`）。
| `id` | 始める所 |
|---|---|
| `outline` | Step 1（その後 Step 2a。見立てのやり直し） |
| `investigate`・`investigate_continue`・`investigate_back` | Step 2b |
| `conclude` | Step 2c |
| `direction`・`direction_continue`・`direction_back` | Step 2d |
| `review` | Step 3 |
| `reconfirm` | Step 4 |
| `draft` | Step 5 |
| `abort` | 何も変えずに停止する |
| `stop` | `/xddp-abort {CR}` を案内して停止する |
| `handoff` | `~/.claude/skills/xddp-01-req-assist/dialogue.md` を読み、「## 引き継ぎ」を 1. から行う |

フェーズのベースライン: `START` が Step 1 か、`{CR_PATH}/.phase-baseline-1.json` が無いときだけ、
Read `~/.claude/skills/xddp-common/procedures/snapshot-phase-baseline.md`, apply "## Snapshot Phase Baseline" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 1
（調査が複数のセッションにまたがっても、Step 4 のレビューブリーフに調査の全体の差分が出るようにするため、途中から始めるときは取り直さない。）

`START` より前の Step は飛ばす。

## Entry Checks

2b・2c・2d・Step 3 に入る前に行う共通の手順。呼び出し元が `CLEAR`（確定の印を外すか）・`TIDY`（整理するか）・`DELIM`（history に足す区切り。無ければ省く）を渡す。
1. `CLEAR` のとき: Run `{RA} clear-confirm`。終了コードが 0 でなければ stderr を示して停止する。
2. Run `{RA} state` → `STATE` を取り直す。`TIDY` のときで `STATE.untidied` が true なら、`dialogue.md`「## 整理」に従って整理する
   （`~/.claude/skills/xddp-01-req-assist/dialogue.md` をまだ読んでいなければ読む）。
3. `DELIM` があれば: `HISTORY_FILE` が無ければ `{RA} baseline` で作る。`HISTORY_FILE` の末尾に `## {DELIM}（{YYYY-MM-DD HH:MM}）` を Edit で足す。

## Step 1: Check the input

Run `{RA} check-input` → `exists`・`unfilled_sections`（終了コード 1 なら `errors` を表示して停止）。
- `exists` が false: 「入力ファイル {INPUT_FILE} がありません」と伝え、入力なしで続けるか尋ねる。続けないなら停止する。
- `unfilled_sections` が空でない: 未記入の節を示し、続けるか尋ねる（未記入でも人が続けると言えば続ける。未記入の点は見立ての質問になる）。続けないなら停止する。

`REPORT_FILE` があるとき（見立てのやり直し）:
1. 報告・流れの詳細・仮説の詳細（`REPORT_FILE`・`FLOW_FILE`・`DETAIL_FILES`）を上書きしてよいかを確かめる（上書きしないと答えたら停止する）。
   経緯（`HISTORY_FILE`）と試行ファイルは消さない（試行の番号は続く）。
2. `STATE.carryable_instructions` が空でなければ、一覧（原文と経緯の位置）で示し、引き継ぐ指示を人に選んでもらう（すべて／選んだものだけ／引き継がない）。
   Let `CARRIED_INSTRUCTIONS` = 選んだ指示（原文と元の `E-{n}`）。引き継がないなら空。
3. Let `REDO` = true。

## Step 2a: Outline

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 1, STATE: 🔄 進行中, DETAIL_STEP: `Step 2a: 見立て中`

1. Run `{RA} baseline`（調査の開始時の作業ツリーの変更と経緯のファイルのうち、無いものだけ作る）。`warnings` は ⚠️ で示して続ける。終了コードが 0 でなければ stderr を示して停止する。
2. `REDO` のとき: `HISTORY_FILE` の末尾に `## 見立てのやり直し（{YYYY-MM-DD HH:MM}）` を足す。`CARRIED_INSTRUCTIONS` が空でなければ、
   続けて `{RA} state` の `history_next_entry` の番号で区分 `AI` の記録を1件書く（「引き継ぐ指示を人が選んだ:」と、選んだ指示の原文と元の `E-{n}` を引用する）。
3. `CASE_FILE` が null でなければ Run `{RA} case-search`（過去の不具合事例の候補）→ Let `CASE_CANDIDATES` = 出力の `file`。`warnings` は ⚠️ で示して続ける。
   `CASE_FILE` が null・スクリプトが 0 以外で終わったときは `CASE_CANDIDATES` を空にする（失敗なら ⚠️ を示して続ける）。
   Use the **Agent tool** with `subagent_type={ASSIST_AGENT}` and pass:
   ```
   MODE: outline
   {ASSIST_PARAMS を展開}
   CARRIED_INSTRUCTIONS: {CARRIED_INSTRUCTIONS}（空なら行ごと省く）
   CASE_CANDIDATES: {CASE_CANDIDATES}（空なら行ごと省く）
   ```
4. After the agent: confirm `REPORT_FILE` exists. If not, report the error and stop.
5. Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/artifact_lint.py --files {REPORT_FILE}[,{FLOW_FILE}] --doc-type {DOCUMENT_TYPE}`
   （`FLOW_FILE` は在るときだけ渡す）。Mermaid の指摘があれば示し、指摘を添えて調査エージェントを `MODE: outline` でもう1回だけ起動して直させる。
   lint が見つからない・0 以外で終わった（指摘ではなく実行の失敗）ときは ⚠️ を示して続ける。
6. Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_progress.py history-add --cr-path {CR_PATH} --step 1 --text "要求書作成支援: 見立てを作成（{KIND}）"`
7. 見立ての要点（期待する動作と出どころ、流れの「推測」の段、仮説、質問）を短く示し、Step 2b に進む。

## Step 2b: Investigate in dialogue

1. Apply "## Entry Checks" with CLEAR: true, TIDY: true,
   DELIM: `調査の再開`（Step 0.5 で S4・S5・S6・RQ・SH から入るとき、Step 4 で「調査に戻る」を選んだとき）／無し（それ以外）。
2. SH（保留）から入るとき: 報告の §6 を決まった文「（2c・2d で書く）」の1行に戻し、保留の文にあった「再発したときに取りたい情報」を §5 の「次の一手」に移す。
   入力（`INPUT_FILE`）と `REFS_DIR` に足された情報を先に読む。
3. Read `~/.claude/skills/xddp-01-req-assist/dialogue.md`. 「## 2b」に従って人と会話する。
   Progress Update の詳細ステップは `Step 2b: 調査中（会話）`（観測待ちで止めるときは `Step 2b: 観測待ち（T-{n}）`）。
4. 会話の終わり方で分ける:
   - 人が「まとめて」: Step 2c へ。
   - 人が「保留」: 下の「### Hold」へ。
   - 人が止める: 「## 2b」の終え方に従って止める。

### Hold

1. `dialogue.md`「## 整理」に従って整理する。
2. 報告の §6 を「未特定（保留）」で始まる文にし、再発したときに取りたい情報（ログ・条件・観測する箇所）を書く。
3. Read `~/.claude/skills/xddp-common/procedures/record-defect-case.md`, apply "## Record Defect Case" with:
   WORKSPACE_ROOT: {WORKSPACE_ROOT}, CR_PATH: {CR_PATH}, TODAY: {TODAY}, STATUS: `未完・保留`, PART: all, COMMIT_HINT: true
   （保留の CR はクローズされないまま長く残りうるため、次に似た不具合が起きたときに見つけられるよう、ここで昇格を尋ねる。再発して調査を続け、
   もう一度保留・まとめに来たら書き直す）。
4. Run `{RA} changes` → 下の「## Show Temporary Changes」に従って一覧を示す。監視は長くなりうるので、片付けるよう案内する。
5. Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
   CR_PATH: {CR_PATH}, STEP_NUM: 1, STATE: 🔄 進行中, DETAIL_STEP: `Step 2b: 保留（再発の監視）`
6. Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_progress.py history-add --cr-path {CR_PATH} --step 1 --text "要求書作成支援: 原因を特定できず保留（再発の監視）"`
7. 再発したら、新しい情報（ログ・条件）を入力か `REFS_DIR` に足して `/xddp-01-req-assist {CR}` を再実行すること、監視をやめて取りやめるときは `/xddp-abort {CR}` を使うことを伝えて停止する。

## Step 2c: Conclude

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 1, STATE: 🔄 進行中, DETAIL_STEP: `Step 2c: まとめ中`

1. Apply "## Entry Checks" with CLEAR: true, TIDY: true,
   DELIM: `まとめのやり直し`（Step 0.5 で S4・S5 から「まとめから」で入るとき）／無し（それ以外）。
   2b から来たときは、整理していなくても `dialogue.md`「## 整理」に従ってここで整理する。
2. Run `{RA} state` → `STATE.confirmed_hypotheses` が空なら、2c に進まず「確定した仮説がありません」と伝え、「調査を続ける（2b）／保留にする」を尋ねる。
3. Run `{RA} changes` → 「## Show Temporary Changes」に従って一覧を示す（止めない）。
4. `info` を取り直す。Use the **Agent tool** with `subagent_type={ASSIST_AGENT}` and pass:
   ```
   MODE: conclude
   {ASSIST_PARAMS を展開}
   ```
5. Run `{RA} state`:
   - `conclusion_ready` が true: `HISTORY_FILE` の末尾に `## まとめ（{YYYY-MM-DD HH:MM}）` を足し、
     Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_progress.py history-add --cr-path {CR_PATH} --step 1 --text "要求書作成支援: 調査をまとめた"`。
     まとめの要点（原因と根拠・期待する動作・横展開候補）を示して Step 2d へ。
   - false: 区切りを足さず、⚠️ で欠け（§6・§7 の決まった文の残り、§6 の保留の文、§9 の欠けた行）を示し、「まとめをやり直す（2c）／調査に戻る（2b）」を尋ねる。

## Step 2d: Decide the direction in dialogue

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 1, STATE: 🔄 進行中, DETAIL_STEP: `Step 2d: 対策の方向性の検討中`

1. Apply "## Entry Checks" with CLEAR: true, TIDY: true,
   DELIM: `方向性の検討の再開`（Step 0.5 で S5・S6・RQ から入るとき、Step 4 で「検討に戻る」を選んだとき）／無し（2c から来たとき・S4 から入るとき）。
2. Read `~/.claude/skills/xddp-01-req-assist/dialogue.md`. 「## 2d」に従って人と会話する。
3. 会話の終わり方で分ける（「## 2d」の 6.・7.）:
   - 直すかどうかが `STOP_DECISION.stop_answer`: 記録して整理し、`/xddp-abort {CR}` を案内して停止する（AI レビューは行わない）。
   - 直すかどうかが `STOP_DECISION.handoff_answer`: 記録して整理し、`dialogue.md`「## 引き継ぎ」に進む（AI レビューは行わない）。
   - 5項目の答えがそろい、人がこの答えで検討を終えると言った: `HISTORY_FILE` の末尾に `## 方向性の検討の終わり（{YYYY-MM-DD HH:MM}）` を足し、
     Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_progress.py history-add --cr-path {CR_PATH} --step 1 --text "要求書作成支援: 対策の方向性の検討を終えた"`。
     続けて Step 3 に進むか、ここで止めるか（次の再実行で「レビューから」を選べる）を尋ねる。
   - 答えがそろわないまま止める: 区切りを足さずに整理して止める。

## Step 3: AI review

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 1, STATE: 🔄 進行中, DETAIL_STEP: `Step 3: AIレビュー中`

Apply "## Entry Checks" with CLEAR: false, TIDY: true. `info` を取り直す。

Read `~/.claude/skills/xddp-common/procedures/review-loop.md`, apply "## Review Loop" with:
  DOCUMENT_TYPE: {DOCUMENT_TYPE}
  NEXT_DOCUMENT_TYPE: REQ
  CONFIG_KEY: REVIEW_MAX_ROUNDS.{DOCUMENT_TYPE}
  TARGET_FILE: {REPORT_FILE}
  REFERENCE_FILES: {REVIEW_REFERENCE_FILES}
  REVIEW_OUTPUT_FILE: {REVIEW_OUTPUT_FILE}
  FIXER_AGENT: {ASSIST_AGENT}
  FIXER_PARAMS:
    MODE: fix
    {ASSIST_PARAMS を展開}
    REVIEW_FILE: {REVIEW_OUTPUT_FILE}
  PROGRESS_CR_PATH: {CR_PATH}
  PROGRESS_STEP_NUM: 1

修正役が最後のメッセージで「人の判断が要る指摘」を返したら、Step 4 で示すために控えておく。

## Step 4: Human confirmation

1. Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
   CR_PATH: {CR_PATH}, STEP_NUM: 1, STATE: 🔄 進行中, DETAIL_STEP: `Step 4: 確定待ち`
2. `info` を取り直す。Read `~/.claude/skills/xddp-common/procedures/human-review-gate.md`, apply "## Human Review Gate" with:
   CR_PATH: {CR_PATH}
   STEP_NUM: 1
   STEP_LABEL: Step 4
   ARTIFACTS_TEXT:（展開済みの箇条書き。あるものだけ）
     - `{REPORT_FILE}`（判断の答えを含む報告）
     - `{FLOW_FILE}`（流れの詳細）
     - `{HISTORY_FILE}`（経緯）
     - `{DETAIL_FILES の各パス}`（仮説の詳細）
     - `{TRIAL_FILES の各パス}`（試行）
     - `{REVIEW_OUTPUT_FILE}`（AI レビュー結果）
   INTRO_NOTE: 報告を確認してください。直す場合は直接編集してください。この後、判断を確定するかを尋ねます。
   → let `CHANGED`.
   （`REVISE_COMMAND` は渡さない。報告の修正は報告の直接編集か、本スキルの再実行で行う。）
3. If `CHANGED` = true:
   Let `last_round` = `REVIEW_OUTPUT_FILE` の「レビュー回数」の値（ファイルが無ければ 0）。
   Read `~/.claude/skills/xddp-common/procedures/final-review-pass.md`, apply "## Final Review Pass" with:
     DOCUMENT_TYPE: {DOCUMENT_TYPE}
     NEXT_DOCUMENT_TYPE: REQ
     TARGET_FILE: {REPORT_FILE}
     REFERENCE_FILES: {REVIEW_REFERENCE_FILES}
     REVIEW_ROUND: {last_round + 1}
     OUTPUT_FILE: {REVIEW_OUTPUT_FILE}
   指摘は示すだけで、修正役は呼ばない。
4. 報告の §9 の全項目（項目・選択・人の答え）と、Step 3 と最終レビューの指摘の要点を一覧で示す
   （`➖ 対応不要` のうち理由が「人の判断が要る」もの、次工程受け取り可否の ⚠️ のうち「Step 4 で人に示す」もの、修正役が返した「人の判断が要る指摘」を含む）。
   「すべて確定／検討に戻る（2d）／調査に戻る（2b）」を尋ねる（答えのある項目を1つずつ尋ね直さない）。
5. 「すべて確定」: Run `{RA} confirm --today {TODAY}`。
   - 終了コード 0: Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_progress.py history-add --cr-path {CR_PATH} --step 1 --text "要求書作成支援: 判断を確定"`。Step 5 へ。
   - 終了コード 1: `errors` を示し、確定せずに「検討に戻る（2d）／調査に戻る（2b）」を尋ねる。
   - スクリプトが見つからない等: stderr を示して停止する（確定の印を Edit で代わりに書かない）。
6. 「検討に戻る」: Step 2d へ（Entry Checks が確定の印を外す）。「調査に戻る」: Step 2b へ。

## Step 5: Draft the REQ

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 1, STATE: 🔄 進行中, DETAIL_STEP: `Step 5: 要求書下書き中`

`info` を取り直す。
Let `DRAFT_PARAMS` =
  CR_NUMBER: {CR}
  CR_PATH: {CR_PATH}
  TODAY: {TODAY}
  INPUT_FILE: {INPUT_FILE}
  REFERENCE_DOCS_READABLE: {REFERENCE_DOCS_READABLE}
  REPORT_FILE: {REPORT_FILE}
  DETAIL_FILES: {DETAIL_FILES}
  FLOW_FILE: {FLOW_FILE}
  REPORT_TEMPLATE_FILE: {REPORT_TEMPLATE_FILE}
  REQ_TEMPLATE_FILE: {REQ_TEMPLATE_FILE}
  REQ_REQUIRED: {REQ_REQUIRED}
  OUTPUT_FILE: {REQ_FILE}

1. If `REQ_FILE` exists: 上書きするか尋ねる。
   - 上書きする: 2. へ。
   - 上書きしない: 下書きを飛ばし、4. の `check-draft` だけを既存の REQ に実行する。欠け・残りがあれば一覧を示し、その箇所だけを
     下書きエージェント（`MODE: fix`）で足すか尋ねる（人が書いた REQ に足すかは人が決める）。足すなら 5. を行い、足さないなら一覧を ⚠️ で示して Step 6 へ進む。
2. Use the **Agent tool** with `subagent_type=xddp-req-draft-agent` and pass:
   ```
   MODE: create
   {DRAFT_PARAMS を展開}
   ```
3. After the agent: confirm `REQ_FILE` exists. If not, report the error and stop.
4. Run `{RA} check-draft` → let `CHECK_DRAFT_RESULT`（出力の JSON）。終了コード 0 なら Step 6 へ。
   終了コード 1 で `errors` が空でなければ、`errors` を表示して停止する。`missing` か `placeholders` があれば 5. へ。
5. Use the **Agent tool** with `subagent_type=xddp-req-draft-agent` and pass:
   ```
   MODE: fix
   {DRAFT_PARAMS を展開}
   CHECK_DRAFT_RESULT: {CHECK_DRAFT_RESULT}
   ```
   その後 4. の `check-draft` をもう一度だけ実行する。まだ欠け・残りがあれば、一覧を ⚠️ で示して Step 6 へ進む（直すのは1回まで）。

Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_progress.py history-add --cr-path {CR_PATH} --step 1 --text "要求書作成支援: REQ-{CR}.md を下書き"`

## Step 6: Hand over to the human

1. Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
   CR_PATH: {CR_PATH}, STEP_NUM: 1, STATE: 🔄 進行中, DETAIL_STEP: `要求書下書き済み・要編集`,
   ARTIFACT_LINK: `[REQ-{CR}.md](01_requirements/REQ-{CR}.md)`
2. progress.md の「## 次に実行すべきコマンド」を `/xddp-02-analysis {CR}` に書き換える（Edit）。
   `## 備考・メモ` の工程1の案内文（`ℹ️ 工程1:` で始まる行）を次の文言に置き換える:
   `ℹ️ 工程1: REQ-{CR}.md は /xddp-01-req-assist が調査報告の確定した判断から下書きしたものです。内容を仕上げ、終わったら /xddp-02-analysis {CR} を実行してください（始めに編集が終わったかを確認し、工程1を ✅ 完了 にします）。`
3. Run `{RA} changes` → 「## Show Temporary Changes」に従って一覧を示し、残っていれば progress.md の `## 備考・メモ` に次の行を足す
   （Edit。同じ書き出しの行が既にあれば置き換える。片付けた後の削除は人）:
   - `ledger` があれば: `⚠️ 工程1: 試行で入れた一時的な変更が {件数} 件片付いていません（{TRIALS_DIR} の試行ファイル）。工程2以降へ進む前に片付けてください。`
   - `unrecorded` があれば: `⚠️ 工程1: 作業ツリーに、調査の開始後に変わった試行の台帳に無いファイルが {件数} 件あります（試行に由来するかは確かめていません）。工程2以降へ進む前に確かめてください。`
   - `not_cleaned` があれば: `⚠️ 工程1: 試行の台帳で片付け済みの変更のうち {件数} 件が、まだ作業ツリーか調査の開始後のコミットに残っています。`
4. Read `~/.claude/skills/xddp-common/procedures/record-defect-case.md`, apply "## Record Defect Case" with:
   WORKSPACE_ROOT: {WORKSPACE_ROOT}, CR_PATH: {CR_PATH}, TODAY: {TODAY}, STATUS: （空）, PART: write, COMMIT_HINT: false
   （事例の下書き。方式と確認の結果は `xddp-close` で足して昇格を尋ねる）。
5. Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_profile.py list --workspace-root {WORKSPACE_ROOT}` → 使える CR プロファイルの一覧。
6. Tell the user（日本語）:
   - `{REQ_FILE}` を調査報告の確定した判断から下書きした。内容を仕上げ、終わったら `/xddp-02-analysis {CR}` を実行する（始めに編集が終わったかを確認し、工程1を ✅ 完了 にする）。
   - `REQ_REQUIRED` の各小見出し（`{section}` の中の「{heading}」）は消さずに仕上げる。「対策の方向性」は工程5 の方式検討の制約になる。Step 5 で欠け・残りが直らなかった場合はその一覧。
   - 直す箇所の数（§6 の原因の箇所 + §9 の D-4 で直すと決めた横展開の箇所）と CR プロファイルの一覧を示し、プロファイルを切り替える場合は工程2の前に `/xddp-set-profile {CR} {プロファイル名}` を実行するよう案内する。
   - 報告: `{REPORT_FILE}`、AI レビュー結果: `{REVIEW_OUTPUT_FILE}`。報告の母体コードの読みは工程4（スペックアウト）の代わりにはならない。
     §6 の原因の箇所のシンボルと、D-4 で直すと決めた横展開の箇所のシンボルを、`/xddp-04-specout {CR} {ENTRY_POINTS...}` に渡せる候補として示す。
   - 3. の一時的な変更が残っていれば、工程2以降へ進む前に片付けるよう案内する（片付けの責任は人。AI に頼んでもよい）。
   - 4. で事例の下書き（`CASE_FILE`）を作ったら、そのパスと、`/xddp-close` で方式と確認の結果を足して昇格を尋ねることを伝える。

## Show Temporary Changes

`{RA} changes` の出力の示し方（止めない）。スクリプトが見つからない・終了コードが 0 でないときは「⚠️ 試行の一時的な変更の一覧を出せませんでした（{stderr の要点}）」と示して続ける。
- `ledger`（台帳で片付けが「未」の行）・`unrecorded`（台帳に無い変更）・`not_cleaned`（台帳で「済」なのに残る変更）を、それぞれ repo・ファイル・試行で一覧にする。
- `maybe_cleaned` があれば「片付けたなら台帳を『済』にしてください。別のブランチにコミットしていないかも確かめてください」を添えて示す。
- `unverified` があれば、行ごとの `note` を添えて示す（「台帳を直す前に、コミットしていないかを確かめてください」）。
- `warnings` を ⚠️ で示す。`baseline_changed` に1以上の repo があれば「調査の開始時に既に変更のあったファイル {件数} 件は、台帳に無い変更を検出できません」を添える。
