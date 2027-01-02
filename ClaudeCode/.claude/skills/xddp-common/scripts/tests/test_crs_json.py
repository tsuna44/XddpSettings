import contextlib
import copy
import hashlib
import io
import json
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import crs_json as mod  # noqa: E402
import crs_open_items  # noqa: E402

CR = "CR-2026-970"
T = mod.Template()
UR, SR, SP = f"{CR}-UR-001", f"{CR}-SR-001-001", f"{CR}-SP-001-001.010"
SP2 = f"{CR}-SP-001-001.020"

HEAD = f"""# 変更要求仕様書

**文書番号：** CRS-{CR}  
**対象CR：** {CR}  
**タイトル：** 見本  
**作成日：** 2027-01-02  
**作成者：** AI  
**版数：** 1.0

---

## 1. 変更概要

| 項目 | 内容 |
|------|------|
| 変更種別 | 機能変更 |
| 変更理由 | 理由 |

---

"""
BODY = f"""## 2. 要求と仕様（USDM）

### ＜機能要求＞

#### {UR} 一覧を絞り込みたい

- **ステータス：** 確定
- **理由：** 探すのに時間がかかるため

##### ＜要求グループ＞

- **分割軸：** 構成分割

###### {SR} 条件を指定して、絞り込む

- **ステータス：** ⚠️ 懸念あり
- **懸念・検討事項：** 件数が多い

**＜仕様グループ＞**

- **{SP}**: 条件を読む
  - **ステータス：** 🔍 要検討
  - **Before：** 全件を返す
  - **After：** 条件に合うものを返す
  - **備考：** 補足
- **{SP2}**: 条件を足す
  - **ステータス：** 確定
  - **Before：** なし
  - **After：** 条件を保存する

---

"""
END = "条件を保存する\n\n---\n\n"
TM_HEAD = """## 3. トレーサビリティマトリクス（TM）

### 3.1 要求〜仕様 対応表

| 要求ID（親） | 要求ID（子） | 仕様ID | 設計 | 実装 | テスト |
|------------|------------|--------|------|------|--------|
"""
ROW1 = f"| {UR} | {SR} | {SP} | ✅ |  |  |\n"
ROW2 = f"| {UR} | {SR} | {SP2} |  |  |  |\n"
TAIL = """
---

## 4. 影響範囲（暫定）

| 対象 | ファイル／モジュール名 | 変更種別 |
|------|----------------------|----------|
| ソース | a.c | 変更 |
| ソース | b.c | 変更 |

---

## 5. 未決事項

| # | 項目 | 内容 | 対応期限 |
|---|------|------|----------|
| Q1 | 上限 | 何件か | 2027-02-01 |
| Q2 | 既定 | 何か | 2027-02-01 |

---

## 6. 気づき・提案メモ

（なし）

---

## 7. 変更履歴

| 版数 | 日付 | 変更者 | 変更内容 |
|------|------|--------|----------|
| 1.0 | 2027-01-02 | AI | 初版作成 |
"""
FULL = HEAD + BODY + TM_HEAD + ROW1 + ROW2 + TAIL


def read(text, **kw):
    r = mod.Reader(text, T, **kw)
    if r.mode is None and "developmentMode" not in r.doc["xddp"]["document"]:
        r.doc["xddp"]["document"]["developmentMode"] = "change"
    return r


def sub(text, *pairs):
    for a, b in pairs:
        assert text.count(a) == 1, (text.count(a), a)
        text = text.replace(a, b)
    return text


def item(doc, ident):
    return mod.elements(doc)[ident][1]


def sections(doc):
    return doc["xddp"]["sections"]


class Base(unittest.TestCase):
    maxDiff = None

    def roundtrip(self, text):
        """Markdown → JSON → Markdown → JSON が一致することを確かめ、JSON を返す。"""
        r = read(text)
        self.assertEqual(r.unreadable, [])
        self.assertEqual(mod.validate(r.doc), [])
        md, errors = mod.readback_errors(r.doc, T)
        self.assertEqual(errors, [])
        again = read(md)
        self.assertEqual(again.doc, r.doc)
        self.assertEqual(sum(r.counts().values()), len(text.split("\n")))
        return r.doc

    def reasons(self, text):
        r = read(text)
        self.assertEqual(sum(r.counts().values()), len(text.split("\n")))
        return [(u["line"], u["reason"]) for u in r.unreadable]

    def assertUnreadable(self, text, line_text, reason):
        line = next(i for i, ln in enumerate(text.split("\n"), 1) if line_text in ln)
        found = self.reasons(text)
        self.assertTrue(any(n == line and reason in why for n, why in found), (line, found))


