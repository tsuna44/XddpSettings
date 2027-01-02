import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import crs_dropped_refs as mod  # noqa: E402

CR = "CR-T"
SP1 = "CR-T-SP-001-001.010"
SP2 = "CR-T-SP-001-001.020"   # 消える
SP3 = "CR-T-SP-001-001.030"
SPX = "CR-T-SP-002-001.010"   # UR-002 ごと消える
UR2 = "CR-T-UR-002"
SR2 = "CR-T-SR-002-001"

CRS_FULL = f"""# CRS

## 1. 概要

## 2. 要求と仕様（USDM）

### ＜機能要求＞

#### CR-T-UR-001 一つめ

- **理由：** r

##### ＜グループ＞

###### CR-T-SR-001-001 下位

- **理由：** r

**＜仕様＞**

- **{SP1}**: a
- **{SP2}**: b
- **{SP3}**: c

#### {UR2} 二つめ

- **理由：** r

##### ＜グループ＞

###### {SR2} 下位

**＜仕様＞**

- **{SPX}**: x

## 3. 補足
"""


def crs_without(*drop_lines):
    text = CRS_FULL
    for d in drop_lines:
        text = "\n".join(ln for ln in text.split("\n") if d not in ln)
    return text


CRS_DROPPED = "\n".join(
    ln for ln in CRS_FULL.split("\n")
    if SP2 not in ln and SPX not in ln and UR2 not in ln and SR2 not in ln)

INDEX = f"""# 変更設計書 インデックス

**版数：** 1.0

## 2. UR別ファイル一覧

| UR ID | UR名 | バッチ | SP数 | ファイル | 該当変更 |
|---|---|---|---|---|---|
| CR-T-UR-001 | 一つめ | - | 2 | [CHD-CR-T-UR-001.md](./CHD-CR-T-UR-001.md) | あり |
| {UR2} | 二つめ | - | 1 | [CHD-CR-T-UR-002.md](./CHD-CR-T-UR-002.md) | あり |

## 3. 変更履歴

| 版数 | 日付 | 変更者 | 変更内容 |
|------|------|--------|----------|
| 1.0 | 2026-12-01 | AI | 初版作成 |
"""

CHD1 = f"""# 変更設計書

**版数：** 1.0

## 1. 変更概要

| 項目 | 内容 |
|------|------|
| 対象範囲 | CR-T-UR-001 |
| 変更ファイル数 | 2 |

## 2. 変更対象ファイル一覧

| # | ファイルパス | 変更種別 | 対応SP番号 |
|---|------------|----------|-----------|
| 1 | a.c | 変更 | {SP1}, {SP2} |
| 2 | b.c | 変更 | {SP2} |

## 3. 詳細設計

### 3.1 {SP1}：一つめ

本文1

---

### 3.2 {SP2}：二つめ

本文2（{SP1} と関係）

#### After 設計

詳細

---

## 4. トレーサビリティマトリクス

| 仕様ID | 仕様名 | 変更ファイル | 変更シンボル | 種別 | 変更の内容 |
|--------|--------|------------|------------|------|-----------|
| {SP1} | 一つめ | a.c | foo | 関数 | 振る舞い |
| {SP2} | 二つめ | a.c | foo | 関数 | 振る舞い |
| {SP2} | 二つめ | b.c | bar | 関数 | 追加 |
| {SP2} | 二つめ | a.c | baz | 関数 | 振る舞い |

### 4.1 一緒に直す候補のうち変更にしなかったもの

| 候補 | 候補の種類 | 起点（変更シンボル） | 判断 | 理由 |
|------|----------|-------------------|------|------|
| c.c::qq | 関数 | bar | 不要 | 使わない |

## 7. 確認項目（テスト観点）

| # | 確認内容 | 確認種別 | 対応SP番号 | 回帰の候補 |
|---|----------|----------|-----------|-----------|
| 1 | 確認1 | 正常系 | {SP1} | - |
| 2 | 確認2 | 正常系 | {SP2} | - |
| 3 | 確認3 | 異常系 | {SP1}, {SP2} | - |

## 8. 気づき・提案メモ

| # | 種別 | 内容 | 対応方針 |
|---|------|------|----------|
| 1 | 懸念 | {SP2} は重い | 保留 |

## 9. 変更履歴

| 版数 | 日付 | 変更者 | 変更内容 |
|------|------|--------|----------|
| 1.0 | 2026-12-01 | AI | 初版作成 |
"""

