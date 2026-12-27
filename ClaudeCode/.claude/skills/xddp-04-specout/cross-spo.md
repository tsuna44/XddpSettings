# xddp-04-specout cross SPO の作成

> `xddp-04-specout/SKILL.md`「## Step A-cross」が読む手順。他のスキルから参照しない。
> - 「Step …」は `SKILL.md` の手順を指す。
> - 「この節」は「## Cross SPO Synthesis」を指す。「この節を終える」は、`SKILL.md`「## Step A-cross」に戻り、単位 `cross-spo` の記録を行うことを指す。
> - 「上記」「下の」は、このファイルの中を指す。

## Cross SPO Synthesis

After all per-repo Document phases are complete, synthesise `{CR_PATH}/04_specout/cross/SPO-{CR}-cross.md`:

Read all `{CR_PATH}/04_specout/{repo}/SPO-{CR}.md` files. Identify:
- Symbols, types, or functions from repo-A that are imported or called by repo-B
- Interface calls from one repo to another (function calls, RPC/HTTP, bus/IPC messages, etc.)
- Shared data structures, event schemas, or message payloads
- Shared persistent stores (DB tables, files, flash/EEPROM regions, etc.) read or written by multiple repos
- Shared constants, enum values, or macro definitions referenced across repos

Write `{CR_PATH}/04_specout/cross/SPO-{CR}-cross.md` using `~/.claude/skills/xddp-04-specout/templates/04_specout-cross-repo-template.md`:
- Section 1: 概要 (対象リポジトリと各リポジトリの SPO への参照の表)
- Section 2: 構造図 (Mermaid C4/component diagram)
- Section 3: シーケンス図 (if `EFFECTIVE_SEQUENCE_LEVELS` includes `repository`)
- Section 4: 共有インタフェース一覧 (インタフェース名 / 提供リポジトリ / 消費リポジトリ / 型・プロトコル / バージョン / breaking変更有無 — 検出なしの場合は「なし」)
- Section 5: リポジトリ間共有定数・列挙値 (識別子 / 値 / 定義リポジトリ / 参照リポジトリ / 用途 — 検出なしの場合は「なし」)
- Section 6: リポジトリ間共有データ型関連図 (OOP言語: Mermaid classDiagram / 手続き型: テキスト表形式 — 共有データ型が検出された場合のみ。検出なしの場合は省略)
- Section 7: データアクセスマトリクス（CRUD/Read-Write/Set-Clear 等） (`EFFECTIVE_DIAGRAM_LEVEL` = `full` の場合のみ、または同一リソースへの並列書き込み・共有バッファアクセスが検出された場合)
- Section 8: データモデル（ER図・データ構造定義）(`EFFECTIVE_DIAGRAM_LEVEL` = `full` の場合のみ、またはデータ構造変更がある場合。Mermaid `erDiagram` または `classDiagram`)
- Section 9: データフロー図（DFD）(リポジトリ間データフローが識別された場合のみ。識別されなかった場合は「対象外（理由：リポジトリ間データフローなし）」と記載)
- Section 10: 追加提案図 (タイミング図：リアルタイム・組み込み系プロジェクトでは★必須。その他は任意)
- Section 11: 変更要求仕様書への反映事項（リポジトリ間の調査結果から CRS に反映すべき事項。無ければ「なし」）

Section 2〜10 には、母体のコードに今あるものだけを書く（表・図・説明の文とも）。CRS が追加する項目・値・型・インタフェースは、
「追加予定」等の注記を付けても書かず、Section 11 に書く。CRS が変更・削除するものは、今の内容を書く。
例外は Section 4 の「breaking変更有無」列だけで、今あるインタフェースについて、この CR の変更が互換性を壊すかを書く。

Write の前に既存の `SPO-{CR}-cross.md` を確認し、「## 追加探索の実施記録（自動追記・Step A-cross-propagate）」
節があれば、その節（見出しから末尾まで）を改変せずに新しいファイルの末尾（Section 12 より後）へ引き継ぐ
（Step A-cross-propagate の監査記録であり、再実行で消してはならない）。

