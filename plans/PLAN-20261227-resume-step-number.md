# PLAN-20261227-resume-step-number

作成日: 2026-12-27  
ステータス: **実装完了**

---

## 1. 背景・目的

工程6 の CRS への反映（`crs-feedback`）と TM の作成（`tm`）の記録が、読まれないファイル（`.step-resume-6b.json`）に書かれることがある。書き先を間違えないようにする。

### 1.1. 起きたこと

評価 `s6-5`〜`s6-8`（Haiku、CR-2026-910。`~/xddp-eval/views-20261225/`）のログと写しで調べた。1つの流れの続きなので、起きたのは1回と数える。

1. `s6-5`: AI が `xddp_resume.py begin --step 6b --unit crs-feedback` を実行し、「再開の記録がありません。先に init を実行してください」で失敗した。
2. AI は案内どおりに `init --step 6b` を実行し、`.step-resume-6b.json` ができた。以後の `crs-feedback`・`tm` はそこに書かれた。
3. 正しい書き先 `.step-resume-6a.json` には、この2つの単位が無い。

### 1.2. 原因

- **手順書がまぎらわしい。** `xddp-06-design/SKILL.md` の「## Step C」「## Step C'」は、進捗表の更新に `STEP_NUM: 6b` を使う。記録のほうは「`begin` する」としか書いておらず、`resume-units.md` のコマンドは `--step {STEP_NUM}` である。記録の工程番号が 6a だという説明は、この2つの節に無い。
- **スクリプトが間違った番号を受け付ける。** `init` は、再開の対象でない工程（6b）でも記録を作る。失敗の案内も、番号の間違いでなく `init` を勧める。

### 1.3. 起きうる影響

手順書とスクリプトから分かること。この評価で実際に作業のやり直しや報告の抜けが起きたかは、確かめていない（`s6-6` では、AI が 6b の記録を自分で見つけて読んでいる）。

- Step C・C' の途中で止まると、再開は `.step-resume-6a.json` だけを読むので、済んだ反映・TM の作成をもう一度行う。
- Step E は `crs-feedback` の残した値（削除・追加・書き換えた要素、派生の注記）を 6a の記録から読んで報告する。再開した実行では、その値が報告から落ちることがある。
- 「取り消す範囲」の `crs-feedback`・`tm` は 6a の記録だけに効くので、6b に書いた記録は取り消されない。
- 6b のファイルは、工程が終わっても消えない（`s6-8`・`s7-1`〜`s7-3` に残っている）。

### 1.4. 同じ問題が起きうるところ

| 場所 | 状況 |
|---|---|
| 工程4 の `crs-update`（`xddp-04-specout/SKILL.md`「## Step B」） | 同じ書き方（進捗表は 4a と 4b の両方、記録は番号なし）。間違えた例は見つかっていない |
| 工程7 の `verify:{repo}`・`verify:cross`（`xddp-07-code/SKILL.md`「## Step B」「## Step B-cross」） | 同じ書き方（進捗表は 7 と 8 の両方、記録は番号なし）。工程7 の記録のある写しが無く、間違えるかは確認できていない |
| 工程2 | 工程3 と続けて行う経路で `STEP_NUM: 3` も使うが、その後に記録する単位は無いので起きない |
| 工程3・5・9 | 1つの工程番号だけを使うので起きない |

---

## 2. 変更対象ファイル

| ファイル | 変更種別 | 概要 |
|---|---|---|
| `ClaudeCode/.claude/skills/xddp-common/scripts/xddp_resume.py` | 修正 | 4b・6b・8 を 4a・6a・7 の記録として扱う。冒頭の説明 |
| `ClaudeCode/.claude/skills/xddp-06-design/SKILL.md` | 修正 | Step C・C'・E に、記録の工程番号を書く |
| `ClaudeCode/.claude/skills/xddp-04-specout/SKILL.md` | 修正 | Step B・Step D に、記録の工程番号を書く |
| `ClaudeCode/.claude/skills/xddp-07-code/SKILL.md` | 修正 | Step B・Step B-cross・Step C に、記録の工程番号を書く |
| `ClaudeCode/.claude/skills/xddp-common/procedures/resume-units.md` | 修正 | 4b・6b・8 の作業も 4a・6a・7 に記録すると書く |
| `ClaudeCode/.claude/skills/xddp-common/scripts/tests/test_xddp_resume.py` | 修正 | テスト |
| `docs/adr/ADR-0055-step-entry-and-resume.md` | 修正 | 判断の理由 |

