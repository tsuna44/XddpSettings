# PLAN-20261223-step-entry-and-resume

作成日: 2026-12-23（2026-12-24 改訂: 再開の対象を、人のレビュー待ちだけから、作成・AI レビュー・後処理の途中まで広げた。同日、工程4〜7・9 の再開を PLAN-20261224-step-resume-4to9 に分けた）  
ステータス: **承認済み**（実装は済み。`make smoke-full` と再開の実地確認が未実施のため「実装完了」にしていない。残りは7節の備考）（1.4 の D1〜D4 は人が決定済み。2026-12-24 に人が承認。分割後の AI レビューの結果は6節）

---

## 1. 背景・目的


通し評価（CR-2026-910）の F-03・F-06・F-09 に対応する（出どころ: `~/xddp-eval/fullrun-20261220/FINDINGS.md`）。
3件は「工程の入口と出口を progress.md と照らして確かめていない」という同じ原因を持つ。
本プランは、全工程の入口・出口と、工程2・3 の再開を扱う。工程4〜7・9 の再開は、本プランの実装後に PLAN-20261224-step-resume-4to9（以下「後のプラン」）で行う（1.4 の D4）。F-06 は、2つのプランを終えて全工程で直る。

| ID | 起きたこと・希望 |
|---|---|
| F-03 | 工程2 が `👀 レビュー待ち`、未対応の指摘が4件のまま、工程3 が CRS の作成に進んだ |
| F-06 | 途中で止まった工程を再実行すると、成果物の生成からやり直す。希望は「止まったところから再開する」（同 169 行） |
| F-09 | `/xddp-revise` で直しても、工程の状態・次のコマンド・⚠️ が古いまま残る |

パスは特に書かない限り `ClaudeCode/.claude/` から。行番号は 2026-12-24 時点。

### 1.1. 調査結果

手順の読み取りによる。工程を実際に止めて再実行する確かめはしていない。

**入口と出口**

| 事実 | 根拠 |
|---|---|
| 前の工程の完了を確かめるのは工程10 だけ（工程9 が ✅ でなければ「続行しますか」と尋ねる） | `skills/xddp-10-test-run/SKILL.md`「## Step -1: Precondition Check」手順2。工程2〜7・9 の始めの手順に同じ確かめは無い |
| `/xddp-revise` は状態を更新しない | `skills/xddp-revise/SKILL.md`（progress を読むのは工程6a の状態の1か所） |
| 「次に実行すべきコマンド」を書くスクリプトは無く、LLM が書き換える。工程3・5・6・7 等は「Next command → …」とだけ書き、progress.md の欄に書くとは言っていない | `skills/xddp-03-req/SKILL.md`「## Step D」等 |
| 工程1 を ✅ にするのは人の手作業 | `skills/xddp-01-init/SKILL.md`「### 5. Create progress.md」 |

**止まった工程を再実行したときの動き**

| 工程 | 今の動き | 根拠 |
|---|---|---|
| 2・3 | 生成からやり直す | 各 SKILL.md「## Step A」 |

**再開の設計に効く事実**

| 事実 | 根拠 |
|---|---|
| 状態の列は「どの Step か」までしか分からず、レビューの回数は残らない | 各 SKILL.md「## Step 0.5」 |
| ファイルがあるだけでは、書きかけか完成かを区別できない | 完成を記録する仕組みが無い |
| 後の手順が使う判定・注記は会話の中の変数だけにあり、手順を飛ばすと失われる | 例: ゲートが返す `CHANGED`（`procedures/human-review-gate.md` 手順4・5） |
| 修正役のエージェントが直すのは、`⬜ 未対応` の指摘と、横展開で見つけた箇所の一覧（`ADDITIONAL_FIXES`）。一覧は会話の中にしか無いので、修正の途中で止まったら、一覧を作り直してからもう一度呼ぶ | `agents/xddp-{analyst,architect,designer,test-writer}-agent.md` の `REVIEW_FILE`・`ADDITIONAL_FIXES`、`xddp-spec-writer-agent.md`「### MODE=fix」、`procedures/review-loop.md` 手順5c〜5e |
| ゲートの詳細ステップは `{STEP_LABEL}: 人レビュー待ち`。スナップショットは CR に1つで、どの工程のものかは記録されない | `procedures/human-review-gate.md` 手順1・2.5 |
| ゲートを抜けても、次に状態を書く手順まで `👀 レビュー待ち` のまま。最終レビューの途中と区別できない | `procedures/human-review-gate.md` 手順4・5、`skills/xddp-02-analysis/SKILL.md`「## Step B2」〜「## Step C」 |

### 1.2. 方針

1. **入口:** 共通プロシージャ「## Step Entry」を足し、工程の始め（進行中にする前）に呼ぶ。状態の読み取りと件数はスクリプト、進めるかは人が決める。
2. **再開:** 作業の単位（成果物1つ、レビュー1回等）が終わるたびに、スクリプトで記録する。再実行で「続きから」を選ぶと、記録のある単位を飛ばす。
   記録が無い単位は、ファイルがあっても終わっていないとみなす。
3. **元の資料の変化:** 単位ごとに、使った資料の内容（SHA-256）を記録する。止まっている間に変わっていれば、変わったファイルを示し、続けるかを人が決める。
4. **出口:** `/xddp-revise` は工程を自分では完了にしない。⚠️ を実態に合わせ、再実行を案内する。完了の手順を1か所（各工程のスキル）に保つため。
5. **次のコマンド:** 状態の更新と同じスクリプト呼び出しで書く。

### 1.3. 範囲外

- 工程4〜7・9 の再開。後のプランで行う。本プランの後も、これらの工程の再実行は今と同じ動き（入口の確かめだけが増える）。
- 工程1（req-assist）・工程10・工程11・`/xddp-close`。独自の再開があり、評価で問題は見つかっていない（すべての段階で再開できるかは確認していない）。
- エージェント1回の呼び出しの途中からの再開。呼び出しの途中で止まった単位は、その単位だけやり直す。

### 1.4. 人が決めたこと

| # | 論点 | 決定 |
|---|---|---|
| D1 | 前の工程が終わっていないとき | 理由を示して止め、人が「承知で進める」を選べば進み、履歴に残す【2026-12-23】 |
| D2 | 前の工程が ✅ で、未対応の 🔴・🟡 が残るとき | 同じ問いかけで件数を示して尋ねる【2026-12-24】 |
| D3 | 再開できる範囲 | 人のレビュー待ちに限らず、成果物の作成・AI レビュー・コーディングの途中からも再開する。対象は工程2〜7・9【2026-12-24】 |
| D4 | プランの分け方 | 2つに分ける。入口・出口と工程2・3 の再開を先に行い、工程4〜7・9 の再開は後のプランにする【2026-12-24】 |

---

## 2. 変更対象ファイル

| ファイル | 変更種別 | 概要 |
|---|---|---|
| `skills/xddp-common/scripts/xddp_resume.py` | 追加 | 単位の記録・照合・退避 |
| `skills/xddp-common/scripts/xddp_progress.py` | 修正 | `entry` サブコマンド、`update --next-command`・`--keep-notes`、`note-remove --review-file`、完了時に記録を消す |
| `skills/xddp-common/scripts/xddp_gate_snapshot.py` | 修正 | `snapshot --step --label`、`diff --only`、対象外のファイルを足す |
| `skills/xddp-common/scripts/xddp_review_brief.py` | 修正 | 再開の記録を対象外にする。`FLAT_WORK_DIRS` に `02_analysis` を足す |
| 上の4つの `scripts/tests/test_*.py` | 追加・修正 | 5節のテスト |
| `skills/xddp-common/procedures/step-entry.md` | 追加 | 共通プロシージャ「## Step Entry」 |
| `skills/xddp-common/procedures/resume-units.md` | 追加 | 共通プロシージャ「## Resume Units」（記録と飛ばし方の決まり） |
| `skills/xddp-common/procedures/review-loop.md`・`final-review-pass.md` | 修正 | 任意の入力 `RESUMABLE`（回ごとの記録と再開） |
| `skills/xddp-common/procedures/human-review-gate.md` | 修正 | 任意の入力 `RESUMABLE`・`RESUME`。ゲートを抜けた後の状態の更新 |
| `skills/xddp-common/SKILL.md` | 修正 | 「## Progress Update」に `NEXT_COMMAND`、「## Procedures Index」に2行（3.4） |
| `skills/xddp-02-analysis/SKILL.md`・`xddp-03-req` | 修正 | Step Entry の呼び出し、単位の記録、`NEXT_COMMAND` |
| `skills/xddp-04-specout/SKILL.md`・`xddp-05-arch`・`xddp-07-code`・`xddp-09-test` | 修正 | Step Entry の呼び出し（入口の確かめだけ）、`NEXT_COMMAND` |
| `skills/xddp-06-design/SKILL.md` | 修正 | 同上に加え、対象外の工程5 を `⏭️` にする手順（3.3） |
| `skills/xddp-10-test-run/SKILL.md`・`xddp-11-specs/SKILL.md` | 修正 | `NEXT_COMMAND` だけ |
| `skills/xddp-revise/SKILL.md` | 修正 | 「## 5.7. Align progress.md」を足し、未対応の指摘が無くて止まる前にも行う |
| `skills/xddp-status/SKILL.md` | 修正 | 続きから再開できる工程を示す |
| `skills/xddp-01-init/SKILL.md`・`xddp-01-req-assist/SKILL.md` | 修正 | 工程1 の案内文だけ |
| `CLAUDE.md`（リポジトリ直下） | 修正 | 「スキル配下のファイル」の中間ファイルの置き場所 |
| `README.md`、`docs/adr/`（番号は実装時に採る） | 修正・追加 | スクリプトの表、フェーズの説明、再開の説明、ファイル構成の図、決定の記録 |

---

## 3. 変更内容

「変更前: なし」は、新しく足す節・ファイルを指す。

