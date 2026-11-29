#!/usr/bin/env python3
"""impact_hypotheses.py — 影響仮説（工程4a）のファイルの形式の定義・読み取り・検査・変換

影響仮説のファイル `{CR_PATH}/04_specout/{repo}/SPO-{CR}-hypotheses.md` は、下調べ（xddp-specout-prelim-agent）が
ひな形 `xddp-04-specout/templates/04_specout-hypotheses-template.md` から書く。「変わる事実」「使う側の仮説」
「使う側の仮説を立てなかった事実」の3つの表を持つ。このモジュールは、その形式（見出し・列・語彙）を1か所に定義し、
読み取り・機械検査・一緒に直す候補への入力の変換・SPO §5.8 の本文・ユースケースの列挙を行う。
種類の語彙・キーの書式は `xddp-rules/change-facts.md`（`cochange_knowledge.py` の KINDS・key_error）。

Usage:
  python3 impact_hypotheses.py usecases --docs DOCS --latest-specs LATEST_SPECS_DIR --out USECASES_MD
  python3 impact_hypotheses.py check --hypotheses HYP_MD --ledger LEDGER_MD --know-dir KNOW
      [--cochange-candidates JSON [--fieldtrace-fallback-from VALUE --fieldtrace-fallback-to VALUE]
       | --fieldtrace-unavailable] --out CHECK_JSON [--digest-out DIGEST_MD]
      [--metrics METRICS_JSONL --repo REPO --cr CR --today YYYY-MM-DD]
  python3 impact_hypotheses.py elements --hypotheses HYP_MD --repo REPO --cr CR --out ELEMENTS_JSON
  python3 impact_hypotheses.py spo-section --hypotheses HYP_MD --ledger LEDGER_MD [--check-json CHECK_JSON]
      --out SECTION_MD

サブコマンド:
  usecases
      `{DOCS}` と latest-specs のユースケースのディレクトリ（docs_layout.docs_usecases_dir・latest_usecases_dir）の
      ディレクトリ名の和集合を、名前・関連モジュール・description.md のパス・出典の表にして --out に書く。
      同じ名前は `{DOCS}` 側（承認済み）を優先し、latest-specs にだけあるものは出典を `degraded` にする。
      どちらにも無ければ「ユースケースは無い」の1行。stdout は {ok, usecase_count, degraded_count}。
      終了コード: 0＝成功／2＝使い方の誤り。
  check
      影響仮説のファイルを検査し、stdout と --out に同じ JSON を書く:
        ok（不足が無い）・counts（facts・facts_by_kind・hypotheses・by_verdict・by_origin〔由来の語×判定〕）・
        shortages（不足の種類ごとの一覧。knowledge_missing・knowledge_mismatch・fieldtrace_missing・unverified・
        facts_uncovered・related_not_located〔根拠が「人の判断:」の行を除く〕・human_rejected）・shortage_counts・related_undocumented（報告だけ）・
        knowledge_checked・fieldtrace_checked・fieldtrace_fallback・fieldtrace_unavailable。
      --know-dir の下に一緒に直す箇所の知見のディレクトリ（docs_layout.COCHANGE_DIR）が無ければ、知見の漏れ・
      写し違いを調べない（knowledge_checked=false）。--cochange-candidates（specout_fieldtrace.py candidates の
      cochange-candidates.json）があれば、確認対象の候補のキーがどの仮説の使う側にも無いものを fieldtrace_missing にする。
      --fieldtrace-fallback-from・--fieldtrace-fallback-to: 候補を、設定の Python（SPECOUT_SLICE_PYTHON_BIN）ではなく
        設定しない場合と同じ Python で作ったとき、その設定値と使った Python。fieldtrace_fallback に
        {configured, used, engine（--cochange-candidates の JSON の engine）} を書く（指定しなければ null）。
        両方そろえ、--cochange-candidates と一緒に指定する（片方だけ・--cochange-candidates が無いときは exit 2）。
      --fieldtrace-unavailable: 判定エンジンを動かせず候補を作らなかったとき。fieldtrace_unavailable を true にする
        （指定しなければ false）。--cochange-candidates・--fieldtrace-fallback-* と一緒に指定すると exit 2。
      --digest-out: 提示の本文（件数の行・確認できず の行・由来が 知見／写しの追跡／人が追加 で 関係なし の行・
        関係ありで資料の無い使う側・残った不足。行の上限は DIGEST_MAX_ROWS）を書く。
      --metrics: `hypothesis_summary` の行を書く。同じ CR・repo の `hypothesis_summary` の行が既にあれば置き換え、
        無ければ1行追記する（--repo・--cr・--today が要る）。
      終了コード: 0＝不足なし／1＝書式の誤り（影響仮説のファイル・知見の表。stderr に `{ファイル}\\t{行番号}\\t{理由}`。
      --out は書かない）／2＝使い方の誤り／3＝不足あり（--out は書く）。
  elements
      種類 `データ` の事実のうち、対象の種別が 型のフィールド・型（変わり方 変更 のみ）・変数のフィールド のものを、
      specout_fieldtrace.py candidates の --elements-file の JSON（{cr, repo, elements:[{repo, batch_name, sp, file,
      symbol, kind, change, fact_id}]}）にして --out に書く。batch_name は `SPO-{CR}.md`、sp は根拠（CRS）の最初の SP。
      型のフィールド・型は kind=データ構造・symbol=ファイルを除いた名前（`{型}::{フィールド}`・`{型}`）、
      変数のフィールドは kind=変数・symbol=`{変数}.{フィールド}`。変わり方は 追加→追加・変更→シグネチャ・削除→削除。
      0件でも書く。stdout は {ok, element_count}。
      終了コード: 0＝成功／1＝書式の誤り／2＝使い方の誤り。
  spo-section
      SPO §5.8 の本文を --out に書く（specout_bfs.py assemble-spo --hypotheses-section-file が差し込む）。
      影響仮説のファイルが無ければ「影響仮説は作っていない（下調べの影響仮説のファイルが無い）」の1行。
      関係あり・確認できず の仮説を最大 SPO_MAX_ROWS 行（関係ありで資料の無いもの → 確認できず → 関係あり の順）。
      超えた分と 関係なし は件数と全量の場所の行。--check-json に不足が残っていれば ⚠️ の行を先頭に書く。
      --check-json の fieldtrace_fallback が null でなければ（FIELDTRACE_FALLBACK_PREFIX で始まる行）、
      fieldtrace_unavailable が true なら（FIELDTRACE_UNAVAILABLE_PREFIX で始まる行）、⚠️ の行をさらにその前に書く。
      終了コード: 0＝成功／1＝書式の誤り／2＝使い方の誤り。

関数（他スクリプトが sys.path 経由で import する）:
  load_hypotheses(path)
      影響仮説のファイルを読み、{facts, hypotheses, no_hypothesis_facts} を返す。各行は file（パス）・line（行番号）を持つ。
      facts: id・kind（種類）・target（対象のキー）・target_kind（対象の種別）・change（変わり方）・content（内容）・
        crs（根拠〔CRS〕のセル）・sps（その中の SP-ID の一覧）。
      hypotheses: id・fact_id・user（使う側のキー、または「ほか N 箇所…」のセル）・user_is_dir（モジュールのディレクトリ）・
        user_is_rest（「ほか N 箇所」の行）・statement（仮説）・origin_text（由来のセル）・origins（由来を `、` で分けた一覧）・
        cc_ids（origins の中の `知見 CC-NNN` の番号の一覧）・verdict（判定。空を含む）・evidence（根拠）。
      no_hypothesis_facts: fact_id・reason。
      読めない・書式の誤りは HypothesesFormatError（errors に (ファイル, 行番号, 理由)。str は
      `{ファイル}\\t{行番号}\\t{理由}` の行）。
  read_ledger_files(path)
      文書化済みファイル台帳の「ファイルパス」列の集合（ファイルが無ければ空）。

定数: 見出し（HEADING_*）・列（FACT_COLUMNS・HYPOTHESIS_COLUMNS・NO_HYPOTHESIS_COLUMNS）・対象の種別（TARGET_KINDS）・
  変わり方（CHANGES）・判定（VERDICTS）・由来の語（ORIGIN_*）・§5.8 の節番号と見出し（SPO_SECTION_NUMBER・
  SPO_SECTION_TITLE）・「影響仮説は作っていない」の文（NO_HYPOTHESES_TEXT・NO_HYPOTHESES_LINE）・spo-section の要約の行の
  書き出し（SPO_SUMMARY_PREFIX）・写しの追跡の候補の fallback・作れなかったときの行の書き出し
  （FIELDTRACE_FALLBACK_PREFIX・FIELDTRACE_UNAVAILABLE_PREFIX）・不足の種類（SHORTAGE_LABELS・SHORTAGE_KINDS）と各要素のキー（SHORTAGE_FIELDS。読む側が
  使うキーは SHORTAGE_READER_KEYS）・knowledge_mismatch の reason の値（MISMATCH_REASON_*）。
  種類の語彙は cochange_knowledge.KINDS。

標準ライブラリのみ。
"""

