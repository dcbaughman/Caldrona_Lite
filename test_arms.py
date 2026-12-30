"""Elemental arms: everybody can come by one, nobody is sold what they can't hold, and what is bought goes straight in hand."""
import unittest

import arms
import windehus_rooms
from city_map import CHESTS as CITY_CHESTS
from classes import JOBS, STONE_PATHS, bind_job
from depths import DEN_CHESTS
from elements import ELEMENTS, element, weapon_element
from equipment import (CATALOG, CLASS_KITS, CLASS_WEAPONS_20261224, LIVE_ARMS, WEAPONS_BATCH_20261227,
                       can_wear, item_for, stat_value, worn_id)
from stats import RETRI, member
from test_story_scenes import CLEAN, StoryCase
from tomb_map import CHESTS as TOMB_CHESTS
from waterway_map import CHESTS as WATER_CHESTS

STONE = {job: stone for stone, jobs in STONE_PATHS.items() for job in jobs}
FOR_SALE = {item for table in (arms.RACK, arms.FORGE, arms.SHELVES) for items in table.values() for item in items}


def hero(job, name="Retri"):
    who = member(name, RETRI)
    if job:
        bind_job(who, job, STONE[job])
    return who


class StockTests(unittest.TestCase):
    def test_every_path_has_an_elemental_weapon_from_the_start_and_a_better_one_later(self):
        for job in JOBS:
            who = hero(job)
            for table in (arms.RACK, arms.FORGE):
                self.assertTrue(table[job], job)
                for item in table[job]:
                    self.assertTrue(can_wear(who, CATALOG[item]), (job, item))
                    self.assertIn(element(CATALOG[item].element), ELEMENTS, item)
                    self.assertTrue(CATALOG[item].bonuses, item)
            first, later = (max(sum(CATALOG[i].bonuses.values()) for i in table[job]) for table in (arms.RACK, arms.FORGE))
            self.assertGreater(later, first, job)

    def test_nobody_is_shown_what_they_cannot_hold(self):
        for job in (None, *JOBS):
            for keeper in arms.TITLES:
                items = arms.stock(keeper, hero(job))
                self.assertTrue(items)
                self.assertEqual(len(items), len(set(items)))
                for item in items:
                    self.assertTrue(can_wear(hero(job), CATALOG[item]), (job, item))
                    self.assertGreater(arms.PRICES[item], 0)
                    self.assertEqual(CATALOG[item].slot, "weapon" if keeper == arms.SMITH else "shield")

    def test_every_element_but_ice_and_earth_can_be_held_by_more_than_one_path(self):
        held = {word: {job for job in JOBS for item in arms.stock(arms.SMITH, hero(job))
                       if element(CATALOG[item].element) == word} for word in ELEMENTS}
        self.assertTrue(all(held.values()), held)
        self.assertEqual(held["fire"], set(JOBS))                    # the Embersteel Blade is anybody's

    def test_every_live_arm_is_sold_and_everything_sold_has_live_stats(self):
        self.assertEqual(set(LIVE_ARMS), FOR_SALE - {"nightwatch_heater_shield", "vigil_pavise"})
        self.assertTrue(all(CATALOG[item].bonuses for item in arms.PRICES))

    def test_every_elemental_weapon_a_path_can_hold_can_be_found(self):
        catalog_only = set(CLASS_WEAPONS_20261224) | set(WEAPONS_BATCH_20261227)
        self.assertFalse(catalog_only.intersection(arms.PRICES))
        for item in CATALOG.values():
            if element(item.element) and item.jobs != ("Limotex",) and item.id not in catalog_only:
                self.assertIn(item.id, arms.PRICES)

    def test_class_kits_are_stocked_by_the_right_windehus_merchants(self):
        for job, kit in CLASS_KITS.items():
            for key in kit:
                keeper = arms.SMITH if CATALOG[key].slot == "weapon" else arms.ARMOURER
                self.assertIn(key, arms.stock(keeper, hero(job)))

    def test_what_a_chest_adds_always_suits_somebody(self):
        for job in (None, *JOBS):
            party, owned = [hero(job), hero("Seer", "Temur")], {}
            for _ in range(3):
                found = arms.fitting(party, owned)
                self.assertTrue(any(can_wear(p, CATALOG[found]) for p in party), found)
                self.assertNotIn(found, owned)
                owned[found] = 1
        everything = {item: 1 for item in arms.PRICES}
        self.assertIsNone(arms.fitting([hero("Saint")], everything))

    def test_the_chests_that_hold_one_exist(self):
        keys = {key for chests in (DEN_CHESTS, WATER_CHESTS, TOMB_CHESTS, CITY_CHESTS) for key, _ in chests.values()}
        self.assertLessEqual(arms.FINDS, keys)


