# XDDP for Claude Code

Claude Code で XDDP（eXtreme Derivative Development Process）を運用するためのスキル・テンプレート・エージェント定義集です。

## セットアップ

```bash
# 1. リポジトリを取得
git clone <this-repo> xddp

# 2. .claude を ~/.claude に反映
bash xddp/ClaudeCode/setup.sh
```

これで Claude Code 上で XDDP スラッシュコマンドが使えるようになります。

> **実行要件:** Python 3 が必要です。決定的処理スクリプトの大半は標準ライブラリのみで動作しますが、
> `/xddp-md2excel`（CRS→Excel変換。CRS更新のたびに自動実行される。このとき HTML ビューアも一緒に作り直す）・`/xddp-excel2md`
> （Excel→Markdown変換）は `openpyxl` を追加で必要とします。Excel が使えない環境では、代わりに
> 標準ライブラリのみで動作する `/xddp-crs-view`（HTML ビューア／CLI ツリー）が使えます。
> `python3 -c "import openpyxl"` がエラーになる場合、`pip install openpyxl` するか、venv を作成して
> `xddp.config.md` の `MD2EXCEL_PYTHON_BIN` にそのインタプリタパスを指定してください
> （詳細は `xddp.config.md` の「## 5. 実行環境設定」参照）。
> Windows は WSL または Git Bash 経由（POSIX 互換シェル・`grep`/`rg`・`~` 展開が利用可能な環境）を
> 前提とします。ネイティブの cmd/PowerShell 単体には対応していません。

> **任意: 波紋調査のスライス判定（tree-sitter）**  
> `/xddp-04-specout` の波紋調査は、C / C++ / Python のヒットを LLM を使わずに判定します。tree-sitter があれば
> 関数内の静的スライス（スライス判定）、無ければ標準ライブラリのみの規則判定（ヒット行を含む関数を追う）で動きます
> （どちらでも動作し、波数上限・1波の予算は同じ値です）。スライス判定を使う場合は次を実行してください。
> ```bash
> pip install -r ~/.claude/skills/xddp-04-specout/scripts/requirements-slice.txt
> ```
> 既定の `python3` に入れられない場合は venv に入れ、`xddp.config.md` の `SPECOUT_SLICE_PYTHON_BIN` に
> そのインタプリタパスを指定してください（`SPECOUT_SLICE: off` で常に規則判定にもできます）。

> **既存の ~/.claude に設定がある場合**  
> `setup.sh` は、`~/.claude` に無いファイルをコピーし、リポジトリ側の更新日時の方が新しいファイルを上書きします。
> `~/.claude` 側の方が新しいファイルはスキップします。また、以前の版の XDDP のファイル（`setup.sh` に一覧があるもの）を削除します。
> 前に `setup.sh` が置いたファイルのうち、リポジトリから消えたものも削除します（置いたファイルの記録は `~/.claude/.xddp-setup-manifest`）。
> 置いた後に内容が変わっていたものと、記録の無いものは、消さずに場所を表示します。  
> `~/.claude` の XDDP のファイル（`skills/`・`agents/` の同名のファイル）を直接編集していた場合は上書きされることがあるので、
> 実行前にバックアップを取ってください。
> ```bash
> cp -r ~/.claude ~/.claude.bak
> ```
> `~/.claude` 側の方が新しいファイルも含めてリポジトリの内容に揃えたい場合は、手動でコピーしてください。
> ```bash
> cp -r xddp/ClaudeCode/.claude/* ~/.claude/
> ```

## 使い方

対象プロジェクトのディレクトリで Claude Code を起動し、スラッシュコマンドを実行します。

### 標準フロー

CR番号とタイトルを指定して実行します（要求書ファイルがまだない場合は省略可）。

```
/xddp-01-init REQ-2026-001 "モジュール間送信データへの付帯情報追加" path/to/要求書.md
/xddp-02-analysis REQ-2026-001
/xddp-03-req REQ-2026-001
/xddp-04-specout REQ-2026-001
/xddp-05-arch REQ-2026-001
/xddp-06-design REQ-2026-001
/xddp-07-code REQ-2026-001
/xddp-08-verify REQ-2026-001
/xddp-09-test REQ-2026-001
/xddp-10-test-run REQ-2026-001
/xddp-11-specs REQ-2026-001
/xddp-close REQ-2026-001
```

> 不具合の修正は `--mode defect` を付けて始めます。要求書の代わりに不具合報告（`01_requirements/req-assist/DEF-{CR}.md`）が置かれるので、記入してから `/xddp-01-req-assist {CR}` を実行します。原因の調査・AI レビュー・人の判断の後に `REQ-{CR}.md` が下書きされ、人が仕上げてから `/xddp-02-analysis` に進みます。
>
> ```
> /xddp-01-init BUG-2026-010 "起動直後に設定値が反映されない" --mode defect
> /xddp-01-req-assist BUG-2026-010
> /xddp-02-analysis BUG-2026-010
> ```
>
> 開発モード（`change`・`new`・`defect`）は CR ごとに progress.md の `**開発モード：**` 行に入り、`xddp.config.md` の `DEVELOPMENT_MODE` より優先します。

> 要求書ファイル（3番目の引数）は省略できます。省略した場合、`REQ-{CR}.md` はテンプレートに文書番号・タイトル・作成日を自動記入した状態で配置されるので、内容を編集してから次のコマンドに進んでください。引数を一切指定しない場合は、CR番号・タイトル・要求書ファイルパスをAIが対話的に質問します。

各コマンドは AI が成果物を生成→自動レビュー→人レビューゲートの順で進みます。人レビューゲート表示時には、
確信度が低い箇所トップN・前工程からの差分サマリー・推奨レビュー順序と目安時間をまとめた
レビューブリーフ（`.review-brief.md`）が自動生成され、案内文にインライン要約されます。
案内の全文（見る成果物・重点確認箇所・直し方。工程3・5・6 では未決の全件も）は、スクリプトが CR フォルダの `review-request.md` に書きます。チャットの表示が短いときは、`progress.md` の「備考・メモ」のリンクから開いてください。「レビュー完了」の後に消えます。

工程2〜7・9 は、始めに前の工程が終わっているか（状態と、レビューの未対応の 🔴・🟡 の指摘）を確かめます。残っていれば一覧を示すので、止めるか、承知で進めるかを選んでください（進んだことは progress.md の備考に残ります）。一度承知した残りは、内容（工程・状態・ファイル・件数）が同じなら尋ね直さず、1行で知らせます。

#### 途中で止まった工程を続ける

同じコマンドを再実行します。

人レビュー待ちで止まっていたときは、尋ねずにレビューの案内を開き直します。始めからやり直すときは、そこで「作り直す」と入力してください。
それ以外（作成・AI レビューの途中や、止まっている間に元の資料が変わったとき）は、工程2〜7・9 で、終わっている作業を示して次から選べます。

1. 続きから始める: 終わった作業（成果物の作成、AI レビュー1回、修正1回、人のレビュー等）を飛ばします。止まっている間に元の資料（要求書等）が変わっていれば、変わったファイルを示します
2. 作り直す: 今の成果物を `{工程}/work/backup/{日時}/`（工程4〜6・9 は `{工程}/{repo}/work/backup/{日時}/`）に移してから、始めから行います。工程4 は SPO の仕上げ・cross SPO・AI レビューからやり直し（移すのはレビューファイルだけで、cross SPO は写しを残します）、下調べ・波紋調査は入力が変わったところだけ直します。工程7 は、コードを戻さずに、全リポジトリを設計書と照らしてもう一度コーディングします
3. やめる

複数リポジトリの CR では、終わったリポジトリの成果物はそのまま残り、残りだけを作ります。AI レビューの後に人が成果物を直していれば、その成果物の AI レビューをもう一度行います。

- 工程4: 波紋調査が残っている、または採用した調査・足した資料が SPO に入っていないときは、行うかを尋ねます。行うと SPO を仕上げ直し、人のレビューをもう一度行います
- 工程5: 途中で人が足した波紋調査（`/xddp-investigate`）があれば、DSN に反映するかを尋ねます。`--from-step-c` で Step C から続けることもできます
- 工程6: 作り終えた設計書（CHD のファイル）は残し、足りない分だけを作ります。止まっている間に CRS に足した・消した SP も分け方に入れます。人のレビュー待ちの間も `/xddp-06-design {CR} regression` を使えます
- 工程7: 書きかけのコードは、設計書と比べて足りない分だけを書きます。検証は、コード・設計書・検証コマンド・ブランチのどれかが変わっていればやり直します。設計の誤りで差し戻したときは、次の実行で全リポジトリを行います

### 母体調査（CR 非依存）

CR を回さずに母体コードの処理内容を調べる。

```bash
/xddp-survey repo-A module src/auth      # モジュール単位で調査
/xddp-survey repo-A topic g_device_state # 識別子を起点にモジュール横断で調査
/xddp-survey repo-A promote              # 既存の調査結果を昇格のみ実行
```

調査後、結果をどう扱うかを選択する。

| 選択 | 動作 |
|---|---|
| 調査のみ | `{XDDP_DIR}/survey/` に残す。baseline は変更しない |
| knowledge へ昇格 | `baseline_docs/{repo}/knowledge/code-knowledge/` へ登録する |
| specs へ昇格 | モジュール仕様書として `baseline_docs/{repo}/specs/` へ登録する（module スコープのみ） |

CR を1本も回していない母体は `latest-specs/` が空であり、工程4a（スペックアウト）が
参照する `BASELINE_SPECS_DIR` に何も無い状態から始まる。`/xddp-survey` で先に仕様を起こしておくと、
以後の CR の調査精度が上がる。

### 進捗確認

```
/xddp-status REQ-2026-001
```

### ツール自体（スキル・エージェント）を修正したときの動作確認

修正箇所に応じた確認手順は [docs/xddp-tool-verification-checklist.md](docs/xddp-tool-verification-checklist.md) を参照。

#### 開発時テストハーネス（make）

`tools/harness/` はツール自身（`ClaudeCode/.claude/` 配下のスキル・エージェント）を検証する
開発時メタツール。守備範囲を「0トークン層（L1〜L3）」と「LLM 層（L4/L5）」の2グループに分ける。
**環境構築（`claude` CLI・認証・第三者エンドポイント設定）から終了コード一覧・トラブルシューティングまでの詳細手順は [tools/README.md](tools/README.md) にまとめてあるので、初めて実行する場合はそちらを参照してください。**

| コマンド | 内容 | LLM トークン |
|---|---|---|
| `make test` | L1〜L3 一括（全 unittest ＋ `refcheck`）。数秒・git pre-commit 実用圏 | **0** |
| `make lint` | `refcheck` のみ（検査A: `apply` 見出し／B: `subagent_type`・引数契約〔`FIXER_PARAMS` のキーと修正エージェントの入力の照合を含む〕／C: テンプレートプレースホルダー／D: スクリプト↔スキル結線／E: xddp-reviewer チェックリスト遅延ロード契約／F: 設計根拠・変更履歴記述の混入／G: xddp-common/procedures/ とインデックスの整合／H: code-knowledge の宛先のパスを宛先ルーティング表以外が書いていないか／I: HEAD から消えた見出しへの参照の残り〔warning〕） | 0 |
| `make unit` | 全 unittest のみ | 0 |
| `make smoke-harvest [PHASE=NN]` | ブートストラップ: シード起こし（no-assert。初回校正の入口。B） | 予算上限内 |
| `make smoke-full PHASE=NN` | L4/L5 full-run スモーク（隔離HOMEでスキルを実起動・予算ガード付き）。触った1工程のみ | 予算上限内 |
| `make smoke-full-all` | 全通し（init→close。稀。既知の制限あり。詳細は [tools/README.md](tools/README.md) 3.5節） | 予算上限内 |
| `make smoke-calibrate [PHASE=NN] [MODEL=haiku]` | 校正ラン（偽失敗率・トークン実測） | 予算上限内 |

- **実行要件:** `python3`（標準ライブラリのみ）・GNU make。`smoke-full*`／`smoke-calibrate` のみ `claude` CLI と非対話認証用の環境変数が必要（隔離HOME実行のため必須。`make test` は影響を受けない）。認証方法（Anthropic 公式／第三者エンドポイント）・第三者エンドポイント利用時のゴールデン分離・予算と計測の扱いは [tools/README.md](tools/README.md)「2. 事前準備」を参照。
- **git pre-commit フック雛形:** `tools/harness/pre-commit.sample` を `.git/hooks/pre-commit` にコピーして `chmod +x` すると、`ClaudeCode/.claude/` 変更コミット時に `make test`（0トークン層のみ）が自動で走る。full-run（L4/L5）はフックに載せない。
- **L4/L5 は校正済み・有効化済み（2026-07-26・軽量 advisory）。** `make smoke-full PHASE=NN`（NN∈`02`〜`11`）が `SMOKE_TOKEN_BUDGET`=30（C 実測確定）で実走し、工程の主成果物の構造性質を `test-fixtures/golden/phaseNN-single.json` と照合する（違反は人が解釈する **advisory チェック**）。子プラン PLAN-20260726-smoke-full-runner-enablement 参照。
- **校正の実施結果（B→C→D、概要）:** 工程別入口シードは人手オーサリングで確定（B。`--all --harvest` は XDDP の人間参加型ゲートと衝突し自動連鎖でシードを起こせないため）→各シードに `--update-golden` を実走しゴールデンを確定（C。02〜11 の9件）→モデルは Sonnet 単一・`SMOKE_TOKEN_BUDGET` は C 実測から確定し厳密な偽失敗率測定は行わない軽量 advisory 運用とする（D。`close` は成果物 glob の制約により advisory 対象外＝手動検証）。複数工程のゴールデンをまとめて確定する手順・終了コード一覧は [tools/README.md](tools/README.md) を参照。（工程4 のゴールデン `phase04-single.json` は 2026-10-26 のコミット 7059395 で消え、今は無い。PLAN-20261213-smoke-pad-check の 3.7 の手順でユーザーが作り直す。）

### スペックアウト（波紋検索）の詳細仕様

Discovery BFS の検索対象決定方法・判定先（スライス判定・規則判定・LLM 分類）・波数上限と打ち切り記録・中断耐性・コンテキスト管理の詳細は [docs/specout-discovery-guide.md](docs/specout-discovery-guide.md) を参照。

### 人が成果物を直接編集した後に AI レビューしたい場合

```
/xddp-review REQ-2026-001 <ドキュメント種別>
```

| ドキュメント種別 | 対象ファイル |
|---|---|
| `analysis` | `02_analysis/ANA-{CR}.md` |
| `req` | `03_change-requirements/CRS-{CR}.md` |
| `specout` | `04_specout/SPO-{CR}.md` |
| `arch` | `05_architecture/DSN-{CR}.md` |
| `design` | `06_design/CHD-{CR}.md`（インデックス。実体はUR別内容ファイルへの選択を促される） |
| `test` | `09_test-spec/TSP-{CR}.md` |
| `rca` | `01_requirements/req-assist/RCA-{CR}.md`（要求書作成支援の調査報告。途中の報告もレビューできる） |
| `spec` | `latest-specs/` 配下の指定ファイル（対象ファイルを引数で直接指定。省略時は確認される） |

例：

```
/xddp-review REQ-2026-001 design
```

レビュー結果は `{CR}/review/` に出力されます。  
指摘事項を反映する場合は `/xddp-revise` を使います（`spec` は対象外です。`latest-specs/` 配下の
ファイルを直接編集してください）。

### レビュー指摘を成果物に反映したい場合

```
/xddp-revise REQ-2026-001 <ドキュメント種別> [ID,ID,...]
```

レビューファイルが存在する場合、未対応（⬜）の指摘を自動で読み込み一覧表示します。
ID を指定すると該当番号の指摘のみを対象にします。省略すると全ての未対応指摘が対象になります。

レビューファイルが存在しない場合は Claude から「修正箇所を教えてください」と問われるので、
リスト形式で指摘を入力してください。

```
- セクション3.2: 用語を「変更要求」→「変更要求仕様」に統一
- 表1: トレーサビリティ列が抜けている
```

修正後はレビュー記録ファイルの対応状況が ✅ 対応済 に更新され、ドキュメントのバージョンが +0.1 されます。  
修正後に再度レビューする場合は `/xddp-review` を実行してください。

### フェーズ一覧

