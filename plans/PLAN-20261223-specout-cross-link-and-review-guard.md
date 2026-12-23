# PLAN-20261223-specout-cross-link-and-review-guard

作成日: 2026-12-23  
ステータス: **承認済み・実装済み（検証中）**（D1＝案 A・D2＝案 A。AI レビューはラウンド 5 で合格。実装と `make test` は完了。`make smoke-full`・`setup.sh`・CR-2026-910 の再実行は未実施）

---

## 1. 背景・目的

fullrun-20261220（CR-2026-910）の工程4a で、device-svc の SPO レビューが次の 2 件を指摘した（`xddp/CR-2026-910/04_specout/device-svc/review/04_specout-review.md` 42〜43 行目）。

- **指摘 #11**: SPO のリンクにプレースホルダ `{CR番号}` が残る。§6 の `SPO-{CR番号}-funcmap.md`（521 行）と、§8 の `../cross/SPO-{CR番号}-cross.md`（560 行）。同じ原因の残りが §5.8 の説明文（`SPO-{CR番号}-hypotheses.md`、500 行）にもある。notify-svc の SPO も同じ。
- **指摘 #12**: リンク先 `cross/SPO-CR-2026-910-cross.md` が存在しない。`04_specout/cross/` ディレクトリ自体が無く、progress.md 94 行目も cross が「⏳ 未着手」。

この 2 件はツール側の別々の問題である。

- **修正 1**（#11）: assemble-spo が、既存の SPO の §5.8・§6・§8 にある `{CR番号}` を置換しない。あわせて、cross を作らない CR（単一リポジトリ、またはリポジトリ間の依存なし）では、リンクが実在しないままになる。
- **修正 2**（#12）: cross SPO が無いまま、各 repo の SPO レビュー（Step A2）に進めてしまう。手順書の文章だけに頼らず、レビュー直前のスクリプト（`artifact_lint.py`）で止める。

### 1.1 確認した事実

| 事実 | 根拠 |
|---|---|
| テンプレートの §8 末尾にリンク行がある（表の外）。312 行目がリンク行、311 行目は見出し行 | `skills/xddp-04-specout/templates/04_specout-summary-template.md:311-312` |
| テンプレートの本文で `{CR番号}` を含むファイル名は 3 種類（§5.8 の hypotheses、§6 の funcmap、§8 の cross）。ほかは文書の先頭（3〜4 行）と HTML コメント（309 行）だけ | 同 274・284・312 行 |
| §8 の書き手コメントは「スクリプトが上書きする。手で直さない」。表を指す | 同 299 行 |
| 「クロスリポジトリ資料の記載はテンプレートのまま残す」と指示している | `skills/xddp-04-specout/module-documentation.md:341` |
| `{CR番号}` を置換するのは 7261 行（モジュール資料のヘッダ）と 8248 行（SPO 新規作成時）だけ。8248 行は SPO ファイルが**無い**ときの分岐の中にある | `scripts/specout_bfs.py:7261, 8245-8248` |
| §8 の組み立ては表だけを置き換える（`_replace_table`）。表の下のリンク行は触らない | `scripts/specout_bfs.py:7953-7976` |
| 今回は下調べ agent が先に SPO を作っていたため、8248 行目の置換が通らない（agent の実行ログは未確認。推定） | 上記と SPO `04_specout/device-svc/SPO-CR-2026-910.md:560` の状態からの推定 |
| 手順の順序は A-Document（783）→ A-cross（804）→ A-cross-propagate（858）→ A2（981）→ A2-cross（1024） | `skills/xddp-04-specout/SKILL.md` |
| A2 の冒頭に、cross の有無を確認する処理が無い | 同 981〜1022 行 |
| `HAS_CROSS` の初期値は `IS_MULTI`（78 行）。A-cross が「依存なし」と判断すると false に降格する（834 行）。降格はメモリ上の値で、ファイルには残らない | 同 78・834 行 |
| **A-cross は、手順の定義では毎回の実行で上から順に走る**（実際には飛ばされた例がある。1.3）。状態テーブル（183〜245 行）が扱うのは repo ごとの Discovery（波紋調査）の状態だけで、A-cross を飛ばす判定は含まない。A-cross の冒頭には「既存の cross SPO があれば確認して作り直す」処理がある（830 行） | 同 183〜245・804〜830 行（今回読んだ） |
| 後続の工程は、cross の有無を cross 成果物の存在で判定する（`HAS_CROSS = IS_MULTI and ARTIFACT_PATH が存在する`）。cross SPO が無いことは、後続工程から見て「cross なし」と同じ | `skills/xddp-common/SKILL.md:192-200` |
| A-cross の末尾で progress.md の cross 行を `✅ 完了` にする（856 行）。「依存なし」で飛ばした場合にこの行を通るかは、文面から読み取れない（飛ばした場合の書き方が無い） | `skills/xddp-04-specout/SKILL.md:834-856` |
| progress.md の工程4a の表（cross 行を含む）は、`xddp-status` が読んで表示する。表示例に `⏭️` は無い | `skills/xddp-status/SKILL.md:89-95` |
| `xddp_progress.py` は工程の表だけをヘッダ行の一致で探し、リポジトリ別の表は読まない | `skills/xddp-common/scripts/xddp_progress.py:82-105` |
| SPO のレビューは、工程4a の A2・A2-cross・最終確認と `/xddp-review` のどれも `## Invoke Reviewer` を通り、その手順 1 で `artifact_lint.py` を実行する | `skills/xddp-common/procedures/invoke-reviewer.md:23-33`、`xddp-04-specout/SKILL.md:1003-1004, 1107-1116`、`xddp-review/SKILL.md:187` |
| `artifact_lint.py` は SPO の仕上げ（cross を作る前）でも実行される | `skills/xddp-common/procedures/specout-finish.md:197` |
| `artifact_lint.py` の引数は `--file`・`--files`・`--doc-type` だけ。エラーは stderr と終了コード 1 | `skills/xddp-common/scripts/artifact_lint.py:109-112, 1194-1201` |
| 工程4a の Step D・E は、progress.md の cross 行を読まない。`HAS_CROSS` と `cross/work/cross-propagation-log.json` の `status` を使う | `skills/xddp-04-specout/SKILL.md:1195-1262`（`cross` で grep して確認。全文は精読していない） |
| `xddp-review` の `specout` は、cross SPO を `(if exists)` で扱う | `skills/xddp-review/SKILL.md:31` |
| `xddp-review` の見出しに `## 1a`（Resolve NEXT_DOCUMENT_TYPE）が既にある。`## 2. Verify target file exists`（177 行）の後に新しい手順を足せる | `skills/xddp-review/SKILL.md` の `^## ` 一覧 |

