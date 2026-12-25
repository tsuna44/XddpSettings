# PLAN-20261223-fullrun-fixture-alignment

作成日: 2026-12-23  
ステータス: **承認済み**（2026-12-25 に人が承認。1.3 の D1 は 2026-12-23 に人が (b) に、D2 は 2026-12-25 に人が (a) に決定。AI レビューの結果は6節）

---

## 1. 背景・目的

通し評価（CR-2026-910）の F-04 に対応する（出どころ: `~/xddp-eval/fullrun-20261220/FINDINGS.md`）。
通し評価の固定の要求書が、実装・テストまで通す手順と矛盾し、毎回同じ問いと 🔴 の指摘を生む。ツール本体（`ClaudeCode/.claude/`）は変えない。

### 1.1. 調査結果

| 事実 | 根拠 |
|---|---|
| 要求書の3節に「後方互換性は問わない」「合成要求であり、実際の機能追加を意図しない」とある | `test-fixtures/scratch-workspace/xddp-fullrun-req.md` 30・31 行 |
| 手順はコーディング・テスト実行・クローズまで含む | `docs/xddp-tool-verification-checklist.md`「## 3. フルパイプライン実行手順」 |
| この2行が、CR-2026-910 の ANA §3 #8・#9 の問いと、レビューの 🔴 #10 の出どころになった | CR-2026-910 の `02_analysis/ANA-CR-2026-910.md` §3、`02_analysis/review/02_analysis-review.md` #10 |
| 要求書は「要求内容自体は更新しない（再現性を優先する）」とする | 同要求書 11〜13 行 |
| フィクスチャの母体は repo ごとに2ファイルだけのダミー。評価では合成コード（device-svc 10・notify-svc 9 モジュール、テスト付き）に置き換えた | `test-fixtures/scratch-workspace/{device-svc,notify-svc}/src/`、`~/xddp-eval/fullrun-20261220/EVAL-NOTES.md` |
| CR-2026-900〜903 と `baseline_docs/` に出てくる両 repo のモジュールは12個（ファイル名）。合成コードには12個ともあり、ダミーには4個だけある | `test-fixtures/scratch-workspace/{xddp,baseline_docs}` を `.py` の名前で grep し、評価のワークスペースの `src/` と比べた |
| 参照されている関数・定数のうち、置き換えで無くなるのは `read_sensor()` だけ（合成コードでは `SensorReader.read`）。`dispatch()`・`get_targets()` は合成コードにだけある。`register_device()`・`generate()`・`THRESHOLD_HIGH`・`add_label`・`remove_label` はどちらにも無い | 同じ2フォルダの `関数名()` と `ファイル:名前` の表記等から名前を拾い、ダミーと合成コードの `.py` を単語単位で grep した（2026-12-25）。文章だけで触れた名前は拾えていない可能性がある |
| CR-2026-901〜903 のフォルダには `.py` への参照が無い。関数・定数を参照するのは CR-2026-900 とその昇格先の資料 | `test-fixtures/scratch-workspace/xddp/CR-2026-90{1,2,3}/` を `.py` で grep した |
| 工程11 が「母体に無い」として廃止候補に挙げるモジュールは、ダミーで8件（device-svc 4・notify-svc 4）、合成コードで0件 | フィクスチャの写しを置き換えの前後で2つ作り、CR-2026-900 に `spec_version_delta.py sources` を実行した（2026-12-25） |
| 同じ実行で、CR-2026-900 の SPO のモジュール資料は、前後とも0件と読まれた（フォルダには12件ある）。置き換えとは関係なく、工程11 の回帰では SPO からのモジュール仕様の生成を確かめられない | 同上の出力の `modules` |
| 0件になる原因は、今のツールとの形式の違い。(1) 台帳 `work/documented-files.md` が無い、(2) 資料の置き方が `modules/{名前}/SPO-….md` で、今の `modules/{名前}-spo.md` と違う、(3) `src/` 直下のファイル1つを1モジュールとしているが、今のツールは同じディレクトリに複数のモジュール名を付けられない | `ClaudeCode/.claude/skills/xddp-04-specout/scripts/specout_bfs.py` の `module_docs`・`_check_ledger`、同 `module-documentation.md`「## モジュールの決め方」。写しで (2) だけ直すと0件のまま、(1) も足すと (3) の整合違反で終了コード1になった（2026-12-25） |
| CR-2026-903 には工程11 の基準（`.latest-specs-baseline.json`）が無く、`/xddp-close` は Step C0-3 で止まる | `test-fixtures/scratch-workspace/xddp/CR-2026-903/`、`ClaudeCode/.claude/skills/xddp-close/SKILL.md` 306〜308行 |
| CR-2026-903 に基準を足すと、close のスクリプト部分は動く。Step C0-3 は終了コード0。昇格（`promote.py run`）は、通常は全件成功、`baseline_docs/notify-svc` をファイルでふさぐと notify-svc だけ失敗になる。スキル全体（LLM の部分）は動かしていない | 写しに 3.5 の基準を足し、`promote.py sync-baseline`・`promote.py run` を実行した（2026-12-25） |
| 合成コードのテストは通る（device-svc 15件・notify-svc 12件） | 3.2 のコミットを一時フォルダに取り出し、`python3 -m unittest discover -s tests -t .` を実行した（2026-12-25） |
| 要求書の冒頭のコマンド名が古い（`/xddp.01.init`・`/xddp.close`） | 同要求書 12 行 |

