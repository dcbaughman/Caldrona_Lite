"""Living grass, in a corner of the Mill Road: where it grows, and how it moves."""
from pathlib import Path
import unittest

import pygame

import field_grass
from living_grass import LEANS, PATCH, PRESSES, TILE, Lawn, Meadow, Wind
import mill_road_map as mill

ROOT = Path(__file__).resolve().parent


class LivingGrassTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        marks = {(x, y): mark == '"' for y, row in enumerate(mill.MAP) for x, mark in enumerate(row) if mark in '."'}
        ground = pygame.image.load(str(ROOT / "assets" / "mill-road" / "ground.png"))
        cls.ground = pygame.Surface(ground.get_size(), 0, 32)
        cls.ground.blit(ground, (0, 0))
        cls.meadow = Meadow(cls.ground, field_grass.lie_of_the_land(marks))
        cls.around = [cls.meadow.patch((x, y)) for x in range(9, 12) for y in range(14, 17)]

    def stir(self, start, seconds, walkers=()):
        self.meadow.walkers = list(walkers)
        for n in range(1, round(seconds * 20) + 1):
            for patch in self.around:
                self.meadow.stir(patch, start + n / 20)

    def flat(self):
        return sum(state[2] > .25 for patch in self.around for state in patch.bent.values())

    def test_it_grows_only_where_the_map_has_grass(self):
        m = self.meadow
        self.assertGreater(len(m.x), 500)
        self.assertEqual({mill.at(x // TILE, y // TILE) for x, y in zip(m.x, m.y)} - set('."'), set())

    def test_it_stays_knee_high(self):
        self.assertLessEqual(max(bank.shape.size for bank in self.meadow.banks), 8)         # a person is 16

    def test_the_wind_goes_by_in_time(self):
        """What one place has now, the next one down the wind has a moment later."""
        wind = Wind()
        here = wind.index(400, 700)
        distances = [(wind.shift(t) - wind.shift(t + 1)) & wind.MASK for t in range(60)]
        self.assertLess(min(distances), Wind.SPEED * .75)
        self.assertGreater(max(distances), Wind.SPEED * 1.25)
        for now, cells in enumerate(distances):
            self.assertTrue(9 <= cells <= 25)
            there = wind.index(400 + cells * Wind.CELL, 700)
            self.assertEqual(wind.bend[(here + wind.shift(now)) & wind.MASK], wind.bend[(there + wind.shift(now + 1)) & wind.MASK])
        self.assertGreater(max(wind.bend) - min(wind.bend), 40)

    def test_less_of_it_gets_in_behind_something_and_in_a_calmer_country(self):
        """Close up to a wood or a wall grass goes over less far than behind it, and there less far than out in the open."""
        wind = Wind()

        def goes_over(lee):
            return sum(abs(lean * wind.gives[lee * len(Wind.GIVES) + 1]) for lean in wind.leans)

        self.assertGreater(goes_over(0), 1.5 * goes_over(1))
        self.assertGreater(goes_over(1), 1.8 * goes_over(2))
        pictures = lambda lee: len({pic for (_, give), poses in wind.poses.items() if give // len(Wind.GIVES) == lee for pic in poses})
        self.assertGreater(pictures(0), pictures(2))
        brisk = pictures(0)
        gust = [wind.shift(t) for t in range(30)]
        wind.strength, wind.pace = .45, .5
        self.assertLess(pictures(0), brisk)
        gone = lambda shifts: sum((a - b) & wind.MASK for a, b in zip(shifts, shifts[1:]))
        self.assertLess(gone([wind.shift(t) for t in range(30)]), .6 * gone(gust))

    def test_a_strength_it_has_had_before_looks_the_same_again(self):
        wind = Wind()
        was = {key: list(poses) for key, poses in wind.poses.items()}
        held = wind.poses[5, 1]
        wind.strength = .3
        self.assertNotEqual(was[5, 1], held)                                    # (whoever has hold of the list sees it change)
        wind.strength = 1.0
        self.assertEqual(was, wind.poses)

    def test_a_flower_bed_is_full_of_its_own_flower(self):
        lawn = Lawn(self.ground, lambda x, y: 3.0, beds={(10, 45): "poppy"})
        lawn.patch((10 * TILE // PATCH[0], 45 * TILE // PATCH[1]))
        there = lambda n: (lawn.x[n] // TILE, lawn.y[n] // TILE) == (10, 45)
        kinds = [(there(n), bank.shape.flower) for n, bank in enumerate(lawn.banks)]
        inside = [flower for here, flower in kinds if here]
        self.assertGreaterEqual(inside.count("poppy"), 3)
        self.assertNotIn("poppy", [flower for here, flower in kinds if not here])

    def test_people_tread_it_down_and_it_gets_up_again(self):
        x, y = 43.5 * TILE, 48 * TILE - 1
        self.stir(300, .5, [(x, y, 0, 0)])
        self.assertGreater(self.flat(), 5)
        self.stir(301, 6)
        self.assertEqual([len(patch.bent) for patch in self.around], [0] * len(self.around))

    def test_only_what_is_there_is_painted(self):
        patch = self.around[4]
        self.meadow.stir(patch, 200)
        self.assertEqual(self.meadow.paint(patch).get_size(), PATCH)
        self.assertTrue(all(0 <= bank.index(pic) < LEANS * PRESSES * 4 for bank in patch_banks(self.meadow, patch) for pic in bank if pic))

    def test_planting_a_row_at_a_time_comes_to_the_same_meadow(self):
        slowly = Meadow(self.ground, self.meadow.height)
        rows = 1
        while not slowly.tend((10, 15)):
            rows += 1
        self.assertGreater(rows, 10)
        at_once = Meadow(self.ground, self.meadow.height)
        at_once.patch((10, 15))
        self.assertGreater(len(slowly.x), 40)
        self.assertEqual((slowly.x, slowly.y, slowly.size), (at_once.x, at_once.y, at_once.size))


def patch_banks(meadow, patch):
    return [meadow.banks[i] for i in patch.own[:10]]


if __name__ == "__main__":
    unittest.main()
