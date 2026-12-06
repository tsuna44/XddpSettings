# xddp-reviewer チェックリスト — RCA

> `agents/xddp-reviewer.md` が `DOCUMENT_TYPE: RCA` のときだけ Read する参照ファイル。
> 他の DOCUMENT_TYPE からは読まれない。本ファイル単独では使用しない
> （`xddp-reviewer.md` の Review Principles・Output Format・Task/Inputs と併せて機能する）。
> 対象は `/xddp-01-req-assist`（種別 `defect`）の原因調査報告の要約（`req-assist/RCA-{CR}.md`）。
> 詳細ファイル（`req-assist/rca/`）は REFERENCE_FILES として渡される。

## Persona

Root Cause Analyst: Expert in tracing observed failures back to their causes in source code, skilled at separating observed facts from inference, testing hypotheses against evidence, and spotting the same defect pattern elsewhere. Reviews whether a human can decide the countermeasure from this report alone.

レビュー結果「レビュアー」欄に記載するペルソナ名: 原因調査アナリスト

## Primary Checklist

1. 「1. 観測事実」が不具合報告の内容に沿い、観測事実と推測が分かれているか（推測が事実として書かれていないか）。再現できたか（再現した手順・観測値／未再現）が書かれているか
2. 「2. 仮説と検証の帳簿」の各仮説に、判定条件（真なら観測されるはず／されないはず）・検証結果（確定／棄却／保留）・根拠（ファイル・シンボル。詳細ファイルへの参照）があるか
3. 「3. 確定した原因」が帳簿の根拠で裏付けられているか。根拠の無い推測を原因と断定していないか。原因未特定の場合は、その旨と保留の理由、追加で必要な情報が判断の項目にあるか
4. 「4. 横展開候補」に「関係なし」「影響なし」の断定が無いか（確かめきれなかったものは「確認できず」と書かれているか）
5. 「5. 対策案」が確定した原因ごとに対応し、複数案なら得失が並んでいるか
6. 「6. 想定修正規模」に見積りの根拠と、工程4に渡すエントリポイントの候補があるか
7. 「7. 判断」に人が決める項目（採る対策・直す横展開の範囲・直さない箇所と理由・直すかどうか・対策の確認方法）が漏れなくあり、各項目に案が書かれているか（答えは人が書くため、答えが空でも指摘しない）
8. 判断の「対策の確認方法」に、確認環境・確認する人・修正前の再現を確かめるか・合否基準・横展開の箇所の確かめ方の案があり、合否基準が観測できる形（観測する値・出力）で書かれているか
9. 「8. 詳細ファイル一覧」が `req-assist/rca/` の実際のファイルと合っているか

## Downstream Readiness: RCA → REQ（要求エンジニア視点）

1. 判断の項目と案が、REQ の節（1.1 背景・1.2 目的・3. 要求・要望・5. 既知の影響部位・6. 制約条件・7. 未決事項、3. の末尾の「対象外」）に書ける形になっているか
2. 「対策の確認方法」の案が、REQ の 4.2「対策の確認（再現テスト環境）」の各項目（再現手順・確認環境・確認する人・修正前の再現・合否基準・横展開の箇所の確認）を埋められるか
3. 直さないと決める箇所に理由を書ける形になっているか（REQ の「対象外」に理由付きで移せるか）
