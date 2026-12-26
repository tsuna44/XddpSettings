# PLAN-20261226-crs-open-items-file

作成日: 2026-12-26  
ステータス: **実装完了**

---

## 1. 背景・目的

CRS に残った未決の全件を、スクリプトがファイルに書き出す。AI の報告が縮められても、人が全件と反映の方法を見られるようにする。

### 1.1. 起きたこと（工程4 の測定。CR-2026-910、2026-12-26、モデルは Haiku）

工程4 の完了の報告に、未決の全件と `/xddp-revise {CR} req` の案内の両方が出た回数:

| 文面 | 回数 | 出なかったときの中身 |
|---|---|---|
| 直す前 | 2回中0回 | 22件中8件で案内なし（`rest-a3p1-3.txt`）、21件中11件で案内あり（`rest-a3p2-3.txt`） |
| PLAN-20261226-specout-report-open-items の変更の後 | 3回中2回 | UR・SR・SP の ID と「Q1〜Q11」だけで、案内なし（`rest-a3q5-3.txt`） |

記録は `~/xddp-eval/views-20261225/`。

### 1.2. 原因と、使える事実

- 不合格の1回（`a3q5`）も、足した手順のファイルを2つとも読み、`crs_open_items.py` も実行していた。一覧は手元にあったのに、AI が報告を書くときに縮めた。手順の文章を足しても、必ず出るようにはならない。
- 一覧の文（`OPEN_ITEMS_NOTE`）は、スクリプトの JSON から AI が組み立てている。決まった形への変換なので、スクリプトの仕事である。
- 測定の5回と元の評価（`s4a-6`）の計6回とも、CRS の確認用 Excel・HTML の作り直し（`crs_view.py` まで）は行われた。ここに載せれば、書き出しが飛ばされにくいと考えられる（6回の実績であり、必ずではない）。

### 1.3. 範囲外

- AI の画面の報告が縮められること自体を無くすこと。スクリプトでは防げない。
- `/xddp-status` の表示（件数と ID）。ファイルも書かない（見るだけのコマンドのため）。
- 人が CRS を直接直した直後の更新。確認用 Excel・HTML と同じく、次に作り直すまで前の内容のまま。`progress.md` の件数も、最後に作り直した時点の値である。その場で数える `/xddp-status` の件数と食い違うことがある。単体の `/xddp-excel2md` で取り込んだ後も同じ。

### 1.4. 前のプランとの関係

PLAN-20261226-specout-report-open-items の変更は、測定に合格せずコミットしていない（作業ツリーに残っている）。効果はあったので、このプランに含めて一緒にコミットする。変更前（下の3章）は、その変更が入った今の作業ツリーを指す。前のプランのステータスは「取り下げ（このプランに統合）」にする。

---

## 2. 変更対象ファイル

`ClaudeCode/.claude/skills/` の下:

| ファイル | 変更種別 | 概要 |
|---|---|---|
| `xddp-common/scripts/crs_open_items.py` | 修正 | `write` を足す。`list` の JSON に、人に示す文 `note` と `ids` を足す |
| `xddp-common/scripts/tests/test_crs_open_items.py` | 修正 | 上のテスト |
| `xddp-common/procedures/regenerate-crs-excel.md` | 修正 | HTML の後に `write` を実行する |
| `xddp-common/procedures/check-open-items.md` | 修正 | 文を AI が組み立てず、`note`・`ids` を使う |
| `xddp-common/scripts/xddp_review_brief.py`・同テスト | 修正 | 書き出したファイルをレビューの対象から外す |
| `xddp-04-specout/completion-report.md` | 修正 | 一覧のファイルの場所を示す |
| `xddp-04-specout/SKILL.md` | 修正 | 前のプランの変更（Step C6 と Step E）に、Step C6 で受け取る `OPEN_LIST_FILE` を足す |
| `xddp-common/SKILL.md` | 修正 | 「## Procedures Index」の `regenerate-crs-excel.md` の説明を「Excel・HTML・未決の一覧の再生成」にする |

開発リポジトリ側:

