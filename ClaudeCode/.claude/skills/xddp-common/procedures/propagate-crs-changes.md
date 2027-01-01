# Propagate CRS Changes

> xddp-common の共通プロシージャ。呼び出し元スキルから apply される。
> CRS から消えた UR・SR・SP が下流の成果物（CHD・TM・TSP・工程7 より後ならコード）に残っていれば、人に確かめてから消す・書き換える。
> CRS に足した SP が下流の成果物（CHD・TM・TSP・工程7 より後ならコード）に無ければ、人に確かめてからその SP の分だけを足す。
> CRS で書き換えた SP（同じ ID で本文が変わった）は、下流を作った時点の記録と照らして見つけ、下流の場所を人に示す。人が選べば、その SP の分だけ CHD・TSP・コード（cross の CHD・TSP を含む）を AI が直す。リポジトリ間のインタフェースに及ぶ書き換えは、人が確かめた後に cross DSN から直す。repo の DSN は直さない。
> 呼び出し元: `xddp-04-specout`・`xddp-05-arch`・`xddp-06-design`・`xddp-07-code`・`xddp-09-test`・`xddp-10-test-run`・`xddp-feedback`・`xddp-investigate`・`xddp-revise`（`req`）。

## Propagate CRS Changes

消えた ID は、今の CRS と照らして `crs_dropped_refs.py` が見つける（下流の成果物に書かれた ID のうち、今の CRS に無いもの）。
足した SP は、今の CRS と照らして `crs_added_refs.py` が見つける（今の CRS の SP のうち、CHD §4・TSP §4.1 に無いもの。コードは記録から）。
書き換えた SP は、下流（DSN・CHD・TSP・コード × repo）ごとの記録と今の CRS を照らして `crs_rewritten_refs.py` が見つける。人が選んだ書き換えた SP の CHD は designer、TSP は test-writer、工程7 より後のコードは coder が直し、cross DSN・cross の CHD はこの手順が直接直す。
どの経路で CRS が変わったか（工程4〜6・`/xddp-feedback`・`/xddp-investigate`・`/xddp-revise`・人の直接の編集）によらない。
消えた ID だけに紐づく行・節はスクリプトが消す。残る ID と共有する場所は人に決めてもらう。本文の言及は示すだけで消さない。
足した SP の CHD・TSP・コードの本文はエージェントが書く。表の行の追加・数え直しはスクリプトが行う。
記録の成果物（コーディングメモ・検証結果・テスト結果・funcmap・SPO・repo の DSN の本文）は直さない。cross DSN は、人が選んだ書き換えた SP の約束の直し（手順 W2）だけで直す。足した SP は cross の CHD・TSP には足さない。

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
- `REBUILD_REPOS`（任意）: この後に、呼び出し元の工程がコード（`STEP_NUM` = 7）・TSP（`STEP_NUM` = 9）を作る repo（TSP では `cross` も入りうる）の一覧。
  渡されなければ、`STEP_NUM` が `7`・`9` のときは全 repo と cross、それ以外は空とする

以下で**「工程が作り直す」**下流は、`STEP_NUM` が `7` の `code:{repo}` か、`STEP_NUM` が `9` の `tsp:{repo}`・`tsp:cross` で、その repo（cross）が `REBUILD_REPOS` にあるもの。ほかの下流はこの手順が直す。

**Output:**
- `PROPAGATION_NOTE`: 報告に出す文（何もしなければ空）
- `REMAINING_DROPPED_IDS`: この手順の後も下流に残る消えた ID（`kept`・`mention`・見送り中の場所の ID）。呼び出し元は CHD・DSN・TSP から CRS への反映を抽出するとき、これらの ID を追加の UR・SR・SP にしない
- `LEFT_TO_STEP`: この手順が直さずに工程へ任せた下流（`code:{repo}`・`tsp:{repo}`・`tsp:cross`）の一覧。足した SP・書き換えた SP の反映を「工程が作り直す」ために省いた下流だけを入れる（無ければ空）

**手順 A3〜A5・W1〜W8 で使う値**（その手順に来たときだけ解決する。手順 A3〜A5 に来るのは `INCLUDE_ADDITIONS` が `true` のときだけ。手順 W1〜W8 は `INCLUDE_ADDITIONS` によらない）:

