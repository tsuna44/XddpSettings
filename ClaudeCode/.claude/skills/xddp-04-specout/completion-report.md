# xddp-04-specout 完了の報告

> このファイルは xddp-04-specout 専用の手順。`SKILL.md` の「## Step E: Report in Japanese」が Read し、「## Completion Report」を apply する。他スキルから参照しないこと。
> 変数は `SKILL.md` の値をそのまま使う。本文の「Step B」「Step D」等は `SKILL.md` の手順を指す。

## Completion Report

Report: repos investigated, waves executed per repo, affected file count per repo, cross/ synthesis result, review rounds.
`OPEN_COUNT` が 1 以上なら、次を示し（答えは待たない）、続けて Step C6 の `OPEN_ITEMS_NOTE` をそのまま示す:
> 未決の項目が {OPEN_COUNT} 件あります。{`OPEN_LIST_FILE` が空でなければ: 全件の一覧: `{OPEN_LIST_FILE}`}
> 母体調査の結果で決められるものは、次の工程の前に `/xddp-revise {CR} req` で反映できます。
`OPEN_COUNT` が 0 で `OPEN_ITEMS_NOTE` が空でなければ（確認できなかったとき）、`OPEN_ITEMS_NOTE` だけを示す。

Step B の spec-writer の報告と `PROPAGATION_NOTE` は、Step D の1. で読んだ値から示す（値が無ければ、この実行で得た値）。
Step B の spec-writer の報告の「削除した要素」（消した ID・タイトル・理由、付記C に残った ID、子の無くなった SR・UR）を、なしでなければそのまま示す。
Step B の spec-writer の報告の「追加した要素」を、なしでなければそのまま示す。
Step B の spec-writer の報告の「書き換えた要素」を、なしでなければそのまま示す（書き換えた SP の下流の場所は共通プロシージャ「## Propagate CRS Changes」が示す）。
Step B の `PROPAGATION_NOTE` が空でなければ、そのまま示す。
加えて repo ごとに次を報告する（値は `specout_bfs.py run-list --repo-dir {CR_PATH}/04_specout/{repo}` の出力・採用した各調査の
`ripple/{名前}/discovery-log.md`・`ripple/{名前}/work/metrics.jsonl`・`ripple/{名前}/work/verify-sweep.json`・`work/ripple-summary.json`・
`work/documented-files.md`・`work/prelim-gap-reviewed.md`・`work/hypotheses/digest.md`・`{CR_PATH}/metrics.jsonl` の `specout_doc_summary` の最新の行から転記する。
自分で数え直さない）:
- 影響仮説（cross 以外）: `{CR_PATH}/04_specout/{repo}/work/hypotheses/digest.md` の1行目（件数の行）と「残った不足:」の行をそのまま転記する（無ければ「影響仮説のファイルが無い」）。
- 波紋調査: 調査ごとに名前・由来・状態・採用の有無（`run-list`）。初回の調査を作らなかった repo は「未実施（人の判断。`work/no-ripple.json`）」、
  `work/ripple-unavailable.json` がある repo は「未実施（判定エンジンを確認できず。`work/ripple-unavailable.json`）」と、下の「**直した後の戻り方**」。
  `ENGINE_INCOMPLETE_REPOS` の repo は「途中（判定エンジンが使えない。環境を直して `/xddp-04-specout {CR}` を再実行すると波ループの途中から続く。
  工程4b の CRS の更新までやり直す）」。
  以下の判定エンジン〜再訪の項目は採用した調査ごとに出す（採用した調査が無い repo は出さない）。
- 同じ呼び出し口の関数（`work/callslot-seeds.json` がある repo だけ。1行）: 選択（`choice` が `none`＝行わない／`recommended`＝おすすめ／
  `selected`＝選択）・シード数（`symbols` の数）・調査 `callslot` の状態と採用の有無（`run-list`。行が無ければ「なし」）。
  `callslot` が採用済みなら「外す場合は `/xddp-investigate {CR} unadopt --name callslot --repo {repo}`」、採用前なら
  「外す場合は `/xddp-investigate {CR} remove --name callslot --repo {repo}`」を添える。
- 追加下調べで資料にしたファイル数（`additional_file_count`）・関係なしと判断したファイル数（`gap_reviewed_unrelated_count`）・
  資料にできなかったシードの直接参照の数（`prelim_gap_count`。うち上限超過 `gap_over_limit_count`）・
  依頼調査で資料にしたファイル数（`requested_file_count`。1件以上のときだけ）。
- 検証スイープの未記録ファイル数（調査ごとの `work/verify-sweep.json` の `unrecorded_hits`。あれば SPO §9 を参照するよう添える）。
- 判定エンジン（`slice` / `rule`）。discovery-log の「## 探索設定」に判定エンジンの警告があればその文面。
  `SWITCHED_REPOS` に入った repo は「Wave {wave} から規則判定に切り替え」。
- LLM 分類に回ったヒット数（`metrics.jsonl` の波ごとの `llm_hits` の合計）。
- 打ち切りの有無（「## 打ち切り記録」の理由別の件数）。`wave-limit` があれば「`SPECOUT_MAX_WAVE_DEPTH` を上げて再実行すると
  続きから探索します」、`hit-budget` / `llm-budget` があれば「`/xddp-investigate {CR} ripple --adopt {シンボル}` で新しい調査として追えます」を添える。
- 予算で打ち切った投入シンボル（「## 予算で打ち切った投入シンボル（Wave N）」の各節の転記。あれば強調する）。
- 要約の拡大による再訪の件数（`metrics.jsonl` の `revisit_count` の合計）。
`HAS_CROSS` = true の場合は、`{CR_PATH}/04_specout/cross/work/cross-propagation-log.json` の `status` = `no-ripple` の要素の数
（初回の波紋調査を作らない repo のため見送ったクロスリポジトリ伝播）を報告する（0 なら省略）。

**直した後の戻り方**（`work/ripple-unavailable.json` がある repo があるときに示す）:
> 環境を直した後、波紋調査を足すには次のどちらかを行う:
> - `/xddp-investigate {CR} ripple --adopt --repo {repo} {シンボル…}`: 人の調査として足し、採用すると SPO を仕上げ直す（下調べ資料・人が直した SPO は残る。
>   CRS には反映されないので、必要なら `/xddp-feedback` 等で反映する）。
> - `/xddp-04-specout {CR}` の再実行: 工程4b で CRS を更新した後なので、下調べからやり直しになる（SPO・モジュール資料・候補表・影響仮説は作り直され、
>   人が SPO に加えた直しは消える）。工程4b の CRS の更新までやり直す。
