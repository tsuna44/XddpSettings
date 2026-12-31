# Step Entry

> xddp-common の共通プロシージャ。呼び出し元スキルから apply される。

## Step Entry

工程の始めに、前の工程が終わっているかと、自分の工程が途中まで進んでいるかを確かめる共通手順。
状態を進行中にする前（VCS・下流の成果物・progress.md を変える手順よりも前）に apply する。
状態と件数はスクリプトが読み、進めるかは人が決める。

**Input:**
- `CR`, `CR_PATH`
- `STEP_NUM`: progress.md 上の工程番号
- `CR_PROFILE`, `DEVELOPMENT_MODE`: 「## CR Resolution」で決まった値
- `TARGET_FILES`（任意, default: 空）: 作り直すと上書きされる成果物と、そのレビューファイル。続きから再開できる工程だけが渡す
- `COPY_FILES`（任意, default: 空）: 「作り直す」のとき、移さずに写す成果物（工程が既存のファイルから引き継ぐ内容があるもの）
- `GATE_FILES`（任意, default: `TARGET_FILES` からレビューファイルを除いたもの）: 人レビューのゲートに着いていれば必ずあるはずの成果物。
  無いのが普通のファイル（cross の成果物等）が `TARGET_FILES` に入る工程が渡す。
  「対象の repo の成果物」と書く工程では、対象の repo は、その工程のリポジトリ別の進捗表に行がある repo（`cross` の行は除く）。表が無ければ、`REPOS_KEYS` のうちその成果物がある repo（1つも無ければ空の一覧を渡す）
- `ASK_RESUME`（任意, default: `true`）: `false` なら手順4 で尋ねず、続きから始める（人の指示から「続きから」と決まるとき）
- `ASK_WHEN_DONE`（任意, default: `true`）: `false` なら、状態が `✅` のときは手順4 で尋ねず、始めから行う（完了後の再実行を工程自身が案内しているとき）
- `REDO_TEXT`（任意）: 手順4 の選択肢 `2` の文を差し替える
- `FLOW`（任意, default: `normal`）: 工程の手順の経路（`normal`／`merged`）。`merged` は人レビューのゲートの無い経路

**Output:**
- `ENTRY_ACTION`: `start`（始めから）／`resume`（続きから）／`resume_gate`（人レビューのゲートから）／`stop`（止める）
- `GATE_LABEL`: `resume_gate` のときのゲートのラベル
- `DONE_UNITS`・`BEGUN_UNITS`・`SAVED_NOTES`・`OUTPUTS_CHANGED`: 再開の記録（終わった単位・書きかけの単位・残した値・記録の後に変わった成果物）
- `STALE_REVIEWS`: AI レビューが終わった後に人が直した成果物

`{RS}` = `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_resume.py`
`{XP}` = `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_progress.py`
「履歴に残す」は、次を Run via Bash:
```
{XP} history-add --cr-path {CR_PATH} --step {STEP_NUM} --text-stdin <<'XDDP_HISTORY_EOF'
{文}
XDDP_HISTORY_EOF
```

**Process:**

**尋ねるときは、問いを示してそこで返答を終える。** 人の答えが来るまで、スクリプトの実行もファイルの変更もしない。どれを選ぶかを AI が決めない
（既存の作業を失わない選択肢でも、履歴に前の「承知で開始」があっても）。

1. Run via Bash:
   `{XP} entry --cr-path {CR_PATH} --step {STEP_NUM} --profile {CR_PROFILE} --mode {DEVELOPMENT_MODE} --flow {FLOW}`
   If the script is not found: tell the user to run `setup.sh` and stop. If it errors: display stderr and stop.
   - 出力の `self`・`prev_incomplete`・`prev_open_findings`・`prev_summary`・`prev_accepted`・`gate_waiting`・`gate_reopenable`・`req`・`resume` を以降で使う。
   - `DONE_UNITS` = `resume.done`、`BEGUN_UNITS` = `resume.begun`、`SAVED_NOTES` = `resume.notes`、`OUTPUTS_CHANGED` = `resume.outputs_changed`。
   - `gate_waiting` があっても、`GATE_FILES` が1つでも無いか、`GATE_FILES` に空の一覧が渡されたときは、`gate_waiting` を null、`gate_reopenable` を false として扱う。