class RoundTripTest(Base):
    def test_full(self):
        doc = self.roundtrip(FULL)
        self.assertEqual(doc["title"], "見本")
        self.assertEqual(doc["metadata"], {"created": "2027-01-02", "author": "AI"})
        self.assertEqual(doc["xddp"]["document"], {"cr": CR, "revision": "1.0", "developmentMode": "change"})
        sp = item(doc, SP)
        self.assertEqual((sp["specification"], sp["explanation"]), ("条件に合うものを返す", "補足"))
        self.assertEqual(sp["xddp"], {"title": "条件を読む", "status": "needs_review", "before": "全件を返す",
                                      "change": "modify", "trace": {"design": "✅", "implementation": "", "test": ""}})
        self.assertEqual(item(doc, SP2)["xddp"]["change"], "add")
        self.assertEqual(item(doc, SR)["xddp"], {"status": "concern", "concern": "件数が多い"})
        self.assertEqual(sections(doc)["openItems"]["rows"][0],
                         {"no": "Q1", "item": "上限", "content": "何件か", "due": "2027-02-01"})
        self.assertEqual(sections(doc)["notes"], {"textBefore": "（なし）"})
        self.assertNotIn("outOfScope", sections(doc))

    def test_rendered_markdown_is_the_normal_form(self):
        md = mod.render_markdown(read(FULL).doc, T)
        self.assertEqual([ln.rstrip() for ln in md.split("\n")], [ln.rstrip() for ln in FULL.split("\n")])

    def test_one_level(self):
        sp = f"{CR}-SP-001-001.010"
        text = HEAD + f"""## 2. 要求と仕様（USDM）

### ＜機能要求＞

#### {UR} 見たい

- **理由：** 必要なため

**＜仕様＞**

- **{sp}**: 表示する
  - **Before：** なし
  - **After：** 表示する

""" + TM_HEAD + f"| {UR} | — | {sp} | | | |\n" + TAIL
        doc = self.roundtrip(text)
        self.assertEqual(item(doc, UR)["specificationGroups"][0]["specifications"][0]["id"], sp)
        self.assertIn(f"| {UR} |  | {sp} |", mod.render_markdown(doc, T))
        self.assertEqual(read(text).notes, [])

    def test_forced_two_levels_keeps_empty_reason(self):
        doc = self.roundtrip(sub(FULL, ("- **ステータス：** ⚠️ 懸念あり\n- **懸念・検討事項：** 件数が多い\n",
                                        "- **ステータス：** 確定\n- **理由：**\n- **説明：**\n")))
        self.assertEqual((item(doc, SR)["reason"], item(doc, SR)["explanation"]), ("", ""))

    def test_new_development(self):
        text = sub(FULL, ("  - **Before：** 全件を返す\n  - **After：** 条件に合うものを返す\n", "  - **仕様：** 条件に合うものを返す\n"),
                   ("  - **Before：** なし\n  - **After：** 条件を保存する\n", "  - **仕様：** 条件を保存する\n"))
        doc = self.roundtrip(text)
        self.assertEqual(doc["xddp"]["document"]["developmentMode"], "new")
        self.assertNotIn("change", item(doc, SP)["xddp"])
        self.assertIn("  - **仕様：** 条件を保存する", mod.render_markdown(doc, T))

    def test_multi_line_values_and_blank_lines(self):
        text = sub(FULL, ("  - **After：** 条件に合うものを返す\n",
                          "  - **After：** 次を返す\n    - a\n      - b\n\n\n    段落2\n"),
                   ("- **理由：** 探すのに時間がかかるため\n", "- **理由：**\n\n  - 1つ目\n  - 2つ目\n"))
        doc = self.roundtrip(text)
        self.assertEqual(item(doc, SP)["specification"], "次を返す\n- a\n  - b\n\n\n段落2")
        self.assertEqual(item(doc, UR)["reason"], "\n\n- 1つ目\n- 2つ目")

    def test_escaped_pipe_in_cell(self):
        doc = self.roundtrip(sub(FULL, ("| ソース | a.c | 変更 |", r"| ソース | a \| b | 変更 |")))
        self.assertEqual(sections(doc)["impactScope"]["rows"][0]["path"], "a | b")

    def test_dash_only_row_is_data(self):
        doc = self.roundtrip(sub(FULL, ("| ソース | b.c | 変更 |", "| - | - | - |")))
        self.assertEqual(len(sections(doc)["impactScope"]["rows"]), 2)

    def test_text_around_tables_and_paragraphs(self):
        text = sub(FULL, ("## 4. 影響範囲（暫定）\n", "## 4. 影響範囲（暫定）\n\n前の文\n\n前の段落2\n"),
                   ("| ソース | b.c | 変更 |\n", "| ソース | b.c | 変更 |\n\n> 人の注記\n\n続きの文\n"))
        doc = self.roundtrip(text)
        self.assertEqual(sections(doc)["impactScope"]["textBefore"], "前の文\n\n前の段落2")
        self.assertEqual(sections(doc)["impactScope"]["textAfter"], "> 人の注記\n\n続きの文")

    def test_text_in_chapters_2_and_3_and_head(self):
        text = sub(FULL, ("**版数：** 1.0\n", "**版数：** 1.0\n\n先頭の文\n"),
                   ("## 2. 要求と仕様（USDM）\n", "## 2. 要求と仕様（USDM）\n\n2章の文\n"),
                   ("## 3. トレーサビリティマトリクス（TM）\n", "## 3. トレーサビリティマトリクス（TM）\n\n3章の文\n"),
                   (ROW2, ROW2 + "\n> 独自の注記\n"))
        doc = self.roundtrip(text)
        self.assertEqual(doc["xddp"]["document"]["text"], "先頭の文")
        self.assertEqual(sections(doc)["usdm"], {"textBefore": "2章の文"})
        self.assertEqual(sections(doc)["traceability"], {"textBefore": "3章の文", "textAfter": "> 独自の注記"})

    def test_text_under_category_and_groups(self):
        text = sub(FULL, ("### ＜機能要求＞\n", "### ＜機能要求＞\n\nカテゴリの文\n"),
                   ("- **分割軸：** 構成分割\n", "- **分割軸：** 構成分割（画面ごと）\n- **説明：** グループの説明\n"),
                   ("**＜仕様グループ＞**\n", "**＜仕様グループ＞**\n\n仕様グループの文\n"),
                   (END, END[:-6] + "\n---\n\n### ＜非機能要求＞\n\n該当なし\n\n"))
        doc = self.roundtrip(text)
        self.assertEqual(doc["categories"][0]["xddp"], {"text": "カテゴリの文"})
        group = item(doc, UR)["requirementGroups"][0]
        self.assertEqual(group["xddp"], {"divisionAxis": "構成分割", "divisionAxisNote": "画面ごと",
                                         "text": "- **説明：** グループの説明"})
        self.assertEqual(item(doc, SR)["specificationGroups"][0]["xddp"], {"text": "仕様グループの文"})
        self.assertEqual(doc["categories"][1], {"name": "＜非機能要求＞", "requirements": [], "xddp": {"text": "該当なし"}})

    def test_text_after_rule_does_not_go_back_to_previous_ur_group(self):
        text = sub(FULL, (END, END[:-6] + f"\n\n#### {CR}-UR-002 次\n\n- **理由：** x\n\n---\n\n最後の文\n\n"))
        doc = self.roundtrip(text)
        self.assertEqual(doc["categories"][0]["xddp"], {"text": "最後の文"})

    def test_quote_and_text_in_elements(self):
        text = sub(FULL, ("- **理由：** 探すのに時間がかかるため\n", "- **理由：** 探すのに時間がかかるため\n\n> URの注記\n\n文\n"),
                   ("  - **備考：** 補足\n", "  - **備考：** 補足\n\n  > SPの注記\n  - 箇条書き\n    - 入れ子\n"))
        doc = self.roundtrip(text)
        self.assertEqual(item(doc, UR)["xddp"]["text"], "> URの注記\n\n文")
        self.assertEqual(item(doc, SP)["xddp"]["text"], "> SPの注記\n- 箇条書き\n  - 入れ子")
        self.assertEqual(item(doc, SP)["explanation"], "補足")

    def test_template_quotes_are_ignored_with_and_without_cr(self):
        quote = next(q for q in sorted(T.quotes) if "{CR番号}" in q and "ユーザ要求：" in q)
        for line in (quote, quote.replace("{CR番号}", CR)):
            text = sub(FULL, ("## 2. 要求と仕様（USDM）\n", f"## 2. 要求と仕様（USDM）\n\n{line}\n"))
            self.assertNotIn("usdm", sections(self.roundtrip(text)))
            self.assertEqual([i["text"] for i in read(text).ignored], [line])

    def test_partly_changed_quote_is_kept_whole(self):
        quote = "> スペックアウト完了後に更新する"
        self.assertIn(quote, T.quotes)
        doc = self.roundtrip(sub(FULL, ("## 4. 影響範囲（暫定）\n", f"## 4. 影響範囲（暫定）\n\n{quote}\n> 人の追記\n")))
        self.assertEqual(sections(doc)["impactScope"]["textBefore"], f"{quote}\n> 人の追記")

    def test_missing_chapter_missing_table_and_empty_table(self):
        row = "| Q1 | 上限 | 何件か | 2027-02-01 |\n| Q2 | 既定 | 何か | 2027-02-01 |\n"
        doc = self.roundtrip(sub(FULL, (row, ""), ("（なし）\n", "")))
        self.assertEqual(sections(doc)["openItems"], {"rows": []})
        self.assertEqual(sections(doc)["notes"], {})
        self.assertNotIn("references", sections(doc))

    def test_no_sp(self):
        text = HEAD + "## 2. 要求と仕様（USDM）\n\n### ＜機能要求＞\n\n" + TM_HEAD + TAIL
        self.assertEqual(self.roundtrip(text)["xddp"]["document"]["developmentMode"], "change")

    def test_trace_sentence(self):
        doc = self.roundtrip(sub(FULL, (ROW1, ROW1.replace("✅", "⬜（対象外。他の SP で扱う）"))))
        self.assertEqual(item(doc, SP)["xddp"]["trace"]["design"], "⬜（対象外。他の SP で扱う）")

    def test_fenced_block(self):
        block = "```\n| a | b |\n# x\n---\n> y\n```"
        doc = self.roundtrip(sub(FULL, ("（なし）\n", block + "\n")))
        self.assertEqual(sections(doc)["notes"]["textBefore"], block)

    def test_indented_rule_between_chapters(self):
        doc = self.roundtrip(sub(FULL, ("（なし）\n\n---\n", "（なし）\n\n  ---\n")))
        self.assertEqual(sections(doc)["notes"], {"textBefore": "（なし）"})

    def test_changed_heading_is_reported(self):
        r = read(sub(FULL, ("## 2. 要求と仕様（USDM）", "## 2. USDM 要求仕様")))
        self.assertEqual([(i["text"], "見出し" in i["reason"]) for i in r.ignored], [("## 2. USDM 要求仕様", True)])