import argparse
import datetime
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import docs_layout as layout  # noqa: E402
from cochange_knowledge import (  # noqa: E402
    KINDS, KIND_DATA, CochangeFormatError, key_error, split_key, split_row, load_relations, match_relations,
)

FIELDTRACE_DIR = Path(__file__).resolve().parents[2] / "xddp-04-specout" / "scripts"

# 見出し
HEADING_TITLE_PREFIX = "# 影響仮説 — "
HEADING_FACTS = "## 変わる事実"
HEADING_HYPOTHESES = "## 使う側の仮説"
HEADING_NO_HYPOTHESIS = "## 使う側の仮説を立てなかった事実"
SECTION_HEADINGS = (HEADING_FACTS, HEADING_HYPOTHESES, HEADING_NO_HYPOTHESIS)

# 列
COL_FACT_ID = "事実ID"
COL_KIND = "種類"
COL_TARGET = "対象"
COL_TARGET_KIND = "対象の種別"
COL_CHANGE = "変わり方"
COL_CONTENT = "内容"
COL_CRS = "根拠（CRS）"
FACT_COLUMNS = (COL_FACT_ID, COL_KIND, COL_TARGET, COL_TARGET_KIND, COL_CHANGE, COL_CONTENT, COL_CRS)
COL_HYP_ID = "仮説ID"
COL_USER = "使う側"
COL_STATEMENT = "仮説"
COL_ORIGIN = "由来"
COL_VERDICT = "判定"
COL_EVIDENCE = "根拠"
HYPOTHESIS_COLUMNS = (COL_HYP_ID, COL_FACT_ID, COL_USER, COL_STATEMENT, COL_ORIGIN, COL_VERDICT, COL_EVIDENCE)
COL_REASON = "理由"
NO_HYPOTHESIS_COLUMNS = (COL_FACT_ID, COL_REASON)

# 対象の種別と、キーの名前の要素（ファイルの後の `::` で分けたもの）の数 (最小, 最大。None は上限なし)
TK_TYPE = "型"
TK_TYPE_FIELD = "型のフィールド"
TK_VAR = "変数"
TK_VAR_FIELD = "変数のフィールド"
TK_FUNC = "関数"
TK_ENUM = "列挙値"
TK_CONST = "定数"
TK_FILE = "ファイル"
TK_OTHER = "その他"
TARGET_KINDS = (TK_TYPE, TK_TYPE_FIELD, TK_VAR, TK_VAR_FIELD, TK_FUNC, TK_ENUM, TK_CONST, TK_FILE, TK_OTHER)
TARGET_KIND_NAME_COUNTS = {
    TK_TYPE_FIELD: (2, None), TK_VAR_FIELD: (2, 2), TK_VAR: (1, 1), TK_CONST: (1, 1),
    TK_TYPE: (1, None), TK_FUNC: (1, None), TK_ENUM: (1, None), TK_FILE: (0, 0), TK_OTHER: (0, None),
}

# 変わり方
CHANGE_ADD = "追加"
CHANGE_MODIFY = "変更"
CHANGE_DELETE = "削除"
CHANGES = (CHANGE_ADD, CHANGE_MODIFY, CHANGE_DELETE)

