---
name: xddp-04-specout
description: XDDP フェーズ2: スペックアウト（母体調査）を実施し、変更要求仕様書にフィードバックする。「スペックアウトして」「母体調査して」「影響範囲を調べて」などで起動する。
argument-hint: "[CR番号] [エントリポイント...]"
---

You are orchestrating **XDDP Step 04 (process steps 4a-4b) — Specout (Motherbase Investigation) + CRS Update**.

> This step maps every ripple effect of the change. A missed dependency causes silent production failures that take days to diagnose. Orchestrate with thoroughness — leave no call chain unexamined.

**Arguments:** $ARGUMENTS = [CR_NUMBER] (optional) [ENTRY_POINTS...]
- First token: CR number (optional; auto-detected from XDDP_DIR if omitted)
- Remaining tokens (optional): entry point identifiers or file paths

工程4a の完了後にシンボルを足して調べる・調査を採用する・取り消す場合は `/xddp-investigate` を使う。

---

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## CR Resolution" with $ARGUMENTS → let `CR`, `REST_ARGS`.

Let `ENTRY_POINTS` = `REST_ARGS` (may be empty). Let `TODAY` = today's date.

(xddp.config.md lookup done in xddp-common/SKILL.md「## CR Resolution」; reuse WORKSPACE_ROOT, XDDP_DIR,
DOCS_DIR, DOCS, REPOS_MAP, REPOS_KEYS, IS_MULTI, DEVELOPMENT_MODE, EXCLUDE_PATTERNS, INCLUDE_EXTENSIONS,
MAX_WAVE_DEPTH, SPECOUT_MAX_AFFECTED_FILES, SPECOUT_MAX_FILES_PER_MODULE, SPECOUT_DIAGRAM_LEVEL,
SPECOUT_SEQUENCE_LEVELS, SPECOUT_BACKEND, SPECOUT_BACKEND_OVERRIDES, SPECOUT_HIT_FILTER,
SPECOUT_CROSS_PROPAGATE, SPECOUT_CLASSIFY_CHUNK_SIZE, SPECOUT_CLASSIFY_PARALLEL, SPECOUT_SEED_GATE,
SPECOUT_WAVE_HIT_BUDGET, SPECOUT_LLM_HIT_BUDGET, SPECOUT_SLICE, SPECOUT_SLICE_IGNORE_CALLS, SPECOUT_SLICE_H_AS,
SPECOUT_SLICE_PYTHON_BIN, SPECOUT_CALLSLOT_MAX_PER_FIELD, SPECOUT_CALLSLOT_MAX_WAVE_DEPTH, DESIGN_COCHANGE_MIN_FIELDS,
DESIGN_COCHANGE_MAX_DEPTH, CR_PROFILE.
`SPECOUT_HIT_FILTER` は未指定時 `conservative`。`SPECOUT_CLASSIFY_CHUNK_SIZE` は未指定時 `40`、
`SPECOUT_CLASSIFY_PARALLEL` は未指定時 `4`。`SPECOUT_SEED_GATE` は未指定時 `true`。`MAX_WAVE_DEPTH` は未指定時 `6`、
`SPECOUT_WAVE_HIT_BUDGET` は未指定時 `10000`、`SPECOUT_LLM_HIT_BUDGET` は未指定時 `160`、`SPECOUT_SLICE` は未指定時 `auto`、
`SPECOUT_SLICE_IGNORE_CALLS` は未指定時 空、`SPECOUT_SLICE_H_AS` は未指定時 `auto`、`SPECOUT_SLICE_PYTHON_BIN` は未指定時 空、
`SPECOUT_CALLSLOT_MAX_PER_FIELD` は未指定時 `30`、`SPECOUT_CALLSLOT_MAX_WAVE_DEPTH` は未指定時 `2`、
`DESIGN_COCHANGE_MIN_FIELDS` は未指定時 `3`、`DESIGN_COCHANGE_MAX_DEPTH` は未指定時 `4`（影響仮説の確認〔"## Hypotheses Check"。Step A-Prelim 手順5 と SPO の仕上げの再検査〕で使う）、
`SPECOUT_MAX_AFFECTED_FILES` は未指定時 `20`（変更の中心として扱うファイル数の目安。Step A-Document の CR 分割の警告と、
追加下調べの上限〔repo ごとの累計〕に使う）。)
Let `CR_PATH` = `{WORKSPACE_ROOT}/{XDDP_DIR}/{CR}`.
Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Resolve Step Profile" with `CR_PATH`, `STEP: 4a`
→ `STEP_REVIEW_ROUNDS`, `STEP_LIGHT_REVIEW`, `STEP_SPO_DETAIL`, `STEP5_CROSS_ONLY`.

## Step -1: DEVELOPMENT_MODE Check

If `DEVELOPMENT_MODE` = `new`:

1. Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
     CR_PATH: {CR_PATH}, STEP_NUM: 4a, STATE: ⏭️ スキップ（対象外）, DETAIL_STEP: `-`
   Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
     CR_PATH: {CR_PATH}, STEP_NUM: 4b, STATE: ⏭️ スキップ（対象外）, DETAIL_STEP: `-`,
     NEXT_COMMAND: （`STEP5_CROSS_ONLY` = `true` の場合）`/xddp-06-design {CR}` ／（それ以外）`/xddp-05-arch {CR}`
   - If `STEP5_CROSS_ONLY` = `true`:
       Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
         CR_PATH: {CR_PATH}, STEP_NUM: 5, STATE: ⏭️ スキップ（対象外）, DETAIL_STEP: `-`
       （`new` では cross SPO が生成されないため §3.8 の cross DSN 分岐に入らず、工程5は完全に
       スキップされる。この経路では `/xddp-05-arch` を起動しないため、ここで記録しないと工程5が
       `⬜ 未着手` のまま残る）
   - Run via Bash:
     `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_progress.py history-add --cr-path {CR_PATH} --step 4a --text "ℹ️ 工程4a・4b: DEVELOPMENT_MODE=new のためスキップ（母体コードが存在しないため波及調査を省略）"`
2. Tell the user (Japanese):
   > ℹ️ `DEVELOPMENT_MODE: new`（新規開発モード）が設定されています。
   > 工程4a（スペックアウト）と工程4b（CRS更新）は母体コードの波及調査を行う工程であるため、新規開発時はスキップします。
   {If STEP5_CROSS_ONLY = false: > 工程5（実装方式検討）では母体コードが存在しない前提で実装方式を検討します。}
   >
   > **次のコマンド:** （`STEP5_CROSS_ONLY` = `true` の場合）`/xddp-06-design {CR}` ／
   > （それ以外）`/xddp-05-arch {CR}`
3. Stop (do not execute Step 0 or later).

（`REPOS_MAP`/`REPOS_KEYS`/`IS_MULTI`/`DOCS`/`EXCLUDE_PATTERNS`/`INCLUDE_EXTENSIONS`/`MAX_WAVE_DEPTH` は
CR Resolution で取得済みのためここでの再読み取りは不要）

## Step -0.5: Step Entry

Read `~/.claude/skills/xddp-common/procedures/step-entry.md`, apply "## Step Entry" with:
  CR: {CR}, CR_PATH: {CR_PATH}, STEP_NUM: 4a, CR_PROFILE: {CR_PROFILE}, DEVELOPMENT_MODE: {DEVELOPMENT_MODE},
  TARGET_FILES: [`REPOS_KEYS` の各 repo の {CR_PATH}/04_specout/{repo}/review/04_specout-review.md, {CR_PATH}/04_specout/cross/review/04_specout-cross-review.md],
  COPY_FILES: [{CR_PATH}/04_specout/cross/SPO-{CR}-cross.md],
  GATE_FILES: [対象の repo の {CR_PATH}/04_specout/{repo}/SPO-{CR}.md],
  ASK_RESUME: （`ENTRY_POINTS` が空でない場合）false ／（それ以外）true,
  ASK_WHEN_DONE: false,
  REDO_TEXT: `SPO の仕上げ・cross SPO・AI レビューからやり直す（下調べ・波紋調査は、入力が変わったところだけ直す。仕上げの警告に従って check.json を消した・SPO の見出しを戻したときは、こちらを選ぶ）`
→ let `ENTRY_ACTION`, `GATE_LABEL`, `DONE_UNITS`, `BEGUN_UNITS`, `SAVED_NOTES`, `OUTPUTS_CHANGED`, `STALE_REVIEWS`.
If `ENTRY_ACTION` = `stop`: stop here.
Read `~/.claude/skills/xddp-common/procedures/resume-units.md`（以降の各手順で守る）.

### 再開の単位

この順に進む（下調べ〜波紋調査は単位にせず、Step A の状態テーブルで再開する）。`SPO(repo)` = その repo の `SPO-{CR}.md`・`modules/` 配下の `.md`・`SPO-{CR}-funcmap.md` のうちある物。

| 単位 | 入力 | 出力 | 残す値 |
|---|---|---|---|
| `scope` | — | — | `{"repos": AFFECTED_REPOS, "entry_points": ENTRY_POINTS_BY_REPO}` |
| `spo:{repo}`（毎回行う） | — | `SPO(repo)` | — |
| `cross-spo` | 各 repo の `SPO-{CR}.md` | cross SPO（作らないときは無し） | `{"has_cross": HAS_CROSS, "keep_previous": 前回の cross SPO を外すかの答え}` |
| `review:…`（repo ごと、cross） | — | `SPO(repo)`（cross は cross SPO）とレビューファイル | — |
| `gate:Step A3` | — | 全 repo の `SPO(repo)`、cross SPO、レビューファイル | `changed`・`changed_files` |
| `hypotheses`（`begin` を付ける。書き換えたものだけ） | — | 仕上げ直す repo の `SPO(repo)` | `{"answer": 反映するかの答え, "repos": HYP_EDITED_REPOS, "finished": FINISHED_REPOS, "unreflected": {repo: 答えたときの finish-needed の {"adopted_runs", "docs_sha256"}}}` |
| `final:Step A3:…` | — | `review:…` と同じ | — |
| `crs-update`（`begin` を付ける。始めるときに CRS を写す） | — | CRS | spec-writer の報告の「削除した・追加した・書き換えた要素」 |

**取り消す範囲**（「## Resume Units」の決まり3）。「書き換わった」は、"## Specout Finish" の `REWRITTEN_SECTIONS` に LLM が書く欄（§2〜§4 等）が入っていること（スクリプトの欄だけなら取り消さない）。

| きっかけ | `--unit` | `--unit-prefix` | 退避するレビューファイル |
|---|---|---|---|
| Step A-Document で `spo:{repo}` が書き換わった | `cross-spo` `hypotheses` `crs-update` | `review:{その repo のレビューファイル}` `review:{cross のレビューファイル}` `gate:` `final:` | その repo と cross |
| 伝播の後の仕上げで `spo:{repo}` が書き換わった | `hypotheses` `crs-update` | `review:{その repo のレビューファイル}` `gate:` `final:` | その repo |
| `cross-spo` を始める | `cross-spo` `hypotheses` `crs-update` | `review:{cross のレビューファイル}` `gate:` `final:` | cross |
| Step 0.57 で `1` になった | `hypotheses` `crs-update` | `gate:` `final:` | — |

`STEP_A_DONE` = `ENTRY_ACTION` が `resume_gate` か、`gate:Step A3` が `done`（Step 0.57 の `1` で取り消した後は false）。true なら、Step A から Step A2 の手順2 までを行わない
（Step A2 のレビューループと Step A2-cross は、`STALE_REVIEWS` に当たるものだけ行う）。

## Step 0: Identify Affected Repositories

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Resolve Affected Repos" with:
  REPOS_KEYS: {REPOS_KEYS}, IS_MULTI: {IS_MULTI}, CR_PATH: {CR_PATH}, FILTER_BY_SPO: false
→ let `AFFECTED_REPOS`.
`HAS_CROSS` = `IS_MULTI`.
（本工程はこの時点で cross 成果物がまだ存在しないため、他工程のような「cross 成果物ファイルの
存在チェック」ではなく IS_MULTI による仮決定を用いる。Discovery 完了後、リポジトリ間の依存が
見つからなければ `## Step A-cross` の「リポジトリ間の依存が見つからなかった場合」の手順で
`HAS_CROSS = false` に降格する（人が前回の cross SPO をこのまま使うと答えた場合を除く）。xddp-common「## Resolve HAS_CROSS」の対象外 —
詳細は同プロシージャの「適用外」注記を参照）

続きからのとき、`SAVED_NOTES` の `cross-spo` に `has_cross` があれば、`HAS_CROSS` をその値で置き換える。

(REPOS: in xddp.config.md lists only repositories potentially affected by this CR.
Specout all of them to determine actual impact.)

## Step 0.5 (confirmation gate): Present scope to user

> Confirmation gate is executed before marking progress, to avoid polluting progress.md on cancellation.

単位 `scope`。`ENTRY_ACTION` が `resume`・`resume_gate` のときは、次のとおりにする（当たるものだけ。終わったら Step 0.55 へ進む）:
- `ENTRY_POINTS` が空で、`SAVED_NOTES` に `scope` がある: 下の確認と問いを行わず、`AFFECTED_REPOS`・`ENTRY_POINTS_BY_REPO` を残した値とする。
- `ENTRY_POINTS` が空でなく、`SAVED_NOTES` に `scope` がある: 下の確認（`AFFECTED_REPOS` は残した値を示す）と起点の問いを行い、指定された起点を、残した `entry_points` に repo ごとに足す（重複は除く）。`scope` を残し直す。
- `SAVED_NOTES` に `scope` が無く、`ENTRY_ACTION` = `resume_gate`（記録の無いゲート待ち）: 下の確認と問いを行わず、`AFFECTED_REPOS` は工程4a の進捗表の行（`cross` を除く。表が無ければ SPO がある repo）、
  `HAS_CROSS` は cross SPO があるか、`ENTRY_POINTS_BY_REPO` は空とする。
それ以外は下を行い、決まったら `scope` を `done --notes-stdin` で残す。

Tell the user:
> 以下のリポジトリを対象にスペックアウト（工程4a）を開始します:
> {AFFECTED_REPOS リスト（各行に - {repo名} を表示）}
> リポジトリ間連携: {HAS_CROSS ? "あり（cross/ 成果物を生成します）" : "なし（cross/ 生成なし）"}
>
> よろしければ「OK」と入力してください。対象リポジトリを変更する場合は指定してください。

Wait for user response. If the user specifies different repos, update `AFFECTED_REPOS` accordingly.

Let `ENTRY_POINTS_BY_REPO` = 各 repo に渡すエントリポイント集合のマップ。
- `IS_MULTI` = false、または `ENTRY_POINTS` が空の場合:
  全 repo に `ENTRY_POINTS` をそのまま割り当てる（`ENTRY_POINTS` が空なら空集合）。
- `IS_MULTI` = true かつ `ENTRY_POINTS` が非空の場合、追加で次を尋ねる:
  > 指定されたエントリポイント（{ENTRY_POINTS}）はどのリポジトリのものですか？
  > 「{repo名}: {シンボル} {シンボル}」の形式で指定してください。
  > 全リポジトリで共通の場合は「共通」と入力してください（各リポジトリで探索され、
  > 該当しないリポジトリでは未ヒット警告が出ます）。
  回答に従って `ENTRY_POINTS_BY_REPO` を構築する。「共通」と回答された場合、
  または回答が得られなかった場合は全 repo に `ENTRY_POINTS` を割り当てる。

## Step 0.55: Resolve Effective Specout Parameters

Read `~/.claude/skills/xddp-common/procedures/specout-doc-levels.md`, apply "## Specout Doc Levels" with:
  SPO_DETAIL: {STEP_SPO_DETAIL}, SPECOUT_DIAGRAM_LEVEL: {SPECOUT_DIAGRAM_LEVEL}, SPECOUT_SEQUENCE_LEVELS: {SPECOUT_SEQUENCE_LEVELS}
→ let `EFFECTIVE_DIAGRAM_LEVEL`, `EFFECTIVE_SEQUENCE_LEVELS`, `EFFECTIVE_SPO_DETAIL_LEVEL`.

Let `EFFECTIVE_MAX_WAVE_DEPTH` = `MAX_WAVE_DEPTH`（プロファイルに依らず、探索の深さは制限しない）
Let `EFFECTIVE_HIT_FILTER` = `SPECOUT_HIT_FILTER`
  （運用者が `off` を明示している場合にその意図を踏み越えて `conservative` を強制しない。既定値は `conservative` のため、既定構成では
  ノイズ削減が効く。プロファイルが変えるのは SPO 文書の記述量のみで、探索の深さ・ヒットフィルタはプロファイルに依らない）
Read `{WORKSPACE_ROOT}/xddp.config.md` and extract `FIX_STRATEGY.SPO`（default: `balanced`。プロファイルに依らない）
  → let `EFFECTIVE_FIX_STRATEGY_SPO` = that value
If `STEP_REVIEW_ROUNDS` is not empty:
  Read `{WORKSPACE_ROOT}/xddp.config.md` and extract `REVIEW_MAX_ROUNDS.SPO`（default: `3`）:
    If it is explicitly `0`: Let `EFFECTIVE_REVIEW_MAX_ROUNDS_SPO` = `0`
      （運用者が SPO レビューを明示的に無効化している場合はその意図を優先し、プロファイルの値で復活させない）
    Else: Let `EFFECTIVE_REVIEW_MAX_ROUNDS_SPO` = `STEP_REVIEW_ROUNDS`
Else:
  Read `{WORKSPACE_ROOT}/xddp.config.md` and extract `REVIEW_MAX_ROUNDS.SPO`（default: `3`）
    → let `EFFECTIVE_REVIEW_MAX_ROUNDS_SPO` = that value

Read `~/.claude/skills/xddp-common/procedures/ripple-engine-setup.md`, apply "## Ripple Engine Setup" with:
  SPECOUT_SLICE: {SPECOUT_SLICE}, SPECOUT_SLICE_PYTHON_BIN: {SPECOUT_SLICE_PYTHON_BIN}
→ let `SLICE_PY`, `PROBE_ENGINE`, `EFFECTIVE_SLICE_ENGINE`, `USE_PROBE_WARNING`, `FALLBACK_NOTE`, `FALLBACK_LOCK_NOTE`, `FALLBACK_FROM`,
`FALLBACK_TO`, `SETUP_ERROR`.
- `SETUP_ERROR` が空でない: `RIPPLE_UNAVAILABLE` = true。次（以下 `RIPPLE_UNAVAILABLE_MSG`）を人に示し、下の「履歴の残し方」で残して続ける（止めない）:
  > ⚠️ 判定エンジンの確認（probe）が失敗しました（{SETUP_ERROR}）。この実行では波紋調査を行わず、下調べ資料で SPO を仕上げます
  > （影響範囲は下調べで読んだ範囲に限られます）。環境を直した後の戻り方は、工程4a の最後（Step E）で示します。
- それ以外: `RIPPLE_UNAVAILABLE` = false。`STEP_A_DONE` が false なら、`AFFECTED_REPOS` の各 repo について、`{CR_PATH}/04_specout/{repo}/work/ripple-unavailable.json`
  があれば消す（Step A の状態テーブルより前に消す）。`FALLBACK_NOTE` が空でなければ、`FALLBACK_NOTE` と `FALLBACK_LOCK_NOTE`（空でなければ）を
  人に示し、下の「履歴の残し方」で残して続ける。

**履歴の残し方**（この SKILL で、自由文〔`SETUP_ERROR`・`FALLBACK_NOTE` 等〕を含む履歴を残すときはすべてこの形にする。文をシェルの引数に埋め込まない）:
```
PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_progress.py history-add --cr-path {CR_PATH} --step 4a --text-stdin <<'XDDP_HISTORY_EOF'
{残す文}
XDDP_HISTORY_EOF
```
残す文の文頭を `⚠️ 工程4a:` にしない（その形の行は工程の完了で消える）。

