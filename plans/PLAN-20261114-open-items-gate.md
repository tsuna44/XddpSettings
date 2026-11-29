# PLAN-20261114-open-items-gate

作成日: 2026-11-14  
ステータス: **実装完了**

出どころ: `docs/xddp-loop-engineering-analysis-2026-11.md` の施策 A2（未決ゲート）と A3（ANA の「要確認」への回答の書き戻し）

---

## 1. 背景・目的

### 1.1 今の状態（2026-11-14 に確認）

| # | 事実 | 根拠 |
|---|---|---|
| 1 | ANA §3 の表には「確認要否」の列（要確認／解釈A採用）があるが、人の回答を書く列が無い | `xddp-02-analysis/templates/02_req-analysis-memo-template.md`「## 3. 曖昧性・不明点の抽出」 |
| 2 | 工程2 は、「要確認」の行を人に尋ねない。人レビューゲートで成果物のパスを示すだけ | `xddp-02-analysis/SKILL.md`「## Step B2: Human Review Gate」 |
| 3 | 仕様エージェントは、ANA の未決を CRS §5 に引き継ぐ。ステータスをどう付けるかの規則は無い | `xddp-spec-writer-agent.md`「### MODE=create」手順8 |
| 4 | CRS の UR・SR・SP にはステータス（確定／🔍 要検討／⚠️ 懸念あり／❓ 未決）があり、`crs_model.py` が読める | `xddp-common/scripts/crs_model.py` の `SPItem.status`・`SRItem.status`・`URItem.status` |
| 5 | 工程5・6・7 の SKILL.md、`xddp-common/SKILL.md`、`procedures/*.md`、`artifact_lint.py` に `未決`・`❓` の記述は無い | grep 0件 |
| 6 | CRS §5（未決事項）の表は `# / 項目 / 内容 / 対応期限` の4列。解決したかを表す列は無い | `xddp-03-req/templates/03_change-req-spec-template.md`「## 5. 未決事項」 |
| 7 | ANA のレビュー観点は「曖昧点・未解決事項がすべて解消されており」を求める | `xddp-common/reviewer-checklists/ANA.md`「## Downstream Readiness: ANA → CRS」項目3 |

### 1.2 困ること

- 曖昧な点への人の答えが記録に残らない。AI が「解釈A採用」とした根拠も、人が答えたのかどうかも後から追えない。
- 未決のステータスが付いた SP が、検査されないまま設計・実装へ進む。AI が推測で埋めて実装する経路がある。

### 1.3 目的

- 工程2 で「要確認」の行を人に尋ね、答えを ANA に書き戻す（A3）。
- 答えの無い行を CRS で `❓ 未決` にする規則を作る（A3）。
- 未決・要検討の件数を機械で数え、工程3・5・6 の人レビューゲートに示す。工程7 は、未決があれば人に尋ねてから進む（A2）。

### 1.4 やらないこと

- 受入基準の追加（施策 A1。別のプランにする）。
- 工程8・9・10 への未決の検査の追加。
- 未決を AI が解消すること。解消するのは人である。

---

## 2. 変更対象ファイル

パスは `ClaudeCode/.claude/` からの相対。`README.md` はリポジトリ直下。

| ファイル | 変更種別 | 概要 |
|---|---|---|
| `skills/xddp-common/scripts/crs_open_items.py` | 追加 | CRS の未決・要検討・§5 の行を列挙する |
| `skills/xddp-common/scripts/tests/test_crs_open_items.py` | 追加 | unittest |
| `skills/xddp-02-analysis/scripts/ana_questions.py` | 追加 | ANA §3 の「要確認」の行の列挙と、回答の書き込み（呼び出し元は工程2 だけなので、工程2 のスキルが所有する） |
| `skills/xddp-02-analysis/scripts/tests/test_ana_questions.py` | 追加 | unittest |
| `skills/xddp-common/procedures/check-open-items.md` | 追加 | 共通プロシージャ「Check Open Items」 |
| `skills/xddp-common/SKILL.md` | 修正 | 「## Procedures Index」に1行足す |
| `skills/xddp-02-analysis/templates/02_req-analysis-memo-template.md` | 修正 | §3 の表に `回答` の列を足す |
| `agents/xddp-analyst-agent.md` | 修正 | `回答` の列の初期値、修正モードで回答を変えない規則 |
| `skills/xddp-02-analysis/SKILL.md` | 修正 | 「要確認」を人に尋ねる手順を足す（full・quick の両方）。quick 手順8 の `FIXER_PARAMS` に `ANA_FILE` を足す |
| `skills/xddp-common/reviewer-checklists/ANA.md` | 修正 | 未回答の扱い |
| `agents/xddp-spec-writer-agent.md` | 修正 | 回答・未回答を CRS に反映する規則、§5 の行の扱い、`MODE: fix` の節（今は無い）、全モード共通のステータスの規則 |
| `skills/xddp-common/reviewer-checklists/CRS.md` | 修正 | 未回答に対応する項目のステータスの観点、未決があること自体を指摘しない旨 |
| `skills/xddp-03-req/templates/03_change-req-spec-template.md` | 修正 | §5 の注記（解決した行の扱い） |
| `skills/xddp-03-req/SKILL.md` | 修正 | 人レビューゲートに未決の一覧を出す。「## Step B: Review Loop」の `FIXER_PARAMS` に `ANA_FILE` を足す |
| `skills/xddp-05-arch/SKILL.md` | 修正 | 同上 |
| `skills/xddp-06-design/SKILL.md` | 修正 | 同上 |
| `skills/xddp-07-code/SKILL.md` | 修正 | 開始時に未決を検査し、あれば人に尋ねる |
| `skills/xddp-status/SKILL.md` | 修正 | 未決の件数を表示する |
| `README.md` | 修正 | 「決定的処理スクリプト」の表、「フェーズ一覧」の工程2・7 の説明 |

