---
name: xddp-feedback
description: XDDP 上位反映: arch/design/test/code 成果物の現在の内容（人が直接編集した内容、/xddp-sync-design 適用後の最新状態、または人がコードを直接修正した内容）を変更要求仕様書（CRS）に反映する。code の場合はコード差分から該当CHDバッチファイルを先に同期してから反映する。「上位仕様書に反映して」「CRSにフィードバックして」「コード修正をCHDに反映して」などで起動する。
argument-hint: "[CR番号] arch|design|test|code [repo名]"
hooks:
  PostToolUse:
    - matcher: "Bash"
      hooks:
        - type: command
          command: 'PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-feedback/scripts/feedback_guard.py'
  PostToolUseFailure:
    - matcher: "Bash"
      hooks:
        - type: command
          command: 'PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-feedback/scripts/feedback_guard.py'
  PreToolUse:
    - matcher: "Edit|Write|Agent"
      hooks:
        - type: command
          command: 'PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-feedback/scripts/feedback_guard.py'
  Stop:
    - hooks:
        - type: command
          command: 'PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-feedback/scripts/feedback_guard.py'
  UserPromptSubmit:
    - hooks:
        - type: command
          command: 'PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-feedback/scripts/feedback_guard.py'
---

You are executing **XDDP Feedback — Reflect Manually-Edited Artifacts Back to CRS**.

> This is an opt-in, on-demand command. It is NOT meant to run after every `/xddp-review` —
> only when the human has decided that accumulated manual edits are ready to be pushed
> upstream. Extract candidates, then let the human exclude any that shouldn't be reflected.
> For `DOC_TYPE: code`, the human has just fixed code directly (including bug fixes made while
> debugging a test failure) — this command first syncs the affected CHD batch file(s) from the
> code diff, then reuses the same CRS-feedback flow as `design`.

**Arguments:** $ARGUMENTS = [CR_NUMBER] (optional) DOC_TYPE [repo]
- DOC_TYPE: `arch` | `design` | `test` | `code`（省略時はユーザーに確認）
- repo（省略可）: 省略時は
  `AFFECTED_REPOS`（マルチリポジトリの場合は全リポジトリ）を対象に一括処理する
  （`xddp-05-arch`/`xddp-06-design` の Step C が per-repo + cross を1つの `FEEDBACK_ITEMS`
  に統合する設計と同一。単一のCR実行で複数repoの反映漏れをまとめて拾えるようにするため）。
  指定時はそのrepoのみに絞り込む。

---

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## CR Resolution" with $ARGUMENTS
  → let `CR`, `REST_ARGS`.
Let `DOC_TYPE` = first token of `REST_ARGS`. If omitted: ask the user.
If `DOC_TYPE` が `arch` / `design` / `test` / `code` のいずれでもない場合: report error
  `"DOC_TYPE '{DOC_TYPE}' は不正です。arch / design / test / code のいずれかを指定してください。"`
  and stop.（`REPO_ARG` の不正値エラー〔後述〕と対称。不正値が「工程未実施」という誤解を招く
  エラーに落ちるのを防ぐ）
Let `REPO_ARG` = second token of `REST_ARGS`（`DOC_TYPE` の次のトークン）。存在しない場合は空文字。
Let `TODAY` = today's date.
(xddp.config.md lookup done in xddp-common/SKILL.md; reuse WORKSPACE_ROOT, XDDP_DIR, REPOS_MAP, REPOS_KEYS, IS_MULTI.)
Let `CR_PATH` = `{WORKSPACE_ROOT}/{XDDP_DIR}/{CR}`.

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Resolve Affected Repos" with:
  REPOS_KEYS: {REPOS_KEYS}, IS_MULTI: {IS_MULTI}, CR_PATH: {CR_PATH}, FILTER_BY_SPO: false
→ let `AFFECTED_REPOS`（この時点では `REPOS_KEYS` の全コピー。`xddp-common`「## Resolve Affected
  Repos」自体は `repo` を Input として受け取らない設計のため、絞り込みは呼び出し元である
  本スキル側で以下のとおり明示的に行う）。

If `REPO_ARG` is non-empty:
  If `REPO_ARG` not in `REPOS_KEYS`: report error
    `"指定された repo '{REPO_ARG}' は xddp.config.md の REPOS: に存在しません。有効な repo: {REPOS_KEYS}"`
    and stop.
  Else: overwrite `AFFECTED_REPOS` = `[REPO_ARG]`（単一要素に絞り込む）。
Else: `AFFECTED_REPOS` はそのまま（全リポジトリ）を使う。

`DOC_TYPE = code` の場合、cross/ は対象外とする（コード変更は個別リポジトリに対して行われるもので
あり、cross/ は仮想リポジトリのためgit diffの対象にならない。`xddp-sync-design/SKILL.md` がそもそも
cross/を扱わない設計であるのと同一方針）。`HAS_CROSS` 判定・cross処理は `DOC_TYPE = code` の
分岐では一切行わない。

## Step 1: Resolve target files per DOC_TYPE

`DOC_TYPE = code` の場合は本Stepのテーブルを使わず「## Step 1-code」を適用する（TARGET_FILEが
静的パスではなくgit diffから動的に決定されるため、テーブル形式の解決ロジックとは構造が異なる）。
`arch` / `design` / `test` は以下のテーブルの通り。

For each `{repo}` in `AFFECTED_REPOS`:

| DOC_TYPE | TARGET_FILES（{repo}） | cross（HAS_CROSSの場合のみ追加） |
|---|---|---|
| `arch` | Read `~/.claude/skills/xddp-common/procedures/resolve-latest-dsn.md`, apply "## Resolve Latest DSN" with: `CR_PATH: {CR_PATH}, REPO_NAME: {repo}, CR: {CR}` → `LATEST_DSN_FILE` が空でなければそのファイル（`/xddp-sync-design` 適用後の最新状態を優先）。空の場合: `{CR_PATH}/05_architecture/{repo}/DSN-{CR}-comparison.md`（存在すれば）または `{CR_PATH}/05_architecture/{repo}/DSN-{CR}-approach-A.md` | `{CR_PATH}/05_architecture/cross/DSN-{CR}-cross.md` |
| `design` | Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Discover CHD Files" with: `CR_PATH: {CR_PATH}, REPO_NAME: {repo}, CR: {CR}` → let `CHD_CONTENT_FILES`（全UR内容ファイル。`xddp-06-design/SKILL.md`「## Step C': Generate Traceability Matrix (TM)」冒頭の `Discover CHD Files` 呼び出しと同一の呼び出し規約） | `{CR_PATH}/06_design/cross/CHD-{CR}-cross.md` |
| `test` | `{CR_PATH}/09_test-spec/{repo}/TSP-{CR}.md` | `{CR_PATH}/09_test-spec/cross/TSP-{CR}-cross.md` |

HAS_CROSS 判定: Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Resolve HAS_CROSS" with
  IS_MULTI: {IS_MULTI}, ARTIFACT_PATH: {DOC_TYPE に対応する cross ファイルパス}
→ let `HAS_CROSS`.

いずれの TARGET_FILE も存在しない場合: 該当工程が未実施であることを報告し停止する。

