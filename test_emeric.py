"""Theo's warning at the first stone, Emeric on the road, his bird in the street, and undoing a binding at his house."""
import unittest

import bindings
import emeric as E
import stone_warning
import townsfolk
import windehus_rooms
from classes import JOBS, STONE_PATHS, current_job
from recruits import enlist
from save_game import capture, validate
from stats import BASE, PARTY_NAMES
from test_story_scenes import TILE, StoryCase


class EmericCase(StoryCase):
    def until(self, done, ticks=400):
        """Let a scene run on, hurrying it, until this is true."""
        for _ in range(ticks):
            if done():
                return
            if self.a.screen == "level_scene" and self.a._scene_host():
                self.a._scene_host().hurry_scene()
            self.case.tick()
        self.fail("it never happened")

    def everything(self):
        """Read and hurry until the party has the controls back."""
        said = []
        for _ in range(60):
            said += self.read()
            if self.a.screen in ("game", "level_choice", "astral") and not self.a.dialogue.active:
                return said
            self.until(lambda: self.a.dialogue.active or self.a.screen != "level_scene")
        self.fail("it never finished")

    def assertSaves(self):
        validate(capture(self.a))


class StoneWarningTests(EmericCase):
    def setUp(self):
        super().setUp()
        a = self.a
        a._change_area(False)
        a.boss_cleared, a.in_chamber, a.astral_sync = True, True, False
        self.place((a.stone_tile[0], a.stone_tile[1] + 1), "up")

    def test_theo_comes_in_and_says_it_before_anybody_can_choose(self):
        a = self.a
        before = a.dialogue_actors.get("theo")
        a._activate()
        self.assertEqual((a.screen, a.dialogue.active), ("game", True))
        self.assertFalse(a.astral_sync)
        said = self.everything()
        self.assertEqual({who for who, _ in said}, {"THEO", "RETRI", "TEMUR"})
        words = " ".join(line for _, line in said)
        for part in ("journeyman", "ferry lad", "He was spoken for", "Nobody was ever worse off for waiting"):
            self.assertIn(part, words)
        self.assertEqual(a.screen, "astral")
        self.assertTrue(a.astral_sync and self.story[stone_warning.FLAG])
        self.assertEqual(a.dialogue_actors.get("theo"), before)          # he is back where he works
        self.assertNotIn("Theo", a.stage.extras)

    def test_he_says_it_once(self):
        self.a._activate()
        self.everything()
        self.a.astral_page.close()
        self.a.screen = "game"
        self.place((self.a.stone_tile[0], self.a.stone_tile[1] + 1), "up")
        self.a._activate()
        self.assertEqual((self.a.screen, self.a.dialogue.active), ("astral", False))

    def test_a_journey_that_has_touched_the_stone_already_is_left_alone(self):
        self.a.astral_sync = True
        self.assertFalse(self.a.stone_warning.owed())
        self.a._activate()
        self.assertEqual(self.a.screen, "astral")


class OutfitTests(EmericCase):
    def test_anybody_can_take_any_class_and_still_be_drawn(self):
        """Not everybody has clothes for every class yet. Whoever hasn't walks in their own."""
        a = self.a
        for name in PARTY_NAMES:
            for job in JOBS:
                person = enlist(a.party[:1], name, BASE[name], {})
                self.assertTrue(bindings.bind(person, job, next(stone for stone, paths in STONE_PATHS.items() if job in paths)))
                frames = a._field_costume(person)
                self.assertEqual(set(frames), {"up", "down", "left", "right"}, (name, job))
                drawn = (a.windehus.assets / "field-cast" / f"{name.lower()}-{job.lower()}.png").is_file()
                self.assertEqual(frames is not a.world_frames[name], drawn, (name, job))
                self.assertIn((name, job), a.battle.class_sprites)


