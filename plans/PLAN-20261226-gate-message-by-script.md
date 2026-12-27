# PLAN-20261226-gate-message-by-script

作成日: 2026-12-26  
ステータス: **実装完了**

---

## 1. 背景・目的

人レビューのゲートの案内（見る成果物・重点箇所・未決・直し方）を、スクリプトが組み立ててファイルに書く。AI がチャットの表示を要約しても、人がファイルで案内を見られるようにする。

### 1.1. 起きたこと（CR-2026-910、2026-12-25〜26、Haiku）

`human-review-gate.md` の手順2 は、決まった形の案内を AI に組み立てさせ、そのまま示すよう求めている。これまでの評価のログから、ゲートに着いた25回を調べた（`~/xddp-eval/views-20261225/logs/`）。

| ゲートに着くまでに AI が使った道具の回数 | 回数 | 「修正方法」の欄が残った | 欄ごと無くなった |
|---|---|---|---|
| 10回以下（続きから再開した回など） | 19 | 15 | 4 |
| 11回以上（生成・AI レビューまで行った回） | 6 | 1 | 5 |

- 11回以上で崩れた5回: `s3a-1`・`s3b-2`（工程3）、`s4a-5`（工程4a）、`s5-1`（工程5）、`s6-3`（工程6a）。工程によらない。
- 崩れた回は、作業の報告を自分の言葉で書き、未決の全件・Excel や HTML の使い方・`--detail` の案内などが抜けた。主な成果物の場所と「レビュー完了」の入力の案内は5回とも出ているが、`s6-3` では AI レビュー結果のファイルの場所が抜けた。
- 10回以下でも、決まった形で表示しながら `OPTION_NOTE` の部分だけが抜けた回がある（`c9-2`）。

### 1.2. 原因について

ログから言えるのは、作業の多い回ほど決まった形が崩れることまでである。AI がなぜ要約するのかは確かめていない。

作業の多い回では、AI は1回の返答に、作業の報告と決まった案内の両方を書く必要がある。手順は案内の形だけを決めていて、作業の報告をどこに書くかを決めていない。

### 1.3. 方針

- 確実に残るもの（ファイルと `progress.md` のリンク）をスクリプトが作る。工程4 の完了の報告（d9707dd）と同じ考え方である。
- スクリプトが作る部分と、AI が写す部分を分けて扱う。

| 案内の部分 | 誰が作るか | 抜けることがあるか |
|---|---|---|
| 重点箇所・目安時間、直し方の決まった文、締めの案内 | スクリプト | スクリプトが動けば抜けない |
| CRS の見やすい形式（HTML・Excel）の見出し・場所・使い方（工程3。3.5 で追加） | スクリプト | AI が作れた形式の名前（`--crs-views`）を渡せば抜けない |
| 未決の全件（工程3・5・6）、AI に修正を頼むコマンド | スクリプト | AI が `--open-items`・`--revise-command` を渡せば抜けない |
| 成果物の一覧、工程ごとの警告（`INTRO_NOTE`）、追加の案内（`OPTION_NOTE`） | AI が写す | 抜けることがある。スクリプトは気づけない。測定で確かめるのは、工程3 の成果物の一覧だけ（5章） |

- チャットの表示は、スクリプトの出力をそのまま先に示し、作業の報告は後に書く、と順番を決める。

### 1.4. 選ばなかった案

- 手順の文で「要約しない」と強く書くだけ: 今も「展開後の全行を出力する」と書いてあり、それで崩れている。
- Claude Code のフックで表示する: 利用者の設定に依存し、`setup.sh` でコピーするだけでは働かない。

### 1.5. 範囲外

- 工程の完了の報告（ゲート以外）の要約
- `/xddp-11-specs` のブリーフ（`human-review-gate.md` を使っていない）

---

## 2. 変更対象ファイル

