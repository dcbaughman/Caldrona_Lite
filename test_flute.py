"""Odra's Flute, the five notes, and the black thorn letting them by (odras_flute.py, hushwood.py, thorn_song.py)."""
import unittest

import city
import city_map
import hushwood as H
import odras_flute as F
import river_key
import shabti
import story_items
import thorn_song as T
import tomb
import tomb_map
import towpath
import windehus_town
from grassland import FROM_TOWN
from save_game import SaveError, capture, validate
from test_emeric import EmericCase
from unittest.mock import Mock

FLUTE = {F.FLAG: True, "pallbearer_defeated": True, river_key.FLAG: True}
SONG = {"keepers_verse": True, "colossus_defeated": True}
AFTER_NIGHT = {"thorns_answered": True, "glade_truth": True}


class FluteCase(EmericCase):
    def setUp(self):
        super().setUp()
        self.upriver("joined")
        self.wood = self.a.windehus.hushwood
        lent, river_key.LENT = river_key.LENT, False
        self.addCleanup(setattr, river_key, "LENT", lent)

    def in_the_wood(self, x=H.HEARD_FROM - 1, y=8, **story):
        self.story.update(story)
        w = self.a.windehus
        w._go_under(lambda: self.wood.arrive(x, y, "right"), town=False)

    def in_the_vault(self):
        self.story["tomb"] = dict(tomb_map.fresh_progress(), entered=True, seals=list(tomb_map.SEALS))
        w = self.a.windehus
        x, y = min(tomb_map.SARCOPHAGUS)
        w._go_under(lambda: w.tomb.arrive(x, y + 1, "up"), town=False)
        return w.tomb


class WayOnTests(FluteCase):
    def test_the_objective_goes_through_the_tomb_and_the_city_and_back(self):
        story = self.story
        story.update(AFTER_NIGHT)
        steps = [({}, T.SEEK_KEEPERS), (FLUTE, T.TAKE_STAIR), ({river_key.DOOR: True}, T.FIND_SONG), ({"keepers_verse": True}, T.ANSWER_CITY),
                 ({"colossus_defeated": True}, T.PLAY_IT), ({F.OPEN: True}, T.HEADWATERS)]
        for more, wants in steps:
            story.update(more)
            self.assertEqual(towpath.upriver_objective(story), wants)
            self.assertEqual(self.wood.objective(), wants)
        self.assertEqual(T.HEADWATERS, "Follow the river to the Headwaters")

    def test_the_city_first_still_sends_them_to_the_tomb(self):
        self.story.update(AFTER_NIGHT, **SONG)
        self.assertEqual(towpath.upriver_objective(self.story), T.SEEK_KEEPERS)

    def test_before_the_thorn_nobody_is_sent_to_either(self):
        self.assertEqual(towpath.upriver_objective(self.story), "Follow the red Call Stone upriver, with Seren")


class PallbearerTests(FluteCase):
    def beat_him(self):
        level = self.in_the_vault()
        level.record("done")
        level.boss_pending = True
        level.finish_battle(None, "victory")
        level.after_battle()
        return self.read()

    def test_he_leaves_the_flute_and_the_key_every_time(self):
        self.assertFalse(river_key.held(self.story) or F.held(self.story))
        said = str(self.beat_him())
        self.assertIn("Received Odra's Flute", said)
        self.assertIn("Received the River Key", said)
        self.assertTrue(river_key.held(self.story) and F.held(self.story))
        self.assertFalse(self.a.canvas.find_withtag("held_up"))
        self.assertTrue({F.NAME, river_key.NAME} <= set(story_items.carried(self.a)))
        self.assertSaves()

    def test_running_from_him_gives_nothing(self):
        level = self.in_the_vault()
        level.boss_pending = True
        level.finish_battle(None, "fled")
        self.assertFalse(F.held(self.story) or river_key.held(self.story))

    def test_nothing_else_in_the_tomb_has_the_key(self):
        self.assertFalse(hasattr(river_key, "won"))

    def test_the_vault_door_can_be_opened_from_then_on(self):
        self.beat_him()
        level = self.a.windehus.tomb
        door = min(tomb.RIVER_FACE)
        self.assertEqual(level.hint(door), "UNLOCK")

    def test_what_odra_says_is_answered_differently_after_the_thorn(self):
        level = self.in_the_vault()
        level._wake_pallbearer = Mock()
        level._odra()
        self.assertIn("The Dregs went upriver", str(self.read()))
        self.story["tomb"]["done"] = False
        self.story.update(AFTER_NIGHT)
        level._odra()
        said = str(self.read())
        self.assertIn("Averil just asked louder", said)
        self.assertNotIn("The Dregs went upriver", said)

    def test_the_flute_is_described_as_it_was_asked_for(self):
        self.story.update(FLUTE)
        about = story_items.carried(self.a)[F.NAME]
        self.assertIn("An instrument carried by the first Keeper. Five small openings run along its length.", about)


