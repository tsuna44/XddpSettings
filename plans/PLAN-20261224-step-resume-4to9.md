# PLAN-20261224-step-resume-4to9

作成日: 2026-12-24（PLAN-20261223-step-entry-and-resume から、工程4〜7・9 の再開を分けた）  
ステータス: **実装完了**（1.4 の D3・D4 は人が決定済み。D5・D6 は 2026-12-24 に人が決定。AI レビューの結果は6節）

---

## 1. 背景・目的

通し評価（CR-2026-910）の F-06「途中で止まった工程を再実行すると、成果物の生成からやり直す。希望は『止まったところから再開する』」（`~/xddp-eval/fullrun-20261220/FINDINGS.md` 169 行）のうち、工程4〜7・9 に対応する。

PLAN-20261223-step-entry-and-resume（以下「前のプラン」）が作る入口の確かめ・再開の記録・レビューとゲートの再開を使う。前のプランは実装完了（2026-12-24、コミット 2ff7a9d）。
「続きから」「作り直す」「単位」「ゲート待ち」などの言葉は、前のプランと同じ意味で使う。

パスは特に書かない限り `ClaudeCode/.claude/` から。行番号は、1.1・3.5 は前のプランの実装前（コミット 52af771）、ほかはコミット 2ff7a9d。前のプランの約束は、プランの文でなくコミット 2ff7a9d の実装を「変更前」とする。

### 1.1. 調査結果

手順の読み取りによる。工程を実際に止めて再実行する確かめはしていない。

**止まった工程を再実行したときの動き**

| 工程 | 今の動き | 根拠 |
|---|---|---|
| 4 | 下調べ・シード確認・波紋調査は再開する。SPO の仕上げは、入力が変わらなければエージェントを呼ばない。**cross SPO の作成、AI レビュー、人のレビュー待ち、CRS への反映は、最初から行う** | `skills/xddp-04-specout/SKILL.md` 227〜232 行（再開の表）、「## Step A-cross」「## Step A2」「## Step A3」「## Step B」。`procedures/specout-finish.md` 228〜229 行 |
| 5 | Step C（CRS への反映）は `--from-step-c`、波紋調査は同じ名前の調査を再利用。DSN の作成と AI レビューは最初から | `skills/xddp-05-arch/SKILL.md` 70〜74・271 行 |
| 6 | 索引を `(生成中)` で書き直し、全 repo・全バッチの CHD を作り直す | `skills/xddp-06-design/SKILL.md`「## Step A」手順2・3 |
| 7 | 書きかけのコードに対し、全 repo のコーディングをもう一度行う。設計の Before と違う箇所は「食い違い」としてメモに残る | `skills/xddp-07-code/SKILL.md`「## Step A」、`agents/xddp-coder-agent.md` Rules 6 |
| 9 | 全 repo の TSP を作り直す | `skills/xddp-09-test/SKILL.md`「## Step A」 |

**再開の設計に効く事実**

| 事実 | 根拠 |
|---|---|
| 状態の列は「どの Step か」までしか分からない。repo 別の進捗表は複数 repo のときだけあり、CHD のバッチ単位・レビューの回数は残らない | 各 SKILL.md「## Step 0.5」 |
| 人に示す注記（SP-ID 照合の警告、一緒に直す候補・回帰の注記、分量の警告等）は会話の中の変数だけにあり、手順を飛ばすと失われる | 工程5 `REPO_WARNINGS_MAP`、工程6 `SCALE_WARNING`・`MISSING_SP_NOTE`・`COCHANGE_NOTES`・`REGRESSION_NOTES`・`OVERSIZED_FILES`、工程9 `REQ_COVERAGE_REMAINS` |
| CRS の SP の本文の記録は、SP を指定して行える（`record --sp-ids`） | `skills/xddp-common/scripts/crs_rewritten_refs.py` の `cmd_record` |
| 工程7 の作業ブランチの切り替えは、既にそのブランチにいれば未コミットの変更があっても成功する。最初のコミットの記録も上書きしない | `xddp_vcs.py` の `git_branch`、`skills/xddp-07-code/SKILL.md`「## Step -1」手順5 |
| 工程6 には人レビューのゲートが2つある（2つ目は、候補・回帰の作り直しで CHD を書き換えたときだけ） | `skills/xddp-06-design/SKILL.md`「## Step B2」の最後の項 |
| 工程7・9 の始めの派生は、コード・TSP をその工程が全部作り直す前提で、反映を省く | `procedures/propagate-crs-changes.md` L106・L218・L300・L353 |

### 1.2. 方針

1. **再開:** 前のプランの 1.2 の 2・3（単位ごとの記録、元の資料の変化を人に示す）を、工程4〜7・9 に広げる。
2. **CRS の変更:** 終わった単位を飛ばしても CRS の変更が抜けないよう、工程7・9 の始めの派生に、作り直さない repo を伝える。
3. **人が確かめたもの:** ゲートより前をやり直したときは、もう一度ゲートを通す。ゲートの後から続けるときは、確かめ終えた成果物を書き直さない。

### 1.3. 範囲外

- 工程4 の下調べ〜波紋調査と、工程5 の波紋調査・`--from-step-c` の仕組みそのもの。今の再開の仕組みをそのまま使う。
- エージェント1回の呼び出しの途中からの再開。呼び出しの途中で止まった単位は、その単位だけやり直す。

### 1.4. 人が決めたこと

| # | 論点 | 決定 |
|---|---|---|
| D3 | 再開できる範囲 | 人のレビュー待ちに限らず、成果物の作成・AI レビュー・コーディングの途中からも再開する。対象は工程2〜7・9【2026-12-24】。本プランは工程4〜7・9 を受け持つ |
| D4 | プランの分け方 | 2つに分ける。入口・出口と工程2・3 の再開を先に行い、工程4〜7・9 の再開は本プランにする【2026-12-24】 |
| D5 | 工程5 の途中で人が足した波紋調査（分割前の指摘 #41） | 続きからのとき、新しい要約を示して DSN に反映するかを人に尋ね、「反映する」なら `reflect:{repo}` で入れる（3.4.2）【2026-12-24】。採らなかった案は、「作り直す」を案内するだけにする（エージェントを変えずに済むが、人が直した DSN が失われる） |
| D6 | 人のレビュー待ち（`👀`）の間の `/xddp-06-design {CR} regression` | 使えるようにする（3.4.3）【2026-12-24】 |

（D3・D4 の番号は前のプランの 1.4 と同じ。）

### 1.5. 分割前から引き継いだ指摘

[分割前のレビュー](review/PLAN-20261223-step-entry-and-resume-review-v1.md) の未対応5件は、次の節に反映した。

| # | 内容 | 反映先 |
|---|---|---|
| 38 | 工程4 が止まっている間に採用した調査・足した資料が、SPO と CRS に入らない | 3.4.1「残った作業」の B |
| 39 | 残った波紋調査の条件の漏れ（`callslot`、伝播の未投入と `deferred`） | 3.4.1「残った作業」の A |
| 40 | 下調べのやり直しの警告の条件が、実際の判定と違う | 3.4.1「残った作業」の警告 |
| 41 | 工程5 の途中で人が足した波紋調査が DSN に入らない | 1.4 の D5、3.4.2 |
| 42 | 索引の「SP数」の列 | 3.4.3 |

---

## 2. 変更対象ファイル

| ファイル | 変更種別 | 概要 |
|---|---|---|
| `skills/xddp-common/scripts/xddp_progress.py` | 修正 | `RESUMABLE_STEPS` に工程を足す |
| `skills/xddp-common/scripts/xddp_resume.py` | 修正 | `backup --copy`、`begin --notes-stdin`、`drop --unit`、`digest`、`clear`、`changed_since_begin`、repo ごとの退避先（3.1） |
| `skills/xddp-04-specout/scripts/specout_bfs.py` | 修正 | `finish-needed` の出力に `docs_sha256` を足す（3.4.1） |
| 上の3つの `scripts/tests/test_*.py` | 修正 | 5節のテスト |
| `skills/xddp-common/procedures/step-entry.md`・`resume-units.md` | 修正 | 任意の入力 `ASK_RESUME`・`ASK_WHEN_DONE`・`GATE_FILES`・`COPY_FILES`、工程4〜7・9 の決まり |
| `skills/xddp-common/procedures/cross-artifact-review.md` | 修正 | 任意の入力 `RESUMABLE` |
| `skills/xddp-common/procedures/review-loop.md`・`final-review-pass.md` | 修正 | 任意の入力 `RESUME_FILES`（3.6） |
| `skills/xddp-common/procedures/human-review-gate.md` | 修正 | 出力 `CHANGED_FILES`（3.6） |
| `skills/xddp-common/procedures/propagate-crs-changes.md` | 修正 | 任意の入力 `REBUILD_REPOS`、出力 `LEFT_TO_STEP`（3.5） |
| `skills/xddp-common/procedures/ripple-redo.md` | 修正 | `arch-*` の案内文だけ（3.4.2） |
| `skills/xddp-investigate/SKILL.md` | 修正 | 案内文だけ（`arch-*` の完了、`finish` の後の工程5。3.4.2） |
| `skills/xddp-04-specout/SKILL.md`・`xddp-05-arch`・`xddp-06-design`・`xddp-07-code`・`xddp-09-test` | 修正 | Step Entry の入力、単位の記録、続きからの進み方。`xddp-06-design` は、人のレビュー待ちの間も `regression` を受け付ける（3.4.3） |
| `skills/xddp-revise/SKILL.md`・`skills/xddp-status/SKILL.md` | 修正 | 続きからの案内に、工程4〜7・9 のコマンドを足す（3.2） |
| `skills/xddp-08-verify/SKILL.md` | 修正 | 設計の誤りで差し戻すとき、工程7 の再開の記録を消す（3.4.4） |
| `agents/xddp-coder-agent.md` | 修正 | 任意の入力 `CONTINUE_PARTIAL` |
| `agents/xddp-architect-agent.md` | 修正 | 反映モードで、案に結び付かない調査も受け取る（3.4.2） |
| `CLAUDE.md`（リポジトリ直下） | 修正 | 中間ファイルの置き場所（3.8） |
| `README.md`、`docs/adr/`（前のプランの ADR に追記） | 修正 | 再開の説明、ファイル構成の図、決定の記録 |

---

## 3. 変更内容

「変更前: なし」は、新しく足す節・ファイルを指す。「変更前（実装済み）」は、前のプランで実装されたファイルの今の動き・文。

### 3.1. `xddp_progress.py` と `xddp_resume.py`

- `RESUMABLE_STEPS`: 3.9 の段階ごとに工程を足す。
- **記録のまとめ方:** 工程4a・4b は 4a、工程6a・6b は 6a、工程7・8 は 7 の1つにまとめる。
  記録を消すのは `RESUMABLE_STEPS` の工程（4a・5・6a・7・9）の `✅`・`⏭️` だけで、工程4b・6b・8 の更新では消さない。`/xddp-08-verify` は工程8 だけを `✅` にするので、ここで消すと、工程7 の途中で人がコードを直して検証した後の再実行が、全 repo のコーディングのやり直しになる。
- **完了の順:** 工程4b・6b・8 を先に `✅` にし、記録を消す 4a・6a・7 を最後にする（3.4.1・3.4.3・3.4.4 の表）。完了の更新に渡す `NEXT_COMMAND` は、最後になる 4a・6a・7 の更新に付け替える。今の順だと、間で止まったときに記録だけが消え、再実行が最初からになる。

`xddp_resume.py` の変更（「変更前」は実装済みの動き）:

| サブコマンド | 変更前 | 変更後 |
|---|---|---|
| `begin` | `begin --unit U --outputs …`（`--outputs` は必須） | `begin --unit U [--outputs …] [--notes-stdin]`。出力の無い単位でも始められる。単位の途中の値（人の答え等）を残す。同じ単位でもう一度呼ぶと、値だけを置き換え、始める前の SHA-256 は変えない。`status` の `notes` に出し、`done` の値があればそちらを使う |
| `drop` | `drop --unit-prefix X [X …]` | `drop [--unit U …] [--unit-prefix X …]`。`--unit` は名前が完全に同じ単位だけを取り消す |
| `backup` | `backup --files …`（移す） | `backup [--copy] --files …`（`--copy` なら写す。既定は移す） |
| `status` | — | `begin` だけの単位に、始めてから変わった出力（`changed_since_begin`: `{単位: [ファイル…]}`）を付ける。`outputs_changed` で比べないのは、その変わった出力だけにする（今は `begin` だけの単位の出力をすべて比べないので、触っていない repo の人の直しまで見えなくなる）。**`begin` のときに無かった出力は、今も無くても「無くなった」と数えない**（`begun` に入れ、続きから始められる単位とする）。今は出力のファイルが無い単位を `begun` に入れないので、初めてファイルを作る単位（`code:{repo}` のメモ、`tm` の TM）の途中で止まると、続きからにならない |
| `digest` | なし | `digest --base DIR --files-stdin`: 標準入力のファイル（1行に1つ。DIR からの相対パスか絶対パス）の名前と内容から、1つの SHA-256 を返す。無いファイルは「無い」として数える。CR フォルダの外（ソースコード）も指定できる。`--cr-path`・`--step` は要らない |
| `clear` | なし | `clear`（`--cr-path`・`--step` だけ）。記録を消す。無くても成功とする（3.4.4） |

