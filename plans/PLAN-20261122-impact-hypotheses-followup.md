# PLAN-20261122-impact-hypotheses-followup

作成日: 2026-11-22  
ステータス: 草案 / 承認待ち / 承認済み / **実装完了**

---

## 1. 背景・目的

PLAN-20261102-impact-hypotheses（以下 ②。コミット 5f3b5bf で実装完了）の実装をプランと節ごとに突き合わせた（2026-11-22。読み取りだけの監査）。
動作の誤り・抜け（🔴）は無かったが、次の食い違い・穴が見つかった。#1・#3 は②のプランで決めておくべきだった穴、ほかは実装の小さな抜けである。

| # | 内容 | 確かめた事実 |
|---|---|---|
| 1 | ユースケースの一覧を `{CR_PATH}/04_specout/work/usecases.md` に書く。CLAUDE.md「中間ファイルを出す工程は、`{工程}/{repo}/work/` … に置く」に反する | `xddp-04-specout/SKILL.md` の Step A-Prelim 手順0。`xddp_review_brief.py` の docstring は「`{repo}` 階層を持たない工程の `{工程}/work/` は対象外」とし、この深さの `work/` を人のレビューの対象から外さない（`work` という名前の repo にも見える） |
| 2 | `assemble-spo` の入力の指紋に入るのは §5.8 の本文（`spo-section` の出力。表は最大 30 行）だけ。document agent は §7・§9 を影響仮説のファイル全体（`HYPOTHESES_FILE`）から書くので、表に載らない仮説だけが変わると document agent が再起動されず、§7・§9 が古いまま残る | `specout_bfs.py` の `_inputs_fingerprint` の `hypotheses_section` |
| 3 | 仮説の確認（Step A-Prelim 手順5）をやり直さない経路がある。① Step A-Seed で人が「編集した」と答えて影響仮説のファイルを直接直した場合（手順1 へ戻るだけ）、② 5.a が書式の誤りで止まり人が直した場合（指示の後のやり直しは「5.a・5.b はやり直さず」）、③ 5.a が失敗したとき、前の回の `digest.md` が残っていればそれを提示する | `xddp-04-specout/SKILL.md` の Step A-Prelim 手順5・Step A-Seed の「影響仮説の指示」「『編集した』と答えた場合」 |
| 4 | 手順5.b の `specout_fieldtrace.py` の終了コード 2（使い方の誤り）の扱いが書かれていない（0・1・5 だけ） | `specout_fieldtrace.py` の docstring は 0／1／2／5 |
| 5 | 下調べのエージェント（`PRELIM_MODE: hypotheses`）は `check.json` の `shortages` のキーと各要素のキー（`fact_id`・`cc_id`・`cochange` 等）を読むが、この書く側→読む側の組にテストが無い（②の 3.15 の H1〜H8 に無い） | `xddp-04-specout/impact-hypotheses.md`「## PRELIM_MODE: hypotheses の手順」 |
| 6 | S6 は、§5.8 に表の行か何かの文があれば通す。`spo-section` が書く文（「影響仮説は作っていない」・要約の行）で判定していない | `artifact_lint.py` の S6 |
| 7 | `ripple-engine-setup.md` の冒頭のスコープには新しい呼び出し元（工程4a の仮説の確認）を足したが、本文の「`EFFECTIVE_SLICE_ENGINE` は…に渡す」の列挙に無い | 同ファイル「## Ripple Engine Setup」の本文 |
| 8 | `SPECOUT_SLICE_PYTHON_BIN` の `KEY_DOCS` の使い手に、工程4a の仮説の確認（`specout_fieldtrace.py --stage specout`）が無い | `xddp_config.py` の `KEY_DOCS` |

監査の #9（`impact-hypotheses.md` の見出しの表記がプランと違う）は表記だけなので扱わない。

---

## 2. 変更対象ファイル