2. **工程1 の確かめ**（`STEP_NUM` = 2 で、`prev_incomplete` が工程1 だけのとき）:
   - `req.exists` が false: 「要求書がまだできていません」と伝えて `stop`（工程1 の状態は変えない）。
     `req.next_command` が `/xddp-01-req-assist` で始まればそのコマンドを案内し、それ以外は `{CR_PATH}/01_requirements/` に要求書を置くよう伝える。
   - `req.exists` が true で、`req.next_command` が `/xddp-01-req-assist` で始まる（要求書作成支援が途中）: 尋ねる。
     > ⚠️ 要求書作成支援（工程1）が途中です。`01_requirements/` には要求書があります。
     > 1. 止める（`{req.next_command}` で支援を続ける）
     > 2. 承知で進める（今ある要求書で要求分析を始める。工程1 を ✅ にする）

     `1`: `stop`。`2`: 「📝 工程2: 要求書作成支援（工程1）の途中で、承知で開始（{今日の日付}）」を履歴に残し、工程1 を ✅ にして続ける。
   - それ以外: 「要求書の編集は終わっていますか」と尋ねる。「終わった」なら工程1 を ✅ にして続ける。「まだ」なら `stop`。
   - `req.notes` が空でなければ、上の2つの問いかけにその行をそのまま示し、「✅ にした後もこの警告は残ります。先に片付ける場合は止めてください」と添える。
   - 工程1 を ✅ にするコマンド:
     `{XP} update --cr-path {CR_PATH} --step 1 --state "✅ 完了" --detail "-" --keep-notes --next-command "/xddp-02-analysis {CR}"`

3. **前の工程の確かめ**（`STEP_NUM` = 2 では行わない）: `prev_summary` が空なら手順4 へ進む。
   `prev_accepted` が true なら尋ねず、履歴も足さず、次の1行を示して手順4 へ進む:
   > ℹ️ 前の工程に残りがあります（前に「承知で進める」と確認済み）: {prev_summary}

   それ以外は、一覧を示して尋ねる（履歴に「承知で開始」の行があっても、内容が変わっている）。
   空の側の行は書かない。`prev_open_findings` だけのときは、1行目を「⚠️ 前の工程に、未対応の指摘が残っています。」とする。
   > ⚠️ 前の工程が終わっていません。
   > - 工程{step} {name}: {state}（{detail}）
   > - 未対応の指摘: 🔴 {critical} 件・🟡 {minor} 件（{file}）
   >
   > 1. 止める（前の工程を仕上げてから再実行する）
   > 2. 承知で進める

   `1`: `stop`（progress.md を変えない）。
   `2`: Run via Bash: `{XP} accept-prev --cr-path {CR_PATH} --step {STEP_NUM}`（承知したことを履歴に残す。失敗したら stderr を ⚠️ で示す）。続ける。

