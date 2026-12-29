"""The Mill Road: every tile of it can be walked, the road goes by everything that is optional, and it can be played from
the fields to the lit beacon and the pay at the mill, running and losing on the way included."""
from collections import deque
import json
from pathlib import Path
import random
import time
import unittest
from unittest.mock import Mock, patch

import pygame

import arms
from battle import (BattleModel, BattleScene, BRACKEN_RAM, CHAFF_HORNET, EncounterMeter, HARROW, HarrowBattle, HEDGE_HOWLER, mill_encounter,
                    MILL_COUNTRY, MILLSTONE_RAM, MillBattle, SORREL_WOLF, THISTLE_HORNET, WILD_GRASS)
import Caldrona_Lite
from equipment import item_for
import grassland
import mill_road
import mill_road_map as M
from research import initialize_research
import roost
from save_game import capture, SaveError, validate
from stats import TEMUR, member
from story_items import STORY_ITEMS
import test_battle_ui
import townsfolk
import traders
import windehus

ART = Path(mill_road.__file__).resolve().parent / "assets" / "mill-road"
SOLID = {M.TRADER} | M.BEAST | M.BY_THE_LIGHT


def reach(start, floor):
    seen, line = {start: 0}, deque([start])
    while line:
        x, y = line.popleft()
        for step in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if step in floor and step not in seen:
                seen[step] = seen[x, y] + 1
                line.append(step)
    return seen


def beside(tiles):
    return {spot for x, y in tiles for spot in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))}