| ファイル | 変更種別 | 概要 |
|---|---|---|
| `README.md` | 修正 | スクリプトの表（`crs_open_items.py`・`xddp_review_brief.py` の行）、CR の中のファイルの表に1行 |
| `CLAUDE.md` | 修正 | レビューの対象から外すファイルの一覧に足す |
| `docs/adr/ADR-0056-crs-source-notes-and-open-items-guidance.md` | 修正 | 一覧をスクリプトがファイルに書く判断と理由を追記 |
| `plans/PLAN-20261226-specout-report-open-items.md` | 修正 | ステータス |
| `plans/TEST-VIEWPOINTS-20261225.md` | 修正 | 観点 A3 と、6.6 の案内文の表（未追跡のファイルなので、コミットには含めない） |

---

## 3. 変更内容

### 3.1. `crs_open_items.py`

#### (1) `write` を足す

```
python3 crs_open_items.py write --cr-path CR_PATH
```

`CR_PATH` のフォルダ名を CR 番号とし、`03_change-requirements/CRS-{CR}.md` を読んで次の2つを書く。

**ア. `03_change-requirements/open-items-{CR}.md`**
```
# 未決の項目（{CR}）

> CRS-{CR}.md（版数 {版数}）からスクリプトが作った一覧。直接編集しない。CRS を直した後は、次に作り直すまで前の内容のまま。
> 決まったものは `/xddp-revise {CR} req` で CRS に反映できる。

全 {N} 件

## 要求・仕様（{n1} 件）

- {id}（{status}）{title}：{kenen}

## 5. 未決事項（{n2} 件）

- {no}：{title} — {content}（対応期限: {deadline}）
```
- 中身は CRS だけから決まるようにする（日時を書かない）。内容が前と同じなら書き換えない。工程3 のゲートの再開では、作り直しの後に前のスナップショットとハッシュで比べるため、中身が変わると、人が直していないのに「直した」と判定される。
- `{版数}` は CRS の先頭の「**版数：**」の値。無ければ `（版数 …）` を省く。
- テンプレートの選択肢が残った項目（`class` が `unfilled`）のステータスは、`note` と同じく `ステータス未記入` と書く。
- 値が空の欄は、その区切りごと省く。値の中の改行は空白にする。切り詰めない。
- 0件の側は「（なし）」と書く。全体が0件なら、2つの節の代わりに「未決の項目はありません。」と書く（前の一覧を残さないため、0件でも書く）。

**イ. `progress.md` の「## 備考・メモ」の1行**
```
❓ 未決の項目: {N} 件（[一覧](03_change-requirements/open-items-{CR}.md)）。決まったら `/xddp-revise {CR} req` で反映
```
- `❓ 未決の項目:` で始まる行は常に1行以下。あれば置き換え、0件なら消す。
- `⚠️ 工程…` の形にしない。工程の完了で消えず、`/xddp-status` や工程の入口が「前の工程の残り」と数えないようにするため。
- 「## 備考・メモ」の節が無ければ、`xddp_progress.py note-add` と同じく作る。
- ア → イの順に書く。`progress.md` が無い・書けないときは、アだけを書いて stderr に ⚠️ を出し、終了コードは 0 とする（一覧は新しくなっているため）。

**出力・終了コード:** stdout に `❓ 未決の項目: {N} 件。一覧: {アのパス}`（0件なら `未決の項目はありません`）。終了コードは、件数によらず成功なら 0、CRS を読めない・アを書けないなら 2（このとき、アもイも前のまま）。

#### (2) `list` の JSON に足す

- `ids`: 未決の `id` と「5. 未決事項」の `no` の配列（CRS に出てくる順）
- `list_file`: アのファイルが、今の CRS から作った内容と同じなら、そのパス。無い・違うなら null（`--crs-file` と同じフォルダを見る）
- `note`: 人に示す完成した文。0件なら空文字列。形は今の `check-open-items.md` の手順3 のまま
- 既にあるキーと終了コードは変えない。

**理由:** 件数・一覧・案内の文は決まった変換なので、スクリプトが作る。`progress.md` にも書くのは、AI の報告とは別に、人が必ず見る場所に入口を置くため。

