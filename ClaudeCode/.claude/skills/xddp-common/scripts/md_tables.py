"""
md_tables.py — 成果物の Markdown の節・表の読み取りと変更履歴の行の追加、書き換える前のファイルの退避（import 専用のライブラリ）

CLI は持たない。表の行の分割は `chd_files.split_row` を使う（セル内の `\\|` を区切りとして数えない）。

呼び出し元（import する）:
  - `xddp-common/scripts/crs_dropped_refs.py`
  - `xddp-common/scripts/crs_added_refs.py`
  - `xddp-common/scripts/crs_rewritten_refs.py`
  - `xddp-common/scripts/crs_json.py`
  - `xddp-common/scripts/review_context.py`
  - `xddp-common/scripts/chd_scope_check.py`
  - `xddp-common/scripts/artifact_lint.py`
  - `xddp-common/scripts/xddp_progress.py`
  - `xddp-common/scripts/xddp_resume.py`
  - `xddp-10-test-run/scripts/tm_tests.py`
  - `xddp-feedback/scripts/feedback_approval.py`
"""

import re
import shutil
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import chd_files  # noqa: E402

HEADING_RE = re.compile(r"^(#{1,6}) ")
H2_NUM_RE = re.compile(r"^## (\d+)\.")
H3_NUM_RE = re.compile(r"^### (\d+\.\d+)")
SEP_ROW_RE = re.compile(r"^\|?[\s:|\-]+\|?$")
INT_RE = re.compile(r"\d+")
HISTORY_HEADING_RE = re.compile(r"^## \d+\. 変更履歴")
SCOPE_HANDLED = "扱う"                  # cross DSN の「### 3.1. SP との対応」の「扱い」の値
SCOPE_UNCONFIRMED = "及ぶと確認できず"
VERSION_LINE_RE = re.compile(r"^(\*\*版数[：:]\*\*\s*)(\S+)(.*)$")


def split_row(line: str) -> list:
    return chd_files.split_row(line)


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
    header = split_row(lines[i])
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


def _first_id(text: str, id_rx):
    m = id_rx.search(text)
    return m.group(0) if m else None


def chd_sp_sections(lines: list, id_rx) -> list:
    """CHD の内容ファイルの §3 の `### ` の見出しのうち ID を持つもの: [{"sp_id", "line"}]（出現順。line は 0 始まり）。"""
    sec = find_section(lines, H2_NUM_RE, 2, "3")
    if not sec:
        return []
    out = []
    for s, _ in sections(lines, 3):
        if sec[0] < s < sec[1]:
            sp = _first_id(lines[s], id_rx)
            if sp:
                out.append({"sp_id": sp, "line": s})
    return out


def chd_sec4_rows(lines: list, id_rx) -> list:
    """CHD の内容ファイルの §4 の表の行: [{"sp_id", "file", "symbol", "line"}]（line は 0 始まり）。"""
    sec = find_section(lines, H2_NUM_RE, 2, "4")
    t = sec and table_in(lines, *sec)
    if not t:
        return []
    c_id, c_file, c_sym = col(t[1], "仕様ID"), col(t[1], "変更ファイル"), col(t[1], "変更シンボル")
    if c_id is None:
        return []
    out = []
    for r in t[2]:
        cells = split_row(lines[r])

        def cell(c):
            return cells[c].strip().strip("`") if c is not None and c < len(cells) else ""

        sp = _first_id(cell(c_id), id_rx)
        if sp:
            out.append({"sp_id": sp, "file": cell(c_file) or "-", "symbol": cell(c_sym) or "-", "line": r})
    return out


def cross_scope_rows(lines: list, id_rx) -> list:
    """cross DSN の「### 3.1. SP との対応」の表の行: [{"sp_id", "scope", "note", "line"}]（line は 0 始まり）。

    scope は書かれた値のまま返す（決まりの値かは見ない）。節・表・列が無ければ空。
    """
    sec = find_section(lines, H3_NUM_RE, 3, "3.1")
    t = sec and table_in(lines, *sec)
    if not t:
        return []
    cols = [col(t[1], name) for name in ("SP ID", "扱い", "インタフェース・理由")]
    if None in cols:
        return []
    out = []
    for r in t[2]:
        cells = split_row(lines[r])
        c_id, scope, note = (cells[c].strip() if c < len(cells) else "" for c in cols)
        sp = _first_id(c_id, id_rx)
        if sp:
            out.append({"sp_id": sp, "scope": scope.strip("`").strip(), "note": note, "line": r})
    return out


