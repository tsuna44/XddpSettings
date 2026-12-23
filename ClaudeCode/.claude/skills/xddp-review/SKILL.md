---
name: xddp-review
description: XDDP AIレビュー単体実行: 人が直接編集した成果物に対してAIレビューを実施する。「AIレビューして」「レビューして」などで起動する。
argument-hint: "[CR番号] rca|analysis|req|specout|arch|design|test|spec [対象ファイル]"
---

You are executing **XDDP Review — Standalone AI Review**.

> This review is the checkpoint before an artifact advances. Honest, thorough critique here prevents failures in every downstream step. Do not let familiarity or politeness dilute the quality of this review.

**Arguments:** $ARGUMENTS = [CR_NUMBER] (optional) DOCUMENT_TYPE [TARGET_FILE]
- CR_NUMBER: e.g. `CR-2026-001` (optional; auto-detected from XDDP_DIR if omitted)
- DOCUMENT_TYPE: `rca` | `analysis` | `req` | `specout` | `arch` | `design` | `test` | `spec` | (file path)
- 対象ファイル（`spec` のみ・省略可）: latest-specs 配下のレビュー対象ファイルパス

---

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## CR Resolution" with $ARGUMENTS → let `CR`, `REST_ARGS`.
Let `DOCUMENT_TYPE` = first token of `REST_ARGS`.

(xddp.config.md lookup done in xddp-common/SKILL.md; reuse WORKSPACE_ROOT, XDDP_DIR, REPOS_KEYS, IS_MULTI.)
Let `CR_PATH` = `{WORKSPACE_ROOT}/{XDDP_DIR}/{CR}`.

## 1. Resolve document mapping

