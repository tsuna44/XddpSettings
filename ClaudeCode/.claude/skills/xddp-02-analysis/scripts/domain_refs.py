"""
domain_refs.py — xddp-02-analysis Step 0 の決定的処理（既存知識の参照先解決）

`{DOCS}` と latest-specs を直接列挙して、工程2 の参照先（DOMAIN_REF_PATHS）を決める。
AI_INDEX.md は読まない。意味判定（変更要求書からのキーワード抽出と、仕様の名前の選択）は呼び出し元（LLM）が行い、
その結果を --keywords-file（1行1キーワード）・--names-file（1行1件）として本スクリプトへ渡す。

- 名前が決まったら、`{DOCS}` 側のファイルがあればそれ、無ければ latest-specs 側のファイルを渡す
  （latest-specs から1件でも入れば DOMAIN_REF_MODE は degraded）。
- ユースケース・モジュール・cross のインタフェースは `{DOCS}` と latest-specs のディレクトリ名の和集合から
  キーワードで選び、--names-file の名前（`list` の出力のとおりの綴り。完全一致だけ）を足す。共有の知見（`_structures/`・`_constants/`）は直下の `*.md` をすべて渡す。

- 参照先に入らなかった名前は stats.unselected に、人に示す文は unselected_note に出す（無ければ空文字列）。
  どれにも一致しない --names-file の名前は stats.unknown_names に出す。

Usage:
  python3 domain_refs.py list --workspace-root PATH --xddp-dir REL --docs PATH \
      --affected-repos csv [--is-multi]
      選べる仕様の名前の一覧を出す: {"ok", "usecases": [{"name", "purpose"}], "modules": {repo: [name]},
      "interfaces": [{"name", "provider", "affected_repos"}]}（interfaces は --is-multi のときだけ中身が入る）
  python3 domain_refs.py resolve --workspace-root PATH --xddp-dir REL --docs PATH \
      --affected-repos csv [--is-multi] --keywords-file PATH [--names-file PATH] --out OUT_JSON

Output: 成功時は stdout に JSON 1オブジェクト（{"ok": true, ...}）。
        失敗時は exit code 非0 + stderr にメッセージ。
"""

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "xddp-common" / "scripts"))
import docs_layout as layout  # noqa: E402
from knowledge_place import GENERAL_PLACE, ROOT_PLACE, applicable_places, list_places  # noqa: E402

DELIMITER_RE = re.compile(r"[-_\s]")
EXTENSION_RE = re.compile(r"\.[A-Za-z0-9]+$")

# キーワードに当たらず {DOCS} 側に1つも無いときに、latest-specs から更新日時の新しい順に読む件数
FALLBACK_TOP_N = 3

# unselected_note に名前を並べる上限。超えたら種類ごとの件数だけを出す
NOTE_MAX_NAMES = 20

# 工程2 で集める共有の知見のディレクトリ（種別名は docs_layout.SHARED_KNOWLEDGE_DIRS）
COLLECTED_SHARED_DIRS = ("_structures", "_constants")


def _err(msg: str) -> None:
    print(msg, file=sys.stderr)
    sys.exit(1)


def normalize_token(s: str) -> str:
    """手順3-2 の照合正規化規則: 区切り文字（- _ 空白）と拡張子を除去し小文字化する。"""
    s = EXTENSION_RE.sub("", s.strip())
    s = DELIMITER_RE.sub("", s)
    return s.lower()


def resolve_matches(candidates: list[str], keywords: list[str]) -> list[str]:
    """候補名リストをキーワード集合と照合する（完全一致優先・0件時のみ部分一致フォールバック）。

    完全一致には文字数制限を適用しない。部分一致は双方の正規化後文字列が3文字以上の場合のみ。
    """
    kw_norms = [normalize_token(k) for k in keywords if k.strip()]
    if not kw_norms:
        return []
    exact = [c for c in candidates if normalize_token(c) in kw_norms]
    if exact:
        return exact
    partial = []
    for c in candidates:
        cn = normalize_token(c)
        if len(cn) < 3:
            continue
        for kn in kw_norms:
            if len(kn) < 3:
                continue
            if cn in kn or kn in cn:
                partial.append(c)
                break
    return partial


def text_contains_keyword(text: str, keywords: list[str]) -> bool:
    """自由文（目的列等）にキーワードのいずれかが正規化後に部分文字列として含まれるか。"""
    tn = normalize_token(text)
    if not tn:
        return False
    for k in keywords:
        kn = normalize_token(k)
        if kn and kn in tn:
            return True
    return False


def read_list_file(path: Path, option: str) -> list[str]:
    """1行1件のファイルを読む。前後の空白と空行は除く。"""
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as e:
        _err(f"{option} の読み込みに失敗しました: {path} ({e})")
    return [l.strip() for l in lines if l.strip()]