### 1.2 レビュー指摘 2 への回答（誤停止しないことの確認）

ラウンド 1 のレビューは、「再実行時に A-cross が飛ばされて A2 に入り、`HAS_CROSS = true` のまま cross SPO が無くて誤停止する」経路を懸念した。読んだ範囲では、その経路は見つからなかった。

- 再実行（`/xddp-04-specout {CR}`）は毎回 Step 0 から始まり、`HAS_CROSS` を `IS_MULTI` に初期化し、A-cross で判定し直す（78・804 行）。
- A-cross が「依存なし」と判断した実行では、同じ実行の中で `HAS_CROSS = false` に降格済みのため、A2 のチェックの対象外になる。
- A2 のチェックに当たるのは、`HAS_CROSS` が true のまま A-cross・A-cross-propagate を通らずに A2 へ進んだ場合だけである（今回の CR-2026-910 の状況）。このとき「`/xddp-04-specout {CR}` を再実行」という案内は、A-cross を実行する経路へ戻すので、同じ停止を繰り返さない。

限界: SKILL.md を読んだ結果であり、実際に再実行して確認してはいない。確認項目 5 章に「再実行で誤停止しない」を入れる。

### 1.3 cross を飛ばした経路の確認結果

根拠は、当時の実行ログ `~/.claude/projects/-Users-tsuna-xddp-eval/7a026e6a-8a5f-4ddd-a4b5-c872e3d77731.jsonl`（時刻は 2026-12-23・日本時間）。

| 時刻 | 内容 | ログの行 |
|---|---|---|
| 20:58 | `/xddp-04-specout CR-2026-910` を起動し、A-cross と A2 の節を含む SKILL.md を読み込んだ | 10〜11 |
| 21:20:03〜09 | 両 repo の SPO の仕上げを完了 | 1058, 1071 |
| 21:20:12〜20 | `invoke-reviewer.md`・`review-loop.md` を読み、レビュー用の lint を実行 | 1078〜1098 |
| 21:20:29〜31 | A-cross を通らずに、両 repo の SPO レビューを開始 | 1116〜1117 |
| 21:24:33 | A-cross が未実行だと AI が報告 | 1179 |

- 経路は「`/xddp-04-specout` の実行中に、AI が A-cross を飛ばした」である。`/xddp-review` の単独実行ではない。
- **A2 の冒頭の文章も実行されていない**: A2 の冒頭には progress.md の更新がある（`SKILL.md:983-984`）が、progress.md の最終更新は 21:02:33 で、19 行目は「Step A: Discovery（探索）中」のままだった。同じ場所に確認の文章を足すだけでは、同じように飛ばされ得る。
- 一方、レビュー直前の `invoke-reviewer.md` の読み込みと lint は実行された。このため、修正 2 の主な対策をここに置く（3.7）。
- レビュー用の lint は、手順のコマンドを AI が書き換え、2 repo 分を 1 つのループにまとめ、結果をファイルに送り、`echo "EXIT=$?"` で続けていた（ログの 1098 行）。この形では、終了コードが 0 以外でも Bash 全体は失敗にならない。
- **分からないこと**: AI が A-cross を飛ばした理由。ログからは読み取れない。

---

## 2. 変更対象ファイル

| ファイル | 変更種別 | 概要 |
|---|---|---|
| `ClaudeCode/.claude/skills/xddp-04-specout/scripts/specout_bfs.py` | 修正 | assemble-spo が §5.8・§6・§8 の資料名の `{CR番号}` を置換する（3.1） |
| `ClaudeCode/.claude/skills/xddp-04-specout/scripts/tests/test_specout_bfs.py` | 追加 | 3.1 のテスト |
| `ClaudeCode/.claude/skills/xddp-04-specout/module-documentation.md` | 修正 | 341 行目の指示を変更（3.2） |
| `ClaudeCode/.claude/skills/xddp-04-specout/templates/04_specout-summary-template.md` | 修正 | §8 の書き手コメントを変更（3.2） |
| `ClaudeCode/.claude/skills/xddp-04-specout/SKILL.md` | 修正 | ① A2 の冒頭の手順 1 として、リンク行の確定を追加（3.3）。② A-cross が「依存なし」で飛ばす場合の progress.md の書き方と後始末を明示（3.4）。③ A2 の冒頭の手順 2 として、cross 存在確認を追加（3.5）。④ Step 0.6 の進捗表を 1 つに保ち、Step 0 の参照の文を直す（3.4） |
| `ClaudeCode/.claude/skills/xddp-common/scripts/artifact_lint.py` | 修正 | SPO の検査で cross SPO の未作成を既定で検出する。`--cross-gate {stop,warn,off}` で動きを変える（3.7） |
| `ClaudeCode/.claude/skills/xddp-common/scripts/tests/test_artifact_lint.py` | 追加 | 3.7 のテスト |
| `ClaudeCode/.claude/skills/xddp-common/procedures/invoke-reviewer.md` | 修正 | SPO のレビューで `--cross-gate` を渡し、終了コード 3 で止める（3.7） |
| `ClaudeCode/.claude/skills/xddp-common/procedures/specout-finish.md` | 修正 | cross を作る前の lint に `--cross-gate off` を付ける（3.7） |
| `ClaudeCode/.claude/agents/xddp-reviewer.md` | 修正 | `LINT_RESULTS.cross_gate` を指摘として転記しないと定める（3.7） |
| `ClaudeCode/.claude/skills/xddp-review/SKILL.md` | 修正 | `CROSS_GATE: warn` を渡し、未作成なら警告する（3.6）。参照する cross の資料を直下の `.md` に限る（3.9） |
| `ClaudeCode/.claude/skills/xddp-status/SKILL.md` | 修正 | リポジトリ別進捗の表示例に `⏭️` を足す（3.8） |
| `README.md` | 修正 | フェーズ説明テーブルの `/xddp-04-specout`・`/xddp-review` と、スクリプトの表の `artifact_lint.py`（3.10） |
| `ClaudeCode/.claude/skills/xddp-close/SKILL.md` | 修正 | `HAS_CROSS` の判定から `cross/work/` を除く（3.9） |
| `ClaudeCode/.claude/skills/xddp-common/SKILL.md` | 修正 | 上と同じ内容に、適用外の注記を揃える（3.9） |

