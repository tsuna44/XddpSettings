# XDDP ツール分析レポート（2026-08-10）

> **目的:** AI 支援ソフトウェア開発ツールとしての XddpSettings の有用性・不足機能・不具合・改善点・トークン削減施策を、忖度なく分析する。
> **分析方法:** 全 SKILL.md（24 個・約 6,400 行）・全エージェント定義（17 個・約 3,200 行）・主要 Python スクリプト（9 本）・テンプレート群（約 4,900 行）・docs/・plans/・tools/harness/ を並列調査エージェント 3 系統で読了し、重要指摘を本セッションで grep 裏取りした。
> **検証レベル凡例:**
> - ✅ = 本レポート作成時に grep/Read で直接裏取り済み（行番号付き。2026-08-10 時点の行番号であり編集でずれる）
> - ● = 調査エージェントがファイル読了の上で報告（個別の行単位再確認はしていません）
> - **[対策済み YYYY-MM-DD]** = 原文の指摘後に追記した確認結果。原文（当時の指摘内容）はそのまま残し、後日 grep/Read で解消を直接確認できたものにのみ付記する
>
> 前回の自己分析 [xddp-ai-devtool-analysis-2026-07.md](xddp-ai-devtool-analysis-2026-07.md)（W1〜W11・P1〜P10）との重複は避け、解決状況の突き合わせのみ行う。
>
> **2026-08-22 追跡調査:** セクション3・4の全項目について現在のリポジトリ状態を grep/Read で再確認し、解消済みのものに **[対策済み 2026-08-22]** を追記した（原文は当時の指摘のまま保持）。結果概要: §4.1 の実在バグ 9 件は全件対策済み。§4.2 は CLAUDE.md/README の L4/L5 矛盾のみ対策済み（spec-driven-tools-comparison.md は依然乖離）。§3 は CR 規模テーラリング（quick profile）のみ対策済みで、他 9 件（git/CI 統合・工程8実ツール実行・全工程テレメトリ・CR 破棄フロー・並行 CR 制御・オンボーディング・baseline_docs ガード等）は未対策。§4.3（設計上の問題）は全件未対策。§2.2／§6#9 の ARTIFACT_LINK 全工程統一も `plans/PLAN-20260815-artifact-link-unification.md`（実装完了）で対策済みと追加確認した。
>
> **2026-08-23 追跡調査:** §4.3「保守メモがロジックを侵食」（`DESIGN_SPEC_PARAMS_BASE` 等）を `plans/PLAN-20260823-maintenance-memo-declutter.md`（実装完了）で対策済み。§4.3 の他項目（close-promote の LLM 転写・funcmap 二重集計・ツール権限過不足・close のスモーク対象外・編集履歴メタコメント残存）は本対応の範囲外で未対策のまま。
>
> **2026-09-06 追跡調査:** §3・§4.3・§5・§6 の残存「未対策」項目を grep/Read で再確認した。**新たに対策済みと確認できたもの:** (a) §3-2 git ブランチ/コミット統合＝`xddp_vcs.py`＋`ADR-0011` で実装済み、(b) §3-5 全工程テレメトリ＝`xddp_metrics.py`（`phase-start`/`record`）が `xddp-common/SKILL.md` 経由で全工程から間接利用される設計で実装済み、(c) §3-6 CR 中止・破棄フロー＝`xddp-abort` スキル新設で実装済み、(d) §4.3 close-promote の LLM 転写＝`promote.py` 化で解消、(e) §4.3 close のスモーク対象外＝`smoke_full.py` の `PHASE_LABELS`/`HARVEST_SINGLE_CHAIN` に `close` が追加され解消、(f) §5-2 specout-agent のモード分割＝`xddp-specout-agent.md`（217行）と `xddp-specout-document-agent.md`（775行）に分離済み、(g) §5-3 Review Loop の REFERENCE_FILES 削減＝`plans/PLAN-20260830-review-loop-reference-files-reduction.md` が実装完了、(h) §4.2 spec-driven-tools-comparison.md の乖離＝本レポートとは別に更新され現状（11主工程・27スキル等）に追随済み。**依然未対策と確認したもの:** CI 連携（`.github/workflows/` なし）・工程8の実ツール実行（lint/build/typecheck 記述なし）・並行 CR の真の同時実行ロック（`xddp-11-specs` の「逐次実行を推奨」文言は残存。ただし `xddp-close` 側に git diff ベースの並行昇格衝突検出は存在＝部分対応）・工程2〜6 の中断再開手順不均一（specout のみ手厚い）・オンボーディング用語集・baseline_docs 直接編集の一般ガード（`xddp-close` にあるのは並行 CR 昇格の衝突検出のみで人の直接編集全般の検出ではない）・funcmap 集計の重複実装（生成の二重化は解消したが reviewer 側の独立再集計は意図的に残存）・`xddp-architect-agent.md:121` の編集履歴メタコメント。詳細は各節の該当箇所に個別追記した。
>
> **2026-09-13 追跡調査:** §4.3「funcmap 集計の重複実装」（2026-09-06 時点で唯一残っていた「生成側1箇所＋検証側1箇所の独立再集計」）を `plans/PLAN-20260913-funcmap-count-script.md`（実装完了）で対策済み。詳細は該当箇所（本節の funcmap 項目）を参照。
>
> **2026-09-21 追跡調査:** `plans/PLAN-20260913-skill-token-reduction.md`（実装完了）により、本節 §5 の未対策項目のうち複数が解消した。(a) §5-6「Load Config へのキー追加」＝キー列挙だけでなく**パース処理自体**を `xddp_config.py`（291行・標準ライブラリのみ）へスクリプト化し、`## Load Config` を100→20行に縮小、(b) §5-8「保守メモ・設計根拠の ADR 追い出し」＝対象をデプロイ対象全体（`ClaudeCode/.claude/skills/`・`agents/`）へ拡大し、CLAUDE.md にルール新設＋`refcheck.py` 検査F（PLAN参照・「旧Step」記述を機械検出）で再発防止、(c) §5 に存在しなかった「`xddp-common/SKILL.md`（1,002行）のセクション分割」を新規実施＝直接参照ファイル数 ≥9 の6セクションのみ本体残置（243行）、残り18セクションを `xddp-common/procedures/` へ1ファイル1プロシージャで分割し `refcheck.py` 検査G（索引とファイル集合の整合）で回帰を防止（設計根拠: `docs/adr/ADR-0016-common-procedures-split.md`）。あわせて `xddp-specout-document-agent.md`「## Content Requirements」とテンプレート（`04_specout-summary-template.md`／`04_specout-module-template.md`）の二重定義を解消（110→66行。テンプレート側の欠落だった §4.6/§4.7 データアクセスマトリクス・データモデルも新規追記）。詳細は §5 の該当行・下記追記を参照。`make smoke-full` による実LLM動作確認は当該プラン内で未実施（同プランの実装メモ参照）。

