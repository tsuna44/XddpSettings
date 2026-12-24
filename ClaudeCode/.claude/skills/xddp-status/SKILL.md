---
name: xddp-status
description: XDDP 進捗確認: CRの現在フェーズと成果物の状態を一覧表示する。「進捗確認して」「どこまで進んでる？」などで起動する。
argument-hint: "[CR番号]"
---

You are executing **XDDP Status Check**.

**Arguments:** $ARGUMENTS = CR_NUMBER (optional)

---

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Load Config"
→ let `WORKSPACE_ROOT`, `XDDP_DIR`, `REPOS_KEYS`, `IS_MULTI`（他の戻り値は本スキルでは未使用）.

## 1. Locate progress files
- If CR_NUMBER given → read `{WORKSPACE_ROOT}/{XDDP_DIR}/{CR_NUMBER}/progress.md`.
- If omitted → find all `{WORKSPACE_ROOT}/{XDDP_DIR}/*/progress.md`.

## 2. Display for each CR

表示する CR ごとに、CR フォルダを `{WORKSPACE_ROOT}/{XDDP_DIR}/{CR番号}` として開発モードを解決する（本スキルは CR Resolution を通らないため）:
`PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_config.py cr-mode --workspace-root {WORKSPACE_ROOT} --cr-path {CRフォルダ}`
→ `DEVELOPMENT_MODE`・`SOURCE`・`WARNINGS`。`WARNINGS` は ⚠️ で表示する。
スクリプトが無い・失敗したときは開発モードの表示だけを省き、ほかの表示は続ける。

`⚡ 次のコマンド:` は、工程1が ✅ 完了でない CR では progress.md の「## 次に実行すべきコマンド」の値を出す
（開発モードによっては工程1の間に `/xddp-01-req-assist {CR番号}` を示すため）。

If `progress.md` に `## CR 中止` セクションが存在する場合:
  ヘッダ行に `🛑 中止済み（{中止日}）` バッジを表示し、`⚡ 次のコマンド:` 行は表示しない
  （中止済み CR は再開を前提としないため）。
  工程進捗テーブル・完了カウントの表示は通常通り行う（中止時点の状態を確認できるようにする）。

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📋 CR: {CR番号} — {タイトル}
開発モード: {DEVELOPMENT_MODE}{SOURCE が config なら「（config の値）」、default なら「（既定）」}
開始日: {開始日}  最終更新: {最終更新日}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
工程進捗: (show all 15 progress rows (工程1〜11・サブ工程含む) with emoji status, 詳細ステップ, and completion dates)
  - 状態が ⬜ 未着手 / ✅ 完了 の行は 詳細ステップ を省略してよい
  - 状態が 🔄 / 👀 / 🔁 / ⏸ の行は 詳細ステップ を必ず表示する
  - 例: `| 5 | 実装方式検討 | 👀 レビュー待ち | Step B2: 人レビュー待ち | ... |`
{下の「続きから再開できる工程」に当たる工程があれば、その行}

完了: {X} / 15 行（工程1〜11・サブ工程含む）
⚡ 次のコマンド: /xddp-XX-YYY {CR番号}
```

**続きから再開できる工程:** 状態が 🔄・👀・⏸ の工程ごとに（中止済み CR は飛ばす）、Run via Bash:
`PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_progress.py entry --cr-path {CRフォルダ} --step {工程番号}`
`resume.supported` が true で、`resume.available` が true か `gate_waiting` が null でなければ、1行添える:
> ↩️ `{工程のコマンド}` を再実行すると、続きから始められることがあります（工程2 は `/xddp-02-analysis {CR番号}`、工程3 は `/xddp-03-req {CR番号}`、工程4a は `/xddp-04-specout {CR番号}`、工程5 は `/xddp-05-arch {CR番号}`、工程6a は `/xddp-06-design {CR番号}`、工程7 は `/xddp-07-code {CR番号}`、工程9 は `/xddp-09-test {CR番号}`）

スクリプトが無い・失敗したときは、この行だけを省く。

## 3. Check for unresolved review warnings
In the already-read progress.md content, scan the `## 備考・メモ` section for lines
starting with `⚠️ 工程`. For each found line, display:
> ⚠️ {CR番号} {その行の内容}
(No additional file reads required.)

