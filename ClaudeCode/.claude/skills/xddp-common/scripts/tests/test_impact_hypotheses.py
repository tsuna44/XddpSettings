import io
import json
import re
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent
SKILLS = SCRIPTS.parent.parent
sys.path.insert(0, str(SCRIPTS))

import artifact_lint  # noqa: E402
import cochange_knowledge as ck  # noqa: E402
import docs_layout as layout  # noqa: E402
import impact_hypotheses as mod  # noqa: E402

SPECOUT = SKILLS / "xddp-04-specout"
HYP_TEMPLATE = SPECOUT / "templates" / "04_specout-hypotheses-template.md"
SPO_TEMPLATE = SPECOUT / "templates" / "04_specout-summary-template.md"
FIELDTRACE = SPECOUT / "scripts" / "specout_fieldtrace.py"
FIELDTRACE_FIXTURES = SPECOUT / "scripts" / "tests" / "fixtures" / "fieldtrace"


def fact(fid="F-001", kind="データ", target="`src/a/s.h::S::f`", tk="型のフィールド", change="追加",
         content="S に f が加わる", crs="CR-1-SP-001-001.001") -> str:
    return f"| {fid} | {kind} | {target} | {tk} | {change} | {content} | {crs} |"


def hyp(hid="H-001", fid="F-001", user="`src/b/dump.c::dump_s`", stmt="S を書き出す", origin="コード",
        verdict="関係あり", evidence="src/b/dump.c:10 で S の全フィールドを書き出す") -> str:
    return f"| {hid} | {fid} | {user} | {stmt} | {origin} | {verdict} | {evidence} |"


def table(columns, rows):
    return ["| " + " | ".join(columns) + " |", "|" + "---|" * len(columns), *rows]


def hyp_text(facts=(), hyps=(), nohyps=()) -> str:
    lines = ["# 影響仮説 — CR-1 / repo-a", "", mod.HEADING_FACTS, *table(mod.FACT_COLUMNS, facts), "",
             mod.HEADING_HYPOTHESES, *table(mod.HYPOTHESIS_COLUMNS, hyps), "",
             mod.HEADING_NO_HYPOTHESIS, *table(mod.NO_HYPOTHESIS_COLUMNS, nohyps), ""]
    return "\n".join(lines)


def knowledge_row(cc_id="CC-001", target="`src/a/s.h::S`", kind="データ", cochange="`src/b/dump.c::dump_s`"):
    return f"| {cc_id} | {target} | {kind} | {cochange} | 理由 | テストで発見 | 1 | 出典 | 2026-11-02 |"


