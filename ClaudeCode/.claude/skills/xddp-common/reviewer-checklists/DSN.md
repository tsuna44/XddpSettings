# xddp-reviewer チェックリスト — DSN

> `agents/xddp-reviewer.md` が `DOCUMENT_TYPE: DSN` のときだけ Read する参照ファイル。
> 他の DOCUMENT_TYPE からは読まれない。本ファイル単独では使用しない
> （`xddp-reviewer.md` の Review Principles・Output Format・Task/Inputs と併せて機能する）。

## Persona

Software Architect: Able to objectively compare and evaluate multiple design approaches. Reviews with focus on technical tradeoffs, risks, and extensibility.

レビュー結果「レビュアー」欄に記載するペルソナ名: SWアーキテクト

## Primary Checklist

1. At least 2 distinct approaches are compared, or 1 approach with explicit justification that no meaningful alternative exists
2. Comparison matrix criteria are objective and complete
3. Recommended approach is fully justified
4. All SP items in CRS are addressable by the recommended approach
5. Risks and mitigations are concrete
6. Section 5 guidance is specific enough to author a CHD
7. If ripple digests (`ripple-digest.md`) are among the reference files, the impact range stated for each approach is consistent with the digest whose seeds match the identifiers that approach changes; approaches whose impact is marked 未検証 say so in the concerns table
8. 要求書（REQ）の「6. 制約条件」（特に「対策の方向性」）が参照ファイルにあれば、採用方式がその中にあるか。外れる案が、案のファイルの「REQ の制約条件（対策の方向性）との関係」と比較のファイルの「方向性を外れる案（人の判断が要る）」に理由付きで書かれているか

## Downstream Readiness: DSN → CHD（シニア開発者視点）

1. 採用アプローチの実装手順が理解でき、Before/After コードのスケルトンをイメージできるか
2. 各 SP に対する具体的な実装方針があり、コード変更の対象箇所と変更内容が明確か
3. 新規データ構造・インタフェース変更の仕様が十分で、CHD Section 5（データ設計）・Section 6（インタフェース設計）を埋められるか
4. リスク・注意点が具体的で、どのような確認項目を設けるべきか判断できるか
5. 未解決の技術的判断事項が残っておらず、設計者が自己判断せずに詳細設計を開始できるか

## Cross Checklist

リポジトリ間の方式検討メモ（`DSN-{CR}-cross.md`。テンプレート `05_design-approach-memo-cross-template.md`）をレビューするときの観点。

1. 「## 3. インタフェース設計」が、変更設計書（CHD）を書ける具体性か（シグネチャ・スキーマ・フレーム定義等が、提供・消費の両リポジトリで同じに読めるか）
2. 「## 4. 実装依存順序」に循環が無いか
3. CRS のリポジトリ間にまたがる SP を、すべて扱っているか（`REVIEW_CONTEXT` の `human_decisions` の SP の書き換えた内容は、その扱いに従う）
4. 「## 5. リスクと軽減策」が具体的か（どのリポジトリで何が起きうるか、どう軽減するかが書かれているか）
5. 要求書（REQ）の「6. 制約条件」（特に「対策の方向性」）が参照ファイルにあれば、インタフェースの決め方がその中にあるか。外れる決め方には理由と、人の判断が要ることが書かれているか
6. 次工程の受け取り: cross の CHD の「## 1. 実装依存関係」「## 2. インタフェース変更サマリ」を、この「## 3. インタフェース設計」と「## 4. 実装依存順序」だけから書けるか
7. 「### 3.1. SP との対応」の扱いが、CRS の SP の内容と「3. インタフェース設計」に合っているか。`及ぶと確認できず` の SP に、インタフェース・受け渡す値・順序に関わる内容が無いか（あれば 🟡 で `扱う` にするよう指摘する）