### 1.2. 方針

F-04 への対応に加え、調査で見つかった CR-2026-903 の基準の不足も直す（2026-12-25 に人が承認）。CR-2026-900 の形式の違いは別のプランで扱う（4節）。

要求（1・2節）は変えない。要求の扱いを述べた3節だけを、手順と合わせて1回だけ直し、直した日を残す。

### 1.3. 人が決めること

| # | 論点 | 案 | 推奨 |
|---|---|---|---|
| D1 | フィクスチャの母体 | (a) ダミーのまま／(b) 評価で使った合成コードに置き換える | **(b)**【2026-12-23 人が決定】。ダミーでは工程4a・7・10 の動きを確かめられない。ただし同じフィクスチャを CR-2026-900〜903 の回帰も使うので、4節の確認を条件にする |
| D2 | D1 の条件（4節）。もとの条件は「参照先の関数が1つでも無くなれば (b) をやめる」で、`read_sensor()` が無くなるため、このままでは (b) を実施できない | (a) 条件を「CR-2026-900 の回帰で、置き換えた後だけエラーで止まるか、置き換えた後だけ仕様のファイルが欠けるなら、(b) をやめる」に改め、名前の食い違いは README に書いて許容する／(b) 合成コードに `read_sensor()` を足す／(c) 元の条件を守り、別のフィクスチャにする | **(a)**【2026-12-25 人が決定】。参照の食い違いは今のダミーにも既にある。(b) は、評価で使った母体と違うものになり、使われない関数が母体調査の雑音になる。3・4・5節は (a) に沿って書いた |

---

## 2. 変更対象ファイル

| ファイル | 変更種別 | 概要 |
|---|---|---|
| `test-fixtures/scratch-workspace/xddp-fullrun-req.md` | 修正 | 版数、冒頭の注記、3節（3.1） |
| `test-fixtures/scratch-workspace/device-svc/`・`notify-svc/` | 置き換え | 合成コードとテスト。`.git` は含めない（3.2） |
| `test-fixtures/scratch-workspace/README.md` | 修正 | 母体の構成、実行の準備、参照の食い違い、古いコマンド名（3.3） |
| `test-fixtures/scratch-workspace/xddp/CR-2026-903/.latest-specs-baseline.json` | 追加 | 工程11 の基準（3.5） |
| `docs/xddp-tool-verification-checklist.md` | 修正 | 1節の実行する場所、3節の対象フィクスチャ・入力要求書・実行後の扱い（3.4） |

---

## 3. 変更内容

### 3.1. `xddp-fullrun-req.md`

**変更前（6行）:**
```
**版数：** 0.1
```
**変更後:**
```
**版数：** 0.2
```

**変更前（10〜13行）:**
```
> このファイルは [docs/xddp-tool-verification-checklist.md](../../docs/xddp-tool-verification-checklist.md)
> の「フルパイプライン実行手順」専用の固定入力です。XDDPツール（スキル・エージェント）を
> 修正した際の `/xddp.01.init` 〜 `/xddp.close` 通し実行確認に毎回同じ内容で使うため、
> 要求内容自体は更新しないこと（再現性を優先する）。
```
**変更後:**
```
> このファイルは [docs/xddp-tool-verification-checklist.md](../../docs/xddp-tool-verification-checklist.md)
> の「フルパイプライン実行手順」専用の固定入力です。XDDPツール（スキル・エージェント）を
> 修正した際の `/xddp-01-init` 〜 `/xddp-close` 通し実行確認に毎回同じ内容で使うため、
> 要求内容自体は更新しないこと（再現性を優先する）。
> 0.2版（YYYY-MM-DD）で、3節の扱いの注記だけを手順に合わせて直した。1・2節の要求は 0.1版から変えていない。
```
`YYYY-MM-DD` は、このファイルを直した日（実装した日）に置き換える。