CHD2 = f"""# 変更設計書

**版数：** 1.0

## 1. 変更概要

| 項目 | 内容 |
|------|------|
| 対象範囲 | {UR2} |
| 変更ファイル数 | 1 |

## 2. 変更対象ファイル一覧

| # | ファイルパス | 変更種別 | 対応SP番号 |
|---|------------|----------|-----------|
| 1 | c.c | 変更 | {SPX} |

## 3. 詳細設計

### 3.1 {SPX}：x

本文

## 4. トレーサビリティマトリクス

| 仕様ID | 仕様名 | 変更ファイル | 変更シンボル | 種別 | 変更の内容 |
|--------|--------|------------|------------|------|-----------|
| {SPX} | x | c.c | qux | 関数 | 追加 |

## 7. 確認項目（テスト観点）

| # | 確認内容 | 確認種別 | 対応SP番号 | 回帰の候補 |
|---|----------|----------|-----------|-----------|
| 1 | 確認x | 正常系 | {SPX} | - |

## 9. 変更履歴

| 版数 | 日付 | 変更者 | 変更内容 |
|------|------|--------|----------|
| 1.0 | 2026-12-01 | AI | 初版作成 |
"""

TM = f"""# トレーサビリティマトリクス

**版数：** 1.0

## 1. SP→実装ファイル 対応表

| SP ID | 仕様名 | SR ID | UR ID | リポジトリ | 変更ファイル | 変更シンボル（関数・構造体・定数等） | テストケース |
|-------|--------|-------|-------|-----------|------------|--------------------------------------|------------|
| {SP1} | 一つめ | CR-T-SR-001-001 | CR-T-UR-001 | repoA | a.c | foo | TC-001, TC-002, TC-003 |
| {SP2} | 二つめ | CR-T-SR-001-001 | CR-T-UR-001 | repoA | b.c | bar | TC-002 |
| {SPX} | x | {SR2} | {UR2} | repoA | c.c | qux | TC-005 |

## 2. SP間修正ファイル衝突チェック（CR内）

| ファイルパス | 修正SP一覧 | 衝突リスク | 備考 |
|------------|----------|----------|------|
| a.c | {SP1}, {SP2} | ⚠️ 要確認 | - |

## 3. SR完了確認

| SR ID | SR名 | 対応SP数 | 実装ファイル有無 | 状態 |
|-------|------|---------|--------------|------|
| CR-T-SR-001-001 | 下位 | 2 | ✅ あり | ✅ 実装済み |
| {SR2} | 下位 | 1 | ✅ あり | ✅ 実装済み |

## 4. 変更履歴

| 版数 | 日付 | 変更内容 |
|------|------|----------|
| 1.0 | 2026-12-01 | 初版作成 |
"""

TSP = f"""# テスト仕様書

**版数：** 1.0

## 3. テストケース一覧

### 3.1 正常系

| TC番号 | テスト項目 | 対応確認項目 | 前提条件 | 操作・入力 | 期待結果 | 自動化 | 実施者 |
|--------|-----------|------------|----------|-----------|---------|--------|-------|
| TC-001 | t1 | CHD-CR-T-UR-001.md #1 | - | - | - | ○ | AI |
| TC-002 | t2 | CHD-CR-T-UR-001.md #2 | - | - | - | ○ | AI |
| TC-003 | t3 | CHD-CR-T-UR-001.md #3 | - | - | - | ○ | AI |
| TC-004 | t4 | CHD-CR-T-UR-001.md #1, CHD-CR-T-UR-001.md #2 | - | - | - | ○ | AI |
| TC-005 | t5 | CHD-CR-T-UR-002.md #1 | - | - | - | ○ | AI |
| TC-006 | t6 | CHD-CR-T-UR-001.md #9 | - | - | - | ○ | AI |
| TC-007 | t7 | CHD-CR-T-UR-001.md #8 | - | - | - | ○ | AI |

### 3.5 要求書のテスト要求

| TC番号 | テスト項目 | 対応するテスト要求 | 確認環境 | 前提条件 | 操作・入力 | 期待結果 | 自動化 | 実施者 |
|--------|-----------|------------------|---------|----------|-----------|---------|--------|-------|
| TC-501 | r | REQ 4.2 | - | - | - | - | ○ | AI |

## 4. 網羅性マトリックス

### 4.1 SP網羅マトリックス（SP × TC）

| SP番号 | SP概要 | TC-001 | TC-002 | TC-003 | TC-004 | TC-005 | TC-006 | TC-007 | 網羅状況 |
|--------|--------|:------:|:------:|:------:|:------:|:------:|:------:|:------:|---------|
| {SP1} | a | ○ | | ○ | ○ | | | ○ | ✅ 4件 |
| {SP2} | b | | ○ | | ○ | | ○ | ○ | ✅ 4件 |
| {SP3} | c | | ○ | | | | | | ✅ 1件 |
| {SPX} | x | | | | | ○ | | | ✅ 1件 |

**サマリ**

| 項目 | 値 |
|------|-----|
| SP総数 | 4 |
| カバー済みSP | 4（✅） |
| 未カバーSP | 0（❌） |
| SP網羅率 | 100% |

### 4.3 組み合わせテストマトリックス（変数 × 値）

| # | A | 期待結果 | 対応TC |
|---|:-:|---------|--------|
| 1 | x | ok | TC-002 |
| 2 | y | ok | TC-001, TC-005 |

## 6. 変更履歴

| 版数 | 日付 | 変更者 | 変更内容 |
|------|------|--------|----------|
| 1.0 | 2026-12-01 | AI | 初版作成 |
"""

