"""The Keepers' Tomb: where the keepers of the Selvar song are buried, cut into the bluff above the
towpath. A stair from the towpath climbs to its door. Inside, north is deeper into the bluff:

    the keepers' stair   the way in, up from the towpath
    the porch            three teaching stones, and the first seal
    the gallery          the keepers' niches, the great mural, a shrine; a wing off each end
    the scriptorium      west: where the verses were cut. A teaching stone, a chest
    the hall of waking   east: the Red Night on the wall. A teaching stone, a chest
    the singers' hall    past the second seal: the ring where they sang. A teaching stone
    the struck niche     off its west side: the keeper whose name was cut away. A teaching stone, a chest
    the undercroft       past the third seal: the Red Night told in four panels. A teaching stone, a chest
    odra's vault         past the last seal: the first keeper, her testament, her gift

The seals are doors cut with sockets for Selvar glyphs. The teaching stones teach the glyphs (a
rubbing of each, the way the stones in the Lower Workings were read), and what to set in the
sockets is written on the walls nearby: an inscription, a mural, a law, an epitaph. seal.py is the
puzzle itself; tomb.py runs the visit; prepare_tomb.py paints it.

The words are Fjalora, cut in Selvar (the stroke data in prepare_lower_workings). vela, dorma and
shala are the same words as the Lower Workings and Retri's "Sa dorma"; the rest are new here.
"""
TILE = 16
WIDTH, HEIGHT = 60, 72
ROCK, FLOOR, PASSAGE, OUT = "#", ".", "d", ">"
FACE_ROWS = 2                           # a wall's face fills the two rows above the floor in front of it

# (name, (left, top, right, bottom)) of floor, inclusive. Listed in the order they are found.
ROOMS = (
    ("The Keepers' Stair", (29, 64, 30, 70)),
    ("The Porch", (20, 54, 39, 63)),
    ("The Gallery of Keepers", (6, 42, 53, 49)),
    ("The Scriptorium", (2, 20, 13, 27)),
    ("The Hall of the Waking", (46, 20, 57, 27)),
    ("The Singers' Hall", (18, 26, 41, 37)),
    ("The Struck Niche", (10, 31, 15, 36)),
    ("The Undercroft", (16, 12, 43, 21)),
    ("Odra's Vault", (22, 2, 37, 7)),
)
# Corridors, (left, top, right, bottom): the wings off the gallery, and the way into the struck niche.
HALLS = (
    (6, 28, 7, 41),                     # up to the scriptorium
    (52, 28, 53, 41),                   # up to the hall of the waking
    (16, 33, 17, 34),                   # the struck niche, off the singers' hall
)
WAY_OUT = ((29, 71), (30, 71))          # down the stair to the towpath
ARRIVAL = (29, 68)                      # just in, facing up, with room on the stair behind

# The words the teaching stones teach: {word: what it means}, in the order a seal's sockets turn.
WORDS = {
    "vela": "keep", "kanta": "song", "nokta": "night", "dorma": "sleep",
    "granina": "Granina", "nul": "never", "veska": "cut", "shala": "mountain",
}
# Where each teaching stone stands. Each is solid; it is read from the tile beside it.
STELES = {
    (21, 55): "vela", (38, 55): "kanta", (21, 62): "nokta",
    (3, 21): "dorma", (56, 21): "granina",
    (40, 27): "nul", (14, 35): "veska", (16, 16): "shala",
}

# The seals, from the way in. Each fills a two-wide gap in a wall four rows deep; its slab is in the
# wall's face, the lower two rows. {key: (left x, the wall's top row, the answer, its name, what it asks)}.
# Keys are saved, so never rename one.
SEALS = {
    "porch": (29, 50, ("vela", "kanta"), "The Porch Seal",
              "Two glyphs. It asks who lies beyond."),
    "gallery": (29, 38, ("kanta", "granina", "dorma"), "The Gallery Seal",
                "Three glyphs. What the keepers did, to whom, and how it ended."),
    "singers": (29, 22, ("nul", "veska", "kanta"), "The Singers' Seal",
                "Three glyphs. The keepers' one law."),
    "vault": (29, 8, ("dorma", "shala", "vela", "kanta"), "The First Keeper's Seal",
              "Four glyphs. What the first keeper said when the Red Night ended."),
}
SEAL_ORDER = tuple(SEALS)
# The seal puzzle's close-up: each socket's size, and where socket i of n sits in it (native px).
SOCKET_W, SOCKET_H = 26, 60


