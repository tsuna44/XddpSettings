---
name: xddp-06-design
description: XDDP フェーズ3: 変更設計書（CHD）を作成し、AIレビュー→修正ループ＋変更要求仕様書へのフィードバックを実施する。「変更設計書を作って」「設計書を書いて」などで起動する。
argument-hint: "[CR番号] [regression [--repo リポジトリ]]"
---

You are orchestrating **XDDP Step 06 (process steps 6a-6b) — Change Design Document + CRS Feedback**.

> The CHD produced here is the design specification coders execute without asking questions. Every gap or ambiguity becomes a defect in the code. Orchestrate with precision — completeness in interface definitions, Before/After design diagrams, and confirmation items is non-negotiable.
> The CHD is a design document, not source code. Coders implement from the design specs.

**Arguments:** $ARGUMENTS = [CR_NUMBER] [regression [--repo リポジトリ]] (optional)

---

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## CR Resolution" with $ARGUMENTS → let `CR`, `REST_ARGS`.
Let `TODAY` = today's date.

(xddp.config.md lookup done in xddp-common/SKILL.md「## CR Resolution」; reuse WORKSPACE_ROOT, XDDP_DIR,
REPOS_MAP, REPOS_KEYS, IS_MULTI, DOCS_DIR, DOCS, CR_PROFILE.)
Let `CR_PATH` = `{WORKSPACE_ROOT}/{XDDP_DIR}/{CR}`.
Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Resolve Step Profile" with `CR_PATH`, `STEP: 6a`
→ `STEP_REVIEW_ROUNDS`, `STEP_LIGHT_REVIEW`, `STEP_LIGHT_DOC`, `STEP_REGRESSION_MAX_DISTANCE`.

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Resolve Affected Repos" with:
  REPOS_KEYS: {REPOS_KEYS}, IS_MULTI: {IS_MULTI}, CR_PATH: {CR_PATH}, FILTER_BY_SPO: false
→ let `AFFECTED_REPOS`.
Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Resolve HAS_CROSS" with:
  IS_MULTI: {IS_MULTI}, ARTIFACT_PATH: {CR_PATH}/05_architecture/cross/DSN-{CR}-cross.md
→ let `HAS_CROSS`.
（本工程は直前工程＝arch の cross DSN の有無で cross 処理要否を判断する）

## Regression Rerun Entry（`REST_ARGS` の先頭の語が `regression` の場合だけ）

回帰の範囲のやり直し。progress.md の工程の状態は変えない。`REST_ARGS` の先頭の語が `regression` でなければこの節を飛ばして「## Step -1」へ進む。
1. `--repo` の次の語を `REGRESSION_REPOS`（1件）とする。省略時は AFFECTED_REPOS の全件。
2. 工程6a が `✅ 完了`・`🔄 進行中`・`👀 レビュー待ち` のどれかで、`REGRESSION_REPOS` の各 repo の `{CR_PATH}/06_design/{repo}/CHD-{CR}.md` があることを確かめる。
   無ければ「先に /xddp-06-design {CR} を実行してください」と伝えて終わる。
   `REGRESSION_RERUN` = 工程6a が `✅ 完了` なら `true`、`🔄 進行中`・`👀 レビュー待ち` なら `false`（初版の作成中〔Step B2 で止まっている間等〕は版数を上げない）。
3. 準備: `PY=$(command -v python3 || command -v python)`。`DESIGN_CALL_SHARED` を「## Step 0.5」と同じ内容で定義する。`~/.claude/skills/xddp-rules/xddp.design.rules.md` を Read して `DESIGN_RULES` とする（「## Step A」と同じ。Step A3 の `SECTION4_ERRORS` の呼び出しで使う）。
   `BATCH_PLAN` を「## Step A」の 1. と同じ手順で作る（インデックスの骨格は書かない。`xddp_resume.py status --cr-path {CR_PATH} --step 6a` の `notes` に `batch-plan` があれば、その `batches` を使う）。
   各バッチファイルのレビュー回数 `last_round` は `{CR_PATH}/06_design/{repo}/review/06_design-review-{UR_ID}[-{N}].md` の「レビュー回数」の値（ファイルが無ければ 0）。
   CRS の UR 抜粋 `crs-scope-{UR_ID}.md` が無ければ「## Step B」と同じコマンドで作る。
4. 「## Step A2.5: Co-change Candidates」を `REGRESSION_RERUN: {REGRESSION_RERUN}` で `REGRESSION_REPOS` について行い、続けて「## Step A3: Regression Scope」を同じ引数で、続けて「## Step A3-review: Review Regression Rows」を行う（Step A2.5・Step A3 は repo の単位で止まらないので、失敗した repo があっても、書き換えたファイルはすべてレビューされる）。
4.5. **再開の記録**（手順4 の後。Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_resume.py status --cr-path {CR_PATH} --step 6a` の `exists` が true で `broken` が false のときだけ行う）:
   Read `~/.claude/skills/xddp-common/procedures/resume-units.md`。`STEP_NUM` = 6a とし、単位は「### 再開の単位」の表のもの。
   a. `REGRESSION_REPOS` の各 repo の `cochange:{repo}`・`regression:{repo}` を、新しい注記で `done` にする（`--outputs` は渡さない。直して解消した古い警告をゲートに出さないため）。
   b. 書き換えたバッチファイル（`A3_CHANGED_FILES` と `COCHANGE_CHANGED_FILES` の和。以下「書き換えた CHD」）とそのレビューファイルを `refresh` する。`review:` の単位は取り消さない（Step A3-review でレビュー済み）。
   c. 書き換えた CHD があれば:
      - 工程6a が `👀 レビュー待ち` で、詳細ステップが `Step B2: 人レビュー待ち`: 何も取り消さない（スナップショットも取り直さない。ゲートを抜けるときに変更として見つかり、最終レビューが行われる）。
      - `👀 レビュー待ち` で、詳細ステップが2つ目のゲート（`Step B2（一緒に直す候補・回帰の範囲）: 人レビュー待ち`）: `refresh:Step B2` の残した値の `cochange_files`・`a3_files` に書き換えた CHD を、`cochange_repos`・`repos` に対象の repo を足し（重複は除く。ほかの値は引き継ぐ）、`--outputs` に書き換えた CHD を渡して `done` にし直す。
      - `🔄 進行中` で、`gate:` で始まる単位が `done` にある（ゲートを抜けた後）: 成果物を作る単位（`cross-chd`・`chd:…`）の記録が無ければ「## Resume Units」の決まり15 を行い（`batch-plan` も残す）、
        `drop --unit "refresh:Step B" "refresh:Step B2" crs-feedback tm --unit-prefix gate: final:` を行う（次の「続きから」で、候補・回帰の古い repo の作り直しと1つ目のゲートから行う）。
5. 日本語で報告して終わる（「## Step -1」以降は行わない）: `REGRESSION_REPOS` の各 repo の `COCHANGE_NOTES[repo]` と `REGRESSION_NOTES[repo]`、`COCHANGE_FAILED_REPOS` があれば「⚠️ 次の repo は一緒に直す候補を算出できませんでした: {repo と stderr}」（`kind: section4` の案内は下の Step A3 と同じ。`kind: engine` は「判定エンジンの確認が失敗しました（`SPECOUT_SLICE_PYTHON_BIN` の Python・`specout_slice.py` を確かめてください）。直したら /xddp-06-design {CR} regression --repo {repo} を実行してください」。`kind: candidates` とは案内を分ける）、書き換えたバッチファイル、Final Review Pass の結果のファイル、`A3_FAILED_REPOS` があれば失敗の種類ごとに「⚠️ 次の repo は回帰の範囲を算出できませんでした: {repo と stderr}」と次の案内（`kind: section4` は「/xddp-revise {CR} design で CHD §4 を直してから /xddp-06-design {CR} regression --repo {repo} を実行してください」、`kind: candidates` は「stderr の原因〔採用した波紋調査の状態ファイル・CHD のインデックスとバッチファイル等〕を確かめてください〔波紋調査の状態は /xddp-investigate {CR} list〕。直したら /xddp-06-design {CR} regression --repo {repo} を実行してください」）、
   「TSP を作成済みなら /xddp-09-test {CR} を再実行してください」。
   工程6a が `👀 レビュー待ち` なら、続けて「工程6 は人のレビュー待ちのままです。書き換えた CHD を確かめてから、開いているゲートで『レビュー完了』と入力してください。開いていなければ `/xddp-06-design {CR}` を再実行してください（作り直さずに、レビューの案内を開き直します。選択肢が出たら『続きから始める』を選んでください）」。
   手順4.5 でゲートの記録を取り消したときは、続けて「書き換えた CHD を人のレビュー・CRS への反映・TM に入れるため、`/xddp-06-design {CR}` を再実行し、『続きから始める』を選んでください」。

## Step -1: Step Entry

**工程5 が対象外のときの記録**（Step Entry の前に行う）: 次のすべてに当てはまれば、工程5 を `⏭️ スキップ（対象外）` にする。
- `xddp_progress.py show --cr-path {CR_PATH} --step 4a` の `state` が `✅`・`⏭️` で始まり、`--step 5` の `state` が `⬜` で始まる
  （`PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_progress.py show …`）
- 工程5 の設定値 `STEP_CROSS_ONLY` が true（Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Resolve Step Profile" with `CR_PATH`, `STEP: 5`。`STEP_CROSS_ONLY` だけを使う）
- `{CR_PATH}/04_specout/cross/SPO-{CR}-cross.md` が無い

  Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
    CR_PATH: {CR_PATH}, STEP_NUM: 5, STATE: ⏭️ スキップ（対象外）, DETAIL_STEP: `-`

Read `~/.claude/skills/xddp-common/procedures/step-entry.md`, apply "## Step Entry" with:
  CR: {CR}, CR_PATH: {CR_PATH}, STEP_NUM: 6a, CR_PROFILE: {CR_PROFILE}, DEVELOPMENT_MODE: {DEVELOPMENT_MODE},
  TARGET_FILES: [`AFFECTED_REPOS` の各 repo の {CR_PATH}/06_design/{repo}/ の `CHD-*.md`（索引とバッチファイル）と {CR_PATH}/06_design/{repo}/review/ の `06_design-review-*.md`,
    （HAS_CROSS の場合）{CR_PATH}/06_design/cross/CHD-{CR}-cross.md, {CR_PATH}/06_design/cross/review/06_design-cross-review.md],
  GATE_FILES: [対象の repo の {CR_PATH}/06_design/{repo}/CHD-{CR}.md と、その「## 2.」の表に載るバッチファイル]
→ let `ENTRY_ACTION`, `GATE_LABEL`, `DONE_UNITS`, `BEGUN_UNITS`, `SAVED_NOTES`, `OUTPUTS_CHANGED`, `STALE_REVIEWS`.
If `ENTRY_ACTION` = `stop`: stop here.
Read `~/.claude/skills/xddp-common/procedures/resume-units.md`（以降の各手順で守る）.
Let `GATE2` = `Step B2（一緒に直す候補・回帰の範囲）`（2つ目のゲートのラベル）。

### 再開の単位

この順に進む。「全バッチ」は、全 repo の `BATCH_PLAN` のバッチファイル。「レビュー」は、そのファイルの `06_design-review-….md`（cross は `06_design-cross-review.md`）。

| 単位 | 入力 | 出力 | 残す値 |
|---|---|---|---|
| `cross-chd` | cross DSN | cross CHD | — |
| `batch-plan` | — | — | `{"batches": BATCH_PLAN}` |
| `chd:{repo}/{FILE_NAME}` | CRS・SPO・DSN・cross CHD（ある物） | そのバッチファイル | — |
| `coverage`（`begin` を付ける。書き換えたものだけ） | — | 全バッチ | `{"unresolved": UNRESOLVED_MISSING, "note": MISSING_SP_NOTE}` |
| `cochange:{repo}`（`begin` を付ける。書き換えたものだけ） | — | 全バッチ | `{"note": COCHANGE_NOTES[repo]}` |
| `regression:{repo}`（`begin` を付ける。書き換えたものだけ） | — | 全バッチ | `{"note": REGRESSION_NOTES[repo]}` |
| `review:…`（バッチファイルごと） | — | そのバッチファイルとレビュー | — |
| `refresh:Step B`（`begin` を付ける。書き換えたものだけ） | — | 全バッチとレビュー | `{"cochange_repos": REFRESHED_COCHANGE_REPOS, "repos": REFRESHED_REPOS, "cochange_files": COCHANGE_CHANGED_FILES, "a3_files": A3_CHANGED_FILES}` |
| `review:…`（cross） | — | cross CHD とレビュー | — |
| `gate:Step B2` | — | 全 repo の索引・全バッチ、cross CHD、レビュー | `changed`・`changed_files` |
| `refresh:Step B2`（`begin` を付ける。書き換えたものだけ） | — | 全バッチ | `refresh:Step B` と同じ |
| `final:Step B2:…` | — | バッチファイル（cross は cross CHD）とレビュー | — |
| `gate:{GATE2}` | — | 書き換えたバッチファイルとレビュー | `changed`・`changed_files` |
| `final:{GATE2}:…` | — | バッチファイルとレビュー | — |
| `crs-feedback`（`begin` を付ける。始めるときに CRS を写す） | — | CRS | `{"writer_report": spec-writer の報告の「削除した・追加した・書き換えた要素」, "note_before": PROPAGATION_NOTE_BEFORE, "note": PROPAGATION_NOTE}` |
| `tm`（`begin` を付ける） | — | TM・CRS | — |

- 索引は、エージェントと後の手順が書き足すので、ゲートのほかでは出力に入れない。
- 候補・回帰の注記は `cochange:{repo}`・`regression:{repo}` だけに残す。ゲートと報告の `COCHANGE_NOTE`・`REGRESSION_NOTE` は、使う直前に `status` の `notes` から作る。

**取り消す範囲**（「## Resume Units」の決まり3）

| 始める単位 | `--unit` | `--unit-prefix` | 退避するレビュー |
|---|---|---|---|
| `cross-chd` | `cross-chd` `coverage` `crs-feedback` `tm` | `chd:` `cochange:` `regression:` `review:` `refresh:` `gate:` `final:` | すべて |
| `chd:{repo}/{FILE_NAME}` | その単位と `coverage` `cochange:{repo}` `regression:{repo}` `crs-feedback` `tm` | `review:{そのファイルのレビュー}` `review:{cross のレビュー}` `refresh:` `gate:` `final:` | そのファイルと cross |

始めるときは今の出力（cross CHD・そのバッチファイル）も移す。`batch-plan` は取り消さない（作り直すと、同じ SP の設計が2つのファイルにできる）。

## Step 0: Reference Current Specs

For each `{repo}` in `AFFECTED_REPOS`:
Let `SPO_SUMMARY` = `{CR_PATH}/04_specout/{repo}/SPO-{CR}.md`.
If `SPO_SUMMARY` does not exist: let `CURRENT_SPECS_REFS[{repo}]` = [] (note "SPO 未存在のためスキップ") and continue with the next repo.
Run via Bash（モジュール資料の配置と latest-specs のディレクトリ名は一覧のスクリプトが決める。`--out-dir` は付けない）:
`PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-11-specs/scripts/spec_version_delta.py sources --spo-dir {CR_PATH}/04_specout/{repo} --cr {CR} --latest-specs {XDDP_DIR}/latest-specs/{repo} --docs-specs {DOCS}/{repo}/specs --repo {repo} --out {CR_PATH}/04_specout/{repo}/work/current-specs.json`
If the exit code is not 0: display stderr, let `CURRENT_SPECS_REFS[{repo}]` = [] (note "現状仕様の一覧を作れず（{stderr の1行目}）") and continue with the next repo.
Read the output JSON. Let `SPEC_FILE_PATHS` = `modules` の各要素の `existing_spec` のうち空でないもの
（latest-specs にあればそのパス、無ければ `{DOCS}` のパス）。
`existing_spec` が空のモジュールは "現状仕様なし（初回 CR）: {name}" と記録する。
Let `CURRENT_SPECS_REFS[{repo}]` = `SPEC_FILE_PATHS` (may be empty).

## Step 0.5: Mark In-Progress

（`ENTRY_ACTION` = `resume_gate` なら、`DESIGN_CALL_SHARED` を決めるほかは、この Step を行わない）
Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 6a, STATE: 🔄 進行中,
  DETAIL_STEP: （`ENTRY_ACTION` = `start` の場合）`Step A: CHD生成中` ／（`resume` の場合）`再開（{DONE_UNITS の最後} の次から）`。`DONE_UNITS` が空なら `再開`
If `IS_MULTI`, append a per-repo progress table for step 6a（既にあれば足さず、行の値だけを合わせる）:
```markdown
## 工程6a 変更設計書進捗（リポジトリ別）
| リポジトリ | 設計 | レビュー | 完了日 |
|---|---|---|---|
{for each repo in AFFECTED_REPOS: | {repo} | ⏳ 未着手 | ⏳ 未着手 | - |}
{if HAS_CROSS: | cross | — | ⏳ 未着手 | - |}
```
Write back.

`ENTRY_ACTION` = `start` のときだけ:
Read `~/.claude/skills/xddp-common/procedures/snapshot-phase-baseline.md`, apply "## Snapshot Phase Baseline" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 6a

Let `DESIGN_CALL_SHARED` =
  CR_NUMBER: {CR}
  TODAY: {TODAY}
  （`STEP_LIGHT_DOC` = `true` の場合のみ追加）LIGHT_DOC: `true`
（{repo} に依存しないため、Step A・Step A2 backfill・Step B のどの独立ループからもこの1箇所の
定義をそのまま参照できる。REPO_NAME はループ変数のため各呼び出し箇所に個別記述のまま残す。
`LIGHT_DOC` も同じ理由で共通定義に含める — `STEP_LIGHT_DOC` = true の時は3箇所すべての呼び出しで単一設計案・
簡略化された確認項目を生成する必要があるため。false の時は行自体を追加しないため、エージェント側は
デフォルト値 `false` を受け取る）

## Step A0: Reference Lessons Learned Log

Read `~/.claude/skills/xddp-common/procedures/load-lessons-context.md`, apply "## Load Lessons Context" with:
  LESSONS_FILE: {XDDP_DIR}/lessons-learned.md
  TARGET_TAGS: [#方式検討, #設計, #コーディング]
→ let `LESSONS_CONTEXT`.
※ `{DOCS}/{repo}/knowledge/lessons-learned.md`（Layer 2: クローズ済みCR知見）は参照しない
  （xddp-05-arch と同一設計。Layer 1 の作業中高鮮度知見を優先する）。

## Step A-cross: Generate cross/CHD (API-first principle — only when HAS_CROSS = true)

※ LESSONS_CONTEXT は Step A-cross では明示的に使用しない（設計上の意図的省略）。
  cross/CHD はリポジトリ間インタフェース変更サマリに特化した成果物であり、
  過去知見の参照は per-repo CHD 設計（Step A）で行う。xddp-05-arch の Step A-cross と同一方針。

単位 `cross-chd`。`done` なら、この Step をすべて飛ばす（`crs_rewritten_refs.py record` も行わない）。生成したら `done` にする。

**API-first principle:** Establish the implementation dependency and interface change summary before per-repo CHD design.

Read `~/.claude/skills/xddp-common/procedures/load-steering-context.md`, apply "## Load Steering Context" with:
  XDDP_DIR: {XDDP_DIR}, INCLUDE_CROSS: true（`REPO_NAME` は渡さない）
→ let `CROSS_RULEBOOK_CONTEXT`.

cross/DSN があれば、cross/CHD を書く前に Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_rewritten_refs.py record --cr-path {CR_PATH} --cr {CR} --consumer chd:cross --from dsn:cross --carry-no-change --step 6a --today {TODAY}`（cross/CHD は cross/DSN から作るので、cross/DSN を作った時点の SP の本文を写す。失敗したら stderr を ⚠️ で Step F の報告に出して続ける）。

