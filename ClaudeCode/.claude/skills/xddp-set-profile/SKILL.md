---
name: xddp-set-profile
description: XDDP CRプロファイル切替: CR_PROFILE（組み込みの full・quick か独自の定義）を明示的に切り替える。同じ名前を指定すると、書き換えた定義を CR に写し直す。工程の途中で影響範囲の見積もりが変わった場合に使用する。「quickに切り替えて」「fullに戻して」などで起動する。
argument-hint: "CR番号 {プロファイル名} [理由]"
---

You are executing **XDDP Set Profile — Switch CR_PROFILE**.

**Arguments:** $ARGUMENTS = CR_NUMBER NEW_PROFILE [REASON]
- CR_NUMBER: required; the CR whose `CR_PROFILE` to switch
- NEW_PROFILE: required; プロファイル名（組み込みの `full`・`quick`、または `{WORKSPACE_ROOT}/xddp-profiles/{名前}.json` の独自の定義）
- REASON: optional; free-text reason recorded in the progress.md history (e.g. specout completion revealed the CR is smaller/larger than expected)

---

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## CR Resolution" with $ARGUMENTS → let `CR`, `REST_ARGS`
（および `CR_PROFILE` を含む標準設定バンドル。ここでの `CR_PROFILE` は「切替前」の現在値）。
Let `CR_PATH` = `{WORKSPACE_ROOT}/{XDDP_DIR}/{CR}`（`## CR Resolution` 自身は `CR_PATH` を返さないため、呼び出し元が明示的に構築する）。

## Step 1: Resolve target profile and reason

Let `NEW_PROFILE` = 1st token of `REST_ARGS`, `REASON` = 残りのトークンを結合した文字列（任意）。

1. `NEW_PROFILE` が空の場合: エラーを報告して停止。
2. Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_profile.py validate --workspace-root {WORKSPACE_ROOT} --name {NEW_PROFILE}`
   - 終了コード 1: 出力の `profiles[0].errors` を伝えて停止する（人が明示した名前のため、`full` で続けない）。
   - `profiles[0].warnings` があれば ⚠️ で表示して続ける。
3. Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_profile.py snapshot --workspace-root {WORKSPACE_ROOT} --cr-path {CR_PATH} --name {NEW_PROFILE} --dry-run`
   → 出力の `old_name` が `NEW_PROFILE` と同じで `same` が true の場合: 「既に {NEW_PROFILE} です」と伝えて停止（no-op）。
   名前が同じでも `same` が false（CR の写しが無い、または定義ファイルが写しの後に書き換えられた）なら Step 2 へ進み、写し直す。

## Step 2: Write the definition and progress.md header

1. Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_profile.py snapshot --workspace-root {WORKSPACE_ROOT} --cr-path {CR_PATH} --name {NEW_PROFILE}`
   → `{CR_PATH}/profile.json` を書く。let `OLD_PROFILE` = 出力の `old_name`、`PROFILE_CHANGES` = 出力の `changes`
   （書く前の写しとの違い。写しが無い CR では progress.md の名前で解決した定義との違い）。
2. Run via Bash:
   `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_progress.py set-profile --cr-path {CR_PATH} --profile {NEW_PROFILE}`
3. Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Resolve Step Profile" with `CR_PATH`, `STEP: 5`
   → let `NEW_CROSS_ONLY` = `STEP_CROSS_ONLY`（新しい写しの工程5の扱い）。

## Step 2.5: Repair progress.md state affected by the previous profile

プロファイルの切替は「どの工程を実施するか」を変えるため、前のプロファイルの前提で書き込まれた
progress.md の記録を実フローに追従させる（`/xddp-status` の誤案内を防ぐ）。

1. `NEW_CROSS_ONLY` = `false` の場合、`## 工程進捗` テーブルの工程5の状態を確認し、
   `⏭️ スキップ（対象外）` または `⏭️ スキップ（cross DSN のみ生成）` であれば
   `⬜ 未着手` に戻す（成果物列も `-` にクリアする）:
     `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_progress.py update --cr-path {CR_PATH} --step 5 --state "⬜ 未着手" --detail "-" --artifact-link "-"`
   （`--artifact-link "-"` を渡さないと、前のプロファイルで設定された cross DSN のリンクが成果物列に残り、
   `xddp-status`「## 6. Artifact checklist」が未着手の工程5を ✅ と表示してしまう。
   `xddp_progress.py` は `--artifact-link` 省略時に既存値を保持するため、クリアには明示的な値の
   指定が必要。空文字 `""` は falsy で無視されるため `-` を渡すこと）
   （`update` サブコマンドのオプションは `--cr-path` / `--step` / `--state` / `--detail` / `--artifact-link`）
   （工程5は `NEW_CROSS_ONLY` = false では実施対象であり、`⏭️` のまま残すと `/xddp-status` が工程5を完了扱いで
   読み飛ばす。工程3の `⏭️ スキップ（工程2に統合）` は成果物が既に統合生成済みであり
   やり直さないため戻さない。Step 4 の案内と整合する）
2. 工程1が ✅ 完了でなければ、`## 次に実行すべきコマンド` 欄を書き換えない（工程1のコマンド
   〔開発モードによっては `/xddp-01-req-assist {CR}`〕のまま）。
   工程1が ✅ 完了なら、同じ欄を新しいプロファイルにおける実際の次工程で更新する
   （`## 工程進捗` テーブルの先頭から最初の `⬜ 未着手` を持つ工程を探し、その工程のコマンドを
   設定する。`xddp-status` の判定ロジックに準じる）。

## Step 3: Record the change

Run via Bash:
  `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_progress.py history-add --cr-path {CR_PATH} --step - --text "{TEXT}"`
  `TEXT` は、`OLD_PROFILE` と `NEW_PROFILE` が違えば「CRプロファイルを {OLD_PROFILE} → {NEW_PROFILE} に変更（理由: {REASON、未指定なら「未記入」}）」、
  同じなら「CRプロファイル {NEW_PROFILE} の定義を CR に写し直した（理由: {REASON、未指定なら「未記入」}）」。

## Step 4: Report impact to the user (Japanese)

すでに完了・スキップ済みの工程には遡及しないことを明示する:

- 変わること: `PROFILE_CHANGES` の各行を箇条書きで示す（空なら「工程・レビューの設定は変わりません」）。
- 工程2/3（統合済みの場合）はそのまま維持する。新しい定義で工程3をまとめない場合、追加のAIレビューが必要なら `/xddp-review {CR} req` を案内する。
- 既に完了した工程4はそのまま（再探索しない）。
- Step 2.5 で工程5を `⬜ 未着手` に戻した場合は、`/xddp-05-arch {CR}` を実行すれば通常どおり実施できることを案内する
  （工程ごとの設定値は毎回のスキル実行時に CR の写しから読み直されるため、切替後の実行は新しい定義で動く）。
- 未着手の工程は新しい定義の内容で進む。
- 定義ファイル（`xddp-profiles/{名前}.json`）を書き換えても、`/xddp-set-profile {CR} {名前}` で写し直すまでこの CR には効かないことを1行添える。
- 次のコマンド: 工程1が ✅ 完了でなければ、progress.md の「## 次に実行すべきコマンド」の値を案内する。
  それ以外は `## 工程進捗` テーブルを確認し、次に実行すべきコマンドを案内する（`xddp-status` の判定ロジックに準じる）。