**変更前（30・31行）:**
```
- 既存の送信・受信インタフェースの後方互換性は問わない（本フィクスチャでの確認に限り許容）
- 本要求はXDDPツールのフルパイプライン動作確認のための合成要求であり、実際の機能追加を意図しない
```
**変更後:**
```
- 付帯情報を持たない旧形式のデータを受信しても、`notify-svc` の処理が止まらないこと（既定値を補完する）。`device-svc` と `notify-svc` を同時にデプロイすることは前提にしない。それ以外の後方互換性は問わない
- 本要求はXDDPツールの動作確認のための合成要求だが、CR としては通常どおり扱い、実装・テストまで行う
```

**理由:**
- 1行目は、CR-2026-910 で人が答えた内容（ANA §3 #8 の解釈A）と同じにし、毎回同じ問いが出ないようにする
- 2行目は、ANA §3 #9 の回答（解釈B: 実際の CR として扱い、実装とテストまで行う）に合わせ、コーディング・テストまで通す手順との矛盾を無くす
- 注記は、「要求内容自体は更新しない」という決まりを残したまま、何を直したかが分かるようにする

既定値・不正な値の範囲等のあいまいさは残す。工程2 が曖昧点を見つけて尋ねる動きを、この入力で確かめているため。

### 3.2. 母体の置き換え

`~/xddp-eval/fullrun-20261220/` の各 repo の、次のコミットの内容を写す。作業ツリーからは写さない。

| repo | コミット | 写すファイル |
|---|---|---|
| `device-svc` | `1b6b6aac73a7bb914a8954dd68f4032aacdb88ec` | `.gitignore`、`README.md`、`src/`（10ファイル）、`tests/`（6ファイル） |
| `notify-svc` | `f7b1691be1c93a67c3291279f3279bcc175107c8` | `.gitignore`、`README.md`、`src/`（9ファイル）、`tests/`（6ファイル） |

XddpSettings の直下で実行する:
```
E=~/xddp-eval/fullrun-20261220
F=test-fixtures/scratch-workspace
git -C "$E/device-svc" archive 1b6b6aac73a7bb914a8954dd68f4032aacdb88ec | tar x -C "$F/device-svc"
git -C "$E/notify-svc" archive f7b1691be1c93a67c3291279f3279bcc175107c8 | tar x -C "$F/notify-svc"
```
今のダミーのファイル（各 repo の `README.md` と `src/` の2ファイル）は、すべて同じ名前のファイルで上書きされる。先に消すものは無い。

**理由:** ダミーは中身が `pass` だけの関数で、工程4a・7・10 の動きを確かめられない（D1）。コミットを指定して写すのは、評価中の変更を持ち込まず、誰が実施しても同じ内容にするため。

### 3.3. `test-fixtures/scratch-workspace/README.md`

**変更前（3行）:**
```
PLAN-20260619-a01-split-long-skills（`xddp.11.specs`／`xddp.close` のエージェント分割）の動作検証用に作成した、
```
**変更後:**
```
PLAN-20260619-a01-split-long-skills（`xddp-11-specs`／`xddp-close` のエージェント分割）の動作検証用に作成した、
```

**変更前（9行）:**
```
- `device-svc/`・`notify-svc/`: ダミーgitリポジトリ（最小限のPythonファイルのみ）
```
**変更後:**
```
- `device-svc/`・`notify-svc/`: 母体の合成コード（Python 標準ライブラリのみ。device-svc 10モジュール・15テスト、
  notify-svc 9モジュール・12テスト）。`.git` は含めない。モジュールの一覧は各ディレクトリの `README.md` を参照
- `xddp-fullrun-req.md`: 通し評価（フルパイプライン実行）の固定の要求書
```

