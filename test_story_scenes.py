"""The story from the mill to the ridge at night: Four Gold, Rando, Branto's letter, Merren's coin, the
freight tag, the black thorn, and Ena's lamp.

Each scene plays once, where and when it should; its variants follow what the party has really done;
nothing is locked out for a journey already past it; and all of it survives a save."""
import time
import unittest
from unittest.mock import Mock

import test_battle_ui
import hushwood as H
import letter as L
import thorn_song
import towpath
import waterway_map
import windehus_town as W
from research import initialize_research
from save_game import STORY_FLAGS, SaveError, capture, validate
from stats import TEMUR, member

TILE = 16
CLEAN = dict(seen=True, landing=True, gang=True, boss=True, clear=True, thanked=True, wheels=["west", "east", "main"])


class StoryCase(unittest.TestCase):
    def setUp(self):
        self.case = test_battle_ui.BattleIntegrationTests()
        self.case.setUp()
        self.addCleanup(self.case.tearDown)
        a = self.a = self.case.app
        a._play_music, a._play_sfx, a._fade_music = Mock(), Mock(), Mock()
        a.grass_intro_seen = a.route_map = a.cordon_open = True
        a.encounters.step = Mock(return_value=False)
        a._change_area(True)
        temur = member("Temur", TEMUR)
        initialize_research(temur)
        a._recruit(temur)
        a.temur_story = "joined"
        self.story["trail_search"] = True

    @property
    def story(self):
        return self.a.cave_story

    def water(self, **progress):
        self.story["waterway"] = dict(waterway_map.fresh_progress(), **progress)
        self.assertTrue(waterway_map.valid_progress(self.story["waterway"]))

    def upriver(self, seren=None):
        """A journey with the well clean and the rubbing read, sent east."""
        self.water(**CLEAN)
        self.story.update(mill_reunion=True, call_stone_lead=True, east_trail_open=True, towpath_cut_marker=True,
                          towpath_dregs_fled=True)
        if seren:
            self.story["hushwood"] = {"entered": True, "rested": True, "met": True, "seren": seren}
            if seren == "joined":
                H.recruit(self.a)

    def place(self, tile, direction="down"):
        a = self.a
        a.x, a.y = (tile[0] + .5) * TILE, (tile[1] + .5) * TILE
        a.direction = direction
        a._area_step_latch = False
        a._update_world(force=True)

    def step(self, direction, n=1):
        for _ in range(n):
            self.a.keys = {direction}
            self.a.next_step_at = 0
            self.case.tick()
            self.a._finish_field_step()
            self.a.keys = set()
            self.case.tick()

    def read(self):
        """Read to the end of the dialogue, hurrying nothing else: [(speaker, words)]."""
        said = []
        for _ in range(200):
            if not self.a.dialogue.active:
                if self.case.staged():
                    continue
                break
            c = self.a.canvas
            texts = [c.itemcget(i, "text") for i in c.find_withtag(self.a.dialogue.TAG) if c.type(i) == "text"]
            texts = [t.replace("\n", " ") for t in texts if t.strip() and t != "\u25bc"]
            said.append((texts[0], texts[1]) if len(texts) > 1 else ("", texts[0] if texts else ""))
            self.a._activate()
        return said

    def words(self):
        return " ".join(text for _, text in self.read())

    def scene(self):
        for _ in range(20):
            if self.a.screen != "level_scene":
                return
            self.a._activate()
            self.case.tick()
        self.fail("the scene never finished")

    def room(self, name, tile, direction):
        w = self.a.windehus
        w.enter()
        w.enter_room(name, next(door for door, room in w.entrances.items() if room == name))
        self.place(tile, direction)

    def reload(self):
        """Save, check the save, and pick the journey up again."""
        state = validate(capture(self.a))
        self.a._load_journey(state)
        self.case.tick()
        return state


