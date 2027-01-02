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

## 2. 要求と仕様（USDM）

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

    def test_body_excludes_notes_in_exact_lines(self):
        """記録の sha の材料になる行。範囲は SP の行から仕様グループの太字行の手前まで。"""
        lines = [f"- **{SP1}**: a", "  - **After：** x", "    - 続き", "  - **備考：** m", "    - 備考の続き",
                 "  - **理由：** r", "", "**＜次＞**", "  - **After：** 別"]
        self.assertEqual(mod.sp_bodies(lines, {SP1}), {SP1: {"title": "a", "text": [*lines[:3], lines[5]]}})
        self.assertEqual(mod.sp_bodies(lines, set()), {})

    def test_duplicated_sp_bodies_are_joined(self):
        lines = [f"- **{SP1}**: a", f"- **{SP1}**: b"]
        self.assertEqual(mod.sp_bodies(lines, {SP1}), {SP1: {"title": "a", "text": lines}})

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

    def shas(self, consumer):
        return {sp: r["sha"] for sp, r in mod.load_records(self.cp)["consumers"][consumer].items()}

    def test_from_repo_chd_skips_sp_without_place(self):
        # SP1: 場所あり・記録あり / SP2: 場所なし・記録あり / SP3: 場所なし・記録なし
        self.add_chd("repo-a", sps=(SP1,), sec4=[(SP1, "a.c", "foo")])
        self.record("chd:repo-a", "--sp-ids", f"{SP1},{SP2}")
        old = self.shas("chd:repo-a")
        self.set_crs(sp1_after="値を 20 にする", sp2_after="c を返す")
        self.write("09_test-spec/repo-a/TSP-CR-T.md", TSP)
        out = self.record("tsp:repo-a", "--from", "chd:repo-a")
        self.assertEqual(out["from_no_place"], [SP2])
        self.assertEqual(out["from_missing"], [SP3])
        new = self.shas("tsp:repo-a")
        self.assertEqual(new[SP1], old[SP1])
        self.assertNotEqual(new[SP2], old[SP2])
        rw = self.rewritten(self.scan())
        self.assertIn(("tsp:repo-a", SP1), rw)
        self.assertNotIn(("tsp:repo-a", SP2), rw)
        # 記録した後の書き換えは、今までどおり挙がる
        self.set_crs(sp1_after="値を 20 にする", sp2_after="d を返す")
        self.assertIn(("tsp:repo-a", SP2), self.rewritten(self.scan()))

    def test_id_only_in_chd_prose_is_not_a_place(self):
        self.add_chd("repo-a", sps=(SP1,), sec4=[(SP1, "a.c", "foo")])
        p = self.cp / f"06_design/repo-a/CHD-{UR1}.md"
        t = p.read_text(encoding="utf-8")
        self.assertEqual(t.count("\n## 3. 詳細設計"), 1)
        p.write_text(t.replace("\n## 3. 詳細設計", f"\n{SP2} はこの repo に変更を伴わない。\n\n## 3. 詳細設計"),
                     encoding="utf-8")
        self.record("chd:repo-a")
        self.assertIn(SP2, self.record("tsp:repo-a", "--from", "chd:repo-a")["from_no_place"])

    def test_from_cross_copies_without_place(self):
        self.write("06_design/cross/CHD-CR-T-cross.md", "# cross\n\n本文\n")
        self.write("05_architecture/cross/DSN-CR-T-cross.md", "# cross\n\n本文\n")
        for src, dst in (("dsn:cross", "chd:cross"), ("chd:cross", "tsp:cross")):
            self.set_crs()
            self.record(src)
            old = self.shas(src)
            self.set_crs(sp1_after="値を 20 にする")
            out = self.record(dst, "--from", src)
            self.assertEqual((out["from_no_place"], out["from_missing"]), ([], []))
            self.assertEqual(self.shas(dst), old)

    def test_from_repo_chd_without_files_copies(self):
        self.record("chd:repo-a")
        old = self.shas("chd:repo-a")
        self.set_crs(sp1_after="値を 20 にする")
        out = self.record("tsp:repo-a", "--from", "chd:repo-a")
        self.assertEqual(out["from_no_place"], [])
        self.assertEqual(self.shas("tsp:repo-a"), old)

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