---

## 0. 総評（忖度なし）

**specout（工程4a）は競合ツールに類例のない水準に到達している。一方、リポジトリ全体は「specout という 1 工程の研究プロジェクト」に最適化されつつあり、プロセスツールとしての完全性側の負債（小規模 CR パス不在・git/CI 統合ゼロ・close の検証不能・参照整合バグ）が無計画のまま積み上がっている。**

- 過去分析の最優先提言（P1 スクリプト化・P2 テストハーネス）を 1 ヶ月で実装し切った実行力は本物。ADR-0008〜0010 に見る「等価性を fixture で保証してから縮退・並列化する」進め方は模範的。
- しかし `ClaudeCode/.claude/**/*.md` の総量は 7 月時点の約 9,700 行から **約 15,000 行へ 5 割増**（● wc -l 実測）。スクリプト化で LLM の実行責務は減ったが、**読ませる量は増え続けており、過去分析が警告した「規則積み増し→コンテキスト税増」の成長様式自体は止まっていない**。
- plans/ には承認待ち 7 本・草案 2 本が滞留し、実装完了しているのは specout 性能系のみ。W3（軽量パス）・W7（テレメトリ）・W8（工程8実ツール）は**指摘から 1 ヶ月経過して plans/ にすら載っていない**。
- 参照整合の実在バグが複数残っている（§4）。`make lint`（refcheck）は apply 見出し・subagent 契約は検査するが、**設定キーの契約（Load Config の Output と各スキルの reuse 宣言の一致）とセクション番号参照はスコープ外**であり、そこにバグが集中している。

---

## 1. 良い点（維持すべき差別化要素）

1. **specout の三層防御設計** ●: `specout_bfs.py`（帳簿完全スクリプト化・fail-loud ガード）＋ `merge_classification.py`（コミット前全数検証）＋ `specout_verify_counts.py`（書き出されたログテキストの独立再突合）。影響範囲調査の機械化は spec-kit / OpenSpec / cc-sdd / spec-workflow-mcp のいずれも持たない。
2. **人レビューゲートの CHANGED 機械判定** ●（`xddp_gate_snapshot.py`）: LLM の自己申告に頼らない差分検出。レビューブリーフ自動生成（`xddp_review_brief.py`）も人レビュー体験として競合優位。
3. **サブエージェントの越権を構造で防ぐ入出力契約** ●: chd-sync の `.pending` ステージング、close 系の「人への確認をエージェント内で行わない」統一契約、classifier の最小権限（Read/Grep/Write）＋「時計を持たせない」設計。
4. **プロンプトキャッシュを意識した並列 classifier 設計** ●（`xddp-04-specout/SKILL.md` 波ループ）: プレフィクスをバイト同一に保ち初回バッチでキャッシュ書き込みを先行させる指示は、実効的なコスト最適化として珍しい。
5. **UR/SR/SP 多層トレーサビリティ＋機械照合**（`chd_sp_coverage.py`・artifact_lint L1〜L13）と、`source: ai-inferred` 等による AI 不確実性の構造的開示。

---

## 2. 機能は十分か？ — 工程網羅性は高いが、受け渡しに断絶がある

要求→分析→CRS→specout→方式→設計→実装→静的検証→テスト設計→テスト実行→最新仕様書→クローズの直列フローに欠番はなく、差し戻し経路（工程7 の設計エラー分岐、工程10 の CHD/CRS 変更提案分岐）も定義済み。ただし以下の断絶がある。

### 2.1 設定キーの契約不一致（参照切れ・実在）

- ✅ **`SPECOUT_HIT_FILTER` の契約欠落**: `xddp-04-specout/SKILL.md:45` は「lookup done in xddp-common『## CR Resolution』; reuse … SPECOUT_HIT_FILTER」と宣言するが、`xddp-common/SKILL.md` の「## Load Config」には同キーが存在しない（grep で 0 件）。テンプレート `xddp-01-init/templates/xddp.config.md:200` にはキーがあるため、実行時に LLM が未定義変数をデフォルト値で埋めるか幻覚するかは不定。
- ✅ **`xddp-06-design/SKILL.md:122`**: 「Read `{CR_PATH}/xddp.config.md` lookup already done in CR Resolution」— config の実体は `{WORKSPACE_ROOT}/xddp.config.md` であり `{CR_PATH}` 配下には存在しない。かつ `DESIGN_MAX_SP_PER_FILE`・`DESIGN_MAX_SYMBOLS_PER_FILE` は Load Config バンドル外で「lookup 済み」も成立していない。
- ● `xddp-09-test` の `TEST_FRAMEWORK_REPOS` も同様にバンドル外で、どのファイルをいつ読むのか未指示。
- ● `xddp-test-writer-agent.md` は「`MIN_COVERAGE` の cwd 自己読みは絶対にしない」と明記した直後の「Load Project Config」節で `TEST_FRAMEWORK` 等 4 キーを cwd 自己読みさせており、同一ファイル内でポリシーが矛盾。

### 2.2 進捗・成果物追跡の退化

- ✅ **ARTIFACT_LINK を設定するスキルは 3 つのみ**（`xddp-02-analysis`・`xddp-06-design`・`xddp-common` の定義部。grep 実測）。`xddp-03-req`・`04.specout`・`05.arch`・`07.code`・`09.test` 等は完了時に成果物リンクを渡さないため、`xddp-status` の「Artifact checklist」（リンク有無で ✅/⬜ 判定）は**大半の完了工程を ⬜ と表示する**。
  **[対策済み 2026-08-22]** `plans/PLAN-20260815-artifact-link-unification.md`（ステータス: 実装完了）で工程3・4a・4b・5・6a・7・8・9・10a・10c・11 に ARTIFACT_LINK 付与を追加し、既存4行の壊れた値（生パス文字列・相対パス起点誤り）も修正済み。`xddp-status/SKILL.md` にも生パス文字列を ⬜ 判定する第3規則を追加。grep実測で `ARTIFACT_LINK:` 使用箇所が10ファイル19行に拡大していることを確認（10b＝不具合修正は固有成果物を持たないため意図的に対象外、➖表示で区別）。
- ● `⏸`（カバレッジ未達中断）が CR Resolution の「in progress」判定（🔄/👀/🔁）に含まれず、複数 CR 環境で中断中 CR が自動検出されない。

### 2.3 cross 成果物の修正経路欠落

- ● `xddp-04-specout` は cross SPO に対し `/xddp-revise {CR} specout` を案内するが、`xddp-revise` の解決テーブルは `{repo}/SPO-{CR}.md` のみで cross のファイル名（`SPO-{CR}-cross.md`）を解決できない。cross DSN/CHD/TSP も同様に revise 対象外。案内と実装の矛盾。