# 判定（空は 未確認 と同じに扱う）
VERDICT_RELATED = "関係あり"
VERDICT_UNRELATED = "関係なし"
VERDICT_UNKNOWN = "確認できず"
VERDICT_UNVERIFIED = "未確認"
VERDICTS = (VERDICT_RELATED, VERDICT_UNRELATED, VERDICT_UNKNOWN, VERDICT_UNVERIFIED)
HUMAN_JUDGEMENT_PREFIX = "人の判断:"

# 由来の語（`、` で並べる。前置きの語の後に空白と値を続けるもの・語だけのもの）
ORIGIN_SEP = "、"
ORIGIN_CRS = "CRS"
ORIGIN_USECASE = "ユースケース"
ORIGIN_KNOWLEDGE = "知見"
ORIGIN_FIELDTRACE = "写しの追跡"
ORIGIN_CODE = "コード"
ORIGIN_HUMAN = "人が追加"
ORIGIN_PREFIXED = (ORIGIN_CRS, ORIGIN_USECASE, ORIGIN_KNOWLEDGE)
ORIGIN_WORDS = (ORIGIN_FIELDTRACE, ORIGIN_CODE, ORIGIN_HUMAN)
ORIGIN_CATEGORIES = ORIGIN_PREFIXED + ORIGIN_WORDS
CC_ORIGIN_RE = re.compile(r"^" + ORIGIN_KNOWLEDGE + r" (CC-\d{3,})$")

# 「ほか N 箇所（探し方）」の行（コードから立てる仮説の上限を超えた分）
REST_USER_RE = re.compile(r"^ほか \d+ 箇所")

FACT_ID_RE = re.compile(r"^F-\d{3,}$")
HYP_ID_RE = re.compile(r"^H-\d{3,}$")
SP_ID_RE = re.compile(r"[A-Za-z0-9_.-]+-SP-[0-9][A-Za-z0-9_.-]*[A-Za-z0-9]")
SEPARATOR_RE = re.compile(r"^\|(\s*:?-+:?\s*\|)+\s*$")

# SPO §5.8
SPO_SECTION_NUMBER = "5.8"
SPO_SECTION_TITLE = "影響仮説"
NO_HYPOTHESES_TEXT = "影響仮説は作っていない"
NO_HYPOTHESES_LINE = NO_HYPOTHESES_TEXT + "（下調べの影響仮説のファイルが無い）"
SPO_MAX_ROWS = 30
# spo-section が必ず書く要約の行の書き出し（artifact_lint.py の S6 が使う）
SPO_SUMMARY_PREFIX = "使う側の仮説 "
# 写しの追跡の候補を設定しない場合と同じ Python で作ったとき・作れなかったときの ⚠️ の行の書き出し
FIELDTRACE_FALLBACK_PREFIX = "⚠️ 写しの追跡の候補は、"
FIELDTRACE_UNAVAILABLE_PREFIX = "⚠️ 判定エンジンを動かせなかったため、写しの追跡の候補を作っておらず"
ENGINE_RULE = "rule"
SPO_COLUMNS = ("仮説ID", "変わる事実", "使う側", "由来", "判定", "資料", "根拠")
DOC_YES = "あり"
DOC_NO = "なし"
DOC_NA = "—"

# 提示の本文（--digest-out）の行の上限
DIGEST_MAX_ROWS = 10

# 不足の種類（JSON のキーと表示名）
SHORTAGE_LABELS = {
    "knowledge_missing": "知見の漏れ",
    "knowledge_mismatch": "知見の写し違い",
    "fieldtrace_missing": "写しの追跡の漏れ",
    "unverified": "未確認",
    "facts_uncovered": "仮説の無い事実",
    "related_not_located": "場所の無い関係あり",
    "human_rejected": "人の仮説の否定",
}
SHORTAGE_KINDS = tuple(SHORTAGE_LABELS)

# 不足の各要素のキー（書く側 run_check が書くキーすべて。この順で書く）
SHORTAGE_FIELDS = {
    "knowledge_missing": ("fact_id", "target", "kind", "cc_id", "cochange", "knowledge_file", "knowledge_line"),
    "knowledge_mismatch": ("hypothesis_id", "cc_id", "user", "cochange", "reason", "line"),
    "fieldtrace_missing": ("key",),
    "unverified": ("hypothesis_id", "fact_id", "user", "line"),
    "facts_uncovered": ("fact_id", "target", "line"),
    "related_not_located": ("hypothesis_id", "user", "line"),
    "human_rejected": ("hypothesis_id", "user", "line"),
}
# 読む側（impact-hypotheses.md「## PRELIM_MODE: hypotheses の手順」）が使うキー。SHORTAGE_FIELDS の部分集合
SHORTAGE_READER_KEYS = {
    "knowledge_missing": ("fact_id", "cc_id", "cochange"),
    "knowledge_mismatch": ("hypothesis_id", "cc_id", "cochange", "reason"),
    "fieldtrace_missing": ("key",),
    "unverified": ("hypothesis_id", "user"),
    "facts_uncovered": ("fact_id", "target"),
    "related_not_located": ("hypothesis_id", "user"),
    "human_rejected": ("hypothesis_id", "user"),
}
# knowledge_mismatch の reason の値
MISMATCH_REASON_NOT_IN_KNOWLEDGE = "知見に無い番号"
MISMATCH_REASON_USER_DIFFERS = "使う側が一緒に直すもののキーと違う"

METRICS_EVENT = "hypothesis_summary"
LEDGER_FILE_COLUMN = "ファイルパス"


class HypothesesFormatError(Exception):
    """影響仮説のファイルの書式の誤り。errors は (ファイル, 行番号, 理由) の一覧。"""

    def __init__(self, errors):
        self.errors = list(errors)
        super().__init__("\n".join(f"{f}\t{n}\t{r}" for f, n, r in self.errors))


# ---------------------------------------------------------------------------
# 読み取り
# ---------------------------------------------------------------------------

def _unquote(cell: str):
    if len(cell) >= 2 and cell.startswith("`") and cell.endswith("`") and "`" not in cell[1:-1]:
        return cell[1:-1]
    return None