DSN = f"""# 実装方式検討メモ

{SPX} は方式Aで実現する。
"""


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cp = Path(self.tmp.name) / CR
        self.w("03_change-requirements/CRS-CR-T.md", CRS_DROPPED)
        self.w("03_change-requirements/TM-CR-T.md", TM)
        self.w("06_design/repoA/CHD-CR-T.md", INDEX)
        self.w("06_design/repoA/CHD-CR-T-UR-001.md", CHD1)
        self.w("06_design/repoA/CHD-CR-T-UR-002.md", CHD2)
        self.w("09_test-spec/repoA/TSP-CR-T.md", TSP)
        self.w("05_architecture/repoA/DSN-CR-T.md", DSN)

    def tearDown(self):
        self.tmp.cleanup()

    def w(self, rel, text):
        p = self.cp / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def r(self, rel):
        return (self.cp / rel).read_text(encoding="utf-8")

    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = mod.main(list(argv))
        self.last_err = err.getvalue()
        return code, (json.loads(out.getvalue()) if out.getvalue().strip() else None)

    def scan(self, repos="repoA"):
        code, out = self.run_cli("scan", "--cr-path", str(self.cp), "--cr", CR, "--repos", repos)
        self.assertEqual(code, 0, self.last_err)
        return out

    def apply(self, ids, *extra, repos="repoA"):
        code, out = self.run_cli("apply", "--cr-path", str(self.cp), "--cr", CR, "--repos", repos,
                                 "--ids", ",".join(ids), "--today", "2026-12-20", *extra)
        self.assertEqual(code, 0, self.last_err)
        return out

    def action(self, out, file_suffix, location):
        for a in out["actions"]:
            if a["file"].endswith(file_suffix) and a["location"] == location:
                return a
        self.fail(f"action not found: {file_suffix} {location}: "
                  + json.dumps([(a['file'], a['location'], a['kind']) for a in out['actions']], ensure_ascii=False))


