import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import xddp_req_assist as mod  # noqa: E402

REAL_KINDS = mod.KINDS_DIR
DEFECT = json.loads((REAL_KINDS / "defect.json").read_text(encoding="utf-8"))

REQ_OK = """# 要求書

**文書番号：** CR-1

---

## 4. テスト要求

### 4.1 単体テスト

> 記入ガイド {これは見ない}

### 4.2 結合テスト

#### 対策の確認（再現テスト環境）

| 項目 | 内容 |
|---|---|
| 確認環境 | 検証機A |
| 確認する人 | 人 |
| 合否基準 | （未決） |

> 引用の中の {プレースホルダー} は見ない

## 5. 既知の影響部位（任意）

{ここは検査の対象外}

## 6. 制約条件

### 対策の方向性

- 補正の前に初期化を済ませる。工程5 はこの方向性の中で方式を比べる。

## 7. 未決事項
"""

ITEMS = {"D-1": "直すかどうか", "D-2": "期待する動作", "D-3": "対策の方向性", "D-4": "横展開の範囲",
         "D-5": "対策の確認方法"}
PENDING = mod.PENDING_TEXT


def decisions(rows=None, drop=(), choice="直す", answered=True, confirmed=False):
    """§9 の表。rows で行ごとに (選択, 人の答え, 確定) を上書きする。"""
    out = ["| # | 項目 | 案 | 選択 | 人の答え（原文・E-{n}） | 確定 |", "|---|---|---|---|---|---|"]
    for rid, item in ITEMS.items():
        if rid in drop:
            continue
        ch = choice if rid == "D-1" else "—"
        ans = f"答え {rid}（E-9）" if answered else ""
        conf = "✅ 2026-12-10" if confirmed else ""
        if rows and rid in rows:
            ch, ans, conf = rows[rid]
        out.append(f"| {rid} | {item} | 案 {rid} | {ch} | {ans} | {conf} |")
    return "\n".join(out)


def report(cause=PENDING, lateral=PENDING, direction=PENDING, dec=PENDING, hyp_result="未検証"):
    return f"""# 原因調査報告

**文書番号：** RCA-CR-1

---

## 1. 観測事実

| # | 観測事実 | 出どころ |
|---|---|---|
| F-1 | 出力値が違う | DEF 2. |

---

## 2. 期待する動作と今のコードの流れ

### 2.1 期待する動作

本文は `RCA-CR-1-flow.md` の「S4」と `refs/log.txt` と trials/RCA-CR-1-T1-a.md を見る（E-3）。

---

## 3. 調査の方針（今も効いている人の指示）

### 3.1 AI からの質問

| # | 質問 | 状態 |
|---|---|---|
| Q-1 | 再現は起動直後だけか | 回答済み（E-1） |

### 3.2 今も効いている人の指示

| 日時 | 種類 | 原文 | 経緯の位置 |
|---|---|---|---|
| 2026-12-01 10:00 | 指示 | H-3 を優先 | E-1 |

---

## 4. 仮説と検証の帳簿

| ID | 仮説 | 出どころ | 判定条件 | 確かめ方 | 検証結果 | 根拠 | 理由 |
|---|---|---|---|---|---|---|---|
| H-3 | 初期化の順序 | 不具合の型 | 条件 | T-1 | {hyp_result} | E-3 | |
| H-2 | 単位 | 不具合の型 | 条件 | 読む | 人の指示で除外 | E-1 | 過去に直した |

---

## 6. 確定した原因

{cause}

---

## 7. 横展開候補

{lateral}

---

## 8. 対策の方向性

{direction}

---

## 9. 判断

{dec}

---

## 10. 詳細ファイル一覧

| ファイル | 中身 |
|---|---|
| RCA-CR-1-history.md | 経緯 |
"""


CAUSE_OK = "| C-1 | 初期化の順序 | H-3・E-3 |"
LATERAL_OK = "| L-1 | repo-a: b.c | 同じ | 確認できず |"


def run(argv):
    """(exit_code, json)。"""
    args = mod.build_parser().parse_args(argv)
    buf = io.StringIO()
    code = 0
    with redirect_stdout(buf):
        try:
            args.func(args)
        except SystemExit as e:
            code = e.code or 0
    return code, json.loads(buf.getvalue())


def git(repo, *a):
    return subprocess.run(["git", *a], cwd=repo, capture_output=True, text=True)


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.ws = self.root / "ws"
        self.ws.mkdir()
        self.cr = self.ws / "xddp" / "CR-1"
        self.assist = self.cr / "01_requirements" / "req-assist"
        self.assist.mkdir(parents=True)
        self.kinds = self.root / "kinds"
        shutil.copytree(REAL_KINDS, self.kinds)
        self._patch = mock.patch.object(mod, "KINDS_DIR", self.kinds)
        self._patch.start()

    def tearDown(self):
        self._patch.stop()
        self._tmp.cleanup()

    def set_mode(self, mode):
        (self.cr / "progress.md").write_text(
            f"**CR番号：** CR-1  \n**開発モード：** {mode}  \n", encoding="utf-8")

    def config(self, repos=None, extra=""):
        repos = {"repo-a": "repo-a"} if repos is None else repos
        body = "".join(f"  {k}: {v}\n" for k, v in repos.items())
        (self.ws / "xddp.config.md").write_text(
            f"# cfg\n\n```yaml\nXDDP_DIR: xddp\nDOCS_DIR: baseline_docs\n{extra}REPOS:\n{body}```\n", encoding="utf-8")

    def write_kind(self, name, doc):
        (self.kinds / f"{name}.json").write_text(
            doc if isinstance(doc, str) else json.dumps(doc, ensure_ascii=False), encoding="utf-8")

    def cr_args(self, sub, *extra):
        return [sub, "--workspace-root", str(self.ws), "--cr-path", str(self.cr), *extra]

    def write(self, rel, text):
        p = self.assist / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        return p

    def rca(self, **kw):
        return self.write("RCA-CR-1.md", report(**kw))

    def history(self, *blocks):
        tpl = (mod.SKILL_DIR / DEFECT["report"]["history_template"]).read_text(encoding="utf-8")
        return self.write("RCA-CR-1-history.md", tpl.replace("{CR}", "CR-1") + "\n" + "\n\n".join(blocks) + "\n")

    def state(self):
        code, out = run(self.cr_args("state"))
        self.assertEqual(code, 0, out)
        return out


H_HUMAN = "### E-1（2026-12-01 10:00・人）\n> 起動直後だけ"
H_AI = "### E-2（2026-12-01 10:05・AI）\n- した: …"


def entry(n, kind):
    return f"### E-{n}（2026-12-01 10:00・{kind}）\n- x"


# ---------------------------------------------------------------------------
# 定義
# ---------------------------------------------------------------------------

class TestBuiltin(Base):
    def test_builtin_definitions_validate(self):
        self._patch.stop()
        try:
            code, out = run(["validate"])
        finally:
            self._patch.start()
        self.assertEqual(code, 0, out)
        self.assertTrue(out["ok"])
        self.assertEqual([k["name"] for k in out["kinds"]], ["defect"])

    def test_resolve_modes(self):
        for m in ("change", "new"):
            code, out = run(["resolve", "--mode", m])
            self.assertEqual((code, out["kind"]), (0, None), m)
        code, out = run(["resolve", "--mode", "defect", "--cr", "CR-1"])
        self.assertEqual(code, 0)
        kind = out["kind"]
        self.assertEqual(kind["input"]["file"], "DEF-CR-1.md")
        self.assertEqual(kind["report"]["file"], "RCA-CR-1.md")
        self.assertNotIn("detail_dir", kind["report"])
        for key in ("template", "flow_template", "history_template", "trial_template"):
            self.assertTrue(Path(kind["report"][key]).is_absolute(), key)
            self.assertTrue(Path(kind["report"][key]).is_file(), key)
        self.assertTrue(Path(kind["input"]["template"]).is_absolute())
        self.assertEqual(kind["stop_decision"]["handoff"]["file"], "CR-1-investigation.md")

    def test_resolve_unknown_mode_fails(self):
        code, _ = run(["resolve", "--mode", "port"])
        self.assertEqual(code, 1)


