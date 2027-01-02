#!/usr/bin/env python3
r"""
crs_json.py — CRS（変更要求仕様書）の JSON の検証・Markdown との相互変換

JSON の形は、公式の usdm-schema v1.1.0 に、XDDP 固有の情報を `xddp` キーで足したもの
（`xddp-common/schemas/`。設計の理由は ADR-0063）。

サブコマンド:
  validate    --json F                     検査する（何も書かない）
  render      --json F --out F             JSON から Markdown を作る
  import      --md F --out F [--base-json F --base-md F]
                                           Markdown から JSON を作る。元の JSON（--base-json）と、その表示を作った時の
                                           Markdown の写し（--base-md）を渡すと、写しから変わったところだけを直す
  export-usdm --json F --out F             xddp を除いた公式形式の JSON を書き出す

標準出力に結果の JSON を出す。終了コードは 0＝成功、1＝検査の誤り・読めない行・衝突（ファイルは書かない）、
2＝使い方の誤り・ファイルやテンプレートが無い。

結果の JSON の主なキー:
  errors      [{path, id, message}]        検査の誤り（import では、分かれば line も）
  unreadable  [{line, text, reason}]       読めない行（line は 1 始まり）
  ignored     [{line, text, reason}]       JSON に入れなかった行（テンプレートの引用・見出しの文字の違い）
  counts      {content, formal, ignored, unreadable, blank}   Markdown の行の内訳（合計が全行数）
  notes       [文]                          3.1 の対応表と本文の食い違い等、取り込みは続けたが人に知らせること
  changes     {changed: [{unit, old, new}], added: [ID], removed: [ID]}   元の JSON から変わったもの（--base-json のときだけ）
  conflicts   [{unit, base, md, json}]      Markdown と JSON の両方で違う内容に変わったもの

「## 2.」は crs_model.read_usdm、表の行は md_tables で読む。テンプレートの引用・見出し・表の見出し行は
`xddp-03-req/templates/03_change-req-spec-template.md` から実行時に読む（写しを持たない）。
"""

import argparse
import copy
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import crs_model  # noqa: E402
import md_tables  # noqa: E402

SKILLS = Path(__file__).resolve().parents[2]
SCHEMA_DIR = SKILLS / "xddp-common" / "schemas"
OFFICIAL_SCHEMA = SCHEMA_DIR / "usdm-document-v1.1.0.schema.json"
XDDP_SCHEMA = SCHEMA_DIR / "crs-xddp.schema.json"
TEMPLATE = SKILLS / "xddp-03-req" / "templates" / "03_change-req-spec-template.md"

OFFICIAL_VERSION = "1.1.0"
XDDP_VERSION = "0.1"

# (キー, 見出しの番号, 表の列のキー)。並びは表示の順。usdm・traceability は表の行を JSON に持たない
CHAPTERS = [
    ("overview", "1", ["item", "content"]),
    ("usdm", "2", None),
    ("traceability", "3", None),
    ("impactScope", "4", ["target", "path", "changeType"]),
    ("openItems", "5", ["no", "item", "content", "due"]),
    ("notes", "6", ["no", "kind", "content", "action"]),
    ("outOfScope", "付記A", ["no", "target", "reason", "source"]),
    ("references", "付記B", ["no", "kind", "content", "source"]),
    ("existingProcesses", "付記C", ["no", "module", "entryPoint", "behavior", "relatedIds"]),
    ("history", "7", ["revision", "date", "author", "change"]),
]
CHAPTER_COLUMNS = {key: cols for key, _, cols in CHAPTERS}
ALWAYS = ("usdm", "traceability")          # キーが無くても表示する章
ROW_KEY = {"overview": "item", "openItems": "no", "notes": "no", "outOfScope": "no", "references": "no",
           "existingProcesses": "no"}      # 突き合わせで行を見分ける列。無い表は表全体で1つの単位

STATUS = {"確定": "confirmed", "🔍 要検討": "needs_review", "⚠️ 懸念あり": "concern", "❓ 未決": "undecided"}
STATUS_LABEL = {v: k for k, v in STATUS.items()}
TRACE = ("design", "implementation", "test")
TBD = "TBD"
TBD_GROUP = "＜TBD＞"
TBD_CONCERN = "3.1 の対応表にだけあり、本文がありません"

# crs_model の要素の属性 → (Markdown の項目名, JSON の場所)。場所が xddp. で始まるものは xddp キーの中
REQ_FIELDS = [("status", "ステータス", "xddp.status"), ("reason", "理由", "reason"),
              ("explanation", "説明", "explanation"), ("kenen", "懸念・検討事項", "xddp.concern")]
SP_FIELDS = [("status", "ステータス", "xddp.status"), ("before", "Before", "xddp.before"),
             ("after", "After", "specification"), ("spec", "仕様", "specification"), ("reason", "理由", "reason"),
             ("biko", "備考", "explanation"), ("kenen", "懸念・検討事項", "xddp.concern")]

H2_RE = re.compile(r"^## (?:(\d+)\.|(付記[A-Z])\.)")
HEADING_RE = re.compile(r"^#{1,6} ")
HRULE_RE = re.compile(r"^ {0,3}-{3,}$")
FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")
META_RE = re.compile(r"^\*\*(文書番号|対象CR|タイトル|作成日|作成者|版数)[：:]\*\*\s*(.*)$")
AXIS_RE = re.compile(r"^(時系列分割|構成分割|状態分割|共通分割)\s*(?:（(.*)）|\((.*)\))?$")
ROW_END_RE = re.compile(r"(?<!\\)\|$")
SP_ID_RE = re.compile(r"^\S+-SP-\d\S*$")
BEFORE_NONE_RE = re.compile(r"^(なし|（なし）)($|[（(。])")
TITLE_LINE = "# 変更要求仕様書"


class UsageError(Exception):
    """使い方の誤り・ファイルが無い（終了コード 2）。"""


# ── JSON Schema（2つのスキーマが使う機能だけ） ───────────────────────────────
_ANNOTATIONS = {"$schema", "$id", "$comment", "title", "description", "default", "examples", "definitions"}
_KEYWORDS = {"$ref", "type", "required", "properties", "additionalProperties", "items", "minItems", "maxItems",
             "uniqueItems", "minLength", "pattern", "enum", "const"}
_TYPES = {"object": dict, "array": list, "string": str, "boolean": bool}


def check_schema(schema, where="#"):
    """スキーマに、実装していない機能があれば ValueError（無視すると検査が黙って緩む）。"""
    unknown = set(schema) - _ANNOTATIONS - _KEYWORDS
    if unknown:
        raise ValueError(f"スキーマの {where} に、対応していないキーワードがあります: {', '.join(sorted(unknown))}")
    if "type" in schema and schema["type"] not in _TYPES:
        raise ValueError(f"スキーマの {where} の type に対応していません: {schema['type']}")
    if schema.get("additionalProperties", False) is not False:
        raise ValueError(f"スキーマの {where} の additionalProperties は false だけに対応しています")
    for group in ("properties", "definitions"):
        for name, sub in schema.get(group, {}).items():
            check_schema(sub, f"{where}/{group}/{name}")
    if "items" in schema:
        check_schema(schema["items"], f"{where}/items")


