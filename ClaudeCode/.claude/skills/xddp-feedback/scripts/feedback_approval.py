#!/usr/bin/env python3
"""
feedback_approval.py — /xddp-feedback code の、案のレビューの準備・承認の画面・承認の反映と確認項目の報告・CRS に足す項目の一覧を行う CLI

CHD と、コードに合わせて直した案（{CHD}.pending）の確認項目（§7・§7.1）を比べ、変わった行・足した行・消えた行と、
xddp-chd-sync-agent の報告（JSON）にある「人に確かめてほしいこと」を、そのまま人に示せる文にする。

Usage:
  python3 feedback_approval.py prepare --cr CR --cr-path CR_PATH --repo REPO --file CHD [--file CHD ...]
  python3 feedback_approval.py approve --cr CR --cr-path CR_PATH --repo REPO --file CHD [--file CHD ...]
  python3 feedback_approval.py screen --cr CR --cr-path CR_PATH --repo REPO --file CHD [--file CHD ...]
                                      [--renamed OLD=NEW ...]
  python3 feedback_approval.py final  --cr CR --cr-path CR_PATH --repo REPO [--file CHD ...]
  python3 feedback_approval.py items  --cr CR --cr-path CR_PATH --file ITEMS_JSON

置き場所（{CR_PATH}/06_design/{repo}/work/feedback-code/）:
  {CHD のファイル名}.report.json  xddp-chd-sync-agent が書く報告（入力）。4つのキーは必須
      {"rows": [{"no", "reason"}],
       "unstated": [{"rows", "sp", "section", "behavior", "reason"}],      SP に書かれていない動作
       "contradicts": [{"rows", "behavior", "sp", "sp_says", "code_does"}], SP と矛盾する動作
       "nothing_left": [{"rows", "note"}]}                                  確かめることが無くなった行
  approval.md    画面の全文（screen が書く）
  approval.json  一覧（screen が書く。final と SKILL.md が読む）
      {"cr", "repo", "chds": [{"chd", "report", "changed", "added", "removed", "unstated", "contradicts", "nothing_left"}]}
      report: ok / unreadable（無い・読めない・キーが足りない）/ stale（.pending より古い）。
      ok でないとき、空の contradicts は「矛盾が無い」を意味しない
  06_design-review-{X}.md  案のレビュー（CHD-{X}.md の案へのレビュー。prepare が正式なレビューファイルを写し、レビュアーが書き直す）
  reviews.json   prepare の記録（approve と screen が読む）
      {"chds": [{"chd", "ur_id", "draft_review", "round", "completed": [{"id", "count"}], "sha256"}], "warnings": []}
      sha256: prepare のときの正式なレビューファイル（無ければ null）
  final.md       確認項目の報告の全文（approve が書く）
  guard.json     フック（feedback_guard.py）が読む報告の行（approve が書く）
      {"kind": "report", "cr", "crs": CRS の絶対パス, "approval_sha256", "chds": [反映した CHD], "failed": {CHD: 理由}, "lines"}

置き場所（{CR_PATH}/03_change-requirements/work/）:
  feedback-items.md          CRS に足す項目の一覧の全文（items が書く）
  feedback-items-guard.json  フックが読む一覧の行（items が書く）: {"kind": "items", "cr", "crs", "lines"}（空なら []）

prepare の動き（レビューの前。全ファイルを確かめてから書き始める）:
  1. 正式なレビューファイル {CR_PATH}/06_design/{repo}/review/06_design-review-{X}.md を、案のレビューの場所に写す
  2. 案と報告の、CR 番号が省かれた SP の ID を補う（artifact_lint.complete_sp_ids）。更新時刻は変えない（screen が見るため）
  3. reviews.json を書き、sha256 を除いた同じ内容を stdout に出す。round は次のレビューの回数（読めなければ null）

approve の動き（承認された CHD だけを渡す。全ファイルを確かめてから書き始める）:
  CHD ごとに、案を CHD に書く → 案のレビューを正式なレビューファイルに書く → .pending と案のレビューを消す。
  準備の後に正式なレビューファイルが変わった・レビュアーが書いていない・記録が無いときは、レビューを書かずに ⚠️ を出す。
  途中で失敗したら、終わった CHD と残っている CHD を stderr に出す。残っている CHD だけを渡してやり直せる。
  1件でも反映したら、反映した CHD の確認項目の報告（final と同じ内容）を final.md・guard.json と stdout に出す。
  stdout の1行目は `確認項目の報告の全文: {final.md の絶対パス}`（フックがこの行を読む）。途中で失敗したときも出す。
  やり直しでは、approval.json が前と同じ（sha256）なら、先に終わった CHD の分も合わせて出す。
  approval.json が読めない・案（.pending）より古い・CHD の記録が無いときは、反映は行い、報告の代わりに ⚠️ の行を出す。

screen の動き:
  1. 前の回の approval.md・approval.json を消す
  2. §7 の行は番号で、§7.1 の行は「回帰の候補」と「起点」（名前の変更をそろえる）で突き合わせ、すべての列を比べる。
     変わった所が --renamed の名前と行番号（`:29-32` の形）だけの行は、変わった部分だけを1行で出す。ほかは全文を出す
  3. 報告と差分が合わない所・読めない所は ⚠️ を付けて続ける
  4. prepare が SP の ID を補っていれば、画面の終わりに1行出す
  5. stdout の1行目に approval.md の場所、空行の後に、各行の先頭へ `>` を付けた画面を出す

final の動き: approval.json から、直した・足した番号と TSP の案内、矛盾する行などの一覧と直し方の案内を、stdout に出す。
  --file を付けると、そのファイルの分だけを出す（一部だけ承認されたとき）。

items の動き: ITEMS_JSON（[{"kind", "content", "basis", "unstated": bool, "note"（省略可）}]）から、番号付きの一覧と尋ねる文を出す。
  stdout の1行目は `CRS に足す項目の一覧の全文: {feedback-items.md の絶対パス}`（フックがこの行を読む）。空の配列でもよい。

終了コード:
  0 : 出力した（⚠️ があっても 0）
  2 : 使用法の誤り、CHD か .pending が無い、CHD の名前・場所が決まりと違う、読めない・書けない、final で approval.json か指定の CHD の記録が無い、
      approve が途中で失敗した、ITEMS_JSON が配列でない・キーが足りない
"""

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "xddp-common" / "scripts"))

