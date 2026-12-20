import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import crs_rewritten_refs as mod  # noqa: E402

CR = "CR-T"
UR1 = "CR-T-UR-001"
SR1 = "CR-T-SR-001-001"
SP1 = "CR-T-SP-001-001.010"
SP2 = "CR-T-SP-001-001.020"
SP3 = "CR-T-SP-001-001.030"


def crs_text(sp1_after="値を 10 にする", sp1_extra="", sp2_after="b を返す", colon=":", status="確定"):
    return f"""# CRS

## 2. USDM 要求仕様

### ＜機能要求＞

#### {UR1} 一つめ

- **理由：** r

##### ＜グループ＞

###### {SR1} 下位

- **理由：** r

**＜仕様＞**

- **{SP1}**{colon} 一つめの仕様
  - **ステータス：** {status}
  - **Before：** 値を 5 にする
  - **After：** {sp1_after}
{sp1_extra}  - **備考：** 補足
    続きの備考
  - **懸念・検討事項：** なし
- **{SP2}**: 二つめの仕様
  - **After：** {sp2_after}

**＜仕様２＞**

- **{SP3}**: 三つめの仕様
  - **After：** c を返す

---

## 3. 補足

- **{CR}-SP-999-999.999**: 本文の外
"""


def index(names):
    rows = "\n".join(f"| {UR1} | 名 | - | 1 | [{n}](./{n}) | あり |" for n in names)
    return f"""# 変更設計書 インデックス

## 2. UR別ファイル一覧

| UR ID | UR名 | バッチ | SP数 | ファイル | 該当変更 |
|---|---|---|---|---|---|
{rows}
"""


def chd(sps, sec4):
    sec2 = "\n".join(f"| {k} | r | a.c | 変更 | {sp} |" for k, sp in enumerate(sps, 1))
    sec3 = "\n\n".join(f"### 3.{k} {sp}：名\n\n本文" for k, sp in enumerate(sps, 1))
    rows = "\n".join(f"| {sp} | 名 | {f} | {s} | 関数 | 振る舞い |" for sp, f, s in sec4)
    sec7 = "\n".join(f"| {k} | 確認 | 正常系 | {sp} | - |" for k, sp in enumerate(sps, 1))
    return f"""# 変更設計書

## 1. 変更概要

| 項目 | 内容 |
|------|------|
| 対象範囲 | {UR1} |

## 2. 変更対象ファイル一覧

| # | リポジトリ | ファイルパス | 変更種別 | 対応SP番号 |
|---|---|---|---|---|
{sec2}

## 3. 詳細設計

{sec3}

## 4. トレーサビリティマトリクス

| 仕様ID | 仕様名 | 変更ファイル | 変更シンボル | 種別 | 変更の内容 |
|--------|--------|------------|------------|------|-----------|
{rows}

## 7. 確認項目（テスト観点）

| # | 確認内容 | 確認種別 | 対応SP番号 | 回帰の候補 |
|---|---|---|---|---|
{sec7}

## 9. 変更履歴

| 版数 | 日付 | 変更者 | 変更内容 |
|------|------|--------|----------|
| 1.0 | 2026-12-01 | AI | 初版作成 |
"""


