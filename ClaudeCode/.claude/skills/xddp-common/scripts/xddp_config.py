"""
xddp_config.py — xddp.config.md パース CLI

`xddp.config.md`（フェンス付きコードブロック内の `KEY: value` 行・ネストしたマッピング・
`KEY.{repo}: value` 形式のリポジトリ別上書き）を解析し、CR に依存しない標準設定バンドルを
JSON で出力する。`## Load Config` の Process を機械化したもの。標準ライブラリのみに依存する。

Usage:
  python3 xddp_config.py load --format json --start-dir .
  python3 xddp_config.py load --list-keys
  python3 xddp_config.py cr-mode --workspace-root W --cr-path C

load:    成功時は stdout に設定バンドル JSON。不正値の警告は stderr（1行1件）。
         失敗時は exit code 非0 + stderr にメッセージ。
cr-mode: CR の開発モードを解決し、stdout に
         {"DEVELOPMENT_MODE": "change|new|defect", "SOURCE": "progress|config|default", "WARNINGS": [...]}
         を出す。progress.md の `**開発モード：**` 行 → xddp.config.md の DEVELOPMENT_MODE →
         既定 `change` の順。値の誤り・progress.md や config が無い・読めないときも終了コード 0
         （WARNINGS に理由を入れる）。

終了コード: 0=成功 / 1=実行時エラー / 2=使用法エラー（argparse既定）/ 3=xddp.config.md 未検出（load のみ）。
"""

import argparse
import json
import re
import sys
from pathlib import Path

CONFIG_FILENAME = "xddp.config.md"

TOP_HEADER_RE = re.compile(r"^([A-Z][A-Z0-9_]*):\s*$")
# キー本体は大文字英数字・アンダースコアのみだが、`.{repo}` サフィックス（repo名は
# 実フォルダ名そのもの＝小文字・ハイフンを含みうる）を許容する。
TOP_KV_RE = re.compile(r"^([A-Z][A-Z0-9_]*(?:\.[A-Za-z0-9_-]+)?):\s*(.*)$")
SUB_KV_RE = re.compile(r"^\s+([^\s:][^:]*):\s*(.*)$")

SIMPLE_DEFAULTS = {
    "XDDP_DIR": "xddp",
    "DOCS_DIR": "baseline_docs",
    "DEVELOPMENT_MODE": "change",
    "CR_PROFILE": "full",
    "MIN_COVERAGE": 80,
    "TEST_COVERAGE_TARGET": "C1",
    "SPECOUT_EXCLUDE_PATTERNS": (
        "tests/,test/,__tests__/,spec/,specs/,__mocks__/,fixtures/,vendor/,node_modules/"
    ),
    "SPECOUT_INCLUDE_EXTENSIONS": "",
    "SPECOUT_MAX_WAVE_DEPTH": 6,
    "SPECOUT_MAX_AFFECTED_FILES": 20,
    "SPECOUT_MAX_FILES_PER_MODULE": 10,
    "SPECOUT_DIAGRAM_LEVEL": "standard",
    "SPECOUT_SEQUENCE_LEVELS": "module, class",
    "SPECOUT_BACKEND": "auto",
    "SPECOUT_CLASSIFY_CHUNK_SIZE": 40,
    "SPECOUT_CLASSIFY_PARALLEL": 4,
    "SPECOUT_HIT_FILTER": "conservative",
    "SPECOUT_CROSS_PROPAGATE": "true",
    "SPECOUT_SEED_GATE": "true",
    "SPECOUT_WAVE_HIT_BUDGET": 10000,
    "SPECOUT_LLM_HIT_BUDGET": 160,
    "SPECOUT_SLICE": "auto",
    "SPECOUT_SLICE_IGNORE_CALLS": "",
    "SPECOUT_SLICE_H_AS": "auto",
    "SPECOUT_SLICE_PYTHON_BIN": "",
    "SPECOUT_CALLSLOT_MAX_PER_FIELD": 30,
    "SPECOUT_CALLSLOT_MAX_WAVE_DEPTH": 2,
    "DESIGN_MAX_SP_PER_FILE": 10,
    "DESIGN_MAX_SYMBOLS_PER_FILE": 30,
    "DESIGN_COCHANGE_MIN_FIELDS": 3,
    "DESIGN_COCHANGE_MAX_DEPTH": 4,
    "TEST_FRAMEWORK": "auto",
    "MD2EXCEL_PYTHON_BIN": "",
    "VCS_TYPE": "auto",
    "VCS_BRANCH_PREFIX": "feature/",
    "VCS_AUTO_BRANCH": True,
    "VCS_COMMIT_ON_STEP": "7,10",
    "VCS_BASE_BRANCH": "auto",
    "VERIFY_LINT_COMMAND": "",
    "VERIFY_BUILD_COMMAND": "",
    "VERIFY_TYPECHECK_COMMAND": "",
    "VERIFY_TOOL_TIMEOUT_SEC": 600,
}