`drop --unit` を足すのは、前方一致だけだと repo 名が `app` と `app-ui` の CR で、`chd:app` を取り消すつもりが `chd:app-ui` まで消えるため。

- **退避先:**
  **変更前（実装済み）:** `{工程}/work/backup/{日時}/` に、`{工程}/` より下のパスを残して置く（例: `04_specout/work/backup/{日時}/{repo}/…`）。
  **変更後:** `{工程}/{repo}/…` のファイルは `{工程}/{repo}/work/backup/{日時}/`（cross も同じ）。`{工程}/` の直下のファイルと、工程2・3 のフォルダ（`02_analysis/`・`03_change-requirements/`）のファイルは変更前のまま。工程4〜6 が写す CRS は `03_change-requirements/work/backup/` に入る。

**退避するもの**

| 対象 | 「作り直す」 | 書きかけの単位のやり直し |
|---|---|---|
| DSN・CHD（索引を含む）・TSP | 移す | 移す（CHD の索引は触らない） |
| レビューファイル | 移す | 3.4 の「取り消す範囲」の表のとおり |
| cross SPO | 写す | 写す |
| repo の SPO・モジュール資料 | 退避しない（工程4 の決まりは 3.4.1） | 退避しない（SPO の仕上げが自分で退避する） |
| その場で直す CRS（`crs-update` 等） | — | 写す |
| ソースコード・コーディングメモ | 退避しない | 退避しない |

**理由:** cross SPO を写しにするのは、作り直すときに既存のファイルから「## 追加探索の実施記録」を引き継ぐ決まり（`xddp-04-specout/SKILL.md`「## Step A-cross」）を保つため。

### 3.2. `procedures/step-entry.md`

Input に足す（変更前: なし）。
- `ASK_RESUME`（既定 true）: false なら手順4 を行わず `resume` を返す。記録が無ければ `init` して `start`。
- `ASK_WHEN_DONE`（既定 true）: false なら、状態が `✅` のときは手順4 を行わず、`init` して `start`。
- `GATE_FILES`（既定: `TARGET_FILES` からレビューファイルを除いたもの）: 人レビューのゲートに着いていれば必ずあるはずの成果物。
- `COPY_FILES`（既定: 空）: 「作り直す」のとき、移さずに写す成果物。

手順の変更:

| 箇所 | 変更前（実装済み） | 変更後 |
|---|---|---|
| 手順1 の最後の項 | `TARGET_FILES` の成果物（レビューファイルを除く）が1つでも無ければ、`gate_waiting` を null として扱う | `GATE_FILES` が1つでも無いか、`GATE_FILES` に空の一覧が渡されたときは、`gate_waiting` を null として扱う |
| 手順4 の尋ねる条件 | `TARGET_FILES` のどれかがある | `TARGET_FILES`・`COPY_FILES` のどれかがある |
| 手順4 の選択肢 `2` | `{RS} backup … --files {TARGET_FILES}` → `init` | `COPY_FILES` があれば `{RS} backup --copy … --files {COPY_FILES}` → `TARGET_FILES` があれば `{RS} backup … --files {TARGET_FILES}` → `init`。どちらかが失敗したら停止する |

`STALE_REVIEWS` は、工程7 では使わない（検証のやり直しの決まりが同じ役目を持つ。3.4.4）。

**理由:** 2つを分けるのは、当たる場面が違うため。`ASK_RESUME` は、起点を指定した再実行のように、人の指示から「続きから」と決まる場合に使う。`ASK_WHEN_DONE` は、完了後の再実行を工程自身が案内している工程（4・7）で、案内どおりの操作に問いかけを増やさないために使う。`GATE_FILES` を分けるのは、cross の成果物や工程5 の比較のように、無いのが普通のファイルが `TARGET_FILES` に入るため。

**工程ごとの入力**（今ある Step Entry の節に足す。3.4 の「手順ごとの変更」の表）

| 工程 | `TARGET_FILES`（ほかに、それぞれのレビューファイル） | `GATE_FILES` | ほかの入力 |
|---|---|---|---|
| 4a | なし（レビューファイルだけ。repo・cross とも） | 対象の repo の SPO | `COPY_FILES`: cross SPO。`ASK_WHEN_DONE: false`。`REDO_TEXT`: 「SPO の仕上げ・cross SPO・AI レビューからやり直す（下調べ・波紋調査は、入力が変わったところだけ直す。仕上げの警告に従って `check.json` を消した・SPO の見出しを戻したときは、こちらを選ぶ）」 |
| 5 | DSN（索引・案・比較）、cross DSN | 対象の repo の `DSN-{CR}.md`（索引） | — |
| 6a | CHD（索引・バッチ）、cross CHD | 対象の repo の索引と、その表に載るバッチファイル | — |
| 7 | なし（3.4.4） | —（ゲートが無い） | `ASK_WHEN_DONE: false`。`REDO_TEXT`: 「全リポジトリを設計書と照らして、もう一度コーディングする（コードは戻さない）」 |
| 9 | TSP、cross TSP | 対象の repo の TSP | — |

- `GATE_FILES` の「対象の repo」は、その工程の repo 別の進捗表に行がある repo（`cross` の行は除く）。表が無ければ、`REPOS_KEYS` のうちその成果物がある repo とする。cross の成果物が無いことは、ゲート待ちを無効にする理由にしない（単一 repo・依存なしの CR では無いのが正しい）。

- 各工程は、`xddp-03-req/SKILL.md`「## Step -0.5: Step Entry」と同じ形で、`GATE_LABEL`・`DONE_UNITS`・`BEGUN_UNITS`・`SAVED_NOTES`・`OUTPUTS_CHANGED`・`STALE_REVIEWS` も受け取り、`resume-units.md` を読む。
- `resume`・`resume_gate` でも、工程7・9 の始めの確認（未決・ブランチ・CRS の変更の派生・回帰の範囲）は今と同じに行う。

**続きからの案内に出すコマンド**

| ファイル・箇所 | 変更前（実装済み） | 変更後 |
|---|---|---|
| `xddp-revise/SKILL.md` の `{工程のコマンド}` | `2` なら `/xddp-02-analysis {CR}`、`3` なら `/xddp-03-req {CR}` | 加えて、`4a` なら `/xddp-04-specout {CR}`、`5` なら `/xddp-05-arch {CR}`、`6a` なら `/xddp-06-design {CR}`、`9` なら `/xddp-09-test {CR}` |
| `xddp-status/SKILL.md`「続きから再開できる工程」 | （工程2 は `/xddp-02-analysis {CR番号}`、工程3 は `/xddp-03-req {CR番号}`） | 加えて、工程4a・5・6a・9 は上と同じ、工程7 は `/xddp-07-code {CR番号}` |

**引数を付けた再実行**

| 引数 | Step Entry | 再開の記録 |
|---|---|---|
| `/xddp-04-specout` の起点の指定 | 呼ぶ（`ASK_RESUME: false`） | 残す。Step 0.5 を行って起点を足し、Step A から通す（3.4.1） |
| `/xddp-05-arch --detail` | 呼ばない（前のプランのまま） | 触らない |
| `/xddp-05-arch --from-step-c` | 呼ばない（前のプランのまま） | 残す。完了したときに消える |
| `/xddp-06-design regression` | 呼ばない（前のプランのまま） | 残す。工程6a が `🔄 進行中`・`👀 レビュー待ち` の間に実行したとき、記録があれば、書き換えた CHD とレビューファイルを `refresh` し（この入口が自分で AI レビューを行うため）、対象の repo の注記を記録し直す（3.4.3 の「注記の置き場所」。直して解消した古い警告が、続きからのゲートに出ないように）。AI レビューはこの入口が済ませているので、決まり17 の `review:` の取り消しは行わない。CHD を書き換えたときのゲートの扱いは 3.4.3 の「`regression` とゲート」 |

### 3.3. `procedures/resume-units.md`

番号は、実装済みの `resume-units.md` の「決まり」のもの。以下で「決まり N」と書くのは、この番号を指す。

**今ある決まりの変更**

| 決まり | 変更前（実装済み） | 変更後 |
|---|---|---|
| 「単位の名前」の表 | 工程2・3 の単位 | 工程4〜7・9 の単位は各工程のスキルに書く、と1行足す |
| 2（ゲートより前） | ゲートより前の単位を終わったものとして扱う | 同じ。加えて、毎回行うとした手順のうち SPO の仕上げ（3.4.1 の `spo:{repo}`）も通さない。工程9 の始めの確認（派生・回帰の範囲）は行う |
| 3（作り直しの始め） | 工程のスキルが示す名前を `drop` する（その単位自身と、それより後の単位） | 工程2・3 は変更前のまま。工程4〜7・9 は、3.4 の「取り消す範囲」の表に書いた単位だけを `drop` する。**同じ種類のほかの repo・バッチの単位は、表に書いてあるときのほかは取り消さない。** 退避は、3.1 の「退避するもの」の表のとおりに移すか写す |
| 5（退避しない単位） | 2回目以降のレビュー、`#f{n}`、`gate:`、`final:`、`rulebook` では何も退避しない | 同じ。工程のスキルが「始めるときに写す」と書く単位（`crs-update` 等）だけは、`backup --copy` で写す |
| 6（`begin`） | 修正（`#f{n}`）は、始めに `begin` する | 加えて、3.4 の単位の表に「`begin` を付ける」とある単位 |
| 7（`done`） | 成功したらすぐ `done` | 同じ。並列に呼んだときは、戻ったものから1件ずつ行う |
| 8（`refresh`） | 工程自身が後から成果物を書き換えたとき | 加えて、工程4 Step A2 手順1 の §8 のリンク、「## Propagate CRS Changes」が書き換えた cross DSN・CHD・TSP とそのレビューファイル、`/xddp-06-design regression` |
| 11（`drop` の後の値） | 4つの値を出力で置き換え、`STALE_REVIEWS` を空にする。失敗したときはすべて空とする | 4つの値の置き換えと、失敗したときは同じ。`STALE_REVIEWS` は、出力の値と `step-entry.md` 手順6 の条件で求め直す（取り消した単位は `done` でないので入らず、ほかの repo の人の直しは残る）。続きから始める途中で `ENTRY_ACTION` を `resume_gate` から `resume` に変えたときも求め直す |

**足す決まり**（変更前: なし）

- 13. **人に尋ねた答えは、受け取ったらすぐ `begin --notes-stdin` で残す。** 再開したとき、値があれば尋ね直さない。
- 14. repo 別の進捗表が既にあれば足さず、行の値だけを合わせる。
- 15. 記録の無いゲート待ちから、ゲートより前へ戻るとき（3.4.1 の「残った作業」、3.4.2 の `reflect:`、出力が消えた単位）は、`drop` の前に、成果物を作る単位のうち出力がある物を今の内容で `done` にする。レビューの単位は記録しない（1回目からレビューする）。人が直した成果物を作り直さず、直しを AI レビューに通すため。
- 16. **複数の成果物を書き換えうる単位**（3.4 の単位の表で `begin` を付けるもののうち、出力がその単位のためだけのファイルでないもの。`hypotheses`・`step-c`・`coverage`・`cochange:`・`regression:`・`refresh:`・`req-coverage`）は、`begin` では書き換えうるファイルをすべて渡し、`done` では `changed_since_begin` に出たファイルだけを `--outputs` に渡す。書き換えなかったファイルの記録を今の値にすると、そこにある人の直しが `OUTPUTS_CHANGED` から消え、AI レビューに通らなくなるため。
- 17. 16 の単位のうち、AI レビューより前に行うもの（`coverage`・`cochange:`・`regression:`・`req-coverage`）が、レビューの終わった成果物を書き換えたら、`done` の後にその成果物の `review:` を `drop` する（もう一度レビューする）。
- 18. 毎回行う単位（`spo:{repo}`）は、書き換わらなかった場合で、その repo の出力のどれかが `OUTPUTS_CHANGED` にあるときは、`done` で記録し直さない（人の直しとして、AI レビューが終わるまで残す）。

**理由:** 実装済みの決まりは、成果物が1つの工程2・3 を前提にしている。工程4〜7・9 は同じ種類の単位が repo・バッチごとに並ぶので、「後の単位をすべて取り消す」と終わった repo まで作り直しになる。また、`STALE_REVIEWS` を空にしたり、触っていないファイルまで記録し直したりすると、ある repo のやり直しで別の repo の人の直しがレビューされなくなる。

### 3.4. 工程ごとの単位