class ShopTests(StoryCase):
    def smithy(self):
        self.room("weapons", (8, 6), "up")

    def test_harl_sells_once_he_has_said_his_piece(self):
        a = self.a
        self.water(**CLEAN)
        self.smithy()
        self.assertEqual(a.windehus.hint(a._facing_tile()), "TALK")
        self.assertIn("Harl", [person.name for person, _ in a.windehus.folk.values()])
        a._activate()
        self.assertIn("proper water", self.words())
        self.read()
        self.assertEqual((a.screen, a.arms_shop.keeper), ("arms_shop", arms.SMITH))
        a._back()
        self.assertEqual(a.screen, "game")
        self.assertFalse(a.canvas.find_withtag("arms_shop"))
        a._activate()                                                   # and again, for as long as they like
        self.read()
        self.assertEqual(a.screen, "arms_shop")

    def test_brisa_sells_once_she_has_said_her_piece(self):
        a = self.a
        self.room("armour", (9, 7), "up")
        a._activate()
        self.assertTrue(a.dialogue.active)
        self.read()
        self.assertEqual((a.screen, a.arms_shop.keeper), ("arms_shop", arms.ARMOURER))

    def test_pell_opens_general_goods_after_dialogue(self):
        a = self.a
        self.room("goods", (8, 6), "up")
        a._activate()
        self.assertTrue(a.dialogue.active)
        self.read()
        self.assertEqual((a.screen, a.trader.name), ("shop", "Pell"))
        self.assertEqual(a._shop_tabs(), ("SUPPLIES",))
        self.assertIn("Potion", a._shop_stock())
        self.assertNotIn("Greater Potion", a._shop_stock())

    def test_buying(self):
        a, shop = self.a, self.a.arms_shop
        a.party[0] = hero("Seer")
        a.party[1:] = []
        a.gold = 300
        shop.open(arms.SMITH)
        self.assertFalse(shop.clear)
        shop.selection = shop.items().index("omen_staff")
        shop.buy()                                                      # Harl can't quench it in that water
        self.assertEqual((a.gold, a.gear_inventory.get("omen_staff", 0)), (300, 0))
        shop.selection = shop.items().index("ruby_wand")
        shop.buy()
        self.assertIn("Press again", shop.feedback)
        shop.buy()                                                      # one wand is enough for one Seer: this puts it in hand
        self.assertEqual((a.gold, a.gear_inventory["ruby_wand"], worn_id(a.party[0], "weapon")), (180, 1, "ruby_wand"))
        shop.buy()
        self.assertIn("in hand already", shop.feedback)
        self.assertEqual((a.gold, a.gear_inventory["ruby_wand"]), (180, 1))
        self.water(**CLEAN)
        shop.selection = shop.items().index("omen_staff")
        shop.buy()
        self.assertEqual((a.gold, a.gear_inventory.get("omen_staff", 0)), (180, 0))
        self.assertIn("enough gold", shop.feedback)
        a.gold = 240
        shop.buy()
        self.assertEqual((a.gold, a.gear_inventory["omen_staff"]), (0, 1))
        self.assertEqual(weapon_element(a.party[0]), "fire")

    def test_the_page_says_what_it_would_change_and_that_is_what_changes(self):
        a, shop = self.a, self.a.arms_shop
        a.party[0] = hero("Ensifer")
        a.party[1:] = []
        a.gold = 500
        self.water(**CLEAN)
        shop.open(arms.SMITH)
        shop.selection = shop.items().index("flamecut_flamberge")
        shop.draw()
        promised = shop.changes("flamecut_flamberge")
        self.assertTrue(promised)
        shown = " ".join(a.canvas.itemcget(item, "text") for item in a.canvas.find_withtag(shop.TAG) if a.canvas.type(item) == "text")
        for stat, now, then in promised:
            self.assertIn(f"{stat} {now} > {then}", shown)
        shop.buy()
        shop.buy()
        self.assertEqual(worn_id(a.party[0], "weapon"), "flamecut_flamberge")
        self.assertEqual(shop.changes("flamecut_flamberge"), [])
        full = {short: stat for stat, short in arms.SHORT.items()}
        for stat, _, then in promised:
            self.assertEqual(stat_value(a.party[0], full[stat]), then)

    def test_a_piece_somebody_else_is_using_is_not_handed_over(self):
        a, shop = self.a, self.a.arms_shop
        a.party[:] = [hero("Seer", "Retri"), hero("Seer", "Temur")]
        a.gold, a.gear_inventory["ruby_wand"] = 0, 1
        a.party[0]["equipment"] = {"weapon": "ruby_wand"}
        shop.open(arms.SMITH)
        shop.change_tab(1)
        shop.selection = shop.items().index("ruby_wand")
        shop.buy()
        self.assertIn("enough gold", shop.feedback)                     # Temur needs one of his own
        self.assertIsNone(worn_id(a.party[1], "weapon"))

    def test_every_page_fits_its_frame(self):
        """Whoever it is for, and whatever they have in hand: the piece that would change most is the longest line."""
        a, shop = self.a, self.a.arms_shop
        a.party[:] = [hero(job, name) for job, name in zip(("Saint", "Riqizaurkeis", "Tidecaller", "Warden"),
                                                            ("Retri", "Temur", "Seren", "Larvel"))]
        for keeper in arms.TITLES:
            shop.open(keeper)
            for person in a.party:
                for shop.selection, item_id in enumerate(shop.items()):
                    slot = CATALOG[item_id].slot
                    def longest(worn):
                        person["equipment"] = {slot: worn.id}
                        return len(" ".join(f"{stat} {now} > {then}" for stat, now, then in shop.changes(item_id)))
                    worst = max((item for item in CATALOG.values() if item.slot == slot and can_wear(person, item)), key=longest)
                    person["equipment"] = {slot: worst.id}
                    shop.draw()
                    left, top, right, bottom = a.canvas.bbox(shop.TAG)
                    self.assertGreaterEqual((left, top), (a.canvas._value(129), a.canvas._value(87)))
                    self.assertLessEqual(right, a.canvas._value(831), (person["job"], item_id, worst.id))
                    self.assertLessEqual(bottom, a.canvas._value(485))
                    self.assertIn(shop.selection, [index for index, _ in shop._rows()])
                shop.change_tab(1)

    def test_keys_and_clicks(self):
        a, shop = self.a, self.a.arms_shop
        a.party[0] = hero("Saint")
        a.gold = 1000
        self.water(**CLEAN)
        shop.open(arms.SMITH)
        for step in range(3):
            shop.navigate("down", step)
        self.assertEqual(shop.selection, 3)
        index, y = shop._rows()[0]
        a._click(type("Event", (), {"x": a.canvas._value(300), "y": a.canvas._value(y)})())
        self.assertEqual(shop.selection, index)


del StoryCase
if __name__ == "__main__":
    unittest.main()
