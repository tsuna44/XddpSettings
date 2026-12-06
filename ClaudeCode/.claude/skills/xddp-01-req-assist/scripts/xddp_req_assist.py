"""
xddp_req_assist.py — 要求書作成支援（/xddp-01-req-assist）の種別の定義の解決・検査と、入力・下書きの機械検査

種別の定義は `../kinds/{name}.json`（組み込みだけ）。読むのはこのスクリプトだけ。
開発モード（change/new/defect）ごとに対応する種別の定義を1つ持てる（無い開発モードは種別なし）。
標準ライブラリのみに依存する。

Usage:
  python3 xddp_req_assist.py resolve     --mode M [--cr CR]
  python3 xddp_req_assist.py info        --workspace-root W --cr-path C
  python3 xddp_req_assist.py check-input --workspace-root W --cr-path C
  python3 xddp_req_assist.py check-draft --workspace-root W --cr-path C
  python3 xddp_req_assist.py validate

サブコマンド（出力はすべて stdout の JSON 1オブジェクト）:
  resolve     開発モード M に対応する種別の定義を {"kind": {...} | null, "warnings": [...]} で出す。
              定義のテンプレートのパスは絶対パスに展開する。--cr を渡すと input.file・report.file の
              `{CR}` を置き換える。
  info        CR の開発モード（xddp_config.py の cr-mode と同じ解決）と種別を解決し、要求書作成支援が
              使う値（大文字のキー。下記）を出す。種別が無ければ "KIND": null。
              DEVELOPMENT_MODE, KIND, ASSIST_AGENT, DOCUMENT_TYPE, INPUT_FILE, INPUT_TEMPLATE_FILE,
              REPORT_FILE, REPORT_TEMPLATE_FILE, DETAIL_DIR, REVIEW_OUTPUT_FILE, REQ_FILE,
              REQ_REQUIRED, STOP_DECISION, REFERENCE_DOCS, WARNINGS
              REFERENCE_DOCS は `01_requirements/req-assist/` 直下のファイルのうち入力・報告以外（隠しファイルを除く）。
  check-input 入力ファイルの有無と、プレースホルダー（`{…}`）が残る節を {"exists", "input_file",
              "unfilled_sections", "warnings", "errors"} で出す。`## ` の節ごとに見る。見出しに「（任意）」を
              含む節・「変更履歴」の節・最初の `## ` より前（メタデータ）・引用（`>` 始まり）の行は見ない。
  check-draft REQ（`01_requirements/REQ-{CR}.md`）について、定義の req_required の小見出しが指定の節の中に
              あるか、その中にプレースホルダー（`{…}`）が残っていないかを {"ok", "req_file", "missing",
              "placeholders", "warnings", "errors"} で出す。引用の行は見ない。「（未決）」は欠けとしない。
  validate    すべての種別の定義を検査し {"ok", "kinds": [{"file","name","errors"}], "errors": [...]} を出す
              （キー・値・テンプレートとエージェント定義の実在・開発モードの重複・development_mode が
              VALID_DEVELOPMENT_MODES にあるか・stop_decision.item が報告のテンプレートにあるか・
              reviewer-checklists/{document_type}.md の実在・エージェント定義の Inputs に入力の契約のキーが
              書かれているか〔調査エージェントは ASSIST_AGENT_KEYS、下書きエージェント DRAFT_AGENT は
              DRAFT_AGENT_KEYS〕）。

定義の誤りの扱い（resolve・info・check-input・check-draft）: その CR（resolve は M）の開発モードに対応する
定義に誤りがある・対応する定義が2つ以上あるときだけ終了コード 1（出力の "errors" に理由）。
ほかの種別の定義の誤り・読めない定義は "warnings" に入れて続ける。

終了コード: 0=成功 / 1=対応する定義の誤り・check-draft の欠けか残り・validate の誤り
            / 2=使用法エラー（argparse 既定）。
"""

import argparse
import json
import re
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent
SKILLS_ROOT = SKILL_DIR.parent
KINDS_DIR = SKILL_DIR / "kinds"
AGENTS_DIR = SKILLS_ROOT.parent / "agents"
CHECKLISTS_DIR = SKILLS_ROOT / "xddp-common" / "reviewer-checklists"

sys.path.insert(0, str(SKILLS_ROOT / "xddp-common" / "scripts"))
from xddp_config import VALID_DEVELOPMENT_MODES, resolve_dev_mode  # noqa: E402

