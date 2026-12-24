# PLAN-20261223-crs-parser-unification

作成日: 2026-12-23（2026-12-24 に草案からプランに改めた）  
ステータス: 草案 / 承認待ち / 承認済み / **実装完了**（1.5 の D1〜D5 は 2026-12-24 に人がすべて (a) に決定。2026-12-24 に人が承認・同日実装。`make smoke-full` は未実施）

---

## 1. 背景・目的

CRS の2章（今の見出しは「## 2. USDM 要求仕様」。以下「## 2.」と書く）を読む処理が3つあり、書き方が少し崩れた CRS では結果が食い違う。読む処理を `crs_model.py` の1つにまとめ、
どのスキルも同じ UR・SR・SP を見るようにする。
合わせて、2章の見出しを「## 2. 要求と仕様（USDM）」に変える。XDDP では要求（UR・SR）と仕様（SP）は別のもので、「要求仕様」とまとめるのは正しくないため（D5）。

- 出どころ: PLAN-20261219-crs-delete-items-and-coverage-reader の §7 備考、PLAN-20261220-crs-deletion-downstream-propagation の §7 備考（どちらも「範囲外: CRS のパーサの統一」）
- 事実確認の範囲: 下の行番号と測定は 2026-12-24 に実測した。パスは、断りが無ければ `ClaudeCode/.claude/skills/` から

### 1.1 今の状態

| 読む処理 | 場所 | 使う側 |
|---|---|---|
| `_parse_crs` | `xddp-common/scripts/artifact_lint.py` L348 | CRS 構造チェック `_lint_crs`（L481）。`crs_sp_ids`（L785）・`crs_ids`（L797）を通して、SPO 検査 F1（L969）・ID の検査 I3（L1218）・`xddp-05-arch/scripts/arch_sp_funcmap.py` L33・`xddp-06-design/scripts/chd_sp_coverage.py` L66・`xddp-common/scripts/crs_dropped_refs.py` L875・リポジトリ直下の `tools/harness/smoke_full.py` L1217・L1219 |
| `parse_crs_md` | `xddp-common/scripts/crs_model.py` L140 | `xddp-md2excel/scripts/crs_md2excel.py` L490、`xddp-crs-view/scripts/crs_view.py` L439、`xddp-common/scripts/crs_open_items.py` L108、`xddp-common/scripts/crs_added_refs.py` L135（`crs_rewritten_refs.py` の `tm-sync` も L662 から使う） |
| `sp_bodies` | `xddp-common/scripts/crs_rewritten_refs.py` L135 | 書き換えの検出（SP の本文の切り出し）。SP の行の正規表現だけ `artifact_lint` から import する（L91） |

`xddp-common/scripts/crs_ur_scope.py` も CRS を読むが、渡された UR-ID の範囲を文字のまま抜き出すだけで、ID を列挙しない。読み方は本プランでは変えず、出力する2章の見出しの文字だけを変える（3.8）。

### 1.2 測定1: 実際の CRS では差が無い

このリポジトリ（`test-fixtures/`・`tools/harness/.debug-runs/` を含む）と `~/xddp-eval` にある CRS 47 ファイル（内容の重複を除くと 11）で、
`_parse_crs` と `parse_crs_md` の UR・SR・SP の ID の一覧、カテゴリ、理由・Before・After・仕様を比べた。**差は 0 件**だった。

### 1.3 測定2: 書き方が崩れると食い違う

テンプレートどおりの小さな CRS を1か所ずつ崩して比べた。

| # | 崩し方 | `_parse_crs`（lint・工程5・6・削除の派生） | `parse_crs_md`（Excel・ビューア・未決の確認・追加の派生） |
|---|---|---|---|
| 1 | SR の見出しにタイトルが無い（2つ目以降の SR） | SR として読む | SR が消え、その下の SP が**前の SR にぶら下がる** |
| 2 | UR の見出しにタイトルが無い、`####` の後の空白が2つ | UR として読む | ID の無い UR になる（空白2つのときは SR も消える） |
| 3 | SP・SR が最初の UR より前にある | 読む（lint は何も言わない） | **黙って捨てる**。Excel に出ない |
| 4 | 「## 2.」の外に `- **{SP-ID}**:` や UR の見出しがある | CRS の SP・UR に数える | 数えない |
| 5 | 仕様グループの太字行や SR でない H6 の後に、SP の無いまま `- **After：**`・`- **理由：**` がある | 無視する | 前の SP・SR の値を**上書きする** |
| 6 | `- **Before ：**`（コロンの前に空白） | 読む | 読まない（空になる） |
| 7 | UR がカテゴリに属さない | L8（カテゴリが1件も無いときだけ） | `ValueError`。`crs_added_refs.py` は受けないので Traceback で落ちる（L737 の `main` が受けるのは `InputError` だけ） |
| 8 | CR プレフィクスの無い SP の項目の下に `- **After：**` がある | 前の SP の値を上書きする | 同じ（`sp_bodies` だけは前の SP をここで終える。L153） |

- #1〜#3 では、削除の派生（`crs_dropped_refs.py`）と追加の派生（`crs_added_refs.py`）が、同じ CRS から違う一覧を作る。
- #4 の `crs_dropped_refs.py` は、docstring に「今の CRS の『## 2.』に無いもの」と書いている（L5）が、実際には全文を読む。

### 1.4 試作で確かめたこと

スクラッチ領域の写しに 3 章の約束を実装して確かめた（リポジトリのスクリプトは変えていない。試作は残さない）。

- `xddp-common`・工程5・工程6・`xddp-md2excel`・`xddp-crs-view` の unittest と、`tools/harness/tests` の `test_smoke*`・`test_ref*` が、テストを直さずに通った。
- 1.2 の 47 ファイルで、今の実装と試作の次の出力がすべて一致した: ID の一覧、`_lint_crs` の結果、`parse_crs_md` の UR・SR・SP の全項目と付記の表、
  `crs_open_items.py` の結果、SP の本文の sha（`crs_rewritten_refs.py` の記録と照らす値）。
- 最初の試作は CR プレフィクスの無い ID も「## 2.」の中だけで探し、既存テスト2件（`test_crs_ids_cr_missing`・`test_cr_missing`）が落ちた。
  I1 の検査も CRS では L13 の位置を飛ばす（`artifact_lint.py` の `_is_l13_position`、L1232）ので、「## 2.」の外の欠落がどの検査にも出なくなる。
  そのため、CR プレフィクスの無い ID は今と同じく全文から探す（3.1 の約束 2）。

- 試作は D4・D5 を決める前のもので、UR の ID の無い `####` 見出しを今と同じく許し、2章を見出しの文字でも探していた。D4・D5 の動きは試作では確かめていない（D4 は 4.2 #10、D5 は 4.2 #12・#12b、両方を 4.3 の手順 4 で確かめる）。