- 「入力」は、成果物を作る単位だけに記録する（決まり7。レビュー等で記録すると、最後の記録が入れ替わり、変化が示されなくなる）。
- 「残す値」は `begin`・`done` の `--notes-stdin` で残す。
- レビューの単位（`review:…`）・ゲート（`gate:…`）・最終レビュー（`final:…`）の名前は、`resume-units.md` の「単位の名前」の表のとおり。1つの工程に2つのゲートがあっても、同じファイルを2度レビューしても区別できる。
- 各工程の「手順ごとの変更」の表に書いていない手順は変えない。表の「変更前」が「毎回行う」の手順は、`start` のときは今と同じに行う。
- 単位を飛ばすときは、その手順の「## Progress Update」と進捗表の更新も行わない（決まり1）。
- どの工程も、「Mark In-Progress」の手順は `xddp-03-req/SKILL.md`「## Step 0: Mark In-Progress」と同じに変える（`resume_gate` では行わない。`resume` では詳細ステップを `再開（…の次から）` とする。Snapshot Phase Baseline は `start` のときだけ）。
- 「## Load Steering Context」「## Discover CHD Files」等の値を決めるだけの手順は、毎回行う。
- `last_round` は、レビューループを飛ばしたらレビューファイルの「レビュー回数」を読む（工程2・3 と同じ）。
- **派生の報告:** 工程4・7・9 では、「## Propagate CRS Changes」を単位の外で毎回行う。返った `PROPAGATION_NOTE` が空でなければ、単位 `propagation`（入力・出力なし。飛ばす判定には使わない）を `done` にして残す。既に残した値があれば、同じ文を除いて後ろに足す。止まる前の派生で出た ⚠️（反映できなかった変化等）が、完了の報告から落ちないようにするため。工程5・6 では、派生は `step-c`・`crs-feedback` の中で行うので、その単位の値に残す。派生が終わるたびに `begin` で残し、途中で止まってやり直すときは、前の値に足す。
- **完了の報告に使う残した値**（工程4 の `crs-update`、工程5 の `step-c`、工程6 の `crs-feedback` と候補・回帰の注記、工程4・7・9 の `propagation`）は、記録を消す更新（4a・5・6a・7・9 を `✅` にする更新）の直前に `status` の `notes` から読んでおく。報告はその更新の後に行うので、報告のときに読むと空になる。
- **記録に値が無いとき**（記録に失敗した、記録の無い CR の `--from-step-c` 等）は、ゲートの注記・完了の報告とも、この実行の中で得た値を使う。
- **ゲートに渡す `RESUME`** は、`ENTRY_ACTION` が `resume_gate` で、**`GATE_LABEL` がそのゲートの `STEP_LABEL` と同じとき**だけ true とする。工程6 の2つのゲートも同じ。渡さないと、待っている間の人の直しを含めてスナップショットを取り直し、最終レビューが抜ける。

**理由:** 単位は、LLM を呼ぶ・人に尋ねるなど、やり直すと時間か人の手間がかかるところで区切る。スクリプトだけの手順は毎回行う。

#### 3.4.1. 工程4

**単位**（この順に進む。下調べ〜波紋調査は今の再開のまま）

| 単位 | 入力 | 出力 | 残す値 |
|---|---|---|---|
| `scope` | — | — | 対象の repo、`ENTRY_POINTS_BY_REPO` |
| `spo:{repo}` | — | SPO・`modules/` の `.md`・funcmap | — |
| `cross-spo` | 各 repo の SPO | cross SPO（作らないときは無し） | `HAS_CROSS`、前回の cross SPO を外すかの答え |
| `review:…`（repo ごと、cross） | — | SPO・`modules/` の `.md`・funcmap（cross は cross SPO）とレビューファイル | — |
| `gate:Step A3` | — | `GATE_OUTPUTS`: 全 repo の SPO・`modules/`・funcmap・cross SPO・レビューファイル（ある物だけ） | 3.6 |
| `hypotheses`（`begin` を付ける） | — | 仕上げ直す repo の SPO・`modules/`・funcmap | 反映するかの答え、`FINISHED_REPOS`、反映せずに進んだ repo と、答えたときの `finish-needed` の `adopted_runs`・`docs_sha256` |
| `final:…` | — | SPO（cross は cross SPO）とレビューファイル | — |
| `crs-update`（`begin` を付ける） | — | CRS | spec-writer の報告の「削除した・追加した・書き換えた要素」 |

**取り消す範囲**

| きっかけ | `--unit` | `--unit-prefix` | 退避するレビューファイル |
|---|---|---|---|
| Step A-Document で `spo:{repo}` が書き換わった | `cross-spo`・`hypotheses`・`crs-update` | `review:{その repo のレビュー}`・`review:{cross のレビュー}`・`gate:`・`final:` | その repo と cross |
| 伝播の後の仕上げで `spo:{repo}` が書き換わった | `hypotheses`・`crs-update` | `review:{その repo のレビュー}`・`gate:`・`final:` | その repo |
| `cross-spo` を作り直す | `cross-spo`・`hypotheses`・`crs-update` | `review:{cross のレビュー}`・`gate:`・`final:` | cross |
| 「残った作業」で `1` を選んだ | `hypotheses`・`crs-update` | `gate:`・`final:` | — |

「書き換わった」は、戻り値 `REWRITTEN_SECTIONS` に LLM が書く欄（§2〜§4 等）が入っていること。スクリプトの欄だけの書き直しでは取り消さない。伝播の後に `cross-spo` を取り消さないのは、今も作り直さないため。

**手順ごとの変更**（`skills/xddp-04-specout/SKILL.md`）

| 箇所 | 変更前 | 変更後 |
|---|---|---|
| 「## Step -0.5: Step Entry」 | 入口の確かめだけに使う（`TARGET_FILES` を渡さず、`ENTRY_ACTION` は `start` か `stop`） | 入力（3.2 の表）を足し、返り値を `xddp-03-req/SKILL.md` と同じにして、`resume-units.md` を読む行を足す |
| 「## Step 0」 | `HAS_CROSS` 等を決める | 同じ。続きからのとき、`cross-spo` に残した `HAS_CROSS` があればそれで置き換える |
| 「## Step 0.5」の確認と起点の問い | 毎回尋ねる | 単位 `scope`。続きからのときは尋ねず、残した値を使う。起点を指定した再実行だけは行い（対象の repo は残した値を確認に出す）、指定された起点を残した値に repo ごとに足し（重複は除く）、`scope` を記録し直す |
| 「## Step 0.55」 | 判定エンジンを確認できたら `work/ripple-unavailable.json` を消す | 続きからで Step A を通さないときは消さない。「残った作業」で `1` と決まったら、そのときに消す（下）。ほかは毎回行う |
| 「## Step 0.55」と「## Step 0.6」の間 | なし | 「残った作業」（下）を確かめる。通すと決まるまで「## Step 0.6」へ進まない |
| 「## Step 0.6」 | 毎回行う | 3.4 の Mark In-Progress の決まり |
| 「## Step A」〜「### 同じ呼び出し口の関数の調査」 | 毎回通す（中で再開する） | `resume_gate` のときと `gate:Step A3` が `done` のときは通さない。ほかは同じ |
| 「## Step A-Document」の `ok` | 進捗表を直す | 加えて `spo:{repo}` を `done` にし、書き換わったら上の表のとおり取り消す。書き換わらず、その repo の出力を人が直していれば記録し直さない（決まり18）。人の直しは、`STALE_REVIEWS` によりその repo の AI レビューに通る（`modules/`・funcmap だけの直しでも、その repo の SPO のレビューを行う）。`spo:{repo}` は `done` でも飛ばさない（入力が変わらなければエージェントを呼ばない）。Step A を通さないときは行わない |
| 「## Step A-cross」 | 毎回作り直す | 単位 `cross-spo`。`done` なら飛ばす。始めるときは今の cross SPO を写してから作る。前回の cross SPO を外すかの答えも残す |
| 「## Step A-cross-propagate」 | 毎回行う | 同じ（伝播の記録が済んだ組を除く）。Step A を通さないときは行わない |
| 「## Step A2」手順1（§8 のリンク） | 毎回行う | 書き換えたら SPO を `refresh` する。Step A を通さないときは行わない |
| 「## Step A2」のループ | `round = 1` から | `review-loop.md` の「再開の表」で始め方を決め、レビューの後に `#r{n}`、直す前に `#f{n}` の `begin`、直した後に `done`、抜けたらループ全体を `done` にする。修正役は SKILL 自身なので、`#f{n}` の途中からは、レビューファイルの `⬜ 未対応` の指摘を直す |
| 「## Step A2-cross」 | 「## Cross Artifact Review」 | `RESUMABLE: true` を足す |
| 「## Step A3」の `ARTIFACTS_TEXT` | 会話の中の `ENGINE_INCOMPLETE_REPOS` を使う | Step A を通さないときは、`run-list` で初回の調査が `in-progress` の repo とする。採用した調査も `run-list` の `adopted_runs` から取る |
| 「## Step A3」のゲート | 「## Human Review Gate」 | `RESUMABLE: true`、`RESUME`（3.4 の決まり）、`GATE_OUTPUTS` を足し、`CHANGED_FILES` も受け取る。`gate:Step A3` が `done` なら開かない |
| 「## Step A3」の影響仮説の仕上げ直し | 毎回尋ねる | 単位 `hypotheses`。答えと、repo ごとの結果を1件ごとに残す。続きからでは尋ね直さず、残りの repo だけを行い、⚠️ を二重に足さない。`done` なら飛ばす |
| 「## Step A3」の最終レビュー | `CHANGED` 等なら行う | `RESUMABLE: true`、``STEP_LABEL: `Step A3` ``、`RESUME_FILES`（SPO・`modules/`・funcmap）を足す。cross は `CHANGED_FILES` で決める（3.6） |
| 「## Step B」の spec-writer | 毎回呼ぶ | 単位 `crs-update`。始めるときに CRS を写す。`done` なら呼ばない。途中で止まったら CRS を戻さずもう一度呼び、`AUTHOR_NOTE` に「前回の反映が途中で止まった。既に入っている内容は重ねない」と足す |
| 「## Step B」の派生、「## Step C」「## Step C5」 | 毎回行う | 同じ（繰り返してよい）。Step C5 の `note-add` は、同じ文が備考にあれば足さない |
| 「## Step D」の完了 | 4a を `✅` → 4b を `✅` | 4b → 4a の順にする。`NEXT_COMMAND` は 4a に付ける。`STEP5_CROSS_ONLY` で工程5 を `⏭️` にする更新は、4a より前に行う |
| 「## Step E」 | spec-writer の報告を示す | `crs-update`・`propagation` に残した値から示す |

**残った作業**（`resume_gate` のときと、`gate:Step A3` が `done` のときだけ。起点を指定した再実行では尋ねず、下の `1` として進む）

Step 0.55 で判定エンジンを確かめた後、repo ごとに次を調べる。

- **A. 波紋調査の残り**（`run-list`・`status --brief`・伝播の記録を読む）。どれかに当たれば残りがある。
  - `work/no-ripple.json` が無く、初回の調査が `complete` でない（`ripple-unavailable.json` がある、途中、取り除かれた）
  - 初回の調査が `complete` で `truncated_wave_limit_count` > 0、かつ `EFFECTIVE_MAX_WAVE_DEPTH` が `max_wave_depth` より大きい
  - 「### 同じ呼び出し口の関数の調査」の対象の repo で、`callslot-seeds.json` の `pending` が true、または調査 `callslot` が `in-progress`・`not-started`、または `complete` で採用も取り消しもされていない
  - `HAS_CROSS` と `SPECOUT_CROSS_PROPAGATE` が true で、伝播の記録に `running` の組がある。または、`cross-propagation-targets.json` の組のうち、冪等性ガードと連鎖ガードを通り（記録の無い組と `deferred` の組）、消費 repo の初回の調査が `complete` のものがある
- **B. SPO への未反映**: `specout_bfs.py finish-needed --repo-dir {CR_PATH}/04_specout/{repo}` の `needed` が true。ただし、`reason_code` が `not-ok` で、`hypotheses` に「反映せずに進んだ」と残し、今の `adopted_runs`・`docs_sha256` がそのとき残した値と同じ repo は除く（人が決め終えている）。違えば、その後に調査の採用や資料の追加があったので除かない（`finish-needed` は `not-ok` を先に返すため、`reason_code` だけでは分からない）。`docs_sha256` は `finish-needed` の出力に足す（変更前の出力は `needed`・`reason`・`reason_code`・`adopted_runs`。値は今の台帳・依頼調査の記録から求めたもの）。

A のうち、今の判定エンジンで進められない repo（`RIPPLE_UNAVAILABLE` = true、または調査の `slice_engine` が `slice` で `PROBE_ENGINE` が `unavailable`）は除く。どちらかが残れば、まとめて1回だけ尋ねる。
> SPO に入っていない作業が残っています。
> - 波紋調査が残っている: {repo と理由…}
> - 採用した調査・足した資料が SPO に入っていない: {repo と `finish-needed` の `reason`…}
>
> 1. 行う（SPO を仕上げ直し、もう一度人のレビューを行う。CRS の更新が済んでいれば、それもやり直す）
> 2. 行わずに続ける（影響範囲は今の SPO のまま。工程4a の完了後に `/xddp-investigate {CR}` で足せますが、CRS には自動では入りません）
> {下の条件に当たる repo があるときだけ} ⚠️ 「1」では {repo…} の下調べからやり直しになり、人が SPO・モジュール資料に加えた直しは消えます。

