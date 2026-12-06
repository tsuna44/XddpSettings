"""
xddp_profile.py — CR プロファイルの定義の解決・検査・CR への写し

CR プロファイル（工程の軽さの組み合わせ）を定義ファイル（JSON）から読み、スキルが工程ごとに使う
設定値を返す。標準ライブラリのみに依存する。

定義の置き場所:
  組み込み: ~/.claude/skills/xddp-common/profiles/{name}.json（full・quick）
  独自:     {WORKSPACE_ROOT}/xddp-profiles/{name}.json（`base` で他の定義を引き継げる）
  CR の写し: {CR_PATH}/profile.json（`snapshot` が書く。`base` を展開済み）

Usage:
  python3 xddp_profile.py step      --workspace-root W --cr-path C --step {2|3|4a|5|6a|9}
  python3 xddp_profile.py name      --workspace-root W --cr-path C
  python3 xddp_profile.py validate  --workspace-root W [--name N]
  python3 xddp_profile.py snapshot  --workspace-root W --cr-path C --name N [--dry-run]
  python3 xddp_profile.py describe  --workspace-root W --name N [--compare M]
  python3 xddp_profile.py fit-check --workspace-root W --cr-path C --seed-direct-files X
  python3 xddp_profile.py list      --workspace-root W

サブコマンド:
  step      CR の定義を解決し、工程 STEP の設定値だけを JSON で出す（キーは変数名そのもの。
            空の値は ""）。PROFILE_WARNINGS に誤りの理由（無ければ空の配列）。CRS_NEXT_DOC に使う
            開発モードは CR の値（xddp_config.py の resolve_dev_mode。cr-mode と同じ解決）。
  name      CR の定義名を {"CR_PROFILE", "PROFILE_WARNINGS"} で出す。
  validate  定義を検査し {"ok", "profiles": [{"name","source","errors","warnings"}]} を出す。
            --name を省くと組み込み・独自のすべてを検査する。
  snapshot  検査を通った定義を `base` を展開して {C}/profile.json に書き、書く前の写しと比べた結果
            {"ok","name","old_name","same","changes","warnings","written"} を出す。写しが無いときは
            same を常に false にし、old_name・changes は progress.md の名前で解決した定義と比べる。
            --dry-run は書かずに比べた結果だけを出す。
  describe  定義の要約（--compare で2つの違い）を人向けの文で出す。
  fit-check 工程4の終わりの規模の判定。{"CR_PROFILE","triggered","when","threshold","suggest",
            "defer_step5","changes","PROFILE_WARNINGS"} を出す。
  list      使える定義の名前と説明を {"profiles": [{"name","source","description"}]} で出す。

CR の定義の解決（step・name・fit-check）: {C}/profile.json があればそれを使う。無ければ progress.md の
`**CRプロファイル：**` の名前（無ければ xddp.config.md の CR_PROFILE、それも無ければ full）の定義を
独自→組み込みの順に探す。写し・定義に誤りがある・定義が見つからない場合は組み込みの full を使い、
理由を PROFILE_WARNINGS に入れる（終了コードは 0）。

終了コード: 0=成功（step・name・fit-check は定義に誤りがあっても 0）/
            1=validate・snapshot・describe で定義に誤りがある / 2=使用法エラー（argparse 既定）。
"""

import argparse
import json
import re
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from xddp_config import CONFIG_FILENAME, parse_raw, resolve_dev_mode  # noqa: E402

BUILTIN_DIR = SCRIPT_DIR.parent / "profiles"
CUSTOM_DIRNAME = "xddp-profiles"
SNAPSHOT_FILENAME = "profile.json"
BUILTIN_NAMES = ("full", "quick")
NAME_RE = re.compile(r"^[a-z0-9-]+$")
MAX_BASE_DEPTH = 5
CR_PROFILE_PREFIX = "**CRプロファイル：**"
STEPS = ("2", "3", "4a", "5", "6a", "9")