def _target_key_error(key: str, target_kind: str):
    reason = key_error(key)
    if reason:
        return reason
    lo, hi = TARGET_KIND_NAME_COUNTS[target_kind]
    n = len(split_key(key)[1])
    if n < lo or (hi is not None and n > hi):
        want = f"{lo}" if lo == hi else (f"{lo} 以上" if hi is None else f"{lo}〜{hi}")
        return f"対象の種別 {target_kind} のキーの名前の要素（ファイルの後の `::` で分けたもの）は {want}（実際: {n}）: {key}"
    return None


def _user_key(cell: str):
    """使う側のセルから (キー, ディレクトリか, ほか N 箇所か, 誤りの理由)。"""
    if REST_USER_RE.match(cell):
        return cell, False, True, None
    key = _unquote(cell)
    if key is None:
        return None, False, False, f"使う側のキーをバッククォートで囲んでいない: {cell}"
    if key.endswith("/") and "::" not in key:
        reason = key_error(key.rstrip("/"))
        return key, True, False, (f"使う側: {reason}" if reason else None)
    reason = key_error(key)
    return key, False, False, (f"使う側: {reason}" if reason else None)


def split_origins(text: str) -> list:
    return [o.strip() for o in text.split(ORIGIN_SEP) if o.strip()]


def origin_category(origin: str):
    """由来1つの語（ORIGIN_CATEGORIES のどれか）。語彙に無ければ None。"""
    if origin in ORIGIN_WORDS:
        return origin
    for word in ORIGIN_PREFIXED:
        if origin.startswith(word + " ") and origin[len(word) + 1:].strip():
            return word
    return None


def _find_table(lines: list, start: int, end: int):
    """[start, end) の最初の表の (列の行のインデックス, 列)。無ければ (None, None)。"""
    for i in range(start, end):
        if lines[i].lstrip().startswith("|"):
            return i, tuple(split_row(lines[i]))
    return None, None


def _sections(lines: list) -> dict:
    """見出し（SECTION_HEADINGS）→ (見出しの行, 節の終わり)。"""
    heads = [(i, ln.strip()) for i, ln in enumerate(lines) if re.match(r"^#{1,6}\s", ln)]
    out = {}
    for k, (i, text) in enumerate(heads):
        if text in SECTION_HEADINGS and text not in out:
            out[text] = (i, heads[k + 1][0] if k + 1 < len(heads) else len(lines))
    return out


def _table_rows(lines, path_label, heading, span, columns, errors):
    """節の表のデータ行を [(行番号, dict)] で返す。"""
    if span is None:
        errors.append((path_label, 0, f"見出し「{heading}」が無い"))
        return []
    hi, cols = _find_table(lines, span[0] + 1, span[1])
    if hi is None:
        errors.append((path_label, span[0] + 1, f"「{heading}」に表が無い（列: {' | '.join(columns)}）"))
        return []
    if cols != columns:
        errors.append((path_label, hi + 1, f"「{heading}」の列が違う（期待: {' | '.join(columns)}。実際: {' | '.join(cols)}）"))
        return []
    if hi + 1 >= span[1] or not SEPARATOR_RE.match(lines[hi + 1].strip()):
        errors.append((path_label, hi + 2, f"「{heading}」の列の行の次に区切りの行（`|---|…`）が無い"))
        return []
    rows = []
    k = hi + 2
    while k < span[1] and lines[k].lstrip().startswith("|"):
        cells = split_row(lines[k])
        if len(cells) != len(columns):
            errors.append((path_label, k + 1, f"列の数が {len(cells)}（期待: {len(columns)}。セル内の `|` は `\\|`）"))
        else:
            rows.append((k + 1, dict(zip(columns, cells))))
        k += 1
    for j in range(k, span[1]):
        if lines[j].lstrip().startswith("|"):
            errors.append((path_label, j + 1, f"「{heading}」の表の外に表の行がある（表の行の間に空行を入れない）"))
    return rows


