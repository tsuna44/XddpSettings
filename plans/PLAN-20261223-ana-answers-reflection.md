# PLAN-20261223-ana-answers-reflection

作成日: 2026-12-23  
ステータス: **実装完了**（1.3 の D1 は 2026-12-23、D2 は 2026-12-25 に、どちらも人が (b) に決定。AI レビューの結果は6章）

---

## 1. 背景・目的

通し評価（CR-2026-910）の F-01・F-02 に対応する（出どころ: `~/xddp-eval/fullrun-20261220/FINDINGS.md`）。

- **F-02（不具合）:** 人が ANA §3 に答えても本文に反映されず、答えと矛盾する本文のまま人のレビューに進む。最終レビューで 🔴 #10（付記A 候補が「実際の機能追加」をスコープ外に置いたまま）・🟡 #11 が出た。
- **F-01（使いにくさ）:** 答えた行も「確認要否」が `要確認` のままで、未対応に見える。

パスは特に書かない限り `ClaudeCode/.claude/` から。

### 1.1. 調査結果

| 事実 | 根拠 |
|---|---|
| 工程2 は「レビューループ → 人に尋ねる → 人のゲート」の順で、答えを本文に反映する手順が無い | `skills/xddp-02-analysis/SKILL.md`「## Step B」「## Step B1.5」「## Step B2」 |
| analyst にも、回答を本文に反映する決まりは無い（回答の列を変えない決まりだけ） | `agents/xddp-analyst-agent.md`「### Optional Input for Fix Mode」 |
| 最終レビューは、🔴 が残ると「直すか進むか」を人に尋ねる。ただし「直す」を選んだ後の手順が無い | `skills/xddp-common/procedures/final-review-pass.md` 手順2。FINDINGS は「指摘を書くだけ」としているが、正しくは「尋ねるが、直す手順が無い」 |
| 答えと矛盾する付記A 候補は、CRS の付記A に転記される決まり | `agents/xddp-spec-writer-agent.md`「### MODE=create」手順9 |
| spec-writer は「回答」の列だけで答えの有無を判定するので、確認要否に `回答済` を足しても動きは変わらない | 同 手順8（`未回答`・`—` 以外なら答えのとおりに書く） |
| 回答後に #10 が増えて見えたのは、レビューの修正で足された行 | ANA の変更履歴 1.1「§3 #10 を追加し」。FINDINGS で未確認だった経路 |
| 統合生成（`STEP_MERGE_CRS`）の経路も、答えの後に反映なしで CRS を作る | 工程2 SKILL.md「## Step A-profile」手順3b〜5 |
| 工程2 は作業を単位に分けて再開の記録を残す（2ff7a9d・f70fe23）。レビューループの始めの回は「再開の表」が決め、終わったループは飛ばす | `skills/xddp-common/procedures/review-loop.md`「再開の表」、`resume-units.md` 決まり1〜8 |

### 1.2. 方針

答えを得たら、**本文に反映 → もう一度レビュー → 人のゲート** の順にする。
どの回答を反映したかは、スクリプトが `02_analysis/work/ana-answers.json` に残す。今の回答と比べれば、途中で止まった・人が ANA を直接直した・答えを変えた、のどれでも未反映の行が分かる。
先に尋ねてから初回のレビューを行う案は採らない。レビューが質問を直し、足すので、質問が固まる前に人に尋ねることになる。

### 1.3. 人が決めること

| # | 論点 | 案 | 推奨 |
|---|---|---|---|
| D1 | 反映の後の AI レビュー | (a) 行わず、人のゲートで見る／(b) 最大2ラウンド（レビュー → 必要なら修正 → レビュー） | **(b)**【2026-12-23 人が決定】。今回の 🔴 は AI レビューが見つけた。analyst 1回とレビュアー1〜2回（指摘があれば修正1回）が増える |
| D2 | 反映で新しい曖昧点が見つかったとき | (a) §7 に書くだけ／(b) §3 に行を足し、もう1回だけ尋ねる | **(b)**【2026-12-25 人が決定】。今回も「既定値 `unknown` が許容値に含まれない」が回答どうしの突き合わせで見つかり、未決で残った。1回に限るので、問答は続かない。 |