# ---------------------------------------------------------------------------
# 収集結果の格納
# ---------------------------------------------------------------------------

class Collector:
    def __init__(self):
        self._seen: set[str] = set()
        self.items: list[tuple[str, str]] = []  # (abs_path, type)
        self.excluded_by_delimiter = 0

    def add(self, path: Path, type_: str) -> None:
        abs_path = str(path.resolve())
        if "|" in abs_path or ";" in abs_path or "|" in type_ or ";" in type_:
            self.excluded_by_delimiter += 1
            return
        key = f"{abs_path}\x00{type_}"
        if key in self._seen:
            return
        self._seen.add(key)
        self.items.append((abs_path, type_))


def select_constraint_places(places: list[str], keywords: list[str],
                             matched_modules: list[str]) -> list[str]:
    """制約の置き場所のうち工程2 の参照先にするものを返す（code-knowledge の直接列挙から）。

    1. `_general`・`_root`（キーワードによらない）
    2. 置き場所の最後の要素にキーワードが resolve_matches で当たるものと、その祖先の置き場所
    3. 最新仕様のモジュール名（matched_modules）と一致する置き場所
    """
    place_set = set(places)
    selected = {p for p in places if p in (GENERAL_PLACE, ROOT_PLACE)}
    normal = [p for p in places if p not in (GENERAL_PLACE, ROOT_PLACE)]
    last_elems = sorted({p.split("/")[-1] for p in normal})
    matched_last = set(resolve_matches(last_elems, keywords))
    for p in normal:
        if p.split("/")[-1] in matched_last:
            # p 自身と祖先（p の下のファイルに当てはまる置き場所のうち _general・_root 以外）
            for anc in applicable_places(p + "/_"):
                if anc in place_set and anc not in (GENERAL_PLACE, ROOT_PLACE):
                    selected.add(anc)
    selected |= place_set & set(matched_modules)
    return sorted(selected)


def top_n_recent(paths: list[Path], n: int) -> list[Path]:
    existing = [p for p in paths if p.is_file()]
    existing.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return existing[:n]


# ---------------------------------------------------------------------------
# メイン解決ロジック
# ---------------------------------------------------------------------------

class _Names:
    """`{DOCS}` と latest-specs のディレクトリ名の和集合と、名前ごとのファイル（{DOCS} 優先）。"""

    def __init__(self, docs_root: Path, latest_root: Path, filename: str, names_fn=layout.subdir_names):
        self.docs_names = [n for n in names_fn(docs_root)]
        self.files: dict[str, tuple[Path, bool]] = {}
        for n in sorted(set(self.docs_names) | set(names_fn(latest_root))):
            d = docs_root / n / filename
            l_ = latest_root / n / filename
            if d.is_file():
                self.files[n] = (d, False)
            elif l_.is_file():
                self.files[n] = (l_, True)

    @property
    def names(self) -> list[str]:
        return sorted(self.files)


def _usecase_names(docs: Path, latest_specs: Path) -> _Names:
    return _Names(layout.docs_usecases_dir(docs), layout.latest_usecases_dir(latest_specs), layout.USECASE_FILE)


def _module_names(docs: Path, latest_specs: Path, repos: list[str]) -> dict[str, _Names]:
    return {
        repo: _Names(layout.docs_specs_root(docs, repo), layout.latest_specs_root(latest_specs, repo),
                     layout.MODULE_SPEC_FILE, layout.module_names)
        for repo in repos
    }


def _interface_names(docs: Path, latest_specs: Path) -> _Names:
    return _Names(layout.docs_interfaces_dir(docs), layout.latest_interfaces_dir(latest_specs),
                  layout.INTERFACE_SPEC_FILE)


def _frontmatter(path: Path) -> dict:
    try:
        return layout.parse_frontmatter(path.read_text(encoding="utf-8"))
    except OSError:
        return {}


def _related_values(path: Path) -> list[str]:
    return layout.usecase_related_modules(_frontmatter(path))


def _purpose(path: Path) -> str:
    try:
        return layout.usecase_purpose(path.read_text(encoding="utf-8"))
    except OSError:
        return ""


def list_candidates(workspace_root: Path, xddp_dir: str, docs: Path,
                    affected_repos: list[str], is_multi: bool) -> dict:
    """選べる仕様の名前の一覧。名前の集め方は resolve と同じ。"""
    latest_specs = workspace_root / xddp_dir / "latest-specs"
    usecases = _usecase_names(docs, latest_specs)
    interfaces = []
    if is_multi:
        found = _interface_names(docs, latest_specs)
        for name in found.names:
            fm = _frontmatter(found.files[name][0])
            repos = fm.get("affected-repos") or []
            interfaces.append({"name": name, "provider": fm.get("provider") or "",
                               "affected_repos": repos if isinstance(repos, list) else [repos]})
    return {
        "ok": True,
        "usecases": [{"name": n, "purpose": _purpose(usecases.files[n][0])} for n in usecases.names],
        "modules": {repo: names.names for repo, names in _module_names(docs, latest_specs, affected_repos).items()},
        "interfaces": interfaces,
    }