class NoChangeTest(Base):
    def marks(self, consumer):
        rec = json.loads((self.cp / mod.RECORD_DIR / mod.RECORDS_FILE).read_text(encoding="utf-8"))
        return sorted(sp for sp, r in rec["consumers"][consumer].items() if r.get("no_change"))

    def test_mark_and_unmark(self):
        self.record("chd:repo-a")
        self.assertEqual(self.marks("chd:repo-a"), [])
        self.record("chd:repo-a", "--sp-ids", SP1, "--no-change")
        self.assertEqual(self.marks("chd:repo-a"), [SP1])
        self.record("chd:repo-a", "--sp-ids", SP1)
        self.assertEqual(self.marks("chd:repo-a"), [])

    def test_from_copies_mark_only_with_carry(self):
        self.record("chd:repo-a")
        self.record("chd:repo-a", "--sp-ids", SP1, "--no-change")
        self.record("tsp:repo-a", "--from", "chd:repo-a")
        self.assertEqual(self.marks("tsp:repo-a"), [])
        self.record("tsp:repo-a", "--from", "chd:repo-a", "--carry-no-change")
        self.assertEqual(self.marks("tsp:repo-a"), [SP1])

    def test_carry_only_when_version_is_same(self):
        self.add_chd("repo-a", sps=(SP1,), sec4=[(SP1, "a.c", "foo")])
        self.record("chd:repo-a", "--no-change")
        self.set_crs(sp1_after="値を 20 にする", sp2_after="c を返す")
        self.record("tsp:repo-a", "--from", "chd:repo-a", "--carry-no-change")
        # SP1: 場所があり古い版ごと写す → 印も写す / SP2: 場所が無く版が古い → 写さない / SP3: 場所が無いが版は同じ → 写す
        self.assertEqual(self.marks("tsp:repo-a"), [SP1, SP3])

    def test_usage_errors(self):
        for extra in (["--no-change", "--from", "chd:repo-a"], ["--carry-no-change"]):
            with self.assertRaises(SystemExit) as cm:
                run("record", "--cr-path", self.cp, "--cr", CR, "--consumer", "tsp:repo-a",
                    "--step", "9", "--today", "2026-12-20", *extra)
            self.assertEqual(cm.exception.code, 2)
        self.assertFalse((self.cp / mod.RECORD_DIR / mod.RECORDS_FILE).exists())

    def test_scan_ignores_mark(self):
        self.add_chd("repo-a")
        self.record("chd:repo-a", "--no-change")
        self.set_crs(sp1_after="値を 20 にする")
        self.assertIn(("chd:repo-a", SP1), self.rewritten(self.scan()))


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


DSN_CROSS = "05_architecture/cross/DSN-CR-T-cross.md"
CHD_CROSS = "06_design/cross/CHD-CR-T-cross.md"
TSP_CROSS = "09_test-spec/cross/TSP-CR-T-cross.md"


