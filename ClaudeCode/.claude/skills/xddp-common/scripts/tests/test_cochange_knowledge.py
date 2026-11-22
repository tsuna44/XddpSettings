import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent.parent
SKILLS = SCRIPTS.parent.parent
sys.path.insert(0, str(SCRIPTS))

import cochange_knowledge as mod  # noqa: E402
import docs_layout as layout  # noqa: E402

CHANGE_FACTS = SKILLS / "xddp-rules" / "change-facts.md"

HEADER = "| " + " | ".join(mod.RELATION_COLUMNS) + " |"
SEP = "|" + "---|" * len(mod.RELATION_COLUMNS)


def row(cc_id="CC-001", target="`src/a/s.h::S`", kind="データ", cochange="`src/b/dump.c::dump_m2`",
        reason="M2 をフィールドごとに書き出す", found="テストで発見", count="1",
        source="2026-010 / TRS-2026-010-01 / NG-003", date="2026-11-02") -> str:
    return f"| {cc_id} | {target} | {kind} | {cochange} | {reason} | {found} | {count} | {source} | {date} |"


def knowledge_text(rows, repo="repo-a", module="src/a") -> str:
    lines = [mod.KNOWLEDGE_TITLE.format(repo=repo, module=module), "", *mod.KNOWLEDGE_NOTICE, "", HEADER, SEP, *rows, ""]
    return "\n".join(lines)


