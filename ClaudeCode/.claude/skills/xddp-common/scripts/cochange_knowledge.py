"""cochange_knowledge.py — 一緒に直す箇所の知見（code-knowledge）の形式の定義・読み取り・照合

「変えるもの X を、種類 K の点で変えたら、一緒に直すもの Y も直す必要がある」関係を、
repo の code-knowledge の `docs_layout.COCHANGE_DIR` の下に1行1関係の表で貯める。
このモジュールは、その表の形式（列・語彙・キーの書式）を1か所に定義し、読み取りと照合の関数、
CR クローズ（xddp-close Step C3.7）の出どころの収集と、知見への書き込み（xddp-close・xddp-update-knowledge）を置く。
約束事は `xddp-rules/change-facts.md`（「## 種類」「## キー」「## 一緒に直す箇所の知見」）、
場所は `xddp-rules/code-knowledge-boundary.md`「## 宛先ルーティング表」の「一緒に直す箇所」の行。

Usage:
  python3 cochange_knowledge.py init-proposals --cr CR --out PROPOSALS_MD
  python3 cochange_knowledge.py collect --cr CR --repo REPO --elements-file ELEMENTS_JSON
      [--ledger LEDGER_MD] [--hypotheses HYP_MD] [--cochange-candidates JSON --cochange-status JSON]
      [--trs-dir DIR] --know-dir KNOW --out-json OUT_JSON --digest-out DIGEST_MD
  python3 cochange_knowledge.py upsert --proposals PROPOSALS_MD --know-dir KNOW --repo REPO --cr CR --today DATE
      --repo-root REPO_ROOT --workspace-root WS (--sources-json OUT_JSON | --manual) [--check-only]

サブコマンド:
  init-proposals
      提案の表の頭（見出し・注記・PROPOSAL_COLUMNS の列の行と区切りの行）だけのファイルを書く（既にあれば上書き）。
      表の頭はこのサブコマンドだけが書く（エージェント・スキルは行だけを足す）。stdout は {ok, out}。
      終了コード: 0＝成功／1＝書けない／2＝使い方の誤り。
  collect
      repo の出どころを集める（--elements-file は chd_regression.py elements の出力。この repo の行だけを使う）:
        (a) 一緒に直す候補: --cochange-candidates（specout_fieldtrace.py candidates）の候補のうち、--cochange-status
            （chd_cochange.py check --status-out）の処理が §4 のもの。Y＝候補の key、種類＝データ。X は候補の origins の
            起点ごとに、JSON の最上位の origins の同じ symbol の type と、--elements-file の同じ symbol の行の変更ファイルから
            `{変更ファイル}::{type}`（type が無ければ `{変更ファイル}::{起点}`、変数のフィールドの起点は
            `{変更ファイル}::{変数}::{フィールド}`）。変更ファイルを引けない起点は X を空にする。
        (b) 設計で追加: CHD §4 の行のうち、変更ファイルが --ledger（工程4a の台帳。specout_bfs.py の読み取り関数で読む）に無く、
            --hypotheses の 関係あり の使う側のファイルでもなく、(a) の候補に当たる行でもないもの。同じ一緒に直すもの
            （§4 の行のキー）は1行にまとめ、同じ仕様ID の他の §4 の行を X の候補にする。
        (c) テストで発見: --trs-dir の TRS-{CR}-*.md の「## 3. NG詳細」の NG のうち「変更設計書への影響」が あり で始まるもの
            （テンプレートの選択肢のままの値〔`／` を含む〕は除く）。NG は（TRS のファイル名, NG の番号）ごとに1行。
        (d) 影響仮説: --hypotheses（impact_hypotheses.load_hypotheses で読む）の 関係あり の行のうち、使う側が CHD §4 の
            この repo の行に当たるもの（キーが同じか、使う側がファイルだけのキーでファイルが同じ）。由来に 知見 CC-NNN を
            含む行は再確認（reconfirm）にだけ回す。X＝事実の対象・種類＝事実の種類・Y＝使う側。
      CHD §4 の変更シンボルは `(…)`・`<…>` を除き、変数の `{変数}.{フィールド}` を `::` に書き換えてキーにする。
      同じ（X, 種類, Y）は1行にまとめ（X・種類・Y のどれかが空の行はまとめない）、番号 `{repo}-S{NNN}` を振る。
      出どころのファイルが無い・impact_hypotheses を import できないときは、その出どころを行わず skipped_sources に返す。
      --out-json: {cr, repo, counts, sources:[{id, sources〔出どころの記号 a〜d〕, x, x_candidates, kind, y,
        evidence:[出どころごとの根拠]}], reconfirm:[{cc_id, hypothesis_id, fact_id, fact_target, fact_kind, user,
        state_at_collect}], skipped_sources:[{source, name, reason}]}。
      --digest-out: LLM 向けの要約（出どころごとに最大 DIGEST_MAX_ROWS 行。超えた分は件数と --out-json の場所。再確認の件数）。
      stdout は {ok, counts〔a〜d〕, reconfirm_count, skipped_sources, out_json, digest_out}。
      終了コード: 0＝成功（0件を含む）／1＝入力の誤り（JSON・台帳・影響仮説・TRS・知見を読めない。stderr に原因のファイル）／
      2＝使い方の誤り。
  upsert
      提案の表の --repo の行を検査してから、登録する行を知見に upsert する。
      検査: 列・元・判断・登録する行のキー・種類・理由・登録しない行の理由・出典と見つけた工程（--manual では出典が空でなく
      見つけた工程が 人が登録、CR の経路ではどちらも空）・元の番号が --sources-json にあること・知見のファイルの書式。
      誤りは終了コード 1（stderr に `{ファイル}\t{行番号}\t{理由}`）。--sources-json の番号（再確認を除く）が提案のどの行の
      元にも無ければ終了コード 3。どちらも stdout に {ok:false, missing_sources}（両方に当たるときは 1）。1・3 では何も書かない。
      --check-only: 検査だけをして終了する（0 でも何も書かない。stdout は {ok, check_only, missing_sources}）。
      同じ関係（変えるもの, 種類, 一緒に直すもの）は行を足さず、CR の経路はその CR の出典（`{CR} / ` で始まる）が無ければ、
      --manual は同じ出典が無ければ、出典を足し確認した回数を1つ足し最終確認日を --today にする（理由・見つけた工程は変えない）。
      新しい関係は ID（repo 全体の最大＋1）を振り、`{COCHANGE_DIR}/{MODULE}.md` に足す。MODULE は変えるもののファイルを
      knowledge_place.place_entries（fallback は _general）に渡した module。所在ディレクトリが無い・予約名と重なるときは warnings。
      CR の経路の見つけた工程と出典 `{CR} / {元の文書}` は、元の出どころから優先の順 (c)→(b)→(a)→(d) で決める
      （(c) が複数なら RUN_NO・NG の番号の最も小さいもの）。--manual は 人が登録 と表の出典の値。
      --sources-json の reconfirm は、CC-NNN が知見に無ければ reconfirm_missing、その関係が事実に当たらないか使う側が
      一緒に直すものと違えば reconfirm_mismatch に返し、そうでなければ同じ関係と同じに出典 `{CR} / SPO 影響仮説` を足す。
      stdout は {ok, added, updated, unchanged, reconfirmed〔再確認できた CC-NNN の数〕, reconfirm_missing, reconfirm_mismatch,
      not_registered, files〔書いたファイル。KNOW からの相対パス〕, warnings}。
      終了コード: 0＝成功／1＝提案の表・知見の書式の誤り／2＝使い方の誤り（引数・入力のファイルが無い）／3＝提案の漏れ。

関数（他スクリプトが sys.path 経由で import する）:
  load_relations(know_dir)
      {know_dir}/{COCHANGE_DIR}/ の下の .md（入れ子を含めて再帰）の表を読み、関係の一覧を返す。
      ファイル名・途中のディレクトリ名が `.` で始まるものは読まない。ディレクトリが無ければ空のリスト。
      関係は dict: id・target（変えるもの）・kind（種類）・cochange（一緒に直すもの）・reason（理由）・
      found_in（見つけた工程）・count（確認した回数。int）・source（出典。セルのまま）・
      last_confirmed（最終確認日）・file（know_dir からの相対パス。`/` 区切り）・line（行番号。1始まり）。
      キーのセルはバッククォートを外した値。セル内の `\\|` は `|` に戻す。
      書式の誤りは CochangeFormatError（errors に (ファイル, 行番号, 理由) の一覧。str は
      `{ファイル}\\t{行番号}\\t{理由}` の行。呼び出し元はそのまま stderr に出す）。
  match_relations(relations, fact_target, fact_kind)
      変わる事実（対象のキー・種類）に当てはまる関係を、relations の順で返す。
      種類が同じで、X のキーの要素の並び（`::` で分けたもの。最初の要素はファイル）が、
      事実の対象のキーの要素の並びと同じか、その先頭に一致するもの（ファイルだけのキーはファイルが同じなら当たる）。
      照合はキーの文字列で行う（移動・改名は追わない）。
  split_key(key) / key_error(key)
      キーを (ファイル, (名前の要素, …)) に分ける／キーの書式の誤りの理由（誤りが無ければ None）を返す。
  split_row(line)
      表の1行をセルに分ける（`\\|` はセルの区切りにしない）。

定数: KINDS（種類の語彙）・FOUND_IN_VALUES（見つけた工程の語彙）・RELATION_COLUMNS（知見の表の列）・
  PROPOSAL_COLUMNS（提案の表の列）・DECISIONS（判断の語）・知見のファイルと提案のファイルの見出し・注記。
  ディレクトリ名は docs_layout.COCHANGE_DIR。

標準ライブラリのみ。
"""

