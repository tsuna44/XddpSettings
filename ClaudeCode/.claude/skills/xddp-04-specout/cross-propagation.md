# xddp-04-specout クロスリポジトリ伝播

> `xddp-04-specout/SKILL.md` の「## Step A-cross-propagate」「### クロスリポジトリ伝播の調査の再開」「## Step 0.57」が読む手順。他のスキルから参照しない。
> - 「Step …」は `SKILL.md` の手順を指す。
> - 「本ステップ」は `SKILL.md`「## Step A-cross-propagate」を指す。「本ステップ全体をスキップし」「Step A2 へ進む」は、残りを行わずに `SKILL.md` の「## Step A2」へ進むことを指す。
> - `TARGETS_FILE` は `{CR_PATH}/04_specout/cross/work/cross-propagation-targets.json`。
> - 「上記」「下記」は、このファイルの中を指す。

## Propagation Log

**伝播の記録:**
Let `LOG_FILE` = `{CR_PATH}/04_specout/cross/work/cross-propagation-log.json`（存在しない場合は空配列 `[]` として扱う。`LOG_FILE` は
本ステップと Step A の「### クロスリポジトリ伝播の調査の再開」と `specout_bfs.py run-remove` だけが書き込む永続履歴であり、
要素の追加と `status`・`run` の更新のみを行い、要素を削除しない。「書き戻す」ときは、読み取った JSON 配列全体に追加・更新を反映した
配列でファイル全体を上書きする）。
各要素は `{"repo", "symbol", "providing_repo", "status", "run"}`。`repo` は消費リポジトリ、`run` は `running`・`propagated` の組の調査の名前。
`status` は次のいずれか: `deferred`＝未投入（消費 repo の初回の調査が `complete` でなかったため見送った、または投入前に停止した）／
`running`＝消費 repo に調査を作った（完了・採用の前）／`propagated`＝調査が完了し採用された／`chain-excluded`＝連鎖ガードで除外し
人へ通知済み／`no-ripple`＝消費 repo が初回の調査を作らないと決めた repo のため見送った〔再試行しない〕。

**照合**（冪等性ガードの前と、Step A の「### クロスリポジトリ伝播の調査の再開」の前に行う）: `status` = `running` の組のうち、
`run` が消費 repo の `specout_bfs.py run-list --repo-dir {CR_PATH}/04_specout/{repo}` の `runs` に無い、または `state` が `missing` のものを
`deferred` に戻して `run` を消し、書き戻す（人が調査を取り除いた・ディレクトリが失われた場合に、その伝播が二度と実行されなくなるのを防ぐ）。

## Cross-repo Propagation

Read `TARGETS_FILE`（JSON配列。各要素 `{"symbol", "providing_repo", "consuming_repo"}`）。
以下のいずれかに該当する要素は無視し、人へ警告する（「⚠️ cross-propagation-targets.json に不正な
エントリがあります: {entry}」）:
- `consuming_repo` が `AFFECTED_REPOS` に含まれない
- `consuming_repo` と `providing_repo` が同一

「## Propagation Log」の記録の定義に従い、「**照合**」を行う。

**冪等性ガード:**
有効な要素のうち、`(consuming_repo, symbol, providing_repo)` の組が `LOG_FILE` に `status` = `propagated`・`chain-excluded`・`no-ripple`・
`running` のいずれかで記録済みのものを除外する（`deferred` の組は除外せず、再試行の対象とする。`running` は Step A の再開が完了させる）。

**連鎖ガード（CR 単位の1ラウンド制限）:**
Let `PROPAGATED_CONSUMERS` = `LOG_FILE` のうち `status` = `propagated`・`running` の要素の `repo` の集合（過去の実行で追加探索の対象に
なった消費リポジトリ）。冪等性ガード通過後の要素のうち、`providing_repo` が `PROPAGATED_CONSUMERS` に含まれ、かつ同じ組が `LOG_FILE` に
`status` = `deferred` で記録されていないものは、追加探索の結果として新たに識別された連鎖（B→C）の候補とみなして除外する（`deferred` の
組は、提供元が伝播対象になる前の実行で既に識別されていた正当な1段目であるため除外しない）。
除外した要素は `{"repo": consuming_repo, "symbol", "providing_repo", "status": "chain-excluded"}` として `LOG_FILE` へ追加して書き戻し
（次回以降は冪等性ガードで除外され、同じ通知を繰り返さない）、除外した要素が1件以上ある場合、人へ通知する:
> ℹ️ 以下の共有インタフェースは、過去に追加探索を実施したリポジトリが提供元のため、連鎖的な追跡を
> 行わない設計により自動の追加探索対象から除外しました:
> {除外要素ごとに "- {symbol}（{providing_repo} → {consuming_repo}）"}
> 追跡が必要な場合は `/xddp-investigate {CR} ripple --adopt --repo {consuming_repo} {symbol}` を人が実行してください。