class CrossScopeTest(Base):
    """cross DSN の「### 3.1. SP との対応」の扱いによる場所・知らせ・記録。"""

    def dsn(self, *rows, body="本文"):
        table = "\n".join(f"| {sp} | {scope} | 理由 {sp[-3:]} |" for sp, scope in rows)
        self.write(DSN_CROSS, f"# DSN\n\n## 3. インタフェース設計\n\n{body}\n\n### 3.1. SP との対応\n\n"
                              f"| SP ID | 扱い | インタフェース・理由 |\n|---|---|---|\n{table}\n\n## 4. 順序\n")

    def setup_cross(self, scope, body="本文", chd_body="本文", tsp=None):
        self.dsn((SP1, scope), body=body)
        self.write(CHD_CROSS, f"# CHD\n\n{chd_body}\n")
        names = ["dsn:cross", "chd:cross"]
        if tsp is not None:
            self.write(TSP_CROSS, tsp)
            names.append("tsp:cross")
        for c in names:
            self.record(c)

    def tsp(self, mark):
        return (f"# TSP\n\n{SP1} は対象外\n\n### 4.1 SP網羅マトリックス\n\n| SP番号 | SP概要 | TC-001 | 網羅状況 |\n"
                f"|---|---|---|---|\n| {SP1} | a | {mark} | - |\n")

    def change(self, value="20"):
        self.set_crs(sp1_after=f"値を {value} にする")

    def rew(self, out=None):
        return sorted(c for c, sp in self.rewritten(out or self.scan("cross")) if sp == SP1)

    def notices(self, out=None):
        return [(u["sp_id"], sorted(c["consumer"] for c in u["consumers"]))
                for u in (out or self.scan("cross"))["cross_unconfirmed"]]

    def advance(self, *consumers):
        for c in consumers:
            self.record(c, "--sp-ids", SP1, "--unconfirmed")

    def entry(self, consumer, sp=SP1):
        return mod.load_records(self.cp)["consumers"][consumer].get(sp)

    def test_handled_without_id_in_chd(self):
        self.setup_cross("扱う")
        self.change()
        out = self.scan("cross")
        self.assertEqual(self.rew(out), ["chd:cross", "dsn:cross"])
        self.assertEqual(out["cross_unconfirmed"], [])
        place, = self.rewritten(out)[("chd:cross", SP1)]["places"]
        self.assertEqual((place["file"], place["location"]), (DSN_CROSS, "DSN §3.1"))
        self.assertIn(SP1, (self.cp / DSN_CROSS).read_text(encoding="utf-8").split("\n")[place["line"] - 1])

    def test_handled_with_id_in_chd_uses_own_place(self):
        self.setup_cross("扱う", chd_body=f"{SP1} を変える")
        self.change()
        place, = self.rewritten(self.scan("cross"))[("chd:cross", SP1)]["places"]
        self.assertEqual((place["file"], place["location"]), (CHD_CROSS, "本文"))

    def test_unconfirmed_is_noticed_not_asked(self):
        self.setup_cross("及ぶと確認できず")
        self.assertEqual(self.notices(), [])
        self.change()
        out = self.scan("cross")
        self.assertEqual((self.rew(out), self.notices(out)), ([], [(SP1, ["chd:cross", "dsn:cross"])]))
        u, = out["cross_unconfirmed"]
        self.assertEqual((u["title"], u["note"]), ("一つめの仕様", "理由 010"))
        self.assertTrue(any("20" in d and d.startswith("+") for d in u["consumers"][0]["diff"]))
        self.advance("dsn:cross", "chd:cross")
        out = self.scan("cross")
        self.assertEqual((self.rew(out), self.notices(out)), ([], []))

    def test_unconfirmed_with_id_in_body_is_asked(self):
        self.setup_cross("及ぶと確認できず", body=f"{SP1} の値", chd_body=f"{SP1} の値")
        self.change()
        out = self.scan("cross")
        self.assertEqual((self.rew(out), self.notices(out)), (["chd:cross", "dsn:cross"], []))
        place, = self.rewritten(out)[("dsn:cross", SP1)]["places"]      # 表の行は数えない
        self.assertEqual(place["text"], f"{SP1} の値")

    def test_tsp_cross(self):
        for mark, asked in (("", False), ("○", True)):
            with self.subTest(mark=mark):
                self.set_crs()
                self.setup_cross("及ぶと確認できず", tsp=self.tsp(mark))
                self.change()
                out = self.scan("cross")
                self.assertEqual("tsp:cross" in self.rew(out), asked)
                self.assertEqual("tsp:cross" in self.notices(out)[0][1], not asked)

    def test_tsp_cross_without_matrix_row_is_asked(self):
        self.setup_cross("及ぶと確認できず", tsp=f"# TSP\n\n{SP1} は対象外\n")
        self.change()
        self.assertEqual(self.rew(), ["tsp:cross"])

    def test_unusable_rows_keep_old_behavior(self):
        for rows in ([(SP2, "扱う")], [(SP1, "影響なし")], [(SP1, "扱う"), (SP1, "及ぶと確認できず")]):
            with self.subTest(rows=rows):
                self.set_crs()
                self.setup_cross("扱う")
                self.dsn(*rows)
                self.change()
                out = self.scan("cross")
                self.assertEqual(self.rew(out), ["dsn:cross"] if rows[0][0] == SP1 else [])
                self.assertEqual(out["cross_unconfirmed"], [])

    def test_repo_consumers_are_not_affected(self):
        self.setup_cross("及ぶと確認できず")
        self.add_chd("repo-a")
        self.record("chd:repo-a")
        self.change()
        self.assertEqual(self.rew(self.scan("repo-a,cross")), ["chd:repo-a"])

    def test_unconfirmed_without_record_is_unrecorded(self):
        self.setup_cross("及ぶと確認できず")
        data = mod.load_records(self.cp)
        for c in ("dsn:cross", "chd:cross"):
            del data["consumers"][c][SP1]
        mod.save_records(self.cp, data)
        out = self.scan("cross")
        self.assertEqual(out["unrecorded"], [{"consumer": "chd:cross", "sp_ids": [SP1]},
                                             {"consumer": "dsn:cross", "sp_ids": [SP1]}])
        self.assertEqual(out["cross_unconfirmed"], [])

    def test_table_changed_to_handled_is_asked_from_first_version(self):
        self.setup_cross("及ぶと確認できず")
        for v in ("20", "30"):
            self.change(v)
            self.advance("dsn:cross", "chd:cross")
        self.dsn((SP1, "扱う"))
        out = self.scan("cross")
        self.assertEqual(self.rew(out), ["chd:cross", "dsn:cross"])
        diff = "\n".join(out["rewritten"][0]["versions"][0]["diff"])
        self.assertIn("10", diff)
        self.assertIn("30", diff)
        self.record("dsn:cross", "--sp-ids", SP1)
        self.record("chd:cross", "--sp-ids", SP1, "--no-change")
        self.assertNotIn("unconfirmed_from", self.entry("dsn:cross"))
        self.assertNotIn("unconfirmed_from", self.entry("chd:cross"))
        self.assertEqual(self.rew(), [])

    def test_record_unconfirmed_changes_only_old_records(self):
        self.setup_cross("及ぶと確認できず")
        before = mod.load_records(self.cp)["consumers"]["dsn:cross"]
        self.assertEqual(self.record("dsn:cross", "--unconfirmed")["recorded"], [])
        self.assertEqual(mod.load_records(self.cp)["consumers"]["dsn:cross"], before)
        self.assertEqual(self.record("tsp:cross", "--unconfirmed")["recorded"], [])
        self.assertNotIn("tsp:cross", mod.load_records(self.cp)["consumers"])
        self.change()
        self.assertEqual(self.record("dsn:cross", "--unconfirmed")["recorded"], [SP1])

    def test_record_unconfirmed_clears_no_change(self):
        self.setup_cross("及ぶと確認できず")
        self.record("dsn:cross", "--sp-ids", SP1, "--no-change")
        self.change()
        self.advance("dsn:cross")
        self.assertNotIn("no_change", self.entry("dsn:cross"))

    def test_back_to_first_version_leaves_no_mark(self):
        self.setup_cross("及ぶと確認できず")
        self.change()
        self.advance("dsn:cross")
        self.set_crs()
        self.advance("dsn:cross")
        self.assertNotIn("unconfirmed_from", self.entry("dsn:cross"))

    def test_from_copies_mark(self):
        self.setup_cross("及ぶと確認できず")
        first = self.entry("chd:cross")["sha"]
        self.change()
        self.advance("chd:cross")
        self.record("tsp:cross", "--from", "chd:cross", "--carry-no-change")
        self.assertEqual(self.entry("tsp:cross")["unconfirmed_from"], first)
        self.assertNotIn("unconfirmed_from", self.entry("tsp:cross", SP2))

    def test_unconfirmed_option_conflicts(self):
        for extra in (["--no-change"], ["--from", "dsn:cross"]):
            with self.assertRaises(SystemExit) as e:
                run("record", "--cr-path", self.cp, "--cr", CR, "--consumer", "chd:cross", "--unconfirmed",
                    "--step", "6", "--today", "2026-12-20", *extra)
            self.assertEqual(e.exception.code, 2)


