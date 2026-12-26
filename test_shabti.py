"""The dead soldier in the Feeding Tunnels and the shabti he was holding: where he is, what is said, that
it is found once and kept, and that a journey from before it, or past the lair, can still have it."""
from collections import deque
from pathlib import Path
import tempfile
import unittest

import pygame

import depths as D
import hushwood as H
import prepare_shabti
import shabti
import story_items
from save_game import SaveError, capture, validate
from test_story_scenes import StoryCase

ASSETS = Path(__file__).resolve().parent / "assets"
BEFORE_HIM = (D.DEN_SOLDIER[0][0], D.DEN_SOLDIER[0][1] + 1)


class ShabtiCase(StoryCase):
    def setUp(self):
        super().setUp()
        self.a._change_area(False)
        self.a.in_chamber = False
        self.story["den_unsealed"] = True

    def words(self):
        """Read to the end; whatever was said, and whether the figure was up while it was."""
        said, up = [], False
        a, c = self.a, self.a.canvas
        while a.dialogue.active:
            said.append(" ".join(c.itemcget(i, "text") for i in c.find_withtag(a.dialogue.TAG) if c.type(i) == "text"))
            up = up or bool(c.find_withtag(shabti.HELD))
            a.dialogue.advance()
        return " ".join(" ".join(said).split()), up

    def ask(self, tile=BEFORE_HIM, face="up"):
        self.place(tile, face)
        self.a._activate()
        return self.words()

    def hint(self):
        self.a._update_interaction_hint()
        c, item = self.a.canvas, self.a.interaction_hint
        return c.itemcget(item, "text").split(" ")[0] if c.itemcget(item, "state") != "hidden" else None

    def reach(self, start):
        seen, queue = {start: None}, deque([start])
        while queue:
            x, y = here = queue.popleft()
            for tile in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if tile not in seen and self.a._can_walk_world((tile[0] + .5) * 16, (tile[1] + .5) * 16):
                    seen[tile] = here
                    queue.append(tile)
        return seen


class FindingTests(ShabtiCase):
    def test_it_is_found_once_and_kept(self):
        self.assertFalse(shabti.carried(self.story))
        self.assertNotIn("Shabti", story_items.carried(self.a))
        said, up = self.ask()
        for words in ("A soldier, or what's left of one", "Something's shining", "Received the Shabti", "waiting for somebody"):
            self.assertIn(words, said)
        self.assertTrue(up)
        self.assertFalse(self.a.canvas.find_withtag(shabti.HELD))
        self.assertTrue(shabti.carried(self.story))
        self.assertIn("Shabti", story_items.carried(self.a))
        said, up = self.ask()
        self.assertIn("Rest easy", said)
        self.assertNotIn("Received", said)
        self.assertFalse(up)

    def test_seren_knows_what_it_is(self):
        self.story["hushwood"] = {"entered": True, "rested": True, "met": True, "seren": "joined"}
        H.recruit(self.a)
        said, _ = self.ask()
        self.assertIn("answer when the dead are called", said)
        self.assertNotIn("What's he for?", said)

    def test_the_story_page_says_more_once_she_has_joined(self):
        self.ask()
        self.assertIn("seems to be waiting", story_items.carried(self.a)["Shabti"])
        self.story["hushwood"] = {"entered": True, "rested": True, "met": True, "seren": "joined"}
        self.assertIn("Seren says", story_items.carried(self.a)["Shabti"])

    def test_nobody_who_is_away_speaks(self):
        self.a.party = [p for p in self.a.party if p["name"] != "Temur"]
        said, _ = self.ask()
        self.assertNotIn("TEMUR", said)
        self.assertIn("Received the Shabti", said)

    def test_his_shield_by_the_shrine_says_to_look_for_him(self):
        x, y = D.DEN_GEAR
        self.assertIn("Nobody in them", self.ask((x, y + 1))[0])
        self.story["shabti"] = True
        self.assertIn("He won't be back", self.ask((x, y + 1))[0])

    def test_the_menu_page_has_room_for_it(self):
        menu, c = self.a.game_menu, self.a.canvas
        self.story["shabti"] = True
        self.a._toggle_game_menu()
        menu.activate()
        menu._set_item_tab("story")
        for seren in ("", "joined"):
            self.story["hushwood"] = {"entered": True, "rested": True, "met": True, "seren": seren}
            entries = menu._item_entries()
            menu.item_index = [name for name, _ in entries].index("Shabti")
            menu.draw()
            texts = {c.itemcget(i, "text"): c.bbox(i) for i in c.find_withtag(menu.TAG) if c.type(i) == "text"}
            about = dict(entries)["Shabti"]
            self.assertIn(about, texts)
            self.assertLess(texts[about][2], 905)
            self.assertLess(texts[about][3], 380)
        self.assertIsNotNone(menu._supply_photo("Shabti"))


