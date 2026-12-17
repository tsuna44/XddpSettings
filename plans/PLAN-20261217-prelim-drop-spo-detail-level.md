# PLAN-20261217-prelim-drop-spo-detail-level

作成日: 2026-12-17  
ステータス: **実装完了**

---

## 1. 背景・目的

PLAN-20261213-smoke-pad-check で足した PAD の検査は、2026-12-16 の `make smoke-full PHASE=04 PROFILE=quick` で
「`svc-a/rules` 期待=作る 実際=対象外」の advisory を出した。調べると、下調べのエージェントが `SPO_DETAIL_LEVEL: brief` を理由に PAD を省いていた。
人が 2026-12-17 に「下調べのエージェントに `SPO_DETAIL_LEVEL` を渡すのをやめる」と決めた。

### 1.1 確かめた事実（2026-12-17）

**何が起きたか（`tools/harness/.debug-runs/phase04-single-quick/`）:**
- 下調べのエージェントには `SPECOUT_DIAGRAM_LEVEL: standard`・`SPECOUT_SEQUENCE_LEVELS: module`・`SPO_DETAIL_LEVEL: brief` が渡っていた（親の記録の `Agent` の入力）。
- エージェントの思考の記録（`subagents/agent-a99d0dbbf348fc0ee.jsonl`）に次がある:
  「PAD: check_batch has branching. But brief detail level means maybe skip? … check_batch has nested conditions. But SPO_DETAIL_LEVEL=brief might suppress?」
  「The module template footnote says data model/access matrix are generated only when SPECOUT_DIAGRAM_LEVEL=full AND spo_detail is not brief.」
  「I'll mark PAD as 対象外 due to brief detail level / not complex enough.」
- 同じ seed の single（`SPO_DETAIL_LEVEL: full`）では、同じ `check_batch` の PAD が作られた（`.debug-runs/phase04-single/ws/…/SPO-CR-2026-970.md` の `#### 2.B.8.4 PAD`）。見たのはそれぞれ1回の実行だけ。
- 2つの seed の `SPECOUT_DIAGRAM_LEVEL` はどちらも `standard`（`test-fixtures/scratch-workspace-min/seeds/phase04-single/xddp.config.md` 36行・`phase04-single-quick/xddp.config.md` 48行）で、
  quick でも実効値は `standard` のまま（`specout-doc-levels.md` 16行）。下調べへの入力の違いは `SPO_DETAIL_LEVEL`（`full` ⇔ `brief`）と `SPECOUT_SEQUENCE_LEVELS`（`module, class` ⇔ `module`）だけで、後者は PAD に関係しない。

**`SPO_DETAIL_LEVEL` の扱い:**
- `brief` の効き目は、呼び出し元が「## Specout Doc Levels」で `EFFECTIVE_DIAGRAM_LEVEL`（`full` → `standard`）と `EFFECTIVE_SEQUENCE_LEVELS`（`module` だけ）に反映する
  （`ClaudeCode/.claude/skills/xddp-common/procedures/specout-doc-levels.md` 15〜26行）。
- 下調べのエージェントの定義は `SPO_DETAIL_LEVEL` を「資料の記載量（呼び出し元が解決済みの値）」としか書いていない（`ClaudeCode/.claude/agents/xddp-specout-prelim-agent.md` 44行）。
  エージェントの定義と `xddp-04-specout/module-documentation.md` に、`SPO_DETAIL_LEVEL` で下調べの何が変わるかの記述は無い（grep で確かめた）。
- `SPO_DETAIL_LEVEL` を使うと書いてあるのは、document agent の §5.2（`agents/xddp-specout-document-agent.md` 158行）と、要約テンプレートの §5.2 の注記
  （`xddp-04-specout/templates/04_specout-summary-template.md` 196行）だけで、どちらもスクリプトが書く欄の話である。
- 要約テンプレートの §4.3・§4.4 の注記（同 100行・126行）は「`spo_detail` が `brief` のときは `full` でも生成されない」と書く。これは呼び出し元が `EFFECTIVE_DIAGRAM_LEVEL` を `standard` に下げた結果の説明で、
  下調べのエージェントが `brief` を知らなくても、渡される `SPECOUT_DIAGRAM_LEVEL` だけで同じ結果になる。

**下調べのエージェントに `SPO_DETAIL_LEVEL` を渡している箇所:**
- `ClaudeCode/.claude/skills/xddp-04-specout/SKILL.md` 304行（Step A-Prelim の起動。`PRELIM_MODE` は既定の `initial`）
- `ClaudeCode/.claude/skills/xddp-common/procedures/specout-finish.md` 95行（追加下調べ `PRELIM_MODE: additional`）
- `xddp-investigate` の依頼調査（`PRELIM_MODE: requested`）は「追加下調べ（手順4.3）と同じ値」を渡す（`xddp-investigate/SKILL.md` 183〜185行）ので、specout-finish.md を直せば合わせて変わる。
- `PRELIM_MODE: hypotheses` の起動（`xddp-04-specout/SKILL.md` 363行付近）は `SPO_DETAIL_LEVEL` を渡していない。