def load_hypotheses(path) -> dict:
    """影響仮説のファイルを読む（書式の誤りは HypothesesFormatError）。"""
    p = Path(path)
    label = str(p)
    try:
        lines = p.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as e:
        raise HypothesesFormatError([(label, 0, f"読めない: {e}")])
    errors = []
    secs = _sections(lines)
    facts, hyps, nohyps = [], [], []
    seen_f, seen_h = {}, {}

    for lineno, v in _table_rows(lines, label, HEADING_FACTS, secs.get(HEADING_FACTS), FACT_COLUMNS, errors):
        bad = []
        fid = v[COL_FACT_ID]
        if not FACT_ID_RE.match(fid):
            bad.append(f"事実ID が `F-NNN` の形でない: {fid}")
        elif fid in seen_f:
            bad.append(f"事実ID {fid} が重なる（先: {seen_f[fid]} 行目）")
        if v[COL_KIND] not in KINDS:
            bad.append(f"種類が語彙（{'／'.join(KINDS)}）に無い: {v[COL_KIND]}")
        tk = v[COL_TARGET_KIND]
        if tk not in TARGET_KINDS:
            bad.append(f"対象の種別が語彙（{'／'.join(TARGET_KINDS)}）に無い: {tk}")
        if v[COL_CHANGE] not in CHANGES:
            bad.append(f"変わり方が語彙（{'／'.join(CHANGES)}）に無い: {v[COL_CHANGE]}")
        key = _unquote(v[COL_TARGET])
        if key is None:
            bad.append(f"対象のキーをバッククォートで囲んでいない: {v[COL_TARGET]}")
        elif tk in TARGET_KINDS:
            reason = _target_key_error(key, tk)
            if reason:
                bad.append(f"対象: {reason}")
        if bad:
            errors.extend((label, lineno, b) for b in bad)
            continue
        seen_f[fid] = lineno
        facts.append({"id": fid, "kind": v[COL_KIND], "target": key, "target_kind": tk, "change": v[COL_CHANGE],
                      "content": v[COL_CONTENT], "crs": v[COL_CRS], "sps": SP_ID_RE.findall(v[COL_CRS]),
                      "file": label, "line": lineno})
    fact_rows = {r[1][COL_FACT_ID] for r in
                 _table_rows(lines, label, HEADING_FACTS, secs.get(HEADING_FACTS), FACT_COLUMNS, [])}

    for lineno, v in _table_rows(lines, label, HEADING_HYPOTHESES, secs.get(HEADING_HYPOTHESES),
                                 HYPOTHESIS_COLUMNS, errors):
        bad = []
        hid = v[COL_HYP_ID]
        if not HYP_ID_RE.match(hid):
            bad.append(f"仮説ID が `H-NNN` の形でない: {hid}")
        elif hid in seen_h:
            bad.append(f"仮説ID {hid} が重なる（先: {seen_h[hid]} 行目）")
        if v[COL_FACT_ID] not in fact_rows:
            bad.append(f"事実ID {v[COL_FACT_ID]} が「{HEADING_FACTS[3:]}」に無い")
        user, is_dir, is_rest, reason = _user_key(v[COL_USER])
        if reason:
            bad.append(reason)
        verdict = v[COL_VERDICT]
        if verdict and verdict not in VERDICTS:
            bad.append(f"判定が語彙（{'／'.join(VERDICTS)}）に無い: {verdict}")
        origins = split_origins(v[COL_ORIGIN])
        if not origins:
            bad.append("由来が空")
        for o in origins:
            if origin_category(o) is None:
                bad.append(f"由来が語彙（{'／'.join(ORIGIN_CATEGORIES)}）で始まらない: {o}")
        if bad:
            errors.extend((label, lineno, b) for b in bad)
            continue
        seen_h[hid] = lineno
        cc_ids = []
        for o in origins:
            m = CC_ORIGIN_RE.match(o)
            if m and m.group(1) not in cc_ids:
                cc_ids.append(m.group(1))
        hyps.append({"id": hid, "fact_id": v[COL_FACT_ID], "user": user, "user_is_dir": is_dir,
                     "user_is_rest": is_rest, "statement": v[COL_STATEMENT], "origin_text": v[COL_ORIGIN],
                     "origins": origins, "cc_ids": cc_ids, "verdict": verdict, "evidence": v[COL_EVIDENCE],
                     "file": label, "line": lineno})

    seen_n = {}
    for lineno, v in _table_rows(lines, label, HEADING_NO_HYPOTHESIS, secs.get(HEADING_NO_HYPOTHESIS),
                                 NO_HYPOTHESIS_COLUMNS, errors):
        fid = v[COL_FACT_ID]
        if fid not in fact_rows:
            errors.append((label, lineno, f"事実ID {fid} が「{HEADING_FACTS[3:]}」に無い"))
            continue
        if fid in seen_n:
            errors.append((label, lineno, f"事実ID {fid} が重なる（先: {seen_n[fid]} 行目）"))
            continue
        seen_n[fid] = lineno
        nohyps.append({"fact_id": fid, "reason": v[COL_REASON], "file": label, "line": lineno})

    if errors:
        raise HypothesesFormatError(errors)
    return {"facts": facts, "hypotheses": hyps, "no_hypothesis_facts": nohyps}


def read_ledger_files(path) -> set:
    """文書化済みファイル台帳の「ファイルパス」列の集合（ファイル・表が無ければ空）。"""
    p = Path(path) if path else None
    if p is None or not p.is_file():
        return set()
    lines = p.read_text(encoding="utf-8").splitlines()
    for i, ln in enumerate(lines):
        if not ln.lstrip().startswith("|"):
            continue
        cols = split_row(ln)
        if LEDGER_FILE_COLUMN not in cols:
            continue
        ci = cols.index(LEDGER_FILE_COLUMN)
        files = set()
        for row in lines[i + 2:]:
            if not row.lstrip().startswith("|"):
                break
            cells = split_row(row)
            cell = cells[ci].strip("`") if ci < len(cells) else ""
            if cell.startswith("./"):
                cell = cell[2:]
            if cell and "{" not in cell:
                files.add(cell)
        return files
    return set()


# ---------------------------------------------------------------------------
# check
# ---------------------------------------------------------------------------

def _user_file(h: dict):
    if h["user_is_rest"] or h["user_is_dir"]:
        return None
    return split_key(h["user"])[0]


def _fact_brief(f: dict) -> str:
    return f"{f['id']} `{f['target']}`（{f['kind']}・{f['change']}）"


def run_check(data: dict, ledger_files: set, relations, required_keys) -> dict:
    """検査の結果（JSON）。relations が None は知見を調べない、required_keys が None は写しの追跡を調べない。"""
    facts, hyps = data["facts"], data["hypotheses"]
    by_fact = {}
    for h in hyps:
        by_fact.setdefault(h["fact_id"], []).append(h)
    no_hyp = {n["fact_id"] for n in data["no_hypothesis_facts"]}
    sh = {k: [] for k in SHORTAGE_KINDS}

    def add(kind, *values):
        sh[kind].append(dict(zip(SHORTAGE_FIELDS[kind], values)))

    if relations is not None:
        rel_by_id = {r["id"]: r for r in relations}
        for f in facts:
            have = {c for h in by_fact.get(f["id"], []) for c in h["cc_ids"]}
            for r in match_relations(relations, f["target"], f["kind"]):
                if r["id"] not in have:
                    add("knowledge_missing", f["id"], f["target"], f["kind"], r["id"], r["cochange"], r["file"], r["line"])
        for h in hyps:
            for c in h["cc_ids"]:
                r = rel_by_id.get(c)
                if r is None:
                    add("knowledge_mismatch", h["id"], c, h["user"], None, MISMATCH_REASON_NOT_IN_KNOWLEDGE, h["line"])
                elif h["user"] != r["cochange"]:
                    add("knowledge_mismatch", h["id"], c, h["user"], r["cochange"], MISMATCH_REASON_USER_DIFFERS, h["line"])

    if required_keys is not None:
        users = {h["user"] for h in hyps if not h["user_is_rest"]}
        for key in required_keys:
            if key not in users:
                add("fieldtrace_missing", key)

    for h in hyps:
        if h["verdict"] in ("", VERDICT_UNVERIFIED):
            add("unverified", h["id"], h["fact_id"], h["user"], h["line"])
        # 根拠が「人の判断:」の行は仮説の確認のエージェントが変えない行なので、場所の不足に数えない
        if (h["verdict"] == VERDICT_RELATED and h["user_is_dir"]
                and not h["evidence"].startswith(HUMAN_JUDGEMENT_PREFIX)):
            add("related_not_located", h["id"], h["user"], h["line"])
        if (ORIGIN_HUMAN in h["origins"] and h["verdict"] == VERDICT_UNRELATED
                and not h["evidence"].startswith(HUMAN_JUDGEMENT_PREFIX)):
            add("human_rejected", h["id"], h["user"], h["line"])
    for f in facts:
        if f["id"] not in by_fact and f["id"] not in no_hyp:
            add("facts_uncovered", f["id"], f["target"], f["line"])

    undocumented = []
    for h in hyps:
        uf = _user_file(h)
        if h["verdict"] == VERDICT_RELATED and uf is not None and uf not in ledger_files:
            undocumented.append({"hypothesis_id": h["id"], "user": h["user"], "file": uf})

    by_verdict = {v: 0 for v in VERDICTS}
    by_origin = {c: {v: 0 for v in VERDICTS} for c in ORIGIN_CATEGORIES}
    for h in hyps:
        v = h["verdict"] or VERDICT_UNVERIFIED
        by_verdict[v] += 1
        for c in dict.fromkeys(origin_category(o) for o in h["origins"]):
            by_origin[c][v] += 1
    counts = {"facts": len(facts), "facts_by_kind": {k: sum(1 for f in facts if f["kind"] == k) for k in KINDS},
              "hypotheses": len(hyps), "by_verdict": by_verdict, "by_origin": by_origin,
              "no_hypothesis_facts": len(no_hyp)}
    shortage_counts = {k: len(v) for k, v in sh.items()}
    return {"ok": not any(shortage_counts.values()), "counts": counts, "shortages": sh,
            "shortage_counts": shortage_counts, "related_undocumented": undocumented,
            "knowledge_checked": relations is not None, "fieldtrace_checked": required_keys is not None}


