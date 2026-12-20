# Propagate CRS Changes

> xddp-common の共通プロシージャ。呼び出し元スキルから apply される。
> CRS から消えた UR・SR・SP が下流の成果物（CHD・TM・TSP・工程7 より後ならコード）に残っていれば、人に確かめてから消す・書き換える。
> CRS に足した SP が下流の成果物（CHD・TM・TSP・工程7 より後ならコード）に無ければ、人に確かめてからその SP の分だけを足す。
> CRS で書き換えた SP（同じ ID で本文が変わった）は、下流を作った時点の記録と照らして見つけ、下流の場所を人に示す。下流は直さない。
> 呼び出し元: `xddp-04-specout`・`xddp-05-arch`・`xddp-06-design`・`xddp-07-code`・`xddp-09-test`・`xddp-10-test-run`・`xddp-feedback`・`xddp-investigate`・`xddp-revise`（`req`）。

## Propagate CRS Changes

消えた ID は、今の CRS と照らして `crs_dropped_refs.py` が見つける（下流の成果物に書かれた ID のうち、今の CRS に無いもの）。
足した SP は、今の CRS と照らして `crs_added_refs.py` が見つける（今の CRS の SP のうち、CHD §4・TSP §4.1 に無いもの。コードは記録から）。
書き換えた SP は、下流（DSN・CHD・TSP・コード × repo）ごとの記録と今の CRS を照らして `crs_rewritten_refs.py` が見つける。
どの経路で CRS が変わったか（工程4〜6・`/xddp-feedback`・`/xddp-investigate`・`/xddp-revise`・人の直接の編集）によらない。
消えた ID だけに紐づく行・節はスクリプトが消す。残る ID と共有する場所は人に決めてもらう。本文の言及は示すだけで消さない。
足した SP の CHD・TSP・コードの本文はエージェントが書く。表の行の追加・数え直しはスクリプトが行う。
記録の成果物（コーディングメモ・検証結果・テスト結果・funcmap・SPO・DSN の本文）は直さない。cross の CHD・TSP には足さない。

**Input:**
- `CR`、`CR_PATH`、`TODAY`
- `WORKSPACE_ROOT`、`XDDP_DIR`、`DOCS_DIR`、`REPOS_KEYS`、`IS_MULTI`、`REPOS_MAP`
- `VCS_TYPE`、`VCS_BASE_BRANCH`、`VCS_AUTO_BRANCH`、`VCS_BRANCH_PREFIX`
- `STEP_NUM`: 呼び出し元の工程（見送り・派生の履歴を書く工程）
- `CAN_DEFER`: `true`／`false`。`false` なら「今は派生させない」を選ばせない（工程7・9・10 の始め）
- `ASK_DEFERRED`: `true`／`false`。`false` なら見送り中の ID・SP を尋ね直さない（同じスキルの実行の中の2回目の呼び出し）。`CAN_DEFER` が `false` のときは常に尋ねる
- `INCLUDE_ADDITIONS`: `true`／`false`。`false` なら足した SP の派生（手順 A1〜A6）を行わない
- `ADDITION_HINTS`（任意）: SP-ID → `[{repo, file, section}]`。spec-writer の報告の「追加した要素」の根拠（`{CHD のファイル名} §X [{repo}]`）から呼び出し元が作る。cross の根拠は入れない
- `SP_ORIGINS`（任意）: SP-ID → 根拠の文字列のリスト（spec-writer の報告の「書き換えた要素」と「追加した要素」のうち SP の根拠を、書かれたまま）
- `SP_ORIGIN_CODE`（任意、`true`）: 根拠の CHD はコードから同期したもの（`/xddp-feedback code`）

**Output:**
- `PROPAGATION_NOTE`: 報告に出す文（何もしなければ空）
- `REMAINING_DROPPED_IDS`: この手順の後も下流に残る消えた ID（`kept`・`mention`・見送り中の場所の ID）。呼び出し元は CHD・DSN・TSP から CRS への反映を抽出するとき、これらの ID を追加の UR・SR・SP にしない

**手順 A3〜A5 で使う値**（`INCLUDE_ADDITIONS` が `true` で、その手順に来たときだけ解決する）:

