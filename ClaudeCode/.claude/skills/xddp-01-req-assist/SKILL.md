---
name: xddp-01-req-assist
description: XDDP 工程1 要求書作成支援: 開発モードに種別のある CR（例: defect＝不具合の修正）で、入力（不具合報告等）から AI が母体を調べて報告を書き、AI レビューの後に人が判断を記録し、その判断から要求書（REQ）を下書きする。人が REQ を仕上げて工程1を完了にする。「不具合の原因を調べて」「要求書の下書きを作って」「req-assist して」などで起動する。
argument-hint: "[CR番号]"
---

You are orchestrating **XDDP Step 01 — Requirements Assist（要求書作成支援）**.

**Arguments:** $ARGUMENTS = [CR_NUMBER]（省略可）。CR 番号の後に置く語は無い。やり直しの選択は対話で尋ねる。

---

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## CR Resolution" with $ARGUMENTS → let `CR`, `REST_ARGS`.
Let `TODAY` = today's date (YYYY-MM-DD).

(xddp.config.md lookup done in xddp-common/SKILL.md; reuse WORKSPACE_ROOT, XDDP_DIR, REPOS_MAP, DEVELOPMENT_MODE.)
Let `CR_PATH` = `{WORKSPACE_ROOT}/{XDDP_DIR}/{CR}`.

本スキルは種別名で分岐しない。種別ごとに違う値（入力・報告のパス、調査エージェント、報告の種別、REQ に必ず置く小見出し、
中止に進む判断）はすべて Step 0 の `info` から受け取る。

## Step 0: Resolve the kind

Run via Bash:
`PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-01-req-assist/scripts/xddp_req_assist.py info --workspace-root {WORKSPACE_ROOT} --cr-path {CR_PATH}`
→ 出力の各キーを同じ名前の変数にする（`KIND`・`ASSIST_AGENT`・`DOCUMENT_TYPE`・`INPUT_FILE`・`REPORT_FILE`・
`REPORT_TEMPLATE_FILE`・`DETAIL_DIR`・`REVIEW_OUTPUT_FILE`・`REQ_FILE`・`REQ_REQUIRED`・`STOP_DECISION`・`REFERENCE_DOCS`・`WARNINGS`）。
- If the script is not found: tell the user to run `setup.sh` and stop.
- 終了コード 1（この CR の開発モードに対応する種別の定義の誤り）: 出力の `errors` を表示して停止する。
- `WARNINGS` が空でなければ、各行を ⚠️ で表示して続ける。
- `KIND` が null なら「この開発モード（{DEVELOPMENT_MODE}）には要求書作成支援がありません。`REQ-{CR}.md` を直接編集してください」と伝えて停止する。

Let `REPO_PATHS` = `REPOS_MAP` の全 repo を `{repo}: {WORKSPACE_ROOT からの絶対パス}` の一覧にしたもの
（原因の場所は工程1の時点では絞れないため、全 repo を渡す）。
Let `REQ_TEMPLATE_FILE` = `~/.claude/skills/xddp-01-init/templates/01_req-template.md`.
Let `ASSIST_PARAMS` =
  CR_NUMBER: {CR}
  CR_PATH: {CR_PATH}
  INPUT_FILE: {INPUT_FILE}
  REFERENCE_DOCS: {REFERENCE_DOCS}
  REPORT_FILE: {REPORT_FILE}
  DETAIL_DIR: {DETAIL_DIR}
  TEMPLATE_FILE: {REPORT_TEMPLATE_FILE}
  REPO_PATHS: {REPO_PATHS}
  TODAY: {TODAY}
Let `REVIEW_REFERENCE_FILES` = [{INPUT_FILE}, {REFERENCE_DOCS の各パス}, {DETAIL_DIR}/ (all .md, if exists)].

## Step 0.5: Choose where to start

- `REPORT_FILE` も `REQ_FILE` も無い: `START` = Step 1。
- どちらかがある: どこからやり直すかを尋ねる。選択肢はある成果物で絞る:
  - 報告が無い: 「調査から（Step 1）／中止」
  - 報告があり、報告の判断節のすべての項目に人の答えが記録され、かつ `STOP_DECISION.item` の項目の答えが `STOP_DECISION.stop_answer` でない:
    「調査から（Step 1）／判断から（Step 4）／下書きだけ（Step 5）／中止」
  - それ以外で報告がある: 「調査から（Step 1）／判断から（Step 4）／中止」
  「中止」なら何も変えずに停止する。それ以外は `START` = 選んだ Step。
- 「調査から」を選んだときは、既存の報告・詳細ファイルを上書きしてよいかを併せて確かめる（上書きしないと答えたら停止する）。

Read `~/.claude/skills/xddp-common/procedures/snapshot-phase-baseline.md`, apply "## Snapshot Phase Baseline" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 1
（Step 4 のゲートのレビューブリーフが今回の実行の差分を出すため。`START` によらず、選んだ Step を始める前に1回だけ行う。）

`START` より前の Step は飛ばす。

## Step 1: Check the input

Run via Bash:
`PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-01-req-assist/scripts/xddp_req_assist.py check-input --workspace-root {WORKSPACE_ROOT} --cr-path {CR_PATH}`
→ `exists`・`unfilled_sections`（終了コード 1 なら `errors` を表示して停止）。
- `exists` が false: 「入力ファイル {INPUT_FILE} がありません」と伝え、入力なしで続けるか尋ねる。続けないなら停止する。
- `unfilled_sections` が空でない: 未記入の節を示し、続けるか尋ねる（未記入でも人が続けると言えば続ける。未記入の点は Step 4 の判断で尋ねられる）。続けないなら停止する。

## Step 2: Investigate

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 1, STATE: 🔄 進行中, DETAIL_STEP: `Step 2: 調査中`

