"""The old city round the Sunrest chapel, the sentry on the east woods and the mountain's new height:
the paving runs from the ruins down to the woods and never over water, road or trees, its chests
open once and are remembered, the sentry walks his beat and turns the party back, and the cliffs
stand only where the party cannot walk."""
import unittest
from unittest.mock import Mock

import pygame

import old_city
import prepare_mountain
import prepare_old_city
import ruins
import sentry
from grassland import GrasslandInstance, RIDGE, ROAD, TOWN_ROAD
from old_city import CHEST_IDS, FLAGSTONES, MARBLE, OLD_CITY_CHESTS, OLD_CITY_MAP, PAVED
from river import RIVER
from save_game import SaveError, capture, validate
import test_battle_ui
from test_river import reach
from woods import BLOCKED as WOODS_BLOCKED, TRAIL, WOODS

W, H = GrasslandInstance.width, GrasslandInstance.height
TILE = 16


def tile_alpha(picture, tile):
    x0, y0 = tile[0] * TILE, tile[1] * TILE
    return [picture.get_at((x0 + u, y0 + v))[3] for v in range(TILE) for u in range(TILE)]


class OldCityMapTests(unittest.TestCase):
    def test_the_map_covers_the_field_in_known_marks(self):
        self.assertEqual((len(OLD_CITY_MAP[0]), len(OLD_CITY_MAP)), (W, H))
        self.assertTrue(all(len(row) == W and set(row) <= set("MPpC.") for row in OLD_CITY_MAP))

    def test_the_paving_keeps_off_water_road_and_trees(self):
        self.assertFalse(PAVED & (set(RIVER) | set(ROAD) | set(TOWN_ROAD) | RIDGE | WOODS_BLOCKED | TRAIL))

    def test_the_avenue_runs_from_the_road_to_the_woods(self):
        road_side = {(x, y + 1) for x, y in ROAD}
        self.assertTrue(FLAGSTONES & road_side)
        avenue = {t for t in FLAGSTONES if t[0] in range(29, 33)}
        self.assertEqual({y for _, y in avenue}, set(range(19, 42)))
        court = {(x, y) for x in range(33, 41) for y in range(35, 42)}
        self.assertTrue(ruins.BLOCKED & court)
        self.assertTrue(FLAGSTONES & court)
        self.assertTrue(any((x, y + 1) in WOODS for x, y in PAVED))      # right up to the tree line

    def test_the_chapel_floor_is_marble_under_its_ruins(self):
        chapel = {t for t in ruins.BLOCKED if 15 <= t[0] <= 21 and 22 <= t[1] <= 27}
        self.assertTrue(chapel)
        self.assertLessEqual(chapel, MARBLE)

    def test_every_paved_tile_but_the_chests_is_ground_the_party_can_walk_to(self):
        floor = GrasslandInstance().floor
        open_paving = PAVED - ruins.BLOCKED - set(OLD_CITY_CHESTS)
        self.assertLessEqual(open_paving, floor)
        self.assertLessEqual(open_paving, reach((32, 4), floor))

    def test_each_chest_stands_on_the_paving_and_can_be_reached(self):
        floor = GrasslandInstance().floor
        reached = reach((32, 4), floor)
        self.assertEqual(set(OLD_CITY_CHESTS), old_city.MARKS["C"])
        self.assertEqual(len(CHEST_IDS), len(OLD_CITY_CHESTS))
        for (x, y), (key, rewards) in OLD_CITY_CHESTS.items():
            self.assertNotIn((x, y), floor)
            self.assertTrue(any(t in reached for t in ((x, y + 1), (x - 1, y), (x + 1, y), (x, y - 1))), key)
            self.assertTrue(rewards)


class OldCityArtTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        cls.ground = pygame.image.load(str(prepare_old_city.OUT / "ground.png"))
        cls.mountain = pygame.image.load(str(prepare_mountain.OUT / "cover.png"))

    def test_the_pictures_are_the_size_of_the_field(self):
        self.assertEqual(self.ground.get_size(), (W * TILE, H * TILE))
        self.assertEqual(self.mountain.get_size(), (W * TILE, H * TILE))

    def test_whole_paving_is_mostly_stone_and_broken_paving_mostly_grass(self):
        whole = [sum(a == 255 for a in tile_alpha(self.ground, t)) for t in FLAGSTONES | MARBLE]
        broken = [sum(a == 255 for a in tile_alpha(self.ground, t)) for t in old_city.BROKEN]
        self.assertGreater(sum(whole) / len(whole), TILE * TILE * .7)
        self.assertLess(sum(broken) / len(broken), TILE * TILE * .5)

    def test_nothing_is_paved_over_the_river_the_road_or_the_trees(self):
        for tile in set(RIVER) | set(ROAD) | WOODS_BLOCKED:
            if 0 <= tile[0] < W and 0 <= tile[1] < H:
                self.assertEqual(max(tile_alpha(self.ground, tile)), 0, tile)

    def test_the_new_ruin_pieces_are_drawn(self):
        for name in ("statue", "basin"):
            piece = pygame.image.load(str(prepare_old_city.RUINS / f"{name}.png"))
            self.assertEqual(piece.get_size(), (32, 32))
            self.assertGreater(sum(piece.get_at((x, y))[3] == 255 for x in range(32) for y in range(32)), 150)

    def test_the_mountain_is_solid_rock_and_leaves_the_ground_open(self):
        for tile in prepare_mountain.MOUNTAIN:
            self.assertEqual(min(tile_alpha(self.mountain, tile)), 255, tile)
        for tile in GrasslandInstance().floor:
            # Only the cliffs' soft shadow reaches the grass; never a rock.
            self.assertLess(max(tile_alpha(self.mountain, tile)), 128, tile)

    def test_the_cliffs_have_faces_and_the_ridge_a_lit_slope(self):
        x0, y = 17 * TILE, 14 * TILE + 12                      # the foot of the ridge, a cliff face
        face = [self.mountain.get_at((x0 + u, y))[:3] for u in range(TILE)]
        top = [self.mountain.get_at((x0 + u, 6 * TILE + 8))[:3] for u in range(TILE)]
        self.assertLess(sum(map(sum, face)), sum(map(sum, top)))   # the face in shadow, the top in the sun
        west = sum(sum(self.mountain.get_at((14 * TILE + 8, 8 * TILE + v))[:3]) for v in range(TILE))
        east = sum(sum(self.mountain.get_at((20 * TILE + 8, 8 * TILE + v))[:3]) for v in range(TILE))
        self.assertGreater(west, east)                           # lit on its west slope

    def test_the_falls_and_the_town_road_are_left_open(self):
        for tile in set(TOWN_ROAD):
            self.assertEqual(max(tile_alpha(self.mountain, tile)), 0, tile)


class FieldTests(unittest.TestCase):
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
        a.x, a.y = (x + .5) * TILE, (y + .5) * TILE
        a.direction = direction
        a._update_world(force=True)

    def said(self, direction):
        shown = []
        self.a.dialogue.show = lambda lines, *rest, **named: shown.extend(lines)
        self.a.direction = direction
        self.a._activate()
        return " ".join(line.text for line in shown)


