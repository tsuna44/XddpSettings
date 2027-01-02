import itertools
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import crs_model as mod  # noqa: E402
from crs_model import parse_crs_md  # noqa: E402

CRS_NO_CATEGORY = """# 変更要求仕様書

## 2. 要求と仕様（USDM）

#### CR-2026-970-UR-001 カテゴリなしのUR

##### ＜要求グループ＞

###### CR-2026-970-SR-001-001 通常のSR

**＜仕様グループ＞**

- **CR-2026-970-SP-001-001.001**: 通常のSP

## 3. トレーサビリティマトリクス（TM）
"""

CRS_MULTI_CATEGORY = """# 変更要求仕様書

## 2. 要求と仕様（USDM）

### ＜機能要求＞

#### CR-2026-970-UR-001 機能要求のUR1

##### ＜要求グループ＞

###### CR-2026-970-SR-001-001 SR1

**＜仕様グループ＞**

- **CR-2026-970-SP-001-001.001**: SP1

#### CR-2026-970-UR-002 機能要求のUR2

##### ＜要求グループ＞

###### CR-2026-970-SR-002-001 SR2

**＜仕様グループ＞**

- **CR-2026-970-SP-002-001.001**: SP2

### ＜非機能要求＞

#### CR-2026-970-UR-003 非機能要求のUR1

##### ＜要求グループ＞

###### CR-2026-970-SR-003-001 SR3

**＜仕様グループ＞**

- **CR-2026-970-SP-003-001.001**: SP3

## 3. トレーサビリティマトリクス（TM）
"""

CRS_REQ_GROUP_AXIS = """# 変更要求仕様書

## 2. 要求と仕様（USDM）

### ＜機能要求＞

#### CR-2026-970-UR-001 通常のUR

##### ＜画面別＞

- **分割軸：** 画面

###### CR-2026-970-SR-001-001 SR1

**＜仕様グループ＞**

- **CR-2026-970-SP-001-001.001**: SP1

###### CR-2026-970-SR-001-002 SR2

**＜仕様グループ＞**

- **CR-2026-970-SP-001-002.001**: SP2

## 3. トレーサビリティマトリクス（TM）
"""

CRS_SPEC_GROUP = """# 変更要求仕様書

## 2. 要求と仕様（USDM）

### ＜機能要求＞

#### CR-2026-970-UR-001 通常のUR

##### ＜要求グループ＞

###### CR-2026-970-SR-001-001 通常のSR

**＜仕様グループA＞**

- **CR-2026-970-SP-001-001.001**: SP1

**＜仕様グループB＞**

- **CR-2026-970-SP-001-001.002**: SP2

## 3. トレーサビリティマトリクス（TM）
"""

CRS_ONE_LAYER = """# 変更要求仕様書

## 2. 要求と仕様（USDM）

### ＜機能要求＞

#### CR-2026-970-UR-001 1階層パターンのUR

**＜仕様グループ＞**

- **CR-2026-970-SP-001-001.001**: 1階層パターンのSP

## 3. トレーサビリティマトリクス（TM）
"""

CRS_KENEN = """# 変更要求仕様書

## 2. 要求と仕様（USDM）

### ＜機能要求＞

#### CR-2026-970-UR-001 懸念ありのUR

- **懸念・検討事項：** UR懸念事項

##### ＜要求グループ＞

###### CR-2026-970-SR-001-001 懸念ありのSR

- **懸念・検討事項：** SR懸念事項

**＜仕様グループ＞**

- **CR-2026-970-SP-001-001.001**: 通常のSP

## 3. トレーサビリティマトリクス（TM）
"""


