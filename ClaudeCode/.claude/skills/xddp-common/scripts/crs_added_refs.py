"""
crs_added_refs.py — CRS に足した SP の下流の成果物（CHD・TSP・コード）への未反映の一覧と、表の行の追加・数え直し・記録

今の CRS（`03_change-requirements/CRS-{CR}.md` の「## 2.」）の SP のうち、下流にまだ入っていないものを挙げる。
CHD・TSP・コードの本文は書かない（LLM が書く）。共通プロシージャ「## Propagate CRS Changes」
（`xddp-common/procedures/propagate-crs-changes.md`）が呼ぶ。

足した SP の種類（scan）:
  chd   どの repo の CHD §4 にも仕様ID として現れない SP（変更ファイルが `-` の行も「現れる」に数える）。
        どれかの repo の CHD インデックスがあるときだけ見る。not-needed.json の SP は外す
  tsp   repo の CHD §4 に変更ファイルが `-` でない行があり、その repo の TSP §4.1 に行が無い SP。
        TSP がある repo だけ見る
  code  code-pending.json の state が pending の SP
cross の CHD・TSP は見ない。

chd の SP ごとに:
  new_ur           SP の親の UR がどの repo の CHD インデックスにも無い
  repo_candidates  new_ur なら CHD インデックスのあるすべての repo。それ以外は、
                   1. --hints の根拠の repo  2. 同じ UR の他の SP が §4 に変更の行を持つ repo がちょうど1つならそれ
                   3. 決まらなければ []（人に尋ねる）
  targets          repo ごとの置き先 {"repo", "file", "mode", "source_files"}。mode は
                   new-ur（CHD-{UR}.md を作る）、backfill（既存のバッチに足す。根拠のファイルがその UR の
                   バッチならそこ、それ以外は最後のバッチの §3 の SP 節が --max-sp-per-file 未満ならそこ）、
                   new-batch（最後のバッチが満杯か、その repo に UR のバッチが無い）。
                   source_files は ID の無い設計がありうる今の CHD のファイル（根拠のファイルで、target 以外のもの）
  deferred         deferred.json にある

歯止め: CRS が無い・「## 2.」が無い・CR プレフィクスを欠く ID がある・SP が0件のとき、終了コード 1 で止まる
（`crs_dropped_refs.read_crs_ids` と同じ）。

記録（`{CR_PATH}/03_change-requirements/work/crs-additions/`）:
  {TODAY}-{連番}/     書き換える前のファイルの退避（CR フォルダからの相対パスのまま）。index-add・index-recount・
                      tm-add は自分で写す。designer・test-writer が書き換えるファイルは backup で写す
  not-needed.json     人が CHD に入れない（設計は要らない）と決めた SP
  deferred.json       人が今は派生させないと決めた SP
  code-pending.json   工程7 より後に CHD に入れた SP のコードの状態（pending・done・human・superseded）
  hints.json          プロシージャが書く根拠（scan --hints に渡す）

根拠のファイル（--hints）: {"<SP-ID>": [{"repo": r, "file": "CHD-…md", "section": "§3.2"}, …]}。
  file は CHD インデックスのリンクのファイル名と突き合わせる。

Usage:
  python3 crs_added_refs.py scan --cr-path C --cr CR --repos r1,r2 --max-sp-per-file N [--hints FILE]
  python3 crs_added_refs.py index-add --cr-path C --cr CR --repo R --ur UR --file NAME --today D
  python3 crs_added_refs.py index-recount --cr-path C --cr CR --repo R --today D
  python3 crs_added_refs.py tm-add --cr-path C --cr CR --repos r1,r2 --sp-ids SP1,SP2 --today D
  python3 crs_added_refs.py mark --cr-path C --sp-ids SP1,SP2 --as not-needed|deferred --step S --today D
  python3 crs_added_refs.py code-record --cr-path C --repo R --sp-ids SP1,SP2 --today D
  python3 crs_added_refs.py code-done --cr-path C --repo R --sp-ids SP1,SP2 --state done|human|superseded --today D
  python3 crs_added_refs.py backup --cr-path C --files F1,F2 --today D

Output（stdout に JSON 1オブジェクト）:
  scan: {"ok": true, "chd": [{"sp_id", "title", "sr_id", "ur_id", "new_ur", "repo_candidates", "targets",
         "deferred"}], "tsp": [{"repo", "sp_ids", "deferred_sp_ids"}], "code": [{"repo", "sp_id", "recorded"}]}
  index-add・index-recount・tm-add: {"ok": true, "changed": bool, "backup": 退避先|null, ...}
  mark: {"ok": true, "recorded": [...]}  code-record・code-done: {"ok": true, "updated": [...]}
  backup: {"ok": true, "backup": 退避先|null, "missing": [...]}
  ファイルのパスは CR フォルダからの相対パス。

Exit codes: 0 = 成功、1 = 入力の誤り（歯止めを含む）、2 = 使い方の誤り。
"""

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import chd_files  # noqa: E402
import crs_dropped_refs  # noqa: E402
import crs_model  # noqa: E402
import md_tables as mt  # noqa: E402
from crs_dropped_refs import InputError, id_re, ids_in  # noqa: E402

