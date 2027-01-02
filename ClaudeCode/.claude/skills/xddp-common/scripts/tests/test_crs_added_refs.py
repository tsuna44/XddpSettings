import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import crs_added_refs as mod  # noqa: E402

CR = "CR-T"
UR1, UR2 = "CR-T-UR-001", "CR-T-UR-002"
SR1, SR2 = "CR-T-SR-001-001", "CR-T-SR-002-001"
SP1 = "CR-T-SP-001-001.010"   # CHD にある（変更あり）
SP2 = "CR-T-SP-001-001.020"   # 足した
SP3 = "CR-T-SP-001-001.030"   # CHD に `-` の行だけ
SPX = "CR-T-SP-002-001.010"   # 足した UR の SP

CRS = f"""# CRS

## 2. 要求と仕様（USDM）

### ＜機能要求＞

#### {UR1} 一つめ

- **理由：** r

##### ＜グループ＞

###### {SR1} 下位

- **理由：** r

**＜仕様＞**

- **{SP1}**: a
- **{SP2}**: b
- **{SP3}**: c

#### {UR2} 二つめ

- **理由：** r

##### ＜グループ＞

###### {SR2} 下位２

**＜仕様＞**

- **{SPX}**: x

## 3. 補足
"""


def index(rows):
    body = "\n".join(rows)
    return f"""# 変更設計書 インデックス

**版数：** 1.0

## 2. UR別ファイル一覧

| UR ID | UR名 | バッチ | SP数 | ファイル | 該当変更 |
|---|---|---|---|---|---|
{body}

## 3. 変更履歴

| 版数 | 日付 | 変更者 | 変更内容 |
|------|------|--------|----------|
| 1.0 | 2026-12-01 | AI | 初版作成 |
"""


def idx_row(ur, name, batch="-", n=1, change="あり"):
    return f"| {ur} | 名 | {batch} | {n} | [{name}](./{name}) | {change} |"


def chd(scope, sections, rows):
    sec3 = "\n\n".join(f"### 3.{k} {sp}：名\n\n本文" for k, sp in enumerate(sections, 1))
    sec4 = "\n".join(f"| {sp} | 名 | {f} | {s} | 関数 | 振る舞い |" for sp, f, s in rows)
    return f"""# 変更設計書

**版数：** 1.0

## 1. 変更概要

| 項目 | 内容 |
|------|------|
| 対象範囲 | {scope} |

## 3. 詳細設計

{sec3}

## 4. トレーサビリティマトリクス

| 仕様ID | 仕様名 | 変更ファイル | 変更シンボル | 種別 | 変更の内容 |
|--------|--------|------------|------------|------|-----------|
{sec4}

## 9. 変更履歴

| 版数 | 日付 | 変更者 | 変更内容 |
|------|------|--------|----------|
| 1.0 | 2026-12-01 | AI | 初版作成 |
"""


CHD_A = chd(UR1, [SP1, SP3], [(SP1, "a.c", "foo"), (SP3, "-", "-")])

TSP = f"""# テスト仕様書

**版数：** 1.0

## 4. 網羅性マトリックス

### 4.1 SP網羅マトリックス（SP × TC）

| SP番号 | SP概要 | TC-001 | 網羅状況 |
|--------|--------|:------:|---------|
| {SP1} | a | ○ | ✅ 1件 |

## 6. 変更履歴

| 版数 | 日付 | 変更者 | 変更内容 |
|------|------|--------|----------|
| 1.0 | 2026-12-01 | AI | 初版作成 |
"""