def cross_scope(lines: list, id_rx) -> dict:
    """SP-ID → その SP の最初の行（cross_scope_rows の要素）。

    扱いが決まりの値でない SP と、同じ SP の行の扱いが食い違う SP は入れない（呼び出し元は、表に無い SP と同じに扱う）。
    """
    by_sp = {}
    for row in cross_scope_rows(lines, id_rx):
        by_sp.setdefault(row["sp_id"], []).append(row)
    return {sp: rows[0] for sp, rows in by_sp.items()
            if rows[0]["scope"] in (SCOPE_HANDLED, SCOPE_UNCONFIRMED) and len({r["scope"] for r in rows}) == 1}


def _blank(v: str) -> bool:
    return v.strip() in ("", "-", "—")


def sync_tm_conflicts(lines: list, id_rx, repos: list, touched=None) -> list:
    """TM の「## 2.」（SP 間の修正ファイルの衝突）の行を、「## 1.」の行から（リポジトリ, 変更ファイル）の組ごとに直す。

    touched は直す組の集合（None は全部）。同じ名前のファイルは、repo が違っても一緒に直す（repo 名の無い古い行を
    分けるため）。2つ以上の SP が直す組を1行にし、それ以外の行を消す。1行も無くなれば `（なし）` の行を置く。
    「衝突リスク」「備考」等は同じ組の行の値を残す（組の行が無く repo 名の無い行だけなら、そのファイルの repo が
    1つのときだけ引き継ぐ）。ファイルパス列は、repos（cross を除く）が2つ以上なら `{repo}: {ファイル}`。
    lines をその場で書き換え、衝突の一覧 [{"repo", "file", "sp_ids"}]（全部の組。「## 1.」の順）を返す。
    """
    repos = [r for r in repos if r != "cross"]
    sec1 = find_section(lines, H2_NUM_RE, 2, "1")
    t1 = sec1 and table_in(lines, *sec1)
    groups, names = {}, set(repos)
    if t1:
        cols = [col(t1[1], n) for n in ("SP ID", "リポジトリ", "変更ファイル")]
        for r in t1[2]:
            cells = split_row(lines[r])
            sp, repo, f = (cells[c].strip().strip("`") if c is not None and c < len(cells) else "" for c in cols)
            sp = _first_id(sp, id_rx)
            if not sp or _blank(f):
                continue
            names.add(repo)
            sps = groups.setdefault((repo, f), [])
            if sp not in sps:
                sps.append(sp)
    found = {g: sps for g, sps in groups.items() if len(sps) >= 2}
    conflicts = [{"repo": g[0], "file": g[1], "sp_ids": sps} for g, sps in found.items()]

    sec2 = find_section(lines, H2_NUM_RE, 2, "2")
    t2 = sec2 and table_in(lines, *sec2)
    c_f = col(t2[1], "ファイルパス") if t2 else None
    if c_f is None:
        return conflicts
    header = t2[1]
    c_list, c_risk = col(header, "修正SP一覧", "修正SP"), col(header, "衝突リスク")

    def key_of(label: str):
        s = label.strip().strip("`").strip()
        for repo in names:
            if s.startswith(repo + ":"):
                return repo, s[len(repo) + 1:].strip().strip("`")
        return None, s

    files = None if touched is None else {f for _, f in touched}
    rows, none_line = [], None   # rows: [組, セル, 元の行]
    for r in t2[2]:
        cells = split_row(lines[r])
        label = cells[c_f] if c_f < len(cells) else ""
        if "（なし）" in lines[r]:
            none_line = none_line or lines[r]
        else:
            rows.append([key_of(label), cells + [""] * (len(header) - len(cells)), lines[r]])

    def merged(g, hits):
        """組 g の行。hits はその組の行（無ければ引き継ぐ repo 名の無い行）。"""
        cells = list(hits[0][1]) if hits else ["-"] * len(header)
        for h in hits[1:]:
            cells = [b if _blank(a) else a for a, b in zip(cells, h[1])]
        cells[c_f] = f"{g[0]}: {g[1]}" if len(repos) >= 2 and not _blank(g[0]) else g[1]
        if c_list is not None:
            cells[c_list] = ", ".join(found[g])
        if c_risk is not None and _blank(cells[c_risk]):
            cells[c_risk] = "⚠️ 要確認"
        return join_row(cells)

    out, done = [], set()
    for key, _, raw in rows:
        if files is not None and key[1] not in files:
            out.append(raw)
            continue
        here = [key] if key[0] is not None else [g for g in found if g[1] == key[1]]
        for g in here:
            if g in done or g not in found:
                continue
            done.add(g)
            own = [x for x in rows if x[0] == g]
            only = len([x for x in groups if x[1] == g[1]]) == 1
            out.append(merged(g, own or ([x for x in rows if x[0] == (None, g[1])] if only else [])))
    for g in found:
        if g not in done and (files is None or g[1] in files):
            out.append(merged(g, []))
    if not out:
        out = [none_line or join_row(["（なし）"] + ["-"] * (len(header) - 1))]
    at = t2[0] + 1
    if at < len(lines) and is_sep_row(lines[at]):
        at += 1
    for r in reversed(t2[2]):
        del lines[r]
    lines[at:at] = out
    return conflicts


