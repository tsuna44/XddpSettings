# PLAN-20270102-feedback-review-record

作成日: 2027-01-02  
ステータス: **実装完了**

---

## 1. 背景・目的

`/xddp-feedback {CR} code` は、コードに合わせて CHD を直した案（`.pending`）を AI がレビューし、人が承認してから CHD に反映する。
`PLAN-20270102-feedback-approval-screen`（コミット `9b2a556`）の動作の試験で気づいた点を調べ、次の3つが分かった。

| # | 問題 | 確かめたこと |
|---|---|---|
| A | レビューファイルの名前が、工程6 と違う | `xddp-feedback/SKILL.md` 288〜297行目のとおりに作ると `06_design-review-UR-001.md` になる。工程6（`xddp-06-design/SKILL.md` 587行目、`UR_ID` はフル ID）と再開の判定（`xddp_resume.py` の `_artifact_unit`）は `06_design-review-{CR}-UR-001.md` を使う。手順どおりに動くと別のファイルができ、前の指摘が引き継がれない。試験では、AI が実際のファイルに合わせたので起きなかった |
| B | 承認する前の案へのレビューが、正式なレビューファイルを書き換える | 承認しなくても、案への指摘が `⬜ 未対応` で残る。`/xddp-revise {CR} design` は、番号を指定しなければ `⬜ 未対応` を全部、元の CHD に反映する（`xddp-revise/SKILL.md` 13・81行目）。案にしか無い問題を、元の CHD で直そうとする。起きた実例はまだ無い |
| C | 直した案の SP 番号の CR 部分が省かれる | 3回の試験すべてで起きた（2・7・6 か所。元の CHD は 0）。エージェントには「省かない」と書いてある（`xddp-chd-sync-agent.md` 107〜108行目）。機械検査（I1）は見つけるが、`/xddp-feedback code` にはレビューの後に直す手順が無い。承認すると CHD に残る |

前のレビューの指摘が消えたという試験の AI の報告は、誤りだった。20行とも残っていた。レビュアーは、前の行を読み直してから全文を書き直す決まりである（`xddp-reviewer.md`「## Output」）。
ただし、前の回の総評と、行の説明の一部は、書き直しで短くなる。

**目的:** 前の指摘を必ず引き継ぐ。承認しなかった案のレビューを、正式な記録に残さない。案の SP 番号を、レビューの前に正しい形にする。

**範囲の決定:** A・B・C の3つとも範囲に入れる（2027-01-02、人の決定。B は実例が無いことを伝えたうえで決めた）。前の回のレビューの全文の控えは残さない（2027-01-02、人の決定。末尾の「今後の検討」）。

**範囲に入れないもの:**
- UR・SR の番号の補完（3.2 の理由）と、略記（`…010・.020`。I2）の後ろの番号（`.020`）の補完。今までどおり検査が指摘する。先頭の番号（`SP-001-001.010`）は、省かれていれば補う
- ほかのスキルの成果物の番号の補完
- レビュアーが書き直すときに、前の回の説明を短くすること

---

## 2. 変更対象ファイル

| ファイル | 変更種別 | 概要 |
|---|---|---|
| `ClaudeCode/.claude/skills/xddp-feedback/scripts/feedback_approval.py` | 修正 | `prepare`（レビューの前の準備）と `approve`（承認されたものの反映）を足す。`screen` に1行足す |
| `ClaudeCode/.claude/skills/xddp-feedback/scripts/tests/test_feedback_approval.py` | 修正 | 上の unittest |
| `ClaudeCode/.claude/skills/xddp-common/scripts/artifact_lint.py` | 修正 | 省かれた SP 番号を補う関数 `complete_sp_ids` を足す（検査の動作は変えない） |
| `ClaudeCode/.claude/skills/xddp-common/scripts/tests/test_artifact_lint.py` | 修正 | 上の unittest |
| `ClaudeCode/.claude/skills/xddp-feedback/SKILL.md` | 修正 | Step 1-code-d・1-code-e |
| `README.md` | 修正 | スクリプトの表（2行）、成果物の表 |
| `docs/adr/ADR-0061-feedback-undesigned-files.md` | 修正 | D18〜D20 を足す |

