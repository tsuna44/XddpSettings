# PLAN-20261206-defect-investigation-dialogue

作成日: 2026-12-06  
ステータス: 草案 / 承認待ち / 承認済み / **実装完了**

---

## 1. 背景・目的

### 1.1 このプランの位置づけ

`docs/defect-investigation-process-draft.md`（2026-12-06 版。以下「プロセス文書」）に書いた不具合調査の流れ・状態遷移・成果物を、
`/xddp-01-req-assist`（種別 `defect`。ADR-0042）で行えるようにする。プロセス文書は、このプランの承認と同時に「仕様の元にした版」として冒頭を改める（2.2）。

このプランは `PLAN-20261206-req-assist-outline-and-human-steer`（草案・AI レビュー4回）を**置き換える**。
草案は、2b を決まった問いで止める形、Bash を持つ試行の実施役、詳細フォルダ `rca/` を前提にしており、
プロセス文書（2b を通常のチャットと同じ会話で進める、母体の変更とコマンドは会話で人が了解したものをスキル自身が行う、
2d で対策の方向性を決める、不具合事例を蓄積する）と合わない。草案のレビューで決まったこと
（状態をファイルの中身から決める、一時的な変更の台帳と VCS の差分の照合、試行ファイルを消さない）は引き継ぐ。

### 1.2 今の実装とプロセス文書の差

| プロセス文書 | 今の実装（2026-12-06 確認。2026-12-11 のレビューで、コミット 1d0a94f の後の母体と照らし直した） |
|---|---|
| 2a 見立て → 2b 対話による調査 → 2c まとめ → 2d 対策の方向性の検討 → Step 3〜6 | Step 2 で調査エージェント（`MODE: create`）を1回起動するだけ。人とのやり取りは Step 4 の判断だけ（`xddp-01-req-assist/SKILL.md`「## Step 2: Investigate」「## Step 4: Human decision」） |
| 2b で観測を足す試行を往復する（ログの追加・ビルドは会話で人が了解したものを AI が行う） | 調査エージェントは Read・Grep・Glob・Write・Edit だけで、母体を変えずコマンドも実行しない（`xddp-req-assist-defect-agent.md` のフロントマター） |
| 記録を「今の理解」（RCA）と「経緯」（history）に分け、途中で止めて再実行で続ける | 再実行の選択肢は「調査から／判断から／下書きだけ」で、「調査から」は報告を上書きする（`SKILL.md`「## Step 0.5」） |
| 期待する動作の出どころ、今のコードの流れの図（確認済み／推測）、既存の知見・過去の不具合事例を使う | 期待する動作・流れの節が無い。既存の知見（specs・latest-specs・module-catalog・code-knowledge）を入力に持たない（調査エージェント「### Inputs (provided by the caller)」） |
| 工程1 で決めるのは対策の**方向性**（どこで何を正すか）。方式は工程5 | 判断 D-2「採る対策」で対策そのものを選ぶ（`rca-template.md`「## 7. 判断」）。ADR-0042 の Context も「対策を決めないと要求書に何を書くかが決まらない」 |
| 参照資料は `refs/`（サブフォルダも可）、詳細は `RCA-{CR}-*.md` | 参照資料は `req-assist/` 直下の入力・報告以外のファイル（サブフォルダは見ない）、詳細は `rca/`（`xddp_req_assist.py` の `_cr_context`）。DEF テンプレートも「大きなファイルは `req-assist/` に置く」と案内している（`defect-report-template.md`「## 7. 添付情報」） |
| 不具合事例を `{DOCS}/defect-cases/` に蓄積し、2a で引く | 仕組みが無い |

### 1.3 目的

1. プロセス文書 3. の流れ（2a〜2d・Step 3〜6・保留）と 4. の状態遷移を、スキル・エージェント・スクリプトで実現する
2. 5. の成果物（フォルダ構成・RCA・history・flow・試行ファイル）をテンプレートとスクリプトの決まりにする
3. 2d で決めた対策の方向性を REQ の「6. 制約条件」に書き、工程5 の方式検討に届くようにする（プロセス文書 3.6・10.）
4. 不具合事例の下書き・昇格・検索（プロセス文書 3.7）を作る

### 1.4 方針

プロセス文書の内容（1.〜8.）と、9. の前提をそのまま採る。蒸し返さない。特に次の点。

- 2b・2d は、スキル（メインのセッション）が人と自由に会話して進める。決まった問いで止める形にしない
- 母体の変更とコマンドの実行は、スキルが中身を示し、会話で人が了解したものだけ行う。Bash を持つエージェントは作らない
- 原因の「確定」と、すべての判断は人が行う。AI レビューは 2d の後の1回だけ
- 「今どの状態か」はファイルに書かず、ファイルの中身からスクリプトが毎回決める。判定に使う欄（§9 の確定の印 等）を決定的処理で書き換えるのはよい
- 片付けの責任は人。AI は人が頼んだときだけ片付ける

### 1.5 扱わないこと（プロセス文書 9. の「違うかもしれない点」のうち、このプランでは作らないもの）

| プロセス文書 9. | 扱わない理由 |
|---|---|
| #1 CR を作る前の切り分け・問い合わせ対応 | 工程1 の外 |
| #2 複数の報告・複数の原因のまとめ方 | 1つの CR は1つの不具合とする。決まりが要れば別プラン |
| #4 デバッガ等を AI が直接操作する | 人が操作して結果を会話で渡す。環境ごとの仕組みが要るため別プラン |
| #6 暫定修正をそのまま対策にする・緊急の暫定対処 | 暫定修正は観測のための一時的な変更として片付ける |
| #7 RCA を工程4・5 が読む | 工程2以降は REQ だけを読む（ADR-0042 D3）。方向性だけを 3.10 で工程5 に届ける |
| #9 開発モードを change に切り替えて続ける | 開発モードの切り替えは作らない。代わりに、仕様どおりとわかったときの選び方を D-1 に足す（3.3「仕様どおりとわかったとき」）。この CR で仕様を変えて直すときは、開発モードを `defect` のまま工程2以降へ進める（工程2以降は REQ だけを読み〔ADR-0042 D3〕、CRS は `defect` を `change` と同じ Before/After で書く〔`xddp-spec-writer-agent.md` の `DEVELOPMENT_MODE`〕ため）。別の CR にするときは、人の了解を得て、AI が引き継ぎファイルをスクリプトで作り、`/xddp-abort` と `/xddp-01-init` を入れ子で呼んで新しい CR を作る（3.3「引き継ぎ」。2026-12-11 ユーザー確認済み） |
| #11 調査の途中の AI レビュー | スキルの中に経路は作らない。`/xddp-review` に種別 `rca` を足し（3.3・3.14）、人が会話で頼んだら断らずにそれを案内する |
| 不具合事例の索引の上限・アーカイブ（プロセス文書 10.） | 索引はスクリプトが検索し、AI は索引の全部を読まない（3.12）。大きさが問題になってから決める |

### 1.6 プロセス文書 10.「まだ決めていないこと」の決め方

| 未決の点 | このプランでの決め方 | 節 |
|---|---|---|
| まとめをやり直したときの人の答えの引き継ぎ | 2c をやり直しても §9 の答えは消さない（`conclude` は答えのある行の「人の答え」「選択」を変えない）。確定の印だけ外す（スクリプト）。2d で、答えのある項目は答えを示して「このまま／答え直す」を尋ねる。2d を終えるまでは S5 にしない（history の区切り「まとめ」「方向性の検討の終わり」「調査の再開」「まとめのやり直し」「方向性の検討の再開」の前後で判定する。3.5・3.6）。変えた答えの前の原文は history に残っているので、別の表は作らない | 3.3・3.4・3.5・3.6・3.9 |
| Step 4 を「判断から」やり直したとき | 全項目の答えとレビューの指摘を一覧で示し、「すべて確定／検討に戻る（2d）／調査に戻る（2b）」を尋ねる。答えのある項目を1つずつ尋ね直さない | 3.9 |
| 2b の記録の細かさ | プロセス文書 3.4 のとおり（人の指示・知っていること・答え・了解は原文、AI の説明は要点） | 3.3 |
| 整理を持ちかける量の目安 | 最後の整理より後の history が **200 行**を超えたら持ちかける（スクリプトの定数。設定キーにはしない）。再実行のとき読む量の上限を、RCA §1〜§5 と合わせて1回の読み込みに収めるための値。根拠のある値ではなく、実測で変える（2026-12-06 ユーザー確認済み） | 3.5・3.6 |
| 方向性が工程5 に届くか | 届く仕組みは無い（2026-12-06 確認。下記）。REQ「6. 制約条件」の小見出し「対策の方向性」を必須にし、工程5 の方式検討（エージェントのすべての起動・cross の DSN・DSN のレビュー）に REQ の「6. 制約条件」を渡す。全開発モードに効くこと（3.10）を含めて 2026-12-06 ユーザー確認済み | 3.10 |
| 不具合事例の作り | テンプレート1つ、スクリプトのサブコマンド2つ、`xddp-close`・`/xddp-abort` の手順、予約名 `defect-cases`。`code-knowledge-boundary.md` の宛先ルーティング表には**足さない**（表は code-knowledge への書き込みの単一情報源で、不具合事例は code-knowledge ではないため）。置き場所は `{DOCS}` の配置の単一定義 `docs_layout.py` に定数で置く | 3.12 |
| レビューブリーフの除外の書き方 | 工程1 だけの決まりにする（`01_requirements/req-assist/refs/` と `trials/` の下のフォルダ）。他の工程に `refs/` の名前を持ち込まない | 3.11 |
| ADR-0042 との食い違い | ADR-0044 を足し、ADR-0042 の Context・Decision の「対策を決める」を「対策の方向性を決める。方式は工程5」と改めたことを ADR-0044 に書く。ADR-0042 の状態に「一部を ADR-0044 で改めた」を足す | 2.2 |
| 仕様どおりとわかったときの扱い（プロセス文書 3.6「今の動きを正とした場合も、不具合の修正としては『直さない』とし、仕様の変更は別に扱う」との食い違い） | D-1 を「直す／仕様を変えて直す／仕様を変える（別の CR で）／直さない」の4択にする。実務では、仕様どおりとわかっても、その動きを変えたいことが多いため。「仕様を変えて直す」は、ユーザーから見れば不具合なので同じ CR で続ける。「仕様を変える（別の CR で）」は、すぐには対応しないが後で対応しうるので CR を作っておく。引き継ぎは人の了解を得て AI が行う（引き継ぎファイルはスクリプト、中止と新しい CR の作成は `/xddp-abort`・`/xddp-01-init` の入れ子の呼び出し。入れ子が動くことは試して確かめた）（2026-12-11 ユーザー確認済み） | 3.2・3.3・3.6 |
| AI が片付けたときの確かめ方 | `changes` が、台帳で「片付け: 済」の行のファイルが、まだ作業ツリーの変更か調査の開始後のコミットに残っていれば（調査開始時に変更の無かったファイルに限る）`not_cleaned` に出す | 3.7 |

**方向性が工程5 に届かない根拠（2026-12-06 確認）:** 方式検討エージェントの入力は CRS・SPO・funcmap・modules と任意の rulebook・lessons で、REQ を読まない
（`xddp-architect-agent.md`「### Inputs (provided by the caller)」「### Optional Inputs」）。REQ の記述は、工程2 の分析で付記B候補になれば
CRS の「付記B. 前提条件・実装参考情報」に転記されうる（`xddp-analyst-agent.md` の付記B候補の手順、`xddp-spec-writer-agent.md` の「付記セクションの転記」）が、
そうなるかは LLM 次第で、決まりは無い。

---

## 2. 変更対象ファイル

段階（3.16）を「段」の列に書く。

### 2.1. デプロイ対象

| ファイル | 変更種別 | 段 | 概要 |
|---|---|---|---|
| `ClaudeCode/.claude/skills/xddp-01-req-assist/SKILL.md` | 修正 | 1・3 | Step 0.5 を `state` で決める。Step 2 を 2a〜2d と保留に分ける。Step 3〜6 を方向性と確定の印に合わせる。`description` を新しい流れにする。段階3で事例の手順 |
| `ClaudeCode/.claude/skills/xddp-01-req-assist/dialogue.md` | 追加 | 1 | 2b・2d の会話の進め方、記録の書き方、整理の手順、引き継ぎ（`handoff-note` と `xddp-abort`・`xddp-01-init` の入れ子の呼び出し）（3.3） |
| `ClaudeCode/.claude/skills/xddp-01-req-assist/kinds/defect.json` | 修正 | 1・3 | `report.detail_dir` を外し、`report` に flow・history・試行のテンプレートを足す。`req_required` に「6. 制約条件」の「対策の方向性」を足す。`description` を「対策の方向性を決めてから」に直す。`stop_decision` に D-1 の4択の値と引き継ぎの `handoff`（新しい CR の開発モード、引き継ぎファイルの名前と見出しの文言、中止の理由、写す節）を足す（3.2）。段階3で `case` を足す |
| `ClaudeCode/.claude/skills/xddp-01-req-assist/scripts/xddp_req_assist.py` | 修正 | 1・3 | `info` の出力キー、参照資料の集め方（`refs/`）、サブコマンド `state`・`trial-new`・`trials`・`baseline`・`changes`・`confirm`・`clear-confirm`（段階1）、`handoff-note`（段階1。3.3）、`case-search`・`case-params`・`case-promote`（段階3）、`req-section`（段階2）。入力の契約（3.4・3.9 の最終形）と `validate`（契約とエージェント定義の Inputs を両方向で照らす。3.4。任意のキー `case`。3.12）、`expand()` が新しいテンプレートのキーも絶対パスにする。設定は `xddp_config.py` で読む（3.2） |
| `ClaudeCode/.claude/skills/xddp-01-req-assist/scripts/tests/test_xddp_req_assist.py` | 修正 | 1〜3 | 上の追加分 |
| `ClaudeCode/.claude/skills/xddp-01-req-assist/templates/defect-report-template.md` | 修正 | 1 | 「## 7. 添付情報」の記入ガイドの置き場所を `req-assist/refs/`（サブフォルダ可）に直す（3.13 の Before/After） |
| `ClaudeCode/.claude/skills/xddp-01-req-assist/templates/rca-template.md` | 修正 | 1 | プロセス文書 5.3 の節の構成にする。「REQ への対応」の記入ガイドを 5.5 にし、D-1 が「仕様を変えて直す」のときの書き分けを足す。§9 の記入ガイドに D-1 の決まった値と使い分け（3.3・3.8） |
| `ClaudeCode/.claude/skills/xddp-01-req-assist/templates/rca-flow-template.md` | 追加 | 1 | `RCA-{CR}-flow.md` のひな形と、図の種類・範囲・調査だけの書き込みの決まり（3.8） |
| `ClaudeCode/.claude/skills/xddp-01-req-assist/templates/rca-history-template.md` | 追加 | 1 | `RCA-{CR}-history.md` のひな形（3.5） |
| `ClaudeCode/.claude/skills/xddp-01-req-assist/templates/trial-template.md` | 追加 | 1 | 試行ファイルのひな形（プロセス文書 5.4） |
| `ClaudeCode/.claude/skills/xddp-01-req-assist/templates/defect-case-template.md` | 追加 | 3 | 不具合事例 `DC-{CR}.md` のひな形 |
| `ClaudeCode/.claude/agents/xddp-req-assist-defect-agent.md` | 修正 | 1・3 | `MODE` を `outline`・`research`・`conclude`・`fix`（段階3で `case`）にする。既存の知見と事例の候補の入力を足す |
| `ClaudeCode/.claude/agents/xddp-req-draft-agent.md` | 修正 | 1 | 入力 `DETAIL_DIR` を `DETAIL_FILES`・`FLOW_FILE` に、`REFERENCE_DOCS` を `REFERENCE_DOCS_READABLE` にする（大きな資料は渡さない。3.9）。方向性を「6. 制約条件」に書く手順。報告のテンプレートの「REQ への対応」の記入ガイドに判断節の選択による書き分けがあれば従う、と書く（種別の値はエージェントに書かない。3.9） |
| `ClaudeCode/.claude/skills/xddp-common/reviewer-checklists/RCA.md` | 修正 | 1 | 新しい節の構成、方向性・確認方法の項目、人の判断が要る指摘の扱い（3.14） |
| `ClaudeCode/.claude/skills/xddp-common/scripts/xddp_vcs.py` | 修正 | 1 | サブコマンド `changed-files`（`--since`・`--ignore-path`）と `head`（`--is-ancestor-of-head`）と `other-ref-files`（`--since`・`--ignore-path`）（3.7） |
| `ClaudeCode/.claude/skills/xddp-common/scripts/tests/test_xddp_vcs.py` | 修正 | 1 | `changed-files`・`head`・`other-ref-files` のテスト |
| `ClaudeCode/.claude/skills/xddp-common/scripts/xddp_review_brief.py` | 修正 | 1 | `req-assist/refs/`・`req-assist/trials/` の下のフォルダを対象から外す（3.11） |
| `ClaudeCode/.claude/skills/xddp-common/scripts/tests/test_xddp_review_brief.py` | 修正 | 1 | 上と、`req-assist/work/` が外れることのテスト |
| `ClaudeCode/.claude/skills/xddp-01-init/SKILL.md` | 修正 | 1 | 種別のある開発モードで `req-assist/refs/` を作り、参照の要求書ファイルを `refs/` に置く。同じ前提の注記・Step 6 の報告の文言も直す（3.13） |
| `ClaudeCode/.claude/skills/xddp-01-init/templates/xddp.config.md` | 修正 | 1・3 | `defect` の説明を「対策の方向性を決めてから」に直す。CR 名の禁止リストに `/xddp-review` の `rca` を足す（段階1）。`REPOS:` のキーに使えない名前に `defect-cases` を足す（段階3） |
| `ClaudeCode/.claude/skills/xddp-review/SKILL.md` | 修正 | 1・2 | 種別 `rca` を足す（3.3。`NEXT_DOCUMENT_TYPE` は `state` で決める。3.14）。段階2で `arch` の行（cross・「## 1e」のリビジョンを含む）の参照に REQ を足す（3.10） |
| `ClaudeCode/.claude/skills/xddp-sync-design/SKILL.md` | 修正 | 2 | DSN のレビューの参照に REQ を足す（3.10） |
| `ClaudeCode/.claude/skills/xddp-common/SKILL.md` | 修正 | 1 | 「## CR Resolution」の「命名上の注意」に `xddp-review` の `rca` を足す |
| `ClaudeCode/.claude/skills/xddp-abort/SKILL.md` | 修正 | 1・3 | Step 2 の冒頭に一時的な変更の一覧（段階1）。不具合事例の確認と昇格（段階3） |
| `ClaudeCode/.claude/skills/xddp-05-arch/SKILL.md` | 修正 | 2 | `ARCH_TEMPLATE_PATHS`・`ARCH_CALL_SHARED`・`ARCH_RULES` の定義を `Let DETAIL_MODE` の前に移し、その前で `REQ_CONSTRAINTS` を作って `ARCH_CALL_SHARED` に足す。Step A-cross でも読む。DSN のレビューの参照に足す（3.10） |
| `ClaudeCode/.claude/agents/xddp-architect-agent.md` | 修正 | 2 | 任意の入力 `REQ_CONSTRAINTS` と、その扱い |
| `ClaudeCode/.claude/skills/xddp-05-arch/templates/05_design-approach-memo-approach-template.md` | 修正 | 2 | 案ごとに「REQ の制約条件（対策の方向性）との関係」の欄を足す |
| `ClaudeCode/.claude/skills/xddp-05-arch/templates/05_design-approach-memo-comparison-template.md` | 修正 | 2 | 「## 4. 採用方式と理由」に小見出し「方向性を外れる案（人の判断が要る）」を足す |
| `ClaudeCode/.claude/skills/xddp-common/reviewer-checklists/DSN.md` | 修正 | 2 | Primary Checklist と Cross Checklist の両方に、REQ の制約条件（対策の方向性）の中に方式があるかの項目 |
| `ClaudeCode/.claude/skills/xddp-close/SKILL.md` | 修正 | 3 | 不具合事例を仕上げ、人の確認の後に昇格する手順（3.12） |
| `ClaudeCode/.claude/skills/xddp-common/scripts/docs_layout.py` | 修正 | 1・3 | module-catalog のパスの関数（例 `module_catalog_file(docs, area)`。3.2。段階1）。`{DOCS}/defect-cases/` の定数とパスの関数（3.12。段階3） |
| `ClaudeCode/.claude/skills/xddp-common/scripts/tests/test_docs_layout.py` | 修正 | 1・3 | 上の関数のテスト |