TSP = f"""# テスト仕様書

## 3. テストケース一覧

| TC | 内容 | 対応SP |
|---|---|---|
| TC-001 | x | {SP1} |

## 4. 網羅性マトリックス

### 4.1 SP網羅マトリックス（SP × TC）

| SP番号 | SP概要 | TC-001 | TC-002 | 網羅状況 |
|--------|--------|:------:|:------:|---------|
| {SP1} | a | ○ | | ✅ 1件 |
| {SP2} | b | | ○ | ✅ 1件 |
"""


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = mod.main([str(a) for a in argv])
    return code, (json.loads(out.getvalue()) if out.getvalue().strip() else None), err.getvalue()


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cp = Path(self.tmp.name) / "CR-T"
        self.write("03_change-requirements/CRS-CR-T.md", crs_text())

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, rel, text):
        p = self.cp / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        return p

    def set_crs(self, **kw):
        self.write("03_change-requirements/CRS-CR-T.md", crs_text(**kw))

    def add_chd(self, repo, sps=(SP1, SP2), sec4=None):
        if sec4 is None:
            sec4 = [(SP1, "a.c", "foo"), (SP2, "b.c", "bar")]
        self.write(f"06_design/{repo}/CHD-CR-T.md", index([f"CHD-{UR1}.md"]))
        self.write(f"06_design/{repo}/CHD-{UR1}.md", chd(list(sps), sec4))

    def record(self, consumer, *extra):
        code, out, err = run("record", "--cr-path", self.cp, "--cr", CR, "--consumer", consumer,
                             "--step", "6", "--today", "2026-12-20", *extra)
        self.assertEqual(code, 0, err)
        return out

    def scan(self, repos="repo-a"):
        code, out, err = run("scan", "--cr-path", self.cp, "--cr", CR, "--repos", repos)
        self.assertEqual(code, 0, err)
        return out

    def rewritten(self, out):
        return {(c["consumer"], r["sp_id"]): c for r in out["rewritten"]
                for v in r["versions"] for c in v["consumers"]}


class NormalizeTest(unittest.TestCase):
    def sha(self, *lines):
        return mod.sha_of(list(lines))

    def test_format_only_differences_keep_sha(self):
        base = self.sha("- **After：** 値を `x` にする", "    - 条件 A")
        self.assertEqual(base, self.sha("* After: 値を x にする", "- 条件  A"))
        self.assertEqual(base, self.sha("  - **After:** 値を ~~x~~ にする", "", "  - __条件__ A  "))
        self.assertEqual(self.sha("ＡＢＣ１２３"), self.sha("ABC123"))

    def test_wording_change_changes_sha(self):
        self.assertNotEqual(self.sha("値を x にする"), self.sha("値を y にする"))

    def test_single_star_is_kept(self):
        self.assertNotEqual(self.sha("a * b を返す"), self.sha("a b を返す"))


class BodyTest(Base):
    def test_extracts_body_excluding_note_fields(self):
        crs = mod.Crs(self.cp, CR)
        text = "\n".join(crs.bodies[SP1]["text"])
        self.assertIn("一つめの仕様", text)
        self.assertIn("After", text)
        self.assertNotIn("備考", text)
        self.assertNotIn("続きの備考", text)
        self.assertNotIn("ステータス", text)
        self.assertNotIn("懸念", text)
        self.assertNotIn(SP2, text)
        self.assertEqual(crs.bodies[SP1]["title"], "一つめの仕様")

    def test_continuation_lines_and_stops(self):
        self.set_crs(sp1_extra="    - 続きの条件\n")
        crs = mod.Crs(self.cp, CR)
        self.assertIn("    - 続きの条件", crs.bodies[SP1]["text"])
        self.assertNotIn("**＜仕様２＞**", crs.bodies[SP2]["text"])
        self.assertNotIn("---", crs.bodies[SP3]["text"])
        self.assertNotIn(f"{CR}-SP-999-999.999", crs.bodies)

    def test_fullwidth_colon_sp_line(self):
        self.set_crs(colon="：")
        crs = mod.Crs(self.cp, CR)
        self.assertEqual(crs.bodies[SP1]["title"], "一つめの仕様")
        self.assertGreater(len(crs.bodies[SP1]["text"]), 1)

    def test_template_crs_has_sps(self):
        tpl = Path(__file__).resolve().parents[3] / "xddp-03-req/templates/03_change-req-spec-template.md"
        text = tpl.read_text(encoding="utf-8").replace("{CR番号}", CR)
        bodies = mod.sp_bodies(text.split("\n"), {f"{CR}-SP-001-001.010", f"{CR}-SP-001-001.030"})
        self.assertEqual(len(bodies), 2)
        self.assertTrue(any("After" in ln for ln in bodies[f"{CR}-SP-001-001.010"]["text"]))

    def test_status_and_note_changes_are_not_rewrites(self):
        self.add_chd("repo-a")
        self.record("chd:repo-a")
        self.set_crs(status="🔍 要検討")
        self.assertEqual(self.scan()["rewritten"], [])


