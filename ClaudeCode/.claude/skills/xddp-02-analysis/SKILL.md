---
name: xddp-02-analysis
description: XDDP フェーズ1: 要求分析メモを生成し、別コンテキストでAIレビュー→修正ループを実施する。「要求分析して」「ANA作って」などで起動する。
argument-hint: "[CR番号]"
---

You are orchestrating **XDDP Step 02 — Requirements Analysis**.

> This step determines whether the CR solves the right problem. A missed ambiguity or misclassified requirement here cascades as a costly defect through every downstream artifact. Orchestrate with rigor.

**Arguments:** $ARGUMENTS = [CR_NUMBER] (optional)

---

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## CR Resolution" with $ARGUMENTS → let `CR`, `REST_ARGS`.
Let `TODAY` = today's date (YYYY-MM-DD).

(xddp.config.md lookup done in xddp-common/SKILL.md「## CR Resolution」; reuse WORKSPACE_ROOT, XDDP_DIR,
DOCS_DIR, DOCS, REPOS_KEYS, IS_MULTI, CR_PROFILE.)
Let `CR_PATH` = `{WORKSPACE_ROOT}/{XDDP_DIR}/{CR}`.
Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Resolve Step Profile" with `CR_PATH`, `STEP: 2`
→ `STEP_MERGE_CRS`, `STEP_REVIEW_ROUNDS`, `CRS_NEXT_DOC`.

## Step -0.5: Step Entry

Read `~/.claude/skills/xddp-common/procedures/step-entry.md`, apply "## Step Entry" with:
  CR: {CR}, CR_PATH: {CR_PATH}, STEP_NUM: 2, CR_PROFILE: {CR_PROFILE}, DEVELOPMENT_MODE: {DEVELOPMENT_MODE},
  TARGET_FILES: [{CR_PATH}/02_analysis/ANA-{CR}.md, {CR_PATH}/02_analysis/review/02_analysis-review.md,
    （`STEP_MERGE_CRS` = `true` の場合のみ追加）{CR_PATH}/03_change-requirements/CRS-{CR}.md, {CR_PATH}/03_change-requirements/review/03_change-requirements-review.md],
  REDO_TEXT: 作り直す（今の成果物は `work/backup/` に退避する。§3 の回答や人の修正は引き継がれない）,
  FLOW: （`STEP_MERGE_CRS` = `true` の場合）`merged` ／（それ以外）`normal`
→ let `ENTRY_ACTION`, `GATE_LABEL`, `DONE_UNITS`, `BEGUN_UNITS`, `SAVED_NOTES`, `OUTPUTS_CHANGED`, `STALE_REVIEWS`.
If `ENTRY_ACTION` = `stop`: stop here.
Read `~/.claude/skills/xddp-common/procedures/resume-units.md`（以降の各手順で守る）.

**成果物を作る単位を始めるときに、取り消す記録と退避するファイル**（「## Resume Units」の決まり3）:

| 経路 | 単位 | `drop --unit-prefix` に渡す名前 | 退避するレビューファイル・記録 |
|---|---|---|---|
| `normal` | `ana` | `ana reflect review: gate: final: rulebook` | `{CR_PATH}/02_analysis/review/02_analysis-review.md`・`{CR_PATH}/02_analysis/work/ana-answers.json` |
| `merged` | `ana` | `ana reflect crs review: rulebook` | `{CR_PATH}/03_change-requirements/review/03_change-requirements-review.md`・`{CR_PATH}/02_analysis/work/ana-answers.json` |
| `merged` | `crs` | `crs review: rulebook` | `{CR_PATH}/03_change-requirements/review/03_change-requirements-review.md` |

## Step 0: Import Knowledge from DOCS_DIR

> **Role split with existing Step A0:**
> - Step 0 (this step): imports **approved knowledge from closed CRs** from `baseline_docs/`.
>   Targets: approved specs, finalized lessons, glossary.
> - Step A0 (existing): imports **in-progress knowledge from the current workspace** from `{XDDP_DIR}/lessons-learned.md`.
>   Filters on `#要求分析` `#仕様定義` `#見落とし` tags via the tag index (selective read, not full-file read) and passes results to analyst-agent as `LESSONS_CONTEXT`.
> Both steps read from different sources (finalized vs. in-progress) — their roles do not overlap.

1. （`DOCS_DIR`/`DOCS`/`REPOS_KEYS` は CR Resolution で取得済みのためここでの再読み取りは不要）
   If `REPOS:` is absent or empty, report error and stop.

2. Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Resolve Affected Repos" with:
     REPOS_KEYS: {REPOS_KEYS}, IS_MULTI: {IS_MULTI}, CR_PATH: {CR_PATH}, FILTER_BY_SPO: false
   → let `AFFECTED_REPOS`.