| 値 | 解決の仕方 | 使う手順 |
|---|---|---|
| `DESIGN_MAX_SP_PER_FILE`・`MIN_COVERAGE`・`TEST_COVERAGE_TARGET`・`TEST_FRAMEWORK`・`TEST_FRAMEWORK_REPOS` | `~/.claude/skills/xddp-common/SKILL.md`「## Load Config」の設定バンドル | A1・A4 |
| `DESIGN_RULES` | `~/.claude/skills/xddp-rules/xddp.design.rules.md` を Read | A3 |
| `CODING_RULES` | `~/.claude/skills/xddp-rules/xddp.coding.rules.md` を Read | A5 |
| `STEP_LIGHT_DOC`・`STEP_LIGHT_REVIEW`（工程6a）、`STEP_LIGHT_REVIEW`（工程9） | `~/.claude/skills/xddp-common/SKILL.md`「## Resolve Step Profile」（`CR_PATH`、`STEP: 6a`・`STEP: 9`） | A3・A4 |
| `DESIGN_SPEC_PARAMS_BASE` | `~/.claude/skills/xddp-common/procedures/build-design-spec-params.md`「## Build Design Spec Params」（`CR_PATH`、`REPO_NAME: {repo}`、`CR`） | A3 |
| `RULEBOOK_CONTEXT` | `~/.claude/skills/xddp-common/procedures/load-steering-context.md`「## Load Steering Context」（`XDDP_DIR`、`REPO_NAME: {repo}`。前の repo の値を持ち越さない） | A3〜A5 |
| `CHD_INDEX_FILE`・`CHD_CONTENT_FILES` | `~/.claude/skills/xddp-common/SKILL.md`「## Discover CHD Files」（`CR_PATH`、`REPO_NAME: {repo}`、`CR`。A3 で CHD を変えた後に解決し直す） | A3〜A5 |
| `TSP_OUTPUT_FILE` | `~/.claude/skills/xddp-common/procedures/build-tsp-output-file.md`「## Build TSP Output File」（`CR_PATH`、`REPO_NAME: {repo}`、`CR`） | A4 |
| `CRS_FILE`・`REQ_FILE` | `{CR_PATH}/03_change-requirements/CRS-{CR}.md`・`{CR_PATH}/01_requirements/REQ-{CR}.md` | A3・A4 |
| `ADDITIONAL_REFS` | `{CR_PATH}/06_design/cross/CHD-{CR}-cross.md`（あれば） | A3・A5 |

**Process:**

Let `REPOS` = `REPOS_KEYS` をカンマ区切りにしたもの（`IS_MULTI` なら `,cross` を足す）、`ADD_REPOS` = `REPOS_KEYS` をカンマ区切りにしたもの（cross を含めない）、
`WORK` = `{CR_PATH}/03_change-requirements/work/crs-deletions`、`ADD_WORK` = `{CR_PATH}/03_change-requirements/work/crs-additions`、
`REW_WORK` = `{CR_PATH}/03_change-requirements/work/crs-rewrites`、
`PY` = `$(command -v python3 || command -v python)`。

0. Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_progress.py show --cr-path {CR_PATH} --step 7` → `state` が `⬜ 未着手` でなければ `CODE_STARTED` = true、`⬜ 未着手` なら false。
   スクリプトが失敗したら（行が無い等）、`CODE_STARTED` = false とし、`PROPAGATION_NOTE` に「⚠️ 工程7 の状態を読めないので、コードの戻しの対象と、足した SP のコードの未実装の記録をしなかった」と書く。
1. Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_dropped_refs.py scan --cr-path {CR_PATH} --cr {CR} --repos {REPOS}` → `SCAN`。
   - 終了コード 1（CRS の ID を読めない）: stderr を示し、`PROPAGATION_NOTE` = 「⚠️ CRS の ID を読めないので、下流への派生を行いませんでした: {stderr}」、`REMAINING_DROPPED_IDS` = 空にして返す（呼び出し元は止めない。手順 A1〜A6 も行わない）
   - 終了コード 2・スクリプトが無い: stderr を示し、`setup.sh` の再実行を案内して、`PROPAGATION_NOTE` に「⚠️ 下流への派生を行えませんでした」と書き、`REMAINING_DROPPED_IDS` = 空にして返す（手順 A1〜A6 も行わない）
   - 以下のどの返しでも、`REMAINING_DROPPED_IDS` = `SCAN.actions` のうち `kind` が `kept`・`mention` の場所と `deferred: true` の場所の `ids` を合わせたもの（手順7 で `APPLY` の結果を足す）
   - `ASK_PLACES` = `kind` が `delete-file`・`delete`・`remove-id`・`shared` の場所（`ASK_DEFERRED` が `false` かつ `CAN_DEFER` が `true` なら、`deferred: true` の場所を除く）。
     `ASK_PLACES` も `SCAN.pending_code_targets` も空なら、`DELETION_ASK` = false（削除の側に尋ねる ID は無い。`kept`・`mention`・見送り中の場所は手順7 で `PROPAGATION_NOTE` に載せる。`kept` は人が直すと決めた場所なので、工程7・9・10 の始めでも止めない）。それ以外は `DELETION_ASK` = true
   手順1 で返さなかったときは、手順 A1 の前に手順 R0・R1 を行う（`INCLUDE_ADDITIONS` が `false` でも行う）。