---

## 3. 変更内容

### 3.1 `specout_bfs.py`: 資料名の `{CR番号}` を置換する（修正 1）

**変更前**（`_assemble_summary` の末尾）:

```python
    return "\n".join(lines), written, missing
```

**変更後:**

```python
    # 下調べ agent がテンプレートのまま残した資料名（§5.8 hypotheses・§6 funcmap・§8 cross）の {CR番号} を実 CR 番号にする
    text = re.sub(r"SPO-\{CR番号\}-(hypotheses|funcmap|cross)\.md", lambda m: f"SPO-{args.cr}-{m.group(1)}.md", "\n".join(lines))
    return text, written, missing
```

**理由:** 8248 行目の置換は SPO が無いときだけ通る。下調べ agent が先に SPO を作る通常の流れでは `{CR番号}` が残る。置換するのは 3 種類の資料名だけなので、文書の他の `{CR番号}`（HTML コメントの書式の説明など）は変わらない。資料名の正しい値は常に実 CR 番号なので、節では限定しない。cross のリンクは assemble-spo の時点では「cross が作られる前提」の仮の形で、最終形は 3.3 が決める。

**テスト（`test_specout_bfs.py`。§8 の既存テストは 6123 行付近）:**

1. 既存の SPO の §5.8・§6・§8 に `{CR番号}` の資料名がある → assemble-spo 後に、3 か所とも実際の CR 番号になる（リンクの表示文字と URL の両方）。
2. 続けて 2 回実行しても、結果が変わらない（冪等）。
3. §8 の cross の行が「なし（…）」に書き換え済みなら、そのまま残る。
4. 3 種類の資料名以外の `{CR番号}`（HTML コメントなど）は変わらない。
5. §8 の表の結果は、従来どおりである（回帰）。

### 3.2 `module-documentation.md` とテンプレートのコメント（修正 1）

**変更前**（`module-documentation.md:341`）:

```
表の下の「クロスリポジトリ資料」の記載はテンプレートのまま残す。
```

**変更後:**

```
表の下の「クロスリポジトリ資料」のリンク行は、`{CR番号}` を実際の CR 番号にして書く（assemble-spo が `{CR番号}` を置換する）。
§6 の funcmap のリンクと §5.8 の hypotheses の資料名も同じ。
cross を作らない CR のとき、行の最終形は A2 冒頭の手順 1（リンク確定） が決める（SKILL.md）。agent は行を「なし」等に書き換えない。
```

**変更前**（テンプレート 299 行）:

```
<!-- 書き手: 下調べ（prelim agent）が仮に書き、SPO の仕上げでスクリプト（specout_bfs.py assemble-spo）が上書きする。手で直さない -->
```

**変更後:**

```
<!-- 書き手: 表は、下調べ（prelim agent）が仮に書き、SPO の仕上げでスクリプト（specout_bfs.py assemble-spo）が上書きする。手で直さない。
     表の下の「クロスリポジトリ資料」の行は、assemble-spo が {CR番号} を置換し、SKILL.md の A2 冒頭の手順 1（リンク確定） が最終形（リンクまたは「なし」）に揃える -->
```

**理由:** 「手で直さない」は表を指すが、3.3 の確定手順が行を書き換えるため、矛盾しないよう範囲を明記する。

### 3.3 `SKILL.md`: A2 冒頭の手順 1 ＝ リンク行の確定（修正 1 の D1 案 A）

**挿入位置:** 新しい節は作らず、`## Step A2: SPO Review Loop`（981 行）の冒頭の**手順 1**として置く（手順 2 は 3.5 の cross SPO 存在確認）。

**理由:** Step A-cross-propagate は、スキップする場合（861・864・875・916・956 行）に必ず「Step A2 へ進む」と書いている。単一リポジトリの CR（`HAS_CROSS` = false）は 861 行で飛ぶので、A2 の前に別の節を置いても通らない。A2 の冒頭に置けば、A-cross を通る経路・A-cross-propagate を飛ぶ 5 つの経路のすべてが必ず通り、5 か所の書き換えも要らない。

**スクリプトで確定しない理由（検討済み）:** 行の最終形は `HAS_CROSS`・`IS_MULTI` と cross SPO の有無から機械的に決まるため、assemble-spo のオプションで確定する案もある（D1 の案 B に相当）。ただし assemble-spo は A-cross より前に動き、`HAS_CROSS` の降格結果を知らない。D1 は案 A で人が決定済みのため、SKILL.md の手順にする。

**変更後（A2 の冒頭に追加する手順 1 の全文）:**

