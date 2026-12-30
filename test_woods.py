"""The woods round the Sunrest fields: every edge the party can reach is something it can see, the
woods stand only where it cannot walk, and the old trail east waits behind the watch's fence."""
import unittest
from unittest.mock import Mock, patch

import pygame

import Caldrona_Lite
import prepare_woods
import ruins
import woods
from old_city import OLD_CITY_CHESTS
from grassland import FENCE, FROM_TOWN, GATE, GrasslandInstance, KORWARD, RIDGE, ROAD, TOWN_ROAD
from river import BLOCKED as DEEP_WATER, RIVER
from save_game import capture
from spillway import CLIFF_DOORSTEP
from stats import TEMUR, member
import test_battle_ui
from test_river import reach
from woods import BLOCKED, TRAIL_EAST, TRAIL_FENCE, TRAIL_INSIDE, TRAIL, TRAIL_UNDER_TREES, WAYSTONE, WOODS, WOODS_MAP

W, H = 64, 52
TILE = 16
CLIFFS = 3                      # the rows of cliff along the top of the field
SEEN = BLOCKED | DEEP_WATER | FENCE | RIDGE | ruins.BLOCKED | set(OLD_CITY_CHESTS) | {KORWARD, GATE}


def cover_picture():
    return pygame.image.load(str(prepare_woods.OUT / "cover.png"))


def tile_alpha(cover, tile):
    x0, y0 = tile[0] * TILE, tile[1] * TILE
    return [cover.get_at((x0 + u, y0 + v))[3] for v in range(TILE) for u in range(TILE)]


def beside(tile):
    x, y = tile
    return ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))


