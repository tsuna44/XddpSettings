"""
trs_human.py — テスト結果記録（TRS）の、人が実施するテストケースの一覧と、人の結果の記入（工程10）

標準ライブラリのみに依存する。表の解析は xddp-common/scripts/md_sections.py を使う。

Usage:
  python3 trs_human.py pending --cr-path C --cr CR [--include-not-run] [--repo-path REPO=PATH ...]
  python3 trs_human.py record  --cr-path C --cr CR --input F [--input F2 ...]

pending（stdout の JSON: {"RUN_NO", "ITEMS", "UNANALYZED_NGS", "TSP_NEWER", "WARNINGS"}）:
  RUN_NO          `{C}/10_test-results/*/TRS-{CR}-{数字列}.md` の最大の実施回数（ファイル名のままの文字列。例 "02"）。
  ITEMS           その実施回数の各 TRS の「## 2. テスト結果一覧」で結果が `人の確認待ち` の行
                  （--include-not-run なら `未実施` も）。各件は {"trs_file", "repo", "tc", "result", "test_item",
                  "env", "precondition", "steps", "expected", "prev"}。env〜expected は対応する TSP の §3 の表の行から
                  列名（確認環境・前提条件・操作・入力・期待結果）で取る（無い列は空）。TSP は
                  `{C}/09_test-spec/{repo}/TSP-{CR}.md`（cross は `cross/TSP-{CR}-cross.md`）。
                  prev は、同じリポジトリの1つ前の実施回数の TRS で、同じ TC の確認者が人で結果が OK／NG だった場合の
                  {"run_no", "result", "observed"}（無ければ null）。
  UNANALYZED_NGS  その実施回数の各 TRS の「## 3. NG詳細」の NG のうち、確認者が人で、「NG の種別」がテンプレートのまま
                  （`／` を含む）または行が無いもの。各件は {"trs_file", "repo", "tc", "ng"}（ng は `NG-001` 等）。
  TSP_NEWER       その実施回数の TRS より更新時刻が新しい TSP のパス（同じリポジトリの TRS と比べる）。
  WARNINGS        TSP が無い・TSP に TC が無い・§2 の表が無い 等。--repo-path（リポジトリ名=そのパス。複数回指定できる）が
                  1つ以上あれば、§1 の「自動テストのコード」も見る: 書かれていない（AI が結果を出した TC があるときだけ）、
                  ファイルが無い、パスの後ろに括弧書きの説明が付いている、置いてよい場所（リポジトリは --repo-path の中、cross は `{C}/10_test-results/cross/tests/`
                  の中）の外にある。`なし` で始まる値と、--repo-path に無いリポジトリは見ない。
  終了コード: 0 = 成功（0件を含む）／1 = TRS が無い・読めない／2 = 使用法エラー

record（stdout の JSON: {"ok", "updated", "ng_added", "errors"}）:
  --input は JSON の配列のファイル: [{"trs_file", "tc", "result": "OK"|"NG", "observed": "…", "carried_from": "01"（任意）}]。
  trs_file は pending が返したパス（相対パスで見つからなければ --cr-path からの相対とみなす）。
  各件: §2 の行の確認者を `人`（carried_from があれば `人（{carried_from}回目から引き継ぎ）`）、結果、観測値を書く。
  §1 の OK・NG・未実施・人の確認待ちの件数を §2 から数え直す（人の確認待ちの行が無ければ未実施の行の後に足す）。
  NG なら §3 に `### NG-{次の番号}（{tc}）` の表を足す（確認者 人、テスト項目・対応確認項目・期待結果・再現手順は TSP から、
  実際の結果は observed、原因分析・NG の種別・影響・優先度はテンプレートの値のまま）。
  updated: [{"trs_file", "tc", "result"}]、ng_added: [{"trs_file", "tc", "ng"}]、errors: [{"trs_file", "tc", "reason"}]。
  入力の誤り（ファイル・JSON の形の誤り、TRS・TC が無い、その行の結果が `人の確認待ち`・`未実施` でない、結果の値が
  OK／NG でない、NG で observed が空、同じ TRS・TC の重複）が1件でもあれば、何も書かずに終了コード 1。
  終了コード: 0 = 成功／1 = 入力の誤り（何も書かない）／2 = 使用法エラー
"""

