# PLAN-20261227-specout-resume-record

作成日: 2026-12-27  
ステータス: **実装完了**

---

## 1. 背景・目的

工程4a で、進み具合の記録（`.step-resume-4a.json`）に `scope` しか残らないことがある。`xddp-04-specout/SKILL.md` が書くと決めている記録が書かれないので、不具合である。必ず動くスクリプトに記録を任せ、任せられない単位は次の手順の入口で確かめる。

分割（PLAN-20261226-specout-cross-steps-split）の前からあり、cross だけの問題でもない。

### 1.1. 起きたこと

SPO の仕上げより後まで進んだ流れを、ログと成果物の写しで調べた（すべて Haiku。`~/xddp-eval/views-20261225/`・`~/xddp-eval/split-20261226/`、依存なしの試験は分割プランの 5.2 の3回目）。

| 流れ | この実行の始まり方 | 残った単位 |
|---|---|---|
| `s4a-3`〜`s4a-5`（分割前） | シード確認に答えて再開 | `scope` だけ |
| `s4b-4`（分割前） | シード確認に答えて再開 | `scope` だけ |
| `t1-3`・`t1-4`（分割後） | シード確認に答えて再開 | `scope` だけ |
| `t2-2`（分割後。伝播の途中で止めた） | シード確認に答えて再開 | `scope` だけ |
| `t2-4`（`t2-2` の後、別のセッションで再実行） | 「続きから」と答えて再開 | `scope`・`spo:` 2件・`cross-spo` |
| 依存なしの試験（分割後） | 質問なしで通し | `scope`・`spo:` 2件・`cross-spo`・`review:` 2件 |

`scope` だけの流れでは、SPO の仕上げの後に `xddp_resume.py` が1度も呼ばれていない。記録できた流れがあるので、スクリプトの故障ではない。

### 1.2. 原因

- **シード確認に答えて再開した4つの流れは、すべて記録なし。** ほかの始まり方の2つは記録あり。関係はありそうだが、回数が少なく、条件（CR・依存の有無）もそろっていないので、原因とは言い切れない。
- **決まりを読んだかどうかでは説明できない。** `resume-units.md` を読んだ `s4a-2`・`s4b-1` に続く実行でも、残っていない。
- **必ず動いていたのは `finish-record --status ok` と `artifact_lint.py`。** 調べたどの流れでも実行されている。どちらもコマンドがそのまま書いてある。記録のほうは「`done` にする」とだけ書かれ、コマンドは別のファイルにある。ただし、コマンドを書けば必ず動くわけではない（`xddp_metrics.py` は、書いてあるのに飛ばされた流れがある）。

AI がなぜ飛ばすのかは、ログからは分からない。そのため対策は、原因の推測に頼らず、必ず動いているコマンドに記録を任せる形にする。

### 1.3. 記録がないまま再実行したとき

`t2-3`・`t2-4` で見た。

- AI がファイルを調べ、「記録と実ファイルがずれています」と人に知らせた。
- 「続きから」と答えると、残っていた伝播を再開し、cross SPO は作り直さなかった。伝播で入力が変わった `notify-svc` の SPO だけを仕上げ直した。
- その後、`spo:` 2件と `cross-spo` を自分で記録した。

1回の結果であり、決まりどおりの動きではない。決まりでは、記録の無い `cross-spo` は作り直す（今の cross SPO は写しを残す）。その場合、時間と費用が増え、人が直した内容は新しい cross SPO に入らない（写しには残る）。人の直しがどうなるかは試していない。

人のレビュー待ちに着いた後は、`progress.md` から分かるので影響しない（`resume-units.md` の決まり2）。

### 1.4. ほかの工程

| 工程 | 記録 |
|---|---|
| 2・3 | 写しのほとんどに、成果物とレビューの単位がある。記録が空の写しも数件あるが、理由は調べていない |
| 5 | `s5-1` は、人のレビュー待ちに着いたのに記録が空。`d16-0` では残っている |
| 6 | `s6-2` は成果物の単位が13件残っている。レビューの単位は一部だけ（`s6-3`） |
| 7・9 | 記録のある写しが無く、確認できていない |