残った要素を `consuming_repo` と `providing_repo` でグルーピングし、組ごとに `symbol` を重複排除する。
Let `PROPAGATION_MAP` = `{repo: {providing_repo: [symbol, ...]}, ...}`（symbol リストが空の組は除去する）。
`PROPAGATION_MAP` が空の場合: 本ステップ全体をスキップし、progress.md の DETAIL_STEP に
「Step A-cross-propagate: 新規対象なし」を記録して Step A2 へ進む。

**事前登録:** 下記ループへ入る**前に**、`PROPAGATION_MAP` に残った各組を
`{"repo": consuming_repo, "symbol", "providing_repo", "status": "deferred"}` として `LOG_FILE` へ追加して
書き戻す（同じ組が既に `deferred` で記録済みなら追加しない）。これにより、ループのどの時点で停止しても
未投入の組は `deferred` として残り、次回実行時に冪等性ガード・連鎖ガードのいずれでも除外されず再試行される。

**調査の作成:** `REPO_RUNS` = 空。For each `{repo}` in `PROPAGATION_MAP` のキー（repo 名の昇順で処理する）:
- `{CR_PATH}/04_specout/{repo}/work/no-ripple.json` がある場合: 投入せず、人へ警告する（「⚠️ {repo} は初回の波紋調査を作らないと
  決めた repo のため、クロスリポジトリ伝播（{シンボル}）を見送りました。{repo} 側の影響は下調べで読んだ範囲に限られます。
  影響を調べる場合は `/xddp-investigate {CR} ripple --adopt --repo {repo} {シンボル}` を実行してください」）。当該 repo の事前登録済みの
  `deferred` 要素の `status` を `no-ripple` に置き換えて `LOG_FILE` を書き戻し（再試行しない）、次の repo へ進む。
- Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-04-specout/scripts/specout_bfs.py run-list --repo-dir {CR_PATH}/04_specout/{repo}`
  If it errors: display stderr and stop（当該 repo 以降の組は事前登録済みの `deferred` のまま残り、次回実行時に再試行される）。
  初回の調査（`initial`）の `state` が `complete` でない場合: 当該 repo をスキップし、人へ警告する（「⚠️ {repo} の初回の波紋調査が
  complete 状態ではないため、クロスリポジトリ伝播探索をスキップしました。」）。当該 repo の各対象は `deferred` のまま残し、次回実行時に
  再試行される。
- 初回の調査が `complete` の場合、`PROPAGATION_MAP[repo]` の提供 repo ごと（昇順）に:
  1. 調査の名前 `{name}` = `cross-{providing_repo}-{n}`（`n` は、`run-list` の `runs` に無い最小の正の整数。同じ提供元から再び伝播しても
     新しい調査になる）。
  2. Write ツールで `{CR_PATH}/04_specout/{repo}/ripple/{name}/meta.json` に
     `{"approach": null, "reason": "クロスリポジトリ伝播（{providing_repo} → {repo}）", "seeds": [{シンボル…}], "entry_identity": "name-only"}`
     を書く。Run via Bash:
     `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-04-specout/scripts/specout_bfs.py run-add --repo-dir {CR_PATH}/04_specout/{repo} --run {name} --origin cross-propagation --today {TODAY} --meta-file {CR_PATH}/04_specout/{repo}/ripple/{name}/meta.json`
     If it errors: display stderr and stop（組は `deferred` のまま残る）。
  3. 当該組（`repo`・`providing_repo` と各 `symbol`）の `deferred` 要素の `status` を `running`、`run` を `{name}` にして `LOG_FILE` を書き戻す
     （途中で止まっても組は `running` で調査の名前を持つため、再実行の Step A「### クロスリポジトリ伝播の調査の再開」が同じ調査を再開し、
     同じシンボルで2つ目の調査を作らない）。
  4. `{CR_PATH}/04_specout/cross/SPO-{CR}-cross.md` の末尾（Section 12 より後）に監査用ノートを追記する（Section 2〜12 は変更しない）。
     下記の見出しがまだ無い場合のみ見出しと注記を先に追記し、続けて1行を追記する:
     ```
     ## 追加探索の実施記録（自動追記・Step A-cross-propagate）
     > 本節は Step A-cross-propagate が追記する監査記録であり、テンプレート外の節である。
     > SPO レビュー・修正の対象外とし、削除・改変しないこと。
     - {TODAY}: {repo} で追加探索を投入（調査 {name}）: {シンボル一覧（カンマ区切り）}
     ```
  5. `REPO_RUNS[repo]` に {run: {name}, origin: `cross-propagation`, symbols: {シンボル…}, meta_file: 上記のパス, entry_identity: `name-only`,
     adopt: true, adopted_by: `cross-propagation`, RERUN_COMMAND: `/xddp-04-specout {CR}`} を加える（同じ消費 repo の調査は順に回る）。

`REPO_RUNS` が空の場合は progress.md の DETAIL_STEP に「Step A-cross-propagate: 対象 repo が complete 状態ではなくすべてスキップ」を
記録して Step A2 へ進む。

**調査の実行:** Read `~/.claude/skills/xddp-common/procedures/ripple-run.md`, apply "## Ripple Run" with:
  CR: {CR}, CR_PATH: {CR_PATH}, REPO_RUNS: {REPO_RUNS}, REPOS_MAP: {REPOS_MAP}, SLICE_PY: {SLICE_PY}, PROBE_ENGINE: {PROBE_ENGINE},
  EFFECTIVE_SLICE_ENGINE: {EFFECTIVE_SLICE_ENGINE}, USE_PROBE_WARNING: {USE_PROBE_WARNING}, TODAY: {TODAY},
  設定（EXCLUDE_PATTERNS, INCLUDE_EXTENSIONS, MAX_WAVE_DEPTH: {EFFECTIVE_MAX_WAVE_DEPTH}, SPECOUT_MAX_FILES_PER_MODULE, SPECOUT_BACKEND,
  SPECOUT_BACKEND_OVERRIDES, SPECOUT_HIT_FILTER: {EFFECTIVE_HIT_FILTER}, SPECOUT_WAVE_HIT_BUDGET, SPECOUT_LLM_HIT_BUDGET,
  SPECOUT_SLICE_IGNORE_CALLS, SPECOUT_SLICE_H_AS, SPECOUT_MAX_AFFECTED_FILES, SPECOUT_CLASSIFY_CHUNK_SIZE, SPECOUT_CLASSIFY_PARALLEL, DOCS）
→ let `DONE`, `FAILED`.
`DONE` に入った調査の組の `status` を `propagated` にして `LOG_FILE` を書き戻す。調査は新しい調査として第0波から上限の波数まで調べられ、
上限に達した調査は打ち切り記録を残して `complete` になる。
`FAILED` があれば、その一覧と理由を人へ提示し、原因の解消後に `/xddp-04-specout {CR}` を再実行するよう案内する（組は `running` のまま残り、
再実行の Step A が同じ調査を再開・採用する）。

Let `DOC_REPOS` = `DONE` に調査が1つ以上入った repo。`DOC_REPOS` の各 `{repo}` について、`## Step A-Document` の
**`For each {repo} in AFFECTED_REPOS:` ループ本体**（"## Specout Finish" の適用と per-repo progress table 更新）を再適用する。
節冒頭の Progress Update は再適用しない。伝播のシンボルは、採用した `cross-*` の調査のシードとして document agent の `ENTRY_POINTS` に入る。

**重要（1ラウンド制限）:** 本ステップは Step A-cross を再実行せず、自身を再帰的に再実行しない。
`/xddp-04-specout {CR}` の再実行で Step A-cross が改めて識別した連鎖候補は、上記「連鎖ガード」が除外する。
連鎖的な波及（A→B→C→…）を追跡したい場合は、人が `/xddp-investigate {CR} ripple --adopt --repo {repo} {symbol}` を実行すること。

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 4a, STATE: 🔄 進行中, DETAIL_STEP: `Step A-cross-propagate: 完了（対象 {len(DOC_REPOS)} リポジトリ）`
