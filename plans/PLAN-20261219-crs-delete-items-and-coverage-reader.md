# PLAN-20261219-crs-delete-items-and-coverage-reader

作成日: 2026-12-19  
ステータス: 草案 / 承認待ち / 承認済み / **実装完了**

---

## 1. 背景・目的

この計画では、次の2つを直す。

- **(1) 工程6 の SP 網羅の照合の、CRS の SP-ID の読み方**
- **(2) やめた UR・SR・SP の扱い（取り消し線で残すのをやめて削除する）**

(1) は、PLAN-20261217-arch-spid-check-script（コミット 92f934c）の §7 備考で範囲外として残した件である。

### 1.1. 工程6 の SP 網羅の照合が、本文で触れただけの ID も SP と数える

工程6 Step A2 の `chd_sp_coverage.py` は、CRS の「## 2.」の節の本文全体に `{CR}-SP-\d+-\d+\.\d+` をかけて、期待する SP-ID を集める（`ClaudeCode/.claude/skills/xddp-06-design/scripts/chd_sp_coverage.py` L66-84）。

- SR の説明等で触れただけの ID も SP と数える。2026-12-19 に、説明に `CR-T-SP-001-001.030` と書いただけの CRS で実行した。結果は `expected`・`missing` の両方に `.030` が入った（スクラッチパッドで実行）
- 工程4（SPO 検査 F1）と工程5（`arch_sp_funcmap.py`）は、`artifact_lint.py` の `crs_sp_ids`（SP のリスト項目だけを読む。同 L745）で読む。工程6 だけ読み方が違う
- 下の 1.2 のとおり、取り消し線で残した SP も、§2 の本文に ID が残るので期待する SP に数える。CHD に行が無ければ `missing` になり、Step A2 の自動補完（`ClaudeCode/.claude/skills/xddp-06-design/SKILL.md`「## Step A2: SP Coverage Auto-Verification & Backfill」の手順4）が、やめた SP の設計を足そうとしうる。この経路は実際の CR では確かめていない

### 1.2. やめた要素を取り消し線で残している

spec-writer の MODE=update-design は、`廃止SR/廃止SP` を受け取ると「~~廃止~~ (strikethrough)」で残し、TM の行の状態を「廃止」にする（`ClaudeCode/.claude/agents/xddp-spec-writer-agent.md` L171・L173）。

- 取り消し線の書き方は決まっていない。取り消し線を見分けるスクリプトは無い（2026-12-19 に `ClaudeCode/.claude/` 配下を `~~` と「取り消し線」で grep し、該当は spec-writer の上の2行だけだった）
- `crs_sp_ids`（`_parse_crs`）は `- **{ID}**:` の形のリスト項目だけを SP と読む。取り消し線の付け方によって、SP として読まれたり読まれなかったりする
- ユーザーの運用では、SP が間違っていれば内容をその場で書き換える。やめた SP を残しても使い道がない（2026-12-17 にユーザーが決めた方針）

### 1.3. SR・SP が消える場面（2026-12-19 にユーザーと整理した）

| # | 場面 | 起きる時期 | 今の経路 | 下流の成果物への派生 |
|---|---|---|---|---|
| 1 | 下流の工程で不要とわかる（方式検討・設計・テスト設計・コードの直し） | 工程5以降 | `廃止SR/廃止SP` を spec-writer MODE=update-design に渡す（`xddp-05-arch/SKILL.md` L548・`xddp-06-design/SKILL.md` L604・`xddp-feedback/SKILL.md` L332） | 要る。次のプランで扱う |
| 2 | スペックアウトで変更が要らないとわかる（母体がすでにその動きをしている等） | 工程4。工程5 の後の `/xddp-investigate` の CRS 更新（MODE=update。`xddp-investigate/SKILL.md` L249-262）でも起きうる | 無い。MODE=update（L152-160）は足す・直す手順だけで、消す手順が無い | 工程4 なら要らない（下流の成果物がまだ無い）。工程5 以降なら要る。次のプランで扱う |
| 3 | CRS のレビューで組み立てを直す（重複・統合等） | 主に工程3〜4。`/xddp-revise req` は工程を問わず使える | spec-writer MODE=fix、`/xddp-revise` | 工程5 より前なら要らない。工程5 以降なら要る。次のプランで扱う |
| 4 | 要求の取り下げ | いつでも | 人が CRS を直す | 工程4 より前なら CRS を直すだけ。後なら、別 CR にするか、工程4 からやり直す（運用。ユーザーの判断） |

この表から、次のように決めた。

- やめた要素は CRS から削除する。取り消し線では残さない
- 既存の ID は変えない（今の採番の規則〔テンプレート L29-30、spec-writer L54〕のまま）。消した ID を使い回さない決まりは設けない。工程5 以降に消したときは、経路によらず下流の成果物への派生を消したその工程の中で行う（次のプラン）ので、消した ID の参照が下流に残らないため。消した ID の記録の決まった形と、使い回しの機械検査も設けない
- 工程4 より後の要求の取り下げは、別 CR にするか、工程4 からやり直す。工程4b の後に `/xddp-04-specout {CR}` を再実行すると下調べからやり直しになり、工程4b の CRS の更新までやり直す（`xddp-04-specout/SKILL.md`「## Step E: Report in Japanese」）。工程4 からやり直したときに、その先の成果物（DSN・CHD・TSP）を作り直す手順が今のスキルで足りるかは確かめていない

