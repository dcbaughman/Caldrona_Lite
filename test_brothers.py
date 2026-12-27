"""Rando and Larvel: the asking at the inn, who comes and who stays, and what each of them is good for."""
import unittest

import brothers as B
import ore_seams
import save_game
import townsfolk
from equipment import available_count, item_for, stat_value
from research import KIT_TARGETS, KIT_TEXT, SIGNATURES, lessons_for, researched_ids
from recruits import enlist
from stats import HP_PER_LEVEL, PARTY_NAMES, RETRI, TEMUR, member
from test_movesets import model_for
from test_stage import StageTests as _Watching
from test_story_scenes import CLEAN, StoryCase
import traders

_watch, _smooth, _step_in = _Watching.watch, _Watching.smooth, _Watching.step_in
_Watching = None                                             # or its own tests would run again here


class BrotherCase(StoryCase):
    watch, smooth, step_in = _watch, _smooth, _step_in

    def crew_out(self, page=True):
        self.water(**CLEAN)
        self.story["workings"] = dict(self.a.lower_workings.state, stage="complete")
        self.story.update(mill_reunion=True, rando_met=page, rando_page=page)

    def inn(self, tile=(8, 7), direction="up"):
        self.room("inn", tile, direction)

    def names(self):
        return [p["name"] for p in self.a.party]

    def member(self, name):
        return next(p for p in self.a.party if p["name"] == name)

    def drawn_at(self, name):
        """The tile he is drawn on, in the room."""
        a = self.a
        x, y = a.canvas.coords(a.windehus.brothers.items[name])
        cx, cy = a.world_camera
        return a.stage._tile(a.canvas.logical_x(x) / 3 + cx, a.canvas.logical_y(y) / 3 + cy)

    def ask(self, pick=0):
        """All the way through the asking. pick: 0 Rando, 1 Larvel, None not yet."""
        self.inn()
        self.a._activate()
        self.said = self.read()
        self.assertEqual(self.a.screen, "level_choice")
        if pick is None:
            self.a._scene_host().decline()
        else:
            self.a._scene_host().select(pick)
            self.a._scene_host().choose()
        self.said += self.read()
        self.assertEqual(self.a.screen, "game")

    def home(self, name):
        x, y = B.SPOTS[name]
        self.place((x, y + 1), "up")
        self.a._activate()
        said = self.read()
        return said


