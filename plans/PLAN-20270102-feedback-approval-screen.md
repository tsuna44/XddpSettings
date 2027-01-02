# PLAN-20270102-feedback-approval-screen

作成日: 2027-01-02  
ステータス: **実装完了**

---

## 1. 背景・目的

`/xddp-feedback {CR} code` は、コードに合わせて CHD を直した案を `.pending` に書き、人が承認してから CHD に反映する。
承認の画面では、確認項目（CHD §7）の元の文と新しい文を並べ、人が決めることを漏れなく示す決まりになっている（`PLAN-20270102-chd-sync-confirm-items`、コミット `eb5b894`）。

動作の試験（Haiku、`~/xddp-eval/views-20261225/` の fbk2-2）では、CHD の中身は正しく直ったが、画面は決まりどおりに出なかった。画面を AI が手順の文から組み立てているためである。

| # | 出るべきもの | 実際の画面（`rest-fbk2-2.txt`） |
|---|---|---|
| 1 | 変わった行の元の文と新しい文 | 「行番号のみ」等の要約1列になった |
| 2 | §7.1 の変わった行（1件） | 出なかった |
| 3 | SP と矛盾する行の番号（#6・#7・#16・#22）と、矛盾としての一覧 | #6・#7・#16 の番号が出ず、#22 は変化の表に「食い違い」とだけ出た。エージェントは4つとも報告していた（`logs/fbk2-2.jsonl`） |
| 4 | 「コードが誤りなら、承認せずに直す」の案内 | 出なかった。試験で「コードは直さずに続けて」と先に伝えた影響かもしれない |
| 5 | #21 の対応SP番号の変化（`…020` → `…010`） | 出なかった。今の手順の表にも、この列が無い |

最後の報告（Step 8）も同じ形で欠けた（`rest-fbk2-5.txt` 52〜60行目）。直した・足した番号、矛盾する行の番号、確認項目を直す手順（レビューファイルに行を足して `/xddp-revise`）が無かった。

承認の画面は、SP に無い動作や SP と矛盾するコードに人が気づく場所である。見落とすと、誤ったコードの内容が CHD に入る。

**目的:** 差分・番号・決まった文を、スクリプトが毎回同じ形で出す。AI はそれをそのまま示す。

**範囲に入れないもの:**
- `crs_rewritten_refs.py origins` の `--with-code` の付け忘れ（影響が小さい）
- CHD §2〜§6 の変化の表示
- 承認の後に止まったときの自動の再開

**範囲の決定:** Step 8 の最後の報告（`final`）も範囲に入れる（2027-01-02、人の決定。上の欠けが実例）。

---

## 2. 変更対象ファイル

| ファイル | 変更種別 | 概要 |
|---|---|---|
| `ClaudeCode/.claude/skills/xddp-feedback/scripts/feedback_approval.py` | 追加 | 承認の画面（`screen`）と最後の報告の一部（`final`）を作る |
| `ClaudeCode/.claude/skills/xddp-feedback/scripts/tests/test_feedback_approval.py` | 追加 | 上の unittest |
| `ClaudeCode/.claude/agents/xddp-chd-sync-agent.md` | 修正 | §7 の報告を JSON ファイルに書く |
| `ClaudeCode/.claude/skills/xddp-feedback/SKILL.md` | 修正 | Step 1-code-c・1-code-e・2・8 |
| `ClaudeCode/.claude/skills/xddp-common/scripts/md_tables.py` | 修正 | docstring の「呼び出し元」に `feedback_approval.py` を足す（動作は変えない） |
| `README.md` | 修正 | スクリプトの表、成果物の表、エージェントの表 |
| `docs/adr/ADR-0061-feedback-undesigned-files.md` | 修正 | D15〜D17 を足す |

`xddp_review_brief.py` は変えない。新しいファイルは `06_design/{repo}/work/` の下に置くので、今の決まりのままレビューの対象から外れる。

---

## 3. 変更内容

### 3.1. 決めること

| 決定 | 内容 | 理由 |
|---|---|---|
| D15 | 画面はスクリプトが作り、AI は言い換えずに示す。AI が書くのは、理由と動作の説明だけ | 差分・番号・決まった文は意味の判断が要らない。AI に任せると抜ける（1章） |
| D16 | §7 の報告は、CHD を直したエージェントが自分で JSON に書く。呼び出し元の AI は写し直さない | 1章の 3 は、報告にあった番号が、写すときに落ちた |
| D17 | 画面と同じ文をファイルにも残し、その場所を1行目に出す | AI がチャットで縮めても、人が全文を開ける。人レビューの案内（`xddp_gate_message.py`）と同じやり方 |

