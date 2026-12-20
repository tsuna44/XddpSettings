"""
crs_dropped_refs.py — CRS から消えた UR・SR・SP の下流の成果物への残りの一覧・削除・コードの戻しの対象の記録

下流の成果物（CHD・TM・TSP。DSN と cross CHD は本文の言及を挙げるだけ）に `{CR}-(UR|SR|SP)-…` の形で
書かれた ID のうち、今の CRS（`03_change-requirements/CRS-{CR}.md` の「## 2.」）に無いもの（消えた ID）を
挙げ、場所ごとに扱いを分類する。共通プロシージャ「## Propagate CRS Deletions」
（`xddp-common/procedures/propagate-crs-deletions.md`）が呼ぶ。

見る: `05_architecture/{repo}/` 直下の DSN（言及だけ）、`06_design/{repo}/` の CHD インデックスと内容ファイル、
`06_design/cross/` の cross CHD（言及だけ）、`03_change-requirements/TM-{CR}.md`、
`09_test-spec/{repo}/TSP-{CR}.md`・`09_test-spec/cross/TSP-{CR}-cross.md`。
見ない（記録なので直さない）: CRS・01_requirements・02_analysis・04_specout・07_coding・08_code-review・
10_test-results、各工程の review/・work/。

場所の分類（kind）:
  delete-file  CHD 内容ファイル全体（§1 の対象範囲の UR が消え、ファイルの中に残る ID が無い）。インデックスの行も消す
  delete       消えた ID だけに紐づく行・節（CHD §2・§3 の節・§4・§7、TM §1・§2・§3、TSP §4.1 の行・§3.1〜§3.4 の TC）
  remove-id    消えた ID だけを外す（CHD §2・TM §2 の SP の一覧）
  shared       残る ID と共有する場所（CHD §7 の行、指す CHD §7 の行の一部だけが消える TSP の TC）。人が決める
  kept         shared のうち、人が残して直すと決めた場所（kept.json）
  mention      本文の言及（消さない）。CHD §4.1・§7.1 の起点が消した §4 の行のシンボルだけを指す行を含む

歯止め: CRS が無い・「## 2.」が無い・CR プレフィクスを欠く ID がある・SP が0件のとき、scan・apply は
何もせずに終了コード 1 で止まる（CRS の ID を読めないと下流のほぼ全部が消えた ID になるため）。

記録（`{CR_PATH}/03_change-requirements/work/crs-deletions/`）:
  {TODAY}-{連番}/      apply が書き換える前のファイルの退避（CR フォルダからの相対パスのまま）
  code-targets.json    コードの戻しの対象（apply --code-started のときだけ記録）。state は pending・done・human
  kept.json            人が残して直すと決めた shared の場所
  deferred.json        人が今は派生させないと決めた消えた ID
  decisions-*.json     プロシージャが書く人の決定（apply --decisions に渡す）

決定のファイル（--decisions）: {"places": {"<action の key>": "remove-id" | "keep"},
  "code": {"<コードの対象の key>": "revert" | "rewrite" | "human"}}。
  places に無い shared は keep。code に無い対象は、revert の対象なら revert、shared の対象なら human。

Usage:
  python3 crs_dropped_refs.py scan --cr-path C --cr CR --repos r1,r2[,cross]
  python3 crs_dropped_refs.py apply --cr-path C --cr CR --repos r1,r2[,cross] --ids ID1,ID2 --today D
      [--decisions FILE] [--code-started]
  python3 crs_dropped_refs.py revert-done --cr-path C --repo R --target-ids CT-1,CT-2 --state done|human --today D
  python3 crs_dropped_refs.py defer --cr-path C --ids ID1,ID2 --step S --today D

Output（stdout に JSON 1オブジェクト）:
  scan: {"ok": true, "dropped_ids": [...], "actions": [{"key", "kind", "deferred", "file", "location", "line",
         "ids", "remaining_ids"}], "code_targets": [{"key", "repo", "file", "symbol", "kind", "change", "sp_id",
         "class": "revert"|"shared", "same_file"}], "pending_code_targets": [...]}
  apply: {"ok": true, "applied_ids": [...], "backup": 退避先|null, "changed_files": [...], "deleted_files": [...],
          "kept": [...], "newly_uncovered_sps": [...], "undeferred_ids": [...], "recorded_code_targets": [...]}
  revert-done: {"ok": true, "updated": [...], "not_found": [...]}
  defer: {"ok": true, "deferred": [...]}
  ファイルのパスは CR フォルダからの相対パス。

Exit codes: 0 = 成功、1 = 入力の誤り（歯止めを含む）、2 = 使い方の誤り。
"""

import argparse
import copy
import json
import re
import shutil
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import artifact_lint  # noqa: E402
import chd_files  # noqa: E402

RECORD_DIR = Path("03_change-requirements") / "work" / "crs-deletions"
CODE_TARGETS_FILE = "code-targets.json"
KEPT_FILE = "kept.json"
DEFERRED_FILE = "deferred.json"

HEADING_RE = re.compile(r"^(#{1,6}) ")
H2_NUM_RE = re.compile(r"^## (\d+)\.")
H3_NUM_RE = re.compile(r"^### (\d+\.\d+)")
SEP_ROW_RE = re.compile(r"^\|?[\s:|\-]+\|?$")
INT_RE = re.compile(r"\d+")
HISTORY_HEADING_RE = re.compile(r"^## \d+\. 変更履歴")
VERSION_LINE_RE = re.compile(r"^(\*\*版数[：:]\*\*\s*)(\S+)(.*)$")


class InputError(Exception):
    pass


# ---------------------------------------------------------------------------
# 小さな部品
# ---------------------------------------------------------------------------

def id_re(cr: str) -> "re.Pattern":
    return re.compile(rf"(?<![0-9A-Za-z]){re.escape(cr)}-(?:UR|SR|SP)-\d+(?:[-.]\d+)*")


def tc_re(tc: str) -> "re.Pattern":
    return re.compile(rf"(?<![0-9A-Za-z\-]){re.escape(tc)}(?![0-9A-Za-z])")


def ids_in(text: str, rx) -> list:
    out = []
    for m in rx.finditer(text):
        if m.group(0) not in out:
            out.append(m.group(0))
    return out