class FieldChestTests(FieldTests):
    def test_a_chest_opens_once_and_is_remembered(self):
        a = self.a
        (x, y), (key, rewards) = next(iter(OLD_CITY_CHESTS.items()))
        item = a.field_chest_items[x, y]
        self.place(x, y + 1, "up")
        self.assertEqual(a.canvas.itemcget(item, "state"), "normal")
        a._receive_loot = Mock()
        first = self.said("up")
        self.assertIn(key, a.cave_story["field_chests"])
        self.assertEqual(a._receive_loot.call_count, len(rewards))
        self.assertNotIn("empty", first)
        self.assertIn("empty", self.said("up"))
        self.assertEqual(a._receive_loot.call_count, len(rewards))
        saved = capture(a)
        validate(saved)
        a.cave_story["field_chests"] = []
        a._load_journey(saved)
        self.assertEqual(a.cave_story["field_chests"], [key])

    def test_the_party_cannot_walk_onto_a_chest(self):
        a = self.a
        x, y = min(OLD_CITY_CHESTS)
        self.assertFalse(a._can_walk_world((x + .5) * TILE, (y + .5) * TILE))

    def test_saves_name_only_real_chests_and_older_saves_still_load(self):
        saved = capture(self.a)
        saved["cave_story"]["field_chests"] = ["not_a_chest"]
        with self.assertRaises(SaveError):
            validate(saved)
        saved["cave_story"].pop("field_chests")
        validate(saved)
        self.a._load_journey(saved)
        self.assertEqual(self.a.cave_story["field_chests"], [])

    def test_chests_are_hidden_away_from_the_fields(self):
        a = self.a
        a._change_area(False)
        a._update_world(force=True)
        for item in a.field_chest_items.values():
            self.assertEqual(a.canvas.itemcget(item, "state"), "hidden")


class SentryTests(FieldTests):
    def walk(self, seconds, step=.05):
        guard, now = self.a.sentry, 1000.0
        guard.last = now
        for _ in range(int(seconds / step)):
            now += step
            guard.update(now)
        return now

    def test_he_walks_his_beat_along_the_woods_and_turns(self):
        guard = self.a.sentry
        self.place(40, 30)
        seen = {guard.tile}
        guard.last = 0.0
        now = 0.0
        for _ in range(1200):
            now += .05
            guard.update(now)
            seen.add(guard.tile)
        north, south = sentry.BEAT
        self.assertIn(north, seen)
        self.assertIn(south, seen)
        self.assertTrue(all(t[0] == north[0] for t in seen))
        floor = GrasslandInstance().floor
        self.assertLessEqual(seen, floor)
        self.assertTrue(any((x + 1, y) in WOODS or (x + 2, y) in WOODS for x, y in seen))   # by the trees

    def test_he_blocks_his_tile_and_waits_for_the_party(self):
        a, guard = self.a, self.a.sentry
        guard.tile, guard.next, guard.goal = (53, 15), None, sentry.BEAT[1]
        self.assertFalse(a._can_walk_world(53.5 * TILE, 15.5 * TILE))
        self.place(53, 16, "up")
        self.walk(2)
        self.assertEqual(guard.tile, (53, 15))                 # the party stands in his way
        self.assertIsNone(guard.next)

    def test_he_turns_the_party_back(self):
        a, guard = self.a, self.a.sentry
        guard.tile, guard.next = (53, 15), None
        self.place(52, 15, "right")
        first = self.said("right")
        self.assertIn("Authorized personnel only", first)
        self.assertIn("Authorized personnel only", self.said("right"))
        self.assertEqual(self.said("left"), "")

    def test_he_stands_still_while_anyone_talks(self):
        a, guard = self.a, self.a.sentry
        self.place(40, 30)
        a.dialogue.active = True
        start = guard.tile, guard.next, guard.progress
        self.walk(3)
        self.assertEqual((guard.tile, guard.next, guard.progress), start)
        a.dialogue.active = False

    def test_he_is_only_in_the_fields(self):
        a = self.a
        self.place(50, 13)
        self.assertEqual(a.canvas.itemcget(a.sentry.item, "state"), "normal")
        a._change_area(False)
        a._update_world(force=True)
        self.assertEqual(a.canvas.itemcget(a.sentry.item, "state"), "hidden")
        self.assertFalse(a.sentry.blocks(a.sentry.tile))


if __name__ == "__main__":
    unittest.main()
