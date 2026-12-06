---
name: xddp-01-init
description: XDDP フェーズ0: CRワークスペースを初期化する。CR番号・タイトルを引数に取り、成果物フォルダ・progress.md・テンプレートから生成した要求書（REQ-{CR}.md）を作成する。`--profile {プロファイル名}` で CR プロファイル（工程テーラリング。組み込みの full・quick か独自の定義）を指定できる。`--mode {開発モード}` で CR の開発モード（change・new・defect）を指定できる（defect では要求書の代わりに不具合報告の入力を置き、`/xddp-01-req-assist` へ案内する）。引数省略時はAIが対話的に質問する。「ワークスペースを初期化して」「CRを開始して」などで起動する。
argument-hint: "CR番号 タイトル [要求書.md] [--profile {プロファイル名}] [--mode {change|new|defect}]"
---

You are executing **XDDP Step 01 — Initialize CR Workspace**.

**Arguments:** $ARGUMENTS
- 1st token: CR number (e.g. `REQ-2026-001`)
- 2nd token: title (自由記述のタイトル文字列)
- 3rd token (optional): path to an existing requirements note (メモ・チケット・議事録等。あれば参照コピーする)
- `--profile {プロファイル名}` (optional, 位置非依存): CR プロファイル（工程テーラリング。組み込みの `full`・`quick`、
  または `{WORKSPACE_ROOT}/xddp-profiles/{名前}.json` の独自の定義）。省略時は
  `xddp.config.md` の `CR_PROFILE`（未設定なら `full`）。下記 Step 0 で `$ARGUMENTS` から除去してから
  位置引数を解決する
- `--mode {change|new|defect}` (optional, 位置非依存): CR の開発モード。省略時は `xddp.config.md` の `DEVELOPMENT_MODE`
  （未設定なら `change`）。下記 Step 0.5 で `$ARGUMENTS` から除去してから位置引数を解決する

---

### 0. Resolve CR_PROFILE from arguments

Let `WORKSPACE_ROOT` = the current working directory（Step 1.5 と同じ。`xddp.config.md` を置くディレクトリ）。

1. Scan `$ARGUMENTS` tokens for the exact string `--profile` (position-independent).
2. If found:
   - The next token must exist. If missing, report error and stop.
   - Run via Bash:
     `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_profile.py validate --workspace-root {WORKSPACE_ROOT} --name {その値}`
     終了コード 1 なら、出力の `errors` を伝えて停止する（人が明示した名前のため）。`warnings` があれば ⚠️ で表示して続ける。
   - Set `CR_PROFILE` = that value.
   - Remove both `--profile` and its value token from `$ARGUMENTS`; the remaining tokens become the new `$ARGUMENTS` for positional parsing.
3. If not found:
   - Set `CR_PROFILE` from `xddp.config.md` (if exists and key is set), otherwise `full`.
   - 同じ `validate --name {CR_PROFILE}` を実行し、終了コード 1 なら ⚠️ で `errors` を表示し、`CR_PROFILE` を `full` にして続ける。
4. `CR_PROFILE` は本ステップで一度だけ解決する。以降の Step 1（無引数時の対話質問）では
   `CR_PROFILE` を再確認しない（未設定なら `full`）。

**注記:** 本ステップでは `CR_PROFILE` のみを解決する。`XDDP_DIR` / `REPOS` / `DOCS_DIR` の解決は既存の Step 1.5 / 4 / 4.5 で引き続き実施するため、同じキーの重複読み込みは発生しない。
workspace root は `xddp.config.md` を含むディレクトリとし、Step 1.5 と一致させる。

### 0.5. Resolve DEVELOPMENT_MODE from arguments

1. Scan `$ARGUMENTS` tokens for the exact string `--mode` (position-independent).
2. If found:
   - The next token must exist. If missing, report error and stop.
   - その値が `change`・`new`・`defect` のどれでもなければ、3つを示して尋ねる（人が明示した値のため、黙って置き換えない）。
   - Set `MODE_ARG` = that value. Remove both `--mode` and its value token from `$ARGUMENTS`; the remaining tokens become the new `$ARGUMENTS` for positional parsing.
3. If not found: `MODE_ARG` = 空。
（ここでは引数だけを取り出す。どの値を使うかは Step 1.6 で決める。）