def _join(path, key):
    return f"{path}.{key}" if path else key


def schema_errors(value, schema, root, path=""):
    """(場所, 文) の一覧。"""
    if "$ref" in schema:                    # draft-07 では $ref の隣のキーワードは見ない
        return schema_errors(value, root["definitions"][schema["$ref"].rsplit("/", 1)[1]], root, path)
    out = []
    if "type" in schema and not isinstance(value, _TYPES[schema["type"]]):
        return [(path, f"型が {schema['type']} ではありません")]
    if "const" in schema and value != schema["const"]:
        out.append((path, f"{schema['const']!r} でなければなりません"))
    if "enum" in schema and value not in schema["enum"]:
        out.append((path, f"使える値は {' / '.join(schema['enum'])} です: {value!r}"))
    if isinstance(value, str):
        if len(value) < schema.get("minLength", 0):
            out.append((path, "空です" if not value else f"{schema['minLength']} 文字以上が必要です: {value!r}"))
        elif "pattern" in schema:
            # Python の `$` は末尾の改行の前にも一致するので、文字列の終わりだけにする
            if not re.search(re.sub(r"(?<!\\)\$$", r"\\Z", schema["pattern"]), value):
                out.append((path, f"形が合いません（{schema['pattern']}）: {value!r}"))
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            out.append((path, f"{schema['minItems']} 件以上が必要です"))
        if len(value) > schema.get("maxItems", len(value)):
            out.append((path, f"{schema['maxItems']} 件までです"))
        if schema.get("uniqueItems") and any(v in value[:i] for i, v in enumerate(value)):
            out.append((path, "同じ値が2つ以上あります"))
        for i, v in enumerate(value):
            out += schema_errors(v, schema.get("items", {}), root, f"{path}[{i}]")
    if isinstance(value, dict):
        props = schema.get("properties", {})
        out += [(path, f"{k} がありません") for k in schema.get("required", []) if k not in value]
        for k, v in value.items():
            if k in props:
                out += schema_errors(v, props[k], root, _join(path, k))
            elif "additionalProperties" in schema:
                out.append((_join(path, k), "スキーマに無いキーです"))
    return out


def load_schema(path):
    if not path.is_file():
        raise UsageError(f"スキーマがありません: {path}\nsetup.sh を実行してください。")
    schema = json.loads(path.read_text(encoding="utf-8"))
    check_schema(schema)
    return schema


# ── 木の走査・検証 ───────────────────────────────────────────────────────────
def walk(doc):
    """(要素の種類, 場所, 要素, 親の要素) を表示の順に返す。種類は crs-xddp.schema.json の definitions の名前。"""
    def spec_groups(owner, path):
        for g, group in enumerate(owner.get("specificationGroups", [])):
            gp = f"{path}.specificationGroups[{g}]"
            yield "SpecificationGroup", gp, group, owner
            for s, sp in enumerate(group["specifications"]):
                yield "Specification", f"{gp}.specifications[{s}]", sp, owner

    for c, cat in enumerate(doc["categories"]):
        cp = f"categories[{c}]"
        yield "Category", cp, cat, None
        for u, ur in enumerate(cat["requirements"]):
            up = f"{cp}.requirements[{u}]"
            yield "Requirement", up, ur, cat
            yield from spec_groups(ur, up)
            for g, group in enumerate(ur.get("requirementGroups", [])):
                gp = f"{up}.requirementGroups[{g}]"
                yield "RequirementGroup", gp, group, ur
                for s, sr in enumerate(group["subRequirements"]):
                    sp = f"{gp}.subRequirements[{s}]"
                    yield "SubRequirement", sp, sr, ur
                    yield from spec_groups(sr, sp)


def elements(doc):
    """ID → (種類, 要素)。"""
    return {e["id"]: (kind, e) for kind, _, e, _ in walk(doc) if "id" in e and kind != "Category"}


def strip_xddp(value):
    """要素の xddp キーを除いた写し（公式の形）。"""
    if isinstance(value, dict):
        return {k: strip_xddp(v) for k, v in value.items() if k != "xddp"}
    return [strip_xddp(v) for v in value] if isinstance(value, list) else value


def _number_errors(kind, ident, parent, cr):
    if not ident.startswith(f"{cr}-"):
        return f"ID が CR プレフィクス {cr}- で始まっていません"
    if kind == "Requirement":
        return "" if re.fullmatch(re.escape(cr) + r"-UR-\d+", ident) else "ID が {CR}-UR-{番号} の形ではありません"
    sr_id, ur_id = crs_model._parent_ids(ident)
    marker = "-SR-" if kind == "SubRequirement" else "-SP-"
    if not ur_id or marker not in ident:
        return f"ID が {{CR}}{marker}{{番号}} の形ではありません"
    want = sr_id if kind == "Specification" and "-SR-" in parent["id"] else ur_id
    return "" if parent["id"] == want else f"ID の番号が親 {parent['id']} と合いません（番号に合う親は {want}）"


def validate(doc):
    """誤りの一覧 [{path, id, message}]。空なら正しい。"""
    official, xddp = load_schema(OFFICIAL_SCHEMA), load_schema(XDDP_SCHEMA)
    errors = [{"path": p, "id": "", "message": m} for p, m in schema_errors(strip_xddp(doc), official, official)]
    if errors:
        return _with_ids(doc, errors)        # 形が違うと木をたどれない

    def add(path, message):
        errors.append({"path": path, "id": "", "message": message})

    def check_xddp(holder, schema, path, required):
        if "xddp" in holder:
            for p, m in schema_errors(holder["xddp"], schema, xddp, _join(path, "xddp")):
                add(p, m)
        elif required:
            add(path, "xddp がありません")

    check_xddp(doc, xddp, "", True)
    meta = doc.get("xddp")
    meta = meta.get("document") if isinstance(meta, dict) else None
    cr = meta.get("cr") if isinstance(meta, dict) and isinstance(meta.get("cr"), str) else None
    mode = meta.get("developmentMode") if isinstance(meta, dict) else None
    for key, value in [("title", doc["title"])] + [(f"metadata.{k}", v) for k, v in doc.get("metadata", {}).items()]:
        if "\n" in value or "\r" in value:
            add(key, "改行を含められません")
    seen = {}
    for kind, path, e, parent in walk(doc):
        check_xddp(e, xddp["definitions"][kind], path, kind == "Specification")
        if kind == "Category" or "id" not in e:
            continue
        if e["id"] in seen:
            add(path, f"ID が重複しています（{seen[e['id']]} と同じ）")
        seen.setdefault(e["id"], path)
        if cr:
            message = _number_errors(kind, e["id"], parent, cr)
            if message:
                add(f"{path}.id", message)
        if re.search(r"[\n\r]", e.get("requirement", "")):
            add(f"{path}.requirement", "改行を含められません")
        x = e.get("xddp")
        if kind == "Specification" and mode == "new" and isinstance(x, dict):
            for k in ("before", "change"):
                if k in x:
                    add(f"{path}.xddp.{k}", "新規開発（developmentMode: new）では置けません")
    return _with_ids(doc, errors)


