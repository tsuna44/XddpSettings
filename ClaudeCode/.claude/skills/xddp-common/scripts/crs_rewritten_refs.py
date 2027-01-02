"""
crs_rewritten_refs.py — CRS で書き換えた SP の、下流（DSN・CHD・TSP・コード × repo）ごとの本文の記録と照合

下流を作った時点の SP の本文を下流ごとに記録し、今の CRS（`03_change-requirements/CRS-{CR}.md`）の本文と
照らして、書き換わった SP と下流の場所を挙げる。下流は直さない（直すのは人か、共通プロシージャが呼ぶエージェント）。
AI に直させるときのために、直す前の退避（backup）、CHD の §4・§6 の行の直す前と後の差分（chd-diff）、直した SP の
TM の行の作り直し（tm-sync）も行う。共通プロシージャ
「## Propagate CRS Changes」（`xddp-common/procedures/propagate-crs-changes.md`）と、下流を作る工程
（工程5・6・7・9 の Step A）が呼ぶ。

下流（consumer）と場所（その SP の ID が現れるところ）:
  dsn:{repo}・dsn:cross  `05_architecture/{repo}/` 直下の `*.md`（`-review.md` を除く）の ID を含む行
  chd:{repo}             `06_design/{repo}/` の CHD の内容ファイルの §2 の行・§3 の SP 節の見出し・§4 の行・§7 の行
  chd:cross              `06_design/cross/CHD-{CR}-cross.md` の ID を含む行
  tsp:{repo}・tsp:cross  `09_test-spec/{repo}/TSP-{CR}.md`・`09_test-spec/cross/TSP-{CR}-cross.md` の §4.1 の SP の行
                         （その行で ○ の TC）と、ほかの ID を含む行
  code:{repo}            chd:{repo} の §4 の行のうち変更ファイルが `-` でないもの。code:{repo} の記録があるときだけ見る
  cross DSN の「### 3.1. SP との対応」の表の扱いで、cross の場所が変わる:
    `扱う`              chd:cross に ID の行が無ければ、表のその行（location は `DSN §3.1`）を場所にする
    `及ぶと確認できず`  dsn:cross の場所に、表の行を数えない
    表に無い・値が決まり以外・同じ SP の行の扱いが食い違うときは、表を使わない

SP の本文: CRS「## 2.」の SP の行（`- **{SP-ID}**: タイトル`。コロンは半角・全角）から、次の SP の行・見出し・仕様グループの
太字行（`**＜…＞**`）・水平線（`---`）の手前まで。備考・懸念・検討事項・ステータスの項目の行と、その続きの行を除く。
比べる前に書式だけの違いをそろえる（NFKC、`**`・`__`・`` ` ``・`~~` を除く、行頭のリストの記号とインデントを除く、
空白を詰める、空の行を除く）。そろえた文字列の SHA-256 を sha とする。

書き換わった SP（scan）: 下流の記録があり、SP が今の CRS にあり、下流に場所があり、記録の sha が今の sha と違うもの。
  unrecorded_consumers  下流（ファイル）があって記録が1件も無い
  unrecorded            下流の記録はあるが、場所のある SP の記録が無い
  今の CRS に無い SP（消えた ID）は見ない。
  cross_unconfirmed     人に尋ねず、知らせるだけの SP。表の扱いが `及ぶと確認できず` で、記録の sha が今の sha と違い、
                        dsn:cross・chd:cross は場所が無いもの、tsp:cross は §4.1 に行があって ○ の TC が無いもの。
                        rewritten には入れない。記録が無ければ、場所が無くても unrecorded に入れる

歯止め: CRS が無い・「## 2.」が無い・CR プレフィクスを欠く ID がある・SP が0件のとき、終了コード 1 で止まる
（`crs_dropped_refs.read_crs_ids` と同じ）。

記録（`{CR_PATH}/03_change-requirements/work/crs-rewrites/`）:
  records.json   {"consumers": {下流: {SP: {"sha", "step", "date"[, "no_change": true]
                 [, "unconfirmed_from": sha]}}}, "texts": {sha: [本文の生の行]}}
                 no_change は、人が「直す必要はない」と答えた印（record --no-change）か、上流のその印を写したもの
                 （record --from Y --carry-no-change。Y の記録に印があり、写した版が写し元の版と同じ SP だけ）。
                 どちらも付けない record は印を消す。
                 `review_context.py` が AI レビュアーに渡す。scan は見ない
                 unconfirmed_from は、尋ねずに知らせて記録を進めた印（record --unconfirmed）。値は進める前の sha。
                 表の扱いが `扱う` に変わると、scan は sha の代わりにこの版と今の CRS を比べる（人が表を直せば、もう一度
                 挙がる）。record --from は、写した版の印も写す。ほかの record・origins は印を消す
  deferred.json  人が今は見送った [{"consumer", "sp_id", "sha", "step", "date"}]。sha が今の本文と違えば効かない
  origins.json   プロシージャが書く根拠（origins --origins に渡す）
  {TODAY}-{連番}/ 書き換える前のファイルの写し（backup・tm-sync。CR フォルダからの相対パスのまま）

根拠のファイル（--origins）: {"<SP-ID>": ["CHD-…md §3.2 [repo-a]", "DSN §2 [cross]", …]}（文字列1つでもよい）。
  `CHD-{CR}-cross.md` → chd:cross。それ以外は先頭の CHD・DSN・TSP で種類を、末尾の `[…]` の並びで repo を決める
  （`cross` があれば cross、無ければ --repos にある repo）。どちらにも当たらなければ unparsed。
  記録が1件も無い下流は進めない（scan が下流ごと今の CRS で記録する）。

Usage:
  python3 crs_rewritten_refs.py scan --cr-path C --cr CR --repos r1,r2[,cross]
  python3 crs_rewritten_refs.py record --cr-path C --cr CR --consumer X [--sp-ids SP1,SP2]
      [--no-change | --from Y [--carry-no-change] | --unconfirmed] --step S --today D
  python3 crs_rewritten_refs.py origins --cr-path C --cr CR --repos r1,r2 --origins FILE [--with-code] --step S --today D
  python3 crs_rewritten_refs.py defer --cr-path C --cr CR --consumer X --sp-ids SP1,SP2 --step S --today D
  python3 crs_rewritten_refs.py backup --cr-path C --files F1,F2 --today D
  python3 crs_rewritten_refs.py chd-diff --cr-path C --cr CR --repo R --backup DIR --sp-ids SP1,SP2
  python3 crs_rewritten_refs.py tm-sync --cr-path C --cr CR --repos r1,r2 (--sp-ids SP1,SP2 | --all) --today D

Output（stdout に JSON 1オブジェクト）:
  scan: {"ok": true, "rewritten": [{"sp_id", "title", "current_text", "versions": [{"recorded_text", "diff",
         "consumers": [{"consumer", "places", "deferred"}]}]}], "unrecorded": [{"consumer", "sp_ids"}],
         "unrecorded_consumers": [...],
         "cross_unconfirmed": [{"sp_id", "title", "note", "consumers": [{"consumer", "places", "diff"}]}]}
    note は cross DSN の表の「インタフェース・理由」
  record: {"ok": true, "consumer", "recorded": [...], "from_missing": [...], "from_no_place": [...]}
    どちらも写さずに今の CRS の本文を記録した SP。from_missing は写し元に記録が無い SP、from_no_place は写し元が
    `chd:{repo}`（chd:cross を除く）で、記録はあるがその CHD に場所が無い SP（CHD の内容ファイルが無ければ写す）
    --unconfirmed は、記録の sha が今の sha と違う SP だけを今の版に進め（recorded）、unconfirmed_from を付けて
    no_change を消す。既に unconfirmed_from があれば値を変えない。sha が同じ SP・記録の無い SP は変えない
  origins: {"ok": true, "recorded": [{"consumer", "sp_id"}], "unparsed": [{"sp_id", "origin"}],
            "skipped_unrecorded": [{"consumer", "sp_id"}], "skipped_not_in_crs": [...]}
  defer: {"ok": true, "deferred": [{"consumer", "sp_id"}]}
  backup: {"ok": true, "backup": 退避先|null, "missing": [...]}（F は CR フォルダからの相対パス。外は終了コード 1）
  chd-diff: {"ok": true, "repo", "compared": [CHD の内容ファイル], "sps": {SP: {"before_rows", "after_rows",
            "added", "removed", "dropped"}}, "sec6": [{"file", "added", "removed", "changed": [{"name", "before", "after"}]}]}
    退避（DIR の下の、その repo の CHD の内容ファイル）と同じ名前の今のファイルを比べる（退避に無いファイルは比べない）。
    before_rows・after_rows は §4 の行（{"chd", "change_file", "symbol", "kind", "content"}）。added・removed は
    [変更ファイル, 変更シンボル]。dropped は removed のうち、今のその repo のどの §4 の行にも無いもの（種別・変更の内容付き）。
    未決だった行を書き換えたときの次の2つは dropped に入れない（戻すコードが無いため）: 変更シンボルが `-` で、その SP の
    今の §4 に同じファイルの識別子の行がある／変更シンボルが型名で、その SP の §4 に同じファイルの `{型名}::…` の行が足された。
    sec6 は §6 の行を名称で突き合わせた足した・消した・変わった
  tm-sync: {"ok": true, "changed": bool, "backup": 退避先|null, "synced": [SP]}
    TM が無ければ何もしない。§1 のその SP の行を CHD §4（全 repo）と CRS のタイトル・SR・UR から作り直す（§4 に変更の行が
    無ければ変更ファイル `-` の1行。テストケースの列は同じ (repo, 変更ファイル) の行の値を残し、無ければその SP の
    前の行の TC を全部入れる〔名前を変えた・足したファイルと `-` の行〕。`{repo}/TC-001` は付いている repo の TSP、repo 名の無い `TC-001` は行の repo の TSP に無ければ外す。TSP が無ければ外さない）。
    §2 はその SP が直す前・直した後に触るファイルの行だけ（単位は repo とファイルの組。`md_tables.sync_tm_conflicts`）、§3 はその SP の
    SR の行だけ作り直す。書き換える前に TM を退避し、変更履歴に1行足して版数を 0.1 上げる
    --all は全部の SP・全部の行を作り直し、CRS §3.1 の「設計」（CHD §4 に行があるか）・「実装」（TM §1 に変更ファイルが
    あるか）も直す（CRS も退避し、変わったときだけ版数を上げる）。次のキーが加わる:
    "missing": TM が無い（何も書かない）, "crs_changed": bool, "no_design": [CHD §4 に行の無い SP],
    "conflicts": [{"repo", "file", "sp_ids"}], "unfinished_srs": [「## 3.」が `⚠️ 未実装` の SR]
  ファイルのパスは CR フォルダからの相対パス。行番号は 1 始まり。

Exit codes: 0 = 成功、1 = 入力の誤り（歯止め・下流の名前の誤りを含む）、2 = 使い方の誤り。
"""

