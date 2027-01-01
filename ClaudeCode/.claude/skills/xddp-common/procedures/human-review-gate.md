# Human Review Gate

> xddp-common の共通プロシージャ。呼び出し元スキルから apply される。

## Human Review Gate

人レビュー待ちのゲート表示・入力待ち共通制御フロー。各スキルの Human Review Gate ステップから
apply して使用する。「レビュー完了」入力後の最終AIレビューパスは対象ファイル構成が工程ごとに異なるため
本プロシージャの範囲外とし、呼び出し元スキルが `CHANGED` を見て個別に実施する。

**Input:**
- `CR_PATH`: CRフォルダのパス
- `STEP_NUM`: progress.md 上の対象ステップ番号
- `STEP_LABEL`: progress.md の詳細ステップ・`xddp-status` 表示に使う呼び出し元固有のステップ識別子
  （例: `Step A3`、`Step B2`。呼び出し元のステップ見出し名と一致させる）
- `ARTIFACTS_TEXT`: 成果物一覧（Markdown 箇条書き。**呼び出し元が `{for each...}`/`{if...}` を展開済みの
  最終テキストとして渡す**。単一ファイル／リポジトリ別＋cross 等、工程ごとに構造が異なるため、組み立て自体は
  呼び出し元の責務とする。本プロシージャは `AFFECTED_REPOS`・`HAS_CROSS` 等の呼び出し元ローカル変数を
  認識しないため、未展開のテンプレート構文を渡してはならない）
- `REVISE_COMMAND`（任意）: AI修正コマンドの案内文字列（例: `` `/xddp-revise {CR} analysis` ``）。
  省略時は「AIに修正を依頼する場合」の行を出力しない
- `INTRO_NOTE`（任意）: 標準の案内文の直後、`ARTIFACTS_TEXT` の前に挿入する追加テキスト
  （例: 05.arch の SP-ID 照合警告。`ARTIFACTS_TEXT` と同様に展開済みの最終テキストとして渡す）
- `OPTION_NOTE`（任意）: 修正方法ブロックの後、締めの入力案内の前に挿入する追加テキスト
  （例: 05.arch の `--detail` オプション案内）
- `SHOW_OPEN_ITEMS`（任意, default: `false`）: `true` なら、CRS の未決の一覧を案内に入れる
- `CRS_VIEWS`（任意）: 案内に場所と使い方を入れる、CRS の見やすい形式の名前（`html,excel`・`html`・`excel`）。
  文はスクリプトが書くので、`ARTIFACTS_TEXT` には書かない
- `RESUMABLE`（任意, default: `false`）: `true` の場合、ゲートを抜けたことを再開の記録に残す。
  `~/.claude/skills/xddp-common/procedures/resume-units.md` を Read 済みの工程だけが渡す
- `RESUME`（任意, default: `false`）: `true` の場合、止まっていたゲートの続きから行う（止まる前に取ったスナップショットと、工程のフォルダの中だけを比べる）。
  人が「作り直す」を選べるように、「## Step Entry」に渡した `TARGET_FILES`・`COPY_FILES`・`REDO_TEXT` も使う（呼び出し元は渡し直さない）
- `GATE_OUTPUTS`（`RESUMABLE` のとき必須）: その工程の成果物とレビューファイルのパスの一覧（成果物を先頭に書く）

**Output:**
- `CHANGED`（true/false。ユーザーがファイルを直接編集または `/xddp-revise` を実行したかどうか）
- `CHANGED_FILES`: 変わったファイル（CR フォルダからの相対パス）の一覧。どのファイルが変わったか分からないときは null

**Process:**
1. 案内を作る（工程を `👀` にするより前に行う）。Run via Bash:
   ```
   PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_gate_message.py write --cr-path {CR_PATH} --step {STEP_NUM} --label "{STEP_LABEL}" {RESUME が true なら --resume} {REVISE_COMMAND があれば --revise-command '{REVISE_COMMAND}'} {SHOW_OPEN_ITEMS が true なら --open-items} {CRS_VIEWS が空でなければ --crs-views {CRS_VIEWS}} <<'XDDP_GATE_EOF'
   [[intro]]
   {INTRO_NOTE}
   [[artifacts]]
   {ARTIFACTS_TEXT}
   [[option]]
   {OPTION_NOTE}
   [[redo]]
   {RESUME が true で、「## Step Entry」に REDO_TEXT を渡した工程だけ: REDO_TEXT}
   XDDP_GATE_EOF
   ```
   - 渡す値は、言い換えない・縮めない・一部を省かない。値の無い部品は、目印の行ごと書かない（`[[artifacts]]` は必須）。目印の行と `XDDP_GATE_EOF` は、字下げせず行頭から書く。
   - stderr に ⚠️ があれば、そのまま人に示す（手順2.7）。
   - **終了コードが 3 なら、ゲートを開かない**（AI のレビューと修正が終わっていない）。この後の手順を行わず、`~/.claude/skills/xddp-common/procedures/resume-units.md` を Read し、「AI レビューが終わっていないとき」を行う。戻ったら、この手続きを手順1 から行う（人が「進む」と答えたときは、`--accept-unfinished` を付ける）。
   - スクリプトが無い・終了コードが 0・3 以外なら、stderr を示し、`INTRO_NOTE`・`ARTIFACTS_TEXT`・`REVISE_COMMAND`・`OPTION_NOTE` をすべてそのまま示し、`SHOW_OPEN_ITEMS` が true なら「⚠️ 未決の項目は確かめられていません。`03_change-requirements/open-items-{CR}.md` を見てください」と添え、`CRS_VIEWS` にある形式のファイル（`03_change-requirements/` の `CRS-{CR}-view.html`・`CRS-{CR}.xlsx`）の場所も示して、「レビュー完了」の入力を案内する（ゲートは止めない）。
     `RESUME` が true なら「前回の続きです。始めからやり直すときは「作り直す」と入力してください: {`REDO_TEXT`。無ければ「今の成果物は `work/backup/` に退避する。人の修正は引き継がれない」}」も示す。
2. Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
   CR_PATH: {CR_PATH}, STEP_NUM: {STEP_NUM}, STATE: 👀 レビュー待ち,
   DETAIL_STEP: `{STEP_LABEL}: 人レビュー待ち`
2.5. CR フォルダ全体のスナップショットを取得する（ユーザーの確認待ちに入る前に実行すること）:
   Run via Bash:
   `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_gate_snapshot.py snapshot --root {CR_PATH} --step {STEP_NUM} --label "{STEP_LABEL}" --out {CR_PATH}/.gate-snapshot.json --resume {RESUME}`
   If the script is not found: tell the user to run `setup.sh` and stop. If it errors: display stderr and stop.
   （手順1 が書く `.review-brief.md`・`review-request.md` と、`progress.md` は比べる対象に入らない。）
   ゲートが開いたままなら、スクリプトが前のスナップショットを残す（`kept: true`）。`.gate-snapshot.json` を消したり、取り直したりしない。
2.7. 人に示す。返答は次の順に書く:
   a. 返答の1行目: 手順1 の stdout の1行目（`📄 人レビューの案内の全文: …`）。そのまま写す。この行より前に何も書かない
   b. stdout の残りの全行。言い換えない・縮めない・並べ替えない
   c. この工程で行ったこと・気づいたことがあれば、「**補足**」として後に書く。b と同じ内容は繰り返さない。
      「## Step Entry」で示した ℹ️ の知らせがあれば、「補足」にも同じ文を書く
   手順1 の stderr の ⚠️ は b の後に書く。手順1 のスクリプトが失敗したときは、a・b の代わりに、手順1 の失敗したときの案内を示す。
3. Wait for the user to confirm.

   **「作り直す」のとき**（`RESUME` = true のゲートで、人が「作り直す」と答えたときだけ）: 手順4 以降を行わず、次を順に行う。
   a. Read `~/.claude/skills/xddp-common/procedures/step-entry.md`。「## Step Entry」に渡した値で、手順4 の選択肢 `2` の処理（`🔄` にする → 退避 → `init` → `ENTRY_ACTION` = `start`）を行う。
      `GATE_LABEL`・`STALE_REVIEWS` は空にする。`🔄` にするのか退避に失敗したら、その手順のとおり停止する。
   b. 手順4.5 のコマンドで案内を消す。
   c. この手続きから戻らず、工程のスキルの「## Step Entry」を行う手順の直後から、始めから行ったときと同じに進める。

   特定の成果物・箇所の直しを頼まれたとき（「§3 を作り直して」等）は、これに当たらない。どちらか分からなければ尋ねる。

4. `CHANGED` の判定: Run via Bash:
   `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_gate_snapshot.py diff --snapshot {CR_PATH}/.gate-snapshot.json --step {STEP_NUM} --label "{STEP_LABEL}"`
   `RESUME` = `true` なら、末尾に `--only {工程のフォルダ}` を付ける
   （`{工程のフォルダ}` は、`GATE_OUTPUTS` の先頭のファイルがある `{CR_PATH}` 直下のフォルダ。例: `02_analysis`）。
   スナップショットが無い・別のゲートのものなら、スクリプトが `changed` = true を返す。
   出力 JSON の `changed`（true/false）を `CHANGED`、`changed_files` を `CHANGED_FILES` とする（`reason` が `no-matching-snapshot` なら `CHANGED_FILES` は null）。
   ユーザーの発言が具体的な修正内容に言及しているのに `changed=false` の場合のみ
   （CR フォルダ外のファイル編集の検出漏れ対策）、「ファイルを変更しましたか？」と確認してから判定を上書きする（上書きしたら `CHANGED_FILES` は null）。
4.5. 案内を消す。Run via Bash:
   `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_gate_message.py clear --cr-path {CR_PATH}`
   （失敗したら stderr を示して続ける）
5. `RESUMABLE` が `true` なら、この順に行う:
   a. 単位 `gate:{STEP_LABEL}` を `done` にする（出力は `GATE_OUTPUTS` のうち、あるファイルだけ。`--notes-stdin` で `{"changed": {CHANGED}, "changed_files": {CHANGED_FILES}}` を残す。`changed` の値は `true`／`false`）。
   b. Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
      CR_PATH: {CR_PATH}, STEP_NUM: {STEP_NUM}, STATE: 🔄 進行中, DETAIL_STEP: `{STEP_LABEL}: 最終確認中`
6. Return `CHANGED`, `CHANGED_FILES`.
