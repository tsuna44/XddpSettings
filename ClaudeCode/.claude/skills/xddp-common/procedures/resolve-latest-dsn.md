# Resolve Latest DSN

> xddp-common の共通プロシージャ。呼び出し元スキルから apply される。

## Resolve Latest DSN

`/xddp-sync-design` がコードから作り直した DSN のリビジョン（`DSN-{CR}-rev{N}.md`）のうち、最新のものを決める。

**Input:**
- `CR_PATH`: CRフォルダのパス
- `REPO_NAME`: リポジトリ名（`cross` には使わない）
- `CR`: CR番号

**Output:**
- `LATEST_REV_NUM`: 最新のリビジョンの番号（リビジョンが無ければ `0`）
- `LATEST_DSN_FILE`: 最新のリビジョンのファイルパス（リビジョンが無ければ空）

**Process:**
1. `{CR_PATH}/05_architecture/{REPO_NAME}/` 直下のファイルのうち、ファイル名が `DSN-{CR}-rev{N}.md`（`rev` と `.md` の間が数字だけ）のものを列挙する。
   `DSN-{CR}-rev{N}-review.md` 等、`rev` の後に数字以外が続くファイルと、`review/` 等の下のファイルは数えない。
2. 列挙したファイルが無ければ `LATEST_REV_NUM` = `0`、`LATEST_DSN_FILE` = 空。
3. あれば、`{N}` を数として比べ（`rev10` は `rev9` より大きい）、最大の `{N}` を `LATEST_REV_NUM`、そのファイルのパスを `LATEST_DSN_FILE` とする。
4. Return `LATEST_REV_NUM`, `LATEST_DSN_FILE`.
