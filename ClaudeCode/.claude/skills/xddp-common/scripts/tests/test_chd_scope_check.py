import contextlib
import io
import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import chd_scope_check as mod  # noqa: E402
import test_review_context as rcx  # noqa: E402
from test_crs_rewritten_refs import CR, SP1, SP2, UR1  # noqa: E402

REPORT = "08_code-review/SCOPE-CR-T-repo-a.md"
MEMO = "07_coding/CODING-CR-T-repo-a.md"
MEMO_HEAD = "# メモ\n\n## 設計書に無い変更\n\n| ファイル | 種別 | 理由 | 対応する SP |\n|---|---|---|---|\n"
GONE = "CR-T-SP-009-001.010"


class IsTestPathTest(unittest.TestCase):
    def test_paths(self):
        for p in ("tests/a.py", "Tests/a.cs", "App.Tests/a.cs", "x/__mocks__/a.js", "testdata/a.json", "foo_test.go",
                  "src/foo.spec.ts", "FooTest.java", "FooTests.cs", "test_a.py", "a/conftest.py", "spec/a.rb"):
            self.assertTrue(mod.is_test_path(p), p)
        for p in ("vendor/tests/a.py", "node_modules/x/test/a.js", "latest.py", "contest.py", "src/a.c",
                  "testing.md", "Test_a.py"):
            self.assertFalse(mod.is_test_path(p), p)


class Base(rcx.Base):
    BASE = {"src/x.c": "x1\nx2\nx3\n", "src/y.c": "y1\ny2\ny3\n", "src/n.c": "n1\nn2\nn3\n", "tests/test_o.py": "o1\no2\no3\n"}

    def setUp(self):
        super().setUp()
        self.add_chd("repo-a", sps=(), sec4=[(SP1, "src/x.c", "foo")])
        self.repo = self.ws / "repo-a"
        self.repo.mkdir()
        self.init_repo(self.repo, self.BASE)

    def init_repo(self, root, files):
        for n, body in files.items():
            self.put(n, body)
        self.root = root
        self.git("init", "-q")
        self.git("config", "user.email", "t@example.com")
        self.git("config", "user.name", "T")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "base")
        self.write("07_coding/repo-a/work/base-commit.json", json.dumps({"head": self.git("rev-parse", "HEAD").strip()}))

    def git(self, *a):
        return subprocess.run(["git", *a], cwd=self.root, capture_output=True, text=True, check=True).stdout

    def put(self, name, body="new\n"):
        p = self.repo / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body, encoding="utf-8")

    def run_cli(self, *argv, repo="repo-a"):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = mod.main([argv[0], "--cr-path", str(self.cp), "--cr", CR, "--repo", repo, *argv[1:]])
        self.err = err.getvalue()
        return code, json.loads(out.getvalue()) if out.getvalue() else None

    def check(self, repo="repo-a"):
        code, out = self.run_cli("check", repo=repo)
        self.assertEqual(code, 0, self.err)
        return out

    def names(self, out=None):
        out = out or self.check()
        return [x["file"] for x in out["extra"]], [x["file"] for x in out["extra_test"]]

    def revert(self, *files):
        code, out = self.run_cli("revert", *(a for f in files for a in ("--file", f)))
        self.assertEqual(code, 0, self.err)
        return out

    def memo(self, *rows):
        self.write(MEMO, MEMO_HEAD + "".join(f"| {' | '.join(r)} |\n" for r in rows))

    def read(self, rel):
        return (self.cp / rel).read_text(encoding="utf-8")