RECORD_DIR = Path("03_change-requirements") / "work" / "crs-additions"
NOT_NEEDED_FILE = "not-needed.json"
DEFERRED_FILE = "deferred.json"
CODE_PENDING_FILE = "code-pending.json"
BATCH_NAME_RE = re.compile(r"^CHD-(.+?)(?:-(\d+))?\.md$")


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


def _rel(cr_path: Path, p: Path) -> str:
    return p.resolve().relative_to(cr_path.resolve()).as_posix()


def _backup(cr_path: Path, files: list, today: str):
    """files（Path）を {today}-{連番}/ に写す。退避先（CR フォルダからの相対パス）を返す。"""
    files = [f for f in files if f.exists()]
    if not files:
        return None
    base = _record_dir(cr_path)
    n = 1
    while (base / f"{today}-{n}").exists():
        n += 1
    dst_dir = base / f"{today}-{n}"
    for f in files:
        dst = dst_dir / _rel(cr_path, f)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, dst)
    return dst_dir.relative_to(cr_path).as_posix()


# ---------------------------------------------------------------------------
# CRS
# ---------------------------------------------------------------------------

class Crs:
    """今の CRS の SP（出現順）と親の SR・UR、タイトル。"""

    def __init__(self, cr_path: Path, cr: str):
        crs_dropped_refs.read_crs_ids(cr_path, cr)   # 歯止め
        path = cr_path / "03_change-requirements" / f"CRS-{cr}.md"
        data = crs_model.parse_crs_md(str(path))
        self.sps = []            # SP-ID（出現順）
        self.sp_title = {}
        self.sp_sr = {}
        self.sp_ur = {}
        self.ur_title = {}
        self.sr_title = {}
        self.sr_sps = {}         # SR -> [SP]
        self.ur_sps = {}         # UR -> [SP]
        self.sr_ur = {}
        for u in data["urs"]:
            self.ur_title[u.ur_id] = u.title
            groups = [(s.sr_id, s.title, s.sp_list) for s in u.sr_list]
            if u.direct_sp_list:
                groups.append(("", "", u.direct_sp_list))
            for sr_id, sr_title, sp_list in groups:
                if sr_id:
                    self.sr_title[sr_id] = sr_title
                    self.sr_ur[sr_id] = u.ur_id
                    self.sr_sps.setdefault(sr_id, [])
                for sp in sp_list:
                    if sp.sp_id in self.sp_title:
                        continue
                    self.sps.append(sp.sp_id)
                    self.sp_title[sp.sp_id] = sp.title
                    self.sp_sr[sp.sp_id] = sr_id
                    self.sp_ur[sp.sp_id] = u.ur_id
                    self.ur_sps.setdefault(u.ur_id, []).append(sp.sp_id)
                    if sr_id:
                        self.sr_sps[sr_id].append(sp.sp_id)


# ---------------------------------------------------------------------------
# CHD
# ---------------------------------------------------------------------------

def _sp_sections(lines: list, rx) -> list:
    """§3 の `### ` の見出しのうち SP-ID を持つものの SP-ID（出現順）。"""
    sec = mt.find_section(lines, mt.H2_NUM_RE, 2, "3")
    if not sec:
        return []
    out = []
    for s, _ in mt.sections(lines, 3):
        if sec[0] < s < sec[1]:
            ids = ids_in(lines[s], rx)
            if ids:
                out.append(ids[0])
    return out