| DOCUMENT_TYPE | DOCUMENT_TYPE (reviewer) | TARGET_FILE | REFERENCE_FILES | OUTPUT_FILE |
|---|---|---|---|---|
| `rca` | `RCA` | 「## 1f. rca の解決」の `REPORT_FILE` | 「## 1f」の `REVIEW_REFERENCE_FILES` | `{CR_PATH}/01_requirements/req-assist/review/rca-review-manual.md` |
| `analysis` | `ANA` | `{CR_PATH}/02_analysis/ANA-{CR}.md` | `{CR_PATH}/01_requirements/` (直下の .md) | `{CR_PATH}/02_analysis/review/02_analysis-review.md` |
| `req` | `CRS` | `{CR_PATH}/03_change-requirements/CRS-{CR}.md` | `{CR_PATH}/01_requirements/` (直下の .md), `{CR_PATH}/02_analysis/ANA-{CR}.md` | `{CR_PATH}/03_change-requirements/review/03_change-requirements-review.md` |
| `specout` | `SPO` | `{repo}` が `"cross"` の場合: `{CR_PATH}/04_specout/cross/SPO-{CR}-cross.md`。それ以外: `{CR_PATH}/04_specout/{repo}/SPO-{CR}.md`（`{repo}` 未指定時: IS_MULTI ならユーザーに確認〔cross も選択肢に含める〕、単一リポジトリなら REPOS_KEYS[0]。NOT IS_MULTI で `{repo}` が `"cross"` の場合はエラー「シングルリポジトリ構成には cross 成果物は存在しません」で停止） | `{repo}` が `"cross"` の場合: `{CR_PATH}/01_requirements/` (直下の .md), `{CR_PATH}/03_change-requirements/CRS-{CR}.md`, for each `{r}` in REPOS_KEYS: `{CR_PATH}/04_specout/{r}/SPO-{CR}.md` (if exists)。それ以外: `{CR_PATH}/01_requirements/` (直下の .md), `{CR_PATH}/03_change-requirements/CRS-{CR}.md`, `{CR_PATH}/04_specout/{repo}/modules/` (all *-spo.md), `{CR_PATH}/04_specout/cross/` (直下の .md, if exists) | `{repo}` が `"cross"` の場合: `{CR_PATH}/04_specout/cross/review/04_specout-cross-review.md`。それ以外: `{CR_PATH}/04_specout/{repo}/review/04_specout-review.md` |
| `arch` | `DSN` | `{repo}` が `"cross"` の場合: `{CR_PATH}/05_architecture/cross/DSN-{CR}-cross.md`（比較案を持たない単一ファイルのため comparison.md/approach-*.md の判定は行わない）。それ以外: まず「## 1e. arch のリビジョンの解決」を行う。`LATEST_DSN_FILE` が空でなければ、TARGET_FILE・REFERENCE_FILES・OUTPUT_FILE は「## 1e」のとおりにし、この行の残りは使わない。空なら TARGET_FILE の決定: `{CR_PATH}/05_architecture/{repo}/DSN-{CR}-comparison.md` が存在する場合（2案以上）: これを TARGET_FILE とする。存在しない場合（1案）: `{CR_PATH}/05_architecture/{repo}/DSN-{CR}-approach-A.md` を TARGET_FILE とする。（`{repo}` が未指定の場合: IS_MULTI ならユーザーに確認〔cross も選択肢に含める〕、単一リポジトリなら REPOS_KEYS[0]。NOT IS_MULTI で `{repo}` が `"cross"` の場合はエラー「シングルリポジトリ構成には cross 成果物は存在しません」で停止） | `{repo}` が `"cross"` の場合: `{CR_PATH}/03_change-requirements/CRS-{CR}.md`, `{CR_PATH}/04_specout/cross/SPO-{CR}-cross.md` (if exists), `REQ_REVIEW_FILES`（「## 1g. arch の REQ の参照」）, for each `{r}` in REPOS_KEYS: `{CR_PATH}/05_architecture/{r}/DSN-{CR}-comparison.md`（exists かつ 2案以上の場合）, `{CR_PATH}/05_architecture/{r}/DSN-{CR}-approach-A.md`（exists の場合）, `{CR_PATH}/05_architecture/{r}/DSN-{CR}-approach-B.md`（exists の場合）, `{CR_PATH}/05_architecture/{r}/DSN-{CR}-approach-C.md`（exists の場合）。それ以外: `{CR_PATH}/03_change-requirements/CRS-{CR}.md`, `{CR_PATH}/04_specout/{repo}/SPO-{CR}.md`, `REQ_REVIEW_FILES`（「## 1g」）, `{CR_PATH}/05_architecture/{repo}/DSN-{CR}-approach-A.md` （comparison.md が TARGET の場合）, `{CR_PATH}/05_architecture/{repo}/DSN-{CR}-approach-B.md` （exists の場合）, `{CR_PATH}/05_architecture/{repo}/DSN-{CR}-approach-C.md` （exists の場合） | `{repo}` が `"cross"` の場合: `{CR_PATH}/05_architecture/cross/review/05_architecture-cross-review.md`。それ以外: `{CR_PATH}/05_architecture/{repo}/review/05_architecture-review.md` |
| `design` | `CHD` | 単一バッチファイル（「## 1b. design TARGET_FILE の解決」参照） | `{repo}` が `"cross"` の場合: `{CR_PATH}/03_change-requirements/CRS-{CR}.md`, `{CR_PATH}/04_specout/cross/SPO-{CR}-cross.md` (if exists), `{CR_PATH}/05_architecture/cross/DSN-{CR}-cross.md` (if exists), for each `{r}` in REPOS_KEYS: `{CR_PATH}/06_design/{r}/CHD-{CR}.md` (if exists)。それ以外: `{CR_PATH}/03_change-requirements/CRS-{CR}.md`, `{CR_PATH}/04_specout/{repo}/SPO-{CR}.md` | `{repo}` が `"cross"` の場合: `{CR_PATH}/06_design/cross/review/06_design-cross-review.md`（cross CHD は単一ファイルのため UR-ID/バッチ番号は付与しない）。それ以外: `{CR_PATH}/06_design/{repo}/review/06_design-review-{UR-ID}[-{N}].md` |
| `test` | `TSP` | `{repo}` が `"cross"` の場合: `{CR_PATH}/09_test-spec/cross/TSP-{CR}-cross.md`。それ以外: `{CR_PATH}/09_test-spec/{repo}/TSP-{CR}.md`（`{repo}` 未指定時: IS_MULTI ならユーザーに確認〔cross も選択肢に含める〕、単一リポジトリなら REPOS_KEYS[0]。NOT IS_MULTI で `{repo}` が `"cross"` の場合はエラー「シングルリポジトリ構成には cross 成果物は存在しません」で停止） | `{repo}` が `"cross"` の場合: `{CR_PATH}/06_design/cross/CHD-{CR}-cross.md` (if exists), `{CR_PATH}/03_change-requirements/CRS-{CR}.md`, `{CR_PATH}/04_specout/cross/SPO-{CR}-cross.md` (if exists), `{CR_PATH}/01_requirements/REQ-{CR}.md` (if exists)。それ以外: `{CR_PATH}/06_design/{repo}/` の CHD内容ファイル全件（「## 1c. test REFERENCE_FILES の解決」参照）, `{CR_PATH}/03_change-requirements/CRS-{CR}.md`, `{CR_PATH}/04_specout/{repo}/SPO-{CR}.md`, `{CR_PATH}/01_requirements/REQ-{CR}.md` (if exists) | `{repo}` が `"cross"` の場合: `{CR_PATH}/09_test-spec/cross/review/09_test-spec-cross-review.md`。それ以外: `{CR_PATH}/09_test-spec/{repo}/review/09_test-spec-review.md` |
| `spec` | `SPEC` | latest-specs 配下の単一ファイル（「## 1d. spec TARGET_FILE の解決」参照） | `{CR_PATH}/03_change-requirements/CRS-{CR}.md`, 全 repo の CHD内容ファイル, 対象の材料の SPO（「## 1d」参照） | `{CR_PATH}/review/11_specs-manual-review/{TARGET_REL}`（TARGET_FILE のパスをそのままミラーするため一意。「## 1d」参照） |
| other | treat DOCUMENT_TYPE as file path | — | — | `{CR_PATH}/review/manual-review.md` |