---

## 3. 変更内容

### 3.1. 決めること

| 決定 | 内容 | 理由 |
|---|---|---|
| D18 | レビューファイルの名前と UR-ID は、CHD のファイル名からスクリプトが決める | 今は AI が約20行の規則を読んで作る。その規則が工程6 とずれていた |
| D19 | 今回のレビューは、作業フォルダに写したレビューファイルに書かせる。承認されたときだけ、CHD の反映と同じコマンドで正式なレビューファイルに移す | 正式な記録は、CHD に入った内容へのレビューだけになる。途中で止まっても、承認されなくても、正式な記録は変わらず、戻す処理が要らない。CHD とレビューの片方だけを移し忘れることも無い |
| D20 | 省かれた SP 番号は、レビューの前にスクリプトが補う。補うのは、CR 番号を付けると CRS に実在する SP だけ | 答えが1つに決まる。AI に直させるより確実で、費用もかからない。無い番号は作らない（ADR-0053） |

### 3.2. SP 番号の補完（`artifact_lint.py` の `complete_sp_ids`）

入力は、案（`.pending`）と、元の CHD の行。次のすべてに当たる番号に、CR 番号を付ける。

- I1 の検査に当たる形（`SP-001-001.010`、CR の部分だけを省いた `-SP-001-001.010`）の SP
- CR 番号を付けると、CRS にある SP の番号になる
- 要求書と ANA（`02_analysis/ANA-{CR}.md`）に、その形で出ていない
- その行が、元の CHD に同じ文で無い（元からある行は変えない）
- Mermaid 以外のコードブロックの中でない（検査と同じ）

UR・SR は補わない。ANA の仮番号 `UR-001` は、CR 番号を付けると CRS の別の UR と同じ番号になりうるため。

### 3.3. `feedback_approval.py`

**`prepare`**（Step 1-code-d の始め。repo ごとに1回）

```
feedback_approval.py prepare --cr CR --cr-path CR_PATH --repo REPO --file CHD [--file CHD …]
```

CHD ごとに次を行い、結果を JSON で stdout に出す。

1. 名前を決める。`CHD-{X}.md` の正式なレビューファイルは `06_design/{repo}/review/06_design-review-{X}.md`、今回のレビューの出力先（**案のレビュー**）は `06_design/{repo}/work/feedback-code/06_design-review-{X}.md`。UR-ID は `{X}` の末尾のバッチ番号（`-{N}`）を除いたもの。`{X}` が `{CR}-UR-{番号}` か `{CR}-UR-{番号}-{N}` でなければ終了コード 2
2. 正式なレビューファイルを、案のレビューの場所に写す（前の回の案のレビューは上書きする）。正式なものが無ければ、前の回の案のレビューを消す
3. 案（`.pending`）と `.report.json` の SP 番号を補う（3.2。`.report.json` は元の行との比較をしない）。**更新時刻は変えない**（`screen` は、報告が案より古いかを時刻で見分けるため）

全部のファイルの名前と、`{file}`・`.pending` があることを確かめてから、書き始める。

```json
{"chds": [{"chd": "CHD-{CR}-UR-001.md", "ur_id": "{CR}-UR-001",
           "draft_review": "…/work/feedback-code/06_design-review-{CR}-UR-001.md", "round": 4,
           "completed": [{"id": "SP-001-001.020", "count": 6}]}], "warnings": []}
```

- `round` は、正式なレビューファイルの「レビュー回数」+ 1。ファイルが無ければ 1。回数を読めなければ null とし、`warnings` に入れる。
- `completed` の `count` は、案で補った数。`.report.json` で補った数は入れない。