### 1.2 目的

下調べのエージェントが、意味の決まっていない `SPO_DETAIL_LEVEL` を手がかりに図を省かないようにする。§4 の図の規則は、渡された `SPECOUT_DIAGRAM_LEVEL` と `SPECOUT_SEQUENCE_LEVELS` だけで決まるようにする。

---

## 2. 変更対象ファイル

| ファイル | 変更種別 | 概要 |
|---|---|---|
| `ClaudeCode/.claude/agents/xddp-specout-prelim-agent.md` | 修正 | 入力の一覧から `SPO_DETAIL_LEVEL` を外す（3.1） |
| `ClaudeCode/.claude/skills/xddp-04-specout/SKILL.md` | 修正 | Step A-Prelim の起動の入力から外す。下調べの記載量の説明（163〜164行）を直す（3.2） |
| `ClaudeCode/.claude/skills/xddp-common/procedures/specout-finish.md` | 修正 | 追加下調べの起動の入力から外す（3.3） |
| `ClaudeCode/.claude/skills/xddp-04-specout/templates/04_specout-summary-template.md` | 修正 | §4.3・§4.4 の記録条件の注記を、渡される `SPECOUT_DIAGRAM_LEVEL` で決まると読める書き方にする（3.4） |

document agent（`xddp-specout-document-agent`）への `SPO_DETAIL_LEVEL`（specout-finish.md 192行）は変えない。

---

## 3. 変更内容

### 3.1. `agents/xddp-specout-prelim-agent.md`

**変更前（44行）:**
```
- `SPECOUT_DIAGRAM_LEVEL`, `SPECOUT_SEQUENCE_LEVELS`, `SPO_DETAIL_LEVEL`（initial・additional・requested）: 資料の記載量（呼び出し元が解決済みの値）
```

**変更後:**
```
- `SPECOUT_DIAGRAM_LEVEL`, `SPECOUT_SEQUENCE_LEVELS`（initial・additional・requested）: 資料の記載量（呼び出し元が CR プロファイルを反映して解決済みの値。資料の図〔モジュール資料の §3・§4、統合パスの §2.A… の図、SPO の §3〕の要否と粒度は、この2つの値と `module-documentation.md` の規則だけで決める）
```

**理由:** 入力から外すだけだと、要約テンプレートの §4.3・§4.4 の注記（「`spo_detail` が `brief` のときは…」）を読んだエージェントが、CR プロファイルを推し量ろうとしうる。
渡された2つの値だけで決めると書き、迷う余地を残さない。

### 3.2. `skills/xddp-04-specout/SKILL.md`

**変更前（163〜164行）:**
```
下調べ（Step A-Prelim）の調査範囲は CR プロファイルによらず同一である。下調べが書く資料の記載量は
`EFFECTIVE_DIAGRAM_LEVEL` / `EFFECTIVE_SEQUENCE_LEVELS` / `EFFECTIVE_SPO_DETAIL_LEVEL` に従う。
```

**変更後:**
```
下調べ（Step A-Prelim）の調査範囲は CR プロファイルによらず同一である。下調べが書く資料の記載量は
`EFFECTIVE_DIAGRAM_LEVEL` / `EFFECTIVE_SEQUENCE_LEVELS` に従う。
```

**変更前（Step A-Prelim の起動の入力。304行）:**
```
SPECOUT_SEQUENCE_LEVELS: {EFFECTIVE_SEQUENCE_LEVELS}
SPO_DETAIL_LEVEL: {EFFECTIVE_SPO_DETAIL_LEVEL}
USE_CASES_FILE: {USE_CASES_FILE[repo]}
```

**変更後:**
```
SPECOUT_SEQUENCE_LEVELS: {EFFECTIVE_SEQUENCE_LEVELS}
USE_CASES_FILE: {USE_CASES_FILE[repo]}
```

`EFFECTIVE_SPO_DETAIL_LEVEL` は「## Specout Finish」へ渡すので、Step 0 で求めるのはそのまま（`xddp-04-specout/SKILL.md` 116行・796行は変えない）。

### 3.3. `skills/xddp-common/procedures/specout-finish.md`

**変更前（追加下調べの起動の入力。94〜96行）:**
```
      SPECOUT_SEQUENCE_LEVELS: {EFFECTIVE_SEQUENCE_LEVELS}
      SPO_DETAIL_LEVEL: {EFFECTIVE_SPO_DETAIL_LEVEL}
      PRELIM_MODE: additional
```

**変更後:**
```
      SPECOUT_SEQUENCE_LEVELS: {EFFECTIVE_SEQUENCE_LEVELS}
      PRELIM_MODE: additional
```

Input の `EFFECTIVE_SPO_DETAIL_LEVEL`（14行）と、document agent への受け渡し（192行）、`--detail-level`（22〜23行）は変えない。

### 3.4. `skills/xddp-04-specout/templates/04_specout-summary-template.md`

