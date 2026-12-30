"""The Drovers' Road, one character a tile: where everything on it stands, and what it takes to light its lamps.

The High Order's courier road, over the tops from Sunrest, with a roost-tower every few miles and nobody on it for a
hundred years. East to west, which is uphill:
    the gate          the road comes up out of the pines (T) at the end of the Sunrest fields
    First Roost       a tower (1) under the ridge, its lamp down at the foot of its chain. The winch (k) has lost its
                      handle to two Dregs in the sheepfold across the road
    the Drover Bridge over the gorge (G). Its middle is a drawbridge on First Roost's own chain: the lamp goes up, and
                      the bridge comes down
    Bridge Roost      a tower (2) and three call bells (u). The waystones (S) along the road say how they are rung
    the long stair    (^) straight up the scarp to
    the tops          the Dregs' camp, asleep, with the birds of Windehus in a corral (x). Bridge Roost's light comes
                      up the pass into the Order's own mirror (m), and five more (M) will carry it to
    Last Roost        a tower (3) at the far end. Past it the road goes on west, under a rockslide (X)

    B  the ridge's top       b  its face           .  the moor             =  the road
    w  a drystone wall       l  the same, down     V  nothing but air, and the valley a long way under it
    D  the bridge's deck     p  its parapet        o  a boulder            g  gorse
    f  a fire                F  the same, out      W  a cart               c  inside the corral
    C  a chest               s  a shrine

drovers_road.py is the visit, and prepare_drovers.py paints it (assets/drovers).
"""

NAME = "The Drovers' Road"
MAP = (
    "BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB",
    "BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB",
    "BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB",
    "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB",
    "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB",
    "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB",
    "XXXX.o..33333....oo..g...xccccccccccx.....WWo..BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB",
    "XXXX.....................xccccccccccx.........CBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB",
    "XXXX...........M......M..xccccccccccx...F......BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB",
    "XXXX.....................xxxxxxxxxxxx..........BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB",
    "XXXX.======================================....BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB",
    "XXXX.======================================....BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB",
    "XXXX.C....M....M......M.................===.m..BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB",
    "XXXX..o..........g......o....g...o....g.===..s.BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB",
    "XXXXwwwwwwwwwllwwwwwwwwwlllwwwwlwwwwwww.===....BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB",
    "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb^^^bbbbbbBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB",
    "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb^^^bbbbbbBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB",
    "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb^^^bbbbbbBBBBBBBBGGGGGGBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB",
    "VVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVBBbb^^^bbbbbbbbbbbbbbGGGGGGbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbTTTTTTTTTT",
    "VVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVBBbb^^^bbbbbbbbbbbbbbGGGGGGbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbTTTTTTTTTT",
    "VVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVBBbb^^^bbbbbbbbbbbbbbGGGGGGbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbTTTTTTTTTT",
    "VVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVBB..===...22222.u.u.uGGGGGG.....o........k.11111...........TTTTTTTTT",
    "VVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVBB..===..............GGGGGG..o........gg.....................TTTTTTT",
    "VVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVBB..===..............GGGGGG.......g...................o....g.TTTTTTT",
    "VVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVBB..===............S.pppppp..S...........................S...TTTTTTT",
    "VVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVBB..=================DDDDDD=========================================",
    "VVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVBB..=================DDDDDD=========================================",
    "VVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVBB...................pppppp...wwww..wwww......................TTTTTT",
    "VVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVBB.C.....g...........GGGGGG...w........w........g..........C..TTTTTT",
    "VVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVbb.............g.....GGGGGG.g.w.....f..w..........oo....o.....TTTTTT",
    "VVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVbb.o..............o..GGGGGG...wWW......w..g..............g..TTTTTTTT",
    "VVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVbbbwwwwwwwwwwwwwwwwwwGGGGGGwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwTTTTTTTT",
    "VVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVGGGGGGVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVTTTTTTTT",
    "VVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVGGGGGGVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVTTTTTTTT",
    "VVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVGGGGGGVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVTTTTTTTT",
    "VVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVGGGGGGVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVTTTTTTTT",
)
WIDTH, HEIGHT = len(MAP[0]), len(MAP)
WALKED = ".=^D"
TOPS = 15                               # above this row they are up on the tops
RIDGE = 20                              # and down to this one the ridge goes on behind the wood
EDGE = 30                               # the last one before there's nothing but air to the south