def socket_spot(n, i):
    return 14 + i * (SOCKET_W + 8), 22


def seal_tiles(key):
    """The tiles of a seal's gap: open once it is, rock till then."""
    x, top = SEALS[key][:2]
    return frozenset((x + dx, top + dy) for dx in (0, 1) for dy in range(4))


def seal_front(key):
    """The two floor tiles a seal is read from: just below its face."""
    x, top = SEALS[key][:2]
    return ((x, top + 4), (x + 1, top + 4))


# Burial niches in the gallery's north wall: {the floor tile in front: (name, the epitaph)}.
NICHES = {
    (9, 42): ("Odra", (
        "IN MEMORY OF ODRA, FIRST OF THE KEEPERS, WHO LIES BELOW.",
        "At the Red Night's end she said: SLEEP, MOUNTAIN. WE KEEP THE SONG.")),
    (14, 42): ("Tavi", (
        "TAVI, KEEPER. Forty verses cut, and never one twice.",
        "Her chisel hand outlasted her eyes.")),
    (19, 42): ("Brann", (
        "BRANN, KEEPER. He walked the river-markers every spring",
        "and sang each one back to sharpness.")),
    (40, 42): ("Selke", (
        "SELKE, KEEPER, and IMA, her daughter. Between them, a hundred years of the song.",)),
    (45, 42): ("Holt", (
        "HOLT, KEEPER. Drowned at the third marker in the flood year.",
        "The song was whole when they found him.")),
    (50, 42): ("the stone", ()),       # no name: a dead blue Call Stone left in it
}
# Murals cut into a north wall: {key: (the floor tiles in front, what it shows)}. Keys are saved.
MURALS = {
    "ring": (((23, 42), (24, 42), (25, 42), (26, 42)),
             ("A ring of keepers carved in relief, mouths open in song. Their lamps are cut in blue stone.",)),
    "rest": (((33, 42), (34, 42), (35, 42), (36, 42)),
             ("A mountain with a face of stone lies down among its hills and shuts its eyes.",)),
    "carry": (((5, 20), (6, 20), (7, 20), (8, 20)),
              ("Keepers carry tablets down to the river, to the markers on its banks.",
               "A tall hooded figure walks with them. A stone glows blue in her hands.")),
    "waking": (((49, 20), (50, 20), (51, 20), (52, 20), (53, 20)),
               ("The river runs red past the ridge. Roofs fall in.",
                "Over the ridge a shape of stone sits up, with two ember eyes.")),
    "law": (((21, 26), (22, 26), (23, 26), (24, 26)),
            ("The keepers' law, cut deep where every singer would see it:",
             "NEVER CUT THE SONG.")),
    "turned": (((35, 26), (36, 26), (37, 26), (38, 26)),
               ("Keepers turn their backs on one of their own. He holds a chisel.",
                "His face has been scraped off the stone.")),
    "night1": (((19, 12), (20, 12), (21, 12)),
               ("The first panel: one keeper alone at a river-marker, at night, a chisel raised.",)),
    "night2": (((24, 12), (25, 12), (26, 12)),
               ("The second: the river running red, and the ridge splitting open.",)),
    "night3": (((33, 12), (34, 12), (35, 12)),
               ("The third: the keepers in their ring, singing through the dark.",
                "At each one's feet a lamp has gone out.")),
    "night4": (((38, 12), (39, 12), (40, 12)),
               ("The last: dawn, and one keeper standing, her hand on the sleeping mountain.",
                "Under her: SHE SPOKE THE WORDS CUT ON HER NICHE.")),
}
STRUCK_NICHE = ((12, 31), (13, 31))     # the cut-away name in the struck niche's north wall
RIVER_DOOR = ((29, 2), (30, 2))         # the river door in the vault's north wall, sealed with glyphs nobody here knows
SARCOPHAGUS = ((29, 4), (30, 4))        # Odra's, in the middle of her vault
TABLET = ((5, 24), (6, 24))             # a half-cut verse on a trestle, in the scriptorium
SHRINE = (26, 46)                       # in the gallery, beside the way in
RING = (30, 32, 5.2, 3.6)               # the worn ring in the singers' hall floor: centre x, y, rx, ry in tiles
PILLARS = (
    (12, 46), (19, 46), (40, 46), (47, 46),
    (22, 29), (37, 29), (22, 34), (37, 34),
    (20, 15), (39, 15), (20, 19), (39, 19),
    (23, 3), (36, 3),
)
# Keepers' lamps on the walls: each hangs on the face above this floor tile.
LAMPS = (
    (27, 54), (32, 54),
    (27, 42), (32, 42), (11, 42), (17, 42), (42, 42), (48, 42),
    (10, 20), (47, 20), (55, 20),
    (27, 26), (32, 26), (19, 26), (40, 26),
    (27, 12), (32, 12), (17, 12), (42, 12),
    (26, 2), (33, 2),
)

