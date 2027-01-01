"""
chd_scope_check.py — 変更ファイルを CHD と照らして分ける・人が選んだファイルの変更を取り消す

工程7 の始めのコミット（`07_coding/{repo}/work/base-commit.json`）から今の作業ツリーまでに変わったファイル（未追跡を含む）を、
その repo の CHD の §2・§4 の変更ファイルと照らす。共通プロシージャ「## Check CHD Scope」
（`xddp-common/procedures/check-chd-scope.md`）と、`xddp-07-code` の Step A2 が呼ぶ。

区分:
  in_design    CHD の §2 か §4 にある（件数だけを書く）
  extra_test   CHD に無く、テストに当たる（is_test_path）
  extra        CHD に無く、テストでもない
  not_changed  CHD にあるのに変わっていない
  名前を変えたファイルは新旧を1組で扱う（どちらかが CHD にあれば in_design。extra_test は両方がテストのときだけ）。
  CHD §3 だけに書かれたファイルは「CHD に無い」とする。

理由と SP は、コーディングメモ（`07_coding/CODING-{CR}-{repo}.md`）の「## 設計書に無い変更」の表
（ファイル・種別・理由・対応する SP）から添える。「未実施」「取り消し済み」の行は理由に使わない。

Usage:
  python3 chd_scope_check.py check  --cr-path C --cr CR --repo R
  python3 chd_scope_check.py revert --cr-path C --cr CR --repo R --file F [--file F ...]

  check   `08_code-review/SCOPE-{CR}-{repo}.md` を書く。照らせなければ、前の回のファイルを消す。
  revert  今の内容を `07_coding/{repo}/work/backup/{日時}/` に写してから、工程7 の始めのコミットの内容に戻す
          （そのコミットに無いファイルは消す。インデックスは変えない）。名前を変えたファイルは組の両方を戻す。
          今の照合で extra・extra_test に当たらないファイルが1つでもあれば、何も戻さない。写せなければ戻さない。
          戻したら、コーディングメモの該当する行の種別に「取り消し済み（{日付}）」と足す（「未実施」の行は変えない。
          戻していないファイルも書かれた行は、戻したファイルの行を分ける）。

Output（stdout に JSON 1オブジェクト）:
  check:  {"known", "reason", "report", "extra", "extra_test", "not_changed", "pending"}
          known が false のときは reason に理由（CHD も base-commit.json も無い repo は "no_chd"）、report は null。
          extra・extra_test: [{"file", "old", "kind", "reason", "sps"}]（old は元の名前か null。メモに行が無ければ kind・reason・sps は null）
          not_changed: [ファイル]
          pending: [{"file", "kind", "reason", "sps"}]。種別が「未実施」の行。対応する SP がどれも今の CRS に無い行は除く
          （SP の記録が無い行は出す。CRS を読めないときは除かない）。照らせないときも返す
  revert: {"reverted": [ファイル], "backup": 退避先|null, "memo_rows": 印を付けた行の数}

Exit codes: 0 = 成功（extra があっても 0）、1 = 入力の誤り・処理の失敗、2 = 使い方の誤り。
"""

import argparse
import json
import os
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import chd_files  # noqa: E402
import md_tables as mt  # noqa: E402
import review_context as rc  # noqa: E402
import xddp_vcs  # noqa: E402
from crs_dropped_refs import InputError, id_re, ids_in, read_crs_ids  # noqa: E402

MEMO_HEADING_RE = re.compile(r"^## 設計書に無い変更\s*$")
MEMO_COLS = ("ファイル", "種別", "理由", "対応する SP")
NOT_DONE = "未実施"
REVERTED = "取り消し済み"
ARROW_RE = re.compile(r"\s*(?:→|->)\s*")

