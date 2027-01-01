# Check CHD Scope

> xddp-common の共通プロシージャ。`xddp-07-code` Step B・`xddp-08-verify` Step A から apply される。

## Check CHD Scope

工程7 の始めから変わったファイルを CHD と照らし、設計書（CHD）に無い変更を見つける。工程は止めない。

**Input:** `REPOS`（照らす repo の一覧。cross は入れない）, `CR_PATH`, `CR`
**Output:**
- `SCOPE_RESULTS_FILES`: repo → 照合の結果のパス（照らせなければ空文字列）
- `PENDING_ITEMS`: repo → コーディングメモの「未実施（人の判断が必要）」の行（`check` の `pending`）

**Process:**
1. `REPOS` の repo ごとに Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/chd_scope_check.py check --cr-path {CR_PATH} --cr {CR} --repo {repo}`
   - 終了コード 0 で `known` が true: `SCOPE_RESULTS_FILES[repo]` = `report`。
   - 終了コード 0 で `known` が false: `SCOPE_RESULTS_FILES[repo]` = 空文字列。
   - 終了コードが 0 でない: `SCOPE_RESULTS_FILES[repo]` = 空文字列、`PENDING_ITEMS[repo]` = 空。
   どの場合も止めずに続ける。
2. 一覧と案内は、呼び出し元が報告の直前に `chd_scope_check.py report` で出す。ここでは示さない。
3. 人が「取り消す」と答えたら、人が挙げたファイルだけを Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/chd_scope_check.py revert --cr-path {CR_PATH} --cr {CR} --repo {repo} --file {ファイル}`（複数なら `--file` を繰り返す）
   終了コード 0 なら、戻したファイルと退避先（`backup`）を伝える。0 でなければ stderr を示す（ほかの方法で戻さない）。

人が選んでいないファイルを取り消さない。