# `xddp-04-specout/SKILL.md` 本文が既に使用している短縮エイリアス名（`## Load Config` の
# 既存出力と一致させるため、パース元のキー名とは別名で出力する）
ALIASES = {
    "SPECOUT_EXCLUDE_PATTERNS": "EXCLUDE_PATTERNS",
    "SPECOUT_INCLUDE_EXTENSIONS": "INCLUDE_EXTENSIONS",
    "SPECOUT_MAX_WAVE_DEPTH": "MAX_WAVE_DEPTH",
}

INT_KEYS = {
    "MIN_COVERAGE", "SPECOUT_MAX_WAVE_DEPTH", "SPECOUT_MAX_AFFECTED_FILES",
    "SPECOUT_MAX_FILES_PER_MODULE", "SPECOUT_CLASSIFY_CHUNK_SIZE", "SPECOUT_CLASSIFY_PARALLEL",
    "SPECOUT_WAVE_HIT_BUDGET", "SPECOUT_LLM_HIT_BUDGET",
    "SPECOUT_CALLSLOT_MAX_PER_FIELD", "SPECOUT_CALLSLOT_MAX_WAVE_DEPTH",
    "DESIGN_MAX_SP_PER_FILE", "DESIGN_MAX_SYMBOLS_PER_FILE", "VERIFY_TOOL_TIMEOUT_SEC",
    "DESIGN_COCHANGE_MIN_FIELDS", "DESIGN_COCHANGE_MAX_DEPTH",
}
BOOL_KEYS = {"VCS_AUTO_BRANCH"}
VALID_VCS_TYPES = ("auto", "git", "none")
# 開発モードの値の一覧（ここだけに置く。xddp_profile.py・xddp_req_assist.py もこれを使う）
VALID_DEVELOPMENT_MODES = ("change", "new", "defect")
DEFAULT_DEVELOPMENT_MODE = "change"
DEV_MODE_PREFIX = "**開発モード：**"

# リポジトリ単位上書き（`{KEY}.{repo}: value`）を持つキー
OVERRIDE_BASES = (
    "SPECOUT_BACKEND", "VERIFY_LINT_COMMAND", "VERIFY_BUILD_COMMAND", "VERIFY_TYPECHECK_COMMAND",
)

