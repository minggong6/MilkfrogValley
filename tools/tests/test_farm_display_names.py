import unittest

from src.local_text import item_name, uses_cjk


class FarmDisplayNamesTests(unittest.TestCase):
    def test_quest_loot_names_and_unknown_item_fallback(self):
        materials = "bat_wing bone scrap_iron wire old_coin gear_scrap old_battery mutant_herb tainted_crystal amethyst ruby emerald diamond"
        for material in materials.split():
            with self.subTest(material=material):
                self.assertTrue(uses_cjk(item_name(material)))
        self.assertEqual(item_name("custom_untranslated", "Custom item"), "Custom item")
        self.assertEqual(item_name("wine_rare_mod_fruit", "Mod wine"), "Mod wine")

    def test_artisan_names_follow_registered_sources(self):
        from src.systems.artisan_system import GOODS
        self.assertIn("mead", GOODS)
        for product in GOODS:
            with self.subTest(product=product):
                self.assertTrue(uses_cjk(item_name(product)))
        self.assertEqual(item_name("jam_wild_plum"), "野李子果酱")
        self.assertEqual(item_name("pickles_potato"), "腌土豆")
        self.assertEqual(item_name("honey"), "蜂蜜")