### 1.5 人の決定（2026-12-24）

| # | 論点 | 案 | 推奨 |
|---|---|---|---|
| D1 | どこにまとめるか | (a) `crs_model.py`／(b) `artifact_lint.py`／(c) 2つを残し、同じ結果になることだけをテストで守る | **(a)**（2026-12-24 に人が決定）。親子関係・タイトル・ステータスを持つのは `crs_model.py` だけで、lint に要る項目を足すほうが小さい。(c) は書き方の規則を変えるたびに2か所を直す手間が残る |
| D2 | 親の無い SP・SR（1.3 の #3）の扱い | (a) lint に L15（error）を足して知らせ、`parse_crs_md` は例外で止める（カテゴリの無い UR と同じ扱い）／(b) 今と同じく `parse_crs_md` は黙って捨て、lint も言わない | **(a)**（2026-12-24 に人が決定。直し方の決まり 1.6 を足すことも合わせて決定）。(b) では Excel・未決の確認・追加の派生から SP が抜けたことに誰も気づかない。(a) では、直すまで Excel・ビューアを作れず、**工程7 も始められない**（1.6。この影響は AI レビューで見つかり、2026-12-24 に人が「残っていたら工程7 を止める。更新後の自動修正は範囲外のまま」に決定） |
| D3 | `sp_bodies` もまとめるか | (a) 共通の読み取りが SP の行の範囲（始まり・終わり）を返し、`sp_bodies` はその範囲から備考等を除くだけにする／(b) 別のまま残す | **(a)**（2026-12-24 に人が決定）。SP の終わりの決め方が1つになり、1.3 の #8 のずれも無くなる。1.4 のとおり、手元の CRS では sha は変わらない |
| D4 | UR の ID の無い `####` 見出しの下に SR・SP を書く形（親 UR なしのスコープ宣言）の扱い | (a) 例外をやめ、L15 と `ValueError` の対象にする。対象外の宣言も UR（例「今回の CR の対象外にしたい」）を立て、その下に SR を書く／(b) 今と同じく例外として許す | **(a)**（2026-12-24 に人が決定）。UR の ID と理由が残り、UR の ID の書き忘れにも気づける。(b) では、書き忘れと例外を見分けられない |
| D5 | CRS の2章の見出し「## 2. USDM 要求仕様」 | (a) 本プランで「## 2. 要求と仕様（USDM）」に変える／(b) 別のプランで変える | **(a)**（2026-12-24 に人が決定）。文書名の「変更要求仕様書」は変えない |

### 1.6 親の無い要素（L15）の直し方（D2 と合わせて人が決定）

SP の ID は親の番号を含む（`{CR}-SP-001-002.010` の親は `{CR}-SR-001-002`、その親は `{CR}-UR-001`）。番号から親を求めて、次のとおり直す。

| 状況 | 直し方 |
|---|---|
| 番号に合う親が CRS にある | その親の下へ**移す**。ID は変えない |
| SP の番号に合う SR は無いが UR はあり、その UR が SR を持たない（1階層パターン） | UR の直下へ**移す**。ID は変えない |
| UR はあり、他の SR を持つが、SP の番号に合う SR だけが無い | その番号の SR だけを**追加し**、SP をその下へ移す。UR は足さない。SR の書き方は次の行と同じ |
| 番号に合う UR も無い | その番号の UR と、番号に合う SR が無ければその SR も**追加する**。AI が書いた親は `🔍 要検討` にし、「懸念・検討事項」に親が無かったので補ったことを書いて、人が内容を確かめる。「3.1 要求〜仕様 対応表」は、子の行が既にあればその行の親の欄を直し、無ければ行を足す |
| 番号と違う親に入れたい | 人が決める。移した先の番号で新しい ID を振り、元の ID は削除として扱う |
| 番号から親を求められない | 人が親を決める |
| UR の見出しの ID に CR プレフィクスが無い（`#### UR-001 …`。lint では L13） | 番号は変えずに CR プレフィクスを**足す**（`{CR}-UR-001`）。下の SR・SP も欠いていれば同じく足す。この行を、下の3行より先に当てはめる |
| UR の ID の無い `####` 見出しの下に SR・SP がある。その番号から求めた UR の番号がすべて同じで、その UR が CRS に無い | その見出しを、その番号の UR に**する**（例: 下が `{CR}-SR-009-001` なら `{CR}-UR-009`）。下の SR・SP の ID は変えない。タイトルは「〜したい」の形にし、理由を書く。対象外の宣言も同じ（例「{対象} を今回の CR の対象外にしたい」）。ステータスと対応表の行は「番号に合う UR も無い」の行と同じ |
| UR の ID の無い `####` 見出しの下に何も無い | 要る UR なら、次の空き番号の ID を付ける。要らなければ見出しを消す。どちらかは人が決める |
| UR の ID の無い `####` 見出しで、上の2行に当たらない（番号に合う UR が既にある、番号がそろっていない等） | 人が親を決める |
| UR がカテゴリに属さない | 機能要求か非機能要求の見出しの下へ移す。ID は変えない |

どの場面で直せるか（2026-12-24 に各スキルの手順を読んで確かめた）:

| 場面 | L15 が出た後 |
|---|---|
| 工程3 | レビュアーが 🔴 として挙げ、spec-writer（MODE=fix）が直して再レビューする。`REVIEW_MAX_ROUNDS.CRS` のラウンドで残れば人のレビューに回る |
| 工程2 で CRS まで作る CR プロファイル（`quick` 等） | 今ある error と同じく、レビューの前に止まってエラーを示す（`xddp-02-analysis/SKILL.md`）。自動では直さない |
| 工程4b・5・6・`/xddp-feedback` で CRS を更新した後 | 自動では直さない。Excel の再生成は失敗し、足した SP の派生は ⚠️ を残して飛ばす。その工程は進む。消えた ID と書き換えた SP の照合は行う |
| 未決の確認（「## Check Open Items」）をする工程3・5・6 と `/xddp-status` | `ON_ERROR: continue` なので、「未決の項目を確認できませんでした」の ⚠️ を出して続く |
| 工程7 の開始時（`xddp-07-code/SKILL.md`「## Step -2: Open Items Gate」） | `ON_ERROR: stop` なので、理由と直し方を示して**止まる**（今は、その項目が未決の確認から抜けたまま始まる）。直してから `/xddp-07-code` を再実行する |

