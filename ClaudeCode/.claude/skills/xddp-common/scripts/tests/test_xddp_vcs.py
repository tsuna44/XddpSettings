import argparse
import contextlib
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import xddp_vcs as mod  # noqa: E402

SCRIPT_PATH = Path(__file__).resolve().parent.parent / "xddp_vcs.py"


def _git(repo: Path, *args) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True)


def _init_repo(repo: Path, initial_branch: str = "main") -> Path:
    repo.mkdir(parents=True, exist_ok=True)
    _git(repo, "init", "-q")
    _git(repo, "symbolic-ref", "HEAD", f"refs/heads/{initial_branch}")
    _git(repo, "config", "user.email", "test@example.com")
    _git(repo, "config", "user.name", "Test")
    return repo


def _write(repo: Path, relpath: str, content: str = "x") -> None:
    p = repo / relpath
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")


def _commit_all(repo: Path, message: str = "commit") -> None:
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", message)


def _ns(ignore_path=None) -> argparse.Namespace:
    return argparse.Namespace(ignore_path=ignore_path or [])


class RepoTestCaseBase(unittest.TestCase):
    """初期コミット1件を持つ標準リポジトリ（main ブランチ）を用意する共通 setUp。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        _init_repo(self.repo)
        _write(self.repo, "a.txt", "1")
        _commit_all(self.repo, "init")

    def tearDown(self):
        self.tmp.cleanup()


class GitBranchBasicTestCase(RepoTestCaseBase):
    def test_create_and_switch_basic(self):
        code = mod.git_branch(self.repo, "feature/x", "auto", _ns())
        self.assertEqual(code, 0)
        branch = _git(self.repo, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
        self.assertEqual(branch, "feature/x")

    def test_idempotent_second_call_switches_to_existing(self):
        mod.git_branch(self.repo, "feature/x", "auto", _ns())
        code = mod.git_branch(self.repo, "feature/x", "auto", _ns())
        self.assertEqual(code, 0)
        branch = _git(self.repo, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
        self.assertEqual(branch, "feature/x")

    def test_new_branch_branches_from_base_ref_not_current_head(self):
        # 別 CR の作業ブランチを模擬する: feature/CR-other に固有のコミットBを追加する
        _git(self.repo, "switch", "-c", "feature/CR-other")
        _write(self.repo, "b.txt", "2")
        _commit_all(self.repo, "commit B")
        commit_b = _git(self.repo, "rev-parse", "HEAD").stdout.strip()

        code = mod.git_branch(self.repo, "feature/CR-new", "auto", _ns())
        self.assertEqual(code, 0)

        result = _git(self.repo, "merge-base", "--is-ancestor", commit_b, "HEAD")
        self.assertNotEqual(result.returncode, 0, "新ブランチが別CRブランチのコミットを含んでいる")

    def test_switch_existing_branch_ignores_nonexistent_base_ref(self):
        mod.git_branch(self.repo, "feature/target", "auto", _ns())
        _git(self.repo, "switch", "main")
        code = mod.git_branch(self.repo, "feature/target", "nonexistent-ref", _ns())
        self.assertEqual(code, 0)
        branch = _git(self.repo, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
        self.assertEqual(branch, "feature/target")

    def test_branch_create_when_same_name_tag_exists(self):
        _git(self.repo, "tag", "feature/tagged")
        code = mod.git_branch(self.repo, "feature/tagged", "auto", _ns())
        self.assertEqual(code, 0)
        detached_check = _git(self.repo, "symbolic-ref", "-q", "HEAD")
        self.assertEqual(detached_check.returncode, 0, "HEAD が detached になっている")
        # rev-parse --abbrev-ref・symbolic-ref --short はタグとの同名衝突時に "heads/" 接頭辞を
        # 付けて曖昧さを解消して表示するため、ブランチ名の直接取得には --show-current を使う。
        branch = _git(self.repo, "branch", "--show-current").stdout.strip()
        self.assertEqual(branch, "feature/tagged")


class DirtyGateTestCase(RepoTestCaseBase):
    def test_new_branch_blocked_when_dirty(self):
        _write(self.repo, "a.txt", "changed")
        code = mod.git_branch(self.repo, "feature/new", "auto", _ns())
        self.assertNotEqual(code, 0)
        result = _git(self.repo, "show-ref", "--verify", "--quiet", "refs/heads/feature/new")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual((self.repo / "a.txt").read_text(), "changed")

    def test_existing_branch_switch_blocked_when_dirty_and_different_branch(self):
        mod.git_branch(self.repo, "feature/target", "auto", _ns())
        _git(self.repo, "switch", "main")
        _write(self.repo, "a.txt", "dirty-on-main")
        code = mod.git_branch(self.repo, "feature/target", "auto", _ns())
        self.assertNotEqual(code, 0)
        branch = _git(self.repo, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
        self.assertEqual(branch, "main")
        self.assertEqual((self.repo / "a.txt").read_text(), "dirty-on-main")

    def test_existing_branch_switch_allowed_when_dirty_and_same_branch(self):
        mod.git_branch(self.repo, "feature/target", "auto", _ns())
        _write(self.repo, "a.txt", "dirty-on-target")
        code = mod.git_branch(self.repo, "feature/target", "auto", _ns())
        self.assertEqual(code, 0)
        branch = _git(self.repo, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
        self.assertEqual(branch, "feature/target")


class IgnorePathTestCase(RepoTestCaseBase):
    def _make_dirty_xddp_dir(self):
        _write(self.repo, "xddp/note.md", "x")

    def _make_dirty_other_file(self):
        _write(self.repo, "src/a.py", "x")

    def test_new_branch_with_ignore_path_succeeds(self):
        self._make_dirty_xddp_dir()
        code = mod.git_branch(
            self.repo, "feature/x", "auto", _ns([str(self.repo / "xddp")])
        )
        self.assertEqual(code, 0)

    def test_new_branch_without_ignore_path_blocked(self):
        self._make_dirty_xddp_dir()
        code = mod.git_branch(self.repo, "feature/x", "auto", _ns())
        self.assertNotEqual(code, 0)

    def test_new_branch_with_ignore_path_still_blocked_by_other_dirty_file(self):
        self._make_dirty_xddp_dir()
        self._make_dirty_other_file()
        code = mod.git_branch(
            self.repo, "feature/x", "auto", _ns([str(self.repo / "xddp")])
        )
        self.assertNotEqual(code, 0)

    def test_existing_branch_switch_with_ignore_path_succeeds(self):
        mod.git_branch(self.repo, "feature/target", "auto", _ns())
        _git(self.repo, "switch", "main")
        self._make_dirty_xddp_dir()
        code = mod.git_branch(
            self.repo, "feature/target", "auto", _ns([str(self.repo / "xddp")])
        )
        self.assertEqual(code, 0)

    def test_existing_branch_switch_without_ignore_path_blocked(self):
        mod.git_branch(self.repo, "feature/target", "auto", _ns())
        _git(self.repo, "switch", "main")
        self._make_dirty_xddp_dir()
        code = mod.git_branch(self.repo, "feature/target", "auto", _ns())
        self.assertNotEqual(code, 0)

    def test_existing_branch_switch_ignore_path_still_blocked_by_other_dirty(self):
        mod.git_branch(self.repo, "feature/target", "auto", _ns())
        _git(self.repo, "switch", "main")
        self._make_dirty_xddp_dir()
        self._make_dirty_other_file()
        code = mod.git_branch(
            self.repo, "feature/target", "auto", _ns([str(self.repo / "xddp")])
        )
        self.assertNotEqual(code, 0)

    def test_resolve_ignore_pathspecs_outside_worktree_and_nonexistent(self):
        outside = self.repo.parent
        nonexistent = self.repo / "does-not-exist"
        result = mod.resolve_ignore_pathspecs(self.repo, [str(outside), str(nonexistent)])
        self.assertEqual(result, [])

    def test_resolve_ignore_pathspecs_inside_worktree(self):
        self._make_dirty_xddp_dir()
        result = mod.resolve_ignore_pathspecs(self.repo, [str(self.repo / "xddp")])
        self.assertEqual(result, [":(exclude)xddp"])


class ResolveBaseRefTestCase(unittest.TestCase):
    def test_origin_head_not_stripped(self):
        with tempfile.TemporaryDirectory() as td:
            repo = _init_repo(Path(td), initial_branch="trunk")
            _write(repo, "a.txt", "1")
            _commit_all(repo, "init")
            sha = _git(repo, "rev-parse", "HEAD").stdout.strip()
            _git(repo, "update-ref", "refs/remotes/origin/main", sha)
            _git(repo, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")
            result = mod.resolve_base_ref(repo, "auto")
            self.assertEqual(result, "origin/main")

    def test_main_fallback_when_no_origin(self):
        with tempfile.TemporaryDirectory() as td:
            repo = _init_repo(Path(td), initial_branch="main")
            _write(repo, "a.txt", "1")
            _commit_all(repo, "init")
            result = mod.resolve_base_ref(repo, "auto")
            self.assertEqual(result, "main")

    def test_master_fallback_when_no_main(self):
        with tempfile.TemporaryDirectory() as td:
            repo = _init_repo(Path(td), initial_branch="master")
            _write(repo, "a.txt", "1")
            _commit_all(repo, "init")
            result = mod.resolve_base_ref(repo, "auto")
            self.assertEqual(result, "master")

    def test_head_fallback_with_warning_when_nothing_resolves(self):
        with tempfile.TemporaryDirectory() as td:
            repo = _init_repo(Path(td), initial_branch="trunk")
            _write(repo, "a.txt", "1")
            _commit_all(repo, "init")
            buf = io.StringIO()
            with contextlib.redirect_stderr(buf):
                result = mod.resolve_base_ref(repo, "auto")
            self.assertEqual(result, "HEAD")
            self.assertIn("base ref を解決できない", buf.getvalue())

    def test_non_auto_value_passthrough(self):
        with tempfile.TemporaryDirectory() as td:
            repo = _init_repo(Path(td))
            result = mod.resolve_base_ref(repo, "develop")
            self.assertEqual(result, "develop")


class ZeroCommitTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = _init_repo(Path(self.tmp.name))

    def tearDown(self):
        self.tmp.cleanup()

    def test_branch_create_with_no_commits_succeeds(self):
        code = mod.git_branch(self.repo, "feature/CR-new", "auto", _ns())
        self.assertEqual(code, 0)
        branch = _git(self.repo, "symbolic-ref", "--short", "HEAD").stdout.strip()
        self.assertEqual(branch, "feature/CR-new")

    def test_branch_create_with_no_commits_does_not_call_resolve_base_ref(self):
        with mock.patch.object(
            mod, "resolve_base_ref", side_effect=AssertionError("must not be called")
        ) as spy:
            code = mod.git_branch(self.repo, "feature/CR-new", "auto", _ns())
        spy.assert_not_called()
        self.assertEqual(code, 0)

    def test_revert_with_no_commits_succeeds(self):
        code = mod.git_revert(self.repo, untracked=False)
        self.assertEqual(code, 0)

    def test_revert_with_no_commits_and_untracked_removes_files(self):
        _write(self.repo, "junk.txt", "x")
        code = mod.git_revert(self.repo, untracked=True)
        self.assertEqual(code, 0)
        self.assertFalse((self.repo / "junk.txt").exists())


class GitCommitTestCase(RepoTestCaseBase):
    def test_commit_prints_status_before_commit(self):
        _write(self.repo, "b.txt", "new")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = mod.git_commit(self.repo, "add b")
        self.assertEqual(code, 0)
        self.assertIn("b.txt", buf.getvalue())
        subject = _git(self.repo, "log", "-1", "--format=%s").stdout.strip()
        self.assertEqual(subject, "add b")

    def test_commit_message_with_quotes_and_backticks(self):
        _write(self.repo, "c.txt", "new")
        message = 'foo "bar" `baz`'
        code = mod.git_commit(self.repo, message)
        self.assertEqual(code, 0)
        subject = _git(self.repo, "log", "-1", "--format=%s").stdout.strip()
        self.assertEqual(subject, message)


class GitRevertTestCase(RepoTestCaseBase):
    def test_revert_resets_tracked_changes(self):
        _write(self.repo, "a.txt", "modified")
        code = mod.git_revert(self.repo, untracked=False)
        self.assertEqual(code, 0)
        self.assertEqual((self.repo / "a.txt").read_text(), "1")

    def test_revert_prints_untracked_list_before_clean(self):
        _write(self.repo, "junk.txt", "x")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = mod.git_revert(self.repo, untracked=True)
        self.assertEqual(code, 0)
        self.assertIn("junk.txt", buf.getvalue())
        self.assertFalse((self.repo / "junk.txt").exists())


class GitRevertKeepTestCase(RepoTestCaseBase):
    KEEP = ["tests/test_new.py", "nd/sub/keep.txt", "sp [x]/k*.txt", "tail "]

    def revert(self, repo, keep, untracked=True):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            return mod.git_revert(repo, untracked, keep), buf.getvalue()

    def test_keeps_only_listed_untracked_files(self):
        for f in self.KEEP + ["tests/other.py", "nd/sub/drop.txt", "sp [x]/kz.txt", "x/tests/test_new.py", "junk"]:
            _write(self.repo, f)
        _write(self.repo, "a.txt", "modified")
        code, out = self.revert(self.repo, self.KEEP + ["missing.txt"])
        self.assertEqual(code, 0, out)
        self.assertEqual((self.repo / "a.txt").read_text(), "1")
        _, left, _ = mod.git_changed_files(self.repo, None, [])
        self.assertEqual(left, sorted(self.KEEP))
        self.assertNotIn("test_new.py", out.replace("x/tests", ""))

    def test_tracked_file_is_reset_even_if_kept(self):
        _write(self.repo, "a.txt", "modified")
        self.assertEqual(self.revert(self.repo, ["a.txt"])[0], 0)
        self.assertEqual((self.repo / "a.txt").read_text(), "1")

    def test_repo_below_worktree_root(self):
        _write(self.repo, "pkg/src.c")
        _commit_all(self.repo, "pkg")
        for f in ("pkg/tests/t.py", "pkg/tests/junk", "outside.txt"):
            _write(self.repo, f)
        self.assertEqual(self.revert(self.repo / "pkg", ["tests/t.py"])[0], 0)
        self.assertTrue((self.repo / "pkg/tests/t.py").exists())
        self.assertFalse((self.repo / "pkg/tests/junk").exists())

    def test_outside_path_changes_nothing(self):
        _write(self.repo, "a.txt", "modified")
        _write(self.repo, "junk")
        for bad in ("../x", str(self.repo / "junk"), "", ".", "d/../.."):
            for untracked in (True, False):
                self.assertEqual(self.revert(self.repo, ["junk", bad], untracked)[0], 2, bad)
        self.assertEqual((self.repo / "a.txt").read_text(), "modified")
        self.assertTrue((self.repo / "junk").exists())

    def test_cli(self):
        _write(self.repo, "t1")
        _write(self.repo, "t 2")
        _write(self.repo, "junk")
        r = subprocess.run([sys.executable, str(SCRIPT_PATH), "revert", "--repo", str(self.repo), "--untracked",
                            "--keep", "t1", "--keep", "t 2"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(mod.git_changed_files(self.repo, None, [])[1], ["t 2", "t1"])


class SubfolderTestCase(unittest.TestCase):
    """repo が git のルートの下のフォルダのとき、隣のフォルダに触らない・返すパスは repo から数える。"""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = _init_repo(Path(tmp.name) / "mono")
        self.repo = self.root / "svc"
        for f in ("svc/a.c", "svc/A2.c", "svc/d/x", "svc/f", "svc/gone", "other/o"):
            _write(self.root, f, "1")
        _commit_all(self.root, "init")

    def quiet(self, fn, *a):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            code = fn(*a)
        return code, buf.getvalue()

    def revert(self, repo=None, keep=None):
        code, out = self.quiet(mod.git_revert, repo or self.repo, True, keep)
        self.assertEqual(code, 0, out)

    def short(self):
        return _git(self.root, "status", "--short", "-uall").stdout.splitlines()

    def touch_other(self):
        _write(self.root, "other/o", "2")
        _write(self.root, "other/staged", "s")
        _git(self.root, "add", "other/staged")
        _write(self.root, "other/untracked", "u")

    OTHER = [" M other/o", "A  other/staged", "?? other/untracked"]

    def test_revert_leaves_other_folders(self):
        self.touch_other()
        _write(self.repo, "a.c", "2")
        _write(self.repo, "staged")
        _git(self.repo, "add", "staged")
        _write(self.repo, "junk")
        _write(self.repo, "kept")
        (self.repo / "gone").unlink()
        self.revert(keep=["kept"])
        self.assertEqual(sorted(self.short()), sorted(self.OTHER + ["?? svc/kept"]))
        self.assertEqual((self.repo / "a.c").read_text(), "1")

    def test_revert_folder_without_tracked_files(self):
        _write(self.root, "empty/junk")
        self.revert(self.root / "empty")
        self.assertFalse((self.root / "empty/junk").exists())
        _write(self.root, "empty/staged")
        _git(self.root, "add", "-A")
        self.revert(self.root / "empty")
        self.assertEqual(self.short(), [])

    def test_revert_renames_and_replacements(self):
        def case_rename():
            _git(self.repo, "mv", "A2.c", "a2.c")

        def dir_to_file():
            shutil.rmtree(self.repo / "d")
            _write(self.repo, "d")

        def file_to_dir():
            (self.repo / "f").unlink()
            _write(self.repo, "f/y")

        for change in (case_rename, dir_to_file, file_to_dir):
            with self.subTest(change.__name__):
                change()
                _git(self.repo, "add", "-A")
                self.assertTrue(self.short())
                self.revert()
                self.assertEqual(self.short(), [])
                self.assertIn("A2.c", [p.name for p in self.repo.iterdir()])

    def test_revert_does_not_delete_through_symlink(self):
        outside = self.root.parent / "outside"
        _write(outside, "n", "大事")
        _write(self.repo, "d/n")
        _git(self.repo, "add", "-A")
        shutil.rmtree(self.repo / "d")
        (self.repo / "d").symlink_to(outside)
        self.revert()
        self.assertEqual((outside / "n").read_text(encoding="utf-8"), "大事")
        self.assertEqual(self.short(), [])

    def test_revert_conflicts(self):
        def put(name, text):
            if text is None:
                _git(self.repo, "rm", "-q", name)
            else:
                _write(self.repo, name, text)

        for kind, ours, theirs in (("both", "m", "b"), ("theirs_del", "m", None), ("ours_del", None, "b")):
            with self.subTest(kind):
                _git(self.root, "checkout", "-q", "-B", "main")
                base = _git(self.root, "rev-parse", "HEAD").stdout.strip()
                _git(self.root, "checkout", "-q", "-B", "side")
                put("a.c", theirs)
                _write(self.root, "other/new")
                _commit_all(self.root)
                _git(self.root, "checkout", "-q", "main")
                put("a.c", ours)
                _commit_all(self.root)
                self.assertNotEqual(_git(self.root, "merge", "side").returncode, 0)
                self.revert()
                self.assertEqual(self.short(), ["A  other/new"])
                self.assertEqual((self.repo / "a.c").exists(), ours is not None)
                _git(self.root, "reset", "-q", "--hard", base)

    def test_commit_only_this_folder(self):
        self.touch_other()
        _write(self.repo, "a.c", "2")
        _write(self.repo, "new")
        code, out = self.quiet(mod.git_commit, self.repo, "m")
        self.assertEqual(code, 0, out)
        self.assertNotIn("other", out)
        self.assertEqual(_git(self.root, "show", "--name-only", "--format=", "HEAD").stdout.split(), ["svc/a.c", "svc/new"])
        self.assertEqual(sorted(self.short()), sorted(self.OTHER))

    def test_status_sees_only_this_folder(self):
        self.touch_other()
        outside = [str(self.root / "other")]
        self.assertEqual([mod.git_status(self.repo), mod.git_status(self.repo, outside)], ["clean", "clean"])
        _write(self.repo, "a.c", "2")
        self.assertEqual([mod.git_status(self.repo), mod.git_status(self.repo, outside)], ["dirty", "dirty"])

    def test_paths_are_relative_to_repo(self):
        base = _git(self.root, "rev-parse", "HEAD").stdout.strip()
        self.touch_other()
        _write(self.repo, "a.c", "2")
        _write(self.repo, "日本 語")
        _write(self.repo, "xddp/x")
        _git(self.repo, "mv", "f", "g")
        ign = [str(self.repo / "xddp")]
        self.assertEqual(mod.git_changed_files(self.repo, None, ign), (0, ["a.c", "g", "日本 語"], ""))
        code, files, _ = mod.git_changed_files(self.repo, base, ign)
        self.assertEqual((code, files), (0, ["a.c", "g", "日本 語"]))

    def test_other_ref_files_are_relative_to_repo(self):
        base = _git(self.root, "rev-parse", "HEAD").stdout.strip()
        _git(self.root, "checkout", "-q", "-b", "side")
        _write(self.repo, "side")
        _write(self.root, "other/side")
        _commit_all(self.root)
        _git(self.root, "checkout", "-q", "main")
        self.assertEqual(mod.git_other_ref_files(self.repo, base, []), (0, ["side"], ""))


class RootRevertDuringMergeTestCase(RepoTestCaseBase):
    def test_merge_state_is_cleared(self):
        _git(self.repo, "checkout", "-q", "-b", "side")
        _write(self.repo, "a.txt", "b")
        _commit_all(self.repo)
        _git(self.repo, "checkout", "-q", "main")
        _write(self.repo, "a.txt", "m")
        _commit_all(self.repo)
        self.assertNotEqual(_git(self.repo, "merge", "side").returncode, 0)
        self.assertEqual(mod.git_revert(self.repo, False), 0)
        self.assertFalse((self.repo / ".git/MERGE_HEAD").exists())
        self.assertEqual(mod.git_status(self.repo), "clean")


class GitStatusTestCase(RepoTestCaseBase):
    def test_clean_and_dirty(self):
        self.assertEqual(mod.git_status(self.repo), "clean")
        _write(self.repo, "a.txt", "changed")
        self.assertEqual(mod.git_status(self.repo), "dirty")

    def test_status_returns_unknown_on_nonzero_exit(self):
        fake = subprocess.CompletedProcess(
            args=["git", "status", "--short"], returncode=128, stdout="", stderr="fatal"
        )
        with mock.patch.object(mod, "_run_git", return_value=fake):
            result = mod.git_status(self.repo)
        self.assertEqual(result, "unknown")

    def test_ignore_path_excludes_xddp_dir(self):
        _write(self.repo, "xddp/CR-1/progress.md", "x")
        self.assertEqual(mod.git_status(self.repo), "dirty")
        self.assertEqual(mod.git_status(self.repo, [str(self.repo / "xddp")]), "clean")
        _write(self.repo, "a.txt", "changed")
        self.assertEqual(mod.git_status(self.repo, [str(self.repo / "xddp")]), "dirty")

    def test_cli_status_ignore_path(self):
        _write(self.repo, "xddp/CR-1/progress.md", "x")
        parser = mod.build_parser()
        args = parser.parse_args(["status", "--repo", str(self.repo), "--vcs-type", "git",
                                  "--ignore-path", str(self.repo / "xddp")])
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            args.func(args)
        self.assertEqual(buf.getvalue().strip(), "clean")


class GitMergeBaseTestCase(RepoTestCaseBase):
    def _cli(self, *argv):
        parser = mod.build_parser()
        args = parser.parse_args(["merge-base", "--repo", str(self.repo), *argv])
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            args.func(args)
        return json.loads(buf.getvalue())

    def test_branch_point(self):
        base = _git(self.repo, "rev-parse", "HEAD").stdout.strip()
        _git(self.repo, "switch", "-q", "-c", "xddp/CR-1")
        _write(self.repo, "b.txt", "2")
        _commit_all(self.repo, "cr change")
        self.assertEqual(self._cli("--base-ref", "main"), {"base": base, "is_head": False})
        self.assertEqual(self._cli("--base-ref", "auto"), {"base": base, "is_head": False})

    def test_is_head_when_on_base_branch(self):
        head = _git(self.repo, "rev-parse", "HEAD").stdout.strip()
        self.assertEqual(self._cli("--base-ref", "main"), {"base": head, "is_head": True})

    def test_unknown_ref_and_none(self):
        self.assertEqual(self._cli("--base-ref", "no-such-branch"), {"base": None, "is_head": False})
        self.assertEqual(self._cli("--base-ref", "main", "--vcs-type", "none"),
                         {"base": None, "is_head": False})

    def test_no_commit(self):
        with tempfile.TemporaryDirectory() as d:
            repo = _init_repo(Path(d))
            self.assertEqual(mod.git_merge_base(repo, "auto"), {"base": None, "is_head": False})


class GitBinaryMissingTestCase(unittest.TestCase):
    def test_branch_missing_git_binary(self):
        with mock.patch.object(mod, "_run_git", side_effect=FileNotFoundError()):
            buf = io.StringIO()
            with contextlib.redirect_stderr(buf):
                code = mod.git_branch(Path("/tmp"), "x", "auto", _ns())
        self.assertNotEqual(code, 0)
        self.assertIn("git コマンドが見つかりません", buf.getvalue())

    def test_commit_missing_git_binary(self):
        with mock.patch.object(mod, "_run_git", side_effect=FileNotFoundError()):
            buf = io.StringIO()
            with contextlib.redirect_stderr(buf):
                code = mod.git_commit(Path("/tmp"), "msg")
        self.assertNotEqual(code, 0)
        self.assertIn("git コマンドが見つかりません", buf.getvalue())

    def test_revert_missing_git_binary(self):
        with mock.patch.object(mod, "_run_git", side_effect=FileNotFoundError()):
            buf = io.StringIO()
            with contextlib.redirect_stderr(buf):
                code = mod.git_revert(Path("/tmp"), untracked=False)
        self.assertNotEqual(code, 0)
        self.assertIn("git コマンドが見つかりません", buf.getvalue())

    def test_status_missing_git_binary_returns_unknown(self):
        with mock.patch.object(mod, "_run_git", side_effect=FileNotFoundError()):
            result = mod.git_status(Path("/tmp"))
        self.assertEqual(result, "unknown")


class ResolveVcsTypeTestCase(unittest.TestCase):
    def test_auto_with_git_repo(self):
        with tempfile.TemporaryDirectory() as td:
            repo = _init_repo(Path(td))
            args = argparse.Namespace(vcs_type="auto", repo=str(repo))
            self.assertEqual(mod.resolve_vcs_type(args), "git")

    def test_auto_without_git_repo_falls_back_to_none(self):
        with tempfile.TemporaryDirectory() as td:
            args = argparse.Namespace(vcs_type="auto", repo=td)
            self.assertEqual(mod.resolve_vcs_type(args), "none")

    def test_auto_with_svn_only_repo_falls_back_to_none(self):
        with tempfile.TemporaryDirectory() as td:
            (Path(td) / ".svn").mkdir()
            args = argparse.Namespace(vcs_type="auto", repo=td)
            self.assertEqual(mod.resolve_vcs_type(args), "none")

    def test_explicit_value_bypasses_detection(self):
        args = argparse.Namespace(vcs_type="git", repo="/does/not/exist")
        self.assertEqual(mod.resolve_vcs_type(args), "git")


class ChangedFilesTestCase(RepoTestCaseBase):
    def test_worktree_changes(self):
        _write(self.repo, "a.txt", "2")
        _write(self.repo, "new/dir/n.txt")
        _write(self.repo, "staged.txt")
        _git(self.repo, "add", "staged.txt")
        code, files, _ = mod.git_changed_files(self.repo, None, [])
        self.assertEqual(code, 0)
        self.assertEqual(files, ["a.txt", "new/dir/n.txt", "staged.txt"])

    def test_rename_reports_new_name(self):
        _git(self.repo, "mv", "a.txt", "b.txt")
        _, files, _ = mod.git_changed_files(self.repo, None, [])
        self.assertEqual(files, ["b.txt"])

    def test_ignore_path(self):
        _write(self.repo, "xddp/CR-1/x.md")
        _write(self.repo, "src.c")
        _, files, _ = mod.git_changed_files(self.repo, None, [str(self.repo / "xddp")])
        self.assertEqual(files, ["src.c"])

    def test_since_includes_commits_and_skips_reverted(self):
        base = _git(self.repo, "rev-parse", "HEAD").stdout.strip()
        _write(self.repo, "c.txt")
        _commit_all(self.repo, "add c")
        _write(self.repo, "a.txt", "2")
        _commit_all(self.repo, "change a")
        _write(self.repo, "a.txt", "1")
        _commit_all(self.repo, "revert a")
        _write(self.repo, "u.txt")
        _, files, _ = mod.git_changed_files(self.repo, base, [])
        self.assertEqual(files, ["c.txt", "u.txt"])
        _, files, _ = mod.git_changed_files(self.repo, None, [])
        self.assertEqual(files, ["u.txt"])

    def test_since_unknown_rev(self):
        code, _, err = mod.git_changed_files(self.repo, "0" * 40, [])
        self.assertEqual(code, 2)
        self.assertTrue(err)


class HeadTestCase(RepoTestCaseBase):
    def test_head_and_branch(self):
        out = mod.git_head(self.repo)
        self.assertEqual(out["branch"], "main")
        self.assertEqual(out["head"], _git(self.repo, "rev-parse", "HEAD").stdout.strip())
        self.assertNotIn("is_ancestor", out)

    def test_detached(self):
        _git(self.repo, "checkout", "-q", "--detach")
        self.assertIsNone(mod.git_head(self.repo)["branch"])

    def test_is_ancestor(self):
        base = _git(self.repo, "rev-parse", "HEAD").stdout.strip()
        _git(self.repo, "switch", "-q", "-c", "side")
        _write(self.repo, "s.txt")
        _commit_all(self.repo, "side")
        side = _git(self.repo, "rev-parse", "HEAD").stdout.strip()
        _git(self.repo, "switch", "-q", "main")
        self.assertTrue(mod.git_head(self.repo, base)["is_ancestor"])
        self.assertFalse(mod.git_head(self.repo, side)["is_ancestor"])
        self.assertFalse(mod.git_head(self.repo, "0" * 40)["is_ancestor"])

    def test_no_commits(self):
        with tempfile.TemporaryDirectory() as d:
            repo = _init_repo(Path(d) / "r")
            out = mod.git_head(repo, "HEAD")
        self.assertIsNone(out["head"])
        self.assertEqual(out["branch"], "main")
        self.assertFalse(out["is_ancestor"])


class OtherRefFilesTestCase(RepoTestCaseBase):
    def setUp(self):
        super().setUp()
        self.base = _git(self.repo, "rev-parse", "HEAD").stdout.strip()

    def test_other_branch_commit(self):
        _git(self.repo, "switch", "-q", "-c", "side")
        _write(self.repo, "trial.c")
        _commit_all(self.repo, "trial")
        _git(self.repo, "switch", "-q", "main")
        code, files, _ = mod.git_other_ref_files(self.repo, self.base, [])
        self.assertEqual((code, files), (0, ["trial.c"]))

    def test_stash_unstaged_tracked_change(self):
        _write(self.repo, "a.txt", "2")
        _git(self.repo, "stash", "-q")
        _, files, _ = mod.git_other_ref_files(self.repo, self.base, [])
        self.assertEqual(files, ["a.txt"])

    def test_stash_untracked(self):
        _write(self.repo, "b.txt", "1")
        _commit_all(self.repo, "b")
        base = _git(self.repo, "rev-parse", "HEAD").stdout.strip()
        _write(self.repo, "u.txt")
        _git(self.repo, "stash", "-q", "-u")
        _, files, _ = mod.git_other_ref_files(self.repo, base, [])
        self.assertEqual(files, ["u.txt"])

    def test_merge_commit_on_other_branch(self):
        _git(self.repo, "switch", "-q", "-c", "side")
        _git(self.repo, "switch", "-q", "-c", "feat")
        _write(self.repo, "f.txt")
        _commit_all(self.repo, "feat")
        _git(self.repo, "switch", "-q", "side")
        _write(self.repo, "s.txt")
        _commit_all(self.repo, "side")
        _git(self.repo, "merge", "-q", "--no-ff", "-m", "merge", "feat")
        _git(self.repo, "switch", "-q", "main")
        _, files, _ = mod.git_other_ref_files(self.repo, self.base, [])
        self.assertEqual(files, ["f.txt", "s.txt"])

    def test_excludes_head_and_before_rev(self):
        _write(self.repo, "old.txt")
        _commit_all(self.repo, "old")
        base = _git(self.repo, "rev-parse", "HEAD").stdout.strip()
        _git(self.repo, "branch", "keep-old")
        _write(self.repo, "onhead.txt")
        _commit_all(self.repo, "on head")
        _, files, _ = mod.git_other_ref_files(self.repo, base, [])
        self.assertEqual(files, [])

    def test_ignore_path_and_unknown_rev(self):
        _git(self.repo, "switch", "-q", "-c", "side")
        _write(self.repo, "xddp/x.md")
        _write(self.repo, "t.c")
        _commit_all(self.repo, "side")
        _git(self.repo, "switch", "-q", "main")
        (self.repo / "xddp").mkdir(exist_ok=True)
        _, files, _ = mod.git_other_ref_files(self.repo, self.base, [str(self.repo / "xddp")])
        self.assertEqual(files, ["t.c"])
        code, _, _ = mod.git_other_ref_files(self.repo, "0" * 40, [])
        self.assertEqual(code, 2)


class NewCommandsCliTestCase(unittest.TestCase):
    def _cli(self, *argv):
        r = subprocess.run([sys.executable, str(SCRIPT_PATH), *argv], capture_output=True, text=True)
        return r.returncode, r.stdout, r.stderr

    def test_none_outputs(self):
        with tempfile.TemporaryDirectory() as d:
            code, out, _ = self._cli("changed-files", "--repo", d, "--vcs-type", "none")
            self.assertEqual((code, json.loads(out)), (0, {"known": False, "files": []}))
            code, out, _ = self._cli("head", "--repo", d, "--vcs-type", "none", "--is-ancestor-of-head", "x")
            self.assertEqual(json.loads(out), {"head": None, "branch": None, "is_ancestor": False})
            code, out, _ = self._cli("other-ref-files", "--repo", d, "--vcs-type", "none", "--since", "x")
            self.assertEqual(json.loads(out), {"files": []})

    def test_git_since_missing_rev_exit_2(self):
        with tempfile.TemporaryDirectory() as d:
            repo = _init_repo(Path(d) / "r")
            _write(repo, "a")
            _commit_all(repo)
            code, _, err = self._cli("changed-files", "--repo", str(repo), "--since", "0" * 40)
            self.assertEqual(code, 2)
            self.assertTrue(err)
            code, out, _ = self._cli("changed-files", "--repo", str(repo))
            self.assertEqual(json.loads(out), {"known": True, "files": []})


class CliDispatchTestCase(unittest.TestCase):
    def test_cmd_detect_prints_vcs_type(self):
        with tempfile.TemporaryDirectory() as td:
            repo = _init_repo(Path(td))
            parser = mod.build_parser()
            args = parser.parse_args(["detect", "--repo", str(repo), "--vcs-type", "auto"])
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                args.func(args)
            self.assertEqual(buf.getvalue().strip(), "git")

    def test_vcs_type_svn_rejected_by_argparse(self):
        parser = mod.build_parser()
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                parser.parse_args(["detect", "--repo", ".", "--vcs-type", "svn"])

    def test_repo_required(self):
        parser = mod.build_parser()
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                parser.parse_args(["detect"])

    def test_base_ref_required_for_branch(self):
        parser = mod.build_parser()
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                parser.parse_args(["branch", "x", "--repo", "."])

    def test_branch_positional_required(self):
        parser = mod.build_parser()
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                parser.parse_args(["branch", "--repo", ".", "--base-ref", "auto"])

    def test_commit_positional_required(self):
        parser = mod.build_parser()
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                parser.parse_args(["commit", "--repo", "."])

    def test_none_vcs_type_branch_commit_revert_are_noop_success(self):
        parser = mod.build_parser()
        cases = [
            ["branch", "x", "--repo", "/does/not/exist", "--vcs-type", "none", "--base-ref", "auto"],
            ["commit", "msg", "--repo", "/does/not/exist", "--vcs-type", "none"],
            ["revert", "--repo", "/does/not/exist", "--vcs-type", "none"],
        ]
        for argv in cases:
            args = parser.parse_args(argv)
            with self.assertRaises(SystemExit) as cm:
                args.func(args)
            self.assertEqual(cm.exception.code, 0, msg=f"failed for {argv}")

    def test_none_vcs_type_status_prints_clean(self):
        parser = mod.build_parser()
        args = parser.parse_args(["status", "--repo", "/does/not/exist", "--vcs-type", "none"])
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            args.func(args)
        self.assertEqual(buf.getvalue().strip(), "clean")

    def test_help_does_not_error(self):
        proc = subprocess.run(
            [sys.executable, str(SCRIPT_PATH), "--help"], capture_output=True, text=True
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        for sub in ["detect", "branch", "commit", "revert", "status"]:
            proc = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), sub, "--help"], capture_output=True, text=True
            )
            self.assertEqual(proc.returncode, 0, msg=f"{sub} --help failed: {proc.stderr}")
            self.assertIn("--repo", proc.stdout)


class ExportFilesTest(RepoTestCaseBase):
    def export(self, files, rev="HEAD", vcs="auto", repo=None):
        self.out = Path(self.tmp.name + "-out")
        self.addCleanup(shutil.rmtree, self.out, True)
        self.out.mkdir(exist_ok=True)
        lst = self.out / "list.json"
        lst.write_text(json.dumps(files, ensure_ascii=False), encoding="utf-8")
        proc = subprocess.run([sys.executable, str(SCRIPT_PATH), "export-files", "--repo", str(repo or self.repo),
                               "--vcs-type", vcs, "--rev", rev, "--out", str(self.out / "o"),
                               "--files-json", str(lst)], capture_output=True, text=True)
        return proc.returncode, (json.loads(proc.stdout) if proc.stdout.strip() else None)

    def test_exports_old_content_without_touching_worktree(self):
        _write(self.repo, "src/日本語 [1].txt", "旧\r\n")
        _commit_all(self.repo)
        base = _git(self.repo, "rev-parse", "HEAD").stdout.strip()
        _write(self.repo, "src/日本語 [1].txt", "新")
        _write(self.repo, "new.txt")
        _commit_all(self.repo)
        _write(self.repo, "a.txt", "作業中")
        _git(self.repo, "add", "a.txt")
        before = _git(self.repo, "status", "--porcelain").stdout
        code, out = self.export(["src/日本語 [1].txt", "new.txt", "a.txt"], rev=base)
        self.assertEqual(code, 0)
        self.assertTrue(out["known"])
        self.assertEqual([f["status"] for f in out["files"]], ["exported", "new", "exported"])
        self.assertEqual((self.out / "o/src/日本語 [1].txt").read_bytes(), "旧\r\n".encode())
        self.assertEqual((self.out / "o/a.txt").read_text(), "1")
        self.assertEqual(_git(self.repo, "status", "--porcelain").stdout, before)

    def test_rejects_paths_outside_repo_and_directories(self):
        _write(self.repo, "src/x.txt")
        _commit_all(self.repo)
        bad = ["/etc/hosts", "../a.txt", "src/../../a.txt", "src", "", "."]
        code, out = self.export(bad)
        self.assertEqual(code, 0)
        self.assertEqual({f["status"] for f in out["files"]}, {"failed"})
        self.assertFalse((self.out / "o").exists())

    def test_missing_rev_and_not_git(self):
        self.assertEqual(self.export(["a.txt"], rev="0" * 40)[0], 2)
        self.assertEqual(self.export(["a.txt"], vcs="none"), (0, {"known": False, "files": []}))


if __name__ == "__main__":
    unittest.main()