`RIPPLE_UNAVAILABLE` が true の実行では、`SLICE_PY`・`EFFECTIVE_SLICE_ENGINE` は空である。判定エンジンを使う処理（Ripple Engine Check・`extend`・
`callslot-candidates`・`probe`・`init`・波ループ・"## Ripple Run"）は、以下の各ステップの `RIPPLE_UNAVAILABLE` の扱いに従って行わない。
`EFFECTIVE_SLICE_ENGINE` は、Step A-Prelim 手順5 の "## Hypotheses Check"（一緒に直す候補の作成）、Step A-Seed（初回の調査を新しく作る repo）の
`seed-preview` と `init`、Step A-cross-propagate が作る調査の `init`（"## Ripple Run"）に渡す。既に状態ファイルがある調査の判定エンジンは state の `slice_engine` を正とする（"## Ripple Engine Check"）。

`specout_bfs.py init`（Step A-Seed で SKILL が実行する）では `EFFECTIVE_MAX_WAVE_DEPTH` / `EFFECTIVE_HIT_FILTER` /
`EFFECTIVE_SLICE_ENGINE` / `SPECOUT_WAVE_HIT_BUDGET` / `SPECOUT_LLM_HIT_BUDGET` / `SPECOUT_SLICE_H_AS` /
`SPECOUT_SLICE_IGNORE_CALLS` を使用する。これらは調査の `bfs-state.json` に保存され、以降の波ループで `specout_bfs.py search`・
`specout_slice.py` が読み込むため、`search`・`classify` には渡さない（再開を含むその調査の判定の単一情報源は state）。
波数上限だけは、設定で上げた値を Step A の「上限の更新」（`extend`）で state に反映する。

下調べ（Step A-Prelim）の調査範囲は CR プロファイルによらず同一である。下調べが書く資料の記載量は
`EFFECTIVE_DIAGRAM_LEVEL` / `EFFECTIVE_SEQUENCE_LEVELS` に従う。

## Step 0.57: Check Remaining Work（`STEP_A_DONE` = true のときだけ）

人のレビューに着いた後に、SPO に入っていない作業が残っていないかを確かめる。通すと決まるまで Step 0.6 へ進まない。`AFFECTED_REPOS` の各 repo について調べる:

**A. 波紋調査の残り**（`specout_bfs.py run-list`・`status --brief`・伝播の記録を読む。どれかに当たれば残りがある）:
- `work/no-ripple.json` が無く、初回の調査（`initial`）が `complete` でない（行が無い場合・`work/ripple-unavailable.json` がある場合を含む）
- 初回の調査が `complete` で `truncated_wave_limit_count` > 0、かつ `EFFECTIVE_MAX_WAVE_DEPTH` が `max_wave_depth` より大きい
- 「### 同じ呼び出し口の関数の調査」の対象の repo で、`callslot-seeds.json` の `pending` が true、または調査 `callslot` が `in-progress`・`not-started`、または `complete` で採用も取り消しもされていない（`adopted` が false で `unadopted_by` が空）
- `HAS_CROSS` と `SPECOUT_CROSS_PROPAGATE` が true で、この repo を消費 repo とする次のどちらかがある:
  - 伝播の記録の `running` の組
  - `cross-propagation-targets.json` の組のうち、「## Step A-cross-propagate」の冪等性ガードと連鎖ガードを通り（記録の無い組と `deferred` の組）、この repo の初回の調査が `complete` のもの（ここでは伝播の記録に書かない）

今の判定エンジンで進められない repo（`RIPPLE_UNAVAILABLE` = true、または当たった調査の `slice_engine` が `slice` で `PROBE_ENGINE` が `unavailable`）は A から除く。

