"""
xddp_req_assist.py — 要求書作成支援（/xddp-01-req-assist）の種別の定義の解決・検査と、調査の状態の判定・記録の機械処理

種別の定義は `../kinds/{name}.json`（組み込みだけ）。読むのはこのスクリプトだけ。
開発モード（change/new/defect）ごとに対応する種別の定義を1つ持てる（無い開発モードは種別なし）。
スクリプトは種別名で分岐しない（種別ごとに違う値は定義から受け取る）。標準ライブラリのみに依存する。

Usage:
  python3 xddp_req_assist.py resolve       --mode M [--cr CR]
  python3 xddp_req_assist.py info          --workspace-root W --cr-path C
  python3 xddp_req_assist.py check-input   --workspace-root W --cr-path C
  python3 xddp_req_assist.py check-draft   --workspace-root W --cr-path C
  python3 xddp_req_assist.py state         --workspace-root W --cr-path C
  python3 xddp_req_assist.py baseline      --workspace-root W --cr-path C
  python3 xddp_req_assist.py trial-new     --workspace-root W --cr-path C --purpose NAME [--today YYYY-MM-DD]
  python3 xddp_req_assist.py trials        --workspace-root W --cr-path C
  python3 xddp_req_assist.py changes       --workspace-root W --cr-path C
  python3 xddp_req_assist.py confirm       --workspace-root W --cr-path C --today YYYY-MM-DD
  python3 xddp_req_assist.py clear-confirm --workspace-root W --cr-path C
  python3 xddp_req_assist.py handoff-note  --workspace-root W --cr-path C --new-cr NEW [--force]
  python3 xddp_req_assist.py case-search   --workspace-root W --cr-path C [--query TEXT ...]
  python3 xddp_req_assist.py case-params   --workspace-root W --cr-path C [--status S] --today YYYY-MM-DD
  python3 xddp_req_assist.py case-promote  --workspace-root W --cr-path C
  python3 xddp_req_assist.py req-section   --req-file REQ --section TITLE
  python3 xddp_req_assist.py validate

サブコマンド（出力はすべて stdout の JSON 1オブジェクト）:
  resolve       開発モード M に対応する種別の定義を {"kind": {...} | null, "warnings": [...]} で出す。
                定義のテンプレートのパス（input.template・report.template・report.*_template）は絶対パスに
                展開する。--cr を渡すと input.file・report.file の `{CR}` を置き換える。
  info          CR の開発モード（xddp_config.py の cr-mode と同じ解決）と種別を解決し、要求書作成支援が
                使う値（大文字のキー）を出す。種別が無ければ "KIND": null。
                DEVELOPMENT_MODE, KIND, ASSIST_AGENT, DOCUMENT_TYPE, INPUT_FILE, INPUT_TEMPLATE_FILE,
                REPORT_FILE, REPORT_TEMPLATE_FILE, FLOW_FILE, FLOW_TEMPLATE_FILE, HISTORY_FILE, DETAIL_FILES,
                TRIALS_DIR, TRIAL_FILES, WORK_DIR, REFS_DIR, REFERENCE_DOCS, REFERENCE_DOCS_READABLE,
                REFERENCE_DOCS_LARGE, KNOWLEDGE, TIDY_SUGGEST_LINES, REVIEW_OUTPUT_FILE, REQ_FILE,
                REQ_REQUIRED, STOP_DECISION, CASE_FILE, CASE_TEMPLATE_FILE, WARNINGS
                - CASE_FILE・CASE_TEMPLATE_FILE は定義に任意のキー case があるときだけ値を持つ（無ければ null）。
                - REFERENCE_DOCS は `req-assist/refs/` の下のすべてのファイル（サブフォルダを含む。隠しファイルを除く）。
                  READABLE は UTF-8 で読めて READABLE_MAX_LINES 行以下かつ READABLE_MAX_CHARS 文字以下のもの、LARGE はそれ以外。
                - FLOW_FILE・HISTORY_FILE・DETAIL_FILES・試行ファイルの名前は、report.file の拡張子の前に `-{名前}` を
                  付けた形（defect は RCA-{CR}-flow.md・RCA-{CR}-history.md・RCA-{CR}-hypothesis-H{n}.md・
                  trials/RCA-{CR}-T{n}-{目的}.md）。DETAIL_FILES は flow・history 以外。TRIAL_FILES は trials/ 直下だけ。
                - KNOWLEDGE は repo ごとに1行 `{repo}: specs=… latest=… catalog=… knowledge=…`（リポジトリが2つ以上なら
                  `cross: specs=… latest=…` も）。無いパスは書かない。xddp.config.md は xddp_config.py で読む。
                - `req-assist/` 直下に入力・報告・報告の名前に `-{名前}` を付けた形のどれにも当たらないファイルがあれば WARNINGS。
  check-input   入力ファイルの有無と、プレースホルダー（`{…}`）が残る節を {"exists", "input_file",
                "unfilled_sections", "warnings", "errors"} で出す。`## ` の節ごとに見る。見出しに「（任意）」を
                含む節・「変更履歴」の節・最初の `## ` より前（メタデータ）・引用（`>` 始まり）の行は見ない。
  check-draft   REQ（`01_requirements/REQ-{CR}.md`）について、定義の req_required の小見出しが指定の節の中に
                あるか、その中にプレースホルダー（`{…}`）が残っていないかを {"ok", "req_file", "missing",
                "placeholders", "warnings", "errors"} で出す。引用の行は見ない。「（未決）」は欠けとしない。
  state         報告・経緯（history）・試行・REQ を読んで、調査の状態と再実行で選べる始め方を出す（書き込まない）。
                {"KIND", "state", "ask", "options", "stop_decided", "stop_action", "confirmed_hypotheses",
                "decisions_answered", "conclusion_ready", "carryable_instructions", "waiting_trials", "untidied",
                "tidy_suggested", "history_tail_start_line", "history_next_entry", "history_next_tidy",
                "history_lines_since_tidy", "changes_counts", "warnings"}。種別の無い CR では KIND・state が null。
  baseline      `work/baseline-changes.json`（repo ごとの作業ツリーの変更ファイル・コミット・ブランチ）と HISTORY_FILE
                （定義の history_template の写し）のうち、無いものだけ作る。あるものは書き換えない。
  trial-new     NAME（^[a-z0-9-]{1,20}$）を確かめ、次の番号の試行ファイル（定義の trial_template の写し）と
                同じ名前のフォルダを trials/ に作る。名前の誤りは終了コード 1。
  trials        試行ファイルごとの状態（取り込み済み／結果あり／観測待ち（人）／準備済み）を出す。
  changes       試行の台帳（試行ファイルの「4. 母体への一時的な変更」）と VCS の差分を照らし、ledger・unrecorded・
                not_cleaned・maybe_cleaned・unverified・baseline_changed・warnings を出す。
  confirm       報告の判断節の決まった行の「確定」欄だけに `✅ {TODAY}` を書く。判断節がそろわない・答えが
                欠ける（decisions_answered が false）ときは書かずに終了コード 1。
  clear-confirm 報告の判断節の「確定」欄だけを空にする。
  handoff-note  定義の stop_decision.handoff に従い、入力・報告の節と判断の行を写した引き継ぎファイルを
                `req-assist/work/` に作る。{"file", "file_rel", "exists", "new_cr_exists", "missing",
                "empty_rows", "warnings"}。種別の無い CR は終了コード 1。
  case-search   入力・読める参照資料（と --query）から手がかりの文字列（コードスパン・かぎかっこ・引用符の中、識別子らしい語）を
                取り出し、`{DOCS}/defect-cases/DC-*.md` のメタデータの「手がかり」と大文字小文字を区別せずに照らす。
                {"file", "clues", "candidates": [{"file","id","status","matched","repos","modules","cause_type","date"}],
                "warnings"} を出し、同じものを `req-assist/work/case-candidates.json` に書く。`{DOCS}` が無ければ候補は空で warnings。
  case-params   MODE: case の調査エージェントの起動に渡す {"agent", "CASE_FILE", "params", "warnings"} を出す。params のキーは
                CASE_AGENT_KEYS とちょうど同じ。ファイルの値は在るものだけ（無ければ空）。DSN_FILES・TRS_FILES は S が `完了` の
                ときだけ集める。種別・case の定義が無ければ agent・CASE_FILE・params が null（終了コード 0）。
  case-promote  CASE_FILE のメタデータの表の欠け（行が無い・値が空かプレースホルダー・状態が決まった値でない）を確かめ、
                欠けが無ければ `{DOCS}/defect-cases/` に写して索引 index.md を DC-*.md から作り直す。
                {"promoted", "file", "index", "errors", "warnings"}。欠け・CASE_FILE が無い・case の定義が無いときは終了コード 1。
                `{DOCS}` のフォルダが無いときは作らず promoted: false と warnings（終了コード 0）。
  req-section   REQ の見出し TITLE（例: "6. 制約条件"）の節の本文を {"text", "empty", "warnings"} で出す（開発モード・
                種別によらない。工程5 の方式検討・DSN のレビューが使う）。引用（`>`）の行・プレースホルダー（`{…}`）
                だけの箇条・`---`・空行を除き、残りが無いか「なし」だけなら empty: true（text は ""）。
                REQ が無い・節が無いときも empty: true と warnings（終了コード 0）。
  validate      すべての種別の定義を検査し {"ok", "kinds": [{"file","name","errors"}], "errors": [...]} を出す
                （キー・値・テンプレートとエージェント定義の実在・開発モードの重複・development_mode が
                VALID_DEVELOPMENT_MODES にあるか・stop_decision の値が報告のテンプレートにコードスパンとしてあるか・
                handoff の節と行がテンプレートにあるか・reviewer-checklists/{document_type}.md の実在・
                case があれば case.template のメタデータの表の行・CASE_AGENT_KEYS が ASSIST_AGENT_KEYS の部分集合か・
                エージェント定義の Inputs と入力の契約のキーが両方向で一致するか〔調査エージェントは ASSIST_AGENT_KEYS、
                下書きエージェント DRAFT_AGENT は DRAFT_AGENT_KEYS〕）。

設定の読み方: xddp.config.md は xddp_config.py の find_config・parse_raw・build_bundle で読む。見つからない・
読めない・REPOS が空のときは止めず、repo を使う出力を空にして warnings に理由を書く（終了コード 0）。

定義の誤りの扱い（resolve 以外の CR を受けるサブコマンド）: その CR（resolve は M）の開発モードに対応する
定義に誤りがある・対応する定義が2つ以上あるときだけ終了コード 1（出力の "errors" に理由）。
ほかの種別の定義の誤り・読めない定義は "warnings" に入れて続ける。

終了コード: 0=成功 / 1=対応する定義の誤り・check-draft の欠けか残り・validate の誤り・trial-new の名前の誤り・
            confirm できない・種別の無い CR で種別が要るサブコマンド・case-promote の欠け / 2=使用法エラー（argparse 既定）。
"""

