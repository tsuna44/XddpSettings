# PLAN-20261223-sp-id-full-form-required

作成日: 2026-12-23  
ステータス: **実装完了**（2026-12-24。`make smoke-full` は未実施）（人の決定は 1.3。D1〜D3 は 2026-12-23 に人が推奨案〔すべて (b)〕に決定。D4〔Mermaid の中も検査する〕は同日に人が (a) に決定。AI レビューのラウンド 1・2 の指摘で I3〔3.1。CRS の変更履歴に出る ID は見ない、要求書の ID は許す〕と ANA の仮番号・ツール要求 ID の扱い〔3.3〕を足した。AI レビュー後に人の承認が必要）

---

## 1. 背景・目的

PLAN-20261223-specout-lint-f2f4-and-sp-id-format（実装完了・ADR-0052）で持ち越した D3 (c) を、人が 2026-12-23 に決めた。

- **CR プレフィクスを省いた ID は、どの成果物でも使わない**（理由: 「わからなくなるので」）。
  `SP-001-002.010` のような短縮形も、`SP-001-001.010・.020` の `.020` のような略記も禁止する。
- 工程2 の ANA の仮番号（`SP-1`・`SR-2` 等。CRS の ID ができる前の番号）は、ANA の中では対象外とする。

今は短縮形を許している。S7 は短縮形でも CRS の ID の末尾と一致すれば通し（`artifact_lint.py:884` の `cid.endswith("-" + tail)`）、
CRS の本文（根拠・変更履歴）と工程5 より後の成果物には、短縮形を見る検査が無い。

事実確認の範囲: 下記は 2026-12-23 に grep・Read で確認した。確認していないものは「未確認」と書く。

### 1.1 調査結果（成果物の実態。CR-2026-910、`work/`・`review/`・`ripple/` は除く）

| 成果物 | CR プレフィクスの無い ID（SP だけの数。UR・SR・略記は「例」に書く） | 例 |
|---|---|---|
| `03_change-requirements/CRS-CR-2026-910.md` | 20 か所 | L73（根拠）`SR-001-001・SP-001-001.020`、L84 `ANA §6 SR-1`（ANA の仮番号）、L264〜269（変更履歴）`SP-001-003.010`。ほかに UR 5・SR 19・CR の部分だけの省略 4・略記 2（L264・267） |
| `04_specout/device-svc/SPO-CR-2026-910.md` | 12 か所 | L131 `CRS SP-001-001.020`、L197 `SP-001-001.010・.020`（略記）、L207 |
| `04_specout/notify-svc/SPO-CR-2026-910.md` | 13 か所 | L89・102（Mermaid のコードブロックの中）・115・215・401・463・509・512・514。ほかに UR 3（L509・510）（PLAN-20261223-specout-lint-f2f4-and-sp-id-format「1.1 調査結果 A」） |
| `04_specout/device-svc/SPO-CR-2026-910-hypotheses.md` | 1 か所 | L27 `SP-001-003.010` |
| `04_specout/notify-svc/SPO-CR-2026-910-hypotheses.md` | 0 か所 | UR 1（L26 `CRS UR-001`） |
| `04_specout/device-svc/work/prelim-index.md`（S7 の対象なので載せる） | 0 か所 | 略記 1（L11 `…SP-001-001.010・.020`） |
| `02_analysis/ANA-CR-2026-910.md` | 17 か所 | 仮番号 `SP-1`・`SR-2`、要求書の ID を省いた `UR-01`（ANA の中は対象外） |

- CRS は要求書の ID（2 桁。CRS の ID ではない。要求書 `01_requirements/xddp-fullrun-req.md` の ID）を書いている。`CR-2026-910-UR-01` が L72・84・111・202・239、`CR-2026-910-UR-02` が L72・127・240。L239・L240 は「ID対応（要求書→CRS）」で、要求書から CRS への対応を示す正当な引用。
- CRS L239 の `` `CR-2026-910-UR-001`・`-SR-001-001` ``、L111・L202 の `-UR-02`、L240 の `-SP-001-003.020` のように、CR の部分だけを省いた形もある。
- DSN・CHD・TSP 以降は、この CR にはまだ無い（`05_architecture/`〜`10_test-results/` にファイルが無いことを 2026-12-23 に確認）。
- CRS に無い当該 CR の ID（I3 に当たるもの）は、CRS・SPO・hypotheses・prelim-index のどれにも無い。

### 1.2 調査結果（ツール側）

