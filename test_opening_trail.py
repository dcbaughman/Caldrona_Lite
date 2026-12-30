"""The mountain over the opening trail: its art, where it stops the party, and Temur going into the dig."""
import time
import unittest
from unittest.mock import Mock

import pygame

import prepare_opening_trail as art
import test_battle_ui
from grassland import ENTRANCE
from opening_trail import SHOULDERS, UNDER_FACE

TILE = 16


class MountainArtTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        cls.cliff = pygame.image.load(str(art.OUT / "cliff.png"))
        cls.front = pygame.image.load(str(art.OUT / "portal-front.png"))

    def pixels(self, tile):
        """The band's pixels over a trail tile."""
        left, top = art.at(tile[0]), (tile[1] - art.TOP) * TILE
        return [self.cliff.get_at((left + u, top + v)) for v in range(TILE) for u in range(TILE)
                if top + v < self.cliff.get_height()]

    def test_the_band_spans_the_scene_with_room_to_shake(self):
        self.assertEqual(self.cliff.get_size(), (art.COLS * TILE + art.MARGIN * 2, art.H))
        self.assertEqual(self.front.get_size(), art.FRONT)

    def test_rock_stands_on_every_tile_the_party_cannot_walk(self):
        """No invisible walls: each blocked tile under the mountain is drawn solid."""
        for tile in sorted(UNDER_FACE):
            solid = sum(p.a == 255 for p in self.pixels(tile))
            self.assertGreater(solid, TILE * TILE * .9, tile)

    def test_the_mouth_is_open_ground_and_the_trail_below_is_left_to_the_meadow(self):
        mouth = (ENTRANCE[0], ENTRANCE[1] + 1)
        self.assertNotIn(mouth, UNDER_FACE)
        # Below the shoulders only loose shale strays onto the top edge of row 5; the rest is the meadow.
        top = (5 - art.TOP) * TILE
        for x in range(23, 42):
            if abs(x - ENTRANCE[0]) > 1:
                for v in range(top + 5, self.cliff.get_height()):
                    for u in range(art.at(x), art.at(x) + TILE):
                        self.assertLess(self.cliff.get_at((u, v)).a, 160, (x, v))

    def test_the_shoulders_come_forward_at_both_ends(self):
        for side in SHOULDERS:
            for x in side:
                self.assertIn((x, ENTRANCE[1] + 2), UNDER_FACE)
        self.assertNotIn((ENTRANCE[0], ENTRANCE[1] + 2), UNDER_FACE)


class TrailTests(unittest.TestCase):
    def setUp(self):
        case = test_battle_ui.BattleIntegrationTests()
        case.setUp()
        self.addCleanup(case.tearDown)
        a = self.a = case.app
        a._play_sfx = Mock()
        a._play_music = Mock()
        a._draw_menu()
        a.selection = 0
        a._activate()
        a.dialogue.clear()
        self.trail = a.opening_trail

    def test_the_party_walks_up_to_the_mouth_but_never_onto_the_rock(self):
        t = self.trail
        for tile in UNDER_FACE:
            self.assertFalse(t.walkable(tile), tile)
        self.assertTrue(t.walkable((ENTRANCE[0], ENTRANCE[1] + 1)))
        self.assertTrue(t.walkable((ENTRANCE[0], ENTRANCE[1] + 2)))
        t.branto_gifted = t.met = True
        t.temur = None
        t.position, t.direction = (ENTRANCE[0] - 1, ENTRANCE[1] + 2), "up"
        t.update("up", 100)
        self.assertEqual(t.position, (ENTRANCE[0] - 1, ENTRANCE[1] + 2))

    def test_temur_walks_in_under_the_lintel(self):
        a, c, t = self.a, self.a.canvas, self.trail
        t.met = True
        t.depart_at = time.monotonic() - .6
        t.update(None, time.monotonic())
        order = c.find_all()
        self.assertLess(order.index(t.temur_item), order.index(t.portal_front))
        self.assertLess(order.index(t.hero_item), order.index(t.portal_front))
        self.assertLess(order.index(t.mouth), order.index(t.temur_item))

    def test_the_rumble_sheds_shale_onto_the_mouths_floor_and_shakes_the_face(self):
        c, t = self.a.canvas, self.trail
        start = c.coords(t.mouth)
        t.rumble_at = 0
        t.update_rumble(.9)
        self.assertTrue(t.rubble)
        self.assertTrue(all(c.type(item) == "image" for item in t.rubble))
        t.update_rumble(1.0)
        t.update_rumble(1.9)
        self.assertEqual(c.coords(t.mouth), start)
        mouth_x, mouth_y = t.point(ENTRANCE)
        for item in t.rubble:
            x, y = c.coords(item)
            self.assertLess(abs(x - mouth_x), 30)
            self.assertGreater(y, mouth_y + 40)          # down on the floor, below the lintel
        self.assertTrue(t.finished)


if __name__ == "__main__":
    unittest.main()
