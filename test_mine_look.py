"""The mine's dressing: one track that leads through it, lanterns and timber fixed in the rock, nothing in
the way, and black past the walls."""
from pathlib import Path
import unittest

import pygame

import Caldrona_Lite as game
import cave_paint
import cave_story
import lower_workings as L
import mine_look as M
import prepare_mine
from depths import DEN_APPROACH
from test_story_scenes import StoryCase

ART = Path(__file__).resolve().parent / "assets" / "mine"
TILE = 16
DARK = tuple(int(game.CAVE_DARK[i:i + 2], 16) for i in (1, 3, 5))


class MineMapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        cls.mine = frozenset(game.CavernInstance().public_floor)
        cls.places = ((cls.mine, M.MINE_BOX, "cover", M.MINE_LAMPS, M.MINE_PORTALS),
                      (frozenset(L.OPEN_FLOOR), M.WORKINGS_BOX, "workings", M.WORKINGS_LAMPS, M.WORKINGS_PORTALS))

    def test_the_track_runs_unbroken_from_the_cave_mouth_to_the_forecourt(self):
        sheet = prepare_mine.Sheet(M.MINE_BOX, self.mine, ((self.mine, .6),), .5)
        line = prepare_mine.line_through(((8.5, 4.2), (8.5, 10.6), (11.5, 14.2), (11.5, 26.5), (29.5, 26.5), (29.5, 9.5), (45.6, 9.5), (45.6, 5.9)))
        self.assertTrue(all(sheet.is_floor(x, y) for x, y in line))
        self.assertTrue(all(abs(ax - bx) + abs(ay - by) < 3 for (ax, ay), (bx, by) in zip(line, line[1:])))
        cover = pygame.image.load(str(ART / "cover.png"))
        painted = sum(any(cover.get_at((int(x) + dx, int(y) + dy))[3] == 255 for dx in range(-5, 6) for dy in range(-5, 6)) for x, y in line)
        self.assertEqual(painted, len(line))

    def test_lanterns_hang_on_a_wall_over_open_floor(self):
        for floor, _, _, lanterns, _ in self.places:
            for x, y in lanterns:
                self.assertIn((x, y), floor)
                self.assertFalse({(x, y - 1), (x, y - 2)} & floor, (x, y))

    def test_beams_cross_real_openings_between_solid_rock(self):
        for floor, _, _, _, portals in self.places:
            for left, top in portals:
                for y in (top, top + 1):
                    self.assertLessEqual({(left + n, y) for n in range(3)}, floor, (left, top))
                    self.assertFalse({(left - 1, y), (left + 3, y)} & floor, (left, top))

    def test_the_pictures_leave_the_dark_alone(self):
        for floor, (left, top, right, bottom), name, _, _ in self.places:
            picture = pygame.image.load(str(ART / f"{name}.png"))
            self.assertEqual(picture.get_size(), ((right - left) * TILE, (bottom - top) * TILE))
            for y in range(top, bottom):
                for x in range(left, right):
                    if not M.drawn((x, y), floor):
                        spots = ((2, 2), (8, 8), (13, 13))
                        self.assertFalse(any(picture.get_at(((x - left) * TILE + u, (y - top) * TILE + v))[3] for u, v in spots), (name, x, y))

    def test_ore_shows_along_the_walls_and_not_out_in_the_open(self):
        for floor, *_ in self.places:
            ore = {tile for tile in floor if M.floor_kind(tile, floor) in (1, 3)}
            self.assertGreater(len(ore), 12)
            self.assertLess(len(ore), len(floor) * .12)
            for x, y in ore:
                self.assertTrue(any((x + dx, y + dy) not in floor for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2), (1, 0), (-1, 0), (0, 1), (0, -1))), (x, y))


