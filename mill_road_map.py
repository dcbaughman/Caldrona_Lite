"""The Mill Road, one character a tile: the country between the Sunrest fields and Windehus, and what stands in it.

The road comes up out of the fields by the cut in their north cliff, with the mountain on its right hand, and climbs in two
steps to Windehus. The mountain is between the party and Retri's home the whole way: from here that is four days round, by
the west road. Two lands, one above the other, with a cliff between them:
    Wild Grass        the lower one. A dead beacon stands halfway along it, where a trader's cart has lost a wheel, and
                      over the bridge there is what is left of a watchtower
    Mill Country      the upper one, with walls round its fields. In a hollow in the west of it something has gone to sleep
                      round the beacon's stone
    the old stair     (^) up through the cliff from one to the other, shut till the beacon is lit

    B  rock             T  wood             ~  the river        F  a fall of it      #  the bridge       r  reeds
    =  the road         .  grass            "  tall grass       h  hay               p  ploughed ground
    w  a drystone wall  _  behind the beacon's windbreak, where nobody goes          o  a boulder        g  gorse
    l  a road lamp      A  the beacon       c  the trader's cart                     W  the lost wagon   x  what fell off it
    R  the watchtower   C  a chest          s  a shrine         S  a signpost        H  a haystack
    G  the west gate    n  whatever is asleep in the hollow     P  a gatepost        k  a hedge

mill_road.py is the visit, and prepare_mill_road.py paints it (assets/mill-road).
"""

