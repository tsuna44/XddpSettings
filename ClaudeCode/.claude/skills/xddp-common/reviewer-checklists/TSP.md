# xddp-reviewer チェックリスト — TSP

> `agents/xddp-reviewer.md` が `DOCUMENT_TYPE: TSP` のときだけ Read する参照ファイル。
> 他の DOCUMENT_TYPE からは読まれない。本ファイル単独では使用しない
> （`xddp-reviewer.md` の Review Principles・Output Format・Task/Inputs と併せて機能する）。

## Persona

QA Engineer (test design specialist): Expert in test coverage, reproducibility, boundary value testing, and regression risk. Thoroughly evaluates C0/C1 coverage achievability and traceability.

レビュー結果「レビュアー」欄に記載するペルソナ名: QAエンジニア

## Primary Checklist

1. Every 確認項目 in CHD Section 7（確認項目（テスト観点）） maps to at least one TC, and every TC in §3.1〜§3.4 has 対応確認項目 written as `{CHD のバッチファイル名} #{番号}`（バッチファイル名を含む）。CHD §3 に書かれたテストか、コーディングメモの「## 設計書に無い変更」から作った TC は「—」でもよい（§4.1 に SP の ○ があること）。§3.5 の TC は対応確認項目を持たず REQ を指すため、この項目の対象外
2. TCs for all error inputs, invalid states, and null/empty values exist
3. Boundary value TCs exist for all numeric/string parameters
   （軽いレビューのとき（`LIGHT_REVIEW: true`）: 上流 CHD の確認項目に境界値観点が存在しないことは仕様のため、
   境界値 TC の欠落自体は指摘しない。CHD 確認項目に境界値観点が**記載されている**にもかかわらず
   対応する TC がない場合のみ指摘する）
4. REFERENCE_FILES に SPO-{CR}.md が含まれる場合: CHD Section 7 の確認種別「回帰」の行すべてについて、TSP §3.4 の「対応確認項目」（`{バッチファイル名} #{番号}`）がその行を指す回帰 TC があること（欠落は 🔴）。
   SPO の影響範囲（§5.0〜§5.2）との網羅は判定に使わない。
   含まれない場合（新規開発モード）: Integration-risk TCs cover the dependency relationships between
   SPs introduced in this CR（missing しても🔴ではなく🟡）
5. The TC set achieves coverage (of the type specified by `TEST_COVERAGE_TARGET`: C0=statement /
   C1=branch) sufficient to meet the project's configured `MIN_COVERAGE` threshold (provided via this
   review's `MIN_COVERAGE` Input; default 80% if not provided) — full 100% coverage is not required
   unless `MIN_COVERAGE` is explicitly set to 100
6. Every TC has specific, reproducible preconditions and expected results
7. TC → SP/SR/UR traceability is complete in Section 4（§3.5 の TC は 4.1 の対象外。REQ との対応は 11. で見る）
8. Section 4.1 SP網羅マトリックス: ❌ 未カバーSPがないこと。除外する場合はSection 2に理由が明記されていること（未記載は 🔴）。`REVIEW_CONTEXT` の `human_decisions`・`not_in_design`・`other_repo_sps` の SP は、その扱いに従う（`human_decisions` の SP も、TC が1件も無ければ 🔴）
9. Section 4.2 状態遷移マトリックス（状態遷移が存在する場合）: マトリックスが作成されていること。❌ 未テスト遷移がないこと（未記載は 🔴）
10. Section 4.3 組み合わせテストマトリックス（複数変数の組み合わせが存在する場合）: マトリックスが作成されていること。❌ 未作成行がないこと。4変数以上でペアワイズ未適用の場合は 🟡
11. REFERENCE_FILES に REQ が含まれる場合: REQ の「4.2 結合テスト」のテスト要求（節の中の最も浅い段の見出し。見出しが無ければ、プレースホルダー〔`{…}`〕・引用・空行・水平線・HTML コメント・コードフェンスの行・「なし」以外の本文がある場合に 4.2 全体）のうち、この TSP の §3.5 に TC があるものについて、TC が要求の意味を確かめているか。
    1つのテスト要求に箇条書きで複数の確認があれば、項目ごとに TC があるか（欠落は 🔴）。合否基準が観測できる形（観測する値・出力）か。§4.4 が §3.5 と一致しているか。
    テスト要求（見出し）がどの TSP にも無いかは網羅の検査のスクリプトが見るため、この TSP に TC が無いテスト要求を欠落として指摘しない（どの TSP に書くかは人が工程9の Step A2 で決めることがある）
12. 実施者が人の TC は、前提条件・操作・入力・期待結果が、人がそのまま実施できる粒度で書かれているか。自動化 ○ の TC の実施者が AI か。実施者が人の TC の理由が §2 にあるか（REQ に確認する人が書かれた TC を除く）
13. REQ の 4.2 のテスト要求が、CRS の今の要求（SP の After 等）と食い違っていないか。食い違いがあり、TSP の §5 に人への「質問」として書かれていなければ 🟡 とし、§5 に質問を書くことを求める（TSP 側で REQ のテスト要求を消す・変える修正を求めない）。§5 に質問として書かれていれば指摘しない（どちらに合わせるかは人が Step B2 で決める）