TM = f"""# トレーサビリティマトリクス

**版数：** 1.0

## 1. SP→実装ファイル 対応表

| SP ID | 仕様名 | SR ID | UR ID | リポジトリ | 変更ファイル | 変更シンボル（関数・構造体・定数等） | テストケース |
|-------|--------|-------|-------|-----------|------------|--------------------------------------|------------|
| {SP1} | a | {SR1} | {UR1} | repoA | a.c | foo | TC-001 |
| {SP2} | b | {SR1} | {UR1} | - | - | - | - |
| {SP3} | c | {SR1} | {UR1} | - | - | - | - |

## 2. SP間修正ファイル衝突チェック（CR内）

| ファイルパス | 修正SP一覧 | 衝突リスク | 備考 |
|------------|----------|----------|------|
| （なし） | 衝突なし（全SPが異なるファイルを修正） | — | — |

## 3. SR完了確認

| SR ID | SR名 | 対応SP数 | 実装ファイル有無 | 状態 |
|-------|------|---------|--------------|------|
| {SR1} | 下位 | 3 | ✅ あり | ⚠️ 未実装 |

## 4. 変更履歴

| 版数 | 日付 | 変更内容 |
|------|------|----------|
| 1.0 | 2026-12-01 | 初版作成 |
"""


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cp = Path(self.tmp.name) / CR
        self.w("03_change-requirements/CRS-CR-T.md", CRS)
        self.w("06_design/repoA/CHD-CR-T.md", index([idx_row(UR1, "CHD-CR-T-UR-001.md", n=2)]))
        self.w("06_design/repoA/CHD-CR-T-UR-001.md", CHD_A)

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

    def scan(self, repos="repoA", max_sp=10, hints=None):
        argv = ["scan", "--cr-path", str(self.cp), "--cr", CR, "--repos", repos, "--max-sp-per-file", str(max_sp)]
        if hints is not None:
            p = Path(self.tmp.name) / "hints.json"
            p.write_text(json.dumps(hints), encoding="utf-8")
            argv += ["--hints", str(p)]
        code, out = self.run_cli(*argv)
        self.assertEqual(code, 0, self.last_err)
        return out

    def chd_of(self, out, sp):
        hit = [x for x in out["chd"] if x["sp_id"] == sp]
        return hit[0] if hit else None

    def add_repo_b(self, rows, sections=None, name="CHD-CR-T-UR-001.md", ur=UR1):
        self.w("06_design/repoB/CHD-CR-T.md", index([idx_row(ur, name)]))
        self.w(f"06_design/repoB/{name}", chd(ur, sections or [], rows))


class ScanGuardTest(Base):
    def test_orphan_stops_with_reason(self):
        self.w("03_change-requirements/CRS-CR-T.md",
               CRS.replace(f"#### {UR1}", f"- **{CR}-SP-001-001.040**: 早い\n\n#### {UR1}"))
        code, out = self.run_cli("scan", "--cr-path", str(self.cp), "--cr", CR, "--repos", "repoA",
                                 "--max-sp-per-file", "10")
        self.assertEqual((code, out), (1, None))
        self.assertIn(f"{CR}-SP-001-001.040", self.last_err)
        self.assertIn(f"番号に合う親 {SR1} は CRS にあります", self.last_err)