class TestBrokenDefinitions(Base):
    def edit(self, fn):
        doc = json.loads(json.dumps(DEFECT))
        fn(doc)
        self.write_kind("defect", doc)
        return run(["validate"])

    def kind_errors(self, out):
        return [e for k in out["kinds"] for e in k["errors"]]

    def test_other_broken_definition_only_warns(self):
        self.write_kind("broken", "{not json")
        code, out = run(["resolve", "--mode", "change"])
        self.assertEqual((code, out["kind"]), (0, None))
        self.assertTrue(out["warnings"])
        code, out = run(["resolve", "--mode", "defect"])
        self.assertEqual(code, 0)
        self.assertIsNotNone(out["kind"])

    def test_broken_matching_definition_fails(self):
        doc = dict(DEFECT)
        doc["unknown_key"] = 1
        self.write_kind("defect", doc)
        code, out = run(["resolve", "--mode", "defect"])
        self.assertEqual(code, 1)
        self.assertTrue(out["errors"])
        code, out = run(["resolve", "--mode", "change"])
        self.assertEqual(code, 0)
        self.assertTrue(out["warnings"])

    def test_duplicate_mode_fails(self):
        doc = dict(DEFECT)
        doc["name"] = "defect2"
        self.write_kind("defect2", doc)
        code, out = run(["resolve", "--mode", "defect"])
        self.assertEqual(code, 1)
        code, out = run(["validate"])
        self.assertEqual(code, 1)
        self.assertTrue(any("2つ以上" in e for e in out["errors"]))

    def test_detail_dir_is_unknown_key(self):
        code, out = self.edit(lambda d: d["report"].update(detail_dir="rca"))
        self.assertEqual(code, 1)
        self.assertTrue(any("detail_dir" in e for e in self.kind_errors(out)))

    def test_report_templates_required_and_exist(self):
        code, out = self.edit(lambda d: d["report"].pop("trial_template"))
        self.assertEqual(code, 1)
        code, out = self.edit(lambda d: d["report"].update(flow_template="templates/none.md"))
        self.assertEqual(code, 1)
        self.assertTrue(any("flow_template" in e for e in self.kind_errors(out)))

    def test_validate_stop_item_must_be_in_report_template(self):
        code, out = self.edit(lambda d: d["stop_decision"].update(item="存在しない項目"))
        self.assertEqual(code, 1)
        self.assertTrue(any("stop_decision" in e for e in self.kind_errors(out)))

    def test_stop_decision_values(self):
        cases = [
            lambda d: d["stop_decision"].pop("continue_answers"),
            lambda d: d["stop_decision"].pop("handoff_answer"),
            lambda d: d["stop_decision"].update(continue_answers="直す"),
            lambda d: d["stop_decision"].update(continue_answers=[]),
            lambda d: d["stop_decision"].update(continue_answers=["直す", "直さない"]),
            lambda d: d["stop_decision"].update(handoff_answer="テンプレートに無い値"),
            lambda d: d["stop_decision"].update(continue_answers=["直す", "仕様を変えて直す", "直すべき"]),
        ]
        for i, fn in enumerate(cases):
            with self.subTest(i=i):
                code, out = self.edit(fn)
                self.assertEqual(code, 1, out)

    def test_code_span_not_substring(self):
        # 「直す」だけを消したテンプレートでも、「仕様を変えて直す」の部分文字列ですり抜けない
        tpl = self.root / "rca.md"
        text = (mod.SKILL_DIR / DEFECT["report"]["template"]).read_text(encoding="utf-8")
        tpl.write_text(text.replace("`直す`", "直す"), encoding="utf-8")
        code, out = self.edit(lambda d: d["report"].update(template=str(tpl)))
        self.assertEqual(code, 1)
        self.assertTrue(any("`直す`" in e for e in self.kind_errors(out)), out)

    def test_handoff_checks(self):
        cases = {
            "欠け": lambda d: d["stop_decision"].pop("handoff"),
            "開発モード": lambda d: d["stop_decision"]["handoff"].update(development_mode="port"),
            "file": lambda d: d["stop_decision"]["handoff"].update(file="investigation.md"),
            "file形": lambda d: d["stop_decision"]["handoff"].update(file="{CR} x.txt"),
            "label": lambda d: d["stop_decision"]["handoff"].update(source_label=" "),
            "reason": lambda d: d["stop_decision"]["handoff"].update(abort_reason=""),
            "入力の節": lambda d: d["stop_decision"]["handoff"].update(input_sections=["9. 無い節"]),
            "報告の節": lambda d: d["stop_decision"]["handoff"].update(report_sections=["99. 無い節"]),
            "行": lambda d: d["stop_decision"]["handoff"].update(decision_rows=["D-9"]),
        }
        for name, fn in cases.items():
            with self.subTest(name=name):
                code, out = self.edit(fn)
                self.assertEqual(code, 1, out)

    def test_validate_agent_contract_both_ways(self):
        agents = self.root / "agents"
        agents.mkdir()
        (agents / "xddp-req-assist-defect-agent.md").write_text(
            "### Inputs (provided by the caller)\n- `MODE`: x\n", encoding="utf-8")
        shutil.copy(mod.AGENTS_DIR / f"{mod.DRAFT_AGENT}.md", agents)
        with mock.patch.object(mod, "AGENTS_DIR", agents):
            code, out = run(["validate"])
        self.assertEqual(code, 1)
        errs = self.kind_errors(out)
        self.assertTrue(any("`REPORT_FILE`" in e for e in errs), errs)
        full = (mod.AGENTS_DIR / "xddp-req-assist-defect-agent.md").read_text(encoding="utf-8")
        (agents / "xddp-req-assist-defect-agent.md").write_text(
            full.replace("### Optional Inputs\n", "### Optional Inputs\n- `DETAIL_DIR`: 古い\n"), encoding="utf-8")
        with mock.patch.object(mod, "AGENTS_DIR", agents):
            code, out = run(["validate"])
        self.assertEqual(code, 1)
        self.assertTrue(any("`DETAIL_DIR`" in e and "契約にありません" in e for e in self.kind_errors(out)), out)

    def test_draft_contract_extra_key(self):
        agents = self.root / "agents"
        agents.mkdir()
        shutil.copy(mod.AGENTS_DIR / "xddp-req-assist-defect-agent.md", agents)
        draft = (mod.AGENTS_DIR / f"{mod.DRAFT_AGENT}.md").read_text(encoding="utf-8")
        (agents / f"{mod.DRAFT_AGENT}.md").write_text(
            draft.replace("- `OUTPUT_FILE`", "- `REFERENCE_DOCS`: 古い\n- `OUTPUT_FILE`"), encoding="utf-8")
        with mock.patch.object(mod, "AGENTS_DIR", agents):
            code, out = run(["validate"])
        self.assertEqual(code, 1)
        self.assertTrue(any("`REFERENCE_DOCS`" in e for e in out["errors"]), out)


# ---------------------------------------------------------------------------
# info・check-input・check-draft
# ---------------------------------------------------------------------------