import argparse
import difflib
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import chd_files  # noqa: E402
import crs_added_refs as car  # noqa: E402
import crs_model  # noqa: E402
import md_tables as mt  # noqa: E402
from crs_dropped_refs import InputError, id_re, ids_in, read_crs_ids  # noqa: E402

RECORD_DIR = Path("03_change-requirements") / "work" / "crs-rewrites"
RECORDS_FILE = "records.json"
DEFERRED_FILE = "deferred.json"
CONSUMER_RE = re.compile(r"^(dsn|chd|tsp|code):(.+)$")

FIELD_RE = re.compile(r"^\s*[-*+]\s+\*\*([^*：:]+?)(?:[：:]\*\*|\*\*\s*[：:])")
MD_MARK_RE = re.compile(r"\*\*|__|`|~~")
LIST_MARK_RE = re.compile(r"^\s*[-*+]\s+")
SPACE_RE = re.compile(r"\s+")
TRAIL_BRACKETS_RE = re.compile(r"((?:\[[^\[\]]*\]\s*)+)$")
KIND_RE = re.compile(r"(CHD|DSN|TSP)")


# ---------------------------------------------------------------------------
# SP の本文
# ---------------------------------------------------------------------------

def _excluded_field(label: str) -> bool:
    s = label.strip()
    return s in ("備考", "ステータス") or "懸念" in s or "検討事項" in s


def normalize(lines: list) -> list:
    out = []
    for ln in lines:
        s = unicodedata.normalize("NFKC", ln)
        s = MD_MARK_RE.sub("", s)
        s = LIST_MARK_RE.sub("", s)
        s = SPACE_RE.sub(" ", s).strip()
        if s:
            out.append(s)
    return out


def sha_of(lines: list) -> str:
    return hashlib.sha256("\n".join(normalize(lines)).encode("utf-8")).hexdigest()