KEY_DOCS = [
    {"key": "WORKSPACE_ROOT", "default": "(computed)", "consumer": "xddp.config.md のあるディレクトリ。全スキル"},
    {"key": "XDDP_DIR", "default": "xddp", "consumer": "CR Resolution・全スキル"},
    {"key": "DOCS_DIR", "default": "baseline_docs", "consumer": "xddp-close・xddp-11-specs 等"},
    {"key": "DOCS", "default": "(computed = WORKSPACE_ROOT/DOCS_DIR)", "consumer": "同上"},
    {"key": "REPOS_MAP", "default": "{}", "consumer": "全スキル（マルチリポジトリ解決）"},
    {"key": "REPOS_KEYS", "default": "[]", "consumer": "同上"},
    {"key": "IS_MULTI", "default": "(computed = len(REPOS_KEYS) >= 2)", "consumer": "cross/ 成果物生成判定"},
    {"key": "DEVELOPMENT_MODE", "default": "change", "consumer": "xddp-04-specout・xddp-06-design Step A3・xddp-09-test（new でスキップ）。値は change/new/defect（defect は change と同じ工程を通る）。CR ごとに progress.md の `**開発モード：**` 行で上書き（cr-mode。CR Resolution Step 1.Z）"},
    {"key": "CR_PROFILE", "default": "full", "consumer": "新しい CR のプロファイル名（xddp-01-init が CR に写す）。CR 単位の値と工程ごとの設定値は xddp_profile.py が解決する（CR Resolution Step 1.X・Resolve Step Profile）"},
    {"key": "MIN_COVERAGE", "default": "80", "consumer": "xddp-10-test-run"},
    {"key": "TEST_COVERAGE_TARGET", "default": "C1", "consumer": "xddp-09-test"},
    {"key": "EXCLUDE_PATTERNS", "default": "tests/,test/,...", "consumer": "波紋調査（xddp-04-specout・xddp-investigate・xddp-05-arch）・回帰の範囲（xddp-06-design Step A3・Regression Status）・一緒に直す候補（xddp-06-design Step A2.5・Regression Status）"},
    {"key": "INCLUDE_EXTENSIONS", "default": "(空)", "consumer": "波紋調査（xddp-04-specout・xddp-investigate・xddp-05-arch）・回帰の範囲（xddp-06-design Step A3・Regression Status）・一緒に直す候補（xddp-06-design Step A2.5・Regression Status）"},
    {"key": "MAX_WAVE_DEPTH", "default": "6", "consumer": "波紋調査（xddp-04-specout・xddp-investigate・xddp-05-arch）（探索の起点の波から数える波数。上限で自動完了）"},
    {"key": "SPECOUT_MAX_AFFECTED_FILES", "default": "20", "consumer": "SPO の仕上げ（xddp-04-specout・xddp-investigate・xddp-05-arch）（変更の中心として扱うファイル数の目安。シードの直接参照ファイル数で CR 分割を警告し、追加下調べもこの件数まで〔repo ごとの累計〕）"},
    {"key": "SPECOUT_MAX_FILES_PER_MODULE", "default": "10", "consumer": "SPO の仕上げ（xddp-04-specout・xddp-investigate・xddp-05-arch）（モジュールファイル分割）"},
    {"key": "SPECOUT_DIAGRAM_LEVEL", "default": "standard", "consumer": "SPO の仕上げ（xddp-04-specout・xddp-investigate・xddp-05-arch） / xddp-11-specs"},
    {"key": "SPECOUT_SEQUENCE_LEVELS", "default": "module, class", "consumer": "SPO の仕上げ（xddp-04-specout・xddp-investigate・xddp-05-arch）"},
    {"key": "SPECOUT_BACKEND", "default": "auto", "consumer": "波紋調査（xddp-04-specout・xddp-investigate・xddp-05-arch）（seed-preview・init）・回帰の範囲（xddp-06-design Step A3・Regression Status）・一緒に直す候補（xddp-06-design Step A2.5・Regression Status）"},
    {"key": "SPECOUT_BACKEND_OVERRIDES", "default": "{}", "consumer": "同上（repo単位上書き）・回帰の範囲（xddp-06-design Step A3・Regression Status）・一緒に直す候補（xddp-06-design Step A2.5・Regression Status）"},
    {"key": "SPECOUT_CLASSIFY_CHUNK_SIZE", "default": "40", "consumer": "波紋調査（xddp-04-specout・xddp-investigate・xddp-05-arch）の波ループ"},
    {"key": "SPECOUT_CLASSIFY_PARALLEL", "default": "4", "consumer": "波紋調査（xddp-04-specout・xddp-investigate・xddp-05-arch）の波ループ"},
    {"key": "SPECOUT_HIT_FILTER", "default": "conservative", "consumer": "波紋調査（xddp-04-specout・xddp-investigate・xddp-05-arch）・回帰の範囲（xddp-06-design Step A3・Regression Status）・一緒に直す候補（xddp-06-design Step A2.5・Regression Status）"},
    {"key": "SPECOUT_CROSS_PROPAGATE", "default": "true", "consumer": "xddp-04-specout（Step A-cross-propagate。クロスリポジトリ共有シンボルの消費リポジトリへの1ラウンド追加探索）"},
    {"key": "SPECOUT_SEED_GATE", "default": "true", "consumer": "xddp-04-specout（Step A-Seed。波紋調査前のシード確認）"},
    {"key": "SPECOUT_WAVE_HIT_BUDGET", "default": "10000", "consumer": "波紋調査（xddp-04-specout・xddp-investigate・xddp-05-arch）（1波のヒット予算。同じ行は1回だけ数える。0 は無制限）"},
    {"key": "SPECOUT_LLM_HIT_BUDGET", "default": "160", "consumer": "波紋調査（xddp-04-specout・xddp-investigate・xddp-05-arch）（1波で LLM 分類に回すヒットの上限。同じ行は1回だけ数え、判定はシンボルごとなので件数は超えうる。0 は無制限）"},
    {"key": "SPECOUT_SLICE", "default": "auto", "consumer": "波紋調査（xddp-04-specout・xddp-investigate・xddp-05-arch）・一緒に直す候補（xddp-06-design Step A2.5・Regression Status）・影響仮説の確認（xddp-04-specout Step A-Prelim・SPO の仕上げ〔xddp-04-specout・xddp-investigate・xddp-05-arch〕）（判定エンジン。auto＝tree-sitter があればスライス判定・無ければ規則判定／off＝常に規則判定）"},
    {"key": "SPECOUT_SLICE_IGNORE_CALLS", "default": "(空)", "consumer": "波紋調査（xddp-04-specout・xddp-investigate・xddp-05-arch）（スライス判定で影響なしとみなす呼び出しの正規表現）"},
    {"key": "SPECOUT_SLICE_H_AS", "default": "auto", "consumer": "波紋調査（xddp-04-specout・xddp-investigate・xddp-05-arch）・回帰の範囲（xddp-06-design Step A3・Regression Status）・一緒に直す候補（xddp-06-design Step A2.5・Regression Status）・影響仮説の確認（xddp-04-specout Step A-Prelim・SPO の仕上げ〔xddp-04-specout・xddp-investigate・xddp-05-arch〕）（.h の解析言語 auto/c/cpp）"},
    {"key": "SPECOUT_SLICE_PYTHON_BIN", "default": "(空)", "consumer": "波紋調査（xddp-04-specout・xddp-investigate・xddp-05-arch）・一緒に直す候補（xddp-06-design Step A2.5）・影響仮説の確認（xddp-04-specout Step A-Prelim・SPO の仕上げ〔xddp-04-specout・xddp-investigate・xddp-05-arch〕）（specout_slice.py・specout_fieldtrace.py を実行する Python。tree-sitter を入れた Python）"},
    {"key": "SPECOUT_CALLSLOT_MAX_PER_FIELD", "default": "30", "consumer": "Step A-Seed の同じ呼び出し口の関数（xddp-04-specout）（1つのフィールドのおすすめがこの件数を超えたらおすすめにしない。0 で無制限）"},
    {"key": "SPECOUT_CALLSLOT_MAX_WAVE_DEPTH", "default": "2", "consumer": "同じ呼び出し口の関数の調査 callslot の波数（xddp-04-specout・xddp-investigate）（初回の調査の波数とは別。既定 2＝第0〜1波）"},
    {"key": "DESIGN_MAX_SP_PER_FILE", "default": "10", "consumer": "xddp-06-design（CHDバッチ分割）/Propagate CRS Changes（足した SP の置き先）"},
    {"key": "DESIGN_MAX_SYMBOLS_PER_FILE", "default": "30", "consumer": "xddp-06-design（人レビュー警告）"},
    {"key": "DESIGN_COCHANGE_MIN_FIELDS", "default": "3", "consumer": "xddp-06-design Step A2.5（一緒に直す候補の閾値）・Regression Status・影響仮説の確認（xddp-04-specout Step A-Prelim・SPO の仕上げ〔xddp-04-specout・xddp-investigate・xddp-05-arch〕）"},
    {"key": "DESIGN_COCHANGE_MAX_DEPTH", "default": "4", "consumer": "xddp-06-design Step A2.5（関係する型をたどる深さ）・Regression Status・影響仮説の確認（xddp-04-specout Step A-Prelim・SPO の仕上げ〔xddp-04-specout・xddp-investigate・xddp-05-arch〕）"},
    {"key": "TEST_FRAMEWORK", "default": "auto", "consumer": "xddp-09-test"},
    {"key": "TEST_FRAMEWORK_REPOS", "default": "{}", "consumer": "xddp-09-test（repo単位上書き）"},
    {"key": "MD2EXCEL_PYTHON_BIN", "default": "(空)", "consumer": "xddp-md2excel / xddp-excel2md / Regenerate CRS Excel"},
    {"key": "VCS_TYPE", "default": "auto", "consumer": "xddp-07-code/xddp-08-verify/xddp-10-test-run/xddp-close の VCS 操作、共通プロシージャ Propagate CRS Changes（CRS から消えた SP のコードの戻し）"},
    {"key": "VCS_BRANCH_PREFIX", "default": "feature/", "consumer": "同上"},
    {"key": "VCS_AUTO_BRANCH", "default": "true", "consumer": "同上"},
    {"key": "VCS_COMMIT_ON_STEP", "default": "7,10", "consumer": "xddp-07-code/xddp-08-verify/xddp-10-test-run/xddp-close の VCS 操作"},
    {"key": "VCS_BASE_BRANCH", "default": "auto", "consumer": "同上"},
    {"key": "VERIFY_LINT_COMMAND", "default": "(空)", "consumer": "Run Verification Tools（工程8）"},
    {"key": "VERIFY_LINT_COMMAND_OVERRIDES", "default": "{}", "consumer": "同上（repo単位上書き）"},
    {"key": "VERIFY_BUILD_COMMAND", "default": "(空)", "consumer": "同上"},
    {"key": "VERIFY_BUILD_COMMAND_OVERRIDES", "default": "{}", "consumer": "同上（repo単位上書き）"},
    {"key": "VERIFY_TYPECHECK_COMMAND", "default": "(空)", "consumer": "同上"},
    {"key": "VERIFY_TYPECHECK_COMMAND_OVERRIDES", "default": "{}", "consumer": "同上（repo単位上書き）"},
    {"key": "VERIFY_TOOL_TIMEOUT_SEC", "default": "600", "consumer": "同上（コマンド毎の個別タイムアウト）"},
]


