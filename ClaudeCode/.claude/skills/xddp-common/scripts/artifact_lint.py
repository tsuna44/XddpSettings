"""
artifact_lint.py — 成果物の機械検査（フロントマター必須キー・Mermaid基本構文・Markdownテーブル列数・CRS構造・ID の書き方）CLI

xddp-reviewer（AIレビュアー）へ渡す前段の機械検査。検出のみを行い、レビューを停止させない。
例外は SPO の cross SPO 未作成の検査（--cross-gate。既定 stop）で、未作成なら終了コード 3 で停止を求める
（`xddp-common/SKILL.md`「## Invoke Reviewer」から呼び出され、結果 JSON は `LINT_RESULTS` として
レビュアーに渡される）。

検査内容:
- フロントマター必須キー: `--doc-type SPEC` かつファイル先頭が YAML フロントマター（`---` 区切り）の
  場合のみ実施する（他の DOCUMENT_TYPE・フロントマターを持たない SPEC 以外の文書は自動スキップ）。
  必須キーはベースキー（`version`・`last-updated-cr`・`last-verified-cr`・`source`・`has_insights`）
  ＋ `latest-specs/` 配下の相対パスパターンごとの追加キーで決まる。cross のインタフェース仕様
  （`cross/interfaces/*/spec.md`）は `breaking:` の値が `true`／`false` 以外なら `invalid_values` に出す
  （語彙は `docs_layout.BREAKING_VALUES`）。`has_insights:` が `true` で「気づき・提案メモ」節が無い・`false` で
  節がある場合を `insights_mismatch` に、値がファイル名から決まる期待値（`docs_layout.expected_has_insights`）と
  違う場合を `insights_expected_mismatch` に出す。
- Mermaid ブロック基本構文: 図種別キーワードの有無・空ブロック検出・括弧/引用符の対応・
  `-->` 系エッジ記法の明白な破損（全 DOCUMENT_TYPE 共通）。
- Markdown テーブル: ヘッダ行と本体行の列数一致（全 DOCUMENT_TYPE 共通）。
- CRS 構造チェック: `--doc-type CRS` のときのみ実施する USDM 構造の決定的検査（L1〜L16）。読み取りは `crs_model.read_usdm`。
  理由の必須性・ID一意性・仕様グループ配下のSP存在・グループ名 `＜＞` 表記・「等」等の曖昧表現・
  SP本文の重複・否定表現候補・分割軸の列挙値・要求3階層の兆候（SR-a-b-c）・H7見出しの不在（L12）・
  CR プレフィクスを欠く要求 ID の検出（L13 fail-loud）・「2.」の節の取り消し線の残り（L14 warning）・
  親の無い UR・SR・SP（L15。UR の ID の無い `####` 見出しを含む）・「5. 未決事項」が空なのに「1.」〜「4.」に残る
  未決の記述（L16 warning）を検出する。ID 形式は形式 B（CR 名前空間先頭。
  例 `CR-2026-970-UR-001`・`CR-2026-970-SR-001-001`・`CR-2026-970-SP-001-001.010`）。
  見出し体系は USDM Canonical（カテゴリ=H3 ＜＞・UR=H4・要求グループ=H5 ＜＞・SR=H6・仕様グループ=太字行・SP=リスト項目）。
  出典: AFFORDD USDM小冊子（基礎編4.5.3-4.5.5・4.2.4・3.1-3.2）・AFFORDD usdm-schema v1.1.0。
- ANA §0 degraded mode 注記チェック（A1）: `--doc-type ANA` のときのみ実施する。「参照した既存ドキュメント」
  セクション（`## 0.`〜次の `## ` 見出し直前）のテーブル出典ファイル列に `latest-specs/` 由来の参照が
  1件以上含まれる場合、同セクションに `degraded mode` を含む注記があるかを検査する（`xddp-analyst-agent.md`
  Analysis Method 手順10 が要求する注記の欠落を検知する）。この判定は呼び出し元からモードを受け取らず
  §0 の内容自体から再構成するため、`xddp-02-analysis` 経由・`xddp-review` 経由のいずれの呼び出しでも
  同一に働く（PLAN-20260807-ana-degraded-note-lint-check 参照）。

- SPO 機械検査: `--doc-type SPO` のときのみ実施する。F1〜F4＝funcmap（`SPO-{CR}-funcmap.md`）が CRS の全 SP
  を持つ・「直接呼び出し元数」が全行記入され `work/SPO-{CR}-funcmap-counts.md` と一致する・`確認要` が残らない・
  「影響種別」が §5.1 と一致する。counts に行が無い識別子の「直接呼び出し元数」`—`（未測定）は F2 を免除する。
  §5.1 に行が無く counts にも行が無い識別子の両列 `—`、および counts の値が 0 の識別子の `0` と `—` は F4 を免除する
  （counts のファイルがある場合のみ）。counts の値が 1 以上で修飾名でない識別子（型・クラス・定数）の `—` は、同じファイルの
  `（関数の外）` 行が §5.1 にあれば F4 を免除する。F2・F4 は funcmap の名前列を、完全一致 → 種別の注記を除いた名前 →
  `Class.method`・`Class::method` の末尾の順に照合する。S1〜S5＝§4.1・§4.2（`graph LR`・プレースホルダー残存なし）・§5.5 の
  「テスト可能性」・§5.6・§5.7 の存在と記入（該当なしの明記）。S6＝§5.8（影響仮説）の存在と記入
  （プレースホルダーの行が残っていない。表のデータ行・spo-section の要約の行〔SPO_SUMMARY_PREFIX〕・「影響仮説は作っていない」の
  いずれかがある。warning）。S7＝同じディレクトリの `SPO-{CR}-hypotheses.md`・`work/prelim-index.md` に、下の I1〜I3 を
  当てる（`>` の行は見ない。error。SPO 本文は `ids` が見る。CRS が無いときの warning は `ids` だけが出す）。
  cross/（直接の親フォルダの名前が `cross`）では F1〜F4・S1〜S7 を、採用した波紋調査が無い repo
  （SPO と同じディレクトリの `ripple/runs.json` に `"adopted": true` の調査が無い。ファイルが無い・読めない場合を含む。
  §5.1 は下調べの台帳から作るため識別子を持たない）では F4 を
  対象外（`checks_skipped`）とし、
  funcmap 不在・CRS から SP を列挙できない場合は警告 1 件にとどめる（他の検査は行う）。
- ID の書き方（`ids`）: `--doc-type` が CRS・SPO（cross を含む）・DSN・CHD・TSP・SPEC のときのみ実施する。
  I1＝CR プレフィクスの無い UR・SR・SP の ID（`SP-001-001.010`、CR の部分だけを省いた `-SR-001-001`）。I2＝番号の略記
  （`…010・.020`）。I3＝当該 CR のプレフィクスが付いているが、CRS に無い ID。いずれも error。CRS のファイルが無い・ID が
  0 件なら I3 は warning 1 件、CR のフォルダ（`03_change-requirements/` を持つ、いちばん近い親）が無ければ I3 は `checks_skipped`。
  見ないもの: Mermaid 以外のコードブロック、L13 が見る構造上の位置（I1）、「変更履歴」の節と CRS の変更履歴に出る ID（I3。消した ID は
  `crs_dropped_refs.py` が受け持つ）、要求書（`01_requirements/` 直下の `.md`）に出る ID（I1・I3）、他の CR の ID（I3）。
- cross DSN の「### 3.1. SP との対応」（`cross_scope`）: `--doc-type DSN` で、親フォルダが `cross` のときのみ実施する。
  X1＝CRS の SP の行が表に無い（節・表・列・SP の行が1つも無いときは1件にまとめる）。X2＝「扱い」が `扱う`・`及ぶと確認できず` の
  どちらでもない、または同じ SP の行の扱いが食い違う。X3＝「インタフェース・理由」が空、またはセル全体が `{…}` のまま。
  いずれも warning。CRS の SP を列挙できなければ X1 は `checks_skipped`。表の読み取りは `md_tables.cross_scope_rows`。

完全な YAML パーサ・Mermaid パーサの再実装はしない（標準ライブラリのみという制約、および
「構文が明白に壊れた図/フロントマターが人レビューまで流れる」大半のケースを止めることが目的のため）。

Usage:
  python3 artifact_lint.py --file TARGET_FILE --doc-type DOCUMENT_TYPE
  python3 artifact_lint.py --files f1,f2,... --doc-type DOCUMENT_TYPE
  python3 artifact_lint.py --file SPO_FILE --doc-type SPO [--cross-gate {stop,warn,off}] [--resume-round N]

--cross-gate（`--file` と `--doc-type SPO` の組だけ。既定 stop）: cross SPO が未作成のまま SPO のレビューを始めないための検査。
  結果は `cross_gate`（status・mode・cr・cross_row・expected）。off は検査しない（cross を作る前の SPO の仕上げ用）。
  - `missing`: 複数リポジトリの CR で cross SPO が無く、progress.md の cross 行が `⏭️`（作らないと判断）でもない。
    stop は終了コード 3、warn は 0。
  - `stale`: cross SPO はあるが、cross 行が `✅` でない（前回の実行の残りの疑い）。どのモードでも止めない。
  - `ok`・`not_applicable`（単一リポジトリ、cross SPO 自身、`04_specout/{repo}/SPO-{CR}.md` の形でないファイル）。

--resume-round（`--file` と `--doc-type SPO` の組だけ。工程4a の repo ごとのレビューループだけが渡す）: N 回目のレビューの直前に、
  再開の記録（`.step-resume-4a.json`）の漏れを `xddp_resume.py` の関数で補う。本スクリプトが成果物以外に書き込むのはこのときだけ。
  結果は `resume_record`（`recorded`・`skipped`）。失敗しても ⚠️ を stderr に出すだけで、検査の結果と終了コードは変えない。

Output: 成功時は stdout に JSON 1オブジェクト（{"ok": true, ...}）。
        失敗時（ファイル不在等）は exit code 1 + stderr にメッセージ。
        cross_gate が missing で stop のときは、stdout に {"ok": false, ...} の JSON、stderr にメッセージを出して exit code 3。
"""

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import crs_model  # noqa: E402
import docs_layout  # noqa: E402
import impact_hypotheses  # noqa: E402
import md_tables  # noqa: E402

