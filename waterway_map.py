"""The Old Waterway: the tunnels under the Spillway, and where everything in them stands.

A stair in the Spillway's basin goes down to the landing. From there the long channel runs south:

    the landing         a save shrine, the first stack of barrels, a hatch that opens from below
    the long channel    a walk on each bank. The west one has fallen in; barrels block the east one
    the settling tanks  west of the channel, round the break in the bank: the west wheel
    the cooperage       east of it: the Dregs, their barrels and the east wheel
    the gates           shut until both wheels are turned
    the drowned gallery slab causeways over deep water, with a vault to the west and the overflow east
    the sump            a round pool where the channel ends: Sumpmaw, and the main sluice behind it

GRID uses the Spillway's codes. prepare_waterway.py bakes it; waterway.py runs the visit.
"""
from spillway import BRIDGE, FLOOR, LEDGE, ROCK, STEPS, TILE, WALKED, WATER, WEIR, WET

WIDTH, HEIGHT = 88, 98
SUMP, SUMP_R, POOL_R = (44, 83), (15.6, 10.4), (9.6, 5.6)

STAIR = (37, 4)                         # up to the Spillway, in the landing's north wall
SHRINES = ((51, 8), (36, 68))
HATCH = (53, 11)                        # in the landing's floor
LADDER = (51, 65)                       # on the wall of the alcove before the sump: the same shaft
WHEELS = {"west": (7, 25), "east": (80, 22), "main": (44, 91)}
GATES = ((39, 40), (47, 40))            # the left of three tiles across each bank
BARRICADE = ((47, 19), (48, 19), (49, 19))
VETCH, DREGS = (71, 26), ((70, 24), (70, 28))
BUNK_DOOR = ((69, 14), (70, 14))
GANG_LINE, GANG_RETREAT = 66, (62, 27)  # the gang stops anybody who walks this far in
SUMPMAW = (43, 83)                      # the left of its three tiles
SUMP_LINE, SUMP_RETREAT = 76, (41, 73)

# (what it holds). Keys are saved, so never rename one.
CHESTS = {
    (35, 11): ("landing", (("Potion", 2),)),
    (12, 29): ("tank_island", (("sluice_ring", 1),)),
    (25, 16): ("tank_corner", (("Ether", 2), ("Remedy", 1))),
    (73, 8): ("bunkroom", (("barrel_buckler", 1), ("Potion", 2))),
    (80, 34): ("cooperage", (("Ether", 1), ("Ember Feather", 1))),
    (44, 50): ("drowned_island", (("Toadstone", 2), ("Potion", 2))),
    (57, 58): ("drowned_corner", (("Ember Feather", 1), ("Ether", 1))),
    (10, 46): ("moss_vault", (("mossheart_charm", 1), ("Toadstone", 2))),
    (81, 45): ("overflow_north", (("siltwalkers", 1),)),
    (81, 60): ("overflow_south", (("Remedy", 2), ("Ether", 2))),
    (58, 81): ("sump", (("Ember Talisman", 1),)),
}
NOTES = {"barrels": (39, 6), "tally": (9, 16), "buckets": (48, 71)}

# Barrels and crates that only stand about: {tile: picture}.
CLUTTER = {
    (41, 6): "barrel", (38, 9): "crate",
    (61, 19): "barrels", (62, 19): "barrel", (64, 19): "crates", (67, 19): "barrels", (72, 19): "barrels", (73, 19): "crate",
    (61, 34): "crates", (63, 34): "barrel", (65, 34): "barrels", (67, 34): "barrels", (69, 34): "crate", (72, 34): "barrel",
    (73, 30): "barrels", (73, 22): "barrel", (79, 19): "crate", (81, 26): "barrels", (64, 30): "table", (64, 25): "sacks",
    (65, 7): "bed-0", (67, 7): "bed-1", (69, 7): "bed-2", (71, 11): "table", (70, 11): "stool", (64, 13): "crate", (64, 9): "barrel",
    (26, 33): "crate", (6, 34): "barrel",
}
BEDS = frozenset(tile for tile, name in CLUTTER.items() if name.startswith("bed-"))
WIDE = ("crates", "table")              # these fill the next tile east as well
PILLARS = (
    (35, 7), (53, 7), (15, 17), (17, 17), (7, 21), (7, 29), (25, 21), (25, 29), (16, 34),
    (63, 23), (63, 31), (69, 21), (69, 32),
    (30, 47), (33, 50), (30, 60), (33, 57), (58, 47), (55, 50), (55, 59), (42, 49), (46, 52),
    (10, 49), (20, 49), (10, 55), (20, 55), (68, 47), (80, 47), (68, 57), (80, 57),
    (37, 76), (51, 76), (32, 82), (56, 84), (37, 90), (51, 90),
)
# Lanterns hang two rows over these floor tiles. The Dregs keep theirs well fed.
LANTERNS = (
    (35, 5), (39, 5), (49, 5), (53, 5), (31, 19), (37, 19), (12, 15), (20, 15), (31, 33), (37, 33),
    (55, 27), (61, 18), (65, 18), (71, 18), (79, 18), (66, 7), (73, 7),
    (37, 43), (51, 43), (26, 48), (12, 45), (18, 45), (63, 48), (72, 44), (78, 44),
    (37, 66), (49, 66), (53, 66), (38, 74), (50, 74),
)
# Pipes in the wall, dripping into a drain.
SPOUTS = ((9, 15), (16, 15), (23, 15), (80, 18), (15, 45), (70, 44), (75, 44), (80, 44))