```
**手順 1: SPO §8 のクロスリポジトリ資料リンクを確定する（常に実行。最初に行う）:** Step A の探索・A-cross・A-cross-propagate がどの経路で終わっても、この手順を通る。`AFFECTED_REPOS` の各 `{repo}` の `{CR_PATH}/04_specout/{repo}/SPO-{CR}.md` について、
見出し行 `**クロスリポジトリ資料（2リポジトリ以上の場合）:**` の**次の 1 行だけ**を、次のとおりに揃える（Edit でその 1 行を置き換える。他の行・表には触らない）:

| 条件 | 行の内容 |
|---|---|
| `HAS_CROSS` = true かつ `{CR_PATH}/04_specout/cross/SPO-{CR}-cross.md` が存在する | `[../cross/SPO-{CR}-cross.md](../cross/SPO-{CR}-cross.md)` |
| `HAS_CROSS` = false かつ `IS_MULTI` = false | `なし（単一リポジトリのため）` |
| `HAS_CROSS` = false かつ `IS_MULTI` = true（A-cross が「依存なし」と判断して降格した） | `なし（リポジトリ間の依存を検出しなかったため作成していない）` |
| `HAS_CROSS` = true だが cross SPO が存在しない | 変えない（次の手順 2 で停止する） |

見出し行が無い SPO（人が削った場合など）は、この SPO については何もしない。行がすでに目的の内容なら何もしない（再実行しても変わらない）。
再実行で `HAS_CROSS` の結果が変わった場合（前回「なし」・今回リンク、またはその逆）も、上の表のとおりに直す。
```

**理由:** 行の最終形を決めるのは、`HAS_CROSS` が確定する A-cross の後だけである。スクリプトは A-cross より前に動くので、最終形を決められない。人（または LLM）が書き換える範囲を、見出し直下の 1 行に限り、スクリプトが管理する表を巻き込まない。assemble-spo は `{CR番号}` を含む行しか変えないので（3.1）、書き換え後の行は再実行でも残る。

### 3.4 `SKILL.md`: 工程4a の進捗表と、A-cross が「依存なし」の場合の後始末（修正 1・2 の補助）

**(a) 進捗表を 1 つに保つ（Step 0.6）**

**変更前**（170 行）:

```
If `IS_MULTI`, append a per-repo progress table for step 4a:
```

**変更後:**

```
If `IS_MULTI`, write a per-repo progress table for step 4a（同じ見出しの表が既にあれば、すべて取り除いてから 1 つだけ書く。表を重複させない）:
```

**理由:** 今の「append」では、再実行で同じ表が増え得る。どの表を更新するかが決まらないと、3.7 の検査が古い `⏳` を読んで誤って止まる。

**(b) 「依存なし」の場合（834 行）**

**変更前:**

```
If no inter-repo dependencies found → skip cross/ SPO creation; set `HAS_CROSS = false`.
```

**変更後:**

```
リポジトリ間の依存が見つからなかった場合は、cross/ SPO を作らず、次を行ってこの節を終える
（下の cross-propagation-targets.json の書き出しと、末尾の `✅ 完了` への更新は行わない）:
1. `{CR_PATH}/04_specout/cross/work/cross-propagation-targets.json` が残っていれば削除する（古い識別結果を後続ステップに読ませない）。
2. 前回の実行で作った `{CR_PATH}/04_specout/cross/SPO-{CR}-cross.md` が残っている場合は、「今回の判定ではリポジトリ間の依存を検出しませんでした。
   前回の cross SPO を外しますか（`cross/work/` に退避します）、このまま使いますか」と人に尋ね、**回答を待つ**。
   工程5 以降の cross 成果物（`05_architecture/cross/`・`06_design/cross/`・`08_code-review/VERIFY-{CR}-cross.md`・`09_test-spec/cross/`・`10_test-results/cross/`）が
   あれば一覧を添え、「外す場合も、これらは自動では外しません。残すと工程6〜10 と `/xddp-close` は cross ありとして進み、工程11 は cross の仕様書を更新しません」と伝える:
   - 外す: `{CR_PATH}/04_specout/cross/work/removed-{YYYYMMDDHHMMSS}/` へ、cross SPO と `cross/review/04_specout-cross-review.md`（あれば）を
     移動して、手順 3 へ進む（削除しない。cross SPO の末尾の伝播の監査記録も退避先に残る）。
   - このまま使う: 人が cross を必要と判断したものとして扱う。`HAS_CROSS` = true のまま、
     Update progress table: `| cross | — | ✅ 完了 | {TODAY} |` を行い、この節を終える（手順 3 は行わない）。
3. set `HAS_CROSS = false`。Update progress table: `| cross | — | ⏭️ 作成なし（リポジトリ間の依存を検出せず） | {TODAY} |`
```

**理由:** 856 行の `✅ 完了` を、飛ばした経路が通るのか文面から読み取れない。`⏭️` を書くと、3.7 の検査が「未実行」と「作らないと判断した」を区別できる。古い cross SPO を残したまま `HAS_CROSS` = false にすると、Step B（1136 行、`pass only if exists`）と工程5 以降（`xddp-common/SKILL.md:199`）はファイルの存在で「cross あり」と扱うため、§8 の「作成していない」と食い違う。先に人に決めてもらい、`HAS_CROSS` とファイルの有無を必ず一致させる。外す場合に削除せず退避するのは、830〜832 行が cross SPO の末尾の節を「監査記録であり、再実行で消してはならない」と定めているため。

**(c) (b) の行を参照している箇所（80〜82 行、Step 0）**

**変更前:**

```
存在チェック」ではなく IS_MULTI による仮決定を用いる。Discovery 完了後、リポジトリ間依存が
見つからなければ `## Step A-cross` の `If no inter-repo dependencies found` 行で
`HAS_CROSS = false` に降格する。xddp-common「## Resolve HAS_CROSS」の対象外 —
```

**変更後:**

```
存在チェック」ではなく IS_MULTI による仮決定を用いる。Discovery 完了後、リポジトリ間の依存が
見つからなければ `## Step A-cross` の「リポジトリ間の依存が見つからなかった場合」の手順で
`HAS_CROSS = false` に降格する（人が前回の cross SPO をこのまま使うと答えた場合を除く）。xddp-common「## Resolve HAS_CROSS」の対象外 —
```

`xddp-common/SKILL.md` の「## Resolve HAS_CROSS」の適用外の注記のうち、`xddp-04-specout` の項は変えない（`xddp-close` の項は 3.9 で変える）。工程4a の詳しい手順は `xddp-04-specout/SKILL.md` にあり、「このまま使う」場合もファイルが存在するので、工程5 以降の判定（ファイルの存在）と一致する。

---

### 3.5 `SKILL.md`: A2 冒頭の手順 2 ＝ cross SPO の存在確認（修正 2 の補助。主な対策は 3.7）

**変更前**（981〜984 行）:

```
## Step A2: SPO Review Loop

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 4a, STATE: 🔄 進行中, DETAIL_STEP: `Step A2: SPOレビュー中`
```

**変更後:**

```
## Step A2: SPO Review Loop