工程5・6 にも漏れがある。このプランは工程4a を直し、効果を測ってから、同じ方法を広げるかを決める。

### 1.5. 対策の選び方

| 案 | 内容 | 判断 |
|---|---|---|
| A | 指示を強める（コマンドをそのまま書く） | 単独では選ばない。コマンドを書いた手順も飛ばされることがある。`cross-spo` で補助として使う |
| B | 次の手順の入口で、必ず動いている機械検査が、漏れた記録を補う | 作成の終わりに必ず動くスクリプトが無い単位に使う |
| C | 必ず動くスクリプトに記録を任せる | 軸にする |

工程4a の単位ごとの割り当て:

| 単位 | 方法 | 理由 |
|---|---|---|
| `scope` | 変えない | どの流れでも残っている |
| `spo:{repo}` | C（`finish-record`） | 仕上げの成功時に必ず動く。続きからの実行でも仕上げは毎回通るので、前の漏れもここで埋まる |
| `cross-spo` | A＋B（`artifact_lint.py`） | 作成の終わりに必ず動くスクリプトが無い |
| `review:…#f{n}`（repo ごと） | B（`artifact_lint.py`） | 同じループの次のレビューの前なら、修正が終わったと分かる |
| `review:…` のほか（cross を含む） | 変えない | レビューの後に必ず動くスクリプトが無い |
| `gate:`・`hypotheses`・`final:`・`crs-update` | 変えない | ゲートの後まで進んだ `s4a-6` では、`gate:` と `crs-update` が記録されている（1回だけの確認） |

選ばなかった案:
- 再開のときに、ファイルの有無だけで完了とみなす。途中で止まった成果物を完了と取り違える。
- 機械検査は漏れとコマンドを返すだけにし、AI に実行させる。手順が1つ増え、それも飛ばされうる。

### 1.6. 記録を足すときの注意

照合（`xddp_resume.py` の `_compare`）は、ファイルごとに**最後の記録**とだけ比べる。レビューの記録がある SPO を人が直した後に、別の単位を今の内容で記録すると、直しが `outputs_changed` から消え、AI レビューを通らなくなる。`spo:{repo}` を記録しても、SPO を入力に持つ `cross-spo` を記録しても起きることを、`xddp_resume.py` を動かして確かめた（2026-12-27）。
記録するのを検査中の SPO に限っても防げないので、3章では「直しを隠す記録はしない」ことをスクリプトの条件にする。

### 1.7. 範囲外

- 工程5 以降への展開（1.4）。
- `artifact_lint.py` の不具合と §5.0 の表示（PLAN-20261227-spo-lint-and-ripple-count）。こちらを先に直す。
- 今の版にもある弱点: `cross-spo` を作り直して記録した後、人が直した SPO のレビューが済む前に止まると、1.6 と同じ理由で直しが `outputs_changed` から消えることがある。`cross-spo` を記録した後に人が SPO を直したときも、直しは `inputs_changed` にしか出ず、レビューされないことがある。レビューで見つかった。別に扱う。

---

## 2. 変更対象ファイル

`{SK}` = `ClaudeCode/.claude/skills`、`{PR}` = `{SK}/xddp-common/procedures`。