Generate `{CR_PATH}/06_design/cross/CHD-{CR}-cross.md` (write directly, not via agent):
- Read `~/.claude/skills/xddp-06-design/templates/06_change-design-document-cross-template.md` and write
  every section of the template（節の構成・表の列・「変更種別」の値〔`追加`／`変更`／`削除`〕はテンプレートのとおりにする）.
  「## 1. 実装依存関係」「## 2. インタフェース変更サマリ」は、cross/DSN の「## 3. インタフェース設計」「## 4. 実装依存順序」から作る.
  cross/DSN の「### 3.1. SP との対応」で `扱う` の SP に関わるインタフェースを、漏れなく入れる。内容は cross/DSN の「3.」から取り、CRS から補わない（SP の表は CHD に写さない）.
- If `CROSS_RULEBOOK_CONTEXT` is non-empty: apply its interface change conventions
  （project-rulebook-cross.md「API バージョニング規約」・「インタフェース変更手順」）
  when filling in「## 2. インタフェース変更サマリ」（breaking 判定含む）.

If cross/DSN does not exist → skip this step.
（cross行は Step 0.5 の初期値 `| cross | — | ⏳ 未着手 | - |` のまま更新しない — cross/CHD 生成は
エージェントを介さない同期的な直接 Writeのため即時完了し、`設計` 列は恒久的に `—` のまま、
`レビュー` 列も Step B-cross の開始まで `⏳ 未着手` を維持する）

## Step A-scale: CR Scale Warning (orchestrator-side)

`xddp-designer-agent` はバッチ単位のSPしか見えないため、CR全体の規模判定はオーケストレーター側で行う。

Read `{CR_PATH}/03_change-requirements/CRS-{CR}.md` Section 2 (USDM: UR→SR→SP 階層). Count all SP entries → `TOTAL_SP_COUNT`.

If `TOTAL_SP_COUNT > 50`:
  Let `SCALE_WARNING` = `"⚠️ 総SP数が{TOTAL_SP_COUNT}件です。CR分割を検討してください（UR-035）。"`
Else:
  Let `SCALE_WARNING` = 空文字列。

（この警告は Step B2 の `INTRO_NOTE` に追加する。SP数50件は UR-035 の参考目安（500行超）に
近いか判断するための暫定的な代理指標であり、シンボル数→行数の換算根拠は今後要検証。）

## Step A: Generate per-repo Change Design Documents (UR×バッチ単位)

Read `~/.claude/skills/xddp-rules/xddp.design.rules.md` to get `DESIGN_RULES`.

Read `{WORKSPACE_ROOT}/xddp.config.md` lookup already done in CR Resolution; extract `DESIGN_MAX_SP_PER_FILE`
(default: `10`).

**1. Build BATCH_PLAN (once per CR, shared across all repos):**

単位 `batch-plan`。`SAVED_NOTES` に無ければ、下のとおりに作って `done` にする。ただし、記録の無いゲート待ち（`ENTRY_ACTION` = `resume_gate`）では、CRS からでなく、索引の「## 2.」の表と各バッチファイルの SP の節から作る。
あれば、`BATCH_PLAN` = 残した値とする。どちらの場合も、索引の表に載っていて `BATCH_PLAN` に無いバッチファイル（「## Propagate CRS Changes」が足したもの）は、ファイル名と SP の節から `BATCH_PLAN` に足す。
`ENTRY_ACTION` = `resume` で、`gate:` で始まる単位が `DONE_UNITS` に無いときだけ、今の CRS との違いを次のとおりに直して、`batch-plan` を `done` にし直す（ゲートに着いた後に CRS に足した・消した SP は、Step C の派生が扱う）:
- **足した SP**（どれかの repo のバッチファイルに既に節がある SP は除き、そのファイルのバッチの `SP_IDS` に足すだけにする）**:** その UR の最後のバッチが、どの repo でもまだ `done` でなく、`DESIGN_MAX_SP_PER_FILE` 件未満なら、そこに足す。それ以外は、次の番号の新しいバッチ `CHD-{UR-ID}-{N}.md` にする
  （`N` = その UR のファイル名の番号の最大〔番号の無いファイルは 1〕 + 1）。UR ごと新しければ、下のとおりに分ける。