**変更前（100行。126行も「データアクセスマトリクス」で同じ形）:**
```
> **記録条件:** モジュール SPO 調査でデータモデルが実際に判明した場合のみ記録する（`SPECOUT_DIAGRAM_LEVEL = full` が設定されている場合のみモジュール SPO でデータモデルが生成される。CR プロファイルの工程4a の `spo_detail` が `brief` のときは `full` でも生成されない）。
```

**変更後（126行も同じ形で「データアクセスマトリクス」）:**
```
> **記録条件:** モジュール SPO 調査でデータモデルが実際に判明した場合のみ記録する（渡された `SPECOUT_DIAGRAM_LEVEL` が `full` の場合のみモジュール SPO でデータモデルが生成される。CR プロファイルの反映は呼び出し元が済ませている）。
```

**理由:** 下調べのエージェントはこのテンプレートを読む（`SUMMARY_TEMPLATE`）。今の書き方は、エージェントが CR プロファイルを自分で推し量る前提に読める（1.1 の思考の記録が引いている）。
渡された値だけで決まると読める書き方にし、3.1 と合わせる。CR プロファイルの具体的な値（`spo_detail`・`brief`）は書かず、エージェントがプロファイルを推し量るきっかけを残さない。`README.md` 299・300行の同じ説明は、人向けの呼び出し元の扱いの説明として正しいので変えない。

---

## 4. 影響範囲

- 影響するスキル・コマンド: `/xddp-04-specout`（下調べ・追加下調べ）、`/xddp-investigate`（依頼調査）、`/xddp-05-arch`（Step C で「## Specout Finish」を apply する場合の追加下調べ）。
- 影響する工程: 工程4a。`SPO_DETAIL` が `full` の CR では、下調べの入力が1行減るだけで、図の規則は変わらない。
  `brief`（組み込みの `quick` 等）の CR では、PAD 等の図の判断が `SPECOUT_DIAGRAM_LEVEL`（`standard`）の規則どおりになる。
- smoke: `PROFILE=quick` の工程4 で、`rules` の PAD が作られる見込みが上がる。LLM の判断なので確実ではない（PAD の検査は advisory）。
  1.1 の思考の記録は「not complex enough」も理由に挙げているので、`standard` の「複雑なロジックがあるモジュールだけ」の判断で省かれる可能性は残る。
  advisory がまた出たら、エージェントの記録の理由を見て、`module-documentation.md`「### Section 4（モジュール内ダイアグラム）の生成範囲」の「複雑なロジック」の書き方か、seed の `rules/batch.py` の入れ子の深さを見直す候補にする。
- 要約テンプレート（3.4）: 注記の文だけを変え、記録の条件そのもの（実効値が `full` のときだけ）は変わらない。
- refcheck の検査B（起動の入力とエージェントの入力の一覧の照合）: 起動側とエージェント側の両方から外すので、整合は保たれる見込み。`make test` で確かめる。
- 後方互換性: 考えない（CLAUDE.md）。

---

## 5. 確認項目

- [x] `make test` が緑（refcheck errors=0・warnings=2。warning は変更していない `invoke-reviewer.md` の検査B のもので、検査I の warning は無い）
- [x] `grep -rn "SPO_DETAIL_LEVEL" ClaudeCode/.claude` で次を確かめる（行番号は実装で前後しうるので、ファイルと箇所で見る）:
  - `agents/xddp-specout-prelim-agent.md` は 0 件
  - `xddp-04-specout/SKILL.md` の Step A-Prelim の起動ブロックと、`specout-finish.md` の手順4.3（追加下調べ）の起動ブロックに `SPO_DETAIL_LEVEL` の行が無い
  - 残るのは次だけ: `agents/xddp-specout-document-agent.md`（入力の一覧・§5.2 の説明）、`xddp-04-specout/SKILL.md`（Step 0 の受け取り・「## Specout Finish」への受け渡し）、
    `xddp-05-arch/SKILL.md`・`xddp-investigate/SKILL.md`（受け取り・「## Specout Finish」への受け渡し）、`specout-finish.md`（Input・`--detail-level`・document agent の起動）、
    要約テンプレートの §5.2 の注記、`specout-doc-levels.md`
- [x] 要約テンプレートの §4.3・§4.4 の注記が 3.4 の形になっている
- [x] `README.md` の変更は不要であること（299・300行は呼び出し元の扱いの説明で、変更後も正しい）
- [ ] ユーザー: `make smoke-full PHASE=04 PROFILE=quick`（`--update-golden`）で、PAD の advisory が出ないこと（出たら、エージェントの記録で理由を見る）
- [x] 特定ドメインへの偏りが無いか

---

## 6. レビュー

AIレビュー結果: [plans/review/PLAN-20261217-prelim-drop-spo-detail-level-review.md](review/PLAN-20261217-prelim-drop-spo-detail-level-review.md)（1回目: 🟡2件・🔵3件、2回目: 🟡1件・🔵1件。すべて反映。3回目: 合格・新しい指摘なし）

---

## 7. 承認

| 項目 | 内容 |
|---|---|
| 承認者 | ユーザー |
| 承認日 | 2026-12-17 |
| 備考 | 2026-12-17 実装完了。smoke（`make smoke-full PHASE=04 PROFILE=quick`）はユーザーが実施 |