def join_row(cells: list) -> str:
    return "| " + " | ".join(c.replace("|", r"\|") for c in cells) + " |"


def is_table_line(line: str) -> bool:
    return line.strip().startswith("|")


def is_sep_row(line: str) -> bool:
    s = line.strip()
    return s.startswith("|") and "-" in s and bool(SEP_ROW_RE.match(s))


def sections(lines: list, level: int) -> list:
    """(見出しの行, 次の同じか上の階層の見出しの行) の一覧。level は 2 か 3。"""
    heads = []
    for i, line in enumerate(lines):
        m = HEADING_RE.match(line)
        if m:
            heads.append((i, len(m.group(1))))
    out = []
    for k, (i, lv) in enumerate(heads):
        if lv != level:
            continue
        end = len(lines)
        for j, lv2 in heads[k + 1:]:
            if lv2 <= level:
                end = j
                break
        out.append((i, end))
    return out


def find_section(lines: list, rx, level: int, key: str):
    for s, e in sections(lines, level):
        m = rx.match(lines[s])
        if m and m.group(1) == key:
            return s, e
    return None


def table_in(lines: list, start: int, end: int):
    """[start, end) の最初の表（次の見出しより前）。(ヘッダーの行番号, ヘッダーのセル, データ行の行番号の一覧)。"""
    i = start + 1
    while i < end:
        if HEADING_RE.match(lines[i]):
            return None
        if is_table_line(lines[i]):
            break
        i += 1
    else:
        return None
    if i >= end:
        return None
    header_idx = i
    header = chd_files.split_row(lines[i])
    rows = []
    j = i + 1
    while j < end and is_table_line(lines[j]):
        if not is_sep_row(lines[j]):
            rows.append(j)
        j += 1
    return header_idx, header, rows


def col(header: list, *names):
    for name in names:
        for k, h in enumerate(header):
            if name == h.strip():
                return k
    for name in names:
        for k, h in enumerate(header):
            if name in h:
                return k
    return None


def remove_ids(text: str, ids, rx) -> str:
    """text から ids の ID（前後のバッククォートと区切りを含む）を外す。"""
    spans = []
    for m in rx.finditer(text):
        if m.group(0) in ids:
            s, e = m.start(), m.end()
            if s > 0 and text[s - 1] == "`" and e < len(text) and text[e] == "`":
                s, e = s - 1, e + 1
            spans.append((s, e))
    if not spans:
        return text
    out = text
    for s, e in reversed(spans):
        after = re.match(r"\s*[,、/・]\s*", out[e:])
        if after:
            out = out[:s] + out[e + after.end():]
            continue
        before = re.search(r"\s*[,、/・]\s*$", out[:s])
        if before:
            out = out[:before.start()] + out[e:]
        else:
            out = out[:s] + out[e:]
    return out.strip()


def remove_tc(text: str, tcs) -> str:
    out = text
    for tc in tcs:
        rx = tc_re(tc)
        while True:
            m = rx.search(out)
            if not m:
                break
            s, e = m.start(), m.end()
            after = re.match(r"\s*[,、/・]\s*", out[e:])
            if after:
                out = out[:s] + out[e + after.end():]
                continue
            before = re.search(r"\s*[,、/・]\s*$", out[:s])
            if before:
                out = out[:before.start()] + out[e:]
            else:
                out = out[:s] + out[e:]
    return out.strip()


def bump_version(v: str):
    try:
        d = Decimal(v)
    except InvalidOperation:
        return None
    places = len(v.split(".")[1]) if "." in v else 1
    q = Decimal(1).scaleb(-max(places, 1))
    return str((d + Decimal("0.1")).quantize(q))


# ---------------------------------------------------------------------------
# 文書（1ファイル）の編集の集まり
# ---------------------------------------------------------------------------

class Doc:
    def __init__(self, cr_path: Path, path: Path, kind: str, repo: str):
        self.path = path
        self.rel = path.resolve().relative_to(cr_path.resolve()).as_posix()
        self.kind = kind          # chd / chd-index / chd-cross / tm / tsp / dsn
        self.repo = repo
        self.lines = path.read_text(encoding="utf-8").split("\n")
        self.orig = list(self.lines)
        self.deleted = set()      # 消す行番号
        self.consumed = set()     # 分類済みの行（mention にしない）
        self.delete_file = False
        self.edit_ids = []        # 変更履歴に書く ID

    def changed(self) -> bool:
        return self.delete_file or bool(self.deleted) or self.lines != self.orig

    def add_ids(self, ids):
        for i in ids:
            if i not in self.edit_ids:
                self.edit_ids.append(i)

    def result(self) -> list:
        return [ln for k, ln in enumerate(self.lines) if k not in self.deleted]


# ---------------------------------------------------------------------------
# 解析
# ---------------------------------------------------------------------------

