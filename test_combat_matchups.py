"""Matchups, free starting actions, and CTB previews."""
from dataclasses import replace
from random import Random
import unittest

from abilities import learned_abilities
from battle import (BattleModel, ShalehornBattle, SHALEHORN, ENEMIES, ENEMY_ROSTER, EMBERWRAITH,
                    GRASSLAND_ENEMIES, DREG_LOOKOUT, DRAIN_TOAD)
from research import FAST_ACTIONS, KITS, initialize_research, kit_for, lessons_for
from stats import RETRI, member
import test_battle_ui


def hero(**updates):
    actor = member("Retri", RETRI)
    actor.update(updates)
    initialize_research(actor)
    return actor


class MatchupTests(unittest.TestCase):
    def test_starting_moves_and_legacy_research(self):
        a = hero(researched=["unbound_ember_arc"], rp=0)
        initialize_research(a)
        self.assertEqual([move.name for move in learned_abilities(a)], ["Quick Cut", "Flint Burst", "Ember Arc"])
        self.assertEqual(a["rp"], 0)
        self.assertEqual(len(a["researched"]), 3)
        self.assertEqual(len([x for x in lessons_for(hero()) if not x.source]), 7)
        for job in KITS:
            opener = kit_for(job)[0]
            a = hero(job=job, level=opener.level - 1, rp=0)
            self.assertEqual(learned_abilities(a), ())
            a["level"] += 1
            initialize_research(a)
            self.assertEqual(learned_abilities(a), (opener,))
            self.assertEqual(a["rp"], 0)

    def test_opening_tip_requires_a_usable_move(self):
        m = BattleModel(ENEMIES, party=[hero()])
        m.begin_ctb()
        self.assertIn("Magic > Flint Burst", m.message)
        m.statuses.apply(("party", 0), "silence")
        self.assertNotIn("Flint Burst", m.turn_prompt())
        m.target = 1
        self.assertIn("Quick Cut", m.turn_prompt())
        m.party[0]["mp"] = 0
        self.assertNotIn("Quick Cut", m.turn_prompt())

    def test_cave_specialists_and_no_side_effects_from_target_preview(self):
        for index, name, percent, hp in ((0, "Flint Burst", 150, 0), (1, "Quick Cut", 200, 0),
                                          (2, "Flint Burst", 150, 2)):
            for seed in range(32):
                a = hero()
                m = BattleModel(ENEMIES, party=[a], rng=Random(seed), crit_rng=Random(seed))
                m.begin_ctb()
                m.target = index
                move = next(x for x in learned_abilities(a) if x.name == name)
                before = m.rng.getstate(), m.crit_rng.getstate(), dict(m.ctb.ready)
                self.assertIn(f"{percent}%", m.target_preview(move))
                self.assertEqual(before, (m.rng.getstate(), m.crit_rng.getstate(), m.ctb.ready))
                self.assertTrue(m.command("Ability", ability_id=move.id))
                self.assertEqual(m.enemy_hp, hp)
                self.assertEqual(a["mp"], 8 - move.mp)
                self.assertEqual(m.action_rank, move.action_rank)

    def test_weapons_traits_elements_and_resistance_do_not_multiply(self):
        a = hero(equipment={"weapon": "bronze_mace"})
        m = BattleModel(GRASSLAND_ENEMIES, party=[a])
        m.target = 2
        self.assertEqual(m.hit_percent(True, None, None), 150)
        m.target = 0
        self.assertEqual(m.hit_percent(True, "sollers_knife_flick", "water"), 200)
        m.target = 1
        self.assertEqual(m.hit_percent(True, "sollers_knife_flick", None), 150)
        m = BattleModel(EMBERWRAITH, party=[a])
        self.assertEqual(m.hit_percent(False, None, "water"), 150)
        self.assertEqual(m.hit_percent(False, None, "fire"), 50)
        self.assertIn("5% damage", m.target_preview(None))
        m = BattleModel(replace(ENEMIES[2], hp=200), party=[a])
        m._hit_target(40, include_mark=False)
        self.assertEqual(m.damage, 40)

    def test_fast_moves_have_one_rank_for_preview_and_execution(self):
        seen = set()
        for job in [None, *KITS]:
            for lesson in lessons_for({"job": job}):
                if lesson.id not in FAST_ACTIONS:
                    continue
                a = hero(job=job, agility=50, researched=[lesson.id])
                m = BattleModel(ENEMIES[0], party=[a])
                m.begin_ctb()
                predicted = m.ctb.preview(3, lesson.action_rank)
                self.assertTrue(m.command("Ability", ability_id=lesson.id, target=0))
                self.assertEqual(m.action_rank, FAST_ACTIONS[lesson.id])
                m.finish_ctb_turn()
                self.assertEqual(m.ctb.current, predicted[1])
                seen.add(lesson.id)
        self.assertIn("unbound_quick_cut", seen)
        self.assertIn("sollers_knife_flick", seen)

    def test_next_party_turn_inspects_a_living_enemy(self):
        m = BattleModel(ENEMIES[:2], party=[hero(agility=80)])
        m.begin_ctb()
        self.assertTrue(m.command("Ability", ability_id="unbound_flint_burst"))
        self.assertEqual(m.enemy_hp, 0)
        while m.ctb.current[0] != "party" or m.ctb.completed == 0:
            m.finish_ctb_turn()
            if m.ctb.current[0] == "enemy":
                m.reply(m.ctb.current[1])
        self.assertEqual(m.target, 1)

    def test_low_sweep_delays_regular_foes_only(self):
        for foe, delayed in ((DRAIN_TOAD, True), (DREG_LOOKOUT, False), (SHALEHORN, False)):
            a = hero(agility=50, researched=["unbound_low_sweep"])
            m = BattleModel(foe, party=[a])
            m.begin_ctb()
            wait = m.ctb.ready["enemy", 0]
            self.assertTrue(m.command("Ability", ability_id="unbound_low_sweep"))
            self.assertEqual(m.ctb.ready["enemy", 0] > wait, delayed)

    def test_shalehorn_guard_opens_a_real_counter_window(self):
        m = ShalehornBattle(SHALEHORN, party=[hero()], rng=Random(1))
        m.begin_ctb()
        self.assertEqual(m.ctb.current, ("party", 0))
        self.assertTrue(m.command("Guard"))
        self.assertEqual(m.finish_ctb_turn(), ("enemy", 0))
        m.reply(0)
        self.assertTrue(m.exposed)
        self.assertEqual(m.party[0]["hp"], 60)
        self.assertEqual(m.finish_ctb_turn(), ("party", 0))
        self.assertIn("300%", m.target_preview(None))
        self.assertTrue(m.command("Ability", ability_id="unbound_quick_cut"))
        self.assertGreaterEqual(m.damage, 27)
        self.assertIn("Fractured armor", m.message)