def _with_ids(doc, errors):
    """場所をたどり、いちばん近い要素の ID を足す。"""
    for err in errors:
        node = doc
        for step in re.findall(r"([^.\[\]]+)|\[(\d+)\]", err["path"]):
            try:
                node = node[step[0]] if step[0] else node[int(step[1])]
            except (KeyError, IndexError, TypeError):
                break
            if isinstance(node, dict) and isinstance(node.get("id"), str):
                err["id"] = node["id"]
    return errors


# ── テンプレート ─────────────────────────────────────────────────────────────
class Template:
    """CRS テンプレートの引用の行・章の見出し・表の見出し行と区切り行。"""

    def __init__(self, path=None):
        path = Path(path or TEMPLATE)
        if not path.is_file():
            raise UsageError(f"CRS のテンプレートがありません: {path}\nsetup.sh を実行してください。")
        lines = [ln.rstrip() for ln in path.read_text(encoding="utf-8").split("\n")]
        self.quotes = {ln for ln in lines if ln.startswith(">")}
        self.headings, self.tables, self.tm_heading = {}, {}, ""
        numbers = {number: key for key, number, _ in CHAPTERS}
        for start, end in md_tables.sections(lines, 2):
            m = H2_RE.match(lines[start])
            key = m and numbers.get(m.group(1) or m.group(2))
            if not key:
                continue
            self.headings[key] = lines[start]
            if key == "traceability":
                self.tm_heading = next(ln for ln in lines[start:end] if ln.startswith("### 3.1"))
            if key != "usdm":
                i = next(k for k in range(start, end) if md_tables.is_table_line(lines[k]))
                self.tables[key] = (lines[i], lines[i + 1])
                cols = CHAPTER_COLUMNS[key]
                if cols and len(md_tables.split_row(lines[i])) != len(cols):
                    raise UsageError(f"テンプレートの表の列の数が crs_json.py と違います: {lines[start]}")
        missing = [number for key, number, _ in CHAPTERS if key not in self.headings]
        if missing:
            raise UsageError(f"テンプレートに章がありません: {', '.join(missing)}（{path}）")

    def is_template_quote(self, block, cr):
        known = self.quotes | {q.replace("{CR番号}", cr) for q in self.quotes}
        return all(ln in known for ln in block)


# ── Markdown → JSON ──────────────────────────────────────────────────────────
def _indent(line):
    expanded = line.expandtabs(4)
    return len(expanded) - len(expanded.lstrip())


def _dedent(lines):
    """共通の字下げと、先頭・末尾の空行を除く（途中の空行は残す）。"""
    lines = [ln.expandtabs(4) if ln[:1] in " \t" and "\t" in ln[:_indent(ln)] else ln for ln in lines]
    while lines and not lines[0].strip():
        lines = lines[1:]
    while lines and not lines[-1].strip():
        lines = lines[:-1]
    cut = min((_indent(ln) for ln in lines if ln.strip()), default=0)
    return [ln[cut:].rstrip() for ln in lines]


def _put(element, place, value):
    if place.startswith("xddp."):
        element.setdefault("xddp", {})[place[5:]] = value
    else:
        element[place] = value