`CLAUDE.md`（プロジェクト）は変えない。スキル・エージェントの追加、予約名、置き場所の規則の変更が無いため。

---

## 3. 変更内容

### 3.1. `crs_open_items.py`（新規）

**役割:** CRS の未決の項目を、意味の判断なしに列挙する。

**使い方:**

```
python3 crs_open_items.py list --crs-file CRS_PATH
```

**処理:**

1. `crs_model.parse_crs_md` で CRS を読む（同じディレクトリの `crs_model.py` を import する）。
2. 全ての UR・SR・SP（1階層パターンの `direct_sp_list` を含む）のステータスを、次の順で分類する。
   - `未決`・`要検討`・`懸念あり`・`確定` のうち2つ以上を含む → `unfilled`（テンプレートの選択肢が残っている）
   - `未決` を含む → `open`
   - `要検討` を含む → `review`
   - `懸念あり` を含む → `concern`
   - `確定` を含む → `fixed`
   - 空 → `unset`
   - それ以外 → `unknown`
3. `ur_id` が空の UR（親 UR を持たない SR のまとまりを表す仮の UR）は、UR としては数えない。配下の SR・SP は数える。
4. §5（未決事項）の行は `parse_crs_md` の `pending` から取る。次の行は除く。
   - いずれかのセルに `{` を含む行（テンプレートの見本の行）
   - 全てのセルが「空とみなす値」の行。空とみなす値は、空文字列・`-`・`—`・`なし`・`（なし）`・`該当なし`（前後の空白を除いて完全一致）
5. `open_count` = 分類が `open`・`review`・`unfilled` の項目の数 ＋ §5 の行の数。

**出力（stdout に JSON 1オブジェクト）:**

```json
{
  "ok": true,
  "open_count": 3,
  "items": [
    {"id": "CR-1-SP-001-001.010", "level": "SP", "title": "…", "class": "open", "status": "❓ 未決", "kenen": "…"}
  ],
  "concerns": [
    {"id": "CR-1-SR-001-002", "level": "SR", "title": "…", "status": "⚠️ 懸念あり", "kenen": "…"}
  ],
  "section5": [
    {"no": "Q1", "title": "…", "content": "…", "deadline": "…"}
  ],
  "unset": ["CR-1-SP-002-001.010"]
}
```

- `items` には `open`・`review`・`unfilled` を入れる。CRS に出てくる順に並べる。
- `concerns` と `unset` は参考の情報で、`open_count` に数えない。`unknown` は `unset` に入れる。

**終了コード:**

| コード | 意味 |
|:---:|---|
| 0 | `open_count` が 0 |
| 1 | `open_count` が 1 以上 |
| 2 | 使用法の誤り、ファイルが無い・読めない、`parse_crs_md` が例外（`ValueError` 等。カテゴリの無い UR など）を投げた（stderr にメッセージ。stdout には何も出さない） |

**書き方の約束:** 標準ライブラリだけを使う。docstring に使い方・出力・終了コードを書く。先例は `crs_ur_scope.py`。

**理由:** ステータスを保持しているパーサは `crs_model.py` である。`artifact_lint.py` は検出だけを行いレビューを止めない設計なので、止める判定は別のスクリプトにする。

### 3.2. `test_crs_open_items.py`（新規）

テストケース:

| # | 入力 | 期待 |
|---|---|---|
| 1 | 全て `確定`、§5 は見本の行だけ | 終了コード 0、`open_count` 0 |
| 2 | SP の1つが `❓ 未決` | 終了コード 1、`items` に1件（`class: open`） |
| 3 | SR の1つが `🔍 要検討` | 終了コード 1、`class: review` |
| 4 | UR の1つが `⚠️ 懸念あり` だけ | 終了コード 0、`concerns` に1件 |
| 5 | SP のステータスがテンプレートのまま（`確定 / 🔍 要検討 / ⚠️ 懸念あり / ❓ 未決`） | 終了コード 1、`class: unfilled` |
| 6 | SP にステータスの行が無い | 終了コード 0、`unset` に1件 |
| 7 | §5 に実際の行が1つ | 終了コード 1、`section5` に1件 |
| 8 | 1階層パターン（SR なし）の SP が `❓ 未決` | 終了コード 1、`items` に1件 |
| 9 | 新規開発モード（`仕様：` の SP）が `❓ 未決` | 終了コード 1 |
| 10 | 親 UR を持たない SR のまとまり | 仮の UR が `items`・`unset` に出ない |
| 11 | ファイルが無い | 終了コード 2 |
| 12 | §5 に「- / なし / - / -」の行だけ | 終了コード 0（空とみなす値の行を数えない） |
| 13 | カテゴリ（H3）の無い UR を含む CRS | 終了コード 2、stdout は空 |

### 3.3. `ana_questions.py`（新規）