Let `CR` = 1st token, `TITLE` = 2nd token, `REQ_FILE` = 3rd token (optional).

### 1. Resolve CR / title (ask if missing)
**このステップは既存 Step 1.5「Resolve XDDP_DIR」より前に実行する**（Step 1.5 が `CR_PATH = {XDDP_ABS}/{CR}` を確定するため、その前に `CR` を必ず確定させる。無引数実行時に空 `CR` で `CR_PATH` を組んでしまう順序矛盾を防ぐ）。
- If $ARGUMENTS has no tokens at all（完全な無引数実行）:
  Ask the user in Japanese for: CR番号、タイトル、既存の要求書ファイルパス（任意。手元になければ空欄でよい旨を伝える）、
  開発モード（`change`・`new`・`defect`。空欄なら既定〔`xddp.config.md` の値、config が無ければ `change`〕と伝える）。
  Set `CR`, `TITLE` from the answers. Set `REQ_FILE` from the answer only if the user provided a path.
  開発モードの答えがあれば `MODE_ARG` にする（空欄なら空のまま。値は Step 1.6 で決まる。ここでは config を読まない）。
- Else if `CR` is set but `TITLE` is missing:
  Ask the user in Japanese for the title only. Set `TITLE` from the answer.
- `REQ_FILE` is never prompted for when `CR` and `TITLE` were both supplied — it remains optional in that case.
- 開発モードは完全な無引数実行のときだけ尋ねる（タイトルだけを尋ねる分岐・`CR` と `TITLE` が与えられたときは尋ねず、`--mode` か config の値を使う）。`CR_PROFILE` は尋ねない（Step 0 の 4.）。

### 1.5. Resolve XDDP_DIR

Check if `xddp.config.md` exists in the current working directory.
- If exists, read it and extract `XDDP_DIR` (default: `xddp` if the key is absent).
- If not exists (first run), use `XDDP_DIR = xddp`.

Resolve paths relative to the directory containing `xddp.config.md` (= workspace root).
Let `XDDP_ABS` = resolved absolute path of `{cwd}/{XDDP_DIR}`.
Let `CR_PATH`  = `{XDDP_ABS}/{CR}`.

### 1.6. Decide DEVELOPMENT_MODE

`PY=$(command -v python3 || command -v python)` として:
- If `{CR_PATH}/progress.md` exists（再実行）:
  Run `"$PY" ~/.claude/skills/xddp-common/scripts/xddp_config.py cr-mode --workspace-root {WORKSPACE_ROOT} --cr-path {CR_PATH}` → `DEVELOPMENT_MODE` = 出力の値（`WARNINGS` は ⚠️ で表示）。
  `MODE_ARG` が空でなく、この値と違うときは ⚠️「既存の progress.md の開発モード（{値}）を使います。変える場合は progress.md の `**開発モード：**` 行を書き換えてから再実行してください」と伝える（Step 6 でも報告する）。
- Else if `MODE_ARG` が空でない: `DEVELOPMENT_MODE` = `MODE_ARG`.
- Else: Run the same `cr-mode` command → `DEVELOPMENT_MODE` = 出力の値（progress.md はまだ無いので config の値。config が無い初回は `change`。不正な値は `change` と警告）。
  `xddp_config.py load` は使わない（config が無いと終了コード 3 で止まるため）。

Run `"$PY" ~/.claude/skills/xddp-01-req-assist/scripts/xddp_req_assist.py resolve --mode {DEVELOPMENT_MODE} --cr {CR}` → `ASSIST_KIND` = 出力の `kind`（null なら種別なし）。
`kind` があるとき、`INPUT_FILE_NAME` = `kind.input.file`、`INPUT_TEMPLATE` = `kind.input.template`、`REPORT_FILE_NAME` = `kind.report.file`。
`{CR_PATH}` はこの時点ではまだ無くてよい（作るのは Step 2）。`cr-mode` はディレクトリが無ければ progress.md が無いときと同じに扱う。
If either script is not found: tell the user to run `setup.sh` and stop. If it errors: display stderr and stop
（`cr-mode` は引数の誤りのときだけ、`resolve` は `DEVELOPMENT_MODE` に対応する定義の誤りのときだけ失敗する。どちらも CR を作る前に止める）。
`resolve` の出力の `warnings`（ほかの種別の定義の誤り）は ⚠️ で表示して続ける。