---

## 2. 変更対象ファイル

| ファイル | 変更種別 | 概要 |
|---|---|---|
| `skills/xddp-02-analysis/scripts/ana_questions.py`・`tests/test_ana_questions.py` | 修正 | `回答済` の扱い、`sync`・`mark-reflected` |
| `skills/xddp-02-analysis/SKILL.md` | 修正 | 「## Step B1.6: Reflect Answers」を足す。統合生成の経路・ゲートの後・再開の表も直す |
| `agents/xddp-analyst-agent.md` | 修正 | 反映モード（`REFLECT_ANSWERS`）、修正モードで `回答済` を守る決まり |
| `skills/xddp-common/procedures/review-loop.md` | 修正 | 任意の入力 `START_ROUND` |
| `skills/xddp-common/procedures/resume-units.md` | 修正 | 単位 `reflect`・`reflect2` |
| `skills/xddp-common/procedures/final-review-pass.md` | 修正 | 「直す」を選んだときの手順（任意の入力 `FIXER_AGENT`・`FIXER_PARAMS`） |
| `skills/xddp-03-req/SKILL.md` | 修正 | 最終レビューに `FIXER_AGENT`・`FIXER_PARAMS` を渡す |
| `skills/xddp-02-analysis/templates/02_req-analysis-memo-template.md` | 修正 | §3 の説明 |
| `skills/xddp-common/reviewer-checklists/ANA.md` | 修正 | §3 の観点 |
| `README.md`（リポジトリ直下） | 修正 | 工程2 の説明、`ana_questions.py` の行、CR 内のファイルの表に `ana-answers.json` |
| `CLAUDE.md`（リポジトリ直下） | 修正 | 「ファイルの置き場所」に `ana-answers.json` |
| `docs/adr/` の ADR-0055（リポジトリ直下） | 修正 | 反映の記録と `START_ROUND` の判断を追記 |

---

## 3. 変更内容

### 3.1. `ana_questions.py`

**変更前:** `answer` は「回答」だけを書く。`list` は `要確認` の行だけを列挙する。空と `未回答` だけを未回答とする。

**変更後:** 「確認要否」の値を3つにする: `要確認`（未回答）／`回答済`（人が答えた）／`解釈A採用`（根拠があり尋ねない）。

- **「回答がある」の定義:** 「回答」が空・`未回答`・`—` のどれでもない（spec-writer の手順8 と同じ）。
- `answer`: 「回答」を書き、「確認要否」の先頭の `要確認` を `回答済` に変える。続く補足（`要確認（理由…）` の括弧以降）は残す。`ana-answers.json` にその # があれば消す（同じ答えを書き直しても、もう一度反映する）。
- `list`: `要確認` と `回答済` で始まる行を列挙する。未回答の判定は「回答」の列で行う。古い ANA（`要確認`＋回答あり）も読める。
- `sync --ana-file F`（追加）: 「回答」があるのに `要確認` で始まる行を `回答済` に直す。続けて、回答がある行（「確認要否」の値によらない）のうち、`ana-answers.json` に無いか回答の文が違う行を返す。
  - 出力: `{"ok": true, "synced": ["3"], "pending": ["3", "7"]}`。該当が無ければ空の一覧。
  - 終了コード: 0=成功（該当なしを含む）／2=`list` と同じ誤り（ファイルは変えない）。直す行が無ければ ANA を書き換えない。
- `mark-reflected --ana-file F --nos 3,7`（追加）: その行の今の回答の文を `ana-answers.json` に書く。
  - 出力: `{"ok": true, "marked": ["3", "7"]}`。終了コード: 0／2（# の行が無い・回答が無い。何も書かない）。
- `ana-answers.json` は ANA と同じフォルダの `work/` に置く。中身は `{"answers": {"3": "解釈B"}}`。無い・読めないときは、何も反映していないとみなす（反映をもう一度行うだけで、害は無い）。

**理由:** 答えた行が未対応に見えないようにする（F-01）。反映済みかを会話の記憶や再開の記録に頼らず、ファイルから決める（再開の記録は工程が ✅ になると消える）。

### 3.2. 工程2 の SKILL.md

#### 3.2.1. 「## Step B1.6: Reflect Answers」