L15 が自動で直るのは工程3 のレビューの中だけである。3.6 の決まりで spec-writer はどのモードでも親の無い要素を作らないようにするが、AI が決まりを外したときと人が CRS を直接編集したときは残りうる。
工程3 のレビューの外で残ったときは、人が CRS を直接編集するか、`/xddp-review {CR} req` → `/xddp-revise {CR} req` で直し、`/xddp-md2excel {CR}` で Excel を作り直す。
`/xddp-review` を先に行うのは、`/xddp-revise` がレビューファイルの `⬜ 未対応` の指摘を対象にし、1件も無ければ止まるため。`/xddp-revise {CR} req` は「## Propagate CRS Changes」も行うので、飛ばしていた足した SP の派生もここで行われる。

---

## 2. 変更対象ファイル

| ファイル | 変更種別 | 概要 |
|---|---|---|
| `xddp-common/scripts/crs_model.py` | 修正 | 「## 2.」の読み取り `read_usdm` と、ID の一覧 `crs_ids`・`crs_sp_ids` を置く。`parse_crs_md` は `read_usdm` の結果から作る（3.1） |
| `xddp-common/scripts/artifact_lint.py` | 修正 | `_parse_crs`・`crs_ids`・`crs_sp_ids` を消し、CRS の構造を読む正規表現を `crs_model` に移して、`crs_model` を使う。L15 を足す（3.2） |
| `xddp-common/scripts/crs_rewritten_refs.py` | 修正 | `sp_bodies` を `read_usdm` の行の範囲から作る（3.3） |
| `xddp-common/scripts/crs_added_refs.py` | 修正 | `parse_crs_md` の `ValueError` を `InputError` にする（3.4） |
| `xddp-common/scripts/crs_dropped_refs.py`、`xddp-05-arch/scripts/arch_sp_funcmap.py`、`xddp-06-design/scripts/chd_sp_coverage.py` | 修正 | `crs_ids`・`crs_sp_ids` を `crs_model` から使う。docstring の参照先も直す（3.7） |
| `xddp-common/scripts/crs_open_items.py` | 修正 | `ur_id` が空の UR を飛ばす分岐と、docstring のその説明（L19）を消す（D4 で起こらなくなるため。3.7） |
| `tools/harness/smoke_full.py`（リポジトリ直下） | 修正 | `_parse_crs` の直接の参照（L1219）を `crs_model.crs_sp_ids` にする。L1217 と docstring も直す（3.7） |
| `xddp-common/scripts/tests/` の `test_crs_model.py`・`test_artifact_lint.py`・`test_crs_added_refs.py`・`test_crs_rewritten_refs.py`・`test_crs_dropped_refs.py`・`test_crs_open_items.py`、`xddp-md2excel`・`xddp-crs-view` の `scripts/tests/`、`tools/harness/tests/test_smoke_full.py` | 修正 | 4.2 のテスト。`crs_ids`・`crs_sp_ids` のテストは `test_crs_model.py` に移す |
| `xddp-md2excel/scripts/crs_md2excel.py`、`xddp-crs-view/scripts/crs_view.py` | 修正 | `parse_crs_md` の `ValueError` を Traceback ではなくメッセージで示し、終了コード 1 で終わる（3.5） |
| `xddp-common/procedures/regenerate-crs-excel.md` | 修正 | 失敗したとき、Excel が前の版のままであることを伝える。Python の設定を勧めるのは openpyxl が無いときだけにする（3.5） |
| `xddp-03-req/templates/03_change-req-spec-template.md`、`ClaudeCode/.claude/agents/xddp-spec-writer-agent.md`、`xddp-revise/SKILL.md` | 修正 | 親の無い要素の直し方（1.6）を足す（3.6） |
| `xddp-common/reviewer-checklists/CRS.md` | 修正 | 対象外の宣言に UR が立っていることを指摘しないと書く（3.6） |
| `ClaudeCode/.claude/agents/xddp-reviewer.md` | 修正 | L126 の `L1〜L14` を `L1〜L15` にする（3.7） |
| `README.md` | 修正 | 「決定的処理スクリプト」の表の `crs_model.py`（L266。役割と呼び出し元）・`artifact_lint.py`（L242）・`arch_sp_funcmap.py`（L251）・`chd_sp_coverage.py`（L252）・`crs_dropped_refs.py`（L271）（3.7） |
| `xddp-03-req/templates/03_change-req-spec-template.md`、`ClaudeCode/.claude/agents/xddp-architect-agent.md`、`xddp-common/scripts/crs_ur_scope.py`、`crs_model.py`・`artifact_lint.py`・`crs_md2excel.py` のコメント、CRS の例を持つ全テスト（`test_crs_ur_scope.py`・`test_arch_sp_funcmap.py`・`test_chd_sp_coverage.py` を含む） | 修正 | 2章の見出しを「## 2. 要求と仕様（USDM）」に変える（3.8） |
| `docs/adr/ADR-0054-crs-single-reader.md`、`docs/adr/README.md` | 追加・修正 | D1〜D5 と 1.6 の決定と理由（3.7） |

`parse_crs_md` の返り値の形は変わらないので、Excel・ビューアの組み立ては変えない。`crs_open_items.py` は `ValueError` を既に受けているので、終了コードの扱いは直さない。

---

## 3. 変更内容

### 3.1. `crs_model.py` — 読み取りを1つにする

**変更前:** `parse_crs_md(md_path)` だけがあり、「## 2.」の行の読み取りとカテゴリの検査（`_register_ur`、L122）が一体になっている。

**変更後:** 公開する関数は4つ。

| 関数 | 約束 |
|---|---|
| `read_usdm(lines)` | 「## 2.」を読み、カテゴリ・UR・SR・SP・要求グループ・仕様グループ、出現順の全 ID、CR プレフィクスの無い ID、親の無い要素を `UsdmDoc` で返す（形は下の表）。**例外を投げない**（lint が崩れた CRS も読むため） |
| `crs_ids(lines)`・`crs_sp_ids(lines)` | 今の `artifact_lint` の同名の関数と同じ形で返す（出現順・重複なし） |
| `parse_crs_md(md_path)` | 返り値の形は今と同じ。カテゴリの無い UR、UR の ID の無い H4、親の無い SR・SP があれば `ValueError`。メッセージは下の形で、親の無い要素を全て挙げる |

**`UsdmDoc`（dataclass）の形**（`parse_crs_md`・`_lint_crs`・`sp_bodies` の3か所が使う）:

