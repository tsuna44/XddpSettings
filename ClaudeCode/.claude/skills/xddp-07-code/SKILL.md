---
name: xddp-07-code
description: XDDP フェーズ4: 変更設計書に基づいてコーディングを実施し、静的検証を行う。「コーディングして」「実装して」などで起動する。
argument-hint: "[CR番号]"
---

You are orchestrating **XDDP Step 07 (process steps 7-8) — Coding + Static Verification**.

> Code written in this step runs in production. Faithfulness to the CHD and attention to every edge case are non-negotiable. Orchestrate with discipline — a deviation here becomes a production incident.

**Arguments:** $ARGUMENTS = [CR_NUMBER] (optional)

---

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## CR Resolution" with $ARGUMENTS → let `CR`, `REST_ARGS`.
Let `TODAY` = today's date.

(xddp.config.md lookup done in xddp-common/SKILL.md「## CR Resolution」; reuse WORKSPACE_ROOT, XDDP_DIR,
DOCS_DIR, REPOS_MAP, REPOS_KEYS, IS_MULTI, DEVELOPMENT_MODE, VCS_TYPE, VCS_BRANCH_PREFIX,
VCS_COMMIT_ON_STEP, VCS_AUTO_BRANCH, VCS_BASE_BRANCH, VERIFY_LINT_COMMAND, VERIFY_LINT_COMMAND_OVERRIDES,
VERIFY_BUILD_COMMAND, VERIFY_BUILD_COMMAND_OVERRIDES, VERIFY_TYPECHECK_COMMAND,
VERIFY_TYPECHECK_COMMAND_OVERRIDES, VERIFY_TOOL_TIMEOUT_SEC.)
Let `CR_PATH` = `{WORKSPACE_ROOT}/{XDDP_DIR}/{CR}`.

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Resolve Affected Repos" with:
  REPOS_KEYS: {REPOS_KEYS}, IS_MULTI: {IS_MULTI}, CR_PATH: {CR_PATH}, FILTER_BY_SPO: false
→ let `AFFECTED_REPOS`.
Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Resolve HAS_CROSS" with:
  IS_MULTI: {IS_MULTI}, ARTIFACT_PATH: {CR_PATH}/06_design/cross/CHD-{CR}-cross.md
→ let `HAS_CROSS`.
（本工程は直前工程＝design の cross CHD の有無で cross 処理要否を判断する）

## Step -3: Step Entry

Read `~/.claude/skills/xddp-common/procedures/step-entry.md`, apply "## Step Entry" with:
  CR: {CR}, CR_PATH: {CR_PATH}, STEP_NUM: 7, CR_PROFILE: {CR_PROFILE}, DEVELOPMENT_MODE: {DEVELOPMENT_MODE},
  ASK_WHEN_DONE: false,
  REDO_TEXT: `全リポジトリを設計書と照らして、もう一度コーディングする（コードは戻さない）`
→ let `ENTRY_ACTION`, `DONE_UNITS`, `BEGUN_UNITS`, `SAVED_NOTES`, `OUTPUTS_CHANGED`（この工程に人レビューのゲートは無い。`GATE_LABEL`・`STALE_REVIEWS` は使わない）.
If `ENTRY_ACTION` = `stop`: stop here.
Read `~/.claude/skills/xddp-common/procedures/resume-units.md`（以降の各手順で守る）.

### 再開の単位

この順に進む。

| 単位 | 入力 | 出力 | 残す値 |
|---|---|---|---|
| `code:{repo}`（`begin` を付ける） | CHD（インデックスとバッチ）・cross CHD（ある物） | `CODING-{CR}-{repo}.md`（ソースコードは入れない） | — |
| `verify:{repo}` | — | `VERIFY-{CR}-{repo}.md` | `{"check_key": CHECK_KEY}`（Step B） |
| `verify:cross` | — | `VERIFY-{CR}-cross.md` | `{"digest": CROSS_DIGEST}`（Step B-cross） |

**取り消す範囲**（「## Resume Units」の決まり3。この工程では何も退避しない）

| きっかけ | `--unit` |
|---|---|
| `code:{repo}` を始める | `code:{repo}` `verify:{repo}` `verify:cross` |
| `verify:{repo}` をやり直す | `verify:{repo}` `verify:cross` |
| Step -0.5 の派生が repo の CHD を書き換えた | `verify:{repo}` `verify:cross` |
| Step -0.5 の派生が cross の CHD を書き換えた | `verify:cross` |

Let `PARTIAL_REPOS` = `BEGUN_UNITS` に `code:{repo}` がある repo（書きかけのコードがある repo）。

## Step -2: Open Items Gate

Read `~/.claude/skills/xddp-common/procedures/check-open-items.md`, apply "## Check Open Items" with:
  CRS_FILE: {CR_PATH}/03_change-requirements/CRS-{CR}.md
  ON_ERROR: stop
