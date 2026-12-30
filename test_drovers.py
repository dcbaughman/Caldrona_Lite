"""The Drovers' Road: every tile of it can be walked, each tower has its own way of being lit, and it can be played from
the old gate to the last page of the ledger, losing on the way included."""
from collections import deque
from itertools import product
import json
from pathlib import Path
import time
import unittest
from unittest.mock import Mock, patch

import pygame

import Caldrona_Lite
from battle import BattleModel, BURR, DROVER, DroverBattle, TICK
import drovers_map as M
import drovers_road
from research import initialize_research
import roost
import roost_board
from save_game import capture, SaveError, validate
from stats import SEREN, TEMUR, member
import test_battle_ui
import tomb_map

ART = Path(drovers_road.__file__).resolve().parent / "assets" / "drovers"
ANSWER = "\\\\//\\"


def posts():
    return {spot for x, y in (tile for _, tile in M.POSTS.values()) for spot in ((x, y), (x + 1, y))}


def reach(start, floor):
    seen, line = {start}, deque([start])
    while line:
        x, y = line.popleft()
        for step in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if step in floor and step not in seen:
                seen.add(step)
                line.append(step)
    return seen


class DroversMapTests(unittest.TestCase):
    def test_fixed_rewards_buy_the_first_ramoa_without_random_fights(self):
        gold = BattleModel([BURR, TICK]).gold_reward + DroverBattle().gold_reward
        gold += sum(value for _, (kind, value, _) in M.CHESTS.values() if kind == "gold")
        self.assertEqual(gold, roost.COATS["cream"].price)

    def test_every_tile_of_it_can_be_walked_to(self):
        solid = posts() | set(M.CAMP) | {tile for _, tile, _ in M.RUSTLERS} | {M.FOLD_FIRE}
        down = M.floor(True) - solid
        self.assertEqual(down - reach(M.ARRIVAL, down), set())
        up = reach(M.ARRIVAL, M.floor(False) - solid)
        self.assertTrue(all(x > 61 for x, _ in up))                          # nothing past the gorge till the bridge is down
        for x, y in (*M.CHESTS, M.WINCH, *M.BELLS, *M.WAYSTONES, *M.MIRRORS, M.SHRINE, *(tile for _, tile in M.POSTS.values())):
            self.assertTrue({(x, y + 1), (x, y - 1), (x + 1, y), (x - 1, y)} & down, (x, y))
            self.assertNotIn((x, y), down)
        near = reach(M.ARRIVAL, M.floor(False) - solid)
        self.assertTrue({(M.WINCH[0], M.WINCH[1] + 1), *M.GATE_OF_FOLD} <= near)       # and all that takes is on this side

    def test_the_mirrors_have_one_answer(self):
        ends = {"".join(stands): M.beam("".join(stands))[1] for stands in product("/\\", repeat=len(M.MIRRORS))}
        self.assertEqual([stands for stands, end in ends.items() if end == "glass"], [ANSWER])
        self.assertEqual(M.beam(M.AS_FOUND)[1], "edge")                       # not the way they were left
        self.assertEqual(set(ends.values()), {"glass", "birds", "edge", "stone"})
        wrong = [n for n, (a, b) in enumerate(zip(ANSWER, M.AS_FOUND)) if a != b]
        self.assertEqual(wrong, [0, 2, 4])
        each_once = "".join("/" if way == "\\" else "\\" for way in M.AS_FOUND)
        self.assertNotEqual(M.beam(each_once)[1], "glass")                     # turning every one of them isn't thinking
        corners, _ = M.beam(ANSWER)
        self.assertEqual(corners[1:-1], list(M.MIRRORS))                      # it uses every one of them, in order

    def test_the_stones_say_how_to_ring_the_bells(self):
        self.assertEqual(M.CALL, ("small", "great", "middle"))
        self.assertEqual(set(M.CALL), set(M.BELLS.values()))
        met = sorted(M.WAYSTONES, key=lambda tile: -tile[0])                  # as you meet them, coming from Sunrest
        self.assertEqual(tuple(M.WAYSTONES[tile][1] for tile in met), M.CALL)

    def test_every_tower_has_its_door_over_the_middle_of_a_tile_and_the_rock_stands_back_from_it(self):
        ground = pygame.image.load(str(ART / "ground.png"))
        for key, (x, y) in M.DOOR.items():
            self.assertIn((x, y), M.DOORS[key])
            self.assertIn((x, y + 1), M.floor(True))                      # so whoever walks up to it is in front of it
            tower = pygame.image.load(str(ART / f"tower-{key}.png"))
            self.assertEqual(tower.get_width(), 88)
            hinge = [u for u in range(28, 60) if (c := tower.get_at((u, 100)))[0] > c[2] * 2]
            self.assertEqual((min(hinge) + max(hinge)) / 2, 43.5, key)
            for side in (-38, 38):                                    # the moor, and not the foot of a cliff
                r, g, b, _ = ground.get_at((x * 16 + 8 + side, y * 16 - 5))
                self.assertGreater(max(r, g) - b * .8, 5, (key, side))

    def test_nothing_waits_by_the_towers_or_the_camp(self):
        for x, y in (M.ARRIVAL, (M.WINCH[0], M.WINCH[1] + 1), M.RESUME, *M.GATE_OF_FOLD, (54, 22), (60, 25), (10, 13)):
            self.assertEqual(M.odds((x, y)), 0, (x, y))
        self.assertGreater(M.odds((90, 25)), 0)
        self.assertGreater(M.odds((26, 13)), 0)

    def test_a_visit_is_checked_before_it_is_loaded(self):
        good = M.fresh_progress()
        self.assertTrue(M.valid_progress(json.loads(json.dumps(good))))
        for bad in ({"mirrors": "///"}, {"mirrors": "//\\x/"}, {"chests": ["pines", "pines"]}, {"chests": ["nowhere"]}, {"read": [3]},
                    {"chests": [[]]}, {"ledger": True}, {"handle": True}, {"drover": 1}):
            self.assertFalse(M.valid_progress({**good, **bad}), bad)
        self.assertFalse(M.valid_progress({}))
        self.assertFalse(M.valid_progress(None))

    def test_its_pictures_are_the_size_of_the_map(self):
        for name in ("ground", *(f"water-{n}" for n in range(6))):
            self.assertEqual(pygame.image.load(str(ART / f"{name}.png")).get_size(), (M.WIDTH * 16, M.HEIGHT * 16), name)