class TownTests(StoryCase):
    def test_the_rescue_can_wait_until_after_the_east_trail_and_a_reload(self):
        self.upriver("joined")
        self.reload()
        a = self.a
        a.windehus.enter()
        self.read()
        self.assertTrue(a.roost.due())
        self.assertNotIn("roost", self.story)
        self.assertFalse(a.drovers_gate.open)
        before = a.windehus.objective()
        x, y = a.windehus.walks["shepherd"].tile
        self.place((x - 1, y), "right")
        self.assertTrue(a.windehus.interact())
        self.read()
        self.assertTrue(a.drovers_gate.open)
        self.assertEqual(a.windehus.objective(), before)

    def miller(self):
        self.room("mill", (W.MILLER[0] - 1, W.MILLER[1]), "right")
        self.a._activate()
        return self.words()

    def test_the_reunion_leads_to_the_barrels_and_the_drain_arch(self):
        said = self.miller()
        self.assertIn("You brought my son home", said)
        self.assertIn("FOUR GOLD is chalked on the lid", said)
        self.assertIn("a drain arch in the wall below the well", said)
        self.assertEqual(self.a.windehus.objective(), "Unlock the drain arch, below the well")
        self.assertNotIn("FOUR GOLD", self.miller())                     # told once
        self.story["town_gate_open"] = True
        self.assertEqual(self.a.windehus.objective(), "Follow the old channel under the town")
        self.water(seen=True)
        self.assertEqual(self.a.windehus.objective(), "Find what is fouling the water")

    def test_a_party_that_has_been_down_already_says_so(self):
        self.water(seen=True)
        said = self.miller()
        self.assertIn("Below the white stone the whole channel's brown", said)
        self.assertNotIn("drain arch", said)

    def test_an_older_journey_past_the_reunion_is_told_when_it_calls_again(self):
        self.story["mill_reunion"] = True
        self.a.windehus.enter()
        self.assertEqual(self.a.windehus.objective(), "Look in on Temur's father at the mill")
        self.assertIn("FOUR GOLD", self.miller())
        self.assertTrue(self.story["well_told"])

    def test_nobody_talks_of_barrels_once_the_water_is_clean(self):
        self.water(**CLEAN)
        self.assertNotIn("FOUR GOLD", self.miller())
        self.assertEqual(self.a.windehus.objective(), "")

    def test_the_well_shows_the_state_of_the_water(self):
        for clean, words in ((False, "The bucket comes up brown"), (True, "nobody's charging for it")):
            self.water(**(CLEAN if clean else {}))
            self.a.windehus.enter()
            self.place((19, 22), "up")
            self.a._update_interaction_hint()
            self.assertIn("INSPECT", self.a.canvas.itemcget(self.a.interaction_hint, "text"))
            self.a._activate()
            self.assertIn(words, self.words())

    def test_rando_waits_by_the_hearth_and_can_be_walked_round(self):
        self.room("inn", (W.RANDO[0], W.RANDO[1] + 1), "up")
        self.step("up")
        self.assertEqual(self.a._world_tile(), (W.RANDO[0], W.RANDO[1] + 1))
        self.a._activate()
        said = self.words()
        self.assertIn("out queuing for water", said)
        self.assertIn("He came running when the roof fell in", said)
        self.a._activate()
        self.assertIn("pretending he's not worried", self.words())
        self.a.windehus.exit_room()
        self.assertNotIn("rando", self.a.dialogue_actors)

    def test_rando_follows_what_the_party_has_done(self):
        self.story["trail_search"] = False
        self.water(**CLEAN)
        self.room("inn", (W.RANDO[0], W.RANDO[1] + 1), "up")
        self.a._activate()
        said = self.words()
        self.assertIn("I must have missed him", said)
        self.assertIn("out at the well, looking at it", said)
        self.story["workings"] = dict(self.a.lower_workings.state, stage="complete")
        self.a._activate()
        self.assertIn("Old woman, grey hood", self.words())                  # and what he asks after it: test_brothers.py


