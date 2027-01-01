# PLAN-20270101-cross-sp-scope-table

作成日: 2027-01-01  
ステータス: **実装完了**

---

## 1. 背景・目的

CRS の SP が書き換わったとき、cross の DSN・CHD に影響しうるのに人に示されない見落としを無くす。あわせて、cross に関係しない SP の古い記録が cross の TSP に写って出る、余計な問いかけも無くす。

### 1.1. 起きていること（CR-2026-910 の写し `~/xddp-eval/views-20261225/snaps/` をスクリプトで読んで確かめた。2027-01-01）

- **見落とし:** `d35-2` では、SP-003-001.020 の本文が書き換わり（検証エラーの記録に「許容値の一覧」を残すことが加わった）、repo の DSN・CHD・コードでは挙がった。cross の CHD の49行目には同じ記録の内容が古いまま書かれているのに、`dsn:cross`・`chd:cross` は挙がらなかった。
- **余計な問いかけ:** `s9-2` では、SP-001-001.020 が `tsp:cross` で挙がった。cross の CHD はこの SP の内容（送信元種別の設定）を「cross 対象外」としており、cross の TSP の行にも対応する TC が無い。

### 1.2. 原因

`crs_rewritten_refs.py` は、SP の ID が書かれている所だけを「場所」として見る。cross の DSN・CHD のテンプレートには SP-ID の欄が無い（ADR-0051 の Context）。そのため、ID が無いときに「cross に関係しない」のか「ID を書いていないだけ」なのかを区別できない。

### 1.3. 直し方の要点

1. cross DSN に、CRS の全 SP と、その扱い（`扱う`／`及ぶと確認できず`）の表を1つ置く。
2. `扱う` の SP は、cross の DSN・CHD の本文に ID が無くても、書き換わったら人に示す。
3. `及ぶと確認できず` の SP は、尋ねずに知らせ、記録を今の本文に進める。cross の TSP も、§4.1 でその SP に対応する TC が無ければ同じ扱いにする。
   進める前の版を記録に残し、人が表を `扱う` に直したら、もう一度尋ねる。
4. 表の漏れは `artifact_lint.py` が見つける。表の中身は、工程5 の AI レビューと人のレビューで確かめる。

### 1.4. 効果の見込み（写しに規則を当てはめて数えた）

SP-001-001.020 を `及ぶと確認できず`、ほかの4つの SP を `扱う` と仮定した。

| 写し | 今、挙がる SP | この直しの後 | 新しく挙がる SP |
|---|---|---|---|
| `s5-2`・`s6-1` | 1 | 3 | SP-001-001.010・SP-003-001.010 |
| `s7-3` | 1 | 4 | SP-001-001.010・SP-003-001.010・SP-003-001.020 |
| `s9-2` | 4 | 4 | SP-001-001.010（SP-001-001.020 は消える） |
| `d45-1` | 1（SP-001-001.020） | 2 | SP-001-001.010・SP-003-001.020（SP-001-001.020 は消える） |
| `d35-2` | 2 | 3 | SP-001-001.010（SP-003-001.020 は、cross の DSN・CHD でも挙がるようになる） |

SP-001-001.020 は、どの写しでも知らせるだけになる。

- **示す SP は、`s9-2` を除いて増える。** 新しく挙がる SP は、どれも記録の後に CRS の本文が実際に変わった SP で、今は cross の分が黙って古いままになっている。問いかけは今と同じく1回にまとめ、答えれば記録が進むので、同じ書き換えでは再び出ない。
- この数は、写しの記録に規則を1回だけ当てはめたもの。前の工程で答えていれば、後の工程の数は減る。

### 1.5. 範囲の決定（2027-01-01。人の決定）