## Step 1-code: Sync CHD from code diff (DOC_TYPE = code only)

このStepは `DOC_TYPE = code` の場合のみ実行し、完了後は「## Step 2」（design と同一の抽出ロジック。`UNSTATED_ITEMS` が加わることを除く）
に合流する。それ以外の `DOC_TYPE` はこのStep全体をスキップする。

### Step 1-code-a: Collect code diff

Let `CHANGED_FILES_MAP` = {}（repo → 変更ファイル一覧）, `REPO_DIFF_MAP` = {}（repo → ファイルごとの差分）,
`ASSIGN_MAP` = {}（repo → `assign` の `items`）, `RENAMES_MAP` = {}（repo → `assign` の `renames`）,
`RENAMED_MAP` = {}（repo → §4 の名前を直す組）, `COLLECT_NOTE` = 空。

For each `{repo}` in `AFFECTED_REPOS`:
1. CHD へ戻す候補: Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/chd_scope_check.py assign --cr-path {CR_PATH} --cr {CR} --repo {repo}`
   → `base`, `ASSIGN_MAP[{repo}]` = `items`, `RENAMES_MAP[{repo}]` = `renames`（JSON の形はスクリプトの docstring を参照）。
   - 終了コードが 0 でない: `base` = null、`ASSIGN_MAP`・`RENAMES_MAP` は空とし、`COLLECT_NOTE` に `⚠️ {repo}: CHD に無いファイルを確かめられませんでした（{stderr}）` と足す。
   - `known` が false で `reason` が `no_chd` でない: `COLLECT_NOTE` に `⚠️ {repo}: コーディングメモに書かれたファイルだけを候補にしました（{reason}）` と足す。
2. まだコミットしていない変更: Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_vcs.py changed-files --repo {REPOS_MAP[{repo}]} --vcs-type {VCS_TYPE} --since HEAD --ignore-path {WORKSPACE_ROOT}/{XDDP_DIR} --ignore-path {WORKSPACE_ROOT}/{DOCS_DIR}` → `files`
   - 終了コードが 0 でない、または `known` が false: `files` は空とし、`COLLECT_NOTE` に `⚠️ {repo}: コミットしていない変更を確かめられませんでした` と足す（stderr があれば添える）。
3. `CHANGED_FILES_MAP[{repo}]` = `files` と、`ASSIGN_MAP[{repo}]` の `file` を合わせたもの（重複は除く）。
   `RENAMED_MAP[{repo}]` = `RENAMES_MAP[{repo}]` のうち、`chds` が空でなく、`file`（新しい名前）が `CHANGED_FILES_MAP[{repo}]` にある組。その `old` も `CHANGED_FILES_MAP[{repo}]` に足す（§4 は元の名前で書かれているため）。
4. `REPO_DIFF_MAP[{repo}]` = `CHANGED_FILES_MAP[{repo}]` のファイルごとに、次の結果:
   `git --literal-pathspecs -C {REPOS_MAP[{repo}]} diff --relative {基点} -- {ファイル}`
   - 基点は、`base` があれば `base`、無ければ `HEAD`。どのファイルも同じにする（HEAD からの差分だけでは、コミット済みの変更が見えないため）。
   - `base` からの差分が空なら、`HEAD` からの差分を取る。
   - `RENAMED_MAP[{repo}]` の組は、`old` と `file` を1回の `diff` に並べて渡す。`ASSIGN_MAP[{repo}]` の `old` がある候補も同じ。
   - 差分を取れないもの（`git add` していない新しいファイル、どちらの基点でも差分が空のもの、`VCS_TYPE: none`、`diff` の失敗）は、差分の代わりに「差分なし（全文を読む）」とする。

手順 1・2・4 のどれが失敗しても止めず、得られたもので続ける。`COLLECT_NOTE` が空でなければ示す（Step 8 でも示す）。

Let `AFFECTED_REPOS` = `{repo for repo in AFFECTED_REPOS if CHANGED_FILES_MAP[{repo}] is not empty}`
If `AFFECTED_REPOS` is empty:
  Report: "⚠️ いずれのリポジトリにも変更が検出されませんでした。"（`COLLECT_NOTE` があれば合わせて示す）
  Stop.

### Step 1-code-b: Map changed files to CHD batch files

Let `NORMALIZE(path)` = 本Step内でのみ使用する内部ヘルパー関数。次の順で正規化する:
  1. 先頭の `./` を除去する
  2. パス区切り文字を `/` に統一する
  3. 末尾のスラッシュを除去する
  4. `{REPOS_MAP[{repo}]}` を基点とした相対パスに変換する（絶対パス表記・リポジトリルート基点の
     相対パス表記など、記法の違いを吸収するため）
  5. 先頭の `{repo}/` を除いたファイルが `CHANGED_FILES_MAP[{repo}]` にあれば、除いた値にする
変更ファイルとCHD Section 4「変更ファイル」列の突合は、素の文字列一致ではなくこの正規化後の値で行う。
相対パス基点の違いや先頭`./`の有無による偽陰性を防ぐ。