def run_main(argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        try:
            code = mod.main(argv)
        except SystemExit as e:
            code = e.code
    return code, out.getvalue(), err.getvalue()


class _Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.hyp = self.root / "SPO-CR-1-hypotheses.md"
        self.ledger = self.root / "documented-files.md"
        self.know = self.root / "know"
        self.know.mkdir()
        self.out = self.root / "check.json"

    def tearDown(self):
        self.tmp.cleanup()

    def write_hyp(self, **kw):
        self.hyp.write_text(hyp_text(**kw), encoding="utf-8")

    def write_ledger(self, files):
        rows = [f"| {f} | m | src | 下調べ | x |" for f in files]
        self.ledger.write_text("\n".join(["# 台帳", "", "| ファイルパス | モジュール | モジュールディレクトリ | 工程 | 関係する振る舞い（CRS） |",
                                          "|---|---|---|---|---|", *rows, ""]), encoding="utf-8")

    def write_knowledge(self, rows):
        p = self.know / layout.COCHANGE_DIR / "src" / "a.md"
        p.parent.mkdir(parents=True, exist_ok=True)
        lines = [ck.KNOWLEDGE_TITLE.format(repo="repo-a", module="src/a"), "",
                 "| " + " | ".join(ck.RELATION_COLUMNS) + " |", "|" + "---|" * len(ck.RELATION_COLUMNS), *rows, ""]
        p.write_text("\n".join(lines), encoding="utf-8")

    def check(self, *extra):
        code, out, err = run_main(["check", "--hypotheses", str(self.hyp), "--ledger", str(self.ledger),
                                   "--know-dir", str(self.know), "--out", str(self.out), *extra])
        return code, (json.loads(out) if out.strip() else None), err


# ---------------------------------------------------------------------------
# H1: ひな形と定数
# ---------------------------------------------------------------------------

class TemplateTest(_Base):
    def test_headings_and_columns_equal_constants(self):
        lines = HYP_TEMPLATE.read_text(encoding="utf-8").splitlines()
        self.assertTrue(lines[0].startswith(mod.HEADING_TITLE_PREFIX))
        headings = [ln for ln in lines if ln.startswith("## ")]
        self.assertEqual(tuple(headings), mod.SECTION_HEADINGS)
        tables = [tuple(ck.split_row(ln)) for ln in lines if ln.startswith("|") and not ln.startswith("|---")]
        self.assertEqual(tables, [mod.FACT_COLUMNS, mod.HYPOTHESIS_COLUMNS, mod.NO_HYPOTHESIS_COLUMNS])

    def test_vocab_notes_equal_constants(self):
        text = HYP_TEMPLATE.read_text(encoding="utf-8")
        m = re.search(r"対象の種別: ([^。]+)。", text)
        self.assertEqual(tuple(m.group(1).split("／")), mod.TARGET_KINDS)
        m = re.search(r"変わり方: ([^。]+)。", text)
        self.assertEqual(tuple(m.group(1).split("／")), mod.CHANGES)
        m = re.search(r"判定: ([^。]+)。", text)
        self.assertEqual(tuple(m.group(1).split("／")), mod.VERDICTS)
        self.assertIn(mod.HUMAN_JUDGEMENT_PREFIX, text)

    def test_template_itself_loads_empty(self):
        data = mod.load_hypotheses(HYP_TEMPLATE)
        self.assertEqual(data, {"facts": [], "hypotheses": [], "no_hypothesis_facts": []})

    def test_origin_examples_load(self):
        text = HYP_TEMPLATE.read_text(encoding="utf-8")
        m = re.search(r"由来の書き方の例（[^）]*）: (.+)$", text, re.M)
        examples = m.group(1).strip()
        cats = {mod.origin_category(o) for o in mod.split_origins(examples)}
        self.assertEqual(cats, set(mod.ORIGIN_CATEGORIES))
        filled = (text.replace("|---|---|---|---|---|---|---|\n\n## 使う側の仮説",
                               "|---|---|---|---|---|---|---|\n" + fact() + "\n\n## 使う側の仮説", 1)
                  .replace("|---|---|---|---|---|---|---|\n\n## 使う側の仮説を立てなかった事実",
                           "|---|---|---|---|---|---|---|\n" + hyp(origin=examples) + "\n\n## 使う側の仮説を立てなかった事実"))
        self.hyp.write_text(filled, encoding="utf-8")
        data = mod.load_hypotheses(self.hyp)
        self.assertEqual(len(data["hypotheses"]), 1)
        h = data["hypotheses"][0]
        self.assertEqual(h["origins"], mod.split_origins(examples))
        self.assertEqual(h["cc_ids"], ["CC-012"])

    def test_kinds_imported_from_cochange_knowledge(self):
        self.assertIs(mod.KINDS, ck.KINDS)


# ---------------------------------------------------------------------------
# load_hypotheses
# ---------------------------------------------------------------------------

class LoadTest(_Base):
    def test_rows_origins_cc_ids_and_lines(self):
        self.write_hyp(facts=[fact(), fact("F-002", "状態", "`src/c/st.c::g_ctx::mode`", "変数のフィールド", "変更")],
                       hyps=[hyp(origin="知見 CC-001、CRS CR-1-SP-001-001.001、知見 CC-003、知見 CC-001"),
                             hyp("H-002", "F-002", "`src/c/`", verdict="未確認", origin="ユースケース 運転開始"),
                             hyp("H-003", "F-002", "ほか 25 箇所（g_ctx.mode の参照を Grep）", verdict="確認できず")],
                       nohyps=[])
        data = mod.load_hypotheses(self.hyp)
        f1, f2 = data["facts"]
        self.assertEqual((f1["target"], f1["target_kind"], f1["sps"]), ("src/a/s.h::S::f", "型のフィールド",
                                                                        ["CR-1-SP-001-001.001"]))
        self.assertEqual(f2["kind"], "状態")
        h1, h2, h3 = data["hypotheses"]
        self.assertEqual(h1["origins"], ["知見 CC-001", "CRS CR-1-SP-001-001.001", "知見 CC-003", "知見 CC-001"])
        self.assertEqual(h1["cc_ids"], ["CC-001", "CC-003"])
        self.assertEqual((h1["user"], h1["file"]), ("src/b/dump.c::dump_s", str(self.hyp)))
        lines = self.hyp.read_text(encoding="utf-8").splitlines()
        self.assertTrue(lines[h1["line"] - 1].startswith("| H-001 |"))
        self.assertTrue(h2["user_is_dir"])
        self.assertTrue(h3["user_is_rest"])
        self.assertEqual(h2["cc_ids"], [])

    def test_escaped_pipe(self):
        self.write_hyp(facts=[fact(content="a \\| b")], hyps=[hyp()])
        self.assertEqual(mod.load_hypotheses(self.hyp)["facts"][0]["content"], "a | b")

    def test_format_errors_exit_1(self):
        cases = {
            "種類": dict(facts=[fact(kind="データ形式")]),
            "対象の種別が語彙": dict(facts=[fact(tk="構造体")]),
            "変わり方": dict(facts=[fact(change="改名")]),
            "判定": dict(facts=[fact()], hyps=[hyp(verdict="多分")]),
            "由来が語彙": dict(facts=[fact()], hyps=[hyp(origin="勘")]),
            "重なる": dict(facts=[fact(), fact()]),
            "仮説ID が": dict(facts=[fact()], hyps=[hyp(hid="H1")]),
            "に無い": dict(facts=[fact()], hyps=[hyp(fid="F-009")]),
            "バッククォート": dict(facts=[fact(target="src/a/s.h::S::f")]),
            "使う側": dict(facts=[fact()], hyps=[hyp(user="`src/b/dump.c::dump s`")]),
            # 対象の種別とキーの要素の数
            "型のフィールド のキー": dict(facts=[fact(target="`src/a/s.h::S`")]),
            "変数のフィールド のキー": dict(facts=[fact(target="`src/a/v.c::g::a::b`", tk="変数のフィールド")]),
            "変数 のキー": dict(facts=[fact(target="`src/a/v.c::g::a`", tk="変数")]),
            "定数 のキー": dict(facts=[fact(target="`src/a/v.h`", tk="定数")]),
            "ファイル のキー": dict(facts=[fact(target="`src/a/v.h::X`", tk="ファイル")]),
            "関数 のキー": dict(facts=[fact(target="`src/a/v.c`", tk="関数")]),
        }
        for needle, kw in cases.items():
            with self.subTest(needle=needle):
                self.write_hyp(**kw)
                code, out, err = self.check()
                self.assertEqual(code, 1, err)
                self.assertIsNone(out)
                self.assertIn(needle, err)
                self.assertRegex(err.splitlines()[0], r"^.+\t\d+\t.+$")
        self.assertFalse(self.out.exists())

    def test_element_counts_accepted(self):
        self.write_hyp(facts=[fact("F-001", target="`src/a/s.h::Outer::Inner::f`"),
                              fact("F-002", target="`src/a/v.c::g::a`", tk="変数のフィールド"),
                              fact("F-003", target="`src/a/v.c::g`", tk="変数"),
                              fact("F-004", target="`src/a/v.h`", tk="ファイル"),
                              fact("F-005", target="`src/a/c.py::C::m`", tk="関数"),
                              fact("F-006", target="`src/a/v.h::X`", tk="その他")])
        self.assertEqual(len(mod.load_hypotheses(self.hyp)["facts"]), 6)

    def test_wrong_columns_and_missing_heading(self):
        self.hyp.write_text(hyp_text().replace("| 内容 |", "| 説明 |"), encoding="utf-8")
        with self.assertRaises(mod.HypothesesFormatError) as cm:
            mod.load_hypotheses(self.hyp)
        self.assertIn("列が違う", str(cm.exception))
        self.hyp.write_text(hyp_text().replace(mod.HEADING_NO_HYPOTHESIS, "## 別の節"), encoding="utf-8")
        with self.assertRaises(mod.HypothesesFormatError) as cm:
            mod.load_hypotheses(self.hyp)
        self.assertIn("見出し", str(cm.exception))


# ---------------------------------------------------------------------------
# check
# ---------------------------------------------------------------------------

class CheckTest(_Base):
    def test_clean_exit_0_and_counts(self):
        self.write_ledger(["src/b/dump.c"])
        self.write_hyp(facts=[fact(), fact("F-002", "単位", "`src/c/sp.c::g_speed`", "変数", "変更")],
                       hyps=[hyp(origin="コード、CRS CR-1-SP-001-001.001")], nohyps=["| F-002 | 参照が無い（Grep g_speed） |"])
        code, res, err = self.check()
        self.assertEqual(code, 0, err)
        self.assertTrue(res["ok"])
        self.assertEqual(json.loads(self.out.read_text(encoding="utf-8")), res)
        c = res["counts"]
        self.assertEqual((c["facts"], c["facts_by_kind"]["データ"], c["facts_by_kind"]["単位"], c["hypotheses"]),
                         (2, 1, 1, 1))
        self.assertEqual(c["by_origin"]["コード"]["関係あり"], 1)
        self.assertEqual(c["by_origin"]["CRS"]["関係あり"], 1)
        self.assertEqual(set(res["shortages"]), set(mod.SHORTAGE_KINDS))
        self.assertFalse(res["knowledge_checked"])
        self.assertEqual(res["related_undocumented"], [])

    def test_shortages_exit_3(self):
        self.write_ledger([])
        self.write_hyp(facts=[fact(), fact("F-002", "状態", "`src/c/st.c::Mode`", "型", "変更")],
                       hyps=[hyp(verdict="未確認"),
                             hyp("H-002", user="`src/b/`", verdict="関係あり"),
                             hyp("H-003", user="`src/b/x.c::y`", origin="人が追加", verdict="関係なし",
                                 evidence="y は S を使わない"),
                             hyp("H-004", user="`src/b/z.c::w`", origin="人が追加", verdict="関係なし",
                                 evidence="人の判断: 不要（2026-11-21）"),
                             hyp("H-005", user="`src/b/q.c::r`", verdict=""),
                             hyp("H-006", user="`src/d/`", origin="人が追加", verdict="関係あり",
                                 evidence="人の判断: ディレクトリ全体が関係する（2026-11-29）")])
        code, res, _e = self.check()
        self.assertEqual(code, 3)
        self.assertTrue(self.out.exists())
        sh = res["shortages"]
        self.assertEqual([x["hypothesis_id"] for x in sh["unverified"]], ["H-001", "H-005"])
        self.assertEqual([x["hypothesis_id"] for x in sh["related_not_located"]], ["H-002"])
        self.assertEqual([x["hypothesis_id"] for x in sh["human_rejected"]], ["H-003"])
        self.assertEqual([x["fact_id"] for x in sh["facts_uncovered"]], ["F-002"])
        self.assertEqual(res["shortage_counts"]["unverified"], 2)
        self.assertEqual(res["related_undocumented"], [])   # ディレクトリは資料の判定をしない

    def test_related_undocumented_is_report_only(self):
        self.write_ledger(["src/other.c"])
        self.write_hyp(facts=[fact()], hyps=[hyp()])
        code, res, _e = self.check()
        self.assertEqual(code, 0)
        self.assertEqual(res["related_undocumented"],
                         [{"hypothesis_id": "H-001", "user": "src/b/dump.c::dump_s", "file": "src/b/dump.c"}])

    def test_knowledge_missing_by_match_rules(self):
        self.write_ledger(["src/b/dump.c"])
        self.write_knowledge([knowledge_row("CC-001", "`src/a/s.h::S`"),            # 先頭の一致で当たる
                              knowledge_row("CC-002", "`src/a/s.h::S::f`", cochange="`src/b/e.c::enc`"),
                              knowledge_row("CC-003", "`src/a/s.h::S`", kind="単位"),  # 種類が違う
                              knowledge_row("CC-004", "`src/a/s.h::S::g`")])           # 別のフィールド
        self.write_hyp(facts=[fact()], hyps=[hyp(origin="知見 CC-001")])
        code, res, _e = self.check()
        self.assertEqual(code, 3)
        self.assertTrue(res["knowledge_checked"])
        self.assertEqual([(x["fact_id"], x["cc_id"], x["cochange"]) for x in res["shortages"]["knowledge_missing"]],
                         [("F-001", "CC-002", "src/b/e.c::enc")])

    def test_knowledge_mismatch(self):
        self.write_ledger(["src/b/dump.c"])
        self.write_knowledge([knowledge_row("CC-001", "`src/a/s.h::S`", cochange="`src/b/dump.c::dump_s`")])
        self.write_hyp(facts=[fact()],
                       hyps=[hyp(origin="知見 CC-001"),
                             hyp("H-002", user="`src/b/dump.c`", origin="知見 CC-001"),
                             hyp("H-003", user="`src/b/dump.c::dump_s`", origin="知見 CC-077")])
        code, res, _e = self.check()
        self.assertEqual(code, 3)
        mm = res["shortages"]["knowledge_mismatch"]
        self.assertEqual([(x["hypothesis_id"], x["cc_id"]) for x in mm], [("H-002", "CC-001"), ("H-003", "CC-077")])
        self.assertEqual(res["shortages"]["knowledge_missing"], [])

    def test_knowledge_format_error_exit_1(self):
        self.write_knowledge([knowledge_row(kind="データ形式")])
        self.write_hyp(facts=[fact()], hyps=[hyp()])
        code, _r, err = self.check()
        self.assertEqual(code, 1)
        self.assertIn("種類", err)

    def test_fieldtrace_missing(self):
        self.write_ledger(["src/b/dump.c"])
        cand = self.root / "cochange-candidates.json"
        cand.write_text(json.dumps({"candidates": [
            {"key": "src/b/dump.c::dump_s", "treatment": "required"},
            {"key": "src/b/conv.c::to_m", "treatment": "required"},
            {"key": "src/b/far.c::f", "treatment": "name-only-far"}]}), encoding="utf-8")
        self.write_hyp(facts=[fact()], hyps=[hyp(origin="写しの追跡")])
        code, res, _e = self.check("--cochange-candidates", str(cand))
        self.assertEqual(code, 3)
        self.assertTrue(res["fieldtrace_checked"])
        self.assertEqual(res["shortages"]["fieldtrace_missing"], [{"key": "src/b/conv.c::to_m"}])

    def _cand_file(self, engine="slice"):
        cand = self.root / "cochange-candidates.json"
        cand.write_text(json.dumps({"engine": engine, "candidates": [
            {"key": "src/b/dump.c::dump_s", "treatment": "required"}]}), encoding="utf-8")
        return cand

    def test_fieldtrace_fallback_written(self):
        self.write_ledger(["src/b/dump.c"])
        self.write_hyp(facts=[fact()], hyps=[hyp()])
        cand = self._cand_file(engine="rule")
        code, res, err = self.check("--cochange-candidates", str(cand), "--fieldtrace-fallback-from", "/bad/python",
                                    "--fieldtrace-fallback-to", "/usr/bin/python3")
        self.assertEqual(code, 0, err)
        self.assertEqual(res["fieldtrace_fallback"],
                         {"configured": "/bad/python", "used": "/usr/bin/python3", "engine": "rule"})
        self.assertFalse(res["fieldtrace_unavailable"])
        code, res, err = self.check("--cochange-candidates", str(cand))
        self.assertEqual(code, 0, err)
        self.assertIsNone(res["fieldtrace_fallback"])

    def test_fieldtrace_unavailable_written(self):
        self.write_ledger(["src/b/dump.c"])
        self.write_hyp(facts=[fact()], hyps=[hyp()])
        code, res, err = self.check("--fieldtrace-unavailable")
        self.assertEqual(code, 0, err)
        self.assertTrue(res["fieldtrace_unavailable"])
        self.assertIsNone(res["fieldtrace_fallback"])
        self.assertFalse(res["fieldtrace_checked"])

    def test_fieldtrace_flag_misuse_exit_2(self):
        self.write_ledger(["src/b/dump.c"])
        self.write_hyp(facts=[fact()], hyps=[hyp()])
        cand = self._cand_file()
        cases = {
            "from-only": ("--cochange-candidates", str(cand), "--fieldtrace-fallback-from", "/bad"),
            "to-only": ("--cochange-candidates", str(cand), "--fieldtrace-fallback-to", "/usr/bin/python3"),
            "no-candidates": ("--fieldtrace-fallback-from", "/bad", "--fieldtrace-fallback-to", "/usr/bin/python3"),
            "unavailable-with-candidates": ("--cochange-candidates", str(cand), "--fieldtrace-unavailable"),
            "unavailable-with-fallback": ("--fieldtrace-unavailable", "--fieldtrace-fallback-from", "/bad",
                                          "--fieldtrace-fallback-to", "/usr/bin/python3"),
        }
        for name, extra in cases.items():
            with self.subTest(case=name):
                code, _r, _e = self.check(*extra)
                self.assertEqual(code, 2)

    def test_metrics_append_then_replace(self):
        self.write_ledger(["src/b/dump.c"])
        self.write_hyp(facts=[fact()], hyps=[hyp()])
        metrics = self.root / "metrics.jsonl"
        metrics.write_text(json.dumps({"event": "other"}) + "\n"
                           + json.dumps({"event": mod.METRICS_EVENT, "cr": "CR-1", "repo": "repo-b"}) + "\n",
                           encoding="utf-8")
        args = ("--metrics", str(metrics), "--repo", "repo-a", "--cr", "CR-1", "--today", "2026-11-21")
        self.check(*args)
        self.assertEqual(len(metrics.read_text(encoding="utf-8").splitlines()), 3)
        self.write_hyp(facts=[fact()], hyps=[hyp(verdict="未確認")])
        self.check(*args)
        lines = [json.loads(ln) for ln in metrics.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(lines), 3)
        self.assertEqual(lines[0], {"event": "other"})
        mine = [ln for ln in lines if ln.get("repo") == "repo-a"]
        self.assertEqual(len(mine), 1)
        self.assertEqual(mine[0]["shortage_counts"]["unverified"], 1)
        self.assertEqual((mine[0]["date"], mine[0]["related_undocumented_count"]), ("2026-11-21", 0))
        self.assertIn("counts", mine[0])

    def test_metrics_requires_repo_cr_today(self):
        self.write_hyp(facts=[fact()], hyps=[hyp()])
        code, _r, _e = self.check("--metrics", str(self.root / "m.jsonl"))
        self.assertEqual(code, 2)


class ShortageContractTest(_Base):
    """check.json の不足（書く側 run_check）→ 下調べのエージェント（読む側 impact-hypotheses.md）の組。"""

    def _all_shortages(self):
        self.write_ledger([])
        self.write_knowledge([knowledge_row("CC-001", "`src/a/s.h::S`", cochange="`src/b/dump.c::dump_s`"),
                              knowledge_row("CC-002", "`src/a/s.h::S::f`", cochange="`src/b/e.c::enc`")])
        cand = self.root / "cochange-candidates.json"
        cand.write_text(json.dumps({"candidates": [{"key": "src/b/conv.c::to_m", "treatment": "required"}]}),
                        encoding="utf-8")
        self.write_hyp(facts=[fact(), fact("F-002", "状態", "`src/c/st.c::Mode`", "型", "変更")],
                       hyps=[hyp(verdict="未確認"),
                             hyp("H-002", user="`src/b/`", verdict="関係あり"),
                             hyp("H-003", user="`src/b/x.c::y`", origin="人が追加", verdict="関係なし",
                                 evidence="y は S を使わない"),
                             hyp("H-004", user="`src/b/dump.c`", origin="知見 CC-001"),
                             hyp("H-005", user="`src/b/dump.c::dump_s`", origin="知見 CC-077")])
        code, res, err = self.check("--cochange-candidates", str(cand))
        self.assertEqual(code, 3, err)
        return res["shortages"]

    def test_writer_keys_match_fields(self):
        sh = self._all_shortages()
        self.assertEqual(set(mod.SHORTAGE_FIELDS), set(mod.SHORTAGE_KINDS))
        for kind in mod.SHORTAGE_KINDS:
            with self.subTest(kind=kind):
                self.assertTrue(sh[kind], f"見本で {kind} が出ていない")
                for item in sh[kind]:
                    self.assertEqual(tuple(item), mod.SHORTAGE_FIELDS[kind])
        reasons = {x["hypothesis_id"]: x["reason"] for x in sh["knowledge_mismatch"]}
        self.assertEqual(reasons, {"H-004": mod.MISMATCH_REASON_USER_DIFFERS,
                                   "H-005": mod.MISMATCH_REASON_NOT_IN_KNOWLEDGE})

    def test_reader_keys_subset(self):
        self.assertEqual(set(mod.SHORTAGE_READER_KEYS), set(mod.SHORTAGE_KINDS))
        for kind, keys in mod.SHORTAGE_READER_KEYS.items():
            with self.subTest(kind=kind):
                self.assertLessEqual(set(keys), set(mod.SHORTAGE_FIELDS[kind]))

    def test_reader_doc_mentions_kinds_keys_reasons(self):
        text = (SPECOUT / "impact-hypotheses.md").read_text(encoding="utf-8")
        start = text.index("## PRELIM_MODE: hypotheses の手順")
        nxt = text.find("\n## ", start + 1)
        sec = text[start:nxt if nxt >= 0 else len(text)]
        for kind, keys in mod.SHORTAGE_READER_KEYS.items():
            with self.subTest(kind=kind):
                self.assertIn(f"`{kind}`", sec)
                for k in keys:
                    self.assertIn(f"`{k}`", sec)
        self.assertIn(mod.MISMATCH_REASON_USER_DIFFERS, sec)
        self.assertIn(mod.MISMATCH_REASON_NOT_IN_KNOWLEDGE, sec)


# ---------------------------------------------------------------------------
# H4: 提示の本文（--digest-out）
# ---------------------------------------------------------------------------

class DigestTest(_Base):
    def test_limits_order_and_counts(self):
        self.write_ledger([])
        hyps = [hyp(f"H-{i:03d}", user=f"`src/u{i}.c::f`", verdict="確認できず", evidence=f"理由{i}")
                for i in range(1, 13)]
        hyps += [hyp("H-101", user="`src/k.c::f`", origin="知見 CC-001", verdict="関係なし", evidence="k は S を使わない"),
                 hyp("H-102", user="`src/c.c::f`", origin="コード", verdict="関係なし", evidence="c は S を使わない"),
                 hyp("H-103", user="`src/r.c::f`", verdict="関係あり")]
        self.write_hyp(facts=[fact()], hyps=hyps)
        digest = self.root / "digest.md"
        code, _r, _e = self.check("--digest-out", str(digest))
        self.assertEqual(code, 0)
        lines = digest.read_text(encoding="utf-8").splitlines()
        self.assertEqual(lines[0], "変わる事実 1 件（データ 1）／使う側の仮説 15 件（関係あり 1・関係なし 2・確認できず 12・未確認 0）"
                                   "／仮説を立てなかった事実 0 件")
        self.assertEqual(lines[1], "確認できず（12 件）:")
        shown = [ln for ln in lines[2:2 + mod.DIGEST_MAX_ROWS]]
        self.assertTrue(shown[0].startswith("- H-001 `src/u1.c::f`"))
        self.assertTrue(shown[-1].startswith("- H-010 "))
        self.assertEqual(lines[2 + mod.DIGEST_MAX_ROWS], f"- ほか 2 件（全量: {self.hyp}）")
        text = "\n".join(lines)
        self.assertIn("由来が 知見・写しの追跡・人が追加 で 関係なし（1 件）:\n- H-101 ", text)
        self.assertNotIn("H-102", text)
        self.assertIn("関係ありで資料の無い使う側（1 件）:\n- H-103 `src/r.c::f`（src/r.c）", text)
        self.assertEqual(lines[-1], "残った不足: なし")

    def test_remaining_shortages_line(self):
        self.write_hyp(facts=[fact(), fact("F-002")], hyps=[hyp(verdict="未確認")])
        digest = self.root / "digest.md"
        self.check("--digest-out", str(digest))
        self.assertEqual(digest.read_text(encoding="utf-8").splitlines()[-1],
                         f"残った不足: 未確認 1 件、仮説の無い事実 1 件（一覧: {self.out}）")


# ---------------------------------------------------------------------------
# elements・H2（elements → specout_fieldtrace candidates --stage specout）
# ---------------------------------------------------------------------------

class ElementsTest(_Base):
    def elements(self):
        el = self.root / "elements.json"
        code, out, err = run_main(["elements", "--hypotheses", str(self.hyp), "--repo", "r", "--cr", "CR-1",
                                   "--out", str(el)])
        self.assertEqual(code, 0, err)
        return json.loads(out), json.loads(el.read_text(encoding="utf-8"))

    def test_conversion(self):
        self.write_hyp(facts=[
            fact("F-001", target="`src/a/s.h::S::f`", change="追加", crs="CR-1-SP-001-001.002、CR-1-SP-002-001.001"),
            fact("F-002", target="`src/a/s.h::S::g`", change="変更"),
            fact("F-003", target="`src/a/s.h::T`", tk="型", change="変更"),
            fact("F-004", target="`src/a/s.h::U`", tk="型", change="追加"),
            fact("F-005", target="`src/a/v.c::g_ctx::mode`", tk="変数のフィールド", change="削除"),
            fact("F-006", target="`src/a/v.c::g_speed`", tk="変数", change="変更"),
            fact("F-007", kind="状態", target="`src/a/s.h::S::h`", change="追加"),
        ])
        out, data = self.elements()
        self.assertEqual(out, {"ok": True, "element_count": 4})
        got = [(e["fact_id"], e["file"], e["symbol"], e["kind"], e["change"]) for e in data["elements"]]
        self.assertEqual(got, [("F-001", "src/a/s.h", "S::f", "データ構造", "追加"),
                               ("F-002", "src/a/s.h", "S::g", "データ構造", "シグネチャ"),
                               ("F-003", "src/a/s.h", "T", "データ構造", "シグネチャ"),
                               ("F-005", "src/a/v.c", "g_ctx.mode", "変数", "削除")])
        e1 = data["elements"][0]
        self.assertEqual((e1["repo"], e1["batch_name"], e1["sp"]), ("r", "SPO-CR-1.md", "CR-1-SP-001-001.002"))
        self.assertEqual((data["cr"], data["repo"]), ("CR-1", "r"))

    def test_zero_elements_written(self):
        self.write_hyp(facts=[fact(kind="単位", tk="変数", target="`src/a/v.c::g`")])
        out, data = self.elements()
        self.assertEqual((out["element_count"], data["elements"]), (0, []))

    def test_elements_to_fieldtrace_specout_stage(self):
        self.write_hyp(facts=[fact(target="`types.h::S::e`")])
        _o, _d = self.elements()
        out_dir = self.root / "hw"
        r = subprocess.run([sys.executable, str(FIELDTRACE), "candidates", "--stage", "specout",
                            "--elements-file", str(self.root / "elements.json"), "--repo", "r",
                            "--repo-path", str(FIELDTRACE_FIXTURES / "c"), "--cr", "CR-1", "--engine", "rule",
                            "--out-dir", str(out_dir), "--human-out", str(out_dir / "cochange-candidates.md")],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["target_elements"], ["S::e"])
        cands = json.loads((out_dir / "cochange-candidates.json").read_text(encoding="utf-8"))
        required = {c["key"] for c in cands["candidates"] if c["treatment"] == "required"}
        self.assertTrue({"conv.c::to_msg", "conv.c::dump"} <= required, required)
        self.assertTrue((out_dir / "cochange-digest-SPO-CR-1.md").is_file())
        # 候補の JSON をそのまま check に渡せる
        self.write_hyp(facts=[fact(target="`types.h::S::e`")],
                       hyps=[hyp(user="`conv.c::to_msg`", origin="写しの追跡")])
        code, res, _e = self.check("--cochange-candidates", str(out_dir / "cochange-candidates.json"))
        self.assertEqual(code, 3)
        missing = {x["key"] for x in res["shortages"]["fieldtrace_missing"]}
        self.assertEqual(missing, required - {"conv.c::to_msg"})


# ---------------------------------------------------------------------------
# spo-section・H3（spo-section → assemble-spo の差し込み → artifact_lint S6）
# ---------------------------------------------------------------------------

class SpoSectionTest(_Base):
    def section(self, check_json=None):
        sec = self.root / "spo-section.md"
        argv = ["spo-section", "--hypotheses", str(self.hyp), "--ledger", str(self.ledger), "--out", str(sec)]
        if check_json:
            argv += ["--check-json", str(check_json)]
        code, out, err = run_main(argv)
        self.assertEqual(code, 0, err)
        return sec.read_text(encoding="utf-8")

    def test_missing_file(self):
        self.assertEqual(self.section(), mod.NO_HYPOTHESES_LINE + "\n")

    def test_limit_order_and_warning(self):
        self.write_ledger(["src/doc.c"])
        hyps = [hyp(f"H-{i:03d}", user=f"`src/doc.c::f{i}`", verdict="関係あり") for i in range(1, 21)]
        hyps += [hyp(f"H-{i:03d}", user=f"`src/u{i}.c::f`", verdict="確認できず") for i in range(21, 31)]
        hyps += [hyp("H-031", user="`src/nodoc.c::f`", verdict="関係あり"),
                 hyp("H-032", user="`src/n.c::f`", verdict="関係なし", evidence="n は S を使わない")]
        self.write_hyp(facts=[fact()], hyps=hyps)
        check = self.root / "check.json"
        check.write_text(json.dumps({"shortage_counts": {"knowledge_missing": 2, "unverified": 0}}), encoding="utf-8")
        text = self.section(check)
        lines = text.splitlines()
        self.assertEqual(lines[0], "⚠️ 機械検査で残った不足: 知見の漏れ 2 件（全量: `SPO-CR-1-hypotheses.md`）")
        rows = [ln for ln in lines if ln.startswith("| H-")]
        self.assertEqual(len(rows), mod.SPO_MAX_ROWS)
        self.assertTrue(rows[0].startswith("| H-031 |"))
        self.assertIn("| なし |", rows[0])
        self.assertTrue(rows[1].startswith("| H-021 |"))
        self.assertTrue(rows[11].startswith("| H-001 |"))
        self.assertIn("| あり |", rows[11])
        self.assertNotIn("H-032", text)
        self.assertIn("表に載せなかった 関係あり・確認できず 1 件。", lines[-1])
        self.assertIn("関係なし 1", lines[-1])

    def test_fieldtrace_notes(self):
        self.write_ledger([])
        self.write_hyp(facts=[fact()], hyps=[hyp()])
        check = self.root / "check.json"
        cases = {
            "slice": ({"fieldtrace_fallback": {"configured": "/bad", "used": "/usr/bin/python3", "engine": "slice"},
                       "shortage_counts": {"unverified": 1}}, mod.FIELDTRACE_FALLBACK_PREFIX, False),
            "rule": ({"fieldtrace_fallback": {"configured": "/bad", "used": "/usr/bin/python3", "engine": "rule"}},
                     mod.FIELDTRACE_FALLBACK_PREFIX, True),
            "unavailable": ({"fieldtrace_fallback": None, "fieldtrace_unavailable": True,
                             "shortage_counts": {"unverified": 1}}, mod.FIELDTRACE_UNAVAILABLE_PREFIX, False),
        }
        for name, (data, prefix, name_only) in cases.items():
            with self.subTest(case=name):
                check.write_text(json.dumps(data), encoding="utf-8")
                lines = self.section(check).splitlines()
                self.assertTrue(lines[0].startswith(prefix))
                self.assertEqual("名前の一致だけの候補を含む。" in lines[0], name_only)
                if data.get("shortage_counts"):
                    self.assertTrue(lines[2].startswith("⚠️ 機械検査で残った不足"))
        for name, data in {"null": {"fieldtrace_fallback": None, "fieldtrace_unavailable": False}, "absent": {}}.items():
            with self.subTest(case=name):
                check.write_text(json.dumps(data), encoding="utf-8")
                text = self.section(check)
                self.assertNotIn(mod.FIELDTRACE_FALLBACK_PREFIX, text)
                self.assertNotIn(mod.FIELDTRACE_UNAVAILABLE_PREFIX, text)

    def _assembled_spo(self, section_text):
        sys.path.insert(0, str(SPECOUT / "scripts"))
        import specout_bfs
        spo_lines = SPO_TEMPLATE.read_text(encoding="utf-8").replace("{CR番号}", "CR-1").split("\n")
        self.assertTrue(specout_bfs._replace_hypotheses_section(spo_lines, section_text))
        d = self.root / "04_specout" / "repo-a"
        d.mkdir(parents=True, exist_ok=True)
        path = d / "SPO-CR-1.md"
        path.write_text("\n".join(spo_lines), encoding="utf-8")
        return path, spo_lines

    def _s6(self, path, lines):
        res = artifact_lint._lint_spo(lines, "SPO", path)
        return [i for i in res["issues"] if i["check"] == "S6"]

    def test_spo_section_through_assemble_passes_s6(self):
        tpl_lines = SPO_TEMPLATE.read_text(encoding="utf-8").replace("{CR番号}", "CR-1").split("\n")
        d = self.root / "04_specout" / "repo-a"
        d.mkdir(parents=True)
        self.assertTrue(self._s6(d / "SPO-CR-1.md", tpl_lines))   # 組み立て前のひな形は空欄
        for case in ("rows", "none", "summary-only", "warning-first", "fallback-first", "unavailable-first"):
            with self.subTest(case=case):
                check = None
                if case == "rows":
                    self.write_ledger([])
                    self.write_hyp(facts=[fact()], hyps=[hyp()])
                elif case == "none":
                    self.hyp.unlink(missing_ok=True)
                elif case == "summary-only":   # 表に載る仮説が無い（関係なしだけ）
                    self.write_ledger([])
                    self.write_hyp(facts=[fact()], hyps=[hyp(verdict="関係なし", evidence="b は S を使わない")])
                else:                          # ⚠️ の行が先頭に来る
                    self.write_ledger([])
                    self.write_hyp(facts=[fact()], hyps=[hyp(verdict="関係なし", evidence="b は S を使わない")])
                    check = self.root / "check.json"
                    data = {"shortage_counts": {"unverified": 1}}
                    if case == "fallback-first":
                        data["fieldtrace_fallback"] = {"configured": "/bad", "used": "/usr/bin/python3", "engine": "rule"}
                    elif case == "unavailable-first":
                        data["fieldtrace_unavailable"] = True
                    check.write_text(json.dumps(data), encoding="utf-8")
                text_sec = self.section(check)
                if case == "warning-first":
                    self.assertTrue(text_sec.startswith("⚠️ 機械検査で残った不足"))
                elif case == "fallback-first":
                    self.assertTrue(text_sec.startswith(mod.FIELDTRACE_FALLBACK_PREFIX))
                elif case == "unavailable-first":
                    self.assertTrue(text_sec.startswith(mod.FIELDTRACE_UNAVAILABLE_PREFIX))
                path, lines = self._assembled_spo(text_sec)
                self.assertEqual(self._s6(path, lines), [])
                text = "\n".join(lines)
                start = text.index("### " + mod.SPO_SECTION_NUMBER)
                body = text[start:text.index("## 6.", start)]
                self.assertIn("> 「資料」は", body)
                self.assertEqual(body.count("| 仮説ID |"), 1 if case == "rows" else 0)
                if case == "none":
                    self.assertIn(mod.NO_HYPOTHESES_TEXT, body)


# ---------------------------------------------------------------------------
# H7: usecases
# ---------------------------------------------------------------------------

class UsecasesTest(_Base):
    def write_uc(self, root: Path, name: str, related):
        p = root / name / layout.USECASE_FILE
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("---\nrelated-modules: [" + ", ".join(related) + "]\n---\n# " + name + "\n", encoding="utf-8")

    def test_union_docs_priority_degraded(self):
        docs, latest = self.root / "docs", self.root / "latest-specs"
        self.write_uc(layout.docs_usecases_dir(docs), "start", ["ctl"])
        self.write_uc(layout.latest_usecases_dir(latest), "start", ["ctl", "io"])
        self.write_uc(layout.latest_usecases_dir(latest), "stop", ["io"])
        out = self.root / "usecases.md"
        code, stdout, err = run_main(["usecases", "--docs", str(docs), "--latest-specs", str(latest), "--out", str(out)])
        self.assertEqual(code, 0, err)
        self.assertEqual(json.loads(stdout), {"ok": True, "usecase_count": 2, "degraded_count": 1})
        ucs = mod.list_usecases(docs, latest)
        self.assertEqual([(u["name"], u["related_modules"], u["degraded"]) for u in ucs],
                         [("start", ["ctl"], False), ("stop", ["io"], True)])
        self.assertTrue(ucs[0]["path"].startswith(str(docs)))
        text = out.read_text(encoding="utf-8")
        self.assertIn("| stop | io |", text)
        self.assertIn("| degraded |", text)

    def test_none(self):
        out = self.root / "usecases.md"
        code, _o, _e = run_main(["usecases", "--docs", str(self.root / "d"), "--latest-specs", str(self.root / "l"),
                                 "--out", str(out)])
        self.assertEqual(code, 0)
        self.assertIn("ユースケースは無い", out.read_text(encoding="utf-8"))


class CliTest(unittest.TestCase):
    def test_help_and_usage_errors(self):
        self.assertEqual(run_main(["--help"])[0], 0)
        self.assertEqual(run_main([])[0], 2)
        self.assertEqual(run_main(["check", "--hypotheses", "x"])[0], 2)
        self.assertEqual(run_main(["nope"])[0], 2)


if __name__ == "__main__":
    unittest.main()