class ScanTestCase(Base):
    def test_dropped_ids(self):
        out = self.scan()
        self.assertEqual(out["dropped_ids"], sorted([SP2, SPX, UR2, SR2]))

    def test_chd_classification(self):
        out = self.scan()
        f1 = "CHD-CR-T-UR-001.md"
        self.assertEqual(self.action(out, f1, "§2 #1")["kind"], "remove-id")
        self.assertEqual(self.action(out, f1, "§2 #2")["kind"], "delete")
        self.assertEqual(self.action(out, f1, f"§3 {SP2}")["kind"], "delete")
        self.assertEqual(self.action(out, f1, f"§4 {SP2} b.c bar")["kind"], "delete")
        self.assertEqual(self.action(out, f1, "§7 #2")["kind"], "delete")
        self.assertEqual(self.action(out, f1, "§7 #3")["kind"], "shared")
        self.assertEqual(self.action(out, f1, "§4.1 起点 bar")["kind"], "mention")
        self.assertEqual(self.action(out, "CHD-CR-T-UR-002.md", "file")["kind"], "delete-file")

    def test_mentions_and_dsn(self):
        out = self.scan()
        kinds = {(a["file"], a["kind"]) for a in out["actions"]}
        self.assertIn(("05_architecture/repoA/DSN-CR-T.md", "mention"), kinds)
        # §8 の言及は mention、§3.1 の本文は残る SP だけなので出ない
        m = [a for a in out["actions"] if a["file"].endswith("UR-001.md") and a["kind"] == "mention"]
        self.assertTrue(any("重い" in a["line"] for a in m))

    def test_tsp_classification(self):
        out = self.scan()
        t = "TSP-CR-T.md"
        self.assertEqual(self.action(out, t, "§3 TC-002")["kind"], "delete")
        self.assertEqual(self.action(out, t, "§3 TC-004")["kind"], "shared")
        self.assertEqual(self.action(out, t, "§3 TC-005")["kind"], "delete")
        self.assertEqual(self.action(out, t, "§3 TC-006")["kind"], "delete")   # 指す行が無く、SP2 だけを覆う
        self.assertEqual(self.action(out, t, "§3 TC-007")["kind"], "mention")  # 指す行が無く、残る SP も覆う
        self.assertEqual(self.action(out, t, f"§4.1 {SP2}")["kind"], "delete")
        locs = {a["location"] for a in out["actions"] if a["file"].endswith(t)}
        self.assertNotIn("§3 TC-001", locs)
        self.assertNotIn("§3 TC-003", locs)

    def test_tm_classification(self):
        out = self.scan()
        tm = "TM-CR-T.md"
        kinds = {a["location"].split(" ")[0] + " " + a["location"].split(" ")[1]: a["kind"]
                 for a in out["actions"] if a["file"].endswith(tm)}
        self.assertEqual(kinds[f"§1 {SP2}"], "delete")
        self.assertEqual(kinds["§2 a.c"], "delete")   # 残る SP が1つになる
        self.assertEqual(kinds[f"§3 {SR2}"], "delete")

    def test_code_targets(self):
        out = self.scan()
        ct = {(t["file"], t["symbol"], t["sp_id"]): t for t in out["code_targets"]}
        self.assertEqual(ct[("a.c", "foo", SP2)]["class"], "shared")
        self.assertEqual(ct[("b.c", "bar", SP2)]["class"], "revert")
        self.assertFalse(ct[("b.c", "bar", SP2)]["same_file"])
        self.assertEqual(ct[("a.c", "baz", SP2)]["class"], "revert")
        self.assertTrue(ct[("a.c", "baz", SP2)]["same_file"])
        self.assertEqual(ct[("c.c", "qux", SPX)]["class"], "revert")   # 消えるファイルの §4 の行も対象

    def test_scan_writes_nothing(self):
        before = self.r("06_design/repoA/CHD-CR-T-UR-001.md")
        self.scan()
        self.assertEqual(before, self.r("06_design/repoA/CHD-CR-T-UR-001.md"))
        self.assertFalse((self.cp / mod.RECORD_DIR).exists())

    def test_nothing_dropped(self):
        self.w("03_change-requirements/CRS-CR-T.md", CRS_FULL)
        out = self.scan()
        self.assertEqual(out["dropped_ids"], [])
        self.assertEqual(out["actions"], [])

    def test_missing_repo_skipped_and_cross(self):
        self.w("09_test-spec/cross/TSP-CR-T-cross.md", f"# x\n\n{SPX} の結合\n")
        self.w("06_design/cross/CHD-CR-T-cross.md", f"# x\n\n{SP2} の I/F\n")
        out = self.scan(repos="repoA,repoB,cross")
        files = {a["file"] for a in out["actions"]}
        self.assertIn("09_test-spec/cross/TSP-CR-T-cross.md", files)
        self.assertIn("06_design/cross/CHD-CR-T-cross.md", files)
        self.assertFalse(any("repoB" in f for f in files))


