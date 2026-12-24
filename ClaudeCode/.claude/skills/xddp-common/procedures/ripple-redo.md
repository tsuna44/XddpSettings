# Ripple Redo

> xddp-common の共通プロシージャ。波紋調査のやり直しを人に案内するプロシージャ（ripple-count-check・ripple-engine-check・
> ripple-wave-loop・ripple-wave-resume・ripple-run）と、Ripple Engine Check の「### 提示文」を示す箇所から apply される。

## Ripple Redo

波紋調査1つのやり直し方を、調査の種類・やり直しの理由・採用の有無・工程4a の状態から決め、人に示す文を返す。
退避のコマンドは人が実行する（本プロシージャは実行しない）。

**Input:** `CR`, `CR_PATH`, `repo`, `run`, `TODAY`, `REASON`（`same-seeds`＝同じシードでやり直す／`new-seeds`＝シードを変えてやり直す）,
`ENGINE_OFF`（任意。true なら「`SPECOUT_SLICE` を `off` にして」を添える）

**Output:** `REDO_TEXT`（人に示す文。呼び出し元がそのまま示す）

`{O}` = `{CR_PATH}/04_specout/{repo}`。`PY` = `command -v python3 || command -v python` の結果。

**Process:**

1. Run via Bash: `"$PY" ~/.claude/skills/xddp-04-specout/scripts/specout_bfs.py run-list --repo-dir {O}` → `{run}` の行の `adopted` または
   `adopted_before_reset` が true なら `WAS_ADOPTED` = true、`unadopted_by` を `UNADOPTED_BY` とする（行が無ければ false・空）。
   人が退避のコマンドを実行する前の採用の有無を読む。
2. Run via Bash: `"$PY" ~/.claude/skills/xddp-common/scripts/xddp_progress.py show --cr-path {CR_PATH} --step 4a` → `state` が `✅ 完了` なら
   `SPECOUT_DONE` = true、それ以外は false。
   （手順1・2 とも exit 非0 なら false・空として続ける。案内の文を作るだけなので止めない。）
3. `{run}` の種類で次の表から退避のコマンド・再実行のコマンド・補足を選ぶ。`{ADOPT}` は `WAS_ADOPTED` が true なら ` --adopt`、false なら空。
   `{CS_ADOPT}` は `WAS_ADOPTED` が true または `UNADOPTED_BY` が空なら ` --adopt`、それ以外（人・工程5 が取り消した調査）は空。

| 調査 | `same-seeds` | `new-seeds` |
|---|---|---|
| `initial` | `run-remove` → `/xddp-04-specout {CR}`（下調べ資料と候補表は残り、シード確認〔Step A-Seed〕から再開します） | 同じコマンド。加えて「候補表 `work/seed-candidates.md` で採否を見直すか、`/xddp-04-specout {CR} {識別子またはファイルパス…}` で起点を追加してください」 |
| `cross-*` | `run-remove`（伝播の記録が未投入に戻る）→ `/xddp-04-specout {CR}` | `run-remove` →「シードを変えてやり直す手段はありません（シードは Step A-cross が書く cross SPO の §4 から決まり、再実行すると取り除いた組は同じシンボルで再試行されます）。再試行させない場合は `xddp.config.md` の `SPECOUT_CROSS_PROPAGATE` を `false` にしてから `/xddp-04-specout {CR}` を再実行し、必要なら別のシンボルで `/xddp-investigate {CR} ripple{ADOPT} --repo {repo} {シンボル…}`（人の調査）として作ってください」 |
| `callslot` | `run-reset` → `WAS_ADOPTED` が false で `UNADOPTED_BY` が空でなければ `/xddp-investigate {CR} ripple --name callslot --repo {repo}`（取り消された調査なので採用しない）。空なら、`SPECOUT_DONE` が false で `/xddp-04-specout {CR}`（同じ呼び出し口の関数の調査として続け、完了したら採用する）、true で `/xddp-investigate {CR} ripple --name callslot --repo {repo} --adopt` | `run-remove` → 別のシードで `/xddp-investigate {CR} ripple{CS_ADOPT} --repo {repo} {シンボル…}`（人の調査として作る） |
| `arch-*` | `run-reset` → `/xddp-investigate {CR} ripple --name {run} --repo {repo}`。`WAS_ADOPTED` が true なら「完了後、`/xddp-05-arch {CR}` を再実行すると、工程5 の Step C で採用方式の調査なら採用し直されます（工程5 が途中なら「続きから」で Step C まで進みます。完了していれば工程5 の進捗は進行中に戻り、DSN の作り直し・人のレビュー・CRS への反映まで行います）」を添える | `run-remove` → `/xddp-05-arch {CR}` を再実行し、尋ねられたら「作り直す」を選ぶ（方式検討エージェントが申告し直す。申告の確認で人がシンボルを直せる。工程5 は最初から流れ直し、DSN の作り直し・人のレビュー・CRS への反映まで行う）。補足: 調査だけ先に見たい場合は `/xddp-investigate {CR} ripple --repo {repo} {シンボル…}` で人の調査として作る（採用しない。次に工程5 を再実行したときに、「作り直す」なら方式検討エージェントが読み、「続きから」なら DSN に反映するかを尋ねる） |
| それ以外（人の調査） | `run-reset` → `/xddp-investigate {CR} ripple --name {run} --repo {repo}{ADOPT}` | `run-remove` → `/xddp-investigate {CR} ripple --name {run} --repo {repo}{ADOPT} {新しいシンボル…}` |

`callslot` を工程4a の完了後に `/xddp-04-specout {CR}` で続けさせないのは、工程4a の完了後の再実行は Step 0.6 から流れ直し、Step B の CRS 更新まで
行うため。`/xddp-investigate` の `ripple` は、続きの調査を完了させて採用し、SPO に反映する。
`initial`・`cross-*` の行は `/xddp-04-specout {CR}` のほかにやり直す手段が無い。`SPECOUT_DONE` が true なら、表の文に「工程4a は完了済みのため、再実行すると
Step 0.6 から流れ直し、cross SPO の書き直し（Step A-cross。人が直した cross SPO は残りません）と Step B の CRS の更新まで行います」を添える。

4. コマンドの書き方:
   - `run-remove`＝`specout_bfs.py run-remove --repo-dir {O} --run {run} --today {TODAY}`（調査の記録を消し、`ripple/_removed/` に退避します）
   - `run-reset`＝`specout_bfs.py run-reset --repo-dir {O} --run {run} --today {TODAY}`（調査の記録とシードは残し、探索の状態を `ripple/_removed/` に退避します）

   `ENGINE_OFF` が true なら、再実行のコマンドの前に「`xddp.config.md` の `SPECOUT_SLICE` を `off` にして」を添える。
   `REDO_TEXT` = 「{退避のコマンド} で{`run-remove` なら「調査を取り除き」／`run-reset` なら「やり直しの準備をし」}、{再実行のコマンド} を実行してください。{表の補足}」。