### 3.2. 置き場所（どれも `{CR_PATH}/06_design/{repo}/work/feedback-code/`）

| ファイル | 書く人 | 内容 |
|---|---|---|
| `{CHD のファイル名}.report.json` | `xddp-chd-sync-agent` | §7 の報告 |
| `approval.md` | `screen` | 画面の全文 |
| `approval.json` | `screen` | Step 2・8 で使う一覧 |

`.report.json` は次の実行で上書きする。`approval.md`・`approval.json` は、`screen` が始めに消してから作る（失敗したときに、前の回の一覧を使わないため）。どれも消してよい。

`approval.json` の形（CHD ごとに分ける。一部だけ承認されたときに、その CHD の分だけを使うため）:

```json
{"cr": "CR", "repo": "REPO", "chds": [{
  "chd": "CHD のファイル名", "report": "ok",
  "changed": ["21"], "added": ["23"], "removed": [],
  "unstated": [], "contradicts": [], "nothing_left": []
}]}
```

- `report` は `ok`・`unreadable`（無い・読めない・キーが足りない）・`stale`（`.pending` より古い）のどれか。`ok` でないとき、空の `contradicts` は「矛盾が無い」を意味しない。
- `unstated`・`contradicts`・`nothing_left` の要素は、`.report.json` と同じ形。

### 3.3. エージェントの報告（`xddp-chd-sync-agent.md`）

**Inputs に足す行**（`OUTPUT_FILE` の後）:

```
- `REPORT_FILE`: path of the JSON file for the Section 7 report (Process 8). Write it after `OUTPUT_FILE`.
```

**Process 8 の変更前**（87〜90行目）: `For Section 7, report the number of each row with the reason` から `or 「確かめることが無い」` までの4行。86行目（§4・`ADDED_FILES`・直した節）と91行目以降（「該当変更」）は残す。

**変更後**（4行を次に置き換える）:

````
   For Section 7, write the report to `REPORT_FILE` as JSON in the form below, after `OUTPUT_FILE`. In the text report, only say that you wrote it.
   Write all four keys, even if a list is empty. Write row numbers as strings.
   - `rows`: each rewritten or added row, with the recorded reason or 「理由の記録なし」. You may omit rows in which only file names or line numbers changed.
   - `unstated`: behaviors reported as 「SP に記載なし」: the SP-ID, the Section 3 heading number, and the behavior in one plain sentence (the input or situation, and the result). If several rows confirm the same behavior, write one entry with all the row numbers.
   - `contradicts`: 「SP と矛盾」: what the SP says and what the code does. In `rows`, list the numbers of all the rows whose expected result the code does not meet, including rows you left unchanged. Do not write the numbers only in the text. If no row confirms the behavior, leave `rows` empty and describe the behavior in `behavior`.
   - `nothing_left`: 「確かめることが無い」, with the reason in `note`.
   （この下に、次の JSON の例を置く）
````

```json
{
  "rows": [{"no": "21", "reason": "記録された理由。無ければ「理由の記録なし」"}],
  "unstated": [{"rows": ["23"], "sp": "SP-ID", "section": "3.1", "behavior": "入力・状況と結果を1文で", "reason": "…"}],
  "contradicts": [{"rows": ["6", "7"], "behavior": "", "sp": "SP-ID", "sp_says": "SP の内容", "code_does": "コードの動作"}],
  "nothing_left": [{"rows": ["9"], "note": "確かめることが無い理由"}]
}
```

### 3.4. スクリプト `feedback_approval.py`

標準ライブラリだけで書く。節・表の読み取りは `md_tables.py`（`xddp-common/scripts/`）を使う。

**`screen`**

```
feedback_approval.py screen --cr CR --cr-path CR_PATH --repo REPO --file CHD [--file CHD …] [--renamed OLD=NEW …]
```

repo ごとに1回実行する。`{file}`・`{file}.pending`・`{file}` の `.report.json` を読む。

差分の決まり:
- §7 の行は番号（`#` 列）で、§7.1 の行は「回帰の候補」と「起点」で突き合わせる。§7.1 の突き合わせでは、`--renamed` の組を同じ名前とみなす。
- **すべての列**を比べ、変わった行・足した行・消えた行を出す。
- 変わった所が `--renamed` の名前と行番号（`:29-32` の形）だけの行は、変わった部分だけを1行で出す。ほかの行は、元の文と新しい文を全文で出す。
- 行番号に付いたファイル名は、元と新のどちらかで省いてあれば違いとしない（`:33` → `src/dispatcher.py:37`）。
- `--renamed` を渡し忘れると、名前だけの変化も全文で出る。表示は増えるが、漏れない。