def _ellipse(x, y, radii):
    return ((x - SUMP[0]) / radii[0]) ** 2 + ((y - SUMP[1]) / radii[1]) ** 2


def _layout():
    grid = [[ROCK] * WIDTH for _ in range(HEIGHT)]

    def fill(x0, y0, x1, y1, code=FLOOR):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                grid[y][x] = code

    # The landing, and the channel falling in through its north wall.
    fill(34, 5, 54, 12)
    fill(42, 3, 46, 4, WEIR)
    fill(42, 5, 46, 12, WATER)
    fill(42, 10, 46, 10, BRIDGE)
    # The long channel. The west bank has gone into the water for three tiles.
    fill(39, 13, 49, 40)
    fill(42, 13, 46, 40, WATER)
    fill(39, 23, 41, 25, WATER)
    fill(42, 31, 46, 31, BRIDGE)
    # The settling tanks, with a way in above the break and a way out below it.
    fill(27, 19, 38, 20)
    fill(27, 33, 38, 34)
    fill(6, 15, 26, 35)
    for x, y in ((9, 18), (18, 18), (9, 27), (18, 27)):
        fill(x, y, x + 5, y + 5, WATER)
    fill(11, 28, 13, 30)
    fill(12, 31, 12, 32, BRIDGE)
    # The cooperage, its bunkroom, and the walk behind the side channel where the wheel is.
    fill(50, 27, 59, 28)
    fill(60, 18, 81, 35)
    fill(75, 18, 77, 35, WATER)
    fill(75, 25, 77, 25, BRIDGE)
    fill(69, 14, 70, 17)
    fill(64, 7, 74, 13)
    # The drop to the drowned gallery, with steps down each side.
    fill(39, 41, 41, 42, STEPS)
    fill(47, 41, 49, 42, STEPS)
    fill(42, 41, 46, 42, WEIR)
    fill(28, 41, 38, 42, LEDGE)
    fill(50, 41, 60, 42, LEDGE)
    fill(28, 43, 60, 62, WATER)
    for box in ((38, 43, 41, 45), (47, 43, 50, 45), (30, 47, 33, 50), (42, 49, 46, 52), (55, 47, 58, 50),
                (30, 57, 33, 60), (55, 56, 58, 59), (42, 58, 46, 62)):
        fill(*box)
    for box in ((39, 46, 39, 48), (34, 48, 38, 48), (49, 46, 49, 48), (50, 48, 54, 48), (31, 51, 31, 56),
                (57, 51, 57, 55), (34, 59, 41, 59), (44, 53, 44, 57)):
        fill(*box, BRIDGE)
    # West of it the vault, east of it the overflow.
    fill(23, 48, 29, 49)
    fill(8, 45, 22, 57)
    fill(12, 49, 18, 53, WATER)
    fill(59, 48, 65, 49)
    fill(66, 44, 82, 61)
    for y in range(48, 57):
        for x in range(69, 80):
            if ((x - 74) / 5.4) ** 2 + ((y - 52) / 4.4) ** 2 < 1:
                grid[y][x] = WATER
    # The last of the channel, with an alcove on each side.
    fill(40, 63, 48, 72)
    fill(43, 63, 45, 72, WATER)
    fill(35, 66, 39, 69)
    fill(49, 66, 53, 69)
    # The sump: a round walk, a pool, and the bank of silt the big one sits on.
    for y in range(HEIGHT):
        for x in range(WIDTH):
            if _ellipse(x, y, SUMP_R) <= 1:
                grid[y][x] = WATER if _ellipse(x, y, POOL_R) <= 1 else FLOOR
    fill(43, 72, 45, 78, WATER)
    fill(43, 74, 45, 74, BRIDGE)
    return ["".join(row) for row in grid]


