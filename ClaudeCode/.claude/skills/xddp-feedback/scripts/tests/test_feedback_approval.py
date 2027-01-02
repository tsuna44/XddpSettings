import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import feedback_approval as mod  # noqa: E402

CR = "CR-1"
CHD = "CHD-CR-1-UR-001.md"
SP = "CR-1-SP-001-001.010"
EMPTY = {"rows": [], "unstated": [], "contradicts": [], "nothing_left": []}


def row(no, text, kind="正常系", sp=SP, cand="-"):
    return f"| {no} | {text} | {kind} | {sp} | {cand} |\n"


def chd(rows, rows71="なし\n"):
    if isinstance(rows71, list):
        rows71 = ("| 回帰の候補 | 起点（変更シンボル） | 確認しなかった理由 |\n|---|---|---|\n"
                  + "".join("| " + " | ".join(r) + " |\n" for r in rows71))
    return ("# 変更設計書\n\n## 6. その他\n\n| # | x |\n|---|---|\n| 1 | y |\n\n## 7. 確認項目（テスト観点）\n\n> 注記\n\n"
            "| # | 確認内容 | 確認種別 | 対応SP番号 | 回帰の候補 |\n|---|---|---|---|---|\n" + "".join(rows)
            + "\n### 7.1 回帰の候補のうち確認項目にしなかったもの\n\n" + rows71 + "\n## 8. 気づき\n\n| # | z |\n|---|---|\n| 9 | z |\n")


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.cr_path = Path(tmp.name) / "CR-1"
        self.dir = self.cr_path / "06_design" / "app"
        self.work = self.dir / "work" / "feedback-code"
        self.work.mkdir(parents=True)

    def put(self, old, new, report=EMPTY, name=CHD):
        (self.dir / name).write_text(old, encoding="utf-8")
        (self.dir / f"{name}.pending").write_text(new, encoding="utf-8")
        if report is not None:
            text = report if isinstance(report, str) else json.dumps(report, ensure_ascii=False)
            (self.work / f"{name}.report.json").write_text(text, encoding="utf-8")

    def run_cmd(self, cmd, *extra, files=(CHD,), code=0):
        argv = [cmd, "--cr", CR, "--cr-path", str(self.cr_path), "--repo", "app"]
        for f in files:
            argv += ["--file", str(self.dir / f)]
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            rc = mod.main(argv + list(extra))
        self.assertEqual(rc, code, err.getvalue())
        return out.getvalue() if code == 0 else err.getvalue()

    def data(self):
        return json.loads((self.work / "approval.json").read_text(encoding="utf-8"))["chds"]