class UnreadableTest(Base):
    def test_tables(self):
        for old, new, mark, reason in (
                ("| ソース | a.c | 変更 |", "| ソース | a.c | 変更", "a.c", "| がありません"),
                ("| ソース | a.c | 変更 |", "| ソース | a | b | 変更 |", "a | b", "列の数"),
                ("| ソース | b.c | 変更 |\n", "| ソース | b.c | 変更 |\n\n| x |\n|---|\n", "| x |", "2つ以上"),
                ("| 対象 | ファイル／モジュール名 | 変更種別 |", "| 対象 | 別 | 変更種別 |", "| 別 |", "列がテンプレートと違います"),
                ("|---|------|------|----------|\n| Q1", "| Q1", "| 項目 | 内容 | 対応期限", "区切り行")):
            with self.subTest(reason):
                self.assertUnreadable(sub(FULL, (old, new)), mark, reason)

    def test_chapters_and_headings(self):
        for new, mark, reason in (
                ("## 8. 別の章\n\n文\n", "## 8.", "テンプレートに無い章"),
                ("## 5. 未決事項\n\n2つ目の章\n", "2つ目の章", "同じ章が2つ"),
                ("### 補足\n", "### 補足", "無い見出し")):
            with self.subTest(reason):
                self.assertUnreadable(FULL + "\n" + new, mark, reason)
        self.assertTrue(self.reasons(HEAD + TM_HEAD + TAIL))

    def test_usdm(self):
        after = "  - **After：** 条件に合うものを返す\n"
        for old, new, mark, reason in (
                ("  - **備考：** 補足\n", "  - **確定の根拠：** 回答\n", "確定の根拠", "無い項目名"),
                ("  - **備考：** 補足\n", "  - **備考：** 補足\n  - **備考：** 2つ目\n", "2つ目", "2回あります"),
                (after, after + "    - **理由：** 中\n", "中", "入れ子の中"),
                (after, after + "    - **分割軸：** 構成分割\n", "    - **分割軸", "分割軸"),
                (after, after + "    ---\n", "    ---", "水平線"),
                ("🔍 要検討", "検討中", "検討中", "ステータス"),
                ("- **分割軸：** 構成分割", "- **分割軸：** 機能分割", "機能分割", "分割軸"),
                ("### ＜機能要求＞", "### 機能要求", "### 機能要求", "2章の決まりに無い見出し"),
                ("##### ＜要求グループ＞", "##### 要求グループ", "##### 要求グループ", "＜＞"),
                ("##### ＜要求グループ＞\n\n- **分割軸：** 構成分割\n", "", f"###### {SR}", "要求グループ"),
                ("**＜仕様グループ＞**\n", "", f"- **{SP}**", "仕様グループ"),
                ("**＜仕様グループ＞**\n", "**＜空＞**\n\n**＜仕様グループ＞**\n", "＜空＞", "SP がありません"),
                (f"###### {SR} 条件を指定して、絞り込む\n\n- **ステータス：** ⚠️ 懸念あり\n- **懸念・検討事項：** 件数が多い\n", "",
                 f"- **{SP}**", "上に SR がありません"),
                (f"###### {SR}", "###### メモ", "###### メモ", "無い見出し"),
                (f"- **{SP2}**: 条件を足す", "- **SP-001-001.020**: 条件を足す", "- **SP-001", "CR プレフィクス"),
                (f"#### {UR} ", "#### ", "#### 一覧", "UR の ID がありません"),
                ("  - **After：** 条件を保存する\n", "  - **仕様：** 保存\n", "保存", "混ざって")):
            with self.subTest(new=new, reason=reason):
                self.assertUnreadable(sub(FULL, (old, new)), mark, reason)

    def test_head(self):
        for old, new, mark, reason in ((f"CRS-{CR}", "CRS-別", "CRS-別", "文書番号"),
                                       ("**版数：** 1.0", "**版数：** 1.0\n**版数：** 1.1", "1.1", "2回")):
            self.assertUnreadable(sub(FULL, (old, new)), mark, reason)