class PlaceTests(ShabtiCase):
    def test_nobody_stands_on_him(self):
        self.assertEqual(len(D.DEN_SOLDIER), 2)
        for tile in D.DEN_SOLDIER:
            self.assertIn(tile, D.FEEDING_TUNNELS)
            self.place((tile[0], tile[1] + 1), "up")
            self.assertEqual(self.hint(), "INSPECT")
            self.step("up", 2)
            self.assertEqual(self.a._world_tile(), (tile[0], tile[1] + 1))

    def test_he_is_off_the_way_down_but_can_be_reached(self):
        for cleared in (False, True):
            self.story["den_cleared"] = cleared
            self.place(D.DEN_ENTRY)
            seen = self.reach(D.DEN_ENTRY)
            self.assertIn(BEFORE_HIM, seen)
            tile = D.BROOD_DOOR[0]
            while tile:
                self.assertGreaterEqual(abs(tile[0] - BEFORE_HIM[0]) + abs(tile[1] - BEFORE_HIM[1]), 4, tile)
                tile = seen[tile]

    def test_he_is_drawn_only_in_the_lair_and_catches_the_light_until_it_is_gone(self):
        a, him = self.a, self.a.den_soldier
        state = lambda: a.canvas.itemcget(him.item, "state")
        self.place(BEFORE_HIM, "up")
        self.assertEqual(state(), "normal")
        shown = set()
        for beat in range(len(shabti.GLINT)):
            him.animate((beat + .5) * shabti.GLINT_BEAT)
            shown.add(him.frames.index(him.shown))
        self.assertEqual(shown, {0, 1, 2})
        self.story["shabti"] = True
        him.animate(0)
        self.assertIs(him.shown, him.empty)
        a._change_area(True)
        self.assertEqual(state(), "hidden")

    def test_the_figure_is_held_up_clear_of_him(self):
        a, c = self.a, self.a.canvas
        self.place(BEFORE_HIM, "up")
        a._activate()
        while not c.find_withtag(shabti.HELD):
            a.dialogue.advance()
        self.case.tick()
        slot, him = c.bbox(shabti.HELD), c.coords(a.den_soldier.item)
        head = min(y for y in range(32) for x in range(32) if a.den_soldier.empty.get(x * 3, y * 3) != (0, 0, 0)
                   and not a.den_soldier.empty.transparency_get(x * 3, y * 3))
        self.assertLessEqual(slot[3], him[1] - (32 - head) * 3 + 6)
        self.assertGreater(slot[1], 0)


class SavingTests(ShabtiCase):
    def test_it_survives_a_save_and_older_journeys_still_load(self):
        self.place(BEFORE_HIM, "up")
        old = capture(self.a)
        self.assertNotIn("shabti", old["cave_story"])
        self.a._load_journey(validate(old))
        self.assertFalse(shabti.carried(self.story))
        self.ask()
        state = capture(self.a)
        self.a._load_journey(validate(old))
        self.a._load_journey(validate(state))
        self.assertTrue(shabti.carried(self.story))
        state["cave_story"]["shabti"] = "yes"
        with self.assertRaises(SaveError):
            validate(state)

    def test_a_save_made_where_he_sits_now_wakes_by_the_shrine(self):
        self.place(BEFORE_HIM, "up")
        x, y = D.DEN_SOLDIER[1]
        self.a._load_journey(validate(dict(capture(self.a), x=(x + .5) * 16, y=(y + .5) * 16)))
        self.assertEqual(self.a._world_tile(), (D.DEN_SHRINE[0], D.DEN_SHRINE[1] + 1))


class ArtTests(unittest.TestCase):
    def test_the_pictures_are_the_ones_the_script_draws(self):
        with tempfile.TemporaryDirectory() as folder:
            prepare_shabti.main(folder)
            made = sorted(Path(folder).rglob("*.png"))
            self.assertEqual(len(made), 5)
            for path in made:
                ours = pygame.image.load(str(ASSETS / path.relative_to(folder)))
                self.assertEqual(ours.get_size(), (32, 32))
                self.assertEqual(pygame.image.tobytes(ours, "RGBA"), pygame.image.tobytes(pygame.image.load(str(path)), "RGBA"))


if __name__ == "__main__":
    unittest.main()