### 2.2. ドキュメント（デプロイしない）

| ファイル | 変更種別 | 段 | 概要 |
|---|---|---|---|
| `README.md` | 修正 | 1〜3 | `/xddp-01-req-assist` の行（流れ・成果物）、サブエージェント一覧の調査エージェント、決定的処理スクリプトの表（`xddp_req_assist.py`・`xddp_vcs.py`・`xddp_review_brief.py`）、成果物の表の `req-assist/`、`/xddp-abort`・`/xddp-close`・`/xddp-05-arch`・`/xddp-review`（種別 `rca`。`arch` の参照に REQ）・`/xddp-sync-design`（説明がレビューの参照に触れていれば、REQ が加わること）の行、ファイル構成の図の `{DOCS}/defect-cases/`。`/xddp-01-req-assist` の行に、D-1 で別の CR にするとき `/xddp-abort`・`/xddp-01-init` を入れ子で呼ぶこと |
| `CLAUDE.md` | 修正 | 1・3 | 「ステップ番号体系」の `xddp-01-req-assist`・`xddp-review` の行。「ファイルの置き場所」の最後の箇条書き（`xddp_review_brief.py` が外すのは `work/` だけ → 工程1 の `refs/`・試行のフォルダも外す）。段階3で「予約名と設定ファイル」に `defect-cases`、「ファイルの置き場所」の表の `kinds/{name}.json` の行（「キーはスクリプトの `TOP_KEYS` に合わせ」）に `OPTIONAL_TOP_KEYS` を足す（3.12） |
| `docs/adr/ADR-0044-defect-investigation-dialogue.md` | 追加 | 1・2 | 設計判断 D1〜D6（3. の各節の「設計判断」）。D3 に、引き継ぎでスキルから別のスキル（`xddp-abort`・`xddp-01-init`）を Skill ツールで入れ子に呼ぶこと（`ClaudeCode/.claude` で初めての形）と、試して確かめた結果・動かなかったときの戻し方を書く。段階2で工程5 への伝達を足す |
| `docs/adr/ADR-0045-defect-cases.md` | 追加 | 3 | 設計判断 D7 |
| `docs/adr/ADR-0042-cr-development-mode-and-req-assist.md` | 修正 | 1 | 状態に「一部を ADR-0044 で改めた」を足す |
| `docs/adr/README.md` | 修正 | 1・3 | 索引 |
| `docs/defect-investigation-process-draft.md` | 修正 | 1・3 | 冒頭の「位置づけ」を「このプランの元にした版（2026-12-06）。実装の仕様はプランと ADR-0044」に改め（段階3 で、不具合事例〔プロセス文書 3.7〕の設計判断の参照先として ADR-0045 を足す）、作り直しのプランの参照をこのプランに直す。5.1 の閉じていないコードフェンスを閉じる。10. に 1.6 への参照を足す。3.6 の「直さない」の箇条と 9. の #9 に、このプランで D-1 を4択にしたこと（1.6）への参照を足す |
| `plans/PLAN-20261206-req-assist-outline-and-human-steer.md` | 修正 | — | ステータスを「取り下げ（このプランで置き換え）」にする（承認のときに人が行う） |

---

## 3. 変更内容

### 3.1. 流れと SKILL の Step（設計判断 D1）

| 変更前（`SKILL.md`） | 変更後 | 誰が | 詳細ステップ（`## Progress Update`。🔄 進行中） |
|---|---|---|---|
| Step 0 種別の解決 | Step 0: `info`（キーは 3.2） | スクリプト | — |
| Step 0.5 どこから始めるか（SKILL が報告を読んで判断）。フェーズのベースラインを毎回取る | Step 0.5: `state`（3.6）の選択肢を示す。尋ねないとき（S0）はそのまま Step 1。フェーズのベースラインは、`START` が Step 1・2a のときか、`{CR_PATH}/.phase-baseline-1.json` が無いときだけ取る（調査が複数のセッションにまたがっても、Step 4 のレビューブリーフに調査の全体の差分が出るように） | スクリプト・人 | — |
| Step 1 入力の確認 | 変えない | スクリプト・人 | — |
| Step 2 調査（エージェント1回） | **2a 見立て**: `baseline`（3.7。毎回呼び、無いもの〔`work/baseline-changes.json`・history〕だけ作る）→（やり直しのとき）history に区切り `## 見立てのやり直し` を足す → `case-search`（段階3）→ 調査エージェント `MODE: outline` → `artifact_lint.py --files {REPORT_FILE}[,{FLOW_FILE}] --doc-type {DOCUMENT_TYPE}`（`FLOW_FILE` は在るときだけ渡す。Mermaid の指摘があれば示して `outline` に1回だけ直させる。lint が 0 以外で終わった・見つからないときは ⚠️ を示して続ける） | AI | `Step 2a: 見立て中` |
| （無し） | **2b 対話による調査**: 入る前に `clear-confirm` と、`untidied` なら整理。S4・S5・S6・SH から入るとき（「調査に戻る」「調査の続きから」）は history に区切り `## 調査の再開（{日時}）` を足す。SH から入るときは §6 を決まった文「（2c・2d で書く）」に戻し、保留の文の「再発したときに取りたい情報」を §5 の「次の一手」に移す。`dialogue.md`「## 2b」に従い会話する（3.3） | 人・スキル | `Step 2b: 調査中（会話）`／`Step 2b: 観測待ち（T-{n}）` |
| （無し） | **保留**: 人が「保留」と言ったら、整理 → §6 に「未特定（保留）」と再発したときに取りたい情報 → `changes` の一覧と片付けの案内 → （段階3）事例の作成と、人の確認の後の昇格 → 止まる | スキル | `Step 2b: 保留（再発の監視）` |
| （無し） | **2c まとめ**: 入る前に `clear-confirm`（2b・2d と同じ）→ S4・S5 から「まとめから」で入るときは history に区切り `## まとめのやり直し（{日時}）` を足す（3.5）→ 整理 → `state` の `confirmed_hypotheses` を確かめる（空なら 2b に戻り、続けるか保留かを尋ねる）→ `changes` の一覧（止めない）→ `info` を取り直す → 調査エージェント `MODE: conclude` → `state` を取り直し、`conclusion_ready`（3.6）が true なら history に区切り `## まとめ（{日時}）` を足して 2d へ。false なら区切りを足さず、⚠️ で欠け（§6・§7 の決まった文、§9 の欠けた行）を示して「まとめをやり直す／調査に戻る」を尋ねる | AI | `Step 2c: まとめ中` |
| （無し） | **2d 対策の方向性の検討**: 入る前に `clear-confirm` と、`untidied` なら整理。S5・S6 から入るとき（「検討の続きから」「検討に戻る」）は history に区切り `## 方向性の検討の再開（{日時}）` を足す。`dialogue.md`「## 2d」に従い会話する。5項目の答えがそろい（`decisions_answered`）、人がこの答えで検討を終えると言ったとき、history に区切り `## 方向性の検討の終わり（{日時}）` を足し、続けて Step 3 に進むか、ここで止めるかを尋ねる。D-1 で `stop_answer` を選んだら記録して `/xddp-abort` を案内して止める。`handoff_answer` を選んだら記録して、引き継ぎ（3.3「引き継ぎ」。人の了解を得て、新しい CR の番号とタイトル → `handoff-note` → 入れ子の `/xddp-abort` → 入れ子の `/xddp-01-init`）に進む | 人・スキル | `Step 2d: 対策の方向性の検討中` |
| Step 3 AI レビュー | 入る前に `untidied` なら整理し、`info` を取り直す。参照ファイルは 3.9 | レビュアー | `Step 3: AIレビュー中` |
| Step 4 判断（項目を1つずつ尋ねる） | **Step 4 確定**: 3.9 | 人 | `Step 4: 確定待ち` |
| Step 5 REQ の下書き | `info` を取り直す。下書きの中身は 3.9 | AI | `Step 5: 要求書下書き中` |
| Step 6 引き渡し | `changes` の一覧と progress.md 備考の ⚠️（3.7）、案内の中身の変更（3.9）、（段階3）事例の下書き `MODE: case`（3.12） | スキル・AI | `要求書下書き済み・要編集` |

- 「整理していない記録がある（`untidied`）ときに先に整理する」のは、2b・2c・2d・Step 3 に入る前の4か所にそろえる（2a は §1〜§5 を書き直すので整理しない。やり直す前の記録は区切り `## 見立てのやり直し` の前に残り、後の整理の対象にならない。3.5）。
- `clear-confirm` は、2b・2c・2d に入る経路のすべて（Step 0.5 の選択、Step 4 の「検討に戻る」「調査に戻る」、2b から 2c へ）で行う。確定の印が付いたまま答えや原因が変わり、レビューと確定を通らずに下書きへ進むことを防ぐ。
- `info` を取り直すのは、2b の会話で作った詳細ファイル・参照資料を後の Step に渡すため（Step 0 の一覧は作る前のもの）。
- 履歴（`xddp_progress.py history-add --step 1`）は、見立て・整理・保留・まとめ・方向性の検討の終わり・確定・下書きで残す。

**理由:** プロセス文書 3.1・3.2・4.1。会話はメインのセッションにしかできない（サブエージェントは人に質問できない）ため、2b・2d はスキル自身が行い、
まとめのように読む量が多く決まった形を書く作業だけをエージェントに任せる（D1）。

### 3.2. 成果物の置き場所と種別の定義（設計判断 D2）

**フォルダ構成:** プロセス文書 5.1 のとおり。詳細は `rca/` に分けず、`req-assist/` 直下に `RCA-{CR}-*.md` で置く。

**定義（`defect.json` の `report`）:**

| キー | 変更前 | 変更後 |
|---|---|---|
| `detail_dir` | `"rca"` | 外す（`REPORT_KEYS` からも外す） |
| `flow_template`・`history_template`・`trial_template` | （無し） | `templates/rca-flow-template.md`・`templates/rca-history-template.md`・`templates/trial-template.md`。`REPORT_KEYS` に足し（必須）、`validate` が実在を見る。`expand()` は `report` の `template` と `*_template` のすべてを絶対パスにする（今は `template` だけ） |

テンプレートのパスを定義に置くのは、スクリプトに種別ごとの名前を書かないため（ADR-0042「種別ごとに違う値は定義に置く」）。flow・history・試行を持つかを切り替えるキーは作らない（今の種別は defect だけで、port に要るかは port プランで決める）。

`req_required` に `{"section": "6. 制約条件", "heading": "対策の方向性"}` を足す（3.9・3.10）。
`stop_decision` を `{"item": "直すかどうか", "continue_answers": ["直す", "仕様を変えて直す"], "stop_answer": "直さない", "handoff_answer": "仕様を変える（別の CR で）", "handoff": {"development_mode": "change", "file": "{CR}-investigation.md", "source_label": "元の不具合調査", "abort_reason": "仕様の変更として別の CR で続けるため", "input_sections": ["1. 不具合の概要", "2. 現象", "4. 発生条件・発生環境"], "report_sections": ["1. 観測事実", "2. 期待する動作と今のコードの流れ", "6. 確定した原因", "7. 横展開候補"], "decision_rows": ["D-2"]}}` にする（3.3「仕様どおりとわかったとき」）。`handoff` は `handoff-note` と引き継ぎの流れが使う（`HANDOFF_KEYS`。`handoff_answer` と対で必須。`development_mode` は `VALID_DEVELOPMENT_MODES` のどれか、`file` は `FILE_RE` に合い `{CR}` を含む、`source_label`・`abort_reason` は空でない str、`input_sections`・`report_sections` は入力・報告のテンプレートに `## ` の見出しとしてあること、`decision_rows` は報告のテンプレートの §9 の `#` 列にあることを `validate` が見る）。`STOP_KEYS` に `continue_answers`（list。1つ以上の str）と `handoff_answer`（str）と `handoff`（dict）を足し（必須）、`validate` は `continue_answers` のすべての値と `stop_answer`・`handoff_answer` が互いに異なり、どれも報告のテンプレート（`report.template`）にコードスパン（`` `{値}` ``）として現れることを見る（定義とテンプレートのずれを拾うため。部分文字列の一致だと「直す」が「仕様を変えて直す」に含まれて検査をすり抜けるので、コードスパンで照らす。3.8）。スクリプトは値の文字列で分岐し、種別名では分岐しない。値をどう書くかは定義で決め、スクリプトとスキルは `STOP_DECISION` から受け取る。`description` を「不具合の原因を調べ、対策の方向性を決めてから要求書を下書きする」にする。

**ファイル名の決め方:** 報告のファイル名（`report.file`。defect は `RCA-{CR}.md`）の拡張子の前に `-{名前}` を付ける。種別名では分岐しない。

**`info` の出力キー:**

| キー | 値（defect） |
|---|---|
| `REFS_DIR` | `{req-assist}/refs` |
| `FLOW_FILE` | `{req-assist}/RCA-{CR}-flow.md` |
| `HISTORY_FILE` | `{req-assist}/RCA-{CR}-history.md` |
| `DETAIL_FILES` | `{req-assist}/RCA-{CR}-*.md` のうち flow・history 以外（仮説の詳細 `RCA-{CR}-hypothesis-H{n}.md`）の一覧。呼んだ時点のもの |
| `TRIALS_DIR` | `{req-assist}/trials` |
| `TRIAL_FILES` | `TRIALS_DIR` 直下の `RCA-{CR}-T{n}-*.md` の一覧（試行のフォルダの中は含めない） |
| `WORK_DIR` | `{req-assist}/work` |
| `FLOW_TEMPLATE_FILE` | 定義の値の絶対パス（history・試行のテンプレートは `baseline`・`trial-new` が定義から読んで写すので出さない。3.7） |
| `REFERENCE_DOCS` | `REFS_DIR` の下のすべてのファイル（サブフォルダを含む。隠しファイルを除く） |
| `REFERENCE_DOCS_READABLE` | `REFERENCE_DOCS` のうち、UTF-8 で読めて 2000 行以下かつ 20,000 文字以下のもの |
| `REFERENCE_DOCS_LARGE` | それ以外（大きいテキスト・バイナリ）。全文を読まず、手がかりで検索するか RCA §10 の該当箇所だけ読む |
| `TIDY_SUGGEST_LINES` | 200（3.5） |
| `KNOWLEDGE` | 下記 |
| `DETAIL_DIR` | **外す** |

- `req-assist/` 直下に、定義の `input.file`・`report.file`、`report.file` の拡張子の前に `-{名前}` を付けた形（上の「ファイル名の決め方」）、`case` があれば `case.file`（段階3）のどれにも当たらないファイルがあれば（スクリプトに種別ごとのファイル名を書かない）、`WARNINGS` に「`refs/` に置かないと調査に渡りません: {ファイル名}」と出す（取りこぼしを黙って起こさないため）。
- 2000 行・20,000 文字は、エージェントが1回の Read で全部を読める量を目安にした値（Read は行数だけでなくトークン数でも打ち切るため、文字数の上限も持つ）。テストで固定する。