| コマンド | 引数 | 内容 | 生成する主な成果物 |
|---|---|---|---|
| `/xddp-01-init` | `CR番号 タイトル [要求書.md] [--profile {プロファイル名}] [--mode {change\|new\|defect}]` | CRワークスペースを初期化し、成果物フォルダ・`progress.md`・テンプレートから生成した要求書（`REQ-{CR}.md`）を作成する。`--mode`（位置非依存）で CR の開発モードを指定し、progress.md の `**開発モード：**` 行に入れる（省略時は `xddp.config.md` の `DEVELOPMENT_MODE`、無ければ `change`。引数なしの対話では開発モードも尋ねる。再実行では既存の progress.md の値を使う）。要求書作成支援の種別がある開発モード（`defect`）では REQ を置かず、入力のテンプレート（`01_requirements/req-assist/DEF-{CR}.md`）を置いて次のコマンドを `/xddp-01-req-assist` にする（参照要求書も `req-assist/` にコピーする）。要求書ファイルを指定した場合は参照コピーする（`--profile` は位置非依存。組み込みの `full`・`quick` か `xddp-profiles/` の独自の定義を指定し、`xddp_profile.py validate` で検査して誤りなら止める。省略時は `xddp.config.md` の `CR_PROFILE`（未設定時 `full`）を使用する。定義は `{CR}/profile.json` に写す） | `{CR}/`, `{CR}/progress.md`, `{CR}/profile.json`, `{CR}/01_requirements/REQ-{CR}.md`, `xddp.config.md`, `project-rulebook.md` |
| `/xddp-01-req-assist` | `[CR番号]` | 工程1の要求書作成支援（開発モードに種別がある CR だけ。今は `defect`＝不具合の修正）。入力（不具合報告 `req-assist/DEF-{CR}.md`）の記入を `check-input` で確かめ → 2a 見立て（調査エージェント `xddp-req-assist-defect-agent` が報告 `RCA-{CR}.md` と流れの図 `RCA-{CR}-flow.md` を書く）→ 2b 会話による調査（スキル自身が人と会話する。観測のための一時的な変更・ビルドは人が了解したものだけ AI が行い、試行ファイル `trials/` と台帳に残す。経緯は `RCA-{CR}-history.md`）→ 原因を人が確定したら 2c まとめ（特定できなければ保留）→ 2d 対策の方向性の検討（判断 D-1〜D-5。D-1 が「直さない」なら `/xddp-abort` を案内、「仕様を変える（別の CR で）」なら人の了解を得て引き継ぎファイルを作り `/xddp-abort`・`/xddp-01-init` を入れ子で呼ぶ）→ AI レビュー（`RCA`）→ 人の確定 → `xddp-req-draft-agent` が `REQ-{CR}.md` を下書きし、`check-draft` が種別の必須小見出し（`defect` は 4.2「対策の確認（再現テスト環境）」・6.「対策の方向性」）を検査する → 人が REQ を仕上げて `/xddp-02-analysis` を実行する（始めに編集が終わったかを確認し、工程1を ✅ 完了にする）。再実行では `state` がファイルの中身から決めた選択肢で続きから始める。一時的な変更の片付けの漏れは `changes` が台帳と VCS で照らして示す。種別ごとの違いは `kinds/{name}.json` にあり、スキルは種別名で分岐しない（[ADR-0042](docs/adr/ADR-0042-cr-development-mode-and-req-assist.md)・[ADR-0044](docs/adr/ADR-0044-defect-investigation-dialogue.md)） | `01_requirements/req-assist/RCA-{CR}.md`・`RCA-{CR}-flow.md`・`RCA-{CR}-history.md`・`trials/`・`review/rca-review.md`、`01_requirements/REQ-{CR}.md`（下書き） |
| `/xddp-02-analysis` | `[CR番号]` | 始めに要求書の編集が終わったかを確かめて工程1を ✅ 完了にする。途中で止まった後の再実行では、続きから始めるか作り直すかを選べる（人レビュー待ちなら案内を開き直し、そこで「作り直す」も選べる）。既存の仕様の名前の一覧から関係しうるものを選んで参照し、参照しなかったものを人に示す。要求書を読み込み、UR/SR/SP 分類・曖昧点・実現可能性を含む要求分析メモ（ANA）を生成。AI レビューループの後に、曖昧な点（「要確認」の行）を人に尋ねて回答を ANA に記録し、本文に反映してもう一度 AI レビューする（未回答の点は CRS で `❓ 未決` になる）。その後、人レビューゲートで停止する。ゲートの後の最終レビューで重大な指摘が残れば、AI に直させるかを選べる（CR プロファイルの `steps.2.merge_crs: true`〔`quick`〕: 工程3と統合し軽量 ANA＋CRS を生成、CRS へ AI レビュー〔`quick` は1ラウンド〕のみ実施。人レビューゲートは設けないが、project-rulebook 追記候補の確認はこの経路でも行う） | `ANA-{CR}.md`, `CRS-{CR}.md`（`quick` の場合のみ） |
| `/xddp-03-req` | `[CR番号]` | ANA を元に USDM 形式の変更要求仕様書（CRS）を作成。AI レビューループ後に人レビューゲートで停止する（ゲートの前に、確認用の Excel・HTML を作って案内する。人が Excel を直していれば、取り込むかを尋ねる）。ゲートの後の最終レビューで重大な指摘が残れば、AI に直させるかを選べる。既存の処理に左右される未決は残して、工程4 の後に `/xddp-revise {CR} req` で決められることも案内する。途中で止まった後の再実行では、続きから始めるか作り直すかを選べる。人レビュー待ちなら案内を開き直し、そこで「作り直す」も選べる（`DEVELOPMENT_MODE: new` の場合、SP は Before/After ではなく単一の仕様記述になる。`merge_crs: true`〔`quick`〕: 工程2に統合されスキップ） | `CRS-{CR}.md`, `CRS-{CR}.xlsx`, `CRS-{CR}-view.html` |
| `/xddp-04-specout` | `[CR番号] [エントリポイント...]` | 母体コードを調査し、変更影響範囲を特定するスペックアウト文書（SPO）を生成。CRS にフィードバックする。母体調査の本体は下調べで、波紋調査はその周りを機械的に確認する追加の調査。初回実行（初回の波紋調査 `ripple/initial/` も `work/no-ripple.json` も無い repo）は ① 下調べ（Step A-Prelim。`xddp-specout-prelim-agent` が CRS から関係する処理を推論して母体を読み、`SPO-{CR}.md`・`modules/` を波紋調査に依存する節を除いて書き、根拠付きのシード候補を出す。あわせて、CRS の変更でコード上で変わる事実〔データ・状態・単位・タイミング・列挙値〕と、それを使う側の仮説を、知見〔共有の知見・一緒に直す箇所の知見・既知制約〕・ユースケース・CRS・コードから立ててコードで確かめ〔関係あり／関係なし（根拠）／確認できず〕、影響仮説のファイル `SPO-{CR}-hypotheses.md` に書く。完了しなかった repo は波紋調査・SPO の仕上げへ進まずに停止し、再実行で下調べからやり直す。続けて仮説の確認〔`impact_hypotheses.py check` が書式・一緒に直す箇所の知見の漏れ等を機械検査し、型のフィールドの変更は工程6 の一緒に直す候補と同じスクリプト `specout_fieldtrace.py candidates --stage specout` で確認対象を出す。不足があれば下調べのエージェントを `PRELIM_MODE: hypotheses` で1回起動して確かめさせる〕）→ ② シード候補表の作成（discovery-setup）→ ③ シード確認（Step A-Seed。影響仮説の要約〔件数・確認できず・関係なしの行。人は判定を直し、仮説を足せる〕と、`seed-preview` でヒット数を試算した候補表と repo ごとの波紋調査の要否〔既定は行う〕を提示し、人が採用・除外・追加を確定する。「`{repo}`: 波紋調査なし」と指示した repo は波紋調査を行わず、下調べ資料で工程4a を完了する〔印 `work/no-ripple.json` を書く。影響範囲は下調べで読んだ範囲に限られる〕。「中断する」を選ぶと波紋調査を始めずに ⏸ 中断で終了し、再実行で Step A-Seed から再開する。`SPECOUT_SEED_GATE: false` なら提示のみで全 repo の波紋調査へ進む〔採用0件・全件ヒット過多または予算超過の repo がある場合は確認する〕。採用したシードと同じ関数ポインタの欄に登録される別の関数〔同じ呼び出し口の関数。`specout_slice.py callslot-candidates` が決定的に求め、シードと同じ関数・変数・定数を使うものをおすすめにする〕があれば、登録の行・呼び出し口とともに提示し、repo ごとに調べるかを選ぶ〔既定は行わない。「おすすめで行う」「`X`, `Y` で行う」と答えると、初回の波紋調査の後に別の調査 `callslot` を浅く〔`SPECOUT_CALLSLOT_MAX_WAVE_DEPTH`。既定2波〕調べて採用する。`SPECOUT_SEED_GATE: false` では選べない〕）→ ④ 波紋調査（波紋調査を行う repo のみ。波紋調査は1回＝1フォルダ `ripple/{調査}/` の独立した記録で、`ripple/runs.json` に名前・由来・シード・採用の有無を記録する。工程4a は初回の調査 `initial` を `run-add`・`init` で作って波ループ〔共通プロシージャ「## Ripple Wave Loop」〕で調べ、完了したら調査ごとの出力〔方式検討エージェント向けの上限つきの要約 `ripple-digest.md`・人向けの全量・検証スイープ・伝播グラフ〕を作って採用する。C / C++ / Python のヒットは LLM を使わずにスライス判定〔tree-sitter〕または規則判定で判定し、それ以外の言語のヒットだけを classifier が LLM 分類する。1波のヒット予算〔`SPECOUT_WAVE_HIT_BUDGET`〕・LLM 分類の上限〔`SPECOUT_LLM_HIT_BUDGET`〕を超えた分は優先順位の低いシンボルから打ち切り、波数上限〔`SPECOUT_MAX_WAVE_DEPTH`。既定6波〕に達したら一時停止せず、残りを discovery-log の「## 打ち切り記録」に残して自動完了する。上限を上げて再実行すると打ち切ったところから続ける）→ ⑤ SPO の仕上げ（Step A-Document。共通プロシージャ「## Specout Finish」。SPO の波紋調査の欄は採用した調査の合算で作る。スクリプトが採用した調査の合算を機能〔モジュール〕単位に要約し〔`ripple-summary`。人向けの全量 `ripple-summary.md` は上限なしで、LLM には渡さない〕、シードが直接参照するのに下調べの資料に無いファイルがあれば `xddp-specout-prelim-agent` を追加下調べ〔`PRELIM_MODE: additional`。repo ごとに1回。対象は repo ごとの累計で `SPECOUT_MAX_AFFECTED_FILES` 件まで。超えた分と資料にできなかった分は SPO §5.0 の ⚠️ と §9 で知らせる〕で起動して資料を書かせる。`assemble-spo` が SPO のスクリプトが書く欄〔§5.0 の波紋調査の要約は最大30行。§5.2・§5.5 は資料のあるモジュールのファイルだけ。§5.8 は影響仮説の要約で最大30行。`SPECOUT_SLICE_PYTHON_BIN` の Python で判定エンジンの確認が失敗し、設定しない場合と同じ Python で候補を作ったとき、またはその Python でも失敗して候補を作らずに検査したときは、その旨を ⚠️ で注記する。人が影響仮説のファイルを直していれば、一緒に直す候補を作り直して再検査してから書く〕・資料のある各モジュール資料の「波紋調査の結果」節〔最大30行〕・版の確定を書き、`xddp-specout-document-agent` を1回起動して SPO の LLM が書く欄〔§2〜§4・§5.3・§5.4・§5.6・§5.7・§7。関係ありの影響仮説で CRS に無い外から観測できる変更は §7 へ、確認できずの仮説は §9 へ〕と funcmap を書き、検証スイープ〔`verify-sweep`〕と伝播グラフ〔モジュール単位〕・関数単位の階層表〔`ripple-trace`。LLM には渡さない〕は調査ごとに作り、採用した各調査の検証スイープの未記録ヒット・未実施は SPO §9 に記録する。シードの直接参照ファイル数が `SPECOUT_MAX_AFFECTED_FILES` を超えたら CR の分割を推奨する警告を出す〔処理は止めない〕。配置は成長型で、資料のある〔台帳の〕ファイル数が閾値を超えた単位だけを分割へ移し、波紋調査で届いただけで資料の無いモジュールは `modules/` に作らない。採用した調査が0件の repo は下調べの資料だけで SPO を仕上げる〔`assemble-spo` が「波紋調査を行っていない（人の判断。`work/no-ripple.json`）」「波紋調査を実行できなかった（判定エンジンの確認が失敗。`work/ripple-unavailable.json`）」「初回の波紋調査が途中」「採用した波紋調査が無い（人の判断）」の優先順位で書き分ける。初回の波紋調査を実行できなかった・途中の repo は、他に採用した調査があっても §5.0 と §9 に ⚠️ を書く〕）→ ⑥ SPO の AI レビュー（複数リポジトリの CR で cross SPO が未作成なら、レビューを始めずに停止する。機械検査 `artifact_lint.py --doc-type SPO` の結果と、LLM は影響範囲の十分性〔L1〕・設計への申し送り〔L2〕の2項目だけ）の順に進む。再実行では、モジュール資料（人の修正を含む）・文書化済みファイル台帳・累積観察メモを保持し、SPO のスクリプトが書く欄とモジュール資料の「波紋調査の結果」は毎回作り直し、SPO の LLM が書く欄と funcmap は入力（台帳・波紋調査の要約・CRS・エントリポイント）が変わったか前回の document agent が成功していない場合だけ書き直す（`work/no-ripple.json` の repo は再実行でも SPO の仕上げだけを行う）。クロスリポジトリ伝播は、消費 repo に新しい調査 `cross-{提供 repo}-{n}` を作って採用する。判定エンジンの確認（probe）は、`SPECOUT_SLICE_PYTHON_BIN` の Python で失敗したら設定しない場合と同じ Python で続け、それでも失敗したら工程を止めずに波紋調査（とクロスリポジトリ伝播・同じ呼び出し口の関数の調査・波数上限の更新）を見送り、下調べ資料で SPO を仕上げて工程4b まで進む（シード確認の関門は残す。印 `work/ripple-unavailable.json` を書き、⚠️ は SPO §5.0・§9・Step A3・Step E・progress.md の履歴に残る。環境が直った実行で印を消す。直した後は `/xddp-investigate {CR} ripple --adopt` で波紋調査を足すか、再実行で下調べからやり直す）。既にある初回の調査で判定エンジンが使えない repo（tree-sitter が無い・確認が失敗・波ループの exit 5）も、止めずに初回の調査を途中のまま SPO を仕上げ、再実行で波ループの途中から続く。設計根拠は [ADR-0040](docs/adr/ADR-0040-engine-fallback-and-skip.md)。工程4a の後にシンボルを足して調べる・調査を採用・取り消す・取り除く場合は `/xddp-investigate` を使う。設計根拠は [ADR-0023](docs/adr/ADR-0023-specout-two-layer-output.md)・[ADR-0025](docs/adr/ADR-0025-specout-ripple-runs.md)・[ADR-0031](docs/adr/ADR-0031-specout-impact-hypotheses.md)（影響仮説）。下調べの調査範囲・探索深さは CR プロファイルによらず同一（`quick`〔`steps.4a`〕: SPO 文書の記載量とシーケンス図の粒度を簡略化〔`spo_detail: brief`〕・SPOレビュー1ラウンド・レビュアーの基準を網羅性だけ緩和。完了時に定義の `fit_check` に従って規模を判定し、切替先の定義と変わることを添えて `/xddp-set-profile` を案内する〔`xddp_profile.py fit-check`〕）。工程4b の CRS 更新の後に、CRS から消えた要素・足した SP・書き換えた SP を下流の成果物へ派生させる（共通プロシージャ「## Propagate CRS Changes」）。完了の報告で、CRS に残った未決の一覧を示す | `SPO-{CR}.md`, `SPO-{CR}-funcmap.md`, `SPO-{CR}-hypotheses.md`（影響仮説の全量。下調べが書き、人が判定を直せる。cross には作らない）, `04_specout/{repo}/ripple/runs.json`（調査の記録。スクリプトだけが書く）, `04_specout/{repo}/ripple/{調査}/`（調査ごとの `discovery-log.md`・`ripple-digest.md`〔LLM 向けの要約〕・`ripple-summary.md`〔全量。人向け〕・`ripple-graph.md`・`ripple-tree.md`〔伝播の経路。人向け〕・`work/`〔`bfs-state.json`（真実）＋`bfs-state.md`（自動生成ビュー）、per-wave metrics の `metrics.jsonl`、波ごとの一時ファイル `waves/wave-{N}-*.json`、`verify-sweep.json`・`ripple-summary.json` 等〕。取り除いた調査は `ripple/_removed/` に退避）, `04_specout/{repo}/ripple-summary.md`（採用した調査の合算の全量。人向け）, `CRS-{CR}.md`（更新）。中間ファイルは `04_specout/{repo}/work/`（下調べ索引 `prelim-index.md`（存在＝下調べ完了の印）・累積観察メモ `observation-memo.md`・文書化済みファイル台帳 `documented-files.md`・シード候補表 `seed-candidates.md`（Step A-Seed で人が採否を編集しうる）・`seed-unsupported.json`・`module-assignments.json`・初回の波紋調査を作らない印 `no-ripple.json`・判定エンジンを確認できずに初回の波紋調査を作らなかった印 `ripple-unavailable.json`（環境が直った工程4a の実行が消す）・波紋調査の要約 `ripple-summary.json`（採用した調査の合算）・追加下調べが関係なしと判断したファイルの記録 `prelim-gap-reviewed.md`・SPO の仕上げの記録 `specout-finish.json`・採用・取り消しの前に退避した SPO `spo-backup/`・document agent の入力の指紋 `assemble-inputs.json`・document agent に渡すエントリポイントの累積 `doc-entry-points.json`（以前の指定を外すときは人が編集する）・統合パスの追加下調べの下書き `module-drafts/`（SPO へ差し込んだ後に削除）・仮説の確認の出力 `hypotheses/`（`check.json`・提示の本文 `digest.md`・`elements.json`・一緒に直す候補の `cochange-candidates.*`・§5.8 の本文 `spo-section.md`）・下調べに渡すユースケースの一覧 `usecases.md` 等。下書き以外は削除せず残す。ただし `hypotheses/` は仮説の確認のたびに作り直す。人は候補表以外を通常参照しない）と `04_specout/cross/work/`（`cross-propagation-targets.json`／`cross-propagation-log.json`。マルチリポジトリ・共有インタフェース検出時のみ）に出力 |
| `/xddp-05-arch` | `[CR番号] [--detail \| --from-step-c]` | 実装方式を複数案比較し、推奨方式を決定する実装方式検討メモ（DSN）を生成。要求書の「6. 制約条件」（不具合の修正では「対策の方向性」）が書かれていれば方式検討エージェントと DSN のレビューに渡し、各案が制約の中にあるかを書かせ、外れる案は人の判断を求める（`xddp_req_assist.py req-section`。開発モードによらない。[ADR-0044](docs/adr/ADR-0044-defect-investigation-dialogue.md)）。AI レビューループ後に人レビューゲートで停止する。ゲートの後の最終レビューで重大な指摘が残れば、AI に直させるかを選べる。直したら、もう1回だけレビューする。方式検討エージェントが、案で変える既存の識別子の広がりを確かめる波紋調査を申告した場合は、人の許可を得て案ごとの調査（`arch-{案}`。SPO には入れない）を行い、エージェントが要約 `ripple-digest.md` を DSN の影響範囲・QCD に反映する（Step A-ripple。1ラウンド。判定エンジンの確認が失敗したら調査の行だけを作って申告を失敗として扱い、案は「未検証」のまま進む。環境を直した後に `/xddp-investigate {CR} ripple --name {名前}` で続ける）。Step C で採用案の最新の調査を採用し（前に採用していた別の案の調査は取り消す）、採用が変わった repo の SPO を仕上げ直してから CRS へフィードバックする。Step C の SPO の仕上げで止まった場合は `--from-step-c` で Step C から再開する。`--detail` を指定すると、既存の全案（approach-*.md）に構造体関連図・主処理シーケンス図を統一粒度で追記する（`steps.5.run: cross-only`〔`quick`〕: per-repo の方式比較をスキップ。マルチリポジトリで cross SPO がある場合は cross DSN のみ生成する）。Step C の CRS への反映の前後で、CRS から消えた UR・SR・SP が CHD・TM・TSP に残っていれば派生させ（CRS に足した SP が CHD・TM・TSP（工程7 より後ならコード）に無ければ、置き先を示して人の了解を得てから、その SP の分だけを足す。CRS で書き換えた SP（下流を作った時点の記録と照らす）があれば、全 repo の下流の場所を示して人に確かめる〔人が選べば、その時点である CHD・TSP・コード（コードは工程7 を始めた後だけ）を AI が直す。ふつうはまだ CHD が無く、AI が直すのはリポジトリ間の構成での cross DSN だけ。リポジトリ間のインタフェースに及ぶときは、人が確かめてから cross DSN から直す〕。DSN を作る前に記録を取る。共通プロシージャ「## Propagate CRS Changes」）、DSN に残る消えた ID を追加の要素にしない | `DSN-{CR}.md` |
| `/xddp-06-design` | `[CR番号] [regression [--repo リポジトリ]]` | DSN を元にBefore/After設計（インタフェース定義・図、実装コードは書かない）の変更設計書（CHD）を作成。CHD §4 で型のフィールドを追加・変更・削除する場合は、同じ型や写し先の型のフィールドを並べて扱う関数（出力・写し・初期化等）・写し先の型・丸ごとの写しを一緒に直す候補としてスクリプトで列挙し、§4 に変更として足すか §4.1 に理由を書く（Step A2.5。C/C++/Python。工程7 の後は候補を報告するだけ。判定エンジンの確認が失敗したら候補を算出せずに注記を残して進み、環境を直した後に `regression --repo` で算出し直す）。CHD §4 の変更シンボルから回帰の候補を算出し（採用した波紋調査と直接の参照元の検索。資料の有無に依らない）、CHD §7 に回帰の確認項目、§7.1 に確認項目にしなかった候補と理由を書く（Step A3）。AI レビューループ後に人レビューゲートで停止する（`DEVELOPMENT_MODE: new` の場合、Before設計は「新規実装のため対象外」表記になり、Step A3 は行わない。ゲートの後の最終レビューで重大な指摘が残れば、AI に直させるかを選べる。直したら、もう1回だけレビューする。`quick`〔`steps.6a`〕: DSN 不在で単一設計案・CHD 簡略化〔`light_doc`〕・レビュー1ラウンド・レビュアーの基準を網羅性だけ緩和・回帰の候補は直接の参照元・利用元だけ〔`regression_max_distance: 1`〕）。`regression` は一緒に直す候補と回帰の範囲だけをやり直す（CHD §4・採用した波紋調査・設定を変えた後）。Step C の CRS への反映の前後で、CRS から消えた UR・SR・SP の CHD・TM・TSP の残りを消し（CRS に足した SP が CHD・TM・TSP（工程7 より後ならコード）に無ければ、置き先を示して人の了解を得てから、その SP の分だけを足す。CRS で書き換えた SP（下流を作った時点の記録と照らす）があれば、全 repo の下流の場所を示して人に確かめる〔人が選べば、その時点である CHD・TSP・コード（コードは工程7 を始めた後だけ）を AI が直す。リポジトリ間のインタフェースに及ぶときは、人が確かめてから cross DSN から直す〕。CHD を作る前に記録を取る。共通プロシージャ「## Propagate CRS Changes」。共有の場所は人に尋ねる）、CHD に残る消えた ID を追加の要素にしない | `CHD-{CR}.md`（インデックス）＋ `CHD-{CR}-{UR-ID}[-{N}].md`（UR別内容ファイル）, `cochange-candidates.md`（一緒に直す候補の全量）, `regression-candidates.md`（回帰の候補の全量）, `CRS-{CR}.md`（フィードバック更新） |
| `/xddp-07-code` | `[CR番号]` | CHD に基づいてソースコードを変更し、静的検証（設計適合・コード品質・セキュリティ、および `VERIFY_LINT_COMMAND`/`VERIFY_BUILD_COMMAND`/`VERIFY_TYPECHECK_COMMAND` 設定時は lint/build/型検査コマンドの実行）を実施する。CRS に未決の項目（`❓ 未決`・`🔍 要検討`・「5. 未決事項」の行）があれば、開始前に一覧を示して進めるかを人に尋ねる（`VCS_TYPE: git`（既定 `auto`）の場合、開始時に作業ブランチ `{VCS_BRANCH_PREFIX}{CR}` を自動作成/切替し、完了時に自動コミットする）。開始時に repo ごとにコードを書く前のコミットを記録し（`07_coding/{repo}/work/base-commit.json`）、CRS から消えた UR・SR・SP が CHD・TM・TSP に残っていれば、示して派生させるか工程を止めるかを尋ねる（CRS に足した SP が CHD・TM・TSP（工程7 より後ならコード）に無ければ、置き先を示して人の了解を得てから、その SP の分だけを足す。CRS で書き換えた SP（下流を作った時点の記録と照らす）があれば、全 repo の下流の場所を示して人に確かめる〔人が選べば CHD・TSP を AI が直す。コードはこの工程が CHD から書くので直さない。リポジトリ間のインタフェースに及ぶときは、人が確かめてから cross DSN から直す〕。コードを書く前に記録を取る。共通プロシージャ「## Propagate CRS Changes」。[ADR-0048](docs/adr/ADR-0048-crs-deletion-downstream-propagation.md)）。coder は、CHD の誤り・不足のために SP を満たせないときは最小限だけ直し、理由をコーディングメモの「## 設計書に無い変更」に書く。要求かリポジトリ間の約束を変えるしかないものは実装せず、検証の前にまとめて人に尋ねる（「変える」と答えると差し戻して止まる）。変更ファイルを CHD と照らし、CHD に無い変更（テストを含む）は NG にせず、完了の報告に一覧で示す（CHD に戻す・取り消す・そのまま残すを人が選ぶ。[ADR-0060](docs/adr/ADR-0060-undesigned-changes.md)）。文書どうしの食い違いは、コードが仕様を満たしていれば NG にせず、一覧で示す。 | 実装ファイル群, `SCOPE-{CR}-{repo}.md`（照らせたときのみ）, `CONFIRM-{CR}.md`（「要確認」があるときのみ）, `TOOLRUN-{CR}-{repo}.md`（`VERIFY_*_COMMAND` 設定時のみ） |
| `/xddp-08-verify` | `[CR番号]` | xddp-07-code の自動検証と同一内容の静的検証（設計適合・コード品質・セキュリティ、および設定時は lint/build/型検査コマンドの実行）を人が任意のタイミングで手動実行する（`xddp-07-code` と同じ作業ブランチ切替を行う。失敗しても検証は続行する）。CHD に無い変更は `/xddp-07-code` と同じく NG にせず、一覧で示す。文書どうしの食い違いは、コードが仕様を満たしていれば NG にせず、一覧で示す。人が選んだファイルは退避してから取り消す | `VERIFY-{CR}-{repo}.md`, `SCOPE-{CR}-{repo}.md`（照らせたときのみ）, `CONFIRM-{CR}.md`（「要確認」があるときのみ）, `TOOLRUN-{CR}-{repo}.md`（`VERIFY_*_COMMAND` 設定時のみ） |
| `/xddp-09-test` | `[CR番号]` | テスト仕様書（TSP）を生成し（回帰テストは CHD §7 の確認種別「回帰」の行から作る。回帰の範囲が古ければ先に確認する。要求書の「4.2 結合テスト」のテスト要求を TSP 3.5 のテストケースにし、漏れをスクリプトで検査する。CHD §3 だけに書かれたテストと、コーディングメモの「## 設計書に無い変更」もテストケースにする。各テストケースに実施者〔AI／人〕を持たせる）、AI レビューループ（cross の TSP を含む）後に人レビューゲートで停止する（テスト実行は `/xddp-10-test-run` で行う。`DEVELOPMENT_MODE: new` の場合、回帰テストは新規コンポーネント間の依存整合性テストに置き換わる）。ゲートの後の最終レビューで重大な指摘が残れば、AI に直させるかを選べる。直したら、もう1回だけレビューする。開始時に、CRS から消えた UR・SR・SP が CHD・TM・TSP に残っていれば、示して派生させるか工程を止めるかを尋ねる（CRS に足した SP が CHD・TM・TSP（工程7 より後ならコード）に無ければ、置き先を示して人の了解を得てから、その SP の分だけを足す。CRS で書き換えた SP（下流を作った時点の記録と照らす）があれば、全 repo の下流の場所を示して人に確かめる〔人が選べば CHD・コードを AI が直す。TSP はこの工程が作るので直さない。続きから再開したときは、作り終えた TSP だけを直す。リポジトリ間のインタフェースに及ぶときは、人が確かめてから cross DSN から直す〕。TSP を作る前に記録を取る。共通プロシージャ「## Propagate CRS Changes」） | `TSP-{CR}.md` |
| `/xddp-10-test-run` | `[CR番号]` | レビュー確定済み TSP に基づきテストを実行し、不具合修正→TM/CRS フィードバックを実施する（実施者が人のテストケースは実行せず、人の結果を受け取って TRS に書く。後で入れる場合は中断し、再実行で AI のテストを繰り返さずに続ける。人の NG もテスト実行役が原因を分析し、NG の種別で次の案内を分ける。自動テストのコードは対象のリポジトリの既存のテストの置き場所に置く〔cross は `10_test-results/cross/tests/`〕。全テストパス時に自動コミットする。TM のテストケース列は `{repo}/TC-001` の形で書き、CRS の Excel・HTML を作り直す）。開始時に、CRS から消えた UR・SR・SP が CHD・TM・TSP に残っていれば、示して派生させるか工程を止めるかを尋ねる（CRS に足した SP が CHD・TM・TSP（工程7 より後ならコード）に無ければ、置き先を示して人の了解を得てから、その SP の分だけを足す。CRS で書き換えた SP（下流を作った時点の記録と照らす）があれば、全 repo の下流の場所を示して人に確かめる〔人が選べば、その時点である CHD・TSP・コード（コードは工程7 を始めた後だけ）を AI が直す。リポジトリ間のインタフェースに及ぶときは、人が確かめてから cross DSN から直す〕。共通プロシージャ「## Propagate CRS Changes」。工程7 より後ならコードも戻す） | `TRS-{CR}-{NN}.md`（NN=実施回数） |
| `/xddp-11-specs` | `[CR番号]` | CR で変更された仕様を `latest-specs/` に反映・生成する。Kruchten 4+1 ビューモデルに基づいた多階層ディレクトリ構造（system/use-cases, {repo}/overview, {repo}/{module}, cross/interfaces 等）を生成・更新する。入力（どのモジュール資料を latest-specs のどのディレクトリへ書くか）は `spec_version_delta.py sources` の一覧で決め、モジュールの同一性は spec.md の `module-dir`（モジュールの範囲）で決める。latest-specs の変更は、最初の実行の時点の基準と比べて `spec_changes.py record` が progress.md の更新一覧・削除一覧に記録する（LLM が一覧を書かない）。廃止候補は母体から消えたモジュールと、今の CR が取り下げ・廃止を示したユースケースだけ。AI レビュー（バッチ単位。SPO も参照）後に人レビューゲートで停止し、人が `latest-specs/` を直接編集した場合（`CHANGED` 検知）はバッチ単位で最終レビューを1回実施する | `latest-specs/` 配下の各仕様書（spec.md・state-machine.md・structure.md・sequences/・overview/・system/use-cases/ 等） |
| `/xddp-close` | `[CR番号]` | 工程の気づきをバックログへ集約し、知見ログを更新して CR を完了する（要求書作成支援で不具合事例の下書きがある CR では、採った方式と確認の結果を足して「完了」にし、Step D の後に `{DOCS}/defect-cases/` に昇格するかを尋ねる〔Step C8〕。気づきは今の CR の成果物・progress.md と、今の CR が latest-specs に足した項目から集める。今の CR の IDEA・LL が既にあれば追記しない。知見ログ・バックログの表は `promote.py index` が作り直す。クローズ前に未コミット変更を最終コミットする。成果物昇格は `promote.py`（決定的処理）が担当し、AI_INDEX.md は人の「クローズ完了」の後（Step D2）に `ai_index.py` が `{DOCS}` から作り直し、project-rulebook upsert・code-knowledge 昇格等の知識命名判断のみエージェント（`xddp-close-knowledge-agent`）が担当する。一緒に直す箇所（`_cochange/`）の昇格〔Step C3.7。`cochange_knowledge.py collect` が出どころ＝工程6 の一緒に直す候補で CHD §4 に足したもの・工程4a の後に CHD で増えた変更・テストで見つかった漏れ・影響仮説を集め、`xddp-close-knowledge-agent` と並列に起動する `xddp-close-cochange-agent` が登録するか・変えるもの・理由を提案の表に書き、`cochange_knowledge.py upsert` が検査〔`--check-only`。誤り・漏れがあればエージェントを1回だけ再度呼ぶ〕してから書く。知見から立てた影響仮説で確かめた関係は LLM を使わずに再確認として回数を更新する。`DEVELOPMENT_MODE: new` では行わない。結果は Step D で示す〕） | `improvement-backlog.md`（更新）, `lessons-learned.md`（更新）, `baseline_docs/{repo}/knowledge/code-knowledge/_cochange/`（一緒に直す箇所の知見。更新）, `pending-items/COCHANGE-{CR}.md`（提案の表）・`pending-items/cochange/`（出どころの中間ファイル） |
| `/xddp-abort` | `[CR番号] [, 中止理由]` | 完了見込みのない CR を理由付きで中止し、VCS 後片付けを案内する（再開しない前提）。要求書作成支援の試行がある CR では、一時的な変更の台帳と VCS の照合結果（片付けの漏れ）を示す（`xddp_req_assist.py changes`）。工程1 の 2d で「直さない」「仕様を変える（別の CR で）」と決めた CR では、不具合事例を書いて `{DOCS}/defect-cases/` に昇格するかを尋ねる。工程11 で latest-specs を変えていれば、他の CR の変更を消さない安全なものだけを `{DOCS}` の内容に戻すか、残すかを人に尋ねる（`spec_changes.py revert`） | `progress.md`（`## CR 中止` セクション追記） |
| `/xddp-investigate` | `[CR番号] (ripple [--name 名前] [--adopt] シンボル... \| adopt --name 名前 \| unadopt --name 名前 \| remove --name 名前 \| list \| finish \| document 対象... [--focus 観点] \| suggest) [--repo リポジトリ]` | CR の母体調査に波紋調査を足す・採用する・取り消す・取り除く（工程4a の後でも、工程5以降でも実行できる。下調べの完了後から使える）。`ripple` は新しい調査 `ripple/{名前}/` を作り（`--adopt` で完了後に採用）、`adopt`・`unadopt` で SPO の波紋調査の欄に入れる・外し、`remove` は調査を `ripple/_removed/` に退避する（名前 `initial`・`callslot` と `cross-`・`arch-` で始まる名前は工程4a・クロスリポジトリ伝播・工程5が使い、`ripple` では続きだけ。`callslot` の続きの波数は `SPECOUT_CALLSLOT_MAX_WAVE_DEPTH`）。工程4a の完了後に採用が変わると、SPO を退避してから仕上げ直し（AI レビューは行わない）、工程5の状態に応じて CRS への反映を案内する（工程5が未着手なら工程5で、進行中なら DSN の更新を経て Step C で、それ以外は人に確認して `xddp-spec-writer-agent` で更新する）。採用・取り消しを決めるのは人で、LLM は根拠を添えて提案するだけ。`document` は人の依頼でファイル・ディレクトリ・モジュールを調べて資料にする（依頼調査。例: `/xddp-investigate CR-2026-001 document src/net --focus エラー時の後始末の流れ`。`suggest` は資料の無いモジュールの候補をスクリプトが示す。依頼するかは人が決める）。下調べのエージェントが母体コードを読んで資料を書き、台帳の工程は `依頼調査`（追加下調べの累計の上限には数えない）。CRS との関係を確かめられなくても資料にし、台帳に `確認できず`・SPO §8 に注記を書く。除外パターン（テストコード等）に一致する対象も、人が名指しすれば調べる。資料のあるファイルは「すでに資料として記述しています。追記が必要ですか？」と尋ね、「必要」なら追記の節（`### 2.7 追加調査（依頼調査）`、統合パスは `### 2.A.10`）に足す（既存の記述は変えず、スクリプト `doc-append-check` が検査して満たさなければ元に戻す）。設計根拠は [ADR-0026](docs/adr/ADR-0026-specout-requested-docs.md)。CRS を更新したときは、CRS から消えた要素の CHD・TM・TSP の残りを派生させる（CRS に足した SP が CHD・TM・TSP（工程7 より後ならコード）に無ければ、置き先を示して人の了解を得てから、その SP の分だけを足す。CRS で書き換えた SP（下流を作った時点の記録と照らす）があれば、全 repo の下流の場所を示して人に確かめる〔人が選べば、その時点である CHD・TSP・コード（コードは工程7 を始めた後だけ）を AI が直す。リポジトリ間のインタフェースに及ぶときは、人が確かめてから cross DSN から直す〕。共通プロシージャ「## Propagate CRS Changes」） | `04_specout/{repo}/ripple/{名前}/`・`ripple/runs.json`、（採用・取り消し時）`SPO-{CR}.md` 等の更新、（依頼調査）モジュール資料・台帳・観察メモ・依頼調査の記録 `work/doc-request-log.md` |
| `/xddp-status` | `[CR番号]` | CR の現在フェーズと全成果物の状態を一覧表示する。工程2・3 が途中で止まっていて続きから始められそうなら、そのことも示す | —（参照のみ） |
| `/xddp-set-profile` | `CR番号 {プロファイル名} [理由]` | CR_PROFILE を明示的に切り替える。名前を `xddp_profile.py validate` で検査して誤りなら止め、定義を `{CR}/profile.json` に写し直す（同じ名前なら、書き換えた定義を写し直す。定義ファイルの書き換えは写し直すまで CR に効かない）。工程4（スペックアウト）完了時の規模の判定で使用を促されるほか、任意のタイミングで実行できる（既に完了・スキップ済みの工程には遡及しない。未着手の工程から新しい定義が適用される。変わることは新旧の定義の違いとして報告する） | `{CR}/profile.json`。`progress.md` の更新: ヘッダの `CR_PROFILE`、プロファイル変更で不整合になる工程の状態・成果物列、「次に実行すべきコマンド」欄〔工程1が ✅ 完了でなければ書き換えない〕、`## 備考・メモ` へのプロファイル変更履歴） |
| `/xddp-review` | `[CR番号] rca\|analysis\|req\|specout\|arch\|design\|test\|spec [対象ファイル]` | 人が直接編集した成果物に対して単体 AI レビューを実施する（`spec` は latest-specs 配下のファイルを対象。`arch` は要求書の「6. 制約条件」が書かれていれば REQ も参照する。`rca` は要求書作成支援の調査報告で、途中の報告もレビューできる。`/xddp-revise` の対象外。`specout` は、cross SPO が未作成なら警告してレビューを続ける） | `{成果物}/review/*.md`（`rca` は `01_requirements/req-assist/review/rca-review-manual.md`） |
| `/xddp-revise` | `[CR番号] analysis\|req\|specout\|arch\|design\|test [repo名] [ID,ID,...]` | 人のレビュー指摘を成果物に反映する。直したレビューファイルに未対応の 🔴・🟡 が残っていなければ、progress.md の「未解決指摘あり」の ⚠️ を消し、工程が人のレビュー待ちのままなら知らせる（工程の状態は変えない）。`req` では、CRS から消えた要素の CHD・TM・TSP（工程7 より後ならコード）の残りを派生させる（CRS に足した SP が CHD・TM・TSP（工程7 より後ならコード）に無ければ、置き先を示して人の了解を得てから、その SP の分だけを足す。CRS で書き換えた SP（下流を作った時点の記録と照らす）があれば、全 repo の下流の場所を示して人に確かめる〔人が選べば、その時点である CHD・TSP・コード（コードは工程7 を始めた後だけ）を AI が直す。リポジトリ間のインタフェースに及ぶときは、人が確かめてから cross DSN から直す〕。共通プロシージャ「## Propagate CRS Changes」）。人が確認用の Excel を直していれば、修正の前に取り込むかを尋ね、最後に Excel・HTML を作り直す | 対象成果物（更新） |
| `/xddp-plan-review` | `[プランファイルパス]` | プランのAIエキスパートレビューと修正を、Criticalと残指摘事項（🟡/🔵）がなくなるまで繰り返す | `plans/review/{PLAN_NAME}-review.md` |
| `/xddp-excel2md` | `[CR番号] [Excelファイル]` | 人が編集した USDM 形式 Excel の変更要求仕様書を Markdown（CRS）に変換する。Excel を作った後に CRS も変わっていれば、違いを示して取り込むものを人に選んでもらう。取り込んだ Excel の写しを残す | `CRS-{CR}.md` |
| `/xddp-md2excel` | `[CR番号]` | CRS Markdown から USDM 形式 Excel を生成する。前に作った Excel を人が直していれば、退避してから作り直す | `CRS-{CR}.xlsx` |
| `/xddp-crs-view` | `[CR番号] [--format html\|tree] [--status "..."]` | CRS を階層的に閲覧できる HTML ビューア（既定）または CLI ツリーを生成する。Excel が使えない環境向け。HTML はステータス絞り込み・全文検索・レビュー指摘のコメント入力に対応し、`.md` 書き出しで `/xddp-revise` に連携できる（指摘の表を続けて貼り付けると、レビューファイルに取り込む） | `CRS-{CR}-view.html`（`--format html`）／標準出力（`--format tree`） |
| `/xddp-fill-rulebook` | `[repo名 / cross / all] [節番号...]` | project-rulebook の未記入の節をコード調査でドラフト生成し、人が確認後に書き込む（完了時デスクトップ通知）。節はファイルの種類（共通・repo 別・cross）ごとの見出しで扱い、未記入の判定は `rulebook_files.py unfilled` が行う（節のすべての記入箇所が未記入のときだけドラフトする。一部を書いた節は示すだけ）。コードから確かめられない節（ドメイン制約・禁止事項・API バージョニング規約・インタフェース変更手順）は起こさず、人が記入する節として示す。引数なしはマルチ構成では共通ファイル、シングル構成では共通＋その repo（シングル構成では共通の 2.・3.・4.・6. を起こさず、repo 別に起こす）。`{repo}` はシングル構成でも使える。`cross` はマルチ構成だけ。`all` と節番号は一緒に指定できない（節番号の意味がファイルの種類ごとに違うため） | `project-rulebook.md` または `project-rulebook-{repo}.md`（更新） |
| `/xddp-codemap` | `[repo名 \| all]` | モジュールカタログを生成・更新する。モジュール構成・主要シンボル・依存グラフを baseline_docs に保存し、specout の BFS 優先度制御に活用する | `baseline_docs/{repo}/module-catalog.md` |
| `/xddp-survey` | `[repo名] [module {モジュール名}... \| topic {シード}... \| promote]` | CR 非依存で母体コードを調査し「現状仕様」を文書化する。調査後に (a) 調査のみ (b) knowledge へ昇格 (c) specs へ昇格 を人が選択する。CR を1本も回していない母体から仕様書を起こす場合に使用する。(c) は作業場所（`{XDDP_DIR}/survey/{repo}/specs-work/`）で生成・レビューし、人が承認した後にだけ latest-specs と `{DOCS}` へ写す（却下なら何も書かない） | `{XDDP_DIR}/survey/{repo}/**/SURVEY-*.md`、および昇格を選んだ場合は `baseline_docs/{repo}/knowledge/code-knowledge/` 配下または `baseline_docs/{repo}/specs/{module}/` |
| `/xddp-update-knowledge` | `[repo名] [constraint\|flow\|callgraph\|lesson\|note\|glossary\|structure\|cochange]` | CR 非依存で baseline_docs/ の knowledge ディレクトリに知識を登録・更新する。対話形式と引数形式に対応。`constraint` は対象のファイルまたはディレクトリ（リポジトリのルートからの相対パス。空なら `_general`）を入力すると、`knowledge_place.py upsert --dry-run` が書き先と既存のエントリをプレビューに示し、新しいエントリとして足すか既存のエントリを置き換えるかを人が選ぶ。`glossary` はプロジェクト共通（`{DOCS}/glossary.md`）・リポジトリ固有（`{repo}/knowledge/glossary.md`）・クロス（`cross/knowledge/glossary.md`、`IS_MULTI` の場合のみ）のいずれかのスコープを選択して用語を登録する。`structure` はモジュール間の構造体依存関係と落とし穴・注意点を `_structures/` へ登録する。`lesson` の ID は `LL-M{YYYYMMDD}-{NN}`（番号は `promote.py index` の `next_manual_id`）で、知見ログのエントリ一覧も `promote.py index` が作り直す。`cochange` は「変えるもの・種類・一緒に直すもの・理由・出典」を入力すると、一時ディレクトリの提案の表に1行を書いて `cochange_knowledge.py upsert --manual` が一緒に直す箇所の知見（`_cochange/`）に書く（置き場所は変えるもののファイルからスクリプトが決める。見つけた工程は `人が登録`） | `baseline_docs/{repo}/knowledge/` 配下の各ファイル、または `baseline_docs/glossary.md`／`baseline_docs/cross/knowledge/glossary.md`（`glossary` 種別の場合） |
| `/xddp-sync-design` | `[CR番号] [変更サマリ（省略可）]` | コードから DSN を再生成してリビジョンとして記録し、AI レビュー→人承認を実施する（要求書の「6. 制約条件」が書かれていればレビューの参照に REQ を足す） | `DSN-{CR}-rev{N}.md`、`review/05_architecture-rev{N}-review.md` |
| `/xddp-feedback` | `[CR番号] arch\|design\|test\|code [repo名]` | arch/design/test 成果物の現在の内容（人が直接編集した内容、または `/xddp-sync-design` 適用後の最新DSNリビジョンを含む）の未反映分を抽出し、人の確認後に CRS（design/code の場合は TM も）へ反映する。`code` の場合はコード差分から該当CHDバッチファイルを先に同期する（コミット済みのものを含め、CHD に無いファイルの変更と、コーディングメモの「設計の誤り」「設計の不足」も、対応する SP の CHD に足す。戻す先の SP が決まらないファイルとテストは、まとめて1回で尋ねる。CHD §7 の確認項目も、変更に合わせて直す・足す。CRS の SP と矛盾するものは直さずに示し、SP に書かれていない動作は、人に確かめてから CRS への反映の候補に入れる）。CRS への反映の前後で、CRS から消えた UR・SR・SP の CHD・TM・TSP（工程7 より後ならコード）の残りを派生させ（CRS に足した SP が CHD・TM・TSP（工程7 より後ならコード）に無ければ、置き先を示して人の了解を得てから、その SP の分だけを足す。CRS で書き換えた SP（下流を作った時点の記録と照らす）があれば、全 repo の下流の場所を示して人に確かめる〔人が選べば、その時点である CHD・TSP・コード（コードは工程7 を始めた後だけ）を AI が直す。リポジトリ間のインタフェースに及ぶときは、人が確かめてから cross DSN から直す〕。共通プロシージャ「## Propagate CRS Changes」）、残った消えた ID を追加の要素にしない。見送った派生は `/xddp-feedback {CR} design` で後から行える | `CRS-{CR}.md`（更新）、design/code の場合は `TM-{CR}.md`（更新）、code の場合はさらに対象CHDバッチファイル（直接更新） |

