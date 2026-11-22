# PLAN-20261102-cochange-knowledge

作成日: 2026-11-02  
ステータス: 草案 / 承認待ち / 承認済み / **実装完了**
> 保留の解除: PLAN-20261103-contract-audit（コミット 0719b3a で実装完了。作業ツリーからは削除済み）の 3.3 は、「A1・A2 の指摘を割り当てたすべての修正プランの実装の後に、足す約束ごとに再発防止の 1.（書く側→読む側のテスト）・2.（共有の値の単一定義。またはしない理由）を足し、AI レビューをやり直す」と定めていた。
> 段階3 の修正プラン P1〜P5（PLAN-20261103-domain-refs-shared-knowledge・PLAN-20261105-lessons-backlog・PLAN-20261108-latest-specs-contracts・PLAN-20261108-code-knowledge-writers・PLAN-20261115-project-rulebook-contracts）は実装済みのため、今の状態に合わせて書き直し、再発防止を 3.11 に足した。

> 1.・2. の書き写し（同プランの 3.3）: 1. **書く側→読む側のテスト:** 書く側のスクリプトの出力（または書く側のテンプレートの書式）を、そのまま読む側のスクリプトに通すテストを足す。
> 2. **共有の値の単一定義:** 書く側と読む側の両方が使うラベル・語彙・パスの形は、1つのスクリプトに定義して両方が import する。LLM が書く側の約束は、`xddp-rules/` の規約か、スクリプトの検査に寄せる。

---

## 1. 背景・目的

### 1.1 起きたこと

[PLAN-20261102-field-copy-trace](PLAN-20261102-field-copy-trace.md)（以下 ①）の 1.1 と同じ事例。機能A の構造体 S にフィールド f を足したとき、
S を通信用の構造体 M を経てフィールドごとにダンプする機能B の修正が漏れた。知見（code-knowledge）には機能A〜機能B の DFD があったが使われなかった。

この CR が終わった後に「S にフィールドを足したら、機能B のダンプにも足す」という関係を残す場所が無い。次に S を変える CR でも、同じ漏れが起きうる。

### 1.2 原因（コードで確認した事実）

1. **「X を変えたら Y も直す」という関係を貯める欄が無い。** code-knowledge の宛先は `xddp-rules/code-knowledge-boundary.md`「## 宛先ルーティング表」の6種
   （制約・落とし穴／構造体依存関係／共有定数・列挙値／機能間フロー（シーケンス）／データフロー図（DFD）／変数データフロー（callgraph））で、
   どれも図か自由文（`[CK-NNN]` のブロック等）である。工程4a の下調べが「変わる事実」と機械的に照合できる形が無い。
2. **CR クローズの知見の昇格が、一緒に直した箇所を読まない。** `agents/xddp-close-knowledge-agent.md`「### Step C3.6: code-knowledge 昇格」は
   SPO §3・§4.2・§4.5・§5.6、LL の `#リスク`・`#見落とし`・`#仕様定義`、TRS の NG を読むが、次を読まない。
   - 工程6 Step A2.5 の一緒に直す候補のうち CHD §4 に足したもの（①。`06_design/{repo}/work/cochange/cochange-candidates.json`）
   - CHD §4 にあって工程4a の文書化済みファイル台帳（`04_specout/{repo}/work/documented-files.md`）に無い変更（工程4a で読んでいなかった変更）
   - TRS の NG は「制約・落とし穴」として `constraints.md` に書く（同 Step C3.6「per-repo TRS 不具合エントリから昇格」）が、
     どの変更に合わせて何を直す必要があったかの関係としては残さない。
3. **（解消済み）知見の置き場所の決め方。** プランを書いた時点では、知見の書き手と読み手でモジュールの決め方が違っていた。
   PLAN-20261102-constraints-module-key（ADR-0033）・PLAN-20261108-code-knowledge-writers（ADR-0037）で、置き場所の規則は `code-knowledge-boundary.md`「## 知見の置き場所（MODULE）」と
   `xddp-common/scripts/knowledge_place.py`（`place_entries`・`list_places`・`applicable_places`）に決まり、制約は `knowledge_place.py upsert` だけが書く。
   `_cochange` はすでに予約名として登録済み（`code-knowledge-boundary.md`「## 知見の置き場所（MODULE）」の予約名、`docs_layout.py` の `NON_CONSTRAINT_KNOWLEDGE_DIRS`）。
   このプランの `_cochange/` も同じ規則・同じ関数で分ける（3.0.2）。

### 1.3 目的

「X を変えたら Y も直す」関係を、プラン②（以下 ②）の下調べが**スクリプトで照合できる表**として repo ごとに貯め、CR クローズで昇格する。

- 昇格の出どころは、①の結果・工程4a の後に CHD で増えた変更・テストで見つかった漏れの3つと、②で確かめた影響仮説（3.0.4。④とする）。
- 決定的な処理（出どころの抽出・形式の検査・ID の採番・upsert・再確認の回数）はスクリプト、意味の判定（関係として残すか・X は何か・理由）は LLM（新設のエージェント）が行う
  （CLAUDE.md「決定的処理はスクリプト・意味判定はLLM」）。
- 人は CR クローズの Step D で確認し、知見のファイルを直接直せる。人が手で登録する経路（`/xddp-update-knowledge`）も設ける。

### 1.4 関連するプラン

| プラン | 内容 | 関係 |
|---|---|---|
| ① PLAN-20261102-field-copy-trace（実装済み） | 工程6 Step A2.5 の一緒に直す候補 | ③の出どころ (a)。`chd_cochange.py check` に出力を1つ足す（3.2） |
| ② PLAN-20261102-impact-hypotheses（並行して作成） | 工程4a の下調べで「変わる事実」と「使う側の仮説」を一覧にし、コードで確かめる | ②が③の 3.0.2 の形式を読み、3.0.3 の規則で照合する。③は②の影響仮説のファイルを出どころ (d) として読む |
| ③ このプラン | 一緒に直す箇所の知見を貯め、CR クローズで昇格する | — |

**共有する約束事（②と同じ内容。変える場合は両方のプランを直す）:**
- 知見のファイルの場所と表の列（3.0.2）、照合の規則（3.0.3）、キーの書式（3.0.1）、種類の語彙（3.0.1。②の「変わる事実」の種類と同じ）。
- 列・照合の規則・キーの書式・種類の語彙は新設の共有規則 `xddp-rules/change-facts.md` に書く。③は「## 種類」「## キー」「## 一緒に直す箇所の知見」を、②は「## 種類ごとの使う側の観点」を書く
  （下調べのエージェント・SPO のレビュアー・③のエージェントが同じファイルを読むため、単一スキル専用の参照ファイルにしない）。先に実装するプランがファイルを作る。
  **場所（出力パス）は `change-facts.md` に書かず**、`code-knowledge-boundary.md`「## 宛先ルーティング表」の「一緒に直す箇所」の行だけに書く（宛先の単一情報源。refcheck 検査H。3.5・3.8）。②も `change-facts.md`・エージェントの手順に場所を書かず、行の名前で引く。
- 種類の語彙・ディレクトリ名・表の列名は `cochange_knowledge.py`（ディレクトリ名は `docs_layout.py`）の定数に1つだけ定義し、②の `impact_hypotheses.py` は import する（3.11）。
- 形式の読み取りは `xddp-common/scripts/cochange_knowledge.py` の `load_relations`・`match_relations` だけが行う（②の `impact_hypotheses.py check` はこれを import する）。
- 影響仮説のファイルの読み取りは②の `xddp-common/scripts/impact_hypotheses.py` の `load_hypotheses` だけが行う（③の `collect` はこれを import する）。
- **import の向き:** `impact_hypotheses.py` はモジュールの先頭で `cochange_knowledge` を import してよい。`cochange_knowledge.py` は `impact_hypotheses` を先頭で import せず、`collect` の (d) の処理の中で import する（循環 import を避ける）。
  その import が `ImportError` になった場合（②が未実装）は (d) を行わず、`skipped_sources` に「影響仮説の読み取り（②）が無い」を返す。②のプランにも同じ向きを書く。
  工程のスキルのスクリプト（`chd_cochange.py`〔`xddp-06-design`〕・`specout_bfs.py`〔`xddp-04-specout`〕）も、`cochange_knowledge.py` はモジュールの先頭で import せず、`collect` の中で import する
  （`load_relations`・`match_relations` だけを使う②の経路を、工程のスキルのスクリプトの読み込みに依存させない。今の `xddp-common/scripts/` の本番のスクリプトは他のスキルのスクリプトを import していない）。

**実装の順序:** `change-facts.md`（③と②の節）と、③の 3.1 のうち形式の読み取り（`load_relations`・`match_relations`）・②の `load_hypotheses` → ②の残り → ③の残り（`collect`・`upsert`・クローズ）。
`_cochange/` の分け方に使う置き場所の規則（ADR-0033・`knowledge_place.py`）は実装済み。
片方だけを先に承認・実装する場合も、③の読み取り部分（`change-facts.md` の③の節、`cochange_knowledge.py` の `load_relations`・`match_relations` と 3.1 の定数、`docs_layout.py` の `COCHANGE_DIR`）は③の実装として先に作る（②を先に実装する場合の扱いは設けない）。
③を先にするときは、③は `impact_hypotheses.py` を作らない（(d) は上の `ImportError` の扱いで行わない）。3.11 の R8 のテスト（`load_hypotheses` → `collect`）は②の実装で足す（②のプランの 2.・5. に書く）。

---

## 2. 変更対象ファイル

