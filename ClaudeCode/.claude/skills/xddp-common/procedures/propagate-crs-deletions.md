# Propagate CRS Deletions

> xddp-common の共通プロシージャ。呼び出し元スキルから apply される。
> CRS から消えた UR・SR・SP が下流の成果物（CHD・TM・TSP・工程7 より後ならコード）に残っていれば、人に確かめてから消す・書き換える。
> 呼び出し元: `xddp-04-specout`・`xddp-05-arch`・`xddp-06-design`・`xddp-07-code`・`xddp-09-test`・`xddp-10-test-run`・`xddp-feedback`・`xddp-investigate`・`xddp-revise`（`req`）。

## Propagate CRS Deletions

消えた ID は、今の CRS と照らして `crs_dropped_refs.py` が見つける（下流の成果物に書かれた ID のうち、今の CRS に無いもの）。
どの経路で CRS から消えたか（工程4〜6・`/xddp-feedback`・`/xddp-investigate`・`/xddp-revise`・人の直接の編集）によらない。
消えた ID だけに紐づく行・節はスクリプトが消す。残る ID と共有する場所は人に決めてもらう。本文の言及は示すだけで消さない。
記録の成果物（コーディングメモ・検証結果・テスト結果・funcmap・SPO・DSN の本文）は直さない。

**Input:**
- `CR`、`CR_PATH`、`TODAY`
- `WORKSPACE_ROOT`、`XDDP_DIR`、`DOCS_DIR`、`REPOS_KEYS`、`IS_MULTI`、`REPOS_MAP`
- `VCS_TYPE`、`VCS_BASE_BRANCH`、`VCS_AUTO_BRANCH`、`VCS_BRANCH_PREFIX`
- `STEP_NUM`: 呼び出し元の工程（見送り・派生の履歴を書く工程）
- `CAN_DEFER`: `true`／`false`。`false` なら「今は派生させない」を選ばせない（工程7・9・10 の始め）
- `ASK_DEFERRED`: `true`／`false`。`false` なら見送り中の ID の場所を尋ね直さない（同じスキルの実行の中の2回目の呼び出し）。`CAN_DEFER` が `false` のときは常に尋ねる

**Output:**
- `PROPAGATION_NOTE`: 報告に出す文（何もしなければ空）
- `REMAINING_DROPPED_IDS`: この手順の後も下流に残る消えた ID（`kept`・`mention`・見送り中の場所の ID）。呼び出し元は CHD・DSN・TSP から CRS への反映を抽出するとき、これらの ID を追加の UR・SR・SP にしない

**Process:**

Let `REPOS` = `REPOS_KEYS` をカンマ区切りにしたもの（`IS_MULTI` なら `,cross` を足す）、
`WORK` = `{CR_PATH}/03_change-requirements/work/crs-deletions`。

1. Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_dropped_refs.py scan --cr-path {CR_PATH} --cr {CR} --repos {REPOS}` → `SCAN`。
   - 終了コード 1（CRS の ID を読めない）: stderr を示し、`PROPAGATION_NOTE` = 「⚠️ CRS の ID を読めないので、下流への派生を行いませんでした: {stderr}」、`REMAINING_DROPPED_IDS` = 空にして返す（呼び出し元は止めない）
   - 終了コード 2・スクリプトが無い: stderr を示し、`setup.sh` の再実行を案内して、`PROPAGATION_NOTE` に「⚠️ 下流への派生を行えませんでした」と書き、`REMAINING_DROPPED_IDS` = 空にして返す
   - 以下のどの早い返しでも、`REMAINING_DROPPED_IDS` = `SCAN.actions` のうち `kind` が `kept`・`mention` の場所と `deferred: true` の場所の `ids` を合わせたもの
   - `SCAN.actions` も `SCAN.pending_code_targets` も空なら、`PROPAGATION_NOTE` = 空にして返す
   - `ASK_PLACES` = `kind` が `delete-file`・`delete`・`remove-id`・`shared` の場所（`ASK_DEFERRED` が `false` かつ `CAN_DEFER` が `true` なら、`deferred: true` の場所を除く）。
     `ASK_PLACES` も `SCAN.pending_code_targets` も空なら、尋ねずに、`kept`・`mention`・見送り中の場所を `PROPAGATION_NOTE` に載せて返す（`kept` は人が直すと決めた場所なので、工程7・9・10 の始めでも止めない）
2. Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_progress.py show --cr-path {CR_PATH} --step 7` → `state` が `⬜ 未着手` でなければ `CODE_STARTED` = true、`⬜ 未着手` なら false。
   スクリプトが失敗したら（行が無い等）、`CODE_STARTED` = false とし、`PROPAGATION_NOTE` に「⚠️ 工程7 の状態を読めないので、コードの戻しの対象を記録しなかった」と書く。