| 値 | 解決の仕方 | 使う手順 |
|---|---|---|
| `DESIGN_MAX_SP_PER_FILE`・`MIN_COVERAGE`・`TEST_COVERAGE_TARGET`・`TEST_FRAMEWORK`・`TEST_FRAMEWORK_REPOS` | `~/.claude/skills/xddp-common/SKILL.md`「## Load Config」の設定バンドル | A1・A4・W5 |
| `DESIGN_RULES` | `~/.claude/skills/xddp-rules/xddp.design.rules.md` を Read | A3・W3 |
| `CODING_RULES` | `~/.claude/skills/xddp-rules/xddp.coding.rules.md` を Read | A5・W7 |
| `STEP_LIGHT_DOC`・`STEP_LIGHT_REVIEW`（工程6a）、`STEP_LIGHT_REVIEW`（工程9） | `~/.claude/skills/xddp-common/SKILL.md`「## Resolve Step Profile」（`CR_PATH`、`STEP: 6a`・`STEP: 9`） | A3・A4・W3・W4 |
| `DESIGN_SPEC_PARAMS_BASE` | `~/.claude/skills/xddp-common/procedures/build-design-spec-params.md`「## Build Design Spec Params」（`CR_PATH`、`REPO_NAME: {repo}`、`CR`） | A3・W3 |
| `RULEBOOK_CONTEXT` | `~/.claude/skills/xddp-common/procedures/load-steering-context.md`「## Load Steering Context」（`XDDP_DIR`、`REPO_NAME: {repo}`。前の repo の値を持ち越さない） | A3〜A5・W3・W4・W7 |
| `CHD_INDEX_FILE`・`CHD_CONTENT_FILES` | `~/.claude/skills/xddp-common/SKILL.md`「## Discover CHD Files」（`CR_PATH`、`REPO_NAME: {repo}`、`CR`。A3・W3 で CHD を変えた後に解決し直す） | A3〜A5・W3・W4・W7 |
| `TSP_OUTPUT_FILE` | `~/.claude/skills/xddp-common/procedures/build-tsp-output-file.md`「## Build TSP Output File」（`CR_PATH`、`REPO_NAME: {repo}`、`CR`） | A4・W4 |
| `CRS_FILE`・`REQ_FILE` | `{CR_PATH}/03_change-requirements/CRS-{CR}.md`・`{CR_PATH}/01_requirements/REQ-{CR}.md` | A3・A4・W2〜W5 |
| `ADDITIONAL_REFS` | `{CR_PATH}/06_design/cross/CHD-{CR}-cross.md`（あれば） | A3・A5・W3・W7 |
| `CROSS_RULEBOOK_CONTEXT` | `~/.claude/skills/xddp-common/procedures/load-steering-context.md`「## Load Steering Context」（`XDDP_DIR`、`INCLUDE_CROSS: true`。`REPO_NAME` は渡さない） | W2・W5 |
| `REV_REQ_CONSTRAINTS` | Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-01-req-assist/scripts/xddp_req_assist.py req-section --req-file {REQ_FILE} --section "6. 制約条件"` → `text`（`empty` が true なら空）。読めなければ ⚠️ を `PROPAGATION_NOTE` に残して空にする | W2 |
| `CROSS_DSN_REVIEW_REFS` | `[{CRS_FILE}, （あれば）{CR_PATH}/04_specout/cross/SPO-{CR}-cross.md, REPOS_KEYS の各 repo の（あれば）{CR_PATH}/05_architecture/{repo}/DSN-{CR}-comparison.md・DSN-{CR}-approach-A.md・DSN-{CR}-approach-B.md・DSN-{CR}-approach-C.md, （REV_REQ_CONSTRAINTS が空でなければ）{REQ_FILE}]`（工程5「## Step B-cross」の REFERENCE_FILES と同じ並び） | W2 |
| `CROSS_REVIEW_REFS` | `[{CRS_FILE}, （あれば）{CR_PATH}/04_specout/cross/SPO-{CR}-cross.md, （あれば）{CR_PATH}/05_architecture/cross/DSN-{CR}-cross.md, REPOS_KEYS の各 repo の（あれば）{CR_PATH}/06_design/{repo}/CHD-{CR}.md]`（工程6「## Step B-cross」の REFERENCE_FILES と同じ並び） | W2 |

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
   - `REW_SCAN.cross_unconfirmed` は `REW_ASK` に入れず、尋ねない。記録と知らせは手順7 で行う
A1. `INCLUDE_ADDITIONS` が `true` なら:
   - `ADDITION_HINTS` を `{ADD_WORK}/hints.json` に Write する（空なら `{}`）
   - Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_added_refs.py scan --cr-path {CR_PATH} --cr {CR} --repos {ADD_REPOS} --max-sp-per-file {DESIGN_MAX_SP_PER_FILE} --hints {ADD_WORK}/hints.json` → `ADD_SCAN`
   - 終了コードが 0 でなければ stderr を示し、`PROPAGATION_NOTE` に「⚠️ CRS に足した SP の下流への派生を行えませんでした: {stderr}」と書いて、手順 A2〜A6 を飛ばす
   - `ADD_ASK` = `ADD_SCAN.chd` の SP、`ADD_SCAN.tsp` の SP、`ADD_SCAN.code` の SP（`ASK_DEFERRED` が `false` かつ `CAN_DEFER` が `true` なら、`deferred: true` の SP と `deferred_sp_ids` の SP を除く）。`ADD_SCAN.code` のうち `code:{repo}` を工程が作り直す repo の SP は `ADD_ASK` に入れない（手順 A5 で扱う）
   `INCLUDE_ADDITIONS` が `false` なら `ADD_ASK` = 空。
   `DELETION_ASK` が false で `ADD_ASK` が空で `REW_ASK` が空なら、尋ねずに手順7 へ進む（`STEP_NUM` が `7` なら先に手順 A5 の `superseded` の記録だけを行う）。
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
   - CHD に入れると続くこと: TM に行を足す。TSP がある repo は TSP にテストケースを足す。`CODE_STARTED` が true なら、`code:{repo}` を工程が作り直さない repo では、その SP のコードを書く（CR の作業ブランチと確かめられなければ人が書く）
   - TSP に無い SP（`ADD_SCAN.tsp`）: repo ごとの SP
   - コードが未実装の SP（`ADD_SCAN.code`。`code:{repo}` を工程が作り直す repo は示さない）: repo ごとの SP

   **書き換えた SP**（`REW_ASK` が空でないとき）:
   - SP ごとにまとめて示す（下流ごとに繰り返さない）: ID・タイトル、記録の本文 → 今の本文（`versions` の `diff`。下流によって記録の本文が違えば、本文ごとに下流を並べる）、下流ごとの場所（`places`。例: `chd:repo-b` のファイルの §3・§4 の行、`tsp:repo-a` の §4.1 の行と TC、`code:repo-b` の変更ファイル・シンボル）。`cross_unconfirmed` にもある SP には「cross DSN では『及ぶと確認できず』（{note}）」と添える
   - 「AI に直させる」を選ぶと、CHD・TSP・工程7 より後のコード（cross の CHD・TSP を含む）を AI が直し、AI レビューにかけると伝える（人のレビューはやり直さない）。リポジトリ間の構成（`IS_MULTI` で cross DSN がある）なら、リポジトリ間のインタフェースに及ぶかを AI がまとめ、cross DSN を直すかを先に尋ねると伝える。repo の DSN は AI では直さないので、repo の DSN の下流は直接直すか、工程5 をやり直すよう伝える（`/xddp-revise {CR} {arch|design|test}` は、その成果物のレビューファイルに未対応の指摘があるとそれだけを反映するので、レビューファイルが無いときに直す内容を伝えて使えます）
   - 答えは SP ごとに1つ（下流ごとに分けて答えてもよい）: 「AI に直させる」（その SP の下流に AI が直せる下流があるか、`IS_MULTI` で `{CR_PATH}/05_architecture/cross/DSN-{CR}-cross.md` があるときだけ。AI が直せる下流は `dsn:cross`・`chd:*`・`tsp:*`・`code:*` で、工程が作り直す下流を除く。repo の DSN の下流には効かない）、「直した（記録を今の本文にする）」、「直す必要はない（記録を今の本文にし、AI レビュアーに人の決定として伝える）」、`CAN_DEFER` が `true` なら「今は見送る」、`false` なら「工程を止める」。
     その SP に `dsn:{repo}` の下流があり「AI に直させる」を選んだときは、repo の DSN の下流の答えを別に尋ねる。`REVISE` = 「AI に直させる」を選んだ (下流, SP) の組（`dsn:{repo}` を除く）。`REV_SPS` = 「AI に直させる」を選んだ SP（AI が直せる下流が無い SP も入る）

   **見送りと停止:**
   - `CAN_DEFER` が `true` なら、消えた ID・足した SP ごとに「今は派生させない」も選べると伝える。
     - 見送った消えた ID（`DEFERRED_NOW`）があれば Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_dropped_refs.py defer --cr-path {CR_PATH} --ids {DEFERRED_NOW をカンマ区切り} --step {STEP_NUM} --today {TODAY}`、
       Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_progress.py history-add --cr-path {CR_PATH} --step {STEP_NUM} --text "CRS から消えた {DEFERRED_NOW を、で区切る} の下流への派生を見送った（{TODAY}）"`。`ASK_IDS` から見送った ID を除く
     - 見送った足した SP（`ADD_DEFERRED_NOW`）があれば Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_added_refs.py mark --cr-path {CR_PATH} --sp-ids {ADD_DEFERRED_NOW をカンマ区切り} --as deferred --step {STEP_NUM} --today {TODAY}`、
       Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_progress.py history-add --cr-path {CR_PATH} --step {STEP_NUM} --text "CRS に足した {ADD_DEFERRED_NOW を、で区切る} の下流への派生を見送った（{TODAY}）"`。`ADD_ASK` から見送った SP を除く
   - `CAN_DEFER` が `false` なら、「派生させる」か「工程を止める」を尋ねる（足した SP の担当の repo が決まらないときは、repo を選ぶか「CHD に入れない」か「工程を止める」）。止めるなら（消えた ID・足した SP・書き換えた SP のどれで選んでも）、`PROPAGATION_NOTE` に「CRS の変更（{ASK_IDS と ADD_ASK と REW_ASK の SP}）が下流に入っていないので工程を止めた」と書き、手順 R2・3 以降を行わずに返す（記録も見送りも書かない）。呼び出し元はそこで停止する
