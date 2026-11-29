# PLAN-20261129-specout-handoff-contracts

作成日: 2026-11-29  
ステータス: **実装完了**（2026-11-29 人が承認・同日実装。make test 緑。smoke-full はユーザーが実施）

---

## 1. 背景・目的

`docs/specout-handoff-diagnosis-2026-11.md`（以下「診断」）は、工程4a（`xddp-04-specout`）と `xddp-investigate`・ripple 系・`specout-finish` の
書く側と読む側の食い違いを27件挙げた（🔴1・🟡11・🔵15）。診断の時点で Claude が両側を読んで確かめたのは3件（B#1・A#1・A#4）だけだった。

本プランの作成にあたり、残りの24件も含めて27件すべてを、HEAD（ff3b2f9）で両側を読んで確かめた。すべて今も残っている（§1.1）。
本プランはその27件を直す。重なる3組（A#11＝B#3、A#7＝B#7、A#3〜B#10 は同じ行）は1件として直す。

### 1.1 確かめた結果（HEAD ff3b2f9）

行番号は 2026-11-29 に HEAD で測った値。診断の行番号（193b2d4）からずれているものがある。

| # | 確かめた結果 | 根拠（HEAD） |
|---|---|---|
| A#1 | 残っている | `agents/xddp-specout-document-agent.md:69-70`（落とせと言う）、`templates/04_specout-summary-template.md:75`（§4.1 は「ファイルパス」列を持つ） |
| A#2 | 残っている | `module-documentation.md:69`（観察メモの非機能特性は6列）、`templates/04_specout-summary-template.md:254`（§5.6 は5列・ファイルパスなし）、document agent `:99`（規則は §4 だけ） |
| A#3 | 残っている | document agent `:96-97, 109-111`（「既にあれば置換」だけ）、`specout_bfs.py:7864-7867`（`[自動転記]` 以外の行をすべて残す） |
| A#4 | **残っている**（ff3b2f9 では直っていない） | `SKILL.md:974`（「直したら SPO の仕上げで再検査され §5.8 に反映される」）。A3 で動くのは Final Review Pass だけ（`SKILL.md` の `If CHANGED:`）。ff3b2f9 は Specout Finish 4.9.1 を直したが、A3 から Specout Finish は呼ばれない |
| A#5 | 残っている | テンプレートの「空欄のまま残っていれば再実行で書く」（summary-template `:33, 48, 65, 203, 210, 237, 261, 289`）。実際は `inputs_changed` なら起動して置き換える（`specout-finish.md:161-163`、document agent `:60-61`） |
| A#6 | 残っている | `impact_hypotheses.py:523-524`（`人の判断:` でも `related_not_located`）。同 `:525-527` の `human_rejected` は `人の判断:` を外している。`impact-hypotheses.md:91, 122`（その行は変えない） |
| A#7＝B#7 | 残っている | prelim agent `:24-52`（モードの印が無い）。渡すキー: initial `SKILL.md:257-281`、hypotheses `SKILL.md:323-339`、additional `specout-finish.md:72-98`、requested `xddp-investigate/SKILL.md:173-180` |
| A#8 | 残っている | prelim agent `:150-151` |
| A#9 | 残っている | `SKILL.md:744-754`（§1 が無い・節名の言い換え）、cross テンプレート `:12, 24, 35, 118`（§7 の見出しに「CRUD」） |
| A#10 | 残っている | prelim agent `:207`（§1・§8 を書く）、summary-template `:12, 299`（「書き手: スクリプト」） |
| A#11＝B#3 | 残っている | `SKILL.md:983`、`specout-finish.md:156-157`、`xddp-investigate/SKILL.md:222` |
| A#12 | 残っている | `module-documentation.md:98-104`（値は「シングルトン」。「…/シングルトン混在」は混在の書き方の例）、summary-template `:228`（値に「シングルトン混在」） |
| A#13 | 残っている | `SKILL.md:911, 929-931`。`AFFECTED_REPOS` は `REPOS_KEYS` の写しで（`xddp-common/SKILL.md`「## Resolve Affected Repos」）、`cross` は `REPOS:` のキーに使えない |
| B#1 | 残っている | `ripple-count-check.md:52-54`、`SKILL.md:693-696`（`pending` が false で行が無ければ何もしない） |
| B#2 | 残っている | `RERUN_COMMAND` = `/xddp-investigate {CR} ripple --name {NAME} --repo {repo}`（`xddp-investigate/SKILL.md:84`、`xddp-05-arch/SKILL.md:261`）。取り除くと、`xddp-investigate/SKILL.md:70-74` でシンボルが無ければ「シンボルを求めて停止」、`arch-` の名前にシンボルを付ければ停止 |
| B#4 | 残っている | `specout_bfs.py:8224`（`sections_missing`）、`specout-finish.md:141`（保持するキーに無い）。md で `sections_missing` を読む箇所は無い（grep） |
| B#5 | 残っている | `ripple-count-check.md:55`（追記の文。Input `:9-10` にキーが無い）、`ripple-wave-loop.md:219-221`（渡していない） |
| B#6 | 残っている | `xddp-investigate/SKILL.md:141`（`running` なら `finish` を案内）、同 `:117-119`（`finish` は Step 2 の手順2以降。工程4a が完了かを見ない） |
| B#8 | 残っている | classifier `:29, 34`（`{OUTPUT_DIR}/work/waves/…`）、`ripple-wave-loop.md:162-163`（`{WAVES}…`） |
| B#9 | 残っている | `xddp-investigate/SKILL.md:13, 70`（`initial` で**始まる**名前）、`specout_bfs.py:4698`（`initial` は完全一致） |
| B#10 | 残っている | summary-template `:318`（document agent は非機能の懸念だけ） |
| B#11 | 残っている | `specout-finish.md:168`（出どころが書かれていない）。`specout_bfs.py:8166, 8225`（分割パスでは `module_docs_written` に資料のパス、統合パスでは空） |
| B#12 | 残っている | `specout-finish.md:109`（影響仮説のファイルが新しいときだけ）。`check` は台帳から `related_undocumented` を求める |
| B#13 | 残っている | `specout-finish.md:12`（`IS_MULTI` は Input の行だけに出る） |
| B#14 | 残っている | documented-files-template `:3`。台帳を読む関数は `cmd_seed_preview`・`cmd_doc_targets`・`cmd_prelim_metrics`・`_doc_plan`（assemble-spo 等）・`module_docs`・`_request_pairs`（doc-request）と `impact_hypotheses.py read_ledger_files` |

### 1.2 確かめて分かった、診断に無いこと

- **B#1・B#2 の範囲:** 取り除いて `{RERUN_COMMAND}` を再実行しても作り直されないのは `callslot`・人の調査・`arch-*` の3種類。
  `initial` は `/xddp-04-specout {CR}` の再実行でシード確認から作り直される（`SKILL.md:203`）。クロスリポジトリ伝播の調査（`cross-*`）は
  `run-remove` が伝播の記録を `deferred` に戻すので（`specout_bfs.py` `cmd_run_remove`）、次の `/xddp-04-specout {CR}` で作り直される。
- **やり直しには2種類ある:** 件数の不一致・判定エンジンの切り替え・状態ファイルの破損は、**同じシードで**やり直せばよい。
  一般語のシード・投入シンボル0件（`search` exit 4。`ripple-wave-loop.md`「### 調査を取り除く案内」）は、**シードを変えて**やり直す必要がある。
  今の案内はどちらも「取り除いて `{RERUN_COMMAND}` を再実行」の1通り。
- **A-cross の指示のドメインの偏り（ボーイスカウト）:** `SKILL.md:738, 740` の「HTTP API calls from one repo to another」「Shared database tables」は、
  CLAUDE.md「適用ドメインの中立性」に反する（A#9 と同じ箇所を直すので一緒に直す）。

### 1.3 目的

- 波紋調査のやり直しを、調査の種類とやり直しの理由（同じシード／シードを変える）によらず、案内どおりに行えば必ずやり直せるようにする（B#1・B#2・B#5）。
- SPO の仕上げで「何が書き直されるか」「人が直したものがいつ反映されるか」を、実際の動きと一致させる（A#3〜A#5・A#10・A#11・B#3・B#4・B#11〜B#13）。
- エージェント・テンプレート・スクリプトの間の列・語彙・入力の食い違いをなくす（A#1・A#2・A#6〜A#9・A#12・A#13・B#6〜B#10・B#14）。

