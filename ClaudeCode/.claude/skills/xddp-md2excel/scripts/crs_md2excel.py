"""
crs_md2excel.py — XDDP 変更要求仕様書 Markdown → Excel 変換スクリプト

Usage:
  python crs_md2excel.py <CRS_MD_PATH> <OUTPUT_XLSX_PATH>       Excel を作る
  python crs_md2excel.py --check-edits <XLSX> --crs <CRS_MD>    人が直したかを調べる（何も書かない）
  python crs_md2excel.py --mark-imported <XLSX> --crs <CRS_MD>  取り込み済みにする（先に写しを残す）

人が直した Excel を失わないための決まり:
  - Excel を書くたびに、内容（全シートのセルの値とコメント。書式は含めない）と元の CRS のハッシュ、書式の版を
    {出力先のフォルダ}/work/crs-excel-state.json に記録する。
  - 作り直すとき、今ある Excel の内容が記録と違う（記録が無い・読めない場合を含む）なら、
    {出力先のフォルダ}/work/crs-excel-edits/{名前}-{YYYYMMDD-HHMMSS}.xlsx に写してから書く。
    写せなければ、上書きせずに終了コード 1。
  - 直されておらず、これから書く内容と書式の版も同じなら、Excel を書き換えない。

Output:
  生成: stdout の1行目に `Generated: {パス}  (rows: N)`、書き換えなかったときは `Unchanged: {パス}  (rows: N)`。
        続けて、あれば `⚠️ 直された Excel を退避しました: {パス}`、`⚠️ 高さの上限を超えて文が切れる行: …`。
  --check-edits: {"exists": …, "edited": …, "crs_changed": …}
        crs_changed は、Excel を作った後で CRS も変わったか（記録が無い・読めないときは true）。
  --mark-imported: {"ok": true, "backup": 写しのパス}
終了コード: 0＝成功、1＝実行時の誤り、2＝引数の誤り。

CRS Markdown のパース自体は `xddp-common/scripts/crs_model.py`（`xddp-crs-view` と共有する
共通パーサ）に委譲する。本ファイルは Excel レンダリングのみを担当する。

Expected CRS Markdown structure (USDM Canonical heading system — H1〜H6 のみ使用):
  ## 2. 要求と仕様（USDM）
    ### ＜カテゴリ名＞                          (H3。機能要求／非機能要求)
      #### {CR}-UR-xxx タイトル                (H4。形式 B: CR 名前空間先頭。例 CR-2026-970-UR-001)
        ##### ＜要求グループ名＞                (H5)
          - **分割軸：** ...                    (要求グループ見出し直後の子リスト)
          ###### {CR}-SR-xxx-yyy タイトル      (H6。例 CR-2026-970-SR-001-001)
            **＜仕様グループ名＞**              (太字行)
            - **{CR}-SP-xxx-yyy.zzz**: タイトル (リスト項目。属性は2スペース子リスト。例 CR-2026-970-SP-001-001.010)
              - **Before：** ...
              - **After：** ...
              - **懸念・検討事項：** ...
  ## 5. 未決事項          (Markdown table)
  ## 6. 気づき・提案メモ  (Markdown table)
  ## 付記A. スコープ外事項              (Markdown table, optional)
  ## 付記B. 前提条件・実装参考情報      (Markdown table, optional)
  ## 付記C. 関連する既存処理            (Markdown table, optional)
  ## 7. 変更履歴          (Markdown table → 変更履歴 sheet)

1階層パターン（SR なし。UR→仕様グループ→SP）の SP は `URItem.direct_sp_list` に格納され、
SR ブロックを挟まず UR ブロックの直後に出力される。

Excel row structure (6 columns: A–F):
  カテゴリ バナー行 (1行): A=【カテゴリ】  B=name
  要求グループ バナー行 (1行): B=【要求グループ】  C=name  D=分割軸（あれば）
  仕様グループ バナー行 (1行): C=【仕様グループ】  D=name

  UR 3〜4行セット (D9E1F2, bold):
    全行で C〜E を結合する（値は C）
    Row1: A=【ユーザ要求】  B={CR}-UR-x  C=title  D=''  E=''  F=status
    Row2: A=''  B=理由  C=reason  ...
    Row3: A=''  B=説明  C=explanation  ...
    Row4（懸念があれば）: A=''  B=懸念・検討事項  C=kenen  ...

  SR 3〜4行セット (E7E6E6, bold):
    全行で D〜E を結合する（値は D）
    Row1: A=【システム要求】  B=''  C={CR}-SR-x-y  D=title  ...  F=status
    Row2: A=''  B=''  C=理由  D=reason  ...
    Row3: A=''  B=''  C=説明  D=explanation  ...
    Row4（懸念があれば）: A=''  B=''  C=懸念・検討事項  D=kenen  ...

  SP title  (F5F5F5, normal):  A–F = ''  C=title
  SP Before (FFF2CC): A=【仕様】  C={CR}-SP-x-y.z  D=■ Before  E=before  F=status
  SP After  (E2EFDA): D=■ After  E=after
  SP 理由   (色指定): D=■ 理由  E=reason  (省略可)
  SP 備考   (FFF2CC): D=■ 備考   E=biko  (省略可)
  SP 懸念   (FCE4D6): D=■ 懸念・検討事項  E=kenen  (省略可)

Column widths: A=14, B=13, C=32, D=48, E=37.5, F=18
行の高さは、列幅と文字数から見積もって設定する（Excel は結合セルを含む行の高さを自動調整しないため）。
"""

