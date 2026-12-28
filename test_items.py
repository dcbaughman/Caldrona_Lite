"""Supply icons, his prices, and the framed item slots."""
import tkinter as tk
import time
import unittest
from unittest.mock import patch

import Caldrona_Lite as game
from consumables import RARE_SUPPLIES, SECOND_STAGE, SUPPLIES, apply_supply, supply_names
from display_settings import DisplayConfig
from item_slots import BLACK, GOLD, GLINT_TAG, SLOT_TAG, SlotGlint, draw_item_slot
from items import supply_icon
from stats import POTION_HEAL


def _png_size(path):
    data = path.read_bytes()
    if data[1:4] != b"PNG":
        raise AssertionError(f"{path} is not a PNG")
    width = int.from_bytes(data[16:20], "big")
    height = int.from_bytes(data[20:24], "big")
    return width, height


class CatalogTests(unittest.TestCase):
    def test_his_supply_prices_and_icons_stay(self):
        self.assertEqual(SUPPLIES["Potion"][0], 10)
        self.assertEqual(SUPPLIES["Ether"][0], 18)
        self.assertEqual(SUPPLIES["Ember Feather"][0], 30)
        self.assertNotIn("Ember Talisman", SUPPLIES)
        for name in (*SUPPLIES, *RARE_SUPPLIES):
            path = supply_icon(name)
            self.assertIsNotNone(path, name)
            self.assertEqual(_png_size(path), (32, 32), name)
        member = {"name": "Retri", "hp": 40, "max_hp": 60}
        self.assertTrue(apply_supply("Potion", member)[0])
        self.assertEqual(member["hp"], min(60, 40 + POTION_HEAL))

    def test_the_second_stage_bottles_fill_more(self):
        self.assertEqual(SECOND_STAGE, ("Greater Potion", "Greater Ether"))
        for name, plain, was, key in (("Greater Potion", "Potion", 10, "hp"), ("Greater Ether", "Ether", 1, "mp")):
            filled = []
            for bottle in (plain, name):
                who = {"name": "Retri", "hp": 10, "max_hp": 252, "mp": 1, "max_mp": 44}
                self.assertTrue(apply_supply(bottle, who)[0])
                filled.append(who[key] - was)
            self.assertGreaterEqual(filled[1], filled[0] * 2, name)
            self.assertGreater(SUPPLIES[name][0], SUPPLIES[plain][0] * 2)
            self.assertNotEqual(supply_icon(name), supply_icon(plain))
        for most, got in ((172, 100), (252, 100), (390, 130)):              # a hundred, or a third
            who = {"name": "Temur", "hp": 1, "max_hp": most}
            self.assertEqual(apply_supply("Greater Potion", who), (True, f"Temur recovered {got} HP."))
        full = {"name": "Retri", "hp": 60, "max_hp": 60, "mp": 30, "max_mp": 44}
        self.assertEqual(apply_supply("Greater Potion", full), (False, "Retri already has full HP."))
        self.assertEqual(apply_supply("Greater Ether", full), (True, "Retri recovered 14 MP."))
        self.assertFalse(apply_supply("Greater Potion", {"name": "Retri", "hp": 0, "max_hp": 60})[0])

    def test_they_have_no_row_until_the_party_has_had_one_and_keep_it_after(self):
        first = supply_names({"Remedy": 2})
        self.assertFalse(set(SECOND_STAGE) & set(first))
        self.assertEqual(supply_names({"Greater Potion": 0}), (first[0], "Greater Potion", *first[1:]))
        self.assertEqual(supply_names(dict.fromkeys(SECOND_STAGE, 1)), (*SUPPLIES, *RARE_SUPPLIES))


class MenuIconTests(unittest.TestCase):
    def test_items_page_draws_icons_and_feather_does_not_spend_a_potion(self):
        def no_controller(app):
            app.pygame = app.controller_api = None
        with patch.object(tk.Tk, "mainloop"), patch.object(game.CaldronaLite, "_init_controller", no_controller), patch.object(game, "load_display", return_value=DisplayConfig()):
            app = game.CaldronaLite()
        self.addCleanup(app._close)
        app.root.withdraw()
        app._start_cavern()
        app.dialogue.clear()
        app.supplies["Ember Feather"] = 1
        menu = app.game_menu
        menu.open()
        menu.activate()
        images = [item for item in app.canvas.find_withtag(menu.TAG) if app.canvas.type(item) == "image"]
        self.assertGreaterEqual(len(images), 2)
        labels = [app.canvas.itemcget(item, "text") for item in app.canvas.find_withtag(menu.TAG)
                  if app.canvas.type(item) == "text"]
        self.assertTrue(any("Potion" in text and "x3" in text for text in labels))
        self.assertTrue(any("Ember Feather" in text for text in labels))
        menu.navigate("down", 1)
        menu.navigate("down", 2)
        menu.activate()
        menu.activate()
        self.assertEqual(app.party[0]["hp"], app.party[0]["max_hp"])
        self.assertEqual(app.supplies["Ember Feather"], 1)
        self.assertEqual(app.potions, 3)