class Reader:
    """Markdown の CRS を読む。結果は doc（JSON）と、全部の行の扱い（kind）。

    どの行も content・formal・ignored・unreadable・blank のどれかになる。どれにも決まらなかった行は読めない行にする。
    """

    def __init__(self, text, template, deleted_from=frozenset()):
        """deleted_from: 写しの本文にあった SP の ID。表にだけ残っていても作り直さない。"""
        self.t = template
        self.lines = [ln.rstrip() for ln in text.lstrip("\ufeff").replace("\r\n", "\n").split("\n")]
        self.kind = ["blank" if not ln.strip() else None for ln in self.lines]
        self.unreadable, self.ignored, self.notes = [], [], []
        self.line_of = {}                     # ID → 行（1 始まり）
        self.mode = None                      # developmentMode。SP の書き方から決まらなければ None
        self.deleted_from = deleted_from
        self.fenced = self._fences()
        self.doc = {"version": OFFICIAL_VERSION, "title": "", "categories": [],
                    "xddp": {"schemaVersion": XDDP_VERSION, "document": {}, "sections": {}}}
        self.sections = self.doc["xddp"]["sections"]
        self._read()
        for i, kind in enumerate(self.kind):
            if kind is None:
                self.bad(i, "どの決まりにも当てはまりません")
        self.unreadable.sort(key=lambda r: r["line"])
        self.ignored.sort(key=lambda r: r["line"])

    # 行の扱い
    def bad(self, i, reason):
        if self.kind[i] != "unreadable":
            self.kind[i] = "unreadable"
            self.unreadable.append({"line": i + 1, "text": self.lines[i], "reason": reason})

    def ignore(self, i, reason):
        self.kind[i] = "ignored"
        self.ignored.append({"line": i + 1, "text": self.lines[i], "reason": reason})

    def mark(self, i, kind="content"):
        if self.kind[i] is None:
            self.kind[i] = kind

    def counts(self):
        out = {k: 0 for k in ("content", "formal", "ignored", "unreadable", "blank")}
        for kind in self.kind:
            out[kind] += 1
        return out

    def _fences(self):
        out, mark = [], ""
        for ln in self.lines:
            m = FENCE_RE.match(ln)
            if mark:
                out.append(True)
                if m and m.group(1).startswith(mark) and ln.strip() == m.group(1):
                    mark = ""
            else:
                mark = m.group(1) if m else ""
                out.append(bool(m))
        return out

    def is_hrule(self, i):
        return bool(HRULE_RE.match(self.lines[i])) and not self.fenced[i]

    def _read(self):
        heads = [i for i, ln in enumerate(self.lines) if ln.startswith("## ")]
        cr_line = next((m for m in map(META_RE.match, self.lines[:heads[0] if heads else None])
                        if m and m.group(1) == "対象CR"), None)
        self.cr = cr_line.group(2).strip() if cr_line else ""
        self._read_head(heads[0] if heads else len(self.lines))
        numbers = {number: key for key, number, _ in CHAPTERS}
        found = {}
        for start, end in zip(heads, heads[1:] + [len(self.lines)]):
            m = H2_RE.match(self.lines[start])
            key = numbers.get(m.group(1) or m.group(2)) if m else None
            if not key or key in found:
                reason = "同じ章が2つあります" if key else "テンプレートに無い章です"
                for i in range(start, end):
                    if self.kind[i] is None:
                        self.bad(i, reason)
                continue
            found[key] = (start, end)
            self._heading(start, self.t.headings[key])
        for key, (start, end) in found.items():
            if key not in ALWAYS:
                self.sections[key] = self._read_chapter(key, start + 1, end)
        if "usdm" not in found:
            self.unreadable.append({"line": 1, "text": self.lines[0], "reason": "「## 2.」の章がありません"})
            return
        self._read_usdm(*found["usdm"])
        self._read_tm(found.get("traceability"))
        ordered = {key: self.sections[key] for key, _, _ in CHAPTERS if key in self.sections}
        self.sections.clear()
        self.sections.update(ordered)

    def _heading(self, i, template):
        if self.lines[i] == template:
            self.mark(i, "formal")
        else:
            self.ignore(i, f"見出しの文字がテンプレートと違います（表示では「{template}」にします）")

    # 1章より前
    def _read_head(self, end):
        document = self.doc["xddp"]["document"]
        places = {"対象CR": (document, "cr"), "タイトル": (self.doc, "title"), "版数": (document, "revision"),
                  "作成日": ("metadata", "created"), "作成者": ("metadata", "author")}
        seen, rest = set(), []
        for i in range(end):
            line = self.lines[i]
            m = None if self.fenced[i] else META_RE.match(line)
            if m:
                label, value = m.group(1), m.group(2).strip()
                if label in seen:
                    self.bad(i, f"「{label}」が2回あります")
                    continue
                seen.add(label)
                if label == "文書番号":
                    if value == f"CRS-{self.cr}":
                        self.mark(i, "formal")
                    else:
                        self.bad(i, f"文書番号が対象CR と合いません（CRS-{self.cr} になるはずです）")
                    continue
                holder, key = places[label]
                (self.doc.setdefault("metadata", {}) if holder == "metadata" else holder)[key] = value
                self.mark(i)
            elif line == TITLE_LINE and TITLE_LINE not in seen:
                seen.add(TITLE_LINE)
                self.mark(i, "formal")
            elif HEADING_RE.match(line) and not self.fenced[i]:
                self.bad(i, "テンプレートに無い見出しです")
            else:
                rest.append(i)
        text = self._text(rest)
        if text:
            document["text"] = text

    def _text(self, indexes):
        """自由な文の行を1つの文字列にする。テンプレートの引用のまとまりは無視し、水平線は形の行とする。"""
        out, k = [], 0
        while k < len(indexes):
            i = indexes[k]
            if k and indexes[k - 1] != i - 1 and out and out[-1]:
                out.append("")                # 離れた場所の文どうしは段落を分ける
            if self.is_hrule(i):
                self.mark(i, "formal")
                if out and out[-1]:
                    out.append("")
                k += 1
                continue
            if self.lines[i].lstrip().startswith(">") and not self.fenced[i]:
                block = [i]
                while (k + len(block) < len(indexes) and indexes[k + len(block)] == block[-1] + 1
                       and self.lines[block[-1] + 1].lstrip().startswith(">")):
                    block.append(block[-1] + 1)
                k += len(block)
                if self.t.is_template_quote([self.lines[j].strip() for j in block], self.cr):
                    for j in block:
                        self.ignore(j, "テンプレートの引用")
                    continue
                for j in block:
                    self.mark(j)
                    out.append(self.lines[j])
                continue
            self.mark(i)
            out.append(self.lines[i])
            k += 1
        return "\n".join(_dedent(out))

    # 表のある章
    def _read_chapter(self, key, start, end):
        section, before, after, table = {}, [], [], []
        header = md_tables.split_row(self.t.tables[key][0])
        i = start
        while i < end:
            line = self.lines[i]
            if self.fenced[i]:
                (after if table else before).append(i)
            elif key == "traceability" and line.startswith("### 3.1") and not table:
                self._heading(i, self.t.tm_heading)
            elif HEADING_RE.match(line):
                self.bad(i, "テンプレートに無い見出しです")
            elif md_tables.is_table_line(line):
                block = [i]
                while block[-1] + 1 < end and md_tables.is_table_line(self.lines[block[-1] + 1]):
                    block.append(block[-1] + 1)
                i = block[-1] + 1
                if table:
                    reason = "1つの章に表が2つ以上あります"
                elif not ROW_END_RE.search(line) or md_tables.split_row(line) != header:
                    reason = f"表の列がテンプレートと違います（{' / '.join(header)}）"
                elif len(block) < 2 or not md_tables.is_sep_row(self.lines[block[1]]):
                    reason = "表の区切り行がありません"
                else:
                    table = block
                    continue
                for j in block:
                    self.bad(j, reason)
                continue
            else:
                (after if table else before).append(i)
            i += 1
        for name, indexes in (("textBefore", before), ("textAfter", after)):
            text = self._text(indexes)
            if text:
                section[name] = text
        if table:
            section["rows"] = []
            self.mark(table[0], "formal")
            self.mark(table[1], "formal")
            for j in table[2:]:
                cells = md_tables.split_row(self.lines[j])
                if not ROW_END_RE.search(self.lines[j]):
                    self.bad(j, "表の行の終わりに | がありません")
                elif len(cells) != len(header):
                    self.bad(j, f"表の列の数が見出しと違います（{len(header)} 列のはずが {len(cells)} 列。セルの中の | は \\| と書く）")
                else:
                    self.mark(j)
                    section["rows"].append((j, cells))
        if key != "traceability" and table:
            section["rows"] = [dict(zip(CHAPTER_COLUMNS[key], cells)) for _, cells in section["rows"]]
        return section

    # 2章
    def _read_usdm(self, head, end):
        model = crs_model.read_usdm(self.lines)
        # 構造は read_usdm の結果を使う。ここでは行の扱いを決め、2行目以降の値と自由な文を補う
        structure = {c.start for c in model.categories}
        structure |= {g["start"] for g in model.req_groups + model.spec_groups}
        structure |= {e.start for e in model.urs + model.srs + model.sps}
        for o in model.orphans:
            self.bad(o["line"] - 1, crs_model.orphan_message(model, o, self.cr or "{CR}"))
        for i in range(head + 1, end):
            line = self.lines[i]
            if i in structure:
                self.mark(i)
            elif crs_model.CRS_SP_ITEM_NO_CR_RE.match(line):
                self.bad(i, "SP の ID に CR プレフィクスがありません")
            elif HEADING_RE.match(line):
                self.bad(i, "2章の決まりに無い見出しです（カテゴリ・UR・要求グループ・SR のどれでもない）")
            elif re.match(r"^\s*-{3,}$", line) and (line[0] != "-" or self.fenced[i]):
                self.bad(i, "項目の中に水平線は置けません（ここで項目が終わると読まれる）")
        for c in model.categories:
            if self.lines[c.start] != f"### ＜{c.name}＞":
                self.bad(c.start, "カテゴリの見出しは「### ＜名前＞」だけにしてください")
        for g in model.req_groups:
            if not g["name"] or g["heading"] != f"＜{g['name']}＞":
                self.bad(g["start"], "要求グループの名前は ＜＞ で囲んでください")
            elif not g["sr_count"]:
                self.bad(g["start"], "要求グループに SR がありません")
        for g in model.spec_groups:
            if not g["sp_count"]:
                self.bad(g["start"], "仕様グループに SP がありません")

        holders = self._build_tree(model)
        owned = {start: [] for start, _ in holders}
        owned[head] = []
        owner = head
        inside = {i for e in model.urs + model.srs + model.sps for i in range(e.start, e.end)}
        opened = dict(holders)
        category = head
        group_start = {id(s): model.req_groups[s.group_idx]["start"] for s in model.srs if s.group_idx is not None}
        ur_at = {u.start for u in model.urs}
        sr_at = {s.start: group_start.get(id(s), category) for s in model.srs}
        categories = {c.start for c in model.categories}
        for i in range(head + 1, end):
            if i in opened:
                owner = i
                category = i if i in categories else category
            elif i in ur_at:                  # 前の UR・SR の下のグループには戻らない
                owner = category
            elif i in sr_at:
                owner = sr_at[i]
            if i not in inside and i not in structure and self.kind[i] in (None, "blank"):
                owned.setdefault(owner, []).append(i)
        text = self._text(owned.pop(head))
        if text:
            self.sections["usdm"] = {"textBefore": text}
        groups = {g["start"] for g in model.req_groups}
        for start, holder in holders:
            rest = []
            for i in owned[start]:
                m = crs_model.CRS_FIELD_RE.match(self.lines[i])
                if m and m.group(1).strip() == "分割軸":
                    self._read_axis(i, m.group(2).strip(), holder if start in groups else None)
                else:
                    rest.append(i)
            text = self._text(rest)
            if text:
                holder.setdefault("xddp", {})["text"] = text

    def _read_axis(self, i, value, group):
        m = AXIS_RE.match(value)
        if group is None:
            self.bad(i, "分割軸は要求グループの見出しの直後に書いてください")
        elif "divisionAxis" in group.get("xddp", {}):
            self.bad(i, "「分割軸」が2回あります")
        elif not m:
            self.bad(i, "分割軸は 時系列分割／構成分割／状態分割／共通分割 のどれか（補足は後ろの（…）の中）にしてください")
        else:
            x = group.setdefault("xddp", {})
            x["divisionAxis"] = m.group(1)
            note = m.group(2) if m.group(2) is not None else m.group(3)
            if note is not None:
                x["divisionAxisNote"] = note
            self.mark(i)

    def _build_tree(self, model):
        """read_usdm の木から categories を作り、(見出しの行, 文を持つ要素) の一覧を返す。"""
        holders, modes = [], {}

        def spec_groups(owner, sps):
            by_idx = {}
            for sp in sps:
                if sp.spec_group_idx is None:
                    self.bad(sp.start, f"{sp.sp_id} が仕様グループ（**＜名前＞** の行）に属していません")
                    continue
                if sp.spec_group_idx not in by_idx:
                    g = model.spec_groups[sp.spec_group_idx]
                    by_idx[sp.spec_group_idx] = {"name": g["heading"], "specifications": []}
                    holders.append((g["start"], by_idx[sp.spec_group_idx]))
                by_idx[sp.spec_group_idx]["specifications"].append(self._read_element(sp, modes))
            if by_idx:
                owner["specificationGroups"] = list(by_idx.values())

        for c in model.categories:
            category = {"name": f"＜{c.name}＞", "requirements": []}
            self.doc["categories"].append(category)
            holders.append((c.start, category))
            for u in c.ur_list:
                ur = self._read_element(u, modes)
                category["requirements"].append(ur)
                spec_groups(ur, u.direct_sp_list)
                for sp in u.direct_sp_list:
                    if any(u.start < g["start"] < sp.start for g in model.req_groups):
                        self.bad(sp.start, f"{sp.sp_id} が要求グループの見出しの後にありますが、上に SR がありません")
                by_idx = {}
                for s in u.sr_list:
                    sr = self._read_element(s, modes)
                    spec_groups(sr, s.sp_list)
                    if s.group_idx is None:
                        self.bad(s.start, f"{s.sr_id} が要求グループ（##### ＜名前＞）に属していません")
                        continue
                    if s.group_idx not in by_idx:
                        g = model.req_groups[s.group_idx]
                        by_idx[s.group_idx] = {"name": g["heading"], "subRequirements": []}
                        holders.append((g["start"], by_idx[s.group_idx]))
                    by_idx[s.group_idx]["subRequirements"].append(sr)
                if by_idx:
                    ur["requirementGroups"] = list(by_idx.values())
        # 親の無いグループ（読めない行として報告済み）の文も、落とさずに数える
        known = {start for start, _ in holders}
        holders += [(g["start"], {}) for g in model.req_groups + model.spec_groups if g["start"] not in known]
        if len(modes) > 1:
            first, other = sorted(modes.values())
            self.bad(other, f"「仕様」と Before・After が混ざっています（{first + 1} 行目とは違う書き方です）")
        self.mode = next(iter(modes), None) if len(modes) == 1 else None
        if self.mode:
            self.doc["xddp"]["document"]["developmentMode"] = self.mode
        for _, e in elements(self.doc).values() if self.mode != "new" else ():
            x = e.get("xddp", {})
            if "before" in x:                 # Before が無ければ推測しない
                x["change"] = "add" if BEFORE_NONE_RE.match(x["before"]) else "modify"
        return sorted(holders, key=lambda h: h[0])

    def _read_element(self, e, modes):
        is_sp = isinstance(e, crs_model.SPItem)
        ident = e.sp_id if is_sp else getattr(e, "sr_id", "") or getattr(e, "ur_id", "")
        self.line_of.setdefault(ident, e.start + 1)
        if is_sp:
            out = {"id": ident, "specification": "", "xddp": {"title": e.title,
                                                              "trace": {k: "" for k in TRACE}}}
        else:
            out = {"id": ident, "requirement": e.title}
            if isinstance(e, crs_model.URItem):
                out["reason"] = ""
        fields = {label: (attr, place) for attr, label, place in (SP_FIELDS if is_sp else REQ_FIELDS)}
        level = next((_indent(self.lines[i]) for i in range(e.start + 1, e.end)
                      if (m := crs_model.CRS_FIELD_RE.match(self.lines[i])) and m.group(1).strip() in fields), None)
        seen, rest, current = {}, [], None
        for i in range(e.start + 1, e.end):
            line = self.lines[i]
            if self.kind[i] == "unreadable":
                continue
            m = crs_model.CRS_FIELD_RE.match(line)
            label = m.group(1).strip() if m else ""
            deeper = level is not None and _indent(line) > level
            if label == "分割軸":
                self.bad(i, "UR・SR・SP の中に「分割軸」は書けません（要求グループの分割軸として読まれる）")
            elif label in fields and deeper:
                self.bad(i, f"入れ子の中の「{label}」は、{ident} の項目として読まれます。項目名を変えてください")
            elif label in seen:
                self.bad(i, f"{ident} に「{label}」が2回あります")
            elif label in fields:
                seen[label] = current = [i]
                self.mark(i)
                if is_sp and label in ("Before", "After", "仕様"):
                    modes.setdefault("new" if label == "仕様" else "change", i)
            elif label and not deeper:
                self.bad(i, f"テンプレートに無い項目名です: {label}")
            elif not line.strip():
                (rest if current is None else current).append(i)
            elif deeper and current is not None:
                current.append(i)
                self.mark(i)
            else:
                current = None
                rest.append(i)
        for label, indexes in seen.items():
            attr, place = fields[label]
            value = getattr(e, attr)
            more = [self.lines[i] for i in indexes[1:]]
            while more and not more[-1].strip():
                more.pop()
            if more:
                lead = next(k for k, ln in enumerate(more) if ln.strip())
                value = "\n".join([value] + [""] * lead + _dedent(more))
            if attr == "status":
                if value not in STATUS:
                    self.bad(indexes[0], f"ステータスは {' / '.join(STATUS)} のどれかにしてください")
                    continue
                value = STATUS[value]
            _put(out, place, value)
        text = self._text(rest)
        if text:
            out.setdefault("xddp", {})["text"] = text
        return out

    # 3.1 の対応表
    def _read_tm(self, chapter):
        section = self._read_chapter("traceability", chapter[0] + 1, chapter[1]) if chapter else {}
        rows = section.pop("rows", [])
        if section:
            self.sections["traceability"] = section
        body = elements(self.doc)
        sps = {i: e for i, (kind, e) in body.items() if kind == "Specification"}
        parents = {e["id"]: parent["id"] for kind, _, e, parent in walk(self.doc) if kind == "Specification"}
        seen = {}
        for j, cells in rows:
            ur, sr, sp, *marks = cells
            ur, sr, sp = (c.strip("`* ") for c in (ur, sr, sp))
            ur, sr = ("" if c in crs_model.EMPTY_VALUES else c for c in (ur, sr))
            if not SP_ID_RE.match(sp):
                self.bad(j, f"仕様ID が SP の ID ではありません: {sp!r}")
                continue
            if sp in seen:
                if seen[sp] != marks:
                    self.bad(j, f"{sp} の行が2つ以上あり、設計・実装・テストの内容が違います")
                else:
                    self.notes.append(f"3.1 に {sp} の行が2つ以上あります（1つにまとめます）")
                continue
            seen[sp] = marks
            parent = sr or ur
            if sp in sps:
                sps[sp]["xddp"]["trace"] = dict(zip(TRACE, marks))
                if parent != parents[sp]:
                    self.notes.append(f"3.1 の {sp} の親は {parent or '空'} ですが、本文では {parents[sp]} です（本文を使います）")
            elif sp in self.deleted_from:
                self.notes.append(f"{sp} は本文から削除されたので、3.1 に残っている行も消します")
            else:
                self._add_tbd(j, sp, parent, marks, body)
        for sp in sps:
            if sp not in seen:
                self.notes.append(f"{sp} は本文にありますが、3.1 に行がありません（表示で行を足します）")

    def _add_tbd(self, j, sp, parent, marks, body):
        kind, owner = body.get(parent, (None, None))
        if kind not in ("Requirement", "SubRequirement"):
            self.bad(j, f"{sp} は 3.1 にだけあり、親 {parent or '（空）'} も本文にありません")
            return
        if _number_errors("Specification", sp, owner, self.cr):
            self.bad(j, f"{sp} は 3.1 にだけあり、番号が親 {parent} と合いません")
            return
        self.line_of.setdefault(sp, j + 1)
        groups = owner.setdefault("specificationGroups", [])
        if not groups or groups[-1]["name"] != TBD_GROUP:
            groups.append({"name": TBD_GROUP, "specifications": []})
        groups[-1]["specifications"].append({
            "id": sp, "specification": TBD,
            "xddp": {"title": TBD, "status": "undecided", "concern": TBD_CONCERN, "trace": dict(zip(TRACE, marks))}})
        self.notes.append(
            f"{sp} は 3.1 の対応表にだけあり、本文がありません。TBD・未決の SP として作りました。"
            "本文から削除したときの、表の行の消し忘れかもしれません。削除した SP なら、表の行を消してから取り込み直してください")


