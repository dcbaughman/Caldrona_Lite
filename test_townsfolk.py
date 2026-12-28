"""Windehus's people: they have somewhere to stand and something to say, nobody is there without a
picture, and pictures from outside come in at the game's size."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest
from unittest.mock import patch

import pygame

import emeric
from grassland import FROM_TOWN
import import_townsfolk as I
import roost
import townsfolk as F
import waterway_map
import windehus
import windehus_rooms as R
import windehus_town
from test_story_scenes import CLEAN, StoryCase

ASSETS = Path(__file__).resolve().parent / "assets"
MAGENTA = (255, 0, 255)


class PeopleTests(unittest.TestCase):
    def test_everybody_has_a_clear_spot_and_the_town_still_joins_up_round_them(self):
        sizes = {k: tuple(v[2:]) for k, v in json.loads((ASSETS / "town" / "tileset.json").read_text()).items()}
        street = windehus.floor(sizes) - emeric.TIED_UP
        residents = [p for p in F.PEOPLE if p.where == F.STREET]
        taken = {p.tile for p in residents}
        self.assertEqual(len(taken), len(residents))
        self.assertEqual(len(taken), 10)
        # Even with the full length of each walk occupied, every other
        # reachable tile must still be accessible to the party.
        for key, (end, _, _) in F.ROUTES.items():
            x, y = F.BY_KEY[key].tile
            route = {(i, y) for i in range(x + 1, end + 1)}
            self.assertTrue(route and taken.isdisjoint(route), key)
            taken.update(route)
        self.assertLessEqual(taken, street)
        available = street - taken
        seen, todo = {windehus.ARRIVAL}, [windehus.ARRIVAL]
        while todo:
            x, y = todo.pop()
            for t in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if t in available and t not in seen:
                    seen.add(t)
                    todo.append(t)
        whole, todo = {windehus.ARRIVAL}, [windehus.ARRIVAL]
        while todo:
            x, y = todo.pop()
            for t in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if t in street and t not in whole:
                    whole.add(t)
                    todo.append(t)
        self.assertEqual(seen, whole - taken)
        for person in F.PEOPLE:
            if person.where not in (F.STREET, F.PORT):
                self.assertIn(person.tile, R.ROOMS[person.where].npc_spots.values(), person.key)

    def test_everybody_has_something_to_say_whatever_has_happened(self):
        self.assertEqual(len(F.BY_KEY), len(F.PEOPLE))
        for person in F.PEOPLE:
            self.assertEqual(set(person.says), {F.FOUL, F.CLEAR, F.UPRIVER} if person.key not in ("quest_giver", "fenn", "emeric") else set(), person.key)
            self.assertTrue(all(isinstance(lines, tuple) for lines in person.says.values()), person.key)   # one line needs its comma
            self.assertTrue(all(line and len(line) < 160 for lines in person.says.values() for line in lines))
        self.assertEqual([F.mood(*s) for s in ((False, None), (True, None), (True, True))], [F.FOUL, F.CLEAR, F.UPRIVER])

    def test_orrins_list_names_what_is_still_to_be_done(self):
        story = {}
        said = lambda clear=True: " ".join(F.the_list(story, clear))
        self.assertIn("drain arch", said(False))
        self.assertIn("Rando's got the particulars", said())
        story["workings"] = {"stage": "started"}
        self.assertIn("holding the rope", said())
        story["workings"] = {"stage": "complete"}
        self.assertIn("working up to something", said())
        story["brothers_asked"] = True
        self.assertIn("the list done", said())
        story["towpath_dregs_fled"] = True
        self.assertIn("a door up the bluff", said())
        story["tomb"] = {"done": True}
        self.assertIn("the list done", said())

    def test_every_resident_has_a_sheet_and_portrait(self):
        here = {p.key for where in (F.STREET, F.PORT, *R.ROOMS) for p in F.arrived(ASSETS, where)}
        self.assertEqual(here, set(F.BY_KEY))
        for key in here:
            face = pygame.image.load(ASSETS / "portraits/cast" / f"{key}.png")
            self.assertEqual(face.get_size(), (128, 128), key)

    def test_the_brief_covers_everybody(self):
        brief = (ASSETS / "town" / "people" / "README.md").read_text(encoding="utf-8")
        for person in F.PEOPLE:
            self.assertIn(f"`{person.key}.png`", brief)
            self.assertIn(person.looks, brief)
        self.assertTrue((ASSETS / "town" / "people" / "style-reference.png").is_file())


class StandingInTownTests(StoryCase):
    def test_portraits_and_lines_at_the_well_pen_ridge_and_inn(self):
        a, c = self.a, self.a.canvas
        a.windehus.enter()
        for key in ("neighbour", "elder", "shepherd", "millhand", "seamstress", "fiddler"):
            p = F.BY_KEY[key]
            with self.subTest(key=key):
                below = p.tile[0], p.tile[1] + 1
                if p.where == F.STREET:
                    self.place(below, "up")
                else:
                    self.room(p.where, below, "up")
                a._activate()
                images = [c.itemcget(i, "image") for i in c.find_withtag(a.dialogue.TAG) if c.type(i) == "image"]
                face = a.dialogue.portrait(ASSETS / "portraits/cast" / f"{key}.png", None)
                self.assertIn(str(c._image(face)), images)
                pages = self.read()
                self.assertEqual({label for label, _ in pages}, {p.name.upper()})
                self.assertEqual(" ".join(words for _, words in pages), " ".join(p.says[F.FOUL]))

    def test_bett_yields_to_the_party_and_stops_on_the_tile_addressed(self):
        a, w = self.a, self.a.windehus
        w.enter()
        bett = w.walks["neighbour"]
        x, y = home = bett.tile
        near = x + 1, y
        self.place(near, "left")
        bett.wait = 0
        w.animate(100)
        w.animate(100.05)
        self.assertIsNone(bett.next)
        self.place((x + 1, y + 2), "up")
        self.place((x + 1, y + 1), "up")
        w.animate(100.10)
        self.assertEqual(bett.next, near)
        self.assertTrue(w.at_person(home) and w.at_person(near))
        a._activate()
        self.assertEqual(bett.tile, near)
        self.assertFalse(w.at_person(home))
        self.assertEqual(a.dialogue_actors["bett"][1], near)
        for i in range(40):
            w.animate(101 + i * .05)
        self.assertEqual(bett.tile, near)
        self.assertIsNone(bett.next)
        self.assertEqual(self.read()[0][0], "BETT")
        for i in range(50):
            w.animate(104 + i * .05)
        self.assertEqual(bett.tile, (bett.end, y))
        for i in range(130):
            w.animate(107 + i * .05)
        self.assertEqual(bett.tile, home)
        self.assertEqual(bett.facing, F.BY_KEY["neighbour"].facing)
        self.room("inn", (14, 10), "up")
        self.assertFalse(w.walks)
        self.assertNotIn("bett", a.dialogue_actors)

    def test_talking_over_the_counter(self):
        for room, tile in (("inn", (2, 6)), ("weapons", (8, 6)), ("armour", (9, 7)), ("goods", (8, 6))):
            with self.subTest(room=room):
                self.room(room, tile, "up")
                self.a._update_interaction_hint()
                self.assertIn("TALK", self.a.canvas.itemcget(self.a.interaction_hint, "text"))
                self.a._activate()
                person = next(p for p in F.PEOPLE if p.where == room and p.key != "innkeep")
                self.assertEqual(self.read()[0][0], person.name.upper())
                counter = {"weapons": "arms_shop", "armour": "arms_shop", "goods": "shop"}
                self.assertEqual(self.a.screen, counter.get(room, "game"))
                if self.a.screen != "game":
                    self.a._back()

    def test_people_block_the_way_turn_to_talk_and_turn_back(self):
        a, w = self.a, self.a.windehus
        w.enter()
        who = F.BY_KEY["neighbour"]
        x, y = who.tile
        self.place((x, y + 1), "up")
        self.step("up")
        self.assertEqual(a._world_tile(), (x, y + 1))
        item, faces = w.folk[who.tile][1], w.folk_faces["neighbour"]
        a._activate()
        self.assertEqual(a.canvas.itemcget(item, "image"), str(faces["down"]))
        # The callback turns Bett back around. This is still an optional chat.
        a._flush_pending_music(1)
        self.assertFalse(a._dialogue_quiet)
        self.read()
        self.assertEqual(a.canvas.itemcget(item, "image"), str(faces[who.facing]))
        w.leave(FROM_TOWN)
        self.assertFalse(w.folk)
        self.assertNotIn("bett", a.dialogue_actors)

    def test_what_they_say_follows_the_well_and_the_road(self):
        self.a.windehus.enter()
        who = F.BY_KEY["neighbour"]
        self.place((who.tile[0], who.tile[1] + 1), "up")
        for change, how in ((None, F.FOUL), ("water", F.CLEAR), ("road", F.UPRIVER)):
            if change == "water":
                self.water(**CLEAN)
            elif change == "road":
                self.story["call_stone_lead"] = True
            self.a._activate()
            self.assertIn(who.says[how][0][:30], self.words())
            self.read()

    def test_wick_has_only_the_birds_on_his_mind_once_they_are_taken(self):
        self.a.windehus.enter()
        self.place((F.BY_KEY["child"].tile[0], 30), "down")
        self.a._activate()
        self.assertIn(F.BY_KEY["child"].says[F.FOUL][0][:30], self.words())
        self.read()
        self.water(**CLEAN)
        self.a._activate()
        self.assertIn(roost.WICK["robbed"][0][:30], self.words())
        self.read()
        self.story["roost"] = {**roost.fresh(), "stage": "licensed", "posts": ["windehus"]}
        self.a._activate()
        self.assertIn(roost.WICK["home"][0][:30], self.words())


class NobodyWithoutAPictureTests(StoryCase):
    def test_an_empty_folder_leaves_the_town_as_it_was(self):
        with patch.object(F, "arrived", lambda assets, where: []):
            self.a.windehus.enter()
            self.assertFalse(self.a.windehus.folk)
            x, y = F.BY_KEY["elder"].tile
            self.place((x, y + 1), "up")
            self.step("up")
            self.assertEqual(self.a._world_tile(), (x, y))

    def test_only_those_with_a_sheet_have_arrived(self):
        with TemporaryDirectory() as tmp:
            (Path(tmp) / "field-cast").mkdir()
            (Path(tmp) / "field-cast" / "elder.png").write_bytes(b"")
            self.assertEqual([p.key for p in F.arrived(Path(tmp), F.STREET)], ["elder"])
            self.assertEqual(F.arrived(Path(tmp), "inn"), [])

    def test_a_stand_in_serves_until_the_real_picture_comes(self):
        with TemporaryDirectory() as tmp:
            cast = Path(tmp) / "field-cast"
            cast.mkdir()
            self.assertIsNone(F.sheet(Path(tmp), "smith"))
            (cast / "smith-stand-in.png").write_bytes(b"")
            self.assertEqual(F.sheet(Path(tmp), "smith"), "smith-stand-in")
            self.assertEqual([p.name for p in F.arrived(Path(tmp), "weapons")], ["Harl"])
            (cast / "smith.png").write_bytes(b"")
            self.assertEqual(F.sheet(Path(tmp), "smith"), "smith")


class ImportTests(unittest.TestCase):
    """Known sprites, blown up the way a generator draws them, brought back."""
    @classmethod
    def setUpClass(cls):
        pygame.init()

    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.cast, self.faces = self.folder / "cast", self.folder / "faces"
        self.cast.mkdir(), self.faces.mkdir()
        for name in ("korward", "merren"):
            (self.cast / f"{name}.png").write_bytes((ASSETS / "field-cast" / f"{name}.png").read_bytes())
        self.said = []

    @staticmethod
    def pose(name, row, column=0):
        return pygame.image.load(str(ASSETS / "field-cast" / f"{name}.png")).subsurface((column * 16, row * 24, 16, 24))

    def draw(self, name, cells, across, k=20, ground=MAGENTA):
        down = -(-len(cells) // across)
        s = pygame.Surface((across * 24 * k, down * 30 * k), pygame.SRCALPHA)
        if ground:
            s.fill(ground)
        for i, (row, column) in enumerate(cells):
            s.blit(pygame.transform.scale(self.pose(name, row, column), (16 * k, 24 * k)), ((i % across * 24 + 4) * k, (i // across * 30 + 3) * k))
        return s

    def bring(self, key, picture):
        pygame.image.save(picture, str(self.folder / f"{key}.png"))
        return I.bring_in(self.folder, self.cast, self.faces, keys=[key.removesuffix("-portrait")], say=self.said.append)

    def same(self, key, row, source, source_row=None, mirrored=False):
        out = pygame.image.load(str(self.cast / f"{key}.png")).subsurface((0, row * 24, 16, 24))
        want = self.pose(source, row if source_row is None else source_row)
        want = pygame.transform.flip(want, True, False) if mirrored else want
        return max(sum((a.get_at((x, y))[3] > 127) == (b.get_at((x + dx, y))[3] > 127)
                       and (a.get_at((x, y))[3] < 128 or I.far(a.get_at((x, y))[:3], b.get_at((x + dx, y))[:3]) < 40)
                       for x in range(1, 15) for y in range(24)) / (14 * 24)
                   for a, b in ((want, out),) for dx in (-1, 0, 1))

    def test_three_poses_make_a_sheet_the_game_can_use(self):
        self.assertEqual(self.bring("smith", self.draw("merren", ((0, 0), (1, 0), (3, 0)), 3)), ["smith"])
        sheet = pygame.image.load(str(self.cast / "smith.png"))
        self.assertEqual(sheet.get_size(), (144, 96))
        for row in (0, 1, 3):
            self.assertGreater(self.same("smith", row, "merren"), .97)
        self.assertGreater(self.same("smith", 2, "merren", 1, mirrored=True), .97)
        for row in range(4):                                             # everybody stands on the bottom row
            self.assertTrue(any(sheet.get_at((x, row * 24 + 23))[3] for x in range(16)))
        self.assertTrue((self.folder / "preview.png").is_file())

    def test_other_layouts_and_grounds(self):
        four = [(row, 0) for row in range(4)]
        walk = [(row, column) for row in range(4) for column in (1, 0, 5)]
        for key, picture in (("baker", self.draw("larvel", four, 4, ground=None)), ("elder", self.draw("larvel", four, 2, 17, (0, 255, 0))),
                             ("child", self.draw("larvel", walk, 3, 13, (250, 250, 250)))):
            with self.subTest(key=key):
                self.assertEqual(self.bring(key, picture), [key], self.said)
                for row in range(4):
                    self.assertGreater(self.same(key, row, "larvel"), .9, row)

    def test_the_games_own_sheet_comes_through_untouched(self):
        whole = pygame.image.load(str(ASSETS / "field-cast" / "hesk.png"))
        self.bring("smith", pygame.transform.scale(whole, (144 * 4, 96 * 4)))
        out = pygame.image.load(str(self.cast / "smith.png"))
        self.assertEqual(pygame.image.tobytes(out, "RGBA"), pygame.image.tobytes(whole, "RGBA"))

    def test_a_figure_with_no_outline_is_given_one(self):
        s = pygame.Surface((900, 700))
        s.fill(MAGENTA)
        for i in range(3):
            pygame.draw.rect(s, (200, 150, 110), (70 + i * 290, 60, 200, 240))
            pygame.draw.rect(s, (60, 110, 160), (90 + i * 290, 300, 160, 330))
        self.bring("baker", s)
        out = pygame.image.load(str(self.cast / "baker.png"))
        rim = [out.get_at((x, y))[:3] for y in range(24) for x in range(16) if out.get_at((x, y))[3]
               and any(not (0 <= x + a < 16 and 0 <= y + b < 24) or not out.get_at((x + a, y + b))[3] for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
        self.assertGreater(rim.count(I.INK) / len(rim), .95)

    def test_what_it_cant_read_is_refused_in_words_and_nothing_is_written(self):
        self.assertEqual(self.bring("smith", self.draw("hesk", ((0, 0), (1, 0)), 2)), [])
        self.assertIn("I found 2 figures", " ".join(self.said))
        self.assertEqual(self.bring("baker", pygame.Surface((300, 300))), [])
        self.assertFalse((self.cast / "smith.png").exists() or (self.cast / "baker.png").exists())
        (self.folder / "blacksmith.png").write_bytes((self.folder / "smith.png").read_bytes())
        I.bring_in(self.folder, self.cast, self.faces, say=self.said.append)
        self.assertIn("blacksmith: I don't know who that is", " ".join(self.said))

    def test_a_portrait_lands_on_the_casts_teal(self):
        face = pygame.image.load(str(ASSETS / "portraits" / "cast" / "merren.png"))
        self.assertEqual(self.bring("smith-portrait", pygame.transform.scale(face, (1024, 1024))), ["smith"])
        out = pygame.image.load(str(self.faces / "smith.png"))
        self.assertEqual(pygame.image.tobytes(out, "RGB"), pygame.image.tobytes(face, "RGB"))


if __name__ == "__main__":
    unittest.main()