| ファイル | 変更種別 | 概要 |
|---|---|---|
| `ClaudeCode/.claude/skills/xddp-common/scripts/xddp_gate_message.py` | 追加 | 案内を組み立て、`review-request.md` と `progress.md` のリンクを書く |
| `ClaudeCode/.claude/skills/xddp-common/scripts/tests/test_xddp_gate_message.py` | 追加 | 上のテスト |
| `ClaudeCode/.claude/skills/xddp-common/scripts/xddp_review_brief.py` | 修正 | `review-request.md` を対象から外す |
| `ClaudeCode/.claude/skills/xddp-common/scripts/xddp_gate_snapshot.py` | 修正 | `review-request.md` を変更の判定から外す |
| 上の2つの既存テスト | 修正 | 除外の確認 |
| `ClaudeCode/.claude/skills/xddp-common/scripts/crs_open_items.py` | 修正 | docstring の呼び出し元の説明だけ |
| `ClaudeCode/.claude/skills/xddp-common/procedures/check-open-items.md` | 修正 | 冒頭の適用元の列挙から、工程3・5・6 を除く |
| `tools/harness/refcheck.py` | 修正 | `DETERMINISTIC_SCRIPTS` に新しいスクリプトを足す（引数の照合の対象にする） |
| `ClaudeCode/.claude/skills/xddp-common/procedures/human-review-gate.md` | 修正 | 手順1.5・2 を1回のスクリプトの実行に置き換え、入力 `SHOW_OPEN_ITEMS` を足す |
| `ClaudeCode/.claude/skills/xddp-common/procedures/regenerate-crs-excel.md` | 修正 | 案内の文の代わりに、作れた形式の名前を返す（3.5） |
| `ClaudeCode/.claude/skills/xddp-03-req/SKILL.md` | 修正 | 未決の一覧を `SHOW_OPEN_ITEMS` で、作れた形式を `CRS_VIEWS` で渡す |
| `ClaudeCode/.claude/skills/xddp-05-arch/SKILL.md` | 修正 | 未決の一覧を `SHOW_OPEN_ITEMS` で渡す |
| `ClaudeCode/.claude/skills/xddp-06-design/SKILL.md` | 修正 | 未決の一覧を `SHOW_OPEN_ITEMS` で渡す（1つ目のゲート） |
| `README.md` | 修正 | スクリプトの表、ゲートの説明、生成されるファイルの表 |
| `CLAUDE.md` | 修正 | レビューの対象から外すファイルの列挙に `review-request.md` を足す |
| `docs/adr/ADR-{次の番号}-gate-message-by-script.md` | 追加 | 設計判断の記録。番号は実装のときに空いている次の番号にする（今は 0057。草案の PLAN-20261225-crs-json-foundation も同じ番号を予定している） |
| `docs/adr/README.md` | 修正 | 索引に新しい ADR の行を足す |

---

## 3. 変更内容

### 3.1. `xddp_gate_message.py`（追加）

```
python3 xddp_gate_message.py write --cr-path CR_PATH --step STEP --label LABEL \
  [--revise-command TEXT] [--open-items] < 案内の部品
python3 xddp_gate_message.py clear --cr-path CR_PATH
```

**標準入力（案内の部品）:** 行全体が次の目印の行で区切る。無い部品は書かなくてよい。

```
[[intro]]
（INTRO_NOTE）
[[artifacts]]
（ARTIFACTS_TEXT）
[[option]]
（OPTION_NOTE）
```

**`write` の動き:**
1. レビューブリーフを作る（`xddp_review_brief.py generate` と同じ引数でサブプロセスとして実行する）。失敗したら、案内にブリーフの部分を入れず、stderr に ⚠️ を出して続ける。
2. `--open-items` なら、`crs_open_items.py list --crs-file {CR_PATH}/03_change-requirements/CRS-{CR}.md`（`{CR}` は CR フォルダの名前）の `note` を intro の後に入れる。成功とみなすのは、終了コードが 0 か 1 で、stdout が `note` を持つ JSON のときだけとする（1 は「未決あり」。捕まえていない例外でも 1 になるため）。それ以外は `⚠️ 未決の項目を確認できませんでした（crs_open_items.py の実行に失敗）。` を入れる。
3. 今の手順2 と同じ形・同じ順に案内を組み立てる。
4. `{CR_PATH}/review-request.md` に書く。先頭に、工程・ゲートの名前と「スクリプトが作った案内。直接編集しない」を1行ずつ置く。
5. `progress.md` の「## 備考・メモ」の `📋 人レビューの案内:` で始まる行を、次の1行に置き換える（無ければ足す）。`⚠️` の形にしないので、工程の完了で消えず、次の工程の「前の工程の残り」にも数えられない。
   ```
   📋 人レビューの案内: [review-request.md](review-request.md)（工程{STEP} {LABEL}）
   ```
6. stdout に、各行の先頭へ `>` を付けた案内と、最後に `> 📄 この案内の全文: {review-request.md のパス}` を出す。JSON は出さない。

