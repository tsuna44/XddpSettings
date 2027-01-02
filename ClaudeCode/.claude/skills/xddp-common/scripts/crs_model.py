"""
crs_model.py — CRS（変更要求仕様書）Markdown 共通パーサ

CRS の「## 2.」を読む唯一の実装。Excel・ビューア・CRS 構造チェック（`artifact_lint.py`）・工程5・6 の
SP-ID の照合・未決の確認・CRS の変更の派生（`crs_*_refs.py`）が、これで同じ UR・SR・SP を見る。

  read_usdm(lines)      「## 2.」を読んで UsdmDoc を返す。崩れた CRS でも例外を投げない
  crs_ids(lines)        UR・SR・SP の ID と CR プレフィクスを欠く ID の一覧
  crs_sp_ids(lines)     SP の ID の一覧
  parse_crs_md(path)    「## 2.」の木と、未決事項・付記・変更履歴の表。親の無い UR・SR・SP があれば ValueError
  read_tables(lines)    未決事項・付記・変更履歴の表だけ。親の無い UR・SR・SP があっても読む
  classify_status(s)・COUNTED_CLASSES・is_real_pending_row(row)
                        未決として数える項目・行の判定（`crs_open_items.py` の件数と `artifact_lint.py` の L16 が共有する）

読み方の約束:
  1. 範囲は最初の `## 2.` の見出しから次の `## ` まで（見出しの文字は見ない）。`## 2.` が無ければ全文
  2. CR プレフィクスの無い ID（cr_missing）だけは、範囲の外も含めて全文から探す
  3. UR・SR の見出しは、タイトルが無くても、`#` の後の空白が2つ以上でも読む
  4. 要素の項目（`- **X：**`）は、次の SP の行（CR プレフィクスの無いものを含む）・見出し・仕様グループの太字行・
     水平線の手前までをその要素のものとする。その後の項目は、どの要素にも入れない
  5. 項目名の前後の空白は除く。値は1行目だけを読む
  6. UR・SR・SP は行の範囲（start・end。約束4 の範囲）を持つ。カテゴリ・要求グループ・仕様グループは見出しの行（start）を持つ
  7. UR に属さない SR・SP、カテゴリに属さない UR は、一覧に入れたうえで orphans に載せる（いちばん上の要素だけ）
  8. UR の ID の無い H4 は orphans に no_id として載せる（カテゴリに属さなくても1件だけ。下の SR・SP は載せない）

Expected CRS Markdown structure (USDM Canonical heading system — H1〜H6 のみ使用):
  ## 2. 要求と仕様（USDM）
    ### ＜カテゴリ名＞                          (H3。機能要求／非機能要求)
      #### {CR}-UR-xxx タイトル                (H4。形式 B: CR 名前空間先頭)
        ##### ＜要求グループ名＞                (H5)
          - **分割軸：** ...                    (要求グループ見出し直後の子リスト)
          ###### {CR}-SR-xxx-yyy タイトル      (H6)
            **＜仕様グループ名＞**              (太字行)
            - **{CR}-SP-xxx-yyy.zzz**: タイトル (リスト項目。属性は2スペース子リスト)
              - **Before：** ...
              - **After：** ...
              - **懸念・検討事項：** ...
  ## 5. 未決事項          (Markdown table)
  ## 6. 気づき・提案メモ  (Markdown table)
  ## 付記A. スコープ外事項              (Markdown table, optional)
  ## 付記B. 前提条件・実装参考情報      (Markdown table, optional)
  ## 付記C. 関連する既存処理            (Markdown table, optional)
  ## 7. 変更履歴          (Markdown table)

1階層パターン（`03_change-req-spec-template.md`「階層パターンの使い分け」）では要求グループ（H5）・
SR（H6）を省略し、UR の直後に仕様グループ・SP が続く。この場合 SP は `URItem.direct_sp_list` に
格納される（`URItem.sr_list` には現れない）。
"""

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional


class CrsStructureError(ValueError):
    """親の無い UR・SR・SP がある（parse_crs_md が投げる）。メッセージに全件と直し方を書く。"""


