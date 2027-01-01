# XDDP プロジェクト設定

このファイルをプロジェクトルートに置くことで、XDDPの各フェーズの動作をプロジェクトごとに調整できます。

---

## 成果物ディレクトリ設定

```
XDDP_DIR: xddp
```

XDDP の成果物（CR フォルダ・latest-specs・project-rulebook.md 等）を配置するディレクトリ。
ワークスペースルートからの相対パスで指定する（xddp.config.md と同じディレクトリが基点）。
デフォルト: `xddp`

```
# 例: XDDP_DIR: xddp  →  workspace/xddp/
# 例: XDDP_DIR: repo-A/xddp  →  workspace/repo-A/xddp/  リポジトリ内に置く場合
```

CR番号（CRフォルダ名）は任意の文字列を使用できる（例: `CR-2026-001`、`REQ-42`、`login-fix` 等）。
ただし以下と同名のCRは作成しないこと（同名の場合、CR番号と誤認識される可能性がある）:
- スキルが CR 番号の後に置く引数の語（`rca`・`analysis`・`req`・`specout`・`arch`・`design`・`test`・
  `spec`・`code`・`regression`・`ripple`・`adopt`・`unadopt`・`remove`・`list`・
  `finish`・`document`・`suggest`）
- プロファイル名（組み込みの `full`・`quick` と `xddp-profiles/` の定義名。`/xddp-set-profile` の CR 番号の後に置く語のため）
- `xddp-04-specout` の第2引数以降（`ENTRY_POINTS`＝調査対象の関数名・クラス名等）に指定する予定の文字列
- 予約ディレクトリ名（`latest-specs`・`survey`）

## 知識ハブディレクトリ設定

```
DOCS_DIR: baseline_docs
```

承認済み仕様書・知見ログを集約する中央知識ハブのパス。
ワークスペースルートからの相対パスで指定する（xddp.config.md と同じディレクトリが基点）。
デフォルト: `baseline_docs`

```
# 例: DOCS_DIR: baseline_docs  →  workspace/baseline_docs/
# 例: DOCS_DIR: repo-A/baseline_docs  →  workspace/repo-A/baseline_docs/  リポジトリ内に置く場合
```

---

## 開発モード設定

```
DEVELOPMENT_MODE: change
```

開発モードを指定する。
- `change`（デフォルト）: 既存コードへの変更（通常の CR）。工程4（スペックアウト）を実行する
- `new`: 新規開発（母体コードが存在しない状態からの開発）。工程4（4a・4b）をスキップする。
  また CRS・CHD・TSP の成果物文法が新規開発向けに切り替わる: CRS の仕様（SP）は
  Before/After 対比ではなく単一の「仕様」記述になり、CHD の Before 設計・回帰確認項目、
  TSP の回帰テストは「新規コンポーネント間の依存整合性」の確認に置き換わる
  （既存動作が存在しないため）。
- `defect`: 不具合の修正。`change` と同じ工程を通る。工程1で `/xddp-01-req-assist` が原因を調べ、人と対策の方向性を決めてから要求書を下書きする

この値はワークスペースの既定値である。CR ごとの値は `/xddp-01-init --mode {値}` で指定し、progress.md の `**開発モード：**` 行に入る
（行があればこの設定より優先する。工程の途中で変える場合は人がその行を書き換える）。
上の3つ以外の値は `change` として扱い、警告を出す。

```
# 例: 既存システムへの機能追加 → DEVELOPMENT_MODE: change（デフォルトのため省略可）
# 例: ゼロからの新規開発       → DEVELOPMENT_MODE: new
# 例: 不具合の修正が主         → DEVELOPMENT_MODE: defect（CR ごとに /xddp-01-init --mode で選ぶのが通常）
```

---

## CR プロファイル設定

```
CR_PROFILE: full
```

`CR_PROFILE` は新しい CR に使う CR プロファイル（工程テーラリング）の名前を指定する（デフォルト: `full`）。
`DEVELOPMENT_MODE`（開発モード）とは直交する別軸であり、両者は独立に設定する。
個別の CR では `/xddp-01-init` の `--profile` 引数で上書きできる。工程途中での切替は `/xddp-set-profile` を使用する。

組み込みのプロファイル:
- `full`（デフォルト）: 標準の工程をすべて実行する。
- `quick`: 工程2+3を統合・工程4の文書記載量を簡略化・工程5の per-repo 方式比較を省略する軽量パス
  （マルチリポジトリで cross SPO がある場合、工程5では cross DSN のみ生成する）。
  AI レビューは工程2・4a・6a で1ラウンドとし、工程4a・6a・9 のレビュアーの合格基準は網羅性のみ緩和する。
  工程11（latest-specs の更新）と `/xddp-close`（昇格・project-rulebook の抽出）は省略しない。
  適用基準例：変更ファイル数5以下・単一機能・外部I/F変更なし・既存テスト修正のみ。

```
# 例: 小規模な修正・タイポ修正 → CR_PROFILE: quick（または /xddp-01-init --profile quick）
```

**独自のプロファイル:** `{ワークスペースルート}/xddp-profiles/{名前}.json` に置く（名前は小文字・数字・ハイフンだけ。
`full`・`quick` は名乗れない。ファイル名と `name` を一致させる）。`base` で他の定義を引き継ぎ、違う値だけを書く:

```
{
  "name": "quick-strict-review",
  "base": "quick",
  "description": "quick だがレビューは設定どおりのラウンド数・通常の基準で行う",
  "steps": {
    "4a": { "review_rounds": null, "light_review": false },
    "6a": { "review_rounds": null, "light_review": false }
  }
}
```

選べる値（これ以外のキー・値は誤り。書かないキーは `base` の値、`base` が無ければ既定〔full と同じ〕になる）:

| キー | 値 | 既定 | 意味 |
|---|---|---|---|
| `steps.2.merge_crs` | `true`/`false` | `false` | 工程2で ANA と CRS をまとめて作り、工程3を飛ばす |
| `steps.2.review_rounds` | 1以上の整数／`null` | `null` | `merge_crs: true` のときの CRS の AI レビューのラウンド数（`null` は `REVIEW_MAX_ROUNDS.CRS` どおり） |
| `steps.4a.spo_detail` | `full`/`brief` | `full` | SPO の記載量。`brief` は図を `standard` まで・シーケンス図を `module` だけ・§5.2 を代表例にする |
| `steps.4a.review_rounds`・`steps.6a.review_rounds` | 1以上の整数／`null` | `null` | AI レビューのラウンド数（`null` は `REVIEW_MAX_ROUNDS.*` どおり。設定が明示的に `0` なら `0`） |
| `steps.4a.light_review`・`steps.6a.light_review`・`steps.9.light_review` | `true`/`false` | `false` | レビュアーの合格基準を網羅性だけ緩める |
| `steps.5.run` | `run`/`cross-only` | `run` | `cross-only` は repo ごとの方式比較を飛ばし、cross SPO があるときは cross DSN だけ作る |
| `steps.6a.light_doc` | `true`/`false` | `false` | 単一の設計案にし、確認項目を絞る |
| `steps.6a.regression_max_distance` | 1以上の整数／`null` | `null` | 回帰の候補の距離の上限（`null` は限らない） |
| `fit_check` | `{"when": "over"/"under", "seed_direct_files": 整数, "suggest": 定義名}`／`null` | `{"when": "under", "seed_direct_files": 5, "suggest": "quick"}` | 工程4の終わりの規模の判定。シードの直接参照ファイル数が目安を超えたら（`over`）／以下なら（`under`）`suggest` への切替を勧める。`null` は判定しない |