BOOL = "bool"
POS_INT_OR_NULL = "pos_int_or_null"

# 定義の steps で選べるキー: 工程 -> キー -> (値の種類, 既定値)
STEP_KEYS = {
    "2": {"merge_crs": (BOOL, False), "review_rounds": (POS_INT_OR_NULL, None)},
    "4a": {
        "spo_detail": (("full", "brief"), "full"),
        "review_rounds": (POS_INT_OR_NULL, None),
        "light_review": (BOOL, False),
    },
    "5": {"run": (("run", "cross-only"), "run")},
    "6a": {
        "light_doc": (BOOL, False),
        "review_rounds": (POS_INT_OR_NULL, None),
        "light_review": (BOOL, False),
        "regression_max_distance": (POS_INT_OR_NULL, None),
    },
    "9": {"light_review": (BOOL, False)},
}

DEFAULT_FIT_CHECK = {"when": "under", "seed_direct_files": 5, "suggest": "quick"}
FIT_CHECK_KEYS = ("when", "seed_direct_files", "suggest")

LABELS = {
    ("2", "merge_crs"): "工程2で ANA と CRS をまとめて作り、工程3を飛ばす",
    ("2", "review_rounds"): "工程2でまとめて作る CRS の AI レビューのラウンド数",
    ("4a", "spo_detail"): "工程4a の SPO の記載量",
    ("4a", "review_rounds"): "工程4a の SPO の AI レビューのラウンド数",
    ("4a", "light_review"): "工程4a の SPO のレビューの合格基準を網羅性だけにする",
    ("5", "run"): "工程5の実装方式検討",
    ("6a", "light_doc"): "工程6a で単一の設計案にし、確認項目を絞る",
    ("6a", "review_rounds"): "工程6a の CHD の AI レビューのラウンド数",
    ("6a", "light_review"): "工程6a の CHD のレビューの合格基準を網羅性だけにする",
    ("6a", "regression_max_distance"): "工程6a の回帰の候補の距離の上限",
    ("9", "light_review"): "工程9 の TSP のレビューの合格基準を網羅性だけにする",
}


# ---------------------------------------------------------------------------
# 値の書式（人向け）
# ---------------------------------------------------------------------------

def _fmt_value(step: str, key: str, value) -> str:
    if isinstance(value, bool):
        return "する" if value else "しない"
    if value is None:
        return "限らない" if key == "regression_max_distance" else "設定どおり"
    if key == "spo_detail":
        return {"full": "full（すべて記載）", "brief": "brief（代表例だけ）"}.get(value, str(value))
    if key == "run":
        return {
            "run": "repo ごとに方式比較を行う",
            "cross-only": "repo ごとの方式比較を飛ばす（cross DSN だけ作る）",
        }.get(value, str(value))
    return str(value)


def _fmt_fit_check(fc) -> str:
    if fc is None:
        return "判定しない"
    cond = "を超えたら" if fc.get("when") == "over" else "以下なら"
    return f"シードの直接参照ファイル数が {fc.get('seed_direct_files')} {cond} {fc.get('suggest')} を勧める"


# ---------------------------------------------------------------------------
# ワークスペース
# ---------------------------------------------------------------------------

class Workspace:
    def __init__(self, root: str):
        self.root = Path(root)
        cfg = self.root / CONFIG_FILENAME
        try:
            self.raw = parse_raw(cfg.read_text(encoding="utf-8")) if cfg.exists() else {}
        except OSError:
            self.raw = {}

    def config_value(self, key: str, default: str) -> str:
        val = self.raw.get(key)
        if not isinstance(val, str) or val.strip() == "":
            return default
        return val.strip()

    @property
    def custom_dir(self) -> Path:
        return self.root / CUSTOM_DIRNAME

    def find(self, name: str, builtin_only: bool = False):
        """(path, source) を返す。見つからなければ (None, None)。独自→組み込みの順。"""
        if not builtin_only:
            p = self.custom_dir / f"{name}.json"
            if p.is_file():
                return p, "custom"
        p = BUILTIN_DIR / f"{name}.json"
        if p.is_file():
            return p, "builtin"
        return None, None

    def custom_files(self):
        if not self.custom_dir.is_dir():
            return []
        return sorted(p for p in self.custom_dir.iterdir() if p.is_file() and p.suffix == ".json")


