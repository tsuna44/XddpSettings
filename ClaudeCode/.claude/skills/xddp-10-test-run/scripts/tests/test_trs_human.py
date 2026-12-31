import contextlib
import io
import json
import os
import re
import shutil
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import trs_human as mod  # noqa: E402

CR = "CR-1"
SKILL_DIR = Path(__file__).resolve().parent.parent.parent
TRS_TEMPLATE = (SKILL_DIR / "templates" / "10_test-results-template.md").read_text(encoding="utf-8")


def make_trs(rows, ng_section="なし"):
    """rows: [(tc, item, who, result, obs)]。テンプレートの §1 の件数・§2 の行・§3 を置き換える。"""
    text = TRS_TEMPLATE
    for name in ("総テスト数", "OK", "NG", "未実施", "人の確認待ち"):
        text = text.replace(f"| {name} | {{件}} |", f"| {name} | 0件 |")
    body = "".join(f"| {tc} | {item} | {who} | {res} | {obs} |\n" for tc, item, who, res, obs in rows)
    text = re.sub(r"(\|--------\|-----------\|-------\|------\|----------------\|\n)(?:\|.*\|\n)+",
                  lambda m: m.group(1) + body, text, count=1)
    text = re.sub(r"## 3\. NG詳細\n.*?\n---\n", f"## 3. NG詳細\n\n{ng_section}\n\n---\n", text, count=1, flags=re.S)
    return text


TSP = """# TSP

## 3. テストケース一覧

### 3.1 正常系

| TC番号 | テスト項目 | 対応確認項目 | 前提条件 | 操作・入力 | 期待結果 | 自動化 | 実施者 |
|---|---|---|---|---|---|---|---|
| TC-001 | 正常 | CHD-a.md #1 | 起動済み | 値 1 を入れる | 1 が出る | ✕ | 人 |

### 3.5 要求書のテスト要求

| TC番号 | テスト項目 | 対応するテスト要求 | 確認環境 | 前提条件 | 操作・入力 | 期待結果 | 自動化 | 実施者 |
|---|---|---|---|---|---|---|---|---|
| TC-501 | 再現 | REQ 4.2 対策の確認 | 実機 | 修正前の版 | 手順X | 現象が出る | ✕ | 人 |

## 4. 網羅性マトリックス
"""

HUMAN_NG = """### NG-001（TC-001）

| 項目 | 内容 |
|------|------|
| TC番号 | TC-001 |
| 確認者 | 人 |
| 原因分析 | {推定される原因} |
| NG の種別 | 実装の誤り（修正済み）／実装の誤り（未修正）／設計の誤り／要求の誤り／期待結果の誤り／原因未特定 |

### NG-002（TC-002）

| 項目 | 内容 |
|------|------|
| TC番号 | TC-002 |
| 確認者 | AI |
| NG の種別 | 実装の誤り（修正済み） |

### NG-003（TC-501）

| 項目 | 内容 |
|------|------|
| TC番号 | TC-501 |
| 確認者 | 人 |
| NG の種別 | 原因未特定 |
"""


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def trs(self, repo, run, text):
        d = self.tmp / "10_test-results" / repo
        d.mkdir(parents=True, exist_ok=True)
        p = d / f"TRS-{CR}-{run}.md"
        p.write_text(text, encoding="utf-8")
        return p

    def tsp(self, repo, text=TSP):
        d = self.tmp / "09_test-spec" / repo
        d.mkdir(parents=True, exist_ok=True)
        p = d / (f"TSP-{CR}-cross.md" if repo == "cross" else f"TSP-{CR}.md")
        p.write_text(text, encoding="utf-8")
        return p

    def run_main(self, *args):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = mod.main(list(args))
        return code, json.loads(buf.getvalue())

    def pending(self, *extra):
        return self.run_main("pending", "--cr-path", str(self.tmp), "--cr", CR, *extra)

    def record(self, entries):
        f = self.tmp / "in.json"
        f.write_text(json.dumps(entries, ensure_ascii=False), encoding="utf-8")
        return self.run_main("record", "--cr-path", str(self.tmp), "--cr", CR, "--input", str(f))