def write(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


class LoadRelationsTestCase(unittest.TestCase):
    def setUp(self):
        self.know = Path(tempfile.mkdtemp())
        self.base = self.know / layout.COCHANGE_DIR

    def tearDown(self):
        shutil.rmtree(self.know, ignore_errors=True)

    def test_no_dir_is_empty(self):
        self.assertEqual(mod.load_relations(self.know), [])

    def test_columns_and_values(self):
        write(self.base / "src" / "a.md", knowledge_text([row()]))
        rels = mod.load_relations(self.know)
        self.assertEqual(len(rels), 1)
        r = rels[0]
        self.assertEqual(r["id"], "CC-001")
        self.assertEqual(r["target"], "src/a/s.h::S")
        self.assertEqual(r["kind"], "データ")
        self.assertEqual(r["cochange"], "src/b/dump.c::dump_m2")
        self.assertEqual(r["reason"], "M2 をフィールドごとに書き出す")
        self.assertEqual(r["found_in"], "テストで発見")
        self.assertEqual(r["count"], 1)
        self.assertEqual(r["source"], "2026-010 / TRS-2026-010-01 / NG-003")
        self.assertEqual(r["last_confirmed"], "2026-11-02")
        self.assertEqual(r["file"], "_cochange/src/a.md")
        self.assertEqual(r["line"], 8)

    def test_escaped_pipe_in_cell(self):
        write(self.base / "_general.md", knowledge_text([row(reason="a \\| b")]))
        self.assertEqual(mod.load_relations(self.know)[0]["reason"], "a | b")

    def test_nested_files_and_dotfiles_skipped(self):
        write(self.base / "_root.md", knowledge_text([row(cc_id="CC-001")]))
        write(self.base / "src" / "auth" / "login.md", knowledge_text([row(cc_id="CC-002")]))
        # `.` で始まるファイル・ディレクトリは読まない（書式が壊れていても誤りにしない）
        write(self.base / ".login.md.swp.md", "broken")
        write(self.base / "src" / ".git" / "x.md", "broken")
        write(self.base / ".hidden" / "y.md", knowledge_text([row(cc_id="CC-001")]))
        write(self.base / "src" / "notes.txt", "not markdown")
        rels = mod.load_relations(self.know)
        self.assertEqual(sorted((r["id"], r["file"]) for r in rels), [
            ("CC-001", "_cochange/_root.md"),
            ("CC-002", "_cochange/src/auth/login.md"),
        ])

    def test_all_kinds_and_found_in(self):
        rows = [row(cc_id=f"CC-{i:03d}", kind=k) for i, k in enumerate(mod.KINDS, 1)]
        rows += [row(cc_id=f"CC-{i:03d}", found=f) for i, f in enumerate(mod.FOUND_IN_VALUES, 101)]
        write(self.base / "_general.md", knowledge_text(rows))
        self.assertEqual(len(mod.load_relations(self.know)), len(mod.KINDS) + len(mod.FOUND_IN_VALUES))

    def test_key_forms(self):
        keys = ["`src/a/s.h`", "`src/a/s.h::S::f`", "`src/c/g.c::g_state::mode`",
                "`src/e/e.h::Color::RED`", "`src/k/k.cpp::Klass::method`"]
        write(self.base / "_general.md",
              knowledge_text([row(cc_id=f"CC-{i:03d}", target=k) for i, k in enumerate(keys, 1)]))
        self.assertEqual([r["target"] for r in mod.load_relations(self.know)], [k.strip("`") for k in keys])

    def test_ids_unique_across_nested_files(self):
        write(self.base / "src.md", knowledge_text([row(cc_id="CC-001")]))
        write(self.base / "src" / "b.md", knowledge_text([row(cc_id="CC-001")]))
        with self.assertRaises(mod.CochangeFormatError) as cm:
            mod.load_relations(self.know)
        err = cm.exception
        self.assertEqual(len(err.errors), 1)
        self.assertIn("CC-001", err.reason)
        # 後に読んだファイルの行を誤りにし、先に読んだファイルを理由に示す
        self.assertTrue(err.file.endswith("src.md"))
        self.assertIn("_cochange/src/b.md", err.reason)

    def assert_format_error(self, content, line, needle):
        path = write(self.base / "_general.md", content)
        with self.assertRaises(mod.CochangeFormatError) as cm:
            mod.load_relations(self.know)
        err = cm.exception
        self.assertEqual(err.file, str(path))
        self.assertEqual(err.line, line)
        self.assertIn(needle, err.reason)
        # 呼び出し元がそのまま stderr に出す形
        self.assertTrue(str(err).startswith(f"{path}\t{line}\t"))
        return err

    def test_format_errors(self):
        cases = [
            (row(cc_id="CC-1"), "ID"),
            (row(cc_id="X-001"), "ID"),
            (row(kind="データ型"), "種類"),
            (row(found="工程4"), "見つけた工程"),
            (row(count="0"), "確認した回数"),
            (row(count="x"), "確認した回数"),
            (row(date="2026/11/02"), "最終確認日"),
            (row(date="2026-13-01"), "最終確認日"),
            (row(target="src/a/s.h::S"), "バッククォート"),
            (row(cochange="`src/b/dump.c::dump_m2(int)`"), "引数"),
            (row(target="`src/a/s.h::S<int>`"), "テンプレート引数"),
            (row(target="`/abs/s.h::S`"), "相対パス"),
            (row(target="`src/../s.h::S`"), "`..`"),
            (row(target="`src/a/s.h::::S`"), "空"),
            (row(target="`::S`"), "ファイルが空"),
            (row(reason="a | b"), "列の数"),
        ]
        for text, needle in cases:
            with self.subTest(needle=needle, text=text):
                self.assert_format_error(knowledge_text([text]), 8, needle)

    def test_missing_header(self):
        self.assert_format_error("# x\n\n| ID | 変えるもの |\n|---|---|\n", 0, "列の行が無い")

    def test_missing_separator(self):
        self.assert_format_error(f"# x\n\n{HEADER}\n{row()}\n", 4, "区切りの行")

    def test_rows_outside_table(self):
        content = knowledge_text([row()]) + "\n" + row(cc_id="CC-002") + "\n"
        self.assert_format_error(content, 10, "表の外")

    def test_all_errors_collected(self):
        write(self.base / "a.md", knowledge_text([row(cc_id="CC-1"), row(cc_id="CC-002", kind="?")]))
        write(self.base / "b.md", "no table\n")
        with self.assertRaises(mod.CochangeFormatError) as cm:
            mod.load_relations(self.know)
        self.assertEqual(len(cm.exception.errors), 3)
        self.assertEqual(len(str(cm.exception).splitlines()), 3)


class MatchRelationsTestCase(unittest.TestCase):
    def rel(self, target, kind="データ", cc_id="CC-001"):
        return {"id": cc_id, "target": target, "kind": kind, "cochange": "src/b/dump.c::dump_m2"}

    def ids(self, rels, target, kind):
        return [r["id"] for r in mod.match_relations(rels, target, kind)]

    def test_prefix_match(self):
        rels = [self.rel("src/a/s.h::S", cc_id="CC-001"), self.rel("src/a/s.h::S::f", cc_id="CC-002"),
                self.rel("src/a/s.h::S::g", cc_id="CC-003"), self.rel("src/a/s.h::S::f::x", cc_id="CC-004")]
        self.assertEqual(self.ids(rels, "src/a/s.h::S::f", "データ"), ["CC-001", "CC-002"])
        self.assertEqual(self.ids(rels, "src/a/s.h::S", "データ"), ["CC-001"])

    def test_name_boundary(self):
        # 要素の単位で比べる（`S` は `S2` の先頭に一致しない）
        rels = [self.rel("src/a/s.h::S")]
        self.assertEqual(self.ids(rels, "src/a/s.h::S2::f", "データ"), [])

    def test_kind_mismatch(self):
        rels = [self.rel("src/a/s.h::S", kind="列挙値")]
        self.assertEqual(self.ids(rels, "src/a/s.h::S::f", "データ"), [])

    def test_file_only_key(self):
        rels = [self.rel("src/a/s.h")]
        self.assertEqual(self.ids(rels, "src/a/s.h::S::f", "データ"), ["CC-001"])
        self.assertEqual(self.ids(rels, "src/a/s.h", "データ"), ["CC-001"])
        self.assertEqual(self.ids(rels, "src/a/s.hpp::S", "データ"), [])

    def test_different_file(self):
        rels = [self.rel("src/a/s.h::S")]
        self.assertEqual(self.ids(rels, "src/a/t.h::S", "データ"), [])
        self.assertEqual(self.ids(rels, "lib/src/a/s.h::S", "データ"), [])

    def test_backquoted_fact_target(self):
        rels = [self.rel("src/a/s.h::S")]
        self.assertEqual(self.ids(rels, "`src/a/s.h::S::f`", "データ"), ["CC-001"])

    def test_read_then_match(self):
        # 読み取った関係をそのまま照合に使う（読む側の結線）
        know = Path(tempfile.mkdtemp())
        try:
            write(know / layout.COCHANGE_DIR / "src" / "a.md", knowledge_text([
                row(cc_id="CC-001", target="`src/a/s.h::S`", kind="データ"),
                row(cc_id="CC-002", target="`src/a/s.h::S`", kind="列挙値"),
                row(cc_id="CC-003", target="`src/c/g.c::g_state::mode`", kind="状態"),
            ]))
            rels = mod.load_relations(know)
            self.assertEqual(self.ids(rels, "src/a/s.h::S::f", "データ"), ["CC-001"])
            self.assertEqual(self.ids(rels, "src/c/g.c::g_state::mode", "状態"), ["CC-003"])
        finally:
            shutil.rmtree(know, ignore_errors=True)


class ConstantsTestCase(unittest.TestCase):
    def test_dir_from_docs_layout(self):
        self.assertEqual(mod.COCHANGE_DIR, layout.COCHANGE_DIR)
        self.assertIn(mod.COCHANGE_DIR, layout.SHARED_KNOWLEDGE_DIRS)

    def test_columns(self):
        self.assertEqual(mod.RELATION_COLUMNS, ("ID", "変えるもの", "種類", "一緒に直すもの", "理由",
                                                "見つけた工程", "確認した回数", "出典", "最終確認日"))
        self.assertEqual(mod.PROPOSAL_COLUMNS, ("元", "repo", "変えるもの", "種類", "一緒に直すもの", "理由",
                                                "見つけた工程", "判断", "登録しない理由", "出典"))
        self.assertEqual(mod.DECISIONS, ("登録する", "登録しない"))

    def test_kinds_match_change_facts(self):
        # change-facts.md「## 種類」（LLM が読む）の語と KINDS が一致する
        text = CHANGE_FACTS.read_text(encoding="utf-8")
        section = text.split("\n## 種類\n", 1)[1].split("\n## ", 1)[0]
        words = [m.group(1) for m in re.finditer(r"^\|\s*`([^`]+)`\s*\|", section, re.MULTILINE)]
        self.assertEqual(tuple(words), mod.KINDS)

    def test_found_in_and_columns_in_change_facts(self):
        text = CHANGE_FACTS.read_text(encoding="utf-8")
        section = text.split("\n## 一緒に直す箇所の知見\n", 1)[1].split("\n## ", 1)[0]
        for word in mod.FOUND_IN_VALUES:
            self.assertIn(f"`{word}`", section)
        for col in mod.RELATION_COLUMNS:
            self.assertIn(col, section)


class CliTestCase(unittest.TestCase):
    def run_main(self, argv):
        out, err = io.StringIO(), io.StringIO()
        code = 0
        with redirect_stdout(out), redirect_stderr(err):
            try:
                code = mod.main(argv)
            except SystemExit as e:
                code = e.code
        return code, out.getvalue(), err.getvalue()

    def test_help(self):
        code, out, _ = self.run_main(["--help"])
        self.assertEqual(code, 0)
        self.assertIn("load_relations", out)

    def test_no_args_is_usage_error(self):
        code, _, _err = self.run_main([])
        self.assertEqual(code, 2)

    def test_subcommands_in_help(self):
        code, out, _ = self.run_main(["--help"])
        self.assertEqual(code, 0)
        for name in ("init-proposals", "collect", "upsert"):
            self.assertIn(name, out)

    def test_unknown_arg_is_usage_error(self):
        code, _, _ = self.run_main(["collect"])
        self.assertEqual(code, 2)



# ---------------------------------------------------------------------------
# init-proposals・collect・upsert
# ---------------------------------------------------------------------------

DESIGN_SCRIPTS = SKILLS / "xddp-06-design" / "scripts"
SPECOUT_SCRIPTS = SKILLS / "xddp-04-specout" / "scripts"
TRS_TEMPLATE = SKILLS / "xddp-10-test-run" / "templates" / "10_test-results-template.md"
CR = "CR-1"
REPO = "repo-a"
SP1 = "CR-1-SP-001-001.001"
SP2 = "CR-1-SP-002-001.001"
BATCH = "CHD-CR-1-UR-001.md"
LEDGER_HEADER = "| ファイルパス | モジュール | モジュールディレクトリ | 工程 | 関係する振る舞い（CRS） |"

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_impact_hypotheses as th  # noqa: E402  （②の見本〔R8〕）


def el(file, symbol, kind="関数", change="振る舞い", sp=SP1, repo=REPO, batch=BATCH):
    return {"repo": repo, "batch_name": batch, "sp": sp, "file": file, "symbol": symbol, "kind": kind,
            "change": change}


def prow(origin, x="`src/a/s.h::S`", kind="データ", y="`src/b/dump.c::dump_m2`", reason="M2 を書き出す",
         found="", decision="登録する", skip="", source="", repo=REPO):
    return f"| {origin} | {repo} | {x} | {kind} | {y} | {reason} | {found} | {decision} | {skip} | {source} |"


def src(sid, sources, x="", kind="", y="", evidence=None):
    ev = evidence if evidence is not None else [{"source": s} for s in sources]
    return {"id": sid, "sources": list(sources), "x": x, "x_candidates": [], "kind": kind, "y": y, "evidence": ev}


def trs_ng(ng, impact, confirm="CHD #3", cause="dump_m2 がフィールドを書き出さない"):
    return "\n".join([f"### {ng}（TC-001）", "", "| 項目 | 内容 |", "|------|------|", "| TC番号 | TC-001 |",
                      f"| 対応確認項目 | {confirm} |", f"| 原因分析 | {cause} |", f"| 変更設計書への影響 | {impact} |",
                      "| 変更要求仕様書への影響 | なし |", "", "---", ""])


def trs_text(*ngs):
    return "\n".join(["# テスト結果記録", "", "## 2. テスト結果一覧", "", "## 3. NG詳細", "", *ngs,
                      "## 4. テスト実施の所見", "", "所見", ""])


class _WsBase(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.ws = self.tmp / "ws"
        self.repo_root = self.ws / REPO
        for f in ("src/a/s.h", "src/b/dump.c", "src/c/conv.c", "main.c", "_structures/s.h"):
            write(self.repo_root / f, "x")
        self.docs = self.ws / "docs"
        self.know = self.docs / REPO / "knowledge" / "code-knowledge"
        self.work = self.tmp / "work"
        self.work.mkdir()
        self.proposals = self.work / "COCHANGE-CR-1.md"

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_main(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            try:
                code = mod.main(argv)
            except SystemExit as e:
                code = e.code
        text = out.getvalue().strip()
        return code, (json.loads(text) if text else None), err.getvalue()

    # -- collect --
    def write_json(self, name, obj):
        return write(self.work / name, json.dumps(obj, ensure_ascii=False))

    def elements(self, rows):
        return self.write_json("elements.json", {"cr": CR, "repo": REPO, "relevant_repos": [REPO], "elements": rows})

    def cands(self, candidates, origins):
        rows = [{"key": k, "kind": kind, "treatment": "required", "table": 2, "batch_name": BATCH,
                 "batch_file": f"06_design/{REPO}/{BATCH}", "tags": ["並べて扱う"], "path": "S→M", "origins": o}
                for k, kind, o in candidates]
        return self.write_json("cochange-candidates.json", {"cr": CR, "repo": REPO, "origins": origins,
                                                           "type_names": ["S", "M", "T"], "candidates": rows})

    def ledger(self, files):
        rows = [f"| `{f}` | m | `{f.rsplit('/', 1)[0]}` | 下調べ | 確認できず |" for f in files]
        return write(self.work / "documented-files.md",
                     "\n".join(["# 台帳", "", LEDGER_HEADER, "|---|---|---|---|---|", *rows, ""]))

    def hypotheses(self, facts, hyps):
        return write(self.work / "SPO-CR-1-hypotheses.md", th.hyp_text(facts, hyps))

    def collect(self, elements, *extra):
        out_json, digest = self.work / "sources.json", self.work / "sources.md"
        code, out, err = self.run_main(["collect", "--cr", CR, "--repo", REPO, "--elements-file", str(elements),
                                        "--know-dir", str(self.know), "--out-json", str(out_json),
                                        "--digest-out", str(digest), *extra])
        data = json.loads(out_json.read_text(encoding="utf-8")) if code == 0 else None
        return code, out, err, data

    # -- upsert --
    def write_proposals(self, *rows, cr=CR):
        code, _out, err = self.run_main(["init-proposals", "--cr", cr, "--out", str(self.proposals)])
        self.assertEqual(code, 0, err)
        with open(self.proposals, "a", encoding="utf-8") as f:
            f.write("".join(r + "\n" for r in rows))

    def sources_json(self, sources, reconfirm=()):
        return self.write_json("repo-a-sources.json", {"cr": CR, "repo": REPO, "counts": {}, "sources": list(sources),
                                                        "reconfirm": list(reconfirm), "skipped_sources": []})

    def upsert(self, *extra, sources=None, manual=False, cr=CR, today="2026-11-21"):
        argv = ["upsert", "--proposals", str(self.proposals), "--know-dir", str(self.know), "--repo", REPO,
                "--cr", cr, "--today", today, "--repo-root", str(self.repo_root), "--workspace-root", str(self.ws)]
        if sources is not None:
            argv += ["--sources-json", str(sources)]
        if manual:
            argv.append("--manual")
        return self.run_main(argv + list(extra))

    def snapshot(self):
        if not self.know.exists():
            return {}
        return {p.relative_to(self.know).as_posix(): p.read_text(encoding="utf-8")
                for p in self.know.rglob("*") if p.is_file()}


class InitProposalsTestCase(_WsBase):
    def test_header_only_and_overwrite(self):
        write(self.proposals, "古い行\n| 前回 | の行 |\n")
        self.write_proposals()
        text = self.proposals.read_text(encoding="utf-8")
        self.assertTrue(text.startswith(mod.PROPOSALS_TITLE.format(cr=CR)))
        self.assertIn("| " + " | ".join(mod.PROPOSAL_COLUMNS) + " |", text)
        self.assertNotIn("前回", text)
        for notice in mod.PROPOSALS_NOTICE:
            self.assertIn(notice, text)

    def test_usage_error(self):
        code, _o, _e = self.run_main(["init-proposals", "--cr", CR])
        self.assertEqual(code, 2)


class CollectTestCase(_WsBase):
    def test_skipped_sources_when_inputs_missing(self):
        code, out, err, data = self.collect(self.elements([el("src/a/s.h", "S::f", "データ構造", "追加")]),
                                            "--ledger", str(self.work / "none.md"), "--trs-dir", str(self.work / "x"))
        self.assertEqual(code, 0, err)
        self.assertEqual([s["source"] for s in out["skipped_sources"]], ["d", "a", "b", "c"])
        self.assertEqual(out["counts"], {"a": 0, "b": 0, "c": 0, "d": 0})
        self.assertEqual(out["reconfirm_count"], 0)
        self.assertEqual(data["sources"], [])

    def test_a_x_construction(self):
        elements = self.elements([el("src/a/s.h", "S::f", "データ構造", "追加"),
                                  el("src/a/g.c", "g_v.f", "変数", "振る舞い"),
                                  el("src/a/t.h", "T::h(int)", "関数", "シグネチャ"),
                                  el("src/a/s2.h", "S::f", "データ構造", "追加", sp=SP2)])
        cands = self.cands([("src/b/dump.c::dump_m2", "関数", ["S::f", "g_v.f", "T::h(int)", "Missing::x"]),
                            ("src/b/x.c::other", "関数", ["S::f"])],
                           [{"symbol": "S::f", "kind": "データ構造", "type": "S", "field": "f"},
                            {"symbol": "g_v.f", "kind": "変数", "type": "GT", "field": "f"},
                            {"symbol": "T::h(int)", "kind": "関数", "type": None, "field": None}])
        status = self.write_json("status.json", {"src/b/dump.c::dump_m2": "§4", "src/b/x.c::other": "§4.1 不要"})
        code, out, err, data = self.collect(elements, "--cochange-candidates", str(cands),
                                            "--cochange-status", str(status))
        self.assertEqual(code, 0, err)
        rows = data["sources"]
        self.assertEqual([r["x"] for r in rows],
                         ["src/a/s.h::S", "src/a/s2.h::S", "src/a/g.c::g_v::f", "src/a/t.h::T::h", ""])
        self.assertTrue(all(r["y"] == "src/b/dump.c::dump_m2" and r["kind"] == "データ" for r in rows))
        self.assertEqual([r["id"] for r in rows], [f"repo-a-S{n:03d}" for n in range(1, 6)])
        self.assertTrue(rows[-1]["evidence"][0]["x_unresolved"])
        self.assertEqual(rows[-1]["evidence"][0]["origin_symbol"], "Missing::x")
        self.assertEqual(out["counts"]["a"], 5)

    def test_b_exclusions_and_x_candidates(self):
        elements = self.elements([el("src/a/s.h", "S::f", "データ構造", "追加"),
                                  el("src/d/new.c", "fn", "関数", "追加"),
                                  el("src/d/new.c", "helper", "関数", "振る舞い"),
                                  el("src/e/user.c", "use_s", "関数", "振る舞い"),
                                  el("src/c/conv.c", "ns::dump(int)", "関数", "振る舞い"),
                                  el("src/f/other.c", "o", "関数", "振る舞い", sp=SP2),
                                  el("src/f/other.c", "o", "関数", "振る舞い", sp=SP1)])
        cands = self.cands([("src/c/conv.c::dump", "関数", ["S::f"])],
                           [{"symbol": "S::f", "kind": "データ構造", "type": "S", "field": "f"}])
        status = self.write_json("status.json", {"src/c/conv.c::dump": "§4"})
        hyp = self.hypotheses([th.fact()], [th.hyp(user="`src/e/user.c::use_s`")])
        code, out, err, data = self.collect(elements, "--ledger", str(self.ledger(["src/a/s.h"])),
                                            "--hypotheses", str(hyp), "--cochange-candidates", str(cands),
                                            "--cochange-status", str(status))
        self.assertEqual(code, 0, err)
        b_rows = [r for r in data["sources"] if r["sources"] == ["b"]]
        self.assertEqual([r["y"] for r in b_rows], ["src/d/new.c::fn", "src/d/new.c::helper", "src/f/other.c::o"])
        self.assertIn("src/d/new.c::helper", b_rows[0]["x_candidates"])
        self.assertIn("src/a/s.h::S::f", b_rows[0]["x_candidates"])
        self.assertEqual([e["sp"] for e in b_rows[2]["evidence"]], [SP2, SP1])
        self.assertTrue(all(r["x"] == "" and r["kind"] == "" for r in b_rows))
        d_rows = [r for r in data["sources"] if r["sources"] == ["d"]]
        self.assertEqual([(r["x"], r["kind"], r["y"]) for r in d_rows],
                         [("src/a/s.h::S::f", "データ", "src/e/user.c::use_s")])
        self.assertEqual(out["skipped_sources"], [{"source": "c", "name": "テストで発見",
                                                   "reason": "テスト結果（TRS）が無い"}])

    def test_b_without_hypotheses_keeps_user_files(self):
        elements = self.elements([el("src/e/user.c", "use_s")])
        code, _o, err, data = self.collect(elements, "--ledger", str(self.ledger(["src/a/s.h"])))
        self.assertEqual(code, 0, err)
        self.assertEqual([r["y"] for r in data["sources"]], ["src/e/user.c::use_s"])

    def test_variable_field_rewritten(self):
        elements = self.elements([el("src/g/g.c", "g_cfg.mode", "変数", "振る舞い"),
                                  el("src/g/g.c", "p->x", "変数", "振る舞い"),
                                  el("src/g/g.c", "`Foo<A, B>::bar(int)`", "関数", "振る舞い")])
        code, _o, err, data = self.collect(elements, "--ledger", str(self.ledger(["src/a/s.h"])))
        self.assertEqual(code, 0, err)
        self.assertEqual([r["y"] for r in data["sources"]],
                         ["src/g/g.c::g_cfg::mode", "src/g/g.c::p::x", "src/g/g.c::Foo::bar"])

    def test_c_runs_and_ng_numbers_are_separate(self):
        trs = self.work / "10_test-results" / REPO
        write(trs / "TRS-CR-1-01.md", trs_text(trs_ng("NG-001", "あり（CHD-CR-1-UR-001 §3）"),
                                               trs_ng("NG-002", "なし"),
                                               trs_ng("NG-003", "あり（{影響箇所}）／なし")))
        write(trs / "TRS-CR-1-02.md", trs_text(trs_ng("NG-001", "あり（dump_m2）", cause="別の原因")))
        write(trs / "TRS-CR-9-01.md", trs_text(trs_ng("NG-001", "あり（x）")))
        code, out, err, data = self.collect(self.elements([]), "--trs-dir", str(trs))
        self.assertEqual(code, 0, err)
        evs = [r["evidence"][0] for r in data["sources"]]
        self.assertEqual([(e["trs"], e["ng"], e["run_no"]) for e in evs],
                         [("TRS-CR-1-01", "NG-001", 1), ("TRS-CR-1-02", "NG-001", 2)])
        self.assertEqual(evs[0]["impact_place"], "CHD-CR-1-UR-001 §3")
        self.assertEqual(evs[0]["confirm"], "CHD #3")
        self.assertEqual(evs[1]["cause"], "別の原因")
        self.assertEqual(out["counts"]["c"], 2)

    def test_d_and_reconfirm(self):
        write(self.know / layout.COCHANGE_DIR / "src" / "a.md",
              knowledge_text([row(cc_id="CC-001", target="`src/a/s.h::S`", cochange="`src/b/dump.c::dump_m2`"),
                              row(cc_id="CC-002", target="`src/a/s.h::S`", cochange="`src/b/other.c::x`")]))
        elements = self.elements([el("src/b/dump.c", "dump_m2"), el("src/e/user.c", "use_s")])
        hyp = self.hypotheses(
            [th.fact(), th.fact(fid="F-002", target="`src/a/s.h::S::g`")],
            [th.hyp(hid="H-001", user="`src/e/user.c::use_s`"),
             th.hyp(hid="H-002", user="`src/b/dump.c::dump_m2`", origin="知見 CC-001、知見 CC-002、コード"),
             th.hyp(hid="H-003", fid="F-002", user="`src/b/dump.c::dump_m2`", origin="知見 CC-009"),
             th.hyp(hid="H-004", user="`src/z/z.c::z`", origin="コード"),
             th.hyp(hid="H-005", user="`src/e/user.c`", origin="コード", verdict="関係なし")])
        code, out, err, data = self.collect(elements, "--hypotheses", str(hyp))
        self.assertEqual(code, 0, err)
        self.assertEqual([(r["x"], r["y"]) for r in data["sources"]], [("src/a/s.h::S::f", "src/e/user.c::use_s")])
        self.assertEqual([(r["cc_id"], r["hypothesis_id"], r["state_at_collect"]) for r in data["reconfirm"]],
                         [("CC-001", "H-002", "ok"), ("CC-002", "H-002", "mismatch"), ("CC-009", "H-003", "missing")])
        self.assertEqual(out["reconfirm_count"], 3)
        self.assertIn("再確認 3", (self.work / "sources.md").read_text(encoding="utf-8"))

    def test_d_user_file_only_key_matches_file(self):
        elements = self.elements([el("src/e/user.c", "use_s")])
        hyp = self.hypotheses([th.fact()], [th.hyp(user="`src/e/user.c`")])
        code, _o, err, data = self.collect(elements, "--hypotheses", str(hyp))
        self.assertEqual(code, 0, err)
        self.assertEqual([r["y"] for r in data["sources"]], ["src/e/user.c"])

    def test_hypotheses_import_error_is_skipped(self):
        hyp = self.hypotheses([th.fact()], [th.hyp()])
        with mock.patch.dict(sys.modules, {"impact_hypotheses": None}):
            code, out, err, data = self.collect(self.elements([el("src/b/dump.c", "dump_s")]),
                                                "--hypotheses", str(hyp))
        self.assertEqual(code, 0, err)
        self.assertEqual(out["skipped_sources"][0]["source"], "d")
        self.assertIn("impact_hypotheses", out["skipped_sources"][0]["reason"])
        self.assertEqual(data["sources"], [])

    def test_identical_relations_merged(self):
        elements = self.elements([el("src/a/s.h", "S", "データ構造", "シグネチャ"), el("src/b/dump.c", "dump_m2")])
        cands = self.cands([("src/b/dump.c::dump_m2", "関数", ["S"])],
                           [{"symbol": "S", "kind": "データ構造", "type": "S", "field": None}])
        status = self.write_json("status.json", {"src/b/dump.c::dump_m2": "§4"})
        hyp = self.hypotheses([th.fact(target="`src/a/s.h::S`", tk="型", change="変更")],
                              [th.hyp(user="`src/b/dump.c::dump_m2`")])
        code, out, err, data = self.collect(elements, "--hypotheses", str(hyp), "--cochange-candidates", str(cands),
                                            "--cochange-status", str(status))
        self.assertEqual(code, 0, err)
        self.assertEqual(len(data["sources"]), 1)
        r = data["sources"][0]
        self.assertEqual((r["id"], r["sources"], r["x"], r["y"]), ("repo-a-S001", ["a", "d"], "src/a/s.h::S",
                                                                   "src/b/dump.c::dump_m2"))
        self.assertEqual([e["source"] for e in r["evidence"]], ["a", "d"])
        self.assertEqual((out["counts"]["a"], out["counts"]["d"]), (1, 1))

    def test_digest_cap(self):
        elements = self.elements([el(f"src/n/f{i:02d}.c", "f") for i in range(mod.DIGEST_MAX_ROWS + 5)])
        code, out, err, data = self.collect(elements, "--ledger", str(self.ledger(["src/a/s.h"])))
        self.assertEqual(code, 0, err)
        self.assertEqual(len(data["sources"]), mod.DIGEST_MAX_ROWS + 5)
        digest = (self.work / "sources.md").read_text(encoding="utf-8")
        self.assertEqual(sum(1 for ln in digest.splitlines() if ln.startswith("| repo-a-S")), mod.DIGEST_MAX_ROWS)
        self.assertIn("ほか 5 行", digest)
        self.assertIn(str(self.work / "sources.json"), digest)

    def test_input_errors_exit_1(self):
        bad = write(self.work / "bad.json", "{")
        code, _o, err, _d = self.collect(bad)
        self.assertEqual(code, 1)
        self.assertIn("bad.json", err)
        bad_ledger = write(self.work / "documented-files.md", "| a | b |\n|---|---|\n")
        code, _o, err, _d = self.collect(self.elements([]), "--ledger", str(bad_ledger))
        self.assertEqual(code, 1)
        self.assertIn("documented-files.md", err)
        bad_hyp = write(self.work / "SPO-CR-1-hypotheses.md", "# 影響仮説\n")
        code, _o, err, _d = self.collect(self.elements([]), "--hypotheses", str(bad_hyp))
        self.assertEqual(code, 1)
        self.assertIn("SPO-CR-1-hypotheses.md", err)

    def test_usage_error(self):
        code, _o, _e = self.run_main(["collect", "--cr", CR, "--repo", REPO])
        self.assertEqual(code, 2)


class UpsertTestCase(_WsBase):
    def rel_text(self, rel="_cochange/src/a.md"):
        return (self.know / rel).read_text(encoding="utf-8")

    def test_new_relation_from_test_source(self):
        ev = [{"source": "c", "trs": "TRS-CR-1-02", "run_no": 2, "ng": "NG-001", "ng_number": 1},
              {"source": "c", "trs": "TRS-CR-1-01", "run_no": 1, "ng": "NG-003", "ng_number": 3},
              {"source": "c", "trs": "TRS-CR-1-01", "run_no": 1, "ng": "NG-004", "ng_number": 4}]
        sources = self.sources_json([src("repo-a-S001", ["b"]), src("repo-a-S002", ["c"], evidence=ev),
                                     src("repo-a-S003", ["c"], evidence=[])])
        self.write_proposals(prow("repo-a-S001, repo-a-S002"),
                             prow("repo-a-S003", x="", kind="", y="", reason="", decision="登録しない",
                                  skip="repo をまたぐ"))
        code, out, err = self.upsert(sources=sources)
        self.assertEqual(code, 0, err)
        self.assertEqual((out["added"], out["updated"], out["not_registered"]), (1, 0, 1))
        self.assertEqual(out["files"], ["_cochange/src/a.md"])
        rels = mod.load_relations(self.know)
        self.assertEqual(len(rels), 1)
        r = rels[0]
        self.assertEqual((r["id"], r["found_in"], r["source"], r["count"], r["last_confirmed"]),
                         ("CC-001", "テストで発見", "CR-1 / TRS-CR-1-01 / NG-003", 1, "2026-11-21"))
        self.assertTrue(self.rel_text().startswith(mod.KNOWLEDGE_TITLE.format(repo=REPO, module="src/a")))

    def test_found_in_priority(self):
        cases = [(["a", "d"], "一緒に直す候補", "CHD §4（一緒に直す候補）"), (["b", "a"], "設計で追加", "CHD §4"),
                 (["d"], "影響仮説", "SPO 影響仮説")]
        for kinds, found, doc in cases:
            with self.subTest(kinds=kinds):
                shutil.rmtree(self.know, ignore_errors=True)
                sources = self.sources_json([src("repo-a-S001", kinds)])
                self.write_proposals(prow("repo-a-S001"))
                code, _o, err = self.upsert(sources=sources)
                self.assertEqual(code, 0, err)
                r = mod.load_relations(self.know)[0]
                self.assertEqual((r["found_in"], r["source"]), (found, f"CR-1 / {doc}"))

    def test_same_relation_other_cr_then_same_cr(self):
        write(self.know / layout.COCHANGE_DIR / "src" / "a.md",
              knowledge_text([row(reason="人が直した理由", found="一緒に直す候補", source="2026-001 / CHD §4")]))
        sources = self.sources_json([src("repo-a-S001", ["c"], evidence=[
            {"source": "c", "trs": "TRS-CR-1-01", "run_no": 1, "ng": "NG-001", "ng_number": 1}])])
        self.write_proposals(prow("repo-a-S001", reason="新しい理由"))
        code, out, err = self.upsert(sources=sources)
        self.assertEqual(code, 0, err)
        self.assertEqual((out["added"], out["updated"]), (0, 1))
        r = mod.load_relations(self.know)[0]
        self.assertEqual((r["reason"], r["found_in"], r["count"], r["last_confirmed"]),
                         ("人が直した理由", "一緒に直す候補", 2, "2026-11-21"))
        self.assertEqual(r["source"], "2026-001 / CHD §4, CR-1 / TRS-CR-1-01 / NG-001")
        before = self.snapshot()
        code, out, err = self.upsert(sources=sources, today="2026-12-01")
        self.assertEqual(code, 0, err)
        self.assertEqual((out["added"], out["updated"], out["unchanged"], out["files"]), (0, 0, 1, []))
        self.assertEqual(self.snapshot(), before)

    def test_id_numbering_across_nested_files(self):
        write(self.know / layout.COCHANGE_DIR / "src" / "a.md", knowledge_text([row(cc_id="CC-001")]))
        write(self.know / layout.COCHANGE_DIR / "x" / "y" / "z.md",
              knowledge_text([row(cc_id="CC-007", target="`x/y/z/q.h::Q`")], module="x/y/z"))
        write(self.know / layout.COCHANGE_DIR / ".tmp" / "w.md", "壊れたファイル")
        sources = self.sources_json([src("repo-a-S001", ["b"])])
        self.write_proposals(prow("repo-a-S001", x="`src/c/conv.c::to_msg`", kind="タイミング"))
        code, out, err = self.upsert(sources=sources)
        self.assertEqual(code, 0, err)
        self.assertEqual(out["files"], ["_cochange/src/c.md"])
        self.assertEqual([r["id"] for r in mod.load_relations(self.know)], ["CC-001", "CC-008", "CC-007"])

    def test_module_placement_and_warnings(self):
        sources = self.sources_json([src(f"repo-a-S00{i}", ["b"]) for i in range(1, 5)])
        self.write_proposals(prow("repo-a-S001", x="`main.c::g`"), prow("repo-a-S002", x="`src/zz/none.h::N`"),
                             prow("repo-a-S003", x="`_structures/s.h::S`"), prow("repo-a-S004", x="`src/a/s.h::S`"))
        code, out, err = self.upsert(sources=sources)
        self.assertEqual(code, 0, err)
        self.assertEqual(out["files"], ["_cochange/_general.md", "_cochange/_root.md", "_cochange/src/a.md"])
        self.assertEqual(len(out["warnings"]), 2)
        self.assertIn("src/zz/none.h::N", out["warnings"][0])
        self.assertIn("reserved_collision", out["warnings"][1])

    def test_manual_route(self):
        self.write_proposals(prow("manual", found="人が登録", source="manual/2026-11-02"))
        code, out, err = self.upsert(manual=True, cr="manual")
        self.assertEqual(code, 0, err)
        r = mod.load_relations(self.know)[0]
        self.assertEqual((r["found_in"], r["source"], r["count"]), ("人が登録", "manual/2026-11-02", 1))
        code, out, err = self.upsert(manual=True, cr="manual")
        self.assertEqual((code, out["unchanged"], out["updated"]), (0, 1, 0))
        self.write_proposals(prow("manual", found="人が登録", source="打ち合わせ 2026-11-20"))
        code, out, err = self.upsert(manual=True, cr="manual", today="2026-11-22")
        self.assertEqual((code, out["updated"]), (0, 1), err)
        r = mod.load_relations(self.know)[0]
        self.assertEqual((r["source"], r["count"], r["last_confirmed"], r["found_in"]),
                         ("manual/2026-11-02, 打ち合わせ 2026-11-20", 2, "2026-11-22", "人が登録"))

    def test_manual_and_cr_route_source_rules(self):
        self.write_proposals(prow("manual", found="人が登録", source=""))
        code, _o, err = self.upsert(manual=True, cr="manual")
        self.assertEqual(code, 1)
        self.assertIn("出典が空", err)
        sources = self.sources_json([src("repo-a-S001", ["b"])])
        self.write_proposals(prow("repo-a-S001", source="2026-001 / CHD §4"))
        code, _o, err = self.upsert(sources=sources)
        self.assertEqual(code, 1)
        self.assertIn("出典を空にする", err)
        self.write_proposals(prow("repo-a-S001", found="テストで発見"))
        code, _o, err = self.upsert(sources=sources)
        self.assertEqual(code, 1)
        self.assertIn("見つけた工程を空にする", err)
        self.assertEqual(self.snapshot(), {})

    def test_format_errors_and_missing_sources(self):
        sources = self.sources_json([src("repo-a-S001", ["b"]), src("repo-a-S002", ["b"]), src("repo-a-S003", ["c"])])
        # exit 3: 漏れだけ
        self.write_proposals(prow("repo-a-S001"))
        code, out, _e = self.upsert(sources=sources)
        self.assertEqual((code, out["missing_sources"]), (3, ["repo-a-S002", "repo-a-S003"]))
        self.assertEqual(self.snapshot(), {})
        # exit 1 と 3 の両方: exit 1 で missing_sources も返す
        self.write_proposals(prow("repo-a-S001", kind="データ型"), prow("repo-a-S009"),
                             prow("repo-a-S002", decision="登録しない"), prow("x", repo="repo-b", kind="?"))
        code, out, err = self.upsert(sources=sources)
        self.assertEqual(code, 1)
        self.assertEqual(out["missing_sources"], ["repo-a-S003"])
        self.assertIn("種類が語彙", err)
        self.assertIn("repo-a-S009", err)
        self.assertIn("登録しない理由", err)
        self.assertNotIn("?", err)
        self.assertTrue(all(len(ln.split("\t")) == 3 for ln in err.strip().splitlines()))
        self.assertEqual(self.snapshot(), {})

    def test_check_only_writes_nothing(self):
        sources = self.sources_json([src("repo-a-S001", ["b"])])
        self.write_proposals(prow("repo-a-S001"))
        code, out, err = self.upsert("--check-only", sources=sources)
        self.assertEqual((code, out["ok"], out["missing_sources"]), (0, True, []), err)
        self.assertEqual(self.snapshot(), {})
        self.write_proposals(prow("repo-a-S001", y="`src/b/dump.c::f(int)`"))
        code, _o, err = self.upsert("--check-only", sources=sources)
        self.assertEqual(code, 1)
        self.assertIn("引数の並び", err)

    def test_reconfirm(self):
        write(self.know / layout.COCHANGE_DIR / "src" / "a.md",
              knowledge_text([row(cc_id="CC-001", source="2026-001 / CHD §4"),
                              row(cc_id="CC-002", target="`src/a/s.h::S`", cochange="`src/b/other.c::x`")]))
        fact = {"fact_target": "src/a/s.h::S::f", "fact_kind": "データ", "user": "src/b/dump.c::dump_m2"}
        reconfirm = [{"cc_id": "CC-001", "hypothesis_id": "H-002", **fact},
                     {"cc_id": "CC-001", "hypothesis_id": "H-003", **fact},
                     {"cc_id": "CC-002", "hypothesis_id": "H-002", **fact},
                     {"cc_id": "CC-009", "hypothesis_id": "H-004", **fact},
                     {"cc_id": "CC-001", "hypothesis_id": "H-005", **dict(fact, fact_kind="単位")}]
        sources = self.sources_json([], reconfirm)
        self.write_proposals()
        code, out, err = self.upsert(sources=sources)
        self.assertEqual(code, 0, err)
        self.assertEqual(out["reconfirmed"], 1)
        self.assertEqual(out["reconfirm_missing"], [{"cc_id": "CC-009", "hypothesis_id": "H-004"}])
        self.assertEqual(out["reconfirm_mismatch"], [{"cc_id": "CC-002", "hypothesis_id": "H-002"},
                                                     {"cc_id": "CC-001", "hypothesis_id": "H-005"}])
        rels = {r["id"]: r for r in mod.load_relations(self.know)}
        self.assertEqual((rels["CC-001"]["count"], rels["CC-001"]["source"]),
                         (2, "2026-001 / CHD §4, CR-1 / SPO 影響仮説"))
        self.assertEqual(rels["CC-002"]["count"], 1)

    def test_usage_errors(self):
        self.write_proposals(prow("repo-a-S001"))
        code, _o, err = self.upsert()
        self.assertEqual(code, 2)
        self.assertIn("--sources-json", err)
        code, _o, _e = self.upsert(sources=self.work / "none.json")
        self.assertEqual(code, 2)
        code, _o, _e = self.upsert(sources=self.sources_json([]), manual=True)
        self.assertEqual(code, 2)
        self.proposals.unlink()
        code, _o, _e = self.upsert(manual=True)
        self.assertEqual(code, 2)


class WriterReaderTestCase(_WsBase):
    """書く側→読む側（R1〜R8）。"""

    def test_r1_upsert_then_load_and_match(self):
        sources = self.sources_json([src("repo-a-S001", ["c"], evidence=[
            {"source": "c", "trs": "TRS-CR-1-01", "run_no": 1, "ng": "NG-001", "ng_number": 1}])])
        self.write_proposals(prow("repo-a-S001", reason="M2 を書き出す \\| 丸ごと写す"))
        code, _o, err = self.upsert(sources=sources)
        self.assertEqual(code, 0, err)
        rels = mod.load_relations(self.know)
        self.assertEqual(rels[0]["reason"], "M2 を書き出す | 丸ごと写す")
        hit = mod.match_relations(rels, "src/a/s.h::S::f", mod.KIND_DATA)
        self.assertEqual([r["cochange"] for r in hit], ["src/b/dump.c::dump_m2"])

    def test_r2_module_from_place_entries(self):
        import knowledge_place as kp
        cases = {"main.c": "_root", "src/a/s.h": "src/a", "src/zz/none.h": "_general"}
        sources = self.sources_json([src(f"repo-a-S00{i}", ["b"]) for i in range(1, 4)])
        self.write_proposals(*[prow(f"repo-a-S00{i}", x=f"`{f}::N`") for i, f in enumerate(cases, 1)])
        code, _o, err = self.upsert(sources=sources)
        self.assertEqual(code, 0, err)
        by_target = {split[0]: r["file"] for r in mod.load_relations(self.know)
                     for split in [mod.split_key(r["target"])]}
        for f, module in cases.items():
            placed = kp.place_entries([{"id": f, "targets": ["./" + f], "fallback": kp.GENERAL_PLACE}],
                                      str(self.repo_root), str(self.ws))[0]["module"]
            self.assertEqual(placed, module)
            self.assertEqual(by_target[f], f"{layout.COCHANGE_DIR}/{module}.md")
            self.assertIn(module, kp.applicable_places(f))

    def test_r3_ai_index_lists_cochange(self):
        import ai_index
        sources = self.sources_json([src("repo-a-S001", ["b"])])
        self.write_proposals(prow("repo-a-S001"))
        self.assertEqual(self.upsert(sources=sources)[0], 0)
        ai_index.build(self.docs, [REPO], False)
        text = (self.docs / ai_index.AI_INDEX_FILE).read_text(encoding="utf-8")
        self.assertIn(f"| {REPO} {layout.SHARED_KNOWLEDGE_DIRS[layout.COCHANGE_DIR]} |", text)

    def test_r4_header_from_init_proposals(self):
        sources = self.sources_json([src("repo-a-S001", ["b"])])
        self.write_proposals(prow("repo-a-S001"))
        self.assertEqual(self.upsert("--check-only", sources=sources)[0], 0)
        self.assertEqual(self.upsert(sources=sources)[0], 0)
        text = self.proposals.read_text(encoding="utf-8").replace("| 判断 |", "| 判定 |")
        self.proposals.write_text(text, encoding="utf-8")
        code, _o, err = self.upsert("--check-only", sources=sources)
        self.assertEqual(code, 1)
        self.assertIn("列の行が無い", err)

    def _chd(self):
        design = self.work / "06_design"
        write(design / REPO / f"CHD-{CR}.md", "\n".join([
            "# 変更設計書 インデックス", "", "## 2. UR別ファイル一覧", "",
            "| UR ID | UR名 | バッチ | SP数 | ファイル | 該当変更 |", "|---|---|---|---|---|---|",
            f"| CR-1-UR-001 | a | - | 1 | [{BATCH}](./{BATCH}) | あり |", ""]))
        rows = [("src/a/s.h", "S::e", "データ構造", "追加"), ("src/b/dump.c", "dump_m2", "関数", "振る舞い"),
                ("src/g/g.c", "g_cfg.mode", "変数", "振る舞い"), ("src/d/new.c", "fn", "関数", "追加")]
        write(design / REPO / BATCH, "\n".join([
            "# 変更設計書", "", "## 4. トレーサビリティマトリクス", "", "> 注記", "",
            "| 仕様ID | 仕様名 | 変更ファイル | 変更シンボル | 種別 | 変更の内容 |",
            "|--------|--------|------------|------------|------|-----------|",
            *[f"| {SP1} | n | {f} | {s} | {k} | {c} |" for f, s, k, c in rows], ""]))
        (self.work / "04_specout" / REPO).mkdir(parents=True)
        return design

    def test_r5_r6_status_out_elements_and_ledger(self):
        design = self._chd()
        elements = self.work / "elements.json"
        proc = subprocess.run([sys.executable, str(DESIGN_SCRIPTS / "chd_regression.py"), "elements",
                               "--design-dir", str(design), "--specout-dir", str(self.work / "04_specout"),
                               "--repos", REPO, "--repo", REPO, "--cr", CR, "--out", str(elements)],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        cands = self.cands([("src/b/dump.c::dump_m2", "関数", ["S::e"]), ("src/c/conv.c::to_msg", "関数", ["S::e"])],
                           [{"symbol": "S::e", "kind": "データ構造", "type": "S", "field": "e"}])
        status = self.work / "status.json"
        proc = subprocess.run([sys.executable, str(DESIGN_SCRIPTS / "chd_cochange.py"), "check", "--candidates",
                               str(cands), "--design-dir", str(design), "--repo", REPO, "--cr", CR,
                               "--status-out", str(status)], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        ledger = self.ledger(["src/a/s.h", "src/b/dump.c"])
        sys.path.insert(0, str(SPECOUT_SCRIPTS))
        import specout_bfs
        self.assertEqual([e["file"] for e in specout_bfs._parse_ledger(ledger)], ["src/a/s.h", "src/b/dump.c"])
        code, _o, err, data = self.collect(elements, "--ledger", str(ledger), "--cochange-candidates", str(cands),
                                           "--cochange-status", str(status))
        self.assertEqual(code, 0, err)
        self.assertEqual([(r["sources"], r["x"], r["y"]) for r in data["sources"]],
                         [(["a"], "src/a/s.h::S", "src/b/dump.c::dump_m2"),
                          (["b"], "", "src/g/g.c::g_cfg::mode"), (["b"], "", "src/d/new.c::fn")])

    def test_r7_trs_constants_match_template(self):
        text = TRS_TEMPLATE.read_text(encoding="utf-8")
        lines = text.splitlines()
        self.assertIn(mod.TRS_NG_HEADING, lines)
        section = text.split(mod.TRS_NG_HEADING + "\n", 1)[1].split("\n## ", 1)[0]
        self.assertTrue(any(mod.TRS_NG_RE.match(ln) for ln in section.splitlines()))
        self.assertIn("| " + " | ".join(mod.TRS_ITEM_COLUMNS) + " |", section)
        items = {c[0]: c[1] for c in (mod.split_row(ln) for ln in section.splitlines() if ln.startswith("| "))}
        for name in (mod.TRS_ITEM_CONFIRM, mod.TRS_ITEM_CAUSE, mod.TRS_ITEM_DESIGN_IMPACT):
            self.assertIn(name, items)
        options = items[mod.TRS_ITEM_DESIGN_IMPACT].split(mod.TRS_CHOICE_SEP)
        self.assertTrue(options[0].startswith(mod.TRS_IMPACT_YES))
        self.assertTrue(mod.TRS_IMPACT_PLACE_RE.match(options[0]))
        self.assertEqual(mod.TRS_GLOB.format(cr="CR-1"), "TRS-CR-1-*.md")
        # テンプレートのままの NG は (c) に出ない
        trs = self.work / "trs"
        write(trs / "TRS-CR-1-01.md", text)
        code, _o, err, data = self.collect(self.elements([]), "--trs-dir", str(trs))
        self.assertEqual(code, 0, err)
        self.assertEqual(data["sources"], [])

    def test_r8_hypotheses_sample_through_load_hypotheses(self):
        import impact_hypotheses as ih
        hyp = self.hypotheses([th.fact()], [th.hyp(), th.hyp(hid="H-002", origin="知見 CC-001")])
        self.assertEqual(len(ih.load_hypotheses(hyp)["hypotheses"]), 2)
        code, out, err, data = self.collect(self.elements([el("src/b/dump.c", "dump_s")]), "--hypotheses", str(hyp))
        self.assertEqual(code, 0, err)
        self.assertEqual([(r["x"], r["kind"], r["y"]) for r in data["sources"]],
                         [("src/a/s.h::S::f", "データ", "src/b/dump.c::dump_s")])
        self.assertEqual([r["cc_id"] for r in data["reconfirm"]], ["CC-001"])

    def test_collect_to_upsert_end_to_end(self):
        hyp = self.hypotheses([th.fact(target="`src/a/s.h::S`", tk="型", change="変更")],
                              [th.hyp(user="`src/b/dump.c::dump_s`")])
        code, out, err, data = self.collect(self.elements([el("src/b/dump.c", "dump_s")]), "--hypotheses", str(hyp))
        self.assertEqual(code, 0, err)
        self.write_proposals(prow("repo-a-S001", y="`src/b/dump.c::dump_s`"))
        code, out, err = self.upsert(sources=self.work / "sources.json")
        self.assertEqual((code, out["added"]), (0, 1), err)
        r = mod.load_relations(self.know)[0]
        self.assertEqual((r["found_in"], r["source"]), ("影響仮説", "CR-1 / SPO 影響仮説"))


if __name__ == "__main__":
    unittest.main()