if __name__ == "__main__":
    unittest.main()


def chd_with_sec6(sps, sec4, sec6_rows):
    base = chd(sps, sec4)
    sec6 = "\n".join(f"| 関数 | `{n}` | {c} | {b} |" for n, c, b in sec6_rows)
    return base.replace("## 7. 確認項目", f"## 6. インタフェース設計\n\n| 種別 | 名称 | 変更内容 | breaking |\n|---|---|---|---|\n{sec6}\n\n## 7. 確認項目")


TM_TEXT = f"""# トレーサビリティマトリクス

**版数：** 1.0

## 1. SP→実装ファイル 対応表

| SP ID | 仕様名 | SR ID | UR ID | リポジトリ | 変更ファイル | 変更シンボル（関数・構造体・定数等） | テストケース |
|-------|--------|-------|-------|-----------|------------|--------------------------------------|------------|
| {SP1} | 古い名前 | {SR1} | {UR1} | repo-a | a.c | foo | TC-001, TC-009 |
| {SP2} | 二つめの仕様 | {SR1} | {UR1} | repo-a | b.c | bar | - |

## 2. SP間修正ファイル衝突チェック（CR内）

| ファイルパス | 修正SP一覧 | 衝突リスク | 備考 |
|------------|----------|----------|------|
| （なし） | - | - | - |

## 3. SR完了確認

| SR ID | SR名 | 対応SP数 | 実装ファイル有無 | 状態 |
|-------|------|---------|--------------|------|
| {SR1} | 下位 | 3 | ✅ あり | ⚠️ 未実装 |

## 4. 変更履歴

| 版数 | 日付 | 変更内容 |
|------|------|----------|
| 1.0 | 2026-12-01 | 初版作成 |
"""