import argparse
import datetime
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
from xddp_config import (  # noqa: E402
    VALID_DEVELOPMENT_MODES, build_bundle, find_config, parse_raw, resolve_dev_mode,
)
from md_sections import (  # noqa: E402
    CODE_SPAN_RE, PLACEHOLDER_RE, find_section, headings, join_row, norm, placeholders, section_range, split_row,
    tables,
)
import docs_layout  # noqa: E402
import xddp_vcs  # noqa: E402

ASSIST_SUBDIR = "req-assist"
REFS_SUBDIR = "refs"
TRIALS_SUBDIR = "trials"
WORK_SUBDIR = "work"
BASELINE_FILE = "baseline-changes.json"
DRAFT_AGENT = "xddp-req-draft-agent"
# 調査エージェント（定義の agent）の入力の契約。FIX_STRATEGY・ADDITIONAL_FIXES は ## Review Loop が足す
ASSIST_AGENT_KEYS = (
    "MODE", "CR_NUMBER", "CR_PATH", "INPUT_FILE", "REFERENCE_DOCS_READABLE", "REFERENCE_DOCS_LARGE",
    "REPORT_FILE", "TEMPLATE_FILE", "FLOW_FILE", "FLOW_TEMPLATE_FILE", "HISTORY_FILE", "DETAIL_FILES",
    "TRIAL_FILES", "KNOWLEDGE", "REPO_PATHS", "TODAY", "RESEARCH_REQUEST", "CARRIED_INSTRUCTIONS",
    "REVIEW_FILE", "FIX_STRATEGY", "ADDITIONAL_FIXES",
    "CASE_CANDIDATES", "CASE_FILE", "CASE_TEMPLATE_FILE", "CASE_STATUS", "DSN_FILES", "TRS_FILES",
)
# MODE: case の入力の契約（case-params の params のキー。ASSIST_AGENT_KEYS の部分集合）
CASE_AGENT_KEYS = (
    "MODE", "CR_NUMBER", "CR_PATH", "INPUT_FILE", "REPORT_FILE", "FLOW_FILE", "HISTORY_FILE", "DETAIL_FILES",
    "TRIAL_FILES", "KNOWLEDGE", "TODAY", "CASE_CANDIDATES", "CASE_FILE", "CASE_TEMPLATE_FILE", "CASE_STATUS",
    "DSN_FILES", "TRS_FILES",
)
# 下書きエージェントの入力の契約
DRAFT_AGENT_KEYS = (
    "MODE", "CR_NUMBER", "CR_PATH", "TODAY", "INPUT_FILE", "REFERENCE_DOCS_READABLE", "REPORT_FILE",
    "DETAIL_FILES", "FLOW_FILE", "REPORT_TEMPLATE_FILE", "REQ_TEMPLATE_FILE", "REQ_REQUIRED", "OUTPUT_FILE",
    "CHECK_DRAFT_RESULT",
)

TOP_KEYS = {
    "name": str, "description": str, "development_mode": str, "input": dict, "agent": str,
    "report": dict, "req_required": list, "stop_decision": dict,
}
# 任意のキー（あれば型と中身を見る）
OPTIONAL_TOP_KEYS = {"case": dict}
INPUT_KEYS = {"template": str, "file": str}
CASE_KEYS = {"template": str, "file": str}
REPORT_KEYS = {
    "template": str, "file": str, "document_type": str,
    "flow_template": str, "history_template": str, "trial_template": str,
}
REQ_REQUIRED_KEYS = {"section": str, "heading": str}
STOP_KEYS = {
    "item": str, "continue_answers": list, "stop_answer": str, "handoff_answer": str, "handoff": dict,
}
HANDOFF_KEYS = {
    "development_mode": str, "file": str, "source_label": str, "abort_reason": str,
    "input_sections": list, "report_sections": list, "decision_rows": list,
}

NAME_RE = re.compile(r"^[a-z0-9-]+$")
DOCTYPE_RE = re.compile(r"^[A-Z]+$")
FILE_RE = re.compile(r"^[A-Za-z0-9_.{}-]+\.md$")
INPUT_KEY_RE = re.compile(r"`([A-Z][A-Z0-9_]*)`")
TRIAL_NAME_RE = re.compile(r"^[a-z0-9-]{1,20}$")

# 報告の節（番号）と決まった文
SEC_POLICY = "3"
SEC_HYPOTHESES = "4"
SEC_CAUSE = "6"
SEC_LATERAL = "7"
SEC_DECISIONS = "9"
PENDING_TEXT = "（2c・2d で書く）"
HOLD_PREFIX = "未特定（保留）"
CONFIRM_MARK = "✅"
CONFIRMED_RESULT = "確定"

# 不具合事例
CASE_STATUSES = ("完了", "未完・保留", "未完・直さない", "未完・別の CR で仕様変更")
CASE_META_HEADING = "メタデータ"
CASE_META_ROWS = ("ID", "状態", "手がかり", "リポジトリ", "モジュール", "原因の型", "日付")
CASE_CANDIDATES_FILE = "case-candidates.json"
CASE_FILE_GLOB = "DC-*.md"

# 読む量の目安（エージェントが1回の Read で全部を読める量）
READABLE_MAX_LINES = 2000
READABLE_MAX_CHARS = 20000
# 最後の整理より後の history がこの行数を超えたら整理を持ちかける（根拠のある値ではなく、実測で変える）
TIDY_SUGGEST_LINES = 200

# history の見出し
ENTRY_RE = re.compile(r"^###\s+E-(\d+)（([^）]*)）\s*$")
TIDY_RE = re.compile(r"^##\s+整理\s*#(\d+)（")
DELIM_RE = re.compile(r"^##\s+([^（]+?)（")
D_REDO = "見立てのやり直し"
D_CONCLUDE = "まとめ"
D_DIRECTION_END = "方向性の検討の終わり"
D_RESUME = "調査の再開"
D_RECONCLUDE = "まとめのやり直し"
D_REDIRECT = "方向性の検討の再開"
DELIMS = (D_REDO, D_CONCLUDE, D_DIRECTION_END, D_RESUME, D_RECONCLUDE, D_REDIRECT)
ENTRY_KINDS = ("人", "AI", "試行")

TRIAL_DONE = "取り込み済み"
TRIAL_RESULTS = "結果あり"
TRIAL_WAITING = "観測待ち（人）"
TRIAL_READY = "準備済み"

# 再実行で選べる始め方
OPTIONS = {
    "draft": ("下書きから", "Step 5"),
    "reconfirm": ("確定をやり直す", "Step 4"),
    "review": ("レビューから", "Step 3"),
    "direction_back": ("検討に戻る", "2d"),
    "direction_continue": ("検討の続きから", "2d"),
    "direction": ("方向性の検討から", "2d"),
    "conclude": ("まとめから", "2c"),
    "investigate_back": ("調査に戻る", "2b"),
    "investigate_continue": ("調査の続きから", "2b"),
    "investigate": ("調査から", "2b"),
    "outline": ("見立てから", "2a"),
    "abort": ("中止", None),
}
STATE_OPTIONS = {
    "RQ": ("draft", "reconfirm", "direction_back", "investigate_back", "abort"),
    "S6": ("draft", "reconfirm", "direction_back", "investigate_back", "abort"),
    "S5": ("review", "direction_continue", "conclude", "investigate_back", "abort"),
    "S4": ("direction", "conclude", "investigate_back", "outline", "abort"),
    "SH": ("investigate_continue", "outline", "abort"),
    "S3": ("investigate_continue", "conclude", "outline", "abort"),
    "S2": ("investigate", "outline", "abort"),
    "S1": ("outline", "abort"),
    "S0": (),
}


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


def _str_list_errors(val, where: str) -> list:
    if not isinstance(val, list):
        return []
    if not val:
        return [f"{where} が空です"]
    if not all(isinstance(v, str) and v.strip() for v in val):
        return [f"{where} の要素は空でない文字列にしてください"]
    return []


def _report_template_keys(report: dict) -> list:
    return [k for k in report if k == "template" or k.endswith("_template")]