def unselected_note(unselected: dict, unknown: list[str], has_spec: bool) -> str:
    """参照しなかった仕様の名前を人に示す文。示すものが無ければ空文字列。"""
    groups = [("ユースケース", unselected["usecases"])]
    groups += [(f"モジュール（{repo}）", names) for repo, names in unselected["modules"].items()]
    groups.append(("インタフェース", unselected["interfaces"]))
    groups = [(label, names) for label, names in groups if names]
    lines = []
    if groups:
        if sum(len(names) for _, names in groups) > NOTE_MAX_NAMES:
            body = (" ／".join(f"{label}: {len(names)} 件" for label, names in groups)
                    + "（一覧は `.step0-domain-refs.json` の `stats.unselected`）")
        else:
            body = " ／".join(f"{label}: {'、'.join(names)}" for label, names in groups)
        lines += [
            f"{'ℹ️' if has_spec else '⚠️'} 変更要求書との関係を確認できず、参照しなかった既存の仕様があります: {body}",
            "関係するものがあれば、その名前を変更要求書に書き、`/xddp-02-analysis` を再実行して「作り直す」を選ぶと参照します"
            "（確認が必要な点への回答と、人の修正は引き継がれません）。",
        ]
    if unknown:
        lines.append(f"⚠️ 選んだ名前のうち、仕様の一覧に無いもの: {'、'.join(unknown)}")
    return "\n".join(lines)