class AskingTests(BrotherCase):
    def test_nobody_asks_until_the_crew_is_out(self):
        self.water(**CLEAN)
        self.inn()
        self.assertEqual(set(self.a.windehus.brothers.items), {"Rando"})
        self.assertEqual(self.drawn_at("Rando"), B.SPOTS["Rando"])
        self.a._activate()
        self.assertNotIn("I'd like to come with you", self.words())
        self.assertEqual(self.a.screen, "game")
        self.assertNotIn("brothers_asked", self.story)

    def test_the_page_comes_first_then_he_asks_and_larvel_walks_in(self):
        self.crew_out(page=False)
        self.ask(0)
        words = [text for _, text in self.said]
        page = next(i for i, text in enumerate(words) if "She warned the one man" in text)
        asks = next(i for i, text in enumerate(words) if "I'd like to come with you" in text)
        him = next(i for i, text in enumerate(words) if "That's where the good bread went" in text)
        self.assertTrue(page < asks < him)
        self.assertEqual(self.names(), ["Retri", "Temur", "Rando"])
        self.assertTrue(self.story["brothers_asked"])

    def test_whoever_is_asked_joins_and_the_other_stays(self):
        for pick, name in enumerate((B.RANDO, B.LARVEL)):
            with self.subTest(name):
                self.crew_out()
                self.a.party = [p for p in self.a.party if p["name"] not in B.OTHER]
                self.story.pop("brothers_asked", None)
                self.ask(pick)
                brothers = self.a.windehus.brothers
                self.assertEqual(self.names(), ["Retri", "Temur", name])
                self.assertEqual(set(brothers.items), {B.OTHER[name]})
                self.assertEqual(self.drawn_at(B.OTHER[name]), B.SPOTS[B.OTHER[name]])
                self.assertTrue(self.a.windehus.at_person(B.SPOTS[B.OTHER[name]]))
                self.assertFalse(self.a.windehus.at_person(B.SPOTS[name]))
                self.assertIn(("", f"{name} joined the party!"), self.said)
                self.assertFalse(self.a.stage.extras)

    def test_nobody_jumps_from_wherever_they_were_stood(self):
        for (tile, way), pick in ((((8, 7), "up"), 0), (((7, 6), "right"), 1), (((9, 6), "left"), 0), (((9, 6), "left"), 1)):
            with self.subTest(tile=tile, pick=pick):
                self.crew_out()
                self.a.party = [p for p in self.a.party if p["name"] not in B.OTHER]
                self.story.pop("brothers_asked", None)
                self.inn(tile, way)
                most, been = self.watch(self.a._activate, pick=pick)
                self.smooth(most)
                self.assertEqual(self.names()[-1], (B.RANDO, B.LARVEL)[pick])

    def test_not_yet_leaves_them_both_waiting(self):
        self.crew_out()
        self.ask(None)
        self.assertEqual(self.names(), ["Retri", "Temur"])
        brothers = self.a.windehus.brothers
        self.assertEqual(set(brothers.items), {"Rando", "Larvel"})
        self.a.windehus.exit_room()
        self.assertFalse(brothers.items)
        self.assertNotIn("larvel", self.a.dialogue_actors)
        self.inn((9, 7))
        self.assertEqual(set(brothers.items), {"Rando", "Larvel"})
        said = self.home(B.LARVEL)
        self.assertIn("Made your mind up?", said[0][1])
        self.a._scene_host().select(1)
        self.a._scene_host().choose()
        self.read()
        self.assertEqual(self.names()[-1], "Larvel")

    def test_the_cards_are_picked_with_left_and_right_or_a_click(self):
        self.crew_out()
        self.inn()
        self.a._activate()
        self.read()
        host = self.a._scene_host()
        self.assertIs(host, self.a.windehus.brothers)
        texts = [self.a.canvas.itemcget(i, "text") for i in self.a.canvas.find_withtag(self.a.dialogue.TAG)
                 if self.a.canvas.type(i) == "text"]
        for name in B.OTHER:
            self.assertIn(name.upper(), texts)
            self.assertIn(B.CARDS[name][2], texts)
        for key, choice in (("right", 1), ("left", 0), ("down", 1), ("up", 0)):
            self.a.keys = {key}
            self.case.tick()
            self.a.keys = set()
            self.assertEqual(host.choice, choice)
        self.assertIsNone(host.pick_at(480, 200))
        self.assertEqual([host.pick_at(x + 20, B.CARD_Y + 20) for x in B.CARD_X], [0, 1])

    def test_with_three_fighting_he_walks_along_and_rests(self):
        self.crew_out()
        self.upriver("joined")
        self.assertEqual(len(self.a._field_party()), 3)
        self.inn()
        most, _ = self.watch(self.a._activate, pick=1)
        self.smooth(most)
        self.assertEqual(self.names(), ["Retri", "Temur", "Seren", "Larvel"])
        self.assertFalse(self.member("Larvel")["active"])
        self.assertEqual([p["name"] for p in self.a._field_party()], ["Retri", "Temur", "Seren", "Larvel"])
        self.assertFalse(self.a.stage.extras)
        self.reload()
        self.assertEqual(len(self.a.party), 4)

    def test_orrin_notices(self):
        self.crew_out()
        self.assertIn("working up to something", " ".join(townsfolk.the_list(self.story, True)))
        self.story["brothers_asked"] = True
        self.assertNotIn("working up to something", " ".join(townsfolk.the_list(self.story, True)))