同じ内容に、正式なレビューファイルのハッシュ（無ければ null）を足して `work/feedback-code/reviews.json` に書く。毎回、全体を書き直す（前の回だけにあった CHD の記録は残さない。その CHD の案のレビューのファイルは残るが、どこからも読まない）。

**`screen` に足すこと:** 番号を補っていたら、画面の終わりに1行出す: `ℹ️ 省かれていた SP 番号を補いました: {CHD} 6 か所`。`reviews.json` が無い・読めないときは、この行を出さず、stderr に ⚠️ を出す（画面は出す）。

**`approve`**（承認の答えの後。repo ごとに1回。承認された CHD だけを渡す）

```
feedback_approval.py approve --cr CR --cr-path CR_PATH --repo REPO --file CHD [--file CHD …]
```

全部の `{file}` と `.pending` があることを確かめてから書き始める（無ければ、何も書かずに終了コード 2）。
CHD ごとに次を行い、したことを1行ずつ stdout に出す。

1. `{file}.pending` の内容を `{file}` に書く（今は AI が行っている）
2. 案のレビューの内容を、正式なレビューファイルに書く。案のレビューが `prepare` のときのハッシュと違い、かつ正式なレビューファイルと同じ内容なら、前に書き終えたものとして 3 に進む（やり直しのとき）。次のときは書かず、⚠️ で2つのファイルの場所と「案のレビューは、次に `/xddp-feedback {CR} code` を実行すると上書きされる」ことを示して 3 に進む
   - 正式なレビューファイルが、`prepare` のときのハッシュと違う（待っている間に、人か別の工程が直した）
   - 案のレビューが無いか、`prepare` が写したときのまま（レビュアーが書いていない）
   - `reviews.json` に記録が無い
3. `.pending` を消す（ここでその CHD は終わり）。2 で書いたときは、その後に案のレビューも消す（消せなくても失敗にしない。次の `prepare` が上書きする）

途中で書き込みに失敗したら、そこで止まり、終わった CHD と残っている CHD を stderr に出して終了コード 2 にする。`.pending` は CHD とレビューを書いた後に消すので、残っている CHD だけを渡せば、同じコマンドをやり直せる。レビューは CHD の後に書くので、CHD に入っていない内容のレビューが正式な記録になることは無い。

承認されなかった CHD には何もしない。案（`.pending`）と案のレビューが残り、正式な CHD とレビューファイルは始めから変わっていない。

終了コードは、`prepare`・`approve` とも、⚠️ があっても 0。使用法の誤り・ファイルが無い・読み書きの失敗は 2。

### 3.4. `xddp-feedback/SKILL.md`

**Step 1-code-d の変更前**（281〜315行目）: `FILE_NAME`・`REMAINDER`・`UR-ID`・`REVIEW_FILE`・`FULL_UR_ID` を AI が規則で作り、正式なレビューファイルにレビューを書かせる。

**変更後**（281〜315行目を置き換える）:

```
**レビューの準備:** `AFFECTED_REPOS` のすべての repo について、先に Run via Bash（repo ごとに1回）:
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
```

**Step 1-code-e の変更:**

- 「レビュー判定」の列の件数は `draft_review` から数える。
- 「If 承認」の始め（346〜348行目の、`.pending` をコピーして消す文）を次に置き換える。349〜352行目（「該当変更」の列の更新）は、その後に「For each 承認された `{file}`:」の中に残す。

```
If 承認:
  repo ごとに、Run via Bash:
  `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-feedback/scripts/feedback_approval.py approve --cr {CR} --cr-path {CR_PATH} --repo {repo} --file {承認された file}`（ファイルの数だけ `--file` を繰り返す）
  （`.pending` を CHD に反映し、案のレビューを正式なレビューファイルに移して、`.pending` を消す）
  stdout の ⚠️ の行を人に示す。終了コードが 0 以外なら、stderr（終わった CHD と残っている CHD）を示して停止する。原因を直した後、残っている CHD だけを `--file` に渡してやり直せることも伝える。
  やり直しが成功したら、先に終わった分も含む承認されたすべての CHD を対象に、下の「該当変更」の列の更新から続ける。
  一部だけ承認されたら、残りの CHD について、案（`{file}.pending`）と案のレビュー（`{draft_review}`）の場所を示す。
```