- ⚠️ を出す条件: A に当たり、初回の調査の行が無いか `not-started` で、`work/prelim-index.md` が無いか CRS より新しくない repo（「Step A-Prelim」の再利用の判定と同じ）。
- `1`: 上の表のとおり取り消し、`ENTRY_ACTION` を `resume` として Step A から通す（取り消しの前に決まり15、後に決まり11 を行う）。`RIPPLE_UNAVAILABLE` が false なら、Step A の前に、A に当たった repo の `work/ripple-unavailable.json` を消す（残すと、Step A の状態の表が初回の波紋調査を飛ばして仕上げへ進む）。
- `2`: `history-add` で repo と理由を1行残し、Step A3（`gate:Step A3` が `done` なら `hypotheses`）へ進む。`ripple-unavailable.json` は残す。消すと、ゲートの一覧と完了の報告から「未実施」が消え、影響範囲が下調べだけだと人が気づけない。
- `finish-needed` が比べない変更（`check.json` を消した再検査、SPO の見出しの復元。`procedures/specout-finish.md` の手順4.9・5 の案内）は、Step Entry の「作り直す」で仕上げから通す（3.2 の `REDO_TEXT`）。

**Step A〜A3 を通さない理由:** SPO の仕上げの入力の指紋には CRS と影響仮説が入る（`specout_bfs.py` の `_inputs_fingerprint`）。`crs-update` が CRS を書き換えた後や、影響仮説を直して「反映しない」と答えた後に仕上げを通すと、人が確かめた SPO が書き直される。`finish-needed` は CRS と影響仮説を比べない（`cmd_finish_needed`）ので、B の確かめでこの書き直しは起きない。

**記録の無いゲート待ち**（`scope`・`cross-spo` の値が無い）: 対象の repo は工程4a の進捗表の行（表が無ければ SPO がある repo）、`HAS_CROSS` は cross SPO があるか、`ENTRY_POINTS_BY_REPO` は空とする（前の起点は `work/doc-entry-points.json` に累積している）。

- 状態が ✅ のときは手順4 を尋ねず、`init` して `start`（環境を直した後の再実行など、完了後の再実行を工程自身が案内しているため）。
- 「作り直す」の及ぶ範囲は、SPO の仕上げ以降とする。下調べ・波紋調査のやり直しには今の手順（`run-remove`・`/xddp-investigate`）がある。

#### 3.4.2. 工程5

**単位**（この順に進む）

| 単位 | 入力 | 出力 | 残す値 |
|---|---|---|---|
| `cross-dsn` | cross SPO・CRS | cross DSN | — |
| `dsn:{repo}` | CRS・SPO・funcmap・cross DSN・渡した `ripple-digest.md` | 索引・案・比較 | `REPO_WARNINGS_MAP[repo]`、渡した要約の一覧（要約ごとの `digest` の値を付ける） |
| `ripple-request:{repo}` | — | — | 申告ごとの答え・調査の名前・`DONE`・`FAILED` |
| `reflect:{repo}`（`begin` を付ける） | 反映した `ripple-digest.md` | 索引・案・比較 | 反映した要約の一覧、反映しないと答えた要約の一覧（どちらも要約ごとの `digest` の値を付ける） |
| `review:…`（repo ごと、cross） | — | 索引・案・比較（cross は cross DSN）とレビューファイル | — |
| `gate:Step B2` | — | `GATE_OUTPUTS`: 全 repo の索引・案・比較、cross DSN、レビューファイル | 3.6 |
| `final:…` | — | `review:…` と同じ | — |
| `step-c`（`begin` を付ける） | — | CRS、各 repo の SPO・`modules/`・funcmap | `ADOPTION_CHANGES`・`REWRITTEN_SECTIONS`・`SPO_BACKUP`、spec-writer の報告、`PROPAGATION_NOTE_BEFORE`・`PROPAGATION_NOTE` |

`step-c` の出力に SPO を入れるのは、Step C が仕上げ直すため。`dsn:{repo}` の入力でもあるので、入れないと「元の資料が変わっています」と誤って出る。

**取り消す範囲**

| 始める単位 | `--unit` | `--unit-prefix` | 退避するレビューファイル |
|---|---|---|---|
| `cross-dsn` | `cross-dsn`・`step-c` | `dsn:`・`ripple-request:`・`reflect:`・`review:`・`gate:`・`final:` | すべて |
| `dsn:{repo}` | `dsn:{repo}`・`ripple-request:{repo}`・`reflect:{repo}`・`step-c` | `review:{その repo のレビュー}`・`review:{cross のレビュー}`・`gate:`・`final:` | その repo と cross |
| `reflect:{repo}` | `reflect:{repo}`・`step-c` | 同上 | 同上 |

`cross-dsn` で全 repo を取り消すのは、repo の DSN が cross DSN のインタフェースに従って作られるため。

**手順ごとの変更**（`skills/xddp-05-arch/SKILL.md`）

| 箇所 | 変更前 | 変更後 |
|---|---|---|
| 「## Step -2: Step Entry」 | 入口の確かめだけに使う（`TARGET_FILES` を渡さず、`ENTRY_ACTION` は `start` か `stop`） | 入力（3.2 の表）を足し、返り値を `xddp-03-req/SKILL.md` と同じにして、`resume-units.md` を読む行を足す。`STEP_CROSS_ONLY` で `HAS_CROSS` が false なら行わない条件は残す |
| 「## Step -1」1. の a・b（`STEP_CROSS_ONLY`） | 毎回行う | 単位 `cross-dsn` → cross のレビュー。`done` なら飛ばす |
| 同 c〜h | 毎回行う | c は単位 `step-c`。続きからでも必ずここを通り、「## Step E」へは進まない（最後の状態が `⏭️ スキップ（cross DSN のみ生成）` でないと、`/xddp-set-profile` が工程5 を `⬜` に戻す判定が効かなくなるため） |
| 「## Step 0」「## Step A0」 | 毎回行う | 同じ |
| 「## Step 0.5」 | 毎回行う | 3.4 の Mark In-Progress の決まり |
| 「## Step A-cross」 | 毎回作る | 単位 `cross-dsn`。`done` なら `crs_rewritten_refs.py record` も行わずに飛ばす |
| 「## Step A」 | 全 repo を作る | 単位 `dsn:{repo}`。`done` の repo は、`record`・申告ファイルの削除・エージェントの呼び出しを飛ばす。`RIPPLE_DIGESTS[repo]` は毎回 Glob で求める。`REPO_WARNINGS_MAP[repo]` は残した値を使う |
| 「## Step A-ripple」手順2 | 全 repo の申告をまとめて尋ねる | 答えの無い repo の申告だけをまとめて尋ね、答えを `ripple-request:{repo}` の `begin` で残す |
| 同 手順3・4 | 調査を行う | `ripple-request:{repo}` が `done` でない repo だけ行う（同じ名前・同じシンボルの調査を再利用する今の決まりで続く）。終わったら `DONE`・`FAILED` を残す |
| 同 手順5 | `DONE` の repo を反映モードで呼ぶ | 単位 `reflect:{repo}` |
| 同 手順6 | ⚠️ を足す | `ripple-request:{repo}` を `done` にする直前に行う。同じ文が備考にあれば足さない |
| 「## Step A-ripple」の後 | なし | 続きからのとき、「人が足した調査」（下）を確かめる |
| 「## Step B」 | 「## Review Loop」 | `RESUMABLE: true` と `RESUME_FILES`（索引・案・比較）を足す |
| 「## Step B-cross」 | 「## Cross Artifact Review」 | `RESUMABLE: true` を足す |
| 「## Step B2」 | ゲートと最終レビュー | 3.4.1 の「## Step A3」と同じ（`STEP_LABEL` は `Step B2`、最終レビューの `RESUME_FILES` は索引・案・比較） |
| 「## Step C」 | 毎回行う | 単位 `step-c`。始めるときに CRS を写す。続く2回目の派生まで終えてから `done` にする。途中で止まったら先頭からもう一度行う（採用・仕上げは繰り返してよく、CRS へは未反映の項目だけを拾う）。`--from-step-c` で入ったときも、記録があれば同じに行う（Step Entry を呼ばないので、`xddp_resume.py status` の `done`・`begun`・`notes` を `DONE_UNITS`・`BEGUN_UNITS`・`SAVED_NOTES` とし、`resume-units.md` を読む） |
| 「## Step D」 | CRS を更新したときだけ | `step-c` に残した報告で決める。値が無ければ行う |
| 「## Step E」「## Step F」 | 完了と報告 | 同じ（報告は `step-c` に残した値から） |

**人が足した調査**（1.4 の D5。続きからのとき、「## Step A-ripple」の後で repo ごとに確かめる。`resume_gate` で Step A-ripple を通さないときも行う。`STEP_CROSS_ONLY` の経路では行わない）

Step A-ripple より後に行うのは、許可した申告の調査が先に `reflect:{repo}` で反映され、一覧に入るようにするため（先に行うと、許可済みの調査をもう一度尋ねることになる）。

`RIPPLE_DIGESTS[repo]` の Glob で見つかる調査のうち、`run-list` で `complete` で、`dsn:{repo}`・`reflect:{repo}` に残した一覧に無いか、`ripple-digest.md` の今の `digest`（3.1）が一覧の最後の値と違うものを「新しい要約」とする（見送った・失敗した申告を後から人が調べたものを含む）。あれば、まとめて1回だけ尋ねる。
> 方式検討の後に調べた波紋調査があります: {repo・調査の名前・要約のパス…}
> 1. DSN に反映する（影響範囲と評価を直し、AI レビューと人のレビューをもう一度行う。CRS への反映が済んでいれば、それもやり直す）
> 2. 反映しない

- `1`: 上の表のとおり取り消し、`ENTRY_ACTION` を `resume` として `reflect:{repo}` を行う（取り消しの前に決まり15、後に決まり11 を行う）。
- `reflect:{repo}` をもう一度行うとき・記録し直すときは、前に残した2つの一覧（反映した・反映しない）を引き継いで足す。
- `2`: 反映しないと答えた要約の一覧を `reflect:{repo}` に残し、同じ要約については尋ねない（要約が変われば尋ねる）。`done` には `--outputs` を渡さない（DSN を書き換えていないため。渡すと、レビューの後に人が直した案が `OUTPUTS_CHANGED` から消える）。
- 残した一覧の無い CR（記録の無いゲート待ち）では、`DSN-{CR}.md` より新しい `ripple-digest.md` を「新しい要約」とする。最初に `reflect:{repo}` を記録するとき、尋ねなかった要約（DSN より古いもの）も「反映した」一覧に入れる（次の再開で尋ねないように）。

**`agents/xddp-architect-agent.md`「## RIPPLE_REFLECT モード」**
- `RIPPLE_RESULTS` の説明
  **変更前:** `「案{X}: {要約のパス}」の一覧。`
  **変更後:** `「案{X}: {要約のパス}」か「案なし: {要約のパス}」の一覧。「案なし」は、人が足した、特定の案に結び付かない調査。`
- 手順2 の後に足す（変更前: なし）:
  `2.5.「案なし」の要約は、シードのシンボルを変える案を approach-*.md から探し、当たる案すべてに 2. を行う。どの案が変えるかを確かめられなければ、「どの案に関わるかを確認できず: 波紋調査 {名前}（{要約のパス}）」を懸念事項に書く（関係なしと断定しない）。`

**案内文**

| ファイル・箇所 | 変更前 | 変更後 |
|---|---|---|
| `procedures/ripple-redo.md` の表の `arch-*`・`new-seeds` | `/xddp-05-arch {CR}` を再実行する（方式検討エージェントが申告し直す。… | `/xddp-05-arch {CR}` を再実行し、尋ねられたら「作り直す」を選ぶ（方式検討エージェントが申告し直す。… |
| 同じ行の `same-seeds` | 工程5 は最初から流れ直し、工程5 の進捗も進行中に戻り、DSN の作り直し・人のレビュー・CRS への反映まで行います | 工程5 が途中なら「続きから」で Step C まで進みます。完了していれば工程5 の進捗は進行中に戻り、DSN の作り直し・人のレビュー・CRS への反映まで行います |
| 同じ行の `new-seeds` の補足 | （採用しない。次に工程5 を再実行したときに方式検討エージェントが読む） | （採用しない。次に工程5 を再実行したときに、「作り直す」なら方式検討エージェントが読み、「続きから」なら DSN に反映するかを尋ねる） |
| `xddp-05-arch/SKILL.md`「## Step A-ripple」手順6 | 完了後に `/xddp-05-arch {CR}` を再実行すると、Step A で方式検討エージェントがその要約を読む | 完了後に `/xddp-05-arch {CR}` を再実行すると、「続きから」なら DSN に反映するかを尋ね、「作り直す」なら Step A で方式検討エージェントがその要約を読む |
| `xddp-investigate/SKILL.md` の SPO の仕上げの後（「CRS の扱い」の、工程5 が `🔄 進行中` の行） | `/xddp-05-arch {CR}` の再実行か `/xddp-revise {CR} arch` で SPO の変更を DSN に反映してください | `/xddp-05-arch {CR}` を再実行して「作り直す」を選ぶか、`/xddp-revise {CR} arch` で、SPO の変更を DSN に反映してください（「続きから」では、作り終えた DSN には反映されません） |
| `xddp-investigate/SKILL.md` の `ripple` 手順6（`arch-` の調査） | `/xddp-05-arch {CR}` を再実行すると、Step A で方式検討エージェントがこの要約を読みます | `/xddp-05-arch {CR}` を再実行すると、「続きから」なら DSN に反映するかを尋ね、「作り直す」なら方式検討エージェントがこの要約を読みます |

**記録の無いゲート待ち:** `REPO_WARNINGS_MAP` は、「## Step A」の SP-ID 照合（スクリプト）だけを行って求める。

#### 3.4.3. 工程6

