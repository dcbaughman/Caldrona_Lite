"""Supplies/Loot tabs, loot inspection, and scrolling on the Items screen."""
from dataclasses import replace
import tkinter as tk
import unittest
from unittest.mock import Mock, patch

import Caldrona_Lite as game
from display_settings import DisplayConfig
from game_menu import (ITEM_ROW_HEIGHT, ITEM_ROW_TOP, ITEM_TAB_LOOT, ITEM_TAB_SUPPLIES,
                       ITEM_TAB_Y, VISIBLE_ITEM_ROWS)
from item_slots import SLOT_TAG
from loot import BAZAAR_MATERIALS, loot_name
from research import ECHO_ANALECT, QUARRY_ANALECT, SELVAR_ANALECT
import traders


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
        self.assertEqual(self.menu.item_tab, "keys")
        self.menu.navigate("right", 2)
        self.assertEqual(self.menu.item_tab, "loot")
        labels = _labels(self.app, self.menu)
        self.assertFalse(any("Potion" in text and "x" in text for text in labels))
        self.assertTrue(any("No loot collected yet." in text for text in labels))
        self.menu.navigate("left", 3)
        self.assertEqual(self.menu.item_tab, "keys")
        self.menu.navigate("left", 4)
        self.assertEqual(self.menu.item_tab, "supplies")
        self.menu.click(ITEM_TAB_LOOT[0] + 8, ITEM_TAB_Y)
        self.assertEqual(self.menu.item_tab, "loot")
        self.menu.click(ITEM_TAB_SUPPLIES[0] + 8, ITEM_TAB_Y)
        self.assertEqual(self.menu.item_tab, "supplies")
        self.menu.change_equipment_member(1)
        self.assertEqual(self.menu.item_tab, "keys")
        self.menu.change_equipment_member(-1)
        self.assertEqual(self.menu.item_tab, "supplies")

    def test_a_traders_lists_stay_clear_of_the_words_under_them(self):
        app = self.app
        self.menu.close()
        for trader, tab in ((trader, tab) for trader, count in ((traders.MERREN, 4), (traders.FENN, 3))
                            for tab in range(count)):
            app._open_shop(trader)
            app.shop_tab, app.shop_feedback = tab, trader.elsewhere
            for app.shop_selection in range(len(app._shop_stock())):
                app._draw_shop()
                texts = [item for item in app.canvas.find_withtag("shop") if app.canvas.type(item) == "text"]
                *_, last, detail, feedback, keys = [app.canvas.bbox(item) for item in texts if app.canvas.itemcget(item, "text") != "▶"]
                for above, under in ((last, detail), (detail, feedback), (feedback, keys)):
                    self.assertLessEqual(above[3], under[1] + 8, (trader.name, tab, app.shop_selection))     # the fonts' own leading
                for words in (detail, feedback):
                    self.assertLess(words[2], app.canvas._value(815), (trader.name, tab, app.shop_selection))

    def test_merrens_long_list_scrolls_and_a_second_click_is_for_the_same_thing(self):
        app = self.app
        self.menu.close()
        # Keep a spare copy of each item after selling one, so the list retains its length.
        app.gear_inventory = dict.fromkeys(app.gear_inventory, 2)
        app._open_shop(replace(traders.MERREN, buys=dict(BAZAAR_MATERIALS)))
        app._change_shop_tab(1)
        names = list(app._shop_stock())
        self.assertGreater(len(names), game.SHOP_ROWS)
        shown = lambda: [app.canvas.itemcget(item, "text") for item in app.canvas.find_withtag("shop")
                         if app.canvas.type(item) == "text"]
        self.assertIn("▼", shown())
        self.assertNotIn("▲", shown())
        for index, name in enumerate(names):
            app._choose_ware(index)
            rows = app._shop_rows()
            self.assertEqual(len(rows), game.SHOP_ROWS)
            self.assertIn(index, dict(rows))
            self.assertIn(loot_name(name), shown())
        self.assertIn("▲", shown())
        self.assertNotIn("▼", shown())
        app.materials = dict.fromkeys(BAZAAR_MATERIALS, 1)
        click = lambda x, y: app._click(Mock(x=app.canvas._value(x), y=app.canvas._value(y)))
        for index, y in app._shop_rows():                    # with the list at its foot: once to choose, again to sell
            app._choose_ware(len(names) - 1 if index != len(names) - 1 else index - 1)
            key = names[index]
            inventory = app.materials if key in BAZAAR_MATERIALS else app.gear_inventory
            before = inventory[key]
            click(300, y)
            self.assertEqual((app.shop_selection, inventory[key]), (index, before))
            click(300, y)
            self.assertEqual((app.shop_selection, inventory[key]), (index, before - 1))
        click(game.SHOP_SCROLL_X, 214)        # the arrow, then the wheel all the way up and down
        self.assertEqual(app._shop_rows()[0][0], len(names) - game.SHOP_ROWS - 1)
        for delta, last in ((120, 0), (-120, len(names) - 1)):
            for _ in names:
                app._wheel(Mock(delta=delta, num=None))
            self.assertEqual(app.shop_selection, last)
        app._change_shop_tab(1)
        app._change_shop_tab(-1)
        self.assertEqual(app._shop_rows()[0], (0, 214))

    def test_loot_tab_shows_materials_and_analects_without_using_them(self):
        self.app.materials.update({
            "Spider Silk": 2, "Brood Silk": 1, "Echo Wing": 3, "Shale Chip": 4, "Toadstone": 1,
        })
        self.app.analects.update({QUARRY_ANALECT: 1, ECHO_ANALECT: 1, SELVAR_ANALECT: 1})
        self.menu.navigate("right", 1)
        self.menu.navigate("right", 2)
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
        self.menu.navigate("right", 2)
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