# ---------------------------------------------------------------------------
# 形の検査
# ---------------------------------------------------------------------------

def _check_value(kind, value) -> bool:
    if kind == BOOL:
        return isinstance(value, bool)
    if kind == POS_INT_OR_NULL:
        return value is None or (isinstance(value, int) and not isinstance(value, bool) and value >= 1)
    return value in kind


def _kind_text(kind) -> str:
    if kind == BOOL:
        return "true/false"
    if kind == POS_INT_OR_NULL:
        return "1以上の整数または null"
    return "/".join(kind)


def _check_steps(steps, where: str) -> list:
    errors = []
    if not isinstance(steps, dict):
        return [f"{where}steps はオブジェクトにしてください"]
    for step, body in steps.items():
        if step not in STEP_KEYS:
            errors.append(f"{where}steps に工程 `{step}` は書けません（書ける工程: {', '.join(STEP_KEYS)}）")
            continue
        if not isinstance(body, dict):
            errors.append(f"{where}steps.{step} はオブジェクトにしてください")
            continue
        for key, value in body.items():
            spec = STEP_KEYS[step].get(key)
            if spec is None:
                errors.append(
                    f"{where}steps.{step} にキー `{key}` は書けません"
                    f"（書けるキー: {', '.join(STEP_KEYS[step])}）"
                )
                continue
            if not _check_value(spec[0], value):
                errors.append(
                    f"{where}steps.{step}.{key} の値 {json.dumps(value, ensure_ascii=False)} は誤りです"
                    f"（{_kind_text(spec[0])}）"
                )
    return errors


def _check_fit_check(fc, where: str, snapshot: bool) -> list:
    if fc is None:
        return []
    if not isinstance(fc, dict):
        return [f"{where}fit_check はオブジェクトまたは null にしてください"]
    errors = []
    allowed = FIT_CHECK_KEYS + (("suggest_profile",) if snapshot else ())
    for key in fc:
        if key not in allowed:
            errors.append(f"{where}fit_check にキー `{key}` は書けません（書けるキー: {', '.join(allowed)}）")
    for key in FIT_CHECK_KEYS:
        if key not in fc:
            errors.append(f"{where}fit_check に `{key}` がありません")
    if "when" in fc and fc["when"] not in ("over", "under"):
        errors.append(f"{where}fit_check.when は over/under にしてください")
    if "seed_direct_files" in fc:
        v = fc["seed_direct_files"]
        if not (isinstance(v, int) and not isinstance(v, bool) and v >= 0):
            errors.append(f"{where}fit_check.seed_direct_files は0以上の整数にしてください")
    if "suggest" in fc and not (isinstance(fc["suggest"], str) and NAME_RE.match(fc["suggest"])):
        errors.append(f"{where}fit_check.suggest は定義名（小文字・数字・ハイフン）にしてください")
    return errors


def _check_top(d, where: str, snapshot: bool) -> list:
    if not isinstance(d, dict):
        return [f"{where}定義は JSON のオブジェクトにしてください"]
    errors = []
    allowed = ("name", "description", "steps", "fit_check") + (() if snapshot else ("base",))
    for key in d:
        if key not in allowed:
            errors.append(f"{where}キー `{key}` は書けません（書けるキー: {', '.join(allowed)}）")
    name = d.get("name")
    if not (isinstance(name, str) and NAME_RE.match(name)):
        errors.append(f"{where}name は小文字・数字・ハイフンだけの文字列にしてください")
    if "description" in d and not isinstance(d["description"], str):
        errors.append(f"{where}description は文字列にしてください")
    if "base" in d and not (isinstance(d["base"], str) and NAME_RE.match(d["base"])):
        errors.append(f"{where}base は定義名（小文字・数字・ハイフン）にしてください")
    if "steps" in d:
        errors += _check_steps(d["steps"], where)
    if "fit_check" in d:
        errors += _check_fit_check(d["fit_check"], where, snapshot)
    return errors