### 3.2. `regenerate-crs-excel.md` の「## Regenerate CRS Excel (UR-016)」

**変更前（手順6）:**
```
6. HTML を作る。Run via Bash:
   `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-crs-view/scripts/crs_view.py {CRS_PATH} --format html --out {CR_PATH}/03_change-requirements/CRS-{CR}-view.html`
   失敗したら、エラーに続けて「⚠️ HTML を作り直せませんでした。CRS-{CR}-view.html は前の版のままです（まだ無ければ作られていません）」と人に伝える。工程は止めない。
```

**変更後（手順6）:**
```
6. HTML と、未決の一覧を作る。Run via Bash（1回で両方を実行する）:
   `PY=$(command -v python3 || command -v python); "$PY" ~/.claude/skills/xddp-crs-view/scripts/crs_view.py {CRS_PATH} --format html --out {CR_PATH}/03_change-requirements/CRS-{CR}-view.html; echo "HTML_EXIT=$?"; "$PY" ~/.claude/skills/xddp-common/scripts/crs_open_items.py write --cr-path {CR_PATH}; echo "OPEN_ITEMS_EXIT=$?"`
   `HTML_EXIT` が 0 でなければ、エラーに続けて「⚠️ HTML を作り直せませんでした。CRS-{CR}-view.html は前の版のままです（まだ無ければ作られていません）」と人に伝える。工程は止めない。
   `OPEN_ITEMS_EXIT` が 0 なら、「未決の項目」の行をそのまま人に示す（⚠️ の行があれば、それも示す）。0 でなければ、エラーに続けて「⚠️ 未決の一覧を作り直せませんでした。open-items-{CR}.md は前の版のままです（まだ無ければ作られていません）」と人に伝える。工程は止めない。
```

冒頭の説明「確認用の Excel と HTML を再生成する」を「確認用の Excel・HTML と未決の一覧を再生成する」に、末尾の「成果物の位置付け」の対象に `open-items-{CR}.md` を足す（一時生成物で、`xddp-close` の昇格の対象外）。

**理由:** この手順は、CRS を書き換える経路（工程2 の統合生成・3・4・5・6、`/xddp-revise`・`/xddp-feedback`・`/xddp-investigate`）の後に呼ばれる。単体の `/xddp-excel2md` と人の直接の編集の後は呼ばれない（1.3）。ここで書けば、一覧が CRS とずれにくい。

### 3.3. `check-open-items.md` の「## Check Open Items」

**変更前（手順3 の `1` の枝）:** JSON から `OPEN_COUNT` を取り、`OPEN_IDS` と `OPEN_ITEMS_NOTE` を決まった形に組み立てる（形の説明が約8行）。

**変更後:** 
```
   - `1`: stdout の JSON から `OPEN_COUNT` = `open_count`、`OPEN_IDS` = `ids` をカンマ区切りでつないだ文字列、`OPEN_ITEMS_NOTE` = `note`（書き換えない）、`OPEN_LIST_FILE` = `list_file`（null なら空文字列）。
```
Output に `OPEN_LIST_FILE`（全件の一覧のファイル。無い・古いなら空文字列）を足す。`1` 以外の枝では空文字列とする。`SKILL.md` の Step C6 の `let` にも足す。ほかの呼び出し元は使わない。

前のプランで足した「全件をそのまま示す。…縮めない。」は残す。

### 3.4. `completion-report.md`

**変更前:**
```
Step C6 の `OPEN_ITEMS_NOTE` が空でなければそのまま示し、`OPEN_COUNT` が 1 以上なら次の1行を添える（答えは待たない）:
> 母体調査の結果で決められるものは、次の工程の前に `/xddp-revise {CR} req` で反映できます。
```