def _err(msg: str, code: int = 1) -> None:
    print(msg, file=sys.stderr)
    sys.exit(code)


def find_config(start_dir: Path) -> Path | None:
    cur = start_dir.resolve()
    for cand in [cur, *cur.parents]:
        candidate = cand / CONFIG_FILENAME
        if candidate.exists():
            return candidate
    return None


def parse_raw(text: str) -> dict:
    """フェンス付きコードブロック内の KEY: value / ネストマッピングを素朴に抽出する。

    コメント行（`#` 始まり）はネストの有無によらず読み飛ばす（テンプレートの記入例除外）。
    """
    raw: dict = {}
    in_fence = False
    current_nested = None
    for line in text.splitlines():
        if line.strip().startswith("```"):
            in_fence = not in_fence
            current_nested = None
            continue
        if not in_fence:
            continue
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if line[0].isspace():
            if current_nested is not None:
                m = SUB_KV_RE.match(line)
                if m:
                    raw.setdefault(current_nested, {})
                    raw[current_nested][m.group(1).strip()] = m.group(2).strip()
            continue
        m_header = TOP_HEADER_RE.match(line)
        if m_header:
            current_nested = m_header.group(1)
            raw.setdefault(current_nested, {})
            continue
        current_nested = None
        m_kv = TOP_KV_RE.match(line)
        if m_kv:
            raw[m_kv.group(1)] = m_kv.group(2).strip()
    return raw