画面の形（stdout。人に決めてもらうことを先に出す。内容は材料 fbk2-2 の例）:

```
📄 承認の内容の全文: {CR_PATH}/06_design/device-svc/work/feedback-code/approval.md

> ## device-svc: 確かめてほしいこと
> ❓ 次の動作は CRS の SP に書かれていません。この動作でよいですか？ 確認項目はコードに合わせて書いたので、誤っていてもテストでは見つかりません。
> - CHD-CR-2026-910-UR-001.md #23（CR-2026-910-SP-001-001.010）: {動作}。理由: {理由}
>
> 誤りがあれば、承認せずにコードを直してから `/xddp-feedback CR-2026-910 code` をもう一度実行してください。よければ、承認の後に CRS へ書き足すかを尋ねます。
>
> ⚠️ 次の確認項目は、コードの動作が SP と矛盾します。動作の記述は直していません（名前・行番号だけを直した行があります）。承認しても、矛盾は残ります。
> - CHD-CR-2026-910-UR-001.md #6・#7・#16・#22（CR-2026-910-SP-001-001.010）
>   - SP: {SP の内容}
>   - コード: {コードの動作}
>
> コードが誤りなら、承認せずにコードを直してから …（今の SKILL.md の2文）
>
> ⚠️ 変わってはならないとしていた振る舞いの記述が変わっています。意図した変更かを確かめてください: CHD-CR-2026-910-UR-001.md #21
>
> ## device-svc: 確認項目の変化（直した 6・足した 3・消えた 0、§7.1 は 1）
> ### CHD-CR-2026-910-UR-001.md
> **#21（回帰）直した** — 理由: {理由}
> - 元: {全文}
> - 新: {全文}
> - 対応SP番号: CR-2026-910-SP-001-001.020 → CR-2026-910-SP-001-001.010
>
> **#23（正常系）足した** — 理由: {理由}
> - 新: {全文}
>
> **名前・行番号だけが変わった行**
> - #8: `:29-32` → `:29-33`
> - §7.1 `src/device_registry.py`: `src/alert_dispatcher.py:13` → `src/dispatcher.py:13` …
```

- 表ではなく箇条書きにする。材料の確認内容は最長 628 字あり、6列の表では読みにくい。
- 該当が無い部分は出さない。変化が1件も無ければ「確認項目の変化はありません」とだけ出す。
- 「確かめることが無い」の行も、番号と理由を ⚠️ で出す。
- 回帰の行への ⚠️ は、確認内容が名前と行番号のほかに変わったときに出す。

報告と差分が合わないときは、次のように出して続ける。

| 状況 | 出し方 |
|---|---|
| 全文で出す行の理由が報告に無い | その行に「⚠️ 報告なし」 |
| 報告の番号が表に無い | 「⚠️ 報告の番号が確認項目の表にありません」と、報告の内容 |
| §7.1 が名前と行番号のほかに変わった | その行に「⚠️ 名前のほかも変わっています」 |
| 行が消えた、番号が重なっている | その行に ⚠️ |
| 報告が無い・JSON として読めない・キーが足りない（`unreadable`） | 先頭に「⚠️ エージェントの報告を読めません。SP に無い動作と、SP と矛盾する動作は確かめられていません」。差分は出す |
| 報告が `.pending` より古い（`stale`） | 報告の内容を出し、先頭に「⚠️ 前の回の報告かもしれません」 |
| §7 の表が読めない | 「⚠️ {CHD}: 確認項目の表を読めません」と、`{file}` と `{file}.pending` の場所 |

終了コードは、0 が画面を出した（⚠️ があっても 0）、2 が使用法の誤り・CHD か `.pending` が無い・書き込めない。

**`final`**

```
feedback_approval.py final --cr CR --cr-path CR_PATH --repo REPO [--file CHD …]
```

`approval.json` を読み、Step 8 に出す次の文を stdout に出す。`--file` を付けると、そのファイルの分だけを出す（一部だけ承認されたとき）。
- 直した・足した確認項目の番号と、TSP があるときの案内（SKILL.md 553〜556行目の文）
- 「SP と矛盾」「確かめることが無い」の一覧と、直し方の案内（同 558〜561行目の文）。レビューファイルの場所は「その CHD のレビューファイル（`06_design/{repo}/review/` の下）」と書く

- `report` が `ok` でない CHD には「⚠️ SP と矛盾する動作は確かめられていません」

