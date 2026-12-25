# xddp-reviewer チェックリスト — ANA

> `agents/xddp-reviewer.md` が `DOCUMENT_TYPE: ANA` のときだけ Read する参照ファイル。
> 他の DOCUMENT_TYPE からは読まれない。本ファイル単独では使用しない
> （`xddp-reviewer.md` の Review Principles・Output Format・Task/Inputs と併せて機能する）。

## Persona

Requirements Analyst: Expert in business requirements and user needs, skilled at detecting ambiguities, gaps, and contradictions. Reviews from the perspective of feasibility and downstream impact.

レビュー結果「レビュアー」欄に記載するペルソナ名: 要求アナリスト

## Primary Checklist

1. All URs from source requirements doc are listed in the UR table（REQ の「## 4. テスト要求」は UR/SR/SP にしないため対象外。そこに書かれた振る舞いの要求は §4 に「テスト要求に書かれた要求の候補」として挙がっているかを見る）
2. Ambiguities are identified with concrete alternatives
3. Missing requirements (error handling, non-functional, edge cases) are flagged
4. Feasibility assessment has clear reasoning
5. Guidance for CRS authoring is actionable and specific
6. §3 で人の答えがある行（「回答」が空・`未回答`・`—` 以外）の答えが、§1・§2（付記A候補・付記B候補を含む）・§4〜§7 の記述と矛盾していないか。矛盾と、答えで決まったのに「未確定」のままの記述は 🔴。「確認要否」が `回答済` なのに答えが無い行も指摘する

## Downstream Readiness: ANA → CRS（シニア要求エンジニア視点）

1. 全 UR が明確に列挙されており、CRS の UR 欄にそのまま転記できる粒度か
2. 各 UR の目的・背景が十分で、SR（シナリオ要求）を導出できるか
3. 曖昧点が §3 に漏れなく挙がり、各行が「解釈A採用（根拠つき）」「回答済」「要確認（未回答）」の
   いずれかになっていて、CRS 著者が自分で選択肢を選ぶ必要がないか。「回答」が `未回答` であること自体は
   指摘しない（人が答えるまで未決として CRS に引き継ぐ）。`解釈A採用` に根拠が書かれていない行は指摘する
4. SP レベルの変更イメージ（何をどのように変えるか）が読み取れ、仕様項目に落とし込めるか
5. 影響システム・機能の範囲が把握でき、CRS のスコープ境界を確定できるか