# ---------------------------------------------------------------------------
# 展開・正規化
# ---------------------------------------------------------------------------

def normalize_steps(steps) -> dict:
    out = {}
    for step, keys in STEP_KEYS.items():
        body = (steps or {}).get(step) or {}
        out[step] = {key: body.get(key, default) for key, (_, default) in keys.items()}
    return out


def _merge_steps(base_steps: dict, own_steps: dict) -> dict:
    out = {s: dict(b) for s, b in base_steps.items()}
    for step, body in own_steps.items():
        out.setdefault(step, {}).update(body)
    return {s: b for s, b in out.items() if b}


def _load_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8")), None
    except (OSError, ValueError) as e:
        return None, f"{path} を JSON として読めません: {e}"


def expand(ws: Workspace, name: str, builtin_only: bool = False, _chain=()):
    """`base` を展開した定義 {name, description, steps, fit_check} と errors を返す。"""
    where = f"定義 {name}: "
    if not NAME_RE.match(name or ""):
        return None, [f"定義名 `{name}` は小文字・数字・ハイフンだけにしてください"]
    path, source = ws.find(name, builtin_only=builtin_only)
    if path is None:
        return None, [f"定義 {name} が見つかりません（{ws.custom_dir}/ にも組み込みにもありません）"]
    d, err = _load_json(path)
    if err:
        return None, [err]
    errors = _check_top(d, where, snapshot=False)
    if errors:
        return None, errors
    if d["name"] != name:
        errors.append(f"{where}ファイル名と name（{d['name']}）が一致しません")
    if source == "custom" and name in BUILTIN_NAMES:
        errors.append(f"{where}独自の定義は組み込みの名前（{'・'.join(BUILTIN_NAMES)}）を名乗れません")
    if errors:
        return None, errors

    chain = _chain + (name,)
    if "base" in d:
        base = d["base"]
        if base in chain:
            return None, [f"{where}base が循環しています（{' → '.join(chain + (base,))}）"]
        if len(chain) > MAX_BASE_DEPTH:
            return None, [f"{where}base は {MAX_BASE_DEPTH} 段までです（{' → '.join(chain + (base,))}）"]
        parent, perr = expand(ws, base, builtin_only=builtin_only, _chain=chain)
        if perr:
            return None, [f"{where}base {base} に誤りがあります"] + perr
    else:
        parent = {"steps": {}, "fit_check": DEFAULT_FIT_CHECK}

    steps = _merge_steps(parent["steps"], d.get("steps", {}))
    fit_check = d["fit_check"] if "fit_check" in d else parent["fit_check"]
    return {
        "name": name,
        "description": d.get("description", ""),
        "steps": steps,
        "fit_check": json.loads(json.dumps(fit_check)) if fit_check is not None else None,
    }, []