- **`及ぶと確認できず` の SP が書き換わったときは、尋ねずに知らせるだけにする。** 知らせには、理由と変わった所を載せる。毎回尋ねる案は選ばない（3.9）。見落としうる場合は、4章の「残る弱点」に書く。
- **知らせて進めた記録に、進める前の版の印（`unconfirmed_from`。3.5）を残す。** 人が表を `扱う` に直せば、もう一度尋ねる。印を付けず、人が cross の成果物を直接直す案は選ばない（直し漏れが後の工程で挙がらない）。

---

## 2. 変更対象ファイル

`S` = `ClaudeCode/.claude/skills`

| ファイル | 変更種別 | 概要 |
|---|---|---|
| `S/xddp-05-arch/templates/05_design-approach-memo-cross-template.md` | 修正 | 「### 3.1. SP との対応」の表を足す |
| `S/xddp-05-arch/SKILL.md` | 修正 | Step A-cross に、表の書き方を足す |
| `S/xddp-06-design/SKILL.md` | 修正 | Step A-cross で、`扱う` の SP に関わるインタフェースを漏れなく CHD に入れる |
| `S/xddp-common/scripts/md_tables.py` | 修正 | 表を読む関数 `cross_scope_rows`。docstring の呼び出し元に `artifact_lint.py` を足す |
| `S/xddp-common/scripts/crs_rewritten_refs.py` | 修正 | `places`・`scan` で表を使う。`record --unconfirmed`。docstring |
| `S/xddp-common/scripts/review_context.py` | 修正 | cross の TSP の `other_repo_sps` に、表で `及ぶと確認できず` の SP を含める。docstring |
| `S/xddp-common/scripts/artifact_lint.py` | 修正 | cross DSN の表の検査 `cross_scope`（X1〜X3）。`md_tables` の import。docstring |
| `S/xddp-common/procedures/propagate-crs-changes.md` | 修正 | R1・2・W1・W2・W8・7 |
| `ClaudeCode/.claude/agents/xddp-reviewer.md` | 修正 | `LINT_RESULTS` の説明に `cross_scope` を足す |
| `S/xddp-common/reviewer-checklists/DSN.md`・`CHD.md` | 修正 | Cross Checklist |
| `S/xddp-common/scripts/tests/` の `test_crs_rewritten_refs.py`・`test_artifact_lint.py`・`test_review_context.py`・`test_md_tables.py`（新規） | 修正 | テスト |
| `docs/adr/ADR-0059-cross-sp-scope-table.md`・`docs/adr/README.md` | 追加・修正 | 設計判断 |
| `README.md` | 修正 | 「決定的処理スクリプト」の表の `crs_rewritten_refs.py`・`review_context.py`・`artifact_lint.py`・`md_tables.py` の行 |

---

## 3. 変更内容

### 3.1. cross DSN のテンプレート

**変更前:** 「## 3. インタフェース設計」の表の後は、水平線と「## 4. 実装依存順序」。

**変更後:** 表と水平線の間に足す。
```
### 3.1. SP との対応

> CRS の全 SP を1行ずつ書く。「扱い」は次のどちらか。
> - `扱う`: 上の表のインタフェースか、その前後の処理の決まりに関わる。「インタフェース・理由」に、関わるインタフェースの名前を書く。
> - `及ぶと確認できず`: リポジトリ間のインタフェースに関わると確かめられなかった。「インタフェース・理由」に、確かめた範囲と理由を書く。「影響なし」とは書かない。
> 迷うときは `扱う` にする。`及ぶと確認できず` の SP が CRS で書き換わると、cross の成果物を直すかは尋ねず、知らせるだけになる。

| SP ID | 扱い | インタフェース・理由 |
|---|---|---|
| {CR番号}-SP-XXX-YYY.ZZZ | {扱う／及ぶと確認できず} | {インタフェース名、または確かめた範囲と理由} |
```

**理由:** 「3.」の小見出しにするので、ほかの節の番号が変わらず、番号で参照している手順を直さなくてよい。表は DSN だけに置く。cross の CHD は必ず cross DSN から作るので（無ければ作らない）、両方に置くと食い違いのもとになる。