---

## 3. AI 支援開発ツールとして不足している機能

優先度順。上 3 つは「XDDP プロセスの外で発生する現実」への対応であり、欠けている限り**ツール外での修正→知識ベース腐敗**という破綻シナリオ（前回分析 W3）が生き続ける。

| # | 不足機能 | 内容 | 状態 |
|---|---|---|---|
| 1 | **CR 規模テーラリング（軽量パス）** | 1 行修正にも 12 工程が強制される。`PROFILE: quick`（工程 2+3 統合・4 簡略・5 省略等）に相当する仕組みが皆無（grep 実測 0 件）。前回分析 W3・spec-driven-tools-comparison §8 で「優先度: 高」とされて 3 ヶ月未着手、**plans/ にも載っていない** | **[対策済み 2026-08-22]** `CR_PROFILE`（`full`/`quick`）が `CLAUDE.md` に定義され、`ClaudeCode/.claude/skills/xddp-set-profile/SKILL.md` を新設。`xddp-01-init`・`xddp-02-analysis`・`xddp-03-req`・`xddp-04-specout`・`xddp-05-arch`・`xddp-06-design`・`xddp-09-test` 各 SKILL.md に quick 分岐を確認（grep） |
| 2 | **git ブランチ/コミット統合** | 工程 7 でコードを書くのにブランチ作成・コミット・PR の指示がどのスキルにもない ●。CR 単位ブランチ、工程完了時コミット、差し戻し時のコード巻き戻し（工程 10 で test-runner が当てた修正の取り消し）が未定義 | **[対策済み 2026-09-06]** `xddp-common/scripts/xddp_vcs.py` に `git_detect`(L46)/`git_branch`(L105)/`git_commit`(L166)/`git_revert`(L184)/`git_status`(L205) を実装済み。`xddp-07-code/SKILL.md:43,55,242`・`xddp-close/SKILL.md:44` から呼び出し確認。設計根拠 `docs/adr/ADR-0011-vcs-abstraction.md` も存在。CLAUDE.md の `VCS_TYPE`/`VCS_AUTO_BRANCH`/`VCS_COMMIT_ON_STEP` 設定と整合 |
| 3 | **CI 連携** | `.github/` には copilot-instructions のみ。(a) ツール自身: `make test` が数秒・0 トークンなのに GitHub Actions がない。(b) 利用者側: 工程 8/10 が既存 CI パイプラインの結果を取り込む口がない | 計画なし（未対策）: `.github/` は `copilot-instructions.md`・`instructions/mermaid.instructions.md` のみで、`.github/workflows/` は依然存在しない（2026-08-22 実測） |
| 4 | **工程 8 の実ツール実行**（前回 W8） | lint・ビルド・型検査を実行する記述が `xddp-07-code`/`xddp-08-verify` にない ●。LLM の目視レビューだけで「静的検証」を名乗っている | 計画なし（未対策・2026-08-22 grep 再確認） |
| 5 | **全工程テレメトリ**（前回 W7） | metrics は specout の per-wave `metrics.jsonl` のみ。工程別トークンコスト・レビュー指摘的中率・ラウンド数の計測がなく、「AI レビュー 3 ラウンドは 2 ラウンドより良いのか」を検証する術がない | **[対策済み 2026-09-06]** `xddp-common/scripts/xddp_metrics.py` に `phase-start`（L120）・`record`（L125）サブコマンドを実装済み。`xddp-common/SKILL.md` の共通ロジック（`## Snapshot Phase Baseline`〜`## Progress Update`／`## Review Loop`／`## Invoke Reviewer`）経由で全工程から間接的に利用される設計であり、specout 限定ではなくなった（CLAUDE.md のファイル構成表にも記載）。ただし実 LLM トークン数はライブ実行中は取得不可能なため対象外（`smoke_full.py` の校正ラン専用）という制約は残る |
| 6 | **CR の中止・破棄フロー** | `xddp-close` は正常完了専用。`xddp-11-specs` は AI_INDEX を close 前に先行更新するため、CR 破棄で索引に幽霊エントリが残る ● | **[対策済み 2026-09-06]** `xddp-abort/SKILL.md`（146行）を新設し、理由記録・`xddp_progress.py check-in-progress` によるガード・VCS 後片付け案内を実装（CR は再開しない前提の終端操作として `CLAUDE.md` にも記載）。ただし `xddp-11-specs` が先行更新した AI_INDEX エントリを中止時に明示的に巻き戻す連携は確認できず、幽霊エントリ対策としては部分実装にとどまる |
| 7 | **並行 CR の競合制御** | 「逐次実行を推奨」の注意書きのみで、ロック・機械検出なし（`xddp-11-specs` 自身が implementation comment で自認 ●）。MEMORY 上も複数セッション同時運用が現実に起きている | 部分対策（2026-09-06 再確認）: `xddp-11-specs/SKILL.md:138-139,377,573` の「逐次実行を推奨…将来的なロック機構は improvement-backlog に記録する（今回スコープ外）」は文言も行番号も 2026-08-22 時点からほぼ同一で、真の同時実行ロックは依然なし。ただし `xddp-close/SKILL.md`（Step C0-4）に、`DOCS` 側 `git pull` で取り込まれた他 CR の並行昇格差分を `git diff` で検出し人に A/B 選択させる**クローズ時点の衝突検出**が新設されている（実行中の同時書き込み防止ではなく、事後の衝突検知にとどまる） |
| 8 | **中断再開の工程間不均一** | specout は `bfs-state.json` で厳密再開できるが、工程 2〜6 のレビュー・ループ途中や Gate 待ちで中断した場合の再開・再実行時の上書き/差分更新方針が未規定 ● | 未対策（2026-09-06 再確認）: 工程2(analysis)・3(req)・5(arch)・6(design) の SKILL.md に「再開」「上書き」に関する記述は grep で 0 件のまま。工程4(specout) のみ `SKILL.md:175,176,208-267` に bfs-state.json 復元手順があり、依然不均一 |
| 9 | **オンボーディング** | チュートリアル・用語集・USDM/XDDP 前提知識の説明が README にない。約 10 種の成果物略称（ANA/CRS/SPO/DSN/CHD/TSP/TRS/TM…）に一覧ページがない ● | 未対策（2026-09-06 再確認）: README.md に用語集・チュートリアルの専用セクションは見当たらず、略称は各コマンド説明行に散発するのみ。`xddp-update-knowledge` の `glossary` 種別はプロジェクト運用中の用語登録機能であり、ツール自体のオンボーディング用語集とは別物 |
| 10 | **baseline_docs 直接編集の消失ガード** | document-flow §7-3 が footgun を誠実に文書化しているが文書化止まり。close 時 upsert 前の非マスター側差分検出で機械ガード可能 ● | 部分対策（2026-09-06 再確認）: `xddp-close/scripts/promote.py` に人の直接編集全般を検出する diff ガードは無いが、Step C0-4 に「他 CR の並行昇格」を対象にした `git diff` ベースの衝突検出は実装済み（対象が並行 CR 昇格に限られ、baseline_docs への人手直接編集一般はガード対象外のまま） |