| 事実 | 根拠 |
|---|---|
| spec-writer は ID に CR プレフィクスを付けるよう規定しているが、規定は CRS §2 の構造上の位置向けで、根拠・変更履歴の本文に書く ID の書き方は無い。変更履歴の例が `CR-…-SP-001-001.020` と省いた形 | `agents/xddp-spec-writer-agent.md:51-58`（`### ID Numbering Rules`）、`:120` |
| CRS の L13 は、構造上の位置（`#### UR-`・`###### SR-`・`- **SP-…**：`）の CR プレフィクスの欠落だけを見る | `artifact_lint.py:114-116`（`CRS_*_NO_CR_RE`）、`_lint_crs`（L475〜）の L13 |
| `artifact_lint.py` の検査は doc type ごとに分かれ、`CRS`・`ANA`・`SPO`・`SPEC`（フロントマター）だけが専用の検査を持つ。DSN・CHD・TSP には無い | `lint_file`（L1181）、`--doc-type` は自由文字列 |
| 全ての AI レビューは「## Invoke Reviewer」で `artifact_lint.py --doc-type {DOCUMENT_TYPE}` を通る。使われる DOCUMENT_TYPE は TSP・CHD・DSN・CRS・SPO・SPEC・ANA・REQ・PLAN・RCA | `xddp-common/procedures/invoke-reviewer.md`、`grep 'DOCUMENT_TYPE:'` |
| S7 は cross SPO を飛ばす | `artifact_lint.py` の S7（`if is_cross:` で `checks_skipped`） |
| CR の内部構造を仮定しない方針（ID の読み取りは CR 部を `\S+` 等で読む） | `artifact_lint.py:104-106`（`CRS_SP_ITEM_RE` とコメント） |
| 下流のスクリプトは CR プレフィクス付きの ID だけを読む（短縮形は黙って読み飛ばす） | `xddp-06-design/scripts/chd_sp_coverage.py:31-40`（`_sp_id_re`）、`crs_dropped_refs.py`（`id_re`）、`crs_added_refs.py`・`crs_rewritten_refs.py`（同じ `id_re`） |
| ID の書き方を決めた共通の規約ファイルは無い。事実上の正は CRS テンプレートの「記述ルール」と spec-writer の ID Numbering Rules | `xddp-03-req/templates/03_change-req-spec-template.md:24-42`、`skills/xddp-rules/` に該当なし |
| 番号を途中までしか書かないプレースホルダーのテンプレートがある | CHD テンプレート `06_change-design-document-template.md:35・46・94・151・215`、`xddp-rules/xddp.design.rules.md:13・136`、TM テンプレート `06_tm-template.md:30`、TSP テンプレート `09_test-specification-template.md:88-90` |
| ID の書き方を示さずに SP の ID を書かせる agent がある。designer は変更履歴の行に `SP-{ID}` と書かせる（`{ID}` にフル ID を入れると `SP-CR-…` になる） | `xddp-test-runner-agent.md:78`（`{SP番号}`）、`xddp-verifier-agent.md:147`（`SP番号` 列）、`xddp-designer-agent.md:167・184・252・258` |
| test-writer は TSP に、このツール自身の要求 ID `UR-035` を書かせる | `xddp-test-writer-agent.md:160`（「CR分割を検討してください（UR-035）」） |
| 全成果物の変更履歴の節の見出しは「変更履歴」を含む | CRS `## 7. 変更履歴`、DSN `## 7.`/`## 4. 変更履歴`、CHD `## 9. 変更履歴`、TSP `## 6. 変更履歴`（各テンプレート） |
| CRS から消した ID は、人の決定で下流に残ることがある（残して人が直す `kept.json`・本文の言及 `mention`・今は派生させない `deferred.json`）。消した ID は CRS の変更履歴に ID・タイトル・理由が書かれる | `xddp-common/procedures/propagate-crs-changes.md`、`crs_dropped_refs.py:15-30`、`xddp-spec-writer-agent.md:120`（ADR-0047） |
| TRS の NG の項目「変更要求仕様書への影響」のひな形が `{SP番号}` で、`trs_human.py` が同じ文字列を未記入の判定に使う | `xddp-10-test-run/templates/10_test-results-template.md:56`、`xddp-10-test-run/scripts/trs_human.py:62` |
| CHD §7 の列名 `対応SP番号` は `crs_dropped_refs.py` が列名で読む | `crs_dropped_refs.py:377・437`（`col(t[1], "対応SP番号", "対応SP")`） |
| ANA テンプレートは要求番号 `要求-001` を §2 の見出しに置き、§3・§5 に CR プレフィクス付きの仮の UR 番号（`{CR番号}-UR-00x`）を書かせる | `xddp-02-analysis/templates/02_req-analysis-memo-template.md:51・82・98` |
| `test-fixtures/`（リポジトリ直下）に CRS・SPO 等の fixture がある | `find test-fixtures -name 'SPO-*.md'`（前のプランの検証で lint をかけた） |

### 1.3 人の決定（2026-12-23）

- CR プレフィクスを省いた ID（短縮形・略記）は全成果物で禁止する。
- ANA の仮番号は（ANA の中では）対象外。

### 1.4 設計判断（2026-12-23 に人が推奨案に決定）

| # | 論点 | 案 | 推奨 |
|---|---|---|---|
| D1 | 禁止する ID の種別 | (a) SP だけ／(b) UR・SR・SP すべて | **(b)**。CRS L73 のように SR も短縮形で書かれており、「わからなくなる」理由は UR・SR にも当てはまる |
| D2 | 規定の置き場所 | (a) 共通の規約ファイルを新設し、各 agent から参照させる／(b) ID を書く各 agent・テンプレートに同じ1文を書く | **(b)**。agent は参照先のファイルを読み落とすことがあり、1文なのでトークンの負担も小さい。実効的な防止は機械検査（3.1）で行う |
| D3 | 機械検査の範囲 | (a) CRS・SPO 系だけ／(b) Invoke Reviewer を通る CRS 以降の成果物（CRS・SPO・DSN・CHD・TSP・SPEC）すべて | **(b)**。全ての AI レビューが `artifact_lint.py` を通るので、doc type を足すだけで全工程に効く |
| D4 | コードブロックの中の扱い | (a) Mermaid のブロックだけ検査する／(b) コードブロックは全て検査しない | **(a)**（2026-12-23 に人が決定）。図は人が読む成果物の一部で、CR-2026-910 の notify-svc の SPO L102（Mermaid の注記）に短縮形がある。Mermaid 以外は、コード・ログの引用を誤検出しないため検査しない |

