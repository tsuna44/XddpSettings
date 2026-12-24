import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import arch_sp_funcmap as mod  # noqa: E402

CRS = """## 2. 要求と仕様（USDM）

### ＜機能要求＞

#### CR-T-UR-001 要求

- **理由：** r

**＜仕様＞**

- **CR-T-SP-001-001.010**: a
  - **After：** x
- **CR-T-SP-001-001.020**: b
  - **After：** y
- **CR-T-SP-001-001.030**: c
  - **After：** z
"""

FUNCMAP = """# funcmap

| 機能ID／仕様項目 | ファイルパス |
|---|---|
| CR-T-SP-001-001.010 | a.c |
| CR-T-SP-009-009.010 | x.c |
| CR-T-SP-001-001.030 | c.c |
| CR-T-SP-008-008.010 | y.c |
"""


class ArchSpFuncmapTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def _write(self, name, text):
        p = self.dir / name
        p.write_text(text, encoding="utf-8")
        return str(p)

    def _run(self, crs=CRS, funcmap=FUNCMAP):
        out = io.StringIO()
        with redirect_stdout(out):
            code = mod.main(["--crs", self._write("crs.md", crs), "--funcmap", self._write("fm.md", funcmap)])
        self.assertEqual(code, 0)
        return json.loads(out.getvalue())

    def test_missing_and_extra_in_order(self):
        r = self._run()
        self.assertEqual(r["crs_count"], 3)
        self.assertTrue(r["funcmap_table"])
        self.assertEqual(r["funcmap_count"], 4)
        self.assertEqual(r["missing"], ["CR-T-SP-001-001.020"])
        self.assertEqual(r["extra"], ["CR-T-SP-009-009.010", "CR-T-SP-008-008.010"])

    def test_match_gives_empty_lists(self):
        fm = ("| 機能ID | ファイルパス |\n|---|---|\n| CR-T-SP-001-001.010 | a |\n"
              "| CR-T-SP-001-001.020 | b |\n| CR-T-SP-001-001.030 | c |\n")
        r = self._run(funcmap=fm)
        self.assertEqual((r["missing"], r["extra"]), ([], []))

    def test_no_funcmap_table(self):
        r = self._run(funcmap="# funcmap\n\n表なし\n")
        self.assertFalse(r["funcmap_table"])
        self.assertEqual(r["missing"], ["CR-T-SP-001-001.010", "CR-T-SP-001-001.020", "CR-T-SP-001-001.030"])
        self.assertEqual(r["extra"], [])

    def test_crs_without_sp(self):
        r = self._run(crs="## 2. 要求と仕様（USDM）\n\nSP なし\n")
        self.assertEqual(r["crs_count"], 0)
        self.assertEqual(r["missing"], [])

    def test_missing_file_exit_2(self):
        err = io.StringIO()
        with redirect_stderr(err):
            code = mod.main(["--crs", str(self.dir / "nope.md"), "--funcmap", self._write("fm.md", FUNCMAP)])
        self.assertEqual(code, 2)
        self.assertIn("error:", err.getvalue())

    def test_help_exit_0(self):
        out = io.StringIO()
        with redirect_stdout(out), self.assertRaises(SystemExit) as cm:
            mod.main(["--help"])
        self.assertEqual(cm.exception.code, 0)
        self.assertIn("--funcmap", out.getvalue())


if __name__ == "__main__":
    unittest.main()