---

## 2. 変更対象ファイル

`CC/` = `ClaudeCode/.claude/`。

| ファイル | 変更種別 | 概要 | 指摘 |
|---|---|---|---|
| `CC/skills/xddp-04-specout/scripts/specout_bfs.py` | 修正 | `run-reset` を足す（`run-add` のエラー文も）。`run-adopt`・`run-unadopt`・`run-list` の採用の印の扱い。`assemble-spo` が `doc_agent_needed` を出し、それが true のときに §9 の document agent の行を消す | B#1・B#2・A#3 |
| `CC/skills/xddp-04-specout/scripts/tests/test_specout_bfs.py` | 修正 | `run-reset`・§9 の行の消去のテスト | 同上 |
| `CC/skills/xddp-common/procedures/ripple-redo.md` | **追加** | 「## Ripple Redo」: 調査の種類・やり直しの理由・採用の有無・工程4a の状態から、人への案内の文を決める | B#1・B#2・B#5 |
| `CC/skills/xddp-common/SKILL.md` | 修正 | 「## Procedures Index」に `ripple-redo.md` を足す | 同上 |
| `CC/skills/xddp-common/procedures/ripple-count-check.md` | 修正 | 取り除く案内を Ripple Redo に替え、追記の文の行を消す | B#1・B#2・B#5 |
| `CC/skills/xddp-common/procedures/ripple-engine-check.md` | 修正 | 選択肢3 を Ripple Redo の `{REDO_TEXT}` に替え、示す側が Ripple Redo を適用する旨を足す | B#1・B#2 |
| `CC/skills/xddp-common/procedures/ripple-wave-loop.md` | 修正 | 「### 調査を取り除く案内」の見出しは残し中身を Ripple Redo に替え、`SEED_GATE_NOTE` を消す。exit 5 で提示文を示す3か所は `{REDO_TEXT}` を展開して示す | B#1・B#2・B#5 |
| `CC/skills/xddp-common/procedures/ripple-wave-resume.md` | 修正 | 取り除く案内を Ripple Redo に替える。exit 5 で提示文を示すときは `{REDO_TEXT}` を展開して示す | B#1・B#2 |
| `CC/skills/xddp-common/procedures/ripple-run.md` | 修正 | 手順2（`missing`）の案内を Ripple Redo に替える | B#1・B#2 |
| `CC/skills/xddp-common/procedures/specout-finish.md` | 修正 | 4.9.1 の条件に台帳を足す。`sections_missing` を伝える。`MODULE_DOC_FILES` の出どころ。`REWRITTEN_SECTIONS` に §9・§10。`IS_MULTI` を消す。document agent の起動の条件を `doc_agent_needed` にする。「### 途中で止まった場合」の節の列挙 | A#3・B#3・B#4・B#11・B#12・B#13 |
| `CC/skills/xddp-04-specout/SKILL.md` | 修正 | A3 の案内と、影響仮説を直したときの仕上げのやり直し（`RERUN_COMMAND` の値・止まったときの人の確認）。`ENGINE_BLOCKED_REPOS` の提示文の再掲で Ripple Redo を適用する。人が取り消した `callslot` を続きの経路で採用しない。`SEED_GATE_NOTE`・追記の文を消す。A-cross の節名・§1・ドメイン中立。A2 の cross の分岐を消す。Specout Finish に `IS_MULTI` を渡さない | A#4・A#9・A#11・A#13・B#5・B#13 |
| `CC/skills/xddp-investigate/SKILL.md` | 修正 | 名前の規則。`finish` が工程4a の完了を確かめる。`unadopt` の `reset_mark_cleared` の扱い。`document` の案内。書き直される節。`IS_MULTI` を渡さない | B#3・B#6・B#9・B#13 |
| `CC/skills/xddp-05-arch/SKILL.md` | 修正 | Specout Finish に `IS_MULTI` を渡さない | B#13 |
| `CC/agents/xddp-specout-document-agent.md` | 修正 | 列を落とす規則。§9 の行の書き方（足す・「なし」の置き換え・番号）。§7 は節を丸ごと置き換える | A#1・A#2・A#3 |
| `CC/agents/xddp-specout-prelim-agent.md` | 修正 | Inputs にモードの印。hypotheses の手順1 の重複した Read を消す | A#7・B#7・A#8 |
| `CC/agents/xddp-specout-classifier-agent.md` | 修正 | `CHUNK_FILE`・`OUT_FILE` の書き方 | B#8 |
| `CC/skills/xddp-common/scripts/impact_hypotheses.py` | 修正 | `人の判断:` の行を `related_not_located` から外す | A#6 |
| `CC/skills/xddp-common/scripts/tests/test_impact_hypotheses.py` | 修正 | 上のテスト | A#6 |
| `CC/skills/xddp-04-specout/impact-hypotheses.md` | 修正 | 不足の表の `related_not_located` に「根拠が `人の判断:` で始まる行は対象外」を足す | A#6 |
| `CC/skills/xddp-04-specout/templates/04_specout-summary-template.md` | 修正 | 書き手のコメント（§1・§8・LLM の欄・§9 の注記と表の上の書き手のコメント・§10）、§5.5 の値 | A#5・A#10・A#12・B#10 |
| `CC/skills/xddp-04-specout/templates/04_specout-cross-repo-template.md` | 修正 | §7 の見出し | A#9 |
| `CC/skills/xddp-04-specout/templates/04_specout-documented-files-template.md` | 修正 | 台帳を読むものの注記 | B#14 |
| `README.md` | 修正 | `specout_bfs.py` の説明に `run-reset` | — |
| `docs/adr/ADR-0039-ripple-redo.md` | **追加** | やり直しを2種類に分け、同じシードのやり直しは調査の行を残して状態だけを退避する理由 | B#1・B#2 |
| `docs/adr/README.md` | 修正 | ADR の索引に ADR-0039 を足す | — |
| `docs/specout-handoff-diagnosis-2026-11.md` | 修正 | 冒頭の「PLAN-20261122-specout-handoff-contracts の予定」を本プランの名前に直す | — |

---

## 3. 変更内容

### 3.1 塊1: 波紋調査のやり直し（B#1・B#2・B#5）

#### 3.1.1 `specout_bfs.py` に `run-reset` を足す

**変更前:** 調査をやり直す手段は `run-remove`（`cmd_run_remove`）だけ。`run-remove` は `runs.json` の行を消し、`ripple/{run}/` を
`ripple/_removed/{run}-{日時}/` へ移す。行に記録していたシード（`seeds`）・由来・`entry_identity` も消える。

**変更後:** `run-reset --repo-dir DIR --run RUN --today TODAY` を足す。
- `runs.json` の行は残す（`run`・`origin`・`created`・`approach`・`reason`・`seeds`・`entry_identity`）。採用は取り消す
  （`adopted` = false。`adopted_by`・`adopted_on` は空にする）。`unadopted_by`（人・工程5 が採用を取り消した印）は残す。
  やり直し前に採用していた（`adopted` が true、または前回の `run-reset` の印 `adopted_before_reset` が true）なら、行に `adopted_before_reset: true` を書く
  （続きの調査がもう一度やり直しになっても、元の採用を案内に残すため）。
- `run-adopt` は採用するときに `unadopted_by`・`unadopted_on` を空にし、`run-adopt`・`run-unadopt` はどちらも `adopted_before_reset` を消す
  （どちらも人・工程の最新の判断なので、前の印を残さない）。今の `cmd_run_unadopt` は `adopted` が true のときしか行を書き換えない（`specout_bfs.py:4838-4842`）ので、
  `adopted` が false で `adopted_before_reset` が true の行（やり直し中の調査）も対象にする: 印を消し、`unadopted_by`・`unadopted_on` を書き、`changed` = true と
  `reset_mark_cleared` = true を返す（それ以外は `reset_mark_cleared` = false）。
  `xddp-investigate/SKILL.md`「### `adopt --name 名前` ／ `unadopt --name 名前`」: stdout の `reset_mark_cleared` が true なら、「やり直し中の調査 `{NAME}` を、完了後に採用しないようにしました（SPO は変わりません）」と伝えて終わる
  （Step 1.5・Step 2 は行わない。`run-reset` で採用は既に外れており、SPO の採用した調査の集合は変わらないため）。`unadopted_by` を読む手順はどれも「今は採用されていない」ときの判定だけ
  （`SKILL.md:466, 635-636, 694`）なので、採用し直した調査の `unadopted_by` を空にしても既存の判定は変わらない。
