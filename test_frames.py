"""A frame that goes wrong must not stop the game: it says so, once, and the next frame still comes."""
import io
import unittest
from contextlib import redirect_stderr
from unittest.mock import patch

import test_battle_ui


class FrameTests(unittest.TestCase):
    def setUp(self):
        self.case = test_battle_ui.BattleIntegrationTests()
        self.case.setUp()
        self.addCleanup(self.case.tearDown)
        self.a = self.case.app

    def test_the_next_frame_still_comes(self):
        a = self.a
        with patch.object(a, "_frame", side_effect=RuntimeError("a missing picture")):
            a.tick_after = None
            with self.assertRaises(RuntimeError):
                a._tick()
            self.assertIsNotNone(a.tick_after)
        a.root.after_cancel(a.tick_after)
        self.case.tick()

    def test_what_went_wrong_is_said_once(self):
        a, said = self.a, io.StringIO()
        self.assertEqual(a.root.report_callback_exception, a._report)
        with redirect_stderr(said):
            for words in ("one", "one", "two"):
                try:
                    raise RuntimeError(words)
                except RuntimeError as error:
                    a._report(type(error), error, error.__traceback__)
        self.assertEqual(said.getvalue().count("RuntimeError: one"), 1)
        self.assertEqual(said.getvalue().count("RuntimeError: two"), 1)


if __name__ == "__main__":
    unittest.main()