TSP_TCS = """# テスト仕様書

## 3. テストケース

| TC番号 | テスト項目 |
|---|---|
| TC-001 | a |
| TC-002 | b |
"""


class BackupTest(Base):
    def test_copies_with_relative_path_and_numbering(self):
        self.add_chd("repo-a")
        code, out, err = run("backup", "--cr-path", self.cp, "--files",
                             f"06_design/repo-a/CHD-{UR1}.md,06_design/repo-a/none.md", "--today", "2026-12-20")
        self.assertEqual(code, 0, err)
        self.assertEqual(out["backup"], "03_change-requirements/work/crs-rewrites/2026-12-20-1")
        self.assertEqual(out["missing"], ["06_design/repo-a/none.md"])
        self.assertTrue((self.cp / out["backup"] / f"06_design/repo-a/CHD-{UR1}.md").exists())
        _, out2, _ = run("backup", "--cr-path", self.cp, "--files", f"06_design/repo-a/CHD-{UR1}.md",
                         "--today", "2026-12-20")
        self.assertTrue(out2["backup"].endswith("2026-12-20-2"))

    def test_outside_is_error(self):
        code, _, err = run("backup", "--cr-path", self.cp, "--files", "../x.md", "--today", "2026-12-20")
        self.assertEqual(code, 1)
        self.assertIn("外", err)

    def test_nothing_to_copy(self):
        _, out, _ = run("backup", "--cr-path", self.cp, "--files", "none.md", "--today", "2026-12-20")
        self.assertIsNone(out["backup"])


class ChdDiffTest(Base):
    def setUp(self):
        super().setUp()
        self.write("06_design/repo-a/CHD-CR-T.md", index([f"CHD-{UR1}.md", f"CHD-{UR1}-2.md"]))
        self.write(f"06_design/repo-a/CHD-{UR1}.md", chd_with_sec6(
            [SP1, SP2], [(SP1, "a.c", "foo"), (SP1, "a.c", "shared"), (SP2, "b.c", "bar")],
            [("api_x", "変更", "false"), ("api_y", "追加", "false")]))
        self.write(f"06_design/repo-a/CHD-{UR1}-2.md", chd([SP3], [(SP3, "c.c", "baz")]))
        code, out, err = run("backup", "--cr-path", self.cp, "--files", f"06_design/repo-a/CHD-{UR1}.md",
                             "--today", "2026-12-20")
        self.assertEqual(code, 0, err)
        self.bk = out["backup"]

    def diff(self, sps):
        code, out, err = run("chd-diff", "--cr-path", self.cp, "--cr", CR, "--repo", "repo-a",
                             "--backup", self.bk, "--sp-ids", ",".join(sps))
        self.assertEqual(code, 0, err)
        return out

    def test_rows_and_dropped(self):
        # SP1 の foo を消して qux を足す。shared は SP3（別のファイル）が持つので dropped に入らない
        self.write(f"06_design/repo-a/CHD-{UR1}.md", chd_with_sec6(
            [SP1, SP2], [(SP1, "a.c", "qux"), (SP2, "b.c", "bar")],
            [("api_x", "変更（仕様: 新しい）", "true"), ("api_z", "追加", "false")]))
        self.write(f"06_design/repo-a/CHD-{UR1}-2.md", chd([SP3], [(SP3, "c.c", "baz"), (SP3, "a.c", "shared")]))
        out = self.diff([SP1, SP2])
        self.assertEqual(out["compared"], [f"06_design/repo-a/CHD-{UR1}.md"])
        s1 = out["sps"][SP1]
        self.assertEqual(s1["added"], [["a.c", "qux"]])
        self.assertEqual(s1["removed"], [["a.c", "foo"], ["a.c", "shared"]])
        self.assertEqual([(d["symbol"], d["kind"], d["content"]) for d in s1["dropped"]], [("foo", "関数", "振る舞い")])
        s2 = out["sps"][SP2]
        self.assertEqual(len(s2["before_rows"]), 1)
        self.assertEqual(s2["before_rows"], s2["after_rows"])
        self.assertEqual(s2["added"], [])
        sec6 = out["sec6"][0]
        self.assertEqual([r[1] for r in sec6["added"]], ["`api_z`"])
        self.assertEqual([r[1] for r in sec6["removed"]], ["`api_y`"])
        self.assertEqual([c["name"] for c in sec6["changed"]], ["api_x"])

    def dropped(self, before, after):
        path = f"06_design/repo-a/CHD-{UR1}.md"
        self.write(path, chd([SP1, SP2], before))
        _, out, _ = run("backup", "--cr-path", self.cp, "--files", path, "--today", "2026-12-21")
        self.bk = out["backup"]
        self.write(path, chd([SP1, SP2], after))
        return [(d["change_file"], d["symbol"]) for d in self.diff([SP1])["sps"][SP1]["dropped"]]

    def test_undecided_rows_resolved_are_not_dropped(self):
        for name, before, after, want in (
                ("- を識別子に", [(SP1, "a.c", "-")], [(SP1, "a.c", "f")], []),
                ("- を消した", [(SP1, "a.c", "-")], [(SP1, "b.c", "f")], [("a.c", "-")]),
                ("識別子の行は他の SP だけ", [(SP1, "a.c", "-")], [(SP2, "a.c", "f")], [("a.c", "-")]),
                ("型名をメンバーに", [(SP1, "a.c", "T")], [(SP1, "a.c", "T::x")], []),
                ("メンバーは前からある", [(SP1, "a.c", "T"), (SP1, "a.c", "T::x")], [(SP1, "a.c", "T::x")], [("a.c", "T")]),
                ("名前の前方一致だけ", [(SP1, "a.c", "T")], [(SP1, "a.c", "Tx::y")], [("a.c", "T")])):
            with self.subTest(name):
                self.assertEqual(self.dropped(before, after), want)

    def test_missing_backup_dir_is_error(self):
        code, _, _ = run("chd-diff", "--cr-path", self.cp, "--cr", CR, "--repo", "repo-a",
                         "--backup", "nowhere", "--sp-ids", SP1)
        self.assertEqual(code, 1)