def _sec4_rows(lines: list, rx) -> list:
    """CHD §4 の行: [{"sp_id", "file", "symbol"}]。"""
    sec = mt.find_section(lines, mt.H2_NUM_RE, 2, "4")
    t = sec and mt.table_in(lines, *sec)
    if not t:
        return []
    c_id, c_file, c_sym = mt.col(t[1], "仕様ID"), mt.col(t[1], "変更ファイル"), mt.col(t[1], "変更シンボル")
    if c_id is None:
        return []
    out = []
    for r in t[2]:
        cells = mt.split_row(lines[r])

        def cell(c):
            return cells[c].strip().strip("`") if c is not None and c < len(cells) else ""

        ids = ids_in(cell(c_id), rx)
        if ids:
            out.append({"sp_id": ids[0], "file": cell(c_file) or "-", "symbol": cell(c_sym) or "-"})
    return out


class RepoChd:
    def __init__(self, cr_path: Path, cr: str, repo: str):
        self.repo = repo
        self.rx = id_re(cr)
        design = cr_path / "06_design"
        self.index, files = chd_files.resolve_chd_content_files(design, repo, cr)
        self.has_index = self.index is not None and self.index.exists()
        self.files = [Path(f) for f in files if Path(f).exists()]
        self.ur_files = {}       # UR -> [Path]（インデックスの順）
        self.index_urs = set()
        if self.has_index:
            lines = self.index.read_text(encoding="utf-8").split("\n")
            sec = mt.find_section(lines, mt.H2_NUM_RE, 2, "2")
            t = sec and mt.table_in(lines, *sec)
            if t:
                c_ur = mt.col(t[1], "UR ID", "UR")
                for r in t[2]:
                    cells = mt.split_row(lines[r])
                    urs = ids_in(cells[c_ur], self.rx) if c_ur is not None and c_ur < len(cells) else []
                    if not urs:
                        continue
                    self.index_urs.add(urs[0])
                    for c in cells:
                        for m in chd_files.MD_LINK_RE.finditer(c):
                            p = (self.index.parent / m.group(1).strip()).resolve()
                            self.ur_files.setdefault(urs[0], []).append(p)
        self.rows = []           # §4 の行（全ファイル）
        self.sections = {}       # Path -> [SP]（§3）
        for f in self.files:
            lines = f.read_text(encoding="utf-8").split("\n")
            self.rows.extend(_sec4_rows(lines, self.rx))
            self.sections[f.resolve()] = _sp_sections(lines, self.rx)

    def sps_any(self) -> set:
        return {x["sp_id"] for x in self.rows}

    def sps_changed(self) -> set:
        return {x["sp_id"] for x in self.rows if x["file"] not in ("", "-")}

    def by_name(self, name: str):
        for f in self.files:
            if f.name == name:
                return f.resolve()
        return None


def _next_batch_name(ur: str, files: list) -> str:
    nums = []
    for f in files:
        m = BATCH_NAME_RE.match(Path(f).name)
        if m and m.group(1) == ur:
            nums.append(int(m.group(2)) if m.group(2) else 1)
    return f"CHD-{ur}-{(max(nums) if nums else 1) + 1}.md"


# ---------------------------------------------------------------------------
# scan
# ---------------------------------------------------------------------------

def _tsp_sps(path: Path, rx) -> set:
    lines = path.read_text(encoding="utf-8").split("\n")
    sec = mt.find_section(lines, mt.H3_NUM_RE, 3, "4.1")
    t = sec and mt.table_in(lines, *sec)
    out = set()
    if t:
        for r in t[2]:
            cells = mt.split_row(lines[r])
            ids = ids_in(cells[0], rx) if cells else []
            if ids:
                out.add(ids[0])
    return out