### 決定的処理スクリプト

帳簿管理・件数照合・機械検査など決定的に処理できる部分は Python スクリプトに実装し、LLM は意味判定
（言語知識を要する分類・レビュー）に専念する（詳細は `CLAUDE.md`「開発ルール」参照）。

| スクリプト | 役割 | 呼び出し元 |
|---|---|---|
| `xddp-common/scripts/xddp_progress.py` | `progress.md` の状態・詳細ステップ・成果物リンク・備考⚠️行を更新し（同じ ⚠️ 行は重ねて足さない）、工程の完了で消えない履歴を足す（自由文は `history-add --text-stdin` で標準入力から渡す）。`update --next-command` で次に実行すべきコマンドも書く。工程を ✅ にするとき、最終レビューの後に変わった成果物があれば履歴に残す。工程7・9 を ✅ にするとき、リポジトリ別の進捗表に残った未完了の値を直す（成果物がある欄だけ）。`entry` は、工程の始めの確かめに使う前の工程の状態・未対応の指摘の数・それを人が承知済みか・ゲート待ち・尋ねずにゲートを開き直せるか・再開の記録を返す。`accept-prev` は、前の工程の残りを人が承知したことを履歴に残す | 全フェーズスキルの「## Progress Update」、「## Step Entry」、`/xddp-revise`、`/xddp-status` 等 |
| `xddp-common/scripts/xddp_config.py` | `xddp.config.md` をパースし、CR に依存しない標準設定バンドルを JSON で出力する（`load --list-keys` で出力キー名・既定値・消費者の一覧。`DEVELOPMENT_MODE` の値を検査し、不正なら `change` と警告）。`cr-mode` は CR の開発モードを progress.md の `**開発モード：**` 行 → config → 既定 `change` の順に解決する（値の誤り・ファイルが無くても終了コード 0 で ⚠️ を返す） | `xddp-common/SKILL.md`「## Load Config」・「## CR Resolution」Step 1.Z（`cr-mode`）、`xddp-01-init` Step 1.6・`xddp-status`（`cr-mode`）、`xddp_profile.py`・`xddp_req_assist.py`（import） |
| `xddp-01-req-assist/scripts/xddp_req_assist.py` | 要求書作成支援の種別の定義（`xddp-01-req-assist/kinds/{name}.json`）の解決・検査と、調査の状態・試行・引き継ぎの決定的処理。`resolve`（開発モードに対応する定義）・`info`（CR の種別・入力／報告／流れ／history／詳細／試行のパス・`req_required`・`stop_decision`・参照資料 `refs/` を読める大きさと大きいものに分けた一覧）・`check-input`（入力の未記入の節）・`check-draft`（REQ の下書きの必須小見出しとプレースホルダー）・`state`（ファイルの中身から今の状態と再実行の選択肢を決める）・`baseline`（調査開始時の母体の変更・HEAD の記録）・`trial-new`／`trials`（試行ファイルの作成・一覧）・`changes`（一時的な変更の台帳と VCS の差分の照合）・`confirm`／`clear-confirm`（判断節の確定の印）・`handoff-note`（別の CR への引き継ぎファイル）・`req-section`（REQ の節の本文。テンプレートのままなら空）・`case-search`（入力・参照資料の手がかりで `{DOCS}/defect-cases/` の事例を探す）・`case-params`（事例を書く調査エージェントの起動の値）・`case-promote`（事例のメタデータを確かめて昇格し、索引を作り直す）・`validate`（定義・テンプレート・エージェントの入力の契約の両方向の検査。unittest から呼ぶ）。その CR の開発モードに対応する定義の誤りだけで失敗し、他の定義の誤りは ⚠️ にする | `xddp-01-init` Step 1.6（`resolve`）、`xddp-01-req-assist`（`info` ほか全サブコマンド）、`xddp-abort` Step 2（`changes`）、`xddp-review`（`info`・`state`・`req-section`）、`xddp-05-arch`・`xddp-sync-design`（`req-section`）、「## Record Defect Case」（`case-params`・`case-promote`。保留・Step 6・`/xddp-abort`・`/xddp-close`） |
| `xddp-common/scripts/md_sections.py` | Markdown の見出し・節の範囲・プレースホルダー・表の解析と文字列の正規化（`headings`・`section_range`・`placeholders`・`norm`・`find_section`・`tables` 等）。import して使うライブラリ（CLI なし） | `xddp_req_assist.py`・`tsp_req_coverage.py`（import） |
| `xddp-09-test/scripts/tsp_req_coverage.py` | REQ の「4.2 結合テスト」のテスト要求（節の中の最も浅い段の見出し）と、CR の全 TSP（cross を含む）の「3.5 要求書のテスト要求」の「対応するテスト要求」を照合する（`check`。どの TSP にも無いテスト要求 `MISSING`・REQ に無いテスト要求を指す TC `UNKNOWN_REFS`） | `/xddp-09-test` Step A2・Step B・Step B2 |
| `xddp-10-test-run/scripts/trs_human.py` | 人が実施するテストケースの一覧（`pending`。人の確認待ち・未実施・前回の人の結果・未分析の人の NG・TRS より新しい TSP・自動テストのコードの置き場所の誤り）と、人の結果の TRS への記入（`record`。§2 の行・§1 の件数・NG なら §3 の表） | `/xddp-10-test-run` Step -1・Step A2・Step B |
| `xddp-10-test-run/scripts/tm_tests.py` | TSP §4.1 から TM のテストケース列と CRS §3.1 のテスト列を書く（`sync`） | `/xddp-10-test-run` Step C |
| `xddp-common/scripts/xddp_profile.py` | CR プロファイルの定義（組み込み `xddp-common/profiles/`・独自 `xddp-profiles/`・CR の写し `{CR}/profile.json`）を解決・検査し、工程ごとの設定値（`STEP_*` 等）・規模の判定・CR への写し・定義の要約と違いを出す | `xddp-common/SKILL.md`「## CR Resolution」Step 1.X・「## Resolve Step Profile」、工程2〜6・9、`xddp-01-init`・`xddp-set-profile`・`xddp-investigate`、Regression Status |
| `xddp-common/scripts/xddp_resume.py` | 工程の再開の記録。作業の単位（成果物の作成、AI レビュー1回、修正1回、ゲート等）ごとに、出力と使った資料の SHA-256 を `.step-resume-{工程}.json` に残し、記録の後の変化を返す。途中の単位が残す値と、始めてからの変化も扱う。作り直す成果物を `work/backup/` へ移す・写す（工程2・3 は `{工程}/work/backup/`、それ以外は `{工程}/{repo}/work/backup/`）。ファイルの組の内容から1つの SHA-256 を返す（`digest`）。工程5・6a の漏れた記録をレビューファイルから補う（`recover`）。終わっていない AI レビュー・修正（`unfinished_reviews`。記録が1つも無いものを含む）を返す・確かめる（`check-reviews`。あれば終了コード 3）・記録の無いものを続きから始められるように記録する（`recover --unfinished`）。最終レビューの後に変わった成果物を返す（`xddp_progress.py` が使う）。ゲートを抜けた・作り直す・工程が終わったときに、ゲートのスナップショットを消す | 「## Step Entry」「## Resume Units」（工程2〜7・9）、`/xddp-02-analysis`（統合生成）・`/xddp-05-arch`（cross DSN だけを作る経路）の `check-reviews`、`/xddp-08-verify`（差し戻しで記録を消す）、`xddp_progress.py`・`xddp_gate_message.py`（import）、`specout_bfs.py finish-record`・`artifact_lint.py --resume-round`（import。工程4a の記録） |
| `xddp-common/scripts/xddp_gate_snapshot.py` | CR フォルダのファイル群のスナップショット取得・差分判定（Human Review Gate の `CHANGED` 機械判定）。`--extra-file`（複数指定可）で `{CR_PATH}` 外側の個別ファイル（`latest-specs/` 等）も走査対象に追加できる。止まっていたゲートの続きでは、同じ工程・同じゲートのスナップショットとだけ、その工程のフォルダの中を比べる（`diff --step --label --only`）。ゲートが開いている間は、取り直しを求められても前のスナップショットを残す | 「## Human Review Gate」、`/xddp-11-specs` Step GATE（インライン呼び出し。`--extra-file` で `latest-specs/` 配下の直接編集も検知） |
| `xddp-common/scripts/artifact_lint.py` | フロントマター必須キー検査（SPEC のみ）・Mermaid 基本構文検査・Markdown テーブル列数検査・SPO 機械検査（`--doc-type SPO` のみ：funcmap の SP 網羅・直接呼び出し元数・`確認要` 残存・影響種別の一致〔F1〜F4。cross/ は対象外。採用した波紋調査が無い SPO（同じディレクトリの `ripple/runs.json` に `"adopted": true` の調査が無い。ファイルが無い・読めない場合を含む）は F4 の対象外〕と §4.1・§4.2・§5.5〜§5.8 の存在・記入〔S1〜S6。cross/ は対象外〕と、影響仮説・下調べ索引に `ids` と同じ検査〔S7。cross/ は対象外〕。F2・F4 は funcmap の名前列の修飾名・種別の注記をそろえて照合する。`reviewer` へ `LINT_RESULTS` の `spo` カテゴリとして渡す。工程4a のレビューループでは、`--resume-round` で再開の記録の漏れも補う）・ID の書き方の検査 `ids`（`--doc-type` が CRS・SPO・DSN・CHD・TSP・SPEC：CR プレフィクスの無い ID〔I1。CR の部分だけを省いた `-SR-…` を含む〕・略記〔I2〕・当該 CR の CRS に無い ID〔I3。変更履歴の節と、CRS の変更履歴に出る ID（消した ID）は見ない〕。要求書〔`01_requirements/` 直下〕に出る ID は I1・I3 とも許す。コードブロックは Mermaid だけ見る）・cross DSN の「3.1. SP との対応」の検査 `cross_scope`（CRS の SP の漏れ・扱いの値・理由の記入〔X1〜X3。warning〕）・CRS 構造チェック（`--doc-type CRS` のみ：理由必須・ID一意・仕様グループ配下SP存在・グループ名 `＜＞` 表記・「等」等の曖昧表現・SP本文重複・否定表現候補・分割軸の列挙値・要求3階層の兆候・H7見出し不在（L12）・CRプレフィクス欠落ID検出（L13 fail-loud）・§2 の取り消し線の残り（L14 warning）・親の無い UR・SR・SP（L15 error）・「5. 未決事項」が空なのに本文に残る未決の記述（L16 warning） = L1〜L16。ID形式は形式B（CR名前空間先頭。例 `CR-2026-970-UR-001`／`CR-2026-970-SP-001-001.010`）。見出し体系は USDM Canonical（カテゴリ=H3 ＜＞・UR=H4・要求グループ=H5 ＜＞・SR=H6・仕様グループ=太字行・SP=リスト項目）。error/warning を区別）・ANA §0 degraded mode 注記チェック（`--doc-type ANA` のみ：§0テーブルの出典ファイルに `latest-specs/` 由来の参照があれば注記の有無を検査。A1）・SPO のレビュー前の cross SPO 未作成の検出（「## Invoke Reviewer」だけが使う）・`has_insights` の検査（SPEC のみ：「気づき・提案メモ」節の有無との不一致 `insights_mismatch`・ファイル名から決まる期待値との不一致 `insights_expected_mismatch`） | 「## Invoke Reviewer」（`subagent_type=xddp-reviewer` の唯一の入口）。`funcmap_sp_ids` は `arch_sp_funcmap.py`、省かれた SP 番号を補う `complete_sp_ids` は `feedback_approval.py` が import する |
| `xddp-common/scripts/xddp_review_brief.py` | Human Review Gate 向けレビューブリーフ生成（不確信度マーカー集約・前工程からの差分・推奨レビュー順序と目安時間）。`baseline`（工程開始時スナップショット）／`generate`（ブリーフ本体生成、`--extra-file` で `{CR_PATH}` 外側の個別ファイルもマーカー検出・ランキング対象に追加可能。差分集計は対象外）の2サブコマンド。`{工程}/{repo}/work/`・`02_analysis/work/`（作り直すときの退避）・`03_change-requirements/work/`（CRS から消えた要素の派生の退避・記録、作り直すときの退避）配下の中間ファイルと CR 直下の計測ファイル（`.phase-metrics-*.json`・`metrics.jsonl`）・再開の記録（`.step-resume-*.json`）・人レビューの案内（`review-request.md`）はレビュー対象外として除外し、work 配下は差分件数のみ表示する。工程1 の要求書作成支援の参照資料（`01_requirements/req-assist/refs/`）と試行のログ（`trials/` の下のフォルダ）も同じく外して件数だけ示す。CRS から作る確認用の Excel・HTML（`CRS-*.xlsx`・`CRS-*-view.html`）と未決の一覧（`open-items-*.md`）、静的検証の「要確認」の一覧（`08_code-review/CONFIRM-*.md`）は件数にも入れない | 「## Snapshot Phase Baseline」、`xddp_gate_message.py`、`/xddp-11-specs` Step 0・Step GATE（インライン呼び出し） |
| `xddp-common/scripts/xddp_gate_message.py` | 人レビューのゲートの案内の組み立て。`write` は、スキルが渡した成果物の一覧・警告に、レビューブリーフの重点確認箇所・未決の全件（`--open-items`）・CRS の見やすい形式の場所と使い方（`--crs-views`。工程3）・直し方を足して `{CR}/review-request.md` に書き、`progress.md` にリンクを1行置く。工程9 では、リポジトリ別の進捗表のレビューの列に残った未完了の値も直す。AI のレビューと修正が終わっていなければ、案内を書かずに止める（終了コード 3）。止まっていたゲートの続き（`--resume`）では、「作り直す」の入力も案内する。`clear` は、ゲートを抜けた後に両方を消す | 「## Human Review Gate」（工程1 の要求書作成支援・2・3・4a・5・6a・9） |
| `xddp-common/scripts/xddp_metrics.py` | 工程別テレメトリ CLI（`phase-start`／`record`）。`## Snapshot Phase Baseline`〜`## Progress Update`（完了時）間の壁時計所要時間と、`## Review Loop` のレビューラウンド数・収束可否、`## Invoke Reviewer` 呼び出し1回あたりの `reviewer_call` イベント（`--reference-file` から算出する `reference_bytes`／`reference_file_count`／`reference_unmeasured_count`）を `{CR_PATH}/metrics.jsonl` へ1行1イベントで追記する | 「## Snapshot Phase Baseline」「## Review Loop」「## Invoke Reviewer」「## Progress Update」 |
| `xddp-04-specout/scripts/specout_bfs.py` | Discovery BFS 帳簿エンジン（visited/frontier管理・参照解決の実行・コマンドID採番・HIGH/MEDIUM交差ルール・同名MEDIUM異スコープのケースA/B/C分岐・高ノイズシンボル判定・モジュール優先度制御・discovery-log.md/状態ファイル書き出し。LLMはhitsの意味判定のみ担当する）。エントリ表記 `symbol[FILE:filepath]`（static・無名名前空間・そのファイルで定義したマクロ等、そのファイルの中でしか参照できない名前。そのファイルの中だけを検索する種別 `FILE` のコマンドで、`[MEDIUM:…]` とは別のエントリ〔確信度 HIGH・交差ルール・ケースA/B/C の対象外〕）・エントリ表記 `symbol[CLASS:ClassName]`（ClassName は名前空間をまたいで同じ名前のクラスがあれば `ns::ClassName`。C++ のメソッド・メンバー変数。C++ として解析するファイルだけを素の名前で検索し、判定でクラスを絞る。同じ素の名前のエントリの検索は1回にまとめ、ヒット行をエントリごとに複製する。種別 `CLASS`、確信度 HIGH・交差ルール・ケースA/B/C の対象外。要約と種類の表は `summary_key`〔`[CLASS:…]` はエントリ文字列、それ以外は素名〕を鍵にする。人が候補表・`/xddp-investigate` でシードに指定できる。設計根拠は [docs/adr/ADR-0022-specout-cpp-class-identity.md](docs/adr/ADR-0022-specout-cpp-class-identity.md)）・同一性の印（state の `entry_identity`〔`resolved`／`name-only`〕・`confirmed_files` の `identity`・ヒット表と確定ファイル一覧の「同一性」列・材料の `同一性:`・`status --brief` の `name_only_file_count`。`init --entry-identity`。設計根拠は [docs/adr/ADR-0021-specout-symbol-identity.md](docs/adr/ADR-0021-specout-symbol-identity.md)）。参照解決は差し替え可能な Backend（`SPECOUT_BACKEND`＝`auto`/`index`/`grep`/`rg`、静的種別は段階2以降）として抽象化されており、既定 `auto` は `index`（起動のたびにリポジトリ全体の識別子と `root.field` の索引を作り、辞書の参照で検索する。索引で引けない形のシンボルは rg・無ければ grep に委譲する。`grep`/`rg` を明示すると索引を使わず、`root.field` も `root.field` / `root->field` に一致するパターンで検索する）。除外パターン（`SPECOUT_EXCLUDE_PATTERNS`）は、バックエンドによらず同じ意味（名前のディレクトリ／ルートからのパスのディレクトリ／glob の3種の書き方）で適用する。保守的ヒットフィルタ（`SPECOUT_HIT_FILTER`＝`conservative`/`off`。行コメント除外は拡張子で言語別解決）＋分類済みロケーションdedup＋per-wave metrics（metrics.jsonl）でトークン・時間を削減し、除外行は discovery-log の「## フィルタ除外一覧」に監査記録する。高ノイズ HIGH シンボル（`SPECOUT_MAX_FILES_PER_MODULE` 超過）は、LLM 分類に回るヒットにだけ、`search` 時点で代表サブセットのみ分類する前倒し縮退（noise-collapse）を適用し（高ノイズによる波及停止も同様）、全ファイルは confirmed_files へ網羅する（代表行以外は判定しないため `false-positive` だけのファイルも含む。次波への伝播抑止の等価性は fixture で保証。[ADR-0009](docs/adr/ADR-0009-specout-hit-reduction.md)）。`module-catalog.md` 不在時は Wave 0 の確定ファイルから近傍ディレクトリ（深度1）を HIGH とする簡易 module-priority を構築する。波内 classification のチャンク並列化（`SPECOUT_CLASSIFY_CHUNK_SIZE`/`SPECOUT_CLASSIFY_PARALLEL`）に対応し、`search` は `known_symbols` の素名正規化配布・判定先ごとのチャンク分割出力（`--hits-dir`/`--chunk-size`。C / C++ / Python のヒットはスライス用チャンク `wave-{N}-hits-chunk-S.json`〔常に1件。`specout_slice.py classify` が判定する〕、それ以外の言語のヒットだけを LLM 用チャンク〔0件可〕に分ける）を行い、`commit-wave` は `--unsupported-patterns` による grep未対応パターンの一元追記と再利用波検出（`--chunk-mtime-min`）を担う。`status --brief` はオーケストレータのコンテキスト蓄積対策として最小キーのみを返す（[ADR-0010](docs/adr/ADR-0010-specout-parallel-classification.md)。`max_wave_depth`・`truncated_wave_limit_count`・`slice_engine`・`seed_direct_file_count`・`seed_budget_truncated_count` を含む）。`search` は dedup・フィルタの後に1波のヒット予算（`SPECOUT_WAVE_HIT_BUDGET`）と LLM 分類の上限（`SPECOUT_LLM_HIT_BUDGET`）を適用し、超えた分を関数シンボル→値シンボル、各々ヒットの少ない順に予算に収まるシンボルを採って残りを打ち切る（`commit-wave` が discovery-log の「## 打ち切り記録」に理由 `hit-budget`／`llm-budget` で記録し、件数一致検証では「フィルタ除外」に数える）。探索の起点の波（`wave_origin`）から数えた波数が `SPECOUT_MAX_WAVE_DEPTH` に達したら、一時停止せず残りのシンボルを打ち切り記録（理由 `wave-limit`）に残して `complete` にする。`extend` は状態によらず波数上限を引き上げ、`wave-limit` で打ち切ったシンボルを frontier に戻す（上限を上げて再実行したときに SKILL が呼ぶ）。`switch-engine` は探索の途中で tree-sitter を使えなくなり人が選んだときに、判定エンジンを規則判定へ切り替える。state の `seed_summary_pending`（シード要約の取り込みが済んでいないシード）が空でなければ、`search` は検索せずに終了コード 6 で止まる（SKILL が `specout_slice.py seed-summary` の結果を `merge-frontier --summaries-file`〔シードが書くグローバルがあれば `--as-seed-globals` も〕で取り込んでから再実行する）。`commit-wave` は、スライス判定で visited 済みの関数シンボルの要約（戻り値・副作用・出力引数）が広がった場合に、そのシンボルを次の波で再訪し（discovery-log の「## 要約の拡大による再訪（Wave N）」）、シードの直接参照ファイル数（`seed_direct_files`。Step C5 の規模の判定と、Step A-Document の CR 分割の警告・追加下調べの対象に使う）とファイル別のシードのヒット行数（`seed_direct_hits`。伝播しない判定を除く。追加下調べの対象を採る順に使い、`import` で初期化する）を記録する。discovery-log の種別・派生元・判定の値は英語のコード（`propagation-direct`・`seed(X)`・`hit-budget` 等）で書き、日本語の説明は冒頭の「## 凡例」にまとめる。`ripple-summary` は波紋調査の結果を機能（モジュール）単位に要約し、人向けの全量 `ripple-summary.md`（全モジュールの表・調査の打ち切り・下調べに無いシードの直接参照・grep 未対応パターン・モジュールごとのファイル一覧。上限なし。LLM には渡さない）と、`assemble-spo` の入力 `work/ripple-summary.json` を書く。`prelim_gap_files`（シードの直接参照のうち台帳にも追加下調べの判断の記録 `work/prelim-gap-reviewed.md` にも無いファイル。理由 `over-limit`／`not-written`）を返し、どのモジュールにも属さない確定ファイルがあれば終了コード 1 で止まる。`ripple-trace` は discovery-log と `work/ripple-summary.json` から、人向けのモジュール単位の伝播グラフ `ripple-graph.md`（Mermaid。描くモジュールは60個・辺は400本まで、全量は表。実線＝送り手の行と受け手の行がともに resolved の伝播を含む）と関数単位の階層表 `ripple-tree.md`（各関数1回・他の派生元つき）を書く（LLM には渡さない。設計根拠は [ADR-0024](docs/adr/ADR-0024-specout-ripple-trace.md)）。`verify-sweep` は検証スイープ（全シンボルの再検索と、波紋調査の帳簿〔確定ファイル・判定で関係なしとしたファイル〕との突き合わせ。資料にしたかは問わない）を行い、未記録ヒットがあれば終了コード 7（`specout_verify_counts.py` の件数不一致〔終了コード 3〕とは別）で終了する（SKILL は止めずに SPO §9 に記録する）。`assemble-spo` は、`--layout-only --only seed-direct --max-files N` で台帳と追加下調べの対象による成長型の配置判定・統合→分割の移し替えを行って追加下調べの書き先（`file_outputs`）を返し、指定なしでは台帳のファイルだけで配置を判定して（資料の無いモジュールに `modules/` を作らない）、統合パスの追加下調べの下書きの差し込み、資料のある各モジュール資料の「波紋調査の結果」節（最大30行）、SPO サマリーのスクリプトが書く欄（§1・§1.x 調査の打ち切り・§5.0 波紋調査の要約〔最大30行〕・§5.1・§5.2・§5.5 のテスト可能性・§8・§9）、SPO とモジュール資料の版の確定を書き、`metrics.jsonl` に `specout_doc_summary` を追記する。`assemble-spo`・`doc-targets`・`ripple-summary`・`funcmap-counts` は `--repo-dir` で採用した調査の合算を使う（採用した調査が0件の repo は台帳だけから組み立てる。「波紋調査なし」の文言は `work/no-ripple.json`・`work/ripple-unavailable.json` の有無と初回の調査の状態で4種類に書き分ける）。調査の記録 `ripple/runs.json` は `run-add`／`run-adopt`／`run-unadopt`／`run-remove`（`ripple/_removed/` へ退避）／`run-reset`（同じシードでやり直す準備。行とシードを残し、探索の状態だけを `ripple/_removed/` へ退避して `not-started` に戻す。`initial`・`cross-*` は対象外。[ADR-0039](docs/adr/ADR-0039-ripple-redo.md)）／`run-list` が扱い、`finish-record`／`finish-needed` が SPO の仕上げの完了と採用した調査の集合を記録・照合し、`ripple-digest` が調査1つの上限つきの要約（方式検討エージェント向け）を書く（[ADR-0025](docs/adr/ADR-0025-specout-ripple-runs.md)）。document agent に渡す ENTRY_POINTS（`doc_entry_points`。今回の指定・`work/doc-entry-points.json` の累積・クロスリポジトリ伝播のシンボルの和集合）と入力の指紋（`inputs_fingerprint`・`inputs_changed`）、document agent の起動の要否（`doc_agent_needed`。真なら SPO §9 の document agent の行を消して作り直させる）を返す。`commit-assemble-inputs` は document agent の成功の後に指紋を `work/assemble-inputs.json` に保存する（入力が変わらない再実行では document agent を起動しない。指紋は依頼調査の記録 `work/doc-request-log.md` も含む）。依頼調査（`/xddp-investigate document`・`suggest`）は、`doc-request`（対象のファイル・ディレクトリ・モジュール名を資料にするファイルへ展開し、モジュール単位のバッチを決める。`--append-file` で資料のあるファイルへの追記。`pattern_overridden`・`concerns`〔名前の一致のみ・追加下調べが関係なしと判断〕を返す。`module-assignments.json` は書かない）・`doc-suggest`（資料の無いモジュールの候補）・`assemble-spo --layout-only --only requested --files-file`（書き先の決定）・`doc-append-check`（`snapshot`／`verify`／`restore`／`discard`。追記が決まった節と変更履歴の表だけに入ったかを検査し、満たさなければ元に戻して exit 3）・`doc-request-record`（依頼調査の記録 `work/doc-request-log.md`）が担う。`assemble-spo --exclude` は台帳の工程 `依頼調査` の行のうち除外パターンに一致するファイル（`pattern_override_files`）を §5.5・影響の一覧から外し、統合パスの下書きは抜き出し元の節の SHA-256 を `work/module-drafts/.source-sha256.json` に記録して、抜き出しの後に §2.A… が変わっていれば差し込み・移し替えを止める（exit 1）。`finish-needed` は台帳・依頼調査の記録の変化も検知する（`reason_code` `docs-changed`）。`doc-targets --auto-assign` は、どのモジュールにも属さないファイルを親ディレクトリへ機械的に割り当てる（SPO の仕上げのみ。設計根拠は [ADR-0020](docs/adr/ADR-0020-specout-doc-digest-and-review.md)。2層の出力・追加下調べ・波紋調査なしの経路は [ADR-0023](docs/adr/ADR-0023-specout-two-layer-output.md)）。`search` は投入シンボル（Wave 0 は初期シンボル全件、Wave 1 以降は `--entry-point-symbols` で渡された人由来のシンボルのみ）のうち母体にヒットしなかったものを検出し、discovery-log の「## 未ヒット投入シンボル（Wave N）」へ波ごとに冪等に記録する（非ブロッキング。生ヒット0件とフィルタ後0件を区別する）・ヒット過多の投入シンボル検出（未ヒット検出と同じ対象集合のうち、ヒットしたファイル数が `SPECOUT_MAX_FILES_PER_MODULE` を超えた〔多数のファイルにヒットした。LLM 分類に回るヒットは代表行に縮退される〕シンボルを discovery-log の「## ヒット過多の投入シンボル（Wave N）」へ波ごとに upsert し、`search` の stdout へ`noisy_seed_symbols`／`all_seeds_noisy` として返す。非ブロッキング）・予算で打ち切った投入シンボル検出（1波の予算に収まらず丸ごと打ち切った投入シンボルを discovery-log の「## 予算で打ち切った投入シンボル（Wave N）」へ upsert し、stdout へ `budget_truncated_seed_symbols`／`all_seeds_budget_truncated` として返す。非ブロッキング）・投入シンボルが0件（1波もコミットしていない状態で frontier が空）のときは `search` が終了コード 4 で終了。`write-seed-candidates` は discovery-setup が渡した由来別のシンボルと根拠の JSON（`work/seed-input.json`）からシード候補表（`work/seed-candidates.md`）を決定的に書く（採否は常に ☑。同一シンボルは `ENTRY_POINTS ＞ CRS SP項目 ＞ 下調べ ＞ 母体コードから補完 ＞ 継承展開` で1行に畳む。`--append` は人が編集済みの既存行を変えずに足りない行だけを追記し、採否 ☐ の ENTRY_POINTS を返す。同じ入力の `unsupported_patterns` から grep 未対応パターンの記録（`work/seed-unsupported.json`。`--unsupported-out`）も書く（`location` の全角 `（` 以降は `note` へ分け、`(pattern, location)` で重複を除いて注記を連結する。`--append` は既存の要素を変えずに足りない要素だけを追加する。書き出しは検証をすべて済ませた後で、exit 1 ではどちらのファイルも変更しない））。`seed-preview` はシード候補表（`work/seed-candidates.md`）の採用シンボルを `search` と同じバックエンド・フィルタで試算し、「ヒット（ファイル数）」「警告」（未ヒット／フィルタ後0件／ヒット過多／予算超過）列を書き換え、`--wave-hit-budget` 指定時は採用シンボルの合計ヒット数の注記行（予算超過なら分割実行の案内。`--slice-engine slice` ならシードが書くグローバルを試算に含まない旨も）を候補の表の直前に書く（状態ファイルは作らない。`--ledger` 指定時は台帳の工程 `下調べ` の行からモジュール数・ファイル数を数え、台帳の整合も検査する）。`init --seed-candidates` は候補表の採用行から初期シンボルと `entry_point_symbols` を作り、由来テーブル「## 投入シンボルの由来」の全9行を候補表から決定的に書く（`--symbols`／`--entry-point-symbols` とは排他）。`init --unsupported-patterns` は discovery-setup が見つけた grep 未対応パターン（`work/seed-unsupported.json`）を記録する。`doc-targets` は `bfs-state.json` と文書化済みファイル台帳（`work/documented-files.md`。工程は `下調べ`／`追加下調べ`／`依頼調査`）の集合演算で、台帳に無い確定ファイル（`doc_targets`。`--only seed-direct --max-files N --gap-reviewed …` では追加下調べの対象＝シードの直接参照のうち台帳にも判断の記録にも無いファイルを、repo ごとの累計の上限 N の残りまで同一性 `resolved` → シードのヒット行数の多い順 → パスの順に採り、残りを `over_limit_files` に返す）・下調べ済みの確定ファイル・確定しなかった下調べ済みファイル・モジュールの割り当て（台帳のモジュールディレクトリへのディレクトリ境界での最長前方一致）・モジュール別ファイル数・現在の配置を返し、累積観察メモ（`work/observation-memo.md`）から孤立行を除去する（台帳・観察メモの不整合は exit 1、`work/module-assignments.json` の不正は exit 5）。`regression-candidates` は工程6 Step A3 で、CHD §4 の変更シンボルから採用した波紋調査の下流（`symbol_origin_map` でたどる）と直接の参照元（たどれない・自身が削られた変更シンボル）を回帰の候補にし、CHD のバッチごとの上限つきの要約（確認対象 30 行。LLM 向け）・人向けの全量 `regression-candidates.md`・候補の JSON を書く（[ADR-0027](docs/adr/ADR-0027-regression-scope-from-chd.md)）。`prelim-metrics` は下調べの効果測定値（`prelim_summary`。下調べが文書化したファイル数・シード候補の採否・人の追加/除外数・波紋調査だけが見つけたファイル数等）を初回の波紋調査完了時に1回だけ `metrics.jsonl` へ追記する（予算超過の採用数 `adopted_over_budget_count`・採用シンボルの合計ヒット数 `adopted_total_hits` を含む）。 | `/xddp-04-specout` Step A（Step A-Seed・波ループ）, `/xddp-04-specout` Step A-Document（SPO の仕上げ）, `/xddp-04-specout` Step A2, `/xddp-investigate`, `/xddp-05-arch`（Step A-ripple・Step C）, `/xddp-06-design` Step A3（regression-candidates）, `xddp-common/procedures/`（ripple-*・specout-finish） |
| `xddp-04-specout/scripts/merge_classification.py` | チャンク並列 classification の検証・結合（line_id 欠落/重複/未知値検出・チャンク単位の line_id 集合照合による stale チャンク検出・grep未対応パターンの重複集約・チャンク mtime 収集による実効並列度の裏付けと再利用波検出）。並列起動された classifier サブエージェントの出力を `commit-wave` の入力契約と同一の単一配列へ結合する（[ADR-0010](docs/adr/ADR-0010-specout-parallel-classification.md)） | `/xddp-04-specout` Step A, `xddp-common/procedures/`（ripple-*） |
| `xddp-04-specout/scripts/specout_verify_counts.py` | discovery-log.md の件数一致検証（生=記録+dedup除外+フィルタ除外+noise-collapse除外で突合。「フィルタ除外」には保守的フィルタに加え、1波の予算〔`hit-budget`／`llm-budget`〕で除いた件数を含む。判定の値は英語のコード〔`✅ excluded(…)`／`⚠️ mismatch(…)`／`➖ discarded(case-a)`〕。specout_bfs.py導入後も独立回帰チェックとして併用。`commit-wave` の自己検証がメモリ上のデータを見るのに対し、本スクリプトは書き出されたログのテキストを見るため、ログ書き出し自体の欠陥を検出できる。`--wave all` で全波一括検証、`--strict` で不一致時 exit 3） | `/xddp-04-specout` Step A, `xddp-common/procedures/`（ripple-*） |
| `xddp-04-specout/scripts/specout_slice.py` | 波紋調査のヒット判定エンジン（`probe`／`seed-summary`／`classify`）と、Step A-Seed の同じ呼び出し口の関数（`callslot-candidates`＝採用したシードと同じ関数ポインタの欄に登録される別の関数・おすすめ・呼び出し口を求め、`work/callslot-candidates.md`〔人向けの全量〕・`.json` を書く。`--engine slice` は型名＋フィールド名、`rule` はフィールド名だけで照合し標準ライブラリのみ／`callslot-choose`＝人の選択を検証して `work/callslot-seeds.json` に書く）。`search` が書いたスライス用チャンク（C / C++ / Python のヒット）を LLM を使わずに判定する。判定エンジンは `bfs-state.json` の `slice_engine`（`init` が保存）で決まり、`slice`＝tree-sitter による関数内の静的スライス（影響が関数の外へ出る経路を求め、呼び出し元・グローバル変数の読み手・関数の外の値〔マクロ名・初期化した変数名・代入先〕を次の波のシンボルにする）、`rule`＝標準ライブラリのみ（コメント・文字列・goto のラベル名・プロトタイプ宣言の引数名を偽陽性とし、それ以外はヒット行を含む関数を次の波のシンボルにする）。`seed-summary` はシード関数の副作用の要約と、シードが書くグローバルを求める。リンケージによる名前の解決〔static・`extern`・ヘッダ。書き込み先は書き込んだ関数のファイルから見える宣言で解決し、内部リンケージは `name[FILE:path]`、見える宣言の無い名前は呼び出し元へ伝播する〕・呼び出し先の要約は呼び出し元のファイルから呼べる定義だけで作る・変数のシンボルのヒット側の除外〔`member-name`・`shadowed-local`・`param-name`・`other-static`・`other-class`。`false-positive` にする〕・同一性の印〔classification の `identity`・`next_symbol_kinds`・`name_only_symbols`〕・C++ のクラス単位の同一性〔メソッド・メンバー変数を `name[CLASS:X]` で送り〔メンバー変数はヒットした関数の中の直接の書き込みからだけ。`this` を省いたメソッドの呼び出しも呼び出し元の `out(this)` にする〕、ヒットの受け手のクラスを修飾・`this`・宣言の型〔型の別名を解決〕から決める。兄弟・無関係のクラス・リポジトリの外の型〔`std::` 等〕の受け手と、メソッドのエントリの変数・引数の名前の出現は `other-class`、基底クラスの virtual は動的ディスパッチとして関係あり、決められなければ `name-only`。呼び出し先の要約はクラスごと。名前空間・列挙・`::` で修飾した出現と、自由関数の宣言・メソッドでない関数の中の修飾なしの出現はメソッドではない（`other-class`）。受け手の式の型〔範囲 for の要素・`auto` の初期化子・戻り値・メンバーの連鎖。ローカル変数は出現から見える宣言〕を求める。同じ名前空間の同名クラスはまとめ、名前空間をまたいで同じ名前のクラスの鍵は `名前空間::名前`（名前空間に属さないものは `::名前`）。構文解析の誤りの中の出現は決めず、誤りのあるファイルでは名前空間の入れ子に頼る規則を使わない。設計根拠は [docs/adr/ADR-0022-specout-cpp-class-identity.md](docs/adr/ADR-0022-specout-cpp-class-identity.md)・[docs/adr/ADR-0028-specout-cpp-receiver-resolution.md](docs/adr/ADR-0028-specout-cpp-receiver-resolution.md)〕。関数ポインタ経由の呼び出し・デストラクタ・演算子オーバーロードは grep 未対応パターンとして返す。C/C++ の前処理（判定エンジンが `slice` のとき、リポジトリのオブジェクト形式のマクロのうち、宣言を飾るマクロ・名前空間マクロを同じ行の中で置き換える。プリプロセッサ指令の行・コメント・文字列の中は対象外。マクロの表は `specout_macros.py` が作り、置き換えた数は `init` が state の `preprocess` と discovery-log の「## 探索設定」に書く。置き換えたマクロ自体へのヒットは `file-scope`〔`neutralized-macro`〕。文のループマクロの書き換えは引数が1行に収まるものに限り、コンストラクタ等を書き換えない）。構文解析の誤りで言語の予約語が含む関数・次の波のシンボルになった箇所は送らず、grep 未対応パターン `parse-artifact` として返す。tree-sitter は任意（`requirements-slice.txt`。`SPECOUT_SLICE_PYTHON_BIN` の Python で実行）。終了コード 0=成功／1=実行時エラー／2=使用法エラー／5=判定エンジンが使えない（state が `slice` なのに tree-sitter を import できない）。書き込むのは `--out` のファイルだけ（設計根拠は [ADR-0019](docs/adr/ADR-0019-specout-static-slicer.md)） | `/xddp-04-specout` Step 0.55・Step A-Seed・波ループ（a のシード要約の取り込み・b-0）, `xddp-common/procedures/`（ripple-*） |
| `xddp-04-specout/scripts/specout_log_values.py` | discovery-log に書く英語の値（伝播種別・派生元・実行コマンドの種別・件数一致検証の判定・同名 MEDIUM 重複ログのケースと処置・打ち切り記録の理由）の定数と、件数一致検証の判定の文字列を作る書式関数だけを持つモジュール（サブコマンドなし・標準ライブラリのみ。件数の照合は各スクリプトが別々に行う） | `specout_bfs.py`, `specout_verify_counts.py`（import） |
| `xddp-04-specout/scripts/specout_macros.py` | C/C++ のマクロの事前走査と種類の判定（オブジェクト形式のマクロのうち、すべての定義が宣言を飾るマクロ〔`inline`・`__attribute__((…))` 等だけ〕または名前空間マクロ〔`namespace X {` / `}` だけ。同じ側・同じ段数〕に当たるもの、および空の定義を持つ構造を開く側・閉じる側の組〔`export {`／`}`・`try`／`catch (…) {…}` 等。両方の空の定義・空でない定義がそれぞれ同じファイルの同じ条件コンパイルの枝にあるもの。両方を空にする〕）・置き換え（同じ行の中だけ。プリプロセッサ指令の行・コメント・文字列の中は対象外）・字句の走査・C/C++ の拡張子と言語の対応（`C_CXX_EXT_LANG`・`c_cxx_lang`）だけを持つモジュール（サブコマンドなし・標準ライブラリのみ） | `specout_slice.py`, `specout_bfs.py`（import） |
| `xddp-05-arch/scripts/arch_sp_funcmap.py` | CRS の SP-ID と funcmap の機能ID の過不足（`missing`・`extra`）の照合。SP-ID は SPO 検査 F1 と同じ関数（`crs_model.py` の `crs_sp_ids`・`artifact_lint.py` の `funcmap_sp_ids`）で読む | `/xddp-05-arch` Step A の SP-ID 照合チェック |
| `xddp-06-design/scripts/chd_sp_coverage.py` | CRS×CHD のトレーサビリティマトリクス SP カバレッジ照合（欠落 SP-ID 検出）。CRS の SP-ID は SPO 検査 F1 と同じ関数（`crs_model.py` の `crs_sp_ids`）で読む。CHD の内容ファイルの解決・表の行の分割は `chd_files.py` から import する（`chd_regression.py`・`chd_cochange.py`・`tools/harness/smoke_full.py` が使う名前はこのスクリプトに残す） | `/xddp-06-design` Step A2 |
| `xddp-06-design/scripts/chd_regression.py` | CHD §4 から回帰の起点の一覧を作る（elements）・回帰の候補と CHD §7／§7.1 の対応の照合（check）・回帰の範囲の入力の記録と古さの判定（record／status）・算出に失敗した repo の古い要約の消去（invalidate） | `/xddp-06-design` Step A3、Regression Status（`/xddp-09-test`・`/xddp-investigate`・`/xddp-revise`・`/xddp-feedback`） |
| `xddp-06-design/scripts/chd_cochange.py` | 一緒に直す候補と CHD §4・§4.1 の照合（check。repo の全バッチを見る。処理済みの優先順位 §4 ＞ §4.1 不要 ＞ 確認できず・食い違い `conflicts`・未処理の上限超過の件数と先頭・全量の「処理」列の書き換え・`cochange_summary` の計測）・入力の記録と古さの判定（record／status。§4 の書式の誤りは exit 1、§4.1 は exit 4）・算出に失敗した repo の古い要約の消去（invalidate） | `/xddp-06-design` Step A2.5、Regression Status（`/xddp-09-test`・`/xddp-revise`・`/xddp-feedback`）、`/xddp-close` Step C3.7（`check --status-out`。候補ごとの処理の結果の JSON を一緒に直す箇所の出どころ (a) に使う） |
| `xddp-04-specout/scripts/specout_fieldtrace.py`（＋アダプタ `specout_fieldtrace_c.py`・`_cpp.py`・`_python.py`・`_rule.py`） | 一緒に直す候補の列挙（candidates）。CHD §4 の型のフィールドの行を起点に、写し・包含・継承・丸ごとの写しで関係する型をたどり、並べて扱う関数・写し先の型・丸ごとの写しを出す。バッチごとの上限つきの要約（2つの表・各30行）と人向けの全量 `cochange-candidates.md` を書く。言語ごとの事実はアダプタが返し、本体は言語に依存しない（言語を足す手順は [ADR-0030](docs/adr/ADR-0030-design-cochange-candidates.md)）。`--stage specout` では影響仮説の型のフィールドの事実（`impact_hypotheses.py elements`）を起点にし、CHD を要らない | `/xddp-06-design` Step A2.5、共通プロシージャ「## Hypotheses Check」（`/xddp-04-specout` Step A-Prelim・「## Specout Finish」）（`--stage specout`） |
| `xddp-common/scripts/impact_hypotheses.py` | 工程4a の影響仮説のファイル（`SPO-{CR}-hypotheses.md`）の形式の定義・読み取り（`load_hypotheses`）と、ユースケースの列挙（`usecases`。`{DOCS}` と latest-specs の和集合）・機械検査（`check`。書式・一緒に直す箇所の知見との照合・一緒に直す候補の漏れ・未確認等。提示の本文 `--digest-out`・`hypothesis_summary` の計測 `--metrics`）・一緒に直す候補への入力の変換（`elements`）・SPO §5.8 の本文（`spo-section`） | `/xddp-04-specout` Step A-Prelim・Step A-Seed、共通プロシージャ「## Hypotheses Check」（`/xddp-04-specout` Step A-Prelim・「## Specout Finish」）（`elements`・`check`）、共通プロシージャ「## Specout Finish」（`spo-section`）。定数・関数は `artifact_lint.py`（S6）・`specout_bfs.py assemble-spo`・`cochange_knowledge.py` が import する |
| `xddp-common/scripts/cochange_knowledge.py` | 一緒に直す箇所の知見（`_cochange/`。1行1関係の表）の形式の定義（列・種類の語彙・キーの書式・見つけた工程の語彙）・読み取り（`load_relations`）・照合（`match_relations`。種類が同じで変えるもののキーが事実の対象のキーの先頭に一致）と、CR クローズの出どころの収集（`collect`。(a) 一緒に直す候補・(b) 設計で追加・(c) テストで発見・(d) 影響仮説、知見由来の仮説の再確認。全量 JSON と LLM 向けの要約〔出どころごとに最大30行〕）・提案の表の頭（`init-proposals`）・提案の検査と知見への書き込み（`upsert`。書式の誤りは exit 1、出どころの漏れは exit 3 で何も書かない。`--check-only`・`--manual`。置き場所は `knowledge_place.place_entries`。[ADR-0032](docs/adr/ADR-0032-cochange-knowledge.md)） | `/xddp-close` Step C3.7（`init-proposals`・`collect`・`upsert`）、`/xddp-update-knowledge` Step 3（`init-proposals`・`upsert --manual`）。関数・定数は `impact_hypotheses.py` が import する |
| `xddp-common/scripts/knowledge_place.py` | code-knowledge の知見の置き場所（`{MODULE}`）を、知見の対象の表記（パス・識別子）から決定的に決める（`place`。対象の所在ディレクトリ、複数ならディレクトリ境界での共通の先頭、パスが無ければ `_general`、リポジトリ直下は `_root`。リポジトリの外・実在しないディレクトリ・URL は置き場所に使わない。`_structures` 等の予約名と同じ名前のディレクトリは読まれないので `fallback` に置き、ワークスペースの外の絶対パスは `outside-repo`）。`upsert` は置き場所を決めて `constraints.md` に制約のエントリを書く（採番・鍵〔`cr:`・`survey:`・`manual:`〕による照合・節と欄の書式。`--batch-cr`・`--batch-survey` でやり直しのとき前回書いて今回書かなかったエントリを `not_written` に示す〔消さない〕。`--dry-run` で書き先と既存のエントリを示す。[ADR-0037](docs/adr/ADR-0037-constraints-entry-keys.md)）。関数 `list_places`（`{KNOW}` の下の `constraints.md` の列挙）・`applicable_places`（ファイルに当てはまる置き場所＝`_general`・所在ディレクトリとすべての祖先）を `ai_index.py`・`domain_refs.py` が import する（[ADR-0033](docs/adr/ADR-0033-constraints-module-key.md)） | `/xddp-close` Step C3.6（`xddp-close-knowledge-agent`。`upsert`）、`/xddp-survey` Step 5（`MODULE_FALLBACK` の `place`、`xddp-survey-promote-agent` の `upsert`）、`/xddp-update-knowledge` Step 1.5・Step 3（`upsert`） |
| `xddp-common/scripts/docs_layout.py` | `{DOCS}`・latest-specs の配置（パス）・フロントマターの読み取り・ユースケースの目的と関連モジュールの読み取り・code-knowledge の共有の知見のディレクトリ名と種別名・制約の置き場所にしない予約名（`NON_CONSTRAINT_KNOWLEDGE_DIRS`）と `constraints.md` のファイル名・cross のインタフェース仕様の `breaking:` の語彙・「気づき・提案メモ」節の検出と項目の定義（数えない行・「なし」の語）・`has_insights` の読み方とファイル名からの期待値・工程11 の約束（latest-specs のモジュールのディレクトリ名 `module_spec_dir_name`・`resolve_spec_dir`、同一性のキー `module-dir`、シーケンス図のファイル名 `seq_file_stem`、progress.md の工程11 の更新一覧・削除一覧の読み書き、進行中の CR の判定 `cr_in_progress`）の単一定義（サブコマンドなし。[ADR-0035](docs/adr/ADR-0035-lessons-backlog-ids-and-indexes.md)・[ADR-0036](docs/adr/ADR-0036-latest-specs-inputs-and-change-record.md)） | `promote.py`・`collect_insights.py`・`domain_refs.py`・`ai_index.py`・`artifact_lint.py`・`spec_version_delta.py`・`spec_changes.py`（import） |
| `xddp-common/scripts/rulebook_files.py` | project-rulebook（共通・repo 別・cross）の節の定義（`SECTIONS`。テンプレートの見出しとの一致をテストで確かめる）と、ファイルの作成・DOCS との同期。`ensure`（無ければ `{DOCS}` から戻すかテンプレートから作る。置き換えるのは `{REPO_NAME}` と §7 の初期行だけ。あれば `{DOCS}` の更新を取り込む）・`unfilled`（節ごとの記入箇所の状態と、構成によるドラフトの可否）・`domain-constraints`（記入済みのドメイン制約の行）・`promote`（`{DOCS}` への写し。`{XDDP_DIR}/.rulebook-sync.json` の基準と比べ、両方が変わっていれば書かない〔競合〕）・`diff`（競合の差分）・`resolve`（競合の解消）。repo 別は構成によらず、cross は `REPOS:` が2つ以上のときだけ扱う（[ADR-0038](docs/adr/ADR-0038-rulebook-writers-and-sync.md)） | `/xddp-01-init` Step 4.6・`/xddp-fill-rulebook`・`/xddp-02-analysis` Step B3・`xddp-close-knowledge-agent`（`ensure`）、`/xddp-fill-rulebook`（`unfilled`）、「## Load Domain Constraints」（`domain-constraints`）、`promote.py`（`promote`。import）、`/xddp-01-init`・`/xddp-fill-rulebook`・`/xddp-close` Step D（`diff`・`resolve`） |
| `xddp-common/scripts/ai_index.py` | `{DOCS}/AI_INDEX.md` を `{DOCS}` の中身から作り直す（`build`。管理する節を作り直し、人が足した節は残す。冪等。500行を超えたらアーカイブ候補を返す）。AI_INDEX を書くのはこのスクリプトだけ（[ADR-0034](docs/adr/ADR-0034-ai-index-docs-index.md)） | `/xddp-01-init` Step 4.5、`/xddp-close` Step D2、`/xddp-survey` Step 5・Step 8、`/xddp-update-knowledge` Step 3 |
| `xddp-02-analysis/scripts/domain_refs.py` | 工程2 の既存知識の参照先（`DOMAIN_REF_PATHS`）を決める。AI_INDEX を読まず `{DOCS}` と latest-specs を直接列挙する（`{DOCS}` に無いファイルは latest-specs から読み `degraded`。`_structures/`・`_constants/` は `.md` をファイル単位で）。`list` は選べる仕様の名前の一覧を出す。`resolve` は、参照しなかった名前を人に示す文も返す | `/xddp-02-analysis` Step 0 |
| `xddp-02-analysis/scripts/ana_questions.py` | ANA §3 の「要確認」「回答済」の行と、未反映の回答の # の列挙（`list`）、人の回答の書き込み（`answer`。回答は `--text` か標準入力）、「回答済」への直しと未反映の回答の列挙（`sync`）、反映済みの記録（`mark-reflected`） | `/xddp-02-analysis` Step B〜B2 |
| `xddp-common/scripts/crs_ur_scope.py` | CRS Markdown から指定 UR の見出しサブツリー＋概要＋TM該当行を抽出（AIレビュー時に CRS 全文の代わりに渡し、レビュアーへの入力サイズを UR 単位に絞り込む） | `/xddp-06-design` Step B, `/xddp-feedback` Step 1-code-d |
| `xddp-common/scripts/crs_open_items.py` | CRS の未決・要検討の項目（UR・SR・SP のステータス）と「5. 未決事項」の行の列挙（`list`。終了コード 0＝未決なし／1＝未決あり。人に示す文も作る）と、全件の一覧のファイル `open-items-{CR}.md`・`progress.md` の件数の行の書き出し（`write`）。工程4 の前（新規開発を除く）は、既存の処理に左右される未決を残せるという案内も、文と `progress.md` の行に入れる | `list`: 「## Check Open Items」（`procedures/check-open-items.md`。`/xddp-04-specout` の完了の報告、`/xddp-07-code` Step -2、`/xddp-status`）、`xddp_gate_message.py`（工程3・5・6 の人レビューゲート）。`write`: 「## Regenerate CRS Excel」 |
| `xddp-common/scripts/crs_model.py` | CRS Markdown の共通パーサ（カテゴリ・要求グループ・分割軸・仕様グループ・UR/SR の懸念・検討事項・1階層パターンを保持する）。CRS の「## 2.」を読む唯一の実装。親の無い UR・SR・SP があれば `parse_crs_md` は止まる。`crs_ids`・`crs_sp_ids` は ID の一覧を返す。未決として数える項目・行の判定も持つ | `crs_md2excel.py`・`crs_view.py`・`crs_open_items.py`・`crs_added_refs.py`・`crs_rewritten_refs.py`・`crs_dropped_refs.py`・`artifact_lint.py`・`arch_sp_funcmap.py`・`chd_sp_coverage.py`・`crs_json.py`・`tools/harness/smoke_full.py`（import） |
| `xddp-common/scripts/crs_json.py` | CRS の JSON（usdm-schema v1.1.0 の形＋`xddp` キー）の検証（`validate`）、Markdown への表示（`render`）、Markdown からの取り込み（`import`）、公式形式の書き出し（`export-usdm`） | なし（CRS の正本を JSON に切り替えるときに使う。ADR-0063） |
| `xddp-md2excel/scripts/crs_md2excel.py` | CRS Markdown → USDM 形式 Excel 変換（`openpyxl` 依存。`MD2EXCEL_PYTHON_BIN` 参照）。行の高さを文に合わせて設定する。前に作った Excel を人が直していれば、`03_change-requirements/work/crs-excel-edits/` に退避してから作り直し、内容が同じなら書き換えない。`--check-edits`（人が直したか・CRS も変わったかを調べる）、`--mark-imported`（写しを残して取り込み済みにする） | `/xddp-md2excel`, 「## Regenerate CRS Excel」、「## Check CRS Excel Edits」、`/xddp-excel2md` |
| `xddp-excel2md/scripts/excel_dump.py` | Excel の「変更要求仕様書」シート（無ければ、保存した時に開いていたシート）の全セルをタブ区切りテキストとして標準出力にダンプ（`openpyxl` 依存。`MD2EXCEL_PYTHON_BIN` 参照） | `/xddp-excel2md` |
| `xddp-feedback/scripts/feedback_approval.py` | 案のレビューの準備（`prepare`。レビューファイルの名前と UR-ID を決め、正式なレビューファイルを `work/feedback-code/` に写し、省かれた SP 番号を補う）・承認された案の反映（`approve`。CHD と、案のレビューを正式なファイルに移し、確認項目の報告も出す）。コードに合わせて直した CHD の案（`.pending`）と元の CHD の確認項目（§7・§7.1）を比べ、エージェントの報告（SP に無い動作・SP と矛盾する動作等）と合わせて、承認の画面を作る（`screen`。`work/feedback-code/` の `approval.md`・`approval.json` にも書く）・確認項目の報告だけを出し直す（`final`）・CRS に足す項目の番号付きの一覧と尋ねる文を作る（`items`）。[ADR-0061](docs/adr/ADR-0061-feedback-undesigned-files.md) | `/xddp-feedback {CR} code` Step 1-code-d・1-code-e・Step 2・Step 3 |
| `xddp-feedback/scripts/feedback_guard.py` | `/xddp-feedback {CR} code` のフック。承認の後の確認項目の報告と、CRS に足す項目の一覧が返答に出たかを見て、抜けていれば1回だけ差し戻す。一覧への返事の前に CRS を書こうとしたら、人に許可を尋ねる。別のプロセスで再開した会話には効かない | `xddp-feedback/SKILL.md` の `hooks:` |
| `xddp-crs-view/scripts/crs_view.py` | CRS Markdown を HTML ビューア／CLI ツリーへレンダリング（`crs_model.py` を共有利用。標準ライブラリのみで動作し `openpyxl` 不要） | `/xddp-crs-view`, 「## Regenerate CRS Excel」 |
| `xddp-common/scripts/xddp_vcs.py` | VCS 抽象層（detect / branch / commit / revert〔`--keep` で、追跡されていないファイルの一部を残せる〕 / status〔`--ignore-path` で XDDP の成果物ディレクトリを dirty の判定から外せる〕、変更ファイルの一覧 changed-files・HEAD とブランチ head・他の ref のコミットの変更 other-ref-files・基点の ref と今のコミットの分岐点 merge-base・指定のコミットのファイルの書き出し export-files）。読む・変える・返す範囲は `REPOS:` のフォルダの下だけ（ブランチの作成・切替は git リポジトリ全体）。VCS 種別ごとの関数群＋ディスパッチ構成 | `/xddp-07-code` Step -1（作業ブランチ・コードを書く前のコミットの記録）、共通プロシージャ「## Propagate CRS Changes」（`merge-base`・`head`）、`/xddp-08-verify` Step -1、「## VCS Commit If Dirty」、`/xddp-close` Step C-Pre、`xddp_req_assist.py`（`baseline`・`changes`）、`review_context.py`（`export-files` の関数を import） |
| `xddp-common/scripts/crs_dropped_refs.py` | CRS から消えた UR・SR・SP の下流の成果物（CHD・TM・TSP。DSN・cross CHD は言及だけ）への残りの一覧（`scan`。場所ごとに delete-file・delete・remove-id・shared・kept・mention に分類）・決まった削除と人の決定の適用（`apply`。書き換える前に `03_change-requirements/work/crs-deletions/` へ退避し、数・変更履歴・版を直す）・コードの戻しの対象の記録と状態（`apply --code-started`・`revert-done`）・見送りの記録（`defer`）。TSP の対応確認項目が「—」の TC は §4.1 の SP で判定する。CRS の ID を読めないときは何もせずに止まる。CRS の ID は `crs_model.py` の `crs_ids`、CHD の内容ファイルは `chd_files.py`、節・表は `md_tables.py` で読む | 共通プロシージャ「## Propagate CRS Changes」 |
| `xddp-common/scripts/crs_added_refs.py` | CRS に足した SP の下流の成果物への未反映の一覧（`scan`。CHD §4 に無い SP〔担当の repo の候補・置き先のバッチと `backfill`・`new-batch`・`new-ur`・ID の無い設計がありうるファイル〕、TSP §4.1 に無い SP、コードが未実装の SP）・CHD インデックスの行の追加と SP数の数え直し（`index-add`・`index-recount`）・TM の行の追加（`tm-add`）・退避（`backup`）・記録（`mark`・`code-record`・`code-done`）。CHD・TSP・コードの本文は書かない。CRS の ID を読めないときは `crs_dropped_refs.py` と同じく止まる | 共通プロシージャ「## Propagate CRS Changes」 |
| `xddp-common/scripts/crs_rewritten_refs.py` | 下流（DSN・CHD・TSP・コード × repo。cross を含む）ごとの SP の本文の記録（`record`。上流の成果物から作る下流は `--from` で上流の記録を写す（repo の CHD に場所が無い SP は今の本文を記録する）。人が「直す必要はない」と答えたものは `--no-change` で印を付け、工程が下流を作るときは `--carry-no-change` で印も写す。尋ねずに知らせた cross の SP は `--unconfirmed` で、進める前の版を残して進める）・根拠からの出どころの記録（`origins`）・見送り（`defer`）と、記録と今の CRS を照らした書き換えた SP と下流の場所の一覧（`scan`。書式だけの違いはそろえてから比べる。cross は、cross DSN の「3.1. SP との対応」の扱いで、尋ねる SP と知らせるだけの SP を分ける。[ADR-0059](docs/adr/ADR-0059-cross-sp-scope-table.md)）。AI に直させるときの直す前の退避（`backup`）・CHD §4・§6 の行の直す前と後の差分（`chd-diff`）・直した SP の TM の行の作り直し（`tm-sync`。`--all` は TM の全体と CRS §3.1 の「設計」「実装」を作り直す）。下流そのものは直さない（直すのは人か、共通プロシージャが呼ぶエージェント）。CRS の ID を読めないときは `crs_dropped_refs.py` と同じく止まる | 共通プロシージャ「## Propagate CRS Changes」、`/xddp-05-arch`・`/xddp-06-design`・`/xddp-07-code`・`/xddp-09-test` の Step A、`/xddp-feedback` Step 5 |
| `xddp-common/scripts/review_context.py` | AI レビュアーに渡す事実（`REVIEW_CONTEXT`）を集める: 人が「直す必要はない」と答えた SP・CHD に入れないと決めた SP・別の repo が担当する SP（TSP。cross の TSP では、cross DSN の表で「及ぶと確認できず」の SP を含む）・変更前のコード（repo の CHD。工程7 の始めのコミットから `07_coding/{repo}/work/base-src/` に書き出す）。[ADR-0058](docs/adr/ADR-0058-reviewer-context.md) | 共通プロシージャ「## Invoke Reviewer」（DSN・CHD・TSP のとき） |
| `xddp-common/scripts/chd_scope_check.py` | 工程7 の始めのコミットから変わったファイルを CHD の §2・§4 と照らし、CHD に無い変更をテストとそれ以外に分けて、コーディングメモの理由を添える（`check`。`08_code-review/SCOPE-{CR}-{repo}.md` を書き、前の回の `report` の一覧と案内の行を消す）・人が選んだファイルを退避してから工程7 の始めの内容に戻す（`revert`）・CHD へ戻すファイルの戻す先を SP から決める（`assign`）・戻した行の日付をコーディングメモに書く（`mark-synced`）・検証の報告の「要確認」と決め方の案内を、最後の報告用の文にして出す（`report`。同じ一覧を `08_code-review/CONFIRM-{CR}.md` にも書き、`progress.md` に案内の行を置く）。[ADR-0060](docs/adr/ADR-0060-undesigned-changes.md)・[ADR-0061](docs/adr/ADR-0061-feedback-undesigned-files.md) | 共通プロシージャ「## Check CHD Scope」（工程7・8）、`/xddp-07-code` Step A2・C・D、`/xddp-08-verify` Step B、`/xddp-feedback` Step 1-code |
| `xddp-common/scripts/md_tables.py` | 成果物の Markdown の節・表の読み取り（見出しの範囲・最初の表・列の位置。CHD の §3 の SP 節・§4 の行、cross DSN の「3.1. SP との対応」の読み取り）と変更履歴の行の追加（版数を 0.1 上げる）、TM の「2.」（SP 間のファイルの衝突）の行の直し、書き換える前のファイルの退避。CLI なし | `crs_dropped_refs.py`・`crs_added_refs.py`・`crs_rewritten_refs.py`・`review_context.py`・`chd_scope_check.py`・`artifact_lint.py`・`crs_json.py`・`xddp_progress.py`・`xddp_resume.py`・`tm_tests.py`・`feedback_approval.py` が import する |
| `xddp-common/scripts/chd_files.py` | CHD の内容ファイルの解決（インデックスの「## 2. UR別ファイル一覧」のリンク。cross は単一ファイル）と Markdown の表の行の分割（`\|` のエスケープを区切りにしない）。CLI なし | `chd_sp_coverage.py`・`crs_dropped_refs.py`・`crs_added_refs.py`・`crs_rewritten_refs.py`・`review_context.py`・`md_tables.py` が import する |
| `xddp-close/scripts/promote.py` | C0-3 の `{DOCS}` から latest-specs への取り込み（`sync-baseline`。工程11 の更新一覧・削除一覧にあるものを書き戻さない。C0-4 が使う一覧を JSON で出す）・latest-specs→DOCS_DIR の成果物昇格コピー・削除伝播検出（工程11 の削除一覧のファイル単位の削除を含む）・lessons-learned/CRS/TSP/TRS の昇格・project-rulebook の写し（`rulebook_files.promote`。前回そろえたときの内容と比べ、両方が変わっていれば書かない〔競合〕。結果は出力ファイルの「## project-rulebook の写し」と stdout の `rulebooks`。`run --skip-rulebooks` は knowledge agent が失敗したときに rulebook を写さない）・improvement-backlog の足し込み（`{DOCS}` に無い ID の IDEA だけを足す。今の CR の IDEA で内容が違うものは `backlog_conflicts`）・cross破壊的変更検出・今の CR の知見ログのエントリの抽出（`extract-ll`。`repo` 欄の振り分け先〔REPOS のキー・IS_MULTI の cross〕の無いものは `unrouted`。Step C3.5・C3.6 の入力）・知見ログ（Layer 1・Layer 2）とバックログの表の作り直しと今の CR のエントリの数え上げ（`index`。`--check` は書かない。手で登録する ID の番号 `next_manual_id`・同じ ID の重なり `duplicate_ids` も返す）。cross の知見の置き場所は IS_MULTI で決める。処理結果は repo・cross・system・共通ファイルごとに「成功／失敗／対象外」で出す（[ADR-0013](docs/adr/ADR-0013-close-promote-script.md)・[ADR-0035](docs/adr/ADR-0035-lessons-backlog-ids-and-indexes.md)） | `/xddp-close` Step C0-3（`sync-baseline`）・Step B（`index --check`）・Step C（`index`）・Step C2〜C7（`extract-ll` は Step C3.5 の前。Step C3.5・C3.6 は `run` の前）、`/xddp-update-knowledge`（lesson の `index`）、`/xddp-abort`（cross の LL の登録の案内） |
| `xddp-11-specs/scripts/spec_version_delta.py` | `sources`（工程11 の入力の一覧。工程4a のモジュール資料の配置を書く側の `specout_bfs.module_docs` で読み、統合パス・索引は分割パスと同じ形の資料に直す。latest-specs のディレクトリ名・シーケンス図のファイル名・SPO の無い CHD の変更・廃止候補〔母体から消えたモジュール〕・衝突も返す）／`spec-dir`（`module-dir` から latest-specs のディレクトリ名を決める）／`seq-names`（SPO のシーケンス図の小見出しとファイル名）／`precheck`（latest-specs の即時更新要否の機械判定・`FORCE_UPDATE_FILES`。SPO から作る節だけを比べる）／`compare`（ファイル別バージョン下限の算出とフロントマター・§1 のバージョン行・変更履歴の書き換え） | `/xddp-11-specs` Step 0・MOD・CROSS、`/xddp-05-arch`・`/xddp-06-design` Step 0（`sources`）、`/xddp-survey` Step 2・6（`spec-dir`・`seq-names`）、`/xddp-review … spec`（`sources`） |
| `xddp-11-specs/scripts/spec_changes.py` | latest-specs の変更の記録。`seed`（`{DOCS}` にだけある既存の仕様を latest-specs へ写す）／`snapshot`（工程11 の最初の実行の時点の基準）／`record`（基準と比べて progress.md の更新一覧・削除一覧を作り直す）／`revert`（中止した CR の変更を、他の CR の変更を消さないものだけ元に戻す）（[ADR-0036](docs/adr/ADR-0036-latest-specs-inputs-and-change-record.md)） | `/xddp-11-specs` Step 0・DONE、`/xddp-close` Step C0-3（`promote.py sync-baseline` 経由）、`/xddp-abort` Step 2.5 |
| `xddp-close/scripts/collect_insights.py` | CR の成果物（cross の TSP・progress.md を含む）の「気づき・提案メモ」節の決定的抽出（列挙・切り出し・集約。未記入の判定は `docs_layout`）。latest-specs は工程11 の一覧（`spec_changes.py record` が作る。見出しと読み方は `docs_layout`）と `last-updated-cr` が今の CR のファイルの和集合を走査し、`has_insights: false` を飛ばし、`--docs` の `{DOCS}` の同じファイルにある項目を除く（`{DOCS}` に今の CR の版が昇格済みなら前回の出力を引き継ぐ）。出力は `{CR_PATH}/pending-items/INSIGHTS-{CR}.md` | `/xddp-close` Step A |
| `xddp-common/scripts/xddp_verify_tools.py` | `VERIFY_LINT_COMMAND`/`VERIFY_BUILD_COMMAND`/`VERIFY_TYPECHECK_COMMAND` で指定された lint/build/型検査コマンドを REPO を cwd として実行し、終了コード（0=全PASS／1=いずれか非0終了・タイムアウト含む／2=使用法エラー・内部例外）で PASS/FAIL を機械的に判定して結果レポート（Markdown）を生成する。タイムアウト時はプロセスグループ全体を強制終了する（[ADR-0015](docs/adr/ADR-0015-verify-real-tool-execution.md)） | 「## Run Verification Tools」（`/xddp-07-code` Step B, `/xddp-08-verify` Step A, `/xddp-10-test-run` b-1） |