**B. SPO への未反映:** Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-04-specout/scripts/specout_bfs.py finish-needed --repo-dir {CR_PATH}/04_specout/{repo}` の `needed` が true。
ただし、`reason_code` が `not-ok` で、`SAVED_NOTES` の `hypotheses` の `unreflected` にその repo があり、`adopted_runs`・`docs_sha256` がそこに残した値と同じなら除く（人が反映せずに進むと決めた repo）。

A・B のどちらにも当たる repo が無ければ、尋ねずに Step 0.6 へ進む。`ENTRY_POINTS` が空でなければ、当たる repo の有無によらず、尋ねずに `1` とする。それ以外は、まとめて1回だけ尋ねる（空の側の行は書かない）:
> SPO に入っていない作業が残っています。
> - 波紋調査が残っている: {repo と理由…}
> - 採用した調査・足した資料が SPO に入っていない: {repo と `finish-needed` の `reason`…}
>
> 1. 行う（SPO を仕上げ直し、もう一度人のレビューを行う。CRS の更新が済んでいれば、それもやり直す）
> 2. 行わずに続ける（影響範囲は今の SPO のまま。工程4a の完了後に `/xddp-investigate {CR}` で足せますが、CRS には自動では入りません）
> {下の条件に当たる repo があるときだけ} ⚠️ 「1」では {repo…} の下調べからやり直しになり、人が SPO・モジュール資料に加えた直しは消えます。

⚠️ の条件: A に当たり、初回の調査の行が無いか `not-started` で、`work/prelim-index.md` が無いか CRS より新しくない repo（Step A-Prelim の再利用の判定と同じ）。`ENTRY_POINTS` のために尋ねずに `1` とするときも、当たる repo があれば、この ⚠️ を示して続けるかを尋ねる（続けないなら停止する）。

- `1`: 記録の無いゲート待ちなら「## Resume Units」の決まり15 を行う（`scope`・`cross-spo` の値も残す）。「取り消す範囲」の表のとおり `drop` し、`ENTRY_ACTION` = `resume`、`STEP_A_DONE` = false とする。
  `RIPPLE_UNAVAILABLE` が false なら、A に当たった repo の `{CR_PATH}/04_specout/{repo}/work/ripple-unavailable.json` を消す。Step 0.6 へ進み、Step A から通す。
- `2`: 「📝 工程4a: SPO に入っていない作業を行わずに続けた（{今日の日付}。{repo と理由…}）」を、Step 0.55 の「履歴の残し方」で残す。`ripple-unavailable.json` は消さない。Step 0.6 へ進む。

## Step 0.6: Mark In-Progress

（`ENTRY_ACTION` = `resume_gate` なら、この Step は行わない）
Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 4a, STATE: 🔄 進行中,
  DETAIL_STEP: （`ENTRY_ACTION` = `start` の場合）`Step A: Discovery（探索）中` ／（`resume` の場合）`再開（{DONE_UNITS の最後} の次から）`。`DONE_UNITS` が空なら `再開`
If `IS_MULTI`, write a per-repo progress table for step 4a（同じ見出しの表が既にあれば、`start` のときはすべて取り除いてから 1 つだけ書き、`resume` のときは足さずに行の値だけを合わせる。表を重複させない）:
```markdown
## 工程4a スペックアウト進捗（リポジトリ別）
| リポジトリ | Discovery | Document | 完了日 |
|---|---|---|---|
{for each repo in AFFECTED_REPOS: | {repo} | ⏳ 未着手 | ⏳ 未着手 | - |}
{if HAS_CROSS: | cross | — | ⏳ 未着手 | - |}
```
Write back.

`ENTRY_ACTION` = `start` のときだけ:
Read `~/.claude/skills/xddp-common/procedures/snapshot-phase-baseline.md`, apply "## Snapshot Phase Baseline" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 4a

## Step A: Per-repo Specout — Discovery Phase

`STEP_A_DONE` = true なら、ここから Step A2 の手順2 までを行わず、Step A2 のレビューループへ進む。

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 4a, STATE: 🔄 進行中, DETAIL_STEP: `Step A: Discovery（探索）中`

波紋調査は1回＝1フォルダの独立した記録で、`{CR_PATH}/04_specout/{repo}/ripple/{調査}/` に置き、`ripple/runs.json`（スクリプトだけが
書く）に名前・由来・シード・採用の有無を記録する。SPO の波紋調査の欄は**採用した調査**を合わせて作る。工程4a は初回の調査
`initial`（`{CR_PATH}/04_specout/{repo}/ripple/initial/`。以下 `{R0}`）を作り、完了したら採用する。

For each `{repo}` in `AFFECTED_REPOS`, run via Bash:
  `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-04-specout/scripts/specout_bfs.py run-list --repo-dir {CR_PATH}/04_specout/{repo}`
→ `runs` のうち `run` が `initial` の要素（以下「初回の調査の行」）とその `state` を得る（スクリプトが見つからない場合は setup.sh 実行を
案内して停止。実行時エラーの場合は stderr を表示して停止）。初回の調査の行の `state` が `in-progress`・`complete` なら、Run via Bash:
  `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-04-specout/scripts/specout_bfs.py status --path {R0}/work/bfs-state.json --brief`
→ 出力 JSON を以下の判定エンジンの照合・上限の更新・状態テーブル・件数一致検証で使う（`state`/`wave_write_complete`/`max_wave_depth`/
`truncated_wave_limit_count`/`slice_engine`）。

**判定エンジンを確認できない実行（`RIPPLE_UNAVAILABLE` = true）:** 下の判定エンジンの照合と上限の更新を行わない。
- 初回の調査の行が `in-progress` の repo: `ENGINE_UNAVAILABLE_REPOS` に入れ、状態テーブルの処理を飛ばし、波ループに入れない
  （「**波ループ終了後**」の扱いで、止めずに Step A-Document へ進む）。
- `complete` で `truncated_wave_limit_count` > 0 かつ `EFFECTIVE_MAX_WAVE_DEPTH` が `max_wave_depth` より大きい repo: 上限を更新せず `complete` のまま扱い、
  「{repo}: 判定エンジンを確認できないため、波数上限の更新を見送りました（環境を直して再実行すると更新します）」と伝える。

**判定エンジンの照合（`RIPPLE_UNAVAILABLE` = false のとき）:** この実行で初回の調査の探索を進める repo（`in-progress` の repo と、`complete` で `truncated_wave_limit_count` > 0
かつ `EFFECTIVE_MAX_WAVE_DEPTH` が `max_wave_depth` より大きい repo）について、
Read `~/.claude/skills/xddp-common/procedures/ripple-engine-check.md`, apply "## Ripple Engine Check" with:
  CR: {CR}, CR_PATH: {CR_PATH}, repo: {repo}, run: initial, RUN_DIR: {R0}, STATE_SLICE_ENGINE: {slice_engine},
  PROBE_ENGINE: {PROBE_ENGINE}, RERUN_COMMAND: `/xddp-04-specout {CR}`, TODAY: {TODAY}
`switched` の repo は `SWITCHED_REPOS` に {repo} と `SWITCHED_WAVE` を記録する。`blocked` の repo は `ENGINE_BLOCKED_REPOS` に入れ、上限の更新と
状態テーブルの処理を飛ばし、波ループに入れない（「**波ループ終了後**」の扱いで、止めずに Step A-Document へ進む）。

**上限の更新（`RIPPLE_UNAVAILABLE` = false のとき。状態テーブルの前。状態によらない）:** 初回の調査に状態ファイルがある repo のうち `ENGINE_BLOCKED_REPOS` に入っていない
ものについて:
- `status --brief` の `max_wave_depth` より `EFFECTIVE_MAX_WAVE_DEPTH` が大きい repo: Run via Bash:
  `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-04-specout/scripts/specout_bfs.py extend --path {R0}/work/bfs-state.json --max-wave {EFFECTIVE_MAX_WAVE_DEPTH} --today {TODAY}`
  If it errors: display stderr and stop.
  stdout の `state` を、以降の状態テーブルの判定に使う（`status --brief` を取り直さない）。
  `restored_count` > 0 なら、人へ「{repo}: 波数上限を {M} → {N} に上げ、打ち切った {restored_count} 件から探索を続けます」と
  伝える。それ以外は「{repo}: 波数上限を {M} → {N} に更新しました」と伝える（M は `status --brief` の `max_wave_depth`）。
- `EFFECTIVE_MAX_WAVE_DEPTH` が `max_wave_depth` より小さい repo: 「{repo}: 設定の波数上限 {N} は、この CR の探索で使っている
  {M} より小さいため、{M} のまま続けます」と伝える（state の値を使う）。

| 初回の調査の行（`state`） | 対応 |
|---|---|
| 行が無く、`work/no-ripple.json` がある | 初回の調査を作らないと人が決めた repo。Step A-Prelim・discovery-setup・Step A-Seed・波ループをスキップし、Step A-Document へ進む（下調べの資料・台帳・人が直した SPO を消さない） |
| 行が無いか `not-started` で、`work/ripple-unavailable.json` がある | 判定エンジンを確認できなかった前の実行で、初回の調査を作らなかった repo（`RIPPLE_UNAVAILABLE` = true の実行だけで当たる。false の実行では Step 0.55 で印を消してある）。`work/no-ripple.json` の行と同じく Step A-Prelim・discovery-setup・Step A-Seed・波ループをスキップし、Step A-Document へ進む（下調べの資料・台帳・人が直した SPO を消さない） |
| 行が無い、または `not-started` | Step A-Prelim → discovery-setup → Step A-Seed（`run-add`・`init` を含む）を実行してから波ループに入る |
| `missing` | 「{repo} の初回の調査の状態ファイルがありません。`specout_bfs.py run-remove --repo-dir {CR_PATH}/04_specout/{repo} --run initial --today {TODAY}` で取り除いてから `/xddp-04-specout {CR}` を再実行してください（下調べ資料と候補表は残り、シード確認から再開します）」と伝えて停止する |
| `in-progress` | 波ループが中断している（上限の更新で `in-progress` に戻った repo を含む）。Step A-Prelim・discovery-setup・Step A-Seed はスキップし、波ループを `search` から再開する（Visited/Frontier は bfs-state.json から自動復元される） |
| `complete` | Discovery 済み。下記「**初回の調査の出力と採用**」の対象かを確かめて、Document フェーズへ進む |

（`work/no-ripple.json` の行、`work/ripple-unavailable.json` の行の順に、行が無い場合・`not-started` の他の行より先に判定する。）

**件数一致検証:** 初回の調査に状態ファイルがある repo（この実行の前から状態ファイルがあった repo）について、
Read `~/.claude/skills/xddp-common/procedures/ripple-count-check.md`, apply "## Ripple Count Check" with:
  CR: {CR}, CR_PATH: {CR_PATH}, repo: {repo}, run: initial, RUN_DIR: {R0}, RERUN_COMMAND: `/xddp-04-specout {CR}`, TODAY: {TODAY},
  WAVE_WRITE_COMPLETE: {`status --brief` の `wave_write_complete`}
（状態ファイルが無い repo は、波ループで `complete` になったときに検証される）

`{R0}/work/bfs-state.md` は bfs-state.json から自動生成される人可読ビューであり、直接参照・編集しない。

---

**Step A-Prelim: 下調べ（初回のみ）**

初回の調査の行が無いか `not-started` で、`{CR_PATH}/04_specout/{repo}/work/no-ripple.json`・`work/ripple-unavailable.json` のどちらも**存在しない** `{repo}` のみを対象とする
（以下「setup 対象 repo」。Step A-Prelim・discovery-setup・Step A-Seed で同じ集合を使う）。
初回の調査が `in-progress`・`complete` の repo は Step A-Prelim・discovery-setup・Step A-Seed のいずれも行わない
（`specout_bfs.py init` は state 既存時に異常終了する）。
`work/no-ripple.json`・`work/ripple-unavailable.json` がある repo は Step A-Prelim・discovery-setup・Step A-Seed・波ループのいずれも行わず、Step A-Document へ進む。
setup 対象 repo が無ければ、Step A-Prelim・discovery-setup・Step A-Seed を飛ばして「### 波ループ」へ進む。

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 4a, STATE: 🔄 進行中, DETAIL_STEP: `Step A-Prelim: 下調べ中`

For each setup 対象 repo:
  Let `MODULE_CATALOG_FILE[{repo}]` = `{DOCS}/{repo}/module-catalog.md`（存在しなければ空文字列）。
  Let `CRS_FILE` = `{CR_PATH}/03_change-requirements/CRS-{CR}.md`。
  下調べの再利用を判定する（「新しい」はファイルの更新時刻で比較する。例: Bash `test {A} -nt {B}`）:
  - `{CR_PATH}/04_specout/{repo}/work/prelim-index.md` が存在し、かつ `CRS_FILE` より新しい → 下調べを再利用する
    （起動対象に加えない）。`PRELIM_INDEX_FILE[{repo}]` = そのパス。
  - それ以外 → 前回の残骸のうち存在するものを削除して、起動対象に加える:
    `{CR_PATH}/04_specout/{repo}/` 配下の `SPO-{CR}.md`、`modules/`、`work/prelim-index.md`、`work/observation-memo.md`、
    `work/documented-files.md`、`work/module-assignments.json`、`work/seed-candidates.md`、`work/seed-unsupported.json`、
    `work/prelim-gap-reviewed.md`、`work/module-drafts/`、`work/assemble-inputs.json`、`work/doc-entry-points.json`、
    `work/specout-finish.json`、`work/callslot-candidates.md`、`work/callslot-candidates.json`、`work/callslot-seeds.json`、
    `SPO-{CR}-hypotheses.md`、`work/hypotheses/`
    （前回の追加下調べの「関係なし」の判断・途中で止まった下書き・前回の入力の指紋とエントリポイントの累積・同じ呼び出し口の
    関数の選択・影響仮説を、新しい下調べに持ち越さないため）

0. setup 対象の全 repo（下調べを再利用と判定した repo を含む）について Run via Bash（下調べと手順5 の仮説の確認・Step A-Seed のやり直しが使う）:
   `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/impact_hypotheses.py usecases --docs {DOCS} --latest-specs {XDDP_DIR}/latest-specs --out {CR_PATH}/04_specout/{repo}/work/usecases.md`
   exit 0 なら `USE_CASES_FILE[repo]` = `{CR_PATH}/04_specout/{repo}/work/usecases.md`、それ以外はその repo の `USE_CASES_FILE[repo]` を空にし、stderr を表示して続ける。
1. 起動対象の全 repo について Run via Bash:
   `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_metrics.py phase-start --cr-path {CR_PATH} --step 4a-prelim-{repo}`
   （計測の step 名は repo ごとに分ける。並列起動で開始マーカーが衝突しないようにするため。失敗しても続行し、stderr を表示する）
2. 起動対象の全 repo について Agent `xddp-specout-prelim-agent` を起動する（`IS_MULTI` = true なら並列起動）:

Use the **Agent tool** with `subagent_type=xddp-specout-prelim-agent` and pass:
```
CR_NUMBER: {CR}
REPO_NAME: {repo}
REPO_PATH: {REPOS_MAP[repo]}
CRS_FILE: {CR_PATH}/03_change-requirements/CRS-{CR}.md
BASELINE_SPECS_DIR: {DOCS}/{repo}/specs/
CROSS_SPECS_DIR: {DOCS}/cross/specs/
LATEST_SPECS_DIR: {XDDP_DIR}/latest-specs/{repo}/
DOCS: {DOCS}
MODULE_CATALOG_FILE: {MODULE_CATALOG_FILE[repo]}
ENTRY_POINTS: {ENTRY_POINTS_BY_REPO[repo]}
SUMMARY_TEMPLATE: ~/.claude/skills/xddp-04-specout/templates/04_specout-summary-template.md
MODULE_TEMPLATE: ~/.claude/skills/xddp-04-specout/templates/04_specout-module-template.md
INDEX_TEMPLATE: ~/.claude/skills/xddp-04-specout/templates/04_specout-prelim-index-template.md
LEDGER_TEMPLATE: ~/.claude/skills/xddp-04-specout/templates/04_specout-documented-files-template.md
OUTPUT_DIR: {CR_PATH}/04_specout/{repo}/
TODAY: {TODAY}
EXCLUDE_PATTERNS: {EXCLUDE_PATTERNS}
INCLUDE_EXTENSIONS: {INCLUDE_EXTENSIONS}
SPECOUT_MAX_FILES_PER_MODULE: {SPECOUT_MAX_FILES_PER_MODULE}
SPECOUT_DIAGRAM_LEVEL: {EFFECTIVE_DIAGRAM_LEVEL}
SPECOUT_SEQUENCE_LEVELS: {EFFECTIVE_SEQUENCE_LEVELS}
USE_CASES_FILE: {USE_CASES_FILE[repo]}
KNOWLEDGE_DIR: {DOCS}/{repo}/knowledge/code-knowledge
HYPOTHESES_TEMPLATE: ~/.claude/skills/xddp-04-specout/templates/04_specout-hypotheses-template.md
```

3. 各 repo のエージェントが戻ったら Run via Bash（失敗しても続行し、stderr を表示する）:
   `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_metrics.py record --cr-path {CR_PATH} --step 4a-prelim-{repo} --event phase_complete --target {repo}`
4. 起動対象の全 repo について（再利用と判定した repo には適用しない）:
   - `{CR_PATH}/04_specout/{repo}/work/prelim-index.md` があれば `PRELIM_INDEX_FILE[{repo}]` = そのパス。
   - 無ければ（下調べの失敗）、上記の残骸のうち存在するものを削除し、当該 repo を `PRELIM_FAILED_REPOS` に加えて
     setup 対象から外す（discovery-setup・Step A-Seed・波ループの対象にしない。下調べは母体調査の本体であり、下調べの無い repo は
     SPO の資料を持てないため）。エージェントの返答を保持する（「**波ループ終了後**」で提示する）。他の repo は続ける。
5. **仮説の確認:**
   `{OUT}` = `{CR_PATH}/04_specout/{repo}`、`{HW}` = `{OUT}/work/hypotheses`、`PY` = `$(command -v python3 || command -v python)`。
   `PRELIM_FAILED_REPOS` を除く setup 対象の全 repo（再利用と判定した repo を含む）について、`HYP_NOTES[repo]` を空で始める
   （Step A-Seed の提示に使う。(1) の判定より前に空にする）。
   (1) 対象の判定: `PRELIM_FAILED_REPOS` を除く setup 対象 repo（再利用と判定した repo を含む）のうち、
       次の「仮説の確認の対象の条件」に当てはまる repo を、先にすべて決める（以下の (2) で `{HW}/` を消すので、消す前に決める）。
       **仮説の確認の対象の条件**（Step A-Seed の「編集した」の経路も同じ条件を使う）:
       - `{OUT}/SPO-{CR}-hypotheses.md` がある: `{HW}/check.json` が無い、または `{OUT}/work/prelim-index.md`・
         `{OUT}/SPO-{CR}-hypotheses.md` のどちらかより古い。
       - `{OUT}/SPO-{CR}-hypotheses.md` が無い: `{HW}/` のディレクトリがある、または `HYP_NOTES[repo]` に
         「影響仮説のファイルが無い」の行が無い（人が影響仮説のファイルを消した場合に、古い結果を消して案内を出すため）。
   (2) 判定した各 repo について「仮説の確認の手順」を行う。
   **仮説の確認の手順**（repo 1つについて。Step A-Seed のやり直しからも呼ぶ）:
   - `HYP_NOTES[repo]` を空にする。
   - Read `~/.claude/skills/xddp-common/procedures/hypotheses-check.md`, apply "## Hypotheses Check" with:
       CR: {CR}, CR_PATH: {CR_PATH}, repo: {repo}, REPOS_MAP: {REPOS_MAP}, DOCS: {DOCS}, EXCLUDE_PATTERNS: {EXCLUDE_PATTERNS},
       INCLUDE_EXTENSIONS: {INCLUDE_EXTENSIONS}, SLICE_PY: {SLICE_PY}, EFFECTIVE_SLICE_ENGINE: {EFFECTIVE_SLICE_ENGINE},
       SPECOUT_SLICE_H_AS: {SPECOUT_SLICE_H_AS}, DESIGN_COCHANGE_MIN_FIELDS: {DESIGN_COCHANGE_MIN_FIELDS},
       DESIGN_COCHANGE_MAX_DEPTH: {DESIGN_COCHANGE_MAX_DEPTH}, FALLBACK_FROM: {FALLBACK_FROM}, FALLBACK_TO: {FALLBACK_TO},
       FIELDTRACE_UNAVAILABLE: {RIPPLE_UNAVAILABLE}
     → let `HYP_STATUS`, `CHECK_EXIT`, `CHECK_CMD`, `HYP_CHECK_NOTES`, `COCHANGE_DIGEST`, `ERROR_TEXT`。
     `HYP_CHECK_NOTES` を `HYP_NOTES[repo]` に足す。
   - `no_file`: `HYP_NOTES[repo]` に「影響仮説のファイルが無い。下調べからやり直すには `{OUT}/work/prelim-index.md` を消して `/xddp-04-specout {CR}` を再実行する」を足す。
   - `format_error`: ほかに何もしない（人が Step A-Seed で直す）。
   - `error`: `ERROR_TEXT` を表示して停止する。
   - `checked`:
     - `CHECK_EXIT` = 3（不足あり）: Agent `xddp-specout-prelim-agent` を1回起動する（下の入力）。返答が `OK:` で始まらなければ `HYP_NOTES[repo]` に返答を足す。
       続けて Run via Bash: `CHECK_CMD --metrics {CR_PATH}/metrics.jsonl --repo {repo} --cr {CR} --today {TODAY}`。
     - `CHECK_EXIT` = 0（不足なし）: Run via Bash: `CHECK_CMD --metrics {CR_PATH}/metrics.jsonl --repo {repo} --cr {CR} --today {TODAY}`
       （metrics の行を repo ごとに1行にするため最後の check にだけ `--metrics` を付ける。同じ CR・repo の行は `check` が置き換える）。
     - `--metrics` を付けた check の exit 1（書式の誤り）: `HYP_NOTES[repo]` に stderr を足す（人が Step A-Seed で直す）。その他の exit 非0: stderr を表示して停止する。
     - 最後の check が exit 3 なら、`HYP_NOTES[repo]` に「機械検査で残った不足があります（`{HW}/digest.md` の「残った不足」）」を足す。

      Use the **Agent tool** with `subagent_type=xddp-specout-prelim-agent` and pass:
      ```
      CR_NUMBER: {CR}
      REPO_NAME: {repo}
      REPO_PATH: {REPOS_MAP[repo]}
      CRS_FILE: {CR_PATH}/03_change-requirements/CRS-{CR}.md
      OUTPUT_DIR: {OUT}/
      TODAY: {TODAY}
      EXCLUDE_PATTERNS: {EXCLUDE_PATTERNS}
      INCLUDE_EXTENSIONS: {INCLUDE_EXTENSIONS}
      USE_CASES_FILE: {USE_CASES_FILE[repo]}
      KNOWLEDGE_DIR: {DOCS}/{repo}/knowledge/code-knowledge
      HYPOTHESES_TEMPLATE: ~/.claude/skills/xddp-04-specout/templates/04_specout-hypotheses-template.md
      PRELIM_MODE: hypotheses
      HYPOTHESIS_TARGETS_FILE: {HW}/check.json
      COCHANGE_DIGEST: {COCHANGE_DIGEST}
      ```

**Setup: discovery-setup（シード候補表の作成・初回のみ）**

setup 対象 repo ごとに、起動の要否と `APPEND_ONLY` を決める
（`{CR_PATH}/04_specout/{repo}/work/` を `{WORK}` と略記する。「新しい」「古い」はファイルの更新時刻で比較する）:
- `{WORK}/seed-candidates.md` が無い、または `{WORK}/prelim-index.md` より古い
  → 起動する（`APPEND_ONLY` = `false`。候補表を新規に作る）。
- `{WORK}/seed-candidates.md` があり、`{WORK}/prelim-index.md` より新しい（シード確認で中断した後の再実行）:
  - `ENTRY_POINTS_BY_REPO[repo]` が空 → 起動しない（人が編集した候補表をそのまま使う）。
  - 空でない → `APPEND_ONLY` = `true` で起動する（エージェントは既存の行を変更せず、指定されたエントリポイント由来の行だけを追記する）。

`IS_MULTI` = true（マルチリポジトリ）の場合は起動する repo を Agent ツールで**並列呼び出し**する
（各 repo は独立した出力ディレクトリを持つため並列実行可能）。
`IS_MULTI` = false（シングルリポジトリ）の場合は順次でよい。

For each `{repo}` to launch:

Use the **Agent tool** with `subagent_type=xddp-specout-agent` and pass:
```
CR_NUMBER: {CR}
REPO_NAME: {repo}
REPO_PATH: {REPOS_MAP[repo]}
CRS_FILE: {CR_PATH}/03_change-requirements/CRS-{CR}.md
BASELINE_SPECS_DIR: {DOCS}/{repo}/specs/
CROSS_SPECS_DIR: {DOCS}/cross/specs/
ENTRY_POINTS: {ENTRY_POINTS_BY_REPO[repo]}
PRELIM_INDEX_FILE: {PRELIM_INDEX_FILE[repo]}
SEED_CANDIDATES_TEMPLATE: ~/.claude/skills/xddp-04-specout/templates/04_specout-seed-candidates-template.md
APPEND_ONLY: {true|false}
OUTPUT_DIR: {CR_PATH}/04_specout/{repo}/
TODAY: {TODAY}
EXCLUDE_PATTERNS: {EXCLUDE_PATTERNS}
INCLUDE_EXTENSIONS: {INCLUDE_EXTENSIONS}
```

`APPEND_ONLY` = `true` で起動した repo について、エージェントが「引数で指定されたが候補表で除外済みのシンボル」を返した場合は、
`EXCLUDED_ENTRY_POINTS[{repo}]` として保持する（Step A-Seed の提示に使う）。

全 setup 呼び出しの完了を待ってから Step A-Seed へ進む。

**Step A-Seed: シード確認と探索状態の初期化（初回のみ）**

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 4a, STATE: 🔄 進行中, DETAIL_STEP: `Step A-Seed: シード確認中`

**判定エンジンを確認できない実行（`RIPPLE_UNAVAILABLE` = true）:** 人が影響仮説と候補表を見る関門は残し（影響仮説の直し・「波紋調査なし」の
指示はそのまま受け付ける）、以下の手順を次のとおり変える。
- 手順1: `callslot-candidates` を実行しない（`CALLSLOT[{repo}]` は候補0件として扱う）。`seed-preview` は `--slice-engine rule` で実行する。
- 手順2: `GATE` = `SPECOUT_SEED_GATE`（`adopted_count` = 0・`all_adopted_noisy_or_over_budget` の条件は当てはめない）。
- 提示: 先頭に `RIPPLE_UNAVAILABLE_MSG` を再掲する。波紋調査を行う前提の文は、消さずに次のとおり言い換えて出す:

  | 提示・問いの文 | この実行で出す文 |
  |---|---|
  | 候補表の見出しの「波紋調査: 行う（既定）」（`NO_RIPPLE_REPOS` に入っていない repo） | 「波紋調査: この実行では行えない（判定エンジンを確認できず）」 |
  | 警告の「予算超過＝1波の予算を超えるため、第0波で丸ごと打ち切られる」 | 「予算超過＝1波の予算を超えるため、波紋調査を行うときに第0波で丸ごと打ち切られる」 |
  | `over_budget` の「`予算超過` の候補は、波紋調査で丸ごと打ち切られます」 | 「`予算超過` の候補は、波紋調査を行うときに丸ごと打ち切られます」 |
  | `adopted_count` = 0 の「⚠️ 採用された候補がありません。候補を追加してください」 | 「ℹ️ 採用された候補がありません。この実行ではこのまま確定できます（環境を直して波紋調査を行うときは候補が要ります）」 |
  | `all_adopted_noisy` = true の「⚠️ 採用した候補の全件がヒット過多です。…候補を見直してください」 | 「ℹ️ 採用した候補の全件がヒット過多です。環境を直して波紋調査を行うときは、候補を見直してください」 |
  | `all_adopted_noisy_or_over_budget` = true の「⚠️ 採用した候補の全件がヒット過多か予算超過です。…」 | 「ℹ️ 採用した候補の全件がヒット過多か予算超過です。環境を直して波紋調査を行うときは、候補を見直すか、シンボルを分けてください」 |
  | 前の調査 `callslot` の「この実行で続けて、完了したら採用します」 | 「判定エンジンを確認できないため、この実行では続けません（環境を直して再実行すると続けます）」 |
  | 問いの「波紋調査（シードからの機械的な調査）は既定で行います。行わない repo は「`{repo}`: 波紋調査なし」と指示してください（…）」 | 「この実行では波紋調査（シードからの機械的な調査）を行えません（判定エンジンを確認できないため）。候補表の編集は、環境を直して再実行したときの波紋調査に使います。環境を直した後も波紋調査を行わない repo は「`{repo}`: 波紋調査なし」と指示してください（下調べ資料で工程4a を完了します。影響範囲は下調べで読んだ範囲に限られます）」 |
  | 選択肢の「**確定** → 「行う」の repo は採用した候補で波紋調査を開始し、…」 | 「**確定** → 下調べ資料で SPO を仕上げます（波紋調査はこの実行では行えません）」 |
  | 選択肢の「**中断する** → 波紋調査を始めずに中断します（…）」 | 「**中断する** → SPO を仕上げずに中断します（`/xddp-04-specout {CR}` で、この確認から再開します）」 |

  同じ呼び出し口の関数の 🔗 の節・選ぶ問い・`SPECOUT_SEED_GATE` = false のときの ℹ️ は、`CALLSLOT[{repo}].candidate_count` が0なので出ない。
- 「確定」: 「採用が0件の repo は確定させない」を当てはめない（0件でも確定できる）。`callslot-choose`（`--revalidate`）を実行しない。
- `SPECOUT_SEED_GATE` = false: `callslot-choose`（`--revalidate --no-start`）を実行しない（`callslot-seeds.json` は前の記録のまま残す）。
- 手順3 を行わず、代わりに印を書く。書く時点は、`GATE` = true なら「確定」の後（`NO_RIPPLE_REPOS` の `no-ripple.json` を書いた後）、`GATE` = false なら提示の後。
  `NO_RIPPLE_REPOS` に入っていない全 setup 対象 repo について、Write ツールで `{CR_PATH}/04_specout/{repo}/work/ripple-unavailable.json` に
  `{"cr": "{CR}", "repo": "{repo}", "date": "{TODAY}", "error": "{SETUP_ERROR の1行目}"}` を書く（`run-add`・`probe`・`init` を行わない）。
  `NO_RIPPLE_REPOS` の repo は `no-ripple.json` を書き、`work/ripple-unavailable.json` があれば消す（人の判断を優先する）。
  印を書いたら「### 波ループ」へ進む（印のある repo は波ループに入らない）。

For each setup 対象 repo（discovery-setup を起動しなかった repo を含む）:
0. `{CR_PATH}/04_specout/{repo}/work/seed-candidates.md` が無い場合、または `APPEND_ONLY` = `false` で起動した repo に
   `{CR_PATH}/04_specout/{repo}/work/seed-input.json` が無い場合（discovery-setup の失敗）: stderr・エージェントの返答を提示し、
   当該 repo を setup 対象から外す（以降の手順・波ループの対象にしない）。`SEED_FAILED_REPOS` に加え、
   波ループ終了後に失敗した repo として提示する。
1. Run via Bash（同じ呼び出し口の関数。`{WORK}` = `{CR_PATH}/04_specout/{repo}/work`。`RIPPLE_UNAVAILABLE` = true なら実行しない）:
   ```
   "{SLICE_PY}" ~/.claude/skills/xddp-04-specout/scripts/specout_slice.py callslot-candidates --engine {EFFECTIVE_SLICE_ENGINE} \
     --seed-candidates {WORK}/seed-candidates.md --repo-path {REPOS_MAP[repo]} \
     --exclude "{EXCLUDE_PATTERNS}" --include-ext "{INCLUDE_EXTENSIONS}" --slice-h-as {SPECOUT_SLICE_H_AS} \
     --max-per-field {SPECOUT_CALLSLOT_MAX_PER_FIELD} --cr {CR} --repo {repo} \
     --list-out {WORK}/callslot-candidates.md --json-out {WORK}/callslot-candidates.json
   ```
   → stdout の JSON を `CALLSLOT[{repo}]` とする（`candidate_count`・`recommended`・`over_limit`・`groups`〔鍵ごとの `seed`・
   `field`・`type`・`seed_sites`・`call_sites`・`call_site_count`・`candidates`〔`symbol`・`sites`・`type`・`recommended`・
   `shared_names`・`body_found`〕・`omitted_count`〕・`list_file`）。候補表は変わらない。exit 1 は、続く `seed-preview` の exit 1 の
   「候補表のパス」の場合と同じに扱う。exit 5 は stderr を表示して停止する。その他の実行時エラーは stderr を表示して停止する。
   続けて Run via Bash（ヒット数の試算）:
   ```
   PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-04-specout/scripts/specout_bfs.py seed-preview \
     --seed-candidates {CR_PATH}/04_specout/{repo}/work/seed-candidates.md --repo-path {REPOS_MAP[repo]} \
     --exclude "{EXCLUDE_PATTERNS}" --include-ext "{INCLUDE_EXTENSIONS}" \
     --backend {SPECOUT_BACKEND_OVERRIDES.get(repo, SPECOUT_BACKEND)} \
     --hit-filter {EFFECTIVE_HIT_FILTER} --max-files-per-module {SPECOUT_MAX_FILES_PER_MODULE} \
     --wave-hit-budget {SPECOUT_WAVE_HIT_BUDGET} --slice-engine {`RIPPLE_UNAVAILABLE` = true なら rule、それ以外は EFFECTIVE_SLICE_ENGINE} \
     --slice-h-as {SPECOUT_SLICE_H_AS} \
     --ledger {CR_PATH}/04_specout/{repo}/work/documented-files.md
   ```
   → 候補表の「ヒット（ファイル数）」「警告」列と、表の直前の注記行（採用シンボルの合計ヒット数）が更新され、stdout の JSON から
   `adopted_count` / `zero_hit` / `zero_after_filter` / `noisy` / `all_adopted_noisy` / `over_budget` /
   `all_adopted_noisy_or_over_budget` / `adopted_total_hits` / `over_budget_total` / `prelim_module_count` /
   `prelim_file_count` を得る。
   スクリプトが見つからない場合は setup.sh の実行を案内して停止する。
   exit 1 の場合は stderr を提示し、stderr が示す原因ファイルのパスで分ける:
   - 候補表のパス: 「`{CR_PATH}/04_specout/{repo}/work/seed-candidates.md` を修正してから『再試算』と答えてください」と依頼して待つ
     （SKILL が指示を Edit した直後に起きた場合も同じ。SKILL 自身が修正してもよい）。応答を受けたら手順1 を再実行する。
   - 台帳のパス: 候補表の修正では解消しないため、次を案内して待つ:
     > `{CR_PATH}/04_specout/{repo}/work/documented-files.md` を修正して『再試算』と答えるか、
     > `{CR_PATH}/04_specout/{repo}/work/prelim-index.md` と `{CR_PATH}/04_specout/{repo}/work/seed-candidates.md` を削除して
     > `/xddp-04-specout {CR}` を再実行してください（下調べからやり直します。候補表の編集内容は失われます）。
     `prelim-index.md` だけを削除するよう案内しないこと（候補表が残っていると下調べが再起動されない）。
   - どちらのパスも示されない: stderr を提示して停止する。
   その他の実行時エラーは stderr を表示して停止する。
2. `GATE`（`RIPPLE_UNAVAILABLE` = true なら `SPECOUT_SEED_GATE` の値だけで決める）= `SPECOUT_SEED_GATE` が `true`、またはいずれかの repo（`NO_RIPPLE_REPOS` に入っていない repo。初回の提示では空）で
   `adopted_count` = 0 または `all_adopted_noisy_or_over_budget` = true。
   `NO_RIPPLE_REPOS`（波紋調査を行わないと人が指示した repo）は空で始める。

全 setup 対象 repo 分をまとめて提示する（repo ごとに。候補表を Read して転記する）。`RIPPLE_UNAVAILABLE` = true なら、先頭に `RIPPLE_UNAVAILABLE_MSG` を再掲し、
上の「判定エンジンを確認できない実行」の言い換えで出す。`RIPPLE_UNAVAILABLE` = false で `FALLBACK_NOTE` が空でなければ、先頭に `FALLBACK_NOTE` と
`FALLBACK_LOCK_NOTE`（空でなければ）を再掲する（手順3 の `init` で判定エンジンが調査に固定される前に気付けるようにする。直す場合は「中断する」を選び、
パスを直して再実行する）。repo ごとに、候補表の前に影響仮説を示す
（本文は `{CR_PATH}/04_specout/{repo}/work/hypotheses/digest.md`〔Step A-Prelim 手順5 の「仮説の確認の手順」の check の `--digest-out`〕をそのまま転記し、件数・行を自分で数えたり選んだりしない）:
> 🧭 **{repo} の影響仮説**（`{CR_PATH}/04_specout/{repo}/SPO-{CR}-hypotheses.md`）
> {`digest.md` があればその内容の転記}
> {`digest.md` に関係ありで資料の無い使う側があれば: 資料にする場合は、工程4a の後に `/xddp-investigate {CR} document --repo {repo} {パス…}`}
> {`HYP_NOTES[repo]` が空でなければ: ⚠️ {各要素}}

> 📋 **{repo} の波紋調査シード候補**（波紋調査: {`NO_RIPPLE_REPOS` に入っていれば「行わない（人の指示）」、それ以外は「行う（既定）」}）
> 下調べ資料: `{CR_PATH}/04_specout/{repo}/SPO-{CR}.md`{`modules/` があれば「・`{CR_PATH}/04_specout/{repo}/modules/`」}（{prelim_module_count} モジュール・{prelim_file_count} ファイル）
> {候補表の「## 候補」の転記（表の直前の注記行を含む）}
> {「## 解決できなかった ENTRY_POINT」「## 識別子を特定できなかった振る舞い」にデータ行があれば転記}
> {`EXCLUDED_ENTRY_POINTS[{repo}]` の各要素について: 引数で指定された `{シンボル}` は候補表で除外されています（除外理由: {除外理由}）。採用する場合は採否を ☑ にしてください}
> {警告があれば: 未ヒット＝CRS の識別子の誤字・旧名称の可能性／フィルタ後0件＝`SPECOUT_HIT_FILTER` の設定を確認／ヒット過多＝一般語の疑い／予算超過＝1波の予算を超えるため、第0波で丸ごと打ち切られる。C++ のメソッド・メンバー変数なら `名前[CLASS:クラス名]`（名前空間をまたいで同じ名前のクラスがあれば `名前[CLASS:名前空間::クラス名]`。名前空間は内側の部分だけでもよい。名前空間に属さないクラスは `名前[CLASS:::クラス名]`）の形で追加すると、波紋調査の判定でそのクラス（とその派生・基底の virtual）に絞れます（`seed-preview` の試算と1波の予算の消費は、クラスで絞る前の件数です）}
> {`over_budget` が非空の場合: `予算超過` の候補は、波紋調査で丸ごと打ち切られます}
> {`adopted_count` = 0 の場合: ⚠️ 採用された候補がありません。候補を追加してください}
> {`all_adopted_noisy` = true の場合: ⚠️ 採用した候補の全件がヒット過多です。変更対象を特定できていない可能性が高いため、候補を見直してください}
> {`all_adopted_noisy` = false で `all_adopted_noisy_or_over_budget` = true の場合: ⚠️ 採用した候補の全件がヒット過多か予算超過です。予算超過の候補は波紋調査の第0波で丸ごと打ち切られるため、変更対象を追えない可能性があります。候補を見直すか、シンボルを分けて実行してください}
> {`NO_RIPPLE_REPOS` に入っておらず、`CALLSLOT[{repo}].candidate_count` > 0 の場合:
> 🔗 **同じ呼び出し口の関数**（今回の扱い: `CALLSLOT_CHOICE[{repo}]`）
> 採用したシードは、関数ポインタの欄に登録されています。同じ欄に登録される別の関数（同じ呼び出し口の関数）は、シードと同じ箇所から
> 呼ばれるため、シードと同じ変更が要ることがあります。呼び出しが関数ポインタ経由のため、波紋調査ではシードから届きません。
> 例: `ops_a->on_connect = a_on_connect;` と `ops_b->on_connect = b_on_connect;` があり、`(*ops->on_connect)(ops);` で呼ばれる場合、
> シード `a_on_connect` に対して `b_on_connect` が同じ呼び出し口の関数です（登録する側の関数は含みません）。
> {`groups` の要素ごとに:
>  `{seed}` — 欄 `{type があれば「{type}.」}{field}`（{candidate_count} 件・おすすめ {recommended_count} 件）
>  - シードの登録: `{パス}:{行}` `{行の本文}`（`seed_sites` の各要素）
>  - 呼び出し口: `{パス}:{行}` `{行の本文}`（`call_sites` の各要素。`call_site_count` が多ければ「ほか N 箇所」。0件なら「呼び出し口を見つけられず（マクロ・別の名前の経由等）」）
>  - おすすめ（☆）: `{symbol}`（シードと共有する名前: `{shared_names}`）を列挙し、最初の3件は登録の行 `{sites[0] のパス}:{行}` `{行の本文}` も示す
>    （おすすめで調べると、SPO の仕上げで、これらの関数を直接参照するファイルも追加下調べの対象になり、上限 `SPECOUT_MAX_AFFECTED_FILES` の累計に数えます）
>  - その他: `{symbol}` を列挙し、`type` が null なら「（型未確認）」、`body_found` が false なら「（本体を確認できず）」を添える
>    （`omitted_count` > 0 なら「ほか {omitted_count} 件」）}
> {`over_limit` の各要素: 欄 `{field}`（シード `{seed}`。{candidate_count} 件・おすすめ相当 {recommended_count} 件）は件数が多いため、おすすめにしていません}
> 全量: `{list_file}`}
> {`run-list --repo-dir {CR_PATH}/04_specout/{repo}` に調査 `callslot` の行がある場合（初回の調査をやり直した場合等。候補の有無・`SPECOUT_SEED_GATE` によらない）:
> ℹ️ 前の調査 `callslot`（状態: {state}・採用: {adopted の有無}）があります。{`state` が `in-progress`・`not-started`、または `complete` で `adopted` が false かつ `unadopted_by` が空なら「この実行で続けて、完了したら採用します」}{`SPECOUT_SEED_GATE` = true で `CALLSLOT[{repo}].candidate_count` > 0 の場合だけ「今回『行う』と答えると作り直します」}。外す場合は `/xddp-investigate {CR} remove --name callslot --repo {repo}`（状態によらず外せます。採用済みなら `unadopt` でも外せます）。}

`CALLSLOT_CHOICE[{repo}]`（提示の「今回の扱い」）は、`{WORK}/callslot-seeds.json` があり `pending` が true なら「行う（{`choice` が
`recommended` なら「おすすめ」、`selected` なら「選択」}: {`symbols` をカンマ区切り}）」、それ以外は「行わない」とする
（記録は `callslot-choose` だけが書く。人が答えるたびに書き直される）。

`over_budget_total` = true の repo は、候補表の注記行（採用シンボルの合計ヒット数と分割実行の案内）を必ず提示文に含める
（`GATE` = false で確認を待たない場合も含める）。

モジュール数・ファイル数は手順1 の stdout の `prelim_module_count`・`prelim_file_count` を使う（自分で数えない）。

`GATE` = true の場合、次を尋ねて待つ:
> 各 repo の候補表 `{CR_PATH}/04_specout/{repo}/work/seed-candidates.md` の「採否」列を編集するか、
> 「`{repo}`: `X` を除外（理由）、`Y` を追加」の形で指示してください。
> 波紋調査（シードからの機械的な調査）は既定で行います。行わない repo は「`{repo}`: 波紋調査なし」と指示してください
> （その repo は下調べ資料で工程4a を完了します。影響範囲は下調べで読んだ範囲に限られます）。
> 影響仮説の判定を直す場合は「`{repo}`: 仮説 `H-n` は関係あり（理由）」／「`{repo}`: 仮説 `H-n` は関係なし（理由）」、
> 仮説を足す場合は「`{repo}`: 仮説を追加: `{使う側}` — {内容}（`F-n`）」と指示してください。
> - **確定** → 「行う」の repo は採用した候補で波紋調査を開始し、「行わない」の repo は下調べ資料で SPO を仕上げます
> - **編集した／指示した** → ヒット数を再試算して再提示します
> - **中断する** → 波紋調査を始めずに中断します（`/xddp-04-specout {CR}` で、この確認から再開します）
> {`SPECOUT_SEED_GATE` = true で、`CALLSLOT[{repo}].candidate_count` > 0 の repo（`NO_RIPPLE_REPOS` を除く）がある場合:
> 同じ呼び出し口の関数がある repo は、調べるかを選んでください（既定は行わない）:
> 「`{repo}`: 同じ呼び出し口の関数: おすすめで行う」（☆ の {`recommended` の件数} 件）／「`{repo}`: 同じ呼び出し口の関数: `X`, `Y` で行う」／「`{repo}`: 同じ呼び出し口の関数: 行わない」
> （判断できない場合は「行わない」か「おすすめで行う」を選んでください。行う場合は初回の波紋調査とは別の調査 `callslot` として調べ、
> 後から `/xddp-investigate {CR} unadopt --name callslot --repo {repo}` で SPO から外せます。中断して再実行した場合は、この選択から再開します）}

- 指示で答えた場合: SKILL が候補表を Edit する（除外＝採否 ☐＋除外理由、追加＝行を追加し由来 `人が追加`・採否 ☑）。
  「`{repo}`: 波紋調査なし」は `NO_RIPPLE_REPOS` に {repo} を加え、「`{repo}`: 波紋調査あり」は `NO_RIPPLE_REPOS` から外す
  （どちらも候補表は変えない）。
  「`{repo}`: 同じ呼び出し口の関数: …」（`SPECOUT_SEED_GATE` = true の場合だけ受け付ける）は Run via Bash（候補表は変えない）:
  `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-04-specout/scripts/specout_slice.py callslot-choose --candidates-json {WORK}/callslot-candidates.json --choice {none|recommended|selected} [--symbols '{X},{Y}'] --today {TODAY} --out {WORK}/callslot-seeds.json`
  （「行わない」＝`none`、「おすすめで行う」＝`recommended`、「`X`, `Y` で行う」＝
  `selected --symbols 'X,Y'`〔候補の表記のまま。`[FILE:…]` を含む〕）。exit 1（候補に無い名前・おすすめが0件）は stderr を示して
  聞き直す。手順1 へ戻る。
  影響仮説の指示（`{CR_PATH}/04_specout/{repo}/SPO-{CR}-hypotheses.md` がある repo だけ受け付ける。無ければその旨を伝えて聞き直す）:
  - 「仮説 `H-n` は関係あり／関係なし（理由）」: SKILL が影響仮説のファイルの `H-n` の行の「判定」をその値に、「根拠」を `人の判断: {理由}（{TODAY}）` に Edit する。
  - 「仮説を追加: `{使う側}` — {内容}（`F-n`）」: SKILL が「## 使う側の仮説」の表の末尾に1行足す（仮説ID は既存の最大＋1、事実ID `F-n`、
    使う側 `` `{使う側}` ``、仮説 {内容}、由来 `人が追加`、判定 `未確認`、根拠 空）。`F-n` が「## 変わる事実」に無ければ聞き直す。
  どちらの後も、その repo で Step A-Prelim 手順5 の「仮説の確認の手順」を行う。手順1 へ戻る（再提示）。
- 「編集した」と答えた場合: setup 対象 repo（`PRELIM_FAILED_REPOS` を除く）のうち、Step A-Prelim 手順5 の
  「仮説の確認の対象の条件」に当てはまる repo を先にすべて決め、それぞれで「仮説の確認の手順」を行う。手順1 へ戻る。
- 「確定」の場合（`RIPPLE_UNAVAILABLE` = true なら、採用0件の判定と `callslot-choose` を上の「判定エンジンを確認できない実行」のとおり変える）: 手順1 を全 setup 対象 repo について再実行し、最新の候補表で判定する。
  採用が0件の repo（`NO_RIPPLE_REPOS` に入っていない repo に限る）が残っている場合は確定させず、その repo の候補の追加か
  「波紋調査なし」を求めて再度尋ねる（`init` は起点なしでは開始できない）。0件の repo が無ければ:
  - `NO_RIPPLE_REPOS` に入っていない各 repo について、同じ呼び出し口の関数の選択を今の候補で検証し直す。
    `SPECOUT_SEED_GATE` = true なら Run via Bash:
    `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-04-specout/scripts/specout_slice.py callslot-choose --revalidate --candidates-json {WORK}/callslot-candidates.json --today {TODAY} --out {WORK}/callslot-seeds.json`
    （`pending` は変わらない。このセッションで人が「行う」と答えた repo だけが調査を作る）。`SPECOUT_SEED_GATE` = false なら
    下記「`SPECOUT_SEED_GATE` = false の場合」の `--no-start` つきのコマンドを実行する。
    stdout の `downgraded` が true なら「{repo}: 候補が無くなった（または {`missing`} が候補でなくなった）ため、同じ呼び出し口の関数は
    行わないにしました」と伝える。exit 1 は stderr を表示して停止する。`NO_RIPPLE_REPOS` の repo は実行しない（記録しない）。
  - `NO_RIPPLE_REPOS` の各 repo について、Write ツールで `{CR_PATH}/04_specout/{repo}/work/no-ripple.json` に
    `{"cr": "{CR}", "repo": "{repo}", "decided": "{TODAY}"}` を書く（初回の波紋調査を作らないと人が決めたことの唯一の記録。
    状態テーブル・Step A-cross-propagate・Step E と、SPO の「波紋調査なし」の文言〔スクリプト〕が同じ印で判定する）。
    `NO_RIPPLE_REPOS` が空でなければ、次を伝える:
    > ℹ️ {repo…} は波紋調査を行わず、下調べ資料で SPO を仕上げます。工程4a の完了前に考えを変える場合は、
    > `{CR_PATH}/04_specout/{repo}/work/no-ripple.json` を削除して `/xddp-04-specout {CR}` を再実行すると、シード確認から再開します
    > （工程4b で CRS が更新された後に削除すると、下調べからやり直しになります）。工程4a の完了後に影響を調べる場合は、
    > `/xddp-investigate {CR} ripple --adopt --repo {repo} {シンボル…}` で波紋調査を足せます。
  - 手順3 へ進む。
- 「中断する」: Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
    CR_PATH: {CR_PATH}, STEP_NUM: 4a, STATE: ⏸ 中断, DETAIL_STEP: `Step A-Seed: シード確認で中断`,
    NEXT_COMMAND: `/xddp-04-specout {CR}`
  下調べ資料のパス（各 repo の `SPO-{CR}.md`・`modules/`）を示し、次を案内して終了する（工程4b へ進まない）:
  > `/xddp-04-specout {CR}` を再実行すると、下調べ資料と候補表をそのまま使ってシード確認から再開します
  > （エントリポイントを引数で指定した場合は候補表に追記されます）。
- `GATE` = false の場合（`RIPPLE_UNAVAILABLE` = true なら、提示の後に手順3 の代わりに印を書く）: 提示のみで手順3 へ進み、全 setup 対象 repo で波紋調査を行う（`NO_RIPPLE_REPOS` は空のまま。
  「中断する」は選べない）。手順3 の前に、下記「`SPECOUT_SEED_GATE` = false の場合」のコマンドを全 setup 対象 repo について実行する。

`SPECOUT_SEED_GATE` = false の場合（`GATE` = false の経路と、採用0件等で `GATE` = true になった場合の両方。`RIPPLE_UNAVAILABLE` = true の実行では行わない）は、同じ呼び出し口の関数の
選択肢を尋ねず、手順3 の前に `NO_RIPPLE_REPOS` に入っていない repo ごとに Run via Bash:
`PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-04-specout/scripts/specout_slice.py callslot-choose --revalidate --no-start --candidates-json {WORK}/callslot-candidates.json --today {TODAY} --out {WORK}/callslot-seeds.json`
（記録が無ければ「行わない」で作る。前の記録は選択を残したまま `pending` だけを外す。新しく調査を作らない。exit 1 は stderr を表示して
停止する）。`CALLSLOT[{repo}].candidate_count` > 0 の repo は、提示に次を添える:
> ℹ️ 同じ呼び出し口の関数の調査は、ここでは新しく選べません（`SPECOUT_SEED_GATE: false`。途中で止まった調査 `callslot` があれば続けます）。
> 新しく調べる場合は工程4a の後に `/xddp-investigate {CR} ripple --adopt --repo {repo} {シンボル…}` を実行してください
> （候補の全量: `{list_file}`）。

3. `NO_RIPPLE_REPOS` に入っていない全 setup 対象 repo について（`NO_RIPPLE_REPOS` の repo には手順3 を行わない。`RIPPLE_UNAVAILABLE` = true なら手順3 を行わず、上の「判定エンジンを確認できない実行」のとおり印を書く）:
   - 初回の調査の行が無い場合: `{R0}/`（`{CR_PATH}/04_specout/{repo}/ripple/initial/`）・`{CR_PATH}/04_specout/{repo}/SPO-{CR}-funcmap.md` の
     いずれかが残っていれば削除し、その旨を1行で通知する（記録の無い調査のディレクトリと funcmap は前回の残骸であり、状態と整合しない。
     funcmap は SPO の仕上げで作り直される）。続けて Run via Bash:
     `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-04-specout/scripts/specout_bfs.py run-add --repo-dir {CR_PATH}/04_specout/{repo} --run initial --origin specout --today {TODAY}`
     （If it errors: display stderr and stop.）
   - 初回の調査の行が `not-started` の場合: `{R0}/discovery-log.md`・`{R0}/work/waves/` が残っていれば削除する。
   続けて、判定エンジンの設定をファイルに書く（警告文・正規表現の自由文をシェルの引数で渡さないため）:
   - Run via Bash: `"{SLICE_PY}" ~/.claude/skills/xddp-04-specout/scripts/specout_slice.py probe --out {R0}/work/slice-probe.json`
     （If it errors: display stderr and stop.）
   - `SPECOUT_SLICE_IGNORE_CALLS` の値を Write ツールで `{R0}/work/slice-ignore-calls.txt` に1行で書く
     （値が空なら空のファイル。値の前後の空白・引用符はそのまま書く）。
   続けて Run via Bash:
   ```
   PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-04-specout/scripts/specout_bfs.py init \
     --path {R0}/work/bfs-state.json --repo-path {REPOS_MAP[repo]} \
     --discovery-log {R0}/discovery-log.md \
     --seed-candidates {CR_PATH}/04_specout/{repo}/work/seed-candidates.md \
     --unsupported-patterns {CR_PATH}/04_specout/{repo}/work/seed-unsupported.json \
     --today {TODAY} --cr {CR} --repo {repo} \
     --exclude "{EXCLUDE_PATTERNS}" --include-ext "{INCLUDE_EXTENSIONS}" --max-wave {EFFECTIVE_MAX_WAVE_DEPTH} \
     --max-files-per-module {SPECOUT_MAX_FILES_PER_MODULE} \
     --backend {SPECOUT_BACKEND_OVERRIDES.get(repo, SPECOUT_BACKEND)} --hit-filter {EFFECTIVE_HIT_FILTER} \
     --scope-summary-file {CR_PATH}/04_specout/{repo}/work/_scope-summary.md \
     --wave-hit-budget {SPECOUT_WAVE_HIT_BUDGET} --llm-hit-budget {SPECOUT_LLM_HIT_BUDGET} \
     --slice-engine {EFFECTIVE_SLICE_ENGINE} --probe-file {R0}/work/slice-probe.json \
     --slice-ignore-calls-file {R0}/work/slice-ignore-calls.txt --slice-h-as {SPECOUT_SLICE_H_AS} \
     [--use-probe-warning] [--module-catalog {MODULE_CATALOG_FILE[repo]}]
   ```
   `--use-probe-warning` は `USE_PROBE_WARNING` が true の場合のみ渡す（discovery-log の「## 探索設定」に判定エンジンの警告が残る）。
   `--module-catalog` は `MODULE_CATALOG_FILE[{repo}]` が空でない場合のみ渡す。`--symbols` と `--entry-point-symbols` は渡さない
   （初期シンボル・由来テーブルは候補表から作られる）。`EFFECTIVE_SLICE_ENGINE` が `slice` の場合、`init` は初期シンボルに
   「シード要約の取り込み待ち」の印を付け、波ループ a の `search` が exit 6 で取り込みを求める。
   `init` が exit 1 で止まった場合（影響なしとみなす呼び出しの正規表現が不正等）は stderr を表示して停止する。
   スクリプトが見つからない場合は setup.sh の実行を案内して停止する。実行時エラーは stderr を表示して停止する。

（`SPECOUT_BACKEND` は Discovery BFS の参照解決バックエンド。repo 単位上書き `SPECOUT_BACKEND.{repo}` があれば
`SPECOUT_BACKEND_OVERRIDES` 経由で当該 repo 値へ解決し、無ければグローバル `SPECOUT_BACKEND`（既定 `auto`）を使う。
既定 `auto` は識別子索引 `index`（索引で引けないシンボルは rg があれば rg・無ければ grep に委譲）。`grep`/`rg` を明示すると
索引を使わない。それ以外の値は未実装のため grep へフォールバックする。
discovery-setup・document フェーズは `init` を実行しないため、この値は Step A-Seed の `seed-preview`・`init` にのみ渡す。）

（`SPECOUT_HIT_FILTER` は Discovery BFS の保守的ヒット事前フィルタ（既定 `conservative`／`off`）。
`SPECOUT_BACKEND` と同様、Step A-Seed の `seed-preview`・`init` にのみ渡す。）

（`SPECOUT_SLICE_H_AS` は `.h` の解析言語（既定 `auto`）。Step A-Seed の `seed-preview`・`init` と、Step A-Prelim 手順5 の "## Hypotheses Check" に渡す。
`seed-preview` は `name[CLASS:X]` の候補を検索する C++ のファイルの範囲を決めるのに使う。）

（`--module-catalog` を渡すと、Wave 0 の `commit-wave` 時にモジュール優先度の算出と以後の波での frontier の振り分けを
スクリプトが行う。`MODULE_CATALOG_FILE` が空の場合は、確定ファイルの近く〔同じ・親・子のディレクトリ〕を先に探し、遠いものは後の波に回す。後の波に回したまま打ち切りに達したものは打ち切りの記録に残る。）

### クロスリポジトリ伝播の調査の再開（`IS_MULTI` = true で `{CR_PATH}/04_specout/cross/work/cross-propagation-log.json` がある場合のみ）

前回の実行で作ったクロスリポジトリ伝播の調査（伝播の記録で `status` = `running` の組）を、ここで完了・採用させる。
`RIPPLE_UNAVAILABLE` = true なら本節を行わず、`running` の組があれば「⚠️ 判定エンジンを確認できないため、クロスリポジトリ伝播の調査の再開を見送りました
（伝播の記録は `running` のまま残り、環境を直して再実行すると再開します）」と伝える。
1. 「## Step A-cross-propagate」の「**照合**」を行う。
2. 伝播の記録の `running` の組の `run`（調査の名前）を、消費 repo（組の `repo`）ごとに重複を除いて集める（`run-list` の `state` が
   `in-progress`・`not-started`・`complete` の調査。採用の有無によらない。採用済みで記録だけが `running` のまま止まった組も含める）。
   1件も無ければ本節を終える。
3. `REPO_RUNS[repo]` = 各調査について {run, origin: `cross-propagation`, symbols: 空, meta_file: 空, entry_identity: `name-only`,
   adopt: true, adopted_by: `cross-propagation`, RERUN_COMMAND: `/xddp-04-specout {CR}`} のリスト。
   Read `~/.claude/skills/xddp-common/procedures/ripple-run.md`, apply "## Ripple Run" with:
     CR: {CR}, CR_PATH: {CR_PATH}, REPO_RUNS: {REPO_RUNS}, REPOS_MAP: {REPOS_MAP}, SLICE_PY: {SLICE_PY}, PROBE_ENGINE: {PROBE_ENGINE},
     EFFECTIVE_SLICE_ENGINE: {EFFECTIVE_SLICE_ENGINE}, USE_PROBE_WARNING: {USE_PROBE_WARNING}, TODAY: {TODAY},
     設定（EXCLUDE_PATTERNS, INCLUDE_EXTENSIONS, MAX_WAVE_DEPTH: {EFFECTIVE_MAX_WAVE_DEPTH}, SPECOUT_MAX_FILES_PER_MODULE, SPECOUT_BACKEND,
     SPECOUT_BACKEND_OVERRIDES, SPECOUT_HIT_FILTER: {EFFECTIVE_HIT_FILTER}, SPECOUT_WAVE_HIT_BUDGET, SPECOUT_LLM_HIT_BUDGET,
     SPECOUT_SLICE_IGNORE_CALLS, SPECOUT_SLICE_H_AS, SPECOUT_MAX_AFFECTED_FILES, SPECOUT_CLASSIFY_CHUNK_SIZE, SPECOUT_CLASSIFY_PARALLEL, DOCS）
4. `DONE` に入った調査の組（`run` がその名前の要素）の `status` を `propagated` にして伝播の記録を書き戻す。`FAILED` の調査は組を
   `running` のまま残す（次の `/xddp-04-specout {CR}` で同じ調査を再開する）。採用した調査は、Step A-Document で SPO に入る。

### 波ループ

Let `ACTIVE_RUNS` = `AFFECTED_REPOS` のうち、上表の判定または Step A-Seed の `init` により初回の調査が `in-progress` になった repo
（`ENGINE_BLOCKED_REPOS`・`ENGINE_UNAVAILABLE_REPOS`、`work/no-ripple.json`・`work/ripple-unavailable.json` がある repo、`PRELIM_FAILED_REPOS`・`SEED_FAILED_REPOS` は含めない。
`RIPPLE_UNAVAILABLE` = true の実行では空になる）→
{run: `initial`, RUN_DIR: {R0}, RERUN_COMMAND: `/xddp-04-specout {CR}`}。
`ACTIVE_RUNS` が空でなければ、Read `~/.claude/skills/xddp-common/procedures/ripple-wave-loop.md`, apply "## Ripple Wave Loop" with:
  CR: {CR}, CR_PATH: {CR_PATH}, ACTIVE_RUNS: {ACTIVE_RUNS}, REPOS_MAP: {REPOS_MAP}, SLICE_PY: {SLICE_PY}, PROBE_ENGINE: {PROBE_ENGINE},
  EXCLUDE_PATTERNS: {EXCLUDE_PATTERNS}, INCLUDE_EXTENSIONS: {INCLUDE_EXTENSIONS},
  SPECOUT_CLASSIFY_CHUNK_SIZE: {SPECOUT_CLASSIFY_CHUNK_SIZE}, SPECOUT_CLASSIFY_PARALLEL: {SPECOUT_CLASSIFY_PARALLEL},
  SEED_GATE_DONE: true, TODAY: {TODAY}
→ let `COMPLETED`, `SEED_SUMMARY_FAILED`, `WAVE_FAILED`, `ZERO_SEED`.

**初回の調査の出力と採用:** 次の repo（`INITIAL_DONE_REPOS`）について、
Read `~/.claude/skills/xddp-common/procedures/ripple-run-outputs.md`, apply "## Ripple Run Outputs" with:
  CR: {CR}, CR_PATH: {CR_PATH}, repo: {repo}, run: initial, SPECOUT_MAX_AFFECTED_FILES: {SPECOUT_MAX_AFFECTED_FILES}, ONLY_SUMMARY: false
を適用し、続けて Run via Bash:
  `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-04-specout/scripts/specout_bfs.py run-adopt --repo-dir {CR_PATH}/04_specout/{repo} --run initial --by specout --today {TODAY}`
  （If it errors: display stderr and stop.）
- この実行の波ループで `COMPLETED` に入った repo。
- Step A の開始時に初回の調査が `complete` で、採用されておらず（`adopted` が false）、一度も取り消されていない（`unadopted_by` が空）
  repo（出力・採用の前に止まった repo）。人が取り消した repo（`unadopted_by` がある）は採用し直さない。
続けて、`INITIAL_DONE_REPOS` のうち `{CR_PATH}/04_specout/{repo}/work/seed-candidates.md` が存在する repo に限り、下調べとシード確認の
計測を記録する（ベストエフォート。失敗しても続行し、stderr を表示する）。Run via Bash:
```
PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-04-specout/scripts/specout_bfs.py prelim-metrics \
  --path {R0}/work/bfs-state.json --seed-candidates {CR_PATH}/04_specout/{repo}/work/seed-candidates.md \
  [--ledger {CR_PATH}/04_specout/{repo}/work/documented-files.md] \
  [--callslot-file {CR_PATH}/04_specout/{repo}/work/callslot-seeds.json] --seed-gate {SPECOUT_SEED_GATE}