**役割:** ANA §3 の「要確認」の行を列挙し、人の回答を表に書き込む。

**使い方:**

```
python3 ana_questions.py list --ana-file ANA_PATH
python3 ana_questions.py answer --ana-file ANA_PATH --no N (--text TEXT | --text-stdin)
```

`--text` と `--text-stdin` はどちらか一方を必ず指定する。`--text-stdin` は標準入力の全文を回答として読む（スキルから人の文章を渡すときに使う。シェルの引用で壊れないようにするため）。

**`list` の処理:**

1. `## 3.` で始まる見出しから、次の `## ` の見出しの前までを §3 とする。
2. §3 の最初の表を読む。ヘッダに `確認要否` と `回答` の列が無ければ、終了コード 2（stderr に、無い列の名前を出す）。
3. いずれかのセルに `{` を含む行（見本の行）を除く。
4. `確認要否` のセルが `要確認` で始まる行を `questions` に入れる。`回答` のセルが空・`未回答` なら `answered: false`、それ以外は `true`。

**`list` の出力:**

```json
{
  "ok": true,
  "unanswered_count": 2,
  "questions": [
    {"no": "1", "ur": "CR-1-UR-001", "point": "…", "a": "…", "b": "…", "answer": "未回答", "answered": false}
  ]
}
```

**`list` の終了コード:** 0＝未回答なし（「要確認」の行が無い場合を含む）／1＝未回答あり／2＝使用法の誤り・ファイルが無い・§3 や列が無い。

**`answer` の処理:**

1. `list` と同じ方法で表を読む。`#` の列が `--no` と一致する行を探す。無ければ終了コード 2。
2. その行の `回答` のセルを、`--text` または標準入力の内容（以下「回答の文」）で置き換える。どちらの経路でも同じ処理をする: 前後の空白・改行を除き、文中の `|` は `\|` に、改行（CR・LF）は空白に置き換える。結果が空なら終了コード 2。
3. 他の行・他のセル・表の外は変えない。
4. stdout に `{"ok": true, "no": "N", "answer": "…"}` を出す。

**理由:** 表の読み書きは決定的な処理である。LLM が表を手で書き換えると、列のずれや他の行の書き換えが起きうる。

### 3.4. `test_ana_questions.py`（新規）

| # | 入力 | 期待 |
|---|---|---|
| 1 | 「要確認」の行が無い（全て `解釈A採用`） | `list` 終了コード 0、`questions` 空 |
| 2 | 「要確認」で `未回答` が2行 | 終了コード 1、`unanswered_count` 2 |
| 3 | 「要確認」で回答済みが1行、未回答が1行 | 終了コード 1、`unanswered_count` 1、`questions` は2件 |
| 4 | 見本の行（`{曖昧な記述}`）だけ | 終了コード 0、`questions` 空 |
| 5 | `回答` の列が無い表 | 終了コード 2 |
| 6 | §3 が無い | 終了コード 2 |
| 7 | `answer --no 1 --text 解釈A` | 該当のセルだけが変わる。再度 `list` すると `answered: true` |
| 8 | `answer` の `--text` に縦線（U+007C）と改行 | 縦線はバックスラッシュつきに、改行は空白に置き換わり、表の列数が変わらない |
| 8b | `answer --text-stdin` に複数行（末尾の改行つき）と縦線 | テストケース8 と同じ結果になる |
| 9 | `answer --no 99` | 終了コード 2、ファイルは変わらない |
| 10 | `answer --text-stdin` に `$` とバッククォートと二重引用符を含む文章 | 文章がそのまま書かれる |
| 11 | `--text` と `--text-stdin` を両方、またはどちらも指定しない | 終了コード 2 |

### 3.5. `procedures/check-open-items.md`（新規）

フロントマターなし。`# 見出し` と blockquote でスコープを書く（他のプロシージャと同じ書式）。

```markdown
# Check Open Items

> xddp-common の共通プロシージャ。呼び出し元スキルから apply される。

## Check Open Items

CRS の未決・要検討の項目と「5. 未決事項」の行を数え、人に示す文を作る。

**Input:**
- `CRS_FILE`: CRS のパス
- `ON_ERROR`: `stop` または `continue`（スクリプトが無い・終了コード 2 のときの扱い）

**Output:** `OPEN_COUNT`（数）, `OPEN_ITEMS_NOTE`（人に示す文。`OPEN_COUNT` が 0 なら空文字列）,
  `OPEN_IDS`（`items` の `id` と `section5` の `no` を CRS に出てくる順にカンマ区切りでつないだ文字列。`OPEN_COUNT` が 0 なら空文字列）

**Process:**
1. `CRS_FILE` が無い: `ON_ERROR` が `stop` なら「変更要求仕様書が見つかりません: {CRS_FILE}」と示して停止する。
   `continue` なら `OPEN_COUNT` = 0, `OPEN_ITEMS_NOTE` = 空文字列, `OPEN_IDS` = 空文字列を返して終了する。
2. Run via Bash:
   `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_open_items.py list --crs-file {CRS_FILE}`
3. 終了コードで分岐する。
   - `0`: `OPEN_COUNT` = 0, `OPEN_ITEMS_NOTE` = 空文字列, `OPEN_IDS` = 空文字列。
   - `1`: stdout の JSON から `OPEN_COUNT` = `open_count`、`OPEN_IDS` を Output の定義どおりに作る。`OPEN_ITEMS_NOTE` を次の形で作る。
     ```
     ⚠️ 変更要求仕様書に未決の項目が {OPEN_COUNT} 件あります（決めるのは人です）:
     {items の各件: - {id}（{status}）{title}：{kenen。空なら省く}}
     {section5 の各件: - 未決事項 {no}：{title} — {content}}
     ```
     `status` が選択肢の並びのままの項目（`class` が `unfilled`）は、`（ステータス未記入）` と書く。
   - `2`・スクリプトが無い・その他: stderr を人に示す。`ON_ERROR` が `stop` なら停止する。
     `continue` なら `OPEN_COUNT` = 0, `OPEN_IDS` = 空文字列, `OPEN_ITEMS_NOTE` =
     `⚠️ 未決の項目を確認できませんでした（crs_open_items.py の実行に失敗）。` として続ける。
4. Return `OPEN_COUNT`, `OPEN_ITEMS_NOTE`, `OPEN_IDS`.
```