`approval.json` が無ければ終了コード 2。

### 3.5. `xddp-feedback/SKILL.md`

| 箇所 | 変更前 | 変更後 |
|---|---|---|
| Step 1-code-c（270行目の前後） | エージェントに `OUTPUT_FILE` を渡す | `REPORT_FILE: {CR_PATH}/06_design/{repo}/work/feedback-code/{file のファイル名}.report.json` も渡す |
| Step 1-code-e（329〜347行目） | `diff` の結果から、AI が表・❓・⚠️ の文を組み立てる | 下のとおり |
| Step 2（410〜415行目） | `UNSTATED_ITEMS`・`OPEN_CONFIRM_ITEMS` は画面を作るときに AI が覚えた一覧 | 承認されたファイルの `approval.json` の `unstated`・`contradicts` と `nothing_left` から読む。使い方は変えない。一覧を確かめられない CHD の扱いは下のとおり |
| Step 8（553〜556・558〜561行目） | AI が番号と案内を書く | repo ごとに `final` を実行し、stdout を Step 1-code-e と同じ決まりで示す。その repo の `screen` が終了コード 0 以外だったか、`final` が失敗したら、stderr と、承認された CHD の `.report.json` の `contradicts`・`nothing_left` をそのまま示し、「⚠️ 確認項目の番号と直し方の案内を作れませんでした」と添える |

Step 8 の `UNSTATED_ITEMS` の行（557行目。CRS に反映したか除外したか）は、人の答えで決まるので、今のまま AI が書く。

**Step 1-code-e の変更後:**

```
repo ごとに、Run via Bash:
`PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-feedback/scripts/feedback_approval.py screen --cr {CR} --cr-path {CR_PATH} --repo {repo} --file {file}（ファイルの数だけ） --renamed '{old}={new}'（RENAMED_MAP[{repo}] の組の数だけ）`

返答は次の順に書く:
1. stdout の全行（repo ごと）。言い換えない・縮めない・表に直さない・並べ替えない。人が先に答えていることも省かない。
   コードブロックで囲まず、Markdown の本文として書く。出力が途中で切れていたら、`approval.md` を Read して示す
2. 同期済みファイルの表と、CHD に足していない変更ファイルの ⚠️（今の 318〜327行目）
3. 気づいたことがあれば「**補足**」。1 と同じ内容は繰り返さない
4. 承認の質問

「エージェントの報告を読めません」が出たら、`.report.json` を Read する。JSON の書き方だけの誤りなら、内容を変えずに直して1回だけ実行し直す。
終了コードが 0 以外なら、stderr と `diff {file} {file}.pending` の §7 の部分と `.report.json` の中身を、そのまま示して続ける。
```

**Step 2 に足す文**（`UNSTATED_ITEMS` の段落の前）:

```
承認された CHD ごとに、`{CR_PATH}/06_design/{repo}/work/feedback-code/approval.json` の `unstated` を `UNSTATED_ITEMS`、`contradicts` と `nothing_left` を `OPEN_CONFIRM_ITEMS` とする。
その repo の `screen` が終了コード 0 以外だったときは、`approval.json` を使わず（前の回のものが残っていることがある）、CHD の `.report.json` から同じキーを読む。
`report` が `ok` でない CHD と、`approval.json` を使わなかった CHD では、SP と矛盾する動作を除けていないことがある。その CHD から抽出した項目は候補に残し、Step 3 の一覧で「⚠️ SP と矛盾しないかを確かめられていません」と付ける。
```

候補は Step 3 で人が選ぶので、止めずに印を付ける。自動では除かない。

画面の決まった文（❓ の質問、⚠️、「承認せずに直す」の案内）はスクリプトに移し、SKILL.md からは消す。

### 3.6. README.md・ADR-0061

- README.md「### 決定的処理スクリプト」の表に `feedback_approval.py` の行を足す。
- README.md「## プロジェクト固有ファイル」の表に `{CR}/06_design/{repo}/work/feedback-code/` の行を足す。
- README.md の `md_tables.py` の行の呼び出し元に `feedback_approval.py` を足す。
- README.md の `xddp-chd-sync-agent` の行に、§7 の報告をファイルに書くことを足す。
- ADR-0061 の D14 の後に D15〜D17 を足す。Consequences の「承認の後、CRS への反映の前に止まると、「SP に記載なし」の一覧は残らない」を、「`approval.md` に残る。CRS への反映は自動では再開しないので、人が見て足す」に直す。

### 3.7. 選ばなかった案

