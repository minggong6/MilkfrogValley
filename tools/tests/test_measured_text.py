"""Measured text layout regressions in a real SDL font."""
import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from src import ui_kit as kit


class TextLayoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import pygame
        pygame.font.init()
        cls.font = kit.font(16)

    def test_unspaced_chinese_and_long_ascii_fit_without_truncation(self):
        text = "山羊奶与奶娃谷物语晚餐eeeeeeeeeeeeeeeeee"
        for width in (50, 95, 151):
            with self.subTest(width=width):
                lines = kit.wrap(self.font, text, width)
                self.assertGreater(len(lines), 1)
                self.assertEqual("".join(lines), text)
                self.assertTrue(all(self.font.size(line)[0] <= width for line in lines))

    def test_preserves_empty_paragraphs_and_accent_clusters(self):
        text = "Crème"
        width = self.font.size("Cr")[0] + 2
        lines = kit.wrap(self.font, text + "\n\n日期", width)
        self.assertEqual("".join(lines), text + "日期")
        self.assertIn("", lines)
        self.assertFalse(any(line.startswith("̀") for line in lines))

    def test_chinese_punctuation_respects_line_boundaries(self):
        text = "小镇委托，准备完毕。"
        width = self.font.size("小镇委托")[0]
        lines = kit.wrap(self.font, text, width)
        self.assertEqual("".join(lines), text)
        self.assertFalse(any(line.startswith(("，", "。")) for line in lines))

    def test_ellipses_fit_narrow_boxes(self):
        for text in ("小镇委托完成后领取奖励", "Collect farm rewards"):
            for width in (0, 1, 22, 50):
                with self.subTest(text=text, width=width):
                    out = kit.ellipsize(self.font, text, width)
                    self.assertLessEqual(self.font.size(out)[0], width)
            self.assertEqual(kit.ellipsize(self.font, text, 1000), text)


def run(g, check, H):
    """Register these unit cases with the game's full smoke runner."""
    for name in unittest.defaultTestLoader.getTestCaseNames(TextLayoutTests):
        def verify(name=name):
            result = unittest.TestResult()
            unittest.TestSuite([TextLayoutTests(name)]).run(result)
            if not result.wasSuccessful():
                raise AssertionError("\n".join(detail for _, detail in result.failures + result.errors))
        check(f"排版：{name}", verify)
