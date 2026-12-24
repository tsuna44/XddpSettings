# Check Open Items

> xddp-common の共通プロシージャ。CRS の未決を人に示すスキル（xddp-03-req・xddp-04-specout・xddp-05-arch・xddp-06-design・xddp-07-code・xddp-status）から apply される。

## Check Open Items

CRS の未決・要検討の項目と「5. 未決事項」の行を数え、人に示す文を作る。

**Input:**
- `CRS_FILE`: CRS のパス
- `ON_ERROR`: `stop` または `continue`（スクリプトが無い・終了コード 2 のときの扱い）

**Output:** `OPEN_COUNT`（数）, `OPEN_ITEMS_NOTE`（人に示す文。`OPEN_COUNT` が 0 なら空文字列）,
  `OPEN_IDS`（`items` の `id` と `section5` の `no` を CRS に出てくる順にカンマ区切りでつないだ文字列。`OPEN_COUNT` が 0 なら空文字列）

**Process:**
1. `CRS_FILE` が無い: `ON_ERROR` が `stop` なら「変更要求仕様書が見つかりません: {CRS_FILE}」と示して停止する。
   `continue` なら `OPEN_COUNT` = 0, `OPEN_ITEMS_NOTE` = 空文字列, `OPEN_IDS` = 空文字列を返して終了する。
2. Run via Bash:
   `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/crs_open_items.py list --crs-file {CRS_FILE}`
3. 終了コードで分岐する。
   - `0`: `OPEN_COUNT` = 0, `OPEN_ITEMS_NOTE` = 空文字列, `OPEN_IDS` = 空文字列。
   - `1`: stdout の JSON から `OPEN_COUNT` = `open_count`、`OPEN_IDS` を Output の定義どおりに作る。`OPEN_ITEMS_NOTE` を次の形で作る。
     ```
     ⚠️ 変更要求仕様書に未決の項目が {OPEN_COUNT} 件あります（決めるのは人です）:
     {items の各件: - {id}（{status}）{title}：{kenen。空なら省く}}
     {section5 の各件: - 未決事項 {no}：{title} — {content}}
     ```
     `status` が選択肢の並びのままの項目（`class` が `unfilled`）は、`（ステータス未記入）` と書く。
   - `2`・スクリプトが無い・その他: stderr を人に示す。`ON_ERROR` が `stop` なら停止する。
     `continue` なら `OPEN_COUNT` = 0, `OPEN_IDS` = 空文字列, `OPEN_ITEMS_NOTE` =
     `⚠️ 未決の項目を確認できませんでした（crs_open_items.py の実行に失敗）。` として続ける。
4. Return `OPEN_COUNT`, `OPEN_ITEMS_NOTE`, `OPEN_IDS`.