| ファイル | 変更種別 | 概要 |
|---|---|---|
| `ClaudeCode/.claude/skills/xddp-04-specout/SKILL.md` | 修正 | #1 ユースケースの一覧の場所（setup 対象 repo ごと）、#3 仮説の確認の手順の切り出し・`{HW}/` の削除・やり直し、#4 5.b の終了コード |
| `ClaudeCode/.claude/skills/xddp-04-specout/scripts/specout_bfs.py`・`tests/test_specout_bfs.py` | 修正 | #2 `assemble-spo --hypotheses-file`（指紋に影響仮説のファイル全体を入れる） |
| `ClaudeCode/.claude/skills/xddp-common/procedures/specout-finish.md` | 修正 | #2 手順5 の `assemble-spo` に `--hypotheses-file` を渡す |
| `ClaudeCode/.claude/skills/xddp-common/scripts/impact_hypotheses.py`・`tests/test_impact_hypotheses.py` | 修正 | #5 `shortages` のキー・`reason` の値の定数と書く側→読む側のテスト、#6 `spo-section` の要約の行の定数 |
| `ClaudeCode/.claude/skills/xddp-04-specout/impact-hypotheses.md` | 修正 | #5「## PRELIM_MODE: hypotheses の手順」の表に、読む側が使うキー（`hypothesis_id`・`user`・`target`・`reason`）を書く |
| `ClaudeCode/.claude/skills/xddp-common/scripts/artifact_lint.py`・`tests/test_artifact_lint.py` | 修正 | #6 S6 の判定 |
| `ClaudeCode/.claude/skills/xddp-common/procedures/ripple-engine-setup.md` | 修正 | #7 本文の列挙 |
| `ClaudeCode/.claude/skills/xddp-common/scripts/xddp_config.py` | 修正 | #8 `KEY_DOCS` |
| `README.md` | 修正 | #1 `04_specout/work/usecases.md` の記述を repo ごとの場所に直す。#3 `/xddp-04-specout` の行の中間ファイルの説明で、`hypotheses/` は仮説の確認のたびに作り直す（「下書き以外は削除せず残す」の例外）ことを書く |
| `plans/PLAN-20261102-impact-hypotheses.md` | 修正 | 3.6 (a) の `usecases` の出力先を直したことを注記する（プランの記録を実装と合わせる） |

---

## 3. 変更内容

### 3.1 #1 ユースケースの一覧の場所（`xddp-04-specout/SKILL.md`・`README.md`）

**変更前:** Step A-Prelim 手順0 で、repo によらず1回、`usecases --out {CR_PATH}/04_specout/work/usecases.md` を実行し、`USE_CASES_FILE` にする。

**変更後:** 手順0 を「setup 対象の全 repo（下調べを再利用と判定した repo を含む）について」にし、`--out {CR_PATH}/04_specout/{repo}/work/usecases.md` に書く。`USE_CASES_FILE[repo]` = その場所（exit が 0 以外ならその repo は空にし、stderr を表示して続ける）。
「起動対象」ではなく「setup 対象」にするのは、手順5（仮説の確認）・5.c の `PRELIM_MODE: hypotheses` の起動・Step A-Seed の仮説の確認のやり直し（3.3）が、起動対象に入らない再利用の repo も対象にするため。手順0 は、再利用の判定と残骸の削除（setup 対象 repo ごとのループ）の後、かつ下調べのエージェントの初回起動より前に置く（`work/usecases.md` は残骸の削除の一覧に入れない。毎回書き直すので不要）。
下調べのエージェントの起動（初回・`PRELIM_MODE: hypotheses`）には `USE_CASES_FILE: {USE_CASES_FILE[repo]}` を渡す。内容は repo によらず同じ（スクリプトだけで、トークンは増えない）。
`USE_CASES_FILE` を `USE_CASES_FILE[repo]` に置き換える SKILL.md 内の箇所（実装時に grep で全件を確かめる）: Step A-Prelim 手順0 の定義（exit 0 時の代入・空にする文）、下調べのエージェントの初回起動の入力、`PRELIM_MODE: hypotheses`（5.c）の起動の入力、Step A-Seed の仮説の確認のやり直しから呼ぶ 5.c の入力。置き換え後、単独の `USE_CASES_FILE`（`[repo]` の無い参照）が SKILL.md に残っていないことを確認項目（5.）で確かめる。
README の `04_specout/work/usecases.md` の記述を `04_specout/{repo}/work/usecases.md` に直す。

**理由:** 中間ファイルを `{工程}/{repo}/work/` に置く決まり（CLAUDE.md）に合わせ、`xddp_review_brief.py` がレビューの対象から外すようにする。

