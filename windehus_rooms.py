"""Inside Windehus: the rooms behind the town's doors.

Each room takes its materials and shape from its building outside:
    inn           the inn: stone walls like its ground floor, the hearth under its chimney, a bar,
                  tables, and one straight flight of stairs through the back wall
    inn-upstairs  what the stairs come up into: four beds, and a table for whoever can't sleep
    weapons       the weaponsmith (the shop with the sword sign): a forge under its chimney,
                  racks of blades and spears, a counter, an anvil and a grindstone
    armour        the armourer (the slate house on the ridge, with the shield sign): stands of
                  mail and plate, a rack of shields, a shelf of helms, the hearth under its chimney
    goods         the general goods shop (the flask sign): plaster walls like its ground floor,
                  shelves of jars and potions, sacks, barrels and crates; no chimney, no hearth
    mill          the ground floor of the tower mill: a round room of rubble stone round the
                  main shaft and its great spur wheel, two pairs of millstones, the sack
                  hoist, flour sacks and a barrow
    house-red     Emeric's, on the ridge: one room and a hearth, half unpacked, and a bench of colored
                  glass with somebody behind it who can undo a binding (emeric.py)
    roost         The Roost: four stalls along the back, tack on the wall, and the counter where the Order's
                  riding licenses used to be written, and are again (roost.py)

A room is a rectangle of tiles drawn the way the town is, from above and in front: the back
wall's face fills the two rows under its coping, the side walls show only their tops, and the
door is a gap in the front wall's top on the bottom row. Stepping into the doorway leads
back to the street, in front of the door you came in by. The mill is round instead; its
floor is the oval inside its wall.

A room upstairs of another (Room.above) has the head of the stairs for its doorway: the party climbs
walking up the screen and comes out at the bottom of the room above, still walking up it.

Everything in here is drawn to the people who use it, who stand 15 px tall and 10 wide: a counter comes
to the waist, a barrel to the hip, a mantel or a suit of mail on its stand to the top of the head, and a
bed is a little longer than its sleeper (test_windehus_rooms.py holds them to it).
Rooms keep open floor in front of each counter and round the tables, and npc_spots marks where
the people who work in them will stand, for scenes to come.
"""
from dataclasses import dataclass, field

import windehus

TILE = 16
VOID, TOP, FACE, FLOOR, DOORWAY = " ", "#", "W", ".", "D"
# Things that stand on more than their bottom row: {name prefix: rows}. Every other thing
# stands on its bottom row only, and the rows above it are behind it (or, for the millstones'
# spindles, overhead).
DEEP = {"bed": 2, "millstones": 2, "table": 2, "stall": 2}
# Things the party walks under or past, or that hang on the wall: they block nothing.
OPEN = ("hoist", "lantern")
# Where each post's lamp is on the painted line on The Roost's wall, in px from the board's corner. (prepare_town_rooms.py)
LINE_LAMPS = {"last": (5, 20), "bridge": (11, 16), "first": (17, 20), "windehus": (23, 12), "chapel": (26, 22), "sunrest": (31, 18),
              "landing": (37, 20), "stones": (43, 16)}
LINE_ORDER = ("last", "bridge", "first", "windehus", "first", "chapel", "sunrest", "landing", "stones")
# The mill's great spur wheel turns overhead on its shaft: only the shaft's tile blocks.
SHAFT = "spurwheel"
# The mill's floor: an oval in tiles (centre x, centre y, x radius, y radius).
MILL_OVAL = (7.5, 8.0, 6.6, 5.3)


@dataclass(frozen=True)
class Room:
    name: str
    title: str                  # shown in the corner while inside
    building: str               # the building outside, in windehus.OBJECTS
    width: int
    height: int
    door_x: int                 # the doorway's column, on the bottom row
    floor: str                  # "planks" or "flag"
    wall: str                   # "stone", "plaster" or "rubble"
    windows: tuple = ()         # columns of windows in the back wall
    decor: tuple = ()           # (piece, column) hung on the back wall
    rugs: tuple = ()            # (x0, y0, x1, y1) tile rects, inclusive
    things: tuple = ()          # (sprite, left tile, bottom row)
    npc_spots: dict = field(default_factory=dict)
    above: str = ""             # the room this one is upstairs of
    door_wide: int = 1          # how many tiles across its way out is
    cloth: str = "red"          # its rugs' color: "red" or "maroon"


