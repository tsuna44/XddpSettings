# PLAN-20270102-feedback-after-approval

作成日: 2027-01-02  
ステータス: **実装完了**

---

## 1. 背景・目的

`/xddp-feedback {CR} code` の承認の後の流れを、初めて最後まで動かした（Haiku、`~/xddp-eval/views-20261225/` のログ `fbk5-4`・`fbk5-5`）。CHD とレビューの反映は正しかったが、その後に3つの問題が見つかった。

| # | 問題 | 確かめたこと |
|---|---|---|
| 1 | 最後の報告で `feedback_approval.py final` が呼ばれない。直した確認項目の番号、SP と矛盾する項目の一覧、直し方の案内が報告に出ない | 呼び出しは0回。手で実行すると正しく出る。指示は Step 8 の箇条書きの中にある（`xddp-feedback/SKILL.md` 537〜540行目）。画面を出す `screen` は、節の始めに順番付きで書いてあり、動作の試験の2回とも守られた（ログ `fbk3-2`・`fbk5-2`） |
| 2 | TM（トレーサビリティマトリクス）の「2. SP間修正ファイル衝突チェック」に、同じファイルの行が重なる | 下の「TM で分かったこと」 |
| 3 | CRS に足す項目の一覧（Step 3）を示さず、承認の答えの「このままでよい」を了承とみなして、CRS の2つの SP に書き足した | 答え方があいまいだったことも一因。手順には、承認の答えが了承を兼ねないとは書いていない（434〜439行目） |

**TM で分かったこと:**

- AI は、TM を全部作り直す手順（Step 5）の代わりに、一部の SP の行だけを直す `crs_rewritten_refs.py tm-sync` を使った。
- `tm-sync` は、ファイル名だけで行を探し、まとめる（859〜900行目）。工程6 が書いた TM の行は ``device-svc: `src/alert_event.py` `` の形なので見つからず、別の行を足した。元の TM の写しで実行すると再現した。
- 足した行は、中身も誤っていた。device-svc と notify-svc の別々のファイル `src/alert_event.py` を1つとみなし、SP 5件が同じファイルを直すと書いた。`crs_added_refs.py tm-add`（509〜550行目）も同じ作りである。
- **Step 5 の手順は、書いてあるとおりに行うと TM を壊す。**
  - 読む CHD は `AFFECTED_REPOS` の分だけだが、`code` ではこれを変更のあった repo に絞っている（105行目）。ほかの repo の行が消える。`design` でも repo を指定すると同じ（48行目）。
  - テストケース列を `-` にする（`xddp-06-design/SKILL.md`「## Step C'」）。工程10 の後に実行すると、TC の番号が消える。

2つ目は、手順の文を読んで確かめた。実際に消えた例はまだ無い。

**目的:** 承認の後に、人が見るべきもの（CRS に足す項目の一覧・確認項目の報告）を必ず出す。TM を、ほかの repo の行と TC を残したまま、正しく作り直す。

**範囲の決定:** 1 と 3 は、AI が指示を守ることに頼らず、Claude Code のフックで歯止めをかける（2027-01-02、人の決定。「1,3はAIに頼らない形式で」）。フックは仕組みを増やすが、残す（2027-01-02、人の決定）。

**フックについて確かめたこと**（2027-01-02。Claude Code 2.1.358、Haiku、`claude -p` での試作）:

| フックを書く場所 | 本体の操作 | サブエージェントの中の操作 | 同じプロセスでの2回目の返事 | 別のプロセスで再開した会話 |
|---|---|---|---|---|
| スキルの定義 | 効く | 効かない（サブエージェントの**起動**は止められる） | 効く | 効かない |
| エージェントの定義 | - | 効かなかった（プロジェクトのエージェントで1回。理由は分からない） | - | - |
| `settings.json` | 効く | 効く | 効く | 効く |

- スキルの定義のフックで、コマンドの出力を読む（`PostToolUse`）、操作の前に止める（`PreToolUse`）、返答を終えさせない（`Stop`）、人の返事を知る（`UserPromptSubmit`）が動いた。
- 止め方を `ask`（人に許可を尋ねる）にすると、人のいない `claude -p` では拒否になった。VS Code で許可の画面が出るかは、確かめていない。
- 公式の説明（https://code.claude.com/docs/en/hooks 、2027-01-02 に確認）で分かったこと。動かしては確かめていない:
  - 失敗したコマンドでは `PostToolUse` でなく `PostToolUseFailure` が動く。コマンドの出力は `error` の文字列に入り、1行目は `Exit code N` になる
  - `UserPromptSubmit` は、人の返事のほか、裏で動くサブエージェントの報告・別のセッションからの連絡・予定した実行でも動く。見分ける項目は書かれていない
  - `Stop` が受け取る `last_assistant_message` は「最後の返答」。途中の（ツールを呼ぶ前の）文を含むかは書かれていない