- `base` の展開: `steps` は工程ごとにキー単位で重ね、`null` を書けば `null` で上書きする。`fit_check` は丸ごと置き換える。`name`・`description` は引き継がない。`base` は5段まで
- 検査: `python3 ~/.claude/skills/xddp-common/scripts/xddp_profile.py validate --workspace-root .`（`--name {名前}` で1つだけ）。
  `describe --workspace-root . --name {名前} [--compare {名前}]` で要約・違いを、`list --workspace-root .` で一覧を見られる
- CR の写し: CR を始めたとき（`/xddp-01-init`）と切り替えたとき（`/xddp-set-profile`）に、定義を `{CR}/profile.json` に写す。
  以降の工程は写しを読むので、**定義ファイルを書き換えても `/xddp-set-profile {CR} {名前}` で写し直すまでその CR には効かない**
- CR の途中で読んだ定義に誤りがあれば、`full` で続けて ⚠️ を出す。`--profile`・`/xddp-set-profile` で名前を指定したときは、誤りを伝えて止める

---

## 0. リポジトリ設定

```
REPOS:
  repo-a: ../repo-a
```

対象リポジトリのパスマッピング。
パスはこのファイル（xddp.config.md）からの相対パス、または絶対パスで指定する。

**【重要】記載するリポジトリの選択:**
この作業セッションで修正可能性があるリポジトリのみ列挙する（例: VSCode ワークスペースに追加したリポジトリ）。
全リポジトリを列挙するのではなく、関係するものだけに絞ること。
XDDP の各フェーズはここに列挙された全リポジトリをスペックアウト・設計・実装対象として扱う。

**エントリ数による動作切り替え:**
- 1エントリ → シングルリポジトリ相当。`cross/` 成果物は生成しない
- 複数エントリ → マルチリポジトリ相当。`cross/` 成果物（SPO・DSN・CHD・TSP・TRS・latest-specs/cross）を生成する

```
# 1エントリ（シングルリポジトリ）の例:
# REPOS:
#   my-app: ../my-app

# 複数エントリ（マルチリポジトリ）の例:
# REPOS:
#   tasksaas-api: ../tasksaas-api
#   tasksaas-worker: ../tasksaas-worker
#   tasksaas-notify: ../tasksaas-notify
#   tasksaas-shared: ../tasksaas-shared
```

**【重要】キー名の制約:**
- 左辺キーはリポジトリの実際のフォルダ名をそのまま使うこと（省略名禁止）
  - OK例: `tasksaas-api: ../tasksaas-api`（フォルダ名と一致）
  - NG例: `api: ../tasksaas-api`（省略名のため不可）
- **`cross` は予約名のため REPOS: のキーとして使用禁止。**
  `cross/` ディレクトリはシステムが自動生成するクロスリポジトリ成果物の格納先であり、
  リポジトリ名との衝突を防ぐため予約されている。
- **`defect-cases` は予約名のため REPOS: のキーとして使用禁止。**
  `{DOCS}/defect-cases/` は不具合事例（ワークスペース全体で1つ）の置き場所で、`{DOCS}/{repo}/` と同じ階層にあるため。

---

## 1. スペックアウト設定

### スペックアウト検索設定

```
SPECOUT_EXCLUDE_PATTERNS: tests/,test/,__tests__/,spec/,specs/,__mocks__/,fixtures/,vendor/,node_modules/
```

Discovery BFS でプロダクションコード以外を除外するパターン（カンマ区切り）。
書き方ごとの意味は検索ツール（index / grep / rg）によらず同じ:

| 書き方 | 意味 |
|---|---|
| `/` で終わり、途中に `/` を含まない（`tests/`） | パスのどの階層でも、その名前のディレクトリの配下を除く |
| `/` で終わり、途中に `/` を含む（`lib/legacy/`） | リポジトリのルートからのパスが、そのディレクトリの配下なら除く |
| `/` で終わらない（`*.pb.c`、`gen/*.c`） | `/` を含まなければファイル名に、含めばルートからのパスに対する glob で除く |

一致するファイルが無いエントリは、discovery-log の「## 探索設定」に警告が残る（書き間違いに気づけるようにするため）。
デフォルト: `tests/,test/,__tests__/,spec/,specs/,__mocks__/,fixtures/,vendor/,node_modules/`

**注意:** スペックアウトはプロダクションコードだけを対象にする（テストコードは調べない）。
除外パターンは調査と結果の量を抑えるための既定である。`/xddp-investigate document` で人が名指しした対象は、除外パターンに一致しても調べる。

```
# SPECOUT_INCLUDE_EXTENSIONS: .py,.go,.ts,.java,.kt,.swift,.rs,.cpp,.c,.h
```

Discovery BFS で検索対象とするファイル拡張子（カンマ区切り）。
index では索引を作るときに拡張子で絞り、grep / rg では `--include` / `-g` オプションに展開される。
空の場合は全ファイルを対象とする（オプションなし）。
デフォルト: 空（全ファイル）

```
# 例: .py,.go の場合は Python と Go ファイルのみを検索対象とする
```

```
SPECOUT_MAX_WAVE_DEPTH: 6
```

Discovery BFS で調べる波の数（探索の起点の波から数える。初回は第0波から数えて、`6` なら第0〜5波）。
上限に達したら一時停止せず、残りのシンボルを discovery-log の「## 打ち切り記録」（理由 `wave-limit`）に残して
自動完了する。波紋調査の目的は影響する機能の特定であり、調べきる必要はない。
- 上げて `/xddp-04-specout {CR}` を再実行すると、探索中・完了済みのどちらのリポジトリにも新しい上限が反映され、
  打ち切ったところから探索を続ける。
- 下げた場合は、その CR の探索で使っている値のまま続ける（調べ終えた波を取り消さない）。
- シンボルを足して調べる場合は `/xddp-investigate {CR} ripple --adopt {シンボル}` で新しい調査を作る（新しい調査は第0波から
  上限の波数まで調べる）。