def check_definition(doc, stem: str) -> list:
    """形と実在の検査（validate の深い検査は含まない）。"""
    if not isinstance(doc, dict):
        return _check_keys(doc, TOP_KEYS, "定義")
    errors = _check_keys({k: v for k, v in doc.items() if k not in OPTIONAL_TOP_KEYS}, TOP_KEYS, "定義")
    for k, typ in OPTIONAL_TOP_KEYS.items():
        if k in doc and not isinstance(doc[k], typ):
            errors.append(f"定義.{k} の値が正しくありません（{typ.__name__}）")
    case = doc.get("case")
    if isinstance(case, dict):
        errors += _check_keys(case, CASE_KEYS, "case")
        cf = case.get("file")
        if isinstance(cf, str) and not FILE_RE.match(cf):
            errors.append(f"case.file `{cf}` はファイル名（.md）にしてください")
        ct = case.get("template")
        if isinstance(ct, str) and not (SKILL_DIR / ct).is_file():
            errors.append(f"case.template `{ct}` がありません（{SKILL_DIR / ct}）")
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
    for part in ("input", "report"):
        sub = doc.get(part)
        if not isinstance(sub, dict):
            continue
        f = sub.get("file")
        if isinstance(f, str) and not FILE_RE.match(f):
            errors.append(f"{part}.file `{f}` はファイル名（.md）にしてください")
        for key in (_report_template_keys(sub) if part == "report" else ["template"]):
            tpl = sub.get(key)
            if isinstance(tpl, str) and not (SKILL_DIR / tpl).is_file():
                errors.append(f"{part}.{key} `{tpl}` がありません（{SKILL_DIR / tpl}）")
    if isinstance(doc.get("input"), dict) and isinstance(doc.get("report"), dict):
        if doc["input"].get("file") == doc["report"].get("file"):
            errors.append("input.file と report.file が同じです")
    rr = doc.get("req_required")
    if isinstance(rr, list):
        if not rr:
            errors.append("req_required が空です")
        for i, item in enumerate(rr):
            errors += _check_keys(item, REQ_REQUIRED_KEYS, f"req_required[{i}]")
    sd = doc.get("stop_decision")
    if isinstance(sd, dict):
        errors += _check_keys(sd, STOP_KEYS, "stop_decision")
        errors += _str_list_errors(sd.get("continue_answers"), "stop_decision.continue_answers")
        if isinstance(sd.get("handoff"), dict):
            ho = sd["handoff"]
            errors += _check_keys(ho, HANDOFF_KEYS, "stop_decision.handoff")
            for k in ("input_sections", "report_sections", "decision_rows"):
                errors += _str_list_errors(ho.get(k), f"stop_decision.handoff.{k}")
            dm = ho.get("development_mode")
            if isinstance(dm, str) and dm not in VALID_DEVELOPMENT_MODES:
                errors.append(f"stop_decision.handoff.development_mode `{dm}` は開発モードの値にありません")
            hf = ho.get("file")
            if isinstance(hf, str) and (not FILE_RE.match(hf) or "{CR}" not in hf):
                errors.append(f"stop_decision.handoff.file `{hf}` は `{{CR}}` を含むファイル名（.md）にしてください")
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
    matches, errors, warnings, found = [], [], [], None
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
    d["input"]["template"] = str((SKILL_DIR / d["input"]["template"]).resolve())
    for key in _report_template_keys(d["report"]):
        d["report"][key] = str((SKILL_DIR / d["report"][key]).resolve())
    if isinstance(d.get("case"), dict):
        d["case"]["template"] = str((SKILL_DIR / d["case"]["template"]).resolve())
    if cr:
        for part in ("input", "report"):
            d[part]["file"] = d[part]["file"].replace("{CR}", cr)
        if isinstance(d.get("case"), dict):
            d["case"]["file"] = d["case"]["file"].replace("{CR}", cr)
        d["stop_decision"]["handoff"]["file"] = d["stop_decision"]["handoff"]["file"].replace("{CR}", cr)
    return d


# ---------------------------------------------------------------------------
# 共通
# ---------------------------------------------------------------------------

def _print(obj) -> None:
    print(json.dumps(obj, ensure_ascii=False))


def _read_lines(path: Path):
    """行の一覧。無い・読めないときは None。"""
    try:
        return path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return None


def _named(report_file: Path, name: str) -> str:
    """report.file の拡張子の前に `-{name}` を付けたファイル名。"""
    return f"{report_file.stem}-{name}{report_file.suffix}"


def _load_config(ws: Path):
    """(bundle | None, 読めなかった理由 | None)。REPOS が空のときも理由を返す（bundle は返す）。"""
    try:
        cp = find_config(Path(ws))
        if cp is None:
            return None, "xddp.config.md が見つかりません"
        bundle, _ = build_bundle(parse_raw(cp.read_text(encoding="utf-8")), cp.parent.resolve())
    except (OSError, UnicodeDecodeError) as e:
        return None, f"xddp.config.md を読めません（{e}）"
    if not bundle["REPOS_MAP"]:
        return bundle, "REPOS が空です"
    return bundle, None


def _repos(bundle):
    """[(repo, 絶対パス)]。"""
    if not bundle:
        return []
    root = Path(bundle["WORKSPACE_ROOT"])
    return [(k, (root / v).resolve()) for k, v in bundle["REPOS_MAP"].items()]


def _knowledge(bundle) -> str:
    if not bundle or not bundle["REPOS_MAP"]:
        return ""
    root = Path(bundle["WORKSPACE_ROOT"])
    docs = Path(bundle["DOCS"])
    latest = root / bundle["XDDP_DIR"] / "latest-specs"
    lines = []
    areas = list(bundle["REPOS_MAP"])
    for area in areas + ([docs_layout.CROSS_AREA] if len(areas) >= 2 else []):
        parts = [("specs", docs_layout.docs_specs_root(docs, area)),
                 ("latest", docs_layout.latest_specs_root(latest, area))]
        if area != docs_layout.CROSS_AREA:
            parts += [("catalog", docs_layout.module_catalog_file(docs, area)),
                      ("knowledge", docs_layout.code_knowledge_dir(docs, area))]
        have = [f"{k}={p}{'/' if p.is_dir() else ''}" for k, p in parts if p.exists()]
        if have:
            lines.append(f"{area}: {' '.join(have)}")
    return "\n".join(lines)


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
    flow_file = assist / _named(report_file, "flow")
    history_file = assist / _named(report_file, "history")
    refs_dir = assist / REFS_SUBDIR
    trials_dir = assist / TRIALS_SUBDIR
    case_file = assist / d["case"]["file"] if isinstance(d.get("case"), dict) else None

    refs, readable, large = [], [], []
    if refs_dir.is_dir():
        for p in sorted(refs_dir.rglob("*")):
            if not p.is_file() or any(part.startswith(".") for part in p.relative_to(refs_dir).parts):
                continue
            refs.append(str(p))
            try:
                text = p.read_text(encoding="utf-8")
                ok = len(text) <= READABLE_MAX_CHARS and len(text.splitlines()) <= READABLE_MAX_LINES
            except (OSError, UnicodeDecodeError):
                ok = False
            (readable if ok else large).append(str(p))

    prefix = report_file.stem + "-"
    details, stray = [], []
    if assist.is_dir():
        for p in sorted(assist.iterdir()):
            if not p.is_file() or p.name.startswith("."):
                continue
            if p.name.startswith(prefix) and p.suffix == report_file.suffix:
                if p.name not in (flow_file.name, history_file.name):
                    details.append(str(p))
            elif p.name not in (input_file.name, report_file.name) and not (case_file and p.name == case_file.name):
                stray.append(p.name)
    for name in stray:
        out["WARNINGS"].append(f"`{REFS_SUBDIR}/` に置かないと調査に渡りません: {name}")

    bundle, reason = _load_config(ws)
    if reason:
        out["WARNINGS"].append(f"設定を読めませんでした: {reason}。KNOWLEDGE は空です")

    out.update({
        "KIND": d["name"],
        "ASSIST_AGENT": d["agent"],
        "DOCUMENT_TYPE": d["report"]["document_type"],
        "INPUT_FILE": str(input_file),
        "INPUT_TEMPLATE_FILE": d["input"]["template"],
        "REPORT_FILE": str(report_file),
        "REPORT_TEMPLATE_FILE": d["report"]["template"],
        "FLOW_FILE": str(flow_file),
        "FLOW_TEMPLATE_FILE": d["report"]["flow_template"],
        "HISTORY_FILE": str(history_file),
        "DETAIL_FILES": details,
        "TRIALS_DIR": str(trials_dir),
        "TRIAL_FILES": [str(p) for _, _, p in _trial_files(trials_dir, report_file)],
        "WORK_DIR": str(assist / WORK_SUBDIR),
        "REFS_DIR": str(refs_dir),
        "REFERENCE_DOCS": refs,
        "REFERENCE_DOCS_READABLE": readable,
        "REFERENCE_DOCS_LARGE": large,
        "KNOWLEDGE": _knowledge(bundle) if not reason else "",
        "TIDY_SUGGEST_LINES": TIDY_SUGGEST_LINES,
        "REVIEW_OUTPUT_FILE": str(assist / "review" / f"{d['report']['document_type'].lower()}-review.md"),
        "REQ_FILE": str(req_dir / f"REQ-{cr}.md"),
        "REQ_REQUIRED": d["req_required"],
        "STOP_DECISION": d["stop_decision"],
        "CASE_FILE": str(case_file) if case_file else None,
        "CASE_TEMPLATE_FILE": d["case"]["template"] if case_file else None,
    })
    out["_doc"] = d
    out["_bundle"] = bundle
    out["_config_reason"] = reason
    return out, 0


def _public(ctx: dict) -> dict:
    return {k: v for k, v in ctx.items() if not k.startswith("_")}


def _require_kind(args, res: dict):
    """(ctx | None)。種別の解決に失敗・種別なしなら res に errors を入れて出力し終了する。"""
    ctx, code = _cr_context(args)
    res.setdefault("warnings", [])
    res["warnings"] = ctx["WARNINGS"] + res["warnings"]
    if code:
        res["errors"] = ctx["errors"]
        _print(res)
        sys.exit(code)
    if ctx["KIND"] is None:
        res["errors"] = [f"開発モード {ctx['DEVELOPMENT_MODE']} には要求書作成支援の種別がありません"]
        _print(res)
        sys.exit(1)
    return ctx


# ---------------------------------------------------------------------------
# 報告の読み取り
# ---------------------------------------------------------------------------

def _section_pos(heads, num: str):
    pat = re.compile(rf"^{re.escape(num)}\.\s")
    return next((k for k, h in enumerate(heads) if h[1] == 2 and pat.match(norm(h[2]))), None)


def _body(lines, start, end) -> list:
    """引用・コードフェンス・空行・区切り線を除いた本文の行。"""
    out, fence = [], False
    for i in range(start, end):
        s = lines[i].strip()
        if s.startswith("```"):
            fence = not fence
            continue
        if fence or not s or s.startswith(">") or s == "---":
            continue
        out.append(s)
    return out


def _section_body(lines, num: str):
    """節の本文の行（_body）。節が無ければ None。"""
    heads = headings(lines)
    pos = _section_pos(heads, num)
    if pos is None:
        return None
    return _body(lines, *section_range(lines, heads, pos))


def _col(header, name: str, prefix: bool = False):
    for i, h in enumerate(header):
        if (h.startswith(name) if prefix else h == name):
            return i
    return None


def _cell(cells, i) -> str:
    return cells[i].strip() if i is not None and i < len(cells) else ""


def _decision_table(lines):
    heads = headings(lines)
    pos = _section_pos(heads, SEC_DECISIONS)
    if pos is None:
        return None
    s, e = section_range(lines, heads, pos)
    for tb in tables(lines, s, e):
        h = tb["header"]
        if h and h[0] == "#" and _col(h, "確定", True) is not None:
            return tb
    return None


def _required_decision_ids(template: Path) -> list:
    lines = _read_lines(template) or []
    tb = _decision_table(lines)
    return [c[0].strip() for _, c in tb["rows"]] if tb else []


def _choice(text: str) -> str:
    return text.strip().strip("`").strip()