既存の progress.md は書き換えない（Step 5 の冪等性ガード）ため、再実行では progress.md の値を正とし、入力テンプレートの配置もその値に従う。

### 2. Create folder structure
Create directories (use `mkdir -p` via Bash):
```
{CR_PATH}/01_requirements/
{CR_PATH}/02_analysis/
{CR_PATH}/03_change-requirements/
{CR_PATH}/04_specout/
{CR_PATH}/05_architecture/
{CR_PATH}/06_design/
{CR_PATH}/07_coding/
{CR_PATH}/08_code-review/
{CR_PATH}/09_test-spec/
{CR_PATH}/10_test-results/
{CR_PATH}/review/
```

### 3. Create requirements file from template

**If `ASSIST_KIND` is set（種別のある開発モード。例: `defect`）:** REQ は置かない（判断の前に人が REQ を書き始めないため。REQ は `/xddp-01-req-assist` が下書きする）。
- **冪等性ガード:** If `{CR_PATH}/01_requirements/req-assist/{INPUT_FILE_NAME}` already exists → do NOT overwrite it. Skip Step 3 and Step 3.6, and report that the existing input file was preserved.
- Otherwise, create `{CR_PATH}/01_requirements/req-assist/` and copy `{INPUT_TEMPLATE}` to `{CR_PATH}/01_requirements/req-assist/{INPUT_FILE_NAME}`.
  In the copied file, replace `{CR番号}` → `{CR}`, `{変更タイトル}` → `{TITLE}`, `{YYYY-MM-DD}` → today's date（`{氏名}` と版数は人が編集する）。
- `{CR_PATH}/01_requirements/REQ-{CR}.md` が既にある（人が先に置いた等）ときは、消さずに残し、`REQ_PREEXISTING` = true として Step 6 で報告する。
- 以降の Step 3.5 へ進む（下の REQ の手順は行わない）。

**Else（種別なし。`change`・`new`）:**
**冪等性ガード:** If `{CR_PATH}/01_requirements/REQ-{CR}.md` already exists → do NOT overwrite it. Skip Step 3 and Step 3.6 entirely, and report to the user that the existing requirements file was preserved（既存CRへの再実行時に人の編集内容を保護するため。既存 Step 4「Create xddp.config.md (if not exists)」と同じ "if not exists" 方針）。
Otherwise, copy `~/.claude/skills/xddp-01-init/templates/01_req-template.md` to `{CR_PATH}/01_requirements/REQ-{CR}.md`.
In the copied file, apply the following literal text replacements:
- `REQ-{YYYY}-{NNN}` → `{CR}`（文書番号はCR番号をそのまま機械的に流用する。連番管理は行わない）
- `{変更タイトル}` → `{TITLE}`
- `{YYYY-MM-DD}` → today's date（メタデータ欄の「作成日」と、末尾「8. 変更履歴」表の初版行の日付、両方の出現箇所に適用される。同じ日付でよいため区別しない）
`{氏名}`（作成者欄・変更履歴の変更者欄）と「版数：1.0」はプレースホルダーのまま変更しない（人が編集する）。

### 3.5. Create latest-specs/ (if not exists)
Check if `{XDDP_DIR}/latest-specs/` exists in the current working directory.
If not found, create it and place a `{XDDP_DIR}/latest-specs/README.md` with the following content:
```
# 最新仕様書

このディレクトリには `/xddp-11-specs` で生成された最新仕様書を格納します。
リポジトリ別サブディレクトリ（例: repo-a/、repo-b/）に分けて格納します。
クロスリポジトリのインタフェース仕様は cross/interfaces/ に格納します。
初回の `xddp-04-specout` 実行時は空でも問題ありません。
```

### 3.6. Attach reference requirements file (if provided)
（Step 3 が冪等性ガードでスキップされた場合は、本ステップもスキップする。）
**If `ASSIST_KIND` is set:** If `REQ_FILE` is set:
- Copy `REQ_FILE` as-is into `{CR_PATH}/01_requirements/req-assist/`, keeping its original filename.
  - If the source filename is literally `{INPUT_FILE_NAME}` or `{REPORT_FILE_NAME}` → 拡張子の前に `-original` を付与してリネームコピーする
    （入力ファイル名と同じだと置いたばかりの入力を上書きし、報告のファイル名と同じだと参照資料として扱われず、調査が上書きするため）。
