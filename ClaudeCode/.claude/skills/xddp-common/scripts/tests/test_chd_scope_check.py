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


WRONG, LACK = "設計の誤り", "設計の不足"


class SyncBase(Base):
    def memo(self, *rows):
        head = MEMO_HEAD.replace("対応する SP |", "対応する SP | CHD への反映 |").replace("|---|\n", "|---|---|\n")
        self.write(MEMO, head + "".join(f"| {' | '.join((*r, '')[:5])} |\n" for r in rows))

    def rows(self):
        return [[c.strip() for c in ln.strip("|").split("|")] for ln in self.read(MEMO).split("\n")[6:] if ln]

    def assign(self, *sps):
        code, out = self.run_cli("assign", *(a for s in sps for a in ("--sp", s)))
        self.assertEqual(code, 0, self.err)
        self.out = out
        return {x["file"]: x for x in out["items"]}

    def mark(self, *files):
        code, out = self.run_cli("mark-synced", *(a for f in files for a in ("--file", f)))
        self.assertEqual(code, 0, self.err)
        return out

    def split_chd(self, **sec4):
        for k, rows in sec4.items():
            self.write(f"06_design/repo-a/CHD-{k}.md", rcx.fx.chd((), rows))
        self.write(f"06_design/repo-a/CHD-{CR}.md", rcx.fx.index([f"CHD-{k}.md" for k in sec4]))

    def targets(self, item):
        return {Path(t["chd"]).name: (t["sps"], t["missing_sps"]) for t in item["targets"]}

    def renames(self):
        self.assign()
        return [(r["old"], r["file"], [Path(c).name for c in r["chds"]]) for r in self.out["renames"]]

    def mv(self, a, b):
        (self.repo / a).rename(self.repo / b)

    def no_base(self):
        (self.cp / "07_coding/repo-a/work/base-commit.json").unlink()


class AssignTest(SyncBase):
    def test_sps_are_split_by_chd(self):
        self.split_chd(a=[(SP1, "src/x.c", "foo")], b=[(SP2, "src/q.c", "foo")])
        self.put("src/y.c")
        self.put("src/n.c")
        self.memo(("`src/y.c`", LACK, "r", f"{SP1}、{SP2}、{GONE}"))
        it = self.assign()
        self.assertEqual(self.targets(it["src/y.c"]), {"CHD-a.md": ([SP1], [SP1]), "CHD-b.md": ([SP2], [SP2])})
        self.assertEqual(it["src/y.c"]["unresolved_sps"], [GONE])
        self.assertEqual((it["src/n.c"]["targets"], it["src/n.c"]["sps"]), ([], None))
        self.assertEqual(self.out["base"], self.git("rev-parse", "HEAD").strip())

    def test_row_of_same_or_other_sp(self):
        self.split_chd(a=[(SP1, "repo-a/src/x.c", "foo"), (SP2, "src/q.c", "foo")])
        self.put("src/x.c")
        for sp, missing in ((SP1, []), (SP2, [SP2])):
            self.memo(("`src/x.c`", WRONG, "r", sp))
            self.assertEqual(self.targets(self.assign()["src/x.c"]), {"CHD-a.md": ([sp], missing)})

    def test_memo_kinds(self):
        for f in ("x", "y", "n"):
            self.put(f"src/{f}.c")
        self.add_chd("repo-a", sps=(), sec4=[(SP1, f"src/{f}.c", "foo") for f in "xyn"])
        for kind, out in ((WRONG, True), (LACK, True), ("既存のテストの直し", False), ("未実施（人の判断が必要）", False),
                          (f"{WRONG}、取り消し済み（2027-01-01）", False)):
            self.memo(("`src/x.c`", kind, "r", SP1))
            self.assertEqual(list(self.assign()), ["src/x.c"] if out else [], kind)
        self.memo(("`src/x.c`", WRONG, "r1", SP1), ("`src/x.c`", LACK, "r2", SP2), ("`src/y.c`", LACK, "r", SP1, "2027-01-01"))
        it = self.assign()
        self.assertEqual(list(it), ["src/x.c"])
        self.assertEqual(it["src/x.c"]["sps"], [SP1, SP2])

    def test_unchanged_file_is_not_a_candidate(self):
        self.memo(("`src/x.c`", WRONG, "r", SP1))
        self.assertEqual(self.assign(), {})

    def test_change(self):
        self.put("src/y.c")
        self.put("src/new.c")
        (self.repo / "src/n.c").unlink()
        self.mv("tests/test_o.py", "tests/test_p.py")
        it = self.assign()
        self.assertEqual({f: (x["change"], x["old"], x["test"]) for f, x in it.items()},
                         {"src/y.c": ("modified", None, False), "src/new.c": ("added", None, False),
                          "src/n.c": ("deleted", None, False),
                          "tests/test_p.py": ("renamed", "tests/test_o.py", True)})

    def test_by_human(self):
        self.put("src/y.c")
        self.put("src/n.c")
        self.put("src/x.c")
        self.memo(("`src/y.c`", LACK, "r", SP2))
        it = self.assign(f"src/y.c={SP1}", f"repo-a/src/x.c={SP1},{GONE}")
        self.assertEqual(sorted(it), ["src/x.c", "src/y.c"])
        self.assertEqual((it["src/y.c"]["sps"], it["src/y.c"]["reason"]), ([SP1], "r"))
        self.assertEqual(it["src/x.c"]["targets"][0]["missing_sps"], [])
        self.assertEqual(it["src/x.c"]["unresolved_sps"], [GONE])
        for bad in ("src/y.c", "src/y.c=", "src/y.c=SP-001-001.010", f"={SP1}"):
            self.assertEqual(self.run_cli("assign", "--sp", bad)[0], 1, bad)

    def test_unknown_uses_memo_only(self):
        self.put("src/y.c")
        self.put("src/n.c")
        self.memo(("`repo-a/src/y.c`", LACK, "r", SP1))
        self.no_base()
        it = self.assign()
        self.assertEqual([(f, x["change"]) for f, x in it.items()], [("src/y.c", "unknown")])
        self.assertEqual((self.out["known"], self.out["base"]), (False, None))
        self.config("repo-a", vcs="none")
        self.assertEqual(list(self.assign()), ["src/y.c"])