def _decisions(lines, required_ids: list, stop: dict) -> dict:
    """§9 の判定に使う値。"""
    res = {"complete": False, "all_answered": False, "all_confirmed": False, "choice": "",
           "rows": {}, "table": None, "unknown_choice": False}
    tb = _decision_table(lines) if lines is not None else None
    if tb is None:
        return res
    res["table"] = tb
    h = tb["header"]
    ci = {"item": _col(h, "項目"), "plan": _col(h, "案"), "choice": _col(h, "選択"),
          "answer": _col(h, "人の答え", True), "confirm": _col(h, "確定", True)}
    rows = {}
    for idx, cells in tb["rows"]:
        rid = _cell(cells, 0)
        if rid and rid not in rows:
            rows[rid] = {"idx": idx, "cells": cells, "item": _cell(cells, ci["item"]),
                         "plan": _cell(cells, ci["plan"]), "choice": _cell(cells, ci["choice"]),
                         "answer": _cell(cells, ci["answer"]), "confirm": _cell(cells, ci["confirm"])}
    res["rows"], res["cols"] = rows, ci
    req = [r for r in required_ids if r in rows]
    res["complete"] = bool(required_ids) and len(req) == len(required_ids)
    if not res["complete"]:
        return res
    stop_row = next((r for r in required_ids if rows[r]["item"] == stop["item"]), None)
    res["choice"] = _choice(rows[stop_row]["choice"]) if stop_row else ""
    fixed = list(stop["continue_answers"]) + [stop["stop_answer"], stop["handoff_answer"]]
    res["unknown_choice"] = bool(res["choice"]) and res["choice"] not in fixed
    res["all_answered"] = all(rows[r]["answer"] for r in required_ids)
    res["all_confirmed"] = all(rows[r]["confirm"].startswith(CONFIRM_MARK) for r in required_ids)
    return res


def _confirmed_hypotheses(lines) -> list:
    heads = headings(lines)
    pos = _section_pos(heads, SEC_HYPOTHESES)
    if pos is None:
        return []
    out = []
    for tb in tables(lines, *section_range(lines, heads, pos)):
        ri = _col(tb["header"], "検証結果")
        if ri is None:
            continue
        for _, cells in tb["rows"]:
            if _cell(cells, ri).startswith(CONFIRMED_RESULT):
                out.append(_cell(cells, 0))
    return out


def _carryable(lines) -> list:
    heads = headings(lines)
    pos = _section_pos(heads, SEC_POLICY)
    if pos is None:
        return []
    out = []
    for tb in tables(lines, *section_range(lines, heads, pos)):
        ti = _col(tb["header"], "原文")
        if ti is None:
            continue
        for _, cells in tb["rows"]:
            text = _cell(cells, ti)
            if not text or text in ("なし", "該当なし") or PLACEHOLDER_RE.fullmatch(text):
                continue
            out.append({h: _cell(cells, i) for i, h in enumerate(tb["header"])})
    return out


def _has_pending(body) -> bool:
    return body is None or any(PENDING_TEXT in s for s in body)


def _is_hold(body) -> bool:
    if not body:
        return False
    return body[0].lstrip("-*• ").startswith(HOLD_PREFIX)


# ---------------------------------------------------------------------------
# history
# ---------------------------------------------------------------------------

def _parse_history(path: Path) -> dict:
    res = {"exists": False, "entries": [], "delims": [], "tidies": [], "line_count": 0, "warnings": []}
    lines = _read_lines(path)
    if lines is None:
        return res
    res["exists"] = True
    res["line_count"] = len(lines)
    fence = False
    for i, line in enumerate(lines):
        s = line.strip()
        if s.startswith("```"):
            fence = not fence
            continue
        if fence or s.startswith(">"):
            continue
        m = ENTRY_RE.match(s)
        if m:
            kind = m.group(2).split("・")[-1].strip()
            if kind not in ENTRY_KINDS:
                res["warnings"].append(f"経緯の記録 E-{m.group(1)} の区分 `{kind}` が {'・'.join(ENTRY_KINDS)} のどれでもありません")
            res["entries"].append((i, int(m.group(1)), kind))
            continue
        m = TIDY_RE.match(s)
        if m:
            res["tidies"].append((i, int(m.group(1))))
            continue
        m = DELIM_RE.match(s)
        if m and s.startswith("## "):
            name = m.group(1).strip()
            if name in DELIMS:
                res["delims"].append((i, name))
            else:
                res["warnings"].append(f"経緯に知らない区切りの見出しがあります（{i + 1} 行目）: {s}")
    return res


def _last(h: dict, name: str) -> int:
    return max((i for i, n in h["delims"] if n == name), default=-1)


def _history_view(h: dict) -> dict:
    last_tidy = max((i for i, _ in h["tidies"]), default=-1)
    last_redo = _last(h, D_REDO)
    origin = max(last_tidy, last_redo)
    nums = [n for _, n, _ in h["entries"]]
    warnings = list(h["warnings"])
    if len(set(nums)) != len(nums):
        warnings.append("経緯の記録の番号 E-{n} に重複があります")
    if nums and sorted(set(nums)) != list(range(1, max(nums) + 1)):
        warnings.append("経緯の記録の番号 E-{n} に飛びがあります")
    tnums = [n for _, n in h["tidies"]]
    if len(set(tnums)) != len(tnums):
        warnings.append("整理の番号 #k に重複があります")
    if tnums and sorted(set(tnums)) != list(range(1, max(tnums) + 1)):
        warnings.append("整理の番号 #k に飛びがあります")
    concluded_at = _last(h, D_CONCLUDE)
    concluded = concluded_at >= 0 and concluded_at > max(_last(h, D_RESUME), _last(h, D_RECONCLUDE))
    directed = concluded and _last(h, D_DIRECTION_END) > max(concluded_at, _last(h, D_REDIRECT))
    return {
        "untidied": any(i > origin for i, _, _ in h["entries"]),
        "human_since_redo": any(i > last_redo and k == "人" for i, _, k in h["entries"]),
        "tail_start_line": origin + 2 if origin >= 0 else 1,
        "lines_since_tidy": h["line_count"] - (origin + 1) if origin >= 0 else h["line_count"],
        "next_entry": max(nums, default=0) + 1,
        "next_tidy": max(tnums, default=0) + 1,
        "concluded": concluded,
        "directed": directed,
        "warnings": warnings,
    }


# ---------------------------------------------------------------------------
# 試行
# ---------------------------------------------------------------------------

def _trial_re(report_file: Path):
    return re.compile(rf"^{re.escape(report_file.stem)}-T(\d+)-(.+){re.escape(report_file.suffix)}$")


def _trial_files(trials_dir: Path, report_file: Path) -> list:
    """[(番号, 目的の名前, パス)]（番号順）。trials/ 直下のファイルだけ。"""
    if not trials_dir.is_dir():
        return []
    pat = _trial_re(report_file)
    out = []
    for p in trials_dir.iterdir():
        m = pat.match(p.name)
        if m and p.is_file():
            out.append((int(m.group(1)), m.group(2), p))
    return sorted(out, key=lambda t: t[0])


def _trial_section(lines, num):
    heads = headings(lines)
    pos = _section_pos(heads, num)
    return (heads, pos, section_range(lines, heads, pos)) if pos is not None else (heads, None, None)


def _first_table(lines, num, must_have: str):
    _, pos, rng = _trial_section(lines, num)
    if pos is None:
        return None
    for tb in tables(lines, *rng):
        if any(h.startswith(must_have) for h in tb["header"]):
            return tb
    return None


def _is_ph(text: str) -> bool:
    return not text or bool(PLACEHOLDER_RE.fullmatch(text))


def _performer(text: str):
    t = text.strip()
    if t.startswith("{"):
        return None
    if t.startswith("AI"):
        return "AI"
    if t.startswith("人"):
        return "人"
    return None


def _trial_status(path: Path) -> dict:
    lines = _read_lines(path) or []
    _, pos6, rng6 = _trial_section(lines, "6")
    if pos6 is not None and not placeholders(lines, *rng6) and _body(lines, *rng6):
        return {"status": TRIAL_DONE, "pending_human_steps": []}
    steps_tb = _first_table(lines, "2", "実施者")
    res_tb = _first_table(lines, "5", "手順")
    steps = []
    if steps_tb:
        pi = _col(steps_tb["header"], "実施者")
        for _, cells in steps_tb["rows"]:
            no = _cell(cells, 0)
            if no and not PLACEHOLDER_RE.fullmatch(no):
                steps.append((no, _performer(_cell(cells, pi))))
    done = set()
    if res_tb:
        for _, cells in res_tb["rows"]:
            no = _cell(cells, 0)
            if no and not PLACEHOLDER_RE.fullmatch(no):
                done.add(no)
    if steps and all(no in done for no, _ in steps):
        return {"status": TRIAL_RESULTS, "pending_human_steps": []}
    ai_done = all(no in done for no, who in steps if who == "AI")
    human_pending = [no for no, who in steps if who == "人" and no not in done]
    if steps and ai_done and human_pending:
        return {"status": TRIAL_WAITING, "pending_human_steps": human_pending}
    return {"status": TRIAL_READY, "pending_human_steps": []}


def _ledger_rows(path: Path, trial_id: str, repo_names: set) -> tuple:
    """([行], [warnings])。行は {"trial","trial_file","row","repo","path","cleaned"}。"""
    lines = _read_lines(path) or []
    tb = _first_table(lines, "4", "片付け")
    rows, warns = [], []
    if tb is None:
        return rows, warns
    h = tb["header"]
    ri, fi, ci = _col(h, "repo"), _col(h, "ファイル"), _col(h, "片付け")
    for idx, cells in tb["rows"]:
        repo, file_, clean = _cell(cells, ri), _cell(cells, fi).strip("`").strip(), _cell(cells, ci)
        if _is_ph(file_) and _is_ph(clean):
            continue  # 書き込み欄のまま
        where = f"{path.name} の {idx + 1} 行目"
        if clean not in ("未", "済"):
            warns.append(f"{where}: 片付けが `未` か `済` ではありません（{clean or '空'}）")
            continue
        if not repo or (repo_names and repo not in repo_names):
            warns.append(f"{where}: repo `{repo}` が REPOS のキーにありません")
            continue
        if not file_ or PLACEHOLDER_RE.search(file_):
            warns.append(f"{where}: ファイルが書かれていません")
            continue
        rows.append({"trial": trial_id, "trial_file": str(path), "row": _cell(cells, 0), "repo": repo,
                     "path": file_, "cleaned": clean == "済"})
    return rows, warns