R0. `SP_ORIGINS` が空でなければ、`{REW_WORK}/origins.json` に Write し、Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_rewritten_refs.py origins --cr-path {CR_PATH} --cr {CR} --repos {REPOS} --origins {REW_WORK}/origins.json --step {STEP_NUM} --today {TODAY}`（`SP_ORIGIN_CODE` が `true` なら ` --with-code` を足す）。
   `unparsed` があれば `PROPAGATION_NOTE` に「⚠️ 根拠を読めず、出どころの記録を進めなかった: {SP}: {根拠}（その SP は出どころの下流でも書き換えとして挙がる）」と書く。`recorded` を `REW_ORIGIN_DONE` とする（手順7 で示す）。
R1. Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_rewritten_refs.py scan --cr-path {CR_PATH} --cr {CR} --repos {REPOS}` → `REW_SCAN`。
   - 終了コードが 0 でなければ stderr を示し、`PROPAGATION_NOTE` に「⚠️ CRS で書き換えた SP を照らせませんでした: {stderr}」と書き、`REW_ASK` = 空にして手順 R2 を行わない
   - `REW_SCAN.unrecorded_consumers` の下流ごとに Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_rewritten_refs.py record --cr-path {CR_PATH} --cr {CR} --consumer {その下流} --step {STEP_NUM} --today {TODAY}`。`PROPAGATION_NOTE` に「⚠️ {下流} は記録が無いので今の CRS を記録した（それより前の書き換えは見つけられない）」と書く
   - `REW_SCAN.unrecorded` の下流ごとに Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_rewritten_refs.py record --cr-path {CR_PATH} --cr {CR} --consumer {その下流} --sp-ids {sp_ids をカンマ区切り} --step {STEP_NUM} --today {TODAY}`。`PROPAGATION_NOTE` に「記録の無かった SP を今の本文で記録した: {下流}: {SP}」と書く（⚠️ を付けない）
   - 上の2つの `record` には、上流の成果物から作る下流だけ ` --from {写す元}` を付ける: `chd:cross` は `dsn:cross`、`code:{repo}`・`tsp:{repo}` は `chd:{repo}`、`tsp:cross` は `chd:cross`
   - `REW_ASK` = `REW_SCAN.rewritten` の (SP, 下流) の組（`ASK_DEFERRED` が `false` かつ `CAN_DEFER` が `true` なら、`deferred: true` の組を除く）
