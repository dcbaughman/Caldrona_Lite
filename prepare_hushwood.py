"""Paint the Hushwood (hushwood.py) into assets/hushwood/.

    python prepare_hushwood.py

    ground.png       the whole forest at native size (90 x 24 tiles), opaque
    water-<f>.png    six frames of the river, see-through wherever it isn't water
    boundary.png     a boundary stone (the towpath's own)
    ward-post.png    the High Order's ward-post, its glass head cracked through
    log.png          the fallen trunk in the glade
    skiff.png        Seren's skiff, pulled up on the bank and stove in
    thorns-<n>.png   rows of the black thorn grown across the path, five of them, no two alike; -leaf-<k> with its
                     leaves opening, and -down-<k> going back into the ground
    boundary-lit-<k>.png, root-glow-<k>.png   the stones beside it, and the earth under it, answering the flute

The same woods as the East Woods (prepare_towpath, prepare_woods), seen from above and lit from the
top left on the 16 px grid, but the light hardly gets in: the canopy is graded down toward black
and blue-green, the path is damp and dark, a cold mist lies along the river, and only the glade by
the water and the ward-post's clearing let any sky through. Nothing solid is drawn on a tile the
party can walk.
"""
from contextlib import contextmanager
from math import cos, hypot, pi, sin
from pathlib import Path
import random
import sys

import pygame

import hushwood as M
import prepare_town_tiles as T
import prepare_towpath as P
import prepare_woods as PW

TILE = 16
COLS, ROWS = M.WIDTH, M.HEIGHT
W, H = COLS * TILE, ROWS * TILE
FRAMES = M.FRAMES
OUT = Path(__file__).resolve().parent / "assets" / "hushwood"

noise, mix, ramp, smooth = T.noise, T.mix, T.ramp, P.smooth
WATER = tuple(tuple(int(c * k) for c, k in zip(colour, (.72, .82, .86))) for colour in P.WATER)
ASH = ((14, 12, 12), (24, 20, 18), (36, 30, 26), (52, 44, 36), (70, 60, 48), (92, 80, 64))
GLASS = ((20, 40, 70), (40, 90, 150), (90, 160, 220), (180, 225, 255))
IVORY = ((60, 54, 60), (110, 102, 108), (168, 160, 160), (214, 206, 196), (238, 232, 220))
THORN = ((8, 8, 10), (18, 16, 20), (32, 28, 34), (52, 46, 54), (84, 78, 88))
MIST = (150, 166, 170)
# How much light gets down to each kind of ground: the canopy almost none, the glade the most.
LIGHT = {"T": .56, "Y": .64, ",": .84, "<": .84, "d": .5, "x": .6, "k": .66, "~": .78, "g": .84, "z": .8,
         "h": .84, "l": .84, "O": .8, "K": .76}


@contextmanager
def forest():
    """Point the towpath's painter at the Hushwood's map while this paints."""
    saved = {name: getattr(P, name) for name in ("M", "COLS", "ROWS", "W", "H")}
    P.M, P.COLS, P.ROWS, P.W, P.H = M, COLS, ROWS, W, H
    try:
        yield
    finally:
        for name, value in saved.items():
            setattr(P, name, value)


def at(tx, ty):
    if tx < 0:
        return "," if M.at(0, ty) == "<" else "T"
    if tx >= COLS:
        return M.at(COLS - 1, ty) if 0 <= ty < ROWS else "T"
    return M.at(tx, max(0, min(ROWS - 1, ty)))