# ---------------------------------------------------------------------------
# VCS の照合
# ---------------------------------------------------------------------------

def _vcs_kind(repo_path: Path, vcs_type: str) -> str:
    if vcs_type in ("git", "none"):
        return vcs_type
    return "git" if xddp_vcs.git_detect(repo_path) else "none"


def _ignore_paths(bundle) -> list:
    root = Path(bundle["WORKSPACE_ROOT"])
    return [str(root / bundle["XDDP_DIR"]), str(bundle["DOCS"])]


def _git_call(fn, *a):
    try:
        return fn(*a)
    except FileNotFoundError:
        return 1, [], xddp_vcs.GIT_NOT_FOUND_MESSAGE


def _compute_changes(ctx: dict) -> dict:
    res = {"ledger": [], "unrecorded": [], "not_cleaned": [], "maybe_cleaned": [], "unverified": [],
           "baseline_changed": {}, "warnings": []}
    bundle, reason = ctx["_bundle"], ctx["_config_reason"]
    report_file = Path(ctx["REPORT_FILE"])
    repos = _repos(bundle) if not reason else []
    if reason:
        res["warnings"].append(f"設定を読めませんでした: {reason}。台帳に無い変更・VCS との照合は空です")
    repo_names = {r for r, _ in repos}
    rows = []
    for n, _, p in _trial_files(Path(ctx["TRIALS_DIR"]), report_file):
        r, w = _ledger_rows(p, f"T-{n}", repo_names)
        rows += r
        res["warnings"] += w
    res["ledger"] = [r for r in rows if not r["cleaned"]]

    baseline_path = Path(ctx["WORK_DIR"]) / BASELINE_FILE
    baseline = None
    if baseline_path.is_file():
        try:
            baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
            res["warnings"].append(f"{baseline_path} を読めません（{e}）")
    for repo, path in repos:
        repo_rows = [r for r in rows if r["repo"] == repo]
        base = (baseline or {}).get(repo) if isinstance(baseline, dict) else None
        base_files = set(base.get("files", [])) if isinstance(base, dict) else set()
        res["baseline_changed"][repo] = len(base_files)
        if not path.is_dir():
            res["warnings"].append(f"repo {repo} のフォルダがありません（{path}）。台帳だけで示します")
            continue
        if _vcs_kind(path, bundle["VCS_TYPE"]) != "git":
            res["warnings"].append(f"repo {repo} は VCS がありません。台帳に無い変更は検出できません")
            continue
        ign = _ignore_paths(bundle)
        code, wt, err = _git_call(xddp_vcs.git_changed_files, path, None, ign)
        if code:
            res["warnings"].append(f"repo {repo} の作業ツリーの変更を取れません（{err.strip()}）")
            continue
        wt = set(wt)
        reasons = []
        head = None
        if not isinstance(base, dict) or not base.get("head"):
            reasons.append("調査の開始時の記録（baseline）がありません")
        else:
            try:
                now = xddp_vcs.git_head(path, base["head"])
            except FileNotFoundError:
                now = {"head": None, "branch": None, "is_ancestor": False}
            if base.get("branch") is None or now["branch"] != base.get("branch"):
                reasons.append(f"調査の開始時とブランチが違います（{base.get('branch')} → {now['branch']}）")
            elif not now.get("is_ancestor"):
                reasons.append("調査の開始時のコミットが今の HEAD の祖先ではありません")
            head = base["head"]
        cmp, other = wt, set()
        if not reasons:
            code, since_files, err = _git_call(xddp_vcs.git_changed_files, path, head, ign)
            if code:
                reasons.append(f"調査の開始後のコミットの変更を取れません（{err.strip()}）")
            else:
                code, other_files, err = _git_call(xddp_vcs.git_other_ref_files, path, head, ign)
                if code:
                    reasons.append(f"他の ref のコミットの変更を取れません（{err.strip()}）")
                else:
                    cmp, other = set(since_files), set(other_files)
        verifiable = not reasons
        if not verifiable:
            cmp = wt
            res["warnings"].append(
                f"repo {repo} は照合できません: {'・'.join(reasons)}。台帳の行も作業ツリーの変更だけで照らし、"
                "コミットされた変更は見ていません")
        recorded = {r["path"] for r in repo_rows}
        res["unrecorded"] += [{"repo": repo, "path": f} for f in sorted(wt - base_files - recorded)]
        for r in repo_rows:
            if r["path"] in base_files:
                continue
            if r["cleaned"]:
                if r["path"] in cmp:
                    res["not_cleaned"].append(r)
            elif r["path"] not in cmp:
                if not verifiable:
                    res["unverified"].append({**r, "note": "片付けたか、コミットしたかを確かめられません"})
                elif r["path"] in other:
                    res["unverified"].append({**r, "note": "別のブランチか stash のコミットにあります"})
                else:
                    res["maybe_cleaned"].append(r)
    return res


# ---------------------------------------------------------------------------
# state
# ---------------------------------------------------------------------------

def _compute_state(ctx: dict) -> dict:
    report_file = Path(ctx["REPORT_FILE"])
    doc = ctx["_doc"]
    stop = ctx["STOP_DECISION"]
    out = {"KIND": ctx["KIND"], "state": None, "ask": True, "options": [], "stop_decided": False,
           "stop_action": None, "confirmed_hypotheses": [], "decisions_answered": False,
           "conclusion_ready": False, "carryable_instructions": [], "waiting_trials": [],
           "untidied": False, "tidy_suggested": False, "history_tail_start_line": 1, "history_next_entry": 1,
           "history_next_tidy": 1, "history_lines_since_tidy": 0, "changes_counts": {}, "warnings": []}
    lines = _read_lines(report_file)
    required = _required_decision_ids(Path(doc["report"]["template"]))
    dec = _decisions(lines, required, stop)
    h = _history_view(_parse_history(Path(ctx["HISTORY_FILE"])))
    out["warnings"] += h["warnings"]
    out.update({"untidied": h["untidied"], "history_tail_start_line": h["tail_start_line"],
                "history_next_entry": h["next_entry"], "history_next_tidy": h["next_tidy"],
                "history_lines_since_tidy": h["lines_since_tidy"],
                "tidy_suggested": h["lines_since_tidy"] > TIDY_SUGGEST_LINES})
    trials = _trial_files(Path(ctx["TRIALS_DIR"]), report_file)
    out["waiting_trials"] = [f"T-{n}" for n, _, p in trials if _trial_status(p)["status"] == TRIAL_WAITING]

    if dec["unknown_choice"]:
        out["warnings"].append(f"{stop['item']}（D-1）の選択が決まった値ではありません: {dec['choice']}")
    answered = (dec["complete"] and dec["all_answered"] and not dec["unknown_choice"]
                and dec["choice"] in stop["continue_answers"])
    out["decisions_answered"] = answered
    if lines is not None:
        cause, lateral = _section_body(lines, SEC_CAUSE), _section_body(lines, SEC_LATERAL)
        hold = _is_hold(cause)
        ready = not _has_pending(cause) and not _has_pending(lateral) and not hold and dec["complete"]
        out["conclusion_ready"] = ready
        out["confirmed_hypotheses"] = _confirmed_hypotheses(lines)
        out["carryable_instructions"] = _carryable(lines)
    else:
        hold = ready = False

    req_exists = Path(ctx["REQ_FILE"]).is_file()
    s6 = dec["complete"] and dec["all_confirmed"] and answered and h["directed"]
    if lines is not None and s6 and req_exists:
        st = "RQ"
    elif lines is not None and s6:
        st = "S6"
    elif lines is not None and answered and h["directed"]:
        st = "S5"
    elif lines is not None and ready and h["concluded"]:
        st = "S4"
    elif lines is not None and hold:
        st = "SH"
    elif lines is not None and h["human_since_redo"]:
        st = "S3"
    elif lines is not None:
        st = "S2"
    elif req_exists or trials:
        st = "S1"
    else:
        st = "S0"
    out["state"] = st

    choice = dec["choice"] if dec["complete"] else ""
    if choice == stop["stop_answer"]:
        out["stop_decided"], out["stop_action"] = True, "stop"
    elif choice == stop["handoff_answer"]:
        out["stop_decided"], out["stop_action"] = True, "handoff"

    if out["stop_decided"]:
        last = ("中止（`/xddp-abort` を案内）" if out["stop_action"] == "stop"
                else "中止して別の CR へ引き継ぐ")
        out["options"] = [{"id": "direction_back", "label": "検討に戻る（直すかを決め直す）", "step": "2d"},
                          {"id": out["stop_action"], "label": last, "step": None}]
    else:
        ids = [i for i in STATE_OPTIONS[st]
               if not (st == "S3" and i == "conclude" and not out["confirmed_hypotheses"])]
        out["options"] = [{"id": i, "label": OPTIONS[i][0], "step": OPTIONS[i][1]} for i in ids]
    out["ask"] = st != "S0"

    ch = _compute_changes(ctx)
    out["changes_counts"] = {k: len(ch[k]) for k in ("ledger", "unrecorded", "not_cleaned")}
    return out


# ---------------------------------------------------------------------------
# サブコマンド
# ---------------------------------------------------------------------------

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
    _print(_public(out))
    sys.exit(code)


def cmd_check_input(args) -> None:
    res = {"exists": False, "input_file": None, "unfilled_sections": [], "warnings": [], "errors": []}
    ctx = _require_kind(args, res)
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
    heads = headings(lines)
    for pos, (_, level, text) in enumerate(heads):
        if level != 2 or "（任意）" in text or text.endswith("変更履歴"):
            continue
        start, end = section_range(lines, heads, pos)
        if placeholders(lines, start, end):
            res["unfilled_sections"].append(text)
    _print(res)


def cmd_check_draft(args) -> None:
    res = {"ok": False, "req_file": None, "missing": [], "placeholders": [], "warnings": [], "errors": []}
    ctx = _require_kind(args, res)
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
    heads = headings(lines)
    for item in ctx["REQ_REQUIRED"]:
        sec, sub = norm(item["section"]), norm(item["heading"])
        spos = next((k for k, h in enumerate(heads) if norm(h[2]) == sec), None)
        if spos is None:
            res["missing"].append({"section": item["section"], "heading": item["heading"],
                                   "reason": "節がありません"})
            continue
        s_start, s_end = section_range(lines, heads, spos)
        hpos = next((k for k, h in enumerate(heads)
                     if s_start <= h[0] < s_end and h[1] > heads[spos][1] and norm(h[2]) == sub), None)
        if hpos is None:
            res["missing"].append({"section": item["section"], "heading": item["heading"],
                                   "reason": "小見出しが節の中にありません"})
            continue
        h_start, h_end = section_range(lines, heads, hpos)
        for ph in placeholders(lines, h_start, h_end):
            res["placeholders"].append({"section": item["section"], "heading": item["heading"], **ph})
    res["ok"] = not res["missing"] and not res["placeholders"]
    _print(res)
    if not res["ok"]:
        sys.exit(1)