NAME = "The Mill Road"
MAP = (
    "BBBBBBBBBBBBBBBBBTTTTTTTTTTTTTTTTTTTTTTTTkP.=.PkTTTTTTTTBBBBBBBBBBBBBBBBBBBB",
    "BBBBBBBBBBBBBBBBBTTTTTTTTTTTTTTTTTTTTTTTT...=...TTTTTTTTBBBBBBBBBBBBBBBBBBBB",
    "BBBBBBBBBBBBBBBBBTTTTTTTTTTTTTTTTTTTTTTTT...=...TTTTTTTTBBBBBBBBBBBBBBBBBBBB",
    "BBBBBBBBBBBBBBBBBTTTTTTTTTTTTTTTTTTTTTTTT...=...TTTTTTTTBBBBBBBBBBBBBBBBBBBB",
    "BBBBBBBBBBBBBBBB............................=.S.........BBBBBBBBBBBBBBBBBBBB",
    'BBBBBBBBBBBBBBBB....."""...................l=............BBBBBBBBBBBBBBBBBBB',
    'BBBBBBBBBBBBBBBB...."""""..wwwwwwwwwww......=..wwwwwwwwwwBBBBBBBBBBBBBBBBBBB',
    'BBBBBo.......BBB...""""""".wpppppppppw......=..whhhhhhhhw.FFFBBBBBBBBBBBBBBB',
    'BBBBB........BBB.."""""""""wpppppppppw......=..whHHhhhhhw.FFFBBBBBBBBBBBBBBB',
    'BBBBB..nnnn..BBB.."""""""""wppppppppp.......=...hhhhhHHhw.FFFBBBBBBBBBBBBBBB',
    'BBBBB..nnnn..BBB.."""""""""wppppppppp.......=...hhhhhhhhw.~~~BBBBBBBBBBBBBBB',
    'BBBBB........BBB...""""""".wpppppppppw......=..whhhhhhhhw.~~~BBBBBBBBBBBBBBB',
    'BBBBB........BBB.."""""""".wwww..wwwww.======..wwwwwwwwww.~~~BBBBBBBBBBBBBBB',
    'BBBBB........BBB."""""""".............l=..................~~~BBBBBBBBBBBBBBB',
    'BBBBB......o.BBB."""""""...............=..................~~~BBBBBBBBBBBBBBB',
    'BBBBBBB....BBBBB."""""""...............=........."""""....~~~BBBBBBBBBBBBBBB',
    'BBBBBBB....BBBBB.."""""................=........"""""""..~~~~BBBBBBBBBBBBBBB',
    'BBBBBBB....BBBBBg......................=.......""""""""".~~~rBBBBBBBBBBBBBBB',
    'BBBBBBB...................l............=.......""""""""".~~~rBBBBBBBBBBBBBBB',
    'BBBBBBB....................=============........"""""""..~~~rBBBBBBBBBBBBBBB',
    'BBBBBBB....................=....................."""""...~~~rBBBBBBBBBBBBBBB',
    "BBBBBBB.......==============.............................~~~rBBBBBBBBBBBBBBB",
    "BBBBBBB.......=l.........................................~~~~BBBBBBBBBBBBBBB",
    "BBBBBBB.......=...........................................~~~BBBBBBBBBBBBBBB",
    "BBBBBBB.......=.......BBBBBBBBB^^BBBBBBBBBBBBBBBBBBBBBBBBB~~~BBBBBBBBBBBBBBB",
    "BBBBBBB.......=.....BBBBBBBBBBB^^BBBBBBBBBBBBBBBBBBBBBBBBB~~~BBBBBBBBBBBBBBB",
    "BBBBBB..o.....=...BBBBBBBBBBBBB^^BBBBBBBBBBBBBBBBBBBBBBBBB~~~BBBBBBBBBBBBBBB",
    "BBBBBB........=...BBBBBBBBBBBBB^^BBBBBBBBBBBBBBBBBBBBBBBBBFFFBBBBBBBBBBBBBBB",
    "BBBBBB.......l=...BBBBBBBBBBBBB^^BBBBBBBBBBBBBBBBBBBBBBBBBFFFBBBBBBBBBBBBBBB",
    "BBBBB.......S.=.....BBBBBBBBBBB^^BBBBBBBBBBBBBBBBBBBBBBBBBFFFBBBBBBBBBBBBBBB",
    "BBBBB.........=.....o.............................o.......~~~BBBBBBBBBBBBBBB",
    '====G==========....o.g..................""""""""..........~~~BBBBBBBBBBBBBBB',
    'TTTTT.........=...................wwww""""""""""""........~~~BBBBBBBBBBBBBBB',
    'TTTTT.........=..............s....w__w""""""""""""".......~~~BBBBBBBBBBBBBBB',
    'TTTTT.........=........==========.w__w"""""""""""""......~~~~BBBBBBBBBBBBBBB',
    'TTTTT.........=........=......S.=..AA""""""""""""""......~~~.RRRRRBBBBBBBBBB',
    'TTTTT.."""""".==========........=..AA."""""""""""""......~~~.RRRRRBBBBBBBBBB',
    'TTTTT.""""""""........l.........=......."""""""""""......~~~......BBBBBBBBBB',
    'TTTTT""""""""".............cc...=..........."""""""".....~~~....C.BBBBBBBBBB',
    'TTT...""""""""""""""""""".......=............""""""......~~~......BBBBBBBBBB',
    'TTT...og"""""""""""""""""""""...=l...........""""""......~~~......BBBBBBBBBB',
    'TTT.......""""""""""""""""""""..==========.....""........~~~~.....BBBBBBBBBB',
    'TTT..........""""""""""""""""""..........=...............S~~~.....BBBBBBBBBB',
    'BBBBBBB..............."""""""""..........=.............l..~~~.....BBBBBBBBBB',
    'BBBBBBB..............."""""""""..........================.###.....BBBBBBBBBB',
    'BBBBBBB........WWW...."""""""""..............l..........=.~~~.g.BBBBBBBBBBBB',
    'BBBBBBBBBB....xWWWx...""""""""".....""""""""""....TTTT..=.~~~...BBBBBBBBBBBB',
    'BBBBBBBBBB............"""""""""...""""""""""""""..TTTT..=.~~~BBBBBBBBBBBBBBB',
    'BBBBBBBBBB............."""""""....""""""""""""""..TTTT..=.~~~BBBBBBBBBBBBBBB',
    'BBBBBBBBBB.............."""""go...""""""""""""""..TTTT..=.~~~BBBBBBBBBBBBBBB',
    'BBBBBBBBBBB..........BBBBBB.........""""""""""....TTTT..=.~~~BBBBBBBBBBBBBBB',
    "BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB................TTTT..=.~~~BBBBBBBBBBBBBBB",
    "BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB..........TTTT.l=.~~~BBBBBBBBBBBBBBB",
    "BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB.o.TTTT..=.~~~BBBBBBBBBBBBBBB",
    "BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB..gTTTT..=B~~~BBBBBBBBBBBBBBB",
    "BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB=B~~~BBBBBBBBBBBBBBB",
    "BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB=B~~~BBBBBBBBBBBBBBB",
    "BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB=B~~~BBBBBBBBBBBBBBB",
)
WIDTH, HEIGHT = len(MAP[0]), len(MAP)
WALKED = '.="hp#^'
UPPER = 24                              # the first row of the cliff between the two lands