### 1.4. この計画に含めないもの

工程5 以降に CRS から消えた SR・SP に紐づく下流の成果物（DSN・CHD・TM・TSP、工程7より後ならコード）の削除・書き換えは、次のプランで行う（2026-12-19 にユーザーが決めた。2本に分けて段階を踏む）。経路（場面1、工程5 以降の場面2・3）によらず、消したその工程の中で派生させる。

---

## 2. 変更対象ファイル

| ファイル | 変更種別 | 概要 |
|---|---|---|
| `ClaudeCode/.claude/skills/xddp-06-design/scripts/chd_sp_coverage.py` | 修正 | 期待する SP-ID を `artifact_lint.crs_sp_ids` で読む |
| `ClaudeCode/.claude/skills/xddp-06-design/scripts/tests/test_chd_sp_coverage.py` | 修正 | 本文で触れただけの ID を数えないテスト |
| `ClaudeCode/.claude/skills/xddp-common/scripts/artifact_lint.py` | 修正 | CRS 構造チェック L14（取り消し線の残り。warning）を足す。`crs_sp_ids` の docstring に呼び出し元を足す |
| `ClaudeCode/.claude/skills/xddp-common/scripts/tests/test_artifact_lint.py` | 修正 | L14 のテスト |
| `ClaudeCode/.claude/agents/xddp-spec-writer-agent.md` | 修正 | 削除の規則（全 MODE）と、消した要素の報告を足す。MODE=update に場面2 の削除、MODE=update-design の `廃止SR/廃止SP` を削除に、MODE=fix に削除の歯止めを足す。Status Rules に未決事項の行の例外を足す |
| `ClaudeCode/.claude/agents/xddp-specout-document-agent.md` | 修正 | SPO §7 に、変更が要らないとわかった SP を書く |
| `ClaudeCode/.claude/skills/xddp-03-req/templates/03_change-req-spec-template.md` | 修正 | 記述ルールに削除の規則と、工程4 より後の要求の取り下げの運用を足す。「5. 未決事項」の注記に削除のときの扱いを足す |
| `ClaudeCode/.claude/skills/xddp-revise/SKILL.md` | 修正 | 人のレビュー指摘で CRS の要素をやめるとき、テンプレートの削除の規則に従うと書く |
| `ClaudeCode/.claude/agents/xddp-reviewer.md` | 修正 | CRS 構造チェックの範囲「L1〜L13」を「L1〜L14」にする |
| `docs/adr/ADR-0047-crs-delete-dropped-items.md` | 追加 | やめた要素は削除する判断と、SR・SP が消える場面の整理 |
| `README.md` | 修正 | 「決定的処理スクリプト」の表の `artifact_lint.py`・`chd_sp_coverage.py` の行 |
| `docs/refs/usdm-notation-rules.md` | 修正 | 機械検査の一覧に L14 を足す |
| `docs/spec-driven-tools-comparison.md` | 修正 | 「L1〜L13」を「L1〜L14」にする |
| `tools/harness/smoke_full.py` | 修正 | smoke の strict の、工程6 の期待する SP を `crs_sp_ids` で求める（ツールに揃える） |
| `tools/harness/tests/test_smoke_full.py` | 修正 | 上に合わせて、取り消し線の SP の期待値を直す |
| `test-fixtures/golden/README.md` | 修正 | strict の工程6 の読み方の説明を直す |
| `ClaudeCode/.claude/skills/xddp-04-specout/SKILL.md` | 修正 | 報告（Step E）に、工程4b で消した要素を出す |
| `ClaudeCode/.claude/skills/xddp-05-arch/SKILL.md` | 修正 | 報告（Step F）に、Step C で消した要素を出す |
| `ClaudeCode/.claude/skills/xddp-06-design/SKILL.md` | 修正 | 報告（Step F）に、Step C で消した要素を出す |
| `ClaudeCode/.claude/skills/xddp-feedback/SKILL.md` | 修正 | 報告（Step 8）に、消した要素を出す |
| `ClaudeCode/.claude/skills/xddp-investigate/SKILL.md` | 修正 | spec-writer で CRS を更新したとき、消した要素を人に伝える |

---

## 3. 変更内容

### 3.1. `ClaudeCode/.claude/skills/xddp-06-design/scripts/chd_sp_coverage.py`

import の後（L23 の後）に、`xddp-05-arch/scripts/arch_sp_funcmap.py` と同じ形で `artifact_lint` を import する:

```python
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "xddp-common" / "scripts"))

import artifact_lint  # noqa: E402
```

**変更前**（L66-84）:
```python
def extract_expected_sp_ids(crs_path: Path, cr: str) -> list:
    if not crs_path.exists():
        _err(f"CRS ファイルが見つかりません: {crs_path}")
    lines = crs_path.read_text(encoding="utf-8").split("\n")
    start = None
    for i, line in enumerate(lines):
        if SECTION2_HEADING_RE.match(line.strip()):
            start = i + 1
            break
    if start is None:
        # Section 2 見出しが見つからない場合はファイル全体を対象にフォールバックする
        text = "\n".join(lines)
    else:
        end = start
        while end < len(lines) and not NEXT_H2_RE.match(lines[end].strip()):
            end += 1
        text = "\n".join(lines[start:end])
    ids = sorted(set(_sp_id_re(cr).findall(text)))
    return ids
```