def _count_line(counts: dict) -> str:
    kinds = "・".join(f"{k} {n}" for k, n in counts["facts_by_kind"].items() if n)
    verdicts = "・".join(f"{v} {counts['by_verdict'][v]}" for v in VERDICTS)
    return (f"変わる事実 {counts['facts']} 件" + (f"（{kinds}）" if kinds else "")
            + f"／使う側の仮説 {counts['hypotheses']} 件（{verdicts}）"
            + f"／仮説を立てなかった事実 {counts['no_hypothesis_facts']} 件")


def _cell(s) -> str:
    return str(s).replace("|", "\\|").replace("\n", " ")


def _limited(title: str, items: list, fmt, where: str) -> list:
    if not items:
        return []
    out = [f"{title}（{len(items)} 件）:"]
    out += [f"- {fmt(x)}" for x in items[:DIGEST_MAX_ROWS]]
    if len(items) > DIGEST_MAX_ROWS:
        out.append(f"- ほか {len(items) - DIGEST_MAX_ROWS} 件（全量: {where}）")
    return out


def render_digest(res: dict, data: dict, hyp_path: str, check_path: str) -> str:
    fact_by_id = {f["id"]: f for f in data["facts"]}
    hyps = data["hypotheses"]

    def hyp_line(h):
        f = fact_by_id.get(h["fact_id"])
        fact = f"{f['id']} `{f['target']}`" if f else h["fact_id"]
        user = h["user"] if h["user_is_rest"] else f"`{h['user']}`"
        return f"{h['id']} {user} ← {fact}（由来: {h['origin_text']}）: {h['evidence'] or '（根拠なし）'}"

    lines = [_count_line(res["counts"])]
    unknown = [h for h in hyps if h["verdict"] == VERDICT_UNKNOWN]
    lines += _limited("確認できず", unknown, hyp_line, hyp_path)
    rejected = [h for h in hyps if h["verdict"] == VERDICT_UNRELATED and any(
        origin_category(o) in (ORIGIN_KNOWLEDGE, ORIGIN_FIELDTRACE, ORIGIN_HUMAN) for o in h["origins"])]
    lines += _limited("由来が 知見・写しの追跡・人が追加 で 関係なし", rejected, hyp_line, hyp_path)
    lines += _limited("関係ありで資料の無い使う側", res["related_undocumented"],
                      lambda u: f"{u['hypothesis_id']} `{u['user']}`（{u['file']}）", check_path)
    remain = [f"{SHORTAGE_LABELS[k]} {n} 件" for k, n in res["shortage_counts"].items() if n]
    lines.append("残った不足: " + ("、".join(remain) + f"（一覧: {check_path}）" if remain else "なし"))
    return "\n".join(lines) + "\n"


def _write_metrics(path: Path, record: dict) -> None:
    kept = []
    if path.is_file():
        for ln in path.read_text(encoding="utf-8").splitlines():
            try:
                obj = json.loads(ln)
            except ValueError:
                kept.append(ln)
                continue
            if (isinstance(obj, dict) and obj.get("event") == METRICS_EVENT and obj.get("cr") == record["cr"]
                    and obj.get("repo") == record["repo"]):
                continue
            kept.append(ln)
    kept.append(json.dumps(record, ensure_ascii=False))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(kept) + "\n", encoding="utf-8")


def _required_keys(cand_path: str) -> list:
    sys.path.insert(0, str(FIELDTRACE_DIR))
    try:
        from specout_fieldtrace import REQUIRED
    except ImportError as e:
        _err(f"specout_fieldtrace.py を読み込めません（setup.sh を実行してください）: {e}", 1)
    try:
        data = json.loads(Path(cand_path).read_text(encoding="utf-8"))
        cands = data["candidates"]
    except (OSError, ValueError, KeyError, TypeError) as e:
        _err(f"--cochange-candidates を読めません: {cand_path}（{e}）", 1)
    return list(dict.fromkeys(c["key"] for c in cands if c.get("treatment") == REQUIRED))


def _candidates_engine(cand_path: str):
    try:
        return json.loads(Path(cand_path).read_text(encoding="utf-8")).get("engine")
    except (OSError, ValueError, AttributeError) as e:
        _err(f"--cochange-candidates を読めません: {cand_path}（{e}）", 1)