なお、**不具合修正フロー・別機種移植・CR 非依存母体調査**は plans/（PLAN-20260808-cr-mode-and-defect-flow ほか）で計画済みであり方向性は正しい。問題は承認待ち 7 本・草案 2 本の滞留で、リソースが specout 局所最適に吸われていること。
**[対策済み 2026-09-06]** CR 非依存母体調査は `xddp-survey` スキル新設で実装済み（`{XDDP_DIR}/survey/` に調査結果を出力し人の選択で knowledge/specs へ昇格）。関連して `xddp-codemap`（モジュールカタログ生成）・`xddp-sync-design`（コード→DSN 再生成）も新設され、CLAUDE.md のステップ番号体系表に記載済み。初期導入プランの現物は `plans/` に残っておらず削除経緯は未確認だが、スキル自体の実装は grep/ls で確認できた。

---

## 4. 改善すべき点（不具合・設計問題）

### 4.1 実在バグ（修正推奨・優先度順）

**→ 以下 9 件は 2026-08-22 時点で全件、修正が入っていることを grep/Read で直接確認した（各項目末尾の追記を参照）。**

1. ✅ **CHD セクション番号の参照ドリフト**: CHD テンプレートの実体は §5=データ設計（`06_change-design-document-template.md:147`）・§6=インタフェース設計（`:175`）・§7=確認項目（`:186`）。しかし `xddp-verifier-agent.md:37` は「確認項目チェックリスト (from CHD Section 6)」、`xddp-reviewer.md:142` は「Every 確認項目 in CHD Section 6」と旧番号を参照。**検証者・レビュアーが確認項目の網羅チェックを誤ったセクション（インタフェース設計）に対して行い空振りする**実害級。リポジトリ自身の「相互参照のルール」（行番号禁止）の精神どおり、セクション番号でなく見出し名参照へ統一すべき。
   **[対策済み 2026-08-22]** `xddp-verifier-agent.md:37`「CHD Section 7 確認項目（テスト観点）」・`:67`「CHD Section 6」、`xddp-reviewer.md:145`「Section 6（インタフェース設計）」・`:149`「CHD Section 7（確認項目（テスト観点）」に修正済み。テンプレート実体（§6/§7）と一致。
2. ✅ **`artifact_lint.py:213-214` の Mermaid 点線エッジ誤検出**: `if "->" in line and "-->" not in line` のため、正当な `-.->` を「エッジ記法破損」と誤報する。`xddp-reviewer.md` は「LINT_RESULTS の項目は confirmed finding として転記せよ」と指示しているため、**正しい図への偽指摘が自動的にレビュー指摘へ昇格し、Fixer が「修正」しにいく自走経路が成立している**。
   **[対策済み 2026-08-22]** `artifact_lint.py:213-214` は `if "->" in line and "-->" not in line and ".->" not in line:` に修正済み（`-.->`/`-..->`/`-. text .->` を正当な記法として除外する旨のコメント付き）。
3. ✅ **`crs_md2excel.py` が `- **仕様：**` フィールド非対応**（grep 0 件）: `DEVELOPMENT_MODE: new` の CRS（Before/After ではなく単一「仕様」記述）を Excel 化すると**仕様本文が丸ごと欠落する**。`artifact_lint.py` 側は対応済みで片落ち。
   **[対策済み 2026-08-22]** `crs_md2excel.py:406` に `spec: str = ""` フィールドを追加、`:578` で `('spec', ('仕様',))` パースに対応済み。
4. ✅ §2.1 の設定キー契約不一致（`SPECOUT_HIT_FILTER`・`DESIGN_MAX_SP_PER_FILE` 等）。
   **[対策済み 2026-08-22]** `xddp-common/SKILL.md` の「## Load Config」に `SPECOUT_HIT_FILTER`・`DESIGN_MAX_SP_PER_FILE`／`DESIGN_MAX_SYMBOLS_PER_FILE`・`TEST_FRAMEWORK`／`TEST_FRAMEWORK_REPOS` を追加済み。`xddp-06-design/SKILL.md:138` の `{CR_PATH}` 誤記も `{WORKSPACE_ROOT}/xddp.config.md` に修正済み。
5. ✅ **`specout_bfs.py escape_symbol` の語境界問題**: 先頭/末尾が非単語文字のシンボル（`$state`・`operator+` 等）では `\b` が境界を成立させず **grep が黙って 0 ヒット**になる。エージェント文書がまさに `$state`・`operator+` をエスケープ例に挙げているのに、その種のシンボルが波及探索から無音で欠落しうる。「安全側」が信条の specout で最も直すべき箇所。
   **[対策済み 2026-08-22]** `specout_bfs.py:227` に `_word_boundary(sym)` 関数を新設し、先頭・末尾が非単語文字の場合は当該側の `\b` を省略する実装に修正済み（無音 0 ヒットを防止）。
6. ● **`xddp-specout-agent.md` Phase 0 のエスケープ例が有害**: 「`List<A>` → `List\<A\>`」と例示するが `escape_symbol` の specials に `<>` は含まれず、GNU grep -E で `\<` は語境界メタ文字。例に従うと意味が変わる。バッチサイズも文書 100 / スクリプト 50 で乖離。
   **[対策済み 2026-08-22]** `xddp-specout-agent.md:111` の例示は「`_word_boundary` によって語境界が制御される（例: `List<A>` はそのまま `List<A>` として扱う）」に修正済み（誤ったエスケープ例は解消）。バッチサイズは `specout_bfs.py:791` で `batch_size = 20 if avg_len > 50 else 50` の動的決定に変更されており、固定値の記載自体が解消されている。
7. ● **`specout_bfs.py cmd_import`（checkpoint.md からの復元）が `confirmed_files`・`symbol_origin_map`・`classified_locations` を無警告で全損**する（md ビューに存在しないため）。復元不能である旨の警告出力がない。
   **[対策済み 2026-08-22]** `specout_bfs.py:1779-1789` で warnings リストを追加し、該当フィールドが初期化される旨を明示。discovery-log.md が存在する場合は「> ⚠️ import 警告:」として追記する処理も追加済み。
8. ● artifact_lint の小穴: L6 重複判定が new モード SP（after 空）を素通し／`_lint_ana` の `"/latest-specs/"` 先頭スラッシュ付き部分一致は相対パス表記を検出漏れ。
   **[対策済み 2026-08-22]** `artifact_lint.py:463-465` で「変更モードでは After、new モードでは仕様が本体」の spec_empty 判定を追加。`ANA_LATEST_SPECS_RE = re.compile(r"(^|/)latest-specs/")`（`:537`）で先頭一致・相対パス一致の両方を検出するよう修正済み。