import argparse
import hashlib
import json
import math
import os
import re
import shutil
import sys
import unicodedata
from datetime import datetime
from pathlib import Path

import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "xddp-common" / "scripts"))
from crs_model import CrsStructureError, parse_crs_md  # noqa: E402


# ── Palette ──────────────────────────────────────────────────────────────────
C_HEADER  = "4472C4"
C_UR      = "D9E1F2"
C_SR      = "E7E6E6"
C_SP      = "F5F5F5"
C_BEFORE  = "FFF2CC"
C_AFTER   = "E2EFDA"
C_REASON  = "DDEBF7"
C_BIKO    = "FFF2CC"
C_KENEN   = "FCE4D6"
C_PEND_H  = "BDD7EE"
C_PEND    = "DDEBF7"
C_NOTES_H    = "C6EFCE"
C_NOTES      = "EBF1DE"
C_SCOPE_H    = "F4CCCC"
C_SCOPE      = "FCF4F4"
C_IMPL_REF_H    = "FFE5B4"
C_IMPL_REF      = "FFF8EC"
C_EXIST_PROC_H  = "D9D2E9"
C_EXIST_PROC    = "EDE7F6"
C_CATEGORY   = "2F5597"
C_REQ_GROUP  = "8EA9DB"
C_SPEC_GROUP = "B4C7E7"

# 見た目（色・結合・列幅・行の高さ等）を変えたら上げる。内容が同じ Excel も作り直すため
FORMAT_VERSION = 2

LINE_HEIGHT = 15.0        # 1行の高さ（pt）
MAX_ROW_HEIGHT = 409.0    # Excel の行の高さの上限（pt）
ID_RE = re.compile(r"-(?:UR|SR|SP)-\d")

STATE_FILE = "crs-excel-state.json"
EDITS_DIR = "crs-excel-edits"

def _fill(hex6): return PatternFill("solid", fgColor=hex6)
def _al(wrap=True): return Alignment(horizontal="left", vertical="top", wrap_text=wrap, indent=0)
def _bdr():
    t = Side(style="thin", color="BBBBBB")
    return Border(left=t, right=t, top=t, bottom=t)

def _cell(ws, row, col, value, color, bold, row_h=None, wrap=True):
    c = ws.cell(row=row, column=col)
    c.value     = value
    c.fill      = _fill(color)
    c.font      = Font(bold=bold, color="FFFFFF" if color in (C_HEADER, C_CATEGORY) else "000000")
    c.alignment = _al(wrap=wrap)
    c.border    = _bdr()
    if row_h is not None:
        ws.row_dimensions[row].height = row_h
    return c

def _row(ws, row, values_colors_bolds, row_h=None, wrap=True):
    """Write one full row. values_colors_bolds = list of (value, color, bold)."""
    for col, (val, clr, bld) in enumerate(values_colors_bolds, 1):
        _cell(ws, row, col, val, clr, bld, row_h if col == 1 else None, wrap=wrap)


