"""
review_context.py — AI レビュアーに渡す、人の決定・担当外の SP・変更前のコードの場所

レビュアーが成果物だけからは知りえない事実を、レビューの前に JSON で返す。共通プロシージャ「## Invoke Reviewer」
（`xddp-common/procedures/invoke-reviewer.md`）が DSN・CHD・TSP のときに呼び、`REVIEW_CONTEXT` として渡す。
扱いは `agents/xddp-reviewer.md` の `REVIEW_CONTEXT` に書いてある。

CR フォルダ・CR 番号・repo は対象のパス（`{CR_PATH}/{工程}/{repo}/{ファイル}`）から、repo の場所と VCS_TYPE は、
CR フォルダから上に探した xddp.config.md から求める。`{CHD}.pending`（`/xddp-feedback code`）も読める。

項目:
  human_decisions  cross の DSN・CHD・TSP（cross を含む）。対象と同じ下流の記録（`crs-rewrites/records.json`）に
                   no_change の印があり、sha が今の CRS の本文と同じ SP
  not_in_design    repo の CHD・TSP（cross の TSP を含む）。`crs-additions/not-needed.json` の SP のうち、今の CRS にあるもの
  other_repo_sps   TSP だけ。repo の TSP: その repo の CHD のどこにも ID が無く、別の repo の CHD の §3 か §4 にある SP
                   （その repo の CHD が無ければ空）。cross の TSP: chd:cross の記録に無く、どれかの repo の CHD の §3 か §4 に
                   ある SP（chd:cross の記録が無ければ空）。cross DSN の「### 3.1. SP との対応」で `及ぶと確認できず` の SP は、
                   chd:cross の記録があっても入れる（どれかの repo の CHD の §3 か §4 にあるときだけ）。どの CHD にも無い SP は入れない（本当の漏れとして指摘させる）
  base_source      repo の CHD だけ。CHD の §2・§4 の変更ファイルと、`07_coding/{repo}/work/base-commit.json` の head から
                   今の作業ツリーまでに変わったファイル（未追跡を含む。CHD に無いものも）を、head の内容で
                   `07_coding/{repo}/work/base-src/`（毎回消して作り直す）に書き出した結果。
                   files に無いファイルは変わっていないので、repo_dir（作業ツリー）で読んでも変更前と同じ
                   （名前を変えたファイルの元の名前と、git が無視するファイルは files に出ない）。
                   status は exported・unavailable（記録が無い・git でない・git の失敗。reason に理由）。files の status は
                   `xddp_vcs.py export-files` と同じ exported・new・failed。
                   次のときは null（作業ツリーと比べてよい）: 工程7 が未着手で記録も無い・工程7 の状態を読めず記録も無い・
                   CHD に変更ファイルが無い

Usage:
  python3 review_context.py --target FILE --doc-type {DSN|CHD|TSP}

Output（stdout に JSON 1オブジェクト）:
  {"empty": true} か
  {"empty": false, "human_decisions": [{"sp_id", "date"}], "not_in_design": [{"sp_id", "date"}],
   "other_repo_sps": [{"sp_id", "repos"}], "base_source": null |
   {"status", "dir", "repo_dir", "reason", "files": [{"file", "status"}]}}

Exit codes: 0 = 成功、1 = 入力の誤り（CRS・記録を読めない等）、2 = 使い方の誤り。
ほかのスクリプトが使う関数: changed_files・paths_in・repo_dir・base_commit・without_repo_prefix（`chd_scope_check.py`）。
"""

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import chd_files  # noqa: E402
import crs_added_refs as car  # noqa: E402
import crs_rewritten_refs as crr  # noqa: E402
import md_tables as mt  # noqa: E402
import xddp_config  # noqa: E402
import xddp_progress  # noqa: E402
import xddp_vcs  # noqa: E402
from crs_dropped_refs import InputError, id_re, ids_in  # noqa: E402