class RideTests(EmericCase):
    def ride(self):
        self.place((17, 18), "left")
        self.assertTrue(self.a.emeric.on_step((17, 18)))
        return self.everything()

    def test_he_goes_by_and_temur_knows_who_it_was(self):
        said = " ".join(line for _, line in self.ride())
        self.assertIn("That was Emeric", said)
        self.assertIn("He's making for Windehus", said)
        self.assertEqual((self.a.screen, self.a.emeric.riding, self.a.stage.extras), ("game", None, {}))
        self.assertFalse(self.a.canvas.find_withtag("claret_dust"))
        self.assertIsNone(self.a.stage.camera)
        self.assertTrue(self.a.cave.walkable(self.a.x, self.a.y))
        self.assertSaves()

    def test_what_temur_says_depends_on_whether_theo_has_warned_them(self):
        self.a.astral_sync = False
        self.assertIn("What stones?", str(self.ride()))
        self.story.pop(E.SEEN)
        self.story["stone_warning"] = True
        self.assertIn("Theo said they don't let go", str(self.ride()))

    def test_once_and_only_out_on_the_west_road_with_temur(self):
        a = self.a
        self.assertFalse(a.emeric.on_step((40, 10)))
        temur = a.party.pop()
        self.assertFalse(a.emeric.on_step((17, 18)))
        a.party.append(temur)
        self.ride()
        self.assertFalse(a.emeric.on_step((17, 18)))

    def test_the_road_and_the_verge_are_clear_the_whole_way(self):
        floor = self.a.grassland_map.floor
        for x in range(E.CORNER_X, 25):
            self.assertIn((x, E.ROAD_Y), floor)
        for x in range(13, 26):
            self.assertIn((x, E.VERGE_Y), floor)

    def test_he_is_the_partys_size_and_claret_is_the_pens(self):
        """He is drawn with everybody else's dots, and she with the farm birds', whether she is hitched or ridden."""
        import pygame
        import prepare_rider
        from prepare_town_tiles import _bird_frames
        a = self.a
        for way in ("left", "up"):
            for beat in range(4):
                name = f"ride-{way}-{beat}"
                art = pygame.image.load(str(a.emeric.folder / f"{name}.png"))
                self.assertEqual((a.emeric.picture(name).width(), a.emeric.picture(name).height()), art.get_size())
                sheet = pygame.image.load(str(a.windehus.assets / "field-cast" / f"{townsfolk.sheet(a.windehus.assets, 'emeric')}.png"))
                head = sheet.subsurface((0, prepare_rider.ROWS[way] * 24, 16, 9))
                x, y = prepare_rider.SADDLE[way]
                rise = prepare_rider.stride(way, beat)[1]
                left, top = x * 3 - 16, prepare_rider.HEADROOM + (y - rise) * 3 - prepare_rider.HIPS * 2
                for dx in range(16):
                    for dy in range(9):
                        if head.get_at((dx, dy))[3] > 200:
                            self.assertEqual({tuple(art.get_at((left + 2 * dx + i, top + 2 * dy + j))) for i in range(2) for j in range(2)},
                                             {tuple(head.get_at((dx, dy)))}, (name, dx, dy))
        w = a.windehus
        w.enter()
        for frame in range(3):
            hitched, pen = a.emeric.picture(f"right-{frame}"), w.sprite(f"sheepbird-right-{frame}")
            self.assertEqual((hitched.width(), hitched.height()), (pen.width(), pen.height()))
            self.assertEqual(set(prepare_rider.claret("right", frame)), set(prepare_rider.pixels(_bird_frames()["right", frame])))

    def test_he_rides_along_the_road_round_the_corner_and_out_at_the_top(self):
        rider = self.a.emeric
        rider.start = 30
        path = [rider._path(tiles / 4) for tiles in range(400)]
        seen = [spot for spot in path if spot]
        self.assertEqual({way for _, _, way in seen}, {"left", "up"})
        self.assertTrue(all((abs(b[0] - a[0]) + abs(b[1] - a[1])) <= .51 for a, b in zip(seen, seen[1:])))
        self.assertIsNone(path[-1])


class ArrivalTests(EmericCase):
    def arrive(self):
        w = self.a.windehus
        w.enter()
        x, y = self.a._world_tile()
        started = w.on_step((x, y - 1))
        return started, self.everything() if started else []

    def test_the_view_goes_up_the_hill_to_the_bird_once(self):
        self.story[E.SEEN] = True
        started, said = self.arrive()
        self.assertTrue(started)
        self.assertIn("maroon bird is tied outside the red house", str(said))
        self.assertIn("So he's in the red house", str(said))
        self.assertIsNone(self.a.stage.camera)
        self.assertSaves()
        self.assertFalse(self.arrive()[0])

    def test_somebody_who_never_saw_him_go_by_is_told_who_he_is(self):
        said = str(self.arrive()[1])
        self.assertIn("Who's Emeric?", said)
        self.assertTrue(self.story[E.SEEN])                               # so he doesn't ride past after that
        self.assertFalse(self.a.emeric.on_step((17, 18)))

    def test_claret_stands_by_the_house_and_the_street_goes_past_her(self):
        w = self.a.windehus
        w.enter()
        for tile in E.TIED_UP:
            self.assertFalse(w.map.walkable((tile[0] + .5) * TILE, (tile[1] + .5) * TILE))
            self.assertTrue(w.map.walkable((tile[0] + .5) * TILE, (tile[1] + 1.5) * TILE))
        self.place((E.HITCHED[0], E.HITCHED[1] + 1), "up")
        self.assertEqual(w.hint(E.HITCHED), "TALK")
        self.a._activate()
        self.assertIn("decides you haven't brought anything", self.words())