def _after_alive(canvas, after_id):
    try:
        canvas.tk.call("after", "info", after_id)
    except tk.TclError:
        return False
    return True


class SlotFrameTests(unittest.TestCase):
    def test_glint_follows_one_slot_and_cancels_on_stop(self):
        root = tk.Tk()
        root.withdraw()
        canvas = tk.Canvas(root, width=120, height=80)
        self.addCleanup(root.destroy)
        first = draw_item_slot(canvas, 24, 24, None)
        second = draw_item_slot(canvas, 80, 24, None)
        wells = [item for item in canvas.find_withtag(SLOT_TAG)
                 if canvas.type(item) == "rectangle" and canvas.itemcget(item, "fill") == BLACK]
        golds = [item for item in canvas.find_withtag(SLOT_TAG)
                 if canvas.type(item) == "rectangle" and canvas.itemcget(item, "fill") == GOLD]
        self.assertEqual(len(wells), 2)
        self.assertEqual(len(golds), 2)
        glint = SlotGlint(canvas)
        glint.play(first)
        started = glint.after_id
        self.assertIsNotNone(started)
        self.assertGreater(len(canvas.find_withtag(GLINT_TAG)), 0)
        glint.play(second)
        self.assertFalse(_after_alive(canvas, started))
        self.assertIsNotNone(glint.after_id)
        self.assertNotEqual(glint.after_id, started)
        moved = glint.after_id
        glint.stop()
        self.assertIsNone(glint.after_id)
        self.assertFalse(_after_alive(canvas, moved))
        self.assertEqual(canvas.find_withtag(GLINT_TAG), ())

    def test_menu_frames_every_icon_and_hover_cancels_on_leave_and_close(self):
        def no_controller(app):
            app.pygame = app.controller_api = None
        with patch.object(tk.Tk, "mainloop"), patch.object(game.CaldronaLite, "_init_controller", no_controller), patch.object(game, "load_display", return_value=DisplayConfig()):
            app = game.CaldronaLite()
        self.addCleanup(app._close)
        app.root.withdraw()
        app._start_cavern()  # Quiet cavern fixture with the untouched starting pack.
        menu = app.game_menu
        app._back()
        app._activate()
        wells = [item for item in app.canvas.find_withtag(SLOT_TAG)
                 if app.canvas.type(item) == "rectangle" and app.canvas.itemcget(item, "fill") == BLACK]
        rows = len(SUPPLIES)+len(RARE_SUPPLIES)-len(SECOND_STAGE)       # none of the stronger bottles yet, nor a word of them
        self.assertEqual(len(wells), rows)
        self.assertEqual(len(menu._slot_boxes), rows)
        slots = app.canvas.find_withtag(SLOT_TAG)
        self.assertEqual(sum(app.canvas.type(item) == "image" for item in slots), rows)
        labels = [app.canvas.itemcget(item, "text") for item in app.canvas.find_withtag(menu.TAG)
                  if app.canvas.type(item) == "text"]
        self.assertTrue(any("Ember Talisman  x0" in label for label in labels))
        self.assertFalse(any("Greater" in label for label in labels))
        selected = menu.glint.after_id
        self.assertTrue(_after_alive(app.canvas, selected))
        menu.navigate("down", 1)
        self.assertEqual(menu.item_index, 1)
        self.assertFalse(_after_alive(app.canvas, selected))
        self.assertTrue(_after_alive(app.canvas, menu.glint.after_id))
        hovered = menu._slot_boxes[0][1]
        menu._on_motion(type("Event", (), {"x": hovered[0] + 4, "y": hovered[1] + 4})())
        self.assertEqual(menu.hover_index, 0)
        hover_id = menu.glint.after_id
        self.assertIsNotNone(hover_id)
        self.assertGreater(len(app.canvas.find_withtag(GLINT_TAG)), 0)
        menu._on_motion(type("Event", (), {"x": 10, "y": 10})())
        self.assertIsNone(menu.hover_index)
        self.assertFalse(_after_alive(app.canvas, hover_id))
        self.assertTrue(_after_alive(app.canvas, menu.glint.after_id))
        menu.close()
        self.assertIsNone(menu.glint.after_id)
        self.assertFalse(_after_alive(app.canvas, hover_id))
        self.assertEqual(app.canvas.find_withtag(GLINT_TAG), ())
        self.assertFalse(menu.active)
        app._begin_battle(time.monotonic())
        app._update_battle_transition(time.monotonic() + 1)
        app.battle.navigate("down", 0)
        app._activate()  # Items in the first battle.
        slots = app.canvas.find_withtag(SLOT_TAG)
        self.assertEqual(sum(app.canvas.type(item) == "image" for item in slots), 4)
        app.battle.selection = app.battle.model.item_names().index("Ember Talisman")
        app._activate()
        self.assertEqual(app.battle.phase, "command")
        self.assertIn("No Ember Talisman", app.battle.model.message)

if __name__ == "__main__":
    unittest.main()