class ScanChdTest(Base):
    def test_lists_added_sp_not_dash_row(self):
        out = self.scan()
        ids = [x["sp_id"] for x in out["chd"]]
        self.assertIn(SP2, ids)
        self.assertNotIn(SP3, ids)   # `-` の行がある
        self.assertNotIn(SP1, ids)

    def test_existing_ur_one_repo_backfill(self):
        x = self.chd_of(self.scan(), SP2)
        self.assertFalse(x["new_ur"])
        self.assertEqual(x["repo_candidates"], ["repoA"])
        self.assertEqual(x["targets"], [{"repo": "repoA", "file": "06_design/repoA/CHD-CR-T-UR-001.md",
                                         "mode": "backfill", "source_files": []}])

    def test_new_ur_all_indexed_repos(self):
        self.add_repo_b([(SP1, "-", "-")])
        x = self.chd_of(self.scan("repoA,repoB"), SPX)
        self.assertTrue(x["new_ur"])
        self.assertEqual(x["repo_candidates"], ["repoA", "repoB"])
        self.assertEqual([t["mode"] for t in x["targets"]], ["new-ur", "new-ur"])
        self.assertEqual(x["targets"][1]["file"], "06_design/repoB/CHD-CR-T-UR-002.md")

    def test_new_ur_hint_source_in_hint_repo(self):
        self.add_repo_b([(SP1, "-", "-")])
        x = self.chd_of(self.scan("repoA,repoB", hints={SPX: [{"repo": "repoA", "file": "CHD-CR-T-UR-001.md",
                                                                "section": "§3.1"}]}), SPX)
        a = [t for t in x["targets"] if t["repo"] == "repoA"][0]
        b = [t for t in x["targets"] if t["repo"] == "repoB"][0]
        self.assertEqual(a["source_files"], ["06_design/repoA/CHD-CR-T-UR-001.md"])
        self.assertEqual(b["source_files"], [])

    def test_not_needed_excluded(self):
        code, _ = self.run_cli("mark", "--cr-path", str(self.cp), "--sp-ids", SP2, "--as", "not-needed",
                               "--step", "6b", "--today", "2026-12-20")
        self.assertEqual(code, 0)
        self.assertIsNone(self.chd_of(self.scan(), SP2))

    def test_deferred_flag(self):
        self.run_cli("mark", "--cr-path", str(self.cp), "--sp-ids", SP2, "--as", "deferred",
                     "--step", "7", "--today", "2026-12-20")
        self.assertTrue(self.chd_of(self.scan(), SP2)["deferred"])

    def test_no_index_empty(self):
        (self.cp / "06_design/repoA/CHD-CR-T.md").unlink()
        self.assertEqual(self.scan()["chd"], [])

    def test_two_repos_ambiguous(self):
        self.add_repo_b([(SP1, "b.c", "bar")], sections=[SP1])
        x = self.chd_of(self.scan("repoA,repoB"), SP2)
        self.assertEqual(x["repo_candidates"], [])
        self.assertEqual(x["targets"], [])

    def test_hint_decides_repo_and_file(self):
        self.add_repo_b([(SP1, "b.c", "bar")], sections=[SP1])
        x = self.chd_of(self.scan("repoA,repoB", hints={SP2: [{"repo": "repoB", "file": "CHD-CR-T-UR-001.md",
                                                                "section": "§3.1"}]}), SP2)
        self.assertEqual(x["repo_candidates"], ["repoB"])
        self.assertEqual(x["targets"][0]["file"], "06_design/repoB/CHD-CR-T-UR-001.md")
        self.assertEqual(x["targets"][0]["mode"], "backfill")

    def test_hint_file_full_still_backfill(self):
        x = self.chd_of(self.scan(max_sp=1, hints={SP2: [{"repo": "repoA", "file": "CHD-CR-T-UR-001.md"}]}), SP2)
        self.assertEqual(x["targets"][0]["mode"], "backfill")

    def test_hint_file_other_ur_is_source(self):
        # UR-002 のバッチが repoA にあり、根拠がそこを指す。SP2 は UR-001 なので置き先は UR-001 の最後のバッチ
        self.w("06_design/repoA/CHD-CR-T.md", index([idx_row(UR1, "CHD-CR-T-UR-001.md", n=2),
                                                    idx_row(UR2, "CHD-CR-T-UR-002.md")]))
        self.w("06_design/repoA/CHD-CR-T-UR-002.md", chd(UR2, [SPX], [(SPX, "x.c", "xx")]))
        x = self.chd_of(self.scan(hints={SP2: [{"repo": "repoA", "file": "CHD-CR-T-UR-002.md"}]}), SP2)
        self.assertEqual(x["targets"][0]["file"], "06_design/repoA/CHD-CR-T-UR-001.md")
        self.assertEqual(x["targets"][0]["source_files"], ["06_design/repoA/CHD-CR-T-UR-002.md"])

    def test_hint_file_missing_no_source(self):
        x = self.chd_of(self.scan(hints={SP2: [{"repo": "repoA", "file": "CHD-CR-T-UR-009.md"}]}), SP2)
        self.assertEqual(x["targets"][0]["source_files"], [])
        self.assertEqual(x["targets"][0]["file"], "06_design/repoA/CHD-CR-T-UR-001.md")

    def test_full_single_batch_new_batch_2(self):
        x = self.chd_of(self.scan(max_sp=2), SP2)
        self.assertEqual(x["targets"][0]["mode"], "new-batch")
        self.assertEqual(x["targets"][0]["file"], "06_design/repoA/CHD-CR-T-UR-001-2.md")

    def test_full_numbered_batch_next(self):
        self.w("06_design/repoA/CHD-CR-T.md", index([idx_row(UR1, "CHD-CR-T-UR-001-1.md", "1/2"),
                                                    idx_row(UR1, "CHD-CR-T-UR-001-2.md", "2/2")]))
        self.w("06_design/repoA/CHD-CR-T-UR-001-1.md", chd(UR1, [SP1], [(SP1, "a.c", "foo")]))
        self.w("06_design/repoA/CHD-CR-T-UR-001-2.md", chd(UR1, [SP3], [(SP3, "-", "-")]))
        x = self.chd_of(self.scan(max_sp=1), SP2)
        self.assertEqual(x["targets"][0]["file"], "06_design/repoA/CHD-CR-T-UR-001-3.md")
        x = self.chd_of(self.scan(max_sp=2), SP2)
        self.assertEqual(x["targets"][0]["file"], "06_design/repoA/CHD-CR-T-UR-001-2.md")
        self.assertEqual(x["targets"][0]["mode"], "backfill")

    def test_ur_file_missing_in_repo_new_batch(self):
        # repoB のインデックスは UR-002 だけを持つ。根拠で repoB を指すと UR-001 のバッチが無い
        self.w("06_design/repoB/CHD-CR-T.md", index([idx_row(UR2, "CHD-CR-T-UR-002.md")]))
        self.w("06_design/repoB/CHD-CR-T-UR-002.md", chd(UR2, [SPX], [(SPX, "x.c", "xx")]))
        x = self.chd_of(self.scan("repoA,repoB", hints={SP2: [{"repo": "repoB", "file": "CHD-CR-T-UR-002.md"}]}),
                        SP2)
        t = x["targets"][0]
        self.assertEqual((t["repo"], t["mode"], t["file"]), ("repoB", "new-batch", "06_design/repoB/CHD-CR-T-UR-001.md"))
        self.assertEqual(t["source_files"], ["06_design/repoB/CHD-CR-T-UR-002.md"])

    def test_cross_ignored(self):
        self.w("06_design/cross/CHD-CR-T-cross.md", "# cross\n")
        out = self.scan("repoA,cross")
        self.assertEqual(self.chd_of(out, SP2)["repo_candidates"], ["repoA"])