9. ● `xddp-10-test-run` Step -1 の TSP 存在チェックが「全 repo 欠落」のみ検出し、一部 repo 欠落で存在しない TSP をエージェントに渡す。
   **[対策済み 2026-08-22]** `xddp-10-test-run/SKILL.md:35-39` で `AFFECTED_REPOS` を repo 単位にループし、存在しない repo を `MISSING_TSP_REPOS` に個別追加する構造に修正済み（一部 repo 欠落も検出可能）。

### 4.2 ドキュメントの乖離（信頼性の問題）

- ✅ **CLAUDE.md と README の矛盾**: CLAUDE.md「ハーネス実行」節は L4/L5 を「校正ラン完了後に有効化される」と未来形のまま。README は「校正済み・有効化済み（2026-07-26）」。CLAUDE.md の更新漏れ。
  **[対策済み 2026-08-22]** `CLAUDE.md:183-184`「`make smoke-full`（L4/L5）は...2026-07-26 に校正済み・有効化済みであり」に修正済み。README.md:91 の記述と一致。
- ✅ **document-flow.md が `bfs-state.json` を知らない**（checkpoint.md のみ記載）。→ 現状は `bfs-state.json` もファイル一覧に記載済み（役割の注記は引き続き補完可能）。
  **[対策済み 2026-08-22]** `docs/document-flow.md:250`「bfs-state.json （BFS 実行状態ファイル。中間ファイル）」で記載継続を再確認。
- ● **spec-driven-tools-comparison.md（2026-05-11）が現実と乖離**: 「15 工程・9 スキル」「✅ MULTI_REPO フラグ」（現行 CLAUDE.md は「廃止」と明記）。この文書を意思決定に使うのは危険。
  **未対策（2026-08-22 再確認）**: `docs/spec-driven-tools-comparison.md:3` は「最終更新: 2026-05-11」のまま、`:36`「15工程（厳格）」・`:40`「✅ MULTI_REPO フラグ」・`:128`「XDDP（15工程・9スキル）」も未更新で残存。CLAUDE.md の現行記述（CR_PROFILE・REPOS: 等）と乖離したまま。
  **[対策済み 2026-09-06]** 本レポートとは別に更新されたことを確認。`docs/spec-driven-tools-comparison.md:20`「XDDP | 15工程・9スキル | **11主工程／15詳細ステップ・27スキル・19エージェント**...前版の記述はスキル数・工程番号ともに古い」と明記され、旧記述を明示的に古いと注記した上で現行体系（CR_PROFILE・quick プロファイル・`DEVELOPMENT_MODE: new` 等）に整合させている。MULTI_REPOフラグの古い言及は同ファイル内でもう見当たらない。
- ● CLAUDE.md のファイル構成表セルに specout 仕様が数百語ベタ書きされ、事実上メンテ不能な密度。表のセルは仕様記述の置き場ではない。
  未対策（2026-09-06 再確認）: `CLAUDE.md:63`（`xddp-04-specout/scripts/` の行）は依然 `specout_bfs.py` の全機能説明を1セルに詰め込んだ長文のままで、むしろ ADR-0010 追記等で分量が増えている。
- **示唆:** これらはいずれも refcheck（L1/L3）の守備範囲外。**「docs/ の記述とスキル実体の整合」を検査する refcheck 検査 E の追加**が構造的な対策になる。

### 4.3 設計上の問題

**未対策（2026-08-22 再確認）**: 本節の指摘はいずれも未着手のまま。`xddp-close-promote-agent.md` の tools は依然 Read/Write/Edit/Glob のみ（Bash なし）で `promote.py` 相当のスクリプトも repo 全体に存在しない。funcmap の二重集計（specout-agent と reviewer 双方が独自集計）も構造は変わらず。`xddp-06-design/SKILL.md:173,179,237,243` の `DESIGN_SPEC_PARAMS_BASE` 保守メモも ADR へ移設されず残存。
**2026-09-06 更新**: 本節の個別項目のうち close-promote の LLM 転写・close のスモーク対象外は対策済みに変わった。詳細は各箇条書き末尾の追記を参照。残る未対策: funcmap 集計の重複実装（部分改善どまり）・chd-sync/design-sync のツール権限過不足（未検証）・`xddp-architect-agent.md:121` の編集履歴メタコメント。

**[対策済み 2026-08-23]** 直下の「保守メモがロジックを侵食」項目（`DESIGN_SPEC_PARAMS_BASE`・`ARCH_AGENT_PATHS`・`TSP_OUTPUT_FILE`・`DESIGN_INDEX_FILE_BASE`）は `plans/PLAN-20260823-maintenance-memo-declutter.md`（実装完了）で解消。grep-and-sync 注記をドキュメンテーションで固定化する代わりに、`xddp-common/SKILL.md` へのプロシージャ抽出（`## Build Design Spec Params`・`## Build Arch Agent Paths`・`## Build TSP Output File`。`DESIGN_INDEX_FILE_BASE` は既存の `## Discover CHD Files` へ統合）で定義を1箇所に統合し、`_BASE`＋grep-and-sync 注記は「xddp-common へ抽出できない場合のみ」のフォールバックへ格下げした（`xddp.skill-template.md`「## 参考: エージェント呼び出し共有パラメータの命名規約」の優先順位を明文化）。本項目以外（close-promote の LLM 転写・funcmap 二重集計・ツール権限過不足・close のスモーク対象外・編集履歴メタコメント残存）は未対策のまま。

