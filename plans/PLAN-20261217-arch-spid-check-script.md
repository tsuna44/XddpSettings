# PLAN-20261217-arch-spid-check-script

作成日: 2026-12-17  
ステータス: 草案 / 承認待ち / 承認済み / **実装完了**

---

## 1. 背景・目的

工程5（`/xddp-05-arch`）Step A の SP-ID 照合チェックは、architect agent を呼ぶ前に、CRS の SP-ID と funcmap の機能ID を比べ、食い違いを警告する（設計根拠: `docs/adr/ADR-0001-sp-id-check-timing.md`）。

この照合は、今の CRS の SP を1つも拾えない。

- 手順1は、CRS §2 から「テーブル行（`\|\s*SP-` のパターン）の第1列」を探す（`ClaudeCode/.claude/skills/xddp-05-arch/SKILL.md` L204）
- 今の CRS テンプレートの SP は表の行ではなく、`- **{CR番号}-SP-001-001.010**: {仕様タイトル}` というリスト項目である（`ClaudeCode/.claude/skills/xddp-03-req/templates/03_change-req-spec-template.md` L86・L93・L103）。ID も `SP-` ではなく `{CR番号}-SP-` で始まる
- 見本の CRS（リスト項目の SP が2つ、§3 に `| CR-T-SP-009-009.010 |` の表の行が1つ）で、この規則に当たる行を数えた。結果は0行だった（2026-12-17、スクラッチパッドで実行）

手順どおりなら、CRS 側の SP-ID は空になる。funcmap の行はすべて「CRS に無い」と警告され、「funcmap に無い」警告は出ない。実際には LLM が読み替えて動いている可能性があるが、実際の CR での動作は確かめていない。

この照合は決定的処理なので、スクリプトにする（CLAUDE.md「決定的処理はスクリプト・意味判定はLLM」）。
CRS と funcmap の SP-ID の読み方は、工程4 の SPO 検査 F1（funcmap が CRS の全 SP を持つか）と**同じ公開関数**にまとめ、F1 と新しいスクリプトの両方で使う。読み方を分けると、片方だけ直したときに工程4と工程5で判定が食い違うためである。

あわせて、F1 の funcmap の読み方を直す。F1 は機能ID のセルをそのまま `SPO_SP_ID_RE`（`\S+-SP-\d\S*`）にかける（`ClaudeCode/.claude/skills/xddp-common/scripts/artifact_lint.py` L852）。ID がバッククォートで囲まれていると、バッククォートまで ID に含め、CRS の SP-ID と一致しない。同じ funcmap の他の列は、バッククォートを外す `_spo_strip_code`（同 L745）で読んでいる。実際にバッククォートで書かれた funcmap は見つけていない。

この不具合は、取り下げた PLAN-20261217-crs-granularity-and-decision-step（ADR-0047 案）の §3.4・§3.29 から切り出した。取り下げたプランの他の変更（未決事項の「決める工程」、工程4の質問等）は含めない。

---

## 2. 変更対象ファイル

| ファイル | 変更種別 | 概要 |
|---|---|---|
| `ClaudeCode/.claude/skills/xddp-common/scripts/artifact_lint.py` | 修正 | SP-ID を読む公開関数 `crs_sp_ids`・`funcmap_sp_ids` を足し、F1 がそれを使う |
| `ClaudeCode/.claude/skills/xddp-common/scripts/tests/test_artifact_lint.py` | 修正 | 公開関数のテストと、バッククォートで囲んだ機能ID でも F1 が error を出さないテスト |
| `ClaudeCode/.claude/skills/xddp-05-arch/scripts/arch_sp_funcmap.py` | 追加 | CRS の SP-ID と funcmap の機能ID の過不足を JSON で出す |
| `ClaudeCode/.claude/skills/xddp-05-arch/scripts/tests/test_arch_sp_funcmap.py` | 追加 | 上のスクリプトのテスト |
| `ClaudeCode/.claude/skills/xddp-05-arch/SKILL.md` | 修正 | SP-ID 照合チェックの手順1〜2を、スクリプトの実行に置き換える。照合できないときの注記を、architect agent に渡さず人にだけ示す |
| `README.md` | 修正 | 「決定的処理スクリプト」の表に1行足し、`artifact_lint.py` の行に公開関数を書く |

