"""The spillway under Windehus: its map, both ways in, Senbranka's chamber, and the floating stones."""
import tkinter as tk
import unittest
from unittest.mock import Mock

from battle import BattleModel, TOMB_ENEMIES
import city_map
from classes import SENBRANKA
from grassland import FROM_TOWN, GrasslandInstance
from river import BLOCKED as DEEP_WATER
from research import initialize_research
from save_game import capture, validate
from spillway import (AHEAD, CLIFF_ARCH, CLIFF_DOORSTEP, CULVERT, DOORWAY, DRAIN, FRAME_SECONDS, FRAMES, HEIGHT, LANTERNS,
                      PILLARS, ROCK, SPOUTS, STONE, TAG, TILE, TOWN_ARCH, WATER, WEIR, WIDTH, at, floor, strips)
from stats import TEMUR, member
import stones
import test_battle_ui


def reach(start, ground):
    seen, edge = {start}, [start]
    while edge:
        x, y = edge.pop()
        for tile in ((x+1, y), (x-1, y), (x, y+1), (x, y-1)):
            if tile in ground and tile not in seen:
                seen.add(tile)
                edge.append(tile)
    return seen


class SpillwayMapTests(unittest.TestCase):
    def test_every_floor_tile_is_reached_from_either_door(self):
        ground = floor()
        for x, y in (DRAIN, CULVERT):
            self.assertEqual(at(x, y), DOORWAY)
            self.assertEqual(at(x, y + 1), ROCK)
            self.assertEqual(reach((x, y - 1), ground) | {(x, y)}, ground | {(x, y)})

    def test_what_stands_there_is_on_stone_and_off_the_way(self):
        ground = floor()
        self.assertNotIn(STONE, ground)
        self.assertTrue({(STONE[0] + dx, STONE[1] + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)} - {STONE} <= ground)
        for spot in PILLARS:
            self.assertNotIn(spot, ground)
            self.assertNotIn(at(*spot), (WATER, WEIR, ROCK, DOORWAY))
        for x, y in (*LANTERNS, *SPOUTS):                   # each hangs on a face two rows high
            self.assertEqual((at(x, y - 1), at(x, y - 2)), (ROCK, ROCK))
            self.assertNotEqual(at(x, y), ROCK)

    def test_moving_water_covers_all_the_water(self):
        covered = {(x, y) for x0, y0, x1, y1 in strips() for x in range(x0, x1) for y in range(y0, y1)}
        wet = {(x, y) for x in range(WIDTH) for y in range(HEIGHT) if at(x, y) in (WATER, WEIR)}
        self.assertTrue(wet <= covered)

    def test_the_ways_in_are_where_the_party_can_reach_them(self):
        fields = GrasslandInstance().floor
        self.assertIn(CLIFF_DOORSTEP, reach((FROM_TOWN[0], FROM_TOWN[1] + 1), fields - {CLIFF_ARCH}))
        self.assertNotIn(CLIFF_DOORSTEP, DEEP_WATER)