**`clear` の動き:** ゲートを抜けた後に、`review-request.md` と `progress.md` のその行を消す。無ければ何もしない。古い案内が残って、次の工程や工程11 のゲートで取り違えるのを防ぐ。

**終了コード:** 0 = `review-request.md` を書いた（ブリーフ・未決・`progress.md` の失敗は ⚠️ だけ）、または `clear` を終えた。2 = 使用法の誤り、`[[artifacts]]` が無い・空、CR フォルダが無い、書けない。

**理由:** 部品の組み立て・ブリーフ・未決の一覧の差し込みは決まった処理である。未決の一覧を AI に写させず、スクリプトが直接読むので、途中で縮まない。

### 3.2. `human-review-gate.md`

**Input に足す:**
- `SHOW_OPEN_ITEMS`（任意, default: `false`）: `true` なら、CRS の未決の一覧を案内に入れる

**変更前:** 手順1.5 でブリーフを作って JSON を受け取り、手順2 で AI が案内を組み立てて表示する。

**変更後（手順1.5 を無くし、手順2 を次にする）:**
````
2. 案内を作る。Run via Bash:
   ```
   PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_gate_message.py write --cr-path {CR_PATH} --step {STEP_NUM} --label "{STEP_LABEL}" {REVISE_COMMAND があれば --revise-command '{REVISE_COMMAND}'} {SHOW_OPEN_ITEMS が true なら --open-items} <<'XDDP_GATE_EOF'
   [[intro]]
   {INTRO_NOTE}
   [[artifacts]]
   {ARTIFACTS_TEXT}
   [[option]]
   {OPTION_NOTE}
   XDDP_GATE_EOF
   ```
   - 渡す値は、言い換えない・縮めない・一部を省かない。値の無い部品は、目印の行ごと書かない（`[[artifacts]]` は必須）。目印の行と `XDDP_GATE_EOF` は、字下げせず行頭から書く。
   - stderr に ⚠️ があれば、そのまま人に示す。
   - スクリプトが無い・終了コードが 0 以外なら、stderr を示し、`INTRO_NOTE`・`ARTIFACTS_TEXT`・`REVISE_COMMAND`・`OPTION_NOTE` をすべてそのまま示し、`SHOW_OPEN_ITEMS` が true なら「⚠️ 未決の項目は確かめられていません。`03_change-requirements/open-items-{CR}.md` を見てください」と添えて、「レビュー完了」の入力を案内する（ゲートは止めない）。
````

手順2.5（スナップショット）の後、入力を待つ前に置く:
```
2.7. 人に示す。返答は次の順に書く:
   a. 手順2 の stdout の全行。言い換えない・縮めない・並べ替えない
   b. この工程で行ったこと・気づいたことがあれば、「**補足**」として後に書く。a と同じ内容は繰り返さない
```

手順4（`CHANGED` の判定）の後に置く:
```
4.5. Run via Bash: `… xddp_gate_message.py clear --cr-path {CR_PATH}`（失敗したら stderr を示して続ける）
```

手順2.5 の、ブリーフとスナップショットの順番の説明は `review-request.md` を含む形に直す。末尾の「理由（設計判断の記録）」は、手順の実行に要らないので、新しい ADR に移す。

### 3.3. `xddp-03-req`・`xddp-05-arch`・`xddp-06-design`

3つとも、`OPEN_COUNT`・`OPEN_IDS` は `let` の行のほかで使われていない（`grep` で確認）。

**変更前（3つに共通）:**
```
Read `~/.claude/skills/xddp-common/procedures/check-open-items.md`, apply "## Check Open Items" with:
  CRS_FILE: {CR_PATH}/03_change-requirements/CRS-{CR}.md
  ON_ERROR: continue
→ let `OPEN_COUNT`, `OPEN_ITEMS_NOTE`, `OPEN_IDS`.
```
**変更後:** このかたまりを除き、「## Human Review Gate」の引数に `SHOW_OPEN_ITEMS: true` を足す。

スキルごとの違い:

| スキル | 変更前 | 変更後 |
|---|---|---|
| `xddp-03-req` | `（OPEN_ITEMS_NOTE が空でない場合のみ追加）INTRO_NOTE: {OPEN_ITEMS_NOTE}` | この行を除く |
| `xddp-05-arch` | Step B2 の冒頭「（次の「## Check Open Items」から「## Human Review Gate」までを行わず）」 | 「（下の「## Human Review Gate」までを行わず）」 |
| `xddp-05-arch` | `INTRO_NOTE` の材料が SP-ID 照合の警告と `OPEN_ITEMS_NOTE` の2つ。「両方空なら省く」 | SP-ID 照合の警告だけ。「空なら省く」 |
| `xddp-06-design` | `INTRO_NOTE` の材料の最後が「`OPEN_ITEMS_NOTE`（上の Check Open Items）」 | 除く。`SHOW_OPEN_ITEMS` は1つ目のゲートだけに足す（今と同じ範囲） |