R2. 書き換えた SP の答えを記録する（手順4 の apply の成否に関わらず行う）。`REVISE` の (下流, SP) はここでは記録しない（手順 W1〜W8 で、直せたものと人が確かめたものだけ記録する）:
   - 「直した」と「直す必要はない」の (下流, SP) を、答えと下流ごとに Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_rewritten_refs.py record --cr-path {CR_PATH} --cr {CR} --consumer {下流} --sp-ids {SP をカンマ区切り} --step {STEP_NUM} --today {TODAY}`（`--from` を付けない。「直す必要はない」には ` --no-change` を足す。「直した」には足さない）
   - 見送った (下流, SP) を下流ごとに Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_rewritten_refs.py defer --cr-path {CR_PATH} --cr {CR} --consumer {下流} --sp-ids {SP をカンマ区切り} --step {STEP_NUM} --today {TODAY}`、
     Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_progress.py history-add --cr-path {CR_PATH} --step {STEP_NUM} --text "CRS で書き換えた {SP を、で区切る} の下流（{下流}）の確認を見送った（{TODAY}）"`
3. 「CHD に入れない」を選んだ SP があれば Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_added_refs.py mark --cr-path {CR_PATH} --sp-ids {その SP をカンマ区切り} --as not-needed --step {STEP_NUM} --today {TODAY}`。
4. `ASK_IDS` が空なら手順 4〜6 を飛ばして手順 A3 へ進む。
   人の答えを `{WORK}/decisions-{TODAY}.json` に Write する（`mkdir -p` は Write が行う）:
   `{"places": {"<shared の場所の key>": "remove-id" | "keep"}, "code": {"<コードの戻しの対象の key>": "revert" | "rewrite" | "human"}}`。
   Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_dropped_refs.py apply --cr-path {CR_PATH} --cr {CR} --repos {REPOS} --ids {ASK_IDS をカンマ区切り} --today {TODAY} --decisions {WORK}/decisions-{TODAY}.json`（`CODE_STARTED` なら ` --code-started` を足す）→ `APPLY`。
   終了コード ≠ 0 なら stderr を示し、`PROPAGATION_NOTE` に「⚠️ 下流への派生に失敗した（ファイルは書き換えていない）。CRS に足した SP の派生も行わなかった」と書いて手順 W1〜W8 へ進む（手順 A3〜A5 を行わない）。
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
   7. `CODE_STARTED` が true なら、`code:{repo}` を工程が作り直さない repo ごとに、CHD に入れた SP のうち、その repo の CHD §4 に変更ファイルが `-` でない行を持つものを Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_added_refs.py code-record --cr-path {CR_PATH} --repo {repo} --sp-ids {その SP をカンマ区切り} --today {TODAY}`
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
      （{CR_PATH}/07_coding/CODING-{CR}-{repo}.md があれば）CODING_MEMO: {CR_PATH}/07_coding/CODING-{CR}-{repo}.md
      ADD_SP_IDS: [{その repo の SP}]
      ```
   3. Read `~/.claude/skills/xddp-common/procedures/final-review-pass.md`, apply "## Final Review Pass" with:
      DOCUMENT_TYPE: TSP, TARGET_FILE: {TSP_OUTPUT_FILE},
      REFERENCE_FILES: [{CHD_CONTENT_FILES を展開}, {CRS_FILE}, （SPO があれば）その SPO, （{REQ_FILE} があれば）{REQ_FILE}, （{CR_PATH}/07_coding/CODING-{CR}-{repo}.md があれば）{CR_PATH}/07_coding/CODING-{CR}-{repo}.md],
      REVIEW_ROUND: {last_round + 1}, OUTPUT_FILE: {CR_PATH}/09_test-spec/{repo}/review/09_test-spec-review.md,
      EXTRA_REVIEWER_PARAMS: MIN_COVERAGE: {MIN_COVERAGE}, TEST_COVERAGE_TARGET: {TEST_COVERAGE_TARGET}（工程9 の `STEP_LIGHT_REVIEW` が true なら LIGHT_REVIEW: `true` も）
   4. Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_rewritten_refs.py record --cr-path {CR_PATH} --cr {CR} --consumer tsp:{repo} --sp-ids {その repo の SP をカンマ区切り} --from chd:{repo} --step {STEP_NUM} --today {TODAY}`
   工程が作り直す repo では、CHD に入れた SP に §4 の変更ファイルの行（`-` でないもの）があれば、`code:{repo}` を `LEFT_TO_STEP` に入れる