@dataclass
class SPItem:
    sp_id: str
    title: str
    status: str = ""
    before: str = ""
    after: str = ""
    spec: str = ""  # DEVELOPMENT_MODE=new の単一「仕様：」記述（Before/After と排他）
    reason: str = ""
    biko: str = ""
    kenen: str = ""
    spec_group: str = ""  # 直近の仕様グループ名（太字行）
    spec_group_idx: Optional[int] = None  # 属する UsdmDoc.spec_groups の添字
    start: int = 0  # 行の範囲 [start, end)。read_usdm に渡した lines の添字
    end: int = 0


@dataclass
class SRItem:
    sr_id: str
    title: str
    status: str = ""
    reason: str = ""
    explanation: str = ""
    kenen: str = ""  # SR の懸念・検討事項
    req_group: str = ""  # 直近の要求グループ名（H5）
    axis: str = ""  # 要求グループの分割軸
    sp_list: List[SPItem] = field(default_factory=list)
    group_idx: Optional[int] = None  # 属する UsdmDoc.req_groups の添字
    start: int = 0
    end: int = 0


@dataclass
class URItem:
    ur_id: str
    title: str
    status: str = ""
    reason: str = ""
    explanation: str = ""
    kenen: str = ""  # UR の懸念・検討事項
    sr_list: List[SRItem] = field(default_factory=list)
    direct_sp_list: List[SPItem] = field(default_factory=list)  # 1階層パターン用
    start: int = 0
    end: int = 0


@dataclass
class CategoryItem:
    name: str
    ur_list: List[URItem] = field(default_factory=list)
    start: int = 0  # 見出しの行。read_usdm に渡した lines の添字（グループの start も同じ）


@dataclass
class UsdmDoc:
    """「## 2.」の読み取り結果。urs・srs・sps は出現順に平らに並べたもの（重複した ID・親の無い要素も含む）。"""
    categories: List[CategoryItem] = field(default_factory=list)
    urs: List[URItem] = field(default_factory=list)  # UR の ID の無い H4 も ur_id="" で入る
    srs: List[SRItem] = field(default_factory=list)
    sps: List[SPItem] = field(default_factory=list)
    req_groups: List[dict] = field(default_factory=list)   # {heading, name, axis, sr_count, start}。＜＞ の無い見出しの name は空
    spec_groups: List[dict] = field(default_factory=list)  # {heading, name, sp_count, start}
    all_ids: List[str] = field(default_factory=list)       # UR・SR・SP の ID（重複を含む）
    cr_missing: List[str] = field(default_factory=list)    # CR プレフィクスの無い ID
    # {kind: ur|sr|sp, reason: no_ur|no_category|no_id, id, heading, line（1 始まり）}。
    # no_id には children（下の SR・SP の ID）と bare_children（CR プレフィクスの無い SR・SP が下にあるか）も入る
    orphans: List[dict] = field(default_factory=list)


# ── 「## 2.」の書式 ───────────────────────────────────────────────────────────
USDM_SECTION_RE = re.compile(r"^## 2\.")
CRS_CATEGORY_RE = re.compile(r"^### ＜(.+)＞")          # H3 カテゴリ（機能要求／非機能要求）
CRS_H4_RE = re.compile(r"^#### (.*)")                   # H4 UR
CRS_H5_RE = re.compile(r"^##### (.*)")                  # H5 要求グループ
CRS_H6_RE = re.compile(r"^###### (.*)")                 # H6 SR
CRS_SPEC_GROUP_RE = re.compile(r"^\*\*(＜(.+)＞)\*\*\s*$")  # 仕様グループ（太字行）
# SP はリスト項目（- **{CR}-SP-xxx-yyy.zzz**: タイトル）。属性の行（- **理由：** 等）と同じ `- **…**` の形なので、
# 属性の行より先に判定する。
CRS_SP_ITEM_RE = re.compile(r"^\s*-\s+\*\*(\S+-SP-\d\S*)\*\*[：:]\s*(.*)")
CRS_UR_ID_RE = re.compile(r"^(\S+-UR-\d\S*)\s*(.*)")
CRS_SR_ID_RE = re.compile(r"^(\S+-SR-\d\S*)\s*(.*)")
# CR プレフィクスを欠く（種別が先頭の）ID。正規の ID として扱わず cr_missing に載せる。
CRS_UR_NO_CR_RE = re.compile(r"^UR-\d")
CRS_SR_NO_CR_RE = re.compile(r"^SR-\d")
CRS_SP_ITEM_NO_CR_RE = re.compile(r"^\s*-\s+\*\*(SP-\d\S*)\*\*[：:]")
CRS_FIELD_RE = re.compile(r"^\s*-\s+\*\*([^*：:]+)[：:]\*\*\s*(.*)$")
_HEADING_RE = re.compile(r"^#{1,6} ")
_HRULE_RE = re.compile(r"^\s*-{3,}\s*$")
_GROUP_NAME_RE = re.compile(r"^＜(.+)＞")