def validate(ws: Workspace, name: str, builtin_only: bool = False, check_collision: bool = False):
    """定義を検査し (写しの形の定義, errors, warnings) を返す。"""
    doc, errors = expand(ws, name, builtin_only=builtin_only)
    warnings = []
    if errors:
        return None, errors, warnings
    fc = doc["fit_check"]
    if fc is not None:
        sug = fc["suggest"]
        if sug == name:
            errors.append(f"定義 {name}: fit_check.suggest に自分自身は書けません")
        else:
            sdoc, serr = expand(ws, sug, builtin_only=builtin_only)
            if serr:
                errors.append(f"定義 {name}: fit_check.suggest の定義 {sug} に誤りがあります")
                errors += serr
            else:
                errors += _direction_errors(name, doc["steps"], fc, sdoc["steps"])
                fc["suggest_profile"] = {
                    "steps": sdoc["steps"],
                    "fit_check": sdoc["fit_check"],
                }
    norm = normalize_steps(doc["steps"])
    if not norm["2"]["merge_crs"] and norm["2"]["review_rounds"] is not None:
        warnings.append(
            f"定義 {name}: steps.2.review_rounds は merge_crs が true のときだけ効きます（無視します）"
        )
    if check_collision:
        xddp_dir = ws.config_value("XDDP_DIR", "xddp")
        if (ws.root / xddp_dir / name).is_dir():
            warnings.append(
                f"定義名 {name} と同じ名前の CR フォルダ {xddp_dir}/{name} があります"
                f"（`/xddp-set-profile {{CR}} {name}` の {name} が CR 番号と取り違えられるおそれがあります）"
            )
    if errors:
        return None, errors, warnings
    return doc, errors, warnings


def _direction_errors(name, steps, fc, suggest_steps) -> list:
    if fc.get("when") != "over":
        return []
    cur = normalize_steps(steps)["5"]["run"]
    sug = normalize_steps(suggest_steps)["5"]["run"]
    if cur != sug and not (sug == "run" and cur == "cross-only"):
        return [
            f"定義 {name}: fit_check.when が over のとき、切替先 {fc.get('suggest')} の steps.5.run が"
            f"今の定義と違うのは、切替先が run・今の定義が cross-only の組み合わせに限ります"
        ]
    return []


def check_snapshot(doc) -> list:
    where = f"写し {SNAPSHOT_FILENAME}: "
    errors = _check_top(doc, where, snapshot=True)
    if errors:
        return errors
    fc = doc.get("fit_check")
    if fc is None:
        return []
    if fc["suggest"] == doc["name"]:
        return [f"{where}fit_check.suggest に自分自身は書けません"]
    sp = fc.get("suggest_profile")
    if not isinstance(sp, dict):
        return [f"{where}fit_check.suggest_profile がありません"]
    for key in sp:
        if key not in ("steps", "fit_check"):
            errors.append(f"{where}fit_check.suggest_profile にキー `{key}` は書けません")
    errors += _check_steps(sp.get("steps", {}), where + "fit_check.suggest_profile.")
    errors += _check_fit_check(sp.get("fit_check"), where + "fit_check.suggest_profile.", snapshot=False)
    if errors:
        return errors
    return _direction_errors(doc["name"], doc.get("steps", {}), fc, sp.get("steps", {}))


def _canon(doc) -> str:
    fc = doc.get("fit_check")
    if fc is not None:
        fc = dict(fc)
        sp = fc.get("suggest_profile")
        if sp is not None:
            fc["suggest_profile"] = {
                "steps": normalize_steps(sp.get("steps")),
                "fit_check": sp.get("fit_check"),
            }
    return json.dumps({
        "name": doc.get("name"),
        "description": doc.get("description", ""),
        "steps": normalize_steps(doc.get("steps")),
        "fit_check": fc,
    }, ensure_ascii=False, sort_keys=True)


def compare_lines(old_steps, old_fc, new_steps, new_fc) -> list:
    lines = []
    a, b = normalize_steps(old_steps), normalize_steps(new_steps)
    for step, keys in STEP_KEYS.items():
        for key in keys:
            if a[step][key] != b[step][key]:
                lines.append(
                    f"{LABELS[(step, key)]}: {_fmt_value(step, key, a[step][key])}"
                    f" → {_fmt_value(step, key, b[step][key])}"
                )

    def strip(fc):
        return None if fc is None else {k: fc.get(k) for k in FIT_CHECK_KEYS}

    if strip(old_fc) != strip(new_fc):
        lines.append(f"規模の判定: {_fmt_fit_check(old_fc)} → {_fmt_fit_check(new_fc)}")
    return lines