```
`--ledger`・`--callslot-file` はそのファイルが存在する場合のみ渡す。同じ調査で2回目以降に記録しようとした場合は、スクリプトが追記をスキップする
（stdout の `skipped`）。

**波ループ終了後:**
`ENGINE_FAILED_REPOS` = `SEED_SUMMARY_FAILED`・`WAVE_FAILED` のうち `engine` が true の repo（判定エンジンが使えないための失敗）。
`ENGINE_INCOMPLETE_REPOS` = `ENGINE_BLOCKED_REPOS`・`ENGINE_UNAVAILABLE_REPOS`・`ENGINE_FAILED_REPOS` の和（初回の調査が途中のまま、
止めずに下調べ資料と他に採用した調査で SPO を仕上げる repo）。
per-repo progress table を更新する:
- 初回の調査が `complete` の repo: `| {repo} | ✅ 完了 | ⏳ 未着手 | - |`
- `work/no-ripple.json` がある repo: `| {repo} | ⏭️ 初回なし（人の判断） | ⏳ 未着手 | - |`
- `work/ripple-unavailable.json` がある repo: `| {repo} | ⚠️ 初回なし（判定エンジンを確認できず） | ⏳ 未着手 | - |`
- `ENGINE_INCOMPLETE_REPOS` の repo: `| {repo} | ⚠️ 波紋調査が途中（判定エンジンが使えない） | ⏳ 未着手 | - |`

`ENGINE_INCOMPLETE_REPOS` の案内（止めない。原因で分ける）:
- `ENGINE_BLOCKED_REPOS`・`ENGINE_FAILED_REPOS`（判定エンジンが使えない。"## Ripple Wave Loop" が提示した案内を含む）: 「{repo…} の初回の波紋調査は
  途中のまま、下調べ資料で SPO を仕上げます」と、"## Ripple Engine Check" の「### 提示文」の選択肢1・3の案内を再掲する（選択肢3 の
  `{REDO_TEXT}` は、repo ごとに初回の調査 `initial` で Read `~/.claude/skills/xddp-common/procedures/ripple-redo.md`, apply "## Ripple Redo"
  〔`REASON: same-seeds`, `ENGINE_OFF: true`〕を適用して得る）。
- `ENGINE_UNAVAILABLE_REPOS`（判定エンジンの確認そのものが失敗）: 「⚠️ 判定エンジンの確認が失敗したため（{SETUP_ERROR}）、{repo…} の初回の波紋調査（途中）を
  続けられませんでした。下調べ資料で SPO を仕上げます。環境を直して `/xddp-04-specout {CR}` を再実行すると、波ループの途中から続けます」。
- どちらも、Step 0.55 の「履歴の残し方」で「初回の波紋調査が途中のまま SPO を仕上げた（{repo…}。判定エンジンが使えない: {原因の1行目}）。
  環境を直して /xddp-04-specout {CR} を再実行すると波ループの途中から続く（工程4b の CRS の更新までやり直す）」を残す。

次の停止の条件を、上から順に確かめる（どれかに当たれば、Step A-Document 以降へ進まずに停止する。`ENGINE_INCOMPLETE_REPOS` だけなら停止しない）:
- `SEED_SUMMARY_FAILED`・`WAVE_FAILED` のうち `engine` が false のもの（"## Ripple Wave Loop" の「### 波ループ終了後」が案内を提示済み）があれば、
  "## Progress Update" を CR_PATH: {CR_PATH}, STEP_NUM: 4a, STATE: 🔄 進行中,
  DETAIL_STEP: `Step A: 波紋調査の途中で停止（{repo をカンマ区切り}）` で適用し、停止する
  （`complete` になった他の repo の探索状態は保持され、再実行でそれらの波ループは再実行されない）。
- `PRELIM_FAILED_REPOS`（Step A-Prelim 手順4 で外した repo。下調べが完了しなかった repo）があれば、その一覧と
  下調べのエージェントの返答を提示し、`/xddp-04-specout {CR}` を再実行するよう案内して停止する（再実行で下調べからやり直す）。
- `SEED_FAILED_REPOS`（Step A-Seed 手順0 で外した repo。候補表が作られなかった repo）があれば、その一覧と
  discovery-setup の返答を提示し、`/xddp-04-specout {CR}` を再実行するよう案内して停止する（初回の調査が無いため、再実行で
  Step A-Prelim から始まる。下調べ資料は再利用される）。
- `ZERO_SEED` が空でなければ、"## Progress Update" を CR_PATH: {CR_PATH}, STEP_NUM: 4a, STATE: 🔄 進行中,
  DETAIL_STEP: `Step A: 投入シンボル0件のため停止（{ZERO_SEED の repo をカンマ区切り}）` で適用し、
  "## Ripple Wave Loop" が提示した案内を再掲して停止する（シードのない repo の SPO は作れないため）。

### 同じ呼び出し口の関数の調査

上の停止のどれにも当たらなかった場合だけ行う（停止した場合は行わない）。以下 `{O}` = `{CR_PATH}/04_specout/{repo}`。
`RIPPLE_UNAVAILABLE` = true なら本節全体を行わない（前の実行で初回の調査が `complete`・採用済みの repo も含む。`callslot-seeds.json` の `pending` は
変えないので、環境を直して再実行すると続く）。下の「対象」に当たる repo があれば「⚠️ 判定エンジンを確認できないため、{repo…} の同じ呼び出し口の関数の
調査を見送りました」と伝える。

対象: `{O}/work/callslot-seeds.json` があり、初回の調査（`initial`）が `complete` で採用済み（`run-list` の `adopted` が true）で、
`{O}/work/no-ripple.json`・`{O}/work/ripple-unavailable.json` が無い repo。対象が無ければ本節を終える。

repo ごとに Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-04-specout/scripts/specout_bfs.py run-list --repo-dir {O}`
（exit 非0 は stderr を表示して停止する）→ 調査 `callslot` の行。`callslot-seeds.json` の `pending` と合わせて決める:
- `pending` が true（人がシード確認で「行う」と答え、まだ調査を作っていない）:
  - `callslot` の行があれば（前の選択で作った調査。状態・採用によらない）、Run via Bash:
    `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-04-specout/scripts/specout_bfs.py run-remove --repo-dir {O} --run callslot --today {TODAY}`
    で取り除き、「{repo}: 前の調査 `callslot` を取り除き、今回の選択で作り直します」と伝える（exit 非0 は stderr を表示し、当該 repo を飛ばす）。
  - Write ツールで `{O}/ripple/callslot/meta.json` に
    `{"approach": null, "reason": "同じ呼び出し口の関数（{シードと欄の組。例: bgp_zebra_connected・rip_zebra_connected の欄 zebra_connected}）", "seeds": [{symbols}], "entry_identity": "resolved"}`
    を書く（`symbols` は `callslot-seeds.json` の `symbols`。シードと欄の組は `{O}/work/callslot-candidates.json` の `groups` から、選んだ関数を含む鍵の `seed`・`field` を書く）。
    続けて Run via Bash:
    `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-04-specout/scripts/specout_bfs.py run-add --repo-dir {O} --run callslot --origin callslot --today {TODAY} --meta-file {O}/ripple/callslot/meta.json`
    （exit 1 は stderr を表示し、当該 repo を飛ばす）。成功したら Run via Bash:
    `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-04-specout/scripts/specout_slice.py callslot-choose --mark-started --out {O}/work/callslot-seeds.json`
    （調査は `not-started` で記録にあり、"## Ripple Run" はシンボルを行の `seeds` から取って初期化する）。