class SpillwayTests(unittest.TestCase):
    def setUp(self):
        self.case = test_battle_ui.BattleIntegrationTests()
        self.case.setUp()
        self.addCleanup(self.case.tearDown)
        a = self.a = self.case.app
        a._play_music = Mock()
        a.grass_intro_seen = a.route_map = a.cordon_open = True
        a.cave_story.update(gate_key=True, town_gate_open=True, culvert_gate_open=True)   # test_gates.py has them shut
        a.cave_story["rider_home"] = True                                                # and test_emeric.py has him
        a._change_area(True)
        a.party.append(member("Temur", TEMUR))
        initialize_research(a.party[-1])
        a.encounters.step = Mock(return_value=True)
        a.windehus.deep.record("seen")           # the water's own story is test_waterway.py's

    def place(self, x, y, direction="down"):
        a = self.a
        a.x, a.y = (x + .5) * TILE, (y + .5) * TILE
        a.direction = direction
        a._update_world(force=True)

    def step(self, direction):
        self.a.keys = {direction}
        self.a.next_step_at = 0
        self.case.tick()
        self.a._finish_field_step()
        self.a.keys = set()
        self.case.tick()

    def state(self, item):
        return self.a.canvas.itemcget(item, "state")

    def test_the_culvert_by_the_falls_leads_up_into_town(self):
        a = self.a
        a.encounters.step.return_value = False
        self.assertEqual(self.state(a.windehus.below.cliff_item), "normal")
        self.place(CLIFF_DOORSTEP[0], CLIFF_DOORSTEP[1] + 1, "up")
        self.step("up")
        self.assertFalse(a.in_town)
        a.encounters.step.reset_mock()
        a.encounters.step.return_value = True
        a._play_music.reset_mock()
        self.step("up")
        self.assertTrue(a.in_town and a.outdoors and a.windehus.below.inside)
        self.assertEqual(a._world_tile(), (CULVERT[0], CULVERT[1] - 1))
        self.assertEqual(a.canvas.itemcget(a.location_label, "text"), "The Spillway")
        self.assertTrue(a._play_music.called)
        for item in (a.windehus.below.cliff_item, a.merren_item, a.cordon.guard):
            self.assertEqual(self.state(item), "hidden")
        # Walk through to the drain arch and up into the town; nothing attacks on the way.
        self.place(DRAIN[0], DRAIN[1] - 2)
        a._area_step_latch = False
        self.step("down")
        self.assertTrue(a.windehus.below.inside)
        self.step("down")
        self.assertTrue(a.in_town)
        self.assertFalse(a.windehus.below.inside)
        self.assertEqual(a._world_tile(), (TOWN_ARCH[0], TOWN_ARCH[1] + 1))
        self.assertEqual(a.canvas.itemcget(a.location_label, "text"), "Windehus")
        self.assertFalse(a.canvas.find_withtag(TAG))
        a.encounters.step.assert_not_called()
        self.assertEqual(a.screen, "game")

    def test_the_drain_arch_in_town_leads_down_to_the_fields(self):
        a = self.a
        a.windehus.enter()
        self.assertIn((TOWN_ARCH[0], TOWN_ARCH[1] + 1), a.cave.floor)
        self.place(TOWN_ARCH[0], TOWN_ARCH[1] + 2, "up")
        self.step("up")
        self.assertFalse(a.windehus.below.inside)
        self.step("up")
        self.assertTrue(a.windehus.below.inside)
        self.assertEqual(a._world_tile(), (DRAIN[0], DRAIN[1] - 1))
        self.assertFalse(a.canvas.find_withtag("windehus"))
        self.place(CULVERT[0], CULVERT[1] - 1)
        a._area_step_latch = False
        self.step("down")
        self.assertFalse(a.in_town or a.windehus.below.inside)
        self.assertEqual(a._world_tile(), CLIFF_DOORSTEP)
        self.assertEqual(a.canvas.itemcget(a.location_label, "text"), "Sunrest Grasslands")
        self.assertFalse(a.canvas.find_withtag(TAG))
        self.assertTrue(a.chunk_items or a.meadow_wind.covers())         # the living grass is the fields' ground
        self.assertTrue(validate(capture(a)))

    def test_water_moves_and_only_where_it_can_be_seen(self):
        a, c = self.a, self.a.canvas
        a.windehus.descend(CULVERT)
        below = a.windehus.below
        shown = [item for _, item, _ in below.water if self.state(item) == "normal"]
        self.assertTrue(shown)
        self.assertTrue(any(pictures is None for _, _, pictures in below.water))    # the far end waits
        ready = lambda: sum(picture is not None for _, _, pictures in below.water for picture in pictures or ())
        first = ready()
        below.animate(.01)
        self.assertLessEqual(ready(), first + 1)                    # one picture at a time, so nobody has to wait
        for _ in range(FRAMES * len(below.water)):
            below.animate(.01)
        for box, _, pictures in below.water:                        # and what is about to come into view is there first
            if below._in_reach(box, AHEAD):
                self.assertTrue(all(pictures))
        looks = set()
        for frame in range(FRAMES):
            below.animate((frame + .5) * FRAME_SECONDS)
            looks.add(c.itemcget(shown[0], "image"))
        self.assertEqual(len(looks), FRAMES)
        flames = {c.itemcget(below.flames[0][0], "image")}
        for tick in range(40):
            below.animate(tick * .05)
            flames.add(c.itemcget(below.flames[0][0], "image"))
        self.assertGreater(len(flames), 2)
        stack = list(c.find_all())
        water = [stack.index(item) for _, item, _ in below.water]
        self.assertLess(max(stack.index(item) for item in a.chunk_items.values()), min(water))
        self.assertLess(max(water), min(stack.index(item) for item in c.find_withtag("world_party")))
        copies = {str(picture) for _, _, pictures in below.water for picture in pictures or () if picture}
        below.leave()
        self.assertFalse(copies & (set(c._images) | c._grid))       # nothing of it is kept once they have gone

    def test_the_water_stays_on_the_floor_when_the_camera_stops_between_pixels(self):
        a, c = self.a, self.a.canvas
        a.windehus.descend(CULVERT)
        for step in range(60):
            a.y -= 4.17
            a._update_world()
        (tx, ty), ground = next(iter(a.chunk_items.items()))
        gx, gy = c.coords(ground)
        for (x0, y0, _, _), item, _ in a.windehus.below.water:
            wx, wy = c.coords(item)
            self.assertLessEqual(abs((wx - gx) - (x0 - tx * 8) * TILE * 3), 1)
            self.assertLessEqual(abs((wy - gy) - (y0 - ty * 8) * TILE * 3), 1)

    def test_pillars_and_the_stone_hide_whoever_is_behind_them(self):
        a, c = self.a, self.a.canvas
        a.windehus.descend(CULVERT)
        x, y = PILLARS[0]
        item = next(item for foot, item in a.windehus.below.standing if foot == (y + 1) * TILE)
        senbranka = a.stones["senbranka"].item
        for spot, thing in ((PILLARS[0], item), (STONE, senbranka)):
            for dy, front in ((1, True), (-1, False)):
                self.place(spot[0], spot[1] + dy)
                stack = list(c.find_all())
                self.assertEqual(stack.index(a.player_item) > stack.index(thing), front, (spot, dy))
                self.assertGreater(stack.index(a.player_item), max(stack.index(i) for i in a.chunk_items.values()))

    def test_attuning_to_senbranka_in_its_chamber(self):
        a = self.a
        a.windehus.descend(DRAIN)
        self.assertFalse(a._interact_white_stone())
        x, y = STONE
        self.place(x, y + 1, "up")
        self.assertFalse(a._can_walk_world((x + .5) * TILE, (y + .5) * TILE))
        self.assertEqual(self.state(a.stones["senbranka"].item), "normal")
        self.case.tick()
        self.assertIn("ATTUNE", a.canvas.itemcget(a.interaction_hint, "text"))
        self.assertEqual(self.state(a.interaction_hint), "normal")
        a._activate()
        self.assertEqual((a.screen, a.astral_scene.stone, a.astral_scene.phase), ("astral", SENBRANKA, "reveal"))
        self.assertTrue(a.cave_story["white_stone_seen"])

    def test_senbranka_has_left_the_fields(self):
        a = self.a
        self.assertEqual(self.state(a.stones["senbranka"].item), "hidden")
        old = (8, 5)
        self.assertIn(old, GrasslandInstance().floor)
        state = validate(dict(capture(a), x=(old[0] + .5) * TILE, y=(old[1] + .5) * TILE))
        a._load_journey(state)
        self.assertEqual(a._world_tile(), old)
        self.assertEqual(self.state(a.stones["senbranka"].item), "hidden")

    def test_a_new_journey_starts_outside_the_spillway(self):
        a = self.a
        state = validate(capture(a))
        a.windehus.descend(CULVERT)
        a._load_journey(state)
        self.assertFalse(a.in_town or a.windehus.below.inside)
        self.assertFalse(a.canvas.find_withtag(TAG))

    def test_the_blue_stone_floats_free_once_shalehorn_falls(self):
        a = self.a
        a._change_area(False)
        for beaten in (False, True):
            a.boss_cleared = beaten
            a._update_world(force=True)
            self.assertEqual(self.state(a.ondastela_item), "hidden" if beaten else "normal")
            self.assertEqual(self.state(a.stones["ondastela"].item), "normal" if beaten else "hidden")

    def test_each_stone_moves_through_its_own_frames(self):
        a, c = self.a, self.a.canvas
        self.assertEqual(len(set(stones.LOOP_SECONDS.values())), 3)
        for name, stone in a.stones.items():
            strip = tk.PhotoImage(master=a.root, file=str(stone.path))
            count = stones.FRAMES[name]
            self.assertEqual((strip.width(), strip.height()), (stones.SIZE[0] * count, stones.SIZE[1]))
            stone.visible = lambda: True
            stone.render((0, 0))
            looks = set()
            for frame in range(count):
                stone.animate((frame + .5) * stones.LOOP_SECONDS[name] / count)
                looks.add(c.itemcget(stone.item, "image"))
            self.assertEqual(len(looks), count)


