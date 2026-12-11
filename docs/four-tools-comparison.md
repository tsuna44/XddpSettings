# cc-sdd / GitHub Spec Kit / OpenSpec / AI-DLC / XDDP 5ツール横断比較

作成日: 2026-04-26 / 最終更新: 2026-12-11（AI-DLC を追加し Spec Workflow MCP を削除。各ツールの最新ソースを読み直して全面改訂。同日、AI-DLC のエンジンのコードを読んで、工程の遷移・人の承認・センサー・計測の記述を確かめ直した）

> ファイル名は `four-tools-comparison.md` だが、内容は5ツールを対象としている。
> 名前と内容が一致していないので、リネームするかどうかは別途判断すること。

---

## 0. 今回の改訂で何が変わったか

| ツール | 前版（2026-09-06） | 現在（2026-12-11） | 影響 |
|---|---|---|---|
| **AI-DLC**（新規追加） | — | **v2.12.0**（2026-12-09 リリース）。5フェーズ・33工程・14エージェント・11ワークフロープロファイル。**決定的エンジン（TypeScript 約29万行）が工程の遷移を決める**。7ハーネス対応 | **前版で XDDP の特徴としていた「決定性」「トレーサビリティの機械検査」は、AI-DLC も持っていた**（前版は AI-DLC を比較に入れていなかった）。前版の結論を書き直す必要がある |
| Spec Workflow MCP | v2.2.7・作者の活動休止 | **比較対象から削除** | 前版で「新規採用は推奨しない」としていた |
| GitHub Spec Kit | v1.0.5.dev0 | **v1.5.0**（2026-12-09）／`1.5.1.dev0`。`taskstoissues` をコアから削除（拡張へ移動）。**YAML のワークフローエンジン**（gate ステップ・式の LALR 文法）、MCP サーバ、integrations 43・コミュニティ拡張 213・プリセット 45 | 「プラットフォーム化」がさらに進んだ。工程の制御を LLM の外に出し始めた |
| OpenSpec | v1.12.0 | **v2.3.0**。2.0 で **skills のみ**（コマンドファイル廃止）・`.agents/skills/` に1か所で配置。2.1 で**グローバル skills**、2.2 で入口の router skill。Stores は**引き続き beta** | 配布の形が大きく変わった。機能の重心は変わらない |
| cc-sdd | v3.0.2 | **v3.1.0**（2026-09-23）。Devin 対応（beta）・ベトナム語（14言語）・タスクレビューの方式（`required`／`inline`／`off`）。**以後 2026-12-11 までコミットなし** | 4ヶ月の停止のあと1日でまとめて更新し、再び止まっている |
| XDDP | 27スキル・19エージェント・Python 6,848行 | **30スキル・23エージェント・Python 本番 34,969行／テスト 24,474行・ADR 43件**。波紋調査の判定を **tree-sitter の静的スライス**へ（C／C++／Python は LLM を使わない）。開発モード（change／new／defect）、CR プロファイルの定義ファイル化、不具合調査（`/xddp-01-req-assist`） | specout の機械化はさらに進んだ。一方でバージョニング・単一エージェント依存は変わっていない |

**結論の先出し:** AI-DLC を比較に加えると、他ツールに同等のものがない XDDP の領域は **2点だった**——(1) 変更の波及を追う影響範囲調査（specout）、(2) USDM 形式と Excel 往復。前版で「XDDP のみ」としていた **決定的処理・トレーサビリティの機械検査・ツール自身の検証** は、AI-DLC が同等以上を持つ。バージョン固定・トークン計測・学習ループについても、AI-DLC に具体的な先例がある。

---

## 1. 調査の根拠と限界

| 対象 | 根拠 | 確度 |
|---|---|---|
| 各ツールのバージョン・コマンド体系・ファイル構成 | 各リポジトリを `git fetch` して最新 HEAD を直接読取（cc-sdd `e2a0c67`／spec-kit `b10918fb`／OpenSpec `e6dd0c84`／aidlc-workflows `7a04c0b63`） | **高**（一次情報） |
| 各ツールの設計思想 | 各リポジトリの README・ガイド文書を直接読取 | **高**（一次情報） |
| XDDP の内部構造 | 本リポジトリ（`1d0a94f` 時点＋未コミットの変更）のスキル・エージェント・スクリプトを直接読取 | **高**（一次情報） |
| AI-DLC の内部動作 | README・`docs/guide/`・工程定義・センサー定義に加え、エンジンのうち工程の遷移・人の承認・フック・センサー・トークン計測・codekb の鮮度・監査・レビュー記録に当たる部分を行単位で読んだ（`aidlc-orchestrate.ts`・`aidlc-state.ts`・`aidlc-lib.ts`・`aidlc-graph.ts`・`aidlc-directive.ts`・`aidlc-sensor*.ts`・`aidlc-usage.ts`・`aidlc-audit.ts`・`aidlc-review-records.ts`・`core/hooks/*`。読んだのは各ファイルの該当箇所で、計約3,000行）。Construction のチーム・git 連携、配布・設定、プラグインの部分は読んでいない。他のハーネスでフックがどこまで効くかも確かめていない | 遷移・承認・検証・計測は**高**、それ以外は**中**（ドキュメントによる） |
| 適性判断・優劣評価（セクション 5〜8） | 上記事実からの論理的推論 | **中**。実プロジェクトでの比較適用データは持っていない |
| トークンコスト・所要時間の定量比較 | **未計測** | — |

**明示しておく限界:** 5ツールを同一の課題に適用した比較実験は行っていない。「どちらが速いか／安いか」の問いには本書は答えられない。答えられるのは「どういう構造になっているか」「その構造から何が導かれるか」まで。

---

## 2. ポジショニング

| ツール | 提供元 | 配布 | 核心思想 | 現在の勢い |
|--------|--------|------|---------|------|
| **cc-sdd v3.1.0** | gotalab（OSS） | `npx cc-sdd@latest` | 仕様＝**部品間の契約**。境界の外を守り、内側は自由にさせる | 2026-09-23 以降コミットなし |
| **GitHub Spec Kit v1.5.0** | GitHub（OSS） | `uv tool install specify-cli` | 仕様を実行可能にする。**プラットフォーム化**（拡張・プリセット・バンドル・ワークフロー） | 極めて活発（前版から692コミット） |
| **OpenSpec v2.3.0** | Fission AI（OSS） | npm／単一実行ファイル／`curl` インストーラ | **デルタ仕様**。変更差分だけ書けばよいのでブラウンフィールドから始められる | 活発（前版から262コミット） |
| **AI-DLC v2.12.0** | AWS（awslabs、MIT-0） | ネイティブインストーラ（`install.sh`／`install.ps1`）＋`aidlc config --harness …` | **決定的エンジン＋監査付きライフサイクル**。要求から運用までを1本の工程で結ぶ | 極めて活発（約13ヶ月で2,695コミット、日次プレビュー） |
| **XDDP** | 本リポジトリ | `git clone` + `bash setup.sh` | 人と AI の協働工程管理＋母体調査＋知見蓄積 | 活発（社内単独開発） |

---

## 3. プロセス体系の比較