class CheckTest(Base):
    def test_four_kinds(self):
        self.assertEqual(self.check()["not_changed"], ["src/x.c"])
        self.put("src/x.c")
        (self.repo / "src/y.c").unlink()
        self.put("src/new.c")
        self.put("tests/test_o.py")
        out = self.check()
        self.assertTrue(out["known"])
        self.assertEqual(self.names(out), (["src/new.c", "src/y.c"], ["tests/test_o.py"]))
        self.assertEqual(out["not_changed"], [])
        text = self.read(REPORT)
        self.assertIn("設計書にある変更ファイル: 1 件", text)
        self.assertIn("| `src/new.c` | テスト以外 | ⚠️ 要確認 | 理由の記録なし | - |", text)

    def test_committed_changes_count(self):
        self.put("src/y.c")
        self.git("commit", "-qam", "work")
        self.assertEqual(self.names(), (["src/y.c"], []))

    def test_file_only_in_sec3_is_not_in_design(self):
        p = self.cp / f"06_design/repo-a/CHD-{UR1}.md"
        p.write_text(p.read_text(encoding="utf-8").replace("## 4.", "任意: `tests/test_o.py` に足す\n\n## 4.", 1), encoding="utf-8")
        self.put("tests/test_o.py")
        self.assertEqual(self.names(), ([], ["tests/test_o.py"]))

    def test_repo_prefix_for_existing_and_added_files(self):
        self.add_chd("repo-a", sps=(), sec4=[(SP1, "`repo-a/src/x.c`", "foo"), (SP1, "./repo-a/src/added.c", "bar")])
        self.put("src/x.c")
        self.put("src/added.c")
        out = self.check()
        self.assertEqual((self.names(out), out["not_changed"]), (([], []), []))

    def test_all_content_files_of_a_split_chd(self):
        rows = {"a": "src/x.c", "b": "src/y.c"}
        for k, f in rows.items():
            self.write(f"06_design/repo-a/CHD-{k}.md", rcx.fx.chd((), [(SP1, f, "foo")]))
        self.write(f"06_design/repo-a/CHD-{CR}.md", rcx.fx.index([f"CHD-{k}.md" for k in rows]))
        self.put("src/x.c")
        self.put("src/y.c")
        self.assertEqual(self.names(), ([], []))

    def test_repo_is_subfolder_and_xddp_inside(self):
        (self.ws / "mono/svc").mkdir(parents=True)
        self.repo = self.ws / "mono/svc"
        self.put("../other/o.c", "o\n")
        self.init_repo(self.ws / "mono", self.BASE)
        for d in ("xddp", "baseline_docs"):
            self.put(f"{d}/n.md")
        self.put("src/x.c")
        self.put("src/y.c")
        self.put("../other/o.c")
        (self.ws / "xddp.config.md").write_text(
            "```\nREPOS:\n  repo-a: ./mono/svc\nVCS_TYPE: git\nXDDP_DIR: mono/svc/xddp\nDOCS_DIR: mono/svc/baseline_docs\n```\n",
            encoding="utf-8")
        out = self.check()
        self.assertEqual((self.names(out), out["not_changed"]), ((["src/y.c"], []), []))
        self.revert("src/y.c")
        self.assertEqual((self.repo / "src/y.c").read_text(encoding="utf-8"), self.BASE["src/y.c"])

    def test_ignored_files_and_odd_names(self):
        self.put(".gitignore", "*.o\n")
        self.put("a.o")
        self.put("日本 語[1].c")
        self.assertEqual(self.names(), ([".gitignore", "日本 語[1].c"], []))