class AssignRenameTest(SyncBase):
    def test_git_rename_in_every_state(self):
        self.mv("src/x.c", "src/z.c")
        want = [("src/x.c", "src/z.c", [f"CHD-{UR1}.md"])]
        self.assertEqual(self.renames(), want)
        self.git("add", "-A")
        self.assertEqual(self.renames(), want)
        self.git("commit", "-qm", "mv")
        self.assertEqual(self.renames(), want)
        self.assertEqual(self.out["items"], [])

    def test_chds_by_content_file(self):
        self.mv("src/x.c", "src/z.c")
        self.split_chd(a=[(SP1, "src/z.c", "foo")], b=[(SP2, "src/x.c", "foo")])
        self.assertEqual(self.renames(), [("src/x.c", "src/z.c", ["CHD-b.md"])])

    def memo_pair(self, *state):
        """git が名前の変更と見なさない形で x → z に変える。"""
        (self.repo / "src/x.c").unlink()
        self.put("src/z.c", "まったく別の内容\n")
        self.memo(("`src/x.c` → `src/z.c`", WRONG, "r", SP1, *state))

    def test_memo_pair_git_does_not_see(self):
        self.memo_pair()
        for k in range(2):
            self.assertEqual(self.renames(), [("src/x.c", "src/z.c", [f"CHD-{UR1}.md"])])
            (x,) = self.out["items"]
            self.assertEqual((x["file"], x["old"], x["change"]), ("src/z.c", "src/x.c", "renamed"))
            self.assertEqual(x["targets"][0]["missing_sps"], [])
            if k == 0:
                self.no_base()

    def test_memo_pair_after_sync(self):
        self.memo_pair("2027-01-01")
        self.add_chd("repo-a", sps=(), sec4=[(SP1, "src/z.c", "foo")])
        self.assertEqual(self.renames(), [("src/x.c", "src/z.c", [])])
        self.assertEqual(self.out["items"], [])

    def test_old_file_still_exists(self):
        self.put("src/x.c")
        self.put("src/z.c")
        self.memo(("`src/x.c` → `src/z.c`", WRONG, "r", SP1))
        self.assertEqual(self.renames(), [])
        self.assertEqual([x["file"] for x in self.out["items"]], ["src/x.c", "src/z.c"])
        self.mark("src/x.c")
        self.assertEqual([(r[0], bool(r[4])) for r in self.rows()], [("`src/z.c`", False), ("`src/x.c`", True)])
        self.assertEqual(list(self.assign()), ["src/z.c"])

    def test_renamed_again_or_deleted_after_memo(self):
        self.memo(("`src/x.c` → `src/b.c`", WRONG, "r", SP1))
        self.mv("src/x.c", "src/c.c")
        self.assertEqual(self.renames(), [("src/x.c", "src/c.c", [f"CHD-{UR1}.md"])])
        self.assertEqual([x["file"] for x in self.out["items"]], ["src/c.c"])
        (self.repo / "src/c.c").unlink()
        self.assertEqual(self.renames(), [])
        self.assertEqual([(x["file"], x["change"]) for x in self.out["items"]], [("src/x.c", "deleted")])

    def test_second_rename_after_sync(self):
        self.memo(("`src/x.c` → `src/b.c`", WRONG, "r", SP1, "2027-01-01"), ("`src/b.c` → `src/c.c`", WRONG, "r", SP1))
        self.add_chd("repo-a", sps=(), sec4=[(SP1, "src/b.c", "foo")])
        self.mv("src/x.c", "src/c.c")
        self.assertEqual(self.renames(), [("src/b.c", "src/c.c", [f"CHD-{UR1}.md"]), ("src/x.c", "src/c.c", [])])
        (x,) = self.out["items"]
        self.assertEqual((x["file"], x["targets"][0]["missing_sps"]), ("src/c.c", []))

    def test_new_file_renamed_shows_in_not_changed(self):
        self.add_chd("repo-a", sps=(), sec4=[(SP1, "src/new.c", "foo")])
        self.put("src/new.c")
        self.git("add", "-A")
        self.git("commit", "-qm", "add")
        self.mv("src/new.c", "src/new2.c")
        self.git("add", "-A")
        self.git("commit", "-qm", "mv")
        self.assertEqual(self.check()["not_changed"], ["src/new.c"])