デフォルト: `6`

### 同じ呼び出し口の関数（工程4a のシード確認）

```
SPECOUT_CALLSLOT_MAX_PER_FIELD: 30
SPECOUT_CALLSLOT_MAX_WAVE_DEPTH: 2
```

採用したシードが関数ポインタの欄に登録されている（例: `ops_a->on_connect = a_on_connect;`）とき、同じ欄に登録される別の関数
（例: `ops_b->on_connect = b_on_connect;` の `b_on_connect`）を「同じ呼び出し口の関数」としてシード確認で示す。
欄の関数は同じ箇所（例: `(*ops->on_connect)(ops);`）から呼ばれるため、シードと同じ変更が要ることがあるが、呼び出しが
関数ポインタ経由のため、波紋調査ではシードから届かない。調べるかはシード確認で人が repo ごとに選ぶ（既定は行わない。
「おすすめで行う」のおすすめは、シードの本体と同じ関数・変数・定数を使う同じ呼び出し口の関数）。行う場合は初回とは別の
波紋調査 `callslot` として調べて採用する（`/xddp-investigate {CR} unadopt --name callslot --repo {repo}` で SPO から外せる）。
- `SPECOUT_CALLSLOT_MAX_PER_FIELD`: 1つの欄のおすすめがこの件数を超えたら、その欄の関数はおすすめにしない（件数だけを示す）。
  `0` で無制限。デフォルト: `30`
- `SPECOUT_CALLSLOT_MAX_WAVE_DEPTH`: 同じ呼び出し口の関数の調査 `callslot` の波数（初回の調査の `SPECOUT_MAX_WAVE_DEPTH` とは別）。
  深く調べる場合は、工程4a の後に `/xddp-investigate {CR} ripple --adopt --repo {repo} {シンボル…}` で別の調査を作る。
  デフォルト: `2`（第0〜1波）

### 1波の予算と判定エンジン

```
SPECOUT_WAVE_HIT_BUDGET: 10000
SPECOUT_LLM_HIT_BUDGET: 160
SPECOUT_SLICE: auto
SPECOUT_SLICE_H_AS: auto
# SPECOUT_SLICE_IGNORE_CALLS: log_\w+|xmalloc|xfree|assert
# SPECOUT_SLICE_PYTHON_BIN: .venv/bin/python3
```

- `SPECOUT_WAVE_HIT_BUDGET`: 1波で処理するヒットの予算（dedup・フィルタの後の件数。複数のシンボルに当たる行は1回だけ数える）。`0` で無制限。超えた場合は、
  関数シンボル → 値シンボル（グローバル変数等）、各々ヒットの少ない順に予算に収まるシンボルを採り、残りを
  「## 打ち切り記録」（理由 `hit-budget`）に残す。打ち切ったシンボルは `/xddp-investigate {CR} ripple --adopt {シンボル}`
  で新しい調査として追える。判定エンジン・検索ツールによらず同じ値。デフォルト: `10000`
- `SPECOUT_LLM_HIT_BUDGET`: 1波で LLM 分類に回すヒット（関数の範囲を決定的に取れない言語のヒット）の上限。`0` で
  無制限。同じ行は1回だけ数える（1行に複数のシンボルがあればシンボルごとに判定するので、判定の件数はこの値を超えうる）。超えた分は「## 打ち切り記録」（理由 `llm-budget`）に残す。暫定値（`SPECOUT_CLASSIFY_CHUNK_SIZE` 40 ×
  `SPECOUT_CLASSIFY_PARALLEL` 4 ＝ 1バッチ分）。デフォルト: `160`
- `SPECOUT_SLICE`: 判定エンジン。`auto`＝tree-sitter があればスライス判定（関数内の静的スライス。グローバル変数の読み手・
  関数の外の値も追う）、無ければ規則判定（標準ライブラリのみ。ヒット行を含む関数を追う）。`off`＝常に規則判定。
  どちらも C / C++ / Python のヒットに LLM を使わない（それ以外の言語のヒットは LLM 分類に回る）。
  デフォルト: `auto`
- `SPECOUT_SLICE_IGNORE_CALLS`: スライス判定で影響なしとみなす呼び出しの正規表現（関数名に完全一致。例: ログ出力・
  メモリ確保・assert の関数名）。プロジェクト固有の共通基盤による探索の広がりを抑える。デフォルト: 空
- `SPECOUT_SLICE_H_AS`: `.h` を C / C++ のどちらで解析するか（`auto` / `c` / `cpp`）。`auto` は C++ のソース
  （`.cc` `.cpp` `.cxx` `.hpp` `.hh` `.hxx`）があれば `cpp`。デフォルト: `auto`
- `SPECOUT_SLICE_PYTHON_BIN`: tree-sitter を入れた Python のパス（`MD2EXCEL_PYTHON_BIN` と同じ扱い）。`specout_slice.py`
  の実行（規則判定を含む）に使う。デフォルト: 空（`python3` を自動検出）
  この Python で判定エンジンの確認が失敗しても止めず、設定しない場合と同じ Python で続ける。それでも失敗すれば、判定エンジンを使う
  検査（波紋調査・写しの追跡の候補・一緒に直す候補）を飛ばして進む。どちらも ⚠️ で示し、成果物と progress.md の履歴に残す。
  fallback 先に tree-sitter が無いと、その実行で新しく始めた波紋調査は規則判定で記録され、パスを直しても変わらない。

```
# tree-sitter のインストール例（SPECOUT_SLICE_PYTHON_BIN に venv の Python を指定する場合）:
# python3 -m venv .venv && .venv/bin/pip install -r ~/.claude/skills/xddp-04-specout/scripts/requirements-slice.txt
```

予算・判定エンジンの設定（`SPECOUT_WAVE_HIT_BUDGET`・`SPECOUT_LLM_HIT_BUDGET`・`SPECOUT_SLICE*`）は、探索の開始時
（状態ファイルの作成時）の値で波紋調査ごとに固定され、CR の途中で変えても反映されない（新しく作る調査には反映される）。
工程4a の初回の調査に反映するには、`specout_bfs.py run-remove --repo-dir {XDDP_DIR}/{CR}/04_specout/{repo} --run initial --today {日付}` で
初回の調査を取り除き、`SPO-{CR}-funcmap.md` を削除して `/xddp-04-specout {CR}` を再実行する（シード確認から始まる）
（例外: 探索の途中で tree-sitter を使えなくなった場合は、再実行時に人が選べば規則判定に切り替えて続けられる）。

### 参照解決バックエンド