**AI レビューのラウンド 1・2 で足した設計（人の承認の対象）:** I3（当該 CR の ID が CRS に実在するか。3.1）。短縮形の検査だけでは、レビューの修正役が `SR-1` を `CR-2026-910-SR-1` のように CR プレフィクスを付けて「直す」と、偽の ID が通る。これを止めるため。
- CRS の変更履歴に出る ID（CRS から消した ID）は I3 で見ない（error も warning も出さない）。消した ID の下流の扱いは削除の派生（`crs_dropped_refs.py` の scan と `propagate-crs-changes.md` の人の決定）が受け持つ。lint が出すと、レビューループが 🟡 でも修正役を動かし（`xddp-common/procedures/review-loop.md:66`）、人が残すと決めた ID を消してしまうため。
- 要求書（`01_requirements/` 直下の `.md`）に出る ID は許す（I1・I3 とも。要求書から CRS への ID の対応を書けるようにするため）。

---

## 2. 変更対象ファイル

| ファイル | 変更種別 | 概要 |
|---|---|---|
| `ClaudeCode/.claude/skills/xddp-common/scripts/artifact_lint.py` | 修正 | 検査カテゴリ `ids`（I1 短縮形・I2 略記・I3 当該 CR の ID の実在）を足す。S7 は hypotheses・prelim-index に I1〜I3 を当てる検査に変える。冒頭説明・docstring |
| `ClaudeCode/.claude/skills/xddp-common/scripts/tests/test_artifact_lint.py` | 修正 | 4.2 のテスト。S7 の既存テスト 9 件（L1499〜1544）を新しい契約に合わせて直す |
| `ClaudeCode/.claude/agents/xddp-reviewer.md` | 修正 | `LINT_RESULTS` の契約（L123〜135）に `ids` を足し、L132 の S7 の説明を直す |
| `ClaudeCode/.claude/agents/xddp-spec-writer-agent.md` | 修正 | `### ID Numbering Rules` に本文の ID・ANA の仮番号・要求書の ID の書き方を足す。L120 の例を直す |
| `ClaudeCode/.claude/agents/xddp-specout-document-agent.md`、`xddp-specout-prelim-agent.md` | 修正 | SP の ID の規定に CR プレフィクス・略記を明記 |
| `ClaudeCode/.claude/agents/xddp-architect-agent.md`、`xddp-designer-agent.md`、`xddp-test-writer-agent.md`、`xddp-test-runner-agent.md`、`xddp-verifier-agent.md`、`xddp-chd-sync-agent.md`、`xddp-design-sync-agent.md`、`xddp-specs-uc-agent.md`、`xddp-specs-mod-agent.md`、`xddp-coder-agent.md` | 修正 | 3.3 の共通の文を足す（場所は 3.3 の表）。個別の直し（designer L252、test-writer L160、test-runner L78、verifier L147） |
| `ClaudeCode/.claude/skills/xddp-06-design/templates/06_change-design-document-template.md` | 修正 | L35・46・94・151・215 のプレースホルダー（§7 の列名 `対応SP番号` は変えない） |
| `ClaudeCode/.claude/skills/xddp-10-test-run/templates/10_test-results-template.md`、`ClaudeCode/.claude/skills/xddp-10-test-run/scripts/trs_human.py` | 修正 | L56・L62 の `{SP番号}` を `{SP-ID}` にそろえる（両方を同時に直す。`trs_human.py` は同じ文字列で未記入を判定するため） |
| `ClaudeCode/.claude/skills/xddp-rules/xddp.design.rules.md` | 修正 | L13・136 のプレースホルダー |
| `ClaudeCode/.claude/skills/xddp-06-design/templates/06_tm-template.md` | 修正 | L30 のプレースホルダー |
| `ClaudeCode/.claude/skills/xddp-09-test/templates/09_test-specification-template.md` | 修正 | L88〜90 のプレースホルダー |
| `ClaudeCode/.claude/skills/xddp-03-req/templates/03_change-req-spec-template.md` | 修正 | 「記述ルール」の「ID管理」（L42）に本文の ID の規則を足す |
| `README.md` | 修正 | artifact_lint の行（L242）に `ids` を足し、S7 の説明を直す |
| `docs/adr/ADR-0053-id-full-form-required.md` | 追加 | 決定の記録 |
| `docs/adr/ADR-0052-specout-lint-name-matching-and-sp-id-check.md` | 修正 | Status と Decision の S7 の箇条に、ADR-0053 で置き換えたことを書く |
| `docs/adr/README.md` | 修正 | ADR-0053 の行を足す |

---

## 3. 変更内容

### 3.1. `artifact_lint.py` — `ids` カテゴリ（I1・I2・I3）

**変更前:** 本文の ID の書き方を見る検査は無い（CRS L13 は構造上の位置だけ）。

**変更後:** `lint_file` の戻り値に `"ids": _lint_ids(lines, doc_type, path)` を足す。戻り値は `{"applicable": bool, "issues": [...], "checks_skipped": [...]}`。各 issue は `{"check", "level", "id", "message"}` で、`id` には問題の ID の文字列を入れ、`message` に行番号（`L{n}`）を入れる。同じ検査の同じ ID は 1 件にまとめ、`message` に全ての行番号を書く（`L89・L102`。最初の行だけだと、修正役が 1 ラウンドに 1 か所しか直せないため。実装時に変更）。