- 「If 非承認」の Report（367〜368行目）に次を足す:

```
今回の案へのレビューは `{draft_review}` にあります。CHD と、`review/` のレビューファイルは変わっていません。
```

### 3.5. README.md・ADR-0061

- README.md のスクリプトの表: `feedback_approval.py` の行に `prepare`・`approve`（呼び出し元 Step 1-code-d・1-code-e）、`artifact_lint.py` の行に `complete_sp_ids` を `feedback_approval.py` が使うことを足す
- README.md の成果物の表: `work/feedback-code/` の行に、案のレビュー `06_design-review-{X}.md` と `reviews.json` を足す。「消してよい」を「`/xddp-feedback {CR} code` が最後の報告まで終わるか、承認せずに止まった後は、消してよい」に直す（`approval.json` と `.report.json` は、承認の後の Step 2・8 でも読むため）
- ADR-0061 の D17 の後に D18〜D20 を足す

### 3.6. 選ばなかった案

- **A を、SKILL.md の規則を直すだけにする:** 直るが、長い規則を AI が読む形が残る。B でレビューファイルの場所をスクリプトが知る必要があるので、合わせてスクリプトで決める。
- **正式なレビューファイルに書かせ、承認されなければ写しで戻す:** 途中で止まったときや、片付けを飛ばしたときに、案の指摘が正式な記録に残る。
- **`.pending` の反映は今のまま AI が行い、レビューだけをスクリプトで移す:** レビューを移し忘れると、承認した CHD への指摘が正式な記録に入らず、次の `prepare` が上書きする。
- **番号を、エージェントに直させる:** 呼び出しが1回増え、また省く可能性がある。
- **番号の補完を、全スキルの検査に入れる:** ほかの工程には、レビューの後に直す手順がある。必要になった実例が無い。

---

## 4. 影響範囲

- 影響するスキル・コマンド: `/xddp-feedback {CR} code` だけ
- `artifact_lint.py` は関数を足すだけで、検査の結果は変わらない
- `xddp-reviewer`・`xddp-chd-sync-agent`・`xddp-revise`・`xddp-06-design` は変えない
- 影響する工程: なし（工程対象外の操作）。レビューファイルの名前が工程6 とそろうので、工程6 の再開の判定と `/xddp-revise design` が同じファイルを見る
- 後方互換性: 考慮しない（前に短い名前でできたレビューファイルは移さない）
- 残るリスク:
  - 人が承認を待つ間に正式なレビューファイルを直すと、今回のレビューは自動では入らない。⚠️ で2つの場所を示し、人がまとめる
  - 説明文で、別の CR の SP を省いて書いた番号が、今の CR の SP の番号と同じだと、誤って補う。機械検査は今も両方を区別できない

---

## 5. 確認項目

### 5.1. LLM を使わない確認（必須）

- [x] unittest（番号）: 2つの形を補う／CRS に無い番号・要求書と ANA に出る番号・UR と SR・元からある行・コードブロックの中は変えない／別の CR のフル番号の一部に当てない／略記は先頭の番号だけを補い、後ろの番号は変えない
- [x] unittest（`prepare`）: 単一・複数バッチの名前と UR-ID／CR 番号にハイフンがある／名前が合わない・案が無いときは 2 で、何も書いていない／`round`（無い・3回目・読めない）／案と報告の更新時刻が変わらない／正式なレビューファイルが変わらない／前の回の案のレビューと記録が残らない／補った後の `screen` が「前の回の報告」と出さず、補った数を出す
- [x] unittest（`approve`）: CHD に案の内容が入り `.pending` が消える／案のレビューが正式なものになる（正式なものが無かったときも）／人が直した後・レビュアーが書いていない・記録が無いときは移さず ⚠️、CHD は反映する／渡さなかった CHD は変わらない／`.pending` が1つでも無いときは 2 で、何も書いていない／途中で書き込みに失敗したとき、残った CHD だけでやり直せて、レビューも正式なものになる
- [x] 試験で残した案3つ（fbk2-2・fbk3-2・fbk4）で `prepare` を実行し、補った数が 2・7・6、その後の機械検査の I1 が 0 件。§4 の表は変わらない
- [x] fbk3-2 の材料で `prepare` → 今回のレビューを案のレビューに置く → `approve` の順に行い、CHD・レビューファイル・`.pending` が期待どおりになる。`approve` の前は、正式なレビューファイルが元と1バイトも違わない
- [x] 全テスト（`make test` と同じ中身）が緑