class WoodsMapTests(unittest.TestCase):
    def test_the_map_is_the_whole_field_in_known_marks(self):
        self.assertEqual(len(WOODS_MAP), H)
        for row in WOODS_MAP:
            self.assertEqual(len(row), W)
            self.assertLessEqual(set(row), set("T=F-S.:GP,"))

    def test_the_party_never_meets_a_wall_it_cannot_see(self):
        floor = GrasslandInstance().floor
        for tile in floor:
            for step in beside(tile):
                if step not in floor and step[1] >= CLIFFS:
                    self.assertIn(step, SEEN, f"walking from {tile} into {step} stops at nothing")
        # The field's own edges, which the camera shows, are all woods or the river running off.
        for x in range(W):
            self.assertIn((x, H - 1), WOODS | RIVER)
        for y in range(CLIFFS, H):
            self.assertIn((0, y), WOODS | RIVER | woods.WEST_UNDER_TREES)
            self.assertIn((W - 1, y), WOODS | TRAIL_UNDER_TREES)

    def test_east_fence_runs_from_cliff_to_corner_with_a_clear_verge(self):
        x, gate = TRAIL_FENCE
        self.assertEqual(woods.STOCKADE_ORIGIN[1], CLIFFS)
        floor = GrasslandInstance().floor
        rail = pygame.image.load(str(prepare_woods.OUT / "trail-stockade.png"))
        left = (x - woods.STOCKADE_ORIGIN[0]) * TILE
        for y in range(CLIFFS, woods.BROKEN_RAIL[1]):
            self.assertIn((x-1, y), floor)
            if y != gate:
                self.assertIn((x, y), WOODS)
                band = rail.subsurface(left, (y-CLIFFS)*TILE, TILE, TILE)
                self.assertTrue(band.get_bounding_rect().height, y)

    def test_south_meadow_is_open_on_the_east_bank_only(self):
        floor = GrasslandInstance().floor
        self.assertEqual(woods.BROKEN_RAIL, (54, 46))
        self.assertTrue({(x, y) for y in range(33, 42) for x in range(41, 55)} <= floor)
        for y in range(35, H):
            west = min(x for x, row in RIVER if row == y)
            self.assertTrue(all((x, y) in WOODS for x in range(west)))

    def test_the_woods_leave_no_dead_end_pockets(self):
        floor = GrasslandInstance().floor
        for tile in floor - set(TRAIL_INSIDE) - set(woods.WEST_INSIDE):    # (the ways out, east and west, are no pockets)
            if any(step in WOODS for step in beside(tile)):
                walled = [step for step in beside(tile) if step not in floor]
                self.assertLess(len(walled), 3, f"{tile} is a pocket in the woods")

    def test_the_woods_keep_clear_of_every_road_and_landmark(self):
        landmarks = (set(ROAD) | set(TOWN_ROAD) | FENCE | RIDGE | ruins.BLOCKED | set(RIVER)
                     | {KORWARD, GATE, FROM_TOWN, CLIFF_DOORSTEP, (35, 5), (36, 5)})
        self.assertFalse(BLOCKED & landmarks)
        # A tile of open ground between the trees and every road, fence and ruin, so there is
        # always a way round them.
        near = {(x + dx, y + dy) for x, y in set(ROAD) | FENCE | ruins.BLOCKED
                for dx in (-1, 0, 1) for dy in (-1, 0, 1)} - set(ROAD) - TRAIL
        self.assertFalse(WOODS & near)

    def test_all_the_open_field_is_still_one_piece(self):
        floor = GrasslandInstance().floor
        self.assertEqual(BLOCKED & floor, set(TRAIL_INSIDE) | set(woods.WEST_INSIDE))    # only through the fence, and the old gate
        self.assertEqual(floor - reach((GATE[0], GATE[1] + 1), floor), set())
        for tile in ((11, 15), (18, 30), (26, 37), (21, 30), (45, 26), (48, 8)):
            if tile not in DEEP_WATER:
                self.assertIn(tile, floor)

    def test_the_old_trail_east_ends_at_the_fence_and_a_waystone_marks_the_fork(self):
        floor = GrasslandInstance().floor
        x, y = TRAIL_FENCE
        fork = (min(TRAIL)[0] - 1, y)
        self.assertTrue(TRAIL <= floor)
        self.assertIn(fork, ROAD)                                    # it leaves the road
        self.assertIn((x - 1, y), TRAIL)                             # and runs right up to the fence
        # Through the fence and a step on under the trees is ground once the watch opens it (the
        # sentry keeps it shut till then); the step after that is the way into the East Woods.
        self.assertEqual(TRAIL_INSIDE, (TRAIL_FENCE, (x + 1, y)))
        self.assertEqual(TRAIL_EAST, (x + 2, y))
        self.assertEqual(TRAIL_UNDER_TREES & floor, {(x + 1, y)})
        self.assertEqual({t[0] for t in TRAIL_UNDER_TREES}, set(range(x + 1, W)))
        self.assertIn((x, y - 1), WOODS)                             # woods either side of the fence,
        self.assertIn((x, y + 1), WOODS)                             # so there is no way round it
        self.assertNotIn(WAYSTONE, floor)
        self.assertLessEqual(max(abs(WAYSTONE[0] - fork[0]), abs(WAYSTONE[1] - fork[1])), 1)

    def test_the_drovers_road_leaves_the_field_by_a_gate_with_no_way_round_it(self):
        floor = GrasslandInstance().floor
        x, y = woods.WEST_GATE
        self.assertTrue(woods.TRACK_WEST <= floor)
        self.assertIn((x + 1, y), woods.TRACK_WEST | set(ROAD))
        self.assertEqual(woods.WEST_INSIDE, ((x, y), (x - 1, y)))
        self.assertEqual(woods.DROVERS_WEST, (x - 2, y))
        self.assertEqual(woods.WEST_PILLARS, {(x, y - 1), (x, y + 1)})
        shut = floor - {woods.WEST_GATE}
        self.assertNotIn((x - 1, y), reach((GATE[0], GATE[1] + 1), shut))
        for pillar in woods.WEST_PILLARS:                            # and trees beyond both its posts
            self.assertNotIn(pillar, floor)

    def test_any_mark_can_be_taken_off_the_map_to_open_the_way(self):
        opened = [row.replace("F", "=").replace("-", "=").replace("S", ".") for row in WOODS_MAP]
        marks = woods.read(opened)
        self.assertIsNone(woods.one(marks.get("F", ())))
        self.assertIsNone(woods.one(marks.get("S", ())))
        self.assertEqual(woods.read(WOODS_MAP)["T"], WOODS)
        cover = pygame.Surface((W * TILE, H * TILE), pygame.SRCALPHA)
        with patch.multiple(prepare_woods.M, TRAIL_FENCE=None, WAYSTONE=None, TRAIL=frozenset(),
                            TRAIL_UNDER_TREES=frozenset()):
            self.assertEqual(prepare_woods.track_mask(), {})
            self.assertIsNone(prepare_woods.trail_fence())
            self.assertIsNone(prepare_woods.trail_fence_open())
            prepare_woods.waystone(cover)
            prepare_woods.trail_into_dark(cover, [], {})
        self.assertEqual(cover.get_bounding_rect().size, (0, 0))


