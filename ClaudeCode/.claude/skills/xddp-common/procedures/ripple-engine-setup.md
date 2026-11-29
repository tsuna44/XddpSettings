# Ripple Engine Setup

> xddp-common の共通プロシージャ。波紋調査を行うスキル（xddp-04-specout・xddp-investigate・xddp-05-arch）と、一緒に直す候補を求める xddp-06-design（Step A2.5）・影響仮説の確認（"## Hypotheses Check"。xddp-04-specout Step A-Prelim と "## Specout Finish" から）から apply される。

## Ripple Engine Setup

波紋調査の判定エンジン（スライス判定／規則判定）を決める。`CR_PROFILE` によらない。

**Input:** `SPECOUT_SLICE`, `SPECOUT_SLICE_PYTHON_BIN`, `ON_FAILURE`（任意。`stop`〔既定〕／`fallback`）

**Output:** `SLICE_PY`, `PROBE_ENGINE`, `EFFECTIVE_SLICE_ENGINE`, `USE_PROBE_WARNING`, `FALLBACK_NOTE`（fallback したときの ⚠️ の文）,
`FALLBACK_FROM`（fallback したときの `SPECOUT_SLICE_PYTHON_BIN` の設定値）, `FALLBACK_TO`（fallback したときに代わりに使った Python）,
`SETUP_ERROR`（`ON_FAILURE` = `fallback` で判定エンジンを決められなかったときの stderr と案内）。該当しなければいずれも空。

**Process:**
1. Let `SLICE_PY` = `SPECOUT_SLICE_PYTHON_BIN`（空なら `command -v python3 || command -v python` の結果）。
2. Run via Bash: `"{SLICE_PY}" ~/.claude/skills/xddp-04-specout/scripts/specout_slice.py probe`
   （ここではファイルに書かない。警告文を `init` に渡すファイルは、調査を始めるとき〔`init` の前〕に調査ごとに
   `{調査のディレクトリ}/work/slice-probe.json` に書く）
   スクリプトが見つからない場合は、`ON_FAILURE` によらず setup.sh 実行を案内して停止する。`SLICE_PY` が起動できない・exit 非0 の場合:
   - `ON_FAILURE` = `stop`（既定）: stderr を表示し、`SPECOUT_SLICE_PYTHON_BIN` の確認を案内して停止する（設定の誤りを規則判定で黙って隠さない）。
   - `ON_FAILURE` = `fallback` で `SPECOUT_SLICE_PYTHON_BIN` が空でなく、まだやり直していない: `FALLBACK_FROM` = `SPECOUT_SLICE_PYTHON_BIN`、
     `SLICE_PY` = `command -v python3 || command -v python` の結果として、手順2 からやり直す（1回だけ）。やり直しが手順4 まで進んだら
     `FALLBACK_TO` = `SLICE_PY` とし、`FALLBACK_NOTE` = 「⚠️ `SPECOUT_SLICE_PYTHON_BIN`（`{FALLBACK_FROM}`）の Python で判定エンジンの確認（probe）が
     失敗したため（{最初の probe の stderr の1行目}）、設定しない場合と同じ Python（`{SLICE_PY}`）で実行した（判定エンジン: {EFFECTIVE_SLICE_ENGINE}）。
     パス・その Python の環境を確認してください。」とする（直した後の検査のやり直し方は呼び出し元が添える）。
   - `ON_FAILURE` = `fallback` で、やり直しでも失敗した場合と `SPECOUT_SLICE_PYTHON_BIN` が空で失敗した場合: 停止せず、
     `SETUP_ERROR` に stderr の1行目（やり直しでも失敗した場合は、設定の Python と既定の Python の両方の stderr の1行目を、どちらの
     Python のものかを添えて）と、Python の環境の確認の案内を入れる。`SLICE_PY`・`PROBE_ENGINE`・`EFFECTIVE_SLICE_ENGINE`・
     `FALLBACK_NOTE`・`FALLBACK_FROM`・`FALLBACK_TO` は空にして戻る（手順3・4 を行わない。止めるかは呼び出し元が決める）。
3. Let `PROBE_ENGINE` = stdout の `engine`（`slice` / `unavailable`）。
4. If `SPECOUT_SLICE` = `off`: Let `EFFECTIVE_SLICE_ENGINE` = `rule`, `USE_PROBE_WARNING` = false。
   Else if `PROBE_ENGINE` = `slice`: Let `EFFECTIVE_SLICE_ENGINE` = `slice`, `USE_PROBE_WARNING` = false。
   Else: Let `EFFECTIVE_SLICE_ENGINE` = `rule`, `USE_PROBE_WARNING` = true（警告文は、調査ごとに書く probe の出力ファイルにあり、
   `init` が読む）。

`EFFECTIVE_SLICE_ENGINE` は、状態ファイルを新しく作る調査の `seed-preview` と `init`、影響仮説の確認（"## Hypotheses Check"。xddp-04-specout Step A-Prelim と "## Specout Finish" から）の一緒に直す候補の作成に渡す。`seed-preview` は候補表の
注記行の案内にこの値を使い、判定エンジンを state に保存するのは `init` である。既に状態ファイルがある調査の判定エンジンは
state の `slice_engine` を正とする（"## Ripple Engine Check"）。