| 項目 | 内容 |
|---|---|
| `categories` | `list[CategoryItem]`。名前は `＜＞` を除く（今の `crs_model` と同じ）。属する UR をネストする |
| `urs`・`srs`・`sps` | `URItem`・`SRItem`・`SPItem` を出現順に平らに並べたもの。重複した ID も親の無い要素も含む。`urs` には ID の無い H4 も `ur_id=""` で入る（lint が読むため。`parse_crs_md` は止まるので、返り値には現れない。`crs_ids` には入れない） |
| `req_groups` | 出現順の `{heading, name, axis, sr_count}`。`heading` は見出しの文字のまま（L9 の判定に使う）。`name` は `＜＞` を除いた名前で、`＜＞` の無い見出しでは空文字列（今と同じく Excel に出さない）。`axis` は分割軸の行が無ければ `None` |
| `spec_groups` | 出現順の `{heading, name, sp_count}`。`heading` は `＜＞` 込み、`name` は `＜＞` を除く |
| `all_ids` | 出現順の UR・SR・SP の ID（重複を含む。L7 の判定に使う） |
| `cr_missing` | CR プレフィクスの無い ID（約束 2） |
| `orphans` | 親の無い要素。`{kind: "ur"/"sr"/"sp", reason: "no_ur"/"no_category"/"no_id", id, heading, line}`。`no_id` は UR の ID の無い H4。`id` が空なら `heading` を示す |

- `URItem`・`SRItem`・`SPItem` に、行の範囲 `start`・`end` を既定値つきで足す。渡された `lines` の添字（0 始まり）で、`end` は範囲に含まない。人に示す行番号だけ 1 始まりにする。
- `SRItem` に、属する `req_groups` の添字 `group_idx`（無ければ `None`）を足す（L3 の判定に使う）。

**読み方の約束**（右端は 1.3 の番号）:

| # | 約束 | 1.3 |
|---|---|---|
| 1 | 読む範囲は、最初の `## 2.` の見出しから次の `## ` まで。章は番号だけで探し、見出しの文字は見ない。`## 2.` が無ければ全文 | #4・D5 |
| 2 | CR プレフィクスの無い ID（L13 の材料）だけは、範囲の外も含めて全文から探す | — |
| 3 | UR・SR の見出しは、タイトルが無くても、`#` の後の空白が2つ以上でも読む。タイトルは空文字列になる | #1・#2 |
| 4 | SP・UR・SR の項目（`- **X：**`）は、次の SP の行（CR プレフィクスの無いものを含む）・見出し・仕様グループの太字行・水平線（`---`）の手前までをその要素のものとする。その後の項目は、どの要素にも入れない | #5・#8 |
| 5 | 項目名の前後の空白は除いて読む | #6 |
| 6 | SP は自分の行の範囲（約束 4 の始まりと終わり）を持つ | #8 |
| 7 | どの UR にも属さない SR・SP、どのカテゴリにも属さない UR は、ID の一覧に入れたうえで「親の無い要素」に載せる。載せるのはいちばん上の要素だけで、親の無い SR・UR の下の SR・SP は載せない（上の要素を直せば一緒に直るため） | #3・#7 |
| 8 | UR の ID の無い H4 は、「親の無い要素」に `no_id` として載せる（下に SR・SP が無くても載せる。カテゴリにも属さないときも `no_id` の1件だけにする）。その下の SR・SP はその H4 に属するとみなし、個別には載せない（約束 7 と同じ考え方）。CR プレフィクスの無い UR 見出し（`#### UR-001 …`）も `no_id` とする | D4 |

**親の無い要素のメッセージ:** 1件ぶんの文は `crs_model.py` の1つの関数で作り、lint の L15 と `parse_crs_md` の `ValueError` の両方で使う。1件ぶんの文は1行で、次を書く。

- 要素の ID（ID の無い H4 は見出しの文字）、行番号、何に属していないか（SP は UR・SR、SR は UR、UR はカテゴリ。ID の無い H4 は「UR の ID がありません」）
- 番号から求めた親の ID と、それが CRS にあるか。番号から求められなければ、そう書く
- 1.6 の表のどれに当たるか（移す・追加する・人が決める）

`ValueError` は、見出しの1行、1件1行の一覧、最後に人の手順の1行、の順に書く。人の手順は要素ごとに繰り返さない。L15 の message は1件ぶんの文だけにする。

```
CRS に親の無い要素が {件数} 件あります: {md_path}
- {CR}-SP-001-002.010（{N} 行目）が UR・SR に属していません。番号に合う親 {CR}-SR-001-002 は CRS にあります。その下へ移してください（ID は変えない）。
- {CR}-SP-002-001.010（{N} 行目）が UR・SR に属していません。番号に合う親 {CR}-SR-002-001 は CRS にありませんが、{CR}-UR-002 は SR を持たないので、その直下へ移してください（ID は変えない）。
- {CR}-SP-001-003.010（{N} 行目）が UR・SR に属していません。{CR}-UR-001 は CRS にありますが、番号に合う親 {CR}-SR-001-003 がありません。{CR}-UR-001 の下に {CR}-SR-001-003 だけを追加し、その下へ移してください。
- {CR}-SP-003-001.010（{N} 行目）が UR・SR に属していません。番号に合う親 {CR}-SR-003-001 も {CR}-UR-003 も CRS にありません。両方を追加し、その下へ移してください。
- {CR}-UR-004（{N} 行目）がカテゴリに属していません。＜機能要求＞ か ＜非機能要求＞ の見出しの下へ移してください（ID は変えない）。
- 「{見出しの文字}」（{N} 行目）に UR の ID がありません。下の SR・SP の番号に合う {CR}-UR-009 は CRS にありません。この見出しを {CR}-UR-009 にして、「〜したい」の形のタイトルと理由を書いてください（対象外の宣言も UR として書く。SR・SP の ID は変えない）。
- 「UR-001 {タイトル}」（{N} 行目）の UR の ID に CR プレフィクスがありません。番号は変えずに {CR}-UR-001 にしてください。
直し方: CRS を直接編集するか、/xddp-review {CR} req → /xddp-revise {CR} req を実行してください。その後 /xddp-md2excel {CR} で Excel を作り直してください。
```

SR でない H6 の後の SP の置き場所（直前の SR の下）、項目の値を1行目だけ読むこと、
コードブロックの中も読むことは、今と同じにする。

**理由:** 約束 1・4・5 と 3 の ID の読み方は、2つの実装のうち書き方の規則（`xddp-03-req/templates/03_change-req-spec-template.md`「記述ルール」）に合うほう、
または情報を失わないほうに合わせた。約束 1 の「全文」は、節の見出しが無い断片を lint・smoke が読めている今の動き（`test_smoke_full.py` L1606）を保つため。

### 3.2. `artifact_lint.py`

**変更前:** `_lint_crs` は自前の `_parse_crs` の結果を見る。親の無い要素の検査は無い。

**変更後:**