**変更前:** なし（「## Step B1.5」の次が「## Step B2」）。

**変更後:** 「## Step B1.5」と「## Step B2」の間に足す。
```
## Step B1.6: Reflect Answers

人の回答を ANA の本文に反映し、もう一度レビューする。
単位 `gate:Step B2` が `done` か `ENTRY_ACTION` = `resume_gate` なら、この Step を行わない。

1. Run via Bash: `… ana_questions.py sync --ana-file {ANA}` → `synced`・`pending`。終了コード 2 なら stderr を示して停止する。
   `synced` が空でなければ ANA を `refresh` する。
   - `pending` が空で、単位 `reflect` が `DONE_UNITS` にも `BEGUN_UNITS` にも無ければ、この Step を終える。
   - `pending` が空でなく、`reflect` が `DONE_UNITS` にあり、`reflect2` が `BEGUN_UNITS` に無い（止まっている間に人が答えを変えた）なら、
     `reflect2` が `DONE_UNITS` に無ければ `reflect` の値の `open` を控え（あれば、足された行はもう尋ねたので控えない）、`drop --unit reflect reflect2`（`--unit` は1回だけ書く）を行い、手順2 から新しくやり直す（もう一度レビューする）。
2. **反映**（単位 `reflect`。出力: ANA。`done` なら飛ばす）
   a. `SAVED_NOTES` に `reflect` の値があればそれを使う。無ければ、次の値を作る:
      `start_round` = レビューファイルの「レビュー回数」+ 1（ファイルが無ければ 1）、
      `open` = 手順1 で控えた値。無ければ、`ana_questions.py list` で `answered` が false の # の一覧
      （控えた値を使うのは、前の反映で足されてまだ尋ねていない行を、手順4 で尋ねるため）
   b. 単位 `reflect` を、この値を付けて `begin` する。
      続けて `drop --unit-prefix "review:02_analysis/review/02_analysis-review.md"`（それまでのレビュー・修正の単位すべて。書きかけの `#f{n}` を残すと、
      その後に人が ANA を直しても `OUTPUTS_CHANGED` に出ないため）を行う。
   c. Progress Update: STEP_NUM 2, 🔄 進行中, `Step B1.6: 回答の反映中`
   d. `pending` が空でなければ、「反映の呼び出し」（下）を `pending` で行う（空なのは、反映を終えて `done` の前に止まったとき。呼ばずに e へ進む）。
   e. 単位 `reflect` を `done` にする。
3. **レビュー:** 「## Review Loop」を、Step B と同じ引数に次を足して適用する:
     START_ROUND: {`reflect` の値の `start_round`}, MAX_ROUNDS_OVERRIDE: 2
4. **足された行の確認**（単位 `reflect2`。出力: ANA。`done` なら飛ばす）
   a. 単位 `reflect2` を `begin` する。
   b. `list` の未回答の行のうち、# が `reflect` の値の `open` に無いものがあれば、Step B1.5 の手順2〜4 と同じ形で1回だけ尋ねる。
   c. `sync` をもう一度実行する（`synced` が空でなければ ANA を `refresh` する）。`pending` が空でなければ、
      `{"nos": [`SAVED_NOTES` の `reflect2` の `nos` と `pending` を合わせた一覧]}` を付けてもう一度 `begin` してから、「反映の呼び出し」を行う。
   d. `done` にする（尋ねる行が無い・答えが無い場合も）。`nos` は `begin` で残した値を引き継ぐ。
5. Step B1.5 の「件数だけを求めるとき」を行い、`UNANSWERED_COUNT` を求め直す。

