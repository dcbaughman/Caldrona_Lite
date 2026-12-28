"""The rooms inside Windehus: their layout, their furniture and how they join the town."""
import json
import unittest
from collections import deque
from pathlib import Path

import windehus
import windehus_rooms as r

TOWN = Path(__file__).resolve().parent / "assets" / "town"
ROOMS = TOWN / "rooms"


def _sizes(path):
    spots = json.loads(path.read_text(encoding="utf-8"))
    return {name: (w, h) for name, (_, _, w, h) in spots.items()}


class RoomLayoutTests(unittest.TestCase):
    def setUp(self):
        self.sizes = _sizes(ROOMS / "furniture.json")
        self.town_sizes = _sizes(TOWN / "tileset.json")

    def reachable(self, room):
        floor = r.floor(room, self.sizes)
        start = r.arrival(room)
        seen, queue = {start}, deque([start])
        while queue:
            x, y = queue.popleft()
            for step in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if step in floor and step not in seen:
                    seen.add(step)
                    queue.append(step)
        return floor, seen

    def test_the_inn_the_three_shops_and_the_mill_open(self):
        self.assertEqual(set(r.ROOMS), {"inn", "inn-upstairs", "weapons", "armour", "goods", "mill", "house-red", "roost"})
        entrances = r.entrances(self.town_sizes)
        # One tile of doorway each, and two for The Roost, whose door a bird goes in at.
        self.assertEqual(sorted(entrances.values()), sorted([name for name, room in r.ROOMS.items() if not room.above] + ["roost"]))
        town_floor = windehus.floor(self.town_sizes)
        for door, name in entrances.items():
            # The door is part of its building, faced from open street below it.
            self.assertNotIn(door, town_floor, name)
            self.assertIn((door[0], door[1] + 1), town_floor, name)

    def test_each_room_matches_its_building(self):
        buildings = {name for name, *_ in windehus.OBJECTS}
        for room in r.ROOMS.values():
            self.assertIn(room.building, buildings)
        # The armourer's house is signed with a shield; the forge and hearths stand where the
        # chimneys are outside, and the goods shop, with no chimney, has no fire.
        self.assertEqual(r.ROOMS["armour"].building, "house-slate")
        hearths = {name: [t for t in room.things if t[0].startswith(("hearth-", "forge-"))]
                   for name, room in r.ROOMS.items()}
        self.assertFalse(hearths["goods"])
        self.assertEqual(hearths["weapons"][0][1], 1)            # chimney at the shop's left end
        self.assertGreater(hearths["armour"][0][1], r.ROOMS["armour"].width // 2)   # and at the house's right
        self.assertEqual(r.ROOMS["inn"].wall, "stone")
        self.assertEqual(r.ROOMS["goods"].wall, "plaster")
        self.assertEqual(r.ROOMS["mill"].wall, "rubble")

    def test_the_door_leads_in_and_the_doorway_leads_out(self):
        for room in r.ROOMS.values():
            rows = r.grid(room)
            self.assertEqual(len(rows), room.height)
            self.assertTrue(all(len(row) == room.width for row in rows))
            x, y = r.doorway(room)
            self.assertEqual((x, y), (room.door_x, max(yy for yy, row in enumerate(rows) if r.DOORWAY in row)))
            self.assertEqual(rows[y][x], r.DOORWAY)
            self.assertTrue(r.leaves_room(room, (x, y)))
            self.assertFalse(r.leaves_room(room, r.arrival(room)))
            self.assertEqual(r.arrival(room), (x, y - 1))
            self.assertIn(r.arrival(room), r.floor(room, self.sizes), room.name)

    def test_every_floor_tile_and_spot_is_reachable_from_the_door(self):
        for room in r.ROOMS.values():
            floor, seen = self.reachable(room)
            self.assertEqual(floor, seen, room.name)
            self.assertGreaterEqual(len(room.npc_spots), 2, room.name)
            for who, spot in room.npc_spots.items():
                self.assertIn(spot, floor, (room.name, who))

    def test_the_stairs_go_straight_up_and_straight_back_down(self):
        inn, upstairs = r.ROOMS["inn"], r.ROOMS["inn-upstairs"]
        self.assertEqual(len(r.stairs(inn)), upstairs.door_wide)
        self.assertFalse(r.stairs(upstairs))
        for x, y in r.stairs(inn):
            self.assertIn((x, y + 1), r.floor(inn, self.sizes))              # walked onto from the floor in front
            room, tile, facing = r.other_floor(inn, (x, y))
            self.assertIs(room, upstairs)
            self.assertIn(tile, r.floor(upstairs, self.sizes))
            self.assertEqual(facing, "up")
            head = (tile[0], tile[1] + 1)
            self.assertTrue(r.leaves_room(upstairs, head))
            self.assertEqual(r.other_floor(upstairs, head), (inn, (x, y + 1), "down"))   # and off it again where it began

    def test_the_flight_is_the_same_width_all_the_way_up(self):
        import pygame

        x, y, w, h = json.loads((ROOMS / "furniture.json").read_text(encoding="utf-8"))["stairs-up"]
        atlas = pygame.image.load(str(ROOMS / "furniture.png"))
        widths = {sum(atlas.get_at((x + i, y + j))[3] > 0 for i in range(w)) for j in range(1, h - 2)}
        self.assertEqual(widths, {w})
        for name, room in r.ROOMS.items():
            self.assertFalse([t for t in room.things if t[0].startswith(("ladder", "chest"))], name)

    def test_the_furniture_is_made_to_the_size_of_the_people(self):
        """Everybody stands about 15 px tall and 10 wide. Heights and widths here are of the piece itself, without the
        shade it throws, as (least, most) in people."""
        import pygame
        import prepare_town_tiles

        spots = json.loads((ROOMS / "furniture.json").read_text(encoding="utf-8"))
        atlas = pygame.image.load(str(ROOMS / "furniture.png"))
        fits = {"barrel": (.6, .95, .8, 1.3), "crate": (.6, .95, .8, 1.3), "stool": (.4, .75, .6, 1.1), "table": (.9, 1.35, 1.8, 2.7),
                "armor-mail": (1, 1.35, .8, 1.3), "armor-plate": (1, 1.35, .8, 1.3), "shield-rack": (.7, 1.2, 0, 4),
                "rack-swords": (1, 1.4, 0, 4), "rack-spears": (1.2, 1.7, 0, 2), "rack-axes": (1, 1.4, 0, 4),
                "coal-bin": (.5, .9, .8, 1.5), "quench-trough": (.4, .8, .8, 1.6), "helm-shelf": (1.2, 1.8, 0, 4), "shelf-jars": (1.2, 1.8, 0, 4),
                "shelf-potions": (1.2, 1.8, 0, 4), "bookcase": (1.2, 1.8, 0, 4), "bar-shelf": (1.2, 1.9, 0, 7), "wardrobe": (1.2, 1.6, 0, 3),
                "bed-0": (1.4, 2, 1.1, 1.7), "nightstand": (.6, 1.2, .6, 1.2), "anvil": (.5, .85, .8, 1.3), "grindstone": (.6, 1, .8, 1.4),
                "weapon-barrel": (.9, 1.3, .8, 1.3), "fern": (.8, 1.2, 0, 1.6), "sacks": (.6, 1, 0, 1.7), "gourds": (.4, .85, 0, 1.4)}
        for name, (low, high, narrow, wide) in fits.items():
            x, y, w, h = spots[name]
            solid = [(i, j) for i in range(w) for j in range(h)
                     if atlas.get_at((x + i, y + j))[3] and tuple(atlas.get_at((x + i, y + j))) != prepare_town_tiles.SHADE]
            tall = max(j for _, j in solid) - min(j for _, j in solid) + 1
            across = max(i for i, _ in solid) - min(i for i, _ in solid) + 1
            self.assertTrue(low * 15 <= tall <= high * 15, (name, "tall", tall))
            self.assertTrue(narrow * 10 <= across <= wide * 10, (name, "across", across))
        counters = [spot for name, spot in spots.items() if name.startswith("counter-")]
        self.assertTrue(counters and all(spot[2:] == [48, 23] for spot in counters))

    def test_furniture_stands_on_the_floor_inside_the_room(self):
        for room in r.ROOMS.values():
            rows = r.grid(room)
            for name, tx, bottom in room.things:
                self.assertIn(name, self.sizes, (room.name, name))
                for x, y in r.footprint(name, tx, bottom, self.sizes):
                    self.assertEqual(rows[y][x], r.FLOOR, (room.name, name, x, y))
            for _, _, steps in r.things(room, self.sizes):
                for name, px, py in steps:
                    w, h = self.sizes[name]
                    self.assertGreaterEqual(px, 0)
                    self.assertLessEqual(px + w, room.width * r.TILE, (room.name, name))
                    self.assertGreaterEqual(py, 0, (room.name, name))

    def test_counters_can_be_spoken_across(self):
        for room in r.ROOMS.values():
            floor, seen = self.reachable(room)
            counters = [(tx, bottom, self.sizes[name][0] // r.TILE) for name, tx, bottom in room.things
                        if name.startswith("counter-")]
            self.assertTrue(counters or room.name == "mill" or room.above, room.name)
            for tx, bottom, n in counters:
                self.assertTrue(any((x, bottom + 1) in seen for x in range(tx, tx + n)), room.name)

    def test_things_stand_back_to_front(self):
        for room in r.ROOMS.values():
            keys = [key for key, _, _ in r.things(room, self.sizes)]
            self.assertEqual(keys, sorted(keys))

    def test_animated_pieces_have_every_frame(self):
        for prefix, frames in (("hearth-", 3), ("forge-", 3), ("spurwheel-", 4), ("lantern-", 6)):
            sizes = {self.sizes[f"{prefix}{frame}"] for frame in range(frames)}
            self.assertEqual(len(sizes), 1, prefix)

    def test_the_mills_spur_wheel_meets_both_stone_nuts(self):
        import prepare_town_rooms as art

        mill = r.ROOMS["mill"]
        wheel = next(t for t in mill.things if t[0].startswith("spurwheel-"))
        ww = self.sizes[wheel[0]][0]
        centre = wheel[1] * r.TILE + ww / 2
        nuts = []
        for name, tx, _ in mill.things:
            if name.startswith("millstones"):
                w = self.sizes[name][0]
                nut = art.NUT_X + 1 if name == "millstones" else w - 1 - art.NUT_X
                nuts.append(tx * r.TILE + nut)
        self.assertEqual(len(nuts), 2)
        for nut in nuts:
            self.assertLess(abs(abs(nut - centre) - art.WHEEL_RX), 6, nut)
        # The spur wheel's shaft stands on one tile; you walk round it, and under the wheel.
        self.assertEqual(len(r.footprint(*wheel, self.sizes)), 1)

    def test_the_baked_rooms_match_the_layout(self):
        import pygame
        import prepare_town_rooms

        for room in r.ROOMS.values():
            baked = pygame.image.load(str(ROOMS / f"{room.name}-ground.png"))
            self.assertEqual(baked.get_size(), (room.width * r.TILE, room.height * r.TILE))
            fresh = prepare_town_rooms.room_ground(room)
            # Rebuild with:  python prepare_town_rooms.py
            self.assertEqual(pygame.image.tobytes(baked, "RGB"), pygame.image.tobytes(fresh, "RGB"), room.name)


if __name__ == "__main__":
    unittest.main()
