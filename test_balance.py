"""The price of every move, held from level 5 to 25: nothing fades into a waste of a turn, nobody runs away."""
from dataclasses import replace
import random
import unittest

from battle import BattleModel, ENEMIES
from classes import STONE_PATHS, bind_job
from combat_math import magic_damage
from consumables import apply_supply
from crescendo import LOADOUTS, MAX_CHARGE
from equipment import stat_value
from research import EITHER_ARM, ELEMENTAL, KITS, SPELL_MULTIPLIERS, initialize_research, kit_for, moves_for
from stats import RETRI, grow, member, restore_party

LEVELS = (5, 8, 12, 15, 20, 25)
# Nothing to be weak to, and never a lucky crit.
FOE = replace(ENEMIES[0], hp=10 ** 7, luck=99, trait="", elements=(), fire_damage_percent=100, water_damage_percent=100,
              ice_damage_percent=100)
# What only sets something up, or is priced by what comes back at you, is not judged by the damage it does.
UTILITY = {"sollers_smoke_spark", "seer_mind_flare", "reliquary_hollow_tithe", "corsair_salt_spark"}


def person(job, level, name="Retri"):
    who = member(name, RETRI)
    if job:
        bind_job(who, job, next(stone for stone, jobs in STONE_PATHS.items() if job in jobs))
    grow(who, 1, level)
    who["level"] = level
    initialize_research(who)
    who["researched"] = [move.id for move in moves_for(job) if move.level <= level] if job else []
    restore_party([who])
    return who


def worth(job, level, action, move=None, **setup):
    """Average damage of one order, and what it costs in turns (an Attack is one)."""
    total, tries = 0, 24
    for seed in range(tries):
        who = person(job, level)
        who.update(mp=99, crescendo_charge=MAX_CHARGE, crescendo_progress=99999, **setup)
        model = BattleModel([FOE, FOE], party=[who, person(job, level, "Temur")], rng=random.Random(seed),
                            status_rng=random.Random(seed + 50), crit_rng=random.Random(seed + 99))
        model.acted.add(0)
        before = sum(model.health)
        assert model.command(action, target=0, ability_id=move), model.message
        total += before - sum(model.health)
    return total / tries, model.action_rank / 3


class DamageTests(unittest.TestCase):
    def test_a_move_that_costs_mp_beats_attacking_for_the_same_time(self):
        for job in KITS:
            for level in LEVELS:
                attack, _ = worth(job, level, "Attack")
                for move in moves_for(job):
                    if move.level > level or not move.mp or move.id in UTILITY:
                        continue
                    if move.effect not in ("physical", "arcane") and move.id not in (
                            "seer_starfall_omen", "weaver_onyx_lash", "warden_reprisal", "ensifer_sword_wheel",
                            "ensifer_arsenal_fall", "ensifer_thousand_edges", "tidecaller_undertow"):
                        continue
                    damage, turns = worth(job, level, "Ability", move.id)
                    with self.subTest(move=move.id, level=level):
                        self.assertGreater(damage / turns, attack * .95)
                        self.assertLess(damage / turns, attack * 2.8)      # and none is the only one worth having

    def test_the_elemental_spells_are_worth_the_same_to_everybody(self):
        """Against a foe with no weakness each is a fair turn; what makes one good is what it is thrown at."""
        for level in LEVELS[2:]:
            each = {job: worth(job, level, "Ability", moves_for(job)[-1].id)[0] / worth(job, level, "Attack")[0] for job in ELEMENTAL}
            arms = [value for job, value in each.items() if moves_for(job)[-1].id in EITHER_ARM]
            self.assertEqual(len(arms), 6)
            self.assertLess(max(arms), min(arms) * 1.2, (level, each))
            self.assertGreater(min(each.values()), 1.3, (level, each))
        self.assertEqual({SPELL_MULTIPLIERS[moves_for(job)[-1].id] for job in ELEMENTAL}, {1.4, 1.5})

    def test_the_sparks_of_the_weapon_classes_stay_worth_an_attack(self):
        for job, move in (("Corsair", "corsair_salt_spark"), ("Sollers", "sollers_smoke_spark"),
                          ("Riqizaurkeis", "reliquary_hollow_tithe")):
            for level in (12, 20, 25):
                with self.subTest(move=move, level=level):
                    self.assertGreater(worth(job, level, "Ability", move)[0], worth(job, level, "Attack")[0] * .95)

    def test_no_class_swings_far_harder_than_another(self):
        for level in LEVELS:
            swings = [worth(job, level, "Attack")[0] for job in KITS]
            self.assertLess(max(swings), min(swings) * 1.25, level)

    def test_a_crescendo_is_the_biggest_thing_on_the_field(self):
        for job, moves in LOADOUTS.items():
            job = None if job == "Unbound" else job
            for move in moves:
                if move.effect not in ("strike", "arcane"):
                    continue
                for level in LEVELS:
                    with self.subTest(move=move.id, level=level):
                        self.assertGreater(worth(job, level, "Crescendo", move.id, crescendo_choice=move.id,
                                                 researched=[lesson.id for lesson in kit_for(job)] if job else [])[0],
                                           worth(job, level, "Attack")[0] * 2.4)

    def test_magic_climbs_as_it_should(self):
        self.assertEqual(magic_damage(3, 9), 15)                 # a first Flint Burst is what it was
        self.assertEqual([magic_damage(n) for n in (9, 20, 32, 44)], [22, 52, 104, 186])