## 3.5. Check open items in CRS

手順1 で読んだ progress.md ごとに、その CR を `{CR番号}`、CR フォルダを `{WORKSPACE_ROOT}/{XDDP_DIR}/{CR番号}` とする。
progress.md に `## CR 中止` または `## CR クローズ` の節がある CR は飛ばす。
`{WORKSPACE_ROOT}/{XDDP_DIR}/{CR番号}/03_change-requirements/CRS-{CR番号}.md` がある CR ごとに:
Read `~/.claude/skills/xddp-common/procedures/check-open-items.md`, apply "## Check Open Items" with:
  CRS_FILE: {WORKSPACE_ROOT}/{XDDP_DIR}/{CR番号}/03_change-requirements/CRS-{CR番号}.md
  ON_ERROR: continue
→ let `OPEN_COUNT`, `OPEN_ITEMS_NOTE`, `OPEN_IDS`.
`OPEN_COUNT` が 1 以上なら表示する:
> ❓ {CR番号} 未決の項目: {OPEN_COUNT} 件（{OPEN_IDS}）
> SP の一覧は `/xddp-crs-view {CR番号} --format tree --status "🔍 要検討,❓ 未決"` で見られます（UR・SR と「5. 未決事項」は CRS 本文で確かめてください）。

## 4. 工程11 分割実行の残タスク表示

If `progress.md` contains a "## 工程11 分割実行メモ" section (written by xddp-11-specs when split execution was chosen):

（`IS_MULTI` は冒頭の config 読み込みで取得済みの値を使用する。）

Parse the section's fields and display:

```
🧩 工程11（最新仕様書作成）分割実行中:
  完了済みステップ: {完了済みステップ}
  未処理ステップ: {未処理ステップ一覧}（算出式は `xddp-11-specs/SKILL.md` Step DONE で定義したものと同一。「全体ステップ一覧（UC・OV・MOD、IS_MULTI の場合のみ CROSS も含む）から完了済みステップを除いたもの」を本セクションでも同じ式で再計算する）
  {未処理リポジトリ がある場合} 未処理リポジトリ: {未処理リポジトリ}
  {未処理モジュール がある場合} 未処理モジュール: {repo}: {未処理モジュール（spec_dir の一覧）}
  {未処理UR がある場合} 未処理UR: {未処理UR}
  ⚡ 継続コマンド: /xddp-11-specs {CR番号}
```
If the section does not exist, skip this display.

## 5. Per-repo progress tables
If `progress.md` contains "リポジトリ別" tables (added by xddp-04-specout, xddp-07-code, etc.),
display them under the overall step status:

```
📦 リポジトリ別進捗:
  工程4a（スペックアウト）: repo-a ✅  repo-b 🔄  cross ⏳
  工程7（コーディング）:   repo-a ✅  repo-b ⏳  cross/検証 ⏳
```

cross 行の状態が `⏭️` で始まる場合（cross を作らないと判断した CR）は、`cross ⏭️` と表示する。

If no per-repo tables exist (single-repo or steps not yet run), skip this section.

## 6. Artifact checklist
For each step in the already-read progress.md 工程進捗テーブル, read the 成果物 column
(一部の規則は STEP_NUM (`#` 列)・状態列も参照する。詳細は各規則本文を参照)
(evaluate in the following order; apply the first matching rule —同ファイル「## 7. DOCS_DIR
昇格状態確認」の If/Else if 形式と評価順序の書き方を揃える):
If Column is a Markdown link `[...]( ... )`:
  → ✅
