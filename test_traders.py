"""Merren and Fenn: who buys what, what selling to each of them opens, and what each one asks."""
import unittest

import brothers
from battle import BattleModel, CHIME_WRAITH
from consumables import KEY_ITEMS, SECOND_STAGE, SUPPLIES
from equipment import item_for
from loot import BAZAAR_MATERIALS, PROFILES, loot_inspect
from save_game import SaveError, capture, validate
from stats import RETRI, member
import test_battle_ui
import traders
from traders import FENN, MERREN


class ListTests(unittest.TestCase):
    def test_only_toadstone_has_buyers_in_both_regions(self):
        self.assertEqual({**MERREN.buys, **FENN.buys}, BAZAAR_MATERIALS)
        self.assertEqual(set(MERREN.buys) & set(FENN.buys), {"Toadstone"})
        self.assertEqual((MERREN.buys["Toadstone"], FENN.buys["Toadstone"]), (8, 9))
        self.assertEqual(set(MERREN.buys), {"Spider Silk", "Echo Wing", "Shale Chip", "Brood Silk",
                                            "Silver Ore", "Wolf Pelt", "Toadstone"})

    def test_each_bazaar_opens_with_what_its_keeper_buys(self):
        self.assertFalse(set(MERREN.bazaar) & set(FENN.bazaar))
        for trader in (MERREN, FENN):
            for key, (price, wanted) in trader.bazaar.items():
                self.assertIsNotNone(item_for(key), key)
                self.assertGreater(price, 0)
                self.assertLessEqual(set(wanted), set(trader.buys), key)

    def test_only_fenn_has_the_stronger_bottles_and_only_merren_the_torch(self):
        self.assertEqual(set(FENN.supplies) - set(MERREN.supplies), set(SECOND_STAGE))
        self.assertEqual(set(MERREN.supplies) - set(FENN.supplies), {"Pitch Torch"})
        self.assertEqual(set(MERREN.supplies) | set(FENN.supplies), set(SUPPLIES) | set(KEY_ITEMS))

    def test_the_first_country_never_drops_them_and_the_second_does(self):
        gives = {name for name, profile in PROFILES.items()
                 if set(SECOND_STAGE) & {*(item for item, _ in profile.drops), *profile.steal, *profile.fixed}}
        self.assertEqual(gives, {"Cinder Scarab", "Votive", "Gravehand", "Chime Wraith", "Kiln-Drowned", "Sluice Eel",
                                 "Marker Golem", "Crag Lynx", "Ragwort", "Blind Mason", "Hushed Chorister", "Spate Hound"})

    def test_the_items_menu_says_who_to_take_it_to(self):
        self.assertIn("Sell to Merren for 4 gold", loot_inspect("Spider Silk"))
        self.assertIn("Sell to Fenn, at the towpath port, for 36 gold", loot_inspect("Drowned Bronze"))