| ファイル | 変更種別 | 概要 |
|---|---|---|
| `{SK}/xddp-04-specout/scripts/specout_bfs.py` | 修正 | C: `finish-record` が取り消しと記録を行う。`assemble-spo` が、LLM の欄を書き直すかを残す |
| `{SK}/xddp-common/scripts/xddp_resume.py` | 修正 | C・B が使う関数（取り消しと記録を1回で保存する、漏れた記録を補う）。冒頭の「呼び出し元」 |
| `{SK}/xddp-common/scripts/artifact_lint.py` | 修正 | B: `--resume-round`。冒頭の説明文 |
| `{PR}/specout-finish.md` | 修正 | C: 引数 `RESUME_CR_PATH`・`RESUME_SCOPE`、返り値 `RESUME_STATE` |
| `{PR}/invoke-reviewer.md` | 修正 | B: 引数 `RESUME_RECORD` |
| `{PR}/resume-units.md` | 修正 | 決まり3・7・18 に、`spo:{repo}` は `finish-record` が行うと書く |
| `{SK}/xddp-04-specout/SKILL.md` | 修正 | C: 引数を渡す。ゲートの後の仕上げには渡さない。B: レビューループで引数を渡す。A: `cross-spo` のコマンド |
| `ClaudeCode/.claude/agents/xddp-reviewer.md` | 修正 | B: `resume_record` を指摘として写さない |
| `test_specout_bfs.py`・`test_xddp_resume.py`・`test_artifact_lint.py` | 修正 | テスト |
| `docs/adr/ADR-0055-step-entry-and-resume.md` | 修正 | 決定の追記。「記録を付けるのは LLM の手順」とした前提を、工程4a で変えるため |
| `README.md` | 修正 | `xddp_resume.py` の呼び出し元に2つのスクリプトを足す。`artifact_lint.py` の説明 |

---

## 3. 変更内容

### 3.1. C: `finish-record` が `spo:{repo}` を記録する

`finish-record` に `--resume-cr-path {CR_PATH}` と `--resume-scope document|propagation` を足す（省略すると今と同じ動き）。

**仕上げの間に `work/specout-finish.json` へ残すもの**（`ok` の記録には残さない）

| いつ | 残す値 |
|---|---|
| `--status running` | `resume_changed`: その repo の `SPO(repo)` のうち、`outputs_changed`・`inputs_changed` に出ているファイル（人の直し） |
| `assemble-spo`（`--layout-only` でないとき。記録が `running` のときだけ） | `llm_rewrite`: 出力の `doc_agent_needed` が true なら true |

前の記録が `running` のまま（前の仕上げが途中で止まった）なら、`resume_changed` は前の値と今の値を合わせ、`llm_rewrite` は前の値を引き継ぐ。書きかけを人の直しと取り違えることはあるが、レビューが1回増えるだけで、直しは隠れない。

**`--status ok` の動き**（上から順に、当たったものを行う）

| 条件 | 動き |
|---|---|
| `llm_rewrite` が true | `SKILL.md`「取り消す範囲」の表の行（`document` は1行目、`propagation` は2行目）の取り消しと、`spo:{repo}` の記録を、1回の保存で行う |
| `resume_changed` が空でない | 記録しない。直しが AI レビューに回るようにする（`resume-units.md` の決まり18） |
| それ以外 | `spo:{repo}` を今の内容で記録する |

- 取り消しと記録を1回で保存するのは、記録だけが先に残って止まると、書き換わった SPO が「記録と同じ」に見え、レビューが飛ばされるため。
- 再開の記録を先に保存し、その後に `specout-finish.json` を `ok` にする。間で止まっても `running` と `llm_rewrite` が残るので、次の実行が取り消しをやり直せる。
- `document` のときは、`spo:{repo}` の残す値に `cross_sha`（この時点の cross SPO の SHA-256。cross SPO が無ければ空の文字列）を入れる。3.2 で使う。`propagation` のときは前の値を引き継ぐ。伝播が cross SPO の末尾に足す監査記録（`cross-propagation.md`）は、作り直しと取り違えないように、見出しから末尾までを除き、残りの末尾の空白・改行も除いてから計算する。
- 取り消す範囲は、スクリプトの定数と `SKILL.md` の表の2か所になる。同じであることをテストで確かめる。
- stdout に `resume`（したこと `recorded`・`not_recorded`、取り消した単位 `dropped`、行った後の状態 `status`）を足す。
- 再開の記録が無い・壊れているとき、書き込みに失敗したときは、⚠️ を stderr に出して続ける。`finish-record` の成否と、`specout-finish.json` の `status` は変えない。
- 引数を渡すのは、`/xddp-04-specout` の「## Step A-Document」（伝播の後の再適用を含む）だけとする。`/xddp-investigate`・`/xddp-05-arch` の仕上げと、人のレビューの後に影響仮説を反映する仕上げには渡さない。