- `run-list` の行の項目に `adopted_before_reset` を足す。
- `ripple/{run}/` があれば `ripple/_removed/{run}-{日時}/` へ移し（`run-remove` と同じ名前の付け方）、空の `ripple/{run}/` を作る。
  これで `run-list` の `state` は `not-started` になる（`_run_status`）。
- 行が無ければ exit 1（`_require_run` と同じ）。
- `initial`・`cross-*` は exit 1 で拒む（stderr「`initial`・`cross-*` は `run-remove` で取り除いて再実行する」）。
  `initial` は Step A-Seed、`cross-*` は伝播の記録から作り直す仕組みがあり、行を残すとその仕組みと二重になるため。
- stdout: `{"ok": true, "run", "was_adopted", "moved_to"}`。
- `cmd_run_add` のエラー文「調査 `{run}` は既に記録にあります（やり直す場合は run-remove で取り除いてください）」（`specout_bfs.py:4783`）を
  「（同じシードでやり直す場合は run-reset、取り除く場合は run-remove）」にする。
- 採用を取り消すのは、探索の状態を退避した調査の結果を SPO に残さないため（`adopted_unreadable` で Specout Finish が止まるのも避ける）。
  採用し直す手段は、Ripple Redo の案内が調査の種類ごとに示す（3.1.2）。

`not-started` の行は、既存の手順がそのまま続きとして扱う:
- `callslot`: `SKILL.md`「### 同じ呼び出し口の関数の調査」の `pending` が false・`state` が `not-started` → 続ける。
  ただし今の続きの経路は `REPO_RUNS` の `adopt: true` で完了時に採用するので、人が取り消した `callslot` を `run-reset` すると黙って採用し直される
  （同節の「人が取り消した `callslot` を作り直さず、採用し直さない」に反する）。そこで同節の `pending` が false の分岐を次のように直す:
  - 変更前: 「`callslot` の行の `state` が `in-progress`・`not-started` → 続ける。」／`REPO_RUNS[repo]` の `adopt: true`
  - 変更後: 「`callslot` の行の `state` が `in-progress`・`not-started` → 続ける（行の `unadopted_by` が空でなければ、`REPO_RUNS[repo]` の `adopt` を false にする。人・工程5 が取り消した調査を採用し直さない）。」

- 人の調査・`arch-*`: `xddp-investigate/SKILL.md` `ripple` 手順2・3 で、シンボル無しの続きとして手順4へ進む。
- "## Ripple Run" 手順1: `not-started` ならシンボルと `entry_identity` を行から取って初期化する（判定エンジンはそのときの
  `EFFECTIVE_SLICE_ENGINE`。`SPECOUT_SLICE: off` で再実行すれば規則判定になる）。

**理由:** 「同じシードでやり直す」には、シードを記録した行を消す必要が無い。行を消すと、作り直す手段が調査の種類ごとに違い、
`callslot`（人の取り消しと区別できない）・`arch-*`（名前の規則で止まる）は作り直せない。

#### 3.1.2 共通プロシージャ `ripple-redo.md`（「## Ripple Redo」）を足す

**変更前:** 5つのプロシージャに取り除く案内があり、どれも「`run-remove` で取り除き、`{RERUN_COMMAND}` を再実行」の同じ文（`ripple-count-check.md:52-54`、
`ripple-engine-check.md:34-37`、`ripple-wave-loop.md:39-44`、`ripple-wave-resume.md:15-16`、`ripple-run.md:58-59`）。
工程4a の初回の調査だけ、工程4a の2か所が追記の文を渡す（`SKILL.md:213` の件数一致検証、`SKILL.md:624` の `SEED_GATE_NOTE`）。

**変更後:** 新しいプロシージャ。

```
# Ripple Redo

> xddp-common の共通プロシージャ。波紋調査のやり直しを人に案内するプロシージャ（ripple-count-check・ripple-engine-check・
> ripple-wave-loop・ripple-wave-resume・ripple-run）から apply される。

## Ripple Redo

**Input:** `CR`, `CR_PATH`, `repo`, `run`, `TODAY`, `REASON`（`same-seeds`＝同じシードでやり直す／`new-seeds`＝シードを変えてやり直す）,
`ENGINE_OFF`（任意。true なら「`SPECOUT_SLICE: off` で」を添える）
**Output:** `REDO_TEXT`（人に示す文。呼び出し元がそのまま示す）

`{O}` = `{CR_PATH}/04_specout/{repo}`。`PY` = `command -v python3 || command -v python` の結果。

1. Run via Bash: `"$PY" ~/.claude/skills/xddp-04-specout/scripts/specout_bfs.py run-list --repo-dir {O}` → `{run}` の行の `adopted` または `adopted_before_reset` が true なら `WAS_ADOPTED` = true、`unadopted_by` を `UNADOPTED_BY` とする
   （行が無ければ false・空）。人が退避のコマンドを実行する前の採用の有無を読む。
2. Run via Bash: `"$PY" ~/.claude/skills/xddp-common/scripts/xddp_progress.py show --cr-path {CR_PATH} --step 4a` → `state` が `✅ 完了` なら `SPECOUT_DONE` = true。
   （どちらも exit 非0 なら false として続ける。案内の文を作るだけなので止めない。）
3. `{run}` の種類で次の表から文を選ぶ。`{ADOPT}` は `WAS_ADOPTED` が true なら ` --adopt`、false なら空。

| 調査 | `same-seeds` | `new-seeds` |
|---|---|---|
| `initial` | `run-remove` → `/xddp-04-specout {CR}`（下調べ資料と候補表は残り、シード確認〔Step A-Seed〕から再開します） | 同じコマンド。加えて「候補表 `work/seed-candidates.md` で採否を見直すか、`/xddp-04-specout {CR} {識別子またはファイルパス…}` で起点を追加してください」 |
| `cross-*` | `run-remove`（伝播の記録が未投入に戻る）→ `/xddp-04-specout {CR}` | `run-remove` →「シードを変えてやり直す手段はありません（シードは Step A-cross が書く cross SPO の §4 から決まり、再実行すると取り除いた組は同じシンボルで再試行されます）。再試行させない場合は `xddp.config.md` の `SPECOUT_CROSS_PROPAGATE` を `false` にしてから `/xddp-04-specout {CR}` を再実行し、必要なら別のシンボルで `/xddp-investigate {CR} ripple{ADOPT} --repo {repo} {シンボル…}`（人の調査）として作ってください」 |
| `callslot` | `run-reset` → `WAS_ADOPTED` が false で `UNADOPTED_BY` が空でなければ `/xddp-investigate {CR} ripple --name callslot --repo {repo}`（取り消された調査なので採用しない）。空なら、`SPECOUT_DONE` が false で `/xddp-04-specout {CR}`（同じ呼び出し口の関数の調査として続け、完了したら採用する）、true で `/xddp-investigate {CR} ripple --name callslot --repo {repo} --adopt` | `run-remove` → 別のシードで `/xddp-investigate {CR} ripple{CS_ADOPT} --repo {repo} {シンボル…}`（人の調査として作る）。`{CS_ADOPT}` は、`WAS_ADOPTED` が true または `UNADOPTED_BY` が空なら ` --adopt`、それ以外（人・工程5 が取り消した調査）は空 |
| `arch-*` | `run-reset` → `/xddp-investigate {CR} ripple --name {run} --repo {repo}`。`WAS_ADOPTED` が true なら「完了後、`/xddp-05-arch {CR}` を再実行すると、工程5 の Step C で採用方式の調査なら採用し直されます（工程5 は最初から流れ直し、工程5 の進捗も進行中に戻り、DSN の作り直し・人のレビュー・CRS への反映まで行います）」を添える（`xddp-investigate/SKILL.md:95-96` の `arch-*` の完了の案内と同じコマンド） | `run-remove` → `/xddp-05-arch {CR}` を再実行する（方式検討エージェントが申告し直す。申告の確認で人がシンボルを直せる。工程5 は最初から流れ直し、DSN の作り直し・人のレビュー・CRS への反映まで行う）。補足: 調査だけ先に見たい場合は `/xddp-investigate {CR} ripple --repo {repo} {シンボル…}` で人の調査として作る（採用しない。次に工程5 を再実行したときに方式検討エージェントが読む） |
| それ以外（人の調査） | `run-reset` → `/xddp-investigate {CR} ripple --name {run} --repo {repo}{ADOPT}` | `run-remove` → `/xddp-investigate {CR} ripple --name {run} --repo {repo}{ADOPT} {新しいシンボル…}` |

`callslot` を工程4a の完了後に `/xddp-04-specout {CR}` で続けさせないのは、工程4a の完了後の再実行は Step 0.6 から流れ直し、Step B の CRS 更新まで
行うため（`SKILL.md` に完了済みの再実行を止める判定は無い）。`/xddp-investigate` の `ripple` は、続きの調査を完了させて採用し、Step 2 で SPO に反映する。
`initial`・`cross-*` の行は `/xddp-04-specout {CR}` のほかにやり直す手段が無い。`SPECOUT_DONE` が true なら、表の文に「工程4a は完了済みのため、再実行すると
Step 0.6 から流れ直し、cross SPO の書き直し（Step A-cross。人が直した cross SPO は残りません）と Step B の CRS の更新まで行います」を添える。

コマンドの書き方: `run-remove`＝`specout_bfs.py run-remove --repo-dir {O} --run {run} --today {TODAY}`（`ripple/_removed/` に退避されます）、
`run-reset`＝`specout_bfs.py run-reset --repo-dir {O} --run {run} --today {TODAY}`（調査の記録とシードは残し、探索の状態を `ripple/_removed/` に退避します）。
`ENGINE_OFF` が true なら、再実行のコマンドの前に「`xddp.config.md` の `SPECOUT_SLICE` を `off` にして」を添える。
`REDO_TEXT` = 「{退避のコマンド} で{取り除き／やり直しの準備をし}、{再実行のコマンド} を実行してください。{表の補足}」。
```