```
SPECOUT_BACKEND: auto
# 参照解決バックエンド。auto=index（識別子索引。索引で引けないシンボルは rg、無ければ grep）。grep / rg は明示指定。
# ctags / global / lsp は段階2以降で実装（未実装・バイナリ不在時は grep フォールバックし discovery-log に警告記録）。
# REPOS 単位上書き（任意）: SPECOUT_BACKEND.{repo}: global 等（未指定はこのグローバル値を継承）。
# SPECOUT_BACKEND_BIN: （予約・段階2以降）静的バックエンドの外部バイナリパス。
```

Discovery BFS の参照解決（シンボルが参照されている箇所の探索）に使うバックエンド。
- `auto`（デフォルト）/ `index`: 起動のたびにリポジトリ全体の識別子と `root.field`（`root.field` / `root->field`）の
  索引を作り、辞書の参照で検索する（標準ライブラリのみ）。git 管理下のリポジトリでは `.gitignore` の対象を読まない。
  識別子・`root.field` 以外の形のシンボル（`Foo::bar`・`$var`・ファイルパス等）は、`rg` があれば `rg`、無ければ `grep` に
  委譲して検索する。
- `grep` / `rg`: 明示指定（索引を作らない）。`rg` を指定して rg が不在の場合は grep へフォールバックし discovery-log に
  警告を記録する。`root.field` 形式のシンボル（スライス判定が返すグローバル構造体のフィールド）は、`root.field` /
  `root->field`（間の空白を許す）に一致するパターンで検索する（`index` と同じ行に一致する）。
- `ctags` / `global` / `lsp`: 型情報を用いた静的解析バックエンド（段階2以降で実装予定）。
  現時点では未実装のため grep へフォールバックし、discovery-log と bfs-state.json に警告を記録する（無音の縮退はしない）。

マルチリポジトリで言語が異なる場合は、REPOS エントリごとに `SPECOUT_BACKEND.{repo}: {backend}` で上書きできる
（未指定はグローバル `SPECOUT_BACKEND` を継承）。解決順は「`SPECOUT_BACKEND.{repo}` → `SPECOUT_BACKEND` → `auto`」。
デフォルト: `auto`。

### 変更の中心の目安（CR 分割警告・追加下調べの上限）

```
SPECOUT_MAX_AFFECTED_FILES: 20
```

シードが直接参照するファイル（変更の中心の目安）の数がこの値を超えたら、CR の分割を推奨する警告を出す
（調査は続け、判断は人が行う）。
また、波紋調査でシードが直接参照するのに下調べの資料に無いファイルが見つかったとき、自動で追加下調べするのは
repo ごとの累計でこの件数までとし（再実行しても、この値を上げない限り累計を超えて追加下調べしない）、
超えた分は SPO §5.0 の ⚠️ と §9 で知らせる。件数はシードの呼び出し元の数に比例するため、よく使われる関数を
シードにすると多くなる。デフォルト: 20

### モジュールファイル分割ライン

```
SPECOUT_MAX_FILES_PER_MODULE: 10
```

Discovery BFS では、LLM 分類に回るヒット（関数の範囲を決定的に取れない言語）のシンボルのうち、ヒットしたファイル数が
この値を超えるものを代表行に縮退し、高ノイズとして波及を止める（スライス判定・規則判定のヒットには適用しない。
1波の予算が代わりを担う）。
資料（SPO）では、文書化済みファイル台帳の件数で配置を決める（波紋調査で届いただけのファイルは数えない）。
全体の件数がこの値以下なら SPO 本体（§2.A…）に書き、超えたら `modules/` にモジュールごとに分ける。
あるモジュールの件数がこの値を超えたら、そのモジュールのスペックアウトファイルをサブモジュール（サブディレクトリ）単位に分割して出力する。
分割へは一方向にだけ移し、戻さない。
分割後の構成:
  - `modules/{module-name}-spo.md` → インデックス（概要 + サブモジュールへのリンク表）
  - `modules/{module-name}/{subdir}-spo.md` → サブモジュール個別詳細
サブディレクトリが存在しない場合（全ファイルがモジュールルートに集中）は分割せずそのまま出力する。
デフォルト: 10

### スペックアウトのヒット事前フィルタ

```
SPECOUT_HIT_FILTER: conservative
```

Discovery BFS が拾ったヒット行を、判定へ渡す前に保守的に削減するモード。
- `conservative`（デフォルト）: 「行全体が行コメント」のヒットのみ除外する（トークン削減）。コメントマーカーは
  拡張子から言語別に解決し、C/C++ の前処理指令（`#define`/`#include`/`#ifdef`）は除外しない。未登録・曖昧
  拡張子は除外しない（安全側）。過去波で分類済みの同一ロケーション（同一スコープ種別）の再出現も除外する（dedup）。
- `off`: 除外を一切行わない（旧挙動）。フィルタが真の参照を落とす懸念がある場合の退路。

除外・dedup した行は discovery-log.md の「## フィルタ除外一覧」に全件記録され、件数一致検証は
「生 = 記録 + dedup除外 + フィルタ除外 + noise-collapse除外」で照合される（漏れの監査が可能）。
「フィルタ除外」には1波の予算（`hit-budget` / `llm-budget`）で除いた件数も含まれる（予算で除いた行は
「## フィルタ除外一覧」ではなく「## 打ち切り記録」にシンボル単位で記録される）。
デフォルト: conservative

### スペックアウトの並列分類（チャンク分割）

```
SPECOUT_CLASSIFY_CHUNK_SIZE: 40
SPECOUT_CLASSIFY_PARALLEL: 4
```

LLM 分類に回るヒット（関数の範囲を決定的に取れない言語のヒット。C / C++ / Python のヒットはスライス判定・
規則判定で LLM を使わずに判定する）が多い場合、classification（LLM 意味判定）をチャンク分割して並列
サブエージェントで判定し、壁時計レイテンシを短縮する（トークン総量はほぼ不変。並列化は時間短縮であって
トークン削減ではない）。

- `SPECOUT_CLASSIFY_CHUNK_SIZE`: 1チャンクに含めるヒット行数の目安（ファイル単位グルーピング後の
  貪欲詰め。同一ファイルのヒットは同一チャンクに入る）。`0` を指定すると分割を完全に無効化し、常に
  単一チャンク（分割前と同一の分類）に戻る（退路の担保）。波のヒット数がこの値以下の波は分割しない。
  デフォルト: 40
- `SPECOUT_CLASSIFY_PARALLEL`: classifier サブエージェントの同時起動数上限（対象波の全リポジトリの
  チャンクを合算した値。マルチリポジトリでもリポジトリ間の並列度を維持する）。超過分はバッチに
  分けて順次起動する。デフォルト: 4

いずれも「起動オーバーヘッドと分割効果の釣り合い」を見た初期値であり、実測に基づく確定値ではない。
運用しながら見直すことを想定した暫定値である。

### 調査粒度

```
SPECOUT_DIAGRAM_LEVEL: standard
```