class TmTest(Base):
    def test_body_only_row_is_added(self):
        text = sub(FULL, (ROW2, ""))
        self.assertIn(SP2, read(text).notes[0])
        self.assertIn(SP2 + " |", mod.render_markdown(self.roundtrip(text), T))

    def test_table_only_sp_becomes_tbd_and_open_item(self):
        new = f"{CR}-SP-001-001.030"
        text = sub(FULL, (ROW2, ROW2 + f"| {UR} | {SR} | {new} | ✅ | | |\n"))
        doc = self.roundtrip(text)
        sp = item(doc, new)
        self.assertEqual((sp["specification"], sp["xddp"]), ("TBD", {
            "title": "TBD", "status": "undecided", "concern": mod.TBD_CONCERN,
            "trace": {"design": "✅", "implementation": "", "test": ""}}))
        self.assertEqual(item(doc, SR)["specificationGroups"][-1]["name"], "＜TBD＞")
        self.assertIn("消し忘れ", read(text).notes[0])
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / f"CRS-{CR}.md"
            p.write_text(mod.render_markdown(doc, T), encoding="utf-8")
            self.assertIn(new, json.dumps(crs_open_items.collect(str(p)), ensure_ascii=False, default=str))

    def test_table_only_sp_under_ur(self):
        ur2, sp = f"{CR}-UR-002", f"{CR}-SP-002-001.010"
        text = sub(FULL, (END, END[:-6] + f"\n\n#### {ur2} 次\n\n- **理由：** x\n\n"), (ROW2, ROW2 + f"| {ur2} |  | {sp} | | | |\n"))
        self.assertEqual(item(self.roundtrip(text), ur2)["specificationGroups"][0]["specifications"][0]["id"], sp)

    def test_bad_rows(self):
        for row, reason in ((f"| {UR} | {CR}-SR-001-009 | {CR}-SP-001-009.010 | | | |\n", "本文にありません"),
                            (f"| {UR} | {SR} | {CR}-SP-002-001.010 | | | |\n", "番号が親"),
                            (ROW1.replace("✅", "⬜"), "2つ以上"),
                            (f"| {UR} | {SR} | {{仕様ID}} | | | |\n", "SP の ID ではありません")):
            with self.subTest(reason):
                found = self.reasons(sub(FULL, (ROW2, ROW2 + row)))
                self.assertTrue(any(reason in r for _, r in found), found)

    def test_parent_in_body_wins(self):
        r = read(sub(FULL, (ROW1, ROW1.replace(SR, f"{CR}-SR-001-002"))))
        self.assertEqual(r.unreadable, [])
        self.assertIn("本文を使います", r.notes[0])