If DOCUMENT_TYPE is omitted: ask the user which document to review.

## 1b. design TARGET_FILE の解決

CHDは現在インデックス＋UR別内容ファイルに分割されている。`design` の単体AIレビューは元々1ファイル単位の
ため、複数ファイル一括レビューには拡張しない。

1. `{repo}` が未指定の場合: IS_MULTI ならユーザーに確認〔cross も選択肢に含める〕、単一リポジトリなら
   REPOS_KEYS[0]。NOT IS_MULTI で `{repo}` が `"cross"` の場合はエラー「シングルリポジトリ構成には
   cross 成果物は存在しません」で停止。
2. Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Discover CHD Files" with:
   CR_PATH: {CR_PATH}, REPO_NAME: {repo}, CR: {CR}
   → let `CHD_CONTENT_FILES`.
3. `CHD_CONTENT_FILES` が複数件の場合: 候補一覧（UR ID・バッチ番号）をユーザーに提示し、
   レビュー対象とする単一ファイルを選ばせる。1件のみの場合はそのまま使用する。
4. 選択されたファイルを `TARGET_FILE` とする。

**明示する限界:** 単一バッチファイルのみを対象とする単体AIレビューでは、選んだファイルが属するUR
（SP範囲）が、CRS全体や他バッチとの間でどう整合するか（バッチ間の重複・矛盾・参照漏れ等）はレビュー対象外。
バッチ間整合性は `/xddp-06-design` の Step A2（カバレッジ自動検証）と工程6b TM生成の衝突チェックでのみ
機械的に検証される。複数バッチに渡る設計意図の整合性確認は人レビューの責務として残る。

## 1c. test REFERENCE_FILES の解決

`test` 行では CHD は TARGET_FILE（`TSP-{CR}.md`）ではなく REFERENCE_FILES として現れる。
「ユーザーに単一ファイルを選ばせる」処理（1b.）は適用しない（選ぶべきTARGET_FILEが存在しないため）。

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Discover CHD Files" with:
  CR_PATH: {CR_PATH}, REPO_NAME: {repo}, CR: {CR}
→ let `CHD_CONTENT_FILES`.
REFERENCE_FILES に `CHD_CONTENT_FILES` の全件を展開する（TSPレビューがCRS全体のSP網羅性を確認するために
CHD全体への参照が必要なため。1ファイルに絞ると退化する）。

## 1d. spec TARGET_FILE の解決