スペックアウト資料に作る図の範囲。主に、モジュール資料（`modules/{モジュール名}-spo.md`。統合パスでは `SPO-{CR}.md` の `### 2.A.8` …）の
「4. モジュール内ダイアグラム」のどの節を作るかを決める。以下から選択：
- `minimal` : 必須図（下記）だけ。ほかの節は「対象外」
- `standard`: 状態遷移図（4.1）・データ型関連図（4.2）・データ構造（4.3）。複雑なロジックがあるモジュールでは PAD（4.4）も作る
- `full`    : `standard` ＋ PAD（4.4）・データアクセスマトリクス（4.6）・データモデル（4.7）

ほかに効く場所:
- サブモジュールに分けたモジュール資料の索引: サブモジュール間のデータ型関連図（クラス関係図）は `minimal` では作らない。
  サブモジュール間のデータアクセスマトリクス・データモデルは `full` のときだけ作る
- SPO サマリーの §4.3（データモデル）・§4.4（データアクセスマトリクス）: `full` のときだけ作る（下の「重要」）
- マルチリポジトリ CR の cross の SPO（`SPO-{CR}-cross.md`）の 7（データアクセスマトリクス）・8（データモデル）:
  `full` のとき、またはリポジトリ間で同じリソースへの並列書き込み（7）・データ構造の変更（8）があるときに作る
- `/xddp-survey` の調査資料: specout と同じ解釈で図の粒度を決める（`xddp-survey-agent`）

設定に関わらず作るもの:
- 必須図: 調査の経路が指定するモジュール（下調べではシード候補の定義を含むモジュール、追加下調べ・依頼調査では資料にするファイルの
  モジュール）では、変更の種類に応じてデータ構造（4.3）・データ型関連図（4.2）・モジュール内シーケンス図（4.5）を作る
  （`minimal` でも省略しない）。モジュール内シーケンス図（4.5）は、必須図のときだけ作る
- 機能ソースコード対応表（SPO サマリーの §6・`SPO-{CR}-funcmap.md`）

CR プロファイルの工程4a の `spo_detail` が `brief`（組み込みの `quick` 等）のときは、`full` を指定しても `standard` として扱う
（`minimal` はそのまま）。

**重要:** `full` 以外（`standard`〔既定〕・`minimal`、および `brief` のとき）では、SPO サマリーの §4.3（データモデル）と
§4.4（データアクセスマトリクス）が「対象外」となるため、`latest-specs/{repo}/overview/data-model.md` と
`latest-specs/{repo}/overview/crud.md` は生成されません。
データモデル・データアクセスマトリクスを知識ベース（latest-specs）に蓄積したい場合は `full` に設定してください。

### シーケンス図の粒度

```
SPECOUT_SEQUENCE_LEVELS: module, class
```

シーケンス図を、どのエンティティレベルで書くかをカンマ区切りで指定。複数指定した場合はレベルごとに独立したシーケンス図を生成する。
このレベルで書くシーケンス図:
- SPO サマリーの「3. モジュール間シーケンス図」（必須と判定されたときに作る）
- サブモジュールに分けたモジュール資料の索引の「サブモジュール間シーケンス図」
- マルチリポジトリ CR の cross の SPO（`SPO-{CR}-cross.md`）の「3. シーケンス図」。`repository` を含むときだけ作る
- `/xddp-survey` の調査資料の「4.5 モジュール内シーケンス図」（調査範囲の主要な処理の呼び出しフロー）
CR プロファイルの工程4a の `spo_detail` が `brief`（組み込みの `quick` 等）のときは、`module` だけに絞る（`module` を含まない設定ならそのまま）。
そのため `brief` のときは、`module` と `repository` をともに含む設定では `repository` が外れ、cross の SPO の「3. シーケンス図」は作られない。

指定可能なレベルと用途:
- `repository` : リポジトリ間の通信・連携のフロー。マルチリポジトリ CR の cross の SPO の「3. シーケンス図」は、このレベルを含むときだけ作る。
                 例（それぞれが別のリポジトリにある場合）: サービス間の通信／ECU 間のバス通信・ファームウェアとホスト側ツールの通信／
                     基幹システムと周辺システムのファイル・バッチ連携／計算ジョブ間・プロセス間のデータの受け渡し／
                     ゲームのクライアントとサーバーの通信
                 マルチリポジトリ CR（`REPOS:` が2つ以上）で、リポジトリ間の呼び出しの流れを残したい場合に追加する。
                 シングルリポジトリでは cross の SPO を作らないため、省略推奨。
- `module`     : モジュール／パッケージ間の呼び出しフロー。
                 変更が他モジュールへ波及するか把握でき、影響範囲分析に直結する。
                 XDDPの波紋検索と最も相性が良い。
- `file`       : ソースファイル間の呼び出しフロー。
- `class`      : クラス間のメソッド呼び出しフロー。
                 設計書（CHD）のBefore/After記述の根拠になり、設計工程への橋渡しになる。
- `function`   : 関数／メソッド間の詳細呼び出しフロー。
                 詳細すぎて保守コストが高くなるため、複雑なアルゴリズムや
                 非同期処理など特定箇所に限定するのが一般的。

デフォルト: `module, class`

### クロスリポジトリ伝播探索

```
SPECOUT_CROSS_PROPAGATE: true
```

Step A-cross（クロスリポジトリ SPO 統合）が識別した「あるリポジトリが提供し、別のリポジトリが消費する
シンボル」について、消費リポジトリ側で1ラウンドだけ、新しい波紋調査（`cross-{提供 repo}-{n}`）を作って採用する
かどうか。マルチリポジトリ CR（`REPOS:` が2エントリ以上）でのみ意味を持つ
（シングルリポジトリでは常に無効）。

追加探索は消費リポジトリの Document 成果物（`SPO-{CR}.md`・funcmap 等）を更新するが、その結果さらに
別のリポジトリへ提供されているシンボルが見つかっても、連鎖的な追跡は行わない（CR 単位で1ラウンドで
打ち切り。`/xddp-04-specout {CR}` を再実行しても、過去に追加探索したリポジトリを提供元とする新規の
共有インタフェースは自動の追加探索対象から除外され、その旨が通知される）。
連鎖を追いたい場合は `/xddp-investigate {CR} ripple --adopt --repo {repo} {symbol}` を人が実行すること。

`false` にすると、Step A-cross は共有インタフェースの識別・文書化（`cross/SPO-{CR}-cross.md`）は
従来どおり行うが、消費リポジトリへの追加探索（`cross/work/cross-propagation-targets.json` の生成含む）は
行わない。

デフォルト: `true`

### シード確認

```
SPECOUT_SEED_GATE: true
```

波紋調査（Discovery BFS）の前に、シード候補表を人が確認するかどうか（`true` / `false`）。
- `true`（デフォルト）: 候補表を提示し、人が採用・除外・追加を確定するまで待つ。repo ごとに波紋調査を行わないことを選べる
  （その repo は下調べ資料で工程4a を完了する）。「中断する」も選べる。
