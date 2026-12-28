"""The fallen chapel in the Sunrest fields: footprints, stacking, and old saves."""
import tkinter as tk
import unittest
from unittest.mock import Mock

from grassland import (FENCE, FROM_TOWN, GATE, GrasslandInstance, KORWARD, RIDGE, ROAD, TOWN_ROAD)
from ruins import BLOCKED, LAYOUT, PIECES, SIZE, TAG
from save_game import capture
from spillway import CLIFF_DOORSTEP
from stats import TEMUR, member
import test_battle_ui


class RuinsLayoutTests(unittest.TestCase):
    def test_ruins_leave_the_road_and_landmarks_clear(self):
        taken = ROAD | TOWN_ROAD | FENCE | RIDGE | {GATE, KORWARD, CLIFF_DOORSTEP, FROM_TOWN}
        # The row above each piece is hidden by it, so keep that off the road too.
        self.assertFalse((BLOCKED | {(x, y - 1) for x, y in BLOCKED}) & taken)
        self.assertEqual(len(BLOCKED), sum(PIECES[name][1] for name, _, _ in LAYOUT))
        self.assertEqual({name for name, _, _ in LAYOUT}, set(PIECES))

    def test_no_ground_is_walled_off(self):
        floor = GrasslandInstance().floor
        self.assertFalse(floor & BLOCKED)
        start = (GATE[0], GATE[1] + 1)
        seen, edge = {start}, [start]
        while edge:
            x, y = edge.pop()
            for tile in ((x+1, y), (x-1, y), (x, y+1), (x, y-1)):
                if tile in floor and tile not in seen:
                    seen.add(tile)
                    edge.append(tile)
        self.assertTrue({(x, y) for x, y in floor if 12 <= x <= 25 and 19 <= y <= 29} <= seen)


class RuinsWorldTests(unittest.TestCase):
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

    def states(self):
        c = self.a.canvas
        return {c.itemcget(item, "state") for item in c.find_withtag(TAG)}

    def item(self, name, x, y):
        foot = (y + 1) * 16
        return next(item for key, left, _, item in self.a.ruins.pieces
                    if key == foot and left == x * 16 + PIECES[name][0])

    def order(self, *items):
        stack = list(self.a.canvas.find_all())
        return [stack.index(item) for item in items]

    def test_art_is_native_size_and_only_shows_in_the_fields(self):
        a = self.a
        for name in PIECES:
            art = tk.PhotoImage(master=a.root, file=f"assets/ruins/{name}.png")
            self.assertEqual((art.width(), art.height()), (SIZE, SIZE), name)
        self.assertEqual(self.states(), {"hidden"})
        a._change_area(True)
        self.assertEqual(self.states(), {"normal"})
        a.windehus.enter()
        self.assertEqual(self.states(), {"hidden"})
        a.windehus.leave(FROM_TOWN)
        self.assertEqual(self.states(), {"normal"})
        a._change_area(False)
        self.assertEqual(self.states(), {"hidden"})

    def test_a_column_stops_the_party_and_hides_whoever_walks_behind_it(self):
        a = self.a
        a._change_area(True)
        a.party.append(member("Temur", TEMUR))
        column = self.item("column-capital", 16, 24)
        self.place(16, 23)
        self.assertLess(*self.order(a.player_item, column))
        self.step("down")
        self.assertEqual(a._world_tile(), (16, 23))
        self.place(16, 25, "up")
        self.assertLess(*self.order(column, a.player_item))
        self.step("up")
        self.assertEqual(a._world_tile(), (16, 25))
        # Walking on past keeps the whole party above the ground, and the fence they are south of.
        for direction in ("right", "right", "down", "left"):
            self.step(direction)
        world = max(self.order(*(a.canvas.find_withtag("world") or a.canvas.find_withtag("living_grass"))))
        fence = max(self.order(*a.canvas.find_withtag(a.cordon.TAG)))
        for item in (a.player_item, *(follower[0] for follower in a.field_followers.values())):
            self.assertTrue(world < fence < self.order(item)[0])

    def test_a_save_made_where_a_ruin_now_stands_still_loads(self):
        a = self.a
        a._change_area(True)
        self.place(16, 24)
        a._load_journey(capture(a))
        self.assertTrue(a.outdoors)
        x, y = a._world_tile()
        self.assertNotIn((x, y), BLOCKED)
        self.assertEqual(abs(x - 16) + abs(y - 24), 1)


if __name__ == "__main__":
    unittest.main()