### 3.2 #2 入力の指紋に影響仮説のファイル全体を入れる（`specout_bfs.py`・`specout-finish.md`）

**変更前:** `assemble-spo --hypotheses-section-file FILE` の内容（§5.8 の本文）だけを `inputs_fingerprint` に入れる。

**変更後:** `assemble-spo` に `--hypotheses-file FILE`（任意）を足す。指定したときは、そのファイルの内容の SHA-256 を `inputs_fingerprint` に入れる（§5.8 の本文は今までどおり入れる）。SPO の本文は変えない。
- 付けないとき: 指紋の項目を足さない（指紋は今と同じ）。
- 付けたがファイルが無いとき: 空の内容の SHA-256 を入れる（付けたことは指紋に表れる。付けないときとは指紋が変わる）。`specout-finish.md` は「ある場合」だけ付けるので、この場合は人の手での呼び出しに限られる。
`specout-finish.md` の手順5 の `assemble-spo` に、影響仮説のファイルがある場合は `--hypotheses-file {OUT}/SPO-{CR}-hypotheses.md` を足す。
`specout_bfs.py` の docstring の使い方（`assemble-spo` の行）に `[--hypotheses-file HYPOTHESES_MD]` を足し、`_inputs_fingerprint` の docstring の指紋の項目の列挙に「影響仮説のファイル〔--hypotheses-file〕」を足す。`--help` にも出る。
テスト: (1) 影響仮説のファイルの表に載らない行（31行目以降の仮説）だけを変えると `inputs_changed` が true になる。(2) `--hypotheses-file` を付けないときの指紋は今と同じ（既存のテストの期待値が変わらない）。(3) 付けたがファイルが無いときは、付けないときと指紋が違い、同じ条件で2回実行すると `inputs_changed` が false。

**理由:** document agent が §7・§9 を書く入力（影響仮説のファイル全体）が変われば、document agent をやり直すため（②の 3.7 の意図）。

### 3.3 #3 仮説の確認のやり直し（`xddp-04-specout/SKILL.md`）

**変更前:**
- 手順5 は、`check.json` が無いか古い repo で a〜d を行う。a が失敗すると b・c を行わない（前の回の `check.json`・`digest.md` は残る）。
- Step A-Seed の影響仮説の指示の後は、5.c・5.d だけをやり直す（5.a・5.b はやり直さない）。「編集した」と答えた場合は手順1 へ戻るだけ。

**変更後:** 手順5 を「対象の判定」と「repo ごとの確認（消す → 分岐 → a〜d）」に分け、Step A-Seed のやり直しは後者を呼ぶ。

手順5 の変更後の文の案（SKILL.md。a〜d の本文は今のまま。新しい文は前置き〔`{OUT}`・`{HW}`・`PY` の定義と `HYP_NOTES` の初期化。今の文の位置を (1) の前に移す〕・(1)・(2)・「仮説の確認の手順」の a より前の箇条）:

```
5. **仮説の確認:**
   `{OUT}` = `{CR_PATH}/04_specout/{repo}`、`{HW}` = `{OUT}/work/hypotheses`、`PY` = `$(command -v python3 || command -v python)`。
   `PRELIM_FAILED_REPOS` を除く setup 対象の全 repo（再利用と判定した repo を含む）について、`HYP_NOTES[repo]` を空で始める
   （Step A-Seed の提示に使う。(1) の判定より前に空にする）。
   (1) 対象の判定: `PRELIM_FAILED_REPOS` を除く setup 対象 repo（再利用と判定した repo を含む）のうち、
       次の「仮説の確認の対象の条件」に当てはまる repo を、先にすべて決める（以下の (2) で `{HW}/` を消すので、消す前に決める）。
       **仮説の確認の対象の条件**（Step A-Seed の「編集した」の経路も同じ条件を使う）:
       - `{OUT}/SPO-{CR}-hypotheses.md` がある: `{HW}/check.json` が無い、または `{OUT}/work/prelim-index.md`・
         `{OUT}/SPO-{CR}-hypotheses.md` のどちらかより古い。
       - `{OUT}/SPO-{CR}-hypotheses.md` が無い: `{HW}/` のディレクトリがある、または `HYP_NOTES[repo]` に
         「影響仮説のファイルが無い」の行が無い（人が影響仮説のファイルを消した場合に、古い結果を消して案内を出すため）。
         ※手順5 の中では直前で `HYP_NOTES` を空にするので、この「行が無い」は常に成り立つ（影響仮説のファイルが無い repo は手順5 では必ず対象になる）。この条件が絞り込みとして効くのは Step A-Seed の「編集した」の経路だけである。
   (2) 判定した各 repo について「仮説の確認の手順」を行う。
   **仮説の確認の手順**（repo 1つについて。Step A-Seed のやり直しからも呼ぶ）:
   - `HYP_NOTES[repo]` を空にする。
   - `{HW}/` をディレクトリごと消す（中の `elements.json`・`cochange-candidates.json`・`cochange-candidates.md`・
     `cochange-digest-SPO-{CR}.md`・`check.json`・`digest.md`・`spo-section.md` 等を含む。前の回の結果を提示・再利用しないため。
     a〜c の各スクリプトは出力先の親ディレクトリを作る）。
   - `{OUT}/SPO-{CR}-hypotheses.md` が無ければ、`HYP_NOTES[repo]` に「影響仮説のファイルが無い。…」を足し、a〜d を行わない。
   - a〜d（今のまま。c の `--metrics` の付け方も今のまま）。
```

