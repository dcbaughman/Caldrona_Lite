"""The breeze the fields have where the living grass can't be drawn (field_grass.py). It follows the field, including while
the camera scrolls."""

import unittest
from unittest.mock import patch

import grass_wind
import mill_road_map as mill
import test_mill_road
import test_story_scenes


class WindTests(unittest.TestCase):
    def setUp(self):
        elsewhere = patch("field_grass.available", return_value=False)
        elsewhere.start()
        self.addCleanup(elsewhere.stop)

    def test_field_wind_is_anchored_below_walkers_and_leaves_with_the_map(self):
        case = test_story_scenes.StoryCase()
        case.setUp()
        self.addCleanup(case.doCleanups)
        case.place((32, 10))
        a = case.a
        c, wind = a.canvas, a.meadow_wind
        self.assertTrue(wind.visible)
        self.assertTrue(wind.visible.keys().isdisjoint(grass_wind.ROAD | grass_wind.RIVER))
        order = list(c.find_all())
        blades = c.find_withtag(grass_wind.TAG)
        self.assertLess(order.index(c.find_withtag("world")[-1]), order.index(blades[0]))
        self.assertLess(order.index(blades[-1]), order.index(a.field_walkers[0][2]))
        roots = {item: c.coords(item) for item in blades}
        wind.animate(0)
        frames = [c.itemcget(item, "image") for item in blades]
        wind.animate(1)
        self.assertNotEqual(frames, [c.itemcget(item, "image") for item in blades])
        self.assertEqual(roots, {item: c.coords(item) for item in blades})
        case.place((33, 10))
        for item in roots.keys() & set(c.find_withtag(grass_wind.TAG)):
            x, y = roots[item]
            self.assertEqual(c.coords(item), [x - 16 * wind.scale, y])
        case.place((32, 10))
        self.assertEqual(set(map(tuple, roots.values())), {tuple(c.coords(i)) for i in c.find_withtag(grass_wind.TAG)})
        a._change_area(False)
        self.assertFalse(c.find_withtag(grass_wind.TAG))

    def test_mill_road_respects_tall_grass_and_tracks(self):
        case = test_mill_road.MillVisitTests()
        case.setUp()
        self.addCleanup(case.doCleanups)
        case.go(entered=True)
        case.stand(22, 44)
        wind = case.a.meadow_wind
        self.assertEqual(wind.area, "road")
        self.assertIn("tall", {patch[1] for patch in wind.visible.values()})
        for tile, (_, kind, *_) in wind.visible.items():
            self.assertEqual(mill.at(*tile), '"' if kind == "tall" else ".")
        for tick in range(48):
            wind.animate(tick / 10)
        self.assertTrue(all(frame.width() == 36 * wind.scale and frame.height() == 24 * wind.scale
                            for frame in wind.frames.values()))