`xddp-common/SKILL.md`「## Procedures Index」に `- \`ripple-redo.md\` — Ripple Redo: 波紋調査のやり直しの案内（調査の種類とやり直しの理由で文を選ぶ）` を足す。

**理由:** 5つのプロシージャの案内を1か所にまとめ、調査の種類・採用の有無・工程4a の状態ごとに正しいやり直し方を示す。
採用済みの調査も、`extend` で `in-progress` に戻った後の Ripple Engine Check（`ripple-run.md:65-68`）等でやり直しの対象になるため、採用の有無を案内に入れる。工程4a の初回の調査の追記の文は、
呼び出し元から渡さずに `initial` の行から決まるので、追記の文を渡すキーが要らなくなる（B#5 が起きなくなる）。

#### 3.1.3 5つのプロシージャの案内と工程4a の2か所を Ripple Redo に合わせる

| 箇所 | 変更前 | 変更後 |
|---|---|---|
| `ripple-count-check.md` 手順2（A を選んだ場合） | `run-remove` と `{RERUN_COMMAND}` の文＋「呼び出し元が追記の文を渡した場合は、それを続けて伝える」 | apply "## Ripple Redo" with `REASON: same-seeds` → `REDO_TEXT` を示して停止する。追記の文の行は消す |
| `ripple-engine-check.md`「### 提示文」の選択肢3 | `run-remove` → `SPECOUT_SLICE: off` で `{RERUN_COMMAND}` | 「3. 調査を規則判定で最初からやり直す: {REDO_TEXT}」。提示文の上に「選択肢3 の `{REDO_TEXT}` は、提示文を示す側が、その調査の `CR`・`CR_PATH`・`repo`・`run`・`TODAY` で "## Ripple Redo"（`REASON: same-seeds`, `ENGINE_OFF: true`）を適用して得る」を1行足す。提示文を示す他の5か所（`ripple-wave-loop.md` の exit 5 の3か所〔取り込み・波の `search`・exit 6 の案内〕、`ripple-wave-resume.md` の exit 5、`SKILL.md` の `ENGINE_BLOCKED_REPOS` の再掲）は提示文をそのまま参照し、文は変えない（どれも `repo`・`run` を持つ。`SKILL.md` の再掲は `ENGINE_BLOCKED_REPOS` の repo ごとに、初回の調査 `initial` で適用する。`ENGINE_BLOCKED_REPOS` は初回の調査の Ripple Engine Check〔`SKILL.md` の Step A-Seed の後の波ループの前〕だけが入れる） |
| `ripple-wave-loop.md`「### 調査を取り除く案内」（`search` exit 4・一般語のシード） | `run-remove` と `{RERUN_COMMAND}` の文＋`{SEED_GATE_NOTE}` | 見出し「### 調査を取り除く案内」は残し（同ファイルの2か所の `{「### 調査を取り除く案内」}` の参照はそのまま）、中身を「apply "## Ripple Redo" with `REASON: new-seeds` → `REDO_TEXT` を示す」にする。Input から `SEED_GATE_NOTE` を消す |
| `ripple-wave-resume.md`（完了済みの波に戻した場合） | `run-remove` と `{RERUN_COMMAND}` | apply "## Ripple Redo" with `REASON: same-seeds` |
| `ripple-run.md` 手順2（`missing`） | `run-remove` と `{RERUN_COMMAND}` | apply "## Ripple Redo" with `REASON: same-seeds` |
| `SKILL.md:213`・`:624` | 件数一致検証の追記の文、波ループへの `SEED_GATE_NOTE` | どちらも消す（Ripple Redo が `initial` の文を選ぶ） |

`SKILL.md:203`（初回の調査の `missing` の案内）は今のまま（`initial` の `run-remove` の文で、Ripple Redo の表と同じ内容）。
`RERUN_COMMAND` は、各プロシージャの「途中から続ける」案内（`ripple-engine-check.md` 選択肢1 等）で引き続き使う。

### 3.2 塊2: SPO の仕上げと書き直しの約束

#### 3.2.1 A3 で人が影響仮説を直したとき（A#4）

**変更前（`SKILL.md` Step A3）:** `ARTIFACTS_TEXT` の「影響仮説（全量。人が判定を直してよい。直したら SPO の仕上げで再検査され §5.8 に反映される）」。
Human Review Gate の後は、`CHANGED` なら Final Review Pass だけを行う。

**変更後:**
- `ARTIFACTS_TEXT` の該当行: 「影響仮説（全量。人が判定を直してよい。直した場合は、この確認の後に SPO の仕上げをやり直して §5.8・§7・§9 に反映するかを尋ねます）」。
- Human Review Gate の直後（`CHANGED` によらず）に、次を足す:
  - `AFFECTED_REPOS` のうち、`{CR_PATH}/04_specout/{repo}/SPO-{CR}-hypotheses.md` が `{CR_PATH}/04_specout/{repo}/work/hypotheses/check.json` より新しい repo を `HYP_EDITED_REPOS` とする。
  - 空でなければ、人に尋ねる:
    > {repo…}: 影響仮説のファイルが直されています。SPO の仕上げをやり直して §5.8・§7・§9 に反映しますか。
    > 入力が変わるため、SPO の §2〜§4・§5.3・§5.4・§5.6・§5.7・§7・§9 の document agent の行・§10 も書き直されます（今の SPO は `work/spo-backup/` に退避されます）。
    - **反映する:** repo ごとに "## Specout Finish" を、`RERUN_COMMAND` 以外は Step A-Document と同じ入力（3.2.7 により `IS_MULTI` は渡さない）で適用する。
      `RERUN_COMMAND` には「この確認の『再試行する』」を渡す（A3 の時点で工程4a は 🔄 進行中〔✅ 完了 になるのは Step B の後〕なので、
      `/xddp-investigate … finish` はまだ使えない。Specout Finish が止まったときの「`{RERUN_COMMAND}` を再実行」の案内が、下の「再試行する」の問いを指すようにする。
      `/xddp-04-specout {CR}` を渡さないのは下の方針のため）。Specout Finish は `ok` で終わる警告〔追加下調べの上限超え・残り、`FALLBACK_NOTE`・`SETUP_ERROR`、
      3.2.4 の `sections_missing`〕でも「`{RERUN_COMMAND}` を再実行」を案内するので、その場合の道は下の `ok` の分岐で添える。
      - `stopped`: Specout Finish が示した停止の理由に続けて、「原因を直して再試行する／反映せずに進む」を尋ねる。
        - 再試行する: 同じ repo で "## Specout Finish" をもう一度適用する（`ok` になるか、人が「反映せずに進む」を選ぶまで繰り返す）。
        - 反映せずに進む: その repo は「反映しない」と同じに扱う（`note-add`）。加えて「SPO・モジュール資料は止まった手順までスクリプトが書き直している場合があります。仕上げの前の SPO は `{SPO_BACKUP}` に退避してあります」と伝える
          （Specout Finish の返り値 `SPO_BACKUP` を受け取る。自動では戻さない。どの手順で止まったかで戻すべき範囲が違うため、人が比べて決める）。
          さらに「この repo の SPO の仕上げは止まった状態として記録されています（`work/specout-finish.json`）。工程4a の完了後に `/xddp-investigate {CR} finish --repo {repo}` で仕上げ直せます。
          仕上げ直さなければ、工程5 Step C（SPO の仕上げが要るかの判定 `finish-needed`）や `/xddp-investigate` の次の反映で仕上げが走ります」と伝える。
          そのうえで「SPO を `{SPO_BACKUP}` と比べ、戻すかどうかを決めてから『続ける』と答えてください（この SPO が Step B の CRS の更新の入力になります）」と伝え、
          人の回答を待ってから次の repo・Step B へ進む（途中まで書き直された SPO を、人が確かめないまま CRS の更新に使わないため）。
        `/xddp-04-specout {CR}` の再実行は案内しない（工程4a の再実行は Step 0.6 から流れ直し、Step A-cross で cross SPO も書き直すため。下の cross の方針と食い違う）。
      - `ok`: その repo は `CHANGED` = true として扱う（下の Final Review Pass の対象にする）。
        Specout Finish が警告で再実行を案内していた場合は、「上の警告の再実行は、工程4a の完了後に `/xddp-investigate {CR} finish --repo {repo}` で行えます」と1行添える。per-repo progress table は変えない（Step A-Document で ✅ 完了 にしてある）。
      - `HAS_CROSS` のときは、全 repo の後に「cross SPO（`cross/SPO-{CR}-cross.md`）は作り直していません。repo の SPO の変更がリポジトリ間の内容に関わる場合は
        `/xddp-revise {CR} specout` で cross SPO を直してください」と伝える。
    - **反映しない:** repo ごとに `xddp_progress.py note-add --step 4a --text "影響仮説の修正を SPO に未反映（{repo}・{TODAY}）"`。
