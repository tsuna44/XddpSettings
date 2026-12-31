# Resume Units

> xddp-common の共通プロシージャ。続きから再開できる工程のスキルが、「## Step Entry」の後に Read し、以降の各手順で守る。

## Resume Units

工程の作業を単位に分け、終わるたびに記録し、再開のときに終わった単位を飛ばすための決まり。

`{RS}` = `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_resume.py`
`CR_PATH`・`STEP_NUM` と、`ENTRY_ACTION`・`DONE_UNITS`・`BEGUN_UNITS`・`SAVED_NOTES`・`OUTPUTS_CHANGED`・`STALE_REVIEWS` は、「## Step Entry」に渡した値・返った値。
記録に使う `STEP_NUM` は、進捗表の 4b・6b・8 の更新や、共通プロシージャに `STEP_NUM: 4b`・`6b` を渡す手順の中でも変えない（工程4 は 4a、工程6 は 6a、工程7 は 7）。

**単位の名前**

| 名前 | 作業 |
|---|---|
| `ana`・`crs` | 成果物を作る |
| `reflect`・`reflect2` | 人の回答の ANA の本文への反映（工程2）。`reflect2` は、反映の後に足された行の確認と反映 |
| `review:{レビューファイル}#r{n}` | n 回目の AI レビュー |
| `review:{レビューファイル}#f{n}` | n 回目のレビューの後の修正 |
| `review:{レビューファイル}` | レビューループ全体 |
| `gate:{STEP_LABEL}` | 人レビューのゲート |
| `final:{STEP_LABEL}:{レビューファイル}` | ゲートの後の最終レビュー（人の答えまで） |
| `final:{STEP_LABEL}:{レビューファイル}#r{n}` | 最終レビュー1回。飛ばす判定には使わない |
| `rulebook` | project-rulebook への追記の確認 |
| `excel-import` | 人が直した確認用 Excel の CRS への取り込み（工程3）。飛ばす判定には使わない |

`{レビューファイル}` は CR フォルダからの相対パス。
`ana`・`crs`・`reflect`・`reflect2`・`rulebook`・`excel-import` は工程2・3 の単位。`excel-import` には決まり1・2 を当てない（Excel の確認は毎回行い、取り込んだかは記録の有無だけで決める）。工程4 以降の成果物を作る単位・それに続く単位は、各工程のスキルの「再開の単位」に書く。

**コマンド**
- 終わった: `{RS} done --cr-path {CR_PATH} --step {STEP_NUM} --unit "{単位}" --outputs {出力} [--inputs {入力}]`（出力が無い単位は `--outputs` を付けない）
  後の手順が使う値を残すときは `--notes-stdin` を付け、JSON のオブジェクトを引用符付きのヒアドキュメントで渡す。
- 書き換えの始め: `{RS} begin --cr-path {CR_PATH} --step {STEP_NUM} --unit "{単位}" --outputs {出力}`（まだ無いファイルも渡せる）
  途中の値を残すときも `begin` に `--notes-stdin` を付ける（出力の無い単位は `--outputs` を付けない）。同じ単位でもう一度呼ぶと、値だけが変わる。
- 取り消し: `{RS} drop --cr-path {CR_PATH} --step {STEP_NUM} [--unit "{単位}" …] [--unit-prefix {名前…}]`
  （`--unit` は名前が同じ単位だけ、`--unit-prefix` はその文字で始まる単位すべて）
- 書き換えの反映: `{RS} refresh --cr-path {CR_PATH} --step {STEP_NUM} --files {ファイル…}`
- 退避: `{RS} backup [--copy] --cr-path {CR_PATH} --step {STEP_NUM} --files {ファイル…}`（`--copy` は、移さずに写す）
- 今の状態: `{RS} status --cr-path {CR_PATH} --step {STEP_NUM}`（`changed_since_begin` は、`begin` だけの単位の、始めてから変わった出力。`unfinished_reviews` は、終わっていない AI レビュー・修正〔記録が1つも無いものを含む〕）
- 終わっていない AI レビューの確認: `{RS} check-reviews --cr-path {CR_PATH} --step {STEP_NUM}`（あれば終了コード 3。人レビューのゲートを通らない経路で使う）
- 漏れた記録: `{RS} recover --cr-path {CR_PATH} --step {STEP_NUM}`（工程5・6a。「## Step Entry」だけが使う）
  AI レビューが済んだ成果物の作成と、そのレビューの後の修正（`#f{n}`。未対応の指摘があれば `begin` だけ）を、レビューファイルから補う。
  続きは必ず次の回のレビューか、その前の修正から始まる。cross のレビューは補わない（1回目から行う）。