class TradingTests(BrotherCase):
    def swap(self, name):
        said = self.home(name)
        self.assertEqual(self.a.screen, "level_choice")
        self.a._scene_host().select(0)
        self.a._scene_host().choose()
        return said + self.read()

    def test_they_trade_places_and_nothing_is_lost(self):
        a = self.a
        self.crew_out()
        a.level = a.party[0]["level"] = 16
        self.ask(0)
        rando = self.member("Rando")
        self.assertEqual(rando["level"], 16)
        rando["xp"], rando["researched"] = 77, [*rando["researched"], "unbound_first_aid"]
        a.party[0]["level"] = 18
        self.swap(B.LARVEL)
        self.assertEqual(self.names(), ["Retri", "Temur", "Larvel"])
        self.assertEqual(self.member("Larvel")["level"], 18)
        self.assertEqual(set(a.windehus.brothers.items), {"Rando"})
        self.assertTrue(available_count(a.gear_inventory, a.party, "steel_dirk"))          # his things are the party's
        self.reload()
        self.inn((8, 8))
        self.swap(B.RANDO)
        back = self.member("Rando")
        self.assertEqual((back["level"], back["equipment"]["weapon"]), (18, "steel_dirk"))
        self.assertIn("unbound_first_aid", back["researched"])
        self.assertEqual(back["max_hp"], B.STATS["Rando"]["max_hp"] + 17 * HP_PER_LEVEL["Rando"])
        self.assertEqual(back["hp"], stat_value(back, "max_hp"))
        self.assertEqual(self.story["brother_home"]["name"], "Larvel")
        self.reload()

    def test_he_does_not_put_back_on_what_somebody_else_is_wearing(self):
        self.crew_out()
        self.ask(1)
        self.swap(B.RANDO)
        self.a.party[1]["equipment"]["armor"] = "cinder_coat"
        self.swap(B.LARVEL)
        self.assertNotIn("armor", self.member("Larvel")["equipment"])
        worn = [item for p in self.a.party for item in p["equipment"].values()]
        for item in set(worn):
            self.assertLessEqual(worn.count(item), self.a.gear_inventory.get(item, 0), item)

    def test_trading_is_a_walk_too_even_while_he_rests(self):
        self.crew_out()
        self.ask(0)
        self.place((10, 6), "left")
        most, _ = self.watch(self.a._activate, pick=0)
        self.smooth(most)
        self.assertEqual(self.names()[-1], "Larvel")
        self.member("Larvel")["active"] = False
        self.place((8, 7), "up")
        most, _ = self.watch(self.a._activate, pick=0)
        self.smooth(most)
        self.assertEqual(self.names()[-1], "Rando")
        self.assertFalse(self.member("Rando")["active"])

    def test_a_save_has_to_make_sense(self):
        self.crew_out()
        self.ask(0)
        good = save_game.capture(self.a)
        save_game.validate(good)
        for change in ({"brother_home": {"name": "Rando"}}, {"brother_home": dict(self.a.party[1])}, {"dug_seams": ["nowhere"]},
                       {"dug_seams": ["sump", "sump"]}, {"rando_gifts": ["smith"]}, {"brothers_asked": 1}):
            with self.subTest(change), self.assertRaises(save_game.SaveError):
                state = save_game.capture(self.a)
                state["cave_story"].update(change)
                save_game.validate(state)


class FieldTests(BrotherCase):
    def along(self, name):
        """He is walking with the party already."""
        self.crew_out()
        self.story["brothers_asked"] = True
        self.a.windehus.brothers.recruit(name)

    def test_rando_gets_a_price_down_while_he_is_walking_with_them(self):
        a = self.a
        self.along(B.RANDO)
        self.assertEqual(B.asking_price(a, 100), 85)
        a.gold = 1000
        a._open_shop(traders.MERREN)
        key = tuple(a._shop_stock())[0]
        a._buy_supply()
        self.assertEqual(1000 - a.gold, B.asking_price(a, a._shop_stock()[key][0]))
        self.member("Rando")["active"] = False                            # resting, he still talks
        self.assertEqual(B.asking_price(a, 100), 85)
        a.party.remove(self.member("Rando"))
        self.assertEqual(B.asking_price(a, 100), 100)

    def test_people_in_windehus_have_something_put_by_for_him_once(self):
        for person in townsfolk.PEOPLE:
            if person.key not in townsfolk.FOR_RANDO:
                continue
            with self.subTest(person.key):
                self.story.pop("rando_gifts", None)
                self.a.party = [p for p in self.a.party if p["name"] != "Rando"]
                self.along(B.RANDO)
                a, w = self.a, self.a.windehus
                before = dict(a.gear_inventory), dict(a.supplies), a.potions
                w.enter()
                if person.where != "street":
                    w.enter_room(person.where, next(door for door, room in w.entrances.items() if room == person.where))
                w._talk_to_folk(*w.folk[person.tile])
                self.assertIn("RANDO", [who for who, _ in self.read()])
                self.assertEqual(self.story["rando_gifts"], [person.key])
                self.assertEqual((dict(a.gear_inventory), dict(a.supplies), a.potions) != before, bool(townsfolk.FOR_RANDO[person.key][1]))
                w._talk_to_folk(*w.folk[person.tile])
                self.assertNotIn("RANDO", [who for who, _ in self.read()])
                if a.screen == "arms_shop":                                  # Brisa has things to sell
                    a._back()

    def test_what_they_say_fits_the_box(self):
        said = [*B.ASKING, *B.WALKED_IN, *B.NOT_YET, *(line for lines in (B.PICKED, B.AT_HOME, B.TRADED, B.STILL_WAITING)
                                                       for some in lines.values() for line in some),
                *(line for lines, _ in townsfolk.FOR_RANDO.values() for line in lines)]
        for who, words in said:
            self.assertLess(len(words), 175, words)
        for *_, words in ore_seams.SEAMS.values():
            self.assertLess(len(words), 160, words)

    def test_every_seam_can_be_stood_at_and_only_larvel_digs_it(self):
        a = self.a
        self.crew_out()
        a._change_area(False)
        a.in_chamber = False
        for name, ((x, y), *_) in ore_seams.SEAMS.items():
            with self.subTest(name):
                self.assertFalse(a.cave.walkable((x + .5) * 16, (y + .5) * 16))
                self.assertTrue(a.cave.walkable((x + .5) * 16, (y + 1.5) * 16))
                self.place((x, y + 1), "up")
                a._update_interaction_hint()
                self.assertIn("INSPECT", a.canvas.itemcget(a.interaction_hint, "text"))
                a._activate()
                self.assertIn("You'd want a miner", self.words())
        self.assertFalse(self.story.get("dug_seams"))
        a.windehus.brothers.recruit(B.LARVEL)
        gold = a.gold
        for n, (name, ((x, y), *_)) in enumerate(ore_seams.SEAMS.items(), 1):
            with self.subTest(name):
                self.place((x, y + 1), "up")
                a._update_interaction_hint()
                self.assertIn("DIG", a.canvas.itemcget(a.interaction_hint, "text"))
                most, _ = self.watch(a._activate)
                self.smooth(most)
                self.assertEqual(len(self.story["dug_seams"]), n)
                self.assertEqual(a.screen, "game")
                self.place((x, y + 1), "up")
                a._activate()
                self.assertIn("Worked out", self.words())
        self.assertGreater(a.gold, gold)
        self.assertTrue(a.gear_inventory["seamheart"])
        self.assertGreaterEqual(a.materials["Silver Ore"], 10)
        self.reload()

    def test_nobody_speaks_who_is_not_there(self):
        lines = (("Rando", "a"), ("Larvel", "b"), ("Retri", "c"))
        self.crew_out()
        self.assertEqual(B.spoken(self.a, lines), [("Retri", "c")])
        self.a.windehus.brothers.recruit(B.LARVEL)
        self.assertEqual(B.spoken(self.a, lines), [("Larvel", "b"), ("Retri", "c")])

    def test_what_seren_wears_belongs_to_the_party(self):
        self.upriver("joined")
        self.assertEqual(self.a.gear_inventory["starglass_rod"], 1)
        del self.a.gear_inventory["starglass_rod"]               # a journey saved before that was so
        self.reload()
        self.assertEqual(self.a.gear_inventory["starglass_rod"], 1)