import argparse
import json
import re
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
SKILLS_ROOT = SCRIPT_DIR.parent.parent
sys.path.insert(0, str(SKILLS_ROOT / "xddp-common" / "scripts"))
from md_sections import headings, join_row, norm, section_range, split_row, tables  # noqa: E402

PENDING = "人の確認待ち"
NOT_RUN = "未実施"
HUMAN = "人"
COUNT_ROWS = ("OK", "NG", NOT_RUN, PENDING)
TEST_CODE = "自動テストのコード"
OBS_COLUMN = "NG の現象・未実施の理由・人の観測値"
NONE_WORDS = {"なし", "（なし）", "(なし)"}
NG_HEAD_RE = re.compile(r"^NG-(\d+)\s*[（(]\s*([^）)]*?)\s*[）)]")
TRS_NAME_RE = r"^TRS-{cr}-(\d+)\.md$"

NG_TEMPLATE_VALUES = [
    ("原因分析", "{推定される原因}"),
    ("NG の種別", "実装の誤り（修正済み）／実装の誤り（未修正）／設計の誤り／要求の誤り／期待結果の誤り／原因未特定"),
    ("変更設計書への影響", "あり（{CHD のセクション・項目名}: {修正内容の要旨}）／なし"),
    ("変更要求仕様書への影響", "あり（{SP-ID}: {修正内容の要旨}）／なし"),
    ("対応優先度", "高／中／低"),
]


# ---------------------------------------------------------------------------
# 読み取り
# ---------------------------------------------------------------------------

def _lines(path: Path):
    return path.read_text(encoding="utf-8").split("\n")


def _section(lines, number: str):
    """`## {number} …` の節の (start, end)。無ければ None。"""
    heads = headings(lines)
    for k, h in enumerate(heads):
        if h[1] == 2 and norm(h[2]).startswith(number + " "):
            return section_range(lines, heads, k)
    return None


def _cell(header, cells, name):
    hdr = [norm(c) for c in header]
    if name not in hdr:
        return None
    i = hdr.index(name)
    return cells[i] if i < len(cells) else ""


def _results_table(lines):
    """§2 の表（TC番号の列を持つ最初の表）。無ければ None。"""
    rng = _section(lines, "2.")
    if rng is None:
        return None
    for t in tables(lines, *rng):
        if "TC番号" in [norm(c) for c in t["header"]]:
            return t
    return None


def _obs_index(header):
    hdr = [norm(c) for c in header]
    return hdr.index(norm(OBS_COLUMN)) if norm(OBS_COLUMN) in hdr else len(hdr) - 1


def _ng_tables(lines):
    """§3 の NG の [(ng, head_tc, {項目: 内容})]。"""
    rng = _section(lines, "3.")
    if rng is None:
        return []
    heads = headings(lines)
    out = []
    for k, h in enumerate(heads):
        if not (rng[0] <= h[0] < rng[1]) or h[1] != 3:
            continue
        m = NG_HEAD_RE.match(norm(h[2]))
        if not m:
            continue
        start, end = section_range(lines, heads, k)
        rows = {}
        for t in tables(lines, start, end):
            for _, cells in t["rows"]:
                if len(cells) >= 2:
                    rows[norm(cells[0])] = cells[1]
            break
        out.append((f"NG-{m.group(1)}", m.group(2), rows))
    return out


def _trs_runs(dir_path: Path, cr: str):
    """{run_no(str): path}。"""
    pat = re.compile(TRS_NAME_RE.format(cr=re.escape(cr)))
    runs = {}
    if dir_path.is_dir():
        for f in dir_path.iterdir():
            m = pat.match(f.name)
            if m and f.is_file():
                runs[m.group(1)] = f
    return runs


def _tsp_path(cr_path: Path, cr: str, repo: str) -> Path:
    name = f"TSP-{cr}-cross.md" if repo == "cross" else f"TSP-{cr}.md"
    return cr_path / "09_test-spec" / repo / name