ASSIST_SUBDIR = "req-assist"
DRAFT_AGENT = "xddp-req-draft-agent"
# 調査エージェント（定義の agent）の入力の契約。FIX_STRATEGY・ADDITIONAL_FIXES は ## Review Loop が足す
ASSIST_AGENT_KEYS = (
    "MODE", "CR_NUMBER", "CR_PATH", "INPUT_FILE", "REFERENCE_DOCS", "REPORT_FILE", "DETAIL_DIR",
    "TEMPLATE_FILE", "REPO_PATHS", "TODAY", "REVIEW_FILE", "FIX_STRATEGY", "ADDITIONAL_FIXES",
)
# 下書きエージェントの入力の契約
DRAFT_AGENT_KEYS = (
    "MODE", "CR_NUMBER", "CR_PATH", "TODAY", "INPUT_FILE", "REFERENCE_DOCS", "REPORT_FILE",
    "DETAIL_DIR", "REPORT_TEMPLATE_FILE", "REQ_TEMPLATE_FILE", "REQ_REQUIRED", "OUTPUT_FILE",
    "CHECK_DRAFT_RESULT",
)

TOP_KEYS = {
    "name": str, "description": str, "development_mode": str, "input": dict, "agent": str,
    "report": dict, "req_required": list, "stop_decision": dict,
}
INPUT_KEYS = {"template": str, "file": str}
REPORT_KEYS = {"template": str, "file": str, "detail_dir": str, "document_type": str}
REQ_REQUIRED_KEYS = {"section": str, "heading": str}
STOP_KEYS = {"item": str, "stop_answer": str}

NAME_RE = re.compile(r"^[a-z0-9-]+$")
DOCTYPE_RE = re.compile(r"^[A-Z]+$")
FILE_RE = re.compile(r"^[A-Za-z0-9_.{}-]+\.md$")
DIR_RE = re.compile(r"^[a-z0-9_-]+$")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
PLACEHOLDER_RE = re.compile(r"\{[^{}\n]+\}")
CODE_SPAN_RE = re.compile(r"`[^`\n]*`")
INPUT_KEY_RE = re.compile(r"`([A-Z][A-Z0-9_]*)`")


# ---------------------------------------------------------------------------
# 定義の読み込みと検査
# ---------------------------------------------------------------------------

def _check_keys(obj, spec: dict, where: str) -> list:
    errors = []
    if not isinstance(obj, dict):
        return [f"{where} はオブジェクトでなければなりません"]
    for k in obj:
        if k not in spec:
            errors.append(f"{where} に知らないキー `{k}` があります")
    for k, typ in spec.items():
        if k not in obj:
            errors.append(f"{where} にキー `{k}` がありません")
        elif not isinstance(obj[k], typ) or (typ is str and not obj[k].strip()):
            errors.append(f"{where}.{k} の値が正しくありません（{typ.__name__}）")
    return errors


def check_definition(doc, stem: str) -> list:
    """形と実在の検査（validate の深い検査は含まない）。"""
    errors = _check_keys(doc, TOP_KEYS, "定義")
    if errors and not isinstance(doc, dict):
        return errors
    if isinstance(doc.get("name"), str) and doc["name"] != stem:
        errors.append(f"name `{doc['name']}` がファイル名 `{stem}` と違います")
    if isinstance(doc.get("name"), str) and not NAME_RE.match(doc["name"]):
        errors.append("name は小文字・数字・ハイフンだけにしてください")
    mode = doc.get("development_mode")
    if isinstance(mode, str) and mode not in VALID_DEVELOPMENT_MODES:
        errors.append(f"development_mode `{mode}` は開発モードの値（{'/'.join(VALID_DEVELOPMENT_MODES)}）にありません")
    if isinstance(doc.get("input"), dict):
        errors += _check_keys(doc["input"], INPUT_KEYS, "input")
    if isinstance(doc.get("report"), dict):
        errors += _check_keys(doc["report"], REPORT_KEYS, "report")
        dt = doc["report"].get("document_type")
        if isinstance(dt, str) and not DOCTYPE_RE.match(dt):
            errors.append("report.document_type は大文字の英字だけにしてください")
        dd = doc["report"].get("detail_dir")
        if isinstance(dd, str) and not DIR_RE.match(dd):
            errors.append("report.detail_dir は小文字・数字・ハイフン・下線だけにしてください")
    for part in ("input", "report"):
        sub = doc.get(part)
        if not isinstance(sub, dict):
            continue
        f = sub.get("file")
        if isinstance(f, str) and not FILE_RE.match(f):
            errors.append(f"{part}.file `{f}` はファイル名（.md）にしてください")
        tpl = sub.get("template")
        if isinstance(tpl, str) and not (SKILL_DIR / tpl).is_file():
            errors.append(f"{part}.template `{tpl}` がありません（{SKILL_DIR / tpl}）")
    if isinstance(doc.get("input"), dict) and isinstance(doc.get("report"), dict):
        if doc["input"].get("file") == doc["report"].get("file"):
            errors.append("input.file と report.file が同じです")
    rr = doc.get("req_required")
    if isinstance(rr, list):
        if not rr:
            errors.append("req_required が空です")
        for i, item in enumerate(rr):
            errors += _check_keys(item, REQ_REQUIRED_KEYS, f"req_required[{i}]")
    if isinstance(doc.get("stop_decision"), dict):
        errors += _check_keys(doc["stop_decision"], STOP_KEYS, "stop_decision")
    agent = doc.get("agent")
    if isinstance(agent, str) and not (AGENTS_DIR / f"{agent}.md").is_file():
        errors.append(f"agent `{agent}` のエージェント定義がありません（{AGENTS_DIR / (agent + '.md')}）")
    return errors