- **SKILL.md の文を強めるだけにする:** 今の手順にも「すべて示す」とある。それでも要約された。
- **呼び出し元の AI が報告を JSON に写す:** 番号が落ちた所が残る。
- **承認の画面を「## Human Review Gate」に乗せる:** あの手順は工程の状態（`👀`）と再開の記録を動かす。`/xddp-feedback` は工程の外の操作なので合わない。

---

## 4. 影響範囲

- 影響するスキル・コマンド: `/xddp-feedback {CR} code` だけ。`arch`・`design`・`test` の Step 2 以降は変わらない
- 影響するエージェント: `xddp-chd-sync-agent`（呼び出し元は `xddp-feedback` だけ）。`tools:` は変えない（`Write` は既にある）
- `md_tables.py` は docstring だけを変える。ほかの呼び出し元への影響はない
- 影響する工程: なし（工程対象外の操作）
- 後方互換性: 考慮しない
- 残るリスク:
  - AI が stdout を縮めることは、スクリプトでは防げない。1行目のファイルの場所で補う
  - 報告の中身（SP と矛盾するかの判断）の正しさは、今と同じくエージェントによる

---

## 5. 確認項目

### 5.1. LLM を使わない確認（必須）

- [x] unittest: 直した・足した・消えた行／対応SP番号だけの変化／名前と行番号だけの変化／`--renamed` なし／§7.1 の名前の変化とそれ以外の変化／回帰の ⚠️／3.4 の「合わないとき」の表の全行／変化なし／セルの中の `\|`／複数の CHD／`final` の `--file` あり・なし／`approval.json` の `report` の3つの値／`screen` が失敗したとき、前の回の `approval.json` が残らない
- [x] 材料 `snaps/fbk2-2` の CHD と `.pending`、実際の報告を写した JSON で `screen` を実行し、次が出る
  - 変わった行 #8・#13・#14・#16・#21・#22、足した行 #23〜#25、§7.1 の1件
  - #21 の対応SP番号の変化と、回帰の ⚠️（#21 だけ。#14・#16・#22 は名前と行番号だけなので出ない）
  - 矛盾する行 #6・#7・#16・#22 と「承認せずに直す」の案内、❓ の #23・#25
- [x] `make test` が緑

### 5.2. 動作の試験（任意。始める前に人に確かめる）

- [x] fbk2 と同じ材料で、承認の画面まで（2ターン）を Haiku で1回実行する。エージェントが読める JSON を書き、AI が stdout をそのまま示す。前回の同じ範囲の費用は約 $0.72

### 5.3. 決まりとの整合

- [x] SKILL.md・エージェントに、行番号での参照・プランの参照・履歴を書いていない
- [x] 画面の文と JSON の例が、特定のドメインに偏っていない
- [x] README・ADR-0061 を更新した

---

## 6. レビュー

AIレビュー結果: [plans/review/PLAN-20270102-feedback-approval-screen-review.md](review/PLAN-20270102-feedback-approval-screen-review.md)（3回実施。2027-01-02 合格、未対応 0件）

---

## 7. 承認

| 項目 | 内容 |
|---|---|
| 承認者 | tsuna44 |
| 承認日 | 2027-01-02 |
| 備考 | 5.2 の動作の試験も行う（人の指示） |

---

## 8. 作業状況

- 更新日時 / ブランチ / 最後のコミット: 2027-01-02 / main / このプランを含むコミット
- 未コミットのファイル（この作業の分だけ）: なし
- 終わったこと: 実装、unittest 24件、全テスト緑（refcheck の warning 2件は、この作業で変えていない `invoke-reviewer.md` の検査B）、配置、5.2 の動作の試験
  - 承認の画面まで（ログ `fbk3-1`・`fbk3-2`。約 $0.59）: 画面の空でない34行が、すべてそのまま出た。エージェントの JSON も読めた
  - 試験で見つけて直した2点: 矛盾する行の番号が文章に書かれ、番号の欄が空だった（エージェントの指示を直した）。行番号にファイル名が付いただけの #14 に、余計な ⚠️ が出た（スクリプトを直し、unittest を足した）
  - 直した後: エージェントだけを1回実行し（ログ `fbk4-1`。約 $0.19）、番号の欄に #6・#7・#16・#22 が入った。スクリプトは fbk2-2・fbk3-2 の材料で確かめた
- 次にすること: なし
- 未確認: Step 2 が `approval.json` を読む所、Step 8 の `final` を AI がそのまま示すか（`final` の出力は unittest と材料で確認）、`screen` が失敗したときの続け方、`make smoke-full`