- Append the line `**参照:** <{コピー後のファイル名}を参照>` to `{CR_PATH}/01_requirements/req-assist/{INPUT_FILE_NAME}`. 挿入位置は **メタデータ最終行 `**版数：** 1.0` の直後、最初の `---` の前** の1箇所。
（`req-assist/` の参照資料は工程2以降は読まない。`/xddp-01-req-assist` が調査・下書きのエージェントに渡す。）

**Else:** If `REQ_FILE` is set:
- Copy `REQ_FILE` as-is into `{CR_PATH}/01_requirements/`, keeping its original filename.
  - If the source filename is literally `REQ-{CR}.md`（Step 3で作成したファイルと衝突する場合）→ 拡張子の前に `-original` を付与してリネームコピーする（例: `REQ-{CR}-original.md`）。
- Append the following line to `{CR_PATH}/01_requirements/REQ-{CR}.md`. 挿入位置は **メタデータ最終行 `**版数：** 1.0` の直後、最初の `---` の前** の1箇所に固定する（記入ガイダンス blockquote より前）:
  ```
  **参照:** <{コピー後のファイル名}を参照>
  ```
If `REQ_FILE` is not set → skip Step 3.6 entirely（参照注記は追加しない）。

### 4. Create xddp.config.md (if not exists)
Check if `xddp.config.md` exists in the current working directory.
If not found, copy `~/.claude/skills/xddp-01-init/templates/xddp.config.md` to `./xddp.config.md`.
If already exists, leave it untouched.

### 4.5. Create DOCS_DIR structure (if not exists)

1. Read `DOCS_DIR` from `xddp.config.md` (just created/confirmed in Step 4).
   Default: `baseline_docs` if the key is absent.
   Let `DOCS` = resolved absolute path of `{cwd}/{DOCS_DIR}`.
2. Read `REPOS:` mapping from `xddp.config.md`. Let `REPOS_KEYS` = list of all repository names.
   If `REPOS:` is absent or empty, show: "xddp.config.md の REPOS: を設定してから再実行してください。"
   and skip Step 4.5 (skip DOCS_DIR init and continue).
3. If `{DOCS}` does not exist → create the following:
   - For each `{repo}` in `REPOS_KEYS`:
     - `{DOCS}/{repo}/specs/README.md` (initial content: see below)
     - `{DOCS}/{repo}/crs/README.md` (initial content: see below)
     - `{DOCS}/{repo}/test/README.md` (initial content: see below)
4. If `{DOCS}` exists → for each `{repo}` in `REPOS_KEYS`:
   - If `{DOCS}/{repo}/` does not exist → create only:
     - `{DOCS}/{repo}/specs/README.md`
     - `{DOCS}/{repo}/crs/README.md`
     - `{DOCS}/{repo}/test/README.md`
5. If `{DOCS}` and all per-repo dirs exist → skip.
6. If 3. or 4. created anything, or `{DOCS}/AI_INDEX.md` does not exist → run:
   `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/ai_index.py build --docs {DOCS} --repos-keys {REPOS_KEYS をカンマ区切り} {REPOS_KEYS が2件以上の場合のみ}--is-multi`
   If it fails, show stderr and continue（AI_INDEX は後の close・survey・update-knowledge か `ai_index.py build` の再実行で作られる）.
   （5. で AI_INDEX.md もある場合は build しない。2. で Step 4.5 をスキップした場合は 6. も行わない）

**Initial file contents:**

`{DOCS}/{repo}/specs/README.md` (substitute actual {repo} name):
````markdown
# 承認済み仕様書: {repo}
xddp-close で latest-specs/{repo}/ から昇格した承認済みの最新仕様書を格納します。
````

`{DOCS}/{repo}/crs/README.md`:
````markdown
# 変更要求仕様書アーカイブ: {repo}
xddp-close で各 CR の変更要求仕様書（CRS）を格納します。ファイル命名規則: CRS-{CR}.md
````

`{DOCS}/{repo}/test/README.md`:
````markdown
# テスト仕様書アーカイブ: {repo}
xddp-close で各 CR の TSP を格納します。ファイル命名規則: TSP-{CR}.md
````

