"""The Cooperage uses the same Dreg formation in the story and the practice launcher."""
from pathlib import Path
from random import Random
import tkinter as tk
import unittest

from battle import (BattleScene, DRAIN_TOAD, DREG_GANG, DREG_LOOKOUT, MURKLING,
                    SumpmawBattle, VetchBattle, WATERWAY_BEASTS, VETCH)
from combat_trial import practice_battle
from display_settings import ScaledCanvas
from stats import member, RETRI, TEMUR
import vetch_fx


def gang():
    return VetchBattle(party=[member("Retri", RETRI), member("Temur", TEMUR)],
                       rng=Random(13), status_rng=Random(3), crit_rng=Random(7))


def act(model, index):
    model.pending_reply = True
    model.reply(index)


class VetchRulesTests(unittest.TestCase):
    def test_order_costs_a_turn_and_target_always_gets_to_act_first(self):
        m = gang()
        for p in m.party:
            p.update(agility=1, hp=200, max_hp=200)
        m.begin_ctb()
        self.assertEqual(m.ctb.current, ("enemy", 2))
        act(m, 2)
        self.assertEqual(m.finish_ctb_turn(), ("enemy", 0))
        before = [p["hp"] for p in m.party]
        act(m, 0)
        self.assertEqual(m.order, (1, 0))
        self.assertEqual((m.hits, m.damage, m.enemy_turns), ({}, 0, [1, 0, 1]))
        self.assertEqual(before, [p["hp"] for p in m.party])
        self.assertLessEqual(m.ctb.ready["party", 0], m.ctb.ready["enemy", 1])
        # The faster Lookout still acts. Only the ordered Bruiser must wait.
        self.assertEqual(m.finish_ctb_turn(), ("enemy", 2))
        act(m, 2)
        self.assertEqual(m.finish_ctb_turn(), ("party", 0))
        self.assertIn("Crush targets Retri", m.message)

    def test_guard_strips_the_crush_bonus_and_stops_blindside(self):
        damage = []
        for guard in (False, True):
            m = gang()
            act(m, 0)
            if guard:
                m.guarded.add(0)
            act(m, 1)
            damage.append(m.damage)
            self.assertEqual(m.defender, 0)
            self.assertIsNone(m.order)
            self.assertIn("Crush", m.message)
            # Second captain turn is his own spell, then he calls on the Lookout.
            m.party[0]["hp"] = 200
            act(m, 0)
            self.assertEqual(m.enemy_skill.name, "Four-Gold Water")
            act(m, 0)
            self.assertEqual(m.order, (2, 0))
            if guard:
                m.guarded.add(0)
            act(m, 2)
            self.assertEqual(m.statuses.has(("party", 0), "darkness"), not guard)
            self.assertIsNone(m.order)
        self.assertGreater(damage[0], 2*damage[1])

    def test_silence_or_a_knockout_breaks_the_order(self):
        for cause in ("silence", "captain", "hand", "target"):
            with self.subTest(cause=cause):
                m = gang()
                act(m, 0)
                if cause == "silence":
                    m.apply_status(("enemy", 0), "silence")
                elif cause == "target":
                    m.party[0]["hp"] = 0
                else:
                    m.health[0 if cause == "captain" else 1] = 0
                self.assertIsNone(m.order)
                self.assertNotEqual(m.enemy_intent(1), "Crush")
        m = gang()
        m.statuses.apply(("enemy", 0), "silence")
        act(m, 0)
        self.assertIsNone(m.order)
        self.assertTrue(m.damage)

    def test_cancelled_and_frozen_crew_turns_spend_the_order(self):
        for cancel in ("prophecy", "frozen"):
            m = gang()
            m.begin_ctb()
            m.ctb.current = ("enemy", 0)
            act(m, 0)
            m.finish_ctb_turn()
            m.ctb.current = ("enemy", 1)
            if cancel == "prophecy":
                m._buff(m.ctb.current, "prophecy")
                act(m, 1)
            else:
                m.statuses.apply(m.ctb.current, "frozen")
                m.skip_frozen_turn()
            m.finish_ctb_turn()
            self.assertIsNone(m.order)
            self.assertEqual(m.party[0]["hp"], 60)

    def test_red_stone_boosts_both_sides_and_guard_delays_hook(self):
        for losses in range(3):
            m = gang()
            for index in range(losses):
                m.health[1+index] = 0
            m._hit_target(40, physical=True)
            self.assertEqual(m.damage, 40 + losses*10)
            self.assertEqual(m.enemy_hp, VETCH.hp - m.damage)
            if losses == 1:
                self.assertNotEqual(m.enemy_intent(0), "Give orders")
                act(m, 0)
                self.assertGreater(m.damage, 40 - 2)
        for guard in (False, True):
            m = gang()
            m.health[1:] = [0, 0]
            m.party[1]["hp"] = 59
            if guard:
                m.guarded.add(1)
            self.assertIn("Temur", m.turn_prompt())
            act(m, 0)
            self.assertEqual(m.defender, 1)
            self.assertIn("Garnet Hook", m.message)
            self.assertEqual(m.action_rank, 5 if guard else 2)
            self.assertEqual(m.damage < 30, guard)

    def test_trials_use_fresh_parties_and_story_formations(self):
        self.assertEqual(practice_battle(4).enemies, [WATERWAY_BEASTS[1], MURKLING])
        patrol = practice_battle(5)
        self.assertEqual(patrol.enemies, [DRAIN_TOAD, DREG_LOOKOUT])
        self.assertEqual(patrol.lash_target(1), 0)
        crew = practice_battle(6)
        self.assertIsInstance(crew, VetchBattle)
        self.assertTrue(crew.gang)
        self.assertEqual(tuple(crew.enemies), DREG_GANG)
        crew.party[0]["hp"] = 0
        crew.health[2] = 0
        retry = practice_battle(6)
        self.assertGreater(retry.party[0]["hp"], 0)
        self.assertEqual(retry.losses, 0)
        self.assertIsInstance(practice_battle(7), SumpmawBattle)