class ScanTspCodeTest(Base):
    def test_tsp_missing_sp(self):
        self.w("06_design/repoA/CHD-CR-T-UR-001.md",
               chd(UR1, [SP1, SP2, SP3], [(SP1, "a.c", "foo"), (SP2, "a.c", "foo2"), (SP3, "-", "-")]))
        self.w("09_test-spec/repoA/TSP-CR-T.md", TSP)
        out = self.scan()
        self.assertEqual(out["tsp"], [{"repo": "repoA", "sp_ids": [SP2], "deferred_sp_ids": []}])

    def test_tsp_absent_repo_not_seen(self):
        self.assertEqual(self.scan()["tsp"], [])

    def test_code_pending(self):
        self.run_cli("code-record", "--cr-path", str(self.cp), "--repo", "repoA", "--sp-ids", SP2,
                     "--today", "2026-12-20")
        self.assertEqual(self.scan()["code"], [{"repo": "repoA", "sp_id": SP2, "recorded": "2026-12-20"}])
        code, out = self.run_cli("code-done", "--cr-path", str(self.cp), "--repo", "repoA", "--sp-ids", SP2,
                                 "--state", "superseded", "--today", "2026-12-21")
        self.assertEqual(out["updated"], [SP2])
        self.assertEqual(self.scan()["code"], [])
        data = json.loads(self.r("03_change-requirements/work/crs-additions/code-pending.json"))
        self.assertEqual(data[0]["state"], "superseded")


