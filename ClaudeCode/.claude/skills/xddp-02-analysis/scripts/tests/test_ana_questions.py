import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ana_questions as mod  # noqa: E402

HEAD = """# 要求分析メモ

## 2. 要求の整理

本文

## 3. 曖昧性・不明点の抽出

> 注記

| # | 該当UR | 曖昧な点 | 想定される解釈A | 想定される解釈B | 確認要否 | 回答 |
|---|--------|----------|----------------|----------------|----------|------|
"""
TAIL = """
---

## 4. 見落とし・抜け漏れの指摘

| # | x |
|---|---|
| 1 | 要確認 |
"""

ROW_Q1 = "| 1 | CR-T-UR-001 | 上限値 | 100 | 200 | 要確認 | 未回答 |\n"
ROW_Q2 = "| 2 | CR-T-UR-002 | 単位 | ms | s | 要確認 |  |\n"
ROW_A = "| 3 | CR-T-UR-001 | 表示 | 左 | 右 | 解釈A採用 | — |\n"
ROW_ANSWERED = "| 4 | CR-T-UR-003 | 色 | 赤 | 青 | 要確認 | 解釈B |\n"
ROW_SAMPLE = "| 1 | {CR番号}-UR-00x | {曖昧な記述} | {解釈A} | {解釈B} | 要確認／解釈A採用 | 未回答／— |\n"


class AnaQuestionsTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "ANA-CR-T.md"

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, text):
        self.path.write_text(text, encoding="utf-8")

    def run_main(self, args, stdin=None):
        out, err = io.StringIO(), io.StringIO()
        patcher = mock.patch.object(sys, "stdin", io.StringIO(stdin)) if stdin is not None else None
        if patcher:
            patcher.start()
        try:
            with redirect_stdout(out), redirect_stderr(err):
                code = mod.main(args)
        finally:
            if patcher:
                patcher.stop()
        return code, out.getvalue(), err.getvalue()

    def list_json(self):
        code, out, _ = self.run_main(["list", "--ana-file", str(self.path)])
        return code, (json.loads(out) if out.strip() else None)

    def test_01_no_questions(self):
        self.write(HEAD + ROW_A + TAIL)
        code, data = self.list_json()
        self.assertEqual(code, 0)
        self.assertEqual(data["questions"], [])

    def test_02_two_unanswered(self):
        self.write(HEAD + ROW_Q1 + ROW_Q2 + ROW_A + TAIL)
        code, data = self.list_json()
        self.assertEqual(code, 1)
        self.assertEqual(data["unanswered_count"], 2)
        self.assertEqual(data["questions"][0],
                         {"no": "1", "ur": "CR-T-UR-001", "point": "上限値", "a": "100", "b": "200",
                          "answer": "未回答", "answered": False})

    def test_03_mixed(self):
        self.write(HEAD + ROW_Q1 + ROW_ANSWERED + TAIL)
        code, data = self.list_json()
        self.assertEqual(code, 1)
        self.assertEqual(data["unanswered_count"], 1)
        self.assertEqual(len(data["questions"]), 2)
        self.assertTrue(data["questions"][1]["answered"])

    def test_04_sample_row_only(self):
        self.write(HEAD + ROW_SAMPLE + TAIL)
        code, data = self.list_json()
        self.assertEqual(code, 0)
        self.assertEqual(data["questions"], [])

    def test_05_no_answer_column(self):
        text = HEAD.replace(" 回答 |\n", "\n").replace("|------|\n", "\n") + \
            "| 1 | CR-T-UR-001 | 上限値 | 100 | 200 | 要確認 |\n" + TAIL
        self.write(text)
        code, out, err = self.run_main(["list", "--ana-file", str(self.path)])
        self.assertEqual(code, 2)
        self.assertIn("回答", err)

    def test_06_no_section3(self):
        self.write("# 要求分析メモ\n\n## 2. 要求の整理\n\n本文\n")
        code, _, err = self.run_main(["list", "--ana-file", str(self.path)])
        self.assertEqual(code, 2)
        self.assertTrue(err)

    def test_07_answer_text(self):
        self.write(HEAD + ROW_Q1 + ROW_Q2 + TAIL)
        before = self.path.read_text(encoding="utf-8")
        code, out, _ = self.run_main(["answer", "--ana-file", str(self.path), "--no", "1", "--text", "解釈A"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out), {"ok": True, "no": "1", "answer": "解釈A"})
        after = self.path.read_text(encoding="utf-8")
        self.assertEqual(after, before.replace("| 要確認 | 未回答 |", "| 要確認 | 解釈A |", 1))
        code, data = self.list_json()
        self.assertTrue(data["questions"][0]["answered"])
        self.assertFalse(data["questions"][1]["answered"])

    def _assert_pipe_newline_result(self):
        line = [ln for ln in self.path.read_text(encoding="utf-8").splitlines() if ln.startswith("| 1 ")][0]
        self.assertTrue(line.endswith("| 要確認 | A案 \\| B案 の 両方 |"), line)
        self.assertEqual(len(mod._cells(line)), 7)

    def test_08_pipe_and_newline_text(self):
        self.write(HEAD + ROW_Q1 + TAIL)
        code, _, _ = self.run_main(["answer", "--ana-file", str(self.path), "--no", "1",
                                    "--text", "A案 | B案\nの\r\n両方"])
        self.assertEqual(code, 0)
        self._assert_pipe_newline_result()

    def test_08b_pipe_and_newline_stdin(self):
        self.write(HEAD + ROW_Q1 + TAIL)
        code, _, _ = self.run_main(["answer", "--ana-file", str(self.path), "--no", "1", "--text-stdin"],
                                   stdin="A案 | B案\nの\r\n両方\n")
        self.assertEqual(code, 0)
        self._assert_pipe_newline_result()

    def test_09_unknown_no(self):
        self.write(HEAD + ROW_Q1 + TAIL)
        before = self.path.read_text(encoding="utf-8")
        code, out, _ = self.run_main(["answer", "--ana-file", str(self.path), "--no", "99", "--text", "x"])
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertEqual(self.path.read_text(encoding="utf-8"), before)

    def test_10_shell_chars_stdin(self):
        self.write(HEAD + ROW_Q1 + TAIL)
        text = 'echo "$HOME" と `date` を使う'
        code, _, _ = self.run_main(["answer", "--ana-file", str(self.path), "--no", "1", "--text-stdin"],
                                   stdin=text + "\n")
        self.assertEqual(code, 0)
        code, data = self.list_json()
        self.assertEqual(data["questions"][0]["answer"], text)

    def test_11_text_option_exclusive(self):
        self.write(HEAD + ROW_Q1 + TAIL)
        code, _, _ = self.run_main(["answer", "--ana-file", str(self.path), "--no", "1",
                                    "--text", "x", "--text-stdin"], stdin="y")
        self.assertEqual(code, 2)
        code, _, _ = self.run_main(["answer", "--ana-file", str(self.path), "--no", "1"])
        self.assertEqual(code, 2)

    def test_empty_answer(self):
        self.write(HEAD + ROW_Q1 + TAIL)
        code, _, _ = self.run_main(["answer", "--ana-file", str(self.path), "--no", "1", "--text", "  \n "])
        self.assertEqual(code, 2)

    def test_missing_file(self):
        code, out, err = self.run_main(["list", "--ana-file", str(self.path)])
        self.assertEqual(code, 2)
        self.assertEqual(out, "")


if __name__ == "__main__":
    unittest.main()