- その後の `If CHANGED:`（Final Review Pass）は今のまま。

cross SPO を作り直さないのは、Step A-cross は LLM が repo の SPO 全体から書き直す工程で、影響仮説の修正（repo の中の使う側の判定）が
リポジトリ間の内容を変えることは少なく、書き直しの費用と人の修正を失う危険が大きいため。必要なら人が `/xddp-revise` で直す。

**理由:** SPO の仕上げのやり直しは、人が SPO を直した内容も書き直しうる。要否は人に尋ねる（CLAUDE.md「人の依頼は LLM の関係判断で拒否しない」の
「追記するか等の要否は LLM に判断させず、人に尋ねる」に合わせる）。ff3b2f9 で、Specout Finish 4.9.1 は影響仮説のファイルが `check.json` より
新しければ検査し直すので、やり直せば §5.8 に入る。

#### 3.2.2 書き直される節の案内（A#5・A#11＝B#3・B#10・A#10）

**変更前:**
- `SKILL.md:983`・`xddp-investigate/SKILL.md:222`: 「§2〜§4・§5.3・§5.4・§5.6・§5.7・§7 は書き直されます」。
- `specout-finish.md:156-157`: `REWRITTEN_SECTIONS` の LLM の欄は「§2〜§4・§5.3・§5.4・§5.6・§5.7・§7」。
- summary-template の LLM の欄（§2・§3・§4・§5.3・§5.4・§5.6・§5.7・§7）のコメント: 「書き手: document agent。空欄のまま残っていれば再実行で書く」。
- summary-template §9 の注記: 「非機能特性の懸念（§5.6 の影響度「高」）の転記は document agent が書く」。§10 には書き手のコメントが無い。
- summary-template §1・§8 のコメント: 「書き手: スクリプト（specout_bfs.py assemble-spo）。手で直さない（再実行で上書きされる）」。

**変更後:**
- 3か所の節の列挙を「§2〜§4・§5.3・§5.4・§5.6・§5.7・§7・§9 の document agent の行・§10」にする。
- LLM の欄のコメント: 「書き手: document agent。SPO の仕上げで入力（台帳・波紋調査の要約・CRS・エントリポイント・依頼調査の記録・影響仮説）が変わると書き直す（人の修正は `work/spo-backup/` の退避と比べて確かめる）」。
- §9 の注記: 「非機能特性の懸念（§5.6 の影響度「高」）・影響仮説の確認事項（❓）・影響仮説の機械検査で残った不足（⚠️）の行は document agent が書く（入力が変わると作り直す）」。
- §9 の表の上の書き手のコメント（`<!-- 書き手: 表の [自動転記] で始まる行はスクリプト…が作り直す。それ以外の行は人・AI が書き、再実行でも残る -->`）:
  「書き手: 表の `[自動転記]` で始まる行はスクリプト（specout_bfs.py assemble-spo）が作り直す。`内容` 列が『❓ 影響仮説 』『⚠️ 影響仮説の機械検査で残った不足』『⚠️ 非機能特性の懸念』で
  始まる行は document agent が書く（SPO の仕上げで入力が変わると作り直す）。それ以外の行は人が書き、再実行でも残る」にする
  （document agent は節の見出しの直下の書き手のコメントで書き手を判断するので、コメントを 3.2.3 の動きに揃える）。
- `specout-finish.md`「### 途中で止まった場合」: 手順1〜7 の項の「§9 の自動転記の行」を「§9 の自動転記の行（`doc_agent_needed` が true なら document agent の行も消す。3.2.3）」にし、
  手順6 の項の LLM が書く欄の列挙「（§2・§3・§4 の集約・§5.3・§5.4・§5.6・§5.7・§7）」を「（§2・§3・§4 の集約・§5.3・§5.4・§5.6・§5.7・§7・§9 の document agent の行・§10）」にする。
  同じ項の「手順5 の `assemble-spo` を再実行する（スクリプトが書く欄は同じ内容になり、LLM が書く欄は変えない）」を、「（スクリプトが書く欄は同じ内容になり、LLM が書く欄は変えない。ただし `doc_agent_needed` が true なら §9 の document agent の行は消え、この後に起動する document agent が作り直す）」にする。
- §10 に書き手のコメントを足す（LLM の欄と同じ文）。
- §1・§8 のコメント: 「書き手: 下調べ（prelim agent）が仮に書き、SPO の仕上げでスクリプト（specout_bfs.py assemble-spo）が上書きする。手で直さない」。
  §1.x は今のまま（下調べは書かない）。

**理由:** 実際の動き（入力の指紋が変われば埋まっている欄も書き直す。`specout_bfs.py` `_inputs_fingerprint`）に合わせる。§1・§8 は、下調べの資料を
Step A-Seed で人に示すときと、統合→分割の移し替え（`module-documentation.md:285-286`）で使うので、下調べが書くことは残す。

#### 3.2.3 §9 の document agent の行の寿命（A#3）

**変更前:** document agent は §9 の末尾に「❓ 影響仮説 {仮説ID}: …」「⚠️ 影響仮説の機械検査で残った不足（Section 5.8 参照）: …」「⚠️ 非機能特性の懸念（Section 5.6 参照）: …」を
書き、「既にあれば置換」する（document agent `:96-97, 109-111`）。`assemble-spo` は §9 の `[自動転記]` 以外の行をすべて残す。
解決した仮説・解消した不足の行は誰にも消されない。

**変更後:**
- `specout_bfs.py` `assemble-spo`:
  - stdout に `doc_agent_needed` を足す。値は「`inputs_changed` が true、または `{output-dir}/SPO-{CR}-funcmap.md` が無い」（今の `specout-finish.md:161-163` の起動条件と同じ）。
  - §9 の document agent の行の接頭辞を定数にする（`❓ 影響仮説 `・`⚠️ 影響仮説の機械検査で残った不足`・`⚠️ 非機能特性の懸念`）。
    `doc_agent_needed` が true のとき、§9 の表から、`内容` 列（3列目）の先頭（前後の空白を除く）がこれらの接頭辞で始まる行を消す
    （document agent がこの後に作り直す）。false なら消さない（document agent を起動しないため）。消した結果、表が空なら今までどおり `| 1 | — | なし | — |` を書く。
  - 今は §9 を組み立てた後（SPO を書いた後）に入力の指紋と `inputs_changed` を求めているので、指紋と `doc_agent_needed` を §9 を組み立てる前に求めるよう順番を入れ替える
    （`_doc_entry_points` が `doc-entry-points.json` を書く副作用の順番も保つ）。