For each `{repo}` in `AFFECTED_REPOS`:
  Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Discover CHD Files" with:
    CR_PATH: {CR_PATH}, REPO_NAME: {repo}, CR: {CR}
  → let `ALL_CHD_FILES`.
  If `ALL_CHD_FILES` is empty:
    Report: "⚠️ {repo}: CHDが見つかりません。先に /xddp-06-design {CR} を実施してください。"
    Skip this repo（以降のStep 1-code-b2以降の対象から除く）.

  Let `AFFECTED_CHD_FILES_MAP[{repo}]` = []（このrepoで同期対象となるCHDバッチファイルのリスト）
  Let `UNMATCHED_FILES_MAP[{repo}]` = []（どのCHDにも対応しない変更ファイルのリスト。正規化一致・
    ベースファイル名一致のいずれも成立しなかったもの）
  Let `PROBABLE_MATCHES_MAP[{repo}]` = []（正規化後も完全一致しないが、ベースファイル名が一致した
    ため「候補」として人の確認を要する変更ファイルのリスト。各要素は `{cf, 候補CHDファイル一覧}`）
  Let `ADDED_FILES_MAP[{repo}]` = {}（CHDファイル → §4 に行を足すファイルの一覧）
  Let `CONFIRMED_PROBABLE_MAP[{repo}]` = {}（CHDファイル → §4 の行を直すと決まったファイルの一覧）
  Let `ASK_FILES_MAP[{repo}]` = []（戻す先を人に尋ねる候補のリスト）

  Let `NORMALIZED_CHANGED_SET` = `CHANGED_FILES_MAP[{repo}]` の各要素を `NORMALIZE()` した集合。

  For each `{file}` in `ALL_CHD_FILES`:
    Read `{file}` Section 4（SP→変更ファイル→変更シンボル）。「変更ファイル」列の値を `NORMALIZE()`
    した集合として抽出する。
    If この集合と `NORMALIZED_CHANGED_SET` に1件以上の重複がある:
      Append `{file}` to `AFFECTED_CHD_FILES_MAP[{repo}]`.

  **Assign candidates:** For each `{item}` in `ASSIGN_MAP[{repo}]`, for each `{target}` in its `targets`（`{chd}` = `target.chd` と同じファイルの `ALL_CHD_FILES` の要素）:
  | `target.missing_sps` | 扱い |
  |---|---|
  | 空 | §4 に行がある。上の突き合わせの結果によらず、`{chd}` を `AFFECTED_CHD_FILES_MAP[{repo}]` に、ファイル（`RENAMED_MAP[{repo}]` の組で `chds` に `{chd}` があるものは `old`）を `CONFIRMED_PROBABLE_MAP[{repo}][{chd}]` に足す |
  | あり、`item.test` が false | `{file, old, change, missing_sps, reason}` を `ADDED_FILES_MAP[{repo}][{chd}]` に足し、`{chd}` を `AFFECTED_CHD_FILES_MAP[{repo}]` に足す |
  | あり、`item.test` が true | `{item}` を `ASK_FILES_MAP[{repo}]` に足す |

  `targets` が空の `{item}` と、`unresolved_sps` がある `{item}` も `ASK_FILES_MAP[{repo}]` に足す（同じ `{item}` は1回だけ）。

  For each `{cf}` in `CHANGED_FILES_MAP[{repo}]`, except:
    - `ASSIGN_MAP[{repo}]` の `file`・`old`（上で割り当てたか、`ASK_FILES_MAP` に入れた）
    - `RENAMED_MAP[{repo}]` の `file`（`old` が §4 に当たるので、尋ねずに行を直す）
    - `RENAMES_MAP[{repo}]` の全部の組の `old` のうち、どの §4 にも無いもの（新しい名前と同じ1つの変更なので、別に尋ねない）
  do:
    If `NORMALIZE({cf})` がいずれの `ALL_CHD_FILES` の正規化済みSection 4 集合にも出現しない:
      **フォールバック:** `{cf}` のベースファイル名（パス区切りの最後の
      要素）が、いずれかの `ALL_CHD_FILES` のSection 4記載パスのベースファイル名と一致するか確認する。
      If 一致する候補が1件以上ある:
        Append `{cf, 一致した候補CHDファイル一覧}` to `PROBABLE_MATCHES_MAP[{repo}]`
        （`AFFECTED_CHD_FILES_MAP` へは自動追加しない。誤って本文と無関係な同名ファイルを採用する
        リスクを避けるため、Step 1-code-b2 で人に確認を求める）。
      Else:
        Append `{cf}` to `UNMATCHED_FILES_MAP[{repo}]`.

  If `AFFECTED_CHD_FILES_MAP[{repo}]`・`ASK_FILES_MAP[{repo}]`・`PROBABLE_MATCHES_MAP[{repo}]`・`UNMATCHED_FILES_MAP[{repo}]` がすべて空:
    Skip this repo（以降のStep 1-code-b2以降の対象から除く）.

If 全repoで上の4つがすべて空:
  Report: "⚠️ 変更ファイルに対応するCHDエントリが見つかりませんでした。同期対象がありません。"（`COLLECT_NOTE` があれば合わせて示す）
  Stop.

### Step 1-code-b2: Ask where to write back

`ASK_FILES_MAP`・`PROBABLE_MATCHES_MAP`・`UNMATCHED_FILES_MAP` が全repoで空なら、このStepを
スキップし、直接 Step 1-code-b3 へ進む。

3つの全ファイルを1つの表で示し、1回で尋ねる:
| # | repo | 変更ファイル（名前を変えたものは 元 → 新） | 理由（無ければ「記録なし」） | メモの SP | ファイル名が一致した候補の CHD | 当たりそうな SP と根拠 |
|---|------|------------|------|------|------|------|

「当たりそうな SP と根拠」は、コードと CRS を読んで、根拠を挙げられるものだけを書く。挙げられなければ「-」とする。決めるのは人とする。

Ask: ファイルごとに、次のどれにするかを番号で答えてもらう。
- **候補の CHD に含める**（ファイル名が一致した候補があるファイルだけ）
- **SP を指定する**: 指定した SP の設計として CHD に足す
- **新しい要求に当たる**: このコマンドでは CHD に足さない（先に CRS へ SP を足す）
- **戻さない**: CHD に足さない。§4 に別の SP の行が既にあるファイルでは、その行は更新する（足さないのは、新しい SP の行だけ）