**変更前（13行）:**
```
- `baseline_docs/`: `/xddp.close` 完了後の状態（AI_INDEX.md・各repoのspecs/crs/test/knowledge）
```
**変更後:**
```
- `baseline_docs/`: `/xddp-close` 完了後の状態（AI_INDEX.md・各repoのspecs/crs/test/knowledge）

CR-2026-900 の成果物と `baseline_docs/` は、母体を合成コードに置き換える前に作ったもので、母体と名前が合わない箇所がある。
`read_sensor()`（今は `SensorReader.read`）・`register_device()`・`generate()`・`THRESHOLD_HIGH`・`add_label`・`remove_label` は母体に無い。
閾値の比較も、`baseline_docs/` の知見は「`>=` に修正済み」とするが、母体の `sensor_reader.py` は `>`（同値では発火しない）。
完了済みの参考データなので直さない。
```

**変更前（33〜39行）:**
````
## 再実行する場合

```
cd test-fixtures/scratch-workspace
# /xddp.11.specs CR-2026-900 や /xddp.close CR-2026-900 を再実行可能
# （CR-2026-900は完了済みなので、新規CRを作って試すか、progress.mdの状態を戻してから再実行する）
```
````
**変更後:**
````
## 実行の準備

このフィクスチャでスキルを動かすときは（通し評価・部分実行とも）、このディレクトリの中では行わず、XddpSettings の外に写して行う。
中で `git init` すると、XddpSettings の中に入れ子のリポジトリができ、成果物もフィクスチャに混ざるため。
次を XddpSettings の直下で実行する。`YYYYMMDD` は実行日に置き換え、まだ無いディレクトリを指定する。

```
RUN=~/xddp-eval/fullrun-YYYYMMDD
mkdir -p "$(dirname "$RUN")"
cp -R test-fixtures/scratch-workspace "$RUN"
for r in device-svc notify-svc; do
  (cd "$RUN/$r" && git init -b main && git add -A && git commit -m "baseline" \
    && python3 -m unittest discover -s tests -t .)
done
cd "$RUN"
```

各 repo のテストが通ることを確かめてから、スキルを実行する。

## 再実行する場合

写した先で、`/xddp-11-specs CR-2026-900` や `/xddp-close CR-2026-900` を再実行できる。
CR-2026-900 は完了済みなので、新規CRを作って試すか、`xddp/CR-2026-900/progress.md` の工程11 の行を `⬜ 未着手` に戻し、
「## CR クローズ」の節を消してから再実行する。

`/xddp-close CR-2026-903` は、昇格の部分失敗の確認に使う。写した先で `baseline_docs/notify-svc` を `notify-svc.bak` に改名し、
同じ名前の空のファイルを置いてから実行すると、notify-svc だけが失敗する。前回の記録と取り違えないように、
`xddp/CR-2026-903/progress.md` の「## CR クローズ」の節を消してから実行する。

このフィクスチャの `xddp/latest-specs/` を直したときは、CR-2026-903 の基準（`.latest-specs-baseline.json`）も作り直す。
XddpSettings の直下で次を実行し、出力が `"created": true` であることを確かめる:

```
F=test-fixtures/scratch-workspace/xddp
T=$(mktemp -d)
cp -R "$F" "$T/xddp"
rm -r "$T/xddp/latest-specs/device-svc/verify-stub-903" "$T/xddp/latest-specs/notify-svc/verify-stub-903"
rm -f "$T/xddp/CR-2026-903/.latest-specs-baseline.json"
python3 ClaudeCode/.claude/skills/xddp-11-specs/scripts/spec_changes.py snapshot --xddp-dir "$T/xddp" --cr CR-2026-903
cp "$T/xddp/CR-2026-903/.latest-specs-baseline.json" "$F/CR-2026-903/"
```
````

**理由:** 母体の説明を置き換え後の内容に合わせ、通し評価・部分実行を同じ状態から始められるようにする。名前の食い違いは、次に使う人が不具合と取り違えないように書く。古いコマンド名は、同じファイルを直すので合わせて直す。

### 3.4. `docs/xddp-tool-verification-checklist.md`

**変更前（25行。1節の末尾）:**
```
`scratch-workspace`（フルパイプライン用・多モジュール）より低コストで単一スキルの挙動を確認できる。
```
**変更後:**
```
`scratch-workspace`（フルパイプライン用・多モジュール）より低コストで単一スキルの挙動を確認できる。

`scratch-workspace` でスキルを動かすときは、2節の部分実行・3節の通し実行とも、フィクスチャを XddpSettings の外に写して行う。
手順は [test-fixtures/scratch-workspace/README.md](../test-fixtures/scratch-workspace/README.md)「実行の準備」を参照。
```