**設定の読み方:** `info`・`changes` 等のサブコマンドは設定の値を引数で受けず（ワークスペースと CR は `--workspace-root`・`--cr-path` で受ける）、`XDDP_DIR`・`DOCS_DIR`・`REPOS`・`VCS_TYPE` は `xddp_config.py` の `find_config`・`parse_raw`・`build_bundle`（`## Load Config` が使うものと同じ）で読む。例外として、`handoff-note` が新しい CR のフォルダの有無を見るときは、`XDDP_DIR` を設定から読まず `--cr-path` の親フォルダを使う（3.3「引き継ぎ」2.）。
呼び出し元（SKILL・`/xddp-abort`）が値を渡す形にしないのは、呼び出し元ごとに渡し方がずれないようにするため。
`xddp.config.md` が見つからない・読めない・`REPOS` が空のときは止めない（ユーザーの方針「設定の誤りで止めない」）。`KNOWLEDGE` を空、`VCS_TYPE` を `auto` にし、repo を使う処理（`changes` の `unrecorded` 等・`baseline`）は repo の無いものとして空にして、`WARNINGS`（`changes` 等は `warnings`）に「設定を読めませんでした: {理由}。{影響する出力}は空です」を出し、終了コード 0 にする。種別の解決に要る開発モードは今の `resolve_dev_mode` のまま（CR の progress.md から読む）。

**`KNOWLEDGE`:** 工程4 の下調べに渡す値と同じ作り方にする（`xddp-04-specout/SKILL.md` の `MODULE_CATALOG_FILE[{repo}]`・`BASELINE_SPECS_DIR`・`CROSS_SPECS_DIR`・`LATEST_SPECS_DIR`）。
`REPOS` の repo ごとに1行 `{repo}: specs={DOCS}/{repo}/specs/ latest={XDDP_DIR}/latest-specs/{repo}/ catalog={DOCS}/{repo}/module-catalog.md knowledge={DOCS}/{repo}/knowledge/code-knowledge`、
リポジトリが2つ以上のときは `cross: specs={DOCS}/cross/specs/ latest={XDDP_DIR}/latest-specs/cross/` を足した文字列。無いパスは書かない。`{DOCS}` の下のパスは `docs_layout.py` の関数（`docs_specs_root`・`code_knowledge_dir` と、段階1で足す `module_catalog_file`）で、`latest=` は `latest_specs_root` で作る。

**理由:** 参照資料と調査の成果物が混ざらないようにし（プロセス文書 5.1）、ファイル名の形を工程4〜6 の成果物（`SPO-{CR}-hypotheses.md` 等）に合わせる。大きな参照資料を読む Step ごとに読み方を変えずに済むよう、スクリプトで分ける（D2）。

### 3.3. 2b・2d の会話（`dialogue.md`。設計判断 D3）

SKILL.md に会話の決まりを書かず、`xddp-01-req-assist/dialogue.md` に分ける（CLAUDE.md「スキル配下のファイル」の低頻度手順）。
SKILL は 2b・2d に入るときにこれを読む。会話が長くなって前の部分が要約されると、読んだ決まりも要約されるため、
history の冒頭（テンプレート。`baseline` が写して作る。3.5）に「会話を続ける前に `~/.claude/skills/xddp-01-req-assist/dialogue.md` を読み直す」を置き、
dialogue.md にも「整理のたびに読み直す」と書く。

**`## 2b` に書くこと**（プロセス文書 3.4 を手順にしたもの）:

1. 始め方: RCA §1〜§5 と、history の最後の整理より後（`state` の `history_tail_start_line` から）と、開いている試行だけを読み、状況を短く示す。
   観測待ちの試行（`waiting_trials`）があれば「T-{n} の結果は出ましたか」と尋ねる
2. 会話でしてよいこと: コードを読んで答える／図と仮説の帳簿を直す（`RCA-{CR}-flow.md` の決まりは `rca-flow-template.md` の記入ガイド）／
   観測の案を出す（どこにログを入れると何が見分けられるか、仮説ごとにどう見えるか）／広く読む調べものを調査エージェント `MODE: research` に任せる／
   人が頼めば不具合事例を引く（段階3。`case-search`）
3. 母体の変更とコマンド: 変えるファイル・箇所・内容、実行するコマンドを示し、人が了解してから行う。変更したらすぐ試行ファイルの「4. 母体への一時的な変更」に書く。
   AI が実施した手順（ログの追加・ビルド 等）は、終えたらすぐ「5. 結果」に1行書く（例:「ビルド成功」「ログ2か所を追加」。試行の状態の判定に使う。3.7）。
   試行ファイルは、観測のために母体を変える・人に再現操作を頼むときに `trial-new` で作る（目的の名前は AI が提案し、人は変えられる）
4. ログ: 人が会話に貼ったログは、その観測の試行のフォルダにファイルとして保存してから読む。どの試行にも属さないログ（例: 2b の初めに人が手元のログを渡す）は `refs/pasted-{YYYYMMDD-HHMM}.txt` に保存する（参照資料として以後の Step にも渡る）。置き場所を示されたら読む。大きいログは手がかりで検索して該当箇所だけ読む
5. 帳簿の値: AI が書けるのは「未検証」「根拠あり（人の確認待ち）」「棄却」「保留」「人の指示で除外」。人が「確定」と認めたら、その場で §4 の検証結果を「確定」にし、根拠の列に history の位置（`E-{n}`）を書く
   （整理を待たない。2c に進めるかの判定に使うため）。人が足した仮説・名指しした箇所は必ず確かめ、AI の判断で外さない（CLAUDE.md「人の依頼は LLM の関係判断で拒否しない」）
6. 記録: 区切り（人の指示・答え・了解があった／仮説か図が変わった／母体を変えた／ログを受け取った）ごとに history の末尾に1件書く（3.5 の形）。
   人の発言のうち指示・知っていること・答え・了解は原文のまま。確認のための短いやり取りは残さない
7. 整理: 3.5 の「整理するとき」に、3.5 の「整理ですること」を行う
8. 終え方: 「まとめて」→ 2c へ（2c が整理してから確定した仮説を確かめる）。「保留」→ 3.1 の保留。
   「今日はここまで」等 → 整理して止める（観測待ちの試行があれば詳細ステップを `Step 2b: 観測待ち（T-{n}）`）
9. 人が途中の AI レビューを頼んだら、断らずに `/xddp-review {CR} rca` で単体のレビューができることを案内する（このスキルの中からは呼ばない。1.5）

**`/xddp-review` の種別 `rca`:** `xddp-review/SKILL.md` の表に1行足す。

| DOCUMENT_TYPE | reviewer の DOCUMENT_TYPE | TARGET_FILE | REFERENCE_FILES | OUTPUT_FILE |
|---|---|---|---|---|
| `rca` | `RCA` | `xddp_req_assist.py info` の `REPORT_FILE`（種別の無い CR なら「この CR には調査報告がありません」と伝えて止まる） | 3.9 の Step 3 と同じ（`info` から作る） | `{CR_PATH}/01_requirements/req-assist/review/rca-review-manual.md`（Step 3 の `rca-review.md` を上書きしない） |

あわせて同じファイルの次を直す: フロントマターの `argument-hint` と「**Arguments:**」の DOCUMENT_TYPE の一覧に `rca`、「## 1a. Resolve NEXT_DOCUMENT_TYPE」に `RCA` の扱い（`xddp_req_assist.py state` の `state` が S5・S6・RQ のときだけ `REQ`、それ以外〔途中の報告。S4 は §8 と §9 の人の答えが 2d の前で空のため含めない〕と `state` を実行できないときは `NEXT_DOCUMENT_TYPE` を渡さない。途中の報告では次工程受け取り可否のレビューそのものを行わないため。3.14）、レビューの後の案内（`/xddp-revise {CR} {DOCUMENT_TYPE}` を示す箇所）で `rca` のときは「`/xddp-revise` は RCA を扱わない。指摘を直すには、`/xddp-01-req-assist {CR}` を再実行して会話で頼むか、報告を直接編集する」と案内する（`/xddp-revise` に `rca` は足さない。報告の §3・§4・§9 は人の発言と判断を含み、会話の外の修正役に任せないため）。途中の報告（§6〜§9 が決まった文）を見るときの扱いはチェックリストに書く（3.14）。`rca` は CR 番号の後に置く語になるので、`xddp-common/SKILL.md`「## CR Resolution」の「命名上の注意」と `xddp.config.md` テンプレートの CR 名の禁止リストに足す（CLAUDE.md「実装後の関連ドキュメント更新」）。

**`## 2d` に書くこと**（プロセス文書 3.6）:

1. D-2 期待する動作 → D-1 直すか → D-3 方向性 → D-4 横展開の範囲 → D-5 確認方法の順に話す（会話の中で戻ってよい）
2. D-1 は `STOP_DECISION` の決まった値（`continue_answers`・`handoff_answer`・`stop_answer`）を選択肢にし、`REPORT_TEMPLATE_FILE` の §9 の記入ガイドの使い分けを添えて尋ね、選んだ値を §9 の「選択」欄にそのまま（バッククォートを付けずに）書く。「人の答え」には、選んだときの人の発言の原文と `E-{n}` を必ず書く（選択肢を選んだだけなら、選んだ値を原文として書く）。理由・回避策は選んだ後に自由に聞いて「人の答え」に書き足す
3. §9 に答えのある項目（2c・2d のやり直し）は、答えを示して「このまま／答え直す」を尋ねる
4. 人の答えは §9 の「人の答え」に原文と history の位置（`E-{n}`）で書く。方向性の案と得失は §8 に書き、人が選んだ案を §8 の「選んだ案」に書く
   （案は2〜3。工程4 の前なので影響の見立ては浅い、と明記）
5. 方向性の案に、関数単位の変更内容・インタフェース・コードを書かない（工程5 で決める）
6. D-1 の「選択」が `stop_answer` なら、記録して整理し、`/xddp-abort {CR}` を案内して止める（AI レビューは行わない）。`handoff_answer` なら、記録して整理し、下の「引き継ぎ」に進む（AI レビューは行わない）
7. 5項目の答えがそろったら（`state` の `decisions_answered`）、この答えで検討を終えるかを尋ねる。終えるなら history に区切り `## 方向性の検討の終わり（{日時}）` を足し（S5 の判定に使う。3.6）、続けて Step 3 に進むか、ここで止めるか（次の再実行は S5 の「レビューから」）を尋ねる。答えがそろわないまま止めたときは区切りを足さない（再実行は S4 で、答えのある項目は「このまま／答え直す」で確かめる）

**仕様どおりとわかったとき**（1.6。2026-12-11 ユーザー確認済み）:

2b で「報告された動きは今の仕様どおり」という仮説を、他の仮説と同じく人が確定できる（出どころは仕様書・latest-specs・人の発言）。2c の `conclude` は §6 に「仕様どおり（不具合ではない）」と、その仕様の出どころを書く。2d の D-2 では、変えた後にどう振る舞ってほしいか（新しい仕様）を決める。D-1 の選択の使い分け（下の表）は、定義の値と同じ場所で照らせるよう `rca-template.md` の §9 の記入ガイドに書く（3.8）。`dialogue.md`「## 2d」には、上の 2.・6. のとおり `STOP_DECISION` のキーと `REPORT_TEMPLATE_FILE`（`info` が出す）の §9 の記入ガイドを参照する形でだけ書き、値を書かない（記入ガイドの blockquote は書かれた報告には残らないため、テンプレートの方を読む）。引き継ぎの手順（下）は種別の値を持たない流れなので、`dialogue.md`「## 2d」に書く（種別ごとの値は定義の `stop_decision.handoff` から受け取る）。

| D-1 の選択 | 場面 | その後 |
|---|---|---|
| 直す | 不具合（仕様と違う動き） | D-3〜D-5 → Step 3〜6 |
| 仕様を変えて直す | 仕様どおりだが、ユーザーから見れば不具合なので、この CR で直す | D-3〜D-5 → Step 3〜6。開発モードは `defect` のまま。REQ の書き方は 3.9 |
| 仕様を変える（別の CR で） | 仕様どおりで、すぐには対応しないが、後で対応しうるので CR を作っておく | D-3〜D-5 は尋ねない。記録して整理し、引き継ぎ（下）に進む |
| 直さない | 仕様どおりで、これ以上の作業は要らない（または不具合だが直さない） | 記録して整理し、`/xddp-abort {CR}` を案内して止める |

**引き継ぎ**（`handoff_answer` のとき。2026-12-11 ユーザー確認済み）:

人の了解を得て、AI が 1.〜5. を順に行う。人が「自分で行う」を選んだら、1.・2. だけ行い（スクリプトなので人の手間を減らす）、3.・4. のコマンドを埋めて示して止める。中止（3.）より前に、新しい CR を作れることを確かめる（中止の後に新しい CR を作れないと、元の CR だけが中止済みで残るため）。

1. **新しい CR の番号とタイトルを尋ねる**: 予約名でないことを `xddp-common/SKILL.md`「## CR Resolution」の「命名上の注意」で確かめる（予約名の一覧を持つスクリプトは無い）。タイトルに空白があっても、4. で二重引用符で囲んで1つの引数として渡す。
2. **引き継ぎファイルを作る**: `xddp_req_assist.py handoff-note --workspace-root W --cr-path C --new-cr {新しい CR}` が `{req-assist}/work/{handoff.file}`（defect は `{CR}-investigation.md`）を作る（`req-assist/` 直下に置くと、`info` の「`refs/` に置かないと調査に渡りません」の警告に当たるため `work/` に置く。3.2）。写す範囲・ファイル名・見出しの文言は定義の `stop_decision.handoff`（3.2）で決まり、スクリプトは節を見出しで取り出して写すだけにする（決定的な処理。LLM に写させない。スクリプトに種別ごとの文言を書かない）。
   - `{XDDP_DIR}/{新しい CR}/` が既にあれば、ファイルを作らずに `new_cr_exists: true` を返す。`{XDDP_DIR}` は設定から読まず `--cr-path` の親フォルダを使う（設定を読めず既定値で続けたときに、違うフォルダを見て「無い」と答えないため）。`exists` と両方 true のときも、スキルは `new_cr_exists` を先に扱って別の番号を尋ね直す（`/xddp-01-init` は既にある CR を再実行として扱い、`--mode` と3つ目の引数を使わないため）。
   - 冒頭に「{handoff.source_label}: `{XDDP_DIR}/{CR}/01_requirements/req-assist/{report.file}`」（ワークスペースからの相対パス）を書く
   - 出どころごとに `##` の見出しを置き、その下に写す節の見出しを1段下げて写す（入力と報告に同じ番号の `##` 見出しがあり、並べると紛れるため）: `## 入力（{input.file}）` の下に `input_sections` の節、`## 報告（{report.file}）` の下に `report_sections` の節、`## 判断` の下に §9 の表の `decision_rows` の行の「案」と「人の答え」。defect の値は「1. 不具合の概要」「2. 現象」「4. 発生条件・発生環境」、「1. 観測事実」「2. 期待する動作と今のコードの流れ」「6. 確定した原因」「7. 横展開候補」、「D-2」。「案」も写すのは、人が AI の案をそのまま選んだとき「人の答え」が「その案でよい」だけになるため
   - 写した本文の中の `E-{n}` には元の history の場所（`{XDDP_DIR}/{CR}/01_requirements/req-assist/{history のファイル名}`）を1度だけ添える。`RCA-{CR}-flow.md`・`RCA-{CR}-*.md`・`trials/…`・`refs/…` への相対の参照を、元の CR のワークスペースからの相対パスに書き換える（新しい CR では相対の参照が切れるため）
   - 写さないもの: §3〜§5（調査の経過）、§8、§9 の `decision_rows` 以外の行。工程2 は `01_requirements/` 直下の `.md` をすべて要求として読むため、調査の経過を写すと要求と紛れる
   - 出力は JSON `{"file": "…", "exists": bool, "new_cr_exists": bool, "missing": [...], "empty_rows": [...], "warnings": [...]}`、終了コード 0。節・行が無ければ `missing`、`decision_rows` の行の「人の答え」が空なら（「案」は 2c の `conclude` が必ず書くので見ない）`empty_rows` に挙げ、ファイルを作らない（`file` は作るはずのパス、`exists` は今の有無のまま）。`empty_rows` があればスキルは先に進まず、その項目を 2d と同じく尋ねて §9 に書き、`handoff-note` をやり直す。`missing` だけなら写せた分で作り、⚠️ で示して続ける。ファイルが既にあれば作らずに `exists: true` とし、スキルは「作り直す／今のファイルを使う」を人に尋ねる（作り直すときは `--force`）。種別の無い CR では終了コード 1。いくつかが同時に立つときは、`empty_rows` → `new_cr_exists` → `exists` の順に扱う（`empty_rows` があるうちは「今のファイルを使う」を出さない。§9 と合わない古いファイルで進めないため）
3. **この CR を中止する**: Skill ツールで `xddp-abort` を呼ぶ（args: `{CR}, {handoff.abort_reason}`）。中止の確認・気づきメモなど `/xddp-abort` が人に尋ねることは、そのまま人に尋ねる。`{XDDP_DIR}/{CR}/` は消えずに残る（`/xddp-abort` はフォルダを消さない）。人が中止をキャンセルしたら 4. に進まず、「検討に戻る（2d）／止める」を尋ねる。中止の後は、元の CR の progress.md に書かない（`/xddp-abort` が付けた 🛑 を上書きしない）
4. **新しい CR を作る**: Skill ツールで `xddp-01-init` を呼ぶ（args: `{新しい CR} "{タイトル}" {2. のファイルのワークスペースからの相対パス} --mode {handoff.development_mode}`）。`/xddp-01-init` の3つ目の引数（既存の要求メモ）の仕組みで、ファイルが新しい CR の `01_requirements/` に写り、REQ に `**参照:**` の行が入る（`xddp-01-init/SKILL.md` の引数の説明と Step 3.6）。`/xddp-01-init` が人に尋ねることは、そのまま人に尋ねる。人がやめた・失敗したときは、4. のコマンドを埋めて示して止める（元の CR は中止済みで、`/xddp-01-req-assist` を再実行しても中止済みの CR として止まるため、人はこのコマンドで新しい CR を作る）
5. 2つの CR の結果（元の CR は中止、新しい CR のフォルダと REQ）を報告し、新しい CR の REQ の「3. 要求・要望」に新しい仕様を書くよう案内して止める

