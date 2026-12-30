"""Paint the East Woods and the Towpath (towpath.py) into assets/towpath/.

    python prepare_towpath.py

    ground.png        the whole region at native size (112 x 22 tiles), opaque: the woods, the bluffs,
                      the towpath, the port, the quay, the lock, the landing, the bed under the water
    water-<f>.png     six frames of the moving water, see-through wherever it isn't water: one deep
                      blue with ripples opening and closing on it as they run west (downriver), foam
                      lapping at the quay and the pier, the weir pouring over its sill, wakes behind
                      the boulders, leaks spurting from the lock gates, the sunk flatboat, the lines
                      the boats are tied up by
    dock-*.png        what stands on the port's boardwalk: crates, casks, a net hung to dry, the crane
    post.png          a mooring post, standing up from the quay
    marker.png        a Selvar river-marker, whole
    marker-cut.png    the same, freshly scored across with pale Veskar cuts
    boundary.png      one of the Hushwood's old boundary stones, where the path goes back under the trees

Seen from above and to the south like the rest of Caldrona, lit from the top left, on the 16 px grid.
The bluffs are the mountain's own cliff (prepare_mountain), a tile taller, and the road and the grass
beside it are the fields' own, so the country carries on; the water is deep and clear blue, so the boats
(prepare_boats.py) stand out on it. The woods are the field's own pines (prepare_town_tiles.pine) with
alders along the path. Nothing solid is drawn on a tile the party can walk. prepare_hushwood.py and others
borrow the woods' painters from here, and WATER with them.
"""
from concurrent.futures import ProcessPoolExecutor
from math import atan2, hypot, pi, sin
from pathlib import Path
import random
import sys

import pygame

import prepare_boats as B
import prepare_mountain as PM
import prepare_town_tiles as T
import prepare_woods as PW
import towpath as M

TILE = 16
COLS, ROWS = M.WIDTH, M.HEIGHT
W, H = COLS * TILE, ROWS * TILE
FRAMES = M.FRAMES
OUT = Path(__file__).resolve().parent / "assets" / "towpath"

# Dark to light.
SLATE = ((28, 32, 42), (40, 46, 58), (54, 62, 76), (70, 80, 94), (90, 100, 114), (114, 124, 136),
         (142, 150, 158), (174, 180, 184))
CLAY = ((52, 36, 32), (72, 48, 38), (94, 62, 46), (116, 78, 56), (136, 96, 70), (158, 118, 88))
MUD = ((46, 40, 34), (62, 54, 44), (80, 70, 56), (100, 88, 68), (122, 106, 82), (144, 126, 98))
SETT = ((40, 42, 48), (56, 60, 66), (74, 78, 84), (94, 98, 102), (116, 118, 120), (142, 142, 140))
STONE = ((38, 40, 46), (54, 58, 64), (72, 76, 82), (92, 96, 100), (114, 116, 118), (138, 138, 136),
         (164, 162, 156))
REED = ((32, 44, 32), (46, 62, 40), (64, 80, 48), (86, 100, 58), (112, 124, 72), (140, 148, 90))
MOSS = ((34, 50, 32), (50, 68, 38), (70, 90, 46), (94, 112, 56))
SOIL = ((24, 22, 20), (34, 30, 26), (46, 40, 32), (60, 52, 40), (76, 66, 50), (94, 82, 60))
LITTER = ((84, 52, 30), (114, 74, 40), (142, 100, 54))
ALDER = ((22, 34, 30), (32, 48, 40), (44, 64, 50), (60, 82, 60), (80, 102, 72), (106, 126, 86))
ALDER_BARK = ((40, 38, 36), (58, 56, 52), (80, 76, 70), (104, 100, 92))
TIMBER = ((34, 24, 20), (52, 36, 26), (74, 52, 36), (98, 70, 48), (124, 92, 62), (150, 116, 80))
IRON = ((26, 26, 30), (46, 46, 52), (72, 72, 78), (104, 104, 110))
WATER = ((10, 20, 32), (14, 30, 46), (20, 42, 60), (28, 56, 76), (40, 74, 94), (62, 100, 118),
         (98, 136, 150), (152, 184, 192), (214, 230, 232))
# The open river: clean and deep, so the boats stand clear of it. (WATER, above, is the woods' own.)
RIVER = ((10, 26, 48), (14, 36, 64), (20, 50, 86), (26, 64, 104), (38, 88, 128), (62, 122, 154),
         (104, 164, 186), (166, 210, 220), (222, 240, 242))
SHADE = (12, 14, 24)
GLYPH = (150, 176, 196)                      # the binding lines on a marker, worn pale blue-grey
CUT = (226, 218, 200)                        # a fresh cut, the stone's pale heart
CUT_SHADOW = (60, 60, 72)
BANK = 7                                     # how far the trees' boughs reach out over the water, px

noise, mix, ramp = T.noise, T.mix, T.ramp


smooth = PW.smooth


def wave(x, seed, amp=1.0):
    return amp * (.55 * sin(x * .37 + seed) + .3 * sin(x * .151 + seed * 2.7) + .15 * sin(x * .83 + seed * .4))


def at(tx, ty):
    """The mark at a tile; past the left edge the woods go on, past the right the bluff."""
    if tx < 0:
        return "T"
    if tx >= COLS:
        return M.at(COLS - 1, ty) if 0 <= ty < ROWS else "T"
    if ty < 0:
        return M.at(tx, 0)
    if ty >= ROWS:
        return M.at(tx, ROWS - 1)
    return M.MAP[ty][tx]