EXIT_CROSS_MISSING = 3
STEP4A_TABLE_HEADING = "## 工程4a スペックアウト進捗（リポジトリ別）"   # xddp-04-specout/SKILL.md Step 0.6 が書く

BASE_FRONTMATTER_KEYS = ["version", "last-updated-cr", "last-verified-cr", "source", "has_insights"]

MERMAID_KEYWORDS = (
    "sequenceDiagram", "stateDiagram-v2", "stateDiagram", "classDiagram",
    "erDiagram", "graph", "flowchart",
)
FLOWCHART_KEYWORDS = ("graph", "flowchart")

MERMAID_FENCE_RE = re.compile(r"^```mermaid\s*$")
FENCE_END_RE = re.compile(r"^```\s*$")
KEY_LINE_RE = re.compile(r"^([A-Za-z0-9_-]+):(.*)$")

# ── CRS 構造チェック用パターン（CRS の構造を読む正規表現は crs_model.py にある）──
CRS_PENDING_HEADING_RE = re.compile(r"^## 5\..*未決")
CRS_BODY_HEADING_RE = re.compile(r"^## [1-4]\.")
CRS_STATUS_LINE_RE = re.compile(r"\*\*ステータス[：:]\*\*")
CRS_UNDECIDED_RE = re.compile(r"未決|未定")
CRS_H7_MARKER_RE = re.compile(r"^####### ")            # H7 検出用（H1〜H6 だけを使うので不在であるべき。L12）
CRS_GROUP_NAME_RE = re.compile(r"^＜.+＞$")
CRS_NOISE_TERMS = ("等", "その他", "T.B.D.", "TBD", "etc")
# ── cross DSN の「### 3.1. SP との対応」──
CROSS_SCOPE_SP_RE = re.compile(r"[A-Za-z0-9_.-]*SP-\d+-\d+\.\d+")   # CR のフォルダの外の成果物で使う
PLACEHOLDER_CELL_RE = re.compile(r"^\{[^{}]*\}$")
CRS_SPLIT_AXES = {"時系列分割", "構成分割", "状態分割", "共通分割"}


def _err(msg: str) -> None:
    print(msg, file=sys.stderr)
    sys.exit(1)


def _required_keys_for_path(rel_path: str) -> list:
    parts = Path(rel_path).parts
    extra = []
    if len(parts) >= 3 and parts[0] == "cross" and parts[1] == "interfaces":
        filename = parts[-1]
        if filename == "spec.md":
            extra = ["interface", "breaking", "provider", "affected-repos"]
        elif filename == "schema.md":
            extra = ["interface", "provider"]
    elif len(parts) >= 2 and parts[0] == "cross" and parts[1] == "sequences":
        extra = []
    elif len(parts) >= 2 and parts[0] == "system" and parts[1] == "use-cases":
        if parts[-1] == "description.md":
            extra = ["related-modules"]
        else:
            extra = []
    elif len(parts) >= 2 and parts[1] == "overview":
        extra = ["repo"]
    elif len(parts) >= 2:
        extra = ["module", "repo"]
        if len(parts) == 3 and parts[-1] == docs_layout.MODULE_SPEC_FILE:
            extra.append(docs_layout.MODULE_DIR_KEY)   # モジュールの spec.md だけ（値は空でもよい）
    return BASE_FRONTMATTER_KEYS + extra


def _is_interface_spec(rel_path: str) -> bool:
    parts = Path(rel_path).parts
    return len(parts) >= 4 and parts[0] == "cross" and parts[1] == "interfaces" \
        and parts[-1] == docs_layout.INTERFACE_SPEC_FILE


def _relative_to_latest_specs(path: Path) -> str:
    parts = path.parts
    if "latest-specs" in parts:
        idx = parts.index("latest-specs")
        return str(Path(*parts[idx + 1:]))
    return str(path)


def _lint_frontmatter(lines: list, doc_type: str, rel_path: str) -> dict:
    result = {"applicable": False}
    if doc_type != "SPEC":
        return result
    if not lines or lines[0].strip() != "---":
        return result
    result["applicable"] = True
    end_idx = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end_idx = i
            break
    if end_idx is None:
        result["valid_yaml"] = False
        result["missing_keys"] = []
        result["issues"] = ["フロントマターの閉じ `---` が見つかりません"]
        return result

    block = lines[1:end_idx]
    found_keys = []
    valid = True
    issues = []
    for line in block:
        if not line.strip():
            continue
        if line.startswith((" ", "\t", "-")):
            continue  # リスト項目・継続行
        m = KEY_LINE_RE.match(line)
        if not m:
            valid = False
            issues.append(f"YAML として解釈できない行: {line!r}")
            continue
        found_keys.append(m.group(1))

    required = _required_keys_for_path(rel_path)
    missing = [k for k in required if k not in found_keys]

    if _is_interface_spec(rel_path):
        value = docs_layout.breaking_value(docs_layout.parse_frontmatter("\n".join(lines)))
        if value is not None and value not in docs_layout.BREAKING_VALUES:
            result["invalid_values"] = [{"key": docs_layout.BREAKING_KEY, "value": value,
                                         "allowed": list(docs_layout.BREAKING_VALUES)}]
            issues.append(f"`{docs_layout.BREAKING_KEY}:` の値が "
                          f"{'／'.join(docs_layout.BREAKING_VALUES)} 以外です: {value!r}")

    text = "\n".join(lines)
    insights = docs_layout.has_insights(docs_layout.parse_frontmatter(text))
    if insights is not None:
        has_section = bool(docs_layout.find_insight_sections(text))
        if insights != has_section:
            result["insights_mismatch"] = {"has_insights": insights, "has_section": has_section}
            issues.append(f"`has_insights: {str(insights).lower()}` ですが「気づき・提案メモ」節が"
                          f"{'ありません' if insights else 'あります'}")
        expected = docs_layout.expected_has_insights(rel_path)
        if insights != expected:
            result["insights_expected_mismatch"] = {"has_insights": insights, "expected": expected}
            issues.append(f"`has_insights:` の値がファイル名から決まる期待値（{str(expected).lower()}）と違います")

    result["valid_yaml"] = valid
    result["required_keys"] = required
    result["missing_keys"] = missing
    if issues:
        result["issues"] = issues
    return result


def _lint_mermaid(lines: list) -> list:
    blocks = []
    i = 0
    block_index = 0
    while i < len(lines):
        if MERMAID_FENCE_RE.match(lines[i]):
            start = i + 1
            j = start
            body = []
            while j < len(lines) and not FENCE_END_RE.match(lines[j]):
                body.append(lines[j])
                j += 1
            issues = _check_mermaid_block(body)
            blocks.append({"block_index": block_index, "start_line": i + 1, "issues": issues})
            block_index += 1
            i = j + 1
            continue
        i += 1
    return blocks


def _check_mermaid_block(body: list) -> list:
    issues = []
    non_empty = [l for l in body if l.strip()]
    if not non_empty:
        issues.append("Mermaid ブロックが空です")
        return issues

    first_line = non_empty[0].strip()
    diagram_type = None
    for kw in MERMAID_KEYWORDS:
        if first_line.startswith(kw):
            diagram_type = kw
            break
    if diagram_type is None:
        issues.append(f"図種別キーワードが先頭行に見つかりません: {first_line!r}")

    text = "\n".join(body)
    for open_c, close_c, name in (("(", ")", "丸括弧"), ("[", "]", "角括弧"), ("{", "}", "波括弧")):
        if text.count(open_c) != text.count(close_c):
            issues.append(f"{name}の対応が取れていません（{open_c}: {text.count(open_c)} / {close_c}: {text.count(close_c)}）")

    if text.count('"') % 2 != 0:
        issues.append("二重引用符の対応が取れていません")

    if diagram_type in FLOWCHART_KEYWORDS:
        for line in non_empty[1:]:
            # `-.->`/`-..->`/`-. text .->`（点線エッジ）は正当な記法（いずれも `.->` を含む）
            if "->" in line and "-->" not in line and ".->" not in line:
                issues.append(f"エッジ記法が破損している可能性があります（`-->` ではなく `->`）: {line.strip()!r}")

    return issues


