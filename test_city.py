"""Velakanta, the sunken city (city.py, city_map.py, river_key.py): under the tomb, up into the chapel.

The map: each lamp that is lit drops the river one terrace and no more, everything in the city can be
reached once they all are, and whatever a lamp or a door asks for can be learned and read before it. The
pictures cover the map, the river lies exactly where the map says a tile is under water, and nothing is
ringed in black. In the game: the key turns up in the tomb and only there, the river door opens for it,
the river goes down when a lamp is lit, the bells want their verse in order, the stair opens from below
and stays open, the chests pay out once, nothing attacks, and a journey saved down there picks up there.

The houses (city_rooms.py): every doorway is in the middle of its house and of a tile, everything in a room can
be walked up to, nothing in one covers whoever stands behind it, and what is found in one is found once."""
from pathlib import Path
import random
import unittest
from unittest.mock import Mock, patch

import pygame

import Caldrona_Lite as game
import city
import city_map as M
import city_rooms
import prepare_city
import prepare_city_rooms
import river_key
import test_battle_ui
import thorn_song
import tomb_map
from display_settings import DisplayConfig
from equipment import CATALOG
from research import initialize_research
from save_game import SaveError, capture, validate
from stats import TEMUR, member
from story_items import carried
from test_river import reach

TILE = 16
ART = Path(__file__).resolve().parent / "assets" / "city"


def setUpModule():
    """The key has to be won in these tests, whether or not it is being lent for testing (river_key.LENT)."""
    lent = patch.object(river_key, "LENT", False)
    lent.start()
    unittest.addModuleCleanup(lent.stop)


def beside(tile):
    x, y = tile
    return ((x, y + 1), (x - 1, y), (x + 1, y), (x, y - 1))


def city_wide(spot, walk):
    """Everywhere that can be walked to from here, in and out of the houses."""
    ends = [(tile, M.ROOM_DOOR[key]) for tile, key in M.DOORWAYS.items()]
    seen, more = set(), {spot}
    while more:
        here = set().union(*(reach(tile, walk) for tile in more))
        seen |= here
        more = {(x, y - 1) for street, (x, y) in ends if (street[0], street[1] + 1) in here} - seen
    return seen


def ground(lamps, doors=()):
    """The floor the party can walk with so many lamps lit and these doors open."""
    shut = set().union(*(M.seal_tiles(key) for key in M.DOORS if key not in doors))
    return {tile for tile in M.floor() - shut if M.dry(tile, lamps)}