class TestInfo(Base):
    def test_info_without_kind(self):
        self.set_mode("change")
        code, out = run(self.cr_args("info"))
        self.assertEqual((code, out["KIND"], out["DEVELOPMENT_MODE"]), (0, None, "change"))

    def test_info_with_kind(self):
        self.set_mode("defect")
        self.config()
        for name in ("DEF-CR-1.md", "RCA-CR-1.md", "RCA-CR-1-flow.md", "RCA-CR-1-history.md",
                     "RCA-CR-1-hypothesis-H1.md", ".hidden"):
            self.write(name, "x")
        self.write("refs/ticket.md", "x")
        self.write("refs/sub/log.txt", "a\n")
        self.write("refs/.secret", "x")
        self.write("refs/.git/x", "x")
        self.write("refs/long.log", "a\n" * (mod.READABLE_MAX_LINES + 1))
        self.write("refs/wide.txt", "a" * (mod.READABLE_MAX_CHARS + 1))
        (self.assist / "refs" / "bin.dat").write_bytes(b"\xff\xfe\x00\x81")
        self.write("trials/RCA-CR-1-T1-init-log.md", "x")
        self.write("trials/RCA-CR-1-T1-init-log/out.log", "x")
        code, out = run(self.cr_args("info"))
        self.assertEqual(code, 0, out)
        a = self.assist
        self.assertEqual(out["KIND"], "defect")
        self.assertEqual(out["ASSIST_AGENT"], "xddp-req-assist-defect-agent")
        self.assertEqual(out["DOCUMENT_TYPE"], "RCA")
        self.assertNotIn("DETAIL_DIR", out)
        self.assertEqual(out["FLOW_FILE"], str(a / "RCA-CR-1-flow.md"))
        self.assertEqual(out["HISTORY_FILE"], str(a / "RCA-CR-1-history.md"))
        self.assertEqual(out["DETAIL_FILES"], [str(a / "RCA-CR-1-hypothesis-H1.md")])
        self.assertEqual(out["TRIAL_FILES"], [str(a / "trials" / "RCA-CR-1-T1-init-log.md")])
        self.assertEqual(out["REFS_DIR"], str(a / "refs"))
        self.assertEqual(out["WORK_DIR"], str(a / "work"))
        self.assertTrue(Path(out["FLOW_TEMPLATE_FILE"]).is_file())
        self.assertEqual(sorted(out["REFERENCE_DOCS"]),
                         sorted(str(a / "refs" / n) for n in ("ticket.md", "sub/log.txt", "long.log", "wide.txt",
                                                              "bin.dat")))
        self.assertEqual(sorted(out["REFERENCE_DOCS_READABLE"]),
                         sorted([str(a / "refs" / "ticket.md"), str(a / "refs" / "sub" / "log.txt")]))
        self.assertEqual(sorted(out["REFERENCE_DOCS_LARGE"]),
                         sorted(str(a / "refs" / n) for n in ("long.log", "wide.txt", "bin.dat")))
        self.assertEqual(out["TIDY_SUGGEST_LINES"], 200)
        self.assertEqual(out["REVIEW_OUTPUT_FILE"], str(a / "review" / "rca-review.md"))
        self.assertEqual(out["REQ_FILE"], str(self.cr / "01_requirements" / "REQ-CR-1.md"))
        self.assertEqual(out["STOP_DECISION"], DEFECT["stop_decision"] | {
            "handoff": DEFECT["stop_decision"]["handoff"] | {"file": "CR-1-investigation.md"}})
        self.assertFalse(any("bin.dat" in w or "ticket" in w for w in out["WARNINGS"]), out["WARNINGS"])

    def test_stray_file_warns(self):
        self.set_mode("defect")
        self.config()
        self.write("ticket.md", "x")
        code, out = run(self.cr_args("info"))
        self.assertEqual(code, 0)
        self.assertTrue(any("ticket.md" in w and "refs/" in w for w in out["WARNINGS"]), out["WARNINGS"])

    def test_knowledge(self):
        self.set_mode("defect")
        self.config({"repo-a": "repo-a", "repo-b": "repo-b"})
        docs = self.ws / "baseline_docs"
        (docs / "repo-a" / "specs").mkdir(parents=True)
        (docs / "repo-a" / "module-catalog.md").write_text("x", encoding="utf-8")
        (docs / "cross" / "specs").mkdir(parents=True)
        (self.ws / "xddp" / "latest-specs" / "repo-b").mkdir(parents=True)
        code, out = run(self.cr_args("info"))
        self.assertEqual(code, 0)
        k = out["KNOWLEDGE"].splitlines()
        self.assertEqual(len(k), 3, k)
        self.assertTrue(k[0].startswith("repo-a: specs="))
        self.assertIn("catalog=", k[0])
        self.assertNotIn("knowledge=", k[0])
        self.assertTrue(k[1].startswith("repo-b: latest="))
        self.assertTrue(k[2].startswith("cross: specs="))

    def test_no_config(self):
        self.set_mode("defect")
        code, out = run(self.cr_args("info"))
        self.assertEqual(code, 0)
        self.assertEqual(out["KNOWLEDGE"], "")
        self.assertTrue(any("設定を読めませんでした" in w for w in out["WARNINGS"]))
        self.config({})
        code, out = run(self.cr_args("info"))
        self.assertEqual((code, out["KNOWLEDGE"]), (0, ""))
        self.assertTrue(any("REPOS が空" in w for w in out["WARNINGS"]))


class TestInputAndDraft(Base):
    def test_check_input(self):
        self.set_mode("defect")
        code, out = run(self.cr_args("check-input"))
        self.assertEqual((code, out["exists"]), (0, False))
        tpl = (mod.SKILL_DIR / DEFECT["input"]["template"]).read_text(encoding="utf-8")
        self.write("DEF-CR-1.md", tpl)
        code, out = run(self.cr_args("check-input"))
        self.assertEqual(code, 0)
        self.assertTrue(out["exists"])
        self.assertIn("1. 不具合の概要", out["unfilled_sections"])
        self.assertNotIn("8. 既知の疑わしい箇所（任意）", out["unfilled_sections"])
        self.assertNotIn("9. 変更履歴", out["unfilled_sections"])

    def test_check_input_without_kind_fails(self):
        self.set_mode("change")
        code, out = run(self.cr_args("check-input"))
        self.assertEqual(code, 1)
        self.assertTrue(out["errors"])

    def req(self, text):
        (self.cr / "01_requirements" / "REQ-CR-1.md").write_text(text, encoding="utf-8")

    def test_check_draft_ok(self):
        self.set_mode("defect")
        self.req(REQ_OK)
        code, out = run(self.cr_args("check-draft"))
        self.assertEqual(code, 0, out)
        self.assertTrue(out["ok"])

    def test_check_draft_missing_heading(self):
        self.set_mode("defect")
        self.req(REQ_OK.replace("#### 対策の確認（再現テスト環境）", "#### 別の見出し"))
        code, out = run(self.cr_args("check-draft"))
        self.assertEqual(code, 1)
        self.assertEqual(len(out["missing"]), 1)
        self.assertEqual(out["errors"], [])

    def test_check_draft_missing_direction(self):
        self.set_mode("defect")
        self.req(REQ_OK.replace("### 対策の方向性\n", ""))
        code, out = run(self.cr_args("check-draft"))
        self.assertEqual(code, 1)
        self.assertEqual([m["heading"] for m in out["missing"]], ["対策の方向性"])

    def test_check_draft_heading_outside_section(self):
        self.set_mode("defect")
        text = REQ_OK.replace("#### 対策の確認（再現テスト環境）\n", "") + "\n### 対策の確認（再現テスト環境）\n"
        self.req(text)
        code, out = run(self.cr_args("check-draft"))
        self.assertEqual(code, 1)

    def test_check_draft_placeholder(self):
        self.set_mode("defect")
        self.req(REQ_OK.replace("| 確認環境 | 検証機A |", "| 確認環境 | {環境} |"))
        code, out = run(self.cr_args("check-draft"))
        self.assertEqual(code, 1)
        self.assertEqual([p["text"] for p in out["placeholders"]], ["{環境}"])

    def test_check_draft_without_req_fails(self):
        self.set_mode("defect")
        code, out = run(self.cr_args("check-draft"))
        self.assertEqual(code, 1)
        self.assertTrue(out["errors"])


# ---------------------------------------------------------------------------
# state
# ---------------------------------------------------------------------------