# ---------------------------------------------------------------------------
# CR の定義の解決
# ---------------------------------------------------------------------------

def _fallback(ws: Workspace) -> dict:
    doc, errors, _ = validate(ws, "full", builtin_only=True)
    if errors or doc is None:
        return {"name": "full", "description": "", "steps": {}, "fit_check": None}
    return doc


def _progress_name(cr_path: Path):
    p = cr_path / "progress.md"
    if not p.is_file():
        return None
    try:
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.startswith(CR_PROFILE_PREFIX):
                val = line[len(CR_PROFILE_PREFIX):].strip()
                return val or None
    except OSError:
        return None
    return None


def resolve_by_name(ws: Workspace, cr_path: Path):
    name = _progress_name(cr_path) or ws.config_value("CR_PROFILE", "full")
    doc, errors, _ = validate(ws, name)
    if errors:
        return _fallback(ws), [f"CR プロファイル {name} を使えません。full で続けます。"] + errors
    return doc, []


def resolve_cr(ws: Workspace, cr_path: Path):
    snap = cr_path / SNAPSHOT_FILENAME
    if snap.is_file():
        d, err = _load_json(snap)
        errors = [err] if err else check_snapshot(d)
        if errors:
            return _fallback(ws), [f"{snap} に誤りがあります。full で続けます。"] + errors
        return d, []
    return resolve_by_name(ws, cr_path)


# ---------------------------------------------------------------------------
# 工程ごとの設定値
# ---------------------------------------------------------------------------

def _empty(v):
    return "" if v is None else v


def step_vars(doc: dict, step: str, dev_mode: str) -> tuple:
    s = normalize_steps(doc.get("steps"))
    warnings = []
    cross_only = s["5"]["run"] == "cross-only"
    if dev_mode != "new":
        crs_next = "SPO"
    else:
        crs_next = "CHD" if cross_only else "DSN"
    out = {}
    if step == "2":
        out["STEP_MERGE_CRS"] = s["2"]["merge_crs"]
        rounds = s["2"]["review_rounds"]
        if not s["2"]["merge_crs"] and rounds is not None:
            warnings.append(
                f"CR プロファイル {doc.get('name')}: steps.2.review_rounds は merge_crs が true のときだけ効きます（無視します）"
            )
            rounds = None
        out["STEP_REVIEW_ROUNDS"] = _empty(rounds)
        out["CRS_NEXT_DOC"] = crs_next
    elif step == "3":
        out["MERGED_INTO_2"] = s["2"]["merge_crs"]
        out["CRS_NEXT_DOC"] = crs_next
    elif step == "4a":
        out["STEP_REVIEW_ROUNDS"] = _empty(s["4a"]["review_rounds"])
        out["STEP_LIGHT_REVIEW"] = s["4a"]["light_review"]
        out["STEP_SPO_DETAIL"] = s["4a"]["spo_detail"]
        out["STEP5_CROSS_ONLY"] = cross_only
    elif step == "5":
        out["STEP_CROSS_ONLY"] = cross_only
        out["SPO_DETAIL"] = s["4a"]["spo_detail"]
    elif step == "6a":
        out["STEP_REVIEW_ROUNDS"] = _empty(s["6a"]["review_rounds"])
        out["STEP_LIGHT_REVIEW"] = s["6a"]["light_review"]
        out["STEP_LIGHT_DOC"] = s["6a"]["light_doc"]
        out["STEP_REGRESSION_MAX_DISTANCE"] = _empty(s["6a"]["regression_max_distance"])
    elif step == "9":
        out["STEP_LIGHT_REVIEW"] = s["9"]["light_review"]
    return out, warnings


# ---------------------------------------------------------------------------
# サブコマンド
# ---------------------------------------------------------------------------

def _print(obj) -> None:
    print(json.dumps(obj, ensure_ascii=False))