class GuardTest(Base):
    def test_no_crs(self):
        (self.cp / "03_change-requirements/CRS-CR-T.md").unlink()
        code, _ = self.run_cli("scan", "--cr-path", str(self.cp), "--cr", CR, "--repos", "repoA",
                               "--max-sp-per-file", "10")
        self.assertEqual(code, 1)

    def test_cr_missing_prefix(self):
        self.w("03_change-requirements/CRS-CR-T.md", CRS.replace(f"**{SP2}**", "**SP-001-001.020**"))
        code, _ = self.run_cli("scan", "--cr-path", str(self.cp), "--cr", CR, "--repos", "repoA",
                               "--max-sp-per-file", "10")
        self.assertEqual(code, 1)

    def test_no_sp(self):
        self.w("03_change-requirements/CRS-CR-T.md", "# CRS\n\n## 2. USDM\n\n#### CR-T-UR-001 a\n")
        code, _ = self.run_cli("scan", "--cr-path", str(self.cp), "--cr", CR, "--repos", "repoA",
                               "--max-sp-per-file", "10")
        self.assertEqual(code, 1)


class IndexTest(Base):
    def test_index_add_renumbers_batches(self):
        code, out = self.run_cli("index-add", "--cr-path", str(self.cp), "--cr", CR, "--repo", "repoA",
                                 "--ur", UR1, "--file", "CHD-CR-T-UR-001-2.md", "--today", "2026-12-20")
        self.assertEqual(code, 0, self.last_err)
        self.assertTrue(out["changed"])
        text = self.r("06_design/repoA/CHD-CR-T.md")
        self.assertIn("| CR-T-UR-001 | 名 | 1/2 | 2 | [CHD-CR-T-UR-001.md](./CHD-CR-T-UR-001.md) | あり |", text)
        self.assertIn("| CR-T-UR-001 | 一つめ | 2/2 | 0 | [CHD-CR-T-UR-001-2.md](./CHD-CR-T-UR-001-2.md) | なし |",
                      text)
        self.assertIn("**版数：** 1.1", text)
        self.assertIn("| 1.1 | 2026-12-20 | AI |", text)
        self.assertTrue((self.cp / out["backup"] / "06_design/repoA/CHD-CR-T.md").exists())
        # 冪等
        code, out = self.run_cli("index-add", "--cr-path", str(self.cp), "--cr", CR, "--repo", "repoA",
                                 "--ur", UR1, "--file", "CHD-CR-T-UR-001-2.md", "--today", "2026-12-20")
        self.assertFalse(out["changed"])

    def test_index_add_new_ur_single(self):
        self.run_cli("index-add", "--cr-path", str(self.cp), "--cr", CR, "--repo", "repoA",
                     "--ur", UR2, "--file", "CHD-CR-T-UR-002.md", "--today", "2026-12-20")
        text = self.r("06_design/repoA/CHD-CR-T.md")
        self.assertIn("| CR-T-UR-002 | 二つめ | - | 0 | [CHD-CR-T-UR-002.md](./CHD-CR-T-UR-002.md) | なし |", text)
        self.assertIn("| CR-T-UR-001 | 名 | - | 2 |", text)

    def test_index_recount(self):
        self.w("06_design/repoA/CHD-CR-T-UR-001.md",
               chd(UR1, [SP1, SP2, SP3], [(SP1, "a.c", "foo"), (SP2, "a.c", "foo2"), (SP3, "-", "-")]))
        code, out = self.run_cli("index-recount", "--cr-path", str(self.cp), "--cr", CR, "--repo", "repoA",
                                 "--today", "2026-12-20")
        self.assertEqual(code, 0, self.last_err)
        self.assertTrue(out["changed"])
        self.assertIn("| CR-T-UR-001 | 名 | - | 3 |", self.r("06_design/repoA/CHD-CR-T.md"))
        code, out = self.run_cli("index-recount", "--cr-path", str(self.cp), "--cr", CR, "--repo", "repoA",
                                 "--today", "2026-12-20")
        self.assertFalse(out["changed"])