ROOMS = {room.name: room for room in (
    Room("inn", "Windehus Inn", "inn", 18, 13, door_x=9, floor="planks", wall="stone",
         windows=(5, 13), decor=(("notice", 7),),
         rugs=((7, 4, 10, 5),),
         things=(("bar-shelf", 1, 3), ("counter-inn", 1, 5), ("hearth-0", 8, 3), ("stairs-up", 11, 3),
                 ("bookcase", 14, 3), ("fern", 16, 3),
                 ("table", 5, 8), ("stool", 4, 8), ("stool-r", 7, 8),
                 ("table-b", 11, 8), ("stool", 10, 8), ("stool-r", 13, 8),
                 ("table-b", 5, 10), ("stool", 4, 10), ("stool-r", 7, 10),
                 ("table", 11, 10), ("stool", 10, 10), ("stool-r", 13, 10),
                 ("barrel", 1, 7), ("barrel", 1, 8), ("crate", 1, 11), ("fern", 16, 11)),
         npc_spots={"innkeeper": (2, 4), "by the hearth": (8, 6), "by the stairs": (13, 5),
                    "by the tables": (14, 9)}),
    Room("inn-upstairs", "Windehus Inn, Upstairs", "inn", 14, 10, door_x=6, floor="planks", wall="plaster",
         windows=(2, 11), rugs=((5, 5, 8, 6),),
         things=(("bed-0", 1, 4), ("nightstand", 2, 3), ("bed-1", 3, 4), ("wardrobe", 6, 3),
                 ("bed-2", 10, 4), ("nightstand", 11, 3), ("bed-3", 12, 4),
                 ("table-b", 2, 8), ("stool", 1, 8), ("stool-r", 4, 8), ("fern", 12, 8)),
         npc_spots={"the landing": (6, 7), "by the window": (4, 5)}, above="inn", door_wide=2),
    Room("weapons", "Weaponsmith", "shop-arms", 12, 10, door_x=4, floor="flag", wall="stone",
         windows=(6, 10), decor=(("plaque-swords", 4),),
         things=(("forge-0", 1, 3), ("coal-bin", 1, 4), ("anvil", 3, 4), ("quench-trough", 2, 4),
                 ("rack-axes", 5, 3), ("rack-swords", 7, 3), ("rack-spears", 9, 3),
                 ("counter-arms", 7, 5), ("grindstone", 1, 6), ("weapon-barrel", 1, 8), ("crate", 10, 8)),
         npc_spots={"smith": (8, 4), "customer": (4, 6)}),
    Room("armour", "Armourer", "house-slate", 13, 10, door_x=2, floor="planks", wall="stone",
         windows=(6, 11), decor=(("plaque-shield", 1), ("plaque-shield", 4)),
         rugs=((3, 7, 6, 8),),
         things=(("shield-rack", 3, 3), ("helm-shelf", 7, 3), ("hearth-0", 9, 3),
                 ("armor-mail", 1, 5), ("armor-plate", 1, 7), ("armor-mail", 5, 3),
                 ("counter-armour", 8, 6)),
         npc_spots={"armourer": (9, 5), "customer": (4, 5)}),
    Room("goods", "General Goods", "shop-goods", 12, 10, door_x=7, floor="planks", wall="plaster",
         windows=(2, 4), decor=(("herbs", 8),),
         things=(("shelf-jars", 6, 3), ("shelf-potions", 9, 3), ("counter-goods", 7, 5),
                 ("sacks", 1, 4), ("barrel", 1, 6), ("gourds", 2, 6), ("crates", 1, 8), ("barrel", 10, 8)),
         npc_spots={"shopkeeper": (8, 4), "customer": (7, 6)}),
    Room("mill", "The Mill", "windmill", 15, 14, door_x=7, floor="planks", wall="rubble",
         windows=(3, 11),
         things=(("spurwheel-0", 3, 8), ("millstones", 1, 8), ("millstones-r", 11, 8),
                 ("hoist", 4, 5), ("flour-sacks", 3, 11), ("wheelbarrow", 10, 11), ("barrel", 12, 10),
                 ("lantern-0", 4, 2), ("lantern-0", 9, 2)),
         npc_spots={"miller": (9, 9), "by the stones": (4, 9)}),
    Room("house-red", "The Red House", "house-red", 11, 10, door_x=6, floor="planks", wall="plaster",
         windows=(3,), decor=(("skeins", 5), ("skeins", 6)), rugs=((3, 6, 6, 7),), cloth="maroon",
         things=(("bookcase", 1, 3), ("hearth-0", 8, 3), ("counter-glass", 3, 5), ("bed-0", 1, 7), ("stool", 7, 5),
                 ("crates", 8, 8), ("crate", 9, 6)),
         npc_spots={"emeric": (4, 4), "visitor": (4, 6)}),
    Room("roost", "The Roost", "roost", 18, 11, door_x=6, floor="barn", wall="barn", door_wide=2,
         decor=(("tack", 13), ("line-board", 14)),
         things=(*(("stall-back", x, 4) for x in (1, 4, 7, 10)), *(("stall-gate", x, 4) for x in (1, 4, 7, 10)),
                 ("counter-roost", 13, 6), ("saddles", 1, 7), ("feed-bin", 1, 9), ("bales", 10, 9), ("sacks", 12, 9), ("barrel", 16, 9),
                 ("lantern-0", 3, 2), ("lantern-0", 9, 2)),
         npc_spots={"roostwarden": (14, 5), "customer": (14, 7)}),
)}