class CityMapTests(unittest.TestCase):
    def test_each_lamp_opens_the_next_terrace_and_no_more(self):
        """In at the top with nothing lit: the avenue. Then the market, the songhouse and the low road."""
        rooms = ({"The Avenue", "The River Landing"}, {"The Market", "Potters' Lane", "Lampwrights' Lane"},
                 {"The Songhouse"}, {"The Low Road"})
        seen = set()
        for lamps, new in enumerate(rooms):
            here = {M.room(tile) for tile in reach(M.ARRIVAL, ground(lamps))}
            seen |= new
            self.assertTrue(seen <= here, lamps)
            later = set().union(*rooms[lamps + 1:]) if lamps < 3 else set()
            self.assertFalse(later & here, lamps)
        for n, key in enumerate(M.LAMP_ORDER):
            (x, y), _ = M.GREAT_LAMPS[key]
            for lamps in range(4):
                near = any(spot in reach(M.ARRIVAL, ground(lamps)) for spot in beside((x, y)))
                self.assertEqual(near, lamps >= n, (key, lamps))

    def test_once_every_lamp_is_lit_the_city_is_one_piece(self):
        walk = ground(3, M.DOORS)
        self.assertEqual(walk, M.floor())
        self.assertEqual(city_wide(M.ARRIVAL, walk), walk)
        self.assertNotIn((50, 42), reach(M.ARRIVAL, ground(3)))      # the store, till its seal answers
        for tile in (*M.STELES, *M.CHESTS, *M.SHRINES, *(t for tiles in M.BELLS.values() for t in tiles)):
            self.assertTrue(any(spot in walk for spot in beside(tile)), tile)
        for tiles, _ in M.MURALS.values():
            for x, y in tiles:
                self.assertIn((x, y), walk)
                self.assertEqual(M.at(x, y - 1), M.ROCK)
        for tile in (*M.WAY_IN, *M.CHAPEL_DOOR, *M.WAYS_OUT):
            self.assertEqual(M.at(*tile), M.OUT)
        self.assertTrue(M.FROM_CHAPEL in walk and M.ARRIVAL in walk)

    def test_whatever_stops_the_party_is_something_it_can_see(self):
        """Every edge of the streets is a wall, a house, the river, or something standing there."""
        walk = ground(3, M.DOORS)
        for x, y in walk:
            for spot in beside((x, y)):
                if spot not in walk:
                    self.assertTrue(M.at(*spot) in (M.ROCK, M.HOUSE, M.OUT) or spot in M.SOLID or 56 <= spot[1] < M.STREETS, (spot, M.at(*spot)))

    def test_every_house_is_walked_into_through_its_middle(self):
        """The doorway is on a tile, with as much wall to one side of it as the other, and the way out is under it."""
        walk = ground(3, M.DOORS)
        self.assertEqual(len(M.DOORWAYS), len(city_rooms.ROOMS))
        for left, _, right, bottom, _, height, key in M.HOUSES:
            if key is None:
                continue
            x, y = M.STREET_DOOR[key]
            self.assertEqual((x - left, y), (right - x, bottom), key)
            self.assertEqual(M.at(x, y), M.HOUSE)
            self.assertIn((x, y + 1), walk, key)
            room, (x0, y0), (across, _) = city_rooms.ROOMS[key], M.corner(key), city_rooms.ROOMS[key].size
            x, y = M.ROOM_DOOR[key]
            self.assertEqual(x - x0, x0 + across - 1 - x, key)
            self.assertEqual((M.indoors((x, y)), M.room((x, y - 1))), (key, room.title))
            self.assertTrue(all(M.dry((x, y - 1), lamps) == M.dry((M.STREET_DOOR[key][0], bottom + 1), lamps) for lamps in range(4)), key)

    def test_everything_in_a_room_can_be_walked_up_to(self):
        for key, room in city_rooms.ROOMS.items():
            x, y = M.ROOM_DOOR[key]
            near = reach((x, y - 1), {tile for tile in M.floor() if M.indoors(tile) == key})
            self.assertEqual(near, {tile for tile in M.floor() if M.indoors(tile) == key}, key)
            solid = set(M.inside(key, city_rooms.solid(room)))
            self.assertTrue(M.SOLID >= solid)
            for name, look in room.looks.items():
                tiles = M.inside(key, look.tiles)
                self.assertTrue(any(spot in near for tile in tiles for spot in beside(tile)), (key, name))
                self.assertTrue(all(tile in solid or M.at(*tile) == M.ROCK for tile in tiles), (key, name))
                self.assertTrue(look.finds or not look.after, (key, name))
        names = [name for room in city_rooms.ROOMS.values() for name in room.looks] + list(M.STREET_LOOKS)
        self.assertEqual(len(names), len(set(names) - {key for key, _ in M.CHESTS.values()}))
        streets = {tile for tile in M.floor() if tile[1] < M.STREETS}
        for name, look in M.STREET_LOOKS.items():
            self.assertTrue(set(look.tiles) <= M.SOLID)
            self.assertTrue(any(spot in streets for tile in look.tiles for spot in beside(tile)), name)

    def test_what_was_left_in_the_streets_blocks_no_doorway(self):
        spots = [(x + dx, y + dy) for _, x, y, wide, deep in M.DRESSING for dx in range(wide) for dy in range(deep)]
        self.assertEqual(len(spots), len(set(spots)))
        others = {*M.STATUES, *M.POSTS, *M.PILLARS, *M.JARS, *M.BOLLARDS, *M.CHESTS, *M.SHRINES, *M.STELES,
                  *(tile for tiles in M.BELLS.values() for tile in tiles), *((x + dx, y) for x, y in M.STALLS for dx in range(3))}
        for x, y in spots:
            self.assertEqual(M.at(x, y), M.FLOOR, (x, y))
            self.assertNotIn((x, y), others)
            self.assertNotIn((x, y - 1), M.DOORWAYS)

    def test_a_room_is_seen_whole_and_by_itself(self):
        """The view stands on the middle of it, and no other room or street comes into the picture."""
        lit = [(x, y) for y in range(M.HEIGHT) for x in range(M.WIDTH) if M.at(x, y) != M.ROCK]
        for key in city_rooms.ROOMS:
            left, top = M.room_view(key)
            shown = {M.indoors((x, y)) for x, y in lit
                     if left - 16 < x * TILE < left + 336 and top - 16 < (y - 2) * TILE + 32 and (y - 2) * TILE < top + 196}
            self.assertEqual(shown, {key})
            x, y = M.ROOM_DOOR[key]
            self.assertEqual((left + 160, top + 180 > (y + 1) * TILE), (x * TILE + 8, True), key)

    def test_every_word_asked_for_can_be_had_first(self):
        for n, key in enumerate(("avenue", "market", "store")):
            near = reach(M.ARRIVAL, ground(3 if key == "store" else n))
            for word in M.SEALS[key][2]:
                stone = next((tile for tile, w in M.STELES.items() if w == word), None)
                if stone is None:                                    # one of the tomb's, that its own seals ask for
                    self.assertTrue(any(word in answer for _, _, answer, _, _ in tomb_map.SEALS.values()), word)
                else:
                    self.assertTrue(any(spot in near for spot in beside(stone)), word)
        market, song = reach(M.ARRIVAL, ground(1)), reach(M.ARRIVAL, ground(2))
        self.assertIn(M.MURALS["bargain"][0][0], market)
        self.assertIn("THE LAMP KEEPS THE RIVER", M.MURALS["bargain"][1][1])
        self.assertEqual([M.WORDS[word] for word in M.SEALS["market"][2]], ["lamp", "keep", "river"])
        for verse in ("verse1", "verse2"):
            self.assertIn(M.MURALS[verse][0][0], song)
        written = " ".join(M.MURALS["verse1"][1] + M.MURALS["verse2"][1])
        places = [written.index(f"BY THE {M.WORDS[word].upper()}") if word in ("rivo", "luma", "kanta") else
                  written.index("MOUNTAIN" if word == "shala" else "SLEEP") for word in M.VERSE]
        self.assertEqual(places, sorted(places))
        self.assertEqual(set(M.VERSE), set(M.BELLS))
        self.assertNotIn("nokta", {word for _, _, answer, _, _ in M.SEALS.values() for word in answer} | set(M.VERSE))

    def test_a_saved_visit_has_to_have_been_possible(self):
        good = dict(M.fresh_progress(), entered=True, words=["luma", "rivo"], lamps=["avenue", "market"], chests=["avenue", "till"])
        self.assertTrue(M.valid_progress(M.fresh_progress()) and M.valid_progress(good))
        for bad in (None, {}, dict(good, lamps=["market"]), dict(good, seals=["store"]), dict(good, words=["shala"]),
                    dict(good, entered=1), dict(good, chests=["avenue", "avenue"]), dict(good, chests=["loom"]), dict(good, read=["nothing"])):
            self.assertFalse(M.valid_progress(bad), bad)
        self.assertTrue(M.valid_progress(dict(good, lamps=list(M.LAMP_ORDER), seals=["store"])))