- `specout-finish.md`「### document agent の起動と lint」: 起動しない条件を「`inputs_changed` が false で、`{OUT}/SPO-{CR}-funcmap.md` がある場合」から
  「手順5 の stdout の `doc_agent_needed` が false の場合」にする（条件を `assemble-spo` の1か所にまとめる）。手順5 の保持するキーに `doc_agent_needed` を足す。
- document agent の手順5・8: 「（既にその行があれば置換）」を、次の書き方にする:
  「§9 の表に行を足す。`種別` は `懸念`、`内容` 列の先頭に上の書式の接頭辞を置き、`対応方針` は `保留`。表が `| 1 | — | なし | — |` の1行だけなら、その行を置き換える。
  `#` は表の最後の行の番号の続き。Edit で、表の最後の行を『最後の行＋足す行』に置き換える（前回の行はスクリプトが消している）」。
  行の書式（接頭辞）は変えない。「全書き込みは Edit 置換」（document agent の冒頭）の規則に収まる。
- document agent の手順6・7（§7 の「⚠️ 既知制約との矛盾」の行）: 手順6 の「§7 の末尾へ…を追記する（既にあれば置換）」を、「手順7 で §7 を書くときに、末尾に含める」にする。
  手順7 に「§7 は見出しの直下（書き手のコメントの後）から次の見出しの前までを丸ごと置き換える」を足す。

**理由:** 「今回書かない行を消す」を LLM に判断させず、スクリプトが決定的に行う（CLAUDE.md「決定的処理はスクリプト・意味判定はLLM」）。
document agent が失敗して仕上げが止まった場合も、指紋は保存されない（`commit-assemble-inputs` は成功の後）ので、再実行で行が作り直される。
§7 は LLM の欄なので、節を丸ごと置き換えれば古い「⚠️ 既知制約との矛盾」の行は残らない（スクリプトの変更は要らない）。

#### 3.2.4 `assemble-spo` の `sections_missing` を伝える（B#4）

**変更前（`specout-finish.md` 手順5）:** 「stdout の `sections_written`・`inputs_changed`・`inputs_fingerprint`・`doc_entry_points`・`missing_drafts`・`pattern_override_files` を保持する」。

**変更後:** 保持するキーに `sections_missing` を足し、次を足す:
「`sections_missing` が空でなければ、人へ伝える（処理は止めない）: 『⚠️ {repo}: SPO に見出しが無いため、スクリプトが書く欄 {節…} を書けませんでした。
テンプレート（`04_specout-summary-template.md`）の見出しを SPO に戻してから `{RERUN_COMMAND}` を再実行してください』」。

**理由:** 書けなかった欄があっても `ok` で終わるため、人が気付けない。止めないのは、他の欄は正しく書けており、見出しを戻せば再実行で直るため。

#### 3.2.5 `MODULE_DOC_FILES` の出どころ（B#11）

**変更前（`specout-finish.md` document agent の入力）:** `MODULE_DOC_FILES: {資料のあるモジュールの資料の一覧。統合パスは SPO-{CR}.md の §2.A…、分割パスは modules/ 配下}`

**変更後:** `MODULE_DOC_FILES: {手順5 の stdout の module_docs_written をカンマ区切り（分割パス）。空なら {OUT}/SPO-{CR}.md（統合パス。資料は §2.A…）}`

**理由:** LLM が一覧を自分で組み立てず、スクリプトの出力から写す。

#### 3.2.6 影響仮説の再検査の条件に台帳を足す（B#12）

**変更前（`specout-finish.md` 4.9.1）:** 「`{OUT}/SPO-{CR}-hypotheses.md` があり、`{HW}/check.json` が無いか影響仮説のファイルより古ければ」

**変更後:** 「`{OUT}/SPO-{CR}-hypotheses.md` があり、`{HW}/check.json` が無いか、影響仮説のファイルまたは台帳（`{WORK}/documented-files.md`）より古ければ
（人が影響仮説のファイルを直した場合、追加下調べ・依頼調査で台帳が増えた場合等）」。
`SKILL.md` Step A3 の `HYP_EDITED_REPOS`（3.2.1）は影響仮説のファイルだけで判定する（台帳は A3 では変わらない）。

**理由:** `check` は台帳から「関係ありで資料の無い使う側」（`related_undocumented`）を求めて `digest.md` に書く。台帳が増えたら取り直す。
再検査はスクリプトだけ（判定エンジンの probe・写しの追跡の候補・`check`）で、LLM は起動しない。

#### 3.2.7 Specout Finish の使わない入力 `IS_MULTI`（B#13）

`specout-finish.md` の Input から `IS_MULTI` を消し、呼び出し元3か所（`SKILL.md:718`、`xddp-investigate/SKILL.md:226`、`xddp-05-arch/SKILL.md:494`）の
`IS_MULTI: {IS_MULTI},` を消す。

**理由:** 使わない入力を残すと、読み手が「マルチリポジトリで扱いが変わる」と誤解する。プロシージャの中で使う予定も無い（cross は Step A-cross が扱う）。

### 3.3 塊3: document agent の転記規則（A#1・A#2・A#12）

**変更前（document agent）:**
- 手順2 §4: 「観察メモの「ファイルパス」列を落として SPO のテーブルの列構成に合わせる」。
- 手順6 §5.7: 「手順2 の「ファイルパス」列を落とす規則は §4 だけに当て、§5.7 には当てない」。
- 手順5 §5.6: 列の扱いの記述なし。

**変更後:**
- 手順2 §4: 「観察メモの列のうち、SPO の表に無い列だけを落とす（§4.1 は観察メモの「外部副作用」と同じ5列なので落とさない）」。
- 手順5 §5.6: 「観察メモの「非機能特性」の6列から「ファイルパス」列を落とし、SPO §5.6 の5列にする」。
- 手順6 §5.7: 括弧書きを「（観察メモの「制約照合」と同じ5列。列は落とさない）」にする。

**summary-template §5.5（A#12）:** 「値: DI可能／密結合／シングルトン混在／未確認」を「値: DI可能／密結合／シングルトン／未確認」にする
（混在の書き方「複数パターン混在時はスラッシュで列挙し備考に詳細を記す」は今のまま）。

**理由:** 列の正は、書く側（観察メモ。`module-documentation.md`）と読む側の表（SPO テンプレート）の両方にある列だけ。§4.1 と §5.7 は両方が同じ5列、
§5.6 だけ観察メモに「ファイルパス」列が多い。§5.5 の値は観察の基準（`module-documentation.md` b.）が正で、スクリプトはその値をそのまま写すので、テンプレートの値の一覧を基準に揃える。

### 3.4 塊4: 人が「関係あり」にした仮説の機械検査（A#6）

**変更前（`impact_hypotheses.py` `run_check`）:** 判定が `関係あり` で使う側がディレクトリなら、根拠によらず `related_not_located`。

**変更後:** 根拠が `人の判断:` で始まる行は `related_not_located` にしない（`human_rejected` と同じ扱い）。
`impact-hypotheses.md` の不足の表（`related_not_located` の行）に「根拠が `人の判断:` で始まる行は対象外」を足す。

**理由:** その行は仮説の確認のエージェントが変えてはいけない（`impact-hypotheses.md:91, 122`）。不足と言い続けても誰も直せず、毎回 exit 3 で
エージェントが起動される。人が場所を絞りたければ、影響仮説のファイルを直接直す（A3 の 3.2.1 で反映される）。

### 3.5 塊5: xddp-investigate（B#6・B#9）

**B#6 変更前:**
- `### finish`: 「`## Step 2: SPO への反映` の手順2 以降だけを行う」。
- `### document` 手順2: 「（SPO の仕上げが途中〔`specout-finish.json` が `running`〕と報告されたら、『先に `/xddp-investigate {CR} finish --repo {repo}` を実行してください』と伝える。」