def sp_bodies(crs_lines: list, sp_ids: set) -> dict:
    """SP-ID → {"title", "text"（生の行）}。sp_ids にある SP だけ。

    SP の行の範囲は crs_model.read_usdm が決める。備考・懸念・検討事項・ステータスの項目（続きの行を含む）は除く。
    """
    out = {}
    for sp in crs_model.read_usdm(crs_lines).sps:
        if sp.sp_id not in sp_ids:
            continue
        text = [crs_lines[sp.start].rstrip()]
        skip = False
        for ln in crs_lines[sp.start + 1:sp.end]:
            f = FIELD_RE.match(ln)
            if f:
                skip = _excluded_field(f.group(1))
            if not skip:
                text.append(ln.rstrip())
        while text and not text[-1].strip():
            text.pop()
        if sp.sp_id in out:
            out[sp.sp_id]["text"].extend(text)
        else:
            out[sp.sp_id] = {"title": sp.title, "text": text}
    return out


class Crs:
    def __init__(self, cr_path: Path, cr: str):
        ids = read_crs_ids(cr_path, cr)
        rx = id_re(cr)
        sp_ids = {i for i in ids if "-SP-" in i and rx.fullmatch(i)}
        lines = (cr_path / "03_change-requirements" / f"CRS-{cr}.md").read_text(encoding="utf-8").split("\n")
        self.bodies = sp_bodies(lines, sp_ids)
        self.sps = sorted(self.bodies)

    def sha(self, sp: str) -> str:
        return sha_of(self.bodies[sp]["text"])


# ---------------------------------------------------------------------------
# 記録
# ---------------------------------------------------------------------------

def _record_dir(cr_path: Path) -> Path:
    return cr_path / RECORD_DIR


def _read_json(p: Path, default):
    if not p.exists():
        return default
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise InputError(f"記録のファイルを読めません: {p}: {e}")


def load_records(cr_path: Path) -> dict:
    data = _read_json(_record_dir(cr_path) / RECORDS_FILE, {})
    if not isinstance(data, dict):
        data = {}
    data.setdefault("consumers", {})
    data.setdefault("texts", {})
    return data


def save_records(cr_path: Path, data: dict) -> None:
    d = _record_dir(cr_path)
    d.mkdir(parents=True, exist_ok=True)
    (d / RECORDS_FILE).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_deferred(cr_path: Path) -> list:
    data = _read_json(_record_dir(cr_path) / DEFERRED_FILE, [])
    return data if isinstance(data, list) else []


def save_deferred(cr_path: Path, data: list) -> None:
    d = _record_dir(cr_path)
    d.mkdir(parents=True, exist_ok=True)
    (d / DEFERRED_FILE).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def check_consumer(name: str) -> None:
    m = CONSUMER_RE.match(name or "")
    if not m or (m.group(1) == "code" and m.group(2) == "cross"):
        raise InputError(f"下流の名前が正しくありません: {name}（dsn|chd|tsp|code:{{repo}}。code:cross は無い）")


def do_record(crs: Crs, records: dict, deferred: list, consumer: str, sp_ids: list,
              from_consumer, step: str, today: str, no_change=False, carry_no_change=False,
              no_place=frozenset()) -> dict:
    """no_place は、写し元に場所が無い SP（写さずに今の CRS の本文を記録する）。"""
    cons = records["consumers"].setdefault(consumer, {})
    src = records["consumers"].get(from_consumer, {}) if from_consumer else {}
    recorded, from_missing, from_no_place = [], [], []
    for sp in sp_ids:
        if sp not in crs.bodies:
            continue
        if from_consumer and sp in src and sp not in no_place:
            sha = src[sp]["sha"]
        else:
            if from_consumer:
                (from_no_place if sp in src else from_missing).append(sp)
            sha = crs.sha(sp)
            records["texts"].setdefault(sha, crs.bodies[sp]["text"])
        cons[sp] = {"sha": sha, "step": step, "date": today}
        up = src.get(sp, {})
        if no_change or (carry_no_change and up.get("no_change") is True and up.get("sha") == sha):
            cons[sp]["no_change"] = True
        if up.get("unconfirmed_from") and up.get("sha") == sha:
            cons[sp]["unconfirmed_from"] = up["unconfirmed_from"]
        recorded.append(sp)
    _clear_deferred(deferred, consumer, recorded)
    return {"recorded": recorded, "from_missing": from_missing, "from_no_place": from_no_place}


def do_record_unconfirmed(crs: Crs, records: dict, deferred: list, consumer: str, sp_ids: list,
                          step: str, today: str) -> dict:
    """尋ねずに知らせた SP の記録を今の版に進め、進める前の版を unconfirmed_from に残す。"""
    cons = records["consumers"].get(consumer, {})
    recorded = []
    for sp in sp_ids:
        if sp not in crs.bodies or sp not in cons:
            continue
        sha = crs.sha(sp)
        if cons[sp]["sha"] == sha:
            continue
        base = cons[sp].get("unconfirmed_from") or cons[sp]["sha"]
        records["texts"].setdefault(sha, crs.bodies[sp]["text"])
        cons[sp] = {"sha": sha, "step": step, "date": today}
        if base != sha:      # 最初の版の本文に戻ったときは、印を残さない
            cons[sp]["unconfirmed_from"] = base
        recorded.append(sp)
    _clear_deferred(deferred, consumer, recorded)
    return {"recorded": recorded, "from_missing": [], "from_no_place": []}


def _clear_deferred(deferred: list, consumer: str, sp_ids: list) -> None:
    deferred[:] = [d for d in deferred if not (d.get("consumer") == consumer and d.get("sp_id") in sp_ids)]


# ---------------------------------------------------------------------------
# 場所
# ---------------------------------------------------------------------------

def _rel(cr_path: Path, p: Path) -> str:
    try:
        return Path(p).resolve().relative_to(cr_path.resolve()).as_posix()
    except ValueError:
        return Path(p).name


def _read_lines(p: Path) -> list:
    return Path(p).read_text(encoding="utf-8").split("\n")


def _id_rx(sp: str):
    return re.compile(rf"(?<![0-9A-Za-z]){re.escape(sp)}(?![0-9A-Za-z]|[.\-]\d)")


def _lines_with(lines: list, sp: str, start=0, end=None, skip=frozenset()) -> list:
    rx = _id_rx(sp)
    end = len(lines) if end is None else end
    return [k for k in range(start, end) if k not in skip and rx.search(lines[k])]