class TmSyncTest(Base):
    def setUp(self):
        super().setUp()
        self.write("03_change-requirements/TM-CR-T.md", TM_TEXT)
        self.write("09_test-spec/repo-a/TSP-CR-T.md", TSP_TCS)

    def sync(self, sps):
        code, out, err = run("tm-sync", "--cr-path", self.cp, "--cr", CR, "--repos", "repo-a,cross",
                             "--sp-ids", ",".join(sps), "--today", "2026-12-20")
        self.assertEqual(code, 0, err)
        return out, (self.cp / "03_change-requirements/TM-CR-T.md").read_text(encoding="utf-8")

    def test_rebuilds_rows_keeps_tcs_and_drops_missing(self):
        self.add_chd("repo-a", sec4=[(SP1, "a.c", "foo"), (SP1, "b.c", "foo2"), (SP2, "b.c", "bar")])
        out, text = self.sync([SP1])
        self.assertTrue(out["changed"])
        self.assertEqual(out["synced"], [SP1])
        self.assertIn(f"| {SP1} | 一つめの仕様 | {SR1} | {UR1} | repo-a | a.c | foo | TC-001 |", text)
        self.assertIn(f"| {SP1} | 一つめの仕様 | {SR1} | {UR1} | repo-a | b.c | foo2 | repo-a/TC-001 |", text)
        self.assertNotIn("古い名前", text)
        self.assertNotIn("TC-009", text)
        self.assertIn(f"| b.c | {SP1}, {SP2} | ⚠️ 要確認 | - |", text)
        self.assertNotIn("（なし）", text)
        self.assertIn("| 1.1 | 2026-12-20 |", text)
        self.assertIn("**版数：** 1.1", text)
        self.assertTrue((self.cp / out["backup"] / "03_change-requirements/TM-CR-T.md").exists())

    def test_repo_prefixed_tcs(self):
        """repo 名の付いた TC は、その repo（--repos に無い repo・cross を含む）の TSP で残すかを決める。"""
        self.write("09_test-spec/repo-b/TSP-CR-T.md", TSP_TCS.replace("TC-002", "TC-009"))
        self.write("09_test-spec/cross/TSP-CR-T-cross.md", TSP_TCS)
        tcs = ("repo-a/TC-001, repo-a/TC-009, repo-b/TC-009, repo-b/TC-002, cross/TC-002, cross/TC-009, "
               "repo-c/TC-009, TC-002, TC-009")
        self.write("03_change-requirements/TM-CR-T.md", TM_TEXT.replace("TC-001, TC-009", tcs))
        self.add_chd("repo-a", sec4=[(SP1, "a.c", "foo"), (SP2, "b.c", "bar")])
        _, text = self.sync([SP1])
        self.assertIn("| foo | repo-a/TC-001, repo-b/TC-009, cross/TC-002, repo-c/TC-009, TC-002 |", text)

    def test_no_change_rows_gives_dash_and_clears_conflict(self):
        tm = TM_TEXT.replace("| （なし） | - | - | - |", f"| a.c | {SP1}, {SP2} | ⚠️ 要確認 | 調整済み |").replace(
            f"| {SP2} | 二つめの仕様 | {SR1} | {UR1} | repo-a | b.c | bar | - |",
            f"| {SP2} | 二つめの仕様 | {SR1} | {UR1} | repo-a | a.c | bar | - |")
        self.write("03_change-requirements/TM-CR-T.md", tm)
        self.add_chd("repo-a", sec4=[(SP1, "-", "-"), (SP2, "a.c", "bar")])
        _, text = self.sync([SP1])
        self.assertIn(f"| {SP1} | 一つめの仕様 | {SR1} | {UR1} | - | - | - | repo-a/TC-001 |", text)
        self.assertNotIn("調整済み", text)
        self.assertIn("| （なし） | - | - | - |", text)

    def test_keeps_note_of_conflict_row(self):
        tm = TM_TEXT.replace("| （なし） | - | - | - |", f"| a.c | {SP1}, {SP2} | ⚠️ 要確認 | 調整済み |").replace(
            f"| {SP2} | 二つめの仕様 | {SR1} | {UR1} | repo-a | b.c | bar | - |",
            f"| {SP2} | 二つめの仕様 | {SR1} | {UR1} | repo-a | a.c | bar | - |")
        self.write("03_change-requirements/TM-CR-T.md", tm)
        self.add_chd("repo-a", sec4=[(SP1, "a.c", "foo"), (SP2, "a.c", "bar")])
        _, text = self.sync([SP1])
        self.assertIn(f"| a.c | {SP1}, {SP2} | ⚠️ 要確認 | 調整済み |", text)

    def test_no_tm(self):
        (self.cp / "03_change-requirements/TM-CR-T.md").unlink()
        code, out, _ = run("tm-sync", "--cr-path", self.cp, "--cr", CR, "--repos", "repo-a",
                           "--sp-ids", SP1, "--today", "2026-12-20")
        self.assertEqual(code, 0)
        self.assertFalse(out["changed"])

    def test_renamed_file_keeps_tcs_of_sp(self):
        self.write("03_change-requirements/TM-CR-T.md", TM_TEXT.replace("TC-001, TC-009", "cross/TC-002, TC-001, TC-009"))
        self.add_chd("repo-a", sec4=[(SP1, "new.c", "foo"), (SP2, "b.c", "bar")])
        _, text = self.sync([SP1])
        self.assertIn("| repo-a | new.c | foo | repo-a/TC-001, cross/TC-002 |", text)

    def test_sp_ids_and_all_are_exclusive(self):
        for extra in ([], ["--sp-ids", SP1, "--all"]):
            with self.subTest(extra), contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as e:
                mod.main(["tm-sync", "--cr-path", str(self.cp), "--cr", CR, "--repos", "repo-a",
                          "--today", "2026-12-20", *extra])
            self.assertEqual(e.exception.code, 2)


