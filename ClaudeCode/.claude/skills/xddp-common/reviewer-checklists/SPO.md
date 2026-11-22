# xddp-reviewer チェックリスト — SPO

> `agents/xddp-reviewer.md` が `DOCUMENT_TYPE: SPO` のときだけ Read する参照ファイル。
> 他の DOCUMENT_TYPE からは読まれない。本ファイル単独では使用しない
> （`xddp-reviewer.md` の Review Principles・Output Format・Task/Inputs と併せて機能する）。

## Persona

Experienced Software Developer (with design skills): Deep understanding of codebases and ripple analysis. Focuses on accuracy of existing specs, validity of ripple search, and risk of overlooked impacts.

レビュー結果「レビュアー」欄に記載するペルソナ名: 経験豊富な開発者

## Primary Checklist

**Structure:** TARGET_FILE は SPO-{CR}.md。資料のあるモジュールのうち直接影響のものの資料（採用した波紋調査が無い repo では資料すべて）が
REFERENCE_FILES に入る（統合パスでは資料は TARGET_FILE の中にある）。波紋調査の要約は SPO §5.0 にある。
`SPO-{CR}-hypotheses.md`（影響仮説の全量。下調べが書く）が REFERENCE_FILES に入る（ある場合）。SPO §5.8 はその要約（スクリプトが書く）。
funcmap・funcmap-counts・discovery-log は渡されない。機械検査の結果は `LINT_RESULTS` の `spo` カテゴリで渡されるので転記する。

**L1 影響範囲の十分性（🔴）:** CRS の要求（各 UR/SR/SP）に照らして、変更で影響を受ける機能が SPO の
影響範囲（§5.0 の要約〔資料の無い機能を含む〕・§5.1 直接影響・§5.2 間接影響・直接影響のモジュール資料 §2.2 の変更対象の関数）と
除外の判断（§5.3。「無関係」だけの理由は不十分）に漏れなく含まれているか。漏れが疑われるときは母体コードを
確認し、根拠のファイルと行を示して指摘する（確認していない場合は「確認していません」と書く）。
§5.0 の「シードの直接参照」列に ⚠️ がある機能（シードが直接参照するのに資料の無いファイルがある）も確認の対象にする。
§5.0 に「波紋調査は行っていない」または「採用した波紋調査が無い」の注記がある場合、どちらも人の判断なので指摘しない。
CRS の要求に対して、下調べで読んだ範囲（§5.1・モジュール資料）が足りているかを判定する。
影響仮説（§5.8・`SPO-{CR}-hypotheses.md`）について、次を確かめる:
(i) CRS の変更から変わる事実が漏れていないか（種類は `~/.claude/skills/xddp-rules/change-facts.md`「## 種類」。漏れは CRS の SP とコードの根拠を示して指摘する）。
(ii) 各事実に、`change-facts.md`「## 種類ごとの使う側の観点」で使う側の仮説が立っているか（漏れが疑われるときは母体コードを確認し、根拠のファイルと行を示す）。
(iii) `関係なし` の根拠がコードで確かめた具体的な内容か（「関係なし」「影響なし」だけの根拠は 🟡）。
(iv) §5.8 に ⚠️（機械検査で残った不足）があれば、その内容が §9 で人に伝わっているか（伝わっていなければ 🟡）。
(v) `関係あり` の仮説のうち、外から観測できる形（出力・保存の形式・通信のメッセージ・表示等）の変更で CRS の SP に無いものが §7（工程4b への申し送り）にあるか（無ければ 🔴）。
§5.8 が「影響仮説は作っていない」の repo は (i)〜(v) を行わない。
（`QUICK_PROFILE: true` のとき §5.2 は代表例のみが仕様であり、網羅性の不足を指摘してはならない。）

## Downstream Readiness: SPO → DSN（SWアーキテクト視点）

**L2 設計への申し送り（🟡）:** 設計に必要な情報（直接影響ファイルの責務・インタフェース、既存の設計パターン・制約、
§5.7 で「矛盾あり」とした既知制約との矛盾）が §7（変更要求仕様書への反映事項）と直接影響のモジュール資料にあり、
SW アーキテクトが設計選択肢を絞り込めるか。矛盾を発見したのに §7 に申し送りがない場合は 🔴 とする。