Else if STEP_NUM (`#` 列) が `10b` かつ 状態列が `✅ 完了` かつ 成果物列が `-` または空:
  → ➖（固有成果物なし）
  （10b＝不具合修正は固有の成果物ファイルを持たない工程であり、修正結果はソースコードと TRS Section 3
  に記録される。成果物列は恒久的に `-` のままとなるのが正しい仕様であり、これは他工程の `⬜`（未着手・
  未生成）が意味する「未完了」とは異なる。同じ `-` でも 状態=✅完了 の場合に限りこの判定を適用し、
  10b が 未着手/進行中/差し戻し 等の場合は次の既定ルールに委ねることで通常の ⬜ 判定を保つ）
Else if Column is `-` or empty:
  → ⬜
Else (e.g. a bare path string such as `ANA-CR-2026-001.md`):
  → ⬜
  （成果物列の正しい形式は Markdown リンクであり、生パス文字列は本プラン適用前に書き込まれた
  旧形式の値である。リンクとして解決できないため ⬜ とする。値の形式規約は
  `~/.claude/skills/xddp-common/SKILL.md`「## Progress Update」の `ARTIFACT_LINK` を参照）

Display the step number, 工程名, and ✅/⬜/➖ for each step.
{if any step displays ➖:}
補足として1行を追記: `（➖ = 固有の成果物ファイルを持たない工程が完了。⬜ の「未完了」とは意味が異なる）`
(No individual file existence checks required.)

## 7. DOCS_DIR 昇格状態確認

For each CR displayed, check `{CR_PATH}/progress.md` for a "## CR クローズ" section.
Let `STATUS_LINE` = "## CR クローズ" セクション内の `**ステータス：**` で始まる行（他の3行「クローズ日」
「改善バックログ追加」「知見ログ追加」は対象としない）。
If `STATUS_LINE` exists and contains "完了・クローズ済み"（先頭の ✅/⚠️ は問わない）:
  If `STATUS_LINE` also contains "⚠️":
    Display: `📦 DOCS昇格: ⚠️ クローズ済み（{クローズ日}・一部リポジトリ昇格未完了）`
  Else:
    Display: `📦 DOCS昇格: ✅ クローズ済み（{クローズ日}）`
Else if step 11 (最新仕様書作成) is ✅ 完了 but クローズ未実施:
  Display: `📦 DOCS昇格: ⬜ 未実施（/xddp-close {CR} で昇格）`
Else:
  Skip this display (工程11 未完了のため昇格対象外).

## 8. CR間修正ファイル衝突チェック

（表示CRが2件以上の場合のみ実行。単一CRの場合はスキップ）

`FILE_CR_MAP` = {}  (key: ファイルパス → value: list of CR番号)

For each displayed `{cr}` in the set of CRs:
  Let `TM_FILE` = `{WORKSPACE_ROOT}/{XDDP_DIR}/{cr}/03_change-requirements/TM-{cr}.md`.
  If `TM_FILE` exists:
    Read Section 1 (SP→実装ファイル対応表). Extract 変更ファイル列 (skip `-` rows).
    For each ファイルパス: append `{cr}` to `FILE_CR_MAP[ファイルパス]`.
  Else:
    For each `{repo}` in `REPOS_KEYS`:
      Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Discover CHD Files" with:
        CR_PATH: {WORKSPACE_ROOT}/{XDDP_DIR}/{cr}, REPO_NAME: {repo}, CR: {cr}
      → let `CHD_CONTENT_FILES`.
      For each ファイル in `CHD_CONTENT_FILES`:
        Read ファイル, Section 2 (変更対象ファイル一覧). Extract ファイルパス列.
        For each ファイルパス: append `{cr}` to `FILE_CR_MAP[ファイルパス]`.

`CONFLICTS` = { path: crs for path, crs in FILE_CR_MAP if len(crs) >= 2 }

Display:
> 📊 CR間修正ファイル衝突チェック
{if CONFLICTS is non-empty:}
> ⚠️ 以下のファイルが複数のCRで修正されています（マージ競合リスクあり）:
> | ファイルパス | 修正CR一覧 |
> |------------|----------|
> {for each path, crs in CONFLICTS: | {path} | {crs カンマ区切り} |}
{else:}
> ✅ 修正ファイルの重複なし（調査した{len(FILE_CR_MAP)}ファイル）