GRID = _layout()

# Where the party is, by box: (left, top, right, bottom), title, how dangerous it is there.
ZONES = (
    ((34, 3, 54, 12), "Grate Landing", 0),
    ((6, 15, 26, 35), "Settling Tanks", 1),
    ((64, 7, 74, 14), "Crew Bunks", 0),
    ((60, 7, 82, 35), "The Cooperage", 1),
    ((28, 43, 60, 62), "The Drowned Gallery", 2),
    ((8, 45, 22, 57), "Moss Vault", 2),
    ((66, 44, 82, 61), "The Overflow", 2),
    ((35, 63, 53, 72), "Above the Sump", 0),
    ((28, 73, 60, 94), "The Sump", 0),
)


def at(x, y):
    return GRID[y][x] if 0 <= x < WIDTH and 0 <= y < HEIGHT else ROCK


def zone(tile):
    """(title, danger) of the part of the waterway this tile is in."""
    x, y = tile
    return next(((title, danger) for (x0, y0, x1, y1), title, danger in ZONES if x0 <= x <= x1 and y0 <= y <= y1),
                ("The Long Channel", 1))


# Props that are always in the way. The Dregs, the gates and the barricade come and go.
FIXED = frozenset((*SHRINES, HATCH, *WHEELS.values(), *CHESTS, *NOTES.values(), *CLUTTER, *PILLARS,
                   *((x + 1, y) for (x, y), name in CLUTTER.items() if name in WIDE)))


def floor():
    """Every tile the party can ever stand on."""
    return {(x, y) for y in range(HEIGHT) for x in range(WIDTH) if at(x, y) in WALKED} - FIXED


SUMPMAW_TILES = frozenset((SUMPMAW[0] + dx, SUMPMAW[1] + dy) for dx in range(3) for dy in (-1, 0))


def gate_tiles():
    return frozenset((x + i, y) for x, y in GATES for i in range(3))


# --- what the party has done down here, as the save keeps it ---------------------------------------
FLAGS = ("seen", "landing", "gang", "boss", "clear", "thanked", "hatch")
LISTS = {"wheels": frozenset(WHEELS), "chests": frozenset(key for key, _ in CHESTS.values()), "notes": frozenset(NOTES)}


def fresh_progress():
    return {**{flag: False for flag in FLAGS}, **{key: [] for key in LISTS}}


def gates_open(progress):
    return {"west", "east"} <= set(progress["wheels"])


def valid_progress(value):
    """Whether a saved progress record has the right shape and could have happened in this order."""
    if not isinstance(value, dict) or set(value) != set(fresh_progress()):
        return False
    if any(type(value[flag]) is not bool for flag in FLAGS):
        return False
    for key, known in LISTS.items():
        found = value[key]
        if (not isinstance(found, list) or any(not isinstance(item, str) or item not in known for item in found)
                or len(set(found)) != len(found)):
            return False
    return ((value["gang"] or "east" not in value["wheels"]) and (gates_open(value) or not value["boss"])
            and (value["boss"] or not value["clear"]) and value["clear"] == ("main" in value["wheels"])
            and (value["clear"] or not value["thanked"]))


def strips(columns=8, rows=3):
    """Boxes of tiles round the moving water, each small enough to draw quickly: (left, top, right, bottom)."""
    spouts = {(x, y - back) for x, y in SPOUTS for back in range(3)}
    for top in range(0, HEIGHT, rows):
        for left in range(0, WIDTH, columns):
            wet = [(x, y) for y in range(top, min(top + rows, HEIGHT)) for x in range(left, min(left + columns, WIDTH))
                   if at(x, y) in WET or (x, y) in spouts]
            if wet:
                xs, ys = [x for x, _ in wet], [y for _, y in wet]
                yield min(xs), min(ys), max(xs) + 1, max(ys) + 1