PENDING = ".pending"
BASE_COMMIT_FILE = "07_coding/{repo}/work/base-commit.json"
AREAS = {"DSN": "05_architecture", "CHD": "06_design", "TSP": "09_test-spec"}
BACKTICK_RE = re.compile(r"`([^`]+)`")
NOTE_RE = re.compile(r"\s*[（(].*$")
LINE_NO_RE = re.compile(r":\d+(?:-\d+)?$")


class Target:
    def __init__(self, raw: str, doc_type: str):
        self.path = Path(raw).resolve()
        self.doc_type = doc_type
        if not self.path.is_file():
            raise InputError(f"レビュー対象が見つかりません: {raw}")
        self.repo = self.path.parent.name
        self.cr_path = self.path.parent.parent.parent
        self.cr = self.cr_path.name
        self.in_area = self.path.parent.parent.name == AREAS[doc_type]
        self.name = self.path.name.removesuffix(PENDING)
        self.is_cross = self.repo == "cross"
        self.consumer = f"{doc_type.lower()}:{self.repo}"


def _read_lines(p: Path) -> list:
    return p.read_text(encoding="utf-8").split("\n")


# ---------------------------------------------------------------------------
# 人の決定・担当外の SP
# ---------------------------------------------------------------------------

def human_decisions(crs, records: dict, consumer: str) -> list:
    rec = records["consumers"].get(consumer, {})
    return [{"sp_id": sp, "date": rec[sp].get("date")} for sp in crs.sps
            if sp in rec and rec[sp].get("no_change") is True and rec[sp].get("sha") == crs.sha(sp)]


def not_in_design(crs, cr_path: Path) -> list:
    return [{"sp_id": d["id"], "date": d.get("date")} for d in car._load(cr_path, car.NOT_NEEDED_FILE)
            if isinstance(d, dict) and d.get("id") in crs.bodies]


class Chds:
    """repo（cross を除く）ごとの、CHD に出てくる ID の全部と、§3・§4 にある SP。"""

    def __init__(self, cr_path: Path, cr: str):
        rx = id_re(cr)
        design = cr_path / AREAS["CHD"]
        self.mentioned, self.designed = {}, {}
        for d in sorted(design.iterdir()) if design.is_dir() else []:
            if not d.is_dir() or d.name == "cross":
                continue
            index, files = chd_files.resolve_chd_content_files(design, d.name, cr)
            files = [Path(f) for f in files if Path(f).is_file()]
            if not files:
                continue
            seen, designed = set(ids_in(Path(index).read_text(encoding="utf-8"), rx)), set()
            for f in files:
                lines = _read_lines(f)
                seen.update(ids_in("\n".join(lines), rx))
                designed.update(x["sp_id"] for x in mt.chd_sp_sections(lines, rx))
                designed.update(x["sp_id"] for x in mt.chd_sec4_rows(lines, rx))
            self.mentioned[d.name], self.designed[d.name] = seen, designed


def other_repo_sps(crs, records: dict, t: Target) -> list:
    chds = Chds(t.cr_path, t.cr)
    unconfirmed = set()
    if t.is_cross:
        own = records["consumers"].get("chd:cross")
        dsn = t.cr_path / AREAS["DSN"] / "cross" / f"DSN-{t.cr}-cross.md"
        if dsn.is_file():
            unconfirmed = {sp for sp, row in mt.cross_scope(_read_lines(dsn), id_re(t.cr)).items()
                           if row["scope"] == mt.SCOPE_UNCONFIRMED}
    else:
        own = chds.mentioned.get(t.repo)
    if not own:
        return []
    out = []
    for sp in crs.sps:
        repos = [r for r, sps in chds.designed.items() if sp in sps]
        if (sp not in own or sp in unconfirmed) and repos:
            out.append({"sp_id": sp, "repos": repos})
    return out


# ---------------------------------------------------------------------------
# 変更前のコード
# ---------------------------------------------------------------------------