class VetchSceneTests(unittest.TestCase):
    def test_orders_and_red_stone_do_not_spend_extra_turns_or_leak_on_retry(self):
        root = tk.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        canvas = ScaledCanvas(root, 12)
        scene = BattleScene(canvas, lambda n, bold=False: ("Consolas", n), Path(__file__).parent / "assets")
        m = practice_battle(6)
        scene.start(m, 0, backdrop="waterway")
        scene.update(1)
        scene.selection = 1
        scene.confirm(1)
        scene.update(1.8)
        scene.update(2.3)
        self.assertEqual(m.effect, "order")
        self.assertTrue(canvas.find_withtag(vetch_fx.TAG))
        self.assertFalse(canvas.find_withtag("damage_number"))
        scene.update(3.1)
        self.assertEqual(m.ctb.current, ("party", 1))
        self.assertIn("Crush targets Temur", m.message)
        for stage, now in ((1, 4), (2, 8)):
            m.health[3-stage] = 0
            old = m.ctb.completed
            scene._finish_action(now)
            scene.update(now+.5)
            self.assertEqual(scene.phase, "stone_surge")
            self.assertEqual(scene.vetch_stage, stage)
            self.assertIn(scene.enemy_image(0), scene.vetch_frames[stage])
            self.assertEqual(m.ctb.completed, old)
            scene.update(now + vetch_fx.SURGE_SECONDS + .1)
            self.assertEqual(m.ctb.completed, old+1)
        scene.close()
        scene.start(practice_battle(6), 10, backdrop="waterway")
        self.assertFalse(canvas.find_withtag(vetch_fx.TAG))
        self.assertEqual(scene.vetch_stage, 0)
        self.assertIs(scene.enemy_image(0), scene.enemy_frames[DREG_GANG[0].sprite][0])


if __name__ == "__main__":
    unittest.main()