class ScanTest(Base):
    def test_rewritten_with_chd_places(self):
        self.add_chd("repo-a")
        self.record("chd:repo-a")
        self.set_crs(sp1_after="値を 20 にする")
        out = self.scan()
        self.assertEqual([r["sp_id"] for r in out["rewritten"]], [SP1])
        r = out["rewritten"][0]
        self.assertEqual(len(r["versions"]), 1)
        self.assertTrue(any("10" in d and d.startswith("-") for d in r["versions"][0]["diff"]))
        self.assertTrue(any("20" in d and d.startswith("+") for d in r["versions"][0]["diff"]))
        places = r["versions"][0]["consumers"][0]["places"]
        self.assertEqual(sorted({p["location"] for p in places}), ["§2", "§3", "§4", "§7"])
        sec4 = [p for p in places if p["location"] == "§4"][0]
        self.assertEqual((sec4["change_file"], sec4["symbol"]), ("a.c", "foo"))

    def test_format_only_change_is_not_listed(self):
        self.add_chd("repo-a")
        self.record("chd:repo-a")
        self.write("03_change-requirements/CRS-CR-T.md",
                   crs_text().replace("- **After：** 値を 10 にする", "- **After**: 値を `10` にする"))
        self.assertEqual(self.scan()["rewritten"], [])

    def test_dsn_tsp_places(self):
        self.write("05_architecture/repo-a/DSN-CR-T.md", f"# DSN\n\n{SP1} を変える\n")
        self.write("05_architecture/repo-a/DSN-CR-T-review.md", f"{SP1}\n")
        self.write("09_test-spec/repo-a/TSP-CR-T.md", TSP)
        self.record("dsn:repo-a")
        self.record("tsp:repo-a")
        self.set_crs(sp1_after="値を 20 にする")
        rw = self.rewritten(self.scan())
        dsn = rw[("dsn:repo-a", SP1)]["places"]
        self.assertEqual([p["file"] for p in dsn], ["05_architecture/repo-a/DSN-CR-T.md"])
        tsp = rw[("tsp:repo-a", SP1)]["places"]
        row = [p for p in tsp if p["location"] == "§4.1"][0]
        self.assertEqual(row["tcs"], ["TC-001"])
        self.assertTrue(any(p["location"] == "本文" for p in tsp))

    def test_multi_repo_one_side_advanced(self):
        self.add_chd("repo-a")
        self.add_chd("repo-b")
        self.record("chd:repo-a")
        self.record("chd:repo-b")
        self.set_crs(sp1_after="値を 20 にする")
        self.record("chd:repo-a", "--sp-ids", SP1)
        rw = self.rewritten(self.scan("repo-a,repo-b"))
        self.assertNotIn(("chd:repo-a", SP1), rw)
        self.assertIn(("chd:repo-b", SP1), rw)

    def test_unrecorded_and_unrecorded_consumers(self):
        self.add_chd("repo-a")
        out = self.scan()
        self.assertEqual(out["unrecorded_consumers"], ["chd:repo-a"])
        self.record("chd:repo-a", "--sp-ids", SP1)
        out = self.scan()
        self.assertEqual(out["unrecorded"], [{"consumer": "chd:repo-a", "sp_ids": [SP2]}])
        self.assertEqual(out["unrecorded_consumers"], [])

    def test_deferred(self):
        self.add_chd("repo-a")
        self.record("chd:repo-a")
        self.set_crs(sp1_after="値を 20 にする")
        code, _, err = run("defer", "--cr-path", self.cp, "--cr", CR, "--consumer", "chd:repo-a",
                           "--sp-ids", SP1, "--step", "6", "--today", "2026-12-20")
        self.assertEqual(code, 0, err)
        self.assertTrue(self.rewritten(self.scan())[("chd:repo-a", SP1)]["deferred"])
        self.set_crs(sp1_after="値を 30 にする")
        self.assertFalse(self.rewritten(self.scan())[("chd:repo-a", SP1)]["deferred"])

    def test_dropped_sp_not_listed(self):
        self.add_chd("repo-a", sps=(SP1, SP2, "CR-T-SP-001-001.040"),
                     sec4=[(SP1, "a.c", "foo"), ("CR-T-SP-001-001.040", "d.c", "baz")])
        self.record("chd:repo-a")
        out = self.scan()
        self.assertEqual(out["rewritten"], [])
        self.assertNotIn("CR-T-SP-001-001.040", json.dumps(out))

    def test_code_only_when_recorded(self):
        self.add_chd("repo-a")
        self.record("chd:repo-a")
        out = self.scan()
        self.assertNotIn("code:repo-a", out["unrecorded_consumers"])
        self.record("code:repo-a", "--from", "chd:repo-a")
        self.set_crs(sp1_after="値を 20 にする")
        rw = self.rewritten(self.scan())
        self.assertEqual(rw[("code:repo-a", SP1)]["places"][0]["file"], "a.c")

    def test_guard(self):
        self.write("03_change-requirements/CRS-CR-T.md", "# CRS\n\n## 2. x\n\n- **SP-001-001.010**: a\n")
        code, _, err = run("scan", "--cr-path", self.cp, "--cr", CR, "--repos", "repo-a")
        self.assertEqual(code, 1)
        self.assertIn("CR プレフィクス", err)
        (self.cp / "03_change-requirements/CRS-CR-T.md").unlink()
        self.assertEqual(run("scan", "--cr-path", self.cp, "--cr", CR, "--repos", "repo-a")[0], 1)

    def test_bad_consumer(self):
        self.assertEqual(run("record", "--cr-path", self.cp, "--cr", CR, "--consumer", "code:cross",
                             "--step", "6", "--today", "d")[0], 1)
        self.assertEqual(run("record", "--cr-path", self.cp, "--cr", CR, "--consumer", "foo",
                             "--step", "6", "--today", "d")[0], 1)