**範囲に入れないもの:**
- `/xddp-06-design` の TM の作成（Step C'）をスクリプトにすること。まだ TM が無いときの作成は、今のまま AI が行う
- CRS の3.1 の表に行を足す・消すこと（今の手順と同じく、ある行の列だけを直す）
- CRS から消えた SP の TM の行（`crs_dropped_refs.py` が受け持つ）

---

## 2. 変更対象ファイル

| ファイル | 変更種別 | 概要 |
|---|---|---|
| `ClaudeCode/.claude/skills/xddp-common/scripts/md_tables.py` | 修正 | TM の「2.」の行を、repo とファイルの組ごとに直す関数を足す |
| `ClaudeCode/.claude/skills/xddp-common/scripts/crs_rewritten_refs.py` | 修正 | `tm-sync` が上の関数を使う。`--all` を足す |
| `ClaudeCode/.claude/skills/xddp-common/scripts/crs_added_refs.py` | 修正 | `tm-add` が上の関数を使う |
| `ClaudeCode/.claude/skills/xddp-common/scripts/tests/`（`test_md_tables.py`・`test_crs_rewritten_refs.py`・`test_crs_added_refs.py`） | 修正 | 上の unittest |
| `ClaudeCode/.claude/skills/xddp-feedback/scripts/feedback_approval.py` と `tests/test_feedback_approval.py` | 修正 | `approve` が確認項目の報告も出す。CRS に足す項目の一覧を作る `items` を足す |
| `ClaudeCode/.claude/skills/xddp-feedback/scripts/feedback_guard.py` と `tests/test_feedback_guard.py` | 追加 | フックの本体（3.5） |
| `ClaudeCode/.claude/skills/xddp-feedback/SKILL.md` | 修正 | フロントマターの `hooks:`、Step 1-code-e・2・3・5・6・8 |
| `ClaudeCode/.claude/skills/xddp-06-design/SKILL.md`・`templates/06_tm-template.md` | 修正 | TM の「2.」の単位と書き方 |
| `ClaudeCode/.claude/skills/xddp-templates/xddp.skill-template.md` | 修正 | 無くなる複製（Step 5 の Step C'）を例に挙げた文を外す |
| `README.md` | 修正 | スクリプトの表（`crs_rewritten_refs.py`・`feedback_approval.py`・`feedback_guard.py`・`md_tables.py`）、成果物の表（`work/feedback-code/`） |
| `CLAUDE.md` | 修正 | 「スキル配下のファイル」に、スキルのフックの置き場所と決まりを1行足す。中間ファイルの置き場所に `feedback-items*` を足す |
| `docs/adr/ADR-0061-feedback-undesigned-files.md`・`docs/adr/ADR-0007-feedback-design-excluded-blocks.md`・索引 `docs/adr/README.md` | 修正 | D21〜D25 を足す。ADR-0007 に、TM の作り直しがスクリプトに替わったことを書く |

---

## 3. 変更内容

### 3.1. 決めること

| 決定 | 内容 | 理由 |
|---|---|---|
| D21 | `/xddp-feedback` の TM の作り直しは、`tm-sync --all` が行う | 表の集計・件数・記号は、答えが1つに決まる処理である。今の文の手順は、ほかの repo の行と TC を消す。「設計」「実装」の決め方は今の Step C' と同じで、変えない |
| D22 | TM の「2.」は、repo とファイルの組を1つの単位にする。リポジトリが2つ以上なら `{repo}: {ファイル}` と書く | 違う repo の同じ名前のファイルは別のファイルで、衝突しない |
| D23 | CHD の案の承認は、CRS へ足す了承を兼ねない。Step 3 の一覧は必ず示して尋ねる | 承認の画面には CRS へ足す項目の一覧が無く、人は何が足されるかを見ていない |
| D24 | 3 と 1 の歯止めは、スキルの定義のフックで行う。`settings.json` は変えない | `settings.json` なら全部の場面で効くが、利用者の設定を書き換え、関係の無い作業でも毎回動く。CRS を書くエージェントの起動を止めれば、スキルのフックでも足りる |
| D25 | 確認項目の報告は、承認の後の最初の返答で示す。`approve` が承認の反映と一緒に出す | 途中の質問で止まったのか全部終わったのかを、フックでは見分けられない。最初の返答なら必ず確かめられる。別のコマンドを呼び忘れることも無くなる |

### 3.2. TM の「2.」の行（`md_tables.py`。`tm-sync` と `tm-add` が使う）

- まとめる単位は（リポジトリ, 変更ファイル）。TM の「1.」の「リポジトリ」列から読む。
- 書き方は、`--repos` に cross 以外が2つ以上あれば `{repo}: {ファイル}`、1つなら `{ファイル}`。
- 行を探すときは、repo 名の有無とバッククォートの有無の違いを、同じものとして扱う。
- 触ったファイルの行は、2つ以上の SP が直す組ごとに1行にそろえる。repo 名の無い行と重なっていれば1つにする。
- 「衝突リスク」「備考」は、同じ組の行の値を残す。組の行が無く、repo 名の無い行だけがあるときは、そのファイルを持つ repo が1つのときだけ引き継ぐ。
- 衝突が無くなったら、行を消す。1行も無くなれば、今と同じく `（なし）` の行を置く。