- **消した SP:** まだ作っていないバッチから除く。空になったバッチは `BATCH_PLAN` から外し、索引に行があれば消して、同じ UR の「バッチ」列の番号を付け直す。作り終えたバッチに残る ID は「## Propagate CRS Changes」が扱うので、そのままにする。

Read `{CR_PATH}/03_change-requirements/CRS-{CR}.md` Section 2 (USDM: UR→SR→SP 階層).
For each UR in CRS (記載順): collect all SP-IDs under it (across all SR)。UR-ID・SP-ID は CR プレフィクス
付きフル ID（形式 B。例 `CR-2026-970-UR-001`・`CR-2026-970-SP-001-001.010`）。
- CHD ファイル名は**フル UR-ID から生成する**（`CHD-{UR-ID}.md`。`{UR-ID}` はフル UR-ID）。
  例 `CHD-CR-2026-970-UR-001.md`。`CHD-` の直後にフル UR-ID を置くため CR を二重に付けない
  （従来の `CHD-{CR}-UR-XXX.md` とバイト列が一致する）。
- If SP数 ≤ `DESIGN_MAX_SP_PER_FILE`: 1バッチ。`FILE_NAME` = `CHD-{UR-ID}.md`。
- If SP数 > `DESIGN_MAX_SP_PER_FILE`: `DESIGN_MAX_SP_PER_FILE` 件ごとに分割（CRS記載順）。
  `FILE_NAME` = `CHD-{UR-ID}-{N}.md`（`N` = 1, 2, ...）。

`BATCH_PLAN` = list of `{UR_ID, UR_NAME, BATCH_INDEX (例 "1/2"。単一バッチは "-"), SP_IDS, FILE_NAME}`.

**2. Write index skeleton (per repo, direct Write — not via agent):**

`ENTRY_ACTION` が `start` でなく、索引がある repo では、骨格を書かない。`BATCH_PLAN` のバッチのうち索引に行の無いものだけを、Run via Bash で足す（失敗したら stderr を示して停止する）:
`PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_added_refs.py index-add --cr-path {CR_PATH} --cr {CR} --repo {repo} --ur {UR_ID} --file {FILE_NAME} --today {TODAY}`
それ以外の repo は、下のとおりに書く（続きからで索引が無いときは、作り終えたバッチの「該当変更」列を、そのファイルの Section 4 に変更の行があれば `あり`、無ければ `なし` とする）。

For each `{repo}` in `AFFECTED_REPOS`:
  Using `~/.claude/skills/xddp-06-design/templates/06_change-design-document-index-template.md`,
  Write `{CR_PATH}/06_design/{repo}/CHD-{CR}.md` with Section 2 の全行を `BATCH_PLAN` から構築する
  （列: UR ID・UR名・バッチ・SP数・ファイル）。「該当変更」列は全行 `(生成中)` の placeholder とする。
  冒頭の表の「参照資料」の行は、既存の CRS・SPO・DSN の後に `CURRENT_SPECS_REFS[{repo}]` のパスを足す（空なら足さない）。

**3. Invoke xddp-designer-agent per (repo, UR×バッチ):**

単位 `chd:{repo}/{FILE_NAME}`。`done` のバッチは飛ばす。`BATCH_PLAN` のすべてのバッチが `done` の repo は、この手順の残り（`record`・進捗表の更新を含む）を飛ばす。
始める前に「取り消す範囲」の表の取り消しと退避をし、エージェントが終わったら1件ずつ `done` にする。

For each `{repo}` in `AFFECTED_REPOS`:

Update per-repo progress table: `| {repo} | 🔄 進行中 | ⏳ 未着手 | - |`

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Discover CHD Files" with:
  CR_PATH: {CR_PATH}, REPO_NAME: {repo}, CR: {CR}
→ let `CHD_INDEX_FILE`（`CHD_CONTENT_FILES` は本呼び出しでは未使用。`## Discover CHD Files` は
インデックスファイル未存在時に `CHD_CONTENT_FILES` を空リストで返す設計のため、Step A 時点で
CHD が未生成の repo に対して呼び出しても `CHD_INDEX_FILE`（パス文字列）の取得は安全に行える）.

Read `~/.claude/skills/xddp-common/procedures/build-design-spec-params.md`, apply "## Build Design Spec Params" with:
  CR_PATH: {CR_PATH}, REPO_NAME: {repo}, CR: {CR}
→ let `DESIGN_SPEC_PARAMS_BASE`.

Read `~/.claude/skills/xddp-common/procedures/load-steering-context.md`, apply "## Load Steering Context" with:
  XDDP_DIR: {XDDP_DIR}
  REPO_NAME: {repo}
→ let `RULEBOOK_CONTEXT`.

designer を呼ぶ前に Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_rewritten_refs.py record --cr-path {CR_PATH} --cr {CR} --consumer chd:{repo} （続きからの場合のみ追加）--sp-ids {これから作るバッチの SP をカンマ区切り} --step 6a --today {TODAY}`（CHD を作る時点の CRS の SP の本文を記録する。作り終えたバッチの SP は記録し直さない〔書き換わった SP を後の工程が見つけられるように〕。失敗したら stderr を ⚠️ で Step F の報告に出して続ける）。

For each entry in `BATCH_PLAN`:

**Agent tool** `subagent_type=xddp-designer-agent`:
```
{DESIGN_CALL_SHARED を展開}
REPO_NAME: {repo}
{DESIGN_SPEC_PARAMS_BASE を展開}
TEMPLATE_FILE: ~/.claude/skills/xddp-06-design/templates/06_change-design-document-template.md
UR_SCOPE: {entry.SP_IDS}
OUTPUT_FILE: {CR_PATH}/06_design/{repo}/{entry.FILE_NAME}
INDEX_FILE: {CHD_INDEX_FILE}
（LESSONS_CONTEXT が空でない場合のみ追加）LESSONS_CONTEXT: {LESSONS_CONTEXT}
RULEBOOK_CONTEXT: {RULEBOOK_CONTEXT}
ADDITIONAL_REFS: {CR_PATH}/06_design/cross/CHD-{CR}-cross.md (pass if exists — must conform to interface contract)
DESIGN_TASK: {pass DESIGN_RULES content as-is}
（Step 0 で CURRENT_SPECS_REFS[repo] が空でない場合のみ追加）CURRENT_SPECS_REFS: {CURRENT_SPECS_REFS[repo]}
```

このリポジトリに該当変更がない場合はエージェントが「該当なし」の薄い内容を書く
（テンプレートの注記どおり）。エージェントは `OUTPUT_FILE` 書き込み直後に `INDEX_FILE` の自分の行の
「該当変更」列を自己申告で確定させる（実行はエージェント側、`xddp-designer-agent.md` 参照）。

続きからで、この repo のバッチを1つでも作ったら、Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_added_refs.py index-recount --cr-path {CR_PATH} --cr {CR} --repo {repo} --today {TODAY}`（索引の「SP数」の列を数え直す。失敗したら stderr を ⚠️ で示して続ける）。

`BATCH_PLAN` の全エントリについてこのリポジトリの生成が終わったら、
Update per-repo progress table: `| {repo} | ✅ 完了 | ⏳ 未着手 | - |`

## Step A2: SP Coverage Auto-Verification & Backfill

単位 `coverage`。`done` なら、この Step をすべて飛ばし、`UNRESOLVED_MISSING`・`MISSING_SP_NOTE` を残した値とする（残した値が無いゲート待ちでは、1. のスクリプトだけを行い、`missing` から `MISSING_SP_NOTE` を作る）。
始めるときに `begin` し、この Step の最後に `done` にする。

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 6a, STATE: 🔄 進行中, DETAIL_STEP: `Step A2: カバレッジ検証中`

1. Run via Bash:
   `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-06-design/scripts/chd_sp_coverage.py --crs {CR_PATH}/03_change-requirements/CRS-{CR}.md --design-dir {CR_PATH}/06_design --repos {AFFECTED_REPOS をカンマ区切りで展開}{HAS_CROSS の場合は ",cross" を追加} --cr {CR}`
   → 出力 JSON の `expected`（`EXPECTED_SP_IDS`）・`covered`（`COVERED_SP_IDS`）・`missing`（`MISSING`）・
   `by_repo`（各repoの `chd_index`・`content_files`・`covered`）を採用する。
   If the script is not found: tell the user to run `setup.sh` and stop. If it errors: display stderr and stop.
2. `MISSING` が空なら次のステップ（Step A2.5）へ進む。
4. 各 missing SP-ID について:
   a. `BATCH_PLAN` からこのSPが属する (UR, バッチ) を特定する。
   b. 各 `{repo}` の該当バッチファイルを確認し、**同じバッチ内の他のSPがそのファイルで
      Section 4 に1件以上の変更エントリを持つ repo** を「有力repo」とする。
   c. **有力repoが「ちょうど1つ」の場合のみ**自動補完する（安全側に倒す）:
      Step A本体の呼び出しと同様に `CRS_FILE, SPO_FILE, DSN_INDEX_FILE` 等の既存パラメータは
      repo・UR に対応する値でそのまま渡し、加えて以下を指定して `xddp-designer-agent` を再呼び出しする:

      Read `~/.claude/skills/xddp-common/procedures/build-design-spec-params.md`, apply "## Build Design Spec Params" with:
        CR_PATH: {CR_PATH}, REPO_NAME: {その有力repo}, CR: {CR}
      → let `DESIGN_SPEC_PARAMS_BASE`.

      Read `~/.claude/skills/xddp-common/procedures/load-steering-context.md`, apply "## Load Steering Context" with:
        XDDP_DIR: {XDDP_DIR}, REPO_NAME: {その有力repo}
      → let `RULEBOOK_CONTEXT`（この repo の値。前の repo の値を持ち越さない）.

      **Agent tool** `subagent_type=xddp-designer-agent`:
      ```
      {DESIGN_CALL_SHARED を展開}
      REPO_NAME: {その有力repo}
      RULEBOOK_CONTEXT: {RULEBOOK_CONTEXT}
      {DESIGN_SPEC_PARAMS_BASE を展開}
      OUTPUT_FILE: {その有力repoのバッチファイル}
      INDEX_FILE: {その有力repoのインデックスファイル（CHD-{CR}.md）}
      BACKFILL_SP_IDS: [missing SP-ID]
      ```
      （`CHD_INDEX_FILE` は `{repo}` にバインドされた Step A/Step B 用の定義であり、
      `{その有力repo}` はそれとは異なる変数のため再利用せず、この1箇所のみで個別に `INDEX_FILE` を
      記述する。1箇所のみの使用であれば重複のリスクがないため、専用の共有変数は導入しない）
      （`UR_SCOPE` は本呼び出しでは渡さない — `BACKFILL_SP_IDS` モードは `UR_SCOPE` を使わず
      `BACKFILL_SP_IDS` のみで対象SPを特定する。`REVIEW_FILE` モードとは排他。
      1 SP につき本ステップでの自動補完は1回のみ試行する）
      再呼び出し後、その repo のファイルを再チェックし、補完できたか確認する。
   d. **有力repoが0個、または2個以上（どのrepoの担当か一意に決まらない）の場合**、
      または c. の補完後も未解消の場合:
      自動補完を行わず `UNRESOLVED_MISSING` に記録する
      （設計根拠: docs/adr/ADR-0002-coverage-backfill-ambiguous-repo.md）。
5. `UNRESOLVED_MISSING` が空でない場合、Step B2 の `INTRO_NOTE` に追加する文言を
   `MISSING_SP_NOTE` として保持する:
   `"⚠️ 以下のSPはいずれのリポジトリのCHDにも設計エントリが見つかりませんでした（または
   担当リポジトリが一意に決まりません）。担当リポジトリを確認し手動で追記してください:
   {SP-ID一覧}"`

## Step A2.5: Co-change Candidates