- `_parse_crs`・`crs_ids`・`crs_sp_ids` を消す。CRS の構造を読む正規表現（`CRS_CATEGORY_RE`〜`CRS_FIELD_RE`）は `crs_model.py` に移す。`_is_l13_position`（L1232）が使う `CRS_H4_RE`・`CRS_H6_RE`・`CRS_UR_NO_CR_RE`・`CRS_SR_NO_CR_RE`・`CRS_SP_ITEM_NO_CR_RE` は `crs_model` のものを使う。L9 の `CRS_GROUP_NAME_RE`・L12 の `CRS_H7_MARKER_RE`・L11 の `CRS_SPLIT_AXES` は lint だけが使うので残す。
- `_lint_crs` は `read_usdm` の結果を見る。L1〜L14 の判定の規則とメッセージは変えない。L2（UR の理由）は、今と同じく ID のある UR だけを見る（`urs` には ID の無い H4 も入るため、`ur_id` が空のものを除く）。
- **L15（error）を足す:** 親の無い要素（約束 7・8）を1件ずつ、3.1 の1件ぶんの文で挙げる。カテゴリが1件も無いときは L8 が出るので、`no_category` の L15 は出さない。CR プレフィクスの無い UR 見出しは L13 が出るので、その `no_id` の L15 は出さない（`parse_crs_md` はどちらも止まる）。
- docstring の検査一覧（L1〜L14）に L15 を足す。

**理由:** `parse_crs_md` が止まる条件を lint が先に知らせれば、CRS のレビューで直せる。L8 はカテゴリが0件のときだけなので、最初のカテゴリより前の UR は今は lint に出ない。

### 3.3. `crs_rewritten_refs.py`

**変更前:** `sp_bodies` が、`artifact_lint` から import した SP の行の正規表現と、自前の終わりの判定（次の SP・見出し・仕様グループ・水平線）で SP の本文を切り出す。

**変更後:** `sp_bodies(crs_lines, sp_ids)` の引数と返り値の形は変えない。SP の終わりの判定を消し、`read_usdm` の行の範囲から、備考・懸念・検討事項・ステータスの項目（続きの行を含む）を除いて本文を作る。
同じ ID が2回あるときに本文をつなぐ動きも残す。

**理由:** 記録（`records.json`）の sha は本文から作るので、正しく書かれた CRS で sha が変わらないことが条件になる（4.3 で確かめる）。

### 3.4. `crs_added_refs.py`

**変更前:** `Crs`（L135）は `parse_crs_md` の `ValueError` を受けないので、Traceback で落ちる。

**変更後:** `Crs`（L135）で `parse_crs_md` の `ValueError` を受け、`InputError` にして投げ直す。終了コードは今と同じ 1 のまま、Traceback の代わりに 3.1 のメッセージ（複数行）が stderr に出る。
「## Propagate CRS Changes」の手順 A1 は、この stderr をそのまま `PROPAGATION_NOTE` に入れて人に示す（手順は変えない）。
`crs_rewritten_refs.py` の `tm-sync` も同じ `Crs` を使うので、同じ扱いになる。

### 3.5. Excel・ビューアの失敗の示し方

**変更前:** `crs_md2excel.py`・`crs_view.py` は `ValueError` を受けず、Traceback で落ちる。`regenerate-crs-excel.md` の手順 4 は、エラーを示すことだけを書く。

**変更後:**

- `crs_md2excel.py`・`crs_view.py`: `parse_crs_md` の `ValueError` を受け、メッセージを stderr に出して終了コード 1 で終わる。出力ファイルは書かない（前の版があれば残る）。
- `regenerate-crs-excel.md` の手順 4 に足す文:
  ```
  スクリプトが失敗したら、エラーに続けて「⚠️ Excel を作り直せませんでした。{EXCEL_PATH} は前の版のままです（まだ無ければ作られていません）」と人に伝える。工程は止めない。手順 5 は行わない。
  ```
- 同じ手順 4 の、`MD2EXCEL_PYTHON_BIN` の設定を勧める条件を直す（親の無い要素で止まったときに、関係の無い Python の設定を勧めないため）。
  - 変更前: `if MD2EXCEL_PYTHON_BIN is unset, additionally suggest configuring it …`（どのエラーでも勧める）
  - 変更後: エラーが `ModuleNotFoundError: No module named 'openpyxl'` で、かつ `MD2EXCEL_PYTHON_BIN` が未設定のときだけ勧める

**理由:** 今も失敗すればエラーは示すが、Excel が古いまま残ることは伝えない。

### 3.6. 親の無い要素の直し方（テンプレート・spec-writer・`/xddp-revise`・CRS のレビューのチェックリスト）

置き方は「削除」の決まり（テンプレートの記述ルールを正とし、spec-writer に手順を書き、`/xddp-revise` はテンプレートを参照する）にそろえる。

**`03_change-req-spec-template.md`「記述ルール」** — 「**削除**」（L33）の後に1項目を足す:
```
> - **親の無い UR・SR・SP**（artifact_lint の L15）：ID の番号に合う親が CRS にあれば、ID を変えずにその下へ移す（SR を持たない UR なら、SP を UR の直下へ移す）。無ければ、その番号の UR・SR のうち足りないものだけを追加してその下へ移す（AI が追加した親は `🔍 要検討` にし、人が確かめる）。番号と違う親に入れるかは人が決め、入れるときは移した先の番号で新しい ID を振り、元の ID は「削除」に従う。ID の番号から親を求められないときも、親は人が決める。カテゴリに属さない UR は、ID を変えずに `### ＜機能要求＞` か `### ＜非機能要求＞` の下へ移す。`####` 見出しには必ず UR の ID を付ける。「今回の CR の対象外にする」という宣言を SR で書くときも、UR（例「{対象} を今回の CR の対象外にしたい」）を立ててその下に書く。UR の ID に CR プレフィクスだけが無いときは、番号を変えずに足す。UR の ID の無い見出しは、下の SR・SP の番号がすべて同じ UR を指し、その UR が CRS に無ければ、その番号の UR にする（SR・SP の ID は変えない）。それ以外は人が決める
```

**`xddp-spec-writer-agent.md`** — 「### Deleting UR/SR/SP (all modes)」の後に節を足す:
```
### Items without a Parent (all modes)
- Never leave an SR or SP outside a UR, or a UR outside a category heading (artifact_lint L15; the Excel cannot be generated and process step 7 stops). Every `####` heading must carry a UR ID. This also applies to an out-of-scope declaration written as an SR: create a UR for it (e.g. 「{対象} を今回の CR の対象外にしたい」, with its 理由) and put the SR under it, even if ANA says not to count it as a UR.
- To fix one, derive the parent from the ID number (`…-SP-001-002.010` → `…-SR-001-002` → `…-UR-001`):
  - The parent exists in the CRS → move the item under it. Keep the ID.
  - The SR does not exist but the UR does, and that UR has no SR (1-level pattern) → move the SP directly under the UR. Keep the ID.
  - Otherwise → add only what is missing (the SR alone if the UR exists; the UR and, for an SP, its SR if neither exists) with that number and move the item under it; infer its content from its children, the requirements and ANA (if provided), set its ステータス to `🔍 要検討`, and write in 懸念・検討事項 that the parent was missing and was filled in. In「3.1 要求〜仕様 対応表」, fix the parent columns of the children's existing rows; add a row only when there is none.
  - The parent cannot be derived from the ID → leave the item as it is and report it; a human decides the parent.
  - A UR heading whose ID lacks the CR prefix (`#### UR-001 …`, artifact_lint L13) → add the prefix and keep the number; do the same for SRs/SPs under it that lack it.
  - Any other `####` heading without a UR ID → if the numbers of the SRs/SPs under it all point to one UR and that UR is not in the CRS, turn the heading into that UR (keep the SR/SP IDs; write the title in the 「〜したい」 form and a 理由; set ステータス to `🔍 要検討`; update「3.1 要求〜仕様 対応表」the same way as above). Otherwise leave it and report it; a human decides.
  - A UR outside a category → move it under `### ＜機能要求＞` or `### ＜非機能要求＞`. Keep the ID.