- **対象の doc type:** `CRS`・`SPO`（cross を含む）・`DSN`・`CHD`・`TSP`・`SPEC`。それ以外（`ANA`・`REQ`・`PLAN`・`RCA` 等）は `applicable: False`。
- **対象外の行:** Mermaid 以外のコードブロック（```` ``` ```` の間）。Mermaid のブロック（今ある `MERMAID_FENCE_RE` に当たる行で始まるもの）の中は、本文と同じに I1〜I3 で検査する（D4。`test-fixtures/`・テンプレート・CR-2026-910 の Mermaid 147 ブロックに I1・I2 の正規表現を当て、当たったのは L102 の短縮形とその退避だけで、誤検出は無い）。インラインのバッククォートの中は検査する（ID はバッククォートで囲んで書かれることが多いため）。CRS では L13 が見る構造上の位置の行（`CRS_UR_NO_CR_RE`・`CRS_SR_NO_CR_RE` に当たる見出し、`CRS_SP_ITEM_NO_CR_RE` に当たる SP の項目の行）を I1 で見ない（二重に出さない）。
- **I1（短縮形。error）:** CR プレフィクスの無い UR・SR・SP の ID。
  ```python
  ID_SHORT_RE = re.compile(r"(?<![A-Za-z0-9_.-])((?:UR|SR|SP)-\d+(?:[-.]\d+)*)(?![0-9])")
  ```
  前が英数字・`_`・`.`・`-` でない（フル ID の `…-SP-` は `-` が前に来るので当たらない）。境界は ASCII に限る（日本語の直後の ID も取り出す）。CR の形は仮定しない（前の文字だけを見る）。
  CR の部分だけを省いた形（`` `CR-2026-910-UR-001`・`-SR-001-001` `` の `-SR-001-001`、`-UR-02`）も I1 とする:
  ```python
  ID_CR_OMITTED_RE = re.compile(
      r"(?:^|(?<=[\s`*・、,，／/〜~（(「|：:]))(-(?:UR|SR|SP)-\d+(?:[-.]\d+)*)(?![0-9])")
  ```
  （行頭か、空白・バッククォート・`*`・区切り・開きかっこ・コロン・表の縦線の直後の `-UR-` だけに当てる。CR の部分がどの文字で終わるかを仮定しないため、「前がこの文字でない」の形にしない。テンプレートの `{CR番号}-UR-001` や、英数字以外で終わる CR 名〔例 `CR-2026-決済`〕のフル ID に当たらない。Markdown の箇条書き `- UR-…` は `-` の後ろに空白があるので当たらない）
  メッセージ: 「CR プレフィクスの無い ID「{id}」（L{n}）。CRS の ID ならフル ID で書く。ANA の仮番号なら ANA の節と要求番号で書く。要求書の ID なら要求書に書かれたとおりに「要求書 {ID}」と書く。CR プレフィクスを付けて ID を作らない」。
- **I2（略記。error）:** ID の後ろに区切り（`・`・`、`・`,`・`，`・`／`・`/`・`〜`・`~`）を挟んで `.数字` だけを続けた形（`…SP-001-001.010・.020` の `.020`）。1つずつバッククォートや太字で囲んだ形（`` `…010`・`.020` ``）も見る。
  ```python
  ID_ABBREV_RE = re.compile(r"(?:UR|SR|SP)-\d+(?:[-.]\d+)*((?:[`*]*\s*[・、,，／/〜~]\s*[`*]*\.\d+)+)")
  ```
- **I3（当該 CR の ID の実在。error）:** 当該 CR の CRS を求められる成果物で、当該 CR のプレフィクスを付けた UR・SR・SP の ID が、CRS に無いもの。
  - CR と CRS の求め方: `path` の親を上にたどり、`03_change-requirements/` ディレクトリを持つ、いちばん近い親を CR のフォルダとし、CR = そのディレクトリ名、CRS = `{CR のフォルダ}/03_change-requirements/CRS-{CR}.md` とする（CRS 自身・SPO・DSN・CHD・TSP がこの形の下にある）。CR のフォルダが見つからなければ I3 は `checks_skipped`（`SPEC` の latest-specs 等）。CR のフォルダはあるが CRS が無いときは次の箇条の warning とする（要求書の ID を許す扱いは、CRS が無くても効く）。
  - 照らす ID の取り出し: `r"(?<![A-Za-z0-9_.-])" + re.escape(CR) + r"-(?:UR|SR|SP)-\d+(?:[-.]\d+)*(?![0-9])"`（CR の形を仮定しない。左の境界は、当該 CR の名前が別の CR の名前の末尾と同じとき〔例 当該 `2026-910`、別 `CR-2026-910`〕に、別の CR の ID を拾わないため）。CRS の ID は `crs_ids()`（UR・SR・SP）で得る。CRS のファイルが無い・読めない・ID が 0 件なら I3 は warning 1 件（「CRS が無い、または ID を列挙できないため I3 を検査不可」）。
  - **対象外の節:** `##` の見出しが「変更履歴」を含む節（削除した ID は変更履歴に正当に残るため）。
  - **CRS から消した ID（見ない）:** CRS の「変更履歴」の節に出る当該 CR の ID は、CRS に無くても I3 で出さない。消した ID の下流の扱いは削除の派生（`crs_dropped_refs.py` scan・`propagate-crs-changes.md`）が人の決定とともに受け持つ。lint が warning でも出すと、レビューループが修正役を動かし（`review-loop.md:66`。🟡 の未対応が無くなるまで回す）、人が残すと決めた ID（kept・mention・deferred）を消してしまうため。
  - **要求書の ID（許す）:** `{CR のフォルダ}/01_requirements/` 直下の `.md`（`REQ-{CR}.md` 等。`req-assist/` の下は読まない）から、`ID_SHORT_RE`・`ID_CR_OMITTED_RE`（I1 と同じ境界つきの正規表現）と当該 CR のフル ID の正規表現で ID を取り出し、その集合に**完全一致**する ID は I3 でも I1 でも出さない（要求書から CRS への ID の対応を書くため。CR プレフィクスの無い要求書の ID〔`UR-01` 等〕も含む）。部分文字列では照らさない（要求書にフル ID `CR-2026-970-UR-01` だけがあるとき、短縮形 `UR-01` は I1 の正規表現では取り出されないので許されない。`UR-01` は `UR-012` からも取り出されない）。CR のフォルダが求められないとき（latest-specs 等）は、この扱いは無い。
  - 他の CR のプレフィクスの ID は見ない（過去の CR を引くことがあるため）。
  - メッセージ: 「CRS に無い ID「{id}」（L{n}）。CRS の ID を写し間違えたか、CRS の ID でないもの（ANA の仮番号等）に CR プレフィクスを付けています」。