### 3.2. `xddp-05-arch/SKILL.md`「## Step A-cross」

**変更前:** `REQ_CONSTRAINTS` の項目が、生成の指示の最後。

**変更後:** その後に足す。
```
- Read `{CR_PATH}/03_change-requirements/CRS-{CR}.md` Section 2 し、全 SP を「### 3.1. SP との対応」に1行ずつ書く。扱いを決められない SP は `扱う` にする。
```

**理由:** 今の指示では SPO だけを読み、CRS を読むと書いていない。全 SP を載せるには CRS が要る。

### 3.3. `xddp-06-design/SKILL.md`「## Step A-cross」

**変更前:**
```
  「## 1. 実装依存関係」「## 2. インタフェース変更サマリ」は、cross/DSN の「## 3. インタフェース設計」「## 4. 実装依存順序」から作る.
```

**変更後:** この行の後に足す。
```
  cross/DSN の「### 3.1. SP との対応」で `扱う` の SP に関わるインタフェースを、漏れなく入れる。内容は cross/DSN の「3.」から取り、CRS から補わない（SP の表は CHD に写さない）.
```

**理由:** 表で `扱う` とした SP の内容が、CHD から漏れないようにするため。CRS を読ませないのは、`chd:cross` の記録が cross DSN を作った時点の版を写すので、CHD の内容と記録の版を合わせるため。

### 3.4. `md_tables.py`

**変更前:** なし

**変更後:** `cross_scope_rows(lines, id_rx)` を足す。cross DSN の「### 3.1.」の最初の表の行を `[{"sp_id", "scope", "note", "line"}]`（`line` は 0 始まり）で返す。列は名前（`SP ID`・`扱い`・`インタフェース・理由`）で探し、節・表・列が無ければ空の一覧を返す。`scope` は前後の空白とバッククォートを除いた値をそのまま返す。

**理由:** `crs_rewritten_refs.py` と `artifact_lint.py` が同じ読み方をするため。

### 3.5. `crs_rewritten_refs.py`

**変更前（`Consumers.places` の最後の分岐。`dsn:*`・`chd:cross`）:**
```python
            else:
                out.extend({"file": rel, "location": "本文", "line": k + 1, "text": lines[k].strip()}
                           for k in _lines_with(lines, sp))
```

**変更後:** cross DSN の表を `Consumers` の初期化で1回読み、次のとおりにする。

| 表の扱い | `dsn:cross` の場所 | `chd:cross` の場所 |
|---|---|---|
| `扱う` | 今までどおり（表の行も ID を含むので、必ず1つ以上になる） | 本文の ID の行。1つも無ければ、cross DSN の表のその行（`location` は `DSN §3.1`） |
| `及ぶと確認できず` | 表の行を除いた、本文の ID の行 | 今までどおり |
| 表に行が無い・値が決まり以外・同じ SP の行の扱いが食い違う | 今までどおり | 今までどおり |

`tsp:cross` の場所は変えない。

**`scan`:** 表の扱いが `及ぶと確認できず` の SP は、次のとおりにする。

- 下流ごとに「知らせるだけ」かを決める。`dsn:cross`・`chd:cross` は場所が無いとき。`tsp:cross` は、§4.1 にその SP の行があり、どの行にも ○ の TC が無いとき（ほかの所に ID があってもよい）。それ以外は今までどおり。
- 「知らせるだけ」で、記録の版が今の CRS と違えば、`rewritten` でなく新しい出力 `cross_unconfirmed`（`[{"sp_id", "title", "note", "consumers": [{"consumer", "places", "diff"}]}]`）に入れる。`note` は表の「インタフェース・理由」。
- 「知らせるだけ」で、その下流にその SP の記録が無ければ、場所が無くても `unrecorded` に入れる（R1 が今の本文で記録し、次の書き換えから知らせられる）。

