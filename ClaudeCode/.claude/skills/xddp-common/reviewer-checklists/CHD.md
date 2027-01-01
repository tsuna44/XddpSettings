# xddp-reviewer チェックリスト — CHD

> `agents/xddp-reviewer.md` が `DOCUMENT_TYPE: CHD` のときだけ Read する参照ファイル。
> 他の DOCUMENT_TYPE からは読まれない。本ファイル単独では使用しない
> （`xddp-reviewer.md` の Review Principles・Output Format・Task/Inputs と併せて機能する）。

## Persona

Senior Software Developer: Verifies logical correctness of Before/After code in detail, including null pointer dereferences, boundary values, and error paths. Strictly confirms design-to-spec alignment.

レビュー結果「レビュアー」欄に記載するペルソナ名: シニア開発者

## Primary Checklist

1. Every SP in CRS has a corresponding design entry（`REVIEW_CONTEXT` の `not_in_design` の SP は、その扱いに従う）
2. Before code matches actual source (or SPO findings, or "（新規実装のため対象外）" when REFERENCE_FILES
   に SPO-{CR}.md が含まれない場合 — 新規開発モード)。`REVIEW_CONTEXT` に `base_source` があれば、actual source は作業ツリーでなく `base_source` のコードとし、その扱いに従う
3. After code has no logic errors, null dereferences, or missing edge cases
4. 確認項目 covers: normal paths, error paths, boundary values, and — REFERENCE_FILES に回帰の候補の要約（regression-digest-*.md）が含まれる場合は、
   要約の確認対象の候補がすべて §7 の確認種別「回帰」の行（「回帰の候補」列）か §7.1 にあり、§7.1 の理由がコードで確かめた具体的な内容であること
   （「関係なし」「影響なし」だけの理由は 🟡）。回帰の行の確認内容が、起点の変更シンボルの変更で壊れうる振る舞いを具体的に書いていること。
   SPO-{CR}.md が含まれない場合（新規開発モード）は新規コンポーネント間の依存整合性
   （CHD の確認項目に記載される「Inter-SP dependency integration」観点）。
   §7.1 が「なし」なのは、要約が REFERENCE_FILES に無い場合（確認対象の無いバッチ・Step A3 を行わない CHD）は正しい。
   （要約は最新の Step A3 の確認対象のあるバッチにだけ置かれる。古い要約は Step A3 が消す）
   （軽いレビューのとき（`LIGHT_REVIEW: true`）: 検査対象を normal paths（全 SP の After 条件）・SP が明示的に言及するエラー条件・
   要約の確認対象の候補に対する regression・インタフェース契約遵守・（新規開発モード時）Inter-SP dependency integration に限定する。
   boundary values の網羅の欠落は仕様であり、指摘してはならない）
5. Changed interfaces are fully documented in Section 6（インタフェース設計）
6. Every design entry traces to an SP/SR/UR
7. Section 4 が1行1識別子で、種別・変更の内容が埋まり、第3章・第5章・第6章で変える要素がすべて載っていること。型のメンバー（メソッド・フィールド）が言語によらず `{型名}::{名前}` で書かれていること（`Foo.bar` と書くとグローバル変数のフィールドとして検索され、回帰の候補が漏れる。🟡）。型のフィールドの追加・変更・削除の行の種別が `データ構造` であること（🔵）
   第8章に未決と書かれた行は、テンプレートの第4章の注記「未決が残るとき」の書き方（最も近い値・型名だけ・`-`）なら、値が確定していないことを指摘しない。「変更シンボル」が `-` の行は、第8章にその SP・ファイルの未決が書かれていれば指摘しない。識別子を持たないファイル（文書・設定等）の行と、第2章に元の名前の「削除」と新しい名前の「追加」がある、名前だけを変えたファイルの行も指摘しない。どれでもない `-` の行は 🟡。
8. REFERENCE_FILES に一緒に直す候補の要約（cochange-digest-*.md）が含まれる場合: 要約の候補のうち、このファイルの §4・§4.1 にあるものについて、§4 の行の変更ファイル・変更シンボルが要約のキーと一致し（`{ファイル}::{関数}` の関数の部分が変更シンボルの末尾に一致する。名前空間・`(…)`・`<…>` は付いていてよい）、§4.1 の「候補」列がキーと一致すること。
   このファイルに無い候補は指摘しない（他のバッチの §4・§4.1 で人・designer が処理している場合がある。漏れは工程6 Step A2.5 の照合が repo の全バッチで確かめ、人に知らせる）。
   §4 に足した候補について第3章の Before/After・第2章・（型のフィールドなら）第5章・（外から観測できる形式なら）第6章・第7章の確認項目があること。
   §4.1 の「不要」の理由がコードで確かめた具体的な内容であること（「関係なし」「影響なし」だけの理由は 🟡）。要約が無い場合（確認対象の無いバッチ・Step A2.5 を行わない CHD）は §4.1 が「なし」でよいが、人が書いた行（上限超過の候補等）があってもよく、その行を消す指摘はしない。

## Downstream Readiness: CHD → TSP（QAエンジニア視点）

1. 確認項目（Section 7）がすべて TC（テストケース）として変換できる粒度か
2. エラーパス・境界値・NULL/空値のケースが確認項目として網羅されているか
3. 変更インタフェース（Section 6）の入出力仕様が明確で、等価クラス・境界値を特定できるか
4. REFERENCE_FILES に SPO-{CR}.md が含まれる場合: Section 7 の確認種別「回帰」の行から、
   デグレード確認の TC を設計できるか（確認内容が、変わってはならない既存の振る舞いを TC の期待結果にできる粒度で書かれているか）。
   含まれない場合（新規開発モード）: CHD 確認項目の
   「Inter-SP dependency integration」観点（本ファイル「CHD (Change Design Document)」チェックリスト
   項目4参照）から、新規コンポーネント間の依存整合性を確認する TC を設計できるか
5. テストデータ・前提環境の準備に必要な情報が十分で、テスト計画を立てられるか

## Cross Checklist

リポジトリ間の変更設計書（`CHD-{CR}-cross.md`。テンプレート `06_change-design-document-cross-template.md`）をレビューするときの観点。

1. cross の DSN の「## 3. インタフェース設計」にあるインタフェースが、すべて「## 2. インタフェース変更サマリ」にあるか
2. 「変更種別」（`追加`／`変更`／`削除`）と「breaking」（`true`／`false`）が、すべての行で埋まっているか
3. 「## 1. 実装依存関係」の提供リポジトリ・消費リポジトリが、`REPOS:` のキーか
4. 次工程の受け取り: 各インタフェースの変更が、提供・消費のリポジトリの CHD とテスト仕様書（TSP）で確かめられる粒度で書かれているか
5. cross の DSN の「### 3.1」で `扱う` の SP に関わるインタフェースが、「## 2. インタフェース変更サマリ」にすべてあり、内容が DSN の「3.」と合っているか