入れ子の確かめ（2026-12-11。scratchpad の作業用ワークスペース、sonnet、`claude -p --resume` で4ターン）: `xddp-01-req-assist/SKILL.md` を読み込んだテスト用のスキルから、実物の `xddp-abort`・`xddp-01-init` を Skill ツールで呼んだ。`/xddp-abort` の中止の確認と気づきメモの質問で人の答えを受けた後も外側の手順に戻り、新しい CR の番号とタイトルを尋ね、`/xddp-01-init` が引き継ぎファイルを写して REQ に `**参照:**` を入れ、外側の残りの手順まで進んだ。対話の画面・実運用のモデル・本物の `xddp-01-req-assist` の手順の中での動きは、実装後の smoke で確かめる（5. の (e2)）。入れ子で動かなかったときは、3.・4. のコマンドを埋めて示す形に戻す。

**理由:** プロセス文書 3.4・3.6。会話の決まりは長く、毎回の起動で SKILL.md 全体に載せると読む量が増える。要約で失われても読み直せる位置に置く。
中止に進む判断だけは、今の実装と同じく選択肢で受けて文字列の完全一致で決める（答えの意味を判定しない）（D3）。

### 3.4. 調査エージェントの MODE（設計判断 D4）

| MODE | 起動する Step | 書く節・ファイル | 書かないもの |
|---|---|---|---|
| `outline` | 2a | RCA §1〜§5・§10、`RCA-{CR}-flow.md`（必要なとき）。§6〜§9 は決まった文「（2c・2d で書く）」（§8 はこの文のまま 2d まで残る） | history、試行ファイル |
| `research` | 2b（スキルが頼む） | 書かない。結論・根拠（ファイル・シンボル）・確認できなかった点を最後のメッセージで返す | すべてのファイル |
| `conclude` | 2c | RCA §6・§7・§9・§10・§11。§9 は D-1〜D-5 の行をすべて置き、「案」の列を書く（D-1: 影響度と回避策の有無、D-2: §2.1 の期待する動作と出どころ・あいまいな点、D-4: §7 の候補、D-5: DEF「5. 再現テスト環境」と試行の記録から。D-3 は「（2d で案を出す）」）。新しく作る行の「選択」「人の答え」「確定」の欄は空のままにする（「—」「（未回答）」等も書かない。D-2〜D-5 の「選択」だけは「—」）。答えのある行は「選択」「人の答え」を変えず、「案」だけ書き直す。§8 は変えない（2a の決まった文「（2c・2d で書く）」のまま、または 2d で書いた中身のまま） | §1〜§5（直前にスキルが整理している）、§3、§8、§9 の「選択」「人の答え」「確定」、history、試行ファイル |
| `fix` | Step 3 | レビューの指摘の箇所 | §3 の人の発言、§4 の人が決めた値（「確定」「人の指示で除外」）、§8 の「選んだ案」、§9 の「選択」「人の答え」「確定」、history、試行ファイル |
| `case` | 保留・Step 6・`/xddp-abort`・`xddp-close`（段階3） | `CASE_FILE`（3.12） | RCA |

- `fix` で、人が決めた値を変えないと直せない指摘は直さず、最後のメッセージに「人の判断が要る指摘」として番号と理由を書く。レビュアーはそれらを `➖ 対応不要`（理由「人の判断が要る。Step 4 で人に示す」）とし、ループを空回りさせない（3.14）。

**`outline` の手順:** プロセス文書 3.3 の (1)〜(6) をそのまま手順にする。

- 入力: DEF・`REFERENCE_DOCS_READABLE`（一覧と中身）・`REFERENCE_DOCS_LARGE`（手がかりで検索して該当箇所だけ。人が全部読むよう頼んだファイルは全部）・`KNOWLEDGE`・`TRIAL_FILES`（過去の試行）・`CARRIED_INSTRUCTIONS`（「見立てから」で人が引き継ぐとした §3 の指示。3.6）・`CASE_CANDIDATES`（段階3）・母体コード。読んだファイルと該当箇所だけ読んだファイルを §10 に書く
- `CARRIED_INSTRUCTIONS` は §3 に原文と元の `E-{n}` のまま書き、帳簿・仮説に反映する（AI の判断で外さない）
- 期待する動作は DEF・既存の仕様・人からだけ書き、出どころを付ける。無い・食い違うときは質問にする
- 出力点を特定できないときは流れを推測で書かず、§2 に「出力点を特定できず」と書いて質問にする
- 流れの各段に確認済み（根拠）／推測（推し量った元）を付け、仮説に出どころ（流れの分岐点・不具合の型・入力・人・過去の事例）を付ける。検証はしない
- 事例の候補（段階3）は、似ていると判断したものを仮説の出どころにし、似ていないと判断したものも理由と一緒に §4 の下に残す
- 図は `rca-flow-template.md` の記入ガイドに従う

**`conclude` の手順:** プロセス文書 3.2 の 2c。確定した原因と根拠、期待する動作（§2.1 の出どころつき）、横展開候補（確認済み／確認できず）、§9 の項目と案。対策案・修正規模は書かない。
今の手順にある「すべての仮説が棄却・保留なら原因未特定としてまとめる」は消す（原因を特定できないときは 2b の保留にする。プロセス文書 3.4）。

**入力の契約（`ASSIST_AGENT_KEYS`）:** 足すもの `HISTORY_FILE`・`FLOW_FILE`・`FLOW_TEMPLATE_FILE`・`DETAIL_FILES`・`TRIAL_FILES`・`REFERENCE_DOCS_READABLE`・`REFERENCE_DOCS_LARGE`・`KNOWLEDGE`・`RESEARCH_REQUEST`（research）・`CARRIED_INSTRUCTIONS`（outline。無ければ省く）。外すもの `DETAIL_DIR`・`REFERENCE_DOCS`（`READABLE`・`LARGE` に分けたため）。段階1の後の組は次のとおり（`validate` の正）。`validate` は、エージェント定義の「### Inputs (provided by the caller)」「### Optional Input…」の節のキーとこの組を両方向で照らす（契約のキーが定義に無い・定義に宣言され契約に無いキーのどちらも誤り。今は契約→定義の片方向だけで、外した `DETAIL_DIR` 等の説明が定義に残っても拾えないため）。
`MODE`・`CR_NUMBER`・`CR_PATH`・`INPUT_FILE`・`REFERENCE_DOCS_READABLE`・`REFERENCE_DOCS_LARGE`・`REPORT_FILE`・`TEMPLATE_FILE`・`FLOW_FILE`・`FLOW_TEMPLATE_FILE`・`HISTORY_FILE`・`DETAIL_FILES`・`TRIAL_FILES`・`KNOWLEDGE`・`REPO_PATHS`・`TODAY`・`RESEARCH_REQUEST`・`CARRIED_INSTRUCTIONS`・`REVIEW_FILE`・`FIX_STRATEGY`・`ADDITIONAL_FIXES`。

SKILL の `ASSIST_PARAMS`（毎回の起動で共通に渡すもの）は、`CR_NUMBER`・`CR_PATH`・`INPUT_FILE`・`REFERENCE_DOCS_READABLE`・`REFERENCE_DOCS_LARGE`・`REPORT_FILE`・`TEMPLATE_FILE`（= `REPORT_TEMPLATE_FILE`）・`FLOW_FILE`・`FLOW_TEMPLATE_FILE`・`HISTORY_FILE`・`DETAIL_FILES`・`TRIAL_FILES`・`KNOWLEDGE`・`REPO_PATHS`・`TODAY`。`MODE`・`RESEARCH_REQUEST`・`CARRIED_INSTRUCTIONS`・`REVIEW_FILE` は起動する箇所で足す。`ASSIST_PARAMS` は `info` を取り直すたびに作り直す（3.1）。

段階3で足すもの（`MODE: case`。呼び出し元の SKILL・`/xddp-abort`・`xddp-close` は、`xddp_req_assist.py case-params --workspace-root W --cr-path C --status {状態} --today {TODAY}` の出力の `agent` を `subagent_type` にして起動し、`params` をそのまま渡す。キー名・エージェント名を各スキルに書かない。`/xddp-abort`・`xddp-close` は SKILL の `ASSIST_PARAMS` を持たないため、`MODE: case` が要るものはすべて `params` に入れる）。
`params` のキー（`CASE_AGENT_KEYS`。`ASSIST_AGENT_KEYS` の部分集合）: `MODE`（値 `case`）・`CR_NUMBER`・`CR_PATH`・`INPUT_FILE`・`REPORT_FILE`・`FLOW_FILE`・`HISTORY_FILE`・`DETAIL_FILES`・`TRIAL_FILES`・`KNOWLEDGE`・`TODAY`・`CASE_CANDIDATES`・`CASE_FILE`・`CASE_TEMPLATE_FILE`・`CASE_STATUS`・`DSN_FILES`・`TRS_FILES`（`info` と同じ作り方。在るものだけ値を持ち、無いファイルは空）。段階3で足すキーの中身:

| キー | 中身 |
|---|---|
| `CASE_CANDIDATES` | `work/case-candidates.json`（outline） |
| `CASE_FILE`・`CASE_TEMPLATE_FILE` | `info` の値 |
| `CASE_STATUS` | `完了`／`未完・保留`／`未完・直さない`／`未完・別の CR で仕様変更`（`stop_action` が `handoff`）／空（Step 6 の下書き） |
| `DSN_FILES`・`TRS_FILES` | `{CR_PATH}/05_architecture/*/DSN-{CR}*.md`・`{CR_PATH}/10_test-results/**/TRS-{CR}-*.md` のうち在るもの（`完了` のときだけ） |
| `KNOWLEDGE` | 上と同じ（`constraints.md` を探す場所） |

段階3で `ASSIST_AGENT_KEYS` に `CASE_CANDIDATES`・`CASE_FILE`・`CASE_TEMPLATE_FILE`・`CASE_STATUS`・`DSN_FILES`・`TRS_FILES` を足し、`CASE_AGENT_KEYS` を定数にする。`validate` は `CASE_AGENT_KEYS` が `ASSIST_AGENT_KEYS` の部分集合であることを、`case-params` は出力の `params` のキーが `CASE_AGENT_KEYS` とちょうど同じであることを確かめる（呼び出し元ごとにキーがずれないため）。`agent` は定義の `agent`（`info` の `ASSIST_AGENT` と同じ値）。

**`tools:`** は変えない（Read・Grep・Glob・Write・Edit。コマンドを実行する手順が無いため Bash を足さない。CLAUDE.md「新規エージェント作成のルール」1.）。

**書き換える既存の記述:** フロントマター `description`、「### Inputs」の `MODE`・`DETAIL_DIR`・`REFERENCE_DOCS`、「### Optional Input for Fix Mode」の「7. 判断の『人の答え』」（→ 上の `fix` の「書かないもの」）、
「### Investigation Method (MODE=create)」（→ MODE ごとの節）、「### Output」の節番号（判断 9.、詳細ファイル一覧 10.、変更履歴 11.）。

**理由:** 調査エージェントは読む量の多い作業に絞り、会話と母体の変更はスキルが持つ。人が決めた値はエージェントが変えない（D4。プロセス文書 2.・8.）。

### 3.5. 記録の整理と history の形（設計判断 D5）

**history のテンプレート**（`rca-history-template.md`。`baseline` が写す）は、見出し `# 原因調査の経緯（RCA-{CR}）` と `>` の注記（読み直しの指示・書き方・下の例）だけにする。記録と区切りの例は `>` の行の中に置く（`state` は `>` で始まる行を記録・区切りとして数えない）。写した直後の history は、記録 0 件・`untidied: false`・`history_next_entry: 1` になる。

**history の形（記録と区切りの例）:**

```
# 原因調査の経緯（RCA-{CR}）

> 会話を続ける前に ~/.claude/skills/xddp-01-req-assist/dialogue.md を読み直す。
> 末尾に足すだけで、書き直さない。再実行では最後の「## 整理 #k」より後だけを読む。

### E-1（{YYYY-MM-DD HH:MM}・人）
> {人の発言の原文}

### E-2（{YYYY-MM-DD HH:MM}・AI）
- した: …
- わかった: …
- 参照: T-1、flow「S4」

## 整理 #1（{YYYY-MM-DD HH:MM}）
```

- history は `baseline`（3.7）がテンプレートを写して作る（`{CR}` を置き換える）。スキルは Edit で末尾に足すだけにし、Write で作り直さない。history が無い（2a の前、人が消した等）とき、`state` は記録 0 件・`untidied: false`・`history_next_entry: 1` とし、スキルは記録を書く前に `baseline` を呼んで作る。
- 記録の区分は `人`・`AI`・`試行` の3つ。見出しの形はスクリプトが読む（`state` の S3 の判定、整理より後の行数）。
- 番号 `E-{n}` は `state` の `history_next_entry` から始め、スキルが1ずつ足す。番号の重複・飛びは `state` の `warnings` に出す（止めない）。
- §3 の人の指示・§4 の確定・§9 の人の答えは、原文と `E-{n}` で history の位置を示す。
- `##` の区切りは次の表の7種類で、スキルが足す。スクリプトは、整理の区切りだけを形 `^## 整理 #\d+（` で見分け、他の6種類は見出しの `（` より前の文字列の完全一致で見分ける（`## まとめ` と `## まとめのやり直し` のように書き出しが同じものがあるため）。
- 整理の番号 `k` は `state` の `history_next_tidy`（最後の整理の番号 + 1。整理が無ければ 1）をスキルがそのまま使う。番号の重複・飛びは記録の番号と同じく `state` の `warnings` に出す（止めない）。

| 区切り | 足すとき | `state` での使い方 |
|---|---|---|
| `## 整理 #k（{日時}）` | 整理の終わり | `untidied`・`history_tail_start_line`・`history_lines_since_tidy` の起点 |
| `## 見立てのやり直し（{日時}）` | 「見立てから」で 2a を始めるとき | 整理と同じ起点にする。S2／S3 の判定（区分 `人` の記録）もこれより後だけで見る（やり直す前の記録は読まず、整理もしない） |
| `## まとめ（{日時}）` | 2c の終わり | S4・S5 の判定（3.6 の「2c を終えた」「2d を終えた」） |
| `## 方向性の検討の終わり（{日時}）` | 2d で5項目の答えがそろい、人がこの答えで検討を終えると言ったとき（Step 3 にすぐ進むかによらない。3.3「## 2d」7.） | 同上 |
| `## 調査の再開（{日時}）` | S4・S5・S6・SH から 2b に入るとき | 「2c を終えた」の判定（下の `## まとめ` がこれより後にあるか） |
| `## まとめのやり直し（{日時}）` | S4・S5 から「まとめから」で 2c に入るとき（S6・RQ に「まとめから」は無い。S6・RQ から 2c に戻るときは「調査に戻る」を通る） | 同上（2c の途中で止めた CR が、前の `## まとめ`・`## 方向性の検討の終わり` で S4・S5 に見えないようにする） |
| `## 方向性の検討の再開（{日時}）` | S5・S6 から 2d に入るとき | 「2d を終えた」の判定 |

**整理するとき・整理ですこと:** プロセス文書 3.5 の表のとおり。量の目安は `state` の `history_lines_since_tidy` が `TIDY_SUGGEST_LINES`（200）を超えたとき。
§3 から人の指示を外すときだけ、案と理由を示して人の了解を得る。

**理由:** 長い調査でも再実行で読む量が一定に収まり、要約やセッションの切れ目で失われない（D5。プロセス文書 3.4「文脈の維持」・3.5）。

### 3.6. 状態の判定（`state`。設計判断 D6）

`xddp_req_assist.py state --workspace-root W --cr-path C` が、RCA・history・試行・REQ を読んで JSON を出す。書き込まない。

**基本の状態**（上から順に最初に当てはまるもの。プロセス文書 4.1）。言葉の定義:

- 「§9 がそろう」: §9 の表に D-1〜D-5 の行がすべてある（1行でも欠ければそろわない。表が無い・空なら S5・S6 にならない）
- 欄が「空」: 前後の空白を除いて何も無い。欄に「印」がある: `✅` で始まる
- 「2c を終えた」: history の最後の `## 調査の再開` と最後の `## まとめのやり直し` のどちらよりも後に `## まとめ` がある（どちらも無ければ、`## まとめ` があること）
- 「2d を終えた」: 2c を終えていて、最後の `## まとめ` と最後の `## 方向性の検討の再開` のどちらよりも後に `## 方向性の検討の終わり` がある
- 2b・2c・2d の途中で止めた CR は、戻る前の状態（S4・S5・S6）に見えないようにする。2b に戻って止めれば S3、2c をやり直して止めれば S3（2c を終えていないので S4〜S6 にならず、2b までの区分 `人` の記録で S3 に当たる。「まとめから」で続けられる）、2d に戻って止めれば S4 になる

| 状態 | 条件（ファイルの中身） | 出す選択肢 |
|---|---|---|
| RQ 下書き済み | S6 の条件に加えて REQ がある | S6 と同じ |
| S6 確定済み | §9 がそろい、すべての行の「確定」欄に印があり、`decisions_answered` が true で、2d を終えた（確定の後に D-1 の選択が決まった値でない文字列に書き換えられた CR を S6 に見せないため。印が残ったまま 2b・2c・2d に戻って止めた CR を S6 に見せないため。`clear-confirm` と二重の守り） | 下書きから（Step 5）／確定をやり直す（Step 4）／検討に戻る（2d）／調査に戻る（2b）／中止 |
| S5 検討済み | §9 がそろい、すべての行の「人の答え」が空でなく、D-1 の「選択」が `continue_answers` のどれかで、2d を終えた（2c をやり直した直後は、答えが残っていても S4 にし、2d の「このまま／答え直す」を通す） | レビューから（Step 3）／検討の続きから（2d）／まとめから（2c）／調査に戻る（2b）／中止 |
| S4 まとめ済み | §6・§7 に決まった文「（2c・2d で書く）」が無く、§6 が「未特定（保留）」で始まらず、§9 がそろい、2c を終えた | 方向性の検討から（2d）／まとめから（2c）／調査に戻る（2b）／見立てから（2a）／中止 |
| SH 保留 | §6 が「未特定（保留）」で始まる | 調査の続きから（2b。DEF・`refs/` に足した情報を先に読む）／見立てから（2a）／中止 |
| S3 調査中 | history の最後の `## 見立てのやり直し` より後（無ければ全体）に、区分 `人` の記録が1件以上 | 調査の続きから（2b）／まとめから（2c。`confirmed_hypotheses` が空でないときだけ）／見立てから（2a）／中止 |
| S2 見立て済み | RCA がある | 調査から（2b）／見立てから（2a）／中止 |
| S1 報告なし | RCA が無く、REQ か試行ファイルがある | 見立てから（2a）／中止 |
| S0 何も無い | どれも無い | 尋ねない（`ask: false`）。Step 1 から |