**記録の印 `unconfirmed_from`:** 知らせて記録を進めた印。値は進める前の版の sha。

- `record --unconfirmed`（`--from`・`--no-change` とは一緒に使えない）は、記録の版が今の CRS と違う SP だけを今の版に進め、この印を付ける。既に印があれば、印の値は変えない（最初の版を残す）。進めた SP の `no_change` の印は消す（人が見ていない版を「人の決定」としてレビュアーに渡さないため）。記録の版が今と同じ SP と、記録の無い SP は変えない。
- `record --from` は、写した版に印があれば印も写す。ほかの `record`・`origins` は印を消す。
- `scan` は、表の扱いが `扱う` で印がある記録を、印の版と今の CRS とで比べる（違えば `rewritten` に入れ、`recorded_text`・`diff` も印の版から作る）。扱いが `扱う` でなければ印を使わない。

**理由:** 表が `及ぶと確認できず` でも、cross の DSN・CHD の本文に ID が書かれているか、TSP に対応する TC があれば、今までどおり尋ねる（見落とさない側に倒す）。表が無い・読めないときは今の動きに戻り、工程を止めない。印が無いと、知らせと同時に記録が進むので、人が AI の判断の誤りに気づいて表を直しても、cross の CHD・TSP が古いまま挙がらない。

### 3.6. `propagate-crs-changes.md`

**(a) 手順 R1**

**変更前:** `REW_ASK` の項目で終わり、`cross_unconfirmed` の扱いは無い。

**変更後:** `REW_ASK` の項目の後に足す。
```
   - `REW_SCAN.cross_unconfirmed` は `REW_ASK` に入れず、尋ねない。記録と知らせは手順7 で行う
```

**(b) 手順2「書き換えた SP」**

**変更前:** SP ごとの表示に、cross の扱いは無い。

**変更後:** 最初の項目の末尾に足す。
```
。`cross_unconfirmed` にもある SP には「cross DSN では『及ぶと確認できず』（{note}）」と添える
```

**(c) 手順 W1 の 1.**

**変更前:** 読むものは、cross DSN の「3.」「4.」など。

**変更後:** 「3.」に「（「3.1」のその SP の扱いを含む）」を足す。扱いが `及ぶと確認できず` でも、今の本文で判断し直す。

**(d) 手順 W2 の 2.**

**変更前:** 「3.」「4.」「1.」「5.」の直し方だけを書く。

**変更後:** 「3. インタフェース設計」の項目の後に足す。
```
      - 「3.1. SP との対応」の、`REV_CROSS_PLAN` の SP の行を `扱う` にし、関わるインタフェースを書く（行が無ければ足す。直さなかった変化があっても `扱う` にする）。CRS にあって表に無いほかの SP の行も足し、CRS に無い SP の行は消す。扱いを決められない SP は `扱う` にする
```

W2 の 1. の、退避に失敗したときの ⚠️ の文「人が直す内容: {REV_CROSS_PLAN}」の後に足す。
```
。cross DSN の「3.1」で、その SP の行を「扱う」に直してください（直さないと、次からは知らせるだけになることがあります）
```

**(e) 手順 W8**

**変更前:** `cross の下流は場所が無いと挙がらないので、`

**変更後:** `cross の下流は、cross DSN の「3.1」で「扱う」でない SP だと挙がらないことがあるので、`

**(f) 手順7**

**変更前:** `PROPAGATION_NOTE` に書く項目の一覧から始まる。

**変更後:** 一覧に足す。
```
   - `REW_SCAN.cross_unconfirmed` の (下流, SP) のうち、SP が `REV_SPS` に無いもの: 下流ごとに Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_rewritten_refs.py record --cr-path {CR_PATH} --cr {CR} --consumer {その下流} --sp-ids {SP をカンマ区切り} --unconfirmed --step {STEP_NUM} --today {TODAY}`。SP ごとに「CRS で書き換わったが、cross DSN の「3.1」で「及ぶと確認できず」としているので、{下流} を直すかは尋ねていない: {SP}（理由: {note}。変わった所: {diff}）。及ぶなら、cross DSN の「3.1」のその行を「扱う」に直してください。次の工程の始めか `/xddp-feedback {CR} design` で、cross の成果物を直すかを尋ねます」と書く