class RenameTest(Base):
    def states(self):
        """add していない・add した・コミットした、の3つで同じになることを見る。"""
        before = self.git("status", "--porcelain")
        out = [self.check()]
        self.assertEqual(self.git("status", "--porcelain"), before)
        self.git("add", "-A")
        out.append(self.check())
        self.git("commit", "-qm", "mv")
        out.append(self.check())
        self.assertEqual(out[0], out[1])
        self.assertEqual(out[0], out[2])
        return out[0]

    def mv(self, a, b):
        (self.repo / b).parent.mkdir(parents=True, exist_ok=True)
        (self.repo / a).rename(self.repo / b)

    def test_old_name_in_chd(self):
        self.mv("src/x.c", "src/z.c")
        out = self.states()
        self.assertEqual((self.names(out), out["not_changed"]), (([], []), []))

    def test_new_name_in_chd(self):
        self.add_chd("repo-a", sps=(), sec4=[(SP1, "src/z.c", "foo")])
        self.mv("src/y.c", "src/z.c")
        self.assertEqual(self.names(self.states()), ([], []))

    def test_one_side_is_test(self):
        self.mv("src/y.c", "tests/y.c")
        out = self.states()
        self.assertEqual([(x["old"], x["file"]) for x in out["extra"]], [("src/y.c", "tests/y.c")])
        self.assertIn("`src/y.c` → `tests/y.c`", self.read(REPORT))

    def test_both_sides_are_tests(self):
        self.mv("tests/test_o.py", "tests/test_p.py")
        self.assertEqual(self.names(self.states()), ([], ["tests/test_p.py"]))

    def test_revert_restores_both(self):
        for name in ("src/y.c", "src/w.c"):
            self.mv("src/y.c", "src/w.c")
            out = self.revert(name)
            self.assertEqual(sorted(out["reverted"]), ["src/w.c", "src/y.c"])
            self.assertEqual(self.git("status", "--porcelain"), "")

    def test_revert_after_commit(self):
        self.mv("src/y.c", "src/w.c")
        self.git("add", "-A")
        self.git("commit", "-qm", "mv")
        self.revert("src/w.c")
        self.assertEqual(self.names(), ([], []))
        self.assertTrue((self.repo / "src/y.c").is_file())
        self.assertFalse((self.repo / "src/w.c").exists())


class UnknownTest(Base):
    def unknown(self, word, repo="repo-a"):
        self.write(REPORT, "前の回")
        out = self.check(repo)
        self.assertFalse(out["known"])
        self.assertIsNone(out["report"])
        self.assertIn(word, out["reason"])
        if repo == "repo-a":
            self.assertFalse((self.cp / REPORT).exists())
        return out

    def test_reasons(self):
        self.memo(("`src/q.c`", "未実施（人の判断が必要）", "約束が変わる", SP1))
        (self.cp / "07_coding/repo-a/work/base-commit.json").rename(self.cp / "saved")
        self.assertEqual(len(self.unknown("base-commit.json")["pending"]), 1)
        (self.cp / "saved").rename(self.cp / "07_coding/repo-a/work/base-commit.json")
        self.config("repo-a", vcs="none")
        self.unknown("git")
        self.config("repo-a")
        self.write("07_coding/repo-a/work/base-commit.json", json.dumps({"head": "0" * 40}))
        self.unknown("リビジョン")

    def test_missing_content_file(self):
        (self.cp / f"06_design/repo-a/CHD-{UR1}.md").unlink()
        self.unknown("内容ファイル")

    def test_repo_without_chd(self):
        self.assertEqual(self.unknown("", repo="repo-b")["reason"], "no_chd")
        (self.cp / f"06_design/repo-a/CHD-{CR}.md").unlink()
        self.put("src/x.c")
        self.assertEqual(self.names(), (["src/x.c"], []))

    def test_errors(self):
        self.assertEqual(self.run_cli("check", repo="cross")[0], 1)
        self.assertEqual(mod.main(["check", "--cr-path", str(self.cp / "none"), "--cr", CR, "--repo", "repo-a"]), 1)
        with self.assertRaises(SystemExit) as e:
            self.run_cli("revert")
        self.assertEqual(e.exception.code, 2)