Input: 対象の repo（既定は AFFECTED_REPOS。cross は対象にしない）、`REGRESSION_RERUN`（既定 `false`）。
Let `PY` = `$(command -v python3 || command -v python)`. Let `COCHANGE_CHANGED_FILES` = []. Let `COCHANGE_FIXED_FILES` = []. Let `COCHANGE_FAILED_REPOS` = [].
`COCHANGE_NOTES`（repo → 注記）が未定義なら、`SAVED_NOTES` の `cochange:{repo}` の `note` から作る（無ければ {}。呼ばれるたびに、対象の repo の分だけを置き換え、他の repo の分は残す）。
**単位 `cochange:{repo}`:** Step A2 の後に続けて行う場合は、対象を `done` でない repo だけとする（1つも無ければ、`COCHANGE_NOTE` を組み立ててこの Step を終える）。repo ごとに、始めに `begin`、終わりに（算出に失敗した repo・`new` のときも）`done` にする。
Step A2.5-refresh から呼ばれた場合は、算出し直した repo の `cochange:{repo}` を新しい注記で `done` にする（`--outputs` は渡さない。書き換えたファイルは `refresh:…` の単位が持つ）。`regression` の入口から呼ばれた場合は、ここでは記録しない。
If `DEVELOPMENT_MODE` = `new`: `COCHANGE_NOTE` = 空文字列とし、このステップの残りを行わない（既存のコードが無い）。
Let `AFTER_CODING` = progress.md の工程7 が `⬜ 未着手` でなければ true、それ以外は false。
`COCHANGE_ENGINE_READY` が true でなければ: Read `~/.claude/skills/xddp-common/procedures/ripple-engine-setup.md`, apply "## Ripple Engine Setup" with
  SPECOUT_SLICE: {SPECOUT_SLICE}, SPECOUT_SLICE_PYTHON_BIN: {SPECOUT_SLICE_PYTHON_BIN} → let `SLICE_PY`, `EFFECTIVE_SLICE_ENGINE`, `FALLBACK_NOTE`, `SETUP_ERROR`。
  履歴は次の形で残す（自由文をシェルの引数に埋め込まない。文頭を `⚠️ 工程6a:` にしない）:
  ```
  PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_progress.py history-add --cr-path {CR_PATH} --step 6a --text-stdin <<'XDDP_HISTORY_EOF'
  {残す文}
  XDDP_HISTORY_EOF
  ```
  - `SETUP_ERROR` が空でない: `COCHANGE_ENGINE_READY` を true にしない（この実行の後の呼び出しで決め直す）。対象の各 repo について
    `COCHANGE_NOTES[repo]` を空にしてから Run via Bash: `"$PY" ~/.claude/skills/xddp-06-design/scripts/chd_cochange.py invalidate --work-dir {CR_PATH}/06_design/{repo}/work/cochange --human-out {CR_PATH}/06_design/{repo}/cochange-candidates.md`、
    `{repo, kind: engine, stderr: SETUP_ERROR}` を `COCHANGE_FAILED_REPOS` に足し、`COCHANGE_NOTES[repo]` = `"⚠️ {repo}: 判定エンジンの確認が失敗したため、一緒に直す候補を算出しなかった: {SETUP_ERROR}。環境を直してから /xddp-06-design {CR} regression --repo {repo} を実行してください"` とする。
    履歴に「一緒に直す候補を判定エンジンの確認の失敗で算出せず（{repo…}: {SETUP_ERROR の1行目}）。戻り方: 環境を直してから /xddp-06-design {CR} regression --repo {repo} を実行する」を残す。
    下の For each を行わず、`COCHANGE_NOTE` を組み立てて（このステップの最後と同じ）このステップを終える。
  - `FALLBACK_NOTE` が空でない: `FALLBACK_NOTE` を人に示し、履歴に残して続ける。`COCHANGE_ENGINE_READY` = true。
  - それ以外: `COCHANGE_ENGINE_READY` = true。
（Step A2 の後に続けて行う場合だけ）Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 6a, STATE: 🔄 進行中, DETAIL_STEP: `Step A2.5: 一緒に直す候補の算出中`

For each `{repo}` in 対象の repo:
0. `COCHANGE_NOTES[repo]` = 空文字列。Let `W` = `{CR_PATH}/06_design/{repo}/work/cochange`。
   Read `~/.claude/skills/xddp-common/procedures/regression-status.md`, apply "## Regression Status" with CR: {CR}, CR_PATH: {CR_PATH}, REPO: {repo}, MODE: `params` → let `COCHANGE_PARAMS_KEY`。
1. Run via Bash: `"$PY" ~/.claude/skills/xddp-06-design/scripts/chd_regression.py elements --design-dir {CR_PATH}/06_design --specout-dir {CR_PATH}/04_specout --repos {REPOS_KEYS をカンマ区切り} --repo {repo} --cr {CR} --out {W}/cochange-elements.json`
   exit 1 なら（§4 の書式の誤り）: 「## Step A3」の 3. の a・b と同じに直す（直したバッチファイルは `COCHANGE_CHANGED_FILES` と `COCHANGE_FIXED_FILES` に足す。`COCHANGE_FIXED_FILES` にあるファイルは2回直さない）。
   なお exit 1 なら: Run via Bash: `"$PY" ~/.claude/skills/xddp-06-design/scripts/chd_cochange.py invalidate --work-dir {W} --human-out {CR_PATH}/06_design/{repo}/cochange-candidates.md`。
   `{repo, kind: section4, stderr}` を `COCHANGE_FAILED_REPOS` に足し、`COCHANGE_NOTES[repo]` = `"⚠️ {repo}: CHD §4 の書式の誤りで一緒に直す候補を算出できなかった: {stderr}。/xddp-revise {CR} design で §4 を直してから /xddp-06-design {CR} regression --repo {repo} を実行してください"` とし、この repo の残りを行わない。
2. Run via Bash: `"{SLICE_PY}" ~/.claude/skills/xddp-04-specout/scripts/specout_fieldtrace.py candidates --elements-file {W}/cochange-elements.json --repo {repo} --repo-path {REPOS_MAP[repo]} --design-dir {CR_PATH}/06_design --cr {CR} --engine {EFFECTIVE_SLICE_ENGINE} --slice-h-as {SPECOUT_SLICE_H_AS} --exclude '{EXCLUDE_PATTERNS}' --include-ext '{INCLUDE_EXTENSIONS}' --min-fields {DESIGN_COCHANGE_MIN_FIELDS} --max-depth {DESIGN_COCHANGE_MAX_DEPTH} （AFTER_CODING の場合のみ）--after-coding --out-dir {W} --human-out {CR_PATH}/06_design/{repo}/cochange-candidates.md`
   → let `CC_RESULT`。スクリプトが見つからない場合は setup.sh 実行を案内して停止する。
   exit 1・5 なら: 1. と同じく `invalidate` を実行し、`{repo, kind: candidates, stderr}` を `COCHANGE_FAILED_REPOS` に足し、`COCHANGE_NOTES[repo]` = `"⚠️ {repo}: 一緒に直す候補を算出できなかった: {stderr}"` とし、この repo の残りを行わない。
3. Let `CHECK_CMD` = `"$PY" ~/.claude/skills/xddp-06-design/scripts/chd_cochange.py check --candidates {W}/cochange-candidates.json --design-dir {CR_PATH}/06_design --repo {repo} --cr {CR} --human-out {CR_PATH}/06_design/{repo}/cochange-candidates.md`。
   `AFTER_CODING` が false なら: `CHECK_CMD` を実行する → `PRE_CHECK`（designer を呼ぶ前の照合。repo のどれかのバッチの §4・§4.1 で既に処理済みの候補を designer に渡さないため。exit 1 なら `COCHANGE_NOTES[repo]` に `"⚠️ {repo}: CHD §4 の書式の誤りで一緒に直す候補を照合できなかった: {stderr}。/xddp-revise {CR} design で §4 を直してから /xddp-06-design {CR} regression --repo {repo} を実行してください"`、exit 4 なら 4. の exit 4 と同じ行を書き、designer を呼ばず、4. も行わずに 5. へ進む〔metrics は書かず、6. の record も行わない〕）。
   Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Discover CHD Files"（CR_PATH: {CR_PATH}, REPO_NAME: {repo}, CR: {CR}）→ `CHD_INDEX_FILE`。
   Read `~/.claude/skills/xddp-common/procedures/load-steering-context.md`, apply "## Load Steering Context" with:
     XDDP_DIR: {XDDP_DIR}, REPO_NAME: {repo}
   → let `RULEBOOK_CONTEXT`（この repo の値。前の repo の値を持ち越さない）.
   For each entry in `CC_RESULT.batches` で `digest_file` があり、`PRE_CHECK.unmapped` にそのバッチの候補があるもの:
   **Agent tool** `subagent_type=xddp-designer-agent`:
   ```
   {DESIGN_CALL_SHARED を展開}
   REPO_NAME: {repo}
   RULEBOOK_CONTEXT: {RULEBOOK_CONTEXT}
   REPO_PATH: {REPOS_MAP[repo]}
   CRS_FILE: {CR_PATH}/03_change-requirements/CRS-{CR}.md
   OUTPUT_FILE: {entry.batch_file}
   INDEX_FILE: {CHD_INDEX_FILE}
   TEMPLATE_FILE: ~/.claude/skills/xddp-06-design/templates/06_change-design-document-template.md
   DESIGN_TASK: {DESIGN_RULES の内容をそのまま渡す}
   COCHANGE_DIGEST: {entry.digest_file}
   COCHANGE_UNMAPPED: {PRE_CHECK.unmapped のうちそのバッチの候補}
   REGRESSION_RERUN: {REGRESSION_RERUN}
   ```
   Append `{entry.batch_file}` to `COCHANGE_CHANGED_FILES`（既にあれば足さない）.
4. `AFTER_CODING` が false なら: `CHECK_CMD` を実行する → `CHECK`。`CHECK.unmapped` があれば、その候補の書き先のバッチごとに 3. のエージェントを `COCHANGE_UNMAPPED: {CHECK.unmapped のうちそのバッチの候補}` にして1回だけ再度呼び、
   `CHECK_CMD --metrics {CR_PATH}/metrics.jsonl --today {TODAY}` を実行する → `CHECK`。`CHECK.unmapped` が無ければ、`CHECK_CMD --metrics {CR_PATH}/metrics.jsonl --today {TODAY}` をもう一度実行する（metrics の行を repo ごとに1行にするため、`--metrics` は最後の check にだけ付ける）。
   `AFTER_CODING` が true なら: `CHECK_CMD --metrics {CR_PATH}/metrics.jsonl --today {TODAY}` を1回だけ実行する → `CHECK`。
   exit 1（§4 の書式の誤り。3. で designer が §4 に足した行の誤り。designer を呼ぶ前の誤りは 3. で扱う）なら stderr を `COCHANGE_NOTES[repo]` に `"⚠️ {repo}: 一緒に直す候補を足した後の CHD §4 の書式の誤りで照合できなかった: {stderr}。/xddp-revise {CR} design で §4 を直してから /xddp-06-design {CR} regression --repo {repo} を実行してください"` として書き、5. へ進む。
   exit 4（§4.1 の書式の誤り）なら stderr を `COCHANGE_NOTES[repo]` に `"⚠️ {repo}: CHD §4.1 の表を読めない: {stderr}。/xddp-revise {CR} design で §4.1 を直してから /xddp-06-design {CR} regression --repo {repo} を実行してください"` として書き、5. へ進む。
   （exit 1・4 のときは `CHECK` の件数が無いので、5. の件数の行は `CC_RESULT` の件数だけで書き、「照合できなかった」と添える。）
