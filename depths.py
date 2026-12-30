"""Map and route rules for the rooms beyond Sunrest's webbed door.

The lair is drawn below as text, one character a tile, its top-left corner at MAP_ORIGIN. The way runs
room to room in one line, east, down, west, down, east: the way in, the Silk Gallery, the Hatchery, the
Feeding Tunnels with the shrine, a quiet tunnel down to the Brood Chamber, and Noktakoro behind its silk.
    #  rock                     .  tunnels between the rooms, roaming foes in them
    e  Den Mother's Lair        ,  the quiet tunnel down to the Brood Chamber, none
    g  the Silk Gallery         o  egg sacs, q  a small clutch tucked in a corner
    h  the Hatchery             c  a lockbox (whose is told by the room it is in)
    f  the Feeding Tunnels      S  the shrine
    d  a dead soldier, two tiles of him (shabti.py)
    b  the Brood Chamber        N  Den Mother's nest (the bottom-left of her two by two), n  the rest of it
    s  Noktakoro                K  the Black Stone, k  the rock either side of it
                                H  the silk across the way to Noktakoro, until Den Mother falls
Change the drawing and run prepare_depths.py to dress it again; test_den_mother.py and
test_depths_look.py check that every room can still be reached and nothing can be skipped.
"""

from collections import deque

MAP_ORIGIN = (44, 17)
DEN_MAP = (
    "########################################",
    "########################################",
    "########################################",
    "#######eeeeeeeee########################",
    "#######eeeeeeeee########################",
    "#######eeeeeeeee......ggggggggggggggc###",
    "#######eeeeeeeee......gggggggggggoggg###",
    "#######eeeeeeeee......ggggggggggggggg###",
    "#######eeeeeeeee######ggggggggggggggg###",
    "######################ggggggggggggggg###",
    "######################ggggggggggggggg###",
    "######################ggogggggggggogg###",
    "######################ggggggggggggggg###",
    "############################...#########",
    "############################...#########",
    "############################...#########",
    "############################...#########",
    "######################hhhhhhhhhhhhhhhh##",
    "######################hhhhhhhhhhhhhhhh##",
    "###ofddffffffqf#######hhhhhhhhhhhhhhhh##",
    "###ffffffffffff#######hhohohhhhhhohohh##",
    "###ffffffffffff#######hhhhhhhhhhhhhhhh##",
    "###ffffffffffff.......hhhhhhhhhhhhhhhc##",
    "###ffff####ffff.......hhhhhhhhhhhhhhhh##",
    "###ffff####ffff.......hhohohhhhhhohohh##",
    "###ffff####ffff#######hhhhhhhhhhhhhhhh##",
    "###fffffSffffff#######hhhhhhhhhhhhhhhh##",
    "###ffffffffffff#######hhhhhhhhhhhhhhhh##",
    "###ffffffffffff#########################",
    "###ffffffffffff#########################",
    "###qffffffffffo#########################",
    "########,,,#############################",
    "########,,,#############################",
    "########,,,#############################",
    "########,,,#############################",
    "########,,,#############################",
    "########,,,#############################",
    "########,,,#############################",
    "########,,,#############################",
    "#bbbbbbbbbbbbbbbbbb#####################",
    "#bobbbbbbbbbbbbbbob#####################",
    "#bbbbbbbbbbbbbbbbbb###sssssssssss#######",
    "#bbbbbbbbbbbbbbbbbb###sssskKkssss#######",
    "#bbbbbbbbbbbbbbbbbb###sssssssssss#######",
    "#bbbbbbbbbbbbbbbbbb###sssssssssss#######",
    "#bbbbbbbbnnbbbbbbbb###sssssssssss#######",
    "#bbbbbbbbNnbbbbbbbbHsssssssssssss#######",
    "#bbbbbbbbbbbbbbbbbb###sssssssssss#######",
    "#bbbbbbbbbbbbbbbbbb###sssssssssss#######",
    "#bbbbbbbbbbbbbbbbbb###sssssssssss#######",
    "#bbbbbbbbbbbbbbbbbb###ssssssssssc#######",
    "#bobbbbbbbbbbbbbbob###sssssssssss#######",
    "#bbbbbbbbbbbbbbbbbb#####################",
    "########################################",
    "########################################",
    "########################################",
)
ROOM_LETTERS = "eghfbs.,"
PROPS = "oqcdSNnKkH"


def _read_map():
    tiles = {}
    for row, line in enumerate(DEN_MAP):
        for col, mark in enumerate(line):
            if mark != "#":
                tiles[MAP_ORIGIN[0] + col, MAP_ORIGIN[1] + row] = mark
    return tiles


_TILES = _read_map()