import artifact_lint  # noqa: E402
import md_tables  # noqa: E402
from xddp_resume import REVIEW_COUNT_RE  # noqa: E402

REPORT_KEYS = ("rows", "unstated", "contradicts", "nothing_left")
KIND_REGRESSION = "回帰"
COL_TEXT = "確認内容"
COL_KIND = "確認種別"
ITEM_KEYS = ("kind", "content", "basis", "unstated")
REPORT_LABEL = "確認項目の報告の全文: "   # feedback_guard.py が読む行の始め
ITEMS_LABEL = "CRS に足す項目の一覧の全文: "
NO_VALUE = "（報告に記載なし）"
# 行番号: `src/a.py:29-32`、または単独の `:29-32`。単語や数字の直後の `:30`（時刻・ポート等）は行番号としない
_LINE = r"(?:[A-Za-z0-9_./-]*\.[A-Za-z][A-Za-z0-9]*|(?<!\w)):\d+(?:-\d+)?(?![\w:])"
_LINE_RE = re.compile(_LINE)
_LINE_NUM_RE = re.compile(r":\d+(?:-\d+)?$")


class Fail(Exception):
    pass


class Names:
    """名前の変更の組。元の名前と新しい名前を、同じ名前としてそろえる。"""

    def __init__(self, pairs):
        self.map = {}
        bases = {}
        for old, new in pairs:
            self.map[old] = new
            a, b = old.rsplit("/", 1)[-1], new.rsplit("/", 1)[-1]
            if a != b:
                bases.setdefault(a, set()).add(b)
        for a, targets in bases.items():
            if len(targets) == 1:  # 同じファイル名が2つ以上の変更にあれば、フォルダの無い名前は区別できない
                self.map.setdefault(a, next(iter(targets)))
        alt = "|".join(re.escape(k) for k in sorted(self.map, key=len, reverse=True))
        self.name_rx = re.compile(rf"(?<![A-Za-z0-9_.-])(?:{alt})(?![A-Za-z0-9_-])") if alt else None
        words = set(self.map) | set(self.map.values())
        alt = "|".join(re.escape(k) for k in sorted(words, key=len, reverse=True))
        name = rf"|(?<![A-Za-z0-9_.-])(?:{alt})(?![A-Za-z0-9_-])" if alt else ""
        self.token_rx = re.compile(_LINE + name)

    def canon(self, text: str) -> str:
        return self.name_rx.sub(lambda m: self.map[m.group(0)], text) if self.name_rx else text

    def _plain(self, text: str):
        """行番号を消して名前をそろえた文と、行番号に付いたファイル名の一覧。"""
        files = [self.canon(_LINE_NUM_RE.sub("", x)) for x in _LINE_RE.findall(text)]
        return self.canon(_LINE_RE.sub(":N", text)), files

    def minor(self, old: str, new: str) -> bool:
        """違いが、名前の変更と行番号だけか。行番号のファイル名は、片方で省いてあれば違いとしない。"""
        (a, fa), (b, fb) = self._plain(old), self._plain(new)
        return a == b and all(x == y or not x or not y for x, y in zip(fa, fb))

    def parts(self, old: str, new: str):
        """変わった部分の組。元と新で部分の数が合わなければ None。"""
        a, b = self.token_rx.findall(old), self.token_rx.findall(new)
        if len(a) != len(b):
            return None
        out = []
        for x, y in zip(a, b):
            if x != y and (x, y) not in out:
                out.append((x, y))
        return out or None