- `false`: 確認せず、全 repo で波紋調査を行う。ただし採用が0件、または採用した全候補がヒット過多
  （一般語の疑い）か予算超過（1波の予算を超えるため第0波で丸ごと打ち切られる）の repo がある場合は、設定によらず確認を求める。

シード候補の質は、使うモデルと母体コードに依存する。`metrics.jsonl` の `prelim_summary` で
`human_added_count`・`human_removed_count`・`bfs_only_file_count` が継続して小さい場合は `false` を検討できる。
CR 単位で上書きする引数はない。

デフォルト: `true`

---

## 2. レビュー設定

### AIレビュー最大回数

成果物種別ごとに AI レビューループの最大回数を指定する。
この値を超えても未解決の指摘が残る場合は警告を出して人間レビューゲートへ進む。

```
REVIEW_MAX_ROUNDS:
  ANA: 2
  CRS: 2
  SPO: 3
  DSN: 2
  CHD: 2
  TSP: 2
  SPEC: 2
  PLAN: 3
  RCA: 2
```

種別の対応：`ANA`=要求分析、`CRS`=変更要求仕様書、`SPO`=スペックアウト、
`DSN`=実装方式設計書、`CHD`=変更設計書、`TSP`=テスト仕様書、`SPEC`=最新仕様書（全リポジトリ・cross/ 共通）、
`PLAN`=実装プランレビュー（xddp-plan-review スキル用）、`RCA`=原因調査報告（`/xddp-01-req-assist` の種別 `defect`）

```
FIX_STRATEGY:
  PLAN: ideal
  ANA: balanced
  CRS: balanced
  SPO: balanced
  DSN: balanced
  CHD: balanced
  TSP: balanced
  RCA: balanced
```

`FIX_STRATEGY` は AI レビューで指摘された問題の修正方針を工程種別ごとに指定する。
- `ideal`（PLAN デフォルト）: 複数案がある場合、影響範囲が広くても本来あるべき姿（理想状態）の案を選択する。
- `balanced`（その他デフォルト）: 複数案がある場合は人に確認する（xddp-plan-review のみ有効。AI による修正〔修正エージェント、SPO と cross の成果物のその場の修正〕では `ideal` と同等に動作する）。
- `efficiency`: 複数案がある場合、最小インパクトの案を選択する。
- どの値でも、`xddp-plan-review` は、プランの一部を範囲から外すかどうかを人に確認する。

`REVIEW_MAX_ROUNDS` と同様に種別ごとに設定し、未記載の種別は上記デフォルト値を使用する。
`SPEC` は使わない（工程11・`xddp-survey` の自動修正は種類を限った指摘を1回だけ直し、直し方を選ばないため）。

---

## 3. テスト設定

### テストフレームワーク

```
TEST_FRAMEWORK: auto
```

使用するテストフレームワークを指定。`auto` の場合はソースコードから自動検出する。
例: `pytest`, `unittest`, `JUnit`, `Jest`, `Vitest`, `Go testing`, `RSpec`

`REPOS:` に複数リポジトリが定義されている場合、リポジトリごとに個別指定できる
（指定のないリポジトリは `TEST_FRAMEWORK` にフォールバック）。

```
# TEST_FRAMEWORK_REPOS:
#   api: pytest
#   worker: pytest
#   notify: pytest
#   shared: pytest
```

### テストケース粒度

```
TEST_CASE_MAX_COUNT: 50
```

テストケース数がこの値を超えたら CR 分割の警告を出す。
デフォルト: 50

```
TEST_COVERAGE_TARGET: C1
```

目標カバレッジの**種別**。以下から選択：
- `C0` : ステートメントカバレッジ
- `C1` : ブランチカバレッジ（デフォルト）

閾値（何%以上で合格とするか）は `TEST_COVERAGE_TARGET` ではなく、後述の `MIN_COVERAGE` が決定する。

```
MIN_COVERAGE: 80
```

`MIN_COVERAGE` はカバレッジ（TEST_COVERAGE_TARGET で指定した種別）の合格閾値（%）。
この値以上でテスト自動合格。未満の場合は人が A（承認）/ B（テスト追加）を選択する。
デフォルト: `80`

```
# 例: 100 → すべてのコードパスを網羅しないと自動合格しない（厳格モード）
# 例: 0 → TC 全パスのみで自動合格する（カバレッジ未計測環境向け）
# 移行注意: 本設定導入前の旧動作は 100% 強制だった。従来の動作を維持する場合は 100 に設定。
```

```
TEST_BOUNDARY_VALUES: true
```

境界値テストケース（min / min+1 / max-1 / max）を生成するか。
デフォルト: `true`

```
TEST_REGRESSION: true
```

CHD Section 7 の確認種別「回帰」の行から回帰テストケースを生成するか（回帰の行は工程6 Step A3 が書く。この設定は工程6 には効かない）。
デフォルト: `true`

---

## 4. 設計（CHD）ファイル分割設定

```
DESIGN_MAX_SP_PER_FILE: 10
```

1つのUR内のSP数がこの値を超える場合、CHD生成をバッチファイルに分割する
工程6 の後に CRS に足した SP の置き先（最後のバッチが満杯なら新しいバッチ）を決めるのにも使う。
（`CHD-{CR}-{UR-ID}.md` → `CHD-{CR}-{UR-ID}-1.md`, `-2.md`, ...）。
1回の `xddp-designer-agent` 呼び出しが処理するSP数の上限。
デフォルト: `10`

**注（暫定値であることの明示）:** この `10` という値は、1SPあたりの平均出力トークン数からの
厳密な逆算ではなく暫定値である。運用しながら実測（実際に出力欠落が起きた／起きなかったCRの規模）に
基づき調整する前提の値である。欠落が観測された場合は値を下げ、逆に小規模CRで過剰にファイルが
分割される場合は値を上げる。

```
DESIGN_MAX_SYMBOLS_PER_FILE: 30
```

生成後の1ファイルあたりの変更シンボル数（CHD Section 4 行数）がこの値を超えた場合、
人レビューゲートで警告を表示する（自動分割はしない。人が `/xddp-revise` で手動分割する）。
デフォルト: `30`

**理由:** UR-035（CR全体の500行/50シンボル閾値によるCR分割推奨）とは目的が異なる、
ファイル単位の出力安全性のためのしきい値であるため、`TEST_CASE_MAX_COUNT` 等とは別の新規キーとする。

```
DESIGN_COCHANGE_MIN_FIELDS: 3
```