### 3.1. `xddp_progress.py`

#### 3.1.1. `entry`（追加。変更前: なし）

`entry --cr-path P --step N [--profile P2 --mode M --flow F]` は progress.md を変えずに次を返す。`--profile`・`--mode`・`--flow` は再開の記録と比べる今の値で、渡さないものは比べない。

```json
{"ok": true, "step": "3",
 "self": {"state": "🔄 進行中", "detail": "Step B: AIレビュー中"},
 "prev_incomplete": [{"step": "2", "name": "要求分析・整理", "state": "👀 レビュー待ち", "detail": "Step B2: 人レビュー待ち"}],
 "prev_open_findings": [{"file": "02_analysis/review/02_analysis-review.md", "critical": 1, "minor": 2}],
 "gate_waiting": null,
 "req": {"exists": true, "next_command": "/xddp-02-analysis CR-2026-910", "notes": []},
 "resume": {"supported": true, "available": true, "broken": false, "flow_changed": false,
            "done": ["crs", "review:03_change-requirements/review/03_change-requirements-review.md#r1"], "begun": [], "notes": {},
            "inputs_changed": ["02_analysis/ANA-CR-2026-910.md"], "outputs_changed": []}}
```

- `prev_incomplete`: 工程進捗の表で N より上の行のうち、状態が `✅`・`⏭️` で始まらないもの。
- `prev_open_findings`: 前の工程のレビューファイルの「## 2. 指摘事項と対応内容」で、対応状況が `⬜ 未対応` の 🔴・🟡 の数。🔵 は数えない（レビューループの判定と同じ）。表の読み取りは `md_tables.py` を使う。
  - 見るフォルダ: N より上の工程を近い順にたどり、`{工程}/review/`（工程2・3）か `{工程}/*/review/`（工程4〜6。repo ごとと cross）に `*review*.md` がある最初の工程だけを見る（その工程のレビューファイルはすべて見る）。飛ばした（`⏭️`）工程も、レビューファイルがあれば見る。
    工程とフォルダの対応は 2→`02_analysis`、3→`03_change-requirements`、4a→`04_specout`、5→`05_architecture`、6a→`06_design`。`work/`・`ripple/` は見ない。
  - たどる理由: 工程4・5 を飛ばす CR や、CRS を工程2 で作る CR（レビューは `03_change-requirements/review/` にある）でも、実際の前の工程を見るため。
  - 工程9 では数えない（空を返す）。直前の工程7・8 には指摘の表が無く、検証の NG は工程8 の状態（`🔁 差し戻し`）として `prev_incomplete` に出る。工程6 の指摘は工程7 の始めに尋ね終えている。
- `gate_waiting`: 自分の状態が `👀` で、詳細ステップが `{ラベル}: 人レビュー待ち` の形で、かつ単位 `gate:{ラベル}` が `done` でないとき、そのラベル。それ以外は null。`--flow merged` のとき（ゲートの無い経路。3.3）は常に null。
- `req`: `01_requirements/` の直下に `.md` があるか、と「## 次に実行すべきコマンド」の値、「## 備考・メモ」の `⚠️ 工程1:` で始まる行（`notes`）。N = 2 のときだけ使う。
- `resume`: 3.2 の `status` と同じ内容（`done` は終わった順）に、`supported` と `available` を足したもの。`supported` は、スクリプトの定数 `RESUMABLE_STEPS` に N があるか。本プランでは工程2・3 だけを入れる（後のプランで増やす）。`available` は、`done` か `begun` が空でないとき true（`init` しただけの空の記録や、成果物がすべて無くなった記録は false）。
- 終了コード: 0＝成功、1＝progress.md・行が無い。

**理由:** 状態の読み取りと件数を決定的にし、LLM の読み落としで前の工程を見過ごさないため。

#### 3.1.2. `note-remove --review-file`

**変更前:** `note-remove --cr-path CR_PATH --step STEP`（`⚠️ 工程{STEP}:` で始まる行をすべて消す）

**変更後:** `note-remove --cr-path CR_PATH (--step STEP | --review-file FILE)`
- `--review-file` のときは、工程によらず `⚠️ 工程{N}: 未解決指摘あり（{パス}）` の行のうち、パスが FILE と同じファイルを指す行だけを消す（どちらも CR フォルダからの相対パスに直して比べる）。
- `--step` の動きは変えない。両方・どちらも無いときは終了コード 2。

**理由:** 同じ形の行には、波紋調査の申告の見送り（`xddp-05-arch/SKILL.md` L326）、影響仮説の未反映・規模の目安の超過（`xddp-04-specout/SKILL.md` L1123・L1134・L1215）、CRS への未反映（`xddp-investigate/SKILL.md` L272）があり、指摘を直しただけで消してはならない。
工程を問わないのは、CRS を工程2 で作る CR では CRS のレビューの警告が工程2 で記録されるため。

#### 3.1.3. `update`

- `--next-command TEXT` を足す（3.8）。
- `--step` が `RESUMABLE_STEPS` にある工程で、`--state` が `✅` か `⏭️` で始まるとき、その工程の再開の記録（3.2）を消す。
- `--keep-notes` を足す。付けたときは、`✅ 完了` にしても `⚠️ 工程{STEP}:` の行を消さない。使うのは、工程2 の入口が工程1 を ✅ にするときだけ（3.3 の手順2）。
  **理由:** `/xddp-01-req-assist` は、片付いていない一時的な変更を `⚠️ 工程1:` の行に残し、消すのは人と決めている（`xddp-01-req-assist/SKILL.md` L326〜330）。今の `update` は ✅ にするとこの行をすべて消す（`xddp_progress.py` の `_remove_warning_lines`）。

### 3.2. `xddp_resume.py`（追加。変更前: なし）

記録は `{CR_PATH}/.step-resume-{STEP}.json`。
書き込みは一時ファイルからの置き換えで行い、途中で止まっても壊れないようにする。

どのサブコマンドにも `--cr-path P --step S` を付ける（開く記録はこの2つで決まる）。パスは CR フォルダからの相対パスか絶対パスで渡し、記録には相対パスで残す。

| サブコマンド | 動き |
|---|---|
| `init --profile P --mode M [--flow F]` | 空の記録を作る（前の記録は消す）。`F` は手順の経路（3.3） |
| `begin --unit U --outputs …` | 既にある成果物を書き換える単位の始めに、書き換える前の SHA-256 を残す |
| `done --unit U --outputs … --inputs … [--notes-stdin]` | 終わった単位を残す。出力と入力の SHA-256、後の手順が使う値（JSON）も残す |
| `refresh --files …` | 工程自身が後から書き換えたファイルについて、記録の SHA-256 を今の値にする |
| `status [--profile P --mode M --flow F]` | 記録の中身と、記録の後の変化を返す（下の JSON） |
| `drop --unit-prefix X [X …]` | 名前が X で始まる単位の記録を取り消す（やり直しが要るとき。無いものは飛ばす） |
| `backup --files …` | 指定したファイルを退避先へ移す（無いファイルは飛ばす） |

`status` の出力（`entry` の `resume` にも同じ内容が入る。工程の始めは `entry` だけを実行すればよい）:
```json
{"ok": true, "exists": true, "broken": false, "flow_changed": false,
 "done": ["crs", "review:03_change-requirements/review/03_change-requirements-review.md#r1"], "begun": [],
 "notes": {"gate:Step B2": {"changed": true}},
 "inputs_changed": [], "outputs_changed": []}
```
`init` と `drop` は、行った後の状態を `status` と同じ形で返す（`drop` は取り消した単位 `dropped` も）。呼び出し元が、始めに読んだ値を置き換えるため（3.4 の 10.）。
ほかのサブコマンドは `{"ok": true, …}` を返す（`backup` は退避先 `backup` と移したファイル `moved`）。
終了コード: 0＝成功（記録が無い・壊れているときの `status` も 0）、1＝実行時の誤り（CR フォルダが無い、`done` の出力が無い、書き込めない、`init` の前の `begin`・`done` 等）、2＝引数の誤り。

- **壊れた記録:** JSON として読めない・形が違うときは、`broken` を true とし、単位が1つも無いものとして扱う（`available` は false）。Step Entry は「⚠️ 再開の記録が読めないため、終わっている作業を確かめられません」と添えて尋ねる。`init` で作り直すまで上書きしない。
- **入力のフォルダ:** `--inputs` にフォルダを渡すと、直下の `.md` の一覧と内容を記録する（サブフォルダは見ない）。変わった・増えた・減ったファイルをどれも `inputs_changed` に出す。工程2・3 のエージェントは `01_requirements/` の直下の `.md` をすべて読むので、止まっている間に足した要求書も示すため。
- **照合:** 同じファイルを複数の単位が書く・使うときは、最後の記録と比べる（レビューの修正で変わった成果物を「変わった」と数えないため）。
  `begin` だけあって `done` の無い単位の出力は、比べる対象から外す（自分が途中まで書いたものなので）。
  違いは、最後の記録が出力なら `outputs_changed`、入力なら `inputs_changed` に出す。例: CRS を工程2 で作る経路で、CRS ができた後に ANA を直すと `inputs_changed` に出る（CRS に入っていない変更なので）。
- **出力が無くなっている単位:** 終わっていないとみなし、`done` に入れない（出力が2つ以上の単位は、1つでも無ければ入れない）。
- **プロファイル・開発モード:** 記録した値と今が違えば、`inputs_changed` に「CR プロファイル」等として出す。経路（`--flow`）が違えば `flow_changed` を true にする。渡されなかった値は比べない（`flow_changed` は false）。
- **消す時期:** `xddp_progress.py update` が、その工程を `✅` か `⏭️` にしたとき（3.1.3）。
- **退避先:** `{ファイルのある工程のフォルダ}/work/backup/{日時}/`（CRS を工程2 で作る CR では、CRS は `03_change-requirements/work/backup/` に入る）。
- `.step-resume-*.json` は、ゲートのスナップショットとレビューブリーフの対象から外す。