def marks(mark):
    return frozenset((x, y) for y, row in enumerate(MAP) for x, m in enumerate(row) if m == mark)


def at(x, y):
    """The mark at a tile. Past the edges the country goes on as it was."""
    return MAP[max(0, min(HEIGHT - 1, y))][max(0, min(WIDTH - 1, x))]


def box(x0, y0, x1, y1):
    return frozenset((x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1))


def line(points):
    """Every tile along a road that turns at these."""
    out = [points[0]]
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        dx, dy = (x1 > x0) - (x1 < x0), (y1 > y0) - (y1 < y0)
        while out[-1] != (x1, y1):
            out.append((out[-1][0] + dx, out[-1][1] + dy))
    return tuple(out)


# --- the road, from the fields to Windehus --------------------------------------------------------------------------
TURNS = ((56, 57), (56, 44), (41, 44), (41, 41), (32, 41), (32, 34), (23, 34), (23, 36), (14, 36), (14, 21), (27, 21), (27, 19),
         (39, 19), (39, 12), (44, 12), (44, 0))
ROAD = line(TURNS)
WEST_ROAD = line(((14, 31), (0, 31)))
TO_FIELDS_EAST = 49                                              # the first column of the fields, in this map's
TO_FIELDS = frozenset((x, HEIGHT - 1) for x in range(WIDTH) if MAP[-1][x] in WALKED)       # stepping onto these leaves
TO_TOWN = frozenset((x, 0) for x in range(WIDTH) if MAP[0][x] in WALKED)
FROM_FIELDS, FROM_TOWN = (56, HEIGHT - 5), (44, 4)              # far enough in for a line of birds to be behind whoever leads

SHRINE = next(iter(marks("s")))
RESUME = (SHRINE[0], SHRINE[1] + 1)                            # a save that no longer fits the map wakes by the shrine
BRIDGE, STAIR = marks("#"), marks("^")
STAIR_GATE = frozenset((x, max(y for _, y in STAIR)) for x in (31, 32))       # across the foot of it, till the beacon is lit
WEST_GATE = next(iter(marks("G")))
BEACON, CART, WAGON, TOWER = marks("A"), marks("c"), marks("W") | marks("x"), marks("R")
BEAST = marks("n")
BY_THE_LIGHT = box(39, 36, 42, 36)                             # and where he goes to sleep once the beacon burns
TRADER = (29, 39)                       # beside the cart, once there is nothing round it
CHESTS = {next(iter(marks("C"))): ("watch", ("item", "watchmans_compass", 1))}

# The road's lamps, in the order the road comes to them from the fields. What they have lit is kept by their number.
LAMPS = ((55, 52), (55, 43), (45, 45), (33, 40), (22, 37), (13, 28), (15, 22), (26, 18), (38, 13), (43, 5))
SIGNS = {(57, 42): "bridge", (30, 35): "beacon", (12, 29): "west", (46, 4): "town"}

# --- who is waiting, and where --------------------------------------------------------------------------------------------
# Each of these runs from one side of the country to the other, so nobody goes by without meeting it. A beaten or a frightened
# party is set down outside, on whichever side it came from.
AMBUSH = {"cart": box(24, 30, 37, 53), "ram": box(5, 25, 17, 27), "pack": box(29, 4, 33, 23)}
RETREAT = {"cart": ((41, 42), (21, 36)), "ram": ((14, 30), (14, 22)), "pack": ((26, 21), (36, 19)),
           "wagon": ((20, 44),), "beast": ((9, 16),)}
# Where he walked, with the stone in his mouth: from the beacon round by the road and up to the hollow. His prints are along it.
HIS_WAY = ((34, 37), (33, 34), (31, 32), (14, 32), (14, 21), (10, 18), (9, 12))
SAFE = 4                                # nothing comes this close to the beacon, the way out or the way in