class RedHouseTests(EmericCase):
    def setUp(self):
        super().setUp()
        a = self.a
        self.story.update(rider_seen=True, rider_home=True)
        a.party[0]["level"] = a.party[1]["level"] = 20
        a.gold = 2500
        self.assertTrue(bindings.bind(a.party[0], "Seer"))
        self.assertTrue(bindings.bind(a.party[1], "Corsair"))
        w = a.windehus
        w.enter()
        w.enter_room(E.HOUSE, next(door for door, room in w.entrances.items() if room == E.HOUSE))
        spot = townsfolk.BY_KEY["emeric"].tile
        self.place((spot[0], spot[1] + 2), "up")

    def meet(self):
        self.a._activate()
        return self.read()

    def pick(self, direction, times=1):
        for _ in range(times):
            self.a.emeric.navigate(None, 0)
            self.a.emeric.navigate(direction, 0)

    def test_his_house_is_a_room_like_the_others_with_him_behind_the_glass(self):
        room = windehus_rooms.ROOMS[E.HOUSE]
        self.assertIn("counter-glass", [name for name, *_ in room.things])
        self.assertFalse(any("chest" in name or "ladder" in name for name, *_ in room.things))
        self.assertEqual(self.a.windehus.hint(self.a._facing_tile()), "TALK")

    def test_the_first_time_he_explains_and_after_that_he_asks(self):
        said = str(self.meet())
        for part in ("It's a knot", "goes back to the stone", "It sleeps", "100 gold for every level", "Every time."):
            self.assertIn(part, said)
        self.assertEqual(self.a.screen, "level_choice")
        self.a.emeric.decline()
        self.read()
        self.assertEqual(self.a.screen, "game")
        again = self.meet()
        self.assertEqual([line for _, line in again], ["Back again. Who is it this time?"])

    def test_undoing_one_costs_what_it_says_and_leaves_the_other(self):
        a = self.a
        self.meet()
        self.assertEqual([person and person["name"] for person in a.emeric.rows()], ["Retri", "Temur", None])
        self.pick("down")
        a._activate()
        self.assertIn("Temur, then. Corsair. Are you certain?", str(self.read()))
        self.assertEqual((a.screen, a.emeric.choice), ("level_choice", 1))      # it starts on leaving well alone
        self.assertEqual((a.gold, current_job(a.party[1])), (2500, "Corsair"))
        self.pick("up")
        a._activate()
        self.assertIn("Temur is unbound", str(self.read()))
        self.assertEqual((a.gold, [current_job(person) for person in a.party]), (500, ["Seer", None]))
        self.assertEqual(a.screen, "game")
        self.assertSaves()

    def test_not_enough_gold_changes_nothing(self):
        a = self.a
        a.gold = 1999
        self.meet()
        a._activate()
        self.assertIn("That's 2000 gold, and you have 1999", str(self.read()))
        self.assertEqual((a.gold, current_job(a.party[0]), a.screen), (1999, "Seer", "game"))

    def test_backing_out_at_either_question_changes_nothing(self):
        a = self.a
        self.meet()
        a._back()
        self.read()
        self.assertEqual(a.screen, "game")
        self.meet()
        a._activate()
        self.read()
        a._back()
        self.read()
        self.assertEqual((a.gold, current_job(a.party[0]), a.screen, a.emeric.asking), (2500, "Seer", "game", None))

    def test_the_mouse_picks_a_row_and_nothing_outside_them(self):
        self.meet()
        rider = self.a.emeric
        self.assertEqual([rider.pick_at(400, E.ROW_TOP + n * E.ROW_STEP) for n in range(4)], [0, 1, 2, None])
        self.assertIsNone(rider.pick_at(20, E.ROW_TOP))

    def test_a_party_with_nothing_to_undo_is_told_so(self):
        for person in self.a.party:
            bindings.undo(person)
        said = str(self.meet())
        self.assertIn("none of you is bound to anything", said)
        self.assertEqual(self.a.screen, "game")

    def test_the_stone_says_what_they_know_about_getting_out_of_it(self):
        self.assertEqual(E.undoing({}), "It holds.")
        self.assertIn("if you can find him", E.undoing({E.SEEN: True}))
        self.assertIn("red house in Windehus", E.undoing({E.SEEN: True, E.MET: True}))


if __name__ == "__main__":
    unittest.main()