- ● **「決定的処理はスクリプト」の方針が close 系・document 系で破れている**（自ルール違反）:
  - `xddp-close-promote-agent.md`: latest-specs→DOCS の**ファイル一式コピーを LLM が Read→Write で全文転写**。AI_INDEX の 7 セクション upsert・「用語数: {行数}」の行数カウントまで LLM 作業。`promote.py` に切り出すべき筆頭。
    **[対策済み 2026-09-06]** `xddp-close/scripts/promote.py` が新設され、docstring（L1-8）に「旧 `xddp-close-promote-agent.md`（LLM が Read→Write で全文転写）を置き換える決定的処理」と明記。`promote_specs`(L262)・`update_ai_index`(L528)・`promote_lessons_learned`(L673)・`promote_crs`(L744) 等の関数でコピー・upsert を担い、`xddp-close/SKILL.md:327` から `promote.py run` を Bash 直接呼び出し。旧エージェント定義は開発リポジトリ（`ClaudeCode/.claude/agents/`）からは削除され、`xddp-close/SKILL.md` からも呼ばれなくなった（デプロイ先 `~/.claude/agents/` に死んだ旧定義が残っている可能性はあるが、`setup.sh` の次回実行で解消される）。
  - `xddp-specout-agent.md` document モード: funcmap の「直接呼び出し元数」集計（テーブル集計）を LLM が手作業し、**さらに reviewer が同じ集計を再実行して突合せる二重の無駄**。Phase 3 検証スイープ（全シンボル再 grep→集合差分）も `verify-sweep` サブコマンド化候補。
    **部分改善（2026-09-06 再確認）**: PLAN-20260830 のモード分割で `xddp-specout-agent.md`（217行・discovery-setup専用）から funcmap 生成ロジックは消え、`xddp-specout-document-agent.md`（775行）Step 2.5 に一本化された＝「二重生成」自体は解消。ただし `xddp-reviewer.md:78-90` は独立検証を意図してユニークファイル数の再集計ロジックを依然持つため、「集計ロジックの重複実装」自体は残る（生成側1箇所＋検証側1箇所の設計は意図的な独立チェックであり、単純な無駄とは言い切れない点は留意）。
    **[対策済み 2026-09-13]** `plans/PLAN-20260913-funcmap-count-script.md`（実装完了）により、`specout_bfs.py funcmap-counts` サブコマンドを新設し、discovery-log.md の Wave 0 ヒットテーブルから初期シンボル別の直接呼び出し元数（ユニークファイル数）を機械的に算出する処理を単一情報源化した。`xddp-specout-document-agent.md` Step 2.5（funcmap 生成）は`FUNCMAP_COUNTS_FILE` の値を**転記**するのみとなり、`reviewer-checklists/SPO.md` チェック項目4（検証側）も discovery-log.md の再解析ではなく同じ counts ファイルとの数値突合に置き換えた。これにより「同じ計数を LLM が2回独立に行う」状態は解消され、真に独立した「機械算出値（オラクル）vs LLM 記入値（検査対象）」の突合になった（書式不一致等で機械算出できないケースは `確認要`／`{n}(確認済)` の専用プレースホルダーで人の判断へエスカレーションし、サイレントな誤集計を避ける）。
  - `xddp-02-analysis` Step 0（約 140 行の分岐・正規化・キーワード照合）・`xddp-specs-mod-agent` の「機械的先決基準」（ノード数・行数 20% 変化を LLM に数えさせている）。未確認（2026-09-06。今回は再検証していません）。
    **[対策済み 2026-09-21]** `plans/PLAN-20260913-deterministic-processing-phase2.md`（実装完了）により両件とも対策済み。
    `xddp-02-analysis` Step 0 は新設した `domain_refs.py`（AI_INDEX.md 照合・索引なし直接列挙・正規化・
    フォールバック・区切り文字ガード・`DOMAIN_REF_MODE` 判定を一括担当）へ移植し、SKILL.md 側は
    キーワード抽出（3-0）とスクリプト呼び出し・結果受領のみに圧縮した。`xddp-specs-mod-agent` の
    機械的先決基準は新設した `spec_version_delta.py`（`precheck`＝生成前の即時更新要否判定、
    `compare`＝生成後のバージョン下限算出・フロントマター/変更履歴の自動書き換え）へ移し、
    エージェントは機械判定済み `FORCE_UPDATE_FILES` を受け取り数え直さない構造にした
    （降格不可・昇格のみという既存ポリシーを機械側で保証する形に変更）。
    **[対策済み 2026-09-21]** `xddp-close` Step A（全成果物からの「気づきメモ」見出し切り出し）は
    `plans/PLAN-20260913-close-insight-collection.md`（実装完了）により対策済み。新設した
    `collect_insights.py`（列挙・除外・節の切り出し・集約を一括担当）を Bash 直接呼び出しし、
    `xddp-close/SKILL.md` Step A は集約結果ファイル（`{CR_PATH}/pending-items/INSIGHTS-{CR}.md`）
    のみを Read する構造に変更した。LLM は Step B の `repo:` 自動判定・重複判定・IDEA 起票の
    意味判定にのみ従事する。
- ● **保守メモがロジックを侵食**: `xddp-06-design` の `DESIGN_SPEC_PARAMS_BASE` は「2 箇所は完全同一ではない・grep して同期せよ」という説明が本体ロジックより長い。`_BASE` 系複製規約は xddp-common へのプロシージャ抽出で消せる重複をドキュメンテーションで固定化している。実行時不要な設計根拠は ADR へ追い出せばスキル本文を 2〜3 割削れる。**[対策済み 2026-08-23]** `plans/PLAN-20260823-maintenance-memo-declutter.md` 参照。
- ● **ツール権限の過不足**: chd-sync / design-sync は Bash を持つが Process に Bash を要する手順がない（事故半径の無用な拡大）。逆に close-promote は Bash なしの結果、上記の LLM 転写を強いられている。
  **部分対策（2026-09-06）**: close-promote 側は `promote.py`（Bash 経由呼び出し）化により LLM 転写自体が解消された。chd-sync/design-sync の Bash 過剰付与については今回未検証。
  **[対策済み 2026-09-13]** `plans/PLAN-20260913-agent-tool-scope-cleanup.md`（実装完了）により、
  chd-sync/design-sync 両エージェントの `tools:` から `Bash` を削除した。両エージェントの Process 全文
  を確認した結果、外部コマンド実行を要する手順はなく、差分取得は呼び出し元スキルが `REPO_DIFF` として
  テキストで渡す設計のため Bash 保持は不要と判断した。
- ● **close＝知識昇格経路が唯一スモーク対象外**という倒錯（smoke_config.md で advisory 対象外＝手動検証）。最重要かつ最複雑なスキルが一番テストされていない。直近変更でも smoke-full 未実施のまま「実装完了」宣言があり、L4/L5 が変更時ゲートとして機能していない。
  **[対策済み 2026-09-06]** `tools/harness/smoke_full.py:40` の `PHASE_LABELS` に `"close"` が追加され、`:1082` の `HARVEST_SINGLE_CHAIN`（01→close のフルチェーン）にも含まれる。`smoke_config.md` にも close フェーズの成果物解決に関する特別扱い記述がある。close はスモーク対象に含まれるようになっており「対象外のまま」ではない（ただし `plans/PLAN-20260830-review-loop-reference-files-reduction.md` のステータス行が示すとおり、直近変更で `make smoke-full PHASE=04/06/11` 実施済みでも close 側含む一部フェーズの smoke-full 実施が追いついていないケースはある）。