**変更前（66〜68行）:**
```
- **対象フィクスチャ**: `test-fixtures/scratch-workspace`
  （マルチリポジトリ・`HAS_CROSS=true`。既存の回帰テスト用フィクスチャを再利用し、
  新規にダミーリポジトリを作らない）
```
**変更後:**
```
- **対象フィクスチャ**: `test-fixtures/scratch-workspace`
  （マルチリポジトリ・`HAS_CROSS=true`。既存の回帰テスト用フィクスチャを再利用し、
  新規にダミーリポジトリを作らない）
- **母体の準備**: フィクスチャを XddpSettings の外に写し、各 repo で git を初期化してから実行する。手順は
  [test-fixtures/scratch-workspace/README.md](../test-fixtures/scratch-workspace/README.md)「実行の準備」を参照
```

**変更前（71・72行）:**
```
- **入力要求書**: [test-fixtures/scratch-workspace/xddp-fullrun-req.md](../test-fixtures/scratch-workspace/xddp-fullrun-req.md)
  を毎回同じ入力として使う（再現性を優先し、要求内容は都度変えない）
```
**変更後:**
```
- **入力要求書**: [test-fixtures/scratch-workspace/xddp-fullrun-req.md](../test-fixtures/scratch-workspace/xddp-fullrun-req.md)
  を毎回同じ入力として使う（再現性を優先し、要求内容は都度変えない）。今の版は 0.2。
  0.1版での結果（CR-2026-910）とは入力と母体の条件が違うので、問いの数等を直接比べない
```

**変更前（93・94行）:**
```
- **実行後の扱い**: 完了後はCRをクローズ済みのまま残し、次回フルパイプライン確認時は
  新しいCR番号（911, 912, ...）を使う。フィクスチャの再利用性より再現性を優先する
```
**変更後:**
```
- **実行後の扱い**: 完了後は、写した先のワークスペースにCRをクローズ済みのまま残し、フィクスチャには書き戻さない。
  次回フルパイプライン確認時は、フィクスチャを新しく写し、新しいCR番号（911, 912, ...）を使う
```

**理由:** 実行する場所と要求書の版を手順の側にも書き、実行結果がフィクスチャに混ざらないようにする。CR 番号の決まりは変えない。

### 3.5. `xddp/CR-2026-903/.latest-specs-baseline.json`（追加）

基準は「工程11 を最初に実行する前の latest-specs の全ファイルと SHA-256」。CR-2026-903 が工程11 で足したのは
`verify-stub-903` の2つなので（同 CR の progress.md「## 工程11 更新仕様書ファイル一覧」）、それを除いた状態から作る。手で書かず、XddpSettings の直下でスクリプトを使って作る:
```
F=test-fixtures/scratch-workspace/xddp
T=$(mktemp -d)
cp -R "$F" "$T/xddp"
rm -r "$T/xddp/latest-specs/device-svc/verify-stub-903" "$T/xddp/latest-specs/notify-svc/verify-stub-903"
rm -f "$T/xddp/CR-2026-903/.latest-specs-baseline.json"
python3 ClaudeCode/.claude/skills/xddp-11-specs/scripts/spec_changes.py snapshot --xddp-dir "$T/xddp" --cr CR-2026-903
cp "$T/xddp/CR-2026-903/.latest-specs-baseline.json" "$F/CR-2026-903/"
```
出力が `"created": true`・`"files": 30` であることを確かめる。`rm -f` の行は作り直しのときに要る（`snapshot` は、基準が既にあると何もしないため）。

**理由:** 基準が無いと `/xddp-close CR-2026-903` が Step C0-3 で止まり、このCRの目的である昇格の部分失敗を確かめられない。`verify-stub-903` を含めて作ると「変更なし」と記録され、工程11 の更新一覧が空になるので、除いて作る。

---

## 4. 影響範囲

- 影響するスキル・コマンド: 無し（`ClaudeCode/.claude/` は変えない）
- 影響する工程: 工程の動きは変わらない。変わるのは、確認に使う入力・母体・実行する場所
  - 通し評価（チェックリスト3節）: 要求書の版、母体、実行する場所
  - 部分実行（同2節の表で `scratch-workspace` を使う行）: 母体と、実行する場所。特に `xddp-04-specout` は、調べる母体が4ファイルから19モジュール（ほかにテスト）に増えるので、かかる量と結果が変わる。前の結果とは比べられない