**B#6 変更後:**
- `### finish`: 「`## Step 2: SPO への反映` の手順1 以降を行う（工程4a が完了していなければ、手順1 が工程4a の再実行を案内して終わる）」。
- `### document` 手順2: 「（SPO の仕上げが途中と報告されたら、`xddp_progress.py show --step 4a` の `state` が `✅ 完了` なら『先に `/xddp-investigate {CR} finish --repo {repo}` を実行してください』、
  それ以外なら『先に `/xddp-04-specout {CR}` を再実行して工程4a の SPO の仕上げを終えてください』と伝える。」

**理由:** 工程4a の仕上げが止まっているときに `finish` で仕上げても、工程4a の per-repo progress table は更新されない（`specout-finish.md` は更新しない）。

**B#9 変更前（`xddp-investigate/SKILL.md:13, 70`）:** 「`initial`・`cross-`・`arch-` で始まる名前と、名前 `callslot`（完全一致）」。

**B#9 変更後:** 「名前 `initial`・`callslot`（完全一致）と、`cross-`・`arch-` で始まる名前」（`specout_bfs.py` `_expected_origin` と同じ）。
手順2 の条件も「`NAME` が `cross-`・`arch-` で始まる場合、または `initial`・`callslot` と一致する場合」にする。

**理由:** 名前と由来の対応の正は `run-add` が検査する `_expected_origin`。`initial-x` は由来 `human` として受け付けられ、工程4a の調査と衝突しないので、SKILL の案内をスクリプトに揃える。

### 3.6 塊6: エージェント・テンプレートの記述（A#7＝B#7・A#8・A#9・A#13・B#8・B#14）

**A#7＝B#7（prelim agent Inputs）:** 各入力の行の頭に、渡されるモードを書く。HEAD の呼び出しで渡しているキーから決める（§1.1 の根拠）:
- 全モード: `CR_NUMBER`・`REPO_NAME`・`REPO_PATH`・`CRS_FILE`・`OUTPUT_DIR`・`TODAY`・`EXCLUDE_PATTERNS`・`INCLUDE_EXTENSIONS`
- `initial`・`additional`・`requested`: `BASELINE_SPECS_DIR`・`CROSS_SPECS_DIR`・`LATEST_SPECS_DIR`・`DOCS`・`MODULE_CATALOG_FILE`・`ENTRY_POINTS`・
  `SUMMARY_TEMPLATE`・`MODULE_TEMPLATE`・`INDEX_TEMPLATE`・`LEDGER_TEMPLATE`・`SPECOUT_MAX_FILES_PER_MODULE`・図のレベル3つ
- `initial`・`hypotheses`: `USE_CASES_FILE`・`KNOWLEDGE_DIR`・`HYPOTHESES_TEMPLATE`
- 各モードだけ: 今の記述のまま（`TARGETS` 等）
書き方: `### Inputs` の冒頭に「各行の（ ）は渡されるモード。書いていない行は全モード」と1行足し、各行に `（initial・additional・requested）` 等を付ける。

**A#8（prelim agent `## PRELIM_MODE: hypotheses` 手順1）:** Read の列挙から `~/.claude/skills/xddp-04-specout/impact-hypotheses.md` を消す（手順2 で読む）。

**A#9（`SKILL.md` Step A-cross）:**
- 節の列挙の先頭に「Section 1: 概要（対象リポジトリと各リポジトリの SPO への参照の表）」を足す。
- 節名をテンプレートの見出しに揃える: 「Section 2: 構造図」「Section 3: シーケンス図」「Section 7: データアクセスマトリクス」。
- 識別する項目のドメイン中立化（§1.2）: 「HTTP API calls from one repo to another」→「Interface calls from one repo to another (function calls, RPC/HTTP, bus/IPC messages, etc.)」、
  「Shared database tables (read/write by multiple repos)」→「Shared persistent stores (DB tables, files, flash/EEPROM regions, etc.) read or written by multiple repos」。
- cross テンプレート §7 の見出し: 「## 7. データアクセスマトリクス（CRUD）」→「## 7. データアクセスマトリクス（CRUD/Read-Write/Set-Clear 等）」（CLAUDE.md の OK の表現）。

**A#13（`SKILL.md` Step A2）:** `For each {repo} in AFFECTED_REPOS` の中の cross の分岐を消す:
- 「（repo が "cross" 以外の場合のみ）レビュアーに渡す資料を決める」→「レビュアーに渡す資料を決める」。
- `REFERENCE_FILES` の「（repo が "cross" 以外の場合のみ追加）」「（repo が "cross" 以外で、存在する場合のみ追加）」→「（存在する場合のみ追加）」等の条件だけにし、
  「（repo が "cross" の場合のみ追加）{CR_PATH}/04_specout/{repo}/modules/ …」の行を消す。
cross は Step A2-cross が扱う（今のまま）。

**B#8（classifier）:** `CHUNK_FILE`・`OUT_FILE` の説明を「呼び出し元が渡すパス（`{CR_PATH}/04_specout/{repo}/ripple/{run}/work/waves/wave-{N}-hits-chunk-{K}.json` 等）」にし、
`{OUTPUT_DIR}` を消す。

**B#14（documented-files-template `:3`）:** 「`specout_bfs.py doc-targets` / `prelim-metrics` が機械的に読むため」を
「`specout_bfs.py`（`seed-preview`・`doc-targets`・`prelim-metrics`・`assemble-spo`・`ripple-summary`・`doc-request` ほか）と `impact_hypotheses.py` が機械的に読むため」にする。

**理由（3.6 の各項目）:** どれも、正（呼び出し元が実際に渡すキー・テンプレートの見出し・`AFFECTED_REPOS` の定義・呼び出し元が渡すパス・台帳を読む関数）は
動いているコードと呼び出し側にあり、説明の文が古いか言い換えになっている。説明の文を正に揃える。A#9 の §1 は、指示に無いと書かれないまま残るおそれがあるので足す。

---

## 4. 影響範囲

- 影響するスキル・コマンド: `/xddp-04-specout`（Step A-Seed の後の波ループ・同じ呼び出し口の関数の調査・Step A-Document・Step A-cross・Step A2・Step A3）、
  `/xddp-investigate`（`ripple`・`finish`・`document`）、`/xddp-05-arch`（Step A-ripple の調査のやり直しの案内、Step C の Specout Finish の呼び出し）。
  `/xddp-06-design` Step A2.5 は Ripple Run を使わない（Ripple Engine Setup だけ）ので影響しない。
- 影響する工程: 工程4a・4b（A3 の後の仕上げのやり直し）、工程5（Step C の SPO の仕上げ）。
- 動きの変わる点:
  - 件数の不一致等で「やり直す」を選んだときの案内が、調査の種類で変わる（`callslot`・人・`arch-*` は `run-reset`）。
  - Specout Finish 4.9.1 は、追加下調べで台帳が増えた初回の仕上げでも影響仮説を検査し直す（スクリプトだけ。判定エンジンの probe と写しの追跡の候補の作成が増える）。
  - SPO §9 の document agent の行は、入力が変わるたびに作り直される（人がその行の「対応方針」を直していても戻る。§9 の注記と `REWRITTEN_SECTIONS` で示す）。
  - A3 の後に、影響仮説を直した場合だけ1問増える。仕上げのやり直しが止まって「反映せずに進む」を選んだ場合は、SPO を退避と比べた人の『続ける』を待つ1問がさらに増える。
  - 「直したか」はファイルの更新時刻で比べる（3.2.1 の `HYP_EDITED_REPOS`、3.2.6 の 4.9.1 の条件。ff3b2f9 の 4.9.1 と同じ方式）。内容が同じでも、書き直し・
    `git checkout` で更新時刻が変わると、検査し直す・人に尋ねることになる（A2 の修正ループが影響仮説のファイルを直した場合も尋ねる）。どちらも無駄が出るだけで、
    結果は誤らない。内容のハッシュで比べる方式（`_inputs_fingerprint` が先例）は、4.9.1 も含めて別のプランで扱う。
  - document agent の起動の条件は、`assemble-spo` の `doc_agent_needed` に移す（判定の中身は今と同じ）。
- 後方互換性: 考慮しない（CLAUDE.md「後方互換性ポリシー」）。既存の CR の `runs.json` はそのまま読める（`run-reset` は新しいサブコマンドで、既存の行の形を変えない）。
- 対象外（別のプラン）:
  - 他の経路（工程4a の開始時・Step A-Seed・波紋調査・`ENGINE_BLOCKED_REPOS`・工程6 Step A2.5）への判定エンジンの fallback 方針の適用。
    本プランの Ripple Redo（`same-seeds` の `run-reset`）を、そのプランの「直した後の戻り方」に使える。
  - `cross-*` の調査をシードを変えてやり直す手段（今も無い。Ripple Redo の表は、手段が無いこと・`SPECOUT_CROSS_PROPAGATE: false` で再試行を止める道・人の調査として作る道だけを示す）。