5. `COCHANGE_NOTES[repo]` に次を書く（空の項目は書かない）:
   - `"{repo}: 一緒に直す候補 確認対象 {CC_RESULT の required の合計} 件（§4 で処理 {CHECK.mapped_count}・§4.1 不要 {CHECK.excluded_count}・確認できず {CHECK.unconfirmed_count}）。確認対象にしなかった候補: 上限超過 {over_limit の合計}・遠い名前の一致のみ {name_only_far の合計}（全量: {CR_PATH}/06_design/{repo}/cochange-candidates.md。変更にする場合は /xddp-revise {CR} design で §4 に足す）"`
   - `CHECK.unconfirmed_count` > 0: `"⚠️ §4.1 で『確認できず』とした一緒に直す候補があります。§4 に足すか判断してください（/xddp-revise {CR} design）"`
   - `CHECK.unmapped` があり `AFTER_CODING` が false: `"⚠️ §4・§4.1 のどちらにも無い一緒に直す候補: {一覧}"`
   - `CHECK.unmapped` があり `AFTER_CODING` が true: `"⚠️ 工程7 の後のコードで見つかった、§4・§4.1 のどちらにも無い一緒に直す候補。起点のフィールドをまだ参照していない（直していない可能性が高い）: {印『起点のフィールドを参照済み』の無い候補の一覧}／参照している（コーディングで直した可能性がある）: {印のある候補の一覧}。直す場合は /xddp-revise {CR} design で §4 に足してから /xddp-07-code {CR} をやり直してください。直さない場合・直した場合も、§4 か §4.1 に書いてください"`
   - 未処理の上限超過が1件以上あれば（件数の行とは別の行で）: `"⚠️ {repo}: 要約の上限（表ごとに30行）を超え、designer が確認せず §4・§4.1 にもまだ無い一緒に直す候補: 表1 {CHECK.over_limit_open_by_table の 1} 件・表2 {2} 件。表2 の先頭: {CHECK.over_limit_open_head のキー（印・距離・書き先のバッチファイル名）。最大10件}。変更にする場合は /xddp-revise {CR} design で §4 に足し、変えない場合は §4.1 に理由を書いてください（全量: {CR_PATH}/06_design/{repo}/cochange-candidates.md の先頭）"`
   - `CHECK.unknown` があれば `"候補に無くなった §4.1 の行（消すかは人が決める）: {一覧}"`
   - `CHECK.conflicts` があれば `"⚠️ §4 と §4.1 の両方、または §4.1 の複数の行にある一緒に直す候補（人が整理する。§4 にあるものは変更として扱っている）: {キーと場所の一覧}"`
   - `CC_RESULT.engine_warning` があれば `"⚠️ {engine_warning}（受け手の型を決めない規則判定で算出した）"`
   - `CC_RESULT.skipped_elements` があれば `"一緒に直す候補の起点にしなかった §4 の行: {シンボルと理由}"`
   - `CC_RESULT.unresolved_types` があれば `"⚠️ 定義が見つからない起点の型（候補を出せない。人が確認する）: {一覧}"`
6. 3. の `PRE_CHECK`（`AFTER_CODING` が false のとき）と 4. の最後の check がどちらも exit 0 のときだけ record を行う（exit 1・4 なら行わない。記録が古いままなので、Step A2.5-refresh・Regression Status が古いと判定し、直した後にやり直す）。Run via Bash: `"$PY" ~/.claude/skills/xddp-06-design/scripts/chd_cochange.py record --design-dir {CR_PATH}/06_design --specout-dir {CR_PATH}/04_specout --repos {REPOS_KEYS をカンマ区切り} --repo {repo} --cr {CR} --params-key '{COCHANGE_PARAMS_KEY}' --out {W}/cochange-inputs.json`

Let `COCHANGE_NOTE` = AFFECTED_REPOS の順に、`COCHANGE_NOTES` の空でない値を改行でつないだもの。

## Step A3: Regression Scope

Input: 対象の repo（既定は AFFECTED_REPOS）、`REGRESSION_RERUN`（既定 `false`）。
Let `PY` = `$(command -v python3 || command -v python)`. Let `A3_CHANGED_FILES` = []. Let `A3_FAILED_REPOS` = []. Let `A3_FIXED_FILES` = []（この呼び出しで `SECTION4_ERRORS` で直したバッチファイル）。
`A3_CHANGED_FILES`・`A3_FIXED_FILES` に足すときは、既にあれば足さない。
このステップは repo の単位で止まらない（失敗した repo は飛ばして `A3_FAILED_REPOS` に足し、次の repo へ進む）。
Let `CODE_CHANGED_FLAG` = progress.md の工程7 が `⬜ 未着手` でなければ `--code-changed`、それ以外は空文字列。
`COCHANGE_FIXED_FILES` が未定義なら [] とする。
`REGRESSION_NOTES`（repo → 注記）が未定義なら、`SAVED_NOTES` の `regression:{repo}` の `note` から作る（無ければ {}。呼ばれるたびに、対象の repo の分だけを置き換え、他の repo の分は残す）。
**単位 `regression:{repo}`:** 扱いは「## Step A2.5」の `cochange:{repo}` と同じ（Step A3-refresh から呼ばれた場合は `--outputs` を渡さずに `done`。`regression` の入口からの場合は、ここでは記録しない。SPO が無くて飛ばした repo も `done` にする）。
If `DEVELOPMENT_MODE` = `new`: `REGRESSION_NOTE` = 空文字列とし、このステップの残りを行わない（既存の動作が無いため回帰の対象が無い。§7.1 は Step A の「なし」のまま）.

（Step A2 の後に続けて行う場合だけ。`regression` のやり直し・Step A3-refresh から呼ばれた場合は行わない）Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 6a, STATE: 🔄 進行中, DETAIL_STEP: `Step A3: 回帰の範囲の算出中`

For each `{repo}` in 対象の repo:
0. `REGRESSION_NOTES[repo]` = 空文字列。
1. `{CR_PATH}/04_specout/{repo}/SPO-{CR}.md` が無ければこの repo を飛ばす（§7.1 は「なし」のまま）。
2. Read `~/.claude/skills/xddp-common/procedures/regression-status.md`, apply "## Regression Status" with CR: {CR}, CR_PATH: {CR_PATH}, REPO: {repo}, MODE: `params` → let `REGRESSION_PARAMS_KEY`, `REGRESSION_BACKEND`.
3. Run via Bash: `"$PY" ~/.claude/skills/xddp-06-design/scripts/chd_regression.py elements --design-dir {CR_PATH}/06_design --specout-dir {CR_PATH}/04_specout --repos {REPOS_KEYS をカンマ区切り} --repo {repo} --cr {CR} --out {CR_PATH}/06_design/{repo}/work/regression/regression-elements.json`
   exit 1 なら（§4 の書式の誤り。stderr は1行に1件 `{バッチファイル}\t{行番号}\t{理由}`）:
   a. stderr をバッチファイルごとにまとめる（`elements` は関係する他の repo の §4 も読むので、他の repo のバッチファイルも含みうる）。`A3_FIXED_FILES` にも `COCHANGE_FIXED_FILES`（直前に行った Step A2.5 で直したファイル）にも無い各バッチファイルについて（同じ呼び出しの中で、別の repo の処理・Step A2.5 で直したファイルを2回直さない）、そのファイルの repo（`{CR_PATH}/06_design/{err_repo}/` の `err_repo`）の "## Discover CHD Files" で `ERR_INDEX_FILE` を解決し、"## Load Steering Context"（XDDP_DIR: {XDDP_DIR}, REPO_NAME: {err_repo}）で `RULEBOOK_CONTEXT` を読み直して、**Agent tool** `subagent_type=xddp-designer-agent` を1回呼ぶ:
      ```
      {DESIGN_CALL_SHARED を展開}
      REPO_NAME: {err_repo}
      RULEBOOK_CONTEXT: {RULEBOOK_CONTEXT}
      REPO_PATH: {REPOS_MAP[err_repo]}
      OUTPUT_FILE: {そのバッチファイル}
      INDEX_FILE: {ERR_INDEX_FILE}
      TEMPLATE_FILE: ~/.claude/skills/xddp-06-design/templates/06_change-design-document-template.md
      DESIGN_TASK: {DESIGN_RULES の内容をそのまま渡す}
      SECTION4_ERRORS: {そのバッチファイルの stderr の行}
      REGRESSION_RERUN: {REGRESSION_RERUN}
      ```
      Append そのバッチファイル to `A3_CHANGED_FILES` and `A3_FIXED_FILES`.
   b. 3. のコマンドをもう一度実行する。exit 0 なら下の `NO_SYMBOL_ROWS` を決めて 4. へ進む。
   c. なお exit 1 なら: Run via Bash: `"$PY" ~/.claude/skills/xddp-06-design/scripts/chd_regression.py invalidate --work-dir {CR_PATH}/06_design/{repo}/work/regression --human-out {CR_PATH}/06_design/{repo}/regression-candidates.md`。`{repo, kind: section4, stderr}` を `A3_FAILED_REPOS` に足し、`REGRESSION_NOTES[repo]` = `"⚠️ {repo}: CHD §4 の書式の誤りで回帰の範囲を算出できなかった（回帰の行は書いていない。誤りのあるファイル: {stderr のバッチファイルの一覧〔他の repo のファイルを含みうる〕}）: {stderr}。/xddp-revise {CR} design で §4 を直すと、Step B2 で回帰の範囲を算出し直す（工程6 の後なら /xddp-06-design {CR} regression --repo {repo}）"` とし、この repo の残り（4.〜9.）を行わない（`invalidate` が入力の記録を消すので、Step A3-refresh と /xddp-09-test の Step 0.3 が `RECORDED: false` として拾う）。
   exit 0 なら（b で直した後を含む）: let `NO_SYMBOL_ROWS` = stdout の JSON の `no_symbol_rows`。空でなければ let `NO_SYMBOL_NOTE` = `"⚠️ 変更シンボルが「-」の行は、回帰の候補・一緒に直す候補を出せない（未決なら、決まったら §4 を直す。識別子の無いファイルなら、このままでよい）: {repo・SP-ID・変更ファイルの一覧}"`、空なら空文字列。
4. Run via Bash: `"$PY" ~/.claude/skills/xddp-04-specout/scripts/specout_bfs.py regression-candidates --repo-dir {CR_PATH}/04_specout/{repo} --repo {repo} --repo-path {REPOS_MAP[repo]} --elements-file {CR_PATH}/06_design/{repo}/work/regression/regression-elements.json --design-dir {CR_PATH}/06_design （STEP_REGRESSION_MAX_DISTANCE が空でない場合のみ）--max-distance {STEP_REGRESSION_MAX_DISTANCE} --backend {REGRESSION_BACKEND} --exclude '{EXCLUDE_PATTERNS}' --include-ext '{INCLUDE_EXTENSIONS}' --hit-filter {SPECOUT_HIT_FILTER} --slice-h-as {SPECOUT_SLICE_H_AS} {CODE_CHANGED_FLAG} --out-dir {CR_PATH}/06_design/{repo}/work/regression --human-out {CR_PATH}/06_design/{repo}/regression-candidates.md`
   → let `RC_RESULT`。exit 1・2 なら: 3. の c と同じく `invalidate` を実行し、`{repo, kind: candidates, stderr}` を `A3_FAILED_REPOS` に足し、`REGRESSION_NOTES[repo]` = `"⚠️ {repo}: 回帰の候補を算出できなかった（回帰の行は書いていない）: {stderr}"`（`NO_SYMBOL_NOTE` が空でなければ続けて書く）とし、この repo の残り（5.〜9.）を行わない。
5. Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Discover CHD Files"（CR_PATH: {CR_PATH}, REPO_NAME: {repo}, CR: {CR}）→ `CHD_INDEX_FILE`。
   Read `~/.claude/skills/xddp-common/procedures/load-steering-context.md`, apply "## Load Steering Context" with:
     XDDP_DIR: {XDDP_DIR}, REPO_NAME: {repo}
   → let `RULEBOOK_CONTEXT`（この repo の値。前の repo の値を持ち越さない）.
6. For each entry in `RC_RESULT.batches` で `digest_file` があるもの（確認対象のあるバッチ）:
   **Agent tool** `subagent_type=xddp-designer-agent`:
   ```
   {DESIGN_CALL_SHARED を展開}
   REPO_NAME: {repo}
   RULEBOOK_CONTEXT: {RULEBOOK_CONTEXT}
   REPO_PATH: {REPOS_MAP[repo]}
   OUTPUT_FILE: {entry.batch_file}
   INDEX_FILE: {CHD_INDEX_FILE}
   REGRESSION_DIGEST: {entry.digest_file}
   REGRESSION_RERUN: {REGRESSION_RERUN}
   ```
   Append `{entry.batch_file}` to `A3_CHANGED_FILES`.