def bump_version(v: str):
    try:
        d = Decimal(v)
    except InvalidOperation:
        return None
    places = len(v.split(".")[1]) if "." in v else 1
    q = Decimal(1).scaleb(-max(places, 1))
    return str((d + Decimal("0.1")).quantize(q))


def add_history(lines: list, text: str, today: str, skip=frozenset()):
    """「## N. 変更履歴」の表の最後の行（skip の行を除く）の後に行を足し、版数を 0.1 上げる。

    版数は表の最後の行の版数 + 0.1（読めなければ「**版数：**」の行の版数 + 0.1）。「**版数：**」の行も
    同じ値にする。lines をその場で書き換える。足した行の1つ前の行番号を返す（表が無ければ None）。
    呼び出し元は、それより後ろの行番号を1つずらす。
    """
    hist = None
    for s, e in sections(lines, 2):
        if HISTORY_HEADING_RE.match(lines[s]):
            hist = (s, e)
    new_ver = None
    for ln in lines:
        m = VERSION_LINE_RE.match(ln)
        if m:
            new_ver = bump_version(m.group(2))
            break
    insert_at = None
    t = hist and table_in(lines, *hist)
    if t:
        h = t[1]
        c_ver = col(h, "版数")
        last = [r for r in t[2] if r not in skip]
        if last and c_ver is not None:
            cells = split_row(lines[last[-1]])
            if c_ver < len(cells):
                v = bump_version(cells[c_ver].strip())
                if v:
                    new_ver = v
        row = []
        for name in h:
            n = name.strip()
            row.append({"版数": new_ver or "-", "日付": today, "変更者": "AI",
                        "変更内容": text}.get(n, "-"))
        insert_at = (last[-1] if last else t[0] + 1)
        lines.insert(insert_at + 1, join_row(row))
    if new_ver:
        for k, ln in enumerate(lines):
            m = VERSION_LINE_RE.match(ln)
            if m:
                lines[k] = f"{m.group(1)}{new_ver}{m.group(3)}"
                break
    return insert_at


def backup_files(cr_path: Path, record_dir: Path, files: list, today: str):
    """files（CR フォルダからの相対パスか Path）を {record_dir}/{today}-{連番}/ へ、CR フォルダからの相対パスのまま写す。

    record_dir は CR フォルダからの相対パス。(退避先〔CR フォルダからの相対パス。写したファイルが無ければ None〕,
    無かったファイル〔渡されたままの文字列〕) を返す。CR フォルダの外のファイルは ValueError。
    """
    cr_path = Path(cr_path)
    root = cr_path.resolve()
    found, missing = [], []
    for raw in files:
        p = Path(raw)
        if not p.is_absolute():
            p = cr_path / p
        try:
            rel = p.resolve().relative_to(root)
        except ValueError:
            raise ValueError(f"CR フォルダの外のファイルは退避できません: {raw}")
        if not p.exists():
            missing.append(str(raw))
            continue
        found.append((p, rel))
    if not found:
        return None, missing
    base = cr_path / record_dir
    n = 1
    while (base / f"{today}-{n}").exists():
        n += 1
    dst_dir = base / f"{today}-{n}"
    for p, rel in found:
        dst = dst_dir / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, dst)
    return dst_dir.relative_to(cr_path).as_posix(), missing