---

## 5. 確認項目

- [ ] `make test` 緑（refcheck 検査B〔プロシージャの Input と呼び出し元の照合。`IS_MULTI`・`SEED_GATE_NOTE` の削除〕・検査G〔Procedures Index と `ripple-redo.md`〕・検査I〔消した見出しへの参照〕を含む）
- [ ] `test_specout_bfs.py`: `run-reset` が行（`seeds`・`origin`・`entry_identity`）を残して `not-started` にする・採用済みの調査の採用を取り消し `was_adopted` を true で返す・`unadopted_by` を残す・2回目の `run-reset` でも `adopted_before_reset` が残る・`run-adopt` が `unadopted_by`・`adopted_before_reset` を消す・`run-unadopt` が `adopted` が false で `adopted_before_reset` が true の行の印を消して `unadopted_by` を書き `reset_mark_cleared` を true で返す・`initial`/`cross-*` を拒む・行が無ければ exit 1・`run-add` のエラー文。
  `assemble-spo` の `doc_agent_needed`（`inputs_changed` が true のとき／false で funcmap が無いとき true、false で funcmap があるとき false）と、true のときだけ §9 の document agent の行を消す（人の行・`[自動転記]` の行は残る。全部消えたら「なし」の1行）
- [ ] `test_impact_hypotheses.py`: `人の判断:` の `関係あり`・ディレクトリの行は `related_not_located` にならない。`人の判断:` でない行は今までどおり
- [ ] `grep -rn "SEED_GATE_NOTE" CC/` と `grep -rn "追記の文" CC/skills/xddp-common/procedures/` で残りが無い。
  `grep -rn --include='*.md' "run-remove" CC/` の残りが、`initial` の案内（`xddp-04-specout/SKILL.md:203`）・伝播の記録の説明（同 `:806`）・`callslot` の作り直し（同 `:682`）・
  `xddp-investigate` の `remove`・`xddp-01-init/templates/xddp.config.md:240`（`initial` の取り除き方）・`ripple-redo.md` だけ（行番号は実装前の値）
- [ ] スキルの同期（Specout Finish の呼び出し元3つ、Ripple Redo を使う5つのプロシージャ、Ripple Engine Check の「### 提示文」を示す5か所〔`ripple-wave-loop.md` の3か所・`ripple-wave-resume.md`・`SKILL.md` の `ENGINE_BLOCKED_REPOS` の再掲〕が `{REDO_TEXT}` を展開して示すこと）
- [ ] A3 の Specout Finish の呼び出しが `RERUN_COMMAND` に「この確認の『再試行する』」を渡し（`ok` で警告が出た場合は `/xddp-investigate {CR} finish --repo {repo}` の1行を添え）、`/xddp-04-specout {CR}` を渡していないこと。`stopped` で「反映せずに進む」を選んだとき、人の『続ける』を待ってから Step B へ進むこと
- [ ] `test_specout_bfs.py`: `assemble-spo` の §9 の行の消去の有無が、同じ実行の stdout の `doc_agent_needed` と一致すること（指紋を §9 の前に求める順番の入れ替え）
- [ ] CLAUDE.md の記述と整合（「決定的処理はスクリプト」: §9 の行の消去・`run-reset`）
- [ ] 特定ドメインへの偏りがないか（A-cross の識別項目・cross §7 の見出し）
- [ ] smoke-full はユーザーが実施（PHASE=04）

---

## 6. レビュー

AIレビュー結果: [plans/review/PLAN-20261129-specout-handoff-contracts-review.md](review/PLAN-20261129-specout-handoff-contracts-review.md)

---

## 7. 未決事項（人の判断）

1. **【2026-11-29 人が決定: 案B（`run-remove` → `/xddp-05-arch {CR}` の再実行）。人の調査として作る道は補足に残す】`arch-*` の調査をシードを変えてやり直す案内（3.1.2 の表）:** 当初の AI 案は「人の調査として `/xddp-investigate … ripple --adopt` で作る」だった。
   これは誤りだった: `--adopt` を付けると採用されなかった案の調査も SPO に入り、工程5 Step C（由来 `architect-agent` の調査だけを扱う。`xddp-05-arch/SKILL.md:483-486`）でも外されない。また DSN への反映には、どちらの案でも工程5 の再実行が要る
   （方式検討エージェントが調査の要約を読むのは Step A〔`SKILL.md:210-211`。人の調査も読む〕と Step A-ripple の直後だけ）。この失敗で工程5 は止まらず、その案は「未検証」のまま進む（`SKILL.md:287-290`）。
   案B は、案ごとの調査として記録し、DSN に反映し、Step C で採用方式の調査だけを自動で採用する。同じ一般語の申告は、申告の確認（`SKILL.md:248`「シンボルを直せます」）で人が直せる。工程5 の再実行は、`--detail`・`--from-step-c` を付けなければ
   最初（Step -1）から流れ直し、Step 0.5 で工程5 の進捗も進行中に戻る（`xddp-05-arch/SKILL.md:40-45` に他の途中開始の判定は無い）ので、DSN の作り直し・人のレビュー・CRS への反映まで行う。この費用は、DSN に反映するならどちらの案でもかかる。
2. **【2026-11-29 人が決定: AI 案（スクリプトが `人の判断:` の行を不足から外す）】A#6 の直し方（3.4）:** AI 案は「スクリプトが `人の判断:` の行を不足から外す」。代わりに「Step A-Seed で人が `関係あり` と言い、使う側がディレクトリなら、ファイル以下に絞るかを SKILL が尋ねる」も
   診断に挙がっている。AI 案は、絞らないと答えた場合にも不足が残り続けるのを防ぐ。両方を行うこともできる。
3. **【2026-11-29 人が決定: 許容する（AI 案のまま）】§9 の document agent の行を作り直すこと（3.2.3）:** 今の「同じ仮説ID の行は置換」でも、残る行の「対応方針」は書き戻されるため、失われる範囲はほとんど広がらない。 人がその行の「対応方針」列を直していても、入力が変わると戻る。AI 案はこれを許容し、案内で示す。
   許容しないなら、行の「対応方針」列だけを前の行から引き継ぐ等の工夫が要る（スクリプトが仮説ID・接頭辞で前の行と対応づける）。

### 7.1 追加修正（実装後に見つけたもの。2026-11-29 人が「修正して」と指示）

| # | 箇所 | 変更前 | 変更後 | 理由 |
|---|---|---|---|---|
| X1 | `specout_bfs.py` のエラー文4か所（`init` の状態ファイルの重複、`search`・`commit-wave` の完了済みの波への戻り、`import` の警告） | 「やり直す場合は run-remove で調査を取り除く」 | 「同じシードでやり直す場合は run-reset（initial・cross-* は run-remove）で…」 | `run-reset` を足したので、`callslot`・人の調査・`arch-*` を `run-remove` で取り除くと作り直せない（B#1・B#2）経路が残っていた |
| X2 | `agents/xddp-architect-agent.md` の Section 5.5 の説明 | 「密結合/シングルトン混在ファイルは改善コストを加味する」 | 「値が `密結合`・`シングルトン` のファイル（混在で列挙されたものを含む）は改善コストを加味する」 | §5.5 の値を「シングルトン」に揃えた（A#12）ため、「シングルトン混在」という値があるように読める記述を直す |

---

## 8. 承認

| 項目 | 内容 |
|---|---|
| 承認者 | |
| 承認日 | |
| 備考 | 実装時の差分: (1) summary-template §9 の書き手のコメントでは、document agent を `xddp-specout-document-agent`（バッククォート付き）と書いた。「specout_bfs.py assemble-spo）… document agent」と書くと、refcheck 検査D が `document` を `specout_bfs.py` のサブコマンドと読むため。(2) ripple-wave-loop.md の exit 5 の3か所は、個別に直さず、冒頭に「提示文を示すときは選択肢3 の `{REDO_TEXT}` を Ripple Redo で得る」の1文を置いて共通にした。(3) `_move_run_dir` を `run-remove`・`run-reset` の共通関数として切り出した。 |