_REQ_FIELDS = {"理由": "reason", "説明": "explanation", "懸念・検討事項": "kenen", "ステータス": "status"}
_SP_FIELDS = {"Before": "before", "After": "after", "仕様": "spec", "理由": "reason", "備考": "biko",
              "懸念・検討事項": "kenen", "ステータス": "status"}


def _usdm_range(lines: list) -> tuple:
    """「## 2.」の中身の行の範囲 [start, end)。見出しが無ければ全文。"""
    start = next((i for i, ln in enumerate(lines) if USDM_SECTION_RE.match(ln)), None)
    if start is None:
        return 0, len(lines)
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    return start + 1, end


def _bare_id(line: str) -> str:
    """構造上の位置（UR・SR の見出し、SP の項目）にある、CR プレフィクスの無い ID。無ければ空文字列。"""
    m = CRS_SP_ITEM_NO_CR_RE.match(line)
    if m:
        return m.group(1)
    for head_re, bare_re in ((CRS_H4_RE, CRS_UR_NO_CR_RE), (CRS_H6_RE, CRS_SR_NO_CR_RE)):
        m = head_re.match(line)
        if m and bare_re.match(m.group(1).strip()):
            return m.group(1).split()[0]
    return ""


def read_usdm(lines: list) -> UsdmDoc:
    """CRS の「## 2.」を読む（約束はモジュールの docstring）。例外を投げない。"""
    lines = [ln.rstrip("\n") for ln in lines]
    doc = UsdmDoc(cr_missing=[i for i in map(_bare_id, lines) if i])
    category = ur = sr = None
    group_idx = None      # 今の要求グループ
    spec_group = None     # 今の仕様グループ
    item = None           # 項目の行を受け取る要素
    no_id = None          # 今の UR の ID の無い H4（orphans の要素）

    def orphan(kind, reason, ident, heading, i):
        doc.orphans.append({"kind": kind, "reason": reason, "id": ident, "heading": heading, "line": i + 1})
        return doc.orphans[-1]

    begin, end = _usdm_range(lines)
    for i in range(begin, end):
        line = lines[i]
        sp_m = CRS_SP_ITEM_RE.match(line)
        group_m = CRS_SPEC_GROUP_RE.match(line)
        bare = _bare_id(line)
        if sp_m or bare or group_m or _HEADING_RE.match(line) or _HRULE_RE.match(line):
            if item is not None:
                item.end = i
            item = None
        if bare and no_id is not None and not CRS_H4_RE.match(line):
            no_id["bare_children"] = True

        if sp_m:
            item = SPItem(sp_id=sp_m.group(1), title=sp_m.group(2).strip(), start=i,
                          spec_group=spec_group["name"] if spec_group else "",
                          spec_group_idx=len(doc.spec_groups) - 1 if spec_group else None)
            doc.sps.append(item)
            doc.all_ids.append(item.sp_id)
            if spec_group:
                spec_group["sp_count"] += 1
            if no_id is not None:
                no_id["children"].append(item.sp_id)
            if sr is not None:
                sr.sp_list.append(item)
            elif ur is not None:
                ur.direct_sp_list.append(item)   # 1階層パターン（SR なし）
            else:
                orphan("sp", "no_ur", item.sp_id, item.title, i)
            continue

        if group_m:
            spec_group = {"heading": group_m.group(1), "name": group_m.group(2).strip(), "sp_count": 0,
                          "start": i}
            doc.spec_groups.append(spec_group)
            continue

        m = CRS_CATEGORY_RE.match(line)
        if m:
            category = CategoryItem(name=m.group(1).strip(), start=i)
            doc.categories.append(category)
            ur = sr = group_idx = spec_group = no_id = None
            continue

        m = CRS_H4_RE.match(line)
        if m:
            heading = m.group(1).strip()
            id_m = CRS_UR_ID_RE.match(heading)
            ur = item = URItem(ur_id=id_m.group(1) if id_m else "",
                               title=id_m.group(2).strip() if id_m else heading, start=i)
            doc.urs.append(ur)
            sr = group_idx = spec_group = no_id = None
            if category is not None:
                category.ur_list.append(ur)
            if not id_m:
                no_id = orphan("ur", "no_id", "", heading, i)
                no_id.update(children=[], bare_children=False)
                continue
            doc.all_ids.append(ur.ur_id)
            if category is None:
                orphan("ur", "no_category", ur.ur_id, heading, i)
            continue

        m = CRS_H5_RE.match(line)
        if m:
            heading = m.group(1).strip()
            name_m = _GROUP_NAME_RE.match(heading)
            doc.req_groups.append({"heading": heading, "name": name_m.group(1).strip() if name_m else "",
                                   "axis": None, "sr_count": 0, "start": i})
            group_idx = len(doc.req_groups) - 1
            sr = spec_group = None
            continue

        m = CRS_H6_RE.match(line)
        if m:
            heading = m.group(1).strip()
            id_m = CRS_SR_ID_RE.match(heading)
            if not id_m:
                continue   # SR でない H6。後の SP は直前の SR の下に置く
            group = doc.req_groups[group_idx] if group_idx is not None else None
            sr = item = SRItem(sr_id=id_m.group(1), title=id_m.group(2).strip(), start=i, group_idx=group_idx,
                               req_group=group["name"] if group else "",
                               axis=(group["axis"] or "") if group else "")
            doc.srs.append(sr)
            doc.all_ids.append(sr.sr_id)
            spec_group = None
            if group:
                group["sr_count"] += 1
            if no_id is not None:
                no_id["children"].append(sr.sr_id)
            if ur is not None:
                ur.sr_list.append(sr)
            else:
                orphan("sr", "no_ur", sr.sr_id, heading, i)
            continue

        m = CRS_FIELD_RE.match(line)
        if not m:
            continue
        label, value = m.group(1).strip(), m.group(2).strip()
        if label == "分割軸" and group_idx is not None:
            doc.req_groups[group_idx]["axis"] = value
        elif item is not None:
            attr = (_SP_FIELDS if isinstance(item, SPItem) else _REQ_FIELDS).get(label)
            if attr:
                setattr(item, attr, value)
    if item is not None:
        item.end = end
    return doc