7. Run via Bash: `"$PY" ~/.claude/skills/xddp-06-design/scripts/chd_regression.py check --candidates {CR_PATH}/06_design/{repo}/work/regression/regression-candidates.json --design-dir {CR_PATH}/06_design --repo {repo} --cr {CR}` → let `CHECK`。
   `CHECK.unmapped` があれば、その候補の書き先のバッチごとに 6. のエージェントを1回だけ `REGRESSION_UNMAPPED: {そのバッチの unmapped}` を足して再度呼び、7. をもう一度行う（候補の書き先のバッチは `regression-candidates.json` の `candidates[].batch_file`）。
   exit 1（§7・§7.1 の表の書式の誤り）なら stderr を `REGRESSION_NOTES[repo]` に `"⚠️ {repo}: CHD §7・§7.1 の表を読めない: {stderr}"` として書き、8. へ進む。
8. `REGRESSION_NOTES[repo]` に次を書く（空の項目は書かない）:
   - `"{repo}: 回帰の確認対象 {required の合計} 件（§7 の回帰の行 {mapped_count}・§7.1 {excluded_count}）。確認対象にしなかった候補: 名前の一致のみ {name_only_count}・上限超過 {over_limit_count}（全量: {CR_PATH}/06_design/{repo}/regression-candidates.md。確認項目にする場合は /xddp-revise {CR} design で §7 に回帰の行を足す）"`（件数は `RC_RESULT.batches` の合計）
   - `CHECK.unmapped` が残れば `"⚠️ §7・§7.1 のどちらにも無い回帰の候補: {一覧}"`
   - `CHECK.unknown` があれば `"候補に無くなった回帰の行・§7.1 の行（消すかは人が決める）: {一覧}"`
   - `direct_search_elements`・`self_truncated_elements` があれば `"波紋調査でたどりきれなかった変更シンボル（直接の参照元を候補に足した）: {一覧}。深く追う場合は /xddp-investigate {CR} ripple --adopt --repo {repo} {シンボル}"`
   - `direct_search_impossible` があれば `"⚠️ 識別子として検索できない変更シンボル（回帰の候補を出せない。人が確認する）: {一覧}"`
   - `missing_files` があれば `"⚠️ CHD §4 の変更ファイルがリポジトリに見つからない変更シンボル（素の名前で検索した。§4 のパスを確認する）: {一覧}"`
   - `truncated_elements` があれば `"下流が打ち切られた変更シンボル: {シンボルと理由}"`
   - `after_coding_elements` があれば `"工程7 の後のコードで直接の参照元を検索した変更シンボル（変更前の参照元は含まない。人が確認する）: {一覧}"`
   - `NO_SYMBOL_NOTE`
9. Run via Bash: `"$PY" ~/.claude/skills/xddp-06-design/scripts/chd_regression.py record --design-dir {CR_PATH}/06_design --specout-dir {CR_PATH}/04_specout --repos {REPOS_KEYS をカンマ区切り} --repo {repo} --cr {CR} --params-key '{REGRESSION_PARAMS_KEY}' --out {CR_PATH}/06_design/{repo}/work/regression/regression-inputs.json`

Let `REGRESSION_NOTE` = AFFECTED_REPOS の順に、`REGRESSION_NOTES` の空でない値を改行でつないだもの（今回やり直さなかった repo の分も含む。Step B2 の `INTRO_NOTE` はこれを使う）。

## Step A3-review: Review Regression Rows

Step A3 のあと Step B を通らない場合（やり直しの入口・Step A3-refresh・Step B の後）だけ行う（Step A3 の後に続けて Step B へ進む通常の流れでは行わない）。
For each `{file}` in `A3_CHANGED_FILES` と `COCHANGE_CHANGED_FILES` の和（重複を除く。`COCHANGE_CHANGED_FILES` が未定義なら空）（対応する `BATCH_PLAN` エントリの `UR_ID` を特定する）:
  Read `~/.claude/skills/xddp-common/procedures/final-review-pass.md`, apply "## Final Review Pass" with:
    DOCUMENT_TYPE: CHD, NEXT_DOCUMENT_TYPE: TSP, TARGET_FILE: {file}, REFERENCE_FILES: {Step B と同一}, REVIEW_ROUND: (last_round + 1),
    OUTPUT_FILE: {CR_PATH}/06_design/{file の repo}/review/06_design-review-{UR_ID}[-{N}].md（`last_round` も file の repo のレビューファイルから読む。A3_CHANGED_FILES は §4 の書式を直した他の repo のファイルを含みうる）

## Step A2.5-refresh: Refresh Co-change Candidates If Stale

呼ばれたときだけ行う（Step B・Step B2 から呼ぶ）。
1. Let `COCHANGE_CHANGED_FILES` = []. Let `COCHANGE_FIXED_FILES` = []. Let `REFRESHED_COCHANGE_REPOS` = []（続けて行う Step A3-refresh が、前の呼び出しで直したファイルの一覧を使わないように空にする）。
   `DEVELOPMENT_MODE` = `new` なら、ここで終わる。
2. For each `{repo}` in AFFECTED_REPOS（cross を除く）:
   Read `~/.claude/skills/xddp-common/procedures/regression-status.md`, apply "## Regression Status" with CR: {CR}, CR_PATH: {CR_PATH}, REPO: {repo}, MODE: `status` → `COCHANGE_STALE`, `COCHANGE_RECORDED`。
   `COCHANGE_STALE` が true または `COCHANGE_RECORDED` が false なら、`{repo}` を `REFRESHED_COCHANGE_REPOS` に足す。
3. `REFRESHED_COCHANGE_REPOS` が空なら終わる。
4. 「## Step A2.5」を1回だけ、対象の repo＝`REFRESHED_COCHANGE_REPOS`・`REGRESSION_RERUN: false` で行う（1つの呼び出しにつき1回だけ。繰り返さない）。

## Step A3-refresh: Refresh Regression Scope If Stale

呼ばれたときだけ行う（Step B・Step B2 から呼ぶ。Step A3 の後に続けて行わない）。
Input: 確かめる repo の一覧（既定は AFFECTED_REPOS）、`WITH_REVIEW`（既定 `true`。`false` なら Step A3-review を行わない）。
1. Let `A3_CHANGED_FILES` = []. Let `REFRESHED_REPOS` = [].
2. For each `{repo}`（DEVELOPMENT_MODE ≠ new かつ SPO がある repo）:
   Read `~/.claude/skills/xddp-common/procedures/regression-status.md`, apply "## Regression Status" with CR: {CR}, CR_PATH: {CR_PATH}, REPO: {repo}, MODE: `status` → `STALE`, `RECORDED`.
   `STALE` が true または `RECORDED` が false なら、`{repo}` を `REFRESHED_REPOS` に足す。
3. `REFRESHED_REPOS` が空なら終わる（`A3_CHANGED_FILES` は空のまま。`REGRESSION_NOTES` は変えない）。
4. 「## Step A3」を1回だけ、対象の repo＝`REFRESHED_REPOS`・`REGRESSION_RERUN: false` で行う（repo ごとに呼ばない。工程6 の初版の作成の流れの中なので版数を上げない。`REFRESHED_REPOS` の分の `REGRESSION_NOTES` だけが置き換わり、`A3_CHANGED_FILES` はその全 repo の書き換えたファイルになる）。
   `WITH_REVIEW` が true なら続けて「## Step A3-review」を行う。
   （1つの呼び出しにつき1回だけ。やり直した後にさらに古いと判定されても繰り返さない）

## Step B: Review Loop (up to `REVIEW_MAX_ROUNDS.CHD` rounds)

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 6a, STATE: 🔄 進行中, DETAIL_STEP: `Step B: AIレビュー中`

Let `OVERSIZED_FILES` = [].
（すべてのレビューループを飛ばすときは、上の Progress Update を行わない。1つも行わない repo の進捗表の更新も行わない。UR の抜粋と、`OVERSIZED_FILES` の数えは、ループを飛ばしても行う）

`ENTRY_ACTION` = `resume` で、`gate:` で始まる単位が `DONE_UNITS` に無く、単位 `refresh:Step B` が `done` なら、`status` を実行する。その `unfinished_reviews` に、`AFFECTED_REPOS` のバッチファイルのレビューファイル（cross を除く）があれば、レビューループを始める前に次を行う（続きの修正の後に、下の `refresh:Step B` をもう一度行うため）:
1. `SAVED_NOTES` の `refresh:Step B` の `cochange_files`・`a3_files` のバッチファイルと、そのレビューファイルのうち、`OUTPUTS_CHANGED` に無いものを `refresh` する（1つも無ければ実行しない。`OUTPUTS_CHANGED` にあるものは人の直しなので `refresh` しない）。
2. `drop --unit "refresh:Step B"` で取り消す。

For each `{repo}` in `AFFECTED_REPOS`:

Update per-repo progress table: `| {repo} | ✅ 完了 | 🔄 進行中 | - |`

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Discover CHD Files" with:
  CR_PATH: {CR_PATH}, REPO_NAME: {repo}, CR: {CR}
→ let `CHD_INDEX_FILE`, `CHD_CONTENT_FILES`.

Read `~/.claude/skills/xddp-common/procedures/load-steering-context.md`, apply "## Load Steering Context" with:
  XDDP_DIR: {XDDP_DIR}, REPO_NAME: {repo}
→ let `RULEBOOK_CONTEXT`（この repo の値。前の repo の値を持ち越さない）.

For each `{file}` in `CHD_CONTENT_FILES`（対応する `BATCH_PLAN` エントリの `UR_ID`／`BATCH_INDEX`／`SP_IDS` を特定する）:

Run via Bash（当該 UR の Review Loop 初回のみ実行し、ラウンド間は再生成せず使い回す。CRS は
Step B 実行中に変わらないため）:
  `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_ur_scope.py --crs {CR_PATH}/03_change-requirements/CRS-{CR}.md --ur-id {entry.UR_ID} --out {CR_PATH}/06_design/{repo}/crs-scope-{entry.UR_ID}.md`
→ 失敗時（`ur_found: false` を含む）は工程を止めて人に報告する（ベストエフォート化しない。CRS の
  該当UR欠落はレビュー対象の完全性に関わる異常系のため）。

Read `~/.claude/skills/xddp-common/procedures/review-loop.md`, apply "## Review Loop" with:
  DOCUMENT_TYPE: CHD
  NEXT_DOCUMENT_TYPE: TSP
  CONFIG_KEY: REVIEW_MAX_ROUNDS.CHD
  （`STEP_REVIEW_ROUNDS` が空でない場合のみ追加）MAX_ROUNDS_OVERRIDE: `{STEP_REVIEW_ROUNDS}`
  TARGET_FILE: {file}
  REFERENCE_FILES: [{CR_PATH}/06_design/{repo}/crs-scope-{entry.UR_ID}.md, （{CR_PATH}/04_specout/{repo}/SPO-{CR}.md が存在する場合のみ追加）{CR_PATH}/04_specout/{repo}/SPO-{CR}.md, （{CR_PATH}/06_design/{repo}/work/regression/regression-digest-{file のファイル名} が存在する場合のみ追加）その要約, （{CR_PATH}/06_design/{repo}/work/cochange/cochange-digest-{file のファイル名} が存在する場合のみ追加）その要約]
  REVIEW_OUTPUT_FILE: {CR_PATH}/06_design/{repo}/review/06_design-review-{UR_ID}[-{N}].md
  FIXER_AGENT: xddp-designer-agent
  （`STEP_LIGHT_REVIEW` = `true` の場合のみ追加）EXTRA_REVIEWER_PARAMS: LIGHT_REVIEW: `true`
  FIXER_PARAMS:
    {DESIGN_CALL_SHARED を展開}
    REPO_NAME: {repo}
    RULEBOOK_CONTEXT: {RULEBOOK_CONTEXT}
    REPO_PATH: {REPOS_MAP[repo]}
    UR_SCOPE: {entry.SP_IDS}
    OUTPUT_FILE: {file}
    INDEX_FILE: {CHD_INDEX_FILE}
    REVIEW_FILE: {CR_PATH}/06_design/{repo}/review/06_design-review-{UR_ID}[-{N}].md
    （要約が存在する場合のみ追加）REGRESSION_DIGEST_REF: {その要約}
    （一緒に直す候補の要約が存在する場合のみ追加）COCHANGE_DIGEST_REF: {その要約}
  PROGRESS_CR_PATH: {CR_PATH}
  PROGRESS_STEP_NUM: 6a
  METRICS_TARGET: {repo}/{UR_ID}
  RESUMABLE: true