**退避するもの**

| 対象 | 「作り直す」（3.3 手順4 の `2`） | 終わっていない単位を始めるとき（3.4 の 2.） |
|---|---|---|
| ANA・CRS | 移す | その成果物を作る単位（`ana`・`crs`）を始めるときだけ移す。レビュー・修正・質問・ゲート・最終レビューの途中では動かさない |
| レビューファイル | 移す | 作成の単位を始めるとき（3.4 の 8.）と、1回目のレビューを始めるときに移す。2回目以降のレビュー・修正の途中では触らない |

**理由:**
- 写しを残すのではなく移すのは、レビュアーが1回目を「出力ファイルがまだ無い」前提で動くため（`agents/xddp-reviewer.md` L168）と、書きかけを読んで続きを書かせないため。
- 「ファイルがある」と「終わった」を区別する仕組みが今は無い（1.1）。

### 3.3. `procedures/step-entry.md`（追加。変更前: なし）

**Input:** `CR`、`CR_PATH`、`STEP_NUM`、`CR_PROFILE`・`DEVELOPMENT_MODE`（「## CR Resolution」で決まった値）、`TARGET_FILES`（任意。作り直すと上書きされる成果物とそのレビューファイル。再開できる工程だけが渡す）、`REDO_TEXT`（任意。手順4 の選択肢 `2` の文を差し替える）、`FLOW`（既定 `normal`。工程の手順の経路。`merged` はゲートの無い経路）
**Output:** `ENTRY_ACTION`（`start`／`resume`／`resume_gate`／`stop`）、`GATE_LABEL`、`DONE_UNITS`、`BEGUN_UNITS`、`SAVED_NOTES`、`OUTPUTS_CHANGED`、`STALE_REVIEWS`

1. `entry`（`--profile {CR_PROFILE} --mode {DEVELOPMENT_MODE} --flow {FLOW}`）を実行する。失敗したら stderr を示して停止する。
   `DONE_UNITS`・`BEGUN_UNITS`・`SAVED_NOTES`・`OUTPUTS_CHANGED` は、出力の `resume` の `done`・`begun`・`notes`・`outputs_changed`。`init` にも `--profile`・`--mode`・`--flow` を渡す。
   `gate_waiting` があっても、`TARGET_FILES` の成果物（レビューファイルを除く）が1つでも無ければ、`gate_waiting` を null として扱う（人に見せる成果物が無いゲートを開かないため）。
2. **工程1（`STEP_NUM` = 2 で、未完了が工程1 だけのとき）:**
   - `req.exists` が false: 「要求書がまだできていません」と伝えて `stop`（工程1 の状態は変えない）。`req.next_command` が `/xddp-01-req-assist` で始まれば、そのコマンドを案内する。それ以外は `01_requirements/` に要求書を置くよう伝える。
   - `req.exists` が true で、`req.next_command` が `/xddp-01-req-assist` で始まる（要求書作成支援が途中）:
     > ⚠️ 要求書作成支援（工程1）が途中です。`01_requirements/` には要求書があります。
     > 1. 止める（`{req.next_command}` で支援を続ける）
     > 2. 承知で進める（今ある要求書で要求分析を始める。工程1 を ✅ にする）

     `1` は `stop`。`2` は `history-add` で1行残し、工程1 を ✅ にして続ける（D1 と同じ扱い）。
   - それ以外は「要求書の編集は終わっていますか」と尋ねる。「終わった」なら工程1 を ✅ にして続ける。「まだ」なら `stop`。
   - `req.notes` が空でなければ、上の2つの問いかけにその行をそのまま示し、「✅ にした後もこの警告は残ります。先に片付ける場合は止めてください」と添える。
   - 工程1 を ✅ にするコマンドは `update --step 1 --state "✅ 完了" --detail "-" --keep-notes --next-command "/xddp-02-analysis {CR}"`（成果物列は変えない。次のコマンドも書くのは、要求書作成支援の途中から進んだときに `/xddp-01-req-assist` が残らないようにするため）。`ℹ️ 工程1:` の案内文は今と同じく残る。
3. **前の工程（`STEP_NUM` = 2 では行わない。前の工程は工程1 だけで、手順2 で確かめ終えているため）:** `prev_incomplete` か `prev_open_findings` が空でなければ、一覧を示して尋ねる。
   > ⚠️ 前の工程が終わっていません。
   > - 工程2 要求分析・整理: 👀 レビュー待ち（Step B2: 人レビュー待ち）
   > - 未対応の指摘: 🔴 1 件・🟡 2 件（02_analysis/review/02_analysis-review.md）
   >
   > 1. 止める（前の工程を仕上げてから再実行する）
   > 2. 承知で進める

   前の工程がすべて ✅ で指摘だけが残るときは、1行目を「前の工程に、未対応の指摘が残っています。」とする。
   `1` は `stop`（progress.md を変えない）。`2` は `history-add` で日付・対象を1行残して続ける。
4. **自分の工程:** `resume.supported` が true で、状態が `⬜` でなく、記録（`resume.available`）・`gate_waiting`・`TARGET_FILES` のどれかがあれば尋ねる。
   > この工程は途中まで進んでいます（🔄 進行中・Step B: AIレビュー中）。
   > 終わっている作業: ANA の作成、AI レビュー1回目{記録が無いゲート待ちでは「人のレビューの前まで」}
   > {変わった入力があるときだけ} ⚠️ 止まっている間に、元の資料が変わっています: 01_requirements/REQ-CR-2026-910.md
   > 　続きから始めると、終わっている作業にはこの変更が入りません。
   > {変わった出力があるときだけ} ℹ️ 成果物が直されています（そのまま残します）: …
   >
   > 1. 続きから始める（終わっている作業は飛ばす）
   > 2. 作り直す（今の成果物は `work/backup/` に退避する。人の修正は引き継がれない）
   > 3. やめる
   >
   > 別のセッションでこの工程が動いていれば、「3」を選んでください。

   - `1` は、`gate_waiting` が null でなければ `resume_gate`（`GATE_LABEL` = その値）、それ以外は `resume`。変わった入力があるのに `1` を選んだら、`history-add` で1行残す。
   - `2` は 3.2 の表のとおりに退避してから `init` し、`start`（手順1 で読んだ値は、`init` の出力で置き換えるので空になる。3.4 の 10.）。`3` は `stop`。`REDO_TEXT` を渡されたときは、`2` の文全体をそれに置き換える。
   - `1` を出すのは、記録があるか `gate_waiting` のときだけ（この変更より前に始めた CR には記録が無い。ゲート待ちなら、ゲートより前は終わっていると分かるので、記録が無くても続けられる。3.4 の 8.）。
     記録が無い・壊れているまま `1` を選んだら、`init` してから続ける。
   - `flow_changed` が true なら `1` を出さず、「CR プロファイルの切り替えで工程の手順が変わったため、続きからは始められません」と添える（通常の経路の ANA と、CRS を工程2 で作る経路の軽量の ANA は、内容もゲートの有無も違うため）。プロファイルのほかの違い（レビューの回数等）は、元の資料の変化として示すだけにする。
   - 状態が ✅ なら、1行目を「この工程は終わっています」とし、`2`・`3` だけを出す。`⏭️` のときも `2`・`3` だけを出し、1行目は「この工程は飛ばしています（{状態}）。成果物は既にあります」とする（例: 工程2 で CRS を作った後に、工程3 を行うプロファイルへ切り替えた CR）。
5. 状態が `⬜` のとき・成果物も記録も無いときは、尋ねずに `init` して `start`。`resume.supported` が false の工程（本プランでは工程4〜7・9）は、手順4 を行わず、`init` もせずに `start`（今と同じ動き。中身の無い選択肢を出さないため）。

`STALE_REVIEWS` は、AI レビューが終わった後に人が直した成果物（`outputs_changed` のうち、`review:{レビューファイル}` が `done` のもの。ゲートを通ったため終わったものとして扱う場合〔3.4 の 8.〕を含む。レビューファイルだけが変わったときは含めない）。続きから始めるとき、その成果物の AI レビューを1回だけ行う（行い方は 3.6）。レビューループの途中で止まっている間に直したものは、`OUTPUTS_CHANGED` を使って 3.6 の表で扱う。
この後に最終レビューを行うことが決まっているか、ゲートで決まるときは空とする。最終レビューで兼ねられ、別に行うと AI レビューが2回走るため。当たるのは次の2つ。
- `resume_gate`（ゲートの `CHANGED` が同じ役目を持つ）
- `gate:` が `done` で、残した `CHANGED` が true、かつ `final:` が `done` でない

**差し込む位置**

各 SKILL.md に次を足す。状態を進行中にする前で、VCS・下流の成果物・progress.md を変える手順よりも前に置く。

```
Read `~/.claude/skills/xddp-common/procedures/step-entry.md`, apply "## Step Entry" with:
  CR: {CR}, CR_PATH: {CR_PATH}, STEP_NUM: {下の表}, CR_PROFILE: {CR_PROFILE}, DEVELOPMENT_MODE: {DEVELOPMENT_MODE},
  TARGET_FILES: {下の表}（`REDO_TEXT`・`FLOW` は、下の表に書いた工程だけが渡す）
→ let `ENTRY_ACTION`, `GATE_LABEL`, `DONE_UNITS`, `BEGUN_UNITS`, `SAVED_NOTES`, `OUTPUTS_CHANGED`, `STALE_REVIEWS`.
If `ENTRY_ACTION` = `stop`: stop here.
```
工程4〜7・9 は `TARGET_FILES` を渡さず、`ENTRY_ACTION` だけを受け取る（`start` か `stop` になる）。