def _iter_table_body_rows(lines: list):
    """Markdownテーブルの本体行を (行インデックス, ヘッダ列数, セル値リスト) として順に yield する。"""
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.strip().startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|?[\s:|-]+\|?\s*$", lines[i + 1]) and "-" in lines[i + 1]:
            header_cols = len(_split_row(line))
            j = i + 2
            while j < len(lines) and lines[j].strip().startswith("|"):
                yield j, header_cols, _split_row(lines[j])
                j += 1
            i = j
            continue
        i += 1


def _lint_tables(lines: list) -> list:
    issues = []
    for j, header_cols, cells in _iter_table_body_rows(lines):
        row_cols = len(cells)
        if row_cols != header_cols:
            issues.append({
                "line": j + 1,
                "issue": f"テーブルの列数がヘッダ（{header_cols}列）と一致しません（{row_cols}列）",
            })
    return issues


def _split_row(line: str) -> list:
    r"""Markdown テーブル行をセルへ分割する。

    GFM ではセル内の `|` を `\|` でエスケープでき、コードスパン内でも同様に扱われる。
    これを区切りとして数えると、正しく書かれたテーブルを列数不一致と誤判定する
    （PLAN-20260808 不具合1・二次被害B。本スクリプトは Invoke Reviewer 経由で
    LINT_RESULTS としてレビュアーへ渡されるため、誤検出は全 DOCUMENT_TYPE の
    レビューへ偽指摘として波及する）。
    """
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    return re.split(r"(?<!\\)\|", stripped)


def _crs_normalize(text: str) -> str:
    """空白類を除去して比較用に正規化する。"""
    return re.sub(r"\s+", "", text or "")


def _crs_is_negation(text: str) -> bool:
    """述語が「〜しない」で終わるか（末尾の句点・鉤括弧・空白を除いて判定）。"""
    return _crs_normalize(text).rstrip("。」）)").endswith("しない")


def _crs_counted_concern_lines(lines: list, doc) -> set:
    """未決として件数に数える項目の「懸念・検討事項」の行（続きの行を含む）の添字。"""
    out = set()
    for item in [*doc.urs, *doc.srs, *doc.sps]:
        if crs_model.classify_status(item.status) not in crs_model.COUNTED_CLASSES:
            continue
        indent = None      # 「懸念・検討事項」の項目の字下げ。その項目の外では None
        for i in range(item.start, item.end):
            m = crs_model.CRS_FIELD_RE.match(lines[i].rstrip("\n"))
            if m:
                width = len(lines[i]) - len(lines[i].lstrip())
                if m.group(1).strip() == "懸念・検討事項":
                    indent = width
                elif indent is not None and width <= indent:
                    indent = None
            if indent is not None:
                out.add(i)
    return out