答えごとの処理:
- 候補の CHD に含める: `CONFIRMED_PROBABLE_MAP[{repo}][{候補CHDファイル}]` に `{cf}` を足す。`{候補CHDファイル}` が `AFFECTED_CHD_FILES_MAP[{repo}]` に無ければ足す。
- SP を指定する: Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/chd_scope_check.py assign --cr-path {CR_PATH} --cr {CR} --repo {repo} --sp {ファイル}={SP-ID}[,{SP-ID}…]`（ファイルの数だけ `--sp` を繰り返す）
  → `items` を Step 1-code-b の「Assign candidates」の表と同じに扱う。ただし `item.test` が true でも、尋ねずに足す。そのファイルの指定された SP を `HUMAN_SPS[{repo}][{ファイル}]` に残す。
  - `unresolved_sps` があれば「{SP} はどの CHD の §4 にもありません。CRS にある SP なら、先に `/xddp-06-design {CR}` で設計に入れてください」と伝え、そのファイルだけもう一度尋ねる。
  - 終了コードが 0 でなければ stderr を示し、そのファイルだけもう一度尋ねる。
- 新しい要求に当たる: `NEW_REQ_FILES[{repo}]` に足す。
- 戻さない: `NOT_RETURNED_FILES[{repo}]` に足す。

`NEW_REQ_GUIDE`（`NEW_REQ_FILES` が空でないときに示す）:
> 新しい要求に当たる変更は、次の順で CRS・CHD に入れてください。
> 1. `{CR_PATH}/03_change-requirements/review/03_change-requirements-review.md` の「2. 指摘事項と対応内容」に、足す仕様を `⬜ 未対応` の行で足す
> 2. `/xddp-revise {CR} req` を実行する
> 3. その SP の設計が CHD に入った後に、`/xddp-feedback {CR} code` をもう一度実行する

答えの後、`AFFECTED_CHD_FILES_MAP` が全repoで空なら、`NOT_RETURNED_FILES`・`NEW_REQ_FILES` の一覧、`NEW_REQ_GUIDE`、`COLLECT_NOTE` を示して Stop.

### Step 1-code-b3: Scale warning

Let `TOTAL_AFFECTED_FILES` = 全repoの `AFFECTED_CHD_FILES_MAP[{repo}]` の合計件数
（Step 1-code-b2で追加された分も含む）。

If `TOTAL_AFFECTED_FILES > 5`（閾値。`xddp-06-design/SKILL.md` Step A-scale の
`TOTAL_SP_COUNT > 50` 警告と同一の「オーケストレーター側での事前警告」パターンを踏襲する）:
  Show: "⚠️ この変更は{TOTAL_AFFECTED_FILES}件のCHDバッチファイルにまたがります。"
  （repo・file の一覧を表示する）
  Ask: "まとめて同期しますか？（大規模な横断的修正の場合、個別に確認しながら進めることを推奨します）"
  If 続行しない: Report: "対象を絞り込んで再実行してください（例: repo引数を指定する、
    コミットを分割してから再実行する）。" Stop.
  If 続行する: そのまま Step 1-code-c へ進む。
Else: 警告なしでそのまま Step 1-code-c へ進む。

### Step 1-code-c: Regenerate affected CHD batch files（ステージングファイルへ書き込み）

対象ファイルへの直接上書きは行わず、`{file}.pending`
（元のファイル名全体に `.pending` を付与したパス。例: `CHD-{CR}-UR-01.md` → `CHD-{CR}-UR-01.md.pending`）
という一時ステージングファイルに書き込む。`xddp-common`「## Discover CHD Files」は
`CHD-{CR}.md` インデックスの「## 2. UR別ファイル一覧」テーブルに登録されたパスのみを
`CHD_CONTENT_FILES` として返す方式であり（`*.md` グロブ走査ではない）、`.pending` ステージング
ファイルはこのインデックステーブルに登録されないため一切拾われない
— つまり、承認が確定するまで `07.code`・`09.test`・TM生成等の既存スキルからはこのステージング
ファイルは見えない。Step 1-code-e で人が承認した場合のみ、ステージングファイルの内容を対象
ファイルへ反映（コピー後にステージングファイルを削除）する。非承認の場合は対象ファイルを一切
変更せず、ステージングファイルは次回実行時の参考として残す（Step 1-code-e参照）。

For each `{repo}` in `AFFECTED_REPOS`（`AFFECTED_CHD_FILES_MAP[{repo}]` が非空のもののみ）:
  Read `~/.claude/skills/xddp-common/procedures/load-steering-context.md`, apply "## Load Steering Context" with:
    XDDP_DIR: {XDDP_DIR}, REPO_NAME: {repo}
  → let `RULEBOOK_CONTEXT`.

  For each `{file}` in `AFFECTED_CHD_FILES_MAP[{repo}]`:
    Let `PENDING_FILE` = `{file}.pending`
    Let `FILE_CHANGED_SET` = (`CHANGED_FILES_MAP[{repo}]` のうち `{file}` の正規化済みSection 4に
    出現するものの集合) ∪ (`CONFIRMED_PROBABLE_MAP[{repo}][{file}]`。Step 1-code-b2で人が確認した
    候補があれば含める)
    （このバッチファイルのスコープに関係する変更ファイルのみに絞り込む。1つの変更ファイルが
    複数のバッチファイルのSection 4にまたがる場合、該当する各バッチファイルの呼び出しにその都度
    含まれる — 1つの変更が複数SPにまたがる設計であるため二重処理ではなく正しい挙動）
    Let `FILE_DIFF` = `REPO_DIFF_MAP[{repo}]` から `FILE_CHANGED_SET` と `ADDED_FILES_MAP[{repo}][{file}]` のファイル
    （名前を変えたものは、元の名前と新しい名前の両方）に該当する部分のみ抽出

    **Agent tool** `subagent_type=xddp-chd-sync-agent`:
    ```
    CR_NUMBER: {CR}
    REPO_NAME: {repo}
    CURRENT_CHD_FILE: {file}
    CHANGED_FILES: {FILE_CHANGED_SET}
    ADDED_FILES: {ADDED_FILES_MAP[{repo}][{file}]}（空なら省略）
    RENAMED_FILES: {RENAMED_MAP[{repo}] のうち、`chds` に {file} がある組の `old` と `file`}（空なら省略）
    REPO_DIFF: {FILE_DIFF}
    CRS_FILE: {`{CR_PATH}/03_change-requirements/CRS-{CR}.md` if exists, else ""}
      （`xddp-sync-design/SKILL.md`「## Step 2: Collect code context」内 `CRS_FILE_MAP` と同一の
      存在チェック＋空文字フォールバック方式。`xddp-chd-sync-agent.md` の Inputs 説明・Process 4
      「If `CRS_FILE` is non-empty: read it」は非空/空の両方を前提とした契約であるため、
      呼び出し元もこれに合わせる）
    OUTPUT_FILE: {PENDING_FILE}（ステージングファイル。{file} 本体はStep 1-code-eの承認まで変更しない）
    REPORT_FILE: {CR_PATH}/06_design/{repo}/work/feedback-code/{file のファイル名}.report.json
    CHANGE_SUMMARY: {REST_ARGSに変更サマリの指定があれば使用。なければ `FILE_CHANGED_SET` と
      `ADDED_FILES` のファイルの一覧から自動生成（xddp-sync-design/SKILL.md「## Step 2: Collect code context」の
      `CHANGE_SUMMARY` 自動生成と同一方針）}
    RULEBOOK_CONTEXT: {RULEBOOK_CONTEXT}
    TODAY: {TODAY}
    ```

### Step 1-code-d: AI review of synced CHD

**レビューの準備:** `AFFECTED_REPOS` のすべての repo（`AFFECTED_CHD_FILES_MAP[{repo}]` が非空のもののみ）について、先に Run via Bash（repo ごとに1回）:
`PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-feedback/scripts/feedback_approval.py prepare --cr {CR} --cr-path {CR_PATH} --repo {repo} --file {file}`（`AFFECTED_CHD_FILES_MAP[{repo}]` のファイルの数だけ `--file` を繰り返す）
→ stdout の JSON の `chds`（`chd`・`ur_id`・`draft_review`・`round`）。`warnings` があれば ⚠️ で示す。
失敗したら stderr を示して停止する（CHD とレビューファイルは変わっていないので、直してから再実行できる）。

すべての repo の準備が終わったら、For each `{repo}`, for each `chds` の要素（`{file}` は `chd` のファイル）:
  Run via Bash（CRS 更新後に再実行される可能性があるため毎回再生成する）:
    `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_ur_scope.py --crs {CR_PATH}/03_change-requirements/CRS-{CR}.md --ur-id {ur_id} --out {CR_PATH}/06_design/{repo}/crs-scope-{ur_id}.md`
  → 失敗時（`ur_found: false` を含む）は工程を止めて人に報告する。

  Read `~/.claude/skills/xddp-common/procedures/invoke-reviewer.md`, apply "## Invoke Reviewer" with:
    DOCUMENT_TYPE: CHD, TARGET_FILE: {file}.pending,
    REFERENCE_FILES: [{file}（変更前の内容との比較用）, {CR_PATH}/06_design/{repo}/crs-scope-{ur_id}.md],
    REVIEW_ROUND: {round。null なら、`draft_review` の最後の回を読んで +1}, OUTPUT_FILE: {draft_review}
  （`draft_review` は正式なレビューファイルの写し。レビュアーは、前の回の指摘の行を引き継いで全文を書き直す。
  正式なレビューファイルは、承認されるまで変えない）

### Step 1-code-e: Human approval gate

**承認の画面を作る:** repo ごとに、Run via Bash:
`PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-feedback/scripts/feedback_approval.py screen --cr {CR} --cr-path {CR_PATH} --repo {repo} --file {file} --renamed '{old}={new}'`
（`--file` は `AFFECTED_CHD_FILES_MAP[{repo}]` のファイルの数だけ、`--renamed` は `RENAMED_MAP[{repo}]` の `old` と `file` の組の数だけ繰り返す。組が無ければ付けない）
- 「エージェントの報告を読めません」が出たら、その CHD の `{CR_PATH}/06_design/{repo}/work/feedback-code/{file のファイル名}.report.json` を Read する。JSON の書き方だけの誤りなら、内容を変えずに直して1回だけ実行し直す。
- 終了コードが 0 以外なら、1 の代わりに、stderr、`diff {file} {file}.pending` の §7 の部分、`.report.json` の中身を、そのまま示して続ける。

返答は次の順に書く:
1. stdout の全行（repo ごと）。言い換えない・縮めない・表に直さない・並べ替えない。人が先に答えていることも省かない（人はこの画面を見て承認するため）。
   コードブロックで囲まず、Markdown の本文として書く。出力が途中で切れていたら、`{CR_PATH}/06_design/{repo}/work/feedback-code/approval.md` を Read して示す
2. 下の「同期したファイル」
3. 気づいたことがあれば「**補足**」。1 と同じ内容は繰り返さない
4. 承認の質問（下の Ask）

**同期したファイル:**
| repo | 同期済みファイル（ステージング） | 足したファイル（SP） | レビュー判定 |
|------|--------------------------------|------------------|------------|
（`AFFECTED_REPOS` × `AFFECTED_CHD_FILES_MAP` ごとに repo / `{file}.pending` / xddp-chd-sync-agent が足したと報告したファイルと SP〔無ければ「-」〕 / `draft_review` の 🔴件数・🟡件数 を列挙）

次に当たるファイルがあれば、あわせて示す:
> ⚠️ {repo}: CHD に足していない変更ファイル
> - 「戻さない」を選んだもの: {NOT_RETURNED_FILES[{repo}]}
> - 「新しい要求に当たる」を選んだもの: {NEW_REQ_FILES[{repo}]}
> - xddp-chd-sync-agent が足さなかったもの: {ファイルと理由}

Ask: "上記のCHD同期内容（ステージングファイル）を承認しますか？承認するとステージングファイルの
内容が対象CHDファイルへ反映されます。"
If 承認:
  repo ごとに、Run via Bash:
  `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-feedback/scripts/feedback_approval.py approve --cr {CR} --cr-path {CR_PATH} --repo {repo} --file {承認された file}`（ファイルの数だけ `--file` を繰り返す）
  （`.pending` を CHD に反映し、案のレビューを正式なレビューファイルに移して、`.pending` を消す）
  stdout には、反映の結果と、確認項目の報告（直した番号・残っている矛盾・直し方の案内）が出る。その全行を、次に人の返事を待って終える返答（Step 3 の一覧・途中の質問）か、Step 8 の報告の、始めに示す。Step 1-code-e の画面と同じ決まりで示す（言い換えない・縮めない・コードブロックで囲まない）。ツールを呼ぶ前の途中の文では示さない。
  終了コードが 0 以外なら、stdout の全行と stderr（終わった CHD と残っている CHD）を示して停止する。原因を直した後、残っている CHD だけを `--file` に渡してやり直せることも伝える。
  やり直しが成功したら、先に終わった分も含む承認されたすべての CHD を対象に、下の「該当変更」の列の更新から続ける。
  一部だけ承認されたら、残りの CHD について、案（`{file}.pending`）と案のレビュー（`{draft_review}`）の場所を示す。
  For each 承認された `{file}`:
    xddp-chd-sync-agent の報告（`### Process` の手順8）に「該当変更」列の変更が必要との
    指摘があれば、CHD index file（`CHD-{CR}.md`、当該repo）の該当行を更新する
    （`xddp-06-design/SKILL.md`「## Step A: Generate per-repo Change Design Documents
    (UR×バッチ単位)」末尾の「該当変更」列自己申告更新規約を、承認後のこのタイミングで適用する）。
  **コーディングメモに反映の日付を書く:** repo ごとに、`ASSIGN_MAP[{repo}]` のファイルと `HUMAN_SPS[{repo}]` のファイルのうち、次のすべてに当たるものを選ぶ。
    - 戻す先の CHD がすべて承認された
    - 戻していない SP が残っていない（`HUMAN_SPS[{repo}]` にあるファイルは指定された SP で、ほかは `item.sps` で見る）
    - xddp-chd-sync-agent が「足さなかった」と報告していない
    - 「戻さない」「新しい要求に当たる」を選んでいない
  1件以上あれば Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/chd_scope_check.py mark-synced --cr-path {CR_PATH} --cr {CR} --repo {repo} --file {ファイル}`（複数なら `--file` を繰り返す）
  失敗したら stderr を ⚠️ で示して続ける（CHD への反映は終わっている）。`skipped` はメモに行が無いファイルなので、問題として扱わない。
  Let `TARGET_FILES` = `AFFECTED_CHD_FILES_MAP` の全repoの全ファイルの和集合
  （以降「## Step 2」の `DOC_TYPE = design` 相当の処理へ合流する。3.1 Step 2 の追記を参照）
If 非承認:
  対象CHDファイル本体（`{file}`）は変更しない。ステージングファイル（`{file}.pending`）は
  参考用として残す（次回 `/xddp-feedback {CR} code` 実行時、同一ファイルが再度対象になれば
  Step 1-code-cで上書きされる。手動で内容を確認・流用したい場合は `{file}.pending` を直接
  参照できる）。
  Report: "修正後に再度 `/xddp-feedback {CR} code` を実行してください。ステージングファイルは
  `{CR_PATH}/06_design/{repo}/` 配下に `.pending` として残っています。
  今回の案へのレビューは `{draft_review}` にあります。CHD と、`review/` のレビューファイルは変わっていません。"
  Stop.
（`xddp-sync-design/SKILL.md`「## Step 5: Report and request approval」と同一のUXパターンを
踏襲しつつ、対象ファイル本体への反映タイミングを承認後に遅らせている点が異なる —
ステージングファイル方式（本ファイル Step 1-code-c 参照）の核心）

## Step 2: Extract items not yet reflected in CRS

Let `FEEDBACK_STEP_NUM` = `5`（`DOC_TYPE` が `arch`）／`6b`（`design`・`code`）／`9`（`test`）。
Read `~/.claude/skills/xddp-common/procedures/propagate-crs-changes.md`, apply "## Propagate CRS Changes" with:
  CR: {CR}, CR_PATH: {CR_PATH}, TODAY: {TODAY}, REPOS_KEYS: {REPOS_KEYS}, IS_MULTI: {IS_MULTI}, REPOS_MAP: {REPOS_MAP},
  WORKSPACE_ROOT: {WORKSPACE_ROOT}, XDDP_DIR: {XDDP_DIR}, DOCS_DIR: {DOCS_DIR},
  VCS_TYPE: {VCS_TYPE}, VCS_BASE_BRANCH: {VCS_BASE_BRANCH}, VCS_AUTO_BRANCH: {VCS_AUTO_BRANCH}, VCS_BRANCH_PREFIX: {VCS_BRANCH_PREFIX},
  STEP_NUM: {FEEDBACK_STEP_NUM}, CAN_DEFER: true, ASK_DEFERRED: true, INCLUDE_ADDITIONS: false
→ let `PROPAGATION_NOTE_BEFORE`, `REMAINING_DROPPED_IDS`.
`TARGET_FILES` のうち、この手順で消えたファイルは除く。

Read all TARGET_FILES（per-repo + cross）と `{CR_PATH}/03_change-requirements/CRS-{CR}.md`。
`DOC_TYPE = code` の場合、`TARGET_FILES` は Step 1-code-e で確定した `TARGET_FILES`（cross は
含まない。Step 1-code-a参照）を用いる。

**スコープの違い（注意）:** `design` は当該repoのCHD全ファイル（`Discover CHD Files` が返す
`CHD_CONTENT_FILES` 全件）を走査するのに対し、`code` は今回のコード差分が実際に触れたCHD
バッチファイルのみが対象となる。そのため `/xddp-feedback {CR} code` を実行しても、今回のコード
変更と無関係な既存のCHD未反映項目（例: 別の機会に人手編集されたが未反映のまま残っている項目）は
拾われない。網羅的にCRS未反映項目を洗い出したい場合は別途 `/xddp-feedback {CR} design` を
実行すること。

**DOC_TYPE = arch / design / code の場合:**
`xddp-05-arch/SKILL.md` Step C・`xddp-06-design/SKILL.md` Step C と同一の抽出ロジックを適用する。
CRSにまだ反映されていない項目（新規制約・NF要求・I/F仕様・エラー条件・スコープ外化項目）を
`FEEDBACK_ITEMS` として抽出する。各アイテムは:
`種別: {追加UR/追加SR/追加SP/廃止SR/廃止SP} | 内容: ... | 根拠: DSN §X [{repo}][cross]`（DSN の項目）または `根拠: {CHD のファイル名} §X [{repo}]`（CHD の項目。`{CHD のファイル名}` はバッチファイルの実際の名前。例 `CHD-CR-2026-970-UR-001.md §3.2 [repo-a]`。cross/CHD の項目は `CHD-{CR}-cross.md §X [cross]`）
（`DOC_TYPE = code` の場合、根拠列は Step 1-codeで同期済みのCHD内容を指すため CHD の項目の書式を用いる。
Step 1-code自体でCHDが最新化されているため、抽出のしかたは `design` と同じ。下の `UNSTATED_ITEMS` だけが加わる）

`DOC_TYPE = code` の場合は、承認された CHD ごとに、`{CR_PATH}/06_design/{repo}/work/feedback-code/approval.json` の `chds` の `unstated` を `UNSTATED_ITEMS`、`contradicts` と `nothing_left` を `OPEN_CONFIRM_ITEMS` とする（`section` が §3 の節、`behavior` が動作）。
- その repo の `screen` が終了コード 0 以外だったときは、`approval.json` を使わず（前の回のものが残っていることがある）、CHD の `.report.json` から同じキーを読む。
- `report` が `ok` でない CHD と、`approval.json` を使わなかった CHD では、SP と矛盾する動作を除けていないことがある。その CHD から抽出した項目は候補に残し、Step 3 の一覧で「⚠️ SP と矛盾しないかを確かめられていません」と付ける。

さらに `UNSTATED_ITEMS` の動作をすべて `FEEDBACK_ITEMS` に入れる（要否を AI が判断して落とさない）。書式は次のとおり:
`種別: 追加SP | 内容: 既存の {SP-ID} に書き足す（新しい SP にしない）: {動作} | 根拠: {CHD のファイル名} §{§3 の節} [{repo}]`
- 上の抽出と同じ動作は1つにし、この書式を残す。根拠の CHD が違うものはまとめない（根拠から読める repo は1つだけのため）。
- `OPEN_CONFIRM_ITEMS` の「SP と矛盾」と同じ動作は、上の抽出で見つかっても `FEEDBACK_ITEMS` に入れない（誤ったコードに SP を合わせないため）。
- 今の CRS に無い SP（消えた SP）の動作は入れない。Step 8 で示す。

どの `DOC_TYPE` でも、`REMAINING_DROPPED_IDS` の ID を 追加UR/追加SR/追加SP にしない（CRS から消えた要素。戻すなら人が `/xddp-revise {CR} req` で戻す）。

**DOC_TYPE = test の場合（対象範囲を以下に限定する）:**
TSPの前提条件・期待値の記述から、**CRS（SP一覧）に明記されていない仕様レベルの要求・制約**
（＝CRSに新規SP/SRとして計上できるもの）が読み取れる場合のみ対象とする。
**通常のテストケース追加・境界値パターンの拡充など、既存仕様の範囲内のテスト精緻化は対象外。**
TSP §3.5（要求書のテスト要求）の TC は対象外とする（REQ のテスト要求は USDM の要求・仕様にしない。そこに書かれた振る舞いの要求の候補は、工程2の ANA §4 と §3 の「要確認」の行に挙がり、人が要求に上げるかを工程2で答える）。
各アイテムは arch/design と同一の種別のみを使う: `種別: {追加UR/追加SR/追加SP} | 内容: ... | 根拠: TSP §X [{repo}][cross]`

**スコープ外の明示:** TSPが明らかにする不足が「CRSのSPは十分だがCHDの確認項目の記載が
漏れているだけ」の場合（＝CRSレベルでは既存SPの範囲内、CHDレベルの記述漏れに過ぎない場合）は
本コマンドの対象外とする。「確認項目」（`06_change-design-document-template.md` の
「## 7. 確認項目（テスト観点）」見出し）はCHD固有の概念でありCRSのUSDM構造（UR/SR/SP）に
対応要素がないため、`種別: 追加確認項目` のような専用種別は設けない
（CHDへの反映は `/xddp-06-design` 実行中の人レビューゲートで人が直接追記するか、
`DOC_TYPE = code` によるコード起点の同期で行う。この2つの経路が揃ったため、CHDへの反映手段が
存在しないという初版時点の制約は本改訂で解消された）。

`FEEDBACK_ITEMS` が空の場合（`DOC_TYPE` で分岐する）:
- `DOC_TYPE` が `arch` または `test` の場合: 「反映すべき未反映項目は見つかりませんでした」と
  報告してコマンド全体を終了する（`PROPAGATION_NOTE_BEFORE` が空でなければ、それも示す）。
- `DOC_TYPE` が `design` または `code` の場合: 「CRSへ反映すべきテキスト形式の未反映項目は
  見つかりませんでした。CHD→TM再生成・CRS Section 3.1 の更新と、確認用の Excel・HTML の作り直しのみ実行します」と報告した上で、
  Step 3・Step 4・Step 7 をスキップし Step 5 へ直接進む（Step 6 は Step 5 の後に行う。Step 5 見出し「再生成・更新」と
  同じ表現に統一する — Step 5 は TM-{CR}.md の書き出し・CRS Section 3.1 の in-place 更新を伴う
  ファイル変更処理であり、「整合性チェックのみ」という表現は用語上ずれるため使わない）。
  これは `xddp-06-design/SKILL.md`「## Step C': Generate Traceability Matrix (TM)」が
  Step C の `DESIGN_FEEDBACK` 有無と無関係に常に実行される「無条件実行」の性質を再現するための
  分岐であり、CHD Section 4（SP→変更ファイル対応表）のみが人手更新（または`DOC_TYPE=code`による
  コード起点更新）されテキストレベルの新規制約がないケースでも TM再生成・CHD未対応SP警告等を
  見落とさないようにする。`code` を `design` と同一分岐にするのは、Step 1-code完了時点でCHDは
  常に最新化されており、Step 2以降の処理内容が、`UNSTATED_ITEMS` が加わることを除いて`design`と一致するため（3.1 Step 2冒頭の
  「DOC_TYPE = arch / design / code の場合」参照）。
  `DOC_TYPE = code` では、Step 5 の前に、Step 3 の `items` のコマンドを空の配列 `[]` で1回実行する（一覧への返事を待つ状態を解くため）。

## Step 3: Human confirmation gate

`FEEDBACK_ITEMS` があれば、必ず一覧を示して答えを待つ。Step 1-code-e の承認の答えは、「このままでよい」と書かれていても、この確認を兼ねない（人は、CRS に足す項目の一覧をまだ見ていない）。

**`DOC_TYPE = code` の場合:** `FEEDBACK_ITEMS` を `{CR_PATH}/03_change-requirements/work/feedback-items.json` に、次の形の配列で書く。
`[{"kind": "{種別}", "content": "{内容}", "basis": "{根拠}", "unstated": {UNSTATED_ITEMS から入れた項目なら true、ほかは false}, "note": "{付ける ⚠️ の文。無ければ省く}"}]`
Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-feedback/scripts/feedback_approval.py items --cr {CR} --cr-path {CR_PATH} --file {CR_PATH}/03_change-requirements/work/feedback-items.json`
stdout の全行（番号付きの一覧と尋ねる文）を、Step 1-code-e の画面と同じ決まりで示し、そこで返答を終える（選択式の質問ツールは使わず、文で尋ねる）。
終了コードが 0 以外なら、stderr のとおりに JSON を直してもう一度実行する。