手順5 の前置きで全 repo の `HYP_NOTES` を空にするため、仮説の確認の対象にならなかった再利用 repo でも前の回の注記（5.b の注記・「影響仮説のファイルが無い」の案内）は示されない。これは今と同じで、示される内容は変わらない（`HYP_NOTES` はファイルに残さないセッション内の変数である。今の SKILL は、手順5 で確認の対象になった repo だけを空で始め、対象外の repo には値を入れない。このため、前の回の注記は今も示されない。前の回の結果は、`{HW}/digest.md` が残っていれば提示される）。

Step A-Seed の提示は、`{HW}/digest.md` が無ければその転記を省き、`HYP_NOTES[repo]` だけを示す（今の「`digest.md` があれば」の条件のままでよい）。

Step A-Seed の変更後の文の案:

```
  どちらの後も、その repo で Step A-Prelim 手順5 の「仮説の確認の手順」を行う。手順1 へ戻る（再提示）。
- 「編集した」と答えた場合: setup 対象 repo（`PRELIM_FAILED_REPOS` を除く）のうち、Step A-Prelim 手順5 の
  「仮説の確認の対象の条件」に当てはまる repo を先にすべて決め、それぞれで「仮説の確認の手順」を行う。手順1 へ戻る。
```

- 「仮説の確認の手順」は c の `--metrics` の付け方を含めて手順5 と同じにする（`check --metrics` は同じ CR・repo の行を置き換えるので、やり直しても repo ごとに1行のまま。5.a が書式の誤りで止まった repo も、人が直した後のやり直しで metrics の行が記録される）。今の「`CHECK_CMD` に `--metrics` を付けない」「5.a・5.b はやり直さず」の文は消す。
- 影響仮説のファイルが無い repo も、`{HW}/` のディレクトリがあれば「仮説の確認の対象の条件」に当てはまり、(2) で `{HW}/` をディレクトリごと消す（一度案内を出した repo は `{HW}/` が無く `HYP_NOTES` に案内があるので、次の「編集した」では対象にならない）。このため、人が影響仮説のファイルだけを消した場合（手順5 より前でも、Step A-Seed の確認中に消して「編集した」と答えた場合でも）、古い `digest.md` は示さず、「影響仮説のファイルが無い」の案内を示す。
- README の `/xddp-04-specout` の行の中間ファイルの説明（「下書き以外は削除せず残す」）に、`hypotheses/` は仮説の確認のたびに作り直すことを足す。`{HW}/` のファイルを読む他の実行時ファイルは `xddp-specout-prelim-agent.md`（`check.json`・`cochange-digest-SPO-{CR}.md` を入力として受け取るだけ）と `specout-finish.md` 4.9（無ければ作る・無ければ渡さない）で、消しても扱いは変わらない。

