---
name: xddp-09-test
description: XDDP フェーズ5: テスト仕様書（TSP）を生成し、AIレビュー→人レビューで品質を確定する。テスト実行は `/xddp-10-test-run` で行う。「テスト設計して」「テスト仕様書を作って」などで起動する。
argument-hint: "[CR番号]"
---

You are orchestrating **XDDP Step 09 (process step 9) — Test Specification**.

> The test specification you produce here defines the release gate. Coverage gaps become production incidents. Orchestrate with rigor — every missed test case is a risk accepted on behalf of every user. Test execution is a separate command (`/xddp-10-test-run`); this skill stops once the TSP is reviewed and confirmed.

**Arguments:** $ARGUMENTS = [CR_NUMBER] (optional)

---

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## CR Resolution" with $ARGUMENTS → let `CR`, `REST_ARGS`.
Let `TODAY` = today's date.

(xddp.config.md lookup done in xddp-common/SKILL.md「## CR Resolution」; reuse WORKSPACE_ROOT, XDDP_DIR,
REPOS_MAP, REPOS_KEYS, IS_MULTI, DOCS_DIR, DOCS, MIN_COVERAGE, TEST_COVERAGE_TARGET, CR_PROFILE.)
Let `CR_PATH` = `{WORKSPACE_ROOT}/{XDDP_DIR}/{CR}`.
Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Resolve Step Profile" with `CR_PATH`, `STEP: 9`
→ `STEP_LIGHT_REVIEW`.

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Resolve Affected Repos" with:
  REPOS_KEYS: {REPOS_KEYS}, IS_MULTI: {IS_MULTI}, CR_PATH: {CR_PATH}, FILTER_BY_SPO: false
→ let `AFFECTED_REPOS`.
Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Resolve HAS_CROSS" with:
  IS_MULTI: {IS_MULTI}, ARTIFACT_PATH: {CR_PATH}/06_design/cross/CHD-{CR}-cross.md
→ let `HAS_CROSS`.
（本工程は design の cross CHD の有無で cross 処理要否を判断する。CHD は工程6a・7で共通利用するため
07.code と同じ ARTIFACT_PATH を用いる）

