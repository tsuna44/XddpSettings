import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import tm_tests as mod  # noqa: E402

CR = "CR-1"
SP1, SP2, SP3 = (f"CR-1-SP-001-001.0{n}0" for n in (1, 2, 3))
TODAY = "2026-12-31"

TM = f"""# TM

**版数：** 1.0

## 1. SP→実装ファイル 対応表

| SP ID | 仕様名 | リポジトリ | 変更ファイル | テストケース |
|---|---|---|---|---|
| {SP1} | a | svc-b | a.c | - |
| {SP1} | a | svc-a | b.c | TC-009 |
| {SP2} | b | - | - | TC-001 |

## 4. 変更履歴

| 版数 | 日付 | 変更内容 |
|---|---|---|
| 1.0 | 2026-12-01 | 初版 |
"""

CRS = f"""# CRS

**版数：** 1.3

## 3. TM

### 3.1 対応表

| 要求ID（親） | 仕様ID | 設計 | 実装 | テスト |
|---|---|---|---|---|
| U | {SP1} | ✅ | ✅ | |
| U | {SP2} | ✅ | ✅ | ✅ |
| U | {SP3} | ✅ | ✅ | |

## 7. 変更履歴

| 版数 | 日付 | 変更者 | 変更内容 |
|---|---|---|---|
| 1.3 | 2026-12-01 | AI | x |
"""


def tsp(rows, tcs=("TC-001", "TC-002")):
    """rows: {SP: セルの並び}"""
    head = "| SP番号 | SP概要 | " + " | ".join(tcs) + " | 網羅状況 |\n" + "|---" * (len(tcs) + 3) + "|\n"
    body = "".join(f"| {sp} | x | " + " | ".join(cells) + " | ✅ |\n" for sp, cells in rows.items())
    return "# TSP\n\n## 4. 網羅性マトリックス\n\n### 4.1 SP網羅マトリックス（SP × TC）\n\n" + head + body


class SyncTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.cp = Path(self.tmp.name)
        self.tm = self.w(f"03_change-requirements/TM-{CR}.md", TM)
        self.crs = self.w(f"03_change-requirements/CRS-{CR}.md", CRS)

    def w(self, rel, text):
        p = self.cp / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        return p

    def tsps(self):
        self.w(f"09_test-spec/svc-a/TSP-{CR}.md", tsp({SP1: ("○", "○（一部）")}))
        self.w(f"09_test-spec/svc-b/TSP-{CR}.md", tsp({SP1: ("○", ""), SP2: ("", "")}))
        self.w(f"09_test-spec/cross/TSP-{CR}-cross.md", tsp({SP1: ("", "○")}))

    def sync(self, repos="cross,svc-a,svc-b"):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = mod.main(["sync", "--cr-path", str(self.cp), "--cr", CR, "--repos", repos, "--today", TODAY])
        return code, json.loads(buf.getvalue())

    def test_writes_and_is_idempotent(self):
        self.tsps()
        code, out = self.sync()
        self.assertEqual(code, 0, out)
        self.assertEqual((out["tm_changed"], out["crs_changed"], out["uncovered"], out["missing_tsp"]),
                         (True, True, [SP2, SP3], []))
        tm, crs = self.tm.read_text(encoding="utf-8"), self.crs.read_text(encoding="utf-8")
        self.assertIn("| svc-b | a.c | svc-b/TC-001, svc-a/TC-001, svc-a/TC-002, cross/TC-002 |", tm)
        self.assertIn("| svc-a | b.c | svc-a/TC-001, svc-a/TC-002, svc-b/TC-001, cross/TC-002 |", tm)
        self.assertIn(f"| {SP2} | b | - | - | - |", tm)
        self.assertIn(f"| 1.1 | {TODAY} | テストケース列を更新（TSP-{CR}より） |", tm)
        self.assertIn(f"| {SP1} | ✅ | ✅ | ✅ |", crs)
        self.assertIn(f"| {SP2} | ✅ | ✅ | ⬜ |", crs)
        self.assertIn(f"| 1.4 | {TODAY} | AI | TM更新に伴い Section 3.1 のテスト列を更新 |", crs)
        self.assertIn("**版数：** 1.4", crs)
        code, out = self.sync()
        self.assertEqual((code, out["tm_changed"], out["crs_changed"]), (0, False, False))
        self.assertEqual(self.tm.read_text(encoding="utf-8"), tm)
        self.assertEqual(self.crs.read_text(encoding="utf-8"), crs)

    def test_missing_tsp_is_skipped_and_single_repo(self):
        self.w(f"09_test-spec/svc-a/TSP-{CR}.md", tsp({SP1: ("○", "")}))
        code, out = self.sync("svc-a,svc-b")
        self.assertEqual((code, out["missing_tsp"]), (0, ["svc-b"]))
        self.assertIn("| svc-a | b.c | svc-a/TC-001 |", self.tm.read_text(encoding="utf-8"))

    def test_errors_write_nothing(self):
        def check(repos="svc-a"):
            before = [p.read_text(encoding="utf-8") for p in (self.tm, self.crs) if p.exists()]
            code, out = self.sync(repos)
            self.assertEqual((code, out["ok"], len(out["errors"])), (1, False, 1))
            self.assertEqual([p.read_text(encoding="utf-8") for p in (self.tm, self.crs) if p.exists()], before)
        check()                                                             # TSP が1つも無い
        self.tsps()
        self.w(f"09_test-spec/svc-b/TSP-{CR}.md", "# TSP\n")
        check("svc-a,svc-b")                                                # §4.1 が無い
        self.crs.write_text(CRS.replace("| テスト |", "| 試験 |"), encoding="utf-8")
        check()                                                             # CRS に列が無い（TM も書かない）
        self.crs.unlink()
        check()
        self.crs.write_text(CRS, encoding="utf-8")
        self.tm.unlink()
        check()

    def test_usage_error(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as cm:
            self.sync(" , ")
        self.assertEqual(cm.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