class ScreenDiffTest(Base):
    def test_changed_added_removed(self):
        self.put(chd([row(1, "a"), row(2, "b"), row(3, "c")]), chd([row(1, "a"), row(2, "B"), row(4, "d", "異常系")]),
                 {**EMPTY, "rows": [{"no": "#2", "reason": "値を変えた"}, {"no": 4, "reason": "足りない"}]})
        out = self.run_cmd("screen")
        self.assertTrue(out.startswith(f"📄 承認の内容の全文: {self.work / 'approval.md'}\n\n> "))
        self.assertIn("直した 1・足した 1・消えた 1", out)
        self.assertIn("> **#2（正常系）直した** — 理由: 値を変えた\n> - 元: b\n> - 新: B\n", out)
        self.assertIn("> **#4（異常系）足した** — 理由: 足りない\n> - 新: d\n", out)
        self.assertIn("> **#3（正常系）⚠️ 消えた** — 理由: ⚠️ 報告なし\n> - 元: c", out)
        self.assertNotIn("#1（", out)
        self.assertNotIn("確かめてほしいこと", out)
        self.assertEqual({k: self.data()[0][k] for k in ("report", "changed", "added", "removed")},
                         {"report": "ok", "changed": ["2"], "added": ["4"], "removed": ["3"]})

    def test_file_has_same_lines_as_screen(self):
        self.put(chd([row(1, "a")]), chd([row(1, "b")]))
        out = self.run_cmd("screen")
        body = "".join(line[2:] if line.startswith("> ") else line[1:] for line in out.splitlines(True)[2:])
        self.assertEqual(body, (self.work / "approval.md").read_text(encoding="utf-8"))

    def test_only_sp_column_changed(self):
        self.put(chd([row(1, "a", "回帰")]), chd([row(1, "a", "回帰", "CR-1-SP-001-001.020")]))
        out = self.run_cmd("screen")
        self.assertIn("> - 確認内容（変化なし）: a\n> - 対応SP番号: CR-1-SP-001-001.010 → CR-1-SP-001-001.020", out)
        self.assertNotIn("変わってはならない", out)

    def test_names_and_lines_only(self):
        self.put(chd([row(1, "x（src/old.py:3-4・:9）と old.py", "回帰", cand="`src/old.py`")]),
                 chd([row(1, "x（src/new.py:5-6・:10）と new.py", "回帰", cand="`src/new.py`")]))
        out = self.run_cmd("screen", "--renamed", "src/old.py=src/new.py")
        self.assertIn("> **名前・行番号だけが変わった行**\n> - #1: `src/old.py:3-4` → `src/new.py:5-6`、`:9` → `:10`、"
                      "`old.py` → `new.py`、`src/old.py` → `src/new.py`", out)
        self.assertNotIn("元:", out)
        self.assertNotIn("変わってはならない", out)

    def test_without_renamed_shows_full_text(self):
        self.put(chd([row(1, "src/old.py:3", "回帰")]), chd([row(1, "src/new.py:5", "回帰")]))
        out = self.run_cmd("screen")
        self.assertIn("> - 元: src/old.py:3\n> - 新: src/new.py:5", out)
        self.assertIn("変わってはならないとしていた", out)

    def test_time_and_similar_name_are_not_minor(self):
        for a, b in (("12:30 に送る", "12:45 に送る"), ("src/old.pyc", "src/new.pyc"), ("my_old.py", "my_new.py"),
                     ("値:3", "値:4")):
            with self.subTest(a=a):
                self.put(chd([row(1, a)]), chd([row(1, b)]))
                self.assertIn(f"> - 元: {a}\n> - 新: {b}", self.run_cmd("screen", "--renamed", "src/old.py=src/new.py"))

    def test_file_name_added_to_line_number(self):
        self.put(chd([row(1, "x（:33）", "回帰"), row(2, "a.py:3")]), chd([row(1, "x（src/new.py:37）", "回帰"), row(2, "b.py:3")]))
        out = self.run_cmd("screen")
        self.assertIn("> - #1: `:33` → `src/new.py:37`", out)
        self.assertNotIn("変わってはならない", out)
        self.assertIn("> - 元: a.py:3\n> - 新: b.py:3", out)

    def test_same_basename_in_two_renames(self):
        self.put(chd([row(1, "main.c:1")]), chd([row(1, "b.c:1")]))
        out = self.run_cmd("screen", "--renamed", "a/main.c=a/b.c", "--renamed", "x/main.c=x/y.c")
        self.assertIn("> - 元: main.c:1", out)

    def test_regression_warning(self):
        self.put(chd([row(1, "変えない", "回帰"), row(2, "p")]), chd([row(1, "変えた", "回帰"), row(2, "q")]))
        self.assertIn(f"意図した変更かを確かめてください: {CHD} #1\n", self.run_cmd("screen"))

    def test_71(self):
        old = [["`src/old.c`", "f", "src/old.c:3 は呼ばない"], ["`b.c`", "g", "使わない"]]
        new = [["`src/new.c`", "f", "src/new.c:3 は呼ばない"], ["`b.c`", "g", "使う"]]
        self.put(chd([row(1, "a")], old), chd([row(1, "a")], new))
        out = self.run_cmd("screen", "--renamed", "src/old.c=src/new.c")
        self.assertIn("§7.1 は 2", out)
        self.assertIn("> - §7.1 `src/new.c`: `src/old.c` → `src/new.c`、`src/old.c:3` → `src/new.c:3`", out)
        self.assertIn("> **§7.1 `b.c` 直した** — ⚠️ 名前のほかも変わっています\n> - 元: 使わない\n> - 新: 使う", out)

    def test_no_change(self):
        self.put(chd([row(1, "a")]), chd([row(1, "a")]))
        self.assertTrue(self.run_cmd("screen").endswith("\n\n> ## app: 確認項目の変化はありません\n"))

    def test_escaped_pipe(self):
        self.put(chd([row(1, r"a \| b")]), chd([row(1, r"a \| c")]))
        self.assertIn("> - 元: a | b\n> - 新: a | c", self.run_cmd("screen"))

    def test_duplicate_numbers(self):
        self.put(chd([row(1, "a")]), chd([row(1, "a"), row(1, "b")]))
        out = self.run_cmd("screen")
        self.assertIn("⚠️ 番号が重なっています: #1", out)
        self.assertIn("> - 新: b", out)

    def test_unreadable_table(self):
        self.put(chd([row(1, "a")]), "# 変更設計書\n", {**EMPTY, "nothing_left": [{"rows": ["1"], "note": "消えた機能"}]})
        out = self.run_cmd("screen")
        self.assertIn(f"⚠️ {CHD}: 確認項目の表を読めません", out)
        self.assertIn(f"{CHD}.pending`", out)
        self.assertIn("消えた機能", out)
        self.assertNotIn("番号が確認項目の表にありません", out)

    def test_two_chds(self):
        name2 = "CHD-CR-1-UR-002.md"
        self.put(chd([row(1, "a")]), chd([row(1, "b")]))
        self.put(chd([row(1, "c")]), chd([row(1, "c"), row(2, "d")]), name=name2)
        out = self.run_cmd("screen", files=(CHD, name2))
        self.assertIn("直した 1・足した 1", out)
        self.assertLess(out.index(f"### {CHD}"), out.index(f"### {name2}"))
        self.assertEqual([c["chd"] for c in self.data()], [CHD, name2])