def build_bundle(raw: dict, workspace_root: Path):
    warnings: list[str] = []
    out: dict = {"WORKSPACE_ROOT": str(workspace_root)}

    repos_raw = raw.get("REPOS")
    repos_map = dict(repos_raw) if isinstance(repos_raw, dict) else {}
    out["REPOS_MAP"] = repos_map
    out["REPOS_KEYS"] = list(repos_map.keys())
    out["IS_MULTI"] = len(out["REPOS_KEYS"]) >= 2

    for key, default in SIMPLE_DEFAULTS.items():
        val = raw.get(key)
        if val is None or val == "":
            resolved = default
        elif key in INT_KEYS:
            try:
                resolved = int(val)
            except ValueError:
                warnings.append(
                    f"{key} の値 `{val}` は整数として解釈できません。既定値 {default} を使用します。"
                )
                resolved = default
        elif key in BOOL_KEYS:
            low = str(val).strip().lower()
            if low in ("true", "false"):
                resolved = (low == "true")
            else:
                warnings.append(
                    f"{key} の値 `{val}` は true/false ではありません。既定値 {default} を使用します。"
                )
                resolved = default
        else:
            resolved = val
        out[ALIASES.get(key, key)] = resolved

    if out["VCS_TYPE"] not in VALID_VCS_TYPES:
        warnings.append(
            f"VCS_TYPE の値 `{out['VCS_TYPE']}` は認識できません"
            f"（有効値: {'/'.join(VALID_VCS_TYPES)}）。none として扱います。"
        )
        out["VCS_TYPE"] = "none"

    if out["DEVELOPMENT_MODE"] not in VALID_DEVELOPMENT_MODES:
        warnings.append(
            f"DEVELOPMENT_MODE の値 `{out['DEVELOPMENT_MODE']}` は認識できません"
            f"（有効値: {'/'.join(VALID_DEVELOPMENT_MODES)}）。{DEFAULT_DEVELOPMENT_MODE} として扱います。"
        )
        out["DEVELOPMENT_MODE"] = DEFAULT_DEVELOPMENT_MODE

    out["DOCS"] = str(workspace_root / out["DOCS_DIR"])

    tfr_raw = raw.get("TEST_FRAMEWORK_REPOS")
    out["TEST_FRAMEWORK_REPOS"] = dict(tfr_raw) if isinstance(tfr_raw, dict) else {}

    for base in OVERRIDE_BASES:
        prefix = base + "."
        overrides = {
            k[len(prefix):]: v for k, v in raw.items()
            if isinstance(k, str) and isinstance(v, str) and k.startswith(prefix)
        }
        out[base + "_OVERRIDES"] = overrides

    return out, warnings