- SH から 2b に入ると、スキルが §6 を決まった文に戻す（3.1）ので、その後は S3 として判定される（プロセス文書 4.1 の SH → S3）。
- 2c が §6・§7 を書いたが §9 がそろわない（`conclude` の失敗）ときは S3 になり、「まとめから」で直せる。

**重ねる条件:**

| 条件 | 出すもの |
|---|---|
| 観測待ちの試行がある（3.7） | `waiting_trials`。2b から始めるとき、まず結果を尋ねる |
| 最後の整理より後に記録がある | `untidied: true`。2b・2c・2d・Step 3 に入る前に整理する |
| `history_lines_since_tidy` > `TIDY_SUGGEST_LINES` | `tidy_suggested: true` |
| `changes`（3.7）に未片付け・台帳に無い変更がある | 件数。Step 0.5 で示す |
| D-1 の「選択」が `stop_answer` か `handoff_answer` と完全に一致 | `stop_decided: true`、`stop_action`（`stop`／`handoff`。当てはまらなければ null）。基本の状態によらず、選択肢を「検討に戻る（2d。直すかを決め直す）／中止（`stop` なら `/xddp-abort` を案内。`handoff` なら 3.3 の引き継ぎに 1. から進む。引き継ぎファイルが既にあれば `handoff-note` が `exists` を返すので、作り直すかを尋ねる）」だけにする（直さない・別の CR にするならレビューを行わないため。プロセス文書 3.6） |
| D-1 の「選択」が空でなく、前後の空白とバッククォートを除いた値が `STOP_DECISION` の決まった値（`continue_answers`・`stop_answer`・`handoff_answer`）のどれとも一致しない（D-1 の「選択」はどの判定でも、前後の空白とバッククォートを除いてから比べる） | `warnings` に「D-1 の選択が決まった値ではありません: {値}」。`decisions_answered` を false にする（人が選択欄を手で書き換えた場合。2d で選び直す） |

**その他の出力:** `confirmed_hypotheses`（§4 の検証結果が「確定」の ID）、`decisions_answered`、`conclusion_ready`、`carryable_instructions`、`history_tail_start_line`、`history_next_entry`、`history_next_tidy`、`history_lines_since_tidy`、`warnings`。

| 出力 | 型と条件 |
|---|---|
| `decisions_answered` | bool。§9 がそろい、すべての行の「人の答え」が空でなく、D-1 の「選択」が `continue_answers` のどれかと一致する（S5 の条件のうち「2d を終えた」を除いたもの。`stop_answer`・`handoff_answer` では D-3〜D-5 を尋ねないので true にしない） |
| `conclusion_ready` | bool。§6・§7 に決まった文「（2c・2d で書く）」が無く、§6 が「未特定（保留）」で始まらず、§9 がそろう（S4 の条件のうち「2c を終えた」を除いたもの）。2c の終わりの確かめに使う（3.1） |
| `carryable_instructions` | RCA §3 の人の指示の行の一覧（原文と `E-{n}`）。RCA が無ければ空 |

- 「見立てから」は Step 1 を通り、RCA・flow・詳細を上書きしてよいかを確かめる。このとき `carryable_instructions` が空でなければ一覧で示し、引き継ぐ指示を人に選んでもらう（すべて／選んだものだけ／引き継がない）。引き継ぐものは `CARRIED_INSTRUCTIONS` として `outline` に渡す（3.4）。選んだ結果は、2a の最初に区切り `## 見立てのやり直し` を足した直後に、区分 `AI` の記録として1件書く（「引き継ぐ指示を人が選んだ: …」と選んだ指示の原文と元の `E-{n}` を引用する）。区分を `人` にしないのは、2a を終えた直後の CR を S2（見立て済み）に保つため（区分 `人` だと S3・`untidied` になる）。history と試行ファイルは消さない（試行の番号は続ける）。
- 欄が空か・印があるかは上の定義で表の欄の文字を見る（意味は判定しない）。
- 種別の無い CR（開発モードに要求書作成支援が無い）では、`{"KIND": null, "state": null, "stop_decided": false, "stop_action": null, ...}` を出して終了コード 0（`/xddp-abort` が種別を確かめずに呼べるように）。

**理由:** 選択肢の決め方を単体テストの正にでき、途中で抜けても続きから始められる（D6。プロセス文書 4.1。草案のレビュー #1・#12 の結論を引き継ぐ）。

### 3.7. 試行と一時的な変更（設計判断 D6 の続き）

**試行ファイル**（`trial-template.md`）: プロセス文書 5.4 の節（メタデータ・1. 目的・2. 手順・3. 予想・4. 母体への一時的な変更・5. 結果・6. 取り込み）。
「4.」の列は `# / repo / ファイル / 箇所 / 内容 / 入れた人 / 人の了解（会話の日時・E-{n}） / 片付け（未／済）`。repo は `REPOS:` のキー、ファイルは repo のルートからの相対パスで1行1ファイル。
「5. 結果」の記入ガイドに「AI の手順も、終えたら結果を1行書く」を書く。

**`trial-new --purpose {name}`:** `{name}` が `^[a-z0-9-]{1,20}$` かを確かめ（合わなければ終了コード 1）、次の番号（既存の最大 + 1）で、定義の `trial_template` を写して CR 番号・試行の番号・目的の名前を埋めた `trials/RCA-{CR}-T{n}-{name}.md` と、同名のフォルダを作る（下の試行の状態は、写したテンプレートのプレースホルダーで判定する）。

**試行の状態**（`trials` が出す。書き込まない。プロセス文書 4.2）:

| 状態 | 条件 |
|---|---|
| 取り込み済み | 「6. 取り込み」にプレースホルダーが無い |
| 結果あり | 取り込み済みでなく、「2. 手順」のすべての行に「5. 結果」の行がある |
| 観測待ち（人） | 上のどれでもなく、実施者が AI の手順はすべて結果があり、人の手順に結果の無いものがある |
| 準備済み | それ以外 |

**`baseline`:** 2a のたびに呼ぶ。次の2つを、無いものだけ作り、あるものは書き換えない（片方だけ無ければ、その片方だけ作る）。(1) `work/baseline-changes.json`: repo ごとに、作業ツリーの変更ファイル（`xddp_vcs.py changed-files`）と、その時点のコミットとブランチ（`xddp_vcs.py head`。git は commit id とブランチ名〔detached HEAD なら null〕、`none` は null）を書く（形: `{"{repo}": {"head": "…", "branch": "…", "files": [...]}}`）。(2) `HISTORY_FILE`: 定義の `history_template` を写し、`{CR}` を置き換えて作る（3.5）。

**変更ファイル（`changes` で照らす集合）:** repo ごとに2つ持つ。

- 作業ツリーの変更（`xddp_vcs.py changed-files`）: `unrecorded` に使う。
- 台帳の行の照合用（`xddp_vcs.py changed-files --since {baseline の head}`）: 作業ツリーの変更に加えて、baseline のコミット以降のコミットで変わったファイルを含める。`ledger` の行の確かめ・`not_cleaned`・`maybe_cleaned` にだけ使う（台帳のファイルで絞られるので、試行の変更を人がコミットしても一覧から消えない）。
- 他の ref のコミットの変更（`xddp_vcs.py other-ref-files --since {baseline の head}`）: 今の HEAD からはたどれず、ほかの ref（ローカルのブランチ・リモート追跡ブランチ・`refs/stash` 等）からたどれる、baseline のコミット以降のコミットで変わったファイル。照合できる repo で、`maybe_cleaned` の候補の行を `unverified` に回すのにだけ使う（試行の変更を作業用のブランチにコミットして元のブランチに戻った・`git stash` で退避した場合に、「台帳を『済』に」と誤って案内しないため）。他の人のブランチの変更も入るが、台帳のファイルで絞るので `maybe_cleaned` を減らす向きにしか効かない（安全側）。

`unrecorded` にコミットの差分を使わないのは、baseline の後に取り込んだ他の人のコミット（pull・merge）の変更がすべて入り、件数が膨らんで役に立たなくなるため。そのため、台帳に無い変更がコミットされた場合（`git commit -a` で一緒に入った等）は `unrecorded` に出ない（4.5）。
次のどれかに当たる repo は「照合できない repo」とする。台帳の行も作業ツリーの変更だけで照らし、`warnings` に理由を書き、`maybe_cleaned` を出さない（その repo の「片付け: 未」で作業ツリーに無い行は `unverified` に出す）。試行の変更が今の HEAD からたどれないコミット（別のブランチ等）にあると、照合用の集合に入らず、「台帳を『済』に」と誤って案内してしまうため。
- baseline が無い（2a の前）
- baseline の `branch` と今のブランチが違う（別のブランチに切り替えた。祖先かどうかによらず比べる。今が detached HEAD のときも違うとみなす。作業用のブランチにコミットして元のブランチに戻った場合はこの条件に当たらず、上の「他の ref のコミットの変更」で見つける）
- baseline の head が今の HEAD の祖先でない（`xddp_vcs.py head --is-ancestor-of-head {rev}` が false。同じブランチで履歴を書き換えた等）
- 他の ref のコミットの変更を取れない（`other-ref-files` が 0 以外で終わった）

**`changes`:** 台帳（自己申告）だけに頼らず、VCS の差分で台帳に無い変更も示す。次を出す。

| キー | 中身 |
|---|---|
| `ledger` | 全試行の「4.」で「片付け」が「未」の行 |
| `unrecorded` | VCS のある repo で、作業ツリーの変更から baseline の `files` と台帳の行（repo・ファイルの完全一致）を除いたもの |
| `not_cleaned` | 台帳で「片付け: 済」なのに、照合用の変更ファイルにある行（baseline の `files` に無いファイルだけ）。コミットされた変更を含む。AI が片付けたときの確かめに使う |
| `maybe_cleaned` | 照合できる repo で、台帳で「片付け: 未」なのに、照合用の変更ファイルにも他の ref のコミットの変更にも無い行（作業ツリーにも baseline 以降のコミットにも、ほかのブランチ・stash のコミットにも無い。baseline の `files` に無いファイルだけ）。人が片付けて台帳を直し忘れた行。「片付けたなら台帳を『済』にしてください。別のブランチにコミットしていないかも確かめてください」と示す |
| `unverified` | 照合できない repo で、台帳で「片付け: 未」なのに作業ツリーに無い行。「片付けたか、コミットしたかを確かめられません。台帳を直す前に、コミットしていないかを確かめてください」と示す。照合できる repo で、台帳で「片付け: 未」なのに照合用の変更ファイルに無く、他の ref のコミットの変更にある行も出し、「別のブランチか stash のコミットにあります」を添える |
| `baseline_changed` | baseline の `files` の件数（repo ごと）。これらのファイルに試行で台帳に書かずに足した変更は検出できない |
| `warnings` | 書式に合わない行、VCS の無い repo（台帳に無い変更は検出できない）、照合できない repo（上の条件のどれか。理由を書き、台帳の行も作業ツリーの変更だけで照らし、コミットされた変更は見ていないと書く） |

- `--cr-path` から種別と試行のフォルダを自分で解決し、種別なし・フォルダなしなら空の一覧（終了コード 0）。baseline が無い（2a の前）ときは、すべての repo を照合できない repo として扱う。
- VCS の種類は、他の呼び出し元と同じく `xddp_vcs.py` に `--vcs-type {設定の VCS_TYPE。無ければ auto}` を渡して決める。

**`xddp_vcs.py changed-files`:** git は `status --porcelain --untracked-files=all` からファイル名を出す（名前の変更は新しい名前）。`--since {rev}` を付けると、`git diff --name-only {rev}`（`{rev}` と今の作業ツリーの差。コミット済みと未コミットの両方を含み、コミットして後で戻した変更は出ない）と未追跡のファイルを合わせて出す。`{rev}` が無い（オブジェクトが見つからない）ときは終了コード 2 と stderr（`changes` は上の `warnings` にする）。`--ignore-path` を受け、`changes` は `{XDDP_DIR}`・`{DOCS_DIR}` を渡す（成果物を repo の中に置く構成で、試行ファイル自体が出ないようにするため）。`none` は空と `unknown`。

**`xddp_vcs.py head`:** JSON `{"head": …, "branch": …}` を出す。git は `rev-parse HEAD`（コミットが1つも無ければ null）と `branch --show-current`（今の `xddp_vcs.py` のブランチの確かめと同じ。出力が空〔detached HEAD〕なら null）、`none` はどちらも null。`--is-ancestor-of-head {rev}` を付けると、`merge-base --is-ancestor {rev} HEAD` の結果を `true`／`false` で出す（`{rev}` が無ければ `false`。`none` は `false`）。

**`xddp_vcs.py other-ref-files --since {rev}`:** git は `log --all --diff-merges=first-parent --format= --name-only ^{rev} ^HEAD` のファイル名を重複を除いて出す（どれかの ref からたどれ、`{rev}` からも今の HEAD からもたどれないコミットで変わったファイル）。`--diff-merges=first-parent` は、マージコミット（stash のコミットを含む）を最初の親との差分で出すため（指定が無いとマージコミットの差分が出ず、ステージしていない変更を `git stash` した場合を捕まえられない。`-m` は `git stash -u` の未追跡のファイルのコミットとの差分も出し、関係のない追跡済みのファイルがすべて入るので使わない。2026-12-07 に git 2.54 で確かめた）。この指定を受けない古い git では 0 以外で終わり、`changes` はその repo を照合できない repo にする（安全側）。`--all` は `refs/` の下のすべて（ローカルのブランチ・リモート追跡ブランチ・タグ・`refs/stash`）を含み、reflog は含まない。今の HEAD からたどれるコミットを除くのは、同じブランチでコミットして後で戻した変更を `maybe_cleaned` のまま示すため。`{rev}` が無いときは終了コード 2 と stderr（`changes` はその repo を照合できない repo にする）。`--ignore-path` は `changed-files` と同じ。`none` は空。

**示す時点:** 2c の前・保留のとき（一覧。止めない）、Step 0.5（件数）、Step 6、`/xddp-abort`。

Step 6 では一覧を ⚠️ で示し、残っていれば progress.md の `## 備考・メモ` に足す（Edit。同じ書き出しの行が既にあれば置き換える。片付けた後の削除は人）:
- `ledger` があれば: `⚠️ 工程1: 試行で入れた一時的な変更が {件数} 件片付いていません（{TRIALS_DIR} の試行ファイル）。工程2以降へ進む前に片付けてください。`
- `unrecorded` があれば: `⚠️ 工程1: 作業ツリーに、調査の開始後に変わった試行の台帳に無いファイルが {件数} 件あります（試行に由来するかは確かめていません）。工程2以降へ進む前に確かめてください。`
- `not_cleaned` があれば: `⚠️ 工程1: 試行の台帳で片付け済みの変更のうち {件数} 件が、まだ作業ツリーか調査の開始後のコミットに残っています。`

`maybe_cleaned`・`unverified` は備考に書かず、一覧で上の案内を示すだけにする。`baseline_changed` が1件以上あれば、一覧に「調査の開始時に既に変更のあったファイル {件数} 件は、台帳に無い変更を検出できません」を添える（備考には書かない）。

`/xddp-abort`「## Step 2: VCS Cleanup Guidance」の冒頭（`## Resolve VCS Target Repos` の apply の前）に次を足す。`VCS_TYPE` によらず行う。

```
Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-01-req-assist/scripts/xddp_req_assist.py changes --workspace-root {WORKSPACE_ROOT} --cr-path {CR_PATH}`
- スクリプトが見つからない・終了コードが 0 でない: 「⚠️ 試行の一時的な変更の一覧を出せませんでした（{stderr の要点}）」と示して、下の VCS の確認へ進む。
- 出力の `ledger`・`unrecorded`・`not_cleaned` のどれかが1件以上: 次を示す。
  > 以下は、この CR の要求書作成支援の試行で母体に入れた一時的な変更（台帳）と、調査の開始後に変わった台帳に無いファイルです。片付けは人が行ってください。
  > 下の VCS の確認で「本 CR のスコープ外」と出るリポジトリの変更にも、これらが含まれることがあります。
  > {一覧}
- `maybe_cleaned`・`unverified`・`warnings` があれば ⚠️ で示す（`maybe_cleaned`・`unverified` は 3.7 の表の案内を添える）。`baseline_changed` が1件以上あれば「調査の開始時に既に変更のあったファイル {件数} 件は、台帳に無い変更を検出できません」を添える。
```

工程1 で中止する CR は SPO が無いため、`/xddp-abort` の対象 repo は空になり、dirty な repo は「本 CR のスコープ外」と表示される
（`resolve-vcs-target-repos.md`、`xddp-abort/SKILL.md`「## Step 2」。草案のレビューで 2026-12-06 に確認済み。実装時に読み直す）。

**理由:** プロセス文書 3.4「守ること」・4.2・8.。試行は数日にまたがるため状態をファイルの中身から決める。片付けの責任は人にあり、台帳だけでは自己申告に頼るので VCS で漏れを示す。

### 3.8. 報告・流れの図のテンプレート

**`rca-template.md`:** プロセス文書 5.3 の §1〜§11。

- §8 は表 `案 / 直す場所の層 / 正すもの / 得失（工程4 の前の浅い見立て）` と「選んだ案」の行。2d で書くまでは、2a の決まった文「（2c・2d で書く）」のまま（2c は変えない）。
- §9 の表は `# / 項目 / 案 / 選択 / 人の答え（原文・E-{n}） / 確定`。項目は D-1「直すかどうか」（`stop_decision.item` と同じ文字列のまま）、D-2 期待する動作、D-3 対策の方向性、D-4 横展開の範囲、D-5 対策の確認方法。「選択」は D-1 だけ使い（`STOP_DECISION` の決まった値のどれか。3.3「仕様どおりとわかったとき」）、他の行は「—」。§6 の記入ガイドに「仕様どおりのときは『仕様どおり（不具合ではない）』と出どころを書く」を足す。§9 の記入ガイドに、D-1 の決まった値（`STOP_DECISION` の `continue_answers`・`stop_answer`・`handoff_answer`）をすべてコードスパン（`` `直す` `` の形）で文字どおりに並べ（「選択」欄にはバッククォートを付けずに書く、と添える）、値ごとの使い分けの表（3.3「仕様どおりとわかったとき」）を書く。引き継ぎの手順は書かない（`dialogue.md`。3.3）。
- 2a・2b の間の §6〜§9 の決まった文「（2c・2d で書く）」、保留の文「未特定（保留）」を記入ガイドに書く（`state` はこの文字列を探す）。