**単位**（この順に進む）

| 単位 | 入力 | 出力 | 残す値 |
|---|---|---|---|
| `cross-chd` | cross DSN | cross CHD | — |
| `batch-plan` | — | — | `BATCH_PLAN` |
| `chd:{repo}/{ファイル}` | CRS・SPO・DSN・cross CHD | バッチファイル | — |
| `coverage`（`begin` を付ける） | — | 全バッチファイル | `UNRESOLVED_MISSING`・`MISSING_SP_NOTE` |
| `cochange:{repo}`（`begin` を付ける） | — | その repo のバッチファイル | `COCHANGE_NOTES[repo]` |
| `regression:{repo}`（`begin` を付ける） | — | その repo のバッチファイル | `REGRESSION_NOTES[repo]` |
| `review:…`（ファイルごと） | — | バッチファイルとレビューファイル | — |
| `refresh:Step B`（`begin` を付ける） | — | 全バッチファイルとレビューファイル | `REFRESHED_COCHANGE_REPOS`・`REFRESHED_REPOS`・`COCHANGE_CHANGED_FILES`・`A3_CHANGED_FILES`（注記は下の「注記の置き場所」） |
| `review:…`（cross） | — | cross CHD とレビューファイル | — |
| `gate:Step B2` | — | `GATE_OUTPUTS`: 全 repo の索引・バッチファイル、cross CHD、レビューファイル | 3.6 |
| `refresh:Step B2`（`begin` を付ける） | — | 全バッチファイル | `refresh:Step B` と同じ |
| `final:Step B2:…` | — | バッチファイル（cross は cross CHD）とレビューファイル | — |
| `gate:Step B2（一緒に直す候補・回帰の範囲）` と、その `final:…` | — | 書き換えたバッチファイルとレビューファイル | 3.6 |
| `crs-feedback`（`begin` を付ける） | — | CRS | spec-writer の報告、`PROPAGATION_NOTE_BEFORE`・`PROPAGATION_NOTE` |
| `tm`（`begin` を付ける） | — | TM・CRS | — |

- 索引は、エージェントと後の手順が書き足すので、単位の出力に入れない（ゲートでだけ記録する）。
- **注記の置き場所:** 候補・回帰の注記は `cochange:{repo}`・`regression:{repo}` だけに残す。`refresh:Step B`・`refresh:Step B2` と `/xddp-06-design regression` が算出し直した repo は、この2つの単位を新しい注記で `done` に記録し直す（`--outputs` は渡さない。書き換えたファイルの記録は、それぞれの単位か `refresh` が持つ）。ゲートの注記は、出す直前に `status` の `notes` から作る。完了の報告の注記は、「## Step E」で 6a を `✅` にする直前に読む（3.4 の決まり）。
- `coverage`・`cochange:`・`regression:` は、書き換えたファイル（ほかの repo のものを含む）だけを出力に記録し、レビューが終わっていたファイルはもう一度レビューする（決まり16・17）。

**取り消す範囲**

| 始める単位 | `--unit` | `--unit-prefix` | 退避するレビューファイル |
|---|---|---|---|
| `cross-chd` | `cross-chd`・`coverage`・`crs-feedback`・`tm` | `chd:`・`cochange:`・`regression:`・`review:`・`refresh:`・`gate:`・`final:` | すべて |
| `chd:{repo}/{ファイル}` | その単位・`coverage`・`cochange:{repo}`・`regression:{repo}`・`crs-feedback`・`tm` | `review:{そのファイルのレビュー}`・`review:{cross のレビュー}`・`refresh:`・`gate:`・`final:` | そのファイルと cross |

`batch-plan` は取り消さない（作り直すと、同じ SP の設計が2か所にできる。下の「SP の分け方」）。

**手順ごとの変更**（`skills/xddp-06-design/SKILL.md`）

| 箇所 | 変更前 | 変更後 |
|---|---|---|
| 「## Regression Rerun Entry」手順2 の受け付ける状態 | 工程6a が `✅ 完了` または `🔄 進行中` | `✅ 完了`・`🔄 進行中`・`👀 レビュー待ち` のどれか |
| 同 `REGRESSION_RERUN` | `✅ 完了` なら `true`、`🔄 進行中` なら `false` | `✅ 完了` なら `true`、`🔄 進行中`・`👀 レビュー待ち` なら `false` |
| 同 手順5（報告） | 結果と案内を示す | 加えて、`👀 レビュー待ち` なら「工程6 は人のレビュー待ちのままです。書き換えた CHD を確かめてから、開いているゲートで『レビュー完了』と入力してください。開いていなければ `/xddp-06-design {CR}` を再実行し、『続きから始める』を選んでください」と示す |
| 「## Regression Rerun Entry」手順4 の後 | なし | 再開の記録があれば、3.2 の表のとおり `refresh` と注記の記録し直しを行う |
| 「## Step -1: Step Entry」 | 入口の確かめだけに使う（`TARGET_FILES` を渡さず、`ENTRY_ACTION` は `start` か `stop`） | 入力（3.2 の表）を足し、返り値を `xddp-03-req/SKILL.md` と同じにして、`resume-units.md` を読む行を足す。前にある「工程5 が対象外のときの記録」は残す |
| 「## Step 0」「## Step A0」「## Step A-scale」 | 毎回行う | 同じ（`SCALE_WARNING` は毎回数える） |
| 「## Step 0.5」 | 毎回行う | 3.4 の Mark In-Progress の決まり。`DESIGN_CALL_SHARED` は毎回決める |
| 「## Step A-cross」 | 毎回作る | 単位 `cross-chd`。`done` なら `record` も飛ばす |
| 「## Step A」の 1.（`BATCH_PLAN`） | CRS から作る | 単位 `batch-plan`。続きからのときは残した値を使い、CRS との違いだけを直す（下） |
| 同 2.（索引の骨格） | 毎回書き直す | 索引が無いか、`start` のときだけ書く |
| 同 3. の `record` | 全 SP を記録する | これから作るバッチの SP だけを `--sp-ids` で記録する。作り終えたバッチの SP が書き換わっていれば、「## Propagate CRS Changes」が工程6b・7・9 で見つける |
| 同 3. のエージェント | 全バッチを作る | 単位 `chd:{repo}/{ファイル}`。始める前に書きかけのファイルを退避する |
| 「## Step A2」 | 毎回行う | 単位 `coverage`。`done` なら飛ばす |
| 「## Step A2.5」「## Step A3」 | 対象は全 repo | 対象は `cochange:{repo}`・`regression:{repo}` が `done` でない repo（どちらの手順も対象の repo を入力に取る）。ほかの repo の注記は残した値を使う |
| 「## Step B」のループ | 「## Review Loop」 | `RESUMABLE: true` を足す。UR の抜粋（`crs_ur_scope.py`）と `OVERSIZED_FILES` は、ループを飛ばしても毎回求める |
| 「## Step B」の後の作り直し | 毎回行う | 単位 `refresh:Step B`（下）。Step A3-review の最終レビューまで終えてから `done` |
| 「## Step B-cross」 | 「## Cross Artifact Review」 | `RESUMABLE: true` を足す |
| 「## Step B2」の1つ目のゲート | 「## Human Review Gate」 | 3.4.1 の「## Step A3」と同じ（`STEP_LABEL` は `Step B2`）。`GATE_LABEL` が2つ目のゲートなら、1つ目のゲート・作り直し・最終レビューを飛ばす |
| 同 `CHANGED` の後の作り直し | 毎回行う | 単位 `refresh:Step B2` |
| 同 最終レビュー | `CHANGED` なら行う | `RESUMABLE: true`、``STEP_LABEL: `Step B2` `` を足す。cross は `CHANGED_FILES` で決める（3.6） |
| 同 2つ目のゲート | 書き換えたファイルがあれば開く | `refresh:Step B2` に残した一覧が空でなければ開く。**`GATE_LABEL` が2つ目のゲートなら、一覧が無くても必ず開く**。`RESUMABLE: true`、`RESUME`（3.4 の決まり。`GATE_LABEL` が2つ目のゲートのときだけ true）、書き換えたファイルとレビューファイルの `GATE_OUTPUTS` を渡す |
| 「## Step C」 | 毎回行う | 単位 `crs-feedback`。始めるときに CRS を写す。2回目の派生まで終えてから `done`（派生が spec-writer の報告〔`ADDITION_HINTS`・`SP_ORIGINS`〕を使うため）。途中で止まったら先頭からもう一度行う（未反映の項目だけを拾う）。止まる前の報告は使えないので、派生は足した SP の担当の repo を人に尋ねることがある（根拠が無いときの今の動き） |
| 「## Step C'」 | 毎回作る | 単位 `tm`。`done` でなければ先頭から作る。CRS の変更履歴に同じ日の「TM生成に伴い…」の行があれば足さず、版数も上げない |
| 「## Step D」 | CRS を更新したときだけ | 続きからのときは必ず行う |
| 「## Step E」の完了 | 6a を `✅` → 6b を `✅` | 6b → 6a の順にする。`NEXT_COMMAND` は 6a に付ける。6a を `✅` にする直前に、報告に使う値を読む（3.4 の決まり） |

**SP の分け方**（続きからのとき。SP の増減で分け方とファイル名がずれ、同じ SP の設計が2か所にできるのを防ぐ。直した `BATCH_PLAN` は残し直す）
- 足した SP: その UR の最後のバッチが、どの repo でもまだ `done` でなく `DESIGN_MAX_SP_PER_FILE` 件未満なら、そこに足す。それ以外は、次の番号の新しいバッチ `CHD-{UR-ID}-{N}.md` にする（番号の決め方は `crs_added_refs.py` の `_next_batch_name` と同じ）。新しい UR は「## Step A」の 1. のとおりに分ける。
- 消した SP: まだ作っていないバッチから除き、空になったバッチは作らない（索引に行があれば消し、同じ UR の「バッチ」列の番号を付け直す）。作り終えたバッチに残る ID は、「## Propagate CRS Changes」に任せる。
- 索引: 行の追加は、エージェントを呼ぶ前に既存の `crs_added_refs.py index-add` で行う（同じ UR の「バッチ」列も付け直す）。続きからでバッチを1つでも作ったら、repo ごとに `crs_added_refs.py index-recount` で「SP数」の列を数え直す。

**候補・回帰の作り直し**（`refresh:Step B`・`refresh:Step B2`。Step A2.5-refresh と Step A3-refresh）
始めに、全バッチファイルを出力として `begin` する。途中で止まったときは作り直しをもう一度行い、書き換えたファイルの一覧に `changed_since_begin` を足す（作り直しは古い repo だけを対象にするので、止まる前に直したファイルが一覧から漏れるのを防ぐ）。

**記録の無いゲート待ち:** `BATCH_PLAN` は索引の表とバッチファイルから作る。`MISSING_SP_NOTE` は `chd_sp_coverage.py` の `missing` から作る。候補・回帰の注記は求め直さず、`INTRO_NOTE` に「ℹ️ 一緒に直す候補・回帰の注記は残っていません。`cochange-candidates.md`・`regression-candidates.md` を確かめてください」と書く。2つ目のゲートの一覧が無ければ、全バッチファイルと、ある候補ファイルを示す。

**`regression` とゲート**（1.4 の D6。工程の状態は、今と同じく変えない。書き換えた CHD は、この入口の AI レビューに通る。CHD を書き換え、再開の記録があるときの扱いは次のとおり）

| 実行したとき | 扱い |
|---|---|
| 1つ目のゲート待ち（`👀`） | 何も取り消さない。スナップショットは取り直さないので、ゲートを抜けるときに `CHANGED` = true になり、最終レビューがもう一度行われる（人が同じ間に直した分も漏れない） |
| 2つ目のゲート待ち（`👀`） | 書き換えた CHD を `refresh:Step B2` に残した一覧に足す（ゲートの一覧に出し、最終レビューの対象にする）。対象の repo も `REFRESHED_COCHANGE_REPOS`・`REFRESHED_REPOS` に足し（その repo の注記と候補ファイルをゲートに出すため）、残したほかの値は引き継いで記録し直す |
| ゲートを抜けた後（`🔄 進行中` で、`gate:` の記録がある） | `drop --unit "refresh:Step B" "refresh:Step B2" crs-feedback tm --unit-prefix gate: final:` を行い、続きからのときに、候補・回帰の古い repo の作り直し（`refresh:Step B`）と1つ目のゲートから行う。`refresh:Step B` も取り消すのは、ゲートで人が直したこと（`gate:` の `changed`）の記録も消えるので、ほかの repo の作り直しが抜けないようにするため。取り消さないと、書き換えた CHD が人のレビューにも CRS への反映・TM にも入らずに完了する |

- 記録の無い CR でも、ゲートはスナップショットと比べるので、1つ目のゲート待ちの扱いは同じ。2つ目のゲートの一覧が無ければ全バッチファイルを示す（上の「記録の無いゲート待ち」）。
- **2つ目のゲートの最終レビューの対象**は、変更前は書き換えたファイルの一覧だけ。変更後は、それに `CHANGED_FILES` のバッチファイルを足す（`CHANGED_FILES` が null なら全バッチファイル）。一覧に無い CHD を人が直した場合も漏らさないため。
- ゲートの後の最終レビューの `last_round` は、行う直前にレビューファイルの「レビュー回数」から読む（ゲートを開いている間に、別のセッションの `regression` がレビューした分を数えるため）。