class GuardTestCase(Base):
    def _expect_guard(self):
        for sub in (["scan"], ["apply", "--ids", SP2, "--today", "2026-12-20"]):
            code, out = self.run_cli(sub[0], "--cr-path", str(self.cp), "--cr", CR, "--repos", "repoA", *sub[1:])
            self.assertEqual(code, 1)
            self.assertIsNone(out)
            self.assertTrue(self.last_err)
        self.assertEqual(CHD1, self.r("06_design/repoA/CHD-CR-T-UR-001.md"))
        self.assertFalse((self.cp / mod.RECORD_DIR).exists())

    def test_cr_missing(self):
        self.w("03_change-requirements/CRS-CR-T.md", CRS_DROPPED + "\n- **SP-009-001.010**: z\n")
        self._expect_guard()

    def test_sp_item_outside_section2_is_dropped(self):
        self.w("03_change-requirements/CRS-CR-T.md", CRS_DROPPED + f"\n## 6. 気づき\n\n- **{SP2}**: 外\n")
        self.assertIn(SP2, self.scan()["dropped_ids"])

    def test_no_sp(self):
        self.w("03_change-requirements/CRS-CR-T.md", "# CRS\n\n## 2. USDM\n\n#### CR-T-UR-001 a\n")
        self._expect_guard()

    def test_no_section2(self):
        self.w("03_change-requirements/CRS-CR-T.md", "# CRS\n\n- **CR-T-SP-001-001.010**: a\n")
        self._expect_guard()

    def test_no_crs(self):
        (self.cp / "03_change-requirements/CRS-CR-T.md").unlink()
        self._expect_guard()

    def test_usage_error(self):
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as cm:
                mod.main(["scan", "--cr", CR])
        self.assertEqual(cm.exception.code, 2)