- 記録の無い、終わっていない AI レビュー: `{RS} recover --unfinished --cr-path {CR_PATH} --step {STEP_NUM}`（工程2〜6a・9。「## Step Entry」と、下の「AI レビューが終わっていないとき」が使う）
  `unfinished_reviews` のうち記録が1つも無いレビューだけを、修正（`#f{n}`）の途中として記録する。ほかのレビューの記録は変えない。

**決まり**

1. **飛ばす:** 単位を始める前に `DONE_UNITS` を見る。終わっていれば飛ばし、その手順の「## Progress Update」も行わず、`SAVED_NOTES` の値を使う。
   値を決めるだけの手順（参照先の解決、知見ログ・ルールの読み込み等）は、続きからでも行う。
2. **ゲートより前:** `ENTRY_ACTION` = `resume_gate` のときと、`gate:` で始まる単位が `DONE_UNITS` にあるときは、そのゲートより前の単位を、記録の有無によらず終わったものとして扱う。
   工程のスキルが「毎回行う」とする手順のうち、SPO の仕上げ（工程4 の `spo:{repo}`）も通さない。工程の始めの確認（CRS の変更の派生等）は行う。
   ただし、出力の成果物が無くなっている単位は終わっていない。`STALE_REVIEWS` が空でなければ、そのレビュー（「## Review Loop」の再開の表）は行う。
3. **成果物を作る単位を始めるとき**（`start` のときも）は、エージェントを呼ぶ前に次を行う:
   - 工程のスキルが示す名前を `drop` する。工程2・3 は、その単位自身と、それより後の単位。工程4 以降は、スキルの「取り消す範囲」の表に書いた単位だけ
     （同じ種類のほかのリポジトリの単位は、表に書いてあるときのほかは取り消さない）。
     工程4 の `spo:{repo}` による取り消しは、`specout_bfs.py finish-record` が記録と一緒に行う。
   - その成果物と、工程のスキルが示すレビューファイルを `backup` する（無いファイルはスクリプトが飛ばす。スキルが「写す」と書く成果物は `--copy`）。失敗したら stderr を示して停止する。退避したファイルがあれば退避先を人に伝える。
4. **1回目の AI レビュー（`#r1`）を始めるとき**は、レビューファイルだけを `backup` する。
5. **それ以外の単位**（2回目以降のレビュー、`#f{n}`、`gate:`、`final:`、`rulebook`）では何も退避しない。今あるファイルをそのまま使って続ける。
   工程のスキルが「始めるときに写す」と書く単位だけは、始めに `backup --copy` で写す（失敗したら停止する）。
6. **修正（`#f{n}`）**と、工程のスキルの単位の表に「`begin` を付ける」とある単位は、始めに `begin` を実行する。
7. エージェントが成功して戻り、出力ができたことを確かめたら、すぐに `done` を実行する（並列に呼んだときは、戻ったものから1件ずつ）。
   `--inputs` を渡すのは成果物を作る単位だけ。工程4 の `spo:{repo}` は `specout_bfs.py finish-record` が記録するので、`done` を実行しない。
8. **工程自身が後から成果物を書き換えたら `refresh` する**（質問の回答を ANA に書いた後。1件ごと。SPO §8 のリンクを直した後。「## Propagate CRS Changes」が cross DSN・CHD・TSP とそのレビューファイルを書き換えた後）。
   渡すのは、その工程の成果物のうち、いま書き換えたファイルだけ。
9. `ENTRY_ACTION` が `resume`・`resume_gate` のときは、「## Snapshot Phase Baseline」を行わない。
10. **`ENTRY_ACTION` = `resume_gate` のとき**は、ゲートに着くまでの「## Progress Update」をどれも行わない。
11. `drop` を実行したら、`DONE_UNITS`・`BEGUN_UNITS`・`SAVED_NOTES`・`OUTPUTS_CHANGED` を、その出力の `done`・`begun`・`notes`・`outputs_changed` で置き換え、`STALE_REVIEWS` を、その値と `step-entry.md` の手順6 の条件で求め直す。
    `drop` が失敗したときはすべて空とし、今の単位から順に行う。
    続きから始める途中で `ENTRY_ACTION` を `resume_gate` から `resume` に変えたときも、`STALE_REVIEWS` を求め直す。
12. `backup` 以外の記録の失敗は、stderr を ⚠️ で伝えて続ける（再開ができなくなるだけで、成果物には影響しない）。
13. **人に尋ねた答えは、受け取ったらすぐ `begin --notes-stdin` で残す**（答えを残すと工程のスキルが書く単位）。`SAVED_NOTES` に値があれば尋ね直さない。
14. リポジトリ別の進捗表が既にあれば足さず、行の値だけを合わせる。
15. **記録の無いゲート待ちから、ゲートより前へ戻るとき**は、`drop` の前に、成果物を作る単位のうち出力がある物を、今の内容で `done` にする。
    レビューの単位は記録しない（1回目からレビューする）。人が直した成果物を作り直さず、直しを AI レビューに通すため。
