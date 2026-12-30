"""Who somebody is as they level up, what a class adds, and having it taken off again (stats.py, bindings.py)."""
import copy
import unittest

import bindings
from classes import BLUE_STONE, JOBS, STONE_PATHS, current_job
from equipment import CATALOG, SLOTS, can_wear, item_for, worn_id
from recruits import enlist
from research import initialize_research
from stats import BASE, CLASS_GROWTH, GROWTH, KNACK, PARTY_NAMES, grow, member, settle

STATS = ("max_hp", "max_mp", "strength", "defense", "magic", "magic_defense", "agility", "luck", "accuracy", "evasion")


def someone(name, level=1):
    person = member(name, BASE[name])
    initialize_research(person)
    grow(person, 1, level)
    person["level"] = level
    return person


def stats(person):
    return {stat: person[stat] for stat in STATS}


def stone_of(job):
    return next(stone for stone, paths in STONE_PATHS.items() if job in paths)


def bound(person, job):
    person["attuned_stone"] = stone_of(job)
    assert bindings.bind(person, job, stone_of(job)), (person["name"], job)
    return person


class GrowthTests(unittest.TestCase):
    def test_everybody_grows_in_a_way_of_their_own(self):
        self.assertEqual(set(GROWTH), set(PARTY_NAMES))
        self.assertEqual(set(KNACK), set(PARTY_NAMES))
        gains = []
        for name in PARTY_NAMES:
            young, old = someone(name), someone(name, 21)
            gains.append(tuple(old[stat] - young[stat] for stat in STATS))
            self.assertTrue(all(gain >= 0 for gain in gains[-1]), name)
        self.assertEqual(len(set(gains)), len(PARTY_NAMES))
        most = lambda stat: max(PARTY_NAMES, key=lambda name: GROWTH[name].get(stat, 0))
        self.assertEqual((most("max_hp"), most("strength"), most("magic"), most("agility")), ("Larvel", "Temur", "Seren", "Rando"))

    def test_growing_in_steps_is_the_same_as_growing_at_once(self):
        for name in PARTY_NAMES:
            for job in (None, *JOBS):
                at_once, by_steps = (someone(name) for _ in range(2))
                for person in (at_once, by_steps):
                    if job:
                        bound(person, job)
                grow(at_once, 1, 24)
                for level in range(1, 24):
                    grow(by_steps, level, level + 1)
                self.assertEqual(stats(at_once), stats(by_steps), (name, job))

    def test_waiting_for_the_right_stone_costs_nothing(self):
        for name in PARTY_NAMES:
            for job in JOBS:
                early, late = bound(someone(name), job), someone(name, 18)
                grow(early, 1, 18)
                early["level"] = 18
                bound(late, job)
                self.assertEqual(stats(early), stats(late), (name, job))

    def test_an_older_journey_is_put_right_once_and_only_once(self):
        """People saved before anybody grew in their own way have what they'd have had by now, and never less."""
        for name in PARTY_NAMES:
            person = someone(name, 14)
            settle(person, BASE[name])
            once = copy.deepcopy(person)
            settle(person, BASE[name])
            self.assertEqual(person, once, name)


class UndoTests(unittest.TestCase):
    def test_undoing_a_class_takes_back_just_what_it_gave(self):
        for name in PARTY_NAMES:
            for job in JOBS:
                person = someone(name, 15)
                before = stats(person)
                bound(person, job)
                if job in CLASS_GROWTH:
                    self.assertNotEqual(stats(person), before, (name, job))
                bindings.undo(person)
                self.assertEqual((stats(person), current_job(person)), (before, None), (name, job))
                self.assertLessEqual(person["hp"], person["max_hp"] + 400)

    def test_what_they_learned_sleeps_until_they_take_the_class_again(self):
        person = bound(someone("Seren", 15), "Seer")
        person["researched"] = learned = [*person["researched"], "mind_flare"]
        bindings.undo(person)
        self.assertTrue(set(learned) <= set(person["researched"]))
        bound(person, "Seer")
        self.assertIn("mind_flare", person["researched"])

    def test_gear_only_that_class_can_wear_comes_off_and_the_rest_stays_on(self):
        person = bound(someone("Retri", 15), "Seer")
        only = next(item for item in CATALOG.values() if item.slot == "weapon" and can_wear(person, item)
                    and not can_wear(someone("Retri", 15), item))
        person["equipment"]["weapon"] = only.id
        self.assertEqual(bindings.undo(person), [only.name])
        self.assertTrue(all(item_for(worn_id(person, slot)) is None or can_wear(person, item_for(worn_id(person, slot))) for slot in SLOTS))

    def test_the_price_goes_up_with_the_level(self):
        self.assertEqual([bindings.price(someone("Retri", level)) for level in (1, 12, 30)], [100, 1200, 3000])

    def test_nobody_unbound_can_be_undone_or_bound_to_a_stone_that_has_no_such_class(self):
        person = someone("Rando", 12)
        before = copy.deepcopy(person)
        self.assertEqual(bindings.undo(person), [])
        self.assertEqual(person, before)
        self.assertFalse(bindings.bind(person, "Saint", BLUE_STONE))
        self.assertIsNone(current_job(person))

    def test_whoever_joins_is_unbound(self):
        party = [someone("Retri", 16)]
        for name in ("Temur", "Seren", "Rando"):
            joined = enlist(party, name, BASE[name], {})
            self.assertEqual((current_job(joined), joined["level"]), (None, 16), name)
            self.assertEqual(stats(joined), stats(someone(name, 16)), name)


if __name__ == "__main__":
    unittest.main()