class ValidateTest(Base):
    def setUp(self):
        self.doc = read(FULL).doc

    def messages(self, change):
        doc = copy.deepcopy(self.doc)
        change(doc)
        return [f"{e['path']} [{e['id']}] {e['message']}" for e in mod.validate(doc)]

    def test_one_change_at_a_time(self):
        def sp(d):
            return item(d, SP)
        cases = {
            "unknown key": (lambda d: d.update(x=1), "スキーマに無いキー"),
            "version": (lambda d: d.update(version="1.0.0"), "1.1.0"),
            "no title": (lambda d: d.pop("title"), "title がありません"),
            "title newline": (lambda d: d.update(title="a\nb"), "改行"),
            "no category": (lambda d: d.update(categories=[]), "1 件以上"),
            "group name": (lambda d: item(d, UR)["requirementGroups"][0].update(name="グループ名"), "形が合いません"),
            "empty group": (lambda d: item(d, SR)["specificationGroups"][0].update(specifications=[]), "1 件以上"),
            "type": (lambda d: sp(d).update(specification=1), "型が string"),
            "no reason": (lambda d: item(d, UR).pop("reason"), "reason がありません"),
            "status": (lambda d: sp(d)["xddp"].update(status="確定"), "使える値"),
            "xddp key": (lambda d: sp(d)["xddp"].update(memo="a"), "スキーマに無いキー"),
            "xddp on UR": (lambda d: item(d, UR)["xddp"].update(title="a"), "スキーマに無いキー"),
            "trace type": (lambda d: sp(d)["xddp"]["trace"].update(design=True), "型が string"),
            "no sp xddp": (lambda d: sp(d).pop("xddp"), "xddp がありません"),
            "no root xddp": (lambda d: d.pop("xddp"), "xddp がありません"),
            "axis": (lambda d: item(d, UR)["requirementGroups"][0]["xddp"].update(divisionAxis="x"), "使える値"),
            "row key": (lambda d: sections(d)["openItems"]["rows"][0].pop("due"), "due がありません"),
            "cell newline": (lambda d: sections(d)["openItems"]["rows"][0].update(due="a\n"), "形が合いません"),
            "usdm rows": (lambda d: sections(d).update(usdm={"rows": []}), "スキーマに無いキー"),
            "duplicate": (lambda d: item(d, SP2).update(id=SP), "重複"),
            "cr prefix": (lambda d: sp(d).update(id="SP-001-001.010"), "CR プレフィクス"),
            "parent number": (lambda d: sp(d).update(id=f"{CR}-SP-001-002.010"), "親"),
            "sr number": (lambda d: item(d, SR).update(id=f"{CR}-SR-002-001"), "親"),
            "sp format": (lambda d: sp(d).update(id=f"{CR}-SP-001-001"), "形ではありません"),
            "new before": (lambda d: d["xddp"]["document"].update(developmentMode="new"), "新規開発"),
        }
        self.assertEqual(self.messages(lambda d: None), [])
        for name, (change, expected) in cases.items():
            with self.subTest(name):
                found = self.messages(change)
                self.assertTrue(any(expected in m for m in found), found)

    def test_error_has_place_and_id(self):
        error = mod.validate({**self.doc, "categories": self._broken()})[0]
        self.assertEqual(error["id"], SP)
        self.assertTrue(error["path"].endswith("specifications[0].xddp.status"), error["path"])

    def _broken(self):
        doc = copy.deepcopy(self.doc)
        item(doc, SP)["xddp"]["status"] = "x"
        return doc["categories"]

    def test_unknown_schema_keyword_fails(self):
        for bad in ({"oneOf": []}, {"properties": {"a": {"maximum": 1}}}, {"items": {"format": "date"}},
                    {"definitions": {"A": {"minProperties": 1}}}, {"type": "number"}, {"additionalProperties": {}}):
            with self.subTest(bad), self.assertRaises(ValueError):
                mod.check_schema(bad)

    def test_official_schema_is_unchanged(self):
        self.assertEqual(hashlib.sha256(mod.OFFICIAL_SCHEMA.read_bytes()).hexdigest(),
                         "1b36daff72118cef96d4f211a0288b45f71a6dd503ac27b64a6382440eeebc53")