def mark(x, y):
    return at(x // TILE, y // TILE)


def wooded(tx, ty):
    return at(tx, ty) == "T"


# --- the flat ground ------------------------------------------------------------------------------
def bluff_top(x, y):
    """The bluff's top: the mountain's own packed boulders, grass in the hollows."""
    return mix(PM._top_rock(x, y), PM.ROCK[7], .1)


MEADOW = [pygame.image.load(str(OUT.parent / "grassland" / f"meadow{i}.png")) for i in range(4)]
ROAD = T.dirt_texture()[0]                   # the fields' own road
LEAN = (46, 74, 50)                          # what the shade of the bluff does to the fields' gold


def grass(x, y):
    """The fields' own grass, a little cooler down here in the shade of the bluff."""
    tile = MEADOW[int(noise(x // TILE, y // TILE, 50) * 4)]
    return mix(tile.get_at((x % TILE, y % TILE))[:3], LEAN, .24)


def off_road(x, y):
    """How far this pixel lies outside the road, in px (under 0 on it). It runs along the middle of the
    towpath, and opens out where there is somewhere to go: the port, the landing, the keepers' steps."""
    middle = 5 * TILE + 9 + wave(x, 1.0, 2.2)
    off = abs(y + .5 - middle) - 12.5
    steps_ = sorted(tile for tile in M.marks("^") if tile[1] == M.STEPS_FOOT[1])
    for x0, x1, down in ((M.PORT[0] * TILE - 6, M.PORT[1] * TILE + 6, True), (72 * TILE - 4, 79 * TILE + 4, True),
                         (steps_[0][0] * TILE - 2, (steps_[-1][0] + 1) * TILE + 2, False)):
        if (y > middle) == down:
            off = min(off, max(x0 - x, x - x1))
    return off


def towpath(x, y):
    """A road of packed earth between two strips of grass, the bluff's shadow over the far one."""
    off = off_road(x, y) + (noise(x // 2, y // 2, 51) - .5) * 5
    if off < 0:
        colour = ROAD[x % T.TEX, y % T.TEX]
        if off > -2.5:
            colour = mix(colour, ramp(SOIL, 2), .35)                 # its worn edge
    else:
        colour = grass(x, y)
        if off < 1.5:
            colour = mix(colour, ramp(SOIL, 2), .4)
    foot = y - 4 * TILE
    if 0 <= foot < 6 and at(x // TILE, 3) in "bC":
        colour = mix(colour, SHADE, .5 - foot * .08)
    return colour


def woods_path(x, y):
    """Damp dark soil under the trees: leaf litter, mossy roots across it, dapples of light."""
    tone = 2.2 + noise(x // 3, y // 3, 71) * 1.3 + (noise(x, y, 72) - .5) * .6
    root = noise(x // 13, y // 16, 73) > .5 and abs((y % 16) - 8 - 5 * sin(x * .17 + noise(x // 13, 0, 74) * 6)) < 1.0
    if root:
        colour = ramp(MOSS, 1.4 + noise(x, y, 75)) if noise(x // 2, y, 76) > .55 else ramp(TIMBER, 2.4)
    elif noise(x, y, 77) > .87:
        colour = LITTER[int(noise(x, y, 78) * 3)]
    elif noise(x // 9, y // 6, 79) > .93 and noise(x // 2, y // 2, 80) > .2:
        colour = ramp(SOIL, .6)                                  # a damp hollow
    else:
        colour = ramp(SOIL, tone)
    if smooth(x, y, 5, 81) > .74 and noise(x // 2, y // 2, 82) > .3:
        colour = mix(colour, (176, 166, 112), .2)               # sun through the leaves
    return colour


def forest_floor(x, y):
    return ramp(SOIL, .6 + noise(x // 2, y // 2, 85))


def quay(x, y):
    """The quay's edge: big coping stones along the top, then two courses of blocks down to the water,
    moss in a joint or two and a wet line at the foot."""
    v = y % TILE
    if v < 5:
        block, u = (x + 6) // 17, (x + 6) % 17
        if u == 0 or v == 4:
            return ramp(STONE, 1.2)
        return ramp(STONE, 4.5 + noise(block, 0, 91) * .8 + (v == 0) * .9 - (v == 3) * .5 - (u == 16) * .6)
    course, w = (v - 5) // 6, (v - 5) % 6
    shifted = x + course * 7
    block, u = shifted // 14, shifted % 14
    if u == 0 or w == 5:
        return ramp(MOSS, 1.0) if noise(block, course, 92) > .74 else ramp(STONE, .7)
    tone = 2.9 - course * .7 + noise(block, course, 93) * .8 + (w == 0) * .8 - (u == 13) * .5
    colour = ramp(STONE, tone)
    return mix(colour, RIVER[2], .5) if v > 13 else colour


def wall_top(x, y):
    """The lock's long river wall: its coping, and its face down into the river below."""
    return quay(x + 5, y)


# --- the port ---------------------------------------------------------------------------------------
def jetty(x, y):
    """The column of the jetty this pixel is on, as (px from its west side), or None on the boardwalk."""
    if y < 8 * TILE:
        return None
    tx = x // TILE
    while at(tx - 1, y // TILE) == "j":
        tx -= 1
    return x - tx * TILE


WALK_BOARDS = B.cuts(W, (6, 7, 7, 8, 9), 95)
JETTY_BOARDS = B.cuts(H, (5, 5, 6, 6, 7), 97)


def lamplight(x, y):
    """How much of the crystal lamps' light falls here, 0 to 1, stepping down in rings the way it does on rough boards."""
    near = min(hypot(x + .5 - lx, (y + .5 - ly) * 1.25) for lx, ly in M.LAMPS)
    light = max(0.0, 1 - near / 34) + (noise(x // 2, y // 2, 180) - .5) * .12
    return max(0.0, round(light * 5) / 5)


def planking(x, y):
    """Timber decking. Along the quay the boards run out toward the water; on a jetty they lie across it,
    between two long beams."""
    u = jetty(x, y)
    if u is None:
        v = y % TILE
        name, across, wide = WALK_BOARDS[x]
        end = 13 + (noise(name, 1, 95) > .55)                         # no two boards end quite level
        if v > end:
            return ramp(TIMBER, (1.9, 1.0, .1)[min(2, v - end - 1 + (end == 14))])       # the beam under their ends
        if v == end and across < wide:
            return B.shade(B.UMBER, 1.5)
        if across in (wide // 2, wide // 2 + 1) and v in (4, 11) and across < wide:
            return B.IRON[3 if across == wide // 2 else 1]               # a nail, its head catching the light
        colour = B.board(x, y, v, across, wide, name, 95, damp=max(0.0, (v - 9) * .07), worn=.24, tone=3.3)
        # The road comes in over its back edge: earth trodden across the boards, and grass in the gaps.
        earth = 5.2 - v + (smooth(x, 0, 11, 99) - .5) * 5 + (noise(x // 2, v // 2, 100) - .5) * 4
        if earth > 1.6 and across < wide:
            colour = mix(colour, ROAD[x % T.TEX, y % T.TEX], min(.92, .4 + earth * .13))
        elif across >= wide and v < 7 and noise(name, 7, 101) > .45:
            colour = ramp(MOSS, 3.6 - v * .3)
        return colour
    if u in (0, 31):
        return SEAM_EDGE
    beam = u < 4 or u > 27
    if beam:                                                          # the long timbers down either side, bolted over the ends
        k = u - 1 if u < 4 else u - 28
        length = y + (0 if u < 4 else 23)
        if length % 46 == 0:
            return B.SEAM
        colour = B.board(x, y, length, k, 3, 900 + length // 46 + (u > 27) * 7, 97, wood=(B.UMBER, B.RUSSET),
                         damp=.12 + (y > 12 * TILE) * .2, worn=.12, tone=4.1 - (u > 27) * .5)
        return B.IRON[2 if k else 3] if (y % 23 in (7, 8) and k < 2) else colour
    if u in (4, 27):
        return B.SEAM if u == 27 else mix(B.SEAM, B.UMBER[2], .35)
    name, across, wide = JETTY_BOARDS[y]
    which = x // TILE > 33                                            # the second jetty's boards are its own
    if across < wide and u in (6, 25) and across == wide // 2:
        return B.IRON[3]
    middle = 1 - min(1, abs(u - 15.5) / 9)                             # where everybody walks
    damp = max(0.0, .36 - middle * .4) + max(0.0, (y - 11 * TILE) / (3 * TILE)) * .35
    return B.board(x, y, u + which * 11, across, wide, name + which * 50, 97, damp=damp, worn=.12 + .32 * middle, tone=3.15 + .35 * middle)


SEAM_EDGE = (50, 37, 32)
RIM = (56, 44, 36)                       # round the piles: the dark of their own wood


def _pile(g, x0, top, tall, dry):
    """A round timber driven into the riverbed, its cut head showing, rope round its neck."""
    rows = (".iiiiii.", "iKLLKkki", "iLKkkkmi", "ikkkkmmi", "iimmmmii")
    copper = {"i": RIM, "K": B.COPPER[5], "L": B.COPPER[4], "k": B.COPPER[3], "m": B.COPPER[2]}
    green = noise(x0, top, 246) > .5
    for v in range(tall + 5):
        for u in range(8):
            if v < 5:
                colour = copper.get(rows[v][u])
                if colour and rows[v][u] != "i" and u + v + noise(x0, u, 247) * 3 > (6.5 if green else 8.5):      # gone green on its shaded side
                    colour = mix(colour, B.VERDIGRIS[3], .6)
            elif u in (1, 6):
                colour = RIM if u == 1 else mix(RIM, B.INK, .35)
            elif 1 < u < 6:
                colour = B.board(x0 + u, top + v, v, 1, 9, x0 + top, 245, wood=(B.UMBER, B.HONEY), damp=max(0.0, (v - 6) * .16),
                                 tone=4.4 - (u - 2) * .75 - (v > tall) * 1.0)
                if 5 <= v <= 7:
                    colour = B.ROPE[(3 if u < 4 else 2) if (u + v) % 3 else 0]
            else:
                colour = None
            if colour:
                x, y = x0 + u, top + v
                g.set_at((x, y), colour)
                if mark(x, y) in M.WET:
                    dry.add((x, y))


def _steam_main(g, dry):
    """The copper pipe slung under the boardwalk's edge, from the crane's boiler along to the jetties, hung on brass."""
    for x in range(M.PORT[0] * TILE + 10, M.PORT[1] * TILE):
        if mark(x, 8 * TILE + 1) == "j":
            continue
        joint = x % 24
        for v in range(4):
            y = 8 * TILE + v
            if joint in (0, 1, 2):
                colour = (B.BRASS[5 - joint], B.BRASS[4 - joint], B.BRASS[3 - joint], B.BRASS[0])[v]
            else:
                colour = (B.shade(B.COPPER, 4.4), B.shade(B.COPPER, 3.1), B.shade(B.COPPER, 1.5), B.shade(B.COPPER, .5))[v]
                if v < 3 and B.smooth(x, v, 7, 248) + (noise(x // 2, v, 249) - .5) * .4 > .62:
                    colour = mix(colour, B.VERDIGRIS[3 - v], .7)
            g.set_at((x, y), colour)
            dry.add((x, y))


def port(g, dry):
    """What holds the port up: the piles along the boardwalk's edge and down both sides of each jetty."""
    ends = {}
    for tx, ty in M.marks("j"):
        if ty > 7:
            ends[tx] = max(ends.get(tx, 0), ty)
    for tx in range(*M.PORT):                                     # under the edge of the boardwalk
        if tx in ends:
            continue
        for u in range(3, 8):
            for v in range(5):
                x, y = tx * TILE + u, 8 * TILE + v
                g.set_at((x, y), RIM if u in (3, 7) else B.shade(B.DAMP, 2.4 - v * .25 - (u - 4) * .5))
                dry.add((x, y))
    _steam_main(g, dry)
    for tx, end in ends.items():
        west = tx - 1 not in ends
        foot = (end + 1) * TILE
        for u in range(TILE):                                     # the jetty's end, seen dropping to the water
            for v in range(4):
                x, y = tx * TILE + u, foot + v
                g.set_at((x, y), ramp(TIMBER, (2.6, 1.8, 1.2, .1)[v]))
                dry.add((x, y))
        for ty in range(9, end + 1, 2):
            _pile(g, tx * TILE - 4 if west else (tx + 1) * TILE - 4, ty * TILE - 3, 7, dry)
        _pile(g, tx * TILE - 4 if west else (tx + 1) * TILE - 4, foot - 4, 9, dry)


def mud_bank(x, y):
    """A natural bank: the grass gives out, wet mud slopes to the water, and reeds stand in it in clumps."""
    v = y % TILE
    clump, u = x // 9, x % 9
    if noise(clump, y // TILE, 101) > .3:
        tall = 5 + int(noise(x, y // TILE, 102) * 9)
        if u in (1, 3, 5, 7) and v >= 15 - tall:
            return ramp(REED, 4.6 - (v - 15 + tall) * .22 if v > 16 - tall else 5)
        if u in (2, 4, 6, 8) and v >= 17 - int(5 + noise(x - 1, y // TILE, 102) * 9):
            return REED[0]
    edge = 5 + wave(x, 3.0, 1.6)
    if v < edge:
        return grass(x, y)
    return ramp(MUD, 1.0 if v < edge + 1 else 2.6 - (v - edge) * .14 + (noise(x // 3, y // 2, 103) > .8) * .6)


def _slabs(row):
    """Where the slabs of one row of the landing start, in px from its west edge: uneven widths."""
    edges, x = [], -int(noise(row, 0, 110) * 12)
    while x < 7 * TILE:
        edges.append(x)
        x += 11 + int(noise(row, len(edges), 111) * 11)
    return edges


SLABS = {row: _slabs(row) for row in range(12)}


def pier(x, y):
    """The landing's top: big worn flags of uneven width, moss in a few of the joints."""
    row = (y - 7 * TILE) // 10
    u = x - 72 * TILE
    edges = SLABS[row]
    start = max(e for e in edges if e <= u)
    slab = edges.index(start)
    jx, jy = u - start, (y - 7 * TILE) % 10
    nxt = next((e for e in edges if e > u), 7 * TILE)
    if jx == 0 or jy == 9:
        return ramp(MOSS, 1.3) if noise(slab, row, 112) > .6 else ramp(STONE, 1.6)
    tone = 3.5 + noise(slab, row, 113) * 1.2 + (jx == 1) * .7 + (jy == 0) * .6 - (u == nxt - 1) * .5
    tone += (smooth(x, y, 4, 114) - .5) * .7
    if smooth(x, y, 6, 115) > .78:
        tone -= .9                                               # worn hollows where feet went
    return ramp(STONE, tone)


def pier_edge(x, y):
    """The landing's kerb: long coping stones round its sides and its end, a lip of shade inside."""
    tx, ty = x // TILE, y // TILE
    u, v = x % TILE, y % TILE
    if ty == 13:                                                 # its end, seen dropping to the water
        if v >= 6:
            return quay(x, y - 1)
        return ramp(STONE, 1.2) if v == 5 or x % 19 == 0 else ramp(STONE, 4.9 + noise(x // 19, 0, 122) * .7 + (v == 0) * .8)
    west = tx == 72
    across = u if west else 15 - u                               # px in from the water
    stone, along = (y + (0 if west else 9)) // 19, (y + (0 if west else 9)) % 19
    if across == 15:
        return ramp(STONE, .9)
    if along == 18:
        return ramp(STONE, 1.2)
    tone = 4.4 + noise(stone, tx, 122) * .7 + (along == 0) * .7 - (along == 17) * .5
    if across == 0:
        tone += .9 if west else -2.2
    elif across == 14:
        tone -= .7 if west else -.6
    return ramp(STONE, tone)


def far_bank(x, y):
    """The far side: reeds at the water, a strip of grass, then the dark of the trees there."""
    v = y - 20 * TILE
    if v < 6:
        if noise(x, 0, 131) > .4 and v < 7 - noise(x, 1, 131) * 5:
            return ramp(REED, 1.6 + (v < 3) * 1.4 + noise(x, y // 2, 132))
        return ramp(MUD, 1.2 + v * .3)
    crown = v - 14 - 4 * (1 - abs((x % 13) - 6.5) / 6.5) - noise(x // 13, 0, 134) * 4
    if crown < 0:
        return mix(grass(x, y), SHADE, max(0, .34 + crown * .08))
    return ramp(PW.DEEP, 2.4 - crown * .07 + PW.needles(x, y) * .5 + (crown < 2) * 1.2)


def riverbed(x, y):
    return RIVER[1]


def ground_pixel(x, y):
    m = mark(x, y)
    if m in "~wsvLGS":
        return riverbed(x, y)
    if m in "jc":
        colour = B.dusty(planking(x, y))
        light = lamplight(x, y) if m == "j" else 0
        return mix(colour, tuple(min(255, c + 70) for c in mix(colour, B.GLASS[3], .3)), light * .34) if light else colour
    if m in "TY":
        return forest_floor(x, y)
    if m in ",<=>":
        # Out from under the trees the woods' dirt turns into the towpath's stone and mud, and back
        # again where the path goes in under the Hushwood's trees.
        t = max(0.0, min(1.0, (x / TILE - (M.WOODS_END - 5)) / 8 + (smooth(x, y, 6, 57) - .5) * .5,
                         (M.WOODS_START + 2 - x / TILE) / 5 + (smooth(x, y, 6, 58) - .5) * .5))
        return towpath(x, y) if t > .2 + noise(x // 2, y // 2, 59) * .6 else woods_path(x, y)
    if m in "qPMX":
        return quay(x, y)
    if m == "k":
        return mud_bank(x, y)
    if m == "W":
        return wall_top(x, y)
    if m in "Fh":
        return pier(x, y)
    if m in "eo":
        return pier_edge(x, y)
    if m == "r":
        return far_bank(x, y)
    if m == "f":
        return riverbed(x, y) if y // TILE == 19 else far_bank(x, y)
    return bluff_top(x, y)                                       # B; and b, C, ^ and u, drawn over below


def paint_flat():
    buf = bytearray(W * H * 4)
    for y in range(H):
        for x in range(W):
            r, g, b = ground_pixel(x, y)[:3]
            i = (y * W + x) * 4
            buf[i:i + 4] = bytes((r, g, b, 255))
    return pygame.image.frombuffer(bytes(buf), (W, H), "RGBA").copy()


# --- the bluffs -----------------------------------------------------------------------------------
def paint_bluffs(g):
    """The bluff's face over every b tile, the headland's top and face, and the two ways up it."""
    for tx in range(COLS):
        for ty in range(ROWS):
            m = at(tx, ty)
            if m not in "bC^u":
                continue
            # The face runs down the last FACE rows of rock in this column above open ground.
            run_end = ty
            while run_end + 1 < ROWS and at(tx, run_end + 1) in "bC^u":
                run_end += 1
            run_start = ty
            while run_start > 0 and at(tx, run_start - 1) in "bCB^u":
                run_start -= 1
            face_rows = 2 if m == "C" else 3
            face_top = max(run_start, run_end - face_rows + 1)
            for v in range(TILE):
                for u in range(TILE):
                    x, y = tx * TILE + u, ty * TILE + v
                    top_px = PM.lip(x, face_top * TILE)
                    if y >= top_px:                                  # the mountain's own cliff, a tile taller
                        colour = PM.face_colour(x, y, face_top * TILE, (run_end + 1) * TILE)
                        if not at(tx - 1, ty) in "bC^uBT" and u < 2:
                            colour = mix(colour, PM.ROCK[6], .45)    # lit on its west end
                    elif y >= top_px - 1:
                        colour = ramp(PM.ROCK, 5.4)                  # the lit lip
                    else:
                        colour = bluff_top(x, y)
                    g.set_at((x, y), colour)
    fenns_steps(g)
    keepers_steps(lambda x, y, colour: g.set_at((x, y), colour) if 0 <= y else None)


# The keepers' pale limestone, the same stone as the tomb inside (prepare_tomb.LIME).
KEEP = ((16, 16, 23), (37, 37, 47), (67, 66, 78), (107, 104, 114), (139, 134, 141), (171, 165, 167),
        (201, 193, 190), (226, 217, 207))
DEEP = ((6, 6, 10), (12, 14, 22), (20, 30, 48), (36, 64, 104), (80, 140, 196))


def keepers_steps(put):
    """The keepers' steps, up from the road through a cut in the bluff to the ledge over it: broad treads of their own pale
    stone, worn hollow, the raw slate coming in over their ends; down in the shade of the cut at the foot and out in the light
    by the top. put(x, y, colour) puts a pixel where whoever is painting has room for it: the lower steps are in the ground
    here, and the rest of them in prepare_tomb_front.py's picture of what is above."""
    tiles = [tile for tile in M.marks("^") if tile[1] >= -2]
    x0, x1 = min(x for x, _ in tiles) * TILE, (max(x for x, _ in tiles) + 1) * TILE
    top, foot = min(y for _, y in tiles) * TILE, (max(y for _, y in tiles) + 1) * TILE
    for y in range(top, foot):
        step, v = divmod(foot - 1 - y, 8)                           # v counts up from the foot of each step: its riser, then its tread
        deep = (y - top) / (foot - top)                             # how far down in the cut
        for x in range(x0, x1):
            west, east = x - x0 - 2.2 - wave(y, 6.1, 1.6) - noise(y // 5, 1, 184) * 1.6, x1 - 1 - x - 1.6 - wave(y, 2.6, 1.6) - noise(y // 5, 2, 184) * 1.6
            if min(west, east) < 0:                                 # the sides of the cut
                tone = (1.5 if west < 0 else 5.0 - deep * 1.2) + (noise(x, y // 3, 190) - .5) * 1.2
                colour = ramp(PM.ROCK, tone)
                if noise(x // 2, y // 3, 188) > .72:
                    colour = ramp(MOSS, 1.2 + noise(x, y, 189) * 1.8)
                put(x, y, colour)
                continue
            wear = 1 - min(1, abs(x + .5 - (x0 + x1) / 2) / 13)
            stone = (x - x0 + (step % 2) * 9 + int(noise(step, 5, 182) * 7)) // 17, step        # each is two or three stones long
            joint = (x - x0 + (step % 2) * 9 + int(noise(step, 5, 182) * 7)) % 17 == 0
            if v < 3:
                tone = (2.5, 3.0, 3.4)[v] - (joint and v > 0) * .8
            else:
                tone = (4.5, 4.6, 4.7, 5.0, 5.8)[v - 3] + wear * (.45 if v < 7 else -.5) - joint * .9
            tone += (noise(*stone, 183) - .5) * .9 + (noise(x // 2, y, 186) - .5) * .35
            if noise(x // 7, step, 187) > .9 and v in (6, 7):
                tone -= 1.6                                         # a chipped edge
            shade_ = .30 * deep + max(0.0, .42 - west * .036) * (.4 + .6 * deep)      # the west wall's shadow lies along them
            colour = mix(mix(ramp(KEEP, tone), PM.ROCK[4], .16), SHADE, min(.62, shade_))
            if min(west, east) < 3.5 and noise(x // 2, y // 2, 188) > .74 and v < 6:
                colour = mix(colour, ramp(MOSS, 1.5 + noise(x, y, 189) * 1.5), .75)
            put(x, y, colour)


def fenns_steps(g):
    """Fenn's own way up the bluff, behind his bench: rough steps hacked out of the slate, a groove worn in either side of them by a
    cart's wheels."""
    x0, foot = min(x for x, _ in M.marks("u")) * TILE, 4 * TILE
    for y in range(0, foot):
        step, v = divmod(foot - 1 - y, 7)
        for x in range(x0, x0 + TILE):
            west, east = x - x0 - 1.4 - noise(y // 4, 1, 191) * 1.8, x0 + 15 - x - 1.0 - noise(y // 4, 2, 191) * 1.8
            if min(west, east) < 0:
                tone = (1.4 if west < 0 else 4.9) + (noise(x, y // 3, 192) - .5) * 1.2
                g.set_at((x, y), ramp(MOSS, 1.5 + noise(x, y, 193) * 1.5) if noise(x // 2, y // 3, 194) > .8 else ramp(PM.ROCK, tone))
                continue
            chipped = int(noise(x // 5, step, 195) * 2.2)
            tone = (2.0, 2.6)[v] if v < 2 else 6.0 if v == 6 - chipped else 4.9 if v < 6 - chipped else 2.3
            tone += (noise(x // 4, step, 196) - .5) * .8 - (x - x0 in (4, 11)) * 1.0
            g.set_at((x, y), mix(ramp(PM.ROCK, tone), SHADE, max(0.0, .3 - west * .04) + .12 * y / foot))


# --- the woods ------------------------------------------------------------------------------------
def woods_depth():
    far = {}
    from collections import deque
    queue = deque()
    for ty in range(ROWS):
        for tx in range(COLS):
            if wooded(tx, ty):
                if any(not wooded(tx + dx, ty + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                       if 0 <= tx + dx < COLS and 0 <= ty + dy < ROWS):
                    far[tx, ty] = 1
                    queue.append((tx, ty))
                else:
                    far[tx, ty] = 99
    while queue:
        tx, ty = queue.popleft()
        for t in ((tx + 1, ty), (tx - 1, ty), (tx, ty + 1), (tx, ty - 1)):
            if t in far and far[t] > far[tx, ty] + 1:
                far[t] = far[tx, ty] + 1
                queue.append(t)
    return far


def overhang(tx, ty):
    """The sides of a water tile with trees beside them: their boughs reach out over it."""
    if at(tx, ty) not in "~":
        return ()
    return tuple((dx, dy) for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)) if wooded(tx + dx, ty + dy))


def tree_ground():
    """Every pixel a tree may cover: the woods, and the edge of the water just beside them."""
    ok = bytearray(W * H)
    for ty in range(ROWS):
        for tx in range(COLS):
            sides = overhang(tx, ty)
            if not (wooded(tx, ty) or sides):
                continue
            for v in range(TILE):
                for u in range(TILE):
                    if not wooded(tx, ty):
                        reach = {(-1, 0): u, (1, 0): TILE - 1 - u, (0, -1): v, (0, 1): TILE - 1 - v}
                        if min(reach[s] for s in sides) >= BANK:
                            continue
                    ok[(ty * TILE + v) * W + tx * TILE + u] = 1
    return ok


def roof(g, far, dry):
    """A roof of needles over every wood tile, open at its edges into crowns and skirts; boughs over
    the water's edge where the river runs out under the trees."""
    for ty in range(ROWS):
        for tx in range(COLS):
            sides = overhang(tx, ty)
            if not (wooded(tx, ty) or sides):
                continue
            here = wooded(tx, ty)
            open_up = not wooded(tx, ty - 1) and ty > 0
            open_down = not wooded(tx, ty + 1) and ty < ROWS - 1
            open_left = not wooded(tx - 1, ty)
            open_right = not wooded(tx + 1, ty)
            for v in range(TILE):
                for u in range(TILE):
                    x, y = tx * TILE + u, ty * TILE + v
                    if here:
                        if open_up and v < 5 + wave(x, 1.3, 2.4) + noise(x, ty, 11) * 1.5:
                            continue
                        if open_down and v > 10 + wave(x, 2.1, 1.2) + noise(x // 2, ty, 12) * 2:
                            continue
                        teeth = 3 + wave(y, tx * .7, 2.2) + noise(tx, y // 2, 13) * 1.5
                        if open_left and u < teeth or open_right and u > TILE - 1 - teeth:
                            continue
                    else:
                        reach = {(-1, 0): u, (1, 0): TILE - 1 - u, (0, -1): v, (0, 1): TILE - 1 - v}
                        edge = min(reach[s] for s in sides)
                        boughs = BANK - 2 + wave(x + y, 3.3, 1.5) + noise(x // 2, y // 2, 14) * 2
                        if edge >= boughs:
                            if edge < boughs + 3:
                                g.set_at((x, y), ramp(MUD, 1.6 + (edge - boughs) * .5 + noise(x, y, 15) * .6))
                                dry.add((x, y))                  # a strip of muddy shore
                            continue
                        dry.add((x, y))
                    tone = PW.needles(x, y)
                    if here and open_up and v < 8:
                        tone += 1.0
                    if here and open_left and u < 6:
                        tone += .8
                    if here and (open_right and u > 9 or open_down and v > 7):
                        tone -= .6
                    tone -= min(1.2, max(0, far.get((tx, ty), 1) - 2) * .28)
                    g.set_at((x, y), PW.undergrowth(x, y, tone))


def alder(seed):
    """An alder: a slim grey trunk under a round, loose crown of leaf clusters, lit on its upper
    left, darker underneath, its edge broken into leaves."""
    rng = random.Random(seed * 31 + 5)
    w, h = 30, 40
    s = T.surface(w, h)
    cx, ground = 15.0, h - 3
    T.ground_shadow(s, cx + 5, ground + .5, 9, 2)
    for y in range(ground - 16, ground + 1):
        lean = (ground - y) * rng.uniform(-.08, .08)
        for i, tone in enumerate((3.2, 2.2, 1.2)):
            T.put(s, round(cx - 1 + i + lean), y, ramp(ALDER_BARK, tone - (noise(i, y, seed) > .8)))
    for x, tone in ((12, 2), (13, 3), (17, 1), (18, 0)):
        T.put(s, x, ground, ramp(ALDER_BARK, tone))
    blobs = []
    for _ in range(11):
        a = rng.uniform(0, 2 * pi)
        r = rng.uniform(0, 1) ** .6
        blobs.append((cx + r * 9.5 * sin(a), 14 + r * 8 * -abs(sin(a + 1)) + rng.uniform(-2, 4),
                      rng.uniform(3.6, 5.6)))
    blobs.sort(key=lambda b: b[1])
    for bx, by, br in blobs:
        for y in range(int(by - br) - 1, int(by + br) + 2):
            for x in range(int(bx - br) - 1, int(bx + br) + 2):
                d = hypot(x + .5 - bx, (y + .5 - by) * 1.1)
                ragged = (noise(x, y, seed + 7) - .5) * 1.3
                if d > br + ragged:
                    continue
                light = ((bx - x) * .6 + (by - y)) / br
                tone = 2.4 + light * 1.4 - (y - 6) / 22 * 1.4 + (noise(x // 2, y // 2, seed + 9) - .5) * .8
                if d > br - 1.2 and light > .3:
                    tone += .6
                T.put(s, x, y, ramp(ALDER, tone))
    T.soft_outline(s, lit_mix=.35)
    return s


def place_trees(pool, alders, ground):
    """Pines through the woods and alders along the path, each wholly over ground it may stand on:
    [(foot px, left px, picture)], back to front."""
    rng = random.Random(911)
    placed = []

    def outline(tree):
        w, h = tree.get_size()
        filled = lambda x, y: 0 <= x < w and 0 <= y < h and tree.get_at((x, y))[3] > 0
        return [(x, y) for y in range(h) for x in range(w) if filled(x, y)
                and not all(filled(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))]

    lines = {id(t): outline(t) for t in alders}
    for key, (tree, edge) in pool.items():
        lines[id(tree)] = edge

    def fits(px, foot_px, tree):
        top = foot_px - tree.get_height()
        for x, y in lines[id(tree)]:
            x, y = px + x, top + y
            if 0 <= x < W and y < H and (y >= 0 and not ground[y * W + x]):
                return False
        return True

    def by_path(left, foot):
        return any(at(left + c, foot - r) in ",=k" for c in (-1, 0, 1, 2) for r in range(-1, 3))

    for foot in range(0, ROWS + 3):
        used = set()
        order = [left for left in range(-1, COLS + 1) if by_path(left, foot)]
        order += list(range(-1 + foot % 2, COLS + 1, 2))
        for left in order:
            if left in used or left - 1 in used or left + 1 in used or rng.random() < .12:
                continue
            nudges = [(rng.randint(-4, 4), -rng.choice((0, 0, 2, 3, 5))) for _ in range(3)] + [(0, 0)]
            options = []
            if by_path(left, foot) and rng.random() < .6:
                options += [alders[rng.randrange(len(alders))] for _ in range(2)]
            name = ("deep", "deep", "fir", "deep", "moss")[(left * 7 + foot * 3 + rng.randrange(5)) % 5]
            options += [pool[(tiers, name, rng.randrange(3))][0]
                        for tiers in sorted((3, 4, 5), key=lambda t: rng.random() + (t == 4) * .5, reverse=True)]
            done = False
            for tree in options:
                for dx, dy in nudges:
                    px, foot_px = left * TILE + dx, (foot + 1) * TILE + dy
                    if fits(px, foot_px, tree):
                        placed.append((foot_px, px, tree))
                        used.add(left)
                        done = True
                        break
                if done:
                    break
    return sorted(placed, key=lambda p: (p[0], p[1]))


def planted():
    """Every tree on the map, back to front."""
    return place_trees(PW.pine_pool(), [alder(seed) for seed in range(5)], tree_ground())


def draw_trees(g, far, placed, dry):
    for foot_px, px, tree in placed:
        tree = tree.copy()
        col, row = (px + TILE) // TILE, (foot_px - 1) // TILE
        inside = far.get((max(0, min(COLS - 1, col)), max(0, min(ROWS - 1, row))), 1)
        shade = 1.0 - min(.45, max(0, inside - 1) * .12)
        if shade < 1:
            level = round(255 * shade)
            tree.fill((level, level, level), special_flags=pygame.BLEND_RGB_MULT)
        top = foot_px - tree.get_height()
        g.blit(tree, (px, top))
        for y in range(tree.get_height()):
            for x in range(tree.get_width()):
                if tree.get_at((x, y))[3] and 0 <= px + x < W and 0 <= top + y < H \
                        and mark(px + x, top + y) in M.WET:
                    dry.add((px + x, top + y))


def woods_shade(g):
    """The trees' shade over the woods path: deep under their edges, broken by dapples."""
    for ty in range(ROWS):
        for tx in (*range(M.WOODS_END + 3), *range(M.WOODS_START - 3, COLS)):
            if at(tx, ty) not in ",=>":
                continue
            for v in range(TILE):
                for u in range(TILE):
                    x, y = tx * TILE + u, ty * TILE + v
                    near = min([abs(v - (-1 if dy < 0 else TILE)) for dy in (-1, 1) if wooded(tx, ty + dy)]
                               + [abs(u - (-1 if dx < 0 else TILE)) for dx in (-1, 1) if wooded(tx + dx, ty)]
                               + [TILE])
                    under = max(0.0, min(1.0, (M.WOODS_END - x / TILE) / 5, (x / TILE - M.WOODS_START) / 4 + .4))
                    dark = .34 * under + max(0, 5 - near) * .07
                    if smooth(x, y, 5, 81) > .74:
                        dark *= .5
                    if dark > 0:
                        g.set_at((x, y), mix(g.get_at((x, y))[:3], SHADE, min(.7, dark)))


# --- things set in the ground -----------------------------------------------------------------------
def boulder_shape(tx, ty):
    """A boulder in the river: (centre x, centre y, rx, ry) in px."""
    j = noise(tx, ty, 161)
    return tx * TILE + 7.5 + (j - .5) * 3, ty * TILE + 8 + (noise(tx, ty, 162) - .5) * 2, 6.0 + j * 1.6, 4.6 + j


def boulders(g, dry):
    for tx, ty in M.marks("s"):
        cx, cy, rx, ry = boulder_shape(tx, ty)
        for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
            for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
                u, v = (x + .5 - cx) / rx, (y + .5 - cy) / ry
                d = hypot(u, v) + .08 * sin(5 * u + 3 * v + tx)
                if d > 1:
                    continue
                tone = 3.4 - 1.5 * u - 1.9 * v + (noise(x, y, 163) - .5) * 1.0
                colour = ramp(SLATE, tone)
                if v > .45:
                    colour = mix(colour, RIVER[2], .45)                  # wet below
                if v < -.2 and noise(x // 2, y // 2, 164) > .6:
                    colour = ramp(MOSS, tone - 1.2)
                g.set_at((x, y), colour)
                dry.add((x, y))


def lock(g, dry):
    """The lock: the chamber's near wall dropping deeper to its low water, a timber gate at each end
    with its walkway and rail, and the balance beams laid along the quay."""
    for tx, ty in M.marks("L") | M.marks("G"):
        if ty != 8:
            continue
        for v in range(5):
            for u in range(TILE):
                x, y = tx * TILE + u, ty * TILE + v
                stone = ramp(STONE, 1.8 - v * .2 + noise((x + 2) // 9, 3, 171) * .7)
                g.set_at((x, y), mix(stone, ramp(MOSS, 1), .35 + v * .08))   # the chamber's wall, deeper
                dry.add((x, y))
    for tx, ty in M.marks("G"):
        for v in range(TILE):
            for u in range(3, 13):
                x, y = tx * TILE + u, ty * TILE + v
                if ty == 8 and v < 2:
                    continue
                if u in (3, 12):
                    colour = RIM
                elif (v + (ty - 8) * TILE) % 26 in (6, 7):                   # iron straps, bolted through
                    colour = B.shade(B.IRON, 3.4 - (u - 4) * .22 - ((v + (ty - 8) * TILE) % 26 == 7) * 1.2 + (u in (5, 10)) * .9)
                else:                                                        # the walkway's boards
                    colour = B.board(x, y, v + (ty - 8) * TILE, (u - 4) % 4, 3, 400 + (u - 4) // 4 + tx, 172, damp=.2, worn=.2, tone=3.6 - (u > 7) * .7)
                g.set_at((x, y), colour)
                dry.add((x, y))
    for (x0, x1) in ((43, 46), (52, 55)):                             # the balance beams on the quay
        for x in range(x0 * TILE + 2, x1 * TILE - 2):
            end = x - x0 * TILE - 2 < 3 or x1 * TILE - 2 - x <= 3            # shod in brass
            for i, tone in enumerate((4.6, 3.5, 2.2, 1.0)):
                g.set_at((x, 7 * TILE + 1 + i), B.shade(B.BRASS, tone) if end else
                         B.board(x, 7 * TILE + i, x, 1, 9, x0, 173, worn=.2, tone=tone))
            g.set_at((x, 7 * TILE + 5), SHADE)


def steps(g, dry):
    """Steps down off the end of the landing to the water, where a ferry once drew up."""
    for tx, ty in M.marks("S"):
        for v in range(TILE):
            for u in range(TILE):
                x, y = tx * TILE + u, ty * TILE + v
                step = v // 4
                tone = 4.6 - step * .7 - (v % 4 == 3) * 1.3 + (v % 4 == 0) * .6 + (noise(x // 4, step, 175) - .5) * .5
                if u in (0, 15):
                    tone -= 1.0
                g.set_at((x, y), ramp(STONE, tone))
                if v < 12:
                    dry.add((x, y))


def bollards(g):
    """Squat iron bollards on the landing's kerb, a turn of rope round each."""
    shape = ("...iiiiii..", "..iLllmmdi.", "..iillmdii.", "...iLlmdi..", "...rRrRrR..", "...RrRrRr..", "...iLlmdi..", "..iLllmmdi.",
             "..iiiiiiii.")
    inks = {"i": B.mix(B.IRON[1], B.DUSK, .5), "L": B.IRON[4], "l": B.IRON[3], "m": B.IRON[2], "d": B.IRON[1], "R": B.ROPE[2], "r": B.ROPE[1]}
    for tx, ty in M.marks("o"):
        x0, y0 = tx * TILE + 2, ty * TILE + 3
        for u in range(3, 13):
            for v in (9, 10):
                x, y = x0 + u, y0 + v
                g.set_at((x, y), mix(g.get_at((x, y))[:3], SHADE, .4))
        B.picture(g, x0, y0, shape, inks)


def far_landing(g, dry):
    """The old landing on the far bank, the ferry's other end: the stump of its pier at the water,
    its top course broken and fallen in, and worn steps up into the reeds."""
    tiles = sorted(M.marks("f"))
    x0, x1 = min(t[0] for t in tiles) * TILE + 6, (max(t[0] for t in tiles) + 1) * TILE - 6
    top = 19 * TILE + 6
    for y in range(top - 4, 21 * TILE):
        for x in range(x0, x1):
            course = (y - top) // 5
            block = (x + course * 7) // 13
            if y < top and noise(block, 9, 182) < .55:
                continue                                          # what is left of its top course
            joint = (y - top) % 5 == 4 or (x + course * 7) % 13 == 0
            tone = 3.4 + noise(block, course, 183) * 1.1 - joint * 1.3 + ((y - top) % 5 == 0) * .7
            if y >= 20 * TILE:
                tone -= (y - 20 * TILE) * .09                     # the steps up the bank, worn
            elif y >= top + 7:
                tone -= 1.2                                       # its face, wet, toward the water
            colour = ramp(STONE, tone)
            if top <= y < 20 * TILE and noise(x // 3, y // 3, 184) > .72:
                colour = mix(colour, ramp(MOSS, 1.4), .5)
            g.set_at((x, y), colour)
            if mark(x, y) in M.WET:
                dry.add((x, y))
    rng = random.Random(5)
    for _ in range(3):                                            # and the blocks that fell, half under
        bx, by = rng.uniform(x0 - 10, x1 + 10), rng.uniform(18 * TILE + 8, 19 * TILE + 2)
        for y in range(int(by) - 2, int(by) + 3):
            for x in range(int(bx) - 3, int(bx) + 4):
                if mark(x, y) in M.WET and not (x0 <= x < x1):
                    g.set_at((x, y), ramp(STONE, 3.6 - (y - by) * .6 + (x < bx) * .4))
                    dry.add((x, y))


def shadows(g):
    """Shade on the path under the bluff is in its face; here, the posts' and markers' bases."""
    for tx, ty in M.POSTS + (M.MARKER, M.CUT_MARKER):
        for v in range(2):
            for u in range(3, 13):
                x, y = tx * TILE + u + 2, ty * TILE + 13 + v
                g.set_at((x, y), mix(g.get_at((x, y))[:3], SHADE, .35))


def paint_ground():
    pygame.init()
    g = paint_flat()
    dry = set()
    paint_bluffs(g)
    far = woods_depth()
    roof(g, far, dry)
    draw_trees(g, far, planted(), dry)
    woods_shade(g)
    boulders(g, dry)
    lock(g, dry)
    steps(g, dry)
    bollards(g)
    far_landing(g, dry)
    port(g, dry)
    shadows(g)
    standing = {(x, y) for x, y in dry if mark(x, y) in "sf"}
    return g, dry, standing


# --- the water --------------------------------------------------------------------------------------
def water_mask(dry):
    """Every pixel the water frames paint: the wet tiles, less what stands in or over them."""
    mask = bytearray(W * H)
    for ty in range(ROWS):
        for tx in range(COLS):
            if at(tx, ty) in M.WET and not (at(tx, ty) == "f" and at(tx, ty + 1) != "f"):
                for v in range(TILE):
                    for u in range(TILE):
                        x, y = tx * TILE + u, ty * TILE + v
                        if (x, y) not in dry:
                            mask[y * W + x] = 1
    return mask


def reaches(mask, standing):
    """For each wet pixel: how far open water runs above it, below it, and east of it, capped. What
    stands in the water (boulders, the far landing's stones) doesn't count as a bank."""
    open_ = bytearray(mask)
    for x, y in standing:
        open_[y * W + x] = 1
    up = [0] * (W * H)
    down = [0] * (W * H)
    for x in range(W):
        run = 0
        for y in range(H):
            run = run + 1 if open_[y * W + x] else 0
            up[y * W + x] = min(run, 64)
        run = 0
        for y in range(H - 1, -1, -1):
            run = run + 1 if open_[y * W + x] else 0
            down[y * W + x] = min(run, 64)
    side = [0] * (W * H)
    for y in range(H):
        run = 0
        for x in range(W - 1, -1, -1):
            run = run + 1 if open_[y * W + x] else 0
            side[y * W + x] = min(run, 32)
    return up, down, side


def weir_x(y):
    """Where the weir's sill crosses this row, in px."""
    a = (11 * TILE, 50 * TILE + 10)
    b = (20 * TILE, 48 * TILE + 6)
    return a[1] + (b[1] - a[1]) * (y - a[0]) / (b[0] - a[0])


def current(x, y, f, fast):
    """0, or how bright a line of the current is here: long pale lines running west, a few to a
    band of water, each its own length, faster mid-river."""
    lane = y // 5
    if (y - lane * 5) != int(noise(lane, 0, 220) * 5):
        return 0
    if noise(lane, 1, 221) < (.25 if fast else .45):
        return 0
    speed, period = (8, 96) if fast else (4, 48)
    u = (x + speed * f) % period
    start = noise(lane, 2, 222) * period
    length = 6 + noise(lane, 3, 223) * (22 if fast else 12)
    along = (u - start) % period
    if along >= length:
        return 0
    return 2 if along < 2 else 1


# A ripple is three or four short dashes together: (px right, px down, length). It opens, runs a little way
# downriver and closes again over the six frames, so the water never jumps when they come round.
RIPPLES = (((0, 0, 7), (6, 2, 9), (-1, 4, 5)), ((0, 0, 9), (4, 2, 5)), ((0, 0, 5), (5, -2, 5), (8, 1, 7), (2, 3, 4)),
           ((0, 0, 11), (7, 2, 6), (1, 4, 6)))
LIFE = (.35, .75, 1, 1, .7, .3)


def ripples(f, up, down, side):
    """{pixel: how bright} for the ripples in one frame, out in open water only."""
    marks_ = {}
    for cy in range(8 * TILE // 13, 20 * TILE // 13 + 1):
        for cx in range(W // 34 + 1):
            if noise(cx, cy, 220) > .5:
                continue
            age = (f + int(noise(cx, cy, 221) * FRAMES)) % FRAMES
            ox, oy = cx * 34 + int(noise(cx, cy, 222) * 22), cy * 13 + int(noise(cx, cy, 223) * 8)
            for dx, dy, long in RIPPLES[int(noise(cx, cy, 224) * len(RIPPLES))]:
                n = max(1, round(long * LIFE[age]))
                x0, y = ox + dx - age + (long - n) // 2, oy + dy
                for x in range(x0, x0 + n):
                    if 0 <= x < W and 0 <= y < H and mark(x, y) in "~s":
                        i = y * W + x
                        if up[i] >= 9 and down[i] >= 5 and side[i] >= 4:
                            marks_[x, y] = 5.2 if x == x0 or n < 4 else 4.5
    return marks_


def water_colour(x, y, f, up, down, side, marks_):
    i = y * W + x
    m = mark(x, y)
    if m == "L":                                                  # the lock's still, shaded water
        if y < 8 * TILE + 9:
            return RIVER[0]
        if (x + 2 * (f % 3)) % 31 < 5 and y % 7 == 3 and noise(x // 31, y // 7, 202) > .5:
            return RIVER[3]                                       # a slow glint
        if at(x // TILE + 1, y // TILE) == "G" and x % TILE > 10:
            if (x % TILE + f) % 3 == 0 and noise(y, 0, 203) > .35:
                return ramp(RIVER, 6.4)                           # the upper gate leaking through
        return RIVER[1]
    if m == "G":
        if x % TILE < 4 and (noise(y, x % TILE, 204) + f / FRAMES) % 1 < .4:
            return ramp(RIVER, 6.5)                               # leaks spurting from the lower gate
        return RIVER[2]
    if m == "S":
        return ramp(RIVER, 7 if (noise(x // 2, 0, 206) + f / FRAMES) % 1 < .25 else 4)
    u_, d_, s_ = up[i], down[i], side[i]
    tone = 3.0                                                    # one flat blue, so the ripples and the boats read
    lap = (noise(x // 4, 0, 209) + f / FRAMES) % 1
    if u_ < 5:
        tone = 1.0                                                # in the shadow of the quay
        if u_ < 3 and lap < .34:
            tone = 6.4                                            # lapping at the wall
    elif u_ < 7:
        tone = 2.0
    if d_ < 4:
        tone = 6.6 if d_ < 2 and lap < .5 else 4.2
    elif d_ < 7:
        tone = 3.6
    if s_ < 3 and mark(x + s_, y) in "eoWCj":
        tone = 6.4 if (noise(y // 3, 2, 211) + f / FRAMES) % 1 < .35 else 4.2
    if mark(x - 5, y) in "eoj" or mark(x - 2, y) in "eoj":
        tone = min(tone, 1.4)                                     # the landing's shadow, and each jetty's, east of it
    for end, x0, x1 in SHADED:
        if end <= y < end + 5 and x0 <= x < x1:
            tone = min(tone, 1.4)                                 # and south of their ends
    # The weir: dark glassy water drawn toward the sill, white where it pours over, then a churn
    # of foam that breaks up as it runs on downriver.
    if 11 * TILE <= y < 20 * TILE:
        d = x - weir_x(y)
        if -1 <= d < 1:
            return ramp(STONE, 4.2 if (y % 4) else 2.6)            # the sill's stones
        if -6 <= d < -1:
            return ramp(RIVER, 8 if (noise(x, y // 2 + f * 5, 212) > .3) else 7)
        if 1 <= d < 10:
            tone = 4.4 if d < 3 else 2.0
        elif -44 < d < -6:
            churn = smooth(x + 6 * f, y * 1.6, 5, 213) * .7 + noise((x + 6 * f) // 2, y // 2, 214) * .3
            if churn > .46 + (-d) / 60:
                return ramp(RIVER, 7 if churn > .62 + (-d) / 90 else 6)
            tone = max(tone, 3.8 - (-d) / 44)
    # Boulders: water piled white on their upstream side, a wake trailing off downriver.
    tx, ty = x // TILE, y // TILE
    for bx, by in ((tx, ty), (tx + 1, ty), (tx + 2, ty), (tx, ty - 1), (tx, ty + 1), (tx + 1, ty - 1), (tx + 1, ty + 1)):
        if at(bx, by) != "s":
            continue
        cx, cy, rx, ry = boulder_shape(bx, by)
        dx, dy = x + .5 - cx, y + .5 - cy
        ring = hypot(dx / (rx + 1.6), dy / (ry + 1.4))
        if ring <= 1 and dx > 0:
            return ramp(RIVER, 8 if (noise(x // 2, y // 2, 215) + f / FRAMES) % 1 < .45 else 6)
        back = -dx - rx * .5
        if 0 < back < 24 and abs(abs(dy) - back * .28) < .9 and (back + 2 * f) % 12 < 7:
            return ramp(RIVER, 6 if back < 10 else 5)
    if (x, y) in marks_:
        tone = marks_[x, y]
    return ramp(RIVER, tone) if tone == int(tone) else mix(RIVER[int(tone)], RIVER[min(8, int(tone) + 1)], tone % 1)


# South of these lies something's shadow: (y it starts at, from x, to x).
SHADED = ((14 * TILE, 72 * TILE + 3, 79 * TILE + 3), (11 * TILE, 42 * TILE + 2, 56 * TILE + 2),
          *((13 * TILE, x * TILE + 3, (x + 2) * TILE + 3) for x in M.JETTIES))


def flatboat(s, f):
    """The freight flatboat, sunk to her rails and down by the stern: the river stands over her side and
    washes across her deck."""
    boat = B.sunk_boat()
    tiles = sorted(M.FLATBOAT)
    w, h = boat.get_size()
    x0 = (min(t[0] for t in tiles) + max(t[0] for t in tiles) + 1) * TILE // 2 - w // 2
    y0 = 8 * TILE + 1
    for v in range(h):
        for u in range(w):
            r, g, b, a = boat.get_at((u, v))
            x, y = x0 + u, y0 + v
            if a < 200:
                continue
            line = 34 + (u - w * .45) * .16 + (noise(u // 4, f, 231) - .5) * 1.5      # where the water stands on her
            colour = (r, g, b)
            if v > line + 1:
                colour = mix(colour, RIVER[2], min(.9, .55 + (v - line) * .05))
            elif v > line - 1:
                colour = RIVER[7 if (noise(u // 4, 3, 232) + f / FRAMES) % 1 < .5 else 5]
            s.set_at((x, y), colour)


def lines(s):
    """Mooring lines from the piles to the boats, slack over the water."""
    for x0, y0, x1, y1 in M.LINES:
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for k in range(n + 1):
            t = k / n
            x, y = round(x0 + (x1 - x0) * t), round(y0 + (y1 - y0) * t + 3 * sin(t * pi))
            s.set_at((x, y), B.ROPE[2 if k % 3 else 0])


def mirrored():
    """{pixel: (colour, how strongly)}: each hull upside down in the water below her, and the lamps' light under the jetties' ends."""
    art, seen = B.pieces(), {}
    for name, middle, foot, _, _ in M.BOATS:
        picture = art[name]
        w, h = picture.get_size()
        for u in range(w):
            low = next((v for v in range(h - 1, h // 2, -1) if picture.get_at((u, v))[3] == 255), None)
            if low is None:
                continue
            for d in range(1, 15):
                r, g, b, a = picture.get_at((u, max(0, low - round(d * 1.15))))
                if a == 255:
                    seen[middle - w // 2 + u, foot - h + low + d] = ((r, g, b), .62 * (1 - d / 16))
    for lx, ly in M.LAMPS:
        for d in range(4, 44):
            wide = 2.6 - abs(d - 16) * .06
            for u in range(-3, 4):
                if abs(u + .5) <= wide and noise(lx + u // 2, (ly + d) // 2, 181) > .24 + d / 90:
                    seen[lx + u, ly + 12 + d] = (B.GLASS[3 if abs(u) < 1 and d < 22 else 2], .78 * (1 - d / 48))
    return seen


def paint_water(mask, up, down, side, f):
    buf = bytearray(W * H * 4)
    marks_ = ripples(f, up, down, side)
    for y in range(H):
        for x in range(W):
            if mask[y * W + x]:
                r, g, b = water_colour(x, y, f, up, down, side, marks_)[:3]
                i = (y * W + x) * 4
                buf[i:i + 4] = bytes((r, g, b, 255))
    s = pygame.image.frombuffer(bytes(buf), (W, H), "RGBA").copy()
    flatboat(s, f)
    for (x, y), (colour, strong) in MIRRORED.items():               # broken up by the water moving, a row at a time
        x += round(1.5 * sin(y * .9 + f * 2 * pi / FRAMES))
        if 0 <= x < W and 0 <= y < H and mask[y * W + x] and (y + f) % 5:
            s.set_at((x, y), mix(s.get_at((x, y))[:3], colour, strong))
    lines(s)
    return s


MIRRORED = {}


def _water_frame(mask, up, down, side, f):
    """One frame as bytes, so another process can paint it."""
    pygame.init()
    MIRRORED.update(mirrored())
    return pygame.image.tobytes(paint_water(mask, up, down, side, f), "RGBA")


# --- what stands up ---------------------------------------------------------------------------------
@B.settled
def post():
    """A mooring post: a thick timber driven down the face of the quay, an iron band round it and rope."""
    s = T.surface(16, 26)
    B.picture(s, 3, 1, ("..iiiiii..", ".iLLLllmi.", "iLllllmmmi", "iLlllmmmdi", ".iiiiiiii."),
              {"i": B.INK, "L": B.COPPER[5], "l": B.COPPER[4], "m": B.COPPER[3], "d": B.VERDIGRIS[2]})
    for y in range(6, 25):
        for x in range(4, 12):
            if x in (4, 11):
                colour = B.INK
            else:
                colour = B.board(x, y, y, 1, 9, 1, 241, wood=(B.UMBER, B.HONEY), damp=max(0.0, (y - 17) * .12), tone=4.5 - (x - 5) * .55 - (y > 20) * .8)
                if y in (7, 8):
                    colour = B.shade(B.BRASS, 4.6 - (x - 5) * .45 - (y == 8))
                if 12 <= y <= 15:
                    colour = B.ROPE[(3 if x < 8 else 2) if (x + y) % 3 else 0]
            s.set_at((x, y), colour)
    return s


@B.settled
def dock_crates():
    """Freight waiting on the boardwalk: two crates, a small one on top, a spare cogwheel leant against them."""
    s = T.surface(32, 26)
    B.crate(s, 3, 23, 13, 9, 4, 3)
    B.crate(s, 17, 23, 11, 7, 4, 4)
    B.crate(s, 5, 12, 10, 5, 3, 6)
    B.shadow(s, 20, 30, 25)
    B.cog(s, 25, 19, 5, B.COPPER)
    return s


@B.settled
def dock_casks():
    s = T.surface(16, 24)
    B.cask(s, 5, 18)
    B.cask(s, 10, 22)
    return s


@B.settled
def dock_bench():
    """Fenn's bench: two boards on a pair of crates, and on it a brass scale, a green bell and two glass floats; his line hangs off the end."""
    s = T.surface(32, 26)
    B.shadow(s, 2, 29, 25)
    B.crate(s, 3, 24, 10, 7, 2, 11)
    B.crate(s, 18, 24, 10, 7, 2, 13)
    for x in range(1, 31):                                                                                # the boards, and the front edge under them
        for y in range(13, 17):
            T.put(s, x, y, B.board(x, y, x, (y - 13) % 2, 3, (y - 13) // 2, 21, tone=4.3))
        T.put(s, x, 17, B.board(x, 17, x, 1, 3, 1, 21, tone=1.7))
    metal = B.BRASS
    for x in range(3, 13):                                                                                # the scale: its beam, a little down on one side,
        T.put(s, x, 4 if x < 6 else 3 if x < 10 else 2, metal[5 if x in (7, 8) else 4 if x < 7 else 3])
    for y in range(2, 13):
        T.put(s, 7, y, metal[5 if y < 5 else 4])
        T.put(s, 8, y, metal[2])
    for x in range(5, 11):                                                                                # its foot
        T.put(s, x, 13, metal[4 if x < 8 else 2])
        if 5 < x < 10:
            T.put(s, x, 12, metal[5 if x < 8 else 3])
    for x0, y0 in ((1, 8), (10, 6)):                                                                      # and its pans, each on a pair of cords
        for x in (x0 + 1, x0 + 3):
            for y in range(y0 - 3, y0):
                T.put(s, x if y > y0 - 2 else x0 + 2, y, B.ROPE[1])
        for x in range(5):
            T.put(s, x0 + x, y0, metal[5 if x < 2 else 4 if x < 4 else 2])
            if 0 < x < 4:
                T.put(s, x0 + x, y0 + 1, metal[2 if x < 3 else 1])
    B.picture(s, 15, 5, ("..ab...", "..ab...", ".ccde..", ".cddde.", ".cddde.", ".cddde.", "ccdddee", "aaabbbg"),       # the bell
              {"a": metal[4], "b": metal[3], "g": metal[1], "c": B.VERDIGRIS[4], "d": B.VERDIGRIS[3], "e": B.VERDIGRIS[1]})
    for x, y, rows in ((21, 7, ("..ll..", ".lwlm.", "llmmmd", "lmmmdd", ".mmdd.", "..dd..")), (27, 9, (".lm.", "lwmd", "mmdd", ".dd."))):
        B.picture(s, x, y, rows, {"w": B.GLASS[4], "l": B.GLASS[2], "m": B.GLASS[1], "d": B.GLASS[0]})        # the floats
    for y in range(18, 23):                                                                               # the line, looped over a peg
        T.put(s, 14, y, B.ROPE[2])
        T.put(s, 16, y, B.ROPE[1])
    T.put(s, 15, 18, B.ROPE[3])
    T.put(s, 15, 23, B.ROPE[1])
    return s


@B.settled
def dock_net():
    """A net hung up to dry."""
    s = T.surface(32, 28)
    B.hung_net(s, 3, 27, 3, 26)
    return s


@B.settled
def dock_crane():
    """The port's steam crane: an upright boiler at its foot, a cogwheel to wind it, an arm out over the deck, a crate on its chain."""
    s = T.surface(32, 60)
    B.shadow(s, 3, 18, 58)
    B.stroke(s, 12, 8, 12, 55, (B.HONEY[5], B.HONEY[4], B.UMBER[3], B.UMBER[2]), 4)                       # the mast, banded in iron
    for y in (14, 15, 30, 31):
        for k in range(4):
            T.put(s, 12 + k, y, B.IRON[(3 if k < 2 else 2) - y % 2])
    for k in (0, 1):                                                                                       # the arm: two rails and a lattice
        B.stroke(s, 8, 6 + k * 6, 29, 4 + k * 5, (B.IRON[3], B.IRON[1]), 2)
    for x in range(10, 28, 4):
        B.stroke(s, x, 11, x + 2, 7, B.IRON[3], edge=None)
    for y in range(11, 31):                                                                               # chain
        T.put(s, 27 + y % 2, y, B.IRON[4 if y % 2 else 2])
    B.picture(s, 25, 6, (".iii.", "iLlmi", "iligi", "ilmmi", ".iii."), {"i": B.INK, "L": B.BRASS[5], "l": B.BRASS[4], "m": B.BRASS[3], "g": B.INK})
    B.crate(s, 21, 43, 11, 7, 4, 8)
    for x, y in ((26, 31), (28, 31), (25, 32), (29, 32)):
        T.put(s, x, y, B.IRON[3])
    for y in range(37, 56):                                                                               # the boiler, on end
        for k in range(12):
            top = y - 37
            if top < 2 and k in ((0, 1, 10, 11) if top == 0 else (0, 11)):
                continue
            rim = k in (0, 11) or y == 55 or top == 0 or (top == 1 and k in (1, 10))
            band = y in (42, 51)
            T.put(s, 2 + k, y, B.INK if rim else B.rounded(B.COPPER if band else B.BRASS, k - 1, 10, 4.9 if band else 4.4))
    for x in (3, 4, 11, 12):
        for y in (56, 57):
            T.put(s, x, y, B.INK if y == 57 else B.IRON[2])
    B.funnel(s, 3, 37, 12, 3)
    B.gauge(s, 8, 46)
    B.pipe(s, ((13, 50), (18, 50), (18, 57)))
    B.cog(s, 14, 29, 8)
    B.cog(s, 22, 22, 5, B.COPPER)
    return s


LAMP_FRAMES, STEAM_FRAMES = M.LAMP_FRAMES, M.STEAM_FRAMES


@B.settled
def dock_lamp(frame):
    """A crystal lamp on an iron standard, set in the head of a pile. Its light swells and sinks a little."""
    s = T.surface(24, 36)
    glow = (.8, 1.0, .9, .7)[frame]
    for y in range(36):
        for x in range(24):
            d = hypot(x + .5 - 12, (y + .5 - 11) * .95) / 11.5
            if d < 1:
                T.put(s, x, y, (*B.GLASS[3], int(118 * glow * (1 - d) ** 1.4)))
    B.stroke(s, 11, 17, 11, 34, (B.IRON[4], B.IRON[2]), 2)
    B.picture(s, 7, 3, ("....ii....", "...ibbi...", "..iiiiii..", ".iLlllmdi.", "..iiiiii..", "..iWGGgi..", ".bWWGGgtb.", ".bWGGggtb.", ".bWGGggtb.",
                        ".bGGggttb.", "..iGggti..", "..iiiiii..", ".iLllmddi.", "..iiiiii..", "...ilmi...", "....ii...."),
              {"i": B.INK, "b": B.BRASS[4], "L": B.BRASS[5], "l": B.BRASS[4], "m": B.BRASS[3], "d": B.BRASS[2], "W": B.GLASS[4],
               "G": mix(B.GLASS[3], B.GLASS[4], glow - .6), "g": mix(B.GLASS[2], B.GLASS[3], glow - .6), "t": B.GLASS[2]})
    B.picture(s, 9, 24, ("iiiiii", "iLlmdi", "iiiiii"), {"i": B.INK, "L": B.BRASS[5], "l": B.BRASS[4], "m": B.BRASS[3], "d": B.BRASS[2]})
    return s


def steam(frame):
    """A breath of steam off the crane's boiler, rising and thinning out."""
    s = T.surface(18, 32)
    for n in range(4):
        age = (frame + n * STEAM_FRAMES / 4) % STEAM_FRAMES / STEAM_FRAMES
        cx, cy, r = 7 + age * 5 + 1.4 * sin(age * 7 + n), 30 - age * 26, 1.6 + age * 3.4
        for y in range(32):
            for x in range(18):
                d = hypot(x + .5 - cx, y + .5 - cy) / r
                if d < 1:
                    white = 246 if (x - cx) + (y - cy) < 0 else 222
                    alpha = int(214 * (1 - age) ** 1.2)
                    if alpha > s.get_at((x, y))[3]:
                        s.set_at((x, y), (white, white, min(255, white + 8), alpha))
    return s


def marker(cut):
    """A Selvar river-marker: a standing slab of blue-grey stone with a rounded head, banded with the
    old binding lines, lichen on its shoulders. Cut: pale fresh slashes across the lines, and the
    stone's dust bright at its foot."""
    w, h = 16, 24
    s = T.surface(w, h)
    T.ground_shadow(s, 10, 21.5, 6, 1.6)
    left, right, top, foot = 3, 12, 2, 21
    for y in range(top, foot + 1):
        for x in range(left, right + 1):
            head = y - top
            if head < 4 and abs(x + .5 - (left + right + 1) / 2) > 2.2 + head * 1.0:
                continue
            u = (x - left) / (right - left)
            tone = 4.4 - u * 2.2 - (y - top) / (foot - top) * .8 + (noise(x, y, 251) - .5) * .5
            colour = ramp(SLATE, tone)
            band = (y - 6) % 5
            if 6 <= y <= 18 and band in (0, 2) and left < x < right:
                carve = noise(x // 2, y, 252) > .3
                if carve:
                    colour = mix(ramp(SLATE, tone - 1.4), GLYPH, .25 if band == 2 else .45)
            if head < 6 and noise(x, y, 253) > .7:
                colour = mix(colour, (148, 152, 110), .5)
            s.set_at((x, y), colour)
    if cut:
        for x0, y0, x1, y1 in ((4, 6, 11, 14), (5, 11, 12, 18), (3, 15, 9, 20)):
            steps_ = 24
            for i in range(steps_ + 1):
                x = round(x0 + (x1 - x0) * i / steps_)
                y = round(y0 + (y1 - y0) * i / steps_)
                if s.get_at((x, y))[3]:
                    s.set_at((x, y), CUT)
                if s.get_at((x, y + 1))[3]:
                    s.set_at((x, y + 1), CUT_SHADOW)
        for x, y in ((2, 21), (4, 22), (6, 22), (9, 22), (13, 21), (11, 22)):
            s.set_at((x, y), CUT)
    T.soft_outline(s)
    return s


def boundary():
    """One of the Hushwood's boundary stones: a squat, leaning slab of old grey stone, moss on its
    shoulders, its letters cut deep and gone soft at the edges."""
    w, h = 18, 30
    s = T.surface(w, h)
    T.ground_shadow(s, 10, h - 2.5, 8, 2)
    for y in range(3, h - 2):
        for x in range(2, w - 2):
            lean = (h - y) * .06
            left, right = 3 + lean, w - 4 + lean
            top = 4 + abs(x - 9) * .35 + noise(x, 0, 241) * 1.2
            if not (left <= x <= right and y >= top):
                continue
            tone = 3.4 + (right - x) / (right - left) * 1.2 - (y - top) / h * 1.4 + (noise(x // 2, y // 2, 242) - .5) * .7
            if x <= left + 1:
                tone += .8
            colour = ramp(STONE, tone)
            if y < top + 3 + noise(x, 1, 243) * 3 and noise(x // 2, y, 244) > .35:
                colour = ramp(MOSS, 1.6 + noise(x, y, 245) * 1.4)
            s.set_at((x, y), colour)
    for y in (11, 15, 19, 22):                                   # the letters, a few deep cuts a row
        for x in range(6, 13):
            if noise(x, y, 246) > .4 and s.get_at((x, y))[3]:
                s.set_at((x, y), ramp(STONE, .8))
                if s.get_at((x, y + 1))[3]:
                    s.set_at((x, y + 1), ramp(STONE, 4.6))
    T.soft_outline(s)
    return s


def pieces():
    ground, dry, standing = paint_ground()
    mask = water_mask(dry)
    up, down, side = reaches(mask, standing)
    art = {"ground": ground}
    with ProcessPoolExecutor(FRAMES) as others:                     # a frame each, side by side
        painting = [others.submit(_water_frame, mask, up, down, side, f) for f in range(FRAMES)]
        for f, frame in enumerate(painting):
            art[f"water-{f}"] = pygame.image.frombytes(frame.result(), (W, H), "RGBA")
    art["post"] = post()
    art["marker"] = marker(False)
    art["marker-cut"] = marker(True)
    art["boundary"] = boundary()
    art.update({"dock-crates": dock_crates(), "dock-casks": dock_casks(), "dock-net": dock_net(), "dock-crane": dock_crane(),
                "dock-bench": dock_bench()})
    art.update({f"dock-lamp-{n}": dock_lamp(n) for n in range(LAMP_FRAMES)})
    art.update({f"steam-{n}": steam(n) for n in range(STEAM_FRAMES)})
    return art


def main(folder=OUT):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for name, picture in pieces().items():
        pygame.image.save(picture, str(folder / f"{name}.png"))


if __name__ == "__main__":
    main(*sys.argv[1:])