（手順 1: SPO §8 のクロスリポジトリ資料リンクを確定する。3.3 の全文）

**手順 2: cross SPO の存在確認:** `HAS_CROSS` = true かつ `{CR_PATH}/04_specout/cross/SPO-{CR}-cross.md` が存在しない場合、
repo の SPO レビューに進まず停止する（cross が必要な CR なのに、Step A-cross・A-cross-propagate が実行されていない状態）。
Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 4a, STATE: 🔄 進行中, DETAIL_STEP: `Step A2: cross SPO 未作成のため停止`
そのうえで「cross SPO（`cross/SPO-{CR}-cross.md`）がありません。Step A-cross が実行されていません。`/xddp-04-specout {CR}` を再実行してください
（再実行は A-cross から cross SPO を作ります）」と伝えて停止する。

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 4a, STATE: 🔄 進行中, DETAIL_STEP: `Step A2: SPOレビュー中`
```

**位置づけ（補助）:** 手順を上から順に実行する限り、この確認には当たらない。A-cross を飛ばした場合に A2 の入口で止めるための記述だが、1.3 のとおり、この場所の文章は飛ばされ得る。確実に止めるのは 3.7 のスクリプトの検査で、ここは手順を読んだ AI と人に前提を示す役割を持つ。「再実行」は A-cross を含む手順を最初から行うので、手順どおりなら同じ停止を繰り返さない（1.2）。

---

### 3.6 `xddp-review/SKILL.md`: specout の cross 未作成の警告（D2 案 A）

検出は 3.7 の lint に任せ、`xddp-review` は「止めずに警告する」ことだけを指定する（判定条件を 2 か所に書かない）。

**変更前**（187〜189 行）:

```
Read `~/.claude/skills/xddp-common/procedures/invoke-reviewer.md`, apply "## Invoke Reviewer" with:
  DOCUMENT_TYPE: {resolved type}, TARGET_FILE: {resolved target}, REFERENCE_FILES: {resolved references},
  REVIEW_ROUND: 1, OUTPUT_FILE: {resolved output},
```

**変更後:**

```
Read `~/.claude/skills/xddp-common/procedures/invoke-reviewer.md`, apply "## Invoke Reviewer" with:
  DOCUMENT_TYPE: {resolved type}, TARGET_FILE: {resolved target}, REFERENCE_FILES: {resolved references},
  REVIEW_ROUND: 1, OUTPUT_FILE: {resolved output},
  （DOCUMENT_TYPE が SPO の場合のみ）CROSS_GATE: warn,
```

**理由:** 単独レビューは人が任意のタイミングで使うため、止めずに警告だけにする（D2 案 A）。警告の表示は 3.7 の手順が行う。

---

### 3.7 `artifact_lint.py` と `invoke-reviewer.md`: レビュー直前に cross の未作成を検出して止める（修正 2 の主な対策）

**(a) `artifact_lint.py`**

`--cross-gate {stop,warn,off}` を追加する。

- **`--doc-type SPO` と `--file` の組では、指定が無ければ `stop` とする。** AI が引数を付け忘れても、見逃さずに止まる側に倒す。
- `off`: 検査せず、出力も終了コードも今と同じにする。cross を作る前に動く `specout-finish.md` だけが使う。
- `--doc-type` が SPO 以外、または `--files` の場合は検査しない（出力に `cross_gate` を足さない）。`--files` と `stop`・`warn` の併用は使い方の誤りとする（argparse の `parser.error`）。

判定は、ディスク上の事実だけで行う（AI が持つ `HAS_CROSS` に頼らない）。上から順に見る。

「表」は progress.md の `## 工程4a スペックアウト進捗（リポジトリ別）` の表を指す。

| 条件 | `status` |
|---|---|
| 対象が `{CR_PATH}/04_specout/{repo}/SPO-{CR}.md` の形でない、または `{repo}` が `cross` | `not_applicable` |
| cross SPO があり、表が無いか、cross 行の状態が `✅` で始まる | `ok` |
| cross SPO があるが、表の cross 行が `✅` で始まらない（行が無い場合を含む） | `stale` |
| cross SPO が無く、cross 行の状態が `⏭️` で始まる（作らないと判断した） | `ok` |
| cross SPO が無く、表がある（上の行を除く。`⏳`・`🔄`・`✅`・想定外の値・cross 行が無い） | `missing` |
| cross SPO も表も無く、`04_specout/` の直下で `SPO-{CR}.md` を持つ repo（`cross` を除く）が 2 つ以上ある | `missing` |
| cross SPO も表も無く、上の repo が 1 つ（単一リポジトリでは表を作らない。`xddp-04-specout/SKILL.md:170`） | `not_applicable` |

- `stale` は、再実行で A-cross を飛ばし、前回の cross SPO が残っている疑いを示す。Step 0.6 が毎回 cross 行を `⏳` に戻すので見分けられる。**どのモードでも止めず、警告だけにする**（`ok` は `true`、終了コード 0）。AI が progress.md の更新だけを忘れた場合（1.3 で実際に起きた）に、正しくできている cross SPO まで止めないため。
- 工程4a の表は 3.4(a) で 1 つに保つ。それでも見出しが複数ある場合（変更前に作った progress.md）は、最後の表を使う。
- cross 行は、1 列目が `cross` の行。状態は 3 列目（Document 列）で見る。
- 結果の JSON に `"cross_gate": {"status": …, "mode": …, "cr": …, "cross_row": …, "expected": …}` を足す。`cr` は `{CR_PATH}` のフォルダ名で、ファイル名が `SPO-{cr}.md` と一致するときだけ検査する。
- `stop` で `missing` の場合は、JSON の `"ok"` を `false` にする。終了コードがループなどで隠れても（1.3）、JSON で止まる条件を読める。
- `stop` で `missing` の場合は、JSON を stdout に出した上で、stderr に次を出し、**終了コード 3** で終わる（既存のエラーの 1、argparse の 2 と区別する）:
  `cross SPO が未作成です（{expected}）。Step A-cross が完了していないため、SPO のレビューを始めないでください。`