`spec` は latest-specs/ 配下の最新仕様書（人が直接編集したもの）を単体レビューする用途
（`/xddp-11-specs` Step GATE からの案内経路）。単一ファイル単位でレビューする。

1. Let `TARGET_ARG` = `REST_ARGS` の2番目のトークン（DOCUMENT_TYPE の次。省略可。`REST_ARGS`
   は空白区切りでトークン化されるため、スペースを含むファイルパスは指定できない。本ツールの
   リポジトリ・モジュール命名規約は kebab-case のため実運用上の制約はない）。
2. `TARGET_ARG` が指定されている場合: ワークスペース相対パスとして解決する。存在しなければ
   `{XDDP_DIR}/latest-specs/{TARGET_ARG}` としても解決を試みる。いずれも存在しなければ
   エラーを報告して停止する。解決できたパスを `TARGET_FILE` とする。
3. 省略された場合: 「レビュー対象の latest-specs 配下ファイルパスを指定してください」と
   ユーザーに確認し、回答を手順2と同様に解決する。
4. REFERENCE_FILES の解決: `{CR_PATH}/03_change-requirements/CRS-{CR}.md` に加え、
   For each `{repo}` in `REPOS_KEYS`: Read `~/.claude/skills/xddp-common/SKILL.md`, apply
   "## Discover CHD Files" with CR_PATH: {CR_PATH}, REPO_NAME: {repo}, CR: {CR}
   → 全 repo の `CHD_CONTENT_FILES` を連結して REFERENCE_FILES に追加する。
   Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Resolve HAS_CROSS" with
   IS_MULTI: {IS_MULTI}, ARTIFACT_PATH: {CR_PATH}/06_design/cross/CHD-{CR}-cross.md → let `HAS_CROSS`。
   `HAS_CROSS` が true の場合、`{CR_PATH}/06_design/cross/CHD-{CR}-cross.md` も REFERENCE_FILES に
   追加する（`"cross"` は `REPOS_KEYS` に含まれない予約名のため上記ループでは拾われない。
   `Discover CHD Files` を `REPO_NAME: "cross"` で呼ぶ方式は採用しない — 同プロシージャの cross 分岐
   〔`xddp-common/SKILL.md`「## Discover CHD Files」手順1〕は存在チェックを行わず即座にパスを返すため、
   CHD cross 未生成時に不正なパスを返してしまう。代わりに共通プロシージャ「## Resolve HAS_CROSS」を
   使うことで、`xddp-10-test-run`・`xddp-07-code`・`xddp-09-test`・`xddp-08-verify` 等が cross 存在判定に
   採用している既存パターンと一致させ、判定ロジックのインライン複製を避ける）。
   （`xddp-review` は `xddp-11-specs` の `AFFECTED_REPOS`〔specout 済み repo に限定〕を算出する
   ロジックを持たないため、意図的に `REPOS_KEYS`〔設定済み全 repo。`AFFECTED_REPOS` を包含する
   安全側の上位集合〕にフォールバックする。SPEC レビューは SPO/CHD とのトレーサビリティ確認を
   含むため CHD 全体への参照が必要であり、`AFFECTED_REPOS` より広く取ることで参照漏れを防ぐ。
   cross CHD を明示的に含めるのは、`cross/interfaces/**` の spec レビューでクロスインタフェース
   整合性チェック〔affected-repos と CHD cross の一致確認〕を行うために必須のため）。
   さらに、`TARGET_FILE` の latest-specs 内の位置に応じて SPO を REFERENCE_FILES に追加する（工程11 Step REV と同じ規則）:
   - `latest-specs/{repo}/{spec_dir}/…`（モジュール仕様）: Run via Bash（工程11 と同じ位置に同じ入力から資料を作り直す）:
     `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-11-specs/scripts/spec_version_delta.py sources --spo-dir {CR_PATH}/04_specout/{repo} --cr {CR} --latest-specs {XDDP_DIR}/latest-specs/{repo} --docs-specs {DOCS}/{repo}/specs --repo {repo} --out-dir {CR_PATH}/04_specout/{repo}/work/spec-sources --out {CR_PATH}/04_specout/{repo}/work/spec-sources.json`
     出力 JSON の `modules` のうち `spec_dir` が `{spec_dir}` の要素の `source_files` を追加する
     （終了コードが0以外・該当なしなら追加せず、その旨をレビュー結果の報告で示す）。
   - `latest-specs/{repo}/overview/…`: `{CR_PATH}/04_specout/{repo}/SPO-{CR}.md`
   - `latest-specs/cross/…`: `{CR_PATH}/04_specout/cross/SPO-{CR}-cross.md`
   - `latest-specs/system/…`: `REPOS_KEYS` の各 repo の `{CR_PATH}/04_specout/{repo}/SPO-{CR}.md`（存在するもの）
