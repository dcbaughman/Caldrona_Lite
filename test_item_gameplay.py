"""Live class weapons, hooks, Analects, bazaar sinks, key items, and item charge."""
import unittest
from unittest.mock import Mock, patch
import tkinter as tk

import Caldrona_Lite as game
import traders
from battle import ENEMIES, BattleModel
from classes import bind_job
from consumables import KEY_ITEMS, SUPPLIES
from display_settings import DisplayConfig
from equipment import (CATALOG, CLASS_KITS, ability_bonus_percent, can_wear,
                       gear_traits, stat_value)
from loot import BAZAAR, BAZAAR_MATERIALS, PROFILES, STEAL_ODDS, guarantee_analects
from research import ECHO_ANALECT, QUARRY_ANALECT, initialize_research
from shops import cave_exit_ids, weapon_shop_ids
from stats import RETRI, member


class ItemGameplayTests(unittest.TestCase):
    def test_practice_sword_is_unbound_and_class_kits_have_live_stats(self):
        practice = CATALOG["practice_sword"]
        self.assertTrue(can_wear(member("Retri", RETRI), practice))
        self.assertEqual(practice.bonuses["strength"], 1)
        for job, kit in CLASS_KITS.items():
            for item_id in kit:
                item = CATALOG[item_id]
                self.assertIn(job, item.jobs)
                self.assertTrue(item.bonuses, item_id)
        self.assertEqual(CATALOG["yew_seer_wand"].bonuses["magic"], 2)
        self.assertEqual(CATALOG["prayer_book"].bonuses["magic"], 2)
        self.assertGreaterEqual(CATALOG["pilgrims_mace"].bonuses.get("magic", 0), 1)

    def test_binding_does_not_grant_or_equip_the_rung_one_kit(self):
        person = member("Retri", RETRI)
        person["equipment"] = {"weapon": "training_sword"}
        owned = {"training_sword": 1}
        before = dict(person["equipment"])
        self.assertTrue(bind_job(person, "Seer"))
        self.assertEqual(person["equipment"], before)
        self.assertEqual(owned, {"training_sword": 1})
        self.assertNotIn("class_kit_granted", person)
        self.assertEqual(stat_value(person, "magic"), RETRI["magic"])
        stall = cave_exit_ids()
        for job, kit in CLASS_KITS.items():
            shop = weapon_shop_ids((job,))
            for item_id in kit:
                self.assertIn(item_id, shop, item_id)
                self.assertEqual(CATALOG[item_id].rung, 1, item_id)
        self.assertIn("yew_seer_wand", stall)
        self.assertIn("slate_rune_focus", stall)

    def test_saint_mace_boosts_mend_and_magic(self):
        saint = member("Retri", RETRI)
        saint["job"] = "Saint"
        saint["equipment"] = {"weapon": "pilgrims_mace", "shield": "prayer_book"}
        self.assertEqual(ability_bonus_percent(saint, "Mend"), 20)
        self.assertEqual(stat_value(saint, "magic"), RETRI["magic"] + 3)
        saint.update(hp=1, max_hp=100, magic=6, researched=["saint_mend"])
        model = BattleModel(ENEMIES[0], party=[saint])
        self.assertTrue(model.command("Ability", ability_id="saint_mend", target=0))
        # 18 base + 9 Magic + 8% of 100 HP, then the combined 20% bonus.
        self.assertEqual(model.healed, {0: 42})

    def test_katar_status_hook_applies_on_a_surviving_physical_hit(self):
        hero = member("Retri", RETRI)
        hero.update(job="Sollers", equipment={"weapon": "adder_katar"})
        rng = Mock()
        rng.random.return_value = .14
        model = BattleModel(ENEMIES[0], party=[hero], status_rng=rng)
        self.assertTrue(model.command("Attack"))
        self.assertTrue(model.statuses.has(("enemy", 0), "slow"))

    def test_element_affinities_and_foretell_cover_more_than_fire(self):
        spider = BattleModel(ENEMIES[0], party=[member("Retri", RETRI)])
        self.assertEqual(spider.enemy_element_percent("fire"), 150)
        self.assertEqual(spider.enemy_element_percent("ice"), 125)
        bat = BattleModel(ENEMIES[1], party=[member("Retri", RETRI)])
        self.assertEqual(bat.enemy_element_percent("holy"), 125)
        self.assertEqual(bat.enemy_element_percent("dark"), 75)

    def test_first_cave_analects_are_guaranteed_and_steal_slot_three_is_fifteen(self):
        self.assertEqual(STEAL_ODDS[2], 0.15)
        drops = guarantee_analects(__import__("collections").Counter(), ["Ivory Spider"], {})
        self.assertEqual(drops[QUARRY_ANALECT], 1)
        drops = guarantee_analects(__import__("collections").Counter(), ["Echo Bat"], {ECHO_ANALECT: 1})
        self.assertEqual(drops[ECHO_ANALECT], 0)
        self.assertIn("Toadstone", BAZAAR_MATERIALS)
        self.assertIn("Wolf Pelt", BAZAAR_MATERIALS)
        self.assertIn("toadstone_charm", BAZAAR)
        self.assertTrue(any(item == "Toadstone" for item, _odds in PROFILES["Cinder Hornet"].drops))
        self.assertTrue(any(item == "Wolf Pelt" for item, _odds in PROFILES["Ashmane Wolf"].drops))

    def test_pitch_torch_is_a_key_item_not_a_supply(self):
        self.assertNotIn("Pitch Torch", SUPPLIES)
        self.assertIn("Pitch Torch", KEY_ITEMS)
        self.assertIn("yew_seer_wand", weapon_shop_ids(("Seer",)))

    def test_battle_potion_adds_crescendo_and_hides_empty_rows(self):
        hero = member("Retri", RETRI)
        hero["hp"] = 20
        model = BattleModel(ENEMIES[0], party=[hero], potions=1)
        self.assertEqual(model.item_names(), ("Potion",))
        before = hero.get("crescendo_charge", 0)
        self.assertTrue(model.command("Potion", target=0))
        self.assertGreater(hero.get("crescendo_charge", 0), before)

    def test_cinder_coat_traits_include_fire_resist(self):
        self.assertIn("Fire resist 50%", gear_traits(CATALOG["cinder_coat"]))
        self.assertIn("Steal odds 80 / 30 / 22 percent", gear_traits(CATALOG["pickpocket_dirk"]))