# テストの見分け方。フォルダ名は大文字と小文字を区別せず、ファイル名は区別する
NOT_TEST_DIRS = {"vendor", "node_modules"}
TEST_DIRS = {"tests", "test", "__tests__", "spec", "specs", "__mocks__", "fixtures", "testdata"}
TEST_DIR_SUFFIXES = (".test", ".tests")
TEST_FILE_SUFFIXES = ("_test", "_tests", "_spec", ".test", ".spec", "Test", "Tests")


def is_test_path(path: str) -> bool:
    *dirs, name = path.split("/")
    dirs = [d.lower() for d in dirs]
    if NOT_TEST_DIRS & set(dirs):
        return False
    if any(d in TEST_DIRS or d.endswith(TEST_DIR_SUFFIXES) for d in dirs):
        return True
    return name == "conftest.py" or name.startswith("test_") or os.path.splitext(name)[0].endswith(TEST_FILE_SUFFIXES)


# ---------------------------------------------------------------------------
# コーディングメモの「## 設計書に無い変更」
# ---------------------------------------------------------------------------

class Memo:
    """表の行の一覧。rows の files は書かれたまま（`{repo}/…` を直していない）。"""

    def __init__(self, path: Path, cr: str):
        self.path, self.rows = path, []
        self.lines = path.read_text(encoding="utf-8").split("\n") if path.is_file() else []
        rx = id_re(cr)
        for s, e in mt.sections(self.lines, 2):
            t = MEMO_HEADING_RE.match(self.lines[s]) and mt.table_in(self.lines, s, e)
            if not t:
                continue
            cols = [mt.col(t[1], name) for name in MEMO_COLS]
            if cols[3] is None:
                cols[3] = mt.col(t[1], "SP")
            for r in t[2]:
                cells = mt.split_row(self.lines[r])
                file, kind, reason, sp = (cells[c].strip() if c is not None and c < len(cells) else "" for c in cols)
                if not any((file, kind, reason, sp)) or file == "なし":
                    continue
                files = [p for part in ARROW_RE.split(file) for p in rc.paths_in(part)]
                self.rows.append({"line": r, "cells": cells, "cols": cols, "file": file, "files": files,
                                  "kind": kind, "reason": reason, "sps": ids_in(sp, rx)})

    def done_rows(self):
        return [r for r in self.rows if NOT_DONE not in r["kind"] and REVERTED not in r["kind"]]

    def pending(self, cr_path: Path, cr: str) -> list:
        rows = [r for r in self.rows if NOT_DONE in r["kind"] and REVERTED not in r["kind"]]
        if not rows:
            return []
        try:
            current = read_crs_ids(cr_path, cr)
        except (InputError, OSError, UnicodeDecodeError):
            current = None
        return [{k: r[k] for k in ("file", "kind", "reason", "sps")} for r in rows
                if current is None or not r["sps"] or any(sp in current for sp in r["sps"])]

    def mark_reverted(self, reverted: set, fix, today: str) -> int:
        """reverted のファイルの行に印を付ける。fix はパスの `{repo}/…` を直す関数。"""
        n = 0
        for r in reversed(self.done_rows()):   # 行を足すので後ろから
            gone = [f for f in r["files"] if fix(f) in reverted]
            if not gone or None in r["cols"][:2]:
                continue
            c_file, c_kind = r["cols"][:2]
            cells = list(r["cells"])
            left = [f for f in r["files"] if f not in gone]
            cells[c_kind] = "、".join(x for x in (r["kind"], f"{REVERTED}（{today}）") if x)
            new = []
            if left:
                keep = list(r["cells"])
                keep[c_file] = "・".join(f"`{f}`" for f in left)
                cells[c_file] = "・".join(f"`{f}`" for f in gone)
                new.append(mt.join_row(keep))
            self.lines[r["line"]:r["line"] + 1] = [*new, mt.join_row(cells)]
            n += 1
        if n:
            self.path.write_text("\n".join(self.lines), encoding="utf-8")
        return n


# ---------------------------------------------------------------------------
# 照合
# ---------------------------------------------------------------------------