### AI_INDEX.md（`{DOCS}` の索引）

`{DOCS}/AI_INDEX.md` は `{DOCS}` の中身の索引で、`ai_index.py build` だけが書く。`/xddp-01-init`（`{DOCS}` を作ったとき・AI_INDEX.md が無いとき）・`/xddp-close`（「クローズ完了」の後の Step D2）・`/xddp-survey`（昇格の後）・`/xddp-update-knowledge`（登録の後）が作り直す。工程2 は AI_INDEX を読まず、`{DOCS}` と latest-specs を直接列挙する。

- 人が `{DOCS}` のファイルを直接編集した場合は、次に上のどれかを実行したときに反映される。すぐに反映するには手で実行する（例）:
  ```bash
  python3 ~/.claude/skills/xddp-common/scripts/ai_index.py build --docs baseline_docs --repos-keys repo-a,repo-b --is-multi
  ```
  （`--repos-keys` は `xddp.config.md` の `REPOS:` の全 repo。`--is-multi` は REPOS が2つ以上の場合だけ付ける）
- 管理する節（ユースケース一覧・モジュール別最新仕様 等）を手で直しても次の作り直しで戻る。それ以外の見出しの節（人が足した節）は残る。
- `/xddp-01-init`・`/xddp-survey`・`/xddp-update-knowledge` が作り直した AI_INDEX は `{DOCS}` の未コミットの変更になる。`/xddp-close` の C0-2 で `{DOCS}` の pull が止まったら、AI_INDEX.md の手元の変更は捨ててよい。pull が AI_INDEX.md で衝突したら、どちらの内容を採ってもよい（close が作り直す。close が案内する）。
- AI_INDEX.md が500行を超えると、`/xddp-close` の最後にアーカイブ候補（CR の値を持つ行と、行のもとのファイル）を示す。行だけを消しても次の作り直しで戻るので、行を減らすには行のもとのファイルを `{DOCS}/_archive/{元の相対パス}` 等の、AI_INDEX と工程2 が読まない場所へ移す（自動では移さない）。移した仕様（モジュール・ユースケース・インタフェース）は latest-specs にも残っているので、工程2 は latest-specs から `degraded` で読み、後の close で `{DOCS}` に戻りうる。