class MarkSyncedTest(SyncBase):
    def test_marks_and_splits(self):
        for f in "xyn":
            self.put(f"src/{f}.c")
        nd = ("`src/y.c`", "未実施（人の判断が必要）", "u", SP1)
        self.memo(("`src/x.c`", WRONG, "a\\b", SP1), ("`src/y.c`・`src/n.c`", LACK, "r", SP1), nd)
        out = self.mark("src/x.c", "src/y.c", "src/none.c")
        self.assertEqual(out, {"synced": ["src/x.c", "src/y.c"], "skipped": ["src/none.c"], "memo_rows": 2})
        rows = self.rows()
        self.assertEqual([r[0] for r in rows], ["`src/x.c`", "`src/n.c`", "`src/y.c`", "`src/y.c`"])
        self.assertRegex(rows[0][4], r"^\d{4}-\d\d-\d\d$")
        self.assertEqual([bool(r[4]) for r in rows], [True, False, True, False])
        self.assertEqual(list(self.assign()), ["src/n.c", "src/y.c"])   # どちらも CHD の §4 に無いので、照合で出る
        self.add_chd("repo-a", sps=(), sec4=[(SP1, f"src/{f}.c", "foo") for f in "xyn"])
        self.assertEqual(list(self.assign()), ["src/n.c"])

    def test_pair_is_not_split(self):
        for name in ("src/z.c", "src/x.c"):
            (self.repo / "src/x.c").unlink(missing_ok=True)
            self.put("src/z.c")
            self.put("src/y.c")
            self.memo(("`src/x.c` → `src/z.c`・`src/y.c`", WRONG, "r", SP1))
            self.mark(name)
            self.assertEqual([(r[0], bool(r[4])) for r in self.rows()],
                             [("`src/y.c`", False), ("`src/x.c` → `src/z.c`", True)])
        self.assertEqual(list(self.assign()), ["src/y.c"])

    def test_no_memo_or_section(self):
        self.put("src/y.c")
        for text in (None, "# メモ\n", "# メモ\n\n## 設計書に無い変更\n\nなし\n"):
            if text:
                self.write(MEMO, text)
            self.assertEqual(self.mark("src/y.c"), {"synced": [], "skipped": ["src/y.c"], "memo_rows": 0})
            if text:
                self.assertEqual(self.read(MEMO), text)

    def test_no_column(self):
        self.put("src/y.c")
        Base.memo(self, ("`src/y.c`", LACK, "r", SP1))
        before = self.read(MEMO)
        self.assertEqual(self.run_cli("mark-synced", "--file", "src/y.c")[0], 1)
        self.assertIn("CHD への反映", self.err)
        self.assertEqual(self.read(MEMO), before)
        self.assertEqual(list(self.assign()), ["src/y.c"])

    def test_check_and_revert_with_the_column(self):
        self.put("src/y.c")
        self.put("src/n.c")
        self.mv("tests/test_o.py", "tests/test_p.py")
        self.memo(("`tests/test_o.py` → `tests/test_p.py`・`src/y.c`・`src/n.c`", LACK, "r", SP1))
        self.assertEqual(self.check()["extra"][0]["reason"], "r")
        self.revert("src/y.c")
        self.assertEqual([r[0] for r in self.rows()], ["`tests/test_o.py` → `tests/test_p.py`・`src/n.c`", "`src/y.c`"])
        self.assertIn("取り消し済み", self.rows()[1][1])
        self.assertEqual(list(self.assign()), ["src/n.c", "tests/test_p.py"])