def cmd_state(args) -> None:
    ctx, code = _cr_context(args)
    if code:
        _print({"KIND": None, "state": None, "warnings": ctx["WARNINGS"], "errors": ctx["errors"]})
        sys.exit(code)
    if ctx["KIND"] is None:
        _print({"KIND": None, "state": None, "ask": False, "options": [], "stop_decided": False,
                "stop_action": None, "warnings": ctx["WARNINGS"]})
        return
    out = _compute_state(ctx)
    out["warnings"] = ctx["WARNINGS"] + out["warnings"]
    _print(out)


def cmd_baseline(args) -> None:
    res = {"baseline_file": None, "baseline_created": False, "history_file": None, "history_created": False,
           "warnings": []}
    ctx = _require_kind(args, res)
    work = Path(ctx["WORK_DIR"])
    bpath = work / BASELINE_FILE
    res["baseline_file"] = str(bpath)
    bundle, reason = ctx["_bundle"], ctx["_config_reason"]
    if not bpath.exists():
        if reason:
            res["warnings"].append(f"設定を読めませんでした: {reason}。{BASELINE_FILE} は作りません（次の見立てで作ります）")
        else:
            data = {}
            for repo, path in _repos(bundle):
                entry = {"head": None, "branch": None, "files": []}
                if path.is_dir() and _vcs_kind(path, bundle["VCS_TYPE"]) == "git":
                    try:
                        entry.update(xddp_vcs.git_head(path))
                    except FileNotFoundError:
                        pass
                    code, files, err = _git_call(xddp_vcs.git_changed_files, path, None, _ignore_paths(bundle))
                    if code:
                        res["warnings"].append(f"repo {repo} の作業ツリーの変更を取れません（{err.strip()}）")
                    entry["files"] = files
                data[repo] = entry
            work.mkdir(parents=True, exist_ok=True)
            bpath.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            res["baseline_created"] = True
    hpath = Path(ctx["HISTORY_FILE"])
    res["history_file"] = str(hpath)
    if not hpath.exists():
        tpl = Path(ctx["_doc"]["report"]["history_template"]).read_text(encoding="utf-8")
        hpath.parent.mkdir(parents=True, exist_ok=True)
        hpath.write_text(tpl.replace("{CR}", Path(args.cr_path).name), encoding="utf-8")
        res["history_created"] = True
    _print(res)


def cmd_trial_new(args) -> None:
    res = {"file": None, "dir": None, "id": None, "warnings": [], "errors": []}
    ctx = _require_kind(args, res)
    if not TRIAL_NAME_RE.match(args.purpose):
        res["errors"] = [f"目的の名前 `{args.purpose}` は英小文字・数字・ハイフンで20文字までにしてください"]
        _print(res)
        sys.exit(1)
    report_file = Path(ctx["REPORT_FILE"])
    trials = Path(ctx["TRIALS_DIR"])
    pat = re.compile(rf"^{re.escape(report_file.stem)}-T(\d+)-")
    used = [int(m.group(1)) for p in (trials.iterdir() if trials.is_dir() else []) if (m := pat.match(p.name))]
    n = max(used, default=0) + 1
    base = f"{report_file.stem}-T{n}-{args.purpose}"
    path = trials / f"{base}{report_file.suffix}"
    folder = trials / base
    today = args.today or datetime.date.today().isoformat()
    tpl = Path(ctx["_doc"]["report"]["trial_template"]).read_text(encoding="utf-8")
    text = (tpl.replace("{CR}", Path(args.cr_path).name).replace("{T}", str(n))
            .replace("{PURPOSE}", args.purpose).replace("{TODAY}", today))
    folder.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    res.update({"file": str(path), "dir": str(folder), "id": f"T-{n}"})
    _print(res)


def cmd_trials(args) -> None:
    res = {"trials": [], "warnings": []}
    ctx = _require_kind(args, res)
    for n, name, p in _trial_files(Path(ctx["TRIALS_DIR"]), Path(ctx["REPORT_FILE"])):
        res["trials"].append({"id": f"T-{n}", "purpose": name, "file": str(p), **_trial_status(p)})
    _print(res)


def cmd_changes(args) -> None:
    ctx, code = _cr_context(args)
    empty = {"ledger": [], "unrecorded": [], "not_cleaned": [], "maybe_cleaned": [], "unverified": [],
             "baseline_changed": {}, "warnings": ctx["WARNINGS"]}
    if code:
        _print({**empty, "errors": ctx["errors"]})
        sys.exit(code)
    if ctx["KIND"] is None:
        _print(empty)
        return
    res = _compute_changes(ctx)
    res["warnings"] = ctx["WARNINGS"] + res["warnings"]
    _print(res)


def _rewrite_confirm(ctx, value_for_row) -> tuple:
    """(ok, errors)。§9 の決まった行の「確定」欄だけを書き換える。"""
    path = Path(ctx["REPORT_FILE"])
    text = path.read_text(encoding="utf-8") if path.is_file() else None
    if text is None:
        return False, [f"報告がありません: {path}"]
    lines = text.splitlines()
    required = _required_decision_ids(Path(ctx["_doc"]["report"]["template"]))
    dec = _decisions(lines, required, ctx["STOP_DECISION"])
    if dec["table"] is None:
        return False, ["判断の節に表がありません"]
    ci = dec["cols"]["confirm"]
    for rid in required:
        row = dec["rows"].get(rid)
        if row is None:
            continue
        cells = list(row["cells"]) + [""] * max(0, len(dec["table"]["header"]) - len(row["cells"]))
        cells[ci] = value_for_row
        lines[row["idx"]] = join_row(cells)
    path.write_text("\n".join(lines) + ("\n" if text.endswith("\n") else ""), encoding="utf-8")
    return True, []


def cmd_confirm(args) -> None:
    res = {"ok": False, "report_file": None, "warnings": [], "errors": []}
    ctx = _require_kind(args, res)
    res["report_file"] = ctx["REPORT_FILE"]
    lines = _read_lines(Path(ctx["REPORT_FILE"]))
    required = _required_decision_ids(Path(ctx["_doc"]["report"]["template"]))
    dec = _decisions(lines, required, ctx["STOP_DECISION"])
    stop = ctx["STOP_DECISION"]
    errs = []
    if lines is None:
        errs.append(f"報告がありません: {ctx['REPORT_FILE']}")
    elif not dec["complete"]:
        errs.append(f"判断の節に {'・'.join(required)} の行がそろっていません")
    elif not dec["all_answered"]:
        errs.append("判断の節に「人の答え」が空の行があります")
    elif dec["choice"] not in stop["continue_answers"]:
        errs.append(f"{stop['item']} の選択が {'・'.join(stop['continue_answers'])} のどれでもありません（{dec['choice'] or '空'}）")
    if errs:
        res["errors"] = errs
        _print(res)
        sys.exit(1)
    ok, errs = _rewrite_confirm(ctx, f"{CONFIRM_MARK} {args.today}")
    res["ok"], res["errors"] = ok, errs
    _print(res)
    if not ok:
        sys.exit(1)


def cmd_clear_confirm(args) -> None:
    res = {"ok": False, "report_file": None, "warnings": [], "errors": []}
    ctx = _require_kind(args, res)
    res["report_file"] = ctx["REPORT_FILE"]
    if not Path(ctx["REPORT_FILE"]).is_file():
        res["ok"] = True  # 報告が無ければ外す印も無い
        _print(res)
        return
    ok, errs = _rewrite_confirm(ctx, "")
    res["ok"], res["errors"] = ok, errs
    if not ok:
        res["warnings"] += errs
        res["errors"] = []
        res["ok"] = True  # 表が無ければ外す印も無い
    _print(res)


# ---------------------------------------------------------------------------
# handoff-note
# ---------------------------------------------------------------------------

def _extract_section(lines, title: str):
    """見出しが title の `##` 節を、見出しごと1段下げた行の一覧で返す。無ければ None。"""
    heads = headings(lines)
    want = norm(title)
    pos = next((k for k, h in enumerate(heads) if h[1] == 2 and norm(h[2]) == want), None)
    if pos is None:
        return None
    start, end = section_range(lines, heads, pos)
    out, fence = [], False
    for i in range(start - 1, end):
        line = lines[i]
        if line.strip().startswith("```"):
            fence = not fence
        elif not fence and re.match(r"^#{1,5}\s", line):
            line = "#" + line
        out.append(line)
    while out and out[-1].strip() in ("", "---"):
        out.pop()
    return out