A1. `INCLUDE_ADDITIONS` が `true` なら:
   - `ADDITION_HINTS` を `{ADD_WORK}/hints.json` に Write する（空なら `{}`）
   - Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_added_refs.py scan --cr-path {CR_PATH} --cr {CR} --repos {ADD_REPOS} --max-sp-per-file {DESIGN_MAX_SP_PER_FILE} --hints {ADD_WORK}/hints.json` → `ADD_SCAN`
   - 終了コードが 0 でなければ stderr を示し、`PROPAGATION_NOTE` に「⚠️ CRS に足した SP の下流への派生を行えませんでした: {stderr}」と書いて、手順 A2〜A6 を飛ばす
   - `ADD_ASK` = `ADD_SCAN.chd` の SP、`ADD_SCAN.tsp` の SP、`ADD_SCAN.code` の SP（`ASK_DEFERRED` が `false` かつ `CAN_DEFER` が `true` なら、`deferred: true` の SP と `deferred_sp_ids` の SP を除く）。`STEP_NUM` が `7` なら `ADD_SCAN.code` の SP は `ADD_ASK` に入れない（手順 A5 で扱う）
   `INCLUDE_ADDITIONS` が `false` なら `ADD_ASK` = 空。
   `DELETION_ASK` が false で `ADD_ASK` が空で `REW_ASK` が空なら、尋ねずに手順7 へ進む（`STEP_NUM` が `7` なら先に手順 A5 の最初の文だけを行う）。
2. 人に示して尋ねる（1つの問いかけにまとめる）。

   **消えた ID**（`DELETION_ASK` が true のとき。`ASK_PLACES` に関わる ID と `SCAN.pending_code_targets` だけ。尋ねる ID を `ASK_IDS` とする）:
   - 消えた ID（`ASK_IDS`）
   - スクリプトが消す場所（`delete-file`・`delete`・`remove-id`）: ファイル・場所（`location`）・行（`line`）の一覧
   - 共有の場所（`shared`）: 場所ごとに「消えた ID だけ外す」（`remove-id`）か「残して人が直す」（`keep`）かを尋ねる
   - 本文の言及（`mention`）: 参考として示し、消さないと伝える
   - `CODE_STARTED` なら、コードの戻しの対象（`SCAN.code_targets` と `SCAN.pending_code_targets`）:
     - `class` が `revert` の対象は「CR が変える前の内容に戻す」と示す。`same_file: true` には「同じファイルを残る SP も変える。シンボルを共有していないか確かめてください」と添え、戻しから外すか（人が直す。`human`）を尋ねる
     - `class` が `shared` の対象は、書き換え方を尋ねる: 「残る SP の設計（CHD §3 のその SP の節）に合わせて直す」（`rewrite`）か「人が直す」（`human`）

   **足した SP**（`ADD_ASK` が空でないとき）:
   - CHD に無い SP（`ADD_SCAN.chd`）: SP・タイトル・置き先。`new_ur` なら「すべての repo（{`repo_candidates`}）に UR のバッチファイル（`targets` の `file`）を作る」。それ以外は `targets` の repo・ファイル・`mode`（`backfill` は既存のファイルに足す、`new-batch` は新しいファイルを作る）、`source_files` があれば「そのファイルにある ID の無い設計を移す」。
     既存の UR で `repo_candidates` が空の SP は、担当の repo を尋ねる（`ADD_REPOS` から複数選べる）。どの SP も「CHD に入れない（設計は要らない）」を選べる
   - CHD に入れると続くこと: TM に行を足す。TSP がある repo は TSP にテストケースを足す。`CODE_STARTED` が true で `STEP_NUM` が `7` でなければ、その SP のコードを書く（CR の作業ブランチと確かめられなければ人が書く）
   - TSP に無い SP（`ADD_SCAN.tsp`）: repo ごとの SP
   - コードが未実装の SP（`ADD_SCAN.code`。`STEP_NUM` が `7` のときは示さない）: repo ごとの SP

   **書き換えた SP**（`REW_ASK` が空でないとき）:
   - SP ごとにまとめて示す（下流ごとに繰り返さない）: ID・タイトル、記録の本文 → 今の本文（`versions` の `diff`。下流によって記録の本文が違えば、本文ごとに下流を並べる）、下流ごとの場所（`places`。例: `chd:repo-b` のファイルの §3・§4 の行、`tsp:repo-a` の §4.1 の行と TC、`code:repo-b` の変更ファイル・シンボル）
   - 「書き換えた SP の下流は AI では直しません。必要なら、DSN・CHD・TSP・コードを直接直すか、該当工程をやり直してください（`/xddp-revise {CR} {arch|design|test}` は、その成果物のレビューファイルに未対応の指摘があるとそれだけを反映するので、レビューファイルが無いときに直す内容を伝えて使えます）」と伝える
   - 答えは SP ごとに1つ（下流ごとに分けて答えてもよい）: 「直した・直す必要はない（記録を今の本文にする）」、`CAN_DEFER` が `true` なら「今は見送る」、`false` なら「工程を止める」

   **見送りと停止:**
   - `CAN_DEFER` が `true` なら、消えた ID・足した SP ごとに「今は派生させない」も選べると伝える。
     - 見送った消えた ID（`DEFERRED_NOW`）があれば Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_dropped_refs.py defer --cr-path {CR_PATH} --ids {DEFERRED_NOW をカンマ区切り} --step {STEP_NUM} --today {TODAY}`、
       Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_progress.py history-add --cr-path {CR_PATH} --step {STEP_NUM} --text "CRS から消えた {DEFERRED_NOW を、で区切る} の下流への派生を見送った（{TODAY}）"`。`ASK_IDS` から見送った ID を除く
     - 見送った足した SP（`ADD_DEFERRED_NOW`）があれば Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_added_refs.py mark --cr-path {CR_PATH} --sp-ids {ADD_DEFERRED_NOW をカンマ区切り} --as deferred --step {STEP_NUM} --today {TODAY}`、
       Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_progress.py history-add --cr-path {CR_PATH} --step {STEP_NUM} --text "CRS に足した {ADD_DEFERRED_NOW を、で区切る} の下流への派生を見送った（{TODAY}）"`。`ADD_ASK` から見送った SP を除く
   - `CAN_DEFER` が `false` なら、「派生させる」か「工程を止める」を尋ねる（足した SP の担当の repo が決まらないときは、repo を選ぶか「CHD に入れない」か「工程を止める」）。止めるなら（消えた ID・足した SP・書き換えた SP のどれで選んでも）、`PROPAGATION_NOTE` に「CRS の変更（{ASK_IDS と ADD_ASK と REW_ASK の SP}）が下流に入っていないので工程を止めた」と書き、手順 R2・3 以降を行わずに返す（記録も見送りも書かない）。呼び出し元はそこで停止する
R2. 書き換えた SP の答えを記録する（手順4 の apply の成否に関わらず行う）:
   - 「直した・直す必要はない」の (下流, SP) を下流ごとに Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_rewritten_refs.py record --cr-path {CR_PATH} --cr {CR} --consumer {下流} --sp-ids {SP をカンマ区切り} --step {STEP_NUM} --today {TODAY}`（`--from` を付けない）
   - 見送った (下流, SP) を下流ごとに Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_rewritten_refs.py defer --cr-path {CR_PATH} --cr {CR} --consumer {下流} --sp-ids {SP をカンマ区切り} --step {STEP_NUM} --today {TODAY}`、
     Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_progress.py history-add --cr-path {CR_PATH} --step {STEP_NUM} --text "CRS で書き換えた {SP を、で区切る} の下流（{下流}）の確認を見送った（{TODAY}）"`