class SupportTests(unittest.TestCase):
    def _healed(self, job, move, level):
        who, friend = person(job, level), person(None, level, "Temur")
        who["mp"], friend["hp"] = 99, 1
        model = BattleModel([FOE], party=[who, friend], rng=random.Random(1))
        self.assertTrue(model.command("Ability", ability_id=move, target=1))
        return (friend["hp"] - 1) / stat_value(friend, "max_hp")

    def test_a_mend_is_still_a_mend_at_level_25(self):
        for level in (8, 15, 25):
            self.assertGreater(self._healed("Saint", "saint_mend", level), .18)
            self.assertGreater(self._healed("Saint", "saint_restoration", level), .32)

    def test_a_potion_keeps_up(self):
        low, high = person(None, 1), person(None, 25)
        low["hp"] = high["hp"] = 1
        apply_supply("Potion", low)
        apply_supply("Potion", high)
        self.assertEqual((low["hp"], high["hp"]), (31, 1 + high["max_hp"] // 5))

    def test_a_greater_potion_is_no_better_than_the_saints_best_at_the_tomb_and_past_it(self):
        for level in (25, 30, 34):
            who = person(None, level, "Temur")
            who["hp"], most = 1, stat_value(who, "max_hp")
            apply_supply("Greater Potion", who)
            self.assertGreater((who["hp"] - 1) / most, .3)
            self.assertLess((who["hp"] - 1) / most, self._healed("Saint", "saint_restoration", level) + .1)

    def test_setting_something_up_is_quicker_than_a_blow(self):
        ranks = {move.id: move.action_rank for job in KITS for move in kit_for(job)}
        for move in ("seer_foretell", "weaver_read_the_strand", "weaver_black_thread", "corsair_bearing",
                     "warden_challenge", "warden_vigil", "ensifer_bearers_oath", "reliquary_twin_reliquary"):
            self.assertEqual(ranks[move], 2, move)

    def test_vigil_strike_mends_whoever_is_worst_off(self):
        who, friend = person("Saint", 12), person(None, 12, "Temur")
        friend["hp"] = 20
        model = BattleModel([FOE], party=[who, friend], rng=random.Random(1), crit_rng=random.Random(1))
        self.assertTrue(model.command("Ability", ability_id="saint_vigil_strike", target=0))
        self.assertEqual(friend["hp"], 20 + model.damage // 3)
        self.assertIn("Temur recovers", model.message)

    def test_a_snared_foe_is_later_and_softer(self):
        class Sure:
            def random(self): return 0.0
        who = person("Weaver", 12)
        model = BattleModel([FOE], party=[who], rng=random.Random(1), status_rng=Sure())
        model.begin_ctb()
        model.ctb.current = "party", 0
        due = model.ctb.ready["enemy", 0]
        self.assertTrue(model.command("Ability", ability_id="weaver_weft_snare", target=0))
        self.assertTrue(model.statuses.has(("enemy", 0), "webbed"))
        self.assertGreater(model.ctb.ready["enemy", 0], due)
        self.assertEqual(model._val(("enemy", 0), "weaken"), 20)

    def test_a_closing_verse_needs_no_thread_against_a_lone_boss(self):
        who = person("Weaver", 20)
        model = BattleModel([FOE], party=[who], rng=random.Random(1))
        self.assertTrue(model.command("Ability", ability_id="weaver_closing_verse"), model.message)
        lone = model.damage
        who["mp"] = 99
        model = BattleModel([FOE, FOE], party=[who], rng=random.Random(1))
        model.black_thread = (0, 1, 40)
        self.assertTrue(model.command("Ability", ability_id="weaver_closing_verse"), model.message)
        self.assertGreater(model.damage, lone * 1.5)         # the thread is still worth laying
        self.assertIsNone(model.black_thread)

    def test_a_sollers_gains_turns_not_strength(self):
        plain, quick = person(None, 20), person("Sollers", 20)
        self.assertEqual(plain["strength"], quick["strength"])
        self.assertGreater(quick["agility"], plain["agility"] + 15)
        self.assertEqual(quick["luck"], plain["luck"] + 10)


if __name__ == "__main__":
    unittest.main()
