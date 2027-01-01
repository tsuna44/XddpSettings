"""
xddp_vcs.py — VCS（バージョン管理システム）抽象層 CLI

XDDP 工程7（コーディング）・工程8（静的検証）・工程10（テスト実行）・xddp-close（クローズ）から
呼び出される、ブランチ作成/切替・コミット・巻き戻し・状態確認の決定的処理スクリプト。
VCS 種別ごとの実処理は種別プレフィックス付きの関数群（`git_*`）に分離し、CLI のサブコマンド
処理（`cmd_*`）は `resolve_vcs_type()` が解決した種別文字列を見て対応する関数へ委譲するだけの
薄いディスパッチ層とする。将来 SVN 等の VCS を追加する場合は、新規関数群1組の追加と
`resolve_vcs_type()`／各 `cmd_*` への1 case 追加、および `--vcs-type` の `choices` への追加のみで
対応でき、CLI ディスパッチ層・呼び出し元 SKILL.md の変更は不要（本プランでは Git/None のみ実装）。

repo は `--repo` のフォルダ。git のルートの下のフォルダでもよく、読む・変える・返すのはそのフォルダの下だけ
（ブランチの作成・切替は git リポジトリ全体に効く）。

設計判断の詳細は docs/adr/ADR-0011-vcs-abstraction.md を参照。

Usage:
  python3 xddp_vcs.py detect --repo REPO [--vcs-type {auto,git,none}]
  python3 xddp_vcs.py branch BRANCH --repo REPO [--vcs-type {auto,git,none}]
      --base-ref BASE_REF [--ignore-path PATH ...]
  python3 xddp_vcs.py commit MESSAGE --repo REPO [--vcs-type {auto,git,none}]
  python3 xddp_vcs.py revert --repo REPO [--vcs-type {auto,git,none}] [--untracked] [--keep PATH ...]
  python3 xddp_vcs.py status --repo REPO [--vcs-type {auto,git,none}] [--ignore-path PATH ...]
  python3 xddp_vcs.py changed-files --repo REPO [--vcs-type {auto,git,none}]
      [--since REV] [--ignore-path PATH ...]
  python3 xddp_vcs.py head --repo REPO [--vcs-type {auto,git,none}] [--is-ancestor-of-head REV]
  python3 xddp_vcs.py other-ref-files --repo REPO [--vcs-type {auto,git,none}]
      --since REV [--ignore-path PATH ...]
  python3 xddp_vcs.py merge-base --repo REPO [--vcs-type {auto,git,none}] --base-ref BASE_REF
  python3 xddp_vcs.py export-files --repo REPO [--vcs-type {auto,git,none}]
      --rev REV --out DIR --files-json FILE

Output:
  detect: VCS 種別文字列（`git`/`none`）を stdout に出力。
  status: `clean`/`dirty`/`unknown` のいずれかを stdout に出力。`--ignore-path` は `branch` の dirty 判定と
      同じ除外（repo の中に置いた XDDP の成果物ディレクトリ等）。
  changed-files: JSON `{"known": bool, "files": [...]}`（repo からの相対パス。重複なし・昇順）。
      git は作業ツリーの変更（`status --porcelain --untracked-files=all`。名前の変更は新しい名前）。
      `--since REV` を付けると、REV と今の作業ツリーの差（`diff --name-only REV`。コミット済みと未コミットの
      両方。コミットして後で戻した変更は出ない）と未追跡のファイルを合わせる。`none` は
      `{"known": false, "files": []}`。REV が無いときは終了コード 2 と stderr。
      `/xddp-01-req-assist` の試行の一時的な変更の照合（`xddp_req_assist.py changes`）が使う。
  head: JSON `{"head": コミットID|null, "branch": ブランチ名|null}`（コミットが無ければ head は null、
      detached HEAD なら branch は null。`none` はどちらも null）。`--is-ancestor-of-head REV` を付けると
      `"is_ancestor": bool` を足す（REV が今の HEAD の祖先か。REV が無い・`none` は false）。
  other-ref-files: JSON `{"files": [...]}`。どれかの ref（ローカルのブランチ・リモート追跡ブランチ・タグ・
      `refs/stash`）からたどれ、REV からも今の HEAD からもたどれないコミットで変わったファイル
      （`log --all --diff-merges=first-parent ^REV ^HEAD`。reflog は含まない）。`none` は空。
      REV が無いときは終了コード 2、git が失敗したときは終了コード 1（stderr）。
  merge-base: JSON `{"base": コミットID|null, "is_head": bool}`。`--base-ref` を `resolve_base_ref()` で解いた ref と
      今の HEAD の分岐点（`git merge-base`）。`is_head` は分岐点が今の HEAD と同じか。`none`・解けない・
      コミットが無いときは `{"base": null, "is_head": false}`。CRS から消えた SP のコードの戻し
      （共通プロシージャ Propagate CRS Changes）で、工程7 の始めのコミットの記録が無いときに使う。
  export-files: REV の時点のファイルを DIR に書き出す。FILE は repo からの相対パスの JSON の配列。DIR の下に
      同じ相対パスで置く（DIR は空にしない）。JSON `{"known": true, "files": [{"file", "status"}]}`。status は
      `exported`（書き出した）・`new`（REV に無い）・`failed`（絶対パス・repo の外・フォルダ・シンボリックリンク・
      git か書き込みの失敗）。作業ツリー・インデックスは変えない。`none` は `{"known": false, "files": []}`。
      REV が無いときは終了コード 2、FILE が読めないときは終了コード 1（stderr）。`review_context.py` は関数を import して使う。
  revert: 追跡されているファイルを HEAD に戻し、`git add` しただけのファイルを消す。`--untracked` を付けると、追跡されていないファイルも消す。
      `--keep PATH`（repo からの相対パス。複数回指定できる）は、追跡されていないファイルのうち残すもの。
      追跡されているファイルは `--keep` に書いても戻る。無いパスは無視する。絶対パス・repo の外のパスは、
      何も戻さずに終了コード 2（stderr）。
  branch/commit/revert: 実行内容（監査ログ）を stdout に出力し、exit code で成否を返す
  （0=成功、非0=失敗。標準出力に JSON は出力しない——他の決定的処理スクリプトと異なり、
  呼び出し元 SKILL.md は exit code のみを見て分岐するため）。
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

GIT_NOT_FOUND_MESSAGE = "git コマンドが見つかりません"


def _run_git(args: list, cwd: Path, env=None) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, env=env)


# ---------------------------------------------------------------------------
# git 種別
# ---------------------------------------------------------------------------

def git_detect(repo: Path) -> bool:
    """{repo}/.git の存在確認。"""
    return (repo / ".git").exists()


def _prefix(repo: Path) -> str:
    """git のルートから repo までのパス（末尾は `/`。repo がルートなら空）。取れないときは RuntimeError。"""
    r = _run_git(["rev-parse", "--show-prefix"], repo)
    if r.returncode != 0:
        raise RuntimeError(r.stderr)
    return r.stdout.rstrip("\n")


def resolve_ignore_pathspecs(repo: Path, ignore_paths: list) -> list:
    """`--ignore-path` に渡された各パスのうち、`repo` のワークツリー内にあるものだけを
    リポジトリ相対パスへ正規化し、dirty 判定用の除外パススペック
    （`':(exclude){rel}'` 形式）のリストとして返す。ワークツリー外のパス・存在しない
    パスは黙って除外する。
    """
    pathspecs: list = []
    try:
        repo_resolved = repo.resolve()
    except OSError:
        return pathspecs
    for raw in ignore_paths:
        try:
            resolved = Path(raw).resolve()
        except OSError:
            continue
        if not resolved.exists():
            continue
        try:
            rel = resolved.relative_to(repo_resolved)
        except ValueError:
            continue
        pathspecs.append(f":(exclude){rel.as_posix()}")
    return pathspecs


def _is_dirty(repo: Path, ignore_pathspecs: list) -> bool:
    result = _run_git(["status", "--porcelain", "--", ".", *ignore_pathspecs], repo)
    return bool(result.stdout.strip())


def resolve_base_ref(repo: Path, base_ref: str) -> str:
    """`--base-ref` の値が `auto` の場合のみ実行時に具体的な ref 名へ解決する（`auto` 以外は
    そのまま返す）。解決順序: origin/HEAD → main → master → 現在の HEAD（警告付き）。
    """
    if base_ref != "auto":
        return base_ref

    result = _run_git(["symbolic-ref", "--short", "-q", "refs/remotes/origin/HEAD"], repo)
    if result.returncode == 0 and result.stdout.strip():
        return result.stdout.strip()

    result = _run_git(["rev-parse", "--verify", "-q", "main"], repo)
    if result.returncode == 0:
        return "main"

    result = _run_git(["rev-parse", "--verify", "-q", "master"], repo)
    if result.returncode == 0:
        return "master"

    print("⚠️ base ref を解決できないため現在の HEAD を起点にします", file=sys.stderr)
    return "HEAD"


def git_branch(repo: Path, branch_name: str, base_ref: str, args: argparse.Namespace) -> int:
    """ブランチ作成/切替。新規作成時、コミットが1件以上存在する場合は解決済みの起点 ref
    （`resolve_base_ref()`）から分岐する。コミット0件（unborn HEAD）の場合は起点解決自体を
    行わず、開始点なしでブランチを作成する。新規作成時・別ブランチからの切替時はいずれも、
    作業ツリーが dirty な場合はブランチ作成/切替を行わず非ゼロの exit code を返す。既に対象
    ブランチ上にいる場合の切替（真の冪等ケース）は dirty 状態によらず成功する。
    """
    try:
        ignore_pathspecs = resolve_ignore_pathspecs(repo, getattr(args, "ignore_path", None) or [])

        has_commit = _run_git(["rev-parse", "--verify", "-q", "HEAD"], repo).returncode == 0
        exists = _run_git(
            ["show-ref", "--verify", "--quiet", f"refs/heads/{branch_name}"], repo
        ).returncode == 0

        if not exists:
            if _is_dirty(repo, ignore_pathspecs):
                print(
                    "作業ツリーに未コミットの変更が残っているため新規ブランチを作成できません。"
                    "先にコミットするか `git stash` 等で退避してください"
                    "（XDDP 成果物ディレクトリ配下は判定対象から除外済みです）。",
                    file=sys.stderr,
                )
                return 1
            if has_commit:
                resolved_base_ref = resolve_base_ref(repo, base_ref)
                create_args = ["switch", "-c", branch_name, resolved_base_ref]
                fallback_args = ["checkout", "-b", branch_name, resolved_base_ref]
            else:
                create_args = ["switch", "-c", branch_name]
                fallback_args = ["checkout", "-b", branch_name]
            result = _run_git(create_args, repo)
            if result.returncode != 0:
                result = _run_git(fallback_args, repo)
            if result.returncode != 0:
                print(result.stderr, file=sys.stderr)
                return 1
            return 0

        # `rev-parse --abbrev-ref` はタグと同名のブランチが存在する場合に "heads/{branch}" を
        # 返して曖昧さを解消するため使わない（`show-current` は常にブランチ名のみを返す）。
        current = _run_git(["branch", "--show-current"], repo)
        current_branch = current.stdout.strip() if current.returncode == 0 else None
        if current_branch != branch_name:
            if _is_dirty(repo, ignore_pathspecs):
                print(
                    "作業ツリーに未コミットの変更が残っているため、別ブランチからの切替を"
                    "中止しました。先にコミットするか `git stash` 等で退避してください。",
                    file=sys.stderr,
                )
                return 1
        result = _run_git(["switch", branch_name], repo)
        if result.returncode != 0:
            print(result.stderr, file=sys.stderr)
            return 1
        return 0
    except FileNotFoundError:
        print(GIT_NOT_FOUND_MESSAGE, file=sys.stderr)
        return 1


def git_commit(repo: Path, message: str) -> int:
    try:
        here = ["--", "."] if _prefix(repo) else []
        status = _run_git(["status", "--short", *here], repo)
        print(status.stdout, end="")
        add = _run_git(["add", "-A", *here], repo)
        if add.returncode != 0:
            print(add.stderr, file=sys.stderr)
            return 1
        commit = _run_git(["commit", "-m", message, *here], repo)
        if commit.returncode != 0:
            print(commit.stderr, file=sys.stderr)
            return 1
        return 0
    except RuntimeError as e:
        print(e, file=sys.stderr)
        return 1
    except FileNotFoundError:
        print(GIT_NOT_FOUND_MESSAGE, file=sys.stderr)
        return 1


def keep_patterns(repo: Path, keep: list) -> list:
    """`--keep` のパスを `git clean -e` のパターンにする。絶対パス・repo の外のパスは ValueError。

    `/` で始まるパターンは、実行したフォルダでなく作業ツリーのルートから当たるので、
    `_prefix()`（ルートから repo までのパス）を前に付ける。
    """
    if not keep:
        return []
    root = repo.resolve()
    rels = []
    for raw in keep:
        rel = os.path.normpath(raw) if raw.strip() else "."
        if os.path.isabs(raw) or rel == "." or root not in (root / rel).resolve().parents:
            raise ValueError(f"--keep には、リポジトリの中のファイルを相対パスで指定してください: {raw!r}")
        rels.append(rel.replace(os.sep, "/"))
    prefix = _prefix(repo)
    out = []
    for rel in rels:
        pat = re.sub(r"([\\*?\[\]])", r"\\\1", prefix + rel)
        body = pat.rstrip(" ")
        out.append("/" + body + "\\ " * (len(pat) - len(body)))
    return out


def _reset_folder(repo: Path):
    """git のルートの下のフォルダの repo で、追跡ファイルを HEAD に戻し、`git add` しただけのファイルを消す。

    `reset --hard` は git リポジトリ全体に効くため使わない。`restore --staged --worktree` の1回で済ませないのは、merge の途中で
    HEAD に無いファイルが衝突していると失敗するため。消してから戻すのは、大文字・小文字だけの名前の変更で、戻したファイルを消さないため。
    """
    was = _run_git(["ls-files", "-z", "--", "."], repo)
    tree = _run_git(["ls-tree", "-r", "--name-only", "-z", "HEAD"], repo)
    bad = next((r for r in (was, tree) if r.returncode), None)
    if bad:
        return bad
    head = set(_nul_names(tree.stdout))
    added = set(_nul_names(was.stdout)) - head
    r = _run_git(["reset", "-q", "HEAD", "--", "."], repo) if head or added else was
    if r.returncode:
        return r
    root = repo.resolve()
    for f in added:
        p = root / f
        # 途中がシンボリックリンクに変わっていれば、リンク先のファイルを消さない。サブモジュール（フォルダ）は残す
        if p.parent.resolve() != p.parent or (p.is_dir() and not p.is_symlink()):
            continue
        try:
            p.unlink()
        except (FileNotFoundError, NotADirectoryError):
            pass
    return _run_git(["restore", "--worktree", "--", "."], repo) if head else r


def git_revert(repo: Path, untracked: bool, keep=None) -> int:
    try:
        try:
            sub = _prefix(repo)
            excludes = [a for pat in keep_patterns(repo, keep) for a in ("-e", pat)]
        except ValueError as e:
            print(e, file=sys.stderr)
            return 2
        except RuntimeError as e:
            print(e, file=sys.stderr)
            return 1
        has_commit = _run_git(["rev-parse", "--verify", "-q", "HEAD"], repo).returncode == 0
        if has_commit:
            reset = _reset_folder(repo) if sub else _run_git(["reset", "--hard", "HEAD"], repo)
            if reset.returncode != 0:
                print(reset.stderr, file=sys.stderr)
                return 1
        if untracked:
            dry_run = _run_git(["clean", "-fdn", *excludes], repo)
            print(dry_run.stdout, end="")
            clean = _run_git(["clean", "-fd", *excludes], repo)
            if clean.returncode != 0:
                print(clean.stderr, file=sys.stderr)
                return 1
        return 0
    except FileNotFoundError:
        print(GIT_NOT_FOUND_MESSAGE, file=sys.stderr)
        return 1


def git_status(repo: Path, ignore_paths=None) -> str:
    """'clean' / 'dirty' / 'unknown' のいずれかを返す。ignore_paths は dirty 判定から外すパス。"""
    try:
        spec = resolve_ignore_pathspecs(repo, ignore_paths) if ignore_paths else []
        result = _run_git(["status", "--short", "--", ".", *spec], repo)
    except FileNotFoundError:
        return "unknown"
    if result.returncode != 0:
        return "unknown"
    return "dirty" if result.stdout.strip() else "clean"


def _rev_exists(repo: Path, rev: str) -> bool:
    return _run_git(["rev-parse", "--verify", "-q", f"{rev}^{{commit}}"], repo).returncode == 0


def _nul_names(out: str) -> list:
    return [n.strip("\n") for n in out.split("\0") if n.strip("\n")]


def git_changed_files(repo: Path, since, ignore_paths: list) -> tuple:
    """(exit_code, files, stderr)。"""
    spec = ["--", ".", *resolve_ignore_pathspecs(repo, ignore_paths)]
    if since is None:
        r = _run_git(["status", "--porcelain", "--untracked-files=all", "-z", *spec], repo)
        if r.returncode != 0:
            return 1, [], r.stderr
        prefix = _prefix(repo)   # porcelain のパスは git のルートから数える
        files, entries, i = set(), r.stdout.split("\0"), 0
        while i < len(entries):
            e = entries[i]
            i += 1
            if len(e) < 4:
                continue
            files.add(e[3:].removeprefix(prefix))
            if e[0] in "RC" or e[1] in "RC":
                i += 1  # 次の要素は元の名前
        return 0, sorted(files), ""
    if not _rev_exists(repo, since):
        return 2, [], f"リビジョンが見つかりません: {since}"
    d = _run_git(["diff", "--name-only", "--relative", "-z", since, *spec], repo)
    u = _run_git(["ls-files", "--others", "--exclude-standard", "-z", *spec], repo)
    if d.returncode != 0 or u.returncode != 0:
        return 1, [], d.stderr or u.stderr
    return 0, sorted(set(_nul_names(d.stdout)) | set(_nul_names(u.stdout))), ""


def git_changes_with_renames(repo: Path, since: str, ignore_paths: list) -> tuple:
    """(exit_code, [{"file", "old"}], stderr)。since から今の作業ツリーまでの変更（未追跡を含む）。

    old は名前を変えたファイルの元の名前（それ以外は None）。消したファイルは file に入れる。パスは repo からの相対パス。
    未追跡のファイルも名前の変更の相手に数えるため、インデックスの写しに `add -N` で足して比べる（利用者のインデックスは変えない）。
    """
    if not _rev_exists(repo, since):
        return 2, [], f"リビジョンが見つかりません: {since}"
    spec = ["--", ".", *resolve_ignore_pathspecs(repo, ignore_paths)]
    u = _run_git(["ls-files", "--others", "--exclude-standard", "-z", *spec], repo)
    idx = _run_git(["rev-parse", "--git-path", "index"], repo)
    if u.returncode or idx.returncode:
        return 1, [], u.stderr or idx.stderr
    untracked = _nul_names(u.stdout)
    nested = [f for f in untracked if f.endswith("/")]   # 中にある別の git リポジトリ。add -N できない
    plain = [f for f in untracked if not f.endswith("/")]
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / "index"
        src = repo / idx.stdout.rstrip("\n")
        if src.exists():
            shutil.copyfile(src, copy)
        env = {**os.environ, "GIT_INDEX_FILE": str(copy)}
        for k in range(0, len(plain), 500):
            a = _run_git(["--literal-pathspecs", "add", "-N", "--", *plain[k:k + 500]], repo, env)
            if a.returncode:
                return 1, [], a.stderr
        d = _run_git(["diff", "--name-status", "-M", "--relative", "-z", since, *spec], repo, env)
    if d.returncode:
        return 1, [], d.stderr
    out = [{"file": f, "old": None} for f in nested]
    items = iter(x for x in d.stdout.split("\0") if x)
    for status in items:
        first = next(items)
        if status[0] in "RC":
            out.append({"file": next(items), "old": first if status[0] == "R" else None})
        else:
            out.append({"file": first, "old": None})
    return 0, sorted(out, key=lambda x: x["file"]), ""


def git_tree_files(repo: Path, rev: str) -> tuple:
    """(exit_code, REV にあるファイルの集合〔repo からの相対パス〕, stderr)。"""
    r = _run_git(["ls-tree", "-r", "--name-only", "-z", rev], repo)
    if r.returncode:
        return 1, set(), r.stderr
    return 0, {n for n in r.stdout.split("\0") if n}, ""


def git_restore_worktree(repo: Path, rev: str, file: str) -> tuple:
    """(exit_code, stderr)。作業ツリーの1ファイルを REV の内容に戻す（インデックスは変えない）。"""
    r = _run_git(["--literal-pathspecs", "restore", f"--source={rev}", "--worktree", "--", file], repo)
    return (1, r.stderr) if r.returncode else (0, "")


def git_head(repo: Path, ancestor_rev=None) -> dict:
    r = _run_git(["rev-parse", "--verify", "-q", "HEAD"], repo)
    head = r.stdout.strip() if r.returncode == 0 and r.stdout.strip() else None
    b = _run_git(["branch", "--show-current"], repo)
    branch = b.stdout.strip() if b.returncode == 0 and b.stdout.strip() else None
    out = {"head": head, "branch": branch}
    if ancestor_rev is not None:
        ok = head is not None and _rev_exists(repo, ancestor_rev)
        if ok:
            ok = _run_git(["merge-base", "--is-ancestor", ancestor_rev, "HEAD"], repo).returncode == 0
        out["is_ancestor"] = ok
    return out


def git_merge_base(repo: Path, base_ref: str) -> dict:
    none = {"base": None, "is_head": False}
    r = _run_git(["rev-parse", "--verify", "-q", "HEAD"], repo)
    head = r.stdout.strip() if r.returncode == 0 else ""
    if not head:
        return none
    ref = resolve_base_ref(repo, base_ref)
    if not _rev_exists(repo, ref):
        return none
    m = _run_git(["merge-base", ref, "HEAD"], repo)
    base = m.stdout.strip() if m.returncode == 0 else ""
    if not base:
        return none
    return {"base": base, "is_head": base == head}


def git_other_ref_files(repo: Path, since: str, ignore_paths: list) -> tuple:
    """(exit_code, files, stderr)。"""
    if not _rev_exists(repo, since):
        return 2, [], f"リビジョンが見つかりません: {since}"
    spec = ["--", ".", *resolve_ignore_pathspecs(repo, ignore_paths)]
    r = _run_git(["log", "--all", "--diff-merges=first-parent", "--format=", "--name-only", "--relative", "-z",
                  f"^{since}", "^HEAD", *spec], repo)
    if r.returncode != 0:
        return 1, [], r.stderr
    return 0, sorted(set(_nul_names(r.stdout))), ""


def _export_one(repo: Path, commit: str, out: Path, raw) -> str:
    if not isinstance(raw, str) or not raw.strip() or os.path.isabs(raw):
        return "failed"
    rel = os.path.normpath(raw).replace(os.sep, "/")
    if rel in (".", "..") or rel.startswith("../"):
        return "failed"
    # `--literal-pathspecs`: 名前の中の記号をパターンとして読ませない。ls-tree のパスは cwd（repo）からの相対
    tree = _run_git(["--literal-pathspecs", "ls-tree", "-z", commit, "--", rel], repo)
    if tree.returncode != 0:
        return "failed"
    entry = tree.stdout.split("\0")[0]
    if not entry:
        return "new"
    mode, kind, sha = entry.split("\t", 1)[0].split()
    if kind != "blob" or mode == "120000":
        return "failed"
    blob = subprocess.run(["git", "cat-file", "blob", sha], cwd=repo, capture_output=True)
    if blob.returncode != 0:
        return "failed"
    try:
        dest = out / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(blob.stdout)
    except OSError:
        return "failed"
    return "exported"


def git_export_files(repo: Path, rev: str, out: Path, files: list) -> tuple:
    """(exit_code, [{"file", "status"}], stderr)。"""
    r = _run_git(["rev-parse", "--verify", "-q", f"{rev}^{{commit}}"], repo)
    if r.returncode != 0:
        return 2, [], f"リビジョンが見つかりません: {rev}"
    commit = r.stdout.strip()
    return 0, [{"file": f, "status": _export_one(repo, commit, out, f)} for f in files], ""


# ---------------------------------------------------------------------------
# ディスパッチ
# ---------------------------------------------------------------------------

def resolve_vcs_type(args: argparse.Namespace) -> str:
    """--vcs-type の値から実際に使う VCS 種別文字列（'git'/'none'）を決定する。"""
    if args.vcs_type != "auto":
        return args.vcs_type
    return "git" if git_detect(Path(args.repo)) else "none"


def cmd_detect(args: argparse.Namespace) -> None:
    print(resolve_vcs_type(args))


def cmd_branch(args: argparse.Namespace) -> None:
    vcs_type = resolve_vcs_type(args)
    if vcs_type == "git":
        code = git_branch(Path(args.repo), args.branch, args.base_ref, args)
    else:
        code = 0
    sys.exit(code)


def cmd_commit(args: argparse.Namespace) -> None:
    vcs_type = resolve_vcs_type(args)
    if vcs_type == "git":
        code = git_commit(Path(args.repo), args.message)
    else:
        code = 0
    sys.exit(code)


def cmd_revert(args: argparse.Namespace) -> None:
    vcs_type = resolve_vcs_type(args)
    if vcs_type == "git":
        code = git_revert(Path(args.repo), args.untracked, args.keep)
    else:
        code = 0
    sys.exit(code)


def cmd_status(args: argparse.Namespace) -> None:
    vcs_type = resolve_vcs_type(args)
    status = git_status(Path(args.repo), args.ignore_path) if vcs_type == "git" else "clean"
    print(status)


def _print_json(obj) -> None:
    print(json.dumps(obj, ensure_ascii=False))


def cmd_changed_files(args: argparse.Namespace) -> None:
    if resolve_vcs_type(args) != "git":
        _print_json({"known": False, "files": []})
        return
    try:
        code, files, err = git_changed_files(Path(args.repo), args.since, args.ignore_path)
    except FileNotFoundError:
        code, files, err = 1, [], GIT_NOT_FOUND_MESSAGE
    if code:
        print(err, file=sys.stderr)
        sys.exit(code)
    _print_json({"known": True, "files": files})


def cmd_head(args: argparse.Namespace) -> None:
    if resolve_vcs_type(args) != "git":
        out = {"head": None, "branch": None}
        if args.is_ancestor_of_head is not None:
            out["is_ancestor"] = False
        _print_json(out)
        return
    try:
        _print_json(git_head(Path(args.repo), args.is_ancestor_of_head))
    except FileNotFoundError:
        print(GIT_NOT_FOUND_MESSAGE, file=sys.stderr)
        sys.exit(1)


def cmd_merge_base(args: argparse.Namespace) -> None:
    if resolve_vcs_type(args) != "git":
        _print_json({"base": None, "is_head": False})
        return
    try:
        _print_json(git_merge_base(Path(args.repo), args.base_ref))
    except FileNotFoundError:
        print(GIT_NOT_FOUND_MESSAGE, file=sys.stderr)
        sys.exit(1)


def cmd_other_ref_files(args: argparse.Namespace) -> None:
    if resolve_vcs_type(args) != "git":
        _print_json({"files": []})
        return
    try:
        code, files, err = git_other_ref_files(Path(args.repo), args.since, args.ignore_path)
    except FileNotFoundError:
        code, files, err = 1, [], GIT_NOT_FOUND_MESSAGE
    if code:
        print(err, file=sys.stderr)
        sys.exit(code)
    _print_json({"files": files})


def cmd_export_files(args: argparse.Namespace) -> None:
    if resolve_vcs_type(args) != "git":
        _print_json({"known": False, "files": []})
        return
    try:
        wanted = json.loads(Path(args.files_json).read_text(encoding="utf-8"))
        if not isinstance(wanted, list):
            raise ValueError("JSON の配列ではありません")
    except (OSError, ValueError) as e:
        print(f"--files-json を読めません: {args.files_json}: {e}", file=sys.stderr)
        sys.exit(1)
    try:
        code, files, err = git_export_files(Path(args.repo), args.rev, Path(args.out), wanted)
    except FileNotFoundError:
        code, files, err = 1, [], GIT_NOT_FOUND_MESSAGE
    if code:
        print(err, file=sys.stderr)
        sys.exit(code)
    _print_json({"known": True, "files": files})


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--repo", required=True)
    common.add_argument("--vcs-type", choices=["auto", "git", "none"], default="auto")

    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_detect = sub.add_parser("detect", parents=[common])
    p_detect.set_defaults(func=cmd_detect)

    p_branch = sub.add_parser("branch", parents=[common])
    p_branch.add_argument("branch")
    p_branch.add_argument("--base-ref", required=True)
    p_branch.add_argument("--ignore-path", action="append", default=[])
    p_branch.set_defaults(func=cmd_branch)

    p_commit = sub.add_parser("commit", parents=[common])
    p_commit.add_argument("message")
    p_commit.set_defaults(func=cmd_commit)

    p_revert = sub.add_parser("revert", parents=[common])
    p_revert.add_argument("--untracked", action="store_true")
    p_revert.add_argument("--keep", action="append", default=[], metavar="PATH")
    p_revert.set_defaults(func=cmd_revert)

    p_status = sub.add_parser("status", parents=[common])
    p_status.add_argument("--ignore-path", action="append", default=[])
    p_status.set_defaults(func=cmd_status)

    p_changed = sub.add_parser("changed-files", parents=[common])
    p_changed.add_argument("--since", default=None)
    p_changed.add_argument("--ignore-path", action="append", default=[])
    p_changed.set_defaults(func=cmd_changed_files)

    p_head = sub.add_parser("head", parents=[common])
    p_head.add_argument("--is-ancestor-of-head", default=None)
    p_head.set_defaults(func=cmd_head)

    p_other = sub.add_parser("other-ref-files", parents=[common])
    p_other.add_argument("--since", required=True)
    p_other.add_argument("--ignore-path", action="append", default=[])
    p_other.set_defaults(func=cmd_other_ref_files)

    p_merge_base = sub.add_parser("merge-base", parents=[common])
    p_merge_base.add_argument("--base-ref", required=True)
    p_merge_base.set_defaults(func=cmd_merge_base)

    p_export = sub.add_parser("export-files", parents=[common])
    p_export.add_argument("--rev", required=True)
    p_export.add_argument("--out", required=True)
    p_export.add_argument("--files-json", required=True)
    p_export.set_defaults(func=cmd_export_files)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    try:
        args.func(args)
    except SystemExit:
        raise
    except Exception as e:  # noqa: BLE001 — CLI境界でのエラーはstderrへ集約する
        print(f"予期しないエラーが発生しました: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