class ApplyTestCase(Base):
    ALL = [SP2, SPX, UR2, SR2]

    def test_apply_all(self):
        out = self.apply(self.ALL)
        self.assertEqual(out["deleted_files"], ["06_design/repoA/CHD-CR-T-UR-002.md"])
        self.assertFalse((self.cp / "06_design/repoA/CHD-CR-T-UR-002.md").exists())
        chd = self.r("06_design/repoA/CHD-CR-T-UR-001.md")
        self.assertNotIn(f"### 3.2 {SP2}", chd)
        self.assertNotIn("\n詳細\n", chd)
        self.assertIn(f"### 3.1 {SP1}", chd)
        self.assertIn(f"| 1 | a.c | 変更 | {SP1} |", chd)
        self.assertNotIn("| 2 | b.c |", chd)
        self.assertIn("| 変更ファイル数 | 1 |", chd)
        self.assertNotIn("| 2 | 確認2 |", chd)
        self.assertIn(f"| 3 | 確認3 | 異常系 | {SP1}, {SP2} |", chd)   # shared は決定が無ければ残す
        self.assertIn("c.c::qq", chd)                                    # §4.1 は消さない
        self.assertIn("| 1.1 | 2026-12-20 | AI | CRS から消えた", chd)
        self.assertIn("**版数：** 1.1", chd)
        idx = self.r("06_design/repoA/CHD-CR-T.md")
        self.assertNotIn(UR2, idx.split("## 3.")[0])
        self.assertIn("| CR-T-UR-001 | 一つめ | - | 1 |", idx)           # SP数を数え直す
        self.assertIn("| 1.1 | 2026-12-20 |", idx)

    def test_apply_tsp(self):
        out = self.apply(self.ALL)
        tsp = self.r("09_test-spec/repoA/TSP-CR-T.md")
        for tc in ("TC-002", "TC-005", "TC-006"):
            self.assertNotIn(f"| {tc} |", tsp)
            self.assertNotIn(f"| {tc} |", tsp.split("### 4.1")[1].split("**サマリ**")[0])
        self.assertIn("| TC-004 |", tsp)      # shared は残す
        self.assertIn("| TC-007 |", tsp)      # mention
        self.assertIn("| TC-501 |", tsp)      # §3.5 は対象外
        sec41 = tsp.split("### 4.1")[1].split("**サマリ**")[0]
        self.assertIn("| TC-001 | TC-003 | TC-004 | TC-007 | 網羅状況 |", sec41)
        self.assertNotIn(SP2, sec41)
        self.assertIn(f"| {SP3} | c |  |  |  |  | ❌ 未カバー |", sec41)
        self.assertEqual(out["newly_uncovered_sps"], [SP3])
        summary = tsp.split("**サマリ**")[1].split("###")[0]
        self.assertIn("| SP総数 | 2 |", summary)
        self.assertIn("| カバー済みSP | 1（✅） |", summary)
        self.assertIn("| 未カバーSP | 1（❌） |", summary)
        self.assertIn("| SP網羅率 | 50% |", summary)
        sec43 = tsp.split("### 4.3")[1].split("## 6.")[0]
        self.assertIn("| 1 | x | ok | ❌ 未作成 |", sec43)
        self.assertIn("| 2 | y | ok | TC-001 |", sec43)
        self.assertIn("| 1.1 | 2026-12-20 | AI |", tsp)

    def test_apply_tm(self):
        self.apply(self.ALL)
        tm = self.r("03_change-requirements/TM-CR-T.md")
        self.assertNotIn(f"| {SP2} |", tm)
        self.assertNotIn(f"| {SPX} |", tm)
        self.assertIn("| TC-001, TC-003 |", tm)
        self.assertNotIn("| a.c |", tm.split("## 2.")[1].split("## 3.")[0])
        self.assertIn("| CR-T-SR-001-001 | 下位 | 1 |", tm)
        self.assertNotIn(f"| {SR2} |", tm)
        self.assertIn("| 1.1 | 2026-12-20 | CRS から消えた", tm)

    def test_apply_tm_repo_prefixed(self):
        """同じ番号の TC が複数の repo にあっても、消した TSP の分だけが repo 名ごと外れる。"""
        self.w("03_change-requirements/TM-CR-T.md", TM.replace(
            "TC-001, TC-002, TC-003 |", "repoA/TC-001, repoA/TC-002, repoB/TC-002, cross/TC-002 |"))
        self.apply(self.ALL)
        self.assertIn("| repoA/TC-001, repoB/TC-002, cross/TC-002 |", self.r("03_change-requirements/TM-CR-T.md"))

    def test_apply_tm_repo_prefixed_file(self):
        """「2.」のファイルパスに repo 名が付いていても、結果は付いていないときと同じ。"""
        for ids in (self.ALL, [SPX]):
            got = []
            for label in ("a.c", "repoA: a.c"):
                self.setUp()
                self.w("03_change-requirements/TM-CR-T.md", TM.replace(f"| a.c | {SP1}, {SP2} |", f"| {label} | {SP1}, {SP2} |"))
                self.apply(ids)
                tm = self.r("03_change-requirements/TM-CR-T.md")
                self.assertEqual(f"| {label} | {SP1}, {SP2} |" in tm, SP2 not in ids)
                got.append(tm.replace(f"| {label} | {SP1}", f"| a.c | {SP1}"))
            self.assertEqual(got[0], got[1])

    def test_remove_repo_tc(self):
        f = mod.remove_repo_tc
        deleted = {"a": ["TC-002"], "cross": ["TC-001"]}
        self.assertEqual(f("a/TC-001, a/TC-002, b/TC-002, cross/TC-001, cross/TC-002", "a", deleted),
                         "a/TC-001, b/TC-002, cross/TC-002")
        self.assertEqual(f("TC-001, TC-002, TC-0020", "a", deleted), "TC-001, TC-0020")
        self.assertEqual(f("TC-001/TC-002", "a", deleted), "TC-001")
        self.assertEqual(f("TC-002", "b", deleted), "TC-002")
        self.assertEqual(f("a/TC-002", "b", deleted), "")
        self.assertEqual(f("-", "a", deleted), "-")

    def test_backup_before_rewrite(self):
        out = self.apply(self.ALL)
        b = self.cp / out["backup"]
        self.assertEqual(out["backup"], "03_change-requirements/work/crs-deletions/2026-12-20-1")
        self.assertEqual((b / "06_design/repoA/CHD-CR-T-UR-001.md").read_text(encoding="utf-8"), CHD1)
        self.assertEqual((b / "06_design/repoA/CHD-CR-T-UR-002.md").read_text(encoding="utf-8"), CHD2)
        self.assertEqual((b / "09_test-spec/repoA/TSP-CR-T.md").read_text(encoding="utf-8"), TSP)

    def test_idempotent(self):
        self.apply(self.ALL)
        snap = {p: p.read_text(encoding="utf-8") for p in self.cp.rglob("*.md")}
        out = self.apply(self.ALL)
        self.assertIsNone(out["backup"])
        self.assertEqual(out["changed_files"], [])
        self.assertEqual(snap, {p: p.read_text(encoding="utf-8") for p in self.cp.rglob("*.md")})
        self.assertFalse((self.cp / mod.RECORD_DIR / "2026-12-20-2").exists())

    def test_after_apply_only_mention_and_kept_remain(self):
        self.apply(self.ALL)
        out = self.scan()
        self.assertEqual({a["kind"] for a in out["actions"]}, {"mention", "kept"})

    def test_kept_recorded_and_reused(self):
        out = self.apply(self.ALL)
        self.assertTrue(any(k["location"] == "§7 #3" for k in out["kept"]))
        kept = json.loads((self.cp / mod.RECORD_DIR / "kept.json").read_text(encoding="utf-8"))
        self.assertTrue(any(k["location"] == "§3 TC-004" for k in kept))
        s = self.scan()
        self.assertEqual(self.action(s, "CHD-CR-T-UR-001.md", "§7 #3")["kind"], "kept")

    def test_shared_remove_id_decision(self):
        s = self.scan()
        k7 = self.action(s, "CHD-CR-T-UR-001.md", "§7 #3")["key"]
        ktc = self.action(s, "TSP-CR-T.md", "§3 TC-004")["key"]
        dec = Path(self.tmp.name) / "dec.json"
        dec.write_text(json.dumps({"places": {k7: "remove-id", ktc: "remove-id"}}), encoding="utf-8")
        out = self.apply(self.ALL, "--decisions", str(dec))
        self.assertEqual(out["kept"], [])
        chd = self.r("06_design/repoA/CHD-CR-T-UR-001.md")
        self.assertIn(f"| 3 | 確認3 | 異常系 | {SP1} | - |", chd)
        tsp = self.r("09_test-spec/repoA/TSP-CR-T.md")
        self.assertIn("| TC-004 | t4 | CHD-CR-T-UR-001.md #1 |", tsp)

    def test_apply_only_listed_ids(self):
        out = self.apply([SP2])
        self.assertEqual(out["applied_ids"], [SP2])
        self.assertTrue((self.cp / "06_design/repoA/CHD-CR-T-UR-002.md").exists())
        tm = self.r("03_change-requirements/TM-CR-T.md")
        self.assertIn(f"| {SPX} |", tm)
        self.assertIn(f"| {SR2} |", tm)
        tsp = self.r("09_test-spec/repoA/TSP-CR-T.md")
        self.assertIn("| TC-005 |", tsp)
        self.assertNotIn("| TC-002 |", tsp)