### SPO（スペックアウト文書）のセクション構成

`/xddp-04-specout` が生成するサマリー SPO（`SPO-{CR}.md`）は以下のセクション構成を持つ。
Section 2〜4 とモジュール資料の §1〜§4 には、母体のコードに今あるものだけを書く（CRS が追加するものは Section 5.8・7 に書く）。

| セクション | 内容 | 必須条件 |
|---|---|---|
| Section 2 | 全体アーキテクチャ図（影響モジュール間の依存図） | 常時 |
| Section 3 | モジュール間シーケンス図 | 判定対象ファイルの直接の親ディレクトリが2種類以上ある場合、または変更対象シンボルの参照箇所が複数のモジュールパス（リポジトリ直下の第1階層）に散らばる場合。下調べでは、判定対象ファイル＝文書化したファイル、変更対象シンボル＝シード候補。SPO の仕上げでは判定し直し、判定対象ファイル＝§5.1 のファイル、参照箇所＝§5.1・§5.2 のファイルが属するモジュール。必須かどうかは SPECOUT_SEQUENCE_LEVELS に関わらず決まり、書く粒度は SPECOUT_SEQUENCE_LEVELS に従う |
| Section 4.1 | 外部副作用一覧（DB書き込み・外部API・イベント発行等） | 常時。副作用なし場合は「副作用なし」と明記 |
| Section 4.2 | データフロー図（DFD） | Section 4.1 に副作用ありエントリが 1 件以上ある場合。外部エンティティ（入力源）→プロセス→データストア/外部システムの全体フローを記載。入力源が未観察の場合は「外部呼び出し元（詳細未調査）」を明示 |
| Section 4.3 | データモデル（エンティティ関連図・データ構造定義） | `SPECOUT_DIAGRAM_LEVEL = full` の場合のみ生成（CR プロファイルの工程4a の `spo_detail` が `brief` のときは `full` でも生成しない）。複数モジュール SPO のデータモデルをマージして統合記録。`latest-specs/overview/data-model.md` の生成元となる |
| Section 4.4 | データアクセスマトリクス（CRUDマトリクス・Read/Writeマトリクス） | `SPECOUT_DIAGRAM_LEVEL = full` の場合のみ生成（CR プロファイルの工程4a の `spo_detail` が `brief` のときは `full` でも生成しない）。複数モジュールのアクセス操作を行単位でマージして統合記録。`latest-specs/overview/crud.md` の生成元となる |
| Section 5.1〜5.4 | 影響分析（直接影響・間接影響・影響なし・エラーパス） | 常時 |
| Section 5.5 | テスト可能性（プロダクションコードの構造の観察。テストコードは調べない。依頼調査で名指ししたテストコード等も載せない） | 常時。DI可能/密結合/シングルトン/未確認 から選択（複数混在はスラッシュ列挙） |
| Section 5.6 | 非機能特性・実装制約の観察（パフォーマンス感度・並行性・後方互換性等） | 常時。観察なし場合は「観察なし」と明記 |
| Section 5.7 | 既知制約（code-knowledge）との照合 | DOCS が設定され、文書化したファイルに当てはまる既知制約（`code-knowledge-boundary.md`「## 知見の置き場所（MODULE）」の置き場所の規則）がある場合のみ生成。ファイルに関係する制約と照合した行を「ファイルパス」列付きで書き、関係を確認できなかった制約は置き場所ごとに1行（`照合せず`）にまとめる。それ以外は「対象外」と明記 |
| Section 5.8 | 影響仮説（変わる事実と使う側の仮説のうち、関係あり・確認できずのもの。最大30行。資料の有無・機械検査で残った不足の ⚠️、設定しない場合と同じ Python で候補を作ったとき・候補を作らずに検査したときの ⚠️ を含む） | 常時（cross 以外）。スクリプトが書く（`impact_hypotheses.py spo-section` → `assemble-spo`）。全量は `SPO-{CR}-hypotheses.md`。影響仮説のファイルが無い repo は「影響仮説は作っていない」の1行 |
| Section 6 | 機能ソースコード対応表（`SPO-{CR}-funcmap.md` へのリンク） | 常時。表本体は `SPO-{CR}-funcmap.md` に独立して格納。シグネチャ概略・直接呼び出し元数・影響種別を含む（アーキテクト方式比較用） |
| Section 7〜9 | CRS フィードバック候補・モジュールファイルリンク・気づきメモ | 常時 |