```

**理由:** 「及ぶと確認できず」は AI の判断なので、黙って扱いを変えず、人が見直せる形で書き換えのたびに知らせる（CLAUDE.md「人の依頼は LLM の関係判断で拒否しない」）。記録を進めるので、同じ書き換えの知らせは1回で済み、cross の TSP にも古い記録が写らない。記録を手順7 で行うのは、手順2 で「工程を止める」を選んだときや途中で中断したときに、知らせが人に届かないまま消えないようにするため。`REV_SPS` の SP を除くのは、W1 で cross を直すかを人に尋ねているため（記録は W1 の 4. と W2〜W5 が行う）。
W2 で `REV_CROSS_PLAN` の SP を必ず `扱う` にするのは、人が「cross を直す」と答えた SP だから。直せなかった変化があっても、次の呼び出しでまた挙がる。
W2 で CRS に無い SP の行を消すのは、残すと次の cross DSN のレビューで I3 の error になるため。

### 3.7. `artifact_lint.py`

**変更前:** cross DSN の表の検査は無い。

**変更後:** `--doc-type DSN` で、親フォルダが `cross` のときだけ、結果に `cross_scope`（`crs`・`ids` と同じ形。ほかは `applicable: false`）を足す。どれも `warning`。

| 検査 | 内容 |
|---|---|
| X1 | CRS の SP の行が表に無い（節・表が無いときは、1件にまとめる） |
| X2 | 「扱い」が `扱う`・`及ぶと確認できず` のどちらでもない、または同じ SP の行の扱いが食い違う |
| X3 | 「インタフェース・理由」が空、またはセル全体がテンプレートの `{…}` のまま（名前に波括弧を含むインタフェースは挙げない） |

CRS が無い・SP を列挙できないときは、X1 を `checks_skipped` に入れる。

**理由:** 表の漏れは件数の照合なので、スクリプトで見つける。工程5 の後に CRS に足した SP は表に無いのが普通なので、error にしない。表に残った消えた ID は、今ある `ids` の I3 が見つける。

### 3.8. レビュアーの定義・チェックリスト・レビュアーに渡す事情

- `xddp-reviewer.md` の `LINT_RESULTS`: 「When `DOCUMENT_TYPE: DSN` and the target is the cross DSN, it additionally contains a `cross_scope` category holding X1〜X3（「3.1. SP との対応」の漏れ・値・理由）」を足す。転記の決まりの ``For the `crs`/`ana`/`spo`/`ids` categories`` に `cross_scope` を足す。
- `DSN.md` の Cross Checklist に足す: 「「### 3.1. SP との対応」の扱いが、CRS の SP の内容と「3. インタフェース設計」に合っているか。`及ぶと確認できず` の SP に、インタフェース・受け渡す値・順序に関わる内容が無いか（あれば 🟡 で `扱う` にするよう指摘する）」
- `CHD.md` の Cross Checklist に足す: 「cross の DSN の「### 3.1」で `扱う` の SP に関わるインタフェースが、「## 2. インタフェース変更サマリ」にすべてあり、内容が DSN の「3.」と合っているか」

**変更前:** どれもなし。**理由:** `及ぶと確認できず` を誤ると書き換えが問いかけにならないので、別のコンテキストで確かめる。

**`review_context.py` の `other_repo_sps`（cross の TSP のとき）**

**変更前:** `chd:cross` の記録に無く、どれかの repo の CHD の §3 か §4 にある SP を返す。

**変更後:** cross DSN の表で `及ぶと確認できず` の SP も、どれかの repo の CHD の §3 か §4 にあれば、`chd:cross` の記録があっても返す。表に行が無い・読めない・同じ SP の行の扱いが食い違うときと、`chd:cross` の記録が1件も無いときは、今までどおり。

**理由:** 3.5 で、`及ぶと確認できず` の記録の無い SP も `chd:cross` に記録するようになる。今のままだと、その SP が担当外から外れ、cross の TSP のレビューで「TC が無い」と指摘されうる。

### 3.9. 選ばなかった案

- **表を作らず、cross の TSP で TC が0件の SP を尋ねない。** 変更は小さいが、書き換えで cross のテストが要るようになっても気づけない。cross の DSN・CHD の見落としも直らない。
- **`record --from` を「ID が無ければ写さない」にする。** ID が無くても内容がある SP の書き換えを見落とす（PLAN-20261228-rewrite-record-places の 1.3 で、cross を外すと人が決めた）。
- **`及ぶと確認できず` の SP も毎回尋ねる。** 見落としは最も少ないが、関係しない SP の書き換えのたびに答えが要る。知らせには理由と変わった所を出すので、人が気づける。
- **知らせるだけの SP の記録を進めず、知らせた版を別に覚える。** 進める前の版を残せるが、cross の TSP を作るときに古い記録が写り、余計な問いかけが残る。
- **CHD にも同じ表を置く。** 3.1 の理由のとおり、食い違いのもとになる。

---

## 4. 影響範囲

- 影響する工程: 工程5・6（cross の生成とレビュー）、手順「## Propagate CRS Changes」を使う全工程。単一リポジトリの CR、cross DSN の無い CR は変わらない。
- `scan` の `rewritten` の形は変わらない。新しい出力 `cross_unconfirmed` を読むのは手順 R1・2・7 だけ。
- `records.json` を読む `review_context.py` のうち、`human_decisions` は `no_change` と `sha` だけを見るので、印 `unconfirmed_from` の影響を受けない。`other_repo_sps` は `chd:cross` の記録の有無を見るので、3.8 のとおり直す。
- cross の DSN を読む architect・designer・test-writer・coder には、「3.」に小見出しが1つ増えるだけで、インタフェースの表は変わらない。
- トークン: 工程5 の cross DSN の生成で CRS を読む分と、SP の数だけ行が増える（計測していない）。
- 後方互換性: 表の無い cross DSN は今までどおりに動く（X1 の warning が出る）。移行の手順は作らない。
- 関連するプラン:
  - `PLAN-20261228-rewrite-record-places`（実装完了。コミット 9ffa437）: 同じ `crs_rewritten_refs.py` の `do_record`・`cmd_record` を直した。この上に実装する。
  - `PLAN-20261223-crs-addition-cross-propagation`（草案）: 「cross DSN は SP-ID の欄を持たない」という前提が変わる。実装後に、その草案の 1.2 を見直す。
- 残る弱点（ADR-0059 に書く）:
  - AI が `及ぶと確認できず` を誤り、レビューと人の確認でも気づかないと、その SP の書き換えは知らせだけになる。
  - CRS の書き換えで、関わらなかった SP が関わるようになった場合も、知らせだけになる。
  - 工程5 の後に足した SP は、W2 で cross DSN を直すか、人が足すまで表に無く、今までどおりの動きになる。W2 が `扱う` で足した行は、その SP の内容が「3.」に入っていることまでは保証しない（足した SP を cross に派生させるのは `PLAN-20261223-crs-addition-cross-propagation`）。
  - CRS から消えた SP の行は、cross DSN を W2 か工程5 で直すまで残り、消えた ID の「本文の言及」として示される。

---

## 5. 確認項目

0 トークンで確かめるもの:
- [x] `cross_scope_rows`: 表がある／節が無い／表が無い／列が足りない／バッククォート付きの値
- [x] `places`: 3.5 の表のすべての組み合わせ
- [x] `scan`: `扱う` の SP の書き換えが、CHD の本文に ID が無くても `dsn:cross`・`chd:cross` で出る
- [x] `scan`: `及ぶと確認できず` の SP の書き換えは `cross_unconfirmed` に出て、`rewritten` に出ない。`record --unconfirmed` の後は、どちらにも出ない
- [x] `scan`: `record --unconfirmed` の後に表を `扱う` に直すと、進める前の版との差分で `rewritten` に出る。2回続けて進めた後も、最初の版との差分になる
- [x] `scan`: `及ぶと確認できず` の SP の `tsp:cross` は、§4.1 に ○ が無ければ `cross_unconfirmed`、○ があるか §4.1 に行が無ければ `rewritten`
- [x] `scan`: `及ぶと確認できず` で記録の無い SP は `unrecorded` に出る
- [x] `record`: `--unconfirmed` は版が同じ SP と記録の無い SP を変えない。`--unconfirmed` は `no_change` の印を消す。`--from` は印も写す。印の無い `record` は印を消す
- [x] 表の無い cross DSN で、`scan` の結果が今と同じ
- [x] 手順を読んで確かめる: W1 で「cross は直さない」と答えた SP に、手順7 の「尋ねていない」の知らせが出ない。W2 で直せなかった変化がある SP は、次の `scan` で `rewritten` に出る
- [x] `review_context.py`: cross の TSP で、`及ぶと確認できず` の SP は `chd:cross` の記録があっても `other_repo_sps` に出る。どの repo の CHD にも無ければ出ない。表が無ければ結果が今と同じ
- [x] `artifact_lint.py`: X1〜X3（X3 は、波括弧を含むインタフェース名を挙げない）と、repo の DSN・ほかの doc-type で `applicable: false`
- [x] `d35-2` の写しを作業用の場所に複製し、cross DSN に表を手で足すと、SP-003-001.020 が `dsn:cross`・`chd:cross` でも挙がる（元の写しは書き換えない）
- [x] `s9-2` の写しの複製に表を足し、`scan` すると、SP-001-001.020 が `tsp:cross` を含むどの下流でも `cross_unconfirmed` にだけ出る（`d45-1` でも同じ）
- [x] `make test` が緑、`refcheck` errors=0。特定ドメインへの偏りがない

LLM で確かめるもの（人が実施。原則1回）:
- [ ] 複数リポジトリの構成で工程5 を実行し、cross DSN の「3.1」に CRS の全 SP があり、扱いと理由が妥当である

---

## 6. レビュー

AIレビュー結果: 合格（2027-01-01。4回。指摘13件はすべて対応済み。保存先: [plans/review/PLAN-20270101-cross-sp-scope-table-review.md](review/PLAN-20270101-cross-sp-scope-table-review.md)）

---

## 7. 承認

| 項目 | 内容 |
|---|---|
| 承認者 | tsuna44 |
| 承認日 | 2027-01-01 |
| 備考 | |

---

## 8. 作業状況

- 更新日時 / ブランチ / 最後のコミット: 2027-01-01 / main / このプランを含むコミット（2章のファイルと一緒）
- 未コミットのファイル（この作業の分だけ）: なし
- 終わったこと: 実装、`setup.sh` での反映。`make test` は緑、refcheck は errors=0（warnings=2 は `invoke-reviewer.md` の検査B。今回は触っていない）。
  写しの複製6つで、尋ねる SP の数が 1.4 の表と一致した。表の無い写し67件は、`scan` の結果が変更前と同じ。元の写しは変わっていない
- 次にすること: 5章の LLM での確認（複数リポジトリの構成で工程5）と `make smoke-full` は未実施（行う場合は人）
- 不具合: なし
- 試してだめだったこと: なし
- 決まったこと / 人の判断待ち: 1.5 の2件が決まっている。`PLAN-20261223-crs-addition-cross-propagation` （草案）の 1.2 は、表ができた前提に直した（4章）
