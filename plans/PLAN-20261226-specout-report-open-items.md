# PLAN-20261226-specout-report-open-items

作成日: 2026-12-26  
ステータス: **取り下げ**（測定に合格せず、変更は PLAN-20261226-crs-open-items-file に統合）

---

## 1. 背景・目的

工程4 の完了の報告に、CRS の未決の一覧と案内が必ず出るようにする。

### 1.1. 起きたこと（工程3・4 の評価。CR-2026-910、2026-12-26、モデルは Haiku）

- 工程4 の完了の報告に、未決の一覧も `/xddp-revise {CR} req` で反映できるという案内も出なかった（観点 A3）。CRS には未決が20件残っていた（「5. 未決事項」の Q1〜Q10 と、ステータスが未決・要検討の UR・SR・SP が10件。`crs_open_items.py list` の `open_count`）
  （報告は `~/xddp-eval/views-20261225/rest-s4a-6.txt`、CRS は同 `snaps/s4a-6/cr/03_change-requirements/CRS-CR-2026-910.md`）。
- 工程3 のゲートでは、未決を調べるスクリプトは実行されたが、一覧が縮められた。1回は件数だけ（`rest-s3a-1.txt:35`）、もう1回は「5. 未決事項」の題名だけで、残りの10件（UR・SR・SP）が出なかった（`rest-s3b-2.txt`）。

### 1.2. 原因

- 一覧を出す手順は、`xddp-04-specout/SKILL.md` の最後の「## Step E: Report in Japanese」の、さらに末尾近くにある。
- 評価では Step E の手順が全体として使われなかった。最後のターンの実行は Step B・C・C5・D までで、Step E にある読み取り（`run-list`、`digest.md`、`check-open-items.md` 等）は1つも無い（`logs/s4a-6.jsonl`）。報告には、未決の一覧のほか、影響仮説の件数・波紋調査の一覧・判定エンジンも無い。
- 手順の本文は文脈から消えていない。セッションの記録に圧縮は無く、Step E まで含む本文（約10万字）は最初のターンに読み込まれている。長い手順の最後の「報告」だけが、読み返されずに書かれたと考えられる（推測。モデルの内部は確かめられない）。
- 同じターンで Read を求める共通の手順のファイルのうち、`human-review-gate.md` と `regenerate-crs-excel.md` は一部の行が読まれたが、Step B の `propagate-crs-changes.md` は読まれず、そのスクリプトも実行されていない。別ファイルにした手順も、飛ばされることがある。
- Step C5・D のスクリプトのうち、`fit-check` と progress.md の更新は実行されたが、C5 の `run-list` と D の手順1（`xddp_resume.py status` で報告に使う値を読む）は飛ばされた。独立した Step に置けば必ず実行されるとは言えない。
- 工程3 で縮められた原因は分からない。`human-review-gate.md` の手順2 は、一覧（`INTRO_NOTE`）を含む全行を出すことを既に求めており、それでも縮められた。

### 1.3. 範囲外

- Step E の報告の項目を減らすこと。
- 報告や一覧をスクリプトが出力する形にすること。3章の直しの効果を測り、合格しなかったときに検討する（5章）。
- `/xddp-status` の表示。未決は件数と ID だけを示す作りで、変えない。

---

## 2. 変更対象ファイル

| ファイル | 変更種別 | 概要 |
|---|---|---|
| `ClaudeCode/.claude/skills/xddp-04-specout/completion-report.md` | 追加 | 「## Step E」の報告の手順の本文を移す。未決の一覧を先頭の項目にする |
| `ClaudeCode/.claude/skills/xddp-04-specout/SKILL.md` | 修正 | Step D の前に未決の確認の Step を足す。Step E は、上のファイルを読んで報告する、だけにする |
| `ClaudeCode/.claude/skills/xddp-common/procedures/check-open-items.md` | 修正 | 一覧を縮めずに示すことを書く |