def _table(lines: list, sec):
    """節の最初の表の行: [{列名: 値}]。表が無ければ None。"""
    t = sec and md_tables.table_in(lines, *sec)
    if not t:
        return None
    header = [h.strip() for h in t[1]]
    rows = []
    for i in t[2]:
        cells = [c.strip() for c in md_tables.split_row(lines[i])]
        rows.append(dict(zip(header, cells + [""] * (len(header) - len(cells)))))
    return rows


def _read_confirm(path: Path):
    """(§7 の節があるか, §7 の行〔表か必要な列が無ければ None〕, §7.1 の行)"""
    lines = path.read_text(encoding="utf-8").split("\n")
    sec = md_tables.find_section(lines, md_tables.H2_NUM_RE, 2, "7")
    rows = _table(lines, sec)
    if rows and not {"#", COL_TEXT} <= set(rows[0]):
        rows = None
    rows71 = _table(lines, md_tables.find_section(lines, md_tables.H3_NUM_RE, 3, "7.1")) or []
    return sec is not None, rows, rows71


def _keyed(rows: list, key_of):
    """キー（同じキーは出てきた順の番号を付ける）→ 行 と、重なっているキー。"""
    out, seen, dup = {}, {}, set()
    for r in rows:
        k = key_of(r)
        n = seen.get(k, 0)
        seen[k] = n + 1
        if n:
            dup.add(k)
        out[(k, n)] = r
    return out, dup


def _diff(old_rows: list, new_rows: list, key_of):
    """[{"key", "old", "new", "cols"}]（新しい文書の順、消えた行は最後）と、重なっているキー。"""
    old, dup1 = _keyed(old_rows, key_of)
    new, dup2 = _keyed(new_rows, key_of)
    out = []
    for k, r in new.items():
        o = old.get(k)
        if o is None:
            out.append({"key": k[0], "old": None, "new": r, "cols": []})
            continue
        cols = [c for c in list(r) + [c for c in o if c not in r] if o.get(c, "") != r.get(c, "")]
        if cols:
            out.append({"key": k[0], "old": o, "new": r, "cols": cols})
    out += [{"key": k[0], "old": r, "new": None, "cols": []} for k, r in old.items() if k not in new]
    return out, dup1 | dup2


def _one_line(v) -> str:
    return re.sub(r"\s+", " ", str(v)).strip() if v not in (None, "") else ""


def _nos(v) -> list:
    if v is None:
        return []
    return [str(x).strip().lstrip("#") for x in (v if isinstance(v, list) else [v]) if str(x).strip()]


def _read_report(path: Path, pending: Path):
    empty = {k: [] for k in REPORT_KEYS}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return "unreadable", empty
    if not isinstance(data, dict) or not all(
            isinstance(data.get(k), list) and all(isinstance(x, dict) for x in data[k]) for k in REPORT_KEYS):
        return "unreadable", empty
    out = {"rows": [{"no": "".join(_nos(x.get("no"))[:1]), "reason": _one_line(x.get("reason"))} for x in data["rows"]]}
    for k in REPORT_KEYS[1:]:
        out[k] = [{kk: (_nos(vv) if kk == "rows" else _one_line(vv)) for kk, vv in {"rows": [], **x}.items()}
                  for x in data[k]]
    return ("stale" if path.stat().st_mtime < pending.stat().st_mtime else "ok"), out


def _marks(nos: list) -> str:
    return "・".join(f"#{n}" for n in nos)


def _full_row(head: str, d: dict, cols_shown, key_col: str) -> list:
    """全文で出す行。key_col は全文を並べる列。"""
    old, new = d["old"], d["new"]
    out = [head]
    if old is None or new is None:
        out.append(f"- {'新' if old is None else '元'}: {(new or old).get(key_col, '')}")
        return out
    if key_col in d["cols"]:
        out += [f"- 元: {old.get(key_col, '')}", f"- 新: {new.get(key_col, '')}"]
    else:
        out.append(f"- {key_col}（変化なし）: {new.get(key_col, '')}")
    out += [f"- {c}: {old.get(c, '') or '（空）'} → {new.get(c, '') or '（空）'}" for c in cols_shown if c != key_col]
    return out


def _minor_line(head: str, d: dict, names: Names):
    """名前と行番号だけが変わった行の1行。ほかも変わっていれば None。"""
    if d["old"] is None or d["new"] is None:
        return None
    parts = []
    for c in d["cols"]:
        a, b = d["old"].get(c, ""), d["new"].get(c, "")
        p = names.parts(a, b) if names.minor(a, b) else None
        if p is None:
            return None
        parts += [x for x in p if x not in parts]
    return f"- {head}: " + "、".join(f"`{a}` → `{b}`" for a, b in parts)