→ let `OPEN_COUNT`, `OPEN_ITEMS_NOTE`, `OPEN_IDS`.

If `OPEN_COUNT` = 0: 次の手順へ進む。

Else: Tell the user and wait for the answer:
> {OPEN_ITEMS_NOTE}
>
> 未決のまま実装すると、未決の部分を AI が推測で実装する可能性があります。どちらにしますか。
> 1. 未決を解消してから再実行する（変更要求仕様書を直す。設計に及ぶなら `/xddp-06-design {CR}` も再実行する）
> 2. このまま実装する

- `1`: Stop（progress.md は変えない）。
- `2`: Run via Bash:
  `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_progress.py history-add --cr-path {CR_PATH} --step 7 --text "📝 工程7: 未決 {OPEN_COUNT} 件のまま実装を開始（{TODAY}。対象: {OPEN_IDS}）"`
  次の手順へ進む。

`/xddp-07-code` を再実行したときも、この手順は毎回行う（未決の状態は再実行の間に変わりうるため）。
`2` を選ぶたびに1行を足す（日付と対象が入るので、行が重なっても経緯として読める）。

## Step -1: VCS Branch Setup

Read `~/.claude/skills/xddp-common/procedures/resolve-vcs-target-repos.md`, apply "## Resolve VCS Target Repos" with:
  REPO_CANDIDATES: {AFFECTED_REPOS}, CR_PATH: {CR_PATH}, CR: {CR}
→ let `VCS_TARGET_REPOS`.
（`AFFECTED_REPOS` は `FILTER_BY_SPO: false` のとき全リポジトリと同一になるため、VCS の副作用対象には
使わない。詳細は `xddp-common/SKILL.md`「## Resolve VCS Target Repos」参照）

For each `{repo}` in `VCS_TARGET_REPOS`:

1. If `VCS_TYPE` is `none`: skip this repo.

2. If `VCS_TYPE` is `auto`:
   Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_vcs.py detect --repo {REPOS_MAP[repo]} --vcs-type auto`
   → let `REPO_VCS_TYPE`.

3. If `VCS_TYPE` is `git`:
   Let `REPO_VCS_TYPE` = `VCS_TYPE`.

   （`VCS_TYPE` が `auto`/`git`/`none` 以外の値になることはない——`## Load Config` で読み込み時に
   一元的に `none` へ正規化・警告済みのため。この Step -1 では `auto`/`git`/`none` の3値のみを
   想定すればよい）

4. If `VCS_AUTO_BRANCH` is `true` and `REPO_VCS_TYPE` is not `none`:
   Let `BRANCH_NAME` = `{VCS_BRANCH_PREFIX}{CR}`.
   Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_vcs.py branch {BRANCH_NAME} --repo {REPOS_MAP[repo]} --vcs-type {REPO_VCS_TYPE} --base-ref {VCS_BASE_BRANCH} --ignore-path {WORKSPACE_ROOT}/{XDDP_DIR} --ignore-path {WORKSPACE_ROOT}/{DOCS_DIR}`
   If exit code ≠ 0: report the error and stop.
   （`--base-ref {VCS_BASE_BRANCH}` は新規ブランチ作成時のみ使用され、既存ブランチへの切替時は
   無視される。`--ignore-path` は dirty 判定の除外指定。`{XDDP_DIR}`・`{DOCS_DIR}` を当該リポジトリ内に
   置く構成では、工程1〜6 が生成した XDDP 成果物で必ず dirty になり工程7が冒頭で停止してしまうため、
   これらのディレクトリを判定対象から外す。両ディレクトリがリポジトリ外にある一般的な構成では
   スクリプト側で無視されるため従来と同一の判定になる）
   If exit code = 0: Tell the user `"✅ 作業ブランチ \`{BRANCH_NAME}\` に切り替えました"`。

5. If `REPO_VCS_TYPE` is not `none` and `{CR_PATH}/07_coding/{repo}/work/base-commit.json` does not exist:
   Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_vcs.py status --repo {REPOS_MAP[repo]} --vcs-type {REPO_VCS_TYPE} --ignore-path {WORKSPACE_ROOT}/{XDDP_DIR} --ignore-path {WORKSPACE_ROOT}/{DOCS_DIR}` → `STATUS`,
   and `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_vcs.py head --repo {REPOS_MAP[repo]} --vcs-type {REPO_VCS_TYPE}` → `head`, `branch`.
   If `STATUS` is `clean` and `head` is not null: Write `{"head": "{head}", "branch": {branch を JSON の文字列か null で}, "recorded": "{TODAY}"}` to that file.
   Otherwise do not write it, and tell the user that the commit before coding could not be recorded (`STATUS` が `dirty`/`unknown`, or no commit yet), so a later revert of SPs deleted from the CRS falls back to the branch point.
   Do not overwrite an existing file (a rerun of 工程7 keeps the commit from before the first coding).
   （CRS から消えた SP のコードを戻す先〔共通プロシージャ「## Propagate CRS Changes」〕に使う。コードを書く前なので、`head` は CR が変える前のコミットである）

