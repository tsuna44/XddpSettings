---
name: xddp-03-req
description: XDDP フェーズ1: 変更要求仕様書（CRS）を作成し、AIレビュー→修正ループを実施する。「変更要求仕様書を作って」「CRSを作成して」などで起動する。
argument-hint: "[CR番号]"
---

You are orchestrating **XDDP Step 03 — Create Change Requirements Specification**.

> The CRS you produce is the contract the entire team works from. Imprecision or missing traceability here costs weeks and erodes trust in every downstream artifact. Orchestrate with precision.

**Arguments:** $ARGUMENTS = [CR_NUMBER] (optional)

---

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## CR Resolution" with $ARGUMENTS → let `CR`, `REST_ARGS`.
Let `TODAY` = today's date (YYYY-MM-DD).

(xddp.config.md lookup done in xddp-common/SKILL.md; reuse WORKSPACE_ROOT, XDDP_DIR, DEVELOPMENT_MODE,
DOCS, REPOS_KEYS, IS_MULTI, CR_PROFILE.)
Let `CR_PATH` = `{WORKSPACE_ROOT}/{XDDP_DIR}/{CR}`.
Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Resolve Step Profile" with `CR_PATH`, `STEP: 3`
→ `MERGED_INTO_2`, `CRS_NEXT_DOC`.

## Step -1: CR_PROFILE Check

If `MERGED_INTO_2` = `true`:
  1. If `{CR_PATH}/03_change-requirements/CRS-{CR}.md` exists:
       Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
         CR_PATH: {CR_PATH}, STEP_NUM: 3, STATE: ⏭️ スキップ（工程2に統合）, DETAIL_STEP: `-`,
         ARTIFACT_LINK: `[CRS-{CR}.md](03_change-requirements/CRS-{CR}.md)`,
         NEXT_COMMAND: `/xddp-04-specout {CR}`
     Else（CRS 未生成＝工程2をまだ実行していない場合）:
       Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
         CR_PATH: {CR_PATH}, STEP_NUM: 3, STATE: ⏭️ スキップ（工程2に統合）, DETAIL_STEP: `-`,
         NEXT_COMMAND: `/xddp-04-specout {CR}`
       （`ARTIFACT_LINK` を渡さない＝成果物列は `-` のまま。工程2実行時に §3.3 の書き込みで付与される）
  2. ユーザーに通知:
     > CR プロファイル `{CR_PROFILE}` の設定により、工程3（変更要求仕様書作成）は工程2で統合済みです。
     > **次のコマンド:** `/xddp-04-specout {CR}`
  3. Stop.

## Step -0.5: Step Entry
（`MERGED_INTO_2` = `false` の場合のみ到達）
Read `~/.claude/skills/xddp-common/procedures/step-entry.md`, apply "## Step Entry" with:
  CR: {CR}, CR_PATH: {CR_PATH}, STEP_NUM: 3, CR_PROFILE: {CR_PROFILE}, DEVELOPMENT_MODE: {DEVELOPMENT_MODE},
  TARGET_FILES: [{CR_PATH}/03_change-requirements/CRS-{CR}.md, {CR_PATH}/03_change-requirements/review/03_change-requirements-review.md]
→ let `ENTRY_ACTION`, `GATE_LABEL`, `DONE_UNITS`, `BEGUN_UNITS`, `SAVED_NOTES`, `OUTPUTS_CHANGED`, `STALE_REVIEWS`.
If `ENTRY_ACTION` = `stop`: stop here.
Read `~/.claude/skills/xddp-common/procedures/resume-units.md`（以降の各手順で守る）.

単位 `crs` を始めるとき（「## Resume Units」の決まり3）: `drop --unit-prefix` に渡す名前は `crs review: gate: final: excel-import`、退避するレビューファイルは
`{CR_PATH}/03_change-requirements/review/03_change-requirements-review.md`。