class Consumers:
    """下流ごとのファイルと、SP の場所を求める。"""

    def __init__(self, cr_path: Path, cr: str, repos: list, records: dict):
        self.cr_path = cr_path
        self.cr = cr
        self.rx = id_re(cr)
        self.files = {}          # consumer -> [(Path, lines)]
        self.code_rows = {}      # repo -> [(rel, row)]
        cp = cr_path
        self.scope_file = cp / "05_architecture" / "cross" / f"DSN-{cr}-cross.md"
        self.scope_lines = _read_lines(self.scope_file) if self.scope_file.is_file() else []
        self.scope = mt.cross_scope(self.scope_lines, self.rx)     # SP -> cross DSN の表の行
        self.scope_row_nums = {r["line"] for r in mt.cross_scope_rows(self.scope_lines, self.rx)}
        design = cp / "06_design"
        for repo in repos:
            arch = cp / "05_architecture" / repo
            if arch.is_dir():
                fs = [f for f in sorted(arch.glob("*.md")) if not f.name.endswith("-review.md")]
                if fs:
                    self.files[f"dsn:{repo}"] = [(f, _read_lines(f)) for f in fs]
            _, chds = chd_files.resolve_chd_content_files(design, repo, cr)
            chds = [Path(f) for f in chds if Path(f).exists()]
            if chds:
                self.files[f"chd:{repo}"] = [(f, _read_lines(f)) for f in chds]
            tsp_name = f"TSP-{cr}-cross.md" if repo == "cross" else f"TSP-{cr}.md"
            tsp = cp / "09_test-spec" / repo / tsp_name
            if tsp.exists():
                self.files[f"tsp:{repo}"] = [(tsp, _read_lines(tsp))]
            if repo != "cross" and f"code:{repo}" in records["consumers"]:
                rows = []
                for f, lines in self.files.get(f"chd:{repo}", []):
                    for r in mt.chd_sec4_rows(lines, self.rx):
                        if r["file"] not in ("", "-"):
                            rows.append((_rel(cp, f), r))
                self.code_rows[repo] = rows
                self.files[f"code:{repo}"] = []

    def names(self) -> list:
        return sorted(self.files)

    def places(self, consumer: str, sp: str) -> list:
        kind, repo = consumer.split(":", 1)
        if kind == "code":
            return [{"file": r["file"], "symbol": r["symbol"], "chd": rel}
                    for rel, r in self.code_rows.get(repo, []) if r["sp_id"] == sp]
        out = []
        for f, lines in self.files.get(consumer, []):
            rel = _rel(self.cr_path, f)
            if kind == "chd" and repo != "cross":
                out.extend(self._chd_places(rel, lines, sp))
            elif kind == "tsp":
                out.extend(self._tsp_places(rel, lines, sp))
            else:
                skip = (self.scope_row_nums if consumer == "dsn:cross" and f == self.scope_file
                        and self.scope_of(sp) == mt.SCOPE_UNCONFIRMED else frozenset())
                out.extend({"file": rel, "location": "本文", "line": k + 1, "text": lines[k].strip()}
                           for k in _lines_with(lines, sp, skip=skip))
        if not out and consumer == "chd:cross" and self.scope_of(sp) == mt.SCOPE_HANDLED:
            k = self.scope[sp]["line"]
            out.append({"file": _rel(self.cr_path, self.scope_file), "location": "DSN §3.1", "line": k + 1,
                        "text": self.scope_lines[k].strip()})
        return out

    def scope_of(self, sp: str):
        """cross DSN の表の扱い（表に無い・使えない行なら None）。"""
        return self.scope[sp]["scope"] if sp in self.scope else None

    def notice_only(self, consumer: str, sp: str, places: list) -> bool:
        """書き換わっても人に尋ねず、知らせるだけにする（下流, SP）か。"""
        if self.scope_of(sp) != mt.SCOPE_UNCONFIRMED:
            return False
        if consumer in ("dsn:cross", "chd:cross"):
            return not places
        if consumer == "tsp:cross":
            rows = [p for p in places if p["location"] == "§4.1"]
            return bool(rows) and not any(p["tcs"] for p in rows)
        return False

    def _chd_places(self, rel: str, lines: list, sp: str) -> list:
        out = []
        for num in ("2", "7"):
            sec = mt.find_section(lines, mt.H2_NUM_RE, 2, num)
            t = sec and mt.table_in(lines, *sec)
            if t:
                for k in _lines_with(lines, sp, t[0] + 1, (t[2][-1] + 1) if t[2] else t[0] + 1):
                    out.append({"file": rel, "location": f"§{num}", "line": k + 1, "text": lines[k].strip()})
        for x in mt.chd_sp_sections(lines, self.rx):
            if x["sp_id"] == sp:
                out.append({"file": rel, "location": "§3", "line": x["line"] + 1, "text": lines[x["line"]].strip()})
        for x in mt.chd_sec4_rows(lines, self.rx):
            if x["sp_id"] == sp:
                out.append({"file": rel, "location": "§4", "line": x["line"] + 1, "text": lines[x["line"]].strip(),
                            "change_file": x["file"], "symbol": x["symbol"]})
        out.sort(key=lambda p: p["line"])
        return out

    def _tsp_places(self, rel: str, lines: list, sp: str) -> list:
        out = []
        used = set()
        sec = mt.find_section(lines, mt.H3_NUM_RE, 3, "4.1")
        t = sec and mt.table_in(lines, *sec)
        if t:
            header = t[1]
            for r in t[2]:
                cells = mt.split_row(lines[r])
                if cells and _id_rx(sp).search(cells[0]):
                    tcs = [header[c].strip() for c in range(1, min(len(cells), len(header)))
                           if "○" in cells[c]]
                    out.append({"file": rel, "location": "§4.1", "line": r + 1, "text": lines[r].strip(), "tcs": tcs})
                    used.add(r)
        for k in _lines_with(lines, sp, skip=used):
            out.append({"file": rel, "location": "本文", "line": k + 1, "text": lines[k].strip()})
        out.sort(key=lambda p: p["line"])
        return out


# ---------------------------------------------------------------------------
# サブコマンド
# ---------------------------------------------------------------------------

def _out(obj) -> None:
    print(json.dumps(obj, ensure_ascii=False))


def _split(raw: str) -> list:
    return [s.strip() for s in (raw or "").split(",") if s.strip()]


def _cr_path(args) -> Path:
    p = Path(args.cr_path)
    if not p.is_dir():
        raise InputError(f"CR フォルダが見つかりません: {p}")
    return p


def _diff(old: list, new: list) -> list:
    return [ln for ln in difflib.unified_diff(old, new, lineterm="", n=0)
            if not ln.startswith(("---", "+++", "@@"))]