**設計メモ（`{REPO_VCS_TYPE}` と `{VCS_TYPE}` の使い分け）:** 以降のコミット・status・revert 呼び出しは、
Step -1 で解決済みの `{REPO_VCS_TYPE}` ではなく生設定値 `{VCS_TYPE}` を渡す（意図的な選択）。
`{REPO_VCS_TYPE}` は Step -1 実行時点の一時変数であり、`/xddp-07-code {CR}` が設計エラー差し戻し後に
再実行される（Step -1 から再度実行される）運用を考えると、後続ステップで `{VCS_TYPE}` を毎回
`resolve_vcs_type()` に渡して再解決する方が、遠く離れたステップ間で一時変数を引き回すよりも状態管理が
単純で取り違えの余地がない（`resolve_vcs_type()` の再解決コストは `.git` 存在確認1回のみで軽微）。

## Step -0.5: Propagate CRS Changes

Read `~/.claude/skills/xddp-common/procedures/propagate-crs-changes.md`, apply "## Propagate CRS Changes" with:
  CR: {CR}, CR_PATH: {CR_PATH}, TODAY: {TODAY}, REPOS_KEYS: {REPOS_KEYS}, IS_MULTI: {IS_MULTI}, REPOS_MAP: {REPOS_MAP},
  WORKSPACE_ROOT: {WORKSPACE_ROOT}, XDDP_DIR: {XDDP_DIR}, DOCS_DIR: {DOCS_DIR},
  VCS_TYPE: {VCS_TYPE}, VCS_BASE_BRANCH: {VCS_BASE_BRANCH}, VCS_AUTO_BRANCH: {VCS_AUTO_BRANCH}, VCS_BRANCH_PREFIX: {VCS_BRANCH_PREFIX},
  STEP_NUM: 7, CAN_DEFER: false, ASK_DEFERRED: true, INCLUDE_ADDITIONS: true
  （`ENTRY_ACTION` = `resume` の場合のみ追加）REBUILD_REPOS: {`AFFECTED_REPOS` のうち、`code:{repo}` が `DONE_UNITS` に無い repo と、`propagate-crs-changes.md` の手順5 の 2. の `ON_CR_BRANCH(repo)` が false になる repo}
→ let `PROPAGATION_NOTE`（空でなければ単位 `propagation` に残す）, `LEFT_TO_STEP`.
If the procedure says to stop: stop here.

続きからのときは、派生の後に次を行う:
- 派生が書き換えた CHD（cross を含む）・コーディングメモを `refresh` し、CHD を書き換えた repo（cross）の `verify:` を「取り消す範囲」の表のとおり `drop` する。
- `DONE_UNITS` に `code:{repo}` があり、`LEFT_TO_STEP` にも `code:{repo}` がある repo: 表のとおり `drop` し、続けて `code:{repo}` を `begin` して、`PARTIAL_REPOS` に足す（足りない分を Step A で書く）。

## Step 0: Determine Implementation Order and Check for Circular Dependencies

Read `~/.claude/skills/xddp-rules/xddp.coding.rules.md` to get `CODING_RULES`.

If `HAS_CROSS`:
  Read `{CR_PATH}/06_design/cross/CHD-{CR}-cross.md` and extract the "実装依存関係" table.

  **Circular dependency check:**
  Build a directed graph from the 実装依存関係 table (提供リポジトリ → 消費リポジトリ edges).
  Detect cycles using DFS or topological sort. If a cycle is found (e.g., repo-a → repo-b → repo-a):
  > ⛔ 循環依存が検出されました: {検出したパス（例: repo-a → repo-b → repo-a）}
  > `{CR_PATH}/06_design/cross/CHD-{CR}-cross.md` の「実装依存関係」テーブルを見直してください。
  Stop and wait for user to fix the cross/CHD.

  If no cycle: determine `IMPL_ORDER` by topological sort of the dependency graph.
  (Provider repos come before their consumers. E.g., if repo-a provides POST /jobs consumed by repo-b → implement repo-a first.)

Else:
  `IMPL_ORDER` = `AFFECTED_REPOS` in REPOS: definition order.

## Step 0.5: Mark In-Progress

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 7, STATE: 🔄 進行中,
  DETAIL_STEP: （`ENTRY_ACTION` = `start` の場合）`Step A: コーディング中` ／（`resume` の場合）`再開（{DONE_UNITS の最後} の次から）`。`DONE_UNITS` が空なら `再開`