def cmd_step(args) -> None:
    ws = Workspace(args.workspace_root)
    doc, warnings = resolve_cr(ws, Path(args.cr_path))
    mode = resolve_dev_mode(ws.root, Path(args.cr_path))
    out, w2 = step_vars(doc, args.step, mode["DEVELOPMENT_MODE"])
    out["PROFILE_WARNINGS"] = warnings + w2 + mode["WARNINGS"]
    _print(out)


def cmd_name(args) -> None:
    ws = Workspace(args.workspace_root)
    doc, warnings = resolve_cr(ws, Path(args.cr_path))
    _print({"CR_PROFILE": doc["name"], "PROFILE_WARNINGS": warnings})


def _all_names(ws: Workspace):
    """(name, source, errors) の列。ファイル名が定義名の書式でないものは errors に入れる。"""
    items = [(n, "builtin", []) for n in BUILTIN_NAMES]
    for p in ws.custom_files():
        stem = p.stem
        if not NAME_RE.match(stem):
            items.append((stem, "custom", [f"{p.name}: ファイル名は小文字・数字・ハイフンだけにしてください"]))
        else:
            items.append((stem, "custom", []))
    return items


def cmd_validate(args) -> None:
    ws = Workspace(args.workspace_root)
    if args.name:
        _, source = ws.find(args.name)
        items = [(args.name, source or "-", [])]
    else:
        items = _all_names(ws)
    results = []
    ok = True
    for name, source, pre in items:
        if pre:
            errors, warnings = pre, []
        elif source == "builtin" and (ws.custom_dir / f"{name}.json").is_file() and not args.name:
            continue  # 独自の同名ファイルは custom の行で検査する
        else:
            _, errors, warnings = validate(ws, name, check_collision=True)
        ok = ok and not errors
        results.append({"name": name, "source": source, "errors": errors, "warnings": warnings})
    _print({"ok": ok, "profiles": results})
    if not ok:
        sys.exit(1)