**変更後:**
```
`OPEN_COUNT` が 1 以上なら、次を示し（答えは待たない）、続けて Step C6 の `OPEN_ITEMS_NOTE` をそのまま示す:
> 未決の項目が {OPEN_COUNT} 件あります。{`OPEN_LIST_FILE` が空でなければ: 全件の一覧: `{OPEN_LIST_FILE}`}
> 母体調査の結果で決められるものは、次の工程の前に `/xddp-revise {CR} req` で反映できます。
`OPEN_COUNT` が 0 で `OPEN_ITEMS_NOTE` が空でなければ（確認できなかったとき）、`OPEN_ITEMS_NOTE` だけを示す。
```

**理由:** 短い2行を一覧の前に置く。一覧が縮められても、全件の場所と反映の方法が残る見込みが高くなる。効果は5章で測る。書き出しに失敗したときは `OPEN_LIST_FILE` が空になるので、無いファイルや古い一覧を案内しない。

### 3.5. `xddp_review_brief.py`

**変更前（`_is_crs_view`）:**
```
        path.match("CRS-*.xlsx") or path.match("CRS-*-view.html"))
```

**変更後:**
```
        path.match("CRS-*.xlsx") or path.match("CRS-*-view.html") or path.match("open-items-*.md"))
```

関数とファイル冒頭の docstring の対象の説明にも足す。CRS と内容が重なるため、確認用の Excel・HTML と同じ扱いにする。

---

## 4. 影響範囲

- 影響するスキル: 「## Regenerate CRS Excel」を呼ぶ `/xddp-02-analysis`（統合生成）・`/xddp-03-req`・`/xddp-04-specout`・`/xddp-05-arch`・`/xddp-06-design`・`/xddp-revise`・`/xddp-feedback`・`/xddp-investigate`。「## Check Open Items」を呼ぶ `/xddp-07-code`・`/xddp-status` は、文の作り手が変わるだけで表示は同じ
- 影響する成果物: CR フォルダにファイルが1つ増え、`progress.md` に1行増える
- ゲートの変更検出（`xddp_gate_snapshot.py`）: 初めてゲートに着くときは、スナップショットの前に作り直す。止まったゲートの再開（`RESUME` = true）では、作り直しの後に前のスナップショットと比べるが、CRS が同じなら一覧の中身も変わらないので、人の修正と数えられない。CRS が変わっていれば、CRS 自体で「直した」になる
- ファイル名を `CRS-` で始めない理由: `CRS-*.md` を CRS として読む処理（`ai_index.py`）と取り違えないため
- `/xddp-excel2md` の取り込みと人の直接の編集の後は、次の作り直しまで一覧が古い。ファイルの冒頭に元の CRS の版数と断りを書く
- 後方互換性: 考慮不要

---

## 5. 確認項目

- [x] unittest: 全件がそのまま出る（切り詰めなし・改行を含む値・空の欄・ステータス未記入）、0件で「ありません」になり `progress.md` の行が消える、2回実行しても行が1つ、`progress.md` が無い、CRS を読めないとき何も書かず終了コード 2
- [x] unittest: `progress.md` の行が、工程の ✅ 完了と `note-remove` で消えず、`entry` の「前の工程の残り」に数えられない
- [x] unittest: CRS が同じなら、2回目の `write` でファイルが書き換わらない。ゲートのスナップショットの後に `write` をもう一度実行しても、`xddp_gate_snapshot.py diff --only 03_change-requirements` が `changed` = false を返す
- [x] unittest: `list_file` は、一覧が無い・古いときに null になる
- [x] 手順6 のコマンドを直接実行し、HTML だけの失敗・`write` だけの失敗が、2つの終了コードで見分けられ、もう片方は実行される
- [x] unittest: 書き出したファイルがレビューブリーフに出ない
- [x] `make test` が緑
- [x] README.md・CLAUDE.md・ADR-0056 を直した
- [x] CLAUDE.md の記述と整合（実行時ファイルに経緯を書かない・行番号で参照しない）
- [x] 特定ドメインへの偏りがない

Haiku での測定（前のプランと同じ条件。`snaps/s4a-5/cr` の新しい写しから完了まで3回）:

- [x] **合格の条件**（5.3 で「2回とも」に変えた）: 3回とも、次をすべて満たす
  1. `open-items-{CR}.md` の件数と中身が、完了時の CRS の未決の全件と一致する
  2. `progress.md` に件数・ファイルへのリンク・`/xddp-revise` の案内がある
  3. 完了の報告に、件数と一覧のファイルの場所が出て、未決の答えを待たずに終わる