| 工程 | 差し込む位置 | `TARGET_FILES`（ほかに、それぞれのレビューファイル） |
|---|---|---|
| 2 | 「## Step 0: Import Knowledge from DOCS_DIR」の直前 | ANA（`STEP_MERGE_CRS` なら CRS も）。`REDO_TEXT`: 「作り直す（今の成果物は `work/backup/` に退避する。§3 の回答や人の修正は引き継がれない）」。`FLOW`: `STEP_MERGE_CRS` = true なら `merged`、それ以外は `normal` |
| 3 | 「## Step -1: CR_PROFILE Check」の後、「## Step 0: Mark In-Progress」の直前 | CRS |
| 4a | 「## Step -1: DEVELOPMENT_MODE Check」の後、「## Step 0: Identify Affected Repositories」の直前 | — |
| 5 | `FROM_STEP_C` の判定の後、「## Step -1: CR_PROFILE Check」の直前。`STEP_CROSS_ONLY` = true かつ `HAS_CROSS` = false（工程を飛ばすだけ）なら呼ばない | — |
| 6a | 「## Regression Rerun Entry」の後、「## Step 0: Reference Current Specs」の直前 | —。呼ぶ前に、下の「工程5 が対象外のとき」を行う |
| 7 | 「## Step -2: Open Items Gate」の直前 | — |
| 9 | 「## Step -0.5: Propagate CRS Changes」の直前 | — |

- **工程5 が対象外のとき（工程6a だけ）:** 工程4a が `✅`・`⏭️`、工程5 が `⬜`、工程5 の `STEP_CROSS_ONLY` が true（「## Resolve Step Profile」を `STEP: 5` で引く）、cross SPO が無い、のすべてに当てはまれば、Step Entry の前に工程5 を `⏭️ スキップ（対象外）` にする。
  工程4 はプロファイルの切り替えを勧めたとき、工程5 を `⬜` のまま残して `/xddp-06-design` も案内する（`xddp-04-specout/SKILL.md`「## Step D」）。人が切り替えずに工程6 を始めた時点で、対象外が決まる。記録しないと、工程6・7・9 の入口で毎回「前の工程が終わっていません」と出る。
- `resume`・`resume_gate` でも、値を決めるだけの手順（参照先の解決、知見ログ、ルールの読み込み等）は今と同じに行う。
- 終わった単位を飛ばすときは、その手順の「## Progress Update」も行わない。`resume_gate` では、ゲートに着くまでの「Mark In-Progress」と各手順の「## Progress Update」（例: 「## Step B」の `Step B: AIレビュー中`）をどれも行わない。ゲートに着く前にまた止まっても、ゲート待ちと分かるようにするため。

**例: 工程3**

**変更前:**
```
  4. Stop.

## Step 0: Mark In-Progress
（`MERGED_INTO_2` = `false` の場合のみ到達）
Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
```
**変更後:**
```
  4. Stop.

## Step -0.5: Step Entry
（`MERGED_INTO_2` = `false` の場合のみ到達）
Read `~/.claude/skills/xddp-common/procedures/step-entry.md`, apply "## Step Entry" with:
  CR: {CR}, CR_PATH: {CR_PATH}, STEP_NUM: 3, CR_PROFILE: {CR_PROFILE}, DEVELOPMENT_MODE: {DEVELOPMENT_MODE},
  TARGET_FILES: [{CR_PATH}/03_change-requirements/CRS-{CR}.md, {CR_PATH}/03_change-requirements/review/03_change-requirements-review.md]
→ let `ENTRY_ACTION`, `GATE_LABEL`, `DONE_UNITS`, `BEGUN_UNITS`, `SAVED_NOTES`, `OUTPUTS_CHANGED`, `STALE_REVIEWS`.
If `ENTRY_ACTION` = `stop`: stop here.
Read `~/.claude/skills/xddp-common/procedures/resume-units.md`（以降の各手順で守る）.

## Step 0: Mark In-Progress
（`ENTRY_ACTION` = `resume_gate` なら行わない）
Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
```
工程2・3 の残りの手順の変更は 3.5 に書く。

**引数を付けた再実行**

| 引数 | Step Entry |
|---|---|
| `/xddp-04-specout` の起点の指定 | 呼ぶ（引数なしと同じ） |
| `/xddp-05-arch --detail` | 呼ばない（状態を変えない入口） |
| `/xddp-05-arch --from-step-c` | 呼ばない（Step C まで進んだことを自分で確かめている） |
| `/xddp-06-design regression` | 呼ばない（状態を変えない入口。工程6a の途中でも使える） |

**理由:** 入口の確かめを1か所に置き、工程ごとの差を「位置」と「対象のファイル」だけにする。ブランチの作成や派生の後に置くと、「止める」を選んでも変更が残る。

### 3.4. `procedures/resume-units.md`（追加。変更前: なし）

各工程が守る決まりを1か所に書く。

1. 単位を始める前に `DONE_UNITS` を見る。終わっていれば飛ばし（その手順の「## Progress Update」も行わない）、`SAVED_NOTES` の値を使う。
2. 終わっていない単位を始めるときの、既にあるファイルの扱い（3.2 の表と同じ。`start` のときも同じ。例: 工程2 で CRS を作った後に、工程3 を行うプロファイルへ切り替えた CR では、前の CRS を退避してから作る）:
   - 成果物を作る単位（`ana`・`crs`）: 成果物があれば退避してから作り直す。
   - 1回目の AI レビュー（`#r1`）: レビューファイルがあれば、それだけを退避する。
   - それ以外（2回目以降のレビュー、修正 `#f{n}`、`gate:`、`final:`、`rulebook`）: 何も退避しない。出力に成果物が入っていても、今あるファイルをそのまま読んで続ける。修正役・レビュアーが読むファイルと、人の直しを残すため。
3. 既にある成果物を書き換える単位（本プランでは修正 `#f{n}` だけ）は、始めに `begin` を実行する。
4. エージェントが成功して戻り、出力ができたことを確かめたら、すぐに `done` を実行する。
5. 後の手順が使う注記・判定は、`done` の `--notes-stdin` で残す。
6. **工程自身が後から書き換えたファイルは `refresh` する。** 当たるのは、質問の回答を ANA に書いた後（1件ごと）。
   `refresh` の前に止まると人の修正と区別できないが、AI レビューが1回増えるだけである。
7. `resume`・`resume_gate` では、`snapshot-phase-baseline.md` を行わない（ブリーフの差分と所要時間を、最初に始めた時点から数えるため。所要時間には止まっていた時間が入る）。
8. **ゲート待ち（`resume_gate`）のときと `gate:` が `done` のときは、そのゲートより前の単位を、記録の有無によらず終わったものとして扱う。** ゲートに着いたことが、前の単位が終わった証拠になる。記録の無い CR や、`done` を付け忘れた CR で、人が直した成果物を作り直さないため。ただし、`STALE_REVIEWS`（3.3）が空でなければ、そのレビュー（3.6）は行う。
   出力の成果物が無くなっている単位には当てはめない（終わっていないとみなす。3.2）。
   **成果物を作る単位（`ana`・`crs`）を始めるときは、その前に、その単位自身と、それより後の単位の記録をすべて `drop` し、レビューファイルも退避する。** 取り消す範囲は 3.5 の表に書く。
   後の単位を取り消すのは、前の版のレビュー結果のまま、レビューしていない成果物を人に見せることや、人が確かめた後に作り直した成果物を、もう一度見せないまま完了することを防ぐため。
   その単位自身を取り消すのは、作り直しの途中でもう一度止まったときに、書きかけの成果物が「終わった・人が直した」と扱われるのを防ぐため。
   後の成果物（`merged` の `ana` をやり直すときの CRS）は、その単位を始めるときに 2. のとおり退避する。
9. 記録の失敗は ⚠️ で伝えて続ける（再開ができなくなるだけで、成果物には影響しない）。
10. **`init`・`drop` を実行したら、`DONE_UNITS`・`BEGUN_UNITS`・`SAVED_NOTES`・`OUTPUTS_CHANGED` を、その出力の値で置き換え、`STALE_REVIEWS` を空にする。** 工程の始めに読んだ値のままだと、取り消した単位を「終わっている」として飛ばすため。`init`・`drop` が失敗したときは、すべて空とし、`BEGUN_UNITS`・`DONE_UNITS` を使わずに今の単位から順に行う。

`xddp-common/SKILL.md`「## Procedures Index」に足す2行（変更前: なし）:
```
- `step-entry.md` — Step Entry: 工程の始めの確かめ（前の工程・続きからの再開）
- `resume-units.md` — Resume Units: 作業の単位の記録と、終わった単位の飛ばし方
```

**理由:** 記録の付け方が工程ごとに違うと、飛ばしてよいかの判断も工程ごとに変わる。

### 3.5. 工程ごとの単位

入力を記録するのは、成果物を作る単位（`ana`・`crs`）だけとし、それぞれの手順が今エージェントに渡している前の工程の成果物とする。
レビュー等の単位は `--inputs` を渡さない。渡すと、最後の記録がレビューのときの内容になり、成果物に入っていない変更が示されなくなるため。

| 工程 | 単位（この順に進む） |
|---|---|
| 2（`normal`） | `ana` → AI レビュー → 質問（Step B1.5） → `gate:Step B2` → 最終レビュー → `rulebook` |
| 2（`merged`） | `ana` → 質問（Step B1.5） → `crs` → CRS の AI レビュー → Excel → `rulebook`（ゲートは無い） |
| 3 | `crs` → AI レビュー → `gate:Step B2` → 最終レビュー → Excel |

成果物を作る単位を始めるときに取り消す記録（3.4 の 8.）:

| 工程 | 始める単位 | `drop --unit-prefix` に渡す名前 | 退避するレビューファイル |
|---|---|---|---|
| 2（`normal`） | `ana` | `ana review: gate: final: rulebook` | ANA のレビュー |
| 2（`merged`） | `ana` | `ana crs review: rulebook` | CRS のレビュー |
| 2（`merged`） | `crs` | `crs review: rulebook` | CRS のレビュー |
| 3 | `crs` | `crs review: gate: final:` | CRS のレビュー |