def _uniq(items) -> list:
    return list(dict.fromkeys(items))


def crs_sp_ids(lines: list) -> list:
    """CRS の SP-ID を出現順・重複なしで返す。"""
    return _uniq(sp.sp_id for sp in read_usdm(lines).sps)


def crs_ids(lines: list) -> dict:
    """CRS の UR・SR・SP の ID と CR プレフィクスを欠く ID を、それぞれ出現順・重複なしで返す。

    `{"ur": [...], "sr": [...], "sp": [...], "cr_missing": [...]}`
    """
    doc = read_usdm(lines)
    return {
        "ur": _uniq(u.ur_id for u in doc.urs if u.ur_id),
        "sr": _uniq(s.sr_id for s in doc.srs),
        "sp": _uniq(s.sp_id for s in doc.sps),
        "cr_missing": _uniq(doc.cr_missing),
    }


# ── 親の無い要素の説明 ────────────────────────────────────────────────────────
_ID_NUMBER_RE = re.compile(r"^(.+)-(SR|SP)-(\d+)((?:-\d+)+)(\.\d+)?$")


def _parent_ids(ident: str) -> tuple:
    """ID の番号から (親の SR の ID, UR の ID) を求める。SR の ID なら SR は空。求められなければ ("", "")。"""
    m = _ID_NUMBER_RE.match(ident)
    if not m or (m.group(2) == "SP") != bool(m.group(5)):
        return "", ""
    cr, kind, ur_no, rest = m.group(1, 2, 3, 4)
    return (f"{cr}-SR-{ur_no}{rest}" if kind == "SP" else ""), f"{cr}-UR-{ur_no}"