class RecordsTestCase(Base):
    ALL = [SP2, SPX, UR2, SR2]

    def _records(self):
        return json.loads((self.cp / mod.RECORD_DIR / "code-targets.json").read_text(encoding="utf-8"))

    def test_code_targets_not_recorded_without_flag(self):
        out = self.apply(self.ALL)
        self.assertEqual(out["recorded_code_targets"], [])
        self.assertFalse((self.cp / mod.RECORD_DIR / "code-targets.json").exists())

    def test_code_targets_recorded_and_pending_carried(self):
        s = self.scan()
        k_baz = next(t["key"] for t in s["code_targets"] if t["symbol"] == "baz")
        k_foo = next(t["key"] for t in s["code_targets"] if t["symbol"] == "foo")
        dec = Path(self.tmp.name) / "dec.json"
        dec.write_text(json.dumps({"code": {k_baz: "human", k_foo: "rewrite"}}), encoding="utf-8")
        out = self.apply(self.ALL, "--code-started", "--decisions", str(dec))
        recs = {r["symbol"]: r for r in out["recorded_code_targets"]}
        self.assertEqual(recs["bar"]["decision"], "revert")
        self.assertEqual(recs["bar"]["state"], "pending")
        self.assertEqual(recs["baz"]["state"], "human")
        self.assertEqual(recs["foo"]["decision"], "rewrite")
        self.assertEqual(recs["qux"]["repo"], "repoA")
        # 2回目の scan: 記録の pending が持ち越される（§4 の行はもう無い）
        s2 = self.scan()
        self.assertEqual(s2["code_targets"], [])
        self.assertEqual({t["symbol"] for t in s2["pending_code_targets"]}, {"bar", "foo", "qux"})
        code, r = self.run_cli("revert-done", "--cr-path", str(self.cp), "--repo", "repoA",
                               "--target-ids", recs["bar"]["id"], "--state", "done", "--today", "2026-12-21")
        self.assertEqual(code, 0)
        self.assertEqual(r["updated"], [recs["bar"]["id"]])
        states = {x["symbol"]: x["state"] for x in self._records()}
        self.assertEqual(states["bar"], "done")
        s3 = self.scan()
        self.assertEqual({t["symbol"] for t in s3["pending_code_targets"]}, {"foo", "qux"})

    def test_revert_done_wrong_repo(self):
        self.apply(self.ALL, "--code-started")
        ids = [r["id"] for r in self._records()]
        code, r = self.run_cli("revert-done", "--cr-path", str(self.cp), "--repo", "repoB",
                               "--target-ids", ids[0], "--state", "done", "--today", "2026-12-21")
        self.assertEqual(r["updated"], [])
        self.assertEqual(r["not_found"], [ids[0]])

    def test_defer_and_undefer(self):
        code, r = self.run_cli("defer", "--cr-path", str(self.cp), "--ids", f"{SPX},{UR2},{SR2}",
                               "--step", "6b", "--today", "2026-12-20")
        self.assertEqual(code, 0)
        s = self.scan()
        self.assertTrue(self.action(s, "CHD-CR-T-UR-002.md", "file")["deferred"])
        self.assertFalse(self.action(s, "CHD-CR-T-UR-001.md", "§2 #2")["deferred"])
        out = self.apply([SP2])
        self.assertEqual(out["undeferred_ids"], [])
        deferred = json.loads((self.cp / mod.RECORD_DIR / "deferred.json").read_text(encoding="utf-8"))
        self.assertEqual({d["id"] for d in deferred}, {SPX, UR2, SR2})
        self.assertTrue((self.cp / "06_design/repoA/CHD-CR-T-UR-002.md").exists())
        out = self.apply([SPX, UR2, SR2])
        self.assertEqual(out["undeferred_ids"], sorted([SPX, UR2, SR2]))
        deferred = json.loads((self.cp / mod.RECORD_DIR / "deferred.json").read_text(encoding="utf-8"))
        self.assertEqual(deferred, [])