If `IS_MULTI`, append per-repo progress table for step 7（既にあれば足さず、行の値だけを合わせる）:
```markdown
## 工程7 コーディング進捗（リポジトリ別）
| リポジトリ | 状態 | 完了日 |
|---|---|---|
{for each repo in IMPL_ORDER: | {repo} | ⏳ 未着手 | - |}
{if HAS_CROSS: | cross/検証 | ⏳ 未着手 | - |}
```

## Step A-Pre: Load Coding Quality Rules and Project Memory

`CODING_RULES` is already loaded in Step 0（repo非依存のためここでの再読み取りは不要）。
`RULEBOOK_CONTEXT` は repo 依存のため Step 0 では読み込んでいない。Step A・Step B それぞれの
`For each {repo}` ループ内で `## Load Steering Context` を呼び出し、repo ごとに取得する。

Let `CODE_AGENT_SHARED` =
  CR_NUMBER: {CR}
  TODAY: {TODAY}
  CODING_RULES: {pass CODING_RULES content as-is}
  ADDITIONAL_REFS: {CR_PATH}/06_design/cross/CHD-{CR}-cross.md (pass if exists — interface contract reference)
（`{repo}` に依存しないため、Step A・Step B の両独立ループからこの1箇所の定義をそのまま参照できる）

## Step A: Implement Code Changes (in dependency order)

For each `{repo}` in `IMPL_ORDER` (sequentially — do not parallelise to respect implementation order):

単位 `code:{repo}`。`done` なら、この repo の残り（`crs_rewritten_refs.py record`・エージェントの呼び出し・進捗表の更新）を飛ばす。
始めるときは「取り消す範囲」の表の取り消しをしてから `begin` し、エージェントが終わったら `done` にする。

Update per-repo progress table: `| {repo} | 🔄 進行中 | - |`

Read `~/.claude/skills/xddp-common/procedures/load-steering-context.md`, apply "## Load Steering Context" with:
  XDDP_DIR: {XDDP_DIR}
  REPO_NAME: {repo}
→ let `RULEBOOK_CONTEXT`.

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Discover CHD Files" with:
  CR_PATH: {CR_PATH}, REPO_NAME: {repo}, CR: {CR}
→ let `CHD_CONTENT_FILES`.

coder を呼ぶ前に Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_rewritten_refs.py record --cr-path {CR_PATH} --cr {CR} --consumer code:{repo} --from chd:{repo} --step 7 --today {TODAY}`（コードは CHD から書くので、CHD を作った時点の SP の本文を写す。失敗したら stderr を ⚠️ で Step D の報告に出して続ける）。

**Agent tool** `subagent_type=xddp-coder-agent`:
```
REPO_NAME: {repo}
REPO_PATH: {REPOS_MAP[repo]}
CHD_FILES: {CHD_CONTENT_FILES}
OUTPUT_MEMO: {CR_PATH}/07_coding/CODING-{CR}-{repo}.md
（`PARTIAL_REPOS` にある repo の場合のみ追加）CONTINUE_PARTIAL: true
{CODE_AGENT_SHARED を展開}
RULEBOOK_CONTEXT: {RULEBOOK_CONTEXT}
```

Wait for completion. If the agent reports CHD Before/After discrepancies, relay to the user.

Update per-repo progress table: `| {repo} | ✅ 完了 | {TODAY} |`

## Step A2: 「未実施」の確認

全 repo のコーディングの後（`code:{repo}` が `done` で飛ばした repo も含む）、`IMPL_ORDER` の repo ごとに Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/chd_scope_check.py check --cr-path {CR_PATH} --cr {CR} --repo {repo}` → `pending`（コーディングメモの「未実施（人の判断が必要）」の行）。
終了コードが 0 でない repo は、コーディングメモの「## 設計書に無い変更」を読んで、その行を拾う。
全 repo で1件も無ければ、Step B へ進む。

あれば、全 repo 分を1回にまとめて示し、答えを待つ:
> ⚠️ 実装するには要求かリポジトリ間の約束を変える必要があると AI が判断し、実装していないものがあります。行ごとに選んでください。
> | # | リポジトリ | ファイル | 理由 | 対応する SP |
> 1. 要求・約束を変えずに実装する（どう実装するかを書いてください）
> 2. 要求・約束を変える（工程7 を差し戻して止まります）

先に `1` の行を実装する。その行がある repo ごとに、Step A のその repo の手順をもう一度行う（単位 `code:{repo}` は「取り消す範囲」の表のとおり取り消してから `begin` する）。coder には次を足す:
```
CONTINUE_PARTIAL: true
HUMAN_DECISIONS: {その repo の行ごとの、ファイル・理由・SP・人が書いた方針}
```
終わったら、その repo の `check` をやり直す。`2` と答えた行のほかに `pending` が残っていれば、残った行をもう一度尋ねる。

