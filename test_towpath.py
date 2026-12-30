"""The East Woods and the Towpath (towpath.py): the way upriver, past the watch's fence on the old trail
east. The map is one piece the party can walk end to end with nothing hidden in its way, the painted
picture keeps trees and water off the ground the party walks, the miller sends Retri and Temur east
once the water is clean, the sentry opens the fence for them, they walk in and out again, Temur stops
at the cut marker, nothing attacks them there, and a journey saved at the landing picks up there."""
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

import pygame

import Caldrona_Lite as game
import prepare_town_tiles as T
import prepare_towpath
import sentry
import spillway
import test_windehus_town
import test_battle_ui
import towpath as M
from research import initialize_research
from save_game import SaveError, capture, validate
from stats import TEMUR, member
from test_river import reach
import traders
from woods import STOCKADE_ORIGIN, TRAIL_EAST, TRAIL_FENCE, TRAIL_INSIDE

TILE = 16
KNOWN = set("TBb=,<>qkPw~sLGWvMXFeoShfr^DCYjcu")
HIGH_UP = set("BTHmp=^D")                   # and up on the bluff, round the keepers' ledge
BESIDE = {(0, 1): "up", (-1, 0): "right", (1, 0): "left", (0, -1): "down"}


def beside(tile, ground):
    x, y = tile
    return next(spot for spot in ((x, y + 1), (x - 1, y), (x + 1, y), (x, y - 1)) if spot in ground)


ART = Path(__file__).resolve().parent / "assets" / "towpath"


class TowpathMapTests(unittest.TestCase):
    def test_the_map_is_drawn_in_known_marks(self):
        self.assertTrue(all(len(row) == M.WIDTH for row in M.MAP))
        self.assertLessEqual({m for row in M.MAP for m in row}, KNOWN)
        self.assertEqual(len(M.HIGH), -M.TOP)
        self.assertEqual(len({len(row) for row in M.HIGH}), 1)
        self.assertLessEqual({m for row in M.HIGH for m in row}, HIGH_UP)

    def test_the_tomb_is_set_back_up_its_own_steps_out_of_sight_of_the_road(self):
        ground, (x, y) = M.floor(), M.STEPS_FOOT
        road = {t for t in ground if t[1] >= y + 1}
        ledge = {t for t in ground if t[1] < 0}
        self.assertTrue(set(M.DOOR_IN) and all(row < -6 for _, row in M.DOOR_IN))
        self.assertGreaterEqual(min(row for _, row in road) - max(row for _, row in M.DOOR_IN), 12)     # over a screen up from it
        self.assertNotIn(x, {column for column, _ in M.DOOR_IN})     # and not straight up the steps, either
        up = {t for t in ground if t[0] in (x, x + 1) and 0 <= t[1] <= y}
        self.assertEqual({row for _, row in up}, set(range(y + 1)))
        self.assertFalse(ledge & reach(M.ARRIVAL, ground - up))      # the steps are the party's only way up
        for spot in (*M.CART, M.CREW_STEPS):                        # Fenn's way isn't theirs, but they can look at both ends of it
            self.assertNotIn(spot, ground)
        self.assertTrue(any(t in ground for spot in M.CART for t in ((spot[0] + 1, spot[1]), (spot[0], spot[1] + 1))))

    def test_the_whole_way_is_one_piece_from_the_woods_to_the_keepers_door(self):
        ground = M.floor()
        self.assertIn(M.ARRIVAL, ground)
        self.assertEqual(reach(M.ARRIVAL, ground), ground)
        self.assertIn(M.FROM_TOMB, ground)
        self.assertLessEqual(M.marks("j"), ground)                   # out to the end of both jetties
        for spot in (M.SHRINE, M.MARKER, M.CUT_MARKER, min(M.MOORINGS), *M.LOCK_SIDE, *M.DOOR_IN):
            self.assertTrue(any(t in ground for t in ((spot[0], spot[1] - 1), (spot[0] - 1, spot[1]),
                                                     (spot[0] + 1, spot[1]), (spot[0], spot[1] + 1))), spot)

    def test_every_boat_can_be_looked_at_from_where_the_party_can_stand(self):
        ground = M.floor()
        self.assertGreaterEqual(len(M.BOATS), 4)
        for name, _, _, tiles, seen in M.BOATS:
            self.assertTrue(tiles.isdisjoint(ground | {M.MARKER, M.CUT_MARKER}), name)
            self.assertTrue(all(any(t in ground for t in ((x, y - 1), (x - 1, y), (x + 1, y))) for x, y in tiles), name)
            self.assertTrue(seen)

    def test_what_stands_on_the_boardwalk_stands_where_the_map_says_it_is_in_the_way(self):
        taken = set()
        for name, (x, y) in M.FREIGHT:
            wide = pygame.image.load(str(ART / f"{name}.png")).get_width() // TILE
            taken |= {(x + i, y) for i in range(wide)}
        self.assertEqual(taken, M.marks("c"))

    def test_the_ways_off_the_map_are_back_west_and_in_at_the_keepers_door(self):
        ground = M.floor()
        edges = {t for t in ground if t[0] in (0, M.WIDTH - 1) or t[1] in (M.TOP, M.HEIGHT - 1)}
        self.assertEqual(edges, set())
        self.assertEqual(M.WAY_BACK, (0, M.ARRIVAL[1]))
        self.assertEqual(M.WAY_ON[0], M.WIDTH - 1)                      # and on east, into the Hushwood
        self.assertIn(M.FROM_HUSHWOOD, ground)
        self.assertEqual(reach(M.FROM_HUSHWOOD, ground), ground)
        self.assertEqual(M.DOOR_IN, {(x, y + 1) for x, y in M.DOOR if (x, y + 1) in M.DOOR})
        self.assertTrue(all((x, y + 1) in ground for x, y in M.DOOR_IN))

    def test_the_woods_give_way_to_the_towpath_where_the_trees_end(self):
        trees = {x for x, y in M.marks("T") if 4 <= y <= 6}
        self.assertLess(max(x for x in trees if x < M.WOODS_START), M.WOODS_END)
        self.assertTrue(all(M.at(x, y) == "=" for x in range(M.WOODS_END, M.WOODS_START - 3) for y in (4, 5, 6)))
        self.assertGreaterEqual(min(x for x in trees if x > M.WOODS_END), M.WOODS_START)   # and back under them
        self.assertTrue(all(M.at(x, 5) == "," for x in range(M.WOODS_START, M.WAY_ON[0])))

    def test_the_water_moves_in_strips_that_cover_all_of_it(self):
        wet = {(x, y) for y in range(M.HEIGHT) for x in range(M.WIDTH) if M.at(x, y) in M.WET}
        boxes = list(M.strips())
        covered = {(x, y) for x0, y0, x1, y1 in boxes for x in range(x0, x1) for y in range(y0, y1)}
        self.assertLessEqual(wet, covered)
        self.assertTrue(all(x1 - x0 <= 16 for x0, _, x1, _ in boxes))


class TowpathLookTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        cls.ground = pygame.image.load(str(ART / "ground.png"))
        cls.cut = pygame.image.load(str(ART / "cut.png"))         # what is above it, round the ledge
        cls.water = [pygame.image.load(str(ART / f"water-{f}.png")) for f in range(M.FRAMES)]

    def test_the_pictures_are_the_size_of_the_map(self):
        size = (M.WIDTH * TILE, M.HEIGHT * TILE)
        self.assertEqual(self.ground.get_size(), size)
        self.assertTrue(all(frame.get_size() == size for frame in self.water))
        self.assertEqual(self.cut.get_size(), (len(M.HIGH[0]) * TILE, -M.TOP * TILE))
        for name in ("keepers-post", "handcart", "hurdle", "clay-lamps"):
            self.assertTrue((ART / f"{name}.png").exists(), name)

    def test_no_water_runs_over_ground_the_party_walks(self):
        for x, y in (tile for tile in M.floor() if tile[1] >= 0):
            for frame in self.water:
                self.assertFalse(any(frame.get_at((x * TILE + u, y * TILE + v))[3]
                                     for u in range(0, TILE, 3) for v in range(0, TILE, 3)), (x, y))

    def test_no_tree_stands_on_ground_the_party_walks(self):
        greens = {colour for pal in (T.PINE, *T.PINES.values(), prepare_towpath.ALDER) for colour in pal}
        for x, y in M.floor():
            picture, left, top = (self.ground, 0, 0) if y >= 0 else (self.cut, M.HIGH_LEFT, M.TOP)
            pixels = [picture.get_at(((x - left) * TILE + u, (y - top) * TILE + v))[:3] for u in range(TILE) for v in range(TILE)]
            self.assertLess(sum(p in greens for p in pixels), 12, (x, y))

    def test_the_river_moves(self):
        x, y = 40 * TILE, 15 * TILE
        changed = sum(self.water[0].get_at((x + u, y + v)) != self.water[3].get_at((x + u, y + v))
                      for u in range(64) for v in range(32))
        self.assertGreater(changed, 40)


    def test_no_boat_is_drawn_over_ground_the_party_walks(self):
        """Her hull, that is: a mast may stand up past the edge of the boardwalk behind it."""
        floor = M.floor()
        for name, middle, foot, _, _ in M.BOATS:
            picture = pygame.image.load(str(ART / f"{name}.png"))
            w, h = picture.get_size()
            over = {((middle - w // 2 + x) // TILE, (foot - h + y) // TILE) for x in range(w) for y in range(h // 2, h)
                    if picture.get_at((x, y))[3] == 255}
            self.assertTrue(over.isdisjoint(floor), name)

    def test_nothing_at_the_port_hides_somebody_standing_behind_it(self):
        """The crane once did: whoever stood on the road behind it was gone from the screen."""
        things = [(name, middle, foot) for name, middle, foot, _, _ in M.BOATS]
        things += [(name, x * TILE + 16, (y + 1) * TILE) for name, (x, y) in M.FREIGHT if name != "dock-casks"]
        things += [("dock-casks", M.FREIGHT[2][1][0] * TILE + 8, 8 * TILE), ("dock-crane", *M.CRANE_AT)]
        things += [("dock-lamp-0", *lamp) for lamp in M.LAMPS]
        things += [("dock-bench", M.BENCH[0][0] * TILE + 16, (M.BENCH[0][1] + 1) * TILE)]
        for name, middle, foot in things:
            picture = pygame.image.load(str(ART / f"{name}.png"))
            w, h = picture.get_size()
            left, top = middle - w // 2, foot - h
            for x, y in M.floor():
                if (y + 1) * TILE >= foot or not (left - TILE < x * TILE < left + w and top < (y + 1) * TILE):
                    continue
                body = [(x * TILE + u, y * TILE - 5 + v) for u in range(3, 13) for v in range(20)]
                hidden = sum(0 <= px - left < w and 0 <= py - top < h and picture.get_at((px - left, py - top))[3] > 200 for px, py in body)
                self.assertLess(hidden / len(body), .62, (name, (x, y)))

    def test_nothing_at_the_port_is_ringed_in_black(self):
        """The player found the port's outlines too black beside the country round it. The old city's stones are about a tenth ink."""
        def ink(picture):
            solid = [c for y in range(picture.get_height()) for x in range(picture.get_width()) if (c := picture.get_at((x, y)))[3] == 255]
            return sum(c[0] * .3 + c[1] * .59 + c[2] * .11 < 30 for c in solid) / len(solid)
        for name in ("boat-launch", "boat-barge", "boat-net", "boat-row", "dock-crane", "dock-crates", "dock-casks", "dock-net", "dock-bench", "dock-lamp-0", "post"):
            self.assertLess(ink(pygame.image.load(str(ART / f"{name}.png"))), .08, name)
        x, y = M.PORT[0] * TILE, 7 * TILE
        self.assertLess(ink(self.ground.subsurface((x, y, M.PORT[1] * TILE - x, TILE))), .02)       # the boardwalk

    def test_the_boards_blend_more_than_one_wood(self):
        """No two boards alike: along the walk and down each jetty the colour drifts, as it does over the fields."""
        def spread(colours):
            return max(max(c[i] for c in colours) - min(c[i] for c in colours) for i in range(3))
        for x0 in M.JETTIES:
            rows = []
            for y in range(8 * TILE, 13 * TILE, 4):
                run = [self.ground.get_at((x0 * TILE + u, y))[:3] for u in range(6, 26)]
                rows.append(tuple(sum(c[i] for c in run) / len(run) for i in range(3)))
            self.assertGreater(spread(rows), 40)
            self.assertGreater(len({self.ground.get_at((x0 * TILE + u, 9 * TILE + v))[:3] for u in range(32) for v in range(32)}), 200)

    def test_the_pictures_are_what_the_painter_draws(self):
        import prepare_boats
        dock = {f"dock-{name}": getattr(prepare_towpath, f"dock_{name}")() for name in ("crates", "casks", "net", "crane", "bench")}
        dock.update({f"dock-lamp-{n}": prepare_towpath.dock_lamp(n) for n in range(M.LAMP_FRAMES)})
        dock.update({f"steam-{n}": prepare_towpath.steam(n) for n in range(M.STEAM_FRAMES)})
        for name, picture in {**prepare_boats.pieces(), **dock}.items():
            saved = pygame.image.load(str(ART / f"{name}.png"))
            self.assertEqual(pygame.image.tobytes(saved, "RGBA"), pygame.image.tobytes(picture, "RGBA"), name)


class TowpathFieldTests(unittest.TestCase):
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
        self.town, self.east = a.windehus, a.windehus.east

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
        while self.a.dialogue.active or self.case.staged() and self.a.dialogue.active:
            said += [self.a.canvas.itemcget(item, "text") for item in self.a.canvas.find_withtag(self.a.dialogue.TAG)
                     if self.a.canvas.type(item) == "text"]
            self.a._activate()
        return " ".join(said).replace("\n", " ")

    def face(self, tile):
        spot = beside(tile, self.east.floor)
        self.place(spot, BESIDE[spot[0] - tile[0], spot[1] - tile[1]])
        self.assertEqual(self.a._facing_tile(), tile)

    def music(self):
        return self.a._play_music.call_args.args[0]

    def walk_in(self):
        self.a.cave_story.update(call_stone_lead=True, east_trail_open=True)
        self.place(TRAIL_INSIDE[-1], "right")
        self.step("right")
        self.assertTrue(self.east.inside)

    # --- the watch's fence --------------------------------------------------------------------------
    def test_the_fence_stands_until_the_miller_has_sent_them(self):
        a, guard = self.a, self.a.sentry
        self.place((TRAIL_FENCE[0] - 1, TRAIL_FENCE[1]), "right")
        self.assertFalse(a._can_walk_world((TRAIL_FENCE[0] + .5) * TILE, (TRAIL_FENCE[1] + .5) * TILE))
        self.assertEqual(a.canvas.itemcget(guard.fence, "image"), str(guard.fences["trail-fence"]))
        guard.tile, guard.next = (53, 15), None
        self.place((52, 15), "right")
        a._activate()
        self.assertIn("Authorized personnel only", self.read())
        self.assertFalse(guard.open)

    def test_the_sentry_opens_the_trail_for_them_and_stands_aside(self):
        a, guard = self.a, self.a.sentry
        a.cave_story["call_stone_lead"] = True
        guard.tile, guard.next = (53, 15), None
        self.place((52, 15), "right")
        a._activate()
        said = self.read()
        self.assertIn("Two nights running", said)
        self.assertIn("drags the fence rail clear", said)
        self.assertIn("let's see how far upriver they got", said)
        self.assertTrue(guard.open and a.cave_story["east_trail_open"])
        self.assertIn(guard.tile, [post for post, _ in sentry.POSTS])
        self.assertEqual(a.canvas.itemcget(guard.fence, "image"), str(guard.fences["trail-fence-open"]))
        self.assertEqual(a.canvas.itemcget(guard.wings, "state"), "normal")
        self.assertEqual(a.canvas.coords(guard.wings), [(p * TILE - c) * guard.scale
                         for p, c in zip(STOCKADE_ORIGIN, a.world_camera)])
        for tile in TRAIL_INSIDE:
            self.assertTrue(a._can_walk_world((tile[0] + .5) * TILE, (tile[1] + .5) * TILE))
        self.assertFalse(guard.blocks((53, 18)))                # he keeps clear of the trail
        x, y = guard.tile
        self.place((x - 1, y), "right")
        a._activate()
        self.assertIn("Follow the bank east", self.read())
        guard.update(5000.0)
        guard.update(5010.0)
        self.assertIn(guard.tile, [post for post, _ in sentry.POSTS])   # no more patrolling
        self.assertEqual(validate(capture(a))["cave_story"]["east_trail_open"], True)

    def test_the_notice_points_to_the_watchman_once_they_have_a_reason(self):
        a = self.a
        a.cave_story["call_stone_lead"] = True
        self.place((TRAIL_FENCE[0] - 1, TRAIL_FENCE[1]), "right")
        a._activate()
        self.assertIn("watchman", self.read())

    # --- in and out ---------------------------------------------------------------------------------
    def test_through_the_fence_into_the_east_woods_and_back_out(self):
        a = self.a
        self.walk_in()
        self.assertTrue(a.in_town and a.outdoors)
        self.assertEqual((a._world_tile(), a.direction), (M.ARRIVAL, "right"))
        self.assertEqual(self.town.location(), "East Woods")
        self.assertEqual(self.town.objective(), M.OBJECTIVE)
        self.assertEqual(self.music(), game.GRASSLAND_MUSIC)
        self.place((40, 5))
        self.assertEqual(self.town.location(), "The Towpath")
        self.place(M.ARRIVAL, "left")
        self.step("left")
        self.assertTrue(self.east.inside)
        self.step("left")
        self.assertFalse(a.in_town or self.east.inside)
        self.assertEqual((a._world_tile(), a.direction), (TRAIL_INSIDE[0], "left"))
        self.assertEqual(a.cave, a.grassland_map)
        self.assertEqual(a.canvas.find_withtag(M.TAG), ())

    def test_the_trail_east_goes_nowhere_while_the_fence_stands(self):
        a = self.a
        self.place(TRAIL_INSIDE[-1], "right")           # (somewhere a test can put them, but no one can walk)
        self.step("right")
        self.assertFalse(self.east.inside)
        self.assertIsNotNone(TRAIL_EAST)

    def test_the_camera_looks_out_over_the_water_and_further_from_the_landing(self):
        a = self.a
        self.walk_in()
        self.place((40, 5))
        on_path = a._camera()[1]
        self.assertGreater(on_path, (5.5 * TILE) - 90)
        self.place((75, 12))
        self.assertEqual(a._camera()[1], M.HEIGHT * TILE - 180)   # the far bank in view

    def test_nothing_attacks_on_the_towpath(self):
        a = self.a
        a.random_encounters = True
        a.encounters.step = Mock(return_value=True)
        self.walk_in()
        for _ in range(8):
            self.step("right")
        self.assertEqual(a.screen, "game")
        self.assertGreater(a._world_tile()[0], M.ARRIVAL[0])

    # --- what is there --------------------------------------------------------------------------------
    def test_temur_stops_at_the_cut_marker_once(self):
        a = self.a
        self.walk_in()
        self.place((M.CUT_SEEN_FROM - 1, 6), "right")
        self.step("right")
        said = self.read()
        self.assertIn("Veskar cuts", said)
        self.assertTrue(a.cave_story["towpath_cut_marker"])
        self.step("left")
        self.step("right")
        self.assertFalse(a.dialogue.active)

    def test_each_thing_on_the_bank_says_what_it_is(self):
        a = self.a
        self.walk_in()
        a.cave_story["towpath_cut_marker"] = True
        for tile, words in ((M.MARKER, "whole"), (M.CUT_MARKER, "Fresh Veskar cuts"), (min(M.MOORINGS), "FOUR GOLD"),
                            (min(M.LOCK_SIDE), "greased"), (M.STONES[0], "WALK QUIET")):
            self.face(tile)
            a._update_interaction_hint()
            self.assertEqual(self.east.hint(tile), "INSPECT")
            a._activate()
            self.assertIn(words, self.read())
        self.face(M.SHRINE)
        self.assertEqual(self.east.hint(M.SHRINE), "SAVE")

    def test_the_dregs_pole_off_upriver_the_first_time_past_the_landing(self):
        a = self.a
        self.walk_in()
        a.cave_story["towpath_cut_marker"] = True
        self.place((M.DREGS_SEEN_FROM - 1, 5), "right")
        boat = [item for item, _, _ in self.east.boat]
        self.assertEqual(len(boat), 3 + len(M.CREW) + len(M.POLING))
        self.step("right")
        self.assertEqual(a.screen, "level_scene")
        a._activate()                                            # hurry the look upriver
        self.case.tick()
        said = self.read()
        self.assertIn("Push off, lads", said)
        self.assertEqual(a.screen, "level_scene")                # the boat casts off
        self.assertIsNotNone(self.east.run)
        a._activate()
        self.case.tick()
        self.assertTrue(a.cave_story["towpath_dregs_fled"])
        a._activate()                                            # and the look back
        self.case.tick()
        said = self.read()
        self.assertIn("the boat won't wait", said)
        self.assertIn("Hushwood", said)
        self.assertIsNone(self.east.camera)
        self.assertFalse(any(item in a.canvas.find_all() for item in boat))
        self.assertEqual(self.town.objective(), M.HUSHWOOD_OBJECTIVE)
        self.step("left")
        self.step("right")
        self.assertFalse(a.dialogue.active)                      # once
        self.east.leave()
        self.east.arrive(*M.FROM_TOMB, "down")
        self.assertEqual(self.east.boat, [])                    # gone for good

    def test_the_view_holds_still_while_the_boat_goes_and_she_is_never_seen_again(self):
        a, clock = self.a, [5000.0]
        self.walk_in()
        a.cave_story["towpath_cut_marker"] = True
        with patch("time.monotonic", lambda: clock[0]):
            self.place((M.DREGS_SEEN_FROM - 1, 5), "right")
            self.step("right")
            boat = [item for item, _, _ in self.east.boat]
            hull = next(item for item in boat if a.canvas.itemcget(item, "image") == str(a.canvas._image(self.east.scaled("dreg-boat"))))
            on_screen = lambda: self.on_screen(hull)
            for _ in range(40):
                clock[0] += .1
                self.case.tick()
                if a.dialogue.active:
                    break
            view = a.world_camera
            self.assertTrue(on_screen())                                  # the boat and the party, both in it
            self.assertTrue(self.on_screen(a.player_item))
            self.read()
            self.assertIsNotNone(self.east.run)
            places = []
            while self.east.run is not None:
                clock[0] += .05
                self.case.tick()
                self.assertEqual(a.world_camera, view)                    # the view never follows
                if self.east.run is not None:
                    places.append(a.canvas.coords(hull)[0])
                    seen = on_screen()
            self.assertEqual(places, sorted(places))
            self.assertGreater(places[-1], places[0])
            self.assertFalse(seen)                                        # clean out of the frame before she goes
            for _ in range(60):                                           # and from that moment there is no boat
                self.assertFalse(set(boat) & set(a.canvas.find_all()))
                self.assertEqual(self.east.boat, [])
                if a.dialogue.active:
                    break
                clock[0] += .05
                self.case.tick()
            self.assertIn("the boat won't wait", self.read())
        # Not on the way back past the posts, nor in from the woods, nor out of a saved journey.
        picture = lambda: str(a.canvas._image(a.windehus.east.scaled("dreg-boat")))
        shown = lambda: {a.canvas.itemcget(item, "image") for item in a.canvas.find_withtag(M.TAG)}
        self.place((88, 5))
        self.assertNotIn(picture(), shown())
        self.east.leave()
        self.east.enter()
        self.assertNotIn(picture(), shown())
        self.place((M.SHRINE[0] + 1, M.SHRINE[1]), "left")
        state = validate(capture(a))
        a._load_journey(state)
        self.place((88, 5))
        self.assertTrue(a.windehus.east.inside)
        self.assertNotIn(picture(), shown())

    def on_screen(self, item):
        left, top, right, bottom = self.a.canvas.bbox(item)
        wide, tall = self.a.canvas._value(960), self.a.canvas._value(540)
        return right > 0 and left < wide and bottom > 0 and top < tall

    def test_every_boat_has_lost_its_oars_and_they_work_out_why_once(self):
        a = self.a
        self.walk_in()
        a.cave_story["towpath_cut_marker"] = True
        for n, (name, _, _, tiles, seen) in enumerate(M.BOATS):
            self.face(min(tiles))
            self.assertEqual(self.east.hint(min(tiles)), "INSPECT")
            a._activate()
            said = self.read()
            self.assertIn(seen[:18], said, name)
            self.assertEqual("followed by water" in said, n == 0)

    def test_the_port_moves_with_the_water_and_stops_when_they_leave(self):
        a, c, east = self.a, self.a.canvas, self.east
        self.walk_in()
        a.cave_story["towpath_cut_marker"] = True
        self.place((33, 6), "down")
        for _ in range(M.FRAMES * len(east.water)):                      # the water in view, all painted
            east.animate(.01)
        lamps, steam, dips, coloured = set(), set(), set(), []
        rest = [c.coords(east.places[index][0]) for index, *_ in east.afloat]
        for beat in range(1, 40):
            east.animate(beat * spillway.FRAME_SECONDS + .01)
            lamps.add(c.itemcget(east.lit[0], "image"))
            steam.add(c.itemcget(east.steam, "image"))
            for (index, *_), (x, y) in zip(east.afloat, rest):
                now = c.coords(east.places[index][0])
                self.assertEqual(now[0], x)
                dips.add(abs(now[1] - y))
        self.assertEqual((len(lamps), len(steam)), (M.LAMP_FRAMES, M.STEAM_FRAMES))
        self.assertEqual(len(dips), 2)                                   # at rest, or a pixel of the art lower
        self.assertLessEqual(max(dips), c._value(east.scale) + 1)
        east.leave()
        self.assertFalse(c.find_withtag(M.TAG))
        east.animate(99)                                                 # nothing left to move, and nothing breaks

    def test_the_crane_can_be_looked_at_from_the_road(self):
        self.walk_in()
        self.a.cave_story["towpath_cut_marker"] = True
        for tile in M.CRANE:
            self.face(tile)
            self.assertEqual(self.east.hint(tile), "INSPECT")
            self.a._activate()
            self.assertIn("steam crane", self.read())

    def test_fenn_is_back_at_his_bench_once_the_dregs_are_gone(self):
        a, east = self.a, self.east
        self.walk_in()
        a.cave_story["towpath_cut_marker"] = True
        self.assertLessEqual(east.fenns_tiles(), east.floor)     # nobody there yet, and nothing to bump into
        self.assertNotIn("fenn", a.dialogue_actors)
        self.face(M.CRANE and min(M.CRANE))
        a._activate()
        self.assertIn("left in a hurry", self.read())
        self.place((M.DREGS_SEEN_FROM - 1, 5), "right")
        self.step("right")
        for _ in range(3):                                       # hurry the look, the boat and the look back
            a._activate()
            self.case.tick()
            self.read()
        self.assertTrue(a.cave_story["towpath_dregs_fled"])
        self.assertTrue(east.fenns_tiles().isdisjoint(east.floor))
        for again in (False, True):                              # on this same walk, and the next time they come
            if again:
                east.leave()
                self.assertNotIn("fenn", a.dialogue_actors)
                east.enter()
            him = a.dialogue_actors["fenn"][0]
            x, y = M.FENN.tile
            self.place((x, y + 1), "up")
            self.assertTrue(self.on_screen(him))
            self.assertEqual(east.hint(a._facing_tile()), "TALK")
            self.step("up")
            self.assertEqual(a._world_tile(), (x, y + 1))        # he is in the way, and so is the bench
            a._activate()
            self.assertEqual("first customers" in self.read(), not again)
            self.assertEqual((a.screen, a.trader), ("shop", traders.FENN))
            self.assertEqual(a.canvas.itemcget(him, "image"), str(east.fenn_faces["down"]))
            a._back()
            self.assertEqual(a.screen, "game")
            self.assertFalse(a.canvas.find_withtag("shop"))
        for tile in M.BENCH:
            self.face(tile)
            self.assertEqual(east.hint(tile), "INSPECT")
            a._activate()
            self.assertIn("brass scale", self.read())
        self.face(min(M.CRANE))
        a._activate()
        self.assertIn("boiler lit", self.read())

    def test_fenn_is_seen_to_have_a_way_up_before_he_is_met_at_the_top_of_it(self):
        a, east = self.a, self.east
        self.walk_in()
        a.cave_story["towpath_cut_marker"] = a.cave_story["towpath_dregs_fled"] = True
        east.leave()
        east.enter()
        self.assertFalse(east.fenn_is_up())
        self.face(M.CREW_STEPS)
        a._activate()
        self.assertTrue(self.read())                             # his steps, behind the bench
        for x in (M.FENN_UP_FROM - 1, M.FENN_UP_FROM):
            self.assertFalse(east.fenn_is_up())
            self.place((x - 1, 5), "right")
            self.step("right")
            self.read()
        self.assertTrue(east.fenn_is_up())                       # gone on ahead, once they are past where they could see him go
        self.assertNotIn("fenn", a.dialogue_actors)
        self.place((M.CART[0][0] + 1, M.CART[0][1]), "left")
        self.assertEqual(east.hint(a._facing_tile()), "INSPECT")
        a._activate()
        self.assertTrue(self.read())                             # and there is his cart
        self.assertEqual(a._world_tile()[1] < 0 and self.town.location(), "The Keepers' Ledge")

    def test_nothing_on_the_road_goes_off_up_on_the_ledge(self):
        a = self.a
        self.walk_in()
        a.cave_story["towpath_cut_marker"] = a.cave_story["towpath_dregs_fled"] = True
        a.cave_story.pop("freight_tag", None)
        for x in range(M.COURT[0], M.COURT[2] + 1):
            self.assertFalse(self.east.on_step((x, M.COURT[3])))
        self.assertFalse(a.dialogue.active or a.cave_story.get("freight_tag"))

    def test_the_way_past_fenn_is_two_tiles_wide(self):
        gone = {M.FENN.tile, *M.BENCH}
        for x in {x for x, _ in gone}:
            self.assertEqual({y for y in range(4, 7) if (x, y) in M.floor() - gone}, {5, 6})
            self.assertNotIn((x, 3), M.floor())                  # and nobody can be behind them

    def test_fenn_knows_old_bronze_when_he_sees_it_once(self):
        a = self.a
        a.cave_story["towpath_dregs_fled"] = a.cave_story["fenn_met"] = True
        self.walk_in()
        for bronze, told in ((0, False), (2, True), (2, False)):
            a.materials["Drowned Bronze"] = bronze
            self.face(M.FENN.tile)
            a._activate()
            self.assertEqual("bell bronze" in self.read(), told)
            a._back()

    def test_the_party_can_walk_out_along_a_jetty(self):
        a = self.a
        self.walk_in()
        x, end = M.JETTIES[0], max(y for _, y in M.marks("j"))
        self.place((x, 6))
        for _ in range(end - 6):
            self.step("down")
        self.assertEqual(a._world_tile(), (x, end))
        self.step("down")
        self.assertEqual(a._world_tile(), (x, end))                       # and no further

    def test_a_journey_saved_at_the_landing_is_picked_up_there(self):
        a = self.a
        self.walk_in()
        self.face(M.SHRINE)
        spot = a._world_tile()
        a._activate()
        self.assertEqual((a.screen, a.save_scene.mode), ("save_slots", "save"))
        a.screen = "game"
        state = validate(capture(a))
        self.assertEqual(state["below"], "towpath")
        a._load_journey(state)
        self.town, self.east = a.windehus, a.windehus.east          # the game sets the world up afresh
        self.assertTrue(a.in_town and self.east.inside)
        self.assertEqual((a.screen, a._world_tile(), a.dialogue.active), ("game", spot, False))
        self.assertEqual(self.music(), game.GRASSLAND_MUSIC)
        a._load_journey(dict(state, x=.5 * TILE, y=.5 * TILE))   # a map that has since changed
        self.assertEqual(a._world_tile(), M.RESUME)
        with self.assertRaises(SaveError):
            validate(dict(state, cave_story=dict(state["cave_story"], east_trail_open="yes")))
        a.windehus.east.leave()
        a.windehus.leave(TRAIL_INSIDE[-1], "left")
        self.assertNotIn("below", capture(a))


class MillSendsThemEastTests(unittest.TestCase):
    def setUp(self):
        self.town = test_windehus_town.WindehusTownTests()
        self.town.setUp()
        self.addCleanup(self.town.doCleanups)
        self.a = self.town.a
        self.a._recruit(self.a.party.pop())
        self.a.temur_story = "joined"
        self.a.cave_story["mill_reunion"] = True
        self.town.walk_in()

    def talk(self, walk_in=True):
        a = self.a
        if walk_in:
            self.town.walk_in_at("mill")
        self.town.place(8, 9, "right")
        a._activate()
        said = []
        for _ in range(400):
            if not a.dialogue.active:
                break
            said += [a.canvas.itemcget(item, "text") for item in a.canvas.find_withtag(a.dialogue.TAG)
                     if a.canvas.type(item) == "text"]
            a._activate()
        self.assertFalse(a.dialogue.active)
        return " ".join(said).replace("\n", " ")

    def test_after_the_thanks_they_talk_over_the_rubbing_and_are_sent_east(self):
        a = self.a
        a.windehus.deep.record("seen", "clear")
        said = self.talk()
        self.assertIn("The whole square passed a hat round", said)
        self.assertIn("A Call Stone", said)
        self.assertIn("take the east trail by the woods", said)
        self.assertTrue(a.cave_story["call_stone_lead"])
        self.assertEqual(a.windehus.objective(), M.OBJECTIVE)
        self.assertTrue(a.roost.due())
        self.assertNotIn("roost", a.cave_story)
        self.assertFalse(a.drovers_gate.open)
        self.assertIn("watchman knows", self.talk(walk_in=False))

    def test_a_town_that_has_already_thanked_them_still_has_the_talk_waiting(self):
        a = self.a
        a.windehus.deep.record("seen", "clear", "thanked")
        said = self.talk()
        self.assertNotIn("passed a hat", said)
        self.assertIn("Nobody moves Granina", said)
        self.assertTrue(a.cave_story["call_stone_lead"])


if __name__ == "__main__":
    unittest.main()