def _crs_undecided_lines(lines: list, doc) -> list:
    """「5. 未決事項」が空の CRS の「1.」〜「4.」に残る未決の記述: [(行番号, 行)]。

    見るのは「5. 未決事項」の見出しがあって項目が無いときだけ。引用・コードブロック・ステータスの行と、
    未決として件数に数える項目の「懸念・検討事項」は除く（`crs_open_items.py` が既に数えている）。
    """
    if not any(CRS_PENDING_HEADING_RE.match(ln) for ln in lines):
        return []
    if any(crs_model.is_real_pending_row(r) for r in crs_model.read_tables(lines)["pending"]):
        return []
    counted = _crs_counted_concern_lines(lines, doc)
    out, in_target, in_fence = [], False, False
    for i, raw in enumerate(lines):
        s = raw.strip()
        if s.startswith("```") or s.startswith("~~~"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if raw.startswith("## "):
            in_target = bool(CRS_BODY_HEADING_RE.match(raw))
        if (in_target and i not in counted and not s.startswith(">") and not CRS_STATUS_LINE_RE.search(s)
                and CRS_UNDECIDED_RE.search(s)):
            out.append((i + 1, s))
    return out


def _lint_crs(lines: list, doc_type: str) -> dict:
    """CRS 構造チェック（L1〜L16）。`--doc-type CRS` 以外では applicable=False。"""
    result = {"applicable": False}
    if doc_type != "CRS":
        return result
    result["applicable"] = True
    issues = []

    def add(check, level, message, ident=""):
        issues.append({"check": check, "level": level, "id": ident, "message": message})

    doc = crs_model.read_usdm(lines)

    # L1: SP本文（Before/After）に「等」「その他」「T.B.D.」「TBD」「etc」を含む
    for sp in doc.sps:
        body = f"{sp.before} {sp.after} {sp.spec}"
        low = body.lower()
        for term in CRS_NOISE_TERMS:
            if (term.lower() in low) if term == "etc" else (term in body):
                add("L1", "warning", f"SP本文に曖昧表現「{term}」を含みます（基礎編4.5.5）", sp.sp_id)
                break

    # L2: UR の理由が空でない（UR の ID の無い H4 は L13・L15 で見る）
    for ur in doc.urs:
        if ur.ur_id and not ur.reason:
            add("L2", "error", "UR の理由が空です（理由は必須）", ur.ur_id)

    # L3: SR の理由が空でない（強制2層＝要求グループ内SR単一のときは除外）
    for sr in doc.srs:
        if sr.reason:
            continue
        forced_two_layer = sr.group_idx is not None and doc.req_groups[sr.group_idx]["sr_count"] == 1
        if not forced_two_layer:
            add("L3", "warning", "SR の理由が空です（強制2層以外では記載を推奨）", sr.sr_id)

    # L4: 各仕様グループ配下に SP が1件以上
    for g in doc.spec_groups:
        if g["sp_count"] == 0:
            add("L4", "error", f"仕様グループ「{g['heading']}」配下に SP がありません", g["heading"])

    # L5: SR の ID が3セグメント以上（SR-a-b-c＝要求3階層の兆候）
    #     形式 B では ID に CR プレフィクスが付くため、ID から `SR-` 以降のローカル番号部のみを
    #     取り出し、その数値セグメント数で判定する（CR プレフィクスを 3 階層と誤検知しない）。
    for sr in doc.srs:
        m = re.search(r"SR-(\d+(?:-\d+)*)", sr.sr_id)
        segs = m.group(1).split("-") if m else []
        if len(segs) >= 3:
            add("L5", "error", "SR の ID が3階層構造（SR-a-b-c）です（要求3階層は禁止）", sr.sr_id)

    # L6: SP本文（Before+After+仕様）の重複（正規化後の完全一致）
    seen_bodies = {}
    for sp in doc.sps:
        after_n = _crs_normalize(sp.after)
        spec_n = _crs_normalize(sp.spec)
        # 変更モードでは After、new モードでは仕様が本体。
        # After と仕様の両方が空・「なし」・未編集プレースホルダ {…} の場合のみ判定から除外
        after_empty = not after_n or after_n == "なし" or after_n.startswith("{")
        spec_empty = not spec_n or spec_n == "なし" or spec_n.startswith("{")
        if after_empty and spec_empty:
            continue
        key = _crs_normalize(sp.before) + "\x00" + after_n + "\x00" + spec_n
        if key in seen_bodies:
            add("L6", "warning", f"SP本文が {seen_bodies[key]} と重複しています（ペースト作文の疑い）", sp.sp_id)
        else:
            seen_bodies[key] = sp.sp_id

    # L7: ID（UR/SR/SP）が文書全体で一意
    seen_ids = set()
    dup_ids = set()
    for i in doc.all_ids:
        if i in seen_ids:
            dup_ids.add(i)
        seen_ids.add(i)
    for i in sorted(dup_ids):
        add("L7", "error", "ID が文書内で重複しています", i)

    # L8: カテゴリ（### ＜…＞）が1件以上
    if not doc.categories:
        add("L8", "error", "カテゴリ（### ＜…＞）が1件もありません", "")

    # L9: グループ名が ^＜.+＞$ にマッチ
    for label, groups in (("要求", doc.req_groups), ("仕様", doc.spec_groups)):
        for g in groups:
            if not CRS_GROUP_NAME_RE.match(g["heading"]):
                add("L9", "warning", f"{label}グループ名が ＜＞ 表記ではありません: {g['heading']!r}", g["heading"])

    # L10: SP本文の述語が「〜しない」で終わる（否定表現の候補）
    for sp in doc.sps:
        for field_val in (sp.before, sp.after, sp.spec):
            if _crs_is_negation(field_val):
                add("L10", "warning", "SP本文が否定表現「〜しない」で終わります（else側の仕様併記を確認）", sp.sp_id)
                break

    # L11: 分割軸の値が列挙値のいずれか（未編集プレースホルダ {…} は対象外）
    for g in doc.req_groups:
        axis = g["axis"]
        if axis is None or axis.startswith("{") or not axis:
            continue
        if axis not in CRS_SPLIT_AXES:
            add("L11", "warning", f"分割軸の値が列挙外です: {axis!r}", g["heading"])

    # L12: H7見出し（#######）の不在（見出しレベルと要素種別の1対1・CommonMarkはH6まで）
    #      新体系では仕様グループは太字行・SPはリスト項目で表すため H7 は使用しない（docs/refs/usdm-canonical-schema-rules.md 9.9-1）
    for raw in lines:
        if CRS_H7_MARKER_RE.match(raw.rstrip("\n")):
            add("L12", "error",
                "H7見出し（#######）は使用しません（H1〜H6のみ。仕様グループは太字行・SPはリスト項目で表す）",
                "")
            break

    # L13: CR プレフィクスを欠く要求 ID（種別プレフィクスが先頭の旧形式）を検出（fail-loud）
    #      形式 B だけを正規 ID とするため `#### UR-001`・`- **SP-001-001.001**：` 等は正規 ID として
    #      解析されず黙って消える。これを error として顕在化させ、生成側の CR プレフィクス付与漏れが
    #      lint 段階で発覚するようにする。
    for ident in doc.cr_missing:
        add("L13", "error",
            "要求 ID に CR プレフィクスがありません（形式 B: {CR}-UR/SR/SP-…。例 CR-2026-970-UR-001）",
            ident)

    # L14: 「2. 要求と仕様（USDM）」に取り消し線（~~）が残っている（やめた要素は削除する）
    #      フェンス（``` / ~~~）の中と、行内のコードスパン（`…`）の中は見ない
    in_fence = False
    for raw in _extract_h2_section(lines, re.compile(r"^## 2\. ")):
        s = raw.strip()
        if s.startswith("```") or s.startswith("~~~"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if "~~" in re.sub(r"`[^`]*`", "", s):
            add("L14", "warning", "取り消し線があります（やめた要素は取り消し線で残さず削除する）", s[:60])

    # L15: 親の無い UR・SR・SP、UR の ID の無い H4（crs_model.parse_crs_md が止まる条件）
    #      カテゴリが1件も無いときのカテゴリの無い UR は L8、CR プレフィクスの無い UR は L13 が出るので出さない
    for o in doc.orphans:
        if o["reason"] == "no_category" and not doc.categories:
            continue
        if o["reason"] == "no_id" and crs_model.CRS_UR_NO_CR_RE.match(o["heading"]):
            continue
        add("L15", "error", crs_model.orphan_message(doc, o), o["id"] or o["heading"])

    # L16: 「5. 未決事項」に項目が無いのに、「1.」〜「4.」の本文に未決の記述が残っている
    for no, text in _crs_undecided_lines(lines, doc):
        add("L16", "warning",
            f"「5. 未決事項」は空ですが、本文に未決の記述が残っています（{no}行目: {text[:60]}）。"
            "人の決定が記録されていれば決まった内容に書き換え、無ければ「5. 未決事項」に行を足してください（推測で埋めない）",
            f"{no}行目")

    result["issues"] = issues
    return result


ANA_SECTION0_RE = re.compile(r"^## 0\. ")
ANA_DEGRADED_MARKER = "degraded mode"
# 先頭スラッシュ付きまたは相対パスのいずれも検出（`not-latest-specs/` 等は誤検出しない）
ANA_LATEST_SPECS_RE = re.compile(r"(^|/)latest-specs/")


def _extract_h2_section(lines: list, start_re) -> list:
    """指定した見出し（H2）の直後から次のH2見出し直前までの行を抽出する。見出しが無ければ空リスト。"""
    start = None
    for i, line in enumerate(lines):
        if start_re.match(line):
            start = i + 1
            break
    if start is None:
        return []
    end = len(lines)
    for i in range(start, len(lines)):
        if lines[i].startswith("## "):
            end = i
            break
    return lines[start:end]


def _extract_table_first_column(lines: list) -> list:
    """Markdownテーブルの1列目（ヘッダ・区切り行を除く本体行）の値一覧を返す。"""
    return [cells[0].strip() for _, _, cells in _iter_table_body_rows(lines) if cells and cells[0].strip()]


def _find_first_table_header_index(lines: list) -> int:
    """最初のMarkdownテーブルのヘッダ行インデックスを返す（テーブルが無ければ len(lines)）。"""
    for i in range(len(lines) - 1):
        if lines[i].strip().startswith("|") and re.match(r"^\s*\|?[\s:|-]+\|?\s*$", lines[i + 1]) and "-" in lines[i + 1]:
            return i
    return len(lines)


def _lint_ana(lines: list, doc_type: str) -> dict:
    """ANA §0 の degraded mode 注記チェック（A1）。`--doc-type ANA` 以外では applicable=False。

    呼び出し元から DOMAIN_REF_MODE を受け取らず、§0 テーブルの出典ファイル列自体から
    degraded 由来（`latest-specs/` 参照）の有無を判定する。xddp-analyst-agent.md の
    DOMAIN_REF_MODE 判定規則（1件以上が latest-specs/ 由来なら degraded）と数学的に同値の
    判定を ANA の内容から直接再構成することで、呼び出し元ごとの配線を不要にする。
    """
    result = {"applicable": False}
    if doc_type != "ANA":
        return result
    result["applicable"] = True
    issues = []

    section = _extract_h2_section(lines, ANA_SECTION0_RE)
    if not section:
        issues.append({
            "check": "A1", "level": "error", "id": "",
            "message": "ANA §0「参照した既存ドキュメント」見出し（`## 0.`）が見つかりません",
        })
    else:
        has_degraded_source = any(
            ANA_LATEST_SPECS_RE.search(cell) for cell in _extract_table_first_column(section)
        )
        if has_degraded_source:
            note_end = _find_first_table_header_index(section)
            normalized = _crs_normalize("\n".join(section[:note_end])).lower()
            if _crs_normalize(ANA_DEGRADED_MARKER).lower() not in normalized:
                issues.append({
                    "check": "A1", "level": "error", "id": "",
                    "message": "ANA §0 の出典ファイルに `latest-specs/` 由来の参照が含まれていますが、"
                               "「degraded mode」を含む注記が見つかりません"
                               "（xddp-analyst-agent.md Analysis Method 手順10 参照）",
                })

    result["issues"] = issues
    return result


# ── SPO 機械検査（F1〜F4: funcmap、S1〜S6: サマリーの必須セクション、S7: 影響仮説・下調べ索引の ID）──
SPO_PLACEHOLDER_RE = re.compile(r"\{[^{}]+\}")
SPO_DFD_PLACEHOLDER = "{SIDE_EFFECTS_DFD_PLACEHOLDER}"
SPO_COUNT_RE = re.compile(r"^(\d+)(\(確認済\))?$")
SPO_NEW_COUNT_RE = re.compile(r"^0\((新|済)\)$")
# 「未測定」（第0波の直接呼び出し元を機械算出していない）。LLM が似た記号を混ぜても同じ扱いにする。
SPO_UNMEASURED_MARKS = {"—", "―", "–", "-", "ー"}
SPO_SP_ID_RE = re.compile(r"\S+-SP-\d\S*")
# funcmap の名前列で、メソッド等の修飾名とみなす区切り
SPO_QUALIFIER_RE = re.compile(r"::|\.")
# §5.1 で、関数に属さない参照をファイル単位でまとめた行の識別子
SPO_FILE_SCOPE_IDENT = "（関数の外）"


def _spo_section(lines: list, num: str) -> list:
    """`#`〜`####` の見出し `{num} …`（例 `4.1`）の直後から、同レベル以上の次の見出しの直前までの行を返す。
    見出しが無ければ None。"""
    head_re = re.compile(r"^(#{2,4})\s*" + re.escape(num) + r"(?![\d.])")
    for i, line in enumerate(lines):
        m = head_re.match(line)
        if not m:
            continue
        level = len(m.group(1))
        end = len(lines)
        for j in range(i + 1, len(lines)):
            hm = re.match(r"^(#{1,6})\s", lines[j])
            if hm and len(hm.group(1)) <= level:
                end = j
                break
        return lines[i + 1:end]
    return None


def _spo_table(lines: list):
    """行リストの最初の Markdown テーブルを (ヘッダセル, [本体行セル…]) で返す。無ければ (None, [])。"""
    for i in range(len(lines) - 1):
        if lines[i].strip().startswith("|") and re.match(r"^\s*\|?[\s:|-]+\|?\s*$", lines[i + 1]) and "-" in lines[i + 1]:
            header = [c.strip() for c in _split_row(lines[i])]
            rows = []
            j = i + 2
            while j < len(lines) and lines[j].strip().startswith("|"):
                rows.append([c.strip() for c in _split_row(lines[j])])
                j += 1
            return header, rows
    return None, []


def _spo_prose(section: list) -> str:
    """セクションから引用（`>`）・コメント・テーブル・コードブロックを除いた本文を返す。"""
    out = []
    in_fence = False
    for line in section:
        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        st = line.strip()
        if in_fence or not st or st.startswith(">") or st.startswith("|") or st.startswith("<!--") or st == "---":
            continue
        out.append(st)
    return "\n".join(out)


def _spo_row_filled(row: list) -> bool:
    """テーブル本体行が実質的に記入済みか（空欄のみ・テンプレートのプレースホルダー行は未記入）。"""
    cells = [c for c in row if c]
    return bool(cells) and not any(SPO_PLACEHOLDER_RE.search(c) for c in cells)


def _spo_find_funcmap_table(lines: list):
    """funcmap から「機能ID」列を持つテーブルを (列名→index, 本体行) で返す。無ければ (None, [])。"""
    for i in range(len(lines) - 1):
        if lines[i].strip().startswith("|") and re.match(r"^\s*\|?[\s:|-]+\|?\s*$", lines[i + 1]) and "-" in lines[i + 1]:
            header = [c.strip() for c in _split_row(lines[i])]
            if any(h.startswith("機能ID") for h in header):
                rows = []
                j = i + 2
                while j < len(lines) and lines[j].strip().startswith("|"):
                    rows.append([c.strip() for c in _split_row(lines[j])])
                    j += 1
                return header, rows
    return None, []


def _spo_col(header: list, prefix: str):
    for idx, h in enumerate(header):
        if h.startswith(prefix):
            return idx
    return None


def funcmap_sp_ids(lines: list):
    """funcmap の「機能ID」列の SP-ID を (表が有ったか, 出現順・重複なしの一覧) で返す。

    「機能ID」列を持つ最初の表を読む。見本の行（`{` を含むセル）は除き、バッククォートは外して読む。
    SPO 検査 F1 と `xddp-05-arch/scripts/arch_sp_funcmap.py` が使う。
    """
    header, rows = _spo_find_funcmap_table(lines)
    if header is None:
        return False, []
    col = _spo_col(header, "機能ID")
    ids = []
    for r in rows:
        if col is None or col >= len(r) or "{" in r[col]:
            continue
        for i in SPO_SP_ID_RE.findall(r[col].replace("`", " ")):
            if i not in ids:
                ids.append(i)
    return True, ids


def _spo_strip_code(cell: str) -> str:
    c = cell.strip()
    if len(c) >= 2 and c.startswith("`") and c.endswith("`"):
        c = c[1:-1].strip()
    return c


def _spo_plain_name(raw: str) -> str:
    """funcmap 名前列から、囲みのバッククォートと末尾の種別の注記（`（データ型）` 等）を除いた名前。"""
    return re.sub(r"\s*[（(][^）)]*[）)]\s*$", "", _spo_strip_code(raw)).strip()


def _spo_symbol_keys(raw: str) -> list:
    """funcmap 名前列 → counts・§5.1 と照合する候補（優先順・重複なし・1〜3 個）。

    完全一致を先に、次に種別の注記を除いた名前、最後に `Class.method`・`Class::method` の末尾（素の名前）。
    要素の位置で意味を取らないこと（注記を除いた名前が要るときは `_spo_plain_name` を使う）。
    """
    base = _spo_strip_code(raw)
    plain = _spo_plain_name(raw)
    keys = [base, plain]
    parts = [p for p in SPO_QUALIFIER_RE.split(plain) if p]
    if len(parts) > 1:
        keys.append(parts[-1])
    return list(dict.fromkeys(k for k in keys if k))


def _spo_lookup(keys: list, mapping: dict):
    """候補を優先順に引き、最初に当たったキーを返す（無ければ None）。"""
    return next((k for k in keys if k in mapping), None)


def _spo_parse_counts(text: str) -> dict:
    """funcmap-counts ファイルの先頭テーブル（初期シンボル／直接呼び出し元数）を {シンボル: 数} にする。"""
    header, rows = _spo_table(text.split("\n"))
    result = {}
    if not header or len(header) < 2 or "直接呼び出し元数" not in header[1]:
        return result
    for r in rows:
        if len(r) >= 2 and r[1].strip().isdigit():
            result[_spo_strip_code(r[0])] = int(r[1].strip())
    return result


def _spo_unmeasured(text: str) -> bool:
    """セルが `—`（未測定。ダッシュ類1文字）か。"""
    return text.strip() in SPO_UNMEASURED_MARKS


def _spo_impact_kind(text: str) -> str:
    """影響種別の比較用正規化（括弧書きの補足を除く）。"""
    return re.split(r"[（(]", text.strip(), maxsplit=1)[0].strip()


def _spo_find_crs(path: Path):
    """`{CR_PATH}/04_specout/{repo}/SPO-{CR}.md` から CRS のパスを求める。求められなければ None。
    相対パスでも親をたどれるように、絶対パスにしてから求める。"""
    path = path.resolve()
    m = re.match(r"^SPO-(.+)\.md$", path.name)
    if not m or len(path.parents) < 3:
        return None
    return path.parents[2] / "03_change-requirements" / f"CRS-{m.group(1)}.md"


def _spo_has_adopted_run(spo_dir: Path) -> bool:
    """`{spo_dir}/ripple/runs.json` に `"adopted": true` の調査が1件以上あれば True。
    ファイルが無い・読めない・JSON として不正・`runs` が配列でない場合は False（採用した調査なし）とする。"""
    try:
        data = json.loads((spo_dir / "ripple" / "runs.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    runs = data.get("runs") if isinstance(data, dict) else None
    if not isinstance(runs, list):
        return False
    return any(isinstance(r, dict) and r.get("adopted") is True for r in runs)


def _spo_summary_issues(lines: list, add) -> None:
    """S1〜S5（リポジトリごとの SPO サマリーの §4.1・§4.2・§5.5・§5.6・§5.7 の存在と記入）を `add` で返す。"""
    s41 = _spo_section(lines, "4.1")
    if s41 is None:
        add("S1", "error", "§4.1（外部副作用一覧）がありません")
    else:
        _, rows = _spo_table(s41)
        if not any(_spo_row_filled(r) for r in rows) and "副作用なし" not in _spo_prose(s41):
            add("S1", "error", "§4.1 が空欄です（副作用なしの場合は「副作用なし」と明記してください）")

    s42 = _spo_section(lines, "4.2")
    if s42 is None:
        add("S2", "error", "§4.2（データフロー図）がありません")
    else:
        if not re.search(r"^```mermaid\s*\n\s*graph\s+LR\b", "\n".join(s42), re.M):
            add("S2", "error", "§4.2 に Mermaid の `graph LR` がありません")
    if SPO_DFD_PLACEHOLDER in "\n".join(lines):
        add("S2", "error", f"`{SPO_DFD_PLACEHOLDER}` が残っています")

    s55 = _spo_section(lines, "5.5")
    if s55 is None:
        add("S3", "warning", "§5.5（テスト可能性）がありません")
    else:
        h, rows = _spo_table(s55)
        col = _spo_col(h, "テスト可能性") if h else None
        if col is None:
            add("S3", "warning", "§5.5 に「テスト可能性」列がありません")
        else:
            for r in rows:
                if not any(r):
                    continue
                v = r[col].strip() if col < len(r) else ""
                if not v or SPO_PLACEHOLDER_RE.search(v):
                    add("S3", "warning", "§5.5 の「テスト可能性」が未記入の行があります", r[0].strip() if r else "")

    for check, num, label, marker in (("S4", "5.6", "非機能特性・実装制約の観察", "観察なし"),
                                      ("S5", "5.7", "既知制約との照合", "対象外")):
        sec = _spo_section(lines, num)
        if sec is None:
            add(check, "warning", f"§{num}（{label}）がありません")
            continue
        _, rows = _spo_table(sec)
        if not any(_spo_row_filled(r) for r in rows) and marker not in _spo_prose(sec):
            add(check, "warning", f"§{num} が空欄です（該当なしの場合は「{marker}」と明記してください）")


def _lint_spo(lines: list, doc_type: str, path: Path) -> dict:
    """SPO 機械検査（F1〜F4・S1〜S7）。`--doc-type SPO` 以外では applicable=False。

    F1〜F4 は同ディレクトリの funcmap（`SPO-{CR}-funcmap.md`）・`work/SPO-{CR}-funcmap-counts.md`・
    `{CR_PATH}/03_change-requirements/CRS-{CR}.md` を決定的に求めて突き合わせる。
    F2・F4 は funcmap の名前列を、完全一致 → 種別の注記を除いた名前 → `Class.method` の末尾の順に照合する。
    S7 は同ディレクトリの `SPO-{CR}-hypotheses.md`・`work/prelim-index.md` に `ids` と同じ I1〜I3 を当てる
    （`>` の行は見ない。ファイルが無ければ見ない。SPO 本文は `ids` が見る）。
    cross/（直接の親フォルダの名前が `cross`）では F1〜F4・S1〜S7 をすべて `checks_skipped` に返す。
    採用した波紋調査が無い repo（同ディレクトリの `ripple/runs.json` に採用した調査が無い。ファイルが無い場合を含む）
    では F4 だけを `checks_skipped` に返す。
    """
    result = {"applicable": False}
    if doc_type != "SPO":
        return result
    result["applicable"] = True
    issues = []
    skipped = []

    def add(check, level, message, ident=""):
        issues.append({"check": check, "level": level, "id": ident, "message": message})

    is_cross = path.resolve().parent.name == "cross"

    # ── F1〜F4 ──
    if is_cross:
        for c in ("F1", "F2", "F3", "F4"):
            skipped.append({"check": c, "applicable": False, "reason": "cross/ は funcmap を生成しない"})
    else:
        m = re.match(r"^SPO-(.+)\.md$", path.name)
        funcmap_path = path.parent / f"SPO-{m.group(1)}-funcmap.md" if m else None
        if funcmap_path is None or not funcmap_path.exists():
            add("F0", "warning", "funcmap 未生成のため F1〜F4 を検査不可（/xddp-04-specout {CR} を再実行してください）")
        else:
            fm_lines = funcmap_path.read_text(encoding="utf-8").split("\n")
            header, rows = _spo_find_funcmap_table(fm_lines)
            if header is None:
                add("F0", "warning", "funcmap に「機能ID」列を持つテーブルが見つからないため F1〜F4 を検査不可")
            else:
                c_id = _spo_col(header, "機能ID")
                c_name = _spo_col(header, "クラス")
                c_path = _spo_col(header, "ファイルパス")
                c_cnt = _spo_col(header, "直接呼び出し元数")
                c_kind = _spo_col(header, "影響種別")
                rows = [r for r in rows if any(r)]

                def cell(r, idx):
                    return r[idx].strip() if idx is not None and idx < len(r) else ""

                # F1
                crs_path = _spo_find_crs(path)
                sp_ids = []
                if crs_path is not None and crs_path.exists():
                    sp_ids = crs_model.crs_sp_ids(crs_path.read_text(encoding="utf-8").split("\n"))
                if not sp_ids:
                    add("F1", "warning", "CRS が無い、または SP を列挙できないため F1（funcmap の SP 網羅）を検査不可")
                else:
                    in_funcmap = set(funcmap_sp_ids(fm_lines)[1])
                    for sid in sp_ids:
                        if sid not in in_funcmap:
                            add("F1", "error", "funcmap に CRS の SP 項目の行がありません", sid)

                # F2
                counts = {}
                counts_path = path.parent / "work" / f"SPO-{m.group(1)}-funcmap-counts.md"
                if counts_path.exists():
                    counts = _spo_parse_counts(counts_path.read_text(encoding="utf-8"))
                for r in rows:
                    ident = cell(r, c_id)
                    keys = _spo_symbol_keys(cell(r, c_name))
                    val = cell(r, c_cnt)
                    if not val:
                        add("F2", "error", "「直接呼び出し元数」が空欄です", ident)
                        continue
                    cm = SPO_COUNT_RE.match(val)
                    if cm and cm.group(2):
                        continue  # {n}(確認済): 数値の外形のみ確認する
                    if not counts_path.exists():
                        continue  # counts なし: 記入済みであることのみ検査する
                    ckey = _spo_lookup(keys, counts)
                    if ckey is not None:
                        if not cm or int(cm.group(1)) != counts[ckey]:
                            add("F2", "error", f"「直接呼び出し元数」{val} が機械算出値 {counts[ckey]} と一致しません（{ckey}）", ident)
                    elif _spo_unmeasured(val):
                        continue  # counts に行が無い識別子の未測定。影響種別は F4 が検査する
                    elif not SPO_NEW_COUNT_RE.match(val):
                        add("F2", "error", f"counts に行が無い識別子の「直接呼び出し元数」は `0(新)`・`0(済)` または `—`（未測定）のみ許容されます（実値: {val}）", ident)

                # F3
                for r in rows:
                    if any("確認要" in c for c in r):
                        add("F3", "error", "funcmap に「確認要」が残っています（人が `{n}(確認済)` へ置き換えるまで未確定）", cell(r, c_id))

                # F4
                sec51 = _spo_section(lines, "5.1")
                h51, rows51 = _spo_table(sec51 or [])
                if not _spo_has_adopted_run(path.parent):
                    skipped.append({"check": "F4", "applicable": False,
                                    "reason": "採用した波紋調査なし: §5.1 は下調べの台帳から作るため識別子を照合しない"})
                elif h51 is None:
                    add("F4", "warning", "SPO §5.1 のテーブルが見つからないため F4 を検査不可")
                else:
                    i_path = _spo_col(h51, "ファイルパス")
                    i_name = _spo_col(h51, "識別子")
                    i_kind = _spo_col(h51, "影響種別")
                    by_key = {}
                    by_name = {}
                    for r in rows51:
                        k = _spo_impact_kind(cell(r, i_kind))
                        n = _spo_strip_code(cell(r, i_name))
                        by_key.setdefault((_spo_strip_code(cell(r, i_path)), n), set()).add(k)
                        by_name.setdefault(n, set()).add(k)
                    for r in rows:
                        name = _spo_strip_code(cell(r, c_name))
                        kind = _spo_impact_kind(cell(r, c_kind))
                        if name in ("", "（未実装）"):
                            continue
                        keys = _spo_symbol_keys(cell(r, c_name))
                        fpath = _spo_strip_code(cell(r, c_path))
                        kinds = (next((by_key[(fpath, k)] for k in keys if (fpath, k) in by_key), None)
                                 or next((by_name[k] for k in keys if k in by_name), None))
                        ckey = _spo_lookup(keys, counts)
                        if not kinds:
                            # 未測定（counts のファイルがあり、counts に行が無く、両列 `—`）は §5.1 に行が無くてよい
                            if (counts_path.exists() and ckey is None and _spo_unmeasured(cell(r, c_cnt))
                                    and _spo_unmeasured(cell(r, c_kind))):
                                continue
                            # 直接呼び出し元が 0 件（counts の値 0、funcmap の両列 `0` と `—`）も §5.1 に行が無くてよい
                            if (counts_path.exists() and ckey is not None and counts[ckey] == 0
                                    and cell(r, c_cnt).strip() == "0" and _spo_unmeasured(cell(r, c_kind))):
                                continue
                            # 型・クラス・定数（第0波で発見済み〔counts の値 1 以上〕、修飾名でない、funcmap の影響種別 `—`、
                            # 同じファイルの `（関数の外）` 行が §5.1 にある）は、§5.1 に識別子の行が無くてよい
                            if (counts_path.exists() and ckey is not None and counts[ckey] > 0
                                    and not SPO_QUALIFIER_RE.search(_spo_plain_name(cell(r, c_name)))
                                    and _spo_unmeasured(cell(r, c_kind))
                                    and (fpath, SPO_FILE_SCOPE_IDENT) in by_key):
                                continue
                            add("F4", "error", f"§5.1 に同一識別子「{name}」の行がありません", cell(r, c_id))
                        elif kind not in kinds:
                            add("F4", "error", f"影響種別「{kind}」が §5.1 の「{'／'.join(sorted(kinds))}」と一致しません（{name}）", cell(r, c_id))

    # ── S1〜S6 ──
    def section_text(num):
        return _spo_section(lines, num)

    if is_cross:
        for c in ("S1", "S2", "S3", "S4", "S5"):
            skipped.append({"check": c, "applicable": False, "reason": "cross/ のテンプレートにこの節は無い"})
    else:
        _spo_summary_issues(lines, add)

    num58 = impact_hypotheses.SPO_SECTION_NUMBER
    if is_cross:
        skipped.append({"check": "S6", "applicable": False, "reason": "cross/ は影響仮説を作らない"})
    else:
        sec = section_text(num58)
        if sec is None:
            add("S6", "warning", f"§{num58}（{impact_hypotheses.SPO_SECTION_TITLE}）がありません")
        else:
            body = [ln for ln in sec if ln.strip() and not ln.lstrip().startswith((">", "<!--"))]
            _, rows = _spo_table(sec)
            # プレースホルダーだけの行（表の行はセルがすべてプレースホルダー）。根拠の文中の `{` は対象にしない
            def placeholder_only(text):
                return bool(SPO_PLACEHOLDER_RE.search(text)) and not re.sub(r"[|\s]", "", SPO_PLACEHOLDER_RE.sub("", text))

            if any(placeholder_only(ln) for ln in body):
                add("S6", "warning", f"§{num58} にプレースホルダー（{{…}}）の行が残っています"
                                     "（impact_hypotheses.py spo-section → assemble-spo を実行してください）")
            else:
                has_rows = any(any(c.strip() for c in r) for r in rows)
                prose = [ln for ln in _spo_prose(sec).split("\n") if ln]
                has_script_text = any(ln.startswith((impact_hypotheses.NO_HYPOTHESES_TEXT,
                                                     impact_hypotheses.SPO_SUMMARY_PREFIX)) for ln in prose)
                if not has_rows and not prose:
                    add("S6", "warning", f"§{num58} が空欄です（影響仮説のファイルが無い場合は"
                                         f"「{impact_hypotheses.NO_HYPOTHESES_TEXT}」と書く。assemble-spo を実行してください）")
                elif not has_rows and not has_script_text:
                    add("S6", "warning", f"§{num58} に影響仮説の表の行・要約の行（「{impact_hypotheses.SPO_SUMMARY_PREFIX}…」）・"
                                         f"「{impact_hypotheses.NO_HYPOTHESES_TEXT}」のいずれもありません"
                                         "（impact_hypotheses.py spo-section → assemble-spo を実行してください）")

    # ── S7（影響仮説・下調べ索引の ID の書き方）──
    if is_cross:
        skipped.append({"check": "S7", "applicable": False, "reason": "cross/ は影響仮説・下調べ索引を作らない"})
    else:
        ctx = _id_context(path)
        m7 = re.match(r"^SPO-(.+)\.md$", path.name)
        extras = [path.parent / "work" / "prelim-index.md"]
        if m7:
            extras.insert(0, path.parent / f"SPO-{m7.group(1)}-hypotheses.md")
        for extra in extras:
            if extra.exists():
                for kind, ident, message in _id_form_issues(_read_lines(extra), ctx, skip_quotes=True):
                    add("S7", "error", f"{extra.name}: [{kind}] {message}", ident)

    result["issues"] = issues
    result["checks_skipped"] = skipped
    return result


# ── ID の書き方の検査（I1 短縮形・I2 略記・I3 当該 CR の ID の実在）──
ID_DOC_TYPES = {"CRS", "SPO", "DSN", "CHD", "TSP", "SPEC"}
# 番号の桁数・段数と CR の形は仮定しない。境界は ASCII に限る（\w は日本語の文字も含むため）。
_ID_BODY = r"(?:UR|SR|SP)-\d+(?:[-.]\d+)*"
ID_SHORT_RE = re.compile(rf"(?<![A-Za-z0-9_.-])({_ID_BODY})(?![0-9])")
# CR の部分だけを省いた形（`・-SR-001-001`）。CR の部分がどの文字で終わるかを仮定しないため、
# 「前がこの文字でない」ではなく、行頭か区切りの直後だけに当てる（`{CR番号}-UR-001` に当てない）。
ID_CR_OMITTED_RE = re.compile(rf"(?:^|(?<=[\s`*・、,，／/〜~（(「|：:]))(-{_ID_BODY})(?![0-9])")
ID_ABBREV_RE = re.compile(rf"{_ID_BODY}((?:[`*]*\s*[・、,，／/〜~]\s*[`*]*\.\d+)+)")
ID_CHECK_TEXT = {     # 検査名 → (何に当たったか, 直し方)
    "I1": ("CR プレフィクスの無い ID", "CRS の ID ならフル ID で書く。ANA の仮番号なら ANA の節と要求番号で書く。"
                                       "要求書の ID なら要求書に書かれたとおりに「要求書 {ID}」と書く。CR プレフィクスを付けて ID を作らない"),
    "I2": ("ID の略記", "2 つ目以降の ID も CR プレフィクス付きのフル ID で書く"),
    "I3": ("CRS に無い ID", "CRS の ID を写し間違えたか、CRS の ID でないもの（ANA の仮番号等）に CR プレフィクスを付けています"),
}
CODE_FENCE_RE = re.compile(r"^\s*(`{3,})")


def _read_lines(path: Path) -> list:
    return path.read_text(encoding="utf-8").split("\n")


def _id_scan_lines(lines: list):
    """検査する行を (行番号, 行, 変更履歴の節の中か) で返す。Mermaid 以外のコードブロックは返さない。"""
    fence = ""            # 開いているコードブロックの囲み（閉じていれば空）
    scan_block = False    # 開いているコードブロックの中を見るか（Mermaid だけ）
    in_history = False
    for n, line in enumerate(lines, 1):
        m = CODE_FENCE_RE.match(line)
        if fence:
            if m and len(m.group(1)) >= len(fence) and not line.strip().strip("`"):
                fence = ""
            elif scan_block:
                yield n, line, in_history
            continue
        if m:
            fence, scan_block = m.group(1), bool(MERMAID_FENCE_RE.match(line.strip()))
            continue
        if line.startswith("## "):
            in_history = "変更履歴" in line
        yield n, line, in_history


def _id_context(path: Path) -> dict:
    """path の成果物の ID を照らす材料を集める。

    `cr`: CR 番号（`03_change-requirements/` を持つ、いちばん近い親の名前。無ければ None）。
    `full_re`: 当該 CR のフル ID の正規表現。`crs_ids`: CRS の UR・SR・SP の ID（CRS を読めない・0 件なら空）。
    `crs_history`: CRS の変更履歴の節に出る当該 CR の ID。`req_ids`: 要求書に出る ID。
    """
    ctx = {"cr": None, "full_re": None, "crs_ids": set(), "crs_history": set(), "req_ids": set()}
    cr_dir = next((d for d in path.resolve().parents if (d / "03_change-requirements").is_dir()), None)
    if cr_dir is None:
        return ctx
    ctx["cr"] = cr_dir.name
    # 左の境界は、別の CR の名前の末尾が当該 CR の名前と同じときに、その CR の ID を拾わないため
    full_re = re.compile(rf"(?<![A-Za-z0-9_.-]){re.escape(cr_dir.name)}-{_ID_BODY}(?![0-9])")
    ctx["full_re"] = full_re
    try:
        crs_lines = _read_lines(cr_dir / "03_change-requirements" / f"CRS-{cr_dir.name}.md")
    except (OSError, UnicodeDecodeError):
        crs_lines = []
    ids = crs_model.crs_ids(crs_lines)
    ctx["crs_ids"] = {i for kind in ("ur", "sr", "sp") for i in ids[kind]}
    ctx["crs_history"] = {i for _, line, hist in _id_scan_lines(crs_lines) if hist for i in full_re.findall(line)}
    for req in sorted((cr_dir / "01_requirements").glob("*.md")):
        try:
            req_lines = _read_lines(req)
        except (OSError, UnicodeDecodeError):
            continue
        for line in req_lines:
            for rx in (ID_SHORT_RE, ID_CR_OMITTED_RE, full_re):
                ctx["req_ids"].update(rx.findall(line))
    return ctx


def _is_l13_position(line: str) -> bool:
    """CRS の L13 が見る、構造上の位置の CR プレフィクスの欠落か（I1 と二重に出さないため）。"""
    ur, sr = crs_model.CRS_H4_RE.match(line), crs_model.CRS_H6_RE.match(line)
    return bool((ur and crs_model.CRS_UR_NO_CR_RE.match(ur.group(1).strip()))
                or (sr and crs_model.CRS_SR_NO_CR_RE.match(sr.group(1).strip()))
                or crs_model.CRS_SP_ITEM_NO_CR_RE.match(line))


def _id_form_issues(lines: list, ctx: dict, skip_quotes: bool = False, is_crs: bool = False) -> list:
    """I1〜I3 に当たるものを (検査名, ID, メッセージ) で返す。同じ検査の同じ ID は 1 件にまとめ、メッセージに全ての行番号を書く。

    skip_quotes が真なら `>` で始まる行（テンプレートから写った注記）を見ない。
    """
    found = {}            # (検査名, ID) → 出現した行番号（出現順）

    def add(kind, ident, n):
        rows = found.setdefault((kind, ident), [])
        if n not in rows:
            rows.append(n)

    for n, line, in_history in _id_scan_lines(lines):
        if skip_quotes and line.lstrip().startswith(">"):
            continue
        if not (is_crs and _is_l13_position(line)):
            for ident in ID_SHORT_RE.findall(line) + ID_CR_OMITTED_RE.findall(line):
                if ident not in ctx["req_ids"]:
                    add("I1", ident, n)
        for m in ID_ABBREV_RE.finditer(line):
            add("I2", m.group(0), n)
        if ctx["crs_ids"] and not in_history:
            for ident in ctx["full_re"].findall(line):
                if ident not in ctx["crs_ids"] and ident not in ctx["crs_history"] and ident not in ctx["req_ids"]:
                    add("I3", ident, n)
    return [(kind, ident, "{}「{}」（{}）。{}".format(ID_CHECK_TEXT[kind][0], ident,
                                                   "・".join(f"L{n}" for n in rows), ID_CHECK_TEXT[kind][1]))
            for (kind, ident), rows in found.items()]


def complete_sp_ids(lines: list, path: Path, base_lines=()) -> tuple:
    """I1 に当たる SP の ID のうち、CR 番号を付けると CRS の SP になるものに、CR 番号を付ける（検査では使わない）。

    path は成果物の場所（CR のフォルダを探すため）。base_lines と同じ文の行は変えない。要求書と ANA にその形で出る ID、
    UR・SR は変えない（ANA の仮番号 `UR-001` は、CRS の別の UR と同じ番号になりうる）。
    返り値: (補った行の一覧, {CR 番号を除いた ID: 補った数})
    """
    ctx = _id_context(path)
    cr = ctx["cr"]
    if not ctx["crs_ids"]:
        return list(lines), {}
    keep = set(ctx["req_ids"])
    cr_dir = next(d for d in path.resolve().parents if (d / "03_change-requirements").is_dir())
    try:
        ana = (cr_dir / "02_analysis" / f"ANA-{cr}.md").read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        ana = ""
    for line in ana.split("\n"):
        keep.update(ID_SHORT_RE.findall(line) + ID_CR_OMITTED_RE.findall(line))
    counts = {}

    def fill(m):
        short = m.group(1).lstrip("-")
        full = f"{cr}-{short}"
        if not short.startswith("SP-") or m.group(1) in keep or full not in ctx["crs_ids"]:
            return m.group(0)
        counts[short] = counts.get(short, 0) + 1
        return full

    out, base = list(lines), set(base_lines)
    for n, line, _ in _id_scan_lines(lines):
        if line not in base:
            out[n - 1] = ID_CR_OMITTED_RE.sub(fill, ID_SHORT_RE.sub(fill, line))
    return out, counts


def _lint_ids(lines: list, doc_type: str, path: Path) -> dict:
    """UR・SR・SP の ID の書き方の検査（I1〜I3）。`ID_DOC_TYPES` 以外では applicable=False。"""
    if doc_type not in ID_DOC_TYPES:
        return {"applicable": False}
    ctx = _id_context(path)
    issues = [{"check": kind, "level": "error", "id": ident, "message": message}
              for kind, ident, message in _id_form_issues(lines, ctx, is_crs=doc_type == "CRS")]
    skipped = []
    if ctx["cr"] is None:
        skipped.append({"check": "I3", "applicable": False, "reason": "CR のフォルダの下に無い成果物"})
    elif not ctx["crs_ids"]:
        issues.append({"check": "I3", "level": "warning", "id": "",
                       "message": "CRS が無い、または ID を列挙できないため I3 を検査不可"})
    return {"applicable": True, "issues": issues, "checks_skipped": skipped}


def _lint_cross_scope(lines: list, doc_type: str, path: Path) -> dict:
    """cross DSN の「### 3.1. SP との対応」の検査（X1〜X3）。cross DSN 以外では applicable=False。"""
    path = path.resolve()
    if doc_type != "DSN" or path.parent.name != "cross":
        return {"applicable": False}
    issues, skipped = [], []

    def add(check, ident, message):
        issues.append({"check": check, "level": "warning", "id": ident, "message": message})

    ctx = _id_context(path)
    rows = md_tables.cross_scope_rows(lines, ctx["full_re"] or CROSS_SCOPE_SP_RE)
    sps = sorted(i for i in ctx["crs_ids"] if re.search(r"-SP-[\d.-]+$", i))
    if not sps:
        skipped.append({"check": "X1", "applicable": False, "reason": "CRS が無い、または SP を列挙できない"})
    elif not rows:
        add("X1", "", "「### 3.1. SP との対応」に SP の行が無い（節・表・列が無い場合を含む）。CRS の全 SP（"
                      f"{len(sps)} 件）を1行ずつ書く")
    else:
        for sp in sorted(set(sps) - {r["sp_id"] for r in rows}):
            add("X1", sp, f"CRS の SP「{sp}」が「### 3.1. SP との対応」に無い")
    scopes = {}
    for r in rows:
        sp, at = r["sp_id"], f"（L{r['line'] + 1}）"
        scopes.setdefault(sp, set()).add(r["scope"])
        if r["scope"] not in (md_tables.SCOPE_HANDLED, md_tables.SCOPE_UNCONFIRMED):
            add("X2", sp, f"「{sp}」の「扱い」が「{md_tables.SCOPE_HANDLED}」「{md_tables.SCOPE_UNCONFIRMED}」の"
                          f"どちらでもない: 「{r['scope']}」{at}")
        if not r["note"] or PLACEHOLDER_CELL_RE.match(r["note"]):
            add("X3", sp, f"「{sp}」の「インタフェース・理由」が書かれていない{at}")
    for sp, vals in scopes.items():
        if len(vals) > 1:
            add("X2", sp, f"「{sp}」の行が複数あり、「扱い」が食い違う")
    return {"applicable": True, "issues": issues, "checks_skipped": skipped}


def lint_file(path: Path, doc_type: str) -> dict:
    if not path.exists():
        _err(f"ファイルが見つかりません: {path}")
    lines = path.read_text(encoding="utf-8").split("\n")
    rel_path = _relative_to_latest_specs(path)
    return {
        "file": str(path),
        "frontmatter": _lint_frontmatter(lines, doc_type, rel_path),
        "mermaid": _lint_mermaid(lines),
        "tables": _lint_tables(lines),
        "crs": _lint_crs(lines, doc_type),
        "ana": _lint_ana(lines, doc_type),
        "spo": _lint_spo(lines, doc_type, path),
        "ids": _lint_ids(lines, doc_type, path),
        "cross_scope": _lint_cross_scope(lines, doc_type, path),
    }


def _step4a_cross_row(progress: Path) -> tuple:
    """progress.md の工程4a のリポジトリ別の表の (表があるか, cross 行の状態)。表が複数あれば最後の表。cross 行が無ければ None。"""
    if not progress.is_file():
        return False, None
    lines = progress.read_text(encoding="utf-8").split("\n")
    starts = [i for i, ln in enumerate(lines) if ln.strip() == STEP4A_TABLE_HEADING]
    if not starts:
        return False, None
    for ln in lines[starts[-1] + 1:]:
        if ln.startswith("## "):
            break
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if cells[0] == "cross":
            return True, cells[2] if len(cells) > 2 else ""
    return True, None


def _cross_gate(path: Path, mode: str) -> dict:
    """cross SPO が未作成のまま SPO のレビューを始めようとしていないかを、ファイルの有無と progress.md だけで判定する。"""
    path = path.resolve()
    repo_dir, specout = path.parent, path.parent.parent
    cr = specout.parent.name
    result = {"status": "not_applicable", "mode": mode, "cr": cr, "cross_row": None, "expected": None}
    if specout.name != "04_specout" or repo_dir.name == "cross" or path.name != f"SPO-{cr}.md":
        return result
    expected = specout / "cross" / f"SPO-{cr}-cross.md"
    has_table, row = _step4a_cross_row(specout.parent / "progress.md")
    result.update({"cross_row": row, "expected": str(expected)})
    if expected.is_file():
        result["status"] = "ok" if not has_table or (row or "").startswith("✅") else "stale"
    elif has_table:
        result["status"] = "ok" if (row or "").startswith("⏭") else "missing"
    elif len([p for p in specout.glob(f"*/SPO-{cr}.md") if p.parent.name != "cross"]) >= 2:
        result["status"] = "missing"
    return result


def _fill_resume(path: Path, review_round: int) -> dict:
    """工程4a の再開の記録の漏れを補う。リポジトリごとの SPO（`04_specout/{repo}/SPO-….md`）だけを扱う。"""
    path = path.resolve()
    specout = path.parent.parent
    if specout.name != "04_specout" or path.parent.name == "cross":
        return {"recorded": [], "skipped": [{"unit": "*", "reason": "リポジトリごとの SPO ではない"}]}
    import xddp_resume
    try:
        return xddp_resume.fill_specout_gaps(specout.parent, path.parent.name, review_round,
                                             _step4a_cross_row(specout.parent / "progress.md")[1])
    except (xddp_resume.ResumeError, xddp_resume.UsageError, OSError, ValueError) as e:
        print(f"⚠️ 再開の記録の漏れを補えませんでした（検査は続けます）: {e}", file=sys.stderr)
        return {"recorded": [], "skipped": [{"unit": "*", "reason": f"失敗: {e}"}]}


def cmd_run(args) -> None:
    if args.files:
        paths = [Path(p.strip()) for p in args.files.split(",") if p.strip()]
        results = [lint_file(p, args.doc_type) for p in paths]
        print(json.dumps({"ok": True, "results": results}, ensure_ascii=False))
    else:
        result = lint_file(Path(args.file), args.doc_type)
        mode = args.cross_gate or "stop"
        if args.doc_type == "SPO" and mode != "off":
            result["cross_gate"] = _cross_gate(Path(args.file), mode)
        blocked = mode == "stop" and result.get("cross_gate", {}).get("status") == "missing"
        if args.resume_round is not None and not blocked:
            result["resume_record"] = _fill_resume(Path(args.file), args.resume_round)
        print(json.dumps({"ok": not blocked, **result}, ensure_ascii=False))
        if blocked:
            print(f"cross SPO が未作成です（{result['cross_gate']['expected']}）。Step A-cross が完了していないため、"
                  "SPO のレビューを始めないでください。", file=sys.stderr)
            sys.exit(EXIT_CROSS_MISSING)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--file")
    group.add_argument("--files")
    parser.add_argument("--doc-type", required=True)
    parser.add_argument("--cross-gate", choices=["stop", "warn", "off"],
                        help="SPO の cross SPO 未作成の検査（--file と --doc-type SPO の組だけ。既定 stop）")
    parser.add_argument("--resume-round", type=int, default=None,
                        help="工程4a の再開の記録の漏れを補う（--file と --doc-type SPO の組だけ。値はレビューの回数）")
    parser.set_defaults(func=cmd_run)
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    if args.files and args.cross_gate in ("stop", "warn"):
        parser.error("--cross-gate は --file と併用してください")
    if args.resume_round is not None and (args.files or args.doc_type != "SPO"):
        parser.error("--resume-round は --file と --doc-type SPO と併用してください")
    try:
        args.func(args)
    except SystemExit:
        raise
    except Exception as e:  # noqa: BLE001 — CLI境界でのエラーはstderrへ集約する
        _err(f"予期しないエラーが発生しました: {e}")


if __name__ == "__main__":
    main()