class ScreenReportTest(Base):
    REPORT = {"rows": [],
              "unstated": [{"rows": ["2"], "sp": SP, "section": "3.1", "behavior": "空なら既定値を使う", "reason": "現場の要望"}],
              "contradicts": [{"rows": ["1"], "behavior": "", "sp": SP, "sp_says": "出さない", "code_does": "出す"},
                              {"rows": [], "behavior": "上限を超えると止まる", "sp": SP, "sp_says": "続ける", "code_does": "止まる"}],
              "nothing_left": [{"rows": ["3"], "note": "機能が無くなった"}]}

    def test_asks(self):
        self.put(chd([row(1, "a"), row(3, "c")]), chd([row(1, "a"), row(3, "c"), row(2, "b")]), self.REPORT)
        out = self.run_cmd("screen")
        self.assertIn(f"> - {CHD} #2（{SP}）: 空なら既定値を使う。理由: 現場の要望\n", out)
        self.assertIn("**#2（正常系）足した** — 理由: 現場の要望", out)
        self.assertIn(f"> - {CHD} #1（{SP}）\n>   - SP: 出さない\n>   - コード: 出す\n", out)
        self.assertIn(f"> - {CHD} （番号の報告なし）（{SP}）: 上限を超えると止まる\n", out)
        self.assertEqual(out.count("承認せずにコードを直してから `/xddp-feedback CR-1 code`"), 2)
        self.assertIn(f"> - {CHD} #3: 機能が無くなった", out)
        self.assertLess(out.index("確かめてほしいこと"), out.index("確認項目の変化"))
        self.assertEqual({k: self.data()[0][k] for k in ("unstated", "contradicts", "nothing_left")},
                         {k: self.REPORT[k] for k in ("unstated", "contradicts", "nothing_left")})

    def test_unknown_number(self):
        self.put(chd([row(1, "a")]), chd([row(1, "b")]), {**EMPTY, "rows": [{"no": "8", "reason": "r"}]})
        self.assertIn(f"⚠️ 報告の番号が確認項目の表にありません\n> - {CHD} #8（直した・足した行）: r", self.run_cmd("screen"))

    def test_unreadable_report(self):
        broken = (None, "{", "[]", json.dumps({"rows": []}), json.dumps({**EMPTY, "contradicts": ["x"]}))
        for report in broken:
            with self.subTest(report=report):
                self.put(chd([row(1, "a")]), chd([row(1, "b")]), report)
                out = self.run_cmd("screen")
                self.assertIn("⚠️ エージェントの報告を読めません", out)
                self.assertIn("> - 新: b", out)
                self.assertEqual(self.data()[0]["report"], "unreadable")
                self.assertIn(f"確かめられていません: {CHD}", self.run_cmd("final"))

    def test_stale_report(self):
        self.put(chd([row(1, "a")]), chd([row(1, "b")]), self.REPORT)
        os.utime(self.work / f"{CHD}.report.json", (1, 1))
        out = self.run_cmd("screen")
        self.assertIn("⚠️ 前の回の報告かもしれません", out)
        self.assertIn("空なら既定値を使う", out)
        self.assertEqual(self.data()[0]["report"], "stale")

    def test_failure_leaves_no_old_list(self):
        self.put(chd([row(1, "a")]), chd([row(1, "b")]))
        for extra, files in ((("--renamed", "x"), (CHD,)), ((), ("none.md",))):
            with self.subTest(extra=extra):
                self.run_cmd("screen")
                self.run_cmd("screen", *extra, files=files, code=2)
                self.assertFalse((self.work / "approval.json").exists())
                self.assertFalse((self.work / "approval.md").exists())