各モジュール SPO（`modules/{module-name}-spo.md`）の Section 4 は `SPECOUT_DIAGRAM_LEVEL` 設定に従うが、
調査の経路が指定するモジュール（下調べではシード候補の定義を含むモジュール、追加下調べ・依頼調査では資料にするファイルのモジュール）は、
設定に関わらず以下を強制生成する（`minimal` でも省略しない）:

| フラグ | 強制生成セクション |
|---|---|
| HAS_VAR_CHANGE（変数・フィールド変更） | Section 4.3（データ構造） |
| HAS_STRUCT_CHANGE（クラス・型変更） | Section 4.2（データ型関連図） |
| HAS_FUNC_CHANGE（関数・メソッド変更） | Section 4.5（モジュール内シーケンス図） |

## サブエージェント一覧

各フェーズのスキルから自動的に呼び出されます。直接呼び出す必要はありません。

| エージェント | 役割 |
|---|---|
| `xddp-analyst-agent` | 要求分析メモ（ANA）生成（工程2） |
| `xddp-spec-writer-agent` | 変更要求仕様書（CRS）作成・更新（工程3・4b）。arch/design/test成果物からのフィードバック反映（工程5・6b、`xddp-feedback`）も担う |
| `xddp-specout-prelim-agent` | スペックアウトの下調べ（工程4a Step A-Prelim）。CRS から変更対象の振る舞いを実装する母体コードを推論して読み、SPO サマリー・モジュール別ファイル（波紋調査に依存する節を除く）と根拠付きの Wave 0 シード候補（`work/prelim-index.md`）を書く。`work/bfs-state.json` が無い repo でのみ discovery-setup の前に起動される。SPO の仕上げ（Step A-Document）では `PRELIM_MODE: additional` で repo ごとに1回起動され、シードが直接参照するのに下調べの資料に無いファイルを読んで資料に追記する（追加下調べ。関係しないファイルは `work/prelim-gap-reviewed.md` に記録する）。下調べでは影響仮説のファイル `SPO-{CR}-hypotheses.md`（変わる事実と使う側の仮説。コードで確かめた判定つき。手順は `xddp-04-specout/impact-hypotheses.md`）も書き、関係ありの使う側を資料にする。仮説の確認で不足があれば `PRELIM_MODE: hypotheses` で起動され、影響仮説のファイルだけを直す |
| `xddp-specout-agent` | スペックアウトの discovery-setup（工程4a）。下調べのシード候補・CRS のコード表記・ENTRY_POINTS から Wave 0 のシード候補表（`work/seed-candidates.md`）を作る。`init`（BFS state 初期化）と波ループ本体は `xddp-04-specout/SKILL.md` が実行する |
| `xddp-specout-document-agent` | スペックアウトの SPO の仕上げ（工程4a Step A-Document）。repo ごとに1回起動され、ソースを読まず、SPO サマリー（§5.0 等のスクリプトが書いた欄を含む）・資料のあるモジュールの資料・funcmap の機械算出値から、SPO サマリーの LLM が書く欄（§2〜§4・§5.3・§5.4・§5.6・§5.7・§7）と funcmap を書く。影響仮説のファイル（`HYPOTHESES_FILE`）があれば、関係ありで CRS に無い外から観測できる変更を §7、確認できずの仮説を §9 に書く。追加下調べで関係なしと判断したファイル（`GAP_REVIEWED_FILES`）は、判断と理由を §5.3 に書く。モジュール資料は書かない（下調べ・追加下調べが書く）。入力が前回の成功時と変わらない再実行では起動されない。文書化手順は `xddp-04-specout/module-documentation.md` を下調べエージェントと共有する |
| `xddp-specout-classifier-agent` | Discovery BFS の1チャンク分のヒット行を意味判定（工程4a）。受け取るのは関数の範囲を決定的に取れない言語（C / C++ / Python 以外）のヒットだけで、C / C++ / Python のヒットは `specout_slice.py` が LLM を使わずに判定する。波ごとに `xddp-04-specout/SKILL.md` が並列起動する（LLM 分類に回るヒットが無い波では起動しない） |
| `xddp-architect-agent` | 実装方式検討・アーキテクチャメモ（DSN）作成（工程5） |
| `xddp-design-sync-agent` | コードと既存 DSN を読み、DSN を再生成してリビジョンファイルを出力する（`xddp-sync-design`、工程対象外・随時実行） |
| `xddp-designer-agent` | 変更設計書（CHD）作成（工程6a）。CRS に足した SP の設計の補完（共通プロシージャ「## Propagate CRS Changes」から。CHD に ID の無い形で既にある設計には ID を付け、別のバッチにあれば移す）。CRS で書き換えた SP の設計の直しと、リポジトリ間の約束（cross DSN）に合わせる直し（共通プロシージャから） |
| `xddp-chd-sync-agent` | コードと既存 CHD（該当バッチファイル）を読み、そのSP範囲の CHD 内容を現在のコード実装に合わせて直接更新する。CHD に無いファイルは、既にある SP の分だけ足す。§7 の確認項目も、番号を変えずに直し、足りないものを末尾に足し、その報告を JSON ファイルに書く（`xddp-feedback` DOC_TYPE=code、工程対象外・随時実行） |
| `xddp-coder-agent` | CHDに基づくコーディング（工程7）。CRS から消えた SP の変更の戻し（共通プロシージャ「## Propagate CRS Changes」から。消えた SP だけが変えたシンボルを工程7 の始めのコミットの内容に戻し、残る SP と共有するシンボルは人が選べば残る SP の設計に合わせて直す）。工程7 より後に CRS に足した SP の分だけの実装（同じプロシージャから）。CRS で書き換えた SP の設計を直した後のコードの直し（共通プロシージャから。CHD から消えたシンボルは工程7 の始めのコミットの内容に戻す） |
| `xddp-verifier-agent` | コーディング後の静的検証・コードレビュー（工程8）。設計適合性・コード品質・セキュリティ・バグリスクを検証する |
| `xddp-test-writer-agent` | テスト仕様書（TSP）生成（工程9）。CRS に足した SP のテストケースの追加（共通プロシージャ「## Propagate CRS Changes」から。既存のテストケースは変えない）。設計を直した SP のテストケースの直しと、cross の TSP のインタフェースの単位の直し（共通プロシージャから） |
| `xddp-test-runner-agent` | テスト実行・不具合修正（工程10a〜10c） |
| `xddp-specs-mod-agent` | SPO + CHD からモジュール別最新仕様書を生成・更新する（工程11 Step MOD） |
| `xddp-specs-uc-agent` | CRS UR からユースケース（`system/use-cases/`）を生成・更新する（工程11 Step UC） |
| `xddp-close-knowledge-agent` | project-rulebook upsert と code-knowledge 昇格を担当する（`xddp-close` Step C3.5・C3.6） |
| `xddp-close-cochange-agent` | 一緒に直す箇所の出どころの行ごとに、関係として登録するか・変えるもの・理由を決め、提案の表に行を書く（`xddp-close` Step C3.7。Bash・Write を持たず、知見への書き込みは `cochange_knowledge.py upsert` が行う） |
| `xddp-reviewer` | 任意成果物の単体AIレビュー |
| `xddp-req-assist-defect-agent` | 要求書作成支援の種別 `defect` の調査（工程1・`/xddp-01-req-assist`）。MODE で役割を分ける: `outline`（2a 見立て。期待する動作・今のコードの流れの図・仮説と調べ方・質問）、`research`（2b で人が頼んだ読む量の多い調べ物）、`conclude`（2c まとめ。確定した原因・横展開候補・方向性の案・判断の項目と案）、`fix`（AI レビューの指摘の修正）、`case`（不具合事例 `DC-{CR}.md` の下書き・書き直し）。人の指示・答え・確定の印は変えない |
| `xddp-req-draft-agent` | 要求書作成支援の REQ の下書き（工程1・`/xddp-01-req-assist`。種別共通）。入力・参照資料・人の判断が記録された報告から、報告のテンプレートの「REQ への対応」に従って `REQ-{CR}.md` を下書きし、種別の必須小見出しを置く |