def paths_in(cell: str) -> list:
    """表のセルのファイルのパス。バッククォートがあればその中だけ、無ければ括弧の注記を除いたもの。"""
    raw = BACKTICK_RE.findall(cell) or [NOTE_RE.sub("", cell)]
    out = []
    for s in raw:
        s = LINE_NO_RE.sub("", s.strip()).removeprefix("./")
        if s and s not in ("-", "—", "なし"):
            out.append(s)
    return out


def changed_files(lines: list, repo: str, cr: str) -> list:
    """CHD の §2（リポジトリの列がほかの repo の行を除く）と §4 の変更ファイル。"""
    cells = []
    sec = mt.find_section(lines, mt.H2_NUM_RE, 2, "2")
    t = sec and mt.table_in(lines, *sec)
    if t:
        c_repo, c_file = mt.col(t[1], "リポジトリ"), mt.col(t[1], "ファイルパス")
        for r in t[2]:
            row = mt.split_row(lines[r])
            owner = row[c_repo].strip().strip("`") if c_repo is not None and c_repo < len(row) else ""
            if c_file is not None and c_file < len(row) and owner in ("", "-", repo):
                cells.append(row[c_file])
    cells.extend(r["file"] for r in mt.chd_sec4_rows(lines, id_re(cr)))
    # 「{repo}/src/x」と書かれたものを repo からの相対パスに直すところは _export が行う
    return list(dict.fromkeys(p for c in cells for p in paths_in(c)))


def _coding_started(cr_path: Path):
    """工程7 が始まっているか。progress.md の行を読めなければ None。"""
    try:
        lines = _read_lines(cr_path / "progress.md")
    except (OSError, UnicodeDecodeError):
        return None
    # xddp_progress._find_row は表・行が無いと終了コード 1 で止まるので使わない
    rows = (xddp_progress._split_row(ln) for ln in lines if ln.startswith("|"))
    state = next((r[3] for r in rows if len(r) > 3 and r[0] == "7"), None)
    return None if state is None else not state.startswith("⬜")


def repo_dir(cr_path: Path, repo: str) -> tuple:
    """(repo のフォルダ | None, 変更と数えないフォルダ, 理由 | None)。VCS が git でないときも理由を返す。"""
    config = xddp_config.find_config(cr_path)
    if config is None:
        return None, [], "xddp.config.md が見つからない"
    try:
        bundle, _ = xddp_config.build_bundle(xddp_config.parse_raw(config.read_text(encoding="utf-8")), config.parent)
    except (OSError, UnicodeDecodeError) as e:
        return None, [], f"xddp.config.md を読めない（{e}）"
    if repo not in bundle["REPOS_MAP"]:
        return None, [], f"xddp.config.md の REPOS に {repo} が無い"
    path = (config.parent / bundle["REPOS_MAP"][repo]).resolve()
    vcs = bundle["VCS_TYPE"]
    if vcs == "none" or (vcs == "auto" and not xddp_vcs.git_detect(path)):
        return None, [], "git のリポジトリでない（VCS_TYPE）"
    if not path.is_dir():
        return None, [], f"リポジトリのフォルダが無い: {path}"
    return path, [str(config.parent / bundle["XDDP_DIR"]), bundle["DOCS"]], None


def base_commit(cr_path: Path, repo: str) -> tuple:
    """(工程7 の始めのコミット | None, 理由 | None)。記録のファイル（base-commit.json）があるときに呼ぶ。"""
    record = cr_path / BASE_COMMIT_FILE.format(repo=repo)
    try:
        head = json.loads(record.read_text(encoding="utf-8"))["head"]
    except (OSError, ValueError, KeyError, TypeError) as e:
        return None, f"base-commit.json を読めない（{e!r}）"
    if not isinstance(head, str) or not head:
        return None, "base-commit.json にコミットが無い"
    return head, None