class CliBase(Base):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = mod.main([str(a) for a in args])
        return code, json.loads(out.getvalue()) if out.getvalue() else err.getvalue()

    def file(self, name, content):
        p = self.dir / name
        p.write_text(content if isinstance(content, str) else json.dumps(content, ensure_ascii=False), encoding="utf-8")
        return p


class CliTest(CliBase):
    def imported(self, text):
        return self.run_cli("import", "--md", self.file("in.md", text), "--out", self.dir / "out.json")

    def test_import_render_export(self):
        code, result = self.imported(FULL)
        self.assertEqual((code, result["ok"], result["unreadable"]), (0, True, []))
        self.assertEqual(self.run_cli("validate", "--json", self.dir / "out.json")[0], 0)
        self.assertEqual(self.run_cli("render", "--json", self.dir / "out.json", "--out", self.dir / "o.md")[0], 0)
        self.assertEqual(self.run_cli("export-usdm", "--json", self.dir / "out.json", "--out", self.dir / "u.json")[0], 0)
        usdm = json.loads((self.dir / "u.json").read_text(encoding="utf-8"))
        self.assertNotIn('"xddp"', json.dumps(usdm))
        schema = mod.load_schema(mod.OFFICIAL_SCHEMA)
        self.assertEqual(mod.schema_errors(usdm, schema, schema), [])

    def test_import_failure_writes_nothing(self):
        code, result = self.imported(FULL + "\n## 9. 別\n")
        self.assertEqual((code, len(result["unreadable"])), (1, 1))
        code, result = self.imported(FULL.replace(SP, f"{CR}-SP-001-009.010"))
        self.assertEqual(code, 1)
        self.assertEqual(result["errors"][0]["id"], f"{CR}-SP-001-009.010")
        self.assertIn(f"{CR}-SP-001-009.010", FULL.replace(SP, f"{CR}-SP-001-009.010").split("\n")[result["errors"][0]["line"] - 1])
        self.assertFalse((self.dir / "out.json").exists())

    def test_render_refuses_text_that_does_not_come_back(self):
        for value in ("a\n- **理由：** b", "a ", f"a\n- **{CR}-SP-001-001.090**: x"):
            with self.subTest(value):
                doc = read(FULL).doc
                item(doc, SP)["specification"] = value
                code, result = self.run_cli("render", "--json", self.file("a.json", doc), "--out", self.dir / "o.md")
                self.assertEqual(code, 1)
                self.assertTrue(result["errors"])
                self.assertFalse((self.dir / "o.md").exists())

    def test_broken_json(self):
        for text in ("{", '{"version": "1.1.0", "version": "1.1.0"}', "[]"):
            code, result = self.run_cli("validate", "--json", self.file("a.json", text))
            self.assertEqual((code, bool(result["errors"])), (1, True))

    def test_usage_errors(self):
        self.assertEqual(self.run_cli("validate", "--json", self.dir / "none.json")[0], 2)
        md = self.file("in.md", FULL)
        self.assertEqual(self.run_cli("import", "--md", md, "--out", self.dir / "o", "--base-md", md)[0], 2)
        with unittest.mock.patch.object(mod, "TEMPLATE", self.dir / "none.md"):
            code, message = self.imported(FULL)
        self.assertEqual((code, "setup.sh" in message), (2, True))


