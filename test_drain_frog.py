"""Drain Toad art, throw timing and the Lookout's command."""
import random
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import dreg_lash
import frog_motion as frog
import prepare_drain_frog as art
import test_battle_ui
from battle import BattleModel, DRAIN_TOAD, DREG_LOOKOUT, SUMPLING
from enemy_motion import idle_duration


class FrogArtTests(unittest.TestCase):
    def test_rebuild_and_budget(self):
        with TemporaryDirectory() as tmp:
            art.build(Path(tmp))
            for path in Path(tmp).glob("*.png"):
                self.assertEqual(path.read_bytes(), (Path(__file__).parent/"assets/battle"/path.name).read_bytes())
        frames = art.frames()
        self.assertEqual(len(frames), len({str(f) for f in frames}))
        self.assertEqual(len(frames), max(frog.VENOM.values())+1)
        self.assertNotEqual(SUMPLING.sprite, DRAIN_TOAD.sprite)
        self.assertEqual(SUMPLING.sprite, "drain-toad.png")
        areas = []
        for f in frames:
            filled = [(x,y) for y,row in enumerate(f) for x,c in enumerate(row) if c != "."]
            self.assertEqual(max(y for x,y in filled), 33)
            areas.append(sum(f[y][x] in "bsai" for x,y in filled))
        self.assertGreater(areas[3], areas[0])
        self.assertGreater(areas[7], 2*areas[3])


class FrogSceneTests(unittest.TestCase):
    def setUp(self):
        case = test_battle_ui.BattleIntegrationTests()
        case.setUp()
        self.addCleanup(case.tearDown)
        self.app = case.app
        self.c, self.s = self.app.canvas, self.app.battle

    def begin(self, foes, index, turn=0):
        m = BattleModel(foes, hp=300, rng=random.Random(4), status_rng=random.Random(1))
        m.party[0]["agility"] = 99
        self.s.start(m, 0, backdrop="waterway")
        m.enemy_turns[index] = turn
        m.ctb.current = ("enemy", index)
        self.s._begin_ctb_actor(1)
        return m

    def test_tongue_and_spit_hit_once_after_inflation(self):
        for turn in (0, 1):
            with self.subTest(turn=turn):
                m = self.begin(DRAIN_TOAD, 0, turn)
                hp = m.party[0]["hp"]
                self.s.draw_status()
                def labels():
                    return [self.c.itemcget(i,"text") for i in self.c.find_withtag("battle_ui")
                            if self.c.type(i) == "text"]
                def poison_visible():
                    return any(self.c.itemcget(i, "state") != "hidden"
                               for i in self.c.find_withtag("poison_aura"))
                self.s.update(1.4)
                peak = frog.VENOM[7] if turn else 7
                self.assertIs(self.s.enemy_image(0), self.s.enemy_frames[frog.SPRITE][peak])
                self.s.update(1+frog.HIT-.03)
                self.assertTrue(self.c.find_withtag(frog.TAG))
                self.assertFalse(self.c.find_withtag("damage_number"))
                self.assertFalse(self.c.find_withtag("battle_fx"))
                self.assertTrue(any(label.startswith("HP 300 /") for label in labels()))
                self.assertFalse(poison_visible())
                self.s.update(1+frog.HIT+.01)
                self.assertTrue(any(label.startswith(f"HP {hp} /") for label in labels()))
                self.assertEqual(poison_visible(), bool(turn))
                self.assertTrue(self.c.find_withtag("damage_number"))
                self.assertEqual(bool(self.c.find_withtag("battle_fx")), bool(turn))
                self.s.update(1+frog.DURATION-.01)
                self.assertEqual(self.s.enemy_positions[0], self.s.enemy_stances[0])
                self.assertFalse(self.c.find_withtag(frog.TAG))
                self.assertEqual(m.party[0]["hp"], hp)
                self.assertEqual(m.enemy_turns[0], turn+1)
                self.s.close()

    def test_lookout_forces_the_red_eye_and_cleans_up(self):
        self.begin([DREG_LOOKOUT, DRAIN_TOAD], 0)
        self.s.update(1+dreg_lash.HIT+.01)
        self.assertIs(self.s.enemy_image(1), self.s.garnet_frames[frog.DRIVEN])
        self.assertTrue(self.c.find_withtag(frog.TAG))
        self.s.close()
        self.assertFalse(self.c.find_withtag(frog.TAG))

    def test_lab_plays_both_attacks_and_scrubs(self):
        self.app._open_sprite_lab()
        self.app._change_lab_tab(-1)
        lab = self.app.enemy_move_lab
        lab.index = lab.MOVES.index(DRAIN_TOAD)
        self.app._draw_enemy_move_lab()
        for move in range(2):
            t = idle_duration(DRAIN_TOAD) + move*(frog.DURATION+.4) + frog.HIT-.04
            lab.step(round(t*lab.FPS)-lab.rendered)
            self.assertTrue(self.c.find_withtag(frog.TAG))
            self.assertIn(("Tongue Lash", "Foul Spit")[move], self.c.itemcget(lab.move_label,"text"))
            lab.replay(0)
            self.assertFalse(self.c.find_withtag(frog.TAG))