class FinalTest(Base):
    def setUp(self):
        super().setUp()
        self.name2 = "CHD-CR-1-UR-002.md"
        self.put(chd([row(1, "a")]), chd([row(1, "b"), row(2, "c")]), ScreenReportTest.REPORT)
        self.put(chd([row(1, "a")]), chd([row(1, "a")]), name=self.name2)
        self.run_cmd("screen", files=(CHD, self.name2))

    def test_all(self):
        out = self.run_cmd("final", files=())
        self.assertIn(f"> - {CHD}: 直した #1、足した #2\n> - {self.name2}: 変化なし\n", out)
        self.assertIn(">   - コード: 出す\n", out)
        self.assertIn(f"> - {CHD} #3: 機能が無くなった", out)
        self.assertIn("`/xddp-revise CR-1 design app`", out)
        self.assertNotIn("TSP", out)

    def test_only_approved_file(self):
        out = self.run_cmd("final", files=(self.name2,))
        self.assertNotIn(CHD, out)
        self.assertNotIn("直し方", out)

    def test_tsp_guide(self):
        tsp = self.cr_path / "09_test-spec" / "app" / "TSP-CR-1.md"
        tsp.parent.mkdir(parents=True)
        tsp.write_text("x", encoding="utf-8")
        self.assertIn("`/xddp-revise CR-1 test app`", self.run_cmd("final", files=()))
        self.assertNotIn("TSP", self.run_cmd("final", files=(self.name2,)))

    def test_errors(self):
        self.assertIn("none.md", self.run_cmd("final", files=("none.md",), code=2))
        (self.work / "approval.json").unlink()
        self.run_cmd("final", files=(), code=2)


class ReviewBase(Base):
    REVIEW = "# レビュー結果\n\n**レビュー回数：** {}回目\n"

    def setUp(self):
        super().setUp()
        crs = self.cr_path / "03_change-requirements" / "CRS-CR-1.md"
        crs.parent.mkdir(parents=True)
        crs.write_text("## 2. 変更要求仕様\n\n### ＜機能＞\n\n#### CR-1-UR-001 要求\n\n##### ＜操作＞\n\n"
                       "###### CR-1-SR-001-001 要求\n\n**＜基本＞**\n\n- **CR-1-SP-001-001.010**: 仕様\n", encoding="utf-8")

    def paths(self, name=CHD):
        review = name.replace("CHD-", "06_design-review-")
        return self.dir / name, self.dir / f"{name}.pending", self.dir / "review" / review, self.work / review

    def put_review(self, n, name=CHD):
        p = self.paths(name)[2]
        p.parent.mkdir(exist_ok=True)
        p.write_text(self.REVIEW.format(n), encoding="utf-8")

    def prepare(self, files=(CHD,)):
        return json.loads(self.run_cmd("prepare", files=files))


