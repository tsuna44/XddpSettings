#!/usr/bin/env python3
"""refcheck.py — XDDP ツール自身の参照整合リント（L1・L3／トークン0）

自然言語プログラム（スキル・エージェント定義）は「コンパイラも型検査もない」ため、
機械検証が容易なのは参照整合性のみである。本スクリプトは以下9種を純 Python で静的検査する。

- 検査A: `apply "## X"` が参照先ファイルに実在する見出しを指すか（L1）
- 検査B: `subagent_type=xddp-XXX` がエージェント定義に解決し、引数契約が整合するか（L1）
- 検査C: テンプレートプレースホルダーの整合（L1・warning 中心＝過検出回避）
- 検査D: スキルの決定的スクリプト呼び出しが実在サブコマンド・フラグに解決するか（L3）
- 検査E: xddp-reviewer の DOCUMENT_TYPE 別チェックリストファイルの実在・構造整合（L1）
- 検査F: デプロイ対象における設計根拠・変更履歴記述の検出（L1）
- 検査G: xddp-common/procedures/ と「## Procedures Index」の整合（L1）
- 検査H: code-knowledge の宛先のパスを宛先ルーティング表（code-knowledge-boundary.md）以外が書いていないか（L1）
- 検査I: HEAD にあった見出しが作業ツリーで消え、同じファイルにその見出しへの参照が残っていないか（L1・warning のみ。
  git が無い・`--root` がリポジトリの最上位でない・HEAD が無い場合は飛ばす）

検査対象は `ClaudeCode/.claude/` のソース（`~/.claude/` のデプロイ済みコピーではない）。
LLM は一切起動しない（トークン0）。違反があれば exit code 非0。

出力契約:
  --json 指定時: stdout に {"ok": bool, "violations": [...], "counts": {...}} を出力。
  既定: 人可読サマリを stdout に出力。
  error を1件でも含めば exit 1、warning のみなら exit 0。

参照: plans/PLAN-20260725-p2-test-harness.md Section 3.1
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# 共通ユーティリティ
# ---------------------------------------------------------------------------

# スキルが参照する `~/.claude/` を、リポジトリ内の編集元へ読み替えるプレフィックス
HOME_CLAUDE_PREFIX = "~/.claude/"
REPO_CLAUDE_PREFIX = "ClaudeCode/.claude/"

# 検査Dで機械照合する決定的スクリプト（argparse を持つもの）。
# excel_dump.py・crs_md2excel.py は argparse 非使用のため対象外。
DETERMINISTIC_SCRIPTS = {
    "specout_bfs.py",
    "specout_verify_counts.py",
    "specout_slice.py",
    "merge_classification.py",
    "chd_sp_coverage.py",
    "artifact_lint.py",
    "xddp_gate_message.py",
    "xddp_gate_snapshot.py",
    "xddp_progress.py",
    "xddp_review_brief.py",
    "xddp_vcs.py",
    "promote.py",
    "collect_insights.py",
    "xddp_config.py",
    "domain_refs.py",
    "spec_version_delta.py",
    "specout_fieldtrace.py",
    "chd_cochange.py",
    "knowledge_place.py",
    "rulebook_files.py",
    "impact_hypotheses.py",
    "cochange_knowledge.py",
    "xddp_req_assist.py",
}

# 検査E: xddp-reviewer の遅延ロード契約
REVIEWER_AGENT_NAME = "xddp-reviewer"
REVIEWER_CHECKLIST_DIR = "skills/xddp-common/reviewer-checklists"
# `- \`DOCUMENT_TYPE\`: one of ANA / CRS / ...` から型集合を抽出する
DOCTYPE_DECL_RE = re.compile(
    r"^\s*-\s+`DOCUMENT_TYPE`\s*:\s*one of\s+(.+?)\s*$")
DOCTYPE_TOKEN_RE = re.compile(r"[A-Z]{3,}")
REVIEWER_REQUIRED_HEADINGS = ("Persona", "Primary Checklist")
# 次工程チェックリストを持たない型（§3.2 参照）。これら以外の型は
# `## Downstream Readiness:` 見出しを持つことが必須。
DOCTYPES_WITHOUT_DOWNSTREAM = frozenset({"TSP", "SPEC", "PLAN"})
DOWNSTREAM_HEADING_RE = re.compile(
    r"^#{2,}\s*Downstream Readiness:\s*([A-Z]+)\s*→")

HEADING_RE = re.compile(r"^#{2,}\s+(.*\S)\s*$")
APPLY_RE = re.compile(r'apply\s+"(#{2,}\s*[^"]+)"')
READ_TARGET_RE = re.compile(r"Read\s+`([^`]+)`")
SUBAGENT_RE = re.compile(r"subagent_type[=:]\s*`?([a-z][a-z0-9-]*)`?")
# ペイロードキー行（フェンス内の `KEY: value`。列0開始・非インデント）
PAYLOAD_KEY_RE = re.compile(r"^([A-Z][A-Z0-9_]*):")
# エージェント Inputs 節の宣言行（`- \`KEY\`: ...`）
INPUT_DECL_RE = re.compile(r"^\s*-\s+`([A-Z][A-Z0-9_]*)`")
# テンプレートプレースホルダー（独立トークン `{UPPER_SNAKE}`）
PLACEHOLDER_RE = re.compile(r"\{([A-Z][A-Z0-9_]*)\}")

# 検査C の例示除外リスト（plan 3.1「{DB}・{GPIO} 等のドメイン例示を error 判定しない」）。
# これらはテンプレート内で「記入例」として置かれる図・データ構造の説明トークンであり、
# スキルが実行時に置換する制御プレースホルダーではない。実測（2026-07-25）で確定。
# 変更時は test_refcheck.py の該当ケースも更新すること。
DOMAIN_EXAMPLE_PLACEHOLDERS = {
    # データモデル・状態機械の記入例
    "ENTITY_A", "ENTITY_B", "STATE_A", "STATE_B", "STATE_C",
    # 組み込み・Web の I/F 記入例
    "DB", "GPIO", "UART", "UART1", "ADDRESS", "RESOURCE", "METHOD",
    # 汎用の記入例プレースホルダー
    "M", "N", "NNN", "YYYY", "YYYYMMDD", "DATE", "DOMAIN", "ERROR_TYPE", "CONST_NAME",
    "SIDE_EFFECTS_DFD_PLACEHOLDER",
}
FLAG_RE = re.compile(r"--[a-z][a-z0-9-]*")


def _v(check, severity, file, line, message):
    return {
        "check": check,
        "severity": severity,
        "file": file,
        "line": line,
        "message": message,
    }


def normalize_heading(text: str) -> str:
    """見出しを比較用に正規化する。

    - 先頭の `#` 記号と空白を除去
    - 末尾の可変サフィックス（`(UR-016)`・`（up to N rounds）` 等の括弧補足）を1つ除去

    例: `## Regenerate CRS Excel (UR-016)` を `apply "## Regenerate CRS Excel"` と一致させる。
    """
    text = text.lstrip("#").strip()
    text = re.sub(r"\s*[\(（][^()（）]*[\)）]\s*$", "", text)
    return text.strip()


def extract_headings(path: Path) -> set[str]:
    headings = set()
    try:
        for raw in path.read_text(encoding="utf-8").splitlines():
            m = HEADING_RE.match(raw)
            if m:
                headings.add(normalize_heading(m.group(1)))
    except OSError:
        pass
    return headings


def resolve_claude_path(ref: str, repo_root: Path) -> Path | None:
    """`~/.claude/...` または相対パス表記をリポジトリ内の実ファイルへ解決する。

    プレースホルダー（`{...}`）を含むパスは静的解決不能のため None を返す。
    """
    if "{" in ref:
        return None
    if ref.startswith(HOME_CLAUDE_PREFIX):
        return repo_root / (REPO_CLAUDE_PREFIX + ref[len(HOME_CLAUDE_PREFIX):])
    return None


# ---------------------------------------------------------------------------
# ターゲット探索
# ---------------------------------------------------------------------------

def discover_skill_md(skills_dir: Path) -> list[Path]:
    return sorted(p for p in skills_dir.rglob("*.md"))


def discover_agent_md(agents_dir: Path) -> list[Path]:
    return sorted(p for p in agents_dir.glob("*.md"))


# ---------------------------------------------------------------------------
# 検査A: apply 見出し整合
# ---------------------------------------------------------------------------

def check_a_apply_headings(md_files: list[Path], repo_root: Path) -> list[dict]:
    violations: list[dict] = []
    heading_cache: dict[Path, set[str]] = {}

    def headings_for(path: Path) -> set[str]:
        if path not in heading_cache:
            heading_cache[path] = extract_headings(path)
        return heading_cache[path]

    for path in md_files:
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
        rel = str(path.relative_to(repo_root))
        for idx, line in enumerate(lines):
            for am in APPLY_RE.finditer(line):
                ref_heading = normalize_heading(am.group(1))
                # 対象ファイル解決: 当該行から上方向へ最も近い Read `<path>` を採用
                target_path, target_rel = _nearest_read_target(
                    lines, idx, path, repo_root
                )
                if target_path is None:
                    # Read が無ければ自ファイル内見出しを指すものとみなす
                    target_path, target_rel = path, rel
                if not target_path.exists():
                    violations.append(_v(
                        "A", "error", rel, idx + 1,
                        f'apply "## {ref_heading}" の Read 対象 {target_rel} が存在しない',
                    ))
                    continue
                if ref_heading not in headings_for(target_path):
                    violations.append(_v(
                        "A", "error", rel, idx + 1,
                        f'apply "## {ref_heading}" に一致する見出しが {target_rel} に無い',
                    ))
    return violations


def _nearest_read_target(lines, idx, self_path: Path, repo_root: Path):
    """apply 行 idx から上方向（同一行を含む）で最も近い Read `<path>` を解決する。"""
    for i in range(idx, -1, -1):
        m = READ_TARGET_RE.search(lines[i])
        if not m:
            continue
        ref = m.group(1)
        resolved = resolve_claude_path(ref, repo_root)
        if resolved is None:
            # 解決不能（プレースホルダー等）。この Read は無視して更に上を探す
            continue
        try:
            return resolved, str(resolved.relative_to(repo_root))
        except ValueError:
            return resolved, str(resolved)
    return None, None


# ---------------------------------------------------------------------------
# 検査B: subagent_type + 引数契約
# ---------------------------------------------------------------------------

INPUT_KEY_RE = re.compile(r"`([A-Z][A-Z0-9_]*)`")


def _parse_agent_inputs(path: Path):
    """エージェント定義から (required_keys, optional_keys, has_inputs_section) を返す。

    入力宣言は複数の記法を採る:
      - `` - `CR_NUMBER`, `CR_PATH`, `TODAY` `` … カンマ区切り複数キー（すべて必須）
      - `` - `MODULE_SCOPE`: 説明 `` … 単一キー＋説明
      - `` - `SPO_DIR` (MODE=update のみ): 説明 `` … 条件付き（任意扱い）
      - `` - `DESIGN_FEEDBACK` (optional, ...): 説明 `` … 明示的任意
    キーは各宣言バレットの「コロン前セグメント」からのみ抽出する（説明中の
    バッククォートトークンをキーと誤認しないため）。
    """
    required: set[str] = set()
    optional: set[str] = set()
    has_section = False
    section = None  # None / "required" / "optional"
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return required, optional, has_section
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("### "):
            low = stripped.lower()
            if "inputs (provided by the caller)" in low:
                section, has_section = "required", True
            elif "optional input" in low:
                section = "optional"
            else:
                section = None
            continue
        if section is None or not stripped.startswith("- "):
            continue
        # コロン前を「キーセグメント」とし、そこからのみキーを抽出
        key_segment = line.split(":", 1)[0]
        keys = INPUT_KEY_RE.findall(key_segment)
        if not keys:
            continue
        seg_low = key_segment.lower()
        is_optional = (
            section == "optional"
            or "optional" in seg_low
            or "のみ" in key_segment  # 条件付き（MODE=xxx のみ 等）
        )
        for key in keys:
            (optional if is_optional else required).add(key)
    return required, optional, has_section


def _parse_payload_keys(lines, start_idx):
    """subagent_type 行の直後にあるフェンスブロックから渡すキーを抽出する。

    戻り値 (passed_required, passed_optional, parsed)。
    parsed=False はフェンスが見つからずパース不能（best-effort で warning 対象）。
    """
    # フェンス開始を探す（subagent_type 行から数行以内）
    n = len(lines)
    fence_start = None
    for i in range(start_idx, min(start_idx + 4, n)):
        if lines[i].strip().startswith("```"):
            fence_start = i
            break
    if fence_start is None:
        return set(), set(), False
    passed_required: set[str] = set()
    passed_optional: set[str] = set()
    for i in range(fence_start + 1, n):
        line = lines[i]
        if line.strip().startswith("```"):
            break
        # 条件付きキー: 行頭に `（... の場合のみ ...）` を伴う → optional
        conditional = bool(re.match(r"^\s*[（(].*(のみ|only|場合).*[）)]", line))
        m = PAYLOAD_KEY_RE.match(line)
        if m:
            key = m.group(1)
            if conditional:
                passed_optional.add(key)
            else:
                passed_required.add(key)
            continue
        # 条件付きプレフィックス直後にキーが続くケース: `（... のみ追加）KEY: value`
        cm = re.match(r"^\s*[（(][^）)]*[）)]\s*([A-Z][A-Z0-9_]*):", line)
        if cm:
            passed_optional.add(cm.group(1))
    return passed_required, passed_optional, True


def check_b_subagents(skill_files: list[Path], agents_dir: Path, repo_root: Path) -> list[dict]:
    violations: list[dict] = []
    agent_cache: dict[str, tuple] = {}

    def agent_info(name: str):
        if name not in agent_cache:
            apath = agents_dir / f"{name}.md"
            if not apath.exists():
                agent_cache[name] = None
            else:
                req, opt, has_section = _parse_agent_inputs(apath)
                # エージェント本文全体に現れる UPPER_SNAKE トークン集合。
                # 入力を複数サブセクション（Config Inputs 等）に分けて宣言する
                # エージェントの過検出を避けるため、本文言及も「既知」とみなす。
                try:
                    body_tokens = set(INPUT_KEY_RE.findall(
                        apath.read_text(encoding="utf-8")))
                except OSError:
                    body_tokens = set()
                agent_cache[name] = (apath, req, opt, has_section, body_tokens)
        return agent_cache[name]

    for path in skill_files:
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
        rel = str(path.relative_to(repo_root))
        for idx, line in enumerate(lines):
            m = SUBAGENT_RE.search(line)
            if not m:
                continue
            name = m.group(1)
            info = agent_info(name)
            if info is None:
                violations.append(_v(
                    "B", "error", rel, idx + 1,
                    f"subagent_type={name} に対応するエージェント定義が agents/ に無い",
                ))
                continue
            apath, req, opt, has_section, body_tokens = info
            if not has_section:
                violations.append(_v(
                    "B", "warning", rel, idx + 1,
                    f"{name} は '### Inputs (provided by the caller)' 節を持たず契約照合をスキップ（best-effort）",
                ))
                continue
            passed_req, passed_opt, parsed = _parse_payload_keys(lines, idx)
            if not parsed:
                violations.append(_v(
                    "B", "warning", rel, idx + 1,
                    f"subagent_type={name} の pass ブロックが定型でなく契約照合をスキップ（best-effort）",
                ))
                continue
            # 「必須キーの欠落」検査は意図的に実施しない（過検出回避）:
            # spec-writer（create/update/update-design）等の多モードエージェントは
            # 単一の Inputs 節に全モードのキーを宣言し、conditional 入力も多いため、
            # モード別の必須集合を静的に厳密照合できず、ほぼ全件が偽陽性になる
            # （実測: この検査は 73 件の偽警告を生む）。plan 3.1「確実な誤りのみ／
            # 過検出で運用を破綻させない」に従い本方向は L4/L5 full-run スモーク
            # （実起動でエージェントが失敗する）に委ね、静的リントでは扱わない。
            #
            # エージェント本文のどこにも現れないキーを渡している（誤記/廃止候補）→ warning。
            # 一部エージェントは caller 注入のタスクブロック（CLASSIFICATION_TASK 等）を
            # 名前で参照しないため、error にすると正当な呼び出しを誤検出する。best-effort。
            known = req | opt | body_tokens
            for key in sorted(passed_req - known):
                violations.append(_v(
                    "B", "warning", rel, idx + 1,
                    f"呼び出し側が渡す `{key}` が {name} 定義のどこにも現れない（誤記/廃止キー候補 or caller注入タスク）",
                ))
    return violations


FIXER_AGENT_RE = re.compile(r"^(\s*)FIXER_AGENT:\s*`?([a-z][a-z0-9-]*)`?\s*$")
FIXER_PARAMS_RE = re.compile(r"^(\s*)FIXER_PARAMS:\s*$")
COND_PREFIX_RE = re.compile(r"^[（(][^）)]*[）)]\s*")
EXPAND_RE = re.compile(r"^\{([A-Za-z_][A-Za-z0-9_]*)(?:\s+の\s+.*)?\s*を展開\}$")
# `## Review Loop`（review-loop.md 手順5d）が FIXER_PARAMS に足すキー
REVIEW_LOOP_INJECTED_KEYS = ("FIX_STRATEGY", "ADDITIONAL_FIXES")


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip())


def _param_line_key(stripped: str):
    """FIXER_PARAMS・Let ブロックの1行から ('key', KEY) / ('expand', NAME) / None を返す。"""
    body = COND_PREFIX_RE.sub("", stripped)
    m = EXPAND_RE.match(body)
    if m:
        return ("expand", m.group(1))
    m = PAYLOAD_KEY_RE.match(body)
    if m:
        return ("key", m.group(1))
    return None


def _let_block_keys(lines, name: str):
    """同じファイルの `Let `{name}` =` の次の行から、空行かインデントの無い行までのキー集合。無ければ None。"""
    let_re = re.compile(r"^Let `\{?" + re.escape(name) + r"\}?` =\s*$")
    for i, line in enumerate(lines):
        if not let_re.match(line.strip()):
            continue
        keys: set[str] = set()
        for nxt in lines[i + 1:]:
            if not nxt.strip() or _indent(nxt) == 0:
                break
            parsed = _param_line_key(nxt.strip())
            if parsed and parsed[0] == "key":
                keys.add(parsed[1])
        return keys
    return None


def _parse_fixer_blocks(lines):
    """`FIXER_AGENT:` と、その後の `FIXER_PARAMS:` ブロックを列挙する。

    戻り値: [(agent, line_no(1始まり), [(kind, value, line_no)])]。
    ブロックは `FIXER_PARAMS:` の次の行から、空行か `FIXER_PARAMS:` 以下のインデントの行の前まで。
    """
    blocks = []
    n = len(lines)
    for idx, line in enumerate(lines):
        m = FIXER_AGENT_RE.match(line)
        if not m:
            continue
        agent = m.group(2)
        p_idx = None
        for j in range(idx + 1, min(idx + 6, n)):
            if FIXER_PARAMS_RE.match(lines[j]):
                p_idx = j
                break
        if p_idx is None:
            continue
        base = _indent(lines[p_idx])
        items = []
        for k in range(p_idx + 1, n):
            cur = lines[k]
            if not cur.strip() or _indent(cur) <= base:
                break
            parsed = _param_line_key(cur.strip())
            if parsed:
                items.append((parsed[0], parsed[1], k + 1))
        blocks.append((agent, idx + 1, items))
    return blocks


def check_b_fixer_params(skill_files: list[Path], agents_dir: Path, repo_root: Path) -> list[dict]:
    """`FIXER_AGENT`＋`FIXER_PARAMS` のキーを、修正エージェントの入力の定義と照合する（検査B）。

    - ブロックのキー（条件付きのキーを含む）が、エージェントの Inputs・Optional Inputs の節に無い → error
    - `{名前 を展開}` は同じファイルの `Let` のブロックのキーに展開して照合する。定義が無ければ warning
    - `## Review Loop` が足す `FIX_STRATEGY`・`ADDITIONAL_FIXES` がエージェントの入力に無い → error
    値は照合しない。
    """
    violations: list[dict] = []
    cache: dict[str, tuple | None] = {}

    def inputs(name: str):
        if name not in cache:
            apath = agents_dir / f"{name}.md"
            if not apath.exists():
                cache[name] = None
            else:
                req, opt, _ = _parse_agent_inputs(apath)
                cache[name] = (req | opt)
        return cache[name]

    for path in skill_files:
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
        rel = str(path.relative_to(repo_root))
        for agent, line_no, items in _parse_fixer_blocks(lines):
            defined = inputs(agent)
            if defined is None:
                violations.append(_v(
                    "B", "error", rel, line_no,
                    f"FIXER_AGENT: {agent} に対応するエージェント定義が agents/ に無い",
                ))
                continue
            for kind, value, item_line in items:
                if kind == "expand":
                    keys = _let_block_keys(lines, value)
                    if keys is None:
                        violations.append(_v(
                            "B", "warning", rel, item_line,
                            f"FIXER_PARAMS の {{{value} を展開}} の Let 定義が同じファイルに無く、照合を飛ばした",
                        ))
                        continue
                    check_keys = sorted(keys)
                else:
                    check_keys = [value]
                for key in check_keys:
                    if key not in defined:
                        violations.append(_v(
                            "B", "error", rel, item_line,
                            f"FIXER_PARAMS の `{key}` が {agent} の Inputs・Optional Inputs に定義されていない",
                        ))
            for key in REVIEW_LOOP_INJECTED_KEYS:
                if key not in defined:
                    violations.append(_v(
                        "B", "error", rel, line_no,
                        f"## Review Loop が FIXER_PARAMS に足す `{key}` が {agent} の Inputs・Optional Inputs に定義されていない",
                    ))
    return violations


def check_agent_name_frontmatter(agent_files: list[Path], repo_root: Path) -> list[dict]:
    """エージェント frontmatter の name: とファイル名の一致を確認（検査B補助）。"""
    violations: list[dict] = []
    for path in agent_files:
        rel = str(path.relative_to(repo_root))
        name_val = None
        try:
            for raw in path.read_text(encoding="utf-8").splitlines():
                mm = re.match(r"^name:\s*(\S+)", raw)
                if mm:
                    name_val = mm.group(1)
                    break
        except OSError:
            continue
        if name_val is not None and name_val != path.stem:
            violations.append(_v(
                "B", "error", rel, 1,
                f"frontmatter name: {name_val} がファイル名 {path.stem} と一致しない",
            ))
    return violations


def check_skill_name_frontmatter(skill_files: list[Path], repo_root: Path) -> list[dict]:
    """スキル frontmatter の name: とディレクトリ名の一致を確認（検査B補助。agent版の
    `check_agent_name_frontmatter` と対称——skill のディレクトリ名は Anthropic Agent Skills
    仕様の許可文字集合（小文字・数字・ハイフン）に準拠済みのため、変換なしで直接比較できる）。

    `discover_skill_md()` は `skills_dir.rglob("*.md")` で procedures/templates/
    reviewer-checklists 等の低頻度参照ファイルも拾うため、`SKILL.md` 本体のみを対象とする。
    """
    violations: list[dict] = []
    for path in skill_files:
        if path.name != "SKILL.md":
            continue
        rel = str(path.relative_to(repo_root))
        name_val = None
        try:
            for raw in path.read_text(encoding="utf-8").splitlines():
                mm = re.match(r"^name:\s*(\S+)", raw)
                if mm:
                    name_val = mm.group(1)
                    break
        except OSError:
            continue
        if name_val is None:
            violations.append(_v(
                "B", "warning", rel, 1,
                f"frontmatter に name: がない（ディレクトリ {path.parent.name} 用。"
                f"Anthropic Agent Skills 仕様では必須。期待値: {path.parent.name}）",
            ))
        elif name_val != path.parent.name:
            violations.append(_v(
                "B", "error", rel, 1,
                f"frontmatter name: {name_val} がディレクトリ名 {path.parent.name} と一致しない",
            ))
    return violations


# ---------------------------------------------------------------------------
# 検査C: テンプレートプレースホルダー（warning 中心）
# ---------------------------------------------------------------------------

def check_c_placeholders(skills_dir: Path, repo_root: Path) -> list[dict]:
    """テンプレートに現れるプレースホルダーの静的整合。

    ドメイン例示（{DB}・{GPIO} 等）と制御プレースホルダーの機械判別は困難なため、
    本検査は warning のみを出し exit code を汚さない（過検出回避。plan 3.1 検査C）。
    実際の未置換トークン検査（C2）は full-run スモークの構造アサートで実施する。
    """
    violations: list[dict] = []
    template_files = sorted(skills_dir.rglob("templates/*.md"))
    if not template_files:
        return violations
    # スキル本文（テンプレート以外）で言及されるプレースホルダー名の集合
    mentioned: set[str] = set()
    for path in skills_dir.rglob("*.md"):
        if "/templates/" in str(path).replace("\\", "/"):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except OSError:
            continue
        mentioned.update(PLACEHOLDER_RE.findall(text))
    for path in template_files:
        rel = str(path.relative_to(repo_root))
        try:
            text = path.read_text(encoding="utf-8")
        except OSError:
            continue
        tokens = set(PLACEHOLDER_RE.findall(text))
        # どのスキル本文からも言及されず、かつ既知のドメイン例示でもないプレースホルダー
        # = 置換漏れ候補（warning）。ドメイン例示は除外リストで抑止（過検出回避）。
        for tok in sorted(tokens - mentioned - DOMAIN_EXAMPLE_PLACEHOLDERS):
            violations.append(_v(
                "C", "warning", rel, 0,
                f"プレースホルダー {{{tok}}} はどのスキル本文からも言及されない（置換漏れ候補。誤検出なら例示除外リストへ追加）",
            ))
    return violations


# ---------------------------------------------------------------------------
# 検査D: スクリプト↔スキル結線（L3）
# ---------------------------------------------------------------------------

class ArgparseIntrospector:
    """対象スクリプトを `--help` サブプロセスで解析し、サブコマンド・フラグを取得する。

    plan 3.1 検査D の既定方式（移植性の高い --help サブプロセス方式）。
    """

    def __init__(self):
        self._top: dict[Path, dict] = {}
        self._sub: dict[tuple[Path, str], set[str]] = {}

    @staticmethod
    def _run_help(args: list[str]) -> str:
        try:
            proc = subprocess.run(
                args, capture_output=True, text=True, timeout=30,
            )
        except (OSError, subprocess.SubprocessError):
            return ""
        return (proc.stdout or "") + "\n" + (proc.stderr or "")

    def top(self, script: Path) -> dict:
        if script in self._top:
            return self._top[script]
        out = self._run_help([sys.executable, str(script), "--help"])
        subcommands: set[str] = set()
        # argparse の add_subparsers() は usage 行に `{a,b} ...`（末尾に可変長引数の `...`）を
        # 生成する。この形は要素数によらずサブコマンド集合の確実な目印となる（単一サブコマンドの
        # スクリプトでも `{load} ...` のように出力される）。
        for m in re.finditer(r"\{([a-z0-9,_-]+)\}\s*\.\.\.", out):
            parts = [p for p in m.group(1).split(",") if p]
            subcommands.update(parts)
        # フォールバック: `...` を伴わない `{a,b,c}`（複数要素 or ハイフン含む）も候補として拾う
        # （usage 行の折り返し等で `...` が別行に分離されるケースの保険）。
        for m in re.finditer(r"\{([a-z0-9,_-]+)\}", out):
            parts = [p for p in m.group(1).split(",") if p]
            if len(parts) >= 2 or any("-" in p for p in parts):
                subcommands.update(parts)
        flags = set(FLAG_RE.findall(out))
        info = {"subcommands": subcommands, "flags": flags, "available": bool(out.strip())}
        self._top[script] = info
        return info

    def sub_flags(self, script: Path, sub: str) -> set[str]:
        key = (script, sub)
        if key in self._sub:
            return self._sub[key]
        out = self._run_help([sys.executable, str(script), sub, "--help"])
        flags = set(FLAG_RE.findall(out))
        self._sub[key] = flags
        return flags


def _find_script_path(script_name: str, skills_dir: Path) -> Path | None:
    matches = list(skills_dir.rglob(f"scripts/{script_name}"))
    return matches[0] if matches else None


def _extract_script_calls(lines, scripts=DETERMINISTIC_SCRIPTS):
    """スキル本文から決定的スクリプト呼び出しを (line_idx, script, subcommand, flags) で返す。

    複数行 `\\` 継続を論理行に結合してから解析する。
    """
    # 論理行結合
    logical = []  # (start_idx, text)
    buf = ""
    start = None
    for idx, line in enumerate(lines):
        s = line.rstrip("\n")
        if start is None:
            start = idx
        if s.endswith("\\"):
            buf += s[:-1] + " "
            continue
        buf += s
        logical.append((start, buf))
        buf = ""
        start = None
    if buf:
        logical.append((start if start is not None else 0, buf))

    calls = []
    for start_idx, text in logical:
        for sm in re.finditer(r"([a-z_]+\.py)\b", text):
            name = sm.group(1)
            if name not in scripts:
                continue
            rest = text[sm.end():]
            # rest の先頭トークン列を解析。バッククォート・引用符終端で打ち切る
            rest = rest.split("`")[0]
            tokens = rest.split()
            subcommand = None
            flags = []
            for tok in tokens:
                if tok.startswith("--"):
                    fm = FLAG_RE.match(tok.strip("[]"))
                    if fm:
                        flags.append(fm.group(0))
                elif re.fullmatch(r"[a-z][a-z0-9-]*", tok) and subcommand is None and not flags:
                    subcommand = tok
                # プレースホルダー値・引用値はスキップ
            calls.append((start_idx, name, subcommand, flags))
    return calls


def check_d_script_wiring(skill_files: list[Path], skills_dir: Path, repo_root: Path,
                          introspector: ArgparseIntrospector | None = None,
                          deterministic_scripts=DETERMINISTIC_SCRIPTS) -> list[dict]:
    violations: list[dict] = []
    introspector = introspector or ArgparseIntrospector()
    script_paths: dict[str, Path | None] = {}

    for path in skill_files:
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
        rel = str(path.relative_to(repo_root))
        for line_idx, name, subcommand, flags in _extract_script_calls(lines, deterministic_scripts):
            if name not in script_paths:
                script_paths[name] = _find_script_path(name, skills_dir)
            spath = script_paths[name]
            if spath is None:
                violations.append(_v(
                    "D", "warning", rel, line_idx + 1,
                    f"{name} の実体が scripts/ に見つからず結線照合をスキップ",
                ))
                continue
            top = introspector.top(spath)
            if not top["available"]:
                violations.append(_v(
                    "D", "warning", rel, line_idx + 1,
                    f"{name} の --help 解析に失敗し結線照合をスキップ",
                ))
                continue
            has_subs = bool(top["subcommands"])
            if has_subs:
                if subcommand is None:
                    # 表・散文中の言及等。サブコマンド無し呼び出しは警告に留める
                    continue
                if subcommand not in top["subcommands"]:
                    violations.append(_v(
                        "D", "error", rel, line_idx + 1,
                        f"{name} {subcommand} は未定義サブコマンド（有効: {sorted(top['subcommands'])}）",
                    ))
                    continue
                valid_flags = introspector.sub_flags(spath, subcommand)
            else:
                valid_flags = top["flags"]
            for flag in flags:
                if flag not in valid_flags:
                    label = f"{name} {subcommand}".strip()
                    violations.append(_v(
                        "D", "error", rel, line_idx + 1,
                        f"{label} に未定義フラグ {flag}（有効: {sorted(valid_flags)}）",
                    ))
    return violations


# ---------------------------------------------------------------------------
# 検査E: xddp-reviewer チェックリスト遅延ロード契約
# ---------------------------------------------------------------------------

def check_e_reviewer_checklists(repo_root: Path, agents_dir: Path) -> list[dict]:
    """検査E: xddp-reviewer の DOCUMENT_TYPE ↔ チェックリストファイル整合（L1）。

    遅延ロードのパスは `{DOCUMENT_TYPE}` プレースホルダーを含むため検査A では解決できない
    （resolve_claude_path が None を返す）。その穴を埋める専用検査。
    xddp-reviewer.md が無いリポジトリ（フィクスチャ等）では何も検査しない。
    `agents_dir` は呼び出し元 `run()` が既に計算済みの値をそのまま受け取る
    （検査A〜Dとの実装スタイルを揃え、`REPO_CLAUDE_PREFIX` の二重管理を避けるため）。
    """
    violations: list[dict] = []
    claude_dir = agents_dir.parent
    agent_path = agents_dir / f"{REVIEWER_AGENT_NAME}.md"
    if not agent_path.exists():
        return violations
    agent_rel = str(agent_path.relative_to(repo_root))
    try:
        agent_lines = agent_path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return violations

    # (1) 遅延ロード指示そのものの残存を確認する（回帰ガード）
    if not any(REVIEWER_CHECKLIST_DIR in line for line in agent_lines):
        violations.append(_v(
            "E", "error", agent_rel, 0,
            f"{REVIEWER_CHECKLIST_DIR}/ への遅延ロード指示が本文から消えている",
        ))

    # (2) 有効な DOCUMENT_TYPE 集合を Inputs 宣言行から取得する
    doctypes: list[str] = []
    decl_line = 0
    for idx, line in enumerate(agent_lines):
        m = DOCTYPE_DECL_RE.match(line)
        if m:
            doctypes = DOCTYPE_TOKEN_RE.findall(m.group(1))
            decl_line = idx + 1
            break
    if not doctypes:
        violations.append(_v(
            "E", "error", agent_rel, 0,
            "`DOCUMENT_TYPE`: one of ... の宣言行が見つからない（検査E が型集合を導出できない）",
        ))
        return violations

    # (3) 型ごとにファイル実在と必須見出しを検査する
    checklist_dir = claude_dir / REVIEWER_CHECKLIST_DIR
    for dt in doctypes:
        path = checklist_dir / f"{dt}.md"
        if not path.exists():
            violations.append(_v(
                "E", "error", agent_rel, decl_line,
                f"DOCUMENT_TYPE={dt} に対応する {REVIEWER_CHECKLIST_DIR}/{dt}.md が無い",
            ))
            continue
        rel = str(path.relative_to(repo_root))
        headings = extract_headings(path)
        for required in REVIEWER_REQUIRED_HEADINGS:
            if required not in headings:
                violations.append(_v(
                    "E", "error", rel, 0,
                    f"必須見出し `## {required}` が無い",
                ))
        # 次工程見出しの左辺は当該ファイルの DOCUMENT_TYPE と一致していること
        found_downstream = False
        try:
            for lidx, line in enumerate(path.read_text(encoding="utf-8").splitlines()):
                dm = DOWNSTREAM_HEADING_RE.match(line)
                if dm:
                    found_downstream = True
                    if dm.group(1) != dt:
                        violations.append(_v(
                            "E", "error", rel, lidx + 1,
                            f"次工程見出しの起点 {dm.group(1)} がファイルの DOCUMENT_TYPE {dt} と一致しない",
                        ))
        except OSError:
            pass
        # 見出し節ごと丸ごと欠落したケース（起点不一致とは別に検出する必要がある）
        if dt not in DOCTYPES_WITHOUT_DOWNSTREAM and not found_downstream:
            violations.append(_v(
                "E", "error", rel, 0,
                f"DOCUMENT_TYPE={dt} は次工程チェックリストを持つ型だが "
                "`## Downstream Readiness:` 見出しが無い",
            ))

    # (4) 型集合に無い余剰ファイル（置き忘れ）は warning
    if checklist_dir.is_dir():
        known = {f"{dt}.md" for dt in doctypes}
        for path in sorted(checklist_dir.glob("*.md")):
            if path.name not in known:
                violations.append(_v(
                    "E", "warning", str(path.relative_to(repo_root)), 0,
                    f"どの DOCUMENT_TYPE にも対応しないチェックリストファイル（{sorted(known)} 以外）",
                ))
    return violations


# ---------------------------------------------------------------------------
# 検査F: デプロイ対象における設計根拠・変更履歴記述の検出（L1）
# ---------------------------------------------------------------------------

PLAN_REF_RE = re.compile(r"PLAN-\d{8}")
OLD_STEP_RE = re.compile(r"旧\s*(?:Step|Phase)")
HISTORY_WARNING_SUBSTRINGS = ("従来は", "以前は", "変更前は")
# `skills/...` / `agents/...` 形式（REPO_CLAUDE_PREFIX を除いた相対パス）での完全一致除外。
# PLAN ファイルパスを引数に取るスキルの例示であり機能上必須のため。
CHECK_F_EXCLUDED_FILES = frozenset({"skills/xddp-plan-review/SKILL.md"})


def _is_check_f_excluded(rel_to_claude_posix: str) -> bool:
    if "/templates/" in rel_to_claude_posix or rel_to_claude_posix.startswith("templates/"):
        return True
    if "/scripts/" in rel_to_claude_posix or rel_to_claude_posix.startswith("scripts/"):
        return True
    return rel_to_claude_posix in CHECK_F_EXCLUDED_FILES


def check_f_history_leakage(md_files: list[Path], repo_root: Path) -> list[dict]:
    violations: list[dict] = []
    claude_root = repo_root / REPO_CLAUDE_PREFIX
    for path in md_files:
        try:
            rel_to_claude = path.relative_to(claude_root).as_posix()
        except ValueError:
            continue
        if _is_check_f_excluded(rel_to_claude):
            continue
        rel = str(path.relative_to(repo_root))
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
        for idx, line in enumerate(lines):
            if PLAN_REF_RE.search(line):
                violations.append(_v(
                    "F", "error", rel, idx + 1,
                    "デプロイ対象に PLAN- 参照が残っている（実行時に不要な情報。変更経緯は plans/ に記録する）",
                ))
            if OLD_STEP_RE.search(line):
                violations.append(_v(
                    "F", "error", rel, idx + 1,
                    "「旧 Step」「旧 Phase」等、廃止済み手順への言及が残っている",
                ))
            if any(p in line for p in HISTORY_WARNING_SUBSTRINGS):
                violations.append(_v(
                    "F", "warning", rel, idx + 1,
                    "履歴記述（「従来は」「以前は」「変更前は」）の可能性。実行時に不要なら削除を検討",
                ))
    return violations


# ---------------------------------------------------------------------------
# 検査G: xddp-common/procedures/ と「## Procedures Index」の整合（L1）
# ---------------------------------------------------------------------------

PROCEDURES_DIR_REL = "skills/xddp-common/procedures"
PROCEDURES_INDEX_HEADING = "Procedures Index"
PROCEDURES_INDEX_ITEM_RE = re.compile(r"^-\s+`([a-z0-9-]+\.md)`")


def check_g_procedures_index(repo_root: Path) -> list[dict]:
    violations: list[dict] = []
    claude_root = repo_root / REPO_CLAUDE_PREFIX
    common_skill = claude_root / "skills/xddp-common/SKILL.md"
    procedures_dir = claude_root / PROCEDURES_DIR_REL
    if not common_skill.exists():
        return violations
    common_rel = str(common_skill.relative_to(repo_root))
    try:
        lines = common_skill.read_text(encoding="utf-8").splitlines()
    except OSError:
        return violations

    start = None
    for i, line in enumerate(lines):
        if line.startswith("## ") and normalize_heading(line) == PROCEDURES_INDEX_HEADING:
            start = i + 1
            break
    actual = {p.name for p in procedures_dir.glob("*.md")} if procedures_dir.is_dir() else set()
    if start is None:
        if actual:
            violations.append(_v(
                "G", "error", common_rel, 0,
                "`procedures/` にファイルが存在するのに「## Procedures Index」が無い",
            ))
        return violations
    end = start
    while end < len(lines) and not lines[end].startswith("## "):
        end += 1

    indexed: set[str] = set()
    for i in range(start, end):
        m = PROCEDURES_INDEX_ITEM_RE.match(lines[i].strip())
        if m:
            indexed.add(m.group(1))

    for missing in sorted(actual - indexed):
        violations.append(_v(
            "G", "error", common_rel, start,
            f"`procedures/{missing}` が「## Procedures Index」に記載されていない",
        ))
    for stale in sorted(indexed - actual):
        violations.append(_v(
            "G", "error", common_rel, start,
            f"「## Procedures Index」が参照する `procedures/{stale}` が実在しない",
        ))

    for path in sorted(procedures_dir.glob("*.md")) if procedures_dir.is_dir() else []:
        rel = str(path.relative_to(repo_root))
        try:
            proc_lines = path.read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
        h2_lines = [l for l in proc_lines if l.startswith("## ")]
        if len(h2_lines) != 1:
            violations.append(_v(
                "G", "error", rel, 0,
                f"procedures/*.md は1ファイル1見出し（`## `）である必要があるが {len(h2_lines)} 個検出",
            ))
            continue
        expected_name = normalize_heading(h2_lines[0]).lower().replace(" ", "-") + ".md"
        if expected_name != path.name:
            violations.append(_v(
                "G", "error", rel, 0,
                f"ファイル名が見出し名の kebab-case と一致しない（期待: {expected_name}）",
            ))
    return violations


# ---------------------------------------------------------------------------
# 検査H: code-knowledge の宛先のパスの単一情報源（L1）
# ---------------------------------------------------------------------------

CHECK_H_SOURCE = "skills/xddp-rules/code-knowledge-boundary.md"
# 共有の知見のディレクトリ名は docs_layout.SHARED_KNOWLEDGE_DIRS（ツールの定数なので refcheck 自身のリポジトリから読む）
DOCS_LAYOUT_PATH = (Path(__file__).resolve().parents[2] / REPO_CLAUDE_PREFIX
                    / "skills/xddp-common/scripts/docs_layout.py")


def _shared_knowledge_dirs() -> tuple:
    spec = importlib.util.spec_from_file_location("_refcheck_docs_layout", DOCS_LAYOUT_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return tuple(module.SHARED_KNOWLEDGE_DIRS)


def _check_h_patterns() -> list:
    dirs = "|".join(re.escape(d) for d in _shared_knowledge_dirs())
    return [
        # `_flows/{DOMAIN}-…` 等: 共有の知見のディレクトリの直後のファイル名にプレースホルダー
        re.compile(rf"(?<![A-Za-z0-9])(?:{dirs})/[^\s`/|)（]*\{{"),
        # 制約の書き先
        re.compile(r"\{MODULE\}/constraints\.md"),
    ]


def check_h_knowledge_paths(md_files: list[Path], repo_root: Path) -> list[dict]:
    violations: list[dict] = []
    claude_root = repo_root / REPO_CLAUDE_PREFIX
    patterns = _check_h_patterns()
    for path in md_files:
        try:
            rel_to_claude = path.relative_to(claude_root).as_posix()
        except ValueError:
            continue
        if rel_to_claude == CHECK_H_SOURCE or "/templates/" in rel_to_claude:
            continue
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
        for idx, line in enumerate(lines):
            if any(p.search(line) for p in patterns):
                violations.append(_v(
                    "H", "error", str(path.relative_to(repo_root)), idx + 1,
                    "code-knowledge の宛先のパスを書いている。宛先ルーティング表（code-knowledge-boundary.md）"
                    "の行の名前で引き、制約は knowledge_place.py upsert の出力の file を使う",
                ))
    return violations


# ---------------------------------------------------------------------------
# 検査I: HEAD から消えた見出しへの参照の残り（L1・warning）
# ---------------------------------------------------------------------------

# 検査I の見出し: `##`〜`####`（コードフェンスの中は除く）
CHECK_I_HEADING_RE = re.compile(r"^#{2,4}\s+(.*\S)\s*$")
FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")
# Step の見出しのラベル部分（`Step B3: …`・`Step C2, C3: …`・`Step -1`・`Step C'`）
STEP_LABEL_TOKEN = r"-?[A-Za-z0-9][A-Za-z0-9.'\-]*"
STEP_HEAD_RE = re.compile(rf"^Step\s+({STEP_LABEL_TOKEN}(?:\s*,\s*{STEP_LABEL_TOKEN})*)")
# 呼び出し元の git フックが設定する変数を外し、`-C {repo_root}` のリポジトリだけを見る
GIT_ENV_DROP = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")


def _git(repo_root: Path, *args: str):
    """git を実行し stdout を返す。失敗したら None。"""
    env = {k: v for k, v in os.environ.items() if k not in GIT_ENV_DROP}
    try:
        proc = subprocess.run(["git", "-C", str(repo_root), *args],
                              capture_output=True, env=env)
    except OSError:
        return None
    if proc.returncode != 0:
        return None
    return proc.stdout.decode("utf-8", errors="replace")


def _check_i_headings(text: str) -> list[tuple[int, str]]:
    """(行番号, 見出しの本文) を返す。コードフェンスの中は除く。"""
    out = []
    fence = None
    for idx, line in enumerate(text.splitlines()):
        fm = FENCE_RE.match(line)
        if fm:
            mark = fm.group(1)[0]
            if fence is None:
                fence = mark
            elif fence == mark:
                fence = None
            continue
        if fence is not None:
            continue
        m = CHECK_I_HEADING_RE.match(line)
        if m:
            out.append((idx + 1, m.group(1)))
    return out


def _step_labels(norm: str) -> list[str]:
    """正規化した見出しが Step の見出しならラベル（`Step B3` 等）の一覧、そうでなければ []。"""
    m = STEP_HEAD_RE.match(norm)
    if not norm.startswith("Step ") or not m:
        return []
    return ["Step " + tok.strip() for tok in m.group(1).split(",")]


def _step_ref_re(label: str):
    body = re.escape(label[len("Step "):])
    return re.compile(rf"(?<![A-Za-z0-9\-])Step\s+{body}(?![A-Za-z0-9\-']|\.\d)")


def _plain_ref_re(norm: str):
    return re.compile(rf"#{{2,}}\s*{re.escape(norm)}(?![A-Za-z0-9])")


def check_i_lost_headings(md_files: list[Path], repo_root: Path) -> list[dict]:
    if shutil.which("git") is None:
        return []
    top = _git(repo_root, "rev-parse", "--show-toplevel")
    if top is None or Path(top.strip()).resolve() != repo_root.resolve():
        return []
    if _git(repo_root, "rev-parse", "--verify", "-q", "HEAD") is None:
        return []
    changed = _git(repo_root, "diff", "--name-only", "-z", "HEAD", "--", REPO_CLAUDE_PREFIX)
    if changed is None:
        return []
    changed_set = {p for p in changed.split("\0") if p}

    texts: dict[Path, str] = {}
    for path in md_files:
        try:
            texts[path] = path.read_text(encoding="utf-8")
        except OSError:
            continue
    work_headings = {p: _check_i_headings(t) for p, t in texts.items()}
    # 「他のファイルにあれば移った」の判定用: 見出しの全文 → それを持つファイル
    plain_owners: dict[str, set[Path]] = {}
    for p, hs in work_headings.items():
        for _, h in hs:
            plain_owners.setdefault(normalize_heading(h), set()).add(p)

    violations: list[dict] = []
    for path in md_files:
        rel = path.relative_to(repo_root).as_posix()
        if rel not in changed_set or path not in texts:
            continue  # 変わっていない・作業ツリーに無い
        head_text = _git(repo_root, "show", f"HEAD:{rel}")
        if head_text is None:
            continue  # HEAD に無い（新しいファイル）
        cur_heads = work_headings[path]
        cur_norms = {normalize_heading(h) for _, h in cur_heads}
        cur_labels = {lab for n in cur_norms for lab in _step_labels(n)}
        heading_lines = {ln for ln, _ in cur_heads}
        lines = texts[path].splitlines()

        lost: list[tuple[str, re.Pattern]] = []
        seen: set[str] = set()
        for _, h in _check_i_headings(head_text):
            norm = normalize_heading(h)
            labels = _step_labels(norm)
            if labels:
                for lab in labels:
                    if lab not in cur_labels and lab not in seen:
                        seen.add(lab)
                        lost.append((lab, _step_ref_re(lab)))
            elif norm not in cur_norms and not (plain_owners.get(norm, set()) - {path}):
                if norm not in seen:
                    seen.add(norm)
                    lost.append((f"## {norm}", _plain_ref_re(norm)))

        for name, pat in lost:
            refs = [i + 1 for i, line in enumerate(lines)
                    if (i + 1) not in heading_lines and pat.search(line)]
            if refs:
                violations.append(_v(
                    "I", "warning", rel, refs[0],
                    f"HEAD にあった見出し『{name}』が無くなり、{'・'.join(f'{n}行' for n in refs)} が参照している。"
                    "意図した削除か確かめる（意図しない削除なら戻す。意図した削除なら参照を直す）",
                ))
    return violations


# ---------------------------------------------------------------------------
# ランナー
# ---------------------------------------------------------------------------

def run(repo_root: Path, checks="ABCDEFGHI",introspector: ArgparseIntrospector | None = None) -> list[dict]:
    skills_dir = repo_root / "ClaudeCode/.claude/skills"
    agents_dir = repo_root / "ClaudeCode/.claude/agents"
    skill_files = discover_skill_md(skills_dir) if skills_dir.exists() else []
    agent_files = discover_agent_md(agents_dir) if agents_dir.exists() else []

    violations: list[dict] = []
    if "A" in checks:
        violations += check_a_apply_headings(skill_files + agent_files, repo_root)
    if "B" in checks:
        violations += check_agent_name_frontmatter(agent_files, repo_root)
        violations += check_skill_name_frontmatter(skill_files, repo_root)
        violations += check_b_subagents(skill_files, agents_dir, repo_root)
        violations += check_b_fixer_params(skill_files, agents_dir, repo_root)
    if "C" in checks:
        violations += check_c_placeholders(skills_dir, repo_root)
    if "D" in checks:
        violations += check_d_script_wiring(skill_files, skills_dir, repo_root, introspector)
    if "E" in checks:
        violations += check_e_reviewer_checklists(repo_root, agents_dir)
    if "F" in checks:
        violations += check_f_history_leakage(skill_files + agent_files, repo_root)
    if "G" in checks:
        violations += check_g_procedures_index(repo_root)
    if "H" in checks:
        violations += check_h_knowledge_paths(skill_files + agent_files, repo_root)
    if "I" in checks:
        violations += check_i_lost_headings(skill_files + agent_files, repo_root)
    return violations


def summarize(violations: list[dict]):
    errors = [v for v in violations if v["severity"] == "error"]
    warnings = [v for v in violations if v["severity"] == "warning"]
    return {"errors": len(errors), "warnings": len(warnings), "total": len(violations)}


def _find_repo_root(start: Path) -> Path:
    cur = start.resolve()
    for cand in [cur, *cur.parents]:
        if (cand / "ClaudeCode/.claude/skills").exists():
            return cand
    return cur


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="XDDP ツール参照整合リント（L1・L3）")
    parser.add_argument("--root", type=Path, default=None,
                        help="リポジトリルート（既定: このスクリプトから自動探索）")
    parser.add_argument("--checks", default="ABCDEFGHI",
                        help="実行する検査（A/B/C/D/E/F/G/H/I の部分集合。既定: ABCDEFGHI）")
    parser.add_argument("--json", action="store_true", help="機械可読 JSON を出力")
    args = parser.parse_args(argv)

    repo_root = args.root.resolve() if args.root else _find_repo_root(Path(__file__).parent)
    violations = run(repo_root, checks=args.checks.upper())
    counts = summarize(violations)
    ok = counts["errors"] == 0

    if args.json:
        print(json.dumps({"ok": ok, "counts": counts, "violations": violations},
                         ensure_ascii=False, indent=2))
    else:
        for v in violations:
            mark = "❌" if v["severity"] == "error" else "⚠️"
            loc = f"{v['file']}:{v['line']}" if v["line"] else v["file"]
            print(f"{mark} [{v['check']}] {loc}  {v['message']}")
        status = "OK" if ok else "NG"
        print(f"\nrefcheck: {status}  errors={counts['errors']} warnings={counts['warnings']}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