3. **参照先パスの解決（決定的処理はスクリプトへ委譲）:**
   本手順で Read するのは絞り込みの入力となる `{CR_PATH}/01_requirements/` 直下の変更要求書のみ（サブフォルダは読まない）。
   `{DOCS}` と latest-specs の直接列挙・上位 N 件の代わりの読み方・正規化・区切り文字ガード・
   `DOMAIN_REF_MODE` 判定は `domain_refs.py` が決定的に行い、絞り込んで確定した**既存知識の参照先ファイルは Read しない**
   （実体の読解は Step A で xddp-analyst-agent が行う）。

   `resume-units.md` の決まり1・2 により単位 `ana` を終わったものとして扱うときで、かつ `{CR_PATH}/.step0-domain-refs.json` があれば、
   `REFS_REUSED` = true とし、3-0・3-1 を行わず、このファイルで 3-2 を行う（ANA を作ったときの参照先をそのまま使う。
   決まり1 の「参照先の解決は続きからでも行う」は、このファイルを読むことで満たす）。それ以外は `REFS_REUSED` = false。

   3-0. `{CR_PATH}/01_requirements/` 直下の `.md` を Read し、以降の照合に使う
        **キーワード集合**（UR の対象語・モジュール名・機能名等）を抽出する。
        これは絞り込みの入力であり、既存知識の読解ではない（変更要求書は CR 固有の小さな文書であり、
        Step A で子エージェントも読むが、親側でも絞り込みのために必要なため重複を許容する）。
        抽出結果を改行区切りで一時ファイル `{CR_PATH}/.step0-keywords.txt` へ書き出す。
        続けて、次を Bash 実行する:
        `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-02-analysis/scripts/domain_refs.py list --workspace-root {WORKSPACE_ROOT} --xddp-dir {XDDP_DIR} --docs {DOCS} --affected-repos {AFFECTED_REPOS をカンマ区切りにした文字列} {IS_MULTI の場合のみ}--is-multi`
        出力の一覧から、変更要求書の内容に関係しうる名前を選んで、一覧のとおりの綴りで
        `{CR_PATH}/.step0-names.txt` に1行1件で書き出す（無ければ空のファイル）。
        - 言葉が違っても、指しているものが同じ可能性があれば選ぶ（例: 「A から B へ送るデータ」と、
          提供が A・影響先が B のインタフェース）。迷うものは選ぶ。
        - 名前・目的・リポジトリだけで判断し、仕様書の中身は Read しない。
        終了コードが 0 以外なら、空の `.step0-names.txt` を書き、「⚠️ 仕様の一覧を出せなかったため、キーワードだけで
        参照先を選びます: {stderr}」と人に伝えて 3-1 へ進む。

   3-1. 次を Bash 実行する:
        `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-02-analysis/scripts/domain_refs.py resolve --workspace-root {WORKSPACE_ROOT} --xddp-dir {XDDP_DIR} --docs {DOCS} --affected-repos {AFFECTED_REPOS をカンマ区切りにした文字列} {IS_MULTI の場合のみ}--is-multi --keywords-file {CR_PATH}/.step0-keywords.txt --names-file {CR_PATH}/.step0-names.txt --out {CR_PATH}/.step0-domain-refs.json`

   3-2. 終了コード 0 の場合、`--out` で指定した JSON を Read し、
        `domain_ref_paths` を `DOMAIN_REF_PATHS`、`domain_ref_mode` を `DOMAIN_REF_MODE`、
        `stats.unresolved_related_modules` を `UNRESOLVED_RELATED_MODULES` として得る
        （`UNRESOLVED_RELATED_MODULES` は analyst には渡さず、完了の報告で人に示す）。
        `REFS_REUSED` = false で `stats.unknown_names` が空でなければ、一覧の綴りで `.step0-names.txt` を直し、3-1 を1回だけやり直す。
        `unselected_note` を `UNSELECTED_NOTE` として得る（analyst には渡さない）。
        空でなく、`REFS_REUSED` = false なら、そのまま人に示して進む（止めない）。
        終了コードが 0 以外の場合は人に報告して停止する（参照知識の欠落は ANA の品質に直結するため
        フォールバックしない）。

4. `DOMAIN_REF_PATHS`・`DOMAIN_REF_MODE` は手順3-2 で取得済みの値をそのまま使う
   （ANA への記録は Step A で xddp-analyst-agent が行う。Step 0 実行時点で ANA ファイルは未生成のため）。

## Step 0.5: Mark In-Progress
（`ENTRY_ACTION` = `resume_gate` なら、この Step は行わない）
Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 2, STATE: 🔄 進行中,
  DETAIL_STEP: （`ENTRY_ACTION` = `start` の場合）`Step A: ANA生成中` ／（`resume` の場合）`再開（{DONE_UNITS の最後} の次から）`。`DONE_UNITS` が空なら `再開`

`ENTRY_ACTION` = `start` のときだけ:
Read `~/.claude/skills/xddp-common/procedures/snapshot-phase-baseline.md`, apply "## Snapshot Phase Baseline" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 2

## Step A0: Reference Lessons Learned Log