# What each chest holds. Keys are saved, so never rename one.
CHESTS = {
    (12, 26): ("scriptorium", (("keepers_band", 1), ("Greater Potion", 2))),
    (47, 26): ("waking", (("Ember Feather", 2), ("Remedy", 2))),
    (10, 36): ("struck", (("chisel_charm", 1),)),
    (43, 20): ("undercroft", (("Greater Ether", 2), ("Ember Talisman", 1))),
    (23, 6): ("vault_west", (("lullaby_veil", 1),)),
    (36, 6): ("vault_east", (("odras_chime", 1), ("Ember Feather", 1))),
}


def _layout():
    grid = [[ROCK] * WIDTH for _ in range(HEIGHT)]
    for _, (x0, y0, x1, y1) in ROOMS:
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                grid[y][x] = FLOOR
    for x0, y0, x1, y1 in HALLS:
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                grid[y][x] = FLOOR
    for key in SEALS:
        for x, y in seal_tiles(key):
            grid[y][x] = PASSAGE
    for x, y in WAY_OUT:
        grid[y][x] = OUT
    return tuple("".join(row) for row in grid)


GRID = _layout()


def at(x, y):
    return GRID[y][x] if 0 <= x < WIDTH and 0 <= y < HEIGHT else ROCK


# Everything standing on the floor that the party can't walk through.
SOLID = frozenset((*STELES, *SARCOPHAGUS, *TABLET, SHRINE, *PILLARS, *CHESTS))


def floor():
    """Every tile the party can ever stand on (the seals' gaps once they are open, too)."""
    return frozenset((x, y) for y in range(HEIGHT) for x in range(WIDTH) if at(x, y) in (FLOOR, PASSAGE)) - SOLID


def room(tile):
    """The name of the room or hall this tile is in."""
    x, y = tile
    for name, (x0, y0, x1, y1) in ROOMS:
        if x0 <= x <= x1 and y0 <= y <= y1:
            return name
    for key in SEALS:
        if tile in seal_tiles(key):
            return SEALS[key][3]
    if 6 <= x <= 7 or 52 <= x <= 53:
        return "The Gallery of Keepers"
    return "The Struck Niche" if 16 <= x <= 17 else "The Keepers' Tomb"


def fresh_progress():
    return {"entered": False, "done": False, "words": [], "seals": [], "chests": [], "read": []}


def valid_progress(value):
    """Whether a saved progress record has the right shape and could have happened."""
    if not isinstance(value, dict) or set(value) != set(fresh_progress()):
        return False
    if any(type(value[flag]) is not bool for flag in ("entered", "done")):
        return False
    known = {"words": set(WORDS), "seals": set(SEALS), "chests": {key for key, _ in CHESTS.values()},
             "read": set(MURALS) | {f"niche:{name}" for name, _ in NICHES.values()} | {"struck", "sarcophagus", "tablet"}}
    for key, allowed in known.items():
        items = value[key]
        if not isinstance(items, list) or len(set(items)) != len(items) or not all(
                isinstance(item, str) and item in allowed for item in items):
            return False
    seals = value["seals"]
    if seals != list(SEAL_ORDER[:len(seals)]):            # they open in order, each behind the last
        return False
    if value["done"] and "vault" not in seals:
        return False
    return True
