"""The woods round the Sunrest fields. Wherever the field ends and the cliffs or the river don't, a
pine wood stands, so the party never walks into a wall it cannot see.

The field's edges are drawn below as text, one character a tile, the whole field from
its top-left:
    T  woods: pines too thick to pass
    =  the old trail east, a faint track off the road the party can walk
    F  the watch's fence across it, where the trail meets the trees
    -  the trail on under the trees, past the fence. Once the watch opens the fence (sentry.py)
       the party walks through it and on a step, and the next step takes it into the East Woods
       (towpath.py)
    S  the waystone at the fork, pointing the way to Windehus
    :  the old track west, from the corner of the road to
    G  the chained gate at the head of the Drovers' Road (drovers_gate.py), with
    P  a stone pillar either side of it, and
    ,  the track on under the trees behind it. A step in, and the next is the road (drovers_road.py)
    .  anything else (the field, its roads, the river, the cliffs: their own modules draw those)
prepare_woods.py draws all of it. The pines are the same trees as Windehus's
(prepare_town_tiles.pine), so the field and the town are one country.

To open a way later, change the marks and run prepare_woods.py again: assets/woods/ART.md says how.
test_woods.py checks that every edge the party can reach is something it can see.
"""

WOODS_MAP = (
    "................................................................",
    "................................................................",
    "................................................................",
    "TTT....................................................TTTTTTTTT",
    "TTT....................................................TTTTTTTTT",
    "TTT....................................................TTTTTTTTT",
    "TTT....................................................TTTTTTTTT",
    "TTT....................................................TTTTTTTTT",
    "TTT....................................................TTTTTTTTT",
    "TTT....................................................TTTTTTTTT",
    "TTT....................................................TTTTTTTTT",
    "TTT....................................................TTTTTTTTT",
    "TTT....................................................TTTTTTTTT",
    "TTT....................................................TTTTTTTTT",
    "TT.....................................................TTTTTTTTT",
    "TT.....................................................TTTTTTTTT",
    "TT.....................................................TTTTTTTTT",
    "TTP....................................................TTTTTTTTT",
    ",,G::::..........................======================F--------",
    "TTP..............................S.....................TTTTTTTTT",
    "TTT....................................................TTTTTTTTT",
    "TTT....................................................TTTTTTTTT",
    "TTT....................................................TTTTTTTTT",
    "TTT....................................................TTTTTTTTT",
    "TTT....................................................TTTTTTTTT",
    "TTTT...................................................TTTTTTTTT",
    "TTTT...................................................TTTTTTTTT",
    "TTTT...................................................TTTTTTTTT",
    "TTTT...................................................TTTTTTTTT",
    "TTTT...................................................TTTTTTTTT",
    "TTTT...................................................TTTTTTTTT",
    "TTTT...................................................TTTTTTTTT",
    "TTTT...................................................TTTTTTTTT",
    "TTTTT..................................................TTTTTTTTT",
    "TTTTTTTTTTTTTTTT....TTT................................TTTTTTTTT",
    "TTTTTTTTTTTTTTTTTTTTTTTTT..............................TTTTTTTTT",
    "TTTTTTTTTTTTTTTTTTTTTTTTT..............................TTTTTTTTT",
    "TTTTTTTTTTTTTTTTTTTTTTTTT..............................TTTTTTTTT",
    "TTTTTTTTTTTTTTTTTTTTTTTTT..............................TTTTTTTTT",
    "TTTTTTTTTTTTTTTTTTTTTTTTT..............................TTTTTTTTT",
    "TTTTTTTTTTTTTTTTTTTTTTTT...............................TTTTTTTTT",
    "TTTTTTTTTTTTTTTTTTTTTTT................................TTTTTTTTT",
    "TTTTTTTTTTTTTTTTTTTTTT.....T.................TTT.......TTTTTTTTT",
    "TTTTTTTTTTTTTTTTTTTTTT....TTTT.............TTTTTT......TTTTTTTTT",
    "TTTTTTTTTTTTTTTTTTTTTT....TTTTTTT.......TTTTTTTTTT.....TTTTTTTTT",
    "TTTTTTTTTTTTTTTTTTTTTT....TTTTTTTTTT..TTTTTTTTTTTTTT...TTTTTTTTT",
    "TTTTTTTTTTTTTTTTTTTTTT....TTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTT",
    "TTTTTTTTTTTTTTTTTTTTTT....TTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTT",
    "TTTTTTTTTTTTTTTTTTTTTT....TTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTT",
    "TTTTTTTTTTTTTTTTTTTTTT....TTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTT",
    "TTTTTTTTTTTTTTTTTTTTTT....TTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTT",
    "TTTTTTTTTTTTTTTTTTTTTT....TTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTT",
)


def read(rows):
    """The marks on a map like WOODS_MAP: {mark: frozenset of (x, y)}."""
    marks = {}
    for y, row in enumerate(rows):
        for x, mark in enumerate(row):
            marks.setdefault(mark, set()).add((x, y))
    return {mark: frozenset(tiles) for mark, tiles in marks.items()}


def one(tiles):
    """The single tile of a mark used once, or None once it has been taken off the map."""
    assert len(tiles) <= 1, tiles
    return next(iter(tiles), None)


FIELD_SIZE = len(WOODS_MAP[0]), len(WOODS_MAP)
_MARKS = read(WOODS_MAP)
WOODS = _MARKS.get("T", frozenset())
TRAIL = _MARKS.get("=", frozenset())
TRAIL_UNDER_TREES = _MARKS.get("-", frozenset())
TRAIL_FENCE = one(_MARKS.get("F", ()))
# Fixed rails beside Hans's movable panel. Face the broken bay from the meadow to its north.
STOCKADE_ORIGIN = (TRAIL_FENCE[0] - 3, 3) if TRAIL_FENCE else None
BROKEN_RAIL = min(((x, y) for x, y in WOODS if x == TRAIL_FENCE[0] - 1 and y > TRAIL_FENCE[1]),
                  default=None) if TRAIL_FENCE else None
WAYSTONE = one(_MARKS.get("S", ()))
TRACK_WEST = _MARKS.get(":", frozenset())
WEST_UNDER_TREES = _MARKS.get(",", frozenset())
WEST_PILLARS = _MARKS.get("P", frozenset())
WEST_GATE = one(_MARKS.get("G", ()))
# Through the gate once it is open, and a step on under the trees; the step after that is the Drovers' Road.
WEST_INSIDE = (WEST_GATE, (WEST_GATE[0] - 1, WEST_GATE[1])) if WEST_GATE else ()
DROVERS_WEST = (WEST_GATE[0] - 2, WEST_GATE[1]) if WEST_GATE else None
BLOCKED = WOODS | WEST_UNDER_TREES | WEST_PILLARS | TRAIL_UNDER_TREES | {tile for tile in (TRAIL_FENCE, WAYSTONE, WEST_GATE) if tile}
# Through the fence once it is open, and a step on under the trees; the step after that goes east.
TRAIL_INSIDE = (TRAIL_FENCE, (TRAIL_FENCE[0] + 1, TRAIL_FENCE[1])) if TRAIL_FENCE else ()
TRAIL_EAST = (TRAIL_FENCE[0] + 2, TRAIL_FENCE[1]) if TRAIL_FENCE else None