class DroversVisitTests(unittest.TestCase):
    def setUp(self):
        self.case = test_battle_ui.BattleIntegrationTests()
        self.case.setUp()
        self.addCleanup(self.case.tearDown)
        a = self.a = self.case.app
        a._play_music, a._play_sfx = Mock(), Mock()
        a.grass_intro_seen = a.route_map = a.cordon_open = True
        a.encounters.step = Mock(return_value=False)
        seren = member("Seren", SEREN)
        initialize_research(seren)
        a.party.append(seren)
        a.cave_story.update(rider_seen=True, rider_home=True, emeric_met=True)
        a.cave_story["roost"] = {**roost.fresh(), "stage": "robbed", "posts": ["windehus"]}
        a._change_area(True)
        self.road = a.windehus.drovers

    # --- driving it ----------------------------------------------------------------------------------------------------
    def go(self, **progress):
        a = self.a
        if progress or "drovers" in a.cave_story:
            a.cave_story["drovers"] = {**M.fresh_progress(), "entered": True, **progress}
        a.windehus._go_under(self.road.enter, town=False)
        self.settle()

    def settle(self, limit=30):
        """Through whatever there is to say and to watch, till they can walk about or are in a fight."""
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
        a._update_world(force=True)

    def press(self, x, y, way="up"):
        self.stand(x, y, way)
        self.a._activate()
        self.settle()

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

    @property
    def lamps(self):
        return self.a.cave_story["roost"]["posts"]

    # --- what there is to do ---------------------------------------------------------------------------------------------
    def test_the_way_in_and_the_way_out(self):
        a = self.a
        self.go()
        self.assertEqual(a._world_tile(), M.ARRIVAL)
        self.assertTrue(self.road.progress["entered"])
        self.assertEqual(a._area_music(), Caldrona_Lite.GOLDENLANDS_MUSIC)
        self.assertTrue(roost.rideable(a))
        self.stand(M.WIDTH - 2, 25, "right")
        self.assertTrue(self.road.exit_at((M.WIDTH - 1, 25)))
        a.windehus.surface((M.WIDTH - 1, 25))
        self.assertFalse(a.in_town)
        self.assertEqual(a._world_tile(), drovers_road.FIELD_DOORSTEP)

    def test_first_roost_wants_its_handle_back_and_lets_the_bridge_down(self):
        a, road = self.a, self.road
        self.go()
        x, y = M.WINCH
        self.press(x, y + 1)
        self.assertIn("winch", road.progress["read"])
        self.assertNotIn("first", self.lamps)
        self.assertFalse(road.walkable(60.5 * 16, 25.5 * 16))
        self.stand(71, 28, "down")
        self.assertTrue(road.on_step((71, 28)))
        self.settle()
        model = self.fight("victory")
        self.assertEqual([foe.name for foe in model.enemies], ["Burr", "Tick"])
        self.settle()
        self.assertTrue(road.progress["rustlers"] and road.progress["handle"])
        self.press(x, y + 1)
        self.assertIn("first", self.lamps)
        self.assertTrue(road.walkable(60.5 * 16, 25.5 * 16))
        self.assertIn((60, 25), road.floor)

    def test_the_bells_only_answer_in_order(self):
        self.go(handle=True, rustlers=True)
        self.lamps.append("first")
        at = {name: tile for tile, name in M.BELLS.items()}
        for name in ("middle", "small", "great"):
            self.press(at[name][0], at[name][1] + 1)
        self.assertNotIn("bridge", self.lamps)
        for name in M.CALL:
            self.press(at[name][0], at[name][1] + 1)
        self.assertIn("bridge", self.lamps)

    def test_every_dreg_up_here_has_a_name_and_a_face(self):
        a = self.a
        faces = a.dialogue.speaker_portraits
        lines = [line for name, value in vars(drovers_road).items() if name.isupper() and isinstance(value, tuple)
                 for line in value if isinstance(line, tuple) and len(line) == 2 and all(isinstance(part, str) for part in line)]
        lines += [line for asleep in drovers_road.ASLEEP.values() for line in asleep]
        speakers = {who for who, _ in lines if who}
        self.assertLessEqual({"Ragwort", "Burr", "Tick", "Pim", "Midge"}, speakers)
        for who in speakers:
            path, _ = faces[who.casefold()]
            self.assertIsNotNone(a.dialogue.portrait(path, None), who)
        for foe in (BURR, TICK, DROVER):                                       # and in the order of turns
            self.assertIn(foe.name, speakers)
            self.assertIsNotNone(a.battle._foe_face(foe.name))
        self.assertIsNone(a.battle._foe_face("Marker Golem"))

    def test_the_sleepers_can_be_looked_at_and_nobody_is_there_after(self):
        a, road = self.a, self.road
        self.go(handle=True, rustlers=True, read=["winch", "tops"])
        for who, tile, _ in M.SLEEPERS:
            said = []
            with patch.object(road, "say", side_effect=lambda *lines, then=None: said.extend(lines)):
                road._thing(tile)[1]()
            self.assertIn(who.title(), [name for name, _ in said])
        self.lamps.extend(["first", "bridge", "last"])
        self.go(handle=True, rustlers=True, read=["winch", "tops", "drover"], mirrors=ANSWER, drover=True)
        self.assertEqual([road._thing(tile) for _, tile, _ in M.SLEEPERS], [None, None])

    def test_mirrors_before_bells_light_both_towers_without_moving_the_party(self):
        self.go(handle=True, rustlers=True, read=["winch", "tops"])
        self.lamps.append("first")
        for i, (x, y) in enumerate(M.MIRRORS):
            if self.road.progress["mirrors"][i] != ANSWER[i]:
                self.press(x, y + 1)
        self.assertTrue(self.road.asleep)
        at = {name: tile for tile, name in M.BELLS.items()}
        for name in M.CALL:
            x, y = at[name]
            self.press(x, y + 1)
        self.assertEqual(self.a._world_tile(), (x, y + 1))
        self.assertEqual(self.lamps, ["windehus", "first", "bridge", "last"])
        self.assertTrue(self.road.loose)
        self.assertIsNone(self.road.camera)
        self.assertNotIn("drover", self.road.progress["read"])
        self.stand(34, 10)
        self.assertTrue(self.road.on_step((34, 10)))
        self.settle()
        self.assertEqual(self.a.screen, "battle_in")
        self.assertIn("drover", self.road.progress["read"])

    def test_already_aimed_beam_recovers_on_return_to_the_camp(self):
        self.lamps.extend(["first", "bridge"])
        self.go(handle=True, rustlers=True, read=["tops"], mirrors=ANSWER)
        self.stand(22, 10)
        self.assertTrue(self.road.on_step((22, 10)))
        self.settle()
        self.assertEqual(self.lamps.count("last"), 1)
        self.assertEqual(self.a.screen, "battle_in")

    def test_the_last_lamp_wakes_the_camp_and_the_rest_follows(self):
        a, road = self.a, self.road
        self.go(handle=True, rustlers=True, read=["winch", "tops"], mirrors=ANSWER[:-1] + "/")
        self.lamps.extend(["first", "bridge"])
        road.arrive(*M.RESUME, "left")
        self.settle()
        self.assertTrue(road.asleep)
        x, y = M.MIRRORS[-1]
        self.press(x, y + 1)
        self.assertIn("last", self.lamps)
        self.assertFalse(road.asleep)
        # He stops them, and they can run from him; he is still there when they come back.
        self.assertIsInstance(self.fight("fled"), DroverBattle)
        self.settle()
        self.assertEqual(road.objective(), "Get the birds back from Ragwort")
        self.stand(20, 10, "right")
        self.assertTrue(road.on_step((20, 10)))
        self.settle()
        before = a.gold
        model = self.fight("victory")
        self.assertEqual(a.gold - before, DROVER.gold + model.HALF_IN_ADVANCE)
        self.settle()
        self.assertTrue(road.progress["drover"])
        self.assertIsNone(road.tied)
        self.press(9, M.TOWER_ROW["last"] + 1)
        self.assertTrue(road.progress["ledger"])
        self.assertEqual(roost.state(a)["stage"], "freed")
        self.assertTrue(roost.valid_progress(roost.state(a)))
        self.assertTrue(M.valid_progress(road.progress))

    def test_everybody_is_seen_riding_home_from_last_roost(self):
        """Watched to the end, not hurried: a bird on the line for each of them, however many they are."""
        a, board = self.a, self.a.roost.board
        temur = member("Temur", TEMUR)
        initialize_research(temur)
        crew = [a.party[0], temur, a.party[-1]]
        for many in (1, 2, 3):
            a.party[:] = crew[:many]
            a._field_party()
            self.go(handle=True, rustlers=True, read=["winch", "tops", "drover"], mirrors=ANSWER, drover=True)
            self.road._ride_home()
            while a.dialogue.active:
                a._activate()
            self.assertEqual(a.screen, "level_scene")
            most, until = 0, time.monotonic() + 8
            while board.ride and time.monotonic() < until:
                self.case.tick()
                most = max(most, len(a.canvas.find_withtag(roost_board.TAG + "_bird")))
            self.assertEqual(most, many)
            self.settle()
            self.assertEqual(a._world_tile(), roost.POSTS["windehus"].arrive)
            self.assertEqual(a.screen, "game")

    def test_the_view_goes_up_to_the_last_lamp_as_it_is_lit(self):
        a, road = self.a, self.road
        self.go(handle=True, rustlers=True, read=["winch", "tops"], mirrors=ANSWER[:-1] + "/")
        self.lamps.extend(["first", "bridge"])
        road.arrive(10, 13, "up")
        self.settle()
        a._activate()
        until = time.monotonic() + 20
        while "last" not in self.lamps and time.monotonic() < until:
            if a.dialogue.active:
                a._activate()
            self.case.tick()
        self.case.tick()
        self.assertEqual(a.screen, "level_scene")
        lantern = a.canvas.coords(road.items["lantern", "last"])
        self.assertTrue(0 < lantern[0] < 960 and 20 < lantern[1] < 540, lantern)
        # The rest of the world hasn't stopped to watch.
        burning = lambda: a.canvas.itemcget(road.items["lantern", "last"], "image")
        first, until = burning(), time.monotonic() + 1
        while burning() == first and time.monotonic() < until:
            self.case.tick()
        self.assertNotEqual(burning(), first)

    def test_what_they_make_of_the_last_page_depends_on_the_tomb(self):
        a, road = self.a, self.road
        for read, words in (([], "never thought it was a person"), (["struck"], "no name on his niche")):
            self.go(handle=True, rustlers=True, read=["winch", "tops", "drover"], mirrors=ANSWER, drover=True)
            a.cave_story["tomb"] = {**tomb_map.fresh_progress(), "read": read}
            said = []
            with patch.object(road, "say", side_effect=lambda *lines, then=None: said.extend(line for _, line in lines)):
                road._last_door()
            self.assertIn(words, " ".join(said))
            self.assertIn("VESKAR", " ".join(said))
            road.leave()

    def test_losing_wakes_them_on_the_road_they_were_on(self):
        a = self.a
        for start, wakes in (((90, 25), M.ARRIVAL), ((26, 13), M.RESUME)):
            self.go(handle=True, rustlers=True, read=["winch", "tops"])
            self.stand(*start)
            a.battle.model = BattleModel(DROVER, party=a.party[:3], hp=1)
            a.party[0]["hp"] = 0
            a._finish_battle("defeat")
            self.assertEqual(a._world_tile(), wakes)
            self.assertGreater(a.party[0]["hp"], 0)
            self.assertTrue(self.road.walkable(a.x, a.y))
            a.screen = "game"
            self.road.leave()

    def test_the_last_page_can_be_read_without_temur(self):
        a = self.a
        a.party[:] = [person for person in a.party if person["name"] != "Temur"]
        a._field_party()
        self.go(handle=True, rustlers=True, read=["winch", "tops", "drover"], mirrors=ANSWER, drover=True)
        self.lamps.extend(["first", "bridge", "last"])
        self.road.arrive(9, 8, "up")
        self.settle()
        self.press(9, 7)
        self.assertTrue(self.road.progress["ledger"])
        self.assertEqual(roost.state(a)["stage"], "freed")

    def test_the_chests(self):
        a = self.a
        self.go(handle=True, rustlers=True, read=["winch", "tops"])
        self.lamps.append("first")
        gold = a.gold
        for (x, y), (key, (kind, item, count)) in M.CHESTS.items():
            side = next((dx, dy, way) for dx, dy, way in ((0, 1, "up"), (1, 0, "left"), (-1, 0, "right"), (0, -1, "down"))
                        if self.road.walkable((x + dx + .5) * 16, (y + dy + .5) * 16))
            self.press(x + side[0], y + side[1], side[2])
            self.assertIn(key, self.road.progress["chests"])
        self.assertEqual(a.gold - gold, 460)
        self.assertEqual(a.supplies.get("Greater Potion"), 2)
        self.assertTrue({"couriers_spurs", "roostwardens_horn"} <= set(a.gear_inventory))

    def test_it_is_saved_and_loaded(self):
        a = self.a
        self.go(handle=True, rustlers=True, read=["winch", "tops"], mirrors="\\/\\/\\", chests=["camp"])
        self.lamps.extend(["first", "bridge"])
        self.road.arrive(*M.RESUME, "right")
        self.settle()
        state = json.loads(json.dumps(capture(a)))
        self.assertEqual(state["below"], "drovers")
        validate(state)
        broken = json.loads(json.dumps(state))
        broken["cave_story"]["drovers"]["mirrors"] = "?"
        with self.assertRaises(SaveError):
            validate(broken)
        self.road.leave()
        a._load_journey(state)
        self.settle()
        road = a.windehus.drovers
        self.assertTrue(road.inside)
        self.assertEqual(a._world_tile(), M.RESUME)
        self.assertEqual(road.progress["mirrors"], "\\/\\/\\")
        self.assertIn((60, 25), road.floor)

    def test_nothing_is_left_on_the_screen_when_they_go(self):
        a, c = self.a, self.a.canvas
        self.go(handle=True, rustlers=True, read=["winch", "tops"])
        self.lamps.extend(["first", "bridge"])
        self.road.arrive(*M.RESUME, "left")
        self.assertTrue(c.find_withtag(drovers_road.TAG))
        a.windehus.surface((M.WIDTH - 1, 25))
        self.assertFalse(c.find_withtag(drovers_road.TAG))
        self.assertFalse(self.road.movers)
        a._update_world(force=True)


if __name__ == "__main__":
    unittest.main()