- 後方互換性: 今後の通し評価は CR-2026-910 と要求書の版が違うので、工程2 の問いの数等を直接は比べられない
- 進行中の CR-2026-910 には影響しない（要求書は CR フォルダに写してあり、母体もフィクスチャの外にある）
- CR-2026-900 の回帰（D2 の (a)）: 参照先の `read_sensor()` が母体から無くなるが、完了済みの参考データとして許容する。次のように分ける
  - 想定内（中止しない）: 工程11 の廃止候補が8件から0件になる。仕様にあるモジュールが母体にそろうため。`/xddp-close` の「一緒に直す箇所」の判断が変わるのも、母体のコードを読むため想定内（`ClaudeCode/.claude/agents/xddp-close-cochange-agent.md` 29行）
  - 中止する: 置き換えた後だけエラーで止まる、または置き換えた後だけ `latest-specs/`・`baseline_docs/` の仕様のファイルが欠ける。原因が母体の置き換えだと確かめたら、置き換え（3.2 と、3.3・3.4 の母体に関する記述）をやめ、別のフィクスチャにする。3.1 は残す
- CR-2026-901〜903: 母体のファイルを参照していないので、置き換えの影響は無い見込み。前後の比較の対象にはしない
- CR-2026-903: 基準を足すので、`/xddp-close` が Step C0-3 より先へ進むようになる。今後フィクスチャの `latest-specs/` を直すときは、基準も 3.5 の手順（README にも書く）で作り直す（直したファイルが CR-2026-903 の変更と記録されるため）
- 別のプランで扱うこと: CR-2026-900 の SPO のモジュール資料が0件と読まれる問題（原因は1.1節）。直すには、資料を `src` という1モジュールにまとめるか、母体を `src/{モジュール名}/` に分ける必要がある。前者はモジュール数が10を超える場合の確認ができなくなり、後者は D1 で決めた母体・仕様書・`baseline_docs/` のパスが変わる。F-04 とは別の設計判断なので、このプランでは直さない。CR-2026-900 の前後の比較は、今の形のままでもできる

---

## 5. 確認項目

- [x] 要求書: `git diff` で、1・2節に変更が無いこと
- [x] 要求書: 直した要求書と新しい母体で工程2 を動かし（CR-2026-910 と同じ Haiku）、ANA §3 に次の問いが無いこと。言い回しが違っても、同じことを尋ねていれば不合格とする
  - 実装・テストまで行う CR か、動作確認だけの合成要求か
  - 付帯情報の無い旧形式のデータで受信側が止まってよいか、同時デプロイを前提にするか
- [x] 母体: `test-fixtures/scratch-workspace/{device-svc,notify-svc}` の内容が、3.2 のコミットを `git archive` で取り出したものと `diff -r` で一致すること
- [x] 母体: 3.3 の「実行の準備」を（日付だけ置き換えて）zsh で実行し、device-svc 15件・notify-svc 12件のテストが通ること。フィクスチャの中に `.git`・`__pycache__` が残っていないこと
- [ ] 母体: 工程4a・7・10 が動くこと。同じコミットを母体とする CR-2026-910 の結果で確かめ、結果が出るまでこの項目は未完了のまま残す
  - 工程4a: SPO に、`raise_alert` の呼び出し元4つ（sensor_reader・power_monitor・firmware_updater・manual_alert）と、受信側で項目を使う3か所（template_engine・audit_logger・report_generator）が載る
  - 工程7: 両 repo の `src/` に変更ができる
  - 工程10: 両 repo のテストが実行され、TRS に結果が載る
