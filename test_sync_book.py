"""The Sync book: every stone in the game, with ?? for whatever nobody has found (sync_book.py, class_page.py)."""
import unittest

import class_page
import sync_book as S
from classes import BLUE_STONE, JOBS, NOKTAKORO, SENBRANKA, STONE_PATHS, current_job
from research import moves_for
from test_story_scenes import StoryCase


class SyncBookTests(StoryCase):
    def open(self, **found):
        a = self.a
        a.astral_sync = found.pop("blue", False)
        self.story.update(found)
        a._open_sync_book()
        self.book = a.astral_page
        self.assertIsInstance(self.book, S.SyncBook)

    def texts(self):
        c = self.a.canvas
        return [c.itemcget(item, "text") for item in c.find_all() if c.type(item) == "text" and c.itemcget(item, "state") != "hidden"]

    def test_with_nothing_found_every_stone_is_there_and_every_one_is_a_question(self):
        self.open()
        self.assertGreaterEqual(self.texts().count(S.UNKNOWN), len(S.STONES))
        shown = " ".join(self.texts()).upper()
        for name in (*JOBS, "Ondastela", "Noktakoro", "Senbranka", "Granina"):
            self.assertNotIn(name.upper(), shown)

    def test_a_stone_opens_when_it_is_found_and_the_others_keep_their_secrets(self):
        self.open(blue=True)
        shown = " ".join(self.texts()).upper()
        for job in STONE_PATHS[BLUE_STONE]:
            self.assertIn(job.upper(), shown)
        for job in (*STONE_PATHS[NOKTAKORO], *STONE_PATHS[SENBRANKA]):
            self.assertNotIn(job.upper(), shown)

    def test_what_counts_as_finding_each_of_them(self):
        a = self.a
        self.assertEqual(S.found_stones(a), set() if not a.astral_sync else {BLUE_STONE})
        a.astral_sync = True
        self.story.update(black_stone_attuned=True, white_stone_seen=True, waterway={"boss": True})
        self.assertEqual(S.found_stones(a), set(S.STONES))
        self.story["waterway"] = None

    def test_the_red_clue_waits_for_tobins_explanation(self):
        for explained in (False, True):
            self.open(waterway={"boss": True}, call_stone_lead=explained)
            self.book.click(S.CARD_X + 5, S.CARD_TOP + S.CARD_STEP * list(S.STONES).index(S.GRANINA) + 5)
            shown = " ".join(self.texts()).lower()
            self.assertEqual("granina" in shown, explained)
            self.assertEqual("call stone" in shown, explained)
            self.assertEqual("vetch" in shown, not explained)
            self.a._back()

    def test_all_four_cards_keep_clear_of_their_frames_and_labels(self):
        self.open(blue=True, black_stone_attuned=True, white_stone_seen=True, waterway={"boss": True}, call_stone_lead=True)
        book, c = self.book, self.a.canvas
        heights = []
        for index, (key, (name, _, _)) in enumerate(S.STONES.items()):
            with self.subTest(stone=name):
                art, shape = book.card_pictures[key], book.card_shapes[key]
                self.assertEqual((art.width(), art.height()), (64, 64))
                self.assertEqual((shape.width(), shape.height()), (64, 64))
                pixels = [(x, y) for y in range(64) for x in range(64) if not art.transparency_get(x, y)]
                self.assertEqual(pixels, [(x, y) for y in range(64) for x in range(64)
                                          if not shape.transparency_get(x, y)])
                self.assertEqual(len({shape.get(x, y) for x, y in pixels}), 1)
                xs, ys = zip(*pixels)
                self.assertLessEqual(abs(min(xs) + max(xs) - 63), 1)
                self.assertLessEqual(abs(min(ys) + max(ys) - 63), 1)
                heights.append(max(ys) - min(ys) + 1)
                top = S.CARD_TOP + index * S.CARD_STEP
                items = c.find_withtag(book.TAG)
                icon = next(i for i in items if c.type(i) == "image" and c.itemcget(i, "image") == str(c._image(art)))
                label = next(i for i in items if c.type(i) == "text" and c.itemcget(i, "text") == name.upper())
                self.assertEqual(c.coords(icon)[0], S.CARD_X + S.CARD_W // 2)
                y = c.bbox(icon)[1]
                self.assertGreaterEqual(y + min(ys) - top, 8)
                self.assertLess(y + max(ys), c.bbox(label)[1])
                self.assertLessEqual(c.bbox(label)[3], top + S.CARD_H - 3)
                book.click(S.CARD_X + 5, top + 5)
                self.assertEqual(book.stone, key)
        self.assertGreaterEqual(min(heights), 50)
        self.assertLessEqual(max(heights) - min(heights), 4)
        self.assertGreaterEqual(S.CARD_STEP - S.CARD_H, 8)

    def test_it_is_only_for_reading(self):
        self.open(blue=True)
        before = [current_job(person) for person in self.a.party]
        for _ in range(3):
            self.a._activate()
        self.assertEqual([current_job(person) for person in self.a.party], before)
        self.a._back()
        self.assertEqual(self.a.screen, "game")

    def test_every_class_fits_on_its_page(self):
        self.open(blue=True, black_stone_attuned=True, white_stone_seen=True)
        c = self.a.canvas
        self.assertEqual(set(class_page.NOTES), set(JOBS))
        for job in JOBS:
            for person in self.a.party:
                c.delete("fits")
                class_page.panel(c, "fits")
                class_page.draw(c, self.a._font, "fits", job, person, None)
                for item in c.find_withtag("fits"):
                    if c.type(item) == "text":
                        left, top, right, bottom = c.bbox(item)
                        self.assertTrue(class_page.LEFT <= left and right <= class_page.RIGHT and class_page.TOP <= top
                                        and bottom <= class_page.BOTTOM + 2, (job, c.itemcget(item, "text"), c.bbox(item)))
                shown = " ".join(c.itemcget(item, "text") for item in c.find_withtag("fits") if c.type(item) == "text")
                for ability in moves_for(job):
                    self.assertIn(ability.name, shown)
        c.delete("fits")


if __name__ == "__main__":
    unittest.main()