- `warn` で `missing` の場合は、終了コード 0、`"ok"` は `true` のまま。

docstring と `--help` も直す（CLAUDE.md「スキル配下のファイル」）。

| 箇所 | 変更前 | 変更後 |
|---|---|---|
| 4 行 | `検出のみを行い、レビューを停止させない` | `検出のみを行い、レビューを停止させない。例外は SPO の cross SPO 未作成の検査（--cross-gate。既定 stop）で、未作成なら終了コード 3 で停止を求める` |
| Usage（55 行の後） | （なし） | `python3 artifact_lint.py --file SPO_FILE --doc-type SPO [--cross-gate {stop,warn,off}]` |
| Output（58〜59 行） | `失敗時（ファイル不在等）は exit code 非0 + stderr にメッセージ。` | `失敗時（ファイル不在等）は exit code 1 + stderr にメッセージ。--cross-gate stop で cross SPO が未作成のときは、stdout に {"ok": false, …} の JSON、stderr にメッセージを出して exit code 3。` |

**(b) `invoke-reviewer.md`**

Input に追加する（21 行の後）:

```
- `CROSS_GATE`（任意。`DOCUMENT_TYPE` = `SPO` のときだけ使う。`stop` か `warn`。default: `stop`）: cross SPO が未作成のときに
  レビューを止めるか、警告して続けるか。`/xddp-review` だけが `warn` を渡す
```

**変更前**（手順 1、29〜33 行）:

```
     --doc-type {DOCUMENT_TYPE}
   ```
   → 結果 JSON を `LINT_RESULTS` とする。スクリプトが見つからない場合は setup.sh 実行を案内して停止する。
   スクリプトが見つかったが実行時エラーとなった場合（不正なパス・想定外のファイル内容での例外等）は
   stderr を表示して停止する。
```

**変更後:**

```
     --doc-type {DOCUMENT_TYPE} \
     （DOCUMENT_TYPE が SPO の場合のみ）--cross-gate {CROSS_GATE}
   ```
   → 結果 JSON を `LINT_RESULTS` とする。スクリプトが見つからない場合は setup.sh 実行を案内して停止する。
   **終了コード 3、または JSON の `ok` が `false`（cross SPO が未作成）の場合は、手順 2 に進まず（レビュアーを起動せず）停止する。** stderr を表示し、
   「Step A-cross が完了していません。`/xddp-04-specout {cross_gate.cr}` を再実行してください」と伝える。
   その他の実行時エラー（不正なパス・想定外のファイル内容での例外等）は、stderr を表示して停止する。
   `LINT_RESULTS.cross_gate` の `status` が `missing` で、終了コードが 0 の場合（`CROSS_GATE` = `warn`）は、
   「⚠️ cross SPO がまだ作られていません（progress.md の cross 行: {cross_gate.cross_row}）。cross が必要な CR では、先に `/xddp-04-specout {cross_gate.cr}` を実行してください」と
   表示して、手順 2 へ進む。
   `status` が `stale` の場合は、「⚠️ cross SPO はありますが、今回の実行で更新された記録がありません（progress.md の cross 行: {cross_gate.cross_row}）。
   前回の内容のままの可能性があります。Step A-cross を実行したか確認してください」と表示して、手順 2 へ進む。
   （`cross_row` が null のときは「なし」と表示する）
```

**(b2) `specout-finish.md`**（197 行）

**変更前:** `` `"$PY" ~/.claude/skills/xddp-common/scripts/artifact_lint.py --file {OUT}/SPO-{CR}.md --doc-type SPO` ``

**変更後:** `` `"$PY" ~/.claude/skills/xddp-common/scripts/artifact_lint.py --file {OUT}/SPO-{CR}.md --doc-type SPO --cross-gate off` ``（続けて「`--cross-gate off`: この時点では cross SPO をまだ作っていないため、未作成の検査を切る」と書く）

`--doc-type SPO` で lint を直接呼ぶ手順は、ここと `invoke-reviewer.md` だけである（`skills/`・`agents/` を grep して確認）。

**(c) `agents/xddp-reviewer.md`**（`LINT_RESULTS` の説明、132 行）

**変更前:**

```
Treat every item found in `LINT_RESULTS` as a confirmed finding — transcribe it
```

**変更後:**

```
`cross_gate`（SPO のみ）is a gate status for the caller, not a finding — do not transcribe it. Treat every other item found in `LINT_RESULTS` as a confirmed finding — transcribe it
```

**理由:** 今回の実行で A2 の冒頭は飛ばされたが、`invoke-reviewer.md` の読み込みと lint は実行された（1.3）。スクリプトの既定も `stop` にするので、手順の `CROSS_GATE` や引数を付け忘れても止まる。

**限界:**
- 終了コード・JSON の `ok`・stderr のすべてを AI が無視した場合は止まらない。フックで強制する方法は、仕組みが大きくなるため今回は見送る（人が了承済み）。
- `specout-finish.md` の lint で AI が `--cross-gate off` を付け忘れると、cross を作る前に止まる。見逃しではなく止まりすぎなので気づける。手順どおりに引数を付けて実行し直せばよい。
- 複数リポジトリの CR で、進捗表が無く、SPO がまだ 1 repo 分しか無い場合は、単一リポジトリと区別できない。
- 前回の cross SPO が残っている場合は、警告だけで止めない（`stale`）。
- A-cross が「依存なし」と判断したのに progress.md の更新（3.4）を飛ばした場合は、`missing` として止まる。この場合も、再実行で 3.4 の更新が行われれば解消する。