| 観点 | cc-sdd | Spec Kit | OpenSpec | AI-DLC | XDDP |
|------|--------|----------|----------|--------|------|
| コマンド／工程数 | 17 skills | コア9コマンド＋ワークフロー3種（`speckit`／`bugfix`／`assess`） | core 6／expanded +6（2.0 以降は skills＋router skill） | **5フェーズ・33工程**。`/aidlc` 1つの入口 | **11主工程／15詳細ステップ・30スキル** |
| 作業の種類による経路の切り替え | `kiro-discovery` が振り分け | ワークフロー（`bugfix` 等） | プロファイル（core／custom） | **11プロファイル**（express 7工程〜feature／enterprise 30工程）＋作業内容から経路を組む composer | CR プロファイル（`full`／`quick`＋独自の定義）＋開発モード（change／new／defect） |
| 人の介入点 | フェーズゲート＋タスク単位のレビュー | ワークフローの `gate` ステップ | 任意（フェーズロックなし） | **工程ごとの承認ゲート**（Construction の定型チェックポイントは止めずに通す選択可） | **各主工程に必須の人レビューゲート** |
| 実装の自動化 | **高**（実装者／レビュアー／デバッガを自動ディスパッチ、有界ループ） | 高（`implement` → `converge` 反復） | 高（`apply`） | 高（Code Generation を subagent で。Unit の並行構築〔swarm〕） | 中（コーダー1回＋静的検証、ループなし） |
| テストの位置 | **実装前**（RED→GREEN→REFACTOR） | タスク内 | タスク内 | **選べる**（TDD／BDD／ATDD／混合をテスト契約で指定） | **実装後**（工程9設計→工程10実行） |
| 対応 AI ツール | 8（Claude Code／Codex が stable、他は beta） | **43**（integrations カタログ） | **49**（supported-tools 一覧） | 7ハーネス（Claude Code／Kiro CLI／Kiro IDE／Codex CLI／Cursor／opencode／GitHub Copilot） | **1（Claude Code 専用）** |
| マルチリポジトリ | 非対応 | 非対応（monorepo ガイドあり） | Stores（beta）＝計画専用リポジトリを複数コードリポジトリで共有 | **`repos.json` で複数リポジトリ。Unit を複数チームが別リポジトリで構築**（2.12.0） | `REPOS:` ＋ `cross/` 仮想リポジトリ |
| 既存コードの調査 | `kiro-validate-gap`（LLM が Grep/Glob で探索） | `analyze`／`converge`（成果物間の整合と実装ギャップ） | delta 仕様＋`explore`（LLM 探索） | **Reverse Engineering 工程**（リポジトリ全体の知識ベース codekb 9成果物。鮮度の検査付きで CR 間に再利用） | **specout（変更の波及を追う。下調べ＋波紋調査。C／C++／Python は静的スライスで判定）** |
| トレーサビリティ | 境界契約（`_Boundary:_`／`_Depends:_`） | FR-xxx／SC-xxx の ID（コードでの検査は確認できず） | ADDED/MODIFIED/REMOVED デルタ（`openspec validate` で構造検査） | **`traceability.json`（LLM が書く）＋決定的センサー**（GAP・ORPHAN・未宣言 ID・対象の実在を工程ゲートで検査。同梱は advisory） | **UR/SR/SP 3層 ID（USDM）・CHD 一対一・`artifact_lint` で L1〜L13 機械検査** |
| 拡張機構 | `settings/templates`・`settings/rules` 編集 | **extension／preset／bundle／workflow＋カタログ配布** | カスタムスキーマ（`openspec schema fork`） | **工程・エージェント・スコープ・ルール・センサー・ナレッジを設定で追加**（Harness Engineer Guide）＋プラグイン | `xddp.config.md` の設定キー＋独自の CR プロファイル（`xddp-profiles/`）。新工程の追加は fork |
| 知見蓄積 | `## Implementation Notes`（後続タスクに注入） | なし（標準機能） | なし | **学習ループ**（人の修正をゲートで確認し、org→team→project→phase→stage の5層ルールへ書く） | lessons-learned／improvement-backlog（CR 間）・code-knowledge への昇格 |
| 監査 | — | — | — | 人の発言・ゲート・レビュー・成果物の書き込み等を監査ログに記録（記録してよいイベントの種類は145。改ざん検知は無い） | progress.md の履歴・metrics.jsonl |
| 非エンジニア参画 | なし | なし | なし | Ideation フェーズ（市場調査・実現可能性・モックアップ）。docx／xlsx をナレッジとして**読む**（書き出しは確認していない） | **Excel 往復（USDM 形式）** |

---

## 4. 各ツールの核心（リードエンジニア視点）

### cc-sdd — 「実装ループを工学的に閉じた」ツール

`kiro-impl/SKILL.md` の、自律ループを暴走させないための制約設計は v3.1.0 でも変わらない。

- **構造化ハンドオフの強制:** 実装者の状態は `## Status Report` ブロックの `- STATUS:` フィールドからのみ読み、レビュアーの判定は `## Review Verdict` の `- VERDICT:` からのみ読む。欠落・曖昧・散文なら一度だけ再ディスパッチする（`kiro-impl/SKILL.md` の「Strict Handoff Parsing」）。
- **有界化:** レビュー却下は2ラウンドまで→デバッグへ。デバッグは2ラウンドまで→タスクをブロック。
- **コンテキスト汚染の遮断:** デバッグサブエージェントは失敗履歴を渡さず、新しいコンテキストで受け取る。
- **v3.1.0 の追加:** タスクレビューの方式を `required`（新しいサブエージェントでレビュー）／`inline`／`off`（`kiro-validate-impl` が主な品質ゲートになる）から選べる。タスクに関係する skills を選び、再試行にも引き継ぐ。

**弱点:** 2026-09-23 のリリース後、コミットが止まっている（前回も4ヶ月止まっていた）。8エージェント対応のうち6つは beta。

### GitHub Spec Kit — プロセスツールからプラットフォームへ

前版の評価（4層のテンプレート解決・`converge`・3つの永続化モデル）はそのまま有効。v1.0.5 → v1.5.0 の主な変化は次の3点。

- **ワークフローエンジン:** `workflows/speckit/workflow.yml` は `specify → gate → plan → gate → tasks → implement` を YAML で定義する。`gate` は人の判定（approve／reject）を受け取り、reject なら中止する。式は Lark の LALR 文法で解析し、独自のステップ型・ワークフローもカタログで配布できる。**工程の順序とゲートを、LLM が読む手順書ではなくエンジンが持つ**ようになった。
- **MCP サーバ:** バージョン・成果物一覧・インストール済みワークフローを MCP で公開する（実験的）。
- **カタログの拡大:** integrations 43、コミュニティ拡張 213、コミュニティプリセット 45、ワークフロー（同梱3・コミュニティ5）。
- `taskstoissues` はコアから削除し、同梱の `github` 拡張へ移した。

**弱点:** 仕様の ID（FR-001 等）は今もテンプレートの書式で、`src/` に ID の一意性・参照整合を検査するコードは確認できなかった（`FR-` で grep して該当なし）。`tasks` が `data-model.md` のフィールド制約を引用し、`analyze` がずれを見るようにはなった。

### OpenSpec — デルタ仕様というブラウンフィールドの正解

delta-first の思想（「これから変更する部分だけ仕様を書く」）は変わらない。変わったのは配布の形。