### 5.2. 動作の試験（任意。始める前に人に確かめる）

- [x] fbk2 と同じ材料で、承認しない答えまでを Haiku で1回実行する。正式なレビューファイルが変わらず、案のレビューに前の回の指摘の行があり、I1 の指摘が出ない。前回の承認の画面までは約 $0.59

行わない場合、AI が `prepare`・`approve` を手順どおりに呼ぶかは未確認として残す。

### 5.3. 決まりとの整合

- [x] SKILL.md に、行番号での参照・プランの参照・履歴を書いていない
- [x] 特定のドメインに偏っていない
- [x] README・ADR-0061 を更新した

---

## 6. レビュー

AIレビュー結果: [plans/review/PLAN-20270102-feedback-review-record-review.md](review/PLAN-20270102-feedback-review-record-review.md)（4回実施。2027-01-02 合格、未対応 0件）

---

## 7. 承認

| 項目 | 内容 |
|---|---|
| 承認者 | ユーザー（チャットで承認） |
| 承認日 | 2027-01-02 |
| 備考 | |

---

## 8. 作業状況

- 2027-01-02 承認・実装完了。スクリプト・SKILL.md・README・ADR-0061（D18〜D20）を直し、`setup.sh` で配置した
- 5.1 は全部合格。補った数は 2・7・6 で、補った後の I1 は 0 件。全テストと refcheck（errors=0）は緑
- 実装で足したこと: CHD が `06_design/{repo}/` の直下に無ければ終了コード 2（同じ名前の CHD が別の repo にもあり、取り違えると別の repo のレビュー記録を書き換えるため）
- 5.2 の動作の試験は合格（Haiku。ログ `fbk5-1`〜`fbk5-3`。計 $0.69）。AI が `prepare` を手順どおりに呼び、案に1か所あった省略が補われた（I1 は 0 件）。承認しないと答えた後も、CHD と正式なレビューファイルは元と同じ。案のレビューは4回目で、前の20行が全部残っている。画面の34行もそのまま出た
- 承認する流れの動作の試験（人の依頼で追加。ログ `fbk5-4`・`fbk5-5`、約 $0.85）: このプランの範囲は合格。AI が `approve` を1回呼び、CHD とレビューは承認した案と1バイトも違わず、`.pending` と案のレビューは消えた
- 同じ試験で見つけた、このプランの範囲外の問題（未対応）:
  - Step 8 で AI が `final` を呼ばず、確認項目の番号・矛盾の一覧・直し方の案内が最後の報告に出なかった（手で実行すると正しく出る）
  - Step 5 で AI が TM の全体を作り直さず、`tm-sync` で済ませた。TM の「2.」の表が `device-svc: src/…` の形だと、`tm-sync` は同じファイルの行を見つけられず、重ねて足す（写しで再現）
  - Step 3 の一覧を示さず、承認の答えの「このままでよい」を CRS に足す了承とみなした。試験の答え方があいまいだったことも一因
- 未確認: `make smoke-full`

---

## 今後の検討

- **前の回のレビューの全文の控え:** レビュアーの書き直しで、前の回の総評と、行の説明の一部は短くなる。控えを残すかは、それが要る場面が出たときに検討する。その場合は、工程6 等のほかのレビューも合わせて決める。