def cmd_check(args) -> int:
    if args.metrics and not (args.repo and args.cr and args.today):
        _err("--metrics には --repo・--cr・--today が要る", 2)
    fb_from, fb_to = args.fieldtrace_fallback_from, args.fieldtrace_fallback_to
    if (fb_from is None) != (fb_to is None):
        _err("--fieldtrace-fallback-from と --fieldtrace-fallback-to は両方そろえて指定する", 2)
    if fb_from is not None and not args.cochange_candidates:
        _err("--fieldtrace-fallback-* は --cochange-candidates と一緒に指定する", 2)
    if args.fieldtrace_unavailable and (args.cochange_candidates or fb_from is not None):
        _err("--fieldtrace-unavailable は --cochange-candidates・--fieldtrace-fallback-* と一緒に指定できない", 2)
    try:
        data = load_hypotheses(args.hypotheses)
    except HypothesesFormatError as e:
        print(str(e), file=sys.stderr)
        return 1
    relations = None
    if (Path(args.know_dir) / layout.COCHANGE_DIR).is_dir():
        try:
            relations = load_relations(args.know_dir)
        except CochangeFormatError as e:
            print(str(e), file=sys.stderr)
            return 1
    required = _required_keys(args.cochange_candidates) if args.cochange_candidates else None
    res = run_check(data, read_ledger_files(args.ledger), relations, required)
    res["fieldtrace_fallback"] = (None if fb_from is None else
                                  {"configured": fb_from, "used": fb_to,
                                   "engine": _candidates_engine(args.cochange_candidates)})
    res["fieldtrace_unavailable"] = bool(args.fieldtrace_unavailable)
    res["hypotheses_file"] = str(args.hypotheses)
    text = json.dumps(res, ensure_ascii=False, indent=1)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text + "\n", encoding="utf-8")
    if args.digest_out:
        dp = Path(args.digest_out)
        dp.parent.mkdir(parents=True, exist_ok=True)
        dp.write_text(render_digest(res, data, str(args.hypotheses), str(out)), encoding="utf-8")
    if args.metrics:
        _write_metrics(Path(args.metrics), {
            "event": METRICS_EVENT, "timestamp": datetime.datetime.now().isoformat(timespec="seconds"),
            "date": args.today, "cr": args.cr, "repo": args.repo, "counts": res["counts"],
            "shortage_counts": res["shortage_counts"],
            "related_undocumented_count": len(res["related_undocumented"])})
    print(text)
    return 0 if res["ok"] else 3


# ---------------------------------------------------------------------------
# elements
# ---------------------------------------------------------------------------

def build_elements(data: dict, repo: str, cr: str) -> list:
    sys.path.insert(0, str(FIELDTRACE_DIR))
    try:
        from specout_fieldtrace import TARGET_KINDS as FT_KINDS, TARGET_CHANGES as FT_CHANGES
    except ImportError as e:
        _err(f"specout_fieldtrace.py を読み込めません（setup.sh を実行してください）: {e}", 1)
    ft_struct, ft_var = FT_KINDS
    ft_add, ft_sig, ft_del = FT_CHANGES
    change_map = {CHANGE_ADD: ft_add, CHANGE_MODIFY: ft_sig, CHANGE_DELETE: ft_del}
    out = []
    for f in data["facts"]:
        if f["kind"] != KIND_DATA:
            continue
        file, names = split_key(f["target"])
        tk = f["target_kind"]
        if tk == TK_TYPE_FIELD:
            kind, symbol, change = ft_struct, "::".join(names), change_map[f["change"]]
        elif tk == TK_TYPE:
            if f["change"] != CHANGE_MODIFY:
                continue
            kind, symbol, change = ft_struct, "::".join(names), ft_sig
        elif tk == TK_VAR_FIELD:
            kind, symbol, change = ft_var, ".".join(names), change_map[f["change"]]
        else:
            continue
        out.append({"repo": repo, "batch_name": f"SPO-{cr}.md", "sp": f["sps"][0] if f["sps"] else "",
                    "file": file, "symbol": symbol, "kind": kind, "change": change, "fact_id": f["id"]})
    return out


def cmd_elements(args) -> int:
    try:
        data = load_hypotheses(args.hypotheses)
    except HypothesesFormatError as e:
        print(str(e), file=sys.stderr)
        return 1
    elements = build_elements(data, args.repo, args.cr)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"cr": args.cr, "repo": args.repo, "elements": elements}, ensure_ascii=False,
                              indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"ok": True, "element_count": len(elements)}, ensure_ascii=False))
    return 0


# ---------------------------------------------------------------------------
# spo-section
# ---------------------------------------------------------------------------

def render_spo_section(data, ledger_files: set, check: dict, hyp_name: str) -> str:
    if data is None:
        return NO_HYPOTHESES_LINE + "\n"
    fact_by_id = {f["id"]: f for f in data["facts"]}
    hyps = data["hypotheses"]
    lines = []
    if check:
        fb = check.get("fieldtrace_fallback")
        if fb:
            line = (f"{FIELDTRACE_FALLBACK_PREFIX}`SPECOUT_SLICE_PYTHON_BIN`（`{fb.get('configured')}`）の Python で"
                    f"判定エンジンの確認が失敗したため、設定しない場合と同じ Python（`{fb.get('used')}`）で作った"
                    f"（判定エンジン: {fb.get('engine')}）。")
            if fb.get("engine") == ENGINE_RULE:
                line += "名前の一致だけの候補を含む。"
            lines += [line, ""]
        if check.get("fieldtrace_unavailable"):
            lines += [FIELDTRACE_UNAVAILABLE_PREFIX + "、写しの追跡の漏れは検査していない。環境を直した後に検査するには "
                      "`work/hypotheses/check.json` を消して SPO の仕上げを再実行する。", ""]
        remain = [f"{SHORTAGE_LABELS.get(k, k)} {n} 件" for k, n in (check.get("shortage_counts") or {}).items() if n]
        if remain:
            lines += ["⚠️ 機械検査で残った不足: " + "、".join(remain) + f"（全量: `{hyp_name}`）", ""]

    def doc(h):
        uf = _user_file(h)
        return DOC_NA if uf is None else (DOC_YES if uf in ledger_files else DOC_NO)

    shown_pool = ([h for h in hyps if h["verdict"] == VERDICT_RELATED and doc(h) == DOC_NO]
                  + [h for h in hyps if h["verdict"] == VERDICT_UNKNOWN]
                  + [h for h in hyps if h["verdict"] == VERDICT_RELATED and doc(h) != DOC_NO])
    shown = shown_pool[:SPO_MAX_ROWS]
    counts = {v: sum(1 for h in hyps if (h["verdict"] or VERDICT_UNVERIFIED) == v) for v in VERDICTS}
    if shown:
        lines += ["| " + " | ".join(SPO_COLUMNS) + " |", "|" + "---|" * len(SPO_COLUMNS)]
        for h in shown:
            f = fact_by_id.get(h["fact_id"])
            fact = _fact_brief(f) if f else h["fact_id"]
            user = h["user"] if h["user_is_rest"] else f"`{h['user']}`"
            lines.append("| " + " | ".join(_cell(c) for c in (
                h["id"], fact, user, h["origin_text"], h["verdict"], doc(h), h["evidence"])) + " |")
        lines.append("")
    rest = len(shown_pool) - len(shown)
    summary = (f"{SPO_SUMMARY_PREFIX}{len(hyps)} 件（" + "・".join(f"{v} {counts[v]}" for v in VERDICTS) + "）。"
               + (f"表に載せなかった 関係あり・確認できず {rest} 件。" if rest else "")
               + f"関係なし の仮説と根拠を含む全量は `{hyp_name}`。")
    lines.append(summary)
    return "\n".join(lines) + "\n"