- **2.0: skills のみ。** `/opsx:*` のコマンドファイルを廃止し、`.agents/skills/` に1か所で書く。各ツールの `skills/` からはリンクを張る。
- **2.1: グローバル skills。** Vercel の `skills` インストーラを採用し、マシン全体に入れる形を推奨にした（プロジェクト内に置く選択も残す。選択は `openspec/config.yaml` に記録）。
- **2.2: router skill。** `/openspec` 1つの入口から、プロジェクトの状態を確かめて適切な skill へ振り分ける。
- **Agent Contract（`docs/agent-contract.md`）:** `--json` 出力の形を文書化し、エージェントが CLI の出力を機械的に読めるようにしている。
- **Stores は beta のまま。** 計画専用リポジトリを複数のコードリポジトリで共有する機能。2026-12-11 にも worktree／clone ごとの store チェックアウトを追加しており、開発は続いている。

**弱点:** 品質ゲートが弱い（フェーズロックなし）点は前版と同じ。`docs/team-workflow.md` は「OpenSpec は git に触れない。以下は慣習であって強制ではない」と明言している。

### AI-DLC — エンジンが工程を進める、監査付きライフサイクル

AWS の AI-DLC 方法論を、ハーネスに依らない1つのコア（`core/`）から7つのハーネス向けに生成して配る。前版までの4ツールとは規模も設計の重心も違う。

エンジン（`core/tools`・`core/hooks` の TypeScript 154ファイル・290,885行。うちコメント約5.2万行・空行約1.3万行で、コードは約22.5万行）の主要部分を読んだ結果を以下にまとめる。行番号は aidlc-workflows `7a04c0b63` のもの。

**(1) 工程の遷移はエンジンが持つ（コードで確認）**

- `orchestrate next` は `aidlc-state.md` とコンパイル済みの `stage-graph.json` を読み、型付きの指示（directive）を1つ返す。指示は run-stage・present-gate・ask・done 等の11種（`aidlc-directive.ts:111-122`）。「観測した状態＋グラフ → 指示」の対応は純粋な決定的コードだと明記している（`aidlc-orchestrate.ts:71-79`）。次の工程は `nextInScopeStage`（`aidlc-lib.ts:37779-`）がグラフを前へたどり、完了・スキップ済みを飛ばして最初の実行対象を返す純関数。
- **状態遷移の命令（承認・完了等）は、`orchestrate` の子プロセスとして呼ばれた時しか受け付けない。** 親プロセスの PID を環境変数で照合し、LLM が状態ツールを直接呼んでも拒否する（`aidlc-state.ts:1023-1035`。Guard Policy を下げた場合は拒否せず `GUARD_STOOD_ASIDE` を記録）。
- `orchestrate report` は、完了の報告を受け付ける前に証拠を検査し、足りなければ遷移させない（`aidlc-orchestrate.ts:27707-27724`）。承認では、工程が `produces` に宣言した成果物がディスクにあるかを確かめ、無ければ拒否する（`aidlc-state.ts:3436-3449`・`8610-8618`）。
- 工程グラフはコンパイル時に検査する。スキーマ違反・slug の重複・未知のフェーズ・1つの成果物を複数工程が作る・未知の `requires_stage`・実行順の矛盾はエラーで止める（`aidlc-graph.ts:2861-3133`）。

**(2) 人の承認は「ゲートを示した後に人が発言したか」で確かめる（コードで確認）**

- フック（UserPromptSubmit と質問ボックスの PostToolUse）が人の発言ごとに `HUMAN_TURN` を監査ログへ書く。承認は、工程の開始後かつゲートを示した後に `HUMAN_TURN` が無ければ拒否する（`aidlc-state.ts:8270-8346`）。
- **ただし発言の中身は読まない。** 「どの質問への返事かを読むのはエージェントの役目」「エンジンは選択の中身を解釈しない」とコードのコメントにある（`aidlc-state.ts:8272-8274`・`8292-8295`）。人が何か発言していれば、LLM が「承認」と報告できる。人の発言が1つも無ければ承認できない。
- フック自身も「発言の有無と順序を記録するだけで、誰が起動したかは認証しない」と書いている（`aidlc-record-human-turn.ts:1-9`）。監査ログ・フックファイル等への書き込みを止める `runtime-integrity` も「多層防御であってサンドボックスではない」と明記している（`runtime-integrity.ts:1-6`）。

**(3) 強制の限界（コードで確認）**

- `guard_policy` は **enterprise だけが `strict`、他の10スコープは `off`**（`core/scopes/*.md`）。`off` では、計画承認の前のコード書き込み禁止・レビュー後の書き込み凍結・状態遷移の直接呼び出し禁止・レビュアーの読み取り範囲の4つが拒否から記録に変わる（`aidlc-lib.ts:40217-40220`）。`off` でも残るのは、監査記録の保護・人の発言の有無の確認・成果物の実在確認・`report` の証拠検査。
- **`aidlc-state.md` を Write/Edit で直接書き換えることを止めるフックは見つからなかった。** 手で状態ファイルを書き換えて工程を実行対象にすることは「上級者の抜け道」として認めている（`aidlc-lib.ts:37795-37800`）。
- LLM がエンジンを呼ばずに会話を続けた場合、Stop フック（`aidlc-continue-workflow.ts`）が `next` を走らせて止まるのを差し戻す。ただし差し戻すのは自律実行と無人実行の時だけで、**人が付いているゲート付きの実行ではそのまま止まる**（同ファイル `14-22`）。
- フックの配線は Claude Code が最も揃っている（`harness/claude/settings.json`）。他のハーネスにもアダプタはあるが、どこまで同じ強制が効くかは確かめていない。

**(4) 検証と計測（コードで確認）**

- **センサーはすべて決定的。** `kind` に許される値は `deterministic` だけで、LLM を使うセンサーは作れない（`aidlc-sensor-schema.ts:14,33`）。ゲートで動くもの（traceability・claim-sources・required-sections・upstream-coverage）と、書き込みのたびに動くもの（linter・type-check）がある。
- **重大度は advisory と blocking がある。** blocking のセンサーが失敗するとゲートが開かない。上書きは人の回答が必要で、自律実行では上書きできない（`aidlc-state.ts:4373-4416`）。**ただし同梱のセンサー8つ（コア6・プラグイン2）はすべて advisory。** blocking は利用者が自分で定義した場合だけ効く。
- **`traceability.json` を書くのは LLM で、検査するのはコード。** ID は正規表現で取り出す（例: `/\bFR\d+(?:\.\d+)?\b/`。FR・NFR・US・AC・BR。`aidlc-sensor-traceability.ts:94-99`）。上流が無ければ失敗にする。対象がコードのパスなら、プロジェクト内に実在するファイルかを確かめる（`:987-1003`）。
- **レビューの判定は構造化して読む。** レビュー結果の `**Verdict:** READY|NOT-READY` を正規表現で読み（`aidlc-review-records.ts:173`）、NOT-READY なら指摘が1つ以上必要。レビュー完了の記録には成果物の指紋を付け、レビューの後に成果物を書き換えると記録を無効にする（`aidlc-review-freeze.ts:1-10`）。
- **トークン計測。** Claude Code では、全ツール呼び出しの前後と Stop で transcript の新しく追記された部分だけを読み、input・output・cache 作成（5分・1時間）・cache 読み取りのトークン数と USD 換算を、工程別・モデル別・サブエージェント種別ごとに `aidlc/.aidlc-engine/sessions/usage-ledger.json` へ積む（`aidlc-usage.ts:276-282`・`785-787`）。他のハーネスでは記録しない。
- **codekb の鮮度。** 調べたパスについて、作業ツリーの内容を一時インデックスに `git add` して `git write-tree` した値を指紋にする。未コミットの変更も含み、コミットハッシュに依らない（`aidlc-lib.ts:4483-4494`）。
- **監査。** 145 は「記録してよいイベントの種類」の数（`aidlc-audit.ts:77-366` の `VALID_EVENT_TYPES`）。記録はマシン・clone ごとの Markdown シャード。行のハッシュチェーンのような改ざん検知は見つからなかった。