import argparse
import datetime
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import docs_layout as layout  # noqa: E402

COCHANGE_DIR = layout.COCHANGE_DIR

# 種類の語彙（変わる事実の種類と同じ。change-facts.md「## 種類」）
KIND_DATA = "データ"
KIND_STATE = "状態"
KIND_UNIT = "単位"
KIND_TIMING = "タイミング"
KIND_ENUM = "列挙値"
KIND_OTHER = "その他"
KINDS = (KIND_DATA, KIND_STATE, KIND_UNIT, KIND_TIMING, KIND_ENUM, KIND_OTHER)

# 見つけた工程の語彙
FOUND_COCHANGE_CANDIDATE = "一緒に直す候補"
FOUND_DESIGN = "設計で追加"
FOUND_TEST = "テストで発見"
FOUND_HYPOTHESIS = "影響仮説"
FOUND_MANUAL = "人が登録"
FOUND_IN_VALUES = (FOUND_COCHANGE_CANDIDATE, FOUND_DESIGN, FOUND_TEST, FOUND_HYPOTHESIS, FOUND_MANUAL)

# 判断の語（提案の表）
DECISION_REGISTER = "登録する"
DECISION_SKIP = "登録しない"
DECISIONS = (DECISION_REGISTER, DECISION_SKIP)

# 知見の表の列
COL_ID = "ID"
COL_TARGET = "変えるもの"
COL_KIND = "種類"
COL_COCHANGE = "一緒に直すもの"
COL_REASON = "理由"
COL_FOUND_IN = "見つけた工程"
COL_COUNT = "確認した回数"
COL_SOURCE = "出典"
COL_LAST_CONFIRMED = "最終確認日"
RELATION_COLUMNS = (COL_ID, COL_TARGET, COL_KIND, COL_COCHANGE, COL_REASON,
                    COL_FOUND_IN, COL_COUNT, COL_SOURCE, COL_LAST_CONFIRMED)

# 提案の表の列
COL_ORIGIN = "元"
COL_REPO = "repo"
COL_DECISION = "判断"
COL_SKIP_REASON = "登録しない理由"
PROPOSAL_COLUMNS = (COL_ORIGIN, COL_REPO, COL_TARGET, COL_KIND, COL_COCHANGE, COL_REASON,
                    COL_FOUND_IN, COL_DECISION, COL_SKIP_REASON, COL_SOURCE)

# 知見のファイルの見出し・注記（ファイルはスクリプトが作る。テンプレートは持たない）
KNOWLEDGE_TITLE = "# 一緒に直す箇所 — {repo} / {module}"
KNOWLEDGE_NOTICE = (
    "> `cochange_knowledge.py` が書く（xddp-close・xddp-update-knowledge）。人が直してよいが、"
    "見出し名・列・ID を変えない。1行1関係。セル内の `|` は `\\|`。",
    "> 「変えるもの」を「種類」の点で変えたら、「一緒に直すもの」も直す必要がある（あった）関係。"
    "工程4a の下調べが「変わる事実」と照合し、影響仮説（由来 `知見 CC-NNN`）にする。",
)

# 提案の表のファイルの見出し・注記
PROPOSALS_TITLE = "# 一緒に直す箇所の昇格の提案 — {cr}"
PROPOSALS_NOTICE = (
    "> xddp-close-cochange-agent が行を書き、`cochange_knowledge.py upsert` が読む。"
    "表の頭は `cochange_knowledge.py init-proposals` が書く。列を変えない。",
    "> 判断: 登録する／登録しない。「元」は出どころの番号（複数ならカンマ区切り）。"
    "「見つけた工程」「出典」は手での登録（`--manual`）だけが書く（CR の経路では空。スクリプトが「元」から決める）。",
)

ID_PREFIX = "CC-"
ID_RE = re.compile(r"^CC-(\d{3,})$")
KEY_SEP = "::"
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SEPARATOR_RE = re.compile(r"^\|(\s*:?-+:?\s*\|)+\s*$")
# キーの名前の要素に書かないもの（空白・引数の並び・テンプレート引数・表の区切り・バッククォート）
NAME_FORBIDDEN_RE = re.compile(r"[\s()<>|`]")
FILE_FORBIDDEN_RE = re.compile(r"[\s\\|`]")


class CochangeFormatError(Exception):
    """知見のファイルの書式の誤り。errors は (ファイル, 行番号, 理由) の一覧。"""

    def __init__(self, errors):
        self.errors = list(errors)
        first = self.errors[0] if self.errors else ("", 0, "")
        self.file, self.line, self.reason = first
        super().__init__("\n".join(f"{f}\t{n}\t{r}" for f, n, r in self.errors))


# ---------------------------------------------------------------------------
# キー
# ---------------------------------------------------------------------------

def split_key(key: str):
    """キーを (ファイル, (名前の要素, …)) に分ける。ファイルだけのキーは名前の要素が空。"""
    parts = key.split(KEY_SEP)
    return parts[0], tuple(parts[1:])