`2` の行が1件でもあれば:
- Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
    CR_PATH: {CR_PATH}, STEP_NUM: 7, STATE: 🔁 差し戻し
- 再開の記録を消す。Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_resume.py clear --cr-path {CR_PATH} --step 7`（失敗したら stderr を ⚠️ で示して続ける）
- `2` の行の一覧を添えて、次を案内して止まる:
  > 🔁 要求か約束を変えてから、`/xddp-07-code {CR}` を再実行してください。
  > - 要求を変える: `{CR_PATH}/03_change-requirements/review/03_change-requirements-review.md` の「2. 指摘事項と対応内容」に、変える内容を `⬜ 未対応` の行で足してから `/xddp-revise {CR} req` を実行する（未対応の行が無いと止まるため）
  > - リポジトリ間の約束を変える: cross の DSN の「3. インタフェース設計」（順序が変わるなら「4. 実装依存順序」も）を直し、`/xddp-06-design {CR}` で cross の CHD を作り直す（CHD だけを直しても、工程6 が DSN から作り直すと元に戻るため）

## Step B: Static Verification (per repo)

Read `~/.claude/skills/xddp-common/procedures/check-chd-scope.md`, apply "## Check CHD Scope" with:
  REPOS: {IMPL_ORDER の全 repo。Step C からやり直すときは、その repo だけ}, CR_PATH: {CR_PATH}, CR: {CR}
→ let `SCOPE_RESULTS_FILES`, `PENDING_ITEMS`.
（検証を飛ばす repo も照らす。未実施の行を見るため）

（全 repo を飛ばすときは、次の2つの Progress Update を行わない）

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 7, STATE: 🔄 進行中, DETAIL_STEP: `Step B: 静的検証・コードレビュー中`
Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 8, STATE: 🔄 進行中, DETAIL_STEP: `Step B: 静的検証・コードレビュー中`

For each `{repo}` in `IMPL_ORDER`:

単位 `verify:{repo}`（記録は `--step 7`。進捗表の 8 とは別）。検証の前に `CHECK_KEY`（検証した内容のしるし）を求める。次の3つの組:
- `digest`: 次のファイルを1行に1つ（絶対パス）、`xddp_resume.py digest --base {CR_PATH} --files-stdin` の標準入力に渡した値
  - その repo の CHD（インデックスとバッチ）・CRS・コーディングメモ
  - Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_vcs.py changed-files --repo {REPOS_MAP[repo]} --vcs-type {VCS_TYPE} --since {`07_coding/{repo}/work/base-commit.json` の head} --ignore-path {WORKSPACE_ROOT}/{XDDP_DIR} --ignore-path {WORKSPACE_ROOT}/{DOCS_DIR}` の `files`
    （`{REPOS_MAP[repo]}` からの相対パス。絶対パスにして渡す）
- `branch`: `xddp_vcs.py head --repo {REPOS_MAP[repo]} --vcs-type {VCS_TYPE}` の `branch`
- `commands`: その repo に効く `VERIFY_LINT_COMMAND`・`VERIFY_BUILD_COMMAND`・`VERIFY_TYPECHECK_COMMAND` の値（repo ごとの上書きを含む）

`base-commit.json` が無い・`changed-files` が失敗した・`known` が false の repo は、`CHECK_KEY` を空とする（比べられない）。
`verify:{repo}` が `done` で、`CHECK_KEY` が空でなく、`SAVED_NOTES` の `check_key` と同じなら、この repo の検証を飛ばす（合格として扱う）。
それ以外は、尋ねずに、表のとおり取り消してから検証する。

Read `~/.claude/skills/xddp-common/procedures/load-steering-context.md`, apply "## Load Steering Context" with:
  XDDP_DIR: {XDDP_DIR}
  REPO_NAME: {repo}
→ let `RULEBOOK_CONTEXT`.

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Discover CHD Files" with:
  CR_PATH: {CR_PATH}, REPO_NAME: {repo}, CR: {CR}
→ let `CHD_CONTENT_FILES`.

Read `~/.claude/skills/xddp-common/procedures/run-verification-tools.md`, apply "## Run Verification Tools" with:
  REPO_NAME: {repo}, REPO_PATH: {REPOS_MAP[repo]}, CR_PATH: {CR_PATH}, CR: {CR}
→ let `TOOL_RESULTS_FILE`, `TOOL_ALL_PASS`, `TOOL_USAGE_ERROR`, `TOOL_USAGE_ERROR_DETAIL`.
（`{repo}` ごとの実行結果を後続 Step C の判定に使うため、辞書 `TOOL_ALL_PASS_BY_REPO[repo]`・
`TOOL_USAGE_ERROR_BY_REPO[repo]`・`TOOL_USAGE_ERROR_DETAIL_BY_REPO[repo]` に記録する）