class CrsModelTestCase(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.root = Path(self.tmpdir.name)

    def tearDown(self):
        self.tmpdir.cleanup()

    def _write(self, text, name="CRS-CR-2026-970.md"):
        md_path = self.root / name
        md_path.write_text(text, encoding="utf-8")
        return str(md_path)

    def test_ur_without_category_raises_fail_loud(self):
        md_path = self._write(CRS_NO_CATEGORY)
        with self.assertRaises(ValueError) as ctx:
            parse_crs_md(md_path)
        self.assertIn("CR-2026-970-UR-001", str(ctx.exception))

    def test_categories_nest_urs_correctly(self):
        md_path = self._write(CRS_MULTI_CATEGORY)
        data = parse_crs_md(md_path)
        self.assertEqual(len(data["categories"]), 2)

        cat1, cat2 = data["categories"]
        self.assertEqual(cat1.name, "機能要求")
        self.assertEqual([ur.ur_id for ur in cat1.ur_list],
                          ["CR-2026-970-UR-001", "CR-2026-970-UR-002"])

        self.assertEqual(cat2.name, "非機能要求")
        self.assertEqual([ur.ur_id for ur in cat2.ur_list], ["CR-2026-970-UR-003"])

        # 後方互換フラットリストは全カテゴリを跨いで全 UR を保持する
        self.assertEqual([ur.ur_id for ur in data["urs"]],
                          ["CR-2026-970-UR-001", "CR-2026-970-UR-002", "CR-2026-970-UR-003"])

    def test_sr_req_group_and_axis_are_captured(self):
        md_path = self._write(CRS_REQ_GROUP_AXIS)
        data = parse_crs_md(md_path)
        ur = data["urs"][0]
        self.assertEqual(len(ur.sr_list), 2)
        for sr in ur.sr_list:
            self.assertEqual(sr.req_group, "画面別")
            self.assertEqual(sr.axis, "画面")

    def test_sp_spec_group_is_captured(self):
        md_path = self._write(CRS_SPEC_GROUP)
        data = parse_crs_md(md_path)
        sr = data["urs"][0].sr_list[0]
        self.assertEqual(len(sr.sp_list), 2)
        self.assertEqual(sr.sp_list[0].spec_group, "仕様グループA")
        self.assertEqual(sr.sp_list[1].spec_group, "仕様グループB")

    def test_direct_sp_list_holds_one_layer_pattern_sps(self):
        md_path = self._write(CRS_ONE_LAYER)
        data = parse_crs_md(md_path)
        ur = data["urs"][0]
        self.assertEqual(len(ur.sr_list), 0)
        self.assertEqual(len(ur.direct_sp_list), 1)
        sp = ur.direct_sp_list[0]
        self.assertEqual(sp.sp_id, "CR-2026-970-SP-001-001.001")
        self.assertEqual(sp.spec_group, "仕様グループ")

    def test_ur_and_sr_kenen_are_captured(self):
        md_path = self._write(CRS_KENEN)
        data = parse_crs_md(md_path)
        ur = data["urs"][0]
        self.assertEqual(ur.kenen, "UR懸念事項")
        sr = ur.sr_list[0]
        self.assertEqual(sr.kenen, "SR懸念事項")



def doc_text(*body, head="## 2. 要求と仕様（USDM）", category="### ＜機能要求＞"):
    return "\n\n".join(["# 変更要求仕様書", head, category, *body, "## 3. トレーサビリティマトリクス（TM）", ""])


UR1 = "#### CR-T-UR-001 一つめ\n\n- **理由：** r1"
SR1 = "###### CR-T-SR-001-001 下位1\n\n- **理由：** s1"
SR2 = "###### CR-T-SR-001-002 下位2\n\n- **理由：** s2"
SP1 = "- **CR-T-SP-001-001.010**: a\n  - **After：** x1"
SP2 = "- **CR-T-SP-001-002.010**: b\n  - **After：** x2"
GROUP = "##### ＜グループ＞\n\n- **分割軸：** 構成分割"
SPEC = "**＜仕様＞**"
FULL = (UR1, GROUP, SR1, SPEC, SP1, SR2, SPEC, SP2)

# 書き方が崩れているが、親の無い要素は無い CRS
BROKEN = {
    "タイトルの無い SR": doc_text(UR1, GROUP, SR1, SPEC, SP1, "###### CR-T-SR-001-002", SPEC, SP2),
    "空白2つの見出し": doc_text(UR1.replace("#### ", "####  "), GROUP, SR1.replace("###### ", "######  "), SPEC, SP1),
    "タイトルの無い UR": doc_text("#### CR-T-UR-001", SR1, SPEC, SP1),
    "2章の外の項目": doc_text(*FULL) + "\n#### CR-T-UR-009 外\n\n- **CR-T-SP-009-001.010**: 外\n",
    "1階層": doc_text(UR1, SPEC, SP1),
    "重複した ID": doc_text(*FULL, SP1),
}


def read(text):
    return mod.read_usdm(text.split("\n"))


class ReadUsdmTestCase(unittest.TestCase):
    def test_sr_without_title_keeps_its_sps(self):
        doc = read(BROKEN["タイトルの無い SR"])
        self.assertEqual([(s.sr_id, s.title, [x.sp_id for x in s.sp_list]) for s in doc.srs],
                         [("CR-T-SR-001-001", "下位1", ["CR-T-SP-001-001.010"]),
                          ("CR-T-SR-001-002", "", ["CR-T-SP-001-002.010"])])
        self.assertEqual(doc.orphans, [])

    def test_headings_with_two_spaces_or_no_title(self):
        doc = read(BROKEN["空白2つの見出し"])
        self.assertEqual([(u.ur_id, u.title) for u in doc.urs], [("CR-T-UR-001", "一つめ")])
        self.assertEqual([(s.sr_id, s.title) for s in doc.srs], [("CR-T-SR-001-001", "下位1")])
        self.assertEqual([(u.ur_id, u.title) for u in read(BROKEN["タイトルの無い UR"]).urs], [("CR-T-UR-001", "")])

    def test_items_before_first_ur_are_listed_and_orphans(self):
        doc = read(doc_text(SPEC, "- **CR-T-SP-002-001.010**: 早い", "###### CR-T-SR-003-001 早い", UR1))
        self.assertEqual([s.sp_id for s in doc.sps], ["CR-T-SP-002-001.010"])
        self.assertEqual([(o["kind"], o["reason"], o["id"]) for o in doc.orphans],
                         [("sp", "no_ur", "CR-T-SP-002-001.010"), ("sr", "no_ur", "CR-T-SR-003-001")])

    def test_outside_section2_is_not_read(self):
        ids = mod.crs_ids(BROKEN["2章の外の項目"].split("\n"))
        self.assertEqual(ids["ur"], ["CR-T-UR-001"])
        self.assertEqual(ids["sp"], ["CR-T-SP-001-001.010", "CR-T-SP-001-002.010"])

    def test_fields_after_boundary_belong_to_nothing(self):
        for boundary in (SPEC, "###### SR でない見出し", "### 補足", "---", "- **SP-001-001.020**: プレフィクス無し"):
            with self.subTest(boundary):
                doc = read(doc_text(UR1, SR1, SPEC, SP1, boundary, "- **After：** 別\n- **理由：** 別"))
                self.assertEqual((doc.sps[0].after, doc.sps[0].reason), ("x1", ""))
                self.assertEqual((doc.srs[0].reason, doc.urs[0].reason), ("s1", "r1"))

    def test_sp_after_non_sr_h6_stays_under_previous_sr(self):
        doc = read(doc_text(UR1, SR1, "###### メモ", SP1))
        self.assertEqual([s.sp_id for s in doc.srs[0].sp_list], ["CR-T-SP-001-001.010"])

    def test_space_before_field_colon(self):
        doc = read(doc_text(UR1, SPEC, "- **CR-T-SP-001-001.010**: a\n  - **Before ：** 旧\n  - **After ：** 新"))
        self.assertEqual((doc.sps[0].before, doc.sps[0].after), ("旧", "新"))

    def test_line_range(self):
        lines = doc_text(UR1, SR1, SPEC, SP1 + "\n    - 続き", SPEC, SP2).split("\n")
        a, b = mod.read_usdm(lines).sps
        self.assertEqual([x for x in lines[a.start:a.end] if x],
                         ["- **CR-T-SP-001-001.010**: a", "  - **After：** x1", "    - 続き"])
        self.assertEqual(lines[a.end], SPEC)
        self.assertTrue(lines[b.end].startswith("## 3."))

    def test_groups(self):
        lines = doc_text(UR1, GROUP, SR1, SPEC, SP1, "##### 括弧なし", SR2, "**＜空＞**").split("\n")
        doc = mod.read_usdm(lines)
        self.assertEqual(doc.req_groups, [
            {"heading": "＜グループ＞", "name": "グループ", "axis": "構成分割", "sr_count": 1,
             "start": lines.index("##### ＜グループ＞")},
            {"heading": "括弧なし", "name": "", "axis": None, "sr_count": 1, "start": lines.index("##### 括弧なし")}])
        self.assertEqual(doc.spec_groups, [
            {"heading": "＜仕様＞", "name": "仕様", "sp_count": 1, "start": lines.index(SPEC)},
            {"heading": "＜空＞", "name": "空", "sp_count": 0, "start": lines.index("**＜空＞**")}])
        self.assertEqual([lines[c.start] for c in doc.categories], ["### ＜機能要求＞"])
        self.assertEqual([s.group_idx for s in doc.srs], [0, 1])

    def test_spec_group_idx_separates_same_named_groups(self):
        doc = read(doc_text(UR1, SR1, SPEC, SP1, SPEC, "- **CR-T-SP-001-001.020**: b", SR2, SP2))
        self.assertEqual([s.spec_group_idx for s in doc.sps], [0, 1, None])

    def test_no_section2_reads_whole_text(self):
        text = "\n\n".join(["### ＜機能要求＞", *FULL])
        self.assertEqual(mod.crs_sp_ids(text.split("\n")), ["CR-T-SP-001-001.010", "CR-T-SP-001-002.010"])

    def test_section2_title_does_not_matter(self):
        old = doc_text(*FULL, head="## 2. USDM 要求仕様")
        self.assertEqual(read(doc_text(*FULL)), read(old))


class IdListTestCase(unittest.TestCase):
    def test_order_and_dedup(self):
        got = mod.crs_ids(BROKEN["重複した ID"].split("\n"))
        self.assertEqual(got, {"ur": ["CR-T-UR-001"], "sr": ["CR-T-SR-001-001", "CR-T-SR-001-002"],
                               "sp": ["CR-T-SP-001-001.010", "CR-T-SP-001-002.010"], "cr_missing": []})
        self.assertEqual(mod.crs_sp_ids(BROKEN["重複した ID"].split("\n")), got["sp"])

    def test_table_rows_are_not_sps(self):
        text = doc_text(*FULL, "| ID |\n|---|\n| CR-T-SP-009-009.010 |")
        self.assertNotIn("CR-T-SP-009-009.010", mod.crs_sp_ids(text.split("\n")))

    def test_cr_missing_is_searched_in_whole_text(self):
        text = doc_text(*FULL, "###### SR-001-003 x") + "\n- **SP-003-001.010**: 外\n\n#### UR-004 外\n"
        self.assertEqual(mod.crs_ids(text.split("\n"))["cr_missing"], ["SR-001-003", "SP-003-001.010", "UR-004"])


class ParentTestCase(unittest.TestCase):
    """parse_crs_md の停止と、親の無い要素の文。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def parse(self, text):
        p = Path(self.tmp.name) / "CRS-CR-T.md"
        p.write_text(text, encoding="utf-8")
        return parse_crs_md(str(p))

    def error(self, text):
        """ValueError の、1件ずつの文（見出しの行と最後の手順の行を除く）。"""
        with self.assertRaises(ValueError) as cm:
            self.parse(text)
        head, *items, steps = str(cm.exception).split("\n")
        self.assertIn(f"{len(items)} 件", head)
        self.assertIn("/xddp-revise CR-T req", steps)
        self.assertEqual(str(cm.exception).count("直し方:"), 1)
        for i in items:
            self.assertRegex(i, r"^- .*（\d+ 行目）")
        return items

    def test_same_ids_as_tree(self):
        for name, text in BROKEN.items():
            with self.subTest(name):
                urs = self.parse(text)["urs"]
                ids = mod.crs_ids(text.split("\n"))
                self.assertEqual({u.ur_id for u in urs}, set(ids["ur"]))
                self.assertEqual({s.sr_id for u in urs for s in u.sr_list}, set(ids["sr"]))
                self.assertEqual({s.sp_id for u in urs for s in itertools.chain(
                    u.direct_sp_list, *(r.sp_list for r in u.sr_list))}, set(ids["sp"]))

    def test_orphan_messages(self):
        early = ["CR-T-SP-001-002.010", "CR-T-SP-002-001.010", "CR-T-SP-001-003.010", "CR-T-SP-003-001.010",
                 "CR-T-SP-X1.010", "CR-T-SP-1.010"]
        text = doc_text(*(f"- **{i}**: 早い" for i in early), UR1, SR1, SR2, "#### CR-T-UR-002 SR なし")
        items = self.error(text)
        self.assertEqual(len(items), 5)      # `SP-X1` は数字で始まらないので ID ではない
        for item, want in zip(items, (
                "番号に合う親 CR-T-SR-001-002 は CRS にあります",
                "CR-T-UR-002 は SR を持たないので、その直下へ",
                "CR-T-UR-001 の下に CR-T-SR-001-003 だけを追加",
                "CR-T-SR-003-001 も CR-T-UR-003 も CRS にありません。両方を追加",
                "番号から親を求められません。親は人が")):
            self.assertIn(want, item)

    def test_line_number_is_one_based(self):
        text = doc_text("- **CR-T-SP-001-001.010**: 早い", UR1)
        n = next(i for i, ln in enumerate(text.split("\n"), 1) if "CR-T-SP-001-001.010" in ln)
        self.assertIn(f"（{n} 行目）", self.error(text)[0])

    def test_orphan_sr(self):
        a, b = self.error(doc_text("###### CR-T-SR-001-001 早い", SP1, "###### CR-T-SR-005-001 早い", UR1))
        self.assertIn("CR-T-UR-001 は CRS にあります", a)      # 下の SP は挙がらない
        self.assertIn("CR-T-UR-005 を追加", b)

    def test_ur_without_sr_but_orphan_sr_of_same_number(self):
        items = self.error(doc_text("- **CR-T-SP-001-003.010**: 早い", SR1, UR1))
        self.assertIn("CR-T-SR-001-003 だけを追加", items[0])   # SR-001-001 を移すと UR-001 は SR を持つ

    def test_ur_before_category(self):
        text = doc_text("### ＜機能要求＞", *FULL, category=UR1.replace("001", "004"))
        item, = self.error(text)
        self.assertIn("CR-T-UR-004", item)
        self.assertIn("カテゴリに属していません", item)

    def test_h4_without_ur_id(self):
        h = "#### 対象外の宣言"
        sr = "###### CR-T-SR-{}-001 x"
        for name, body, want in (
                ("番号の UR が無い", (h, sr.format("009"), "- **CR-T-SP-009-001.010**: y"), "この見出しを CR-T-UR-009 にして"),
                ("番号の UR がある", (h, sr.format("001")), "CR-T-UR-001 は CRS に既にあります。親は人が"),
                ("番号がそろわない", (h, sr.format("008"), sr.format("009")), "1つに決められません。親は人が"),
                ("下に何も無い", (h,), "どちらかは人が決める"),
                ("下の ID にプレフィクスが無い", (h, "###### SR-009-001 x"), "先にそれを足してから")):
            with self.subTest(name):
                item, = self.error(doc_text(UR1, *body))
                self.assertIn(want, item)

    def test_h4_without_ur_id_and_category_is_one_item(self):
        self.assertEqual(len(self.error(doc_text("### ＜機能要求＞", UR1, category="#### 対象外の宣言"))), 1)

    def test_ur_without_cr_prefix(self):
        for sr in ("###### CR-T-SR-001-001 x", "###### SR-001-001 x"):
            with self.subTest(sr):
                item, = self.error(doc_text("#### UR-001 一つめ", sr))
                self.assertIn("番号は変えずに CR-T-UR-001 にしてください", item)
                self.assertEqual("同じく足して" in item, sr.startswith("###### SR"))

    def test_fixed_crs_passes(self):
        add_ur = UR1.replace("001", "003")
        for name, text in (
                ("移した", doc_text(*FULL)),
                ("親を足した", doc_text(UR1, SR1, SP1, add_ur, "###### CR-T-SR-003-001 補った", "- **CR-T-SP-003-001.010**: x")),
                ("見出しを UR にした", doc_text(UR1, "#### CR-T-UR-009 x を今回の CR の対象外にしたい", "###### CR-T-SR-009-001 x"))):
            with self.subTest(name):
                self.parse(text)

    def test_no_section2_parses_whole_text(self):
        urs = self.parse("\n\n".join(["# x", "### ＜機能要求＞", *FULL]))["urs"]
        self.assertEqual([len(s.sp_list) for s in urs[0].sr_list], [1, 1])


if __name__ == "__main__":
    unittest.main()