### 3.6. `xddp-common/SKILL.md`「## Procedures Index」

**変更後（1行を足す。位置は `human-review-gate.md` の行の後）:**

```
- `check-open-items.md` — Check Open Items: CRS の未決・要検討の項目の列挙と案内文の作成
```

### 3.7. ANA テンプレート「## 3. 曖昧性・不明点の抽出」

**変更前:**

```markdown
| # | 該当UR | 曖昧な点 | 想定される解釈A | 想定される解釈B | 確認要否 |
|---|--------|----------|----------------|----------------|----------|
| 1 | {CR番号}-UR-00x | {曖昧な記述} | {解釈A} | {解釈B} | 要確認／解釈A採用 |
```

**変更後:**

```markdown
> 「確認要否」が `要確認` の行は、工程2 が人に尋ねて「回答」に書く。答えが無い間は `未回答`。
> `解釈A採用` の行は、採用した根拠を「曖昧な点」に書き、「回答」は `—` とする。

| # | 該当UR | 曖昧な点 | 想定される解釈A | 想定される解釈B | 確認要否 | 回答 |
|---|--------|----------|----------------|----------------|----------|------|
| 1 | {CR番号}-UR-00x | {曖昧な記述} | {解釈A} | {解釈B} | 要確認／解釈A採用 | 未回答／— |
```

### 3.8. `xddp-analyst-agent.md`

**足す内容:**

- 「### Analysis Method」手順5 に次を足す。
  - 「確認要否」は `要確認` か `解釈A採用` のどちらかを書く。
  - `要確認` の行の「回答」は `未回答` と書く。自分で答えを書かない。
  - `解釈A採用` とするのは、要求書・既存知識に根拠がある場合だけ。根拠を「曖昧な点」に書き、「回答」は `—` とする。根拠が無ければ `要確認` にする。
- 「### Optional Input for Fix Mode」に次を足す。
  - §3 の「回答」の列の値を変えない。行を消すときは、「回答」が `未回答`・`—` 以外の行（人が答えた行）を消さない。

**理由:** 要否を AI が「確認不要」と断定する経路を、根拠のある場合に限る。人の答えを修正モードが消すのを防ぐ。

### 3.9. `xddp-02-analysis/SKILL.md`

**(a) 新しい手順「## Step B1.5: Confirm Ambiguities」を足す。位置は「## Step B: Review Loop」の後、「## Step B2: Human Review Gate」の前。**