def load_all() -> list:
    """[(path, doc | None, errors)]。ファイル名順。"""
    out = []
    if not KINDS_DIR.is_dir():
        return out
    for p in sorted(KINDS_DIR.glob("*.json")):
        try:
            doc = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
            out.append((p, None, [f"読めません: {e}"]))
            continue
        out.append((p, doc, check_definition(doc, p.stem)))
    return out


def find_kind(mode: str):
    """(doc | None, errors, warnings)。errors は mode に対応する定義の誤りだけ。"""
    matches, errors, warnings = [], [], []
    for p, doc, errs in load_all():
        doc_mode = doc.get("development_mode") if isinstance(doc, dict) else None
        if doc_mode == mode:
            matches.append(p)
            if errs:
                errors += [f"{p.name}: {e}" for e in errs]
            else:
                found = doc
        elif errs:
            warnings += [f"種別の定義 {p.name} に誤りがあります（開発モード {mode} には使いません）: {e}" for e in errs]
    if len(matches) > 1:
        errors.append(f"開発モード {mode} に対応する定義が2つ以上あります: {', '.join(m.name for m in matches)}")
    if errors or not matches:
        return None, errors, warnings
    return found, [], warnings


def expand(doc: dict, cr: str | None) -> dict:
    d = json.loads(json.dumps(doc))
    for part in ("input", "report"):
        d[part]["template"] = str((SKILL_DIR / d[part]["template"]).resolve())
        if cr:
            d[part]["file"] = d[part]["file"].replace("{CR}", cr)
    return d


# ---------------------------------------------------------------------------
# Markdown の節
# ---------------------------------------------------------------------------

def _headings(lines):
    """[(idx, level, text)]。コードフェンスの中は除く。"""
    out, fence = [], False
    for i, line in enumerate(lines):
        if line.strip().startswith("```"):
            fence = not fence
            continue
        if fence:
            continue
        m = HEADING_RE.match(line)
        if m:
            out.append((i, len(m.group(1)), m.group(2)))
    return out


def _section_range(lines, heads, pos):
    """heads[pos] の節の本文の (start, end)。"""
    idx, level, _ = heads[pos]
    end = len(lines)
    for j in range(pos + 1, len(heads)):
        if heads[j][1] <= level:
            end = heads[j][0]
            break
    return idx + 1, end


def _placeholders(lines, start, end):
    found, fence = [], False
    for i in range(start, end):
        line = lines[i]
        if line.strip().startswith("```"):
            fence = not fence
            continue
        if fence or line.lstrip().startswith(">"):
            continue
        body = CODE_SPAN_RE.sub("", line)
        for m in PLACEHOLDER_RE.finditer(body):
            found.append({"line": i + 1, "text": m.group(0)})
    return found


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip())


# ---------------------------------------------------------------------------
# サブコマンド
# ---------------------------------------------------------------------------

def _print(obj) -> None:
    print(json.dumps(obj, ensure_ascii=False))


