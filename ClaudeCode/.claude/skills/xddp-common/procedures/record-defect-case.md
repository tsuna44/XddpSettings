# Record Defect Case

> xddp-common の共通プロシージャ。呼び出し元スキルから apply される。

## Record Defect Case

要求書作成支援の種別に不具合事例の定義がある CR で、事例 `DC-{CR}.md` を調査エージェントに書かせ、人の確認の後で
`{DOCS}/defect-cases/` に昇格する。事例の定義が無い CR では何もしない。この手順の失敗では呼び出し元を止めない（⚠️ を示して戻る）。

**Input:**
- `WORKSPACE_ROOT`, `CR_PATH`, `TODAY`
- `STATUS`: 事例の状態（`完了`／`未完・保留`／`未完・直さない`／`未完・別の CR で仕様変更`。空は下書き）
- `PART`: `all`（書いて、尋ねて昇格する）／`write`（書くだけ）／`ask`（既にある事例について尋ねて昇格するだけ）
- `COMMIT_HINT`: true なら、昇格した後に `{DOCS}` のコミットを案内する（`xddp-close` の外から呼ぶとき）

**Output:**
- `CASE_FILE`: 事例のパス（事例の定義が無い・書けなかったときは空）
- `CASE_PROMOTED`: 昇格したら true

Let `RA` = `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-01-req-assist/scripts/xddp_req_assist.py`.

**Process:**
1. Run via Bash: `{RA} case-params --workspace-root {WORKSPACE_ROOT} --cr-path {CR_PATH} --status "{STATUS}" --today {TODAY}`（出力は JSON）。
   - スクリプトが見つからない・終了コードが 0 でない: 「⚠️ 不具合事例を作れませんでした（{errors か stderr の要点}）」を示して戻る（`CASE_FILE` は空）。
   - `warnings` は各行を ⚠️ で示す。`agent` が null なら何もせず戻る（`CASE_FILE` は空）。
   - Let `CASE_FILE` = 出力の `CASE_FILE`。
2. `PART` が `ask` なら 5. へ。
3. `params.REPORT_FILE` が空（調査報告が無い）なら「⚠️ 調査報告が無いため不具合事例を作りません」を示して戻る（`CASE_FILE` は空）。
4. Use the **Agent tool** with `subagent_type={agent}` and pass `params` の各キーを `{キー}: {値}` の1行ずつ（一覧の値はそのまま）。
   終わった後に `CASE_FILE` が無ければ「⚠️ 不具合事例を書けませんでした」を示して戻る（`CASE_FILE` は空）。
   エージェントが「未確認」にした欄を返したら、それを示す。`PART` が `write` なら戻る。
5. `CASE_FILE` が無ければ戻る。事例のパスと要点（状態・手がかり・原因）を示し、ワークスペース全体の知見（`{DOCS}/defect-cases/`）に入れるかを尋ねる:
   「昇格する／直してから昇格する（人が `CASE_FILE` を直接直す）／昇格しない」。
   - 「直してから昇格する」: 人が直し終えたと言うまで待ってから 6. へ。
   - 「昇格しない」: 戻る（事例は CR の中に残る）。
6. Run via Bash: `{RA} case-promote --workspace-root {WORKSPACE_ROOT} --cr-path {CR_PATH}`。
   - 終了コード 1: `errors`（メタデータの表の欠け）を示し、「直してから昇格する／昇格しない」を尋ね直す（直したら 6. をもう一度）。
   - `promoted` が false: `warnings` を ⚠️ で示して戻る。
   - `promoted` が true: 昇格先 `file` と索引 `index` を示し、`CASE_PROMOTED` = true。`COMMIT_HINT` が true なら
     「`{DOCS}` が VCS で管理されていれば、`defect-cases/` の変更をコミットしてください」と案内する。
