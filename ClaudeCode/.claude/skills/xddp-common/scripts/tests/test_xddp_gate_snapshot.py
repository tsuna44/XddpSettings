import io
import json
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import xddp_gate_snapshot as mod  # noqa: E402


class GateSnapshotTestCase(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.root = Path(self.tmpdir.name) / "CR-2026-999"
        self.root.mkdir()
        (self.root / "a.md").write_text("hello", encoding="utf-8")
        sub = self.root / "03_change-requirements"
        sub.mkdir()
        (sub / "CRS-CR-2026-999.md").write_text("crs content", encoding="utf-8")
        self.snap_path = self.root / ".gate-snapshot.json"

    def tearDown(self):
        self.tmpdir.cleanup()

    def _run(self, argv):
        parser = mod.build_parser()
        args = parser.parse_args(argv)
        buf = io.StringIO()
        with redirect_stdout(buf):
            args.func(args)
        return json.loads(buf.getvalue())

    def test_snapshot_excludes_itself(self):
        result = self._run(["snapshot", "--root", str(self.root), "--out", str(self.snap_path)])
        self.assertTrue(result["ok"])
        self.assertEqual(result["file_count"], 2)
        data = json.loads(self.snap_path.read_text(encoding="utf-8"))
        self.assertNotIn(".gate-snapshot.json", data["files"])

    def test_diff_unchanged_is_false(self):
        self._run(["snapshot", "--root", str(self.root), "--out", str(self.snap_path)])
        result = self._run(["diff", "--snapshot", str(self.snap_path)])
        self.assertFalse(result["changed"])
        self.assertEqual(result["changed_files"], [])

    def test_diff_detects_content_change(self):
        self._run(["snapshot", "--root", str(self.root), "--out", str(self.snap_path)])
        time.sleep(0.01)
        (self.root / "a.md").write_text("hello world", encoding="utf-8")
        result = self._run(["diff", "--snapshot", str(self.snap_path)])
        self.assertTrue(result["changed"])
        self.assertIn("a.md", result["changed_files"])

    def test_diff_ignores_touch_without_content_change(self):
        self._run(["snapshot", "--root", str(self.root), "--out", str(self.snap_path)])
        time.sleep(0.01)
        (self.root / "a.md").touch()
        result = self._run(["diff", "--snapshot", str(self.snap_path)])
        self.assertFalse(result["changed"])

    def test_diff_detects_new_file(self):
        self._run(["snapshot", "--root", str(self.root), "--out", str(self.snap_path)])
        (self.root / "new.md").write_text("new", encoding="utf-8")
        result = self._run(["diff", "--snapshot", str(self.snap_path)])
        self.assertTrue(result["changed"])
        self.assertIn("new.md", result["changed_files"])

    def test_diff_detects_deleted_file(self):
        self._run(["snapshot", "--root", str(self.root), "--out", str(self.snap_path)])
        (self.root / "a.md").unlink()
        result = self._run(["diff", "--snapshot", str(self.snap_path)])
        self.assertTrue(result["changed"])
        self.assertIn("a.md", result["changed_files"])

    def test_control_files_excluded_from_snapshot_and_diff(self):
        (self.root / ".review-brief.md").write_text("brief", encoding="utf-8")
        (self.root / ".phase-baseline-4a.json").write_text("{}", encoding="utf-8")
        (self.root / "review-request.md").write_text("案内", encoding="utf-8")
        result = self._run(["snapshot", "--root", str(self.root), "--out", str(self.snap_path)])
        data = json.loads(self.snap_path.read_text(encoding="utf-8"))
        self.assertNotIn(".review-brief.md", data["files"])
        self.assertNotIn(".phase-baseline-4a.json", data["files"])
        self.assertEqual(result["file_count"], 2)

        # 制御ファイルの内容が変化しても CHANGED にならないこと
        (self.root / ".review-brief.md").write_text("brief updated", encoding="utf-8")
        (self.root / ".phase-baseline-4a.json").write_text('{"changed": true}', encoding="utf-8")
        (self.root / "review-request.md").unlink()
        diff_result = self._run(["diff", "--snapshot", str(self.snap_path)])
        self.assertFalse(diff_result["changed"])

    def _snapshot(self, *argv):
        return self._run(["snapshot", "--root", str(self.root), "--out", str(self.snap_path), *argv])

    def _diff(self, *argv):
        return self._run(["diff", "--snapshot", str(self.snap_path), *argv])

    def test_diff_with_step_and_label(self):
        same = ["--step", "3", "--label", "Step B2"]
        self._snapshot(*same)
        self.assertFalse(self._diff(*same)["changed"])
        for argv in (["--step", "2", "--label", "Step B2"], ["--step", "3", "--label", "Step A3"]):
            with self.subTest(argv=argv):
                r = self._diff(*argv)
                self.assertEqual((r["changed"], r["reason"]), (True, "no-matching-snapshot"))
        self._snapshot()  # step・label の無いスナップショット
        self.assertEqual(self._diff(*same)["reason"], "no-matching-snapshot")
        self.snap_path.write_text("{", encoding="utf-8")
        self.assertEqual(self._diff(*same)["reason"], "no-matching-snapshot")
        self.snap_path.unlink()
        self.assertEqual(self._diff(*same)["reason"], "no-matching-snapshot")

    def test_diff_only_compares_the_folder(self):
        self._snapshot()
        (self.root / "a.md").write_text("changed", encoding="utf-8")
        folder = self.root / "03_change-requirements"
        for only in ("03_change-requirements", str(folder) + "/"):
            self.assertFalse(self._diff("--only", only)["changed"])
        (folder / "CRS-CR-2026-999.md").write_text("changed", encoding="utf-8")
        for only in ("03_change-requirements", str(folder)):
            self.assertEqual(self._diff("--only", only)["changed_files"],
                             ["03_change-requirements/CRS-CR-2026-999.md"])

    def test_os_files_and_resume_record_are_ignored(self):
        self._snapshot()
        data = json.loads(self.snap_path.read_text(encoding="utf-8"))
        data["files"]["old/.DS_Store"] = {"mtime": 0, "sha256": "x"}  # 除外する前に取ったスナップショット
        self.snap_path.write_text(json.dumps(data), encoding="utf-8")
        for name in (".DS_Store", ".step-resume-3.json", "03_change-requirements/.DS_Store",
                     "03_change-requirements/~$CRS.xlsx"):
            (self.root / name).write_text("x", encoding="utf-8")
        self.assertEqual(self._diff()["changed_files"], [])

    def test_missing_snapshot_errors(self):
        parser = mod.build_parser()
        args = parser.parse_args(["diff", "--snapshot", str(self.root / "nope.json")])
        with self.assertRaises(SystemExit):
            args.func(args)


if __name__ == "__main__":
    unittest.main()