A5. コード: `code:{repo}` を工程が作り直す repo では、`ADD_SCAN.code` の SP を repo ごとに Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_added_refs.py code-done --cr-path {CR_PATH} --repo {repo} --sp-ids {その SP をカンマ区切り} --state superseded --today {TODAY}` し、その repo は手順 A5 の残りを行わない（工程7 の本体が CHD 全体を実装する。手順 W1〜W8 は行う）。SP が1つでもあれば `code:{repo}` を `LEFT_TO_STEP` に入れる。
   それ以外の repo は、Read `{ADD_WORK}/code-pending.json`（無ければ飛ばす）。`state` が `pending` で、`ADD_ASK` に残った（見送っていない）SP を repo ごとにまとめる。repo ごとに:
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
**手順 W1〜W8: 書き換えた SP の下流を AI が直す**（`REV_SPS` が空なら飛ばす）。
   `R` = `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_rewritten_refs.py`。各 `R` には `--cr-path {CR_PATH}` を、`backup`・`tm-sync` 以外には `--cr {CR}` を、`record` には `--step {STEP_NUM} --today {TODAY}` を、`backup`・`tm-sync` には `--today {TODAY}` を付ける。
   `REV_DONE` = 記録を進める (下流, SP)、`REV_FAILED` = 直せなかった (下流, SP)。`REV_CROSS_PLAN`・`REV_CROSS_APPLIED`・`REV_CROSS_SKIPPED`・`REV_CROSS_IFS`・`REV_CROSS_REPOS` は空で始める。
   各 `R` が失敗したら ⚠️ とその stderr を `PROPAGATION_NOTE` に残して続ける（その下流は記録しない）。`backup` が失敗したときは、各手順の 1. のとおり書き換えをしない（退避の無い書き換えをしない）。
W1. リポジトリ間の約束への影響（`IS_MULTI` で `{CR_PATH}/05_architecture/cross/DSN-{CR}-cross.md` があるとき。無ければ手順 W3 へ。そのとき `REVISE` に `dsn:cross`・`chd:cross`・`tsp:cross` の組があれば、それらを `REV_FAILED` に入れ、`PROPAGATION_NOTE` に「cross DSN が無いので cross の下流は直していません」と書く）:
   1. `REV_SPS` の SP ごとに、次を読んで、その SP の書き換えがリポジトリ間のインタフェース（cross DSN の「3. インタフェース設計」の行、または新しく要るインタフェース）に及ぶかを判断する:
      記録の本文 → 今の本文の差分（`REW_SCAN` の `versions`）、`SP_ORIGINS` にあればその根拠、cross DSN の「3.」（「3.1」のその SP の扱いを含む。`及ぶと確認できず` でも、今の本文で判断し直す）「4.」、（あれば）`{CR_PATH}/06_design/cross/CHD-{CR}-cross.md` の「1. 実装依存関係」「2. インタフェース変更サマリ」、（あれば）`{CR_PATH}/04_specout/cross/SPO-{CR}-cross.md`、その SP の repo の CHD の場所（`places` の §3 の節・§4 の行）と、そのファイルの §6（インタフェース設計）
   2. SP ごとに次のどれかにまとめる: 「及ぶ」（変えるインタフェースごとに、追加・変更・削除、定義、提供・消費リポジトリ、実装順序の変化）、「及ぶと確認できなかった」（理由）、「判断できない」（理由と、人に確かめてほしいこと）。「及ばない」「影響なし」とは書かない
   3. まとめを示し、SP ごとに尋ねる: 「この内容で cross を直す」（「及ぶ」のときだけ）、「内容を書いて cross を直す」（人がインタフェースの変化を書く）、「cross は直さない」。`REV_CROSS_PLAN` = 直すと答えた SP とそのインタフェースの変化
   4. 「cross は直さない」と答えた SP は `R record --consumer dsn:cross --sp-ids {…} --no-change` し、cross の CHD があれば `R record --consumer chd:cross --sp-ids {…} --no-change`、`{CR_PATH}/09_test-spec/cross/TSP-{CR}-cross.md` があり `tsp:cross` を工程が作り直さなければ `R record --consumer tsp:cross --sp-ids {…} --no-change` もする（人が確かめたため。cross の TSP は cross の CHD のインタフェースから作るので、約束が変わらなければ直さない。`REVISE` に `dsn:cross`・`chd:cross`・`tsp:cross` があっても直さない）。`PROPAGATION_NOTE` に SP と AI のまとめを書く
W2. cross DSN と cross の CHD（`REV_CROSS_PLAN` が空でないとき）:
   1. `R backup --files 05_architecture/cross/DSN-{CR}-cross.md`（cross の CHD があれば `,06_design/cross/CHD-{CR}-cross.md` も）。
      失敗したら cross は直さず（2.〜5. を行わない）、`REV_CROSS_PLAN` の SP を (`dsn:cross`, SP)・（cross の CHD があれば）(`chd:cross`, SP)・（cross の TSP があり `tsp:cross` を工程が作り直さなければ）(`tsp:cross`, SP) として `REV_FAILED` に入れ、`PROPAGATION_NOTE` に「⚠️ cross DSN・cross の CHD・cross の TSP を直せなかった。人が直す内容: {REV_CROSS_PLAN}。cross DSN の「3.1」で、その SP の行を「扱う」に直してください（直さないと、次からは知らせるだけになることがあります）」と書いて手順 W3 へ
   2. cross DSN を直接直す（エージェントを使わない）:
      - 「3. インタフェース設計」の行を `REV_CROSS_PLAN` のとおり足す・直す・消す
      - 「3.1. SP との対応」の、`REV_CROSS_PLAN` の SP の行を `扱う` にし、関わるインタフェースを書く（行が無ければ足す。直さなかった変化があっても `扱う` にする）。CRS にあって表に無いほかの SP の行も足し、CRS に無い SP の行は消す。扱いを決められない SP は `扱う` にする
      - 提供・消費リポジトリが変われば「4. 実装依存順序」を直す。循環になるなら 4. は直さず、「6. 気づき・提案メモ」に書く
      - 「1. 概要」の検討の要旨・「5. リスクと軽減策」は変化が及ぶときだけ直す
      - `CROSS_RULEBOOK_CONTEXT` が空でなければ、そのインタフェース変更の規約に従う。`REV_REQ_CONSTRAINTS` が空でなければ、その中でインタフェースを決める（外れる変化は直さず、人の判断を求める）
      - 版数を 0.1 上げ、「7. 変更履歴」に「CRS で書き換えた {SP} に合わせてインタフェース設計を直した」の行を足す
      - 循環・REQ の制約条件のために直さなかった変化が1つでもある SP を `REV_CROSS_SKIPPED` とし、(`dsn:cross`, SP)・（cross の CHD があれば）(`chd:cross`, SP)・（cross の TSP があり `tsp:cross` を工程が作り直さなければ）(`tsp:cross`, SP) を `REV_FAILED` に入れる（直した分の変化は 3.〜5. に進める）。
        直さなかった変化は、`PROPAGATION_NOTE` に「⚠️ cross DSN に入れなかった変化: {SP} {インタフェース} {変化}（{理由}）」と1件ずつ書く
      - `REV_CROSS_APPLIED` = 実際に cross DSN に入れた変化（SP・インタフェースごと）
   3. Read `~/.claude/skills/xddp-common/procedures/final-review-pass.md`, apply "## Final Review Pass" with:
      DOCUMENT_TYPE: DSN, NEXT_DOCUMENT_TYPE: CHD, TARGET_FILE: {CR_PATH}/05_architecture/cross/DSN-{CR}-cross.md,
      REFERENCE_FILES: {CROSS_DSN_REVIEW_REFS}, REVIEW_ROUND: {last_round + 1},
      OUTPUT_FILE: {CR_PATH}/05_architecture/cross/review/05_architecture-cross-review.md。
      `REV_CROSS_PLAN` の SP のうち `REV_CROSS_SKIPPED` でないものを `REV_DONE` に入れて `R record --consumer dsn:cross --sp-ids {…}`（`--from` を付けない）
   4. cross の CHD があれば、工程6「## Step A-cross」と同じ規則で、直した cross DSN の「3.」「4.」から「1. 実装依存関係」「2. インタフェース変更サマリ」の、変えたインタフェースの行だけを作り直す（breaking は `CROSS_RULEBOOK_CONTEXT` の規約で決める）。版数を 0.1 上げ、「4. 変更履歴」に「CRS で書き換えた {SP} に合わせてインタフェース変更サマリを直した」の行を足す。
      Read `~/.claude/skills/xddp-common/procedures/final-review-pass.md`, apply "## Final Review Pass" with:
      DOCUMENT_TYPE: CHD, NEXT_DOCUMENT_TYPE: TSP, TARGET_FILE: {CR_PATH}/06_design/cross/CHD-{CR}-cross.md,
      REFERENCE_FILES: {CROSS_REVIEW_REFS}, REVIEW_ROUND: {last_round + 1},
      OUTPUT_FILE: {CR_PATH}/06_design/cross/review/06_design-cross-review.md。
      `REV_CROSS_PLAN` の SP のうち `REV_CROSS_SKIPPED` でないものを `REV_DONE` に入れて `R record --consumer chd:cross --sp-ids {…}`（`--from` を付けない）
   5. `REV_CROSS_IFS` = 変えたインタフェース（`REV_CROSS_APPLIED` のインタフェース）。`REV_CROSS_REPOS` = それらの提供・消費リポジトリ（変える前と後の両方）
W3. repo の CHD: repo ごとに、直すファイルを集める:
   - `REVISE` の `chd:{repo}` の SP の `places` のファイル（`REVISE_SP_IDS` を渡す）
   - repo が `REV_CROSS_REPOS` にあれば、その repo の `CHD_CONTENT_FILES` のうち `REV_CROSS_IFS` のインタフェースの名前を含むもの（Grep。名前を変えたインタフェースは、変える前と後の両方の名前で探す。`REVISE_INTERFACES` を渡す）
   `{CR_PATH}/06_design/{repo}/CHD-{CR}.md` が無い repo は扱わない（工程6 がこれから直した約束を読んで作る）。CHD のある `REV_CROSS_REPOS` の repo で名前を含むファイルが無ければ、その repo は約束の分を直さず、`PROPAGATION_NOTE` に「{repo} に {インタフェース} の設計がありません。CRS に SP を足すか確かめてください」と書く。直すファイルのある repo ごとに:
   1. 直すファイルとインデックス `06_design/{repo}/CHD-{CR}.md`（designer が「該当変更」を直す）をまとめて `R backup --files {それらをカンマ区切り}` → `backup` を `REV_BACKUP[repo]` とする。
      失敗したら、その repo の CHD は直さず、`REVISE` の (`chd:{repo}`, SP) を `REV_FAILED` に入れ、`REVISE_INTERFACES` で直すはずだったファイルとインタフェースを `PROPAGATION_NOTE` に ⚠️ で書く
   2. `RULEBOOK_CONTEXT`・`DESIGN_SPEC_PARAMS_BASE`・`DESIGN_RULES`・`STEP_LIGHT_DOC` を解決し、ファイルごとに **Agent tool** `subagent_type=xddp-designer-agent`（`xddp-common/SKILL.md`「## Agent Launch」に従う）:
      ```
      CR_NUMBER: {CR}
      TODAY: {TODAY}
      （STEP_LIGHT_DOC = true の場合のみ追加）LIGHT_DOC: true
      REPO_NAME: {repo}
      {DESIGN_SPEC_PARAMS_BASE を展開}
      TEMPLATE_FILE: ~/.claude/skills/xddp-06-design/templates/06_change-design-document-template.md
      OUTPUT_FILE: {そのファイル}
      INDEX_FILE: {CR_PATH}/06_design/{repo}/CHD-{CR}.md
      RULEBOOK_CONTEXT: {RULEBOOK_CONTEXT}
      （ADDITIONAL_REFS があれば）ADDITIONAL_REFS: {ADDITIONAL_REFS}
      DESIGN_TASK: {DESIGN_RULES}
      （そのファイルに場所がある REVISE の SP があれば）REVISE_SP_IDS: [{それら}]
      （同上）REVISE_HINTS: {SP ごとの記録の本文 → 今の本文の差分（REW_SCAN の versions）と、SP_ORIGINS にあればその根拠と、REV_CROSS_APPLIED にあればその SP の変化}
      （そのファイルが名前を含む REV_CROSS_IFS があれば）REVISE_INTERFACES: {インタフェースごとに「{名前} | {REV_CROSS_APPLIED の変化}」を1行ずつ}
      （同上）CROSS_CONTRACT: {CR_PATH}/05_architecture/cross/DSN-{CR}-cross.md
      ```
   3. `R chd-diff --repo {repo} --backup {REV_BACKUP[repo]} --sp-ids {REVISE の SP と、designer が REVISE_INTERFACES で直したと報告した SP をカンマ区切り}` → `REV_DIFF[repo]`
   4. 直したファイルごとに、手順 A3 の 6. と同じく `crs_ur_scope.py` と「## Final Review Pass」を行う
   5. `REVISE` の SP ごとに、すべてのファイルで「直した」か「直す必要がない」なら `REV_DONE` に (`chd:{repo}`, SP) を入れて `R record --consumer chd:{repo} --sp-ids {…}`。1つでも「直せなかった」なら `REV_FAILED` に入れる。
      「直す必要がない」だけの SP を `REV_NOCHANGE[repo]` とし、`PROPAGATION_NOTE` に SP と理由を書く。`REVISE_INTERFACES` だけで直した SP を `REV_IF_SPS[repo]` とする（記録しない。CRS が変わっていないため）
   6. 約束の外の変化: `REV_DIFF[repo].sec6` の行の変化のうち、名称が `REV_CROSS_IFS` に無く、リポジトリ間のものと判断した行（cross DSN の「3.」にある名前か、ほかの repo の CHD の §4・§6 に現れる名前）を、理由を添えて `PROPAGATION_NOTE` に「⚠️ cross の約束に無いリポジトリ間インタフェースの変化の可能性: {repo} {名称}（{理由}）」と書く（直さない）
W4. repo の TSP（`tsp:{repo}` を工程が作り直す repo では行わない。下の条件に当たる SP があった repo は、`tsp:{repo}` を `LEFT_TO_STEP` に入れる）: 次の SP を repo ごとにまとめる: `REVISE` の `tsp:{repo}` の SP と、手順 W3 で `chd:{repo}` が `REV_DONE` で `REV_NOCHANGE[repo]` でない SP と、`REV_IF_SPS[repo]` の SP（いずれも `TSP_OUTPUT_FILE` があり、その §4.1 か直した CHD の §7 にその SP の行があるもの）。
   `REV_NOCHANGE[repo]` の SP で `REVISE` に `tsp:{repo}` があるものは直さず、`R record --consumer tsp:{repo} --sp-ids {…} --from chd:{repo}`（`PROPAGATION_NOTE` に書く）。`chd:{repo}` が `REV_FAILED` の SP は直さない（`REVISE` に `tsp:{repo}` があれば `REV_FAILED` に入れる）。まとまりごとに:
   1. `TSP_OUTPUT_FILE`・`CHD_CONTENT_FILES`・`RULEBOOK_CONTEXT`・`STEP_LIGHT_REVIEW`（工程9）を解決し、`R backup --files {TSP_OUTPUT_FILE}`。失敗したらそのまとまりは直さず、その (`tsp:{repo}`, SP) を `REV_FAILED` に入れる（`REV_IF_SPS[repo]` の SP は `PROPAGATION_NOTE` に ⚠️ で書く）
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
      （{CR_PATH}/07_coding/CODING-{CR}-{repo}.md があれば）CODING_MEMO: {CR_PATH}/07_coding/CODING-{CR}-{repo}.md
      REVISE_SP_IDS: [{まとまりの SP}]
      ```
   3. 手順 A4 の 3. と同じく「## Final Review Pass」を行う
   4. 直せた SP のうち `REV_IF_SPS[repo]` でないものを `REV_DONE` に入れて `R record --consumer tsp:{repo} --sp-ids {…} --from chd:{repo}`。直せなかった SP は `REV_FAILED` に入れる