def scan(cr_path: Path, cr: str, repos: list) -> dict:
    crs = Crs(cr_path, cr)
    records = load_records(cr_path)
    deferred = load_deferred(cr_path)
    cons = Consumers(cr_path, cr, repos, records)
    rewritten = {}
    unconfirmed = {}
    unrecorded = []
    unrecorded_consumers = []
    for c in cons.names():
        rec = records["consumers"].get(c)
        if not rec:
            unrecorded_consumers.append(c)
            continue
        missing = []
        for sp in crs.sps:
            places = cons.places(c, sp)
            notice = cons.notice_only(c, sp, places)
            if not places and not notice:
                continue
            if sp not in rec:
                missing.append(sp)
                continue
            old_sha = rec[sp]["sha"]
            if c.endswith(":cross") and cons.scope_of(sp) == mt.SCOPE_HANDLED:
                old_sha = rec[sp].get("unconfirmed_from") or old_sha
            cur_sha = crs.sha(sp)
            if old_sha == cur_sha:
                continue
            if notice:
                item = unconfirmed.setdefault(sp, {"sp_id": sp, "title": crs.bodies[sp]["title"],
                                                   "note": cons.scope[sp]["note"], "consumers": []})
                item["consumers"].append({"consumer": c, "places": places,
                                          "diff": _diff(records["texts"].get(old_sha, []), crs.bodies[sp]["text"])})
                continue
            is_def = any(d.get("consumer") == c and d.get("sp_id") == sp and d.get("sha") == cur_sha
                         for d in deferred)
            item = rewritten.setdefault(sp, {"sp_id": sp, "title": crs.bodies[sp]["title"],
                                             "current_text": crs.bodies[sp]["text"], "versions": {}})
            v = item["versions"].get(old_sha)
            if v is None:
                old_text = records["texts"].get(old_sha, [])
                v = {"recorded_text": old_text, "diff": _diff(old_text, crs.bodies[sp]["text"]), "consumers": []}
                item["versions"][old_sha] = v
            v["consumers"].append({"consumer": c, "places": places, "deferred": is_def})
        if missing:
            unrecorded.append({"consumer": c, "sp_ids": missing})
    out = []
    for sp in sorted(rewritten):
        item = rewritten[sp]
        item["versions"] = list(item["versions"].values())
        out.append(item)
    return {"ok": True, "rewritten": out, "unrecorded": unrecorded, "unrecorded_consumers": unrecorded_consumers,
            "cross_unconfirmed": [unconfirmed[sp] for sp in sorted(unconfirmed)]}


def cmd_scan(args) -> None:
    _out(scan(_cr_path(args), args.cr, _split(args.repos)))


def _no_place_sps(cr_path: Path, cr: str, crs: Crs, records: dict, from_consumer) -> set:
    """写し元が repo の CHD のとき、その CHD に場所が無い SP。ほかの写し元と、CHD の内容ファイルが無いときは空。

    cross の DSN・CHD は ID を書かずに SP の内容を書くことがあるので、ID が無くても写す。
    """
    if not from_consumer or not from_consumer.startswith("chd:") or from_consumer == "chd:cross":
        return set()
    cons = Consumers(cr_path, cr, [from_consumer.split(":", 1)[1]], records)
    if from_consumer not in cons.files:
        return set()
    return {sp for sp in crs.sps if not cons.places(from_consumer, sp)}


def cmd_record(args) -> None:
    cr_path = _cr_path(args)
    check_consumer(args.consumer)
    if args.from_consumer:
        check_consumer(args.from_consumer)
    crs = Crs(cr_path, args.cr)
    records = load_records(cr_path)
    deferred = load_deferred(cr_path)
    sp_ids = _split(args.sp_ids) if args.sp_ids else list(crs.sps)
    if args.unconfirmed:
        res = do_record_unconfirmed(crs, records, deferred, args.consumer, sp_ids, args.step, args.today)
    else:
        res = do_record(crs, records, deferred, args.consumer, sp_ids, args.from_consumer,
                        args.step, args.today, args.no_change, args.carry_no_change,
                        _no_place_sps(cr_path, args.cr, crs, records, args.from_consumer))
    save_records(cr_path, records)
    save_deferred(cr_path, deferred)
    _out({"ok": True, "consumer": args.consumer, **res})


def parse_origin(origin: str, cr: str, repos: list):
    """根拠の文字列 → 下流の名前（読めなければ None）。"""
    s = origin.strip()
    if f"CHD-{cr}-cross.md" in s:
        return "chd:cross"
    k = KIND_RE.search(s)
    b = TRAIL_BRACKETS_RE.search(s)
    if not k or not b:
        return None
    tokens = [t.strip() for t in re.findall(r"\[([^\[\]]*)\]", b.group(1))]
    kind = k.group(1).lower()
    if "cross" in tokens:
        return f"{kind}:cross"
    for t in tokens:
        if t in repos and t != "cross":
            return f"{kind}:{t}"
    return None


def cmd_origins(args) -> None:
    cr_path = _cr_path(args)
    p = Path(args.origins)
    if not p.exists():
        raise InputError(f"根拠のファイルが見つかりません: {p}")
    data = _read_json(p, {})
    if not isinstance(data, dict):
        raise InputError(f"根拠のファイルの形が正しくありません（SP-ID → 根拠の一覧）: {p}")
    repos = _split(args.repos)
    crs = Crs(cr_path, args.cr)
    records = load_records(cr_path)
    deferred = load_deferred(cr_path)
    recorded, unparsed, skipped, not_in_crs = [], [], [], []
    for sp, origins in data.items():
        if sp not in crs.bodies:
            not_in_crs.append(sp)
            continue
        if isinstance(origins, str):
            origins = [origins]
        targets = []
        for o in origins or []:
            c = parse_origin(str(o), args.cr, repos)
            if c is None:
                unparsed.append({"sp_id": sp, "origin": o})
                continue
            targets.append(c)
            if args.with_code and c.startswith("chd:") and c != "chd:cross":
                targets.append("code:" + c.split(":", 1)[1])
        for c in dict.fromkeys(targets):
            if not records["consumers"].get(c):
                skipped.append({"consumer": c, "sp_id": sp})
                continue
            do_record(crs, records, deferred, c, [sp], None, args.step, args.today)
            recorded.append({"consumer": c, "sp_id": sp})
    save_records(cr_path, records)
    save_deferred(cr_path, deferred)
    _out({"ok": True, "recorded": recorded, "unparsed": unparsed, "skipped_unrecorded": skipped,
          "skipped_not_in_crs": not_in_crs})


def cmd_defer(args) -> None:
    cr_path = _cr_path(args)
    check_consumer(args.consumer)
    crs = Crs(cr_path, args.cr)
    deferred = load_deferred(cr_path)
    done = []
    for sp in _split(args.sp_ids):
        if sp not in crs.bodies:
            continue
        sha = crs.sha(sp)
        deferred = [d for d in deferred if not (d.get("consumer") == args.consumer and d.get("sp_id") == sp)]
        deferred.append({"consumer": args.consumer, "sp_id": sp, "sha": sha, "step": args.step, "date": args.today})
        done.append({"consumer": args.consumer, "sp_id": sp})
    save_deferred(cr_path, deferred)
    _out({"ok": True, "deferred": done})