def _chd_section(chd: str, path: Path, pending: Path, report: dict, names: Names):
    """1つの CHD の変化: {"body", "changed", "added", "removed", "n71", "regression", "bad", "known"}"""
    has_sec, old7, old71 = _read_confirm(path)
    _, new7, new71 = _read_confirm(pending)
    res = {"body": [], "changed": [], "added": [], "removed": [], "n71": 0, "regression": [], "bad": False, "known": None}
    if new7 is None or (old7 is None and not has_sec):
        res["bad"] = True
        res["body"] = [f"⚠️ {chd}: 確認項目の表を読めません。次の2つを見比べてください", f"- 元: `{path}`", f"- 新: `{pending}`"]
        return res
    old7 = old7 or []
    res["known"] = {r["#"] for r in old7 + new7}
    reasons = {}
    for k in ("rows", "unstated"):
        for x in report[k]:
            for no in ([x["no"]] if k == "rows" else x["rows"]):
                if x.get("reason"):
                    reasons.setdefault(no, x["reason"])

    full, minor = [], []
    diffs, dup = _diff(old7, new7, lambda r: r["#"])
    for d in diffs:
        no, row = d["key"], d["new"] or d["old"]
        kind = "added" if d["old"] is None else "removed" if d["new"] is None else "changed"
        res[kind].append(no)
        line = _minor_line(f"#{no}", d, names)
        if line:
            minor.append(line)
            continue
        label = {"added": "足した", "removed": "⚠️ 消えた", "changed": "直した"}[kind]
        head = f"**#{no}（{row.get(COL_KIND, '') or '種別なし'}）{label}** — 理由: {reasons.get(no) or '⚠️ 報告なし'}"
        full += _full_row(head, d, d["cols"], COL_TEXT) + [""]
        if (kind == "changed" and KIND_REGRESSION in (d["old"].get(COL_KIND), d["new"].get(COL_KIND))
                and not names.minor(d["old"][COL_TEXT], d["new"][COL_TEXT])):
            res["regression"].append(no)
    if dup:
        full += [f"⚠️ 番号が重なっています: {_marks(sorted(dup))}", ""]

    def key71(r):
        vals = list(r.values())
        return names.canon(vals[0]), names.canon(vals[1]) if len(vals) > 1 else ""

    diffs, _ = _diff(old71, new71, key71)
    res["n71"] = len(diffs)
    for d in diffs:
        row = d["new"] or d["old"]
        cols = list(row)
        head = f"§7.1 {row[cols[0]]}"
        line = _minor_line(head, d, names)
        if line:
            minor.append(line)
            continue
        label = "足した" if d["old"] is None else "消えた" if d["new"] is None else "直した"
        full += _full_row(f"**{head} {label}** — ⚠️ 名前のほかも変わっています", d, d["cols"], cols[-1]) + [""]
    if full or minor:
        res["body"] = [f"### {chd}"] + full + (["**名前・行番号だけが変わった行**"] + minor if minor else [])
    return res


def _unknown(chd: str, report: dict, known) -> list:
    if known is None:
        return []
    out = []
    for k, label in (("rows", "直した・足した行"), ("unstated", "SP に記載なし"), ("contradicts", "SP と矛盾"),
                     ("nothing_left", "確かめることが無い")):
        for x in report[k]:
            lost = [n for n in ([x["no"]] if k == "rows" else x["rows"]) if n not in known]
            if lost:
                text = x.get("behavior") or x.get("code_does") or x.get("note") or x.get("reason") or NO_VALUE
                out.append(f"- {chd} {_marks(lost)}（{label}）: {text}")
    return out


def _contradict_lines(chd: str, x: dict) -> list:
    where = _marks(x["rows"]) or "（番号の報告なし）"
    out = [f"- {chd} {where}（{x.get('sp') or 'SP-ID の' + NO_VALUE[1:-1]}）" + (f": {x['behavior']}" if x.get("behavior") else "")]
    return out + [f"  - SP: {x.get('sp_says') or NO_VALUE}", f"  - コード: {x.get('code_does') or x.get('behavior') or NO_VALUE}"]