def marks(mark):
    return frozenset((x, y) for y, row in enumerate(MAP) for x, m in enumerate(row) if m == mark)


def at(x, y):
    """The mark at a tile. Past the edges the country goes on as it was."""
    return MAP[max(0, min(HEIGHT - 1, y))][max(0, min(WIDTH - 1, x))]


WAY_BACK = frozenset((WIDTH - 1, y) for y in (25, 26))       # stepping onto it walks back out by the old gate
ARRIVAL = (WIDTH - 3, 25)
SHRINE = next(iter(marks("s")))
RESUME = (SHRINE[0] - 1, SHRINE[1])                           # a save that no longer fits the map wakes by the shrine
STAIR = marks("^")

# --- the towers ----------------------------------------------------------------------------------------------------
TOWER_AT = {"first": 79, "bridge": 46, "last": 8}             # each is five tiles wide, from here, with its door in the middle one
TOWER_ROW = {"first": 21, "bridge": 21, "last": 6}
POSTS = {"first": ("First Roost", (84, 21)), "bridge": ("Bridge Roost", (44, 21)), "last": ("Last Roost", (13, 6))}
ORDER = ("first", "bridge", "last")
DOORS = {key: frozenset((x + i, TOWER_ROW[key]) for i in range(5)) for key, x in TOWER_AT.items()}
DOOR = {key: (x + 2, TOWER_ROW[key]) for key, x in TOWER_AT.items()}

# First Roost: a winch, a handle, and a bridge on the other end of the chain.
WINCH = next(iter(marks("k")))
FOLD = frozenset((x, y) for x in range(67, 75) for y in range(28, 31))
FOLD_FIRE, GATE_OF_FOLD = (72, 29), ((70, 28), (71, 28))
RUSTLERS = (("Burr", (73, 29), "left"), ("Tick", (72, 30), "up"))
DRAW = frozenset((x, y) for x in range(58, 62) for y in (25, 26))   # the part of the deck that lifts

# Bridge Roost: three bells, and what the waystones say of them, in the order a rider from Sunrest comes to them.
BELLS = {(52, 21): "small", (54, 21): "middle", (56, 21): "great"}
WAYSTONES = {(93, 24): ("I", "small"), (65, 24): ("II", "great"), (55, 24): ("III", "middle")}
CALL = tuple(bell for _, bell in sorted(WAYSTONES.values(), key=lambda stone: len(stone[0])))

# Last Roost: the light comes in along this row, going west, and has to go up into the tower's burning-glass.
FIRST_MIRROR = next(iter(marks("m")))
LIGHT_FROM, LIGHT_GOING = (FIRST_MIRROR[0] - 1, FIRST_MIRROR[1]), (-1, 0)
GLASS = (10, 7)                         # under the tower's front: light going up through here is in
MIRRORS = ((22, 12), (22, 8), (15, 8), (15, 12), (10, 12))
AS_FOUND = "/\\\\//"                    # how they were left. Two are right, so only following the light will do it
STOPS = "Bbox123cTFWCM"                 # what the light doesn't get past. A wall is only waist high

# --- the camp --------------------------------------------------------------------------------------------------------
CORRAL = marks("x")
SLEEPERS = (("pim", (39, 7), 0), ("midge", (41, 8), 1))
CART_ASLEEP = frozenset(((42, 6), (43, 6)))                    # and who is in it
CAMP = CART_ASLEEP | {tile for _, tile, _ in SLEEPERS} | {(40, 8)}
CORRAL_FACE = frozenset((x, 9) for x in range(25, 37))
CORRAL_GATE = (30, 9)