class FieldTests(StoryCase):
    def pass_the_gate(self):
        self.a._change_area(True)
        self.place((30, 18), "right")
        self.step("right")

    def test_korward_calls_out_with_the_letter_and_the_oil_goes_home(self):
        self.upriver()
        self.a.gold = 100
        self.pass_the_gate()
        self.assertEqual(self.a.screen, "level_scene")
        self.scene()
        said = self.read()
        self.assertIn("BRANTO'S LETTER", {who for who, _ in said})
        box = self.a.dialogue
        face = box.portrait(*box.speaker_portraits[L.LETTER.casefold()])
        self.assertEqual(len(box.letter_faces), 1)
        paper = box.letter_faces[face]
        self.assertNotEqual(face.get(5, 5), paper.get(5, 5))
        self.assertNotIn("branto", box.letter_speakers)
        self.assertIn("Ena isn't down", " ".join(text for _, text in said))
        self.assertEqual(self.a.screen, "level_choice")
        self.a._activate()
        self.assertIn("the long way home", self.words())
        self.assertEqual((self.a.gold, self.story["ridge_oil_sent"], self.a.stage.camera), (100 - L.OIL_GOLD, True, None))
        self.pass_the_gate()
        self.assertEqual((self.a.screen, self.a.dialogue.active), ("game", False))     # once

    def test_the_oil_can_wait_or_be_too_dear(self):
        self.upriver()
        self.a.gold = L.OIL_GOLD - 1
        self.pass_the_gate()
        self.scene()
        self.read()
        self.a._activate()
        self.assertIn("I haven't got sixty", self.words())
        self.place((L.KORWARD[0], L.KORWARD[1] + 1), "up")
        self.a.gold = 500
        self.a.cordon.talk()
        self.assertIn("That oil's still here", self.words())
        self.a._back()
        self.assertIn("Ask me if you change your mind", self.words())
        self.assertEqual((self.a.gold, self.story.get("ridge_oil_sent")), (500, None))
        self.a.cordon.talk()
        self.read()
        self.a._activate()
        self.read()
        self.assertTrue(self.story["ridge_oil_sent"])
        self.a.cordon.talk()
        self.assertIn("then north for Windehus", self.words())

    def test_no_letter_before_the_talk_over_the_rubbing(self):
        self.pass_the_gate()
        self.assertEqual((self.a.screen, self.a.dialogue.active), ("game", False))

    def test_merren_remembers_who_she_saw(self):
        self.upriver()
        a = self.a
        for seren in (False, True):
            if seren:
                self.story.pop("merren_stranger")
                self.story["hushwood"] = {"entered": True, "rested": True, "met": True, "seren": "joined"}
                H.recruit(a)
            a._change_area(True)
            self.place((a.merren_tile[0], a.merren_tile[1] + 1), "up")
            a._activate()
            said = self.words()
            self.assertIn("one clean slash", said)
            self.assertEqual("That's her" in said, seren)
            self.assertEqual(a.screen, "shop")
            a._back()
            a._activate()
            self.assertNotIn("grey hood", self.words().lower())
            a._back()

    def test_the_freight_tag_on_the_last_post(self):
        for ledger in (False, True):
            self.upriver()
            self.story.pop("freight_tag", None)
            if ledger:
                self.story["workings"] = dict(self.a.lower_workings.state, pages=["p2"])
            self.a.windehus.go_east()
            self.place((towpath.TAG_SEEN_AT[0] - 1, 6), "right")
            self.step("right")
            said = self.words()
            self.assertIn("please don't chip it", said)
            self.assertEqual("the foreman's buyer" in said, ledger)
        x, y = towpath.LAST_POST
        self.place((x, y - 1), "down")
        self.assertEqual(self.a.windehus.east.hint(towpath.LAST_POST), "INSPECT")
        self.a._activate()
        self.assertIn("Mind the weir", self.words())

    def test_the_tag_is_only_noticed_beside_the_post(self):
        self.upriver()
        self.a.windehus.go_east()
        self.place((towpath.FROM_HUSHWOOD[0] - 1, towpath.FROM_HUSHWOOD[1]), "left")
        self.step("left", 3)
        self.assertFalse(self.a.dialogue.active)

    def test_no_tag_until_the_boat_has_gone(self):
        self.upriver()
        self.story["towpath_dregs_fled"] = False
        self.a.windehus.go_east()
        self.assertIsNone(self.a.windehus.east.hint(towpath.LAST_POST))