# ---------------------------------------------------------------------------
# 退避・CHD の差分・TM（共通プロシージャが AI に直させるときに使う）
# ---------------------------------------------------------------------------

TC_ITEM_RE = re.compile(r"(?:(.+)/)?(TC-\d+)")
TC_ROW_RE = re.compile(r"^\s*\|\s*(TC-\d+)\s*\|")
TC_SPLIT_RE = re.compile(r"[,、\s]+")


def cmd_backup(args) -> None:
    cr_path = _cr_path(args)
    try:
        backup, missing = mt.backup_files(cr_path, RECORD_DIR, _split(args.files), args.today)
    except ValueError as e:
        raise InputError(str(e))
    _out({"ok": True, "backup": backup, "missing": missing})


NO_SYMBOL = ("", "-", "—")


def _sec4_full_rows(lines: list, rx) -> list:
    """CHD の §4 の行: [{"sp_id", "change_file", "symbol", "kind", "content"}]。"""
    sec = mt.find_section(lines, mt.H2_NUM_RE, 2, "4")
    t = sec and mt.table_in(lines, *sec)
    if not t:
        return []
    h = t[1]
    c_kind, c_content = mt.col(h, "種別"), mt.col(h, "変更の内容")
    out = []
    for x in mt.chd_sec4_rows(lines, rx):
        cells = mt.split_row(lines[x["line"]])

        def cell(c):
            return cells[c].strip() if c is not None and c < len(cells) else ""

        out.append({"sp_id": x["sp_id"], "change_file": x["file"], "symbol": x["symbol"],
                    "kind": cell(c_kind), "content": cell(c_content)})
    return out


def _sec6_rows(lines: list) -> dict:
    """CHD の §6 の表の行: 名称 → セルの一覧（そろえた文字列）。"""
    sec = mt.find_section(lines, mt.H2_NUM_RE, 2, "6")
    t = sec and mt.table_in(lines, *sec)
    if not t:
        return {}
    c_name = mt.col(t[1], "名称")
    if c_name is None:
        return {}
    out = {}
    for r in t[2]:
        cells = [SPACE_RE.sub(" ", c).strip() for c in mt.split_row(lines[r])]
        name = cells[c_name].strip("`").strip() if c_name < len(cells) else ""
        if name and name != "-":
            out[name] = cells
    return out


def _without_sp(row: dict) -> dict:
    return {k: v for k, v in row.items() if k != "sp_id"}


def _undecided_resolved(pair: tuple, before: set, now: set) -> bool:
    """消えた組が、未決だった行（`-`・型名だけ）を識別子・メンバーに書き換えたものか。before・now は同じ SP の組。"""
    file, symbol = pair
    if symbol in NO_SYMBOL:
        return any(f == file and s not in NO_SYMBOL for f, s in now)
    return any(f == file and s.startswith(symbol + "::") for f, s in now - before)


def chd_diff(cr_path: Path, cr: str, repo: str, backup: str, sp_ids: list) -> dict:
    rx = id_re(cr)
    bdir = cr_path / backup
    if not bdir.is_dir():
        raise InputError(f"退避先が見つかりません: {backup}")
    _, files = chd_files.resolve_chd_content_files(cr_path / "06_design", repo, cr)
    files = [Path(f) for f in files if Path(f).exists()]
    compared = []
    before, after, all_now = [], [], []
    sec6 = []
    for f in files:
        rel = _rel(cr_path, f)
        now = _read_lines(f)
        rows_now = _sec4_full_rows(now, rx)
        all_now.extend(rows_now)
        old_p = bdir / rel
        if not old_p.exists():
            continue
        compared.append(rel)
        old = _read_lines(old_p)
        before.extend(dict(r, chd=rel) for r in _sec4_full_rows(old, rx))
        after.extend(dict(r, chd=rel) for r in rows_now)
        o6, n6 = _sec6_rows(old), _sec6_rows(now)
        added = [n6[k] for k in n6 if k not in o6]
        removed = [o6[k] for k in o6 if k not in n6]
        changed = [{"name": k, "before": o6[k], "after": n6[k]} for k in n6 if k in o6 and o6[k] != n6[k]]
        if added or removed or changed:
            sec6.append({"file": rel, "added": added, "removed": removed, "changed": changed})
    now_pairs = {(r["change_file"], r["symbol"]) for r in all_now}
    sps = {}
    for sp in sp_ids:
        b = [r for r in before if r["sp_id"] == sp]
        a = [r for r in after if r["sp_id"] == sp]
        bp = {(r["change_file"], r["symbol"]) for r in b}
        ap = {(r["change_file"], r["symbol"]) for r in a}
        removed = sorted(bp - ap)
        now_sp = {(r["change_file"], r["symbol"]) for r in all_now if r["sp_id"] == sp}
        dropped = []
        for pair in removed:
            if pair in now_pairs or pair[0] in ("", "-") or _undecided_resolved(pair, bp, now_sp):
                continue
            src = next(r for r in b if (r["change_file"], r["symbol"]) == pair)
            dropped.append({"change_file": pair[0], "symbol": pair[1], "kind": src["kind"], "content": src["content"]})
        sps[sp] = {"before_rows": [_without_sp(r) for r in b], "after_rows": [_without_sp(r) for r in a],
                   "added": [list(x) for x in sorted(ap - bp)], "removed": [list(x) for x in removed],
                   "dropped": dropped}
    return {"ok": True, "repo": repo, "compared": compared, "sps": sps, "sec6": sec6}


def cmd_chd_diff(args) -> None:
    _out(chd_diff(_cr_path(args), args.cr, args.repo, args.backup, _split(args.sp_ids)))


def _tsp_tcs(cr_path: Path, cr: str, repo: str):
    """その repo の TSP にある TC 番号の集合（TSP が無ければ None）。"""
    p = cr_path / "09_test-spec" / repo / (f"TSP-{cr}-cross.md" if repo == "cross" else f"TSP-{cr}.md")
    if not p.exists():
        return None
    return {m.group(1) for ln in _read_lines(p) for m in [TC_ROW_RE.match(ln)] if m}