# ── JSON → Markdown ──────────────────────────────────────────────────────────
def _paragraph(out, text, indent=0):
    if text:
        if out and out[-1]:
            out.append("")
        out += [(" " * indent + ln) if ln else "" for ln in text.split("\n")]


def _get(element, place):
    return element.get("xddp", {}).get(place[5:]) if place.startswith("xddp.") else element.get(place)


def _render_fields(out, element, fields, indent, skip=()):
    for _, label, place in fields:
        value = _get(element, place)
        if value is None or label in skip:
            continue
        if place == "xddp.status":
            value = STATUS_LABEL[value]
        first, *more = value.split("\n")
        out.append(f"{' ' * indent}- **{label}：** {first}".rstrip())
        out += [(" " * (indent + 2) + ln) if ln else "" for ln in more]
    _paragraph(out, element.get("xddp", {}).get("text"), indent)


def _heading(out, line):
    if out and out[-1]:
        out.append("")
    out += [line, ""]


def _render_usdm(out, doc):
    skip = ("Before", "After") if doc["xddp"]["document"]["developmentMode"] == "new" else ("仕様",)
    last_sp = False
    for kind, _, e, _ in walk(doc):
        x = e.get("xddp", {})
        if kind == "Specification":
            if not last_sp and out[-1]:
                out.append("")
            out.append(f"- **{e['id']}**: {x['title']}")
            _render_fields(out, e, SP_FIELDS, 2, skip)
        elif kind in ("Requirement", "SubRequirement"):
            _heading(out, f"{'####' if kind == 'Requirement' else '######'} {e['id']} {e['requirement']}")
            _render_fields(out, e, REQ_FIELDS, 0)
        else:
            marks = {"Category": "### {}", "RequirementGroup": "##### {}", "SpecificationGroup": "**{}**"}
            _heading(out, marks[kind].format(e["name"]))
            if "divisionAxis" in x:
                note = f"（{x['divisionAxisNote']}）" if "divisionAxisNote" in x else ""
                out.append(f"- **分割軸：** {x['divisionAxis']}{note}")
            _paragraph(out, x.get("text"))
        last_sp = kind == "Specification"