**理由:** I1・I2 は人の決定（省略の禁止）を全成果物で機械的に守らせる。I3 は、I1 の修正で CR プレフィクスを付けて作った偽の ID を止める。消した ID・要求書の ID の扱いは、人の決定と正当な引用を error にしないため。CR の形は仮定しない（CRS のフォルダ名を CR とし、`re.escape` で照らす）。

### 3.2. `artifact_lint.py` — S7 を hypotheses・prelim-index の検査にする

**変更前**（`_spo_unresolved_sp_ids`、L869〜886 と `_lint_spo` の S7）: SPO 本文・hypotheses・prelim-index の `SP-…` を取り出し、CRS のフル ID と一致するか、フル ID が `-SP-…` で終われば通す。

**変更後:**
- SPO 本文は `ids`（I1〜I3）が見るので、S7 は見ない（二重に出さない）。
- S7 は `SPO-{CR}-hypotheses.md`・`work/prelim-index.md` に I1・I2・I3 と同じ検査を当て、`>` で始まる行は見ない（テンプレートの注記のため。今と同じ）。結果は `check: "S7"`、メッセージの先頭にファイル名と元の検査名（`[I1]` 等）を付ける。
- `_spo_unresolved_sp_ids` は消し、`ids` と S7 は共通の関数（`_id_form_issues(lines, cr, valid_ids, skip_quotes, skip_history)`。名前は実装時に決めてよい）を使う。
- cross では S7 を今どおり `checks_skipped` にする（hypotheses・prelim-index を作らない）。cross SPO 本文は `ids` が見る。
- CRS が無い（または ID が 0 件の）ときの warning は `ids` の I3 が 1 件だけ出し、S7 は重ねて出さない。S7 の I1・I2 は CRS が無くても検査する。

**理由:** 一つの規則（I1〜I3）を、ファイルの種類にかかわらず同じ関数で当てる。cross SPO もこれで検査に入る。CR の形を仮定しない。

### 3.3. agent・テンプレートの規定文（D2 の (b)）

**共通の文**（日本語の agent は日本語、英語の節は同じ意味の英語で書く）:

```
UR・SR・SP の ID は、本文・表・見出し・図のどこに書くときも、CR プレフィクス付きのフル ID（例 `{CR_NUMBER}-SP-001-001.010`）で書く。
CR プレフィクスを省いた形（`SP-001-001.010`）や、`…010・.020` のような略記をしない。
ANA の仮番号（`SR-1`・§3・§5 の仮の UR 番号等）は ID として写さず、ANA の節と要求番号（例「ANA §2 の要求-001」）で書く。要求書の ID は、要求書に書かれたとおりに「要求書 {ID}」と書いてよい。CR プレフィクスを付けて ID を作らない。
（artifact_lint の I1〜I3・S7 で error になる）
```

| agent | 足す場所 | 個別の直し |
|---|---|---|
| spec-writer | `### ID Numbering Rules` の末尾 | L120 の例 `CR-…-SP-001-001.020` → `{CR_NUMBER}-SP-001-001.020` |
| specout-document | 「**SP の ID の書き方:**」の段落（前のプランで足した） | 共通の文に置き換える |
| specout-prelim | 「根拠（CRS）」の規定（L218〜219） | 共通の文の1行目・2行目を足す |
| architect | `### Output` の先頭 | — |
| designer | `### Output` の先頭 | L252 `SP-{ID}を追記` → `{SP-ID}を追記` |
| test-writer | `### Test Case Generation Rules` の末尾 | L160 の「（UR-035）」を消す（このツール自身の要求 ID で、成果物の読み手には意味が無い） |
| test-runner | `### Phase D` の末尾 | L78 `{SP番号}` → `{SP-ID}`（CR プレフィクス付き） |
| verifier | `### Output Format` の先頭 | L147 の列名 `SP番号` → `SP-ID` |
| chd-sync・design-sync | `### Process` の末尾 | — |
| specs-uc・specs-mod | `### Output Format` の先頭 | specs-mod L85 の既存の規定はそのまま（共通の文と矛盾しない） |
| coder | `### Rules (strictly enforced)` の末尾 | コードは lint を通らないので規定だけ |

**テンプレート**（Before → After）:

| ファイル | Before | After |
|---|---|---|
| CHD テンプレート L35・151・215 | `{CR番号}-SP-001` | `{CR番号}-SP-XXX-YYY.ZZZ` |
| CHD テンプレート L46・94、design rules L13・136 | `{CR番号}-SP-{番号}：{仕様名}` | `{CR番号}-SP-XXX-YYY.ZZZ：{仕様名}` |
| TM テンプレート L30 | `{CR番号}-SP-XXX, {CR番号}-SP-YYY` | `{CR番号}-SP-XXX-YYY.ZZZ, {CR番号}-SP-XXX-YYY.ZZZ` |
| TSP テンプレート L88〜90 | `{CR番号}-SP-x-y.z` | `{CR番号}-SP-XXX-YYY.ZZZ` |
| CRS テンプレート L42「ID管理」の末尾 | （なし） | 「本文（根拠・説明・変更履歴等）・表・図に書く ID も CR プレフィクス付きのフル ID で書き、略記をしない。ANA の仮番号は ID として写さず、ANA の節と要求番号で書く。要求書の ID は「要求書 {ID}」と書く（artifact_lint の I1〜I3）」 |
| TRS テンプレート L56・`trs_human.py` L62 | `あり（{SP番号}: {修正内容の要旨}）／なし` | `あり（{SP-ID}: {修正内容の要旨}）／なし` |