3. 「CHD に入れない」を選んだ SP があれば Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_added_refs.py mark --cr-path {CR_PATH} --sp-ids {その SP をカンマ区切り} --as not-needed --step {STEP_NUM} --today {TODAY}`。
4. `ASK_IDS` が空なら手順 4〜6 を飛ばして手順 A3 へ進む。
   人の答えを `{WORK}/decisions-{TODAY}.json` に Write する（`mkdir -p` は Write が行う）:
   `{"places": {"<shared の場所の key>": "remove-id" | "keep"}, "code": {"<コードの戻しの対象の key>": "revert" | "rewrite" | "human"}}`。
   Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_dropped_refs.py apply --cr-path {CR_PATH} --cr {CR} --repos {REPOS} --ids {ASK_IDS をカンマ区切り} --today {TODAY} --decisions {WORK}/decisions-{TODAY}.json`（`CODE_STARTED` なら ` --code-started` を足す）→ `APPLY`。
   終了コード ≠ 0 なら stderr を示し、`PROPAGATION_NOTE` に「⚠️ 下流への派生に失敗した（ファイルは書き換えていない）。CRS に足した SP の派生も行わなかった」と書いて手順7 へ進む（手順 A3〜A5 を行わない）。
5. コードの戻し: Read `{WORK}/code-targets.json`（無ければこの手順を飛ばす）。`state` が `pending` の対象がある repo ごとに:
   1. `BASE_COMMIT` を決める:
      - `VCS_TYPE` が `none` なら、基点を決められない
      - `{CR_PATH}/07_coding/{repo}/work/base-commit.json` があれば、その `head` を `BASE_COMMIT`、`branch` を `BASE_BRANCH` とする
      - 無ければ Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_vcs.py merge-base --repo {REPOS_MAP[repo]} --vcs-type {VCS_TYPE} --base-ref {VCS_BASE_BRANCH}` → `base` が null か `is_head` が true なら基点を決められない（今のコミットと同じなら、CR のコミットがその中に入っているかを区別できない）。それ以外は `base` を `BASE_COMMIT` とする
   2. `ON_CR_BRANCH(repo)`: Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_vcs.py head --repo {REPOS_MAP[repo]} --vcs-type {VCS_TYPE}` → `branch`。次のどれかに当たれば false（CR の作業ブランチの外でコードを書き換えない）。それ以外は true:
      - `VCS_TYPE` が `none`
      - `base-commit.json` に `branch` があって、今のブランチと違う
      - `base-commit.json` が無く、`VCS_AUTO_BRANCH` が `true` で、今のブランチが `{VCS_BRANCH_PREFIX}{CR}` でない
      - `base-commit.json` が無く、`VCS_AUTO_BRANCH` が `false`
      `ON_CR_BRANCH(repo)` が false なら、基点を決められない扱いにする。
   3. 基点を決められない repo: その repo の `pending` の対象（ファイル・シンボル・消えた SP・`decision`）を示し、人が戻すよう伝える。
      Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_dropped_refs.py revert-done --cr-path {CR_PATH} --repo {repo} --target-ids {その対象の id をカンマ区切り} --state human --today {TODAY}`
   4. それ以外の repo: `RULEBOOK_CONTEXT`・`CHD_CONTENT_FILES` を解決する（上の表）。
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
A3. CHD（`ADD_ASK` に残った `ADD_SCAN.chd` の SP。人が repo を選んだ SP はその repo を、`targets` が空なら選んだ repo ごとに `crs_added_refs.py scan` を `--hints` にその repo を書き足して呼び直して置き先を得る）:
   SP を (repo, `targets.file`) ごとにまとめる。まとまりごとに:
   1. 書き換えるファイル（`file` が既にあればそれ、`source_files`、`{CR_PATH}/06_design/{repo}/CHD-{CR}.md`）を退避する: Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_added_refs.py backup --cr-path {CR_PATH} --files {それらをカンマ区切り} --today {TODAY}`
   2. `mode` が `new-batch`・`new-ur` なら Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_added_refs.py index-add --cr-path {CR_PATH} --cr {CR} --repo {repo} --ur {UR} --file {file のファイル名} --today {TODAY}`
   3. `RULEBOOK_CONTEXT`・`DESIGN_SPEC_PARAMS_BASE`・`DESIGN_RULES`・`STEP_LIGHT_DOC` を解決し、**Agent tool** `subagent_type=xddp-designer-agent`（`xddp-common/SKILL.md`「## Agent Launch」に従う）:
      ```
      CR_NUMBER: {CR}
      TODAY: {TODAY}
      （STEP_LIGHT_DOC = true の場合のみ追加）LIGHT_DOC: true
      REPO_NAME: {repo}
      {DESIGN_SPEC_PARAMS_BASE を展開}
      TEMPLATE_FILE: ~/.claude/skills/xddp-06-design/templates/06_change-design-document-template.md
      OUTPUT_FILE: {CR_PATH}/{file}
      INDEX_FILE: {CR_PATH}/06_design/{repo}/CHD-{CR}.md
      RULEBOOK_CONTEXT: {RULEBOOK_CONTEXT}
      （ADDITIONAL_REFS があれば）ADDITIONAL_REFS: {ADDITIONAL_REFS}
      DESIGN_TASK: {DESIGN_RULES}
      BACKFILL_AFTER_REVIEW: true
      （mode が backfill のとき）BACKFILL_SP_IDS: [{まとまりの SP}]
      （mode が new-batch・new-ur のとき）UR_SCOPE: [{まとまりの SP}]
      BACKFILL_HINTS: {SP ごとの CRS の本文（`CRS_FILE` のその SP の行）と、ADDITION_HINTS にあればその根拠}
      （source_files があれば）BACKFILL_SOURCE_FILES: [{CR_PATH}/{source_files}]
      ```
   4. repo ごとに Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_added_refs.py index-recount --cr-path {CR_PATH} --cr {CR} --repo {repo} --today {TODAY}`
   5. 全部のまとまりの後に Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_added_refs.py tm-add --cr-path {CR_PATH} --cr {CR} --repos {ADD_REPOS} --sp-ids {CHD に入れた SP をカンマ区切り} --today {TODAY}`
   6. 書き換えた・作ったバッチファイル（designer が報告した移した元のファイルを含む）ごとに:
      - Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_ur_scope.py --crs {CRS_FILE} --ur-id {そのファイルの UR} --out {CR_PATH}/06_design/{repo}/crs-scope-{UR}.md`
      - Read `~/.claude/skills/xddp-common/procedures/final-review-pass.md`, apply "## Final Review Pass" with:
        DOCUMENT_TYPE: CHD, NEXT_DOCUMENT_TYPE: TSP, TARGET_FILE: {そのファイル},
        REFERENCE_FILES: [{CR_PATH}/06_design/{repo}/crs-scope-{UR}.md, （{CR_PATH}/04_specout/{repo}/SPO-{CR}.md があれば）その SPO, （{CR_PATH}/06_design/{repo}/work/regression/regression-digest-{ファイル名} があれば）その要約, （{CR_PATH}/06_design/{repo}/work/cochange/cochange-digest-{ファイル名} があれば）その要約],
        REVIEW_ROUND: {last_round + 1}（`last_round` はレビューファイルの「レビュー回数」。ファイルが無ければ 0）,
        OUTPUT_FILE: {CR_PATH}/06_design/{repo}/review/06_design-review-{UR}[-{N}].md（`N` はファイル名のバッチ番号）,
        （工程6a の `STEP_LIGHT_REVIEW` が true なら）EXTRA_REVIEWER_PARAMS: LIGHT_REVIEW: `true`
   6a. CHD に入れた SP を repo ごとに Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_rewritten_refs.py record --cr-path {CR_PATH} --cr {CR} --consumer chd:{repo} --sp-ids {その SP をカンマ区切り} --step {STEP_NUM} --today {TODAY}`
   7. `CODE_STARTED` が true で `STEP_NUM` が `7` でなければ、CHD に入れた SP のうち、その repo の CHD §4 に変更ファイルが `-` でない行を持つものを repo ごとに Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_added_refs.py code-record --cr-path {CR_PATH} --repo {repo} --sp-ids {その SP をカンマ区切り} --today {TODAY}`