Read `~/.claude/skills/xddp-common/procedures/load-lessons-context.md`, apply "## Load Lessons Context" with:
  LESSONS_FILE: {XDDP_DIR}/lessons-learned.md
  TARGET_TAGS: [#要求分析, #仕様定義, #見落とし]
→ let `LESSONS_CONTEXT`.

## Step A0.5: Load Domain Constraints

Read `~/.claude/skills/xddp-common/procedures/load-domain-constraints.md`, apply "## Load Domain Constraints" with:
  XDDP_DIR: {XDDP_DIR}
→ let `DOMAIN_CONSTRAINTS`.

Let `CLASSIFICATION_TASK` =
  In section "2. 要求レベル分類", process each UR in the requirements as follows:
  1. Transcribe the original text.
  2. Classify as UR / SR / SP:
     - UR: what the user wants to do (abstract, user perspective) → "〜したい" form
     - SR: what the system must do (behavior/constraint) → "〜のとき、〜して、〜する" form
     - SP: concrete spec (expressible as Before/After) → "〜を〜する" form
  3. Describe the classification rationale.
  4. Generate a CRS-ready expression (in the format matching the classification).
  5. Generate a rationale sentence for the CRS "理由" field (〜なので / 〜のため).
（CR プロファイルにも `{repo}` にも依存しないため、下記 Step A-profile（`STEP_MERGE_CRS` = true）と Step A（false）の
両方からこの1箇所の定義をそのまま参照する）

## Step A-profile: CR_PROFILE Branch

If `STEP_MERGE_CRS` = `true`:
  1. Read `~/.claude/skills/xddp-02-analysis/templates/02_req-analysis-memo-template.md`
     （テンプレート存在確認のフェイルファストプリチェック。読み取り内容は変数に捕捉せず、ファイル不在時は
     Read 自体のエラーで停止する）。
  2. （手順2・3 は単位 `ana`。入力: `{CR_PATH}/01_requirements/`、出力: `{CR_PATH}/02_analysis/ANA-{CR}.md`。`done` なら飛ばす）
     Use the **Agent tool** with `subagent_type=xddp-analyst-agent` and pass:
       ```
       CR_NUMBER: {CR}
       REQUIREMENTS_DIR: {CR_PATH}/01_requirements/
       TEMPLATE_FILE: ~/.claude/skills/xddp-02-analysis/templates/02_req-analysis-memo-template.md
       OUTPUT_FILE: {CR_PATH}/02_analysis/ANA-{CR}.md
       TODAY: {TODAY}
       （LESSONS_CONTEXT が空でない場合のみ追加）LESSONS_CONTEXT: {LESSONS_CONTEXT}
       DOMAIN_REF_MODE: {DOMAIN_REF_MODE}
       （DOMAIN_REF_PATHS が空でない場合のみ追加）DOMAIN_REF_PATHS: {各要素を ` ; ` で連結した1行}
       （DOMAIN_CONSTRAINTS が空でない場合のみ追加）DOMAIN_CONSTRAINTS: |
         {DOMAIN_CONSTRAINTS}
       CLASSIFICATION_TASK: |
         {pass CLASSIFICATION_TASK content as-is}
       LIGHT_DOC: `true`
       ```
     → generates `{CR_PATH}/02_analysis/ANA-{CR}.md`（軽量 ANA。出力範囲は `xddp-analyst-agent.md` の
     `LIGHT_DOC` 定義に従う）。
  3. Wait for the agent to complete and confirm the file was created. 単位 `ana` を `done` にする。
  3b. 「## Step B1.5: Confirm Ambiguities」の手順をそのまま実行する
      （答えを CRS の生成に使うため、仕様エージェントを呼ぶ前に行う）。
      単位 `crs` が `done` なら、尋ねずに同じ節の「件数だけを求めるとき」を行う。
  3c. 単位 `crs` が `done` でなければ、「## Step B1.6: Reflect Answers」を最後まで行う（ANA の AI レビューだけは、同節の手順3 の条件により行わない）。
  4. Resolve Glossary Paths for the spec-writer:
       Let `GLOSSARY_PATHS` = 次の候補パスのうち実在するファイルの絶対パスを ` ; ` で連結した1行:
         - `{DOCS}/glossary.md`
         - For each `{repo}` in `AFFECTED_REPOS`: `{DOCS}/{repo}/knowledge/glossary.md`
         - If `IS_MULTI`: `{DOCS}/cross/knowledge/glossary.md`
       該当ファイルが1件もない場合、`GLOSSARY_PATHS` は空文字列とする。
       （`AFFECTED_REPOS` は Step 0 手順2 で解決済みの値をそのまま用いる）
  5. （手順5・6 は単位 `crs`。入力: `{CR_PATH}/01_requirements/`・`{CR_PATH}/02_analysis/ANA-{CR}.md`、出力: `{CR_PATH}/03_change-requirements/CRS-{CR}.md`。`done` なら飛ばす）
     Use the **Agent tool** with `subagent_type=xddp-spec-writer-agent` and pass `MODE: create`:
       ```
       CR_NUMBER: {CR}
       MODE: create
       REQUIREMENTS_DIR: {CR_PATH}/01_requirements/
       ANA_FILE: {CR_PATH}/02_analysis/ANA-{CR}.md
       CRS_FILE: {CR_PATH}/03_change-requirements/CRS-{CR}.md
       TEMPLATE_FILE: ~/.claude/skills/xddp-03-req/templates/03_change-req-spec-template.md
       DEVELOPMENT_MODE: {DEVELOPMENT_MODE}
       （GLOSSARY_PATHS が空でない場合のみ追加）GLOSSARY_PATHS: {GLOSSARY_PATHS}
       TODAY: {TODAY}
       AUTHOR_NOTE: {CR_PROFILE} profile 統合生成
       LIGHT_DOC: `true`
       ```
     → generates `{CR_PATH}/03_change-requirements/CRS-{CR}.md`（軽量 CRS）。
  6. Run `artifact_lint.py --doc-type CRS` on the generated CRS file
     （生成直後のフェイルファスト構造チェック。後段のレビューループでも同じ lint が毎ラウンド実行
     されるが、目的が異なるため二重実行ではない — 本手順は生成エージェント自体の構造バグを
     レビューラウンドに進む前に検出するゲート、後段はレビュアーへ検査結果を渡すためのもの）:
       `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/artifact_lint.py --file {CR_PATH}/03_change-requirements/CRS-{CR}.md --doc-type CRS`
     → let `LINT_RESULTS`（stdout の JSON 1オブジェクト）。
     If any element of `LINT_RESULTS.crs.issues` has `"level": "error"`: report the errors to the user and stop
     （fixer を介さず即座に停止する。`LINT_RESULTS.ok` は常に `true` を返すフィールドのため判定に
     使わない。実際の構造検査結果は `LINT_RESULTS.crs.issues` 配列の `"level": "error"` 要素の有無で
     判定する）。止めるときは「再実行して「続きから」を選ぶと CRS を作り直します（今の CRS は `work/backup/` に移します）」と添える。
     エラーが無ければ、単位 `crs` を `done` にする。
  7. （手順8 のレビューループを飛ばすときは行わない）Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
       CR_PATH: {CR_PATH}, STEP_NUM: 2, STATE: 🔄 進行中, DETAIL_STEP: `Step A-profile: AIレビュー中（{CR_PROFILE}）`
  7b. Let `CRS_NEXT_DOCUMENT_TYPE` = `CRS_NEXT_DOC`（CRS を次に受け取る文書。`DEVELOPMENT_MODE` と工程5の扱いからスクリプトが決めている）。
  8. Read `~/.claude/skills/xddp-common/procedures/review-loop.md`, apply "## Review Loop" with:
       DOCUMENT_TYPE: CRS
       NEXT_DOCUMENT_TYPE: {CRS_NEXT_DOCUMENT_TYPE}
       CONFIG_KEY: REVIEW_MAX_ROUNDS.CRS
       （STEP_REVIEW_ROUNDS が空でない場合のみ追加）MAX_ROUNDS_OVERRIDE: `{STEP_REVIEW_ROUNDS}`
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
         AUTHOR_NOTE: レビュー指摘修正（{CR_PROFILE}, round {round}）
         LIGHT_DOC: `true`
       PROGRESS_CR_PATH: {CR_PATH}
       PROGRESS_STEP_NUM: 2
       EXTRA_REVIEWER_PARAMS:
         LIGHT_REVIEW: `true`
       RESUMABLE: true
  8b. `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_resume.py check-reviews --cr-path {CR_PATH} --step 2` を実行する。終了コードが 3 なら、手順9 へ進まず、`~/.claude/skills/xddp-common/procedures/resume-units.md` の「AI レビューが終わっていないとき」を行い、戻ったらこの手順をもう一度行う。人が「進む」と答えたときだけ、もう一度行わずに手順9 へ進み、手順13 の報告に「⚠️ CRS の AI レビューと修正が終わっていません（`{レビューファイル}`）」を1行添える。0・3 以外なら、stderr を ⚠️ で伝えて進む。
  9. Read `~/.claude/skills/xddp-common/procedures/regenerate-crs-excel.md`, apply "## Regenerate CRS Excel" with:
       CR_PATH: {CR_PATH}
       CR: {CR}
  10. 実ファイルの「## Step B3: Extract project-rulebook Candidates」の手順をそのまま実行する
     （Step B3 は要求書から命名規約・ADR・禁止事項・ドメイン制約を抽出して project-rulebook.md へ
     蓄積する知識ベース更新処理であり、この経路でも省略しない。CRS レビュー完了後・progress.md 更新前の
     本手順の位置で実行する）。
  11. Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
       CR_PATH: {CR_PATH}, STEP_NUM: 3, STATE: ⏭️ スキップ（工程2に統合）, DETAIL_STEP: `-`,
       ARTIFACT_LINK: `[CRS-{CR}.md](03_change-requirements/CRS-{CR}.md)`
       （工程2 を ✅ にすると再開の記録が消えるので、工程3 を先に更新する）
  12. Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
       CR_PATH: {CR_PATH}, STEP_NUM: 2, STATE: ✅ 完了, DETAIL_STEP: `-`,
       ARTIFACT_LINK: `[ANA-{CR}.md](02_analysis/ANA-{CR}.md)`,
       NEXT_COMMAND: `/xddp-04-specout {CR}`
       （`DEVELOPMENT_MODE` によらず `/xddp-04-specout` を案内する。`new` の場合はそこで工程4a・4b（工程5を飛ばす
       プロファイルなら工程5も）のスキップが記録され、次の工程へ案内が連鎖する）
  13. Tell the user:
     > CR プロファイル `{CR_PROFILE}` の設定により、工程2で軽量 ANA と CRS を統合生成し、CRS へAIレビューを実施しました。
     > **次のコマンド:** `/xddp-04-specout {CR}`
     `UNANSWERED_COUNT` が 1 以上なら、「確認が必要な点のうち未回答: {UNANSWERED_COUNT} 件（CRS で ❓ 未決になっています。テスト要求を要求にするかの行は「5. 未決事項」にだけ載ります）」を1行添える。
     `UNANSWERED_COUNT` が 1 以上で `DEVELOPMENT_MODE` が `new` 以外なら、「既存の処理に左右される未決は、工程4 で母体を調べた後に決めて、`/xddp-revise {CR} req` で反映できます」も1行添える。
     `UNRESOLVED_RELATED_MODULES` が空でなければ、Step D と同じ ⚠️ の警告を添える。
     `UNSELECTED_NOTE` が空でなければ、そのまま添える。
  14. Stop（実ファイルの Step A・Step B・Step B2・Step C・Step D には到達しない。Step B3 のみ上記
     手順10としてこの経路からも実行する）。

Else（`STEP_MERGE_CRS` = `false`）:
  下記の Step A 以降にそのまま進む。

## Step A: Generate Analysis Memo

単位 `ana`（入力: `{CR_PATH}/01_requirements/`、出力: `{CR_PATH}/02_analysis/ANA-{CR}.md`）。`done` なら飛ばす。

Use the **Agent tool** with `subagent_type=xddp-analyst-agent` and pass:
```
CR_NUMBER: {CR}
REQUIREMENTS_DIR: {CR_PATH}/01_requirements/
TEMPLATE_FILE: ~/.claude/skills/xddp-02-analysis/templates/02_req-analysis-memo-template.md
OUTPUT_FILE: {CR_PATH}/02_analysis/ANA-{CR}.md
TODAY: {TODAY}
（LESSONS_CONTEXT が空でない場合のみ追加）LESSONS_CONTEXT: {LESSONS_CONTEXT}
DOMAIN_REF_MODE: {DOMAIN_REF_MODE}
（DOMAIN_REF_PATHS が空でない場合のみ追加）DOMAIN_REF_PATHS: {各要素を ` ; ` で連結した1行}
（DOMAIN_CONSTRAINTS が空でない場合のみ追加）DOMAIN_CONSTRAINTS: |
  {DOMAIN_CONSTRAINTS}
CLASSIFICATION_TASK: |
  {pass CLASSIFICATION_TASK content as-is}
```

Wait for the agent to complete and confirm the file was created. 単位 `ana` を `done` にする。

## Step B: Review Loop

- 単位 `gate:Step B2` が `done` でなく、単位 `reflect` が `DONE_UNITS` か `BEGUN_UNITS` にあれば、この Step を行わない（反映の後のレビューは Step B1.6 で行う）。
- 単位 `gate:Step B2` が `done` で、ANA が `STALE_REVIEWS` にあれば（ゲートの後に人が ANA を直した）、先に `ana_questions.py sync` を実行し、
  `pending` が空でなければ「反映の呼び出し」（Step B1.6）を行う。ここでは ANA を `refresh` しない（途中で止まっても、もう一度レビューの対象になるようにする。
  レビューの後の `refresh` は「## Review Loop」の「直された成果物のレビュー」が行う）。その後、下のレビューループを適用する。

（レビューループを飛ばすときは、次の Progress Update を行わない）
Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 2, STATE: 🔄 進行中, DETAIL_STEP: `Step B: AIレビュー中`

Read `~/.claude/skills/xddp-common/procedures/review-loop.md`, apply "## Review Loop" with:
  DOCUMENT_TYPE: ANA
  NEXT_DOCUMENT_TYPE: CRS
  CONFIG_KEY: REVIEW_MAX_ROUNDS.ANA
  TARGET_FILE: {CR_PATH}/02_analysis/ANA-{CR}.md
  REFERENCE_FILES: [{CR_PATH}/01_requirements/ (直下の .md)]
  REVIEW_OUTPUT_FILE: {CR_PATH}/02_analysis/review/02_analysis-review.md
  FIXER_AGENT: xddp-analyst-agent
  FIXER_PARAMS:
    CR_NUMBER: {CR}
    REQUIREMENTS_DIR: {CR_PATH}/01_requirements/
    OUTPUT_FILE: {CR_PATH}/02_analysis/ANA-{CR}.md
    REVIEW_FILE: {CR_PATH}/02_analysis/review/02_analysis-review.md
    TODAY: {TODAY}
    DOMAIN_REF_MODE: {DOMAIN_REF_MODE}
    （DOMAIN_REF_PATHS が空でない場合のみ追加）DOMAIN_REF_PATHS: {各要素を ` ; ` で連結した1行}
  PROGRESS_CR_PATH: {CR_PATH}
  PROGRESS_STEP_NUM: 2
  RESUMABLE: true

## Step B1.5: Confirm Ambiguities

ANA §3 の未回答の行を人に尋ね、答えを ANA に書く（本文への反映は Step B1.6 で行う）。
この Step を終えたら、今回の答えが1件も無くても（尋ねる行が無い・すべて `後で` でも）、呼び出し元の次の手順（通常は Step B1.6、統合生成では Step A-profile の手順3c）を必ず行う。
前に答えて、まだ本文に反映していない行が残っていることがあるため（`list` の `pending` に出る）。「件数だけを求めるとき」も、終えたら呼び出し元の次の手順に進む（その手順を行うかは、その手順の条件で決める）。

**件数だけを求めるとき**（`ENTRY_ACTION` = `resume_gate`、単位 `gate:Step B2` が `done`、または単位 `reflect` が `DONE_UNITS` か `BEGUN_UNITS` にあるとき）: 手順1 の `list` だけを実行し、
終了コード `0` なら `UNANSWERED_COUNT` = 0、`1` なら `questions` のうち `answered` が `false` の数を `UNANSWERED_COUNT` として、この Step を終える（尋ねない）。

1. Run via Bash:
   `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-02-analysis/scripts/ana_questions.py list --ana-file {CR_PATH}/02_analysis/ANA-{CR}.md`
   - 終了コード `0`: Let `UNANSWERED_COUNT` = 0。この Step を終える。
   - 終了コード `2`・スクリプトが無い: stderr を示して停止する。
   - 終了コード `1`: stdout の JSON の `questions` のうち `answered` が `false` の行を `OPEN_QUESTIONS` とする。
2. `OPEN_QUESTIONS` を次の表で人に示し、答えを求める:
   > 要求分析で、確認が必要な点が {件数} 件あります。番号ごとに答えてください。
   > 答え方: `A`（解釈A）／`B`（解釈B）／自由な文章／`後で`（今は答えない）
   >
   > | # | 該当UR | 曖昧な点 | 解釈A | 解釈B |
   > |---|---|---|---|---|
   > {OPEN_QUESTIONS の各行}
3. Wait for the user's answers.
4. 答えのあった行ごとに Run via Bash（`後で`・答えの無い行は実行しない）。回答は標準入力で渡す（引用符で囲んだ引数にしない）:
   ```
   PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-02-analysis/scripts/ana_questions.py answer --ana-file {CR_PATH}/02_analysis/ANA-{CR}.md --no {#} --text-stdin <<'XDDP_ANSWER_EOF'
   {回答}
   XDDP_ANSWER_EOF
   ```
   `{回答}` は、`A` なら `解釈A`、`B` なら `解釈B`、自由な文章ならその文章をそのまま渡す（言い換えない）。
   文章に `XDDP_ANSWER_EOF` だけの行が含まれる場合は、その行を除いて渡し、除いたことを人に伝える。
   `answer` を1件実行するごとに、ANA を `refresh` する（「## Resume Units」の決まり8）。
5. 残った未回答の件数を Let `UNANSWERED_COUNT` とする。1 以上なら人に伝える:
   > 未回答の {UNANSWERED_COUNT} 件は、変更要求仕様書で「❓ 未決」になり、「5. 未決事項」に1行ずつ載ります
   > （テスト要求を要求にするかの行は、要求を書かずに「5. 未決事項」にだけ載ります）。
   > 後で答えるときは、次の3つを行ってください（`/xddp-revise {CR} req` で AI に頼むこともできます）:
   > 1. 要求分析メモ（ANA）の「3. 曖昧性・不明点の抽出」の該当の行の「回答」に答えを書く
   > 2. 変更要求仕様書の該当の項目を答えのとおりに直し、ステータスを「確定」にする
   > 3. 変更要求仕様書の「5. 未決事項」から該当の行を消し、「7. 変更履歴」に決めた内容を書く

## Step B1.6: Reflect Answers

人の回答を ANA の本文に反映し、もう一度レビューする（`STEP_MERGE_CRS` = `true` のときは、レビューは行わず反映だけ）。
単位 `gate:Step B2` が `done` か `ENTRY_ACTION` = `resume_gate` なら、この Step を行わない。
それ以外は、Step B1.5 で答えがあったかによらず必ず手順1 の `sync` を実行し、その後は手順1 の条件のとおりに進む。

1. Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-02-analysis/scripts/ana_questions.py sync --ana-file {CR_PATH}/02_analysis/ANA-{CR}.md` → `synced`・`pending`。終了コード 2 なら stderr を示して停止する。
   `synced` が空でなければ ANA を `refresh` する。
   - `pending` が空で、単位 `reflect` が `DONE_UNITS` にも `BEGUN_UNITS` にも無ければ、この Step を終える。
   - `pending` が空でなく、`reflect` が `DONE_UNITS` にあり、`reflect2` が `BEGUN_UNITS` に無い（止まっている間に人が答えを変えた）なら、
     `reflect2` が `DONE_UNITS` に無ければ `reflect` の値の `open` を控え（あれば、足された行はもう尋ねたので控えない）、`drop --unit reflect reflect2`（`--unit` は1回だけ書く）を行い、手順2 から新しくやり直す（手順3 のレビューも、その条件に従ってもう一度行う）。
2. **反映**（単位 `reflect`。出力: ANA。`done` なら飛ばす）
   a. `SAVED_NOTES` に `reflect` の値があればそれを使う。無ければ、次の値を作る:
      `start_round` = レビューファイルの「レビュー回数」+ 1（ファイルが無ければ 1）、
      `open` = 手順1 で控えた値。無ければ、`ana_questions.py list` で `answered` が false の # の一覧
      （控えた値を使うのは、前の反映で足されてまだ尋ねていない行を、手順4 で尋ねるため）
   b. 単位 `reflect` を、この値を付けて `begin` する。
      続けて `drop --unit-prefix "review:02_analysis/review/02_analysis-review.md"`（それまでのレビュー・修正の単位すべて。書きかけの `#f{n}` を残すと、
      その後に人が ANA を直しても `OUTPUTS_CHANGED` に出ないため）を行う。
   c. Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
        CR_PATH: {CR_PATH}, STEP_NUM: 2, STATE: 🔄 進行中, DETAIL_STEP: `Step B1.6: 回答の反映中`
   d. `pending` が空でなければ、「反映の呼び出し」（下）を `pending` で行う（空なのは、反映を終えて `done` の前に止まったとき。呼ばずに e へ進む）。
   e. 単位 `reflect` を `done` にする。
3. **レビュー**（`STEP_MERGE_CRS` = `true` なら行わない。レビュー役も修正役も呼ばず、この Step の手順4「足された行の確認」へ進む）: 「## Review Loop」を、Step B と同じ引数に次を足して適用する:
     START_ROUND: {`reflect` の値の `start_round`}, MAX_ROUNDS_OVERRIDE: 2
4. **足された行の確認**（単位 `reflect2`。出力: ANA。`done` なら飛ばす）
   a. 単位 `reflect2` を `begin` する。
   b. `list` の未回答の行のうち、# が `reflect` の値の `open` に無いものがあれば、Step B1.5 の手順2〜4 と同じ形で1回だけ尋ねる。
   c. `sync` をもう一度実行する（`synced` が空でなければ ANA を `refresh` する）。`pending` が空でなければ、
      `{"nos": [`SAVED_NOTES` の `reflect2` の `nos` と `pending` を合わせた一覧]}` を付けてもう一度 `begin` してから、「反映の呼び出し」を行う。
   d. `done` にする（尋ねる行が無い・答えが無い場合も）。`nos` は `begin` で残した値を引き継ぐ。
5. Step B1.5 の「件数だけを求めるとき」を行い、`UNANSWERED_COUNT` を求め直す。

**反映の呼び出し**（入力: # の一覧）
- Use the **Agent tool** with `subagent_type=xddp-analyst-agent` and pass:
  ```
  CR_NUMBER: {CR}
  REQUIREMENTS_DIR: {CR_PATH}/01_requirements/
  OUTPUT_FILE: {CR_PATH}/02_analysis/ANA-{CR}.md
  TODAY: {TODAY}
  REFLECT_ANSWERS: {# の一覧をカンマ区切り}
  ```
- 成功して戻ったら `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-02-analysis/scripts/ana_questions.py mark-reflected --ana-file {CR_PATH}/02_analysis/ANA-{CR}.md --nos {同じ一覧}` を実行し、ANA を `refresh` する。
  失敗したら `mark-reflected` を実行せず、そのことを人に伝えて停止する（再実行で「続きから」を選ぶと、反映からやり直す）。

## Step B2: Human Review Gate

単位 `gate:Step B2` が `done` ならゲートを開かず、`CHANGED` = `SAVED_NOTES` の `gate:Step B2` の `changed` とする。それ以外は:
Read `~/.claude/skills/xddp-common/procedures/human-review-gate.md`, apply "## Human Review Gate" with:
  CR_PATH: {CR_PATH}
  STEP_NUM: 2
  STEP_LABEL: `Step B2`
  （単位 `reflect2` の値の `nos` が空でない場合のみ追加）INTRO_NOTE: `⚠️ §3 {nos を「#3・#7」の形で並べる} の回答の反映は、AI レビューを通っていません。関係する記述を確かめてください。`
  （`UNSELECTED_NOTE` が空でない場合のみ）INTRO_NOTE に `{UNSELECTED_NOTE}` を入れる（上の文もあれば、空行を挟んでその後に続ける）
  ARTIFACTS_TEXT: |
    - 成果物: `{CR_PATH}/02_analysis/ANA-{CR}.md`
    - AIレビュー結果: `{CR_PATH}/02_analysis/review/02_analysis-review.md`
  REVISE_COMMAND: `/xddp-revise {CR} analysis`
  RESUMABLE: true
  RESUME: （`ENTRY_ACTION` = `resume_gate` の場合）true ／（それ以外）false
  GATE_OUTPUTS: [{CR_PATH}/02_analysis/ANA-{CR}.md, {CR_PATH}/02_analysis/review/02_analysis-review.md]
→ let `CHANGED`.

`last_round`: レビューファイルの「レビュー回数」の値とする（ファイルが無ければ 0）。

If `CHANGED`（単位 `final:Step B2:02_analysis/review/02_analysis-review.md` が `done` なら飛ばす）:
1. `ana_questions.py sync` を Step B1.6 の手順1 と同じ形で実行する。`synced` が空でなければ ANA を `refresh` し、`pending` が空でなければ「反映の呼び出し」（Step B1.6）を行う。
   続けて、Step B1.5 の「件数だけを求めるとき」の `list` で `UNANSWERED_COUNT` を求め直す（反映で足された行は尋ねず、未回答のまま引き継ぐ）。
2. 最終レビューを行う。

Read `~/.claude/skills/xddp-common/procedures/final-review-pass.md`, apply "## Final Review Pass" with:
  DOCUMENT_TYPE: ANA
  NEXT_DOCUMENT_TYPE: CRS
  TARGET_FILE: {CR_PATH}/02_analysis/ANA-{CR}.md
  REFERENCE_FILES: [{CR_PATH}/01_requirements/ (直下の .md)]
  REVIEW_ROUND: (last_round + 1)
  OUTPUT_FILE: {CR_PATH}/02_analysis/review/02_analysis-review.md
  RESUMABLE: true
  STEP_LABEL: `Step B2`
  FIXER_AGENT: xddp-analyst-agent
  FIXER_PARAMS: （Step B の `FIXER_PARAMS` と同じ）

## Step B3: Extract project-rulebook Candidates

> **Timing:** Run after Step B2 (human review gate) is confirmed, before Step C (progress.md update).
> If Step B2 had changes, wait for the final AI review pass to complete before this step.
>
> ⚠️ **並行 CR がある場合は xddp-02-analysis の Step B3 を逐次実行してください。**
> 複数の CR が同時に Step B3 を実行すると `project-rulebook.md`・`project-rulebook-{repo}.md` の同一ファイルに競合する可能性があります。
> 並行 CR が進行中の場合は、他 CR の Step B3 完了後に本 CR の Step B3 を実行してください。

単位 `rulebook`（出力なし）。`done` なら飛ばす。人の答え（「スキップ」・候補0件・下の手順で飛ばす場合を含む）を反映し終えたら `done` にする。

1. Check whether `{XDDP_DIR}/project-rulebook.md` exists.
   - If not found: tell the user "project-rulebook.md が見つかりませんでした（`{XDDP_DIR}/project-rulebook.md`）。
     `/xddp-01-init` を実行してファイルを生成してから再度お試しください。今回はスキップします。"
     and skip this step.

2. **Idempotency check:** check whether the "## 7. 変更履歴" section in `project-rulebook.md`（共通ファイル）already has a row that contains both {CR} and `（req より抽出）`.
   If found: tell the user "{CR} の追記の記録が変更履歴に見つかりました。Step B3 をスキップします。" and skip this step.
   （書いた先が repo 別ファイルだけでも、8. が共通ファイルに印の行を足すので、ここで共通ファイルだけを見ればよい）

3. Read all `.md` files directly under `{CR_PATH}/01_requirements/`（サブフォルダ〔`req-assist/` 等〕は読まない）.

4. Extract items matching the following categories from the requirements and build a candidate list.
   **Identify the target heading by heading name (not section number).**
   For each candidate, decide the target file（AI が案を出し、6. の一覧で人が変えられる。構成によらない）:
   - プロジェクト全体（すべてのリポジトリ）に当てはまるもの → 共通の `project-rulebook.md`
   - 1つのリポジトリに固有のもの → `project-rulebook-{repo}.md`（`{repo}` は REPOS_KEYS のどれか）
   - ドメイン制約は共通ファイルだけ

   | Category | Example items to extract (cross-cutting only, not CR-specific) | 共通の見出し | repo 別の見出し |
   |---|---|---|---|
   | Naming conventions | "Unify to 〇〇 naming", "Naming rule is 〇〇" | `## 2. 命名規約` | `## 3. 命名規約` |
   | Architecture decisions | "Adopt 〇〇 pattern", "Migrate to 〇〇 approach" | `## 3. アーキテクチャ決定記録（ADR）` | `## 5. アーキテクチャ決定記録（ADR）` |
   | Prohibitions | "〇〇 is prohibited", "Must not use 〇〇" | `## 5. 禁止事項・注意事項` | `## 6. 禁止事項・注意事項` |
   | Cross-cutting patterns | Error handling policy, async policy, logging policy, etc. — patterns applied codebase-wide.<br>**Exclude: implementation approach for a specific feature, or CR-specific procedures.** | `## 4. 既存パターン・慣習` | `## 4. コーディング規約・既存パターン` |
   | ドメイン制約 | 「〇〇規格に準拠すること」「〇〇の上限は〇〇」など、**外部由来で CR 横断的に効く制約**。<br>**除外: 今回の CR だけで有効な数値・条件。** | `## 1.6 ドメイン制約` | （書かない） |

5. If 0 candidates: skip this step (report nothing).

6. If 1 or more candidates: present them to the user in the following format.
   Assign each candidate a unique label `{CategoryName}-{N}`. For conventions, patterns and prohibitions, also show the subsection（`### `）whose 記述欄 receives the item（サブセクションが無い節は節そのもの）.

   ```
   📋 project-rulebook への追記候補が見つかりました。

   [禁止事項-1]
   根拠（req より）: 「〇〇ライブラリは使用禁止とする」
   追記先: project-rulebook.md ## 5. 禁止事項・注意事項（記述欄）
   追記案:
     - ❌ 〇〇ライブラリの使用禁止（出典: {CR} 要求書）

   [命名規約-1]
   根拠（req より）: 「repo-a のモジュール名は〇〇に統一する」
   追記先: project-rulebook-repo-a.md ## 3. 命名規約 / ### ファイル・ディレクトリ（記述欄）
   追記案:
     - モジュール名は〇〇に統一する（出典: {CR} 要求書）

   [ドメイン制約-1]
   根拠（req より）: 「〇〇規格 XYZ-123 に準拠すること」
   追記先: project-rulebook.md ## 1.6 ドメイン制約
   追記案（テーブル行として追加）:
     | 準拠すべき規格・法令 | 〇〇規格 XYZ-123 に準拠する | XYZ-123 | 〇〇に関する要求全般 |

   上記を追記しますか？
   ラベル名で指定してください（例: 「すべて追記」「禁止事項-1 のみ追記」「スキップ」）。
   追記先のファイル・見出しを変えるときは、ラベル名と追記先を指定してください。
   ```

7. Process the user's response:
   - "すべて追記" → append all candidates
   - "{ラベル名} のみ追記" → append only the specified candidate(s)
   - "スキップ" → do nothing, proceed to next step
   - 追記先の変更 → change the target and re-present

   Before writing to `project-rulebook-{repo}.md`, if the file does not exist, create it via Bash:
   `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/rulebook_files.py ensure --kind repo --repo {repo} --xddp-dir {XDDP_DIR} --docs {DOCS} --cr {CR} --today {TODAY} --repos-keys {REPOS_KEYS を , でつなぐ}`

   **Append format rules:**
   - 命名規約・パターン・禁止事項: write to the 記述欄 of the subsection shown in 6.（the line `（…をここに記述する）` after the example code block）. If the 記述欄 is still that placeholder line, replace the line; otherwise append to the end of the 記述欄. Do not write inside example code blocks.
     Format: conventions and patterns are bullets（`- {内容}（出典: {CR} 要求書）`）; prohibitions are `- ❌ {禁止事項}（出典: {CR} 要求書）`・`- ⚠️ {注意事項}（出典: {CR} 要求書）`.
   - ADR（共通 `## 3.`・repo 別 `## 5.`）: append outside code blocks as a `### ADR-NNN: {title}` heading
     (ADR number = existing max + 1 in that file)
   - `## 1.6 ドメイン制約`: append as a new row to the existing table
     （列: 種別 / 制約内容 / 根拠 / 影響する要求の観点）。種別列には project-rulebook-template.md §1.6
     で事前定義された6種別（準拠すべき規格・法令／安全性・信頼性の要件／性能・リソースの下限／上限／
     データの取り扱い制約／互換性の維持義務／運用・保守上の制約）のうち、制約内容に最も適合するものを
     選択する。その種別の行の制約内容が `{制約内容}` のままならその行を置き換える。根拠が req 原文から
     明確に読み取れない場合は根拠列に「未確認」と記載する（project-rulebook-template.md §1.6 の記入時の
     注意に合わせる）

8. If any items were appended（書いた先がどのファイルでも）, add an entry to **`## 7. 変更履歴`** in `project-rulebook.md`（共通ファイル）:
   ```
   | {TODAY} | {CR} | {categories appended and counts, with the repo for per-repo items, e.g., 禁止事項1件・命名規約1件（repo-a）}（req より抽出） |
   ```
   For each `project-rulebook-{repo}.md` written, also add a row to its `## 7. 変更履歴` with the items written to that file（印 `（req より抽出）` は同じ）.

## Step C: Update progress.md
Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 2, STATE: ✅ 完了, DETAIL_STEP: `-`,
  ARTIFACT_LINK: `[ANA-{CR}.md](02_analysis/ANA-{CR}.md)`,
  NEXT_COMMAND: `/xddp-03-req {CR}`

## Step D: Report in Japanese
Summary: review rounds completed, final issue count, next command.
If `UNANSWERED_COUNT` ≥ 1, add one line: 「確認が必要な点のうち未回答: {UNANSWERED_COUNT} 件（変更要求仕様書で ❓ 未決になります。テスト要求を要求にするかの行は「5. 未決事項」にだけ載ります）」.

If `UNRESOLVED_RELATED_MODULES` is not empty, add:
> ⚠️ ユースケースの関連モジュール（`related-modules`）のうち、仕様のディレクトリに対応しない値があります。参照先に入っていません。
> {各要素の `usecase`・`value`・`repos` の一覧}
> 値がモジュールのディレクトリ名とずれていれば、ユースケースの description.md を直してください。
