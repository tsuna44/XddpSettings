import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import md_sections as ms  # noqa: E402

DOC = """# 題

## 4. テスト要求

### 4.1 単体テスト

本文

### 4.2  結合テスト

> 引用 {見ない}

```
# コードの中の見出しではない
{コードの中}
```

#### 小見出しA

{残り} と `{コードスパン}`

## 5. 次
""".splitlines()


class TestMdSections(unittest.TestCase):
    def test_headings_skip_code_fence(self):
        heads = ms.headings(DOC)
        texts = [h[2] for h in heads]
        self.assertNotIn("コードの中の見出しではない", texts)
        self.assertEqual([h[1] for h in heads], [1, 2, 3, 3, 4, 2])

    def test_find_section_and_range(self):
        heads = ms.headings(DOC)
        pos = ms.find_section(DOC, heads, "4.2 結合テスト")
        self.assertIsNotNone(pos)
        start, end = ms.section_range(DOC, heads, pos)
        self.assertEqual(DOC[end], "## 5. 次")
        self.assertIsNone(ms.find_section(DOC, heads, "無い節"))

    def test_placeholders(self):
        heads = ms.headings(DOC)
        pos = ms.find_section(DOC, heads, "4.2 結合テスト")
        start, end = ms.section_range(DOC, heads, pos)
        found = ms.placeholders(DOC, start, end)
        self.assertEqual([f["text"] for f in found], ["{残り}"])
        self.assertEqual(DOC[found[0]["line"] - 1].split()[0], "{残り}")

    def test_norm(self):
        self.assertEqual(ms.norm("  4.2   結合\tテスト "), "4.2 結合 テスト")


if __name__ == "__main__":
    unittest.main()