def _merge_rows(ws, start, end, first_col, last_col=5):
    """start 以上 end 未満の各行で、first_col〜last_col を1つに結合する。"""
    for row in range(start, end):
        ws.merge_cells(start_row=row, end_row=row, start_column=first_col, end_column=last_col)


# ── 行の高さ ──────────────────────────────────────────────────────────────────

def _line_count(text, width):
    """幅 width（半角の文字数）で折り返したときの行数の見積もり。全角・Ambiguous は 2 と数える。"""
    usable = max(width - 1, 2)   # セルの左右の余白の分
    total = 0
    for line in str(text).splitlines() or [""]:
        w = sum(2 if unicodedata.east_asian_width(c) in "WFA" else 1 for c in line)
        total += max(1, math.ceil(w / usable))
    return total


def fit_row_height(ws, row, spans, minimum=LINE_HEIGHT):
    """行の高さを、入っている文に合わせて設定する。
    spans = [(列, 幅)]。結合した列は幅の合計を渡す。Excel の上限を超えて文が切れるなら True を返す。"""
    lines = max((_line_count(ws.cell(row, col).value, width) for col, width in spans
                 if ws.cell(row, col).value not in (None, "")), default=1)
    need = max(minimum, lines * LINE_HEIGHT)
    ws.row_dimensions[row].height = min(need, MAX_ROW_HEIGHT)
    return need > MAX_ROW_HEIGHT


def _fit_sheet(ws):
    """シートの全行の高さを設定し、上限を超えた行の番号を返す。設定済みの高さは最小値として残す。"""
    widths = {c: ws.column_dimensions[get_column_letter(c)].width for c in range(1, ws.max_column + 1)}
    merged = {(m.min_row, m.min_col): sum(widths[c] for c in range(m.min_col, m.max_col + 1))
              for m in ws.merged_cells.ranges}
    over = []
    for row in range(1, ws.max_row + 1):
        spans = [(c, merged.get((row, c), w)) for c, w in widths.items()]
        if fit_row_height(ws, row, spans, ws.row_dimensions[row].height or LINE_HEIGHT):
            over.append(row)
    return over


def _row_labels(ws, rows):
    """行番号を、その行が属する UR・SR・SP の ID に置き換える。ID の無い行は「シート名 N行目」。"""
    def block_id(r):
        """ブロックの先頭行なら ID、ID を持たない区切りの行なら ""、どちらでもなければ None。"""
        a = str(ws.cell(r, 1).value or "")
        if a in ("【ユーザ要求】", "【システム要求】", "【仕様】"):
            return next((str(ws.cell(r, c).value) for c in (2, 3)
                         if ID_RE.search(str(ws.cell(r, c).value or ""))), "")
        if a or ws.cell(r, 2).value == "【要求グループ】" or ws.cell(r, 3).value == "【仕様グループ】":
            return ""
        return None

    labels, current = {}, ""
    for r in range(1, ws.max_row + 1):
        found = block_id(r)
        if found is not None:
            current = found
        elif ws.cell(r + 1, 1).value == "【仕様】":   # SP のタイトル行は ID の行の1つ上にある
            current = block_id(r + 1)
        labels[r] = current
    return list(dict.fromkeys(labels[r] or f"{ws.title} {r}行目" for r in rows))


# ── 人が直した Excel の照合と退避 ─────────────────────────────────────────────

def _content_hash(path):
    """Excel の全シートのセルの値とコメントのハッシュ。書式は含めない（保存し直しただけでは変わらない）。"""
    wb = openpyxl.load_workbook(path)
    content = []
    for ws in wb.worksheets:
        cells = []
        for row in ws.iter_rows():
            for c in row:
                note = c.comment.text if c.comment else ""
                if c.value in (None, "") and not note:
                    continue
                value = "" if c.value is None else str(c.value)
                cells.append([c.coordinate] + [s.replace("\r\n", "\n").replace("\r", "\n") for s in (value, note)])
        content.append([ws.title, cells])
    wb.close()
    return hashlib.sha256(json.dumps(content, ensure_ascii=False).encode("utf-8")).hexdigest()


