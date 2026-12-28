"""Velakanta, the sunken city: the keepers' own, under the Sunrest fields. The paving, the statue and
the dry fountain up in the grass are the top of it; the rest went under on the Red Night.

It is built down a slope in four terraces, each two rows of wall lower than the last, with one
straight line of steps running down the middle of them all:

    the drowned stair    the way in, down from the river door behind Odra's vault. A shrine
    the avenue           the only street still dry. The first lamp; the great stair, and its shut door
    the market           the second lamp, and a lane off each side of it
    the songhouse        five bells and a verse on the wall; the third lamp
    the low road         along the old quay, to the keepers' store at one end and at the other
    the chapel stair     straight up into the fallen chapel in the fields. It opens from below

Nine of the houses on the avenue and off the market can be walked into. Their rooms (city_rooms.py) are set
down on the same map, in the dark below the last row of the streets, and a doorway goes from one to the other.

The river lies over everything below the avenue. Each keepers' lamp that is lit again sends it down
one terrace (SURFACES), so every tile has a height, in rows of wall, and is dry while it is above the
water. city.py runs the visit; prepare_city.py paints it; seal.py is the puzzle on a lamp or a door.

rivo and luma are the two glyphs on the river door and on the key that opens it. The other words are
the tomb's (tomb_map.py): whoever has got this far has read its four seals, so nothing here asks for
nokta, which none of them needs.
"""
from city_rooms import Look, ROOMS as INSIDE, across, solid
from tomb_map import FACE_ROWS, FLOOR, OUT, PASSAGE, ROCK, SOCKET_H, SOCKET_W, TILE, WORDS as TOMB_WORDS, socket_spot

NAME = "Velakanta"
WIDTH, STREETS, HEIGHT = 80, 60, 100      # the streets are the first sixty rows; the houses' rooms are under them
STEPS, HOUSE, DEEP = "s", "h", "~"

AVENUE, MARKET, SONGHOUSE, LOW, BED = 6, 4, 2, 0, -3    # how high each terrace stands, and the river's bed
SURFACES = (5.5, 3.5, 1.5, -.6)                         # the river's, by how many lamps are alight