def scan(cr_path: Path, cr: str, repos: list, max_sp: int, hints: dict) -> dict:
    crs = Crs(cr_path, cr)
    rx = id_re(cr)
    repos = [r for r in repos if r != "cross"]
    chds = {r: RepoChd(cr_path, cr, r) for r in repos}
    not_needed = {x.get("id") for x in _load(cr_path, NOT_NEEDED_FILE)}
    deferred = {x.get("id") for x in _load(cr_path, DEFERRED_FILE)}
    indexed = [r for r in repos if chds[r].has_index]

    out_chd = []
    if indexed:
        in_chd = set()
        for r in indexed:
            in_chd |= chds[r].sps_any()
        index_urs = set()
        for r in indexed:
            index_urs |= chds[r].index_urs
        for sp in crs.sps:
            if sp in in_chd or sp in not_needed:
                continue
            ur = crs.sp_ur[sp]
            new_ur = ur not in index_urs
            sp_hints = [h for h in (hints.get(sp) or []) if isinstance(h, dict) and h.get("repo") in indexed]
            if new_ur:
                cands = list(indexed)
            else:
                cands = []
                for h in sp_hints:
                    if h["repo"] not in cands:
                        cands.append(h["repo"])
                if not cands:
                    others = [s for s in crs.ur_sps.get(ur, []) if s != sp]
                    rs = [r for r in indexed if any(s in chds[r].sps_changed() for s in others)]
                    if len(rs) == 1:
                        cands = rs
            targets = []
            for r in cands:
                c = chds[r]
                hint_files = []
                for h in sp_hints:
                    if h["repo"] == r and h.get("file"):
                        p = c.by_name(Path(h["file"]).name)
                        if p and p not in hint_files:
                            hint_files.append(p)
                ur_files = [p for p in c.ur_files.get(ur, []) if p.exists()]
                if new_ur:
                    target, mode = c.index.parent / f"CHD-{ur}.md", "new-ur"
                else:
                    in_ur = [p for p in hint_files if p in ur_files]
                    if in_ur:
                        target, mode = in_ur[0], "backfill"
                    elif ur_files and len(c.sections.get(ur_files[-1], [])) < max_sp:
                        target, mode = ur_files[-1], "backfill"
                    elif ur_files:
                        target, mode = c.index.parent / _next_batch_name(ur, c.ur_files.get(ur, [])), "new-batch"
                    else:
                        target, mode = c.index.parent / f"CHD-{ur}.md", "new-batch"
                sources = [p for p in hint_files if p != target.resolve()]
                targets.append({"repo": r, "file": _rel_or_name(cr_path, target), "mode": mode,
                                "source_files": [_rel(cr_path, p) for p in sources]})
            out_chd.append({"sp_id": sp, "title": crs.sp_title.get(sp, ""), "sr_id": crs.sp_sr.get(sp, ""),
                            "ur_id": ur, "new_ur": new_ur, "repo_candidates": cands, "targets": targets,
                            "deferred": sp in deferred})

    out_tsp = []
    for r in repos:
        tsp = cr_path / "09_test-spec" / r / f"TSP-{cr}.md"
        if not tsp.exists():
            continue
        have = _tsp_sps(tsp, rx)
        changed = chds[r].sps_changed()
        missing = [sp for sp in crs.sps if sp in changed and sp not in have]
        if missing:
            out_tsp.append({"repo": r, "sp_ids": missing, "deferred_sp_ids": [s for s in missing if s in deferred]})

    out_code = [{"repo": x.get("repo"), "sp_id": x.get("sp_id"), "recorded": x.get("recorded", "")}
                for x in _load(cr_path, CODE_PENDING_FILE) if x.get("state") == "pending"]
    return {"ok": True, "chd": out_chd, "tsp": out_tsp, "code": out_code}


def _rel_or_name(cr_path: Path, p: Path) -> str:
    return (p.parent.resolve() / p.name).relative_to(cr_path.resolve()).as_posix()


# ---------------------------------------------------------------------------
# index-add・index-recount
# ---------------------------------------------------------------------------

def _index_table(lines: list):
    sec = mt.find_section(lines, mt.H2_NUM_RE, 2, "2")
    return sec and mt.table_in(lines, *sec)