**図の決まり（プロセス文書 3.3 の「実装するときの注意」の決め方。2026-12-06 ユーザー確認済み）:** `rca-flow-template.md` の記入ガイドに**書き写す**。
工程4 のテンプレートの注記を読ませる形にしない。写した元（`04_specout-module-template.md` §4.1・§4.2・§4.5、`04_specout-summary-template.md` §3、`xddp.design.rules.md`「R2」）を記入ガイドの冒頭に書き、元を変えるときに気づけるようにする。

**理由:** プロセス文書 3.3 (6)・5.3。調査だけの書き込み（段の ID・推測・症状・仮説・試行の印、詳細なロジックのフローチャート）が図の決まりの大半で、工程4 の2つのテンプレートを毎回読むと読む量が増えるため書き写す。§9 の「選択」欄は、中止の判定を原文の欄から切り離すため。

### 3.9. Step 3〜6（AI レビュー・確定・下書き・引き渡し）

**Step 3:** `REVIEW_REFERENCE_FILES` を次にする（history を渡すのは、§4 の確定と §3 から外した指示の根拠が history にだけあるため）。

| | 値 |
|---|---|
| 変更前 | `[{INPUT_FILE}, {REFERENCE_DOCS の各パス}, {DETAIL_DIR}/ (all .md, if exists)]` |
| 変更後 | `[{INPUT_FILE}, {REFERENCE_DOCS_READABLE の各パス}, {FLOW_FILE}, {HISTORY_FILE}, {DETAIL_FILES の各パス}, {TRIAL_FILES の各パス}]`（`REFERENCE_DOCS_LARGE` は渡さない。RCA §10 の該当箇所の記述で見る） |

**Step 4 確定:**

| 変更前 | 変更後 |
|---|---|
| 1. 判断節の項目を1つずつ人に尋ね、答えを記録する（`stop_decision` の項目は2択）→ 2. Human Review Gate（人が報告を直接直せる）→ 3. 直したら最終レビュー（指摘を示すだけ）→ Step 5 | 1. Human Review Gate（人が報告を直接直せる）→ 2. 直したら（`CHANGED`）最終レビュー（指摘を示すだけ）→ 3. §9 の全項目の答えと、Step 3 と最終レビューの指摘（`➖ 対応不要` のうち「人の判断が要る」もの、次工程受け取り可否の ⚠️ のうち「Step 4 で人に示す」ものを含む）の要点を一覧で示し、「すべて確定／検討に戻る（2d）／調査に戻る（2b）」を尋ねる → 4. 確定なら `confirm --today {TODAY}` で §9 の「確定」欄に `✅ {TODAY}` を書き、Step 5 へ。戻るときは `clear-confirm` |

- 確定の印は、人が報告を直す機会（ゲート）と最終レビューの後に付ける。印を付けた後に答えが変わる経路を作らないため。
- `confirm --workspace-root W --cr-path C --today {TODAY}`: §9 の D-1〜D-5 の行の「確定」欄だけに `✅ {TODAY}` を書き、他の欄を変えない。§9 がそろわない・`decisions_answered` が false なら書かずに終了コード 1（`errors`）。5つの欄に同じ値を書く決定的な処理なので、`clear-confirm` と対のサブコマンドにしてテストする。
- `confirm` が終了コード 1 で終わったら（ゲートで人が §9 の答えを消した・表を崩した等）、`errors` を示し、確定せずに「検討に戻る（2d）／調査に戻る（2b）」を尋ねる（どちらも `clear-confirm` を通る）。スクリプトが見つからない等のときは stderr を示して止める（確定の印を Edit で代わりに書かない）。
- 「直すかどうか」の選択は 2d に移し、4択にする（3.3「## 2d」の 2.）。「直さない」「仕様を変える（別の CR で）」と決まったら 2d で止まるので、Step 4 には来ない。
- Human Review Gate の `ARTIFACTS_TEXT` の `{DETAIL_DIR}/` を、`{FLOW_FILE}`・`{HISTORY_FILE}`・`{DETAIL_FILES}`・`{TRIAL_FILES}`（あるものだけ）にする。`INTRO_NOTE` を「報告を確認してください。直す場合は直接編集してください。この後、判断を確定するかを尋ねます」にする。最終レビューの `REFERENCE_FILES` は Step 3 と同じにする。
- `clear-confirm`: §9 の「確定」欄だけを空にし、他の欄を変えない。付ける側（`confirm`）も外す側も決定的処理なのでスクリプトにする。付けるかどうかは人の確定の答えで SKILL が決める。

**Step 5 と「REQ への対応」（`rca-template.md` の記入ガイド）:** プロセス文書 5.5 の表にする。変わるところ:

| REQ の節 | 変更前 | 変更後 |
|---|---|---|
| 1.2 目的 | 人が確定した対策で達成すること | 直した後の期待する動作（D-2）を満たすこと |
| 3. 要求・要望 | 人が確定した対策と、直すと決めた横展開の箇所 | 期待する動作（D-2）と、直すと決めた横展開の箇所（D-4）。コードの直し方は書かない |
| 6. 制約条件 | 人の判断に付いた条件 | 小見出し「### 対策の方向性」を必ず置き、D-3 と「工程5 はこの方向性の中で方式を比べる。外れる案が要るときは人に戻す」を書く。判断に付いた条件 |
| 4.2 結合テスト | 「対策の確認（再現テスト環境）」 | 変えない（「修正前の再現」に、試行で確かめていればその試行を書く） |

D-1 が「仕様を変えて直す」のとき（`rca-template.md` の「REQ への対応」の記入ガイドにだけ書く。種別の値を共通の下書きエージェントに書かないため）: 1.1 背景に「報告された動きは今の仕様どおり（§6 と出どころ）。ユーザーから見て不具合のため仕様を変える」と書く。3. 要求・要望に、今の仕様（変える前）と D-2 の新しい仕様（変えた後）を並べて書く。4.2・5.・6. は「直す」と同じ。下書きエージェントには「記入ガイドに判断節の選択による書き分けがあれば、報告の選択の値を見て従う」とだけ書く（今も記入ガイドを読んで下書きしている。報告は `REPORT_FILE` から読めるので入力の契約は変えない）。

`check-draft` は `req_required` で「対策の方向性」の欠けを検査する（3.2）。下書きエージェントは、`REFERENCE_DOCS_READABLE` を読み、`REFERENCE_DOCS_LARGE` は渡さない（RCA の記述で足りるため）。「AI が対策を選び直さない」は「方向性を選び直さない」に直す。

**下書きエージェントの入力の契約（`DRAFT_AGENT_KEYS`）:** 変更後の組は次のとおり（`validate` の正。3.4 と同じく両方向で照らす）。今の組から `REFERENCE_DOCS`・`DETAIL_DIR` を外し、`REFERENCE_DOCS_READABLE`・`DETAIL_FILES`・`FLOW_FILE` を足す。
`MODE`・`CR_NUMBER`・`CR_PATH`・`TODAY`・`INPUT_FILE`・`REFERENCE_DOCS_READABLE`・`REPORT_FILE`・`DETAIL_FILES`・`FLOW_FILE`・`REPORT_TEMPLATE_FILE`・`REQ_TEMPLATE_FILE`・`REQ_REQUIRED`・`OUTPUT_FILE`・`CHECK_DRAFT_RESULT`。
`HISTORY_FILE`・`TRIAL_FILES` は渡さない（RCA の §3〜§5・§9 が history の位置と試行の結論を持つため。REQ 4.2 の「修正前の再現」に書く試行は §5 から取る）。
SKILL の `DRAFT_PARAMS` は、上の組から `MODE`・`CHECK_DRAFT_RESULT`（起動する箇所で足す）を除いたもの。Step 5 の冒頭で `info` を取り直してから作る。

**Step 6 の案内:**

| 変更前 | 変更後 |
|---|---|
| 報告の想定修正規模とプロファイルの一覧を示す | 直す箇所の数（原因の箇所 + D-4 で直すと決めた横展開の箇所）とプロファイルの一覧を示す（新しい RCA は修正規模を書かないため） |
| 報告のエントリポイントの候補を `/xddp-04-specout` に渡せる | §6 の原因の箇所のシンボルと、D-4 で直すと決めた横展開の箇所のシンボルを、`/xddp-04-specout {CR} {ENTRY_POINTS...}` に渡せる候補として示す |

**理由:** プロセス文書 3.2 の Step 3〜6・3.6「REQ への引き継ぎ」・5.5。確定はレビューの指摘を見た人の一括の判断にし、答えの中身の議論は 2d に集める。

### 3.10. 方向性を工程5 に届ける（段階2）

| 対象 | 変更 |
|---|---|
| `xddp_req_assist.py req-section --req-file {REQ} --section "6. 制約条件"` | REQ の節の本文を出す。節の取り出しは `md_sections` の `headings`・`find_section`・`section_range` を使う（ADR-0043 D2 のとおり節の解析を共有し、`check-draft`・`tsp_req_coverage.py` と見出しの認識をそろえる）。プレースホルダーの判定も `md_sections` と同じ決まり（`PLACEHOLDER_RE`。コードフェンス・引用・コードスパンの中は見ない）を使う。引用（`>` 始まり）の行、プレースホルダー（`{…}`）だけの箇条（箇条の記号を除いた残りが `PLACEHOLDER_RE` の一致と空白だけ）、`---`、空行を除き、残りが無いか「なし」だけなら空を出す（REQ をテンプレートのまま進めた CR で、記入ガイドや書き込み欄が制約として渡らないように）。開発モード・種別によらない。出力は JSON `{"text": "…", "empty": bool, "warnings": [...]}` で、終了コード 0。REQ が無い・節が無いときは `empty: true` と `warnings`（「REQ がありません: {パス}」「節がありません: 6. 制約条件」）。引数の誤り（`--req-file`・`--section` が無い）だけ終了コード 2 |
| `xddp-05-arch/SKILL.md` | 今は `--detail` で Step B3 へ飛ぶ行（`Let DETAIL_MODE`）が、`ARCH_TEMPLATE_PATHS`・`ARCH_CALL_SHARED`・`ARCH_RULES` の定義より前にあり、Step B3 が使う定義を飛ばしている。これらの定義を `Let DETAIL_MODE` の前に移す（定義だけなので、`--from-step-c` の経路〔Step C から行う〕にも、他の経路にも影響しない）。その前で `req-section --req-file {CR_PATH}/01_requirements/REQ-{CR}.md` を実行し、`text`（`empty` なら空）を `REQ_CONSTRAINTS` にする。`warnings` は ⚠️ で示して続ける。スクリプトが見つからない・終了コードが 0 でないときは「⚠️ REQ の制約条件を読めませんでした（{stderr の要点}）。制約条件なしで続けます」と示し、`REQ_CONSTRAINTS` を空にして続ける（ユーザーの方針「設定の誤りで止めない」）。`ARCH_CALL_SHARED` に `REQ_CONSTRAINTS: {REQ_CONSTRAINTS}`（空なら行ごと省く）を足す（Step A・Step A-ripple・Step B の修正役・Step B3 のすべてに効く）。定義を移すのに合わせて、既存の注記を実際に合わせる。「## Step A-cross」と「## Step A」の冒頭の「`ARCH_RULES` は `DETAIL_MODE` 分岐直後・ファイル冒頭で読み込み済み」は「`DETAIL_MODE` の分岐より前・ファイル冒頭で読み込み済み」にする。`ARCH_TEMPLATE_PATHS`・`ARCH_CALL_SHARED`・`ARCH_RULES` の定義に付いた「Step A/B/B3 のどの独立ループからも」の注記は、`--detail` の経路（Step B3）からも届くことがわかる書き方にする。`ARCH_CALL_SHARED` の注記には、`REQ_CONSTRAINTS` も {repo} によらないことを足す。「## Step A-cross」の cross の DSN を書く手順に「`REQ_CONSTRAINTS` があれば、その中でインタフェースを決める」を足す。DSN のレビュー（Step B・Step B-cross・最終レビュー）の `REFERENCE_FILES` に、`REQ_CONSTRAINTS` が空でなければ REQ を足す |
| `xddp-review/SKILL.md`（`arch`）・`xddp-sync-design/SKILL.md`（DSN のレビュー） | 同じ `req-section` を実行し、`empty` が false なら `REFERENCE_FILES` に REQ を足す（`xddp-review` は `arch` の行の cross・cross 以外の両方と「## 1e. arch のリビジョンの解決」の 3.。`xddp-sync-design` は「## Step 4: AI review」の `DOCUMENT_TYPE: DSN` の `REFERENCE_FILES`）。失敗・`warnings` の扱いは `xddp-05-arch` と同じ。どの経路でレビューしても DSN のチェックリストの方向性の項目が同じに効くようにするため |
| `xddp-architect-agent.md` | 任意の入力 `REQ_CONSTRAINTS` を足す。「渡されたら、各案のファイルの『REQ の制約条件との関係』に、その案が制約の中にあるかを書く。制約を外れる案は採用しない。外れる案が要ると判断したら、その案も作り、『REQ の制約条件との関係』に『外れる（人の判断が要る）』と理由を書く（その結果、案は2つ以上になり比較のファイルができる）。比較のファイルの『方向性を外れる案（人の判断が要る）』にも挙げる。`REVIEW_FILE` の修正でも、制約を外れる直し方を選ばない」 |
| `05_design-approach-memo-approach-template.md` | 欄「REQ の制約条件（対策の方向性）との関係」（中にある／外れる〔理由。人の判断が要る〕／REQ に制約条件なし）を足す。1案のときもここで確かめられる |
| `05_design-approach-memo-comparison-template.md` | 「## 4. 採用方式と理由」に小見出し「### 方向性を外れる案（人の判断が要る）」（無ければ「なし」）を足す |
| `reviewer-checklists/DSN.md` | Primary Checklist と Cross Checklist の両方に「REQ の『6. 制約条件』（特に『対策の方向性』）が参照ファイルにあれば、採用方式（cross ではインタフェースの決め方）がその中にあるか。外れる案が『REQ の制約条件との関係』と『方向性を外れる案』に理由付きで書かれているか」 |

- 開発モードによらず効く（REQ の制約条件はどの開発モードでも方式の制約であるため）。スキル・エージェントは開発モードで分岐しない。
- CRS の形式は変えない。

**理由:** 1.6 の根拠のとおり、今は方向性が工程5 に届く決まりが無い。工程5 がまったく違う方向の方式を出さないようにする（プロセス文書 3.6）。方式検討の起動は4か所と cross の直接の書き込みがあるため、共通の `ARCH_CALL_SHARED` とレビューの両方に入れる。DSN のレビューは工程5 の外（`/xddp-review arch`・`/xddp-sync-design`）にもあるため、そこにも REQ を渡す。`/xddp-revise arch` は人の指摘を反映するだけでレビュアーを呼ばないため変えない。

### 3.11. レビューブリーフ

`xddp_review_brief.py` の対象の判定に、工程1 だけの決まりを足す。

| パス | 変更前 | 変更後 |
|---|---|---|
| `01_requirements/req-assist/refs/…` | 対象 | 対象外（件数だけ示す） |
| `01_requirements/req-assist/trials/{試行}/…`（試行のフォルダの中） | 対象 | 対象外（件数だけ示す） |
| `01_requirements/req-assist/trials/RCA-{CR}-T{n}-{目的}.md` | 対象 | 対象（変えない） |
| `01_requirements/req-assist/work/…` | 対象外（`WORK_DIR_DEPTH` の位置で当たっている） | 対象外。テストで固定する |

件数の表示は、今の `work/` の表示（`WORK_SUMMARY_LABEL`）と別の見出し「参照資料・試行のログ（レビュー対象外）」にする。

**理由:** プロセス文書 5.1「レビューブリーフでの扱い」。参照資料と試行のログは人が置いた元の資料・観測の生データで、レビュー時間の目安を膨らませ、ログの語句が「人が見るべき箇所」として拾われうる。

### 3.12. 不具合事例（段階3。設計判断 D7）

**置き場所:** `{DOCS}/defect-cases/`（`DC-{CR}.md` と `index.md`）。`{DOCS}` の配置の単一定義である `docs_layout.py` に定数（`CROSS_AREA` と同じ形。例 `DEFECT_CASES_AREA = "defect-cases"`）とパスを作る関数を足し、`xddp_req_assist.py` はそれを import する。`{DOCS}` のフォルダが無ければ作らず、⚠️ を出して工程を止めない。

**定義:** `defect.json` に `"case": {"template": "templates/defect-case-template.md", "file": "DC-{CR}.md"}` を足す（任意のキー。`info` は `CASE_FILE`・`CASE_TEMPLATE_FILE` を出し、無い種別は null）。スキルは `CASE_FILE` が null でないかで分岐する。
今の `_check_keys` は spec に無いキーも spec のキーの欠けも誤りにするため、任意のキーを表せない。`OPTIONAL_TOP_KEYS = {"case": dict}` を足し、`check_definition` は「`TOP_KEYS` は必須、`OPTIONAL_TOP_KEYS` はあれば型を見る、どちらにも無いキーは誤り」にする。`case` があれば中身を `CASE_KEYS = {"template": str, "file": str}` で検査し（`file` は `FILE_RE`、`template` は実在）、`expand()` は `case.template` も絶対パスにし、`case.file` の `{CR}` も置き換える。