工程6 Step A2.5 の「並べて扱う関数」の閾値。関数が同じ型の異なるフィールドを、この値（型のフィールドの総数が小さければその総数）以上
参照すると、一緒に直す候補にする（型のフィールドを追加・変更したときに、同じ型や写し先の型のフィールドを並べて扱う出力・写し・初期化等の
関数を探す）。小さくすると候補が増え、大きくすると漏れが増える。
影響仮説の確認（工程4a の下調べの後と、影響仮説のファイルを直した後の SPO の仕上げ。影響仮説の型のフィールドの事実から、同じスクリプトで確認対象の候補を出す）も同じ値を使う。
デフォルト: `3`（暫定値。計測で見直す）

```
DESIGN_COCHANGE_MAX_DEPTH: 4
```

工程6 Step A2.5 で、起点の型から写し・包含・継承・丸ごとの写しをたどる深さ。影響仮説の確認（工程4a の下調べの後と、影響仮説のファイルを直した後の SPO の仕上げ）も同じ値を使う。デフォルト: `4`。
CR の途中で変えた場合、工程6 の中では Step B・B2 の後に一緒に直す候補を自動でやり直す。工程6 の後は
`/xddp-06-design {CR} regression` でやり直す（`/xddp-revise`・`/xddp-feedback`・`/xddp-09-test` が古くなったことを知らせる）。

---

## 5. 実行環境設定

```
# MD2EXCEL_PYTHON_BIN: .venv/bin/python3
```

`crs_md2excel.py`（CRS Markdown → Excel 変換）の実行に使う Python インタプリタのパス（任意設定。
`TEST_FRAMEWORK_REPOS` 等と同様、デフォルトでは未設定＝コメントアウトの状態で示す）。
`crs_md2excel.py` は `openpyxl`（非標準ライブラリ）に依存するため、デフォルトの `python3` に
`openpyxl` がインストールされていない環境では、この設定で `openpyxl` 導入済みのインタプリタ
（venv 等）を明示的に指定できる。
デフォルト: 空（未設定時は既存動作どおり `command -v python3 || command -v python` で自動検出する）。

```
# セットアップ例（openpyxlが未導入の場合。venv作成後に上記キーのコメントを外して使う）:
# python3 -m venv .venv && .venv/bin/pip install openpyxl
```

**注:** この設定は `openpyxl` に依存する箇所（`crs_md2excel.py` 呼び出し＝`/xddp-md2excel` および
CRS 更新時の自動Excel再生成、および `/xddp-excel2md` の `excel_dump.py` 呼び出し）にのみ
適用される。`specout_slice.py` のスライス判定（tree-sitter）は `SPECOUT_SLICE_PYTHON_BIN` を使う。他の決定的処理
スクリプト（`xddp_progress.py` 等）は標準ライブラリのみで動作するため対象外。

---

## 6. バージョン管理設定

```
VCS_TYPE: auto
```

使用するバージョン管理システムを指定する。
- `auto`（デフォルト）: リポジトリルートの `.git` ディレクトリから自動検出。見つからない場合は
  `none` と同様に扱う（Subversion 等、Git 以外の VCS を使うリポジトリもこちらに該当する）
- `git`: Git を使用する（ブランチ作成・コミット・巻き戻しを自動実行）
- `none`: バージョン管理を使用しない、または Git 以外の VCS（Subversion 等）を使用しているため
  この機能を使わない（ブランチ・コミット操作をすべてスキップ）

工程7 の始めには、repo ごとにコードを書く前のコミットを `07_coding/{repo}/work/base-commit.json` に記録する
（`none` では記録しない）。CRS から UR・SR・SP を消したとき（工程7 より後）、その SP だけが変えたコードを
このコミットの内容に戻す（共通プロシージャ「## Propagate CRS Changes」）。`none` の repo は、戻す対象の一覧を示して人が戻す。

> ℹ️ 現時点で自動ブランチ作成・自動コミット・巻き戻しに対応しているのは Git のみです。Subversion 等
> 他の VCS をお使いの場合は `VCS_TYPE: none` を指定してください（ブランチ・コミットは従来どおり
> 手動で行ってください）。他 VCS への対応が必要な場合は、別途プランとして起票してください
> （`xddp_vcs.py` は VCS 種別ごとの関数群への分離により、新規関数群の追加だけで拡張できる設計に
> なっています）。

```
VCS_BRANCH_PREFIX: feature/
```

自動生成する作業ブランチ名の接頭辞。
実際のブランチ名は `{VCS_BRANCH_PREFIX}{CR}` となる（例: `feature/CR-2026-001`）。

```
VCS_BASE_BRANCH: auto
```

新規作業ブランチを作成する際の起点 ref。
- `auto`（デフォルト）: リモートの既定ブランチ（`origin/HEAD` が指す先。例: `origin/main`）を
  自動検出し、見つからない場合は `main`→`master` の順で存在確認して使用する。いずれも見つからない
  場合は現在の HEAD を起点にする。ただしコミット0件の新規リポジトリ（`git init` 直後）では、
  この起点解決自体を行わず開始点なしでブランチを作成する（unborn HEAD には解決可能な起点が
  存在しないため）。
- 明示的なブランチ名（例: `develop`）: そのブランチを起点として固定する。

CRS から消えた SP のコードを戻すとき、工程7 の始めのコミットの記録（`base-commit.json`）が無い repo は、
この起点と今のコミットの分岐点を戻す先にする（分岐点が今のコミットと同じなら人が戻す）。

> ℹ️ 現在のブランチ（HEAD）ではなく、ここで指定した起点から新規ブランチを作成します。これにより、
> 別 CR の作業ブランチにチェックアウトしたまま新しい CR を開始しても、新しい CR のブランチが
> 意図せず前の CR の変更を土台にしてしまうことを防ぎます。
>
> ⚠️ 裏返しの注意点として、**先行 CR の成果を前提とする CR を開始する場合**（例: CR-002 が CR-001 で
> 追加した関数を使う設計になっている場合）は、先行 CR の作業ブランチが未マージのままだと、後続 CR の
> ブランチは先行 CR の変更を含まない起点（`origin/main` 等）から分岐します。この場合は
> `VCS_BASE_BRANCH` に先行 CR の作業ブランチ（例: `feature/CR-2026-001`）を明示指定してから
> `/xddp-07-code` を実行するか、先行 CR をマージしてから後続 CR を開始してください
> （本ツールはブランチのマージ・削除を行いません）。

```
VCS_AUTO_BRANCH: true
```

工程7・工程8開始時に自動で作業ブランチを作成するか。
- `true`（デフォルト）: ブランチを自動作成
- `false`: ブランチ作成を行わない（既存ブランチで作業する場合等）

CRS から消えた SP のコードを戻すときは、今のブランチが CR の作業ブランチか（`base-commit.json` の記録と同じか、
記録が無ければ `true` のとき `{VCS_BRANCH_PREFIX}{CR}` か）を確かめ、違えば人が戻す。記録が無く `false` のときも人が戻す。