def zone(tile):
    x, y = tile
    if tile in STAIR:
        return "The Old Stair"
    if y < UPPER:
        return "The Hollow" if x < 14 and y < 18 else "Mill Country"
    return "The Old Watch" if x > 60 else "Wild Grass"


def near(tile, spot, reach=SAFE):
    return abs(tile[0] - spot[0]) <= reach and abs(tile[1] - spot[1]) < reach


def beside_the_road(reach):
    """{a tile this close to the road: how far along the road that is}"""
    return {(x + dx, y + dy): n for far in range(reach, -1, -1) for n, (x, y) in enumerate(ROAD)
            for dx in range(-far, far + 1) for dy in range(-far, far + 1)}


def _stretches():
    """{a tile on the road or at the edge of it: the number of the lamp it is nearest to, going by the road}"""
    along = [min(range(len(ROAD)), key=lambda n: abs(ROAD[n][0] - x) + abs(ROAD[n][1] - y)) for x, y in LAMPS]
    return {tile: min(range(len(LAMPS)), key=lambda lamp: abs(along[lamp] - n)) for tile, n in beside_the_road(1).items()}


STRETCH = _stretches()                  # a lamp somebody has filled keeps its own stretch of the road,
LIT_ROAD = frozenset(beside_the_road(3))               # and the beacon keeps the whole of it, and some of the grass


def odds(tile, lamps=(), beacon=False):
    """The chance that something comes out of the grass on this step. lamps: the ones they have lit. beacon: whether it burns."""
    if (tile in STAIR or tile in BRIDGE or zone(tile) in ("The Hollow", "The Old Watch") or STRETCH.get(tile) in lamps
            or beacon and tile in LIT_ROAD or any(near(tile, spot) for spot in (FROM_FIELDS, FROM_TOWN, SHRINE, (35, 37), TRADER))):
        return 0
    return .11 if at(*tile) == '"' else .07


def _open():
    """Every tile there is a way to, with nothing shut."""
    walked = {(x, y) for y, row in enumerate(MAP) for x, m in enumerate(row) if m in WALKED}
    seen, todo = {FROM_FIELDS}, [FROM_FIELDS]
    while todo:
        x, y = todo.pop()
        for tile in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if tile in walked and tile not in seen:
                seen.add(tile)
                todo.append(tile)
    return frozenset(seen)


OPEN = _open()                          # which leaves out the west road past its gate


def floor(stair):
    """Every tile the party can stand on. stair: whether the gate at the foot of it is open."""
    return OPEN if stair else OPEN - STAIR_GATE


def way_back(kind, tile):
    """Where running away from a fight sets them down: the side they came to it from."""
    return min(RETREAT[kind], key=lambda spot: abs(spot[0] - tile[0]) + abs(spot[1] - tile[1]))


# --- what they have done ---------------------------------------------------------------------------------------------------
# lamps are the ones they have lit by hand. The beacon wakes the rest, and those aren't in it. (In a journey from before
# 2026-12-28 lighting the beacon put all ten in, and the mill's hundred for it went on the end of paid.)
GOODS = ("", "found", "returned")


def fresh_progress():
    return {"entered": False, "lamps": [], "paid": 0, "cart": False, "ram": False, "pack": False, "wagon": False, "goods": "",
            "stone": False, "beacon": False, "stair": False, "chests": [], "read": []}


def valid_progress(progress):
    fresh = fresh_progress()
    if not isinstance(progress, dict) or set(progress) != set(fresh):
        return False
    if any(type(progress[key]) is not type(value) for key, value in fresh.items()):
        return False
    lamps, chests, read = progress["lamps"], progress["chests"], progress["read"]
    return (all(type(n) is int and 0 <= n < len(LAMPS) for n in lamps) and len(set(lamps)) == len(lamps)
            and 0 <= progress["paid"] <= len(lamps) + progress["beacon"] and progress["goods"] in GOODS
            and all(isinstance(key, str) for key in (*chests, *read)) and len(set(chests)) == len(chests)
            and set(chests) <= {key for key, _ in CHESTS.values()}
            and (progress["wagon"] or not progress["goods"]) and (progress["cart"] or progress["goods"] != "returned")
            and (progress["stone"] or not progress["beacon"]) and (progress["beacon"] or not progress["stair"]))
