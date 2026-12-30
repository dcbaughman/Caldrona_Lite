"""The river in the Sunrest fields: its course, the bridge, the moving water, and old saves."""
import tkinter as tk
import unittest
from unittest.mock import Mock

from field_grass import Breeze
import ruins
from grassland import (FENCE, FROM_TOWN, GATE, GrasslandInstance, KORWARD, RIDGE, ROAD, TOWN_ROAD)
from river import (BLOCKED, BRIDGE, COURSE, FALLS, FRAME_SECONDS, FRAMES, PIECES, RIVER, TAG, TILE, strips,
                   water_mask)
from save_game import capture
from spillway import CLIFF_DOORSTEP
from stats import TEMUR, member
import test_battle_ui


def reach(start, floor):
    seen, edge = {start}, [start]
    while edge:
        x, y = edge.pop()
        for tile in ((x+1, y), (x-1, y), (x, y+1), (x, y-1)):
            if tile in floor and tile not in seen:
                seen.add(tile)
                edge.append(tile)
    return seen


class RiverCourseTests(unittest.TestCase):
    def test_river_meets_the_road_only_at_the_bridge(self):
        self.assertEqual(RIVER & ROAD, BRIDGE)
        self.assertFalse(RIVER & (TOWN_ROAD | FENCE | RIDGE | ruins.BLOCKED
                                  | {GATE, KORWARD, CLIFF_DOORSTEP, FROM_TOWN}))
        self.assertFalse(FALLS & TOWN_ROAD)
        # Banks take half a tile a side, so a row needs three tiles to show a full tile of water,
        # and each row must share two with the next for the water to run through.
        for y, (first, last) in COURSE.items():
            self.assertGreaterEqual(last - first, 2, y)
            if y + 1 in COURSE:
                a, b = COURSE[y + 1]
                self.assertGreaterEqual(min(last, b) - max(first, a), 1, y)

    def test_the_bridge_joins_the_two_banks_and_nothing_else_does(self):
        floor = GrasslandInstance().floor
        self.assertTrue(BRIDGE <= floor)
        self.assertFalse(BLOCKED & floor)
        outside = (GATE[0], GATE[1] + 1)
        reached = reach(outside, floor)
        self.assertIn(FROM_TOWN, reached)
        self.assertEqual(floor - reached, set())        # no pocket is cut off, so no old save is stranded
        self.assertNotIn(FROM_TOWN, reach(outside, floor - BRIDGE))

    def test_everything_in_the_river_stands_on_its_own_tiles(self):
        covered = {(x, y) for left, top, right, bottom in strips()
                   for x in range(left, right) for y in range(top, bottom)}
        self.assertTrue(RIVER | FALLS <= covered)
        for name, left, top in PIECES:
            art = "bridge" if name.startswith("bridge") else name.rstrip("-").split("-")[0]
            w, h = {"waterfall": (48, 56), "rock": (16, 16), "lily": (16, 16), "reeds": (16, 24), "bridge": (16, 32)}[art]
            tiles = {(x // TILE, y // TILE) for x in range(left, left + w) for y in range(top, top + h)}
            self.assertTrue(tiles <= RIVER | FALLS, (name, left, top))
        self.assertEqual(water_mask(10, 15), 0b1111 & ~(1 | 4))
        self.assertEqual(water_mask(11, 15), 15)


class RiverWorldTests(unittest.TestCase):
    def setUp(self):
        self.case = test_battle_ui.BattleIntegrationTests()
        self.case.setUp()
        self.addCleanup(self.case.tearDown)
        a = self.a = self.case.app
        a._play_music = Mock()
        a.grass_intro_seen = a.route_map = a.cordon_open = True
        a.encounters.step = Mock(return_value=False)

    def place(self, x, y, direction="down"):
        a = self.a
        a.x, a.y = (x + .5) * 16, (y + .5) * 16
        a.direction = direction
        a._update_world(force=True)

    def step(self, direction):
        for keys in ({direction}, set()):
            self.a.keys = keys
            self.a.next_step_at = 0
            self.case.tick()
            self.a._finish_field_step()

    def showing(self):
        c = self.a.canvas
        return [item for item in c.find_withtag(TAG) if c.itemcget(item, "state") == "normal"]

    def test_the_party_crosses_by_the_bridge_and_not_through_the_water(self):
        a = self.a
        a._change_area(True)
        a.party.append(member("Temur", TEMUR))
        self.place(13, 18, "left")
        for x in (12, 11):
            self.step("left")
            self.assertEqual(a._world_tile(), (x, 18))
        for direction in ("up", "down"):
            self.step(direction)
            self.assertEqual(a._world_tile(), (11, 18))
        for x in (10, 9):
            self.step("left")
            self.assertEqual(a._world_tile(), (x, 18))
        self.place(13, 15, "left")
        self.step("left")
        self.assertEqual(a._world_tile(), (13, 15))

    def test_water_moves_and_lies_between_the_ground_and_everything_else(self):
        a, c = self.a, self.a.canvas
        a.meadow_wind = Breeze(a, 3, (320, 180))        # the living grass would paint the water itself
        self.assertEqual(self.showing(), [])
        a._change_area(True)
        self.assertEqual(self.showing(), [])            # nowhere near the shelter
        self.place(13, 18)
        strips_showing = self.showing()
        self.assertTrue(strips_showing)
        for _ in range(FRAMES * len(strips_showing)):   # drawn one at a time, so nobody walking has to wait
            a.river.animate(.01)
        looks = set()
        for frame in range(FRAMES):
            a.river.animate((frame + .5) * FRAME_SECONDS)
            looks.add(c.itemcget(strips_showing[0], "image"))
        self.assertEqual(len(looks), FRAMES)
        stack = list(c.find_all())
        level = lambda tag: [stack.index(item) for item in c.find_withtag(tag)]
        self.assertLess(max(level("world")), min(level(TAG)))
        self.assertLess(max(level(TAG)), min(level(ruins.TAG) + level("world_party")))
        a.windehus.enter()
        self.assertEqual(self.showing(), [])
        a.windehus.leave(FROM_TOWN)
        self.assertTrue(self.showing())
        a._change_area(False)
        self.assertEqual(self.showing(), [])

    def test_a_save_made_where_the_river_now_runs_still_loads(self):
        a = self.a
        a._change_area(True)
        for x, y in ((11, 15), (18, 30), (26, 37)):
            self.place(x, y)
            a._load_journey(capture(a))
            self.assertTrue(a.outdoors)
            self.assertIn(a._world_tile(), a.grassland_map.floor)
        self.place(11, 18)
        a._load_journey(capture(a))
        self.assertEqual(a._world_tile(), (11, 18))     # the bridge is a fine place to stand


if __name__ == "__main__":
    unittest.main()