class Analysis:
    def __init__(self, cr_path: Path, cr: str, repos: list, selected=None, decisions=None,
                 kept=None, deferred=None):
        self.cr_path = cr_path
        self.cr = cr
        self.repos = repos
        self.rx = id_re(cr)
        self.decisions = decisions or {}
        self.kept = kept or []
        self.deferred_ids = {d["id"] for d in (deferred or [])}
        self.crs_set = read_crs_ids(cr_path, cr)
        self.docs = []
        self._load_docs()
        self.dropped = []
        for d in self.docs:
            for ln in d.lines:
                for i in ids_in(ln, self.rx):
                    if i not in self.crs_set and i not in self.dropped:
                        self.dropped.append(i)
        self.dropped.sort()
        self.selected = set(self.dropped) if selected is None else set(selected) & set(self.dropped)
        self.actions = []
        self.code_targets = []
        self.kept_new = []
        self.newly_uncovered = []
        self.chd7 = {}            # (repo, stem, 番号) -> "deleted" | "exists"
        self.chd7_ids = {}        # (repo, stem, 番号) -> その行の消えた ID
        self.chd_stems = {}       # stem -> [repo]
        self.deleted_tcs = {}     # repo -> [TC]

    # --- 読み込み -----------------------------------------------------------
    def _load_docs(self):
        cp = self.cr_path
        design = cp / "06_design"
        for repo in self.repos:
            arch = cp / "05_architecture" / repo
            if arch.is_dir():
                for f in sorted(arch.glob("*.md")):
                    if not f.name.endswith("-review.md"):
                        self.docs.append(Doc(cp, f, "dsn", repo))
            if repo == "cross":
                _, files = chd_files.resolve_chd_content_files(design, repo, self.cr)
                for f in files:
                    self.docs.append(Doc(cp, Path(f), "chd-cross", repo))
            else:
                index, files = chd_files.resolve_chd_content_files(design, repo, self.cr)
                if index is not None and index.exists():
                    self.docs.append(Doc(cp, index, "chd-index", repo))
                for f in files:
                    if Path(f).exists():
                        self.docs.append(Doc(cp, Path(f), "chd", repo))
            tsp_name = f"TSP-{self.cr}-cross.md" if repo == "cross" else f"TSP-{self.cr}.md"
            tsp = cp / "09_test-spec" / repo / tsp_name
            if tsp.exists():
                self.docs.append(Doc(cp, tsp, "tsp", repo))
        tm = cp / "03_change-requirements" / f"TM-{self.cr}.md"
        if tm.exists():
            self.docs.append(Doc(cp, tm, "tm", ""))

    def docs_of(self, kind):
        return [d for d in self.docs if d.kind == kind]

    # --- 行動の記録 ---------------------------------------------------------
    def add_action(self, doc, kind, location, line, ids, remaining=None):
        key = f"{doc.rel}::{location}"
        n = 2
        base = key
        while any(a["key"] == key for a in self.actions):
            key = f"{base}#{n}"
            n += 1
        a = {"key": key, "kind": kind, "deferred": any(i in self.deferred_ids for i in ids),
             "file": doc.rel, "location": location, "line": line.strip(),
             "ids": list(ids), "remaining_ids": list(remaining or [])}
        self.actions.append(a)
        return a

    def _eff(self, ids):
        return [i for i in ids if i in self.selected]

    def _is_kept(self, doc, location, ids):
        for k in self.kept:
            if k.get("file") == doc.rel and k.get("location") == location and set(k.get("ids", [])) == set(ids):
                return True
        return False

    def _shared(self, doc, location, line, ids, remaining):
        """shared の場所。(人の決定, action)。決定は remove-id か keep。"""
        if self._is_kept(doc, location, ids):
            return "keep", self.add_action(doc, "kept", location, line, ids, remaining)
        a = self.add_action(doc, "shared", location, line, ids, remaining)
        decision = self.decisions.get("places", {}).get(a["key"], "keep")
        if decision not in ("remove-id", "keep"):
            decision = "keep"
        if decision == "keep":
            self.kept_new.append({"file": doc.rel, "location": location, "ids": list(ids)})
        return decision, a

    # --- 全体 ---------------------------------------------------------------
    def run(self):
        if not self.dropped:
            return self
        for d in self.docs_of("chd"):
            self._chd(d)
        for d in self.docs_of("chd-index"):
            self._chd_index(d)
        self._code_targets()
        for d in self.docs_of("tsp"):
            self._tsp(d)
        for d in self.docs_of("tm"):
            self._tm(d)
        for d in self.docs:
            self._mentions(d)
        for d in self.docs:
            if d.changed() and not d.delete_file:
                self._history(d)
        return self

    # --- CHD 内容ファイル ---------------------------------------------------
    def _chd(self, d: Doc):
        L = d.lines
        stem = d.path.stem
        self.chd_stems.setdefault(stem, []).append(d.repo)
        d.sec4_rows = []    # (仕様ID, file, symbol, 種別, 変更の内容, deleted)
        # delete-file の判定: §1 の対象範囲の ID がすべて消えて（選ばれて）いて、§2〜§7 に残る ID が無い
        s1 = find_section(L, H2_NUM_RE, 2, "1")
        scope_ids, scope_line = [], None
        if s1:
            t = table_in(L, *s1)
            if t:
                for r in t[2]:
                    cells = chd_files.split_row(L[r])
                    if cells and cells[0].strip() == "対象範囲" and len(cells) > 1:
                        scope_ids = ids_in(cells[1], self.rx)
                        scope_line = r
        body_ids = []
        for num in ("2", "3", "4", "7"):
            sec = find_section(L, H2_NUM_RE, 2, num)
            if sec:
                for k in range(*sec):
                    for i in ids_in(L[k], self.rx):
                        if i not in body_ids:
                            body_ids.append(i)
        if scope_ids and all(i in self.selected for i in scope_ids) and \
                all(i in self.selected for i in body_ids):
            d.delete_file = True
            ids = sorted(set(scope_ids) | set(body_ids))
            self.add_action(d, "delete-file", "file", L[scope_line], ids)
            d.consumed.update(range(len(L)))
            d.add_ids(ids)
            # §4・§7 の行は消える（コードの戻しの対象・TSP の参照のため記録する）
            self._chd_sec4(d, force_delete=True)
            self._chd_sec7(d, force_delete=True)
            return
        self._chd_sec2(d)
        self._chd_sec3(d)
        self._chd_sec4(d)
        self._chd_sec7(d)
        self._chd_origin_mentions(d)
        if d.deleted:
            self._chd_recount(d)

    def _row_ids_action(self, d, r, cells, c, location, removable):
        """表の行の ID の列 c を見て delete / remove-id / shared を決める。戻り値は扱った ID（なければ None）。"""
        ids = ids_in(cells[c], self.rx) if c is not None and c < len(cells) else []
        dropped = [i for i in ids if i in self.dropped]
        eff = self._eff(dropped)
        if not eff:
            return None
        remaining = [i for i in ids if i not in eff]
        d.consumed.add(r)
        if not remaining:
            self.add_action(d, "delete", location, d.lines[r], eff)
            d.deleted.add(r)
            d.add_ids(eff)
            return "delete"
        if removable:
            self.add_action(d, "remove-id", location, d.lines[r], eff, remaining)
            cells[c] = remove_ids(cells[c], set(eff), self.rx)
            d.lines[r] = join_row(cells)
            d.add_ids(eff)
            return "remove-id"
        decision, _ = self._shared(d, location, d.lines[r], eff, remaining)
        if decision == "remove-id":
            cells[c] = remove_ids(cells[c], set(eff), self.rx)
            d.lines[r] = join_row(cells)
            d.add_ids(eff)
        return "shared"

    def _chd_sec2(self, d):
        sec = find_section(d.lines, H2_NUM_RE, 2, "2")
        t = sec and table_in(d.lines, *sec)
        if not t:
            return
        c = col(t[1], "対応SP番号", "対応SP")
        for r in t[2]:
            cells = chd_files.split_row(d.lines[r])
            num = cells[0] if cells else ""
            self._row_ids_action(d, r, cells, c, f"§2 #{num}", removable=True)

    def _chd_sec3(self, d):
        sec = find_section(d.lines, H2_NUM_RE, 2, "3")
        if not sec:
            return
        for s, e in sections(d.lines, 3):
            if not (sec[0] < s < sec[1]):
                continue
            ids = ids_in(d.lines[s], self.rx)
            if not ids:
                continue
            sp = ids[0]
            if sp in self.selected:
                self.add_action(d, "delete", f"§3 {sp}", d.lines[s], [sp])
                end = min(e, sec[1])
                d.deleted.update(range(s, end))
                d.consumed.update(range(s, end))
                d.add_ids([sp])

    def _chd_sec4(self, d, force_delete=False):
        sec = find_section(d.lines, H2_NUM_RE, 2, "4")
        t = sec and table_in(d.lines, *sec)
        if not t:
            return
        h = t[1]
        c_id = col(h, "仕様ID")
        c_file, c_sym = col(h, "変更ファイル"), col(h, "変更シンボル")
        c_kind, c_change = col(h, "種別"), col(h, "変更の内容")
        if c_id is None:
            return

        def cell(cells, c):
            return cells[c].strip().strip("`") if c is not None and c < len(cells) else ""

        for r in t[2]:
            cells = chd_files.split_row(d.lines[r])
            ids = ids_in(cell(cells, c_id), self.rx)
            if not ids:
                continue
            sp = ids[0]
            deleted = force_delete or sp in self.selected
            if deleted and not force_delete:
                self.add_action(d, "delete", f"§4 {sp} {cell(cells, c_file)} {cell(cells, c_sym)}", d.lines[r], [sp])
                d.deleted.add(r)
                d.consumed.add(r)
                d.add_ids([sp])
            d.sec4_rows.append({"sp_id": sp, "file": cell(cells, c_file), "symbol": cell(cells, c_sym),
                                "kind": cell(cells, c_kind), "change": cell(cells, c_change),
                                "deleted": deleted})

    def _chd_sec7(self, d, force_delete=False):
        sec = find_section(d.lines, H2_NUM_RE, 2, "7")
        t = sec and table_in(d.lines, *sec)
        if not t:
            return
        c = col(t[1], "対応SP番号", "対応SP")
        stem = d.path.stem
        for r in t[2]:
            cells = chd_files.split_row(d.lines[r])
            num = cells[0].strip() if cells else ""
            key = (d.repo, stem, num)
            ids = ids_in(cells[c], self.rx) if c is not None and c < len(cells) else []
            self.chd7_ids[key] = [i for i in ids if i in self.dropped]
            if force_delete:
                self.chd7[key] = "deleted"
                continue
            res = self._row_ids_action(d, r, cells, c, f"§7 #{num}", removable=False)
            self.chd7[key] = "deleted" if res == "delete" else "exists"

    def _chd_origin_mentions(self, d):
        removed = {x["symbol"] for x in d.sec4_rows if x["deleted"] and x["symbol"]}
        kept = {x["symbol"] for x in d.sec4_rows if not x["deleted"] and x["symbol"]}
        only = removed - kept
        if not only:
            return
        for key in ("4.1", "7.1"):
            sec = find_section(d.lines, H3_NUM_RE, 3, key)
            t = sec and table_in(d.lines, *sec)
            if not t:
                continue
            c = col(t[1], "起点")
            if c is None:
                continue
            for r in t[2]:
                cells = chd_files.split_row(d.lines[r])
                if c < len(cells) and cells[c].strip().strip("`") in only:
                    sym = cells[c].strip().strip("`")
                    sps = sorted({x["sp_id"] for x in d.sec4_rows if x["deleted"] and x["symbol"] == sym})
                    self.add_action(d, "mention", f"§{key} 起点 {sym}", d.lines[r], sps)
                    d.consumed.add(r)

    def _chd_recount(self, d):
        L = d.lines
        sec2 = find_section(L, H2_NUM_RE, 2, "2")
        t2 = sec2 and table_in(L, *sec2)
        sec1 = find_section(L, H2_NUM_RE, 2, "1")
        t1 = sec1 and table_in(L, *sec1)
        if t2 and t1:
            n = len([r for r in t2[2] if r not in d.deleted and "{" not in L[r]])
            for r in t1[2]:
                cells = chd_files.split_row(L[r])
                if cells and cells[0].strip() == "変更ファイル数" and len(cells) > 1 and INT_RE.search(cells[1]):
                    cells[1] = INT_RE.sub(str(n), cells[1], count=1)
                    L[r] = join_row(cells)

    def sp_section_count(self, d):
        sec = find_section(d.lines, H2_NUM_RE, 2, "3")
        if not sec:
            return 0
        res = d.result()
        sec = find_section(res, H2_NUM_RE, 2, "3")
        if not sec:
            return 0
        return len([1 for s, _ in sections(res, 3) if sec[0] < s < sec[1] and ids_in(res[s], self.rx)])

    # --- CHD インデックス ---------------------------------------------------
    def _chd_index(self, d: Doc):
        sec = find_section(d.lines, H2_NUM_RE, 2, "2")
        t = sec and table_in(d.lines, *sec)
        if not t:
            return
        c_ur, c_sp = col(t[1], "UR ID", "UR"), col(t[1], "SP数")
        by_path = {Path(x.path).resolve(): x for x in self.docs_of("chd") if x.repo == d.repo}
        for r in t[2]:
            cells = chd_files.split_row(d.lines[r])
            linked = []
            for cell in cells:
                for m in chd_files.MD_LINK_RE.finditer(cell):
                    p = (d.path.parent / m.group(1).strip()).resolve()
                    if p in by_path:
                        linked.append(by_path[p])
            if any(x.delete_file for x in linked):
                ids = sorted({i for x in linked for i in x.edit_ids})
                d.deleted.add(r)
                d.consumed.add(r)
                d.add_ids(ids)
                continue
            if c_ur is not None and c_ur < len(cells):
                urs = ids_in(cells[c_ur], self.rx)
                if urs and all(u in self.selected for u in urs) and not linked:
                    self.add_action(d, "delete", f"§2 {urs[0]}", d.lines[r], urs)
                    d.deleted.add(r)
                    d.consumed.add(r)
                    d.add_ids(urs)
                    continue
            changed = [x for x in linked if x.changed()]
            if changed and c_sp is not None and c_sp < len(cells) and INT_RE.search(cells[c_sp]):
                n = sum(self.sp_section_count(x) for x in linked)
                new = INT_RE.sub(str(n), cells[c_sp], count=1)
                if new != cells[c_sp]:
                    cells[c_sp] = new
                    d.lines[r] = join_row(cells)
                    d.add_ids(sorted({i for x in changed for i in x.edit_ids}))

    # --- コードの戻しの対象 -------------------------------------------------
    def _code_targets(self):
        by_repo = {}
        for d in self.docs_of("chd"):
            by_repo.setdefault(d.repo, []).extend(getattr(d, "sec4_rows", []))
        for repo, rows in by_repo.items():
            remain = [x for x in rows if not x["deleted"]]
            remain_sym = {(x["file"], x["symbol"]) for x in remain}
            remain_file = {x["file"] for x in remain}
            seen = set()
            for x in rows:
                if not x["deleted"] or not x["file"] or x["file"] == "-":
                    continue
                k = (repo, x["file"], x["symbol"], x["sp_id"])
                if k in seen:
                    continue
                seen.add(k)
                shared = (x["file"], x["symbol"]) in remain_sym
                self.code_targets.append({
                    "key": "|".join(k), "repo": repo, "file": x["file"], "symbol": x["symbol"],
                    "kind": x["kind"], "change": x["change"], "sp_id": x["sp_id"],
                    "class": "shared" if shared else "revert",
                    "same_file": (not shared) and x["file"] in remain_file,
                })

    # --- TSP ---------------------------------------------------------------
    def _tc_refs(self, cell: str):
        refs, last = [], None
        for m in re.finditer(r"(?:([A-Za-z0-9_.\-]+?)(?:\.md)?\s*)?#\s*(\d+)", cell):
            f = m.group(1)
            if f:
                last = f[:-3] if f.endswith(".md") else f
            refs.append((last, m.group(2), m.group(0).strip()))
        return refs

    def _ref_state(self, repo, stem, num):
        """TSP の対応確認項目が指す CHD §7 の行の状態: deleted / exists / missing / unknown。"""
        if stem is None:
            return "unknown", []
        for rp in [repo] + [r for r in self.chd_stems.get(stem, []) if r != repo]:
            st = self.chd7.get((rp, stem, num))
            if st:
                return st, self.chd7_ids.get((rp, stem, num), [])
        if any(d.path.stem == stem for d in self.docs_of("chd-cross")):
            return "unknown", []
        return "missing", []

    def _tsp(self, d: Doc):
        L = d.lines
        cov = self._tsp_coverage(d)   # TC -> [SP]
        deleted_tcs = []
        sec3 = find_section(L, H2_NUM_RE, 2, "3")
        if sec3:
            for s, e in sections(L, 3):
                if not (sec3[0] < s < sec3[1]):
                    continue
                t = table_in(L, s, e)
                if not t:
                    continue
                c_ref = col(t[1], "対応確認項目")
                if c_ref is None:
                    continue
                for r in t[2]:
                    cells = chd_files.split_row(L[r])
                    if not cells or c_ref >= len(cells):
                        continue
                    tc = cells[0].strip()
                    refs = self._tc_refs(cells[c_ref])
                    if not refs:
                        continue
                    states = [(ref, *self._ref_state(d.repo, ref[0], ref[1])) for ref in refs]
                    dels = [x for x in states if x[1] == "deleted"]
                    exists = [x for x in states if x[1] in ("exists", "unknown")]
                    if dels and not exists:
                        ids = sorted({i for x in dels for i in x[2]})
                        self.add_action(d, "delete", f"§3 {tc}", L[r], ids)
                        d.deleted.add(r)
                        d.consumed.add(r)
                        d.add_ids(ids)
                        deleted_tcs.append(tc)
                    elif dels and exists:
                        ids = sorted({i for x in dels for i in x[2]})
                        decision, _ = self._shared(d, f"§3 {tc}", L[r], ids, [x[0][2] for x in exists])
                        d.consumed.add(r)
                        if decision == "remove-id":
                            keep = [x[0] for x in states if x[1] != "deleted"]
                            cells[c_ref] = ", ".join(f"{f}.md #{n}" if f else f"#{n}" for f, n, _ in keep)
                            L[r] = join_row(cells)
                            d.add_ids(ids)
                    elif not dels and not exists:
                        sps = cov.get(tc, [])
                        if sps and all(i in self.selected for i in sps):
                            self.add_action(d, "delete", f"§3 {tc}", L[r], sps)
                            d.deleted.add(r)
                            d.consumed.add(r)
                            d.add_ids(sps)
                            deleted_tcs.append(tc)
                        elif any(i in self.dropped for i in sps):
                            self.add_action(d, "mention", f"§3 {tc}", L[r],
                                            [i for i in sps if i in self.dropped])
                            d.consumed.add(r)
        if deleted_tcs:
            self.deleted_tcs.setdefault(d.repo, []).extend(deleted_tcs)
        self._tsp_matrix(d, deleted_tcs)

    def _tsp_coverage(self, d: Doc) -> dict:
        sec = find_section(d.lines, H3_NUM_RE, 3, "4.1")
        t = sec and table_in(d.lines, *sec)
        cov = {}
        if not t:
            return cov
        tc_cols = [(k, h.strip()) for k, h in enumerate(t[1]) if re.match(r"^TC-\S+$", h.strip())]
        for r in t[2]:
            cells = chd_files.split_row(d.lines[r])
            ids = ids_in(cells[0], self.rx) if cells else []
            if not ids:
                continue
            for k, tc in tc_cols:
                if k < len(cells) and "○" in cells[k]:
                    cov.setdefault(tc, []).append(ids[0])
        return cov

    def _drop_columns(self, d, t, cols):
        if not cols:
            return
        r = t[0]
        while r < len(d.lines) and is_table_line(d.lines[r]):
            if r not in d.deleted:
                if is_sep_row(d.lines[r]):
                    parts = d.lines[r].strip().strip("|").split("|")
                    d.lines[r] = "|" + "|".join(p for k, p in enumerate(parts) if k not in cols) + "|"
                else:
                    cells = chd_files.split_row(d.lines[r])
                    d.lines[r] = join_row([c for k, c in enumerate(cells) if k not in cols])
            r += 1

    def _tsp_matrix(self, d: Doc, deleted_tcs):
        L = d.lines
        sec = find_section(L, H3_NUM_RE, 3, "4.1")
        t = sec and table_in(L, *sec)
        changed_41 = False
        if t:
            h = t[1]
            c_status = col(h, "網羅状況")
            before = {}
            for r in t[2]:
                cells = chd_files.split_row(L[r])
                ids = ids_in(cells[0], self.rx) if cells else []
                if not ids:
                    continue
                sp = ids[0]
                before[r] = (sp, c_status is not None and c_status < len(cells) and "✅" in cells[c_status])
                if sp in self.selected:
                    self.add_action(d, "delete", f"§4.1 {sp}", L[r], [sp])
                    d.deleted.add(r)
                    d.consumed.add(r)
                    d.add_ids([sp])
                    changed_41 = True
            drop = {k for k, x in enumerate(h) if x.strip() in deleted_tcs}
            if drop:
                changed_41 = True
                self._drop_columns(d, t, drop)
                t = table_in(L, *sec)
                h = t[1]
                c_status = col(h, "網羅状況")
                tc_cols = [k for k, x in enumerate(h) if re.match(r"^TC-\S+$", x.strip())]
                for r in t[2]:
                    if r in d.deleted or r not in before:
                        continue
                    cells = chd_files.split_row(L[r])
                    n = len([k for k in tc_cols if k < len(cells) and "○" in cells[k]])
                    if c_status is not None and c_status < len(cells):
                        cells[c_status] = f"✅ {n}件" if n else "❌ 未カバー"
                        L[r] = join_row(cells)
                        if before[r][1] and not n:
                            self.newly_uncovered.append(before[r][0])
            if changed_41:
                self._tsp_summary(d, sec)
        for key, empty in (("4.2", "❌ 未テスト"), ("4.3", "❌ 未作成")):
            sec_k = find_section(L, H3_NUM_RE, 3, key)
            tk = sec_k and table_in(L, *sec_k)
            if not tk or not deleted_tcs:
                continue
            for r in tk[2]:
                cells = chd_files.split_row(L[r])
                new = []
                for c in cells:
                    if any(tc_re(tc).search(c) for tc in deleted_tcs):
                        c2 = remove_tc(c, deleted_tcs)
                        c2 = re.sub(r"（\s*）|\(\s*\)", f"（{empty}）" if key == "4.2" else "", c2).strip()
                        c = c2 or empty
                    new.append(c)
                if new != cells:
                    L[r] = join_row(new)
        sec44 = find_section(L, H3_NUM_RE, 3, "4.4")
        t44 = sec44 and table_in(L, *sec44)
        if t44 and deleted_tcs:
            self._drop_columns(d, t44, {k for k, x in enumerate(t44[1]) if x.strip() in deleted_tcs})

    def _tsp_summary(self, d, sec):
        L = d.lines
        res_rows = []
        t = table_in(L, *sec)
        c_status = col(t[1], "網羅状況")
        for r in t[2]:
            if r in d.deleted:
                continue
            cells = chd_files.split_row(L[r])
            if cells and ids_in(cells[0], self.rx) and c_status is not None and c_status < len(cells):
                res_rows.append("✅" in cells[c_status])
        total, cov = len(res_rows), sum(res_rows)
        vals = {"SP総数": total, "カバー済みSP": cov, "未カバーSP": total - cov,
                "SP網羅率": round(cov * 100 / total) if total else 0}
        # サマリの表は §4.1 の表の後、次の見出しの前にある
        i = t[0] + 1
        while i < sec[1] and is_table_line(L[i]):
            i += 1
        st = table_in(L, i - 1, sec[1]) if i < sec[1] else None
        if not st:
            return
        for r in st[2]:
            cells = chd_files.split_row(L[r])
            if len(cells) > 1 and cells[0].strip() in vals and INT_RE.search(cells[1]):
                cells[1] = INT_RE.sub(str(vals[cells[0].strip()]), cells[1], count=1)
                L[r] = join_row(cells)

    # --- TM ----------------------------------------------------------------
    def _tm(self, d: Doc):
        L = d.lines
        removed_by_sr = {}
        sec = find_section(L, H2_NUM_RE, 2, "1")
        t = sec and table_in(L, *sec)
        non_cross = [r for r in self.repos if r != "cross"]
        if t:
            c_sp, c_sr = col(t[1], "SP ID"), col(t[1], "SR ID")
            c_repo, c_tc = col(t[1], "リポジトリ"), col(t[1], "テストケース")
            for r in t[2]:
                cells = chd_files.split_row(L[r])
                sp = ids_in(cells[c_sp], self.rx) if c_sp is not None and c_sp < len(cells) else []
                if sp and sp[0] in self.selected:
                    self.add_action(d, "delete", f"§1 {sp[0]} {r - t[0]}", L[r], [sp[0]])
                    d.deleted.add(r)
                    d.consumed.add(r)
                    d.add_ids([sp[0]])
                    if c_sr is not None and c_sr < len(cells):
                        for sr in ids_in(cells[c_sr], self.rx):
                            removed_by_sr.setdefault(sr, set()).add(sp[0])
                    continue
                if c_tc is not None and c_tc < len(cells):
                    repo = cells[c_repo].strip() if c_repo is not None and c_repo < len(cells) else ""
                    if not repo and len(non_cross) == 1:
                        repo = non_cross[0]
                    tcs = self.deleted_tcs.get(repo, [])
                    if tcs and any(tc_re(tc).search(cells[c_tc]) for tc in tcs):
                        cells[c_tc] = remove_tc(cells[c_tc], tcs) or "-"
                        L[r] = join_row(cells)
                        d.add_ids(sorted({i for a in self.actions if a["file"].startswith("09_test-spec/")
                                          and a["kind"] == "delete" for i in a["ids"]}))
        sec2 = find_section(L, H2_NUM_RE, 2, "2")
        t2 = sec2 and table_in(L, *sec2)
        if t2:
            c = col(t2[1], "修正SP一覧", "修正SP")
            for r in t2[2]:
                cells = chd_files.split_row(L[r])
                if c is None or c >= len(cells):
                    continue
                ids = ids_in(cells[c], self.rx)
                eff = self._eff([i for i in ids if i in self.dropped])
                if not eff:
                    continue
                remaining = [i for i in ids if i not in eff]
                d.consumed.add(r)
                d.add_ids(eff)
                if len(remaining) <= 1:
                    self.add_action(d, "delete", f"§2 {cells[0].strip()}", L[r], eff, remaining)
                    d.deleted.add(r)
                else:
                    self.add_action(d, "remove-id", f"§2 {cells[0].strip()}", L[r], eff, remaining)
                    cells[c] = remove_ids(cells[c], set(eff), self.rx)
                    L[r] = join_row(cells)
        sec3 = find_section(L, H2_NUM_RE, 2, "3")
        t3 = sec3 and table_in(L, *sec3)
        if t3:
            c_sr, c_n = col(t3[1], "SR ID"), col(t3[1], "対応SP数")
            for r in t3[2]:
                cells = chd_files.split_row(L[r])
                sr = ids_in(cells[c_sr], self.rx) if c_sr is not None and c_sr < len(cells) else []
                if not sr:
                    continue
                if sr[0] in self.selected:
                    self.add_action(d, "delete", f"§3 {sr[0]}", L[r], [sr[0]])
                    d.deleted.add(r)
                    d.consumed.add(r)
                    d.add_ids([sr[0]])
                elif sr[0] in removed_by_sr and c_n is not None and c_n < len(cells):
                    m = INT_RE.search(cells[c_n])
                    if m:
                        n = max(0, int(m.group(0)) - len(removed_by_sr[sr[0]]))
                        cells[c_n] = INT_RE.sub(str(n), cells[c_n], count=1)
                        L[r] = join_row(cells)

    # --- 本文の言及 ----------------------------------------------------------
    def _mentions(self, d: Doc):
        hist = None
        for s, e in sections(d.lines, 2):
            if HISTORY_HEADING_RE.match(d.lines[s]):
                hist = (s, e)
        for k, ln in enumerate(d.lines):
            if k in d.consumed or k in d.deleted:
                continue
            if hist and hist[0] <= k < hist[1]:
                continue
            ids = [i for i in ids_in(ln, self.rx) if i in self.dropped]
            if ids:
                self.add_action(d, "mention", f"L{k + 1}", ln, ids)

    # --- 変更履歴 ------------------------------------------------------------
    def _history(self, d: Doc):
        L = d.lines
        ids = d.edit_ids or sorted(self.selected)
        hist = None
        for s, e in sections(L, 2):
            if HISTORY_HEADING_RE.match(L[s]):
                hist = (s, e)
        new_ver = None
        for k, ln in enumerate(L):
            m = VERSION_LINE_RE.match(ln)
            if m:
                new_ver = bump_version(m.group(2))
                break
        t = hist and table_in(L, *hist)
        if t:
            h = t[1]
            c_ver = col(h, "版数")
            last = [r for r in t[2] if r not in d.deleted]
            if last and c_ver is not None:
                cells = chd_files.split_row(L[last[-1]])
                if c_ver < len(cells):
                    v = bump_version(cells[c_ver].strip())
                    if v:
                        new_ver = v
            row = []
            text = f"CRS から消えた {'、'.join(ids)} の設計を削除（{self.today}）"
            for name in h:
                n = name.strip()
                row.append({"版数": new_ver or "-", "日付": self.today, "変更者": "AI",
                            "変更内容": text}.get(n, "-"))
            insert_at = (last[-1] if last else t[0] + 1)
            L.insert(insert_at + 1, join_row(row))
            # 行を足したので、それより後ろの消す行番号をずらす
            d.deleted = {x + 1 if x > insert_at else x for x in d.deleted}
        if new_ver:
            for k, ln in enumerate(L):
                m = VERSION_LINE_RE.match(ln)
                if m:
                    L[k] = f"{m.group(1)}{new_ver}{m.group(3)}"
                    break

    today = ""