**それ以外の場合:** `FEEDBACK_ITEMS` を番号付きで一覧表示する。

Ask: "以下の項目を CRS へ反映します。よろしいですか？（反映不要な項目があれば番号で除外を指示してください）"
（`xddp-revise/SKILL.md`「## 2. Load review items」内の確認プロンプトと同じUX）

除外指定があれば `FEEDBACK_ITEMS` から該当項目を除く。残りが空になった場合
（Step 2 の空判定と同一の理由・同一の分岐）:
- `DOC_TYPE` が `arch` または `test` の場合: 反映処理をスキップしコマンド全体を終了する（`PROPAGATION_NOTE_BEFORE` が空でなければ、それを示す）。
- `DOC_TYPE` が `design` または `code` の場合: 「CRSへ反映するテキスト形式の項目はすべて除外
  されました。CHD→TM再生成・CRS Section 3.1 の更新と、確認用の Excel・HTML の作り直しのみ実行します」と報告した上で、
  Step 4・Step 7 をスキップし Step 5 へ直接進む（Step 6 は Step 5 の後に行う。Step 2 側の早期終了分岐と同種の状態メッセージを
  出し、除外操作の結果として何が続行されるかを利用者に明示する。`code` を `design` と同一分岐に
  する理由はStep 2末尾の注記と同一）。