---

## 3. 変更内容

### 3.1. スクリプト（`xddp_resume.py` の `main`）

- 変更前: `--step` の値をそのまま使い、`.step-resume-{値}.json` を読み書きする。
- 変更後: `4b` は `4a`、`6b` は `6a`、`8` は `7` に読み替える。

| サブコマンド | 4b・6b・8 を渡されたとき |
|---|---|
| `init`・`clear` | 何もせず、終了コード 2 で「工程6b の作業は工程6a の記録に残します。工程6a の記録を作り直す・消すときだけ、--step 6a で実行してください」と出す |
| ほか（`digest` を除く） | 読み替えて実行し、stderr に「⚠️ 工程6b の作業は工程6a の記録に残します（--step 6a として実行しました）」と出す |

- `init`・`clear` を止めるのは、読み替えると、6a の記録（CHD の作成やレビュー）をすべて消してしまうため。4b・6b・8 の `clear` を使う手順は無い（工程8 の差し戻しは `clear --step 7`。`xddp-08-verify/SKILL.md`）。
- ほかを止めずに読み替えるのは、止めても AI がやり直さなければ記録が漏れるため。これらの作業の記録は 4a・6a・7 に残すと決まっているので、読み替えても意味は変わらない。
- 読み替えた先に記録が無い・壊れているときは、今の案内（「先に init を実行してください」）に「（--step 6a）」と正しい番号を足す。
- PLAN-20261227-arch-design-resume-record が足す `recover` も「ほか」に入る。
- `digest` には `--step` が無いので、対象にしない。ほかの値（`1`・`10` 等）は今のまま変えない。
- 冒頭の説明（docstring）に、読み替えと、`init`・`clear` を止めることを書く。

### 3.2. 手順書

| 場所 | 変更前 | 変更後 |
|---|---|---|
| `xddp-06-design/SKILL.md`「## Step C」 | 単位 `crs-feedback`。`done` なら、この Step をすべて飛ばす。 | 単位 `crs-feedback`（記録は `--step 6a`。進捗表の 6b とは別）。`done` なら、この Step をすべて飛ばす。 |
| 同「## Step C'」 | 単位 `tm`。`done` なら、この Step をすべて飛ばす。 | 単位 `tm`（記録は `--step 6a`）。`done` なら、この Step をすべて飛ばす。 |
| `xddp-04-specout/SKILL.md`「## Step B」 | 単位 `crs-update`。`done` なら、 | 単位 `crs-update`（記録は `--step 4a`。進捗表の 4b とは別）。`done` なら、 |
| `xddp-06-design/SKILL.md`「## Step E」 | 先に `xddp_resume.py status` の `notes` から | 先に `xddp_resume.py status`（`--step 6a`）の `notes` から |
| `xddp-04-specout/SKILL.md`「## Step D」の手順1 | `xddp_resume.py status` の `notes` から `crs-update` | `xddp_resume.py status`（`--step 4a`）の `notes` から `crs-update` |
| `xddp-07-code/SKILL.md`「## Step B」 | 単位 `verify:{repo}`。検証の前に | 単位 `verify:{repo}`（記録は `--step 7`。進捗表の 8 とは別）。検証の前に |
| 同「## Step B-cross」 | 単位 `verify:cross`。Let | 単位 `verify:cross`（記録は `--step 7`）。Let |
| 同「## Step C」の `propagation` を読む行 | 先に `xddp_resume.py status` の `notes` から `propagation` | 先に `xddp_resume.py status`（`--step 7`）の `notes` から `propagation` |
| `resume-units.md`（`CR_PATH`・`STEP_NUM` の説明の行） | 「## Step Entry」に渡した値・返った値。 | 「## Step Entry」に渡した値・返った値。記録に使う `STEP_NUM` は、進捗表の 4b・6b・8 の更新や、共通プロシージャに `STEP_NUM: 4b`・`6b` を渡す手順の中でも変えない（工程4 は 4a、工程6 は 6a、工程7 は 7）。 |