class MineInPlayTests(StoryCase):
    def stand(self, tile, direction="down"):
        a = self.a
        if a.outdoors:
            a._change_area(False)
        a.in_chamber = False
        a.chunk_cache.clear()
        self.place(tile, direction)
        a.dialogue.clear()

    def shown(self, items):
        return [spot for spot, item in items.items() if self.a.canvas.itemcget(item, "state") == "normal"]

    def pixel(self, tile, u=8, v=8):
        n, chunk = game.CHUNK_TILES, self.a._build_chunk((tile[0] // game.CHUNK_TILES, tile[1] // game.CHUNK_TILES))
        return tuple(chunk.get((tile[0] % n * TILE + u) * game.SCALE, (tile[1] % n * TILE + v) * game.SCALE))

    def test_each_part_of_the_mine_lights_its_own_lanterns_and_daylight_puts_them_out(self):
        look = self.a.mine_look
        self.stand((12, 26))
        self.assertEqual(set(self.shown(look.lamps)), set(M.MINE_LAMPS))
        self.assertEqual(set(self.shown(look.beams)), set(M.MINE_PORTALS))
        self.stand((9, 49))
        self.assertEqual(set(self.shown(look.lamps)), set(M.WORKINGS_LAMPS))
        self.a._change_area(True)
        self.assertEqual((self.shown(look.lamps), self.shown(look.beams)), ([], []))

    def test_the_party_walks_under_the_beams_and_in_front_of_the_lanterns(self):
        self.stand((11, 20))
        stack, look = self.a.canvas.find_all(), self.a.mine_look
        self.assertGreater(stack.index(look.beams[10, 19]), stack.index(self.a.player_item))
        self.assertLess(stack.index(look.lamps[15, 21]), stack.index(self.a.player_item))
        self.step("down", 2)                                              # and nothing about it stops them
        self.assertEqual(self.a._world_tile(), (11, 22))

    def test_what_the_diggers_left_cannot_be_walked_on_and_can_be_looked_at_from_either_tile(self):
        self.stand((12, 26))
        for key, ((x, y), _, _) in cave_story.SIGNS.items():
            tiles = [(x, y)] + ([(x + cave_story.WIDE[key], y)] if key in cave_story.WIDE else [])
            for tile in tiles:
                with self.subTest(key, tile=tile):
                    self.assertFalse(self.a._can_walk_world((tile[0] + .5) * TILE, (tile[1] + .5) * TILE))
                    self.assertEqual(cave_story.sign_at(tile), key)
                    self.assertTrue(any(self.a._can_walk_world((tile[0] + dx + .5) * TILE, (tile[1] + dy + .5) * TILE)
                                        for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0))))

    def test_what_the_diggers_left_is_made_to_their_own_size(self):
        art = Path(__file__).resolve().parent / "assets" / "mine"
        for name, wide, tall in (("tools", 22, 15), ("broken-prop", 30, 24), ("ledger-lamp", 22, 20), ("seam-silver", 19, 22), ("seam-gold", 19, 22)):
            box = pygame.image.load(str(art / f"{name}.png")).get_bounding_rect()                  # somebody is 10 wide and 15 tall
            self.assertLessEqual((box.width, box.height), (wide, tall), name)
            self.assertLessEqual(box.height, tall, name)

    def test_nothing_in_the_cave_is_ringed_in_black(self):
        """The player found the cave's bits and bobs too black round their edges. A thing's rim is lit or in shade, never a line of ink."""
        assets = ART.parent
        def rim(picture):
            w, h = picture.get_size()
            clear = lambda x, y: not (0 <= x < w and 0 <= y < h) or picture.get_at((x, y))[3] < 200
            edge = [picture.get_at((x, y)) for y in range(h) for x in range(w) if not clear(x, y) and any(clear(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
            return sum(cave_paint.luma(c) < 20 for c in edge) / len(edge)
        for name in (*(f"mine/{n}" for n in ("tools", "broken-prop", "ledger-lamp", "cart-loaded", "cart-ore", "lamp-0", "lamp-3", "beam", "seam-silver", "seam-gold", "seam-dug", "lockbox-closed", "lockbox-open")),
                     *(f"mine-polish/{n}" for n in ("forecourt-gate", "selvar-inscription-cut", "drift-stairwell", "workings/ledger-post", "workings/stele-r1", "workings/knocker-burrow", "workings/selvar-door", "workings/selvar-lintel", "workings/charcoal"))):
            with self.subTest(name):
                self.assertLess(rim(pygame.image.load(str(assets / f"{name}.png"))), .06)

    def test_a_corner_where_the_wall_steps_is_in_shade_and_not_black(self):
        self.stand((8, 6))
        for tile, u in (((7, 2), 0), ((9, 2), 15)):                        # to either side of the way in
            self.assertGreater(min(sum(self.pixel(tile, u, v)) for v in range(4, 16)), 2 * sum(DARK), tile)

    def test_the_lockbox_is_the_same_size_shut_and_open(self):
        shut, wide = (pygame.image.load(str(ART / f"lockbox-{n}.png")) for n in ("closed", "open"))
        self.assertEqual(shut.get_size(), wide.get_size())
        feet = [max(y for y in range(16) for x in range(16) if p.get_at((x, y))[3] == 255) for p in (shut, wide)]
        self.assertEqual(feet[0], feet[1])
        self.assertEqual(sum(any(shut.get_at((x, y))[3] == 255 for y in range(16)) for x in range(16)), 12)      # and as wide as a person

    def test_people_go_behind_a_cart_from_the_north_and_in_front_of_it_from_the_south(self):
        (x, y), _, _ = cave_story.SIGNS["abandoned_cart"]
        cart = self.a.mine_story.items["abandoned_cart"]
        for tile, before in (((x, y - 1), True), ((x, y + 1), False)):
            self.stand(tile)
            stack = self.a.canvas.find_all()
            self.assertEqual(stack.index(self.a.player_item) < stack.index(cart), before, tile)

    def in_the_hollow(self, tile, direction="down"):
        self.stand((12, 26))
        self.a.in_chamber = self.a.boss_cleared = True
        self.a.chunk_cache.clear()
        self.place(tile, direction)

    def test_the_way_out_of_astral_hollow_can_be_seen(self):
        """The player forgot they could go back: there was nothing drawn there at all."""
        a, (x, y) = self.a, self.a.inner_door
        self.in_the_hollow((x, y - 4))
        bright = lambda tile, us=range(16), vs=range(1, 11): sum(sum(self.pixel(tile, u, v)) for u in us for v in vs) / len(us) / len(vs)
        wall = max(bright((x + dx, y)) for dx in (-4, -3, 3, 4))
        self.assertGreater(bright((x, y)), 1.6 * wall)                       # the lamplight in the way through
        for step, us in ((-1, range(11, 15)), (1, range(1, 5))):
            self.assertGreater(bright((x + step, y), us), 2 * wall)          # and a jamb to either side of it
        self.assertGreater(bright((x, y - 1)), 1.25 * bright((x - 5, y - 1)))    # it falls on the floor inside

    def test_they_can_walk_out_of_it_and_the_words_do_not_lie_across_them(self):
        a, (x, y) = self.a, self.a.inner_door
        self.in_the_hollow((x, y - 1))
        a._update_interaction_hint()
        self.assertTrue(a.canvas.itemcget(a.interaction_hint, "text").startswith("LEAVE"))
        feet = a.canvas.coords(a.player_item)[1] + 24
        self.assertGreater(a.canvas.coords(a.interaction_hint)[1] - 8, feet)
        self.step("down")
        self.assertFalse(a.in_chamber)
        self.assertEqual(a._world_tile()[0], a.outer_door[0])
        self.assertLessEqual(a._world_tile()[1] - a.outer_door[1], 2)

    def test_people_go_behind_the_blue_stone_and_not_over_it(self):
        a = self.a
        (x, y), stone = a.stone_tile, a.stones["ondastela"].item
        self.in_the_hollow((x, y + 3), "up")
        friend, = a.follower_items
        for tile in ((x, y - 1), (x, y - 2), (x, y - 3), (x, y - 4), (x - 1, y - 2), (x + 1, y - 3)):
            for face in ("up", "down"):
                self.in_the_hollow(tile, face)
                stack = a.canvas.find_all()
                self.assertLess(stack.index(a.player_item), stack.index(stone), (tile, face))
                if a.canvas.coords(friend)[1] < a.canvas.coords(stone)[1]:
                    self.assertLess(stack.index(friend), stack.index(stone), (tile, face))
        for tile in ((x, y + 1), (x + 1, y + 1), (x, y + 2)):
            self.in_the_hollow(tile, "up")
            stack = a.canvas.find_all()
            self.assertGreater(stack.index(a.player_item), stack.index(stone), tile)
        self.assertFalse(a._can_walk_world((x + .5) * TILE, (y + .5) * TILE))        # nor on its pedestal
        self.in_the_hollow((x, y + 1), "right")                                     # and so while they are walking round it
        for direction in ("right", "up", "up", "up", "left", "left", "left", "down"):
            self.step(direction)
            stack, behind = a.canvas.find_all(), a._world_tile()[1] <= y
            self.assertEqual(stack.index(a.player_item) < stack.index(stone), behind, a._world_tile())

    def test_lanterns_flicker(self):
        self.stand((12, 26))
        item = self.a.mine_look.lamps[15, 21]
        seen = set()
        for n in range(12):
            self.a.mine_look.animate(n * .1)
            seen.add(self.a.canvas.itemcget(item, "image"))
        self.assertGreater(len(seen), 2)

    def test_the_partys_light_stops_at_the_walls(self):
        self.stand((10, 16))                                              # in the shaft, dark rock to the west
        a, floor = self.a, self.a._cave_floor()
        covered = {(x, y) for left, y, right in a.dark_runs for x in range(left, right)}
        near = {(x, y) for x in range(6, 15) for y in range(12, 21)}
        self.assertEqual(near & covered, {tile for tile in near if not M.drawn(tile, floor)})
        self.assertTrue(near & covered)
        stack = a.canvas.find_all()
        for item in a.dark_items[:len(a.dark_runs)]:
            self.assertGreater(stack.index(item), stack.index(a.den_light_item))
            self.assertLess(stack.index(item), stack.index(a.player_item))
        a._change_area(True)
        self.assertTrue(all(a.canvas.itemcget(item, "state") == "hidden" for item in a.dark_items))

    def test_rooms_have_all_four_corners(self):
        self.stand((12, 26))
        for corner in ((4, 32), (23, 32), (28, 32), (48, 32), (2, 13), (36, 15), (53, 18)):
            self.assertFalse(self.a._can_walk_world((corner[0] + .5) * TILE, (corner[1] + .5) * TILE))
            self.assertNotEqual(self.pixel(corner, 8, 8), DARK, corner)

    def test_no_loose_block_of_wall_below_the_lairs_door(self):
        self.stand((DEN_APPROACH[0], DEN_APPROACH[1] - 3))
        self.assertTrue(self.a._in_den())
        for x in (-1, 0, 1):                                              # the lair's own shade takes it a hair darker still
            below = DEN_APPROACH[0] + x, DEN_APPROACH[1] + 1
            self.assertTrue(all(max(self.pixel(below, u, v)) <= max(DARK) for u in (2, 8, 13) for v in (2, 8, 13)), below)


if __name__ == "__main__":
    unittest.main()
