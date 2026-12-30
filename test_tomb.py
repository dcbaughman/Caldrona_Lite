"""The Keepers' Tomb (tomb.py, tomb_map.py, seal.py): up the steps from the towpath, past four seals.

The map is one piece once the seals are open, and each seal shuts off everything behind it. Every
glyph a seal wants is taught by a stone the party can reach before that seal, and what to set is
written on a wall it can reach too. The pictures cover the map and keep the floor lit and the rock
black. In the game: the stair goes in and out, a rubbing teaches a glyph, a shut seal blocks the
way, the puzzle lights what is right and opens on the answer, the vault ends the visit, the chests
pay out once, nothing attacks, and a journey saved at the shrine picks up there.

The way in (keepers_door.py): Fenn and a shrine in a room nothing attacks in, the warning, the dark, the lamps catching one
after another, and the door shutting; and the ways out again."""
from pathlib import Path
import time
import unittest
from unittest.mock import Mock, patch

import pygame

import Caldrona_Lite as game
import keepers_door
import prepare_tomb
import prepare_tomb_door
import river_key
import test_battle_ui
import tomb_map as M
import towpath
import traders
from equipment import CATALOG
from research import initialize_research
from save_game import SaveError, capture, validate
from stats import SEREN, TEMUR, member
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

    def test_the_front_room_has_its_shrine_its_trader_and_one_way_on(self):
        walk = M.floor()
        front = {tile for tile in walk if M.room(tile) in M.SAFE}
        for tile in (M.DOOR_SHRINE, M.FENN, *M.FENNS_BENCH):
            self.assertTrue(any(spot in front for spot in beside(tile)), tile)
        self.assertIn((29, M.WALK_TOP - 1), reach(M.ARRIVAL, walk))
        self.assertEqual(reach(M.ARRIVAL, walk - M.WALL_SHUT) & {tile for tile in walk if tile[1] < M.WALK_TOP}, set())
        for spots in (M.WARNED_AT, M.WOKEN_AT, M.GROPE_FROM):    # a place for each of the four who can be along
            self.assertEqual(len(set(spots)), 4)
            self.assertTrue(set(spots) <= walk - M.WALL_SHUT, spots)
        self.assertEqual({lamp for group in M.WAKING for lamp in group}, {lamp for lamp in (*M.LAMPS, *M.BOWLS) if M.room(lamp) == "The Porch"})

    def test_the_walk_is_long_and_dark_and_the_door_is_nowhere_in_sight_from_the_porch(self):
        walk, sill, porch = M.floor(), (29, M.DOOR[1] + 5), (29, M.WALK_TOP - 1)
        far, seen, edge = 0, {sill}, {sill}
        while porch not in seen:                                 # how many steps it is from the sill, by the shortest way
            edge = {spot for tile in edge for spot in beside(tile) if spot in walk and spot[1] < M.DOOR[1] + 6} - seen
            seen, far = seen | edge, far + 1
        self.assertGreaterEqual(far, 30)
        for x, y in M.WOKEN_AT:                                  # half the view is under six tiles, either way from them
            self.assertGreater(M.DOOR[1] - y, 6 * 2)
        self.assertGreater(M.DOOR[1] * TILE, M.WOKEN_VIEW[1] + 180)
        hall = [tile for tile in walk if M.WALK_TOP <= tile[1] < M.DOOR[1]]
        self.assertEqual({M.room(tile) for tile in hall}, {"The Bearer's Walk"})
        for column in {x for x, _ in hall}:                      # and nobody looks straight down it from one end to the other
            self.assertLess(sum(x == column for x, _ in hall), M.DOOR[1] - M.WALK_TOP)
        for tile in (*M.BEARER, *M.FLARES.values()):
            self.assertTrue(any(spot in walk for spot in beside(tile)), tile)
        self.assertGreater(M.GROPE_BACK, max(y for _, y in M.GROPE_FROM))
        self.assertGreater(min(y for _, y in M.GROPE_FROM), M.CROOK)

    def test_once_the_wall_has_shut_there_is_nothing_of_the_way_in_to_be_seen(self):
        walk = ground(M.SEALS)
        inside = reach((29, M.WALK_TOP - 1), walk - M.WALL_SHUT)
        self.assertFalse({tile for tile in inside if tile[1] >= M.WALK_TOP})
        left, top, right, bottom = M.WALL_BOX
        for x, y in inside:                                      # whatever of the hall is in view from there is under the wall
            for tx, ty in walk:
                if ty >= M.WALK_TOP and abs(tx - x) * TILE <= 176 and (ty - 1 - y) * TILE <= 98:
                    self.assertTrue(left <= tx * TILE and (tx + 1) * TILE <= right and top <= ty * TILE and (ty + 1) * TILE <= bottom, ((x, y), (tx, ty)))
        wall = pygame.image.load(str(ART / "wall-0.png"))        # and the wall is rock, with no light on it past its own edge
        self.assertLess(max(sum(wall.get_at((x, y))[:3]) for x in range(wall.get_width()) for y in range(TILE, wall.get_height())), 60)

    def test_a_tile_saved_on_before_the_walk_was_dug_has_moved_with_its_room(self):
        before = {k: v for k, v in M.fresh_progress().items() if k != "walked"}
        self.assertEqual(M.moved((23, 69), before), (23, 95))    # by the shrine in the front room
        self.assertEqual(M.room((23, 95)), "The Mourners' Room")
        self.assertEqual(M.moved((29, 58), before), (29, 58))    # the porch is where it was
        self.assertEqual(M.moved((23, 95), M.fresh_progress()), (23, 95))
        self.assertTrue(M.valid_progress(before))
        self.assertEqual(M.upgraded(before), M.fresh_progress())

    def test_progress_from_before_the_front_room_is_brought_up_to_date(self):
        old = {k: v for k, v in M.fresh_progress().items() if k not in M.DOOR_FLAGS}
        self.assertTrue(M.valid_progress(old))
        self.assertEqual(M.upgraded(old), M.fresh_progress())
        self.assertFalse(M.valid_progress(dict(M.fresh_progress(), shut=True)))         # nobody shuts it before they've woken it
        self.assertFalse(M.valid_progress(dict(M.fresh_progress(), warned="yes")))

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

    def test_the_doors_pictures_are_there_and_fit(self):
        def size(name):
            return pygame.image.load(str(ART / f"{name}.png")).get_size()
        for n in range(6):
            self.assertEqual(size(f"dark-{n}"), prepare_tomb_door.VIEW)
        for name, frames, (x0, y0, x1, y1) in (("wall", 5, M.WALL_BOX), ("bind", 7, M.BIND_BOX), ("circuit", 4, M.CIRCUIT_BOX), ("gold", 6, M.GOLD_BOX)):
            for n in range(frames):
                self.assertEqual(size(f"{name}-{n}"), (x1 - x0, y1 - y0), name)
        for name, (w, h) in (*((f"pool-{n}", M.POOL) for n in range(3)), *((f"flare-{where}-{n}", M.FLARE) for where in M.FLARES for n in range(3))):
            picture = pygame.image.load(str(ART / f"{name}.png"))
            self.assertEqual(picture.get_size(), (w, h), name)
            edge = [(x, y) for x in range(w) for y in (0, 1, h - 2, h - 1)] + [(x, y) for y in range(h) for x in (0, 1, w - 2, w - 1)]
            self.assertTrue(all(picture.get_at(spot)[3] == 255 for spot in edge), name)      # it meets the dark all the way round
        for name in ("gloom", "bowl", "fenn-lantern", "fenn-glow", "stands"):
            self.assertTrue(all(size(name)), name)
        self.assertTrue((ART.parent / "towpath" / "fenns-slate.png").exists())
        for name in ("strike.wav", "pinched.wav", "bump.wav", "feet.wav", "spirit.mp3", "gutter.wav", "catch.wav", "wakes.wav", "wall.wav",
                     "binds.wav", "door.wav"):
            self.assertTrue((ART.parent / "audio" / f"tomb-{name}").exists(), name)

    def test_there_is_less_dark_with_every_lamp(self):
        def light(n):
            dark = pygame.image.load(str(ART / f"dark-{n}.png"))
            return sum(255 - dark.get_at((x, y))[3] for x in range(0, 320, 8) for y in range(0, 180, 8))
        seen = [light(n) for n in range(6)]
        self.assertEqual(seen, sorted(set(seen)))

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
        """Along the towpath, up the steps and in at the door, with the lamps lit on some other day."""
        self.a.cave_story["tomb"] = dict(M.fresh_progress(), warned=True, woken=True, walked=True)
        self.walk_up()

    def walk_up(self):
        self.town.go_east()
        self.place(towpath.FROM_TOMB, "up")
        self.up_the_steps()

    def up_the_steps(self):
        """From the ledge, in at the door."""
        for _ in range(5):
            if not self.tomb.inside:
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
        self.assertEqual((a._world_tile(), a.direction, a.dialogue.active), (M.ARRIVAL, "up", False))
        self.assertTrue(self.tomb.progress["entered"])
        self.assertEqual(self.town.location(), "Keepers' Tomb \u00b7 The Keepers' Stair")
        self.assertEqual(self.town.objective(), "Open the keepers' seals (0 of 4)")
        self.assertEqual(self.a._play_music.call_args.args[0], game.TOMB_MUSIC)
        self.place((M.WAY_OUT[0][0], M.WAY_OUT[0][1] - 1), "down")
        self.step("down")
        self.assertTrue(self.town.east.inside and not self.tomb.inside)
        self.assertEqual((a._world_tile(), a.direction), (towpath.FROM_TOMB, "down"))
        self.up_the_steps()
        self.assertFalse(a.dialogue.active)                     # only the first time

    # --- the mourners' room, and the door ------------------------------------------------------------------------------
    def play(self, until, press=True, limit=30):
        """Watch, pressing the button at whatever is said and to hurry whatever is shown. What was said."""
        a, said, stop = self.a, [], time.monotonic() + limit
        while not until():
            self.assertLess(time.monotonic(), stop, f"stuck on {a.screen}")
            if a.dialogue.active:
                said.append(self.read())
            elif press and a.screen == "level_scene":
                a._activate()
            self.case.tick()
        return " ".join(said)

    def settled(self):
        return self.a.screen == "game" and not self.a.dialogue.active and self.a.stage.camera is None

    def to_the_sill(self):
        """In from the towpath, through the warning, and on into the dark door."""
        self.walk_up()
        warned = self.play(self.settled)
        self.place((29, M.DOOR[1] + 6), "up")
        self.step("up")
        return warned, self.play(lambda: self.a.screen == "level_choice")

    def groping(self):
        return self.tomb.door.groping and self.settled()

    def up_the_walk(self):
        """In at the door, and all the way up to the porch in the dark. What was said."""
        self.a._activate()
        said = [self.play(self.groping)]
        for tile in ((30, M.CROOK + 1), (33, M.FEET + 1), (33, M.SECOND + 1)):
            self.place(tile, "up")
            self.step("up")
            said.append(self.play(self.groping))
        self.place((29, M.WALK_TOP), "up")
        self.step("up")
        return " ".join(said)

    def test_the_warning_the_dark_the_lamps_and_the_door(self):
        a = self.a
        a.party.append(member("Seren", SEREN))
        warned, sill = self.to_the_sill()
        for words in ("Customers, or Dregs", "mourners' room", "Stay behind the line", "stronger than anything we've met", "You heard"):
            self.assertIn(words, warned)
        self.assertTrue(a.cave_story["fenn_met"] and self.tomb.progress["warned"])
        self.assertIn("black as a flue", sill)
        self.assertEqual(self.town.objective(), "Go in by the keepers' door")
        self.assertNotEqual(a._area_music(), game.TOMB_MUSIC)    # only what comes up the stair
        door, canvas = self.tomb.door, a.canvas
        self.assertEqual(canvas.itemcget(door.items["night"], "state"), "normal")
        self.assertTrue(all(canvas.itemcget(item, "state") == "hidden" for item in door.lamps.values()))
        a._back()                                                # not yet
        self.play(self.settled)
        self.assertEqual((a._world_tile()[1], self.tomb.progress["woken"]), (M.LINE + 1, False))
        self.place((30, M.DOOR[1] + 6), "up")
        self.step("up")
        self.assertEqual((a.screen, a.dialogue.active), ("level_choice", False))         # it is only said once
        hall = self.up_the_walk()                                # in
        for words in ("You're the lamplighter", "a finger and thumb do", "It doesn't want a light in here", "I've got him by the hand", "Let go of the coffin",
                      "Did it answer?", "Six. Why?", "I counted ten", "Other wall"):
            self.assertIn(words, hall)
        self.assertFalse(self.tomb.progress["walked"])
        self.assertEqual(canvas.itemcget(door.items["stands"], "image"), str(self.tomb.scaled("stands")))
        self.assertNotEqual(a._area_music(), game.TOMB_MUSIC)
        dark = self.play(lambda: bool(door.burning) or door.awake())
        for words in ("run out of wall", "Was that you?"):
            self.assertIn(words, dark)
        self.assertIn("tomb-spirit.mp3", [Path(call.args[0]).name for call in a._play_sfx.call_args_list])
        lit = self.play(self.settled)
        for words in ("Nobody lit those", "We've been seen", "That's where we came in", "Thank you, Temur", "one word, over and over", "no ward of ours"):
            self.assertIn(words, lit)
        progress = self.tomb.progress
        self.assertTrue(progress["woken"] and progress["shut"] and progress["walked"])
        self.assertTrue(M.valid_progress(progress))
        self.assertEqual(M.room(a._world_tile()), "The Porch")   # they never go near it, and can't see it from here
        self.assertGreater(M.DOOR[1] * TILE, a._camera()[1] + 180)
        self.assertTrue(all(canvas.itemcget(door.items[name], "state") == "hidden" for name in keepers_door.NIGHTS))
        self.assertEqual([canvas.itemcget(door.items[name], "image") for name in ("pool", "stands", "gold")], [""] * 3)
        for tile, item in door.lamps.items():                    # all lit, but for those in the hall, which isn't there
            self.assertEqual(canvas.itemcget(item, "state"), "hidden" if M.WALK_TOP <= tile[1] < M.DOOR[1] else "normal", tile)
        self.assertEqual(canvas.itemcget(door.items["wall"], "image"), str(self.tomb.scaled("wall-0")))
        self.assertEqual(self.town.objective(), "Open the keepers' seals (0 of 4)")
        self.assertEqual(a._area_music(), game.TOMB_MUSIC)
        self.place((29, M.WALK_TOP - 1), "down")
        self.step("down")
        self.assertEqual(a._world_tile(), (29, M.WALK_TOP - 1))  # and it is shut
        door.open_up()
        door.sync()
        self.assertEqual(canvas.itemcget(door.items["wall"], "image"), "")
        self.assertTrue(all(canvas.itemcget(item, "state") == "normal" for item in door.lamps.values()))
        self.place((29, M.BEARER[0][1] + 1), "up")               # and he isn't there any more
        self.step("up")
        self.assertEqual((a._world_tile(), self.tomb.hint(a._facing_tile())), ((29, M.BEARER[0][1] + 1), "INSPECT"))
        a._activate()
        said = self.read()
        self.assertTrue("four places worn" in said and "Then where's he gone?" in said)
        a._activate()
        self.assertNotIn("where's he gone", self.read())

    def test_they_can_turn_round_in_the_dark_and_walk_back_out(self):
        self.to_the_sill()
        a, door = self.a, self.tomb.door
        a._activate()
        self.play(self.groping)
        self.assertEqual(self.town.objective(), "Feel your way up the hall")
        states = [a.canvas.itemcget(door.items[name], "state") for name in keepers_door.NIGHTS]
        self.assertEqual(states, ["normal"] * 4)                 # dark on every side of what they can see
        self.place((30, M.GROPE_BACK - 1), "down")
        self.step("down")
        self.assertIn("That's the way out", self.play(self.settled))
        self.assertEqual((M.room(a._world_tile()), door.groping, door.pool), ("The Mourners' Room", False, None))
        self.assertFalse(self.tomb.progress["woken"] or self.tomb.progress["walked"])
        self.place((29, M.DOOR[1] + 6), "up")                    # and in again: nobody tries another match
        self.step("up")
        a._activate()
        self.assertEqual(self.play(self.groping), "")
        self.assertEqual(self.town.objective(), "Feel your way up the hall")

    def test_walking_into_the_wall_in_the_dark_hurts(self):
        self.to_the_sill()
        a, door = self.a, self.tomb.door
        a._activate()
        self.play(self.groping)
        self.place((30, 83), "right")
        a.held_direction = "right"
        door._feel(time.monotonic())
        self.assertEqual((a.canvas.itemcget(door.items["bump"], "text"), a.canvas.itemcget(door.items["bump"], "state")), (keepers_door.BUMPS[0], "normal"))
        door._feel(time.monotonic())                             # and not twice at once
        self.assertEqual(door.bumped[1], 1)
        door._feel(time.monotonic() + keepers_door.BUMP_SHOWS + .05)
        self.assertEqual(a.canvas.itemcget(door.items["bump"], "state"), "hidden")

    def test_retri_can_go_up_it_alone(self):
        a = self.a
        a.party[:] = [person for person in a.party if person["name"] == "Retri"]
        self.to_the_sill()
        said = self.up_the_walk()
        said += self.play(self.settled)
        self.assertNotIn("Temur", said)
        for words in ("Hello?", "sorry to a coffin", "That was six", "out of wall"):
            self.assertIn(words, said)
        self.assertTrue(self.tomb.progress["shut"])

    def test_a_party_that_was_in_before_the_walk_was_dug_comes_up_it_the_next_time(self):
        a = self.a
        before = {k: v for k, v in dict(M.fresh_progress(), entered=True, warned=True, woken=True, shut=True, fenn=True, words=["vela"], seals=["porch"]).items()
                  if k != "walked"}
        a.cave_story["tomb"] = before
        self.town.resume_tomb((27, 46), "left")                  # where it saved, with the lamps lit and the door shut
        self.assertTrue(self.tomb.door.awake() and self.tomb.door.shut())
        self.tomb.leave()
        _, sill = self.to_the_sill()
        self.assertIn("black as a flue", sill)
        self.assertIn("Let go of the coffin", self.up_the_walk())
        self.play(self.settled)
        self.assertTrue(self.tomb.progress["walked"] and self.tomb.progress["shut"])
        self.assertEqual(self.tomb.progress["seals"], ["porch"])
        self.tomb.leave()                                        # and only that once
        self.walk_up()
        self.assertTrue(self.tomb.door.awake())

    def test_a_journey_saved_in_the_front_room_before_the_walk_was_dug_picks_up_there(self):
        a = self.a
        self.go_in()
        self.place((23, 95), "up")
        state = capture(a)
        state["y"] -= M.MOVED * TILE                             # as it was written then
        state["cave_story"]["tomb"] = {k: v for k, v in dict(M.fresh_progress(), entered=True, warned=True, fenn=True).items() if k != "walked"}
        a._load_journey(validate(state))
        self.assertTrue(a.windehus.tomb.inside)
        self.assertEqual((a._world_tile(), a.windehus.tomb.progress["woken"]), ((23, 95), False))
        validate(capture(a))

    def test_the_lamps_catch_one_lot_after_another(self):
        self.to_the_sill()
        a, door = self.a, self.tomb.door
        self.up_the_walk()
        self.play(lambda: not door.groping and a.dialogue.active)
        self.read()
        self.play(lambda: a.dialogue.active)
        self.read()                                              # "nobody move", and from here on nobody hurries it
        seen, stop = [], time.monotonic() + 20
        while not door.awake():
            self.assertLess(time.monotonic(), stop)
            if not seen or seen[-1] != (len(door.burning), door.veil):
                seen.append((len(door.burning), door.veil))
            self.case.tick()
        counts = [sum(len(group) for group in M.WAKING[:n]) for n in range(1, 6)]
        self.assertEqual(seen[-5:], [(count, n + 1) for n, count in enumerate(counts)])
        self.assertIn((0, None), seen)                           # and the first of them went out again before that

    def test_without_seren_it_is_the_flame_that_knows(self):
        warned, _ = self.to_the_sill()
        self.assertIn("leans over, toward the dark door", warned)
        self.assertIn("A draught, or a bigger fire", warned)
        said = self.up_the_walk() + self.play(self.settled)
        self.assertNotIn("Seren", warned + said)
        self.assertIn("Four. Why?", said)
        self.assertIn("I counted eight", said)

    def test_the_front_room_when_the_dregs_have_yet_to_go(self):
        self.a.cave_story["towpath_dregs_fled"] = False
        self.town._go_under(self.tomb.enter, town=False)
        warned = self.play(self.settled)
        self.assertFalse(self.tomb.progress["fenn"])
        self.assertNotIn("Fenn", warned)
        self.assertIn(M.FENN, {t for t in self.tomb.floor if not self.tomb.door.blocks(t)})

    def test_fenn_and_a_shrine_in_the_front_room(self):
        a = self.a
        self.walk_up()
        self.play(self.settled)
        self.face(M.FENN)
        self.assertEqual(self.tomb.hint(M.FENN), "TALK")
        a._activate()
        self.assertIn("Still open", self.read())
        self.assertEqual((a.screen, a.trader), ("shop", traders.FENN))
        a._back()
        self.assertEqual(a.screen, "game")
        self.step("up")
        self.assertNotEqual(a._world_tile(), M.FENN)
        self.face(M.FENNS_BENCH[0])
        a._activate()
        self.assertIn("brass scale", self.read())
        self.face(M.DOOR_SHRINE)
        a._activate()
        self.assertEqual((a.screen, a.save_scene.mode), ("save_slots", "save"))
        a.screen = "game"
        self.place(M.ARRIVAL, "down")
        self.place((M.WAY_OUT[0][0], M.WAY_OUT[0][1] - 1), "down")
        self.step("down")
        east = self.town.east                                    # he has left word at the port
        self.assertTrue(east.inside and east.fenn_is_up())
        self.assertNotIn("fenn", a.dialogue_actors)
        slate = towpath.BENCH[0]
        self.assertEqual(east.fenns_tiles(), {slate})
        self.place((slate[0], slate[1] + 1), "up")
        self.assertEqual(east.hint(a._facing_tile()), "READ")
        a._activate()
        self.assertIn("KEEPERS' DOOR", self.read())
        self.assertEqual(a.screen, "game")

    def test_the_door_opens_to_anybody_who_asks_it_the_right_way(self):
        a = self.a
        self.go_in()
        a.cave_story["tomb"].update(shut=True, seals=["porch"], read=["sill"])
        self.tomb.sync()
        self.assertFalse(self.tomb.walkable(29.5 * TILE, (M.WALK_TOP + .5) * TILE))
        self.place((29, M.WALK_TOP - 1), "down")
        self.assertEqual(self.tomb.hint(a._facing_tile()), "READ")
        a._activate()
        self.assertIn("one word, over and over. The stone", self.read())
        self.rub("vela")
        self.place((29, M.WALK_TOP - 1), "down")
        a._activate()
        self.assertIn("It isn't a threat", self.read())
        odra = next(tile for tile, (name, _) in M.NICHES.items() if name == "Odra")
        self.place(odra, "up")
        a._activate()
        self.assertIn("WE KEEP THE SONG", self.read())
        self.place((30, M.WALK_TOP - 1), "down")
        self.assertEqual(self.tomb.hint(a._facing_tile()), "ASK")
        a._activate()
        self.assertIn("You asked it", self.play(self.settled))
        self.assertFalse(self.tomb.progress["shut"])
        for _ in range(4):
            self.step("down")
        self.assertEqual(M.room(a._world_tile()), "The Bearer's Walk")
        a.cave_story["fenn_met"] = True
        self.face(M.FENN)
        a._activate()
        self.assertIn("It wanted work", self.read())

    def test_fenn_goes_home_when_the_pallbearer_has_been_beaten(self):
        a = self.a
        self.go_in()
        a.cave_story["fenn_met"] = True
        a.cave_story["tomb"].update(shut=True)
        a.cave_story["pallbearer_defeated"] = True
        self.tomb.boss_just_beaten = True
        self.tomb.after_battle()
        self.assertIn("The way out is open", self.read())
        self.assertFalse(self.tomb.progress["shut"])
        self.face(M.FENN)
        a._activate()
        self.assertIn("who gran meant", self.read())
        a._back()
        self.place((M.WAY_OUT[0][0], M.WAY_OUT[0][1] - 1), "down")
        self.step("down")
        self.assertFalse(self.town.east.fenn_is_up())
        self.assertIn("fenn", a.dialogue_actors)
        self.up_the_steps()
        self.assertFalse(self.tomb.progress["fenn"])

    def test_nobody_is_shut_out_who_went_round_by_the_low_road(self):
        self.go_in()
        self.tomb.leave()
        self.a.cave_story["tomb"]["shut"] = True
        self.walk_up()
        self.assertFalse(self.tomb.progress["shut"])

    def test_a_journey_from_before_the_front_room_was_built(self):
        a = self.a
        a.cave_story["tomb"] = dict({k: v for k, v in M.fresh_progress().items() if k not in M.DOOR_FLAGS},
                                    entered=True, words=["vela", "kanta"], seals=["porch"])
        warned, _ = self.to_the_sill()                           # they see it all the same
        self.assertIn("Customers, or Dregs", warned)
        self.up_the_walk()
        self.assertIn("I know that one. VELA", self.play(self.settled))
        self.assertTrue(self.tomb.progress["shut"])
        validate(capture(a))

    def test_a_journey_with_the_pallbearer_beaten_finds_the_lamps_lit(self):
        a = self.a
        a.cave_story["tomb"] = dict({k: v for k, v in M.fresh_progress().items() if k not in M.DOOR_FLAGS},
                                    entered=True, done=True, words=list(M.WORDS), seals=list(M.SEAL_ORDER))
        a.cave_story["pallbearer_defeated"] = True
        self.walk_up()
        self.assertEqual((a.screen, a.dialogue.active, self.tomb.door.awake()), ("game", False, True))
        self.assertFalse(self.tomb.progress["fenn"])

    def test_picked_up_past_the_door_the_lamps_are_lit(self):
        a = self.a
        a.cave_story["tomb"] = dict({k: v for k, v in M.fresh_progress().items() if k not in M.DOOR_FLAGS},
                                    entered=True, words=["vela", "kanta"], seals=["porch"])
        self.town.resume_tomb((M.SHRINE[0], M.SHRINE[1] + 1), "up")
        self.assertTrue(self.tomb.inside and self.tomb.progress["woken"])
        self.assertFalse(self.tomb.progress["shut"])
        validate(capture(a))

    def test_a_journey_saved_behind_the_shut_door_picks_up_behind_it(self):
        a = self.a
        self.go_in()
        a.cave_story["tomb"]["shut"] = True
        self.tomb.sync()
        self.place((29, M.WALK_TOP - 1), "down")
        a._load_journey(validate(capture(a)))
        tomb = a.windehus.tomb
        self.assertTrue(tomb.inside and tomb.progress["shut"])
        self.assertEqual(a.canvas.itemcget(tomb.door.items["wall"], "image"), str(tomb.scaled("wall-0")))
        self.assertEqual(tomb.hint(a._facing_tile()), "READ")

    def test_tomb_encounters_trigger_past_the_stair(self):
        a = self.a
        a.random_encounters = True
        a.encounters.step = Mock(return_value=True)
        self.go_in()
        self.read()
        for tile in (M.ARRIVAL, (29, 98), (29, M.DOOR[1] + 2), (33, 74)):    # nothing comes out as far as the walk
            self.assertIn(M.room(tile), M.SAFE)
            self.assertFalse(a._roll_field_encounter(tile))
        self.place((29, M.WALK_TOP), "up")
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