**Agent tool** `subagent_type=xddp-verifier-agent`:
```
REPO_NAME: {repo}
CHD_FILES: {CHD_CONTENT_FILES}
CRS_FILE: {CR_PATH}/03_change-requirements/CRS-{CR}.md
CODING_MEMO: {CR_PATH}/07_coding/CODING-{CR}-{repo}.md
SCOPE_RESULTS_FILE: {SCOPE_RESULTS_FILES[repo]}（空文字列の場合は省略）
TOOL_RESULTS_FILE: {TOOL_RESULTS_FILE}（空文字列の場合は省略）
TOOL_USAGE_ERROR_DETAIL: {TOOL_USAGE_ERROR_DETAIL}（空文字列の場合は省略。`TOOL_RESULTS_FILE` とは
  相互排他のため両方が同時に渡ることはない。使用法エラー時に Section J が「➖ 未設定」という事実と
  異なるラベルを記録することを防ぐ）
OUTPUT_FILE: {CR_PATH}/08_code-review/VERIFY-{CR}-{repo}.md
{CODE_AGENT_SHARED を展開}
RULEBOOK_CONTEXT: {RULEBOOK_CONTEXT}
```

Read the verification report.
`TOOL_USAGE_ERROR` が false・`TOOL_ALL_PASS` が true・報告の「総合判定」が ✅ 合格 のときだけ、`verify:{repo}` を `done` にし、検証の前に求めた `CHECK_KEY` を残す。

## Step B-cross: Cross-repo Interface Verification (only when HAS_CROSS = true)

After all per-repo verification is complete, verify that the cross/CHD interface commitments were honoured.

単位 `verify:cross`（記録は `--step 7`）。Let `CROSS_DIGEST` = cross CHD と、`IMPL_ORDER` の全 repo のコーディングメモを `xddp_resume.py digest` に渡した値。
`done` で、`SAVED_NOTES` の `digest` が `CROSS_DIGEST` と同じなら、この Step を飛ばす（合格として扱う）。それ以外は、`verify:cross` を `drop` してから検証する。

Update per-repo progress table: `| cross/検証 | 🔄 進行中 | - |`

Read `~/.claude/skills/xddp-common/procedures/load-steering-context.md`, apply "## Load Steering Context" with:
  XDDP_DIR: {XDDP_DIR}, INCLUDE_CROSS: true（`REPO_NAME` は渡さない）
→ let `CROSS_RULEBOOK_CONTEXT`.

**Agent tool** `subagent_type=xddp-verifier-agent`
（`CODE_AGENT_SHARED` は使用しない。設計根拠: docs/adr/ADR-0003-verify-cross-agent-params.md）:
```
CR_NUMBER: {CR}
REPO_NAME: cross
RULEBOOK_CONTEXT: {CROSS_RULEBOOK_CONTEXT}
CHD_FILES: [{CR_PATH}/06_design/cross/CHD-{CR}-cross.md]
CRS_FILE: {CR_PATH}/03_change-requirements/CRS-{CR}.md
CODING_MEMOS: [{CR_PATH}/07_coding/CODING-{CR}-{repo}.md for each repo in IMPL_ORDER]
OUTPUT_FILE: {CR_PATH}/08_code-review/VERIFY-{CR}-cross.md
TODAY: {TODAY}
VERIFICATION_TASK: |
  Verify that the cross/CHD "インタフェース変更サマリ" is fully implemented:
  - "追加": confirm the interface was added in the provider repo's CODING memo
  - "変更": confirm the change matches the CODING memo
  - "削除": confirm the interface was removed from the provider repo, and that no consumer repo in the 実装依存関係 table still references it
  For each mismatch, flag as NG with details.
```

Read the verification report. NG が1件も無ければ、`verify:cross` を `done` にする（`CROSS_DIGEST` を残す。進捗表の行は NG でも ✅ になるので、判断に使わない）。
If NG items exist:
> ⚠️ クロスリポジトリ インタフェース検証NG: `{CR_PATH}/08_code-review/VERIFY-{CR}-cross.md` を確認してください。
> 実装とインタフェース変更サマリの不一致があります。実装を修正するか、cross/CHD を更新してください。

Update per-repo progress table: `| cross/検証 | ✅ 完了 | {TODAY} |` (even if NG — NG is handled above)

## Step C: Handle Verification Result

⚠️ 要確認 は NG に数えない。

（検証を飛ばした repo・cross は合格として扱う。`TOOL_USAGE_ERROR_BY_REPO` = false、`TOOL_ALL_PASS_BY_REPO` = true とみなす）

