"""The Keepers' Tomb (tomb.py, tomb_map.py, seal.py): up the steps from the towpath, past four seals.

The map is one piece once the seals are open, and each seal shuts off everything behind it. Every
glyph a seal wants is taught by a stone the party can reach before that seal, and what to set is
written on a wall it can reach too. The pictures cover the map and keep the floor lit and the rock
black. In the game: the stair goes in and out, a rubbing teaches a glyph, a shut seal blocks the
way, the puzzle lights what is right and opens on the answer, the vault ends the visit, the chests
pay out once, nothing attacks, and a journey saved at the shrine picks up there."""
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

import pygame

import Caldrona_Lite as game
import prepare_tomb
import river_key
import test_battle_ui
import tomb_map as M
import towpath
from equipment import CATALOG
from research import initialize_research
from save_game import SaveError, capture, validate
from stats import TEMUR, member
from test_river import reach

TILE = 16
ART = Path(__file__).resolve().parent / "assets" / "tomb"


def setUpModule():
    """These are about a party that hasn't the River Key, whether or not it is being lent for testing."""
    lent = patch.object(river_key, "LENT", False)
    lent.start()
    unittest.addModuleCleanup(lent.stop)


def beside(tile):
    x, y = tile
    return ((x, y + 1), (x - 1, y), (x + 1, y), (x, y - 1))


def ground(open_seals):
    """The floor the party can walk with these seals open."""
    shut = set().union(*(M.seal_tiles(key) for key in M.SEALS if key not in open_seals))
    return M.floor() - shut


class TombMapTests(unittest.TestCase):
    def test_once_every_seal_is_open_the_tomb_is_one_piece(self):
        walk = ground(M.SEALS)
        self.assertEqual(reach(M.ARRIVAL, walk), walk)
        for tile in (*M.STELES, *M.CHESTS, *M.SARCOPHAGUS, *M.TABLET, M.SHRINE):
            self.assertTrue(any(spot in walk for spot in beside(tile)), tile)
        for tile in (*M.NICHES, *M.STRUCK_NICHE, *M.RIVER_DOOR, *(t for tiles, _ in M.MURALS.values() for t in tiles)):
            self.assertIn(tile, walk)                            # read from the floor in front of the wall
            self.assertEqual(M.at(tile[0], tile[1] - 1), M.ROCK)

    def test_each_seal_shuts_off_everything_behind_it(self):
        for n, key in enumerate(M.SEAL_ORDER):
            before = reach(M.ARRIVAL, ground(M.SEAL_ORDER[:n]))
            after = reach(M.ARRIVAL, ground(M.SEAL_ORDER[:n + 1]))
            self.assertTrue(set(M.seal_front(key)) <= before, key)
            self.assertFalse(M.seal_tiles(key) & before, key)
            self.assertGreater(len(after), len(before) + 20, key)

    def test_every_glyph_a_seal_wants_can_be_learned_before_it(self):
        taught = {}
        for tile, word in M.STELES.items():
            self.assertNotIn(word, taught, "one stone a word")
            taught[word] = tile
        self.assertEqual(set(taught), set(M.WORDS))
        for n, key in enumerate(M.SEAL_ORDER):
            before = reach(M.ARRIVAL, ground(M.SEAL_ORDER[:n]))
            for word in M.SEALS[key][2]:
                self.assertIn(word, M.WORDS)
                self.assertTrue(any(spot in before for spot in beside(taught[word])), (key, word))

    def test_what_each_seal_wants_is_written_on_a_wall_before_it(self):
        clues = {"gallery": ("ring", "rest"), "singers": ("law",)}
        for n, key in enumerate(M.SEAL_ORDER):
            before = reach(M.ARRIVAL, ground(M.SEAL_ORDER[:n]))
            for mural in clues.get(key, ()):
                self.assertTrue(set(M.MURALS[mural][0]) <= before, (key, mural))
        odra = next(tile for tile, (name, _) in M.NICHES.items() if name == "Odra")
        self.assertIn(odra, reach(M.ARRIVAL, ground(M.SEAL_ORDER[:3])))
        self.assertIn("SLEEP, MOUNTAIN. WE KEEP THE SONG.", " ".join(M.NICHES[odra][1]))
        self.assertEqual(M.SEALS["vault"][2], ("dorma", "shala", "vela", "kanta"))
        self.assertEqual([M.WORDS[w] for w in M.SEALS["vault"][2]], ["sleep", "mountain", "keep", "song"])
        self.assertIn("NEVER CUT THE SONG", " ".join(M.MURALS["law"][1]))
        self.assertEqual([M.WORDS[w] for w in M.SEALS["singers"][2]], ["never", "cut", "song"])

    def test_the_only_way_out_is_down_the_stair(self):
        walk = ground(M.SEALS)
        self.assertFalse({t for t in walk if t[0] in (0, M.WIDTH - 1) or t[1] in (0, M.HEIGHT - 1)})
        self.assertTrue(all(any(spot in walk for spot in beside(t)) for t in M.WAY_OUT))

    def test_saved_progress_has_to_make_sense(self):
        fresh = M.fresh_progress()
        self.assertTrue(M.valid_progress(fresh))
        whole = dict(fresh, entered=True, done=True, words=list(M.WORDS), seals=list(M.SEAL_ORDER),
                     chests=[key for key, _ in M.CHESTS.values()], read=["ring", "niche:Odra", "struck"])
        self.assertTrue(M.valid_progress(whole))
        for broken in (dict(fresh, seals=["gallery"]), dict(fresh, words=["vela", "vela"]), dict(fresh, words=["arva"]),
                       dict(fresh, done=True), dict(fresh, entered="yes"), dict(fresh, chests=["vault"]),
                       {k: v for k, v in fresh.items() if k != "read"}, "tomb"):
            self.assertFalse(M.valid_progress(broken), broken)


class TombLookTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        cls.ground = pygame.image.load(str(ART / "ground.png"))

    def test_the_pictures_are_there_and_the_size_of_the_map(self):
        self.assertEqual(self.ground.get_size(), (M.WIDTH * TILE, M.HEIGHT * TILE))
        for key in M.SEALS:
            x0, y0, x1, y1 = prepare_tomb.patch_box(key)
            for f in range(5):
                self.assertEqual(pygame.image.load(str(ART / f"seal-{key}-{f}.png")).get_size(), (x1 - x0, y1 - y0))
        for word in M.WORDS:
            for name in (f"stone-{word}", f"stone-{word}-rubbed", f"glyph-{word}", f"glyph-{word}-lit"):
                self.assertTrue((ART / f"{name}.png").exists(), name)
            self.assertEqual(pygame.image.load(str(ART / f"glyph-{word}.png")).get_size(), (M.SOCKET_W, M.SOCKET_H))
        for n in {len(seal[2]) for seal in M.SEALS.values()}:
            self.assertTrue((ART / f"socket-{n}.png").exists())

    def test_the_floor_is_lit_and_the_rock_past_the_walls_is_black(self):
        walk = ground(M.SEALS)
        for x, y in sorted(walk)[::7]:
            r, g, b = self.ground.get_at((x * TILE + 8, y * TILE + 8))[:3]
            self.assertGreater(r + g + b, 60, (x, y))
        deep = [(x, y) for y in range(M.HEIGHT) for x in range(M.WIDTH)
                if all(M.at(x + dx, y + dy) == M.ROCK for dx in (-1, 0, 1) for dy in (-1, 0, 1, 2, 3))]
        for x, y in deep[::9]:
            self.assertEqual(self.ground.get_at((x * TILE + 8, y * TILE + 8))[:3], prepare_tomb.VOID, (x, y))

    def test_each_seal_shut_differs_from_its_gap_open(self):
        for key in M.SEALS:
            shut = pygame.image.load(str(ART / f"seal-{key}-0.png"))
            x0, y0, x1, y1 = prepare_tomb.patch_box(key)
            gap = self.ground.subsurface((x0, y0, x1 - x0, y1 - y0))
            middle = ((x1 - x0) // 2, (y1 - y0) // 2)
            self.assertNotEqual(shut.get_at(middle), gap.get_at(middle), key)
            self.assertEqual(shut.get_at((0, 0)), gap.get_at((0, 0)), key)          # its edge matches the wall


class TombFieldTests(unittest.TestCase):
    def setUp(self):
        self.case = test_battle_ui.BattleIntegrationTests()
        self.case.setUp()
        self.addCleanup(self.case.tearDown)
        a = self.a = self.case.app
        a._play_music, a._play_sfx = Mock(), Mock()
        a.grass_intro_seen = a.route_map = a.cordon_open = True
        a._change_area(True)
        a.party.append(member("Temur", TEMUR))
        initialize_research(a.party[-1])
        a.temur_story = "joined"
        a.encounters.step = Mock(return_value=False)
        a.cave_story.update(call_stone_lead=True, east_trail_open=True, towpath_cut_marker=True,
                            towpath_dregs_fled=True)
        self.town = a.windehus

    @property
    def tomb(self):
        return self.a.windehus.tomb

    def place(self, tile, direction="down"):
        a = self.a
        a.x, a.y = (tile[0] + .5) * TILE, (tile[1] + .5) * TILE
        a.direction = direction
        a._area_step_latch = False
        a._update_world(force=True)

    def step(self, direction):
        self.a.keys = {direction}
        self.a.next_step_at = 0
        self.case.tick()
        self.a._finish_field_step()
        self.a.keys = set()
        self.case.tick()

    def read(self):
        said = []
        for _ in range(200):
            if not self.a.dialogue.active:
                break
            said += [self.a.canvas.itemcget(item, "text") for item in self.a.canvas.find_withtag(self.a.dialogue.TAG)
                     if self.a.canvas.type(item) == "text"]
            self.a._activate()
        return " ".join(said).replace("\n", " ")

    def go_in(self):
        """Along the towpath, up the steps and in at the door."""
        self.town.go_east()
        self.place(towpath.FROM_TOMB, "up")
        self.step("up")
        self.step("up")
        self.assertTrue(self.tomb.inside)

    def face(self, tile):
        walk = self.tomb.floor
        for spot, direction in (((tile[0], tile[1] + 1), "up"), ((tile[0] - 1, tile[1]), "right"),
                                ((tile[0] + 1, tile[1]), "left"), ((tile[0], tile[1] - 1), "down")):
            if spot in walk and self.tomb.walkable((spot[0] + .5) * TILE, (spot[1] + .5) * TILE):
                self.place(spot, direction)
                self.assertEqual(self.a._facing_tile(), tile)
                return
        self.fail(f"nowhere to stand by {tile}")

    def rub(self, word):
        tile = next(t for t, w in M.STELES.items() if w == word)
        self.face(tile)
        self.a._activate()
        return self.read()

    def solve(self, key, words=None):
        """Walk to a seal, open its puzzle and set the sockets, then press it."""
        a = self.a
        self.place(M.seal_front(key)[0], "up")
        self.assertEqual(self.tomb.hint(a._facing_tile()), "SEAL")
        a._activate()
        self.assertEqual(a.screen, "tomb_seal")
        puzzle = self.tomb.puzzle
        for i, word in enumerate(words or M.SEALS[key][2]):
            for _ in range(len(puzzle.options)):
                if puzzle.word(i) == word:
                    break
                puzzle.turn(i, 1)
            self.assertEqual(puzzle.word(i), word)
        a._activate()
        return puzzle

    def let_it_open(self):
        a = self.a
        puzzle = self.tomb.puzzle
        if puzzle is not None:
            puzzle._open()
        self.assertEqual(a.screen, "level_scene")
        a._activate()                                            # hurry the slab
        self.case.tick()
        self.assertEqual(a.screen, "game")
        return self.read()

    # --- in and out --------------------------------------------------------------------------------
    def test_up_the_steps_from_the_towpath_and_back_down(self):
        a = self.a
        self.go_in()
        self.assertEqual((a._world_tile(), a.direction), (M.ARRIVAL, "up"))
        self.assertIn("Keepers' lamps", self.read())
        self.assertTrue(self.tomb.progress["entered"])
        self.assertEqual(self.town.location(), "Keepers' Tomb \u00b7 The Keepers' Stair")
        self.assertEqual(self.town.objective(), "Open the keepers' seals (0 of 4)")
        self.assertEqual(self.a._play_music.call_args.args[0], game.TOMB_MUSIC)
        self.place((M.WAY_OUT[0][0], M.WAY_OUT[0][1] - 1), "down")
        self.step("down")
        self.assertTrue(self.town.east.inside and not self.tomb.inside)
        self.assertEqual((a._world_tile(), a.direction), (towpath.FROM_TOMB, "down"))
        self.step("up")
        self.step("up")
        self.assertTrue(self.tomb.inside)
        self.assertFalse(a.dialogue.active)                     # only the first time

    def test_tomb_encounters_trigger_past_the_stair(self):
        a = self.a
        a.random_encounters = True
        a.encounters.step = Mock(return_value=True)
        self.go_in()
        self.read()
        self.assertFalse(a._roll_field_encounter(M.ARRIVAL))   # The Keepers' Stair is safe
        for _ in range(5):
            self.step("up")
        self.assertEqual(M.room(a._world_tile()), "The Porch")
        self.assertTrue(a._roll_field_encounter(a._world_tile()))

    # --- the stones and the seals ---------------------------------------------------------------------
    def test_a_rubbing_teaches_its_glyph_once(self):
        self.go_in()
        self.read()
        said = self.rub("vela")
        self.assertIn("teaching stone", said)
        self.assertIn("VELA, \"keep\"", said)
        self.assertEqual(self.tomb.progress["words"], ["vela"])
        item = self.tomb.items[("stone", "vela")]
        self.assertEqual(self.a.canvas.itemcget(item, "image"), str(self.tomb.scaled("stone-vela-rubbed")))
        self.assertEqual(self.tomb.hint(self.a._facing_tile()), "READ")
        self.assertIn("I've rubbed this one", self.rub("vela"))
        self.assertEqual(self.tomb.progress["words"], ["vela"])

    def test_a_shut_seal_is_in_the_way_until_it_answers(self):
        a = self.a
        self.go_in()
        self.read()
        front = M.seal_front("porch")[0]
        self.place(front, "up")
        self.step("up")
        self.assertEqual(a._world_tile(), front)
        a._activate()
        self.assertIn("can't read the old hand", self.read())
        self.assertEqual(a.screen, "game")
        self.rub("vela")
        puzzle = self.solve("porch", ("vela", None))
        self.assertTrue(puzzle.missing())                        # kanta isn't learned yet
        self.assertEqual(puzzle.lit, [True, False])
        self.assertEqual(a.screen, "tomb_seal")
        self.assertIn("1 of the 2", puzzle.message)
        a._back()
        self.assertEqual(a.screen, "game")
        self.rub("kanta")
        self.solve("porch")
        self.assertIn("parts down the middle", self.let_it_open())
        self.assertEqual(self.tomb.progress["seals"], ["porch"])
        self.place(front, "up")
        for _ in range(5):
            self.step("up")
        self.assertEqual(M.room(a._world_tile()), "The Gallery of Keepers")

    def test_the_whole_tomb_from_the_porch_to_odras_vault(self):
        a = self.a
        self.go_in()
        self.read()
        self.rub("nokta")                                        # a glyph no seal wants
        for key in M.SEAL_ORDER:
            for word in M.SEALS[key][2]:
                if word not in self.tomb.progress["words"]:
                    self.rub(word)
            wrong = self.solve(key, ("nokta",) * len(M.SEALS[key][2]) if key != "porch" else None)
            if key != "porch":
                self.assertEqual(wrong.lit, [False] * len(M.SEALS[key][2]))
                self.assertIn("stays dark", wrong.message)
                a._back()
                self.solve(key)
            self.let_it_open()
        self.assertEqual(self.tomb.progress["seals"], list(M.SEAL_ORDER))
        self.assertEqual(self.town.objective(), "Find the first keeper")
        self.place((28, 4), "right")
        self.assertEqual(self.tomb.hint(a._facing_tile()), "READ")
        a._activate()
        said = self.read()
        self.assertIn("the mountain, dreaming", said)
        self.assertIn("The Dregs went upriver", said)
        self.assertTrue(self.tomb.progress["done"])
        self.assertEqual(self.town.objective(), "Find the first keeper")   # and here he comes
        a.cave_story["pallbearer_defeated"] = True
        self.assertEqual(self.town.objective(), towpath.HUSHWOOD_OBJECTIVE)
        self.assertEqual(towpath.upriver_objective(a.cave_story), towpath.HUSHWOOD_OBJECTIVE)

    def test_the_walls_say_what_they_hold(self):
        a = self.a
        self.go_in()
        self.read()
        a.cave_story["tomb"]["seals"] = list(M.SEAL_ORDER)
        self.tomb.sync()
        odra = next(tile for tile, (name, _) in M.NICHES.items() if name == "Odra")
        stone = next(tile for tile, (name, _) in M.NICHES.items() if name == "the stone")
        for spot, words in ((odra, "WE KEEP THE SONG"), (stone, "Call Stone"), (M.STRUCK_NICHE[0], "VESKAR"),
                            (M.MURALS["waking"][0][0], "ember eyes"), (M.MURALS["night4"][0][0], "HER NICHE"),
                            (M.RIVER_DOOR[0], "Cold air moves")):
            self.place(spot, "up")
            self.assertEqual(self.tomb.hint(a._facing_tile()), "READ")
            a._activate()
            self.assertIn(words, self.read())
        self.face(M.TABLET[0])
        a._activate()
        self.assertIn("half cut", self.read())

    def test_every_chest_pays_out_once(self):
        a = self.a
        self.go_in()
        self.read()
        a.cave_story["tomb"]["seals"] = list(M.SEAL_ORDER)
        self.tomb.sync()
        for tile, (key, rewards) in M.CHESTS.items():
            for item, _ in rewards:
                self.assertTrue(item in CATALOG or item in ("Potion", "Ether", "Greater Potion", "Greater Ether", "Remedy", "Ember Feather", "Ember Talisman"), item)
            self.face(tile)
            self.assertEqual(self.tomb.hint(tile), "OPEN")
            a._activate()
            self.assertIn("+", self.read())
            self.assertIn(key, self.tomb.progress["chests"])
            a._activate()
            self.assertIn("empty", self.read())
        for gear in ("keepers_band", "chisel_charm", "lullaby_veil", "odras_chime"):
            self.assertIn(gear, CATALOG)

    def test_a_journey_saved_in_the_tomb_is_picked_up_there(self):
        a = self.a
        self.go_in()
        self.read()
        a.cave_story["tomb"]["seals"] = ["porch"]
        self.tomb.sync()
        self.face(M.SHRINE)
        spot = a._world_tile()
        self.assertEqual(self.tomb.hint(M.SHRINE), "SAVE")
        a._activate()
        self.assertEqual((a.screen, a.save_scene.mode), ("save_slots", "save"))
        a.screen = "game"
        state = validate(capture(a))
        self.assertEqual(state["below"], "tomb")
        a._load_journey(state)
        self.assertTrue(a.in_town and a.windehus.tomb.inside)
        self.assertEqual((a.screen, a._world_tile(), a.dialogue.active), ("game", spot, False))
        self.assertEqual(a.windehus.tomb.progress["seals"], ["porch"])
        a._load_journey(dict(state, x=.5 * TILE, y=.5 * TILE))    # a map that has since changed
        self.assertEqual(a._world_tile(), M.ARRIVAL)
        broken = dict(state["cave_story"]["tomb"], seals=["vault"])
        with self.assertRaises(SaveError):
            validate(dict(state, cave_story=dict(state["cave_story"], tomb=broken)))
        with self.assertRaises(SaveError):
            validate(dict(state, cave_story=dict(state["cave_story"], towpath_dregs_fled="yes")))

    def test_odras_sarcophagus_awakens_the_pallbearer_boss(self):
        a = self.a
        self.go_in()
        self.read()
        a.cave_story["tomb"]["seals"] = list(M.SEAL_ORDER)
        self.tomb.sync()
        self.place((28, 4), "right")
        a._activate()
        said = self.read()
        self.assertIn("stone grinds", said.lower())
        # Reading triggers the awakening animation before transitioning into PallbearerBattle
        self.assertIsNotNone(self.tomb.awakening)
        self.assertEqual(a.screen, "level_scene")
        self.tomb.update_scene(self.tomb.awakening[0] + 0.5)
        self.assertEqual(self.tomb.awakening[1], 1)
        self.tomb.hurry_scene()
        self.tomb.update_scene(self.tomb.awakening[0] + 10)
        self.assertTrue(self.tomb.boss_pending)
        self.assertEqual(a.screen, "battle_in")
        self.tomb.finish_battle(None, "victory")
        self.assertTrue(a.cave_story["pallbearer_defeated"])
        self.assertFalse(self.tomb.boss_pending)
        state = validate(capture(a))
        self.assertTrue(state["cave_story"]["pallbearer_defeated"])
        # Once defeated, reading the sarcophagus again stays peaceful with no second awakening
        self.tomb.after_battle()
        self.read()
        self.tomb.awakening = None
        a._activate()
        self.read()
        self.assertIsNone(self.tomb.awakening)


if __name__ == "__main__":
    unittest.main()
