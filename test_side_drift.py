"""Larvel's side drift and its stairwell down."""
import unittest
from collections import deque

import Caldrona_Lite as game
import test_battle_ui
from side_drift import STAIRWELL_TILES, STAIRWELL, WARNINGS, DRIFT_ROOM
from lower_workings import DRIFT_RETURN
from save_game import capture, validate


class SideDriftTests(unittest.TestCase):
    def setUp(self):
        self.case = test_battle_ui.BattleIntegrationTests()
        self.case.setUp()
        self.addCleanup(self.case.tearDown)
        self.a = self.case.app

    def test_drift_is_reachable_from_the_shaft(self):
        floor = game.CavernInstance().public_floor
        start, goal = (52, 14), DRIFT_RETURN
        floor = {p for p in floor if p[0] >= 53 and self.a._can_walk_world((p[0]+.5)*16, (p[1]+.5)*16)}
        self.assertFalse(STAIRWELL_TILES & floor)
        distances = {start: 0}
        queue, seen = deque([start]), {start}
        while queue:
            x, y = queue.popleft()
            for step in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if step in floor and step not in seen and step not in STAIRWELL_TILES:
                    seen.add(step)
                    distances[step] = distances[x, y] + 1
                    queue.append(step)
        self.assertIn(goal, seen)
        self.assertGreaterEqual(distances[goal], 30)
        self.assertFalse(any(x >= 64 and y >= 9 for x,y in seen))
        for (x,y), _, _ in WARNINGS.values():
            self.assertNotIn((x,y), seen)
            self.assertTrue(any(abs(x-u)+abs(y-v)==1 for u,v in seen))

    def test_larvel_stops_every_lane_once_and_leaves_the_choice_to_the_player(self):
        a = self.a
        x = DRIFT_ROOM[0]
        for y in (3, 4, 5):
            a.lower_workings.state["stage"] = "unstarted"
            a.x, a.y = (x+.5)*16, (y+.5)*16
            a._reach_tile((x,y), 0)
            self.assertTrue(a.dialogue.active and a._must_finish_dialogue())
            self.assertFalse(a.dialogue.player_initiated)
            a._activate()
            drift = a.side_drift
            drift.animate(drift.signal_at + .23)
            self.assertEqual(a.canvas.itemcget(drift.rope, "image"), str(a.canvas._image(drift.line[3])))
            drift.animate(drift.signal_at + 2.2)
            words = " ".join(line.text for line in a.dialogue.lines)
            self.assertIn("Ember Wyvern", words)
            self.assertIn("level 20", words)
            while a.dialogue.active:
                a._activate()
            self.assertEqual(a._world_tile(), (x,y))
            self.assertFalse(a.lower_workings.here())
            self.assertFalse(a._must_finish_dialogue())
        a._load_journey(validate(capture(a)))
        self.assertEqual(a.lower_workings.stage, "started")
        a._reach_tile(a._world_tile(), 1)
        self.assertFalse(a.dialogue.active)

    def test_stairwell_blocks_and_can_be_inspected(self):
        a = self.a
        x, y = DRIFT_RETURN
        a.x, a.y = (x+.5)*16, (y+.5)*16
        a.direction = "up"
        self.assertFalse(a._can_walk_world(a.x, a.y-16))
        a._update_interaction_hint()
        self.assertTrue(a.canvas.itemcget(a.interaction_hint, "text").startswith("INSPECT"))
        self.assertTrue(a.side_drift.interact())
        self.assertTrue(a.dialogue.active)
        shown = " ".join(a.canvas.itemcget(item, "text") for item in a.canvas.find_withtag(a.dialogue.TAG)
                         if a.canvas.type(item) == "text")
        self.assertIn("lantern", shown)

    def test_stairwell_is_hidden_outdoors(self):
        a = self.a
        a._update_world(force=True)
        self.assertEqual(a.canvas.itemcget(a.side_drift.item, "state"), "normal")
        a.outdoors = True
        a.side_drift.render(a.world_camera)
        self.assertEqual(a.canvas.itemcget(a.side_drift.item, "state"), "hidden")
        self.assertFalse(a.side_drift.is_stairwell(STAIRWELL))


if __name__ == "__main__":
    unittest.main()