CHESTS = {(95, 28): ("pines", ("supply", "Greater Potion", 2)), (39, 28): ("nook", ("item", "couriers_spurs", 1)),
          (46, 7): ("camp", ("gold", 460, 1)), (5, 12): ("slide", ("item", "roostwardens_horn", 1))}
SLIDE = marks("X")

# --- where things look for trouble ------------------------------------------------------------------------------------
QUIET = 4                               # nothing comes this close to a tower, a camp or the way out


def zone(tile):
    x, y = tile
    if y <= TOPS:
        return "Last Roost" if x < 17 else "The Tops"
    if STAIR and (x, y) in STAIR:
        return "The Long Stair"
    return "Bridge Roost" if x < 57 else "The Drover Bridge" if x < 63 else "First Roost" if 73 <= x < 90 else "The Drovers' Road"


def odds(tile):
    """The chance that something comes over the wall at them on this step."""
    x, y = tile
    if tile in STAIR or 57 <= x <= 62 and y > TOPS or x > 97 or y < TOPS and x <= 24:       # nor among the mirrors: they are thinking
        return 0
    near = [DOOR[key] for key in ORDER] + [SHRINE, (71, 29), (40, 7), (54, 21)]
    if any(abs(x - nx) <= QUIET and abs(y - ny) <= QUIET - 1 for nx, ny in near):
        return 0
    return .07


def floor(bridge_down):
    """Every tile the party can stand on. The posts are roost.py's to take out of it."""
    lifted = set() if bridge_down else DRAW
    return frozenset((x, y) for y, row in enumerate(MAP) for x, m in enumerate(row) if m in WALKED) - lifted


# --- the light ----------------------------------------------------------------------------------------------------------
def turned(mirror, going):
    """Which way light leaves a mirror standing "/" or "\\"."""
    dx, dy = going
    return (-dy, -dx) if mirror == "/" else (dy, dx)


def beam(stands):
    """The light's way over the tops, with the mirrors standing like this: (the tiles it turns at, first to last, and what
    it comes to: "glass", "birds", "edge" or "stone")."""
    (x, y), going = LIGHT_FROM, LIGHT_GOING
    corners = [FIRST_MIRROR]
    for _ in range(300):
        if (x, y) in MIRRORS:
            corners.append((x, y))
            going = turned(stands[MIRRORS.index((x, y))], going)
        elif (x, y) == GLASS and going == (0, -1):
            return corners + [(x, y - 1)], "glass"
        elif y >= TOPS:
            return corners + [(x, y + 1)], "edge"
        elif at(x, y) in STOPS or not (0 <= x < WIDTH and y >= 0):
            return corners + [(x, y)], "birds" if (x, y) in CORRAL else "stone"
        x, y = x + going[0], y + going[1]
    return corners, "stone"


# --- what they have done --------------------------------------------------------------------------------------------------
def fresh_progress():
    return {"entered": False, "handle": False, "rustlers": False, "mirrors": AS_FOUND, "chests": [], "read": [],
            "drover": False, "ledger": False}


def valid_progress(progress):
    fresh = fresh_progress()
    if not isinstance(progress, dict) or set(progress) != set(fresh):
        return False
    if any(type(progress[key]) is not type(value) for key, value in fresh.items()):
        return False
    return (len(progress["mirrors"]) == len(MIRRORS) and set(progress["mirrors"]) <= set("/\\")
            and all(isinstance(key, str) for key in progress["chests"])
            and set(progress["chests"]) <= {key for key, _ in CHESTS.values()} and len(set(progress["chests"])) == len(progress["chests"])
            and all(isinstance(name, str) for name in progress["read"]) and (progress["drover"] or not progress["ledger"])
            and (progress["rustlers"] or not progress["handle"]))