| ファイル | 変更種別 | 概要 |
|---|---|---|
| `ClaudeCode/.claude/skills/xddp-common/scripts/cochange_knowledge.py` | 追加 | 形式の読み取り・照合（②と共有）、サブコマンド `init-proposals`・`collect`・`upsert`（3.1） |
| `ClaudeCode/.claude/skills/xddp-common/scripts/tests/test_cochange_knowledge.py` | 追加 | 3.1 のテスト・書く側→読む側のテスト（3.11） |
| `ClaudeCode/.claude/skills/xddp-common/scripts/docs_layout.py` | 修正 | `COCHANGE_DIR` を定義し、`SHARED_KNOWLEDGE_DIRS` に `_cochange`（一緒に直す箇所）を足す。`NON_CONSTRAINT_KNOWLEDGE_DIRS` は `SHARED_KNOWLEDGE_DIRS` から作る（3.7） |
| `ClaudeCode/.claude/skills/xddp-common/scripts/tests/test_docs_layout.py`・`tests/test_ai_index.py` | 修正 | `_cochange` が共有の知見に含まれること、AI_INDEX の行（3.7） |
| `ClaudeCode/.claude/skills/xddp-06-design/scripts/chd_cochange.py` | 修正 | `check` に `--status-out`（候補ごとの処理の結果を JSON に書く）（3.2） |
| `ClaudeCode/.claude/skills/xddp-06-design/scripts/tests/test_chd_cochange.py` | 修正 | `--status-out` のテスト |
| `ClaudeCode/.claude/skills/xddp-close/SKILL.md` | 修正 | 「## Step C3.5, C3.6」の起動・待機・失敗の判定を C3.7 と並列にする組み替え、「## Step C3.7」の新設、Step D・E・F の報告（3.3） |
| `ClaudeCode/.claude/agents/xddp-close-cochange-agent.md` | 追加 | 出どころごとに、関係として残すか・X・理由を決めて提案を書く（3.4） |
| `ClaudeCode/.claude/skills/xddp-rules/change-facts.md` | 追加（②と共有） | 「## 種類」「## キー」「## 一緒に直す箇所の知見」（場所・列・同じ関係・照合の規則）。②は「## 種類ごとの使う側の観点」を書く（3.5） |
| `ClaudeCode/.claude/skills/xddp-rules/code-knowledge-boundary.md` | 修正 | 「## 宛先ルーティング表」に「一緒に直す箇所」の行を足す（3.5） |
| `ClaudeCode/.claude/skills/xddp-update-knowledge/SKILL.md` | 修正 | 種別 `cochange`（人が手で登録する）（3.6） |
| `tools/harness/refcheck.py` | 修正 | 検査D の `DETERMINISTIC_SCRIPTS` に `cochange_knowledge.py`（3.8）。検査H のパターンは `SHARED_KNOWLEDGE_DIRS` から作るので変えない（3.7 の変更で `_cochange` が対象に入る） |
| `tools/harness/tests/test_refcheck.py` | 修正 | 検査H が `_cochange/{MODULE}.md` を宛先ルーティング表の外で書いた行を検出すること（3.8） |
| `docs/adr/ADR-0032-cochange-knowledge.md`・`docs/adr/README.md` | 追加・修正 | 設計根拠・却下した案・範囲外（3.9） |
| `README.md` | 修正 | xddp-close・xddp-update-knowledge の説明、スクリプトの表、知見の構成（3.10） |

---

## 3. 変更内容

### 3.0 設計（共通）

#### 3.0.1 用語・キー・種類

| 用語 | 意味 |
|---|---|
| 関係 | 「**変えるもの** X を、**種類** K の点で変えたら、**一緒に直すもの** Y も直す必要がある」という1つの知見 |
| キー | X・Y の書き方。①のキー（ADR-0030・① 3.0.6）と同じ `{ファイル}::{名前}`。ファイルはリポジトリのルートからの相対パス（`/` 区切り）。名前は型 `{型名}`・型のフィールド `{型名}::{フィールド名}`・関数 `{関数}`（メソッドは `{クラス}::{名前}`）・列挙 `{列挙型}`／`{列挙型}::{列挙子}`・定数・変数 `{名前}`・グローバル変数のフィールド `{変数名}::{フィールド名}`。変数・変数のフィールドのキーのファイルは、その変数の定義（記憶域を持つもの）のあるファイルとし、`extern` 等の宣言だけのファイル（ヘッダ等）にしない（定義は1か所に決まり、宣言は複数ありうるため）（CHD §4 の `{変数名}.{フィールド名}`〔`chd_regression.py` の `NAME_RULE`〕は、`collect` が `::` に書き換えて X・Y の候補にする。`upsert` のキーの検査は `.` を区切りとして扱わない）。名前空間の修飾・引数の並び `(…)`・テンプレート引数 `<…>` は付けない。ファイルだけのキー `{ファイル}` も書ける |
| 種類 | 変わる事実の種類。②の「変わる事実」と同じ語彙: `データ`（型のフィールド・データの形〔並び・大きさ〕・値の範囲）／`状態`（状態・モードの種類と遷移）／`単位`（単位・精度・表現の形式）／`タイミング`（呼ばれる時期・順序・周期・同期か非同期か）／`列挙値`（列挙・コード値・フラグ・種別の値の集合）／`その他` |

種類の語彙とキーの書式は `xddp-rules/change-facts.md` の「## 種類」「## キー」に書き（3.5）、②の下調べ・SPO のレビュアーと③のエージェントが同じ節を読む。

#### 3.0.2 貯める場所と形式（②が読む形式）

- **場所:** `{KNOW}/_cochange/{MODULE}.md`（`{KNOW}` = `{DOCS}/{repo}/knowledge/code-knowledge`）。この場所は `code-knowledge-boundary.md`「## 宛先ルーティング表」の「一緒に直す箇所」の行だけに書く（3.5）。
  `{MODULE}` は、変えるもの X のキーのファイルの部分を `knowledge_place.py` の `place_entries`（`place` サブコマンドと同じ関数。`targets` = [X のファイル]・`fallback` = `_general`）に渡して得た `module`。
  `cochange_knowledge.py` が import して呼ぶ（LLM・人に決めさせない。手で当てない。`code-knowledge-boundary.md`「### 書く側」）。
  例: `{MODULE}` が `src/auth/login` なら `{KNOW}/_cochange/src/auth/login.md`、リポジトリ直下のファイルなら `_cochange/_root.md`。
  - 置き場所は `place_entries` の `module` をそのまま使い、`cochange_knowledge.py` は読み替えない。X のファイルの所在ディレクトリがリポジトリに無い（`status` が `placed` 以外）ときは `fallback` の `_general`（`_cochange/_general.md`）になる。
    `reserved_collision` が true のときは、`place_entries` が予約名の種類で決めた値になる（`_structures`・`_constants`・`_flows`・`_cochange` と同じ名前のディレクトリなら `_general`、`_root`・`_general` と同じ名前なら元の置き場所のまま。`code-knowledge-boundary.md`「#### `place`」）。
    どちらの場合も stdout の `warnings` に返す。②は `load_relations` で `_cochange/` 全体を読み、キーで照合するので、置き場所によって②の下調べから外れることはない。
- **1行1関係の表**（Grep で1行に関係が収まるようにする）。ファイルは `cochange_knowledge.py` が作る（テンプレートは持たない。見出しと注記はスクリプトの定数）:

```
# 一緒に直す箇所 — {repo} / {MODULE}

> `cochange_knowledge.py` が書く（xddp-close・xddp-update-knowledge）。人が直してよいが、見出し名・列・ID を変えない。1行1関係。セル内の `|` は `\|`。
> 「変えるもの」を「種類」の点で変えたら、「一緒に直すもの」も直す必要がある（あった）関係。工程4a の下調べが「変わる事実」と照合し、影響仮説（由来 `知見 CC-NNN`）にする。

| ID | 変えるもの | 種類 | 一緒に直すもの | 理由 | 見つけた工程 | 確認した回数 | 出典 | 最終確認日 |
|---|---|---|---|---|---|---|---|---|
| CC-001 | `src/a/s.h::S` | データ | `src/b/dump.c::dump_m2` | M2 をフィールドごとに書き出す。S のフィールドは to_msg で M に写り、M2 に丸ごと写る | テストで発見 | 1 | 2026-010 / TRS-2026-010-01 / NG-003 | 2026-11-02 |
```

| 列 | 値 |
|---|---|
| ID | `CC-{NNN}`。repo の `_cochange/` 全体で一意（スクリプトが既存の最大＋1 を振る） |
| 変えるもの・一緒に直すもの | キー（3.0.1）をバッククォートで囲む |
| 種類 | 3.0.1 の語彙 |
| 理由 | 1〜2文。Y が X の何に依存しているか（コード・CHD で確かめた内容） |
| 見つけた工程 | `一緒に直す候補`（①）／`設計で追加`（工程4a の資料に無く CHD §4 にあった）／`テストで発見`（TRS の NG）／`影響仮説`（②）／`人が登録` |
| 確認した回数 | その関係を確かめた CR・登録の数（同じ CR は1回） |
| 出典 | `code-knowledge-boundary.md`「出典の書式（code-knowledge のすべての知識種別）」に従い、CR の経路は `{CR_NUMBER} / {元の文書}`（`{CR_NUMBER}` は CR フォルダ名のまま。`CR-` を足さない）。`{元の文書}` は (a)＝`CHD §4（一緒に直す候補）`、(b)＝`CHD §4`、(c)＝`{TRS のファイル名の拡張子を除いた部分} / {NG-NNN}`、(d)・再確認＝`SPO 影響仮説`。CR ごとに1つで、`, ` で区切って足す。人が登録したものは人の入力のまま（提案の表の「出典」列。3.4・3.6）。例の `2026-010` は CR フォルダ名、`TRS-2026-010-01` は `TRS-{CR}-{RUN_NO}`（`xddp-10-test-run/SKILL.md` の `OUTPUT_FILE`）の拡張子を除いた部分（`RUN_NO` はゼロ埋め2桁）|
| 最終確認日 | YYYY-MM-DD |

- **出どころが複数の行の出典と見つけた工程:** 提案の行の「元」に種類の違う出どころがある場合（(a)〜(d) をまとめた行・(c) を (b) の行に当てた行）、`upsert` は「元」の番号から優先の順 (c) → (b) → (a) → (d) で最初の出どころを選び、
  その出どころから `{元の文書}`（上の「出典」列）と見つけた工程（(c)＝`テストで発見`・(b)＝`設計で追加`・(a)＝`一緒に直す候補`・(d)＝`影響仮説`）を決める。(c) が複数なら `RUN_NO`・NG の番号の最も小さいもの。
  CR の経路では、提案の行の「見つけた工程」はエージェントが書かず空にする（「出典」と同じ。値はスクリプトが決める。値があれば exit 1）。`--manual` は `人が登録` のまま。
- **同じ関係の判定（upsert のキー）:** （変えるもの, 種類, 一緒に直すもの）が同じ行。同じなら行を足さない。`{CR_NUMBER} / ` で始まる出典が既にあれば（同じ CR の2回目）、出典・確認した回数・最終確認日のどれも変えない。
  無ければ出典に `{CR_NUMBER} / {元の文書}` を足し、確認した回数を1つ足し、最終確認日を更新する。理由・見つけた工程は変えない（人が直した内容を残す）。
  `--manual`（手での登録）で同じ関係だった場合: 人の入力の出典と同じ文字列の出典が既にあれば何も変えない（同じ登録の2回目）。無ければ出典にその値を足し、確認した回数を1つ足し、最終確認日を更新する（手での登録も1回の確認として数える。3.0.2「確認した回数」）。理由・見つけた工程は変えない。

#### 3.0.3 照合の規則（②が使う）

`match_relations(relations, fact)` は、②の「変わる事実」1行（対象のキー・種類）に当てはまる関係を返す。
- 種類が同じで、かつ変えるもの X のキーの要素の並び（`::` で分けたもの。最初の要素はファイル）が、事実の対象のキーの要素の並びと同じか、その先頭に一致する。
  例: 事実 `src/a/s.h::S::f`（データ）には `src/a/s.h::S`（データ）と `src/a/s.h::S::f`（データ）が当てはまり、`src/a/s.h::S`（列挙値）・`src/a/t.h::S`（データ）は当てはまらない。