def _tm_rows(doc):
    """3.1 の行（UR・SR・SP の ID と、設計・実装・テスト）。1階層の SP は SR を空にする。"""
    rows, ur = [], ""
    for kind, _, e, parent in walk(doc):
        if kind == "Requirement":
            ur = e["id"]
        elif kind == "Specification":
            trace = e["xddp"].get("trace", {})
            rows.append([ur, "" if parent["id"] == ur else parent["id"], e["id"]] + [trace.get(k, "") for k in TRACE])
    return rows


def render_markdown(doc, template):
    """正しい JSON（validate を通ったもの）から Markdown を作る。"""
    x = doc["xddp"]
    meta, sections = x["document"], x["sections"]
    metadata = doc.get("metadata", {})
    out = [TITLE_LINE, ""]
    for label, value in (("文書番号", f"CRS-{meta['cr']}"), ("対象CR", meta["cr"]), ("タイトル", doc["title"]),
                         ("作成日", metadata.get("created")), ("作成者", metadata.get("author")),
                         ("版数", meta.get("revision"))):
        if value is not None:
            out.append(f"**{label}：** {value}  ")
    out[-1] = out[-1].rstrip()
    _paragraph(out, meta.get("text"))
    for key, _, cols in CHAPTERS:
        if key not in sections and key not in ALWAYS:
            continue
        section = sections.get(key, {})
        out += ["", "---"]
        _heading(out, template.headings[key])
        _paragraph(out, section.get("textBefore"))
        if key == "usdm":
            _render_usdm(out, doc)
            continue
        rows = [[row[c] for c in cols] for row in section["rows"]] if cols and "rows" in section else None
        if key == "traceability":
            _heading(out, template.tm_heading)
            rows = _tm_rows(doc)
        if rows is not None:
            if out[-1]:
                out.append("")
            out += list(template.tables[key]) + [md_tables.join_row(r) for r in rows]
        _paragraph(out, section.get("textAfter"))
    return re.sub(r"\n{3,}(?=---\n)", "\n\n", "\n".join(out).rstrip()) + "\n"