def _cr_context(args):
    """(info dict, exit_code)。"""
    ws, cr_path = Path(args.workspace_root), Path(args.cr_path)
    mode = resolve_dev_mode(ws, cr_path)
    out = {"DEVELOPMENT_MODE": mode["DEVELOPMENT_MODE"], "KIND": None, "WARNINGS": list(mode["WARNINGS"]),
           "errors": []}
    doc, errors, warnings = find_kind(mode["DEVELOPMENT_MODE"])
    out["WARNINGS"] += warnings
    if errors:
        out["errors"] = errors
        return out, 1
    if doc is None:
        return out, 0
    cr = cr_path.name
    d = expand(doc, cr)
    req_dir = cr_path / "01_requirements"
    assist = req_dir / ASSIST_SUBDIR
    input_file = assist / d["input"]["file"]
    report_file = assist / d["report"]["file"]
    refs = []
    if assist.is_dir():
        for p in sorted(assist.iterdir()):
            if p.is_file() and not p.name.startswith(".") and p.name not in (input_file.name, report_file.name):
                refs.append(str(p))
    out.update({
        "KIND": d["name"],
        "ASSIST_AGENT": d["agent"],
        "DOCUMENT_TYPE": d["report"]["document_type"],
        "INPUT_FILE": str(input_file),
        "INPUT_TEMPLATE_FILE": d["input"]["template"],
        "REPORT_FILE": str(report_file),
        "REPORT_TEMPLATE_FILE": d["report"]["template"],
        "DETAIL_DIR": str(assist / d["report"]["detail_dir"]),
        "REVIEW_OUTPUT_FILE": str(assist / "review" / f"{d['report']['document_type'].lower()}-review.md"),
        "REQ_FILE": str(req_dir / f"REQ-{cr}.md"),
        "REQ_REQUIRED": d["req_required"],
        "STOP_DECISION": d["stop_decision"],
        "REFERENCE_DOCS": refs,
    })
    return out, 0


def cmd_resolve(args) -> None:
    if args.mode not in VALID_DEVELOPMENT_MODES:
        _print({"kind": None, "warnings": [], "errors": [f"開発モード `{args.mode}` は認識できません"]})
        sys.exit(1)
    doc, errors, warnings = find_kind(args.mode)
    if errors:
        _print({"kind": None, "warnings": warnings, "errors": errors})
        sys.exit(1)
    _print({"kind": expand(doc, args.cr) if doc else None, "warnings": warnings, "errors": []})


def cmd_info(args) -> None:
    out, code = _cr_context(args)
    _print(out)
    sys.exit(code)


def cmd_check_input(args) -> None:
    ctx, code = _cr_context(args)
    res = {"exists": False, "input_file": None, "unfilled_sections": [], "warnings": ctx["WARNINGS"],
           "errors": ctx["errors"]}
    if code:
        _print(res)
        sys.exit(code)
    if ctx["KIND"] is None:
        res["errors"] = [f"開発モード {ctx['DEVELOPMENT_MODE']} には要求書作成支援の種別がありません"]
        _print(res)
        sys.exit(1)
    path = Path(ctx["INPUT_FILE"])
    res["input_file"] = str(path)
    if not path.is_file():
        _print(res)
        return
    res["exists"] = True
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as e:
        res["warnings"].append(f"入力ファイルを読めません: {e}")
        _print(res)
        return
    heads = _headings(lines)
    for pos, (_, level, text) in enumerate(heads):
        if level != 2 or "（任意）" in text or text.endswith("変更履歴"):
            continue
        start, end = _section_range(lines, heads, pos)
        if _placeholders(lines, start, end):
            res["unfilled_sections"].append(text)
    _print(res)