def index_add(cr_path: Path, cr: str, repo: str, ur: str, name: str, today: str) -> dict:
    crs = Crs(cr_path, cr)
    rx = id_re(cr)
    index = cr_path / "06_design" / repo / f"CHD-{cr}.md"
    if not index.exists():
        raise InputError(f"CHD インデックスが見つかりません: {index}")
    lines = index.read_text(encoding="utf-8").split("\n")
    t = _index_table(lines)
    if not t:
        raise InputError(f"CHD インデックスに「## 2.」の表がありません: {index}")
    header = t[1]
    for r in t[2]:
        if any(Path(m.group(1).strip()).name == name for m in chd_files.MD_LINK_RE.finditer(lines[r])):
            return {"ok": True, "changed": False, "backup": None, "file": _rel(cr_path, index)}
    c_ur, c_batch = mt.col(header, "UR ID", "UR"), mt.col(header, "バッチ")
    ur_rows = [r for r in t[2]
               if c_ur is not None and ids_in(mt.split_row(lines[r])[c_ur] if c_ur < len(mt.split_row(lines[r])) else "", rx)[:1] == [ur]]
    content = cr_path / "06_design" / repo / name
    n_sp = len(_sp_sections(content.read_text(encoding="utf-8").split("\n"), rx)) if content.exists() else 0
    row = []
    for h in header:
        n = h.strip()
        if n in ("UR ID", "UR"):
            row.append(ur)
        elif n == "UR名":
            row.append(crs.ur_title.get(ur, "-"))
        elif n == "バッチ":
            row.append("-")
        elif n == "SP数":
            row.append(str(n_sp))
        elif n == "ファイル":
            row.append(f"[{name}](./{name})")
        elif n == "該当変更":
            row.append("なし")
        else:
            row.append("-")
    backup = _backup(cr_path, [index], today)
    at = (ur_rows[-1] if ur_rows else t[2][-1] if t[2] else t[0] + 1) + 1
    lines.insert(at, mt.join_row(row))
    ur_rows = [x + 1 if x >= at else x for x in ur_rows] + [at]
    ur_rows.sort()
    if c_batch is not None and len(ur_rows) > 1:
        for k, r in enumerate(ur_rows, 1):
            cells = mt.split_row(lines[r])
            if c_batch < len(cells):
                cells[c_batch] = f"{k}/{len(ur_rows)}"
                lines[r] = mt.join_row(cells)
    mt.add_history(lines, f"CRS に足した SP の設計のファイル {name} を追加（{today}）", today)
    index.write_text("\n".join(lines), encoding="utf-8")
    return {"ok": True, "changed": True, "backup": backup, "file": _rel(cr_path, index)}


def index_recount(cr_path: Path, cr: str, repo: str, today: str) -> dict:
    rx = id_re(cr)
    index = cr_path / "06_design" / repo / f"CHD-{cr}.md"
    if not index.exists():
        raise InputError(f"CHD インデックスが見つかりません: {index}")
    lines = index.read_text(encoding="utf-8").split("\n")
    t = _index_table(lines)
    if not t:
        raise InputError(f"CHD インデックスに「## 2.」の表がありません: {index}")
    c_sp = mt.col(t[1], "SP数")
    new_lines = list(lines)
    updated = []
    if c_sp is not None:
        for r in t[2]:
            cells = mt.split_row(lines[r])
            files = [(index.parent / m.group(1).strip()) for m in chd_files.MD_LINK_RE.finditer(lines[r])]
            files = [f for f in files if f.exists()]
            if not files or c_sp >= len(cells) or not mt.INT_RE.search(cells[c_sp]):
                continue
            n = sum(len(_sp_sections(f.read_text(encoding="utf-8").split("\n"), rx)) for f in files)
            new = mt.INT_RE.sub(str(n), cells[c_sp], count=1)
            if new != cells[c_sp]:
                cells[c_sp] = new
                new_lines[r] = mt.join_row(cells)
                updated.append(files[0].name)
    if not updated:
        return {"ok": True, "changed": False, "backup": None, "updated": []}
    backup = _backup(cr_path, [index], today)
    mt.add_history(new_lines, f"SP数を数え直した（CRS に足した SP の設計を追加。{'、'.join(updated)}）（{today}）", today)
    index.write_text("\n".join(new_lines), encoding="utf-8")
    return {"ok": True, "changed": True, "backup": backup, "updated": updated}


# ---------------------------------------------------------------------------
# tm-add
# ---------------------------------------------------------------------------

