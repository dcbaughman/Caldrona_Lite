"""Scenes walk: nobody jumps, whichever way the player came in, and everybody ends up in line."""
import time
import unittest
from unittest.mock import patch

import hushwood as H
import sentry
import stage
import windehus_town as W
from party_walk import DIRECTIONS
from test_story_scenes import StoryCase

FRAME = 1 / 60
A_STEP = 4.3                                                 # map px: the fastest anybody goes in one frame


class RouteTests(unittest.TestCase):
    def test_the_way_goes_round_what_is_in_it(self):
        floor = {(x, y) for x in range(5) for y in range(3)}
        self.assertEqual(stage.route((0, 1), (4, 1), floor.__contains__), [(x, 1) for x in range(5)])
        path = stage.route((0, 1), (4, 1), floor.__contains__, {(2, 1)})
        self.assertNotIn((2, 1), path)
        self.assertEqual(len(path), 7)
        self.assertEqual(stage.route((1, 1), (1, 1), floor.__contains__), [(1, 1)])
        self.assertIsNone(stage.route((0, 1), (9, 9), floor.__contains__))

    def test_a_walk_is_even_and_ends_facing_the_right_way(self):
        walker = stage.Walker([(0, 0), (1, 0), (1, 1)], "left", .5)
        self.assertEqual(walker.at(0), (8, 8, "right", 0))
        self.assertEqual(walker.at(1.0)[:3], (16, 8, "right"))
        self.assertEqual(walker.at(2.0)[:3], (24, 16, "down"))
        self.assertEqual(walker.at(99), (24, 24, "left", 0))


class FollowingTests(unittest.TestCase):
    """The party going along behind somebody who leads."""
    WAY = [(9, 0), (9, 1), (9, 2), (9, 3), (8, 3), (7, 3), (6, 3), (5, 3), (4, 3), (4, 2)]

    def setUp(self):
        self.stage = stage.Stage.__new__(stage.Stage)
        self.stage._walkable = lambda tile: 0 <= tile[0] < 16 and 0 <= tile[1] < 6

    def test_they_go_in_her_steps_and_nobody_treads_on_anybody(self):
        way = stage.Walker(self.WAY, "down", 0)
        for marks in ((None,) * 4, (((3, 4), "up"), ((4, 4), "up"), ((5, 4), "up"), ((6, 4), "up"))):
            starts = (10, 0), (11, 0), (12, 0), (13, 0)             # in line, as they are when she sets off
            walks = [self.stage._in_the_steps_of(self.WAY, start, n, mark) for n, (start, mark) in enumerate(zip(starts, marks), 1)]
            for walk in walks:
                for here, there in zip(walk.path, walk.path[1:]):
                    self.assertEqual(abs(here[0] - there[0]) + abs(here[1] - there[1]), 1, walk.path)
                self.assertTrue(set(walk.path) & set(self.WAY))
            self.assertGreaterEqual(len(set(walks[0].path) & set(self.WAY)), 5)
            for quarter in range(80):
                spots = [walk.at(quarter / 4)[:2] for walk in (way, *walks)]
                for one, (x, y) in enumerate(spots):
                    for u, v in spots[one + 1:]:
                        self.assertGreaterEqual(abs(x - u) + abs(y - v), 12, (quarter, spots))
            if marks[0]:
                self.assertEqual([(walk.path[-1], walk.facing) for walk in walks], list(marks))
            else:
                self.assertEqual([walk.path[-1] for walk in walks], [(4, 3), (5, 3), (6, 3), (7, 3)])

    def test_with_nowhere_to_go_they_stand_still(self):
        self.assertEqual(self.stage._in_the_steps_of([(9, 0), (9, 1)], (8, 0), 1).path, [(8, 0)])