## Step 0: Mark In-Progress
（`ENTRY_ACTION` = `resume_gate` なら、この Step は行わない）
Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 3, STATE: 🔄 進行中,
  DETAIL_STEP: （`ENTRY_ACTION` = `start` の場合）`Step A: CRS生成中` ／（`resume` の場合）`再開（{DONE_UNITS の最後} の次から）`。`DONE_UNITS` が空なら `再開`

`ENTRY_ACTION` = `start` のときだけ:
Read `~/.claude/skills/xddp-common/procedures/snapshot-phase-baseline.md`, apply "## Snapshot Phase Baseline" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 3

## Step A0: Resolve Glossary Paths

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Resolve Affected Repos" with:
  REPOS_KEYS: {REPOS_KEYS}, IS_MULTI: {IS_MULTI}, CR_PATH: {CR_PATH}, FILTER_BY_SPO: false
→ let `AFFECTED_REPOS`.

Let `GLOSSARY_PATHS` = 次の候補パスのうち実在するファイルの**絶対パス**を ` ; `（セミコロン）で
連結した1行の文字列（存在確認のみ行い、内容は Read しない。内容の Read は xddp-spec-writer-agent
が行う）:
  - `{DOCS}/glossary.md`
  - For each `{repo}` in `AFFECTED_REPOS`: `{DOCS}/{repo}/knowledge/glossary.md`
  - If `IS_MULTI`: `{DOCS}/cross/knowledge/glossary.md`

該当ファイルが1件もない場合、`GLOSSARY_PATHS` は空文字列とする。

## Step A: Generate CRS

単位 `crs`（入力: `{CR_PATH}/01_requirements/`・`{CR_PATH}/02_analysis/ANA-{CR}.md`、出力: `{CR_PATH}/03_change-requirements/CRS-{CR}.md`）。`done` なら飛ばす。

Use the **Agent tool** with `subagent_type=xddp-spec-writer-agent` and pass:
```
CR_NUMBER: {CR}
MODE: create
REQUIREMENTS_DIR: {CR_PATH}/01_requirements/
ANA_FILE: {CR_PATH}/02_analysis/ANA-{CR}.md
CRS_FILE: {CR_PATH}/03_change-requirements/CRS-{CR}.md
TEMPLATE_FILE: ~/.claude/skills/xddp-03-req/templates/03_change-req-spec-template.md
DEVELOPMENT_MODE: {DEVELOPMENT_MODE}
TODAY: {TODAY}
（GLOSSARY_PATHS が空でない場合のみ追加）GLOSSARY_PATHS: {GLOSSARY_PATHS}
AUTHOR_NOTE: 初版作成
```
Confirm the CRS file was created. 単位 `crs` を `done` にする。

## Step B: Review Loop (up to `REVIEW_MAX_ROUNDS.CRS` rounds)

（レビューループを飛ばすときは、次の Progress Update を行わない。`CRS_NEXT_DOCUMENT_TYPE` は飛ばすときも決める）
Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 3, STATE: 🔄 進行中, DETAIL_STEP: `Step B: AIレビュー中`

Let `CRS_NEXT_DOCUMENT_TYPE` = `CRS_NEXT_DOC`（CRS を次に受け取る文書。`DEVELOPMENT_MODE` と工程5の扱いからスクリプトが決めている）。

Read `~/.claude/skills/xddp-common/procedures/review-loop.md`, apply "## Review Loop" with:
  DOCUMENT_TYPE: CRS
  NEXT_DOCUMENT_TYPE: {CRS_NEXT_DOCUMENT_TYPE}
  CONFIG_KEY: REVIEW_MAX_ROUNDS.CRS
  TARGET_FILE: {CR_PATH}/03_change-requirements/CRS-{CR}.md
  REFERENCE_FILES: [{CR_PATH}/01_requirements/ (直下の .md), {CR_PATH}/02_analysis/ANA-{CR}.md]
  REVIEW_OUTPUT_FILE: {CR_PATH}/03_change-requirements/review/03_change-requirements-review.md
  FIXER_AGENT: xddp-spec-writer-agent
  FIXER_PARAMS:
    CR_NUMBER: {CR}
    MODE: fix
    CRS_FILE: {CR_PATH}/03_change-requirements/CRS-{CR}.md
    REVIEW_FILE: {CR_PATH}/03_change-requirements/review/03_change-requirements-review.md
    ANA_FILE: {CR_PATH}/02_analysis/ANA-{CR}.md
    TODAY: {TODAY}
    AUTHOR_NOTE: レビュー指摘修正 (round {round})
  PROGRESS_CR_PATH: {CR_PATH}
  PROGRESS_STEP_NUM: 3
  RESUMABLE: true