def tm_add(cr_path: Path, cr: str, repos: list, sp_ids: list, today: str) -> dict:
    tm = cr_path / "03_change-requirements" / f"TM-{cr}.md"
    if not tm.exists():
        return {"ok": True, "changed": False, "backup": None, "added": []}
    crs = Crs(cr_path, cr)
    rx = id_re(cr)
    repos = [r for r in repos if r != "cross"]
    chds = {r: RepoChd(cr_path, cr, r) for r in repos}
    lines = tm.read_text(encoding="utf-8").split("\n")
    orig = list(lines)

    # §1
    sec = mt.find_section(lines, mt.H2_NUM_RE, 2, "1")
    t = sec and mt.table_in(lines, *sec)
    if not t:
        raise InputError(f"TM に「## 1.」の表がありません: {tm}")
    h = t[1]
    c_sp, c_sr, c_ur = mt.col(h, "SP ID"), mt.col(h, "SR ID"), mt.col(h, "UR ID")
    c_repo, c_file, c_sym = mt.col(h, "リポジトリ"), mt.col(h, "変更ファイル"), mt.col(h, "変更シンボル")

    def row_sp(r):
        cells = mt.split_row(lines[r])
        return (ids_in(cells[c_sp], rx)[:1] or [""])[0] if c_sp is not None and c_sp < len(cells) else ""

    def row_file(r):
        cells = mt.split_row(lines[r])
        return cells[c_file].strip().strip("`") if c_file is not None and c_file < len(cells) else ""

    added = []
    for sp in [s for s in crs.sps if s in sp_ids]:
        groups = {}
        for r in repos:
            for x in chds[r].rows:
                if x["sp_id"] == sp and x["file"] not in ("", "-"):
                    groups.setdefault((r, x["file"]), [])
                    if x["symbol"] not in groups[(r, x["file"])]:
                        groups[(r, x["file"])].append(x["symbol"])
        if not groups:
            continue
        t = mt.table_in(lines, *mt.find_section(lines, mt.H2_NUM_RE, 2, "1"))
        existing = [r for r in t[2] if row_sp(r) == sp]
        if any(row_file(r) not in ("", "-") for r in existing):
            continue
        new_rows = []
        for (repo, f), syms in groups.items():
            row = []
            for name in h:
                n = name.strip()
                k = len(row)
                if k == c_sp:
                    row.append(sp)
                elif n == "仕様名":
                    row.append(crs.sp_title.get(sp, "-"))
                elif k == c_sr:
                    row.append(crs.sp_sr.get(sp) or "-")
                elif k == c_ur:
                    row.append(crs.sp_ur.get(sp, "-"))
                elif k == c_repo:
                    row.append(repo)
                elif k == c_file:
                    row.append(f)
                elif k == c_sym:
                    row.append(", ".join(syms))
                else:
                    row.append("-")
            new_rows.append(mt.join_row(row))
        if existing:
            at = existing[0]
            for r in sorted(existing, reverse=True):
                del lines[r]
        else:
            sr = crs.sp_sr.get(sp)
            same = [r for r in t[2] if sr and c_sr is not None and sr in lines[r]]
            at = (same[-1] if same else (t[2][-1] if t[2] else t[0] + 1)) + 1
        for k, ln in enumerate(new_rows):
            lines.insert(at + k, ln)
        added.append(sp)
    if not added:
        return {"ok": True, "changed": False, "backup": None, "added": []}

    # §1 の全行から ファイル → SP
    t = mt.table_in(lines, *mt.find_section(lines, mt.H2_NUM_RE, 2, "1"))
    file_sps = {}
    sp_has_file = {}
    for r in t[2]:
        sp, f = row_sp(r), row_file(r)
        if not sp:
            continue
        sp_has_file[sp] = sp_has_file.get(sp, False) or f not in ("", "-")
        if f not in ("", "-"):
            file_sps.setdefault(f, [])
            if sp not in file_sps[f]:
                file_sps[f].append(sp)

    # §2
    sec2 = mt.find_section(lines, mt.H2_NUM_RE, 2, "2")
    t2 = sec2 and mt.table_in(lines, *sec2)
    if t2:
        c_f, c_list = mt.col(t2[1], "ファイルパス"), mt.col(t2[1], "修正SP一覧", "修正SP")
        files_added = {f for f, sps in file_sps.items() if any(s in added for s in sps) and len(sps) >= 2}
        for f in sorted(files_added):
            t2 = mt.table_in(lines, *mt.find_section(lines, mt.H2_NUM_RE, 2, "2"))
            hit = [r for r in t2[2] if c_f is not None and mt.split_row(lines[r])[c_f].strip().strip("`") == f]
            if hit:
                cells = mt.split_row(lines[hit[0]])
                if c_list is not None and c_list < len(cells):
                    cells[c_list] = ", ".join(file_sps[f])
                    lines[hit[0]] = mt.join_row(cells)
                continue
            none_rows = [r for r in t2[2] if "（なし）" in lines[r]]
            row = []
            for name in t2[1]:
                n = name.strip()
                row.append({"ファイルパス": f, "修正SP一覧": ", ".join(file_sps[f]),
                            "衝突リスク": "⚠️ 要確認"}.get(n, "-"))
            if none_rows:
                lines[none_rows[0]] = mt.join_row(row)
            else:
                at = (t2[2][-1] if t2[2] else t2[0] + 1) + 1
                lines.insert(at, mt.join_row(row))

    # §3
    sec3 = mt.find_section(lines, mt.H2_NUM_RE, 2, "3")
    t3 = sec3 and mt.table_in(lines, *sec3)
    if t3:
        h3 = t3[1]
        c_sr3, c_n = mt.col(h3, "SR ID"), mt.col(h3, "対応SP数")
        c_have, c_state = mt.col(h3, "実装ファイル有無"), mt.col(h3, "状態")
        srs = []
        for sp in added:
            sr = crs.sp_sr.get(sp)
            if sr and sr not in srs:
                srs.append(sr)
        for sr in srs:
            sps = crs.sr_sps.get(sr, [])
            n_have = len([s for s in sps if sp_has_file.get(s)])
            vals = {"SR ID": sr, "SR名": crs.sr_title.get(sr, "-"), "対応SP数": str(len(sps)),
                    "実装ファイル有無": "✅ あり" if n_have else "⬜ なし",
                    "状態": "✅ 実装済み" if sps and n_have == len(sps) else "⚠️ 未実装"}
            t3 = mt.table_in(lines, *mt.find_section(lines, mt.H2_NUM_RE, 2, "3"))
            hit = [r for r in t3[2] if c_sr3 is not None and sr in ids_in(mt.split_row(lines[r])[c_sr3], rx)]
            if hit:
                cells = mt.split_row(lines[hit[0]])
                for c, key in ((c_n, "対応SP数"), (c_have, "実装ファイル有無"), (c_state, "状態")):
                    if c is not None and c < len(cells):
                        cells[c] = vals[key]
                lines[hit[0]] = mt.join_row(cells)
            else:
                at = (t3[2][-1] if t3[2] else t3[0] + 1) + 1
                lines.insert(at, mt.join_row([vals.get(x.strip(), "-") for x in h3]))

    mt.add_history(lines, f"CRS に足した {'、'.join(added)} の行を追加（{today}）", today)
    backup = None
    if lines != orig:
        backup = _backup(cr_path, [tm], today)
        tm.write_text("\n".join(lines), encoding="utf-8")
    return {"ok": True, "changed": True, "backup": backup, "added": added}