5. OUTPUT_FILE の解決: 解決済みの `TARGET_FILE` から `{XDDP_DIR}/latest-specs/` プレフィックス
   （存在する場合）を除去した残りの相対パスを `TARGET_REL` とする（存在しない場合はワークスペース
   ルートからの相対パスをそのまま `TARGET_REL` とする）。`OUTPUT_FILE` =
   `{CR_PATH}/review/11_specs-manual-review/{TARGET_REL}` とする（ディレクトリ区切り `/` を
   そのまま維持し、1本のファイル名へ平坦化するためのハイフン置換等は行わない）。
   `TARGET_REL` は実在するファイルパスそのものであり一意性が保証されているため、パス区切りと
   セグメント内ハイフンを区別できない置換方式（例: `/`→`-`）と異なり、異なる (repo, module) の
   組が同一の OUTPUT_FILE に収束することが構造的に発生しない（レビュー指摘#7(a) 対応）。
   「## 2.5. Ensure output directory exists」の `mkdir -p` はネストしたディレクトリも作成するため、
   本ステップのために追加の手当ては不要。

## 1e. arch のリビジョンの解決

`arch` で `{repo}` が `"cross"` でないときに行う。

1. Read `~/.claude/skills/xddp-common/procedures/resolve-latest-dsn.md`, apply "## Resolve Latest DSN" with:
   CR_PATH: {CR_PATH}, REPO_NAME: {repo}, CR: {CR}
   → let `LATEST_REV_NUM`, `LATEST_DSN_FILE`.
2. `LATEST_DSN_FILE` が空なら、「## 1. Resolve document mapping」の表の `arch` の行のとおりにする。
3. 空でなければ（`/xddp-sync-design` がコードから作り直した最新の DSN がある）:
   - TARGET_FILE: `{LATEST_DSN_FILE}`
   - REFERENCE_FILES: 1つ前の DSN（`LATEST_REV_NUM` が 2 以上なら `{CR_PATH}/05_architecture/{repo}/DSN-{CR}-rev{LATEST_REV_NUM - 1}.md`、1 なら `{CR_PATH}/05_architecture/{repo}/DSN-{CR}.md`）、`{CR_PATH}/03_change-requirements/CRS-{CR}.md`、`REQ_REVIEW_FILES`（「## 1g」）
   - OUTPUT_FILE: `{CR_PATH}/05_architecture/{repo}/review/05_architecture-rev{LATEST_REV_NUM}-review.md`
     （`/xddp-sync-design` がそのリビジョンに書いたレビュー結果を上書きする。工程5 の `review/05_architecture-review.md` は上書きしない）

## 1g. arch の REQ の参照