class ReportBase(Base):
    HEAD = "# 静的検証レポート\n\n## A. 確認項目チェックリスト\n\n"

    def verify(self, body, repo="repo-a", head=HEAD):
        self.write(f"08_code-review/VERIFY-{CR}-{repo}.md", head + body)

    def report(self, *argv, repos=("repo-a",)):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = mod.main(["report", "--cr-path", str(self.cp), "--cr", CR,
                             *(a for r in repos for a in ("--repo", r)), *argv])
        self.assertEqual(code, 0, err.getvalue())
        return out.getvalue()


class ReportTest(ReportBase):
    def test_nothing(self):
        self.verify("| # | 結果 |\n|---|---|\n| 1 | ✅ |\n")
        self.assertEqual(self.report(), "「要確認」はありません。\n")

    def test_mismatch_in_full_and_docs_guide_only(self):
        self.verify("## B. 設計書適合性\n\n| ファイル | 結果 | 差異内容 |\n|---|---|---|\n"
                    "| `a.c` | ✅ | 差異なし |\n| 文書の食い違い 1: x | ⚠️ 要確認 | CHD は p、" + "長" * 300 + "q |\n")
        out = self.report()
        self.assertIn("- repo-a: 文書の食い違い 1: x — CHD は p、" + "長" * 300 + "q\n", out)
        self.assertNotIn("差異なし", out)
        self.assertIn("/xddp-revise CR-T req", out)
        self.assertIn("/xddp-review CR-T design", out)
        self.assertNotIn("/xddp-feedback", out)
        self.assertIn("工程は完了しています", out)
        ng = self.report("--ng")
        self.assertIn("NG とは別に", ng)
        self.assertNotIn("工程は完了しています", ng)

    def test_design_difference_has_code_guide_only(self):
        self.verify("## B. 設計書適合性\n\n| `a.c` | ⚠️ 要確認 | 文言が違う |\n")
        out = self.report()
        self.assertIn("/xddp-feedback CR-T code", out)
        self.assertNotIn("/xddp-revise", out)

    def test_undesigned_file_replaces_f(self):
        self.put("tests/test_new.py")
        self.verify("## F. スコープ確認\n\n| `tests/test_new.py` | ⚠️ 要確認 | F の文 |\n")
        out = self.report()
        self.assertIn("- repo-a: `tests/test_new.py`（テスト） — 理由: 理由の記録なし、SP: -\n", out)
        self.assertNotIn("F の文", out)
        self.assertIn("/xddp-feedback CR-T code", out)

    def test_unknown_scope_uses_f(self):
        (self.cp / "07_coding/repo-a/work/base-commit.json").unlink()
        self.verify("## F. スコープ確認\n\n| `z.py` | ⚠️ 要確認 | F の文 |\n")
        out = self.report()
        self.assertIn("⚠️ repo-a: 変更ファイルを設計書と照らせませんでした", out)
        self.assertIn("- repo-a: `z.py` — F の文\n", out)

    def test_other_sections_by_name(self):
        self.verify("| 12 | 渡されている | SP | ⚠️ 要確認 | 備考の文 |\n\n## D. コード品質\n\n| " + "名" * 100
                    + " | ⚠️ | 詳細の文 |\n\n## G. 契約\n\n- 順序は未決。⚠️ 要確認\n\n## J. 実ツール\n\n⚠️ 未設定\n\n"
                    "## 総合判定\n\n⚠️ 判定の文\n\n## 気づき・提案メモ\n\n⚠️ 気づきの文\n")
        out = self.report()
        self.assertIn("A #12 渡されている、D " + "名" * 79 + "…、G 順序は未決。⚠️ 要確認", out)
        for w in ("決めてほしいこと", "決め方", "備考の文", "詳細の文", "未設定", "判定の文", "気づきの文"):
            self.assertNotIn(w, out)

    def test_ng_rows_are_left_out(self):
        self.verify("## B. 設計書適合性\n\n| `a.c` | ❌ NG | 違う。⚠️ 要確認もある |\n")
        self.assertEqual(self.report(), "「要確認」はありません。\n")

    def test_warning_heading_outside_sections(self):
        self.verify("## ⚠️ 要確認（判定に数えない）\n1. 文言を変えた\n2. 主語が二通り\n\n| 場所 | 内容 |\n|---|---|\n| p | q |\n", repo="cross")
        out = self.report(repos=("cross",))
        self.assertIn("- cross: 文言を変えた\n- cross: 主語が二通り\n- cross: p — q\n", out)
        self.assertIn("/xddp-feedback CR-T code", out)

    def test_unreadable_report_does_not_stop_others(self):
        self.verify("| 1 | ⚠️ 要確認 |\n", repo="cross")
        self.verify("本文だけ\n", head="# x\n")
        out = self.report(repos=("repo-a", "cross"))
        self.assertIn("⚠️ repo-a: 検証の報告を読めませんでした", out)
        self.assertIn("- cross（", out)
        (self.cp / f"08_code-review/VERIFY-{CR}-repo-a.md").unlink()
        self.assertIn("⚠️ repo-a: 検証の報告を読めませんでした", self.report())


