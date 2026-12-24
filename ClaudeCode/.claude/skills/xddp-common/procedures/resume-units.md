# Resume Units

> xddp-common の共通プロシージャ。続きから再開できる工程のスキルが、「## Step Entry」の後に Read し、以降の各手順で守る。

## Resume Units

工程の作業を単位に分け、終わるたびに記録し、再開のときに終わった単位を飛ばすための決まり。

`{RS}` = `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_resume.py`
`CR_PATH`・`STEP_NUM` と、`ENTRY_ACTION`・`DONE_UNITS`・`BEGUN_UNITS`・`SAVED_NOTES`・`OUTPUTS_CHANGED`・`STALE_REVIEWS` は、「## Step Entry」に渡した値・返った値。

**単位の名前**

| 名前 | 作業 |
|---|---|
| `ana`・`crs` | 成果物を作る |
| `review:{レビューファイル}#r{n}` | n 回目の AI レビュー |
| `review:{レビューファイル}#f{n}` | n 回目のレビューの後の修正 |
| `review:{レビューファイル}` | レビューループ全体 |
| `gate:{STEP_LABEL}` | 人レビューのゲート |
| `final:{STEP_LABEL}:{レビューファイル}` | ゲートの後の最終レビュー |
| `rulebook` | project-rulebook への追記の確認 |

`{レビューファイル}` は CR フォルダからの相対パス。

**コマンド**
- 終わった: `{RS} done --cr-path {CR_PATH} --step {STEP_NUM} --unit "{単位}" --outputs {出力} [--inputs {入力}]`（出力が無い単位は `--outputs` を付けない）
  後の手順が使う値を残すときは `--notes-stdin` を付け、JSON のオブジェクトを引用符付きのヒアドキュメントで渡す。
- 書き換えの始め: `{RS} begin --cr-path {CR_PATH} --step {STEP_NUM} --unit "{単位}" --outputs {出力}`
- 取り消し: `{RS} drop --cr-path {CR_PATH} --step {STEP_NUM} --unit-prefix {名前…}`
- 書き換えの反映: `{RS} refresh --cr-path {CR_PATH} --step {STEP_NUM} --files {ファイル…}`
- 退避: `{RS} backup --cr-path {CR_PATH} --step {STEP_NUM} --files {ファイル…}`

**決まり**

1. **飛ばす:** 単位を始める前に `DONE_UNITS` を見る。終わっていれば飛ばし、その手順の「## Progress Update」も行わず、`SAVED_NOTES` の値を使う。
   値を決めるだけの手順（参照先の解決、知見ログ・ルールの読み込み等）は、続きからでも行う。
2. **ゲートより前:** `ENTRY_ACTION` = `resume_gate` のときと、`gate:` で始まる単位が `DONE_UNITS` にあるときは、そのゲートより前の単位を、記録の有無によらず終わったものとして扱う。
   ただし、出力の成果物が無くなっている単位は終わっていない。`STALE_REVIEWS` が空でなければ、そのレビュー（「## Review Loop」の再開の表）は行う。
3. **成果物を作る単位（`ana`・`crs`）を始めるとき**（`start` のときも）は、エージェントを呼ぶ前に次を行う:
   - 工程のスキルが示す名前を `drop` する（その単位自身と、それより後の単位）。
   - その成果物と、工程のスキルが示すレビューファイルを `backup` する（無いファイルはスクリプトが飛ばす）。失敗したら stderr を示して停止する。退避したファイルがあれば退避先を人に伝える。
4. **1回目の AI レビュー（`#r1`）を始めるとき**は、レビューファイルだけを `backup` する。
5. **それ以外の単位**（2回目以降のレビュー、`#f{n}`、`gate:`、`final:`、`rulebook`）では何も退避しない。今あるファイルをそのまま使って続ける。
6. **修正（`#f{n}`）**は、始めに `begin` を実行する。
7. エージェントが成功して戻り、出力ができたことを確かめたら、すぐに `done` を実行する。
   `--inputs` を渡すのは成果物を作る単位だけ。
8. **工程自身が後から成果物を書き換えたら `refresh` する**（質問の回答を ANA に書いた後。1件ごと）。
9. `ENTRY_ACTION` が `resume`・`resume_gate` のときは、「## Snapshot Phase Baseline」を行わない。
10. **`ENTRY_ACTION` = `resume_gate` のとき**は、ゲートに着くまでの「## Progress Update」をどれも行わない。
11. `drop` を実行したら、`DONE_UNITS`・`BEGUN_UNITS`・`SAVED_NOTES`・`OUTPUTS_CHANGED` を、その出力の `done`・`begun`・`notes`・`outputs_changed` で置き換え、`STALE_REVIEWS` を空にする。
    失敗したときはすべて空とし、今の単位から順に行う。
12. `backup` 以外の記録の失敗は、stderr を ⚠️ で伝えて続ける（再開ができなくなるだけで、成果物には影響しない）。