def cmd_handoff_note(args) -> None:
    res = {"file": None, "file_rel": None, "exists": False, "new_cr_exists": False, "missing": [],
           "empty_rows": [], "warnings": []}
    ctx = _require_kind(args, res)
    ws, cr_path = Path(args.workspace_root).resolve(), Path(args.cr_path).resolve()
    cr = cr_path.name
    stop = ctx["STOP_DECISION"]
    ho = stop["handoff"]
    report_file, input_file = Path(ctx["REPORT_FILE"]), Path(ctx["INPUT_FILE"])
    out_path = Path(ctx["WORK_DIR"]) / ho["file"]
    res["file"] = str(out_path)
    try:
        rel_base = cr_path.relative_to(ws).as_posix()
    except ValueError:
        rel_base = cr_path.as_posix()
    assist_rel = f"{rel_base}/01_requirements/{ASSIST_SUBDIR}"
    try:
        res["file_rel"] = out_path.resolve().relative_to(ws).as_posix()
    except ValueError:
        res["file_rel"] = str(out_path)
    res["exists"] = out_path.exists()
    res["new_cr_exists"] = (cr_path.parent / args.new_cr).exists()

    in_lines = _read_lines(input_file)
    rep_lines = _read_lines(report_file)
    if in_lines is None:
        res["missing"].append(f"入力がありません: {input_file.name}")
    if rep_lines is None:
        res["missing"].append(f"報告がありません: {report_file.name}")
    parts = []
    for label, lines, titles, fname in (("入力", in_lines, ho["input_sections"], input_file.name),
                                        ("報告", rep_lines, ho["report_sections"], report_file.name)):
        if lines is None:
            continue
        block = [f"## {label}（{fname}）", ""]
        for t in titles:
            sec = _extract_section(lines, t)
            if sec is None:
                res["missing"].append(f"{label}: {t}")
                continue
            block += sec + [""]
        parts.append(block)
    if rep_lines is not None:
        required = _required_decision_ids(Path(ctx["_doc"]["report"]["template"]))
        dec = _decisions(rep_lines, required, stop)
        block = ["## 判断", ""]
        for rid in ho["decision_rows"]:
            row = dec["rows"].get(rid)
            if row is None:
                res["missing"].append(f"判断: {rid}")
                continue
            if not row["answer"]:
                res["empty_rows"].append(rid)
            block += [f"### {rid} {row['item']}", "", f"- 案: {row['plan']}", f"- 人の答え: {row['answer']}", ""]
        parts.append(block)

    if res["empty_rows"] or res["new_cr_exists"] or (res["exists"] and not args.force):
        _print(res)
        return

    body = "\n".join(line for block in parts for line in block)
    history_rel = f"{assist_rel}/{Path(ctx['HISTORY_FILE']).name}"
    stem = re.escape(report_file.stem)
    body = re.sub(rf"(?<![\w/.-])((?:{TRIALS_SUBDIR}|{REFS_SUBDIR})/[^\s)`|]+|{stem}-[\w.-]+\.md)",
                  lambda m: f"{assist_rel}/{m.group(1)}", body)
    body = re.sub(r"(?<![\w-])E-(\d+)(?!\d)", lambda m: f"{m.group(0)}（経緯: `{history_rel}`）", body, count=1)
    head = [f"# {ho['source_label']}（{cr}）", "",
            f"{ho['source_label']}: `{assist_rel}/{report_file.name}`", "", "---", ""]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(head) + body.rstrip() + "\n", encoding="utf-8")
    res["exists"] = True
    _print(res)


# ---------------------------------------------------------------------------
# validate
# ---------------------------------------------------------------------------

_BULLET_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")
HEADING_ONLY_RE = re.compile(r"^#{1,6}\s")


def _is_placeholder_only(line: str) -> bool:
    """箇条の記号を除いた残りが、プレースホルダーと空白だけか。コードスパンの中は見ない。"""
    rest = _BULLET_RE.sub("", line, count=1)
    if CODE_SPAN_RE.search(rest):
        return False
    return bool(PLACEHOLDER_RE.search(rest)) and not PLACEHOLDER_RE.sub("", rest).strip()


def req_section(req_file: Path, title: str) -> dict:
    out = {"text": "", "empty": True, "warnings": []}
    lines = _read_lines(req_file)
    if lines is None:
        out["warnings"].append(f"REQ がありません: {req_file}")
        return out
    heads = headings(lines)
    pos = find_section(lines, heads, title)
    if pos is None:
        out["warnings"].append(f"節がありません: {title}")
        return out
    start, end = section_range(lines, heads, pos)
    kept, fence = [], False
    for line in lines[start:end]:
        s = line.strip()
        if s.startswith("```"):
            fence = not fence
            kept.append(line)
            continue
        if not fence and (not s or s.startswith(">") or re.fullmatch(r"-{3,}", s) or _is_placeholder_only(s)):
            continue
        kept.append(line)
    while kept and not kept[-1].strip():
        kept.pop()
    meaningful = [ln for ln in kept if not HEADING_ONLY_RE.match(ln)]
    body = [_BULLET_RE.sub("", ln).strip() for ln in meaningful if ln.strip()]
    if not body or all(b in ("なし", "無し") for b in body):
        return out
    out["text"] = "\n".join(kept)
    out["empty"] = False
    return out



# ---------------------------------------------------------------------------
# 不具合事例
# ---------------------------------------------------------------------------

_QUOTED_RES = (re.compile(r"`([^`\n]+)`"), re.compile(r"「([^」\n]+)」"), re.compile(r"\"([^\"\n]+)\""),
               re.compile(r"“([^”\n]+)”"))
_IDENT_RE = re.compile(r"(?<![A-Za-z0-9_])[A-Za-z_][A-Za-z0-9_]{2,}(?![A-Za-z0-9_])")
_CLUE_MAX = 80


def _is_identifier_like(word: str) -> bool:
    """下線・数字を含む、途中に大文字がある（camelCase）、すべて大文字のどれか。"""
    return ("_" in word or any(c.isdigit() for c in word) or any(c.isupper() for c in word[1:])
            or (word.isupper() and len(word) >= 3))


def extract_clues(text: str) -> list:
    """手がかりの文字列（順序を保ち重複なし）。引用（`>`）の行とプレースホルダーは見ない。"""
    out = []
    for line in text.splitlines():
        if line.lstrip().startswith(">"):
            continue
        found = []
        for r in _QUOTED_RES:
            found += [m.group(1).strip() for m in r.finditer(line)]
        found += [w for w in _IDENT_RE.findall(CODE_SPAN_RE.sub("", line)) if _is_identifier_like(w)]
        for c in found:
            if c and len(c) <= _CLUE_MAX and not PLACEHOLDER_RE.fullmatch(c) and c not in out:
                out.append(c)
    return out


def read_case_meta(path: Path):
    """(メタデータの dict, 欠けの一覧)。読めなければ (None, [理由])。"""
    lines = _read_lines(path)
    if lines is None:
        return None, [f"読めません: {path}"]
    heads = headings(lines)
    pos = find_section(lines, heads, CASE_META_HEADING)
    if pos is None:
        return {}, [f"節がありません: {CASE_META_HEADING}"]
    start, end = section_range(lines, heads, pos)
    meta = {}
    for tbl in tables(lines, start, end):
        for _, cells in tbl["rows"]:
            if len(cells) >= 2 and cells[0] in CASE_META_ROWS and cells[0] not in meta:
                meta[cells[0]] = cells[1]
    missing = []
    for row in CASE_META_ROWS:
        val = meta.get(row, "")
        if row not in meta:
            missing.append(f"行がありません: {row}")
        elif not val.strip() or PLACEHOLDER_RE.search(CODE_SPAN_RE.sub("", val)):
            missing.append(f"値がありません: {row}")
    if meta.get("状態") and meta["状態"] not in CASE_STATUSES and not PLACEHOLDER_RE.search(meta["状態"]):
        missing.append(f"状態 `{meta['状態']}` は {'／'.join(CASE_STATUSES)} のどれかにしてください")
    return meta, missing


def _split_list(val: str) -> list:
    spans = re.findall(r"`([^`\n]+)`", val)
    if spans:
        return [s.strip() for s in spans if s.strip()]
    return [s.strip() for s in re.split(r"[、,，]", val) if s.strip()]


def _docs_dir(ctx: dict, warnings: list):
    """{DOCS} のフォルダ（在るときだけ）。無ければ warnings に理由を足して None。"""
    bundle = ctx.get("_bundle")
    if not bundle or not bundle.get("DOCS"):
        warnings.append("{DOCS} を決められません（xddp.config.md を読めません）。不具合事例は使いません")
        return None
    docs = Path(bundle["DOCS"])
    if not docs.is_dir():
        warnings.append(f"{{DOCS}} のフォルダがありません: {docs}。不具合事例は使いません")
        return None
    return docs