**`DC-{CR}.md`（テンプレート）:** プロセス文書 3.7「1件に残すもの」の節。冒頭にスクリプトが読むメタデータの表（ID・状態・手がかり・リポジトリ・モジュール・原因の型・日付）を置く。

**索引 `index.md`:** `case-promote` が `{DOCS}/defect-cases/DC-*.md` のメタデータから毎回作り直す（1行ずつ足す・置き換える形にしない）。複数の人・CR が同時に書いても、`DC-*.md` が残っていれば作り直せる（`AI_INDEX.md` と同じ考え方）。そのため索引のテンプレートは置かず、見出しと列の順はスクリプトが決める。

**サブコマンド:**

| サブコマンド | 呼び出し元 | 役割 |
|---|---|---|
| `case-search --workspace-root W --cr-path C` | SKILL（2a の前、2b で人が頼んだとき） | DEF と `REFERENCE_DOCS_READABLE` から手がかりの文字列（コードの書式 `` `…` `` の中、かぎかっこ・引用符の中、英数字と下線の識別子らしい語）を取り出し、各 `DC-*.md` のメタデータの「手がかり」と大文字小文字を区別せずに照らす。候補を `work/case-candidates.json` に書く（細部は実装時にテストで決める） |
| `case-params --workspace-root W --cr-path C --status {状態} --today {TODAY}` | SKILL（保留・Step 6）、`/xddp-abort`、`xddp-close` | `{"agent": "…", "CASE_FILE": "…", "params": {…}}` を出す（`params` は 3.4 の `CASE_AGENT_KEYS`）。種別が無い・`case` の定義が無いときは `{"agent": null, "CASE_FILE": null, "params": null}` で終了コード 0 |
| `case-promote --workspace-root W --cr-path C` | SKILL（保留）、`/xddp-abort`、`xddp-close` | メタデータの表の欠けを確かめ（欠けがあれば終了コード 1 と `errors`）、`CASE_FILE` を `{DOCS}/defect-cases/` に写し、索引を作り直す |

**残すとき（昇格の前は必ず人が確認する。プロセス文書 3.7）:**

| いつ | すること |
|---|---|
| 保留にしたとき（2b） | 調査エージェント `MODE: case`（状態「未完・保留」）→ `DC-{CR}.md` を示して「昇格する／直してから昇格する（人が直接直す）／昇格しない」を尋ねる → 昇格するなら `case-promote`。再発して調査を続け、もう一度保留・まとめに来たら書き直す |
| Step 6 | `MODE: case`（状態は空。症状・調べ方・原因・方向性で下書き）。昇格しない |
| `/xddp-abort`（`state` の `stop_decided` が true のときだけ） | 「## Step 3: Record Insight (Optional)」の後に、`MODE: case`（`stop_action` が `stop` なら「未完・直さない」、`handoff` なら「未完・別の CR で仕様変更」）→ 保留と同じく人に尋ねる → `case-promote`。保留の CR を監視をやめて中止したとき（`stop_decided` が false）は、昇格済みの「未完・保留」の事例を書き換えない |
| `xddp-close` | 「## Step D: Human Review Gate」の前（C2〜C7 の後）に、`case-params --status 完了` の `CASE_FILE` が null でなければ（開発モードに `case` の定義がある CR）`MODE: case`（DSN の採った方式と TRS の確認の結果を足して「完了」）。`CASE_FILE` のファイルが無い（工程1 の Step 6 を通らなかった CR）ときも、`MODE: case` が RCA から作る。RCA（`REPORT_FILE`）も無いときは作らず、⚠️「調査報告が無いため不具合事例を作りません」を示して昇格もしない。Step D は共通の Human Review Gate を使わず決まった文面で示すため、Step D の「**生成・更新した資料：**」の箇条に事例の行（`{CASE_FILE}`。「この後、昇格するかを尋ねます」）を足す。Step D の後（「## Step D2」の前）に、保留と同じく「昇格する／直してから昇格する／昇格しない」を尋ね、昇格するなら `case-promote` |

- close の外（保留・中止）で `{DOCS}` に書いたときは、「`{DOCS}` が VCS で管理されていれば、`defect-cases/` の変更をコミットしてください」と案内する（`xddp-close` の Step C0 は `{DOCS}` の未コミットの変更があると続けるかを尋ねるため）。

**`code-knowledge` との関係:** 事例の「関係する知見」は、`xddp-close` の Step C3.6 が書いた `constraints.md` のエントリを `MODE: case` が Grep で探して参照するだけにする。事例の側から `constraints.md` に書かない（書く経路は今の C3.6 だけ）。
調査エージェントの定義・テンプレートには、`code-knowledge-boundary.md` の宛先ルーティング表のパス（`{MODULE}/constraints.md` 等の形）を書かない（refcheck 検査H が error にする）。「`KNOWLEDGE` の各 repo の `knowledge=` の下を Grep で探す」とだけ書く。

**予約名:** `defect-cases` を `REPOS:` のキーに使えない名前にする（`xddp.config.md` テンプレートの `cross` の注記の隣、CLAUDE.md「予約名と設定ファイル」）。

**理由:** プロセス文書 3.7。症状 → 調べ方 → 原因 → 対策のつながりは今の知見の仕組みに残らない。検索をスクリプトにし、AI は候補だけを読む。ワークスペース全体の知見に入るので、昇格の前に人が確認する（D7）。

### 3.13. `/xddp-01-init`

「### 3.6. Attach reference requirements file」で、種別のある開発モードのとき、参照の要求書ファイルを `req-assist/refs/` に置く（今は `req-assist/` 直下）。
`req-assist/refs/` は入力を置くときに作る（空でも作る。人が資料を置く場所を示すため）。入力ファイルの `**参照:**` の行のパスを `refs/{ファイル名}` にする。
`-original` を付けるリネームの決まりは、`refs/` に分けたことで入力・報告と名前がぶつからなくなるため外す。

`defect-report-template.md`「## 7. 添付情報」の記入ガイドも直す。

| 変更前 | 変更後 |
|---|---|
| 大きなファイルは `req-assist/` に置き、ここではファイル名を書けばよい（調査に参照資料として渡される）。 | 大きなファイル・ログは `req-assist/refs/` に置き（サブフォルダに分けてもよい）、ここではファイル名を書けばよい（`refs/` の下だけが調査に参照資料として渡される）。 |

`xddp-01-init/SKILL.md` の「### 3.6. Attach reference requirements file」の注記（「`req-assist/` の参照資料は工程2以降は読まない …」）と、「### 6. Report in Japanese」の報告（「… を `req-assist/` に参照資料としてコピーし …」）も `req-assist/refs/` に直す。

**理由:** プロセス文書 5.1。参照資料は `refs/` の下だけが調査に渡る（3.2）ため、init が置く資料もそこに置く。

### 3.14. レビューのチェックリスト（`reviewer-checklists/RCA.md`）

冒頭の注記の「詳細ファイル（`req-assist/rca/`）」を「詳細ファイル（`req-assist/RCA-{CR}-*.md`）・試行ファイル（`req-assist/trials/`）・history」に直す。
Primary Checklist をプロセス文書 5.3 の節に合わせて書き直す。足す・変える観点:

- §2 期待する動作に出どころがあり、出どころの無いものが質問になっているか。流れの段に確認済み（根拠）／推測（元）が付いているか
- §3 の人の指示が帳簿・試行に反映され、AI の判断で外されていないか。外した指示が history に残り、外すことの人の了解が history にあるか（人の欄が空でも指摘しない）
- §4 の「確定」に history の位置（`E-{n}`）が付き、その記録が人の確認であるか。「根拠あり（人の確認待ち）」のまま原因にしていないか
- §5 が試行ファイルと合い、取り込んだ試行の結論が帳簿と合っているか
- §8 の方向性が原因を取り除くか（症状を隠すだけになっていないか）。関数単位の変更・インタフェース・コードを書いていないか
- §9 に D-1〜D-5 がそろい、D-5 の確認方法で再現と解消を確かめられるか
- D-1 が「仕様を変えて直す」のとき、§6 に仕様の出どころがあり、D-2 の新しい仕様が今の仕様とどこで違うかが書かれているか
- §10 が実際のファイル（`RCA-{CR}-*.md`・試行ファイル・読んだ参照資料）と合っているか

**途中の報告（`/xddp-review {CR} rca`）の扱い:** §6〜§9 が決まった文「（2c・2d で書く）」のままなら、その節に関わる Primary Checklist の項目を見ない（未記入として指摘しない）。§1〜§5 と §10 だけを見る。§9 の「選択」「人の答え」の空欄は、次工程受け取り可否のレビューを行う（`NEXT_DOCUMENT_TYPE` が渡された。Step 3 と、`/xddp-review` の S5 以降）ときだけ指摘する（2d の途中で止めた CR は §8 が書かれていても §9 の答えが一部空のため、§8 の決まった文では見分けない）。「確定」欄の空はどのときも指摘しない（Step 4 で付くため）。§9 の「案」と §6・§7 はいつも見る。チェックリストの冒頭にこの条件を書く。
Downstream Readiness（RCA → REQ）は、`/xddp-review` が途中の報告に `NEXT_DOCUMENT_TYPE` を渡さない（3.3。`state` で決める）ので行われない。レビュアーの「`NEXT_DOCUMENT_TYPE` が渡されれば必ず行う」決まりとぶつからないよう、判定をチェックリストの文言（LLM の判断）に任せず、渡すかどうかで決める。

**人の判断が要る指摘の扱い:** 直すには人が決めた値（§4 の「確定」「人の指示で除外」、§8 の選んだ案、§9 の選択・答え）を変える必要がある指摘は、指摘として書いたうえで、対応状況を `➖ 対応不要`、理由を「人の判断が要る。Step 4 で人に示す」とする（修正役は直せないため。3.4）。
Downstream Readiness でも同じにする。人が決めた値だけが原因の不足（例: D-3 の人の答えがあいまいで REQ「6. 制約条件」に書けない）は ❌ にせず ⚠️ とし、所見に「人の判断が要る。Step 4 で人に示す」と書く（❌ はレビュアーの決まりで `## 2.` に 🔴 `⬜ 未対応` として写され、修正役が直せないままレビューのループが最大回数まで回るため）。修正役が直せる不足（AI が書いた節の欠け等）は今までどおり ❌ にする。Downstream Readiness の節の頭にこの区別を書く。

Downstream Readiness に「D-3 が REQ『6. 制約条件』の『対策の方向性』に書ける形か」を足す。

**理由:** プロセス文書 3.2 の Step 3（原因の根拠、方向性が原因を取り除くか、横展開の漏れ、確認方法）。人が決めた値を修正役が変えないようにしつつ、指摘は人に届ける。

### 3.15. 他のプランとの関係

| プラン | 関係 |
|---|---|
| `PLAN-20261206-req-assist-outline-and-human-steer`（草案） | このプランで置き換える（1.1） |
| `PLAN-20261206-req-test-requirements-handoff`（実装完了。コミット 1d0a94f・ADR-0043） | REQ 4.2 の書き方は変えない。D-5 の「修正前の再現」に試行を書けるようになる。その変更で次の3点が変わったので、このプランはそれに合わせる。(a) REQ の節の解析は `xddp-common/scripts/md_sections.py` に移った（3.10 の `req-section` もこれを使う）。(b) `xddp-review/SKILL.md` の `test` の行の参照に REQ が加わった（3.10 で `arch` の行を直すときに崩さない）。(c) REQ 4.2 は確かめたいことを1つずつ `####` 小見出しにし、`tsp_req_coverage.py` が最も浅い段の小見出しを TSP と照らす。そのため D-5 の流れ込み先「対策の確認（再現テスト環境）」も工程9 の漏れの検査の対象になる。下書きエージェントは REQ テンプレートの記入ガイドに従って 4.2 を書くので、このプランで足す変更は無い。D-5 の答えを 4.2 の小見出しに分けて書けるかは、段階1 の手動の確認 (i9) で見る |
| `PLAN-20260808-port-from-variant`（草案） | 調査エージェントの入力の契約と `MODE` が変わる。port の調査エージェントもこの `MODE` を受ける形で書く。flow・history・試行が port に要るかは port プランで決める |

### 3.16. 実装の段階

段階ごとに `make test` を緑にし、その段階で入れた範囲のドキュメントを更新する。

| 段階 | 範囲 | 終わりの状態 |
|---|---|---|
| 1 | 3.1〜3.9・3.11・3.13・3.14、3.7 の `/xddp-abort` の一覧、`xddp.config.md` の `defect` の説明、ADR-0044（D1〜D6） | 2a → 2b（試行を含む）→ 保留／2c → 2d → Step 3〜6 が通る。事例は作らない |
| 2 | 3.10、ADR-0044 に工程5 への伝達を足す | 方向性が工程5 の方式検討とレビューに渡る |
| 3 | 3.12（`case` キー、テンプレート、サブコマンド、`MODE: case`、`/xddp-abort`・`xddp-close`、予約名）、ADR-0045 | 事例の下書き・確認・昇格・検索が通る |

段階3 は段階1 の後なら、段階2 と独立に承認・実装できる（段階3 は段階1 の調査エージェントの MODE の構成、`state` の `stop_decided`、保留の流れ〔3.1〕、`info` の新しいキー、`ASSIST_AGENT_KEYS` の最終形〔3.4〕を使う）。分けたい場合は別のプランにする。

---

## 4. 影響範囲

### 4.1. 影響するスキル・コマンド・スクリプト

| 対象 | 影響 |
|---|---|
| `/xddp-01-req-assist` | 流れ全体（3.1）。メインのセッションが母体を変え、コマンドを実行する（人の了解と Claude Code の許可の確認の両方を通る） |
| `/xddp-01-init` | 種別のある開発モードの `req-assist/refs/`（3.13） |
| `/xddp-05-arch` | すべての開発モードで、REQ「6. 制約条件」を方式検討・cross の DSN・DSN のレビューに渡す（段階2）。制約条件が「なし」・テンプレートのままの CR は、案のファイルの「REQ の制約条件との関係」が「REQ に制約条件なし」になるだけで、動きは変わらない。change・new の CR でも、人が REQ に書いた制約条件は方式の制約として効くようになる。`ARCH_TEMPLATE_PATHS`・`ARCH_CALL_SHARED`・`ARCH_RULES` の定義を `--detail` の分岐の前に移すのは定義の位置だけで、`--from-step-c` を含む他の経路の手順は変わらない（`--detail` は、今は書かれていなかった前提が明示される）。`req-section` が失敗しても ⚠️ で続けるので、工程5 の入り口で止まらない。渡るのは「6. 制約条件」の本文だけで、記入ガイドのとおり制約を別のファイルに置いた CR では、方式検討にそのファイルの名前だけが渡る（中身は渡らない。DSN のレビューも REQ から参照されたファイルは受け取らない）。defect の「対策の方向性」は本文に書かれる（3.9）ので、このプランの目的には足りる |
| `/xddp-review arch`・`/xddp-sync-design` | DSN のレビューの参照に REQ が加わる（段階2。`req-section` が空でないときだけ）。工程5 の中のレビューと同じく方向性を見るようになる |
| `/xddp-abort`・`/xddp-close` | 一時的な変更の一覧（段階1）、不具合事例（段階3） |
| `/xddp-abort`・`/xddp-01-init`（引き継ぎ） | `/xddp-01-req-assist` から Skill ツールで入れ子に呼ばれる（3.3「引き継ぎ」）。どちらのスキルも変えず、今の引数（`/xddp-abort` の `{CR}, {理由}`、`/xddp-01-init` の3つ目の引数と `--mode`）で呼ぶ。どちらかの引数・確認の手順を変えるときは、この呼び出しも確かめる |
| `xddp_req_assist.py` | `info` のキーの追加・削除（`DETAIL_DIR`）、サブコマンドの追加。`DETAIL_DIR` を使う呼び出し元は `xddp-01-req-assist/SKILL.md`・調査エージェント・下書きエージェントだけ（2026-12-06、grep で確認） |
| `xddp_vcs.py` | `changed-files`・`head`・`other-ref-files` の追加（既存のサブコマンドは変えない） |
| `/xddp-review` | 種別 `rca` の追加（CR 番号の後に置く語が1つ増える。CR 名の禁止リストに足す）。`rca` だけ `NEXT_DOCUMENT_TYPE` を `state` で決める（他の種別の「## 1a」の決め方は変えない） |
| `xddp_review_brief.py` | 工程1 の `refs/`・試行のフォルダを対象外にする（他の工程は変わらない） |
| 工程2〜4 | 変わらない。ただし片付けていない一時的な変更が母体に残ると、工程4 は変更の入ったコードを読み、工程7 は作業ツリーが dirty で止まる。Step 6 の ⚠️ と progress.md の備考で知らせる |

### 4.2. 影響する工程

工程1（`defect` の CR）、工程5（全開発モード。段階2）、CR のクローズ・中止（段階1・3）。

### 4.3. 要確認事項（実装時に確かめる）

- `REPOS:` のキーの予約名を検査するスクリプトがあるか（`cross` は `xddp.config.md` テンプレートの注記と CLAUDE.md にだけあることを確かめた。2026-12-06、`xddp-common/scripts/` の grep）。あれば `defect-cases` を足す。`docs_layout.py` や他のスクリプトに `{DOCS}` の下のフォルダを列挙して repo とみなす処理があれば、`defect-cases` を除く
- `xddp-close` の Step C3.6 の knowledge エージェントが `constraints.md` を書く場所（`{DOCS}` の下か）と、RCA を入力に持つか（持たなければ、事例からの参照が空になるだけで、このプランでは足さない）
- 会話が要約された後に dialogue.md を読み直すことが実際に効くか（smoke で確かめる。効かなければ SKILL.md に要点を残す）
- `REFERENCE_DOCS_READABLE` の 2000 行の目安が、Read の1回の上限と合っているか
- `handoff-note` が見出しで節を取り出すとき、`md_sections`（3.10 と同じ）の `find_section` で RCA・DEF の見出しを見つけられるか（見出しの番号の付け方がテンプレートと合うか）
- 工程2以降のスキル・エージェントが `DEVELOPMENT_MODE` の `defect` を `change` と同じに扱うこと（「仕様を変えて直す」を `defect` のまま進めるため。`xddp-spec-writer-agent.md` は同じに扱うことを確かめた。2026-12-11。他の `DEVELOPMENT_MODE` を読むファイルは実装時に grep で確かめ、`defect` だけ違う扱いがあれば、それが仕様の変更の CR でも合うかを見る）