class TmTest(Base):
    def setUp(self):
        super().setUp()
        self.w("03_change-requirements/TM-CR-T.md", TM)
        self.w("06_design/repoA/CHD-CR-T-UR-001.md",
               chd(UR1, [SP1, SP2, SP3], [(SP1, "a.c", "foo"), (SP2, "a.c", "foo2"), (SP2, "a.c", "foo3"),
                                          (SP3, "-", "-")]))

    def tm_add(self, sps):
        code, out = self.run_cli("tm-add", "--cr-path", str(self.cp), "--cr", CR, "--repos", "repoA",
                                 "--sp-ids", sps, "--today", "2026-12-20")
        self.assertEqual(code, 0, self.last_err)
        return out

    def test_same_file_name_in_two_repos_is_not_a_conflict(self):
        self.w("06_design/repoB/CHD-CR-T-UR-001.md", chd(UR1, [SP3], [(SP3, "a.c", "baz")]))
        code, _ = self.run_cli("tm-add", "--cr-path", str(self.cp), "--cr", CR, "--repos", "repoA,repoB",
                               "--sp-ids", f"{SP2},{SP3}", "--today", "2026-12-20")
        self.assertEqual(code, 0, self.last_err)
        text = self.r("03_change-requirements/TM-CR-T.md")
        self.assertIn(f"| repoA: a.c | {SP1}, {SP2} | ⚠️ 要確認 | - |", text)
        self.assertNotIn("| repoB: a.c", text)

    def test_replaces_dash_row_and_updates(self):
        out = self.tm_add(SP2)
        self.assertEqual(out["added"], [SP2])
        text = self.r("03_change-requirements/TM-CR-T.md")
        self.assertIn(f"| {SP2} | b | {SR1} | {UR1} | repoA | a.c | foo2, foo3 | - |", text)
        self.assertNotIn(f"| {SP2} | b | {SR1} | {UR1} | - | - | - | - |", text)
        self.assertIn(f"| a.c | {SP1}, {SP2} | ⚠️ 要確認 | - |", text)
        self.assertNotIn("（なし）", text)
        self.assertIn(f"| {SR1} | 下位 | 3 | ✅ あり | ⚠️ 未実装 |", text)
        self.assertIn("| 1.1 | 2026-12-20 | CRS に足した", text)
        self.assertTrue((self.cp / out["backup"] / "03_change-requirements/TM-CR-T.md").exists())
        # 冪等
        self.assertFalse(self.tm_add(SP2)["changed"])

    def test_new_sr_row(self):
        self.w("06_design/repoA/CHD-CR-T.md", index([idx_row(UR1, "CHD-CR-T-UR-001.md", n=3),
                                                    idx_row(UR2, "CHD-CR-T-UR-002.md")]))
        self.w("06_design/repoA/CHD-CR-T-UR-002.md", chd(UR2, [SPX], [(SPX, "x.c", "xx")]))
        self.tm_add(SPX)
        text = self.r("03_change-requirements/TM-CR-T.md")
        self.assertIn(f"| {SPX} | x | {SR2} | {UR2} | repoA | x.c | xx | - |", text)
        self.assertIn(f"| {SR2} | 下位２ | 1 | ✅ あり | ✅ 実装済み |", text)
        self.assertIn("| （なし） |", text)   # x.c は1つの SP だけ

    def test_no_tm(self):
        (self.cp / "03_change-requirements/TM-CR-T.md").unlink()
        self.assertFalse(self.tm_add(SP2)["changed"])


class BackupTest(Base):
    def test_backup(self):
        code, out = self.run_cli("backup", "--cr-path", str(self.cp), "--files",
                                 "06_design/repoA/CHD-CR-T-UR-001.md,06_design/repoA/none.md", "--today", "2026-12-20")
        self.assertEqual(code, 0)
        self.assertEqual(out["backup"], "03_change-requirements/work/crs-additions/2026-12-20-1")
        self.assertEqual(out["missing"], ["06_design/repoA/none.md"])
        code, out = self.run_cli("backup", "--cr-path", str(self.cp), "--files",
                                 "06_design/repoA/CHD-CR-T-UR-001.md", "--today", "2026-12-20")
        self.assertEqual(out["backup"], "03_change-requirements/work/crs-additions/2026-12-20-2")

    def test_mark_dedup(self):
        for _ in range(2):
            self.run_cli("mark", "--cr-path", str(self.cp), "--sp-ids", SP2, "--as", "deferred",
                         "--step", "7", "--today", "2026-12-20")
        data = json.loads(self.r("03_change-requirements/work/crs-additions/deferred.json"))
        self.assertEqual(len(data), 1)


if __name__ == "__main__":
    unittest.main()