def key_error(key: str):
    """キーの書式の誤りの理由を返す。誤りが無ければ None。"""
    if not key:
        return "キーが空"
    file, names = split_key(key)
    if not file:
        return f"キーのファイルが空: {key}"
    if FILE_FORBIDDEN_RE.search(file):
        return f"キーのファイルに空白・`\\`・`|`・バッククォートがある: {key}"
    if file.startswith("/") or re.match(r"^[A-Za-z]:", file):
        return f"キーのファイルはリポジトリのルートからの相対パスにする: {key}"
    segments = file.split("/")
    if any(s in ("", ".", "..") for s in segments):
        return f"キーのファイルに空の要素・`.`・`..` がある: {key}"
    for name in names:
        if not name:
            return f"キーの名前の要素が空（`::` の重なり・末尾の `::`）: {key}"
        if NAME_FORBIDDEN_RE.search(name):
            return f"キーの名前に空白・`(`・`)`・`<`・`>` がある（引数の並び・テンプレート引数は書かない）: {key}"
    return None


# ---------------------------------------------------------------------------
# 表の読み取り
# ---------------------------------------------------------------------------

def split_row(line: str) -> list:
    """表の1行をセルに分ける。`\\|` はセルの区切りにせず `|` に戻す。前後の空白は除く。"""
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    cells, buf, i = [], [], 0
    while i < len(s):
        ch = s[i]
        if ch == "\\" and i + 1 < len(s) and s[i + 1] == "|":
            buf.append("|")
            i += 2
            continue
        if ch == "|":
            cells.append("".join(buf).strip())
            buf = []
            i += 1
            continue
        buf.append(ch)
        i += 1
    rest = "".join(buf).strip()
    if rest:
        cells.append(rest)
    return cells


def _unquote_key(cell: str):
    """バッククォートで囲んだキーのセルから中身を返す。囲んでいなければ None。"""
    if len(cell) >= 2 and cell.startswith("`") and cell.endswith("`") and "`" not in cell[1:-1]:
        return cell[1:-1]
    return None


def _valid_date(value: str) -> bool:
    if not DATE_RE.match(value):
        return False
    try:
        datetime.date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _parse_row(cells: list, path_label: str, lineno: int, errors: list):
    """知見の表のデータ行1つを関係（file・line を除く）にする。誤りは errors に足して None を返す。"""
    if len(cells) != len(RELATION_COLUMNS):
        errors.append((path_label, lineno,
                       f"列の数が {len(cells)}（期待: {len(RELATION_COLUMNS)}。セル内の `|` は `\\|`）"))
        return None
    v = dict(zip(RELATION_COLUMNS, cells))
    bad = []
    if not ID_RE.match(v[COL_ID]):
        bad.append(f"ID が `CC-NNN` の形でない: {v[COL_ID]}")
    keys = {}
    for col in (COL_TARGET, COL_COCHANGE):
        key = _unquote_key(v[col])
        if key is None:
            bad.append(f"「{col}」のキーをバッククォートで囲んでいない: {v[col]}")
            continue
        reason = key_error(key)
        if reason:
            bad.append(f"「{col}」: {reason}")
            continue
        keys[col] = key
    if v[COL_KIND] not in KINDS:
        bad.append(f"種類が語彙（{'／'.join(KINDS)}）に無い: {v[COL_KIND]}")
    if v[COL_FOUND_IN] not in FOUND_IN_VALUES:
        bad.append(f"見つけた工程が語彙（{'／'.join(FOUND_IN_VALUES)}）に無い: {v[COL_FOUND_IN]}")
    count = None
    if re.fullmatch(r"[1-9]\d*", v[COL_COUNT]):
        count = int(v[COL_COUNT])
    else:
        bad.append(f"確認した回数が1以上の整数でない: {v[COL_COUNT]}")
    if not _valid_date(v[COL_LAST_CONFIRMED]):
        bad.append(f"最終確認日が YYYY-MM-DD でない: {v[COL_LAST_CONFIRMED]}")
    if bad:
        errors.extend((path_label, lineno, b) for b in bad)
        return None
    return {
        "id": v[COL_ID],
        "target": keys[COL_TARGET],
        "kind": v[COL_KIND],
        "cochange": keys[COL_COCHANGE],
        "reason": v[COL_REASON],
        "found_in": v[COL_FOUND_IN],
        "count": count,
        "source": v[COL_SOURCE],
        "last_confirmed": v[COL_LAST_CONFIRMED],
    }


def _read_file(path: Path, rel: str, errors: list) -> list:
    path_label = str(path)
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as e:
        errors.append((path_label, 0, f"読めない: {e}"))
        return []
    header_idx = None
    for idx, line in enumerate(lines):
        if line.lstrip().startswith("|") and tuple(split_row(line)) == RELATION_COLUMNS:
            header_idx = idx
            break
    if header_idx is None:
        errors.append((path_label, 0, f"知見の表の列の行が無い（列: {' | '.join(RELATION_COLUMNS)}）"))
        return []
    sep = header_idx + 1
    if sep >= len(lines) or not SEPARATOR_RE.match(lines[sep].strip()):
        errors.append((path_label, sep + 1, "列の行の次に区切りの行（`|---|…`）が無い"))
        return []
    relations = []
    idx = sep + 1
    while idx < len(lines) and lines[idx].lstrip().startswith("|"):
        rel_row = _parse_row(split_row(lines[idx]), path_label, idx + 1, errors)
        if rel_row is not None:
            rel_row["file"] = rel
            rel_row["line"] = idx + 1
            relations.append(rel_row)
        idx += 1
    for j in range(idx, len(lines)):
        if lines[j].lstrip().startswith("|"):
            errors.append((path_label, j + 1, "知見の表の外に表の行がある（1ファイル1表。表の行の間に空行を入れない）"))
    for j in range(0, header_idx):
        if lines[j].lstrip().startswith("|"):
            errors.append((path_label, j + 1, "知見の表の前に表の行がある（1ファイル1表）"))
    return relations


def _relation_files(base: Path) -> list:
    files = []
    for path in sorted(base.rglob("*.md")):
        rel_parts = path.relative_to(base).parts
        if any(part.startswith(".") for part in rel_parts):
            continue
        if path.is_file():
            files.append(path)
    return files


def load_relations(know_dir) -> list:
    """`{know_dir}/{COCHANGE_DIR}/` の下の知見の表を読み、関係の一覧を返す（書式の誤りは CochangeFormatError）。"""
    know = Path(know_dir)
    base = know / COCHANGE_DIR
    if not base.is_dir():
        return []
    errors = []
    relations = []
    seen = {}
    for path in _relation_files(base):
        rel = path.relative_to(know).as_posix()
        for r in _read_file(path, rel, errors):
            first = seen.get(r["id"])
            if first is not None:
                errors.append((str(path), r["line"],
                               f"ID {r['id']} が重なる（先: {first['file']} の {first['line']} 行目。ID は repo 全体で一意）"))
                continue
            seen[r["id"]] = r
            relations.append(r)
    if errors:
        raise CochangeFormatError(errors)
    return relations


# ---------------------------------------------------------------------------
# 照合
# ---------------------------------------------------------------------------

def match_relations(relations, fact_target: str, fact_kind: str) -> list:
    """変わる事実（対象のキー・種類）に当てはまる関係を、relations の順で返す。"""
    target = fact_target.strip().strip("`")
    fact_parts = target.split(KEY_SEP)
    matched = []
    for r in relations:
        if r["kind"] != fact_kind:
            continue
        x_parts = r["target"].split(KEY_SEP)
        if len(x_parts) <= len(fact_parts) and fact_parts[:len(x_parts)] == x_parts:
            matched.append(r)
    return matched


# ---------------------------------------------------------------------------
# 出どころ（collect）
# ---------------------------------------------------------------------------