def build_screen(cr: str, repo: str, items: list) -> list:
    """items: [{"chd", "status", "report", "sec"}]。画面の行の一覧。"""
    ask = []
    for status, text in (
            ("unreadable", "エージェントの報告を読めません。SP に無い動作と、SP と矛盾する動作は確かめられていません"),
            ("stale", "前の回の報告かもしれません（報告が、直した案より古い）。SP に無い動作と、SP と矛盾する動作の一覧は、今の案と合わないことがあります")):
        hit = [i["chd"] for i in items if i["status"] == status]
        if hit:
            ask += [f"⚠️ {text}: {'・'.join(hit)}", ""]
    rows = [(i["chd"], x) for i in items for x in i["report"]["unstated"]]
    if rows:
        ask.append("❓ 次の動作は CRS の SP に書かれていません。この動作でよいですか？ "
                   "確認項目はコードに合わせて書いたので、誤っていてもテストでは見つかりません。")
        ask += [f"- {chd} {_marks(x['rows'])}（{x.get('sp') or NO_VALUE[1:-1]}）: {x.get('behavior') or NO_VALUE}。"
                .replace("。。", "。") + f"理由: {x.get('reason') or '理由の記録なし'}" for chd, x in rows]
        ask += ["", f"誤りがあれば、承認せずにコードを直してから `/xddp-feedback {cr} code` をもう一度実行してください。"
                "よければ、承認の後に CRS へ書き足すかを尋ねます。", ""]
    rows = [(i["chd"], x) for i in items for x in i["report"]["contradicts"]]
    if rows:
        ask.append("⚠️ 次の確認項目は、コードの動作が SP と矛盾します。動作の記述は直していません"
                   "（名前・行番号だけを直した行があります）。承認しても、矛盾は残ります。")
        for chd, x in rows:
            ask += _contradict_lines(chd, x)
        ask += ["", f"コードが誤りなら、承認せずにコードを直してから `/xddp-feedback {cr} code` をもう一度実行してください"
                "（承認すると、誤ったコードの内容が CHD の設計に入ります）。",
                "コードが正しければ、承認の後に確認項目か SP を直してください（最後の報告で手順を示します）。", ""]
    rows = [(i["chd"], x) for i in items for x in i["report"]["nothing_left"]]
    if rows:
        ask.append("⚠️ 次の確認項目は、確かめることが無くなっています。行は残しました。承認しても直りません。")
        ask += [f"- {chd} {_marks(x['rows'])}: {x.get('note') or NO_VALUE}" for chd, x in rows] + [""]
    rows = [f"{i['chd']} {_marks(i['sec']['regression'])}" for i in items if i["sec"]["regression"]]
    if rows:
        ask += ["⚠️ 変わってはならないとしていた振る舞いの記述が変わっています。意図した変更かを確かめてください: "
                + "、".join(rows), ""]
    rows = [line for i in items for line in _unknown(i["chd"], i["report"], i["sec"]["known"])]
    if rows:
        ask += ["⚠️ 報告の番号が確認項目の表にありません"] + rows + [""]

    out = [f"## {repo}: 確かめてほしいこと"] + ask if ask else []
    n = {k: sum(len(i["sec"][k]) for i in items) for k in ("changed", "added", "removed")}
    n71 = sum(i["sec"]["n71"] for i in items)
    bodies = [i["sec"]["body"] for i in items if i["sec"]["body"]]
    if not bodies:
        return out + [f"## {repo}: 確認項目の変化はありません"]
    out.append(f"## {repo}: 確認項目の変化（直した {n['changed']}・足した {n['added']}・消えた {n['removed']}、§7.1 は {n71}）")
    for b in bodies:
        out += b + ([""] if b[-1] else [])
    return out


def _quote(lines: list) -> str:
    while lines and not lines[-1]:
        lines = lines[:-1]
    return "\n".join(f"> {x}" if x else ">" for x in lines)


def _work_dir(args) -> Path:
    cr_path = Path(args.cr_path)
    if not cr_path.is_dir():
        raise Fail(f"CR フォルダがありません: {cr_path}")
    return cr_path / "06_design" / args.repo / "work" / "feedback-code"


def _targets(args) -> list:
    """[(CHD, 案, 正式なレビューファイル, 案のレビュー, UR-ID)]。名前・場所・ファイルの有無を確かめる。"""
    work, out = _work_dir(args), []
    design = work.parents[1]
    for f in dict.fromkeys(args.file):
        path, pending = Path(f), Path(f + ".pending")
        m = re.fullmatch(rf"CHD-(({re.escape(args.cr)}-UR-\d+)(?:-\d+)?)\.md", path.name)
        if not m:
            raise Fail(f"CHD のファイル名が CHD-{args.cr}-UR-番号[-番号].md の形ではありません: {path.name}")
        if path.resolve().parent != design.resolve():
            raise Fail(f"CHD が {design} の直下にありません: {path}")
        for p in (path, pending):
            if not p.is_file():
                raise Fail(f"ファイルがありません: {p}")
        name = f"06_design-review-{m.group(1)}.md"
        out.append((path, pending, design / "review" / name, work / name, m.group(2)))
    return out


def _read(path: Path):
    return path.read_bytes() if path.is_file() else None


def _sha(data):
    return None if data is None else hashlib.sha256(data).hexdigest()