質問は、答えた行を尋ねない今の動きで足りるので単位にしない（回答は 3.4 の 6. で `refresh` する）。Excel はスクリプトなので毎回作る。
ゲートの単位名は `gate:{STEP_LABEL}`、最終レビューの単位名は `final:{STEP_LABEL}:{レビューファイル}` とする。

**飛ばした手順の値の求め方**

| 値 | 使うところ | 求め方 |
|---|---|---|
| `last_round` | 最終レビューの `REVIEW_ROUND` | レビューループを飛ばしたら、レビューファイルの「レビュー回数」を読む（ファイルが無ければ 0） |
| `UNANSWERED_COUNT` | 工程2 の完了の報告 | Step B1.5 を飛ばしたら、`ana_questions.py list` だけを実行し、`answered` が `false` の数とする |
| `CHANGED` | 最終レビューを行うか | `gate:Step B2` の `SAVED_NOTES` |
| `OPEN_COUNT` 等（工程3） | ゲートの案内 | 「## Check Open Items」は毎回行う |

**工程2 の変更**（`skills/xddp-02-analysis/SKILL.md`。書いていない手順は変えない）

| 箇所 | 変更前 | 変更後 |
|---|---|---|
| 「## Step 0: Import Knowledge from DOCS_DIR」の前 | なし | 「## Step -0.5: Step Entry」を足す（3.3 の例と同じ形。`STEP_NUM: 2`、`TARGET_FILES`・`REDO_TEXT`・`FLOW` は 3.3 の表） |
| 「## Step 0」「## Step A0」「## Step A0.5」 | 毎回行う | 同じ（値を決めるだけなので、続きからでも行う） |
| 「## Step 0.5」の Progress Update | 毎回 ``DETAIL_STEP: `Step A: ANA生成中` `` | `start` は同じ。`resume` は ``DETAIL_STEP: `再開（{DONE_UNITS の最後} の次から）` ``（`DONE_UNITS` が空なら `再開`）。`resume_gate` は行わない |
| 「## Step 0.5」の Snapshot Phase Baseline | 毎回行う | `start` のときだけ |
| 「## Step A-profile」手順2・3 | analyst を呼び、ファイルを確かめる | 単位 `ana`（入力: `01_requirements/`。出力: ANA）。`done` なら飛ばす |
| 同 手順3b | Step B1.5 をそのまま行う | `crs` が `done` なら尋ねず、`UNANSWERED_COUNT` だけを求める。それ以外は同じ |
| 同 手順5・6 | spec-writer を呼び、lint を行う | 2つで単位 `crs`（入力: `01_requirements/`・ANA。出力: CRS）。`done` にするのは、lint に `"level": "error"` が無いことを確かめてから。エラーで止まるときは、「再実行して「続きから」を選ぶと CRS を作り直します（今の CRS は `work/backup/` に移します）」と添える |
| 同 手順7 | 毎回 Progress Update | レビューループを飛ばすときは行わない |
| 同 手順8 | 「## Review Loop」 | `RESUMABLE: true` を足す |
| 同 手順9（Excel） | 毎回行う | 同じ |
| 同 手順10（Step B3） | そのまま行う | 単位 `rulebook`（下の「## Step B3」と同じ） |
| 同 手順11・12・12b | 11 工程2 を ✅ → 12 工程3 を ⏭️ → 12b `Set next command` | 順番を入れ替え、工程3 を ⏭️ にしてから工程2 を ✅ にする。工程2 の更新に ``NEXT_COMMAND: `/xddp-04-specout {CR}` `` を足し、12b の1行目を消す（括弧の説明は工程2 の更新に移す）。工程2 を先に ✅ にすると再開の記録が消え、間で止まったときに工程3 が `⬜` のまま残って「続きから」も選べないため |
| 「## Step A」 | analyst を呼び、ファイルを確かめる | 単位 `ana`（入力・出力は上と同じ）。`done` なら飛ばす |
| 「## Step B」 | Progress Update と「## Review Loop」 | `RESUMABLE: true` を足す。ループを飛ばすときは Progress Update を行わない |
| 「## Step B1.5」 | 未回答の行を尋ねる | `resume_gate` のときと `gate:Step B2` が `done` のときは尋ねず、`UNANSWERED_COUNT` だけを求める。手順4 の `answer` ごとに ANA を `refresh` する |
| 「## Step B2」のゲート | 「## Human Review Gate」 | `RESUMABLE: true`、`RESUME: {ENTRY_ACTION が resume_gate か}`、`GATE_OUTPUTS: [ANA, レビューファイル]` を足す。`gate:Step B2` が `done` なら開かず、残した `CHANGED` を使う |
| 「## Step B2」の最終レビュー | 「## Final Review Pass」 | `RESUMABLE: true`、``STEP_LABEL: `Step B2` `` を足す。`final:` が `done` なら飛ばす |
| 「## Step B3」 | 毎回行う | 単位 `rulebook`（出力なし）。人の答え（「スキップ」・候補0件を含む）を反映し終えたら `done`。追記の途中で止まったときは、今の Idempotency check（手順2）が記録の行で判断する |
| 「## Step C」 | Progress Update と `Set next command` | ``NEXT_COMMAND: `/xddp-03-req {CR}` `` を足し、`Set next command` の行を消す |

質問を `crs` の後に尋ねないのは、答えが ANA にだけ入り、CRS に ❓ 未決が残ったまま「未回答なし」と報告されるのを防ぐため。答えられなかった行の後からの直し方は、今の Step B1.5 手順5 の案内のとおり。

**工程3 の変更**（`skills/xddp-03-req/SKILL.md`。Step Entry と「## Step 0」は 3.3 の例）

| 箇所 | 変更前 | 変更後 |
|---|---|---|
| 「## Step 0」の Progress Update・Snapshot Phase Baseline | 毎回行う | 工程2 の「## Step 0.5」と同じ |
| 「## Step A0」 | 毎回行う | 同じ |
| 「## Step A」 | spec-writer を呼ぶ | 単位 `crs`（入力: `01_requirements/`・ANA。出力: CRS）。`done` なら飛ばす |
| 「## Step B」 | Progress Update、`CRS_NEXT_DOCUMENT_TYPE`、「## Review Loop」 | `RESUMABLE: true` を足す。ループを飛ばすときも `CRS_NEXT_DOCUMENT_TYPE` は決める（最終レビューが使う）。Progress Update は行わない |
| 「## Step B2」 | Check Open Items、ゲート、最終レビュー | 工程2 の「## Step B2」と同じ（`GATE_OUTPUTS: [CRS, レビューファイル]`） |
| 「## Step C」 | Progress Update と Excel | 同じ |
| 「## Step D」 | Progress Update と `Next command` | 3.8 の例 |

**理由:** 単位は、LLM を呼ぶ・人に尋ねるなど、やり直すと時間か人の手間がかかるところで区切る。スクリプトだけの手順は毎回行う。

### 3.6. AI レビューの再開

`review-loop.md` に任意の入力 `RESUMABLE`（既定 false）を足す。true のとき:

- レビュアーが戻ったら `review:{REVIEW_OUTPUT_FILE}#r{round}` を `done`、修正役を呼ぶ前に `#f{round}` を `begin`、戻ったら `done`、ループを抜けたら `review:{REVIEW_OUTPUT_FILE}` を `done` にする。出力はどれも成果物とレビューファイル。レビュアーは成果物を書き換えないが、レビューした内容を記録して、その後の人の直しを見分けるために渡す。
- 手順4 を次に変える。

**変更前:** `4. Initialize: round = 1, issues_remain = true`

**変更後:** `4. Initialize: issues_remain = true。round は、RESUMABLE が false なら 1、true なら次の表で決める。`

表の「最後の記録」は、`BEGUN_UNITS`・`DONE_UNITS` のうち `review:{REVIEW_OUTPUT_FILE}` で始まるものの最後とする（後にゲート等の記録があっても見ない）。ゲートを通ったため終わったものとして扱うとき（3.4 の 8.）は、「ループ全体が `done`」とする。

| 最後の記録 | 始め方 |
|---|---|
| ループ全体が `done` で、成果物が `STALE_REVIEWS` に無い | 飛ばす |
| ループ全体が `done` で、成果物が `STALE_REVIEWS` にある | 「## Final Review Pass」を1回だけ行う（`REVIEW_ROUND` はレビューファイルの「レビュー回数」+1。修正役は呼ばない。`RESUMABLE` は渡さず、`final:` として記録しない。ほかの値は、レビューループに渡された `DOCUMENT_TYPE`・`NEXT_DOCUMENT_TYPE`・`TARGET_FILE`・`REFERENCE_FILES`・`EXTRA_REVIEWER_PARAMS` をそのまま使い、`OUTPUT_FILE` は `REVIEW_OUTPUT_FILE` とする）。戻ったら、成果物とレビューファイルを `refresh` する（次の再開でまた対象にしないため） |
| `#r{n}` が `done` で、成果物が `OUTPUTS_CHANGED` にある | レビューの後に人が直している。下の「`#f{n}` が `done`」と同じ（n+1 回目のレビューから） |
| `#r{n}` が `done` で、成果物が `OUTPUTS_CHANGED` に無い | `round` = n とし、レビューファイルを読んで手順5b の判定から続ける（未対応の 🔴・🟡 が無ければ収束、`n < max_rounds` なら修正、`n ≥ max_rounds` なら ⚠️ を残して終わる。レビューファイルと progress.md に同じ ⚠️ の行が既にあれば足さない） |
| `#f{n}` が `begin` だけ | `round` = n とし、手順5c（横展開調査）からやり直して、n 回目の修正役をもう一度呼ぶ。`ADDITIONAL_FIXES` は会話の中にしか無いため。既に直っている箇所は、修正役が直さずに報告する |
| `#f{n}` が `done` | `round` = n+1 のレビューから。n+1 が `max_rounds` を超えるとき（最後の回の後に人が直した、止まっている間に設定を下げた等）は、レビューを1回だけ行い、修正はせずに手順5b の判定で終わる |
| 無い | 1 回目から |