def _tsp_row(tsp_file: Path, tc: str):
    """TSP §3 の表から TC の行を {列名: 値} で返す。無ければ None。"""
    if not tsp_file.is_file():
        return None
    lines = _lines(tsp_file)
    rng = _section(lines, "3.") or (0, len(lines))
    for t in tables(lines, *rng):
        hdr = [norm(c) for c in t["header"]]
        if "TC番号" not in hdr:
            continue
        ti = hdr.index("TC番号")
        for _, cells in t["rows"]:
            if ti < len(cells) and norm(cells[ti]) == tc:
                return {h: (cells[i] if i < len(cells) else "") for i, h in enumerate(hdr)}
    return None


def _latest(cr_path: Path, cr: str):
    """(RUN_NO, [(repo, trs_path)])。TRS が無ければ (None, [])。"""
    base = cr_path / "10_test-results"
    per_repo = {}
    if base.is_dir():
        for d in sorted(p for p in base.iterdir() if p.is_dir()):
            runs = _trs_runs(d, cr)
            if runs:
                per_repo[d.name] = runs
    if not per_repo:
        return None, []
    run_no = max((r for runs in per_repo.values() for r in runs), key=int)
    files = [(repo, runs[run_no]) for repo, runs in per_repo.items() if run_no in runs]
    return run_no, files


# ---------------------------------------------------------------------------
# pending
# ---------------------------------------------------------------------------

def _prev_result(cr_path: Path, cr: str, repo: str, run_no: str, tc: str):
    runs = _trs_runs(cr_path / "10_test-results" / repo, cr)
    older = [r for r in runs if int(r) < int(run_no)]
    if not older:
        return None
    prev_no = max(older, key=int)
    lines = _lines(runs[prev_no])
    t = _results_table(lines)
    if t is None:
        return None
    oi = _obs_index(t["header"])
    for _, cells in t["rows"]:
        if norm(_cell(t["header"], cells, "TC番号") or "") != tc:
            continue
        who = norm(_cell(t["header"], cells, "確認者") or "")
        result = norm(_cell(t["header"], cells, "結果") or "")
        if who.startswith(HUMAN) and result in ("OK", "NG"):
            return {"run_no": prev_no, "result": result, "observed": cells[oi] if oi < len(cells) else ""}
    return None


def _test_code_value(lines):
    """§1 の「自動テストのコード」の値。行が無ければ空文字列。"""
    rng = _section(lines, "1.")
    for t in tables(lines, *rng) if rng else []:
        for _, cells in t["rows"]:
            if len(cells) >= 2 and norm(cells[0]) == TEST_CODE:
                return cells[1].strip()
    return ""


def _split_names(value):
    """`, ` で区切る。括弧の中の `, ` では区切らない（パスの後ろに付いた説明を割らないため）。"""
    out, depth, start = [], 0, 0
    for i, ch in enumerate(value):
        if ch in "（(":
            depth += 1
        elif ch in "）)":
            depth = max(0, depth - 1)
        elif ch == "," and depth == 0 and value[i + 1:i + 2].isspace():
            out.append(value[start:i])
            start = i + 1
    return [n for n in (x.strip().strip("`") for x in out + [value[start:]]) if n]


def _without_note(base: Path, name: str):
    """パスの後ろに括弧書きの説明が付いていれば、説明を除いたパス。付いていなければ None。
    括弧を含む名前のファイルと区別するため、そのままでは無く、除くとファイルがあるときだけ説明とみなす。"""
    if (base / name).is_file():
        return None
    for m in re.finditer(r"[（(]", name):
        path = name[:m.start()].strip().strip("`")
        if path and (base / path).is_file():
            return path
    return None