class TestState(Base):
    def setUp(self):
        super().setUp()
        self.set_mode("defect")
        self.config()

    def concluded(self, dec=None, extra=()):
        self.rca(cause=CAUSE_OK, lateral=LATERAL_OK, dec=dec or decisions(answered=False, choice=""))
        self.history(H_HUMAN, "## 整理 #1（2026-12-01 18:00）", "## まとめ（2026-12-02 10:00）", *extra)

    def directed(self, dec, extra=()):
        self.concluded(dec, ("## 方向性の検討の終わり（2026-12-02 12:00）",) + tuple(extra))

    def test_kind_none(self):
        self.set_mode("change")
        out = self.state()
        self.assertEqual((out["KIND"], out["state"], out["stop_decided"], out["stop_action"]),
                         (None, None, False, None))

    def test_s0_s1_s2(self):
        out = self.state()
        self.assertEqual((out["state"], out["ask"], out["options"]), ("S0", False, []))
        self.assertEqual((out["history_next_entry"], out["untidied"]), (1, False))
        self.write("trials/RCA-CR-1-T1-a.md", "x")
        self.assertEqual(self.state()["state"], "S1")
        (self.assist / "trials" / "RCA-CR-1-T1-a.md").unlink()
        (self.cr / "01_requirements" / "REQ-CR-1.md").write_text("x", encoding="utf-8")
        out = self.state()
        self.assertEqual(out["state"], "S1")
        self.assertEqual([o["id"] for o in out["options"]], ["outline", "abort"])
        self.rca()
        out = self.state()
        self.assertEqual(out["state"], "S2")
        self.assertEqual([o["id"] for o in out["options"]], ["investigate", "outline", "abort"])

    def test_history_template_only_is_s2(self):
        self.rca()
        self.set_mode("defect")
        code, _ = run(self.cr_args("baseline"))
        self.assertEqual(code, 0)
        out = self.state()
        self.assertEqual((out["state"], out["untidied"], out["history_next_entry"]), ("S2", False, 1))

    def test_s3_and_conclude_option(self):
        self.rca()
        self.history(H_HUMAN)
        out = self.state()
        self.assertEqual(out["state"], "S3")
        self.assertTrue(out["untidied"])
        self.assertNotIn("conclude", [o["id"] for o in out["options"]])
        self.rca(hyp_result="確定（人。E-3）")
        out = self.state()
        self.assertEqual(out["confirmed_hypotheses"], ["H-3"])
        self.assertIn("conclude", [o["id"] for o in out["options"]])

    def test_hold(self):
        self.rca(cause="未特定（保留）。再発したら起動時のログを取る")
        self.history(H_HUMAN)
        out = self.state()
        self.assertEqual(out["state"], "SH")
        self.assertEqual([o["id"] for o in out["options"]], ["investigate_continue", "outline", "abort"])

    def test_s4_s5_s6_rq(self):
        self.concluded()
        out = self.state()
        self.assertEqual(out["state"], "S4")
        self.assertTrue(out["conclusion_ready"])
        self.assertFalse(out["decisions_answered"])
        self.directed(decisions())
        out = self.state()
        self.assertEqual(out["state"], "S5")
        self.assertTrue(out["decisions_answered"])
        self.assertEqual([o["id"] for o in out["options"]],
                         ["review", "direction_continue", "conclude", "investigate_back", "abort"])
        self.directed(decisions(confirmed=True))
        self.assertEqual(self.state()["state"], "S6")
        (self.cr / "01_requirements" / "REQ-CR-1.md").write_text("x", encoding="utf-8")
        out = self.state()
        self.assertEqual(out["state"], "RQ")
        self.assertEqual([o["id"] for o in out["options"]],
                         ["draft", "reconfirm", "direction_back", "investigate_back", "abort"])

    def test_spec_change_continues(self):
        self.directed(decisions(choice="仕様を変えて直す", confirmed=True))
        out = self.state()
        self.assertEqual((out["state"], out["stop_decided"]), ("S6", False))

    def test_answers_kept_but_not_directed_is_s4(self):
        self.concluded(decisions())
        self.assertEqual(self.state()["state"], "S4")

    def test_missing_row_never_s5_s6(self):
        self.directed(decisions(drop=("D-4",), confirmed=True))
        out = self.state()
        self.assertEqual(out["state"], "S3")
        self.assertFalse(out["conclusion_ready"])
        self.assertFalse(out["decisions_answered"])

    def test_empty_answer(self):
        self.directed(decisions(rows={"D-1": ("直す", "", "")}))
        out = self.state()
        self.assertFalse(out["decisions_answered"])
        self.assertEqual(out["state"], "S4")

    def test_stop_choices(self):
        for choice, action in (("直さない", "stop"), ("`直さない`", "stop"),
                               ("仕様を変える（別の CR で）", "handoff"), ("直す", None),
                               ("仕様を変えて直す", None)):
            with self.subTest(choice=choice):
                self.concluded(decisions(choice=choice))
                out = self.state()
                self.assertEqual(out["stop_action"], action)
                self.assertEqual(out["stop_decided"], action is not None)
                if action:
                    self.assertEqual([o["id"] for o in out["options"]], ["direction_back", action])
                    self.assertFalse(out["decisions_answered"])

    def test_unknown_choice(self):
        self.directed(decisions(choice="たぶん直す", confirmed=True))
        out = self.state()
        self.assertFalse(out["decisions_answered"])
        self.assertTrue(any("決まった値ではありません" in w for w in out["warnings"]))
        self.assertNotIn(out["state"], ("S5", "S6", "RQ"))
        self.assertFalse(out["stop_decided"])

    def test_carryable(self):
        self.rca()
        out = self.state()
        self.assertEqual([c["原文"] for c in out["carryable_instructions"]], ["H-3 を優先"])
        self.assertEqual(out["carryable_instructions"][0]["経緯の位置"], "E-1")

    def test_redo_resets(self):
        self.rca()
        self.history(H_HUMAN, "## 見立てのやり直し（2026-12-03 09:00）", entry(2, "AI"))
        out = self.state()
        self.assertEqual((out["state"], out["untidied"]), ("S2", True))
        self.history(H_HUMAN, "## 見立てのやり直し（2026-12-03 09:00）")
        out = self.state()
        self.assertEqual((out["state"], out["untidied"]), ("S2", False))

    def test_return_paths(self):
        dec = decisions()
        cases = {"## 調査の再開（2026-12-03）": "S3", "## まとめのやり直し（2026-12-03）": "S3",
                 "## 方向性の検討の再開（2026-12-03）": "S4"}
        for delim, expected in cases.items():
            with self.subTest(delim=delim):
                self.directed(dec, (delim,))
                self.assertEqual(self.state()["state"], expected)
                self.directed(decisions(confirmed=True), (delim,))
                self.assertNotIn(self.state()["state"], ("S6", "RQ"))

    def test_reconclude_not_counted_as_conclude(self):
        self.rca(cause=CAUSE_OK, lateral=LATERAL_OK, dec=decisions())
        self.history(H_HUMAN, "## まとめのやり直し（2026-12-02 10:00）", "## 方向性の検討の終わり（2026-12-02）")
        self.assertEqual(self.state()["state"], "S3")

    def test_tidy_and_numbering(self):
        self.rca()
        self.history(entry(1, "人"), "## 整理 #1（2026-12-01）", entry(2, "AI"), "## 整理 #2（2026-12-02）")
        out = self.state()
        self.assertEqual((out["history_next_tidy"], out["history_next_entry"], out["untidied"]), (3, 3, False))
        self.assertEqual(out["warnings"], [])
        lines = (self.assist / "RCA-CR-1-history.md").read_text(encoding="utf-8").splitlines()
        self.assertTrue(lines[out["history_tail_start_line"] - 2].startswith("## 整理 #2"))
        self.history(entry(1, "人"), entry(1, "AI"), entry(4, "AI"), "## 整理 #1（x）", "## 整理 #3（x）")
        out = self.state()
        joined = " ".join(out["warnings"])
        self.assertIn("E-{n} に重複", joined)
        self.assertIn("E-{n} に飛び", joined)
        self.assertIn("#k に飛び", joined)

    def test_tidy_suggested(self):
        self.rca()
        self.history(H_HUMAN, "\n".join(f"- 行 {i}" for i in range(mod.TIDY_SUGGEST_LINES + 5)))
        out = self.state()
        self.assertTrue(out["tidy_suggested"])
        self.assertGreater(out["history_lines_since_tidy"], mod.TIDY_SUGGEST_LINES)

    def test_waiting_trials(self):
        self.rca()
        code, out = run(self.cr_args("trial-new", "--purpose", "init-log"))
        p = Path(out["file"])
        t = p.read_text(encoding="utf-8")
        t = t.replace("| 1 | {AI／人} | {ログの追加・ビルド・書き込み・起動・入力の投入・ログの採取 等} | {値・出力・ログ} |",
                      "| 1 | AI | ログ追加 | - |\n| 2 | 人 | 実機 | ログ |")
        t = t.replace("| {手順#} | {値・出力・ログのファイル名} | {AI／人} | {YYYY-MM-DD} |", "| 1 | ビルド成功 | AI | 2026-12-01 |")
        p.write_text(t, encoding="utf-8")
        self.assertEqual(self.state()["waiting_trials"], ["T-1"])