class WoodsLookTests(unittest.TestCase):
    def setUp(self):
        self.cover = cover_picture()

    def test_the_picture_is_the_size_of_the_field(self):
        self.assertEqual(self.cover.get_size(), (W * TILE, H * TILE))

    def test_trees_fill_every_tile_of_the_woods(self):
        for tile in WOODS:
            solid = sum(a == 255 for a in tile_alpha(self.cover, tile))
            self.assertGreater(solid, TILE * TILE // 3, tile)
        deep = [t for t in WOODS if all((t[0] + dx, t[1] + dy) in WOODS or not (0 <= t[0] + dx < W)
                                        or t[1] + dy >= H for dx in (-1, 0, 1) for dy in (-1, 0, 1))]
        self.assertTrue(deep)
        for tile in deep:                                            # inside the wood, no gaps at all
            self.assertEqual(min(tile_alpha(self.cover, tile)), 255, tile)

    def test_nothing_solid_stands_where_the_party_walks(self):
        floor = GrasslandInstance().floor
        for tile in floor - TRAIL - set(TRAIL_INSIDE) - woods.TRACK_WEST - set(woods.WEST_INSIDE):
            # Only the trees' soft shade reaches the open ground; never a needle or a trunk.
            self.assertLess(max(tile_alpha(self.cover, tile)), 128, tile)

    def test_the_trail_is_a_faint_track_that_starts_off_the_road(self):
        trail = sorted(TRAIL)
        for tile in trail[:prepare_woods.TRACK_GAP]:
            self.assertEqual(max(tile_alpha(self.cover, tile)), 0, tile)   # grass between it and the road
        worn = [sum(a == 255 for a in tile_alpha(self.cover, tile)) for tile in trail[prepare_woods.TRACK_GAP + 3:]]
        self.assertTrue(all(0 < n < TILE * TILE // 2 for n in worn), worn)   # a narrow track, grass either side

    def test_the_trail_runs_on_into_the_dark_under_the_trees(self):
        first, last = min(TRAIL_UNDER_TREES), max(TRAIL_UNDER_TREES)
        middle = lambda tile: self.cover.get_at((tile[0] * TILE + 8, tile[1] * TILE + 8))
        self.assertLess(sum(middle(last)[:3]), sum(middle(first)[:3]))        # darker the deeper it goes
        self.assertGreater(sum(a == 255 for a in tile_alpha(self.cover, TRAIL_FENCE)), TILE * 4)

    def test_the_waystone_stands_on_its_tile(self):
        self.assertGreater(sum(a == 255 for a in tile_alpha(self.cover, WAYSTONE)), 50)


class WoodsWorldTests(unittest.TestCase):
    def setUp(self):
        self.case = test_battle_ui.BattleIntegrationTests()
        self.case.setUp()
        self.addCleanup(self.case.tearDown)
        a = self.a = self.case.app
        a._play_music = Mock()
        a.grass_intro_seen = a.route_map = a.cordon_open = True
        a.encounters.step = Mock(return_value=False)
        a._change_area(True)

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

    def said(self, direction):
        """What is said when the party presses to talk facing `direction`."""
        shown = []
        self.a.dialogue.show = lambda lines, *rest, **named: shown.extend(lines)
        self.a.direction = direction
        self.a._activate()
        return " ".join(line.text for line in shown)

    def test_the_woods_are_drawn_into_the_field_where_the_party_sees_them(self):
        a = self.a
        self.place(52, 10)
        key = (55 // 8, 10 // 8)
        a.chunk_cache.pop(key, None)
        with_trees = a._build_chunk(key)
        a.field_look.cover = Mock()
        a.chunk_cache.pop(key, None)
        bare = a._build_chunk(key)
        spot = ((55 - key[0] * 8) * TILE + 8) * 3, ((10 - key[1] * 8) * TILE + 8) * 3
        self.assertNotEqual(with_trees.get(*spot), bare.get(*spot))
        # The river's own strips carry the trees too, where it runs out through the woods.
        bounds = next(s[0] for s in a.river.strips if s[0][1] <= 35 < s[0][3])
        left, top, right, _ = bounds
        tree = next(t for t in sorted(WOODS) if t[1] == 35 and left <= t[0] < right)
        at = ((tree[0] - left) * TILE + 8) * 3, ((tree[1] - top) * TILE + 8) * 3
        with_trees = a.river._draw_strip(bounds, 0).get(*at)
        a.field_look = None
        self.assertNotEqual(with_trees, a.river._draw_strip(bounds, 0).get(*at))

    def test_strips_far_from_the_woods_skip_them(self):
        look = self.a.field_look.layer("woods")
        self.assertFalse(look.touches(9, 0, 13, 3))                 # the falls, up by the cliffs
        self.assertTrue(look.touches(25, 36, 29, 39))               # where it runs out through the trees

    def test_the_party_stops_at_the_trees_and_at_the_fence(self):
        a = self.a
        a.party.append(member("Temur", TEMUR))
        edge = next(x for x in range(40, W) if (x + 1, 10) in WOODS)
        self.place(edge, 10, "right")
        self.step("right")
        self.assertEqual(a._world_tile(), (edge, 10))
        x, y = TRAIL_FENCE
        self.place(x - 2, y, "right")
        self.step("right")
        self.assertEqual(a._world_tile(), (x - 1, y))
        self.step("right")
        self.assertEqual(a._world_tile(), (x - 1, y))
        line = self.said("right").lower()
        self.assertIn("fence", line)
        self.assertIn("windehus", line)                              # and which way to go instead
        self.assertEqual(self.said("up"), "")                        # only when facing the fence

    def test_broken_rail_is_out_of_sight_at_the_gate_but_reachable_on_foot(self):
        a = self.a
        x, y = woods.BROKEN_RAIL
        self.place(TRAIL_FENCE[0] - 1, TRAIL_FENCE[1], "right")
        self.assertGreaterEqual(y*TILE, a.world_camera[1] + Caldrona_Lite.VIEW_H)
        self.assertEqual(a._world_tile()[0], x)
        for row in range(TRAIL_FENCE[1]+1, y):
            self.step("down")
            self.assertEqual(a._world_tile(), (x, row))
        self.assertEqual(a._facing_tile(), woods.BROKEN_RAIL)
        self.assertLess((y+1)*TILE, a.world_camera[1] + Caldrona_Lite.VIEW_H)
        self.step("down")
        self.assertEqual(a._world_tile(), (x, y-1))
        self.assertFalse(a.sentry.open)

    def test_walk_from_the_avenue_through_the_court_and_reload_beside_the_rail(self):
        self.place(31, 33)
        x, y = woods.BROKEN_RAIL
        for _ in range(4):
            self.step("down")
        for _ in range(x - 31):
            self.step("right")
        self.assertEqual(self.a._world_tile(), (x, 37))
        for _ in range(38, y):
            self.step("down")
        self.assertEqual(self.a._world_tile(), (x, y - 1))
        self.a._load_journey(capture(self.a))
        self.assertEqual(self.a._world_tile(), (x, y - 1))

    def test_the_waystone_points_the_way(self):
        x, y = WAYSTONE
        self.place(x, y - 1, "down")
        self.step("down")
        self.assertEqual(self.a._world_tile(), (x, y - 1))
        self.assertIn("WINDEHUS", self.said("down"))

    def test_nothing_is_said_where_a_mark_has_been_taken_off_the_map(self):
        x, y = TRAIL_FENCE
        self.place(x - 1, y, "right")
        with patch.object(Caldrona_Lite, "TRAIL_FENCE", None), patch.object(Caldrona_Lite, "WAYSTONE", None):
            self.assertFalse(self.a._interact_woods())

    def test_a_save_made_where_the_woods_now_stand_wakes_in_the_open(self):
        a = self.a
        for tile in ((0, 20), (W - 1, 30), (40, H - 1), TRAIL_FENCE, WAYSTONE, max(TRAIL_UNDER_TREES)):
            self.place(*tile)
            a._load_journey(capture(a))
            self.assertTrue(a.outdoors)
            self.assertIn(a._world_tile(), a.grassland_map.floor, tile)


if __name__ == "__main__":
    unittest.main()
