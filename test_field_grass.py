"""The living grass where the game has it: the Sunrest fields, the Mill Road, Windehus and the Drovers' Road."""
from io import BytesIO
import time
import tkinter as tk
import unittest
from unittest.mock import Mock, patch

import pygame

import field_grass
import drovers_map
from field_grass import LAMP_ON_TOWER, Breeze, FieldGrass, fields, lee, moor, moor_art, road, street_art, town
from grassland import ROAD, TOWN_ROAD
import mill_road_map as mill
import river
import sheet_image
from stats import TEMUR, member
import test_battle_ui
import test_drovers
import test_mill_road
import windehus
import windehus_town
from woods import WOODS

TILE = 16


def tiles(meadow):
    """Every tile with a root in it, once the whole country is planted."""
    for x in range(meadow.columns):
        for y in range(meadow.rows):
            meadow.patch((x, y))
    return {(x // TILE, y // TILE) for x, y in zip(meadow.x, meadow.y)}


class CountryTests(unittest.TestCase):
    def test_grass_keeps_to_the_grass(self):
        grown = tiles(fields())
        self.assertGreater(len(grown), 900)
        middle = [(x, y) for x, y in zip(fields().x, fields().y) if 5 < x % TILE < 11 and 5 < y % TILE < 11]
        deep = {tile for tile in river.RIVER if river.water_mask(*tile) == 15}      # (the banks have grass on them)
        self.assertFalse({(x // TILE, y // TILE) for x, y in middle} & (ROAD | TOWN_ROAD | deep))
        self.assertEqual({mill.at(*tile) for tile in tiles(road())}, set('."'))
        self.assertLessEqual({drovers_map.at(*tile) for tile in tiles(moor())}, set(".oSuMmCskT"))
        greens = [(x // TILE, y // TILE) for x, y in zip(town().x, town().y)] if tiles(town()) else []
        paved = sum(windehus.GROUND[y][x] != "." for x, y in greens)
        self.assertGreater(len(greens), 3000)
        self.assertLess(paved, len(greens) * .08)                          # (a little comes up at the edges of the paving)
        self.assertFalse(set(greens) & field_grass.town_houses())

    def test_the_wind_is_kept_off_by_a_wood_and_a_wall(self):
        calm = lee({(10, y) for y in range(5, 25)})
        level = lambda x, y=15: sum(calm(x * TILE + d, y * TILE + e) for d in range(0, 16, 3) for e in range(0, 16, 3)) / 36
        self.assertGreater(level(10), 1.8)
        self.assertGreater(level(11), 1.5)
        self.assertTrue(level(11) > level(13) > level(15) == 0)            # behind it, and less the further off
        self.assertGreater(level(12), level(8))                             # it comes from the left
        self.assertEqual(level(6), 0)
        for country, wood in ((fields(), WOODS), (road(), mill.marks("T")), (town(), windehus.WOODS)):
            for x, y in list(wood)[::9]:
                self.assertEqual(country.lee(x * TILE + 8, y * TILE + 8), 2)

    def test_it_blows_hardest_in_open_country_and_least_in_town(self):
        strong, fast = ({area: weather[n] for area, weather in field_grass.WEATHER.items()} for n in (0, 1))
        self.assertEqual(set(strong), set(field_grass.COUNTRIES))
        for wind in (strong, fast):
            self.assertTrue(wind["town"] < wind["road"] < wind["fields"] <= wind["moor"])
        self.assertLessEqual(strong["town"], .5)

    def test_the_moor_has_heather_where_it_was_painted_and_nothing_grows_out_of_a_boulder(self):
        meadow = moor()
        tiles(meadow)
        heather = [n for n, bank in enumerate(meadow.banks) if bank.hue in ("heather", "ling")]
        self.assertGreater(len(heather), 1000)
        for n in heather:
            r, g, b = meadow.ground.get_at((meadow.x[n], meadow.y[n]))[:3]
            self.assertTrue(r > g < b and meadow.size[n] <= 4)
        self.assertGreater(sum(size > 4 for size in meadow.size), 300)
        for x, y in drovers_map.marks("o"):
            self.assertFalse([n for n in range(len(meadow.x)) if abs(meadow.x[n] - x * TILE - 8) < 5 and abs(meadow.y[n] - y * TILE - 8) < 4])

    def test_every_tile_the_road_calls_long_grass_has_some(self):
        meadow = road()
        tiles(meadow)
        long = {(x // TILE, y // TILE) for x, y, size in zip(meadow.x, meadow.y, meadow.size) if size > 4}
        called = {(x, y) for y, row in enumerate(mill.MAP) for x, mark in enumerate(row) if mark == '"'}
        self.assertLess(len(called - long), len(called) * .04)

    def test_nothing_stands_as_high_as_a_person(self):
        for meadow in (fields(), road(), moor(), town()):
            tiles(meadow)
            self.assertLessEqual(max(meadow.size), 8)


class GroundTests(unittest.TestCase):
    def setUp(self):
        self.case = test_battle_ui.BattleIntegrationTests()
        self.case.setUp()
        self.addCleanup(self.case.tearDown)
        self.a = self.case.app

    def test_the_fields_are_the_ones_the_game_paints_itself(self):
        """Its own ground pictures and river strips, dot for dot, before anything grows on them."""
        a, waves = self.a, fields(still=True).waves
        self.assertEqual(len(waves), river.FRAMES)
        for frame in (0, 4):
            for bounds in list(river.strips())[::4]:
                left, top, right, bottom = bounds
                strip = a.river._draw_strip(bounds, frame)
                for x in range(left * TILE, right * TILE, 5):
                    for y in range(top * TILE, bottom * TILE, 7):
                        mine, theirs = waves[frame].get_at((x, y))[:3], strip.get((x - left * TILE) * 3 + 1, (y - top * TILE) * 3 + 1)
                        self.assertLessEqual(max(abs(p - q) for p, q in zip(mine, theirs)), 4, (frame, x, y))
        a.outdoors = True
        for key in ((0, 0), (2, 1), (4, 3), (7, 4)):
            block = a._build_chunk(key)
            for x in range(3, 128, 11):
                for y in range(3, 128, 13):
                    at = key[0] * 128 + x, key[1] * 128 + y
                    if (at[0] // TILE, at[1] // TILE) in river.RIVER | river.FALLS or any(
                            l * TILE <= at[0] < r * TILE and t * TILE <= at[1] < b * TILE for l, t, r, b in river.strips()):
                        continue
                    mine, theirs = waves[0].get_at(at)[:3], block.get(x * 3 + 1, y * 3 + 1)
                    self.assertLessEqual(max(abs(p - q) for p, q in zip(mine, theirs)), 4, at)


class FieldGrassTests(unittest.TestCase):
    def setUp(self):
        self.case = test_battle_ui.BattleIntegrationTests()
        self.case.setUp()
        self.addCleanup(self.case.tearDown)
        a = self.a = self.case.app
        a._play_music, a._play_sfx = Mock(), Mock()
        a.grass_intro_seen = a.route_map = a.cordon_open = True
        a.encounters.step = Mock(return_value=False)
        a._recruit(member("Temur", TEMUR))
        a.temur_story = "joined"
        self.grass, self.c = a.meadow_wind, a.canvas

    def place(self, x, y, way="down"):
        a = self.a
        a.x, a.y, a.direction = (x + .5) * TILE, (y + .5) * TILE, way
        a._update_world(force=True)

    def state(self, tag):
        return {self.c.itemcget(item, "state") for item in self.c.find_withtag(tag)}

    def test_it_is_the_ground_of_the_fields_and_of_nowhere_else(self):
        a, c = self.a, self.c
        self.assertIsInstance(self.grass, FieldGrass)
        self.assertEqual(self.state("living_grass"), {"hidden"})
        self.assertTrue(a.chunk_items)
        a._change_area(True)
        self.assertEqual(self.state("living_grass"), {"normal"})
        self.assertFalse(a.chunk_items or a.chunk_cache or c.find_withtag("world"))
        self.assertEqual(c.find_all()[0], self.grass.layer.item)            # under everything
        self.place(13, 18)
        self.case.tick()
        self.assertEqual(self.state(river.TAG), {"hidden"})                 # the water is in it
        self.assertFalse(a.chunk_cache)
        a.windehus.enter()
        self.assertEqual((self.state("living_grass"), self.grass.area), ({"normal"}, "town"))
        self.assertFalse(a.chunk_items)
        a.windehus.enter_room("inn", (5, 21))
        self.assertEqual(self.state("living_grass"), {"hidden"})
        self.assertTrue(a.chunk_items)
        a._change_area(False)
        self.assertTrue(a.chunk_items)
        self.assertEqual(self.state("living_grass_front") | self.state("living_grass_adrift"), {"hidden"})

    def test_it_keeps_step_with_the_camera(self):
        a, c, layer = self.a, self.c, self.grass.layer
        a._change_area(True)
        for x, y in ((32, 20), (33.3, 20.4), (2, 3), (62, 37)):
            self.place(x, y)
            cx, cy = a.world_camera
            left, top = layer.corner
            self.assertEqual(tk.Canvas.coords(c, layer.item), [round(left * 3) - round(cx * 3), round(top * 3) - round(cy * 3)])
            self.assertTrue(left <= cx < left + 1 and top <= cy < top + 1)

    def test_the_grass_stands_before_whoever_is_in_it_and_behind_whoever_is_in_front(self):
        a, c, layer = self.a, self.c, self.grass.layer
        a._change_area(True)
        tall = next((x, y) for x in range(44, 50) for y in range(20, 32)
                    if min(fields().height(x * TILE + dx, y * TILE + dy) for dx in (2, 8, 14) for dy in (2, 14, 30)) > 4.6)
        self.place(*tall)
        for _ in range(3):
            self.case.tick()
        order = list(c.find_all())
        self.assertIn(a.player_item, [item for item, _, _ in self.grass.people])
        for (item, _, _), (front, _) in zip(self.grass.people, layer.fronts):
            if c.itemcget(front, "state") == "normal":
                self.assertEqual(order.index(front), order.index(item) + 1)
        shown = [front for front, _ in layer.fronts if c.itemcget(front, "state") == "normal"]
        self.assertTrue(shown)

    def test_walking_leaves_a_path_and_it_grows_out(self):
        a = self.a
        a._change_area(True)
        self.place(46, 26, "left")
        meadow = self.grass.layer.meadow
        until = time.monotonic() + 1.2
        a.keys = {"left"}
        while time.monotonic() < until:
            self.case.tick()
        a.keys = set()
        flat = lambda: sum(state[2] > .25 for patch in meadow.patches.values() for state in patch.bent.values())
        self.assertGreater(flat(), 12)
        seen = self.grass.layer.seen
        meadow.walkers, now = [], time.monotonic()
        for n in range(1, 90):
            for patch in seen:
                meadow.stir(patch, now + n / 12)
        self.assertEqual(sum(len(patch.bent) for patch in seen), 0)
        for patch in seen:
            patch.when = None                                               # (the next test's clock is behind this one)

    def test_the_country_round_about_is_planted_while_they_walk(self):
        a = self.a
        fields.cache_clear()
        a._change_area(True)
        self.place(30, 25)
        layer = self.grass.layer
        left, top = layer.corner
        waiting = len(layer.ahead)
        self.assertGreater(waiting, 20)
        until = time.monotonic() + 20
        while layer.ahead and time.monotonic() < until:
            self.case.tick()
        self.assertFalse(layer.ahead)
        near = [p for (x, y), p in layer.meadow.patches.items() if left - 100 < x * 64 < left + 420 and top - 100 < y * 48 < top + 280
                and 0 <= x < layer.meadow.columns and 0 <= y < layer.meadow.rows]
        self.assertTrue(near and all(p.draw is not None and p.growing is None for p in near))

    def test_the_wind_blows_on_while_people_talk_and_rests_behind_the_menu(self):
        a, layer = self.a, self.grass.layer
        a._change_area(True)
        self.place(30, 25)

        def stirs():
            before = layer.stirred
            for _ in range(8):
                time.sleep(.02)
                self.case.tick()
            return layer.stirred - before

        self.assertGreater(stirs(), 0)
        a._scene_host = Mock(return_value=None)
        a.screen = "level_scene"
        self.assertGreater(stirs(), 0)
        a.screen = "game"
        a._toggle_game_menu()
        self.assertTrue(a.game_menu.active)
        self.assertEqual(stirs(), 0)

    def test_a_new_journey_gives_the_old_ones_pictures_back(self):
        a = self.a
        a._change_area(True)
        self.place(46, 26)
        old, held = a.meadow_wind, len(sheet_image._sheets)
        a._start_cavern()
        self.assertIsNot(a.meadow_wind, old)
        self.assertIsNone(old.layer.picture.surface)
        old.layer.picture.changed()                                         # nothing to draw, and nothing goes wrong
        self.assertLess(len(sheet_image._sheets), held)

    def test_without_it_the_game_paints_its_own_ground(self):
        with patch("field_grass.available", return_value=False):
            self.a._start_cavern()
        self.a.dialogue.clear()
        self.a.grass_intro_seen = True
        self.assertIsInstance(self.a.meadow_wind, Breeze)
        self.a._change_area(True)
        self.assertTrue(self.a.chunk_items)
        self.place(13, 18)
        self.case.tick()
        self.assertIn("normal", self.state(river.TAG))


class RoadGrassTests(unittest.TestCase):
    """The road's lamps shine on the grass itself, with no pictures of light laid over it."""

    def setUp(self):
        self.visit = test_mill_road.MillVisitTests()
        self.visit.setUp()
        self.addCleanup(self.visit.doCleanups)
        self.a, self.road = self.visit.a, self.visit.road

    def light(self, x, y):
        layer = self.a.meadow_wind.layer
        left, top = layer.corner
        with patch.object(layer.meadow, "sky", None):
            layer.update(layer.camera, time.monotonic(), time.perf_counter)
            return sum(sum(layer.sheet.get_at((int(x + dx - left), int(y + dy - top)))[:3]) for dx in range(-9, 10) for dy in range(-4, 5))

    def test_a_lamp_that_is_lit_lights_the_ground(self):
        x, y = mill.LAMPS[1]
        self.visit.go(lamps=[0])
        self.visit.stand(x - 2, y + 1)
        dark = self.light((x + .5) * TILE, (y + 1) * TILE - 2)
        self.road._light(1)
        self.a._update_world()
        self.assertGreater(self.light((x + .5) * TILE, (y + 1) * TILE - 2), dark * 1.05)
        self.assertNotIn(("light", 1), self.road.items)
        self.assertEqual(self.road.water, [])
        with patch.object(self.a, "meadow_wind", Breeze(self.a, 3, (320, 180))):
            self.visit.go(lamps=[0, 1])
            self.assertEqual(self.a.canvas.itemcget(self.road.items["light", 1], "state"), "normal")
            self.assertTrue(self.road.water)

    def test_where_harrow_walked_is_on_the_ground_until_the_beacon_burns(self):
        near = 490, 400                                     # by the beacon
        self.visit.go()
        prints = [name for name, _, _ in self.road.on_the_ground(near) if name.startswith("print-")]
        self.assertGreater(len(prints), 5)
        self.assertFalse([key for key in self.road.items if key[0] == "print"])
        self.visit.go(stone=True, beacon=True)
        self.assertFalse([name for name, _, _ in self.road.on_the_ground(near) if name.startswith("print-")])
        with patch.object(self.a, "meadow_wind", Breeze(self.a, 3, (320, 180))):
            for beacon, state in ((False, "normal"), (True, "hidden")):
                self.visit.go(stone=beacon, beacon=beacon)
                self.assertEqual({self.a.canvas.itemcget(self.road.items["print", n], "state") for n in range(len(test_mill_road.mill_road.PRINTS))}, {state})

    def test_the_river_clears_with_the_well(self):
        grass, deep = self.a.meadow_wind, self.a.windehus.deep

        def water():
            """How much bluer than red the river is, a dot in every third tile of it."""
            at = [(x * TILE + 8, y * TILE + 8) for x, y in sorted(mill.marks("~"))[::3]]
            dots = [grass.layer.meadow.waves[0].get_at(dot) for dot in at]
            return sum(dot[2] - dot[0] for dot in dots) / len(dots)

        self.visit.go()
        self.visit.stand(56, 47)
        self.assertTrue(deep.foul())
        brown, ground = water(), grass.layer.meadow.waves[0]
        wet = {(x + dx, y + dy) for x, y in mill.marks("~") for dx in (-1, 0, 1) for dy in (-1, 0, 1)      # and under the bridge
               if (x + dx) * TILE in range(ground.get_width()) and (y + dy) * TILE in range(ground.get_height())}
        dots = {tuple(ground.get_at((x * TILE + i, y * TILE + j)))[:3] for x, y in wet for i in range(TILE) for j in range(TILE)}
        self.assertFalse(dots & set(field_grass.MURK))
        deep.record("clear")
        self.assertFalse(deep.foul())
        self.a._update_world(force=True)
        self.assertGreater(water(), brown + 12)


class TownTests(unittest.TestCase):
    """Windehus. The shade of what stands on the street is on the ground, and a tree among the houses is alive."""

    def setUp(self):
        self.case = test_battle_ui.BattleIntegrationTests()
        self.case.setUp()
        self.addCleanup(self.case.tearDown)
        a = self.a = self.case.app
        a._play_music, a._play_sfx = Mock(), Mock()
        a.encounters.step = Mock(return_value=False)
        a._recruit(member("Temur", TEMUR))
        a.temur_story = "joined"
        self.grass, self.c = a.meadow_wind, a.canvas
        a.windehus.enter()
        a.dialogue.clear()

    def stand(self, x, y, way="down"):
        a = self.a
        a.x, a.y, a.direction = (x + .5) * TILE, (y + 1) * TILE - 1, way
        a._update_world(force=True)
        self.grass.animate(time.monotonic())

    def test_what_stands_on_the_street_and_its_shade_make_the_whole_of_it(self):
        whole = pygame.image.load(str(field_grass.ASSETS / "town" / "tileset.png"))
        solid, soft = street_art()
        solid = pygame.image.load(BytesIO(solid), "solid.png")
        was, now = (pygame.Surface(whole.get_size(), 0, 32) for _ in range(2))
        for picture in (was, now):
            picture.fill((90, 110, 60))
        was.blit(whole, (0, 0))
        now.blit(soft, (0, 0))
        now.blit(solid, (0, 0))
        self.assertEqual(pygame.image.tobytes(was, "RGB"), pygame.image.tobytes(now, "RGB"))
        self.assertLessEqual(set(pygame.image.tobytes(solid, "RGBA")[3::4]), {0, 255})

    def test_its_flower_beds_are_flowers(self):
        beds = [(x, bottom, name) for name, x, bottom, *_ in windehus.OBJECTS if name.startswith("flowers-")]
        houses = field_grass.town_houses()
        beds = [bed for bed in beds if bed[:2] not in houses]              # (two are out of sight behind a house)
        self.assertGreater(len(beds), 6)
        meadow = town()
        tiles(meadow)
        for x, bottom, name in beds:
            grown = [bank.shape.flower for n, bank in enumerate(meadow.banks) if (meadow.x[n] // TILE, meadow.y[n] // TILE) == (x, bottom)]
            self.assertGreater(grown.count(field_grass.BEDDED[int(name[-1])]), 5, (x, bottom))
            self.assertGreater(grown.count(field_grass.BEDDED[int(name[-1])]), len(grown) * .5, (x, bottom))

    def test_a_tree_on_the_street_is_alive_and_the_party_goes_behind_it_and_in_front(self):
        a, c, lone = self.a, self.c, self.grass.lone
        self.assertEqual(len(lone), sum(name == "pine" for name, *_ in windehus.OBJECTS))
        (_, left, top), tree = next(one for one in lone.items() if one[0][1:] == (22 * TILE, 7 * TILE))      # by the hay
        item = next(i for i in c.find_all() if c.type(i) == "image" and c.itemcget(i, "image") == str(tree.picture))
        self.stand(left // TILE, 8)
        looks = set()
        for n in range(40):
            self.grass.animate(500 + n / 5)
            looks.add(pygame.image.tobytes(tree.picture.mask, "RGB"))
        self.assertGreater(len(looks), 3)
        order = lambda: list(c.find_all())
        self.assertLess(order().index(a.player_item), order().index(item))
        self.stand(left // TILE, 12)
        self.assertGreater(order().index(a.player_item), order().index(item))

    def test_there_is_more_wind_up_by_the_mill_than_in_the_square_and_less_than_in_the_fields(self):
        with patch("field_grass.sin", return_value=0):
            self.stand(20, 22)
            square = self.grass.layer.meadow.wind.strength
            self.stand(26, 12)
            ridge = self.grass.layer.meadow.wind.strength
        self.assertTrue(square < ridge < 1)
        self.assertEqual(self.grass.layer.meadow.wind.pace, field_grass.WEATHER["town"][1])

    def test_the_fields_have_their_own_wind_back_when_the_party_leaves(self):
        self.a.windehus.leave((32, 20))
        self.assertEqual(self.grass.area, "fields")
        self.assertEqual(self.grass.layer.meadow.wind.pace, 1)

    def test_without_it_the_town_is_as_it_was(self):
        a = self.a
        with patch.object(a, "meadow_wind", Breeze(a, 3, (320, 180))):
            a.windehus.enter()
            self.assertTrue(a.chunk_items)
            shown = {self.c.itemcget(i, "image") for i in self.c.find_withtag(windehus_town.TAG)}
            for name in {name for name, *_ in windehus.OBJECTS if name.startswith("flowers-")} | {name for name, *_ in self.grass.lone}:
                self.assertIn(str(a.windehus.sprite(name)), shown, name)


class MoorTests(unittest.TestCase):
    """The Drovers' Road. The towers' light is painted on the country wherever there's only country behind it."""

    def setUp(self):
        self.visit = test_drovers.DroversVisitTests()
        self.visit.setUp()
        self.addCleanup(self.visit.doCleanups)
        self.a, self.road, self.grass = self.visit.a, self.visit.road, self.visit.a.meadow_wind

    def up_there(self, x, y, mirrors=test_drovers.ANSWER[:-1] + "/"):
        self.visit.lamps.extend(["first", "bridge"])
        self.visit.go(handle=True, rustlers=True, read=["winch", "tops"], mirrors=mirrors)
        self.visit.stand(x, y)
        self.a._update_world(force=True)

    def shown(self):
        return {ray.item for ray in self.road.rays if self.a.canvas.itemcget(ray.item, "state") != "hidden"}

    def test_the_moor_is_all_one_picture_with_the_stream_in_it(self):
        self.visit.go()
        self.visit.stand(63, 25)
        self.assertEqual(self.grass.area, "moor")
        self.assertEqual(self.road.water, [])
        self.assertFalse(self.a.chunk_items)
        self.assertGreater(len({pygame.image.tobytes(wave.subsurface((58 * TILE, 21 * TILE, 64, 64)), "RGB") for wave in moor().waves}), 3)

    def test_every_piece_of_the_light_is_painted_or_shown_and_never_both(self):
        self.up_there(20, 10)
        for x, y in ((20, 10), (30, 11), (44, 11), (43, 13), (12, 11), (22, 13)):
            self.visit.stand(x, y)
            camera, shown = self.a.world_camera, self.shown()
            painted = [(name, left, top) for name, left, top in self.road.on_the_ground(camera) if name.split()[0].startswith("beam") or name == "glint"]
            self.assertEqual(len(painted), len(set(painted)))
            for ray in self.road.rays:
                seen = camera[0] - 2 < ray.x + ray.wide and ray.x < camera[0] + 322 and camera[1] - 2 < ray.y + ray.high and ray.y < camera[1] + 182
                self.assertEqual(((ray.name, ray.x, ray.y) in painted) + (ray.item in shown), int(seen), (ray.name, ray.x, ray.y))
            self.assertLess(len(shown), 40)

    def test_the_light_passes_in_front_of_whoever_is_behind_it(self):
        self.up_there(34, 11)
        near = lambda: {ray.item for ray in self.road.rays if ray.name == "beam-across" and abs(ray.x + 4 - 34.5 * TILE) < 10}
        self.assertTrue(near() and near() <= self.shown())
        order = list(self.a.canvas.find_all())
        self.assertTrue(all(order.index(item) > order.index(self.a.player_item) for item in near()))
        self.visit.stand(28, 11)
        self.assertFalse(near() & self.shown())

    def test_the_light_is_on_the_ground(self):
        self.up_there(28, 11)
        layer = self.grass.layer
        left, top = layer.corner
        middle = drovers_map.FIRST_MIRROR[1] * TILE - 1
        self.assertGreater(sum(layer.sheet.get_at((34 * TILE - left, middle - top))[:3]), 600)
        self.assertLess(sum(layer.sheet.get_at((34 * TILE - left, middle - 14 - top))[:3]), 500)

    def test_a_towers_parts_make_the_whole_of_it(self):
        """What can be seen through and what can't, on the canvas and on the country, look as the one picture did."""
        for key in drovers_map.ORDER:
            for frame in (0, 3):
                was, now = (pygame.Surface((88, 114), 0, 32) for _ in range(2))
                for picture in (was, now):
                    picture.fill((90, 110, 60))
                was.blit(moor_art(f"tower-{key}"), LAMP_ON_TOWER)
                was.blit(moor_art(f"lantern-{frame}"), (0, 0))
                for name, at in ((f"tower-{key} soft", LAMP_ON_TOWER), (f"lantern-{frame} {key} soft", (0, 0)),
                                 (f"tower-{key} solid", LAMP_ON_TOWER), (f"lantern-{frame} {key} solid", (0, 0))):
                    now.blit(moor_art(name), at)
                off = max(abs(p - q) for p, q in zip(pygame.image.tobytes(was, "RGB"), pygame.image.tobytes(now, "RGB")))
                self.assertLessEqual(off, 3, (key, frame))
                self.assertFalse([a for a in pygame.image.tobytes(moor_art(f"lantern-{frame} {key} solid"), "RGBA")[3::4] if 0 < a < 255])

    def test_it_blows_harder_on_the_tops(self):
        with patch("field_grass.sin", return_value=0):
            self.up_there(20, 10)
            self.assertAlmostEqual(self.grass.layer.meadow.wind.strength, 1 + field_grass.ON_THE_TOPS)
            self.visit.stand(50, 25)
            self.assertEqual(self.grass.layer.meadow.wind.strength, 1)

    def test_without_it_the_road_is_as_it_was(self):
        with patch.object(self.a, "meadow_wind", Breeze(self.a, 3, (320, 180))):
            self.up_there(34, 11)
            self.assertTrue(self.road.water and self.a.chunk_items)
            self.assertEqual(len(self.shown()), len(self.road.rays))
            self.assertIn("beam-up", [ray.name for ray in self.road.rays])


if __name__ == "__main__":
    unittest.main()
