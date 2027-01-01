# Check CHD Scope

> xddp-common の共通プロシージャ。`xddp-07-code` Step B・`xddp-08-verify` Step A から apply される。

## Check CHD Scope

工程7 の始めから変わったファイルを CHD と照らし、設計書（CHD）に無い変更を人に見せる一覧を作る。工程は止めない。

**Input:** `REPOS`（照らす repo の一覧。cross は入れない）, `CR_PATH`, `CR`
**Output:**
- `SCOPE_RESULTS_FILES`: repo → 照合の結果のパス（照らせなければ空文字列）
- `PENDING_ITEMS`: repo → コーディングメモの「未実施（人の判断が必要）」の行（`check` の `pending`）
- `SCOPE_NOTE`: 報告に出す文。repo ごとに持つ。手順をやり直した repo の分だけを置き換え、ほかの repo の分は残す

**Process:**
1. `REPOS` の repo ごとに Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/chd_scope_check.py check --cr-path {CR_PATH} --cr {CR} --repo {repo}`
   - 終了コード 0 で `known` が true: `SCOPE_RESULTS_FILES[repo]` = `report`。
   - 終了コード 0 で `known` が false: `SCOPE_RESULTS_FILES[repo]` = 空文字列。`reason` が `no_chd` 以外なら、`SCOPE_NOTE` に `⚠️ {repo}: 変更ファイルを設計書と照らせませんでした（{reason}）` と足す。
   - 終了コードが 0 でない: `SCOPE_RESULTS_FILES[repo]` = 空文字列、`PENDING_ITEMS[repo]` = 空。`SCOPE_NOTE` に stderr を ⚠️ で足す。
   どの場合も止めずに続ける。
2. `extra`・`extra_test` があれば、repo ごとの一覧を「要確認」として `SCOPE_NOTE` に足す:
   `| リポジトリ | ファイル（名前を変えたものは 元 → 新） | テストか | 理由（無ければ「理由の記録なし」） | 対応する SP |`
3. 報告で `SCOPE_NOTE` を示すとき、「要確認」が1件でもあれば（呼び出し元が足した、検証の報告の ⚠️ を含む）、次の案内を1回だけ添える:
   > ⚠️ 設計書（CHD）に無い変更か、設計書と違う実装があります。それぞれ、どうするかを決めてください（工程は完了しています）。
   > - CHD に戻す: CHD の §2・§4（設計の内容があれば §3 も）に足し、`/xddp-review {CR} design` でレビューしてから、`/xddp-feedback {CR} design` で CRS に反映する
   > - 取り消す: このチャットでファイル名を伝える（今の内容を退避してから、工程7 を始める前の内容に戻す）。できるのは、CHD に無いファイルとして照合で出たものだけで、ほかは人が直す。戻した後は `/xddp-08-verify {CR}` で確かめる
   > - そのまま残す: 何もしなくてよい
4. 人が「取り消す」と答えたら、人が挙げたファイルだけを Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/chd_scope_check.py revert --cr-path {CR_PATH} --cr {CR} --repo {repo} --file {ファイル}`（複数なら `--file` を繰り返す）
   終了コード 0 なら、戻したファイルと退避先（`backup`）を伝える。0 でなければ stderr を示す（ほかの方法で戻さない）。

人が選んでいないファイルを取り消さない。