- Do not move an item to a parent that does not match its number on your own; a human decides that. When a human has decided it, give the item a new ID under the new parent and delete the old ID following "### Deleting UR/SR/SP (all modes)".
```
MODE=fix の手順 3（L196「Do not add new UR/SR/SP unless a finding explicitly requires it.」）に、次の文を足す:
```
An L15 finding allows adding the missing parent as described in "### Items without a Parent (all modes)".
```

**`xddp-revise/SKILL.md`「## 3. Apply revisions」** — 削除の項目（L99）の後に足す:
```
- `DOC_TYPE` が `req` で、L15（親の無い UR・SR・SP）の指摘は、同じテンプレートの記述ルール「親の無い UR・SR・SP」に従って直す。番号と違う親に入れるか、番号から親を求められないときの親、UR の ID の無い見出しをどの UR にするか決まらないときは、人に尋ねる。
```

**`xddp-common/reviewer-checklists/CRS.md`** — チェック項目の最後に、次の番号で1項目を足す:
```
Out-of-scope declarations: when one is written in「## 2. 要求と仕様（USDM）」, it must have a UR with the SR under it. Do not raise a finding that such a UR is missing from ANA's UR list, and do not ask to drop the UR because ANA says not to count it as a UR.
```

**理由:** `test-fixtures/` の CRS-CR-2026-950（L260 の注記）では、レビューの指摘で UR-009 が外され、UR の ID の無い見出しになった。レビュアーにも伝えないと、同じ指摘が L15 とぶつかって直しが往復する。
今の spec-writer は、指摘が明示的に求めない限り UR・SR・SP を足さないので、親が抜けた L15 を直せない。親の内容は AI の推測なので `確定` にせず、人が確かめられる形で残す。

### 3.7. 参照先の置き換えと文書

| ファイル | 変更前 | 変更後 |
|---|---|---|
| `crs_dropped_refs.py`（L875） | `artifact_lint.crs_ids(lines)` | `crs_model.crs_ids(lines)` |
| `arch_sp_funcmap.py`（L33） | `artifact_lint.crs_sp_ids(…)` | `crs_model.crs_sp_ids(…)`。`funcmap_sp_ids` は `artifact_lint` のまま |
| `chd_sp_coverage.py`（L66） | `artifact_lint.crs_sp_ids(…)` | `crs_model.crs_sp_ids(…)` |
| `smoke_full.py`（L1217） | `set(artifact_lint.crs_sp_ids(crs_lines))` | `set(crs_model.crs_sp_ids(crs_lines))` |
| `smoke_full.py`（L1219） | `{sp["id"] for sp in artifact_lint._parse_crs(crs_lines)["sps"] if full.fullmatch(sp["id"])}` | `{i for i in crs_model.crs_sp_ids(crs_lines) if full.fullmatch(i)}` |
| `crs_open_items.py`（`_iter_items`、L19） | `if ur.ur_id:` で空の UR を飛ばす。docstring に「`ur_id` が空の UR（…仮の UR）は数えない」 | 分岐を外し、docstring の1行を消す |
| 上の各ファイルの docstring・コメント | `artifact_lint.py` の `crs_ids`・`crs_sp_ids`、`_parse_crs` | `crs_model.py` の `crs_ids`・`crs_sp_ids` |
| `artifact_lint.py`（L21・L482）、`test_artifact_lint.py`（L414）、`xddp-reviewer.md`（L126） | `L1〜L14` | `L1〜L15` |

どのファイルも、`artifact_lint` の他の関数を使わなくなれば `import artifact_lint` を消す。

`README.md`「決定的処理スクリプト」の表:

| 行 | 変更前 | 変更後 |
|---|---|---|
| `crs_model.py` の役割 | CRS Markdown の共通パーサ（…を保持する） | 末尾に「。CRS の「## 2.」を読む唯一の実装。親の無い UR・SR・SP があれば `parse_crs_md` は止まる。`crs_ids`・`crs_sp_ids` は ID の一覧を返す」を足す |
| `crs_model.py` の呼び出し元 | `crs_md2excel.py`・`crs_view.py`（import） | `crs_md2excel.py`・`crs_view.py`・`crs_open_items.py`・`crs_added_refs.py`・`crs_rewritten_refs.py`・`crs_dropped_refs.py`・`artifact_lint.py`・`arch_sp_funcmap.py`・`chd_sp_coverage.py`・`tools/harness/smoke_full.py`（import） |
| `artifact_lint.py` の役割 | …取り消し線の残り（L14 warning） = L1〜L14 | …取り消し線の残り（L14 warning）・親の無い UR・SR・SP（L15 error） = L1〜L15 |
| `artifact_lint.py` の呼び出し元 | `crs_sp_ids`・`funcmap_sp_ids` は `arch_sp_funcmap.py` が、`crs_sp_ids` は `chd_sp_coverage.py` も import する。`crs_ids`（…）は `crs_dropped_refs.py` が import する | `funcmap_sp_ids` は `arch_sp_funcmap.py` が import する |
| `arch_sp_funcmap.py` | （`artifact_lint.py` の `crs_sp_ids`・`funcmap_sp_ids`） | （`crs_model.py` の `crs_sp_ids`・`artifact_lint.py` の `funcmap_sp_ids`） |
| `chd_sp_coverage.py` | （`artifact_lint.py` の `crs_sp_ids`） | （`crs_model.py` の `crs_sp_ids`） |
| `crs_dropped_refs.py` | CRS の ID は `artifact_lint.py` の `crs_ids` | CRS の ID は `crs_model.py` の `crs_ids` |

ADR-0054 には、D1〜D5（工程7 を止める決定を含む）、1.6 の直し方、3.1 の約束 1〜8 とその理由、選ばなかった案を書く。`docs/adr/README.md` の表に1行足す。

### 3.8. 2章の見出しの変更（D5）

| 場所 | 変更前 | 変更後 |
|---|---|---|
| `03_change-req-spec-template.md`（L23） | `## 2. USDM 要求仕様` | `## 2. 要求と仕様（USDM）` |
| `xddp-architect-agent.md`（L175） | `Read CRS Section 2 (USDM 要求仕様)` | `Read CRS Section 2 (要求と仕様（USDM）)` |
| `crs_ur_scope.py`（L106） | `## 2. USDM 要求仕様（UR抜粋: {ur_id}）` | `## 2. 要求と仕様（USDM・UR抜粋: {ur_id}）` |
| `crs_model.py`（L186） | 「要求仕様」を含む見出しか `## 2.` を2章とみなす | `## 2.` だけを2章とみなす（3.1 の約束 1） |
| `crs_model.py`（L9）・`artifact_lint.py`（L603）・`crs_md2excel.py`（L10）のコメント、テストの CRS の例 | `2. USDM 要求仕様` | `2. 要求と仕様（USDM）` |