SKILLS_DIR = Path(__file__).resolve().parents[2]
DESIGN_SCRIPTS = SKILLS_DIR / "xddp-06-design" / "scripts"
SPECOUT_SCRIPTS = SKILLS_DIR / "xddp-04-specout" / "scripts"

# 出どころの記号・名前・見つけた工程・出典の {元の文書}
SRC_A, SRC_B, SRC_C, SRC_D = "a", "b", "c", "d"
SOURCE_ORDER = (SRC_A, SRC_B, SRC_C, SRC_D)
SOURCE_NAMES = {SRC_A: "一緒に直す候補", SRC_B: "設計で追加", SRC_C: "テストで発見", SRC_D: "影響仮説"}
SOURCE_FOUND_IN = {SRC_A: FOUND_COCHANGE_CANDIDATE, SRC_B: FOUND_DESIGN, SRC_C: FOUND_TEST, SRC_D: FOUND_HYPOTHESIS}
# 出どころが複数の行で、出典と見つけた工程に使う出どころの優先の順
SOURCE_PRIORITY = (SRC_C, SRC_B, SRC_A, SRC_D)
SOURCE_DOC_A = "CHD §4（一緒に直す候補）"
SOURCE_DOC_B = "CHD §4"
SOURCE_DOC_HYPOTHESIS = "SPO 影響仮説"
SOURCE_ID_FMT = "{repo}-S{n:03d}"
SOURCE_SEP = ", "
# 要約（--digest-out）の出どころごとの行の上限
DIGEST_MAX_ROWS = 30
# 提案の表の「元」の区切り
ORIGIN_SPLIT_RE = re.compile(r"\s*[,、]\s*")

# CHD §4 の行（chd_regression.py elements）の種別のうち、`{変数}.{フィールド}` を書くもの
ELEMENT_KIND_VARIABLE = "変数"

# テスト結果（TRS）の NG。xddp-10-test-run/templates/10_test-results-template.md の「## 3. NG詳細」と一致させる（テストで固定）
TRS_GLOB = "TRS-{cr}-*.md"
TRS_NG_HEADING = "## 3. NG詳細"
TRS_NG_RE = re.compile(r"^###\s+(NG-(\d{3,}))")
TRS_ITEM_COLUMNS = ("項目", "内容")
TRS_ITEM_CONFIRM = "対応確認項目"
TRS_ITEM_CAUSE = "原因分析"
TRS_ITEM_DESIGN_IMPACT = "変更設計書への影響"
TRS_IMPACT_YES = "あり"
# テンプレートの選択肢を書き換えていない値（`あり（{影響箇所}）／なし`）は NG の影響として扱わない
TRS_CHOICE_SEP = "／"
TRS_IMPACT_PLACE_RE = re.compile(r"^あり\s*[（(](.*)[）)]\s*$")


class _InputError(Exception):
    """collect の入力の誤り（終了コード 1）。"""


def _read_json(path: Path, what: str):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as e:
        raise _InputError(f"{path}\t0\t{what}を JSON として読めない: {e}")


def _write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp")
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    os.replace(tmp, path)


def _write_json(path: Path, obj) -> None:
    _write_text(path, json.dumps(obj, ensure_ascii=False, indent=1) + "\n")


def _symbol_key(file: str, symbol: str, element_kind: str, symbol_parts) -> str:
    """CHD §4 の行（変更ファイル・変更シンボル）をキーにする。

    `(…)`・`<…>` を除き `::` で分ける（chd_cochange.symbol_parts）。変数の `{変数}.{フィールド}`（`->` を含む）は `::` に書き換える。
    """
    s = (symbol or "").strip().strip("`").strip()
    if element_kind == ELEMENT_KIND_VARIABLE and KEY_SEP not in s:
        flat = s.replace("->", ".")
        if "." in flat:
            return KEY_SEP.join([file] + [p.strip() for p in flat.split(".") if p.strip()])
    parts = symbol_parts(s)
    return KEY_SEP.join([file] + parts) if parts else file


def _is_variable_field(element: dict) -> bool:
    sym = (element.get("symbol") or "").strip().strip("`")
    return element.get("kind") == ELEMENT_KIND_VARIABLE and KEY_SEP not in sym and "." in sym.replace("->", ".")


def _source_a(cands: dict, status: dict, elements: list, cc) -> tuple:
    """(a) の行と、処理が §4 の候補の一覧。"""
    origin_items = {}
    for o in cands.get("origins") or []:
        if isinstance(o, dict):
            origin_items.setdefault(o.get("symbol"), []).append(o)
    elements_by_symbol = {}
    for el in elements:
        elements_by_symbol.setdefault(el.get("symbol"), []).append(el)
    rows, mapped = [], []
    for c in cands.get("candidates") or []:
        if not isinstance(c, dict) or status.get(c.get("key")) != cc.STATUS_S4:
            continue
        mapped.append(c)
        y = c["key"]
        for sym in c.get("origins") or []:
            items = origin_items.get(sym) or [{}]
            els = elements_by_symbol.get(sym) or []
            xs = []
            for el in els:
                for o in items:
                    if _is_variable_field(el):
                        var = el["symbol"].strip().strip("`").replace("->", ".").split(".")[0].strip()
                        field = o.get("field") or el["symbol"].replace("->", ".").split(".", 1)[1].strip()
                        x = KEY_SEP.join([el["file"], var, field])
                    elif o.get("type"):
                        x = f"{el['file']}{KEY_SEP}{o['type']}"
                    else:
                        x = _symbol_key(el["file"], sym, el.get("kind"), cc.symbol_parts)
                    if x not in xs:
                        xs.append(x)
            evidence = {"source": SRC_A, "candidate": y, "candidate_kind": c.get("kind"), "origin_symbol": sym,
                        "batch_name": c.get("batch_name"), "batch_file": c.get("batch_file"),
                        "tags": c.get("tags") or [], "path": c.get("path"), "x_unresolved": not els}
            for x in xs or [""]:
                rows.append({"sources": [SRC_A], "x": x, "x_candidates": [], "kind": KIND_DATA, "y": y,
                             "evidence": [dict(evidence)]})
    return rows, mapped


def _source_b(elements: list, ledger_files: set, related_files: set, mapped: list, type_names: set, cc) -> list:
    """(b) の行。同じ一緒に直すもの（§4 の行のキー）は1行にまとめる。"""
    keys = [_symbol_key(el["file"], el["symbol"], el.get("kind"), cc.symbol_parts) for el in elements]
    by_y, order = {}, []
    for el, y in zip(elements, keys):
        if el["file"] in ledger_files or el["file"] in related_files:
            continue
        if any(cc.s4_matches(c, el, type_names) for c in mapped):
            continue
        xs = [k for other, k in zip(elements, keys) if other is not el and other.get("sp") == el.get("sp") and k != y]
        ev = {"source": SRC_B, "sp": el.get("sp"), "batch_name": el.get("batch_name"), "file": el["file"],
              "symbol": el.get("symbol"), "element_kind": el.get("kind"), "change": el.get("change")}
        row = by_y.get(y)
        if row is None:
            row = {"sources": [SRC_B], "x": "", "x_candidates": [], "kind": "", "y": y, "evidence": []}
            by_y[y] = row
            order.append(y)
        row["evidence"].append(ev)
        for x in xs:
            if x not in row["x_candidates"]:
                row["x_candidates"].append(x)
    return [by_y[y] for y in order]