（`{DOCS}/{repo}/knowledge/lessons-learned.md` は作らない。書く側〔xddp-close・xddp-update-knowledge〕が `promote.py` で作る）

### 4.6. Initialize project-rulebook files (knowledge hub priority)

Read `REPOS:` (already read in 4.5). Let `REPOS_KEYS` = list of all repository names.
Let `DOCS` = resolved absolute path of `{cwd}/{DOCS_DIR}` (already resolved in 4.5).

Let `TODAY` = today's date (`YYYY-MM-DD`). Let `KEYS` = `REPOS_KEYS` joined with `,`.

Run the following via Bash, in this order (`PY=$(command -v python3 || command -v python)`):
1. `"$PY" ~/.claude/skills/xddp-common/scripts/rulebook_files.py ensure --kind shared --xddp-dir {XDDP_DIR} --docs {DOCS} --cr {CR} --today {TODAY} --repos-keys {KEYS}`
2. For each `{repo}` in `REPOS_KEYS`（構成によらない）: same command with `--kind repo --repo {repo}`.
3. If `len(REPOS_KEYS) >= 2`: same command with `--kind cross`.

テンプレートから作るとき、スクリプトが置き換えるのは `{REPO_NAME}`（repo のみ）と §7 の初期行の `{INIT_DATE}`（`--today`）・`{INIT_CR}`（`--cr`）だけ（本文の `{CR}`・`YYYY-MM-DD` は書式の説明として残る）。
Each run prints `{"file", "action"}`. Keep the results as `RULEBOOK_RESULTS` for Step 6:
- `created-from-template` / `copied-from-docs` / `updated-from-docs`: report in Step 6（テンプレートから作った・`{DOCS}` から戻した・`{DOCS}` の更新を取り込んだ）.
- `same` / `exists`: report nothing.
- `conflict`: report in Step 6 and continue（init は止めない）:
  > ⚠️ `{file}` は、この作業場所と `{DOCS}` の両方で変わっています。どちらも書き換えていません。`rulebook_files.py diff --xddp-dir {XDDP_DIR} --docs {DOCS} --file {ファイル名}` で違いを確かめて人が合わせるか、`/xddp-close` の Step D で選んでください。
- Exit code 2: show stderr and stop（引数・設定の誤り）.

### 5. Create progress.md
**冪等性ガード:** If `{CR_PATH}/progress.md` already exists → do NOT overwrite it. Skip Step 5 entirely（既存CRへの再実行時に、人が手動で更新した工程ステータス（工程1の ✅ 完了 等）を保護するため。Step 3・Step 4 と同じ "if not exists" 方針）。
Otherwise, read `~/.claude/skills/xddp-01-init/templates/00_progress-management-template.md`, then create `{CR_PATH}/progress.md`:
- Replace all `{CR番号}` with `{CR}`.
- Replace `{変更タイトル}` with `{TITLE}`（progress.md のタイトル欄。REQ-{CR}.md 側と同じタイトルを記入し、生プレースホルダーが残らないようにする）。
- Replace `{CRプロファイル}` with `{CR_PROFILE}`（上記手順 0 で解決済みの値、未設定なら `full`）。
- Replace `{開発モード}` with `{DEVELOPMENT_MODE}`（Step 1.6 で決めた値）。
- Set today's date as 開始日 and 最終更新.
- If `ASSIST_KIND` is set:
  - Step 1 (要求書作成) → 🔄 進行中, 詳細ステップ → `入力の記入待ち（{INPUT_FILE_NAME}）`, 成果物 → `[{INPUT_FILE_NAME}](01_requirements/req-assist/{INPUT_FILE_NAME})`, 完了日 → `-`.
  - `## 備考・メモ` のプレースホルダー `{特記事項・ブロッカー・判断事項等}` を次の文言で **置換** する:
    `ℹ️ 工程1: req-assist/{INPUT_FILE_NAME} を記入し、/xddp-01-req-assist {CR} を実行してください。REQ-{CR}.md は調査と判断の後に下書きされます。`
  - 次に実行すべきコマンド → `/xddp-01-req-assist {CR}`