**手順書の変更**

| 場所 | 今 | 変更後 |
|---|---|---|
| `specout-finish.md` の Input | （なし） | `RESUME_CR_PATH`・`RESUME_SCOPE`（任意。工程4a の Step A-Document だけが渡す。渡されたら、手順0・8 の `finish-record` に `--resume-cr-path {RESUME_CR_PATH} --resume-scope {RESUME_SCOPE}` を付ける）を足す |
| 同 Output・手順8 | （なし） | `RESUME_STATE` = 手順8 の stdout の `resume`（渡されなかったとき・失敗したときは空）を足す |
| `SKILL.md`「## Step A-Document」の入力 | `… DESIGN_COCHANGE_MAX_DEPTH: {…}` | 末尾に `RESUME_CR_PATH: {CR_PATH}, RESUME_SCOPE: document`（伝播の後の再適用では `propagation`）を足す |
| 同、単位の記録 | 続けて単位の記録を合わせる: 書き換わったら「取り消す範囲」の表の行（…）を行ってから、`spo:{repo}` を `done` にする。書き換わらなければ `spo:{repo}` を `done` にする（…） | 単位の取り消しと `spo:{repo}` の記録は、`finish-record` が済ませている。`RESUME_STATE` の `dropped` が空でなければ、表のその行のレビューファイルを `backup` する。`RESUME_STATE` の `status` で、`DONE_UNITS` などを「## Resume Units」の決まり11 のとおり置き換える。`RESUME_STATE` が空なら ⚠️ で伝え、`drop` が失敗したとき（決まり11）と同じに扱う: `DONE_UNITS`・`BEGUN_UNITS`・`SAVED_NOTES`・`OUTPUTS_CHANGED`・`STALE_REVIEWS` をすべて空とし、続きの単位から順に行う。1つでも空の repo があれば、後の repo の `status` では置き換えず、Step A-cross を始めるまで空のままにする |
| 同、「再開の単位」の表 | `spo:{repo}` の残す値: — | `{"cross_sha": …}`（`finish-record` が書く） |
| 同、「取り消す範囲」の表の1・2行目 | （なし） | 「`finish-record` が行う」と足す。退避は今までどおり AI が行う |
| 同、影響仮説を直した場合の仕上げ | `RERUN_COMMAND` 以外は Step A-Document と同じ入力で適用する | `RERUN_COMMAND`・`RESUME_CR_PATH`・`RESUME_SCOPE` 以外は Step A-Document と同じ入力で適用する（`RESUME_CR_PATH`・`RESUME_SCOPE` は渡さない） |
| `resume-units.md` の決まり3・7・18 | （工程のスキルが `drop`・`done` を行う） | 工程4 の `spo:{repo}` は `finish-record` が行う、と足す。決まり18 の判定も同じ |

`backup` の前に止まっても、取り消したレビューは1回目からやり直しになり、そのときにレビューファイルを退避する（決まり4）。

### 3.2. B: 漏れた記録をレビューの前に補う

`artifact_lint.py --doc-type SPO` に `--resume-round {回数}` を足す。付いているときだけ、`xddp_resume.py` の関数で漏れた記録を補い、結果に `resume_record`（`recorded`・`skipped` とその理由）を足す。

付けるのは、`SKILL.md`「## Step A2」の repo ごとのレビューループだけとする。`/xddp-review`・ゲートの後の最終レビュー・cross のレビューでは付けないので、記録は変わらない。