置き場所: 工程5だけが使うので、スクリプトは `xddp-05-arch/scripts/` に置く（CLAUDE.md「スキル配下のファイル」）。`xddp-common/scripts` を import する前例は `xddp-11-specs/scripts/spec_changes.py` L43 にある。テストは `tools/harness/run_all.py` L36 が `skills/**/scripts/tests` を拾うので、`make test` に入る。

---

## 3. 変更内容

### 3.1. `ClaudeCode/.claude/skills/xddp-common/scripts/artifact_lint.py`

`_spo_col`（L738）の後に、公開関数を2つ足す:

```python
def crs_sp_ids(lines: list) -> list:
    """CRS の SP-ID を出現順・重複なしで返す（SP のリスト項目から。`_parse_crs` の `sps`）。

    SPO 検査 F1 と `xddp-05-arch/scripts/arch_sp_funcmap.py` が使う。
    """
    ids = []
    for sp in _parse_crs(lines)["sps"]:
        if sp["id"] not in ids:
            ids.append(sp["id"])
    return ids


def funcmap_sp_ids(lines: list):
    """funcmap の「機能ID」列の SP-ID を (表が有ったか, 出現順・重複なしの一覧) で返す。

    「機能ID」列を持つ最初の表を読む。見本の行（`{` を含むセル）は除き、バッククォートは外して読む。
    SPO 検査 F1 と `xddp-05-arch/scripts/arch_sp_funcmap.py` が使う。
    """
    header, rows = _spo_find_funcmap_table(lines)
    if header is None:
        return False, []
    col = _spo_col(header, "機能ID")
    ids = []
    for r in rows:
        if col is None or col >= len(r) or "{" in r[col]:
            continue
        for i in SPO_SP_ID_RE.findall(r[col].replace("`", " ")):
            if i not in ids:
                ids.append(i)
    return True, ids
```

F1（L842-855）を、この2つを使う形にする。

**変更前:**
```python
                # F1
                crs_path = _spo_find_crs(path)
                sp_ids = []
                if crs_path is not None and crs_path.exists():
                    sp_ids = [sp["id"] for sp in _parse_crs(crs_path.read_text(encoding="utf-8").split("\n"))["sps"]]
                if not sp_ids:
                    add("F1", "warning", "CRS が無い、または SP を列挙できないため F1（funcmap の SP 網羅）を検査不可")
                else:
                    in_funcmap = set()
                    for r in rows:
                        in_funcmap.update(SPO_SP_ID_RE.findall(cell(r, c_id)))
                    for sid in sp_ids:
                        if sid not in in_funcmap:
                            add("F1", "error", "funcmap に CRS の SP 項目の行がありません", sid)
```

**変更後:**
```python
                # F1
                crs_path = _spo_find_crs(path)
                sp_ids = []
                if crs_path is not None and crs_path.exists():
                    sp_ids = crs_sp_ids(crs_path.read_text(encoding="utf-8").split("\n"))
                if not sp_ids:
                    add("F1", "warning", "CRS が無い、または SP を列挙できないため F1（funcmap の SP 網羅）を検査不可")
                else:
                    in_funcmap = set(funcmap_sp_ids(fm_lines)[1])
                    for sid in sp_ids:
                        if sid not in in_funcmap:
                            add("F1", "error", "funcmap に CRS の SP 項目の行がありません", sid)
```

F1 の判定は次の2点だけ変わる。

- 機能ID がバッククォートで囲まれた行を拾うようになる（誤った error が消える）
- CRS に同じ SP-ID が2回以上あるとき、今の F1（L846）は同じ ID の error を回数分出すが、`crs_sp_ids` は重複を除くため1件になる。同じ ID の重複は CRS の構造チェック（`--doc-type CRS` の L7「ID が文書内で重複」）が別に指摘する

見本の行（`{` を含む）はもとから CRS の SP-ID と一致しないので、除いても F1 の結果は変わらない。F2〜F4 は変えない。

**理由:** 工程4 と工程5 の SP-ID の読み方を1か所にする。新しいスクリプトが `_` で始まる内部関数に頼らないようにする。

### 3.2. `ClaudeCode/.claude/skills/xddp-common/scripts/tests/test_artifact_lint.py`

足すテスト:

1. `crs_sp_ids`: リスト項目の SP（CRS テンプレートの形。1階層パターンの UR の直下の SP を含む）を出現順に拾い、§2 の外の表の行の ID は拾わない
2. `funcmap_sp_ids`: 見本の行を除く。同じ SP-ID の行が複数あっても1つ。バッククォートで囲んだ ID も拾う。「機能ID」列の表が無ければ `(False, [])`
3. F1: 機能ID がバッククォートで囲まれた funcmap でも、CRS の SP がそろっていれば F1 の error を出さない

既存の F1 のテスト（L1135・L1138 等）がそのまま通ることを確かめる。テストの細部は実装時に決める。

### 3.3. `ClaudeCode/.claude/skills/xddp-05-arch/scripts/arch_sp_funcmap.py`（追加）

```python
"""
arch_sp_funcmap.py — CRS の SP-ID と funcmap の機能ID を照合する CLI（工程5 の SP-ID 照合チェック）

CRS（変更要求仕様書）の SP（リスト項目）の ID と、SPO の funcmap（`SPO-{CR}-funcmap.md`）の「機能ID」列の SP-ID を比べ、
過不足を JSON で出す。意味の判断を含まない決定的処理。

SP-ID は、工程4 の SPO 検査 F1 と同じ関数（`xddp-common/scripts/artifact_lint.py` の `crs_sp_ids`・`funcmap_sp_ids`）で読む。

Usage:
  python3 arch_sp_funcmap.py --crs CRS_PATH --funcmap FUNCMAP_PATH

Output（stdout。終了コード 0 のとき）:
  {"ok": true, "crs_count": N, "funcmap_table": bool, "funcmap_count": M,
   "missing": ["CRS にあって funcmap に無い ID", ...],   # CRS の出現順
   "extra":   ["funcmap にあって CRS に無い ID", ...]}   # funcmap の出現順
  funcmap に「機能ID」列の表が無いとき: funcmap_table は false、missing は CRS の全 SP-ID、extra は空。
  CRS から SP を1つも読めないとき: crs_count は 0、missing は空、extra は funcmap の全 SP-ID（照合できないかは呼び出し元が crs_count で判断する）。

Exit codes: 0=照合した（過不足の有無によらない）／2=使用法の誤り・ファイルが無い・読めない（stderr にメッセージ）
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "xddp-common" / "scripts"))

import artifact_lint  # noqa: E402


def compare(crs_path: str, funcmap_path: str) -> dict:
    crs = artifact_lint.crs_sp_ids(Path(crs_path).read_text(encoding="utf-8").split("\n"))
    has_table, fm = artifact_lint.funcmap_sp_ids(Path(funcmap_path).read_text(encoding="utf-8").split("\n"))
    return {"ok": True, "crs_count": len(crs), "funcmap_table": has_table, "funcmap_count": len(fm),
            "missing": [i for i in crs if i not in fm], "extra": [i for i in fm if i not in crs]}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="CRS の SP-ID と funcmap の機能ID を照合する",
                                     epilog=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--crs", required=True)
    parser.add_argument("--funcmap", required=True)
    args = parser.parse_args(argv)
    try:
        result = compare(args.crs, args.funcmap)
    except (OSError, UnicodeDecodeError) as e:
        print(f"error: 読めませんでした: {e}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

argparse の使用法の誤りは argparse が終了コード 2 で終わる。

**理由:** 照合を LLM の読み替えに頼らない。2026-12-17 に見本の CRS・funcmap で、`_parse_crs` がリスト項目の SP を2つ拾い、§3 の表の行の ID を拾わないこと、`_spo_find_funcmap_table` と `_spo_col` が「機能ID」列を返すことを確かめた。

### 3.4. `ClaudeCode/.claude/skills/xddp-05-arch/scripts/tests/test_arch_sp_funcmap.py`（追加）

確かめること:

1. `missing`（CRS にだけある）と `extra`（funcmap にだけある）を出現順で返す。一致すれば両方とも空
2. funcmap に「機能ID」列の表が無いとき、`funcmap_table` が false、`missing` が CRS の全 SP-ID
3. CRS に SP が無いとき、`crs_count` が 0
4. ファイルが無いと終了コード 2 で、stderr にメッセージを出す
5. `--help` が終了コード 0 で使い方を出す

SP-ID の読み方そのもの（リスト項目・バッククォート・見本の行）は 3.2 で確かめるので、ここでは繰り返さない。テストの細部は実装時に決める。

### 3.5. `ClaudeCode/.claude/skills/xddp-05-arch/SKILL.md`

**変更前**（L184）:
```
Let `REPO_WARNINGS_MAP` = `{}`（空の辞書。key: repo名 → value: その repo の `WARNINGS` リスト。
```

**変更後:**
```
Let `REPO_WARNINGS_MAP` = `{}`（空の辞書。key: repo名 → value: その repo の `CHECK_NOTES` と `WARNINGS` をつないだリスト。
```

L185-186 は変えない。

**変更前**（L204-216）:
```
1. CRS §2 の SP-ID 一覧を取得する。方法: CRS ファイルを Read して §2 セクション内に絞り、テーブル行（`\|\s*SP-` のパターン — Markdown フォーマッタによる先頭スペース挿入に対応）の第 1 列から識別子を抽出・重複排除する（本文参照・変更履歴等のノイズを排除するため `SP-` プレフィックスを持つセルに限定する）
2. `SPO-{CR}-funcmap.md` の §1 テーブルの機能ID列（1列目）から SP-ID 一覧を取得する（ヘッダ行・区切り行・テンプレートプレースホルダー行（`{機能ID}` を含む行）を除く・重複排除）
3. Let `WARNINGS` = `[]`（この repo についての警告リスト）。2つの ID 集合を比較し、以下のケースで `WARNINGS` に追加する:
   （各ケースの文。変えない）
   `WARNINGS` が空でない場合:
   - その内容を `ADDITIONAL_CONTEXT` として architect agent 呼び出し時に渡す
     （agent タスク記述の `ADDITIONAL_CONTEXT:` フィールドとして追記する）。
   - `REPO_WARNINGS_MAP[repo] = WARNINGS` を設定する（Step B2 で読み出すために永続化する）。
   `WARNINGS` が空の場合は `ADDITIONAL_CONTEXT` を省略し、`REPO_WARNINGS_MAP` には何も追加しない。
```

**変更後:**
```
Let `WARNINGS` = `[]`（この repo についての、architect agent に渡す乖離の警告）、`CHECK_NOTES` = `[]`（照合できなかったことの注記。人にだけ示し、architect agent には渡さない）。
1. Run via Bash: `PY=$(command -v python3 || command -v python) && "$PY" ~/.claude/skills/xddp-05-arch/scripts/arch_sp_funcmap.py --crs {CR_PATH}/03_change-requirements/CRS-{CR}.md --funcmap {CR_PATH}/04_specout/{repo}/SPO-{CR}-funcmap.md`
   → 終了コード 2 なら、`CHECK_NOTES` に「⚠️ SP-ID 照合チェックを実行できませんでした: {stderr}」を入れ、手順3 を飛ばす。
2. stdout の JSON を使う:
   - `crs_count` が 0: `CHECK_NOTES` に「⚠️ CRS から SP 項目を読めないため、SP-ID 照合チェックを行えませんでした」を入れ、手順3 を飛ばす。
   - `funcmap_table` が false: `CHECK_NOTES` に「⚠️ funcmap に「機能ID」列の表が見つかりません」を入れる。手順3 は行う（`missing` が CRS の全 SP-ID なので、下の「funcmap 未収録」の警告になる）。
   - `missing`＝CRS にあって funcmap に無い SP-ID、`extra`＝funcmap にあって CRS に無い SP-ID。
3. 以下のケースで `WARNINGS` に追加する:
   （各ケースの文。変えない）
   `WARNINGS` が空でない場合:
   - その内容を `ADDITIONAL_CONTEXT` として architect agent 呼び出し時に渡す
     （agent タスク記述の `ADDITIONAL_CONTEXT:` フィールドとして追記する）。
   `WARNINGS` が空の場合は `ADDITIONAL_CONTEXT` を省略する。
4. （手順3 を飛ばした場合も行う）`WARNINGS` と `CHECK_NOTES` のどちらかが空でなければ、`REPO_WARNINGS_MAP[repo]` = `CHECK_NOTES` ＋ `WARNINGS` を設定する（Step B2 で読み出すために永続化する）。両方とも空なら何も追加しない。
```

L217-219 の「このチェックの結果に関わらず、…architect agent 呼び出しに進み」は変えない。Step B2 の提示（L410-413）は `REPO_WARNINGS_MAP` の中身をそのまま出すので変えない。

**理由:** 照合をスクリプトにする。`ADDITIONAL_CONTEXT` を受け取った architect agent は、必ず「⚠️ funcmap 未収録 SP 項目: {ID一覧}」の形で記録する（`ClaudeCode/.claude/agents/xddp-architect-agent.md` L54-58・L170-174）。ID の無い注記を渡すと意味の無い行になるため、照合できなかったことは `CHECK_NOTES` として人にだけ示し、agent の約束は変えない。照合できなくても工程は止めない（今の「照合の結果によらず architect agent の呼び出しに進む」と同じ）。

### 3.6. `README.md`

「### 決定的処理スクリプト」の表の、`xddp-04-specout/scripts/specout_macros.py` の行（L250）の後、`xddp-06-design/scripts/chd_sp_coverage.py` の行（L251）の前に足す:

```
| `xddp-05-arch/scripts/arch_sp_funcmap.py` | CRS の SP-ID と funcmap の機能ID の過不足（`missing`・`extra`）の照合。SP-ID は SPO 検査 F1 と同じ関数（`artifact_lint.py` の `crs_sp_ids`・`funcmap_sp_ids`）で読む | `/xddp-05-arch` Step A の SP-ID 照合チェック |
```

`xddp-common/scripts/artifact_lint.py` の行（L242）の呼び出し元の列に、「`crs_sp_ids`・`funcmap_sp_ids` は `arch_sp_funcmap.py` が import する」を足す。

---

## 4. 影響範囲

- 影響するスキル・コマンド: `/xddp-05-arch`（Step A の SP-ID 照合チェック、Step B2 の警告の提示）、`artifact_lint.py --doc-type SPO` を使うすべての経路（SPO の AI レビュー。F1 の判定）
- 影響する工程: 工程4（F1。バッククォートで囲んだ機能ID を拾うようになる）、工程5
- 警告の文: 乖離の警告（「funcmap 未収録」「funcmap 余剰エントリ」）の文と、architect agent に渡す `ADDITIONAL_CONTEXT` の形は変えない。照合できなかったときの注記（`CHECK_NOTES`）を3つ足す。これは Step B2 で人にだけ示し、architect agent には渡さない
- architect agent: 変えない
- 後方互換性: 考慮しない（CLAUDE.md「後方互換性ポリシー」）
- ADR: 足さない。照合する時点・警告で続ける方針（ADR-0001）は変えず、照合のやり方をスクリプトにするだけのため

---

## 5. 確認項目

- [x] スキルの同期（関連する複数スキルがある場合はすべて更新済み）
- [x] `make test` が緑（refcheck と全 unittest。追加したテストを含む）
- [x] refcheck の検査I（消えた見出しへの参照）の warning が出ない（見出しは消さない）
- [x] §1 の見本の CRS・funcmap でスクリプトを実行し、`missing`・`extra` が期待どおりになる
- [ ] `make smoke-full PHASE=05` は挙動に関わる変更のため対象。実行はユーザーが行う
- [x] CLAUDE.md の記述と整合（置き場所・スクリプトの規則）
- [x] 特定ドメイン（Web・業務・組み込み）への偏りがないか（CLAUDE.md「適用ドメインの中立性」参照）

---

## 6. レビュー

AIレビュー結果: [plans/review/PLAN-20261217-arch-spid-check-script-review.md](review/PLAN-20261217-arch-spid-check-script-review.md)

---

## 7. 承認

| 項目 | 内容 |
|---|---|
| 承認者 | ユーザー |
| 承認日 | 2026-12-19 |
| 備考 | 範囲外: 工程6 の `xddp-06-design/scripts/chd_sp_coverage.py` は、CRS の SP-ID を独自の正規表現（`{CR}-SP-\d+-\d+\.\d+`）で読む。工程4・5 と読み方が2通りになるが、本プランでは揃えない。§2 の本文のどこかに出てくる ID をすべて拾うため、本文で触れただけの ID も SP として数える（2026-12-17 に見本の CRS で確かめた）。本プランの実装の後に、別のプランで `crs_sp_ids` に揃える。そのプランで、廃止した SP（spec-writer は「~~廃止~~ (strikethrough)」とだけ書き、形は決まっていない）を網羅の対象にするかも決める。範囲外: architect agent（`ClaudeCode/.claude/agents/xddp-architect-agent.md` L54-58・L170-174）の `ADDITIONAL_CONTEXT` の記録の形は「funcmap 未収録 SP 項目」だけで、「funcmap 余剰エントリ」だけが出たときの書き方が無い。今の SKILL.md も同じ警告を渡しており、本プランで変わらないため直さない |
