# Final Review Pass

> xddp-common の共通プロシージャ。呼び出し元スキルから apply される。

## Final Review Pass

Human Review Gate 通過後、`CHANGED = true` の場合に実施する最終 AI レビュー1回分の共通フロー。
各スキルの Step B2（または Step A3）直後の `If CHANGED:` 分岐から apply して使用する。
🔴 が残れば人に判断を委ねる。`FIXER_AGENT` が渡されたときは、人が選べば1回だけ直して見直す。

**Input:**
- `DOCUMENT_TYPE`: レビュアーに渡す文書種別
- `NEXT_DOCUMENT_TYPE`（任意）: 次工程の文書種別
- `TARGET_FILE`: レビュー対象ファイルのパス（`TARGET_FILES` が指定される場合は省略される）
- `TARGET_FILES`（任意。`TARGET_FILE` とは相互排他。バッチレビュー専用 — xddp-11-specs 対応。
  `## Invoke Reviewer` の同名 Input と同一契約）
- `REFERENCE_FILES`: レビュー時に参照するファイル一覧
- `REVIEW_ROUND`: レビューラウンド番号（`last_round + 1` を呼び出し元が算出して渡す）
- `OUTPUT_FILE`: レビュー結果の出力先パス
- `EXTRA_REVIEWER_PARAMS`（任意, key-value 形式, default: 空）: `xddp-reviewer` への Agent tool 呼び出し
  （Process 手順1）に追加でそのまま渡すパラメータ。`DOCUMENT_TYPE` 固有の
  判定基準値を `xddp-reviewer` に伝える汎用の受け渡し口（例: `TSP` レビュー時の `MIN_COVERAGE`）。
  呼び出し元が指定しない場合は Process 手順1の呼び出しに何も追加しない（既存の呼び出しと完全に同一）。
- `RESUMABLE`（任意, default: `false`）: `true` の場合、終わったことを再開の記録に残す。
  `~/.claude/skills/xddp-common/procedures/resume-units.md` を Read 済みの工程だけが渡す
- `STEP_LABEL`（`RESUMABLE` のとき必須）: 直前のゲートのラベル
- `FIXER_AGENT`・`FIXER_PARAMS`（任意。両方渡すか、両方省く）: 人が「AI に直させる」を選んだときに呼ぶ修正役と、その入力（「## Review Loop」の同名 Input と同じ）。
  `CR_PATH`・`WORKSPACE_ROOT` は呼び出し元の値を使う
- `RESUME_FILES`（任意, default: `TARGET_FILE` だけ）: `RESUMABLE` のとき、このレビューが見る成果物の一覧（「## Review Loop」の同名 Input と同じ）

**Process:**
1. Read `~/.claude/skills/xddp-common/procedures/invoke-reviewer.md`, apply "## Invoke Reviewer" with:
   DOCUMENT_TYPE: {DOCUMENT_TYPE},
   （TARGET_FILES が指定されている場合）TARGET_FILES: {TARGET_FILES},
   （TARGET_FILE が指定されている場合）TARGET_FILE: {TARGET_FILE},
   REFERENCE_FILES: {REFERENCE_FILES},
   REVIEW_ROUND: {REVIEW_ROUND}, OUTPUT_FILE: {OUTPUT_FILE},
   （NEXT_DOCUMENT_TYPE が指定されている場合のみ）NEXT_DOCUMENT_TYPE: {NEXT_DOCUMENT_TYPE},
   （EXTRA_REVIEWER_PARAMS が指定されている場合のみ）EXTRA_REVIEWER_PARAMS: {EXTRA_REVIEWER_PARAMS}
2. Read `{OUTPUT_FILE}`. 対応状況が `⬜ 未対応` の 🔴 が残っていれば:
   - `FIXER_AGENT` が無い: inform the user and ask whether to fix again or proceed.
   - `FIXER_AGENT` がある: 🔴 の一覧を示して「1. AI に直させる／2. このまま進む」を尋ねる。`1` なら:
     a. `{WORKSPACE_ROOT}/xddp.config.md` の `FIX_STRATEGY.{DOCUMENT_TYPE}`（無ければ `balanced`）を `FIXER_PARAMS` に `FIX_STRATEGY` として足し、
        Agent tool `subagent_type={FIXER_AGENT}` を1回呼ぶ。
     b. 手順1 を、`REVIEW_ROUND` + 1 でもう一度だけ行う。
     c. `⬜ 未対応` の 🔴・🟡 が残っていなければ、Run via Bash（ベストエフォート）:
        `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_progress.py note-remove --cr-path {CR_PATH} --review-file {OUTPUT_FILE}`
     d. `⬜ 未対応` の 🔴 が残っていれば、件数を示して「1. このまま進む／2. 止める」を尋ねる。
        `2` なら手順3 を行わずに工程を止める。工程の状態は 🔄 進行中のままとし、「成果物を直してから工程のコマンドを再実行し、「続きから始める」を選ぶと、
        最終レビューから行います」と伝える。
3. `RESUMABLE` なら、手順2 の人の答えまで終えてから、単位 `final:{STEP_LABEL}:{OUTPUT_FILE}` を `done` にする（出力は `RESUME_FILES` のうちある物と `OUTPUT_FILE`）。