# ---------------------------------------------------------------------------
# 試行
# ---------------------------------------------------------------------------

STEP_ROW = "| 1 | {AI／人} | {ログの追加・ビルド・書き込み・起動・入力の投入・ログの採取 等} | {値・出力・ログ} |"
RESULT_ROW = "| {手順#} | {値・出力・ログのファイル名} | {AI／人} | {YYYY-MM-DD} |"
TAKE_ROW = "{残った仮説・棄却した仮説・新しい事実・新しい仮説、打ち切った手順}"
LEDGER_ROW = "| {#} | {repo} | {ファイル} | {関数・行の目印} | {ログの追加・暫定修正 等} | {AI／人} | {YYYY-MM-DD HH:MM・E-{n}} | {未／済} |"


class TestTrials(Base):
    def setUp(self):
        super().setUp()
        self.set_mode("defect")

    def new(self, purpose="init-log"):
        code, out = run(self.cr_args("trial-new", "--purpose", purpose, "--today", "2026-12-01"))
        self.assertEqual(code, 0, out)
        return Path(out["file"]), out

    def statuses(self):
        code, out = run(self.cr_args("trials"))
        self.assertEqual(code, 0)
        return [t["status"] for t in out["trials"]]

    def test_new_and_numbering(self):
        p, out = self.new()
        self.assertEqual(out["id"], "T-1")
        self.assertEqual(p.name, "RCA-CR-1-T1-init-log.md")
        self.assertTrue(Path(out["dir"]).is_dir())
        text = p.read_text(encoding="utf-8")
        for s in ("T-1", "init-log", "CR-1", "2026-12-01"):
            self.assertIn(s, text)
        self.assertNotIn("{T}", text)
        self.assertNotIn("{PURPOSE}", text)
        self.assertEqual(self.statuses(), [mod.TRIAL_READY])
        (self.assist / "trials" / "RCA-CR-1-T5-old").mkdir()
        _, out = self.new("next")
        self.assertEqual(out["id"], "T-6")

    def test_bad_name(self):
        for name in ("Init", "a_b", "x" * 21, "日本語"):
            with self.subTest(name=name):
                code, out = run(self.cr_args("trial-new", "--purpose", name))
                self.assertEqual(code, 1)
                self.assertTrue(out["errors"])

    def test_statuses(self):
        p, _ = self.new()
        base = p.read_text(encoding="utf-8")

        def put(steps, results, take=TAKE_ROW):
            p.write_text(base.replace(STEP_ROW, steps).replace(RESULT_ROW, results).replace(TAKE_ROW, take),
                         encoding="utf-8")
            return self.statuses()[0]

        two = "| 1 | AI | ログ追加 | - |\n| 2 | 人 | 実機 | ログ |"
        self.assertEqual(put(two, RESULT_ROW), mod.TRIAL_READY)
        self.assertEqual(put(two, "| 1 | ビルド成功 | AI | d |"), mod.TRIAL_WAITING)
        self.assertEqual(put(two, "| 1 | ok | AI | d |\n| 2 | 出た | 人 | d |"), mod.TRIAL_RESULTS)
        self.assertEqual(put("| 1 | AI | ビルド | - |", "| 1 | ok | AI | d |"), mod.TRIAL_RESULTS)
        self.assertEqual(put(two, RESULT_ROW, "H-3 は残った。"), mod.TRIAL_DONE)


# ---------------------------------------------------------------------------
# baseline・changes（git）
# ---------------------------------------------------------------------------

class GitBase(Base):
    def setUp(self):
        super().setUp()
        self.set_mode("defect")
        self.repo = self.ws / "repo-a"
        self.repo.mkdir()
        git(self.repo, "init", "-q")
        git(self.repo, "symbolic-ref", "HEAD", "refs/heads/main")
        git(self.repo, "config", "user.email", "t@example.com")
        git(self.repo, "config", "user.name", "T")
        for n in ("a.c", "b.c", "c.c", "pre.c"):
            (self.repo / n).write_text("1\n", encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "init")
        self.config()

    def mod_file(self, name, text="2\n"):
        (self.repo / name).write_text(text, encoding="utf-8")

    def commit(self, msg="c"):
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", msg)

    def baseline(self):
        code, out = run(self.cr_args("baseline"))
        self.assertEqual(code, 0, out)
        return out

    def trial(self, rows):
        code, out = run(self.cr_args("trial-new", "--purpose", "log"))
        p = Path(out["file"])
        lines = "\n".join(f"| {i + 1} | {r[0]} | {r[1]} | f | ログ | AI | E-1 | {r[2]} |" for i, r in enumerate(rows))
        p.write_text(p.read_text(encoding="utf-8").replace(LEDGER_ROW, lines), encoding="utf-8")
        return p

    def changes(self):
        code, out = run(self.cr_args("changes"))
        self.assertEqual(code, 0, out)
        return out

    @staticmethod
    def paths(rows):
        return sorted(r["path"] for r in rows)


class TestBaseline(GitBase):
    def test_creates_once(self):
        self.mod_file("pre.c")
        out = self.baseline()
        self.assertTrue(out["baseline_created"] and out["history_created"])
        data = json.loads((self.assist / "work" / "baseline-changes.json").read_text(encoding="utf-8"))
        self.assertEqual(data["repo-a"]["files"], ["pre.c"])
        self.assertEqual(data["repo-a"]["branch"], "main")
        self.assertTrue(data["repo-a"]["head"])
        hist = (self.assist / "RCA-CR-1-history.md").read_text(encoding="utf-8")
        self.assertIn("RCA-CR-1", hist)
        self.assertNotIn("{CR}", hist)
        self.mod_file("a.c")
        out = self.baseline()
        self.assertFalse(out["baseline_created"] or out["history_created"])
        data = json.loads((self.assist / "work" / "baseline-changes.json").read_text(encoding="utf-8"))
        self.assertEqual(data["repo-a"]["files"], ["pre.c"])

    def test_history_recreated_alone(self):
        self.baseline()
        (self.assist / "RCA-CR-1-history.md").unlink()
        out = self.baseline()
        self.assertTrue(out["history_created"])
        self.assertFalse(out["baseline_created"])