> ⚠️ **このキーはブランチ作成のみを制御します。自動コミットは止まりません。**
> `VCS_AUTO_BRANCH: false` にしても `VCS_COMMIT_ON_STEP`（既定 `7,10`）は独立して有効なままなので、
> 工程7・工程10の完了時に**現在チェックアウトしているブランチ**（`main`/`develop` 等）に対して
> `git add -A` 相当の自動コミットが実行されます。自動化を止めたい範囲に応じて、以下から選んでください。
>
> | 止めたいもの | 設定 |
> |---|---|
> | 自動ブランチ作成のみ | `VCS_AUTO_BRANCH: false` |
> | 自動コミットのみ | `VCS_COMMIT_ON_STEP: none` |
> | 両方（VCS 統合機能をすべて無効化） | `VCS_TYPE: none` |
>
> 既存のブランチ運用・コミット規約（コミット単位・メッセージ規約・pre-commit フック運用等）を
> 持っている場合は、`VCS_TYPE: none` または `VCS_AUTO_BRANCH: false` ＋ `VCS_COMMIT_ON_STEP: none`
> の併用を推奨します。
>
> ⚠️ 自動コミット（`VCS_COMMIT_ON_STEP` 参照）は `git add -A` 相当で変更を取り込むため、コミットに
> 含めたくないファイル（`.env` 等の機密情報を含むファイル・作業中の無関係な変更等）は `.gitignore` で
> 事前に除外してください。また、自動ブランチ作成・切替は作業ツリーに未追跡ファイル（ビルド生成物・
> エディタの一時ファイル等）が1件でも残っていると、無関係な変更混入防止のため実行がブロックされます。
> 同様に `.gitignore` を整備しておくことを推奨します（`XDDP_DIR`・`DOCS_DIR` 配下の XDDP 成果物は
> **ブランチ作成/切替時の未コミット変更チェック**から自動的に除外されるため、`.gitignore` に登録する
> 必要はありません）。
>
> ℹ️ 上記の除外が効くのは**ブランチ作成/切替時のチェックのみ**です。自動コミットは `git add -A` 相当で
> `REPOS:` のフォルダ配下の全変更を取り込むため、`XDDP_DIR`・`DOCS_DIR` をそのフォルダの中に置く構成では、
> 工程7・工程10の自動コミットに CR の中間成果物（要求書・分析メモ・設計書・`progress.md` 等）も
> 含まれます。XDDP 成果物はバージョン管理対象であるべきファイルのため、これは意図した挙動です。
>
> ℹ️ `REPOS:` に git リポジトリのルートより下のフォルダを書き、`VCS_TYPE: git` にしたとき、状態の確認・
> 自動コミット・巻き戻しはそのフォルダの下だけに効きます。ブランチの作成・切替は git リポジトリ全体に効きます。
> この構成で `XDDP_DIR`・`DOCS_DIR` が `REPOS:` のフォルダの外にあるとき、CR の成果物は自動コミットに入りません。
> 人がコミットしてください。
>
> ℹ️ マルチリポジトリ構成では、ブランチ作成・自動コミットの対象は「この CR でスペックアウト
> （工程4）を実施したリポジトリ」に限定されます（`DEVELOPMENT_MODE: new` の場合は変更設計書を
> 生成したリポジトリ）。この CR と無関係なリポジトリを対象から外したい場合は、`/xddp-04-specout` の
> 対象リポジトリ確認で当該リポジトリを除外してください。除外しない場合、そのリポジトリの
> 未コミット変更がブランチ作成のブロック要因になったり、自動コミットに含まれたりすることがあります。

```
VCS_COMMIT_ON_STEP: 7,10
```

自動コミットを行う工程番号をカンマ区切りで指定する。
- `7`: 工程7（コーディング＋静的検証）完了時
- `10`: 工程10（テスト実行・不具合修正）完了時
- `none` または空: 自動コミットを行わない

> ℹ️ 現時点で自動コミットに対応しているのは工程7・10のみです。`7`/`10`/`none`/空 以外の値
> （`8`・`9` 等）は警告なく無視されます（対応する工程が実装されるまでは、指定しても何も起こりません）。

---

## 7. 静的検証（実ツール実行）設定

```
# VERIFY_LINT_COMMAND:
# VERIFY_BUILD_COMMAND:
# VERIFY_TYPECHECK_COMMAND:
```

工程8（静的検証）で実行する lint・ビルド・型検査コマンドを指定する（任意設定。デフォルトは
すべて未設定＝コメントアウトの状態で示す＝実行しない）。指定したコマンドは対象リポジトリの
ルートディレクトリで実行され、終了コードで合否判定される（非0終了は❌NGとして扱われる）。

**未設定のままでよい場合:** これらのコマンドを設定しない場合、工程8の静的検証は従来どおり
AIエージェントによる目視レビューのみで行われる（自動的な劣化ではない。プロジェクトに適した
lint/build/typecheck 手段がない場合はそのままで問題ない）。

```
# 例（複数言語・複数エコシステムの記法例。プロジェクトに合わせて1行ずつ選ぶ）:
# VERIFY_LINT_COMMAND: npm run lint
# VERIFY_LINT_COMMAND: ruff check .
# VERIFY_LINT_COMMAND: golangci-lint run
# VERIFY_LINT_COMMAND: clang-tidy src/*.c
# VERIFY_BUILD_COMMAND: npm run build
# VERIFY_BUILD_COMMAND: go build ./...
# VERIFY_BUILD_COMMAND: cargo build
# VERIFY_BUILD_COMMAND: make
# VERIFY_BUILD_COMMAND: gcc -Wall -Werror -c src/*.c
# VERIFY_TYPECHECK_COMMAND: tsc --noEmit
# VERIFY_TYPECHECK_COMMAND: mypy .
# VERIFY_TYPECHECK_COMMAND: cppcheck --enable=all src/
```

`REPOS:` に複数リポジトリが定義されている場合、リポジトリごとに個別指定できる
（指定のないリポジトリはグローバル値にフォールバック。`SPECOUT_BACKEND.{repo}` と同様の
ドット接尾辞キーによる上書き方式。`TEST_FRAMEWORK_REPOS` はネスト辞書構文であり方式が異なるため
ここでは参照しない）。

```
# VERIFY_LINT_COMMAND.{repo名}: {コマンド}
# VERIFY_BUILD_COMMAND.{repo名}: {コマンド}
# VERIFY_TYPECHECK_COMMAND.{repo名}: {コマンド}
```

```
VERIFY_TOOL_TIMEOUT_SEC: 600
```

各コマンドのタイムアウト（秒）。ビルドコマンドがハングした場合にプロセスを強制終了し、
タイムアウトを NG として記録する。
デフォルト: `600`
