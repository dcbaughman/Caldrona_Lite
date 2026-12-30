"""Field cast, mill staging and persistence through the real town controller."""
import unittest

import test_windehus_town
from grassland import FROM_TOWN
from save_game import capture, validate, SaveError
from windehus_town import FATHER, MILLER


class MillTests(unittest.TestCase):
    def setUp(self):
        self.town = test_windehus_town.WindehusTownTests()
        self.town.setUp()
        self.addCleanup(self.town.doCleanups)
        self.a = self.town.a
        # The town fixture adds a bare member. Recruit through the game to fill save fields.
        self.a._recruit(self.a.party.pop())
        self.a.temur_story = "joined"
        self.town.walk_in()

    def finish(self):
        for _ in range(60):
            if not self.a.dialogue.active and not self.town.case.staged():
                return
            self.a._activate()
        self.fail("Dialogue did not finish")

    def approach(self):
        self.town.walk_in_at("mill")
        self.assertFalse(self.a.dialogue.active)
        for _ in range(3):
            self.town.step("up")

    def test_reunion_and_return(self):
        a = self.a
        self.assertIn("windmill", a.windehus.objective())
        self.approach()
        self.assertEqual(a.screen, "level_scene")                       # they go up to him first
        self.town.case.staged()
        self.assertTrue(a.dialogue.active)
        self.assertEqual({name: a.stage._tile(x, y) for name, x, y, _ in a.stage._line()},
                         {"Retri": (MILLER[0] - 2, MILLER[1]), "Temur": (MILLER[0] - 1, MILLER[1])})
        self.assertFalse(a.cave_story.get("mill_reunion"))
        self.assertTrue(any("rubbing" in line.text for line in a.dialogue.lines))
        self.assertTrue(all(line.portrait for line in a.dialogue.lines if line.speaker))
        self.finish()
        self.assertTrue(a.cave_story["mill_reunion"])
        self.assertIsNone(a.stage.camera)
        self.assertNotEqual(a.canvas.itemcget(a.player_item, "state"), "hidden")
        a.windehus.exit_room()
        self.town.case.tick()
        self.assertNotIn(FATHER.casefold(), a.dialogue_actors)
        a.windehus.leave(FROM_TOWN)
        state = capture(a)
        a._load_journey(state)
        self.town.walk_in()
        self.assertEqual(a.windehus.objective(), "Unlock the drain arch, below the well")
        self.approach()
        self.assertFalse(a.dialogue.active)
        self.town.place(8, 9, "right")
        a._activate()
        self.assertTrue(a.dialogue.active)
        self.assertEqual(len(a.dialogue.lines), 1)
        self.finish()
        state["cave_story"]["mill_reunion"] = "yes"
        with self.assertRaises(SaveError):
            validate(state)
        del state["cave_story"]["mill_reunion"]
        validate(state)

    def test_solo_visit_does_not_consume_scene(self):
        a = self.a
        temur = a.party.pop()
        a.temur_story = "waiting"
        self.approach()
        self.assertFalse(a.dialogue.active)
        self.town.place(8, 9, "right")
        self.town.step("right")
        self.assertNotEqual(a._world_tile(), MILLER)
        a._activate()
        self.assertTrue(a.dialogue.active)
        self.finish()
        self.assertFalse(a.cave_story.get("mill_reunion"))
        a.windehus.exit_room()
        self.town.case.tick()
        a.party.append(temur)
        a.temur_story = "joined"
        self.approach()
        self.town.case.staged()
        self.assertTrue(a.dialogue.active)
        self.finish()
        self.assertTrue(a.cave_story["mill_reunion"])