def cmd_spo_section(args) -> int:
    hp = Path(args.hypotheses)
    data = None
    if hp.is_file():
        try:
            data = load_hypotheses(hp)
        except HypothesesFormatError as e:
            print(str(e), file=sys.stderr)
            return 1
    check = None
    if args.check_json:
        try:
            check = json.loads(Path(args.check_json).read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            _err(f"--check-json を読めません: {args.check_json}（{e}）", 2)
    text = render_spo_section(data, read_ledger_files(args.ledger), check, hp.name)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(json.dumps({"ok": True, "hypotheses_file_exists": data is not None,
                      "row_count": sum(1 for ln in text.splitlines() if re.match(r"^\| H-", ln))},
                     ensure_ascii=False))
    return 0


# ---------------------------------------------------------------------------
# usecases
# ---------------------------------------------------------------------------

def list_usecases(docs, latest_specs) -> list:
    """[{name, related_modules, path, degraded}]（名前の昇順。{DOCS} 側を優先）。"""
    d_root, l_root = layout.docs_usecases_dir(docs), layout.latest_usecases_dir(latest_specs)
    out = []
    for name in sorted(set(layout.subdir_names(d_root)) | set(layout.subdir_names(l_root))):
        d, lt = d_root / name / layout.USECASE_FILE, l_root / name / layout.USECASE_FILE
        if d.is_file():
            path, degraded = d, False
        elif lt.is_file():
            path, degraded = lt, True
        else:
            continue
        try:
            related = layout.usecase_related_modules(layout.parse_frontmatter(path.read_text(encoding="utf-8")))
        except (OSError, UnicodeDecodeError):
            related = []
        out.append({"name": name, "related_modules": related, "path": str(path), "degraded": degraded})
    return out


def render_usecases(ucs: list) -> str:
    lines = ["# ユースケースの一覧", "",
             "> `impact_hypotheses.py usecases` が書く（手で編集しない）。出典 `degraded` は latest-specs にだけあるもの（未承認）。", ""]
    if not ucs:
        lines.append("ユースケースは無い")
        return "\n".join(lines) + "\n"
    lines += ["| ユースケース | 関連モジュール | description.md | 出典 |", "|---|---|---|---|"]
    for u in ucs:
        lines.append(f"| {_cell(u['name'])} | {_cell(', '.join(u['related_modules']) or '—')} | {_cell(u['path'])} | "
                     f"{'degraded' if u['degraded'] else 'DOCS'} |")
    return "\n".join(lines) + "\n"


def cmd_usecases(args) -> int:
    ucs = list_usecases(args.docs, args.latest_specs)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_usecases(ucs), encoding="utf-8")
    print(json.dumps({"ok": True, "usecase_count": len(ucs), "degraded_count": sum(1 for u in ucs if u["degraded"])},
                     ensure_ascii=False))
    return 0


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _err(msg: str, code: int):
    print(msg, file=sys.stderr)
    sys.exit(code)


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        print(f"{self.prog}: error: {message}", file=sys.stderr)
        sys.exit(2)


def build_parser() -> argparse.ArgumentParser:
    p = _Parser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True, parser_class=_Parser)
    u = sub.add_parser("usecases", help="ユースケースの一覧")
    u.add_argument("--docs", required=True)
    u.add_argument("--latest-specs", required=True)
    u.add_argument("--out", required=True)
    u.set_defaults(func=cmd_usecases)
    c = sub.add_parser("check", help="影響仮説の検査")
    c.add_argument("--hypotheses", required=True)
    c.add_argument("--ledger", required=True)
    c.add_argument("--know-dir", required=True)
    c.add_argument("--cochange-candidates", default=None)
    c.add_argument("--fieldtrace-fallback-from", default=None)
    c.add_argument("--fieldtrace-fallback-to", default=None)
    c.add_argument("--fieldtrace-unavailable", action="store_true")
    c.add_argument("--out", required=True)
    c.add_argument("--digest-out", default=None)
    c.add_argument("--metrics", default=None)
    c.add_argument("--repo", default=None)
    c.add_argument("--cr", default=None)
    c.add_argument("--today", default=None)
    c.set_defaults(func=cmd_check)
    e = sub.add_parser("elements", help="一緒に直す候補への入力")
    e.add_argument("--hypotheses", required=True)
    e.add_argument("--repo", required=True)
    e.add_argument("--cr", required=True)
    e.add_argument("--out", required=True)
    e.set_defaults(func=cmd_elements)
    s = sub.add_parser("spo-section", help="SPO §5.8 の本文")
    s.add_argument("--hypotheses", required=True)
    s.add_argument("--ledger", required=True)
    s.add_argument("--check-json", default=None)
    s.add_argument("--out", required=True)
    s.set_defaults(func=cmd_spo_section)
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