**反映の呼び出し**（入力: # の一覧）
- Agent tool `subagent_type=xddp-analyst-agent`:
    CR_NUMBER: {CR}
    REQUIREMENTS_DIR: {CR_PATH}/01_requirements/
    OUTPUT_FILE: {CR_PATH}/02_analysis/ANA-{CR}.md
    TODAY: {TODAY}
    REFLECT_ANSWERS: {# の一覧をカンマ区切り}
- 成功して戻ったら `ana_questions.py mark-reflected --ana-file {ANA} --nos {同じ一覧}` を実行し、ANA を `refresh` する。
  失敗したら `mark-reflected` を実行せず、そのことを人に伝えて停止する（再実行で「続きから」を選ぶと、反映からやり直す）。
```
（`{ANA}` は `{CR_PATH}/02_analysis/ANA-{CR}.md`。`…` は同じファイルのほかの呼び出しと同じ Python の指定）

- `REVIEW_MAX_ROUNDS.ANA` が 0 なら、手順3 は今の優先順位どおり飛ばされる。

#### 3.2.2. ほかの Step の変更

| 場所 | 変更前 | 変更後 |
|---|---|---|
| 「成果物を作る単位を始めるときに…」の表、`normal` の `ana` | `ana review: gate: final: rulebook`／退避: レビューファイル | `ana reflect review: gate: final: rulebook`／退避: レビューファイルと `{CR_PATH}/02_analysis/work/ana-answers.json` |
| 同じ表、`merged` の `ana` | `ana crs review: rulebook`／退避: CRS のレビューファイル | `ana reflect crs review: rulebook`／退避: CRS のレビューファイルと `ana-answers.json` |
| 「## Step B」の始め | （なし） | 下の「Step B の始めに足す文」 |
| 「## Step B1.5」の「件数だけを求めるとき」の条件 | `ENTRY_ACTION` = `resume_gate`、または単位 `gate:Step B2` が `done` | 単位 `reflect` が `DONE_UNITS` か `BEGUN_UNITS` にあるときも加える |
| 「## Step A-profile」手順3b の後 | （なし） | `3c. 単位 crs が done でなければ、「## Step B1.6: Reflect Answers」を手順3（レビュー）と、手順2b の drop を除いて行う。` |
| 「## Step B2」のゲートの引数 | （なし） | 単位 `reflect2` の `nos` が空でなければ `INTRO_NOTE: ⚠️ §3 #{nos} の回答の反映は、AI レビューを通っていません。関係する記述を確かめてください。` |
| 「## Step B2」の `last_round` | レビューループを飛ばしたときだけ、レビューファイルの「レビュー回数」 | 常にレビューファイルの「レビュー回数」（無ければ 0） |
| 「## Step B2」の `If CHANGED` の最終レビューの直前（同じ `done` なら飛ばす条件の中） | （なし） | `sync` を実行する。`synced` が空でなければ ANA を `refresh` し、`pending` が空でなければ「反映の呼び出し」を行う。続けて `UNANSWERED_COUNT` を求め直す |
| 同じ最終レビュー | `FIXER_AGENT` なし | `FIXER_AGENT: xddp-analyst-agent` と、Step B と同じ `FIXER_PARAMS` を渡す（3.5） |

**Step B の始めに足す文:**
```
- 単位 `gate:Step B2` が `done` でなく、単位 `reflect` が `DONE_UNITS` か `BEGUN_UNITS` にあれば、この Step を行わない（反映の後のレビューは Step B1.6 で行う）。
- 単位 `gate:Step B2` が `done` で、ANA が `STALE_REVIEWS` にあれば（ゲートの後に人が ANA を直した）、先に `ana_questions.py sync` を実行し、
  `pending` が空でなければ「反映の呼び出し」（Step B1.6）を行う。ここでは ANA を `refresh` しない（途中で止まっても、もう一度レビューの対象になるようにする。
  レビューの後の `refresh` は「## Review Loop」の「直された成果物のレビュー」が行う）。その後、下のレビューループを適用する。
```

- ゲートの後の反映（最終レビューの直前のもの）には単位を付けない。途中で止まっても、最終レビューの単位が `done` でないので、再開すると `sync` が未反映の行をもう一度返す。
- ゲートの後の反映で §3 に足された行は尋ねない。未回答のまま CRS に引き継ぐ。
- 人が答えを消した行（`回答済` で「回答」が空・`未回答`・`—`）の本文は、自動では戻さない。最終レビューの観点（3.6）で見つける。

**理由:** 答えと矛盾する本文のまま、人のレビューや CRS の生成に進まないようにする（F-02）。回答の後・反映の途中・レビューの途中のどこで止まっても、反映が抜けないようにする。

### 3.3. `xddp-analyst-agent.md`

**変更前:** 反映モードは無い。`### Optional Input for Fix Mode` の決まりは次のとおり。
```
  - §3 の「回答」の列の値を変えない。行を消すときは、「回答」が `未回答`・`—` 以外の行（人が答えた行）を消さない。
```

**変更後:** 上の行を次のとおりに直す。
```
  - §3 の「回答」の列の値と、「確認要否」の `回答済` を変えない。行の # を付け直さない。行を消すときは、「回答」が `未回答`・`—` 以外の行（人が答えた行）を消さない。
```
`### Optional Input for Fix Mode` の後に足す。
```
### Optional Input for Reflect Mode
- `REFLECT_ANSWERS` (optional): ANA §3 の # の一覧（カンマ区切り）。渡されたら全体の分析は行わず、OUTPUT_FILE を読み、その行の「回答」を本文に反映する。
  - 対象は、その回答で決まった事柄を書いている箇所すべて: §1、§2（分類・CRS 向け表現・懸念・付記A候補・付記B候補）、§4〜§7。
    「未確定」「回答後に確定する」等の記述を、回答の内容に直す。回答と矛盾する記述（スコープ外事項等）は直すか消す。
  - 既に回答のとおりになっている箇所は変えない。
  - 回答に書かれていないことを決めない。回答で決まらない部分は未決のまま残し、何が未決かを書く。
  - 回答どうし、または回答と要求書の間に食い違いを見つけたら、§3 の最後に行を足す（# は最大 + 1、`要確認`・`未回答`）。自分で決めない。
  - §3 の既存の行は変えない。
  - 版数を 0.1 上げ、変更履歴に反映した # と直した節を書く。
```

**理由:** 反映は意味の判断なので、ANA を書いたエージェントが行う。人の答えの記録は変えさせない。# は `ana-answers.json` と `open` の照合に使うので、付け直させない。

### 3.4. `review-loop.md` の `START_ROUND`

**変更前:** 始めの回は 1 か「再開の表」で決まる。最後の回は `max_rounds`。

**変更後:**
1. Input に足す:
```
- `START_ROUND`（任意, default: 1）: 始めの回の番号。同じレビューファイルで前のループの続きの番号から始めるときに渡す。
  2 以上のとき、`START_ROUND` より前の回の単位は前のループのものとして数えない。
```
2. 手順2 の最後に足す: `end_round = START_ROUND + max_rounds - 1`。手順5 の `round ≤ max_rounds`・`round < max_rounds`・`round ≥ max_rounds` を `end_round` との比較に直す。
3. 手順4: `RESUMABLE` が `false` のときの始めの回を `START_ROUND` にする。
4. 「再開の表」:
   - 「最後の記録」の説明に「`#r{n}`・`#f{n}` は n が `START_ROUND` 以上のものだけを見る」を足す。
   - 「無い」の行の `round` = 1 を `round` = `START_ROUND` に直す。
   - 例外の文と手順5 の説明の `max_rounds` を `end_round` に直す。
5. `metrics.jsonl` の `--review-rounds` は `round - START_ROUND + 1` を渡す（`--review-max-rounds` は `max_rounds` のまま）。
6. 指摘が無くなって抜けるとき（手順5b の `issues_remain = false`）、`START_ROUND` が 2 以上で `PROGRESS_CR_PATH` があれば、Run via Bash（ベストエフォート）:
   `… xddp_progress.py note-remove --cr-path {PROGRESS_CR_PATH} --review-file {REVIEW_OUTPUT_FILE}`

**理由:** 2回目以降の番号で始めると、レビュアーは前の指摘を確かめ直してから上書きする（`agents/xddp-reviewer.md` の Round 2+ の決まり）ので、前のループで残った指摘も失われない。1回目の番号で始めると、前のレビューファイルが退避されて指摘を引き継げない。前のループが残した「未解決指摘あり」は、解決したら消す。省略すれば今と同じ動きになる。

### 3.5. `final-review-pass.md`

**変更前:**
```
Fixer は呼ばない（レビューのみ。指摘が残る場合は人に判断を委ねる）。
```
```
2. Read `{OUTPUT_FILE}`. If 🔴 issues remain: inform the user and ask whether to fix again or proceed.
```

**変更後:**
```
🔴 が残れば人に判断を委ねる。`FIXER_AGENT` が渡されたときは、人が選べば1回だけ直して見直す。
```
Input に足す:
```
- `FIXER_AGENT`・`FIXER_PARAMS`（任意。両方渡すか、両方省く）: 人が「AI に直させる」を選んだときに呼ぶ修正役と、その入力（「## Review Loop」の同名 Input と同じ）。
  `CR_PATH`・`WORKSPACE_ROOT` は呼び出し元の値を使う
```
```
2. Read `{OUTPUT_FILE}`. 対応状況が `⬜ 未対応` の 🔴 が残っていれば:
   - `FIXER_AGENT` が無い: inform the user and ask whether to fix again or proceed.
   - `FIXER_AGENT` がある: 🔴 の一覧を示して「1. AI に直させる／2. このまま進む」を尋ねる。`1` なら:
     a. `{WORKSPACE_ROOT}/xddp.config.md` の `FIX_STRATEGY.{DOCUMENT_TYPE}`（無ければ `balanced`）を `FIXER_PARAMS` に `FIX_STRATEGY` として足し、
        Agent tool `subagent_type={FIXER_AGENT}` を1回呼ぶ。
     b. 手順1 を、`REVIEW_ROUND` + 1 でもう一度だけ行う。
     c. `⬜ 未対応` の 🔴・🟡 が残っていなければ、`xddp_progress.py note-remove --cr-path {CR_PATH} --review-file {OUTPUT_FILE}` を実行する（ベストエフォート）。
     d. `⬜ 未対応` の 🔴 が残っていれば、件数を示して「1. このまま進む／2. 止める」を尋ねる。
        `2` なら手順3 を行わずに工程を止める。工程の状態は 🔄 進行中のままとし、「成果物を直してから工程のコマンドを再実行し、「続きから始める」を選ぶと、
        最終レビューから行います」と伝える。
```

工程2・3 だけが渡す（ほかの工程は未確認なので、今の動きのままにする）。
工程3 の SKILL.md「## Step B2」の最終レビューの引数に、次を足す（**変更前:** なし）:
```
  FIXER_AGENT: xddp-spec-writer-agent
  FIXER_PARAMS:
    CR_NUMBER: {CR}
    MODE: fix
    CRS_FILE: {CR_PATH}/03_change-requirements/CRS-{CR}.md
    REVIEW_FILE: {CR_PATH}/03_change-requirements/review/03_change-requirements-review.md
    ANA_FILE: {CR_PATH}/02_analysis/ANA-{CR}.md
    TODAY: {TODAY}
    AUTHOR_NOTE: 最終レビューの指摘修正
```

**理由:** 今は「直す」を選んだ後の手順が無い。回数を1回に限り、残ったら人が決める。

### 3.6. テンプレートとレビュー観点

**テンプレート §3 の説明**

変更前:
```
> 「確認要否」が `要確認` の行は、工程2 が人に尋ねて「回答」に書く。答えが無い間は `未回答`。
```
変更後:
```
> 「確認要否」が `要確認` の行は、工程2 が人に尋ねて「回答」に書く。答えが無い間は `未回答`。答えを書くと `回答済` になる（ANA を作るときは書かない）。
```
見本の行は `要確認／解釈A採用` のままにする。analyst の手順5 も2値のまま変えない。

**ANA.md**

- Primary Checklist に足す（変更前: なし）:
```
6. §3 で人の答えがある行（「回答」が空・`未回答`・`—` 以外）の答えが、§1・§2（付記A候補・付記B候補を含む）・§4〜§7 の記述と矛盾していないか。矛盾と、答えで決まったのに「未確定」のままの記述は 🔴。「確認要否」が `回答済` なのに答えが無い行も指摘する
```
- Downstream Readiness 3 の「要確認（回答あり）」を「回答済」に直す。

**理由:** 🔴 は Primary Checklist の指摘に付ける（Downstream Readiness の表の状態は ✅／⚠️／❌）。見本に `回答済` を書くと、AI が自分で書くおそれがある。

### 3.7. `resume-units.md`

**変更前:** 単位の表に反映の単位が無い。

**変更後:** 単位の表の `ana`・`crs` の次に足す。
```
| `reflect`・`reflect2` | 人の回答の ANA の本文への反映（工程2）。`reflect2` は、反映の後に足された行の確認と反映 |
```
表の後の文「`ana`・`crs`・`rulebook`・`excel-import` は工程2・3 の単位。」に `reflect`・`reflect2` を加える。

**理由:** 単位の名前の一覧と、工程2 の記録を合わせる。

### 3.8. `README.md`・`CLAUDE.md`・ADR-0055

| 場所 | 変更前 | 変更後 |
|---|---|---|
| README.md `/xddp-02-analysis` の行 | `曖昧な点（「要確認」の行）を人に尋ねて回答を ANA に記録する（未回答の点は CRS で ❓ 未決 になる）。AI レビューループ後に人レビューゲートで停止する` | `AI レビューループの後に、曖昧な点（「要確認」の行）を人に尋ねて回答を ANA に記録し、本文に反映してもう一度 AI レビューする（未回答の点は CRS で ❓ 未決 になる）。その後、人レビューゲートで停止する。ゲートの後の最終レビューで重大な指摘が残れば、AI に直させるかを選べる` |
| README.md `/xddp-03-req` の行 | （なし） | 「人が Excel を直していれば、取り込むかを尋ねる）。」の後に `ゲートの後の最終レビューで重大な指摘が残れば、AI に直させるかを選べる。` を足す |
| README.md `ana_questions.py` の行 | `「要確認」の行の列挙（list）と、人の回答の「回答」のセルへの書き込み（answer。…）`／`/xddp-02-analysis` Step B1.5 | 役割に `「回答済」への直しと未反映の回答の列挙（sync）、反映済みの記録（mark-reflected）` を足し、呼び出し元を `/xddp-02-analysis` Step B〜B2 にする |
| README.md の CR 内のファイルの表（`crs-excel-state.json` の行の前） | （なし） | `{CR}/02_analysis/work/ana-answers.json`／`ana_questions.py`（`/xddp-02-analysis`）／`本文に反映した人の回答の記録。今の ANA の回答と比べて、未反映の回答を見つける。手で直さない。レビューの対象外` |
| CLAUDE.md「スキル配下のファイル」の中間ファイルの項 | （なし） | `…crs-excel-state.json）に置く。` の後に `ANA の本文に反映した回答の記録は 02_analysis/work/ana-answers.json に置く。` を足す |
| ADR-0055 の末尾 | D18 まで | 日付つきの「追記: 工程2 の回答の反映」の節に、次の2つを足す |

- `D19: 反映した回答は、再開の記録ではなく ana-answers.json に残し、今の回答と比べて未反映を見つける。再開の記録は工程が ✅ になると消え、人が ANA を直接直したことも分からないため。`
- `D20: 反映の後のレビューは、同じレビューファイルの続きの番号から始める（START_ROUND）。1回目から始めると前のレビューファイルが退避され、残った指摘を確かめ直せないため。`

**理由:** 人に見える動き・ファイルの置き場所・設計の判断が変わるため（CLAUDE.md「実装後の関連ドキュメント更新」）。

---

## 4. 影響範囲

- 影響する工程: 2（全体）、3（最終レビューで直す選択肢）
- `review-loop.md`・`final-review-pass.md` を使うほかの工程（1・4〜6・9・11 等）: 新しい入力を渡さないので、動きは変わらない
- 後方互換性: 既存の ANA は読める。`要確認`＋回答ありの行は `sync` で直り、反映の記録が無いので一度だけ反映される
- トークン: §3 に答えた CR だけ増える（1.3 の D1）。答えが無い CR は増えない
- 実装の順: 前提の PLAN-20261223-step-entry-and-resume・PLAN-20261224-step-resume-4to9 は実装済み（2ff7a9d・f70fe23）。すぐに着手できる
- 残るリスク: `reflect2` とゲートの後の反映は、人の目か最終レビューだけで確かめる。統合生成の経路では ANA をレビューしないので、CRS のレビューで見る
- 残るリスク: レビューの後に人が直した成果物を再開時に見直す経路（`review-loop.md`「直された成果物のレビュー」）は、`FIXER_AGENT` を渡さない。🔴 が残ったときの「直す」の手順は、この経路では今と同じく無い（渡すと、対象にしていない工程4〜7・9 の動きも変わるため）
- 残るリスク: 工程2 が ✅ になった後に人が ANA に書いた回答は、本文に反映されない（`/xddp-revise {CR} analysis` で直す）

---

## 5. 確認項目

- [x] unittest: `answer` の2列の書き換え（補足が残ること）、`list` の `回答済`・`—`、古い形の ANA、`|`・改行を含む回答
- [x] unittest: `sync`（該当なし・答えの変更・`解釈A採用` の行に人が書いた答え・記録が無い／壊れている）、`mark-reflected`、同じ答えの書き直し
- [x] CR-2026-910 の ANA 1.1 相当（回答あり・本文が未反映）を作って反映モードを動かし、付記A 候補の矛盾と「未確定」の記述が消えること（2026-12-25。1.3 版の写しに矛盾を戻し、エージェントの定義だけを試した。回答どうしの食い違いは §3 に1行足された）
- [ ] 回答が無い・すべて `後で` の場合に、反映とレビューが走らないこと
- [ ] 反映の後のレビューが前の回の続きの番号で始まり、前の指摘が残ること。上限は2ラウンドであること
- [ ] 回答の直後・反映の途中・反映の後のレビューの途中・ゲートの後の反映の途中で止め、「続きから」で反映が抜けず、済んだ作業を繰り返さないこと
- [ ] ゲートを抜けた後（Step B3 の問いかけ等）で止め、人が ANA を直して再開すると、AI レビューを通ること。回答を変えたときは、レビューの前に反映されること
- [ ] `reflect` が `done` の後・ゲートの前に止め、人が答えを変えて再開すると、反映の後に AI レビューが行われること。前の反映で足され、まだ尋ねていない行も尋ねられること
- [ ] 反映の後のレビューの修正中に止め、答えを変えて再開し、ゲートの後にもう一度止めて人が ANA を直しても、AI レビューと回答の反映が行われること
- [ ] `reflect2` が `done` の後に別の答えを変えて再開しても、`後で` とした行をもう一度尋ねないこと
- [ ] 反映が終わった後・CRS を作り終える前に止め（統合生成）、人が答えを変えて再開すると、反映してから CRS を作ること
- [ ] `mark-reflected` の直後（単位の `done` の前）で止めて再開しても、analyst を空の一覧で呼ばず、ゲートの注記が出ること
- [ ] 「作り直す」の後に同じ答えを書いても、反映されること
- [ ] ゲートで `回答済` の行の答えを変えると、反映されること
- [ ] `REVIEW_MAX_ROUNDS.ANA: 0` で、反映だけが行われること
- [ ] 最終レビューで 🔴 が残ったときの「直す」「進む」「止める」。`FIXER_AGENT` を渡さない工程と、`START_ROUND` を渡さない工程の動きが変わらないこと
- [ ] 統合生成の経路で、CRS の付記A に回答と矛盾する除外が載らないこと
- [x] `make test`（2026-12-25）
- [ ] `make smoke-full PHASE=02`（`PROFILE=quick` も）・`PHASE=03`
- [x] CLAUDE.md の記述と整合する。特定ドメインへの偏りが無い

---

## 6. レビュー

AIレビュー結果: [plans/review/PLAN-20261223-ana-answers-reflection-review.md](review/PLAN-20261223-ana-answers-reflection-review.md)

4回目で残った #20・#21 は、2026-12-25 に人の指示で 3.2.1 と5章に入れた（入れた後の AI レビューは行っていない。レビュー結果のファイルでは未対応のまま）。

---

## 7. 承認

| 項目 | 内容 |
|---|---|
| 承認者 | tsuna |
| 承認日 | 2026-12-25 |
| 備考 | `make smoke-full` と、スキルを通した中断・再開の確認は未実施（5章で印の無い項目）。再開の記録の動きは、`xddp_resume.py` と `ana_questions.py` を手順どおりに呼んで確かめた（#20 の場面を含む）。実装で足したこと: 回答に `{` を含む行が見本の行とみなされて反映から漏れるため、見本の判定から「回答」のセルを外した |