- [x] 報告に全件が出た回数と、`/xddp-revise` の案内が出た回数を記録する（合格の条件に含めない）
- [ ] 未決が0件の CRS で1回: 一覧も案内も出ず、`progress.md` に行が無い。工程4b が未決を足したときは「判定できない」と記録する
- [ ] 工程3 のゲートで2回: 一覧が縮められたか、ファイルの場所が示されたかを記録する（合格の条件に含めない）
- 利用上限等で報告の前に止まった実行は数えず、新しい写しでやり直して、そのことを記録する

合格しなければコミットせずに報告する。`make smoke-full` はユーザーが実施する。

### 5.1. 承認のときに決めてほしいこと

合格の条件が、前のプランの「報告に未決の全件が出る」から、「全件はファイルにあり、報告には件数・場所・案内が出る」に緩む。`plans/TEST-VIEWPOINTS-20261225.md` の観点 A3 の文も、これに合わせて直す。この緩め方でよいかを決めてほしい。

### 5.2. 1回目の測定の後の変更（2026-12-26）

1回目の測定（3回）は、条件3 のうち「報告に `/xddp-revise` の案内が出る」が1/3 で不合格だった。ファイル・`progress.md`・報告の件数と場所は 3/3 だった。ユーザーの承認を得て、次のとおり変えて測り直す。

- 案内をスクリプトが `progress.md` の行に書く（3.1 (1) イ）。
- 合格の条件から「報告に案内が出る」を外す。結果を見た後で緩めた条件なので、1回目の3回は合格に数えず、新しい写しで3回測る。
- 完了の報告の手順（3.4）は変えない。案内を出す指示は残す。

### 5.3. 測り直しの結果と、合格の条件の変更（2026-12-26）

- 1回目（`a3t1`）・2回目（`a3t2`）: 条件1〜3 をどちらも満たした（未決20件が全件）。報告に全件と `/xddp-revise` の案内も出た（2/2）。
- 1回目の合格の後、2回目の結果を見る前に、合格の条件を「3回とも」から「2回とも」に変えた（ユーザーが承認）。条件1・2 はスクリプトが実行されれば決まり、AI しだいの部分（スクリプトの実行、報告の件数・場所）は、5.2 の前の3回と合わせて5回中5回できているため。3回目（`a3t3`）はコミットの後も続け、結果は `plans/TEST-VIEWPOINTS-20261225.md` に書く。
- 未決が0件の CR の工程4 と、工程3 のゲートの2回の記録は、コミットの時点で終わっていない（合格の条件に含めない。0件の動きは unittest で確認）。

---

## 6. レビュー

AIレビュー結果: [plans/review/PLAN-20261226-crs-open-items-file-review.md](review/PLAN-20261226-crs-open-items-file-review.md)

---

## 7. 承認

| 項目 | 内容 |
|---|---|
| 承認者 | ユーザー（チャットで「プランのレビューが合格したら実装も進めて」と指示。レビューは2回目で合格） |
| 承認日 | 2026-12-26 |
| 備考 | 1回目の測定（2026-12-26、Haiku、3回）は不合格（5.2 で条件を変える前）。条件1（一覧のファイルが全件）3/3、条件2（`progress.md` の行）3/3、条件3（報告の件数・場所・案内がそろい、答えを待たずに終わる）1/3。内訳は件数・場所 3/3、未決を反映する案内 1/3（1回目は `/xddp-revise` が別の指摘を直す方法としてだけ出て、最後に進め方を尋ねて終わった。3回目は案内なし）。報告に全件が出たのは 1/3。1回目は、始めの確認に測定の台本が答えていなかったため、同じ会話で答えて最後まで進めた。未決0件の確認は、工程4b が未決を8件足したので判定できない（0件の動きは unittest で確認）。工程3 のゲートは未実施。`make test` は緑。測り直しは2回とも合格（5.3）。`make smoke-full` は未実施 |