### 3.3. `crs_rewritten_refs.py tm-sync --all`

```
crs_rewritten_refs.py tm-sync --cr-path C --cr CR --repos r1,r2 --all --today D
```

`--sp-ids` と `--all` は、どちらか1つを必ず付ける。`--all` は次を行う。

1. CRS のすべての SP について、今の `tm-sync` と同じ方法で、TM の「1.」「3.」の行を CHD §4 から作り直す。TC は下の「TC の引き継ぎ」のとおり残す
2. TM の「2.」を、全部のファイルについて 3.2 の形にそろえる
3. CRS の3.1 の表の「設計」を、CHD §4 にその SP の行があれば ✅、無ければ ⬜ にする。「実装」を、TM の「1.」に変更ファイル（`-` 以外）のある SP は ✅、無い SP は ⬜ にする。違う所があるときだけ書き、版を 0.1 上げ、変更履歴に `TM生成に伴い Section 3.1 の設計・実装列を更新` を足す

TM の変更履歴は `CHD §4 に合わせて全体を作り直した（{日付}）` とする（`--sp-ids` のときは今の文のまま）。

**TC の引き継ぎ（`--sp-ids` と `--all` の両方）:** 同じ（repo, 変更ファイル）の行が前にあれば、今と同じくその TC を残す。無ければ（名前を変えた・足したファイル、変更ファイルが無くなった `-` の行）、`-` にせず、その SP の前の行の TC を全部まとめて入れる。テストケース列には、どの行にもその SP の TC を全部入れる決まりだからである（`tm_tests.py` の `sync`）。並びは行の repo を先にし、repo の付いていない TC には、元の行の repo を付ける（行の repo が `-` なら、前の行の並びのまま）。前の行にも TC が無ければ `-`。TSP から消えた TC を除く規則は今と同じ。

書く前に、TM と CRS を今の `tm-sync` と同じ場所に退避する。どちらかを読めない・対象の表や列が無いときは、両方とも書かずに終了コード 1 にする（今の `InputError` と同じ扱い）。

stdout の JSON は、今の `ok`・`changed`・`backup`・`synced` に次を足す。

| キー | 内容 |
|---|---|
| `missing` | TM が無ければ true（何も書かない） |
| `crs_changed` | CRS を書いたか |
| `no_design` | CHD §4 に行の無い SP |
| `conflicts` | 2つ以上の SP が直す組: `[{"repo", "file", "sp_ids"}]` |
| `unfinished_srs` | 「3.」が `⚠️ 未実装` の SR |

`--sp-ids` のときの動きは、TM の「2.」の直し方と、TC の引き継ぎのほかは変えない。

### 3.4. `feedback_approval.py`

**`approve`:** 反映の結果の後に、反映した CHD についての `final` と同じ内容（報告）を出す。途中で失敗したときも、反映が終わった CHD の分を stdout に出してから、終了コード 2 で終える。同じ内容を `work/feedback-code/final.md` に書き、stdout の1行目に `確認項目の報告の全文: {final.md の絶対パス}` を出す。

- **やり直し:** 残りの CHD だけを渡したときは、先に終わった CHD の分も合わせて `final.md` と stdout に出す。同じ回かどうかは、`guard.json` に書いておいた `approval.json` の sha256 が、今のものと同じかで決める。違う・どちらかの値が無い（null）ときは、前の回の分は使わない。
- **古い `approval.json`:** 反映の前に、`approval.json` が渡された CHD の `.pending` より古くないかを見る（`.pending` は回ごとに作り直される）。古い・読めない・その CHD の記録が無いときは、反映は行い、その CHD の報告は作らず、`⚠️ {CHD}: 確認項目の報告を作れませんでした（理由）` を出す（これだけなら終了コードは 0）。
- **必ず書くもの:** 1件でも反映したら、報告を1件も作れなくても、`final.md`・`guard.json` と stdout の1行目を出す。このとき `lines` は ⚠️ の行で、`approval.json` を読めなければ `approval_sha256` は null。出さないと、画面を作れなかった回だけ、CRS を書く前の歯止めがかからない。
- `final` は、出し直すときのために残す。

**`items`（新しいサブコマンド。Step 3 の始め。1回）:**

```
feedback_approval.py items --cr CR --cr-path CR_PATH --file ITEMS_JSON
```