class CombatMenuTests(unittest.TestCase):
    def test_level_cost_target_and_cancel(self):
        case = test_battle_ui.BattleIntegrationTests()
        case.setUp()
        self.addCleanup(case.tearDown)
        s = case.app.battle
        m = BattleModel(ENEMIES, party=case.app.party)
        s.start(m, 0)
        def label(tag):
            return s.canvas.itemcget(s.canvas.find_withtag(tag)[0], "text")
        self.assertEqual(label("battle_level"), "LV 1")
        s.selection = s.COMMANDS.index("Abilities")
        s.confirm(0)
        self.assertEqual(label("battle_cost"), "1 MP")
        self.assertIn("Fast", label("battle_message"))
        self.assertEqual(s._preview_rank(), 2)
        s.confirm(1)
        s.navigate("right", 2)
        self.assertIn("200%", label("battle_message"))
        s.navigate("right", 3)
        self.assertEqual(label("battle_level"), "LV 2")
        s.back()
        s.back()
        m.party[0]["mp"] = 0
        s.selection = s.COMMANDS.index("Magic")
        s.confirm(4)
        s.confirm(5)
        self.assertIn("Not enough MP", label("battle_message"))
        self.assertEqual(m.ctb.completed, 0)
        for foe in ENEMY_ROSTER:
            m.enemies[0] = foe
            m.target = 0
            s.draw_status()
            self.assertEqual(label("battle_level"), f"LV {foe.level}")


if __name__ == "__main__":
    unittest.main()
