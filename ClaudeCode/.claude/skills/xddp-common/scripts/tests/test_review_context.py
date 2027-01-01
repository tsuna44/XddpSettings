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

import crs_added_refs  # noqa: E402
import review_context as mod  # noqa: E402
import test_crs_rewritten_refs as fx  # noqa: E402
from test_crs_rewritten_refs import CR, SP1, SP2, SP3, TSP, UR1  # noqa: E402

TODAY = "2026-12-28"
EMPTY = {"empty": True}
CROSS_CHD = "06_design/cross/CHD-CR-T-cross.md"
CROSS_TSP = "09_test-spec/cross/TSP-CR-T-cross.md"
CROSS_DSN = "05_architecture/cross/DSN-CR-T-cross.md"


def progress(state):
    return ("| # | 工程 | 担当 | 状態 | 詳細 | 成果物 | 完了日 |\n|---|---|---|---|---|---|---|\n"
            f"| 7 | コーディング | AI | {state} | - | - | - |\n")


class Base(fx.Base):
    def setUp(self):
        super().setUp()
        self.ws = Path(self.tmp.name)
        self.write("progress.md", progress("⬜ 未着手"))
        self.config("repo-a", "repo-b")
        self.tsp_a = self.write("09_test-spec/repo-a/TSP-CR-T.md", TSP)

    def config(self, *repos, vcs="auto"):
        body = "\n".join(f"  {r}: ./{r}" for r in repos)
        (self.ws / "xddp.config.md").write_text(f"```\nREPOS:\n{body}\nVCS_TYPE: {vcs}\n```\n", encoding="utf-8")

    def context(self, target, doc_type):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = mod.main(["--target", str(self.cp / target), "--doc-type", doc_type])
        self.assertEqual(code, 0, err.getvalue())
        return json.loads(out.getvalue())

    def ids(self, target, doc_type, key):
        return [x["sp_id"] for x in self.context(target, doc_type).get(key, [])]

    def not_needed(self, *sps):
        with contextlib.redirect_stdout(io.StringIO()):
            crs_added_refs.main(["mark", "--cr-path", str(self.cp), "--sp-ids", ",".join(sps),
                                 "--as", "not-needed", "--step", "6a", "--today", TODAY])


class HumanDecisionsTest(Base):
    def decisions(self, target="09_test-spec/repo-a/TSP-CR-T.md", doc_type="TSP"):
        return self.ids(target, doc_type, "human_decisions")

    def test_only_marked_records_of_the_same_consumer(self):
        self.record("tsp:repo-a")
        self.assertEqual(self.decisions(), [])
        self.record("chd:repo-a", "--sp-ids", SP1, "--no-change")
        self.record("tsp:cross", "--sp-ids", SP1, "--no-change")
        self.assertEqual(self.decisions(), [])
        self.record("tsp:repo-a", "--sp-ids", SP2, "--no-change")
        self.assertEqual(self.context("09_test-spec/repo-a/TSP-CR-T.md", "TSP")["human_decisions"],
                         [{"sp_id": SP2, "date": "2026-12-20"}])

    def test_carried_mark_only_with_option(self):
        self.record("chd:repo-a", "--sp-ids", SP1, "--no-change")
        self.record("tsp:repo-a", "--from", "chd:repo-a")
        self.assertEqual(self.decisions(), [])
        self.record("tsp:repo-a", "--from", "chd:repo-a", "--carry-no-change")
        self.assertEqual(self.decisions(), [SP1])

    def test_disappears_when_crs_changes_after_the_answer(self):
        self.record("tsp:repo-a", "--sp-ids", f"{SP1},{SP2}", "--no-change")
        self.set_crs(sp1_after="値を 20 にする")
        self.assertEqual(self.decisions(), [SP2])

    def test_cross_documents(self):
        for rel, dt, consumer in ((CROSS_DSN, "DSN", "dsn:cross"), (CROSS_CHD, "CHD", "chd:cross"),
                                  (CROSS_TSP, "TSP", "tsp:cross")):
            self.write(rel, "# x\n")
            self.assertEqual(self.context(rel, dt), EMPTY)
            self.record(consumer, "--sp-ids", SP1, "--no-change")
            self.assertEqual(self.decisions(rel, dt), [SP1])

    def test_repo_dsn_is_empty(self):
        self.write("05_architecture/repo-a/DSN-CR-T-comparison.md", "# x\n")
        self.record("dsn:repo-a", "--sp-ids", SP1, "--no-change")
        self.assertEqual(self.context("05_architecture/repo-a/DSN-CR-T-comparison.md", "DSN"), EMPTY)