ITEMS_JSON は、AI が Step 2 で抽出した `FEEDBACK_ITEMS`: `[{"kind", "content", "basis", "unstated": bool, "note"}]`（`note` は省略できる。「⚠️ SP と矛盾しないかを確かめられていません」等）。stdout の1行目に `CRS に足す項目の一覧の全文: {feedback-items.md の絶対パス}`、続けて番号付きの一覧、`unstated` があれば「SP に記載なし」の説明、最後に今の Step 3 の尋ねる文を出す。
空の配列なら「CRS に足す項目はありません」と出し、終了コード 0。配列でない・キーが足りないときは 2。

**フックが読む内容:** `approve` と `items` は、次の JSON も書く。フックは、stdout の1行目の場所と同じフォルダから読む（人に見せない合図の行は作らない）。

| 書くもの | 場所 | 内容 |
|---|---|---|
| `approve` | `{CR_PATH}/06_design/{repo}/work/feedback-code/guard.json`（repo ごと） | `{"kind": "report", "cr", "crs": CRS の絶対パス, "approval_sha256", "chds": 反映した CHD, "lines": 報告の行}` |
| `items` | `{CR_PATH}/03_change-requirements/work/feedback-items-guard.json`（`feedback-items.md` と同じ場所） | `{"kind": "items", "cr", "crs", "lines": 一覧の行（空なら []）}` |

### 3.5. フック（`feedback_guard.py`）

`xddp-feedback/SKILL.md` のフロントマターの終わりに、次を足す。

```yaml
hooks:
  PostToolUse:
    - matcher: "Bash"
      hooks:
        - type: command
          command: 'PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-feedback/scripts/feedback_guard.py'
  PostToolUseFailure:
    - matcher: "Bash"
      hooks:
        - type: command
          command: （同じ）
  PreToolUse:
    - matcher: "Edit|Write|Agent"
      hooks:
        - type: command
          command: （同じ）
  Stop:
    - hooks:
        - type: command
          command: （同じ）
  UserPromptSubmit:
    - hooks:
        - type: command
          command: （同じ）
```

どのフックかは、入力の `hook_event_name` で見分ける。

| フック | すること |
|---|---|
| `PostToolUse`・`PostToolUseFailure` | 出力（`tool_response.stdout` か `error`）に、3.4 の「…の全文: 」の行があれば、同じフォルダの JSON を会話ごとの状態に読み込む。`approve` なら「CRS を書く前に、一覧への返事が要る」状態にする。`items` で一覧が空なら、その状態を解く |
| `PreToolUse` | 返事がまだのとき、その CR の `CRS-{CR}.md` の編集と `xddp-spec-writer-agent` の起動を `ask` にする。人に「CRS に足す項目の一覧への返事がまだありません」と示し、許すかを人が決める |
| `Stop` | 報告の行と一覧の行のうち、まだ示していないものが返答に全部あるかを見る。あれば「示した」とする。無ければ、抜けた行のあるファイルの場所を添えて、返答を終えさせない。2回目（フックの状態に残した印で数える。`stop_hook_active` は、ほかのフックが止めたときも true になるので使わない）も無ければ、止めずに ⚠️ とファイルの場所を人に直接示し（`systemMessage`）、「示した」とする |
| `UserPromptSubmit` | 一覧を示した後の返事なら「返事あり」にする。`/xddp-` で始まるコマンドなら、状態を消す（`/compact` 等では消さない）。`<task-notification>`・`<agent-message` を含むもの（サブエージェントの報告・別のセッションからの連絡）は返事とみなさない |

決まり:

- 状態は、会話の ID（`session_id`）ごとに一時フォルダに置く。状態が無ければ何もしない（スキルが終わった後も、フックは会話の終わりまで動くため）。
- フックの中で失敗しても、作業は止めない（終了コード 0 にし、⚠️ を出す）。
- 拒否ではなく `ask` にする。人が別の作業として CRS の編集を頼んだときに、止めないため。人のいない実行では拒否になる。
- 行の照合は、行の前後の空白と `>` を除いて比べる。空の行は比べない。
- 実装の始めに、小さな試作で次の3つを確かめる: `PostToolUseFailure` がスキルの定義で動き、出力の行を読めるか／`last_assistant_message` が途中の文を含むか／サブエージェントの報告で `UserPromptSubmit` が動くときの `prompt` の中身。期待と違えば、止まって人に知らせる。

**防げないもの:**

- 会話を別のプロセスで再開した後（フックが動かない）。このときは手順書の指示だけになる
- コマンド（Bash）で CRS を直接書き換えること。`tm-sync --all` も CRS の3.1 の列を書くので、コマンドは止めない
- 一覧の中身の正しさと、人の返事の解釈（AI が判断する）。一覧が空だと AI が誤って渡したときも、止められない
- AI が選択式の質問ツールで尋ねたとき。答えが `UserPromptSubmit` に届くかは公式の説明に無い。届かなければ「返事がまだ」のままなので、CRS を書く前に許可の確認が出る（安全な側）。手順書では、文で尋ねるよう指示する

### 3.6. `xddp-feedback/SKILL.md`