Read `{file}` Section 4 (トレーサビリティマトリクス). Count rows.
If row count > `DESIGN_MAX_SYMBOLS_PER_FILE`（default: `30`）: append `{file}` to `OVERSIZED_FILES`.

`CHD_CONTENT_FILES` の全ファイルについてこのリポジトリのレビューが終わったら、
Update per-repo progress table: `| {repo} | ✅ 完了 | ✅ 完了 | {TODAY} |`

単位 `refresh:Step B`。`done` なら、次の段落を行わない。始めるときに `begin` し、Step A3-review まで終えてから `done` にする。
`BEGUN_UNITS` にあれば（途中で止まった）、もう一度行い、残した値の一覧と、`status` の `changed_since_begin` のバッチファイルを `A3_CHANGED_FILES` に、残した repo を `REFRESHED_COCHANGE_REPOS`・`REFRESHED_REPOS` に足す（重複は除く。止まる前に直したファイルをレビューから漏らさないため）。
Step A2.5-refresh・Step A3-refresh がそれぞれ終わるたびに、4つの一覧を `begin --notes-stdin` で残し直す。

全 repo の Review Loop の後に、「## Step A2.5-refresh」→「## Step A3-refresh」（`WITH_REVIEW: false`）の順に行い、`A3_CHANGED_FILES` と `COCHANGE_CHANGED_FILES` の和が空でなければ「## Step A3-review」を行う（レビューの修正で §4 が変わった repo の一緒に直す候補と回帰の範囲を作り直す。Step A2.5 が §4 に行を足すと回帰の起点が変わるので、Step A3-refresh より前に行う）。

SCALE_WARNING は「## Step B2: Human Review Gate」の `INTRO_NOTE` で中継表示する。

## Step B-cross: Cross CHD AI Review (only when HAS_CROSS = true)

If `HAS_CROSS`:
  Update per-repo progress table: `| cross | — | 🔄 進行中 | - |`

  Read `~/.claude/skills/xddp-common/procedures/cross-artifact-review.md`, apply "## Cross Artifact Review" with:
    CR_PATH: {CR_PATH}
    STEP_NUM: 6a
    STEP_LABEL: `Step B-cross`
    DOCUMENT_TYPE: CHD
    NEXT_DOCUMENT_TYPE: TSP
    TARGET_FILE: {CR_PATH}/06_design/cross/CHD-{CR}-cross.md
    REFERENCE_FILES: [
      {CR_PATH}/03_change-requirements/CRS-{CR}.md,
      {CR_PATH}/04_specout/cross/SPO-{CR}-cross.md (if exists),
      {CR_PATH}/05_architecture/cross/DSN-{CR}-cross.md (if exists),
      for each {repo} in AFFECTED_REPOS: {CR_PATH}/06_design/{repo}/CHD-{CR}.md (if exists)
    ]
    OUTPUT_FILE: {CR_PATH}/06_design/cross/review/06_design-cross-review.md
    DOC_DESCRIPTION: `インタフェース変更のサマリに特化した成果物`
    RESUMABLE: true
    （`STEP_LIGHT_REVIEW` = `true` の場合のみ追加）EXTRA_REVIEWER_PARAMS: LIGHT_REVIEW: `true`

  Update per-repo progress table: `| cross | — | ✅ 完了 | {TODAY} |`

## Step B2: Human Review Gate

単位 `gate:Step B2` か `gate:{GATE2}` が `done` のときと、`GATE_LABEL` = `GATE2` のときは、1つ目のゲートを開かず（次の `ARTIFACTS_TEXT` から「## Human Review Gate」までを行わず）、下の `If CHANGED` へ進む
（`GATE_LABEL` = `GATE2` のときと `gate:{GATE2}` が `done` のときは、`CHANGED` = true とし、2つ目のゲートの項目だけを行う）。

Build `ARTIFACTS_TEXT` by expanding the following (AFFECTED_REPOS/HAS_CROSS are already resolved
in this skill's scope。詳細は各UR別ファイルへのリンクをインデックス経由で案内し、全バッチファイルを
並べて冗長になることを避ける):
```
{for each repo in AFFECTED_REPOS:}
- {repo}: `{CR_PATH}/06_design/{repo}/CHD-{CR}.md`（インデックス。詳細は各UR別ファイルへのリンクを参照）
  - AIレビュー: `{CR_PATH}/06_design/{repo}/review/`
{if HAS_CROSS:}
- cross: `{CR_PATH}/06_design/cross/CHD-{CR}-cross.md`
  - AIレビュー: `{CR_PATH}/06_design/cross/review/06_design-cross-review.md`
```

Build `INTRO_NOTE` by concatenating（空でないもののみ）: `SCALE_WARNING`（Step A-scale）、
`MISSING_SP_NOTE`（Step A2）、`COCHANGE_NOTE`（Step A2.5。全 repo の `COCHANGE_NOTES` をつないだもの）、`REGRESSION_NOTE`（Step A3。全 repo の `REGRESSION_NOTES` をつないだもの）。
`COCHANGE_NOTE`・`REGRESSION_NOTE` は、ここで `status` の `notes` の `cochange:`・`regression:` から作る。記録の無いゲート待ちでは、2つの代わりに
「ℹ️ 一緒に直す候補・回帰の注記は残っていません。`06_design/{repo}/cochange-candidates.md`・`regression-candidates.md` を確かめてください」と書く。

Build `OPTION_NOTE`:
If `OVERSIZED_FILES` is non-empty:
  `OPTION_NOTE` = `"⚠️ 以下のファイルは変更シンボル数が{DESIGN_MAX_SYMBOLS_PER_FILE}件を超えています。
  /xddp-revise で手動分割を検討してください: {OVERSIZED_FILES一覧}"`
Else: `OPTION_NOTE` = 空文字列。

Read `~/.claude/skills/xddp-common/procedures/human-review-gate.md`, apply "## Human Review Gate" with:
  CR_PATH: {CR_PATH}
  STEP_NUM: 6a
  STEP_LABEL: `Step B2`
  ARTIFACTS_TEXT: {built above}
  INTRO_NOTE: {built above}
  SHOW_OPEN_ITEMS: true
  OPTION_NOTE: {built above}
  REVISE_COMMAND: `/xddp-revise {CR} design`（対象リポジトリを指定）
  RESUMABLE: true
  RESUME: （`ENTRY_ACTION` = `resume_gate` かつ `GATE_LABEL` = `Step B2` の場合）true ／（それ以外）false
  GATE_OUTPUTS: [各 repo の索引・全バッチファイル、（HAS_CROSS の場合）cross CHD、それぞれのレビューファイル]
→ let `CHANGED`, `CHANGED_FILES`.

If `CHANGED`（単位 `final:Step B2:{レビューファイル}` が `done` のものは飛ばす。最終レビューの `last_round` は、行う直前にレビューファイルの「レビュー回数」から読む〔ゲートを開いている間に `regression` がレビューした分を数えるため〕）:
- 単位 `refresh:Step B2`（`done` なら飛ばし、一覧を残した値とする。始め方・途中で止まったとき・残す値は「## Step B」の `refresh:Step B` と同じで、Step A3-refresh まで終えたら `done` にする）:
  「## Step A2.5-refresh」→「## Step A3-refresh」（`WITH_REVIEW: false`）の順に行う（書き換えたファイルは直後の Final Review Pass でレビューされる）。
- For each `{repo}` in `AFFECTED_REPOS`, for each `{file}` in `CHD_CONTENT_FILES`（Step B と同一の解決方法）:
  Read `~/.claude/skills/xddp-common/procedures/final-review-pass.md`, apply "## Final Review Pass" with:
    DOCUMENT_TYPE: CHD
    NEXT_DOCUMENT_TYPE: TSP
    TARGET_FILE: {file}
    REFERENCE_FILES: {Step B と同一}
    REVIEW_ROUND: (last_round + 1)
    OUTPUT_FILE: {CR_PATH}/06_design/{repo}/review/06_design-review-{UR_ID}[-{N}].md
    RESUMABLE: true, STEP_LABEL: `Step B2`
    FIXER_AGENT: xddp-designer-agent
    FIXER_PARAMS: Step B のこのファイルの「## Review Loop」と同じ項目。値は、修正役を呼ぶときに、Step B の始めの手順（「## Load Steering Context」等）で求め直す（前の repo の値を持ち越さない）
- If HAS_CROSS and the user changed cross/ CHD（「## Resume Units」の「ゲートで cross の成果物が直されたか」）: Read `~/.claude/skills/xddp-common/procedures/final-review-pass.md`,
  apply "## Final Review Pass" with:
    DOCUMENT_TYPE: CHD
    NEXT_DOCUMENT_TYPE: TSP
    TARGET_FILE: {CR_PATH}/06_design/cross/CHD-{CR}-cross.md
    REFERENCE_FILES: {Step B-cross と同一}
    REVIEW_ROUND: (last_round + 1)
    OUTPUT_FILE: {CR_PATH}/06_design/cross/review/06_design-cross-review.md
    RESUMABLE: true, STEP_LABEL: `Step B2`
- 2つ目のゲート（単位 `gate:{GATE2}` が `done` なら開かず、残した `changed`・`changed_files` で下の最終レビューへ進む）:
  `REFRESHED_COCHANGE_REPOS`・`REFRESHED_REPOS`・`A3_CHANGED_FILES`・`COCHANGE_CHANGED_FILES` と注記は、ここで `status` の `notes` の `refresh:Step B2`・`cochange:`・`regression:` から読む（値が無ければ、この実行で得た値）。
  `GATE_LABEL` = `GATE2` なら、一覧が空でも必ず開く。残した一覧が無ければ、全バッチファイルと、ある `cochange-candidates.md`・`regression-candidates.md` を示し、注記は1つ目のゲートの「記録の無いゲート待ち」と同じ文とする。
  それ以外は、`A3_CHANGED_FILES` と `COCHANGE_CHANGED_FILES` の和が空でなければ開く。
  Read `~/.claude/skills/xddp-common/procedures/human-review-gate.md`, apply "## Human Review Gate" with
  CR_PATH: {CR_PATH}, STEP_NUM: 6a, STEP_LABEL: `Step B2（一緒に直す候補・回帰の範囲）`, ARTIFACTS_TEXT: {その和の一覧と `REFRESHED_COCHANGE_REPOS` の各 repo の `{CR_PATH}/06_design/{repo}/cochange-candidates.md` と `REFRESHED_REPOS` の各 repo の `{CR_PATH}/06_design/{repo}/regression-candidates.md`}, RESUMABLE: true, RESUME: {`ENTRY_ACTION` = `resume_gate` かつ `GATE_LABEL` = `GATE2` なら true、それ以外は false}, GATE_OUTPUTS: [{示したバッチファイル}、そのレビューファイル], INTRO_NOTE: {`REFRESHED_COCHANGE_REPOS` の順に `COCHANGE_NOTES[repo]` の空でない値、続けて `REFRESHED_REPOS` の順に `REGRESSION_NOTES[repo]` の空でない値を改行でつないだもの}, OPTION_NOTE: 空, REVISE_COMMAND: `/xddp-revise {CR} design`
  → `CHANGED` なら、示したバッチファイルと `CHANGED_FILES` のバッチファイル（`CHANGED_FILES` が null なら全バッチファイル）について Final Review Pass を（上と同じ引数で、`STEP_LABEL` だけ `GATE2` として。`final:{GATE2}:…` が `done` のものは飛ばす）行う（ここでは Step A2.5-refresh・Step A3-refresh を繰り返さない。なお古ければ /xddp-09-test の Step 0.3 が知らせる）。

## Step C: Feed Design Results Back to CRS

