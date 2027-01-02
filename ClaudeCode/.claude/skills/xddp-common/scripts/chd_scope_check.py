"""
chd_scope_check.py — 変更ファイルを CHD と照らして分ける・人が選んだファイルの変更を取り消す・CHD へ戻すファイルの戻す先を決める・
「要確認」の一覧を報告用の文にする

工程7 の始めのコミット（`07_coding/{repo}/work/base-commit.json`）から今の作業ツリーまでに変わったファイル（未追跡を含む）を、
その repo の CHD の §2・§4 の変更ファイルと照らす。共通プロシージャ「## Check CHD Scope」
（`xddp-common/procedures/check-chd-scope.md`）と、`xddp-07-code` の Step A2 が呼ぶ。assign・mark-synced は `/xddp-feedback code`、
report は `xddp-07-code`・`xddp-08-verify` が最後の報告の直前に呼ぶ。

区分:
  in_design    CHD の §2 か §4 にある（件数だけを書く）
  extra_test   CHD に無く、テストに当たる（is_test_path）
  extra        CHD に無く、テストでもない
  not_changed  CHD にあるのに変わっていない
  名前を変えたファイルは新旧を1組で扱う（どちらかが CHD にあれば in_design。extra_test は両方がテストのときだけ）。
  CHD §3 だけに書かれたファイルは「CHD に無い」とする。

理由と SP は、コーディングメモ（`07_coding/CODING-{CR}-{repo}.md`）の「## 設計書に無い変更」の表
（ファイル・種別・理由・対応する SP・CHD への反映）から添える。「未実施」「取り消し済み」の行は理由に使わない。

Usage:
  python3 chd_scope_check.py check  --cr-path C --cr CR --repo R
  python3 chd_scope_check.py revert --cr-path C --cr CR --repo R --file F [--file F ...]
  python3 chd_scope_check.py assign --cr-path C --cr CR --repo R [--sp F=SP-ID[,SP-ID...] ...]
  python3 chd_scope_check.py mark-synced --cr-path C --cr CR --repo R --file F [--file F ...]
  python3 chd_scope_check.py report --cr-path C --cr CR --repo R [--repo R ...] [--ng]

  check   `08_code-review/SCOPE-{CR}-{repo}.md` を書く。照らせなければ、前の回のファイルを消す。
          前の回の report の一覧のファイルと progress.md の行も、照らせるかどうかに関わらず始めに消す。
  revert  今の内容を `07_coding/{repo}/work/backup/{日時}/` に写してから、工程7 の始めのコミットの内容に戻す
          （そのコミットに無いファイルは消す。インデックスは変えない）。名前を変えたファイルは組の両方を戻す。
          今の照合で extra・extra_test に当たらないファイルが1つでもあれば、何も戻さない。写せなければ戻さない。
          戻したら、コーディングメモの該当する行の種別に「取り消し済み（{日付}）」と足す（「未実施」の行は変えない。
          戻していないファイルも書かれた行は、戻したファイルの行を分ける）。
  assign  CHD へ戻す候補と、戻す先の CHD の内容ファイルを決める。ファイルは何も変えない。
          候補は、check の extra・extra_test と、メモの種別に「設計の誤り」か「設計の不足」を含み「CHD への反映」が空の行
          （「未実施」「取り消し済み」の行と、照らせるときは工程7 の始めから変わっていないファイルを除く）。
          --sp を付けると、候補かどうかに関わらず、そのファイルだけを指定された SP で決める。
          メモに「元 → 新」と書かれた組は、元の名前が作業ツリーに無く、新しい名前があるときだけ、名前の変更とする
          （git が名前の変更と見なさないとき・照らせないときも。同じ元の名前の git の組より優先する）。
  mark-synced  assign がメモから候補にする行のうち、渡されたファイルの「CHD への反映」に日付を書く。ほかのファイルも
          書かれた行は、渡されたファイルの行を分ける（「元 → 新」の組は、どちらの名前を渡されても両方。分けない）。
  report  設計書に無い変更と、検証の報告（`08_code-review/VERIFY-{CR}-{repo}.md`）の「要確認」を集め、決め方の案内と一緒に出す。
          同じ一覧を `08_code-review/CONFIRM-{CR}.md` にも書き（毎回上書き）、stdout の1行目にその場所を出す。
          progress.md の「## 備考・メモ」に、扱いを決めるもの（全文を出すもの）の件数とリンクを1行置く（0件なら消す）。
          出すものが無ければ、前の回のファイルと行を消す。書けないときは ⚠️ を出し、一覧は出す（終了コードは 0）。
          repo に cross を渡すと、検証の報告だけを読む。--ng は NG で止まるときに付ける（案内の1行目が変わる）。
          報告の「要確認」は、⚠️ のある行（表の行と表の外の文。❌ で始まる欄がある行を除く）。
          全文を出すもの: B と、A〜J に無い見出しで ⚠️ の付いたものの下の行（⚠️ の無い行も）。照らせない repo では F も。
          名前だけを出すもの: A・C・D・E・G・H・I。J・総合判定・NG事項一覧・気づきは見ない。
          照らせない・報告が無い・A〜I の見出しを1つも読めない repo は、⚠️ の文で示して続ける（終了コードは 0）。

Output（stdout に JSON 1オブジェクト。report だけは人に見せる Markdown）:
  check:  {"known", "reason", "report", "extra", "extra_test", "not_changed", "pending"}
          known が false のときは reason に理由（CHD も base-commit.json も無い repo は "no_chd"）、report は null。
          extra・extra_test: [{"file", "old", "kind", "reason", "sps"}]（old は元の名前か null。メモに行が無ければ kind・reason・sps は null）
          not_changed: [ファイル]
          pending: [{"file", "kind", "reason", "sps"}]。種別が「未実施」の行。対応する SP がどれも今の CRS に無い行は除く
          （SP の記録が無い行は出す。CRS を読めないときは除かない）。照らせないときも返す
  revert: {"reverted": [ファイル], "backup": 退避先|null, "memo_rows": 印を付けた行の数}
  assign: {"known", "reason", "base", "renames", "items"}
          known が false のときも、メモの行だけで候補を作る。base は工程7 の始めのコミット（照らせなければ null）
          renames: [{"file", "old", "chds"}]。名前を変えた組の全部。候補かどうか、CHD へ反映済みかどうかに関わらず出す。
          chds は、§4 に元の名前があって新しい名前が無い CHD の内容ファイル
          items: [{"file", "old", "change", "test", "kind", "reason", "sps", "targets", "unresolved_sps"}]
          change は added・modified・deleted・renamed・unknown（照らせない・工程7 の始めから変わっていない）
          targets: [{"chd", "sps", "missing_sps"}]。sps はその CHD の §4 にある SP、missing_sps はそのうち、§4 にこのファイル
          （元の名前を含む）の行が無いもの。unresolved_sps はどの CHD の §4 にも無い SP
  mark-synced: {"synced": [ファイル], "skipped": [ファイル], "memo_rows": 日付を書いた行の数}
          メモ・節・該当する行が無いファイルは skipped。表に「CHD への反映」の列が無ければ、何も書かずに終了コード 1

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
import crs_open_items  # noqa: E402
import md_tables as mt  # noqa: E402
import review_context as rc  # noqa: E402
import xddp_config  # noqa: E402
import xddp_progress  # noqa: E402
import xddp_vcs  # noqa: E402
from crs_dropped_refs import InputError, id_re, ids_in, read_crs_ids  # noqa: E402

MEMO_HEADING_RE = re.compile(r"^## 設計書に無い変更\s*$")
MEMO_COLS = ("ファイル", "種別", "理由", "対応する SP", "CHD への反映")
TO_SYNC = ("設計の誤り", "設計の不足")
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
        self.path, self.rows, self.no_sync_col = path, [], False
        self.lines = path.read_text(encoding="utf-8").split("\n") if path.is_file() else []
        rx = id_re(cr)
        for s, e in mt.sections(self.lines, 2):
            t = MEMO_HEADING_RE.match(self.lines[s]) and mt.table_in(self.lines, s, e)
            if not t:
                continue
            cols = [mt.col(t[1], name) for name in MEMO_COLS]
            if cols[3] is None:
                cols[3] = mt.col(t[1], "SP")
            self.no_sync_col |= cols[4] is None
            for r in t[2]:
                cells = mt.split_row(self.lines[r])
                file, kind, reason, sp, synced = (cells[c].strip() if c is not None and c < len(cells) else "" for c in cols)
                if not any((file, kind, reason, sp)) or file == "なし":
                    continue
                units = self._units(file)
                files = [n for u in units for n in u]
                self.rows.append({"line": r, "cells": cells, "cols": cols, "file": file, "files": files,
                                  "kind": kind, "reason": reason, "sps": ids_in(sp, rx),
                                  "units": units, "synced": synced})

    @staticmethod
    def _units(cell: str) -> list:
        """ファイルのセルを、1つのファイル (名前,) と「元 → 新」の組 (元, 新) に分ける。a → b → c は (a, c)。"""
        parts = [rc.paths_in(part) for part in ARROW_RE.split(cell)]
        units = []
        for k, names in enumerate(parts):
            if k and parts[k - 1] and names:
                units[-1] = (units[-1][0], names[0])
                names = names[1:]
            units += [(n,) for n in names]
        return units

    def to_sync_rows(self):
        return [r for r in self.done_rows() if not r["synced"] and any(k in r["kind"] for k in TO_SYNC)]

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
            # 片方だけ戻した組は、1つずつのファイルに分ける
            units = [u for x in r["units"] for u in ([x] if len({f in gone for f in x}) == 1 else [(f,) for f in x])]
            self._mark(r, [u for u in units if u[0] in gone], [u for u in units if u[0] not in gone], 1,
                       "、".join(x for x in (r["kind"], f"{REVERTED}（{today}）") if x))
            n += 1
        self._save(n)
        return n

    def mark_synced(self, marks: list, today: str) -> int:
        """marks（(行, 印を付ける要素, 残す要素) の一覧）の行に日付を書く。要素は units と同じ形。"""
        for r, done, left in sorted(marks, key=lambda m: -m[0]["line"]):   # 行を足すので後ろから
            self._mark(r, done, left, 4, today)
        self._save(len(marks))
        return len(marks)

    def _mark(self, r: dict, done: list, left: list, col: int, text: str) -> None:
        """行の col 番目（MEMO_COLS）の列を text にする。left があれば、left だけの行を前に残して分ける。"""
        def cell(units):
            return "・".join(" → ".join(f"`{f}`" for f in u) for u in units)

        c_file, c = r["cols"][0], r["cols"][col]
        cells = r["cells"] + [""] * (c + 1 - len(r["cells"]))
        new = []
        if left:
            new.append(mt.join_row([cell(left) if k == c_file else x for k, x in enumerate(cells)]))
            cells[c_file] = cell(done)
        cells[c] = text
        self.lines[r["line"]:r["line"] + 1] = [*new, mt.join_row(cells)]

    def _save(self, changed: int) -> None:
        if changed:
            self.path.write_text("\n".join(self.lines), encoding="utf-8")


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
        self.names, self.tree, self.changes, self.designed, self.contents = set(), set(), [], [], []
        self.reason = self._compare()

    def _fix(self, file: str) -> str:
        return rc.without_repo_prefix(os.path.normpath(file).replace(os.sep, "/"), self.repo,
                                      lambda f: f in self.names or f in self.tree)

    def _compare(self):
        """照らせなければ理由、照らせれば None を返す。"""
        _, contents = chd_files.resolve_chd_content_files(self.cr_path / "06_design", self.repo, self.cr)
        self.contents = contents = list(dict.fromkeys(Path(f) for f in contents))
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
        self.changes, self.designed = changes, list(dict.fromkeys(designed))
        self.not_changed = [f for f in self.designed if f not in self.names]
        self.extra, self.extra_test, self.in_design = self._classify(changes)
        return None

    def _classify(self, changes: list) -> tuple:
        """(extra, extra_test, CHD にある変更の件数)"""
        extra, extra_test, in_design = [], [], 0
        for c in changes:
            names = {n for n in (c["file"], c["old"]) if n}
            if names & set(self.designed):
                in_design += 1
                continue
            item = {**c, **self._notes(names, self.memo.done_rows())}
            (extra_test if all(map(is_test_path, names)) else extra).append(item)
        return extra, extra_test, in_design

    def _notes(self, names: set, rows: list) -> dict:
        """rows のうち names のどれかが書かれた行の、種別・理由・SP（無ければ null）。"""
        hit = [r for r in rows if {self._fix(f) for f in r["files"]} & names]
        return {"kind": "／".join(dict.fromkeys(r["kind"] for r in hit if r["kind"])) or None,
                "reason": "／".join(dict.fromkeys(r["reason"] for r in hit if r["reason"])) or None,
                "sps": list(dict.fromkeys(sp for r in hit for sp in r["sps"])) or None}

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

    # --- CHD へ戻す ---------------------------------------------------------
    def assign(self, by_human: list) -> dict:
        """by_human は (ファイル, [SP-ID]) の一覧。空なら候補の全部を決める。"""
        back = SyncBack(self)
        items = {}
        if by_human:
            for raw, sps in by_human:
                file = self._fix(raw)
                key = back.current_name(file) or file
                item = items.setdefault(key, {**self._notes(back.names(key), self.memo.done_rows()), "sps": []})
                item["sps"] += [sp for sp in sps if sp not in item["sps"]]
        else:
            extra, extra_test, _ = self._classify(back.changes)
            items = {x["file"]: {k: x[k] for k in ("kind", "reason", "sps")} for x in extra + extra_test}
            for key in back.memo_keys():
                items.setdefault(key, self._notes(back.names(key), self.memo.to_sync_rows()))
        return {"known": self.reason is None, "reason": self.reason, "base": None if self.reason else self.head,
                "renames": back.renames(), "items": [back.item(f, x) for f, x in sorted(items.items())]}

    def mark_synced(self, files: list) -> dict:
        if self.memo.no_sync_col:
            raise InputError(f"コーディングメモの「設計書に無い変更」の表に「{MEMO_COLS[4]}」の列がありません: {self.memo.path}")
        back = SyncBack(self)
        wanted = {f: self._fix(f) for f in files}
        hit, marks = set(), []
        for r in self.memo.to_sync_rows():
            done, left = [], []
            for unit, key in back.row_units(r):
                found = {f for f, n in wanted.items() if key and n in back.names(key)}
                hit |= found
                (done if found else left).append(unit)
            if done:
                marks.append((r, done, left))
        return {"synced": [f for f in wanted if f in hit], "skipped": [f for f in wanted if f not in hit],
                "memo_rows": self.memo.mark_synced(marks, datetime.now().strftime("%Y-%m-%d"))}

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


class SyncBack:
    """CHD へ戻すときの見方。git の変更に、メモの「元 → 新」の組を合わせる。"""

    def __init__(self, scope: Scope):
        self.s, self.root = scope, self._worktree(scope.cr_path, scope.repo)
        if scope.reason:   # git と照らせないときは、作業ツリーにあるファイルを「ある」とする
            scope.tree = _Existing(self.root)
        self.pairs = []    # 有効なメモの組 (元, 新)
        for r in scope.memo.done_rows():
            for u in r["units"]:
                pair = tuple(map(scope._fix, u))
                if len(pair) == 2 and self._is_rename(*pair) and pair not in self.pairs:
                    self.pairs.append(pair)
        to = dict(self.pairs)
        self.changes = []
        for c in scope.changes:
            file, old = c["file"], c["old"]
            if old in to and to[old] != file:
                old = None                    # メモは別の名前に変えたとしている
            if old is None:
                if file in to and not self._exists(file):
                    continue                  # 新しい名前の側にまとめる
                old = next((o for o, n in self.pairs if n == file), None)
            self.changes.append({"file": file, "old": old})
        self.sec4 = {}                        # CHD の内容ファイル → SP → §4 の変更ファイル
        for f in scope.contents:
            if f.is_file():
                sps = self.sec4.setdefault(str(f), {})
                for row in mt.chd_sec4_rows(f.read_text(encoding="utf-8").split("\n"), id_re(scope.cr)):
                    sps.setdefault(row["sp_id"], set()).update(map(scope._fix, rc.paths_in(row["file"])))

    @staticmethod
    def _worktree(cr_path: Path, repo: str):
        """repo のフォルダ（git でなくてもよい）。分からなければ None。"""
        config = xddp_config.find_config(cr_path)
        if config is None:
            return None
        bundle, _ = xddp_config.build_bundle(xddp_config.parse_raw(config.read_text(encoding="utf-8")), config.parent)
        rel = bundle["REPOS_MAP"].get(repo)
        path = rel and (config.parent / rel).resolve()
        return path if path and path.is_dir() else None

    def _exists(self, file: str) -> bool:
        return self.root is not None and os.path.lexists(self.root / file)

    def _is_rename(self, old: str, new: str) -> bool:
        if old == new or self._exists(old):
            return False
        if self.root is not None and not self._exists(new):
            return False
        return bool(self.s.reason) or new in self.s.names

    def names(self, key: str) -> set:
        """今の名前 key のファイルの、元の名前を含む全部の名前。"""
        return {key, *(c["old"] for c in self.changes if c["file"] == key and c["old"]),
                *(o for o, n in self.pairs if n == key)}

    def current_name(self, file: str):
        """今の名前。工程7 の始めから変わっていなければ None（照らせないときは、渡された名前か組の新しい名前）。"""
        now = [c["file"] for c in self.changes]
        if file in now:
            return file
        hit = [f for f in [*now, *(n for _, n in self.pairs)] if file in self.names(f)]
        return hit[0] if hit else file if self.s.reason else None

    def row_units(self, row: dict) -> list:
        """行の (要素, 今の名前 | None) の一覧。元のファイルが残っている組は、1つずつのファイルに分ける。"""
        out = []
        for u in row["units"]:
            split = len(u) == 2 and self._exists(self.s._fix(u[0]))
            # 新しい名前がもう無い組も、元の名前から今の名前を求める
            out += [(x, self.current_name(self.s._fix(x[0]))) for x in ([(f,) for f in u] if split else [u])]
        return out

    def memo_keys(self) -> list:
        return [key for r in self.s.memo.to_sync_rows() for _, key in self.row_units(r) if key]

    def renames(self) -> list:
        git = [(c["old"], c["file"]) for c in self.changes if c["old"]]
        out = []
        for old, new in dict.fromkeys([*git, *self.pairs]):
            files = {chd: set().union(*sps.values()) for chd, sps in self.sec4.items()}
            out.append({"file": new, "old": old, "chds": [c for c, fs in files.items() if old in fs and new not in fs]})
        return sorted(out, key=lambda x: (x["file"], x["old"]))

    def item(self, file: str, notes: dict) -> dict:
        names = self.names(file)
        old = next((c["old"] for c in self.changes if c["file"] == file), None) \
            or next((o for o, n in self.pairs if n == file), None)
        sps = notes["sps"] or []
        targets = []
        for chd, rows in self.sec4.items():
            here = [sp for sp in sps if sp in rows]
            if here:
                targets.append({"chd": chd, "sps": here, "missing_sps": [sp for sp in here if not rows[sp] & names]})
        return {"file": file, "old": old, "change": self._change(file, old), "test": all(map(is_test_path, names)),
                **notes, "targets": targets,
                "unresolved_sps": [sp for sp in sps if not any(sp in rows for rows in self.sec4.values())]}

    def _change(self, file: str, old) -> str:
        if old:
            return "renamed"
        if self.s.reason or file not in self.s.names:
            return "unknown"
        if file not in self.s.tree:
            return "added"
        return "modified" if self._exists(file) else "deleted"


class _Existing:
    def __init__(self, root):
        self.root = root

    def __contains__(self, file):
        return self.root is not None and os.path.lexists(self.root / file)


# ---------------------------------------------------------------------------
# 最後の報告に出す「要確認」の一覧（report）
# ---------------------------------------------------------------------------

WARN = "⚠"
MISMATCH = "文書の食い違い"
VERIFY_SECTION_RE = re.compile(r"^##\s+([A-I])[.．]")
VERIFY_SKIP_RE = re.compile(r"^##\s+(?:J[.．]|総合判定|NG\s*事項|気づき)")
ONLY_WARN_RE = re.compile(r"[⚠\ufe0f\s*]*(?:要確認)?[\s*]*")
ROW_NO_RE = re.compile(r"\W*[A-Z]{0,2}-?\d+\W*")
LIST_MARK_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")
NAME_MAX = 80
PROGRESS_LINE_PREFIX = "🔎 静的検証の「要確認」"


class VerifyReport:
    """検証の報告の「要確認」。items は [(節 "A"〜"I" か、ほかの見出しなら None, 欄の一覧)]。"""

    def __init__(self, path: Path):
        self.items, self.readable = [], False
        lines = path.read_text(encoding="utf-8").split("\n") if path.is_file() else []
        for s, e in mt.sections(lines, 2):
            if VERIFY_SKIP_RE.match(lines[s]):
                continue
            m = VERIFY_SECTION_RE.match(lines[s])
            self.readable |= bool(m)
            if m or WARN in lines[s]:
                self._read(lines, s + 1, e, m.group(1) if m else None)

    def _read(self, lines: list, start: int, end: int, key) -> None:
        for i in range(start, end):
            line = lines[i]
            if not line.strip() or line.startswith("#") or mt.is_sep_row(line) or (key and WARN not in line):
                continue
            if mt.is_table_line(line):
                if i + 1 < end and mt.is_sep_row(lines[i + 1]):
                    continue
                cells = [c.strip() for c in mt.split_row(line)]
            else:
                cells = [LIST_MARK_RE.sub("", line).strip()]
            if not any(c.startswith("❌") for c in cells):
                self.items.append((key, cells))

    def full(self, with_f: bool) -> tuple:
        """(F の行の文, B とほかの見出しの行の文)。F は with_f のときだけ。"""
        text = [(k, " — ".join(c for c in cells if not ONLY_WARN_RE.fullmatch(c))) for k, cells in self.items]
        return [t for k, t in text if k == "F" and with_f], [t for k, t in text if k in ("B", None)]

    def names(self) -> list:
        out = []
        for k, cells in self.items:
            if k in ("B", "F", None):
                continue
            name = f"#{cells[0]} {cells[1]}" if len(cells) > 1 and ROW_NO_RE.fullmatch(cells[0]) else cells[0]
            out.append(f"{k} {name[:NAME_MAX - 1] + '…' if len(name) > NAME_MAX else name}")
        return out


def _guide(cr_path: Path, cr: str, ng: bool, code: bool, docs: bool) -> list:
    out = [f"それぞれ、どうするかを決めてください（{'NG とは別に、決めてください' if ng else '工程は完了しています'}）。"]
    if code:
        out += ["",
                f"- CHD に戻す: `/xddp-feedback {cr} code` を実行する（CHD に足し、承認の後に CRS・TM へ反映する）",
                "- 取り消す: このチャットでファイル名を伝える（今の内容を退避してから、工程7 を始める前の内容に戻す）。"
                "できるのは、CHD に無いファイルとして照合で出たものだけで、ほかは人が直す。"
                f"戻した後は `/xddp-08-verify {cr}` で確かめる",
                "- そのまま残す: 何もしなくてよい"]
    if docs:
        review = cr_path / "03_change-requirements" / "review" / "03_change-requirements-review.md"
        out += ["",
                f"「{MISMATCH}」は、コードが仕様を満たしているので、コードは直さなくてよいものです。"
                f"文書は `/xddp-09-test {cr}` の前に直すことを勧めます（誤ったほうの文書から、誤ったテストができることがあるため）。",
                "",
                f"- CRS を直す: `{review}` の「2. 指摘事項と対応内容」に、直す内容を `⬜ 未対応` の行で足してから `/xddp-revise {cr} req`",
                f"- CHD を直す: 人が直し、`/xddp-review {cr} design` でレビューする。cross の CHD は、cross の DSN の"
                "「3. インタフェース設計」も同じ内容に直す（工程6 が DSN から作り直すため）"]
    return out


def report_text(cr_path: Path, cr: str, repos: list, ng: bool) -> tuple:
    """(一覧の文。出すものが無ければ空文字列, 扱いを決めるものの件数)"""
    notes, extra, differs, others = [], [], [], []
    for repo in dict.fromkeys(repos):
        known = repo == "cross"
        if not known:
            try:
                scope = Scope(cr_path, cr, repo)
                known, reason = scope.reason is None, scope.reason
            except (InputError, OSError, UnicodeDecodeError) as e:
                reason = str(e)
            if known:
                for x in scope.extra + scope.extra_test:
                    name = f"`{x['old']}` → `{x['file']}`" if x["old"] else f"`{x['file']}`"
                    test = "（テスト）" if x in scope.extra_test else ""
                    extra.append(f"- {repo}: {name}{test} — 理由: {x['reason'] or '理由の記録なし'}、SP: {'、'.join(x['sps'] or []) or '-'}")
            elif reason != "no_chd":
                notes.append(f"⚠️ {repo}: 変更ファイルを設計書と照らせませんでした（{reason}）")
        rel = f"08_code-review/VERIFY-{cr}-{repo}.md"
        try:
            verify = VerifyReport(cr_path / rel)
        except (OSError, UnicodeDecodeError):
            verify = None
        if not verify or not verify.readable:
            notes.append(f"⚠️ {repo}: 検証の報告を読めませんでした。`{cr_path / rel}` を直接見てください")
        if verify:
            in_f, full = verify.full(with_f=not known)
            extra += [f"- {repo}: {t}" for t in in_f]
            differs += [f"- {repo}: {t}" for t in full]
            if verify.names():
                others.append(f"- {repo}（`{rel}`）: {'、'.join(verify.names())}")
    blocks = [[n] for n in notes]
    if extra or differs:
        blocks.append(["## 決めてほしいこと"])
        if extra:
            blocks += [["### 設計書（CHD）に無い変更"], extra]
        if differs:
            blocks += [["### 設計書と違う実装・文書の食い違い"], differs]
        code = bool(extra) or any(MISMATCH not in d for d in differs)
        docs = any(MISMATCH in d for d in extra + differs)
        blocks += [["### 決め方"], _guide(cr_path, cr, ng, code, docs)]
    if others:
        blocks += [["## ほかの「要確認」（決めなくても進めます。内容は各報告を見てください）"], others]
    return "\n\n".join("\n".join(b) for b in blocks), len(extra) + len(differs)


def _confirm_file(cr_path: Path, cr: str) -> Path:
    return cr_path / "08_code-review" / f"CONFIRM-{cr}.md"


def _set_progress_line(cr_path: Path, new) -> None:
    """progress.md の案内の行を new にする（None なら消す）。直せなければ stderr に ⚠️ を出す。"""
    progress = cr_path / "progress.md"
    try:
        text = progress.read_text(encoding="utf-8")
        lines = text.split("\n")
        xddp_progress._remove_note_lines(lines, lambda line: line.startswith(PROGRESS_LINE_PREFIX))
        if new is not None:
            start, at = xddp_progress._ensure_notes_section(lines)
            while at > start and not lines[at - 1].strip():  # 書く・消すを繰り返しても空行を増やさない
                at -= 1
            lines.insert(at, new)
        result = "\n".join(lines)
        if result != text:
            crs_open_items._write_text(progress, result)
    except (OSError, UnicodeDecodeError) as e:
        print(f"⚠️ progress.md の「要確認」の行を直せませんでした: {e}", file=sys.stderr)


def clear_report(cr_path: Path, cr: str) -> None:
    try:
        _confirm_file(cr_path, cr).unlink(missing_ok=True)
    except OSError as e:
        print(f"⚠️ 前の回の「要確認」の一覧を消せませんでした: {e}", file=sys.stderr)
    _set_progress_line(cr_path, None)


def write_list(cr_path: Path, cr: str, repos: list, ng: bool) -> str:
    """一覧をファイルと progress.md に残し、stdout に出す文を返す。"""
    text, count = report_text(cr_path, cr, repos, ng)
    if not text:
        clear_report(cr_path, cr)
        return "「要確認」はありません。"
    out, now, line = _confirm_file(cr_path, cr), datetime.now(), None
    try:
        out.parent.mkdir(parents=True, exist_ok=True)
        crs_open_items._write_text(out, f"# 「要確認」の一覧（{cr}）\n\n> {now:%Y-%m-%d %H:%M} の静的検証の時点の一覧。後から直したものは反映されない。"
                                        f"`/xddp-07-code {cr}` か `/xddp-08-verify {cr}` を実行すると作り直される。\n\n{text}\n")
        head = f"この一覧は、次のファイルでも読めます: {out}"
        if count:
            line = (f"{PROGRESS_LINE_PREFIX}のうち、扱いを決めるもの: {count} 件（[一覧](08_code-review/{out.name})。{now:%Y-%m-%d} の時点）。"
                    f"直した後は `/xddp-08-verify {cr}` で作り直す。そのまま残すなら、何もしなくてよい（この行は残る）")
    except OSError as e:
        head = f"⚠️ 一覧のファイルを書けませんでした（{e}）"
    _set_progress_line(cr_path, line)
    return f"{head}\n\n{text}"


def _sp_arg(raw: str, cr: str) -> tuple:
    file, _, sps = raw.rpartition("=")
    ids = [s.strip() for s in sps.split(",") if s.strip()]
    if not file or not ids or any(ids_in(s, id_re(cr)) != [s] for s in ids):
        raise InputError(f"--sp は {{ファイル}}={{SP-ID}}[,{{SP-ID}}…] の形で、SP-ID は CR 番号の付いた ID で指定してください: {raw}")
    return file, ids


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("check", "revert", "assign", "mark-synced", "report"):
        p = sub.add_parser(name)
        p.add_argument("--cr-path", required=True)
        p.add_argument("--cr", required=True)
        p.add_argument("--repo", required=True, **({"action": "append"} if name == "report" else {}))
        if name == "report":
            p.add_argument("--ng", action="store_true")
        if name in ("revert", "mark-synced"):
            p.add_argument("--file", action="append", required=True)
        if name == "assign":
            p.add_argument("--sp", action="append", default=[], metavar="FILE=SP-ID[,SP-ID...]")
    args = parser.parse_args(argv)
    try:
        cr_path = Path(args.cr_path).resolve()
        if not cr_path.is_dir():
            raise InputError(f"CR フォルダが見つかりません: {args.cr_path}")
        if args.command == "report":
            print(write_list(cr_path, args.cr, args.repo, args.ng))
            return 0
        if args.repo == "cross":
            raise InputError("cross は対象外です（cross の CHD には変更ファイルの一覧が無い）")
        if args.command == "check":
            clear_report(cr_path, args.cr)
        scope = Scope(cr_path, args.cr, args.repo)
        if args.command == "check":
            scope.write_report()
            out = scope.result()
        elif args.command == "assign":
            out = scope.assign([_sp_arg(s, args.cr) for s in args.sp])
        elif args.command == "mark-synced":
            out = scope.mark_synced(args.file)
        else:
            out = scope.revert(args.file)
        print(json.dumps(out, ensure_ascii=False))
    except (InputError, OSError, UnicodeDecodeError) as e:
        print(str(e), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