**理由:** 人が影響仮説のファイルを直した（判定・仮説の追加・書式の誤りの修正）後に、変わる事実から①の候補（5.b）と検査（5.c）を作り直し、古い結果を示さない・再利用しないため。Step A-Seed の指示の経路と直接の編集の経路で扱いを揃える（Step A-Seed の後の経路は §4 のスコープ外を参照）。

### 3.4 #4 手順5.b の終了コード（`xddp-04-specout/SKILL.md`）

**変更前:** 5.b は exit 0・1・5 の扱いだけを書く。

**変更後:** 「その他の exit 非0（2＝使い方の誤り等）: stderr を表示して停止する」を足す（5.c の「その他の exit 非0」と同じ扱い）。

**理由:** 使い方の誤りは SKILL の呼び出しの誤りで、`HYP_NOTES` に残して続けると気づけないため。

### 3.5 #5 `check.json` の不足のキーの書く側→読む側のテスト（`impact_hypotheses.py`・テスト）

**変更前:** 種類名は定数 `SHORTAGE_KINDS`（`SHORTAGE_LABELS` のキー）だが、各要素のキーと `knowledge_mismatch` の `reason` の値は `run_check` の中の文字列。下調べのエージェントは `impact-hypotheses.md`「## PRELIM_MODE: hypotheses の手順」に書かれたキー・理由の文を読む。

**変更後:** 次を `impact_hypotheses.py` の定数にし、`run_check` はこの定数で JSON を書く。
- `SHORTAGE_FIELDS`: 種類ごとの要素のキーの組（書く側が書くキーすべて。今の `run_check` のキーのまま）。
- `SHORTAGE_READER_KEYS`: 種類ごとに、読む側（`PRELIM_MODE: hypotheses` の手順）が使うキーの組。`SHORTAGE_FIELDS` の部分集合とする。約束として次に決める:

| 種類 | 読む側が使うキー |
|---|---|
| `knowledge_missing` | `fact_id`・`cc_id`・`cochange` |
| `knowledge_mismatch` | `hypothesis_id`・`cc_id`・`cochange`・`reason` |
| `fieldtrace_missing` | `key` |
| `unverified` | `hypothesis_id`・`user` |
| `facts_uncovered` | `fact_id`・`target` |
| `related_not_located` | `hypothesis_id`・`user` |
| `human_rejected` | `hypothesis_id`・`user` |

- `MISMATCH_REASON_NOT_IN_KNOWLEDGE` = 「知見に無い番号」、`MISMATCH_REASON_USER_DIFFERS` = 「使う側が一緒に直すもののキーと違う」（今の値のまま）。
- `impact-hypotheses.md`「## PRELIM_MODE: hypotheses の手順」の表は、`SHORTAGE_READER_KEYS` のキーを `` `キー` `` の形で書く（今書いていない `hypothesis_id`・`user`・`target`・`reason` を、行うことの文の中に足す）。理由の文は今のまま（定数と同じ文）。

テスト: (1) 各不足を起こす見本で `check` を実行し、`shortages` の種類ごとの要素のキーの組が `SHORTAGE_FIELDS` と一致する。`knowledge_mismatch` の2つの理由の見本で `reason` が2つの定数のどちらかになる。(2) `SHORTAGE_READER_KEYS` が各種類で `SHORTAGE_FIELDS` の部分集合。(3) `impact-hypotheses.md` の「## PRELIM_MODE: hypotheses の手順」の節に、各種類名（`` `knowledge_missing` `` 等）、その種類の `SHORTAGE_READER_KEYS` の各キー（`` `fact_id` `` 等）、2つの理由の定数の文が書かれている（ファイルを読んで確かめる）。

**理由:** 書く側（スクリプト）と読む側（LLM が読む参照ファイル）の食い違いをテストで止める（②の 3.15 と同じ考え方。読む側は LLM なので import できず、参照ファイルとの一致をテストで固定する）。

### 3.6 #6 S6 の判定（`artifact_lint.py`・`impact_hypotheses.py`）

**変更前:** §5.8 に表の行か何かの文があれば通す。