class MemoTest(Base):
    def reasons(self):
        return {x["file"]: (x["reason"], x["sps"]) for x in self.check()["extra"]}

    def test_reason(self):
        self.put("src/y.c")
        self.put("src/n.c")
        self.put("src/x.c")
        self.memo(("`repo-a/src/y.c`", "設計の不足", "呼び出し元が要る", SP1), ("`src/x.c`", "設計の誤り", "型が違う", SP2))
        self.assertEqual(self.reasons(), {"src/y.c": ("呼び出し元が要る", [SP1]), "src/n.c": (None, None)})
        self.assertIn(f"| `src/y.c` | テスト以外 | ⚠️ 要確認 | 呼び出し元が要る | {SP1} |", self.read(REPORT))

    def test_no_row_no_section_none(self):
        self.put("src/y.c")
        for text in ("# メモ\n", "# メモ\n\n## 設計書に無い変更\n\nなし\n\n## 気づき・提案メモ\n\n"
                     "| # | 種別 | 内容 | 対応方針 |\n|---|---|---|---|\n| 1 | 懸念 | `src/y.c` | 保留 |\n", MEMO_HEAD):
            self.write(MEMO, text)
            self.assertEqual(self.reasons(), {"src/y.c": (None, None)})

    def test_pending(self):
        nd = "未実施（人の判断が必要）"
        self.memo(("`src/y.c`", nd, "a", SP1), ("`src/n.c`", nd, "b", GONE), ("-", nd, "c", "-"),
                  ("`src/x.c`", "設計の誤り", "d", SP1), ("`src/x.c`", f"{nd}、取り消し済み（2027-01-01）", "e", SP1))
        self.assertEqual([p["reason"] for p in self.check()["pending"]], ["a", "c"])
        (self.cp / f"03_change-requirements/CRS-{CR}.md").unlink()
        self.assertEqual([p["reason"] for p in self.check()["pending"]], ["a", "b", "c"])

    def test_revert_marks_only_its_rows(self):
        self.put("src/y.c")
        self.put("src/n.c")
        other = ("`src/x.c`", "設計の誤り", "a\\|b", SP1)
        nd = ("`src/y.c`", "未実施（人の判断が必要）", "u", SP1)
        self.memo(other, ("`src/y.c`・`src/n.c`", "設計の不足", "r", SP1), nd)
        out = self.revert("src/y.c")
        self.assertEqual(out["memo_rows"], 1)
        rows = self.read(MEMO).split("\n")[6:]
        self.assertEqual(rows[0], f"| {' | '.join(other)} |")
        self.assertEqual(rows[1], f"| `src/n.c` | 設計の不足 | r | {SP1} |")
        self.assertRegex(rows[2], rf"^\| `src/y\.c` \| 設計の不足、取り消し済み（\d{{4}}-\d\d-\d\d） \| r \| {SP1} \|$")
        self.assertEqual(rows[3], f"| {' | '.join(nd)} |")
        self.put("src/y.c")                                   # また変えたら、取り消した行の理由は使わない
        self.assertEqual(self.reasons(), {"src/y.c": (None, None), "src/n.c": ("r", [SP1])})


class RevertTest(Base):
    def test_backup_then_restore(self):
        self.put("src/y.c", "1回目")
        self.put("src/new.c", "足した")
        a = self.revert("src/y.c", "src/new.c")
        self.assertEqual((self.repo / "src/y.c").read_text(encoding="utf-8"), self.BASE["src/y.c"])
        self.assertFalse((self.repo / "src/new.c").exists())
        self.put("src/y.c", "2回目")
        b = self.revert("src/y.c")
        self.assertNotEqual(a["backup"], b["backup"])
        self.assertEqual((Path(a["backup"]) / "src/y.c").read_text(encoding="utf-8"), "1回目")
        self.assertEqual((Path(a["backup"]) / "src/new.c").read_text(encoding="utf-8"), "足した")
        self.assertEqual((Path(b["backup"]) / "src/y.c").read_text(encoding="utf-8"), "2回目")

    def test_deleted_file_comes_back(self):
        (self.repo / "src/y.c").unlink()
        self.assertIsNone(self.revert("src/y.c")["backup"])
        self.assertTrue((self.repo / "src/y.c").is_file())

    def test_refuses_files_in_design_or_unchanged(self):
        self.put("src/x.c")
        self.put("src/y.c")
        for f in ("src/x.c", "src/n.c", "../x"):
            self.assertEqual(self.run_cli("revert", "--file", "src/y.c", "--file", f)[0], 1)
            self.assertEqual((self.repo / "src/y.c").read_text(encoding="utf-8"), "new\n")

    def test_no_restore_when_backup_fails(self):
        self.put("src/y.c")
        with mock.patch.object(mod.shutil, "copy2", side_effect=OSError("容量不足")):
            self.assertEqual(self.run_cli("revert", "--file", "src/y.c")[0], 1)
        self.assertEqual((self.repo / "src/y.c").read_text(encoding="utf-8"), "new\n")


if __name__ == "__main__":
    unittest.main()