- `pending` が false:
  - `callslot` の行の `state` が `in-progress`・`not-started` → 続ける（行の `unadopted_by` が空でなければ、下の `REPO_RUNS[repo]` の `adopt` を
    false にする。人・工程5 が取り消した調査を採用し直さない）。
  - `complete` で `adopted` が false、かつ `unadopted_by` が空 → 出力と採用だけを行う。
  - それ以外（行が無い・採用済み・人が取り消した・取り除いた）→ 何もしない（人が `/xddp-investigate` で取り消した・取り除いた
    `callslot` を作り直さず、採用し直さない）。

続ける・作った repo があれば、`REPO_RUNS[repo]` = [{run: `callslot`, origin: `callslot`, symbols: 空, meta_file: `{O}/ripple/callslot/meta.json`,
entry_identity: `resolved`, adopt: true, adopted_by: `human`, RERUN_COMMAND: `/xddp-04-specout {CR}`}] として、
Read `~/.claude/skills/xddp-common/procedures/ripple-run.md`, apply "## Ripple Run" with:
  CR: {CR}, CR_PATH: {CR_PATH}, REPO_RUNS: {REPO_RUNS}, REPOS_MAP: {REPOS_MAP}, SLICE_PY: {SLICE_PY}, PROBE_ENGINE: {PROBE_ENGINE},
  EFFECTIVE_SLICE_ENGINE: {EFFECTIVE_SLICE_ENGINE}, USE_PROBE_WARNING: {USE_PROBE_WARNING}, TODAY: {TODAY},
  設定（EXCLUDE_PATTERNS, INCLUDE_EXTENSIONS, MAX_WAVE_DEPTH: {SPECOUT_CALLSLOT_MAX_WAVE_DEPTH}, SPECOUT_MAX_FILES_PER_MODULE, SPECOUT_BACKEND,
  SPECOUT_BACKEND_OVERRIDES, SPECOUT_HIT_FILTER: {EFFECTIVE_HIT_FILTER}, SPECOUT_WAVE_HIT_BUDGET, SPECOUT_LLM_HIT_BUDGET,
  SPECOUT_SLICE_IGNORE_CALLS, SPECOUT_SLICE_H_AS, SPECOUT_MAX_AFFECTED_FILES, SPECOUT_CLASSIFY_CHUNK_SIZE, SPECOUT_CLASSIFY_PARALLEL, DOCS）
（`MAX_WAVE_DEPTH` は `SPECOUT_CALLSLOT_MAX_WAVE_DEPTH` を渡す。`SPECOUT_MAX_WAVE_DEPTH` で `callslot` を延ばさない）。
`FAILED` の調査は "## Ripple Run" が示した案内を提示し、Step A-Document へ進む（同じ呼び出し口の関数の調査は初回の調査に加える調査であり、
SPO は初回の調査で仕上げられる。`/xddp-04-specout {CR}` の再実行で続ける）。