class NotInDesignTest(Base):
    def test_targets(self):
        self.add_chd("repo-a")
        for rel in (CROSS_CHD, CROSS_DSN, CROSS_TSP):
            self.write(rel, "# x\n")
        self.not_needed(SP3, "CR-T-SP-009-001.010")   # 後の ID は今の CRS に無い
        for rel, dt in ((f"06_design/repo-a/CHD-{UR1}.md", "CHD"), ("09_test-spec/repo-a/TSP-CR-T.md", "TSP"),
                        (CROSS_TSP, "TSP")):
            self.assertEqual(self.context(rel, dt)["not_in_design"], [{"sp_id": SP3, "date": TODAY}])
        self.assertEqual(self.context(CROSS_CHD, "CHD"), EMPTY)
        self.assertEqual(self.context(CROSS_DSN, "DSN"), EMPTY)


class OtherRepoSpsTest(Base):
    def others(self, rel="09_test-spec/repo-a/TSP-CR-T.md"):
        return self.context(rel, "TSP").get("other_repo_sps", [])

    def test_repo_tsp(self):
        self.add_chd("repo-a", sps=(SP1,), sec4=[(SP1, "a.c", "foo")])
        self.assertEqual(self.others(), [])                       # SP2・SP3 はどの CHD にも無い
        self.add_chd("repo-b", sps=(SP1, SP2), sec4=[(SP2, "b.c", "bar")])
        self.assertEqual(self.others(), [{"sp_id": SP2, "repos": ["repo-b"]}])

    def test_mention_in_own_chd_keeps_finding(self):
        self.add_chd("repo-b")
        self.add_chd("repo-a", sps=(SP1,), sec4=[(SP1, "a.c", "foo")])
        p = self.cp / f"06_design/repo-a/CHD-{UR1}.md"
        p.write_text(p.read_text(encoding="utf-8") + f"\n{SP2} は別の節で扱う\n", encoding="utf-8")
        self.assertEqual(self.others(), [])

    def test_without_own_chd_is_empty(self):
        self.add_chd("repo-b")
        self.assertEqual(self.others(), [])

    def test_cross_tsp_uses_record_of_cross_chd(self):
        self.write(CROSS_TSP, "# x\n")
        self.add_chd("repo-a", sps=(SP1,), sec4=[(SP1, "a.c", "foo")])
        self.add_chd("repo-b", sps=(SP2,), sec4=[(SP2, "b.c", "bar")])
        self.assertEqual(self.others(CROSS_TSP), [])              # chd:cross の記録が無い
        self.record("chd:cross", "--sp-ids", SP1)
        self.assertEqual(self.others(CROSS_TSP), [{"sp_id": SP2, "repos": ["repo-b"]}])

    def test_cross_tsp_gets_unconfirmed_sps_even_if_recorded(self):
        self.write(CROSS_TSP, "# x\n")
        self.add_chd("repo-a", sps=(SP1,), sec4=[(SP1, "a.c", "foo")])
        self.record("chd:cross")
        self.assertEqual(self.others(CROSS_TSP), [])              # cross DSN が無い
        head = "### 3.1. SP との対応\n\n| SP ID | 扱い | インタフェース・理由 |\n|---|---|---|\n"
        rows = {sp: f"| {sp} | 及ぶと確認できず | r |\n" for sp in (SP1, SP2)}
        self.write(CROSS_DSN, head + rows[SP1] + rows[SP2])       # SP2 はどの CHD にも無い
        self.assertEqual(self.others(CROSS_TSP), [{"sp_id": SP1, "repos": ["repo-a"]}])
        self.assertEqual(self.others(), [])                       # repo の TSP は変わらない
        self.write(CROSS_DSN, head + rows[SP1] + f"| {SP1} | 扱う | r |\n")
        self.assertEqual(self.others(CROSS_TSP), [])              # 扱いが食い違う

    def test_chd_gets_none(self):
        self.add_chd("repo-a", sps=(SP1,), sec4=[])
        self.add_chd("repo-b")
        self.assertEqual(self.context(f"06_design/repo-a/CHD-{UR1}.md", "CHD"), EMPTY)