# ---------------------------------------------------------------------------
# CRS
# ---------------------------------------------------------------------------

def read_crs_ids(cr_path: Path, cr: str) -> set:
    crs = cr_path / "03_change-requirements" / f"CRS-{cr}.md"
    if not crs.exists():
        raise InputError(f"CRS が見つかりません: {crs}")
    lines = crs.read_text(encoding="utf-8").split("\n")
    if not any(re.match(r"^## 2\.", ln) for ln in lines):
        raise InputError(f"CRS に「## 2.」の節がありません: {crs}")
    got = artifact_lint.crs_ids(lines)
    if got["cr_missing"]:
        raise InputError("CRS に CR プレフィクスを欠く ID があります（CRS の ID を読めないので派生を行いません）: "
                         + ", ".join(got["cr_missing"]))
    if not got["sp"]:
        raise InputError(f"CRS の SP が0件です（CRS の ID を読めないので派生を行いません）: {crs}")
    return set(got["ur"]) | set(got["sr"]) | set(got["sp"])


# ---------------------------------------------------------------------------
# 記録
# ---------------------------------------------------------------------------

def _record_dir(cr_path: Path) -> Path:
    return cr_path / RECORD_DIR


def _load(cr_path: Path, name: str) -> list:
    p = _record_dir(cr_path) / name
    if not p.exists():
        return []
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise InputError(f"記録のファイルを読めません: {p}: {e}")
    return data if isinstance(data, list) else []