def cmd_case_search(args) -> None:
    res = {"file": None, "clues": [], "candidates": [], "warnings": []}
    ctx = _require_kind(args, res)
    texts = []
    for f in [ctx["INPUT_FILE"]] + list(ctx["REFERENCE_DOCS_READABLE"]):
        lines = _read_lines(Path(f))
        if lines is not None:
            texts.append("\n".join(lines))
    texts += list(args.query or [])
    clues = []
    for tx in texts:
        clues += [c for c in extract_clues(tx) if c not in clues]
    for q in args.query or []:
        if q.strip() and q.strip() not in clues:
            clues.append(q.strip())
    res["clues"] = clues
    haystack = "\n".join(texts).lower()
    docs = _docs_dir(ctx, res["warnings"])
    cases_dir = docs_layout.defect_cases_dir(docs) if docs else None
    cands = []
    if cases_dir and cases_dir.is_dir():
        for p in sorted(cases_dir.glob(CASE_FILE_GLOB)):
            meta, _ = read_case_meta(p)
            if meta is None:
                res["warnings"].append(f"事例を読めません: {p}")
                continue
            case_clues = _split_list(meta.get("手がかり", ""))
            matched = [c for c in case_clues if c.lower() in haystack]
            seen = {m.lower() for m in matched}
            for k in clues:
                if len(k) >= 4 and k.lower() not in seen and any(k.lower() in c.lower() for c in case_clues):
                    matched.append(k)
                    seen.add(k.lower())
            if matched:
                cands.append({"file": str(p), "id": meta.get("ID", p.stem), "status": meta.get("状態", ""),
                              "matched": matched, "repos": _split_list(meta.get("リポジトリ", "")),
                              "modules": _split_list(meta.get("モジュール", "")),
                              "cause_type": meta.get("原因の型", ""), "date": meta.get("日付", "")})
    cands.sort(key=lambda c: (-len(c["matched"]), c["id"]))
    res["candidates"] = cands
    out = Path(ctx["WORK_DIR"]) / CASE_CANDIDATES_FILE
    out.parent.mkdir(parents=True, exist_ok=True)
    res["file"] = str(out)
    out.write_text(json.dumps(res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    _print(res)


def _existing(path) -> str:
    return str(path) if path and Path(path).is_file() else ""


def cmd_case_params(args) -> None:
    ctx, code = _cr_context(args)
    res = {"agent": None, "CASE_FILE": None, "params": None, "warnings": ctx["WARNINGS"]}
    if code:
        res["errors"] = ctx["errors"]
        _print(res)
        sys.exit(code)
    if ctx["KIND"] is None or not ctx.get("CASE_FILE"):
        _print(res)
        return
    cr_path = Path(args.cr_path)
    cr = cr_path.name
    dsn, trs = [], []
    if args.status == CASE_STATUSES[0]:
        dsn = [str(p) for p in sorted((cr_path / "05_architecture").glob(f"*/DSN-{cr}*.md"))]
        trs = [str(p) for p in sorted((cr_path / "10_test-results").rglob(f"TRS-{cr}-*.md"))]
    params = {
        "MODE": "case",
        "CR_NUMBER": cr,
        "CR_PATH": str(cr_path),
        "INPUT_FILE": _existing(ctx["INPUT_FILE"]),
        "REPORT_FILE": _existing(ctx["REPORT_FILE"]),
        "FLOW_FILE": _existing(ctx["FLOW_FILE"]),
        "HISTORY_FILE": _existing(ctx["HISTORY_FILE"]),
        "DETAIL_FILES": ctx["DETAIL_FILES"],
        "TRIAL_FILES": ctx["TRIAL_FILES"],
        "KNOWLEDGE": ctx["KNOWLEDGE"],
        "TODAY": args.today,
        "CASE_CANDIDATES": _existing(Path(ctx["WORK_DIR"]) / CASE_CANDIDATES_FILE),
        "CASE_FILE": ctx["CASE_FILE"],
        "CASE_TEMPLATE_FILE": ctx["CASE_TEMPLATE_FILE"],
        "CASE_STATUS": args.status,
        "DSN_FILES": dsn,
        "TRS_FILES": trs,
    }
    if tuple(params) != CASE_AGENT_KEYS:
        raise RuntimeError("params のキーが CASE_AGENT_KEYS と違います")
    res.update({"agent": ctx["ASSIST_AGENT"], "CASE_FILE": ctx["CASE_FILE"], "params": params})
    _print(res)


def _index_text(rows: list) -> str:
    head = ["# 不具合事例の索引", "",
            "> `xddp_req_assist.py case-promote` が `DC-*.md` のメタデータから作り直す。直接編集しない。", "",
            join_row(list(CASE_META_ROWS)), join_row(["---"] * len(CASE_META_ROWS))]
    body = []
    for name, meta in rows:
        cells = [f"[{meta.get('ID', name)}]({name})"] + [meta.get(k, "") for k in CASE_META_ROWS[1:]]
        body.append(join_row(cells))
    return "\n".join(head + body) + "\n"


def rebuild_case_index(cases_dir: Path, warnings: list) -> Path:
    rows = []
    for p in sorted(cases_dir.glob(CASE_FILE_GLOB)):
        meta, _ = read_case_meta(p)
        if meta is None:
            warnings.append(f"事例を読めないため索引に入れません: {p.name}")
            continue
        rows.append((p.name, meta))
    rows.sort(key=lambda r: (r[1].get("日付", ""), r[0]), reverse=True)
    index = cases_dir / docs_layout.DEFECT_CASES_INDEX_FILE
    index.write_text(_index_text(rows), encoding="utf-8")
    return index


def cmd_case_promote(args) -> None:
    res = {"promoted": False, "file": None, "index": None, "errors": [], "warnings": []}
    ctx = _require_kind(args, res)
    if not ctx.get("CASE_FILE"):
        res["errors"].append("この種別には不具合事例の定義（case）がありません")
        _print(res)
        sys.exit(1)
    src = Path(ctx["CASE_FILE"])
    if not src.is_file():
        res["errors"].append(f"事例がありません: {src}")
        _print(res)
        sys.exit(1)
    meta, missing = read_case_meta(src)
    if meta is None or missing:
        res["errors"] += missing
        _print(res)
        sys.exit(1)
    docs = _docs_dir(ctx, res["warnings"])
    if docs is None:
        _print(res)
        return
    cases_dir = docs_layout.defect_cases_dir(docs)
    cases_dir.mkdir(exist_ok=True)
    dest = cases_dir / src.name
    dest.write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
    res["index"] = str(rebuild_case_index(cases_dir, res["warnings"]))
    res.update({"promoted": True, "file": str(dest)})
    _print(res)


def cmd_req_section(args) -> None:
    _print(req_section(Path(args.req_file), args.section))


def _agent_input_keys(path: Path) -> set:
    """`### Inputs (provided by the caller)`・`### Optional Input…` の節の宣言キー。"""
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


def _contract_errors(agent: str, contract) -> list:
    path = AGENTS_DIR / f"{agent}.md"
    if not path.is_file():
        return [f"エージェント定義 {path} がありません"]
    have = _agent_input_keys(path)
    errs = [f"{agent} の Inputs に `{k}` がありません" for k in contract if k not in have]
    errs += [f"{agent} の Inputs の `{k}` が入力の契約にありません" for k in sorted(have - set(contract))]
    return errs


def _h2_titles(path: Path) -> set:
    lines = _read_lines(path) or []
    return {norm(t) for _, lv, t in headings(lines) if lv == 2}


def _deep_errors(doc: dict) -> list:
    errs = []
    tpl = SKILL_DIR / doc["report"]["template"]
    text = tpl.read_text(encoding="utf-8")
    sd = doc["stop_decision"]
    if sd["item"] not in text:
        errs.append(f"stop_decision.item `{sd['item']}` が報告のテンプレートにありません")
    values = list(sd["continue_answers"]) + [sd["stop_answer"], sd["handoff_answer"]]
    if len(set(values)) != len(values):
        errs.append("stop_decision の continue_answers・stop_answer・handoff_answer の値が重複しています")
    for v in values:
        if f"`{v}`" not in text:
            errs.append(f"stop_decision の値 `{v}` が報告のテンプレートにコードスパンとしてありません")
    ho = sd["handoff"]
    in_titles = _h2_titles(SKILL_DIR / doc["input"]["template"])
    rep_titles = _h2_titles(tpl)
    for t in ho["input_sections"]:
        if norm(t) not in in_titles:
            errs.append(f"stop_decision.handoff.input_sections `{t}` が入力のテンプレートの `## ` の見出しにありません")
    for t in ho["report_sections"]:
        if norm(t) not in rep_titles:
            errs.append(f"stop_decision.handoff.report_sections `{t}` が報告のテンプレートの `## ` の見出しにありません")
    ids = _required_decision_ids(tpl)
    if not ids:
        errs.append("報告のテンプレートの判断の節（9.）に表がありません")
    for r in ho["decision_rows"]:
        if r not in ids:
            errs.append(f"stop_decision.handoff.decision_rows `{r}` が報告のテンプレートの判断の表にありません")
    return errs


def cmd_validate(args) -> None:
    kinds, global_errors, modes = [], [], {}
    for p, doc, errs in load_all():
        errs = list(errs)
        name = doc.get("name") if isinstance(doc, dict) else None
        if isinstance(doc, dict) and not errs:
            modes.setdefault(doc["development_mode"], []).append(p.name)
            errs += _contract_errors(doc["agent"], ASSIST_AGENT_KEYS)
            errs += _deep_errors(doc)
            if isinstance(doc.get("case"), dict):
                meta, _ = read_case_meta(SKILL_DIR / doc["case"]["template"])
                lacking = [r for r in CASE_META_ROWS if r not in (meta or {})]
                if lacking:
                    errs.append(f"case.template のメタデータの表に行がありません: {', '.join(lacking)}")
            cl = CHECKLISTS_DIR / f"{doc['report']['document_type']}.md"
            if not cl.is_file():
                errs.append(f"レビューのチェックリスト {cl} がありません")
        kinds.append({"file": p.name, "name": name, "errors": errs})
    for mode, files in modes.items():
        if len(files) > 1:
            global_errors.append(f"開発モード {mode} に対応する定義が2つ以上あります: {', '.join(files)}")
    global_errors += _contract_errors(DRAFT_AGENT, DRAFT_AGENT_KEYS)
    extra = [k for k in CASE_AGENT_KEYS if k not in ASSIST_AGENT_KEYS]
    if extra:
        global_errors.append(f"CASE_AGENT_KEYS に ASSIST_AGENT_KEYS に無いキーがあります: {', '.join(extra)}")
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

    def cr_parser(name, func, hlp):
        q = sub.add_parser(name, help=hlp)
        q.add_argument("--workspace-root", required=True, help="xddp.config.md を置くディレクトリ")
        q.add_argument("--cr-path", required=True, help="CR フォルダ")
        q.set_defaults(func=func)
        return q

    cr_parser("info", cmd_info, "CR の種別と要求書作成支援が使う値を出す")
    cr_parser("check-input", cmd_check_input, "入力ファイルの記入を確かめる")
    cr_parser("check-draft", cmd_check_draft, "REQ の下書きの必須小見出しを確かめる")
    cr_parser("state", cmd_state, "調査の状態と再実行で選べる始め方を出す")
    cr_parser("baseline", cmd_baseline, "調査の開始時の作業ツリーの変更と経緯のファイルを作る")
    q = cr_parser("trial-new", cmd_trial_new, "試行ファイルを作る")
    q.add_argument("--purpose", required=True, help="目的の名前（英小文字・数字・ハイフンで20文字まで）")
    q.add_argument("--today", default=None, help="作成日（YYYY-MM-DD。省略時は今日）")
    cr_parser("trials", cmd_trials, "試行の状態を出す")
    cr_parser("changes", cmd_changes, "試行の一時的な変更を VCS の差分と照らす")
    q = cr_parser("confirm", cmd_confirm, "判断の節の確定の欄に印を書く")
    q.add_argument("--today", required=True, help="確定の日付（YYYY-MM-DD）")
    cr_parser("clear-confirm", cmd_clear_confirm, "判断の節の確定の欄を空にする")
    q = cr_parser("handoff-note", cmd_handoff_note, "別の CR への引き継ぎファイルを作る")
    q.add_argument("--new-cr", required=True, help="新しい CR 番号")
    q.add_argument("--force", action="store_true", help="引き継ぎファイルが既にあっても作り直す")

    q = cr_parser("case-search", cmd_case_search, "不具合事例の候補を探す")
    q.add_argument("--query", action="append", default=[], help="人が頼んだ手がかりの文字列（複数可）")
    q = cr_parser("case-params", cmd_case_params, "MODE: case の起動に渡す値を出す")
    q.add_argument("--status", default="", choices=("",) + CASE_STATUSES, help="事例の状態（空は下書き）")
    q.add_argument("--today", required=True, help="日付（YYYY-MM-DD）")
    cr_parser("case-promote", cmd_case_promote, "不具合事例を {DOCS}/defect-cases/ に昇格し索引を作り直す")

    p = sub.add_parser("req-section", help="REQ の節の本文を出す（工程5 が使う）")
    p.add_argument("--req-file", required=True, help="REQ ファイル")
    p.add_argument("--section", required=True, help='見出しの文字列（例: "6. 制約条件"）')
    p.set_defaults(func=cmd_req_section)

    p = sub.add_parser("validate", help="すべての種別の定義を検査する")
    p.set_defaults(func=cmd_validate)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