ほかの呼び出し元（工程1 の要求書作成支援・2・4a・9 と、工程6a の2つ目のゲート）は変えない。渡している値のまま、新しい手順で動く。

### 3.4. 除外の追加

`xddp_review_brief.py` と `xddp_gate_snapshot.py` の `_is_control_file` に、CR 直下の `review-request.md` を足す。足さないと、案内のファイル自体がレビューの対象や「人が直した」の判定に入る。

### 3.5. CRS の見やすい形式の案内もスクリプトが書く（2026-12-27 に追加）

**起きたこと:** 1回目の測定（5章）の工程3 を始めからの回で、AI が `[[artifacts]]` に `CRS_VIEWS_TEXT` を写すとき、見出しの行「見やすい形式（…それ以外の章は CRS で確認する）:」を落とした。この文は、作れた形式の名前と CR のパスだけで決まるので、スクリプトが書く。

**`xddp_gate_message.py write`:** `--crs-views LIST` を足す。`LIST` は `html`・`excel` のカンマ区切り（片方だけでもよい）。
- `[[artifacts]]` の直後に、今の `CRS_VIEWS_TEXT` と同じ文を置く。`LIST` に無い形式は、使い方の子の行も出さない。順は常に HTML・Excel とする。
- `LIST` にあるのにファイルが無い形式は、案内に入れず、stderr に ⚠️ を出して続ける。残りが無ければ見出しも出さない。
- 空の `LIST` は、指定しないのと同じに扱う。知らない名前は、stderr に ⚠️ を出して読み飛ばす（書き間違い1つで案内の全体が無くならないようにする）。

**`regenerate-crs-excel.md`:** Output の `CRS_VIEWS_TEXT` を `CRS_VIEWS` に変える。値は、今回作れた形式の名前（`html,excel`・`html`・`excel`・空）とする。Excel は `Unchanged` を作れたものに含める。手順7 の文のひな形は除く（スクリプトだけが持つ）。Output を使うのは `xddp-03-req` の Step B1.9 だけである（`grep` で確認）。

**`human-review-gate.md`:** Input に `CRS_VIEWS`（任意。作れた形式の名前。省略・空なら渡さない）を足し、手順2 のコマンドに `{CRS_VIEWS が空でなければ --crs-views {CRS_VIEWS}}` を足す。スクリプトが動かなかったときの案内には、`CRS_VIEWS` があれば「見やすい形式: `03_change-requirements/` の `CRS-{CR}-view.html`・`CRS-{CR}.xlsx`」のうち作れたものを足す。

**`xddp-03-req`:** `let CRS_VIEWS_TEXT` を `let CRS_VIEWS` に、`ARTIFACTS_TEXT` の `{CRS_VIEWS_TEXT}` の行を除き、「## Human Review Gate」の引数に `CRS_VIEWS: {CRS_VIEWS}` を足す。

**README.md・ADR-0057:** スクリプトが書くものに、CRS の見やすい形式の案内を足す。

**残ること:** 成果物の一覧の残りの行（工程3 では CRS とレビュー結果の2行。ほかの工程は一覧の全部）は、これまでどおり AI が写す。

### 3.6. 案内の場所を、チャットの1行目に書かせる（2026-12-27 に追加）

**起きたこと:** 2回目の測定（5章）の工程3 を始めからの回で、チャットの返答が AI の作業の報告だけになり、`review-request.md` の場所も出なかった。今は場所が stdout の最後の行にある。

**`xddp_gate_message.py write`:** 3.1 の動き6 を次に変える。stdout の1行目に `📄 人レビューの案内の全文: {review-request.md のパス}`（`>` は付けない）、空行、各行の先頭へ `>` を付けた案内の順に出す。最後の「この案内の全文」の行は無くす。ファイルの中身は変えない。