# ---------------------------------------------------------------------------
# サブコマンド
# ---------------------------------------------------------------------------

def _out(obj) -> None:
    print(json.dumps(obj, ensure_ascii=False))


def _cr_path(args) -> Path:
    p = Path(args.cr_path)
    if not p.is_dir():
        raise InputError(f"CR フォルダが見つかりません: {p}")
    return p


def cmd_scan(args) -> None:
    cr_path = _cr_path(args)
    hints = {}
    if args.hints:
        p = Path(args.hints)
        if not p.exists():
            raise InputError(f"根拠のファイルが見つかりません: {p}")
        try:
            hints = json.loads(p.read_text(encoding="utf-8")) or {}
        except json.JSONDecodeError as e:
            raise InputError(f"根拠のファイルを読めません: {p}: {e}")
        if not isinstance(hints, dict):
            raise InputError(f"根拠のファイルの形が違います（SP-ID をキーにした辞書）: {p}")
    if args.max_sp_per_file < 1:
        raise InputError("--max-sp-per-file は 1 以上にしてください")
    _out(scan(cr_path, args.cr, _split(args.repos), args.max_sp_per_file, hints))


def cmd_index_add(args) -> None:
    _out(index_add(_cr_path(args), args.cr, args.repo, args.ur, args.file, args.today))


def cmd_index_recount(args) -> None:
    _out(index_recount(_cr_path(args), args.cr, args.repo, args.today))