class PrepareTest(ReviewBase):
    def test_names_and_round(self):
        batch = "CHD-CR-1-UR-002-2.md"
        self.put("a", "b")
        self.put("a", "b", name=batch)
        self.put_review(3)
        got = self.prepare((CHD, batch))
        self.assertEqual([(c["ur_id"], c["round"]) for c in got["chds"]], [("CR-1-UR-001", 4), ("CR-1-UR-002", 1)])
        self.assertEqual([c["draft_review"] for c in got["chds"]], [str(self.paths(n)[3]) for n in (CHD, batch)])
        self.assertEqual(self.paths()[3].read_text(encoding="utf-8"), self.REVIEW.format(3))
        self.assertFalse(self.paths(batch)[3].exists())
        self.assertNotIn("sha256", got["chds"][0])
        self.assertEqual(got["warnings"], [])

    def test_round_unreadable(self):
        self.put("a", "b")
        self.put_review("x")
        got = self.prepare()
        self.assertIsNone(got["chds"][0]["round"])
        self.assertEqual(len(got["warnings"]), 1)

    def test_previous_run_is_cleared(self):
        other = "CHD-CR-1-UR-002.md"
        self.put("a", "b")
        self.put("a", "b", name=other)
        self.prepare((CHD, other))
        self.paths()[3].write_text("前の回の案", encoding="utf-8")
        self.prepare()
        self.assertFalse(self.paths()[3].exists())
        self.assertEqual(list(mod._review_records(self.work)), [CHD])

    def test_completes_ids_and_keeps_time(self):
        report = {**EMPTY, "unstated": [{"rows": [2], "sp": "SP-001-001.010", "behavior": "出す", "reason": "r"}]}
        self.put(chd([row(1, "a")]), chd([row(1, "a"), row(2, "SP-001-001.010 を見る")]), report)
        old, pending, review, _ = self.paths()
        rep = self.work / f"{CHD}.report.json"
        self.put_review(1)
        before = old.read_bytes(), review.read_bytes()
        os.utime(pending, (1000, 1000))
        os.utime(rep, (1001, 1001))
        got = self.prepare()
        self.assertEqual(got["chds"][0]["completed"], [{"id": "SP-001-001.010", "count": 1}])
        self.assertIn(f"{SP} を見る", pending.read_text(encoding="utf-8"))
        self.assertEqual(json.loads(rep.read_text(encoding="utf-8"))["unstated"][0]["sp"], SP)
        self.assertEqual((pending.stat().st_mtime, rep.stat().st_mtime), (1000, 1001))
        self.assertEqual((old.read_bytes(), review.read_bytes()), before)
        out = self.run_cmd("screen")
        self.assertNotIn("前の回の報告", out)
        self.assertTrue(out.rstrip().endswith(f"> ℹ️ 省かれていた SP 番号を補いました: {CHD} 1 か所"), out)

    def test_broken_report_is_completed_as_text(self):
        self.put("a", "b", report='{"rows": [ "SP-001-001.010", }')
        self.prepare()
        self.assertIn(f'"{SP}"', (self.work / f"{CHD}.report.json").read_text(encoding="utf-8"))

    def test_screen_without_completion(self):
        self.put(chd([row(1, "a")]), chd([row(1, "b")]))
        self.assertNotIn("補いました", self.run_cmd("screen"))
        self.prepare()
        self.assertNotIn("補いました", self.run_cmd("screen"))

    def test_errors_write_nothing(self):
        self.put("a", "b")
        self.put_review(1)
        for bad in ("CHD-CR-1-cross.md", "CHD-CR-10-UR-001.md", "CHD-CR-1-UR-009.md"):
            self.run_cmd("prepare", files=(CHD, bad), code=2)
        self.assertFalse(self.paths()[3].exists())
        self.assertFalse((self.work / "reviews.json").exists())

    def test_other_repo_file(self):
        other = self.dir.parent / "lib"
        other.mkdir()
        for n in (CHD, f"{CHD}.pending"):
            (other / n).write_text("x", encoding="utf-8")
        self.run_cmd("prepare", files=(f"../lib/{CHD}",), code=2)