`arch` のとき（cross を含む）、REFERENCE_FILES を決める前に行う。
Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-01-req-assist/scripts/xddp_req_assist.py req-section --req-file {CR_PATH}/01_requirements/REQ-{CR}.md --section "6. 制約条件"`
→ `empty` が false なら `REQ_REVIEW_FILES` = [`{CR_PATH}/01_requirements/REQ-{CR}.md`]、それ以外は []。`warnings` は各行を ⚠️ で示して続ける。
スクリプトが見つからない・終了コードが 0 でないときは「⚠️ REQ の制約条件を読めませんでした（{stderr の要点}）。制約条件なしで続けます」
と示し、`REQ_REVIEW_FILES` を [] にして続ける。

## 1f. rca の解決

`rca` のときに行う。
Let `RA` = `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-01-req-assist/scripts/xddp_req_assist.py`.

1. Run via Bash: `{RA} info --workspace-root {WORKSPACE_ROOT} --cr-path {CR_PATH}`（出力は JSON）。
   - スクリプトが見つからない: `setup.sh` の実行を案内して停止する。
   - 終了コード 1: 出力の `errors` を表示して停止する。
   - `KIND` が null: 「この CR には調査報告がありません」と伝えて停止する。
   - `WARNINGS` が空でなければ、各行を ⚠️ で表示して続ける。
2. `TARGET_FILE` = 出力の `REPORT_FILE`。`DOCUMENT_TYPE (reviewer)` = 出力の `DOCUMENT_TYPE`。
3. `REVIEW_REFERENCE_FILES` = [`INPUT_FILE`, `REFERENCE_DOCS_READABLE` の各パス, `FLOW_FILE`（あれば）, `HISTORY_FILE`（あれば）,
   `DETAIL_FILES` の各パス, `TRIAL_FILES` の各パス]（`REFERENCE_DOCS_LARGE` は渡さない）。これを REFERENCE_FILES とする。
4. Run via Bash: `{RA} state --workspace-root {WORKSPACE_ROOT} --cr-path {CR_PATH}` → let `RCA_STATE` = 出力の `state`
   （失敗したら空）。

## 1a. Resolve NEXT_DOCUMENT_TYPE

| DOCUMENT_TYPE (reviewer) | NEXT_DOCUMENT_TYPE |
|---|---|
| `ANA` | `CRS` |
| `CRS` | `SPO` |
| `SPO` | `DSN` |
| `DSN` | `CHD` |
| `CHD` | `TSP` |
| `TSP` | （なし） |
| `RCA` | `RCA_STATE`（「## 1f」）が `S5`・`S6`・`RQ` のときだけ `REQ`。それ以外（途中の報告）と `RCA_STATE` が空のときは（なし） |
| `SPEC` | （なし） |
| `PLAN` | （なし） |
| `other`（ファイルパス直指定） | （なし） |

Set `NEXT_DOC` = the mapped value above. If "（なし）", set `NEXT_DOC` = empty string.

## 2. Verify target file exists

Check that TARGET_FILE exists. If not found, tell the user and stop.

## 2.5. Ensure output directory exists

Run `mkdir -p {parent directory of OUTPUT_FILE}` using Bash to create the review output directory if it does not exist.

## 3. Run AI review

Read `~/.claude/skills/xddp-common/procedures/invoke-reviewer.md`, apply "## Invoke Reviewer" with:
  DOCUMENT_TYPE: {resolved type}, TARGET_FILE: {resolved target}, REFERENCE_FILES: {resolved references},
  REVIEW_ROUND: 1, OUTPUT_FILE: {resolved output},
  （DOCUMENT_TYPE が SPO の場合のみ）CROSS_GATE: warn,
  （NEXT_DOC が空でない場合のみ）NEXT_DOCUMENT_TYPE: {NEXT_DOC}

## 4. Report in Japanese

Read OUTPUT_FILE and show the user:
- 総合判定（✅ 合格 / 🔁 要修正）
- 指摘件数（重大 / 軽微 / 提案）
- レビュー結果ファイルのパス

If 🔴 or 🟡 issues exist, suggest:
> 修正後に再度レビューする場合は `/xddp-review {CR} {DOCUMENT_TYPE}`（`DOCUMENT_TYPE` が `spec` の場合は
> `/xddp-review {CR} spec {TARGET_FILE}`）を実行してください。
`DOCUMENT_TYPE` が `spec`・`rca` 以外の場合:
> 指摘を反映する場合は `/xddp-revise {CR} {DOCUMENT_TYPE}` を使用してください。
`DOCUMENT_TYPE` が `rca` の場合:
> `rca` は `/xddp-revise` の対象外です（報告は人の発言と判断を含むため）。指摘を直すには、`/xddp-01-req-assist {CR}` を
> 再実行して会話で頼むか、`{TARGET_FILE}` を直接編集してください。
`DOCUMENT_TYPE` が `spec` の場合:
> `spec` は `/xddp-revise` の対象外です。上記の指摘内容を確認し、`{TARGET_FILE}` を直接編集してください。