class ThornTests(StoryCase):
    @property
    def wood(self):
        return self.a.windehus.hushwood

    def go_in(self, tile, direction):
        self.a.windehus._go_under(self.wood.enter, town=False)
        self.place(tile, direction)

    def to_the_thorn(self):
        self.go_in((H.HEARD_FROM - 1, 8), "right")
        self.step("right")
        self.assertTrue(self.a.dialogue.active)
        return self.words()

    def through_the_night(self):
        self.go_in((H.BY_THE_LOG + 1, 9), "left")
        self.step("left")
        said = [self.words()]
        for _ in range(3):
            self.scene()
            said.append(self.words())
        return said

    def test_temur_asks_the_thorn_and_averil_answers(self):
        self.upriver("joined")
        a = self.a
        said = self.to_the_thorn()
        for words in ("Sleep, mountain. We keep the song", "Is the lamp lit?", "It's dreaming one", "I'm sorry about the stair",
                      "I'd sooner it woke with somebody sitting by the bed"):
            self.assertIn(words, said)
        self.assertEqual(a.screen, "level_choice")
        self.assertEqual(self.wood.objective(), H.OBJECTIVE)                # nothing given away before it's decided
        self.assertIsNone(self.wood.glow)
        a._back()
        self.assertEqual(a.screen, "level_choice")                         # this one has to be decided
        a._activate()
        self.assertIn("I'm not leaving her in a hedge", self.words())
        self.assertTrue(self.story["red_chip_kept"])
        self.assertEqual(self.wood.objective(), thorn_song.BACK_TO_GLADE)
        self.assertEqual(towpath.upriver_objective(self.story), thorn_song.BACK_TO_GLADE)
        self.step("left")
        self.step("right")
        self.assertFalse(a.dialogue.active)
        self.place((H.HEARD_FROM + 1, 8), "right")
        a._activate()
        self.assertIn("It heard her better", self.words())

    def test_the_thorn_listens_only_with_seren_along(self):
        self.upriver("waiting")
        self.go_in((H.HEARD_FROM - 1, 8), "right")
        self.step("right")
        self.assertFalse(self.a.dialogue.active)

    def test_the_words_at_the_thorn_follow_the_journey(self):
        self.upriver("joined")
        self.story["trail_search"] = False
        self.story["tomb"] = {"done": True}
        self.assertTrue(self.wood._tomb_done())
        song = " ".join(text for _, text in (*thorn_song.at_the_thorn(True), *thorn_song.averil(False, False),
                                             *thorn_song.thorn_again(True)))
        self.assertIn("Odra said they never made it sleep", song)
        self.assertNotIn("Shalehorn", song)
        self.assertNotIn("the stair", song)
        self.assertNotIn("in that tomb", song)

    def test_night_by_the_log_and_the_lamp_going_the_wrong_way(self):
        self.upriver("joined")
        a = self.a
        self.to_the_thorn()
        self.wood.select(1)
        a._activate()
        self.assertIn("It takes him two goes to open his hand", self.words())
        self.assertNotIn("red_chip_kept", self.story)
        a.party[0]["hp"] = 1
        log, ridge, morning, after = self.through_the_night()
        self.assertIn("You made it", log)
        self.assertIn("I know what I did", log)
        self.assertIn("where there ought to be two", ridge)
        self.assertIn("He'll be out of oil by now", ridge)
        self.assertIn("Down's the other way", ridge)
        self.assertIn("Then it's one road", morning + after)
        self.assertGreater(a.party[0]["hp"], 1)
        self.assertIsNone(self.wood.night)
        self.assertFalse(a.canvas.find_withtag(H.NIGHT))
        self.assertEqual((a.screen, self.wood.objective()), ("game", thorn_song.SEEK_KEEPERS))
        self.place((37, 11), "up")
        a._activate()
        self.assertIn("I know. It's good", self.words())
        a._activate()
        self.assertNotIn("I know. It's good", self.words())

    def test_the_lamps_on_the_ridge_show_whether_the_oil_was_sent(self):
        for sent, lit in ((True, 2), (False, 1)):
            self.upriver("joined" if sent else None)
            self.story.update(ridge_letter=True, thorns_answered=True, ridge_oil_sent=sent)
            self.story.pop("glade_truth", None)
            self.go_in((H.BY_THE_LOG + 1, 9), "left")
            self.step("left")
            self.read()
            self.a._activate()                                              # the shutters close
            self.case.tick()
            self.assertEqual(len(self.wood.night["lamps"]), lit)
            self.scene()
            said = self.words()
            self.assertIn("He's got them both lit" if sent else "I should have sent the oil", said)
            self.scene()
            self.read()

    def test_enas_lamp_moves_along_the_ridge(self):
        self.upriver("joined")
        self.story["thorns_answered"] = True
        self.go_in((H.BY_THE_LOG + 1, 9), "left")
        self.step("left")
        self.read()
        self.scene()
        while self.wood.night["green"] is None:
            self.a._activate()
        now = time.monotonic()
        spots = []
        for seconds in (0, 10, 500):
            self.wood._animate_night(now + seconds)
            spots.append(self.a.canvas.coords(self.wood.night["green"])[0])
        self.assertLess(spots[0], spots[1])
        self.assertEqual(round(spots[2] / self.wood.scale), H.GREEN_WALK[1][0])

    def test_the_glade_knows_about_the_letter(self):
        for wrote in (False, True):
            self.upriver()
            self.story["ridge_letter"] = wrote
            self.story["hushwood"] = {"entered": True, "rested": False, "met": False, "seren": ""}
            self.go_in((H.REST_AT - 1, 9), "right")
            self.step("right")
            self.assertEqual("Branto wrote. She hasn't come down" in self.words(), wrote)

    def test_the_night_is_painted_where_the_game_hangs_the_lamps(self):
        import prepare_night_ridge as painter
        self.assertEqual((painter.POSTS, painter.GREEN_WALK), (H.LAMP_POSTS, H.GREEN_WALK))