- X がファイルだけのキーなら、事実の対象のファイルが同じなら当てはまる。

照合はキーの文字列で行う（ファイルの移動・改名・名前の変更は追わない。②の LLM が名前で Grep して補う。3.0.6）。

#### 3.0.4 昇格の出どころ

CR クローズで、AFFECTED_REPOS の repo（cross を除く）ごとに次を集める（`cochange_knowledge.py collect`）。

| 出どころ | 集め方（スクリプト） | LLM が決めること |
|---|---|---|
| (a) 一緒に直す候補（①） | `cochange-candidates.json` の候補のうち、`chd_cochange.py check --status-out` の処理が `§4` のもの。Y＝候補の `key`、種類＝`データ`。X は候補の `origins`（起点のシンボル名の一覧）の各シンボルについて、JSON の最上位の `origins` のうち `symbol` が同じ項目（候補の `batch_name` によらず、すべてのバッチの項目を見る）の `type`（型名）と、`--elements-file` の同じシンボルの行の変更ファイルから `{変更ファイル}::{type}` とする（`type` が無い起点は `{変更ファイル}::{symbol}`。起点が変数のフィールド〔`--elements-file` の行の `kind` が `変数` で `symbol` が `{変数}.{フィールド}`〕なら、`type` は変数の型なので使わず `{変更ファイル}::{変数}::{フィールド}` とする〔3.0.1 の書き換え〕）。起点が複数なら起点ごとに、同じ起点で `type`・変更ファイルの組が複数なら組ごとに1行にする。変更ファイルを引けない起点は X の候補を空にし、根拠に起点のシンボル名を添える | 関係として残すか・理由（X の候補が空の行は X も） |
| (b) 設計で追加 | CHD §4 の行（`chd_regression.py elements` のこの repo の行）のうち、変更ファイルが工程4a の台帳に無く、②の影響仮説で `関係あり` の使う側のファイルでもなく、(a) でもないもの。同じ仕様ID の他の §4 の行を X の候補として添える | X・種類・関係として残すか・理由 |
| (c) テストで発見 | `10_test-results/{repo}/TRS-{CR}-*.md` の「## 3. NG詳細」の NG のうち「変更設計書への影響」の値が `あり` で始まるもの（TRS テンプレートの値は `あり（{影響箇所}）／なし`。見出し・項目名・値の語はスクリプトの定数。3.11）。TRS は `TRS-{CR}-{RUN_NO}.md` で回ごとに別のファイルになるので、すべての回を読む。NG の番号は TRS のファイルごとに `NG-001` から振られ、回をまたいで同じ不具合を指さないので、NG は（TRS のファイル名, NG の番号）の組で別の行にする（`code-knowledge-boundary.md`「経路ごとの鍵と出典」の Step C3.6 の TRS の NG の鍵と同じ区別）。回をまたいで同じ不具合が出ているものは、エージェントが (b) の同じ行に当て、スクリプトが同じ（X, 種類, Y）を1行にまとめる（TRS のファイル名・NG の番号・対応確認項目・原因分析・影響箇所） | (b) のどの行に当たるか・X・Y・種類・残すか・理由。(b) と同じ変更なら1行にまとめ、「元」に両方の番号を書く（見つけた工程は `upsert` が「元」から `テストで発見` に決める。3.0.2） |
| (d) 影響仮説（②） | 影響仮説のファイルの `関係あり` の行のうち、使う側のキーが CHD §4 のこの repo の行に当たるもの（ファイルが同じで、名前が同じか使う側がファイルだけのキー）。由来が `知見 CC-NNN` の行は**再確認**（下）に、それ以外は提案の出どころにする。X＝その行の事実の対象、種類＝事実の種類、Y＝使う側 | （再確認以外）残すか・理由。X を事実の対象より粗く（型のフィールド → 型）するかもここで決める |

- **由来が複数の行:** 影響仮説の「由来」は `、` 区切りで複数書ける（②の 3.0.2）。由来の分解と CC の番号の取り出しは②の `load_hypotheses` が返す `origins`・`cc_ids` を使う（`collect` は由来の文字列を解析しない。②の 3.15 H5）。由来に `知見 CC-NNN` を1つ以上含む行は再確認だけに回し、含むすべての CC-NNN を再確認する。提案の出どころにはしない（知見から立てた仮説は、その知見の確かめにあたるため）。
- **再確認（LLM を使わない）:** (d) のうち由来に `知見 CC-NNN` を含む行は、`upsert` がその CC-NNN の確認した回数・出典・最終確認日を更新する（3.0.2 の同じ関係と同じ扱い）。
  CC-NNN が知見に無い（人が消した等）場合は更新せず、stdout の `reconfirm_missing` に返す。
  CC-NNN の行が今の知見にあっても、その関係が影響仮説の行の事実（対象・種類）に 3.0.3 の照合で当たること、かつ使う側がその関係の一緒に直すものと同じキーであることの、どちらかが成り立たない場合は、ID が別の関係に使い回された（人が行を消して別の関係が同じ番号を得た等）とみなして更新せず、stdout の `reconfirm_mismatch` に返す。
- (a)〜(d) に同じ（X, 種類, Y）があれば、スクリプトが1行にまとめて元の番号を併記する。
- 出どころの各行には番号 `{repo}-S{NNN}` を振る。エージェントはすべての番号（再確認を除く）について、提案の表に「登録する」か「登録しない」を書く（`upsert` が照合する）。
- 出どころのファイルが無い場合（工程4a の台帳が無い・①を行っていない・②の影響仮説が無い・TRS が無い）は、その出どころを行わず stdout の `skipped_sources` に理由を返す。

#### 3.0.5 登録するか（エージェントの判断の観点。3.4 に書く）

- **登録する:** 「X を種類 K の点で変えると、Y の処理もそれに合わせて変える必要がある」ことを、CHD §3 の Before/After・Y のコード・TRS の原因分析から説明できる。
  この CR に固有の値（今回足したフィールドの名前等）ではなく、次に X を同じ種類の点で変える CR にも当てはまる形で、X・理由を書く（例: X を `S::f` ではなく `S` にする）。
- **X の粗さ（フィールド → 型）の目安:** Y のコードを読んで決める。
  - 型 `{型名}` にする: Y が X のフィールドを列挙・一括で扱う（すべてのフィールドの書き出し・複写・比較・直列化等）。どのフィールドを変えても Y を直す必要がある。
  - フィールド `{型名}::{フィールド名}` のままにする: Y が特定のフィールドの値・単位・意味に依存する（そのフィールドの値で分岐する・単位を換算する等）。他のフィールドを変えても Y は変わらない。
  - 変数のフィールドを粗くする場合は、`{変数の定義のファイル}::{変数}`（その変数のどのフィールドを変えても Y を直す）にする。Y が変数ではなく型に依存する（その型のどの変数でも Y を直す）なら、変数ではなく型の関係として `{型の定義のファイル}::{型名}` と書く。変数のファイルと型名を組み合わせたキー（`{変数のファイル}::{型名}`）は 3.0.3 の照合で当たらないので書かない。
  - 事実の対象から粗くした場合・粗くしなかった場合のどちらも、理由にその根拠（Y が X をどう扱っているか）を書く（Step D で人が粒度を見直せるようにする）。
- **登録しない:** Y の変更が X の変更とは別の要求による、Y がこの CR で新しく作ったもの、X を決められない、関係を説明できない。登録しない理由を書く（Step D で人が見直す）。
- 自動の経路なので、エージェントが絞り込んでよい（CLAUDE.md「人の依頼は LLM の関係判断で拒否しない」の自動の経路の扱い）。人が登録したいものは Step D で知見を直接直すか、`/xddp-update-knowledge` で登録する。

#### 3.0.6 範囲外・限界（ADR に書く）

- **repo をまたぐ関係・cross:** Y が他の repo にある関係は貯めない（エージェントは「登録しない（repo をまたぐ）」とする）。cross の CHD は対象にしない。
- **直さなくてよい知識:** CHD §4.1 の `不要`（一緒に直す候補だが直さなかった）は貯めない（次の CR で同じ判断が当てはまるとは限らない）。
- **古くなった関係:** 自動では消さない。②の下調べが Y を見つけられなければ、その仮説を `関係なし`（根拠に「一緒に直すもの が見つからない」）とする。消すかは人が決める（知見のファイルを直接直す）。
- **キーのずれ:** ファイルの移動・改名・名前の変更で X のキーが変わると、3.0.3 の照合では当たらない（②の LLM が名前で Grep して補う）。
- **(b) はファイル単位:** 台帳にあるファイルの別の関数を CHD で足した場合は、工程4a で読んでいなかった変更として拾わない。
- `DEVELOPMENT_MODE: new` の CR は行わない（既存のコードが無く、工程4a も無い）。

### 3.1 `cochange_knowledge.py`（追加）

**変更前:** なし。

**変更後:** `xddp-common/scripts/` に置く（xddp-close・xddp-update-knowledge・②の `impact_hypotheses.py` が使うため）。標準ライブラリのみ。

**ライブラリとして使う関数（②と共有。約束事）:**
- `load_relations(know_dir) -> list`: `{know_dir}/{docs_layout.COCHANGE_DIR}/` の下の `.md`（入れ子を含めて再帰。`_cochange/src/auth/login.md` 等）の表を読み、関係（ID・変えるもの・種類・一緒に直すもの・理由・見つけた工程・確認した回数・出典・最終確認日・ファイル・行）の一覧を返す。
  ファイル名またはパスの途中のディレクトリ名が `.` で始まるものは読まない（エディタ・VCS の一時ファイルを読まない）。
  ディレクトリが無ければ空。書式の誤りは例外（呼び出し元が `{ファイル}\t{行番号}\t{理由}` で stderr に出す）。
- `match_relations(relations, fact_target, fact_kind) -> list`: 3.0.3 の規則。
- 定数（②と共有。3.11）: 種類の語彙 `KINDS`、見つけた工程の語彙、知見の表の列名 `RELATION_COLUMNS`、提案の表の列名 `PROPOSAL_COLUMNS`、判断の語（`登録する`・`登録しない`）。ディレクトリ名は `docs_layout.COCHANGE_DIR` を使う。

**サブコマンド:**