def mark(x, y):
    return at(x // TILE, y // TILE)


# --- where one ground gives way to another -------------------------------------------------------------
# The map says what each tile is; none of the painting stops at a tile's edge. share() is how much of the
# ground round a pixel is of some kind, 0 to 1, blended from the middles of the nearest four tiles: it
# passes one half on the line between two tiles and rounds off their corners. Noise is added to it, and
# whichever is over one half wins, so the moss creeps raggedly out over the path and the bank wanders.
GREEN = "glhzOK"
BROWN = ",<dx"


def share(x, y, kinds):
    fx, fy = (x + .5) / TILE - .5, (y + .5) / TILE - .5
    x0, y0 = int(fx // 1), int(fy // 1)
    tx, ty = fx - x0, fy - y0
    return ((at(x0, y0) in kinds) * (1 - tx) * (1 - ty) + (at(x0 + 1, y0) in kinds) * tx * (1 - ty)
            + (at(x0, y0 + 1) in kinds) * (1 - tx) * ty + (at(x0 + 1, y0 + 1) in kinds) * tx * ty)


def wetness(x, y):
    """Over one half in the river, under it on the bank: a wandering shore, its corners worn round.
    Below a glade it keeps a little further out, since it can't come in over the moss."""
    return (share(x, y, "~") + (smooth(x, y, 23, 351) - .5) * .5 + (smooth(x, y, 7, 352) - .5) * .22 - .05
            - share(x, y, GREEN) * .36)


def in_river(x, y):
    """Whether this pixel is water. Nothing the party walks on ever is, and nor is under the skiff."""
    return mark(x, y) in "~k" and wetness(x, y) > .5


# --- the flat ground ------------------------------------------------------------------------------
def path(x, y):
    """The woods path, damper and darker than the East Woods', with more roots across it."""
    colour = P.woods_path(x, y)
    if noise(x // 11, y // 14, 301) > .55 and abs((y % 16) - 8 - 4 * sin(x * .21 + noise(x // 11, 0, 302) * 6)) < 1.0:
        colour = ramp(P.TIMBER, 2.0) if noise(x // 2, y, 303) > .4 else ramp(P.MOSS, 1.2)
    return colour


def moss(x, y):
    """The glade's floor: low moss, deep green, pale where the light falls, ferns at the edges."""
    tone = 1.2 + smooth(x, y, 7, 311) * 1.3 + (noise(x, y, 312) - .5) * .5
    colour = ramp(P.MOSS, tone)
    tx, ty, u, v = x // TILE, y // TILE, x % TILE, y % TILE
    edge = min([u + 1 for dx in (-1,) if at(tx + dx, ty) == "T"] + [TILE - u for dx in (1,) if at(tx + dx, ty) == "T"]
               + [v + 1 for dy in (-1,) if at(tx, ty + dy) == "T"] + [TILE - v for dy in (1,) if at(tx, ty + dy) == "T"]
               + [TILE])
    if edge < 1 + smooth(x, y, 9, 317) * 9 + noise(x // 2, y // 2, 316) * 3:
        return mix(P.forest_floor(x, y), colour, .35)                   # leaf litter blown in from the trees
    if noise(x // 3, y // 3, 313) > .86:
        colour = ramp(P.REED, 2.6 + noise(x, y, 314))                   # a sprig of fern
    elif smooth(x, y, 26, 318) > .56 and noise(x, y, 315) > .965:
        colour = (196, 186, 150) if noise(x, y, 319) > .4 else (150, 152, 112)   # pale flowers, where they have taken
    return colour


def scorch(x, y):
    """Burned ground round the ward-post: black ash at the post, browning off into the moss, the
    earth cracked where the ward broke. None where it didn't reach."""
    px, py = (M.POST[0] + .5) * TILE, (M.POST[1] + .7) * TILE
    d = hypot((x + .5 - px) / 1.5, (y + .5 - py) * 1.12)
    if d > 25 + (smooth(x, y, 11, 324) - .5) * 13 + (noise(x // 2, y // 2, 321) - .5) * 5:
        return None
    tone = .6 + d / 30 * 2.6 + (noise(x // 2, y // 2, 322) - .5) * .8
    colour = ramp(ASH, tone)
    a = (x - px) * .7 + (y - py) * 1.3
    if d > 6 and abs(sin(a * .35 + noise(int(d) // 4, 0, 323) * 3)) < .05:
        colour = ramp(ASH, .2)                                           # a crack, out from the post
    return colour


def bank(x, y):
    """Mud along the water: wet and dark at its edge, drier up the bank, reeds standing in clumps of it,
    and whatever grows above coming raggedly down over the top of it."""
    up = max(0.0, (.5 - wetness(x, y)) * TILE)                           # roughly how far from the water, px
    if up > 3 + smooth(x, y, 13, 359) * 5 + noise(x // 2, y // 2, 360) * 3:
        return moss(x, y) if share(x, y, GREEN) > share(x, y, "TY") else ramp(PW.MOSS, .5 + noise(x // 2, y // 2, 85) * 1.6)
    if smooth(x, 0, 27, 353) > .5 and noise(x, 0, 354) > .42 and up < 5 + noise(x, 1, 355) * 8:
        return ramp(P.REED, 1.2 + min(2.2, up * .3) + noise(x, y // 3, 356))
    return ramp(P.MUD, (.6 if up < 1.6 else 1.5 + min(1.4, up * .12)) + noise(x // 2, y // 2, 357) * .9)


def ground_pixel(x, y):
    if in_river(x, y):
        return ramp(WATER, 1.0 + noise(x // 3, y // 3, 141))
    m = mark(x, y)
    shore = share(x, y, "~")
    if m in "~k" or m in GREEN and shore + (smooth(x, y, 12, 358) - .5) * .34 > .34:
        return bank(x, y)
    if share(x, y, "TYk") > .8:
        return P.forest_floor(x, y)
    green, brown = share(x, y, GREEN), share(x, y, BROWN)
    if green + brown == 0:
        return P.forest_floor(x, y)
    creep = (smooth(x, y, 15, 341) - .5) * .9 + (smooth(x, y, 5, 342) - .5) * .4 + (noise(x, y, 343) - .5) * .16
    if green / (green + brown) + creep * (1 if green and brown else 0) > .5:
        return scorch(x, y) or moss(x, y)
    return path(x, y)


def paint_flat():
    buf = bytearray(W * H * 4)
    for y in range(H):
        for x in range(W):
            r, g, b = ground_pixel(x, y)[:3]
            i = (y * W + x) * 4
            buf[i:i + 4] = bytes((r, g, b, 255))
    return pygame.image.frombuffer(bytes(buf), (W, H), "RGBA").copy()


# --- the gloom ------------------------------------------------------------------------------------
def light_at(x, y):
    """How much light reaches (x, y): each tile's own, blended across tile edges."""
    fx, fy = x / TILE - .5, y / TILE - .5
    x0, y0 = int(fx // 1), int(fy // 1)
    tx, ty = fx - x0, fy - y0
    get = lambda cx, cy: LIGHT.get(at(cx, cy), .6)
    top = get(x0, y0) * (1 - tx) + get(x0 + 1, y0) * tx
    bottom = get(x0, y0 + 1) * (1 - tx) + get(x0 + 1, y0 + 1) * tx
    return top * (1 - ty) + bottom * ty


def sky():
    """{tile: True} for tiles near enough to a glade for the sun to reach."""
    return {(tx, ty) for ty in range(ROWS) for tx in range(COLS)
            if any(at(tx + dx, ty + dy) in GREEN for dx in range(-2, 3) for dy in range(-2, 3))}


def sunlit(x, y):
    """How far into a glade this is, 0 out under the trees to 1 in the open, over a couple of tiles."""
    near = sum(share(x + dx, y + dy, GREEN) for dx, dy in ((0, 0), (-15, 0), (15, 0), (0, -13), (0, 13))) / 5
    t = max(0.0, min(1.0, (near - .12) / .68))
    return t * t * (3 - 2 * t)


def shore_line():
    """The river's edge as a smooth line: for each column of pixels, the y where the water begins."""
    rows = [next((ty for ty in range(ROWS) if at(tx, ty) == "~"), ROWS) * TILE for tx in range(COLS)]
    row = lambda tx: rows[max(0, min(COLS - 1, tx))]

    def between(x):
        f = x / TILE - .5
        i = int(f // 1)
        t = f - i
        t = t * t * (3 - 2 * t)
        return row(i) * (1 - t) + row(i + 1) * t
    return [(between(x - 14) + between(x) * 2 + between(x + 14)) / 4 + (smooth(x, 0, 31, 333) - .5) * 8 for x in range(W)]


def mist(x, y, line):
    """How thick the mist is here, 0 to .26. It lies along the river's edge and spills a little way
    over the water and up the bank."""
    above = line[x] - y
    if not -20 < above < 36:
        return 0.0
    lies = max(0.0, 1 - ((above - 6) / 27) ** 2)
    return max(0.0, min(.26, (smooth(x, y * 2.4, 26, 332) * lies - .36) * .7))


def gloom(g, line):
    """Grade the whole picture down and cool, by how much light reaches each part of it; shafts of
    sun into the glade and the clearing, fading out under the trees; a cold mist along the river."""
    sun, open_ = (214, 200, 150), sky()
    for y in range(H):
        for x in range(W):
            r, gr, b = g.get_at((x, y))[:3]
            k = light_at(x, y) * (.92 + smooth(x, y, 9, 331) * .12)
            r, gr, b = r * k * .9, gr * k * .97, b * k * 1.06
            if (x // TILE, y // TILE) in open_:
                shaft = sin((x - y * .55) * .09 + 1.3)
                if shaft > .7:
                    t = (shaft - .7) / .3 * .18 * sunlit(x, y)
                    r, gr, b = r + (sun[0] - r) * t, gr + (sun[1] - gr) * t, b + (sun[2] - b) * t
            t = mist(x, y, line)
            if t:
                r, gr, b = r + (MIST[0] - r) * t, gr + (MIST[1] - gr) * t, b + (MIST[2] - b) * t
            g.set_at((x, y), (max(0, min(255, int(r))), max(0, min(255, int(gr))), max(0, min(255, int(b)))))


def path_shade(g):
    """Shade on the path where the trees crowd it, broken by a fleck of light here and there."""
    for ty in range(ROWS):
        for tx in range(COLS):
            if at(tx, ty) not in ",<":
                continue
            for v in range(TILE):
                for u in range(TILE):
                    x, y = tx * TILE + u, ty * TILE + v
                    near = min([abs(v - (-1 if dy < 0 else TILE)) for dy in (-1, 1) if at(tx, ty + dy) == "T"]
                               + [abs(u - (-1 if dx < 0 else TILE)) for dx in (-1, 1) if at(tx + dx, ty) == "T"]
                               + [TILE])
                    dark = max(0, 3 + smooth(x, y, 11, 344) * 6 - near) * .08
                    if smooth(x, y, 5, 81) > .8:
                        dark *= .3
                    if dark > 0:
                        g.set_at((x, y), mix(g.get_at((x, y))[:3], P.SHADE, min(.42, dark)))


# --- what stands on it ------------------------------------------------------------------------------
def ward_post():
    """The Order's ward-post: a tall post of dark carved wood, rings cut round it, an iron cup at its
    top holding a glass sphere, cracked straight through, a little blue still caught in it."""
    w, h = 18, 46
    s = T.surface(w, h)
    T.ground_shadow(s, 10, h - 2.5, 8, 2)
    cx = 9
    for y in range(14, h - 2):
        for x in range(cx - 3, cx + 3):
            tone = 2.2 + (cx + 2 - x) * .35 - (y - 14) / h * .8 + (noise(x, y // 2, 341) - .5) * .5
            if (y - 16) % 6 in (0, 1):
                tone -= 1.0 if (y - 16) % 6 == 0 else -.5                  # a carved ring
            T.put(s, x, y, ramp(P.TIMBER, tone))
    for y in range(h - 5, h - 2):                                        # its foot, scorched
        for x in range(cx - 4, cx + 4):
            T.put(s, x, y, ramp(ASH, 1.2 + noise(x, y, 342)))
    for y in range(11, 15):                                              # the iron cup
        for x in range(cx - 4, cx + 4):
            T.put(s, x, y, P.IRON[2 if y == 11 else 1])
    for y in range(2, 12):                                               # the sphere
        for x in range(cx - 5, cx + 5):
            d = hypot(x + .5 - cx, y + .5 - 7)
            if d > 4.8:
                continue
            tone = 1.6 + (cx - x) * .18 + (7 - y) * .2 - d * .15
            colour = ramp(GLASS, tone)
            if d > 4.0:
                colour = GLASS[0]
            T.put(s, x, y, colour)
    for x, y in ((cx - 2, 4), (cx - 1, 5), (cx - 1, 6), (cx, 7), (cx, 8), (cx + 1, 9), (cx + 2, 10)):
        T.put(s, x, y, (230, 245, 255))                                  # the crack
    T.put(s, cx - 2, 5, GLASS[3])
    T.soft_outline(s)
    return s


def log():
    """The fallen trunk: grey bark gone green with moss on top, a broken end showing its rings."""
    w, h = 52, 20
    s = T.surface(w, h)
    T.ground_shadow(s, 27, h - 3, 24, 3)
    for y in range(5, h - 3):
        for x in range(3, w - 3):
            v = (y - 5) / (h - 8)
            tone = 3.2 - v * 2.0 + (noise(x // 3, y, 351) - .5) * .6
            colour = ramp(P.ALDER_BARK, tone)
            if v < .35 and noise(x // 2, y // 2, 352) > .3:
                colour = ramp(P.MOSS, 1.4 + noise(x, y, 353) * 1.6)
            T.put(s, x, y, colour)
    for y in range(5, h - 3):                                            # the broken end, its rings
        for x in range(w - 7, w - 3):
            d = hypot(x - (w - 5), (y - 10) * .8)
            T.put(s, x, y, ramp(P.TIMBER, 4.2 - (int(d * 1.5) % 2) * 1.4))
    for x, y in ((20, 9), (21, 10), (22, 9), (21, 8)):                   # the little lamp someone carved
        T.put(s, x, y, ramp(P.TIMBER, 1.0))
    T.soft_outline(s)
    return s


def skiff():
    """Seren's skiff on the bank: a narrow ivory hull, a blue bead on its prow, its side stove in."""
    w, h = 36, 16
    s = T.surface(w, h)
    T.ground_shadow(s, 18, h - 3, 16, 2)
    for y in range(2, h - 3):
        for x in range(2, w - 2):
            bow = max(0.0, (x - (w - 10)) / 8)
            stern = max(0.0, (6 - x) / 4)
            half = 5 * (1 - bow ** 2) * (1 - stern * .3)
            off = abs(y + .5 - 7.5)
            if off > half:
                continue
            if off > half - 1.2:
                colour = ramp(IVORY, 3.2 if y < 7 else 1.6)
            else:
                colour = ramp(P.TIMBER, 2.6 + noise(x // 4, y, 361) * .6 - (y % 3 == 0) * .6)
            if 14 <= x <= 20 and y > 7 and noise(x, y, 362) > .25:
                colour = ramp(P.TIMBER, .6)                              # stove in
            T.put(s, x, y, colour)
    T.put(s, w - 4, 7, GLASS[2])
    T.put(s, w - 4, 6, GLASS[3])
    T.soft_outline(s)
    return s


def thorns(seed=0):
    """A row of black thorn: thick stems twisting across each other with dark gaps between, long
    thorns off them, a wet sheen on their tops and, deep in the knots, a dull red glint, as if the
    stone that grew them were still in the wood. 40 px wide, a little over its two tiles, and taller
    than a tile so the rows knit together."""
    w, h = 44, 28
    s = T.surface(w, h)
    rng = random.Random(11 + seed * 37)
    stems = []
    for k in range(5):
        y0 = 5 + k * 4.2 + rng.uniform(-2, 2)
        rise = rng.uniform(-9, 9)
        phase = rng.uniform(0, 2 * pi)
        start, end = rng.uniform(0, 9), rng.uniform(w - 9, w)          # ragged ends, each its own length
        stems.append((y0, rise, phase, rng.uniform(1.2, 2.3), start, end))
    for y0, rise, phase, thick, start, end in stems:
        for i in range(90):
            t = i / 89
            x = start + t * (end - start)
            y = y0 + (t - .5) * rise + sin(t * 7 + phase) * 2.2
            for dy in range(-3, 4):
                for dx in range(-1, 2):
                    px, py = int(x + dx), int(y + dy)
                    if 0 <= px < w and 1 <= py < h - 1 and abs(dy) <= thick:
                        tone = 1.2 + (dy < 0) * 1.5 - (dy > 0) * .5 + (noise(px, py, 371) - .5) * .5
                        T.put(s, px, py, ramp(THORN, tone))
            if i % 9 == 4:                                               # a thorn, up or down off the stem
                up = -1 if (i // 9) % 2 else 1
                for k in range(1, 5):
                    px, py = int(x + k * .6), int(y + up * (thick + k))
                    if 0 <= px < w and 0 <= py < h:
                        T.put(s, px, py, THORN[4] if k == 4 else THORN[2])
    for _ in range(7):                                                   # the red, deep in the knots
        x, y = rng.randrange(4, w - 4), rng.randrange(6, h - 6)
        if s.get_at((x, y))[3]:
            T.put(s, x, y, (150, 40, 44))
            if s.get_at((x + 1, y))[3]:
                T.put(s, x + 1, y, (96, 26, 34))
    T.soft_outline(s)
    return s


# --- the thorn, asked kindly (hushwood.py plays it through) --------------------------------------------
LEAF = ((20, 58, 62), (40, 104, 104), (86, 168, 160), (168, 226, 214))
LEAF_STAGES, SINKS, GLOWS = 3, 9, 4


def in_leaf(seed, stage):
    """The same row with its leaves coming out: shut, then half, then open to the light, 1 to LEAF_STAGES."""
    s = thorns(seed)
    rng = random.Random(90 + seed)
    w, h = s.get_size()
    stems = [(x, y) for y in range(3, h - 4) for x in range(3, w - 3) if s.get_at((x, y))[:3] in THORN[1:]]
    grown = []
    for x, y in rng.sample(stems, len(stems)):
        if all(hypot(x - a, y - b) > 5 for a, b in grown):
            grown.append((x, y))
        if len(grown) == 20:
            break
    for n, (x, y) in enumerate(grown):
        way = -1 if n % 2 else 1
        shape = {1: ((0, 0, 1), (0, -1, 2)),
                 2: ((0, 0, 1), (way, -1, 2), (0, -1, 2), (way, -2, 3)),
                 3: ((0, 0, 0), (way, -1, 2), (0, -1, 1), (2 * way, -2, 3), (way, -2, 2), (2 * way, -1, 1), (-way, -1, 1), (-way, -2, 2))}[stage]
        for dx, dy, tone in shape:
            if 0 <= x + dx < w and 0 <= y + dy < h:
                T.put(s, x + dx, y + dy, LEAF[max(0, tone - (n % 3 == 2))])         # some of them in the others' shade
    return s


def going_down(seed, step):
    """The row in leaf, sunk step parts of the way into the ground, with the earth it goes through turned up along it."""
    whole = in_leaf(seed, LEAF_STAGES)
    w, h = whole.get_size()
    s = T.surface(w, h)
    s.blit(whole, (0, round(h * step / SINKS)))
    for x in range(4, w - 4):
        edge = min(x - 4, w - 5 - x)
        for y in range(h - 1 - int(noise(x // 2, step, 381) * min(3, 1 + edge * .3)), h):
            T.put(s, x, y, ramp(P.MUD, 1.2 + noise(x, y + step, 382) * 1.8))
    return s


def lit_boundary(k):
    """A boundary stone with the light coming up in its letters, 0 to 2."""
    s = P.boundary()
    w, h = s.get_size()
    cut = [(x, y) for y in (11, 15, 19, 22) for x in range(6, 13) if noise(x, y, 246) > .4 and s.get_at((x, y))[3]]
    for y in range(h):
        for x in range(w):
            r, g, b, a = s.get_at((x, y))
            near = min((hypot(x - u, y - v) for u, v in cut), default=99)
            if a > 200 and near < 4:
                s.set_at((x, y), (*mix((r, g, b), GLASS[2], (4 - near) / 4 * (.12, .26, .4)[k]), a))
    for x, y in cut:
        s.set_at((x, y), GLASS[(1, 2, 3)[k]])
    return s


def root_glow(k):
    """Blue light in the ground under the whole of the thorn, faint to bright, ragged where the roots run."""
    w, h = 96, 120
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    for y in range(h):
        for x in range(w):
            d = hypot((x + .5 - w / 2) / (w / 2), (y + .5 - h / 2) / (h / 2))
            vein = abs(sin(x * .23 + sin(y * .17) * 2.2) + sin(y * .21 + sin(x * .11) * 1.7)) < .34
            light = max(0.0, 1 - d ** 1.6) * (.42 + .5 * vein + (noise(x // 2, y // 2, 391) - .5) * .12)
            if light > .02:
                s.set_at((x, y), (*mix(GLASS[1], GLASS[3], light * .7), min(255, int(light * (60, 110, 165, 220)[k]))))
    return s


# --- the water ----------------------------------------------------------------------------------------
def water_colour(x, y, f, up, down):
    i = y * W + x
    u_, d_ = up[i], down[i]
    fast = u_ > 30 and d_ > 24
    tone = 1.6 + (smooth(x, y * 2.2, 40, 207) - .5) * 1.3 + (smooth(x + 6 * f, y * 2, 12, 208) - .5) * .5
    if u_ < 4:
        tone = .5                                                        # under the near bank
    elif u_ < 8:
        tone = max(tone, 2.4)
        if u_ < 6 and (noise(x // 3, 0, 209) + f / FRAMES) % 1 < .18:
            return ramp(WATER, 6)                                        # lapping at it
    if d_ < 10:
        tone = min(tone, 1.0)                                            # the far bank's shadow
    kind = P.current(x, y, f, fast)
    if kind and u_ >= 6 and d_ >= 4:
        return ramp(WATER, (6 if kind == 2 else 5) if fast else (5 if kind == 2 else 4))
    return ramp(WATER, tone)


def paint_water(mask, up, down, f, line):
    buf = bytearray(W * H * 4)
    for y in range(H):
        for x in range(W):
            if mask[y * W + x]:
                r, g, b = water_colour(x, y, f, up, down)[:3]
                k = light_at(x, y)
                i = (y * W + x) * 4
                r, g, b = r * (.6 + k * .4), g * (.62 + k * .4), b * (.66 + k * .4)
                t = mist(x, y, line) * .8
                buf[i:i + 4] = bytes((*(min(255, int(c + (m - c) * t)) for c, m in zip((r, g, b), MIST)), 255))
    return pygame.image.frombuffer(bytes(buf), (W, H), "RGBA").copy()


def pieces():
    pygame.init()
    with forest():
        g = paint_flat()
        dry = set()
        far = P.woods_depth()
        P.roof(g, far, dry)
        ground = P.tree_ground()
        pool = PW.pine_pool()
        alders = [P.alder(seed) for seed in range(5)]
        P.draw_trees(g, far, P.place_trees(pool, alders, ground), dry)
        path_shade(g)
        line = shore_line()
        gloom(g, line)
        mask = P.water_mask(dry)
        for y in range(H):                                               # the shore wanders off the map's own line
            for x in range(W):
                m = mark(x, y)
                if m == "~" and not in_river(x, y):
                    mask[y * W + x] = 0
                elif m == "k" and in_river(x, y):
                    mask[y * W + x] = 1
        up, down, _ = P.reaches(mask, set())
        art = {"ground": g}
        for f in range(FRAMES):
            art[f"water-{f}"] = paint_water(mask, up, down, f, line)
        art["boundary"] = P.boundary()
    art["ward-post"] = ward_post()
    art["log"] = log()
    art["skiff"] = skiff()
    for seed in range(5):
        art[f"thorns-{seed}"] = thorns(seed)
        art.update({f"thorns-{seed}-leaf-{k}": in_leaf(seed, k) for k in range(1, LEAF_STAGES + 1)})
        art.update({f"thorns-{seed}-down-{k}": going_down(seed, k) for k in range(1, SINKS)})
    art.update({f"boundary-lit-{k}": lit_boundary(k) for k in range(3)})
    art.update({f"root-glow-{k}": root_glow(k) for k in range(GLOWS)})
    return art


def main(folder=OUT):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for name, picture in pieces().items():
        pygame.image.save(picture, str(folder / f"{name}.png"))


if __name__ == "__main__":
    main(*sys.argv[1:])