class RiverKeyTests(unittest.TestCase):
    def story(self, **more):
        return {"tomb": dict(tomb_map.fresh_progress(), seals=list(tomb_map.SEAL_ORDER)), **more}

    def test_it_waits_for_odras_vault_and_there_is_only_one(self):
        early = {"tomb": dict(tomb_map.fresh_progress(), seals=["porch"])}
        lucky = Mock(random=Mock(return_value=0.0))
        self.assertFalse(river_key.won(early, lucky) or river_key.won({}, lucky))
        self.assertNotIn(river_key.TRIES, early)
        story = self.story()
        self.assertTrue(river_key.won(story, lucky))
        self.assertTrue(story[river_key.FLAG])
        self.assertFalse(river_key.won(story, lucky))

    def test_every_fight_without_it_brings_it_nearer(self):
        story, unlucky = self.story(), Mock(random=Mock(return_value=.9999))
        self.assertEqual(river_key.chance(story), 2)
        for n in range(49):
            self.assertFalse(river_key.won(story, unlucky))
            self.assertEqual(river_key.chance(story), 4 + 2 * n)
            self.assertTrue(river_key.valid(story))
        self.assertTrue(river_key.won(story, unlucky))               # the fiftieth is certain
        rng, took = random.Random(3), []
        for _ in range(4000):
            story, n = self.story(), 1
            while not river_key.won(story, rng):
                n += 1
            took.append(n)
        self.assertAlmostEqual(sum(took) / len(took), 8.5, delta=.4)
        self.assertGreater(sum(n <= 14 for n in took) / len(took), .87)

    def test_what_a_save_can_say_of_it(self):
        self.assertTrue(river_key.valid({}))
        for bad in ({river_key.TRIES: -1}, {river_key.TRIES: 50}, {river_key.TRIES: True}, {river_key.DOOR: True}):
            self.assertFalse(river_key.valid(bad), bad)


class CityArtTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ground = pygame.image.load(str(ART / "ground.png"))

    def test_the_pictures_cover_the_map(self):
        size = M.WIDTH * TILE, M.HEIGHT * TILE
        self.assertEqual(self.ground.get_size(), size)
        for lamps in range(4):
            for frame in range(6):
                self.assertEqual(pygame.image.load(str(ART / f"water-{lamps}-{frame}.png")).get_size(), (size[0], M.STREETS * TILE))
        for key in M.LAMP_ORDER:
            left, top = M.drain_view(key)
            self.assertTrue(0 <= left <= size[0] - 320 and 0 <= top <= M.STREETS * TILE - 180, key)
            for step in range(M.DRAIN_STEPS):
                wide, tall = pygame.image.load(str(ART / f"drain-{key}-{step}.png")).get_size()
                self.assertTrue(wide >= 320 and tall >= 180, key)

    def test_the_river_lies_where_the_map_says(self):
        for lamps in range(4):
            water = pygame.image.load(str(ART / f"water-{lamps}-0.png"))
            boxes = tuple(M.strips(lamps))
            for x, y in {tile for tile in M.floor() if tile[1] < M.STREETS}:
                deep = water.get_at((x * TILE + 8, y * TILE + 8))[3] > 90
                if M.at(x, y) == M.STEPS:                            # the river's edge can cross a step
                    if abs(M.HEIGHTS[y][x] - M.SURFACES[lamps]) < .3:
                        continue
                    deep = any(water.get_at((x * TILE + u, y * TILE + v))[3] > 90 for u, v in ((8, 11), (8, 5)))
                if not deep and any((x + dx, y + dy) in M.SOLID for dx in (-1, 0, 1) for dy in (0, 1, 2, 3)):
                    continue                                         # something tall stands up through it here
                self.assertEqual(deep, not M.dry((x, y), lamps), ((x, y), lamps))
                if deep:
                    self.assertTrue(any(x0 <= x < x1 and y0 <= y < y1 for x0, y0, x1, y1 in boxes), ((x, y), lamps))

    def test_the_streets_are_lit_and_the_dark_beyond_is_dark(self):
        light = lambda x, y: sum(self.ground.get_at((x, y))[:3]) / 3
        for x, y in M.floor():
            tone = sum(light(x * TILE + u, y * TILE + v) for u in (3, 8, 13) for v in (3, 8, 13)) / 9
            self.assertGreater(tone, 34, (x, y))
        for x, y in ((3, 10), (78, 40), (62, 50), (3, 45)):
            self.assertLess(light(x * TILE + 8, y * TILE + 8), 12, (x, y))

    def test_nothing_hides_somebody_standing_behind_it(self):
        """The rule from the port. Columns and statues stand against a wall, and the bells are low."""
        things = prepare_city.standing()
        for x, y in M.floor() - M.SOLID:
            foot = (y + 1) * TILE
            near = [thing for thing in things if thing[0] > foot and thing[2] < x * TILE + 13
                    and thing[2] + thing[1].get_width() > x * TILE + 3 and thing[3] < foot]
            body = [(x * TILE + u, foot - 21 + v) for u in range(3, 13) for v in range(20)] if near else ()
            hidden = sum(any(0 <= px - left < s.get_width() and 0 <= py - top < s.get_height() and s.get_at((px - left, py - top))[3] > 200
                             for _, s, left, top, _ in near) for px, py in body)
            self.assertLess(hidden / max(1, len(body)), .66, (x, y))
        for x, y in (*M.STATUES, *M.PILLARS):
            self.assertIn(M.at(x, y - 1), (M.ROCK, M.HOUSE), (x, y))

    def test_nothing_in_a_room_covers_whoever_walks_behind_it(self):
        """The furniture is part of the ground, so a person is always over it. It has to keep to its own tiles."""
        bare = pygame.Surface((M.WIDTH * TILE, M.HEIGHT * TILE))
        bare.fill((90, 90, 90))
        with patch.object(prepare_city_rooms, "threshold_stone"):
            prepare_city_rooms.furnish(bare, prepare_city.light_map())
        flat = {(x0 + x + dx, y0 + y + dy) for key, room in city_rooms.ROOMS.items() for x0, y0 in (M.corner(key),)
                for name, x, y, wide, _ in room.pieces if name in city_rooms.FLAT for dx in range(-1, wide + 1) for dy in range(-1, 4)}
        for x, y in M.floor() - flat:
            if True:
                over = sum(bare.get_at((x * TILE + u, y * TILE + v))[:3] != (90, 90, 90) for u in range(TILE) for v in range(TILE))
                self.assertLess(over, 56, (x, y))

    def test_the_river_door_is_as_wide_as_the_stair_behind_it(self):
        """Two tiles, the same as the sarcophagus and the stair, so whoever goes through it goes through the middle."""
        tomb = pygame.image.load(str(ART.parent / "tomb" / "ground.png"))
        (x, y), (x1, _) = tomb_map.RIVER_DOOR
        self.assertEqual(x1 - x, 1)
        seam = [u for u in range(-16, 48) if (c := tomb.get_at((x * TILE + u, y * TILE - 6)))[2] > c[0] * 1.8]
        self.assertEqual((min(seam), max(seam)), (15, 16))
        for f in range(5):
            self.assertEqual(pygame.image.load(str(ART.parent / "tomb" / f"seal-river-{f}.png")).get_size(), (32, 32))
        opened = pygame.image.load(str(ART.parent / "tomb" / "seal-river-4.png"))
        dark = [u for u in range(32) if sum(opened.get_at((u, 9))[:3]) < 90]
        self.assertEqual(min(dark), 31 - max(dark))
        self.assertGreater(len(dark), 20)

    def test_nothing_in_the_city_is_ringed_in_black(self):
        for name in ("statue", "pillar", "post", "stall", "jars", "bollard", "rail-0", *(f"lamp-{key}" for key in M.GREAT_LAMPS), *(f"bell-{word}" for word in M.BELLS)):
            s = pygame.image.load(str(ART / f"{name}.png"))
            inked = [sum(s.get_at((x, y))[:3]) < 75 for y in range(s.get_height()) for x in range(s.get_width()) if s.get_at((x, y))[3]]
            self.assertLess(sum(inked) / len(inked), .06, name)


