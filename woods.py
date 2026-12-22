"""The woods round the Sunrest fields. Wherever the field ends and the cliffs or the river don't, a
pine wood stands, so the party never walks into a wall it cannot see.

The field's edges are drawn below as text, one character a tile, the whole field (64 x 40) from
its top-left:
    T  woods: pines too thick to pass
    =  the old trail east, a faint track off the road the party can walk
    L  the pine that has come down across it, where the trail meets the trees
    -  the trail on under the trees, past the fallen pine, not walkable while the pine is down
    S  the waystone at the fork, pointing the way to Windehus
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
    "TTT.................................................TTTTTTTTTTTT",
    "TTT.................................................TTTTTTTTTTTT",
    "TTT.................................................TTTTTTTTTTTT",
    "TTT..................................................TTTTTTTTTTT",
    "TTT..................................................TTTTTTTTTTT",
    "TTT...................................................TTTTTTTTTT",
    "TTT...................................................TTTTTTTTTT",
    "TTT....................................................TTTTTTTTT",
    "TTT....................................................TTTTTTTTT",
    "TTT....................................................TTTTTTTTT",
    "TTT....................................................TTTTTTTTT",
    "TT.....................................................TTTTTTTTT",
    "TT....................................................TTTTTTTTTT",
    "TT....................................................TTTTTTTTTT",
    "TT....................................................TTTTTTTTTT",
    "TT...............................======================L--------",
    "TT...............................S.....................TTTTTTTTT",
    "TTT....................................................TTTTTTTTT",
    "TTT....................................................TTTTTTTTT",
    "TTT....................................................TTTTTTTTT",
    "TTT....................................................TTTTTTTTT",
    "TTT....................................................TTTTTTTTT",
    "TTTT...................................................TTTTTTTTT",
    "TTTT..................................................TTTTTTTTTT",
    "TTTT..................................................TTTTTTTTTT",
    "TTTT.................................................TTTTTTTTTTT",
    "TTTT.................................................TTTTTTTTTTT",
    "TTTT................................................TTTTTTTTTTTT",
    "TTTT................................................TTTTTTTTTTTT",
    "TTTT..............................................TTTTTTTTTTTTTT",
    "TTTTT.....................................TTTTTTTTTTTTTTTTTTTTTT",
    "TTTTTTTTTTTTTTTT....TTT......TTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTT",
    "TTTTTTTTTTTTTTTTTTTTTTTTT....TTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTT",
    "TTTTTTTTTTTTTTTTTTTTTTTTT....TTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTT",
    "TTTTTTTTTTTTTTTTTTTTTTTTT....TTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTT",
    "TTTTTTTTTTTTTTTTTTTTTTTTT....TTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTT",
    "TTTTTTTTTTTTTTTTTTTTTTTTT....TTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTT",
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


_MARKS = read(WOODS_MAP)
WOODS = _MARKS.get("T", frozenset())
TRAIL = _MARKS.get("=", frozenset())
TRAIL_UNDER_TREES = _MARKS.get("-", frozenset())
FALLEN_PINE = one(_MARKS.get("L", ()))
WAYSTONE = one(_MARKS.get("S", ()))
BLOCKED = WOODS | TRAIL_UNDER_TREES | {tile for tile in (FALLEN_PINE, WAYSTONE) if tile}