**テスト（`test_artifact_lint.py`）:**

1. 引数なし・SPO: `stop` と同じ結果になる。`--doc-type` が SPO 以外・`--files`・`off`: 出力に `cross_gate` が無く、終了コード 0（回帰）。
2. `stop`・cross SPO なし・cross 行 `⏳ 未着手`: `missing`、`ok` は `false`、終了コード 3。`🔄 進行中`・`✅ 完了` も同じ。
3. `warn`・同じ条件: `missing`、`ok` は `true`、終了コード 0。
4. cross SPO あり・cross 行 `✅ 完了`: `ok`。表が無い場合も `ok`。
5. cross SPO あり・cross 行 `⏳`・`🔄`・`⏭️`・行なし: `stale`、`stop`・`warn` のどちらでも `ok` は `true`、終了コード 0。
6. cross SPO なし・cross 行が `⏭️ 作成なし（…）`: `ok`。
7. 表も cross SPO も無い（progress.md が無い場合を含む）: SPO のある repo が 1 つなら `not_applicable`、2 つなら `missing`。
8. 対象が cross SPO 自身・04_specout の外の SPO・`SPO-{CR}-hypotheses.md` など: `not_applicable`。
9. 表が 2 つある: 最後の表で判定する。
10. `--files` と `stop` の併用: 終了コード 2。
11. 表はあるが cross 行が無く、cross SPO も無い: `missing`、`cross_row` は null。

---

### 3.8 `xddp-status/SKILL.md`: `⏭️` の表示

表示例のコードブロック（92〜96 行）は変えず、直後（97 行の位置）に次の 1 行を足す。

```
cross 行の状態が `⏭️` で始まる場合（cross を作らないと判断した CR）は、`cross ⏭️` と表示する。
```

**理由:** 3.4 で新しい値 `⏭️ 作成なし（…）` を書くため。説明を表示例の中に書くと、そのまま表示されるおそれがある。

---

### 3.9 `xddp-close` ほか: 退避したファイルを「cross あり」と数えない

`xddp-close` は `cross/` 配下にファイルがあれば cross ありと判定する。3.4 で退避したファイルや、伝播の記録（`cross/work/cross-propagation-log.json`）だけが残る CR も cross ありになり、CR の CRS が共有の `{DOCS}/cross/crs/` に写る（`xddp-close/scripts/promote.py:1082-1087`）。

| ファイル・行 | 変更前 | 変更後 |
|---|---|---|
| `xddp-close/SKILL.md:24` | `Let `HAS_CROSS` = (IS_MULTI and any cross/ files exist under `{CR_PATH}/`).` | `Let `HAS_CROSS` = (IS_MULTI and any cross/ files exist under `{CR_PATH}/`, excluding `cross/work/`).`（続けて「`cross/work/` は中間ファイルと退避した cross SPO の置き場で、成果物ではない」と書く） |
| `xddp-common/SKILL.md:212`（適用外の注記） | `CR 内の cross/ 配下に何らかの成果物が` | `CR 内の cross/ 配下（中間ファイルの cross/work/ を除く）に何らかの成果物が` |
| `xddp-review/SKILL.md:31`（参照ファイル） | `` `{CR_PATH}/04_specout/cross/` (all .md, if exists) `` | `` `{CR_PATH}/04_specout/cross/` (直下の .md, if exists) `` |

**理由:** `xddp-review` の「all .md」は、退避した古い cross SPO を参照資料として渡すおそれがある。

---

### 3.10 `README.md`

長い行なので、変える部分だけを示す。引数名と終了コードは docstring に書き、README には役割だけを書く（CLAUDE.md 81 行）。

| 行 | 変更前（部分） | 変更後（部分） |
|---|---|---|
| 201（`/xddp-04-specout`） | `→ ⑥ SPO の AI レビュー（機械検査 ` | `→ ⑥ SPO の AI レビュー（複数リポジトリの CR で cross SPO が未作成なら、レビューを始めずに停止する。機械検査 ` |
| 214（`/xddp-review`） | `途中の報告もレビューできる。`/xddp-revise` の対象外）` | `途中の報告もレビューできる。`/xddp-revise` の対象外。`specout` は、cross SPO が未作成なら警告してレビューを続ける）` |
| 242（`artifact_lint.py`） | `・`has_insights` の検査（SPEC のみ：` | `・SPO のレビュー前の cross SPO 未作成の検出（「## Invoke Reviewer」だけが使う）・`has_insights` の検査（SPEC のみ：` |

---

## 4. 影響範囲

- 影響するスキル・コマンド: `/xddp-04-specout`（assemble-spo、A2 冒頭の手順 1・2）、`/xddp-review specout`（警告）、`/xddp-status`（表示例）。
- 共通手順 `invoke-reviewer.md` を変えるが、検査が働くのは `DOCUMENT_TYPE` = `SPO` のときだけ。他の文書種別のレビューは変わらない。SPO の仕上げの lint は `off` を付けるので、結果は変わらない。
- `xddp-02-analysis/SKILL.md:154-155` は「`LINT_RESULTS.ok` は常に `true`」を前提に `ok` を使わない。CRS の検査では今後も常に `true` なので、変えない。
- 影響する工程: 工程4a。下流の工程5以降は、cross の有無を cross 成果物の存在で判定する（`xddp-common/SKILL.md:199`）ので、cross を作らない CR の挙動は変わらない。
- 下流の工程へ渡す状態:
  - 3.4 の `⏭️ 作成なし` 行を、工程5以降が読む箇所は見つからなかった（1.1）。工程4a の Step D・E も cross 行を読まない（1.1）。`xddp-status` は cross 行を表示するので、表示例を足す（3.8）。`xddp_progress.py` は読まない（1.1）。