def _mill_floor(x, y):
    cx, cy, rx, ry = MILL_OVAL
    return ((x + .5 - cx) / rx) ** 2 + ((y + .5 - cy) / ry) ** 2 <= 1


def grid(room):
    """The room's tiles as rows of VOID / TOP / FACE / FLOOR / DOORWAY."""
    w, h = room.width, room.height
    if room.wall == "rubble":
        floor = {(x, y) for y in range(h) for x in range(w) if _mill_floor(x, y)}
        face = set()
        for x in {x for x, _ in floor}:
            top = min(y for xx, y in floor if xx == x)
            face |= {(x, top - 1), (x, top - 2)}
        inside = floor | face
        cells = {}
        for y in range(h):
            for x in range(w):
                if (x, y) in floor:
                    cells[x, y] = FLOOR
                elif (x, y) in face:
                    cells[x, y] = FACE
                elif any((x + dx, y + dy) in inside for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                    cells[x, y] = TOP
                else:
                    cells[x, y] = VOID
        foot = max(y for x, y in floor if x == room.door_x)
        cells[room.door_x, foot + 1] = DOORWAY
        return ["".join(cells[x, y] for x in range(w)) for y in range(h)]
    rows = [TOP * w]
    rows += [TOP + FACE * (w - 2) + TOP for _ in range(2)]
    rows += [TOP + FLOOR * (w - 2) + TOP for _ in range(h - 4)]
    rows.append(TOP * room.door_x + DOORWAY * room.door_wide + TOP * (w - room.door_x - room.door_wide))
    return rows


def doorway(room):
    """The doorway tile: the room's way out, and where the party arrives facing in. (The left one, if it is wide.)"""
    rows = grid(room)
    return next((x, y) for y, row in enumerate(rows) for x, ch in enumerate(row) if ch == DOORWAY)


def arrival(room):
    """Where the party stands on coming in: the floor just inside the doorway."""
    x, y = doorway(room)
    return x, y - 1


def leaves_room(room, tile):
    """True for the doorway: stepping into it goes back out to the street, or from upstairs back down."""
    x, y = doorway(room)
    return tile[1] == y and x <= tile[0] < x + room.door_wide


def stairs(room):
    """The tiles at the foot of the room's stairs, left to right: stepping onto one goes up."""
    return next((((tx, bottom), (tx + 1, bottom)) for name, tx, bottom in room.things if name == "stairs-up"), ())


def other_floor(room, tile):
    """Where these stairs lead from here: (room, tile, facing). The party keeps to its side of the flight, and comes
    off it still walking the way it was."""
    if tile in stairs(room):
        above = next(r for r in ROOMS.values() if r.above == room.name)
        x, y = arrival(above)
        return above, (x + stairs(room).index(tile), y), "up"
    below = ROOMS[room.above]
    x, y = stairs(below)[tile[0] - doorway(room)[0]]
    return below, (x, y + 1), "down"


def _thing_size(name, sizes):
    w, h = sizes[name]
    return -(-w // TILE), -(-h // TILE)


def footprint(name, tx, bottom, sizes):
    """The tiles a thing stands on."""
    if name.startswith(OPEN):
        return set()
    tw, th = _thing_size(name, sizes)
    if name.startswith(SHAFT):
        return {(tx + tw // 2, bottom)}
    deep = next((rows for prefix, rows in DEEP.items() if name.startswith(prefix)), 1)
    rows = range(bottom - deep + 1, bottom + 1)
    return {(tx + c, y) for c in range(tw) for y in rows}


def floor(room, sizes):
    """Every tile the party can stand on: the floor, less what stands on it. (The doorway is
    the way out, not somewhere to stand.)"""
    open_tiles = {(x, y) for y, row in enumerate(grid(room)) for x, ch in enumerate(row) if ch == FLOOR}
    for name, tx, bottom in room.things:
        open_tiles -= footprint(name, tx, bottom, sizes)
    return open_tiles


def things(room, sizes):
    """The room's furniture back to front, like windehus.things: [(key, px, [(name, px, py)])]."""
    out = []
    for name, tx, bottom in room.things:
        w, h = sizes[name]
        span = -(-w // TILE) * TILE
        px = tx * TILE + (span - w) // 2
        out.append(((bottom + 1) * TILE, px, [(name, px, (bottom + 1) * TILE - h)]))
    return sorted(out, key=lambda t: t[:2])


def _door_column(name, sizes):
    if name == "windmill":
        return 4
    steps = {**windehus.STOOPS, **windehus.DOORSTEPS}
    return steps[name]


def _door_columns(name, sizes):
    return windehus.BARN_DOORS.get(name) or (_door_column(name, sizes),)


def entrances(sizes):
    """{door tile in town: room name}: the tile of each enterable building's door. The party
    faces it from the row below and steps in."""
    out = {}
    by_building = {room.building: room.name for room in ROOMS.values() if not room.above}
    for name, tx, bottom, *_ in windehus.OBJECTS:
        if name in by_building:
            out.update({(tx + column, bottom): by_building[name] for column in _door_columns(name, sizes)})
    return out