class CounterTests(unittest.TestCase):
    def setUp(self):
        self.case = test_battle_ui.BattleIntegrationTests()
        self.case.setUp()
        self.addCleanup(self.case.tearDown)
        self.a = self.case.app
        self.a.gold = 0
        self.a.materials, self.a.materials_sold = {"Toadstone": 4, "Spider Silk": 1}, {}

    def choose(self, trader, tab, key):
        self.a._open_shop(trader)
        for _ in range(tab):
            self.a._change_shop_tab(1)
        self.a._choose_ware(list(self.a._shop_stock()).index(key))

    def test_selling_to_fenn_opens_his_bazaar(self):
        a = self.a
        self.choose(FENN, 2, "mossheart_charm")
        a._buy_supply()
        self.assertEqual(a.gear_inventory.get("mossheart_charm", 0), 0)
        self.assertIn("Sell the listed materials", a.shop_feedback)
        self.choose(FENN, 1, "Toadstone")
        for _ in range(5):                                       # one more than there are
            a._buy_supply()
        self.assertEqual((a.gold, a.materials["Toadstone"], a.materials_sold["Toadstone"]), (4 * 9, 0, 4))
        a.gold = 90
        self.choose(FENN, 2, "mossheart_charm")
        a._buy_supply()
        a._buy_supply()                                          # there is only the one
        self.assertEqual((a.gold, a.gear_inventory["mossheart_charm"]), (0, 1))
        state = validate(capture(a))
        self.assertIn("mossheart_charm", state["bazaar_bought"])
        self.assertEqual(state["materials_sold"]["Toadstone"], 4)

    def test_a_greater_potion_is_bought_drunk_fought_with_and_saved(self):
        a = self.a
        a.gold, a.supplies = 45 * 2 + 80, {"Remedy": 2}
        self.assertNotIn("Greater Potion", a._supply_inventory())
        for key, count in (("Greater Potion", 2), ("Greater Ether", 1)):
            self.choose(FENN, 0, key)
            for _ in range(count + 1):                           # one more than there's gold for, at the end
                if a.gold >= FENN.supplies[key][0] or key == "Greater Ether":
                    a._buy_supply()
                if a.supplies.get(key) == count:
                    break
        self.assertEqual((a.gold, a.supplies["Greater Potion"], a.supplies["Greater Ether"]), (0, 2, 1))
        hero = a.party[0]
        hero.update(max_hp=252, hp=20, max_mp=44, mp=2)
        self.assertEqual(a._use_menu_item("Greater Potion", hero), "Retri recovered 100 HP.")
        self.assertEqual(a.supplies["Greater Potion"], 1)
        fight = BattleModel(CHIME_WRAITH, party=a.party, supplies=a.supplies, potions=1)
        self.assertIn("Greater Ether", fight.item_names())
        rows = fight.item_names()
        self.assertTrue(fight.command("Greater Potion", target=0))
        self.assertEqual((hero["hp"], fight.supply_count("Greater Potion"), fight.potions), (220, 0, 1))
        self.assertEqual(fight.healed, {0: 100})
        self.assertEqual(fight.item_names(), tuple(name for name in rows if name != "Greater Potion"))
        self.assertEqual(validate(capture(a))["supplies"]["Greater Ether"], 1)

    def test_having_met_fenn_is_kept_with_the_journey(self):
        a = self.a
        for flag in ("fenn_met", "fenn_bronze"):
            a.cave_story[flag] = True
            self.assertTrue(validate(capture(a))["cave_story"][flag])
            a.cave_story[flag] = "yes"
            with self.assertRaises(SaveError):
                validate(capture(a))
            a.cave_story[flag] = True

    def test_each_sends_the_party_to_the_other_for_what_they_dont_take(self):
        a = self.a
        a.materials["Gilded Ash"] = 1
        for trader in (MERREN, FENN):
            a._open_shop(trader)
            self.assertEqual(a.shop_feedback, "")
            a._change_shop_tab(1)
            self.assertEqual(a.shop_feedback, trader.elsewhere)
        a.materials = {"Toadstone": 4, "Spider Silk": 0}
        a._open_shop(FENN)
        a._change_shop_tab(1)
        self.assertEqual(a.shop_feedback, "")

    def test_rando_can_talk_merren_down_but_not_fenn(self):
        a = self.a
        a.party.append(member("Rando", RETRI))
        a.supplies["Remedy"] = 0
        for trader, price in ((MERREN, brothers.asking_price(a, 12)), (FENN, 12)):
            a.gold = 12
            self.choose(trader, 0, "Remedy")
            a._buy_supply()
            self.assertEqual(a.gold, 12 - price, trader.name)
            words = [a.canvas.itemcget(item, "text") for item in a.canvas.find_withtag("shop") if a.canvas.type(item) == "text"]
            self.assertEqual(any("RANDO'S PRICE" in w for w in words), trader is MERREN)


if __name__ == "__main__":
    unittest.main()