4. **自分の工程の確かめ:** `resume.supported` が true のとき、上から順に当たるものを行う。
   - `ASK_RESUME` が `false`: 尋ねない。記録がある（`resume.exists` が true で `resume.broken` が false）なら `ENTRY_ACTION` = `resume`。無い・壊れているなら、下の `init` を行い `ENTRY_ACTION` = `start`。
   - `ASK_WHEN_DONE` が `false` で `self.state` が `✅` で始まる: 尋ねない。下の `init` を行い `ENTRY_ACTION` = `start`。
   - `gate_reopenable` が true: 尋ねない。次の1行を示し、`ENTRY_ACTION` = `resume_gate`、`GATE_LABEL` = `gate_waiting` とする。`resume.exists` が false なら下の `init` を行う。
     > ℹ️ 人レビュー待ちの続きから始めます。作り直すかは、レビューの案内で選べます。{`OUTPUTS_CHANGED` が空でない場合}成果物が直されています（そのまま残します）: {OUTPUTS_CHANGED}
   - `self.state` が `⬜` で始まらず、`resume.available` が true・`gate_waiting` が null でない・`TARGET_FILES`・`COPY_FILES` のどれかがある、のどれかに当たる: 尋ねる。

   > この工程は途中まで進んでいます（{self.state}・{self.detail}）。
   > 終わっている作業: {`DONE_UNITS` を「ANA の作成、AI レビュー1回目」のような言葉にしたもの。記録が無いゲート待ちでは「人のレビューの前まで」}
   > {resume.recoverable が空でない場合} ℹ️ 記録が漏れていた作業を、レビューファイルから補います: {resume.recoverable を言葉にしたもの}
   > {resume.broken が true の場合} ⚠️ 再開の記録が読めないため、終わっている作業を確かめられません。
   > {resume.inputs_changed が空でない場合} ⚠️ 止まっている間に、元の資料が変わっています: {resume.inputs_changed}
   > 　続きから始めると、終わっている作業にはこの変更が入りません。
   > {OUTPUTS_CHANGED が空でない場合} ℹ️ 成果物が直されています（そのまま残します）: {OUTPUTS_CHANGED}
   > 　（resume.recoverable が空でない場合は、この行の始めを「記録の後に変わった成果物があります（AI の修正を含むことがあります。そのまま残します）」とする）
   >
   > 1. 続きから始める（終わっている作業は飛ばす）
   > 2. {REDO_TEXT。無ければ「作り直す（今の成果物は `work/backup/` に退避する。人の修正は引き継がれない）」}
   > 3. やめる
   >
   > 別のセッションでこの工程が動いていれば、「3」を選んでください。

   **選択肢 `1` を出す条件:** `resume.available` が true か `gate_waiting` が null でないとき。ただし次の場合は出さない。
   - `self.state` が `✅` で始まる: 1行目を「この工程は終わっています。」とする。
   - `self.state` が `⏭️` で始まる: 1行目を「この工程は飛ばしています（{self.state}）。成果物は既にあります。」とする。
   - `resume.flow_changed` が true: 「CR プロファイルの切り替えで工程の手順が変わったため、続きからは始められません」と添える。

   出さないときも、番号は `2`・`3` のままにし、「続きから始めると〜」の行は書かない。

   - `1`: `gate_waiting` が null でなければ `ENTRY_ACTION` = `resume_gate`、`GATE_LABEL` = `gate_waiting`。それ以外は `ENTRY_ACTION` = `resume`。
     - `ENTRY_ACTION` = `resume` で `resume.recoverable` が空でなければ、Run via Bash: `{RS} recover --cr-path {CR_PATH} --step {STEP_NUM}`
       → `DONE_UNITS`・`BEGUN_UNITS`・`SAVED_NOTES`・`OUTPUTS_CHANGED` を出力の値で置き換える。失敗したら stderr を ⚠️ で示し、置き換えずに続ける。
     - `resume.inputs_changed` が空でなければ「📝 工程{STEP_NUM}: 元の資料の変更を反映せずに続きから再開（{今日の日付}。対象: {resume.inputs_changed}）」を履歴に残す。
     - 記録が無い・壊れている（`resume.exists` が false か `resume.broken` が true）なら、下の `init` を行う。
   - `2`: `self.state` が `👀` で始まれば、退避より前に Run via Bash: `{XP} update --cr-path {CR_PATH} --step {STEP_NUM} --state "🔄 進行中" --detail "作り直し中"`
     （👀 のままだと、途中で止まったときに、次の再実行が元のゲートを開く）。失敗したら stderr を示して停止する。
     `COPY_FILES` があれば Run via Bash: `{RS} backup --copy --cr-path {CR_PATH} --step {STEP_NUM} --files {COPY_FILES を空白区切り}`
     続けて、`TARGET_FILES` があれば Run via Bash: `{RS} backup --cr-path {CR_PATH} --step {STEP_NUM} --files {TARGET_FILES を空白区切り}`
     どちらかが失敗したら stderr を示して停止する（退避できないまま作り直さない）。退避先を人に伝え、下の `init` を行い、`ENTRY_ACTION` = `start`。
   - `3`: `stop`。

   **`init`:** Run via Bash:
   `{RS} init --cr-path {CR_PATH} --step {STEP_NUM} --profile {CR_PROFILE} --mode {DEVELOPMENT_MODE} --flow {FLOW}`
   → `DONE_UNITS`・`BEGUN_UNITS`・`SAVED_NOTES`・`OUTPUTS_CHANGED` を出力の値で置き換える。失敗したら stderr を ⚠️ で示し、4つとも空にして続ける。

5. 手順4 のどれにも当たらなかったとき: `ENTRY_ACTION` = `start`。`resume.supported` が true なら、手順4 の `init` を行う。

6. `ENTRY_ACTION` が `resume` で、`unfinished_reviews`（`recover` を行ったらその出力、行わなければ `resume.unfinished_reviews`）が空でなければ、`{RS} recover --unfinished --cr-path {CR_PATH} --step {STEP_NUM}` を実行し、`DONE_UNITS`・`BEGUN_UNITS`・`SAVED_NOTES`・`OUTPUTS_CHANGED` を出力の値で置き換える（失敗したら stderr を ⚠️ で示し、置き換えずに続ける）。その `next` が、この後のゲートより前に必ず行う作業になる（レビューを飛ばす設定のときを除く）。飛ばすと、ゲートの案内のスクリプト（ゲートを通らない経路では `check-reviews`）が止める。

   `STALE_REVIEWS` を決める。`ENTRY_ACTION` が `resume` 以外なら空。`resume` なら、`OUTPUTS_CHANGED` のうち次のどちらかに当たる成果物（レビューファイルは入れない）:
   - その成果物を見るレビュー（1つのレビューが複数の成果物を見る工程では、`RESUME_FILES` にその成果物があるもの）の単位 `review:{レビューファイル}` が `DONE_UNITS` にある
   - `gate:` で始まる単位が `DONE_UNITS` にある（ゲートより前の AI レビューは終わっている）

   ただし、`gate:` で始まる単位が `DONE_UNITS` にあり、その `SAVED_NOTES` の `changed` が true のときは、その成果物を見るレビューファイルの `final:{ゲートのラベル}:{レビューファイル}`（ラベルはどれでもよい。`#r{n}` の付くものは数えない）が `DONE_UNITS` に無い成果物を除く（この後の最終レビューが兼ねる）。

7. Return.
