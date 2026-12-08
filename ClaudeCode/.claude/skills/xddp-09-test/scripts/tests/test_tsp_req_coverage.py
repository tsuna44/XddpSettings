import io
import json
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import tsp_req_coverage as mod  # noqa: E402

CR = "CR-1"

REQ_TEMPLATE_42 = """# 要求書

## 4. テスト要求

### 4.1 単体テスト

> ガイド

### 4.2 結合テスト

> テストしたい内容を自由に記述する。
> 参考の観点：テスト対象

{テストしたい内容を記述する}

<!-- メモ
複数行 -->

---

## 5. 既知の影響部位（任意）
"""

REQ_TWO = """# 要求書

### 4.2 結合テスト

> ガイド

#### 対策の確認（再現テスト環境）

- 修正後の確認
- 修正前の再現

##### 入れ子（数えない）

#### 全体の確認

本文

## 5. 次
"""

REQ_BODY_ONLY = """### 4.2 結合テスト

画面で値が変わることを確かめる。

## 5. 次
"""


def tsp(rows, none=False):
    body = "なし" if none else (
        "| TC番号 | テスト項目 | 対応するテスト要求 | 確認環境 | 前提条件 | 操作・入力 | 期待結果 | 自動化 | 実施者 |\n"
        "|---|---|---|---|---|---|---|---|---|\n"
        + "".join(f"| {tc} | x | {ref} | §1 と同じ | p | s | e | ✕ | 人 |\n" for tc, ref in rows)
    )
    return f"""# TSP

## 3. テストケース一覧

### 3.4 回帰テスト

| TC番号 | テスト項目 | 対応確認項目 |
|---|---|---|
| TC-901 | r | CHD-x.md #1 |

### 3.5 要求書のテスト要求

> ガイド

{body}

---

## 4. 網羅性マトリックス
"""


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "01_requirements").mkdir()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def write_req(self, text):
        (self.tmp / "01_requirements" / f"REQ-{CR}.md").write_text(text, encoding="utf-8")

    def write_tsp(self, repo, text):
        d = self.tmp / "09_test-spec" / repo
        d.mkdir(parents=True, exist_ok=True)
        name = f"TSP-{CR}-cross.md" if repo == "cross" else f"TSP-{CR}.md"
        (d / name).write_text(text, encoding="utf-8")

    def run_check(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = mod.main(["check", "--cr-path", str(self.tmp), "--cr", CR])
        return code, json.loads(buf.getvalue())


class TestRequirements(Base):
    def test_shallowest_headings(self):
        self.write_req(REQ_TWO)
        self.write_tsp("app", tsp([]))
        _, res = self.run_check()
        self.assertEqual(res["REQUIREMENTS"],
                         ["REQ 4.2 対策の確認（再現テスト環境）", "REQ 4.2 全体の確認"])

    def test_template_only_is_empty(self):
        self.write_req(REQ_TEMPLATE_42)
        self.write_tsp("app", tsp([], none=True))
        code, res = self.run_check()
        self.assertEqual(res["REQUIREMENTS"], [])
        self.assertEqual(code, 0)
        self.assertEqual(res["WARNINGS"], [])

    def test_body_without_heading(self):
        self.write_req(REQ_BODY_ONLY)
        self.write_tsp("app", tsp([("TC-501", "REQ 4.2")]))
        code, res = self.run_check()
        self.assertEqual(res["REQUIREMENTS"], ["REQ 4.2"])
        self.assertEqual(code, 0)


class TestCoverage(Base):
    def test_both_covered(self):
        self.write_req(REQ_TWO)
        self.write_tsp("app", tsp([("TC-501", "REQ 4.2 対策の確認（再現テスト環境）"),
                                   ("TC-502", "`REQ 4.2  全体の確認`")]))
        code, res = self.run_check()
        self.assertEqual((code, res["MISSING"], res["UNKNOWN_REFS"]), (0, [], []))

    def test_one_missing(self):
        self.write_req(REQ_TWO)
        self.write_tsp("app", tsp([("TC-501", "REQ 4.2 対策の確認（再現テスト環境）")]))
        code, res = self.run_check()
        self.assertEqual(code, 1)
        self.assertEqual(res["MISSING"], ["REQ 4.2 全体の確認"])

    def test_unknown_ref(self):
        self.write_req(REQ_TWO)
        self.write_tsp("app", tsp([("TC-501", "REQ 4.2 対策の確認（再現テスト環境）<br>REQ 4.2 全体の確認"),
                                   ("TC-503", "REQ 4.2 存在しない")]))
        code, res = self.run_check()
        self.assertEqual(code, 1)
        self.assertEqual(res["MISSING"], [])
        self.assertEqual(len(res["UNKNOWN_REFS"]), 1)
        self.assertEqual(res["UNKNOWN_REFS"][0]["tc"], "TC-503")
        self.assertEqual(res["UNKNOWN_REFS"][0]["ref"], "REQ 4.2 存在しない")

    def test_cross_only_coverage(self):
        self.write_req(REQ_TWO)
        self.write_tsp("app", tsp([], none=True))
        self.write_tsp("lib", tsp([], none=True))
        self.write_tsp("cross", tsp([("TC-501", "REQ 4.2 対策の確認（再現テスト環境）"),
                                     ("TC-502", "REQ 4.2 全体の確認")]))
        code, res = self.run_check()
        self.assertEqual(code, 0)
        self.assertEqual(len(res["TSP_FILES"]), 3)
        self.assertTrue(res["TSP_FILES"][-1].endswith(f"cross/TSP-{CR}-cross.md"))

    def test_missing_everywhere_with_cross(self):
        self.write_req(REQ_TWO)
        self.write_tsp("app", tsp([], none=True))
        self.write_tsp("cross", tsp([("TC-501", "REQ 4.2 全体の確認")]))
        code, res = self.run_check()
        self.assertEqual(code, 1)
        self.assertEqual(res["MISSING"], ["REQ 4.2 対策の確認（再現テスト環境）"])


class TestWarnings(Base):
    def test_no_req_no_tsp(self):
        code, res = self.run_check()
        self.assertEqual(code, 0)
        self.assertEqual(len(res["WARNINGS"]), 2)

    def test_no_section_in_req(self):
        self.write_req("# 要求書\n\n## 1. 目的\n")
        self.write_tsp("app", tsp([], none=True))
        code, res = self.run_check()
        self.assertEqual(code, 0)
        self.assertTrue(any("4.2 結合テスト" in w for w in res["WARNINGS"]))

    def test_tsp_without_35(self):
        self.write_req(REQ_TWO)
        self.write_tsp("app", "# TSP\n\n## 3. テストケース一覧\n")
        code, res = self.run_check()
        self.assertEqual(code, 1)
        self.assertEqual(len(res["MISSING"]), 2)
        self.assertTrue(any("3.5" in w for w in res["WARNINGS"]))

    def test_35_without_column(self):
        self.write_req(REQ_TWO)
        self.write_tsp("app", "### 3.5 要求書のテスト要求\n\n| TC番号 | テスト項目 |\n|---|---|\n| TC-501 | x |\n")
        _, res = self.run_check()
        self.assertTrue(any("対応するテスト要求" in w for w in res["WARNINGS"]))

    def test_35_without_table_or_none(self):
        self.write_req(REQ_TWO)
        self.write_tsp("app", "### 3.5 要求書のテスト要求\n\n> ガイドだけ\n")
        _, res = self.run_check()
        self.assertTrue(any("表も「なし」も" in w for w in res["WARNINGS"]))


if __name__ == "__main__":
    unittest.main()
