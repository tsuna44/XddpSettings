import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import feedback_approval  # noqa: E402
import feedback_guard as mod  # noqa: E402

CR = "CR-1"


class GuardTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        p = mock.patch.object(tempfile, "gettempdir", return_value=str(self.root / "tmp"))
        p.start()
        self.addCleanup(p.stop)
        self.cr_path = self.root / "w s" / CR   # 空白のあるパス
        self.crs = self.cr_path / "03_change-requirements" / f"CRS-{CR}.md"
        self.crs.parent.mkdir(parents=True)

    def hook(self, event, sid="s1", **kw):
        text = json.dumps({"hook_event_name": event, "session_id": sid, "cwd": str(self.root), **kw}, ensure_ascii=False)
        out = io.StringIO()
        with mock.patch.object(sys, "stdin", io.StringIO(text)), contextlib.redirect_stdout(out):
            self.assertEqual(mod.main(), 0)
        return json.loads(out.getvalue()) if out.getvalue() else None

    def has_state(self, sid="s1"):
        return mod.state_path(sid).is_file()

    def approve(self, repo="app", lines=("## app: 確認項目", "- CHD: 直した #1"), failed=False):
        """approve が書くファイルと stdout と同じ形を作り、フックに渡す。"""
        work = self.cr_path / "06_design" / repo / "work" / "feedback-code"
        work.mkdir(parents=True, exist_ok=True)
        (work / "final.md").write_text("\n".join(lines), encoding="utf-8")
        (work / "guard.json").write_text(json.dumps({"kind": "report", "cr": CR, "crs": str(self.crs), "lines": list(lines)}),
                                         encoding="utf-8")
        text = f"{feedback_approval.REPORT_LABEL}{work / 'final.md'}\n\n> x\n"
        if failed:
            self.hook("PostToolUseFailure", tool_name="Bash", error=f"Exit code 2\n{text}エラー: x")
        else:
            self.hook("PostToolUse", tool_name="Bash", tool_response={"stdout": text, "stderr": ""})
        return "\n".join(f"> {x}" for x in lines)

    def items(self, data):
        src = self.crs.parent / "items.json"
        src.write_text(json.dumps(data), encoding="utf-8")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(feedback_approval.main(["items", "--cr", CR, "--cr-path", str(self.cr_path), "--file", str(src)]), 0)
        self.hook("PostToolUse", tool_name="Bash", tool_response={"stdout": out.getvalue()})
        return out.getvalue()

    ITEMS = [{"kind": "追加SP", "content": "a", "basis": "b", "unstated": True}]

    def asks(self, **kw):
        kw = kw or {"tool_name": "Edit", "tool_input": {"file_path": str(self.crs)}}
        out = self.hook("PreToolUse", **kw)
        return bool(out) and out["hookSpecificOutput"]["permissionDecision"] == "ask"

    def writer(self, cr=CR, agent="xddp-spec-writer-agent"):
        return {"tool_name": "Agent", "tool_input": {"subagent_type": agent, "prompt": f"CR_NUMBER: {cr}\nMODE: x"}}

    def stop(self, text):
        return self.hook("Stop", last_assistant_message=text, stop_hook_active=False)

    def test_nothing_without_state(self):
        self.assertFalse(self.asks())
        self.assertIsNone(self.stop("x"))
        self.assertIsNone(self.hook("UserPromptSubmit", prompt="x"))
        self.hook("PostToolUse", tool_name="Bash", tool_response={"stdout": "確認項目の報告の全文: /no/final.md"})
        self.assertFalse(self.has_state())

    def test_asks_before_writing_crs(self):
        self.approve()
        self.assertTrue(self.asks())
        self.assertTrue(self.asks(tool_name="Write", tool_input={"file_path": str(self.crs.relative_to(self.root))}))
        self.assertTrue(self.asks(**self.writer()))
        self.assertFalse(self.asks(**self.writer(cr="CR-10")))
        self.assertFalse(self.asks(**self.writer(agent="xddp-reviewer")))
        self.assertFalse(self.asks(tool_name="Edit", tool_input={"file_path": str(self.crs.with_name("TM-CR-1.md"))}))
        self.assertFalse(self.asks(tool_name="Edit", sid="other", tool_input={"file_path": str(self.crs)}))

    def test_failed_approve_is_read(self):
        self.approve(failed=True)
        self.assertTrue(self.asks())
        self.assertEqual(self.stop("x")["decision"], "block")

    def test_reply_counts_only_after_list_is_shown(self):
        report = self.approve()
        self.assertIsNone(self.stop(report + "\n質問です"))
        self.hook("UserPromptSubmit", prompt="このままでよいです")
        self.assertTrue(self.asks())
        shown = self.items(self.ITEMS)
        self.hook("UserPromptSubmit", prompt="はい")   # まだ示していない
        self.assertTrue(self.asks())
        self.assertIsNone(self.stop(shown))
        for p in ("<task-notification>\n<task-id>", '<agent-message from="x">'):
            self.hook("UserPromptSubmit", prompt=p)
            self.assertTrue(self.asks())
        self.hook("UserPromptSubmit", prompt="1 は除外")
        self.assertFalse(self.asks())
        self.assertFalse(self.has_state())

    def test_compact_keeps_and_xddp_command_clears(self):
        self.approve()
        self.hook("UserPromptSubmit", prompt="/compact")
        self.assertTrue(self.asks())
        self.hook("UserPromptSubmit", prompt="/xddp-status CR-1")
        self.assertFalse(self.has_state())

    def test_empty_list_needs_no_reply(self):
        report = self.approve()
        self.items([])
        self.assertFalse(self.asks())
        self.assertEqual(self.stop("報告なし")["decision"], "block")   # 報告は要る
        self.assertIsNone(self.stop(report))
        self.assertFalse(self.has_state())

    def test_stop_blocks_once_then_warns(self):
        self.approve()
        shown = self.items(self.ITEMS)
        out = self.stop(shown)
        self.assertEqual(out["decision"], "block")
        self.assertIn("final.md（2 行）", out["reason"])
        self.assertNotIn("feedback-items.md", out["reason"])
        out = self.stop("まだ出ていない")
        self.assertNotIn("decision", out)
        self.assertIn("final.md", out["systemMessage"])
        self.assertIsNone(self.stop("次"))
        self.hook("UserPromptSubmit", prompt="はい")
        self.assertFalse(self.asks())

    def test_reply_after_warning_of_list_counts(self):
        report = self.approve()
        self.items(self.ITEMS)
        self.stop(report)
        self.assertIn("feedback-items.md", self.stop("x")["systemMessage"])
        self.assertTrue(self.asks())
        self.hook("UserPromptSubmit", prompt="はい")
        self.assertFalse(self.asks())

    def test_second_reply_may_show_only_missing_lines(self):
        self.approve(lines=("a", "b"))
        self.assertEqual(self.stop("> a")["decision"], "block")
        self.assertIsNone(self.stop("> b  "))

    def test_two_repos(self):
        a, b = self.approve("app", ("a",)), self.approve("lib", ("b",))
        self.assertIn("lib", self.stop(a)["reason"])
        self.assertIsNone(self.stop(b))

    def test_broken_input_does_not_stop_work(self):
        out = io.StringIO()
        with mock.patch.object(sys, "stdin", io.StringIO("{")), contextlib.redirect_stdout(out):
            self.assertEqual(mod.main(), 0)
        self.assertIn("失敗しました", json.loads(out.getvalue())["systemMessage"])


if __name__ == "__main__":
    unittest.main()