class TestPending(Base):
    def test_no_trs(self):
        code, res = self.pending()
        self.assertEqual(code, 1)
        self.assertIsNone(res["RUN_NO"])

    def test_items_from_latest_run(self):
        self.tsp("app")
        self.trs("app", "01", make_trs([("TC-001", "正常", "人", "OK", "1 が出た"),
                                        ("TC-501", "再現", "人", "NG", "出ない")]))
        trs2 = self.trs("app", "02", make_trs([("TC-001", "正常", "人", "人の確認待ち", ""),
                                               ("TC-501", "再現", "人", "人の確認待ち", ""),
                                               ("TC-002", "自動", "AI", "未実施", "環境なし")]))
        os.utime(trs2, (time.time() + 10, time.time() + 10))
        code, res = self.pending()
        self.assertEqual(code, 0)
        self.assertEqual(res["RUN_NO"], "02")
        self.assertEqual([i["tc"] for i in res["ITEMS"]], ["TC-001", "TC-501"])
        i501 = res["ITEMS"][1]
        self.assertEqual((i501["env"], i501["precondition"], i501["steps"], i501["expected"]),
                         ("実機", "修正前の版", "手順X", "現象が出る"))
        self.assertEqual(res["ITEMS"][0]["env"], "")
        self.assertEqual(res["ITEMS"][0]["prev"], {"run_no": "01", "result": "OK", "observed": "1 が出た"})
        self.assertEqual(res["TSP_NEWER"], [])

    def test_include_not_run(self):
        self.tsp("app")
        self.trs("app", "01", make_trs([("TC-001", "正常", "AI", "未実施", "環境なし")]))
        _, res = self.pending()
        self.assertEqual(res["ITEMS"], [])
        _, res = self.pending("--include-not-run")
        self.assertEqual([i["result"] for i in res["ITEMS"]], ["未実施"])

    def test_unanalyzed_ngs_and_tsp_newer(self):
        trs = self.trs("cross", "01", make_trs([("TC-001", "正常", "人", "NG", "x")], ng_section=HUMAN_NG))
        tsp = self.tsp("cross")
        os.utime(trs, (time.time() - 100, time.time() - 100))
        _, res = self.pending()
        self.assertEqual([(n["ng"], n["tc"], n["repo"]) for n in res["UNANALYZED_NGS"]],
                         [("NG-001", "TC-001", "cross")])
        self.assertEqual(res["TSP_NEWER"], [str(tsp)])

    def code_warnings(self, repo, value, rows=(("TC-001", "正常", "AI", "OK", ""),), repo_path=True):
        text = make_trs(rows)
        line = next(ln for ln in text.split("\n") if ln.startswith("| 自動テストのコード |"))
        if value is None:
            text = text.replace(line + "\n", "")
        elif value != "TEMPLATE":
            text = text.replace(line, f"| 自動テストのコード | {value} |")
        self.trs(repo, "01", text)
        self.tsp(repo)
        extra = ["--repo-path", f"svc-a={self.tmp / 'svc-a'}"] if repo_path else []
        code, res = self.pending(*extra)
        self.assertEqual(code, 0)
        return res["WARNINGS"]

    def put(self, rel):
        p = self.tmp / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("x", encoding="utf-8")
        return p

    def test_test_code_place_ok(self):
        self.put("svc-a/tests/t1.py")
        self.put("svc-a/tests/t 2.py")
        self.put("10_test-results/cross/tests/t.py")
        for v in ("tests/t1.py", "`tests/t1.py`, tests/t 2.py", "なし（すべて人が実施）", "なし"):
            self.assertEqual(self.code_warnings("svc-a", v), [], v)
        shutil.rmtree(self.tmp / "10_test-results" / "svc-a")
        self.assertEqual(self.code_warnings("cross", "10_test-results/cross/tests/t.py"), [])

    def test_test_code_place_wrong(self):
        outside = self.put("scratch/t.py")
        self.put("10_test-results/cross/t.py")
        self.put("svc-a/tests/t1.py")
        for v in (str(outside), "../scratch/t.py", "tests/none.py", "", None, "TEMPLATE"):
            self.assertEqual(len(self.code_warnings("svc-a", v)), 1, v)
        self.assertEqual(len(self.code_warnings("svc-a", "tests/t1.py, tests/none.py, ../scratch/t.py")), 2)
        shutil.rmtree(self.tmp / "10_test-results" / "svc-a")
        self.assertEqual(len(self.code_warnings("cross", "10_test-results/cross/t.py")), 1)

    def test_test_code_note_after_path(self):
        self.put("svc-a/tests/t1.py")
        self.put("svc-a/tests/t2.py")
        self.put("svc-a/tests/t (1).py")
        self.put("scratch/t.py")
        for v in ("tests/t1.py（AI 追加。TC-001〜005 の 26 メソッド）", "`tests/t1.py`（AI が追加。新規）",
                  "tests/t1.py (TC-001, TC-002)", "tests/t2.py, tests/t1.py（TC-001, TC-002）",
                  "tests/t1.py（TC-001, TC-002）, tests/t2.py"):
            w = self.code_warnings("svc-a", v)
            self.assertEqual(len(w), 1, v)
            self.assertIn("パスだけ（tests/t1.py）に直してください", w[0])
        # 括弧を含む名前のファイルは説明とみなさない
        self.assertEqual(self.code_warnings("svc-a", "tests/t (1).py, tests/t1.py"), [])
        w = self.code_warnings("svc-a", "tests/t (1).py（AI 追加）")
        self.assertEqual(len(w), 1)
        self.assertIn("パスだけ（tests/t (1).py）", w[0])
        # 説明が付いていても、ファイルが無い・場所の外はこれまでの警告のまま
        w = self.code_warnings("svc-a", "tests/none.py（AI 追加）, ../scratch/t.py（AI 追加）")
        self.assertEqual(len(w), 2)
        self.assertIn("ファイルがありません", w[0])
        self.assertIn("外にあります", w[1])

    def test_test_code_not_checked(self):
        human = (("TC-001", "正常", "人", "人の確認待ち", ""),)
        self.assertEqual(self.code_warnings("svc-a", None, human), [])
        self.assertEqual(self.code_warnings("svc-a", "../x.py", repo_path=False), [])
        shutil.rmtree(self.tmp / "10_test-results" / "svc-a")
        self.assertEqual(self.code_warnings("svc-z", "../x.py"), [])

    def test_repo_path_usage_error(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as cm:
            self.pending("--repo-path", "svc-a")
        self.assertEqual(cm.exception.code, 2)

    def test_missing_tsp_warns(self):
        self.trs("app", "01", make_trs([("TC-001", "正常", "人", "人の確認待ち", "")]))
        code, res = self.pending()
        self.assertEqual(code, 0)
        self.assertEqual(len(res["ITEMS"]), 1)
        self.assertTrue(res["WARNINGS"])


class TestRecord(Base):
    def setUp(self):
        super().setUp()
        self.tsp("app")
        self.path = self.trs("app", "02", make_trs([("TC-001", "正常", "人", "人の確認待ち", ""),
                                                    ("TC-501", "再現", "人", "人の確認待ち", ""),
                                                    ("TC-002", "自動", "AI", "OK", "")]))

    def text(self):
        return self.path.read_text(encoding="utf-8")

    def test_record_ok_and_ng(self):
        code, res = self.record([
            {"trs_file": str(self.path), "tc": "TC-001", "result": "OK", "observed": "1 が出た", "carried_from": "01"},
            {"trs_file": str(self.path), "tc": "TC-501", "result": "NG", "observed": "現象が\n出ない | 別"},
        ])
        self.assertEqual(code, 0, res)
        self.assertEqual(res["ng_added"], [{"trs_file": str(self.path), "tc": "TC-501", "ng": "NG-001"}])
        t = self.text()
        self.assertIn("| TC-001 | 正常 | 人（01回目から引き継ぎ） | OK | 1 が出た |", t)
        self.assertIn("| TC-501 | 再現 | 人 | NG | 現象が<br>出ない \\| 別 |", t)
        self.assertIn("| OK | 2件 |", t)
        self.assertIn("| NG | 1件 |", t)
        self.assertIn("| 人の確認待ち | 0件 |", t)
        self.assertIn("### NG-001（TC-501）", t)
        self.assertNotIn("\nなし\n", t.split("## 3. NG詳細")[1].split("## 4.")[0])
        self.assertIn("| 対応確認項目 | REQ 4.2 対策の確認 |", t)
        self.assertIn("| 再現手順 | 修正前の版 → 手順X |", t)
        self.assertIn("| 確認者 | 人 |", t)
        # 分析前の NG として pending に出る
        _, pend = self.pending()
        self.assertEqual([n["ng"] for n in pend["UNANALYZED_NGS"]], ["NG-001"])
        self.assertEqual(pend["ITEMS"], [])

    def test_errors_write_nothing(self):
        before = self.text()
        code, res = self.record([
            {"trs_file": str(self.path), "tc": "TC-001", "result": "OK", "observed": ""},
            {"trs_file": str(self.path), "tc": "TC-002", "result": "OK", "observed": ""},
            {"trs_file": str(self.path), "tc": "TC-501", "result": "NG", "observed": " "},
            {"trs_file": str(self.path), "tc": "TC-999", "result": "OK"},
            {"trs_file": str(self.path), "tc": "TC-001", "result": "保留"},
            {"trs_file": "nope.md", "tc": "TC-001", "result": "OK"},
        ])
        self.assertEqual(code, 1)
        self.assertFalse(res["ok"])
        self.assertEqual(len(res["errors"]), 5)
        self.assertEqual(self.text(), before)

    def test_relative_path_from_cr_path(self):
        rel = str(self.path.relative_to(self.tmp))
        code, res = self.record([{"trs_file": rel, "tc": "TC-001", "result": "OK", "observed": ""}])
        self.assertEqual(code, 0, res)

    def test_ng_numbering_continues(self):
        self.path.write_text(make_trs([("TC-001", "正常", "人", "人の確認待ち", "")], ng_section=HUMAN_NG),
                             encoding="utf-8")
        _, res = self.record([{"trs_file": str(self.path), "tc": "TC-001", "result": "NG", "observed": "x"}])
        self.assertEqual(res["ng_added"][0]["ng"], "NG-004")
        t = self.text()
        self.assertLess(t.index("### NG-004"), t.index("## 4. テスト実施の所見"))


if __name__ == "__main__":
    unittest.main()