- `invoke-reviewer.md`: 引数 `RESUME_RECORD`（任意、default: `false`。`DOCUMENT_TYPE` が `SPO` のときだけ使う）を足し、`true` なら手順1 のコマンドに `--resume-round {REVIEW_ROUND}` を付ける。
- `SKILL.md`「## Step A2」手順3 の 1.: 入力に `RESUME_RECORD: true` を足す。

| 補う単位 | 条件（すべて満たすとき） |
|---|---|
| `cross-spo`（値 `{"has_cross": true}`） | `cross-spo` の記録が、`begin` も含めて無い。cross SPO があり、`progress.md` の cross 行が `✅`。どれかの `spo:{repo}` に `cross_sha` があり（空の文字列も、あると数える）、そのどれも今の cross SPO の値（3.1 と同じ求め方）と違う（仕上げの後に作られた）。入力になる SPO を出力に持つ `review:` の単位が無い。記録すると `outputs_changed`・`inputs_changed` から消えるファイルが無い |
| `review:{検査中の SPO のレビューファイル}#f{n}` | n = 回数 − 1 で、1以上。レビューファイルの「レビュー回数」が n。`#f{n}` が `done` でない（`begin` だけなら補う）。`#r{n+1}` 以降・ループ全体の記録が無い |

- `gate:` で始まる単位があるときは、何も補わない（決まり2 で足りる）。
- `#f{n}` を記録しても、続きは n+1 回目のレビューから始まるので、人の直しも必ずレビューされる。
- 記録に失敗したときは ⚠️ を stderr に出して続ける。検査の結果と終了コードは変えない。
- cross かどうかは、PLAN-20261227-spo-lint-and-ripple-count が直した条件（直接の親フォルダの名前が `cross`）で見分ける。CR フォルダは SPO の位置（`04_specout` の親）から求め、フォルダの名前は使わない。
- `xddp-reviewer.md` には、`resume_record` は `cross_gate` と同じく、指摘として写さないと書く。

### 3.3. `cross-spo` の記録のコマンドを書く（`SKILL.md`）

「## Step A-cross」の終わりの文を変える。3.2 だけだと、cross SPO を作ってから最初のレビューまでの間（伝播を含む）に止まったとき、記録が無いため。

- 今: この Step をどの経路で終えるときも、最後に `cross-spo` を `done` にする（cross SPO を作らない・外したときは `--outputs` を付けない。`has_cross` は、この Step を終えたときの `HAS_CROSS`）。
- 変更後: この Step をどの経路で終えるときも、最後に、当たるほうのコマンドを実行する。`SKILL.md` にも、表ではなく次の形（コードブロック）で書く。

cross SPO を作った、または前回のものを使う:

```bash
PY=$(command -v python3 || command -v python) && echo '{"has_cross": true}' | "$PY" ~/.claude/skills/xddp-common/scripts/xddp_resume.py done --cr-path "{CR_PATH}" --step 4a --unit cross-spo --outputs "04_specout/cross/SPO-{CR}-cross.md" --inputs {各 repo の "04_specout/{repo}/SPO-{CR}.md" を空白区切り} --notes-stdin
```

cross SPO を作らない・外した:

```bash
PY=$(command -v python3 || command -v python) && echo '{"has_cross": false}' | "$PY" ~/.claude/skills/xddp-common/scripts/xddp_resume.py done --cr-path "{CR_PATH}" --step 4a --unit cross-spo --inputs {各 repo の "04_specout/{repo}/SPO-{CR}.md" を空白区切り} --notes-stdin
```

`resume-units.md` の `{RS}` は `PY=… && …` の形で、前に `echo … |` を置くと値が渡らないので使わない。
人が「外す」「このまま使う」に答えていれば、その答え（`keep_previous`）も値に入れる。続く「ただし、`HAS_CROSS` = true なのに…」の文は変えない。

---

## 4. 影響範囲