def cmd_tm_add(args) -> None:
    _out(tm_add(_cr_path(args), args.cr, _split(args.repos), _split(args.sp_ids), args.today))


def cmd_mark(args) -> None:
    cr_path = _cr_path(args)
    name = NOT_NEEDED_FILE if args.as_ == "not-needed" else DEFERRED_FILE
    data = _load(cr_path, name)
    have = {x.get("id") for x in data}
    recorded = []
    for i in _split(args.sp_ids):
        if i not in have:
            rec = {"id": i, "date": args.today, "step": args.step}
            data.append(rec)
            recorded.append(rec)
            have.add(i)
    if recorded:
        _save(cr_path, name, data)
    _out({"ok": True, "recorded": recorded})


def cmd_code_record(args) -> None:
    cr_path = _cr_path(args)
    data = _load(cr_path, CODE_PENDING_FILE)
    updated = []
    for sp in _split(args.sp_ids):
        if any(x.get("repo") == args.repo and x.get("sp_id") == sp and x.get("state") == "pending" for x in data):
            continue
        rec = {"repo": args.repo, "sp_id": sp, "state": "pending", "recorded": args.today}
        data.append(rec)
        updated.append(rec)
    if updated:
        _save(cr_path, CODE_PENDING_FILE, data)
    _out({"ok": True, "updated": updated})


def cmd_code_done(args) -> None:
    cr_path = _cr_path(args)
    data = _load(cr_path, CODE_PENDING_FILE)
    want = _split(args.sp_ids)
    updated = []
    for x in data:
        if x.get("repo") == args.repo and x.get("sp_id") in want and x.get("state") == "pending":
            x["state"] = args.state
            x["state_date"] = args.today
            updated.append(x["sp_id"])
    if updated:
        _save(cr_path, CODE_PENDING_FILE, data)
    _out({"ok": True, "updated": updated, "not_found": [i for i in want if i not in updated]})


def cmd_backup(args) -> None:
    cr_path = _cr_path(args)
    files, missing = [], []
    for raw in _split(args.files):
        p = Path(raw)
        if not p.is_absolute():
            p = cr_path / p
        if not p.exists():
            missing.append(raw)
            continue
        try:
            _rel(cr_path, p)
        except ValueError:
            raise InputError(f"CR フォルダの外のファイルは退避できません: {raw}")
        files.append(p)
    _out({"ok": True, "backup": _backup(cr_path, files, args.today), "missing": missing})


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("scan")
    p.add_argument("--cr-path", required=True)
    p.add_argument("--cr", required=True)
    p.add_argument("--repos", required=True)
    p.add_argument("--max-sp-per-file", type=int, required=True)
    p.add_argument("--hints", default=None)
    p.set_defaults(func=cmd_scan)

    p = sub.add_parser("index-add")
    for a in ("--cr-path", "--cr", "--repo", "--ur", "--file", "--today"):
        p.add_argument(a, required=True)
    p.set_defaults(func=cmd_index_add)

    p = sub.add_parser("index-recount")
    for a in ("--cr-path", "--cr", "--repo", "--today"):
        p.add_argument(a, required=True)
    p.set_defaults(func=cmd_index_recount)

    p = sub.add_parser("tm-add")
    for a in ("--cr-path", "--cr", "--repos", "--sp-ids", "--today"):
        p.add_argument(a, required=True)
    p.set_defaults(func=cmd_tm_add)

    p = sub.add_parser("mark")
    for a in ("--cr-path", "--sp-ids", "--step", "--today"):
        p.add_argument(a, required=True)
    p.add_argument("--as", dest="as_", required=True, choices=["not-needed", "deferred"])
    p.set_defaults(func=cmd_mark)

    p = sub.add_parser("code-record")
    for a in ("--cr-path", "--repo", "--sp-ids", "--today"):
        p.add_argument(a, required=True)
    p.set_defaults(func=cmd_code_record)

    p = sub.add_parser("code-done")
    for a in ("--cr-path", "--repo", "--sp-ids", "--today"):
        p.add_argument(a, required=True)
    p.add_argument("--state", required=True, choices=["done", "human", "superseded"])
    p.set_defaults(func=cmd_code_done)

    p = sub.add_parser("backup")
    for a in ("--cr-path", "--files", "--today"):
        p.add_argument(a, required=True)
    p.set_defaults(func=cmd_backup)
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