## Step A-Document: Per-repo Specout — SPO の仕上げ

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 4a, STATE: 🔄 進行中, DETAIL_STEP: `Step A-Document: SPO の仕上げ中`

各リポジトリの SPO を、下調べの資料と採用した波紋調査の合算から**順次**仕上げる。For each `{repo}` in `AFFECTED_REPOS`:

Read `~/.claude/skills/xddp-common/procedures/specout-finish.md`, apply "## Specout Finish" with:
  CR: {CR}, CR_PATH: {CR_PATH}, repo: {repo}, REPOS_MAP: {REPOS_MAP}, ENTRY_POINTS: {ENTRY_POINTS_BY_REPO[repo]},
  XDDP_DIR: {XDDP_DIR}, DOCS: {DOCS}, EXCLUDE_PATTERNS: {EXCLUDE_PATTERNS}, INCLUDE_EXTENSIONS: {INCLUDE_EXTENSIONS},
  SPECOUT_MAX_FILES_PER_MODULE: {SPECOUT_MAX_FILES_PER_MODULE}, SPECOUT_MAX_AFFECTED_FILES: {SPECOUT_MAX_AFFECTED_FILES},
  EFFECTIVE_DIAGRAM_LEVEL: {EFFECTIVE_DIAGRAM_LEVEL}, EFFECTIVE_SEQUENCE_LEVELS: {EFFECTIVE_SEQUENCE_LEVELS},
  EFFECTIVE_SPO_DETAIL_LEVEL: {EFFECTIVE_SPO_DETAIL_LEVEL}, RERUN_COMMAND: `/xddp-04-specout {CR}`, TODAY: {TODAY}, SPECOUT_SLICE: {SPECOUT_SLICE}, SPECOUT_SLICE_PYTHON_BIN: {SPECOUT_SLICE_PYTHON_BIN},
  SPECOUT_SLICE_H_AS: {SPECOUT_SLICE_H_AS}, DESIGN_COCHANGE_MIN_FIELDS: {DESIGN_COCHANGE_MIN_FIELDS}, DESIGN_COCHANGE_MAX_DEPTH: {DESIGN_COCHANGE_MAX_DEPTH}
→ let `FINISH_STATUS`, `ADOPTED_RUNS`, `REWRITTEN_SECTIONS`。
（単位 `spo:{repo}` は `done` でも飛ばさない。入力が変わらなければ "## Specout Finish" がエージェントを呼ばない）
- `FINISH_STATUS` = `stopped`: "## Progress Update" を CR_PATH: {CR_PATH}, STEP_NUM: 4a, STATE: 🔄 進行中,
  DETAIL_STEP: `Step A-Document: SPO の仕上げで停止（{repo}）` で適用し、停止する（再実行は `/xddp-04-specout {CR}`）。
- `ok`: per-repo progress table を更新: `| {repo} | {Discovery 列} | ✅ 完了 | {TODAY} |`（Discovery 列は、`work/no-ripple.json` がある
  repo は `⏭️ 初回なし（人の判断）`、`work/ripple-unavailable.json` がある repo は `⚠️ 初回なし（判定エンジンを確認できず）`、
  `ENGINE_INCOMPLETE_REPOS` の repo は `⚠️ 波紋調査が途中（判定エンジンが使えない）`、それ以外は `✅ 完了`。`ADOPTED_RUNS` が空でなければ `（採用 {件数} 件）` を添える）。
  続けて単位の記録を合わせる: 書き換わったら「取り消す範囲」の表の行（伝播の後の再適用では「伝播の後の仕上げ」の行）を行ってから、`spo:{repo}` を `done` にする。
  書き換わらなければ `spo:{repo}` を `done` にする（「## Resume Units」の決まり18 に当たるときは記録し直さない）。

## Step A-cross: Cross-repo SPO Synthesis (only when HAS_CROSS = true)

単位 `cross-spo`。`done` なら、この Step をすべて飛ばす。始めるときは「取り消す範囲」の表の行を行い、今の cross SPO があれば `backup --copy` で写す（移さない）。
この Step をどの経路で終えるときも、最後に `cross-spo` を `done` にする（cross SPO を作らない・外したときは `--outputs` を付けない。`has_cross` は、この Step を終えたときの `HAS_CROSS`）。

Update progress table: `| cross | — | 🔄 進行中 | - |`

After all per-repo Document phases are complete, synthesise `{CR_PATH}/04_specout/cross/SPO-{CR}-cross.md`:

Read all `{CR_PATH}/04_specout/{repo}/SPO-{CR}.md` files. Identify:
- Symbols, types, or functions from repo-A that are imported or called by repo-B
- Interface calls from one repo to another (function calls, RPC/HTTP, bus/IPC messages, etc.)
- Shared data structures, event schemas, or message payloads
- Shared persistent stores (DB tables, files, flash/EEPROM regions, etc.) read or written by multiple repos
- Shared constants, enum values, or macro definitions referenced across repos

Write `{CR_PATH}/04_specout/cross/SPO-{CR}-cross.md` using `~/.claude/skills/xddp-04-specout/templates/04_specout-cross-repo-template.md`:
- Section 1: 概要 (対象リポジトリと各リポジトリの SPO への参照の表)
- Section 2: 構造図 (Mermaid C4/component diagram)
- Section 3: シーケンス図 (if `EFFECTIVE_SEQUENCE_LEVELS` includes `repository`)
- Section 4: 共有インタフェース一覧 (インタフェース名 / 提供リポジトリ / 消費リポジトリ / 型・プロトコル / バージョン / breaking変更有無 — 検出なしの場合は「なし」)
- Section 5: リポジトリ間共有定数・列挙値 (識別子 / 値 / 定義リポジトリ / 参照リポジトリ / 用途 — 検出なしの場合は「なし」)
- Section 6: リポジトリ間共有データ型関連図 (OOP言語: Mermaid classDiagram / 手続き型: テキスト表形式 — 共有データ型が検出された場合のみ。検出なしの場合は省略)
- Section 7: データアクセスマトリクス（CRUD/Read-Write/Set-Clear 等） (`EFFECTIVE_DIAGRAM_LEVEL` = `full` の場合のみ、または同一リソースへの並列書き込み・共有バッファアクセスが検出された場合)
- Section 8: データモデル（ER図・データ構造定義）(`EFFECTIVE_DIAGRAM_LEVEL` = `full` の場合のみ、またはデータ構造変更がある場合。Mermaid `erDiagram` または `classDiagram`)
- Section 9: データフロー図（DFD）(リポジトリ間データフローが識別された場合のみ。識別されなかった場合は「対象外（理由：リポジトリ間データフローなし）」と記載)
- Section 10: 追加提案図 (タイミング図：リアルタイム・組み込み系プロジェクトでは★必須。その他は任意)
- Section 11: 変更要求仕様書への反映事項（リポジトリ間の調査結果から CRS に反映すべき事項。無ければ「なし」）

Section 2〜10 には、母体のコードに今あるものだけを書く（表・図・説明の文とも）。CRS が追加する項目・値・型・インタフェースは、
「追加予定」等の注記を付けても書かず、Section 11 に書く。CRS が変更・削除するものは、今の内容を書く。
例外は Section 4 の「breaking変更有無」列だけで、今あるインタフェースについて、この CR の変更が互換性を壊すかを書く。

Write の前に既存の `SPO-{CR}-cross.md` を確認し、「## 追加探索の実施記録（自動追記・Step A-cross-propagate）」
節があれば、その節（見出しから末尾まで）を改変せずに新しいファイルの末尾（Section 12 より後）へ引き継ぐ
（Step A-cross-propagate の監査記録であり、再実行で消してはならない）。

今あるコードに依存が無くても、CRS（各 repo の SPO §7 を含む）が、あるリポジトリの提供するものを別のリポジトリが使うインタフェース・
共有データ・共有定数を追加する場合は、「依存が見つからなかった場合」に当てはめず、cross/ SPO を作る。
Section 4 等の該当する欄は「なし」とし、追加するものを Section 11 に書く。

リポジトリ間の依存が見つからなかった場合は、cross/ SPO を作らず、次を行ってこの節を終える
（下の cross-propagation-targets.json の書き出しと、末尾の `✅ 完了` への更新は行わない）:
1. `{CR_PATH}/04_specout/cross/work/cross-propagation-targets.json` が残っていれば削除する（古い識別結果を後続ステップに読ませない）。
2. 前回の実行で作った `{CR_PATH}/04_specout/cross/SPO-{CR}-cross.md` が残っている場合は、「今回の判定ではリポジトリ間の依存を検出しませんでした。
   前回の cross SPO を外しますか（`cross/work/` に退避します）、このまま使いますか」と人に尋ね、**回答を待つ**（答えは `cross-spo` の `begin --notes-stdin` で残し、`SAVED_NOTES` に答えがあれば尋ね直さない）。
   工程5 以降の cross 成果物（`05_architecture/cross/`・`06_design/cross/`・`08_code-review/VERIFY-{CR}-cross.md`・`09_test-spec/cross/`・`10_test-results/cross/`）が
   あれば一覧を添え、「外す場合も、これらは自動では外しません。残すと工程6〜10 と `/xddp-close` は cross ありとして進み、工程11 は cross の仕様書を更新しません」と伝える:
   - 外す: `{CR_PATH}/04_specout/cross/work/removed-{YYYYMMDDHHMMSS}/` へ、cross SPO と `cross/review/04_specout-cross-review.md`（あれば）を
     移動して、手順 3 へ進む（削除しない。cross SPO の末尾の伝播の監査記録も退避先に残る）。
   - このまま使う: 人が cross を必要と判断したものとして扱う。`HAS_CROSS` = true のまま、
     Update progress table: `| cross | — | ✅ 完了 | {TODAY} |` を行い、この節を終える（手順 3 は行わない）。
3. set `HAS_CROSS = false`。Update progress table: `| cross | — | ⏭️ 作成なし（リポジトリ間の依存を検出せず） | {TODAY} |`
Otherwise（cross/ SPO を実際に作成した場合）、`SPECOUT_CROSS_PROPAGATE = true` かつ上記
Section 4「共有インタフェース一覧」で1件以上識別した場合に限り、その識別項目を
`{CR_PATH}/04_specout/cross/work/cross-propagation-targets.json` へ以下のスキーマの JSON 配列として
書き出す（Section 4 の Markdown 表と同一の意味判定結果を機械可読な形でも保持するだけであり、
新たな判定は行わない）:
```json
[
  {"symbol": "{シンボル名}", "providing_repo": "{提供リポジトリ}", "consuming_repo": "{消費リポジトリ}"}
]
```
1つのインタフェースが複数の消費リポジトリを持つ場合（Section 4 の「消費リポジトリ」列がカンマ区切り等で
複数記載される場合）は、`(symbol, providing_repo, consuming_repo)` の組ごとに配列要素を分ける
（1消費リポジトリ＝1要素）。以下のいずれの場合も、このファイルは書き出さない（存在させない）:
- `SPECOUT_CROSS_PROPAGATE = false` の場合
- cross/ SPO 自体がスキップされた場合（`HAS_CROSS = false`）
- Section 4 が「なし」（共有インタフェースが1件も識別されなかった）場合

上記いずれかに該当し、前回までの実行で書き出された `{CR_PATH}/04_specout/cross/work/cross-propagation-targets.json` が残っている場合は
削除する（古い識別結果が後続ステップに読まれないようにするため）。
後続の「## Step A-cross-propagate」は本ファイルの不在をスキップ条件として扱う。

Update progress table: `| cross | — | ✅ 完了 | {TODAY} |`

## Step A-cross-propagate: Cross-repo Symbol Propagation（HAS_CROSS = true かつ SPECOUT_CROSS_PROPAGATE = true の場合のみ）

If `HAS_CROSS` != `true` or `SPECOUT_CROSS_PROPAGATE` != `true`: このセクション全体をスキップし、
Step A2 へ進む。

`RIPPLE_UNAVAILABLE` = true なら、このセクション全体を行わずに「⚠️ 判定エンジンを確認できないため、クロスリポジトリ伝播を見送りました」と伝え、
Step A2 へ進む。伝播の記録（`LOG_FILE`）は書かない（次の実行で、環境が直っていれば今までどおり投入される。`work/no-ripple.json` の repo の
`status` を `no-ripple` にして再試行しない扱いとは分ける）。

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 4a, STATE: 🔄 進行中, DETAIL_STEP: `Step A-cross-propagate: クロスリポジトリ伝播探索中`

あるリポジトリが提供し別のリポジトリが消費するシンボルについて、消費リポジトリに**新しい波紋調査**（`cross-{提供 repo}-{n}`）を
作り、完了したら採用する（1ラウンドだけ）。

Let `TARGETS_FILE` = `{CR_PATH}/04_specout/cross/work/cross-propagation-targets.json`.
`TARGETS_FILE` が存在しない、または中身が空配列 `[]` の場合: 本ステップ全体をスキップし、progress.md の
DETAIL_STEP に「Step A-cross-propagate: 対象なし（スキップ）」を記録して Step A2 へ進む。

Read `TARGETS_FILE`（JSON配列。各要素 `{"symbol", "providing_repo", "consuming_repo"}`）。
以下のいずれかに該当する要素は無視し、人へ警告する（「⚠️ cross-propagation-targets.json に不正な
エントリがあります: {entry}」）:
- `consuming_repo` が `AFFECTED_REPOS` に含まれない
- `consuming_repo` と `providing_repo` が同一

**伝播の記録:**
Let `LOG_FILE` = `{CR_PATH}/04_specout/cross/work/cross-propagation-log.json`（存在しない場合は空配列 `[]` として扱う。`LOG_FILE` は
本ステップと Step A の「### クロスリポジトリ伝播の調査の再開」と `specout_bfs.py run-remove` だけが書き込む永続履歴であり、
要素の追加と `status`・`run` の更新のみを行い、要素を削除しない。「書き戻す」ときは、読み取った JSON 配列全体に追加・更新を反映した
配列でファイル全体を上書きする）。
各要素は `{"repo", "symbol", "providing_repo", "status", "run"}`。`repo` は消費リポジトリ、`run` は `running`・`propagated` の組の調査の名前。
`status` は次のいずれか: `deferred`＝未投入（消費 repo の初回の調査が `complete` でなかったため見送った、または投入前に停止した）／
`running`＝消費 repo に調査を作った（完了・採用の前）／`propagated`＝調査が完了し採用された／`chain-excluded`＝連鎖ガードで除外し
人へ通知済み／`no-ripple`＝消費 repo が初回の調査を作らないと決めた repo のため見送った〔再試行しない〕。

**照合**（冪等性ガードの前と、Step A の「### クロスリポジトリ伝播の調査の再開」の前に行う）: `status` = `running` の組のうち、
`run` が消費 repo の `specout_bfs.py run-list --repo-dir {CR_PATH}/04_specout/{repo}` の `runs` に無い、または `state` が `missing` のものを
`deferred` に戻して `run` を消し、書き戻す（人が調査を取り除いた・ディレクトリが失われた場合に、その伝播が二度と実行されなくなるのを防ぐ）。

**冪等性ガード:**
有効な要素のうち、`(consuming_repo, symbol, providing_repo)` の組が `LOG_FILE` に `status` = `propagated`・`chain-excluded`・`no-ripple`・
`running` のいずれかで記録済みのものを除外する（`deferred` の組は除外せず、再試行の対象とする。`running` は Step A の再開が完了させる）。

**連鎖ガード（CR 単位の1ラウンド制限）:**
Let `PROPAGATED_CONSUMERS` = `LOG_FILE` のうち `status` = `propagated`・`running` の要素の `repo` の集合（過去の実行で追加探索の対象に
なった消費リポジトリ）。冪等性ガード通過後の要素のうち、`providing_repo` が `PROPAGATED_CONSUMERS` に含まれ、かつ同じ組が `LOG_FILE` に
`status` = `deferred` で記録されていないものは、追加探索の結果として新たに識別された連鎖（B→C）の候補とみなして除外する（`deferred` の
組は、提供元が伝播対象になる前の実行で既に識別されていた正当な1段目であるため除外しない）。
除外した要素は `{"repo": consuming_repo, "symbol", "providing_repo", "status": "chain-excluded"}` として `LOG_FILE` へ追加して書き戻し
（次回以降は冪等性ガードで除外され、同じ通知を繰り返さない）、除外した要素が1件以上ある場合、人へ通知する:
> ℹ️ 以下の共有インタフェースは、過去に追加探索を実施したリポジトリが提供元のため、連鎖的な追跡を
> 行わない設計により自動の追加探索対象から除外しました:
> {除外要素ごとに "- {symbol}（{providing_repo} → {consuming_repo}）"}
> 追跡が必要な場合は `/xddp-investigate {CR} ripple --adopt --repo {consuming_repo} {symbol}` を人が実行してください。

残った要素を `consuming_repo` と `providing_repo` でグルーピングし、組ごとに `symbol` を重複排除する。
Let `PROPAGATION_MAP` = `{repo: {providing_repo: [symbol, ...]}, ...}`（symbol リストが空の組は除去する）。
`PROPAGATION_MAP` が空の場合: 本ステップ全体をスキップし、progress.md の DETAIL_STEP に
「Step A-cross-propagate: 新規対象なし」を記録して Step A2 へ進む。

**事前登録:** 下記ループへ入る**前に**、`PROPAGATION_MAP` に残った各組を
`{"repo": consuming_repo, "symbol", "providing_repo", "status": "deferred"}` として `LOG_FILE` へ追加して
書き戻す（同じ組が既に `deferred` で記録済みなら追加しない）。これにより、ループのどの時点で停止しても
未投入の組は `deferred` として残り、次回実行時に冪等性ガード・連鎖ガードのいずれでも除外されず再試行される。

**調査の作成:** `REPO_RUNS` = 空。For each `{repo}` in `PROPAGATION_MAP` のキー（repo 名の昇順で処理する）:
- `{CR_PATH}/04_specout/{repo}/work/no-ripple.json` がある場合: 投入せず、人へ警告する（「⚠️ {repo} は初回の波紋調査を作らないと
  決めた repo のため、クロスリポジトリ伝播（{シンボル}）を見送りました。{repo} 側の影響は下調べで読んだ範囲に限られます。
  影響を調べる場合は `/xddp-investigate {CR} ripple --adopt --repo {repo} {シンボル}` を実行してください」）。当該 repo の事前登録済みの
  `deferred` 要素の `status` を `no-ripple` に置き換えて `LOG_FILE` を書き戻し（再試行しない）、次の repo へ進む。
- Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-04-specout/scripts/specout_bfs.py run-list --repo-dir {CR_PATH}/04_specout/{repo}`
  If it errors: display stderr and stop（当該 repo 以降の組は事前登録済みの `deferred` のまま残り、次回実行時に再試行される）。
  初回の調査（`initial`）の `state` が `complete` でない場合: 当該 repo をスキップし、人へ警告する（「⚠️ {repo} の初回の波紋調査が
  complete 状態ではないため、クロスリポジトリ伝播探索をスキップしました。」）。当該 repo の各対象は `deferred` のまま残し、次回実行時に
  再試行される。
- 初回の調査が `complete` の場合、`PROPAGATION_MAP[repo]` の提供 repo ごと（昇順）に:
  1. 調査の名前 `{name}` = `cross-{providing_repo}-{n}`（`n` は、`run-list` の `runs` に無い最小の正の整数。同じ提供元から再び伝播しても
     新しい調査になる）。
  2. Write ツールで `{CR_PATH}/04_specout/{repo}/ripple/{name}/meta.json` に
     `{"approach": null, "reason": "クロスリポジトリ伝播（{providing_repo} → {repo}）", "seeds": [{シンボル…}], "entry_identity": "name-only"}`
     を書く。Run via Bash:
     `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-04-specout/scripts/specout_bfs.py run-add --repo-dir {CR_PATH}/04_specout/{repo} --run {name} --origin cross-propagation --today {TODAY} --meta-file {CR_PATH}/04_specout/{repo}/ripple/{name}/meta.json`
     If it errors: display stderr and stop（組は `deferred` のまま残る）。
  3. 当該組（`repo`・`providing_repo` と各 `symbol`）の `deferred` 要素の `status` を `running`、`run` を `{name}` にして `LOG_FILE` を書き戻す
     （途中で止まっても組は `running` で調査の名前を持つため、再実行の Step A「### クロスリポジトリ伝播の調査の再開」が同じ調査を再開し、
     同じシンボルで2つ目の調査を作らない）。
  4. `{CR_PATH}/04_specout/cross/SPO-{CR}-cross.md` の末尾（Section 12 より後）に監査用ノートを追記する（Section 2〜12 は変更しない）。
     下記の見出しがまだ無い場合のみ見出しと注記を先に追記し、続けて1行を追記する:
     ```
     ## 追加探索の実施記録（自動追記・Step A-cross-propagate）
     > 本節は Step A-cross-propagate が追記する監査記録であり、テンプレート外の節である。
     > SPO レビュー・修正の対象外とし、削除・改変しないこと。
     - {TODAY}: {repo} で追加探索を投入（調査 {name}）: {シンボル一覧（カンマ区切り）}
     ```
  5. `REPO_RUNS[repo]` に {run: {name}, origin: `cross-propagation`, symbols: {シンボル…}, meta_file: 上記のパス, entry_identity: `name-only`,
     adopt: true, adopted_by: `cross-propagation`, RERUN_COMMAND: `/xddp-04-specout {CR}`} を加える（同じ消費 repo の調査は順に回る）。

`REPO_RUNS` が空の場合は progress.md の DETAIL_STEP に「Step A-cross-propagate: 対象 repo が complete 状態ではなくすべてスキップ」を
記録して Step A2 へ進む。

**調査の実行:** Read `~/.claude/skills/xddp-common/procedures/ripple-run.md`, apply "## Ripple Run" with:
  CR: {CR}, CR_PATH: {CR_PATH}, REPO_RUNS: {REPO_RUNS}, REPOS_MAP: {REPOS_MAP}, SLICE_PY: {SLICE_PY}, PROBE_ENGINE: {PROBE_ENGINE},
  EFFECTIVE_SLICE_ENGINE: {EFFECTIVE_SLICE_ENGINE}, USE_PROBE_WARNING: {USE_PROBE_WARNING}, TODAY: {TODAY},
  設定（EXCLUDE_PATTERNS, INCLUDE_EXTENSIONS, MAX_WAVE_DEPTH: {EFFECTIVE_MAX_WAVE_DEPTH}, SPECOUT_MAX_FILES_PER_MODULE, SPECOUT_BACKEND,
  SPECOUT_BACKEND_OVERRIDES, SPECOUT_HIT_FILTER: {EFFECTIVE_HIT_FILTER}, SPECOUT_WAVE_HIT_BUDGET, SPECOUT_LLM_HIT_BUDGET,
  SPECOUT_SLICE_IGNORE_CALLS, SPECOUT_SLICE_H_AS, SPECOUT_MAX_AFFECTED_FILES, SPECOUT_CLASSIFY_CHUNK_SIZE, SPECOUT_CLASSIFY_PARALLEL, DOCS）
→ let `DONE`, `FAILED`.
`DONE` に入った調査の組の `status` を `propagated` にして `LOG_FILE` を書き戻す。調査は新しい調査として第0波から上限の波数まで調べられ、
上限に達した調査は打ち切り記録を残して `complete` になる。
`FAILED` があれば、その一覧と理由を人へ提示し、原因の解消後に `/xddp-04-specout {CR}` を再実行するよう案内する（組は `running` のまま残り、
再実行の Step A が同じ調査を再開・採用する）。

Let `DOC_REPOS` = `DONE` に調査が1つ以上入った repo。`DOC_REPOS` の各 `{repo}` について、`## Step A-Document` の
**`For each {repo} in AFFECTED_REPOS:` ループ本体**（"## Specout Finish" の適用と per-repo progress table 更新）を再適用する。
節冒頭の Progress Update は再適用しない。伝播のシンボルは、採用した `cross-*` の調査のシードとして document agent の `ENTRY_POINTS` に入る。

**重要（1ラウンド制限）:** 本ステップは Step A-cross を再実行せず、自身を再帰的に再実行しない。
`/xddp-04-specout {CR}` の再実行で Step A-cross が改めて識別した連鎖候補は、上記「連鎖ガード」が除外する。
連鎖的な波及（A→B→C→…）を追跡したい場合は、人が `/xddp-investigate {CR} ripple --adopt --repo {repo} {symbol}` を実行すること。

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 4a, STATE: 🔄 進行中, DETAIL_STEP: `Step A-cross-propagate: 完了（対象 {len(DOC_REPOS)} リポジトリ）`

## Step A2: SPO Review Loop

**手順 1: SPO §8 のクロスリポジトリ資料リンクを確定する（常に実行。最初に行う）:** Step A の探索・A-cross・A-cross-propagate がどの経路で終わっても、この手順を通る。`AFFECTED_REPOS` の各 `{repo}` の `{CR_PATH}/04_specout/{repo}/SPO-{CR}.md` について、
見出し行 `**クロスリポジトリ資料（2リポジトリ以上の場合）:**` の**次の 1 行だけ**を、次のとおりに揃える（Edit でその 1 行を置き換える。他の行・表には触らない）:

| 条件 | 行の内容 |
|---|---|
| `HAS_CROSS` = true かつ `{CR_PATH}/04_specout/cross/SPO-{CR}-cross.md` が存在する | `[../cross/SPO-{CR}-cross.md](../cross/SPO-{CR}-cross.md)` |
| `HAS_CROSS` = false かつ `IS_MULTI` = false | `なし（単一リポジトリのため）` |
| `HAS_CROSS` = false かつ `IS_MULTI` = true（A-cross が「依存なし」と判断して降格した） | `なし（リポジトリ間の依存を検出しなかったため作成していない）` |
| `HAS_CROSS` = true だが cross SPO が存在しない | 変えない（次の手順 2 で停止する） |

見出し行が無い SPO（人が削った場合など）は、この SPO については何もしない。行がすでに目的の内容なら何もしない（再実行しても変わらない）。
書き換えた SPO は `refresh` する（`OUTPUTS_CHANGED` にある SPO は、人の直しを AI レビューに通すため `refresh` しない）。
再実行で `HAS_CROSS` の結果が変わった場合（前回「なし」・今回リンク、またはその逆）も、上の表のとおりに直す。

**手順 2: cross SPO の存在確認:** `HAS_CROSS` = true かつ `{CR_PATH}/04_specout/cross/SPO-{CR}-cross.md` が存在しない場合、
repo の SPO レビューに進まず停止する（cross が必要な CR なのに、Step A-cross・A-cross-propagate が実行されていない状態）。
Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 4a, STATE: 🔄 進行中, DETAIL_STEP: `Step A2: cross SPO 未作成のため停止`
そのうえで「cross SPO（`cross/SPO-{CR}-cross.md`）がありません。Step A-cross が実行されていません。`/xddp-04-specout {CR}` を再実行してください
（再実行は A-cross から cross SPO を作ります）」と伝えて停止する。

**手順 3: レビューループ**（全 repo のループを飛ばすときは、次の Progress Update を行わない）

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 4a, STATE: 🔄 進行中, DETAIL_STEP: `Step A2: SPOレビュー中`

Set `max_rounds` = `EFFECTIVE_REVIEW_MAX_ROUNDS_SPO`（Step 0.55 で解決済み。`STEP_REVIEW_ROUNDS` が空でなければその値（ただし `REVIEW_MAX_ROUNDS.SPO` が明示的に `0` の場合は `0`）、空なら `REVIEW_MAX_ROUNDS.SPO`（既定 3））。

For each `{repo}` in `AFFECTED_REPOS` (run review loops sequentially per repo):

レビュアーに渡す資料を決める（ラウンドループの外・repo ループ内で1回のみ）:
- `DIRECT_MODULE_DOCS` = 分割パス（`{CR_PATH}/04_specout/{repo}/modules/` がある）の場合だけ、次のモジュールの資料
  （`modules/{モジュール名}-spo.md`。サブディレクトリ分割したモジュールは `modules/{モジュール名}/` 配下の `.md` も）:
  - 採用した波紋調査がある repo: `{CR_PATH}/04_specout/{repo}/work/ripple-summary.json`（採用した調査の合算）の `direct_modules`
    （第0波のファイルを含むモジュール）のうち、資料のあるもの（`modules/` に資料があるもの）。
  - 採用した波紋調査が0件の repo（同じファイルの `adopted_runs` が空）: `modules/` 配下の資料すべて。
  統合パスならモジュール資料が `SPO-{CR}.md` の §2.A… に入っているため空（TARGET_FILE を読めばよい）。
  他のモジュールの資料は渡さない。波紋調査の要約は TARGET_FILE の §5.0 にある（全量の `ripple-summary.md` は渡さない）。

`issues_remain = true`。`round` は、`~/.claude/skills/xddp-common/procedures/review-loop.md`（Read する）の「再開の表」とその下の決まりで決める（`start` なら 1）:
- `REVIEW_OUTPUT_FILE` = `{CR_PATH}/04_specout/{repo}/review/04_specout-review.md`、`RESUME_FILES` = `SPO(repo)` と読み替える。「手順5a」「手順5b」は下の 1.・2.、「手順5c」は下の 2. の直す手順に当たる。
- 単位の記録も同じにする: `round` = 1 のレビューの前にレビューファイルだけを `backup` する。レビューの後に `#r{round}` を `done`、直す前に `#f{round}` を `begin`、直した後に `done`、ループを抜けたら `review:{レビューファイル}` を `done` にする。
- `#f{n}` の途中からは、レビューファイルの `⬜ 未対応` の指摘を直す。

While `issues_remain` and `round ≤ max_rounds`:

1. Read `~/.claude/skills/xddp-common/procedures/invoke-reviewer.md`, apply "## Invoke Reviewer" with:
   DOCUMENT_TYPE: SPO, NEXT_DOCUMENT_TYPE: DSN, TARGET_FILE: {CR_PATH}/04_specout/{repo}/SPO-{CR}.md,
   REFERENCE_FILES: [
     {CR_PATH}/01_requirements/ (直下の .md),
     {CR_PATH}/03_change-requirements/CRS-{CR}.md,
     {DIRECT_MODULE_DOCS},
     （存在する場合のみ追加）{CR_PATH}/04_specout/{repo}/SPO-{CR}-hypotheses.md
   ],
   REVIEW_ROUND: {round}, OUTPUT_FILE: {CR_PATH}/04_specout/{repo}/review/04_specout-review.md,
   （`STEP_LIGHT_REVIEW` = `true` の場合のみ追加）EXTRA_REVIEWER_PARAMS: LIGHT_REVIEW: `true`,
   PROGRESS_CR_PATH: {CR_PATH}, PROGRESS_STEP_NUM: 4a, METRICS_TARGET: {repo}

2. Read review file.
   - Section 2 の表に、対応状況が `⬜ 未対応` の 🔴・🟡 の行が無い → `issues_remain = false`, exit loop.
   - その行がある, `round < max_rounds` → 対応状況が `⬜ 未対応` の 🔴・🟡 の指摘を、`EFFECTIVE_FIX_STRATEGY_SPO` に従って直す（直し方の選び方: 1つの指摘に複数の直し方がありうるとき、`efficiency` は影響が最も小さい直し方を選ぶ。`ideal`・`balanced` は影響が広くても本来あるべき姿の直し方を選ぶ（`balanced` は `ideal` と同じに扱い、人には確認しない）。どちらの場合も、選んだ直し方に必要な範囲だけを直す）。increment `round`, continue.
   - `round ≥ max_rounds`, issues remain（1.・2. の ⚠️ は、同じ行が既にあれば足さない）:
     1. Append `"⚠️ 未解決の重大指摘あり。人間の判断が必要です。"` to the review output file.
     2. Run via Bash:
        `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_progress.py note-add --cr-path {CR_PATH} --step 4a --text "未解決指摘あり（{CR_PATH}/04_specout/{repo}/review/04_specout-review.md）"`
     Exit loop.

## Step A2-cross: Cross SPO AI Review (only when HAS_CROSS = true)

If `HAS_CROSS`:
  Read `~/.claude/skills/xddp-common/procedures/cross-artifact-review.md`, apply "## Cross Artifact Review" with:
    CR_PATH: {CR_PATH}
    STEP_NUM: 4a
    STEP_LABEL: `Step A2-cross`
    DOCUMENT_TYPE: SPO
    NEXT_DOCUMENT_TYPE: DSN
    TARGET_FILE: {CR_PATH}/04_specout/cross/SPO-{CR}-cross.md
    REFERENCE_FILES: [
      {CR_PATH}/01_requirements/ (直下の .md),
      {CR_PATH}/03_change-requirements/CRS-{CR}.md,
      for each {repo} in AFFECTED_REPOS: {CR_PATH}/04_specout/{repo}/SPO-{CR}.md (if exists)
    ]
    OUTPUT_FILE: {CR_PATH}/04_specout/cross/review/04_specout-cross-review.md
    DOC_DESCRIPTION: `インタフェース仕様に特化した成果物`
    RESUMABLE: true
    （`STEP_LIGHT_REVIEW` = `true` の場合のみ追加）EXTRA_REVIEWER_PARAMS: LIGHT_REVIEW: `true`

## Step A3: Human Review Gate (SPO)

単位 `gate:Step A3` が `done` なら、ゲートを開かず、下の「**影響仮説を直した場合の SPO の仕上げのやり直し**」へ進む。
`STEP_A_DONE` = true のときは、`run-list` で初回の調査が `in-progress` の repo を `ENGINE_INCOMPLETE_REPOS` とする。採用した調査は `run-list` の `adopted_runs` から取る。

