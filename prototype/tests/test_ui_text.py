import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.ui_text import wrap_text, fit_lines
from core.i18n import t, STRINGS

class TestUiText(unittest.TestCase):
    def test_wrap_japanese_by_width(self):
        lines = wrap_text("錬金術師：薬品と道具で補助・弱体・状態の変換", lambda s: len(s) * 10, 100)
        self.assertTrue(all(len(l) * 10 <= 100 for l in lines))
        self.assertEqual("".join(lines), "錬金術師：薬品と道具で補助・弱体・状態の変換")
    def test_wrap_english_by_words(self):
        lines = wrap_text("Alchemist: support and weaken with tools", lambda s: len(s) * 10, 120)
        self.assertTrue(all(len(l) * 10 <= 120 for l in lines))
    def test_fit_lines_limits(self):
        lines = fit_lines("あ" * 100, lambda s: len(s) * 10, 100, 2)
        self.assertEqual(len(lines), 2)
        self.assertTrue(lines[-1].endswith("…"))
    def test_i18n_both_languages(self):
        for key in STRINGS["ja"]:
            self.assertIn(key, STRINGS["en"])
        self.assertEqual(t("town", "en"), "Town")
if __name__ == "__main__":
    unittest.main()