- 影響するスキル: `/xddp-04-specout`。`specout-finish.md` は `/xddp-investigate`・`/xddp-05-arch` も、`invoke-reviewer.md` は多くのスキルも読むが、引数を渡さなければ今と同じ動きをする。
- 影響する工程: 4a
- 後方互換性: 記録の形式は変えない。前の版で始めた CR も続けられる（`spo:{repo}` は、続きからの実行の仕上げで記録される）。
- `/xddp-review`・`/xddp-revise` を工程4a の途中で使っても、記録は変わらない。`/xddp-review` は 3.2 の引数を渡さず、`/xddp-revise` は機械検査を呼ばない。
- 残る弱点:
  - `cross-spo` は、3.3 のコマンドが飛ばされ、最初のレビューの前に止まると残らない。続きから始めると cross SPO を作り直す（今と同じ）。
  - 3.2 は安全側に倒すので、補わないことがある（前回の cross SPO をそのまま使ったとき、repo のレビューがすべて済んでいるときなど）。その場合も今と同じになる。
  - 1回目のレビューの直後に止まったときは、レビューの記録が残らないことがある。そのときは1回目からやり直す。cross のレビューの記録も今と同じ。
- 設計上の妥協: `artifact_lint.py` は、これまで何も書かなかった。`--resume-round` が付いたときだけ、再開の記録を書く。必ず動いている手順がほかに無いためで、ADR に残す。
- 並行する作業:
  - PLAN-20261227-spo-lint-and-ripple-count を先に実装する。`artifact_lint.py`・`specout_bfs.py`・その2つのテスト・`xddp-reviewer.md`・`README.md` が重なるので、その実装が終わった版を元にする。
  - PLAN-20261226-gate-message-by-script とは、`README.md` のほかに重なるファイルは無い見込み。実装の前に確かめる。
  - 工程4 の分割（`d7ff312`）は `main` に入っている。

---

## 5. 確認項目

### 5.1. 実装のとき（0 トークン）

記録（3.1）:
- [x] 3.1 の「`--status ok` の動き」の3つの場合。引数なし・記録ファイルなし・壊れた記録・2回続けた仕上げ（伝播の後）
- [x] レビューが済んだ SPO の LLM の欄が書き直されたとき、`finish-record` の直後に止まっても、次の実行でその SPO と cross がレビューされる
- [x] 前の `spo:{repo}` の記録が無く、レビューの記録だけがある SPO を人が直したとき、直しが `outputs_changed` に残る
- [x] 再開の記録を保存した後、`specout-finish.json` を `ok` にする前に止まっても、次の実行が取り消しをやり直す
- [x] 記録の保存に失敗したとき・引数が無いときは、`resume` が空になる。手順書に、空のときは終わった単位の一覧を空にし、Step A-cross を始めるまで戻さないと書いてある
- [x] スクリプトの取り消す範囲と、`SKILL.md` の表の1・2行目が同じ
- [x] AI が修正した（`#f1` が `done` の）SPO は、人の直しとみなさずに記録する
- [x] 仕上げが途中で止まって再実行したとき、`resume_changed` と `llm_rewrite` が引き継がれる。止まっている間の人の直しも残る
- [x] `ok` の `specout-finish.json` の内容と、`finish-needed` の結果が今と同じ
- [x] `/xddp-investigate`・`/xddp-05-arch` の仕上げと、人のレビューの後の仕上げでは、`spo:{repo}` の記録が変わらない

補う（3.2）:
- [x] 3.2 の表の各条件で、補う・補わない。`--resume-round` なし・`gate:` あり・cross 行が `✅` でないときは、記録が変わらない
- [x] 人が直した SPO があるときは、`cross-spo` を補わない
- [x] レビューの記録がある repo が1つでもあるときは、`cross-spo` を補わない
- [x] 初めて cross SPO を作ったとき（`cross_sha` が空の文字列）は補う。仕上げの後に作り直されていない、または伝播の監査記録が足されただけ（見出しの前に空行が入った場合を含む）なら補わない
- [x] `/xddp-review` と同じ引数では、レビューの1回目の後に止まった記録が変わらない
- [x] 試験の写し（`~/xddp-eval/split-20261226/snaps/t1-3` のコピー）で、`finish-record` の2段階（伝播の後の再適用と同じ）が `spo:` 2件を記録する
- [x] 3.3 の2つのコマンドを、空白を含むパスでも実行できる