まず、対象 repo 全件（Step B が `For each {repo} in IMPL_ORDER` でループした repo 全件）について
`TOOL_USAGE_ERROR_BY_REPO` を確認し終える（1件目で判定を打ち切らない）。`true` の repo が1件でも
あれば、該当する repo **全件**分のエラー内容を1回のブロックにまとめて案内し、Step C 全体
（後続の `TOOL_ALL_PASS_BY_REPO` チェック・既存の実装バグ／設計エラー分類のいずれも含む）を
その時点で打ち切る（他 repo に真の検証失敗が同時にあっても、その判定には進まない——設定不備・
スクリプト自体の異常を先に解消しないと判定結果自体を信頼できないため）。使用法エラーがあった repo は
「実装バグ」「設計エラー」いずれの既存NG分類にも当てはめない（この分岐では `TOOLRUN-{CR}-{repo}.md`
は作成されていないため、ファイルではなく `TOOL_USAGE_ERROR_DETAIL_BY_REPO[repo]`（Bash 呼び出し
stderr）を直接引用する）:
> ⚠️ 実ツール実行スクリプト（`xddp_verify_tools.py`）の呼び出し自体が失敗しました（{repo}）。
> 以下のエラー内容を確認し、`xddp.config.md` の
> `VERIFY_LINT_COMMAND`/`VERIFY_BUILD_COMMAND`/`VERIFY_TYPECHECK_COMMAND` 設定またはスクリプト
> 自体の不具合を確認してください:
> ```
> {TOOL_USAGE_ERROR_DETAIL_BY_REPO[repo]}
> ```
（上記引用ブロックは `TOOL_USAGE_ERROR_BY_REPO[repo] = true` の repo それぞれについて1つずつ、
まとめて提示する。）

対象 repo 全件で `TOOL_USAGE_ERROR_BY_REPO` が `false`（使用法エラーなし）だった場合のみ、
次に `TOOL_ALL_PASS_BY_REPO` を確認する。
いずれかの repo で `false`（設定されたコマンドが実際に非0終了した＝真の検証失敗）の場合、
その repo の `xddp-verifier-agent` の総合判定に関わらず ❌ NG として扱う
（`## Run Verification Tools`「設計方針」参照——終了コードによる決定的判定を優先する）。
このNGも既存の「NG list and classify each: 実装バグ／設計エラー」の分類対象に含める。分類の
判断材料には `xddp-verifier-agent` が出力する Section J の原因要約を用いる：lint/build/typecheck
の失敗は多くの場合「実装バグ」（コード側の誤り）だが、CHD 自体が矛盾したインタフェース型・
ビルド設定を指定していたことが原因と Section J が示す場合は「設計エラー」として扱う。

**If all ✅ pass (all repos + cross/ if applicable):**
- 工程7 を最後に ✅ にする（工程7 の更新で再開の記録が消えるため、間で止まっても続きから完了できる）。
  先に `xddp_resume.py status`（`--step 7`）の `notes` から `propagation` の値を読んでおく（Step D の報告に使う）。
  Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
    CR_PATH: {CR_PATH}, STEP_NUM: 8, STATE: ✅ 完了, DETAIL_STEP: `-`,
    ARTIFACT_LINK: `[08_code-review/](08_code-review/)`
  Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
    CR_PATH: {CR_PATH}, STEP_NUM: 7, STATE: ✅ 完了, DETAIL_STEP: `-`,
    ARTIFACT_LINK: `[07_coding/](07_coding/)`,
    NEXT_COMMAND: `/xddp-09-test {CR}`

  **VCS commit:**
  Read `~/.claude/skills/xddp-common/procedures/vcs-auto-commit.md`, apply "## VCS Auto-Commit" with:
  PROCESS_STEP: 7, REPO_LIST: VCS_TARGET_REPOS, COMMIT_MESSAGE: "{CR} 工程7コーディング完了"
  （`VCS_TARGET_REPOS` は Step -1 で解決済みの値をそのまま使う。コミットを progress.md 更新の**後**に
  置くのは意図的な配置——`git commit` の失敗（`user.email` 未設定・pre-commit フック拒否等）で
  コード変更・静的検証がすべて成功しているのに工程完了が progress.md に記録されないまま停止する
  事態を避けるため。設計判断の詳細は `docs/adr/ADR-0011-vcs-abstraction.md` Decision 20 を参照）