**理由:** 算出に失敗したときの案内（`regression` を実行する）は人のレビュー待ちの画面に出るのに、その間は断られ、案内どおりに直せないため。

#### 3.4.4. 工程7

**単位**（この順に進む）

| 単位 | 入力 | 出力 | 残す値 |
|---|---|---|---|
| `code:{repo}`（`begin` を付ける） | CHD・cross CHD | コーディングメモ（ソースコードは入れない） | — |
| `verify:{repo}` | — | `VERIFY-{CR}-{repo}.md` | `CHECK_KEY`（下） |
| `verify:cross` | — | `VERIFY-{CR}-cross.md` | cross CHD と全 repo のコーディングメモの `digest` |

ソースコードを `code:{repo}` の出力に入れないのは、人がファイルを消した・直しただけで、repo 全体のコーディングのやり直しや「直されています」の表示になるのを避けるため。コードの変化は `verify:{repo}` の `CHECK_KEY` で見る。

**取り消す範囲**

| きっかけ | `--unit` |
|---|---|
| `code:{repo}` を始める | `code:{repo}`・`verify:{repo}`・`verify:cross` |
| `verify:{repo}` をやり直す | `verify:{repo}`・`verify:cross` |
| 始めの派生が CHD を書き換えた | その repo の `verify:{repo}`・`verify:cross`（cross の CHD なら `verify:cross`） |

**手順ごとの変更**（`skills/xddp-07-code/SKILL.md`）

| 箇所 | 変更前 | 変更後 |
|---|---|---|
| 「## Step -3: Step Entry」 | 入口の確かめだけに使う（`TARGET_FILES` を渡さず、`ENTRY_ACTION` は `start` か `stop`） | 入力（3.2 の表）を足し、返り値を `xddp-03-req/SKILL.md` と同じにして、`resume-units.md` を読む行を足す |
| 「## Step -2」「## Step -1」 | 毎回行う | 同じ |
| 「## Step -0.5」 | 派生を行う | 続きからのとき `REBUILD_REPOS` を渡し、`LEFT_TO_STEP` を受け取る（3.5） |
| 「## Step 0」「## Step A-Pre」 | 毎回行う | 同じ |
| 「## Step 0.5」 | 毎回行う | 3.4 の Mark In-Progress の決まり（工程7 に `resume_gate` は無い） |
| 「## Step A」 | 全 repo を行う | 単位 `code:{repo}`。`done` の repo は `record` も飛ばす。`begin` だけがある repo と、3.5 で書き直すと決めた repo は、`CONTINUE_PARTIAL: true` を付けて呼ぶ（3.7） |
| 「## Step B」 | 全 repo を検証する | 単位 `verify:{repo}`。`done` でも、`CHECK_KEY` が記録と違えばやり直す（尋ねない） |
| 「## Step B-cross」 | 毎回検証する | 単位 `verify:cross`。`done` でも、`digest` が記録と違えばやり直す |
| 「## Step C」の判定 | 会話の中の `…_BY_REPO` を見る | 飛ばした repo は合格として扱う（合格したときだけ `done` にするため） |
| 「## Step C」の完了 | 7 を `✅` → 8 を `✅` | 8 → 7 の順にする。`NEXT_COMMAND` は 7 に付ける |
| 「## Step C」の Design error | 工程8 を `🔁 差し戻し` にする | 加えて `xddp_resume.py clear --cr-path {CR_PATH} --step 7` で記録を消す（次の `/xddp-07-code` は尋ねずに全 repo を行う）。`skills/xddp-08-verify/SKILL.md`「## Step B」の Design error も同じ |

- `verify:{repo}` は、`TOOL_USAGE_ERROR` が false・`TOOL_ALL_PASS` が true・検証の総合判定が ❌ NG でないときだけ `done` にする。`verify:cross` は、検証の報告に NG が1件も無いときだけ `done` にする（進捗表の行は NG でも `✅ 完了` になるので、判断に使わない）。それ以外で止まったときは、再実行で検証をやり直す（設定・環境・コードのどれを直しても効くように）。
- `CHECK_KEY` は次の3つ。
  - `xddp_resume.py digest` の値: その repo の CHD・CRS・コーディングメモと、`xddp_vcs.py changed-files --since {最初のコミット} --ignore-path {WORKSPACE_ROOT}/{XDDP_DIR} --ignore-path {WORKSPACE_ROOT}/{DOCS_DIR}` のファイル（`--ignore-path` は「## Step -1」と同じ2つ。成果物を対象の repo の中に置く構成で、`progress.md` や検証の報告が入って値が毎回変わるのを防ぐ）
  - `xddp_vcs.py head` の `branch`
  - 検証コマンドの設定値（`VERIFY_LINT_COMMAND`・`VERIFY_BUILD_COMMAND`・`VERIFY_TYPECHECK_COMMAND` と repo ごとの上書き）

  最初のコミットの記録（`base-commit.json`）が無い repo（git でない等）は、比べられないので毎回やり直す。
- 状態が ✅ のとき・記録が無いときは手順4 を尋ねず、今と同じく全 repo を行う。
- 途中で `/xddp-08-verify` を実行しても、設計の誤りの差し戻しでなければ記録は残る（3.1）。次の `/xddp-07-code` では、`code:` は飛ばし、上の決まりで検証だけをやり直す。

#### 3.4.5. 工程9

**単位**（この順に進む）

| 単位 | 入力 | 出力 | 残す値 |
|---|---|---|---|
| `tsp:{repo}` | CHD・CRS・SPO・REQ・`VERIFY-{CR}-{repo}.md` | TSP | — |
| `tsp:cross` | cross CHD・CRS・REQ | cross TSP | — |
| `req-coverage`（`begin` を付ける） | — | 全 TSP | テスト要求の足し先の答え |
| `review:…`（repo ごと、cross） | — | TSP とレビューファイル | — |
| `gate:Step B2` | — | `GATE_OUTPUTS`: 全 TSP・cross TSP・レビューファイル | 3.6 |
| `final:…` | — | TSP とレビューファイル | — |

**取り消す範囲**

| 始める単位 | `--unit` | `--unit-prefix` | 退避するレビューファイル |
|---|---|---|---|
| `tsp:{repo}`・`tsp:cross` | その単位・`req-coverage` | `review:{その TSP のレビュー}`・`gate:`・`final:` | その TSP |
| （始めの派生が TSP を書き換えた。ゲート待ちのときを除く） | `req-coverage` | `gate:`・`final:` | — |

ほかの repo の TSP は取り消さない。cross TSP は cross CHD から作るので、repo の TSP をやり直しても取り消さない。

**手順ごとの変更**（`skills/xddp-09-test/SKILL.md`）

| 箇所 | 変更前 | 変更後 |
|---|---|---|
| 「## Step -1: Step Entry」 | 入口の確かめだけに使う（`TARGET_FILES` を渡さず、`ENTRY_ACTION` は `start` か `stop`） | 入力（3.2 の表）を足し、返り値を `xddp-03-req/SKILL.md` と同じにして、`resume-units.md` を読む行を足す |
| 「## Step -0.5」 | 派生を行う | 続きからのとき `REBUILD_REPOS` を渡す（3.5） |
| 「## Step 0」「## Step 0.3」「## Step A0」 | 毎回行う | 同じ |
| 「## Step 0.5」 | 毎回行う | 3.4 の Mark In-Progress の決まり |
| 「## Step A」 | 全 repo・cross を作る | 単位 `tsp:{repo}`・`tsp:cross`。`done` なら `record` も飛ばす。並列に呼び、戻ったものから `done` にする |
| 「## Step A2」 | 毎回検査し、足りなければ補充する | 単位 `req-coverage`。`done` なら検査だけを行って `REQ_COVERAGE_REMAINS` を求め、補充しない。答えは `begin` で残し、尋ね直さない。出力とレビューの扱いは決まり16・17 |
| 「## Step B」のループ（repo ごと、cross） | 「## Review Loop」 | `RESUMABLE: true` を足す |
| 「## Step B」の後の検査 | 毎回行う | 同じ（`resume_gate` でも行い、`REQ_COVERAGE_REMAINS` を求める） |
| 「## Step B2」 | ゲートと最終レビュー | 3.4.1 の「## Step A3」と同じ（`STEP_LABEL` は `Step B2`）。cross TSP の最終レビューは、今と同じく `CHANGED` なら必ず行う |
| 「## Step C」の注意書き | ゲートを経ずに止まったら `👀 レビュー待ち` のまま留める | 「ゲートを抜けた後は `🔄 進行中`（最終確認中）になる」を1文足す |

### 3.5. `propagate-crs-changes.md` の `REBUILD_REPOS`

工程7・9 の始めの派生は「この後に工程が全 repo のコード・TSP を作り直す」ことを前提に、コード・TSP への反映を省いている。
続きから始めると、終わった repo は作り直さないので、CRS の変更が入らないまま完了する。

- Input に足す:
  `REBUILD_REPOS`（任意）: この後に、呼び出し元の工程がコード（`STEP_NUM` = 7）・TSP（`STEP_NUM` = 9）を作る repo（TSP では `cross` も入りうる）。既定は、`STEP_NUM` が 7・9 なら全 repo と cross、それ以外は空。
- Output に足す:
  `LEFT_TO_STEP`: この手続きが直さずに工程へ任せた下流（`code:{repo}`・`tsp:{repo}`・`tsp:cross`）の一覧。足した SP・書き換えた SP の反映を、下の「工程が作り直す」に当たるために省いたものだけを入れる。
- 判定を次の言葉に置き換える:
  「工程が作り直す」= `STEP_NUM` が 7 の `code:{repo}`、または 9 の `tsp:{repo}`・`tsp:cross` で、その repo（cross）が `REBUILD_REPOS` にある。

| 箇所 | 変更前の条件 | 変更後の条件 |
|---|---|---|
| 手順1 の `ADD_ASK`（L82）、尋ねない場合（L84）、提示（L99・L101） | `STEP_NUM` が `7`（でない） | その repo の `code:` を工程が作り直す（直さない） |
| 「AI に直させる」を選べる下流（L106） | `7` なら `code:*`、`9` なら `tsp:*` を除く | 工程が作り直す下流だけを除く |
| A3 の 7.（L191）、A5（L218）、W7（L353） | `STEP_NUM` が `7`（でない） | repo ごとに、工程が作り直す（直さない）。A5 で `superseded` にするのは作り直す repo だけで、ほかの repo は今の部分実装（`IMPLEMENT_SP_IDS`）を行う |
| W1・W2 の `tsp:cross`（L246・L249・L256）、W4（L300）、W5（L323） | `STEP_NUM` が `9`（でない） | 工程が作り直す（直さない） |

- 工程7・9 は、`ENTRY_ACTION` が `resume`・`resume_gate` のとき、`code:{repo}`・`tsp:{repo}`・`tsp:cross` が `done` でない repo だけを `REBUILD_REPOS` に渡す。`start` のときは渡さない（今と同じ）。
- **AI がコードを直せない構成（工程7）:** `code:{repo}` が `done` でも、共通プロシージャの手順5 の 2. の `ON_CR_BRANCH(repo)` が false になる repo（`VCS_TYPE` が `none`、最初のコミットの記録が無く `VCS_AUTO_BRANCH` が `false` 等）は、`REBUILD_REPOS` に入れる。派生の後、`LEFT_TO_STEP` に `code:{repo}` があれば、`code:{repo}` を取り消し（3.4.4 の表）、`CONTINUE_PARTIAL: true` で coder を呼ぶ。無ければ `done` のままにする。
  そのままだと、派生が足した SP のコードを人の実装に回す（手順 A5・W7）。今の工程7 は本体が全部を書くので、この制限が無い。
- 派生が書き換えた CHD・TSP・レビューファイルは `refresh` し、工程7 では CHD を書き換えた repo（cross を含む）の `verify:` を取り消す（3.4.4）。`refresh` で記録が今の値になり、比較では見つからないため。
- 工程9 で派生が TSP を書き換えたとき:
  - `ENTRY_ACTION` が `resume_gate`: 何も取り消さない。ゲートのスナップショットと比べて `CHANGED` = true になり、最終レビューが行われる。
  - それ以外: `drop --unit req-coverage --unit-prefix gate: final:` を行い、テスト要求の検査とゲートをもう一度行う。`gate:Step B2` が `done` のまま残すと、ゲートが開かず、派生が直した TSP を人に見せずに完了するため。直した TSP の AI レビューは派生が済ませている。ほかの TSP の人の直しは、決まり11・16 により AI レビューの対象に残る。
- 派生の中の「## Final Review Pass」には `RESUMABLE` を渡さない（派生は自分で最後まで行い、途中で止まれば次の呼び出しが残りを見つける）。

**理由:** 終わった repo の記録を取り消して作り直す方法もあるが、人が直した TSP が失われ、コーディングも全部やり直しになる。足した・書き換えた SP の分だけを直す仕組みは既にあるので、それを使う。

### 3.6. AI レビューとゲートの再開

`review-loop.md`・`final-review-pass.md`・`human-review-gate.md` は実装済みの `RESUMABLE` を使い、工程4〜6・9 からも渡す。`cross-artifact-review.md` には `RESUMABLE`（既定 false）を足す。

