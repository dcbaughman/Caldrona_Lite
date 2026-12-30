"""The Depths as they are drawn: the cave's own tiles, the cover over them, the breathing egg sacs,
the party's light, and the dark past the walls of every part of the cave."""
import unittest

import Caldrona_Lite as game
from depths import (BROOD_CHAMBER, DEN_DRAWN, DEN_FLOOR, DEN_HEART_GATE, DEN_SILK_WALLS, EGG_SACS, ENTRY_ROOM,
                    HATCHERY, LOOK_BOX)
from depths_look import EGG_BEAT, EGG_FRAMES
import prepare_depths
import test_battle_ui

DARK = tuple(int(game.CAVE_DARK[i:i + 2], 16) for i in (1, 3, 5))


class CoverTests(unittest.TestCase):
    def test_the_lair_is_laid_tile_by_tile(self):
        """Floor and wall keep to whole tiles, the way the game lays them, and every room is a rectangle."""
        shape = prepare_depths.Shape()
        tile, width = prepare_depths.TILE, prepare_depths.W
        kinds = {}
        for tx, ty in DEN_DRAWN:
            left, top = (tx - LOOK_BOX[0]) * tile, (ty - LOOK_BOX[1]) * tile
            seen = {shape.kind[(top + y) * width + left + x] for y in range(tile) for x in range(tile)}
            with self.subTest(tile=(tx, ty)):
                self.assertEqual(len(seen), 1)
            kinds[tx, ty] = seen.pop()
        self.assertTrue(all(kinds[t] == 2 for t in DEN_FLOOR))
        for room in (ENTRY_ROOM, HATCHERY, BROOD_CHAMBER):
            xs, ys = [x for x, _ in room], [y for _, y in room]
            self.assertEqual(len(room), (max(xs) - min(xs) + 1) * (max(ys) - min(ys) + 1))

    def test_the_cover_leaves_the_floor_to_the_tiles(self):
        cover = prepare_depths.pygame.image.load(str(prepare_depths.OUT / "cover.png"))
        self.assertEqual(cover.get_size(), (prepare_depths.W, prepare_depths.H))

        def middle(tile):
            return cover.get_at(((tile[0] - LOOK_BOX[0]) * 16 + 8, (tile[1] - LOOK_BOX[1]) * 16 + 8))

        open_floor = [t for t in DEN_FLOOR if middle(t).a < 255]
        self.assertGreater(len(open_floor), .7 * len(DEN_FLOOR))
        # Deeper rooms are darker than the way in.
        entry = sum(middle(t).a for t in sorted(ENTRY_ROOM)[10:20])
        brood = sum(middle(t).a for t in sorted(BROOD_CHAMBER)[10:20])
        self.assertLess(entry, brood)

    def test_the_egg_glow_and_the_lights_fall_where_the_eggs_are(self):
        lights = prepare_depths.base_lights()
        for tx, ty in EGG_SACS:
            self.assertTrue(any(abs(light.x - (tx + .5) * 16) < 1 and abs(light.y - (ty + .7) * 16) < 1
                                for light in lights))