def _test_code_warnings(cr_path: Path, repo: str, trs: Path, lines, results, repo_paths):
    if repo == "cross":
        base, allowed = cr_path, cr_path / "10_test-results" / "cross" / "tests"
    elif repo in repo_paths:
        base = allowed = repo_paths[repo]
    else:
        return []
    value = _test_code_value(lines)
    if value.startswith("なし"):
        return []
    if not value or "{" in value:
        by_ai = results and any(
            norm(_cell(results["header"], c, "確認者") or "") == "AI"
            and norm(_cell(results["header"], c, "結果") or "") in ("OK", "NG") for _, c in results["rows"])
        return [f"自動テストのコードの置き場所が書かれていません: {trs}"] if by_ai else []
    out = []
    for name in _split_names(value):
        bare = _without_note(base, name)
        path = (base / (bare or name)).resolve()
        if allowed.resolve() not in path.parents:
            out.append(f"自動テストのコードが、決められた場所（{allowed}）の外にあります: {name}（{trs}）")
        elif bare:
            out.append(f"自動テストのコードの行に、パスの後ろの説明があります。パスだけ（{bare}）に直してください: {trs}")
        elif not path.is_file():
            out.append(f"自動テストのコードのファイルがありません: {name}（{trs}）")
    return out


def pending(cr_path: Path, cr: str, include_not_run: bool, repo_paths=None):
    res = {"RUN_NO": None, "ITEMS": [], "UNANALYZED_NGS": [], "TSP_NEWER": [], "WARNINGS": []}
    run_no, files = _latest(cr_path, cr)
    if run_no is None:
        res["WARNINGS"].append(f"TRS がありません: {cr_path / '10_test-results'}")
        return res, 1
    res["RUN_NO"] = run_no
    wanted = {PENDING, NOT_RUN} if include_not_run else {PENDING}
    try:
        for repo, trs in files:
            lines = _lines(trs)
            tsp = _tsp_path(cr_path, cr, repo)
            if tsp.is_file() and tsp.stat().st_mtime > trs.stat().st_mtime:
                res["TSP_NEWER"].append(str(tsp))
            t = _results_table(lines)
            if repo_paths:
                res["WARNINGS"].extend(_test_code_warnings(cr_path, repo, trs, lines, t, repo_paths))
            if t is None:
                res["WARNINGS"].append(f"TRS に「## 2. テスト結果一覧」の表がありません: {trs}")
            else:
                for _, cells in t["rows"]:
                    result = norm(_cell(t["header"], cells, "結果") or "")
                    if result not in wanted:
                        continue
                    tc = norm(_cell(t["header"], cells, "TC番号") or "")
                    row = _tsp_row(tsp, tc)
                    if row is None:
                        res["WARNINGS"].append(f"TSP に {tc} がありません: {tsp}")
                        row = {}
                    res["ITEMS"].append({
                        "trs_file": str(trs), "repo": repo, "tc": tc, "result": result,
                        "test_item": _cell(t["header"], cells, "テスト項目") or row.get("テスト項目", ""),
                        "env": row.get("確認環境", ""),
                        "precondition": row.get("前提条件", ""),
                        "steps": row.get("操作・入力", ""),
                        "expected": row.get("期待結果", ""),
                        "prev": _prev_result(cr_path, cr, repo, run_no, tc),
                    })
            for ng, head_tc, rows in _ng_tables(lines):
                who = norm(rows.get("確認者", ""))
                kind = rows.get("NG の種別")
                if who.startswith(HUMAN) and (kind is None or "／" in kind):
                    res["UNANALYZED_NGS"].append({
                        "trs_file": str(trs), "repo": repo,
                        "tc": norm(rows.get("TC番号", head_tc)), "ng": ng,
                    })
    except (OSError, UnicodeDecodeError) as e:
        res["WARNINGS"].append(f"TRS を読めません: {e}")
        return res, 1
    return res, 0


# ---------------------------------------------------------------------------
# record
# ---------------------------------------------------------------------------

def _esc(text: str) -> str:
    return text.replace("|", "\\|").replace("\r\n", "\n").replace("\n", "<br>").strip()


def _resolve_trs(cr_path: Path, value: str) -> Path:
    p = Path(value)
    if not p.is_absolute() and not p.exists():
        p = cr_path / value
    return p