class SavedStoryTests(StoryCase):
    def test_every_scene_is_kept_and_nonsense_is_refused(self):
        self.upriver("joined")
        self.story.update({flag: True for flag in STORY_FLAGS})
        self.a.windehus._go_under(self.a.windehus.hushwood.enter, town=False)
        self.place((H.SHRINE[0], H.SHRINE[1] + 1), "up")
        state = self.reload()
        self.assertTrue(all(self.story[flag] is True for flag in STORY_FLAGS))
        self.assertEqual(self.a.windehus.objective(), thorn_song.HEADWATERS)
        for flag in STORY_FLAGS:
            with self.assertRaises(SaveError):
                validate(dict(state, cave_story=dict(state["cave_story"], **{flag: "yes"})))

    def test_a_journey_saved_before_these_scenes_still_loads_and_meets_them(self):
        self.upriver("joined")
        self.a.windehus._go_under(self.a.windehus.hushwood.enter, town=False)
        self.place((H.SHRINE[0], H.SHRINE[1] + 1), "up")
        self.assertFalse(set(STORY_FLAGS) & set(self.story))
        self.reload()
        self.assertEqual(self.a.windehus.objective(), H.OBJECTIVE)
        self.place((H.HEARD_FROM - 1, 8), "right")
        self.step("right")
        self.assertIn("Sleep, mountain", self.words())


if __name__ == "__main__":
    unittest.main()