class SongTests(FluteCase):
    def answer_it(self, **story):
        self.story.update({river_key.DOOR: True, river_key.FLAG: True, "keepers_verse": True}, **story)
        self.story["city"] = dict(city_map.fresh_progress(), entered=True, lamps=list(city_map.LAMP_ORDER))
        level = self.a.windehus.city
        self.a.windehus._go_under(lambda: level.arrive(32, 42, "up"), town=False)
        self.assertEqual(level.objective(), T.ANSWER_CITY)
        level.boss_pending = True
        level.finish_battle(None, "victory")
        level.after_battle()
        return level, str(self.read())

    def test_the_colossus_gives_him_the_notes_and_the_sixth_bell_answers(self):
        self.assertFalse(F.knows_song(self.story))
        level, said = self.answer_it(**FLUTE)
        self.assertIn("Learned: The Breath of the Keepers", said)
        self.assertIn("Temur lifts the flute", said)
        self.assertIn("from behind the great door, a sixth note answers", said)
        self.assertTrue(F.ready(self.story))
        self.assertIn(F.SONG, story_items.carried(self.a))

    def test_without_the_flute_he_has_to_hum_it(self):
        _, said = self.answer_it()
        self.assertIn("I just haven't got anything to play it on", said)
        self.assertFalse(F.ready(self.story))

    def test_the_door_the_book_and_the_shabti_point_at_the_forgotten_sixth(self):
        level, _ = self.answer_it(**FLUTE)
        level._look("night book")
        self.assertIn("The songhouse only has five", str(self.read()))
        level._great_door()
        said = str(self.read())
        self.assertIn("a sixth set apart", said)
        self.assertIn("It came from in there", said)
        self.assertIn("rings a sixth bell", shabti.about(self.story))
        self.assertNotIn("great door", " ".join(value for name, value in vars(T).items() if name.isupper() and isinstance(value, str)))

    def test_the_notes_are_the_songhouses(self):
        self.assertEqual(F.NOTES, city_map.VERSE)
        for word in F.NOTES:
            self.assertTrue((self.wood.folder.parent / "audio" / f"flute-{word}.wav").is_file())


class FirstTimeAtTheThornTests(FluteCase):
    def at_it(self, **story):
        self.in_the_wood(**story)
        self.place((H.HEARD_FROM, 8), "right")
        self.assertTrue(self.wood.on_step((H.HEARD_FROM, 8)))
        said = str(self.everything())
        self.assertEqual(self.a.screen, "level_choice")
        self.assertIsNone(self.wood.held_flute)
        self.assertFalse(self.wood.thorn_open)
        return said

    def test_with_nothing_he_uses_his_voice(self):
        said = self.at_it()
        self.assertIn("He lays his palm flat", said)
        self.assertNotIn("flute", said)

    def test_with_the_flute_he_plays_it_and_averil_knows_it(self):
        said = self.at_it(**FLUTE)
        self.assertIn("lifts the flute", said)
        self.assertIn("the only part he has", said)
        self.assertIn("Is that Odra's flute".lower(), said.lower())
        self.assertIn("Did you ask it?", said)
        self.assertIn("no wider than a hand", said)

    def test_with_the_song_as_well_she_has_to_stop_him(self):
        said = self.at_it(**FLUTE, **SONG)
        self.assertIn("He has the third one ready", said)
        self.assertIn("wide enough for a shoulder", said)

    def test_what_they_mean_to_do_in_the_morning(self):
        for story, words in (({}, "They're up the steps over the towpath"), (FLUTE, "There's a stair behind Odra"),
                             ({**FLUTE, **SONG}, "Then play it before she's awake")):
            self.assertIn(words, str(T.morning(story)))
            self.assertEqual(T.morning(story)[:3], T.MORNING)

    def test_he_cant_finish_it_before_the_night(self):
        self.in_the_wood(**FLUTE, **SONG, thorns_answered=True)
        self.assertFalse(self.wood.can_ask())
        self.place((85, 8), "right")
        self.a._activate()
        self.assertIn("Not tonight. The glade first.", self.words())


