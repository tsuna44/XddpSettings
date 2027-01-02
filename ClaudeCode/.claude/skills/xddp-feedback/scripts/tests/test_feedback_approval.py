import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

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


if __name__ == "__main__":
    unittest.main()