全体:
- [x] `make test` が緑
- [x] CLAUDE.md・README・ADR の記述と合う
- [x] 特定ドメイン（Web・業務・組み込み）への偏りがない

実施の結果（2026-12-27）: `make test` の対象（テストと refcheck）を並行で実行し、2319件すべて成功、refcheck は errors=0（warnings=2 は以前からある `invoke-reviewer.md` のもの）。試験の写し `t1-3` のコピーでは、`document`・`propagation` の2段階とも `spo:` 2件が記録された。5.2 は未実施。

### 5.2. 動作（トークンを使う。始める前にユーザーに確かめる）

シード確認に答えて再開する場面を、修正の前（2回）と後（1回）で比べる。CR-2026-910、Haiku、開始点は `snaps/s4a-2`。

- **修正前:** 済んでいる `t1`・`t2-2` を使い、新しくは動かさない。2回とも `scope` だけだった（`t2-2` はレビューの前に止めたので、比べるのは `spo:` と `cross-spo`）。
- **修正後:** 1回、人のレビュー待ちまで進める。費用の目安は、`t1` の実績から約 $3。不合格か、判断に迷う結果なら、2回目に進む前にユーザーに相談する（初めは2回の予定だった。修正前は調べた範囲ですべて `scope` だけなので、1回で違いが分かるとして、2026-12-27 にユーザーの了解を得て減らした）。

| 見ること | 合格の条件 |
|---|---|
| `spo:device-svc`・`spo:notify-svc` | 仕上げの直後に記録されている |
| `cross-spo` | 最初のレビュアーが起動する前に記録されている（3.3 のコマンドと 3.2 のどちらで残ったかも書き出す） |
| レビューの単位 | 残った単位を書き出す（合否には使わない。残る弱点の大きさを見るため） |

1回で分かるのは大きな問題が無いことまでで、漏れが起きないことの証明にはならない。Haiku 以外は確かめない。
CLAUDE.md が求める `make smoke-full PHASE=04` の代わりに、この試験を行う。見たいのは、シード確認に答えて再開した後の記録で、開始点と答えを決めて比べる必要があるため（`make smoke-full` がこの場面を通るかは確認していない）。

**結果（2026-12-27、`t3`、1回）: 合格。** 人のレビュー待ちまで進んだ。費用は約 $4.7（目安の $3 を超えた）、46分。
- `spo:device-svc`・`spo:notify-svc`: 仕上げ（`finish-record`）の成功と同時に記録された。伝播の後に仕上げ直した `spo:notify-svc` も記録し直された。
- `cross-spo`: 最初のレビュアーの前に、3.3 のコマンドで記録された（1度目は AI がコマンドを書き換えて失敗し、すぐ正しい形でやり直した）。3.2 の補いは、記録があったので何も足していない。
- レビューの単位: 両 repo の `#r1`・`#f1`・`#r2`・`#f2` とループ全体、cross の `#r1`・`#f1` とループ全体が残った。両 repo は3回目のレビューも行ったが、`#r3` は無い（ループ全体の記録はある）。

---

## 6. レビュー

AIレビュー結果: [PLAN-20261227-specout-resume-record-review.md](review/PLAN-20261227-specout-resume-record-review.md)

---

## 7. 承認

| 項目 | 内容 |
|---|---|
| 承認者 | ユーザー（チャットで承認） |
| 承認日 | 2026-12-27 |
| 備考 | AI レビューは4回目で合格。5.2 の試験は、ユーザーの了解を得て Haiku で1回行い、合格した。コミット・`main` へのマージ・プッシュは、別にユーザーの承認を得た（いずれも 2026-12-27） |