### 3.3. ADR-0055 の追記

- 1つの再開の記録が、進捗表の2つの工程（4a・4b、6a・6b、7・8）を受け持つ。番号を間違えても記録が漏れないように、スクリプトが読み替える。
- `init`・`clear` は読み替えずに止める。正しい記録を消さないため。
- 選ばなかった案: 番号の間違いをすべてエラーにする。やり直しを AI に頼ることになり、飛ばされると漏れるため。

---

## 4. 影響範囲

- 影響するスキル: `/xddp-04-specout`・`/xddp-06-design`・`/xddp-07-code`。
- 後方互換性: 記録の形式は変えない。すでにある `.step-resume-6b.json` は読まず、消しもしない。そのファイルに記録がある途中の CR では、決まりの上では Step C からやり直しになる（今と同じ）。今は `status --step 6b` で中を読めるが、変更後は 6a の記録が返る。
- `xddp_progress.py` は `xddp_resume.py` の関数を直接呼ぶので、`entry --step 6b` の動きは変わらない。
- 並行する作業: PLAN-20261227-arch-design-resume-record と、`xddp_resume.py`・`resume-units.md`・テスト・ADR が重なる。どちらが先でも実装できるが、変更の大きいそちらを先に行い、このプランは後の版に合わせる（2026-12-27、ユーザーの了解）。

---

## 5. 確認項目

### 5.1. 実装のとき（0 トークン）

- [x] `begin`・`done`・`drop`・`status`・`refresh`・`backup`・`recover` に 4b・6b・8 を渡すと、4a・6a・7 の記録に働き、⚠️ が出る。`.step-resume-6b.json` 等はできない
- [x] `init`・`clear` に 4b・6b・8 を渡すと終了コード 2 で止まり、4a・6a・7 の記録は変わらない
- [x] 読み替えた先に記録が無いとき、案内に正しい番号が出る
- [x] `digest` と、4a・6a・7 とほかの工程では、出力も stderr も今と同じ
- [x] `s6-5` で実行されたコマンドの並び（`backup` → `begin` → `done` → `tm` の `begin`・`done`）を写しで再現し、6a の記録に2つの単位が残る
- [x] `make test` が緑
- [x] CLAUDE.md・README・ADR の記述と合う。特定ドメインへの偏りがない

結果（2026-12-27）: 全テスト 2342 件が成功、`refcheck` は errors=0（warnings=2 は以前からのもの）。`s6-5` の並びは、その始めの状態にあたる写し `s6-4` のコピーで再現した（間違いの元になった `init --step 6b` も含む。終了コード 2 で止まる）。

### 5.2. 動作（トークンを使う）

行わない。CLAUDE.md は、工程の振る舞いを変えたら `make smoke-full PHASE=NN` で確かめるよう求めているが、このプランは例外とする。変えるのは記録の書き先だけで、間違った番号を渡しても正しく記録されることは 5.1 で確かめられるため。

---

## 6. レビュー

AIレビュー結果: [PLAN-20261227-resume-step-number-review.md](review/PLAN-20261227-resume-step-number-review.md)

---

## 7. 承認

| 項目 | 内容 |
|---|---|
| 承認者 | ユーザー（チャットで「AI レビューに合格したら実装」と承認） |
| 承認日 | 2026-12-27 |
| 備考 | AI レビューは3回目で合格。コミット・`main` へのマージ・プッシュは、別にユーザーの承認を得た（2026-12-27） |