class ApproveTest(ReviewBase):
    def ready(self, name=CHD, files=None):
        self.put("元", "案", name=name)
        self.put_review(1, name)
        self.prepare(files or (name,))
        self.paths(name)[3].write_text(self.REVIEW.format(2), encoding="utf-8")

    def check(self, review, name=CHD):
        chd_file, pending, formal, _ = self.paths(name)
        self.assertEqual(chd_file.read_text(encoding="utf-8"), "案")
        self.assertFalse(pending.exists())
        self.assertEqual(formal.read_text(encoding="utf-8") if formal.exists() else None, review)

    def test_moves_both(self):
        self.ready()
        self.assertIn("✅", self.run_cmd("approve"))
        self.check(self.REVIEW.format(2))
        self.assertFalse(self.paths()[3].exists())

    def test_no_formal_review_before(self):
        self.put("元", "案")
        self.prepare()
        self.paths()[3].write_text("新", encoding="utf-8")
        self.run_cmd("approve")
        self.check("新")

    def test_formal_changed_while_waiting(self):
        self.ready()
        self.put_review("人が直した")
        out = self.run_cmd("approve")
        self.assertIn("⚠️", out)
        self.assertIn("上書きされます", out)
        self.check(self.REVIEW.format("人が直した"))
        self.assertTrue(self.paths()[3].exists())

    def test_review_not_written(self):
        self.ready()
        self.paths()[3].write_text(self.REVIEW.format(1), encoding="utf-8")
        self.assertIn("書かれていません", self.run_cmd("approve"))
        self.check(self.REVIEW.format(1))

    def test_no_review_at_all(self):
        self.put("元", "案")
        self.prepare()
        self.assertIn("書かれていません", self.run_cmd("approve"))
        self.check(None)

    def test_no_record(self):
        self.ready()
        (self.work / "reviews.json").unlink()
        self.assertIn("記録がありません", self.run_cmd("approve"))
        self.check(self.REVIEW.format(1))

    def test_only_given_files(self):
        other = "CHD-CR-1-UR-002.md"
        self.ready(other)
        before = [p.read_bytes() for p in self.paths(other)]
        self.ready()
        self.run_cmd("approve")
        self.assertEqual([p.read_bytes() for p in self.paths(other)], before)

    def test_missing_pending_writes_nothing(self):
        self.ready()
        self.run_cmd("approve", files=(CHD, "CHD-CR-1-UR-002.md"), code=2)
        self.assertEqual(self.paths()[0].read_text(encoding="utf-8"), "元")

    def test_failure_can_be_resumed(self):
        other = "CHD-CR-1-UR-002.md"
        self.put("元", "案", name=other)
        self.ready(files=(CHD, other))
        self.paths(other)[3].write_text("新", encoding="utf-8")
        real = mod._write
        for target in (self.paths(other)[0], self.paths(other)[2]):  # CHD の書き込み、レビューの書き込み
            def fail(path, data, target=target):
                if Path(path) == target:
                    raise OSError("失敗")
                real(path, data)
            files = (CHD, other) if self.paths()[1].exists() else (other,)
            with mock.patch.object(mod, "_write", fail):
                err = self.run_cmd("approve", files=files, code=2)
            self.assertIn(f"残っている CHD: {other}", err)
            self.assertTrue(self.paths(other)[1].exists())
            self.assertFalse(self.paths(other)[2].exists())
        self.check(self.REVIEW.format(2))
        self.run_cmd("approve", files=(other,))
        self.check("新", other)

    def test_resume_after_review_was_written(self):
        self.ready()
        self.paths()[2].write_text(self.REVIEW.format(2), encoding="utf-8")
        self.assertIn("✅", self.run_cmd("approve"))
        self.check(self.REVIEW.format(2))