def _load_inputs(paths, errors):
    entries = []
    for f in paths:
        try:
            data = json.loads(Path(f).read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            errors.append({"trs_file": None, "tc": None, "reason": f"入力 {f} を読めません: {e}"})
            continue
        if not isinstance(data, list):
            errors.append({"trs_file": None, "tc": None, "reason": f"入力 {f} は JSON の配列でなければなりません"})
            continue
        for e in data:
            if not isinstance(e, dict) or not isinstance(e.get("trs_file"), str) or not isinstance(e.get("tc"), str):
                errors.append({"trs_file": None, "tc": None, "reason": f"入力 {f} の件に trs_file・tc がありません: {e}"})
                continue
            entries.append(e)
    return entries


def _set_count(lines, name, value):
    rng = _section(lines, "1.")
    if rng is None:
        return
    for t in tables(lines, *rng):
        idx_after = None
        for idx, cells in t["rows"]:
            key = norm(cells[0]) if cells else ""
            if key == name:
                old = cells[1] if len(cells) > 1 else ""
                cells = list(cells) + [""] * (2 - len(cells))
                cells[1] = f"{value}件" if not re.fullmatch(r"\d+", norm(old)) else str(value)
                lines[idx] = join_row(cells)
                return
            if key == NOT_RUN:
                idx_after = idx
        if name == PENDING and idx_after is not None:
            lines.insert(idx_after + 1, join_row([PENDING, f"{value}件"]))
        return


def _recount(lines):
    t = _results_table(lines)
    if t is None:
        return
    counts = dict.fromkeys(COUNT_ROWS, 0)
    for _, cells in t["rows"]:
        r = norm(_cell(t["header"], cells, "結果") or "")
        if r in counts:
            counts[r] += 1
    for name in COUNT_ROWS:
        _set_count(lines, name, counts[name])


def _append_ng(lines, tc, test_item, observed, tsp_row):
    existing = [int(n[3:]) for n, _, _ in _ng_tables(lines)]
    ng = f"NG-{(max(existing) + 1) if existing else 1:03d}"
    row = tsp_row or {}
    ref = row.get("対応確認項目") or row.get("対応するテスト要求") or ""
    steps = " → ".join(v for v in (row.get("前提条件", ""), row.get("操作・入力", "")) if v)
    block = [
        f"### {ng}（{tc}）", "",
        "| 項目 | 内容 |", "|------|------|",
        join_row(["TC番号", tc]),
        join_row(["テスト項目", test_item or row.get("テスト項目", "")]),
        join_row(["確認者", HUMAN]),
        join_row(["対応確認項目", ref]),
        join_row(["期待結果", row.get("期待結果", "")]),
        join_row(["実際の結果", _esc(observed)]),
        join_row(["再現手順", steps]),
    ] + [join_row([k, v]) for k, v in NG_TEMPLATE_VALUES] + [""]
    rng = _section(lines, "3.")
    if rng is None:
        insert_at = len(lines)
        block = ["## 3. NG詳細", ""] + block
    else:
        start, end = rng
        if not existing:
            for i in range(start, end):
                if norm(lines[i]) in NONE_WORDS:
                    del lines[i]
                    end -= 1
                    break
        insert_at = end
        while insert_at > start and (not lines[insert_at - 1].strip() or lines[insert_at - 1].strip() == "---"):
            insert_at -= 1
        block = [""] + block
    lines[insert_at:insert_at] = block
    return ng


def record(cr_path: Path, cr: str, inputs):
    res = {"ok": False, "updated": [], "ng_added": [], "errors": []}
    entries = _load_inputs(inputs, res["errors"])
    docs, seen, plan = {}, set(), []
    for e in entries:
        trs = _resolve_trs(cr_path, e["trs_file"])
        tc = norm(e["tc"])
        err = lambda reason: res["errors"].append({"trs_file": e["trs_file"], "tc": tc, "reason": reason})  # noqa: E731
        key = (str(trs.resolve()) if trs.exists() else str(trs), tc)
        if key in seen:
            err("同じ TRS・TC の件が重複しています")
            continue
        seen.add(key)
        if not trs.is_file():
            err("TRS がありません")
            continue
        if key[0] not in docs:
            try:
                docs[key[0]] = (trs, _lines(trs))
            except (OSError, UnicodeDecodeError) as ex:
                err(f"TRS を読めません: {ex}")
                continue
        lines = docs[key[0]][1]
        result = e.get("result")
        if result not in ("OK", "NG"):
            err("結果は OK か NG でなければなりません")
            continue
        observed = e.get("observed") if isinstance(e.get("observed"), str) else ""
        if result == "NG" and not observed.strip():
            err("NG の観測値（observed）が空です")
            continue
        t = _results_table(lines)
        row = None
        if t is not None:
            row = next(((i, c) for i, c in t["rows"] if norm(_cell(t["header"], c, "TC番号") or "") == tc), None)
        if row is None:
            err("TRS の「## 2. テスト結果一覧」にその TC がありません")
            continue
        current = norm(_cell(t["header"], row[1], "結果") or "")
        if current not in (PENDING, NOT_RUN):
            err(f"その行の結果が `{PENDING}`・`{NOT_RUN}` ではありません（今は `{current}`）")
            continue
        carried = e.get("carried_from")
        plan.append((key[0], tc, result, observed, carried if isinstance(carried, str) and carried else None))
    if res["errors"]:
        res["updated"], res["ng_added"] = [], []
        return res, 1

    for path_key, tc, result, observed, carried in plan:
        trs, lines = docs[path_key]
        t = _results_table(lines)
        idx, cells = next((i, c) for i, c in t["rows"] if norm(_cell(t["header"], c, "TC番号") or "") == tc)
        hdr = [norm(c) for c in t["header"]]
        cells = list(cells) + [""] * (len(hdr) - len(cells))
        who = f"{HUMAN}（{carried}回目から引き継ぎ）" if carried else HUMAN
        if "確認者" in hdr:
            cells[hdr.index("確認者")] = who
        cells[hdr.index("結果")] = result
        cells[_obs_index(t["header"])] = _esc(observed)
        lines[idx] = join_row(cells)
        res["updated"].append({"trs_file": str(trs), "tc": tc, "result": result})
        if result == "NG":
            repo = trs.parent.name
            tsp_row = _tsp_row(_tsp_path(cr_path, cr, repo), tc)
            test_item = _cell(t["header"], cells, "テスト項目") or ""
            ng = _append_ng(lines, tc, test_item, observed, tsp_row)
            res["ng_added"].append({"trs_file": str(trs), "tc": tc, "ng": ng})
    for trs, lines in docs.values():
        _recount(lines)
        trs.write_text("\n".join(lines), encoding="utf-8")
    res["ok"] = True
    return res, 0


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def _repo_path(value: str):
    name, sep, path = value.partition("=")
    if not (sep and name and path):
        raise argparse.ArgumentTypeError(f"REPO=PATH の形で指定してください: {value}")
    return name, Path(path)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="TRS の人の確認待ちの一覧と、人の結果の記入",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="終了コード: pending 0=成功 1=TRS が無い・読めない / record 0=成功 1=入力の誤り（何も書かない） / 2=使用法エラー",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pending", help="人の確認待ち（と未実施）の一覧")
    p.add_argument("--cr-path", required=True)
    p.add_argument("--cr", required=True)
    p.add_argument("--include-not-run", action="store_true", help="結果が未実施の行も一覧に入れる")
    p.add_argument("--repo-path", action="append", default=[], type=_repo_path, metavar="REPO=PATH",
                   help="自動テストのコードの置き場所を確かめるリポジトリとそのパス（複数回指定できる）")
    r = sub.add_parser("record", help="人の結果を TRS に書く")
    r.add_argument("--cr-path", required=True)
    r.add_argument("--cr", required=True)
    r.add_argument("--input", required=True, action="append", help="JSON の配列のファイル（複数回指定できる）")
    args = parser.parse_args(argv)
    cr_path = Path(args.cr_path)
    if args.cmd == "pending":
        res, code = pending(cr_path, args.cr, args.include_not_run, dict(args.repo_path))
    else:
        res, code = record(cr_path, args.cr, args.input)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main())
