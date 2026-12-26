"""Supplies/Loot tabs, loot inspection, and scrolling on the Items screen."""
import tkinter as tk
import unittest
from unittest.mock import patch

import Caldrona_Lite as game
from display_settings import DisplayConfig
from game_menu import (ITEM_ROW_HEIGHT, ITEM_ROW_TOP, ITEM_TAB_LOOT, ITEM_TAB_SUPPLIES,
                       ITEM_TAB_Y, VISIBLE_ITEM_ROWS)
from item_slots import SLOT_TAG
from research import ECHO_ANALECT, QUARRY_ANALECT, SELVAR_ANALECT


def _labels(app, menu):
    return [app.canvas.itemcget(item, "text") for item in app.canvas.find_withtag(menu.TAG)
            if app.canvas.type(item) == "text"]


class ItemsLootMenuTests(unittest.TestCase):
    def setUp(self):
        def no_controller(app):
            app.pygame = app.controller_api = None
        with patch.object(tk.Tk, "mainloop"), patch.object(game.CaldronaLite, "_init_controller", no_controller), patch.object(game, "load_display", return_value=DisplayConfig()):
            self.app = game.CaldronaLite()
        self.addCleanup(self.app._close)
        self.app.root.withdraw()
        self.app._start_cavern()
        self.app.dialogue.clear()
        self.menu = self.app.game_menu
        self.menu.open()
        self.menu.activate()

    def test_tabs_switch_between_supplies_and_loot(self):
        self.assertEqual(self.menu.detail, 0)
        self.assertEqual(self.menu.item_tab, "supplies")
        labels = _labels(self.app, self.menu)
        self.assertTrue(any(text == "SUPPLIES" for text in labels))
        self.assertTrue(any(text == "LOOT" for text in labels))
        self.assertTrue(any("Potion" in text for text in labels))
        self.menu.navigate("right", 1)
        self.assertEqual(self.menu.item_tab, "loot")
        labels = _labels(self.app, self.menu)
        self.assertFalse(any("Potion" in text and "x" in text for text in labels))
        self.assertTrue(any("No loot collected yet." in text for text in labels))
        self.menu.navigate("left", 2)
        self.assertEqual(self.menu.item_tab, "supplies")
        self.menu.click(ITEM_TAB_LOOT[0] + 8, ITEM_TAB_Y)
        self.assertEqual(self.menu.item_tab, "loot")
        self.menu.click(ITEM_TAB_SUPPLIES[0] + 8, ITEM_TAB_Y)
        self.assertEqual(self.menu.item_tab, "supplies")
        self.menu.change_equipment_member(1)
        self.assertEqual(self.menu.item_tab, "loot")
        self.menu.change_equipment_member(-1)
        self.assertEqual(self.menu.item_tab, "supplies")

    def test_merrens_lists_stay_clear_of_the_words_under_them(self):
        app = self.app
        self.menu.close()
        app._open_merren_shop()
        for tab in range(3):
            app.shop_tab, app.shop_feedback = tab, "Sold."
            for app.shop_selection in range(len(app._shop_stock())):
                app._draw_merren_shop()
                texts = [item for item in app.canvas.find_withtag("merren_shop") if app.canvas.type(item) == "text"]
                *_, last, detail, feedback, keys = [app.canvas.bbox(item) for item in texts if app.canvas.itemcget(item, "text") != "▶"]
                for above, under in ((last, detail), (detail, feedback), (feedback, keys)):
                    self.assertLessEqual(above[3], under[1] + 8, (tab, app.shop_selection))     # the fonts' own leading

    def test_loot_tab_shows_materials_and_analects_without_using_them(self):
        self.app.materials.update({
            "Spider Silk": 2, "Brood Silk": 1, "Echo Wing": 3, "Shale Chip": 4, "Toadstone": 1,
        })
        self.app.analects.update({QUARRY_ANALECT: 1, ECHO_ANALECT: 1, SELVAR_ANALECT: 1})
        self.menu.navigate("right", 1)
        self.assertEqual(self.menu.item_tab, "loot")
        labels = _labels(self.app, self.menu)
        for name in ("Spider Silk", "Brood Silk", "Echo Wing", "Shale Chip", "Toadstone",
                     QUARRY_ANALECT):
            self.assertTrue(any(name in text for text in labels), name)
        images = [item for item in self.app.canvas.find_withtag(SLOT_TAG) if self.app.canvas.type(item) == "image"]
        self.assertGreaterEqual(len(images), VISIBLE_ITEM_ROWS)
        hp_before = self.app.party[0]["hp"]
        potions_before = self.app.potions
        silk_before = self.app.materials["Spider Silk"]
        self.menu.activate()
        self.assertFalse(self.menu.item_targeting)
        self.assertEqual(self.app.party[0]["hp"], hp_before)
        self.assertEqual(self.app.potions, potions_before)
        self.assertEqual(self.app.materials["Spider Silk"], silk_before)
        self.assertIn("Sell to Merren", self.menu.feedback)
        self.menu.click(400, ITEM_ROW_TOP)
        self.assertFalse(self.menu.item_targeting)
        self.assertEqual(self.app.materials["Spider Silk"], silk_before)
        self.menu.item_index = [name for name, _count in self.menu._item_entries()].index(ECHO_ANALECT)
        self.menu.activate()
        self.assertIn("Tome", self.menu.feedback)
        self.assertIn("Not sold", self.menu.feedback)
        self.assertFalse(self.menu.item_targeting)
        self.assertEqual(self.app.analects[ECHO_ANALECT], 1)

    def test_scrolling_past_visible_rows_shows_indicators(self):
        self.app.materials.update({
            "Spider Silk": 1, "Brood Silk": 1, "Echo Wing": 1, "Shale Chip": 1, "Toadstone": 1,
        })
        self.app.analects.update({QUARRY_ANALECT: 1, ECHO_ANALECT: 1, SELVAR_ANALECT: 1})
        self.menu.navigate("right", 1)
        entries = self.menu._item_entries()
        self.assertGreater(len(entries), VISIBLE_ITEM_ROWS)
        labels = _labels(self.app, self.menu)
        self.assertTrue(any(text == "▼" for text in labels))
        self.assertTrue(any("/" in text and text.endswith(f"/ {len(entries)}") for text in labels))
        self.assertFalse(any(text == "▲" for text in labels))
        for step in range(VISIBLE_ITEM_ROWS):
            self.menu.navigate("down", 10 + step)
        self.assertGreaterEqual(self.menu.item_index, VISIBLE_ITEM_ROWS)
        self.assertGreater(self.menu._item_list_start(), 0)
        labels = _labels(self.app, self.menu)
        self.assertTrue(any(text == "▲" for text in labels))
        scrolled_name = entries[self.menu.item_index][0]
        self.assertTrue(any(scrolled_name in text for text in labels))
        self.menu.scroll_items(1)
        self.menu.click(400, ITEM_ROW_TOP + (VISIBLE_ITEM_ROWS - 1) * ITEM_ROW_HEIGHT)
        self.assertEqual(self.menu.item_tab, "loot")
        self.assertFalse(self.menu.item_targeting)


if __name__ == "__main__":
    unittest.main()