```markdown
## Step B1.5: Confirm Ambiguities

ANA §3 の「要確認」の行を人に尋ね、答えを ANA に書く。

1. Run via Bash:
   `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-02-analysis/scripts/ana_questions.py list --ana-file {CR_PATH}/02_analysis/ANA-{CR}.md`
   - 終了コード `0`: この手順を終える。
   - 終了コード `2`・スクリプトが無い: stderr を示して停止する。
   - 終了コード `1`: stdout の JSON の `questions` のうち `answered` が `false` の行を `OPEN_QUESTIONS` とする。
2. `OPEN_QUESTIONS` を次の表で人に示し、答えを求める:
   > 要求分析で、確認が必要な点が {件数} 件あります。番号ごとに答えてください。
   > 答え方: `A`（解釈A）／`B`（解釈B）／自由な文章／`後で`（今は答えない）
   >
   > | # | 該当UR | 曖昧な点 | 解釈A | 解釈B |
   > |---|---|---|---|---|
   > {OPEN_QUESTIONS の各行}
3. Wait for the user's answers.
4. 答えのあった行ごとに Run via Bash（`後で`・答えの無い行は実行しない）。回答は標準入力で渡す（引用符で囲んだ引数にしない）:
   ```
   PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-02-analysis/scripts/ana_questions.py answer --ana-file {CR_PATH}/02_analysis/ANA-{CR}.md --no {#} --text-stdin <<'XDDP_ANSWER_EOF'
   {回答}
   XDDP_ANSWER_EOF
   ```
   `{回答}` は、`A` なら `解釈A`、`B` なら `解釈B`、自由な文章ならその文章をそのまま渡す（言い換えない）。
   文章に `XDDP_ANSWER_EOF` だけの行が含まれる場合は、その行を除いて渡し、除いたことを人に伝える。
5. 残った未回答の件数を Let `UNANSWERED_COUNT` とする。1 以上なら人に伝える:
   > 未回答の {UNANSWERED_COUNT} 件は、変更要求仕様書で「❓ 未決」になり、「5. 未決事項」に1行ずつ載ります。
   > 後で答えるときは、次の3つを行ってください（`/xddp-revise {CR} req` で AI に頼むこともできます）:
   > 1. 要求分析メモ（ANA）の「3. 曖昧性・不明点の抽出」の該当の行の「回答」に答えを書く
   > 2. 変更要求仕様書の該当の項目を答えのとおりに直し、ステータスを「確定」にする
   > 3. 変更要求仕様書の「5. 未決事項」から該当の行を消し、「7. 変更履歴」に決めた内容を書く
```

**(b) quick の経路（「## Step A-profile: CR_PROFILE Branch」）:** 手順3（ANA の生成の完了を確かめる）の後、手順4（Glossary Paths の解決）の前に、次を足す。

```
  3b. 「## Step B1.5: Confirm Ambiguities」の手順をそのまま実行する
      （答えを CRS の生成に使うため、仕様エージェントを呼ぶ前に行う）。
```

**(c) 「## Step D: Report in Japanese」と quick の手順13 の報告:** `UNANSWERED_COUNT` が 1 以上なら、件数を1行添える。

**理由:** full では AI レビューで §3 が直った後に尋ねる。quick では CRS を同じ実行で作るので、作る前に尋ねる。答えの書き込みは人レビューゲートのスナップショット（ゲートの中で取る）より前なので、`CHANGED` の判定に影響しない。

### 3.10. `reviewer-checklists/ANA.md`

**変更前（「## Downstream Readiness: ANA → CRS」項目3）:**

```
3. 曖昧点・未解決事項がすべて解消されており、CRS 著者が選択肢を選ぶ必要がないか
```

**変更後:**

```
3. 曖昧点が §3 に漏れなく挙がり、各行が「解釈A採用（根拠つき）」「要確認（回答あり）」「要確認（未回答）」の
   いずれかになっていて、CRS 著者が自分で選択肢を選ぶ必要がないか。「回答」が `未回答` であること自体は
   指摘しない（人が答えるまで未決として CRS に引き継ぐ）。`解釈A採用` に根拠が書かれていない行は指摘する
```

### 3.11. `xddp-spec-writer-agent.md`

**(a) 「### MODE=create」手順8 を置き換える。**

**変更前:**

```
8. Section 5 (未決事項): carry over open questions from ANA.
```

**変更後:**

```
8. ANA §3（曖昧性・不明点の抽出）の各行を次のとおり扱う:
   - 「回答」に人の答えがある行（`未回答`・`—` 以外）: 答えのとおりに該当の UR・SR・SP を書く。
     答えを言い換えて意味を変えない。Section 5 には書かない。
   - 「確認要否」が `解釈A採用` の行: 解釈A で該当の項目を書く。Section 5 には書かない。
   - 「回答」が `未回答` の行: 該当の SP（SP を特定できなければ SR、それも無ければ UR）のステータスを
     `❓ 未決` にし、「懸念・検討事項」に曖昧な点と解釈A・解釈B を書く。After（新規開発モードでは「仕様」）
     には、どちらの解釈にも依らない範囲だけを書く。Section 5 に1行足す
     （項目＝曖昧な点の要約、内容＝解釈A・解釈B と該当の ID）。
   上の規則で `❓ 未決` にした項目以外のステータスは、懸念・未決が無ければ `確定` と書く。
   ANA のそれ以外の未決（§5「要求の実現可能性評価」の要検討等）は、今までどおり Section 5 に引き継ぐ。
```

**(b) 「### Inputs」の `MODE` の説明に `fix` を足し、新しい節「### MODE=fix」を足す。**

今、工程2（quick）・工程3 のレビューループは仕様エージェントを `MODE: fix` と `REVIEW_FILE` で呼んでいる（`xddp-03-req/SKILL.md`「## Step B: Review Loop」の `FIXER_PARAMS`、`xddp-02-analysis/SKILL.md`「## Step A-profile: CR_PROFILE Branch」手順8）。しかしエージェントの定義に `fix` の節は無い（MODE は create／update／update-design の3つ）。この食い違いをこのプランで直す。

`MODE` の説明の末尾に足す: `` , or `fix` (apply the AI review findings in `REVIEW_FILE`) ``

入力を次のとおり直す・足す:

- `CRS_FILE` の説明の「read if MODE=update or MODE=update-design」を「read if MODE=update, MODE=update-design or MODE=fix」にする。
- `` - `REVIEW_FILE` (MODE=fix のみ): AI レビュー結果のファイル `` を足す。
- 今の `ANA_FILE` の説明を `` - `ANA_FILE` (MODE=create では必須、MODE=fix では任意): `{CR_NUMBER}/02_analysis/ANA-{CR_NUMBER}.md`（要求分析メモ）。MODE=fix では、ANA §3 の回答と CRS の対応についての指摘を直すときに読む `` にする（MODE=update・MODE=update-design の呼び出し元は `ANA_FILE` を渡していないので、それらのモードには足さない）。

呼び出し元の `FIXER_PARAMS` に `ANA_FILE: {CR_PATH}/02_analysis/ANA-{CR}.md` を足す（`xddp-03-req/SKILL.md`「## Step B: Review Loop」、`xddp-02-analysis/SKILL.md`「## Step A-profile: CR_PROFILE Branch」手順8。どちらも変更対象ファイルの表にある）。

新しい節（「### MODE=update-design」の後）:

```
### MODE=fix
1. Read `CRS_FILE` and `REVIEW_FILE`. If `ANA_FILE` is provided and a finding concerns the correspondence between ANA §3 and the CRS, also read `ANA_FILE`.
2. For each 🔴/🟡 finding whose 対応状況 is `⬜ 未対応`, apply the minimal targeted edit that resolves it.
   Maintain document structure, ID numbering and TM consistency. Do not rewrite unaffected sections.
3. Do not add new UR/SR/SP unless a finding explicitly requires it.
4. Apply "### Status Rules".
5. Increment version by 0.1, add 変更履歴 entry using `AUTHOR_NOTE`（MODE=update・MODE=update-design と同じ）.
```

**(c) 新しい節「### Status Rules」を足す（全モード共通。位置は「### MODE=create」の前）。**

```
### Status Rules (all modes)
- ステータスが `❓ 未決`・`🔍 要検討` の項目を、人の答えなしに `確定` へ変えない。人の答えとは、
  ANA §3 の「回答」、`DESIGN_FEEDBACK` 等の入力に明記された人の決定、REVIEW_FILE の中の人の指示を指す。
  AI レビューの指摘が未決の解消を求めていても、内容を推測で埋めない（その指摘は未対応のまま残してよい）。
- 「5. 未決事項」の行を消すのは、その行の内容が上の意味で人に決められ、該当の項目に反映したときだけ。
  消したときは「7. 変更履歴」に決めた内容を書く。
- 未決事項が1件も無いときは、表の見本の行を消して表を空にし、表の直後に `（なし）` と書く。
```

**理由:** 未回答を「未決のステータス」という機械で読める形にする。3.1 のスクリプトがこれを数える。全モードに効く規則を1か所に置き、モードごとの書き漏れを防ぐ。

### 3.12. `reviewer-checklists/CRS.md`

**「## Primary Checklist」に項目9 を足す。**

```
9. REFERENCE_FILES に ANA が含まれる場合: ANA §3 の各行と CRS の対応を確かめる。
   - 「回答」に人の答えがある行: 該当の項目がその答えのとおりに書かれているか
   - 「回答」が `未回答` の行: 該当の項目が `❓ 未決` で、「5. 未決事項」に行があるか。
     該当の項目が `確定` の場合は、「7. 変更履歴」に人が決めた記録があれば指摘しない。
     記録が無く、解釈の一方が断りなく採用されていれば重大
```

**「## Downstream Readiness」の3つの節の前に、共通の注記を足す。**

```
> Downstream Readiness の評価では、ステータスが `❓ 未決`・`🔍 要検討` の項目や「5. 未決事項」の行が
> あること自体を ❌ の理由にしない（未決は人が決めるもので、一覧は人レビューゲートと工程7 の開始時に
> 人に示される）。未決の項目の「懸念・検討事項」に解釈の候補が書かれていない場合だけ指摘する。
```

**理由:** 未決を理由に ❌ が付くと、レビュアーの規則で 🔴 に格上げされ、修正ループで AI が未決を推測で埋める方向に働く。

### 3.13. CRS テンプレート「## 5. 未決事項」

**変更後（表の前に注記を足す。表は変えない）:**

```markdown
> 決まっていないことを1行ずつ書く。決まったら、内容を該当の UR・SR・SP に書き、この表から行を消す
> （決めた経緯は「7. 変更履歴」に書く）。この表に行がある間は、未決の件数に数える。
```

**理由:** 表に「解決済み」の列を足す案もあるが、`crs_model.py` の `pending`（4列）と Excel の往復に影響する。行を消す規則なら、パーサと Excel を変えずに済む。

### 3.14. `xddp-03-req/SKILL.md`・`xddp-05-arch/SKILL.md`・`xddp-06-design/SKILL.md`

3つとも、「## Step B2: Human Review Gate」の `INTRO_NOTE` を作る前に次を足す。

```
Read `~/.claude/skills/xddp-common/procedures/check-open-items.md`, apply "## Check Open Items" with:
  CRS_FILE: {CR_PATH}/03_change-requirements/CRS-{CR}.md
  ON_ERROR: continue
→ let `OPEN_COUNT`, `OPEN_ITEMS_NOTE`, `OPEN_IDS`.
```

`INTRO_NOTE` の作り方をそれぞれ次のとおり直す。

| スキル | 今 | 変更後 |
|---|---|---|
| 03-req | `INTRO_NOTE` を渡していない | `OPEN_ITEMS_NOTE` が空でなければ `INTRO_NOTE` として渡す |
| 05-arch | `REPO_WARNINGS_MAP` が空なら `INTRO_NOTE` を省く | SP-ID 照合の警告と `OPEN_ITEMS_NOTE` のうち、空でないものをつなぐ。両方空なら省く |
| 06-design | `SCALE_WARNING`・`MISSING_SP_NOTE`・`COCHANGE_NOTE`・`REGRESSION_NOTE` をつなぐ | つなぐ対象に `OPEN_ITEMS_NOTE` を足す |

止めない（一覧を示すだけ）。03-req の quick の経路（工程2 に統合）は人レビューゲートを通らないので、対象外。

### 3.15. `xddp-07-code/SKILL.md`

**新しい手順「## Step -2: Open Items Gate」を足す。位置は「## Step -1: VCS Branch Setup」の前（作業ブランチを作る前）。**

```markdown
## Step -2: Open Items Gate

Read `~/.claude/skills/xddp-common/procedures/check-open-items.md`, apply "## Check Open Items" with:
  CRS_FILE: {CR_PATH}/03_change-requirements/CRS-{CR}.md
  ON_ERROR: stop
→ let `OPEN_COUNT`, `OPEN_ITEMS_NOTE`, `OPEN_IDS`.

If `OPEN_COUNT` = 0: 次の手順へ進む。

Else: Tell the user and wait for the answer:
> {OPEN_ITEMS_NOTE}
>
> 未決のまま実装すると、未決の部分を AI が推測で実装する可能性があります。どちらにしますか。
> 1. 未決を解消してから再実行する（変更要求仕様書を直す。設計に及ぶなら `/xddp-06-design {CR}` も再実行する）
> 2. このまま実装する

- `1`: Stop（progress.md は変えない）。
- `2`: Run via Bash:
  `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_progress.py history-add --cr-path {CR_PATH} --step 7 --text "📝 工程7: 未決 {OPEN_COUNT} 件のまま実装を開始（{TODAY}。対象: {OPEN_IDS}）"`
  次の手順へ進む。

`/xddp-07-code` を再実行したときも、この手順は毎回行う（未決の状態は再実行の間に変わりうるため）。
`2` を選ぶたびに1行を足す（日付と対象が入るので、行が重なっても経緯として読める）。
```

**理由:** 進めるかを AI が決めない。記録には `history-add` を使う。`note-add` の `⚠️ 工程7:` の行は、工程7 を `✅ 完了` にしたときに `xddp_progress.py` の `cmd_update` が消すため、記録として残らない。`history-add` は「備考・メモ」に行を足すだけで、完了のときに消さない。検査の対象は CRS 全体とする（CHD は CRS の全 SP を扱うため、SP を絞る引数は持たない）。

### 3.16. `xddp-status/SKILL.md`

**「## 3. Check for unresolved review warnings」の後に足す。**

```markdown
## 3.5. Check open items in CRS

手順1 で読んだ progress.md ごとに、その CR を `{CR番号}`、CR フォルダを `{WORKSPACE_ROOT}/{XDDP_DIR}/{CR番号}` とする。
progress.md に `## CR 中止` または `## CR クローズ` の節がある CR は飛ばす。
`{WORKSPACE_ROOT}/{XDDP_DIR}/{CR番号}/03_change-requirements/CRS-{CR番号}.md` がある CR ごとに:
Read `~/.claude/skills/xddp-common/procedures/check-open-items.md`, apply "## Check Open Items" with:
  CRS_FILE: {WORKSPACE_ROOT}/{XDDP_DIR}/{CR番号}/03_change-requirements/CRS-{CR番号}.md
  ON_ERROR: continue
→ let `OPEN_COUNT`, `OPEN_ITEMS_NOTE`, `OPEN_IDS`.
`OPEN_COUNT` が 1 以上なら表示する:
> ❓ {CR番号} 未決の項目: {OPEN_COUNT} 件（{OPEN_IDS}）
> SP の一覧は `/xddp-crs-view {CR番号} --format tree --status "🔍 要検討,❓ 未決"` で見られます（UR・SR と「5. 未決事項」は CRS 本文で確かめてください）。
```

見出しの番号は、既存の番号（`## 4.` 以降）を振り直さずに `3.5` とする。

### 3.17. `README.md`

- 「### 決定的処理スクリプト」の表に2行を足す。
  - `xddp-common/scripts/crs_open_items.py` — 役割: CRS の未決・要検討の項目と未決事項の行の列挙。呼び出し元: `procedures/check-open-items.md`（工程3・5・6 の人レビューゲート、工程7 の開始時、`/xddp-status`）
  - `xddp-02-analysis/scripts/ana_questions.py` — 役割: ANA §3 の「要確認」の行の列挙と回答の書き込み。呼び出し元: `/xddp-02-analysis` Step B1.5
- 「### フェーズ一覧」の `/xddp-02-analysis` の説明に「曖昧な点を人に尋ねて回答を記録する」を、`/xddp-07-code` の説明に「未決の項目があれば開始前に人に尋ねる」を足す。

---

## 4. 影響範囲

- **影響するスキル・コマンド:** `/xddp-02-analysis`・`/xddp-03-req`・`/xddp-05-arch`・`/xddp-06-design`・`/xddp-07-code`・`/xddp-status`。エージェントは `xddp-analyst-agent`・`xddp-spec-writer-agent`・`xddp-reviewer`（チェックリスト経由）。
- **影響する工程:** 工程2（人への質問が増える）、工程3・5・6（人レビューゲートの表示が増える）、工程7（未決があるときだけ質問が増える）。
- **未決が無い CR:** 工程2 の質問（「要確認」の行があるとき）以外は、動きが変わらない。
- **`/xddp-review`・`/xddp-revise`:** 変えない。`/xddp-revise` はスキル自身が成果物を直接編集し、分析・仕様エージェントを呼ばない（`xddp-revise/SKILL.md`「## 3. Apply revisions」）。そのため 3.8・3.11 の規則は `/xddp-revise` には効かない。`/xddp-revise` は人の指示を反映する経路なので、人が未決を解消する手段として使える（3.9 (a) 手順5 の案内）。
- **`/xddp-02-analysis` の再実行:** Step A が ANA を作り直すので、前の実行で人が書いた「回答」は残らない。Step B1.5 で改めて尋ねる（6. の判断7）。
- **quick プロファイル:** 工程3 は工程2 に統合されて人レビューゲートを通らず、工程5 も Step B2 の前で止まる。CRS の未決の一覧が人レビューゲートで最初に示されるのは工程6 になる（工程2 の Step B1.5 で未回答の件数は示す）。
- **仕様エージェントの `MODE: fix`:** 今は呼び出し元が `MODE: fix` を渡しているのに、エージェントに節が無い。3.11 (b) で節を足し、AI レビューの指摘の直し方を明確にする。工程2（quick）・工程3 のレビューループの `FIXER_PARAMS` に `ANA_FILE` が増える。
- **Excel の往復:** CRS の表・項目を変えないので影響しない。
- **スモークのシード:** `test-fixtures/scratch-workspace-min/seeds/` の ANA は §3 に `回答` の列を持たない。工程2 のシード（`phase02-single`・`phase02-single-quick`）は ANA を新しく作るので影響しない。工程3 以降のシードの ANA を仕様エージェントが読む場合、列が無い行は「未回答でも回答済みでもない」ので、3.11 の規則では今までどおりの扱いになる。シードの CRS に `❓ 未決`・`🔍 要検討`・§5 の実際の行があると、工程7 のスモーク（`phase07-single`）が質問で止まる。実装のときにシードの CRS を `crs_open_items.py` で確かめ、未決があればシードを直す。
- **スモークのゴールデン:** 見出しの集合を見る。ANA・CRS の見出しは変えない。
- **後方互換性:** 考慮しない。`回答` の列が無い ANA に `ana_questions.py` を実行すると終了コード 2 になる（工程2 を再実行して ANA を作り直す）。

---

## 5. 確認項目

- [x] `make test` が緑（refcheck 検査G が `check-open-items.md` と索引の整合を通す。新しい unittest 2本が通る）
- [x] 仕様エージェントの `MODE: fix` の節と、呼び出し元（工程2 quick・工程3）の `FIXER_PARAMS` の入力名が一致している
- [x] 工程7 の記録（`📝 工程7:` の行）が、工程7 を完了にした後も progress.md に残る
- [x] `crs_open_items.py`・`ana_questions.py` の `--help` と docstring に、使い方・出力・終了コードがある
- [ ] 3.14 の3スキルで、`OPEN_ITEMS_NOTE` が空のとき、人レビューゲートの表示が今と同じ
- [ ] 05-arch で、SP-ID 照合の警告と未決の一覧の両方があるとき、両方が表示される
- [ ] 工程7 で、未決のある CRS に対して質問が出て、`1` で止まり、`2` で `progress.md` に記録が残る
- [ ] 工程2（full・quick）で、「要確認」の行が無い ANA では質問が出ない
- [ ] 工程2 で `後で` と答えた行が `未回答` のまま残り、CRS の該当の項目が `❓ 未決` になる
- [x] 実行時ファイル（skills・agents）に、プランへの参照・変更の経緯・行番号での参照が無い（refcheck 検査F）
- [x] スモークのシードの CRS に未決が無いこと（あれば直す）
- [x] `README.md` の「決定的処理スクリプト」「フェーズ一覧」が更新済み
- [x] 特定ドメインへの偏りが無い（今回足す文言に、ドメイン固有の語は無い）
- [ ] 挙動の変更なので、`make smoke-full PHASE=02`・`PHASE=03`・`PHASE=07` の対象（実行は依頼者が行う）

---

## 6. 人に確認したい判断

| # | 判断 | この案 | 別の案 |
|---|---|---|---|
| 1 | `🔍 要検討` を工程7 で尋ねる対象に含めるか | 含める | `❓ 未決` と §5 の行だけにする |
| 2 | CRS §5 の解決した行の扱い | 行を消す（3.13） | 表に「状態」の列を足す（パーサと Excel の変更が要る） |
| 3 | 工程7 の検査の位置 | 作業ブランチを作る前 | コーディングの直前 |
| 4 | 質問のしかた | 一覧を示して、まとめて答えてもらう | 1件ずつ尋ねる |
| 5 | 工程8・9・10 の入口でも検査するか | しない | `/xddp-09-test` の開始時にも一覧を出す |
| 6 | 工程7 を再実行したときの質問 | 毎回尋ね、`2` のたびに記録を足す | 前回の記録と対象が同じなら尋ねない |
| 7 | `/xddp-02-analysis` を再実行したときの回答 | ANA を作り直すので回答は消え、Step B1.5 で尋ね直す | 作り直す前の ANA から回答を引き継ぐ（同じ曖昧な点の判定が要り、意味の判断を含む） |

---

## 7. レビュー

AIレビュー結果: [plans/review/PLAN-20261114-open-items-gate-review.md](review/PLAN-20261114-open-items-gate-review.md)

---

## 8. 承認

| 項目 | 内容 |
|---|---|
| 承認者 | tsuna44 |
| 承認日 | 2026-11-29 |
| 備考 | 2026-11-29 実装。make test 緑。smoke-full（PHASE=02・03・07）と、挙動を確かめる確認項目（工程2・7 の質問、ゲートの表示）は未実施（依頼者が行う） |