単位 `crs-feedback`（記録は `--step 6a`。進捗表の 6b とは別）。`done` なら、この Step をすべて飛ばす。始めるときに CRS を `backup --copy` で写し、`begin` する。2回目の派生まで終えてから `done` にする。
途中で止まっていたら（`BEGUN_UNITS` にある）、CRS を戻さずに、この Step の先頭からもう一度行う（CRS へは未反映の項目だけを拾う）。
`PROPAGATION_NOTE_BEFORE`・spec-writer の報告・`PROPAGATION_NOTE` は、得るたびに `begin --notes-stdin` で残す（前の値があれば、それに足す。同じ文は重ねない）。
派生（1回目・2回目とも）が CHD（cross を含む）とそのレビューファイルを書き換えたら `refresh` する。

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 6a, STATE: 🔄 進行中, DETAIL_STEP: `Step C: CRSフィードバック中`
Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 6b, STATE: 🔄 進行中, DETAIL_STEP: `Step C: CRSフィードバック中`

Read `~/.claude/skills/xddp-common/procedures/propagate-crs-changes.md`, apply "## Propagate CRS Changes" with:
  CR: {CR}, CR_PATH: {CR_PATH}, TODAY: {TODAY}, REPOS_KEYS: {REPOS_KEYS}, IS_MULTI: {IS_MULTI}, REPOS_MAP: {REPOS_MAP},
  WORKSPACE_ROOT: {WORKSPACE_ROOT}, XDDP_DIR: {XDDP_DIR}, DOCS_DIR: {DOCS_DIR},
  VCS_TYPE: {VCS_TYPE}, VCS_BASE_BRANCH: {VCS_BASE_BRANCH}, VCS_AUTO_BRANCH: {VCS_AUTO_BRANCH}, VCS_BRANCH_PREFIX: {VCS_BRANCH_PREFIX},
  STEP_NUM: 6b, CAN_DEFER: true, ASK_DEFERRED: true, INCLUDE_ADDITIONS: false
→ let `PROPAGATION_NOTE_BEFORE`, `REMAINING_DROPPED_IDS`.

For each `{repo}` in `AFFECTED_REPOS`: Read `~/.claude/skills/xddp-common/SKILL.md`, apply
"## Discover CHD Files" with `CR_PATH: {CR_PATH}, REPO_NAME: {repo}, CR: {CR}` → let `CHD_CONTENT_FILES`,
then Read all files in `CHD_CONTENT_FILES`. Also read cross/CHD (if exists).
For each file, extract items that are not yet reflected in CRS (new constraints, interface specs,
error conditions, out-of-scope items). Compose a unified `DESIGN_FEEDBACK` list in the format:
`種別: {追加UR/追加SR/追加SP/廃止SR/廃止SP} | 内容: ... | 根拠: {CHD のファイル名} §X [{repo}]`
（`{CHD のファイル名}` はバッチファイルの実際の名前。例 `CHD-CR-2026-970-UR-001.md §3.2 [repo-a]`。cross/CHD の項目は `CHD-{CR}-cross.md §X [cross]`） Merge per-repo and cross items into one list.
Do not propose 追加UR/追加SR/追加SP for an ID in `REMAINING_DROPPED_IDS` (it was deleted from the CRS; a human re-adds it with `/xddp-revise {CR} req` if needed).

If the list is non-empty:
**Agent tool** `subagent_type=xddp-spec-writer-agent`:
```
CR_NUMBER: {CR}
MODE: update-design
CRS_FILE: {CR_PATH}/03_change-requirements/CRS-{CR}.md
DESIGN_FEEDBACK: (the composed list from above)
TODAY: {TODAY}
AUTHOR_NOTE: 設計フィードバックを反映。SP・影響範囲更新。
```

Whether or not the spec-writer ran:
Read `~/.claude/skills/xddp-common/procedures/propagate-crs-changes.md`, apply "## Propagate CRS Changes" with:
  CR: {CR}, CR_PATH: {CR_PATH}, TODAY: {TODAY}, REPOS_KEYS: {REPOS_KEYS}, IS_MULTI: {IS_MULTI}, REPOS_MAP: {REPOS_MAP},
  WORKSPACE_ROOT: {WORKSPACE_ROOT}, XDDP_DIR: {XDDP_DIR}, DOCS_DIR: {DOCS_DIR},
  VCS_TYPE: {VCS_TYPE}, VCS_BASE_BRANCH: {VCS_BASE_BRANCH}, VCS_AUTO_BRANCH: {VCS_AUTO_BRANCH}, VCS_BRANCH_PREFIX: {VCS_BRANCH_PREFIX},
  STEP_NUM: 6b, CAN_DEFER: true, ASK_DEFERRED: false, INCLUDE_ADDITIONS: true
  ADDITION_HINTS: {spec-writer の報告の「追加した要素」の SP ごとの根拠 `{CHD のファイル名} §X [{repo}]` から作った SP-ID → [{repo, file, section}]（cross の根拠は入れない。spec-writer を呼ばなかったとき・根拠が無いときは空）}
  SP_ORIGINS: {spec-writer の報告の「書き換えた要素」と「追加した要素」のうち SP の ID → 根拠（書かれたまま）。spec-writer を呼ばなかったとき・根拠が無いときは空}
→ let `PROPAGATION_NOTE`.

## Step C': Generate Traceability Matrix (TM)

単位 `tm`（記録は `--step 6a`）。`done` なら、この Step をすべて飛ばす。始めるときに `begin` し、終わったら `done` にする（途中で止まっていたら、先頭から作り直す）。

（注: このステップでは step 6b の詳細ステップのみ更新する。step 6b の状態完了マークは Step E で行う。）

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 6b, STATE: 🔄 進行中, DETAIL_STEP: `Step C': TM生成中`

For each `{repo}` in `AFFECTED_REPOS`:
  Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Discover CHD Files" with:
    CR_PATH: {CR_PATH}, REPO_NAME: {repo}, CR: {CR}
  → let `CHD_CONTENT_FILES`.
  For each file in `CHD_CONTENT_FILES`: Read Section 4 (SP→変更ファイル→変更シンボル。1行1識別子). 全ファイルを横断して集約する
  （Step A2 のカバレッジ集約ロジックと同じ走査を再利用する）。
Read `{CR_PATH}/03_change-requirements/CRS-{CR}.md` Section 2 (USDM: UR→SR→SP 階層).

**Section 1: SP→実装ファイル 対応表 の構築**

For each SP in CRS (order: UR→SR→SP):
  Identify parent SR and grandparent UR IDs.
  Search CHD Section 4 for rows where 仕様ID = this SP ID. (Group matched CHD Section 4 rows by (SP, repo, 変更ファイル); one TM row per group, 変更シンボル = その group の変更シンボルをカンマ区切りで連結.)
  If multiple repos have CHD entries for the same SP, create one row per (SP, repo, ファイル) combination.
  テストケース列 → `-`（工程10c で更新。`/xddp-10-test-run` の Step C）

If a SP in CRS has no corresponding CHD Section 4 entry:
  Create a row with 変更ファイル = `-`、変更シンボル = `-`、テストケース = `-`.

**Section 2: SP間修正ファイル衝突チェック（CR内）の構築**

Group TM Section 1 rows by (リポジトリ, 変更ファイル). 違う repo の同じ名前のファイルは、別のファイルとして扱う。
ファイルパス列は、リポジトリが2つ以上なら `{repo}: {ファイル}`、1つなら `{ファイル}` と書く。
For each group:
  If modified by ≥2 different SPs:
    Record: ファイルパス, 修正SP一覧（カンマ区切り）, 衝突リスク → ⚠️ 要確認, 備考（空欄）.
  Else: skip.
If no overlaps found → テーブルに1行追加:
  `| （なし） | 衝突なし（全SPが異なるファイルを修正） | — | — |`
  （テンプレートの Section 2 の注記 `※ 衝突なしの場合: 「衝突なし（全SPが異なるファイルを修正）」と記載する` と対応する）

**Section 3: SR完了確認の構築**

For each SR in CRS (order: UR→SR):
  Count SPs under this SR.
  Check TM Section 1: how many of those SPs have 変更ファイル ≠ `-`.
  実装ファイル有無: ✅ あり（1件以上）/ ⬜ なし（0件）.
  状態: ✅ 実装済み（全SP有り）/ ⚠️ 未実装（1件以上 ⬜）.

**TM-{CR}.md を書き出す**

Write `{CR_PATH}/03_change-requirements/TM-{CR}.md` using the template
`~/.claude/skills/xddp-06-design/templates/06_tm-template.md`.

**CRS TM Section 3.1 の「設計」「実装」列を更新する**

Read `{CR_PATH}/03_change-requirements/CRS-{CR}.md`.
For each row in CRS Section 3.1 TM（仕様ID 列が SP ID の行）:
  設計列: ✅（CHD Section 4 に対応エントリがある場合）/ ⬜（ない場合）
  実装列: ✅（TM Section 1 でその SP に 変更ファイル ≠ `-` が1件以上ある場合）/ ⬜（ない場合）
Update CRS in-place. Increment version by 0.1, add 変更履歴 entry: `TM生成に伴い Section 3.1 の設計・実装列を更新`（`BEGUN_UNITS` に `tm` があり、変更履歴に同じ日のこの行が既にあれば、行を足さず、版数も上げない）.

**progress.md の 成果物 列を更新**

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 6b, STATE: 🔄 進行中, DETAIL_STEP: `Step C': TM生成中`,
  ARTIFACT_LINK: `[TM-{CR}.md](03_change-requirements/TM-{CR}.md)`

**警告の出力**

If any SP has no CHD Section 4 entry (変更ファイル = `-`):
  Warn user:
  > ⚠️ 以下のSPはCHDに対応する設計エントリが見つかりませんでした。CHD Section 4 を確認してください:
  > {SP ID 一覧}

If any SP間衝突 found (Section 2 に ⚠️ 要確認 行が1件以上):
  Warn user:
  > ⚠️ 同一ファイルを複数のSPが修正しています。TM Section 2 を確認し、修正箇所の競合がないか確認してください。
  > `{CR_PATH}/03_change-requirements/TM-{CR}.md`

If any SR has 状態 = ⚠️ 未実装（Section 3）:
  Warn user:
  > ⚠️ 実装ファイルが未確認のSRがあります。TM Section 3 を確認してください。

Tell the user:
> ✅ TM（トレーサビリティマトリクス）を生成しました。
> - TM: `{CR_PATH}/03_change-requirements/TM-{CR}.md`
> - CRS TM Section 3.1 の設計・実装列を更新しました。

## Step D: Regenerate CRS Excel (UR-016)

必ず行う（Step C で CRS が変わらなくても、Step C' が CRS Section 3.1 を書き換えて版を上げるため）.

Read `~/.claude/skills/xddp-common/procedures/regenerate-crs-excel.md`, apply "## Regenerate CRS Excel" with:
  CR_PATH: {CR_PATH}
  CR: {CR}

## Step E: Update progress.md

工程6a を最後に ✅ にする（工程6a の更新で再開の記録が消えるため、間で止まっても続きから完了できる）。
先に `xddp_resume.py status`（`--step 6a`）の `notes` から `cochange:`・`regression:`・`crs-feedback` の値を読んでおく（Step F の報告に使う）。
Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 6b, STATE: ✅ 完了, DETAIL_STEP: `-`
Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 6a, STATE: ✅ 完了, DETAIL_STEP: `-`,
  ARTIFACT_LINK: `[06_design/](06_design/)`,
  NEXT_COMMAND: `/xddp-07-code {CR}`

## Step F: Report in Japanese

次の値は Step E で読んだものを使う（値が無ければ、この実行で得た値）。
報告には `COCHANGE_NOTE`（Step A2.5。一緒に直す候補の件数・⚠️ の行）と `REGRESSION_NOTE`（Step A3）を含める。
`PROPAGATION_NOTE_BEFORE`・`PROPAGATION_NOTE`（Step C）が空でなければ、そのまま示す。
Step C の spec-writer の報告の「削除した要素」（消した ID・タイトル・理由、付記C に残った ID、子の無くなった SR・UR）を、なしでなければそのまま示す。
Step C の spec-writer の報告の「追加した要素」を、なしでなければそのまま示す。
Step C の spec-writer の報告の「書き換えた要素」を、なしでなければそのまま示す（書き換えた SP の下流の場所は共通プロシージャ「## Propagate CRS Changes」が示す）。