**変更後:** §5.8 に、表のデータ行・「影響仮説は作っていない」の文（`NO_HYPOTHESES_TEXT`）・`spo-section` が必ず書く要約の行の書き出し（`impact_hypotheses.py` の定数 `SPO_SUMMARY_PREFIX` = 「使う側の仮説 」にし、`render_spo_section` もこの定数で書く）で始まる行のいずれも無ければ warning にする。プレースホルダーだけの行の検出は今のまま。
テスト: `spo-section` の出力を差し込んだ SPO は通る（行あり／影響仮説のファイルが無い／ファイルはあるが表に載る仮説が無い〔要約の行だけ〕／「⚠️ 機械検査で残った不足」の行が先頭に来る、の4つ）。手で無関係な文だけを書いた §5.8 は warning。

**理由:** スクリプトが §5.8 を書けていないことを、スクリプトが書く文の有無で見つけるため（②の 3.10 の意図）。

### 3.7 #7 `ripple-engine-setup.md` の本文

**変更前:** 「`EFFECTIVE_SLICE_ENGINE` は、状態ファイルを新しく作る調査の `seed-preview` と `init` に渡す。」

**変更後:** 「`EFFECTIVE_SLICE_ENGINE` は、状態ファイルを新しく作る調査の `seed-preview` と `init`、xddp-04-specout の仮説の確認の `specout_fieldtrace.py candidates --stage specout` に渡す。」（後続の文は変えない）

**理由:** 冒頭のスコープと本文の列挙を合わせる。

### 3.8 #8 `xddp_config.py` の `KEY_DOCS`

**変更前:** `SPECOUT_SLICE_PYTHON_BIN` の使い手は「波紋調査（xddp-04-specout・xddp-investigate・xddp-05-arch）・一緒に直す候補（xddp-06-design Step A2.5）」。

**変更後:** 「…・一緒に直す候補（xddp-06-design Step A2.5）・影響仮説の確認（xddp-04-specout Step A-Prelim）」を足す。`load --list-keys` で確かめる。

**理由:** 工程4a でも `specout_fieldtrace.py` をこの Python で実行するため。

### 3.9 ②のプランへの注記（`plans/PLAN-20261102-impact-hypotheses.md`）

3.6 (a) の `usecases` の出力先の文の後に「（PLAN-20261122-impact-hypotheses-followup で repo ごとの `{CR_PATH}/04_specout/{repo}/work/usecases.md` に直した）」を足す。

**理由:** プランの記録を実装と合わせ、後から読む人が古い場所を正と取り違えないようにする。

---

## 4. 影響範囲

- 影響するスキル・コマンド: `/xddp-04-specout`（Step A-Prelim・Step A-Seed）。共通プロシージャ `specout-finish.md` を通して `/xddp-investigate`・`/xddp-05-arch` の SPO の仕上げ（指紋が変わる）。
- 影響する工程: 工程4a。人が影響仮説のファイルを直した後の再提示で、スクリプト（elements・candidates・check）が増える（トークンは増えない。不足があれば下調べのエージェントを1回起動するのは今と同じ）。
- 指紋: `--hypotheses-file` を足すので、既存の CR の SPO の仕上げを再実行すると、初回は document agent が再起動されうる（後方互換性は考慮しない。CLAUDE.md「後方互換性ポリシー」）。
- `USE_CASES_FILE` の場所が repo ごとになる。下調べのエージェントの入力の名前・形式は変わらない。
- `impact-hypotheses.md` の表の文が増える（下調べのエージェントが `PRELIM_MODE: hypotheses` で読む。数十トークン程度）。
- 後方互換性: 考慮しない。

**スコープ外（揃えない経路）:**
- Step A-Seed の後（波ループ中・完了後）に人が影響仮説のファイルを直して `{RERUN_COMMAND}` を再実行する経路では、`specout-finish.md` 4.9.1 は check だけをやり直し、5.a・5.b（変わる事実からの①の候補の作り直し）はやり直さない。このため、その経路で人が変わる事実を足す・変えると、`{HW}/cochange-candidates.json` は前の Step A-Prelim／Step A-Seed の時点の候補のままで check に渡る（写しの追跡の漏れの検査が古い候補で行われる）。
  揃えるには `specout-finish.md`（`xddp-investigate`・`xddp-05-arch` も使う共通プロシージャ）で `specout_fieldtrace.py` と Ripple Engine Setup を行う必要があり、本プランの範囲（②の実装の抜けの手直し）を超えるので、扱わない。PLAN-20261122-hypotheses-recheck-in-finish で扱う。