今あるコードに依存が無くても、CRS（各 repo の SPO §7 を含む）が、あるリポジトリの提供するものを別のリポジトリが使うインタフェース・
共有データ・共有定数を追加する場合は、「依存が見つからなかった場合」に当てはめず、cross/ SPO を作る。
Section 4 等の該当する欄は「なし」とし、追加するものを Section 11 に書く。

リポジトリ間の依存が見つからなかった場合は、cross/ SPO を作らず、次を行ってこの節を終える
（下の cross-propagation-targets.json の書き出しと、末尾の `✅ 完了` への更新は行わない）:
1. `{CR_PATH}/04_specout/cross/work/cross-propagation-targets.json` が残っていれば削除する（古い識別結果を後続ステップに読ませない）。
2. 前回の実行で作った `{CR_PATH}/04_specout/cross/SPO-{CR}-cross.md` が残っている場合は、「今回の判定ではリポジトリ間の依存を検出しませんでした。
   前回の cross SPO を外しますか（`cross/work/` に退避します）、このまま使いますか」と人に尋ね、**回答を待つ**（答えは `cross-spo` の `begin --notes-stdin` で残し、`SAVED_NOTES` に答えがあれば尋ね直さない）。
   工程5 以降の cross 成果物（`05_architecture/cross/`・`06_design/cross/`・`08_code-review/VERIFY-{CR}-cross.md`・`09_test-spec/cross/`・`10_test-results/cross/`）が
   あれば一覧を添え、「外す場合も、これらは自動では外しません。残すと工程6〜10 と `/xddp-close` は cross ありとして進み、工程11 は cross の仕様書を更新しません」と伝える:
   - 外す: `{CR_PATH}/04_specout/cross/work/removed-{YYYYMMDDHHMMSS}/` へ、cross SPO と `cross/review/04_specout-cross-review.md`（あれば）を
     移動して、手順 3 へ進む（削除しない。cross SPO の末尾の伝播の監査記録も退避先に残る）。
   - このまま使う: 人が cross を必要と判断したものとして扱う。`HAS_CROSS` = true のまま、
     Update progress table: `| cross | — | ✅ 完了 | {TODAY} |` を行い、この節を終える（手順 3 は行わない）。
3. set `HAS_CROSS = false`。Update progress table: `| cross | — | ⏭️ 作成なし（リポジトリ間の依存を検出せず） | {TODAY} |`
Otherwise（cross/ SPO を実際に作成した場合）、`SPECOUT_CROSS_PROPAGATE = true` かつ上記
Section 4「共有インタフェース一覧」で1件以上識別した場合に限り、その識別項目を
`{CR_PATH}/04_specout/cross/work/cross-propagation-targets.json` へ以下のスキーマの JSON 配列として
書き出す（Section 4 の Markdown 表と同一の意味判定結果を機械可読な形でも保持するだけであり、
新たな判定は行わない）:
```json
[
  {"symbol": "{シンボル名}", "providing_repo": "{提供リポジトリ}", "consuming_repo": "{消費リポジトリ}"}
]
```
1つのインタフェースが複数の消費リポジトリを持つ場合（Section 4 の「消費リポジトリ」列がカンマ区切り等で
複数記載される場合）は、`(symbol, providing_repo, consuming_repo)` の組ごとに配列要素を分ける
（1消費リポジトリ＝1要素）。以下のいずれの場合も、このファイルは書き出さない（存在させない）:
- `SPECOUT_CROSS_PROPAGATE = false` の場合
- cross/ SPO 自体がスキップされた場合（`HAS_CROSS = false`）
- Section 4 が「なし」（共有インタフェースが1件も識別されなかった）場合

上記いずれかに該当し、前回までの実行で書き出された `{CR_PATH}/04_specout/cross/work/cross-propagation-targets.json` が残っている場合は
削除する（古い識別結果が後続ステップに読まれないようにするため）。
後続の「## Step A-cross-propagate」は本ファイルの不在をスキップ条件として扱う。

Update progress table: `| cross | — | ✅ 完了 | {TODAY} |`