**(5) その他（ドキュメントで確認）**

- **配布とライフサイクル:** ネイティブインストーラ、プロジェクトごとのバージョン固定（`.aidlc-version`・`aidlc config --pin`）、旧版へ戻す手順、オフラインパッケージ、プロジェクトからの取り外し・アンインストールまで文書化（`docs/guide/18-install-and-lifecycle.md`）。
- **ブラウンフィールド:** Reverse Engineering 工程がリポジトリごとにコード知識ベース（9成果物）を作り、space で共有して intent（作業）をまたいで再利用する。再利用・全体の再走査・範囲を絞った走査は人が選ぶ（`stages/inception/reverse-engineering.md`）。
- **学習ループ:** 工程中に人が修正した内容を、ゲートで「次回も守るか」確認し、5層のルール（org／team／project／phase／stage）に書く（`docs/guide/09-rules-and-the-learning-loop.md`）。

**弱点:**
- **強制の既定が緩い。** 上記 (3) のとおり、enterprise 以外のスコープは `guard_policy: off`、同梱のセンサーはすべて advisory。人の承認も「発言があったか」までで、承認の意味は LLM が読む。エンジンが持つのは「工程の遷移の順序と記録」で、「人が本当に承認したか」「成果物が十分か」はエンジンの外にある。
- **重さ。** 33工程・14エージェント・145種の監査イベント・Guard Policy 等の仕組みは、小さな変更には過剰になりうる（express・bugfix 等のプロファイルで緩和している）。理解すべき概念（space・intent・Unit・Bolt・scope・depth・sensor・guard）が多い。
- **変化の速さ。** 2.12.0 の CHANGELOG は「Compatibility: breaking for scripts」と明記している。日次プレビューのペースで仕様が動く。
- **影響範囲の追跡ではない。** Reverse Engineering は「コードベースを理解する」ための知識ベースで、変更する識別子から波及を追い、件数を照合する仕組みは確認できなかった（`impact analysis`・`ripple`・`call graph` で `core/aidlc-common`・`core/agents` を grep したが、コード波及の追跡に当たる記述はなかった）。
- **適用ドメイン。** Operation フェーズの工程（deployment-pipeline・environment-provisioning・observability-setup・incident-response 等）と `aidlc-aws-platform-agent` は、デプロイして運用するサービス型のシステムを前提にした構成に見える。組み込み・制御系での適用性は確かめていない。

### XDDP — 変更の波及調査は他にない、それ以外は他ツールにも同等の仕組みがある

詳細はセクション6で書く。

---

## 5. 設計軸別の分析

**7軸で分解する。**

### 軸1: 仕様の粒度と寿命

```
cc-sdd     機能スペック（数時間〜数日で出荷できる単位）。roadmap で分割
Spec Kit   機能スペック（specs/NNN-feature/）。3つの永続化モデルから選ぶ
OpenSpec   デルタ（変更差分）。archive で main 仕様へマージされ蓄積
AI-DLC     intent（1つの作業）。Unit に分けて構築。codekb・ルールは space で intent をまたいで共有
XDDP       CR（変更要求）単位。REQ→ANA→CRS→SPO→DSN→CHD→TSP と成果物が段階的に増え、工程11で latest-specs へ
```

**評価:** OpenSpec のデルタが最も摩擦が少ない。XDDP と AI-DLC はどちらも成果物が多い（XDDP: CRS・SPO・DSN・CHD・TSP・TSR・VERIFY・latest-specs、AI-DLC: 工程ごとの成果物＋traceability.json＋監査）。成果物が多いこと自体は監査要求があれば正当だが、無ければ純粋なコストになる。

### 軸2: 自動化の境界

```
cc-sdd     実装ループを自律化（実装者→レビュアー→デバッガ）。ゲートは仕様3点＋タスク
Spec Kit   ワークフローの gate ステップ。implement→converge を Converged まで反復
OpenSpec   propose→apply。ゲートは実質 propose 後のみ
AI-DLC     エンジンが工程を進め、工程ごとに承認ゲート。Construction は Unit 単位で並行構築も可
XDDP       各主工程に人ゲート。実装は1パス（コーダー→静的検証、失敗時は人へ差し戻し）
```

**評価:** XDDP は**実装の自動化度が5ツール中最も低い**。工程8の静的検証が NG なら「実装バグは直接修正、設計誤りは人に差し戻して工程6からやり直し」で止まる。cc-sdd のような有界リトライループを持たない。設計誤りの検出が実装後になる構造なので、差し戻しが起きたときの損失が大きい。

### 軸3: 決定性の置き場所 ★AI-DLC が最も進んでいる

LLM ワークフローツールの最大の脆弱性は「手順書が自然言語で、実行するのが LLM」という点にある。分岐の取りこぼしは静的に検出できない。

| ツール | 帳簿（状態・件数・検査） | 制御フロー（次に何をするか） |
|---|---|---|
| cc-sdd | なし（プロンプト内の制約のみ。ハンドオフのパース契約は厳密） | LLM |
| Spec Kit | `check-prerequisites` 等 | **YAML ワークフローエンジン**（ステップ順・gate・式） |
| OpenSpec | `openspec validate`・`status`・`--json` の Agent Contract | LLM（skills） |
| **AI-DLC** | **状態・監査・センサー・トークン台帳・レビュー記録をエンジンが持つ** | **エンジン**（`orchestrate next` が次の工程を純関数で決め、状態遷移の命令は `orchestrate` の子プロセスからしか受け付けない。承認は人の発言の有無を確かめる） |
| **XDDP** | **Python 本番 34,969行／テスト 24,474行。** 波紋調査の帳簿・判定エンジン（`specout_bfs.py` 9,226行・`specout_slice.py` 5,073行）、件数一致の独立回帰検証、成果物 lint（L1〜L13）、進捗、ゲート変更検知、プロファイル解決（`xddp_profile.py`）等 | **LLM**（`SKILL.md` と共通手順 `procedures/*.md` を LLM が読んで実行） |

前版は「決定的処理のスクリプト化は他ツールが到達していない領域」と書いたが、**これは AI-DLC を比較していなかったための判定だった。** AI-DLC は帳簿だけでなく制御フローもエンジンに持たせている。前版で XDDP の限界として挙げた「決定性を寄せられているのは帳簿管理であって制御フローではない」を、AI-DLC は解いている。Spec Kit もワークフローエンジンで同じ方向に進んだ。

ただしエンジンが持つのは**遷移の順序と記録**までで、残りは LLM に任されている（セクション4「AI-DLC」の (2)(3)）。

- 承認は「ゲートを示した後に人が発言したか」までしか確かめず、発言の意味は LLM が読む。
- 同梱のセンサーはすべて advisory。
- enterprise 以外のスコープは Guard Policy が `off`。
- 状態ファイルの手での書き換えは止めない。

