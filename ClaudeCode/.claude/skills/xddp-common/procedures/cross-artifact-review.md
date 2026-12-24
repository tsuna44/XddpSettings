# Cross Artifact Review

> xddp-common の共通プロシージャ。呼び出し元スキルから apply される。

## Cross Artifact Review

cross/ 配下の成果物（SPO/DSN/CHD の cross バージョン）に対する AI レビュー→インライン修正共通フロー。
`HAS_CROSS` が true の場合のみ、各スキルの Step A2-cross / Step B-cross から apply して使用する。
cross/ 成果物にはインタフェース仕様等に特化した性質上、専用の fixer agent が存在しないため、
指摘があれば呼び出し元スキルが直接 `TARGET_FILE` を編集する。

**Input:**
- `CR_PATH`: CRフォルダのパス
- `STEP_NUM`: progress.md 上の対象ステップ番号（例: `4a`, `5`, `6a`）
- `STEP_LABEL`: progress.md の詳細ステップに使う呼び出し元固有のステップ識別子（例: `Step A2-cross`, `Step B-cross`）
- `DOCUMENT_TYPE`: レビュアーに渡す文書種別（SPO / DSN / CHD）
- `NEXT_DOCUMENT_TYPE`: 次工程の文書種別（DSN / CHD / TSP）
- `TARGET_FILE`: cross 成果物のパス
- `REFERENCE_FILES`: レビュー時に参照するファイル一覧
- `OUTPUT_FILE`: レビュー結果の出力先パス
- `DOC_DESCRIPTION`: 末尾注記に挿入する、この cross 成果物の性質を表す一文（例:
  `インタフェース仕様に特化した成果物`／`インタフェース仕様・実装依存順序に特化した成果物`／
  `インタフェース変更のサマリに特化した成果物`）
- `EXTRA_REVIEWER_PARAMS`（任意, key-value 形式, default: 空）: `xddp-reviewer` への Agent tool 呼び出し
  （Process 手順2）に追加でそのまま渡すパラメータ。`## Review Loop`・`## Invoke Reviewer` と同一契約
  （例: cross SPO/CHD/TSP レビュー時の `LIGHT_REVIEW`）。呼び出し元が指定しない場合は Process 手順2の
  呼び出しに何も追加しない（既存の呼び出しと完全に同一）。
- `RESUMABLE`（任意, default: `false`）: `true` の場合、レビューと修正の再開の記録を残し、記録の続きから始める。
  `~/.claude/skills/xddp-common/procedures/resume-units.md` を Read 済みの工程だけが渡す。単位の名前は `review:{OUTPUT_FILE}#r1`・`#f1` と
  全体の `review:{OUTPUT_FILE}`、出力はどれも `TARGET_FILE` と `OUTPUT_FILE`（パスは CR フォルダからの相対パス）。

**Process:**
0. `RESUMABLE` なら、下の「再開の表」で始め方を決める。
1. Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
   CR_PATH: {CR_PATH}, STEP_NUM: {STEP_NUM}, STATE: 🔄 進行中,
   DETAIL_STEP: `{STEP_LABEL}: cross {DOCUMENT_TYPE}レビュー中`
2. （`RESUMABLE` なら、先に `OUTPUT_FILE` だけを `backup` し、レビュアーが戻ったら単位 `#r1` を `done` にする）
   Read `~/.claude/skills/xddp-common/procedures/invoke-reviewer.md`, apply "## Invoke Reviewer" with:
   DOCUMENT_TYPE: {DOCUMENT_TYPE}, NEXT_DOCUMENT_TYPE: {NEXT_DOCUMENT_TYPE}, TARGET_FILE: {TARGET_FILE},
   REFERENCE_FILES: {REFERENCE_FILES}, REVIEW_ROUND: 1, OUTPUT_FILE: {OUTPUT_FILE},
   （EXTRA_REVIEWER_PARAMS が指定されている場合のみ）EXTRA_REVIEWER_PARAMS: {EXTRA_REVIEWER_PARAMS}
3. Read `{OUTPUT_FILE}`. Section 2 の表に、対応状況が `⬜ 未対応` の 🔴・🟡 の行があれば、`{TARGET_FILE}` を直接直す
   （cross/ {DOCUMENT_TYPE} has no dedicated fixer agent — fix inline）。
   （`RESUMABLE` なら、直し始める前に単位 `#f1` を `begin` し、下の表まで直し終えたら `done` にする）
   直し方は `{WORKSPACE_ROOT}/xddp.config.md` の `FIX_STRATEGY.{DOCUMENT_TYPE}`（未指定は `balanced`）で選ぶ。`WORKSPACE_ROOT` は呼び出し元が「## CR Resolution」で持っている値を使う。
   直し方の選び方: 1つの指摘に複数の直し方がありうるとき、`efficiency` は影響が最も小さい直し方を選ぶ。`ideal`・`balanced` は影響が広くても本来あるべき姿の直し方を選ぶ（`balanced` は `ideal` と同じに扱い、人には確認しない）。どちらの場合も、選んだ直し方に必要な範囲だけを直す。
   直した後、`{OUTPUT_FILE}` の Section 2 の表で、直した行の「対応内容」に直した内容を書き、「対応状況」を `✅ 対応済` にする。
   直さなかった行は `⬜ 未対応` のまま残す。直す必要が無いと判断した行は、理由を「対応内容」に書いて `➖ 対応不要` にする。Section 1 の件数の表も合わせて直す。
   Output updated review summary.
4. After fixing, re-read `{OUTPUT_FILE}` and count the rows in the Section 2 table whose 重要度 is 🔴 and 対応状況 is `⬜ 未対応`.
   If 🔴 items remain: warn the human:
   > ⚠️ cross/ {DOCUMENT_TYPE} レビューで 🔴 指摘 {N} 件が残存しています。手動確認してください: `{OUTPUT_FILE}`
5. 注: cross/ {DOCUMENT_TYPE} は{DOC_DESCRIPTION}でサイズが小さく、1パスで修正が収束しやすい。
   per-repo の max_rounds ループは省略する（設計上の意図的省略）。
6. `RESUMABLE` なら（飛ばしたときを除く）、単位 `review:{OUTPUT_FILE}` を `done` にする。

**再開の表**（`RESUMABLE` = `true` のとき。手順0 で使う）

「最後の記録」の決め方と、「## Resume Units」の決まり2 に当たるときの扱いは、`~/.claude/skills/xddp-common/procedures/review-loop.md` の「再開の表」と同じ。

| 最後の記録 | 始め方 |
|---|---|
| 全体が `done` で、`TARGET_FILE` が `STALE_REVIEWS` に無い | 何も行わずに終わる |
| 全体が `done` で、`TARGET_FILE` が `STALE_REVIEWS` にある | 手順の代わりに、`review-loop.md` の「直された成果物のレビュー」を行って終わる（`REVIEW_OUTPUT_FILE` は `OUTPUT_FILE`） |
| `#r1` が `done`、または `#f1` が `begin` だけ | 手順3 から |
| `#f1` が `done` | 手順4 から。レビューはもう行わない |
| 無い | 手順1 から |