def parse_trs_ngs(path: Path) -> list:
    """TRS の「## 3. NG詳細」の NG を [{ng, number, items}] で返す（読めなければ _InputError）。"""
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as e:
        raise _InputError(f"{path}\t0\tテスト結果を読めない: {e}")
    out, in_section, cur = [], False, None
    for ln in lines:
        s = ln.strip()
        if s.startswith("## "):
            in_section = s == TRS_NG_HEADING
            cur = None
            continue
        if not in_section:
            continue
        m = TRS_NG_RE.match(s)
        if m:
            cur = {"ng": m.group(1), "number": int(m.group(2)), "items": {}}
            out.append(cur)
            continue
        if s.startswith("#"):
            cur = None
            continue
        if cur is not None and s.startswith("|") and not SEPARATOR_RE.match(s):
            cells = split_row(s)
            if len(cells) >= 2 and tuple(cells[:2]) != TRS_ITEM_COLUMNS:
                cur["items"].setdefault(cells[0], cells[1])
    return out


def _run_no(stem: str, cr: str):
    rest = stem[len(f"TRS-{cr}-"):] if stem.startswith(f"TRS-{cr}-") else ""
    return int(rest) if rest.isdigit() else None


def _source_c(trs_files: list, cr: str) -> list:
    rows = []
    for path in trs_files:
        stem = path.stem
        for ng in parse_trs_ngs(path):
            impact = ng["items"].get(TRS_ITEM_DESIGN_IMPACT, "")
            if not impact.startswith(TRS_IMPACT_YES) or TRS_CHOICE_SEP in impact:
                continue
            m = TRS_IMPACT_PLACE_RE.match(impact)
            ev = {"source": SRC_C, "trs": stem, "run_no": _run_no(stem, cr), "ng": ng["ng"], "ng_number": ng["number"],
                  "trs_file": str(path), "confirm": ng["items"].get(TRS_ITEM_CONFIRM, ""),
                  "cause": ng["items"].get(TRS_ITEM_CAUSE, ""), "impact_place": m.group(1).strip() if m else ""}
            rows.append({"sources": [SRC_C], "x": "", "x_candidates": [], "kind": "", "y": "", "evidence": [ev]})
    return rows


def _source_d(hyp: dict, elements: list, relations: list, related_word: str, cc) -> tuple:
    """(d) の行と再確認の一覧。"""
    facts = {f["id"]: f for f in hyp["facts"]}
    el_keys = {_symbol_key(el["file"], el["symbol"], el.get("kind"), cc.symbol_parts) for el in elements}
    el_files = {el["file"] for el in elements}
    by_id = {r["id"]: r for r in relations}
    rows, reconfirm = [], []
    for h in hyp["hypotheses"]:
        if h["verdict"] != related_word or h["user_is_dir"] or h["user_is_rest"] or not h["user"]:
            continue
        ufile, unames = split_key(h["user"])
        if not (h["user"] in el_keys or (not unames and ufile in el_files)):
            continue
        f = facts.get(h["fact_id"])
        if f is None:
            continue
        if h["cc_ids"]:
            for cc_id in h["cc_ids"]:
                rel = by_id.get(cc_id)
                state = ("missing" if rel is None else
                         "ok" if _reconfirm_matches(rel, f["target"], f["kind"], h["user"]) else "mismatch")
                reconfirm.append({"cc_id": cc_id, "hypothesis_id": h["id"], "fact_id": f["id"],
                                  "fact_target": f["target"], "fact_kind": f["kind"], "user": h["user"],
                                  "state_at_collect": state})
            continue
        ev = {"source": SRC_D, "hypothesis_id": h["id"], "fact_id": f["id"], "statement": h["statement"],
              "origin_text": h["origin_text"], "evidence": h["evidence"], "fact_content": f.get("content", "")}
        rows.append({"sources": [SRC_D], "x": f["target"], "x_candidates": [], "kind": f["kind"], "y": h["user"],
                     "evidence": [ev]})
    return rows, reconfirm


def _reconfirm_matches(rel: dict, fact_target: str, fact_kind: str, user: str) -> bool:
    return bool(match_relations([rel], fact_target, fact_kind)) and rel["cochange"] == user


def merge_sources(rows: list, repo: str) -> list:
    """同じ（X, 種類, Y）の行を1行にまとめ、番号 `{repo}-S{NNN}` を振る（X・種類・Y のどれかが空の行はまとめない）。"""
    merged, index = [], {}
    for r in rows:
        key = (r["x"], r["kind"], r["y"]) if r["x"] and r["kind"] and r["y"] else None
        if key is not None and key in index:
            m = index[key]
            m["sources"] += [s for s in r["sources"] if s not in m["sources"]]
            m["evidence"] += r["evidence"]
            m["x_candidates"] += [x for x in r["x_candidates"] if x not in m["x_candidates"]]
            continue
        merged.append(r)
        if key is not None:
            index[key] = r
    out = []
    for n, r in enumerate(merged, 1):
        r["sources"].sort(key=SOURCE_ORDER.index)
        out.append({"id": SOURCE_ID_FMT.format(repo=repo, n=n), **r})
    return out


def _cell(text) -> str:
    return str(text if text is not None else "").replace("|", "\\|").replace("\n", " ")


def _evidence_text(ev: dict) -> str:
    s = ev["source"]
    if s == SRC_A:
        x = "（起点の変更ファイルを引けない）" if ev.get("x_unresolved") else ""
        return (f"(a) 候補 `{ev['candidate']}`（{ev.get('candidate_kind') or ''}）・起点 {ev['origin_symbol']}{x}・"
                f"バッチ {ev.get('batch_file') or ev.get('batch_name') or ''}・{'・'.join(ev.get('tags') or [])}")
    if s == SRC_B:
        return (f"(b) {ev.get('sp')}・{ev.get('batch_name')}・{ev.get('symbol')}（{ev.get('element_kind')}・"
                f"{ev.get('change')}）")
    if s == SRC_C:
        return (f"(c) {ev['trs']} / {ev['ng']}・対応確認項目 {ev.get('confirm')}・原因分析 {ev.get('cause')}・"
                f"影響箇所 {ev.get('impact_place')}・{ev.get('trs_file')}")
    return f"(d) {ev['hypothesis_id']}（{ev['fact_id']}）・{ev.get('statement')}・根拠 {ev.get('evidence')}"


def render_digest(cr: str, repo: str, data: dict, out_json: str) -> str:
    rows = data["sources"]
    lines = [f"# 一緒に直す箇所の出どころ — {cr} / {repo}", "",
             f"> `cochange_knowledge.py collect` が書く。全量は `{out_json}`。各番号について提案の表に「登録する」か"
             "「登録しない」を書く（「元」に番号。まとめた行は複数の番号）。再確認は提案の表に書かない（upsert が更新する）。", ""]
    counts = "・".join(f"({s}) {SOURCE_NAMES[s]} {data['counts'][s]}" for s in SOURCE_ORDER)
    lines.append(f"- 件数: {counts}・再確認 {len(data['reconfirm'])}")
    for sk in data["skipped_sources"]:
        lines.append(f"- 行わなかった出どころ: ({sk['source']}) {sk['name']}（{sk['reason']}）")
    for s in SOURCE_ORDER:
        group = [r for r in rows if r["sources"][0] == s]
        lines += ["", f"## ({s}) {SOURCE_NAMES[s]}", ""]
        if not group:
            lines.append("なし")
            continue
        lines += ["| 番号 | 元の出どころ | 変えるもの | 種類 | 一緒に直すもの | 根拠 |", "|---|---|---|---|---|---|"]
        for r in group[:DIGEST_MAX_ROWS]:
            if r["x"]:
                x = f"`{r['x']}`"
            elif r["x_candidates"]:
                x = "（候補: " + "、".join(f"`{k}`" for k in r["x_candidates"]) + "）"
            else:
                x = "（未定）"
            y = f"`{r['y']}`" if r["y"] else "（未定）"
            ev = "<br>".join(_cell(_evidence_text(e)) for e in r["evidence"])
            lines.append(f"| {r['id']} | {'・'.join(r['sources'])} | {_cell(x)} | {r['kind'] or '（未定）'} | "
                         f"{_cell(y)} | {ev} |")
        if len(group) > DIGEST_MAX_ROWS:
            lines.append(f"\n（ほか {len(group) - DIGEST_MAX_ROWS} 行。全量は `{out_json}` の sources）")
    lines += ["", "## 再確認（由来が 知見 CC-NNN の影響仮説）", "", f"- 件数: {len(data['reconfirm'])}（提案の表に書かない）", ""]
    return "\n".join(lines)


