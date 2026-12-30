"""The open ground: no tile grid showing through the grass, one kind of dirt for every road, and in the
Hushwood a shore and glades that wander without ever putting water where the party walks."""
from pathlib import Path
import unittest

import pygame

import grassland as G
import hushwood as H
import prepare_meadow
import prepare_town_tiles as T
import windehus

ASSETS = Path(__file__).resolve().parent / "assets"


def load(name):
    return pygame.image.load(str(ASSETS / f"{name}.png"))


def lum(c):
    return .3 * c[0] + .59 * c[1] + .11 * c[2]


def pattern(picture, tiles):
    """How strongly a 16 px grid shows: average the brightness of each of a tile's 256 pixels over many
    tiles, and take the spread. Grass with no pattern averages out nearly flat."""
    means = [sum(lum(picture.get_at((x * 16 + u, y * 16 + v))) for x, y in tiles) / len(tiles) for v in range(16) for u in range(16)]
    middle = sum(means) / 256
    return (sum((m - middle) ** 2 for m in means) / 256) ** .5


class MeadowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        cls.meadow, cls.fields = load("grassland/meadow"), load("grassland/fields")

    def test_no_grid_shows_through_the_grass(self):
        self.assertLess(pattern(self.meadow, [(x, y) for x in range(32) for y in range(32)]), 1.2)
        # The same measure on the old way, one tile laid beside the next, for scale.
        old = load("grassland/meadow0")
        self.assertGreater(pattern(old, [(0, 0)]), 8)

    def test_the_meadow_is_bigger_than_the_screen_and_repeats_without_a_seam(self):
        w, h = self.meadow.get_size()
        self.assertGreaterEqual((w, h), (320, 180))
        step = lambda a, b: abs(lum(self.meadow.get_at(a)) - lum(self.meadow.get_at(b)))
        inside = sum(step((x, y), (x + 1, y)) for x in range(100, 110) for y in range(h)) / (10 * h)
        seam = sum(step((w - 1, y), (0, y)) for y in range(h)) / h
        self.assertLess(seam, inside * 1.35)

    def test_the_fields_and_the_first_screen_are_covered(self):
        self.assertEqual(self.fields.get_size(), (G.GrasslandInstance.width * 16, G.GrasslandInstance.height * 16))
        opening = load("opening-trail/ground")
        self.assertEqual(opening.get_size(), (320, 180))                 # the whole screen, to its bottom edge

    def test_every_road_is_the_towns_dirt(self):
        brown = lambda c: c[0] > c[1] > c[2] and c[0] - c[2] > 18 and c[0] - c[1] > 10
        opening, town = load("opening-trail/ground"), load("town/windehus-ground")
        spots = [(self.fields, x * 16, y * 16) for x, y in sorted(G.ROAD | G.TOWN_ROAD)]
        spots += [(opening, 160, y * 16) for y in range(3, 11)]
        spots += [(town, x * 16, y * 16) for x in windehus.ROAD_OUT for y in range(29, windehus.HEIGHT)]
        shades = []
        for picture, px, py in spots:
            middle = [picture.get_at((px + u, py + v))[:3] for u in range(5, 11) for v in range(5, 11)]
            self.assertGreater(sum(map(brown, middle)), 30, (px, py))
            shades.append(sum(map(lum, middle)) / 36)
        self.assertLess(max(shades) - min(shades), 34)                   # one dirt, light and dark of it

    def test_the_towns_ground_lies_on_the_same_meadow(self):
        town = load("town/windehus-ground")
        same = sum(town.get_at((x, y))[:3] == self.meadow.get_at((x, y))[:3] for x in range(400, 448) for y in range(96, 144))
        self.assertGreater(same, 48 * 48 * .9)


class HushwoodGroundTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        cls.water = load("hushwood/water-0")

    def wet(self, x, y):
        return self.water.get_at((x, y))[3] > 0

    def test_no_water_anywhere_the_party_can_stand(self):
        for tx, ty in H.floor():
            self.assertFalse(any(self.wet(tx * 16 + u, ty * 16 + v) for u in range(16) for v in range(16)), (tx, ty))

    def test_the_shore_wanders_and_never_runs_square_for_long(self):
        # From the second tile on: trees lean out over the water at the map's west edge.
        edge = [next(y for y in range(H.HEIGHT * 16) if self.wet(x, y)) for x in range(16, H.WIDTH * 16)]
        longest = run = 1
        for a, b in zip(edge, edge[1:]):
            run = run + 1 if a == b else 1
            longest = max(longest, run)
            self.assertLess(abs(a - b), 9)                                # no straight drop of a whole tile
        self.assertLess(longest, 48)                                      # and no flat run of three tiles


if __name__ == "__main__":
    unittest.main()