Build `ARTIFACTS_TEXT` by expanding the following (AFFECTED_REPOS/HAS_CROSS are already resolved
in this skill's scope; the expanded result is a plain multi-line string, not a template):
```
**成果物:**
{for each repo in AFFECTED_REPOS:}
- {repo}: `{CR_PATH}/04_specout/{repo}/SPO-{CR}.md`{`work/no-ripple.json` がある repo は「（初回の波紋調査なし・人の判断）」、`work/ripple-unavailable.json` がある repo は「（初回の波紋調査なし・判定エンジンを確認できず）」、`ENGINE_INCOMPLETE_REPOS` の repo は「（初回の波紋調査が途中・判定エンジンが使えない）」}{採用した調査があれば「（採用した調査 {件数} 件: {名前…}）」}
  {`modules/` がある場合のみ}- モジュール: `{CR_PATH}/04_specout/{repo}/modules/`
  {`SPO-{CR}-hypotheses.md` がある場合のみ}- 影響仮説（全量。人が判定を直してよい。直した場合は、この確認の後に SPO の仕上げをやり直して §5.8・§7・§9 に反映するかを尋ねます）: `{CR_PATH}/04_specout/{repo}/SPO-{CR}-hypotheses.md`
  {採用した調査がある repo のみ}- 波紋調査の結果（採用した調査の合算の全量）: `{CR_PATH}/04_specout/{repo}/ripple-summary.md`
  {採用した調査ごとに、`ripple-graph.md` と `ripple-tree.md` の両方がある場合のみ}- 伝播の経路（{名前}）: `{CR_PATH}/04_specout/{repo}/ripple/{名前}/ripple-graph.md`（モジュール単位）・`{CR_PATH}/04_specout/{repo}/ripple/{名前}/ripple-tree.md`（関数単位）
  {採用した調査ごとに}- Discovery ログ（{名前}）: `{CR_PATH}/04_specout/{repo}/ripple/{名前}/discovery-log.md`
  - AIレビュー: `{CR_PATH}/04_specout/{repo}/review/04_specout-review.md`
{if HAS_CROSS:}
- cross: `{CR_PATH}/04_specout/cross/SPO-{CR}-cross.md`
  - AIレビュー: `{CR_PATH}/04_specout/cross/review/04_specout-cross-review.md`

モジュール資料への修正は再実行でも残ります。再実行で調査結果・CRS・エントリポイント・影響仮説が変わると、SPO の §2〜§4・§5.3・§5.4・§5.6・§5.7・§7・§9 の document agent の行・§10 は書き直されます（§5.8 は毎回スクリプトが書き直します）。
工程4a の完了後にシンボルを足して調べる・調査を採用する・取り消す場合は `/xddp-investigate {CR}` を使います。
```

Read `~/.claude/skills/xddp-common/procedures/human-review-gate.md`, apply "## Human Review Gate" with:
  CR_PATH: {CR_PATH}
  STEP_NUM: 4a
  STEP_LABEL: `Step A3`
  ARTIFACTS_TEXT: {built above}
  REVISE_COMMAND: `/xddp-revise {CR} specout`（対象リポジトリを指定）
  RESUMABLE: true
  RESUME: （`ENTRY_ACTION` = `resume_gate` かつ `GATE_LABEL` = `Step A3` の場合）true ／（それ以外）false
  GATE_OUTPUTS: [各 repo の `SPO(repo)`、（HAS_CROSS の場合）cross SPO、それぞれのレビューファイル]
→ let `CHANGED`, `CHANGED_FILES`.

**影響仮説を直した場合の SPO の仕上げのやり直し（`CHANGED` によらず行う）:**
単位 `hypotheses`。`done` なら、`FINISHED_REPOS` を `SAVED_NOTES` の `finished` として、この確認を飛ばす。
`BEGUN_UNITS` にあれば、`HYP_EDITED_REPOS`・答え・`FINISHED_REPOS` を残した値とし、尋ね直さずに、`finished`・`unreflected` のどちらにも無い repo だけを行う。
答えを受け取ったら `begin --notes-stdin` で残し、repo ごとに結果が決まるたびに残し直す。「反映しない」「反映せずに進む」とした repo は、⚠️ を足した後に、そのときの
`specout_bfs.py finish-needed` の `adopted_runs`・`docs_sha256` を `unreflected` に残す。この確認を終えたら（直された影響仮説が無いときも）`done` にする。
残した値で続けるのでなければ、次から行う。
Let `FINISHED_REPOS` = 空。
Let `HYP_EDITED_REPOS` = `AFFECTED_REPOS` のうち、`{CR_PATH}/04_specout/{repo}/SPO-{CR}-hypotheses.md` が
`{CR_PATH}/04_specout/{repo}/work/hypotheses/check.json` より新しい repo（`check.json` が無ければ新しいとみなす）。
`HYP_EDITED_REPOS` が空でなければ、人に尋ねる:
> {HYP_EDITED_REPOS をカンマ区切り}: 影響仮説のファイルが直されています。SPO の仕上げをやり直して §5.8・§7・§9 に反映しますか。
> 入力が変わるため、SPO の §2〜§4・§5.3・§5.4・§5.6・§5.7・§7・§9 の document agent の行・§10 も書き直されます（今の SPO は `work/spo-backup/` に退避されます）。
> 1. 反映する
> 2. 反映しない
- **反映する:** For each `{repo}` in `HYP_EDITED_REPOS`: Read `~/.claude/skills/xddp-common/procedures/specout-finish.md`, apply "## Specout Finish" を、
  `RERUN_COMMAND` 以外は Step A-Document と同じ入力で適用する。`RERUN_COMMAND` には `この確認の「再試行する」` を渡す
  （工程4a はまだ完了していないため `/xddp-investigate … finish` は使えない。`/xddp-04-specout {CR}` は、この確認を離れて工程を再実行する案内になるため渡さない）。
  → let `FINISH_STATUS`, `SPO_BACKUP`。
  - `ok`: `{repo}` を `FINISHED_REPOS` に入れる（下の Final Review Pass の対象にする）。Specout Finish が `ok` で終わる警告（追加下調べの上限超え・残り、
    影響仮説の再検査の警告、スクリプトが書けなかった欄）で再実行を案内していた場合は、「上の警告の再実行は、工程4a の完了後に
    `/xddp-investigate {CR} finish --repo {repo}` で行えます」と1行添える。per-repo progress table は変えない（Step A-Document で ✅ 完了 にしてある）。
  - `stopped`: Specout Finish が示した停止の理由に続けて、「1. 原因を直して再試行する／2. 反映せずに進む」を尋ねる。
    - 再試行する: 同じ `{repo}` で "## Specout Finish" をもう一度適用する（`ok` になるか、人が「反映せずに進む」を選ぶまで繰り返す）。
    - 反映せずに進む: Run via Bash:
      `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_progress.py note-add --cr-path {CR_PATH} --step 4a --text "影響仮説の修正を SPO に未反映（{repo}・{TODAY}）"`
      そのうえで次を伝える:
      > SPO・モジュール資料は止まった手順までスクリプトが書き直している場合があります。仕上げの前の SPO は `{SPO_BACKUP}` に退避してあります。
      > この repo の SPO の仕上げは止まった状態として記録されています（`work/specout-finish.json`）。工程4a の完了後に `/xddp-investigate {CR} finish --repo {repo}` で仕上げ直せます。
      > 仕上げ直さなければ、工程5 Step C（SPO の仕上げが要るかの判定）や `/xddp-investigate` の次の反映で仕上げが走ります。
      > SPO を `{SPO_BACKUP}` と比べ、戻すかどうかを決めてから「続ける」と答えてください（この SPO が Step B の CRS の更新の入力になります）。
      人の回答を待ってから次の repo へ進む（自動では戻さない。どの手順で止まったかで戻すべき範囲が違うため、人が比べて決める）。
    `/xddp-04-specout {CR}` の再実行は案内しない（この確認の「再試行する」で続けられるため）。
  - `HAS_CROSS` のときは、全 repo の後に「cross SPO（`cross/SPO-{CR}-cross.md`）は作り直していません。repo の SPO の変更がリポジトリ間の内容に関わる場合は
    `/xddp-revise {CR} specout` で cross SPO を直してください」と伝える。
- **反映しない:** For each `{repo}` in `HYP_EDITED_REPOS`: Run via Bash:
  `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_progress.py note-add --cr-path {CR_PATH} --step 4a --text "影響仮説の修正を SPO に未反映（{repo}・{TODAY}）"`

If `CHANGED` or `FINISHED_REPOS` が空でない（単位 `final:Step A3:{レビューファイル}` が `done` のものは飛ばす）:
- For each `{repo}` in（`CHANGED` なら `AFFECTED_REPOS`、そうでなければ `FINISHED_REPOS`）: Read `~/.claude/skills/xddp-common/procedures/final-review-pass.md`,
  apply "## Final Review Pass" with:
    DOCUMENT_TYPE: SPO
    NEXT_DOCUMENT_TYPE: DSN
    TARGET_FILE: {CR_PATH}/04_specout/{repo}/SPO-{CR}.md
    REFERENCE_FILES: {Step A2 と同一}
    REVIEW_ROUND: (last_round + 1)
    OUTPUT_FILE: {CR_PATH}/04_specout/{repo}/review/04_specout-review.md
    RESUMABLE: true, STEP_LABEL: `Step A3`, RESUME_FILES: {`SPO(repo)`}
- If HAS_CROSS and the user changed cross/ SPO（「## Resume Units」の「ゲートで cross の成果物が直されたか」）: Read `~/.claude/skills/xddp-common/procedures/final-review-pass.md`,
  apply "## Final Review Pass" with:
    DOCUMENT_TYPE: SPO
    NEXT_DOCUMENT_TYPE: DSN
    TARGET_FILE: {CR_PATH}/04_specout/cross/SPO-{CR}-cross.md
    REFERENCE_FILES: {Step A2-cross と同一}
    REVIEW_ROUND: (last_round + 1)
    OUTPUT_FILE: {CR_PATH}/04_specout/cross/review/04_specout-cross-review.md
    RESUMABLE: true, STEP_LABEL: `Step A3`

## Step B: Update CRS with Specout Findings

単位 `crs-update`。`done` なら、次の2つの Progress Update と spec-writer の呼び出しを飛ばす（その後の派生は行う）。
始めるときに CRS を `backup --copy` で写し、`begin` する。`BEGUN_UNITS` にあれば CRS を戻さずにもう一度呼び、`AUTHOR_NOTE` に「前回の反映が途中で止まった。既に入っている内容は重ねない」と足す。

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 4a, STATE: 🔄 進行中, DETAIL_STEP: `Step B: CRS更新中`
Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 4b, STATE: 🔄 進行中, DETAIL_STEP: `Step B: CRS更新中`

Use the **Agent tool** with `subagent_type=xddp-spec-writer-agent` and pass:
```
CR_NUMBER: {CR}
MODE: update
CRS_FILE: {CR_PATH}/03_change-requirements/CRS-{CR}.md
SPO_DIR: {CR_PATH}/04_specout/
SPO_CROSS_FILE: {CR_PATH}/04_specout/cross/SPO-{CR}-cross.md (pass only if exists)
TODAY: {TODAY}
AUTHOR_NOTE: スペックアウト結果を反映。影響範囲・SP更新。
```
戻ったら `crs-update` を `done` にする（報告の「削除した要素」「追加した要素」「書き換えた要素」を残す）。

Read `~/.claude/skills/xddp-common/procedures/propagate-crs-changes.md`, apply "## Propagate CRS Changes" with:
  CR: {CR}, CR_PATH: {CR_PATH}, TODAY: {TODAY}, REPOS_KEYS: {REPOS_KEYS}, IS_MULTI: {IS_MULTI}, REPOS_MAP: {REPOS_MAP},
  WORKSPACE_ROOT: {WORKSPACE_ROOT}, XDDP_DIR: {XDDP_DIR}, DOCS_DIR: {DOCS_DIR},
  VCS_TYPE: {VCS_TYPE}, VCS_BASE_BRANCH: {VCS_BASE_BRANCH}, VCS_AUTO_BRANCH: {VCS_AUTO_BRANCH}, VCS_BRANCH_PREFIX: {VCS_BRANCH_PREFIX},
  STEP_NUM: 4b, CAN_DEFER: true, ASK_DEFERRED: true, INCLUDE_ADDITIONS: true
→ let `PROPAGATION_NOTE`（空でなければ単位 `propagation` に残す）.
（下流の成果物〔CHD・TM・TSP〕がまだ無ければ何もしない。工程4 を下流の成果物の後でやり直したときだけ見つかる）

## Step C: Regenerate CRS Excel (UR-016)

Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 4a, STATE: 🔄 進行中, DETAIL_STEP: `Step C: Excel再生成中`

Read `~/.claude/skills/xddp-common/procedures/regenerate-crs-excel.md`, apply "## Regenerate CRS Excel" with:
  CR_PATH: {CR_PATH}
  CR: {CR}

## Step C5: Profile Fit Check

0. Let `ESCALATION_SUGGESTED` = `false`（本 Step 内で、工程5を飛ばすプロファイルから工程5を行うプロファイルへの
   切替を勧めたかを保持する。Step D の分岐が参照する）。
1. For each `{repo}` in `AFFECTED_REPOS`, run via Bash:
     `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-04-specout/scripts/specout_bfs.py run-list --repo-dir {CR_PATH}/04_specout/{repo}`
   → 出力 JSON の `adopted_runs` が空でない repo（採用した調査がある repo）について、採用した調査の合算の `seed_direct_file_count` を
   合算して `TOTAL_SEED_DIRECT_FILES`（シードの直接参照ファイル数。変更対象ファイル数の目安）、`confirmed_file_count` を合算して
   `TOTAL_CONFIRMED_FILES`（波及ファイル数。参考値）、`seed_budget_truncated_count` を合算して `TOTAL_SEED_TRUNCATED` とする
   （`bfs-state.json` を直接読んで辞書キーを数えてはならない。決定的処理はスクリプトが担う）。
   採用した調査がある repo が1つもない場合は、「採用した波紋調査が無いため、規模の判定を省略しました」と1行伝えて本 Step C5 全体を
   スキップする。一部の repo だけ採用した調査が0件の場合は、手順2 の通知に
   「{repo…} は採用した波紋調査が無いため数えていません（実際の規模はこれより大きい可能性があります）」を1行添える。
2. Run via Bash:
     `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_profile.py fit-check --workspace-root {WORKSPACE_ROOT} --cr-path {CR_PATH} --seed-direct-files {TOTAL_SEED_DIRECT_FILES}`
   → let `FIT`（stdout の JSON 1オブジェクト。`FIT.PROFILE_WARNINGS` が空でなければ ⚠️ で表示する）。
   Let `ESCALATION_SUGGESTED` = `FIT.defer_step5`。`CHANGES_TEXT` = `FIT.changes` を `、` で連結したもの（空なら「違いはありません」）。
   If `FIT.triggered` = true and `FIT.when` = `over`:
       ユーザーに通知:
       > ⚠️ シードの直接参照ファイル数（{TOTAL_SEED_DIRECT_FILES}。変更対象ファイル数の目安。波及ファイル数は {TOTAL_CONFIRMED_FILES}）が
       > CR プロファイル `{CR_PROFILE}` の目安（{FIT.threshold} ファイル以下）を超えています。
       > {`TOTAL_SEED_TRUNCATED` > 0 の場合: 予算で打ち切った投入シンボルが {TOTAL_SEED_TRUNCATED} 件あるため、実際より少ない可能性があります。}
       > `{FIT.suggest}` への切替を勧めます: `/xddp-set-profile {CR} {FIT.suggest}`
       > 切り替えると変わること: {CHANGES_TEXT}
       > {`ESCALATION_SUGGESTED` = true の場合: 工程5は今のプロファイルでは repo ごとの方式比較を行わないため、切替後に工程5から着手することを勧めます。}
       Run via Bash（同じ文が備考にあれば足さない）:
         `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/xddp_progress.py note-add --cr-path {CR_PATH} --step 4a --text "規模の目安の超過: シードの直接参照ファイル数{TOTAL_SEED_DIRECT_FILES}件（目安{FIT.threshold}以下。{FIT.suggest} を推奨。波及ファイル数{TOTAL_CONFIRMED_FILES}件）"`
   If `FIT.triggered` = true and `FIT.when` = `under`:
       ユーザーに通知:
       > ℹ️ シードの直接参照ファイル数（{TOTAL_SEED_DIRECT_FILES}。変更対象ファイル数の目安。波及ファイル数は {TOTAL_CONFIRMED_FILES}）は
       > `{FIT.suggest}` の目安（{FIT.threshold} ファイル以下）を満たしています。
       > {`TOTAL_SEED_TRUNCATED` > 0 の場合: 予算で打ち切った投入シンボルが {TOTAL_SEED_TRUNCATED} 件あるため、実際より少ない可能性があります。}
       > 以降の工程を `{FIT.suggest}` で進めることもできます: `/xddp-set-profile {CR} {FIT.suggest}`
       > （工程2・3・4は完了済みのためやり直しません。以降に変わること: {CHANGES_TEXT}）
   `FIT.triggered` = false なら通知しない。
3. いずれの通知も処理を停止しない（人が判断する）。

## Step D: Update progress.md

工程4a を最後に ✅ にする（工程4a の更新で再開の記録が消えるため、間で止まっても続きから完了できる）。
1. `xddp_resume.py status` の `notes` から `crs-update`・`propagation` の値を読んでおく（Step E の報告に使う）。
2. `ESCALATION_SUGGESTED` = false で、`STEP5_CROSS_ONLY` = `true` かつ `HAS_CROSS` = false なら:
   Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
     CR_PATH: {CR_PATH}, STEP_NUM: 5, STATE: ⏭️ スキップ（対象外）, DETAIL_STEP: `-`
   （この経路では `/xddp-05-arch` を起動しないため、工程5のスキップを記録する箇所が他に存在しない。
   `HAS_CROSS` = true の場合は工程5で cross DSN のみ生成するため `/xddp-05-arch` を案内する）
3. Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 4b, STATE: ✅ 完了, DETAIL_STEP: `-`,
  ARTIFACT_LINK: `[CRS-{CR}.md](03_change-requirements/CRS-{CR}.md)`
4. Read `~/.claude/skills/xddp-common/SKILL.md`, apply "## Progress Update" with:
  CR_PATH: {CR_PATH}, STEP_NUM: 4a, STATE: ✅ 完了, DETAIL_STEP: `-`,
  ARTIFACT_LINK: `[04_specout/](04_specout/)`
  （STATE = ✅ 完了 のため、スクリプトが `## 備考・メモ` の `⚠️ 工程4a:` 行を自動削除する）,
  NEXT_COMMAND: （`ESCALATION_SUGGESTED` = true の場合）渡さない ／
    （`STEP5_CROSS_ONLY` = `true` かつ `HAS_CROSS` = false の場合）`/xddp-06-design {CR}` ／（それ以外）`/xddp-05-arch {CR}`

If `ESCALATION_SUGGESTED` = true（Step C5 が工程5を行うプロファイルへの切替を勧めた場合）:
  工程5のスキップ記録は行わない（`⬜ 未着手` のまま残す）。人がプロファイルを確定するまで
  工程5の要否が決まらないため、ここでスキップを確定させるとツール自身の切替の勧めを打ち消す。
  Set next command → `プロファイル確定待ち（/xddp-set-profile {CR} {FIT.suggest} で切替、または {CR_PROFILE} のまま続行）`
  （progress.md の「## 次に実行すべきコマンド」欄に上記の文字列を記録する）
  ユーザーに通知:
  > 工程5の扱いはプロファイル確定後に決まります。
  > **切り替える場合:** `/xddp-set-profile {CR} {FIT.suggest}` → `/xddp-05-arch {CR}`
  > **`{CR_PROFILE}` のまま続ける場合:** （`HAS_CROSS` = false）`/xddp-06-design {CR}` ／
  > （`HAS_CROSS` = true）`/xddp-05-arch {CR}`

## Step E: Report in Japanese
Report: repos investigated, waves executed per repo, affected file count per repo, cross/ synthesis result, review rounds.
Step B の spec-writer の報告と `PROPAGATION_NOTE` は、Step D の1. で読んだ値から示す（値が無ければ、この実行で得た値）。
Step B の spec-writer の報告の「削除した要素」（消した ID・タイトル・理由、付記C に残った ID、子の無くなった SR・UR）を、なしでなければそのまま示す。
Step B の spec-writer の報告の「追加した要素」を、なしでなければそのまま示す。
Step B の spec-writer の報告の「書き換えた要素」を、なしでなければそのまま示す（書き換えた SP の下流の場所は共通プロシージャ「## Propagate CRS Changes」が示す）。
Step B の `PROPAGATION_NOTE` が空でなければ、そのまま示す。
加えて repo ごとに次を報告する（値は `specout_bfs.py run-list --repo-dir {CR_PATH}/04_specout/{repo}` の出力・採用した各調査の
`ripple/{名前}/discovery-log.md`・`ripple/{名前}/work/metrics.jsonl`・`ripple/{名前}/work/verify-sweep.json`・`work/ripple-summary.json`・
`work/documented-files.md`・`work/prelim-gap-reviewed.md`・`work/hypotheses/digest.md`・`{CR_PATH}/metrics.jsonl` の `specout_doc_summary` の最新の行から転記する。
自分で数え直さない）:
- 影響仮説（cross 以外）: `{CR_PATH}/04_specout/{repo}/work/hypotheses/digest.md` の1行目（件数の行）と「残った不足:」の行をそのまま転記する（無ければ「影響仮説のファイルが無い」）。
- 波紋調査: 調査ごとに名前・由来・状態・採用の有無（`run-list`）。初回の調査を作らなかった repo は「未実施（人の判断。`work/no-ripple.json`）」、
  `work/ripple-unavailable.json` がある repo は「未実施（判定エンジンを確認できず。`work/ripple-unavailable.json`）」と、下の「**直した後の戻り方**」。
  `ENGINE_INCOMPLETE_REPOS` の repo は「途中（判定エンジンが使えない。環境を直して `/xddp-04-specout {CR}` を再実行すると波ループの途中から続く。
  工程4b の CRS の更新までやり直す）」。
  以下の判定エンジン〜再訪の項目は採用した調査ごとに出す（採用した調査が無い repo は出さない）。
- 同じ呼び出し口の関数（`work/callslot-seeds.json` がある repo だけ。1行）: 選択（`choice` が `none`＝行わない／`recommended`＝おすすめ／
  `selected`＝選択）・シード数（`symbols` の数）・調査 `callslot` の状態と採用の有無（`run-list`。行が無ければ「なし」）。
  `callslot` が採用済みなら「外す場合は `/xddp-investigate {CR} unadopt --name callslot --repo {repo}`」、採用前なら
  「外す場合は `/xddp-investigate {CR} remove --name callslot --repo {repo}`」を添える。
- 追加下調べで資料にしたファイル数（`additional_file_count`）・関係なしと判断したファイル数（`gap_reviewed_unrelated_count`）・
  資料にできなかったシードの直接参照の数（`prelim_gap_count`。うち上限超過 `gap_over_limit_count`）・
  依頼調査で資料にしたファイル数（`requested_file_count`。1件以上のときだけ）。
- 検証スイープの未記録ファイル数（調査ごとの `work/verify-sweep.json` の `unrecorded_hits`。あれば SPO §9 を参照するよう添える）。
- 判定エンジン（`slice` / `rule`）。discovery-log の「## 探索設定」に判定エンジンの警告があればその文面。
  `SWITCHED_REPOS` に入った repo は「Wave {wave} から規則判定に切り替え」。
- LLM 分類に回ったヒット数（`metrics.jsonl` の波ごとの `llm_hits` の合計）。
- 打ち切りの有無（「## 打ち切り記録」の理由別の件数）。`wave-limit` があれば「`SPECOUT_MAX_WAVE_DEPTH` を上げて再実行すると
  続きから探索します」、`hit-budget` / `llm-budget` があれば「`/xddp-investigate {CR} ripple --adopt {シンボル}` で新しい調査として追えます」を添える。
- 予算で打ち切った投入シンボル（「## 予算で打ち切った投入シンボル（Wave N）」の各節の転記。あれば強調する）。
- 要約の拡大による再訪の件数（`metrics.jsonl` の `revisit_count` の合計）。
`HAS_CROSS` = true の場合は、`{CR_PATH}/04_specout/cross/work/cross-propagation-log.json` の `status` = `no-ripple` の要素の数
（初回の波紋調査を作らない repo のため見送ったクロスリポジトリ伝播）を報告する（0 なら省略）。

Read `~/.claude/skills/xddp-common/procedures/check-open-items.md`, apply "## Check Open Items" with:
  CRS_FILE: {CR_PATH}/03_change-requirements/CRS-{CR}.md
  ON_ERROR: continue
→ let `OPEN_COUNT`, `OPEN_ITEMS_NOTE`, `OPEN_IDS`.
`OPEN_ITEMS_NOTE` が空でなければそのまま示し、`OPEN_COUNT` が 1 以上なら次の1行を添える（答えは待たない）:
> 母体調査の結果で決められるものは、次の工程の前に `/xddp-revise {CR} req` で反映できます。

**直した後の戻り方**（`work/ripple-unavailable.json` がある repo があるときに示す）:
> 環境を直した後、波紋調査を足すには次のどちらかを行う:
> - `/xddp-investigate {CR} ripple --adopt --repo {repo} {シンボル…}`: 人の調査として足し、採用すると SPO を仕上げ直す（下調べ資料・人が直した SPO は残る。
>   CRS には反映されないので、必要なら `/xddp-feedback` 等で反映する）。
> - `/xddp-04-specout {CR}` の再実行: 工程4b で CRS を更新した後なので、下調べからやり直しになる（SPO・モジュール資料・候補表・影響仮説は作り直され、
>   人が SPO に加えた直しは消える）。工程4b の CRS の更新までやり直す。