class ItemGameplayMenuTests(unittest.TestCase):
    def setUp(self):
        def no_controller(app):
            app.pygame = app.controller_api = None
        with patch.object(tk.Tk, "mainloop"), patch.object(game.CaldronaLite, "_init_controller", no_controller), patch.object(game, "load_display", return_value=DisplayConfig()):
            self.app = game.CaldronaLite()
        self.addCleanup(self.app._close)
        self.app.root.withdraw()
        self.app._start_cavern()
        self.app.dialogue.clear()

    def test_field_items_hide_empty_supplies_and_list_key_items(self):
        menu = self.app.game_menu
        menu.open()
        menu.activate()
        labels = [self.app.canvas.itemcget(item, "text") for item in self.app.canvas.find_withtag(menu.TAG)
                  if self.app.canvas.type(item) == "text"]
        self.assertTrue(any("Potion" in text for text in labels))
        self.assertFalse(any("Ember Talisman" in text for text in labels))
        self.app.key_items["Pitch Torch"] = 1
        menu._set_item_tab("keys")
        labels = [self.app.canvas.itemcget(item, "text") for item in self.app.canvas.find_withtag(menu.TAG)
                  if self.app.canvas.type(item) == "text"]
        self.assertTrue(any("Pitch Torch" in text for text in labels))

    def test_astral_bind_leaves_inventory_and_equipment_unchanged(self):
        app = self.app
        person = app.party[0]
        before_gear = dict(person.get("equipment", {}))
        before_owned = dict(app.gear_inventory)
        app._open_astral(reveal=False)
        scene = app.astral_scene
        scene.selection = scene.paths.index("Seer")
        scene.confirm()
        scene.confirm_bind = True
        scene.confirm()
        self.assertEqual(person.get("job"), "Seer")
        self.assertEqual(person.get("equipment", {}), before_gear)
        self.assertEqual(dict(app.gear_inventory), before_owned)
        self.assertNotIn("yew_seer_wand", app.gear_inventory)
        self.assertNotIn("slate_rune_focus", app.gear_inventory)
        weapons = weapon_shop_ids(("Seer",))
        self.assertIn("yew_seer_wand", weapons)
        self.assertIn("slate_rune_focus", weapons)

    def test_merren_sells_spare_gear_and_weapons(self):
        app = self.app
        app.gold = 0
        app._open_shop(traders.MERREN)
        app.shop_tab = 1
        stock = app._shop_stock()
        self.assertIn("training_sword", stock)
        app.shop_selection = tuple(stock).index("training_sword")
        app._buy_supply()
        self.assertEqual(app.gear_inventory["training_sword"], 0)
        self.assertGreater(app.gold, 0)
        app.gear_inventory["training_sword"] = 1
        app.party[0]["equipment"] = {"weapon": "training_sword"}
        self.assertNotIn("training_sword", app._shop_stock())
        app._change_shop_tab(2)
        self.assertEqual(app._shop_tabs()[app.shop_tab], "WEAPONS")
        weapons = app._shop_stock()
        self.assertTrue(weapons)
        app.shop_selection = 0
        first = tuple(weapons)[0]
        app.gold = 200
        app._buy_supply()
        self.assertGreaterEqual(app.gear_inventory.get(first, 0), 1)

    def test_old_save_pitch_torch_moves_to_key_items(self):
        from save_game import capture
        app = self.app
        app.supplies["Pitch Torch"] = 2
        app.key_items.pop("Pitch Torch", None)
        state = capture(app)
        state["key_items"] = {}
        app._load_journey(state)
        self.assertEqual(app.key_items.get("Pitch Torch"), 2)
        self.assertNotIn("Pitch Torch", app.supplies)


if __name__ == "__main__":
    unittest.main()