16. **複数の成果物を書き換えうる単位**（単位の表に「書き換えたものだけ」とあるもの）は、`begin` では書き換えうるファイルをすべて渡し、
    `done` では、直前の `status` の `changed_since_begin` に出たファイルだけを `--outputs` に渡す（無ければ `--outputs` を付けない）。
    書き換えなかったファイルの記録を今の値にすると、そこにある人の直しが見えなくなるため。
17. 16 の単位のうち AI レビューより前に行うものが、レビューの終わった成果物を書き換えたら、`done` の後に、その成果物の `review:{レビューファイル}` で始まる単位を `drop` する（もう一度レビューする）。
18. 毎回行う単位（工程4 の `spo:{repo}`）で、成果物が書き換わらず、その repo の出力のどれかが `OUTPUTS_CHANGED` にあるときは、記録し直さない（人の直しとして、AI レビューが終わるまで残す）。工程4 では、この判定も `finish-record` が行う。

**AI レビューが終わっていないとき**（ゲートの案内のスクリプトか `check-reviews` が終了コード 3 で終わったとき）

1. `~/.claude/skills/xddp-common/procedures/review-loop.md` を Read する。
2. `ENTRY_ACTION` = `resume` とする（始めから行った実行の中で止まったときも）。`recover --unfinished` を実行し（失敗したら `status`）、`DONE_UNITS`・`BEGUN_UNITS`・`SAVED_NOTES`・`OUTPUTS_CHANGED` を出力の値で置き換え、`STALE_REVIEWS` を `step-entry.md` の手順6 の条件で求め直す。
3. stderr に出たレビューファイルのうち、今回の実行でレビューしないもの（`AFFECTED_REPOS` に無い repo、`HAS_CROSS` = false のときの cross、工程5 で `STEP_CROSS_ONLY` = `true` のときの repo ごとのレビュー）は、`drop --unit-prefix "review:{レビューファイル}"` で取り消し、「今回はレビューの対象でないので、途中の AI レビューの記録を取り消しました（`{レビューファイル}`）」と人に伝える。
4. 残ったものがあれば、工程のスキルで、そのレビューファイルのレビューを行う手順に戻り、同じ引数で、「再開の表」に従って続きから行う。戻る所:
   - 工程2: `reflect` が記録にあれば「## Step B1.6」のループ。統合生成は手順8
   - 工程4a: 「## Step A2」の手順3
   - 工程6a: バッチファイルごとのループではなく「## Step B」の始めから
   - 工程4a・5・6a の cross: その工程で「## Cross Artifact Review」を行う手順（「再開の表」もその手続きのもの）
   - そのほか: そのレビューファイルを `REVIEW_OUTPUT_FILE` に渡すループ
5. その後から、止まった所までの手順を、終わった単位を飛ばしながら通す。案内に渡す部品（`ARTIFACTS_TEXT` 等）は作り直す。

行えないとき（修正役が続けて失敗した等）だけ、人に「行わずに進むか」を尋ねる。「進む」と答えたときだけ、「📝 工程{STEP_NUM}: AI のレビューと修正が終わっていないまま、承知で進む（{今日の日付}。対象: {レビューファイル}）」を `xddp_progress.py history-add` で履歴に残して進む。

**工程4 以降の決まり**

- **ゲートに渡す `RESUME`** は、`ENTRY_ACTION` が `resume_gate` で、`GATE_LABEL` がそのゲートの `STEP_LABEL` と同じときだけ `true` とする。
- **ゲートで cross の成果物が直されたか**（cross の最終レビューを行うか）: `CHANGED_FILES` に cross の成果物がある、`CHANGED` が true で `CHANGED_FILES` が null、
  `OUTPUTS_CHANGED` に cross の成果物がある（この実行で既にレビューし直したときを除く）、のどれかに当たれば直されたとする。
- **ゲートを開かないとき**（`gate:{STEP_LABEL}` が `done`）は、`CHANGED`・`CHANGED_FILES` を、`SAVED_NOTES` のその単位の `changed`・`changed_files` とする。
- **`last_round`** は、レビューループを飛ばしたら、レビューファイルの「レビュー回数」の値とする（ファイルが無ければ 0）。
- **CRS の変更の派生の報告**（工程4・7・9。工程の単位の外で毎回行うもの）: 返った `PROPAGATION_NOTE` が空でなければ、単位 `propagation`（入力・出力なし。飛ばす判定には使わない）を
  `{"note": …}` の値で `done` にする。既に残した値があれば、同じ文を除いて後ろに足す。詳細ステップの「再開（… の次から）」にも、この単位は使わない。
- **完了の報告に使う値**は、工程を `✅` にする更新（記録が消える）の直前に、`status` の `notes` から読んでおく。
- **記録に値が無いとき**（記録に失敗した等）は、ゲートの注記・完了の報告とも、この実行の中で得た値を使う。