A4. TSP: `ADD_ASK` に残った `ADD_SCAN.tsp` の SP と、A3 で CHD に入れた SP のうち `{CR_PATH}/09_test-spec/{repo}/TSP-{CR}.md` がある repo の CHD §4 に変更ファイルが `-` でない行を持つものを、repo ごとにまとめる。repo ごとに:
   1. `TSP_OUTPUT_FILE`・`CHD_CONTENT_FILES`・`RULEBOOK_CONTEXT`・`STEP_LIGHT_REVIEW`（工程9）を解決し、`TSP_OUTPUT_FILE` を退避する: Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_added_refs.py backup --cr-path {CR_PATH} --files {TSP_OUTPUT_FILE} --today {TODAY}`
   2. **Agent tool** `subagent_type=xddp-test-writer-agent`（`xddp-common/SKILL.md`「## Agent Launch」に従う）:
      ```
      CR_NUMBER: {CR}
      TODAY: {TODAY}
      MIN_COVERAGE: {MIN_COVERAGE}
      TEST_COVERAGE_TARGET: {TEST_COVERAGE_TARGET}
      CRS_FILE: {CRS_FILE}
      REQ_FILE: {REQ_FILE}
      REPO_NAME: {repo}
      REPO_PATH: {REPOS_MAP[repo]}
      CHD_FILES: {CHD_CONTENT_FILES}
      （{CR_PATH}/04_specout/{repo}/SPO-{CR}.md があれば）SPO_FILE: {その SPO}
      TEMPLATE_FILE: ~/.claude/skills/xddp-09-test/templates/09_test-specification-template.md
      OUTPUT_FILE: {TSP_OUTPUT_FILE}
      TEST_FRAMEWORK: {TEST_FRAMEWORK_REPOS[repo] があればそれ、無ければ TEST_FRAMEWORK}
      RULEBOOK_CONTEXT: {RULEBOOK_CONTEXT}
      ADD_SP_IDS: [{その repo の SP}]
      ```
   3. Read `~/.claude/skills/xddp-common/procedures/final-review-pass.md`, apply "## Final Review Pass" with:
      DOCUMENT_TYPE: TSP, TARGET_FILE: {TSP_OUTPUT_FILE},
      REFERENCE_FILES: [{CHD_CONTENT_FILES を展開}, {CRS_FILE}, （SPO があれば）その SPO, （{REQ_FILE} があれば）{REQ_FILE}],
      REVIEW_ROUND: {last_round + 1}, OUTPUT_FILE: {CR_PATH}/09_test-spec/{repo}/review/09_test-spec-review.md,
      EXTRA_REVIEWER_PARAMS: MIN_COVERAGE: {MIN_COVERAGE}, TEST_COVERAGE_TARGET: {TEST_COVERAGE_TARGET}（工程9 の `STEP_LIGHT_REVIEW` が true なら LIGHT_REVIEW: `true` も）
   4. Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_rewritten_refs.py record --cr-path {CR_PATH} --cr {CR} --consumer tsp:{repo} --sp-ids {その repo の SP をカンマ区切り} --from chd:{repo} --step {STEP_NUM} --today {TODAY}`