class ReportFileTest(ReportBase):
    CONFIRM = "08_code-review/CONFIRM-CR-T.md"
    NOTES = "# 進捗\n\n## 備考・メモ\n\n📝 履歴\n\n---\n\n## 気づき\n"

    def setUp(self):
        super().setUp()
        self.write("progress.md", self.NOTES)

    def one(self):
        self.verify("## B. 設計書適合性\n\n| `a.c` | ⚠️ 要確認 | 文言が違う |\n")

    def line(self):
        return [x for x in self.read("progress.md").split("\n") if x.startswith("🔎")]

    def test_file_has_the_same_list(self):
        self.one()
        for argv in ((), ("--ng",)):
            head, body = self.report(*argv).split("\n\n", 1)
            self.assertEqual(head, f"この一覧は、次のファイルでも読めます: {self.cp.resolve() / self.CONFIRM}")
            self.assertTrue(self.read(self.CONFIRM).endswith("\n\n" + body))
            self.assertNotIn("次のファイルでも", self.read(self.CONFIRM))

    def test_progress_line_is_one_and_others_stay(self):
        self.one()
        self.report()
        self.report()
        line, = self.line()
        self.assertIn("扱いを決めるもの: 1 件（[一覧](08_code-review/CONFIRM-CR-T.md)", line)
        self.assertEqual(self.read("progress.md").replace(line + "\n", ""), self.NOTES)

    def test_nothing_left_clears_both(self):
        self.one()
        self.report()
        self.verify("| 1 | ✅ |\n")
        self.report()
        self.assertFalse((self.cp / self.CONFIRM).exists())
        self.assertEqual(self.read("progress.md"), self.NOTES)

    def test_only_others_has_file_but_no_line(self):
        self.verify("| 1 | 名前 | ⚠️ 要確認 |\n")
        self.report()
        self.assertTrue((self.cp / self.CONFIRM).exists())
        self.assertEqual(self.line(), [])

    def test_check_clears_both_even_when_unknown(self):
        for known in (True, False):
            self.one()
            self.report()
            self.assertEqual(len(self.line()), 1)
            if not known:
                (self.cp / "07_coding/repo-a/work/base-commit.json").unlink()
            self.assertEqual(self.check()["known"], known)
            self.assertFalse((self.cp / self.CONFIRM).exists())
            self.assertEqual(self.read("progress.md"), self.NOTES)

    def test_list_is_shown_when_file_cannot_be_written(self):
        self.one()
        self.report()
        (self.cp / self.CONFIRM).unlink()
        (self.cp / self.CONFIRM / "x").mkdir(parents=True)
        out = self.report()
        self.assertTrue(out.startswith("⚠️ 一覧のファイルを書けませんでした"), out)
        self.assertIn("文言が違う", out)
        self.assertEqual(self.line(), [])

    def test_without_progress(self):
        (self.cp / "progress.md").unlink()
        self.one()
        self.assertIn("文言が違う", self.report())
        self.assertFalse((self.cp / "progress.md").exists())


if __name__ == "__main__":
    unittest.main()