def _skip(skipped: list, source: str, reason: str) -> None:
    skipped.append({"source": source, "name": SOURCE_NAMES[source], "reason": reason})


def collect(args) -> dict:
    """collect の本体。入力の誤りは _InputError。"""
    sys.path.insert(0, str(DESIGN_SCRIPTS))
    try:
        import chd_cochange as cc
    except ImportError as e:
        raise _InputError(f"{DESIGN_SCRIPTS / 'chd_cochange.py'}\t0\t読み込めない（setup.sh を実行する）: {e}")

    doc = _read_json(Path(args.elements_file), "CHD §4 の行（--elements-file）")
    if not isinstance(doc, dict) or not isinstance(doc.get("elements"), list):
        raise _InputError(f"{args.elements_file}\t0\t--elements-file に elements の一覧が無い")
    elements = [e for e in doc["elements"] if isinstance(e, dict) and e.get("repo") == args.repo
                and isinstance(e.get("file"), str) and isinstance(e.get("symbol"), str)]
    try:
        relations = load_relations(args.know_dir)
    except CochangeFormatError as e:
        raise _InputError(str(e))

    skipped = []
    # (d) の読み取り（(b) の除外にも使う）
    hyp, ih = None, None
    if args.hypotheses and Path(args.hypotheses).is_file():
        try:
            import impact_hypotheses as ih
        except ImportError as e:
            _skip(skipped, SRC_D, f"impact_hypotheses.py を読み込めない: {e}")
            ih = None
        if ih is not None:
            try:
                hyp = ih.load_hypotheses(args.hypotheses)
            except ih.HypothesesFormatError as e:
                raise _InputError(str(e))
    else:
        _skip(skipped, SRC_D, "影響仮説のファイルが無い")

    # (a)
    rows_a, mapped, type_names = [], [], set()
    cand_path = Path(args.cochange_candidates) if args.cochange_candidates else None
    status_path = Path(args.cochange_status) if args.cochange_status else None
    if cand_path and cand_path.is_file() and status_path and status_path.is_file():
        cands = _read_json(cand_path, "一緒に直す候補")
        status = _read_json(status_path, "一緒に直す候補の処理の結果")
        if not isinstance(cands, dict) or not isinstance(status, dict):
            raise _InputError(f"{cand_path}\t0\t一緒に直す候補・処理の結果が JSON のオブジェクトでない")
        type_names = set(cands.get("type_names") or [])
        rows_a, mapped = _source_a(cands, status, elements, cc)
    else:
        _skip(skipped, SRC_A, "一緒に直す候補（cochange-candidates.json と処理の結果）が無い")

    # (b)
    rows_b = []
    if args.ledger and Path(args.ledger).is_file():
        sys.path.insert(0, str(SPECOUT_SCRIPTS))
        try:
            import specout_bfs
        except ImportError as e:
            raise _InputError(f"{SPECOUT_SCRIPTS / 'specout_bfs.py'}\t0\t読み込めない（setup.sh を実行する）: {e}")
        try:
            ledger = specout_bfs._parse_ledger(args.ledger)
        except SystemExit:
            raise _InputError(f"{args.ledger}\t0\t工程4a の台帳を読めない（理由は上の行）")
        related_files = set()
        if hyp is not None:
            for h in hyp["hypotheses"]:
                if h["verdict"] == ih.VERDICT_RELATED and h["user"] and not h["user_is_dir"] and not h["user_is_rest"]:
                    related_files.add(split_key(h["user"])[0])
        rows_b = _source_b(elements, {e["file"] for e in ledger}, related_files, mapped, type_names, cc)
    else:
        _skip(skipped, SRC_B, "工程4a の台帳が無い")

    # (c)
    rows_c = []
    trs_files = []
    if args.trs_dir and Path(args.trs_dir).is_dir():
        trs_files = sorted(Path(args.trs_dir).glob(TRS_GLOB.format(cr=args.cr)),
                           key=lambda p: (_run_no(p.stem, args.cr) is None, _run_no(p.stem, args.cr) or 0, p.name))
    if trs_files:
        rows_c = _source_c(trs_files, args.cr)
    else:
        _skip(skipped, SRC_C, "テスト結果（TRS）が無い")

    # (d)
    rows_d, reconfirm = [], []
    if hyp is not None:
        rows_d, reconfirm = _source_d(hyp, elements, relations, ih.VERDICT_RELATED, cc)

    sources = merge_sources(rows_a + rows_b + rows_c + rows_d, args.repo)
    counts = {s: sum(1 for r in sources if s in r["sources"]) for s in SOURCE_ORDER}
    return {"cr": args.cr, "repo": args.repo, "counts": counts, "sources": sources, "reconfirm": reconfirm,
            "skipped_sources": skipped}


def cmd_collect(args) -> int:
    try:
        data = collect(args)
    except _InputError as e:
        print(str(e), file=sys.stderr)
        return 1
    _write_json(Path(args.out_json), data)
    _write_text(Path(args.digest_out), render_digest(args.cr, args.repo, data, args.out_json))
    print(json.dumps({"ok": True, "counts": data["counts"], "reconfirm_count": len(data["reconfirm"]),
                      "skipped_sources": data["skipped_sources"], "out_json": args.out_json,
                      "digest_out": args.digest_out}, ensure_ascii=False))
    return 0


# ---------------------------------------------------------------------------
# 提案の表（init-proposals・upsert）
# ---------------------------------------------------------------------------

def proposals_header(cr: str) -> str:
    return "\n".join([PROPOSALS_TITLE.format(cr=cr), "", *PROPOSALS_NOTICE, "",
                      "| " + " | ".join(PROPOSAL_COLUMNS) + " |", "|" + "---|" * len(PROPOSAL_COLUMNS), ""])


def cmd_init_proposals(args) -> int:
    try:
        _write_text(Path(args.out), proposals_header(args.cr))
    except OSError as e:
        print(f"{args.out}\t0\t書けない: {e}", file=sys.stderr)
        return 1
    print(json.dumps({"ok": True, "out": args.out}, ensure_ascii=False))
    return 0


def _proposal_key(cell: str):
    s = cell.strip()
    if s.startswith("`") or s.endswith("`"):
        return _unquote_key(s)
    return s