class LosingTests(unittest.TestCase):
    """A party that is beaten anywhere under the town, or out past it, wakes up somewhere it can walk away from."""

    def setUp(self):
        self.case = test_battle_ui.BattleIntegrationTests()
        self.case.setUp()
        self.addCleanup(self.case.tearDown)
        self.a = self.case.app
        self.a._play_music = self.a._play_sfx = Mock()

    def test_losing_never_leaves_them_nowhere(self):
        a, town = self.a, self.a.windehus
        for name in ("deep", "east", "tomb", "hushwood", "city", "drovers"):
            with self.subTest(level=name):
                level = getattr(town, name)
                town._go_under(level.enter, town=False)
                a.dialogue.clear()
                a.screen = "battle"
                party = a.party[:3]
                a.battle.model = BattleModel(TOMB_ENEMIES[0], party=party, hp=1)
                party[0]["hp"] = 0
                a._finish_battle("defeat")
                self.assertTrue(level.inside)
                self.assertTrue(level.walkable(a.x, a.y), a._world_tile())
                self.assertTrue(all(person["hp"] > 0 for person in party))
                a._update_world(force=True)
                a.screen = "game"
                level.leave()

    def test_losing_in_a_room_of_the_city_wakes_them_in_the_street(self):
        a, city = self.a, self.a.windehus.city
        a.windehus._go_under(city.enter, town=False)
        a.dialogue.clear()
        x, y = city_map.ROOM_DOOR["inn"]
        a.x, a.y = (x + .5) * 16, (y - .5) * 16
        city._frame(a._world_tile())
        self.assertIsNotNone(city.camera)
        a.screen = "battle"
        a.battle.model = BattleModel(TOMB_ENEMIES[0], party=a.party[:3], hp=1)
        a._finish_battle("defeat")
        self.assertIsNone(city.camera)                       # the view goes with them


if __name__ == "__main__":
    unittest.main()