def without_repo_prefix(file: str, repo: str, known) -> str:
    """`{repo}/…` と書かれたパスを repo からの相対パスに直す。known はファイルがあるかを返す関数。"""
    short = file.removeprefix(repo + "/")
    return short if short != file and not known(file) and known(short) else file


def _export(path: Path, rev: str, out: Path, files: list, repo: str) -> tuple:
    """(exit code, 結果, stderr)。変更前に無い `{repo}/…` は、repo 名を除いたパスで確かめ直す。"""
    code, res, err = xddp_vcs.git_export_files(path, rev, out, files)
    prefix = repo + "/"
    again = [r["file"].removeprefix(prefix) for r in res if r["status"] == "new" and r["file"].startswith(prefix)]
    if code or not again:
        return code, res, err
    _, res2, _ = xddp_vcs.git_export_files(path, rev, out, again)
    known = {r["file"]: r for r in res2 if r["status"] == "exported"}
    known.update({r["file"]: r for r in res if r["status"] != "new"})
    merged = {}
    for r in res:
        r = known.get(without_repo_prefix(r["file"], repo, known.__contains__), r)
        merged[r["file"]] = r
    return code, list(merged.values()), err


def base_source(t: Target):
    files = changed_files(_read_lines(t.path), t.repo, t.cr)
    if not files:
        return None

    def unavailable(reason):
        return {"status": "unavailable", "dir": None, "repo_dir": None, "reason": reason, "files": []}

    work = t.cr_path / "07_coding" / t.repo / "work"
    if not (t.cr_path / BASE_COMMIT_FILE.format(repo=t.repo)).exists():
        if not _coding_started(t.cr_path):
            return None
        return unavailable("工程7 の始めのコミットの記録（base-commit.json）が無い")
    head, reason = base_commit(t.cr_path, t.repo)
    if head is None:
        return unavailable(reason)
    path, ignore, reason = repo_dir(t.cr_path, t.repo)
    if path is None:
        return unavailable(reason)
    out = work / "base-src"
    try:
        if out.is_symlink():
            out.unlink()
        elif out.exists():
            shutil.rmtree(out)
        code, changed, err = xddp_vcs.git_changed_files(path, head, ignore)
        if not code:
            code, res, err = _export(path, head, out, files, t.repo)
        if not code:
            listed = {r["file"] for r in res}
            code, more, err = xddp_vcs.git_export_files(path, head, out, [f for f in changed if f not in listed])
    except FileNotFoundError:
        return unavailable(xddp_vcs.GIT_NOT_FOUND_MESSAGE)
    except OSError as e:
        return unavailable(f"base-src を作り直せない（{e}）")
    if code:
        return unavailable(err.strip())
    return {"status": "exported", "dir": str(out), "repo_dir": str(path), "reason": None, "files": res + more}


# ---------------------------------------------------------------------------

def build(t: Target) -> dict:
    empty = {"empty": True}
    if not t.in_area or (t.doc_type == "DSN" and not t.is_cross):
        return empty
    crs = crr.Crs(t.cr_path, t.cr)
    records = crr.load_records(t.cr_path)
    repo_chd = t.doc_type == "CHD" and not t.is_cross
    out = {
        "empty": False,
        "human_decisions": human_decisions(crs, records, t.consumer),
        "not_in_design": not_in_design(crs, t.cr_path) if repo_chd or t.doc_type == "TSP" else [],
        "other_repo_sps": other_repo_sps(crs, records, t) if t.doc_type == "TSP" else [],
        "base_source": base_source(t) if repo_chd else None,
    }
    return out if any(v for k, v in out.items() if k != "empty") else empty


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--target", required=True)
    parser.add_argument("--doc-type", required=True, choices=sorted(AREAS))
    args = parser.parse_args(argv)
    try:
        print(json.dumps(build(Target(args.target, args.doc_type)), ensure_ascii=False))
    except (InputError, OSError, UnicodeDecodeError) as e:
        print(str(e), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