class CityFieldTests(unittest.TestCase):
    def setUp(self):
        self.case = test_battle_ui.BattleIntegrationTests()
        self.case.setUp()
        self.addCleanup(self.case.tearDown)
        a = self.a = self.case.app
        a._play_music, a._play_sfx, a._fade_music, a._raise_music = Mock(), Mock(), Mock(), Mock()
        a.grass_intro_seen = a.route_map = a.cordon_open = True
        a._change_area(True)
        a.party.append(member("Temur", TEMUR))
        initialize_research(a.party[-1])
        a.temur_story = "joined"
        a.encounters.step = Mock(return_value=False)
        a.cave_story.update(call_stone_lead=True, east_trail_open=True, towpath_cut_marker=True, towpath_dregs_fled=True)
        a.cave_story["tomb"] = dict(tomb_map.fresh_progress(), entered=True, done=True, seals=list(tomb_map.SEAL_ORDER),
                                    words=[word for word in tomb_map.WORDS if word != "nokta"])
        self.town = a.windehus

    city = property(lambda self: self.a.windehus.city)
    tomb = property(lambda self: self.a.windehus.tomb)

    def place(self, tile, direction):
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

    def go_in(self, lamps=0, **story):
        """Down through the river door, not for the first time, with so many lamps already lit."""
        a = self.a
        a.cave_story.update({river_key.FLAG: True, river_key.DOOR: True}, **story)
        a.cave_story["city"] = dict(M.fresh_progress(), entered=True)
        if lamps:
            a.cave_story["city"] = dict(M.fresh_progress(), entered=True, words=["rivo", "luma"], lamps=list(M.LAMP_ORDER[:lamps]))
        self.town._go_under(self.city.enter, town=False)
        self.case.tick()

    def face(self, tile):
        for spot, direction in zip(beside(tile), ("up", "right", "left", "down")):
            if self.city.walkable((spot[0] + .5) * TILE, (spot[1] + .5) * TILE):
                self.place(spot, direction)
                self.assertEqual(self.a._facing_tile(), tile)
                return
        self.fail(f"nowhere to stand by {tile}")

    def use(self, tile):
        self.face(tile)
        self.a._activate()
        return self.read()

    def solve(self, key):
        """Set the sockets of a lamp or a door, from beside it, and press."""
        a, (x, y, answer) = self.a, M.SEALS[key][:3]
        self.place((x, y + 4) if key in M.DOORS else (x, y + 1), "up")
        self.assertEqual(self.city.hint(a._facing_tile()), "SEAL")
        a._activate()
        self.assertEqual(a.screen, "tomb_seal")
        puzzle = self.city.puzzle
        self.assertFalse(puzzle.missing(), key)
        for i, word in enumerate(answer):
            while puzzle.word(i) != word:
                puzzle.turn(i, 1)
        a._activate()
        self.assertTrue(puzzle.answered)
        puzzle._open()
        self.assertEqual(a.screen, "level_scene")

    def hurry(self):
        self.a._activate()
        self.case.tick()
        self.assertEqual(self.a.screen, "game")
        return self.read()

    # --- the key and the way in -------------------------------------------------------------------
    def test_the_key_can_be_lent_for_testing(self):
        """In hand from the start, on the Story page and at the door; in a save only once it has opened something."""
        a = self.a
        face = (tomb_map.RIVER_DOOR[0][0], tomb_map.RIVER_DOOR[0][1] - 1)
        self.town._go_under(self.tomb.enter, town=False)
        self.read()
        self.assertNotIn("River Key", carried(a))
        self.assertEqual(self.tomb.hint(face), "READ")
        with patch.object(river_key, "LENT", True):
            self.assertIn("River Key", carried(a))
            self.assertEqual(self.tomb.hint(face), "UNLOCK")
            a.encounters.rng = Mock(random=Mock(return_value=0))
            self.tomb.won()                                  # and there is only the one, so none is dropped
            self.assertFalse(self.tomb.left_key)
            for unchanged in (river_key.FLAG, river_key.TRIES, river_key.DOOR):
                self.assertNotIn(unchanged, a.cave_story)
            validate(capture(a))
            self.tomb._river_opened()
            self.read()
        self.assertTrue(a.cave_story[river_key.FLAG] and a.cave_story[river_key.DOOR])
        self.assertTrue(river_key.valid(a.cave_story))
        self.assertIn("It opened", carried(a)["River Key"])
        validate(capture(a))

    def test_a_fight_won_in_the_tomb_can_leave_the_key(self):
        a = self.a
        self.town._go_under(self.tomb.enter, town=False)
        a.encounters.rng = Mock(random=Mock(return_value=.5))
        self.tomb.won()
        self.tomb.after_battle()
        self.assertFalse(a.dialogue.active)
        self.assertEqual(a.cave_story[river_key.TRIES], 1)
        a.encounters.rng.random.return_value = .03
        self.tomb.won()
        self.tomb.after_battle()
        self.assertIn("River Key", self.read())
        self.assertIn("River Key", carried(a))
        self.tomb.after_battle()
        self.assertFalse(a.dialogue.active)
        validate(capture(a))

    def test_the_river_door_opens_for_the_key_and_not_before(self):
        a = self.a
        self.town._go_under(self.tomb.enter, town=False)
        self.place(tomb_map.RIVER_DOOR[0], "up")
        face = a._facing_tile()
        self.assertEqual(self.tomb.hint(face), "READ")
        a._activate()
        self.assertIn("might still", self.read())
        self.step("up")
        self.assertEqual(a._world_tile(), tomb_map.RIVER_DOOR[0])
        a.cave_story[river_key.FLAG] = True
        self.assertEqual(self.tomb.hint(face), "UNLOCK")
        a._activate()
        self.assertEqual(a.screen, "level_scene")
        self.assertIn("a stair goes down", self.hurry())
        self.assertIsNone(self.tomb.hint(face))
        self.assertEqual(self.tomb.progress["seals"], list(tomb_map.SEAL_ORDER))
        self.step("up")
        self.assertTrue(self.city.inside and not self.tomb.inside)
        self.assertEqual((a._world_tile(), a.direction), (M.ARRIVAL, "down"))
        self.assertIn("It's a street", self.read())
        self.assertIn("a lot of streets", self.hurry())
        self.assertIn("ask the houses", self.hurry())
        self.assertEqual(self.town.location(), "Velakanta \u00b7 The Drowned Stair")
        self.assertEqual(self.town.objective(), "Light the keepers' lamps (0 of 3)")
        self.assertEqual(a._area_music(), game.CITY_MUSIC)
        self.place((68, 3), "up")
        self.step("up")
        self.assertTrue(self.tomb.inside and not self.city.inside)
        self.assertEqual(a._area_music(), game.CITY_MUSIC)       # the same track, so it never stops at the door
        self.assertTrue(game.CITY_MUSIC.is_file())
        self.assertEqual((a._world_tile(), a.direction), (tomb_map.RIVER_DOOR[0], "down"))
        self.step("up")
        self.step("up")
        self.assertTrue(self.city.inside)
        self.assertFalse(a.dialogue.active)                          # only the first time

    def test_they_keep_to_their_side_of_the_stairs(self):
        """The doorways between the tomb, the city and the chapel are two wide: right in is right out."""
        a = self.a
        self.go_in()
        for half in (0, 1):
            self.place((M.WAY_IN[half][0], 3), "up")
            self.step("up")
            self.assertEqual((self.tomb.inside, a._world_tile()), (True, tomb_map.RIVER_DOOR[half]))
            self.step("up")
            self.assertEqual((self.city.inside, a._world_tile()), (True, (M.ARRIVAL[0] + half, M.ARRIVAL[1])))
        a.cave_story[city.STAIR] = True
        for half in (1, 0):
            self.place((M.CHAPEL_DOOR[half][0], 30), "up")
            self.step("up")
            self.assertEqual((a.in_town, a._world_tile()), (False, (city.ChapelStair.DOORSTEP[0] + half, city.ChapelStair.DOORSTEP[1])))
            self.step("down")
            self.assertEqual((self.city.inside, a._world_tile()), (True, (M.FROM_CHAPEL[0] + half, M.FROM_CHAPEL[1])))

    def test_the_first_sight_of_it(self):
        """The view goes out along the avenue to the railing, waits there while they look, and comes back to them."""
        a = self.a
        a.cave_story.update({river_key.FLAG: True, river_key.DOOR: True})
        self.town._go_under(self.city.enter, town=False)
        self.case.tick()
        home = a.world_camera
        self.read()
        for seconds, goal, words in ((city.LOOK_OUT, city.RAIL_VIEW, "not a footprint"), (city.LOOK_BACK, home, "That's the roof")):
            self.assertEqual((a.screen, self.city.scene[0]), ("level_scene", "glide"))
            began, seen = self.city.scene[1], []
            for n in range(1, 100):
                if not self.city.scene:
                    break
                self.city.update_scene(began + n * .05)
                seen.append(a.world_camera)
            self.assertAlmostEqual(n * .05, seconds, delta=.15)
            self.assertLess(max(abs(p[0] - q[0]) for p, q in zip(seen, seen[1:])), 26)      # a glide, never a jump
            self.assertTrue(all(abs(p - q) < 1 for p, q in zip(a.world_camera, goal)))
            self.assertTrue(a.dialogue.active)
            self.assertIn(words, self.read())
        self.assertEqual((a.screen, self.city.camera, self.city.scene), ("game", None, None))
        self.assertTrue(self.city.progress["entered"])
        validate(capture(a))

    # --- the houses ------------------------------------------------------------------------------------
    def test_in_at_every_door_and_out_again(self):
        a = self.a
        self.go_in(1)
        for street, key in M.DOORWAYS.items():
            x, y = street
            self.place((x, y + 1), "up")
            self.step("up")
            self.assertTrue(self.city.inside)
            inner = M.ROOM_DOOR[key]
            self.assertEqual((a._world_tile(), a.direction), ((inner[0], inner[1] - 1), "up"), key)
            self.assertEqual(self.town.location(), f"Velakanta \u00b7 {city_rooms.ROOMS[key].title}")
            view = a.world_camera
            self.assertEqual(view, M.room_view(key))
            self.step("left")
            self.assertEqual(a.world_camera, view)                   # the view stands still indoors
            self.step("right")
            self.step("down")
            self.assertEqual((a._world_tile(), a.direction, self.city.camera), ((x, y + 1), "down", None), key)
        self.assertEqual(self.city.height, M.STREETS)

    def test_what_is_in_the_houses_is_found_once(self):
        a = self.a
        self.go_in(3)
        a.cave_story["city"]["seals"] = ["store"]
        potions, gold, rp = a.potions, a.gold, [person.get("rp", 0) for person in a.party]
        for key, look in M.LOOKS.items():
            tile = next(tile for tile, name in M.LOOK_AT.items() if name == key
                        and any(self.city.walkable((x + .5) * TILE, (y + .5) * TILE) for x, y in beside(tile)))
            self.assertEqual(self.city.hint(tile), look.label)
            said = self.use(tile)
            self.assertIn(look.lines[0][1].split(".")[0], said)
            self.assertEqual("+" in said, bool(look.finds), key)
            again = self.use(tile)
            self.assertNotIn("+", again)
            self.assertTrue(again, key)
            for item, _ in look.finds:
                self.assertTrue(item in CATALOG or item in ("Gold", "RP", "Potion", "Ether", "Remedy", "Toadstone", "Silver Ore"), item)
        paid = lambda name: sum(count for look in M.LOOKS.values() for item, count in look.finds if item == name)
        self.assertEqual((a.potions - potions, a.gold - gold), (paid("Potion"), paid("Gold")))
        self.assertEqual([person["rp"] for person in a.party], [had + paid("RP") for had in rp])
        for gear in ("riverweave_sash", "ferrymans_knot"):
            self.assertEqual(a.gear_inventory[gear], 1)
        validate(capture(a))

    def test_a_journey_loaded_indoors_is_still_indoors(self):
        a = self.a
        self.go_in(1)
        x, y = M.ROOM_DOOR["inn"]
        state = dict(validate(capture(a)), x=(x + .5) * TILE, y=(y - .5) * TILE)
        a._load_journey(state)
        self.case.tick()
        self.assertEqual((a._world_tile(), a.world_camera), ((x, y - 1), M.room_view("inn")))
        self.step("down")
        self.assertEqual(a._world_tile(), (M.STREET_DOOR["inn"][0], M.STREET_DOOR["inn"][1] + 1))

    # --- the whole of it ----------------------------------------------------------------------------
    def test_from_the_river_door_to_the_chapel(self):
        a = self.a
        self.go_in()
        self.read()
        self.place((31, 16), "down")
        self.step("down")
        self.assertEqual(a._world_tile(), (31, 17))                  # one step down, and the next is under the river
        self.step("down")
        self.assertEqual(a._world_tile(), (31, 17))
        self.assertIn("river", self.use((72, 13)))
        self.assertIn("River, and lamp", self.use((55, 13)))
        self.solve("avenue")
        self.assertIn("market down there", self.hurry())
        self.assertEqual((self.city.level, self.town.objective()), (1, "Light the keepers' lamps (1 of 3)"))
        self.place((31, 17), "down")
        for _ in range(4):
            self.step("down")
        self.assertEqual(M.room(a._world_tile()), "The Market")
        self.solve("market")
        self.assertIn("somebody to mind the lamps", self.hurry())
        (x, y), _ = M.GREAT_LAMPS["songhouse"]
        self.assertIn("singing", self.use((x, y)))
        for word in M.VERSE:
            self.assertEqual(self.city.hint(M.BELLS[word][0]), f"{M.WORDS[word].upper()} BELL")
            self.face(M.BELLS[word][0])
            a._activate()
        self.assertEqual(a.screen, "level_scene")
        said = self.hurry()
        for line in thorn_song.FIRST_VERSE:
            self.assertIn(line, said)
        self.assertTrue(a.cave_story["keepers_verse"])
        self.assertIn("The First Verse", carried(a))
        self.assertEqual((a.screen, self.city.scene[0]), ("level_scene", "colossus"))
        self.city.hurry_scene()
        self.case.tick()
        self.assertTrue(self.city.boss_pending)
        self.assertEqual(a.screen, "battle_in")
        self.city.finish_battle(None, "victory")
        a.screen = "game"
        self.city.after_battle()
        self.read()
        self.assertTrue(a.cave_story[city.COLOSSUS_FLAG])
        self.assertEqual(self.town.objective(), "Take the low road to the long stair")
        self.solve("store")
        self.assertIn("its own name", self.hurry())
        self.assertTrue(self.city.walkable(50.5 * TILE, 43.5 * TILE))
        self.place((8, 30), "up")
        self.step("up")
        self.assertTrue(self.city.inside)                            # shut, till it is opened
        self.assertEqual(self.city.hint(a._facing_tile()), "UNBAR")
        a._activate()
        self.assertIn("daylight", self.read())
        self.assertIn("floor of the chapel", self.hurry())
        self.step("up")
        self.assertFalse(a.in_town)
        self.assertEqual((a._world_tile(), a.direction), (city.ChapelStair.DOORSTEP, "up"))
        self.step("down")
        self.assertTrue(self.city.inside)
        self.assertEqual((a._world_tile(), a.direction), (M.FROM_CHAPEL, "down"))
        validate(capture(a))

    def test_the_river_goes_down_without_music(self):
        """It has faded by the time the water moves, and is back when they can walk: not a line before."""
        a = self.a
        for n, key in enumerate(M.LAMP_ORDER):
            with self.subTest(lamp=key):
                self.go_in(n)
                a._fade_music.reset_mock(), a._raise_music.reset_mock()
                self.city._begin(key), self.city._catch(key)
                began, t = self.city.scene[1], 0
                while self.city.scene:
                    self.city.update_scene(began + t)
                    if t < city.CATCH - .01:
                        a._fade_music.assert_not_called()
                    if self.city.step >= 0:
                        a._fade_music.assert_called_once_with(city.GLIDE)
                        self.assertGreaterEqual(t + .05, city.CATCH + city.GLIDE)
                    t += .05
                self.assertTrue(a.dialogue.active)
                a._raise_music.assert_not_called()
                self.read()
                if key == "songhouse":
                    # The Songhouse verse flows straight into the Drowned Colossus bell awakening while hushed.
                    a._raise_music.assert_not_called()
                    self.assertEqual((a.screen, self.city.scene[0]), ("level_scene", "colossus"))
                else:
                    a._raise_music.assert_called_once_with(city.MUSIC_BACK)
                    self.assertEqual(a.screen, "game")

    def test_the_river_goes_down_in_front_of_them(self):
        """The view goes down the steps, the pictures of the river run once each, in order, and it comes back."""
        a = self.a
        self.go_in(1)
        self.place((31, 25), "up")
        home = a.world_camera
        self.solve("market")
        now, seen, views = self.city.scene[1], [], set()
        t = 0
        while self.city.scene:
            self.city.update_scene(now + t)
            if self.city.scene and self.city.step >= 0:
                seen.append(self.city.step)
                views.add(a.world_camera)
            t += .05
        self.assertEqual(sorted(set(seen)), list(range(M.DRAIN_STEPS)))
        self.assertEqual(seen, sorted(seen))
        self.assertTrue(any(abs(x - left) <= 3 and abs(y - top) <= 3 for x, y in views for left, top in (M.drain_view("market"),)))
        self.assertAlmostEqual(t, city.SCENE, delta=.15)
        a._update_shalehorn_shake(a.shalehorn_shake_started + 1)     # and the ground is still again
        self.assertEqual((a.screen, a.world_camera, self.city.camera), ("game", home, None))
        self.assertFalse([name for name in self.city.art if "drain" in str(name) or "water-1" in str(name)])
        self.assertEqual(self.city.boxes, tuple(M.strips(2)))

    def test_the_bells_want_their_order(self):
        a, bell = self.a, lambda word: self.use(M.BELLS[word][0])
        self.go_in(2)
        shown = lambda word: a.canvas.itemcget(self.city.items["bell", word], "image") == str(self.city.scaled(f"bell-{word}-lit"))
        self.assertIn("an order to them", bell("luma"))
        self.assertEqual(bell("shala") + bell("rivo"), "")
        self.assertTrue(shown("shala") and shown("rivo") and not shown("luma"))
        self.assertEqual(bell("dorma"), "")                          # out of turn: they all go quiet
        self.assertFalse(self.city.rung or shown("shala") or shown("rivo"))
        bell("shala")
        bell("shala")                                                # the first bell always starts it again
        self.assertEqual(self.city.rung, ["shala"])
        self.assertEqual(self.city.level, 2)

    # --- what else is there ----------------------------------------------------------------------------
    def test_what_stands_in_the_river_is_drawn_under_it(self):
        a = self.a
        self.go_in()
        c, order = a.canvas, lambda item: a.canvas.find_all().index(item)
        water = max(order(strip[1]) for strip in self.city.water)
        first = min(order(strip[1]) for strip in self.city.water)
        self.assertLess(order(self.city.items["lamp", "market"]), first)
        self.assertLess(order(self.city.items["bell", "luma"]), first)
        self.assertGreater(order(self.city.items["lamp", "avenue"]), water)
        self.assertGreater(order(a.player_item), water)
        self.assertEqual({foot for foot, _ in self.city.standing if 17 * TILE + 1 < foot <= M.STREETS * TILE}, set())

    def test_every_chest_pays_out_once(self):
        a = self.a
        self.go_in(3)
        a.cave_story["city"]["seals"] = ["store"]
        self.city.sync()
        for tile, (key, rewards) in M.CHESTS.items():
            for item, _ in rewards:
                self.assertTrue(item in CATALOG or item in ("Ether", "Remedy", "Ember Feather", "Ember Talisman"), item)
            self.assertEqual(self.city.hint(tile), "OPEN")
            self.assertIn("+", self.use(tile))
            self.assertIn(key, self.city.progress["chests"])
            self.assertIn("empty", self.use(tile))
        for gear in ("lampwrights_lantern", "songhouse_mantle", "velakantan_mail", "riverglass"):
            self.assertEqual(a.gear_inventory[gear], 1)

    def test_the_walls_and_the_great_door_say_what_they_hold(self):
        a = self.a
        self.go_in(3)
        for key, words in (("name", "an address"), ("bargain", "THE LAMP KEEPS THE RIVER"), ("verse2", "BY THE SONG, SLEEP"),
                           ("leaving", "Count the lamps")):
            self.place(M.MURALS[key][0][0], "up")
            self.assertEqual(self.city.hint(a._facing_tile()), "READ")
            a._activate()
            self.assertIn(words, self.read())
        self.place(M.GREAT_DOOR[0], "up")
        a._activate()
        self.assertIn("We haven't got it", self.read())
        a.cave_story["shabti"] = True
        a._activate()
        self.assertIn("something knocks, once", self.read())
        self.step("up")
        self.assertEqual(a._world_tile(), M.GREAT_DOOR[0])           # and it stays shut

    def test_city_encounters_trigger_on_the_streets(self):
        a = self.a
        a.random_encounters = True
        a.encounters.step = Mock(return_value=True)
        self.go_in()
        self.read()
        self.assertFalse(a._roll_field_encounter((68, 12)))          # The River Landing is safe
        self.assertFalse(a._roll_field_encounter((10, M.STREETS + 8)))  # inside houses is safe
        self.assertTrue(a._roll_field_encounter((45, 13)))           # The Avenue spawns Velakanta foes

    def test_a_journey_saved_down_there_is_picked_up_there(self):
        a = self.a
        self.go_in(2)
        self.face(M.SHRINES[1])
        spot = a._world_tile()
        a._activate()
        self.assertEqual((a.screen, a.save_scene.mode), ("save_slots", "save"))
        a.screen = "game"
        state = validate(capture(a))
        self.assertEqual(state["below"], "city")
        a._load_journey(state)
        self.assertTrue(a.in_town and a.windehus.city.inside)
        self.assertEqual((a.screen, a._world_tile(), a.windehus.city.level), ("game", spot, 2))
        a._load_journey(dict(state, x=.5 * TILE, y=.5 * TILE))       # a map that has since changed
        self.assertEqual(a._world_tile(), M.ARRIVAL)
        story = state["cave_story"]
        for bad in (dict(story, city=dict(story["city"], lamps=["songhouse"])), dict(story, river_key=False),
                    dict(story, river_key_tries=99), dict(story, chapel_stair_open="yes")):
            with self.assertRaises(SaveError):
                validate(dict(state, cave_story=bad))

    def test_the_chapel_stair_is_only_there_once_it_is_open(self):
        a, stair = self.a, self.town.chapel
        self.place(stair.DOORSTEP, "down")
        self.assertEqual(a.canvas.itemcget(stair.item, "state"), "hidden")
        self.step("down")
        self.assertEqual(a._world_tile(), stair.TOP[0])              # so far it is only floor
        for tile in (*stair.TOP, *stair.WELL, stair.DOORSTEP):
            self.assertIn(tile, a.grassland_map.floor)
        a.cave_story.update({river_key.FLAG: True, river_key.DOOR: True, city.STAIR: True})
        self.place(stair.DOORSTEP, "down")
        self.assertEqual(a.canvas.itemcget(stair.item, "state"), "normal")
        self.assertFalse(a._can_walk_world((stair.WELL[0][0] + .5) * TILE, (stair.WELL[0][1] + .5) * TILE))
        self.step("down")
        self.assertTrue(self.city.inside)

    def test_songhouse_awakens_the_drowned_colossus_with_bell_melody_and_cracks(self):
        """Ringing out the Songhouse wakes the Drowned Colossus with bell chimes, cracking floor lights, and its own theme."""
        a = self.a
        self.assertTrue(game.COLOSSUS_MUSIC.is_file())
        self.go_in(3)
        a._play_sfx.reset_mock()
        # Shrine on the west edge of the Songhouse remains safe.
        self.assertFalse(self.city.on_step(M.SHRINES[1]))
        # Stepping inside the Songhouse bell ring triggers the awakening.
        self.place((31, 41), "up")
        self.assertTrue(self.city.on_step((31, 41)))
        self.assertEqual((a.screen, self.city.scene[0]), ("level_scene", "colossus"))
        began = self.city.awakening[0]
        seen_colors, played = set(), []
        t = 0.0
        while self.city.awakening:
            self.city.update_scene(began + t)
            for item in a.canvas.find_withtag(city.WAKE_FX_TAG):
                seen_colors.add(a.canvas.itemcget(item, "fill"))
            t += 0.05
        for call in a._play_sfx.call_args_list:
            played.append(Path(call.args[0]).name)
        for bell in M.BELLS:
            self.assertIn(f"bell-{bell}.wav", played)
        self.assertIn("bell-dull.wav", played)
        self.assertIn("selvar-rumble.wav", played)
        self.assertTrue({"#38d8ff", "#ff8d3e", "#ff3e3a"} <= seen_colors, seen_colors)
        self.assertFalse(a.canvas.find_withtag(city.WAKE_FX_TAG))
        self.assertTrue(self.city.boss_pending)
        self.assertEqual(a.screen, "battle_in")
        # Complete the battle wipe -> DrownedColossusBattle + custom boss music.
        a._play_music.reset_mock()
        a.battle_transition.started = -999
        a._update_battle_transition(0)
        self.assertIsInstance(a.battle.model, game.DrownedColossusBattle)
        a._play_music.assert_called_once_with(game.COLOSSUS_MUSIC, restart=True)
        # Fleeing pauses auto-retrigger inside the ring until stepping out or touching the lamp.
        self.city.boss_pending = True
        self.city.finish_battle(a.battle.model, "fled")
        a.screen = "game"
        self.city.after_battle()
        self.assertIn("Step clear", self.read())
        self.assertFalse(self.city.on_step((31, 41)))
        self.assertFalse(self.city.on_step((22, 44)))
        self.assertTrue(self.city.on_step((31, 41)))
        self.city.hurry_scene()
        self.case.tick()
        self.assertTrue(self.city.boss_pending)
        # Victory persists cleanly and disables future awakenings.
        self.city.finish_battle(a.battle.model, "victory")
        a.screen = "game"
        self.city.after_battle()
        self.assertIn("cracked blue light", self.read())
        self.assertTrue(a.cave_story[city.COLOSSUS_FLAG])
        self.assertFalse(self.city.on_step((31, 41)))
        validate(capture(a))

    def test_the_walk_starts_at_the_door_and_keeps_away_from_the_journeys(self):
        """city_walk.py: the key in hand in front of the river door, and nowhere near the real saves."""
        import city_walk
        with (patch.object(city_walk.game.tk.Tk, "mainloop"), patch.object(game.CaldronaLite, "_init_controller", test_battle_ui.no_controller),
              patch.object(game, "load_display", return_value=DisplayConfig()), patch.object(game.CaldronaLite, "_play_music")):
            a = city_walk.CityWalk()
            try:
                a.root.withdraw()
                a.root.after_cancel(a.tick_after)
                self.assertTrue(a.windehus.tomb.inside)
                self.assertEqual((a.screen, a._world_tile(), a.direction), ("game", tomb_map.RIVER_DOOR[0], "up"))
                self.assertEqual(a.windehus.tomb.hint(a._facing_tile()), "UNLOCK")
                self.assertEqual([person["name"] for person in a.party], ["Retri", "Temur"])
                self.assertNotEqual(a.save_directory, game.SAVE_DIRECTORY)
                self.assertEqual(list(a.save_directory.iterdir()), [])
                validate(capture(a))
            finally:
                a._close()
        self.assertFalse(a.save_directory.exists())

    def test_the_verse_is_heard_at_the_thorn_and_changes_nothing_after(self):
        plain, sung = thorn_song.at_the_thorn(True), thorn_song.at_the_thorn(True, True)
        self.assertEqual([line for line in sung if line not in plain], [("Temur", line) for line in thorn_song.FIRST_VERSE])
        self.assertEqual(plain[-1], sung[-1])
        self.assertIn("no wider than a hand", str(thorn_song.the_gap()))
        self.assertIn("a shoulder", str(thorn_song.the_gap(True)))
        self.assertIn("told not to", str(thorn_song.thorn_again(True, True)))


if __name__ == "__main__":
    unittest.main()