class DepthsLookTests(unittest.TestCase):
    def setUp(self):
        self.case = test_battle_ui.BattleIntegrationTests()
        self.case.setUp()
        self.addCleanup(self.case.tearDown)
        self.app = self.case.app
        self.app.cave_story["den_unsealed"] = True

    def stand(self, tile):
        a = self.app
        a.x, a.y = ((coord + .5) * game.TILE for coord in tile)
        a.chunk_cache.clear()
        a._update_world(force=True)

    def test_the_cover_reaches_everything_the_camera_can_see(self):
        a = self.app
        look = a.depths_look
        self.assertEqual((look.width, look.height),
                         ((LOOK_BOX[2] - LOOK_BOX[0]) * game.TILE, (LOOK_BOX[3] - LOOK_BOX[1]) * game.TILE))
        self.stand(next(iter(BROOD_CHAMBER)))
        for tx, ty in DEN_FLOOR:
            cx, cy = a._center_camera((tx + .5) * game.TILE, (ty + .5) * game.TILE)
            with self.subTest(tile=(tx, ty)):
                self.assertGreaterEqual(cx, LOOK_BOX[0] * game.TILE)
                self.assertGreaterEqual(cy, LOOK_BOX[1] * game.TILE)
                self.assertLessEqual(cx + game.VIEW_W, LOOK_BOX[2] * game.TILE)
                self.assertLessEqual(cy + game.VIEW_H, LOOK_BOX[3] * game.TILE)

    def test_lair_chunks_are_the_caves_tiles_under_the_cover(self):
        a = self.app
        spot = next(t for t in sorted(HATCHERY) if t not in EGG_SACS)
        self.stand(spot)
        self.assertTrue(a._in_den())
        key = (spot[0] // game.CHUNK_TILES, spot[1] // game.CHUNK_TILES)
        chunk = a.chunk_cache[key]
        self.assertEqual(chunk.width(), game.CHUNK_SCREEN)
        # The cave's own floor tile shows through, only shaded by the room's light.
        cover = prepare_depths.pygame.image.load(str(prepare_depths.OUT / "cover.png"))
        checked = 0
        for tx, ty in sorted(HATCHERY):
            if (tx // game.CHUNK_TILES, ty // game.CHUNK_TILES) != key or (tx, ty) in EGG_SACS:
                continue
            variation = ((tx * 73856093) ^ (ty * 19349663)) & 0xffffffff
            roll = variation % 100
            floor = a.floor_tiles[0 if roll < 70 else 2 if roll < 85 else 1 if roll < 97 else 3]
            for x, y in ((3, 3), (12, 9)):
                shade = cover.get_at(((tx - LOOK_BOX[0]) * game.TILE + x, (ty - LOOK_BOX[1]) * game.TILE + y))
                if shade.a == 255:
                    continue                                         # silk or a prop over it
                k = shade.a / 255
                under = floor.get(x * game.SCALE, y * game.SCALE)
                px = (tx % game.CHUNK_TILES * game.TILE + x) * game.SCALE
                py = (ty % game.CHUNK_TILES * game.TILE + y) * game.SCALE
                for got, base, over in zip(chunk.get(px, py), under, (shade.r, shade.g, shade.b)):
                    self.assertLessEqual(abs(got - (base * (1 - k) + over * k)), 2)
                checked += 1
        self.assertGreater(checked, 4)

    def test_past_the_walls_the_cave_is_dark_everywhere(self):
        a = self.app
        a._change_area(False)
        places = (("mine", (20, 10), (60, 4)),
                  ("lair", next(t for t in sorted(HATCHERY) if t not in EGG_SACS), (70, 50)))
        for name, stand, rock in places:
            with self.subTest(place=name):
                self.stand(stand)
                self.assertEqual(a._in_den(), name == "lair")
                key = (rock[0] // game.CHUNK_TILES, rock[1] // game.CHUNK_TILES)
                chunk = a._build_chunk(key)
                px, py = ((v % game.CHUNK_TILES * game.TILE + 8) * game.SCALE for v in rock)
                self.assertEqual(tuple(chunk.get(px, py)), DARK)

    def test_eggs_breathe_and_the_party_carries_a_light(self):
        a = self.app
        self.stand(next(t for t in sorted(HATCHERY) if t not in EGG_SACS))
        tile = next(iter(EGG_SACS))
        item = a.den_egg_items[tile]
        seen = set()
        for beat in range(EGG_FRAMES):
            a._animate_den(beat * EGG_BEAT + .01)
            seen.add(a.canvas.itemcget(item, "image"))
        self.assertEqual(len(seen), EGG_FRAMES)
        self.assertEqual(a.canvas.itemcget(a.den_light_item, "state"), "normal")
        lx, ly = a.canvas.coords(a.den_light_item)
        cx, cy = a.world_camera
        self.assertAlmostEqual(lx, (a.x - cx) * game.SCALE, delta=1)
        self.assertLess(abs(ly - (a.y - cy) * game.SCALE), 4 * game.SCALE)
        # It sits over the ground and under the party.
        stack = a.canvas.find_all()
        self.assertLess(stack.index(a.den_light_item), stack.index(a.player_item))
        self.assertGreater(stack.index(a.den_light_item), max(stack.index(i) for i in a.chunk_items.values()))
        a.x, a.y = ((coord + .5) * game.TILE for coord in game.DEN_APPROACH)
        a.chunk_cache.clear()
        a._update_world(force=True)
        self.assertEqual(a.canvas.itemcget(a.den_light_item, "state"), "normal")     # the mine is as dark
        a._change_area(True)
        self.assertEqual(a.canvas.itemcget(a.den_light_item, "state"), "hidden")     # and daylight isn't

    def test_the_silk_walls_stand_until_den_mother_falls(self):
        a = self.app
        self.assertEqual(DEN_SILK_WALLS, (DEN_HEART_GATE,))
        for wall, art in ((DEN_HEART_GATE, a.depths_look.heart_web),):
            with self.subTest(wall=wall):
                a.cave_story["den_cleared"] = False
                self.stand(next(t for t in ((wall[0] - 1, wall[1]), (wall[0], wall[1] - 1)) if t in DEN_FLOOR))
                webs = {a.canvas.itemcget(item, "image"): item for item in a.canvas.find_withtag("den_decor")}
                web = webs[str(art)]
                x, y = wall
                cx, cy = a.world_camera
                self.assertEqual(a.canvas.coords(web), [((x + .5) * game.TILE - cx) * game.SCALE,
                                                        ((y + 1) * game.TILE - cy) * game.SCALE])
                a.cave_story["den_cleared"] = True
                a._update_world(force=True)
                self.assertFalse(a.canvas.find_withtag("den_decor"))


if __name__ == "__main__":
    unittest.main()