def _file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _state_path(xlsx):
    return Path(xlsx).parent / "work" / STATE_FILE


def _load_state(xlsx):
    """この Excel の記録。無い・読めない・別のファイルの記録なら空。"""
    try:
        state = json.loads(_state_path(xlsx).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(state, dict) or state.get("file") != Path(xlsx).name:
        return {}
    return state


def _save_state(xlsx, content, crs, fmt):
    path = _state_path(xlsx)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps({"file": Path(xlsx).name, "content_sha256": content, "crs_sha256": crs,
                               "format_version": fmt}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def _is_edited(xlsx, state):
    if not state.get("content_sha256"):
        return True
    try:
        return _content_hash(xlsx) != state["content_sha256"]
    except Exception:  # noqa: BLE001 — 壊れた Excel の例外は種類が決まらない。読めなければ直されたものとして残す
        return True


def _backup(xlsx):
    """Excel を work/crs-excel-edits/ に写し、写しのパスを返す。"""
    src = Path(xlsx)
    folder = src.parent / "work" / EDITS_DIR
    folder.mkdir(parents=True, exist_ok=True)
    base = f"{src.stem}-{datetime.now():%Y%m%d-%H%M%S}"
    dst, n = folder / f"{base}{src.suffix}", 2
    while dst.exists():
        dst, n = folder / f"{base}-{n}{src.suffix}", n + 1
    shutil.copy2(src, dst)
    return dst


def check_edits(xlsx, crs_md):
    state = _load_state(xlsx)
    exists = Path(xlsx).exists()
    try:
        crs_changed = _file_hash(crs_md) != state.get("crs_sha256")
    except OSError:
        crs_changed = True
    return {"exists": exists, "edited": exists and _is_edited(xlsx, state), "crs_changed": crs_changed}


def mark_imported(xlsx, crs_md):
    content, crs = _content_hash(xlsx), _file_hash(crs_md)
    fmt = _load_state(xlsx).get("format_version")
    backup = _backup(xlsx)
    _save_state(xlsx, content, crs, fmt)
    return {"ok": True, "backup": str(backup)}


# ── Public API ────────────────────────────────────────────────────────────────

def add_header_row(ws, row=1):
    labels = ["レベル", "ID", "内容", "理由・説明 / Before・After", "", "ステータス"]
    _row(ws, row, [(l, C_HEADER, True) for l in labels], row_h=20)


def add_ur_row(ws, row, ur_id, title, reason, explanation="", status="", kenen=""):
    """UR 3〜4行セット（縦配置）。次の行番号を返す。"""
    _row(ws, row,
         [("【ユーザ要求】", C_UR, True),
          (ur_id,           C_UR, True),
          (title,           C_UR, True),
          ("",              C_UR, True),
          ("",              C_UR, True),
          (status or "",    C_UR, True)],
         row_h=40)
    _row(ws, row + 1,
         [("",           C_UR, True),
          ("理由",       C_UR, True),
          (reason or "", C_UR, True),
          ("",           C_UR, True),
          ("",           C_UR, True),
          ("",           C_UR, True)])
    _row(ws, row + 2,
         [("",                  C_UR, True),
          ("説明",              C_UR, True),
          (explanation or "",   C_UR, True),
          ("",                  C_UR, True),
          ("",                  C_UR, True),
          ("",                  C_UR, True)])
    r = row + 3
    if kenen:
        _row(ws, r,
             [("",                  C_UR, True),
              ("懸念・検討事項",    C_UR, True),
              (kenen,               C_UR, True),
              ("",                  C_UR, True),
              ("",                  C_UR, True),
              ("",                  C_UR, True)])
        r += 1
    _merge_rows(ws, row, r, 3)
    return r


def add_sr_row(ws, row, sr_id, title, reason, explanation="", status="", kenen=""):
    """SR 3〜4行セット（縦配置）。次の行番号を返す。"""
    _row(ws, row,
         [("【システム要求】", C_SR, True),
          ("",          C_SR, True),
          (sr_id,       C_SR, True),
          (title,       C_SR, True),
          ("",          C_SR, True),
          (status or "", C_SR, True)],
         row_h=40)
    _row(ws, row + 1,
         [("",           C_SR, True),
          ("",           C_SR, True),
          ("理由",       C_SR, True),
          (reason or "", C_SR, True),
          ("",           C_SR, True),
          ("",           C_SR, True)])
    _row(ws, row + 2,
         [("",                  C_SR, True),
          ("",                  C_SR, True),
          ("説明",              C_SR, True),
          (explanation or "",   C_SR, True),
          ("",                  C_SR, True),
          ("",                  C_SR, True)])
    r = row + 3
    if kenen:
        _row(ws, r,
             [("",                  C_SR, True),
              ("",                  C_SR, True),
              ("懸念・検討事項",    C_SR, True),
              (kenen,               C_SR, True),
              ("",                  C_SR, True),
              ("",                  C_SR, True)])
        r += 1
    _merge_rows(ws, row, r, 4)
    return r


def add_category_row(ws, row, name):
    """カテゴリ バナー行（1行）。次の行番号を返す。"""
    _row(ws, row,
         [("【カテゴリ】", C_CATEGORY, True),
          (name,          C_CATEGORY, True),
          ("",            C_CATEGORY, True),
          ("",            C_CATEGORY, True),
          ("",            C_CATEGORY, True),
          ("",            C_CATEGORY, True)],
         row_h=22)
    return row + 1


def add_req_group_row(ws, row, name, axis=""):
    """要求グループ バナー行（1行。分割軸を含む）。次の行番号を返す。"""
    _row(ws, row,
         [("",                  C_REQ_GROUP, True),
          ("【要求グループ】",  C_REQ_GROUP, True),
          (name,                C_REQ_GROUP, True),
          (f"分割軸: {axis}" if axis else "", C_REQ_GROUP, True),
          ("",                  C_REQ_GROUP, True),
          ("",                  C_REQ_GROUP, True)])
    return row + 1


def add_spec_group_row(ws, row, name):
    """仕様グループ バナー行（1行）。次の行番号を返す。"""
    _row(ws, row,
         [("",                  C_SPEC_GROUP, False),
          ("",                  C_SPEC_GROUP, False),
          ("【仕様グループ】",  C_SPEC_GROUP, False),
          (name,                C_SPEC_GROUP, False),
          ("",                  C_SPEC_GROUP, False),
          ("",                  C_SPEC_GROUP, False)])
    return row + 1


def add_sp_rows(ws, start_row, sp_id, title, before, after, biko="", kenen="", status="", reason="", spec=""):
    """SP 3〜7行セット。次の行番号を返す。
    reason 行は After/仕様行の後・備考の前に出力する。
    spec が空でない場合は Before/After の代わりに仕様行を1行出力する。
    """
    r = start_row

    _row(ws, r,
         [("",      C_SP, False),
          ("",      C_SP, False),
          (title,   C_SP, False),
          ("",      C_SP, False),
          ("",      C_SP, False),
          ("",      C_SP, False)])
    r += 1

    if spec:
        _row(ws, r,
             [("【仕様】",       C_BEFORE, False),
              ("",               C_BEFORE, False),
              (sp_id,            C_BEFORE, False),
              ("■ 仕様",        C_BEFORE, False),
              (spec,             C_BEFORE, False),
              (status or "",     C_BEFORE, False)],
             row_h=45)
        r += 1
    else:
        _row(ws, r,
             [("【仕様】",       C_BEFORE, False),
              ("",               C_BEFORE, False),
              (sp_id,            C_BEFORE, False),
              ("■ Before",       C_BEFORE, False),
              (before or "",     C_BEFORE, False),
              (status or "",     C_BEFORE, False)],
             row_h=45)
        r += 1

        _row(ws, r,
             [("",               C_AFTER, False),
              ("",               C_AFTER, False),
              ("",               C_AFTER, False),
              ("■ After",        C_AFTER, False),
              (after or "",      C_AFTER, False),
              ("",               C_AFTER, False)],
             row_h=45)
        r += 1

    if reason:
        _row(ws, r,
             [("",           C_REASON, False),
              ("",           C_REASON, False),
              ("",           C_REASON, False),
              ("■ 理由",     C_REASON, False),
              (reason,       C_REASON, False),
              ("",           C_REASON, False)])
        r += 1

    if biko:
        _row(ws, r,
             [("",           C_BIKO, False),
              ("",           C_BIKO, False),
              ("",           C_BIKO, False),
              ("■ 備考",     C_BIKO, False),
              (biko,         C_BIKO, False),
              ("",           C_BIKO, False)])
        r += 1

    if kenen:
        _row(ws, r,
             [("",                   C_KENEN, False),
              ("",                   C_KENEN, False),
              ("",                   C_KENEN, False),
              ("■ 懸念・検討事項",   C_KENEN, False),
              (kenen,                C_KENEN, False),
              ("",                   C_KENEN, False)])
        r += 1

    return r


def add_pending_section(ws, row, items):
    """未決事項セクション。items = list of (number, title, content, deadline)。次の行番号を返す。"""
    r = row
    _row(ws, r,
         [("■ 未決事項", C_PEND_H, True),
          ("#",           C_PEND_H, True),
          ("項目",        C_PEND_H, True),
          ("内容",        C_PEND_H, True),
          ("対応期限",    C_PEND_H, True),
          ("",            C_PEND_H, True)],
         row_h=20)
    r += 1
    for num, title, content, deadline in items:
        _row(ws, r,
             [("",           C_PEND, False),
              (str(num),     C_PEND, False),
              (title or "",  C_PEND, False),
              (content or "",C_PEND, False),
              (deadline or "",C_PEND, False),
              ("",           C_PEND, False)])
        r += 1
    return r


def add_notes_section(ws, row, items):
    """気づき・提案メモセクション。items = list of (number, kind, content, policy)。次の行番号を返す。"""
    r = row
    _row(ws, r,
         [("■ 気づき・提案メモ", C_NOTES_H, True),
          ("#",                  C_NOTES_H, True),
          ("種別",               C_NOTES_H, True),
          ("内容",               C_NOTES_H, True),
          ("対応方針",           C_NOTES_H, True),
          ("",                   C_NOTES_H, True)],
         row_h=20)
    r += 1
    for num, kind, content, policy in items:
        _row(ws, r,
             [("",           C_NOTES, False),
              (str(num),     C_NOTES, False),
              (kind or "",   C_NOTES, False),
              (content or "",C_NOTES, False),
              (policy or "", C_NOTES, False),
              ("",           C_NOTES, False)])
        r += 1
    return r


def add_scope_out_section(ws, row, items):
    """スコープ外事項セクション。items = list of (number, target, reason, cr_text)。次の行番号を返す。"""
    r = row
    _row(ws, r,
         [("■ スコープ外事項", C_SCOPE_H, True),
          ("#",                C_SCOPE_H, True),
          ("対象",             C_SCOPE_H, True),
          ("除外理由",         C_SCOPE_H, True),
          ("CR原文",           C_SCOPE_H, True),
          ("",                 C_SCOPE_H, True)],
         row_h=20)
    r += 1
    for num, target, reason, cr_text in items:
        _row(ws, r,
             [("",              C_SCOPE, False),
              (str(num),        C_SCOPE, False),
              (target or "",    C_SCOPE, False),
              (reason or "",    C_SCOPE, False),
              (cr_text or "",   C_SCOPE, False),
              ("",              C_SCOPE, False)])
        r += 1
    return r


def add_impl_ref_section(ws, row, items):
    """前提条件・実装参考情報セクション。items = list of (number, kind, content, cr_text)。次の行番号を返す。"""
    r = row
    _row(ws, r,
         [("■ 前提条件・実装参考情報", C_IMPL_REF_H, True),
          ("#",                        C_IMPL_REF_H, True),
          ("種別",                     C_IMPL_REF_H, True),
          ("内容",                     C_IMPL_REF_H, True),
          ("CR原文",                   C_IMPL_REF_H, True),
          ("",                         C_IMPL_REF_H, True)],
         row_h=20)
    r += 1
    for num, kind, content, cr_text in items:
        _row(ws, r,
             [("",              C_IMPL_REF, False),
              (str(num),        C_IMPL_REF, False),
              (kind or "",      C_IMPL_REF, False),
              (content or "",   C_IMPL_REF, False),
              (cr_text or "",   C_IMPL_REF, False),
              ("",              C_IMPL_REF, False)])
        r += 1
    return r


def add_existing_procs_section(ws, row, items):
    """関連する既存処理セクション。items = list of (no, module_path, entry_point, behavior, req_id)。次の行番号を返す。"""
    r = row
    _row(ws, r,
         [("■ 関連する既存処理",       C_EXIST_PROC_H, True),
          ("#",                        C_EXIST_PROC_H, True),
          ("モジュール／ファイルパス", C_EXIST_PROC_H, True),
          ("処理名／エントリポイント", C_EXIST_PROC_H, True),
          ("現在の動作・役割",         C_EXIST_PROC_H, True),
          ("関連要求ID",               C_EXIST_PROC_H, True)],
         row_h=20)
    r += 1
    for num, module_path, entry_point, behavior, req_id in items:
        _row(ws, r,
             [("",                 C_EXIST_PROC, False),
              (str(num),           C_EXIST_PROC, False),
              (module_path or "",  C_EXIST_PROC, False),
              (entry_point or "",  C_EXIST_PROC, False),
              (behavior or "",     C_EXIST_PROC, False),
              (req_id or "",       C_EXIST_PROC, False)])
        r += 1
    return r


def set_column_widths(ws):
    ws.column_dimensions['A'].width = 14.0
    ws.column_dimensions['B'].width = 13.0
    ws.column_dimensions['C'].width = 32.0
    ws.column_dimensions['D'].width = 48.0
    ws.column_dimensions['E'].width = 37.5
    ws.column_dimensions['F'].width = 18.0


def add_history_sheet(wb, history_rows):
    """history_rows: list of (version, date, author, description)"""
    ws = wb.create_sheet("変更履歴")
    ws.column_dimensions['A'].width = 8
    ws.column_dimensions['B'].width = 14
    ws.column_dimensions['C'].width = 22
    ws.column_dimensions['D'].width = 65

    for col, h in enumerate(["版数", "日付", "変更者", "変更内容"], 1):
        c = ws.cell(row=1, column=col)
        c.value = h
        c.fill  = _fill(C_HEADER)
        c.font  = Font(bold=True, color="FFFFFF")
        c.alignment = _al()
        c.border = _bdr()
    ws.row_dimensions[1].height = 20

    for ri, (ver, date, author, desc) in enumerate(history_rows, 2):
        for col, val in enumerate([ver, date, author, desc], 1):
            c = ws.cell(row=ri, column=col)
            c.value = val
            c.fill  = _fill(C_SP)
            c.font  = Font(bold=False, color="000000")
            c.alignment = _al()
            c.border = _bdr()
        ws.row_dimensions[ri].height = 50


# ── Top-level builder ────────────────────────────────────────────────────────

def _add_sp_list(ws, r, sp_list):
    """フラットな SP リストを、直前の SP と spec_group が変わるたびにバナー行を差し込みつつ出力する。
    次の行番号を返す。
    """
    prev_spec_group = None
    for sp in sp_list:
        if sp.spec_group != prev_spec_group:
            r = add_spec_group_row(ws, r, sp.spec_group) if sp.spec_group else r
            prev_spec_group = sp.spec_group
        r = add_sp_rows(ws, r, sp.sp_id, sp.title, sp.before, sp.after,
                        sp.biko, sp.kenen, sp.status, sp.reason, sp.spec)
    return r


def build_excel_from_md(md_path: str, out_path: str) -> None:
    """CRS Markdown を Excel に変換して out_path に保存する。"""
    crs_hash = _file_hash(md_path)
    data = parse_crs_md(md_path)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "変更要求仕様書"
    set_column_widths(ws)

    r = 1
    add_header_row(ws, r)
    r += 1

    for cat in data['categories']:
        r = add_category_row(ws, r, cat.name)
        for ur in cat.ur_list:
            r = add_ur_row(ws, r, ur.ur_id, ur.title, ur.reason, ur.explanation, ur.status, ur.kenen)
            # 1階層パターン（SR なし）の SP は、SR ブロックを挟まず UR ブロックの直後に出力する
            r = _add_sp_list(ws, r, ur.direct_sp_list)

            prev_req_group = None
            for sr in ur.sr_list:
                req_group_key = (sr.req_group, sr.axis)
                if req_group_key != prev_req_group:
                    r = add_req_group_row(ws, r, sr.req_group, sr.axis) if sr.req_group else r
                    prev_req_group = req_group_key
                r = add_sr_row(ws, r, sr.sr_id, sr.title, sr.reason, sr.explanation, sr.status, sr.kenen)
                r = _add_sp_list(ws, r, sr.sp_list)

    if data['pending']:
        r = add_pending_section(ws, r, data['pending'])
    if data['notes']:
        r = add_notes_section(ws, r, data['notes'])
    # スコープ外・実装参考情報・関連する既存処理はリストが空でもヘッダ行のみ出力する
    r = add_scope_out_section(ws, r, data['scope_out'])
    r = add_impl_ref_section(ws, r, data['impl_ref'])
    r = add_existing_procs_section(ws, r, data['exist_proc'])

    if data['history']:
        add_history_sheet(wb, data['history'])

    too_long = [label for sheet in wb.worksheets for label in _row_labels(sheet, _fit_sheet(sheet))]
    changed, backup = _write_workbook(wb, out_path, crs_hash)

    print(f"{'Generated' if changed else 'Unchanged'}: {out_path}  (rows: {r - 1})")
    if backup:
        print(f"⚠️ 直された Excel を退避しました: {backup}")
    if too_long:
        print(f"⚠️ 高さの上限を超えて文が切れる行: {'、'.join(too_long)}")


def _write_workbook(wb, out_path, crs_hash):
    """人が直した Excel を退避してから書く。(書き換えたか, 退避先か None) を返す。"""
    out = Path(out_path)
    tmp = _state_path(out).with_name(f"tmp-{out.stem}.xlsx")   # openpyxl は .xlsx 以外の拡張子を読まない
    tmp.parent.mkdir(parents=True, exist_ok=True)
    try:
        wb.save(tmp)
        content = _content_hash(tmp)
        backup = None
        if out.exists():
            state = _load_state(out)
            if _is_edited(out, state):
                backup = _backup(out)
            elif state["content_sha256"] == content and state.get("format_version") == FORMAT_VERSION:
                if state.get("crs_sha256") != crs_hash:
                    _save_state(out, content, crs_hash, FORMAT_VERSION)
                return False, None
        os.replace(tmp, out)
        _save_state(out, content, crs_hash, FORMAT_VERSION)
        return True, backup
    finally:
        tmp.unlink(missing_ok=True)


# ── Entry point ──────────────────────────────────────────────────────────────

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("md_path", nargs="?", metavar="CRS_MD_PATH")
    ap.add_argument("out_path", nargs="?", metavar="OUTPUT_XLSX_PATH")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--check-edits", metavar="XLSX")
    mode.add_argument("--mark-imported", metavar="XLSX")
    ap.add_argument("--crs", metavar="CRS_MD")
    a = ap.parse_args(argv)

    xlsx = a.check_edits or a.mark_imported
    if xlsx:
        if not a.crs or a.md_path:
            ap.error("--check-edits・--mark-imported には --crs だけを付けてください")
        try:
            result = check_edits(xlsx, a.crs) if a.check_edits else mark_imported(xlsx, a.crs)
        except Exception as e:  # noqa: BLE001 — 壊れた Excel の例外は種類が決まらない
            sys.exit(f"Error: {xlsx} を処理できませんでした: {e}")
        print(json.dumps(result, ensure_ascii=False))
        return

    if not a.md_path or not a.out_path or a.crs:
        ap.error("CRS_MD_PATH と OUTPUT_XLSX_PATH を指定してください")
    if not a.out_path.lower().endswith(".xlsx"):
        sys.exit(f"Error: OUTPUT_XLSX_PATH must end with .xlsx — got: {a.out_path!r}")
    if not os.path.exists(a.md_path):
        sys.exit(f"Error: Markdown file not found: {a.md_path!r}")
    try:
        build_excel_from_md(a.md_path, a.out_path)
    except CrsStructureError as e:   # 親の無い UR・SR・SP がある。出力ファイルは書かない（前の版は残る）
        sys.exit(str(e))
    except OSError as e:   # 退避できない・書き込めない
        sys.exit(f"Error: Excel を書けませんでした: {e}")


if __name__ == "__main__":
    main()