### 4.4. 後方互換性

保証しない（CLAUDE.md「後方互換性ポリシー」）。今の形式の `RCA-{CR}.md`・`rca/` がある CR は「見立てから」やり直す。`req-assist/` 直下に置いた参照資料は `refs/` に移す（`info` の ⚠️ で知らせる）。

### 4.5. 一時的な変更の検出の限界

- 調査の開始時（`baseline`）に既に変更のあったファイルは、`changes` の3つの一覧から外れる。そこに試行で台帳に書かずに足した変更は検出できない（件数 `baseline_changed` を一覧に添えて知らせる。3.7）。
- 台帳に無い変更（`unrecorded`）は作業ツリーだけを見る。台帳に書かずに入れた変更がコミットされると（`git commit -a` で他の作業と一緒に入った等）検出できない。コミットの差分を使うと、baseline の後に取り込んだ他の人のコミットがすべて入るため使わない。
- 台帳の行の照合はコミットの差分も見るため、baseline の後に取り込んだ他の人のコミットが同じファイルを変えていると、`not_cleaned` に出る（誤検出）・`maybe_cleaned` に出ない（見落とし）ことがある。
- 照合できない repo（baseline が無い・baseline のときとブランチが違う・baseline のコミットが今の HEAD の祖先でない・他の ref のコミットの変更を取れない）は、台帳の行も作業ツリーの変更だけで照らし、`maybe_cleaned` の代わりに `unverified` を出す（`warnings` で知らせる。3.7）。
- 試行の変更を別のブランチにコミットして元のブランチに戻った・`git stash` で退避した場合は、他の ref のコミットの変更で見つけて `unverified` に出す。そのブランチを消した・2つ目以降の stash（`stash@{1}` 等）にある等、reflog にしか残らないコミットだけにある変更は検出できない。`maybe_cleaned` の案内に「別のブランチにコミットしていないかも確かめてください」を添える。
- 他の ref のコミットの変更には、baseline の後に他の人がほかのブランチに入れた変更も入る。台帳の行と同じファイルだと、片付けた行も `maybe_cleaned` でなく `unverified` に出る（安全側の誤検出）。
- `VCS_TYPE: none` の repo は台帳だけで示す。

### 4.6. コスト

2b・2d の会話はメインのセッションのトークンを使い、往復の回数に比例する。上限は置かず、人が止める。再実行のとき読む量は RCA §1〜§5・history の最後の整理より後・開いている試行に限る（3.5）。
Step 3 のレビューに history を渡すため、長い調査ではレビューの読む量が増える（1回だけ）。

---

## 5. 確認項目

- [ ] 段階ごとに `make test` 緑（refcheck・unittest。`validate` の新しい検査を含む）
- [ ] `state` の unittest: 3.6 の基本の状態（S0〜S6・SH・RQ）と重ねる条件の各行。§9 が欠けた・空の表で S5・S6 にならないこと。D-1 の「選択」による `stop_decided`・`stop_action`（「直さない」で `stop`、「仕様を変える（別の CR で）」で `handoff`、「直す」「仕様を変えて直す」で false・null）。決まった値でない選択で `warnings` と `decisions_answered: false`。「仕様を変えて直す」で S5・S6 になる。確定の印が付いたまま D-1 を決まった値でない文字列にすると S6・RQ にならない。「選択」欄の `` `直さない` ``（バッククォート付き）も `stop` と判定する
- [ ] `trials` の unittest: 3.7 の試行の状態の各行。`trial-new` の名前の検査（不正な名前で終了コード 1）と番号の続き、テンプレートを写して CR 番号・番号・目的を埋め、作った直後の状態が「準備済み」
- [ ] `changes` の unittest: `ledger`・`unrecorded`（baseline と台帳を除く）・`not_cleaned`・`maybe_cleaned`・`unverified`・`baseline_changed`・書式に合わない行・VCS なし・種別なし。試行の変更をコミットした（台帳「未」なら `ledger` に残り `maybe_cleaned` に出ない、台帳「済」なら `not_cleaned`）、コミットして後で戻した（出ない）、baseline の後に別の作者のコミットを取り込んだ（その変更は `unrecorded` に出ない）、台帳に無い変更をコミットした（`unrecorded` に出ない。4.5 の限界）、照合できない repo の条件それぞれ（baseline が無い、ブランチが違う・detached HEAD、baseline の head が今の HEAD の祖先でない、`other-ref-files` が失敗した）で、作業ツリーだけで照らし、`maybe_cleaned` が出ず `unverified` と `warnings` が出る。照合できる repo で、台帳「未」の試行の変更を別のブランチにコミットして元のブランチに戻った・`git stash` で退避したと、`maybe_cleaned` に出ず `unverified`（「別のブランチか stash のコミットにあります」）に出る。同じブランチでコミットして後で戻した（台帳「未」）と `maybe_cleaned` に出る
- [ ] `info` の unittest: `REFERENCE_DOCS` がサブフォルダを含み隠しファイルを除く、`READABLE`／`LARGE` の分け方、`DETAIL_FILES` が flow・history を除く、`TRIAL_FILES` が試行のフォルダの中を含まない、`DETAIL_DIR` が無い、直下の知らないファイルの ⚠️、`xddp.config.md` が無い・`REPOS` が空で `KNOWLEDGE` が空・`WARNINGS`・終了コード 0
- [ ] `baseline`（repo ごとの `head`・`branch`・`files`、既にあれば書き換えない。`HISTORY_FILE` が無ければテンプレートから作り〔`baseline-changes.json` があっても〕、あれば変えない）、`confirm`（§9 の確定の欄だけに印、他の欄を変えない、§9 がそろわない・答えが欠けると終了コード 1）、`clear-confirm`（§9 の確定の欄だけを空にし、他の欄を変えない）の unittest
- [ ] `state` の出力の unittest: `decisions_answered`（D-1 の「人の答え」が空なら false）、`conclusion_ready`（§9 の行が欠けると false）、`carryable_instructions`
- [ ] `state` の history の区切りの unittest: `## 見立てのやり直し` の後は前の記録を `untidied`・S3 の判定に数えない。2c の後（`## まとめ` の後に `## 方向性の検討の終わり` が無い）は答えが残っていても S4。S5・S6 から `## 調査の再開` を足して止めると S3、`## まとめのやり直し` を足して止めると S3、`## 方向性の検討の再開` を足して止めると S4。`## 見立てのやり直し` の後に区分 `AI` の引き継ぎの記録だけがあると S2・`untidied` は false。§9 のすべての「確定」欄に印があっても、最後の `## まとめのやり直し`・`## 調査の再開`・`## 方向性の検討の再開` の後に区切りが足りず 2d を終えていなければ S6 にならない。見出しを `（` の前の完全一致で見分ける（`## まとめのやり直し` を `## まとめ` と数えない）。整理の区切りは `## 整理 #1`・`## 整理 #2` のどちらも整理と見分け、`history_next_tidy` が最後の番号 + 1（整理が無ければ 1）になり、番号の重複・飛びで `warnings`。`stop_decided` のときの選択肢。種別の無い CR で `KIND: null`・終了コード 0。history が無いと記録 0 件・`untidied: false`・`history_next_entry: 1`。`baseline` が作った直後の history（テンプレートの写し。`>` の行の中の例は数えない）も記録 0 件・RCA があれば S2・`untidied: false`・`history_next_entry: 1`
- [ ] `info` の `REFERENCE_DOCS_READABLE` の文字数の上限（2000 行以下でも 20,000 文字を超えれば `LARGE`）
- [ ] `handoff-note` の unittest: 出どころごとの見出しと1段下げた節、写す節・行（D-2 の「案」と「人の答え」）と順序、写さない節が入らない、`E-{n}` に history の場所、flow・詳細・試行・`refs/` への相対の参照の書き換え、定義の `file`・`source_label` を使う、節が無いときの `missing`、D-2 の「人の答え」が空のとき（「案」があっても）の `empty_rows` とファイルを作らないこと、既にあるときの `exists` と `--force`、`--cr-path` の親に `{新しい CR}/` があるときの `new_cr_exists` と作らないこと（`exists` と両方 true のときも `new_cr_exists` が立つ）、種別の無い CR で終了コード 1
- [ ] `validate` の unittest: `stop_decision.handoff`（欠け、`development_mode` が `VALID_DEVELOPMENT_MODES` に無い、`file` が `FILE_RE` に合わない・`{CR}` を含まない、`source_label`・`abort_reason` が空、テンプレートに無い節・行で誤り）、`stop_decision` の `continue_answers`・`handoff_answer`（欠け・型の誤り・空の `continue_answers`・値の重複・報告のテンプレートにコードスパンとして無い値で誤り〔「直す」だけを消したテンプレートでも誤りになる〕。`continue_answers` の要素数によらない）。既存の `info` のテスト（`STOP_DECISION` を `{"item", "stop_answer"}` と完全一致で比べている）を新しい定義に合わせる、`detail_dir` を外した `REPORT_KEYS`、`report` のテンプレートの実在、`expand()` が `*_template` を絶対パスにする、3.4・3.9 の最終形の `ASSIST_AGENT_KEYS`・`DRAFT_AGENT_KEYS`（エージェント定義の Inputs と両方向で一致: 契約のキーが Inputs に無い・Inputs に宣言され契約に無いキー〔`DETAIL_DIR`・`REFERENCE_DOCS` の残り等〕のどちらも誤り）、段階3で `case` キー（`case` が無い定義も通る、`case` の中身の誤り、知らないキーは今までどおり誤り）
- [ ] `check-draft` の unittest: 「6. 制約条件」の「対策の方向性」の欠け
- [ ] `docs_layout.py` の unittest: `module_catalog_file` が `{DOCS}/{repo}/module-catalog.md` を返す（段階1）。段階3で defect-cases のパスの関数
- [ ] `xddp_vcs.py changed-files` の unittest: 変更・追加・未追跡のフォルダの中のファイル、名前の変更、`--ignore-path`、`--since`（コミット済みの変更を含む、戻した変更は出ない、無い rev で終了コード 2）、`none`。`head` の unittest（コミットあり・コミットなし・`none`、`branch` がブランチ名・detached HEAD で null、`--is-ancestor-of-head` の true・false・無い rev）。`other-ref-files` の unittest（別のブランチのコミット、`git stash` のコミット〔ステージしていない追跡済みのファイルの変更〕、`git stash -u` のコミット〔未追跡のファイルが出て、変えていない追跡済みのファイルは出ない〕、別のブランチのマージコミットだけで変わったファイルを含む、今の HEAD からたどれるコミットと `{rev}` より前のコミットの変更を含まない、`--ignore-path`、無い rev で終了コード 2、`none` は空）
- [ ] `xddp_review_brief.py` の unittest: 3.11 の表の各行
- [ ] 段階2: `req-section` の unittest（節あり・節なし・「なし」だけ・テンプレートのまま〔引用・プレースホルダーの箇条・`---` だけ〕で空、REQ が無いと `empty: true` と `warnings`・終了コード 0）
- [ ] 段階3: `case-search`（手がかりの取り出しと照合）、`case-params`（`params` のキーが `CASE_AGENT_KEYS` とちょうど同じ、`agent` が定義の値、状態ごとの `CASE_STATUS`・`DSN_FILES`・`TRS_FILES`、種別なしで `CASE_FILE: null`）、`validate`（`CASE_AGENT_KEYS` ⊆ `ASSIST_AGENT_KEYS`）、`case-promote`（メタデータの欠けで終了コード 1、索引の作り直し、`{DOCS}` が無いときの ⚠️）
- [ ] refcheck 検査I の warning（`## Step 2: Investigate`・`### Investigation Method (MODE=create)` 等）を確かめ、残った参照を直す。検査H（調査エージェントの定義に宛先ルーティング表のパスを書いていない。3.12）が緑
- [ ] 手動の確認（smoke はユーザーが実施）。プロセス文書 7. の例の流れに加えて:
  - (a) 2b で AI がログを足してビルドし「今日はここまで」→ 再実行 → 状況の要約と「T-{n} の結果は出ましたか」
  - (b) 整理せずにセッションを閉じる → 再実行で先に整理される
  - (c) 確定した仮説が無いまま「まとめて」→ 続けるか保留かを尋ねられる。「確定。まとめて」なら 2c に進む
  - (d) 保留 → DEF に情報を足して再実行 → SH から調査の続き → §6 が戻り、仮説を確定して 2c に進める
  - (e) 2d で「直さない」を選ぶ → `/xddp-abort` の案内、AI レビューは走らない
  - (e2) 2b で「仕様どおり」を確定 → 2d で「仕様を変える（別の CR で）」を選ぶ → D-3〜D-5 を尋ねず、引き継ぎを AI が行うかを尋ねられる → 了解すると、新しい CR の番号とタイトル（空白を含むタイトルで試す）を尋ねられ、引き継ぎファイルができ、入れ子の `/xddp-abort` の確認に答えた後、入れ子の `/xddp-01-init` が新しい CR（`change`）を作り、引き継ぎファイルが `01_requirements/` に写り REQ に `**参照:**` が入る。対話の画面と実運用のモデルで確かめる。`/xddp-abort` でキャンセルすると新しい CR は作られない。既にある CR の番号を答えると、中止の前に別の番号を尋ねられる。`/xddp-01-init` をやめると、そのコマンドが埋めて示される。「自分で行う」を選ぶと、引き継ぎファイルだけができ、2つのコマンドが埋めて示される
  - (e3) 2d で「仕様を変えて直す」を選ぶ → D-3〜D-5 → Step 3〜5 → REQ の 1.1 に仕様どおりであることが、3. に変える前と変えた後の仕様が書かれる
  - (f) Step 4 で「検討に戻る」、または S6 の Step 0.5 から「検討に戻る」→ 確定の印が外れ、2d で答えのある項目が「このまま／答え直す」で尋ねられる。答えを変え、「この答えで終える」→「ここで止める」と進むと、再実行で S5 になる。終えずに止めると S4 になる
  - (g) 「見立てから」やり直しても history・試行が残り、試行の番号が続く
  - (h) `/xddp-abort` で一時的な変更の一覧が出る（`VCS_TYPE: none` でも台帳が出る）。試行の変更をコミットしても一覧に残る
  - (i) 調査を2つのセッションに分けて Step 4 まで進めると、レビューブリーフに1つ目のセッションで作った flow・試行も出る
  - (i2) 2b で途中のレビューを頼む → `/xddp-review {CR} rca` が案内され、実行すると §6〜§9 を指摘せず次工程受け取り可否の節も無いレビューが `rca-review-manual.md` に出る。レビューの後の案内が `/xddp-revise` ではなく再実行・直接編集を示す
  - (i4) 2c で `conclude` が §9 をそろえられなかった（§9 の行を手で消して試す）→ `## まとめ` が足されず、欠けが示されて「まとめをやり直す／調査に戻る」を尋ねられる
  - (i5) 2d で5項目に答え、「この答えで終える」→「ここで止める」→ 再実行で S5（「レビューから」）が出る。答えがそろう前に止めると S4
  - (i6) 「見立てから」で §3 の人の指示が一覧で示され、引き継いだ指示が新しい §3 に元の `E-{n}` で残る
  - (i9) Step 5 の下書きで、D-5 の答え（対策の確認）が REQ 4.2 に、確かめたいことごとの `####` 小見出しで書かれる（工程9 の `tsp_req_coverage.py` の照合の単位になる。3.15）
  - (i7) Step 3 で D-3 の人の答えがあいまいなとき、次工程受け取り可否が ⚠️「Step 4 で人に示す」になり、ループが最大回数まで回らない。Step 4 の一覧に出る
  - (f2) S5 から「調査に戻る」で 2b に入り、原因を変えて止める → 再実行で S3 になり、「レビューから」が出ない
  - (i3) Step 4 のゲートで §9 を直接直す → 最終レビューの後に確定を尋ねられ、確定の印はその後に付く。ゲートで §9 の人の答えを消すと、`confirm` が失敗し、確定せずに「検討に戻る／調査に戻る」を尋ねられる
  - (i8) S4（2d の前、および 2d の途中で止めて §8 は書いたが §9 の答えが一部空）で `/xddp-review {CR} rca` → 次工程受け取り可否の節が無く、§9 の空の人の答えを指摘しない
  - (j) 段階2: REQ に「対策の方向性」がある CR の工程5 で、各案の「REQ の制約条件との関係」が書かれ、外れる案が「方向性を外れる案」に書かれ、DSN のレビュー（Primary・Cross）が方向性を見る。`--detail` でも `REQ_CONSTRAINTS` が渡る。`/xddp-review {CR} arch`（cross を含む）と `/xddp-sync-design` の後のレビューでも REQ が参照に入る。REQ が無い CR では ⚠️ が出て工程5 は止まらない
  - (k) 段階3: 保留で事例が示され、「昇格する」で `{DOCS}/defect-cases/` と索引ができる
- [ ] CLAUDE.md・README.md・ADR の記述と整合
- [ ] 特定ドメインへの偏りがないか（観測・再現の例示が複数ドメインを並べているか）
- [ ] 実行時ファイルにプラン参照・変更履歴を書いていないか（refcheck 検査F）

---

## 6. レビュー

AIレビュー結果: [plans/review/PLAN-20261206-defect-investigation-dialogue-review.md](review/PLAN-20261206-defect-investigation-dialogue-review.md)

---

## 7. 承認

| 項目 | 内容 |
|---|---|
| 承認者 | tsuna44 |
| 承認日 | 2026-12-11 |
| 備考 | |