それでも、XDDP との差ははっきりしている。XDDP はフックを1つも使っていない（`ClaudeCode/.claude/` には `agents/` と `skills/` しかない）。人ゲートで止まるのも、次の工程へ進むのも、LLM が手順書に従った結果でしかない。

XDDP 側の変化も正確に書く。`xddp-common/SKILL.md` は 929行から 299行になり、複数スキルが使う手順は `procedures/` の32ファイル（計1,728行）に分かれた。工程の設定値は `xddp_profile.py` が定義ファイルから解決し、スキルはプロファイル名ではなく `STEP_*` の値で分岐する。**それでも「次に何をするか」を決めるのは LLM が読む手順書**であり、この構造は変わっていない。

メタ検証（`make test` ＝ refcheck＋全 unittest、0トークン）も、前版は「確認した範囲では XDDP のみ」と書いたが、AI-DLC は `bun scripts/package.ts --check`（全ハーネス向けの生成を2回別々に行ってバイト単位で比べ、生成が決定的かを検査する。リポジトリに入っている生成物が古いかは見ない。`scripts/package.ts:34-37`）と、工程グラフのコンパイル時検査、大量の単体・結合・E2E テストを持つ。**XDDP 固有とは言えなくなった。** プロンプト間の参照（見出し・`subagent_type` 名・テンプレートのプレースホルダー）を静的に検査する refcheck の考え方自体は今も有用。

### 軸4: 影響範囲調査 ★XDDP の固有価値（維持）

```
cc-sdd     kiro-validate-gap: LLM が Grep/Glob で既存実装を調べ、extend/new/hybrid を比較
Spec Kit   converge: 成果物 vs コード現状のギャップをタスク化（波及の追跡ではない）
OpenSpec   explore: LLM がコードを読んで方針を提案
AI-DLC     Reverse Engineering: リポジトリ全体の知識ベース（9成果物）を作り、鮮度を検査して再利用
           → 「コードベースを理解する」ための資料。変更する識別子からの波及は追わない
XDDP       specout: ① 下調べ（LLM が CRS から変更対象のコードを推論して読み、資料とシード候補を書く）
                    ② 波紋調査（シードから波ごとに参照を機械的に検索し、ヒットを判定する）
           → 検索は識別子索引（無ければ rg／grep）
           → 判定は C／C++／Python なら LLM を使わない（tree-sitter の関数内静的スライス、無ければ規則判定）
           → それ以外の言語のヒットだけ LLM が分類
           → 1波の予算と打ち切り記録、件数一致の独立回帰検証、調査を1回＝1フォルダで記録し採用した調査で SPO を作る
```

**この差は「程度」ではなく「種類」の差。** 他4ツールの既存コード調査は「LLM に聞く」か「全体を理解する資料を作る」であり、変更の波及の網羅性に機械的な保証がない。XDDP は前版の「機械が候補を出し、LLM は行の意味判定だけ」から進んで、**主要3言語では判定も機械が行う**ようになった（`SPECOUT_SLICE: auto`。設計根拠は ADR-0019）。

AI-DLC の Reverse Engineering と XDDP の specout は**競合ではなく補完**の関係にある。AI-DLC の codekb（全体像・鮮度管理付き）は XDDP の `baseline_docs/` の knowledge・`/xddp-codemap`・`/xddp-survey` に相当し、XDDP の波紋調査に当たるものは AI-DLC にない。

**ただし注意:** これは「母体（既存の大規模コード）に変更を加える」文脈でのみ価値がある。グリーンフィールドでは不要（`DEVELOPMENT_MODE: new` で工程4を飛ばす）。

### 軸5: 配布・バージョニング・アップグレード ★XDDP が明確に劣位

| ツール | 配布 | バージョン固定 | アップグレード | ロールバック・取り外し |
|---|---|---|---|---|
| cc-sdd | `npx cc-sdd@latest` | ✅ npm semver | migration guide | npm でバージョン指定 |
| Spec Kit | `uv tool install ...@vX.Y.Z` | ✅ タグ固定 | `specify self check`／`self upgrade [--tag]` | `self upgrade --tag` |
| OpenSpec | npm／単一実行ファイル | ✅ npm semver | `openspec update [--dry-run]`、`version --check` | npm でバージョン指定 |
| AI-DLC | ネイティブインストーラ | ✅ **プロジェクトごとの pin**（`.aidlc-version`） | `aidlc config` で再生成、リリースチャネル | ✅ **旧版へ戻す手順・プロジェクトからの取り外し・アンインストールを文書化** |
| **XDDP** | `git clone` + `bash setup.sh` | ❌ **なし** | mtime 比較で自動上書き | ❌ **なし** |

**これは XDDP の構造的な弱点で、自己矛盾を含んでいる（前版から変わっていない）。**

- バージョン番号もリリースタグも CHANGELOG もない（2026-12-11 時点でも `VERSION`・`CHANGELOG.md`・git タグは無い）。「どのバージョンの XDDP でこの CR を回したか」を記録する手段がない。
- `setup.sh` は `~/.claude/`（マシン単位のグローバル状態）へコピーするので、プロジェクトごとの固定ができない。なお OpenSpec 2.1 もグローバル配置を推奨に変えたが、npm のバージョンは固定できる。
- 「監査・トレーサビリティ・長期保守」を価値として掲げるツールが、自分自身のバージョン追跡を持たない。AI-DLC は監査を掲げるツールとしてこれを解いており、**比較対象ができたことで欠落がより目立つ**ようになった。

**優先度最高の改善項目はここ。** semver 付与＋`ClaudeCode/.claude/VERSION` 相当のファイル＋`progress.md` へのツールバージョン記録、が最小の一歩。

### 軸6: エコシステム・拡張性

```
Spec Kit   extension 213（コミュニティ）+ preset 45 + bundle + workflow + 4層テンプレート解決
OpenSpec   カスタムスキーマ（成果物の種類と依存を再定義）+ openspec/config.yaml
AI-DLC     工程・エージェント・スコープ・ルール・センサー・ナレッジを設定で追加（コード不要）+ プラグイン
cc-sdd     settings/templates と settings/rules の編集
XDDP       xddp.config.md の設定キー（41個）+ project-rulebook + 独自の CR プロファイル（工程ごとの設定値のみ）
           → 工程の追加・成果物の追加・成果物書式の差し替えは本体 fork のみ
```

**評価:** XDDP は CR プロファイルを定義ファイルにし（`xddp-common/profiles/*.json`、ワークスペースの `xddp-profiles/` に独自の定義）、拡張点が1つ増えた。ただし変えられるのは `STEP_KEYS` に定義された工程ごとの値（ANA と CRS をまとめる・工程5を cross のみ・レビューのラウンド数等）だけで、工程そのものは増やせない。AI-DLC・Spec Kit は工程・ステップそのものをユーザー側で追加できる。

XDDP は「適用ドメインの中立性（必須）」を厳しく規定しているが、裏返すと「ドメイン特化はユーザーができない」。社内単独利用ならこれで問題ない。広げる意図があるなら「中立なコア＋ドメイン特化のオーバーレイ」が必要。

### 軸7: コンテキスト経済 ★XDDP は未計測、AI-DLC に先例あり

XDDP は 1 CR で以下を消費する：