- 最大の回数は変えない（止まる前の回も数える）。例外は、上の表で上限を超えたときの1回だけ。
- `max_rounds` が 0 なら、`RESUMABLE` によらず手順3 で終わる（今と同じ）。
- `final-review-pass.md` は任意の入力 `RESUMABLE`・`STEP_LABEL` を足し、手順2 の人の答えまで終えてから `final:{STEP_LABEL}:{OUTPUT_FILE}` を `done` にする（出力は成果物とレビューファイル）。
- `RESUMABLE: true` を渡すのは、工程2・3 のレビューループと、ゲートの後の最終レビューだけ。
  渡さない呼び出し（工程4〜7・9、`/xddp-01-req-assist` の `review-loop.md`・`final-review-pass.md`、`/xddp-11-specs` の `final-review-pass.md`、`propagate-crs-changes.md` の `final-review-pass.md`）は今と同じ動き。

**理由:** レビュー1回と修正1回はどちらも LLM の長い呼び出しなので、別々に記録する。始め方を手順5b に合わせるのは、上限を超えた修正や、レビューされない修正を出さないため。

### 3.7. `human-review-gate.md` と `xddp_gate_snapshot.py`

任意の入力 `RESUMABLE`（既定 false）、`RESUME`（既定 false）、`GATE_OUTPUTS`（`RESUMABLE` のときに渡す。その工程の成果物とレビューファイル。レビュー回数を 0 にした CR ではレビューファイルが無いので、ある物だけを記録する）を足す。渡すのは工程2・3 だけ。どちらも false の呼び出し（工程4〜6・9、`/xddp-01-req-assist`）は今と同じ動き（スナップショットに `step`・`label` が付くだけ）。

**手順2.5**
**変更前:** `… xddp_gate_snapshot.py snapshot --root {CR_PATH} --out {CR_PATH}/.gate-snapshot.json`
**変更後:** `… xddp_gate_snapshot.py snapshot --root {CR_PATH} --step {STEP_NUM} --label "{STEP_LABEL}" --out {CR_PATH}/.gate-snapshot.json`（`RESUME` = true なら行わない）

**手順4**
**変更前:** `… xddp_gate_snapshot.py diff --snapshot {CR_PATH}/.gate-snapshot.json`
**変更後:** `RESUME` = false なら変更前のまま。`RESUME` = true なら `… diff --snapshot {CR_PATH}/.gate-snapshot.json --step {STEP_NUM} --label "{STEP_LABEL}" --only {工程のフォルダ}`
- `--only` は、その工程のファイルだけを比べる（待つ間に他の工程が progress.md 等を変えるため）。
- スナップショットのファイルが無い、または `step`・`label` が違う・無いときは、エラーにせず `{"changed": true, "reason": "no-matching-snapshot"}` を返す（最終レビューを1回行うだけなので、安全側に倒す）。`--step` を付けない `diff` でファイルが無いときは、今と同じく終了コード 1。

**手順5**
**変更前:** `5. Return CHANGED.`
**変更後:**
```
5. `RESUMABLE` が true なら、この順に行う:
   a. 単位 `gate:{STEP_LABEL}` を `done` にする（`--outputs {GATE_OUTPUTS}`、`--notes-stdin` で `{"changed": {CHANGED}}` を残す）。
   b. Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
      CR_PATH: {CR_PATH}, STEP_NUM: {STEP_NUM}, STATE: 🔄 進行中, DETAIL_STEP: `{STEP_LABEL}: 最終確認中`
6. Return `CHANGED`.
```

- `GATE_OUTPUTS` を記録するのは、ゲートで人が直した後の内容を最後の記録にするため。記録しないと、最終レビューの途中で止まったときに人の直しが `STALE_REVIEWS` に入り、AI レビューが2回走る。
- 単位 `gate:{STEP_LABEL}` が `done` なら、呼び出し元はゲートを開かず、残した `CHANGED` で続ける。
- `INTRO_NOTE` は `SAVED_NOTES` から作る。未決の項目は毎回数え直す。
- `.DS_Store` と `~$` で始まるファイル（Office が開いている間に作る）を走査から外す。今はどちらも「変更あり」になる。

**理由:** 今はゲートを抜けても、次に状態を書く手順まで `👀 レビュー待ち` のままで、最終レビューの途中で止まるとゲート待ちと区別できない。記録（a）を先に書くのは、a と b の間で止まっても `entry` が正しく見分けるため。

### 3.8. 次のコマンド

- `update --next-command TEXT` は、「## 次に実行すべきコマンド」のコードブロックの中身を置き換える。節が無ければ stderr に警告して続ける。
- `xddp-common/SKILL.md`「## Progress Update」の Input に足す（変更前: なし）:
  `- NEXT_COMMAND（任意）: 「## 次に実行すべきコマンド」に書くコマンド。指定時だけ書き換える`
- 同 Process 手順1 のコマンド
  **変更前:** `… [--detail "{DETAIL_STEP}"] [--artifact-link "{ARTIFACT_LINK}"]`
  **変更後:** `… [--detail "{DETAIL_STEP}"] [--artifact-link "{ARTIFACT_LINK}"] [--next-command "{NEXT_COMMAND}"]`
- 各工程の「Set next command → …」「Next command → …」「次に実行すべきコマンド → …」「「## 次に実行すべきコマンド」欄に … を記録する」を、直前の Progress Update の `NEXT_COMMAND` に置き換える。工程7・10 では、間に「VCS commit」があるが、その前の Progress Update（工程8・10c）に付ける。分岐があって当てはまらない4か所は、下に書く。例（`xddp-03-req/SKILL.md`「## Step D」）:
  **変更前:**
  ```
    ARTIFACT_LINK: `[CRS-{CR}.md](03_change-requirements/CRS-{CR}.md)`
  Next command → `/xddp-04-specout {CR}`
  ```
  **変更後:**
  ```
    ARTIFACT_LINK: `[CRS-{CR}.md](03_change-requirements/CRS-{CR}.md)`,
    NEXT_COMMAND: `/xddp-04-specout {CR}`
  ```
- 直前の Progress Update が分岐の中にある、または分岐の前にある4か所:

  `xddp-03-req/SKILL.md`「## Step -1: CR_PROFILE Check」（2つの分岐のどちらを通っても書く）
  **変更前:** 手順1 の2つの Progress Update（`NEXT_COMMAND` なし）と、手順2「次に実行すべきコマンド → `/xddp-04-specout {CR}`」
  **変更後:** 手順1 の2つの Progress Update の両方に ``NEXT_COMMAND: `/xddp-04-specout {CR}` `` を足し、手順2 を消して番号を詰める

  `xddp-04-specout/SKILL.md`「## Step -1: DEVELOPMENT_MODE Check」手順1（直前の工程5 の更新は `STEP5_CROSS_ONLY` = true のときだけ行う）
  **変更前:**
  ```
       CR_PATH: {CR_PATH}, STEP_NUM: 4b, STATE: ⏭️ スキップ（対象外）, DETAIL_STEP: `-`
  …
     - 次に実行すべきコマンド → （`STEP5_CROSS_ONLY` = `true` の場合）`/xddp-06-design {CR}` ／
       （それ以外）`/xddp-05-arch {CR}`
  ```
  **変更後:**（後ろの「次に実行すべきコマンド →」の項は消す）
  ```
       CR_PATH: {CR_PATH}, STEP_NUM: 4b, STATE: ⏭️ スキップ（対象外）, DETAIL_STEP: `-`,
       NEXT_COMMAND: （`STEP5_CROSS_ONLY` = `true` の場合）`/xddp-06-design {CR}` ／（それ以外）`/xddp-05-arch {CR}`
  ```

  `xddp-04-specout/SKILL.md`「## Step D: Update progress.md」（`Else` の分岐に Progress Update が無い）
  **変更前:**
  ```
    CR_PATH: {CR_PATH}, STEP_NUM: 4b, STATE: ✅ 完了, DETAIL_STEP: `-`,
    ARTIFACT_LINK: `[CRS-{CR}.md](03_change-requirements/CRS-{CR}.md)`
  …
    Next command → `/xddp-06-design {CR}`
  Else:
    Next command → `/xddp-05-arch {CR}`
  ```
  **変更後:**（`Else if` の中の「Next command →」と、`Else` の分岐は消す。`ESCALATION_SUGGESTED` の分岐は変えない）
  ```
    CR_PATH: {CR_PATH}, STEP_NUM: 4b, STATE: ✅ 完了, DETAIL_STEP: `-`,
    ARTIFACT_LINK: `[CRS-{CR}.md](03_change-requirements/CRS-{CR}.md)`,
    NEXT_COMMAND: （`ESCALATION_SUGGESTED` = true の場合）渡さない ／
      （`STEP5_CROSS_ONLY` = `true` かつ `HAS_CROSS` = false の場合）`/xddp-06-design {CR}` ／（それ以外）`/xddp-05-arch {CR}`
  ```

  `xddp-10-test-run/SKILL.md`「## Step B」の、カバレッジ未達を人が承認した分岐（`If A:`。工程10c の更新が無い）
  **変更前:**
  ```
        CR_PATH: {CR_PATH}, STEP_NUM: 10b, STATE: ✅ 完了, DETAIL_STEP: `N/A`
  …
      and continue to next command.
  ```
  **変更後:**（「and continue to next command.」は「→ Step C へ進む。」にする）
  ```
        CR_PATH: {CR_PATH}, STEP_NUM: 10b, STATE: ✅ 完了, DETAIL_STEP: `N/A`,
        NEXT_COMMAND: `/xddp-11-specs {CR}`
  ```