- ● エージェント文書内に編集履歴メタコメント残存（`xddp-architect-agent.md`「※ Section 6 のエントリは削除」）、`xddp-close-knowledge-agent.md` に自ルール違反の行番号参照（既にずれている）。
  **部分解消（2026-09-06 再確認）**: `xddp-architect-agent.md:121`「※ Section 6 のエントリは削除（funcmap を先頭で読む形に統合）」は依然残存（未対策）。一方 `xddp-close-knowledge-agent.md` の行番号参照違反は grep で該当箇所が見つからず解消済み。
  **[対策済み 2026-09-13]** `xddp-architect-agent.md:121` の当該1行を削除した
  （`plans/PLAN-20260913-agent-tool-scope-cleanup.md` 実装完了）。統合先の指示は同ファイルの
  funcmap 読み込み手順（Read funcmap and SPO summary ...）に明示済みのため、実行時の指示に欠落はない。

---

## 5. トークン使用量削減施策（効果見込み順)

現状把握: 総プロンプト資産約 15,000 行が 5 割増ペースで成長中。削減の主戦場は「固定で読ませる量」と「同じファイルの重複読み」。

| # | 施策 | 対象 | 効果見込み | 検証 |
|---|---|---|---|---|
| 1 | **classifier への CRS 全文配布をやめ、スコープ要約をチャンク JSON に埋め込む** — **[対策済み 2026-08-29]** `plans/PLAN-20260829-specout-classifier-scope-summary.md` | `xddp-specout-classifier-agent.md`（out-of-scope 判定のためだけに**チャンクごと×全波で CRS 全文 Read**）。`known_symbols` と同じ配布パターンで `specout_bfs.py search` が数行の要約を埋め込む | **最大**（ただし ADR-0010 のプロンプトキャッシュで $ コストは一部緩和済みだった。主眼はコンテキスト占有・キャッシュ依存リスクの解消。実測は `make smoke-full PHASE=04` 参照） | ● |
| 2 | **`xddp-specout-agent.md`（846 行）のモード分割** | discovery-setup は現在 `specout_bfs.py init` を 1 回叩くだけなのに、document モード専用の約 600 行を毎回ロード | discovery-setup 起動時プロンプト約 7 割減 | **[対策済み 2026-09-06]** `xddp-specout-agent.md` は 217行（discovery-setup 専用）に縮小され、document モード生成ロジックは `xddp-specout-document-agent.md`（775行）へ分離済み（PLAN-20260830 mode split）。行数実測で discovery-setup 起動時のロード量は削減された |
| 3 | **Review Loop の REFERENCE_FILES 削減** | (a) `xddp-06-design`: バッチ×ラウンドごとに CRS 全文＋SPO を再読（UR10 件・2repo・2 ラウンドで reviewer/fixer 起動最大 80 回規模）。(b) `xddp-04-specout`: discovery-log 全文＋modules/ 全 md をレビュー入力に添付（波数比例で肥大）。(c) `xddp-11-specs` Step REV: バッチごとに全 repo の全 CHD を再添付 | 大。CR が大きいほど支配的 | **[対策済み 2026-09-06]** `plans/PLAN-20260830-review-loop-reference-files-reduction.md:4`「ステータス: **実装完了**（`make smoke-full PHASE=06/04/11` は未実施。§5 参照）」。実装は完了しているが、当該プラン自身が smoke-full による効果実測は未実施と明記しており、効果検証は残課題 |
| 4 | **`xddp-reviewer.md`（349 行）のチェックリスト遅延ロード** | 1 回の起動で使うのは 1 ペルソナ＋1 チェックリスト＋高々 1 downstream。DOCUMENT_TYPE 別ファイルに分割して Read | 毎レビュー呼び出しで 6〜7 割減。レビューは全工程で走るため累積大 | **[対策済み 2026-09-07]** `plans/PLAN-20260906-reviewer-checklist-lazy-load.md`。ただし実測は 392 行（本文行数は 349 行→392 行に増加していた）→ DOCUMENT_TYPE 別に 188〜248 行で、削減率は **3.7〜5.2 割**（見込みの 6〜7 割には届かない。共通部分の残置が理由。ADR-0014 参照） |
| 5 | **close-promote の昇格コピーを `promote.py` 化** | LLM Read→Write 転写はトークンが仕様書総量に比例。fidelity リスクも同時に消える | 大（仕様書量比例分が 0 に） | **[対策済み 2026-09-06 確認]** `xddp-close/scripts/promote.py`（1091 行）が存在し `xddp-close/SKILL.md:327` から Bash 直接呼び出し。旧 `xddp-close-promote-agent.md` は `agents/` から削除済み。設計判断は `docs/adr/ADR-0013-close-promote-script.md`（Date: 2026-08-29）。§6-11 の記載と整合 |
| 6 | **Load Config へのキー追加**（`SPECOUT_HIT_FILTER`・`DESIGN_MAX_*`・`TEST_FRAMEWORK*`・`REVIEW_MAX_ROUNDS.*`・`FIX_STRATEGY.*`） | 「## Review Loop」がループごとに `xddp.config.md` を再 Read する構造の解消。§2.1 のバグ修正と同時に達成 | 中 | ✅/● **[対策済み 2026-09-21]** `plans/PLAN-20260913-skill-token-reduction.md`（実装完了）でキー列挙に留まらずパース処理自体を `xddp-common/scripts/xddp_config.py`（新規・標準ライブラリのみ）へスクリプト化。`## Load Config` の散文パース手順（100行）は Bash 1行呼び出し（20行）に置き換わり、既存の設定キーエイリアス3種（`SPECOUT_EXCLUDE_PATTERNS`→`EXCLUDE_PATTERNS` 等）もスクリプト側で維持されることをテストで確認済み |
| 7 | **RULEBOOK_CONTEXT の節単位受け渡し** | architect/designer/coder/verifier 等 6 エージェントが rulebook 全文を受けるが、coder/verifier の実参照は §4・§6 のみ | 中 | ● |
| 8 | **保守メモ・設計根拠の ADR 追い出し** | `xddp-06-design` の `DESIGN_SPEC_PARAMS_BASE` 注記（**[対策済み 2026-08-23]** `plans/PLAN-20260823-maintenance-memo-declutter.md`。xddp-common へのプロシージャ抽出で解消）、`xddp-feedback` の根拠説明、USDM 仕様の 3 箇所重複（spec-writer / artifact_lint ヘッダ / CLAUDE.md）→ lint を単一真実源に（残り2件は未対策） | スキル本文 2〜3 割減 | ● **[対策済み 2026-09-21]** `plans/PLAN-20260913-skill-token-reduction.md`（実装完了）で対象をデプロイ対象全体（`ClaudeCode/.claude/skills/`・`agents/` の全 `.md`、`templates/`・`scripts/` 除く）へ拡大。PLAN 参照22行・「旧Step」記述1行を除去し、CLAUDE.md に「実行時ファイルへの設計根拠・履歴の混入禁止」節を新設、`refcheck.py` 検査F（PLAN参照・旧Step記述の機械検出。ADR参照は残置許容）で再発防止した。`xddp-feedback` の根拠説明・USDM仕様3箇所重複は本施策の対象外で未対策のまま |
| 9 | **決定的処理のスクリプト化そのもの**（§4.3: funcmap 集計・close Step A 見出し抽出・analysis Step 0・AI_INDEX upsert） | LLM の読解対象がスクリプト出力の要約に変わる | 中 | ● |
| 10 | **`xddp-status` の衝突チェック軽量化** | TM 未生成 CR で全 repo×全 CHD を読む。進捗確認という軽量コマンドの期待に反する。TM 生成済みなら TM のみ、未生成なら「未チェック」表示で足りる | 小〜中 | ● |
| 11 | **`xddp-common/SKILL.md`（当時1,002行・24セクション）のセクション分割**（本レポート原文の§5には存在しなかった項目） | 全24セクションのうち1工程が実際に使うのは数セクションのみでも、`apply "## X"` の度に本ファイル丸ごとが Read されていた | 大。全26スキル+1エージェント+1テンプレートが影響 | **[対策済み 2026-09-21]** `plans/PLAN-20260913-skill-token-reduction.md`（実装完了）。直接参照ファイル数 ≥9 の6セクション（Load Config・CR Resolution・Resolve Affected Repos・Resolve HAS_CROSS・Progress Update・Discover CHD Files）のみ本体（243行）に残置し、残り18セクションを `xddp-common/procedures/{見出しのkebab-case}.md` へ1ファイル1プロシージャで分割（新設「## Procedures Index」が索引）。26スキル+1エージェント+1テンプレートの参照78箇所を機械的に書き換え、`refcheck.py` 検査G（索引とファイル集合の1:1整合・1ファイル1見出しの機械検査）で回帰を防止。設計根拠は `docs/adr/ADR-0016-common-procedures-split.md` |