class MillMapTests(unittest.TestCase):
    def test_every_tile_of_it_can_be_walked_to(self):
        for stair in (False, True):
            floor = M.floor(stair) - SOLID
            self.assertEqual(set(floor) - set(reach(M.FROM_FIELDS, floor)), set())
        shut = M.floor(False) - SOLID
        for spots in ({lamp} for lamp in M.LAMPS):
            self.assertTrue(beside(spots) & shut, spots)
        for spots in ({M.SHRINE}, {M.TRADER}, {M.WEST_GATE}, M.CHESTS, M.BEACON, M.CART, M.WAGON, M.TOWER, M.BEAST, M.BY_THE_LIGHT, M.STAIR_GATE):
            self.assertTrue(beside(spots) & shut, spots)
        for tile in M.SIGNS:
            self.assertTrue(beside([tile]) & shut, tile)
            self.assertNotIn(tile, M.floor(True))

    def test_the_road_goes_by_whatever_is_optional(self):
        """Nothing of the lamps, the beacon, the watch, the wagon or the hollow is in the way of getting to Windehus."""
        floor = M.floor(False) - SOLID
        self.assertLessEqual(set(M.ROAD) - M.TO_FIELDS - M.TO_TOWN, set(floor))
        for spots in (M.LAMPS, M.BEACON, M.WAGON, M.TOWER, M.BEAST, M.STAIR_GATE, [M.WEST_GATE]):
            self.assertFalse(set(M.ROAD) & set(spots))
        there = reach(M.FROM_FIELDS, floor)[M.FROM_TOWN]
        by_the_stair = reach(M.FROM_FIELDS, M.floor(True) - SOLID)[M.FROM_TOWN]
        self.assertGreater(there, 110)                                        # a road, and not a corridor
        self.assertLess(by_the_stair, there - 25)                              # and the stair is worth having

    def test_nobody_walks_round_the_three_on_the_road(self):
        for kind, box in M.AMBUSH.items():
            self.assertNotIn(M.FROM_TOWN, reach(M.FROM_FIELDS, M.floor(False) - SOLID - box), kind)

    def test_running_away_leaves_them_on_the_side_they_came_from(self):
        floor = M.floor(False) - SOLID
        for kind, box in M.AMBUSH.items():
            below, above = M.RETREAT[kind]
            south, north = reach(M.FROM_FIELDS, floor - box), reach(M.FROM_TOWN, floor - box)
            self.assertIn(below, south, kind)
            self.assertIn(above, north, kind)
            for tile in box & floor:
                if beside([tile]) & set(south):                               # where they step into it from below
                    self.assertEqual(M.way_back(kind, tile), below, (kind, tile))
                elif beside([tile]) & set(north):
                    self.assertEqual(M.way_back(kind, tile), above, (kind, tile))
        for kind in ("wagon", "beast"):
            self.assertIn(M.RETREAT[kind][0], floor)

    def test_the_mountain_stays_between_here_and_home(self):
        """Retri's town is the other side of the ridge. To the east there is only rock, all the way up."""
        for y in range(M.HEIGHT):
            for x in range(66, M.WIDTH):
                self.assertEqual(M.at(x, y), "B", (x, y))
        self.assertEqual(M.TO_FIELDS_EAST + min(x for x, _ in grassland.TOWN_ROAD), min(x for x, _ in M.TO_FIELDS))

    def test_nothing_comes_near_a_lit_road(self):
        self.assertTrue(all(M.odds(tile, (), True) == 0 for tile in M.ROAD))
        dark = [M.odds(tile) for tile in M.floor(False)]
        self.assertGreater(max(dark), 0)

    def test_every_lamp_keeps_its_own_stretch_of_the_road(self):
        """Filling one does something there and then, and all ten do for the road what the beacon does."""
        risky = {tile for tile in M.ROAD if M.odds(tile)}
        kept = [{tile for tile in risky if not M.odds(tile, (n,))} for n in range(len(M.LAMPS))]
        for n, tiles in enumerate(kept):
            self.assertGreaterEqual(len(tiles), 2, n)
            self.assertLess(len(tiles), len(risky) / 2, n)
        self.assertEqual(sum(map(len, kept)), len(risky))                       # each bit of road is one lamp's and no other's
        self.assertEqual(set().union(*kept), risky)
        self.assertGreater(M.odds((26, 45), range(10)), 0)                      # out in the long grass it's still the long grass

    def test_the_prints_go_from_the_beacon_to_where_he_is(self):
        floor = M.floor(True) | M.BEAST
        for name, x, y in mill_road.PRINTS:
            self.assertIn((x // 16, y // 16), floor)
            self.assertTrue((ART / f"{name}.png").is_file(), name)
        (_, x, y), (_, u, v) = mill_road.PRINTS[0], mill_road.PRINTS[-1]
        self.assertLess(max(abs(x // 16 - 35), abs(y // 16 - 36)), 3)
        self.assertIn((u // 16, v // 16 - 1), M.box(6, 8, 11, 12))
        self.assertGreater(len(mill_road.PRINTS), 30)

    def test_what_is_saved_is_checked(self):
        fresh = M.fresh_progress()
        self.assertTrue(M.valid_progress(fresh))
        lamps = list(range(len(M.LAMPS)))
        # One from when lighting the beacon lit all ten, and one from now, when it doesn't.
        self.assertTrue(M.valid_progress({**fresh, "stone": True, "lamps": lamps, "beacon": True, "stair": True, "paid": 11}))
        self.assertTrue(M.valid_progress({**fresh, "stone": True, "lamps": [4], "beacon": True, "stair": True, "paid": 1}))
        for wrong in ({"lamps": [0, 0]}, {"lamps": [10]}, {"paid": 1}, {"beacon": True}, {"stair": True}, {"goods": "returned"},
                      {"goods": "found"}, {"chests": ["none"]}, {"cart": 1}, {"read": "x"}, {"stone": True, "beacon": True, "paid": 2}):
            self.assertFalse(M.valid_progress({**fresh, **wrong}), wrong)
        self.assertFalse(M.valid_progress(None))

    def test_its_pictures_are_the_size_of_the_map(self):
        for name in ("ground", *(f"water-{n}" for n in range(6))):
            self.assertEqual(pygame.image.load(str(ART / f"{name}.png")).get_size(), (M.WIDTH * 16, M.HEIGHT * 16), name)


class MillArtTests(unittest.TestCase):
    def test_the_path_to_the_watchtower_comes_to_the_middle_of_its_door(self):
        art = Path(mill_road.__file__).with_name("assets") / "mill-road"
        tower = pygame.image.load(str(art / "watchtower.png"))
        dark = [x for x in range(15, 38) if sum(tower.get_at((x, 60))[:3]) < 130]
        door = (min(dark) + max(dark) + 1) / 2
        self.assertAlmostEqual(974 + door, 62 * 16 + 8, delta=1)
        ground = pygame.image.load(str(art / "ground.png"))
        for y in range(38, 44):
            r, g, _, _ = ground.get_at((62 * 16 + 8, y * 16 + 8))
            self.assertGreater(r, g, y)


class MillVisitTests(unittest.TestCase):
    def setUp(self):
        self.case = test_battle_ui.BattleIntegrationTests()
        self.case.setUp()
        self.addCleanup(self.case.tearDown)
        a = self.a = self.case.app
        a._play_music, a._play_sfx = Mock(), Mock()
        a.grass_intro_seen = a.route_map = a.cordon_open = True
        a.encounters.step = Mock(return_value=False)
        a._recruit(member("Temur", TEMUR))
        a.temur_story = "joined"
        a.cave_story.update(rider_seen=True, rider_home=True)
        a._change_area(True)
        self.town, self.road = a.windehus, a.windehus.road

    # --- driving it ----------------------------------------------------------------------------------------------------
    def go(self, from_town=False, **progress):
        a = self.a
        if progress or "mill_road" in a.cave_story:
            a.cave_story["mill_road"] = {**M.fresh_progress(), "entered": True, **progress}
        if self.town.underground:
            self.town.underground.leave()
        self.town._go_under(lambda: self.road.enter(from_town), town=False)
        self.settle()

    def settle(self, limit=30):
        a = self.a
        until = time.monotonic() + limit
        while time.monotonic() < until:
            if a.dialogue.active:
                a._activate()
            elif a.screen == "level_scene":
                a._scene_host().hurry_scene()
            else:
                return
            self.case.tick()
        self.fail(f"still {a.screen} after {limit} s")

    def stand(self, x, y, way="up"):
        a = self.a
        a.x, a.y, a.direction = (x + .5) * 16, (y + .5) * 16, way
        a.held_direction = a.field_step = None
        a._area_step_latch = False
        a._update_world(force=True)

    def step(self, way):
        a = self.a
        a.keys, a.next_step_at = {way}, 0
        self.case.tick()
        a._finish_field_step()
        a.keys = set()
        self.case.tick()

    def press(self, x, y, way="up"):
        self.stand(x, y, way)
        said = []
        with patch.object(self.road, "say", side_effect=lambda *lines, then=None, say=self.road.say: (said.extend(lines), say(*lines, then=then))):
            self.a._activate()
            self.settle()
        return " ".join(text for _, text in said)

    def by(self, tile):
        """A free tile beside this one, and the way to face from it."""
        x, y = tile
        for spot, way in (((x, y + 1), "up"), ((x + 1, y), "left"), ((x - 1, y), "right"), ((x, y - 1), "down")):
            if spot in self.road.floor:
                return *spot, way
        self.fail(tile)

    def fight(self, outcome):
        a = self.a
        self.assertEqual(a.screen, "battle_in")
        until = time.monotonic() + 8
        while a.screen == "battle_in" and time.monotonic() < until:
            self.case.tick()
        model = a.battle.model
        model.outcome = outcome
        a._finish_battle(outcome)
        while a.screen == "battle_out" and time.monotonic() < until:
            self.case.tick()
        return model

    def meet(self, kind, tile):
        self.stand(*tile)
        self.assertTrue(self.road.on_step(tile), kind)
        self.settle()

    # --- what there is to do ---------------------------------------------------------------------------------------------
    def test_from_the_fields_to_the_town_and_back(self):
        a = self.a
        self.go()
        self.assertEqual((a._world_tile(), a.direction), (M.FROM_FIELDS, "up"))
        self.assertTrue(self.road.progress["entered"])
        self.assertEqual(self.road.location(), "The Mill Road \u00b7 Wild Grass")
        self.assertIn("Follow the road to Windehus", self.road.objective())
        self.assertIn("0 of 10", self.road.objective())
        self.assertEqual(a._area_music(), Caldrona_Lite.GOLDENLANDS_MUSIC)
        self.stand(M.FROM_TOWN[0], 1)
        self.step("up")
        self.assertFalse(self.road.inside)
        self.assertEqual(a._world_tile(), windehus.ARRIVAL)
        self.town.go_down_the_road()
        self.assertEqual((a._world_tile(), a.direction), (M.FROM_TOWN, "down"))
        self.stand(M.FROM_FIELDS[0], M.HEIGHT - 2, "down")
        self.step("down")
        self.assertFalse(a.in_town)
        self.assertEqual(a._world_tile(), mill_road.FIELD_DOORSTEP)

    def test_one_who_has_long_been_to_windehus_is_not_told_he_is_on_his_way_there(self):
        a = self.a
        a.cave_story["mill_reunion"] = True
        say, said = self.road.say, []
        with patch.object(self.road, "say", side_effect=lambda *lines, then=None: (said.extend(text for _, text in lines), say(*lines, then=then))):
            self.town.go_down_the_road()
            self.settle()
        said = " ".join(said)
        self.assertIn("I told Branto", said)
        self.assertNotIn("bearings", said)
        self.assertNotIn("Follow the road", self.road.objective())

    def test_the_trader_on_the_cart(self):
        a, road = self.a, self.road
        self.go()
        self.assertEqual(len(road.waiting["cart"]), 2)
        self.assertIsNone(road._thing(M.TRADER))                              # they are up on the cart
        self.assertIn(M.TRADER, road.floor)
        self.meet("cart", (37, 41))
        model = self.fight("fled")
        self.assertIsInstance(model, MillBattle)
        self.assertEqual([foe.name for foe in model.enemies], ["Sorrel Wolf", "Thistle Hornet"])
        self.settle()
        self.assertFalse(road.progress["cart"])
        self.assertEqual(a._world_tile(), M.RETREAT["cart"][0])
        self.assertEqual(len(road.waiting["cart"]), 2)                        # and they are still there
        self.meet("cart", (37, 41))
        self.fight("victory")
        self.settle()
        self.assertTrue(road.progress["cart"])
        self.assertEqual((a.screen, a.trader), ("shop", traders.COBB))
        self.assertEqual(set(road.waiting), {"ram", "pack"})                  # those two have gone
        self.assertEqual(len(road.movers), 2)
        self.assertNotIn(M.TRADER, road.floor)
        self.assertFalse(road.on_step((37, 41)))
        # Cobb only sells: there is one page to the shop, whichever way they turn it.
        a.gold = 50
        for turn in (1, -1):
            a._change_shop_tab(turn)
            self.assertEqual(a.shop_tab, 0)
        texts = [a.canvas.itemcget(i, "text") for i in a.canvas.find_withtag("shop") if a.canvas.type(i) == "text"]
        self.assertIn("SUPPLIES", texts)
        self.assertNotIn("SELL LOOT", texts)
        before = a.potions
        a._buy_supply()
        self.assertEqual((a.potions, a.gold), (before + 1, 40))

    def test_whoever_is_beaten_wakes_on_the_road(self):
        a, road = self.a, self.road
        self.go()
        self.meet("cart", (37, 41))
        self.fight("defeat")
        self.settle()
        self.assertTrue(road.inside)
        self.assertFalse(road.progress["cart"])
        self.assertIn(a._world_tile(), road.floor - M.AMBUSH["cart"] | {M.RESUME})
        self.assertTrue(all(person["hp"] > 0 for person in a.party))

    def test_the_ram_and_the_pack_want_moving(self):
        road = self.road
        for kind, tile, foes in (("ram", (14, 27), ["Millstone Ram"]), ("pack", (29, 19), ["Hedge Howler", "Chaff Hornet", "Sorrel Wolf"])):
            self.go(cart=True)
            self.meet(kind, tile)
            self.assertEqual([foe.name for foe in self.fight("victory").enemies], foes)
            self.settle()
            self.assertTrue(road.progress[kind])
            self.assertFalse(road.on_step(tile))
            self.assertEqual(self.a.screen, "game")

    def test_ten_lamps_lit_and_paid_for(self):
        a, road = self.a, self.road
        self.go(cart=True, ram=True, pack=True)
        said = []
        for n, lamp in enumerate(M.LAMPS):
            self.assertEqual(road.hint(lamp), "LIGHT")
            a._play_sfx.reset_mock()
            said.append(self.press(*self.by(lamp)))
            self.assertIn(road.notes[n], [call.args[0] for call in a._play_sfx.call_args_list])       # each a note higher than the last
            self.assertIsNone(road.hint(lamp))
            self.assertEqual(len(road.progress["lamps"]), n + 1)
        self.assertTrue(all(said))
        self.assertEqual(len(set(said)), 10)                                  # and every one of them has something to say
        self.assertIn("Find the beacon's stone", road.objective())
        self.assertEqual(mill_road.mill_owes(a), (10, False, 250))
        gold = a.gold
        lines = mill_road.mill_pays(a, "Tobin")
        self.assertEqual(a.gold - gold, 250)
        self.assertIn("10 lamps", " ".join(text for _, text in lines))
        self.assertEqual(a.gear_inventory.get(mill_road.GLASS), 1)
        self.assertEqual(mill_road.mill_owes(a), (0, False, 0))
        self.assertFalse(mill_road.mill_settles(a))
        road.record("stone")
        road._light_the_beacon()
        self.settle()
        self.assertEqual(mill_road.mill_owes(a), (0, True, 100))
        mill_road.mill_pays(a, "Tobin")
        self.assertEqual(a.gold - gold, 350)
        self.assertFalse(mill_road.mill_settles(a))
        self.assertEqual(a.gear_inventory.get(mill_road.GLASS), 1)
        self.assertTrue(M.valid_progress(road.progress))

    def test_the_beacon_does_not_do_the_lamplighters_job_for_him(self):
        """It wakes the ones that are dark, blue. The mill pays for the gold ones, and a blue one can still be filled."""
        a, road = self.a, self.road
        self.go(cart=True, stone=True, lamps=[4])
        road._light_the_beacon()
        self.settle()
        self.assertEqual(road.progress["lamps"], [4])
        self.assertEqual({road._flame(n) for n in range(10) if n != 4}, {"lamp-blue"})
        self.assertEqual(road._flame(4), "lamp")
        self.assertEqual(mill_road.mill_owes(a), (1, True, 125))
        self.assertIn("1 of 10", road.objective())
        lamp = M.LAMPS[5]
        self.assertEqual(road.hint(lamp), "LIGHT")
        self.assertIn("gold", self.press(*self.by(lamp)))
        self.assertEqual(road._flame(5), "lamp")
        self.assertEqual(mill_road.mill_owes(a), (2, True, 150))
        self.assertFalse(mill_road.glass_owed(a))
        for n in set(range(10)) - {4, 5}:
            self.press(*self.by(M.LAMPS[n]))
        self.assertTrue(mill_road.glass_owed(a))
        self.assertNotIn("Road lamps", road.objective())

    def test_nothing_stands_in_the_road_once_the_beacon_burns(self):
        """They are told that nothing will come near it. The pack at the top of the stair used not to have heard."""
        self.go(cart=True, stone=True)
        self.assertEqual(set(self.road.waiting), {"ram", "pack"})
        self.road._light_the_beacon()
        self.settle()
        self.assertFalse(self.road.waiting)
        for kind in ("ram", "pack"):
            self.assertFalse(any(self.road.on_step(tile) for tile in M.AMBUSH[kind] & self.road.floor if tile[1] > 11), kind)
        self.assertEqual(self.a.screen, "game")
        self.assertFalse([mover for mover in self.road.movers if mover.shown])

    def test_a_party_that_has_been_further_is_let_by(self):
        a, road = self.a, self.road
        self.go()
        a.level = mill_road.STRONG
        for kind, tile in (("cart", (37, 41)), ("ram", (14, 27)), ("pack", (29, 19))):
            self.stand(*tile)
            self.assertTrue(road.on_step(tile), kind)
            self.settle()
            self.assertTrue(road.progress[kind], kind)
            self.assertNotEqual(a.screen, "battle_in")
            if a.screen == "shop":
                a.screen = "game"
        self.press(16, 44, "down")
        self.press(16, 44, "down")
        self.assertEqual((a.screen, road.progress["goods"]), ("game", "found"))
        self.press(9, 11)
        self.press(9, 11)
        self.assertEqual((a.screen, road.progress["stone"], a.gear_inventory.get("harrow_tuft")), ("game", True, 1))
        self.assertLessEqual(set(M.BEAST), road.floor)
        self.assertTrue(M.valid_progress(road.progress))

    def test_they_can_rest_against_him(self):
        a = self.a
        self.go(cart=True, stone=True, beacon=True)
        a.party[0]["hp"] = a.hp = 1
        x, y = min(M.BY_THE_LIGHT)
        self.assertEqual(self.road.hint((x, y)), "REST")
        self.press(x, y + 1)
        self.assertEqual(a.screen, "bunk_rest")
        a.bunk_rest.finish()
        self.settle()
        self.assertEqual((a.screen, a.hp), ("game", a.party[0]["max_hp"]))

    def test_the_river_is_as_clean_as_the_well(self):
        a, road = self.a, self.road
        self.go()
        tile = 56, 47
        self.assertIn(tile, M.ROAD)
        a.meadow_wind = Mock(living=True)
        for clear, words in ((False, "old tea"), (True, "every stone")):
            with patch.object(self.town.deep, "foul", return_value=not clear), patch.object(road, "say") as say:
                self.assertTrue(road.on_step(tile))
                self.assertIn(words, " ".join(text for _, text in say.call_args.args))
                self.assertFalse(road.on_step(tile))

    def test_what_is_worn_out_of_the_first_lamp_keeps_half_of_them_off(self):
        a = self.a
        self.go()
        for worn in (False, True):
            if worn:
                a._receive_loot(mill_road.GLASS, 1)
                a.party[0].setdefault("equipment", {})["accessory"] = mill_road.GLASS
            a._roll_field_encounter((26, 45))
            self.assertEqual(a.encounters.step.call_args.kwargs["kept_off"], worn)
        meter = EncounterMeter(random.Random(3), safe_steps=0)
        often, half = (sum(meter.step(.2, kept_off=off) for _ in range(4000)) for off in (False, True))
        self.assertAlmostEqual(half / often, .5, delta=.08)

    def test_the_miller_knows_more_about_the_cold_than_he_says(self):
        a = self.a
        for knows, words in ((False, "draughts"), (True, "Red's the warm one")):
            a.cave_story["call_stone_lead"] = knows
            self.go(cart=True, stone=True, beacon=True)
            self.assertIn(words, " ".join(text for _, text in mill_road.mill_pays(a, "Tobin")))

    def test_the_miller_pays_when_he_is_next_spoken_to(self):
        a = self.a
        self.go(lamps=[0, 1, 2])
        self.town.surface((44, 0))
        a.cave_story.update(mill_reunion=True)
        gold = a.gold
        with patch.object(self.town, "_owed_talk", return_value=False):
            self.town.talk_to_miller()
        self.settle()
        self.assertEqual(a.gold - gold, 75)
        self.town.talk_to_miller()
        self.settle()
        self.assertEqual(a.gold - gold, 75)

    def test_the_stone_the_beacon_and_the_stair(self):
        a, road = self.a, self.road
        self.go(cart=True, ram=True, pack=True, lamps=[4])
        self.assertIn("SHUT", self.press(31, 30))
        self.assertFalse(road.progress["stair"])
        self.assertIn("nothing in it", self.press(37, 36, "left"))
        self.assertIn("HARROW", self.press(63, 37))
        x, y = 9, 11
        self.assertEqual(road.hint((x, y - 1)), "LOOK")
        self.press(x, y)
        self.assertEqual(road.hint((x, y - 1)), "TAKE THE STONE")
        self.press(x, y)
        self.assertIsInstance(self.fight("fled"), HarrowBattle)
        self.settle()
        self.assertFalse(road.progress["stone"])
        self.assertEqual(a._world_tile(), M.RETREAT["beast"][0])
        self.press(x, y)
        self.fight("victory")
        self.settle()
        self.assertTrue(road.progress["stone"])
        held = {item.name for item in STORY_ITEMS if item.held(a, a.cave_story)}
        self.assertIn("The Beacon's Stone", held)
        self.assertLessEqual(set(M.BEAST), road.floor)                        # his bed is empty
        self.assertIn("Put the stone back", road.objective())
        self.press(37, 36, "left")
        progress = road.progress
        self.assertTrue(progress["beacon"])
        self.assertEqual(progress["lamps"], [4])
        self.assertTrue(M.valid_progress(progress))
        self.assertFalse(set(M.BY_THE_LIGHT) & road.floor)
        self.assertEqual(road.odds(M.ROAD[20]), 0)
        self.assertEqual(road.hint((31, 29)), "UNLOCK")
        self.press(31, 30)
        self.assertTrue(progress["stair"])
        self.assertLessEqual(M.STAIR_GATE, road.floor)
        self.assertNotIn("The Beacon's Stone", {item.name for item in STORY_ITEMS if item.held(a, a.cave_story)})

    def test_cobbs_goods_end_up_on_brisas_shelves(self):
        a, road = self.a, self.road
        self.go(cart=True)
        shop = a.arms_shop
        shop.keeper, wares = arms.ARMOURER, lambda: set(arms.stock(arms.ARMOURER, a.party[0], mill_road.goods_for_sale(a)))
        self.assertFalse(wares() & set(arms.OFF_THE_WAGON))
        self.press(16, 44, "down")
        self.press(16, 44, "down")
        self.assertEqual([foe.name for foe in self.fight("victory").enemies], ["Thistle Hornet"] * 3)
        looks = lambda key: a.canvas.itemcget(road.items[key], "image")
        self.assertEqual(looks("wagon"), str(road.scaled("wagon-bare")))       # its wheel comes away with them
        self.settle()
        self.assertEqual(road.progress["goods"], "found")
        self.assertEqual(looks("cart"), str(road.scaled("cart")))
        self.assertIn("Cobb's Goods", {item.name for item in STORY_ITEMS if item.held(a, a.cave_story)})
        gold = a.gold
        self.press(29, 40)
        self.assertEqual(road.progress["goods"], "returned")
        self.assertEqual(looks("cart"), str(road.scaled("cart-mended")))
        self.assertEqual(a.gold - gold, mill_road.COBB_PAY)
        self.assertIs(a.trader, traders.COBB_TO_FRIENDS)                       # his cart is mended, and so are his prices
        self.assertTrue(all(price < traders.COBB.supplies[name][0] for name, (price, _) in a.trader.supplies.items()))
        a.screen = "game"
        self.assertIn("mule", self.press(29, 40))
        a.screen = "game"
        self.assertNotIn("mule", self.press(29, 40))
        self.assertLessEqual(set(arms.OFF_THE_WAGON), wares())
        for key in arms.OFF_THE_WAGON:
            self.assertIn(key, arms.PRICES)
            self.assertIsNotNone(item_for(key))

    def test_nothing_is_scaled_as_scenery_that_is_not(self):
        """In a big window a picture on the scenery's grid keeps one dot in three each way. Anything else marked so loses some."""
        c, w = self.a.canvas, self.a.windehus
        self.go()
        for kind in mill_road.WAITING:
            for beast in {spot[0] for spot in mill_road.WAITING[kind]}:
                self.road._frames(beast)
        self.road.leave()
        w._go_under(w.drovers.enter, town=False)
        whole = {str(image): image for image in (*self.road.art.values(), *w.drovers.art.values(), *w.drovers.men.values(),
                                                 *(i for ways in self.road.beasts.values() for way in ways.values() for i in way))}
        self.assertTrue(w.drovers.men and self.road.beasts)
        for name in c._grid & set(whole):
            image = whole[name]
            looks = lambda picture: picture.tk.call(picture, "data", "-format", "ppm")
            self.assertEqual(looks(image), looks(image.subsample(3).zoom(3)), (image.width(), image.height()))

    def test_the_town_talks_about_it_once(self):
        a = self.a
        self.go(cart=True, lamps=list(range(10)), stone=True)
        for key in townsfolk.FROM_THE_ROAD:
            self.assertIn(key, townsfolk.BY_KEY)
            self.assertIsNone(mill_road.news(a, key))
        self.road.record("beacon", "wagon", goods="returned")
        for key, (_, lines) in townsfolk.FROM_THE_ROAD.items():
            self.assertTrue(all(len(line) < 160 for line in lines))
            self.assertEqual(mill_road.news(a, key), lines)
            self.assertIsNone(mill_road.news(a, key))
        self.assertIsNone(mill_road.news(a, "baker"))
        self.assertTrue(M.valid_progress(self.road.progress))

    def test_the_chest_by_the_watch(self):
        self.go(cart=True)
        self.press(64, 39)
        self.assertEqual(self.a.gear_inventory.get("watchmans_compass"), 1)
        self.press(64, 39)
        self.assertEqual(self.a.gear_inventory.get("watchmans_compass"), 1)

    def test_the_road_home_is_only_the_long_way(self):
        """It was the end Retri came in by that fell in. Nobody says the way out to Sunrest is shut."""
        self.go(cart=True)
        x, y = M.WEST_GATE
        for story, words in (({}, "once the lamps are lit"), ({"mill_reunion": True}, "The mill has its bearings"),
                             ({"mill_reunion": True, "call_stone_lead": True}, "what's upriver")):
            self.a.cave_story.update(story)
            self.assertIn(words, self.press(x + 1, y, "left"))
        self.assertNotIn(M.WEST_GATE, self.road.floor)
        with patch.object(self.road, "say") as say:
            self.assertTrue(self.road.on_step((61, 44)))
        self.assertIn("your end that came down", " ".join(text for _, text in say.call_args.args))

    def test_every_word_of_it_fits_without_temur(self):
        """He may have been left behind. Nobody then answers him, and there is still something said."""
        a = self.a
        a.party[:] = a.party[:1]
        self.go()
        self.assertTrue(self.road.progress["entered"])
        self.assertFalse(self.road.on_step((43, 8)))                          # the hay is his
        for name, value in vars(mill_road).items():
            if name.isupper() and isinstance(value, tuple) and value and isinstance(value[0], tuple) and len(value[0]) == 2 \
                    and all(isinstance(part, str) for part in value[0]):
                self.assertTrue([who for who, _ in value if who != "Temur"] or name == "NEARLY_THERE", name)

    def test_saving_and_coming_back_to_it(self):
        a, road = self.a, self.road
        self.go(cart=True, lamps=[0, 3], read=["cart"])
        x, y = M.SHRINE
        self.stand(x, y + 1)
        self.assertEqual(road.hint(M.SHRINE), "SAVE")
        state = json.loads(json.dumps(capture(a)))
        self.assertEqual(state["below"], "mill_road")
        validate(state)
        self.town.surface((56, 57))
        self.assertFalse(road.inside)
        a._load_journey(state)
        road = a.windehus.road
        self.assertTrue(road.inside and a.in_town)
        self.assertEqual(a._world_tile(), (x, y + 1))
        self.assertEqual(road.progress["lamps"], [0, 3])
        self.assertFalse("cart" in road.waiting)
        state["cave_story"]["mill_road"]["lamps"] = [0, 0]
        with self.assertRaises(SaveError):
            validate(state)
        del state["cave_story"]["mill_road"]                                   # one from before there was a road
        validate(state)
        a._load_journey(state)
        self.assertEqual(a.windehus.road.progress, M.fresh_progress())

    def test_birds_like_it_and_arrive_in_a_line(self):
        self.go()
        self.assertTrue(roost.rideable(self.a))
        self.assertEqual(self.a.roost.here(), "mill road")
        # Three of them, two tiles apart, all behind whoever leads, at either end and down in the fields.
        for (x, y), way in ((M.FROM_FIELDS, 1), (M.FROM_TOWN, -1)):
            for n in range(5):
                self.assertIn((x, y + way * n), M.floor(False) | M.TO_TOWN)
        x, y = mill_road.FIELD_DOORSTEP
        self.assertTrue(all((x, y - n) in grassland.ROAD for n in range(5)))

    def test_everybody_here_has_a_face_in_the_order_of_turns(self):
        for foe in (*WILD_GRASS, *MILL_COUNTRY, HARROW):
            self.assertIsNotNone(self.a.battle._foe_face(foe.name), foe.name)

    def test_korwards_map_shows_the_way_and_where_they_are(self):
        a = self.a
        self.stand(20, 18)
        self.assertEqual(a.cordon._on_the_map(), (M.TO_FIELDS_EAST + 20.5, M.HEIGHT + 18.5))
        a.cordon.show_map()
        texts = {a.canvas.itemcget(i, "text") for i in a.canvas.find_withtag("windehus_map") if a.canvas.type(i) == "text"}
        self.assertLessEqual({"WINDEHUS", "BEACON", "SUNREST"}, texts)
        self.assertLess(len(a.canvas.find_withtag("windehus_map")), 900)
        a.cordon.close_map()
        self.go()
        self.assertEqual(a.cordon._on_the_map(), (56.5, 53.5))
        self.town.surface((44, 0))
        self.assertIsNone(a.cordon._on_the_map())


def hero(name="Retri", hp=150):
    return {"name": name, "hp": hp, "max_hp": 150, "mp": 10, "max_mp": 10, "strength": 14, "defense": 6, "magic": 8, "magic_defense": 6,
            "agility": 12, "luck": 6, "evasion": 0, "accuracy": 200, "level": 9}


class MillBattleTests(unittest.TestCase):
    def foes(self, *kinds, party=None):
        return MillBattle(list(kinds), party=party or [hero(), hero("Temur")], rng=random.Random(4), status_rng=random.Random(4))

    def turn(self, model, index=0):
        """This one has its turn, whatever the order says."""
        model.ctb = None
        model._reply(index)
        return model.message

    def test_a_ram_says_who_it_is_after_and_waits_for_them(self):
        m = self.foes(BRACKEN_RAM)
        m.enemy_turns[0] = 1
        self.assertIs(m.next_enemy_skill(0), m.HEAD_DOWN)
        m._reply(0)
        who, answered = m.aims[0]
        self.assertFalse(answered)
        name = m.party[who]["name"]
        self.assertIn(name, m.tell())
        self.assertIn(name, m.enemy_intent(0))
        m.ctb = Mock()
        self.assertIsNot(m.next_enemy_skill(0), m.CHARGE)                      # not before they have had a turn
        m.aims[0][1] = True
        self.assertIs(m.next_enemy_skill(0), m.CHARGE)

    def test_a_charge_met_with_a_guard_leaves_it_seeing_stars(self):
        hurt = {}
        for guard in (False, True):
            m = self.foes(MILLSTONE_RAM)
            m.aims[0] = [0, True]
            if guard:
                m.guarded.add(0)
            self.turn(m)
            hurt[guard] = 150 - m.party[0]["hp"]
            self.assertEqual(0 in m.dazed, guard)
            self.assertFalse(m.aims)
        self.assertGreater(hurt[False], hurt[True])
        self.assertIn("seeing stars", m.tell())
        before = m.health[0]
        m.target = 0
        m._hit_target(20)
        dazed = before - m.health[0]
        m.dazed.clear()
        before = m.health[0]
        m._hit_target(20)
        self.assertGreater(dazed, before - m.health[0])
        m.dazed.add(0)
        self.assertIs(m.next_enemy_skill(0), m.DAZED)
        self.turn(m)
        self.assertFalse(m.dazed)

    def test_a_wolf_runs_down_whoever_is_worst_hurt(self):
        m = self.foes(SORREL_WOLF, party=[hero(), hero("Temur", 40)])
        with patch.object(m, "next_enemy_skill", return_value=m.RUN_DOWN):
            self.assertIn("Temur", m.enemy_intent(0))
            self.turn(m)
        self.assertEqual(m.party[0]["hp"], 150)
        self.assertLess(m.party[1]["hp"], 40)

    def test_a_howler_calls_one_friend_once(self):
        m = self.foes(HEDGE_HOWLER, CHAFF_HORNET)
        self.assertEqual(m.health[2], 0)
        gold = m.gold_reward
        m.enemy_turns[0] = 1
        self.assertIs(m.next_enemy_skill(0), m.HOWL)
        m._reply(0)
        self.assertEqual(m.health[2], SORREL_WOLF.hp)
        self.assertEqual(m.gold_reward - gold, SORREL_WOLF.gold)
        self.assertFalse(m.can_howl)
        m.health[2] = 0
        self.assertFalse(m.can_howl)
        alone = self.foes(HEDGE_HOWLER, party=[hero()])
        self.assertFalse(alone.can_howl)                                       # not on somebody by himself

    def test_it_is_won_whether_or_not_anybody_answered(self):
        m = self.foes(HEDGE_HOWLER)
        m.health[0] = 0
        m._check_outcome()
        self.assertEqual(m.outcome, "victory")

    def test_what_is_met_in_the_grass_suits_the_country(self):
        rng = random.Random(3)
        for upper, kinds in ((False, WILD_GRASS), (True, MILL_COUNTRY)):
            for size in (1, 2, 3):
                for _ in range(30):
                    foes = mill_encounter(rng, size, upper)
                    self.assertTrue(1 <= len(foes) <= size + 1)
                    self.assertLessEqual({foe.name for foe in foes}, {foe.name for foe in kinds})
        self.assertLess(max(foe.level for foe in WILD_GRASS), min(foe.level for foe in MILL_COUNTRY))


class HarrowTests(unittest.TestCase):
    def setUp(self):
        self.m = HarrowBattle(party=[hero(), hero("Temur")], rng=random.Random(4), status_rng=random.Random(4))
        self.m.ctb = None

    def test_he_crouches_before_he_pounces_and_a_guard_knocks_him_flat(self):
        m = self.m
        m.beat = 2
        m._reply(0)
        who = m.mark
        self.assertIn(m.party[who]["name"], m.tell())
        self.assertIn("Pounce", m.enemy_intent(0))
        m.guarded.add(who)
        before = m.party[who]["hp"]
        m._reply(0)
        self.assertLess(m.party[who]["hp"], before)
        self.assertGreater(m.party[who]["hp"], 0)
        self.assertTrue(m.flat)
        self.assertIs(m.next_enemy_skill(0), m.SPRAWLED)
        m._reply(0)
        self.assertFalse(m.flat)

    def test_he_goes_back_to_the_stone_twice_and_can_be_driven_off_it(self):
        m = self.m
        m.health[0] = HARROW.hp * 59 // 100
        m._reply(0)
        self.assertTrue(m.curled)
        before = m.health[0]
        m._reply(0)
        self.assertGreater(m.health[0], before)
        m._hit_target(300, include_mark=False)
        self.assertTrue(m.driven_off)
        m._reply(0)
        self.assertFalse(m.curled)
        self.assertTrue(m.flat)
        m._reply(0)
        m.health[0] = HARROW.hp * 29 // 100
        m._reply(0)
        self.assertTrue(m.curled)
        for _ in range(m.WARMS):
            m._reply(0)
        self.assertFalse(m.curled)                                             # he gets up by himself
        m.health[0] = 1
        self.assertIsNot(m.next_enemy_skill(0), m.CURL)                        # and doesn't go back for ever


if __name__ == "__main__":
    unittest.main()