# ── 突き合わせ ───────────────────────────────────────────────────────────────
def units(doc):
    """Markdown に出る情報を、突き合わせの単位（名前 → 値）にする。structure と表・章は別のキーで持つ。"""
    x = doc["xddp"]
    out = {"文書.タイトル": doc["title"], "文書.対象CR": x["document"].get("cr"),
           "文書.版数": x["document"].get("revision"), "文書.自由な文": x["document"].get("text") or None,
           "文書.開発モード": x["document"].get("developmentMode"),
           "文書.作成日": doc.get("metadata", {}).get("created"), "文書.作成者": doc.get("metadata", {}).get("author")}
    for key, _, _ in CHAPTERS:
        section = x["sections"].get(key)
        if key not in ALWAYS:
            out[f"{key}.章"] = section is not None or None
        for name in ("textBefore", "textAfter"):
            out[f"{key}.{name}"] = (section or {}).get(name) or None
    return out


def element_units(e, kind):
    """要素の項目 {JSON の場所: 値}。無い項目は入れない。"""
    places = [p for _, _, p in (SP_FIELDS if kind == "Specification" else REQ_FIELDS)]
    places += ["xddp.text", "requirement" if kind != "Specification" else "xddp.title"]
    out = {p: _get(e, p) for p in places if _get(e, p) is not None}
    if out.get("xddp.text") == "":
        del out["xddp.text"]
    if kind == "Specification":
        trace = e["xddp"].get("trace", {})
        out.update({f"xddp.trace.{k}": trace.get(k, "") for k in TRACE})
    return out


def structure(doc):
    """2章の組み立て: カテゴリ・グループの名前と分割軸と文、UR・SR・SP の並びと親。"""
    out = []
    for kind, path, e, _ in walk(doc):
        if "id" in e and kind != "Category":
            out.append([path.count("."), kind, e["id"]])
        else:
            x = e.get("xddp", {})
            out.append([path.count("."), kind, e["name"], x.get("divisionAxis"), x.get("divisionAxisNote"),
                        x.get("text") or None])
    return out


def rows_of(doc, key):
    return doc["xddp"]["sections"].get(key, {}).get("rows")


def differences(a, b):
    """Markdown に出る情報のうち、違う単位の名前の一覧。"""
    ua, ub = units(a), units(b)
    out = [k for k in ua if ua[k] != ub[k]]
    out += [f"{key}.表" for key, _, cols in CHAPTERS if cols and rows_of(a, key) != rows_of(b, key)]
    ea, eb = elements(a), elements(b)
    for i in {**ea, **eb}:
        if i not in ea or i not in eb:
            out.append(i)
            continue
        fa, fb = element_units(ea[i][1], ea[i][0]), element_units(eb[i][1], eb[i][0])
        out += [f"{i}.{p}" for p in {**fa, **fb} if fa.get(p) != fb.get(p)]
    if structure(a) != structure(b):
        out.append("2章の組み立て")
    return out


class Merger:
    """写し base から変わったところだけを、Markdown（md）から元の JSON（ours）へ移す。"""

    def __init__(self, base, md, ours):
        self.base, self.md, self.ours = base, md, ours
        self.conflicts, self.changed, self.added, self.removed = [], [], [], []
        self.doc = self._merge()

    def pick(self, unit, base, md, ours):
        if md == base or md == ours:
            return ours
        if ours != base:
            self.conflicts.append({"unit": unit, "base": base, "md": md, "json": ours})
            return ours
        self.changed.append({"unit": unit, "old": ours, "new": md})
        return md

    def _merge(self):
        ub, um, uo = units(self.base), units(self.md), units(self.ours)
        for u in (ub, um):                    # SP が無くて書き方が決まらないときは、元の JSON の値とみなす
            u["文書.開発モード"] = u["文書.開発モード"] or uo["文書.開発モード"]
        u = {k: self.pick(k, ub[k], um[k], uo[k]) for k in uo}
        shape = self.pick("2章の組み立て", structure(self.base), structure(self.md), structure(self.ours))
        out = copy.deepcopy(self.ours)
        chosen = self.ours if shape == structure(self.ours) else self.md
        out["categories"] = self._merge_tree(chosen)
        out["title"] = u["文書.タイトル"]
        document = out["xddp"]["document"]
        for holder, key, unit in ((document, "cr", "対象CR"), (document, "revision", "版数"),
                                  (document, "text", "自由な文"), (document, "developmentMode", "開発モード"),
                                  ("metadata", "created", "作成日"), ("metadata", "author", "作成者")):
            value = u[f"文書.{unit}"]
            target = out.setdefault("metadata", {}) if holder == "metadata" else holder
            if value is None:
                target.pop(key, None)
            else:
                target[key] = value
        if not out["metadata"]:
            del out["metadata"]
        sections = {}
        for key, _, cols in CHAPTERS:
            section = {n: u[f"{key}.{n}"] for n in ("textBefore", "textAfter") if u[f"{key}.{n}"]}
            rows = self._merge_rows(key) if cols else None
            if rows is not None:
                section["rows"] = rows
            if section or u.get(f"{key}.章"):
                sections[key] = section
        out["xddp"]["sections"] = sections
        return out

    def _merge_tree(self, chosen):
        eb, em, eo = elements(self.base), elements(self.md), elements(self.ours)
        fields = {i: element_units(e, k) for i, (k, e) in chosen_items(eo, em)}
        kept = elements(chosen)
        for i in {**eb, **em, **eo}:
            b, m, o = (element_units(s[i][1], s[i][0]) if i in s else None for s in (eb, em, eo))
            if i not in kept:                 # 片方で消えた要素が、もう片方で変わっていれば衝突
                other = o if m is None else m
                if b is not None and other is not None and other != b:
                    self.conflicts.append({"unit": i, "base": b, "md": m, "json": o})
                if o is not None:
                    self.removed.append(i)
                continue
            if o is None:
                self.added.append(i)
                continue
            if m is None:
                continue                      # JSON で足した要素
            b = b or {}
            values = {p: self.pick(f"{i}.{p}", b.get(p), m.get(p), o.get(p)) for p in {**o, **m, **b}}
            fields[i] = {p: v for p, v in values.items() if v is not None}

        tree = copy.deepcopy(chosen["categories"])
        names = {c["name"]: c for c in self.ours["categories"]}
        for kind, _, e, _ in walk({"categories": tree}):
            if kind == "Category":
                if "id" in names.get(e["name"], {}):
                    e["id"] = names[e["name"]]["id"]
            elif "id" in e and e["id"] in eo:
                nested = {k: e[k] for k in ("specificationGroups", "requirementGroups") if k in e}
                fresh = copy.deepcopy(eo[e["id"]][1])   # change・keywords 等、Markdown に出ない情報を残す
                for k in ("specificationGroups", "requirementGroups"):
                    fresh.pop(k, None)
                for p in element_units(fresh, kind):    # 残る項目はその場で書き換え、キーの順を変えない
                    if p not in fields[e["id"]]:
                        self._drop(fresh, p)
                for p, v in fields[e["id"]].items():
                    if p.startswith("xddp.trace."):
                        fresh["xddp"].setdefault("trace", {})[p[11:]] = v
                    else:
                        _put(fresh, p, v)
                e.clear()
                e.update({**fresh, **nested})
        return tree

    @staticmethod
    def _drop(element, place):
        if place.startswith("xddp.trace."):
            element["xddp"].pop("trace", None)
        elif place.startswith("xddp."):
            element["xddp"].pop(place[5:], None)
        else:
            element.pop(place, None)

    def _merge_rows(self, key):
        base, md, ours = rows_of(self.base, key), rows_of(self.md, key), rows_of(self.ours, key)
        name = ROW_KEY.get(key)
        tables = [t for t in (base, md, ours)]
        keyed = name and all(
            t is not None and all(r[name] for r in t) and len({r[name] for r in t}) == len(t) for t in tables)
        if not keyed:
            return self.pick(f"{key}.表", base, md, ours)
        b, m, o = ({r[name]: r for r in t} for t in tables)
        rows = {}
        for k in {**o, **m, **b}:
            rows[k] = self.pick(f"{key}.{k}", b.get(k), m.get(k), o.get(k))
        common = [k for k in b if k in m]
        moved = [k for k in m if k in b] != common
        if list(o) == list(b):
            order = list(m)
        else:
            order = list(o) + [k for k in m if k not in o]
            if moved and list(m) != list(o):
                self.conflicts.append({"unit": f"{key}.行の並び", "base": list(b), "md": list(m), "json": list(o)})
        order += [k for k in rows if k not in order]
        return [rows[k] for k in order if rows[k] is not None]


