"""Living trees, round the Sunrest fields and along the Mill Road: where they stand, and how they move."""
from pathlib import Path
from random import Random
import time
import unittest
from unittest.mock import patch

import pygame

import field_grass
from living_trees import GREENS, LEANS, LIGHTS, MIDDLE, WIDE
import mill_road_map as mill
import prepare_mill_road
import prepare_woods
from river import RIVER
from woods import BLOCKED, WOODS

ROOT = Path(__file__).resolve().parent
TILE = 16


class LivingTreesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.country = field_grass.fields()
        cls.grove = cls.country.grove

    def test_they_are_the_pines_that_were_painted(self):
        """prepare_woods.py writes down where it puts them. If the wood is painted again, so is that."""
        pool = prepare_woods.pine_pool()
        painted = [(foot, left, *key) for foot, left, key in prepare_woods.clear_the_road(prepare_woods.place_pines(pool), pool)]
        self.assertEqual(field_grass._trees(ROOT / "assets" / "woods" / "pines.txt"), painted)
        self.assertEqual(len(self.grove.trees), len(painted))

    def test_what_is_under_them_is_the_same_wood(self):
        cover, floor = (pygame.image.load(str(ROOT / "assets" / "woods" / f"{name}.png")) for name in ("cover", "floor"))
        self.assertEqual(cover.get_size(), floor.get_size())
        bare = 0
        for y in range(0, cover.get_height(), 3):
            for x in range(0, cover.get_width(), 3):
                there, under = cover.get_at((x, y)), floor.get_at((x, y))
                if there[3] < 255:                              # the open field, and the shade on it
                    self.assertTrue(under == there or (x // TILE, y // TILE) in BLOCKED | RIVER, (x, y))
                elif under != there:
                    self.assertIn(under[3], (0, 44, 88, 118, 255))      # the roof of the wood, grass, or grass in its shade
                    bare += 1
        self.assertGreater(bare, 15000)                         # there were pines there

    def test_the_fields_and_the_mill_road_have_them_and_the_moor_does_not_yet(self):
        self.assertIs(field_grass.COUNTRIES["fields"]().grove, self.grove)
        self.assertIs(field_grass.COUNTRIES["road"]().grove, field_grass.road().grove)
        self.assertIs(field_grass.road().grove.pines, self.grove.pines)         # out of the same pictures
        self.assertIsNone(field_grass.COUNTRIES["moor"]().grove)
        self.assertIsNone(field_grass.fields(still=True).grove)
        self.assertIsNone(field_grass.road(still=True).grove)

    def test_the_mill_road_has_the_pines_that_were_painted_there(self):
        names = "M", "COLS", "ROWS", "W", "H", "CLIFF_ROWS", "RIVER"
        self.enterContext(patch.multiple(prepare_woods, **{name: getattr(prepare_woods, name) for name in names}))
        prepare_mill_road.borrow_the_woods()
        painted = [(foot, left, *key) for foot, left, key in prepare_woods.place_pines(prepare_woods.pine_pool())]
        self.assertEqual(field_grass._trees(ROOT / "assets" / "mill-road" / "pines.txt"), painted)
        wood = mill.marks("T")
        for foot, left, *_ in painted:
            x, y = int(left + MIDDLE) // TILE, (foot - 4) // TILE
            if 0 <= x < mill.WIDTH and y < mill.HEIGHT:
                self.assertIn((x, y), wood)

    def test_only_the_wood_is_different_on_the_mill_road(self):
        was, now, bare = field_grass.road(still=True).ground, field_grass.road().ground, 0
        self.assertEqual(was.get_size(), now.get_size())
        for y in range(0, was.get_height(), 3):
            for x in range(0, was.get_width(), 3):
                if was.get_at((x, y)) != now.get_at((x, y)):
                    self.assertEqual(mill.at(x // TILE, y // TILE), "T", (x, y))
                    bare += 1
        self.assertGreater(bare, 3000)

    def test_only_the_wood_is_different(self):
        """Out in the open the ground is dot for dot what it was with the painted pines."""
        was, now = field_grass.fields(still=True), self.country
        for y in range(0, 640, 5):
            for x in range(0, 1024, 7):
                if (x // TILE, y // TILE) not in WOODS | BLOCKED | RIVER and y >= 48:
                    self.assertEqual(was.ground.get_at((x, y)), now.ground.get_at((x, y)), (x, y))

    def test_none_of_them_stands_or_leans_far_out_over_open_ground(self):
        """People are drawn in front of the wood, so a bough may reach a little way over the grass, but not a tree."""
        grove, far = self.grove, 0
        for foot, left, _, _, _, _, parts in grove.trees:
            tx, ty = int(left + MIDDLE) // TILE, (foot - 4) // TILE
            if 0 <= tx < 64 and ty < 40:
                self.assertTrue((tx, ty) in WOODS or (tx, ty) in RIVER, (tx, ty))
            for _, _, x, _, give, _ in parts:
                far = max(far, give * 1.6)
        self.assertLess(far, 9)
        self.assertGreater(far, 3)
        self.assertTrue(WOODS <= BLOCKED)

    def test_a_gust_goes_through_the_wood_in_time(self):
        grove, wind = self.grove, self.grove.wind
        here, there = wind.index(5000, 480), wind.index(5000 + wind.SPEED * wind.CELL, 480)
        for now in (3.0, 7.5, 20.25):
            for reach in (grove.trunk, grove.boughs):
                self.assertEqual(reach[(here + wind.shift(now)) & wind.MASK], reach[(there + wind.shift(now + 1)) & wind.MASK])

    def test_a_tree_is_slower_than_the_grass(self):
        """The trunk takes a gust later than the boughs, and turns less often."""
        def turns(leans):
            return sum((b - a) * (c - b) < 0 for a, b, c in zip(leans, leans[1:], leans[2:]))
        wind = self.grove.wind
        self.assertLess(turns(self.grove.trunk), .8 * turns(wind.answer(wind.SPRING, wind.DRAG)))
        self.assertGreater(max(self.grove.trunk), .7)

    def test_they_move_and_the_ground_under_them_does_not(self):
        sheets = []
        for now in (50.0, 50.0, 51.0):
            sheet = pygame.Surface((322, 182), 0, 32)
            sheet.fill((90, 100, 40))
            self.grove.paint(sheet, 640, 400, now)
            sheets.append(sheet)
        same, again, later = (pygame.image.tobytes(sheet, "RGB") for sheet in sheets)
        self.assertEqual(same, again)
        self.assertNotEqual(same, later)
        self.assertEqual(sheets[2].get_at((60, 40))[:3], (90, 100, 40))     # out in the meadow there are none

    def test_every_tree_in_view_is_there_whichever_way_it_came_into_it(self):
        for left, top in ((640, 400), (703, 458), (100, 300), (0, 460)):
            self.grove.within = None
            sheet = pygame.Surface((322, 182), 0, 32)
            self.grove.paint(sheet, left, top, 50.0)
            near = {id(tree) for tree in self.grove.near}
            for tree in self.grove.trees:
                foot, x, crown = tree[:3]
                if left - WIDE - 8 < x < left + 322 + 6 and top < foot and crown < top + 182:
                    self.assertIn(id(tree), near, (left, top, foot, x))

    def test_their_pictures_are_all_got_ready_and_are_few(self):
        grove = self.grove
        grove.wind.strength = 1.0
        while grove.waiting:
            grove.tend(time.perf_counter, time.perf_counter() + .05)
        made = {key: set(bank) for key, bank in grove.pines.banks.items()}
        sheet = pygame.Surface((322, 182), 0, 32)
        for n in range(200):
            grove.paint(sheet, 640, 400, 80 + n / 9)
        self.assertEqual(made, {key: set(bank) for key, bank in grove.pines.banks.items()})
        pictures = [picture for bank in grove.pines.banks.values() for picture in bank.values()]
        self.assertLess(sum(p.get_width() * p.get_height() * 4 for p in pictures), 12_000_000)
        self.assertTrue(all(lean in LEANS and 0 <= light < LIGHTS for bank in made.values() for lean, light in bank))

    def test_needles_come_off_them_only_in_a_gust(self):
        grove, rng = self.grove, Random(4)
        sheet = pygame.Surface((322, 182), 0, 32)
        grove.paint(sheet, 640, 400, 50.0)
        shed = [grove.shed(50 + n / 20, rng) for n in range(600)]
        off = [needle for needle in shed if needle]
        self.assertTrue(20 < len(off) < 500)
        self.assertTrue(all(0 < up < 80 for _, _, up, _ in off))
        self.assertEqual(set(GREENS), {tree[3] for tree in grove.trees})


if __name__ == "__main__":
    unittest.main()