## Step 4: Feed into CRS

**Agent tool** `subagent_type=xddp-spec-writer-agent`:
```
CR_NUMBER: {CR}
MODE: update-design
CRS_FILE: {CR_PATH}/03_change-requirements/CRS-{CR}.md
DESIGN_FEEDBACK: {確認後の FEEDBACK_ITEMS}
TODAY: {TODAY}
AUTHOR_NOTE: {DOC_TYPE}成果物の人手修正内容を反映（xddp-feedback）
```

Read `~/.claude/skills/xddp-common/procedures/propagate-crs-changes.md`, apply "## Propagate CRS Changes" with:
  CR: {CR}, CR_PATH: {CR_PATH}, TODAY: {TODAY}, REPOS_KEYS: {REPOS_KEYS}, IS_MULTI: {IS_MULTI}, REPOS_MAP: {REPOS_MAP},
  WORKSPACE_ROOT: {WORKSPACE_ROOT}, XDDP_DIR: {XDDP_DIR}, DOCS_DIR: {DOCS_DIR},
  VCS_TYPE: {VCS_TYPE}, VCS_BASE_BRANCH: {VCS_BASE_BRANCH}, VCS_AUTO_BRANCH: {VCS_AUTO_BRANCH}, VCS_BRANCH_PREFIX: {VCS_BRANCH_PREFIX},
  STEP_NUM: {FEEDBACK_STEP_NUM}, CAN_DEFER: true, ASK_DEFERRED: false, INCLUDE_ADDITIONS: true
  ADDITION_HINTS: {`DOC_TYPE` が design・code なら、spec-writer の報告の「追加した要素」の SP ごとの根拠 `{CHD のファイル名} §X [{repo}]` から作った SP-ID → [{repo, file, section}]（cross の根拠は入れない）。arch・test・spec-writer を呼ばなかったときは空}
  SP_ORIGINS: {spec-writer の報告の「書き換えた要素」と「追加した要素」のうち SP の ID → 根拠（書かれたまま）。spec-writer を呼ばなかったとき・根拠が無いときは空}
  （`DOC_TYPE` が `code` のときだけ）SP_ORIGIN_CODE: true