```
cochange_knowledge.py init-proposals --cr CR --out PROPOSALS_MD
  提案の表の頭（見出し・注記・PROPOSAL_COLUMNS の列の行と区切りの行）だけのファイルを書く。既にあれば上書きする

cochange_knowledge.py collect --cr CR --repo REPO
  --elements-file ELEMENTS_JSON                 chd_regression.py elements の出力（この repo の行だけを使う）
  [--ledger LEDGER_MD]                          工程4a の台帳（無ければ (b) を行わない）
  [--hypotheses HYP_MD]                         ②の影響仮説（無ければ (d) を行わず、(b) の除外にも使わない）
  [--cochange-candidates JSON --cochange-status JSON]   ①（無ければ (a) を行わない）
  [--trs-dir DIR]                               {CR_PATH}/10_test-results/{repo}（無ければ (c) を行わない）
  --know-dir KNOW                               (d) の再確認で既存の関係を引く
  --out-json OUT_JSON --digest-out DIGEST_MD

cochange_knowledge.py upsert --proposals PROPOSALS_MD --know-dir KNOW --repo REPO --cr CR --today DATE
  --repo-root REPO_ROOT --workspace-root WS     置き場所（knowledge_place.place_entries）に使う
  [--sources-json OUT_JSON]                     collect の出力（提案の網羅の照合と再確認。手で登録するときは付けない）
  [--manual]                                    見つけた工程を `人が登録` にし、出典に提案の表の「出典」列の値を使う（`--cr` の値は出典に使わない）
  [--check-only]                                検査（exit 1・3 の判定）だけをして、知見のファイルを書かない
```

- `init-proposals`: 終了コード 0＝成功／2＝使い方の誤り。提案の表の頭はこのサブコマンドだけが書く（エージェント・スキルは行だけを足す）。

- `collect`: 3.0.4 の出どころを集め、`OUT_JSON`（全量。各行に番号・出どころ・X の候補・種類・Y・根拠の抜き出し〔CHD の行・バッチファイル・TRS の NG〕）と
  `DIGEST_MD`（LLM 向けの要約。出どころごとに最大 30 行〔スクリプトの定数〕、超えた分は件数と全量の場所。再確認の件数）を書く。
  stdout（JSON）: `ok`・`counts`（出どころ別）・`reconfirm_count`・`skipped_sources`（出どころと理由）。終了コード: 0＝成功（0件を含む）／1＝入力の誤り（JSON・台帳・影響仮説・TRS を読めない。stderr に原因のファイル）／2＝使い方の誤り。
- `upsert`: 提案の表（3.4 の形式）のうち `--repo` の行を読み、次を検査してから書く。
  - 書式（列・種類の語彙・キーの書式・判断が `登録する`／`登録しない`・登録しない行の理由・出典と見つけた工程〔`--manual` のときは空でない、付けないときは空〕）。誤りは exit 1（stderr `{ファイル}\t{行番号}\t{理由}`）。
  - `--sources-json` を付けたとき、再確認を除くすべての出どころの番号が提案のどれかの行の「元」にあること。無ければ exit 3（stdout `missing_sources`）。
  - exit 1・3 では知見のファイルを1つも変えない（すべての検査の後に書く）。exit 1 と exit 3 の両方に当たるときは exit 1 とし、stdout に `missing_sources` も返す（1回の再起動で両方を直せるようにする）。
  - `--check-only`: 上の検査だけをして終了する（終了コード・stdout の `missing_sources`・stderr は書くときと同じ。exit 0 でも何も書かない）。
  - 登録する行を 3.0.2 の場所に upsert し、`--sources-json` の再確認を反映する。X のファイルが今のリポジトリに無い場合も `_general` に書く（3.0.2。stdout の `warnings` に返す）。
  stdout（JSON）: `ok`・`added`・`updated`・`reconfirmed`・`reconfirm_missing`・`reconfirm_mismatch`・`not_registered`・`files`（書いたファイル。`{KNOW}` からの相対パス）・`warnings`。
  終了コード: 0＝成功／1＝提案の表の書式の誤り／2＝使い方の誤り（引数・入力のファイルが無い）／3＝提案の漏れ。
- テスト（`test_cochange_knowledge.py`）: 形式の読み取り（列・ID・書式の誤り）、3.0.3 の照合（先頭の一致・種類の違い・ファイルだけのキー・別のファイル）、
  `collect` の (a)〜(d) の抽出と (b) の除外（台帳・関係ありの使う側・(a)）、同じ（X, 種類, Y）をまとめる、出どころが無いときの `skipped_sources`、要約の上限、
  `upsert` の新規・同じ関係（出典・回数・日付だけが変わり、理由・見つけた工程が変わらない）・同じ CR の2回目で回数が増えない・ID の採番（repo 全体で一意）・
  MODULE の決め方（`place_entries` の `module` をそのまま使う。所在ディレクトリ・`_root`・`not-found` のときの `_general`・`reserved_collision` のときの値と `warnings`）・
  (a) の X の作り方（起点ごとの行・`type` が無い起点・変更ファイルを引けない起点・変数のフィールドの起点は `{変更ファイル}::{変数}::{フィールド}`）・(c) の複数の回の TRS で同じ NG の番号を（TRS のファイル名, NG の番号）で別の行にする・(d) の `impact_hypotheses` の `ImportError` で `skipped_sources`・
  `--manual` の出典列（空なら exit 1、CR の経路で出典列に値があれば exit 1）・`--manual` で既存と同じ関係（同じ出典なら変えない・違う出典なら出典と回数を足す）・入れ子のファイルの読み込みと入れ子をまたいだ ID の採番・
  `.` で始まるファイル・ディレクトリを読まない・exit 1・exit 3 で何も書かない・exit 1 と 3 の両方に当たるときの `missing_sources`・`--check-only` で何も書かない・再確認（由来が複数・複数の CC-NNN を含む行）・`reconfirm_missing`・`reconfirm_mismatch`（ID が別の関係に使い回された）・CHD §4 の `{変数名}.{フィールド名}` を `::` に書き換える・`--manual`・
  出典の書式（`{CR_NUMBER} / {元の文書}`・同じ CR の2回目で足さない・出どころが複数の行は優先の順で選び、CR の経路で見つけた工程に値があれば exit 1）・`init-proposals` が既存のファイルを上書きする、書く側→読む側のテスト（3.11）。

**理由:** 形式を1つのモジュールに閉じ、②の照合と③の書き込みが同じ読み取りを使うようにするため。出どころの抽出と upsert を決定的にし、LLM には判断だけをさせるため。

### 3.2 `chd_cochange.py check` の `--status-out`（修正）

**変更前:** `check` の stdout は件数（`mapped_count` 等）と `unmapped`・`unknown`・`conflicts`・上限超過の先頭を返し、候補ごとの処理の結果は `--human-out` の全量の「処理」列（人向けの Markdown）にだけ書く。

**変更後:** `--status-out STATUS_JSON` を足す。指定したときは、全候補（確認対象・上限超過・遠い名前の一致のみ）について `{キー: 処理}`（`§4`／`§4.1 不要`／`§4.1 確認できず`／`未処理`。
`--human-out` の「処理」列と同じ値・同じ優先順位）を JSON に書く。既存の出力・終了コードは変えない。テストを足す。

**理由:** CR クローズで、①の候補のうち §4 に足したものを、Markdown を解析せずに読むため。

### 3.3 `xddp-close/SKILL.md`（修正）

**変更前（今の順番）:** Step C-Pre → A → B → C → C0 → 「## Step C3.5, C3.6: Knowledge Capture」（`promote.py extract-ll` → `KNOWLEDGE_STARTED_AT` の記録 → `xddp-close-knowledge-agent` の起動 → 「Wait for completion」→ `KNOWLEDGE_RESULT` → `KNOWLEDGE_FAILED` の判定）
→ 「## Step C2, C3, C4, C5, C6, C7」（`promote.py run`）→ D → D2（`ai_index.py build`）→ E → F。

**変更後:** 順番は変えず、「## Step C3.5, C3.6」の節の中で C3.7 の収集を行い、2つのエージェントを同じメッセージで並列に起動する（書くファイルが重ならないため）。
C3.7 の upsert は両方の完了の後、Step C2〜C7（`promote.py run`）の前に行う（C3.5・C3.6 と同じく、`promote.py run` より前に知見を書き終える）。

- 「## Step C3.5, C3.6: Knowledge Capture」の節の見出しは変えず（`agents/xddp-close-knowledge-agent.md` の description・本文の冒頭がこの名前で引くため）、本文を次のように変える。
  | 箇所 | 変更前 | 変更後 |
  |---|---|---|
  | 節の冒頭の文 | 「Step C3.5・C3.6（knowledge agent が rulebook・code-knowledge に書く）は、Step C2〜C7 の `promote.py run`（`{DOCS}` への写し）より前に行う。」 | 「Step C3.5・C3.6（knowledge agent が rulebook・code-knowledge に書く）と Step C3.7（一緒に直す箇所。下の「### Step C3.7」）は、Step C2〜C7 の `promote.py run`（`{DOCS}` への写し）より前に行う。」 |
  | `extract-ll` の後 | `KNOWLEDGE_STARTED_AT` の記録 → knowledge agent の起動 | 「### Step C3.7」の冒頭（既定値・`DEVELOPMENT_MODE` の分岐・`CW`・`COCHANGE_REPOS`・`PROPOSALS`）と「C3.7-collect」を行う → `KNOWLEDGE_STARTED_AT` の記録 → 「**次の2つの Agent tool を同じメッセージで起動する**（`COCHANGE_TARGET_REPOS` が空なら knowledge agent だけ）」として、knowledge agent（入力は変えない）と「C3.7-agent」を並べる |
  | 「Wait for completion.」 | knowledge agent の完了を待つ | 「Wait for completion of all agents launched above.」。続く `KNOWLEDGE_RESULT`・`KNOWLEDGE_FAILED` の文は変えない |
  | `KNOWLEDGE_FAILED` の段落の後 | 「`KNOWLEDGE_FAILED` が true でも Step C2〜C7 は続ける」 | その前に「C3.7-agent の判定」と「C3.7-upsert」を行う（下）。`KNOWLEDGE_FAILED` の扱いの文は変えない |
- 同じ節の末尾（Step C2 の節の前）に「### Step C3.7: Co-change Knowledge」を置き、次を書く。