def _write(path: Path, data: bytes) -> None:
    """途中までの内容を残さないように、別の名前で書いてから置き換える。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    try:
        tmp.write_bytes(data)
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def _write_same_time(path: Path, data: bytes) -> None:
    st = path.stat()
    _write(path, data)
    os.utime(path, ns=(st.st_atime_ns, st.st_mtime_ns))


def _complete_report(path: Path, chd: Path) -> None:
    """報告の中の SP の ID を補う。JSON として読めなければ、そのままの文で補う。"""
    def fill(v):
        if isinstance(v, str):
            return "\n".join(artifact_lint.complete_sp_ids(v.split("\n"), chd)[0])
        if isinstance(v, list):
            return [fill(x) for x in v]
        return {k: fill(x) for k, x in v.items()} if isinstance(v, dict) else v

    text = path.read_bytes().decode("utf-8")
    try:
        old = json.loads(text)
        new = fill(old)
        done = text if new == old else json.dumps(new, ensure_ascii=False, indent=2) + "\n"
    except ValueError:
        done = fill(text)
    if done != text:
        _write_same_time(path, done.encode("utf-8"))


def _review_records(work: Path):
    """reviews.json の記録: {CHD のファイル名: 記録}。無い・読めないときは None。"""
    try:
        return {c["chd"]: c for c in json.loads((work / "reviews.json").read_text(encoding="utf-8"))["chds"]}
    except (OSError, ValueError, KeyError, TypeError):
        return None


def cmd_prepare(args) -> None:
    work, targets = _work_dir(args), _targets(args)
    work.mkdir(parents=True, exist_ok=True)
    (work / "reviews.json").unlink(missing_ok=True)
    chds, warnings = [], []
    for path, pending, review, draft, ur_id in targets:
        formal, round_no = _read(review), 1
        if formal is None:
            draft.unlink(missing_ok=True)
        else:
            _write(draft, formal)
            m = REVIEW_COUNT_RE.search(formal.decode("utf-8", errors="replace"))
            round_no = int(m.group(1)) + 1 if m else None
            if m is None:
                warnings.append(f"レビュー回数を読めません: {review}")
        text = pending.read_bytes().decode("utf-8")
        lines, counts = artifact_lint.complete_sp_ids(
            text.split("\n"), path, path.read_bytes().decode("utf-8").split("\n"))
        if counts:
            _write_same_time(pending, "\n".join(lines).encode("utf-8"))
        report = work / f"{path.name}.report.json"
        if report.is_file():
            try:
                _complete_report(report, path)
            except UnicodeDecodeError:
                warnings.append(f"報告を読めません: {report}")
        chds.append({"chd": path.name, "ur_id": ur_id, "draft_review": str(draft), "round": round_no,
                     "completed": [{"id": k, "count": n} for k, n in sorted(counts.items())], "sha256": _sha(formal)})
    _write(work / "reviews.json",
           (json.dumps({"chds": chds, "warnings": warnings}, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    print(json.dumps({"chds": [{k: v for k, v in c.items() if k != "sha256"} for c in chds], "warnings": warnings},
                     ensure_ascii=False, indent=2))


def _adopt_review(rec, review: Path, draft: Path):
    """案のレビューを正式なレビューファイルに書く。書けない理由があれば、その文を返す。"""
    new, now = _read(draft), _read(review)
    if rec is None:
        return "準備（prepare）の記録がありません"
    if new is None or _sha(new) == rec.get("sha256"):
        return "今回の案へのレビューが書かれていません"
    if new == now:  # 前の実行で書き終えている（やり直しのとき）
        return None
    if _sha(now) != rec.get("sha256"):
        return "準備の後に、正式なレビューファイルが変わっています"
    _write(review, new)
    return None


def _crs_path(args) -> str:
    return str((Path(args.cr_path) / "03_change-requirements" / f"CRS-{args.cr}.md").resolve())


def _write_json(path: Path, data: dict) -> None:
    _write(path, (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


class Report:
    """approve が出す確認項目の報告。反映の前に作り、反映した CHD を add で足す。"""

    def __init__(self, args, work: Path):
        self.args, self.work = args, work
        js = work / "approval.json"
        self.sha, self.chds, self.mtime, self.error = None, {}, 0, ""
        try:
            data = js.read_bytes()
            self.chds = {c["chd"]: c for c in json.loads(data.decode("utf-8"))["chds"]}
            self.sha, self.mtime = _sha(data), js.stat().st_mtime_ns
        except (OSError, ValueError, KeyError, TypeError) as e:
            self.error = f"approval.json を読めません: {e}"
        self.done, self.failed = [], {}
        try:
            old = json.loads((work / "guard.json").read_text(encoding="utf-8"))
            if self.sha and old["approval_sha256"] == self.sha:   # 同じ回のやり直し
                self.done, self.failed = list(old["chds"]), dict(old["failed"])
        except (OSError, ValueError, KeyError, TypeError):
            pass

    def problem(self, pending: Path, name: str) -> str:
        """その CHD の報告を作れない理由（作れるなら空）。pending を消す前に呼ぶ。"""
        if self.error:
            return self.error
        if self.mtime < pending.stat().st_mtime_ns:
            return "approval.json が案より古い"
        return "" if name in self.chds else "approval.json に記録がありません"

    def add(self, name: str, problem: str) -> None:
        if name not in self.done:
            self.done.append(name)
        self.failed.pop(name, None)
        if problem:
            self.failed[name] = problem

    def emit(self, results: list) -> None:
        ok = [c for n, c in self.chds.items() if n in self.done and n not in self.failed]
        lines = _final_lines(self.args, ok) if ok else [f"## {self.args.repo}: 確認項目"]
        lines += [f"⚠️ {n}: 確認項目の報告を作れませんでした（{_one_line(why)}）" for n, why in self.failed.items()]
        md = self.work / "final.md"
        try:
            _write(md, ("\n".join(lines) + "\n").encode("utf-8"))
            _write_json(self.work / "guard.json", {
                "kind": "report", "cr": self.args.cr, "crs": _crs_path(self.args), "approval_sha256": self.sha,
                "chds": self.done, "failed": self.failed, "lines": [x for x in lines if x.strip()]})
            print(f"{REPORT_LABEL}{md.resolve()}\n")
        except OSError as e:
            print(f"⚠️ 確認項目の報告をファイルに書けませんでした: {e}\n")
        print("\n".join(results) + "\n")
        print(_quote(lines))


def cmd_approve(args) -> None:
    targets, work = _targets(args), _work_dir(args)
    records = _review_records(work) or {}
    report = Report(args, work)
    done, results = [], []
    for path, pending, review, draft, _ in targets:
        try:
            problem = report.problem(pending, path.name)
            _write(path, pending.read_bytes())
            reason = _adopt_review(records.get(path.name), review, draft)
            pending.unlink()
        except OSError as e:
            left = [t[0].name for t in targets[len(done):]]
            if done:
                report.emit(results)
            raise Fail(f"{e}\n反映が終わった CHD: {'・'.join(done) or 'なし'}\n残っている CHD: {'・'.join(left)}")
        done.append(path.name)
        report.add(path.name, problem)
        if reason is None:
            results.append(f"✅ {path.name}: 案を反映し、レビューを {review} に移しました")
            try:
                draft.unlink(missing_ok=True)
            except OSError:
                pass  # 次の prepare が上書きする
            continue
        tail = (f"。案のレビューは、次に `/xddp-feedback {args.cr} code` を実行すると上書きされます。"
                "残す内容は、先に正式なレビューファイルへ写してください") if draft.is_file() else ""
        results.append(f"⚠️ {path.name}: 案を反映しましたが、レビューは移していません（{reason}）。"
                       f"正式なレビューファイル: {review}、案のレビュー: {draft}{tail}")
    report.emit(results)


def cmd_items(args) -> None:
    if len(args.file) != 1:
        raise Fail("items の --file は1つだけ渡してください")
    try:
        items = json.loads(Path(args.file[0]).read_text(encoding="utf-8"))
    except ValueError as e:
        raise Fail(f"{args.file[0]} を JSON として読めません: {e}")
    if not isinstance(items, list):
        raise Fail(f"{args.file[0]} が配列ではありません")
    for n, x in enumerate(items, 1):
        lost = [k for k in ITEM_KEYS if k not in x] if isinstance(x, dict) else list(ITEM_KEYS)
        if lost:
            raise Fail(f"{n} 件目にキーがありません: {'・'.join(lost)}")
    cr_path = Path(args.cr_path)
    if not cr_path.is_dir():
        raise Fail(f"CR フォルダがありません: {cr_path}")
    lines = ["**CRS に足す項目**", ""]
    for n, x in enumerate(items, 1):
        lines.append(f"{n}. {_one_line(x['kind'])}: {_one_line(x['content'])}{'（SP に記載なし）' if x['unstated'] else ''}")
        lines.append(f"   - 根拠: {_one_line(x['basis'])}")
        if x.get("note"):
            lines.append(f"   - {_one_line(x['note'])}")
    if any(x["unstated"] for x in items):
        lines += ["", "「SP に記載なし」の項目を除外すると、その動作は CHD にだけ残ります（実装の細部で、仕様として決めなくてよいもの等）。"]
    lines += ["", "上の項目を CRS へ反映します。よろしいですか？（反映不要な項目があれば番号で除外を指示してください）"]
    if not items:
        lines = ["CRS に足す項目はありません"]
    work = cr_path / "03_change-requirements" / "work"
    md = work / "feedback-items.md"
    _write(md, ("\n".join(lines) + "\n").encode("utf-8"))
    _write_json(work / "feedback-items-guard.json", {
        "kind": "items", "cr": args.cr, "crs": _crs_path(args), "lines": [x for x in lines if x.strip()] if items else []})
    print(f"{ITEMS_LABEL}{md.resolve()}\n")
    print(_quote(lines))


def cmd_screen(args) -> None:
    work = _work_dir(args)
    md, js = work / "approval.md", work / "approval.json"
    work.mkdir(parents=True, exist_ok=True)
    for p in (md, js):
        p.unlink(missing_ok=True)
    pairs = []
    for v in args.renamed:
        old, sep, new = v.partition("=")
        if not (sep and old.strip() and new.strip()):
            raise Fail(f"--renamed は 元の名前=新しい名前 の形で書いてください: {v}")
        pairs.append((old.strip(), new.strip()))
    names = Names(pairs)
    items = []
    for f in dict.fromkeys(args.file):
        path, pending = Path(f), Path(f + ".pending")
        for p in (path, pending):
            if not p.is_file():
                raise Fail(f"ファイルがありません: {p}")
        status, report = _read_report(work / f"{path.name}.report.json", pending)
        items.append({"chd": path.name, "status": status, "report": report,
                      "sec": _chd_section(path.name, path, pending, report, names)})
    lines = build_screen(args.cr, args.repo, items)
    records = _review_records(work)
    if records is None:
        print(f"⚠️ {work / 'reviews.json'} を読めないため、補った SP 番号の数を示せません", file=sys.stderr)
    filled = [(i["chd"], sum(x["count"] for x in (records or {}).get(i["chd"], {}).get("completed", []))) for i in items]
    if any(n for _, n in filled):
        lines += ["", "ℹ️ 省かれていた SP 番号を補いました: " + "、".join(f"{c} {n} か所" for c, n in filled if n)]
    md.write_text("\n".join(lines).rstrip("\n") + "\n", encoding="utf-8")
    js.write_text(json.dumps({"cr": args.cr, "repo": args.repo, "chds": [
        {"chd": i["chd"], "report": i["status"], **{k: i["sec"][k] for k in ("changed", "added", "removed")},
         **{k: i["report"][k] for k in REPORT_KEYS[1:]}} for i in items]}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    print(f"📄 承認の内容の全文: {md}\n\n{_quote(lines)}")


def cmd_final(args) -> None:
    js = _work_dir(args) / "approval.json"
    try:
        chds = json.loads(js.read_text(encoding="utf-8"))["chds"]
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise Fail(f"{js} を読めません: {e}")
    if args.file:
        want = {Path(f).name for f in args.file}
        lost = want - {c["chd"] for c in chds}
        if lost:
            raise Fail(f"{js} に記録がありません: {'・'.join(sorted(lost))}")
        chds = [c for c in chds if c["chd"] in want]
    print(_quote(_final_lines(args, chds)))


def _final_lines(args, chds: list) -> list:
    """approval.json の chds の要素から、確認項目の報告の行を作る。"""
    base, cr, repo = args.cr_path.rstrip("/"), args.cr, args.repo
    out = [f"## {repo}: 確認項目"]
    touched = False
    for c in chds:
        part = [f"{label} {_marks(c[k])}" for k, label in
                (("changed", "直した"), ("added", "足した"), ("removed", "⚠️ 消えた")) if c[k]]
        touched |= bool(part)
        out.append(f"- {c['chd']}: {'、'.join(part) or '変化なし'}")
    out.append("")
    tsp = f"{base}/09_test-spec/{repo}/TSP-{cr}.md"
    if touched and Path(tsp).is_file():
        out += ["確認項目が変わりました。TSP に反映されているかを確かめ、足りなければ次の順で直してください。",
                f"1. `{base}/09_test-spec/{repo}/review/09_test-spec-review.md` の「2. 指摘事項と対応内容」に、"
                "反映する確認項目（CHD のファイル名と番号）を `⬜ 未対応` の行で足す",
                f"2. `/xddp-revise {cr} test {repo}` を実行する", ""]
    bad = [c["chd"] for c in chds if c["report"] != "ok"]
    if bad:
        out += [f"⚠️ SP と矛盾する動作は確かめられていません: {'・'.join(bad)}", ""]
    contra = [(c["chd"], x) for c in chds for x in c["contradicts"]]
    left = [(c["chd"], x) for c in chds for x in c["nothing_left"]]
    if contra:
        out.append("⚠️ コードの動作が SP と矛盾したまま残っている確認項目:")
        for chd, x in contra:
            out += _contradict_lines(chd, x)
        out.append("")
    if left:
        out.append("⚠️ 確かめることが無くなったまま残っている確認項目:")
        out += [f"- {chd} {_marks(x['rows'])}: {x.get('note') or NO_VALUE}" for chd, x in left] + [""]
    if contra or left:
        out += ["直し方:",
                f"- 承認した後にコードの誤りと分かったら、コードを直し、コミットの前に `/xddp-feedback {cr} code` をもう一度実行する。"
                "コードを元に戻した場合は差分に出ないので、次の「確認項目が誤り」と同じ手順で、CHD の設計（§2〜§4・§6）を直す",
                f"- 確認項目が誤りなら、その CHD のレビューファイル（`{base}/06_design/{repo}/review/` の下）の"
                f"「2. 指摘事項と対応内容」に `⬜ 未対応` の行で足し、`/xddp-revise {cr} design {repo}` を実行する",
                f"- SP が誤りなら、`{base}/03_change-requirements/review/03_change-requirements-review.md` に同じ形で足し、"
                f"`/xddp-revise {cr} req` を実行する"]
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, func in (("prepare", cmd_prepare), ("screen", cmd_screen), ("approve", cmd_approve), ("final", cmd_final),
                       ("items", cmd_items)):
        p = sub.add_parser(name)
        p.add_argument("--cr", required=True)
        p.add_argument("--cr-path", required=True)
        if name != "items":
            p.add_argument("--repo", required=True)
        p.add_argument("--file", action="append", default=[], required=name != "final", help="ITEMS_JSON" if name == "items" else "CHD の内容ファイル")
        if name == "screen":
            p.add_argument("--renamed", action="append", default=[], metavar="OLD=NEW", help="名前を変えたファイル")
        p.set_defaults(func=func)
    args = ap.parse_args(argv)
    try:
        args.func(args)
    except (Fail, OSError, UnicodeDecodeError) as e:
        print(f"エラー: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