- `/xddp-set-profile`・`/xddp-abort`・工程1・工程4 の「プロファイル確定待ち」の文言は今のままにする（コマンドではない文や独自の条件を持つため）。

**理由:** 「Next command → …」だけでは progress.md の欄に書くのか報告に出すのかが分からず、書き忘れても気づけない。

### 3.9. `/xddp-revise`「## 5.7. Align progress.md」（追加。変更前: なし）

「## 5.5. Propagate CRS Changes」の後、「## 6. Report in Japanese」の前に足す。
未対応の指摘が無くて止まるときも行う。「## 2. Load review items」の Case A:
**変更前:** `If OPEN_ITEMS is empty: report "未対応の指摘はありません" and stop.`
**変更後:** `If OPEN_ITEMS is empty: apply "## 5.7. Align progress.md", report "未対応の指摘はありません" and stop.`
（人がレビューファイルを直接 `✅ 対応済` にして ⚠️ だけが残った CR も、このコマンドで直せるようにするため。）

`DOC_TYPE` が `analysis`・`req`・`specout`・`arch`・`design`・`test` のとき、順に 2・3・4a・5・6a・9 を `STEP` とする。
1. 直したレビューファイル（`REVIEW_FILE`）に `⬜ 未対応` の 🔴・🟡 が残っていなければ、`note-remove --review-file {REVIEW_FILE}`（3.1.2）。ほかの repo・バッチの警告や、指摘以外の ⚠️ は残る。
2. `entry --step {STEP}` の `gate_waiting` が null でなければ、報告に添える。
   > 工程{STEP} は人のレビュー待ちのままです。別のセッションでゲートが開いていれば、そこで「レビュー完了」と入力してください。
   > {`resume.supported` が true なら} 開いていなければ `{工程のコマンド}` を再実行し、「続きから始める」が出たら選んでください（作り直しません）。

**理由:** 完了の手順は各工程のスキルに1か所だけ置く（1.2 の 4）。ここでは警告を実態に合わせ、戻る場所を示すだけにする。

### 3.10. `/xddp-status` と工程1 の案内文

- `/xddp-status`「## 2. Display for each CR」に足す（変更前: なし）: 状態が 🔄・👀・⏸ の工程で、`entry` の `resume.supported` が true かつ（`resume.available` が true か `gate_waiting` が null でない）なら、「`{工程のコマンド}` を再実行すると、続きから始められることがあります」と1行添える（プロファイルの切り替えで経路が変わった CR では選べないため、言い切らない。3.3 の手順4）。
- `/xddp-01-init` の案内文
  **変更前:** `…編集が終わったら本ファイルの工程1のステータスを手動で ✅ 完了 に更新してください。`
  **変更後:** `…編集が終わったら /xddp-02-analysis {CR} を実行してください（始めに編集が終わったかを確認し、工程1を ✅ 完了 にします）。`
- `/xddp-01-req-assist`「## Step 6: Hand over to the human」手順2 の案内文
  **変更前:** `…内容を仕上げ、終わったら本ファイルの工程1のステータスを手動で ✅ 完了 に更新してください。`
  **変更後:** `…内容を仕上げ、終わったら /xddp-02-analysis {CR} を実行してください（始めに編集が終わったかを確認し、工程1を ✅ 完了 にします）。`
  同じスキルの完了の報告（L336。「progress.md の工程1を ✅ 完了にして `/xddp-02-analysis {CR}` へ進む」）は「`/xddp-02-analysis {CR}` を実行する（始めに編集が終わったかを確認し、工程1を ✅ 完了 にする）」に変える。
- `/xddp-01-init`「### 6. Report in Japanese」（L262）
  **変更前:** `…内容を編集してから次のコマンドを実行してください。編集が終わったら progress.md の工程1のステータスも手動で ✅ 完了 に更新してください。`
  **変更後:** `…内容を編集してから次のコマンドを実行してください（始めに編集が終わったかを確認し、工程1を ✅ 完了 にします）。`
- README.md の `/xddp-01-req-assist` の説明（「人が REQ を仕上げて工程1を ✅ 完了にする」）も、工程2 の始めで確認して ✅ にすることに合わせる。

**理由:** 工程2 の始めが工程1 の完了を確かめるようになり、手で書き換える必要が無くなる（手で ✅ にしても今までどおり進む）。

### 3.11. `CLAUDE.md` の置き場所の規則

「### スキル配下のファイル」の中間ファイルの項に足す。

**変更前:**
```
…直す前の退避は `03_change-requirements/work/crs-rewrites/`、人が直した確認用 Excel の退避は `03_change-requirements/work/crs-excel-edits/`（照合の記録は `03_change-requirements/work/crs-excel-state.json`）に置く（`xddp_review_brief.py` がレビューの対象から外すのは、この深さの `work/` と、`03_change-requirements/work/`、工程1 の…
```
**変更後:**（Excel の退避の決まりは残す）
```
…直す前の退避は `03_change-requirements/work/crs-rewrites/`、人が直した確認用 Excel の退避は `03_change-requirements/work/crs-excel-edits/`（照合の記録は `03_change-requirements/work/crs-excel-state.json`）に置く。工程2・3 を作り直すときの成果物の退避は `{工程}/work/backup/` に置く（`xddp_review_brief.py` がレビューの対象から外すのは、この深さの `work/` と、`02_analysis/work/`・`03_change-requirements/work/`、工程1 の…
```

**理由:** 置き場所の規則を変えるときは `CLAUDE.md` と README の「ファイル構成」の図を更新する決まりがある（`CLAUDE.md` L144）。

---

## 4. 影響範囲

- 影響する工程: 2〜7・9（入口）、2・3（再開）、2〜11（次のコマンド）、`/xddp-revise`、`/xddp-status`、`/xddp-01-init`、`/xddp-01-req-assist`（案内文だけ）
- 共通プロシージャの呼び出し元: `review-loop.md`・`final-review-pass.md`・`human-review-gate.md` に `RESUMABLE` を渡すのは工程2・3 だけで、ほかの呼び出し元の動きは変わらない。
- 状態の表示（工程2・3）: ゲートを抜けてから最終レビューが終わるまで、`👀 レビュー待ち` ではなく `🔄 進行中`（`{STEP_LABEL}: 最終確認中`）になる。`👀` の状態で分岐するスクリプトは `xddp_progress.py check-in-progress` だけで、`🔄` も同じ扱いなので変わらない。
- 後方互換性: 進行中の CR でもそのまま動く。記録の無い CR では、ゲート待ちのときだけ「続きから」を出す。`step` の無い古いスナップショットは `CHANGED` = true として扱う。
- 途中で止まらない CR: 問いかけは増えない（プロファイルの切り替えの勧めを見送って工程6 へ進む CR も、3.3 の「工程5 が対象外のとき」により増えない。例外は、前の工程の指摘が残るとき、工程1 が ✅ でないとき、終わった工程2・3 をもう一度実行したとき）。工程2・3 では、単位ごとにスクリプトの呼び出しが1〜3回増える。
- smoke（非対話）: 対象の工程の各シードは、前の工程がすべて `✅`・`⏭️`、自分が `⬜` なので、状態による問いかけは出ない（`test-fixtures/scratch-workspace-min/seeds/*/progress.md` で確認）。
  シードにはレビューファイル（`*review*.md`）が無いので、未対応の指摘による問いかけも出ない。実装後に `entry` を全シードにかけて確かめ直す。
- 残るリスク:
  - 記録を付けるのは LLM の手順なので、`done` を忘れると、その単位は再開でやり直しになる（今の成果物は `work/backup/` に移してから作り直す。ゲートに着いた後なら作り直さない。3.4 の 8.）。
  - 後のプランを実装するまで、工程4〜7・9 の再実行は今と同じ（後のプランの 1.1）で、F-06 は工程2・3 でしか直らない。
  - 同じ間、工程4〜6・9 ではゲートを抜けても最終レビューが終わるまで `👀 レビュー待ち` のままなので、その間に `/xddp-revise` を行うと「人のレビュー待ちのままです」（3.9）と出ることがある。
- 他のプランとの重なり: 本プランを先に実装する。
  - PLAN-20261224-step-resume-4to9: 本プランのスクリプトと共通プロシージャを使う。
  - PLAN-20261223-ana-answers-reflection: 工程2 に「回答の反映」とその AI レビューを足すので、単位 `reflect` と、同じファイルに2回目のレビューループを回すときの単位名の区別を、そのプランで足す（本プランは `review:{レビューファイル}` を1つの工程で1回だけ使う前提）。`START_ROUND` は「追加のループの最初の回」、本プランの再開は「ループの中の続きの回」で、役割が違う。
  - PLAN-20261223-crs-review-readability: 3.1・3.2（Excel の作り方と、人が直した Excel の退避）は、本プランより先に実装済み（2026-12-24）。残りは本プランの後に実装し、工程3 のゲートの前に Excel・HTML を作る。続きからのときも、ゲートの前に毎回作り直す。
  - 上の2つのプランの本文は、本プランの確定後に合わせて直す。
- 範囲外で見つけた問題2件（工程5・6）は、後のプランの4節に記録した。

---

## 5. 確認項目