**Step 1-code-e「If 承認」:** `stdout の ⚠️ の行を人に示す。` を次に置き換える。

```
stdout には、反映の結果と、確認項目の報告（直した番号・残っている矛盾・直し方の案内）が出る。その全行を、次に人の返事を待って終える返答（Step 3 の一覧・途中の質問）か、Step 8 の報告の、始めに示す。Step 1-code-e の画面と同じ決まりで示す（言い換えない・縮めない・コードブロックで囲まない）。ツールを呼ぶ前の途中の文では示さない。
```

すぐ後の「終了コードが 0 以外なら、stderr（…）を示して停止する」は、「終了コードが 0 以外なら、stdout の全行と stderr（…）を示して停止する」にする。

**Step 2:** `FEEDBACK_ITEMS` が空の場合の `design`・`code` の項目の終わりに、次を足す。

```
  `DOC_TYPE = code` では、Step 5 の前に、Step 3 の `items` のコマンドを空の配列 `[]` で1回実行する（一覧への返事を待つ状態を解くため）。
```

**Step 3:** 始めに次を足す。`DOC_TYPE = code` では、今の「番号付きで一覧表示する」と Ask の文は `items` の出力に替わる。

```
`FEEDBACK_ITEMS` があれば、必ず一覧を示して答えを待つ。Step 1-code-e の承認の答えは、「このままでよい」と書かれていても、この確認を兼ねない（人は、CRS に足す項目の一覧をまだ見ていない）。
`DOC_TYPE = code` では、`FEEDBACK_ITEMS` を `{CR_PATH}/03_change-requirements/work/feedback-items.json` に書き、Run via Bash: `（items のコマンド）`。stdout の全行を、画面と同じ決まりで示し、そこで返答を終える（選択式の質問ツールは使わず、文で尋ねる）。
```

**Step 5:** 「**実行条件**」の段落は残し、482行目から「（重複コード。…）」の段落の終わりまでを次に置き換える。

```
Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_rewritten_refs.py tm-sync --cr-path {CR_PATH} --cr {CR} --repos {REPOS_KEYS をカンマ区切り} --all --today {TODAY}`
（変更のあった repo だけに絞らない。TM の「1.」「2.」「3.」と、CRS の3.1 の「設計」「実装」を、CHD §4 から作り直す。テストケース列は残る。TM を自分で書き直さない）
- 終了コードが 0 以外なら、stderr を ⚠️ で示して Step 6 に進む（TM と CRS は変わっていない）。
- `missing` が true（TM がまだ無い）なら、`xddp-06-design/SKILL.md`「## Step C'」の、「For each `{repo}`」から「CRS TM Section 3.1 の「設計」「実装」列を更新する」までを行って TM を作る。`AFFECTED_REPOS` は `REPOS_KEYS` と読み替え、progress.md は更新しない。作ったら `TM_CREATED` = true とし、上のコマンドをもう一度実行して、下の3つを得る。
- 次は Step 8 の報告に入れる:
  - `no_design` があれば「⚠️ 以下のSPはCHDに対応する設計エントリが見つかりませんでした。CHD Section 4 を確認してください」と SP の一覧
  - `conflicts` があれば「⚠️ 同一ファイルを複数のSPが修正しています。修正箇所の競合がないか確認してください」と、repo・ファイル・SP の一覧
  - `unfinished_srs` があれば「⚠️ 実装ファイルが未確認のSRがあります」と SR の一覧
```

**Step 6:** 「Step 4 または Step 5 で CRS が更新された場合に」の後に、「（Step 5 は `crs_changed` か `TM_CREATED` が true のとき）」を足す。

**Step 8:** 537〜540行目の「確認項目の番号・残っている矛盾・直し方の案内」の項目を、次に置き換える。

```
  - 確認項目の報告: 承認の後、まだ示していなければ、`approve` の stdout の全行をこの報告の始めに示す。示していれば繰り返さず、場所（repo ごとの `{CR_PATH}/06_design/{repo}/work/feedback-code/final.md`）と、SP と矛盾したまま残っている確認項目の番号だけを示す。`approve` が報告を作れなかった CHD は、その `.report.json` の `contradicts`・`nothing_left` をそのまま示し、「⚠️ 確認項目の番号と直し方の案内を作れませんでした」と添える