def cmd_load(args) -> None:
    if args.list_keys:
        print(json.dumps(KEY_DOCS, ensure_ascii=False, indent=2))
        return
    config_path = find_config(Path(args.start_dir))
    if config_path is None:
        _err(
            f"xddp.config.md が見つかりません（{Path(args.start_dir).resolve()} から上方探索）。",
            code=3,
        )
        return
    try:
        text = config_path.read_text(encoding="utf-8")
    except OSError as e:
        _err(f"xddp.config.md の読み込みに失敗しました: {e}")
        return
    raw = parse_raw(text)
    bundle, warnings = build_bundle(raw, config_path.parent.resolve())
    for w in warnings:
        print(f"⚠️ {w}", file=sys.stderr)
    print(json.dumps(bundle, ensure_ascii=False))


def resolve_dev_mode(workspace_root: Path, cr_path: Path | None) -> dict:
    """CR の開発モードを解決する。例外を出さない（理由は WARNINGS に入れる）。

    progress.md の `**開発モード：**` 行 → xddp.config.md の DEVELOPMENT_MODE → 既定 change。
    """
    warnings: list[str] = []
    # config の値（無い・読めない・不正なら既定）
    cfg_val, cfg_source = DEFAULT_DEVELOPMENT_MODE, "default"
    cfg = Path(workspace_root) / CONFIG_FILENAME
    if cfg.is_file():
        try:
            raw = parse_raw(cfg.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError) as e:
            raw = {}
            warnings.append(f"xddp.config.md を読めません（{e}）。開発モードは {DEFAULT_DEVELOPMENT_MODE} とします。")
        val = raw.get("DEVELOPMENT_MODE")
        if isinstance(val, str) and val.strip():
            val = val.strip()
            if val in VALID_DEVELOPMENT_MODES:
                cfg_val, cfg_source = val, "config"
            else:
                warnings.append(
                    f"xddp.config.md の DEVELOPMENT_MODE の値 `{val}` は認識できません"
                    f"（有効値: {'/'.join(VALID_DEVELOPMENT_MODES)}）。{DEFAULT_DEVELOPMENT_MODE} とします。"
                )

    if cr_path is not None:
        progress = Path(cr_path) / "progress.md"
        if progress.is_file():
            try:
                lines = progress.read_text(encoding="utf-8").splitlines()
            except (OSError, UnicodeDecodeError) as e:
                lines = []
                warnings.append(f"{progress} を読めません（{e}）。開発モードは xddp.config.md の値か既定を使います。")
            for line in lines:
                if line.startswith(DEV_MODE_PREFIX):
                    val = line[len(DEV_MODE_PREFIX):].strip()
                    if val in VALID_DEVELOPMENT_MODES:
                        return {"DEVELOPMENT_MODE": val, "SOURCE": "progress", "WARNINGS": warnings}
                    warnings.append(
                        f"progress.md の開発モード行の値 `{val}` は認識できません"
                        f"（有効値: {'/'.join(VALID_DEVELOPMENT_MODES)}）。{cfg_val} を使います。"
                    )
                    break
    return {"DEVELOPMENT_MODE": cfg_val, "SOURCE": cfg_source, "WARNINGS": warnings}