W5. cross の TSP（`tsp:cross` を工程が作り直すなら行わず、`REV_CROSS_IFS` が空でなければ `tsp:cross` を `LEFT_TO_STEP` に入れる。`{CR_PATH}/09_test-spec/cross/TSP-{CR}-cross.md` があり、`REV_CROSS_IFS` が空でないとき。cross の TSP は SP ではなくインタフェースで直す）:
   1. `R backup --files 09_test-spec/cross/TSP-{CR}-cross.md`。失敗したら直さず、`REV_CROSS_PLAN` の SP を (`tsp:cross`, SP) として `REV_FAILED` に入れ、`PROPAGATION_NOTE` に「⚠️ cross の TSP を直せなかった。人が直すインタフェース: {REV_CROSS_IFS}」と書く
   2. **Agent tool** `subagent_type=xddp-test-writer-agent`（`xddp-common/SKILL.md`「## Agent Launch」に従う）:
      ```
      CR_NUMBER: {CR}
      TODAY: {TODAY}
      MIN_COVERAGE: {MIN_COVERAGE}
      TEST_COVERAGE_TARGET: {TEST_COVERAGE_TARGET}
      CRS_FILE: {CRS_FILE}
      REQ_FILE: {REQ_FILE}
      REPO_NAME: cross
      RULEBOOK_CONTEXT: {CROSS_RULEBOOK_CONTEXT}
      CHD_FILES: [{CR_PATH}/06_design/cross/CHD-{CR}-cross.md]
      TEMPLATE_FILE: ~/.claude/skills/xddp-09-test/templates/09_test-specification-template.md
      OUTPUT_FILE: {CR_PATH}/09_test-spec/cross/TSP-{CR}-cross.md
      TEST_FRAMEWORK: {TEST_FRAMEWORK}
      TEST_FOCUS: |
        Focus on integration test cases that verify the inter-repo interface contract:
        - Each interface in "インタフェース変更サマリ" must have at least 1 happy-path TC and 1 error TC.
        - Verify consumer repos can receive and handle responses from provider repos correctly.
      REVISE_INTERFACES: {REV_CROSS_IFS}
      ```
   3. Read `~/.claude/skills/xddp-common/procedures/final-review-pass.md`, apply "## Final Review Pass" with:
      DOCUMENT_TYPE: TSP, TARGET_FILE: {CR_PATH}/09_test-spec/cross/TSP-{CR}-cross.md,
      REFERENCE_FILES: [{CR_PATH}/06_design/cross/CHD-{CR}-cross.md, {CRS_FILE}, （あれば）{CR_PATH}/04_specout/cross/SPO-{CR}-cross.md, （{REQ_FILE} があれば）{REQ_FILE}],
      REVIEW_ROUND: {last_round + 1}, OUTPUT_FILE: {CR_PATH}/09_test-spec/cross/review/09_test-spec-cross-review.md,
      EXTRA_REVIEWER_PARAMS: 手順 A4 の 3. と同じ
   4. test-writer がすべてのインタフェースを直せた（または直す TC が無いと報告した）ときだけ、`REV_CROSS_PLAN` の SP のうち `REV_CROSS_SKIPPED` でないものを `REV_DONE` に入れて `R record --consumer tsp:cross --sp-ids {…}`（`--from` を付けない）。
      1つでも直せなかったら、`REV_CROSS_PLAN` の SP（`REV_CROSS_SKIPPED` は既に入っている）を (`tsp:cross`, SP) として `REV_FAILED` に入れ、直せなかったインタフェースと理由を `PROPAGATION_NOTE` に ⚠️ で書く