- `/xddp-revise`・再実行の経路:
  - SPO の再仕上げ（assemble-spo の再実行）後、リンク行が 3.3 の最終形のまま残る（3.1 は `{CR番号}` を含む資料名しか変えないため）。
  - 再実行で `HAS_CROSS` の結果が変わった場合は、3.3 が行を直す。
- `xddp-close`: `cross/work/` だけが残る CR は、cross なしとして扱うように変わる（3.9）。cross の成果物がある CR の動きは変わらない。
- 限界: 工程5 以降を終えた CR で「外す」を選ぶと、cross DSN・cross CHD などは残る。工程6〜10 と `/xddp-close` はそれらの有無で判定するので、人が外すまで cross ありとして進む。工程11 は cross SPO の有無で判定する（`xddp-11-specs/SKILL.md:29`）ので、cross の仕様書を更新しない。3.4 の質問で一覧を示して知らせる。
- 「依存なし」に変わり、人が前回の cross SPO を「外す」と答えた CR: 伝播で採用済みの調査 `cross-*` と `cross-propagation-log.json` はそのまま残る（取り消す場合は `/xddp-investigate` を使う）。
- 「依存なし」に変わり、人が前回の cross SPO を「このまま使う」と答えた CR: `HAS_CROSS` = true のまま進み、A2-cross のレビュー・Step B・工程5 以降は cross ありとして扱う。§8 もリンクのままになる。
- 後方互換性:
  - すでに作った SPO は、再度 assemble-spo を実行したときに §5.8・§6・§8 の資料名が直る。
  - A2 の確認と lint の検査は、cross 未作成の CR で止める。これは意図した挙動の変更である。
  - 工程4a の途中の CR で、cross SPO が無く、progress.md の cross 行が `⏭️` でないものは、次の SPO レビューで止まる。再実行で解消する。
  - 単一リポジトリの CR（`HAS_CROSS` = false）は、A2 のチェックの対象外。リンク行は「なし（単一リポジトリのため）」になる。

---

## 5. 確認項目

- [x] 追加テスト（3.7 の 1〜11）が通る
- [x] CR-2026-910 の今の状態（cross 未作成・cross 行 `⏳ 未着手`）で、引数なしの SPO の lint が終了コード 3 になる（再実行の前に確認する）
- [ ] SPO の仕上げの lint（`specout-finish.md`）が、cross を作る前でも止まらない
- [x] `make test`（refcheck と全 unittest。CLAUDE.md で必須）が通る
- [ ] `make smoke-full PHASE=04 MULTI=1` で工程4a を検証した（トークンを使うので、実行前に人へ確認する）
- [x] 追加テスト（3.1 の 1〜5）が通る
- [ ] sample-project（単一リポジトリ）で、A2 が止まらず、§8 のリンク行が「なし（単一リポジトリのため）」になる
- [ ] sample-multiproject（複数リポジトリ）で、cross を作る場合に、§8 のリンクが実 CR 番号で実在するリンクになる。§6 の funcmap のリンクも実在する
- [ ] 前回の cross SPO が残る CR で「依存なし」になったとき、人に尋ねて止まり、「外す」「このまま使う」のどちらでも `HAS_CROSS`・ファイルの有無・§8 が一致する
- [ ] 複数リポジトリで、リポジトリ間の依存なしと判断された CR で、A-cross が飛ばされ、§8 のリンク行が「なし（リポジトリ間の依存を検出しなかったため作成していない）」になり、progress.md の cross 行が `⏭️ 作成なし（…）` になる
- [ ] 同じ CR を再実行しても、誤停止せず、リンク行が変わらず、工程4a の進捗表が 1 つのままである（1.2・3.4 の確認）
- [ ] CR-2026-910 で再実行し、cross SPO が作られ、device-svc のレビューをやり直せる
- [ ] `xddp-review specout` で、cross SPO が無く cross 行が `⏭️` でないときだけ警告が出て、レビューは続く
- [ ] cross SPO を「外す」で退避し、`cross/work/` だけが残る CR で、`xddp-close` が cross なしと判定する
- [ ] CLAUDE.md の記述と整合（ステップ番号体系に A2 冒頭の手順 1（リンク確定） の追記が要るかを確認）
- [ ] 特定ドメイン（Web・業務・組み込み）への偏りがない（CLAUDE.md「適用ドメインの中立性」）

---

## 6. 実施順

1. 3.1・3.2（スクリプト・テスト・手順書）を実装する。
2. 3.3・3.4・3.5（SKILL.md）を実装する。3.3 と 3.5 は同じ `Step A2` の冒頭に入る（手順 1 が 3.3、手順 2 が 3.5）ので、続けて 1 回で書き、3.5 の「（手順 1: …3.3 の全文）」の位置に 3.3 の全文を入れる。
3. 3.7（lint とテスト、invoke-reviewer、xddp-reviewer）、3.6（xddp-review）、3.8（xddp-status）、3.9（xddp-close・xddp-common・xddp-review）、3.10（README）を実装する。
4. `make test` を実行する。通ったら、人の了解を得て `make smoke-full PHASE=04 MULTI=1` を実行する。
5. `ClaudeCode/setup.sh` を再実行して、`~/.claude/skills/` に反映する（`README.md:38` のとおり、リポジトリ側の更新日時が新しいファイルは上書きされる）。
6. CR-2026-910 を再実行して復旧する。

---

## 7. レビュー

AIレビュー結果: [plans/review/PLAN-20261223-specout-cross-link-and-review-guard-review.md](review/PLAN-20261223-specout-cross-link-and-review-guard-review.md)

---

## 8. 承認

| 項目 | 内容 |
|---|---|
| 承認者 | ユーザー（チャットで承認） |
| 承認日 | 2026-12-23 |
| 備考 | D1＝案 A・D2＝案 A は人が決定済み（2026-12-23）。修正 2 をスクリプトの検査に改める方針、検査の既定を有効にすること（3.7）も人が了承済み（2026-12-23）。3.7 の変更分のレビューで重大な指摘が無ければ実装に進むことを、人が承認済み（2026-12-23） |