**デグレードのリスク:**
- 手順5 で `{HW}/` を消すので、対象の判定（`check.json` が無いか古い）を消す前にすべて済ませる（消してから判定すると毎回すべての repo が対象になる）。3.3 の文の案で (1) 判定 → (2) 消す → a の順に固定する。Step A-Seed の「編集した」の経路も同じ順にする。
- 手順0 の対象を setup 対象 repo（再利用を含む）にしないと、再利用の repo の手順5・5.c・Step A-Seed のやり直しで `USE_CASES_FILE[repo]` が決まらない。3.1 で setup 対象にする。
- `--hypotheses-file` を付けない呼び出し（`xddp-investigate` 等の他の経路で影響仮説のファイルが無い場合）の指紋は今と同じであることをテストで確かめる。
- `SHORTAGE_FIELDS` で JSON を書くように直すとき、キーの組・順序を変えない（`check.json` を読む `spo-section`・`digest` の描画と、既存のテストの期待値が変わらないこと）。

---

## 5. 確認項目

- [ ] `make test`（refcheck・全 unittest）が緑
- [ ] 3.2・3.5・3.6 のテストが通る
- [ ] Step A-Seed で「編集した」と答えた後に、影響仮説のファイルを直した repo で「仮説の確認の手順」（消す・a〜d）がやり直され、`digest.md` が今の内容になる（smoke。ユーザーが実施）
- [ ] Step A-Seed の影響仮説の指示（判定・仮説の追加）の後に、その repo で「仮説の確認の手順」（5.a・5.b を含む）がやり直される（smoke。ユーザーが実施）
- [ ] 5.a が書式の誤りで止まった repo で、前の回の `digest.md`・`cochange-candidates.json` が提示・再利用されない。人が直した後のやり直しで metrics の `hypothesis_summary` の行が repo ごとに1行記録される（確認方法: 手動。影響仮説のファイルの書式を壊した CR を用意して手順5 を実行し、直した後に Step A-Seed で「編集した」と答えて metrics.jsonl を見る）
- [ ] `grep -n 'USE_CASES_FILE' ClaudeCode/.claude/skills/xddp-04-specout/SKILL.md` で、`USE_CASES_FILE[repo]` 以外の単独参照が残っていない
- [ ] SKILL.md の手順5 が「(1) 対象の判定 → (2) `{HW}/` を消す → 分岐 → a〜d」の順になっている（消してから判定していない）。Step A-Seed の「編集した」の経路も同じ順
- [ ] Step A-Seed の確認中に人が影響仮説のファイルだけを消して「編集した」と答えた repo で、`{HW}/` が消され、再提示に古い `digest.md` が出ず「影響仮説のファイルが無い」の案内が出る（smoke。ユーザーが実施）
- [ ] 手順5 (1) と Step A-Seed の「編集した」の経路が、同じ「仮説の確認の対象の条件」を参照している
- [ ] 下調べを再利用した repo にも `USE_CASES_FILE[repo]`（`{CR_PATH}/04_specout/{repo}/work/usecases.md`）が手順5.c・Step A-Seed のやり直しで渡る
- [ ] ユースケースの一覧が `{CR_PATH}/04_specout/{repo}/work/usecases.md` にでき、`xddp_review_brief.py` の人のレビューの対象に入らない
- [ ] SKILL.md の手順5.b に「その他の exit 非0（2＝使い方の誤り等）: stderr を表示して停止する」がある（3.4）
- [ ] `ripple-engine-setup.md` の本文の列挙に `specout_fieldtrace.py candidates --stage specout` がある（3.7）
- [ ] `specout_bfs.py assemble-spo --help` と docstring に `--hypotheses-file` が出る（3.2）
- [ ] `xddp_config.py load --list-keys` に 3.8 の使い手が出る
- [ ] 実行時ファイルに設計根拠・プランへの参照を書いていない（refcheck 検査F）
- [ ] 特定ドメインへの偏りがないか

---

## 6. レビュー

AIレビュー結果: [plans/review/PLAN-20261122-impact-hypotheses-followup-review.md](review/PLAN-20261122-impact-hypotheses-followup-review.md)

---

## 7. 承認

| 項目 | 内容 |
|---|---|
| 承認者 | |
| 承認日 | |
| 備考 | |