**理由:** 書き手の agent に規則が無いと短縮形が出る（1.1）。プレースホルダーが番号を途中までしか示さないと、書き手が形を推測する。ANA の仮番号を CRS に写すと、I1 の修正で偽の ID が作られうる（I3 で止めるが、書く前に規定しておく）。CHD §7 の列名 `対応SP番号` は `crs_dropped_refs.py` が列名で読むので変えない（中身はフル ID）。

### 3.4. reviewer の契約

**変更前**（`agents/xddp-reviewer.md` L123〜135）: `crs`・`ana`・`spo` の各カテゴリを説明し、L132 は「S7 (SP-IDs in the SPO, hypotheses and prelim-index that cannot be resolved to a CRS ID)」。

**変更後:**
- 「When `DOCUMENT_TYPE` is CRS, SPO, DSN, CHD, TSP or SPEC, it additionally contains an `ids` category holding I1 (UR/SR/SP IDs without the CR prefix, including CR-omitted forms like `-SR-001-001`), I2 (abbreviated IDs such as `…010・.020`) and I3 (IDs with this CR's prefix that the CRS does not define). I3 does not look at 変更履歴 sections or at IDs that appear in the CRS 変更履歴 (deleted IDs are handled by the CRS deletion propagation), and I1/I3 allow IDs that appear in the CR's requirement documents (`01_requirements/*.md`). Among fenced code blocks, only Mermaid blocks are checked.」を足す。
- L132 の S7 を「S7 (I1〜I3 applied to the hypotheses and prelim-index files, skipping `>` lines)」にする。
- L133 の `crs`/`ana`/`spo` を `crs`/`ana`/`spo`/`ids` にする（error→🔴・warning→🟡）。

**理由:** reviewer は `LINT_RESULTS` の各カテゴリを契約で知る。`ids` を書かないと、reviewer が指摘として写す重要度が決まらない（「the other categories」として 🟡 になる）。

### 3.5. README・ADR

- `README.md` L242 の artifact_lint の行: 「SPO・影響仮説・下調べ索引の SP-ID が CRS の ID に解決できること〔S7〕」を「影響仮説・下調べ索引に `ids` と同じ検査〔S7〕」にし、「ID の書き方の検査（`--doc-type` が CRS・SPO・DSN・CHD・TSP・SPEC：CR プレフィクスの無い ID〔I1。CR の部分だけを省いた `-SR-…` を含む〕・略記〔I2〕・当該 CR の CRS に無い ID〔I3。変更履歴の節と、CRS の変更履歴に出る ID〔消した ID〕は見ない〕。要求書〔`01_requirements/` 直下〕に出る ID は I1・I3 とも許す。コードブロックは Mermaid だけ見る）」を足す。
- ADR-0053（新規）: Context（人の決定・1.1・1.2）、Decision（3.1〜3.3）、Consequences（4.1 の影響と既知の限界）。
- ADR-0052: `Status: Accepted` → `Status: Accepted（S7 と CR プレフィクスの省略の扱いは ADR-0053 で置き換え）`。Decision の S7 の箇条の末尾に「（ADR-0053 で、省略を禁止し S7 を影響仮説・下調べ索引の検査に変えた）」。
- `docs/adr/README.md`: ADR-0053 の行を足す。

**理由:** CLAUDE.md「実装後の関連ドキュメント更新」（スクリプトの役割の変更 → README の表）と、設計判断の ADR への記録。

---

## 4. 影響範囲・検証

### 4.1 影響範囲

- 影響するスキル・コマンド: AI レビューを行う全スキル（`/xddp-03-req`・`/xddp-04-specout`・`/xddp-05-arch`・`/xddp-06-design`・`/xddp-09-test`・`/xddp-11-specs`・`/xddp-review`・`/xddp-revise`・`/xddp-sync-design` 等）。lint の結果に `ids` が増える。
- 既存の成果物: CR-2026-910 の CRS・SPO は I1・I2、hypotheses・prelim-index は S7 で error になる（1.1。I3 に当たるものは無い）。後方互換性は考慮しない（CLAUDE.md）。直すか作り直すかは人が決める。
- 下流のスクリプト（`chd_sp_coverage.py`・`crs_*_refs.py`）は変えない。フル ID だけを読む今の動きが、この決定と合う。lint の結果のカテゴリを読む箇所は `tools/harness/smoke_full.py:1110` と `xddp-02-analysis/SKILL.md:153-156` で、どちらも `crs` だけを見るので、`ids` を足しても動きは変わらない（2026-12-23 に grep で確認）。
- **既知の限界:**
  - TM・テスト結果（工程10）・コードは、レビューの lint を通らないので規定だけ（機械検査なし）。TM の行はスクリプト（`crs_added_refs.py` 等）と designer がフル ID で書く。
  - スキル本文が成果物を直接書く経路（工程5 の cross DSN 等）には agent の規定が届かない。レビューの lint（`ids`）で拾う。
  - I2 は `.数字` で始まる略記だけを見る。`SP-001-001.010〜030` のような別の略記は見ない。
  - I3 は当該 CR のプレフィクスの ID だけを見る。他の CR のプレフィクスを付けた誤りは見ない。**退行:** 今の S7 は SPO・hypotheses・prelim-index の他の CR のプレフィクスの SP-ID（例 `CR-001-SP-001-001.009`）を error にしているが、変更後は拾わない（I3 を他の CR に広げると、CR の形を仮定せずに CR の部分を区切れないため）。
  - I3 は変更履歴の節の ID と、CRS の変更履歴に出る ID を見ない。消した ID が下流に残っていても lint は出さない（削除の派生の scan が受け持つ）。同じ規則のため、CR プレフィクスを付けて作った偽の ID（例 `CR-2026-910-SR-1`）も、CRS の変更履歴にその ID が書かれると I3 に出ない。規定（3.3）で防ぐ。
  - Mermaid 以外のコードブロックの中の短縮形・略記は見ない（D4）。今の S7 は SPO 本文・hypotheses・prelim-index のコードブロックの中も見ているので、その分は狭くなる。
  - 要求書に出る ID は I1・I3 とも許す。要求書の ID が CRS の短縮形と同じ字面（例 要求書が `UR-001` を使い、CRS の `CR-…-UR-001` を省いて `UR-001` と書く）だと区別できず、通る。
  - ANA の §3・§5 の仮の UR 番号（`{CR番号}-UR-00x`）を CRS 以降に写すと、CRS の UR と番号が一致すれば検査を通る（I3 は ID の実在だけを見る）。規定（3.3）で防ぐ。
  - 本文の `UR-`・`SR-`・`SP-` で始まる別の語（ID でないもの）が数字を続けると I1 に当たる。このツール自身の要求 ID（`UR-035` 等）を成果物に書かせる agent は 3.3 で直す。他に無いかは実装時に `grep` で確かめる。

### 4.2 テスト（`test_artifact_lint.py`）

| # | ケース | 期待 |
|---|---|---|
| 1 | I1: CRS の根拠に `SR-001-001・SP-001-001.020`、変更履歴に `SP-001-003.010` | I1 error が 3 件 |
| 2 | I1: CRS の L13 の位置（`- **SP-001-001.001**:`） | L13 だけ（I1 は出さない） |
| 3 | I1: フル ID `CR-2026-970-SP-001-001.001`・`CR-2026-970-UR-001`／プレースホルダー `{CR番号}-UR-001`／英数字以外で終わる CR 名のフル ID `CR-2026-決済-SP-001-001.010` | どれも出ない |
| 4 | I1: 日本語の直後 `根拠はSP-001.001`／英字の直後 `TSP-001`／`.` の直後 `v1.SP-1` | 前者は error、後の 2 つは出ない |
| 5 | I1: Mermaid 以外のコードブロック（言語名なし・`python` 等）内の短縮形／インラインのバッククォート内／Mermaid のブロック内の注記 `note for A "CRS SP-001-001.010"`／Mermaid のブロックを閉じた後の本文と、その後の別のコードブロック内 | 1 つ目は出ない。2・3 つ目は error。4 つ目は本文が error、別のコードブロック内は出ない |
| 5a | Mermaid のブロック内: 略記 `…010・.020`／当該 CR の CRS に無い ID／正しいフル ID | I2 error／I3 error／出ない。S7（hypotheses・prelim-index）でも同じ |
| 6 | I2: `CR-2026-970-SP-001-001.010・.020`、`…010、.020`、`…010 / .020`、1つずつ囲んだ `` `…010`・`.020` ``・`**…010**・**.020**`／フル ID の並び `CR-2026-970-SP-001-001.010・CR-2026-970-SP-001-001.020` | 並び以外は I2 error。並びは出ない |
| 7 | I3: CRS の本文に `CR-2026-970-SR-1`（CRS に無い）、変更履歴に `CR-2026-970-SP-001-009.010「…」を削除` | 前者は I3 error、後者は出ない |
| 7a | I3: CHD の本文に `CR-2026-970-SP-001-009.010`（CRS に無く、CRS の変更履歴にある） | 出ない（error も warning も無い） |
| 7b | I3: CRS の本文に `CR-2026-970-UR-01`（CRS に無く、`01_requirements/REQ-CR-2026-970.md` にある）／`01_requirements/req-assist/` の下にだけある | 前者は出ない、後者は I3 error |
| 7d | I1: CRS の本文に `UR-01`（`01_requirements/REQ-CR-2026-970.md` に `UR-01` がある）／要求書には `CR-2026-970-UR-01` だけがあり CRS の本文に `UR-01`／要求書に `UR-012` だけがあり CRS の本文に `UR-01`／SPEC（latest-specs。CR のフォルダが無い）に `UR-01` | 1 つ目は出ない。2〜4 つ目は I1 error |
| 7c | I1: `` `CR-2026-970-UR-001`・`-SR-001-001` ``、`-UR-02`、箇条書き `- UR-001 は…` | 前の 2 つは I1 error（`-SR-001-001`・`-UR-02`）。箇条書きは `UR-001` が I1（`-` は当たらない） |
| 8 | I3: 他の CR のプレフィクス `CR-2026-001-SP-001-001.010`／CR のフォルダ名が `2026-970` のとき、本文に `CR-2026-970-SP-001-009.010`（別の CR の ID） | どちらも出ない |
| 9 | I3: CHD・TSP・DSN（`{CR}/06_design/{repo}/…` 等に置く）に CRS に無い当該 CR の ID | I3 error。`03_change-requirements/` はあるが CRS のファイルが無ければ I3 warning 1 件（I1・I2 は検査し、要求書にある ID は許す。S7 は warning を重ねない） |
| 10 | `ids` の対象: DSN・CHD・TSP・SPEC・SPO（cross を含む）で 1 と同じ本文 | I1 error。ANA・REQ・PLAN では `applicable: False`。SPEC（latest-specs）は I3 が `checks_skipped` |
| 11 | S7: hypotheses・prelim-index の短縮形・略記・CRS に無い当該 CR の ID | S7 error（ファイル名と `[I1]` 等つき）。`>` 行は出ない |
| 12 | S7: SPO 本文の短縮形 | `ids` の I1 だけ（S7 は出さない） |
| 13 | S7 の既存テスト 9 件（L1499〜1544） | 新しい契約に合わせて期待を直す。`test_s7_full_and_short_resolvable_ids_pass`・`test_s7_unresolvable_ids_are_errors`・`test_s7_number_shapes`・`test_s7_ascii_boundary`・`test_s7_runs_without_funcmap`・`test_s7_crs_missing_warning` は SPO 本文の検査が `ids` に移る（短縮形は I1、CRS に無い当該 CR の ID は I3）。`test_s7_checks_hypotheses_and_prelim_index`・`test_s7_template_notes_do_not_trigger` は S7 のまま（ID を短縮形にそろえる）。`test_s7_quote_lines_skipped_only_in_hypotheses_and_prelim_index` は他の CR のプレフィクス（`CR-001-…`）を使っており、変更後は I1・I3 のどちらにも当たらない（4.1 の退行）ので、当該 CR の CRS に無い ID に書き換えて同じ意図（`>` 行は見ない・本文は見る）を確かめる |
| 14 | テンプレート（CRS・CHD・TM・TSP・TRS・DSN・SPO・hypotheses・prelim-index）に lint をかける | I1・I2 が 0 件（プレースホルダーの退行を防ぐ） |
| 14a | `trs_human.py` の既存テスト | 全て通る（ひな形の文字列をテンプレートと同時に直す） |
| 15 | 既存の CRS・SPO・SPEC のテスト | 全て通る（短縮形を使う fixture があれば直す） |

### 4.3 実データでの検証

- CR-2026-910 の CRS・SPO・hypotheses に `artifact_lint.py` をかけ、1.1 の短縮形・略記が I1・I2・S7 で出ること（notify-svc の SPO L102 の Mermaid の中を含む）、CRS の要求書の ID（`CR-2026-910-UR-01` の L72・84・111・202・239、`CR-2026-910-UR-02` の L72・127・240）が I3 に出ないこと（`01_requirements/xddp-fullrun-req.md` にあるため）を確かめる（成果物は直さない）。
- `test-fixtures/` の CRS・SPO・DSN・CHD・TSP に `artifact_lint.py` をかけ、短縮形の有無と誤検出を確かめる。短縮形があれば fixture を直す（fixture はテストのデータで、成果物ではない）。

---

## 5. 確認項目

- [x] D1〜D3 の人の決定（すべて推奨案の (b)）、D4 の人の決定（(a)）
- [x] I3（CRS の変更履歴に出る ID は見ない・要求書の ID は I1・I3 とも許す を含む）を足したことの人の承認（1.4 の末尾）
- [x] `make test`（refcheck〔検査F・I を含む〕と全 unittest）が緑。検査I の warning が出たら、消えた見出しが意図した削除かを確かめる
- [x] 4.3 の実データ・fixture での検証
- [x] スキルの同期（3.3 の agent・テンプレート・reviewer）
- [x] `setup.sh` 再実行による `~/.claude/` への反映
- [x] CLAUDE.md の記述と整合（「ファイルの置き場所」等は変えない）
- [x] 特定ドメインへの偏りがないか（ID の書式の規則で、ドメインに依存しない）

---

## 6. レビュー

AIレビュー結果: [plans/review/PLAN-20261223-sp-id-full-form-required-review.md](review/PLAN-20261223-sp-id-full-form-required-review.md)（R1: 重大 1・軽微 9・提案 3 → 対応。R2: 重大 1・軽微 6〔#6・#7 の残りを含む〕→ 対応。R3: 重大 1〔#14 の続き〕・軽微 1 → 対応。R4（ボーナス）: 軽微 1・提案 1 → 対応。R5: 重大 1・軽微 1・提案 2 → 対応。R6: 提案 2 → 対応。R7: 軽微 1 → 対応。R8: 指摘なし。その後、実データの確認で 1.1 を直し、D4 を足した。R9: 提案 2 → 対応。以後の経過と最新の判定はレビューファイルを見る）

---

## 7. 承認

| 項目 | 内容 |
|---|---|
| 承認者 | ユーザー |
| 承認日 | 2026-12-24 |
| 備考 | 実装時に決めた・分かったこと: (1) 同じ ID の報告は 1 件にまとめ、全ての行番号を書く。(2) verifier・test-runner・coder の規定には「artifact_lint で error になる」を書かない（出力がレビューの lint を通らないため）。(3) `xddp-06-design/SKILL.md` の `SCALE_WARNING` にも `UR-035` があるが、画面に出すだけで成果物に書かないので変えない。(4) `test-fixtures/` に短縮形は無い（132 ファイル）。I3 は CR-2026-900（SP を表に書く古い書式）と CR-2026-950（CHD L174 の番号が途中までの ID）で出る。誤検出ではなく、短縮形でもないので fixture は直していない。(5) refcheck は errors 0・warnings 2（検査B。実装前と同じ）で、検査I の warning は無い |