class ApproveReportTest(ReviewBase):
    """approve が出す確認項目の報告（final.md・guard.json・stdout）。"""
    OTHER = "CHD-CR-1-UR-002.md"

    def setUp(self):
        super().setUp()
        self.put(chd([row(1, "a")]), chd([row(1, "b")]))
        self.put(chd([row(5, "a")]), chd([row(5, "b")]), name=self.OTHER)
        self.prepare((CHD, self.OTHER))
        self.run_cmd("screen", files=(CHD, self.OTHER))

    def guard(self):
        return json.loads((self.work / "guard.json").read_text(encoding="utf-8"))

    def capture(self, files, code=0):
        """終了コードによらず stdout を返す。"""
        argv = ["approve", "--cr", CR, "--cr-path", str(self.cr_path), "--repo", "app"]
        for f in files:
            argv += ["--file", str(self.dir / f)]
        out = io.StringIO()
        with redirect_stdout(out), redirect_stderr(io.StringIO()):
            self.assertEqual(mod.main(argv), code)
        return out.getvalue()

    def test_same_as_final(self):
        out = self.run_cmd("approve", files=(CHD, self.OTHER))
        final = self.run_cmd("final", files=(CHD, self.OTHER))
        md = (self.work / "final.md").resolve()
        self.assertEqual(out.split("\n")[0], f"確認項目の報告の全文: {md}")
        self.assertTrue(out.endswith(final))
        self.assertEqual("".join(f"> {x}\n" if x else ">\n" for x in md.read_text(encoding="utf-8").rstrip().split("\n")), final)
        g = self.guard()
        self.assertEqual((g["kind"], g["cr"], g["chds"], g["failed"]), ("report", CR, [CHD, self.OTHER], {}))
        self.assertEqual(g["crs"], str((self.cr_path / "03_change-requirements/CRS-CR-1.md").resolve()))
        self.assertIn(f"- {CHD}: 直した #1", g["lines"])

    def test_partial_failure_reports_done_and_retry_merges(self):
        real = mod._write

        def fail(path, data):
            if Path(path).name == self.OTHER:
                raise OSError("失敗")
            real(path, data)
        with mock.patch.object(mod, "_write", fail):
            out = self.capture((CHD, self.OTHER), code=2)
        self.assertIn(f"> - {CHD}: 直した #1", out)
        self.assertNotIn(f"> - {self.OTHER}", out)
        out = self.capture((self.OTHER,))
        self.assertIn(f"> - {CHD}: 直した #1\n> - {self.OTHER}: 直した #5", out)

    def test_previous_round_is_not_mixed(self):
        self.capture((CHD,))
        self.put(chd([row(5, "a")]), chd([row(5, "c")]), name=self.OTHER)
        self.run_cmd("screen", files=(self.OTHER,))
        self.assertNotIn(f"- {CHD}", self.capture((self.OTHER,)))

    def test_unreadable_approval_still_applies_and_writes_guard(self):
        (self.work / "approval.json").unlink()
        out = self.capture((CHD,))
        self.assertIn(f"> ⚠️ {CHD}: 確認項目の報告を作れませんでした（approval.json を読めません", out)
        self.assertTrue(out.startswith("確認項目の報告の全文: "))
        self.assertFalse((self.dir / f"{CHD}.pending").exists())
        self.assertIsNone(self.guard()["approval_sha256"])
        self.capture((self.OTHER,))
        self.assertEqual(self.guard()["chds"], [self.OTHER])   # null どうしは同じ回とみなさない

    def test_old_approval_is_not_used(self):
        st = (self.work / "approval.json").stat()
        os.utime(self.dir / f"{CHD}.pending", ns=(st.st_atime_ns, st.st_mtime_ns + 10**9))
        out = self.capture((CHD, self.OTHER))
        self.assertIn(f"⚠️ {CHD}: 確認項目の報告を作れませんでした（approval.json が案より古い）", out)
        self.assertNotIn(f"- {CHD}: 直した", out)
        self.assertIn(f"- {self.OTHER}: 直した #5", out)


class ItemsTest(ReviewBase):
    ITEM = {"kind": "追加SP", "content": "上限を\n10 にする", "basis": "CHD §3.1 [app]", "unstated": False}

    def items(self, data, code=0):
        src = self.cr_path / "03_change-requirements" / "work" / "feedback-items.json"
        src.parent.mkdir(exist_ok=True)
        src.write_text(data if isinstance(data, str) else json.dumps(data, ensure_ascii=False), encoding="utf-8")
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            rc = mod.main(["items", "--cr", CR, "--cr-path", str(self.cr_path), "--file", str(src)])
        self.assertEqual(rc, code, err.getvalue())
        guard = src.with_name("feedback-items-guard.json")
        return out.getvalue(), json.loads(guard.read_text(encoding="utf-8")) if guard.exists() else None

    def test_numbered_list(self):
        out, g = self.items([self.ITEM, {**self.ITEM, "content": "空なら既定値", "unstated": True, "note": "⚠️ 未確認"}])
        self.assertTrue(out.startswith("CRS に足す項目の一覧の全文: /"))
        self.assertIn("> 1. 追加SP: 上限を 10 にする\n>    - 根拠: CHD §3.1 [app]\n> 2. 追加SP: 空なら既定値（SP に記載なし）\n", out)
        self.assertIn(">    - ⚠️ 未確認", out)
        self.assertIn("CHD にだけ残ります", out)
        self.assertIn("よろしいですか？", out)
        self.assertEqual((g["kind"], g["lines"][1]), ("items", "1. 追加SP: 上限を 10 にする"))

    def test_empty(self):
        out, g = self.items([])
        self.assertIn("CRS に足す項目はありません", out)
        self.assertEqual(g["lines"], [])

    def test_errors(self):
        for data in ({}, ["x"], [{"kind": "a", "content": "b", "basis": "c"}], "{"):
            with self.subTest(data):
                self.assertIsNone(self.items(data, code=2)[1])


if __name__ == "__main__":
    unittest.main()