## Step B1.9: Generate Review Views

Let `EXCEL_IMPORTED_BEFORE` = 単位 `excel-import` が `DONE_UNITS` にあれば true、無ければ false（最初から始めるときは false）。
単位 `excel-import` は飛ばす判定に使わない。記録があっても、下と Step B2 の Excel の確認は行う。
単位 `gate:Step B2` が `done` なら、この Step の残りを行わない（Excel の確認は Step B2 で行う）。

`ENTRY_ACTION` が `resume` か `resume_gate` のときだけ、Excel の確認を行う:
Read `~/.claude/skills/xddp-common/procedures/check-crs-excel-edits.md`, apply "## Check CRS Excel Edits" with:
  CR_PATH: {CR_PATH}, CR: {CR}
→ let `EXCEL_IMPORTED`. true なら `EXCEL_IMPORTED_BEFORE` = true とし、下の「取り込みの記録」を行う。

`ENTRY_ACTION` によらず、Excel・HTML を作る:
Read `~/.claude/skills/xddp-common/procedures/regenerate-crs-excel.md`, apply "## Regenerate CRS Excel" with:
  CR_PATH: {CR_PATH}
  CR: {CR}
→ let `CRS_VIEWS_TEXT`, `CRS_VIEWS_NOTE`.

**取り込みの記録**（Excel を取り込んだ直後に行う。途中で止まっても、取り込んだ CRS の最終レビューを忘れないため）:
`xddp_resume.py` で、`drop --cr-path {CR_PATH} --step 3 --unit-prefix final:`、続けて `done --cr-path {CR_PATH} --step 3 --unit excel-import --outputs {CR_PATH}/03_change-requirements/CRS-{CR}.md` を実行する（`--inputs` は付けない）。

## Step B2: Human Review Gate

Read `~/.claude/skills/xddp-common/procedures/check-open-items.md`, apply "## Check Open Items" with:
  CRS_FILE: {CR_PATH}/03_change-requirements/CRS-{CR}.md
  ON_ERROR: continue
→ let `OPEN_COUNT`, `OPEN_ITEMS_NOTE`, `OPEN_IDS`.

Let `OPEN_GUIDE` = （`OPEN_COUNT` ≥ 1 かつ `DEVELOPMENT_MODE` が `new` 以外の場合）次の1行 ／（それ以外）空文字列:
  `- 既存の処理に左右される未決は、今決めずに残せます。工程4 で母体を調べた後に決めて、/xddp-revise {CR} req で反映できます`
Let `GATE_OPTION_NOTE` = `CRS_VIEWS_NOTE` と `OPEN_GUIDE` のうち、空でないものを改行でつないだ文字列。

**ゲートで未決事項の相談を受けたとき:**
- 何を実現したいか（意図）で答えられる問いに言い換え、選択肢を示す。決めるのは人。
- 既存の実装を確かめないと決められない点は、そう伝え、未決のまま残して工程4 の後に決められることを案内する
  （`DEVELOPMENT_MODE` = `new` では、工程4 の案内をしない）。既存の実装の確認を、答える条件にしない。
- 人が既存の実装を調べるよう頼んだときは、調べて答える。