class BaseSourceTest(Base):
    TARGET = f"06_design/repo-a/CHD-{UR1}.md"

    def setUp(self):
        super().setUp()
        self.add_chd("repo-a", sps=(SP1,), sec4=[(SP1, "src/x.c", "foo"), (SP1, "`repo-a/src/y.c`", "bar"),
                                                 (SP1, "-", "-")])
        # §2 の1行目を自分の repo の行にする（2行目は別の repo〔r〕の行なので書き出さない）
        p = self.cp / self.TARGET
        row = f"| 1 | r | a.c | 変更 | {SP1} |"
        text = p.read_text(encoding="utf-8")
        self.assertIn(row, text)
        p.write_text(text.replace(row, row.replace("| r |", "| repo-a |") + "\n" + row.replace("a.c", "other.c")),
                     encoding="utf-8")
        self.repo = self.ws / "repo-a"
        (self.repo / "src").mkdir(parents=True)
        for n in "xy":
            (self.repo / f"src/{n}.c").write_text("旧", encoding="utf-8")
        self.git("init", "-q")
        self.git("config", "user.email", "t@example.com")
        self.git("config", "user.name", "T")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "base")
        self.head = self.git("rev-parse", "HEAD").strip()
        (self.repo / "src/x.c").write_text("新", encoding="utf-8")

    def git(self, *a):
        return subprocess.run(["git", *a], cwd=self.repo, capture_output=True, text=True, check=True).stdout

    def base(self, target=TARGET):
        return self.context(target, "CHD").get("base_source")

    def record_base(self, head=None):
        self.write("07_coding/repo-a/work/base-commit.json", json.dumps({"head": head or self.head}))

    def test_null_before_coding(self):
        self.assertIsNone(self.base())

    def test_unavailable_when_started_without_record(self):
        self.write("progress.md", progress("✅ 完了"))
        b = self.base()
        self.assertEqual(b["status"], "unavailable")
        self.assertIn("base-commit.json", b["reason"])

    def test_repo_below_git_root(self):
        svc = self.ws / "mono/svc"
        (svc / "src").mkdir(parents=True)
        for f in ("src/x.c", "listed_nowhere.c"):
            (svc / f).write_text("旧", encoding="utf-8")
        self.repo = self.ws / "mono"
        for a in (("init", "-q"), ("config", "user.email", "t@example.com"), ("config", "user.name", "T"),
                  ("add", "-A"), ("commit", "-q", "-m", "base")):
            self.git(*a)
        self.record_base(self.git("rev-parse", "HEAD").strip())
        for f in ("src/x.c", "listed_nowhere.c"):
            (svc / f).write_text("新", encoding="utf-8")
        (self.ws / "xddp.config.md").write_text("```\nREPOS:\n  repo-a: ./mono/svc\nVCS_TYPE: git\n```\n", encoding="utf-8")
        status = {f["file"]: f["status"] for f in self.base()["files"]}
        self.assertEqual((status["src/x.c"], status["listed_nowhere.c"]), ("exported", "exported"))

    def test_exports_base_version(self):
        self.record_base()
        self.write("07_coding/repo-a/work/base-src/old.c", "前回の残り")
        b = self.base()
        self.assertEqual(b["status"], "exported")
        self.assertEqual(b["files"], [{"file": "a.c", "status": "new"}, {"file": "src/x.c", "status": "exported"},
                                      {"file": "src/y.c", "status": "exported"}])
        self.assertEqual((Path(b["dir"]) / "src/x.c").read_text(encoding="utf-8"), "旧")
        self.assertFalse((Path(b["dir"]) / "old.c").exists())
        self.assertEqual((self.repo / "src/x.c").read_text(encoding="utf-8"), "新")

    def test_files_changed_outside_chd_are_exported(self):
        (self.repo / "same.c").write_text("同じ", encoding="utf-8")
        (self.repo / "test_x.c").write_text("旧テスト", encoding="utf-8")
        (self.repo / "done.c").write_text("旧", encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "base2")
        self.record_base(self.git("rev-parse", "HEAD").strip())
        (self.repo / "done.c").write_text("コミット済みの変更", encoding="utf-8")
        self.git("commit", "-q", "-am", "work")
        (self.repo / "test_x.c").write_text("新テスト", encoding="utf-8")
        (self.repo / "added.c").write_text("追加", encoding="utf-8")
        b = self.base()
        files = {f["file"]: f["status"] for f in b["files"]}
        self.assertEqual(len(files), len(b["files"]))
        self.assertEqual((files["test_x.c"], files["done.c"], files["added.c"]), ("exported", "exported", "new"))
        self.assertEqual((Path(b["dir"]) / "test_x.c").read_text(encoding="utf-8"), "旧テスト")
        self.assertEqual((Path(b["dir"]) / "done.c").read_text(encoding="utf-8"), "旧")
        self.assertNotIn("same.c", files)
        self.assertTrue((Path(b["repo_dir"]) / "same.c").is_file())

    def test_xddp_dirs_in_repo_are_not_changes(self):
        self.record_base()
        for d in ("xddp", "baseline_docs"):
            (self.repo / d).mkdir()
            (self.repo / d / "n.md").write_text("x", encoding="utf-8")
        (self.ws / "xddp.config.md").write_text(
            "```\nREPOS:\n  repo-a: ./repo-a\nXDDP_DIR: repo-a/xddp\nDOCS_DIR: repo-a/baseline_docs\n```\n", encoding="utf-8")
        self.assertFalse([f for f in self.base()["files"] if f["file"].endswith("n.md")])

    def test_unavailable_when_changes_unknown(self):
        self.record_base()
        with mock.patch.object(mod.xddp_vcs, "git_changed_files", return_value=(1, [], "失敗")):
            b = self.base()
        self.assertEqual((b["status"], b["repo_dir"], b["reason"]), ("unavailable", None, "失敗"))

    def test_unavailable_reasons(self):
        self.record_base("0" * 40)
        self.assertIn("リビジョン", self.base()["reason"])
        self.record_base()
        self.config("repo-a", vcs="none")
        self.assertIn("git", self.base()["reason"])
        self.config("repo-b")
        self.assertIn("REPOS", self.base()["reason"])

    def test_pending_file_is_read(self):
        self.record_base()
        text = (self.cp / self.TARGET).read_text(encoding="utf-8").replace("src/x.c", "src/z.c")
        self.write(self.TARGET + ".pending", text)
        self.assertIn({"file": "src/z.c", "status": "new"}, self.base(self.TARGET + ".pending")["files"])

    def test_index_has_no_base_source(self):
        self.record_base()
        self.assertEqual(self.context("06_design/repo-a/CHD-CR-T.md", "CHD"), EMPTY)


class PathsTest(unittest.TestCase):
    def test_cell_forms(self):
        for cell, want in (("`README.md`（説明の表）", ["README.md"]), ("なし（本ファイルで設計する分）", []),
                           ("-", []), ("./src/a.c:12-20", ["src/a.c"]), ("`a.c`・`b.c`", ["a.c", "b.c"]),
                           ("src/a.c (新規)", ["src/a.c"])):
            self.assertEqual(mod.paths_in(cell), want, cell)


class ErrorTest(Base):
    def fails(self, target):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(mod.main(["--target", str(target), "--doc-type", "TSP"]), 1)
        self.assertTrue(err.getvalue().strip())

    def test_missing_target(self):
        self.fails(self.cp / "none.md")

    def test_missing_crs(self):
        (self.cp / f"03_change-requirements/CRS-{CR}.md").unlink()
        self.fails(self.tsp_a)


if __name__ == "__main__":
    unittest.main()