class TestChanges(GitBase):
    def test_basic_sets(self):
        self.mod_file("pre.c")
        self.baseline()
        self.trial([("repo-a", "a.c", "未"), ("repo-a", "b.c", "済"), ("repo-a", "c.c", "未")])
        self.mod_file("a.c")
        self.mod_file("b.c")
        self.mod_file("x.c")
        out = self.changes()
        self.assertEqual(self.paths(out["ledger"]), ["a.c", "c.c"])
        self.assertEqual([u["path"] for u in out["unrecorded"]], ["x.c"])
        self.assertEqual(self.paths(out["not_cleaned"]), ["b.c"])
        self.assertEqual(self.paths(out["maybe_cleaned"]), ["c.c"])
        self.assertEqual(out["unverified"], [])
        self.assertEqual(out["baseline_changed"], {"repo-a": 1})

    def test_repo_below_git_root(self):
        mono = self.ws / "mono"
        self.repo = mono / "svc"
        self.repo.mkdir(parents=True)
        for n in "abc":
            self.mod_file(f"{n}.c", "1\n")
        for a in (("init", "-q"), ("config", "user.email", "t@example.com"), ("config", "user.name", "T"),
                  ("add", "-A"), ("commit", "-q", "-m", "init")):
            git(mono, *a)
        (self.ws / "xddp.config.md").write_text("```\nREPOS:\n  repo-a: ./mono/svc\nVCS_TYPE: git\n```\n", encoding="utf-8")
        self.baseline()
        self.trial([("repo-a", "a.c", "未"), ("repo-a", "b.c", "済")])
        for n in "abc":
            self.mod_file(f"{n}.c")
        out = self.changes()
        self.assertEqual([self.paths(out[k]) for k in ("unrecorded", "not_cleaned", "maybe_cleaned", "unverified")],
                         [["c.c"], ["b.c"], [], []])

    def test_committed_trial_changes(self):
        self.baseline()
        self.trial([("repo-a", "a.c", "未"), ("repo-a", "b.c", "済")])
        self.mod_file("a.c")
        self.mod_file("b.c")
        self.commit()
        out = self.changes()
        self.assertEqual(self.paths(out["ledger"]), ["a.c"])
        self.assertEqual(out["maybe_cleaned"], [])
        self.assertEqual(self.paths(out["not_cleaned"]), ["b.c"])

    def test_committed_and_reverted(self):
        self.baseline()
        self.trial([("repo-a", "a.c", "未")])
        self.mod_file("a.c")
        self.commit()
        self.mod_file("a.c", "1\n")
        self.commit()
        self.assertEqual(self.paths(self.changes()["maybe_cleaned"]), ["a.c"])

    def test_other_commits_not_unrecorded(self):
        self.baseline()
        self.mod_file("x.c")
        self.commit("someone else")
        self.assertEqual(self.changes()["unrecorded"], [])

    def test_unverifiable_no_baseline(self):
        self.trial([("repo-a", "a.c", "未")])
        out = self.changes()
        self.assertEqual(out["maybe_cleaned"], [])
        self.assertEqual(self.paths(out["unverified"]), ["a.c"])
        self.assertTrue(any("照合できません" in w for w in out["warnings"]))

    def assert_unverifiable(self, out):
        self.assertEqual(out["maybe_cleaned"], [])
        self.assertEqual(self.paths(out["unverified"]), ["a.c"])
        self.assertTrue(any("照合できません" in w for w in out["warnings"]), out["warnings"])

    def test_unverifiable_branch_and_detached(self):
        self.baseline()
        self.trial([("repo-a", "a.c", "未")])
        git(self.repo, "switch", "-q", "-c", "other")
        self.assert_unverifiable(self.changes())
        git(self.repo, "checkout", "-q", "--detach")
        self.assert_unverifiable(self.changes())

    def test_unverifiable_not_ancestor(self):
        self.mod_file("c.c")
        self.commit()
        self.baseline()
        self.trial([("repo-a", "a.c", "未")])
        git(self.repo, "reset", "-q", "--hard", "HEAD~1")
        self.assert_unverifiable(self.changes())

    def test_unverifiable_other_ref_failure(self):
        self.baseline()
        self.trial([("repo-a", "a.c", "未")])
        with mock.patch.object(mod.xddp_vcs, "git_other_ref_files", return_value=(1, [], "old git")):
            self.assert_unverifiable(self.changes())

    def test_other_branch_and_stash(self):
        self.baseline()
        self.trial([("repo-a", "a.c", "未")])
        git(self.repo, "switch", "-q", "-c", "work")
        self.mod_file("a.c")
        self.commit()
        git(self.repo, "switch", "-q", "main")
        out = self.changes()
        self.assertEqual(out["maybe_cleaned"], [])
        self.assertEqual(self.paths(out["unverified"]), ["a.c"])
        self.assertIn("stash", out["unverified"][0]["note"])
        git(self.repo, "branch", "-q", "-D", "work")
        self.mod_file("a.c")
        git(self.repo, "stash", "-q")
        out = self.changes()
        self.assertEqual(self.paths(out["unverified"]), ["a.c"])

    def test_vcs_none(self):
        self.config(extra="VCS_TYPE: none\n")
        self.baseline()
        self.trial([("repo-a", "a.c", "未")])
        self.mod_file("x.c")
        out = self.changes()
        self.assertEqual(self.paths(out["ledger"]), ["a.c"])
        self.assertEqual(out["unrecorded"], [])
        self.assertTrue(any("VCS がありません" in w for w in out["warnings"]))

    def test_bad_rows_and_kind_none(self):
        self.baseline()
        self.trial([("repo-a", "a.c", "たぶん"), ("repo-z", "b.c", "未")])
        out = self.changes()
        self.assertEqual(out["ledger"], [])
        self.assertEqual(sum("行目" in w for w in out["warnings"]), 2)
        self.set_mode("change")
        code, out = run(self.cr_args("changes"))
        self.assertEqual((code, out["ledger"]), (0, []))

    def test_state_counts(self):
        self.baseline()
        self.trial([("repo-a", "a.c", "未")])
        self.mod_file("x.c")
        self.rca()
        out = self.state()
        self.assertEqual(out["changes_counts"], {"ledger": 1, "unrecorded": 1, "not_cleaned": 0})


# ---------------------------------------------------------------------------
# confirm・clear-confirm
# ---------------------------------------------------------------------------