def cmd_snapshot(args) -> None:
    ws = Workspace(args.workspace_root)
    cr_path = Path(args.cr_path)
    new_doc, errors, warnings = validate(ws, args.name, check_collision=True)
    if errors:
        _print({"ok": False, "name": args.name, "errors": errors, "warnings": warnings})
        sys.exit(1)
    snap = cr_path / SNAPSHOT_FILENAME
    old_doc, have = None, False
    if snap.is_file():
        d, err = _load_json(snap)
        if not err and not check_snapshot(d):
            old_doc, have = d, True
    if not have:
        old_doc, rwarn = resolve_by_name(ws, cr_path)
        warnings = warnings + rwarn
    same = have and _canon(old_doc) == _canon(new_doc)
    changes = compare_lines(old_doc.get("steps"), old_doc.get("fit_check"),
                            new_doc["steps"], new_doc["fit_check"])
    written = False
    if not args.dry_run:
        cr_path.mkdir(parents=True, exist_ok=True)
        snap.write_text(json.dumps(new_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        written = True
    _print({
        "ok": True, "name": args.name, "old_name": old_doc.get("name"), "same": same,
        "changes": changes, "warnings": warnings, "written": written,
    })


def _describe_lines(doc) -> list:
    lines = [f"{doc['name']}: {doc.get('description', '')}".rstrip(": ")]
    norm = normalize_steps(doc["steps"])
    diffs = []
    for step, keys in STEP_KEYS.items():
        for key, (_, default) in keys.items():
            if norm[step][key] != default:
                diffs.append(f"- {LABELS[(step, key)]}: {_fmt_value(step, key, norm[step][key])}")
    lines += diffs or ["- 工程・レビューの調整なし（すべて標準どおり）"]
    lines.append(f"- 規模の判定: {_fmt_fit_check(doc.get('fit_check'))}")
    return lines


def cmd_describe(args) -> None:
    ws = Workspace(args.workspace_root)
    doc, errors, _ = validate(ws, args.name)
    if errors:
        print("\n".join(errors))
        sys.exit(1)
    if not args.compare:
        print("\n".join(_describe_lines(doc)))
        return
    other, oerr, _ = validate(ws, args.compare)
    if oerr:
        print("\n".join(oerr))
        sys.exit(1)
    lines = compare_lines(doc["steps"], doc["fit_check"], other["steps"], other["fit_check"])
    print(f"{args.name} → {args.compare}")
    print("\n".join(f"- {line}" for line in lines) if lines else "- 違いはありません")


def cmd_fit_check(args) -> None:
    ws = Workspace(args.workspace_root)
    doc, warnings = resolve_cr(ws, Path(args.cr_path))
    fc = doc.get("fit_check")
    x = args.seed_direct_files
    if fc is None:
        _print({
            "CR_PROFILE": doc["name"], "triggered": False, "when": None, "threshold": None,
            "suggest": None, "defer_step5": False, "changes": [], "PROFILE_WARNINGS": warnings,
        })
        return
    when, th = fc["when"], fc["seed_direct_files"]
    triggered = (when == "over" and x > th) or (when == "under" and x <= th)
    sp = fc["suggest_profile"]
    cur_run = normalize_steps(doc.get("steps"))["5"]["run"]
    sug_run = normalize_steps(sp.get("steps"))["5"]["run"]
    defer = triggered and when == "over" and cur_run == "cross-only" and sug_run == "run"
    changes = compare_lines(doc.get("steps"), fc, sp.get("steps"), sp.get("fit_check"))
    _print({
        "CR_PROFILE": doc["name"], "triggered": triggered, "when": when, "threshold": th,
        "suggest": fc["suggest"], "defer_step5": defer, "changes": changes,
        "PROFILE_WARNINGS": warnings,
    })


def cmd_list(args) -> None:
    ws = Workspace(args.workspace_root)
    out = []
    for name, source, _ in _all_names(ws):
        path = (ws.custom_dir / f"{name}.json") if source == "custom" else (BUILTIN_DIR / f"{name}.json")
        if source == "builtin" and (ws.custom_dir / f"{name}.json").is_file():
            continue
        d, _ = _load_json(path)
        desc = d.get("description", "") if isinstance(d, dict) else ""
        out.append({"name": name, "source": source, "description": desc})
    _print({"profiles": out})


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    def ws_arg(p):
        p.add_argument("--workspace-root", required=True, help="xddp.config.md のあるディレクトリ")

    p = sub.add_parser("step", help="工程の設定値を出す")
    ws_arg(p)
    p.add_argument("--cr-path", required=True)
    p.add_argument("--step", required=True, choices=STEPS)
    p.set_defaults(func=cmd_step)

    p = sub.add_parser("name", help="CR の定義名を出す")
    ws_arg(p)
    p.add_argument("--cr-path", required=True)
    p.set_defaults(func=cmd_name)

    p = sub.add_parser("validate", help="定義を検査する")
    ws_arg(p)
    p.add_argument("--name")
    p.set_defaults(func=cmd_validate)

    p = sub.add_parser("snapshot", help="定義を CR に写す")
    ws_arg(p)
    p.add_argument("--cr-path", required=True)
    p.add_argument("--name", required=True)
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(func=cmd_snapshot)

    p = sub.add_parser("describe", help="定義の要約・違いを出す")
    ws_arg(p)
    p.add_argument("--name", required=True)
    p.add_argument("--compare")
    p.set_defaults(func=cmd_describe)

    p = sub.add_parser("fit-check", help="工程4の終わりの規模の判定")
    ws_arg(p)
    p.add_argument("--cr-path", required=True)
    p.add_argument("--seed-direct-files", required=True, type=int)
    p.set_defaults(func=cmd_fit_check)

    p = sub.add_parser("list", help="使える定義の一覧")
    ws_arg(p)
    p.set_defaults(func=cmd_list)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