- `test_crs_ur_scope.py`（L161）の `assertNotIn("## 2. USDM 要求仕様", out_text)` は、`assertNotIn("## 2.", out_text)` に変える。見出しの文字を置き換えるだけだと、抜粋の見出し（`## 2. 要求と仕様（USDM・UR抜粋: …）`）に一致しなくなり、抜粋が誤って出ても気づけないため。
- 直さないもの: `test-fixtures/` の CRS（シード・過去の実行の記録）とゴールデン。章は番号で探すので、前の見出しの CRS も読める。ゴールデンの見出しは記録用の `headings` にあるだけで、`compare_to_golden` が見る `required_headings` には無い。次に `--update-golden` を実行したときに新しい見出しになる。
- `docs/refs/usdm-canonical-schema-rules.md`（L380）は、見出しの体系を決めたときの「現行」と「改善案」の比較の記録なので直さない。
- 文書名の「変更要求仕様書」は変えない。

---

## 4. 影響範囲・検証

### 4.1 影響範囲

- 影響するスキル・コマンド: CRS の AI レビュー（`/xddp-03-req`・`/xddp-review` 等）、`/xddp-md2excel` と「## Regenerate CRS Excel」、`/xddp-crs-view`、「## Check Open Items」、工程4 の SPO 検査 F1、ID の検査 I3、工程5 Step A の SP-ID 照合、工程6 の SP カバレッジ、共通プロシージャ「## Propagate CRS Changes」、smoke-full
- 影響する工程: 工程3 以降
- 正しく書かれた CRS では、出力は変わらない（1.4）。崩れた CRS で変わるのは次のとおり

| 場面 | 今 | 変更後 |
|---|---|---|
| 親の無い SP・SR がある CRS の Excel・ビューア・未決の確認 | その SP・SR が抜けたまま作る | 止まって理由を示す。未決の確認は終了コード 2で、工程3・5・6 と `/xddp-status` は ⚠️ を出して続き、**工程7 は開始時に止まる**（1.6） |
| UR の ID の無い `####` 見出しがある CRS | Excel では ID の無い UR のまとまりとして出る。lint は何も言わない | L15（error）。Excel・ビューア・未決の確認・追加の派生は、1行目・次の行と同じく止まる |
| 同じ CRS の追加の派生・`tm-sync` | 抜けたまま進む | 止まって理由を示す（終了コード 1） |
| CRS の2章（`## 2. 要求と仕様（USDM）`）の外に、項目や見出しの形で書いた SP・UR・SR（例: 6章に `- **{SP-ID}**: …` と書いた。文や表の中で ID に触れるだけのものは当たらない） | 工程5・6 の照合と削除の派生が CRS の要素に数える | 数えない。その ID が CRS の2章にも変更履歴・要求書にも無ければ、I3 が error で知らせる。下流に書いた ID は `crs_dropped_refs.py` が「消えた ID」とみなし、CHD・TM・TSP の行の削除と、工程7 より後ならコードの戻しを人に提案する。人が誤って承認すると下流を失うので、その SP が要るなら、承認する前に CRS の2章の中へ移す |
| 2章（`## 2.`）が無い CRS の Excel・ビューア・未決の確認 | 「要求仕様」を含む見出しがあればその章を読み、無ければ UR・SR・SP を1件も読まない | 全文から読む（約束 1） |
| タイトルの無い UR・SR の Excel | ID が抜ける、SP が別の SR の下に出る | ID を出し、正しい親の下に出す |

- エラーから CRS を直すまでの経路は 1.6 のとおり。工程4b 以降で更新した CRS を自動で検査・修正する手順は足さない（7章の備考）
- 後方互換性: 考慮しない（CLAUDE.md「後方互換性ポリシー」）
- 他の草案との重なり: PLAN-20261223-crs-open-items-and-source-notes（§5 の表の5列目）と PLAN-20260808-port-from-variant（SP の欄の追加）も `crs_model.py` を直す。前者は表の読み取りで本プランは触れない。後者は、本プランの後なら欄の追加が1か所で済む

### 4.2 テスト