- [x] 回帰: CR-2026-900 で、置き換えの前後を比べ、前後とも `/xddp-close` が最後まで終わり、4節の「中止する」に当たる変化が無いこと。手順:
  1. 置き換え前と置き換え後のフィクスチャを、それぞれ XddpSettings の外に写す。置き換え前のものは、3.2 を実施する直前のコミットから `git archive {コミット} test-fixtures/scratch-workspace` で取り出す。どちらも各 repo で `git init -b main`・`git add -A`・`git commit` まで行う（置き換え前にはテストが無いので、テストは実行しない）
  2. どちらも `xddp/CR-2026-900/progress.md` の工程11 の行を `⬜ 未着手` に戻し、「## CR クローズ」の節を消す
  3. どちらも同じモデル（Haiku）で `/xddp-11-specs CR-2026-900` を実行し、続けて同じ写しで `/xddp-close CR-2026-900` を実行する
  4. 人のゲートでは、どちらにも同じ答えをする: 続行を選ぶ、廃止候補はすべて残す（削除しない）。`git fetch origin` は remote が無いので失敗するが、続行を選ぶ
  5. 前後のどちらかでも途中で止まったら、合格にせず、止まった箇所を示して人に扱いを尋ねる（前後とも同じ所で止まった場合も、その後の工程を比べられていないため）
  6. `latest-specs/`・`baseline_docs/` のファイルの一覧を比べる。文章の違いは問わない
  7. 差が出たら、置き換え前・後とも新しい写しでもう1回実行し、同じ差が出るかと、差の出どころが母体かを確かめてから、中止するかを決める（成果物は LLM が作るので、母体と関係の無い差も出うる）
- [x] CR-2026-903 の基準: `files` が30件で、`verify-stub-903` を含まないこと
- [x] CR-2026-903 の回帰: 置き換え後のフィクスチャを「実行の準備」の手順で写し、`baseline_docs/notify-svc` をファイルでふさぎ、`progress.md` の「## CR クローズ」の節を消して（3.3 の README の手順）`/xddp-close CR-2026-903` を実行する。ゲートでは続行を選ぶ。次のとおりになること
  - Step C0-3 で止まらず、最後まで終わる
  - device-svc は成功、notify-svc は失敗と報告され、「全 repo 成功」と報告されない
  - `baseline_docs/device-svc/specs/verify-stub-903/spec.md` ができる
- [x] 古いコマンド名: `xddp-fullrun-req.md` と `scratch-workspace/README.md` に `xddp.01.init`・`xddp.11.specs`・`xddp.close` が残っていないこと
- [x] `make test`（ツール本体に影響が無いことの確認。フィクスチャは使わない）

**確認の状況（2026-12-25）:** 残りは「工程4a・7・10 が動くこと」だけ。CR-2026-910 の結果を待つ。済むまでステータスを「実装完了」にしない。
LLM の確認は、`~/xddp-eval/fixture-check-20261225/` の写しで、このリポジトリの版のスキルを Haiku で動かした（`~/.claude` の版は使っていない）。人のゲートには AI が下のとおり答えた。

- 工程2: 1回実行し、挙げた2つの問いは §3 に無い。近いものに #14（デプロイの順序を問わず動くか、順序と移行手順を要求に含めるか）がある。同時デプロイを前提にするかとは別の問いとして、人が合格とした（2026-12-25）
- CR-2026-903: 最後まで終わり、device-svc は成功、notify-svc は失敗と記録された。途中の答えで、notify-svc はわざとふさいであると伝えた
- CR-2026-900: 前後2回ずつ実行し、4回とも `/xddp-close` が最後まで終わり、昇格の失敗は無い。4節の「中止する」に当たる変化は無い
  - 4回とも、工程11 がモジュール0件を理由に途中で止まった。前後とも「0件のまま続行、資料は直さない、廃止候補は残す」と答えて進めた（人が承認）。4節の「今の形のままでもできる」は、この答えが要る。モジュール仕様の生成は確かめていない
  - 工程11 の AI レビューの指摘は、前後とも直さずに確定した
  - 前後のファイルの一覧には、毎回1種類の差があった。どちらも差の出どころは母体ではなく、LLM の実行ごとの違いと判断した
    - 1回目: `notify-svc/overview/sequences/main-seq.md`（と `baseline_docs/` の写し）が置き換え後だけ無かった。元の SPO は前後で同じで、2回目は前後ともできた
    - 2回目: `baseline_docs/notify-svc/knowledge/code-knowledge/_flows/alert-publish-dispatch-sequence.md` が置き換え後だけ無かった。1回目は置き換え前にも無い。無い回は、同じフローの図が `cross` 側の同じ名前のファイルにある
  - 元のフィクスチャにあったファイルは、4回とも `latest-specs/`・`baseline_docs/` から欠けていない

---

## 6. レビュー

AIレビュー結果: [plans/review/PLAN-20261223-fullrun-fixture-alignment-review.md](review/PLAN-20261223-fullrun-fixture-alignment-review.md)

---

## 7. 承認

| 項目 | 内容 |
|---|---|
| 承認者 | tsuna |
| 承認日 | 2026-12-25 |
| 備考 | |