(`TEST_FRAMEWORK`・`TEST_FRAMEWORK_REPOS` は「## CR Resolution」の config バンドルから reuse する。)

## Step -1: Step Entry

Read `~/.claude/skills/xddp-common/procedures/step-entry.md`, apply "## Step Entry" with:
  CR: {CR}, CR_PATH: {CR_PATH}, STEP_NUM: 9, CR_PROFILE: {CR_PROFILE}, DEVELOPMENT_MODE: {DEVELOPMENT_MODE},
  TARGET_FILES: [`AFFECTED_REPOS` の各 repo の {CR_PATH}/09_test-spec/{repo}/TSP-{CR}.md, {CR_PATH}/09_test-spec/{repo}/review/09_test-spec-review.md,
    （HAS_CROSS の場合）{CR_PATH}/09_test-spec/cross/TSP-{CR}-cross.md, {CR_PATH}/09_test-spec/cross/review/09_test-spec-cross-review.md],
  GATE_FILES: [対象の repo の {CR_PATH}/09_test-spec/{repo}/TSP-{CR}.md]
→ let `ENTRY_ACTION`, `GATE_LABEL`, `DONE_UNITS`, `BEGUN_UNITS`, `SAVED_NOTES`, `OUTPUTS_CHANGED`, `STALE_REVIEWS`.
If `ENTRY_ACTION` = `stop`: stop here.
Read `~/.claude/skills/xddp-common/procedures/resume-units.md`（以降の各手順で守る）.

### 再開の単位

この順に進む。

| 単位 | 入力 | 出力 | 残す値 |
|---|---|---|---|
| `tsp:{repo}` | CHD（インデックスとバッチ）・CRS・SPO・REQ・`VERIFY-{CR}-{repo}.md`・コーディングメモ `CODING-{CR}-{repo}.md`（ある物） | その repo の TSP | — |
| `tsp:cross` | cross CHD・CRS・REQ | cross TSP | — |
| `req-coverage`（`begin` を付ける。書き換えたものだけ） | — | 全 TSP（cross を含む） | `{"answers": テスト要求の足し先の答え}` |
| `review:…`（repo ごと、cross） | — | その TSP とレビューファイル | — |
| `gate:Step B2` | — | 全 TSP・cross TSP・レビューファイル | `changed`・`changed_files` |
| `final:Step B2:…` | — | その TSP とレビューファイル | — |

**取り消す範囲**（「## Resume Units」の決まり3）

| 始める単位 | `--unit` | `--unit-prefix` | 退避するレビューファイル |
|---|---|---|---|
| `tsp:{repo}`・`tsp:cross` | その単位と `req-coverage` | `review:{その TSP のレビューファイル}` `gate:` `final:` | その TSP のもの |

始めるときは今の TSP も移す。

## Step -0.5: Propagate CRS Changes

（続きからでも行う）
Read `~/.claude/skills/xddp-common/procedures/propagate-crs-changes.md`, apply "## Propagate CRS Changes" with:
  CR: {CR}, CR_PATH: {CR_PATH}, TODAY: {TODAY}, REPOS_KEYS: {REPOS_KEYS}, IS_MULTI: {IS_MULTI}, REPOS_MAP: {REPOS_MAP},
  WORKSPACE_ROOT: {WORKSPACE_ROOT}, XDDP_DIR: {XDDP_DIR}, DOCS_DIR: {DOCS_DIR},
  VCS_TYPE: {VCS_TYPE}, VCS_BASE_BRANCH: {VCS_BASE_BRANCH}, VCS_AUTO_BRANCH: {VCS_AUTO_BRANCH}, VCS_BRANCH_PREFIX: {VCS_BRANCH_PREFIX},
  STEP_NUM: 9, CAN_DEFER: false, ASK_DEFERRED: true, INCLUDE_ADDITIONS: true
  （`ENTRY_ACTION` が `resume`・`resume_gate` の場合のみ追加）REBUILD_REPOS: {`tsp:{repo}`・`tsp:cross` が終わっていない repo と cross。「## Resume Units」の決まり2 で終わったものとして扱う物は入れない}
→ let `PROPAGATION_NOTE`（空でなければ単位 `propagation` に残す）.
If the procedure says to stop: stop here.

続きからで、派生が `REBUILD_REPOS` に無い repo（cross）の TSP を書き換えたら:
- 書き換えた TSP とそのレビューファイルを `refresh` する。
- `ENTRY_ACTION` = `resume` なら、`drop --unit req-coverage --unit-prefix gate: final:` を行う（テスト要求の検査とゲートをもう一度行う）。`resume_gate` なら何も取り消さない。

## Step 0: Reference Past TSPs and TRSs from DOCS_DIR

For each `{repo}` in `AFFECTED_REPOS`:
1. Let `TEST_DIR` = `{DOCS}/{repo}/test/`.
2. If `{TEST_DIR}` exists:
   a. Read `{DOCS}/AI_INDEX.md` to find past TSP/TRS list for `{repo}`.
   b. Choose up to 3 TSP files related to changed components.
   c. Choose up to 2 TRS files related to changed components（目的: 過去に失敗した回帰テストの把握）.
   d. Let `PAST_TEST_REFS[{repo}]` = the paths chosen in b・c（内容は読まない。test-writer が読む）.
3. If `{TEST_DIR}` does not exist or nothing was chosen: `PAST_TEST_REFS[{repo}]` is empty.

## Step 0.3: Check Regression Scope

`DEVELOPMENT_MODE` が `new` なら行わない。
For each `{repo}` in AFFECTED_REPOS（cross を除く）:
  Read `~/.claude/skills/xddp-common/procedures/regression-status.md`, apply "## Regression Status"（CR: {CR}, CR_PATH: {CR_PATH}, REPO: {repo}, MODE: status）→ `STALE`, `RECORDED`, `COCHANGE_STALE`, `COCHANGE_RECORDED`, `COCHANGE_FORMAT_ERROR`.
  回帰の範囲は `{CR_PATH}/04_specout/{repo}/SPO-{CR}.md` がある repo だけで判定する（`STALE` が true または `RECORDED` が false）。一緒に直す候補は SPO によらず判定する（`COCHANGE_STALE` が true または `COCHANGE_RECORDED` が false）。
どちらかに当たる repo があれば、それらをまとめて一覧にし、1回だけ尋ねる（当たらない側の行は書かない）:
  > 次の repo の回帰の範囲（CHD §7 の回帰の行）が、CHD §4・採用した波紋調査・設定より古いか、作られていません: {repo の一覧}
  > 次の repo の一緒に直す候補（CHD §4・§4.1）が CHD §4・設定より古いか、作られていません: {repo の一覧。`COCHANGE_FORMAT_ERROR` が空でない repo には「（CHD §4.1 の表の書式の誤り: {COCHANGE_FORMAT_ERROR}。先に /xddp-revise {CR} design で直す）」を添える}
  > 1. やり直してから TSP を作る（/xddp-06-design {CR} regression を実行してから /xddp-09-test {CR} を再実行してください）
  > 2. このまま TSP を作る
1 なら終わる（工程9 はまだ進行中にしていない）。

## Step 0.5: Mark In-Progress

（`ENTRY_ACTION` = `resume_gate` なら、この Step は行わない）
Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 9, STATE: 🔄 進行中,
  DETAIL_STEP: （`ENTRY_ACTION` = `start` の場合）`Step A: TSP生成中` ／（`resume` の場合）`再開（{DONE_UNITS の最後} の次から）`。`DONE_UNITS` が空なら `再開`
If `IS_MULTI`, append a per-repo progress table for step 9（既にあれば足さず、行の値だけを合わせる）:
```markdown
## 工程9 テスト仕様書進捗（リポジトリ別）
| リポジトリ | 生成 | レビュー | 完了日 |
|---|---|---|---|
{for each repo in AFFECTED_REPOS: | {repo} | ⏳ 未着手 | ⏳ 未着手 | - |}
{if HAS_CROSS: | cross | ⏳ 未着手 | ⏳ 未着手 | - |}
```
Write back.

`ENTRY_ACTION` = `start` のときだけ:
Read `~/.claude/skills/xddp-common/procedures/snapshot-phase-baseline.md`, apply "## Snapshot Phase Baseline" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 9

## Step A0: Reference Lessons Learned Log

Read `~/.claude/skills/xddp-common/procedures/load-lessons-context.md`, apply "## Load Lessons Context" with:
  LESSONS_FILE: {XDDP_DIR}/lessons-learned.md
  TARGET_TAGS: [#テスト, #不具合, #テスト観点, #見落とし]
→ let `LESSONS_CONTEXT`.

## Step A: Generate Test Specifications (per repo)

`IS_MULTI` = true（マルチリポジトリ）の場合:
  Agent ツールで各リポジトリの TSP 生成を**並列呼び出し**する（各リポジトリの CHD・SPO は独立しており、TSP 生成に相互依存がないため並列実行可能。xddp-04-specout の Discovery Phase と同様のパターン）。

`IS_MULTI` = false（シングルリポジトリ）の場合:
  順次呼び出しでよい。

Let `TEST_TEMPLATE_FILE` = ~/.claude/skills/xddp-09-test/templates/09_test-specification-template.md
（{repo} に依存しないため、本 Step A 内で逐次実行される per-repo 呼び出し・cross 呼び出しの両方からこの1箇所の定義をそのまま参照できる）

Let `WRITER_CALL_SHARED` =
  CR_NUMBER: {CR}
  TODAY: {TODAY}
  MIN_COVERAGE: {MIN_COVERAGE}
  TEST_COVERAGE_TARGET: {TEST_COVERAGE_TARGET}
  CRS_FILE: {CR_PATH}/03_change-requirements/CRS-{CR}.md
  REQ_FILE: {CR_PATH}/01_requirements/REQ-{CR}.md
（{repo} に依存しないため、テスト設計役のすべての呼び出し〔Step A の per-repo・cross、Step A2 の補充、
Step B の per-repo・cross の `FIXER_PARAMS`〕がこの1箇所の定義を展開する。REPO_NAME・REPO_PATH は
呼び出し箇所ごとに値が異なるため各呼び出し箇所に書く）

単位 `tsp:{repo}`・`tsp:cross`。`done` の repo（cross）は、この Step の残り（`crs_rewritten_refs.py record`・エージェントの呼び出し・進捗表の更新）を飛ばす。以下は `done` でない repo だけに行う。
並列に呼んだときは、戻ったものから1件ずつ `done` にする。

Update per-repo progress table for all repos in `AFFECTED_REPOS` at once: `| {repo} | 🔄 進行中 | ⏳ 未着手 | - |`

For each `{repo}` in `AFFECTED_REPOS`:

Read `~/.claude/skills/xddp-common/procedures/load-steering-context.md`, apply "## Load Steering Context" with:
  XDDP_DIR: {XDDP_DIR}
  REPO_NAME: {repo}
→ let `RULEBOOK_CONTEXT`.
Let `REPO_TEST_FRAMEWORK` = `TEST_FRAMEWORK_REPOS[{repo}]` if defined, else use `TEST_FRAMEWORK` (default: `auto`).

Read `~/.claude/skills/xddp-common/procedures/build-tsp-output-file.md`, apply "## Build TSP Output File" with:
  CR_PATH: {CR_PATH}, REPO_NAME: {repo}, CR: {CR}
→ let `TSP_OUTPUT_FILE`.

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Discover CHD Files" with:
  CR_PATH: {CR_PATH}, REPO_NAME: {repo}, CR: {CR}
→ let `CHD_CONTENT_FILES`.

test-writer を呼ぶ前に Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_rewritten_refs.py record --cr-path {CR_PATH} --cr {CR} --consumer tsp:{repo} --from chd:{repo} --carry-no-change --step 9 --today {TODAY}`（TSP は CHD から書くので、CHD を作った時点の SP の本文を写す。失敗したら stderr を ⚠️ で Step D の報告に出して続ける）。

**Agent tool** `subagent_type=xddp-test-writer-agent`:
```
{WRITER_CALL_SHARED を展開}
REPO_NAME: {repo}
REPO_PATH: {REPOS_MAP[repo]}
CHD_FILES: {CHD_CONTENT_FILES}
（{CR_PATH}/04_specout/{repo}/SPO-{CR}.md が存在する場合のみ追加）SPO_FILE: {CR_PATH}/04_specout/{repo}/SPO-{CR}.md
VERIFY_FILE: {CR_PATH}/08_code-review/VERIFY-{CR}-{repo}.md (if exists)
CODING_MEMO: {CR_PATH}/07_coding/CODING-{CR}-{repo}.md (if exists)
{TEST_TEMPLATE_FILE を展開}
OUTPUT_FILE: {TSP_OUTPUT_FILE を展開}
TEST_FRAMEWORK: {REPO_TEST_FRAMEWORK}
RULEBOOK_CONTEXT: {RULEBOOK_CONTEXT}
（Step A0 で LESSONS_CONTEXT が空でない場合のみ追加）LESSONS_CONTEXT: {LESSONS_CONTEXT}
（Step 0 で PAST_TEST_REFS[{repo}] が空でない場合のみ追加）PAST_TEST_REFS: {PAST_TEST_REFS[{repo}]}
```

全リポジトリの TSP 生成 Agent 呼び出しの完了を待ってから、対象repo全件をまとめて
`| {repo} | ✅ 完了 | ⏳ 未着手 | - |` へ一括更新する。

If `HAS_CROSS`, after all per-repo TSPs are done, generate cross integration test spec:

Update per-repo progress table: `| cross | 🔄 進行中 | ⏳ 未着手 | - |`

Read `{CR_PATH}/06_design/cross/CHD-{CR}-cross.md`.

Read `~/.claude/skills/xddp-common/procedures/load-steering-context.md`, apply "## Load Steering Context" with:
  XDDP_DIR: {XDDP_DIR}, INCLUDE_CROSS: true（`REPO_NAME` は渡さない）
→ let `CROSS_RULEBOOK_CONTEXT`.

test-writer を呼ぶ前に Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_rewritten_refs.py record --cr-path {CR_PATH} --cr {CR} --consumer tsp:cross --from chd:cross --carry-no-change --step 9 --today {TODAY}`（失敗したら stderr を ⚠️ で Step D の報告に出して続ける）。

**Agent tool** `subagent_type=xddp-test-writer-agent`:
```
{WRITER_CALL_SHARED を展開}
REPO_NAME: cross
RULEBOOK_CONTEXT: {CROSS_RULEBOOK_CONTEXT}
CHD_FILES: [{CR_PATH}/06_design/cross/CHD-{CR}-cross.md]
{TEST_TEMPLATE_FILE を展開}
OUTPUT_FILE: {CR_PATH}/09_test-spec/cross/TSP-{CR}-cross.md
TEST_FRAMEWORK: {TEST_FRAMEWORK}
TEST_FOCUS: |
  Focus on integration test cases that verify the inter-repo interface contract:
  - Each interface in "インタフェース変更サマリ" must have at least 1 happy-path TC and 1 error TC.
  - Verify consumer repos can receive and handle responses from provider repos correctly.
```

Update per-repo progress table: `| cross | ✅ 完了 | ⏳ 未着手 | - |`

## Step A2: Check Test Requirement Coverage

Let `REQ_COVERAGE_REMAINS` = 空.
Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-09-test/scripts/tsp_req_coverage.py check --cr-path {CR_PATH} --cr {CR}` → `COVERAGE`.
終了コードが 0・1 以外（スクリプトが無い・実行時エラー）なら、⚠️ で人に伝えてこの Step を飛ばす（`REQ_COVERAGE_REMAINS` = 「網羅の検査を実行できませんでした: {エラー}」）。
`COVERAGE.WARNINGS` は ⚠️ で人に伝える。

単位 `req-coverage`。`done` なら、上の検査だけを行い、`MISSING`・`UNKNOWN_REFS` があれば `REQ_COVERAGE_REMAINS` とする（補充はしない）。`done` でなければ、補充の前に `begin` し、この Step の最後に `done` にする
（レビューの終わった TSP を補充が書き換えたら、「## Resume Units」の決まり17 を行う）。

終了コードが 1 なら、TSP ごとに `REQ_COVERAGE_FIXES` を作る（1回だけ）:
- `UNKNOWN_REFS` の各件: その `tsp_file` に `UNKNOWN_REF | {tc} | {ref}`。
- `MISSING` の各件の行き先:
  - `IS_MULTI` が偽: 唯一のリポジトリの TSP。
  - `IS_MULTI` が真: 人に1回だけ尋ねる（> 次のテスト要求がどの TSP にもありません: {MISSING}。それぞれをどの TSP に足しますか（`AFFECTED_REPOS` のリポジトリ名／`HAS_CROSS` なら cross／足さない）？）。「足さない」は足さない。
    答えは `begin --notes-stdin` で残し、`SAVED_NOTES` の `req-coverage` に `answers` があれば尋ね直さない（答えに無いテスト要求だけを尋ねる）。
  行き先の TSP に `MISSING | {テスト要求}`。
行がある TSP ごとに **Agent tool** `subagent_type=xddp-test-writer-agent`（REPO_NAME・RULEBOOK_CONTEXT・TEST_FRAMEWORK・OUTPUT_FILE は Step A のその TSP の呼び出しと同じ値）:
```
{WRITER_CALL_SHARED を展開}
REPO_NAME: {repo または cross}
（リポジトリのときだけ追加）REPO_PATH: {REPOS_MAP[repo]}
RULEBOOK_CONTEXT: {Step A と同じ}
TEST_FRAMEWORK: {Step A と同じ}
OUTPUT_FILE: {その TSP}
REQ_COVERAGE_FIXES: {その TSP の行}
```
その後、もう一度スクリプトを実行する。まだ `MISSING`・`UNKNOWN_REFS` があれば、⚠️ で一覧を示し `REQ_COVERAGE_REMAINS` とする（止めない）。

## Step B: Test Spec Review Loop (up to `REVIEW_MAX_ROUNDS.TSP` rounds)

（すべてのレビューループを飛ばすときは、次の Progress Update を行わない。飛ばした repo・cross の進捗表の更新も行わない）
Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 9, STATE: 🔄 進行中, DETAIL_STEP: `Step B: AIレビュー中`

For each `{repo}` in `AFFECTED_REPOS`:

Update per-repo progress table: `| {repo} | ✅ 完了 | 🔄 進行中 | - |`

Read `~/.claude/skills/xddp-common/procedures/load-steering-context.md`, apply "## Load Steering Context" with:
  XDDP_DIR: {XDDP_DIR}
  REPO_NAME: {repo}
→ let `RULEBOOK_CONTEXT`.
Let `REPO_TEST_FRAMEWORK` = `TEST_FRAMEWORK_REPOS[{repo}]` if defined, else use `TEST_FRAMEWORK` (default: `auto`).

Read `~/.claude/skills/xddp-common/procedures/build-tsp-output-file.md`, apply "## Build TSP Output File" with:
  CR_PATH: {CR_PATH}, REPO_NAME: {repo}, CR: {CR}
→ let `TSP_OUTPUT_FILE`.

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Discover CHD Files" with:
  CR_PATH: {CR_PATH}, REPO_NAME: {repo}, CR: {CR}
→ let `CHD_CONTENT_FILES`.

Read `~/.claude/skills/xddp-common/procedures/review-loop.md`, apply "## Review Loop" with:
  DOCUMENT_TYPE: TSP
  CONFIG_KEY: REVIEW_MAX_ROUNDS.TSP
  TARGET_FILE: {CR_PATH}/09_test-spec/{repo}/TSP-{CR}.md
  REFERENCE_FILES: [{CHD_CONTENT_FILES を展開}, {CR_PATH}/03_change-requirements/CRS-{CR}.md, （{CR_PATH}/04_specout/{repo}/SPO-{CR}.md が存在する場合のみ追加）{CR_PATH}/04_specout/{repo}/SPO-{CR}.md, （{CR_PATH}/01_requirements/REQ-{CR}.md が存在する場合のみ追加）{CR_PATH}/01_requirements/REQ-{CR}.md, （{CR_PATH}/07_coding/CODING-{CR}-{repo}.md が存在する場合のみ追加）{CR_PATH}/07_coding/CODING-{CR}-{repo}.md]
  REVIEW_OUTPUT_FILE: {CR_PATH}/09_test-spec/{repo}/review/09_test-spec-review.md
  FIXER_AGENT: xddp-test-writer-agent
  FIXER_PARAMS:
    {WRITER_CALL_SHARED を展開}
    REPO_NAME: {repo}
    REPO_PATH: {REPOS_MAP[repo]}
    TEST_FRAMEWORK: {REPO_TEST_FRAMEWORK}
    RULEBOOK_CONTEXT: {RULEBOOK_CONTEXT}
    OUTPUT_FILE: {TSP_OUTPUT_FILE を展開}
    REVIEW_FILE: {CR_PATH}/09_test-spec/{repo}/review/09_test-spec-review.md
  PROGRESS_CR_PATH: {CR_PATH}
  PROGRESS_STEP_NUM: 9
  METRICS_TARGET: {repo}
  EXTRA_REVIEWER_PARAMS:
    MIN_COVERAGE: {MIN_COVERAGE}
    TEST_COVERAGE_TARGET: {TEST_COVERAGE_TARGET}
    （`STEP_LIGHT_REVIEW` = `true` の場合のみ追加）LIGHT_REVIEW: `true`
  RESUMABLE: true

Update per-repo progress table: `| {repo} | ✅ 完了 | ✅ 完了 | {TODAY} |`

If `HAS_CROSS`:
Update per-repo progress table: `| cross | ✅ 完了 | 🔄 進行中 | - |`
Read `~/.claude/skills/xddp-common/procedures/load-steering-context.md`, apply "## Load Steering Context" with:
  XDDP_DIR: {XDDP_DIR}, INCLUDE_CROSS: true（`REPO_NAME` は渡さない）
→ let `CROSS_RULEBOOK_CONTEXT`.
Read `~/.claude/skills/xddp-common/procedures/review-loop.md`, apply "## Review Loop" with:
  DOCUMENT_TYPE: TSP
  CONFIG_KEY: REVIEW_MAX_ROUNDS.TSP
  TARGET_FILE: {CR_PATH}/09_test-spec/cross/TSP-{CR}-cross.md
  REFERENCE_FILES: [{CR_PATH}/06_design/cross/CHD-{CR}-cross.md, {CR_PATH}/03_change-requirements/CRS-{CR}.md, （存在する場合のみ追加）{CR_PATH}/04_specout/cross/SPO-{CR}-cross.md, （存在する場合のみ追加）{CR_PATH}/01_requirements/REQ-{CR}.md]
  REVIEW_OUTPUT_FILE: {CR_PATH}/09_test-spec/cross/review/09_test-spec-cross-review.md
  FIXER_AGENT: xddp-test-writer-agent
  FIXER_PARAMS:
    {WRITER_CALL_SHARED を展開}
    REPO_NAME: cross
    TEST_FRAMEWORK: {TEST_FRAMEWORK}
    RULEBOOK_CONTEXT: {CROSS_RULEBOOK_CONTEXT}
    OUTPUT_FILE: {CR_PATH}/09_test-spec/cross/TSP-{CR}-cross.md
    REVIEW_FILE: {CR_PATH}/09_test-spec/cross/review/09_test-spec-cross-review.md
  PROGRESS_CR_PATH: {CR_PATH}
  PROGRESS_STEP_NUM: 9
  METRICS_TARGET: cross
  EXTRA_REVIEWER_PARAMS: {per-repo と同じ}
  RESUMABLE: true
Update per-repo progress table: `| cross | ✅ 完了 | ✅ 完了 | {TODAY} |`

After all review loops（続きからで、レビューループをすべて飛ばしたときも行う）: run `tsp_req_coverage.py check` again（Step A2 と同じコマンド。補充はしない）。`MISSING`・`UNKNOWN_REFS` があれば `REQ_COVERAGE_REMAINS` をその一覧に置き換える（無ければ空にする）。

## Step B2: Human Review Gate

単位 `gate:Step B2` が `done` なら、ゲートを開かず、下の `If CHANGED` へ進む。

Build `ARTIFACTS_TEXT` by expanding the following (AFFECTED_REPOS/HAS_CROSS are already resolved
in this skill's scope):
```
{for each repo in AFFECTED_REPOS:}
- {repo}: `{CR_PATH}/09_test-spec/{repo}/TSP-{CR}.md`
  - AIレビュー: `{CR_PATH}/09_test-spec/{repo}/review/09_test-spec-review.md`
{if HAS_CROSS:}
- cross: `{CR_PATH}/09_test-spec/cross/TSP-{CR}-cross.md`
  - AIレビュー: `{CR_PATH}/09_test-spec/cross/review/09_test-spec-cross-review.md`
{if REQ_COVERAGE_REMAINS is not empty:}
- ⚠️ 要求書のテスト要求の漏れ: {REQ_COVERAGE_REMAINS}
```

Read `~/.claude/skills/xddp-common/procedures/human-review-gate.md`, apply "## Human Review Gate" with:
  CR_PATH: {CR_PATH}
  STEP_NUM: 9
  STEP_LABEL: `Step B2`
  ARTIFACTS_TEXT: {built above}
  REVISE_COMMAND: `/xddp-revise {CR} test`（対象リポジトリを指定）
  RESUMABLE: true
  RESUME: （`ENTRY_ACTION` = `resume_gate` かつ `GATE_LABEL` = `Step B2` の場合）true ／（それ以外）false
  GATE_OUTPUTS: [各 repo の TSP、（HAS_CROSS の場合）cross TSP、それぞれのレビューファイル]
→ let `CHANGED`, `CHANGED_FILES`.

If `CHANGED`（単位 `final:Step B2:{レビューファイル}` が `done` のものは飛ばす）:
- For each `{repo}` in `AFFECTED_REPOS`: Read `~/.claude/skills/xddp-common/procedures/final-review-pass.md`,
  apply "## Final Review Pass" with:
    DOCUMENT_TYPE: TSP
    TARGET_FILE: {CR_PATH}/09_test-spec/{repo}/TSP-{CR}.md
    REFERENCE_FILES: {Step B と同一}
    REVIEW_ROUND: (last_round + 1)
    OUTPUT_FILE: {CR_PATH}/09_test-spec/{repo}/review/09_test-spec-review.md
    EXTRA_REVIEWER_PARAMS:
      MIN_COVERAGE: {MIN_COVERAGE}
      TEST_COVERAGE_TARGET: {TEST_COVERAGE_TARGET}
      （`STEP_LIGHT_REVIEW` = `true` の場合のみ追加）LIGHT_REVIEW: `true`
    RESUMABLE: true, STEP_LABEL: `Step B2`
    FIXER_AGENT: xddp-test-writer-agent
    FIXER_PARAMS: Step B のこの repo の「## Review Loop」と同じ項目。値は、修正役を呼ぶときに、Step B の始めの手順（「## Load Steering Context」等）で求め直す（前の repo の値を持ち越さない）
- If `HAS_CROSS`: apply "## Final Review Pass" in the same way for the cross TSP
  （TARGET_FILE: {CR_PATH}/09_test-spec/cross/TSP-{CR}-cross.md、REFERENCE_FILES・OUTPUT_FILE・FIXER_AGENT・FIXER_PARAMS は Step B の cross のレビューと同じ）。
- After the Final Review Pass: run `tsp_req_coverage.py check` again（Step A2 と同じコマンド）。`MISSING`・`UNKNOWN_REFS` があれば ⚠️ で人に示す（止めない。人の修正で §3.5 が変わり得るため）。

## Step C: Mark Test Spec Complete

**状態遷移の注意（必須）:** `step 9`（テスト設計）→ ✅ 完了 は、本 Step C（＝ Step B2 人レビューゲート
通過後）でのみ付与する。Step B2 を経ずにセッションが中断された場合は `step 9` を ✅ にせず、
`👀 レビュー待ち`（Step B2 の Human Review Gate が設定した状態）のまま留めること。
ゲートを抜けた後は `🔄 進行中`（`Step B2: 最終確認中`）になる。
これにより後続 `/xddp-10-test-run` の前提チェック「`step 9` ✅ = 人レビュー確定」が実効を持つ
（✅ を無条件付与すると人レビュー実施有無に関わらず常に ✅ となり前提チェックが機能しないため）。

先に `xddp_resume.py status` の `notes` から `propagation` の値を読んでおく（この更新で記録が消える。Step D の報告に使う）。
Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 9, STATE: ✅ 完了, DETAIL_STEP: `-`,
  ARTIFACT_LINK: `[09_test-spec/](09_test-spec/)`,
  NEXT_COMMAND: `/xddp-10-test-run {CR}`

## Step D: Report in Japanese

Report:
- Step -0.5 の `PROPAGATION_NOTE`（`propagation` に残した値。空でなければ、そのまま示す）
- 生成した TSP ファイル一覧（per repo + cross/ if applicable）
- AIレビューのラウンド数・残指摘の有無
- 次のアクション案内:
  > ✅ テスト仕様書（TSP）を生成し、AIレビュー→人レビューで確定しました。
  > - 修正が必要なら `/xddp-revise {CR} test`
  > - 問題なければ `/xddp-10-test-run {CR}` でテストを実行してください。