3. 人に示して尋ねる（`ASK_PLACES` に関わる ID と `SCAN.pending_code_targets` だけ。尋ねる ID を `ASK_IDS` とする）:
   - 消えた ID（`ASK_IDS`）
   - スクリプトが消す場所（`delete-file`・`delete`・`remove-id`）: ファイル・場所（`location`）・行（`line`）の一覧
   - 共有の場所（`shared`）: 場所ごとに「消えた ID だけ外す」（`remove-id`）か「残して人が直す」（`keep`）かを尋ねる
   - 本文の言及（`mention`）: 参考として示し、消さないと伝える
   - `CODE_STARTED` なら、コードの戻しの対象（`SCAN.code_targets` と `SCAN.pending_code_targets`）:
     - `class` が `revert` の対象は「CR が変える前の内容に戻す」と示す。`same_file: true` には「同じファイルを残る SP も変える。シンボルを共有していないか確かめてください」と添え、戻しから外すか（人が直す。`human`）を尋ねる
     - `class` が `shared` の対象は、書き換え方を尋ねる: 「残る SP の設計（CHD §3 のその SP の節）に合わせて直す」（`rewrite`）か「人が直す」（`human`）
   - `CAN_DEFER` が `true` なら、ID ごとに「今は派生させない」も選べると伝える。見送った ID（`DEFERRED_NOW`）があれば:
     Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_dropped_refs.py defer --cr-path {CR_PATH} --ids {DEFERRED_NOW をカンマ区切り} --step {STEP_NUM} --today {TODAY}`、
     Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_progress.py history-add --cr-path {CR_PATH} --step {STEP_NUM} --text "CRS から消えた {DEFERRED_NOW を、で区切る} の下流への派生を見送った（{TODAY}）"`。
     `ASK_IDS` のすべてを見送ったときは、`PROPAGATION_NOTE` に見送った ID と「`/xddp-feedback {CR} design` で後から派生できる」を書き、`REMAINING_DROPPED_IDS` = `SCAN.dropped_ids` で返す。
     一部を見送ったときは、`ASK_IDS` から見送った ID を除いて手順4 へ進む
   - `CAN_DEFER` が `false` なら、「派生させる」か「工程を止める」を尋ねる。止めるなら、`PROPAGATION_NOTE` に「CRS から消えた {ASK_IDS} が下流に残っているので工程を止めた」と書き、呼び出し元はそこで停止する