def chosen_items(eo, em):
    """ID → (種類, 要素)。元の JSON にあればそちら。"""
    return {**em, **eo}.items()


# ── サブコマンド ─────────────────────────────────────────────────────────────
def _read_text(path):
    p = Path(path)
    if not p.is_file():
        raise UsageError(f"ファイルがありません: {path}")
    try:
        return p.read_text(encoding="utf-8")
    except UnicodeDecodeError as e:
        raise UsageError(f"UTF-8 として読めません: {path}（{e}）")


def _no_duplicates(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError(f"同じキーが2回あります: {k}")
        out[k] = v
    return out


def load_json(path):
    """(JSON, 誤りの一覧)。構文の誤り・キーの重複・検査の誤りがあれば一覧に入れる。"""
    try:
        doc = json.loads(_read_text(path), object_pairs_hook=_no_duplicates)
    except ValueError as e:
        return None, [{"path": "", "id": "", "message": f"JSON として読めません: {e}"}]
    return doc, validate(doc)


def _write(path, text):
    p = Path(path)
    if not p.parent.is_dir():
        raise UsageError(f"書き出し先のフォルダがありません: {p.parent}")
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def _dump(doc):
    return json.dumps(doc, ensure_ascii=False, indent=2) + "\n"


def _result(ok, **items):
    print(json.dumps({"ok": ok, **items}, ensure_ascii=False, indent=2))
    return 0 if ok else 1


def readback_errors(doc, template):
    """(Markdown, 誤り)。作った Markdown を読み戻し、元の JSON と違うところを誤りにする。"""
    text = render_markdown(doc, template)
    back = Reader(text, template)
    errors = [{"path": "", "id": "", "message": f"表示にすると読めない行ができます: {r['text'].strip()!r}（{r['reason']}）"}
              for r in back.unreadable]
    if not errors:
        if back.mode is None:
            back.doc["xddp"]["document"]["developmentMode"] = doc["xddp"]["document"]["developmentMode"]
        errors = [{"path": "", "id": "", "message": f"Markdown にして読み戻すと内容が変わります: {d}"}
                  for d in differences(doc, back.doc)]
    return text, errors


def cmd_validate(args):
    _, errors = load_json(args.json)
    return _result(not errors, errors=errors)


def cmd_render(args):
    template = Template()
    doc, errors = load_json(args.json)
    if not errors:
        text, errors = readback_errors(doc, template)
    if errors:
        return _result(False, errors=errors)
    _write(args.out, text)
    return _result(True, out=args.out)


def cmd_import(args):
    if bool(args.base_json) != bool(args.base_md):
        raise UsageError("--base-json と --base-md は両方を渡してください")
    template = Template()
    extra, ours, base = {}, None, None
    if args.base_json:
        ours, errors = load_json(args.base_json)
        if errors:
            return _result(False, errors=errors, message=f"元の JSON に誤りがあります: {args.base_json}")
        base = Reader(_read_text(args.base_md), template)
        if base.unreadable:
            return _result(False, unreadable=base.unreadable, message=f"写しに読めない行があります: {args.base_md}")
    gone = frozenset(i for i, (k, _) in elements(base.doc).items() if k == "Specification") if base else frozenset()
    reader = Reader(_read_text(args.md), template, gone)
    report = {"unreadable": reader.unreadable, "ignored": reader.ignored, "counts": reader.counts(),
              "notes": reader.notes}
    if reader.unreadable:
        return _result(False, **report)
    doc = reader.doc
    if reader.mode is None:
        default = ours["xddp"]["document"]["developmentMode"] if ours else "change"
        doc["xddp"]["document"]["developmentMode"] = default
    errors = validate(doc)
    if not errors and ours:
        merger = Merger(base.doc, doc, ours)
        extra = {"changes": {"changed": merger.changed, "added": merger.added, "removed": merger.removed},
                 "conflicts": merger.conflicts}
        if merger.conflicts:
            return _result(False, **report, **extra)
        doc = merger.doc
        errors = validate(doc)
    if not errors:
        errors = readback_errors(doc, template)[1]
    if errors:
        for err in errors:
            if err["id"] in reader.line_of:
                err["line"] = reader.line_of[err["id"]]
        return _result(False, errors=errors, **report, **extra)
    _write(args.out, _dump(doc))
    return _result(True, out=args.out, **report, **extra)


def cmd_export_usdm(args):
    doc, errors = load_json(args.json)
    if errors:
        return _result(False, errors=errors)
    _write(args.out, _dump(strip_xddp(doc)))
    return _result(True, out=args.out)


def build_parser():
    parser = argparse.ArgumentParser(description="CRS の JSON の検証・Markdown との相互変換")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("validate", help="JSON を検査する")
    p.add_argument("--json", required=True)
    p.set_defaults(func=cmd_validate)
    p = sub.add_parser("render", help="JSON から Markdown を作る")
    p.add_argument("--json", required=True)
    p.add_argument("--out", required=True)
    p.set_defaults(func=cmd_render)
    p = sub.add_parser("import", help="Markdown から JSON を作る・直す")
    p.add_argument("--md", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--base-json", help="元の JSON（--base-md と一緒に渡す）")
    p.add_argument("--base-md", help="元の JSON の表示を作った時の Markdown の写し")
    p.set_defaults(func=cmd_import)
    p = sub.add_parser("export-usdm", help="公式の usdm-schema の形で書き出す")
    p.add_argument("--json", required=True)
    p.add_argument("--out", required=True)
    p.set_defaults(func=cmd_export_usdm)
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except UsageError as e:
        print(e, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