class RecordTest(Base):
    def test_sp_ids_optional_and_clears_deferral(self):
        self.add_chd("repo-a")
        out = self.record("chd:repo-a")
        self.assertEqual(sorted(out["recorded"]), sorted([SP1, SP2, SP3]))
        self.set_crs(sp1_after="値を 20 にする")
        run("defer", "--cr-path", self.cp, "--cr", CR, "--consumer", "chd:repo-a", "--sp-ids", SP1,
            "--step", "6", "--today", "d")
        self.assertEqual(self.record("chd:repo-a", "--sp-ids", SP1)["recorded"], [SP1])
        self.assertEqual(mod.load_deferred(self.cp), [])
        self.assertEqual(self.scan()["rewritten"], [])

    def test_from_copies_upstream(self):
        self.add_chd("repo-a")
        self.record("chd:repo-a", "--sp-ids", SP1)
        self.set_crs(sp1_after="値を 20 にする", sp2_after="c を返す")
        self.write("09_test-spec/repo-a/TSP-CR-T.md", TSP)
        out = self.record("tsp:repo-a", "--from", "chd:repo-a")
        self.assertIn(SP2, out["from_missing"])
        self.assertNotIn(SP1, out["from_missing"])
        rw = self.rewritten(self.scan())
        # 上流の CHD が古いので、写した TSP も書き換えとして挙がる。SP2 は今の本文で記録したので挙がらない
        self.assertIn(("tsp:repo-a", SP1), rw)
        self.assertNotIn(("tsp:repo-a", SP2), rw)

    def test_deferred_chd_keeps_tsp_and_code_listed(self):
        self.add_chd("repo-a")
        self.write("09_test-spec/repo-a/TSP-CR-T.md", TSP)
        self.record("chd:repo-a")
        self.set_crs(sp1_after="値を 20 にする")
        run("defer", "--cr-path", self.cp, "--cr", CR, "--consumer", "chd:repo-a", "--sp-ids", SP1,
            "--step", "9", "--today", "d")
        self.record("tsp:repo-a", "--from", "chd:repo-a")
        self.record("code:repo-a", "--from", "chd:repo-a")
        rw = self.rewritten(self.scan())
        self.assertIn(("tsp:repo-a", SP1), rw)
        self.assertIn(("code:repo-a", SP1), rw)