**If ❌ NG (any repo):**
- どの分類でも、止まる直前（`Stop.` の前）に、次を実行し、stdout の全文をそのまま示す（要約・言い換え・省略をしない。コードブロックで囲まず、Markdown の本文として書く。失敗したら stderr を ⚠️ で示す）。Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/chd_scope_check.py report --cr-path {CR_PATH} --cr {CR} --ng --repo {repo}`（`--repo` は `IMPL_ORDER` の全 repo について繰り返す。HAS_CROSS なら `--repo cross` も足す）
  人が「取り消す」と答えたら、`~/.claude/skills/xddp-common/procedures/check-chd-scope.md` を読み直し、その取り消しの手順で戻す。
- Read NG list and classify each:
  - **`PENDING_ITEMS` の行の SP の NG**（未実施）: 下の3つに分類せず、コードを直さない。Step A2 に戻る。
  - **仕様が決まらない NG**（報告の「仕様が決まらない:」）: DO NOT fix code. どちらの読み方が正しいかを選ばない。下の「Design error」と同じ Progress Update と再開の記録の削除を行い、次を案内して止まる（CHD の誤りの案内と、変更を破棄する案内は出さない。ほかの NG があれば、その一覧も添える）:
    > ❌ 静的検証NG：仕様どうしが食い違うか、二通りに読めるため、コードが正しいかを決められません。
    > {決めること。報告の NG の内容}
    > - CRS の SP の場合: `{CR_PATH}/03_change-requirements/review/03_change-requirements-review.md` の「2. 指摘事項と対応内容」に、決めた内容を `⬜ 未対応` の行で足してから `/xddp-revise {CR} req` を実行する
    > - リポジトリ間の約束の場合: cross の DSN の「3. インタフェース設計」を直し、`/xddp-06-design {CR}` を再実行する
    > 直した後に `/xddp-07-code {CR}` を再実行してください。
  - **Implementation bug** (coding mistake): Fix directly in source code（直すために CHD に無い変更をしたら、コーディングメモの「## 設計書に無い変更」に理由と SP を足す）, then re-run Step B for that repo（続けて、HAS_CROSS なら Step B-cross も行う。`verify:cross` が取り消されるため）.
  - **Design error** (CHD itself is incorrect): DO NOT fix code. Instruct the user:
    > ❌ 静的検証NG：設計書（CHD）に誤りが検出されました。
    > `{CR_PATH}/08_code-review/VERIFY-{CR}-{repo}.md` の NG 内容を確認し、
    > `/xddp-06-design {CR}` を再実行して設計書を修正してください。
    > 設計書修正後に `/xddp-07-code {CR}` を再実行してください。
    Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
      CR_PATH: {CR_PATH}, STEP_NUM: 8, STATE: 🔁 差し戻し
    再開の記録を消す（次の `/xddp-07-code` が、直した設計書で全リポジトリを行うように）。Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_resume.py clear --cr-path {CR_PATH} --step 7`
    （失敗したら stderr を ⚠️ で示して続ける）

    > {VCS_AUTO_BRANCH が true の場合} 工程7で作成した作業ブランチ `{VCS_BRANCH_PREFIX}{CR}` への変更を
    破棄する場合:
    > {VCS_AUTO_BRANCH が false の場合} 現在の作業ツリーへの変更を破棄する場合（`VCS_AUTO_BRANCH: false`
    のためブランチは自動作成されていません）:
    > 以下を対象リポジトリごとに実行してください:
    > - `{repo}`: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_vcs.py revert --repo {REPOS_MAP[repo]} --vcs-type {VCS_TYPE} --untracked`
    > VCS_TYPE: none の場合はこの操作はスキップされます。

    （上記引用ブロックの `- ` 行は `VCS_TARGET_REPOS`（未解決の場合はその場で `## Resolve VCS Target
    Repos` を apply して解決する）の各 `{repo}` について1行ずつ展開して提示する。この括弧書きは
    実装者・実行 AI 向けの生成指示であり、ユーザーへは表示しない）
    Stop.
- If re-run after code fix is still NG: Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
    CR_PATH: {CR_PATH}, STEP_NUM: 8, STATE: 🔁 差し戻し
  instruct manual review.

## Step D: Report in Japanese

Step -0.5 の `PROPAGATION_NOTE`（`propagation` に残した値。無ければ、この実行で得た値）が空でなければ、そのまま示す。
報告の直前に、次を実行する（前に得た内容や記憶で代えない）。Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/chd_scope_check.py report --cr-path {CR_PATH} --cr {CR} --repo {repo}`（`--repo` は、検証を飛ばした repo も含め `IMPL_ORDER` の全 repo について繰り返す。HAS_CROSS なら `--repo cross` も足す）
stdout の全文を報告に入れる。要約・言い換え・省略・並べ替えをしない（人はこの一覧だけを見て決めるため）。コードブロックで囲まず、Markdown の本文として書く（見出しと箇条書きを整形して表示するため）。コマンドが失敗したら、stderr を ⚠️ で示し、`{CR_PATH}/08_code-review/` の `VERIFY-` の「要確認」を見るよう伝える。ほかに伝えることは、その後に書く（同じことを繰り返さない）。
人が「取り消す」と答えたら、`~/.claude/skills/xddp-common/procedures/check-chd-scope.md` を読み直し、その取り消しの手順で戻す（ほかの方法では、退避が残らず変更が失われる）。