def read_proposals(path: Path, repo: str, manual: bool, source_ids) -> tuple:
    """提案の表の `repo` の行を読む。(行の一覧, 誤りの一覧〔(ファイル, 行番号, 理由)〕, 元に書かれた番号の集合)。

    元に書かれた番号は、書式の誤りのある行の分も含む（提案の漏れの判定に使う）。"""
    label = str(path)
    lines = path.read_text(encoding="utf-8").splitlines()
    errors, rows, named = [], [], set()
    header_idx = None
    for idx, line in enumerate(lines):
        if line.lstrip().startswith("|") and tuple(split_row(line)) == PROPOSAL_COLUMNS:
            header_idx = idx
            break
    if header_idx is None:
        return [], [(label, 0, f"提案の表の列の行が無い（列: {' | '.join(PROPOSAL_COLUMNS)}。表の頭を変えない）")], named
    sep = header_idx + 1
    if sep >= len(lines) or not SEPARATOR_RE.match(lines[sep].strip()):
        return [], [(label, sep + 1, "列の行の次に区切りの行（`|---|…`）が無い")], named
    idx = sep + 1
    while idx < len(lines) and lines[idx].lstrip().startswith("|"):
        lineno = idx + 1
        cells = split_row(lines[idx])
        idx += 1
        if len(cells) != len(PROPOSAL_COLUMNS):
            errors.append((label, lineno, f"列の数が {len(cells)}（期待: {len(PROPOSAL_COLUMNS)}。セル内の `|` は `\\|`）"))
            continue
        v = dict(zip(PROPOSAL_COLUMNS, cells))
        if v[COL_REPO] != repo:
            continue
        bad = []
        origin_ids = [o for o in ORIGIN_SPLIT_RE.split(v[COL_ORIGIN]) if o]
        named.update(origin_ids)
        if not origin_ids:
            bad.append("元が空")
        elif source_ids is not None:
            unknown = [o for o in origin_ids if o not in source_ids]
            if unknown:
                bad.append(f"元の番号が出どころ（--sources-json）に無い: {', '.join(unknown)}")
        decision = v[COL_DECISION]
        if decision not in DECISIONS:
            bad.append(f"判断が {'／'.join(DECISIONS)} でない: {decision}")
        x = y = None
        if decision == DECISION_REGISTER:
            for col in (COL_TARGET, COL_COCHANGE):
                key = _proposal_key(v[col])
                reason = "キーのバッククォートが対になっていない" if key is None else key_error(key)
                if reason:
                    bad.append(f"「{col}」: {reason}")
                elif col == COL_TARGET:
                    x = key
                else:
                    y = key
            if v[COL_KIND] not in KINDS:
                bad.append(f"種類が語彙（{'／'.join(KINDS)}）に無い: {v[COL_KIND]}")
            if not v[COL_REASON]:
                bad.append("登録する行の理由が空")
        elif decision == DECISION_SKIP and not v[COL_SKIP_REASON]:
            bad.append("登録しない行の「登録しない理由」が空")
        if manual:
            if not v[COL_SOURCE]:
                bad.append("手での登録（--manual）で出典が空")
            if v[COL_FOUND_IN] != FOUND_MANUAL:
                bad.append(f"手での登録（--manual）の見つけた工程は `{FOUND_MANUAL}`: {v[COL_FOUND_IN] or '空'}")
        else:
            if v[COL_SOURCE]:
                bad.append(f"CR の経路では出典を空にする（スクリプトが「元」から決める）: {v[COL_SOURCE]}")
            if v[COL_FOUND_IN]:
                bad.append(f"CR の経路では見つけた工程を空にする（スクリプトが「元」から決める）: {v[COL_FOUND_IN]}")
        if bad:
            errors.extend((label, lineno, b) for b in bad)
            continue
        rows.append({"origins": origin_ids, "decision": decision, "x": x, "kind": v[COL_KIND], "y": y,
                     "reason": v[COL_REASON], "source": v[COL_SOURCE], "line": lineno})
    return rows, errors, named


def _render_relation(r: dict) -> str:
    return (f"| {r['id']} | `{r['target']}` | {r['kind']} | `{r['cochange']}` | {_cell(r['reason'])} | "
            f"{r['found_in']} | {r['count']} | {_cell(r['source'])} | {r['last_confirmed']} |")


def _knowledge_skeleton(repo: str, module: str) -> list:
    return [KNOWLEDGE_TITLE.format(repo=repo, module=module), "", *KNOWLEDGE_NOTICE, "",
            "| " + " | ".join(RELATION_COLUMNS) + " |", "|" + "---|" * len(RELATION_COLUMNS)]


def _has_source(cell: str, value: str, prefix: bool) -> bool:
    hay = SOURCE_SEP + cell
    needle = SOURCE_SEP + value
    if prefix:
        return needle in hay
    return needle + SOURCE_SEP in hay + SOURCE_SEP


def _confirm(rel: dict, source: str, prefix_of_cr, today: str) -> bool:
    """同じ関係に出典を足す。足したら True（既に同じ CR・同じ出典があれば何も変えず False）。"""
    if prefix_of_cr is not None:
        if _has_source(rel["source"], prefix_of_cr, prefix=True):
            return False
    elif _has_source(rel["source"], source, prefix=False):
        return False
    rel["source"] = f"{rel['source']}{SOURCE_SEP}{source}" if rel["source"] else source
    rel["count"] += 1
    rel["last_confirmed"] = today
    rel["_dirty"] = True
    return True


def _choose_source(origin_ids: list, sources_by_id: dict) -> tuple:
    """出どころが複数の行の (見つけた工程, {元の文書})。優先の順 (c)→(b)→(a)→(d)。"""
    kinds, evidence = set(), []
    for oid in origin_ids:
        kinds.update(sources_by_id[oid].get("sources") or [])
        evidence += sources_by_id[oid].get("evidence") or []
    chosen = next(s for s in SOURCE_PRIORITY if s in kinds)
    if chosen == SRC_C:
        cs = [e for e in evidence if e.get("source") == SRC_C]
        e = min(cs, key=lambda e: (e.get("run_no") is None, e.get("run_no") or 0, e.get("ng_number") or 0,
                                   e.get("trs") or ""))
        doc = f"{e['trs']} / {e['ng']}"
    elif chosen == SRC_B:
        doc = SOURCE_DOC_B
    elif chosen == SRC_A:
        doc = SOURCE_DOC_A
    else:
        doc = SOURCE_DOC_HYPOTHESIS
    return SOURCE_FOUND_IN[chosen], doc


def _usage(msg: str) -> int:
    print(msg, file=sys.stderr)
    return 2