- SKILL.md 合計 9,696行（30ファイル）。`xddp-common/SKILL.md` は 299行に減ったが、共通手順（`procedures/`、計1,728行）を必要に応じて読む
- 主工程ごとに: 生成エージェント1回 ＋ レビュアーサブエージェント（`REVIEW_MAX_ROUNDS`。quick プロファイルでは一部の工程で1ラウンド）＋ フィクサー
- 波紋調査は C／C++／Python のヒットに LLM を使わなくなったので、前版の「波ごとに classifier を最大4並列」は他の言語のヒットだけに縮んだ

`xddp_metrics.py` は `duration_ms`・レビューラウンド数・`reference_bytes` を記録するが、**トークン数は記録していない**。

**AI-DLC は同じ Claude Code の上で、フックから transcript を読んでトークン使用量を台帳に記録している**（`core/hooks/aidlc-fold-usage.ts`・`core/tools/aidlc-usage.ts`）。全ツール呼び出しの前後と Stop で、transcript の新しく追記された部分だけを読み、input・output・cache 作成・cache 読み取りを工程別・モデル別・サブエージェント種別に積む。料金表から USD も出し、工程の完了を記録するときに使用量も書く。前版で「ライブ実行中のスキルからは取得不可能」としていた制約は、スキルからではなく**フックと transcript**から取れば回避できる、という具体的な先例になる（XDDP で同じ方式が使えるかは確かめていない）。

---

## 6. XDDP の正直な評価

### 6.1 他ツールに等価物がないもの

| # | 項目 | 根拠 | 代替可能性 |
|---|---|---|---|
| 1 | **specout（変更の波及調査）** | `xddp-04-specout/scripts/` 本番 17,538行＋テスト 11,957行。下調べ＋波紋調査、C／C++／Python は静的スライスで判定、打ち切りの記録、件数一致の独立回帰検証、調査の採用・取り消し（`/xddp-investigate`） | **なし**。AI-DLC の Reverse Engineering は全体理解の資料で、波及の追跡ではない |
| 2 | **USDM 形式と Excel 往復** | `crs_md2excel.py`／`/xddp-excel2md`／`/xddp-crs-view` | **なし**。AI-DLC は xlsx をナレッジとして読むが、仕様を Excel で往復する機能は確認していない |
| 3 | **ツール開発自体のガバナンス** | plan → AI レビュー → 人承認 → 実装 → ドキュメント更新の強制、ADR 43件 | AI-DLC も `DEVELOPERS.md` で PR の AI レビュー・プレビュー試験・リリースを定めている。「XDDP のみ」とは言えないが、設計判断の記録の厚さは XDDP の特徴 |

### 6.2 前版で XDDP 固有としていたが、AI-DLC にもあったもの

| 前版の主張 | 現状 |
|---|---|
| 決定的処理のスクリプト化（他ツールのワークフロー本体はプロンプト） | AI-DLC は制御フローまでエンジンに持つ。Spec Kit もワークフローエンジンを持つ |
| ツール自身のメタ検証（確認した範囲で XDDP のみ） | AI-DLC は生成物の決定性検査と大規模なテストを持つ |
| 成果物書式の機械検査（ID 一意性・参照整合） | AI-DLC の traceability センサーが、LLM の書いた対応表を要求・受け入れ基準・業務ルール・コードのパスまで要素単位で検査する（同梱は advisory）。XDDP の L1〜L13 と範囲は違うが「機械検査があるのは XDDP だけ」ではない |

### 6.3 弱点（優先度順）

**🔴 P0: 配布・バージョニングが存在しない**（軸5）
前版から変わっていない。AI-DLC は監査を掲げるツールとしてプロジェクト単位の pin・ロールバック・取り外しを持っており、比較すると差が目立つ。**最優先で直すべき。**

**🔴 P0: 単一エージェント依存**
Claude Code 専用。スキル記述が Claude Code の Agent tool／Skill 機構に強く結合している（`subagent_type=xddp-...` の直書き、`~/.claude/skills/` パス直書き）。他4ツールは 7〜49 のエージェントに対応する。AI-DLC は「1つのコア＋ハーネスごとの薄い層（`harness/<name>/`）」で7ハーネスへ生成しており、移植の設計の参考になる（`docs/harness-engineering/09-porting-to-a-new-harness.md`）。

**🟡 P1: 制御フローが LLM の手順書にある**（軸3）
帳簿はスクリプトにあるが、「次に何をするか」は LLM が読む手順書にある。分岐の取りこぼしは refcheck では検出できず、`make smoke-full` は advisory・1工程ずつ・トークン予算が要る。人ゲートで止まることもフックで強制しておらず、LLM が手順に従うことに頼っている。AI-DLC の `orchestrate next／report`（次の工程を純関数で決め、完了は成果物の実在を確かめてから記録し、承認は人の発言の記録を確かめる）のように、工程の遷移と停止条件をスクリプトに寄せる余地がある。

**🟡 P1: テストが後付け（test-after）**
工程7コーディング → 工程8静的検証 → 工程9テスト設計 → 工程10テスト実行。要求書の「4.2 結合テスト」のテスト要求を工程9が TSP のテストケースにし、漏れをスクリプトで検査するようになった（ADR-0043）が、テストが実装の後である構造は変わらない。工程7の `xddp-coder-agent` には実行可能な合否判定がない。cc-sdd は RED→GREEN を強制し、AI-DLC はテスト契約で TDD／BDD／ATDD を選ばせる。思想の違いだが、トレードオフとして ADR に残すべき。

**🟡 P1: 実装フェーズの有界リトライループがない**（軸2）
工程8で設計誤りが検出されると工程6へ差し戻し、人が介在する。cc-sdd の「レビュー却下2回→デバッグ、デバッグ2回→ブロック」のような自動回復パスがない。

**🟡 P1: コンテキスト経済が未計測**（軸7）
トークン計測の手段がない。AI-DLC のフック＋transcript 方式が先例になる。

**🔵 P2: 人ゲートの本数**
15詳細ステップ、主工程ごとに人レビューゲート。`quick` プロファイルは工程をまとめ・レビューのラウンドを減らすが、プロファイルの定義（`STEP_KEYS`）にゲートを変えるキーはなく、ゲートは残る。AI-DLC は express（7工程）・bugfix（6工程）等で工程数そのものを減らし、Construction の定型チェックポイントを止めずに通す選択も持つ。

**🔵 P2: エコシステムがない**（軸6）
拡張点は設定キー・rulebook・CR プロファイルの値。工程の追加には fork が必要。

**🔵 P2: ハンドオフ契約が緩い**
レビューループ（`procedures/review-loop.md`）は、レビュー結果の Section 2 の表に「`⬜ 未対応` の 🔴・🟡 の行」があるかを LLM が読んで継続を判定する。表の列で判定する点は前版より構造化されたが、cc-sdd のような「パースできなければ再ディスパッチ」の規約はない。

### 6.4 他ツールにも同等の仕組みがあるもの（前版からの継続）