- **1つのレビューが複数の成果物を見る場合:** `review-loop.md`・`final-review-pass.md` に、任意の入力 `RESUME_FILES`（既定: `TARGET_FILE` だけ）を足す。工程5 は repo の索引・案・比較、工程4 の最終レビューは repo の SPO・`modules/` の `.md`・funcmap を渡す。

  | 箇所 | 変更前（実装済み） | 変更後 |
  |---|---|---|
  | 両ファイルの単位の出力 | `TARGET_FILE` とレビューファイル | `RESUME_FILES` のうちある物とレビューファイル |
  | `review-loop.md`「再開の表」の条件 | `TARGET_FILE` が `STALE_REVIEWS`・`OUTPUTS_CHANGED` にある（無い） | `RESUME_FILES` のどれかがある（どれも無い） |
  | 同「直された成果物のレビュー」の `refresh` | `TARGET_FILE` とレビューファイル | `RESUME_FILES` のうちある物とレビューファイル |
  | `step-entry.md` 手順6 の1つ目の条件 | その成果物のレビューの単位 `review:{レビューファイル}` が `DONE_UNITS` にある | その成果物を見るレビュー（工程のスキルが `RESUME_FILES` に入れるもの）の単位が `DONE_UNITS` にある |

  `TARGET_FILE` だけを見ると、人が案B や索引を直してもレビューに通らず、逆に修正役が案を直すと「成果物が直されています」と誤って出るため。

- **ゲートで直したファイル:** `human-review-gate.md` の手順4・5
  **変更前（実装済み）:** `diff` の `changed` だけを `CHANGED` として返し、`gate:` に `{"changed": {CHANGED}}` を残す。
  **変更後:** `changed_files` も `CHANGED_FILES` として返し、`{"changed": {CHANGED}, "changed_files": {CHANGED_FILES}}` を残す。スナップショットが合わない（`no-matching-snapshot`）とき・人の答えで `CHANGED` を上書きしたときは、`CHANGED_FILES` を null とする。
  工程4・5・6 の「the user changed cross/ …」は、`CHANGED_FILES` に cross の成果物があるか、`CHANGED_FILES` が null か、`OUTPUTS_CHANGED` に cross の成果物があるとき（この実行で既にレビューし直したときを除く）に当たるとする。`OUTPUTS_CHANGED` を見るのは、ゲートで repo の成果物だけを直して止まり、その後に cross を直して続けた場合のため（`step-entry.md` 手順6 のただし書きで `STALE_REVIEWS` は空になる）。今は会話の中でしか分からず、ゲートの後から続けると決められないため。
- `cross-artifact-review.md` は1回だけなので、同じ名前で `#r1`・`#f1` を記録する（直しは呼び出し元が行うので、直し始める前に `#f1` を `begin`）。始め方は次のとおり。

| 最後の記録 | 始め方 |
|---|---|
| 全体が `done` | `review-loop.md` の「再開の表」の `STALE_REVIEWS` の2行と同じ |
| `#r1` が `done`、または `#f1` が `begin` だけ | 手順3（レビューファイルを読み、`⬜ 未対応` の 🔴・🟡 を直す）から |
| `#f1` が `done` | 手順4（残る 🔴 を数えて伝える）から。レビューはもう行わない |
| 無い | 手順2（レビュー）から |

- 工程4 の SKILL.md に書かれたループ（`review-loop.md` を使わない）も、`review-loop.md` の「再開の表」と同じ単位名に従う（3.4.1）。
- 渡さない呼び出し（`/xddp-11-specs` の `final-review-pass.md`、`propagate-crs-changes.md` の `final-review-pass.md` 等）は今と同じ動き。
- ゲートの `INTRO_NOTE` は `SAVED_NOTES` から作る。残した値が無いときの求め方は、3.4 の各工程に書いた。

**理由:** `cross-artifact-review.md` の始め方を `review-loop.md` と別の表にするのは、レビューが1回だけで、直しの後にもう一度レビューする回が無く、修正役も呼び出し元自身だから。`review-loop.md` の表を当てると、直しの後に無いはずの2回目のレビューが始まる。

### 3.7. coder の `CONTINUE_PARTIAL`

`agents/xddp-coder-agent.md` に足す（変更前: なし）。

「### Optional Inputs」:
```
- `CONTINUE_PARTIAL` (optional, `true`): the code of this repo already contains part of the CHD (the coding was interrupted, or the CHD gained SPs after the coding). Given only by `/xddp-07-code` when it resumes.
```

「### Revise mode」の後に:
```
### Continue mode (only when `CONTINUE_PARTIAL` is `true`)
The code already contains some of the changes in the CHD. Rules 1-7 and "### Coding Memo" still apply, with these differences:
- For each file in CHD Section 2, compare the current code with the After design spec first. If it already satisfies the spec, do not change it. Implement only what is missing.
- Finish half-written changes (syntax errors, one side of a paired change).
- Rule 6 does not apply to differences that match the After design spec (they are changes made before the interruption).
- If you find a change that the CHD does not describe, do not remove it; record it in the coding memo (a person may have made it).
- Write the coding memo for the whole repo: list every changed file, including those changed before this run.
- If OUTPUT_MEMO already exists, read it before writing. Keep its `## 気づき・提案メモ` rows, its recorded discrepancies, and the appended sections「## 削除した SP の戻し」「## 追加した SP の実装」「## 書き換えた SP の直し」, and add to them.
```

**理由:** 今の Rules 6 のままだと、止まる前に入れた変更が「設計の Before との食い違い」としてメモに残る（1.1）。メモの引き継ぎは、完成したメモがある repo にもこのモードを使う（3.5）ため。「気づき・提案メモ」は `/xddp-close` の入力になる。

### 3.8. `CLAUDE.md` の置き場所の規則

**変更前（実装済み）:** `工程2・3 を作り直すときの成果物の退避は {工程}/work/backup/ に置く`
**変更後:** `工程を作り直すときの成果物の退避は、工程2・3 では {工程}/work/backup/、それ以外では {工程}/{repo}/work/backup/ に置く（工程4〜6 が写す CRS は 03_change-requirements/work/backup/）`

**理由:** 置き場所の規則を変えるときは `CLAUDE.md` と README の「ファイル構成」の図を更新する決まりがある（`CLAUDE.md` L144）。

### 3.9. 実装の順

2回に分ける。それぞれで `make test` と対象の工程の smoke を通してから次へ進む。

| 回 | 内容 | 足した後の `RESUMABLE_STEPS` |
|---|---|---|
| 1 | 工程4・5・9 の再開、`REBUILD_REPOS` | 2・3・4a・5・9 |
| 2 | 工程6・7 の再開、`CONTINUE_PARTIAL`、レビュー待ちの間の `regression` | 2・3・4a・5・6a・7・9 |

---

## 4. 影響範囲

- 影響する工程: 4〜7・9（再開）、`/xddp-06-design regression`（人のレビュー待ちの間も受け付ける）、`/xddp-08-verify`（差し戻しで記録を消す）、`/xddp-status`・`/xddp-revise`（続きからの案内が工程4〜7・9 でも出る。コマンドの対応を足す。3.2）
- 共通プロシージャの呼び出し元:
  - `human-review-gate.md`: 工程2〜6・9、`/xddp-01-req-assist`。出力が1つ増えるだけで、使わない呼び出し元の動きは変わらない。
  - `xddp-architect-agent.md` の反映モード: 呼ぶのは工程5 の Step A-ripple だけ。「案{X}」の扱いは変わらない。
  - `propagate-crs-changes.md`: 工程4〜7・9・10、`/xddp-feedback`・`/xddp-investigate`・`/xddp-revise req`。`REBUILD_REPOS` の既定は今の動きと同じで、渡すのは工程7・9 の再開だけ。
  - これらの派生が再開待ちの工程の CHD・TSP を書き換えたときは、次の再開で「成果物が直されています」と出て、AI レビューが1回増える。
- 状態の表示: 工程4〜6・9 でも、ゲートを抜けてから最終レビューが終わるまで `🔄 進行中`（`{STEP_LABEL}: 最終確認中`）になる。
- 完了の順（工程4・6・7）: 4b・6b・8 が先に `✅` になる。間で止まると、4a・6a・7 が `🔄` のまま 4b・6b・8 が `✅` に見えるが、再実行の「続きから」で完了の手順だけが行われる。
- 実装済みの前のプランの約束を変えるもの: `begin`・`drop` の引数、`status` の比べ方、退避先、`step-entry.md` 手順1・4、`resume-units.md` の決まり2・3・5〜8・11、`human-review-gate.md` の残す値、`review-loop.md`・`final-review-pass.md` の単位の出力と照合、`NEXT_COMMAND` を付ける更新。工程2・3 の動きは変わらない。
  - 決まり11: 作り直しの `drop` では `review:`・`gate:` も取り消すので、求め直した `STALE_REVIEWS` は空になる。crs-review-readability が工程3 に足す `drop --unit-prefix final:`（Excel を取り込んだ直後）では空にならないが、その後にレビューループは無く、最終レビューは `CHANGED` で決まるので、レビューの回数は変わらない。
  - `GATE_FILES`・`COPY_FILES`・`RESUME_FILES` は渡さないので、既定（今と同じ判定・退避・照合）になる。
  - `status` の比べ方: 修正の途中（`#f{n}` が `begin` だけ）で、まだ書き換えていない成果物に、修正の前からの人の直しがあれば、`OUTPUTS_CHANGED` に出るようになる。始め方は変わらない（再開の表は `#f{n}` の行を使う）。
- 後方互換性: 進行中の CR でもそのまま動く。記録の無い CR では、ゲート待ちのときだけ「続きから」を出す（残した値が無いときの求め方は 3.4 の各工程）。
- 途中で止まらない CR: 問いかけは増えない（終わった工程5・6・9 をもう一度実行したときを除く）。単位ごとにスクリプトの呼び出しが1〜3回増える。
- 残るリスク:
  - `begin` の後に止まり、その間に人が直したファイルは、工程が書き換えたものと区別できない。`changed_since_begin` に入るので、決まり17 のとおり AI レビューには通る。
  - 記録を付けるのは LLM の手順なので、`done` を忘れると、その単位は再開でやり直しになる（成果物は壊れない）。
  - 工程4・6・7 は固有の決まりが多く、分割前のレビューでは回ごとに新しい重大な指摘が出た。3.9 の各回の前に、その時点の SKILL.md と 3.4 を照らし直す。
- 他のプランとの重なり（変更対象のファイルが同じもの。中身の突き合わせは、書いてあるもののほかは未実施）:
  - `propagate-crs-changes.md`: PLAN-20261223 の chd-unimplemented-sp-detection・cross-contract-repo-without-design・crs-addition-cross-propagation・crs-rewrite-tm-and-sync-design・crs-ur-sr-change-propagation・propagation-regression-rows・repo-dsn-propagation
  - 工程の SKILL.md: chd-unimplemented-sp-detection（工程7・8）、propagation-regression-rows（工程6・7・9）、crs-open-items-and-source-notes（工程4）
  - `review-loop.md`・`final-review-pass.md`: ana-answers-reflection（足す予定の `START_ROUND` は `round` の始め方を変えるので、「再開の表」と突き合わせる）
  - `xddp-revise/SKILL.md`: crs-review-readability（承認済み。3.3 以降が残る。2026-12-24 に突き合わせ済み: 直す節が違い〔本プランは「## 5.7.」、先方は「## 1b.」「## 5.6.」〕、ぶつからない。`CLAUDE.md` の同じ項と README も直すが、文は重ならない。どちらを先に実装してもよい）・crs-open-items-and-source-notes
  - `xddp-architect-agent.md`: repo-dsn-propagation
  - `specout_bfs.py` と工程4 の SKILL.md: PLAN-20260801-p5s2-specout-ctags-backend（草案）
  - 全ファイル: PLAN-20261220-rename-specspiral-plugin（未実装。`ClaudeCode/.claude/` 以下を移して改名する）。先に実装されると、本プランのパス・スキル名・行番号を付け直す必要がある。本プランを先に実装するのがよい
  - 実装の順は決まっていない。どれを先にしても、後のほうを始める前に 3.2・3.4・3.5・3.6 と照らし直す。
- 範囲外で見つけた問題（本プランでは直さない）:
  - `STEP_CROSS_ONLY` の CR で人が `/xddp-05-arch --from-step-c` を直接指定すると、Step E へ進んで工程5 が `✅ 完了` になり、`/xddp-set-profile` の判定（3.4.2）が効かない。本プランの「続きから」では起きない。

---

## 5. 確認項目

**スクリプト（unittest）**
- [x] `xddp_resume.py`: `backup --copy`、`changed_since_begin`、repo ごとの退避先、`begin --notes-stdin`（もう一度呼ぶと値だけが変わる・`done` の値が優先される）、`digest`（内容・ファイルの増減・無いファイルで値が変わる・CR フォルダの外も指定できる）、`clear`（記録が無くても成功する）
- [x] `xddp_resume.py`: 出力の無い単位を `begin --notes-stdin` で始め、`status` の `notes` に値が出る。`begin` だけの単位の出力のうち、始めてから変わっていないファイルの人の直しが `outputs_changed` に出る
- [x] `xddp_resume.py`: `backup` の退避先が、`{工程}/{repo}/…` では repo の下、工程2・3 のファイル（写した CRS を含む）では `{工程}/work/backup/` になる
- [x] `specout_bfs.py finish-needed` の出力の `docs_sha256` が、台帳を変えると変わる
- [x] `xddp_resume.py`: `drop --unit chd:app/…` で `chd:app-ui/…` が消えない。`drop` の後の `outputs_changed` に、取り消していない repo の変更が残る
- [x] `update --step 4a`・`5`・`6a`・`7`・`9` の完了で記録が消え、`4b`・`6b`・`8` では消えない