## プロジェクト固有ファイル

`/xddp-01-init` 実行時に対象プロジェクトのルートに生成されるファイルです。

| ファイル / ディレクトリ | 生成タイミング | 説明 |
|---|---|---|
| `{CR}/` | `/xddp-01-init` | CRワークスペース。`01_requirements/` 〜 `10_test-results/`・`review/` の工程別フォルダを含む。 |
| `{CR}/progress.md` | `/xddp-01-init` | 各工程の進捗・状態・次コマンドを記録する進捗管理ファイル。各スキルが自動更新する。ヘッダの `**開発モード：**` 行は CR の開発モード（`xddp.config.md` の `DEVELOPMENT_MODE` より優先。工程の途中で変えるときは人が書き換える）。「## 工程11 更新仕様書ファイル一覧」「## 工程11 削除した仕様書ファイル一覧」は `spec_changes.py record` が作り直す（手で直さない）。 |
| `{CR}/01_requirements/req-assist/` | `/xddp-01-init`・`/xddp-01-req-assist`（開発モードに種別がある CR だけ） | 要求書作成支援の入力（`defect` は不具合報告 `DEF-{CR}.md`）・参照資料（`refs/`）・調査報告（`RCA-{CR}.md`）と流れ・経緯・詳細（`RCA-{CR}-*.md`）・試行（`trials/`）・中間ファイル（`work/`）・AI レビュー結果（`review/`）。工程2以降は読まない（要点は `REQ-{CR}.md` の下書きに入る） |
| `{CR}/03_change-requirements/work/crs-deletions/` | 共通プロシージャ「## Propagate CRS Changes」（工程4b・5・6・7・9・10、`/xddp-feedback`・`/xddp-investigate`・`/xddp-revise req`） | CRS から消えた UR・SR・SP の下流の成果物への派生の退避と記録。`{日付}-{連番}/`（書き換える前の CHD・TM・TSP の写し。CR フォルダからの相対パスのまま）・`kept.json`（人が残して直すと決めた共有の場所）・`deferred.json`（今は派生させないと決めた ID）・`code-targets.json`（工程7 より後のコードの戻しの対象と状態）・`decisions-{日付}.json`（人の決定）。`crs_dropped_refs.py` が書く。レビューの対象外 |
| `{CR}/03_change-requirements/work/crs-additions/` | 共通プロシージャ「## Propagate CRS Changes」（工程4b・5・6・7・9・10、`/xddp-feedback`・`/xddp-investigate`・`/xddp-revise req`） | CRS に足した SP の下流の成果物への派生の退避と記録。`{日付}-{連番}/`（書き換える前の CHD インデックス・CHD・TM・TSP の写し。CR フォルダからの相対パスのまま）・`not-needed.json`（CHD に入れないと決めた SP）・`deferred.json`（今は派生させないと決めた SP）・`code-pending.json`（工程7 より後に CHD に入れた SP のコードの状態）・`hints.json`（置き先の根拠）。`crs_added_refs.py` が書く。レビューの対象外 |
| `{CR}/03_change-requirements/work/crs-rewrites/` | 共通プロシージャ「## Propagate CRS Changes」と `/xddp-05-arch`・`/xddp-06-design`・`/xddp-07-code`・`/xddp-09-test` の Step A | CRS で書き換えた SP を見つけるための記録。`records.json`（下流 × repo ごとの、下流を作った時点の SP の本文）・`deferred.json`（今は見送った下流と SP）・`origins.json`（出どころの根拠）と、`{日付}-{連番}/`（AI に直させる前の CHD・TSP・TM・cross DSN・cross の CHD の写し）。`crs_rewritten_refs.py` が書く。レビューの対象外 |
| `{CR}/03_change-requirements/work/feedback-items.json`・`feedback-items.md`・`feedback-items-guard.json` | `/xddp-feedback {CR} code` Step 3 | CRS に足す項目の候補・人に示す一覧の全文・フックが読む行（`feedback_approval.py items`）。次の実行で作り直す。実行が終わった後は消してよい。レビューの対象外 |
| `{CR}/02_analysis/work/ana-answers.json` | `ana_questions.py`（`/xddp-02-analysis`） | 本文に反映した人の回答の記録。今の ANA の回答と比べて、未反映の回答を見つける。手で直さない。レビューの対象外 |
| `{CR}/03_change-requirements/work/crs-excel-state.json`・`crs-excel-edits/` | `crs_md2excel.py`（Excel を作り直すすべての工程・`/xddp-md2excel`） | 確認用 Excel を作った時の内容と CRS のハッシュの記録と、人が直した Excel の退避（`CRS-{CR}-{日時}.xlsx`）。退避した Excel は `/xddp-excel2md {CR} {パス}` で取り込める。レビューの対象外 |
| `{CR}/03_change-requirements/open-items-{CR}.md` | 共通プロシージャ「## Regenerate CRS Excel」（CRS を書き換えた後） | CRS に残った未決の全件の一覧（`crs_open_items.py write`）。`progress.md` の「備考・メモ」に件数・リンク・反映の方法が1行入る（工程4 の前は、工程4 の後に決めてよいという案内も）。CRS を直接直した後は、次に作り直すまで前の内容のまま（今の件数は `/xddp-status`）。手で直さない。レビューの対象外 |
| `{CR}/review-request.md` | 共通プロシージャ「## Human Review Gate」（ゲートで待っている間だけ） | 人レビューの案内の全文（`xddp_gate_message.py write`）。`progress.md` の「備考・メモ」にリンクが1行入る。「レビュー完了」の後に両方とも消える |
| `{CR}/.step-resume-{工程}.json` | `/xddp-02-analysis`・`/xddp-03-req`・`/xddp-04-specout`・`/xddp-05-arch`・`/xddp-06-design`・`/xddp-07-code`・`/xddp-09-test` | 途中で止まった工程を続きから始めるための記録（`xddp_resume.py`）。工程が ✅・⏭️ になると消える。手で直さない |
| `{CR}/02_analysis/work/backup/`・`{CR}/03_change-requirements/work/backup/`・`{CR}/{工程}/{repo}/work/backup/`（工程4〜6・9） | 共通プロシージャ「## Step Entry」「## Resume Units」（工程2〜6・9） | 作り直す前の成果物とレビューファイル（`{日時}/`）。工程4〜6 が書き換える前の CRS の写しは `03_change-requirements/work/backup/` に置く。人の修正を取り戻すときに使う。レビューの対象外 |
| `{CR}/06_design/{repo}/work/feedback-code/` | `/xddp-feedback {CR} code` | 確認項目の変化の報告（`{CHD}.report.json`。`xddp-chd-sync-agent` が書く）と、承認の画面の全文 `approval.md`・その一覧 `approval.json`（`feedback_approval.py screen`）、案のレビュー `06_design-review-{X}.md`（承認すると `review/` に移る）とその記録 `reviews.json`（`feedback_approval.py prepare`）、承認の後の確認項目の報告 `final.md` とフックが読む `guard.json`（`feedback_approval.py approve`）。次の実行で作り直す。`/xddp-feedback {CR} code` が最後の報告まで終わるか、承認せずに止まった後は、消してよい。レビューの対象外 |
| `{CR}/07_coding/{repo}/work/base-commit.json` | `/xddp-07-code` Step -1 | コードを書く前のコミット（`head`・`branch`・記録日）。CRS から消えた SP のコードを戻す先と、AI レビュアーに渡す変更前のコードと、変更ファイルと CHD の照合に使う。作業ツリーが dirty・コミットが無い・`VCS_TYPE: none` のときは書かない。既にあれば上書きしない |
| `{CR}/07_coding/{repo}/work/base-src/` | 共通プロシージャ「## Invoke Reviewer」（工程7 の開始後の repo の CHD のレビュー） | CHD の変更ファイルと、工程7 の始めから変わったファイルの、コードを書く前の内容。`review_context.py` が `base-commit.json` のコミットから書き出し、毎回作り直す。消してよい。レビューの対象外 |
| `{CR}/07_coding/{repo}/work/backup/{日時}/` | 共通プロシージャ「## Check CHD Scope」（工程7・8） | 人が取り消すと決めたファイルの、取り消す前の内容。`chd_scope_check.py revert` が書く。消してよい。レビューの対象外 |
| `{CR}/08_code-review/CONFIRM-{CR}.md` | `/xddp-07-code`・`/xddp-08-verify`（最後の報告の直前） | 静的検証の「要確認」の一覧と決め方の案内（`chd_scope_check.py report`。最後の報告に出すものと同じ）。次の静的検証の始めに消え、「要確認」が無ければ作られない。設計書に無い変更・設計書と違う実装・文書の食い違いがあるときは、`progress.md` の「備考・メモ」に件数とリンクが1行入る。検証の時点のもので、直した後は `/xddp-08-verify` で作り直す。手で直さない。レビューの対象外 |
| `{CR}/profile.json` | `/xddp-01-init`・`/xddp-set-profile` | CR プロファイルの定義の写し（`base` を展開済み）。以降の工程は定義ファイルではなくこの写しを読む。手で直さない（直すときは定義ファイルを直して `/xddp-set-profile {CR} {名前}` で写し直す）。 |
| `xddp-profiles/{名前}.json` | 人が作る（任意） | 独自の CR プロファイルの定義。書き方は `xddp.config.md` の「CR プロファイル設定」。`xddp_profile.py validate --workspace-root .` で検査する。 |
| `{CR}/.latest-specs-baseline.json` | `/xddp-11-specs` Step 0 | 工程11 の最初の実行の時点の latest-specs の基準（相対パスと SHA-256）。工程11・close・中止が latest-specs の変更を知るのに使う。 |
| `survey/{repo}/specs-work/latest-specs/{repo}/` | `/xddp-survey` Step 6 | survey (c) の作業場所。承認の前の生成・レビューをここで行い、Step 8 の最後に消す。 |
| `project-rulebook.md` | `/xddp-01-init` | プロジェクト固有の命名規約・アーキテクチャ決定・既存パターン・ドメイン制約（1.6）を記録するAI参照ファイル。工程2（要求分析）が要求書から規約の候補を追記し、ドメイン制約を要求分析に使う。工程5〜10・`/xddp-sync-design`・`/xddp-feedback` が `RULEBOOK_CONTEXT` として読み込む。工程4（specout）開始前に記入すると以降の成果物の品質が上がる。なくても動作するが、記入推奨。マルチリポジトリの場合は「1.5 リポジトリ構成」（リポジトリ名・役割・主要技術の表）も記入する。リポジトリ間の依存関係とインタフェースは `project-rulebook-cross.md` の「1. 対象リポジトリ一覧」に書く。プロジェクト全体（すべてのリポジトリ）に当てはまるものだけを書き、リポジトリ固有のものは `project-rulebook-{repo}.md` に書く。 |
| `project-rulebook-{repo}.md` | `/xddp-01-init`（構成によらず、`REPOS:` の各リポジトリについて作る） | リポジトリ固有の命名規約・コーディングパターン・ADR・禁止事項。`{repo}` は `REPOS:` のキー名と一致させる。`project-rulebook.md` と同じ工程が、そのリポジトリを扱うときに読み込む。工程2 Step B3（要求書からの候補）と `/xddp-close` Step C3.5（知見ログから）が書き足す |
| `project-rulebook-cross.md` | `/xddp-01-init`（`REPOS:` が2つ以上のときだけ） | リポジトリ間インタフェース規約・インタフェースのバージョニング。工程5〜9 の cross の処理（実装方式検討メモ・変更設計書・静的検証・テスト設計）が共通ファイルと一緒に読み込む。`/xddp-close` Step C3.5 がリポジトリ間インタフェースの決まりに当たる知見を書き足す |
| `xddp.config.md` | `/xddp-01-init` | specout粒度・波紋調査前のシード確認の有無（`SPECOUT_SEED_GATE`。既定 `true`＝人が候補表と repo ごとの波紋調査の要否を確定するまで待つ。`false` は確認せず全 repo で波紋調査を行う）・波紋調査の波数上限（`SPECOUT_MAX_WAVE_DEPTH`。既定 `6`＝探索の起点の波から数えて6波。上限に達したら打ち切り記録を残して自動完了し、上げて再実行すると続きから探索する）・シード確認の同じ呼び出し口の関数（`SPECOUT_CALLSLOT_MAX_PER_FIELD`。既定 `30`＝1つの欄のおすすめがこの件数を超えたらおすすめにしない。`0` で無制限／`SPECOUT_CALLSLOT_MAX_WAVE_DEPTH`。既定 `2`＝人が選んだときに作る調査 `callslot` の波数）・1波のヒット予算と LLM 分類の上限（`SPECOUT_WAVE_HIT_BUDGET`。既定 `10000`／`SPECOUT_LLM_HIT_BUDGET`。既定 `160`）・変更の中心として扱うファイル数の目安（`SPECOUT_MAX_AFFECTED_FILES`。既定 `20`。シードの直接参照ファイル数がこれを超えたら CR の分割を推奨する警告を出し、追加下調べも repo ごとの累計でこの件数まで）・判定エンジン（`SPECOUT_SLICE`＝`auto`/`off`・`SPECOUT_SLICE_IGNORE_CALLS`・`SPECOUT_SLICE_H_AS`・`SPECOUT_SLICE_PYTHON_BIN`）・参照解決バックエンド（`SPECOUT_BACKEND`。既定 `auto`＝識別子索引 `index`）・一緒に直す候補の閾値と深さ（`DESIGN_COCHANGE_MIN_FIELDS`。既定 `3`・`DESIGN_COCHANGE_MAX_DEPTH`。既定 `4`）・AIレビュー最大回数・テストフレームワーク・テストケース粒度・カバレッジ閾値などの設定ファイル。マルチリポジトリ構成の場合は `REPOS:` セクションにリポジトリ名とパスを定義する。 |
| `latest-specs/` | `/xddp-01-init` | `/xddp-11-specs` で生成された最新仕様書の格納先（ドラフト領域）。Kruchten 4+1 ビューモデルに基づいた多階層ディレクトリ構造（下記参照）。初回 specout 時は空でよい。 |
| `latest-specs/{repo}/{module}/` | `/xddp-11-specs` | モジュール機能仕様（spec.md・state-machine.md・structure.md・sequences/）。Logical View に対応。spec.md のフロントマター `module-dir` がモジュールの範囲（`REPO_PATH` 相対）で、名前の決め方が違っても同じ範囲なら同じディレクトリに書く。 |
| `latest-specs/{repo}/overview/` | `/xddp-11-specs` | リポジトリ全体ビュー（architecture.md・data-model.md・crud.md・dfd.md・sequences/）。Development View / Process View に対応。 |
| `latest-specs/cross/interfaces/{if}/` | `/xddp-11-specs` | クロスリポジトリインタフェース仕様（spec.md・schema.md）。マルチリポジトリのみ生成。 |
| `latest-specs/cross/sequences/` | `/xddp-11-specs` | クロスリポジトリシーケンス図。Process View（クロス）に対応。 |
| `latest-specs/system/use-cases/{uc}/` | `/xddp-11-specs` | ユースケース記述（description.md・sequences/）。Use Case View (+1) に対応。CRS に UR がある場合に生成。 |
| `docs/specs/` | `/xddp-close` | 人レビュー済みの承認済み仕様書の格納先。`latest-specs/` から昇格されたファイルが置かれる。 |
| `improvement-backlog.md` | `/xddp-close` | 改善バックログ。各工程の「気づき・提案メモ」のうち今回対応しなかったものを `IDEA-{CR}-{NN}` エントリとして蓄積する（下の「改善バックログと知見ログの ID・表」）。 |
| `baseline_docs/defect-cases/` | `/xddp-01-req-assist`（保留）・`/xddp-abort`・`/xddp-close`（人が昇格を選んだとき） | 不具合事例（症状 → 調べ方 → 原因 → 対策）。ワークスペース全体で1つ。`DC-{CR}.md` と、`case-promote` が `DC-*.md` のメタデータから毎回作り直す索引 `index.md`。工程1 の見立てで `case-search` が手がかりの文字列で候補を探す（[ADR-0045](docs/adr/ADR-0045-defect-cases.md)） |
| `baseline_docs/{repo}/knowledge/code-knowledge/_cochange/` | `/xddp-close`（Step C3.7）・`/xddp-update-knowledge`（`cochange`） | 一緒に直す箇所の知見。「変えるもの X を種類 K の点で変えたら、一緒に直すもの Y も直す」関係を1行1関係の表（`CC-NNN`）で貯める。`cochange_knowledge.py` だけが作り・書き（人は直接直してよい）、ファイルは変えるもののファイルの置き場所（`{MODULE}`）で分ける。工程4a の下調べが影響仮説の手がかりとして照合する。形式は `xddp-rules/change-facts.md`、場所は `code-knowledge-boundary.md`「## 宛先ルーティング表」の「一緒に直す箇所」の行（[ADR-0032](docs/adr/ADR-0032-cochange-knowledge.md)） |
| `lessons-learned.md` | `/xddp-close` | 知見ログ。CR全体を通じて得た教訓を `LL-{CR}-{NN}` エントリとして記録し、次のCR以降に活かす（下の「改善バックログと知見ログの ID・表」）。 |