- Else:
  - Step 1 (要求書作成) → 🔄 進行中, 詳細ステップ → `テンプレート配置済み・要編集`, 完了日 → `-`.
  - `## 備考・メモ` セクションのプレースホルダー `{特記事項・ブロッカー・判断事項等}` を次の文言で **置換** する（追記ではなく置換。生プレースホルダーを残さない）:
    `ℹ️ 工程1: REQ-{CR}.md はテンプレートを元に文書番号・タイトル・作成日を自動記入した状態です。内容を編集し、編集が終わったら本ファイルの工程1のステータスを手動で ✅ 完了 に更新してください。`
  - 次に実行すべきコマンド → `/xddp-02-analysis {CR}`
- All other steps → ⬜ 未着手.
- progress.md を作った後、定義を CR に写す。Run via Bash:
  `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_profile.py snapshot --workspace-root {WORKSPACE_ROOT} --cr-path {CR_PATH} --name {CR_PROFILE}`
  （`{CR_PATH}/profile.json` を書く。以降の工程はこの写しを読むので、CR の途中で定義ファイルを書き換えても、その CR の動きは変わらない）。
  終了コード 1 なら ⚠️ で `errors` を表示して続ける（写しが無い CR は progress.md の名前で解決される）。

### 6. Report in Japanese
Tell the user what was created and show the next command to run.
- If `ASSIST_KIND` is set:
  - Step 3 が入力を新規に置いた場合: `{CR_PATH}/01_requirements/req-assist/{INPUT_FILE_NAME}` に入力のテンプレートを置きました。記入してから `/xddp-01-req-assist {CR}` を実行してください。REQ は調査と人の判断の後に下書きされます。
  - If `REQ_FILE` was set: `{コピー後のファイル名}` を `req-assist/` に参照資料としてコピーし、入力ファイルから参照注記でリンクしました。
  - Step 3 の冪等性ガードが発火した場合: 既存の入力ファイルを上書きせず保持しました。
  - If `REQ_PREEXISTING`: 既存の `REQ-{CR}.md` は残しています。`/xddp-01-req-assist` の Step 5 で上書きするか尋ねられます。
  - Step 1.6 で `MODE_ARG` と既存の値が違った場合: その ⚠️ を再掲する。
- If Step 3 が新規に `REQ-{CR}.md` を生成した場合（冪等性ガード非発火）:
  - `{CR_PATH}/01_requirements/REQ-{CR}.md` はテンプレートに文書番号・タイトル・作成日を自動記入したものです。内容を編集してから次のコマンドを実行してください。編集が終わったら `progress.md` の工程1のステータスも手動で `✅ 完了` に更新してください。
  - If `REQ_FILE` was set: `{コピー後のファイル名}` を `01_requirements/` に参照資料としてコピーし、`REQ-{CR}.md` から参照注記でリンクしました。
- If Step 3 の冪等性ガードが発火した場合（既存 `REQ-{CR}.md` を保持した場合）:
  - 既存の `REQ-{CR}.md` を検出したため上書きせず保持しました（テンプレートからの再生成・参照コピーの追記は行っていません）。内容を確認し、必要なら手動で編集してください。
If `xddp.config.md` was newly created, mention:
- Edit `REPOS:` to list all target repositories (1 entry = single-repo, multiple entries = multi-repo).
- `REPOS:` keys must be the actual repository folder names, not abbreviations (e.g., `api:` → NG, `tasksaas-api:` → OK).
- `cross` is reserved and cannot be used as a repository name.
Report `RULEBOOK_RESULTS` as described in Step 4.6（作った・戻した・取り込んだファイルと、`conflict` の警告）.
If project-rulebook files were created from the template, mention:
- `{XDDP_DIR}/project-rulebook.md` — プロジェクト全体（すべてのリポジトリ）に当てはまる規約を書く（`/xddp-fill-rulebook` でドラフトできる）.
- `{XDDP_DIR}/project-rulebook-{repo}.md`（構成によらず作る）— そのリポジトリ固有の規約を書く（`/xddp-fill-rulebook {repo}`）.
- `{XDDP_DIR}/project-rulebook-cross.md`（REPOS: が2つ以上のとき）— リポジトリ間インタフェースの規約を書く（`/xddp-fill-rulebook cross`）.
If `{XDDP_DIR}/latest-specs/` was newly created, mention that it will be populated by `/xddp-11-specs` in per-repo subdirectories.