| 前版の主張 | 現状 |
|---|---|
| ブラウンフィールド対応 | OpenSpec の delta-first、Spec Kit の永続化モデル＋`converge`、AI-DLC の Reverse Engineering（codekb の鮮度管理と再利用） |
| マルチリポジトリ | OpenSpec Stores（beta）、AI-DLC の `repos.json`＋複数チームによる Unit の構築（2.12.0） |
| プロジェクトメモリ | 全ツールが steering／constitution／config.yaml／5層ルールで対応済み |
| 知見蓄積 | cc-sdd の `## Implementation Notes`（後続タスクへ自動注入）、AI-DLC の学習ループ（人の修正をゲートで確認してルール化） |
| 不具合修正の経路 | XDDP は開発モード `defect`＋`/xddp-01-req-assist`（原因調査→AI レビュー→人の判断→REQ 下書き）を追加。ただし AI-DLC の `bugfix` スコープ、Spec Kit の `bugfix` ワークフローも同じ領域を扱う |

---

## 7. 適性判断

**判断軸は「変更1件のコストと影響範囲」に置く。**

```
                  変更コスト小・影響範囲小  ←→  変更コスト大・影響範囲大
                  （SaaS・アプリ・PoC）        （基幹・組込み・制御・規制）

OpenSpec          ◎◎◎                       ○   （Stores で規模には対応、監査には不足）
GitHub Spec Kit   ◎◎◎                       ○〜◎（preset・ワークフローで規制対応を作り込めば◎）
cc-sdd            ◎◎                        ○   （境界契約は効くが母体調査がない）
AI-DLC            ○  （express 等で軽くできる） ◎◎ （監査・トレーサビリティ・pin は最も揃う。波及調査はない）
XDDP              △                          ◎◎◎（既存の大規模コードへの変更に限る）
```

AI-DLC の右端を ◎◎ としたのは、監査・トレーサビリティ・配布の面では XDDP より揃っている一方、既存の大規模コードへの変更で最もコストがかかる「影響範囲の把握」を機械的に支える仕組みがないため。組み込み・制御系への適用性は確かめていない（Operation フェーズの構成はサービス型のシステム寄り）。

### XDDP を選ぶべき条件（すべて満たすとき）

1. 母体（既存の大規模コード）への変更が主で、**影響範囲の把握が実際にコストの大半を占めている**
2. 設計書・仕様書が法令・契約・社内規程で**成果物として要求される**
3. 非エンジニア（品証・顧客・上流工程）が **Excel（USDM 形式）で仕様をレビューする**運用がある
4. Claude Code に統一できる（他エージェントを併用しない）
5. 1 CR あたり数日〜数週間のリードタイムを許容できる

### XDDP を選ぶべきでない条件（いずれか1つでも該当）

- グリーンフィールド中心（specout の価値がゼロで、工程の重さだけが残る）
- 週次以上の頻度で小変更を出荷する
- 複数の AI エージェントを併用している／する予定がある
- ツールのバージョンを固定・追跡する必要がある（現状不可能）
- チーム外・社外に配布する必要がある（配布機構がない）

### 併用の可能性

XDDP の specout（工程4a）は**単体で価値がある**。`/xddp-survey` は CR 非依存で動く。

> 他ツールで開発しつつ、影響範囲調査だけ XDDP の specout を使う、という併用は構造上可能。
> 特に AI-DLC とは補完関係にある（AI-DLC の codekb は全体理解、XDDP の波紋調査は変更の波及）。
> ただし現状 specout は `xddp.config.md` と `{XDDP_DIR}` 構造に依存しており、単独ツールとして
> 切り出す設計にはなっていない。切り出せば **XDDP で最も外販価値のある部品**になる可能性がある。
> （これは推論であり、実際に切り出しを試みた事実はない）

---

## 8. 推奨アクション

### 優先度 🔴 最高

| # | 項目 | 内容 | 参考 |
|---|---|---|---|
| 1 | **バージョニングの導入** | semver 付与、`ClaudeCode/.claude/VERSION`、CHANGELOG、`progress.md` へのツールバージョン記録 | AI-DLC の `.aidlc-version`・`aidlc config --pin`／spec-kit `self upgrade --tag` |
| 2 | **プロジェクトローカル配置への移行検討** | `~/.claude/` グローバル配置に加え、プロジェクト直下へ配置する選択肢を用意 | cc-sdd／spec-kit／AI-DLC。OpenSpec は両方を選べる |
| 3 | **ハンドオフ契約の厳密化** | レビュー判定を表の読み取りから構造化フィールド（`- VERDICT: PASS \| ISSUES_FOUND`）へ。パース不能なら再ディスパッチ。判定に成果物の指紋を付け、レビュー後に書き換えたら判定を無効にする | cc-sdd `kiro-impl` の Strict Handoff Parsing／AI-DLC の `**Verdict:** READY\|NOT-READY` と成果物の指紋 |

### 優先度 🟡 高

| # | 項目 | 内容 | 参考 |
|---|---|---|---|
| 4 | **トークン計測の確立** | フックから transcript を読み、使用量を `metrics.jsonl` 等に記録する方式を試す | AI-DLC `aidlc-fold-usage.ts`・`aidlc-usage.ts` |
| 5 | **工程の遷移をスクリプトへ** | 「次の工程・停止条件・スキップ」を `xddp_progress.py` 等が返し、SKILL.md はそれに従う形へ。工程の完了は、成果物の実在を確かめるスクリプトを通してだけ記録する | AI-DLC `orchestrate next／report`（`nextInScopeStage`・成果物の実在確認）、Spec Kit のワークフローエンジン |
| 5b | **人ゲートの記録をフックで** | UserPromptSubmit フックで人の発言を記録し、ゲートの承認は「ゲートを示した後に人の発言があるか」をスクリプトで確かめる。発言の意味は LLM が読む前提で、それでも「人が何も言っていないのに進む」ことは防げる | AI-DLC `aidlc-record-human-turn.ts`・`aidlc-state.ts` の承認の前検査 |
| 6 | **実装フェーズの有界リトライ** | 工程7〜8に「検証NG→修正→再検証」の有界ループ（上限付き）を入れ、人への差し戻しを最後の手段にする | cc-sdd の2ラウンド／2デバッグ上限 |
| 7 | **test-after のトレードオフ明文化** | 「工程9が工程7の後にある理由」と「その代償」を ADR に記録。テスト先行を選べるかも検討 | AI-DLC のテスト契約（TDD／BDD／ATDD） |
| 8 | **specout の単体切り出し検討** | `xddp.config.md` 依存を薄くし、CR 非依存で動く影響範囲調査ツールとして独立させる | — |

### 優先度 🔵 中

| # | 項目 | 内容 | 参考 |
|---|---|---|---|
| 9 | **オーバーレイ機構** | 「中立なコア＋ドメイン特化オーバーレイ」。工程・成果物書式を fork せずに足せるようにする | spec-kit の4層テンプレート解決／AI-DLC の工程・センサーの追加 |
| 10 | **知見の自動注入** | 人の修正をゲートで確認してルール化し、次工程のエージェントへ自動で渡す | AI-DLC の学習ループ／cc-sdd `## Implementation Notes` |
| 11 | **人ゲートの削減** | quick プロファイルでゲート**数**を減らせるキーを用意する | AI-DLC の express／チェックポイントの自動通過 |
| 12 | **マルチエージェント対応の抽象層** | `subagent_type`／パス直書きを1箇所に集約し、将来の移植コストを下げる | AI-DLC の `core/`＋`harness/<name>/` |

### 実装済み（前版からの更新）