**スクリプト（unittest）**
- [x] `entry`: 前の工程が ✅・⏭️・👀・🔄 の各場合、未対応の件数（🔵 を数えない・`work/` を見ない・repo ごとと cross のレビューファイルを合わせて数える）、ゲート待ち（`--flow merged` では null）、`resume` の内容（単位の一覧・注記、`--profile`・`--mode`・`--flow` を渡したときと渡さないとき）、`req.notes`
- [x] `entry`: 工程4・5 を飛ばした CR と、CRS を工程2 で作る CR で、実際の前の工程のレビューファイルを見る。工程9 では空。`gate:{ラベル}` が `done` なら `gate_waiting` が null。要求書が無い・次のコマンドが `/xddp-01-req-assist` の場合
- [x] `update --keep-notes`: `✅ 完了` にしても `⚠️ 工程1:` の行が残る。付けなければ今と同じく消える
- [x] `xddp_resume.py`: 記録・照合、同じファイルを複数の単位が書く場合、`begin` だけの単位、`refresh`、出力が消えた単位（`done` に入らない）、`init`・`drop` が返す状態、入力と出力の両方で記録されたファイル、入力の変化（フォルダの直下に足した・消したファイルを含む。サブフォルダは見ない）、プロファイルの変化、`flow_changed`、壊れた記録（`status` は終了コード 0 で `broken`）、退避、終了コード 1・2
- [x] `note-remove --review-file`: そのファイルの行だけが消え、波紋調査の見送り等の ⚠️ とほかのレビューファイルの行が残る。絶対パスと相対パスのどちらで書かれていても消える
- [x] `--next-command`、`snapshot --step --label`、`diff --step --only`（スナップショットが無い・ラベルが違う場合を含む）、対象外のファイル、工程の完了時に記録が消えること、空の記録と、成果物がすべて消えた記録で `available` が false になること

**再開（CR の写しで、単位の記録を途中の状態にして再実行する）**

「続きから」を選んだときの動き（工程2 の2つの経路と工程3 で同じ。ゲートと最終レビューの行は、ゲートの無い経路には無い）:

| 止まった所 | 変化なし | 止まっている間に成果物を直した | 成果物を消した |
|---|---|---|---|
| 作成の途中 | その成果物を退避して作り直す | 左と同じ | 作り直す |
| 作成の後 | レビュー1回目から | 左と同じ | 作り直す |
| レビュー n 回目の途中 | n 回目のレビューから | 左と同じ | 作り直す |
| レビュー n 回目の後 | 判定から（修正か終了） | n+1 回目のレビューから | 作り直す |
| 修正 n 回目の途中 | n 回目の横展開調査と修正から | 左と同じ | 作り直す |
| 修正 n 回目の後 | n+1 回目のレビューから | 左と同じ | 作り直す |
| ループの後（ゲートの前） | 次の手順から | レビューを1回行い、次の手順へ | 作り直す |
| ゲート待ち | ゲートから | ゲートから。最終レビューを1回行う | ゲートを開かずに作り直す |
| 最終レビューの途中 | 最終レビューから | 最終レビューから（1回だけ） | 作り直す |
| ゲートを変更なしで抜けた後・最終レビューの後 | 残りの手順から | レビューを1回行い、残りの手順へ | 作り直す |

終わった単位が1つも無いときは「続きから」は出ず、「作り直す」を選ぶ。「作り直す」は、どこで止まっていても、成果物の作成と1回目の AI レビューから始まる。

- [ ] 上の表のとおりに動く。作り直しの途中でもう一度止めても、書きかけの成果物を終わったものとして扱わない
- [ ] CRS を工程2 で作る経路で ANA だけを消して再開すると、ANA から作り直し、CRS とそのレビューもやり直す
- [ ] CRS を工程2 で作る経路で、工程3 を `⏭️` にした直後に止めて再開しても、工程2 が ✅ になり、次のコマンドが `/xddp-04-specout` になる
- [ ] 工程2 で作った CRS が残り、工程3 が `⬜` の CR で工程3 を始めると、前の CRS とレビューファイルが退避される
- [ ] CRS ができた後に ANA を直し、「続きから」でレビューが進んだ後にもう一度止めても、ANA の変更が示される
- [ ] 記録が壊れたゲート待ちから続けても、以後の記録と再開ができる。記録の無い CR でゲートを変更なしで抜けた後に成果物を直すと、レビューが1回行われる
- [ ] 上限の回で止まって再開しても、同じ ⚠️ が2行にならない
- [ ] 工程2・3: 生成の途中／レビュー1回目の後／修正の途中／修正の後／ゲート待ち／最終レビューの途中の6通りで、終わった作業が繰り返されず、最後に ✅・次のコマンド・⚠️ がそろう。成果物が退避されるのは「生成の途中」だけで、ほかの5通りでは元の場所に残る
- [ ] 記録の無い CR をゲート待ちから続けても、ANA・CRS と人の直しが変わらず、最終レビューは2回目以降の回として行われる
- [ ] 工程2・3: ゲートで人が直した後、最終レビューの途中で止めて再開しても、AI レビューは最終レビューの1回だけ
- [ ] 工程2・3: ゲート待ちの間に人が直してから再開しても、AI レビューは最終レビューの1回だけ
- [ ] AI レビューの後に成果物を消して再開すると、作り直した成果物の AI レビューが1回目から行われる。ゲート待ちで成果物を消したときは、ゲートを開かずに作り直しから始まる
- [ ] レビュー回数を 0 にした CR でも、ゲートの記録と再開ができる
- [ ] 修正の途中から再開すると、横展開の箇所も直る
- [ ] 工程2（CRS を工程2 で作る経路）: ANA の後／質問の後／CRS の lint のエラー／CRS のレビューの途中の4通りで止めて再開し、完了する。`後で` とした行は、CRS ができた後の再開では尋ねず、未回答の件数が報告に出る
- [ ] 工程2: 途中で `/xddp-set-profile` により経路が変わると、「続きから」が出ない
- [ ] 工程2: 質問に1件答えて止め、再開しても AI レビューが増えない
- [ ] 最大の回数のレビューが終わって止まった状態から、修正をせずに ⚠️ を残して終わる
- [ ] レビュー1回目の後に止まり、`/xddp-revise` で指摘をすべて直して再開すると、2回目のレビューから始まる（工程2 の2つの経路と工程3）。最後の回の後に直したときは、レビューが1回だけ増え、修正はしない。直していなければ、レビューは増えない
- [ ] 工程3 が `⏭️` で CRS がある CR で工程3 を実行すると、「飛ばしています」と出て、「続きから」は出ない
- [ ] AI レビューの後に人が成果物を直して再開すると、レビューが1回だけ増え、もう一度再開しても増えない
- [ ] ゲート待ちから再開し、ゲートに着く前に止めても、次の再開でゲートに戻る
- [ ] 止まっている間に要求書を変える・足すと、そのファイルが示される
- [ ] 「作り直す」で、§3 の回答を持つ ANA が退避され、成果物の作成と1回目の AI レビューから始まる

**全体**
- [ ] 工程2 をゲート待ちに戻すと工程3 が止まる。「承知で進める」で履歴が残る
- [ ] 要求書作成支援の途中の CR で工程2 を実行すると、REQ が無ければ工程1 を ✅ にせずに `/xddp-01-req-assist` を案内する。REQ があれば、止めるか承知で進めるかを選べる（進むと、次のコマンドが `/xddp-02-analysis` になる）
- [ ] 工程1 が ✅ でない CR で工程2 を始めても、工程1 について尋ねるのは1回だけ
- [ ] 次のコマンドが、工程3 の統合済みの2つの分岐、工程4 の `new` の2通りと「## Step D」の3通り・「中断する」、工程10 の合格とカバレッジ未達の承認で正しく書かれる
- [ ] `⚠️ 工程1:` の行がある CR で工程2 を始めると、その行が示され、工程1 を ✅ にした後も残る
- [ ] 未対応の指摘が無く ⚠️ だけが残る CR で `/xddp-revise` を実行すると、その ⚠️ が消える
- [ ] 工程6: 工程4 がプロファイルの切り替えを勧めた CR（cross SPO なし）で、切り替えずに工程6 へ進むと、工程5 が `⏭️ スキップ（対象外）` になり、工程6・7・9 の入口で尋ねない
- [ ] 工程4〜7・9 に「続きから始める」「作り直す」が出ず、再実行の動きが今と変わらない
- [ ] `make test`（2026-12-24 に実施。エラーなし）、`make smoke-full PHASE=02`〜`07`・`09`（未実施）
- [ ] `sample-project`・`sample-multiproject` での動作確認は、上の再開の確認と工程4〜7・9 の入口の確認を、単一 repo・複数 repo の CR の写しで行うことで代える（2つのサンプルはリポジトリに無い）
- [x] スキルの同期: 「Next command →」等の書き方が `skills/` に残っていない（3.8 で今のままとしたものを除く）
- [ ] CLAUDE.md の記述（人の依頼を LLM の判断で拒否しない）と整合する。止める判断はスクリプトが読んだ状態によるもので、決めるのは人
- [ ] 特定ドメインへの偏りが無い

---

## 6. レビュー

AIレビュー結果: [plans/review/PLAN-20261223-step-entry-and-resume-review.md](review/PLAN-20261223-step-entry-and-resume-review.md)（分割後のレビュー）

分割前のレビュー（4回、指摘43件）: [plans/review/PLAN-20261223-step-entry-and-resume-review-v1.md](review/PLAN-20261223-step-entry-and-resume-review-v1.md)。節番号・行番号は分割前のプランを指す。
未対応の6件のうち、#38〜#42 は後のプランの 1.5 に引き継いだ。#43（この節が古い）は、この節の書き直しで直した。

---

## 7. 承認

| 項目 | 内容 |
|---|---|
| 承認者 | tsuna44 |
| 承認日 | 2026-12-24 |
| 備考 | 2026-12-24 に実装し、`setup.sh` で `~/.claude/` へ反映した。確かめたのは、`make lint`（errors=0。warnings=2 は `invoke-reviewer.md` の検査B で、実装前からあるもの。検査I の warning は無し）、`make unit`、全シードでの `entry`（余計な問いかけが出ない）、工程3 のシードの写しでの記録と `entry` の返す値（作成の途中〜最終レビューの後の各段階）。**未実施:** `make smoke-full PHASE=02`〜`07`・`09` と、スキルを実際に動かす再開・入口の確認（5節で `[ ]` の項目）。 |