**変更後:**
```python
def extract_expected_sp_ids(crs_path: Path, cr: str) -> list:
    """CRS の SP（リスト項目）の ID を返す。SPO 検査 F1・工程5 と同じ読み方（artifact_lint.crs_sp_ids）。"""
    if not crs_path.exists():
        _err(f"CRS ファイルが見つかりません: {crs_path}")
    return sorted(artifact_lint.crs_sp_ids(crs_path.read_text(encoding="utf-8").split("\n")))
```

- 使わなくなる `SECTION2_HEADING_RE`・`NEXT_H2_RE`（L36-37）を消す。`_sp_id_re` は CHD の §4 を読む `extract_covered_sp_ids` が使うので残す
- 引数 `cr` は呼び出し元（`cmd_run`）との形を変えないため残す。`crs_sp_ids` は CR プレフィクスで絞らない（SPO 検査 F1・工程5 と同じ）。CR プレフィクスを欠く ID は CRS 構造チェック L13 が error にするが、別の CR のプレフィクスが付いた ID（写し間違い等）は L13 では見つからない。その SP は CHD 側（`extract_covered_sp_ids` は `{CR}-SP-…` に完全一致する ID だけを数える。L138-146）で数えられないので `missing` になり、Step A2 の手順4 で人に見える。今は `expected` に入らず黙って通るので、悪くはならない
- 出力 JSON の `expected` は今と同じく並べ替えた一覧にする（JSON の約束は変えない）
- `_parse_crs` はファイル全体を読むので、§2 の外にある SP の形のリスト項目（`- **{ID}**:`）も数える。テンプレートの §2 の外にこの形の項目は無い。SPO 検査 F1・工程5 と同じ振る舞いである
- docstring の冒頭（L4）の「CRS の「## 2. USDM 要求仕様」に定義された全SP-ID（`EXPECTED_SP_IDS`）」を「CRS の SP（リスト項目）の ID（`EXPECTED_SP_IDS`。SPO 検査 F1・工程5 と同じく `xddp-common/scripts/artifact_lint.py` の `crs_sp_ids` で読む）」にする

**理由:** 工程4・5・6 の CRS の SP-ID の読み方を1つにする。本文で触れただけの ID を SP と数えない。CHD の §4 の読み方（`extract_covered_sp_ids`）は変えない。

### 3.2. `ClaudeCode/.claude/skills/xddp-06-design/scripts/tests/test_chd_sp_coverage.py`

足すテスト:

1. SR の説明で触れただけの SP-ID は `expected` に入らない（§1.1 で確かめた CRS の形）

既存のテスト（`expected` を確かめる L114・L200 等）がそのまま通ることを確かめる。テストの細部は実装時に決める。

**理由:** §1.1 の不具合が直ったことと、今の照合の結果が変わらないことを確かめる。

### 3.3. `ClaudeCode/.claude/skills/xddp-common/scripts/artifact_lint.py`

L13（L571-578）の後、`result["issues"] = issues`（L580）の前に足す:

```python
    # L14: 「2. USDM 要求仕様」に取り消し線（~~）が残っている（やめた要素は削除する）
    #      フェンス（``` / ~~~）の中と、行内のコードスパン（`…`）の中は見ない
    in_fence = False
    for raw in _extract_h2_section(lines, re.compile(r"^## 2\. ")):
        s = raw.strip()
        if s.startswith("```") or s.startswith("~~~"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if "~~" in re.sub(r"`[^`]*`", "", s):
            add("L14", "warning", "取り消し線があります（やめた要素は取り消し線で残さず削除する）", s[:60])
```

- warning にする。人が意図して取り消し線を書いた場合もありうるため、止めずに知らせる
- 取り消し線の2つの形: `- ~~**{ID}**: …~~` は今も SP として読まれない（`CRS_SP_ITEM_RE` に合わない）。`- **~~{ID}~~**: …` は `~~` 付きの ID として SP に読まれ、`chd_sp_coverage` の `expected` にも入る（L89）。どちらも L14 で知らせるだけにし、削除の規則で書かれなくする
- `_extract_h2_section`（L590）は `_lint_crs`（L458）より後で定義されているが、関数の中から呼ぶので順序は問わない
- `_lint_crs` の docstring（L459）の「L1〜L12」と、モジュールの docstring（L20）の「L1〜L13」を「L1〜L14」にし、L20 の続きの説明に L14 を足す
- `crs_sp_ids` の docstring（L748）の「SPO 検査 F1 と `xddp-05-arch/scripts/arch_sp_funcmap.py` が使う。」を「SPO 検査 F1・`xddp-05-arch/scripts/arch_sp_funcmap.py`・`xddp-06-design/scripts/chd_sp_coverage.py` が使う。」にする

**理由:** 取り消し線で残す古い書き方を見つける。人が CRS を直接直したときにも気づけるようにする。

### 3.4. `ClaudeCode/.claude/skills/xddp-common/scripts/tests/test_artifact_lint.py`

足すテスト:

1. L14: §2 に `~~` があると warning（`- ~~**{ID}**: …~~` と `- **~~{ID}~~**: …` の両方の形で）。§2 の外（変更履歴等）・コードスパンの中・フェンスの中の `~~` では出ない
2. 既存の CRS のフィクスチャ（`CRS_CLEAN` 等）と、CRS テンプレート（`xddp-03-req/templates/03_change-req-spec-template.md`）で L14 が出ない

フィクスチャの見出しのコメント（L414「CRS 構造チェック（L1〜L13）用フィクスチャ」）を「L1〜L14」にする。テストの細部は実装時に決める。

**理由:** L14 の当たりと誤検出を確かめる。

### 3.5. `ClaudeCode/.claude/agents/xddp-spec-writer-agent.md`

#### 3.5.1. 削除の規則（新しい節）

「### Status Rules (all modes)」の節の後（「### Test Requirements in REQ (all modes)」の前）に足す:

```
### Deleting UR/SR/SP (all modes)
- Delete a UR/SR/SP that is no longer needed. Do not keep it with strikethrough (`~~`) or a 廃止 mark.
  Deleting an SR also deletes its SPs; deleting a UR also deletes its SRs and SPs. Delete a 仕様グループ or 要求グループ left with no items. If an SR is left with no SP, or a UR with no SR or SP, keep the SR or UR and say so in your report (a human decides whether to drop it). Keep the category headings (`### ＜機能要求＞`, `### ＜非機能要求＞`) even when they are left with no UR.
- Do not renumber the remaining items (see "### ID Numbering Rules").
- Delete the rows of the deleted IDs from「3.1 要求〜仕様 対応表」.
- Remove the deleted IDs from「4. 影響範囲（暫定）」and「6. 気づき・提案メモ」(remove only the ID; keep the row and the rest of the text). Do not edit「付記C」(a human-written section); if a deleted ID remains in its 関連要求ID column, say so in your report so that the human removes it.
- Delete a「5. 未決事項」row only when it is about the deleted items alone (this is an exception to "### Status Rules (all modes)"). If the row also concerns an item that remains, keep the row and remove only the deleted IDs.
- In the「7. 変更履歴」row for this version, write each deleted ID with its title and the reason (e.g. `CR-…-SP-001-001.020「{タイトル}」を削除（{理由}）`), so that a human can see what was dropped without opening an older version.
- To correct the content of an item, rewrite it in place and keep its ID. Deleting is only for an item that is dropped.
```

「### Output」（L184-186）の後に足す:

```
After writing, report in Japanese under the heading「削除した要素」: each deleted ID with its title and reason, the deleted IDs left in「付記C」, and the SRs/URs left with no children; write「なし」when there is none. The calling skill shows this to the human.
```

#### 3.5.2. MODE=update（場面2）

**変更前**（L155-160）:
```
3. For each item in the merged 反映事項:
   - Add new SR/SP if missing, assign next available ID.
   - Update existing SP Before/After if SPO reveals corrections.
   - Update Section 4 (影響範囲) with actual file list from SPO Section 5.1 (直接影響箇所).
3. Add new TM rows for any new UR/SR/SP.
4. Increment version by 0.1, add 変更履歴 entry.
```

**変更後:**
```
3. For each item in the merged 反映事項:
   - Add new SR/SP if missing, assign next available ID.
   - Update existing SP Before/After if SPO reveals corrections.
   - Update Section 4 (影響範囲) with actual file list from SPO Section 5.1 (直接影響箇所).
4. Delete an SP only when the 反映事項 of every repo SPO (`{repo}/SPO-{CR_NUMBER}.md`) states that the SP needs no change (the motherbase already behaves as its After), and the 反映事項 of the cross SPO (if read) does not ask for a change to that SP. Follow "### Deleting UR/SR/SP (all modes)", with the reasons taken from those items. If only some repo SPOs state it, keep the SP and say so in your report. Do not delete an SP for any other reason in this mode.
5. Add new TM rows for any new UR/SR/SP.
6. Increment version by 0.1, add 変更履歴 entry.
```

手順番号（今は「3.」が2回ある）も振り直す。マルチリポジトリでは、1つの repo の SPO だけで SP を消さない（ほかの repo がその SP の変更を要する場合があるため）。

#### 3.5.3. MODE=update-design（場面1）

**変更前**（L171）:
```
   - `廃止SR/廃止SP` — superseded or out-of-scope: mark as ~~廃止~~ (strikethrough) and update TM row status to "廃止". Add 変更履歴 entry with reason.
```

**変更後:**
```
   - `廃止SR/廃止SP` — superseded or out-of-scope: delete it following "### Deleting UR/SR/SP (all modes)", with the reason taken from the item.
```

**変更前**（L173）:
```
3. Add new TM rows for any new UR/SR/SP added in step 2; mark 廃止 on corresponding TM rows for deprecated items.
```

**変更後:**
```
3. Add new TM rows for any new UR/SR/SP added in step 2 (rows of deleted items are already removed in step 2).
```

`DESIGN_FEEDBACK` の種別名 `廃止SR/廃止SP`（L44 と、`xddp-05-arch/SKILL.md`・`xddp-06-design/SKILL.md`・`xddp-feedback/SKILL.md` の同じ書式）は変えない。種別名は「やめる」の意味で、CRS への反映のしかただけを変える。

#### 3.5.4. MODE=fix（場面3）

**変更前**（L180）:
```
3. Do not add new UR/SR/SP unless a finding explicitly requires it. Even then, apply "### Test Requirements in REQ (all modes)".
```

**変更後:**
```
3. Do not add new UR/SR/SP unless a finding explicitly requires it. Even then, apply "### Test Requirements in REQ (all modes)".
   Likewise, do not delete a UR/SR/SP unless a finding explicitly requires dropping it; then follow "### Deleting UR/SR/SP (all modes)". A finding that only points out a defect in the content is fixed by rewriting the item in place.
```

#### 3.5.5. 「### Status Rules (all modes)」

**変更前**（L108-109）:
```
- 「5. 未決事項」の行を消すのは、その行の内容が上の意味で人に決められ、該当の項目に反映したときだけ。
  消したときは「7. 変更履歴」に決めた内容を書く。
```

**変更後:**
```
- 「5. 未決事項」の行を消すのは、その行の内容が上の意味で人に決められ、該当の項目に反映したときだけ。
  消したときは「7. 変更履歴」に決めた内容を書く。例外は、行が削除した項目だけについてのとき（"### Deleting UR/SR/SP (all modes)"）。
```

**理由:** やめた要素を、どの MODE でも同じ規則で削除する。消した ID が CRS のほかの節に残らないようにし、未決事項の数え方を正しく保つ。場面2 の削除の経路を足す。MODE=update・MODE=fix は、根拠（反映事項・指摘）がはっきり求めるときだけ消す。変更履歴に ID・タイトル・理由を書くのは、AI が消したもの（場面1・2。人の確認を挟まず spec-writer に渡る）を人が後から見直せるようにするため（CLAUDE.md「LLM の判断で扱いを変えたものは、人が見直せる形で残す」）。

### 3.6. `ClaudeCode/.claude/agents/xddp-specout-document-agent.md`

**変更前**（「7. **§7 変更要求仕様書への反映事項:**」の項目の L109-110）:
```
   上の結果と `CRS_FILE` の SP 項目を照らして、CRS の仕様・TM に追記・修正すべき事項を列挙する。
   設計に必要なインタフェース・制約・既存の設計パターンも含める。
```

**変更後:**
```
   上の結果と `CRS_FILE` の SP 項目を照らして、CRS の仕様・TM に追記・修正すべき事項を列挙する。
   設計に必要なインタフェース・制約・既存の設計パターンも含める。
   母体がすでに SP の After の振る舞いをしていて、その SP の変更が要らないとモジュール資料から確かめられたものは、
   「SP {ID} は変更が要らない（{根拠のモジュール資料と振る舞い}）」と書く。確かめられないものは書かない。
```

**理由:** 場面2 の削除の根拠を、spec-writer が読む SPO §7 にはっきり書かせる。確かめられないものを書かないのは、LLM の推測で SP を消さないため。document agent は repo ごとに書くので、消すかは spec-writer がすべての repo の SPO を見て決める（§3.5.2）。

### 3.6a. spec-writer を呼ぶスキルの報告

spec-writer の後に人のゲートが無い経路がある（工程4 は SPO の人の確認〔Step A3〕の後に Step B で CRS を更新する。工程5・6 は人のレビューゲート〔Step B2〕の後に Step C で CRS へ反映する）。AI が消した要素を人に見せるため、spec-writer の報告の「削除した要素」を、各スキルの報告に出す。

| ファイル | 足す場所 | 足す内容 |
|---|---|---|
| `xddp-04-specout/SKILL.md` | 「## Step E: Report in Japanese」の冒頭の `Report:` の行の後 | 「Step B の spec-writer の報告の「削除した要素」（消した ID・タイトル・理由、付記C に残った ID、子の無くなった SR・UR）を、なしでなければそのまま示す。」 |
| `xddp-05-arch/SKILL.md` | 「## Step F: Report in Japanese」の `Report:` の行の後 | 同じ文（「Step C の spec-writer の報告の…」） |
| `xddp-06-design/SKILL.md` | 「## Step F: Report in Japanese」の本文の後 | 同じ文（「Step C の spec-writer の報告の…」） |
| `xddp-feedback/SKILL.md` | 「## Step 8: Report in Japanese」の「- 更新後の CRS バージョン」の項目の後 | 「- spec-writer の報告の「削除した要素」（Step 4 が実行された場合のみ。なしでなければそのまま示す）」 |
| `xddp-investigate/SKILL.md` | spec-writer（MODE: update）を起動する箇所の「CHD・TSP 等は自動では更新していないと伝える。」の前 | 「spec-writer の報告の「削除した要素」がなしでなければ、そのまま示す。」 |

文の細部は実装時に決める。

**理由:** AI が消した要素を、CRS の本文が消えても人が見直せるようにする（CLAUDE.md「LLM の判断で扱いを変えたものは、人が見直せる形で残す」）。

### 3.6b. smoke ハーネス（`tools/harness/`）

`tools/harness/smoke_full.py` の `_expected_strict_sps`（L1210-1219）は、工程6 の strict の期待する SP を、今の `chd_sp_coverage` と同じ読み方（§2 に `_sp_id_re` をかける）で求めている。§3.1 でツールを変えるので、smoke も揃える。

**変更前**（L1210-1219）:
```python
def _expected_strict_sps(phase: str, crs_lines: list[str], cr: str) -> set[str]:
    """strict の期待する SP を、各工程の根拠のツールと同じ規則で求める。

    04・09: `artifact_lint` F1 と同じ CRS の SP 項目（`_parse_crs`）。
    06: `chd_sp_coverage.extract_expected_sp_ids` と同じ §2（見出しが無ければ全文）。
    """
    if phase == "06":
        sec = _h2_section(crs_lines, "2")
        text = "\n".join(crs_lines if sec is None else sec)
        return set(chd_sp_coverage._sp_id_re(cr).findall(text))
```

**変更後:**
```python
def _expected_strict_sps(phase: str, crs_lines: list[str], cr: str) -> set[str]:
    """strict の期待する SP を、各工程の根拠のツールと同じ規則で求める。

    04・09: `artifact_lint` F1 と同じ CRS の SP 項目（`_parse_crs`）。
    06: `chd_sp_coverage.extract_expected_sp_ids` と同じ `artifact_lint.crs_sp_ids`（CR プレフィクスで絞らない）。
    """
    if phase == "06":
        return set(artifact_lint.crs_sp_ids(crs_lines))
```

- `tools/harness/tests/test_smoke_full.py` L1632-1635 の工程6 の期待値を、`CRS_STRUCK`（L1416-1420）のうち SP として読まれる2つ（`…001.001`・`…001.003`）にする。コメント「06: §2 の正規表現なので両方入る」も直す
- `test-fixtures/golden/README.md` L98-99 の「06 は §2（見出しが無ければ全文）から `chd_sp_coverage._sp_id_re` で取る」を「06 も `artifact_lint.crs_sp_ids`（SP 項目。CR プレフィクスで絞らない）で取る」にする
- `chd_sp_coverage` の import は残す（`smoke_full.py` の工程6 の CHD の照合が引き続き使う）

**理由:** ツールと smoke の strict の期待値を揃える。揃えないと `make smoke-full PHASE=06` で偽の違反が出る（`make test` は今のテストのまま通るので見つからない）。

### 3.7. `ClaudeCode/.claude/skills/xddp-03-req/templates/03_change-req-spec-template.md`

記述ルールの「採番体系」の項目の最後（L32 の `{CR番号}` の行）の後に足す:

```
> - **削除**：やめた UR・SR・SP は取り消し線で残さず削除する（残りの ID は付け直さない）。「3.1 要求〜仕様 対応表」の行も消す。「4. 影響範囲」「6. 気づき・提案メモ」「付記C」の関連要求ID からは消した ID だけを外す。「5. 未決事項」の行は、消した項目だけについての行なら消す。「7. 変更履歴」に、消した ID・タイトル・理由を書く。内容の誤りを直すときは、ID を変えずに書き換える
> - **要求の取り下げ**：工程4（スペックアウト）より後に要求そのものを取り下げるときは、別の CR にするか、工程4 からやり直す（`/xddp-04-specout {CR番号}` の再実行）
```

「## 5. 未決事項」の注記（L197-198）の「決まったら、内容を該当の UR・SR・SP に書き、この表から行を消す」の後に「（項目を削除したときも、その項目だけについての行は消す）」を足す。

**理由:** 人が CRS を直接直すときにも同じ規則に従えるようにする。場面4 の運用を、CRS を直す人が見る場所に書く。

### 3.8. `ClaudeCode/.claude/skills/xddp-revise/SKILL.md`

`/xddp-revise` は spec-writer を呼ばず、スキル自身が対象のファイルを直す（同ファイル「## 3. Apply revisions」）。

**変更前**（「## 3. Apply revisions」L94-97）:
```
## 3. Apply revisions
Read the target file. Apply each item in OPEN_ITEMS:
- Minimal, targeted edits only — do not rewrite unaffected sections.
- Maintain document structure, numbering, and TM consistency.
```

**変更後:**
```
## 3. Apply revisions
Read the target file. Apply each item in OPEN_ITEMS:
- Minimal, targeted edits only — do not rewrite unaffected sections.
- Maintain document structure, numbering, and TM consistency.
- `DOC_TYPE` が `req` で、UR・SR・SP をやめる項目は、`~/.claude/skills/xddp-03-req/templates/03_change-req-spec-template.md` の記述ルール「削除」に従って削除する（取り消し線で残さない。「## 5. Increment version」の変更履歴の行に、消した ID・タイトル・理由を書く）。
```

**理由:** 人のレビュー指摘で消す経路（場面3）でも、同じ規則で消す。

### 3.9. `ClaudeCode/.claude/agents/xddp-reviewer.md`

L126 の「`crs` category holding CRS structural checks L1〜L13」を「L1〜L14」にする。

**理由:** レビュアーが受け取る検査の範囲の記載を実物に合わせる。

### 3.10. `docs/adr/ADR-0047-crs-delete-dropped-items.md`（追加）

**変更前:** なし（新規）。

`docs/adr/_template.md` の形で書く。

- Context: §1.2 の事実（取り消し線の形が決まっていない・見分けるスクリプトが無い・工程6 の照合がやめた SP を数える）、ユーザーの運用（間違いはその場で書き換える）、§1.3 の4つの場面
- Decision: やめた UR・SR・SP は CRS から削除する。既存の ID は変えない。変更履歴に、消した ID・タイトル・理由を書く。消した ID を使い回さない決まりと、そのための記録の形・機械検査は設けない（下流の成果物への派生を、消したその工程の中で行うため）。工程4 より後の要求の取り下げは、別 CR か工程4 からのやり直しで扱う
- Consequences: CRS に残るのは消した要素の ID・タイトル・理由だけで、本文は版管理で追う。AI が消したもの（場面1・2）は、変更履歴の記録と、spec-writer の報告をそのまま示す各スキルの報告で人が見直す（spec-writer の後に人のゲートが無い経路があるため）。工程5 以降に消したときの下流の成果物への派生は次のプランで作る。それまでの間は、消した ID が下流の成果物に残りうる。工程4 からやり直したときに、その先の成果物を作り直す手順が足りるかは確かめていない

**理由:** 削除の判断と、記録・検査を設けない判断は設計判断なので ADR に残す（CLAUDE.md「ドキュメントの基準」）。

### 3.11. `README.md`

- 「### 決定的処理スクリプト」の `xddp-common/scripts/artifact_lint.py` の行（L242）: CRS 構造チェックの説明の「= L1〜L13」を「= L1〜L14」にし、その前に「・§2 の取り消し線の残り（L14 warning）」を足す。呼び出し元の列の「`crs_sp_ids`・`funcmap_sp_ids` は `arch_sp_funcmap.py` が import する」を「`crs_sp_ids`・`funcmap_sp_ids` は `arch_sp_funcmap.py` が、`crs_sp_ids` は `chd_sp_coverage.py` も import する」にする
- `xddp-06-design/scripts/chd_sp_coverage.py` の行（L252）: 「CRS×CHD のトレーサビリティマトリクス SP カバレッジ照合（欠落 SP-ID 検出）」の後に「。CRS の SP-ID は SPO 検査 F1 と同じ関数（`artifact_lint.py` の `crs_sp_ids`）で読む」を足す

**理由:** スクリプトの役割と呼び出し元の表を実物に合わせる（CLAUDE.md「実装後の関連ドキュメント更新」）。

### 3.12. `docs/refs/usdm-notation-rules.md` ほか

- `docs/refs/usdm-notation-rules.md` L620-621 の「…CR プレフィクスを欠く ID（L13）の検査がある。」を「…CR プレフィクスを欠く ID（L13）・§2 の取り消し線の残り（L14。warning）の検査がある。」にする
- `docs/spec-driven-tools-comparison.md` の L61・L198・L300 にある「L1〜L13」を「L1〜L14」にする（最終更新を書き続けている比較の文書のため）
- `docs/xddp-tool-analysis-2026-08.md` L41 は 2026-08-10 時点の分析の記録なので変えない
- `docs/refs/usdm-canonical-schema-rules.md` L512 は、要求 ID の形の検査の行で L13 を挙げているだけで、検査の範囲を L13 までと書いてはいないので変えない

**理由:** 機械検査の一覧を実物に合わせる。

---

## 4. 影響範囲

- 影響するスキル・コマンド:
  - `/xddp-06-design` Step A2（SP 網羅の照合。本文で触れただけの ID・取り消し線で残した SP を期待する SP に数えなくなる）
  - spec-writer を呼ぶすべての経路（工程2・3 の MODE=create・MODE=fix、工程4b・`/xddp-investigate` の MODE=update、工程5・6・`/xddp-feedback` の MODE=update-design）
  - 工程4a の SPO の仕上げ（document agent の §7）
  - `/xddp-revise`（DOC_TYPE `req`）
  - `make smoke-full`（工程6 の strict の期待する SP）
  - `artifact_lint.py --doc-type CRS` を使うすべての経路（CRS の AI レビューの `LINT_RESULTS`。L14 の warning が増える）
- 影響する工程: 工程3〜6、工程10 以降の CRS の更新
- TM-{CR}.md: 工程6 と `/xddp-feedback` は CRS の SP から作り直すので、消した SP の行は作らない。この計画では手順を変えない
- 下流の成果物: 工程5 以降に消した SP（場面1、工程5 以降の場面2・3）の ID が、DSN・CHD・TSP・コードに残りうる。今も取り消し線で残した SP の ID は下流に残っており、この計画で悪くはならない。次のプランで扱う
- 人が見直せる形: AI が消した要素（場面1・2）は本文が CRS から消える。変更履歴の記録（ID・タイトル・理由）と、spec-writer の報告の「削除した要素」をそのまま示す各スキルの報告（§3.6a）で人が見直す。spec-writer の後に人のゲートが無い経路があるため、CRS の差分の人のレビューには頼らない
- 工程4b で消した SP の ID は、工程4a の funcmap・SPO には残る（funcmap は工程4a の後に更新しない約束）。SPO 検査 F1 は CRS から funcmap への向きしか見ないので error にならない。工程5 の SP-ID 照合チェックでは「funcmap 余剰エントリ」の警告として出て、CRS §2 を正として扱う。不具合ではない
- マルチリポジトリの場面2: 工程4b で SP を消すのは、すべての repo の SPO が「変更が要らない」と書いたときだけである（§3.5.2）。document agent は確かめられないものを書かない（§3.6）ので、1つの repo にしか関わらない SP は、ほかの repo の SPO が「変更が要らない」と書かず、消えずに報告に残りやすい。安全側の振る舞いで、不具合ではない
- 工程3 のやり直し（MODE=create）: CRS を新しく書き、採番も初めからになる。今と同じ
- 消した ID の使い回し: 規則は足さない（2026-12-19 にユーザーが決めた。§1.3）。今の採番（「next available ID」）では、末尾の SP を消した後に足す SP が、消した ID と同じ番号になりうる。次のプランで下流への派生を作るまでの間、消した ID の参照が下流に残っていれば、同じ ID が古い意味と新しい意味の両方を指しうる。この間の危険として受け入れる
- 書式の崩れた SP の行: `crs_sp_ids` は `- **{ID}**:` の形に合わない行（コロンが無い等）を SP と読まない。工程6 は今、そうした行の ID も本文から拾っていたが、拾わなくなる。工程4・5 と同じ振る舞いで、CR プレフィクスを欠く行は L13 が error にする。それ以外の崩れは機械では見つからない
- 工程6 の中の順序: Step A2 の SP 網羅の照合は、Step C の CRS への反映（削除を含む）より先に走る。同じ回で消した SP は、その回の照合では期待する SP に入る。下流への派生と合わせて次のプランで扱う
- 工程11: `xddp-specs-uc-agent.md` の「廃止 UR 処理」は、CRS の UR の取り下げ・廃止の記述を見て候補を出す。CRS から消えた UR は、今の取り消し線より読み違いが少なくなる。この計画では工程11 の手順を変えない
- 後方互換性: 考慮しない（CLAUDE.md「後方互換性ポリシー」）。取り消し線で残した既存の CRS は L14 の warning になる

---

## 5. 確認項目

- [x] スキルの同期（spec-writer・document agent・CRS テンプレート・`/xddp-revise`・reviewer の範囲の記載・spec-writer を呼ぶ5つのスキルの報告）
- [x] `make test` が緑（refcheck と全 unittest。追加したテストを含む）
- [x] refcheck の検査I（消えた見出しへの参照）の warning が出ない（見出しは消さない）
- [x] §1.1 の CRS で `chd_sp_coverage.py` を実行し、本文で触れただけの ID が `expected` に入らない
- [x] smoke の CRS（`tools/harness/.debug-runs/*/` の CRS）に `artifact_lint.py --doc-type CRS` をかけ、L14 が出ない
- [ ] `make smoke-full PHASE=04`・`PHASE=06` は挙動に関わる変更のため対象。実行はユーザーが行う
- [x] CLAUDE.md の記述と整合（スクリプトの規則・実行時ファイルに設計根拠を書かない）
- [x] 特定ドメイン（Web・業務・組み込み）への偏りがないか（CLAUDE.md「適用ドメインの中立性」参照）

---

## 6. レビュー

AIレビュー結果: [plans/review/PLAN-20261219-crs-delete-items-and-coverage-reader-review.md](review/PLAN-20261219-crs-delete-items-and-coverage-reader-review.md)

---

## 7. 承認

| 項目 | 内容 |
|---|---|
| 承認者 | ユーザー |
| 承認日 | 2026-12-20 |
| 備考 | 実装結果（2026-12-20）: `make test` 緑（refcheck errors=0。warning 2件は今回触れていない `invoke-reviewer.md` の検査B の既存のもの。検査I の warning なし）。§1.1 の形の CRS で `chd_sp_coverage.py` を実行し、本文で触れただけの `.030` が `expected` に入らないことを確かめた。`tools/harness/.debug-runs/` の CRS 14件に `artifact_lint.py --doc-type CRS` をかけ、L14 は0件。ADR-0047 を足し、`docs/adr/README.md` の索引に行を足した。`make smoke-full PHASE=04`・`PHASE=06` は未実施（ユーザーが行う）。範囲外: 工程5 以降に消した SP（場面1、工程5 以降の `/xddp-investigate` の CRS 更新・`/xddp-revise req`）に紐づく下流の成果物（DSN・CHD の §3.x の節と §4 の行・TM・TSP。工程7より後ならコード）の削除・書き換えは次のプランで行う（2026-12-19 にユーザーが決めた。コードの戻しも含める）。次のプランで扱う: 工程6 の Step A2 と Step C の順序（§4）。なお、spec-writer を MODE=fix で呼ぶのは工程2・3 のレビューループ（`xddp-02-analysis/SKILL.md` L168-171、`xddp-03-req/SKILL.md` L95-98）だけで、工程5 以降に MODE=fix で消す経路は今は無い。範囲外: CHD の §4 の SP-ID の読み方（`chd_sp_coverage.py` の `extract_covered_sp_ids`）は変えない。範囲外: CRS のパーサは `artifact_lint.py` の `_parse_crs` と `xddp-common/scripts/crs_model.py`（`crs_md2excel.py`・`crs_view.py`・`crs_open_items.py` が使う）の2つがある。本プランでは揃えない。ADR の番号: 取り下げた PLAN-20261217-crs-granularity-and-decision-step が「ADR-0047 案」としていた番号を使う。その ADR は作られておらず（`docs/adr/` は ADR-0046 まで）、取り下げたプランのファイルも残っていない。経緯: 2026-12-19 の最初の版は、削除の記録の決まった形（`【削除】`）と消した ID の使い回しの検査を持っていた。ユーザーとの整理（§1.3）で、下流への派生を消したその工程で行うことにしたため取り下げた。前の版の AI レビュー（4回）の指摘のうち、付記C・未決事項・MODE=fix の歯止め・カテゴリ見出し・L1〜L13 の残りへの対応は、この版にも引き継いでいる |