**すでに実装済みの削減策**（波内チャンク並列＋キャッシュ整列・保守的ヒットフィルタ・noise-collapse・`status --brief`・lessons-learned のタグ別選択読み込み）は正しい方向であり、上記はその延長線上にある。**ただし施策 1〜4 に着手する前に、W7（テレメトリ）を最小実装して工程別トークンを計測すべき**。smoke 校正で「$2/工程」の実測手段はすでにあるのだから、「推測ではなく計測に基づいて最適化」という自らの理念をツール開発自身に適用する好機。

---

## 6. 推奨アクション（優先度順まとめ)

**即修正（バグ・小工数）:**
1. ✅ CHD セクション番号ドリフト一斉修正 → 見出し名参照へ統一（verifier/reviewer/designer） — **[対策済み 2026-08-22]**
2. ✅ `artifact_lint.py` の `-.->` 誤検出修正（偽指摘の自走経路を断つ） — **[対策済み 2026-08-22]**
3. ✅ Load Config への設定キー追加＋`xddp-06-design` の `{CR_PATH}` 誤記修正 — **[対策済み 2026-08-22]**
4. ✅ `crs_md2excel.py` の「仕様：」フィールド対応（new モードのデータ欠落） — **[対策済み 2026-08-22]**
5. ✅ `escape_symbol` の非単語文字境界の無音 0 ヒット修正 — **[対策済み 2026-08-22]**
6. ✅ CLAUDE.md の L4/L5 記述更新・document-flow.md への bfs-state.json 反映 — **[対策済み 2026-08-22]**
7. GitHub Actions で `make test` を回す（数時間で入る） — 未対策（`.github/workflows/` 依然なし。2026-08-22 確認）

**次の投資先（specout のさらなる高速化より優先すべき）:**
8. **CR 規模テーラリング（PROFILE: quick）** — 最重要。これがない限り小規模修正はツール外で行われ、知識ベースが腐る — **[対策済み 2026-08-22]** `CR_PROFILE` 実装済み（§3-1参照）
9. ARTIFACT_LINK の全工程統一（status の成果物追跡復旧） — **[対策済み 2026-08-22]** `plans/PLAN-20260815-artifact-link-unification.md`（ステータス: 実装完了）で対応済み。`ARTIFACT_LINK:` の使用箇所は3ファイル4行→10ファイル19行に拡大（grep実測）、`xddp-status/SKILL.md:87-93` に第3判定規則（リンク形式でも `-`/空でもない生パス文字列は ⬜）も追加済み
10. git ブランチ/コミット運用の最小統合と CR 中止フロー — 未対策（`plans/PLAN-20260813-vcs-abstraction-branch-commit.md` は承認待ちのまま未実装。CR 中止フローも未実装。2026-08-22 確認）
   **[対策済み 2026-09-06]** 両方とも実装済み。`xddp_vcs.py`（git_detect/branch/commit/revert/status）＋ `ADR-0011-vcs-abstraction.md`、`xddp-abort/SKILL.md`（146行）新設。元プラン（PLAN-20260813）の現物は plans/ から見当たらず（実装後整理の可能性、経緯未確認）。
11. close 系の決定的処理スクリプト化（promote.py）＋ close のスモーク対象化 — 未対策（`xddp-close-promote-agent.md` は依然 Bash なし・`promote.py` 相当は存在せず。2026-08-22 確認）
   **[対策済み 2026-09-06]** `xddp-close/scripts/promote.py` 新設・`xddp-close/SKILL.md:327` から Bash 直接呼び出し。`smoke_full.py:40,1082` に `close` フェーズがスモーク対象として追加済み。
12. 全工程テレメトリの最小実装（工程別トークン・ラウンド数を metrics.jsonl に記録） — 未対策（`metrics.jsonl` は依然 specout 限定。2026-08-22 確認）
   **[対策済み 2026-09-06]** `xddp_metrics.py`（phase-start/record）が `xddp-common/SKILL.md` 経由で全工程共通ロジックから利用される設計に拡張済み。実 LLM トークン数自体はライブ実行中取得不可のため計測対象外という制約は残る。
13. トークン削減施策 1〜4（計測後に効果順で） — 未確認（2026-08-22。今回は再検証していません）
   **2026-09-06 更新**: 施策1は2026-08-29に、施策2・3は2026-09-06確認で実装済みと確認（§5参照）。施策4（`xddp-reviewer.md` のチェックリスト遅延ロード）は2026-09-07に対応済み（`plans/PLAN-20260906-reviewer-checklist-lazy-load.md`。§5参照）。

---

## 付記: 本分析の限界

- ● 印の指摘は調査エージェントがファイルを読了した上での報告だが、本レポート作成時に行単位の再確認はしていません。修正着手時には対象箇所を必ず実測すること（プラン作成ルールに従う）。
- 実プロジェクトの CR 実行ログに基づく動的検証（実際に LLM が指示を誤解釈するか）は行っていない。§5 の効果見込みは構造からの推定であり、実測（W7）に置き換えるべきもの。
