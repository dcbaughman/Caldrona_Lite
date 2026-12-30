"""The Drover: his rope can be cut or guarded against, his birds can be turned back, and half way down Admiral leaves him to it."""
import random
import unittest

from battle import BattleModel, DROVER, DROVER_AFOOT, DROVERS_BEASTS, DREG_RUSTLERS, DroverBattle, ENEMY_ROSTER, drovers_encounter
from enemy_motion import MOTIONS as ENEMY_MOTIONS
from enemy_skill_fx import ENEMY_SKILL_CUES
from research import initialize_research
from stats import RETRI, SEREN, TEMUR, member


def crew():
    party = [member("Retri", RETRI), member("Temur", TEMUR), member("Seren", SEREN)]
    for person in party:
        initialize_research(person)
        person["hp"] = 900
    return party


class DroverBattleTests(unittest.TestCase):
    def setUp(self):
        party = crew()
        self.m = DroverBattle(hp=party[0]["hp"], level=18, party=party, rng=random.Random(4))
        self.m.ctb = None                                    # the skills by themselves, with nobody's turn to wait for

    def reply(self):
        self.m._reply()
        return self.m.enemy_skill

    def hit(self, damage, actor, physical=True):
        self.m.actor = actor
        self.m._hit_target(damage, physical)

    def rope(self):
        self.reply()                                         # the lash comes first
        self.assertIs(self.reply(), self.m.LASSO)
        return self.m.roped

    def test_a_rope_nobody_cuts_hauls_them_in(self):
        who = self.rope()
        self.assertIsNotNone(who)
        self.assertIn(self.m.party[who]["name"], self.m.tell())
        before = self.m.party[who]["hp"]
        self.assertIs(self.reply(), self.m.HAUL)
        self.assertLess(self.m.party[who]["hp"], before)
        self.assertIsNone(self.m.roped)

    def test_somebody_elses_blade_cuts_it(self):
        who = self.rope()
        self.hit(200, who)
        self.assertFalse(self.m.cut)                         # their own arms are inside it
        other = (who + 1) % 3
        self.hit(200, other, physical=False)
        self.assertFalse(self.m.cut)                         # and it doesn't burn
        self.hit(200, other)
        self.assertTrue(self.m.cut)
        before = [person["hp"] for person in self.m.party]
        self.assertIs(self.reply(), self.m.SLIPPED)
        self.assertEqual([person["hp"] for person in self.m.party], before)

    def test_the_last_one_standing_can_cut_their_own(self):
        for person in self.m.party[1:]:
            person["hp"] = 0
        self.rope()
        self.hit(200, 0)
        self.assertTrue(self.m.cut)

    def mass(self):
        self.reply(), self.reply()
        self.m.roped, self.m.answered = None, True
        self.reply()
        self.assertIs(self.reply(), self.m.ROUND_UP)
        self.assertTrue(self.m.massed)

    def test_the_birds_run_over_everybody_unless_he_is_hit_hard_enough(self):
        self.mass()
        self.assertIn("birds", self.m.tell())
        before = [person["hp"] for person in self.m.party]
        self.assertIs(self.reply(), self.m.STAMPEDE)
        self.assertTrue(all(person["hp"] < was for person, was in zip(self.m.party, before)))
        self.m.beat, self.m.roped = 3, None
        self.reply()
        self.m.health[0] -= self.m.BREAK_DAMAGE
        before = [person["hp"] for person in self.m.party]
        self.assertIs(self.reply(), self.m.SCATTERED)
        self.assertEqual([person["hp"] for person in self.m.party], before)
        self.assertFalse(self.m.massed)

    def test_admiral_is_never_beaten_he_leaves(self):
        self.m.actor = 0
        self.m.enemy_hp = -500
        self.assertEqual(self.m.health[0], 1)                # however hard they hit
        self.assertIsNone(self.m.outcome)
        self.m.health[0] = DROVER.hp // 2 + 1
        self.assertFalse(self.m.advance_phase())
        self.m.health[0] = DROVER.hp // 2
        self.assertTrue(self.m.advance_phase())
        self.assertIs(self.m.enemies[0], DROVER_AFOOT)
        self.assertFalse(self.m.advance_phase())             # only the once
        self.assertIs(self.reply(), self.m.WHISTLE)
        self.assertEqual([self.reply() for _ in range(2)], [self.m.LONG_LASH, self.m.LASSO])
        self.m.enemy_hp = -3
        self.assertLessEqual(self.m.health[0], 0)

    def test_the_wheel_is_seen_coming(self):
        self.m.health[0] = 100
        self.m.advance_phase()
        self.m.beat = 3
        self.assertIs(self.reply(), self.m.WRENCH)
        self.assertIn("Guard", self.m.tell())
        before = [person["hp"] for person in self.m.party]
        self.assertIs(self.reply(), self.m.CART_WHEEL)
        self.assertTrue(any(person["hp"] < was for person, was in zip(self.m.party, before)))

    def test_he_pays_out_half_in_advance_and_leaves_his_hat(self):
        self.assertEqual(self.m.gold_reward, DROVER.gold + self.m.HALF_IN_ADVANCE)
        self.assertIn("drovers_hat", str(DROVER.loot))

    def test_with_turns_he_never_springs_it_before_anybody_can_answer(self):
        """Run whole fights with a party that only guards: between a windup and what it was for, somebody has a turn."""
        for seed in range(12):
            party = crew()
            m = DroverBattle(hp=party[0]["hp"], level=18, party=party, rng=random.Random(seed))
            m.begin_ctb()
            wound = None
            for _ in range(90):
                if m.outcome:
                    break
                kind, who = m.ctb.current
                if kind == "party":
                    if who != wound:
                        wound = None
                    m.command("Guard")
                    m.finish_ctb_turn()
                else:
                    m.pending_reply = True
                    m.reply(who)
                    skill = m.enemy_skill
                    if skill in (m.HAUL, m.STAMPEDE, m.CART_WHEEL):
                        self.assertIsNone(wound, f"{skill.name} with no turn since, seed {seed}")
                    if skill in (m.LASSO, m.ROUND_UP, m.WRENCH):
                        wound = m.roped if skill is m.LASSO else -1
                    m.finish_ctb_turn()
                for person in party:
                    person["hp"] = max(person["hp"], 500)


class RoadCreatureTests(unittest.TestCase):
    def test_everything_up_there_is_in_the_book(self):
        for foe in (*DROVERS_BEASTS, *DREG_RUSTLERS, DROVER):
            self.assertIn(foe, ENEMY_ROSTER)
            self.assertIn(foe.sprite, ENEMY_MOTIONS)
            self.assertTrue(foe.loot, foe.name)

    def test_the_rustlers_stop_coming_once_the_birds_are_home(self):
        seen = {gang: {foe.name for seed in range(60) for foe in drovers_encounter(random.Random(seed), 3, gang)} for gang in (True, False)}
        self.assertIn("Dreg Rustler", seen[True])
        self.assertNotIn("Dreg Rustler", seen[False])
        self.assertEqual(seen[False], {foe.name for foe in DROVERS_BEASTS})

    def test_all_he_does_can_be_seen(self):
        for name in ("long_lash", "lasso", "haul", "loose_rope", "round_up", "stampede", "scattered", "whistle", "wrench_off", "cart_wheel", "trip_rope"):
            self.assertIn(name, ENEMY_SKILL_CUES)


if __name__ == "__main__":
    unittest.main()