class TestConfirm(Base):
    def setUp(self):
        super().setUp()
        self.set_mode("defect")

    def table_rows(self):
        lines = (self.assist / "RCA-CR-1.md").read_text(encoding="utf-8").splitlines()
        return [mod.split_row(l) for l in lines if l.startswith("| D-")]

    def test_confirm_and_clear(self):
        self.rca(cause=CAUSE_OK, lateral=LATERAL_OK, dec=decisions())
        before = self.table_rows()
        code, out = run(self.cr_args("confirm", "--today", "2026-12-11"))
        self.assertEqual(code, 0, out)
        after = self.table_rows()
        self.assertEqual([r[5] for r in after], ["✅ 2026-12-11"] * 5)
        self.assertEqual([r[:5] for r in after], [r[:5] for r in before])
        code, out = run(self.cr_args("clear-confirm"))
        self.assertEqual(code, 0)
        cleared = self.table_rows()
        self.assertEqual([r[5] for r in cleared], [""] * 5)
        self.assertEqual([r[:5] for r in cleared], [r[:5] for r in before])

    def test_confirm_refuses(self):
        for dec in (decisions(drop=("D-5",)), decisions(rows={"D-3": ("—", "", "")}),
                    decisions(choice="直さない")):
            with self.subTest():
                self.rca(dec=dec)
                code, out = run(self.cr_args("confirm", "--today", "2026-12-11"))
                self.assertEqual(code, 1)
                self.assertTrue(out["errors"])
                self.assertNotIn("✅", (self.assist / "RCA-CR-1.md").read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# handoff-note
# ---------------------------------------------------------------------------

DEF_TEXT = """# 不具合報告

## 1. 不具合の概要

- 要約（一文）: 出力値が違う

## 2. 現象

| 観点 | 内容 |
|---|---|
| 期待する動作 | 補正後の値 |

## 3. 再現手順

1. 起動する

## 4. 発生条件・発生環境

- タイミング条件: 起動直後
"""


class TestHandoff(Base):
    def setUp(self):
        super().setUp()
        self.set_mode("defect")
        self.write("DEF-CR-1.md", DEF_TEXT)
        self.rca(cause="仕様どおり（不具合ではない）。仕様 X の 3.2（E-5）", lateral=LATERAL_OK,
                 dec=decisions(choice="仕様を変える（別の CR で）"))

    def note(self, *extra):
        return run(self.cr_args("handoff-note", "--new-cr", "CR-2", *extra))

    def test_creates(self):
        code, out = self.note()
        self.assertEqual(code, 0, out)
        self.assertEqual((out["exists"], out["new_cr_exists"], out["missing"], out["empty_rows"]),
                         (True, False, [], []))
        self.assertEqual(out["file"], str(self.assist / "work" / "CR-1-investigation.md"))
        self.assertEqual(out["file_rel"], "xddp/CR-1/01_requirements/req-assist/work/CR-1-investigation.md")
        text = Path(out["file"]).read_text(encoding="utf-8")
        self.assertIn("元の不具合調査: `xddp/CR-1/01_requirements/req-assist/RCA-CR-1.md`", text)
        order = ["## 入力（DEF-CR-1.md）", "### 1. 不具合の概要", "### 2. 現象", "### 4. 発生条件・発生環境",
                 "## 報告（RCA-CR-1.md）", "### 1. 観測事実", "### 2. 期待する動作と今のコードの流れ",
                 "#### 2.1 期待する動作", "### 6. 確定した原因", "### 7. 横展開候補", "## 判断", "### D-2 期待する動作"]
        pos = [text.index(s) for s in order]
        self.assertEqual(pos, sorted(pos))
        self.assertIn("- 案: 案 D-2", text)
        self.assertIn("- 人の答え: 答え D-2（E-9）", text)
        for absent in ("### 3. 再現手順", "### 4. 仮説と検証の帳簿", "### 8. 対策の方向性", "D-1", "D-3"):
            self.assertNotIn(absent, text)
        self.assertEqual(text.count("（経緯: `xddp/CR-1/01_requirements/req-assist/RCA-CR-1-history.md`）"), 1)
        self.assertIn("`xddp/CR-1/01_requirements/req-assist/RCA-CR-1-flow.md`", text)
        self.assertIn("`xddp/CR-1/01_requirements/req-assist/refs/log.txt`", text)
        self.assertIn("xddp/CR-1/01_requirements/req-assist/trials/RCA-CR-1-T1-a.md", text)

    def test_exists_and_force(self):
        self.note()
        p = self.assist / "work" / "CR-1-investigation.md"
        p.write_text("old", encoding="utf-8")
        code, out = self.note()
        self.assertTrue(out["exists"])
        self.assertEqual(p.read_text(encoding="utf-8"), "old")
        self.note("--force")
        self.assertNotEqual(p.read_text(encoding="utf-8"), "old")

    def test_new_cr_exists(self):
        (self.ws / "xddp" / "CR-2").mkdir()
        code, out = self.note()
        self.assertTrue(out["new_cr_exists"])
        self.assertFalse((self.assist / "work" / "CR-1-investigation.md").exists())

    def test_new_cr_exists_with_exists(self):
        self.note()
        (self.ws / "xddp" / "CR-2").mkdir()
        code, out = self.note()
        self.assertTrue(out["new_cr_exists"] and out["exists"])

    def test_empty_rows(self):
        self.rca(dec=decisions(rows={"D-2": ("—", "", "")}, choice="仕様を変える（別の CR で）"))
        code, out = self.note()
        self.assertEqual(out["empty_rows"], ["D-2"])
        self.assertFalse(Path(out["file"]).exists())

    def test_missing_section(self):
        self.write("DEF-CR-1.md", DEF_TEXT.replace("## 4. 発生条件・発生環境", "## 4. 別の名前"))
        code, out = self.note()
        self.assertEqual(out["missing"], ["入力: 4. 発生条件・発生環境"])
        self.assertTrue(Path(out["file"]).exists())

    def test_definition_values_used(self):
        doc = json.loads(json.dumps(DEFECT))
        doc["stop_decision"]["handoff"].update(file="{CR}-handoff.md", source_label="元の調べ")
        self.write_kind("defect", doc)
        code, out = self.note()
        self.assertTrue(out["file"].endswith("CR-1-handoff.md"))
        self.assertIn("元の調べ: `", Path(out["file"]).read_text(encoding="utf-8"))

    def test_kind_none(self):
        self.set_mode("change")
        code, _ = self.note()
        self.assertEqual(code, 1)


# ---------------------------------------------------------------------------
# 不具合事例
# ---------------------------------------------------------------------------

def case_text(cr="CR-9", status="未完・保留", clues="`E_TIMEOUT`、`init_seq`", date="2026-11-01", drop=()):
    rows = {"ID": f"DC-{cr}", "状態": status, "手がかり": clues, "リポジトリ": "repo-a", "モジュール": "comm",
            "原因の型": "初期化の順序", "日付": date}
    body = "".join(f"| {k} | {v} |\n" for k, v in rows.items() if k not in drop)
    return f"# 不具合事例 DC-{cr}\n\n## メタデータ\n\n| 項目 | 値 |\n|---|---|\n{body}\n## 1. 症状\n\nx\n"


class CaseBase(Base):
    def setUp(self):
        super().setUp()
        self.set_mode("defect")
        self.config()
        self.docs = self.ws / "baseline_docs"
        self.docs.mkdir()

    def put_case(self, name, text):
        d = self.docs / "defect-cases"
        d.mkdir(exist_ok=True)
        (d / name).write_text(text, encoding="utf-8")


class TestCaseDefinition(Base):
    def test_info_case_keys(self):
        self.set_mode("defect")
        code, out = run(self.cr_args("info"))
        self.assertEqual(code, 0)
        self.assertTrue(out["CASE_FILE"].endswith("req-assist/DC-CR-1.md"))
        self.assertTrue(Path(out["CASE_TEMPLATE_FILE"]).is_file())

    def test_case_file_is_not_stray(self):
        self.set_mode("defect")
        self.write("DC-CR-1.md", "x")
        _, out = run(self.cr_args("info"))
        self.assertFalse(any("DC-CR-1.md" in w for w in out["WARNINGS"]), out["WARNINGS"])

    def test_case_is_optional(self):
        doc = json.loads(json.dumps(DEFECT))
        del doc["case"]
        self.write_kind("defect", doc)
        self.set_mode("defect")
        code, out = run(self.cr_args("info"))
        self.assertEqual(code, 0, out)
        self.assertIsNone(out["CASE_FILE"])
        self.assertIsNone(out["CASE_TEMPLATE_FILE"])

    def test_case_errors(self):
        for case, word in (("x", "定義.case"), ({"template": "templates/none.md", "file": "DC-{CR}.md"}, "case.template"),
                           ({"template": DEFECT["case"]["template"], "file": "a/b"}, "case.file"),
                           ({"template": DEFECT["case"]["template"]}, "case にキー `file`")):
            doc = json.loads(json.dumps(DEFECT))
            doc["case"] = case
            errs = mod.check_definition(doc, "defect")
            self.assertTrue(any(word in e for e in errs), (case, errs))

    def test_unknown_top_key(self):
        doc = json.loads(json.dumps(DEFECT))
        doc["other"] = 1
        self.assertTrue(any("`other`" in e for e in mod.check_definition(doc, "defect")))

    def test_case_agent_keys_subset(self):
        self.assertTrue(set(mod.CASE_AGENT_KEYS) <= set(mod.ASSIST_AGENT_KEYS))


class TestCaseSearch(CaseBase):
    def test_clues(self):
        clues = mod.extract_clues("> `{ガイド}` は見ない\n起動で「通信エラー」と `E_TIMEOUT` が出る。init_seq と ReadData と ABC と the\n")
        self.assertIn("通信エラー", clues)
        self.assertIn("E_TIMEOUT", clues)
        self.assertIn("init_seq", clues)
        self.assertIn("ReadData", clues)
        self.assertIn("ABC", clues)
        self.assertNotIn("the", clues)
        self.assertFalse(any("ガイド" in c for c in clues))

    def test_search(self):
        self.write("DEF-CR-1.md", "## 1. 現象\n\n起動直後に e_timeout が出る\n")
        self.write("refs/log.txt", "init_seq failed\n")
        self.put_case("DC-CR-9.md", case_text())
        self.put_case("DC-CR-8.md", case_text(cr="CR-8", clues="`OTHER_ERR`"))
        code, out = run(self.cr_args("case-search"))
        self.assertEqual(code, 0, out)
        self.assertEqual([c["id"] for c in out["candidates"]], ["DC-CR-9"])
        self.assertEqual(sorted(out["candidates"][0]["matched"]), ["E_TIMEOUT", "init_seq"])
        saved = json.loads(Path(out["file"]).read_text(encoding="utf-8"))
        self.assertEqual(saved["candidates"], out["candidates"])
        self.assertTrue(out["file"].endswith("req-assist/work/case-candidates.json"))

    def test_query(self):
        self.write("DEF-CR-1.md", "## 1. 現象\n\nx\n")
        self.put_case("DC-CR-8.md", case_text(cr="CR-8", clues="`OTHER_ERR`"))
        _, out = run(self.cr_args("case-search", "--query", "OTHER_ERR"))
        self.assertEqual([c["id"] for c in out["candidates"]], ["DC-CR-8"])

    def test_no_docs(self):
        shutil.rmtree(self.docs)
        self.write("DEF-CR-1.md", "x\n")
        code, out = run(self.cr_args("case-search"))
        self.assertEqual(code, 0)
        self.assertEqual(out["candidates"], [])
        self.assertTrue(any("{DOCS}" in w for w in out["warnings"]), out)


class TestCaseParams(CaseBase):
    def test_params(self):
        self.write("DEF-CR-1.md", "x")
        (self.cr / "05_architecture" / "repo-a").mkdir(parents=True)
        (self.cr / "05_architecture" / "repo-a" / "DSN-CR-1-approach-A.md").write_text("x", encoding="utf-8")
        (self.cr / "10_test-results" / "repo-a").mkdir(parents=True)
        (self.cr / "10_test-results" / "repo-a" / "TRS-CR-1-1.md").write_text("x", encoding="utf-8")
        code, out = run(self.cr_args("case-params", "--status", "完了", "--today", "2026-12-11"))
        self.assertEqual(code, 0, out)
        self.assertEqual(out["agent"], DEFECT["agent"])
        self.assertEqual(tuple(out["params"]), mod.CASE_AGENT_KEYS)
        p = out["params"]
        self.assertEqual(p["MODE"], "case")
        self.assertEqual(p["CASE_STATUS"], "完了")
        self.assertTrue(p["INPUT_FILE"].endswith("DEF-CR-1.md"))
        self.assertEqual(p["REPORT_FILE"], "")
        self.assertEqual(len(p["DSN_FILES"]), 1)
        self.assertEqual(len(p["TRS_FILES"]), 1)
        self.assertEqual(out["CASE_FILE"], p["CASE_FILE"])

    def test_not_done_has_no_dsn(self):
        (self.cr / "05_architecture" / "repo-a").mkdir(parents=True)
        (self.cr / "05_architecture" / "repo-a" / "DSN-CR-1.md").write_text("x", encoding="utf-8")
        _, out = run(self.cr_args("case-params", "--status", "未完・保留", "--today", "2026-12-11"))
        self.assertEqual(out["params"]["DSN_FILES"], [])
        _, out = run(self.cr_args("case-params", "--today", "2026-12-11"))
        self.assertEqual(out["params"]["CASE_STATUS"], "")

    def test_no_kind(self):
        self.set_mode("change")
        code, out = run(self.cr_args("case-params", "--today", "2026-12-11"))
        self.assertEqual(code, 0)
        self.assertIsNone(out["agent"])
        self.assertIsNone(out["CASE_FILE"])
        self.assertIsNone(out["params"])


class TestCasePromote(CaseBase):
    def test_promote_and_index(self):
        self.put_case("DC-CR-9.md", case_text(date="2026-10-01"))
        self.write("DC-CR-1.md", case_text(cr="CR-1", status="完了", date="2026-12-11"))
        code, out = run(self.cr_args("case-promote"))
        self.assertEqual(code, 0, out)
        self.assertTrue(out["promoted"])
        self.assertTrue((self.docs / "defect-cases" / "DC-CR-1.md").is_file())
        index = (self.docs / "defect-cases" / "index.md").read_text(encoding="utf-8")
        rows = [ln for ln in index.splitlines() if ln.startswith("| [DC-")]
        self.assertEqual(len(rows), 2)
        self.assertIn("DC-CR-1", rows[0])

    def test_missing_meta(self):
        self.write("DC-CR-1.md", case_text(cr="CR-1", drop=("原因の型",)))
        code, out = run(self.cr_args("case-promote"))
        self.assertEqual(code, 1)
        self.assertIn("行がありません: 原因の型", out["errors"])
        self.write("DC-CR-1.md", case_text(cr="CR-1", status=""))
        code, out = run(self.cr_args("case-promote"))
        self.assertEqual(code, 1)
        self.assertIn("値がありません: 状態", out["errors"])
        self.write("DC-CR-1.md", case_text(cr="CR-1", status="途中"))
        code, out = run(self.cr_args("case-promote"))
        self.assertEqual(code, 1)
        self.assertFalse((self.docs / "defect-cases").exists())

    def test_template_is_not_promotable(self):
        tpl = (mod.SKILL_DIR / DEFECT["case"]["template"]).read_text(encoding="utf-8")
        self.write("DC-CR-1.md", tpl)
        code, out = run(self.cr_args("case-promote"))
        self.assertEqual(code, 1)

    def test_no_case_file(self):
        code, out = run(self.cr_args("case-promote"))
        self.assertEqual(code, 1)

    def test_no_docs(self):
        shutil.rmtree(self.docs)
        self.write("DC-CR-1.md", case_text(cr="CR-1"))
        code, out = run(self.cr_args("case-promote"))
        self.assertEqual(code, 0)
        self.assertFalse(out["promoted"])
        self.assertFalse((self.ws / "baseline_docs").exists())
        self.assertTrue(out["warnings"])


REQ_TEMPLATE = mod.SKILLS_ROOT / "xddp-01-init" / "templates" / "01_req-template.md"


class TestReqSection(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)

    def sec(self, body=None, path=None, title="6. 制約条件"):
        if path is None:
            path = self.tmp / "REQ.md"
            path.write_text(body, encoding="utf-8")
        return run(["req-section", "--req-file", str(path), "--section", title])

    def test_template_as_is_is_empty(self):
        code, out = self.sec(path=REQ_TEMPLATE)
        self.assertEqual(code, 0)
        self.assertTrue(out["empty"])
        self.assertEqual(out["text"], "")
        self.assertEqual(out["warnings"], [])

    def test_text(self):
        body = ("# REQ\n\n## 6. 制約条件\n\n> 記入ガイド\n\n- 既存の通信手順は変えない\n\n"
                "### 対策の方向性\n\n- 初期化の順序を正す（`init` の前に設定を読む）\n- {未記入}\n\n---\n\n## 7. 未決事項\n\n- x\n")
        code, out = self.sec(body)
        self.assertEqual(code, 0)
        self.assertFalse(out["empty"])
        self.assertIn("既存の通信手順は変えない", out["text"])
        self.assertIn("### 対策の方向性", out["text"])
        self.assertIn("`init`", out["text"])
        self.assertNotIn("記入ガイド", out["text"])
        self.assertNotIn("{未記入}", out["text"])
        self.assertNotIn("---", out["text"])
        self.assertNotIn("未決事項", out["text"])

    def test_none_only(self):
        _, out = self.sec("## 6. 制約条件\n\nなし\n\n## 7. 未決事項\n")
        self.assertTrue(out["empty"])
        _, out = self.sec("## 6. 制約条件\n\n- なし\n### 対策の方向性\n- {方向性}\n")
        self.assertTrue(out["empty"])

    def test_placeholder_in_sentence_is_kept(self):
        _, out = self.sec("## 6. 制約条件\n\n- 値は {上限} を超えない\n")
        self.assertFalse(out["empty"])

    def test_missing(self):
        code, out = self.sec(path=self.tmp / "none.md")
        self.assertEqual(code, 0)
        self.assertTrue(out["empty"])
        self.assertTrue(any("REQ がありません" in w for w in out["warnings"]))
        code, out = self.sec("## 5. 何か\n\n- x\n")
        self.assertEqual(code, 0)
        self.assertTrue(out["empty"])
        self.assertEqual(out["warnings"], ["節がありません: 6. 制約条件"])

    def test_usage_error(self):
        with self.assertRaises(SystemExit) as cm, redirect_stdout(io.StringIO()), \
                mock.patch("sys.stderr", io.StringIO()):
            mod.build_parser().parse_args(["req-section", "--req-file", "x"])
        self.assertEqual(cm.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