---

## 3. 変更内容

### 3.1. `xddp-04-specout/SKILL.md`

#### (1) 「## Step C5」と「## Step D」の間に Step を足す

**変更前:** 無し（未決の確認は Step E の末尾近くにある）。

**変更後:**
```
## Step C6: Check Open Items

Read `~/.claude/skills/xddp-common/procedures/check-open-items.md`, apply "## Check Open Items" with:
  CRS_FILE: {CR_PATH}/03_change-requirements/CRS-{CR}.md
  ON_ERROR: continue
→ let `OPEN_COUNT`, `OPEN_ITEMS_NOTE`, `OPEN_IDS`（Step E の報告で示す）.
```

#### (2) 「## Step E: Report in Japanese」

**変更前:** 報告の手順の本文（約50行）がこの節にある。未決の確認と一覧の表示は、末尾の「直した後の戻り方」の直前にある。

**変更後:** 節の本文を次だけにする。
```
## Step E: Report in Japanese

報告を書く前に、必ず `~/.claude/skills/xddp-04-specout/completion-report.md` を Read し、「## Completion Report」を apply する。変数はこのスキルの値をそのまま使う。
```

### 3.1.1. `xddp-04-specout/completion-report.md`（新規）

フロントマターなし。見出し「# xddp-04-specout 完了の報告」と、このスキル専用であること・本文の「Step B」「Step D」等は `SKILL.md` の手順を指すことの blockquote、「## Completion Report」の節を書く。節の中身は、今の Step E の本文を次の2点だけ変えて移す。

- 先頭の「Report: repos investigated, …」の行の直後に、次を置く:
  ```
  Step C6 の `OPEN_ITEMS_NOTE` が空でなければそのまま示し、`OPEN_COUNT` が 1 以上なら次の1行を添える（答えは待たない）:
  > 母体調査の結果で決められるものは、次の工程の前に `/xddp-revise {CR} req` で反映できます。
  ```
- 末尾近くにある「Read `~/.claude/skills/xddp-common/procedures/check-open-items.md` …」から上の案内の1行までの段落を消す。

**理由:**
- 報告を書く直前に、手順の本文を必ず読ませるため。`SKILL.md` の Step E を読み直させる形では届かない。Step E は約1430行のファイルの末尾にあり、範囲を指定しない Read は先頭の 25,000 トークンまでしか返さない。
- 評価では、その場で Read する手順のファイルに、使われたものも飛ばされたものもある（1.2）。必ず効くとは言えないので、5章で測る。
- Step C6 を分けて置くのは、Step E が飛ばされても、一覧が報告の直前に手元に出ているようにするため。C5・D の一部は飛ばされているので、必ず効くとは言えない。効果は5章で測る。
- 工程4b の CRS の更新は Step B で終わり、Step C6 から報告までに CRS は変わらない。一覧は古くならない。

### 3.2. `check-open-items.md` の「## Check Open Items」

**変更前（Process の最後）:**
```
4. Return `OPEN_COUNT`, `OPEN_ITEMS_NOTE`, `OPEN_IDS`.
```

**変更後:**
```
4. Return `OPEN_COUNT`, `OPEN_ITEMS_NOTE`, `OPEN_IDS`.

`OPEN_ITEMS_NOTE` を人に示すときは、全件をそのまま示す。件数だけ・主なものだけ・ファイルの参照だけに縮めない。
```

**理由:** 人が、ファイルを開かずに何が決まっていないかを確かめられるようにするため。`human-review-gate.md` に同じ趣旨の指示があっても縮められたので、これで直るかは分からない。一覧を作る手順のその場に書いて、5章で測る。

---

## 4. 影響範囲