def _rooms():
    """The room each walkable tile belongs to: props take the room around them, and the silk across the
    way to Noktakoro is Noktakoro's."""
    room = {tile: "s" if mark == "H" else mark for tile, mark in _TILES.items() if mark in ROOM_LETTERS + "H"}
    queue = deque(sorted(room))
    while queue:
        x, y = queue.popleft()
        for tile in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if tile not in room and _TILES.get(tile, "#") in PROPS:
                room[tile] = room[x, y]
                queue.append(tile)
    return room


_ROOM_OF = _rooms()


def _marked(marks):
    return frozenset(tile for tile, mark in _TILES.items() if mark in marks)


def _room(letter):
    return frozenset(tile for tile, mark in _ROOM_OF.items() if mark == letter)


def _one(mark):
    tile, = _marked(mark)
    return tile


DEN_DOOR, DEN_APPROACH, DEN_ENTRY = (55, 26), (55, 27), (55, 25)
DEN_NEST, DEN_STONE = _one("N"), _one("K")
DEN_STONE_TILES = _marked("Kk")
DEN_SHRINE = _one("S")
DEN_SOLDIER = tuple(sorted(_marked("d")))
DEN_GEAR = (DEN_SHRINE[0] + 3, DEN_SHRINE[1] + 2)    # where he dropped his shield, drawn into the lair's cover
DEN_HEART_GATE = _one("H")
DEN_SILK_WALLS = (DEN_HEART_GATE,)                 # gives way when Den Mother falls
_LOCKBOXES = {
    "g": ("gallery_lockbox", (("Potion", 2), ("Remedy", 2))),
    "h": ("hatchery_lockbox", (("Ether", 2), ("Ember Feather", 1))),
    "s": ("noktakoro_lockbox", (("Ember Talisman", 1), ("Brood Silk", 2))),
}
DEN_CHESTS = {tile: _LOCKBOXES[_ROOM_OF[tile]] for tile in sorted(_marked("c"))}


def boss_footprint(base):
    """Two columns and two rows above the sprite's bottom-left tile."""
    x, y = base
    return frozenset(((x, y), (x + 1, y), (x, y - 1), (x + 1, y - 1)))


DEN_NEST_FOOTPRINT = boss_footprint(DEN_NEST)
assert DEN_NEST_FOOTPRINT == _marked("Nn")

ENTRY_ROOM = _room("e")
SILK_GALLERY = _room("g")
HATCHERY = _room("h")
FEEDING_TUNNELS = _room("f")
BROOD_CHAMBER = _room("b")
SANCTUM = _room("s")
# From the quiet tunnel, one step down into the Brood Chamber, under the middle of its web.
BROOD_DOOR = next(((x, y - 1), (x, y)) for x, y in sorted(BROOD_CHAMBER, key=lambda t: (t[1], abs(t[0] - DEN_NEST[0])))
                  if _TILES.get((x, y - 1)) == ",")

DEN_FLOOR = frozenset(_ROOM_OF)
DEN_HEIGHT = max(y for _, y in DEN_FLOOR) + 3
# The tiles the game lays as floor in the lair: its rooms and the way out, which the cover darkens.
DEN_DRAWN = DEN_FLOOR | {DEN_DOOR, DEN_APPROACH}
# The rock the lair has been dug in, in this version or any before it: a save made there on a tile
# that is rock now wakes by the shrine.
DUG_BOX = (44, 17, 84, 80)

# Clutches drawn the small way where the map says q, the others alternate.
EGG_SACS = {tile: 2 if _TILES[tile] == "q" else (tile[0] + tile[1]) % 2 for tile in sorted(_marked("oq"))}

# Every tile the camera can show while the party is in the lair: prepare_depths.py covers them all.
LOOK_BOX = (34, 12, 84, DEN_HEIGHT)

ROOM_NAMES = (
    (ENTRY_ROOM, "Den Mother's Lair"),
    (SILK_GALLERY, "The Depths · Silk Gallery"),
    (HATCHERY, "The Depths · Hatchery"),
    (FEEDING_TUNNELS, "The Depths · Feeding Tunnels"),
    (BROOD_CHAMBER, "The Depths · Brood Chamber"),
    (SANCTUM, "The Depths · Noktakoro"),
)
_DANGER = {"e": 0, "g": 1, "h": 1, "f": 2, "b": 0, "s": 0, ".": 1, ",": 0}


def den_location(tile):
    return next((name for room, name in ROOM_NAMES if tile in room), "The Depths")


def den_danger(tile):
    """No roaming foes by the door, round the shrine, on the way down to Den Mother or past her."""
    x, y = tile
    if abs(x - DEN_SHRINE[0]) + abs(y - DEN_SHRINE[1]) <= 2:
        return 0
    return _DANGER.get(_ROOM_OF.get(tile), 0)