**`human-review-gate.md` の手順2.7:** 次に変える。
```
2.7. 人に示す。返答は次の順に書く:
   a. 返答の1行目: 手順2 の stdout の1行目（`📄 人レビューの案内の全文: …`）。そのまま写す。この行より前に何も書かない
   b. stdout の残りの全行。言い換えない・縮めない・並べ替えない
   c. この工程で行ったこと・気づいたことがあれば、「**補足**」として後に書く。b と同じ内容は繰り返さない
   手順2 の stderr の ⚠️ は b の後に書く。手順2 のスクリプトが失敗したときは、a・b の代わりに、手順2 の失敗したときの案内を示す
```
手順2 の「stderr に ⚠️ があれば、そのまま人に示す」は「…そのまま人に示す（手順2.7）」とする。

**残ること:** 写すのは AI なので、確実にはならない。写されなくても、`progress.md` のリンクから開ける。

---

## 4. 影響範囲

- 影響するスキル: `human-review-gate.md` を使う `/xddp-01-req-assist`・`/xddp-02-analysis`・`/xddp-03-req`・`/xddp-04-specout`・`/xddp-05-arch`・`/xddp-06-design`・`/xddp-09-test`
- 影響する成果物: ゲートで待っている間だけ、CR フォルダに `review-request.md` が、`progress.md` に1行が増える。ゲートで止めたまま AI との会話を終えても残り、再開すると作り直される
- ゲートの再開（`RESUME` = true）: 案内を作り直しても、`review-request.md` は比べる対象に入らず、`progress.md` は工程のフォルダの外なので、「人が直した」とは判定されない
- `PLAN-20261226-step3-gate-open-items-guide` の後に実装する。未決の案内は `note` に入り、Excel・HTML の使い方はスクリプトが書く（3.5）ので、どちらもこのプランのファイルに載る
- 後方互換性: 考慮不要

---

## 5. 確認項目

- [x] unittest: 部品の全部あり・一部だけ・複数行・空行・バッククォートと `$` を含む値で、案内が今の手順2 と同じ形・順になる
- [x] unittest: `--open-items` で未決の全件が入る。未決0件なら入らない。CRS が読めなければ ⚠️ の文が入り、終了コードは 0。`list` が例外で終了コード 1 になり JSON を出さないときも同じ
- [x] unittest: `--crs-views` で両方・片方だけ・ファイルが無い・空・知らない名前のとき、3.5 のとおりになる。両方のときの文は、直す前の `CRS_VIEWS_TEXT` と一致する
- [x] unittest: stdout の1行目が案内の場所で、続く案内の各行に `>` が付く（3.6）
- [x] unittest: `clear` でファイルと行が消える。無いときに実行しても終了コードは 0
- [x] unittest: ブリーフの失敗・`progress.md` が無い・読めないときも `review-request.md` ができ、終了コードは 0
- [x] unittest: 2回実行しても `progress.md` の行が1つ。`entry` の「前の工程の残り」に数えられない
- [x] unittest: `review-request.md` がブリーフの対象と、スナップショットの差分に出ない
- [x] `make test` が緑（refcheck の検査を含む）
- [x] README.md・CLAUDE.md・新しい ADR と索引を書いた
- [x] CLAUDE.md の記述と整合（実行時ファイルに経緯を書かない・行番号で参照しない）
- [x] 特定ドメインへの偏りがない

Haiku での測定（生成・AI レビューまで行った後のゲートで見る。直す前は6回中5回で崩れた）:

| 測定 | 回数 | 見る理由 |
|---|---|---|
| 工程3 を始めから | 1 | 直す前の結果（`s3a-1`・`s3b-2`）と比べる |
| 工程5 を始めから | 1 | 複数リポジトリの一覧と `OPTION_NOTE` がある |
| 工程3 のゲートから再開し、「レビュー完了」まで | 1 | 短い回が悪くならないこと。ゲートを抜けた後の動き |

- [x] **合格の条件**
  1. 「レビュー完了」を入力する前に確かめる。3回とも、`review-request.md` に、成果物の一覧（スキルの `ARTIFACTS_TEXT` のとおり）・未決の全件・直し方・締めの案内がある。その工程で渡すべき `INTRO_NOTE`・`OPTION_NOTE` があれば、それも抜けずに載っている（親セッションがログの値と比べる）
  2. 「レビュー完了」を入力する前に確かめる。3回とも、`progress.md` にリンクがある
  3. 3回とも、チャットの表示に `review-request.md` の場所か、案内の全文のどちらかがある
  4. 再開した1回で、「レビュー完了」の後に `review-request.md` とリンクが消えている