class MoveTests(BrotherCase):
    def cast(self, name, ability, **kw):
        person = enlist([member("Retri", RETRI)], name, B.STATS[name], *B.PATH[name], B.GEAR[name])
        party = [person, member("Retri", RETRI), member("Temur", TEMUR)]
        for p in party:
            p["hp"] = p["max_hp"] = 400
        person["mp"] = 20
        model = model_for(party)
        model.begin_ctb()
        model.ctb.current = "party", 0
        model._prepare_ctb_actor()
        self.assertTrue(model.command("Ability", ability_id=ability, **kw), model.message)
        return model

    def test_a_word_in_brings_the_next_turn_and_a_harder_hit(self):
        model = self.cast("Rando", "rando_put_a_word_in", target=2)
        self.assertEqual(model.buffs[("party", 2)]["heartened"]["value"], 30)
        self.assertIn("has a word with Temur", model.message)
        self.assertEqual(model.finish_ctb_turn(), ("party", 2))
        self.assertEqual(model.kit_outgoing(100, True), 130)
        model.kit_turn_end(("party", 2))
        self.assertEqual(model.kit_outgoing(100, True), 100)

    def test_he_needs_somebody_else_to_talk_to(self):
        with self.assertRaises(AssertionError):
            self.cast("Rando", "rando_put_a_word_in", target=0)

    def test_shoring_up_takes_half_of_one_blow_each(self):
        model = self.cast("Larvel", "larvel_shore_up")
        self.assertEqual([model.kit_incoming(i, 100)[1] for i in (1, 1, 2)], [50, 100, 50])

    def test_each_knows_his_own_move_and_nobody_elses(self):
        for name, lesson in SIGNATURES.items():
            self.a.party = [p for p in self.a.party if p["name"] not in B.OTHER]
            self.crew_out()
            person = self.a.windehus.brothers.recruit(name)
            self.assertIn(lesson.id, researched_ids(person))
            self.assertIn(lesson, lessons_for(person))
            self.assertIn(lesson.id, KIT_TARGETS)
            self.assertIn(lesson.id, KIT_TEXT)
            self.assertNotIn(lesson.id, researched_ids(self.a.party[0]))
        self.assertTrue(set(B.OTHER) <= set(PARTY_NAMES))
        for gear in B.GEAR.values():
            for slot, item in gear.items():
                self.assertEqual(item_for(item).slot, slot)


del BrotherCase, StoryCase
if __name__ == "__main__":
    unittest.main()