**再開（CR の写しで、単位の記録を途中の状態にして再実行する）**
- [ ] 工程4: ゲート待ちからの再開で cross SPO が書き直されない。起点・対象の repo を尋ね直さない。SPO が変わった repo だけレビューがやり直される。「作り直す」で cross SPO の追加探索の記録が残る
- [ ] 工程4・5・6・9: 単一 repo（cross の成果物が無い）・依存なしの複数 repo・案が1つの DSN の CR で、記録の有無によらず、ゲート待ちから「続きから」でゲートに戻る。repo の成果物を1つ消すと、ゲートに戻らない
- [ ] 工程4: repo-a・repo-b の順に並ぶ CR で、人が repo-a の SPO を直し、仕上げで repo-b だけが書き換わっても、repo-a の AI レビューが行われる。レビューの前にもう一度止めて再開しても同じ
- [ ] 工程6・9: 人が repo-b の CHD・TSP を直した状態で、`coverage`・`req-coverage` が repo-a だけを書き換え、レビューの前にもう一度止まっても、repo-b の AI レビューが行われる。レビューの終わった成果物を補充が書き換えたら、もう一度レビューされる
- [ ] 工程4: 影響仮説を「反映せずに進む」とした後に `/xddp-investigate` で調査を採用する・資料を足すと、続きからで「SPO に入っていない」と出る
- [ ] 工程4: ゲートの後（影響仮説の確認の後、`crs-update` の途中、`crs-update` の後）で止めて再開すると、SPO・cross SPO が書き直されずに完了する。起点を指定して再実行し SPO が変わったときは、もう一度人のゲートに出る
- [ ] 工程4: 判定エンジンが使えないままゲートまで進めた CR で、環境を直して再実行すると、残った波紋調査を行うかを尋ねる。「行う」ならゲートにもう一度出る。「行わずに続ける」なら `ripple-unavailable.json` が残り、ゲートと完了の報告に「未実施」と出る。ゲートの後で止めた場合、波数の上限を上げた場合も同じ。環境が直っていなければ尋ねない
- [ ] 工程4: ゲート待ちの間・ゲートの後に、`/xddp-investigate` で調査を採用する・資料を足すと、続きからで「SPO に入っていない」と出る。「行う」で SPO・CRS に入り、ゲートにもう一度出る。採用も追加も無ければ尋ねず、SPO は書き直されない
- [ ] 工程4: `callslot` が途中・未採用、伝播が未投入・`deferred` のときも「波紋調査が残っている」と出る。消費 repo に初回の調査が無い `deferred` だけのときは出ない
- [ ] 工程4: 下調べのやり直しの ⚠️ は、CRS が `prelim-index.md` より新しいときだけ出る
- [ ] 工程4: 影響仮説を「反映せずに進む」とした後の再開で、同じ repo を尋ね直さない。答えた直後に止めても尋ね直さず、⚠️ も増えない
- [ ] 工程4: 途中の CR に起点を指定して再実行すると、前の起点に足されて使われる
- [ ] 工程4・7: 状態が ✅ のときに尋ねない。選択肢 `2` の文が工程ごとのものになる
- [ ] 工程5: Step C の途中で止めて再開しても「元の資料が変わっています」と出ない。`STEP_CROSS_ONLY` の CR では、最後の状態が `⏭️ スキップ（cross DSN のみ生成）` になる。波紋調査の申告を尋ね直さない。許可した調査が終わり、DSN に反映する前に止めて再開しても、その調査をもう一度尋ねずに反映する。失敗した申告の調査を `/xddp-investigate` で終えて続けると、DSN に反映され、ゲートにもう一度出る
- [ ] 工程5: 途中で人が足した調査（`arch-*` 以外）が示され、「反映する」で DSN に入ってゲートに出る。「反映しない」なら次の再開で尋ねず、要約が変われば尋ねる。「反映しない」と答えた直後に止めても、レビューの後に人が直した案は AI レビューに通る。記録の無い CR で一度答えた後の再開で、DSN より古い要約が出ない。案に結び付かない要約で、関わる案を確かめられないときは懸念事項に残る
- [ ] 工程5・9: 2 repo のうち1つが終わった状態から、残りだけが作られる。終わった repo の成果物・レビューファイル・人の直しは変わらない（3 repo の真ん中だけが途中の場合も同じ）
- [ ] 工程5: Step C の途中で止め、`--from-step-c` で再開しても、残した値で続き、完了する。派生が cross DSN を直した後に止めて再開しても、cross DSN が「直されています」と出ない
- [ ] 工程5: レビューの後に人が案B か索引だけを直して再開すると、AI レビューが1回行われる。修正役が案を直しただけでは「成果物が直されています」と出ない（最終レビューの後も同じ）
- [ ] 工程4〜6・9: 人が repo-b の成果物を直した状態で、repo-a だけがやり直しになっても、repo-b の AI レビューが1回行われる
- [ ] 工程6: バッチの途中からの再開で、作り終えた CHD と索引が変わらない。CRS の SP を書き換えて続けると、工程7 の始めで見つかる
- [ ] 工程6: バッチの途中で止め、CRS に SP を足す・消してから続けても、同じ SP の設計が2つのファイルにできず、足した SP の設計ができる。索引の「バッチ」「SP数」の列が実際と合う
- [ ] 工程6: 一緒に直す候補の算出に失敗した CR で、人のレビュー待ちの間に案内どおり `regression` で直してから続きから始めると、ゲートに古い警告が出ない。工程6a は `👀` のままで、CHD の版数は上がらない。書き換えた CHD は最終レビューに通る。ゲートを開いたまま別のセッションで `regression` を行い「レビュー完了」と入力しても同じ。`🔄 進行中` で止まっている間も使え、ゲートを抜けた後に CHD を書き換えたときは、続きから始めると、ほかの repo の古い候補・回帰が作り直され、1つ目のゲートがもう一度開き、CRS への反映と TM もやり直される。`⬜ 未着手` では今と同じく断られる
- [ ] 工程6: 2つ目のゲートで止めて再開すると、2つ目のゲートに戻る。候補・回帰の作り直しの途中で止めても、書き換えたファイルがすべて2つ目のゲートに出る。記録の無い CR の2つ目のゲート待ちからでも、必ず2つ目のゲートが開く
- [x] `xddp_resume.py`: 出力のファイルがまだ無い単位を `begin` して止めると、`begun` に出て、続きから始められる。`begin` のときにあった出力が消えたら `begun` に出ない
- [ ] 工程7: 初めてのコーディングの途中（コーディングメモがまだ無い）で止めて再実行すると、単一 repo でも「続きから」を尋ね、その repo に `CONTINUE_PARTIAL` が付く。複数 repo では、終わった repo を飛ばす
- [ ] 工程7: 1つのファイルだけ直した状態から `CONTINUE_PARTIAL` で仕上がり、二重の変更が無い。差し戻しの後の再実行では全 repo が行われる
- [ ] 工程9: ゲートの後（最終レビューの前後）で止め、CRS の SP を書き換えて続けると、派生が直した TSP で人のゲートがもう一度開く。ゲート待ちなら、ゲートに戻って最終レビューが行われる
- [ ] 工程6: 2つ目のゲート待ちの間に人が CHD を直して再開すると、最終レビューが行われる
- [ ] 工程7: 既にあるコーディングメモの「気づき・提案メモ」と、派生が足した節が、`CONTINUE_PARTIAL` の後も残る
- [ ] 工程7: `{XDDP_DIR}` を対象の repo の中に置く CR で、コードを変えずに再開すると、終わった検証をやり直さない
- [ ] 工程7: 検証コマンドの設定の誤りで止め、`xddp.config.md` を直して再開すると、検証がやり直されて完了する。検証をやり直すと cross の検証もやり直される
- [ ] 工程7: 検証の NG で止め、コードを直して `/xddp-08-verify` で工程8 を ✅ にした後に `/xddp-07-code` を再実行しても、コーディングをやり直さない
- [ ] 工程7: cross の検証が NG のまま止めて再開すると、cross の検証がやり直され、NG が残る間は ✅ にならない
- [ ] 工程7: `/xddp-08-verify` が設計の誤りで差し戻した後の `/xddp-07-code` で、全 repo が行われる
- [ ] 工程7: 派生が cross の CHD だけを書き換えたとき、cross の検証がやり直される
- [ ] 工程7・9: 2 repo のうち1つが終わった状態で、CRS に SP を足す・SP を書き換えると、終わった repo のコード・TSP にもその SP の分が入る。人が直した TSP のほかの行は変わらない
- [ ] 工程7: `VCS_TYPE: none` の CR で、終わった repo に関わる SP を CRS に足してから続けると、coder がその SP の分だけを足す。関わらない repo のコードは変わらない
- [ ] 工程4・6・7: 完了の2つの更新の間で止めて再実行すると、作り直さずに ✅ になる
- [ ] 工程4〜6: ゲートで cross の成果物だけを直し、最終レビューの前に止めて再開しても、cross の最終レビューが行われる
- [ ] 工程4〜6: ゲートで repo の成果物だけを直し、最終レビューの前に止め、cross の成果物を直して再開すると、cross の最終レビューが1回だけ行われる
- [ ] `/xddp-revise`・`/xddp-status` が、工程4a・5・6a・9（`/xddp-status` は7も）で、その工程のコマンドを案内する
- [ ] 工程6: 2つ目のゲート待ちの間に `regression` が、一覧に無かった CHD を書き換えると、ゲートの一覧に出て最終レビューに通る。人が一覧に無い CHD を直しても、最終レビューに通る
- [ ] 工程6: 候補の算出に失敗した repo が、Step B の後の作り直しでも失敗した場合に、`regression` で直してから続けると、古い警告が出ない
- [ ] `/xddp-06-design regression`・`/xddp-05-arch --detail` を工程の途中で実行しても、再開の記録が消えない
- [ ] cross のレビューの直しの途中から再開しても、レビューは繰り返されない
- [ ] 工程4〜6・9: AI レビューの後に人が成果物を直して再開すると、レビューが1回だけ増える。ゲート待ちから再開し、ゲートに着く前に止めても、次の再開でゲートに戻る
- [ ] 工程4〜6: 途中で止めない CR でも、止めて再開した CR でも、完了の報告に注記・spec-writer の報告・派生の報告が出る。工程7・9 も、始めの派生で ⚠️ が出た後に止めて再開すると、完了の報告にその ⚠️ が1回だけ出る
- [ ] 続きからのゲートの案内に、止まる前の注記（SP-ID 照合の警告等）が出る

**全体**
- [ ] 工程2・3 の再開の動きが変わらない（`step-entry.md`・`resume-units.md`・`status` の比べ方・退避先と、ゲートの残す値の変更の後）
- [ ] `make test`、`make smoke-full PHASE=04`〜`07`・`09`
- [ ] `sample-project`・`sample-multiproject` での動作確認は、上の再開の確認を単一 repo・複数 repo の CR の写しで行うことで代える（2つのサンプルはリポジトリに無い）
- [ ] スキルの同期: 工程4〜7・9 の Step Entry と単位の記録の書き方が、工程2・3 とそろっている
- [ ] CLAUDE.md の記述（人の依頼を LLM の判断で拒否しない）と整合する
- [ ] 特定ドメインへの偏りが無い

---

## 6. レビュー

AIレビュー結果: [plans/review/PLAN-20261224-step-resume-4to9-review.md](review/PLAN-20261224-step-resume-4to9-review.md)

分割前のレビュー（4回）: [plans/review/PLAN-20261223-step-entry-and-resume-review-v1.md](review/PLAN-20261223-step-entry-and-resume-review-v1.md)

---

## 7. 承認

| 項目 | 内容 |
|---|---|
| 承認者 | tsuna44 |
| 承認日 | 2026-12-24 |
| 備考 | 1回目（3.9 の回1）を 2026-12-24、2回目を 2026-12-25 に実装。全 unittest と refcheck は緑。3.9 は回ごとに smoke を通すと定めるが、人の指示（smoke は別途実施）で、1回目の smoke を待たずに2回目へ進んだ。`make smoke-full PHASE=04`〜`07`・`09` と、5節の「再開」の確認は未実施。プランに無い補強: `xddp_resume.py refresh` は、`begin` だけの単位の「書き換える前の SHA-256」を変えない（中断した単位の書き換えの記録が消えるのを防ぐ）。工程4 の Step A3 で、`/xddp-04-specout` の再実行を案内しない理由の文を、再開できるようになった後の動きに合わせた。工程6 の「SP の分け方」（3.4.3）で CRS との違いを直すのは、人レビューのゲートに着く前に限った（ゲートの後は工程6 の Step C 自身が CRS に SP を足すため、終わった作業が取り消される。ゲートの後は派生が扱う）。工程7 の `CHECK_KEY` は検証の前に求める |