def _save(cr_path: Path, name: str, data: list) -> None:
    d = _record_dir(cr_path)
    d.mkdir(parents=True, exist_ok=True)
    (d / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _split(raw: str) -> list:
    return [s.strip() for s in (raw or "").split(",") if s.strip()]


# ---------------------------------------------------------------------------
# サブコマンド
# ---------------------------------------------------------------------------

def _out(obj) -> None:
    print(json.dumps(obj, ensure_ascii=False))


def _analysis(args, selected=None, decisions=None) -> Analysis:
    cr_path = Path(args.cr_path)
    if not cr_path.is_dir():
        raise InputError(f"CR フォルダが見つかりません: {cr_path}")
    a = Analysis(cr_path, args.cr, _split(args.repos), selected=selected, decisions=decisions,
                 kept=_load(cr_path, KEPT_FILE), deferred=_load(cr_path, DEFERRED_FILE))
    a.today = getattr(args, "today", "") or ""
    return a.run()


def cmd_scan(args) -> None:
    a = _analysis(args)
    pending = [t for t in _load(Path(args.cr_path), CODE_TARGETS_FILE) if t.get("state") == "pending"]
    _out({"ok": True, "dropped_ids": a.dropped, "actions": a.actions,
          "code_targets": a.code_targets, "pending_code_targets": pending})


def cmd_apply(args) -> None:
    cr_path = Path(args.cr_path)
    decisions = {}
    if args.decisions:
        p = Path(args.decisions)
        if not p.exists():
            raise InputError(f"決定のファイルが見つかりません: {p}")
        try:
            decisions = json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            raise InputError(f"決定のファイルを読めません: {p}: {e}")
    ids = _split(args.ids)
    a = _analysis(args, selected=ids, decisions=decisions)
    changed = [d for d in a.docs if d.changed()]
    backup = None
    if changed:
        base = _record_dir(cr_path)
        n = 1
        while (base / f"{args.today}-{n}").exists():
            n += 1
        backup_dir = base / f"{args.today}-{n}"
        for d in changed:
            dst = backup_dir / d.rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(d.path, dst)
        backup = backup_dir.relative_to(cr_path).as_posix()
        for d in changed:
            if d.delete_file:
                d.path.unlink()
            else:
                d.path.write_text("\n".join(d.result()), encoding="utf-8")
    # kept
    kept = _load(cr_path, KEPT_FILE)
    kept_added = []
    for k in a.kept_new:
        if not any(x.get("file") == k["file"] and x.get("location") == k["location"]
                   and set(x.get("ids", [])) == set(k["ids"]) for x in kept):
            rec = dict(k, date=args.today)
            kept.append(rec)
            kept_added.append(rec)
    if kept_added:
        _save(cr_path, KEPT_FILE, kept)
    # deferred
    deferred = _load(cr_path, DEFERRED_FILE)
    applied = sorted(a.selected)
    undeferred = sorted({x["id"] for x in deferred if x["id"] in applied})
    if undeferred:
        _save(cr_path, DEFERRED_FILE, [x for x in deferred if x["id"] not in applied])
    # code targets
    recorded = []
    if args.code_started and a.code_targets:
        records = _load(cr_path, CODE_TARGETS_FILE)
        code_dec = decisions.get("code", {}) if isinstance(decisions, dict) else {}
        n = max([int(x["id"].split("-")[1]) for x in records if re.match(r"^CT-\d+$", x.get("id", ""))] or [0])
        for t in a.code_targets:
            if any(x.get("key") == t["key"] for x in records):
                continue
            dec = code_dec.get(t["key"], "revert" if t["class"] == "revert" else "human")
            if dec not in ("revert", "rewrite", "human"):
                dec = "human"
            n += 1
            rec = dict(t, id=f"CT-{n}", decision=dec, state="human" if dec == "human" else "pending",
                       recorded=args.today)
            records.append(rec)
            recorded.append(rec)
        if recorded:
            _save(cr_path, CODE_TARGETS_FILE, records)
    _out({"ok": True, "applied_ids": applied, "backup": backup,
          "changed_files": [d.rel for d in changed if not d.delete_file],
          "deleted_files": [d.rel for d in changed if d.delete_file],
          "kept": kept_added, "newly_uncovered_sps": sorted(set(a.newly_uncovered)),
          "undeferred_ids": undeferred, "recorded_code_targets": recorded})


def cmd_revert_done(args) -> None:
    cr_path = Path(args.cr_path)
    records = _load(cr_path, CODE_TARGETS_FILE)
    want = _split(args.target_ids)
    updated = []
    for r in records:
        if r.get("id") in want and r.get("repo") == args.repo:
            r["state"] = args.state
            r["state_date"] = args.today
            updated.append(r["id"])
    if updated:
        _save(cr_path, CODE_TARGETS_FILE, records)
    _out({"ok": True, "updated": updated, "not_found": [i for i in want if i not in updated]})


def cmd_defer(args) -> None:
    cr_path = Path(args.cr_path)
    deferred = _load(cr_path, DEFERRED_FILE)
    have = {x["id"] for x in deferred}
    for i in _split(args.ids):
        if i not in have:
            deferred.append({"id": i, "date": args.today, "step": args.step})
            have.add(i)
    _save(cr_path, DEFERRED_FILE, deferred)
    _out({"ok": True, "deferred": deferred})


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("scan")
    p.add_argument("--cr-path", required=True)
    p.add_argument("--cr", required=True)
    p.add_argument("--repos", required=True)
    p.set_defaults(func=cmd_scan)

    p = sub.add_parser("apply")
    p.add_argument("--cr-path", required=True)
    p.add_argument("--cr", required=True)
    p.add_argument("--repos", required=True)
    p.add_argument("--ids", required=True)
    p.add_argument("--today", required=True)
    p.add_argument("--decisions", default=None)
    p.add_argument("--code-started", action="store_true")
    p.set_defaults(func=cmd_apply)

    p = sub.add_parser("revert-done")
    p.add_argument("--cr-path", required=True)
    p.add_argument("--repo", required=True)
    p.add_argument("--target-ids", required=True)
    p.add_argument("--state", required=True, choices=["done", "human"])
    p.add_argument("--today", required=True)
    p.set_defaults(func=cmd_revert_done)

    p = sub.add_parser("defer")
    p.add_argument("--cr-path", required=True)
    p.add_argument("--ids", required=True)
    p.add_argument("--step", required=True)
    p.add_argument("--today", required=True)
    p.set_defaults(func=cmd_defer)
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        args.func(args)
    except InputError as e:
        print(str(e), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