class StageTests(StoryCase):
    def watch(self, go, stepped=False, pick=0):
        """Play a scene at sixty frames a second, pressing on through the words. {who: the furthest they went
        in a frame}, and everywhere each of them was."""
        a, clock = self.a, [time.monotonic()]
        most, been, pressed = {}, {}, 0
        with patch("time.monotonic", lambda: clock[0]):
            before = {name: (x, y) for name, x, y, _ in a.stage._line()}
            view = a.world_camera
            go()
            if stepped:                                      # the player's own step in, a tile at a time
                before, view = {name: (x, y) for name, x, y, _ in a.stage._line()}, a.world_camera
            for n in range(4000):
                clock[0] += FRAME
                self.case.tick()
                now = {name: (x, y) for name, x, y, _ in a.stage._line()}
                now.update((name, (extra.x, extra.y)) for name, extra in a.stage.extras.items())
                for name in now.keys() & before.keys():
                    far = max(abs(p - q) for p, q in zip(now[name], before[name]))
                    most[name] = max(most.get(name, 0), far)
                    been.setdefault(name, []).append(now[name])
                most["the view"] = max(most.get("the view", 0), *(abs(p - q) for p, q in zip(a.world_camera, view)))
                before, view = now, a.world_camera
                if n - pressed <= 6:
                    continue
                if a.dialogue.active:
                    a._activate()
                    pressed = n
                elif a.screen == "level_choice":
                    a._scene_host().select(pick)
                    a._scene_host().choose()
                    pressed = n
                elif a.screen == "game":
                    break
            else:
                self.fail("the scene never finished")
        return most, been

    def smooth(self, most, moved=True):
        for name, far in most.items():
            self.assertLessEqual(far, A_STEP, name)
        self.assertEqual(max(most.values()) > 0, moved)
        a = self.a
        self.assertIsNone(a.stage.camera)
        self.assertIsNone(a.stage.play)
        self.assertFalse(a.stage.extras)
        tiles = [a.stage._tile(x, y) for _, x, y, _ in a.stage._line()]
        for one, other in zip(tiles, tiles[1:]):
            self.assertEqual(abs(one[0] - other[0]) + abs(one[1] - other[1]), 1, tiles)

    def step_in(self, direction):
        def go():
            self.a.keys, self.a.next_step_at = {direction}, 0
            self.case.tick()
            self.a._finish_field_step()
            self.a.keys = set()
        return go

    def test_the_reunion_from_every_side_of_him(self):
        for facing, (dx, dy) in DIRECTIONS.items():
            with self.subTest(facing):
                self.story.pop("mill_reunion", None)
                self.room("mill", (W.MILLER[0] - dx, W.MILLER[1] - dy), facing)
                most, _ = self.watch(self.a._activate)
                self.smooth(most)
                self.assertTrue(self.story["mill_reunion"])

    def test_the_letter_is_walked_up_to_from_either_side_of_the_road(self):
        for tile, way in (((30, 18), "right"), ((30, 25), "right"), ((34, 25), "left")):
            with self.subTest(tile):
                self.upriver()
                for flag in ("ridge_letter", "ridge_oil_sent"):
                    self.story.pop(flag, None)
                self.a._change_area(True)
                self.place(tile, way)
                most, _ = self.watch(self.step_in(way), stepped=True, pick=1)
                self.smooth(most)
                self.assertTrue(self.story["ridge_letter"])

    def test_the_watchman_drags_the_fence_clear_himself(self):
        a, guard = self.a, self.a.sentry
        for at, tile, way in (((53, 15), (52, 15), "right"), ((53, 22), (53, 23), "up"), ((52, 18), (51, 18), "right")):
            with self.subTest(at):
                self.upriver()
                self.story["east_trail_open"] = False
                guard.tile, guard.next, guard.goal, guard.rest_until = at, None, at, 1e12
                guard._register()
                self.place(tile, way)
                fence, seen = [], a._update_world
                def note(*args, **kw):
                    seen(*args, **kw)
                    fence.append(tuple(p / 3 + c for p, c in zip(a.canvas.coords(guard.fence), a.world_camera)))
                with patch.object(a, "_update_world", note):
                    most, been = self.watch(a._activate)
                self.smooth(most)
                self.assertTrue(guard.open)
                self.assertIn(guard.tile, [post for post, _ in sentry.POSTS])
                x, y = been[sentry.NAME][0]                                  # he sets off from where he stood
                self.assertLess(abs(x - (at[0] + .5) * 16) + abs(y - (at[1] + .5) * 16), A_STEP)
                self.assertLess(max(abs(p - q) for one, two in zip(fence, fence[1:]) for p, q in zip(one, two)), A_STEP)
                self.assertGreater(len(set(fence)), 10)

    def wood(self, seren, tile, **story):
        self.upriver(seren or None)
        self.story["hushwood"] = {"entered": True, "rested": True, "met": bool(seren), "seren": seren}
        self.story.update(story)
        self.a.windehus._go_under(self.a.windehus.hushwood.enter, town=False)
        self.place(tile, "right")

    def test_seren_walks_into_line_from_the_post_and_through_nobody(self):
        self.wood("", (H.MEET_AT - 1, 8))
        most, been = self.watch(self.step_in("right"), stepped=True)
        most.pop("Seren")                                    # she is drawn by the wood until she joins
        self.smooth(most)
        way = been["Seren"]
        self.assertEqual(way[0], ((H.SEREN_AT[0] + .5) * 16, (H.SEREN_AT[1] + .5) * 16))
        self.assertLessEqual(max(max(abs(p - q) for p, q in zip(a, b)) for a, b in zip(way, way[1:])), A_STEP)
        for other in ("Retri", "Temur"):
            stood = been[other][-1]
            self.assertGreater(min(abs(x - stood[0]) + abs(y - stood[1]) for x, y in way), 8, other)

    def test_they_sit_along_the_log_and_temur_goes_to_the_thorn(self):
        self.wood("", (H.REST_AT - 1, 10))
        self.story["hushwood"]["rested"] = False
        most, _ = self.watch(self.step_in("right"), stepped=True)
        self.smooth(most)
        self.wood("joined", (H.HEARD_FROM - 1, 8))
        most, been = self.watch(self.step_in("right"), stepped=True)
        self.smooth(most)
        self.assertEqual(max(x for x, _ in been["Temur"]), (min(x for x, y in H.THORNS if y == 8) - .5) * 16)
        self.place((H.BY_THE_LOG + 1, 10), "left")
        most, _ = self.watch(self.step_in("left"), stepped=True)
        self.smooth(most)
        self.assertTrue(self.story["glade_truth"])

    def test_pressing_on_hurries_a_walk_and_nothing_can_be_saved_in_one(self):
        self.room("mill", (W.MILLER[0], W.MILLER[1] + 1), "up")
        self.a._activate()
        self.assertEqual(self.a.screen, "level_scene")
        self.a._activate()
        self.case.tick()
        self.assertTrue(self.a.dialogue.active)

    def test_a_loaded_journey_forgets_the_stage(self):
        a = self.a
        a._change_area(True)
        state = __import__("save_game").capture(a)
        a.stage.camera = (0, 0)
        a.stage.bring("Larvel", "Larvel", (30, 20), "down")
        a._load_journey(state)
        self.assertIsNone(a.stage.camera)
        self.assertFalse(a.stage.extras)


if __name__ == "__main__":
    unittest.main()