A5. コード: `STEP_NUM` が `7` なら、`ADD_SCAN.code` の SP を repo ごとに Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_added_refs.py code-done --cr-path {CR_PATH} --repo {repo} --sp-ids {その SP をカンマ区切り} --state superseded --today {TODAY}` して終わる（工程7 の本体が CHD 全体を実装する）。
   それ以外は、Read `{ADD_WORK}/code-pending.json`（無ければ飛ばす）。`state` が `pending` で、`ADD_ASK` に残った（見送っていない）SP を repo ごとにまとめる。repo ごとに:
   - 手順5 の 2. と同じ確かめで `ON_CR_BRANCH(repo)` を求める。false なら、その SP を示して人が実装するよう伝え、Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_added_refs.py code-done --cr-path {CR_PATH} --repo {repo} --sp-ids {その SP をカンマ区切り} --state human --today {TODAY}`
   - true なら `RULEBOOK_CONTEXT`・`CHD_CONTENT_FILES`・`CODING_RULES` を解決し、**Agent tool** `subagent_type=xddp-coder-agent`（`xddp-common/SKILL.md`「## Agent Launch」に従う）:
     ```
     CR_NUMBER: {CR}
     REPO_NAME: {repo}
     REPO_PATH: {REPOS_MAP[repo]}
     CHD_FILES: {CHD_CONTENT_FILES}
     OUTPUT_MEMO: {CR_PATH}/07_coding/CODING-{CR}-{repo}.md
     TODAY: {TODAY}
     RULEBOOK_CONTEXT: {RULEBOOK_CONTEXT}
     CODING_RULES: {CODING_RULES}
     （ADDITIONAL_REFS があれば）ADDITIONAL_REFS: {ADDITIONAL_REFS}
     IMPLEMENT_SP_IDS: [{その repo の SP}]
     ```
     実装できた SP は `code-done --state done`、coder が実装できなかったと報告した SP は `--state human` にし、人が実装するよう伝える。
     `--state done` にした SP は Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_rewritten_refs.py record --cr-path {CR_PATH} --cr {CR} --consumer code:{repo} --sp-ids {その SP をカンマ区切り} --from chd:{repo} --step {STEP_NUM} --today {TODAY}`
   - コミットはしない（人が確かめてからコミットする）
7. `PROPAGATION_NOTE` に次を書く（空の項目は書かない）:
   - 消した ID（`APPLY.applied_ids`）、退避先（`APPLY.backup`）、直したファイル（`APPLY.changed_files`）、消したファイル（`APPLY.deleted_files`）
   - 人が直す場所（`APPLY.kept` と `SCAN` の `kept`）、本文の言及（`mention`）
   - 見送った ID・SP と「`/xddp-feedback {CR} design` で後から派生できる」
   - 戻したシンボル・人が戻すシンボル。コードを戻したときは「`/xddp-08-verify {CR}` で静的検証をやり直してください。工程10 を行っていれば `/xddp-10-test-run {CR}` でテストをやり直してください」
   - `APPLY.newly_uncovered_sps` があれば、その SP と「工程9 を行っていれば、TSP にその SP のテストケースが要るか確かめてください」
   - CHD に入れた SP とファイル・退避先・レビューの結果、CHD に入れないとした SP、TSP に足した SP、実装した SP・人が実装する SP
   - CHD を変えたときは「`/xddp-06-design {CR} regression` で一緒に直す候補・回帰の範囲をやり直してください（足した SP の一緒に直す候補・回帰の行は書いていません）」
   - 足した SP のコードを書いたときは「`/xddp-08-verify {CR}` で静的検証をやり直してください。工程10 を行っていれば `/xddp-10-test-run {CR}` でテストをやり直してください」
   - 工程9 の後に TSP を変えたときは「TSP の人のレビューはやり直していません」
   - 書き換えた SP: 出どころとして記録を進めた (下流, SP)（`REW_ORIGIN_DONE`）、人が確かめて記録を進めた (下流, SP)、見送った (下流, SP) と「次の呼び出しでまた示す」
   - `crs_rewritten_refs.py` の `record`・`defer`・`origins` が失敗したときは ⚠️ とその stderr（工程は止めない）

   `REMAINING_DROPPED_IDS` = `SCAN.actions` のうち `kept`・`mention` の場所、見送り中（`deferred: true` で今回 `ASK_IDS` に入らなかった、または今回見送った）の場所、`APPLY.kept` の場所の `ids` を合わせたもの。
   Return `PROPAGATION_NOTE`, `REMAINING_DROPPED_IDS`.