def _sync_crs_31(path: Path, rx, designed: set, built: dict):
    """CRS §3.1 の「設計」「実装」の列を直した行の一覧（変わらなければ None）。書き込みはしない。"""
    lines = _read_lines(path)
    sec = mt.find_section(lines, mt.H3_NUM_RE, 3, "3.1")
    t = sec and mt.table_in(lines, *sec)
    cols = [mt.col(t[1], n) for n in ("仕様ID", "設計", "実装")] if t else [None]
    if None in cols:
        raise InputError(f"CRS の「### 3.1」に「仕様ID」「設計」「実装」の列のある表がありません: {path}")
    c_sp, c_design, c_impl = cols
    changed = False
    for r in t[2]:
        cells = mt.split_row(lines[r])
        sp = (ids_in(cells[c_sp], rx)[:1] or [""])[0] if c_sp < len(cells) else ""
        if not sp:
            continue
        cells += [""] * (len(t[1]) - len(cells))
        want = ("✅" if sp in designed else "⬜", "✅" if built.get(sp) else "⬜")
        if (cells[c_design].strip(), cells[c_impl].strip()) != want:
            cells[c_design], cells[c_impl] = want
            lines[r] = mt.join_row(cells)
            changed = True
    return lines if changed else None


def tm_sync(cr_path: Path, cr: str, repos: list, sp_ids, today: str) -> dict:
    """sp_ids の SP の TM の行を作り直す。None は全部の SP（--all。CRS §3.1 の「設計」「実装」も直す）。"""
    whole = sp_ids is None
    tm = cr_path / "03_change-requirements" / f"TM-{cr}.md"
    if not tm.exists():
        out = {"ok": True, "changed": False, "backup": None, "synced": []}
        if whole:
            out.update(missing=True, crs_changed=False, no_design=[], conflicts=[], unfinished_srs=[])
        return out
    crs = car.Crs(cr_path, cr)
    rx = id_re(cr)
    repos = [r for r in repos if r != "cross"]
    chd_rows = {}
    for r in repos:
        _, files = chd_files.resolve_chd_content_files(cr_path / "06_design", r, cr)
        chd_rows[r] = [x for f in files if Path(f).exists() for x in mt.chd_sec4_rows(_read_lines(f), rx)]
    tcs = {}   # repo -> TSP の TC（keep_tcs が、行・TC の repo ごとに初めて使うときに読む）
    lines = tm.read_text(encoding="utf-8").split("\n")
    orig = list(lines)

    def t1():
        sec = mt.find_section(lines, mt.H2_NUM_RE, 2, "1")
        t = sec and mt.table_in(lines, *sec)
        if not t:
            raise InputError(f"TM に「## 1.」の表がありません: {tm}")
        return t

    h = t1()[1]
    c_sp, c_sr = mt.col(h, "SP ID"), mt.col(h, "SR ID")
    c_repo, c_file, c_tc = mt.col(h, "リポジトリ"), mt.col(h, "変更ファイル"), mt.col(h, "テストケース")

    def cell(r, c):
        cells = mt.split_row(lines[r])
        return cells[c].strip().strip("`") if c is not None and c < len(cells) else ""

    def row_sp(r):
        return (ids_in(cell(r, c_sp), rx)[:1] or [""])[0]

    def keep_tcs(value: str, repo: str) -> str:
        def alive(x: str) -> bool:
            m = TC_ITEM_RE.fullmatch(x)
            if not m:
                return True
            owner = m.group(1) or repo
            if owner not in tcs:
                tcs[owner] = _tsp_tcs(cr_path, cr, owner)
            return tcs[owner] is None or m.group(2) in tcs[owner]

        kept = [x for x in TC_SPLIT_RE.split(value) if x and alive(x)]
        return ", ".join(kept) if kept else "-"

    def sp_tcs(rows: list, repo: str) -> str:
        """その SP の前の行の TC の全部（行の repo を先にする）。どの行にも SP の TC を全部書く決まりのため（tm_tests.py）。"""
        found = []
        for r in rows:
            owner = cell(r, c_repo)
            for x in TC_SPLIT_RE.split(cell(r, c_tc)):
                m = TC_ITEM_RE.fullmatch(x)
                if not m:
                    continue
                if not m.group(1) and owner not in NO_SYMBOL:
                    x = f"{owner}/{x}"
                if x not in found:
                    found.append(x)
        return ", ".join(sorted(found, key=lambda x: not x.startswith(f"{repo}/"))) or "-"

    touched = set()   # (repo, 変更ファイル)
    synced = []
    for sp in [s for s in crs.sps if whole or s in sp_ids]:
        t = t1()
        existing = [r for r in t[2] if row_sp(r) == sp]
        old_tc = {}
        for r in existing:
            f = cell(r, c_file)
            if f not in ("", "-"):
                touched.add((cell(r, c_repo), f))
            old_tc[(cell(r, c_repo), f)] = cell(r, c_tc)
        groups = {}
        for repo in repos:
            for x in chd_rows[repo]:
                if x["sp_id"] == sp and x["file"] not in ("", "-"):
                    groups.setdefault((repo, x["file"]), [])
                    if x["symbol"] not in groups[(repo, x["file"])]:
                        groups[(repo, x["file"])].append(x["symbol"])
        if not groups:
            groups = {("-", "-"): ["-"]}
        new_rows = []
        for (repo, f), syms in groups.items():
            if f != "-":
                touched.add((repo, f))
            tc = old_tc[(repo, f)] if (repo, f) in old_tc else sp_tcs(existing, repo)
            vals = {"SP ID": sp, "仕様名": crs.sp_title.get(sp, "-"), "SR ID": crs.sp_sr.get(sp) or "-",
                    "UR ID": crs.sp_ur.get(sp, "-"), "リポジトリ": repo, "変更ファイル": f,
                    "変更シンボル": ", ".join(syms), "テストケース": keep_tcs(tc, repo)}
            row = ["-"] * len(h)
            for key, v in vals.items():
                c = mt.col(h, key)
                if c is not None:
                    row[c] = v
            new_rows.append(mt.join_row(row))
        if existing:
            at = existing[0]
            for r in sorted(existing, reverse=True):
                del lines[r]
        else:
            sr = crs.sp_sr.get(sp)
            same = [r for r in t[2] if sr and c_sr is not None and sr in ids_in(cell(r, c_sr), rx)]
            at = (same[-1] if same else (t[2][-1] if t[2] else t[0] + 1)) + 1
        for k, ln in enumerate(new_rows):
            lines.insert(at + k, ln)
        synced.append(sp)
    if not synced:
        return {"ok": True, "changed": False, "backup": None, "synced": []}

    t = t1()
    sp_has_file = {}
    for r in t[2]:
        sp, f = row_sp(r), cell(r, c_file)
        if not sp:
            continue
        sp_has_file[sp] = sp_has_file.get(sp, False) or f not in ("", "-")

    conflicts = mt.sync_tm_conflicts(lines, rx, repos, None if whole else touched)

    # §3: その SP の SR の行だけ（--all は CRS の全部の SR）
    sec3 = mt.find_section(lines, mt.H2_NUM_RE, 2, "3")
    t3 = sec3 and mt.table_in(lines, *sec3)
    if t3:
        h3 = t3[1]
        c_sr3, c_n = mt.col(h3, "SR ID"), mt.col(h3, "対応SP数")
        c_have, c_state = mt.col(h3, "実装ファイル有無"), mt.col(h3, "状態")
        c_name = mt.col(h3, "SR名")
        srs = (list(crs.sr_sps) if whole
               else list(dict.fromkeys(crs.sp_sr.get(sp) for sp in synced if crs.sp_sr.get(sp))))
        for sr in srs:
            sps = crs.sr_sps.get(sr, [])
            n_have = len([s for s in sps if sp_has_file.get(s)])
            vals = {"SR ID": sr, "SR名": crs.sr_title.get(sr, "-"), "対応SP数": str(len(sps)),
                    "実装ファイル有無": "✅ あり" if n_have else "⬜ なし",
                    "状態": "✅ 実装済み" if sps and n_have == len(sps) else "⚠️ 未実装"}
            t3 = mt.table_in(lines, *mt.find_section(lines, mt.H2_NUM_RE, 2, "3"))
            hit = [r for r in t3[2] if c_sr3 is not None and c_sr3 < len(mt.split_row(lines[r]))
                   and sr in ids_in(mt.split_row(lines[r])[c_sr3], rx)]
            if hit:
                cells = mt.split_row(lines[hit[0]])
                for c, key in ((c_name, "SR名"), (c_n, "対応SP数"), (c_have, "実装ファイル有無"), (c_state, "状態")):
                    if c is not None and c < len(cells):
                        cells[c] = vals[key]
                lines[hit[0]] = mt.join_row(cells)
            else:
                at = (t3[2][-1] if t3[2] else t3[0] + 1) + 1
                lines.insert(at, mt.join_row([vals.get(x.strip(), "-") for x in h3]))

    out = {"ok": True, "changed": lines != orig, "backup": None, "synced": synced}
    writes = []   # (ファイル, 行)
    if lines != orig:
        mt.add_history(lines, f"CHD §4 に合わせて全体を作り直した（{today}）" if whole else
                       f"CRS で書き換えた {'、'.join(synced)} の行を CHD に合わせて作り直した（{today}）", today)
        writes.append((tm, lines))
    if whole:
        designed = {x["sp_id"] for rows in chd_rows.values() for x in rows}
        crs_path = cr_path / "03_change-requirements" / f"CRS-{cr}.md"
        crs_lines = _sync_crs_31(crs_path, rx, designed, sp_has_file)
        if crs_lines:
            mt.add_history(crs_lines, "TM生成に伴い Section 3.1 の設計・実装列を更新", today)
            writes.append((crs_path, crs_lines))
        out.update(missing=False, crs_changed=bool(crs_lines), no_design=[s for s in crs.sps if s not in designed],
                   conflicts=conflicts, unfinished_srs=[
                       sr for sr, sps in crs.sr_sps.items() if not sps or not all(sp_has_file.get(s) for s in sps)])
    if writes:
        try:
            out["backup"] = mt.backup_files(cr_path, RECORD_DIR, [p for p, _ in writes], today)[0]
        except ValueError as e:
            raise InputError(str(e))
        for p, new in writes:
            p.write_text("\n".join(new), encoding="utf-8")
    return out