単位 `gate:Step B2` が `done` ならゲートを開かず、`CHANGED` = `SAVED_NOTES` の `gate:Step B2` の `changed` とする。それ以外は:
Read `~/.claude/skills/xddp-common/procedures/human-review-gate.md`, apply "## Human Review Gate" with:
  CR_PATH: {CR_PATH}
  STEP_NUM: 3
  STEP_LABEL: `Step B2`
  （OPEN_ITEMS_NOTE が空でない場合のみ追加）INTRO_NOTE: {OPEN_ITEMS_NOTE}
  ARTIFACTS_TEXT: |
    - 成果物: `{CR_PATH}/03_change-requirements/CRS-{CR}.md`
    - AIレビュー結果: `{CR_PATH}/03_change-requirements/review/03_change-requirements-review.md`
    {CRS_VIEWS_TEXT}
  REVISE_COMMAND: `/xddp-revise {CR} req`
  RESUMABLE: true
  RESUME: （`ENTRY_ACTION` = `resume_gate` の場合）true ／（それ以外）false
  GATE_OUTPUTS: [{CR_PATH}/03_change-requirements/CRS-{CR}.md, {CR_PATH}/03_change-requirements/review/03_change-requirements-review.md]
  （GATE_OPTION_NOTE が空でない場合のみ追加）OPTION_NOTE: {GATE_OPTION_NOTE}
→ let `CHANGED`.

Read `~/.claude/skills/xddp-common/procedures/check-crs-excel-edits.md`, apply "## Check CRS Excel Edits" with:
  CR_PATH: {CR_PATH}, CR: {CR}
→ let `EXCEL_IMPORTED`. true なら「## Step B1.9」の「取り込みの記録」を行う。
（続きからで、`gate:Step B2` が `done` のためゲートを開かなかったときも行う）
`EXCEL_IMPORTED` か `EXCEL_IMPORTED_BEFORE` が true なら `CHANGED` = true とする。
（最終レビューの単位が `done` なら、最終レビューは飛ばす。新しく取り込んだときは、上の記録で `done` が取り消されているので行う）

`last_round`: レビューループを飛ばしたときは、レビューファイルの「レビュー回数」の値とする（ファイルが無ければ 0）。

If `CHANGED`（単位 `final:Step B2:03_change-requirements/review/03_change-requirements-review.md` が `done` なら飛ばす）:
Read `~/.claude/skills/xddp-common/procedures/final-review-pass.md`, apply "## Final Review Pass" with:
  DOCUMENT_TYPE: CRS
  NEXT_DOCUMENT_TYPE: {CRS_NEXT_DOCUMENT_TYPE}
  TARGET_FILE: {CR_PATH}/03_change-requirements/CRS-{CR}.md
  REFERENCE_FILES: [{CR_PATH}/01_requirements/ (直下の .md), {CR_PATH}/02_analysis/ANA-{CR}.md]
  REVIEW_ROUND: (last_round + 1)
  OUTPUT_FILE: {CR_PATH}/03_change-requirements/review/03_change-requirements-review.md
  RESUMABLE: true
  STEP_LABEL: `Step B2`
  FIXER_AGENT: xddp-spec-writer-agent
  FIXER_PARAMS:
    CR_NUMBER: {CR}
    MODE: fix
    CRS_FILE: {CR_PATH}/03_change-requirements/CRS-{CR}.md
    REVIEW_FILE: {CR_PATH}/03_change-requirements/review/03_change-requirements-review.md
    ANA_FILE: {CR_PATH}/02_analysis/ANA-{CR}.md
    TODAY: {TODAY}
    AUTHOR_NOTE: 最終レビューの指摘修正

## Step C: Generate Excel Output (UR-016)

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 3, STATE: 🔄 進行中, DETAIL_STEP: `Step C: Excel生成中`

Read `~/.claude/skills/xddp-common/procedures/regenerate-crs-excel.md`, apply "## Regenerate CRS Excel" with:
  CR_PATH: {CR_PATH}
  CR: {CR}

## Step D: Update progress.md
Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 3, STATE: ✅ 完了, DETAIL_STEP: `-`,
  ARTIFACT_LINK: `[CRS-{CR}.md](03_change-requirements/CRS-{CR}.md)`,
  NEXT_COMMAND: `/xddp-04-specout {CR}`

## Step E: Report in Japanese