```
### Step C3.7: Co-change Knowledge

最初に既定値を置く（途中で残りを行わない分岐でも、後の起動の判断・C3.7-upsert・Step D・E・F が未定義の値を読まないようにする）:
Let `COCHANGE_TARGET_REPOS` = []、`COCHANGE_RECONFIRM_REPOS` = []、`COCHANGE_UPSERT` = {}、`COCHANGE_NOTES` = []、`COCHANGE_SKIPPED` = []、`COCHANGE_RESULT` = 「行わなかった（{理由}）」（理由は残りを行わなかった分岐で書く。最後まで行えば下の `COCHANGE_RESULT` で上書きする）。
If `DEVELOPMENT_MODE` = `new`: Let `COCHANGE_RESULT` = 「対象外（新規開発）」とし、C3.7-collect・C3.7-agent・C3.7-upsert を行わない。
以下の Run via Bash の `"$PY"` は、各コマンドの先頭に `PY=$(command -v python3 || command -v python) && ` を付けて実行する（Bash の呼び出しごとにシェルが別になるため。既存の close の手順と同じ書き方）。Let `CW` = `{CR_PATH}/pending-items/cochange`. Let `COCHANGE_REPOS` = AFFECTED_REPOS から cross を除いたもの。`COCHANGE_REPOS` が空なら `COCHANGE_RESULT` = 「行わなかった（対象の repo が無い）」とし、C3.7 の残りを行わない。
Let `PROPOSALS` = `{CR_PATH}/pending-items/COCHANGE-{CR}.md`。

#### C3.7-collect（KNOWLEDGE_STARTED_AT の記録と2つのエージェントの起動の前に行う）
Run via Bash: `mkdir -p {CW} && "$PY" ~/.claude/skills/xddp-common/scripts/cochange_knowledge.py init-proposals --cr {CR} --out {PROPOSALS}`
（前回の close の提案のファイルを、表の頭だけのファイルで上書きする。再実行で前回の行が残らないようにする。終了コードが 0 以外なら `COCHANGE_NOTES` に stderr を足し、`COCHANGE_RESULT` = 「行わなかった（提案のファイルを作れない）」とし、C3.7 の残りを行わない）
For each `{repo}` in `COCHANGE_REPOS`:
1. Run via Bash: `"$PY" ~/.claude/skills/xddp-06-design/scripts/chd_regression.py elements --design-dir {CR_PATH}/06_design --specout-dir {CR_PATH}/04_specout --repos {REPOS_KEYS をカンマ区切り} --repo {repo} --cr {CR} --out {CW}/{repo}-elements.json`
   exit 1（CHD §4 の書式の誤り）または CHD が無い: `COCHANGE_NOTES` に「{repo}: CHD §4 を読めないため一緒に直す箇所を昇格しない: {stderr}」を足し、この repo の残りを行わない。
2. `{CR_PATH}/06_design/{repo}/work/cochange/cochange-candidates.json` があれば Run via Bash:
   `"$PY" ~/.claude/skills/xddp-06-design/scripts/chd_cochange.py check --candidates {その JSON} --design-dir {CR_PATH}/06_design --repo {repo} --cr {CR} --status-out {CW}/{repo}-cochange-status.json`
   exit が 0 でなければ `COCHANGE_NOTES` に「{repo}: 一緒に直す候補を照合できないため、出どころ (a) を使わない: {stderr}」を足し、2. の出力を使わない。
3. Run via Bash: `"$PY" ~/.claude/skills/xddp-common/scripts/cochange_knowledge.py collect --cr {CR} --repo {repo} --elements-file {CW}/{repo}-elements.json
   （存在するものだけ）--ledger {CR_PATH}/04_specout/{repo}/work/documented-files.md --hypotheses {CR_PATH}/04_specout/{repo}/SPO-{CR}-hypotheses.md
   --cochange-candidates {…}/cochange-candidates.json --cochange-status {CW}/{repo}-cochange-status.json --trs-dir {CR_PATH}/10_test-results/{repo}
   --know-dir {DOCS}/{repo}/knowledge/code-knowledge --out-json {CW}/{repo}-sources.json --digest-out {CW}/{repo}-sources.md`
   → `COLLECT[repo]`。exit 1 は `COCHANGE_NOTES` に stderr を足し、この repo の残りを行わない。
   `skipped_sources` があれば `COCHANGE_SKIPPED` に「{repo}: {出どころ}（{理由}）」を足す（失敗ではなく、行わなかった出どころ。`COCHANGE_NOTES` には入れない）。
Let `COCHANGE_TARGET_REPOS` = `COLLECT` が成功し、`counts` の合計が1以上の repo。`counts` の合計が0で `reconfirm_count` だけが1以上の repo を `COCHANGE_RECONFIRM_REPOS` とする。

#### C3.7-agent（knowledge agent と同じメッセージで起動する。`COCHANGE_TARGET_REPOS` が空なら起動しない）
**Agent tool** `subagent_type=xddp-close-cochange-agent`:
  CR_NUMBER: {CR}, CR_PATH: {CR_PATH}, REPOS_MAP: {REPOS_MAP},
  SOURCES: {COCHANGE_TARGET_REPOS の各 repo の `{repo}: {CW}/{repo}-sources.md`（全量 {CW}/{repo}-sources.json）`}，
  OUTPUT_FILE: {PROPOSALS}, TODAY: {TODAY}

#### C3.7-agent の判定（両方のエージェントの完了の後）
Let `COCHANGE_AGENT_FAILED` = true if C3.7-agent を起動し、次のいずれかに当たる。otherwise false:
- the Agent tool ended with an error
- 返答の1行目が `OK:` で始まらない（`NG: {原因}` を含む）
`COCHANGE_AGENT_FAILED` が true のとき: `COCHANGE_NOTES` に「提案を作れなかったため、{COCHANGE_TARGET_REPOS} の一緒に直す箇所を昇格しない（再確認も行わない）: {返答またはエラー}。/xddp-close {CR} の再実行で取り直す」を足し、
`COCHANGE_TARGET_REPOS` を空にする（C3.7-upsert は `COCHANGE_RECONFIRM_REPOS` だけに行う）。

#### C3.7-upsert（C3.7-agent の判定の後。Step C2〜C7 の前）
Let `UPSERT_REPOS` = `COCHANGE_TARGET_REPOS` ∪ `COCHANGE_RECONFIRM_REPOS`。各 repo の upsert の引数を
`--proposals {PROPOSALS} --know-dir {DOCS}/{repo}/knowledge/code-knowledge --repo {repo} --cr {CR} --today {TODAY} --repo-root {REPOS_MAP[repo]} --workspace-root {WORKSPACE_ROOT} --sources-json {CW}/{repo}-sources.json` とする。
1. 検査: For each `{repo}` in `UPSERT_REPOS`: Run via Bash: `"$PY" ~/.claude/skills/xddp-common/scripts/cochange_knowledge.py upsert {上の引数} --check-only`。
   exit 3 の repo の `missing_sources`、exit 1 の repo の stderr と `missing_sources` を repo ごとに集める。
   exit 2（使い方の誤り）の repo は `COCHANGE_NOTES` に stderr を足し、その repo を `UPSERT_REPOS` から外す（エージェントの再度の呼び出しでは直せないため）。
2. 誤りが1つ以上あり、C3.7-agent を起動していた場合: エージェントを `MISSING_SOURCES: {repo ごとの missing_sources}`・`FORMAT_ERRORS: {repo ごとの stderr}`（どちらも、誤りのあった全 repo の分をまとめる）を足して**1回だけ**再度呼ぶ。
   再度呼んだエージェントにも「C3.7-agent の判定」を当て、`COCHANGE_AGENT_FAILED` になったら 4. の書き込みを `COCHANGE_RECONFIRM_REPOS` だけに行う。そうでなければ 1. の検査をもう一度行う。
3. 検査でまだ exit 1・3 の repo: `COCHANGE_NOTES` に残りの番号・stderr を足し、その repo は書かない（知見は書かない）。
4. 書き込み: 検査が exit 0 の各 repo に Run via Bash: `"$PY" ~/.claude/skills/xddp-common/scripts/cochange_knowledge.py upsert {上の引数}`。exit 0 は stdout を `COCHANGE_UPSERT[repo]` に保持する。
   検査の後に exit が 0 以外になった場合は `COCHANGE_NOTES` に stderr を足す。