class HelperTestCase(unittest.TestCase):
    def test_remove_ids(self):
        rx = mod.id_re(CR)
        self.assertEqual(mod.remove_ids(f"{SP1}, {SP2}", {SP2}, rx), SP1)
        self.assertEqual(mod.remove_ids(f"{SP2}、{SP1}", {SP2}, rx), SP1)
        self.assertEqual(mod.remove_ids(f"`{SP1}`, `{SP2}`", {SP2}, rx), f"`{SP1}`")

    def test_id_re_no_prefix_confusion(self):
        rx = mod.id_re(CR)
        self.assertEqual(mod.ids_in("CR-T-SP-001-001.0100 と CR-TX-SP-001-001.010", rx),
                         ["CR-T-SP-001-001.0100"])

    def test_bump_version(self):
        self.assertEqual(mod.bump_version("1.0"), "1.1")
        self.assertEqual(mod.bump_version("1.9"), "2.0")
        self.assertIsNone(mod.bump_version("x"))



class NoReferenceTcTest(Base):
    """対応確認項目が「—」の TC は、§4.1 の SP がすべて消えたときだけ消す。"""

    def setUp(self):
        super().setUp()
        text = TSP.replace("CHD-CR-T-UR-001.md #9", "—").replace("CHD-CR-T-UR-001.md #8", "—")
        self.w("09_test-spec/repoA/TSP-CR-T.md", text)

    def test_deleted_only_when_all_sps_are_gone(self):
        places = {a["location"]: a["kind"] for a in self.scan()["actions"]}
        self.assertEqual(places.get("§3 TC-006"), "delete")     # SP2 だけ
        self.assertEqual(places.get("§3 TC-007"), "mention")    # SP1 は残る
        self.apply([SP2])
        text = self.r("09_test-spec/repoA/TSP-CR-T.md")
        self.assertNotIn("TC-006", text)
        self.assertIn("| TC-007 | t7 | — |", text)

    def test_kept_when_sp_is_not_covered_in_matrix(self):
        self.w("09_test-spec/repoA/TSP-CR-T.md", self.r("09_test-spec/repoA/TSP-CR-T.md").replace(
            "| TC-007 | t7", "| TC-008 | t8 | — | - | - | - | ○ | AI |\n| TC-007 | t7"))
        self.assertNotIn("§3 TC-008", {a["location"] for a in self.scan()["actions"]})


if __name__ == "__main__":
    unittest.main()