class Scope:
    def __init__(self, cr_path: Path, cr: str, repo: str):
        self.cr_path, self.cr, self.repo = cr_path, cr, repo
        self.memo = Memo(cr_path / "07_coding" / f"CODING-{cr}-{repo}.md", cr)
        self.report = cr_path / "08_code-review" / f"SCOPE-{cr}-{repo}.md"
        self.extra, self.extra_test, self.not_changed, self.in_design = [], [], [], 0
        self.path = self.head = None
        self.reason = self._compare()

    def _fix(self, file: str) -> str:
        return rc.without_repo_prefix(os.path.normpath(file).replace(os.sep, "/"), self.repo,
                                      lambda f: f in self.names or f in self.tree)

    def _compare(self):
        """照らせなければ理由、照らせれば None を返す。"""
        _, contents = chd_files.resolve_chd_content_files(self.cr_path / "06_design", self.repo, self.cr)
        contents = list(dict.fromkeys(Path(f) for f in contents))
        if not (self.cr_path / rc.BASE_COMMIT_FILE.format(repo=self.repo)).exists():
            return "工程7 の始めのコミットの記録（base-commit.json）が無い" if contents else "no_chd"
        missing = [f.name for f in contents if not f.is_file()]
        if missing:
            return f"CHD の内容ファイルが無い: {', '.join(missing)}"
        self.head, reason = rc.base_commit(self.cr_path, self.repo)
        if reason:
            return reason
        self.path, ignore, reason = rc.repo_dir(self.cr_path, self.repo)
        if reason:
            return reason
        try:
            code, changes, err = xddp_vcs.git_changes_with_renames(self.path, self.head, ignore)
            if not code:
                code, self.tree, err = xddp_vcs.git_tree_files(self.path, self.head)
        except FileNotFoundError:
            return xddp_vcs.GIT_NOT_FOUND_MESSAGE
        if code:
            return err.strip() or "git が失敗した"
        self.names = {n for c in changes for n in (c["file"], c["old"]) if n}
        designed = []
        for f in contents:
            lines = f.read_text(encoding="utf-8").split("\n")
            designed.extend(self._fix(p) for p in rc.changed_files(lines, self.repo, self.cr))
        designed = list(dict.fromkeys(designed))
        self.not_changed = [f for f in designed if f not in self.names]
        rows = [({self._fix(f) for f in r["files"]}, r) for r in self.memo.done_rows()]
        for c in changes:
            names = {n for n in (c["file"], c["old"]) if n}
            if names & set(designed):
                self.in_design += 1
                continue
            hit = [r for files, r in rows if files & names]
            item = {**c, "kind": None, "reason": None, "sps": None}
            if hit:
                item["kind"] = "／".join(dict.fromkeys(r["kind"] for r in hit if r["kind"])) or None
                item["reason"] = "／".join(dict.fromkeys(r["reason"] for r in hit if r["reason"])) or None
                item["sps"] = list(dict.fromkeys(sp for r in hit for sp in r["sps"])) or None
            (self.extra_test if all(map(is_test_path, names)) else self.extra).append(item)
        return None

    def result(self) -> dict:
        return {"known": self.reason is None, "reason": self.reason,
                "report": None if self.reason else str(self.report),
                "extra": self.extra, "extra_test": self.extra_test, "not_changed": self.not_changed,
                "pending": self.memo.pending(self.cr_path, self.cr)}

    def write_report(self) -> None:
        if self.reason:
            self.report.unlink(missing_ok=True)
            return
        out = [f"# 変更ファイルと設計書の照合（{self.repo}）", "",
               f"> `chd_scope_check.py` が、工程7 の始めのコミット（`{self.head}`）から変わったファイルを CHD の §2・§4 と照らした結果。",
               "", f"- 設計書にある変更ファイル: {self.in_design} 件", "", "## 設計書に無い変更", ""]
        rows = [(x, label) for items, label in ((self.extra, "テスト以外"), (self.extra_test, "テスト")) for x in items]
        if rows:
            out += ["| ファイル | 区分 | 判定 | 理由 | 対応する SP |", "|---|---|---|---|---|"]
            for x, label in rows:
                name = f"`{x['old']}` → `{x['file']}`" if x["old"] else f"`{x['file']}`"
                out.append(mt.join_row([name, label, "⚠️ 要確認", x["reason"] or "理由の記録なし",
                                        "、".join(x["sps"] or []) or "-"]))
        else:
            out.append("なし")
        out += ["", "## 設計書にあるのに変わっていないファイル", ""]
        if self.not_changed:
            out += ["> ⚠️ 漏れかどうかは B・C で判定する。", "", *(f"- `{f}`" for f in self.not_changed)]
        else:
            out.append("なし")
        self.report.parent.mkdir(parents=True, exist_ok=True)
        self.report.write_text("\n".join(out) + "\n", encoding="utf-8")

    # --- 取り消し -----------------------------------------------------------
    def revert(self, files: list) -> dict:
        if self.reason:
            raise InputError(f"変更ファイルを設計書と照らせないので取り消せません: {self.reason}")
        groups = {n: x for x in self.extra + self.extra_test for n in (x["file"], x["old"]) if n}
        wanted = [os.path.normpath(f).replace(os.sep, "/") for f in files]
        bad = [f for f in wanted if f not in groups or (self.path / f).is_dir()]
        if bad:
            raise InputError("設計書に無い変更として出たファイルではないので取り消せません: " + ", ".join(bad))
        names = list(dict.fromkeys(n for f in wanted for n in (groups[f]["old"], groups[f]["file"]) if n))
        backup = self._backup(names)
        done = []
        try:
            for n in names:
                if n in self.tree:
                    code, err = xddp_vcs.git_restore_worktree(self.path, self.head, n)
                    if code:
                        raise InputError(err.strip())
                else:
                    (self.path / n).unlink(missing_ok=True)
                done.append(n)
        except (InputError, OSError) as e:
            raise InputError(f"取り消しの途中で失敗しました: {e}\n戻したファイル: {', '.join(done) or 'なし'}\n"
                             f"取り消す前の内容の退避: {backup or 'なし'}")
        rows = self.memo.mark_reverted(set(done), self._fix, datetime.now().strftime("%Y-%m-%d"))
        return {"reverted": done, "backup": backup, "memo_rows": rows}

    def _backup(self, names: list):
        existing = [n for n in names if os.path.lexists(self.path / n)]
        if not existing:
            return None
        root = self.cr_path / "07_coding" / self.repo / "work" / "backup"
        stamp, k = datetime.now().strftime("%Y%m%d-%H%M%S"), 1
        root.mkdir(parents=True, exist_ok=True)
        while True:
            dest = root / (stamp if k == 1 else f"{stamp}-{k}")
            try:
                dest.mkdir()
                break
            except FileExistsError:
                k += 1
        for n in existing:
            (dest / n).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(self.path / n, dest / n, follow_symlinks=False)
        return str(dest)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("check", "revert"):
        p = sub.add_parser(name)
        p.add_argument("--cr-path", required=True)
        p.add_argument("--cr", required=True)
        p.add_argument("--repo", required=True)
        if name == "revert":
            p.add_argument("--file", action="append", required=True)
    args = parser.parse_args(argv)
    try:
        cr_path = Path(args.cr_path).resolve()
        if not cr_path.is_dir():
            raise InputError(f"CR フォルダが見つかりません: {args.cr_path}")
        if args.repo == "cross":
            raise InputError("cross は対象外です（cross の CHD には変更ファイルの一覧が無い）")
        scope = Scope(cr_path, args.cr, args.repo)
        if args.command == "check":
            scope.write_report()
            out = scope.result()
        else:
            out = scope.revert(args.file)
        print(json.dumps(out, ensure_ascii=False))
    except (InputError, OSError, UnicodeDecodeError) as e:
        print(str(e), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