class OriginsTest(Base):
    def origins(self, data, *extra, repos="repo-a,repo-b"):
        f = self.write("03_change-requirements/work/crs-rewrites/origins.json", json.dumps(data, ensure_ascii=False))
        code, out, err = run("origins", "--cr-path", self.cp, "--cr", CR, "--repos", repos, "--origins", f,
                             "--step", "6", "--today", "2026-12-20", *extra)
        self.assertEqual(code, 0, err)
        return out

    def test_parse_origin(self):
        repos = ["repo-a", "repo-b"]
        p = mod.parse_origin
        self.assertEqual(p(f"CHD-{UR1}.md §3.2 [repo-a]", CR, repos), "chd:repo-a")
        self.assertEqual(p("CHD-CR-T-cross.md §2", CR, repos), "chd:cross")
        self.assertEqual(p("DSN §2 [cross]", CR, repos), "dsn:cross")
        self.assertEqual(p("DSN §2 [repo-b]", CR, repos), "dsn:repo-b")
        self.assertEqual(p("DSN §2 [repo-b][cross]", CR, repos), "dsn:cross")
        self.assertEqual(p("TSP §4 [repo-a]", CR, repos), "tsp:repo-a")
        self.assertIsNone(p("TSP §4 [other]", CR, repos))
        self.assertIsNone(p("DSN §2", CR, repos))

    def test_origins_advance_origin_consumer_only(self):
        self.add_chd("repo-a")
        self.add_chd("repo-b")
        self.record("chd:repo-a")
        self.record("chd:repo-b")
        self.set_crs(sp1_after="値を 20 にする")
        out = self.origins({SP1: [f"CHD-{UR1}.md §3.1 [repo-a]", "なにか"]})
        self.assertEqual(out["recorded"], [{"consumer": "chd:repo-a", "sp_id": SP1}])
        self.assertEqual(out["unparsed"], [{"sp_id": SP1, "origin": "なにか"}])
        rw = self.rewritten(self.scan("repo-a,repo-b"))
        self.assertNotIn(("chd:repo-a", SP1), rw)
        self.assertIn(("chd:repo-b", SP1), rw)

    def test_with_code(self):
        self.add_chd("repo-a")
        self.record("chd:repo-a")
        self.record("code:repo-a", "--from", "chd:repo-a")
        self.set_crs(sp1_after="値を 20 にする")
        out = self.origins({SP1: f"CHD-{UR1}.md §3.1 [repo-a]"}, "--with-code")
        self.assertIn({"consumer": "code:repo-a", "sp_id": SP1}, out["recorded"])
        self.assertEqual(self.scan()["rewritten"], [])

    def test_unrecorded_consumer_is_skipped(self):
        self.add_chd("repo-a")
        out = self.origins({SP1: f"CHD-{UR1}.md §3.1 [repo-a]", "CR-T-SP-009-009.999": "DSN [repo-a]"})
        self.assertEqual(out["recorded"], [])
        self.assertEqual(out["skipped_unrecorded"], [{"consumer": "chd:repo-a", "sp_id": SP1}])
        self.assertEqual(out["skipped_not_in_crs"], ["CR-T-SP-009-009.999"])
        self.assertEqual(self.scan()["unrecorded_consumers"], ["chd:repo-a"])


if __name__ == "__main__":
    unittest.main()