- 影響するスキル・コマンド: `/xddp-04-specout`。3.2 は `/xddp-03-req`・`/xddp-05-arch`・`/xddp-06-design`・`/xddp-07-code` の一覧の表示にも及ぶ
- 影響する工程: 3・4・5・6・7。成果物と progress.md の内容は変わらない
- 途中で止まったとき: Step C6 はファイルを書かないので、再開の記録は足さない。工程4a が ✅ になる前に止まれば、再実行で Step C5 と同じくもう一度行われる
- 変えなくてよいもの:
  - `SKILL.md`・ADR-0019・0023・0040 にある「Step E」への参照: Step E の節は残る
  - ADR-0056: 「工程4 の完了の報告での一覧だけを足す。答えは待たない」という判断は変わらない
  - README.md: `crs_open_items.py` の呼び出し元（`/xddp-04-specout` の完了の報告）は変わらない
- 後方互換性: 考慮不要

---

## 5. 確認項目

- [ ] 「## Check Open Items」の呼び出しが、工程4 では Step C6 の1か所だけになる
- [ ] 移した報告の手順が、3.1.1 の2点を除いて元の文と同じ（差分で確かめる）
- [ ] README.md の「ファイル構成」・エージェントの表に、足したファイルを書く必要が無いことを確かめる
- [ ] `make test` が緑
- [ ] CLAUDE.md の記述と整合（実行時ファイルに経緯を書かない・行番号で参照しない）
- [ ] 特定ドメインへの偏りがない

Haiku での測定（`snaps/s4a-5/cr` の写し＝工程4a の人レビュー待ちから、新しいセッションで `/xddp-04-specout CR-2026-910`、続けて「レビュー完了」）:

- [ ] 修正前の文面で2回、修正後の文面で3回行い、次を数えて比べる
  - 報告に未決の全件（完了時の CRS の `open_count` と照合。s4a-5 の写しでは、工程4b の前で19件）と案内の1行が出て、答えを待たずに終わる
  - Step E の他の項目（影響仮説の件数、波紋調査の一覧、判定エンジン）が出る
- [ ] 合格は、修正後の3回とも、未決の全件と案内の1行が出ること。Step E の他の項目は、出た回数を記録する
- [ ] 未決が0件の CRS では、一覧も案内も出ない（写しの CRS の未決を消して1回）
- [ ] 工程3 のゲートで一覧が縮められない（修正後に2回。合格の条件には含めず、結果を記録する）

合格しなかったときは、コミットせずに結果を報告し、一覧をスクリプトが出力する形（例: 工程4a を ✅ にする更新の出力に一覧を含める）を別のプランにする。工程3 で縮められたときも、3.2 は残して、次の案を同じプランで扱う。

新しいセッションでは文脈が短いので、修正前でも一覧が出ることがある。その場合、この測定では直ったと言えないと報告し、工程4a の最初から通して確かめる。

`make smoke-full PHASE=04` はユーザーが実施する。

---

## 6. レビュー

AIレビュー結果: [plans/review/PLAN-20261226-specout-report-open-items-review.md](review/PLAN-20261226-specout-report-open-items-review.md)

---

## 7. 承認

| 項目 | 内容 |
|---|---|
| 承認者 | ユーザー（チャットで「A3のプランを承認するので、実装とHaikuでの測定まで進めて」と指示） |
| 承認日 | 2026-12-26 |
| 備考 | 測定（2026-12-26、Haiku）は不合格。未決の全件と案内の1行が出たのは、直す前 0/2（22件中8件・案内なし、21件中11件・案内あり）、直した後 2/3（20件中20件・案内ありが2回、残り1回は ID と「Q1〜Q11」だけに縮められ、案内なし）。不合格の1回も、足した手順のファイルは両方読まれ、`crs_open_items.py` も実行されていた。Step E の他の項目が出た回数（直した後の3回）: 影響仮説 3、波紋調査 3、判定エンジン 1、検証スイープ 1。利用上限で報告の前に止まった2回は数えず、新しい写しでやり直した。未決0件と工程3 のゲートの測定は未実施。5章のとおりコミットしない |