→ let `PROPAGATION_NOTE`.

## Step 5: Regenerate TM（DOC_TYPE = design / code のみ）

**実行条件:** `DOC_TYPE = design` または `code` の場合、このステップは Step 2/Step 3 でテキスト
形式の `FEEDBACK_ITEMS` が空になった場合や Step 4 がスキップされた場合でも必ず実行する
（Step 2/Step 3 の分岐を参照）。TM再生成・CHD未対応SP警告等はCRSへのテキスト反映（Step 4）の
成否と無関係に独立して実行される、`xddp-06-design`「## Step C': Generate Traceability Matrix (TM)」
と同じ「無条件実行」の処理だからである。`code` の場合、Step 1-codeでCHD Section 4が更新されている
可能性が高く、TM再生成の実施価値は `design` の場合と同等以上に高い。

Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_rewritten_refs.py tm-sync --cr-path {CR_PATH} --cr {CR} --repos {REPOS_KEYS をカンマ区切り} --all --today {TODAY}`
（変更のあった repo だけに絞らない。TM の「1.」「2.」「3.」と、CRS の3.1 の「設計」「実装」を、CHD §4 から作り直す。テストケース列は残る。TM を自分で書き直さない）
- 終了コードが 0 以外なら、stderr を ⚠️ で示して Step 6 に進む（TM と CRS は変わっていない）。
- `missing` が true（TM がまだ無い）なら、`xddp-06-design/SKILL.md`「## Step C'」の、「For each `{repo}`」から「CRS TM Section 3.1 の「設計」「実装」列を更新する」までを行って TM を作る。`AFFECTED_REPOS` は `REPOS_KEYS` と読み替え、progress.md は更新しない。作ったら `TM_CREATED` = true とし、上のコマンドをもう一度実行して、下の3つを得る。
- 次は Step 8 の報告に入れる:
  - `no_design` があれば「⚠️ 以下のSPはCHDに対応する設計エントリが見つかりませんでした。CHD Section 4 を確認してください」と SP の一覧
  - `conflicts` があれば「⚠️ 同一ファイルを複数のSPが修正しています。修正箇所の競合がないか確認してください」と、repo・ファイル・SP の一覧
  - `unfinished_srs` があれば「⚠️ 実装ファイルが未確認のSRがあります」と SR の一覧

DOC_TYPE = arch / test の場合はこのステップをスキップする（`code` はスキップしない。上記実行条件参照）。

## Step 6: Regenerate CRS Excel

Step 4 または Step 5 で CRS が更新された場合に（Step 5 は `crs_changed` か `TM_CREATED` が true のとき）、Read `~/.claude/skills/xddp-common/procedures/regenerate-crs-excel.md`,
apply "## Regenerate CRS Excel" with: CR_PATH: {CR_PATH}, CR: {CR}

## Step 7: Follow-up AI review of updated CRS

Step 4 で CRS が更新された場合のみ実行する（Step 3 で全項目除外され `FEEDBACK_ITEMS` が空になった場合は
Step 4 自体がスキップされるため、Step 7 も実行しない。Step 5 だけが CRS を更新した場合も実行しない）。

Read `~/.claude/skills/xddp-common/procedures/invoke-reviewer.md`, apply "## Invoke Reviewer" with:
  DOCUMENT_TYPE: CRS, TARGET_FILE: {CR_PATH}/03_change-requirements/CRS-{CR}.md,
  REFERENCE_FILES: {CR_PATH}/01_requirements/ (直下の .md), {CR_PATH}/02_analysis/ANA-{CR}.md,
  REVIEW_ROUND: 1, OUTPUT_FILE: {CR_PATH}/03_change-requirements/review/03_change-requirements-review.md
（`/xddp-review {CR} req` と同一の出力先を再利用する。`NEXT_DOCUMENT_TYPE` はあえて渡さない:
`/xddp-review {CR} req` の `NEXT_DOCUMENT_TYPE: SPO` は
「次工程（specout）が受け取れる状態か」を確認するためのものだが、`xddp-feedback` が実行される
時点ではspecout以降の工程（specout/arch/design/test）は既に完了済みであり、今さらCRS→SPOの
受け取り可否を再チェックする意味がない。よってこの用途では `NEXT_DOCUMENT_TYPE` を省略する）

## Step 8: Report in Japanese

- `DOC_TYPE = code` の場合: Step 1-codeで同期したCHDファイル一覧（repo・file・レビュー判定）を
  最初に報告する。続けて、次のうちあるものを併記する:
  - CHD に足したファイル（CHD・SP）
  - 「戻さない」を選んだファイル（`NOT_RETURNED_FILES`）
  - 「新しい要求に当たる」を選んだファイル（`NEW_REQ_FILES`）と `NEW_REQ_GUIDE`
  - xddp-chd-sync-agent が足さなかったファイルと理由
  - 確認項目の報告: 承認の後、まだ示していなければ、`approve` の stdout の全行をこの報告の始めに示す。示していれば繰り返さず、場所（repo ごとの `{CR_PATH}/06_design/{repo}/work/feedback-code/final.md`）と、SP と矛盾したまま残っている確認項目の番号だけを示す。`approve` が報告を作れなかった CHD は、その `.report.json` の `contradicts`・`nothing_left` をそのまま示し、「⚠️ 確認項目の番号と直し方の案内を作れませんでした」と添える
  - `UNSTATED_ITEMS` のうち、CRS に反映したものと、除外して CHD にだけ残したもの。CRS から消えた SP のものは「⚠️ CRS に無い SP の動作のため、反映の候補にしていない」と示す
  - `COLLECT_NOTE`
- 反映した項目一覧（種別・内容・根拠）。Step 2/Step 3 で空になり Step 4 がスキップされた場合は
  「CRSへのテキスト反映項目なし」と明記する
- `DOC_TYPE = design` または `code` の場合: Step 5 の実行結果（TM-{CR}.md 更新有無、CHD未対応SP・
  SP間ファイル衝突・未実装SRの3種の警告）。Step 4 がスキップされていても Step 5 は独立して実行
  されているため必ず報告する
- 更新後の CRS バージョン（Step 4 または Step 5 が実行された場合）
- spec-writer の報告の「削除した要素」（Step 4 が実行された場合のみ。なしでなければそのまま示す）
- spec-writer の報告の「追加した要素」（Step 4 が実行された場合のみ。なしでなければそのまま示す）
- spec-writer の報告の「書き換えた要素」（Step 4 が実行された場合のみ）: なしでなければそのまま示す（書き換えた SP の下流の場所は共通プロシージャ「## Propagate CRS Changes」が示す）
- `PROPAGATION_NOTE_BEFORE`（Step 2）・`PROPAGATION_NOTE`（Step 4）が空でなければ、そのまま示す
- CRS レビュー結果サマリー（🔴/🟡件数、Step 7 が実行された場合のみ）
- 🔴/🟡がある場合: `修正が必要な場合は /xddp-revise {CR} req を実行してください。`
- `DOC_TYPE = code` または `design` の場合: 対象の repo（`AFFECTED_REPOS` のうち cross 以外）ごとに、報告の末尾で次を行う:
  Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_progress.py show --cr-path {CR_PATH} --step 6a` → `state`。`⬜ 未着手` なら行わない。
  Read `~/.claude/skills/xddp-common/procedures/regression-status.md`, apply "## Regression Status"（CR: {CR}, CR_PATH: {CR_PATH}, REPO: {repo}, MODE: status）。
  `FORMAT_ERROR` が空でなければ「{repo} の回帰の範囲を確かめられません（CHD §4 の書式の誤り: {FORMAT_ERROR}）。/xddp-revise {CR} design で直してから /xddp-06-design {CR} regression --repo {repo} を実行してください」、それ以外で `STALE` が true なら「{repo} の回帰の範囲（CHD §7 の回帰の行）が古くなりました。/xddp-06-design {CR} regression --repo {repo} でやり直してください」と伝える。
  `FORMAT_ERROR` が空なら続けて、`COCHANGE_FORMAT_ERROR` が空でなければ「{repo} の一緒に直す候補を確かめられません（CHD §4.1 の表の書式の誤り: {COCHANGE_FORMAT_ERROR}）。/xddp-revise {CR} design で直してから /xddp-06-design {CR} regression --repo {repo} を実行してください」、それ以外で `COCHANGE_STALE` が true なら「{repo} の一緒に直す候補（CHD §4・§4.1）が古くなりました。/xddp-06-design {CR} regression --repo {repo} でやり直してください」と伝える。

progress.md は更新しない（`/xddp-sync-design` と同様、フェーズ境界を跨いだ事後反映のため
工程ステータス管理の対象外とする）。

---
> **保守メモ:** このファイルを変更した場合は、`README.md`（スキル一覧テーブル）および
> `CLAUDE.md`（ステップ番号体系テーブル）を合わせて更新すること。