class MergeTest(CliBase):
    """写し（FULL の表示）と元の JSON からの取り込み。"""

    def merge(self, md_pairs=(), change=None, base=FULL):
        ours = read(base).doc
        md = mod.render_markdown(ours, T)
        ours = copy.deepcopy(ours)
        if change:
            change(ours)
        code, result = self.run_cli(
            "import", "--md", self.file("now.md", sub(md, *md_pairs)), "--base-md", self.file("base.md", md),
            "--base-json", self.file("ours.json", ours), "--out", self.dir / "merged.json")
        out = self.dir / "merged.json"
        return code, result, json.loads(out.read_text(encoding="utf-8")) if out.exists() else None

    def conflict_units(self, *args, **kw):
        code, result, doc = self.merge(*args, **kw)
        self.assertEqual((code, doc), (1, None), result)
        return [c["unit"] for c in result["conflicts"]]

    def test_no_change(self):
        base = sub(FULL, ("## 2. 要求と仕様（USDM）\n", "## 2. 要求と仕様（USDM）\n\n2章の文\n"))
        code, result, doc = self.merge(base=base)
        self.assertEqual((code, result["changes"]), (0, {"changed": [], "added": [], "removed": []}))
        self.assertEqual(json.dumps(doc), json.dumps(read(base).doc))      # キーの順も変えない

    def test_each_unit(self):
        """単位ごとに、Markdown だけ・JSON だけ・両方の変更。"""
        def setter(get, key):
            return lambda value: lambda d: get(d).__setitem__(key, value)
        cases = [
            ("条件に合うものを返す", f"{SP}.specification", setter(lambda d: item(d, SP), "specification")),
            (": 条件を読む", f"{SP}.xddp.title", lambda v: lambda d: item(d, SP)["xddp"].__setitem__("title", v[2:])),
            ("探すのに時間がかかるため", f"{UR}.reason", setter(lambda d: item(d, UR), "reason")),
            ("件数が多い", f"{SR}.xddp.concern", setter(lambda d: item(d, SR)["xddp"], "concern")),
            ("✅", f"{SP}.xddp.trace.design", setter(lambda d: item(d, SP)["xddp"]["trace"], "design")),
            ("見本", "文書.タイトル", setter(lambda d: d, "title")),
            ("2027-01-02  ", "文書.作成日", lambda v: lambda d: d["metadata"].__setitem__("created", v.strip())),
            ("（なし）", "notes.textBefore", setter(lambda d: sections(d)["notes"], "textBefore")),
            ("何件か", "openItems.Q1", setter(lambda d: sections(d)["openItems"]["rows"][0], "content")),
            ("機能変更", "overview.変更種別", setter(lambda d: sections(d)["overview"]["rows"][0], "content")),
            ("a.c", "impactScope.表", setter(lambda d: sections(d)["impactScope"]["rows"][0], "path")),
            ("初版作成", "history.表", setter(lambda d: sections(d)["history"]["rows"][0], "change")),
            ("＜仕様グループ＞", "2章の組み立て",
             setter(lambda d: item(d, SR)["specificationGroups"][0], "name")),
        ]
        for old, unit, make in cases:
            tail = "＞" if old.endswith("＞") else "  " if old.endswith("  ") else ""
            stem = old[:len(old) - len(tail)]
            a, b = f"{stem}A{tail}", f"{stem}B{tail}"
            with self.subTest(unit):
                want = read(FULL).doc
                make(a)(want)
                code, result, doc = self.merge([(old, a)])
                self.assertEqual((code, [c["unit"] for c in result["changes"]["changed"]]), (0, [unit]), result)
                self.assertEqual(doc, want)
                code, result, doc = self.merge(change=make(a))
                self.assertEqual((code, result["changes"]["changed"], doc), (0, [], want))
                (self.dir / "merged.json").unlink()
                self.assertEqual(self.conflict_units([(old, b)], make(a)), [unit])
                self.assertEqual(self.merge([(old, a)], make(a))[0], 0)      # 同じ変更なら衝突しない
                (self.dir / "merged.json").unlink()

    def test_information_not_in_markdown_is_kept(self):
        def change(d):
            item(d, SP)["xddp"]["change"] = "remove"
            item(d, UR)["keywords"] = ["検索"]
            d["metadata"]["modified"] = "2027-01-03"
        _, _, doc = self.merge([("条件に合うものを返す", "何も返さない"), ("一覧を絞り込みたい", "一覧を探したい")], change)
        self.assertEqual((item(doc, SP)["xddp"]["change"], item(doc, SP)["specification"]), ("remove", "何も返さない"))
        self.assertEqual((item(doc, UR)["keywords"], item(doc, UR)["requirement"]), (["検索"], "一覧を探したい"))
        self.assertEqual(doc["metadata"]["modified"], "2027-01-03")

    def test_field_removed_and_added(self):
        _, _, doc = self.merge([("  - **備考：** 補足\n", "  - **理由：** 速い\n")])
        self.assertNotIn("explanation", item(doc, SP))
        self.assertEqual(item(doc, SP)["reason"], "速い")

    def test_add_sp(self):
        new = f"{CR}-SP-001-001.015"
        code, result, doc = self.merge([(f"- **{SP2}**", f"- **{new}**: 間\n  - **Before：** なし\n  - **After：** x\n- **{SP2}**")],
                                       lambda d: item(d, SP)["xddp"].update(change="remove"))
        self.assertEqual((code, result["changes"]["added"]), (0, [new]))
        sps = item(doc, SR)["specificationGroups"][0]["specifications"]
        self.assertEqual([s["id"] for s in sps], [SP, new, SP2])
        self.assertEqual([s["xddp"]["change"] for s in sps], ["remove", "add", "add"])

    SP2_BODY = f"- **{SP2}**: 条件を足す\n  - **ステータス：** 確定\n  - **Before：** なし\n  - **After：** 条件を保存する\n"

    def test_remove_sp_does_not_come_back_as_tbd(self):
        for pairs in ([(self.SP2_BODY, "")], [(self.SP2_BODY, ""), (ROW2, "")]):
            code, result, doc = self.merge(pairs)
            self.assertEqual((code, result["changes"]["removed"]), (0, [SP2]))
            self.assertNotIn(SP2, mod.elements(doc))

    def test_remove_on_one_side_and_change_on_the_other(self):
        units = self.conflict_units([(self.SP2_BODY, "")], lambda d: item(d, SP2).update(specification="別"))
        self.assertEqual(units, [SP2])

        def drop(d):
            item(d, SR)["specificationGroups"][0]["specifications"].pop()
        self.assertEqual(self.conflict_units([("条件を保存する", "別")], drop), [SP2])

    def test_json_only_addition_is_kept(self):
        new = f"{CR}-SP-001-001.030"

        def add(d):
            item(d, SR)["specificationGroups"][0]["specifications"].append(
                {"id": new, "specification": "x", "xddp": {"title": "t", "change": "modify"}})
        code, _, doc = self.merge([("条件を保存する", "別")], add)
        self.assertEqual((code, item(doc, new)["specification"], item(doc, SP2)["specification"]), (0, "x", "別"))

    def test_reorder_and_move(self):
        code, result, doc = self.merge([(self.SP2_BODY, ""), (f"- **{SP}**: 条件を読む", self.SP2_BODY + f"- **{SP}**: 条件を読む")])
        self.assertEqual((code, [c["unit"] for c in result["changes"]["changed"]]), (0, ["2章の組み立て"]))
        self.assertEqual([s["id"] for s in item(doc, SR)["specificationGroups"][0]["specifications"]], [SP2, SP])

    def test_rows(self):
        q1, q2 = "| Q1 | 上限 | 何件か | 2027-02-01 |\n", "| Q2 | 既定 | 何か | 2027-02-01 |\n"
        q3 = {"no": "Q3", "item": "a", "content": "b", "due": "c"}

        def rows(doc):
            return [r["no"] for r in sections(doc)["openItems"]["rows"]]

        def add(d):
            sections(d)["openItems"]["rows"].append(q3)
        _, _, doc = self.merge([(q1, "")], add)
        self.assertEqual(rows(doc), ["Q2", "Q3"])
        _, _, doc = self.merge([(q2, q2 + "| Q4 | a | b | c |\n")], add)
        self.assertEqual(rows(doc), ["Q1", "Q2", "Q3", "Q4"])
        _, _, doc = self.merge([(q1 + q2, q2 + q1)])
        self.assertEqual(rows(doc), ["Q2", "Q1"])
        (self.dir / "merged.json").unlink()
        self.assertEqual(self.conflict_units([(q1 + q2, q2 + q1)], add), ["openItems.行の並び"])

        def edit(d):
            sections(d)["openItems"]["rows"][0]["content"] = "別"
        self.assertEqual(self.conflict_units([(q1, "")], edit), ["openItems.Q1"])
        # 番号が重複すれば、表全体を1つの単位にする
        self.assertEqual(self.conflict_units([("| Q2 |", "| Q1 |")], edit), ["openItems.表"])

    def test_chapter_removed(self):
        _, _, doc = self.merge([("\n---\n\n## 6. 気づき・提案メモ\n\n（なし）\n", "")])
        self.assertNotIn("notes", sections(doc))

    def test_mode_is_kept_when_there_is_no_sp(self):
        empty = HEAD + "## 2. 要求と仕様（USDM）\n\n### ＜機能要求＞\n\n" + TM_HEAD + TAIL
        _, _, doc = self.merge([("見本", "別")], lambda d: d["xddp"]["document"].update(developmentMode="new"), base=empty)
        self.assertEqual(doc["xddp"]["document"]["developmentMode"], "new")

    def test_unreadable_snapshot(self):
        ours = self.file("ours.json", read(FULL).doc)
        code, result = self.run_cli("import", "--md", self.file("a.md", FULL), "--base-json", ours,
                                    "--base-md", self.file("b.md", FULL + "\n## 9. 別\n"), "--out", self.dir / "o.json")
        self.assertEqual((code, "写し" in result["message"]), (1, True))


if __name__ == "__main__":
    unittest.main()