class AskingTests(FluteCase):
    def ask(self, **story):
        self.in_the_wood(**{**FLUTE, **SONG, **AFTER_NIGHT, **story})
        self.place((H.HEARD_FROM, 8), "right")
        self.assertTrue(self.wood.on_step((H.HEARD_FROM, 8)))

    def test_it_is_played_as_it_was_written(self):
        self.ask(chapel_stair_open=True)
        said = self.everything()
        self.assertEqual(said, [
            ("RETRI", "Well?"),
            ("TEMUR", "Give me a moment."),
            ("RETRI", "You've been playing that thing since we left the chapel."),
            ("TEMUR", "And you've been complaining about it since we left the chapel."),
            ("SEREN", "Both of you. Listen."),
            ("TEMUR", "Did you hear that?"),
            ("SEREN", "It remembers."),
            ("RETRI", "Come on. We've kept Ena waiting long enough."),
        ])
        self.until(lambda: self.a.screen == "game")
        self.assertTrue(self.wood.thorn_open)
        self.assertEqual(self.wood.objective(), T.HEADWATERS)
        self.assertEqual((self.wood.playing, self.wood.held_flute, self.wood.glow_root, self.wood.thorn_rows), (None, None, None, []))
        self.assertFalse(self.a.canvas.find_withtag(H.MOTE))
        self.assertSaves()

    def test_somebody_who_never_opened_the_chapel_has_come_from_the_city(self):
        self.ask()
        self.assertIn("since we left the city", str(self.read()))

    def test_five_notes_in_order_and_what_each_of_them_does(self):
        a, wood = self.a, self.wood
        self.ask()
        self.read()
        self.until(lambda: wood.playing is not None)
        a._play_sfx.reset_mock()
        rows = [item for item, _ in wood.thorn_rows]
        image = lambda item: a.canvas.itemcget(item, "image")
        plain = [image(item) for item in rows]
        began = wood.playing[0]
        at = lambda t: wood._play_on(began + t)
        at(0)
        self.assertFalse(image(wood.glow_root))
        at(H.NOTE_AT[0] + .1)                                               # one: under the roots
        self.assertTrue(image(wood.glow_root))
        dark = [image(item) for item in wood.old_stones]
        at(H.NOTE_AT[1] + 1.5)                                              # two: the old stones
        self.assertNotEqual([image(item) for item in wood.old_stones], dark)
        self.assertEqual([image(item) for item in rows], plain)
        at(H.NOTE_AT[2] + 1.5)                                              # three: its leaves
        open_ = [image(item) for item in rows]
        self.assertTrue(all(now != then for now, then in zip(open_, plain)))
        self.assertFalse(a.canvas.find_withtag(H.MOTE))
        at(H.NOTE_AT[3] + 1.5)                                              # four: the small blue lights
        self.assertTrue(a.canvas.find_withtag(H.MOTE))
        self.assertEqual([image(item) for item in rows], open_)
        at(H.NOTE_AT[4] + H.SINK_SECONDS / 2)                               # five: down into the ground
        self.assertTrue(all(now and now != then for now, then in zip([image(item) for item in rows], open_)))
        at(H.NOTE_AT[4] + H.SINK_SECONDS + .1)
        self.assertFalse(any(image(item) for item in rows))
        at(H.ANSWER_AT + .1)                                                # and the mountain
        played = [str(call.args[0]) for call in a._play_sfx.call_args_list]
        notes = [name for name in played if "flute-" in name]
        self.assertEqual([name.split("flute-")[1][:-4] for name in notes], [*F.NOTES, F.NOTES[-1]])
        self.assertTrue(played[-1].endswith("selvar-rumble.wav") and any("mountain-answer" in name for name in played))
        self.assertFalse(wood.thorn_open)                                   # not until it has all been played
        at(H.ASKED + .1)
        self.assertTrue(wood.thorn_open)
        self.read()

    def test_the_way_stays_open_and_goes_on_up_the_river(self):
        a, wood = self.a, self.wood
        self.in_the_wood(86, 8, **FLUTE, **SONG, **AFTER_NIGHT, thorn_open=True)
        self.assertFalse(wood.thorn_rows)
        self.assertTrue(all(wood.walkable((x + .5) * 16, (y + .5) * 16) for x, y in H.THORNS | H.BEYOND if 7 <= y <= 9))
        self.assertFalse(wood.can_ask() or wood.on_step((H.HEARD_FROM, 8)))
        self.place((87, 8), "right")
        self.assertTrue(wood.on_step((87, 8)))
        said = str(self.everything())
        self.assertIn("The Headwaters", said)
        self.assertIn("breathing", said)
        self.until(lambda: a.screen == "game")
        self.place((87, 8), "right")
        self.assertFalse(wood.on_step((87, 8)))                             # they only say it once
        self.assertSaves()
        self.assertTrue(all(wood.exit_at(tile) for tile in H.WAY_UP))
        self.assertFalse(wood.exit_at((88, 8)))

    def test_shut_nobody_gets_past_it(self):
        self.in_the_wood(**AFTER_NIGHT)
        self.assertFalse(any(self.wood.walkable((x + .5) * 16, (y + .5) * 16) for x, y in H.THORNS | H.BEYOND))
        for tile in H.OLD_STONES:
            self.assertEqual(self.wood.hint(tile), "INSPECT")
        self.place((85, 7), "up")
        self.a._activate()
        self.assertIn("ASK KINDLY", self.words())

    def test_leaving_halfway_through_leaves_nothing_behind(self):
        self.ask()
        self.read()
        self.until(lambda: self.wood.playing is not None)
        self.wood._play_on(self.wood.playing[0] + H.NOTE_AT[3] + 1)
        self.wood.leave()
        self.assertIsNone(self.wood.playing)
        self.assertFalse(self.a.canvas.find_withtag(H.MOTE))
        self.a.screen = "game"


