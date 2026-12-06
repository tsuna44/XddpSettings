# Regression Status

> xddp-common の共通プロシージャ。回帰の範囲と一緒に直す候補を確かめるスキル（xddp-06-design・xddp-09-test・xddp-investigate・xddp-revise・xddp-feedback）から apply される。

## Regression Status

工程6 Step A3 の回帰の範囲（CHD §7 の回帰の行）が、今の CHD §4・採用した波紋調査・設定より古いかを確かめる。
あわせて、工程6 Step A2.5 の一緒に直す候補（CHD §4・§4.1）が、今の CHD §4・§4.1・設定より古いかを確かめる（SPO の有無によらない）。

**Input:** `CR`, `CR_PATH`, `REPO`, `MODE`（`params`＝キーだけを返す／`status`＝古さを確かめる。既定 `status`）
**Output:** `REGRESSION_PARAMS_KEY`, `REGRESSION_BACKEND`, `COCHANGE_PARAMS_KEY`（MODE に依らず）、`STALE`, `RECORDED`, `FORMAT_ERROR`, `COCHANGE_STALE`, `COCHANGE_RECORDED`, `COCHANGE_FORMAT_ERROR`（MODE = status のとき）

**Process:**
1. Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Load Config" → `REPOS_KEYS`・`SPECOUT_BACKEND`・`SPECOUT_BACKEND_OVERRIDES`・`EXCLUDE_PATTERNS`・`INCLUDE_EXTENSIONS`・`SPECOUT_HIT_FILTER`・`SPECOUT_SLICE_H_AS`・`SPECOUT_SLICE`・`DESIGN_COCHANGE_MIN_FIELDS`・`DESIGN_COCHANGE_MAX_DEPTH`。
   Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_profile.py step --workspace-root {WORKSPACE_ROOT} --cr-path {CR_PATH} --step 6a`
   → 出力の `STEP_REGRESSION_MAX_DISTANCE` を `REGRESSION_MAX_DISTANCE` とする（空なら空。ほかの出力は使わず、呼び出し元の `STEP_*` を上書きしない）。
   CR の値を手続きが自分で解決し、呼び出し元の渡し方に依存しない（記録と比較で値が食い違わないように。工程6 Step A3 の `--max-distance` も同じ値）。
2. `REGRESSION_BACKEND` = `SPECOUT_BACKEND_OVERRIDES[REPO]` があればその値、無ければ `SPECOUT_BACKEND`。
   `REGRESSION_PARAMS_KEY` = `{REGRESSION_MAX_DISTANCE}|{REGRESSION_BACKEND}|{EXCLUDE_PATTERNS}|{INCLUDE_EXTENSIONS}|{SPECOUT_HIT_FILTER}|{SPECOUT_SLICE_H_AS}`。
   `COCHANGE_PARAMS_KEY` = `{DESIGN_COCHANGE_MIN_FIELDS}|{DESIGN_COCHANGE_MAX_DEPTH}|{SPECOUT_SLICE}|{EXCLUDE_PATTERNS}|{INCLUDE_EXTENSIONS}|{SPECOUT_SLICE_H_AS}`。MODE = params なら返す。
3. Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-06-design/scripts/chd_regression.py status --design-dir {CR_PATH}/06_design --specout-dir {CR_PATH}/04_specout --repos {REPOS_KEYS をカンマ区切り} --repo {REPO} --cr {CR} --params-key '{REGRESSION_PARAMS_KEY}' --recorded {CR_PATH}/06_design/{REPO}/work/regression/regression-inputs.json`
   → `STALE` = `stale`, `RECORDED` = `recorded`（入力の記録が無ければ `stale: false`・`recorded: false`）, `FORMAT_ERROR` = 空文字列。
   exit 1（関係する repo の §4 の書式の誤り）なら `STALE` = true, `RECORDED` = true, `FORMAT_ERROR` = stderr とする。
4. Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-06-design/scripts/chd_cochange.py status --design-dir {CR_PATH}/06_design --specout-dir {CR_PATH}/04_specout --repos {REPOS_KEYS をカンマ区切り} --repo {REPO} --cr {CR} --params-key '{COCHANGE_PARAMS_KEY}' --recorded {CR_PATH}/06_design/{REPO}/work/cochange/cochange-inputs.json`
   → `COCHANGE_STALE` = `stale`, `COCHANGE_RECORDED` = `recorded`, `COCHANGE_FORMAT_ERROR` = 空文字列（入力の記録が無ければ `stale: false`・`recorded: false`）。
   exit 1（§4 の書式の誤り）なら `COCHANGE_STALE` = true, `COCHANGE_RECORDED` = true とし、`FORMAT_ERROR` が空なら stderr を入れる。
   exit 4（§4.1 の書式の誤り）なら `COCHANGE_STALE` = true, `COCHANGE_RECORDED` = true, `COCHANGE_FORMAT_ERROR` = stderr とする（`FORMAT_ERROR` は変えない）。
   （3. の回帰の範囲は SPO の無い repo では記録が無く `STALE` = false になるが、4. は SPO によらない。）