def cmd_upsert(args) -> int:
    proposals = Path(args.proposals)
    if not proposals.is_file():
        return _usage(f"--proposals のファイルが無い: {proposals}")
    if not Path(args.repo_root).is_dir() and not (Path(args.workspace_root) / args.repo_root).is_dir():
        return _usage(f"--repo-root のディレクトリが無い: {args.repo_root}")
    if not _valid_date(args.today):
        return _usage(f"--today が YYYY-MM-DD でない: {args.today}")
    if args.manual and args.sources_json:
        return _usage("--manual と --sources-json は一緒に使わない（手での登録は出どころを持たない）")
    if not args.manual and not args.sources_json:
        return _usage("CR の経路では --sources-json が要る（手での登録は --manual）")
    sources_by_id, reconfirm = {}, []
    if args.sources_json:
        sp = Path(args.sources_json)
        if not sp.is_file():
            return _usage(f"--sources-json のファイルが無い: {sp}")
        try:
            data = json.loads(sp.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, ValueError) as e:
            return _usage(f"--sources-json を JSON として読めない: {sp}（{e}）")
        if not isinstance(data, dict) or data.get("repo") != args.repo or not isinstance(data.get("sources"), list):
            return _usage(f"--sources-json が repo {args.repo} の collect の出力でない: {sp}")
        sources_by_id = {s["id"]: s for s in data["sources"] if isinstance(s, dict) and "id" in s}
        reconfirm = [r for r in data.get("reconfirm") or [] if isinstance(r, dict)]

    rows, errors, named = read_proposals(proposals, args.repo, args.manual,
                                  set(sources_by_id) if args.sources_json else None)
    try:
        relations = load_relations(args.know_dir)
    except CochangeFormatError as e:
        errors += e.errors
    missing = []
    if args.sources_json:
        missing = [sid for sid in sources_by_id if sid not in named]
    if errors:
        for f, n, r in errors:
            print(f"{f}\t{n}\t{r}", file=sys.stderr)
        print(json.dumps({"ok": False, "missing_sources": missing}, ensure_ascii=False))
        return 1
    if missing:
        print(json.dumps({"ok": False, "missing_sources": missing}, ensure_ascii=False))
        return 3
    if args.check_only:
        print(json.dumps({"ok": True, "check_only": True, "missing_sources": []}, ensure_ascii=False))
        return 0

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import knowledge_place as kp

    know = Path(args.know_dir)
    by_key = {}
    for r in relations:
        by_key.setdefault((r["target"], r["kind"], r["cochange"]), r)
    by_id = {r["id"]: r for r in relations}
    next_no = max([int(ID_RE.match(r["id"]).group(1)) for r in relations] or [0]) + 1
    cr_prefix = None if args.manual else f"{args.cr} / "
    added = updated = unchanged = not_registered = 0
    new_rels, warnings = [], []
    for row in rows:
        if row["decision"] == DECISION_SKIP:
            not_registered += 1
            continue
        if args.manual:
            found, source = FOUND_MANUAL, row["source"]
        else:
            found, doc = _choose_source(row["origins"], sources_by_id)
            source = f"{cr_prefix}{doc}"
        key = (row["x"], row["kind"], row["y"])
        rel = by_key.get(key)
        if rel is not None:
            if _confirm(rel, source, cr_prefix, args.today):
                updated += 1
            else:
                unchanged += 1
            continue
        xfile = split_key(row["x"])[0]
        placed = kp.place_entries([{"id": row["x"], "targets": ["./" + xfile], "fallback": kp.GENERAL_PLACE}],
                                  args.repo_root, args.workspace_root)[0]
        module = placed["module"]
        target = placed["targets"][0]
        if target.get("status") != "placed":
            warnings.append(f"{row['x']}: 変えるもののファイルの所在ディレクトリがリポジトリに無い"
                            f"（{target.get('status')}）。{COCHANGE_DIR}/{module}.md に書いた")
        elif placed["reserved_collision"]:
            warnings.append(f"{row['x']}: 置き場所が予約名と重なる（reserved_collision）。{COCHANGE_DIR}/{module}.md に書いた")
        rel = {"id": f"{ID_PREFIX}{next_no:03d}", "target": row["x"], "kind": row["kind"], "cochange": row["y"],
               "reason": row["reason"], "found_in": found, "count": 1, "source": source,
               "last_confirmed": args.today, "file": f"{COCHANGE_DIR}/{module}.md", "line": None,
               "_new": True, "_module": module}
        next_no += 1
        by_key[key] = rel
        by_id[rel["id"]] = rel
        new_rels.append(rel)
        added += 1

    reconfirmed, reconfirm_missing, reconfirm_mismatch = [], [], []
    for item in reconfirm:
        cc_id = item.get("cc_id")
        rel = by_id.get(cc_id)
        ref = {"cc_id": cc_id, "hypothesis_id": item.get("hypothesis_id")}
        if rel is None:
            reconfirm_missing.append(ref)
            continue
        if not _reconfirm_matches(rel, item.get("fact_target") or "", item.get("fact_kind") or "",
                                  item.get("user") or ""):
            reconfirm_mismatch.append(ref)
            continue
        _confirm(rel, f"{cr_prefix}{SOURCE_DOC_HYPOTHESIS}", cr_prefix, args.today)
        if cc_id not in reconfirmed:
            reconfirmed.append(cc_id)

    files = _write_knowledge(know, args.repo, relations + new_rels)
    print(json.dumps({"ok": True, "added": added, "updated": updated, "unchanged": unchanged,
                      "reconfirmed": len(reconfirmed), "reconfirm_missing": reconfirm_missing,
                      "reconfirm_mismatch": reconfirm_mismatch, "not_registered": not_registered,
                      "files": files, "warnings": warnings}, ensure_ascii=False))
    return 0


def _write_knowledge(know: Path, repo: str, relations: list) -> list:
    """変わった関係・足した関係を知見のファイルに書き、書いたファイル（know からの相対パス）を返す。"""
    groups = {}
    for r in relations:
        if r.get("_dirty") or r.get("_new"):
            groups.setdefault(r["file"], []).append(r)
    written = []
    for rel_path in sorted(groups):
        path = know / rel_path
        rs = groups[rel_path]
        if path.is_file():
            lines = path.read_text(encoding="utf-8").splitlines()
        else:
            module = rel_path[len(COCHANGE_DIR) + 1:-len(".md")]
            lines = _knowledge_skeleton(repo, module)
        for r in rs:
            if not r.get("_new"):
                lines[r["line"] - 1] = _render_relation(r)
        new = [_render_relation(r) for r in rs if r.get("_new")]
        if new:
            header_idx = next(i for i, ln in enumerate(lines)
                              if ln.lstrip().startswith("|") and tuple(split_row(ln)) == RELATION_COLUMNS)
            end = header_idx + 2
            while end < len(lines) and lines[end].lstrip().startswith("|"):
                end += 1
            lines[end:end] = new
        _write_text(path, "\n".join(lines) + "\n")
        written.append(rel_path)
    return written


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

class _Parser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        print(f"{self.prog}: error: {message}", file=sys.stderr)
        sys.exit(2)


def build_parser() -> argparse.ArgumentParser:
    parser = _Parser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True, parser_class=_Parser)

    p = sub.add_parser("init-proposals", help="提案の表の頭だけのファイルを書く")
    p.add_argument("--cr", required=True)
    p.add_argument("--out", required=True)
    p.set_defaults(func=cmd_init_proposals)

    p = sub.add_parser("collect", help="CR の出どころ (a)〜(d) と再確認を集める")
    p.add_argument("--cr", required=True)
    p.add_argument("--repo", required=True)
    p.add_argument("--elements-file", required=True)
    p.add_argument("--ledger")
    p.add_argument("--hypotheses")
    p.add_argument("--cochange-candidates")
    p.add_argument("--cochange-status")
    p.add_argument("--trs-dir")
    p.add_argument("--know-dir", required=True)
    p.add_argument("--out-json", required=True)
    p.add_argument("--digest-out", required=True)
    p.set_defaults(func=cmd_collect)

    p = sub.add_parser("upsert", help="提案の表を検査し、知見のファイルに書く")
    p.add_argument("--proposals", required=True)
    p.add_argument("--know-dir", required=True)
    p.add_argument("--repo", required=True)
    p.add_argument("--cr", required=True)
    p.add_argument("--today", required=True)
    p.add_argument("--repo-root", required=True)
    p.add_argument("--workspace-root", required=True)
    p.add_argument("--sources-json")
    p.add_argument("--manual", action="store_true")
    p.add_argument("--check-only", action="store_true")
    p.set_defaults(func=cmd_upsert)
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(sys.argv[1:] if argv is None else list(argv))
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