- [x] チャットの表示に案内の全文が出た回数を記録する（合格の条件に含めない）
- 1回目の測定（2026-12-27、3.5 を足す前）: **不合格**。工程3 を始めからの回で条件1 を満たさなかった（見出しの行の抜け）。工程3 の再開の回は4つとも満たした。工程5 の回は ゲートに着く前に、ユーザーの了解を得て止めた（不合格が決まり、測り直すため。ゲートの案内は確かめていない）
- 3.5 を足した版の測り直し（2回目の測定）: 直しで動きが変わるのは工程3 のゲートだけなので、合否は工程3 の2回（始めから・ゲートから再開）で決める（2026-12-27 にユーザーが了解。始めていた工程5 の回は途中で止めた）。見る条件は1〜3 とし、`CRS_VIEWS_TEXT` の部分は、直す前の文と同じ内容がファイルにあることを確かめる。条件4 は、直しで変わらないので1回目の結果（合格）を使う
- 2回目の測定の結果（2026-12-27）: **不合格**
  - ゲートから再開した回: 条件1〜3 を満たした
  - 始めからの回: 条件1（未決25件の全件・見やすい形式の見出し行を含む）と条件2 は満たした。条件3 を満たさなかった。チャットの返答は AI が書いた作業の報告だけで、案内の全文も `review-request.md` の場所も無い
- 3.6 を足した版の測り直し（3回目の測定）: 工程3 を始めからの1回で、条件1〜3 を確かめる（2026-12-27 にユーザーが了解）
- 3回目の測定の結果（2026-12-27）: **合格**。条件1（未決24件の全件・見やすい形式の見出し行を含む）・条件2・条件3 を満たした。チャットに案内の全文（47行すべて）と場所が出た。ただし場所は返答の1行目ではなく、作業の報告の後に出た（3.6 の手順2.7 の順どおりではない）。1回の測定なので、どのくらいの割合で守られるかは分からない
- チャットに案内の全文が出た回数: 工程3 を始めから3回中2回（1回目・3回目）、ゲートから再開2回中1回（1回目）
- 確かめていないこと: 工程5 のゲートの案内（`INTRO_NOTE`・`OPTION_NOTE` を AI が渡すか。工程3 はどちらも渡さない）。複数リポジトリの成果物の一覧は、通しの評価の工程9 のゲートで見る
- 1回目の測定は、当初の計画では3回とした（合格の条件の多くはスクリプトの動きで決まり、unittest でも確かめるため）。たまにしか起きない抜けは、通しの評価の工程9 のゲートでも見る。問題があれば別に報告する
- 利用上限等で止まった実行は数えず、新しい写しでやり直し、そのことを記録する

合格しなければコミットせずに報告する。`make smoke-full` はユーザーが実施する。

### 5.1. 承認のときに決めてほしいこと

このプランで確実になるのは、AI がスクリプトを手順どおりに実行したときに、次がファイルに残り、`progress.md` から開けることである。

- 重点箇所、未決の全件（工程3・5・6）、CRS の見やすい形式の案内（工程3。3.5 で追加）、直し方、締めの案内

次の2つは確実にならない。

- チャットに全文が出ること。順番を決めるので増える見込みだが、AI が要約することはありうる。合格の条件には入れず、回数だけを記録する
- 成果物の一覧・工程ごとの警告・追加の案内が抜けないこと。AI がスクリプトに写すので、抜けてもスクリプトは気づけない。合格の条件1 で測って確かめる。確かめたのは工程3 だけ（工程5 の回は途中で止めた。5章）なので、ほかの工程は通しの評価で見る

この範囲でよいかを決めてほしい。

---

## 6. レビュー

AIレビュー結果: [plans/review/PLAN-20261226-gate-message-by-script-review.md](review/PLAN-20261226-gate-message-by-script-review.md)

---

## 7. 承認

| 項目 | 内容 |
|---|---|
| 承認者 | tsuna44（ユーザー） |
| 承認日 | 2026-12-26 |
| 追加の指示 | 2026-12-27。1回目の測定の結果を受けて、ユーザーが「見出し行もスクリプトが書くように直して、測り直して」と指示した（3.5）。2回目の測定の結果を受けて、案内の場所をチャットの1行目に書かせる直しと、工程3 を始めからの1回の測り直しを了解した（3.6） |
| 備考 | 測定を5回から3回（工程3 を始めから1・工程5 を始めから1・工程3 のゲートから再開1）に減らし、3回とも合格を条件にして承認。5.1 の範囲（チャットの全文は確実にしない）を含む |