4. 人の答えを `{WORK}/decisions-{TODAY}.json` に Write する（`mkdir -p` は Write が行う）:
   `{"places": {"<shared の場所の key>": "remove-id" | "keep"}, "code": {"<コードの戻しの対象の key>": "revert" | "rewrite" | "human"}}`。
   Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_dropped_refs.py apply --cr-path {CR_PATH} --cr {CR} --repos {REPOS} --ids {ASK_IDS をカンマ区切り} --today {TODAY} --decisions {WORK}/decisions-{TODAY}.json`（`CODE_STARTED` なら ` --code-started` を足す）→ `APPLY`。
   終了コード ≠ 0 なら stderr を示し、`PROPAGATION_NOTE` に「⚠️ 下流への派生に失敗した（ファイルは書き換えていない）」と書いて手順7 へ進む。
5. コードの戻し: Read `{WORK}/code-targets.json`（無ければこの手順を飛ばす）。`state` が `pending` の対象がある repo ごとに:
   1. `BASE_COMMIT` を決める:
      - `VCS_TYPE` が `none` なら、基点を決められない
      - `{CR_PATH}/07_coding/{repo}/work/base-commit.json` があれば、その `head` を `BASE_COMMIT`、`branch` を `BASE_BRANCH` とする
      - 無ければ Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_vcs.py merge-base --repo {REPOS_MAP[repo]} --vcs-type {VCS_TYPE} --base-ref {VCS_BASE_BRANCH}` → `base` が null か `is_head` が true なら基点を決められない（今のコミットと同じなら、CR のコミットがその中に入っているかを区別できない）。それ以外は `base` を `BASE_COMMIT` とする
   2. Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_vcs.py head --repo {REPOS_MAP[repo]} --vcs-type {VCS_TYPE}` → `branch`。次のどれかに当たれば、基点を決められない扱いにする（CR の作業ブランチの外でコードを書き換えないため）:
      - `base-commit.json` に `branch` があって、今のブランチと違う
      - `base-commit.json` が無く、`VCS_AUTO_BRANCH` が `true` で、今のブランチが `{VCS_BRANCH_PREFIX}{CR}` でない
      - `base-commit.json` が無く、`VCS_AUTO_BRANCH` が `false`
   3. 基点を決められない repo: その repo の `pending` の対象（ファイル・シンボル・消えた SP・`decision`）を示し、人が戻すよう伝える。
      Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_dropped_refs.py revert-done --cr-path {CR_PATH} --repo {repo} --target-ids {その対象の id をカンマ区切り} --state human --today {TODAY}`
   4. それ以外の repo: Read `~/.claude/skills/xddp-common/procedures/load-steering-context.md`, apply "## Load Steering Context" with `XDDP_DIR`, `REPO_NAME: {repo}` → `RULEBOOK_CONTEXT`。
      Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Discover CHD Files" with `CR_PATH`, `REPO_NAME: {repo}`, `CR` → `CHD_CONTENT_FILES`。
      **Agent tool** `subagent_type=xddp-coder-agent`（`xddp-common/SKILL.md`「## Agent Launch」に従う）:
      ```
      CR_NUMBER: {CR}
      REPO_NAME: {repo}
      REPO_PATH: {REPOS_MAP[repo]}
      CHD_FILES: {CHD_CONTENT_FILES}
      OUTPUT_MEMO: {CR_PATH}/07_coding/CODING-{CR}-{repo}.md
      TODAY: {TODAY}
      RULEBOOK_CONTEXT: {RULEBOOK_CONTEXT}
      BASE_COMMIT: {BASE_COMMIT}
      REVERT_TARGETS: {decision が revert の pending の対象（変更ファイル・変更シンボル・種別・変更の内容・消えた仕様ID）}
      REWRITE_TARGETS: {decision が rewrite の pending の対象（同じ項目）}
      ```
      終わったら Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_dropped_refs.py revert-done --cr-path {CR_PATH} --repo {repo} --target-ids {渡した対象の id をカンマ区切り} --state done --today {TODAY}`。
      coder が戻せなかったと報告した対象は `--state human` にし、人が戻すよう伝える
   - コミットはしない（人が確かめてからコミットする）
6. `APPLY.undeferred_ids` が空でなければ Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_progress.py history-add --cr-path {CR_PATH} --step {STEP_NUM} --text "見送っていた {undeferred_ids を、で区切る} の下流への派生を行った（{TODAY}）"`
7. `PROPAGATION_NOTE` に次を書く（空の項目は書かない）:
   - 消した ID（`APPLY.applied_ids`）、退避先（`APPLY.backup`）、直したファイル（`APPLY.changed_files`）、消したファイル（`APPLY.deleted_files`）
   - 人が直す場所（`APPLY.kept` と `SCAN` の `kept`）、本文の言及（`mention`）
   - 見送った ID と「`/xddp-feedback {CR} design` で後から派生できる」
   - 戻したシンボル・人が戻すシンボル。コードを戻したときは「`/xddp-08-verify {CR}` で静的検証をやり直してください。工程10 を行っていれば `/xddp-10-test-run {CR}` でテストをやり直してください」
   - `APPLY.newly_uncovered_sps` があれば、その SP と「工程9 を行っていれば、TSP にその SP のテストケースが要るか確かめてください」

   `REMAINING_DROPPED_IDS` = `SCAN.actions` のうち `kept`・`mention` の場所、見送り中（`deferred: true` で今回 `ASK_IDS` に入らなかった、または今回見送った）の場所、`APPLY.kept` の場所の `ids` を合わせたもの。
   Return `PROPAGATION_NOTE`, `REMAINING_DROPPED_IDS`.
