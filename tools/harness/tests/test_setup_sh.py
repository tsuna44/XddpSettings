"""ClaudeCode/setup.sh を仮のリポジトリと仮の HOME で動かし、消えたファイルの後始末を確かめる。"""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

SETUP = Path(__file__).resolve().parents[3] / "ClaudeCode" / "setup.sh"


class SetupShTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.src = root / "repo" / "ClaudeCode" / ".claude"
        self.dest = root / "home" / ".claude"
        self.put(self.src, "skills/xddp-a/SKILL.md", "a")
        self.put(self.src, "skills/xddp-a/scripts/tool.py", "x = 1\n")
        self.put(self.src, "skills/xddp-a/scripts/keep.py", "y = 1\n")
        self.put(self.src, "skills/xddp-b/templates/t b.md", "b")
        self.put(self.src, "agents/xddp-x.md", "x")
        shutil.copy(SETUP, self.src.parent / "setup.sh")
        self.dest.parent.mkdir()

    @staticmethod
    def put(base, rel, text):
        path = base / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def run_setup(self):
        r = subprocess.run(["bash", str(self.src.parent / "setup.sh")], capture_output=True, text=True,
                           env={**os.environ, "HOME": str(self.dest.parent)})
        self.assertEqual((r.returncode, r.stderr), (0, ""), r.stdout)
        return r.stdout

    def installed(self):
        return sorted(str(p.relative_to(self.dest)) for p in self.dest.rglob("*")
                      if p.is_file() and p.name != ".xddp-setup-manifest")

    def test_deleted_files_are_removed_with_empty_folders(self):
        self.run_setup()
        cache = self.put(self.dest, "skills/xddp-a/scripts/__pycache__/tool.cpython-312.pyc", "")
        keep_cache = self.put(self.dest, "skills/xddp-a/scripts/__pycache__/keep.cpython-312.pyc", "")
        for rel in ("skills/xddp-a/scripts/tool.py", "skills/xddp-b/templates/t b.md", "agents/xddp-x.md"):
            (self.src / rel).unlink()
        out = self.run_setup()
        self.assertIn("Removed — no longer in the source (3 files)", out)
        self.assertEqual(self.installed(), sorted([
            "skills/xddp-a/SKILL.md", "skills/xddp-a/scripts/keep.py",
            str(keep_cache.relative_to(self.dest))]))
        self.assertFalse(cache.exists())
        self.assertFalse((self.dest / "skills/xddp-b").exists())
        self.assertTrue((self.dest / "agents").is_dir())
        self.assertNotIn("Removed", self.run_setup())

    def test_edited_file_is_kept_and_reported_every_time(self):
        self.run_setup()
        edited = self.put(self.dest, "agents/xddp-x.md", "edited")
        (self.src / "agents/xddp-x.md").unlink()
        for _ in range(2):
            out = self.run_setup()
            self.assertIn("kept because the content differs from what was installed (1 files)", out)
            self.assertIn(str(edited), out)
            self.assertNotIn("not installed by a recorded run", out)
            self.assertEqual(edited.read_text(encoding="utf-8"), "edited")

    def test_edit_before_a_later_run_is_still_kept(self):
        """人が直してスキップされたファイルを、次の実行が「置いたもの」と記録しない。"""
        self.run_setup()
        edited = self.put(self.dest, "agents/xddp-x.md", "edited")
        os.utime(edited, (4102444800, 4102444800))
        self.run_setup()
        (self.src / "agents/xddp-x.md").unlink()
        self.run_setup()
        self.assertEqual(edited.read_text(encoding="utf-8"), "edited")

    def test_files_without_a_record_are_only_reported(self):
        for rel in ("skills/xddp-a/old.md", "agents/xddp-old.md", "skills/mine/SKILL.md", "agents/mine.md"):
            self.put(self.dest, rel, "user")
        out = self.run_setup()
        report = out.split("not installed by a recorded run")[1]
        self.assertIn("(2 files; not touched)", report)
        self.assertIn("skills/xddp-a/old.md", report)
        self.assertIn("agents/xddp-old.md", report)
        self.assertNotIn("mine", report)
        for rel in ("skills/xddp-a/old.md", "agents/xddp-old.md", "skills/mine/SKILL.md", "agents/mine.md"):
            self.assertTrue((self.dest / rel).exists(), rel)

    def test_manifest_never_removes_outside_skills_and_agents(self):
        self.run_setup()
        safe = [self.put(self.dest, "settings.json", "s"), self.put(self.dest.parent, "note.txt", "n")]
        lines = []
        for path, rel in zip(safe, ("settings.json", "skills/../../note.txt")):
            sums = subprocess.run(["cksum"], input=path.read_bytes(), capture_output=True).stdout.decode().strip()
            lines.append(f"{sums} {rel}\n")
        with (self.dest / ".xddp-setup-manifest").open("a", encoding="utf-8") as f:
            f.writelines(lines)
        self.run_setup()
        self.assertTrue(all(p.exists() for p in safe))

    def test_old_command_link_without_target_is_removed(self):
        link = self.dest / "commands" / "xddp.01.req.start.md"
        link.parent.mkdir(parents=True)
        link.symlink_to(self.dest / "gone.md")
        mine = self.put(self.dest, "commands/mine.md", "user")
        self.run_setup()
        self.assertFalse(link.is_symlink())
        self.assertTrue(mine.exists())

    def test_empty_source_removes_nothing(self):
        self.run_setup()
        before = self.installed()
        shutil.rmtree(self.src)
        self.src.mkdir()
        self.assertIn("No files found", self.run_setup())
        self.assertEqual(self.installed(), before)


if __name__ == "__main__":
    unittest.main()