def orphan_message(doc: UsdmDoc, orphan: dict, cr: str = "{CR}") -> str:
    """親の無い要素1件の、何が無いかと直し方の文（1行）。lint の L15 と parse_crs_md の ValueError が使う。"""
    ids = set(doc.all_ids)
    at = f"（{orphan['line']} 行目）"

    if orphan["reason"] == "no_category":
        return (f"{orphan['id']}{at}がカテゴリに属していません。＜機能要求＞ か ＜非機能要求＞ の見出しの下へ"
                "移してください（ID は変えない）。")

    if orphan["reason"] == "no_id":
        head = f"「{orphan['heading']}」{at}"
        bare = re.match(r"UR-\d+", orphan["heading"])
        if bare:
            also = "下の SR・SP の ID にも同じく足してください。" if orphan["bare_children"] else ""
            return (f"{head}の UR の ID に CR プレフィクスがありません。番号は変えずに "
                    f"{cr}-{bare.group(0)} にしてください。{also}")
        head += "に UR の ID がありません。"
        if orphan["bare_children"]:
            return head + "下の SR・SP に CR プレフィクスの無い ID があります。先にそれを足してから、親を決めてください。"
        if not orphan["children"]:
            return head + ("下に SR・SP もありません。要る UR なら次の空き番号の ID を付け、要らなければ見出しを"
                           "消してください（どちらかは人が決める）。")
        parents = _uniq(_parent_ids(c)[1] for c in orphan["children"])
        if len(parents) > 1 or not parents[0]:
            return head + "下の SR・SP の番号から UR を1つに決められません。親は人が決めてください。"
        if parents[0] in ids:
            return head + f"下の SR・SP の番号に合う {parents[0]} は CRS に既にあります。親は人が決めてください。"
        return head + (f"下の SR・SP の番号に合う {parents[0]} は CRS にありません。この見出しを {parents[0]} にして、"
                       "「〜したい」の形のタイトルと理由を書いてください"
                       "（対象外の宣言も UR として書く。SR・SP の ID は変えない）。")

    head = f"{orphan['id']}{at}が {'UR・SR' if orphan['kind'] == 'sp' else 'UR'} に属していません。"
    sr_id, ur_id = _parent_ids(orphan["id"])
    if not ur_id:
        return head + "ID の番号から親を求められません。親は人が決めてください。"
    direct = sr_id or ur_id
    if direct in ids:
        return head + f"番号に合う親 {direct} は CRS にあります。その下へ移してください（ID は変えない）。"
    if not sr_id:
        return head + f"番号に合う親 {ur_id} は CRS にありません。{ur_id} を追加し、その下へ移してください。"
    if ur_id not in ids:
        return head + (f"番号に合う親 {sr_id} も {ur_id} も CRS にありません。両方を追加し、その下へ移してください。")
    has_sr = (any(u.sr_list for u in doc.urs if u.ur_id == ur_id)
              or any(_parent_ids(s.sr_id)[1] == ur_id for s in doc.srs))
    if not has_sr:
        return head + (f"番号に合う親 {sr_id} は CRS にありませんが、{ur_id} は SR を持たないので、"
                       "その直下へ移してください（ID は変えない）。")
    return head + (f"{ur_id} は CRS にありますが、番号に合う親 {sr_id} がありません。{ur_id} の下に {sr_id} だけを"
                   "追加し、その下へ移してください。")


def _parse_table(lines):
    """Parse a Markdown table from a list of lines.
    Returns data rows (list of cell-string lists), skipping the header and separator rows.
    """
    rows = []
    phase = 'header'
    for line in lines:
        s = line.strip()
        if not s.startswith('|'):
            continue
        if phase == 'header':
            phase = 'sep'
            continue
        if phase == 'sep':
            phase = 'data'
            continue
        cols = [c.strip() for c in s.split('|')[1:-1]]
        if cols:
            rows.append(cols)
    return rows


def _extract_cr_name(md_path: str) -> str:
    """ファイル名（例: CRS-CR-2026-970.md）から CR 名を抽出する。判別できない場合は stem を返す。"""
    stem = Path(md_path).stem
    m = re.match(r'^CRS-(.+)$', stem)
    return m.group(1) if m else stem


# 付記セクション → 読む列数（これより列の少ない行は捨てる）
_TABLE_COLUMNS = {"pending": 4, "notes": 4, "scope_out": 4, "impl_ref": 4, "exist_proc": 5, "history": 4}


def _table_section(heading: str) -> str:
    """H2 見出しに当たる表のセクション名。表のセクションでなければ空文字列。"""
    if USDM_SECTION_RE.match(heading):
        return ""
    for prefix, name in (("## 付記A.", "scope_out"), ("## 付記B.", "impl_ref"), ("## 付記C.", "exist_proc")):
        if heading.startswith(prefix):
            return name
    if "未決" in heading:
        return "pending"
    if "気づき" in heading or "提案メモ" in heading:
        return "notes"
    if "変更履歴" in heading:
        return "history"
    return ""