# (name, (left, top, right, bottom), height) of street, inclusive. The first that has a tile names it.
ROOMS = (
    ("The River Landing", (62, 11, 75, 16), AVENUE),
    ("The Avenue", (20, 11, 61, 16), AVENUE),
    ("The Market", (20, 19, 43, 30), MARKET),
    ("Potters' Lane", (11, 19, 19, 20), MARKET),
    ("Potters' Lane", (11, 27, 19, 30), MARKET),
    ("Lampwrights' Lane", (44, 19, 75, 20), MARKET),
    ("Lampwrights' Lane", (53, 21, 54, 26), MARKET),
    ("Lampwrights' Lane", (62, 21, 63, 26), MARKET),
    ("Lampwrights' Lane", (44, 27, 76, 30), MARKET),
    ("The Songhouse", (20, 33, 43, 46), SONGHOUSE),
    ("The Keepers' Store", (47, 41, 54, 44), LOW),
    ("The Low Road", (6, 49, 54, 55), LOW),
)
# Ground nobody can get to, seen between the roofs: (left, top, right, bottom, height).
YARDS = (
    (12, 33, 18, 46, SONGHOUSE), (45, 33, 75, 38, SONGHOUSE),
    (0, 56, 79, 59, BED),
)
# Straight flights, all of them climbing north: {name: ((left, top, right, bottom), height at the top, at the foot)}.
STAIRS = {
    "The Drowned Stair": ((68, 3, 69, 10), 10, AVENUE),
    "The Great Stair": ((46, 4, 49, 10), 9.5, AVENUE),
    "The Market Steps": ((30, 17, 33, 20), AVENUE, MARKET),
    "The Songhouse Steps": ((30, 31, 33, 34), MARKET, SONGHOUSE),
    "The Quay Steps": ((30, 47, 33, 50), SONGHOUSE, LOW),
    "The Chapel Stair": ((8, 30, 9, 50), 8, LOW),
}
# Houses: (left, top, right, bottom, storeys, the height of the street they stand on, which room is inside). A
# storey's front is two rows; the rows above it are the roof. One that can be walked into is an odd number of tiles
# across, so that its doorway is in the middle of it and in the middle of a tile.
HOUSES = (
    (20, 4, 26, 10, 2, AVENUE, "weaver"), (27, 5, 35, 10, 1, AVENUE, "lampkeeper"), (36, 3, 44, 10, 2, AVENUE, "school"),
    (51, 4, 57, 10, 2, AVENUE, "table"), (58, 5, 62, 10, 1, AVENUE, "watch"),
    (11, 21, 19, 26, 1, MARKET, "potter"), (44, 21, 52, 26, 2, MARKET, "inn"), (55, 21, 61, 26, 1, MARKET, "nets"),
    (64, 21, 76, 26, 2, MARKET, "lampwright"),
    (12, 34, 18, 38, 1, SONGHOUSE, None), (12, 41, 18, 46, 1, SONGHOUSE, None),
    (46, 34, 53, 37, 1, SONGHOUSE, None), (56, 34, 63, 37, 1, SONGHOUSE, None), (66, 34, 75, 37, 1, SONGHOUSE, None),
)
DOORWAYS = {((left + right) // 2, bottom): key for left, _, right, bottom, _, _, key in HOUSES if key}   # {tile: whose}


def corner(key):
    """The top left tile of a room's floor."""
    across, down = INSIDE[key].slot
    return 10 + 19 * across - INSIDE[key].size[0] // 2, STREETS + 7 + 12 * down


def inside(key, tiles):
    """Tiles of a room, on the map."""
    x0, y0 = corner(key)
    return tuple((x0 + x, y0 + y) for x, y in tiles)


# The gap in a room's south wall: {tile: whose}.
WAYS_OUT = {inside(key, ((room.size[0] // 2, room.size[1]),))[0]: key for key, room in INSIDE.items()}
STREET_DOOR = {key: tile for tile, key in DOORWAYS.items()}
ROOM_DOOR = {key: tile for tile, key in WAYS_OUT.items()}


def room_view(key):
    """Where the view stands while the party is in a room, in px: still, with the room in the middle of it."""
    (x0, y0), (w, h) = corner(key), INSIDE[key].size
    return (x0 * TILE + w * TILE // 2 - 160, (y0 - FACE_ROWS) * TILE + (h + FACE_ROWS) * TILE // 2 - 90)



WAY_IN = ((68, 2), (69, 2))             # back up to the river door
ARRIVAL = (68, 5)
CHAPEL_DOOR = ((8, 29), (9, 29))        # the slab at the top of the chapel stair
FROM_CHAPEL = (8, 31)
GREAT_DOOR = ((47, 4), (48, 4))         # in front of the door at the top of the great stair

# What the two stones here teach, on top of the tomb's eight.
WORDS = {**TOMB_WORDS, "rivo": "river", "luma": "lamp"}
STELES = {(72, 13): "rivo", (55, 13): "luma"}

# The keepers' lamps, in the order the water lets the party reach them. Each stands on two tiles, on the line
# of the steps. {key: (left tile, its name)}. Keys are saved.
GREAT_LAMPS = {"avenue": ((31, 13), "The Avenue Lamp"), "market": ((31, 24), "The Market Lamp"),
               "songhouse": ((31, 39), "The Songhouse Lamp")}
LAMP_ORDER = tuple(GREAT_LAMPS)
# What is set in sockets: two of the lamps, and the store's door. As tomb_map.SEALS.
SEALS = {
    "avenue": (31, 13, ("rivo", "luma"), "The Avenue Lamp",
               "Two glyphs, in the lamp's foot. The same two as on the key."),
    "market": (31, 24, ("luma", "vela", "rivo"), "The Market Lamp",
               "Three glyphs. What the first keeper told the market."),
    "store": (50, 45, ("vela", "kanta"), "The Store Seal",
              "Two glyphs. It wants to hear the city's name."),
}
DOORS = ("store",)                      # the seals that fill a gap in a wall
# The songhouse's bells, left to right round the ring, and the order the verse puts them in. The one on the
# middle line stands across two tiles.
BELLS = {"luma": ((24, 38),), "dorma": ((26, 43),), "kanta": ((31, 44), (32, 44)), "shala": ((37, 43),), "rivo": ((39, 38),)}
VERSE = ("shala", "rivo", "luma", "kanta", "dorma")

# Cut into the walls: {key: (the floor tiles in front, what it shows)}. Keys are saved.
MURALS = {
    "name": (((63, 11), (64, 11), (65, 11), (66, 11)),
             ("Two glyphs as tall as a person, over a city cut in stone, street under street, down to a river.",
              "Keep, and song. VELAKANTA.")),
    "bargain": (((24, 19), (25, 19), (26, 19), (27, 19)),
                ("A keeper kneels on a bank and holds a lamp out over a flood. The flood has drawn back from it.",
                 "Cut underneath: THE LAMP KEEPS THE RIVER.")),
    "trade": (((36, 19), (37, 19), (38, 19), (39, 19)),
              ("Boats under a bridge, and people handing up fish, clay and lamp oil.",
               "Everybody in it is carrying something. Nobody is carrying a sword.")),
    "verse1": (((24, 33), (25, 33), (26, 33), (27, 33)),
               ("A verse, cut large enough to sing from:",
                "FROM THE MOUNTAIN, THE RIVER. BY THE RIVER, THE LAMP.")),
    "verse2": (((36, 33), (37, 33), (38, 33), (39, 33)),
               ("The rest of the verse:",
                "BY THE LAMP, THE SONG. BY THE SONG, SLEEP.")),
    "dark": (((36, 49), (37, 49), (38, 49), (39, 49)),
             ("The river comes red down the steps. Along the quay the lamps are going out, one after another.",)),
    "leaving": (((22, 49), (23, 49), (24, 49), (25, 49)),
                ("A line of people climbs a long straight stair. Every one of them has a lamp.",
                 "The last has turned to look back at the water.")),
}
SHRINES = ((65, 14), (22, 44))

# Statues and columns stand against a wall, so that nobody can walk behind one and be lost to sight.
STATUES = ((26, 11), (35, 11), (45, 11), (50, 11), (57, 11))
POSTS = ((22, 16), (28, 16), (35, 16), (41, 16), (50, 16), (57, 16), (63, 16), (74, 16))
PILLARS = ((23, 33), (28, 33), (35, 33), (40, 33),
           (15, 49), (21, 49), (26, 49), (35, 49), (40, 49), (46, 49))
STALLS = ((22, 22), (39, 22), (22, 27), (39, 27))      # the left tile of three
JARS = ((46, 19), (60, 20), (18, 19), (11, 20), (76, 27), (45, 30), (54, 44), (47, 44), (28, 55), (45, 55), (17, 49))
# What people left out in the streets, painted into the ground by prepare_city_rooms.py as the houses' furniture is:
# (painter, x, y, tiles wide, tiles deep). By a doorway it says whose the house is.
DRESSING = (
    ("wool", 20, 11, 1, 1), ("oiljars", 27, 11, 2, 1), ("bench", 37, 11, 2, 1), ("bench", 42, 11, 2, 1), ("stool", 56, 11, 1, 1),
    ("rope", 61, 11, 1, 1), ("bench", 71, 11, 2, 1), ("crates", 74, 11, 2, 1),
    ("crates", 20, 19, 2, 1), ("crates", 42, 19, 2, 1), ("floats", 25, 22, 1, 1), ("floats", 38, 22, 1, 1),
    ("floats", 25, 27, 1, 1), ("floats", 38, 27, 1, 1), ("drying", 11, 27, 2, 1),
    ("bench", 44, 27, 2, 1), ("bench", 51, 27, 2, 1), ("floats", 55, 27, 1, 1), ("rope", 61, 27, 1, 1), ("crates", 65, 27, 2, 1),
    ("bench", 21, 36, 3, 1), ("bench", 40, 36, 3, 1), ("bench", 21, 40, 2, 1), ("bench", 41, 40, 2, 1),
    ("bench", 21, 42, 2, 1), ("bench", 41, 42, 2, 1),
    ("storeshelf", 47, 41, 2, 1), ("storeshelf", 53, 41, 2, 1),
    ("handcart", 11, 51, 2, 1), ("crates", 18, 54, 2, 1), ("hull", 40, 53, 3, 2), ("crates", 49, 54, 2, 1), ("rope", 37, 54, 1, 1),
)
STREET_LOOKS = {
    "handcart": Look(across(11, 12, 51),
                     (("", "A handcart, packed to the top, at the foot of a stair it was never going to fit up."),),
                     (("Greater Potion", 2), ("Ether", 1)), "SEARCH", (("", "A handcart with a chair tied on the back. They must have carried what they could."),)),
    "upturned boat": Look(tuple((x, y) for x in (40, 41, 42) for y in (53, 54)),
                          (("", "A boat hauled out to be tarred. The brush is still standing in the pot."),)),
    "store shelves": Look((*across(47, 48, 41), *across(53, 54, 41)),
                          (("", "Oil, wick, rope and lamp glass. It's all a street would need to start again."),)),
}
BOLLARDS = ((12, 55), (22, 55), (32, 55), (42, 55), (52, 55))
# Balustrades along the edge of a drop: (left, right, the row they stand on).
RAILS = ((20, 29, 16), (34, 75, 16), (11, 29, 30), (34, 76, 30), (20, 29, 46), (34, 43, 46))

# The small lamps on the walls, which never went out: each hangs over this floor tile.
LAMPS = (
    (67, 11), (70, 11), (62, 11), (74, 11),
    (21, 11), (25, 11), (29, 11), (33, 11), (38, 11), (42, 11), (52, 11), (56, 11), (58, 11), (46, 4), (49, 4),
    (22, 19), (29, 19), (34, 19), (41, 19), (14, 19), (48, 19), (58, 19), (70, 19),
    (13, 27), (17, 27), (46, 27), (50, 27), (56, 27), (60, 27), (67, 27), (73, 27),
    (22, 33), (29, 33), (34, 33), (41, 33),
    (12, 49), (19, 49), (28, 49), (34, 49), (43, 49), (49, 49), (53, 49), (49, 41), (52, 41),
    *(tile for key, room in INSIDE.items() for tile in inside(key, [(x, 0) for x in room.lamps])),
)

# What each chest holds: in the houses, and then in the streets. Keys are saved, so never rename one.
IN_CHESTS = {
    "avenue": (("Greater Potion", 2), ("Remedy", 2)),
    "potters": (("Ember Feather", 2), ("Ember Talisman", 1)),
    "lampwrights": (("lampwrights_lantern", 1),),
}
CHESTS = {
    **{inside(key, (room.chest[:2],))[0]: (room.chest[2], IN_CHESTS[room.chest[2]]) for key, room in INSIDE.items() if room.chest},
    (41, 44): ("songhouse", (("songhouse_mantle", 1), ("Greater Ether", 2))),
    (50, 41): ("store", (("velakantan_mail", 1), ("riverglass", 1), ("Greater Ether", 3))),
}


# What there is to look at and search, in the houses and out of them: {tile: key}, and {key: city_rooms.Look}.
LOOKS = {**{key: look for room in INSIDE.values() for key, look in room.looks.items()}, **STREET_LOOKS}
LOOK_AT = {**{tile: key for name, room in INSIDE.items() for key, look in room.looks.items() for tile in inside(name, look.tiles)},
           **{tile: key for key, look in STREET_LOOKS.items() for tile in look.tiles}}


def seal_tiles(key):
    """The tiles of a sealed door's gap: open once it is, rock till then."""
    x, top = SEALS[key][:2]
    return frozenset((x + dx, top + dy) for dx in (0, 1) for dy in range(4))


def _layout():
    """(what each tile is, how high it stands). A house's height is its roof's; rock has none."""
    grid = [[ROCK] * WIDTH for _ in range(HEIGHT)]
    high = [[None] * WIDTH for _ in range(HEIGHT)]

    def fill(box, code, height):
        x0, y0, x1, y1 = box
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                grid[y][x], high[y][x] = code, height(y) if callable(height) else height

    for *box, height in YARDS:
        fill(box, DEEP, height)
    for _, box, height in ROOMS:
        fill(box, FLOOR, height)
    for *box, storeys, height, key in HOUSES:
        fill(box, HOUSE, height + 2 * storeys)
        if key:
            (x0, y0), (w, h) = corner(key), INSIDE[key].size
            fill((x0, y0, x0 + w - 1, y0 + h - 1), FLOOR, height)        # as high as its street, so dry when that is
            x, y = ROOM_DOOR[key]
            fill((x, y, x, y), OUT, height)
    for key in DOORS:
        for x, y in seal_tiles(key):
            grid[y][x], high[y][x] = PASSAGE, LOW
    for box, top, foot in STAIRS.values():
        rows = box[3] - box[1] + 1
        fill(box, STEPS, lambda y, box=box, top=top, foot=foot, rows=rows: top - (y - box[1] + .5) / rows * (top - foot))
    for x, y in (*WAY_IN, *CHAPEL_DOOR):
        grid[y][x], high[y][x] = OUT, 10
    return tuple("".join(row) for row in grid), tuple(tuple(row) for row in high)


GRID, HEIGHTS = _layout()


def at(x, y):
    return GRID[y][x] if 0 <= x < WIDTH and 0 <= y < HEIGHT else ROCK


def _lamp_tiles():
    return ((x + dx, y) for (x, y), _ in GREAT_LAMPS.values() for dx in (0, 1))


# Everything standing in the streets that the party can't walk through.
SOLID = frozenset((*STELES, *_lamp_tiles(), *(tile for tiles in BELLS.values() for tile in tiles), *SHRINES, *STATUES,
                   *POSTS, *PILLARS, *((x + dx, y) for x, y in STALLS for dx in range(3)), *JARS, *BOLLARDS, *CHESTS,
                   *((x + dx, y + dy) for _, x, y, wide, deep in DRESSING for dx in range(wide) for dy in range(deep)),
                   *(tile for key, room in INSIDE.items() for tile in inside(key, solid(room)))))


def floor():
    """Every tile the party can ever stand on, once the water is down and the doors are open."""
    return frozenset((x, y) for y in range(HEIGHT) for x in range(WIDTH) if at(x, y) in (FLOOR, PASSAGE, STEPS)) - SOLID


def dry(tile, lamps):
    """Whether the river is off this tile with so many lamps alight."""
    x, y = tile
    height = HEIGHTS[y][x] if 0 <= x < WIDTH and 0 <= y < HEIGHT else None
    return height is not None and height > SURFACES[lamps]


def indoors(tile):
    """Which house's room this tile is in, or None out in the streets."""
    for key, room_ in INSIDE.items():
        (x0, y0), (w, h) = corner(key), room_.size
        if x0 <= tile[0] < x0 + w and y0 <= tile[1] <= y0 + h:
            return key
    return None


def room(tile):
    """The name of the street, flight or house this tile is in."""
    x, y = tile
    if y >= STREETS:
        return INSIDE[indoors(tile)].title if indoors(tile) else NAME
    for name, ((x0, y0, x1, y1), _, _) in STAIRS.items():
        if x0 <= x <= x1 and y0 <= y <= y1:
            return name
    for name, (x0, y0, x1, y1), _ in ROOMS:
        if x0 <= x <= x1 and y0 <= y <= y1:
            return name
    return "The Keepers' Store" if any(tile in seal_tiles(key) for key in DOORS) else NAME


def strips(lamps, rows=3, columns=16):
    """Boxes of tiles round the water that is left: (left, top, right, bottom)."""
    surface = SURFACES[lamps]

    def wet(x, y):
        """Under water, or the foot of a wall that is."""
        return any(0 <= y + d < STREETS and HEIGHTS[y + d][x] is not None and at(x, y + d) != HOUSE
                   and HEIGHTS[y + d][x] < surface and (d == 0 or at(x, y) in (ROCK, HOUSE)) for d in (0, 1, 2))

    for top in range(0, STREETS, rows):
        bottom = min(top + rows, STREETS)
        across = {x for y in range(top, bottom) for x in range(WIDTH) if wet(x, y)}
        for left in range(0, WIDTH, columns):
            here = [x for x in across if left <= x < left + columns]
            if here:
                yield min(here), top, max(here) + 1, bottom


def fresh_progress():
    return {"entered": False, "words": [], "lamps": [], "seals": [], "chests": [], "read": []}


def valid_progress(value):
    """Whether a saved progress record has the right shape and could have happened."""
    if not isinstance(value, dict) or set(value) != set(fresh_progress()) or type(value["entered"]) is not bool:
        return False
    known = {"words": {"rivo", "luma"}, "lamps": set(GREAT_LAMPS), "seals": set(DOORS),
             "chests": {key for key, _ in CHESTS.values()} | {key for key, look in LOOKS.items() if look.finds}, "read": set(MURALS) | {"great door", "bells", "chapel stair"}}
    for key, allowed in known.items():
        items = value[key]
        if not isinstance(items, list) or len(set(items)) != len(items) or not all(
                isinstance(item, str) and item in allowed for item in items):
            return False
    if value["lamps"] != list(LAMP_ORDER[:len(value["lamps"])]):       # the water lets them be reached in order
        return False
    return not value["seals"] or len(value["lamps"]) == len(LAMP_ORDER)


# The river going down a terrace is shown from one spot below the lamp, as a run of pictures of that view.
DRAIN_STEPS, DRAIN_MARGIN = 12, 8


def drain_view(key):
    """Where the view stands while it goes down, in px: the lamp just in at the top, the steps below it."""
    (x, y), _ = GREAT_LAMPS[key]
    return (x + 1) * TILE - 160, min(STREETS * TILE - 180, (y - 1) * TILE)