CRS_31 = f"""
### 3.1. TM

| 仕様ID | 設計 | 実装 | テスト |
|---|---|---|---|
| {SP1} | ⬜ | ⬜ | ✅ |
| {SP2} | ⬜ | ⬜ | ⬜ |
| {SP3} | ✅ | ✅ | ⬜ |

## 4. 変更履歴

| 版数 | 日付 | 変更内容 |
|---|---|---|
| 1.0 | 2026-12-01 | 初版作成 |
"""


class TmSyncAllTest(Base):
    """tm-sync --all。同じ名前のファイル a.c が2つの repo にある。"""

    def setUp(self):
        super().setUp()
        self.tm = self.cp / "03_change-requirements/TM-CR-T.md"
        self.crs = self.cp / "03_change-requirements/CRS-CR-T.md"
        self.write("03_change-requirements/CRS-CR-T.md", crs_text() + CRS_31)
        self.write("03_change-requirements/TM-CR-T.md", TM_TEXT.replace(
            f"| {SP2} | 二つめの仕様 | {SR1} | {UR1} | repo-a | b.c | bar | - |",
            f"| {SP2} | 二つめの仕様 | {SR1} | {UR1} | repo-b | a.c | bar | repo-b/TC-005 |").replace(
            "| （なし） | - | - | - |", f"| repo-a: `a.c` | {SP1}, {SP2} | ⚠️ 要確認 | 古い |"))
        self.add_chd("repo-a", sec4=[(SP1, "a.c", "foo")])
        self.add_chd("repo-b", sec4=[(SP2, "a.c", "bar"), (SP3, "-", "-")])

    def all(self, repos="repo-a,repo-b,cross", want=0):
        code, out, err = run("tm-sync", "--cr-path", self.cp, "--cr", CR, "--repos", repos, "--all",
                             "--today", "2026-12-20")
        self.assertEqual(code, want, err)
        return out

    def test_rebuilds_all(self):
        out = self.all()
        tm, crs = self.tm.read_text(encoding="utf-8"), self.crs.read_text(encoding="utf-8")
        self.assertEqual((out["changed"], out["crs_changed"], out["missing"]), (True, True, False))
        self.assertEqual((out["no_design"], out["conflicts"], out["unfinished_srs"]), ([], [], [SR1]))
        self.assertIn("| repo-b | a.c | bar | repo-b/TC-005 |", tm)
        self.assertIn(f"| {SP3} | 三つめの仕様 | {SR1} | {UR1} | - | - | - | - |", tm)
        self.assertNotIn("古い", tm)
        self.assertIn("| （なし） |", tm)
        self.assertIn("CHD §4 に合わせて全体を作り直した", tm)
        self.assertIn(f"| {SP1} | ✅ | ✅ | ✅ |", crs)
        self.assertIn(f"| {SP3} | ✅ | ⬜ | ⬜ |", crs)   # §4 に行はあるが、変更ファイルが無い
        self.assertIn("| 1.1 | 2026-12-20 | TM生成に伴い", crs)
        for name in ("TM", "CRS"):
            self.assertTrue((self.cp / out["backup"] / f"03_change-requirements/{name}-CR-T.md").exists())

    def test_second_run_changes_nothing(self):
        self.all()
        before = self.tm.read_bytes(), self.crs.read_bytes()
        out = self.all()
        self.assertEqual((out["changed"], out["crs_changed"], out["backup"]), (False, False, None))
        self.assertEqual((self.tm.read_bytes(), self.crs.read_bytes()), before)

    def test_reports_no_design_and_conflicts(self):
        self.add_chd("repo-b", sec4=[(SP2, "a.c", "bar"), (SP1, "a.c", "x")])
        out = self.all()
        self.assertEqual(out["no_design"], [SP3])
        self.assertEqual(out["conflicts"], [{"repo": "repo-b", "file": "a.c", "sp_ids": [SP1, SP2]}])
        self.assertIn(f"| repo-b: a.c | {SP1}, {SP2} | ⚠️ 要確認 |", self.tm.read_text(encoding="utf-8"))

    def test_missing_tm_writes_nothing(self):
        self.tm.unlink()
        before = self.crs.read_bytes()
        self.assertTrue(self.all()["missing"])
        self.assertEqual(self.crs.read_bytes(), before)
        self.assertFalse(self.tm.exists())

    def test_missing_crs_table_writes_nothing(self):
        self.set_crs()
        before = self.tm.read_bytes()
        code, _, err = run("tm-sync", "--cr-path", self.cp, "--cr", CR, "--repos", "repo-a,repo-b", "--all",
                           "--today", "2026-12-20")
        self.assertEqual(code, 1)
        self.assertIn("3.1", err)
        self.assertEqual(self.tm.read_bytes(), before)


class RecordAfterFixTest(Base):
    def test_recorded_fix_is_not_listed_again(self):
        self.add_chd("repo-a")
        self.record("chd:repo-a")
        self.write("09_test-spec/repo-a/TSP-CR-T.md", TSP)
        self.record("tsp:repo-a", "--from", "chd:repo-a")
        self.set_crs(sp1_after="値を 20 にする")
        self.assertIn(("chd:repo-a", SP1), self.rewritten(self.scan()))
        self.record("chd:repo-a", "--sp-ids", SP1)
        self.record("tsp:repo-a", "--sp-ids", SP1, "--from", "chd:repo-a")
        self.assertEqual(self.scan()["rewritten"], [])