Use the **Agent tool** with `subagent_type={ASSIST_AGENT}` and pass:
```
MODE: create
{ASSIST_PARAMS を展開}
```
After the agent: confirm `REPORT_FILE` exists. If not, report the error and stop.
Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_progress.py history-add --cr-path {CR_PATH} --step 1 --text "要求書作成支援: 調査報告を作成（{KIND}）"`

## Step 3: AI review

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 1, STATE: 🔄 進行中, DETAIL_STEP: `Step 3: AIレビュー中`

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

## Step 4: Human decision

1. Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
   CR_PATH: {CR_PATH}, STEP_NUM: 1, STATE: 🔄 進行中, DETAIL_STEP: `Step 4: 判断待ち`
2. `REPORT_FILE` の判断節の項目を1つずつ人に尋ねる（項目・案・関係する節〔原因・対策案・横展開候補〕の要点を示す）。
   答えはそのまま報告の判断節の「人の答え」に記録する（SKILL が Edit で書く。答えを要約・言い換えしない）。
   入力の未記入の節があった場合は、その点も併せて尋ねて記録する。
3. `STOP_DECISION.item` の項目は、2. で自由記述で尋ねず、`{STOP_DECISION.stop_answer}` と「進める」の2つの選択肢で尋ねる
   （理由・条件は選択の後に自由記述で聞き、判断節に併せて記録する）。選ばれた値が `STOP_DECISION.stop_answer` と完全に一致するときだけ中止に進む
   （答えの意味を判定しない）。`stop_answer` が選ばれたら、答えを記録し、`/xddp-abort {CR}` を案内して停止する
   （工程1は 🔄 進行中・`Step 4: 判断待ち` のまま）。
4. Read `~/.claude/skills/xddp-common/procedures/human-review-gate.md`, apply "## Human Review Gate" with:
   CR_PATH: {CR_PATH}
   STEP_NUM: 1
   STEP_LABEL: Step 4
   ARTIFACTS_TEXT:（展開済みの箇条書き）
     - `{REPORT_FILE}`（判断の記録を含む報告の要約）
     - `{DETAIL_DIR}/`（詳細ファイル。あれば）
     - `{REVIEW_OUTPUT_FILE}`（AI レビュー結果）
   INTRO_NOTE: 判断の記録を含む報告を確認してください。答えを直す場合は報告を直接編集してください。
   → let `CHANGED`.
   （`REVISE_COMMAND` は渡さない。報告の修正は報告の直接編集か、本スキルの再実行〔Step 0.5〕で行う。）
5. If `CHANGED` = true:
   Let `last_round` = `REVIEW_OUTPUT_FILE` の「レビュー回数」の値（ファイルが無ければ 0）。
   Read `~/.claude/skills/xddp-common/procedures/final-review-pass.md`, apply "## Final Review Pass" with:
     DOCUMENT_TYPE: {DOCUMENT_TYPE}
     NEXT_DOCUMENT_TYPE: REQ
     TARGET_FILE: {REPORT_FILE}
     REFERENCE_FILES: {REVIEW_REFERENCE_FILES}
     REVIEW_ROUND: {last_round + 1}
     OUTPUT_FILE: {REVIEW_OUTPUT_FILE}
   指摘は示すだけで、修正役は呼ばない。
6. Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
   CR_PATH: {CR_PATH}, STEP_NUM: 1, STATE: 🔄 進行中, DETAIL_STEP: `Step 5: 要求書下書き中`
Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_progress.py history-add --cr-path {CR_PATH} --step 1 --text "要求書作成支援: 判断を記録"`

## Step 5: Draft the REQ

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 1, STATE: 🔄 進行中, DETAIL_STEP: `Step 5: 要求書下書き中`

Let `DRAFT_PARAMS` =
  CR_NUMBER: {CR}
  CR_PATH: {CR_PATH}
  TODAY: {TODAY}
  INPUT_FILE: {INPUT_FILE}
  REFERENCE_DOCS: {REFERENCE_DOCS}
  REPORT_FILE: {REPORT_FILE}
  DETAIL_DIR: {DETAIL_DIR}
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
4. Run via Bash:
   `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-01-req-assist/scripts/xddp_req_assist.py check-draft --workspace-root {WORKSPACE_ROOT} --cr-path {CR_PATH}`
   → let `CHECK_DRAFT_RESULT`（出力の JSON）。終了コード 0 なら Step 6 へ。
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
   `ℹ️ 工程1: REQ-{CR}.md は /xddp-01-req-assist が調査報告の判断から下書きしたものです。内容を仕上げ、終わったら本ファイルの工程1のステータスを手動で ✅ 完了 に更新してください。`
3. Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_profile.py list --workspace-root {WORKSPACE_ROOT}` → 使える CR プロファイルの一覧。
4. Tell the user（日本語）:
   - `{REQ_FILE}` を調査報告の判断から下書きした。内容を仕上げ、終わったら progress.md の工程1を ✅ 完了にして `/xddp-02-analysis {CR}` へ進む。
   - `REQ_REQUIRED` の各小見出し（`{section}` の中の「{heading}」）は消さずに仕上げる。Step 5 で欠け・残りが直らなかった場合はその一覧。
   - 報告の想定修正規模（報告にあれば）と CR プロファイルの一覧を示し、プロファイルを切り替える場合は工程2の前に `/xddp-set-profile {CR} {プロファイル名}` を実行するよう案内する。
   - 報告: `{REPORT_FILE}`、AI レビュー結果: `{REVIEW_OUTPUT_FILE}`。報告の母体コードの読みは工程4（スペックアウト）の代わりにはならない。報告のエントリポイントの候補は `/xddp-04-specout {CR} {ENTRY_POINTS...}` に渡せる。