書き込んだ repo（4. で exit 0）が無い場合: `COCHANGE_NOTES` が空でなければ `COCHANGE_RESULT` = 「登録しなかった（理由は下の注記）」と `COCHANGE_NOTES`（収集の失敗・エージェントの失敗・検査の誤り・exit 2 のいずれも注記に残る）、空なら「登録する出どころ・再確認が無い」。それ以外は Let `COCHANGE_RESULT` = repo ごとの「登録 {added} 件（新規）・{updated} 件（既存の関係に出典を追加）・再確認 {reconfirmed} 件・登録しない {not_registered} 件・書いたファイル {files}」と、`warnings`・`reconfirm_missing`・`reconfirm_mismatch` と `COCHANGE_NOTES`。
最後に、`COCHANGE_SKIPPED` が空でなければ、上で決めた `COCHANGE_RESULT` の末尾に「行わなかった出どころ: {COCHANGE_SKIPPED}」を添える（失敗とは分けて示す）。
```

- 「## Step D: Human Review Gate」の提示に次を足す（「**ドメイン名要確認**」の後）。場所は宛先ルーティング表の行の名前で引き、ファイルは upsert の stdout の `files` を示す（パスを書かない。3.5・refcheck 検査H）:
  ```
  > **一緒に直す箇所（宛先ルーティング表「一緒に直す箇所」）：**
  > {COCHANGE_RESULT。登録しない行がある場合は「登録しない理由は {PROPOSALS} を参照。登録する場合は知見のファイルに行を足すか /xddp-update-knowledge {repo} cochange」}
  ```
- 「## Step E」の progress.md の追記に「- **一緒に直す箇所：** {repo ごとの登録・再確認の件数}」を足す。「## Step F」の報告に `COCHANGE_RESULT` を含める。
- AI_INDEX: Step D2 の `ai_index.py build` が `{DOCS}` から作り直すので、この CR で初めて作った `_cochange/` も同じクローズで「## code-knowledge インデックス」に載る（3.7 の `SHARED_KNOWLEDGE_DIRS` への追加による。SKILL の Step D2 は変えない）。

**理由:** 出どころの抽出と upsert をスクリプトで挟み、LLM は判断だけを書く。既存の知見のエージェントと書くファイルが重ならないので並列にして待ち時間を増やさない。

### 3.4 `xddp-close-cochange-agent.md`（追加）

**変更前:** なし。

**変更後:** 次の内容のエージェントを作る（CLAUDE.md「新規エージェント作成のルール」）。

- `tools:` Read・Grep・Glob・Edit（Bash は使わない。スクリプトの実行は SKILL が行う。Write は使わない。`OUTPUT_FILE` は `init-proposals` が作ったもので、Edit で行を足すだけ。Write を持たせないことで表の頭を書き直す事故を防ぐ）。
- Inputs: `CR_NUMBER`・`CR_PATH`・`REPOS_MAP`・`SOURCES`（repo ごとの要約と全量）・`OUTPUT_FILE`（`init-proposals` が表の頭だけを書いたファイル）・`TODAY`、
  再度呼ぶときだけ `MISSING_SOURCES`・`FORMAT_ERRORS`（どちらも repo ごと。誤りのあった全 repo の分をまとめて渡す）。
- Process:
  1. Read `~/.claude/skills/xddp-rules/change-facts.md`（「## 種類」「## キー」「## 一緒に直す箇所の知見」）。各 repo の要約を Read する（全量は要約の上限を超えた出どころがあるときだけ Read する）。
  2. 出どころの行ごとに、要約に示された CHD のバッチファイル（§3 の Before/After・§4 の同じ仕様ID の行）・TRS の NG・`REPOS_MAP[repo]` の下の Y のコードを必要なだけ Read し、3.0.5 の観点で判断する。
     (b)・(c) は X を決める（同じ仕様ID の §4 の行・CHD §3・原因分析から）。(c) が (b) のどの行に当たるかを決め、当たれば1行にまとめ、「元」に両方の番号を書く（見つけた工程は書かない。`upsert` が「元」から決める。3.0.2）。
     X の粗さ（フィールド → 型）は 3.0.5 の目安で Y のコードから決め、その根拠を理由に書く。
     X・Y が変数・変数のフィールドのキーなら、ファイルが変数の定義のあるファイルかを確かめ、宣言だけのファイル（(a) の `{変更ファイル}` が `extern` のヘッダだった場合等）なら定義のファイルに直す（3.0.1）。
  3. `OUTPUT_FILE` の表に行を Edit で足す。表の頭（見出し・注記・列の行）は `init-proposals` が書いたもので、変えない・書き直さない。
     `MISSING_SOURCES`・`FORMAT_ERRORS` が無い呼び出し（初回）は、すべての出どころの行を足す。ある呼び出し（再度呼ぶとき）は、その分だけを足す・直し、他の行は変えない。
     `init-proposals` が書く表の頭（列は `cochange_knowledge.py` の `PROPOSAL_COLUMNS`）:
     ```
     # 一緒に直す箇所の昇格の提案 — {CR}

     > xddp-close-cochange-agent が行を書き、`cochange_knowledge.py upsert` が読む。表の頭は `cochange_knowledge.py init-proposals` が書く。列を変えない。
     > 判断: 登録する／登録しない。「元」は出どころの番号（複数ならカンマ区切り）。「見つけた工程」「出典」は手での登録（`--manual`）だけが書く（CR の経路では空。スクリプトが「元」から決める）。

     | 元 | repo | 変えるもの | 種類 | 一緒に直すもの | 理由 | 見つけた工程 | 判断 | 登録しない理由 | 出典 |
     |---|---|---|---|---|---|---|---|---|---|
     ```
  4. 返答は1行: `OK: 登録する {n} 行・登録しない {m} 行`。続行できない場合は `NG: {原因}`。

**理由:** 既存の `xddp-close-knowledge-agent` は SPO・LL・TRS から6種の知見を書く大きな手順を持つ。足すと文脈が大きくなり、再度呼ぶとき（`MISSING_SOURCES`）に他の手順をやり直すことになる。
別のエージェントにして、並列に起動し、再度呼ぶときはこの判断だけをやり直す。

### 3.5 `change-facts.md`（追加・②と共有）・`code-knowledge-boundary.md`（修正）

**変更前:** 種類の語彙・キーの書式を書いた規則は無い。`code-knowledge-boundary.md`「## 宛先ルーティング表」に6行。一緒に直す箇所の行は無い。
`_cochange` は同ファイル「## 知見の置き場所（MODULE）」の予約名として登録済み（`docs_layout.py` の `NON_CONSTRAINT_KNOWLEDGE_DIRS` にも含まれる）。

**変更後:**
- `xddp-rules/change-facts.md` を作る（`xddp-rules/*.md` と同じく `# 見出し` ＋ blockquote でスコープを示し、フロントマターは持たない）。③が書く節:
  - 「## 種類」: 3.0.1 の語彙。各語の説明と例を複数のドメインで並べる（例: データ＝構造体・レコード・メッセージ・レジスタの割り当て、
    単位＝物理量・時間・通貨・座標・文字の符号化、タイミング＝周期・割り込み・スレッド・イベントの順序・初期化の順）。
  - 「## キー」: 3.0.1 のキーの書式（①のキーと同じ）。
  - 「## 一緒に直す箇所の知見」: 3.0.2 の列・同じ関係の判定・出典の書き方、3.0.3 の照合の規則、「書くのは `cochange_knowledge.py` だけ（LLM は提案の表の行を書く）」。
    場所（出力パス）は書かず、「場所は `code-knowledge-boundary.md`『## 宛先ルーティング表』の『一緒に直す箇所』の行」と名前で引く（宛先の単一情報源。refcheck 検査H が `_cochange/` の後にプレースホルダーを書いた行を検出する。3.8）。
  - ②が「## 種類ごとの使う側の観点」を書く（②のプランの 3.4）。
- `code-knowledge-boundary.md`「## 宛先ルーティング表」に1行足す:
  `| 一緒に直す箇所 | 関係として説明できるもの（自動抽出経路は xddp-close-cochange-agent が「登録する」としたもの） | 1・2 | {KNOW}/_cochange/{MODULE}.md | （テンプレートなし。cochange_knowledge.py が作る。形式は change-facts.md「## 一緒に直す箇所の知見」） | — |`
  「経路ごとの拘束範囲」の自動抽出経路に xddp-close Step C3.7 を、手動登録経路の説明に「`cochange` 種別も `cochange_knowledge.py upsert --manual` で書く」を足す。
  表の冒頭の注記「code-knowledge へ書き込む全経路（…）」に xddp-close Step C3.7 を足す。
  「#### 経路ごとの鍵と出典」の表の後に注記「一緒に直す箇所（xddp-close Step C3.7・xddp-update-knowledge の `cochange`）の同じ関係の判定と出典の書き方は `change-facts.md`『## 一緒に直す箇所の知見』に従う（この表の `section`・`key` は使わない）」を足す（書き手が出典の書き方を引く場所を1つに決める）。
  「## 知見の置き場所（MODULE）」の「### 書く側」の「共有の知見（`_structures/`・`_constants/`・`_flows/`）は各経路が宛先ルーティング表に従って書く」の後に、
  「一緒に直す箇所は `cochange_knowledge.py upsert` だけで書き、`{MODULE}` は `place_entries` で決める（変えるもののファイル・`fallback` は `_general`）」を足す。
  同節の書く側の一覧（「書く側（xddp-close Step C3.6・…）」）に xddp-close Step C3.7 を足す。

**理由:** code-knowledge の宛先の単一情報源（`code-knowledge-boundary.md` の注記「宛先パス・テンプレート・セクションをこの表以外の場所に定義してはならない」）に従うため。
種類の語彙・キーを、②の下調べ・SPO のレビュアー（`xddp-common/reviewer-checklists/SPO.md`）・③のエージェントが同じファイルから読むため
（単一スキル専用の参照ファイル〔`skills/<skill-name>/*.md`〕は他のスキルの SKILL.md から参照しない。CLAUDE.md「ファイルの置き場所」の「スキル配下のファイル」の表）。

### 3.6 `xddp-update-knowledge/SKILL.md`（修正）

**変更前:** 種別は `constraint|flow|callgraph|lesson|note|glossary|structure`。

**変更後:**
- 種別に `cochange` を足す（フロントマターの `argument-hint`、引数の説明の `Valid types`、Step 0 の種別の判定、番号つきの一覧）。
- Step 1 の入力:
  ```
  変えるもの（`{ファイル}::{名前}`。名前空間・引数の並びは書かない）:
  種類（データ／状態／単位／タイミング／列挙値／その他）:
  一緒に直すもの（`{ファイル}::{名前}`）:
  理由（一緒に直す必要がある理由。1〜2文）:
  出典（例: manual/2026-11-02、打ち合わせ 2026-11-02）:
  ```
- Step 2（Preview and confirm）: `cochange` の場合は、入力の5項目と「置き場所はスクリプトが変えるもののファイルから決める（宛先ルーティング表「一緒に直す箇所」）」を示して確認を求める。
- Step 3: 提案の表は `{KNOW_DIR}` の外の一時ディレクトリに作る（`_cochange/` の下に置くと `load_relations` が読み、VCS の差分にも出るため）。
  1. Run via Bash: `PY=$(command -v python3 || command -v python) && TMP=$(mktemp -d) && echo "$TMP" && "$PY" ~/.claude/skills/xddp-common/scripts/cochange_knowledge.py init-proposals --cr manual --out "$TMP/proposals.md"` → 1行目を `MANUAL_TMP`。
     （`init-proposals` が失敗しても `MANUAL_TMP` を受け取れるよう、`echo` を先に置く。失敗したら 4. を行ってから stderr を示して止める）
  2. `{MANUAL_TMP}/proposals.md` の表に、入力を1行として Edit で足す（3.4 の列。元＝`manual`、repo＝`{TARGET_REPO}`、判断＝`登録する`、見つけた工程＝`人が登録`、出典＝入力の出典。セル内の `|` は `\|`）。
  3. Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-common/scripts/cochange_knowledge.py upsert --proposals {MANUAL_TMP}/proposals.md --know-dir {KNOW_DIR}/code-knowledge --repo {TARGET_REPO} --cr manual --today {TODAY} --repo-root {REPOS_MAP[TARGET_REPO]} --workspace-root {WORKSPACE_ROOT} --manual`。
     exit 1 は 4. を行ってから stderr を示し、Step 1 に戻って入力をやり直す（やり直しでは 1. から新しい一時ディレクトリを作る）。exit 2 は 4. を行ってから stderr を示して止める。
     出典は表の「出典」列の値が使われる（`--manual` のとき `--cr` の値は出典に使わない）。
  4. 成功・失敗にかかわらず Run via Bash: `rm -rf {MANUAL_TMP}`。
  5. stdout の `files`・`added`／`updated`・`warnings`（置き場所が `_general` になった等）を人に示す。
- Step 4 の報告の種別の表に `cochange` を足す。`cochange` のときの格納先 `{TARGET_FILE}` は、3. の upsert の stdout の `files`（`{KNOW_DIR}/code-knowledge/` からの相対パス）とする（置き場所はスクリプトが決めるので、Step 0〜2 では決めない）。

**理由:** 人が知っている関係（今回の事例の発端の関係を含む）を CR を待たずに登録できるようにするため。形式の検査と ID の採番を、クローズと同じスクリプトに任せるため。

### 3.7 `docs_layout.py`（修正）

**変更前:** AI_INDEX は close の Step D2 で `xddp-common/scripts/ai_index.py build` が `{DOCS}` から作り直す（ADR-0034）。「## code-knowledge インデックス」の共有の知見の行は、
`ai_index.py` の `_code_knowledge_rows` が `docs_layout.SHARED_KNOWLEDGE_DIRS`（`_structures`・`_constants`・`_flows`）を回して作る。
`docs_layout.py` は `NON_CONSTRAINT_KNOWLEDGE_DIRS` を `SHARED_KNOWLEDGE_DIRS` ＋ `"_cochange"` の文字列で作る。`SHARED_KNOWLEDGE_DIRS` は他に次が使う:
`refcheck.py` の検査H のパターン（`_check_h_patterns`）、`domain_refs.py`（工程2。集めるのは `COLLECTED_SHARED_DIRS` = `_structures`・`_constants` だけで、`SHARED_KNOWLEDGE_DIRS` は種別名を引くのに使う）、`test_docs_layout.py`。

**変更後:**
- `COCHANGE_DIR = "_cochange"` を定義し、`SHARED_KNOWLEDGE_DIRS` に `COCHANGE_DIR: "一緒に直す箇所"` を足す。`NON_CONSTRAINT_KNOWLEDGE_DIRS` は `tuple(SHARED_KNOWLEDGE_DIRS)` にする（値は変わらない）。
  `cochange_knowledge.py` はディレクトリ名に `COCHANGE_DIR` を使う（文字列を書かない）。
- `ai_index.py` は変えない（`SHARED_KNOWLEDGE_DIRS` を回すので、`_cochange/` があれば「{repo} 一緒に直す箇所」の行が同じクローズの Step D2 で載る）。
- 波及:
  - refcheck 検査H: パターンに `_cochange` が入り、ルーティング表の外で `_cochange/` の直後にプレースホルダーを書いた行がエラーになる（3.5 で場所を名前で引くのはこのため。3.8）。
  - `domain_refs.py`（工程2）: `COLLECTED_SHARED_DIRS` を変えないので、工程2 の参照先に `_cochange/` は入らない（読み手は②の下調べ）。動作は変わらない。
  - `knowledge_place.py`: 予約名（`reserved_collision`）・`list_places` の除外は `NON_CONSTRAINT_KNOWLEDGE_DIRS` で決まり、値が変わらないので動作は変わらない。
- テスト: `test_docs_layout.py` に `_cochange` が `SHARED_KNOWLEDGE_DIRS` にあり `NON_CONSTRAINT_KNOWLEDGE_DIRS` が変わらないこと、`test_ai_index.py` に `_cochange/` があると「一緒に直す箇所」の行が載ることを足す。

**理由:** 知見の入口（AI_INDEX）から一緒に直す箇所を辿れるようにするため。ディレクトリ名を1か所（`docs_layout.py`）に定義し、AI_INDEX・検査H・予約名・`cochange_knowledge.py` が同じ値を使うため（3.11）。

### 3.8 `tools/harness/refcheck.py`（修正）

**変更前:** `DETERMINISTIC_SCRIPTS` に `cochange_knowledge.py` は無い。

**変更後:** `"cochange_knowledge.py"` を足す（検査D で SKILL の呼び出しのサブコマンド・フラグを照合する）。
検査H のパターンは `docs_layout.SHARED_KNOWLEDGE_DIRS` から作るので、コードは変えない（3.7 で `_cochange` が入る）。
`test_refcheck.py` の検査H のテストに、`_cochange/{MODULE}.md` を書いたスキルの行がエラーになり、`code-knowledge-boundary.md` の行はエラーにならないことを足す。
実装後、`make test` で今あるスキル・エージェントに検査H の違反が増えていないことを確かめる（3.3・3.5・3.6 の SKILL の文は場所を名前で引く）。

### 3.9 ADR-0032（追加）

`docs/adr/ADR-0032-cochange-knowledge.md` を作る。Context に 1.1・1.2、Decision に 3.0（場所と形式・照合の規則・出どころ・再確認・登録の観点）、
却下した案（6.）、範囲外・限界（3.0.6）、再検討条件（下）。前提 ADR に ADR-0027・ADR-0030・ADR-0033（知見の置き場所の規則）・ADR-0034（AI_INDEX を `{DOCS}` から作り直す）・ADR-0037（code-knowledge の書き手はスクリプト）を挙げる。`docs/adr/README.md` の表に1行足す。②の ADR-0031 と相互に参照する。

**再検討条件:** 登録しない行が継続して多い（出どころが雑音）／②で `知見 CC-NNN` の仮説が `関係なし` になる行が多い（古い・粗すぎる関係）／
repo をまたぐ関係の漏れが起きた／`_cochange/` の1ファイルが大きくなり、②の下調べが読む量が問題になった。

### 3.10 README.md（修正）

- README のフェーズ一覧の `/xddp-close` の行に「一緒に直す箇所（`_cochange/`）の昇格（①の候補・工程4a の後に CHD で増えた変更・テストで見つかった漏れ・影響仮説）」を足す。
  `/xddp-update-knowledge` の種別に `cochange` を足す。「### 決定的処理スクリプト」の表に `cochange_knowledge.py`（役割と呼び出し元: xddp-close Step C3.7・xddp-update-knowledge・②の `impact_hypotheses.py`）を足し、
  `chd_cochange.py` の呼び出し元に xddp-close Step C3.7 を足す。サブエージェント一覧に `xddp-close-cochange-agent` を足す。知見の構成の説明に `_cochange/` を足す。
- CLAUDE.md は変えない。今の CLAUDE.md「スキル配下のファイル」の表はスクリプトを個別に挙げず、スクリプトの追加は README.md「決定的処理スクリプト」の表に書くと定めている（CLAUDE.md「実装後の関連ドキュメント更新」）。
  エージェントの追加で CLAUDE.md「ステップ番号体系」を直す必要があるかは、表がスキル単位でエージェントを挙げていないので無い（実装時に確かめる）。

### 3.11 再発防止（書く側→読む側のテスト・共有の値の単一定義）

PLAN-20261103-contract-audit の 3.3 の 1.・2.（冒頭の書き写し）を、このプランが足す約束ごとに次のとおり行う。テストはすべて `test_cochange_knowledge.py`（AI_INDEX は `test_ai_index.py`）に置く。

| # | 約束 | 書く側 → 読む側 | 書く側→読む側のテスト（1.） | 共有の値の単一定義（2.） |
|---|---|---|---|---|
| R1 | 知見のファイル（場所・表の列・種類の語彙・出典） | `cochange_knowledge.py upsert` → `load_relations`・`match_relations`（③）・②の `impact_hypotheses.py check` | `upsert` で書いたファイルを、そのまま `load_relations`・`match_relations` に通し、登録した関係が当たる | ディレクトリ名は `docs_layout.COCHANGE_DIR`、列名 `RELATION_COLUMNS`・種類 `KINDS`・見つけた工程の語彙は `cochange_knowledge.py` の定数。②は import する（文字列を書かない） |
| R2 | 置き場所（`{MODULE}`） | `upsert`（`knowledge_place.place_entries` を import）→ 人・AI_INDEX | `upsert` の書き先の `{MODULE}` が、同じファイルを `place_entries` に渡した `module` と一致し、`applicable_places(X のファイル)` に含まれる（`_general` を含む） | 置き場所の決定は `knowledge_place.py` の関数だけ（手で当てない） |
| R3 | AI_INDEX の行 | `upsert` が作る `_cochange/` → `ai_index.py build` | `upsert` で書いた `{DOCS}` を `ai_index.py build` に通し、「一緒に直す箇所」の行が載る（`test_ai_index.py`） | `docs_layout.SHARED_KNOWLEDGE_DIRS`（3.7） |
| R4 | 提案の表 | `init-proposals`（頭）＋ `xddp-close-cochange-agent`（行。LLM）→ `upsert` | `init-proposals` の出力に行を足したファイルを `upsert --check-only`・`upsert` に通す。頭を変えたファイルは exit 1 | 列名は `PROPOSAL_COLUMNS` の1か所。表の頭はスクリプトだけが書き、LLM が書く行は `upsert` の検査（`--check-only`）で確かめる（3.3 の規約「LLM が書く側の約束はスクリプトの検査に寄せる」） |
| R5 | 出どころ (a) の処理の結果 | `chd_cochange.py check --status-out` → `collect` | `chd_cochange.py check` の `--status-out` の出力をそのまま `collect` に通し、`§4` の候補だけが (a) に出る | 値は `chd_cochange.py` の `STATUS_S4` 等。`cochange_knowledge.py` は `collect` の中で `xddp-06-design/scripts` を `sys.path` に足して import する（モジュールの先頭では import しない。1.4「import の向き」） |
| R6 | 出どころ (b) の CHD §4 の行と台帳 | `chd_regression.py elements` → `collect`、工程4a の台帳 → `collect` | `chd_regression.py elements` の出力と、台帳の見本（`specout_bfs.py` の台帳の読み取り関数が読める書式。見本を同じ関数でも読めることをテストで確かめる）を `collect` に通す | CHD §4 の行は `chd_regression.py elements` の出力の JSON のキーを読む（Markdown を解析しない）。台帳の読み取りは `specout_bfs.py` の台帳の読み取り関数を `collect` の中で import する（公開名にするかは実装時に決め、プランの約束は「台帳を自前で解析しない」） |
| R7 | 出どころ (c) の TRS の NG | 工程10 の `xddp-test-runner-agent`（TRS テンプレートから LLM が書く）→ `collect` | `xddp-10-test-run/templates/10_test-results-template.md` の「## 3. NG詳細」の項目名（「変更設計書への影響」）と値の形（`あり（{影響箇所}）`）を、テストがテンプレートのファイルから読み、`collect` の定数と一致することを確かめる | 単一定義にしない（理由: 書く側は LLM がテンプレートを写して書くので import できない）。見出し・項目名・`あり` は `cochange_knowledge.py` の定数とし、テンプレートとの一致を上のテストで固定する |
| R8 | 出どころ (d) の影響仮説 | ②の下調べ → ②の `load_hypotheses` → `collect` | ②の `impact_hypotheses.py` のテストの見本を `load_hypotheses` 経由で `collect` に通す（②の実装後に足す。②が未実装の間は、`impact_hypotheses` の import が `ImportError` のとき (d) が `skipped_sources` になることをテストする） | 読み取りは②の `load_hypotheses` だけ（1.4） |

- refcheck に検査を足すか（3.3 の 3.）: 足さない。場所の単一情報源は既存の検査H が `SHARED_KNOWLEDGE_DIRS` から当たるようになり（3.7・3.8）、スクリプトの呼び出しの引数は検査D が見る。表の列・語彙はスクリプトの検査（`upsert`）とテストで足りる。

---

## 4. 影響範囲

- 影響するスキル・コマンド: `/xddp-close`（Step C3.7 の新設・Step D・E・F の報告）、`/xddp-update-knowledge`（種別 `cochange`）。
- 影響しないもの: `xddp-close-knowledge-agent` の Step C3.5・C3.6（TRS の NG を constraints.md に書く手順を含む）は変えない。①の SKILL（xddp-06-design）の動作は変えない（`--status-out` は省略時に何もしない）。
- 読み手: ②の下調べ（`_cochange/` を読む）。②を実装しない間は、貯めた関係を読む工程は無い（人と AI_INDEX から辿れる）。
- 共有のスクリプト: `cochange_knowledge.py` を②の `impact_hypotheses.py` が（モジュールの先頭で）import する。`impact_hypotheses.py` の `load_hypotheses`・`chd_cochange.py`・`specout_bfs.py` を③の `collect` が（処理の中で）import する（1.4「import の向き」）。
- マルチリポジトリ: repo ごとに集め、repo ごとの `_cochange/` に書く。cross には行わない。
- `quick`: full と同じに行う。`DEVELOPMENT_MODE: new`: 行わない。
- 共有の定数: `docs_layout.SHARED_KNOWLEDGE_DIRS` に `_cochange` が入り、AI_INDEX の行（`ai_index.py`）と refcheck 検査H のパターンに効く。`domain_refs.py`（工程2）は `COLLECTED_SHARED_DIRS` で集めるので変わらない。`NON_CONSTRAINT_KNOWLEDGE_DIRS` の値は変わらない（3.7）。
- 再実行: `/xddp-close` を再実行すると、`init-proposals` が前回の提案のファイルを表の頭だけで上書きし、提案を作り直す。知見への upsert は同じ CR の2回目で確認した回数・出典を増やさない（3.0.2）。
- トークン: 出どころが1件以上の CR でエージェントを1回（提案の漏れ・書式の誤りがあれば、全 repo の誤りをまとめて1回追加。`upsert --check-only`）。出どころの要約は出どころごとに最大 30 行。出どころの無い CR では起動しない。
- 後方互換性: 考慮しない（CLAUDE.md「後方互換性ポリシー」）。既存の知見に `_cochange/` は無く、最初のクローズで作られる。
- ドメインの中立性: 種類の語彙と例を複数のドメインで書く（3.5）。

**デグレードのリスク:**
- Step D の提示の項目が1つ増える。knowledge agent は C3.7-agent と同じメッセージで起動する（入力・`KNOWLEDGE_STARTED_AT`・`KNOWLEDGE_RESULT`・`KNOWLEDGE_FAILED` の判定は変えない。`KNOWLEDGE_STARTED_AT` は2つの起動の直前に記録するので、mtime の判定は今と同じに働く）。既存の提示の順は変えない。
- C3.7 の失敗（収集・エージェント・upsert）は `COCHANGE_NOTES` に残して close を止めない。knowledge agent・`promote.py run` の動作には影響しない。
- `SHARED_KNOWLEDGE_DIRS` を使う箇所（`ai_index.py`・refcheck 検査H・`domain_refs.py`・`test_docs_layout.py`）への波及は 3.7 のとおり。検査H が今あるスキル・エージェントの行を新たに違反にしないことを `make test` で確かめる。
- `upsert` が知見のファイルを壊すと②の下調べが読めない。exit 1・3 で何も書かないこと、同じ関係で理由・見つけた工程を変えないことをテストで確かめる。

---

## 5. 確認項目

- [ ] `make test`（refcheck・全 unittest）が緑
- [ ] `cochange_knowledge.py` の単体テスト（3.1 のテストの項目）が通る
- [ ] `chd_cochange.py check --status-out` の値が `--human-out` の「処理」列と一致する。省略時の出力・終了コードが変わらない
- [ ] ①の標準の題材（`tests/fixtures/fieldtrace/`）で CHD §4 に `dump` を足した CR を作り、クローズで (a) から `S → dump`（データ）の関係が `_cochange/` に登録される
- [ ] 工程4a の台帳に無いファイルを CHD §4 に足した CR で、(b) に出て、エージェントが X を決めて登録する。台帳にあるファイル・②で `関係あり` の使う側のファイルは (b) に出ない
- [ ] ②が未実装（(d) が `skipped_sources`）で、他の出どころも0件・失敗も無い CR の close で、`COCHANGE_RESULT` が「登録しなかった」ではなく「登録する出どころ・再確認が無い」になり、行わなかった出どころが別に示される
- [ ] 変数のフィールドの起点で、(a) の変更ファイルが `extern` の宣言だけのファイルの題材で、エージェントが X のファイルを変数の定義のファイルに直す
- [ ] TRS に「変更設計書への影響: あり」の NG がある CR で、(c) に出て、(b) の同じ変更と1行にまとまり、見つけた工程が `テストで発見` になる
- [ ] ②の影響仮説で由来 `知見 CC-NNN`・`関係あり`・CHD §4 にある行が、LLM を通さずに CC-NNN の確認した回数・出典・最終確認日を更新する。同じ CR の再実行で回数が増えない
- [ ] 提案に無い出どころの番号があると exit 3 で何も書かず、エージェントを1回だけ再度呼ぶ。複数の repo で誤りがあっても、`--check-only` で集めて再起動は1回
- [ ] C3.7 のエージェントが `NG:` を返す・エラーで終わると、`COCHANGE_TARGET_REPOS` の repo に書かず、`COCHANGE_NOTES` に残り、close は続く
- [ ] `/xddp-close` を再実行すると、前回の提案のファイルの行が残らず（`init-proposals` が上書き）、知見の確認した回数が増えない
- [ ] `/xddp-update-knowledge {repo} cochange` で1行登録でき、ID が repo の `_cochange/` 全体で一意になる。一時ディレクトリが `{KNOW_DIR}` の外に作られ、残らない
- [ ] X のファイルがリポジトリに無い関係が `_cochange/_general.md` に書かれ、`warnings` に出る
- [ ] AI_INDEX の「## code-knowledge インデックス」に「一緒に直す箇所」の行が、`_cochange/` を初めて作ったクローズの Step D2 で載る
- [ ] refcheck 検査H が `_cochange/{MODULE}.md` をルーティング表の外に書いた行を検出し、今あるスキル・エージェントには違反が増えない
- [ ] 3.11 の書く側→読む側のテスト（R1〜R8。R8 は②の実装後）と、単一定義（`COCHANGE_DIR`・`RELATION_COLUMNS`・`PROPOSAL_COLUMNS`・`KINDS`・`STATUS_S4` の import）、R7 の単一定義にしない理由が実装・記録されている
- [ ] マルチリポジトリで repo ごとに別の `_cochange/` に書き、cross に書かない
- [ ] `DEVELOPMENT_MODE: new` で Step C3.7 を行わない
- [ ] `make smoke-full-all`（close を含む全通し。既知の制限あり〔tools/README.md 3.5節〕）で Step C3.7 が動くか。close 単体の `smoke-full PHASE` は無い（README の「開発時テストハーネス」では `NN∈02〜11`）。動かせない場合は fixture の CR で手で確かめ、その旨をプランに記録する
- [ ] スキルの同期（xddp-close・xddp-update-knowledge・code-knowledge-boundary.md・change-facts.md〔②の節と矛盾しない〕）
- [ ] CLAUDE.md・README.md の記述と整合
- [ ] 特定ドメインへの偏りがないか（種類の語彙の例）
- [ ] 実行時ファイルに設計根拠・プランへの参照を書いていない（refcheck 検査F）

---

## 6. 却下した案

- **`constraints.md` に節を足して貯める:** `constraints.md` は LLM が `[CK-NNN]` のブロックで書く自由文のファイルで、スクリプトが表を upsert すると LLM の書き込みと衝突しうる。
  `constraints.md` は `knowledge_place.py upsert` が `[CK-NNN]` の自由文のブロックとして書く形式で、1行1関係の表を照合する形と合わない。スクリプトだけが書く別のファイルにし、置き場所は同じ規則（`place_entries`）で決める。
- **repo に1つのファイルにまとめる:** CR を重ねると大きくなり、人が読みにくい。②の下調べは Grep と変えるもののモジュールで読むので、モジュールで分けても読む量は増えない。
- **ドメイン名（`{DOMAIN}`）で分ける（`_flows/` と同じ）:** ドメイン名は人の確認待ちになる（`xddp-close/SKILL.md` Step D「ドメイン名要確認」）。スクリプトが決められる置き場所の規則（既知制約と同じ）で分ける。
- **既存の `xddp-close-knowledge-agent` に Step を足す:** 3.4 の理由。
- **LLM に知見のファイルを直接 upsert させる:** ID の採番・同じ関係の判定・回数の更新は決定的な処理。書式の誤りで②の照合が壊れる。
- **CHD §4.1 の `不要` も貯める:** 次の CR で同じ判断が当てはまるとは限らず、②の仮説を誤って打ち消しうる（3.0.6）。
- **古くなった関係を自動で消す:** Y が見つからない理由（改名・移動・削除）をスクリプトは区別できない。②で `関係なし` とし、人が消す（3.0.6）。
- **出どころ (b) を関数単位にする:** 工程4a の台帳はファイル単位。関数単位にするには工程4a の資料から関数を抜き出す必要があり、資料の書き方に依存する。

---

## 7. 未決事項（レビューで確認したい点）

なし。

**決定済み（2026-11-21 人が確認）:**
- **要約の上限は出どころごとに 30 行とする**（①の `specout_fieldtrace.py` の `DIGEST_MAX_ROWS` と同じ値）。
  上限を超えても取りこぼしは起きない（エージェントは全量を読み、すべての番号に判断を書く。漏れは `upsert --sources-json` の exit 3 で止まる）。上限で変わるのは読む量（トークン）だけ。
  CR ごとの出どころの件数は実測していない。`collect` の stdout の `counts` で超える頻度を見て、必要なら調整する。
- **種類の語彙は データ／状態／単位／タイミング／列挙値／その他 とする**（②と同じ語彙）。
- **出どころに②の影響仮説（(d)）を含める（合意した範囲を広げる）。**
  再確認（由来が `知見 CC-NNN`。LLM を使わない）が無いと、知見が効いて漏れを防げた関係ほど確認した回数・最終確認日が更新されない（(a)〜(c) は漏れた・後から増えたものしか拾わない）。
  再確認以外の `関係あり` も、工程4a で当てて CHD §4 で直した関係で、次の CR に効く。②が未実装の間は (d) を行わない（1.4「import の向き」の `ImportError` の扱い）。
- **X を粗くするか（フィールド → 型）は LLM に任せる（3.0.5）。** Y が X のフィールドを一括で扱うか、特定のフィールドに依存するかは Y のコードを読まないと決められず、スクリプトの固定の規則（常に型にする・常に粗くしない）では関係ごとの違いを表せない。
  判断の目安と、根拠を理由に書くこと（Step D で人が見直す）を 3.0.5・3.4 に書いた。
- **スクリプトの中の細部は実装時にテストで確定する**（①と同じ方針）: 要約の列と並び、同じ（X, 種類, Y）のまとめ方、`warnings` の内容、提案の表の検査の細部。
  ファイル間の約束事（3.0.2 の場所と列、3.0.3 の照合、3.1 の関数・サブコマンド・終了コード、3.4 の提案の表の列、②と共有する関数）を変える必要が出た場合は、
  実装を止めて人に相談する（②のプランも直す）。

---

## 8. レビュー

AIレビュー結果: [plans/review/PLAN-20261102-cochange-knowledge-review.md](review/PLAN-20261102-cochange-knowledge-review.md)

---

## 9. 承認

| 項目 | 内容 |
|---|---|
| 承認者 | ユーザー（セッション内で承認） |
| 承認日 | 2026-11-21 |
| 備考 | |