def resolve(workspace_root: Path, xddp_dir: str, docs: Path,
            affected_repos: list[str], is_multi: bool,
            keywords: list[str], selected_names: list[str] = ()) -> dict:
    col = Collector()
    stats = {
        "docs_sourced": 0,
        "latest_specs_sourced": 0,
        "excluded_by_delimiter": 0,
        "fallback_applied": [],
        "unresolved_related_modules": [],
        "unknown_names": [],
        "unselected": {"usecases": [], "modules": {}, "interfaces": []},
    }
    selected = set(selected_names)
    latest_specs = workspace_root / xddp_dir / "latest-specs"
    areas = list(affected_repos) + ([layout.CROSS_AREA] if is_multi else [])

    def add_docs(path: Path, type_: str) -> None:
        if path.is_file():
            col.add(path, type_)
            stats["docs_sourced"] += 1

    def add_entry(entry: tuple[Path, bool], type_: str) -> None:
        path, from_latest = entry
        col.add(path, type_)
        stats["latest_specs_sourced" if from_latest else "docs_sourced"] += 1

    # --- ユースケース ---
    usecases = _usecase_names(docs, latest_specs)
    by_name = set(resolve_matches(usecases.names, keywords))
    by_purpose = {n for n in usecases.names
                  if text_contains_keyword(_purpose(usecases.files[n][0]), keywords)}
    matched_usecases = sorted(by_name | by_purpose | (selected & set(usecases.names)))
    if matched_usecases:
        uc_entries = [usecases.files[n] for n in matched_usecases]
    elif not usecases.docs_names:
        latest_uc = [p for p, from_latest in usecases.files.values() if from_latest]
        uc_entries = [(p, True) for p in top_n_recent(latest_uc, FALLBACK_TOP_N)]
        if uc_entries:
            stats["fallback_applied"].append("b")
    else:
        uc_entries = []

    # --- モジュールの仕様（キーワード・選ばれた名前・当たったユースケースの関連モジュール） ---
    modules = _module_names(docs, latest_specs, affected_repos)
    matched_modules: dict[str, set[str]] = {
        repo: set(resolve_matches(modules[repo].names, keywords)) | (selected & set(modules[repo].names))
        for repo in affected_repos
    }
    for uc in matched_usecases:
        for value in _related_values(usecases.files[uc][0]):
            found = False
            for repo in affected_repos:
                for name in modules[repo].names:
                    if normalize_token(name) == normalize_token(value):
                        matched_modules[repo].add(name)
                        found = True
            if not found:
                stats["unresolved_related_modules"].append(
                    {"repos": list(affected_repos), "usecase": uc, "value": value})

    for entry in uc_entries:
        add_entry(entry, "ユースケース")
    for repo in affected_repos:
        names = sorted(matched_modules[repo])
        if names:
            for name in names:
                add_entry(modules[repo].files[name], "仕様")
        elif not modules[repo].docs_names:
            latest_mod = [p for p, from_latest in modules[repo].files.values() if from_latest]
            picked = top_n_recent(latest_mod, FALLBACK_TOP_N)
            if picked:
                stats["fallback_applied"].append(f"a:{repo}")
            for p in picked:
                add_entry((p, True), "仕様")

    # --- cross のインタフェース仕様 ---
    interfaces = _interface_names(docs, latest_specs) if is_multi else None
    if interfaces:
        for name in sorted(set(resolve_matches(interfaces.names, keywords)) | (selected & set(interfaces.names))):
            add_entry(interfaces.files[name], "仕様")

    # --- 共有の知見（_structures・_constants の直下の *.md をファイル単位で） ---
    for area in areas:
        ck = layout.code_knowledge_dir(docs, area)
        for dirname in COLLECTED_SHARED_DIRS:
            d = ck / dirname
            if not d.is_dir():
                continue
            for f in sorted(d.glob("*.md")):
                add_docs(f, layout.SHARED_KNOWLEDGE_DIRS[dirname])

    # --- 知見ログ ---
    for area in areas:
        add_docs(docs / area / "knowledge" / "lessons-learned.md", "知見")

    # --- 制約: code-knowledge の直接列挙 ---
    for repo in affected_repos:
        know = layout.code_knowledge_dir(docs, repo)
        for place in select_constraint_places(list_places(know), keywords,
                                              sorted(matched_modules[repo])):
            add_docs(know / place / layout.CONSTRAINTS_FILE, "制約")

    # --- 用語集 ---
    add_docs(docs / "glossary.md", "用語")
    for area in areas:
        add_docs(docs / area / "knowledge" / "glossary.md", "用語")

    stats["excluded_by_delimiter"] = col.excluded_by_delimiter

    # --- 参照先に入らなかった名前 ---
    used = {p for p, _ in col.items}

    def left_out(names: _Names) -> list[str]:
        return [n for n in names.names if str(names.files[n][0].resolve()) not in used]

    stats["unselected"] = {
        "usecases": left_out(usecases),
        "modules": {repo: left_out(modules[repo]) for repo in affected_repos},
        "interfaces": left_out(interfaces) if interfaces else [],
    }
    known = set(usecases.names).union(*(m.names for m in modules.values()), interfaces.names if interfaces else ())
    stats["unknown_names"] = sorted(selected - known)

    # --- DOMAIN_REF_PATHS / DOMAIN_REF_MODE ---
    domain_ref_paths = " ; ".join(f"{p} | {t}" for p, t in col.items)
    if not col.items:
        domain_ref_mode = "none"
    elif stats["latest_specs_sourced"] > 0:
        domain_ref_mode = "degraded"
    else:
        domain_ref_mode = "normal"

    return {
        "ok": True,
        "domain_ref_paths": domain_ref_paths,
        "domain_ref_mode": domain_ref_mode,
        "unselected_note": unselected_note(stats["unselected"], stats["unknown_names"],
                                           any(type_ in ("仕様", "ユースケース") for _, type_ in col.items)),
        "stats": stats,
    }


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _place_args(args) -> dict:
    workspace_root = Path(args.workspace_root)
    if not workspace_root.is_dir():
        _err(f"workspace-root ディレクトリが見つかりません: {workspace_root}")
    return {
        "workspace_root": workspace_root,
        "xddp_dir": args.xddp_dir,
        "docs": Path(args.docs),
        "affected_repos": [r.strip() for r in args.affected_repos.split(",") if r.strip()],
        "is_multi": args.is_multi,
    }


def cmd_list(args) -> None:
    print(json.dumps(list_candidates(**_place_args(args)), ensure_ascii=False))


def cmd_resolve(args) -> None:
    places = _place_args(args)
    keywords = read_list_file(Path(args.keywords_file), "keywords-file")
    names = read_list_file(Path(args.names_file), "names-file") if args.names_file else []
    result = resolve(**places, keywords=keywords, selected_names=names)

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(json.dumps(result, ensure_ascii=False))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="xddp-02-analysis Step 0 決定的処理")
    sub = parser.add_subparsers(dest="command", required=True)

    places = argparse.ArgumentParser(add_help=False)
    places.add_argument("--workspace-root", required=True)
    places.add_argument("--xddp-dir", required=True)
    places.add_argument("--docs", required=True)
    places.add_argument("--affected-repos", required=True, help="カンマ区切りのリポジトリ名一覧")
    places.add_argument("--is-multi", action="store_true")

    p_list = sub.add_parser("list", parents=[places], help="選べる仕様の名前の一覧を出す")
    p_list.set_defaults(func=cmd_list)

    p_resolve = sub.add_parser("resolve", parents=[places], help="既存知識の参照先を解決する")
    p_resolve.add_argument("--keywords-file", required=True)
    p_resolve.add_argument("--names-file", help="キーワードで当たったものに足す仕様の名前（1行1件。list の綴りのとおり）")
    p_resolve.add_argument("--out", required=True)
    p_resolve.set_defaults(func=cmd_resolve)
    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    args.func(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