def cmd_check_draft(args) -> None:
    ctx, code = _cr_context(args)
    res = {"ok": False, "req_file": None, "missing": [], "placeholders": [], "warnings": ctx["WARNINGS"],
           "errors": ctx["errors"]}
    if code:
        _print(res)
        sys.exit(code)
    if ctx["KIND"] is None:
        res["errors"] = [f"開発モード {ctx['DEVELOPMENT_MODE']} には要求書作成支援の種別がありません"]
        _print(res)
        sys.exit(1)
    path = Path(ctx["REQ_FILE"])
    res["req_file"] = str(path)
    if not path.is_file():
        res["errors"] = [f"REQ がありません: {path}"]
        _print(res)
        sys.exit(1)
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as e:
        res["errors"] = [f"REQ を読めません: {e}"]
        _print(res)
        sys.exit(1)
    heads = _headings(lines)
    for item in ctx["REQ_REQUIRED"]:
        sec, sub = _norm(item["section"]), _norm(item["heading"])
        spos = next((k for k, h in enumerate(heads) if _norm(h[2]) == sec), None)
        if spos is None:
            res["missing"].append({"section": item["section"], "heading": item["heading"],
                                   "reason": "節がありません"})
            continue
        s_start, s_end = _section_range(lines, heads, spos)
        hpos = next((k for k, h in enumerate(heads)
                     if s_start <= h[0] < s_end and h[1] > heads[spos][1] and _norm(h[2]) == sub), None)
        if hpos is None:
            res["missing"].append({"section": item["section"], "heading": item["heading"],
                                   "reason": "小見出しが節の中にありません"})
            continue
        h_start, h_end = _section_range(lines, heads, hpos)
        for ph in _placeholders(lines, h_start, h_end):
            res["placeholders"].append({"section": item["section"], "heading": item["heading"], **ph})
    res["ok"] = not res["missing"] and not res["placeholders"]
    _print(res)
    if not res["ok"]:
        sys.exit(1)


def _agent_input_keys(path: Path) -> set:
    """`### Inputs (provided by the caller)`・`### Optional Inputs…` の節の宣言キー。"""
    keys, section = set(), False
    for line in path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if s.startswith("#"):
            low = s.lower()
            section = ("inputs (provided by the caller)" in low) or ("optional input" in low)
            continue
        if section and s.startswith("- "):
            keys.update(INPUT_KEY_RE.findall(line.split(":", 1)[0]))
    return keys


def _missing_contract(agent: str, required) -> list:
    path = AGENTS_DIR / f"{agent}.md"
    if not path.is_file():
        return [f"エージェント定義 {path} がありません"]
    have = _agent_input_keys(path)
    return [f"{agent} の Inputs に `{k}` がありません" for k in required if k not in have]


def cmd_validate(args) -> None:
    kinds, global_errors, modes = [], [], {}
    for p, doc, errs in load_all():
        errs = list(errs)
        name = doc.get("name") if isinstance(doc, dict) else None
        if isinstance(doc, dict) and not errs:
            modes.setdefault(doc["development_mode"], []).append(p.name)
            errs += _missing_contract(doc["agent"], ASSIST_AGENT_KEYS)
            tpl = SKILL_DIR / doc["report"]["template"]
            if doc["stop_decision"]["item"] not in tpl.read_text(encoding="utf-8"):
                errs.append(f"stop_decision.item `{doc['stop_decision']['item']}` が報告のテンプレートにありません")
            cl = CHECKLISTS_DIR / f"{doc['report']['document_type']}.md"
            if not cl.is_file():
                errs.append(f"レビューのチェックリスト {cl} がありません")
        kinds.append({"file": p.name, "name": name, "errors": errs})
    for mode, files in modes.items():
        if len(files) > 1:
            global_errors.append(f"開発モード {mode} に対応する定義が2つ以上あります: {', '.join(files)}")
    global_errors += _missing_contract(DRAFT_AGENT, DRAFT_AGENT_KEYS)
    ok = not global_errors and all(not k["errors"] for k in kinds)
    _print({"ok": ok, "kinds": kinds, "errors": global_errors})
    if not ok:
        sys.exit(1)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("resolve", help="開発モードに対応する種別の定義を出す")
    p.add_argument("--mode", required=True, help="開発モード（change/new/defect）")
    p.add_argument("--cr", default=None, help="CR 番号（input.file・report.file の {CR} を置き換える）")
    p.set_defaults(func=cmd_resolve)

    for name, func, hlp in (("info", cmd_info, "CR の種別と要求書作成支援が使う値を出す"),
                            ("check-input", cmd_check_input, "入力ファイルの記入を確かめる"),
                            ("check-draft", cmd_check_draft, "REQ の下書きの必須小見出しを確かめる")):
        p = sub.add_parser(name, help=hlp)
        p.add_argument("--workspace-root", required=True, help="xddp.config.md を置くディレクトリ")
        p.add_argument("--cr-path", required=True, help="CR フォルダ")
        p.set_defaults(func=func)

    p = sub.add_parser("validate", help="すべての種別の定義を検査する")
    p.set_defaults(func=cmd_validate)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