### 改善バックログと知見ログの ID・表

- **ID:** close が書く LL・IDEA は `LL-{CR}-{NN}`・`IDEA-{CR}-{NN}`（例 `LL-CR-2026-970-01`）。CR を持たない登録（`/xddp-update-knowledge … lesson` 等）は `LL-M{YYYYMMDD}-{NN}`（番号は `promote.py index` が決める）。ワークスペースが別でも ID は重ならない。
- **表は手で直さない:** 知見ログの「エントリ一覧」「タグ別インデックス」、バックログの「1. サマリ」「2. バックログ一覧」は `promote.py index` がエントリから作り直す。人・AI はエントリだけを書く。
- **バックログの正は `{DOCS}/improvement-backlog.md`:** close は `{XDDP_DIR}/improvement-backlog.md`（受け口）の IDEA のうち `{DOCS}` に無い ID だけを足し込む。ステータス・対応CR 等は `{DOCS}` の §3 で直す（`{XDDP_DIR}` 側を直しても届かない）。取り消すときはエントリを消さず、ステータスを `❌ 却下` にする（消すと次の close で `{XDDP_DIR}` 側から足し込まれて戻る）。
- **close の再実行:** 今の CR の IDEA・LL が既にあれば Step B・C は追記しない。作り直すなら、それらを消してから再実行する。前回の close で `{DOCS}` に昇格済みなら、`{DOCS}` 側の同じ ID のエントリも消す。消さなければ上書きされず、Step D に「内容が違うので上書きしなかった」として示される。

例: `CR-2026-970` の close を再実行して `IDEA-CR-2026-970-01` の内容を作り直したが、`{DOCS}/improvement-backlog.md` の同じ ID を消し忘れた場合、Step D に `IDEA-CR-2026-970-01` が「`{DOCS}` と内容が違う今の CR の IDEA」として出る。どちらを採るかを決め、`{DOCS}/improvement-backlog.md` の §3 のそのエントリを直す（ステータス・優先度・対応CR・CR化の判断メモだけを `{DOCS}` で直した場合は報告されない）。

### VCS設定

`xddp.config.md`「## 6. バージョン管理設定」で以下のキーを指定できます。

| キー | デフォルト | 説明 |
|---|---|---|
| `VCS_TYPE` | `auto` | バージョン管理システム（`auto`/`git`/`none`。Git 以外の VCS を使う場合は `none` を指定する） |
| `VCS_BRANCH_PREFIX` | `feature/` | 自動生成ブランチ名の接頭辞（Git のみ） |
| `VCS_BASE_BRANCH` | `auto` | 新規作業ブランチの起点 ref（`auto`=リモート既定ブランチ／`main`／`master`の順で解決。Git のみ） |
| `VCS_AUTO_BRANCH` | `true` | 工程7開始時に作業ブランチを自動作成するか（Git のみ） |
| `VCS_COMMIT_ON_STEP` | `7,10` | 自動コミットする工程番号（カンマ区切り。`none` で無効。Git のみ） |

## マルチリポジトリ対応

複数リポジトリにまたがる変更要求（マイクロサービス構成など）に対応しています。

### セットアップ

**1. `xddp.config.md` の設定**

```yaml
REPOS:
  api: ../tasksaas-api
  worker: ../tasksaas-worker
  notify: ../tasksaas-notify
  shared: ../tasksaas-shared
```

パスは `xddp.config.md` からの相対パスまたは絶対パスで指定します。
リポジトリ名（左辺）は CHD・SPO の `リポジトリ:` フィールドや変更対象ファイル一覧で使用される識別子になります。

テストフレームワークをリポジトリごとに個別指定することもできます：

```yaml
TEST_FRAMEWORK_REPOS:
  api: pytest
  worker: pytest
  notify: pytest
  shared: pytest
```

**2. `project-rulebook.md` の設定**

「1.5 リポジトリ構成」セクションにリポジトリ名・役割・主要技術の表を記入します。
`xddp.config.md` の `REPOS:` のリポジトリ名と一致させてください。
リポジトリ間の依存関係とインタフェースは `project-rulebook-cross.md` の「1. 対象リポジトリ一覧」に記入します。

### 動作

| フェーズ | マルチリポジトリ時の動作 |
|---|---|
| `/xddp-04-specout` | 各リポジトリの波紋調査（Discovery BFS）は独立に実行される。全リポジトリの調査完了後、`Step A-cross` が共有インタフェース（他リポジトリへ提供される関数・変数等）を意味判定し `cross/SPO-{CR}-cross.md` に記録する（今のコードに依存が無くても、CRS がリポジトリ間のインタフェース・共有データ・共有定数を追加する CR では作り、追加するものを §11 に書く）。`SPECOUT_CROSS_PROPAGATE`（既定: 有効）が有効な場合、識別された共有インタフェースについて `Step A-cross-propagate` が消費リポジトリ側に1ラウンドのみ新しい波紋調査（`cross-{提供 repo}-{n}`）を作って採用する（`cross/work/cross-propagation-targets.json`／`cross-propagation-log.json` を介して機械的に対象を管理。再実行をまたいでも連鎖的な追跡（A→B→C→…）はしない） |
| `/xddp-07-code` | CHD の各 Before/After ブロックの `リポジトリ:` フィールドを読み取り、実際のリポジトリパスを解決してコードを適用する |

---

## ファイル構成

```
ClaudeCode/
├── setup.sh                    ← セットアップスクリプト
└── .claude/                    ← ~/.claude にコピーされる
    ├── agents/                 ← サブエージェント定義（一覧は「## サブエージェント一覧」）
    └── skills/                 ← フェーズ実行ロジック＋スラッシュコマンド（一覧は「### フェーズ一覧」）
        ├── xddp-{名前}/        ← SKILL.md と、そのスキルが所有する templates/・scripts/・低頻度手順の *.md
        ├── xddp-01-req-assist/kinds/ ← 要求書作成支援の種別の定義（defect.json。組み込みだけ）
        ├── xddp-common/        ← スキル共通ロジック（user-invocable: false）
        │   ├── procedures/          ← 複数スキルが参照する共通プロシージャ
        │   ├── profiles/            ← 組み込みの CR プロファイルの定義（full.json・quick.json）
        │   ├── reviewer-checklists/ ← xddp-reviewer が文書の種類ごとに読むチェックリスト
        │   ├── schemas/             ← CRS の JSON のスキーマ（公式の usdm-schema の写しと、XDDP 固有の項目の定義）
        │   ├── scripts/             ← 全スキルの基盤になる決定的処理スクリプト
        │   └── templates/           ← 特定のスキルが所有しない共有テンプレート
        ├── xddp-templates/     ← スキル作成用のひな形（SKILL.mdなし）
        └── xddp-rules/         ← XDDP規約・ルール文書（SKILL.mdなし）
docs/
├── REQ-2026-001_要求書.md       ← このリポジトリ自体の要求書
└── adr/                        ← XddpSettings自身の設計判断記録（ADR）
plans/                          ← ツール修正のプラン（レビュー結果は plans/review/）
tools/                          ← 開発時テストハーネス（説明は tools/README.md）
```

`ClaudeCode/.claude/` 配下だけが `setup.sh` で `~/.claude/` へコピーされる。`docs/`・`plans/`・`tools/` は開発リポジトリ限定で、デプロイしない。