def cmd_tm_sync(args) -> None:
    _out(tm_sync(_cr_path(args), args.cr, _split(args.repos), None if args.all else _split(args.sp_ids), args.today))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("scan")
    p.add_argument("--cr-path", required=True)
    p.add_argument("--cr", required=True)
    p.add_argument("--repos", required=True)
    p.set_defaults(func=cmd_scan)

    p = sub.add_parser("record")
    p.add_argument("--cr-path", required=True)
    p.add_argument("--cr", required=True)
    p.add_argument("--consumer", required=True)
    p.add_argument("--sp-ids", default=None)
    p.add_argument("--from", dest="from_consumer", default=None)
    p.add_argument("--no-change", action="store_true")
    p.add_argument("--carry-no-change", action="store_true")
    p.add_argument("--unconfirmed", action="store_true")
    p.add_argument("--step", required=True)
    p.add_argument("--today", required=True)
    p.set_defaults(func=cmd_record)

    p = sub.add_parser("origins")
    p.add_argument("--cr-path", required=True)
    p.add_argument("--cr", required=True)
    p.add_argument("--repos", required=True)
    p.add_argument("--origins", required=True)
    p.add_argument("--with-code", action="store_true")
    p.add_argument("--step", required=True)
    p.add_argument("--today", required=True)
    p.set_defaults(func=cmd_origins)

    p = sub.add_parser("defer")
    p.add_argument("--cr-path", required=True)
    p.add_argument("--cr", required=True)
    p.add_argument("--consumer", required=True)
    p.add_argument("--sp-ids", required=True)
    p.add_argument("--step", required=True)
    p.add_argument("--today", required=True)
    p.set_defaults(func=cmd_defer)

    p = sub.add_parser("backup")
    p.add_argument("--cr-path", required=True)
    p.add_argument("--files", required=True)
    p.add_argument("--today", required=True)
    p.set_defaults(func=cmd_backup)

    p = sub.add_parser("chd-diff")
    p.add_argument("--cr-path", required=True)
    p.add_argument("--cr", required=True)
    p.add_argument("--repo", required=True)
    p.add_argument("--backup", required=True)
    p.add_argument("--sp-ids", required=True)
    p.set_defaults(func=cmd_chd_diff)

    p = sub.add_parser("tm-sync")
    p.add_argument("--cr-path", required=True)
    p.add_argument("--cr", required=True)
    p.add_argument("--repos", required=True)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--sp-ids")
    g.add_argument("--all", action="store_true")
    p.add_argument("--today", required=True)
    p.set_defaults(func=cmd_tm_sync)
    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "record":
        if args.no_change and args.from_consumer:
            parser.error("--no-change と --from は同時に使えません")
        if args.carry_no_change and not args.from_consumer:
            parser.error("--carry-no-change には --from が要ります")
        if args.unconfirmed and (args.no_change or args.from_consumer):
            parser.error("--unconfirmed は --no-change・--from と同時に使えません")
    try:
        args.func(args)
    except InputError as e:
        print(str(e), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