class OlderJourneyTests(FluteCase):
    def reload(self, **story):
        self.story.update(story)
        self.a.windehus.enter()
        self.a.windehus.leave(FROM_TOWN)                      # there is nowhere to save in the town itself
        state = capture(self.a)
        self.a._load_journey(state)
        return str(self.read())

    def test_one_that_beat_him_already_is_given_the_flute_and_the_key(self):
        said = self.reload(pallbearer_defeated=True, river_key_tries=7)
        self.assertIn("Received Odra's Flute", said)
        self.assertNotIn("I know what goes on it", said)
        self.assertTrue(F.held(self.a.cave_story) and river_key.held(self.a.cave_story))
        self.assertNotIn("river_key_tries", self.a.cave_story)
        self.assertEqual(self.reload(), "[]")                               # and only once

    def test_one_that_has_been_through_the_city_as_well_knows_the_song(self):
        self.assertIn("I know what goes on it", self.reload(pallbearer_defeated=True, **SONG))
        self.assertTrue(F.ready(self.a.cave_story))

    def test_one_that_hasnt_is_given_nothing(self):
        self.assertEqual(self.reload(**SONG), "[]")
        self.assertFalse(F.held(self.a.cave_story))

    def test_the_flags_are_checked_like_the_others(self):
        for flag in (F.FLAG, F.OPEN, "headwaters_seen", "stone_warning", "rider_seen", "rider_home", "emeric_met"):
            state = capture(self.a)
            state["cave_story"][flag] = "yes"
            with self.assertRaises(SaveError):
                validate(state)


if __name__ == "__main__":
    unittest.main()