| # | 内容 | 期待 |
|---|---|---|
| 1 | 1.3 の #1〜#8 の CRS と、1階層パターン（SR なし）を `read_usdm` に渡す | 3.1 の約束どおりの ID・親・項目の値。例外は出ない |
| 2 | `crs_ids` の ID の集合と、`parse_crs_md` の木をたどって集めた ID の集合を比べる（#1 のうち例外にならない CRS すべて） | 一致する |
| 3 | 親の無い SP・SR、カテゴリより前の UR を `parse_crs_md` に渡す | `ValueError`。全件が挙がり、3.1 のメッセージの項目（ID・行番号・親の ID とその有無・直し方・手順）がある。親がある／1階層の UR がある／UR はあるが番号に合う SR だけが無い／どちらも無い／番号から求められない、の5通りと、カテゴリの無い UR を確かめる。複数件でも人の手順は最後に1回だけ出る |
| 4 | #3 の CRS を lint にかける | L15（error）が親の無い要素ごとに1件で、文は #3 の1件ぶんと同じ。親の無い SR の下に SP があっても、挙がるのは SR の1件だけ。カテゴリが0件のときは、UR の L15 は出ず L8 が出る |
| 5 | #3 の CRS で `crs_added_refs.py scan` を実行する | 終了コード 1、stderr に理由。Traceback は出ない |
| 6 | `## 2.` の外に CR プレフィクスの無い SP の項目がある CRS | L13 が出る。`crs_dropped_refs.py` は今と同じく止まる |
| 7 | `## 2.` の外に `- **{フル ID}**:` がある CRS（その ID は `## 2.` に無い） | `crs_ids` に入らず、I3 が error を出す。その ID を書いた CHD があれば、`crs_dropped_refs.py scan` の `dropped_ids` に入る |
| 8 | #3 の CRS で `crs_md2excel.py`・`crs_view.py` を実行する（出力先に前の版を置く） | 終了コード 1、stderr に理由。Traceback は出ず、前の版は変わらない |
| 9 | 1.6 のとおりに直した CRS（移した場合・親を足した場合）を lint と `parse_crs_md` に渡す | L15 が出ず、例外も出ない |
| 10 | UR の ID の無い H4 の CRS を lint と `parse_crs_md` に渡す（下の SR の番号に合う UR が無い／既にある／番号がそろわない／下に何も無い、カテゴリにも属さない） | L15 と `ValueError` が H4 ごとに1件。下の SR・SP は挙がらない。直し方は 1.6 のとおり。1.6 のとおりに UR を立てた CRS では出ない |
| 10b | `#### UR-001 …`（CR プレフィクスの無い UR）の CRS | L13 だけが出て、L15 も ID の空の L2 も出ない。`parse_crs_md` は `ValueError` で、文は「CR プレフィクスを足す」になる（下の SR・SP がプレフィクスを欠くときも同じ） |
| 11 | #3 の CRS で `crs_open_items.py list` を実行する | 終了コード 2、stderr に理由 |
| 12 | 「## 2.」の無い CRS を `parse_crs_md` に渡す | 全文から UR・SR・SP を読む |
| 12b | 2章の見出しだけが違う（`## 2. 要求と仕様（USDM）`・`## 2. USDM 要求仕様`）CRS を `read_usdm` と lint に渡す | 結果が同じ |
| 13 | 既存のテスト | 全て通る。`crs_ids`・`crs_sp_ids` の移動と `_parse_crs`・`L1〜L14` の名前が出るコメント、2章の見出しの文字（3.8）以外で直すのは、D4 で期待値が変わる2件だけ: `test_crs_md2excel.py` の `test_sr_without_parent_ur_is_not_misattached`（`CRS_TEXT_ORPHAN_SR`）と `test_crs_open_items.py` の `test_10_placeholder_ur_not_listed`。どちらも「止まって理由を示す」ことを確かめるテストに変える |

### 4.3 実装の順序と、実データでの検証

1. 変更前のスクリプトで、1.2 の CRS について 1.4 に挙げた出力を JSON に書き出す（スクラッチ領域に置く）。
2. `crs_model.py` を直し、4.2 の #1〜#3 を通す。
3. `artifact_lint.py`、`crs_*_refs.py`、工程5・6 のスクリプト、`smoke_full.py` の順に寄せる。
4. 変更後の出力を書き出し、1. と一致することを確かめる。ただし `test-fixtures/scratch-workspace-p4-new-mode/` の CRS-CR-2026-950（L258 に UR の ID の無い `####` 見出しがある）は、D4 により L15 が1件出て `parse_crs_md`・`crs_open_items.py` が止まるのが正しい結果である。この CRS は、ID の一覧・L1〜L14・SP の sha の一致だけを確かめる。加えて、スクラッチ領域の写しでその見出しを `CR-2026-950-UR-009` に直し、止まらなくなることを確かめる。sha が1件でも変わったら実装を止め、原因を人に報告する。
5. 3.5・3.6 の文書（テンプレート・spec-writer・`/xddp-revise`・`reviewer-checklists/CRS.md`・`regenerate-crs-excel.md`）を直す。
6. 3.8 の見出しを変える（4. の比較に混ざらないよう、比較の後に行う）。
7. `make test` を実行する。`grep -rn --include='*.py' --include='*.md' "_parse_crs" ClaudeCode tools/harness/*.py tools/harness/tests README.md` と、同じ対象の `"L1〜L14"` の grep、`"USDM 要求仕様"` の grep（4.2 の #12b のテストの1か所だけを除く）が0件であることも確かめる。

---

## 5. 確認項目

- [x] D1〜D5 と 1.6 の人の決定、工程7 を止める決定（2026-12-24）
- [x] 4.2 のテストと `make test` が緑（refcheck の検査I の warning が出たら、消えた見出しが意図した削除かを確かめる）
- [x] 4.3 の変更前後の出力の一致
- [x] スキルの同期（2章の使う側・README・reviewer・ADR）
- [x] `setup.sh` の再実行による `~/.claude/` への反映
- [ ] sample-project / sample-multiproject での動作確認（`make smoke-full` は人が実施。spec-writer の手順が変わるので `PHASE=03` を含める）
- [x] CLAUDE.md の記述と整合（「ファイルの置き場所」「開発ルール」は変えない）
- [x] 特定ドメイン（Web・業務・組み込み）への偏りがないか（CRS の書式の読み取りだけで、ドメインに依存しない）

---

## 6. レビュー

AIレビュー結果: `plans/review/PLAN-20261223-crs-parser-unification-review.md`

---

## 7. 承認

| 項目 | 内容 |
|---|---|
| 承認者 | tsuna44 |
| 承認日 | 2026-12-24 |
| 備考 | `test-fixtures/` の CRS-CR-2026-950 は過去の実行の記録なので直さない（この CRS からは Excel を作れなくなる）。範囲外: `crs_ur_scope.py` の読み方（1.1。出力する見出しの文字だけは 3.8 で変える）、項目の値の2行目以降を Excel に出すこと、コードブロックの中を読み飛ばすこと、工程4b・5・6・`/xddp-feedback` が更新した CRS を自動で検査・修正すること（CRS を更新する各スキルに手順を足すことになり、パーサの統一の範囲を超えるため）。実装の記録（2026-12-24）: `parse_crs_md` は `ValueError` の子クラス `CrsStructureError` を投げる（Excel 作成中の openpyxl の `ValueError` と分けるため）。UR の ID の無い見出しの下に CR プレフィクスの無い SR・SP だけがあるときは、「見出しを消す」ではなく「先にプレフィクスを足す」と案内する。4.3 の比較は 47 ファイルで一致し、差は CRS-CR-2026-950 の L15 1件とそれによる停止だけ。前の見出しの文字は 4.2 #12b のテスト2か所（`read_usdm` と lint）に残る |