| 項目 | 現状 |
|---|---|
| Quick Mode／プロファイルシステム | ✅ `CR_PROFILE: full／quick`＋独自の定義（`xddp-profiles/`）、`/xddp-set-profile` |
| Explore フェーズ | ✅ `/xddp-survey`（CR 非依存の母体調査・knowledge／specs 昇格） |
| `QUALITY_GATE_MAX_ITERATIONS` | ✅ `REVIEW_MAX_ROUNDS`（種別ごと） |
| 不具合修正の経路 | ✅ 開発モード `defect`＋`/xddp-01-req-assist` |
| 波紋調査の判定の機械化 | ✅ 静的スライス判定（C／C++／Python） |
| ダッシュボード可視化 | 一部（`/xddp-crs-view` で CRS の HTML ビューア。進捗のダッシュボードはなく `/xddp-status` はテキスト表示） |
| MCP Server 化 | ❌ 未実装 |
| コミュニティ拡張の仕組み | ❌ 未実装 |

---

## 9. 出典

| ツール | 出典（2026-12-11 時点で `git fetch` 済み） |
|---|---|
| cc-sdd v3.1.0 | ローカルクローン `gotalab/cc-sdd` HEAD `e2a0c67`（2026-09-23）。`README.md` / `CHANGELOG.md` / `tools/cc-sdd/templates/agents/claude-code-skills/skills/*/SKILL.md` / `tools/cc-sdd/package.json` |
| GitHub Spec Kit v1.5.0 | ローカルクローン `github/spec-kit` HEAD `b10918fb`（2026-12-10）。`CHANGELOG.md` / `pyproject.toml` / `templates/commands/*.md` / `workflows/`（`speckit/workflow.yml`・catalog） / `{integrations,extensions,presets}/catalog*.json` |
| OpenSpec v2.3.0 | ローカルクローン `Fission-AI/OpenSpec` HEAD `e6dd0c84`（2026-12-11）。`README.md` / `CHANGELOG.md` / `package.json` / `docs/commands.md` / `docs/supported-tools.md` / `docs/agent-contract.md` / `docs/team-workflow.md` / `docs/stores-beta/user-guide.md` |
| AI-DLC v2.12.0 | `awslabs/aidlc-workflows` の `origin/main` `7a04c0b63`（2026-12-11）。ローカルの作業ツリーは更新せず `git archive` で展開して読んだ。`README.md` / `CHANGELOG.md` / `docs/guide/{00-introduction,workflow-profiles,09-rules-and-the-learning-loop,18-install-and-lifecycle}.md` / `core/aidlc-common/stages/**/*.md` / `core/sensors/*.md` / `core/scopes/` / `core/hooks/*.ts` / `core/tools/{aidlc-orchestrate,aidlc-state,aidlc-lib,aidlc-graph,aidlc-directive,aidlc-sensor,aidlc-sensor-schema,aidlc-sensor-traceability,aidlc-sensor-claim-sources,aidlc-usage,aidlc-audit,aidlc-attest,aidlc-review-records,aidlc-utility,aidlc-ooxml}.ts`（該当箇所） / `scripts/package.ts` |
| XDDP | 本リポジトリ（HEAD `1d0a94f`＋未コミットの変更）。`CLAUDE.md` / `README.md` / `ClaudeCode/.claude/skills/*/SKILL.md`（30件）/ `ClaudeCode/.claude/agents/*.md`（23件）/ `ClaudeCode/.claude/skills/*/scripts/*.py` / `xddp-common/procedures/` / `xddp-common/profiles/` / `xddp-01-init/templates/xddp.config.md` / `docs/adr/`（43件）/ `docs/specout-discovery-guide.md` |

**外部の比較記事（前版から継続。今回は再検証していない）**

| 出典 |
|---|
| [Martin Fowler: Understanding Spec-Driven-Development tools](https://martinfowler.com/articles/exploring-gen-ai/sdd-3-tools.html) |
| [Hashrocket: OpenSpec vs Spec Kit](https://hashrocket.com/blog/posts/openspec-vs-spec-kit-choosing-the-right-ai-driven-development-workflow-for-your-team) |

---

## 付録: 数値の実測値一覧

本書中の定量記述の実測方法。

| 数値 | 実測方法 |
|---|---|
| spec-kit integrations 43件 | `integrations/catalog.json` の `integrations` キー数 |
| spec-kit コミュニティ拡張 213件 | `extensions/catalog.community.json` の `extensions` キー数（同梱は `catalog.json` に5件） |
| spec-kit コミュニティプリセット 45件 | `presets/catalog.community.json` の `presets` キー数（同梱は2件） |
| spec-kit ワークフロー 同梱3・コミュニティ5 | `workflows/catalog.json`・`catalog.community.json` の `workflows` キー数 |
| spec-kit 前版からのコミット数 692 | `git log --oneline 4a7341a9..HEAD \| wc -l` |
| OpenSpec 対応ツール 49件 | `docs/supported-tools.md` の Tool Directory Reference 表の行数（ヘッダ・区切り行を除く） |
| OpenSpec 前版からのコミット数 262 | `git log --oneline e062b95..HEAD \| wc -l` |
| cc-sdd 17 skills | `tools/cc-sdd/templates/agents/claude-code-skills/skills/` のディレクトリ数 |
| cc-sdd 8エージェント・14言語 | `README.md` の Supported Agents の記述 |
| AI-DLC 33工程・14エージェント・11プロファイル・監査イベントの種類145 | `docs/guide/00-introduction.md` の Key Numbers 表。145 は `core/tools/aidlc-audit.ts` の `VALID_EVENT_TYPES` の要素数とも一致。工程数は `core/aidlc-common/stages/*/` の `*.md`（3+7+9+7+7）、エージェントは `core/agents/*.md`、スコープは `core/scopes/*.md` の件数と一致 |
| AI-DLC エンジン約29万行（コード約22.5万行）／テスト約72万行・1,384ファイル | `core/tools`・`core/hooks` の `*.ts` の合計行数（290,885。うち空行 13,205・`//` `*` `/*` で始まるコメント行 52,250・残り 225,430）／`tests/` の `*.ts` の合計行数（725,414）／`tests/` の `*.test.ts` の件数 |
| AI-DLC コミット 2,695件 | `git log origin/main --oneline \| wc -l`（初回コミット 2025-11-13） |
| XDDP 30スキル | `ClaudeCode/.claude/skills/*/SKILL.md` の件数 |
| XDDP 23エージェント | `ClaudeCode/.claude/agents/*.md` の件数 |
| XDDP SKILL.md 9,696行 | 上記30ファイルの合計行数。`xddp-common/SKILL.md` は 299行、`xddp-common/procedures/*.md`（32件）は計1,728行 |
| XDDP Python 本番 34,969行／テスト 24,474行 | `ClaudeCode/.claude` 配下の `*.py` を `tests/` の内外で分けた合計行数 |
| XDDP specout スクリプト 17,538行／テスト 11,957行 | `xddp-04-specout/scripts/*.py`／`xddp-04-specout/scripts/tests/*.py` の合計行数 |
| XDDP 11主工程／15詳細ステップ | `xddp-01-init/templates/00_progress-management-template.md` の工程進捗表（1, 2, 3, 4a, 4b, 5, 6a, 6b, 7, 8, 9, 10a, 10b, 10c, 11） |
| XDDP ADR 43件 | `docs/adr/ADR-*.md` の件数 |
| XDDP 設定キー 41個 | `xddp.config.md` テンプレート中の行頭 `^[A-Z_]+:` をユニーク化した件数 |