# ── 未決の判定 ────────────────────────────────────────────────────────────────
STATUS_WORDS = ("未決", "要検討", "懸念あり", "確定")
EMPTY_VALUES = {"", "-", "—", "なし", "（なし）", "該当なし"}
COUNTED_CLASSES = ("open", "review", "unfilled")
# 「項目」が「なし」を表す文だけの行（例: （未決事項なし）・特になし）
NONE_TITLE_RE = re.compile(r"^[（(]?\s*(未決(事項)?\s*[は：:]?\s*)?(特に)?(なし|無し|ありません|該当なし)\s*[）)]?$")


def classify_status(status: str) -> str:
    s = (status or "").strip()
    if not s:
        return "unset"
    hits = [w for w in STATUS_WORDS if w in s]
    if len(hits) >= 2:
        return "unfilled"
    if "未決" in s:
        return "open"
    if "要検討" in s:
        return "review"
    if "懸念あり" in s:
        return "concern"
    if "確定" in s:
        return "fixed"
    return "unknown"


def is_real_pending_row(row) -> bool:
    """「5. 未決事項」の行が項目か。見本の行・空の行・「なし」を表すだけの行は項目でない。"""
    cells = [str(c) for c in row]
    if any("{" in c for c in cells):
        return False
    if all(c.strip() in EMPTY_VALUES for c in cells):
        return False
    if cells[0].strip() in EMPTY_VALUES and NONE_TITLE_RE.match(cells[1].strip()):
        return False
    return True


def read_tables(lines: list) -> dict:
    """付記・未決事項・気づき・変更履歴の表を読む（キーは _TABLE_COLUMNS）。無い節は空リスト。"""
    lines = [ln.rstrip("\n") for ln in lines]
    tables = {name: [] for name in _TABLE_COLUMNS}
    section = ""
    i = 0
    while i < len(lines):
        if lines[i].startswith("## "):
            section = _table_section(lines[i])
        elif section and lines[i].strip().startswith("|"):
            j = i
            while j < len(lines) and lines[j].strip().startswith("|"):
                j += 1
            n = _TABLE_COLUMNS[section]
            tables[section] += [tuple(row[:n]) for row in _parse_table(lines[i:j]) if len(row) >= n]
            i = j
            continue
        i += 1
    return tables


def parse_crs_md(md_path: str) -> dict:
    """CRS Markdown を読み込み、カテゴリ〜UR/SR/SP 階層と付記セクションを構造化して返す。

    カテゴリに属さない UR、UR の ID の無い H4、親の無い SR・SP があれば、全件と直し方を書いた CrsStructureError（ValueError）を投げる
    （黙って欠けたまま Excel 等を作らないため）。

    Return dict keys:
      urs        : list[URItem]  — UR/SR/SP の3層ネスト構造（全カテゴリを通した一覧）
      categories : list[CategoryItem]  — カテゴリ配下に UR をネストした構造
      pending    : list[tuple]   — (no, title, content, deadline)
      notes      : list[tuple]   — (no, kind, content, policy)
      scope_out  : list[tuple]   — (no, target, reason, cr_text)
      impl_ref   : list[tuple]   — (no, kind, content, cr_text)
      exist_proc : list[tuple]   — (no, module_path, entry_point, behavior, req_id)
      history    : list[tuple]   — (版数, 日付, 変更者, 変更内容)
    """
    with open(md_path, encoding='utf-8') as f:
        lines = [ln.rstrip("\n") for ln in f]

    doc = read_usdm(lines)
    if doc.orphans:
        cr = _extract_cr_name(md_path)
        raise CrsStructureError("\n".join(
            [f"CRS に親の無い要素が {len(doc.orphans)} 件あります: {md_path}"]
            + [f"- {orphan_message(doc, o, cr)}" for o in doc.orphans]
            + [f"直し方: CRS を直接編集するか、/xddp-review {cr} req → /xddp-revise {cr} req を実行してください。"
               f"その後 /xddp-md2excel {cr} で Excel を作り直してください。"]))

    return {"urs": doc.urs, "categories": doc.categories, **read_tables(lines)}