```

### 3.7. `xddp-06-design/SKILL.md`「## Step C'」とテンプレート

**変更前:**
```
Group TM Section 1 rows by 変更ファイル (across all repos).
For each file:
```

**変更後:**
```
Group TM Section 1 rows by (リポジトリ, 変更ファイル). 違う repo の同じ名前のファイルは、別のファイルとして扱う。
ファイルパス列は、リポジトリが2つ以上なら `{repo}: {ファイル}`、1つなら `{ファイル}` と書く。
For each group:
```

テンプレート `06_tm-template.md` の「2.」の注記に、ファイルパス列の書き方を1行足す。

### 3.8. ひな形と文書

**`xddp.skill-template.md`「## 参考: エージェント呼び出し共有パラメータの命名規約」の3.:** `（例: …を参照）` の括弧書きを消す（ほかの文は変えない）。

**`CLAUDE.md`「スキル配下のファイル」の表:** `skills/<skill>/scripts/` の行の次に足す。

```
| `skills/<skill>/SKILL.md` の `hooks:` | そのスキルの実行中に、手順の抜けを止める歯止め（例: `xddp-feedback`） | 処理は `skills/<skill>/scripts/` のスクリプトに書く。会話の終わりまで動くので、自分の状態が無ければ何もしない。サブエージェントの中の操作と、別のプロセスで再開した会話には効かない（ADR-0061） |
```

同じ節の、中間ファイルの置き場所の箇条書きには、CRS の確認用 Excel の退避の文の後に「`/xddp-feedback` が CRS に足す項目の一覧は `03_change-requirements/work/feedback-items.json`・`feedback-items.md`・`feedback-items-guard.json` に置く。」を足す。

**`README.md`:**
- `feedback_approval.py` の行: `approve` に「確認項目の報告も出す」、`items`（CRS に足す項目の一覧）を足す。呼び出し元に Step 2・Step 3 を足す
- `feedback_guard.py` の行を足す: 「`/xddp-feedback {CR} code` のフック。承認の後の確認項目の報告と、CRS に足す項目の一覧が返答に出たかを見て、一覧への返事の前に CRS を書こうとしたら人に許可を尋ねる」。呼び出し元は `xddp-feedback/SKILL.md` の `hooks:`
- `crs_rewritten_refs.py` の行に `tm-sync --all`（TM の全体と CRS 3.1 の作り直し）、`md_tables.py` の行に TM の「2.」の直しを足す
- 成果物の表の `work/feedback-code/` に `final.md`・`guard.json` を足し、`03_change-requirements/work/` の `feedback-items.json`・`feedback-items.md`・`feedback-items-guard.json` の行を足す

**ADR-0061:** 3.1 の D21〜D25 の「内容」と「理由」を、今の書き方（`- **D21**: 内容。理由`）で足す。
**ADR-0007:** Status を `Superseded（[ADR-0061](ADR-0061-feedback-undesigned-files.md) の D21）` にし、Consequences の終わりに「2027-01-02: `/xddp-feedback` の TM の作り直しは `tm-sync --all` に替わり、この複製は無くなった」と足す。
**`docs/adr/README.md`:** ADR-0007 の行のタイトルの終わりに「（Superseded: ADR-0061）」を付ける。ADR-0061 の行の説明に「TM の作り直しをスクリプトで行い、承認の後の報告と CRS へ足す一覧の抜けをフックで止める理由」を、対象ファイルに `xddp-feedback/scripts/feedback_approval.py`・`xddp-feedback/scripts/feedback_guard.py`・`xddp-common/scripts/crs_rewritten_refs.py` を足す。この索引には別の作業の未コミットの変更（ADR-0062 の行。2027-01-02 時点）があるので、コミットにはこの作業の行だけを入れる。

### 3.9. 選ばなかった案

- **Step 5 の文の手順を、AI に守らせる:** 守ると、ほかの repo の行と TC が消える。
- **Step 5 の文の、読む repo と TC の扱いだけを直す:** 大きな表を AI が書き直す形が残り、飛ばす・写し間違えるおそれも残る。
- **`tm-sync` に直した SP だけを渡す:** 前から残っている食い違い（人が CHD を直した分など）を見つけられない。
- **1 と 3 を、手順書の文だけで直す:** AI が守らなければ、また抜ける。手順書の直しは行い、フックを歯止めにする。
- **フックを `settings.json` に置く:** D24 のとおり。再開した会話でも止める必要が出たら、あらためて検討する。
- **CRS の編集を `ask` でなく拒否にする:** 同じ会話で人が別に頼んだ CRS の編集まで止まる。

---

## 4. 影響範囲

- 影響するスキル・コマンド:
  - `/xddp-feedback {CR} code`・`design`（Step 3・5・6・8）。`arch`・`test` は Step 3 の文だけ
  - 共通プロシージャ「## Propagate CRS Changes」が呼ぶ `tm-sync`・`tm-add`: 呼び方と返り値は変えない。TM の「2.」の書き方だけが変わる
  - `/xddp-06-design`: TM の「2.」のまとめ方
- TM の「2.」の「ファイルパス」を読むほかのスキル・スクリプトは見つからなかった（`衝突`・`"2"` で検索）。`crs_dropped_refs.py` は「2.」の表を直すが、見るのは「修正SP一覧」の列だけなので、書き方が変わっても影響しない見込み（5.1 で確かめる）
- 後方互換性: 考慮しない。古い書き方の行は、そのファイルを直すときに新しい書き方になる
- `/xddp-feedback` のほかの `tm-sync`（共通プロシージャ）でも、名前を変えたファイルの TC が残るようになる
- フックは、`/xddp-feedback` を呼んだ会話の中だけで動く。`arch`・`design`・`test` でも読み込まれるが、`approve` を使わないので何もしない
- 残るリスク:
  - 3.5 の「防げないもの」
  - フックを使うのはこのツールで初めて。Claude Code の版によって、動きが変わることがある
  - 返答を終えさせないとき、AI が返答を書き直すので、同じ内容が2回出ることがある

---

## 5. 確認項目

### 5.1. LLM を使わない確認（必須）

- [x] unittest（TM の「2.」。`tm-sync`・`tm-add` の両方）: 違う repo の同名のファイルを分ける／repo 名付きの行を見つけて重ねない／repo 名の有無の両方がある行を1つにする／備考が残る／repo が1つなら今と同じ書き方／衝突が無くなれば消え、`（なし）` が置かれる
- [x] unittest（`--all`）: 全部の SP の行が CHD §4 と合う／変更の無い repo の行と TC が残る／CRS の列が変わるときだけ版が上がる／2回続けて実行しても、2回目は何も変わらない／TM が無い・表が無いとき、何も書かない／警告の3つのキー／`--sp-ids` と `--all` の両方・どちらも無いときは使用法の誤り／§4 に行はあるが変更ファイルが `-` の SP は「設計」✅・「実装」⬜ で `no_design` に入らない／変更履歴の文
- [x] unittest（TC の引き継ぎ。`--sp-ids`・`--all` の両方）: 名前を変えたファイルの行に、その SP の TC が残る／repo の付いていない TC に元の repo が付く／TSP から消えた TC は入らない／変更ファイルが無くなった `-` の行にも TC が残る。既存の `test_crs_rewritten_refs.py` の `test_rebuilds_rows_keeps_tcs_and_drops_missing`（足した `b.c` の行）と `test_no_change_rows_gives_dash_and_clears_conflict`（`-` の行）は、TC を `-` と期待しているので、新しい規則に合わせて期待を直す
- [x] unittest（`approve`）: `final` と同じ内容が出て `final.md` にも入る／途中で失敗しても、終わった CHD の分が出る／`approval.json` が読めなくても反映する／残りだけを渡したやり直しで、先に終わった CHD の分も出る／前の回の `guard.json` の分は混ざらない／`.pending` より古い `approval.json` は使わない／報告を1件も作れなくても `guard.json` と1行目が出る／sha256 が null どうしは同じ回とみなさない
- [x] unittest（`items`）: 番号付きの一覧／空の配列は 0／配列でない・キーの不足は 2
- [x] unittest（フック。入力の JSON を渡す）: 状態が無ければ何もしない／承認の後は CRS の編集と spec-writer の起動が `ask`／ほかのファイル・ほかの CR・ほかのエージェントは通す／一覧を示した後の返事で解ける。一覧を示す前の返事では解けない／`/xddp-` のコマンドで状態が消え、`/compact` では消えない／行が抜けていれば差し戻し、2回目は ⚠️ だけ／`PostToolUseFailure` の `error` からも読む／空の一覧で状態が解ける／2回目の ⚠️ の後の返事でも解ける／サブエージェントの報告・別のセッションの連絡では解けない／壊れた入力でも終了コード 0
- [x] `crs_dropped_refs.py` が、`{repo}: {ファイル}` の行でも今と同じ結果になる
- [x] 試験の材料（fbk2 の元の TM と fbk5 の CHD の写し）で `--all` を実行し、「2.」の行が重ならず、notify-svc の行が残る
- [x] 3.5 の試作の3つを確かめ、結果を「8. 作業状況」に書いた
- [x] 全テスト（`make test` と同じ中身）が緑

### 5.2. 動作の試験（任意。始める前に人に確かめる）

- [x] fbk5 と同じ材料で、始めから最後の報告までを Haiku で1回実行する。会話を再開するとフックが効かないので、1つのプロセスの中で答えを送る
  - 承認の後の最初の返答に、確認項目の報告の全行と、CRS に足す項目の一覧が出る
  - 前回と同じ答え（「このままでよいです」）でも、一覧に答えるまで CRS が変わらない
  - Step 5 で `tm-sync --all` を呼ぶ。TM に重なった行が無い
  - 前回の同じ範囲は約 $1.5（承認の画面まで約 $0.67、その後 約 $0.85）
- [ ] VS Code で、許可の画面と、返答を終えさせないときの表示を人が見る（AI からは確かめられない）

行わない場合、フックが実際の流れの中で効くかは未確認として残す。

### 5.3. 決まりとの整合

- [x] SKILL.md に、行番号での参照・プランの参照・履歴を書いていない
- [x] 特定のドメインに偏っていない
- [x] README・CLAUDE.md・ADR-0061・ADR-0007 を更新した

---

## 6. レビュー

AIレビュー結果: [plans/review/PLAN-20270102-feedback-after-approval-review.md](review/PLAN-20270102-feedback-after-approval-review.md)（3回実施。3回目で合格。残った提案 #15 は反映したが、再レビューはしていない）

---

## 7. 承認

| 項目 | 内容 |
|---|---|
| 承認者 | tsuna |
| 承認日 | 2027-01-02 |
| 備考 | 始めの小さな試作を含む。5.2 の通しの動作の試験は含まない（実装の後に改めて尋ねる） |

---

## 8. 作業状況

- 更新日時 / ブランチ / 最後のコミット: 2027-01-02 17:48 / main（プッシュしていない） / bca7e19 CRS を JSON で持つための土台（スキーマと、Markdown との相互変換のスクリプト）を足す
- 段階: **実装完了・動作の試験も合格**（2027-01-02）。全 unittest 2723件・refcheck は合格。`~/.claude/` へ反映済み。この内容でコミットする
- 未コミットのファイル（この作業の分だけ）: なし（このコミットに入れた）
- 終わったこと:
  - 5.2 の動作の試験は合格（Haiku、ログ `fbk6`、$1.15）。承認の後、AI は報告の11行と一覧の3行を省いて返答を終えようとし、フックの差し戻し1回で全行が出た／承認の答えが前回と同じ「このままでよいです」でも、一覧に答えるまで CRS は変わらなかった／`tm-sync --all` を1回呼び、TM の「2.」に重なりは無く、notify-svc の行が残った
  - 試験で気づいた範囲外のこと（直していない）: xddp-spec-writer-agent が、承認した2項目のほかに CRS の影響範囲・付記B・気づきの行も足した（AI が気づいて人に尋ねた）。最後の報告に `final.md` の場所が出なかった（矛盾の番号は出た）
  - 3.2〜3.8 の実装と 5.1・5.3 の確認。プランから変えた点は、`Stop` の2回目の数え方だけ（3.5 の表を直した）
  - 範囲の外で見つけて直していないもの: `tm-add` は、変更ファイルが `-` の行を置き換えるとき、その行の TC を引き継がない（前からの動き）
  - 3.5 の試作の3つ（2027-01-02、Haiku、約 $0.015）。`PostToolUseFailure` はスキルの定義で動き、`error` に stdout の行が入る／`last_assistant_message` は最後の返答だけで、ツールを呼ぶ前の途中の文は含まない／サブエージェントの報告の `prompt` は `<task-notification>` で始まる。どれも期待どおり
  - 前のプランの承認する流れの試験（ログ `fbk5-4`・`fbk5-5`）。`approve` は合格し、この3つの問題が見つかった
  - 問題の調査。TM の行の重なりは、元の TM の写しで `tm-sync` を実行して再現した
  - フックの試作（1章の表）。試作のファイルは消した
- 人の判断待ち: なし
- 次にすること:
  1. 無し。残りは未確認の2つだけ（人が行う）
- 不具合（再現）:
  - TM の行の重なり: `~/xddp-eval/views-20261225/iso/fbk5/w/xddp/CR-2026-910` を一時フォルダに写し、TM を `iso/fbk2/before-xddp/CR-2026-910/03_change-requirements/TM-CR-2026-910.md` に置き換えて、`crs_rewritten_refs.py tm-sync --cr-path {写し} --cr CR-2026-910 --repos device-svc,notify-svc --sp-ids CR-2026-910-SP-001-001.010,CR-2026-910-SP-001-001.020 --today 2027-01-02` を実行する。期待: 今ある `device-svc: …` の行が直る。実際: repo 名の無い `src/alert_event.py`（SP 5件）と `src/dispatcher.py` の行が足される
  - 報告の抜けと一覧の飛ばし: `~/xddp-eval/views-20261225/` の `rest-fbk5-4.txt`・`rest-fbk5-5.txt`、`logs/` の同じ名前の `.jsonl`
- 試してだめだったこと:
  - スキルの定義のフックだけで CRS の書き込みを止める: サブエージェントの中の書き込みには効かない。そのため、サブエージェントの起動で止める形にした
  - エージェントの定義のフック: 効かなかった（1回だけ。理由は未確認）
  - 別のプロセスで会話を再開する試験: スキルの定義のフックが効かなくなる。そのため 5.2 の試験は1つのプロセスで流す
- 決まっていること（人から）:
  - フックは残す（2027-01-02）。メインが CRS を書くのではなく、人が一覧に返事をするまで、サブエージェントの起動の前に許可を尋ねる
  - 3つの問題を1つのプランにまとめる。1 と 3 は、AI に頼らない形を望んでいる
  - 動作の試験は、始める前に人に確かめる（約 $1.5 の見込み）。評価は Haiku、同時に2本まで、原則1回
  - `make smoke-full` は人が実施する。コミットは頼まれたときだけ
- 未確認: VS Code で許可の画面が出るか、`make smoke-full`