W6. TM: 手順 W3 で CHD を直した SP（`REV_DONE` の `chd:*` で `REV_NOCHANGE` でないものと、`REV_IF_SPS` の SP）があれば `R tm-sync --repos {ADD_REPOS} --sp-ids {その SP をカンマ区切り}`
W7. コード（`CODE_STARTED` が true のとき。`code:{repo}` を工程が作り直す repo では行わない。下の条件に当たる SP があった repo は、`code:{repo}` を `LEFT_TO_STEP` に入れる）: 次の SP を repo ごとにまとめる: `REVISE` の `code:{repo}` の SP と、手順 W3 で `chd:{repo}` が `REV_DONE` で `REV_NOCHANGE[repo]` でない SP と `REV_IF_SPS[repo]` の SP のうち、`code:{repo}` の記録があり（`REW_WORK/records.json` の `consumers` にある）、`REV_DIFF[repo].sps` のその SP の `before_rows` か `after_rows` に変更ファイルが `-` でない行がある SP（§3 だけが変わり §4 の行が変わらない SP も入る）。
   `REV_NOCHANGE[repo]` の SP で `REVISE` に `code:{repo}` があるものは直さず、`R record --consumer code:{repo} --sp-ids {…} --from chd:{repo}`（`PROPAGATION_NOTE` に書く）。`chd:{repo}` が `REV_FAILED` の SP は直さない（`REVISE` に `code:{repo}` があれば `REV_FAILED` に入れる）。repo ごとに:
   1. 手順5 の 1.・2. で `BASE_COMMIT`・`ON_CR_BRANCH(repo)` を求める。`ON_CR_BRANCH(repo)` が false なら、SP と `REV_DIFF[repo]` の `dropped` を示して人が直すよう伝え、`REV_FAILED` に入れる
   2. true なら `RULEBOOK_CONTEXT`・`CHD_CONTENT_FILES`・`CODING_RULES` を解決し、**Agent tool** `subagent_type=xddp-coder-agent`（`xddp-common/SKILL.md`「## Agent Launch」に従う）:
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
      （基点を決められたときだけ）BASE_COMMIT: {BASE_COMMIT}
      REVISE_SP_IDS: [{その repo の SP}]
      REVISE_DROPPED: {REV_DIFF[repo] のその SP の dropped（変更ファイル・変更シンボル・種別・変更の内容）}
      ```
   3. 直せた SP のうち `REV_IF_SPS[repo]` でないものを `REV_DONE` に入れて `R record --consumer code:{repo} --sp-ids {…} --from chd:{repo}`。直せなかった SP・戻せなかったシンボルは `REV_FAILED` に入れ（`REV_IF_SPS[repo]` の SP は `PROPAGATION_NOTE` に ⚠️ で書く）、人が直すよう伝える
   - コミットはしない（人が確かめてからコミットする）
W8. 直せなかった下流（`REV_FAILED` が空でなく `CAN_DEFER` が `false` のとき）: `REV_FAILED` を示し、(下流, SP) ごとに「人が直した（記録を今の本文にする）」「直す必要はない（記録を今の本文にし、AI レビュアーに人の決定として伝える）」「工程を止める」のどれかを尋ねる。
   「人が直した」は `R record --consumer {下流} --sp-ids {…}`、「直す必要はない」は `R record --consumer {下流} --sp-ids {…} --no-change`。「工程を止める」なら、`PROPAGATION_NOTE` に「CRS で書き換えた {SP} の下流（{下流}）を直せなかったので工程を止めた」と書き、手順7 の残りを書いて返す（呼び出し元はそこで停止する）。
   `CAN_DEFER` が `true` なら尋ねない（次の呼び出しでまた挙がる。cross の下流は、cross DSN の「3.1」で「扱う」でない SP だと挙がらないことがあるので、手順 W2 の 1.・2.、W5 の 1.・4. の ⚠️ で直す内容を示す）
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
   - `REW_SCAN.cross_unconfirmed` の (下流, SP) のうち、SP が `REV_SPS` に無いもの: 下流ごとに Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_rewritten_refs.py record --cr-path {CR_PATH} --cr {CR} --consumer {その下流} --sp-ids {SP をカンマ区切り} --unconfirmed --step {STEP_NUM} --today {TODAY}`。SP ごとに「CRS で書き換わったが、cross DSN の「3.1」で「及ぶと確認できず」としているので、{下流} を直すかは尋ねていない: {SP}（理由: {note}。変わった所: {diff}）。及ぶなら、cross DSN の「3.1」のその行を「扱う」に直してください。次の工程の始めか `/xddp-feedback {CR} design` で、cross の成果物を直すかを尋ねます」と書く
   - `crs_rewritten_refs.py` の `record`・`defer`・`origins` が失敗したときは ⚠️ とその stderr（工程は止めない）
   - AI に直させた SP と、下流ごとの結果（直した・直す必要がないとされた〔理由〕・直せなかった）、退避先、レビューの結果
   - 手順 W1 の AI のまとめと人の答え（cross を直さないとした SP を含む）
   - 手順 W2 で cross DSN を直したときは「repo の DSN は直していません。cross DSN の約束と食い違っていないか確かめてください」
   - 手順 W3 で設計の無い repo（SP を足すか確かめる）と、約束の外のリポジトリ間インタフェースの変化の可能性
   - 手順 W3 で §4 の行が変わったときは「`/xddp-06-design {CR} regression` で一緒に直す候補・回帰の範囲をやり直してください」
   - 手順 W7 でコードを直したときは「`/xddp-08-verify {CR}` で静的検証をやり直してください。工程10 を行っていれば `/xddp-10-test-run {CR}` でテストをやり直してください」
   - 手順 W1〜W8 で DSN・CHD・TSP を直したときは「DSN・CHD・TSP の人のレビューはやり直していません」

   `REMAINING_DROPPED_IDS` = `SCAN.actions` のうち `kept`・`mention` の場所、見送り中（`deferred: true` で今回 `ASK_IDS` に入らなかった、または今回見送った）の場所、`APPLY.kept` の場所の `ids` を合わせたもの。
   Return `PROPAGATION_NOTE`, `REMAINING_DROPPED_IDS`, `LEFT_TO_STEP`.