def cmd_cr_mode(args) -> None:
    print(json.dumps(resolve_dev_mode(Path(args.workspace_root), Path(args.cr_path)), ensure_ascii=False))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_load = sub.add_parser("load")
    p_load.add_argument("--start-dir", default=".",
                        help="xddp.config.md を上方探索する起点ディレクトリ（既定: カレントディレクトリ）")
    p_load.add_argument("--format", default="json", choices=["json"])
    p_load.add_argument("--list-keys", action="store_true",
                        help="設定を読み込まず、出力キー名・既定値・消費者の一覧を表示する")
    p_load.set_defaults(func=cmd_load)

    p_mode = sub.add_parser("cr-mode", help="CR の開発モードを解決する（progress.md の行 → config → 既定 change）")
    p_mode.add_argument("--workspace-root", required=True,
                        help="xddp.config.md を置くディレクトリ")
    p_mode.add_argument("--cr-path", required=True,
                        help="CR フォルダ（無くてもよい。progress.md が無いときは config の値か既定）")
    p_mode.set_defaults(func=cmd_cr_mode)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    try:
        args.func(args)
    except SystemExit:
        raise
    except Exception as e:  # noqa: BLE001 — CLI境界でのエラーはstderrへ集約する
        _err(f"予期しないエラーが発生しました: {e}")


if __name__ == "__main__":
    main()
