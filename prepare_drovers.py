"""Paint the Drovers' Road (drovers_road.py) into assets/drovers/.

    python prepare_drovers.py               the whole of it
    python prepare_drovers.py props         only what stands on it, and the lamps

    ground.png          the country at native size (104 x 36 tiles): the moor and its heather, the old paved road, the
                        ridge, the gorge, the stair, the tops, and the valley a long way under the edge of them
    floor.png           the same without its pines, and pines.txt, where each of them stands: they are drawn living
                        (living_trees.py, MOOR_PINE). ground.png is for a computer that can't draw them
    water-<f>.png       six frames of the stream in the gorge: down the ridge, under the bridge and off the end of the world
    (what stands on it is listed at pieces())

Seen from above and to the south like the rest of Caldrona, lit from the top left, on the 16 px grid. The grass is the
Sunrest fields' own gone thin and cold, the rock is the mountain's (prepare_mountain.py), the pines are Windehus's, and the
road and the drystone are the slate the gate's pillars are built of (prepare_drovers_gate.py). Nothing solid is drawn on a
tile the party can walk.
"""
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from math import atan2, cos, hypot, pi, sin
from pathlib import Path
from types import SimpleNamespace
import sys

import pygame

import drovers_map as M
from prepare_dregs import DRAGGED
from prepare_drovers_gate import BRIGHT, LICHEN, OAK, RUST, STONE, scratched_horn
import prepare_mountain as PM
import prepare_round as PR
import prepare_town_tiles as T
import prepare_towpath as P
import prepare_woods as PW

TILE = 16
COLS, ROWS = M.WIDTH, M.HEIGHT
W, H = COLS * TILE, ROWS * TILE
FRAMES = 6
OUT = Path(__file__).resolve().parent / "assets" / "drovers"
noise, mix, ramp, smooth, wave = T.noise, T.mix, T.ramp, PW.smooth, P.wave

SHADE = (18, 18, 32)
HEATH = (98, 102, 82)                                  # what the wind does to the fields' gold
HEATHER = ((44, 42, 40), (62, 50, 54), (86, 64, 80), (112, 80, 104), (140, 102, 130), (172, 136, 158))
BENT = ((112, 108, 70), (146, 138, 90), (178, 168, 114))
EARTH = ((62, 52, 44), (84, 70, 56), (106, 90, 70), (128, 110, 86))
GORSE = ((34, 44, 28), (50, 64, 34), (70, 86, 40), (96, 110, 48))
BLOOM = ((206, 160, 44), (240, 206, 84))
STREAM = ((12, 26, 40), (18, 38, 56), (28, 56, 78), (44, 80, 102), (74, 114, 134), (124, 164, 178), (186, 214, 220), (232, 242, 242))
HAZE = (148, 164, 182)
MIST = (190, 200, 210)
CLOUD = ((132, 150, 168), (144, 161, 177), (157, 173, 187), (171, 186, 198), (186, 199, 208), (202, 212, 218))
WIDE = 1.9                                              # a puff is this much wider than it is tall


BEHIND = M.RIDGE + 1                                    # the pines by the way in stand in front of the ridge down to this row


def at(tx, ty):
    """The mark at a tile, for the ground: the ridge goes on behind the wood."""
    m = M.at(tx, ty)
    return "b" if m == "T" and 18 <= ty < BEHIND else m


def mark(x, y):
    return at(x // TILE, y // TILE)


def share(x, y, kinds):
    """How much of the ground round a pixel is of these kinds, 0 to 1, blended across the tiles' edges."""
    fx, fy = (x + .5) / TILE - .5, (y + .5) / TILE - .5
    x0, y0 = int(fx // 1), int(fy // 1)
    tx, ty = fx - x0, fy - y0
    return ((at(x0, y0) in kinds) * (1 - tx) * (1 - ty) + (at(x0 + 1, y0) in kinds) * tx * (1 - ty)
            + (at(x0, y0 + 1) in kinds) * (1 - tx) * ty + (at(x0 + 1, y0 + 1) in kinds) * tx * ty)


# --- the moor -------------------------------------------------------------------------------------------------------------
MEADOW = [pygame.image.load(str(OUT.parent / "grassland" / f"meadow{i}.png")) for i in range(4)]


def clump(x, y, cell=8):
    """The nearest cushion of heather: (how far off its middle is, how big it is, its middle, and a number of its own)."""
    cx, cy = x // cell, y // cell
    best = None
    for gx in (cx - 1, cx, cx + 1):
        for gy in (cy - 1, cy, cy + 1):
            px, py = (gx + .15 + noise(gx, gy, 402) * .7) * cell, (gy + .15 + noise(gx, gy, 403) * .7) * cell
            size = 3.6 + noise(gx, gy, 410) * 2.6
            d = hypot(x + .5 - px, (y + .5 - py) * 1.25)
            if best is None or d - size < best[0] - best[1]:
                best = d, size, px, py, gx * 57 + gy
    return best


def moor(x, y, road=0.0):
    """Thin grass with heather over it, thickest away from the road, and pale bent grass standing in the wind."""
    tile = MEADOW[int(noise(x // TILE, y // TILE, 50) * 4)]
    colour = mix(tile.get_at((x % TILE, y % TILE))[:3], HEATH, .46)
    if smooth(x, y, 40, 406) > .55:
        colour = mix(colour, (70, 78, 62), .3)                         # damp ground, in the dips
    thick = smooth(x, y, 46, 401) * .62 + smooth(x, y, 13, 402) * .38 - road * .5
    if thick > .47:
        d, size, px, py, seed = clump(x, y)
        if d < size * min(1, (thick - .47) * 9):                       # a cushion of it, lit on its upper left
            tone = 2.5 - ((x - px) * .8 + (y - py) * 1.2) / size * 1.15 + (noise(x, y, 405) - .5) * 1.7 + (noise(seed, 1, 404) - .5) * 1.1
            green = noise(seed, 2, 404) > .8
            return mix(ramp(GORSE, tone), HEATH, .3) if green else ramp(HEATHER, tone)
        colour = mix(colour, HEATHER[0], .34 if thick > .55 else .16)
    if noise(x // 2, y // 5, 407) > .93 and noise(x, y, 408) > .35:
        colour = ramp(BENT, noise(x, y // 3, 409) * 3)
    return colour


def paving(x, y, along_y):
    """The Order's slabs, sunk and split, with the grass of a hundred years between them."""
    a, b = (y, x) if along_y else (x, y)
    near = []
    for gx in range(a // 13 - 1, a // 13 + 2):
        for gy in range(b // 10 - 1, b // 10 + 2):
            pa, pb = (gx + .2 + noise(gx, gy, 411) * .6 + (gy % 2) * .4) * 13, (gy + .25 + noise(gx, gy, 416) * .5) * 10
            near.append((abs(a + .5 - pa) / 13 + abs(b + .5 - pb) / 10 + hypot((a - pa) / 13, (b - pb) / 10), pa, pb, gx, gy))
    near.sort()
    (d1, pa, pb, slab, row), (d2, *_) = near[:2]
    gone = noise(slab, row, 412)
    if gone > .84:                                                      # this one has been carried off for a doorstep
        return ramp(EARTH, 1.0 + noise(x // 2, y // 2, 413) * 1.8) if gone > .93 else moor(x, y, 1)
    if d2 - d1 < .2:
        return moor(x, y, 1) if noise(x // 2, y // 2, 414) > .4 else ramp(EARTH, noise(x, y, 415) * 1.6)
    px, py = (pb, pa) if along_y else (pa, pb)
    tone = 3.7 + (noise(slab, row, 418) - .5) * 1.0 - (d2 - d1 < .42) * ((x - px + y - py) * .13) + (noise(x, y, 417) - .5) * .5
    colour = ramp(STONE, tone)
    if smooth(x, y, 7, 419) > .7:
        colour = mix(colour, ramp(LICHEN, noise(x, y, 420) * 2.4), .42)
    return colour


ROADS = "=D"


def ground_here(x, y):
    """The moor, and the road where it goes over it: its edges broken, and a strip of bare earth along them."""
    road = share(x, y, ROADS)
    if road:
        worn = road + (smooth(x, y, 9, 421) - .5) * .5 + (noise(x // 3, y // 3, 422) - .5) * .18
        if worn > .5:
            tx, ty = x // TILE, y // TILE
            up = 40 <= tx <= 42 and (ty > 26 or 11 < ty < 15 or 20 < ty < 25)
            return paving(x, y, up)
        if worn > .34:
            return ramp(EARTH, .8 + noise(x // 2, y // 2, 423) * 2.2)
    return moor(x, y, min(1, road * 1.5))


# --- the air ----------------------------------------------------------------------------------------------------------------
def valley(x, y):
    """The country a long way down: fields and woods the size of a thumbnail, a thread of river, and all of it blue."""
    wood = smooth(x, y * 1.5, 12, 431) + (noise(x // 2, y // 2, 432) - .5) * .16
    field = noise((x + y // 3) // 9, (y - x // 5) // 5, 433)
    if wood > .6:
        colour = mix((40, 62, 62), (58, 82, 72), noise(x, y, 434))
    else:
        colour = ((108, 118, 74), (128, 126, 80), (94, 112, 78), (142, 134, 92))[int(field * 3.99)]
        if (x + y // 3) % 9 == 0 or (y - x // 5) % 5 == 0:
            colour = mix(colour, (52, 70, 62), .4)                      # hedges
    river = y - (31.5 * TILE + 16 * sin(x / 47) + 7 * sin(x / 19 + 2))
    if abs(river) < 1.3:
        colour = (186, 206, 214)
    return mix(colour, HAZE, .6 + smooth(x, y * 2, 40, 435) * .16)


def foot_of(tx, ty):
    """The row just under the cliff this column falls from, above this tile of air, or None if there isn't one."""
    y = ty
    while y > 0 and at(tx, y) == "V":
        y -= 1
    return y + 1 if at(tx, y) in "bBwX" else None


def heaps(puffs):
    """Puffs of cloud by the 16 px square they show in, the ones further back first."""
    found = {}
    for puff in sorted(puffs, key=lambda puff: puff[1]):
        cx, cy, r = puff
        for ty in range(int((cy - r * 1.2) // TILE), int((cy + r * 1.2) // TILE) + 1):
            for tx in range(int((cx - r * 2.2) // TILE), int((cx + r * 2.2) // TILE) + 1):
                found.setdefault((tx, ty), []).append(puff)
    return found


def bank():
    """The cloud that lies along the foot of every cliff, and in places up against the side of one, so that nobody can
    see where the rock stops."""
    puffs = []
    for ty in range(1, ROWS):
        for tx in range(-1, COLS + 1):
            if at(tx, ty) != "V":
                continue
            some = lambda n, k: noise(tx * 5 + n, ty * 7 + k, 437)
            if at(tx, ty - 1) != "V":
                foot = ty * TILE + (15 if at(tx, ty - 1) == "w" else 2)
                swell = smooth(tx * TILE, ty, 52, 438)                              # heaped up here, and thin there
                puffs.append((tx * TILE + some(0, 1) * 16, foot + 2 + some(0, 2) * 4, (5 if at(tx, ty - 1) == "w" else 6) + swell * 8 * (.5 + some(0, 3))))
                puffs.append((tx * TILE + some(1, 1) * 16, foot + 8 + some(1, 2) * 6, 5 + some(1, 3) * 6))
                if some(0, 4) < swell:
                    puffs.append((tx * TILE + some(0, 5) * 16, foot + 16 + some(0, 6) * 10, 3 + some(0, 7) * 5))
            if at(tx + 1, ty) in "BbG" and smooth(tx, ty * TILE, 46, 443) > .56:
                puffs.append(((tx + 1) * TILE - 12 + some(1, 8) * 6, ty * TILE + some(1, 9) * 16, 5 + some(1, 10) * 5))
    for n in range(9):                                                        # and where the stream goes over into it
        puffs.append((GORGE[0] + (n % 2) * (GORGE[1] - GORGE[0]) + (noise(n, 1, 444) - .5) * 26, 32 * TILE - 2 + n * 3.4, 6 + noise(n, 2, 444) * 5))
    return puffs


def tufts():
    """And the odd one, out over the valley, with nothing under it for a long way."""
    puffs = []
    for n in range(15):
        x, y = noise(n, 1, 439) * 36 * TILE, (19.5 + noise(n, 2, 439) * 14) * TILE
        long = 14 + noise(n, 3, 439) * 34
        for k in range(7):
            along = noise(n, 4 + k, 439) - .5
            puffs.append((x + along * long * 2, y + (noise(n, 14 + k, 439) - .5) * 5, (3 + noise(n, 24 + k, 439) * 4) * (1.2 - abs(along) * 1.5)))
    return puffs


GORGE = min(x for x, _ in M.marks("G")) * TILE, (max(x for x, _ in M.marks("G")) + 1) * TILE
BANK, TUFTS = heaps(bank()), heaps(tufts())


def under_cloud(colour, x, y, puffs, thick=1.0):
    """What is behind these puffs, with them in front of it: round and lit from the upper left on top, and nothing much below."""
    for cx, cy, r in puffs.get((x // TILE, y // TILE), ()):
        dx, dy = (x + .5 - cx) / (r * WIDE), (y + .5 - cy) / r
        if dx * dx + dy * dy <= 1 + (smooth(x, y, 5, 440) - .5) * .5:
            solid = 1.0 if dy < -.2 else max(0.0, 1 - (dy + .2) * .95)
            colour = mix(colour, ramp(CLOUD, 2.6 - dx * .8 - dy * 1.9 + (noise(x, y, 442) - .5) * .4), solid * thick)
    return colour


def air(x, y):
    colour = valley(x, y)
    haze = lambda tx, ty: max(0, 1 - (y - foot_of(tx, ty) * TILE) / 56) if at(tx, ty) == "V" and foot_of(tx, ty) is not None else 0
    tx, k = int((x + .5) / TILE - .5), ((x + .5) / TILE - .5) % 1
    colour = mix(colour, MIST, (haze(tx, y // TILE) * (1 - k) + haze(tx + 1, y // TILE) * k) * .5)       # what hangs about the bank
    if any(hypot((x - 8 - cx) / WIDE, y - 15 - cy) < r for cx, cy, r in TUFTS.get(((x - 8) // TILE, (y - 15) // TILE), ())):
        colour = mix(colour, (74, 98, 112), .3)                               # its shadow, on somebody's field
    return under_cloud(under_cloud(colour, x, y, TUFTS, .8), x, y, BANK)


# --- rock ---------------------------------------------------------------------------------------------------------------------
def rock_top(x, y):
    return mix(PM._top_rock(x, y), PM.ROCK[7], .08)


def run(tx, ty):
    """The first and last rows of the face this tile is in."""
    top = bottom = ty
    while top > 0 and at(tx, top - 1) == "b":
        top -= 1
    while bottom + 1 < ROWS and at(tx, bottom + 1) == "b":
        bottom += 1
    return top, bottom


def across(x, ty, of):
    """What `of` says of the cliff in this column, run together with what it says of the next one, so that where a
    cliff's foot steps up or down its shadow and its mist don't stop along a line. None is no cliff at all."""
    tx, k = x // TILE, (x % TILE + .5) / TILE - .5
    here, there = of(tx, ty), of(tx + (1 if k > 0 else -1), ty) if at(tx + (1 if k > 0 else -1), ty) == "b" else None
    return here if there is None else here + (there - here) * abs(k)


def fog(tx, ty, y):
    """How deep in the cloud a cliff is here: only where there is nothing under it."""
    bottom = run(tx, ty)[1]
    return max(0, (y - (bottom + 1) * TILE + 26) / 26) * .4 if at(tx, bottom + 1) == "V" else 0


def face(x, y):
    tx, ty = x // TILE, y // TILE
    top, bottom = run(tx, ty)
    lip = PM.lip(x, top * TILE)
    if y < lip - 1:
        return rock_top(x, y) if at(tx, top - 1) in "B" else ground_here(x, y)
    if y < lip:
        return ramp(PM.ROCK, 5.6)
    colour = PM.face_colour(x, y, top * TILE, round(across(x, ty, lambda tx, ty: run(tx, ty)[1] + 1) * TILE))
    if smooth(x, y * .5, 17, 441) > .66:
        colour = mix(colour, (96, 78, 92), .22)                         # where the rock runs to purple
    if at(tx - 1, ty) not in "bBG123^" and x % TILE < 2:
        colour = mix(colour, PM.ROCK[6], .45)
    return mix(colour, MIST, across(x, ty, lambda tx, ty: fog(tx, ty, y)))


# --- drystone -------------------------------------------------------------------------------------------------------------------
def stones(x, y, tone, seed=451):
    """Whatever fitted, course on course."""
    row = y // 4
    shift = int(noise(row, 1, seed) * 9)
    block = (x + shift) // 7
    u, v = (x + shift) % 7, y % 4
    tone += (noise(block, row, seed + 1) - .5) * 1.6 - (u == 6) * 1.5 - (v == 3) * 1.2 + (v == 0) * .5
    colour = ramp(STONE, tone)
    if noise(x // 2, y // 2, seed + 2) > .84:
        colour = mix(colour, ramp(LICHEN, noise(x, y, seed + 3) * 2.6), .5)
    return colour


def wall(x, y):
    """Waist high, built without mortar, a row of stones on edge along its top."""
    tx, ty, u, v = x // TILE, y // TILE, x % TILE, y % TILE
    side, other = at(tx - 1, ty) in "wl", at(tx + 1, ty) in "wl"
    over, under = at(tx, ty - 1) in "w", at(tx, ty + 1) in "w"
    if side or other or not (over or under):                             # running east and west
        reach = (0 if side or over or under else 3), (TILE if other or over or under else TILE - 3)
        if not reach[0] <= u < reach[1] or v < 2 + noise(x // 4, ty, 454) * 1.8:
            return None
        if v < 7:                                                        # the stones on edge
            lean = (x + v // 2) % 5
            return ramp(STONE, 5.0 - lean * .55 - (v < 3) * .4 + (noise((x + v // 2) // 5, ty, 455) - .5) * 1.4)
        if v == 15 and not under:
            return mix(ground_here(x, y), SHADE, .5)
        return stones(x, y, 3.0 - (v - 7) * .12)
    if not 3 <= u < 13:                                                  # and going away from us
        return mix(ground_here(x, y), SHADE, .42) if u in (13, 14) else None
    inner = u - 3                                                         # two stones wide, and none of them the same length
    half = inner >= 4 + round(noise(y // 9, tx, 453) * 2)
    row = (y + half * 4) // 7
    v = (y + half * 4) % 7
    tone = 4.5 - half * 1.1 + (noise(row, half, 456) - .5) * 1.6 - (v == 6) * 1.9 + (v == 0) * .5 - (inner == 9) * 1.0
    colour = ramp(STONE, tone)
    return mix(colour, ramp(LICHEN, noise(x, y, 452) * 2.6), .5) if noise(x // 2, y // 2, 457) > .84 else colour


def tumbled(x, y):
    """The same wall where a sheep has been over it."""
    cx, cy = x // 6, y // 5
    px, py = cx * 6 + 1.5 + noise(cx, cy, 457) * 3, cy * 5 + 1.5 + noise(cx, cy, 458) * 2
    d = hypot(x + .5 - px, (y + .5 - py) * 1.2)
    if y % TILE > 5 and noise(cx, cy, 459) > .42 and d < 2.7:
        return ramp(STONE, 4.4 - (x - px + y - py) * .6 + (noise(cx, cy, 460) - .5))
    return None


# --- the gorge ---------------------------------------------------------------------------------------------------------------------
FALLS, OVER = 21 * TILE, 32 * TILE                                         # where it comes down the ridge to, and goes over the edge


def banks(y):
    """The stream's edges at this height."""
    return GORGE[0] + 30 + 3.5 * sin(y / 23 + 1) + smooth(y, 0, 11, 471) * 5, GORGE[1] - 27 + 3.5 * sin(y / 29 + 4) - smooth(y, 1, 11, 472) * 5


def in_stream(x, y):
    left, right = banks(y)
    narrow = 5 if y < FALLS else max(0, 5 - (y - FALLS) * .45)               # it spreads, once it has landed
    return left + narrow <= x < right - narrow


def gorge(x, y):
    """Two walls of rock going down to a stream, one in the light and one not. The ridge's face is behind the falls."""
    if y >= OVER + 5:
        return mix(air(x, y), MIST, max(0, 1 - abs(x - sum(GORGE) / 2) / 46) * .7)
    left, right = banks(y)
    if y < FALLS:
        top = 17 * TILE
        colour = rock_top(x, y) if y < PM.lip(x, top) else PM.face_colour(x, y, top, FALLS)
        return mix(colour, STREAM[1], .3) if left - 3 < x < right + 3 else colour
    if left <= x < right:
        return ramp(STREAM, 1.0 + noise(x // 3, y // 3, 473))
    west = x < left
    from_top = x - GORGE[0] if west else GORGE[1] - 1 - x
    deep = (left - GORGE[0]) if west else (GORGE[1] - right)
    ragged = 2 + wave(y, 2.2 if west else 5.0, 1.6) + noise(y // 2, west, 474) * 1.5
    if from_top < ragged:
        return ground_here(x, y) if from_top < ragged - 1.2 else ramp(PM.ROCK, 5.6 if not west else 4.6)
    t = (from_top - ragged) / max(1, deep - ragged)
    ledge = (from_top + round(wave(y, 7, 1.5) + noise(y // 6, west, 475) * 3)) % 9
    tone = (3.0 if west else 4.5) - t * 2.3 + (ledge < 2) * .9 - (ledge > 6) * .7 + (noise(x // 2, y // 3, 476) - .5) * .9
    colour = ramp(PM.ROCK, tone)
    if ledge < 3 and noise(x // 2, y // 2, 477) > .7:
        colour = ramp(PM.MOSS, 1 + noise(x, y, 478) * 1.6 - t)
    return mix(mix(colour, STREAM[2], t * .28), MIST, max(0, (y - OVER + 22) / 28) * .8)


def abutment(x, y):
    """The stone ends of the bridge, a tile deep each side: deck, parapet, and the pier going down into the gorge."""
    tx, v = x // TILE, y - 24 * TILE
    if tx not in (57, 62) or not 6 <= v < 5 * TILE:
        return None
    if v < TILE or 3 * TILE <= v < 3 * TILE + 9:                            # the parapets
        low = 6 if v < TILE else 3 * TILE
        k = v - low
        return ramp(STONE, 5.2 - (x % 5) * .3 + (noise(x // 5, tx, 481) - .5)) if k < 4 else stones(x, y, 3.2 - (k - 4) * .1, 482)
    if v < 3 * TILE:
        return paving(x, y, False)
    k = v - 3 * TILE - 9
    if k > 18 + noise(x // 3, tx, 483) * 5:
        return None
    return mix(stones(x, y, 2.7 - k * .07, 484), STREAM[1], min(.5, k / 40))


# --- the stair --------------------------------------------------------------------------------------------------------------------------
STAIR = (min(x for x, _ in M.STAIR) * TILE, min(y for _, y in M.STAIR) * TILE, (max(x for x, _ in M.STAIR) + 1) * TILE,
         (max(y for _, y in M.STAIR) + 1) * TILE)


def stair(x, y):
    """Straight up the scarp, sixteen steps to a flight, with a kerb down either side."""
    x0, y0, x1, y1 = STAIR
    u, v = x - x0, y - y0
    if u < 3 or x1 - 1 - x < 3:
        lit = u < 3
        return ramp(STONE, (4.8 if lit else 3.0) - (u if lit else 2 - (x1 - 1 - x)) * .5 - (v % 12 == 11) * 1.2 + (noise(u, v // 12, 491) - .5))
    k, step = v % 6, v // 6
    tread = (u + int(noise(step, 0, 492) * 13)) // 13
    joint = (u + int(noise(step, 0, 492) * 13)) % 13 == 12
    middle = 1 - min(1, abs(u - (x1 - x0) / 2) / 20)
    tone = (4.7 + middle * .7 - (k == 0) * -.6 if k < 4 else 2.1 if k == 4 else 1.2) + (noise(tread, step, 493) - .5) * .8 - joint * 1.2 * (k < 4)
    tone += (noise(x, y, 494) - .5) * .4
    colour = ramp(STONE, tone)
    if smooth(x, y, 6, 495) > .74 - (abs(u - 24) > 15) * .14 and k < 4:
        colour = mix(colour, ramp(PM.MOSS, noise(x, y, 496) * 2.6), .5)
    return colour


# --- all of it ------------------------------------------------------------------------------------------------------------------------------
# The rock stands back round each of the towers, in a hollow as deep as this in the middle, for it to have some ground of its own.
HOLLOW, DEEP = 60, 15


def hollow(x, y):
    """How much further back the rock is here, and how far this is from the middle of the hollow, -1 to 1."""
    for tx, ty in M.DOOR.values():
        up = ty * TILE - y                                                 # how far above the foot of the rock
        n = (x + .5 - tx * TILE - 8 + (smooth(7, y, 9, 512) - .5) * 9) / HOLLOW          # its sides aren't straight
        if abs(n) < 1 and 0 < up < 6 * TILE:
            deep = DEEP * (1 - n ** 4) ** .5 + (smooth(x, 5, 6, 511) - .5) * 4 * (1 - n * n)
            return max(0, round(deep * min(1, (6 * TILE - up) / (2 * TILE)))), n
    return 0, 0


def in_the_hollow(x, y, deep, n):
    if mark(x, y + deep) not in "bB":                                      # the ground, in the shade of what stands round it
        back = 0
        while back < 14 and mark(x, y - back + hollow(x, y - back)[0]) not in "bB":
            back += 1
        side = max(0, abs(n) - .78) * 1.6 * (1.3 if n < 0 else .6)
        return mix(moor(x, y), SHADE, min(.62, .5 * (1 - back / 14) + side + .1))
    colour = under_the_cloud(x, y + deep)
    lean = n ** 3                                                          # its left side is turned from the light, and its right side to it
    tx, ty = x // TILE, (y + deep) // TILE
    if at(tx, ty) == "b":                                                  # (the top of the rock is in the same light as ever)
        down = y + deep - PM.lip(x, run(tx, ty)[0] * TILE)
        edge = min(1, (1 - abs(n)) / .12) * max(0, min(1, down / 6))
        colour = mix(colour, SHADE, max(0, .18 - lean * .34) * edge) if lean < .5 else mix(colour, PM.ROCK[6], (lean - .5) * .4 * edge)
    return colour


def ground_pixel(x, y):
    deep, n = hollow(x, y)
    colour = in_the_hollow(x, y, deep, n) if deep else under_the_cloud(x, y)
    return under_cloud(colour, x, y, BANK) if mark(x, y) in "BbTG" else colour


def under_the_cloud(x, y):
    m = mark(x, y)
    tx, ty, u = x // TILE, y // TILE, x % TILE
    if m in "Bb" and u < 10:                                              # no edge of the mountain is straight
        ragged = 2.5 + wave(y, 6.1, 2.6) + noise(y // 2, tx, 497) * 2.4
        if at(tx - 1, ty) == "V":
            ragged = max(0, 4.5 + (smooth(3, y, 9, 503) - .5) * 11 + noise(y // 2, tx, 497) * 1.6)
            if u < ragged:
                return air(x, y)
            colour = face(x, y) if m == "b" else rock_top(x, y)
            return mix(colour, PM.ROCK[7], max(0, .5 - (u - ragged) * .2))
        if at(tx - 1, ty) in ".=" and m == "B":
            if u < ragged:
                return ground_here(x, y)
            if u < ragged + 2:
                return ramp(PM.ROCK, 6.2 - (u - ragged) * .6)
    if m == "T" and at(tx - 1, ty) == "V":                                # the wood stands on the edge of something as well
        ragged = max(0, 4.5 + (smooth(3, y, 9, 503) - .5) * 11 + noise(y // 2, tx, 497) * 1.6)
        rock = 3 + smooth(9, y, 6, 505) * 5
        if at(tx - 1, ty - 1) == "w" and u < 12 + smooth(9, y, 4, 509) * 4:                 # the face under the wall runs on to it
            return PM.face_colour(x, y, ty * TILE - 6, (ty + 1) * TILE + 4) if y % TILE < 14 else air(x, y)
        if u < ragged:
            return air(x, y)
        if u < ragged + rock:
            return ramp(PM.ROCK, 6.4 - (u - ragged) * .7 + (noise(x // 2, y // 2, 506) - .5) * 1.6)
    if m == "V":
        if at(tx, ty - 1) == "w" and y % TILE < 14:                       # the wall stands on the edge of something
            return under_cloud(PM.face_colour(x, y, ty * TILE - 6, (ty + 1) * TILE + 4), x, y, BANK)
        return air(x, y)
    if m in "GpD":
        return abutment(x, y) or gorge(x, y)
    if m == "B":
        colour = rock_top(x, y)
        tx, u = x // TILE, x % TILE
        if at(tx - 1, y // TILE) not in "BbG" and u < 3:
            return mix(colour, PM.ROCK[7], .4)
        if at(tx + 1, y // TILE) not in "BbG" and u > 12:
            return mix(colour, SHADE, .4)
        return colour
    if m == "b":
        return face(x, y)
    if m == "^":
        return stair(x, y)
    if m == "w":
        return wall(x, y) or (air(x, y) if at(x // TILE, y // TILE + 1) == "V" and y % TILE > 15 else ground_here(x, y))
    if m == "l":
        return tumbled(x, y) or ground_here(x, y)
    if m == "T":
        inside = share(x, y, "T") + (smooth(x, y, 7, 504) - .5) * .5              # the moor runs in under the first of the trees
        if ty == BEHIND:
            inside -= .35
        return mix(ground_here(x, y), P.forest_floor(x, y), max(0, min(1, (inside - .5) * 1.5)))
    if m == "c":                                                          # trodden to mud, with straw thrown down on it
        straw = noise(x // 3, y, 498)
        v, worn = y % TILE, 3 + smooth(x, y, 5, 501) * 7 + noise(x, y, 502) * 2
        if (at(tx - 1, ty) != "c" and u < worn or at(tx + 1, ty) != "c" and TILE - 1 - u < worn or at(tx, ty - 1) != "c" and v < worn * .6
                or at(tx, ty + 1) != "c" and TILE - 1 - v < worn * .6):
            return ground_here(x, y)
        return ramp(((120, 98, 52), (158, 132, 70), (190, 164, 94)), noise(x, y, 499) * 3) if straw > .72 else ramp(EARTH, .4 + smooth(x, y, 6, 500) * 2.6)
    colour = ground_here(x, y)
    if at(x // TILE, y // TILE - 1) in "bB" and at(x // TILE, y // TILE) not in "X":
        v = y % TILE
        colour = mix(colour, SHADE, max(0, 6 + wave(x, 3.3, 2) - v) * .055)   # the shade at the foot of the ridge
    return colour


def _band(x0, x1):
    out = bytearray()
    for y in range(H):
        for x in range(x0, x1):
            out += bytes(ground_pixel(x, y)[:3])
    return bytes(out)


@contextmanager
def our_trees():
    """Point the towpath's woods at this map while they grow."""
    saved = {name: getattr(P, name) for name in ("M", "COLS", "ROWS", "W", "H")}
    P.M = SimpleNamespace(MAP=M.MAP, at=M.at, WET="", marks=M.marks)
    P.COLS, P.ROWS, P.W, P.H = COLS, ROWS, W, H
    try:
        yield
    finally:
        for name, value in saved.items():
            setattr(P, name, value)


def trees(g):
    """The wood they come out of: dark further in, and the first of it standing about on the moor by itself. Returns the same
    ground without them, but in their shade, and where they are."""
    bare = g.copy()
    with our_trees():
        far = P.woods_depth()
        P.M.at = lambda tx, ty: "." if far.get((tx, ty)) == 1 or ty <= BEHIND else M.at(tx, ty)     # no roof over the ones at the edge
        P.at, whole = (lambda tx, ty: P.M.at(max(0, min(COLS - 1, tx)), max(0, min(ROWS - 1, ty)))), P.at
        try:
            P.roof(g, P.woods_depth(), set())
        finally:
            P.M.at, P.at = M.at, whole
        floor, pool = g.copy(), PW.pine_pool()
        young = [pool[3, name, n][0] for name in ("fir", "moss") for n in range(2)]
        placed = [tree for tree in P.place_trees(pool, young, P.tree_ground()) if tree[0] > BEHIND * TILE + 6]
        P.draw_trees(g, far, placed, set())
        under_them(floor, bare)
    grown = lambda x, y: 0 <= x < W and 0 <= y < H and g.get_at((x, y)) != bare.get_at((x, y))
    under = [(x, y) for y in range(17 * TILE, H) for x in range(92 * TILE, W)
             if not grown(x, y) and (grown(x - 3, y - 2) or grown(x - 6, y - 4))]
    for x, y in under:                                                        # their shade, to the lower right
        for ground in (g, floor):
            ground.set_at((x, y), mix(ground.get_at((x, y))[:3], SHADE, .3))
    keys = {id(tree): key for key, (tree, _) in pool.items()}
    placed = [(foot, left, keys[id(tree)]) for foot, left, tree in placed]
    PW.shade_the_feet(floor, placed)
    return floor, placed


LITTER = ((46, 40, 42), (62, 52, 50), (80, 68, 60), (100, 86, 72))


def under_them(floor, bare):
    """The living pines are greyer than the painted ones and let more light through: so the roof of needles is grey as well,
    and there are dead ones to be seen on the ground."""
    for y in range(BEHIND * TILE, H):
        for x in range(92 * TILE, W):
            if M.at(x // TILE, y // TILE) != "T":
                continue
            colour = floor.get_at((x, y))[:3]
            grey = sum(colour) / 3
            if colour != bare.get_at((x, y))[:3]:
                floor.set_at((x, y), mix(colour, (grey * .92, grey * .98, grey * 1.04), .6))
            elif grey < 64:
                fallen = ramp(LITTER, smooth(x, y, 7, 507) * 2.4 + noise(x // 2, y, 508) * 1.6)
                floor.set_at((x, y), mix(colour, fallen, min(1, (64 - grey) / 24) * .75))


def boulder(g, tx, ty):
    seed = tx * 7 + ty * 13
    cx, cy = tx * TILE + 8 + (noise(seed, 1, 501) - .5) * 3, ty * TILE + 9
    rx, ry = 6.2 + noise(seed, 2, 501) * 1.6, 4.8 + noise(seed, 3, 501) * 1.4
    for y in range(ty * TILE, (ty + 1) * TILE):
        for x in range(tx * TILE, (tx + 1) * TILE):
            d = hypot((x + .5 - cx) / rx, (y + .5 - cy) / ry) + (noise(x // 2, y // 2, seed) - .5) * .16
            if d <= 1:
                tone = 3.9 - (x - cx) / rx * 1.5 - (y - cy) / ry * 1.3 + (noise(x, y, seed + 1) - .5) * .6
                colour = ramp(PM.ROCK, tone)
                if y < cy - 1 and noise(x // 2, y // 2, seed + 2) > .6:
                    colour = mix(colour, ramp(LICHEN, noise(x, y, seed + 3) * 2.6), .55)
                g.set_at((x, y), colour)
            elif hypot((x + .5 - cx - 2) / rx, (y + .5 - cy - 3) / ry) <= 1:
                g.set_at((x, y), mix(g.get_at((x, y))[:3], SHADE, .42))


def gorse(g, tx, ty):
    seed = tx * 5 + ty * 11
    clumps = [(tx * TILE + 3 + noise(seed, n, 511) * 10, ty * TILE + 5 + noise(seed, n, 512) * 6, 3.0 + noise(seed, n, 513) * 2) for n in range(6)]
    for y in range(ty * TILE, (ty + 1) * TILE):
        for x in range(tx * TILE, (tx + 1) * TILE):
            best = min(((hypot(x + .5 - cx, (y + .5 - cy) * 1.15) - r, cx, cy, r) for cx, cy, r in clumps))
            if best[0] <= (noise(x, y, seed) - .5) * 1.4:
                _, cx, cy, r = best
                tone = 2.0 - (x - cx + y - cy) / r * .9 + (noise(x, y, seed + 1) - .5) * 1.2
                bloom = noise(x // 2, y // 2, seed + 2) > .74 and tone > 1.4
                g.set_at((x, y), BLOOM[noise(x, y, seed + 3) > .5] if bloom else ramp(GORSE, tone))
            elif min(hypot(x - 1.5 - cx, (y - 2 - cy) * 1.15) - r for cx, cy, r in clumps) <= 0:
                g.set_at((x, y), mix(g.get_at((x, y))[:3], SHADE, .4))


def slide(g):
    """The mountain, come down across the road: boulders the size of carts, and it goes on under them."""
    tiles = M.SLIDE
    x1 = (max(x for x, _ in tiles) + 1) * TILE
    top, bottom = min(y for _, y in tiles) * TILE, (max(y for _, y in tiles) + 1) * TILE
    rocks = []
    for n in range(46):
        r = 5 + noise(n, 1, 521) ** 2 * 11
        px = noise(n, 2, 521) * (x1 - r - 3)
        py = top + 4 + noise(n, 3, 521) * (bottom - top - r)
        rocks.append((py + r * .8, px, py, r, n))
    for _, px, py, r, n in sorted(rocks):
        for y in range(max(0, int(py - r)), min(bottom, int(py + r) + 3)):
            for x in range(max(0, int(px - r)), min(x1, int(px + r) + 3)):
                d = hypot((x + .5 - px) / r, (y + .5 - py) / (r * .82)) + (noise(x // 3, y // 3, 530 + n) - .5) * .2
                if d <= 1:
                    facet = noise(int((x - px) * .5 + (y - py) * .3) // 3, n, 522)
                    tone = 4.0 - (x - px) / r * 1.4 - (y - py) / r * 1.5 + (facet - .5) * 1.1 + (noise(x, y, 523) - .5) * .4
                    g.set_at((x, y), ramp(PM.ROCK, tone))
                elif hypot((x - 1.5 - px) / r, (y - 2.5 - py) / (r * .82)) <= 1:
                    g.set_at((x, y), mix(g.get_at((x, y))[:3], SHADE, .5))


def paint_ground():
    bands = [(x, min(W, x + 128)) for x in range(0, W, 128)]
    g = pygame.Surface((W, H), pygame.SRCALPHA)
    with ProcessPoolExecutor(8) as others:
        for (x0, x1), pixels in zip(bands, others.map(_band, *zip(*bands))):
            g.blit(pygame.image.frombuffer(pixels, (x1 - x0, H), "RGB"), (x0, 0))
    floor, placed = trees(g)
    for ground in (g, floor):
        for tx, ty in sorted(M.marks("o")):
            boulder(ground, tx, ty)
        for tx, ty in sorted(M.marks("g")):
            gorse(ground, tx, ty)
        slide(ground)
    return g, floor, placed


# --- the stream ----------------------------------------------------------------------------------------------------------------------------
def stream_colour(x, y, f):
    left, right = banks(y)
    if y < FALLS:
        left, right = left + 5, right - 6
    side = min(x - left, right - 1 - x)
    if y < FALLS or y >= OVER - 2:                                            # falling, in ropes
        fall = (y * 1.0 - f * 8) % 48
        rope = noise(x // 2, int(fall // 6), 541) * .6 + noise(x, int((y - f * 8) % 48 // 3), 542) * .4
        tone = 4.0 + rope * 3.4 - (side < 1.5) * 1.6
        if y >= OVER + 5:
            return (*ramp(STREAM, tone), max(0, round(230 * (1 - (y - OVER - 5) / 44))))
        return (*ramp(STREAM, tone), 255)
    if y < FALLS + 9:                                                         # and landing
        boil = noise(x // 2, (y + f * 3) // 2, 543 + f)
        return (*ramp(STREAM, 4.4 + boil * 3.4 - (y - FALLS) * .16), 255)
    lane = x + round(1.6 * sin(y * .16))
    run_ = noise(lane // 2, int((y + noise(lane // 2, 0, 547) * 30 - f * 5) % 30 // 7), 544)
    tone = 1.7 + smooth(x, y, 8, 545) * 1.4 + (run_ > .8) * 1.2 + (run_ > .93) * 1.8
    if side < 2 + noise((y - f * 5) % 30 // 4, x > (left + right) / 2, 546) * 1.6:
        tone += 2.0                                                           # white along the rocks
    return (*ramp(STREAM, tone), 255)


def stream(f):
    s = pygame.Surface((W, H), pygame.SRCALPHA)
    s.fill((0, 0, 0, 0))
    top = 17 * TILE
    for y in range(top, H):
        for x in range(*GORGE):
            if in_stream(x, y) and (y >= PM.lip(x, top)) and not (mark(x, y) in "GpD" and abutment(x, y)):
                s.set_at((x, y), stream_colour(x, y, f))
    return pygame.image.tobytes(s, "RGBA")


# --- what stands on it -----------------------------------------------------------------------------------------------------------------------
TIMBER = OAK
BRASS = ((70, 48, 26), (112, 78, 34), (160, 116, 50), (206, 160, 76), (240, 208, 128), (255, 242, 200))
GLASS = ((70, 92, 110), (112, 144, 160), (166, 196, 204), (222, 238, 238))
FIRE = ((190, 84, 30), (238, 146, 48), (255, 204, 102), (255, 240, 190))
ROPE = ((92, 74, 48), (138, 114, 74), (180, 154, 104))
put, surface, soft_outline = T.put, T.surface, T.soft_outline
TOWER = 88, 114                                       # a tower's picture. Its feet are at the bottom, and it is 5 tiles wide
LANTERN = 88, 58                                      # a lamp's, which is laid over the top of it


def masonry(s, x0, y0, x1, y1, seed, tone=3.6, round_=0.0):
    """Coursed slate, bowed a little if it is a tower's: brightest a third of the way across, and dark round the far side."""
    wide = max(1, x1 - x0)
    for y in range(round(y0), round(y1)):
        row = y // 5
        shift = int(noise(row, 0, seed) * 9)
        for x in range(round(x0), round(x1)):
            t = (x + .5 - x0) / wide
            block, u, v = (x + shift) // 8, (x + shift) % 8, y % 5
            shade = tone - round_ * ((t - .3) ** 2 * 5.2) + (noise(block, row, seed + 1) - .5) * 1.2
            shade += (v == 0) * .45 - (v == 4) * 1.0 - (u == 7) * .9 + (noise(x, y, seed + 2) - .5) * .4
            colour = ramp(STONE, shade)
            if noise(x // 2, y // 2, seed + 3) > .86:
                colour = mix(colour, ramp(LICHEN, noise(x, y, seed + 4) * 2.4), .45)
            put(s, x, y, (*colour, 255))


def plank(s, x0, y0, x1, y1, tone=2.8, seed=600):
    for y in range(y0, y1):
        for x in range(x0, x1):
            along = x if x1 - x0 > y1 - y0 else y
            across = y - y0 if x1 - x0 > y1 - y0 else x - x0
            put(s, x, y, (*ramp(TIMBER, tone - across * .5 + (noise(along // 4, across, seed) - .5) * .9), 255))


ROOM, PARAPET = (21, 39), 34                          # the lantern room, by the ends of its rings, and where its low wall begins
POSTS = (-58, -18, 18, 58)                             # and which way round each of its posts stands, in degrees


def courses(a, v, light, seed, tone, x, y):
    """Slate, laid round and round."""
    row = int(v // 5)
    along = a + noise(row, 0, seed) * 9
    block, u, down = int(along // 8), along % 8, int(v % 5)
    shade = tone - 2.3 + light * 3.1 + (noise(block, row, seed + 1) - .5) * 1.2
    shade += (down == 0) * .45 - (down == 4) * 1.0 - (u >= 7) * .9 + (noise(x, y, seed + 2) - .5) * .4
    colour = ramp(STONE, shade)
    return mix(colour, ramp(LICHEN, noise(x, y, seed + 4) * 2.4), .45) if noise(x // 2, y // 2, seed + 3) > .86 else colour


def slates(a, t, light, x, y, rows, seed):
    """A cone of them. t: how far down it."""
    row, part = divmod(t * rows, 1)
    along = a + (row % 2) * 2
    return ramp(SLATES, .5 + light * 3.4 - (part > .7) * 1.0 + (part < .3) * .35 - (along % 4 < 1) * .5
                + (noise(int(along // 4), int(row), seed) - .5) * .9)


SLATES = ((38, 36, 48), (54, 50, 64), (74, 68, 82), (98, 90, 102), (128, 118, 126), (150, 142, 148))


def see_through(x, y):
    """Whether this pixel of a tower's picture is one of the openings of its lantern room."""
    cx = TOWER[0] / 2
    dx = x + .5 - cx
    if abs(dx) >= 16 or not ROOM[0] <= y - PR.dip(dx, 17) < PARAPET:
        return False
    return all(abs(dx - 17 * sin(turn * pi / 180)) > (1.6 if abs(turn) < 40 else 1.3) for turn in POSTS)


def tower(kind):
    """One of the couriers' roost-towers, as round as the mill: a door set back in the thickness of it, perches for the birds, a
    gallery, and a lantern room under a cone of slates."""
    w, h = TOWER
    s, cx = surface(w, h), w / 2
    seed = 610 + len(kind) * 10
    foot = h - 9                                                           # the ends of its lowest ring: the front of that is at the bottom
    stone = lambda tone, more: lambda a, v, light, x, y: courses(a, v, light, seed + more, tone, x, y)
    for y in range(h - 12, h):                                             # its shade on the ground, to the right
        for x in range(8, w):
            if hypot((x - cx - 7) / 33, (y - h + 6) / 6) <= 1:
                put(s, x, y, (*SHADE, 110))
    shaft = lambda y: 22.5 + (y - 48) / (foot - 60) * 5
    PR.drum(s, cx, foot - 9, foot, 31, stone(3.7, 0))                      # the plinth, and the ledge round the top of it
    PR.drum(s, cx, foot - 12, foot - 10, 31, lambda a, v, light, x, y: ramp(STONE, 2.6 + light * 3.4 - (a % 11 < 1) * 1.2))
    PR.disc(s, cx, foot - 12, 31, lambda a, d, light, x, y: ramp(STONE, 2.4 + light * 1.8 + (d > .93) * .8))
    PR.drum(s, cx, 40, foot - 12, shaft, stone(3.9, 5))                    # the shaft, drawn in as it goes up
    PR.shade_under(s, cx, foot - 11, 28, SHADE, ((0, .34), (1, .16)))
    # The gallery goes right round. The back of it first, and then the lantern room, and the front of it over that.
    deck, wide = 45, 29.5
    PR.disc(s, cx, deck, wide, lambda a, d, light, x, y: ramp(TIMBER, 1.5 + light * 2.2 - (x % 4 == 3) * .8))
    rail = lambda turn: (cx + (wide - .5) * sin(turn * pi / 180), deck + PR.K * wide * cos(turn * pi / 180))
    for x in range(int(cx - wide), int(cx + wide) + 1):
        put(s, x, int(deck - PR.dip(x + .5 - cx, wide)) - 9, (*TIMBER[2], 255))
    for turn in (-140, -115, 115, 140):
        x, y = rail(turn)
        for k in range(9):
            put(s, int(x), int(y) - k, (*TIMBER[1], 255))
    PR.drum(s, cx, ROOM[0] - 5, ROOM[1] + 6, 17, stone(4.2, 9))            # the lantern room: posts, and the dark between them
    for y in range(h):
        for x in range(w):
            if see_through(x, y):
                high = y - PR.dip(x + .5 - cx, 17) - ROOM[0]
                put(s, x, y, (*((14, 14, 24) if high < 3 else (24, 24, 36)), 255))
    for x in range(int(cx) - 16, int(cx) + 16):                            # and a sill to lean on
        y = int(PARAPET + PR.dip(x + .5 - cx, 17))
        put(s, x, y, (*ramp(STONE, 2.8 + PR.light((x + .5 - cx) / 17) * 3), 255))
    PR.shade_under(s, cx, deck + 3, 24, SHADE, ((0, .55), (1, .5), (2, .4), (3, .26), (4, .14)))
    for turn in (-62, -36, -12, 12, 36, 62):                               # the struts under it
        x, y = rail(turn)
        for k in range(7):
            put(s, round(x - (x - cx) * .035 * k), int(y) + 2 + k, (*TIMBER[2 if turn < 0 else 1], 255))
    PR.drum(s, cx, deck, deck + 2, wide, lambda a, v, light, x, y: ramp(TIMBER, 1.4 + light * 3.2 - (v > deck + 1.5) * 1.3 - (int(a) % 9 == 0) * .8))
    gone = lambda x: kind == "bridge" and 58 < x < 66
    for turn in (-80, -58, -36, -13, 13, 36, 58, 80):
        x, y = rail(turn)
        for k in range(10):
            if not gone(x):
                put(s, int(x), int(y) - k, (*TIMBER[3 if turn < 0 else 2], 255))
    for x in range(int(cx - wide), int(cx + wide) + 1):
        for up, tone in ((9, 1.8), (4, .9)):
            if not gone(x):
                put(s, x, int(deck + PR.dip(x + .5 - cx, wide)) - up, (*ramp(TIMBER, tone + PR.light((x + .5 - cx) / wide) * 2.4), 255))
    # Its cap, and what the cap throws on the room.
    PR.shade_under(s, cx, 21, 17, SHADE, ((0, .5), (1, .4), (2, .25)))
    PR.cone(s, cx, 3, 19, 25.5, lambda a, t, light, x, y: slates(a, t, light, x, y, 7, seed + 14), bell=1.12)
    for x in range(int(cx) - 25, int(cx) + 25):                            # the edge of it, from underneath
        put(s, x, int(19 + PR.dip(x + .5 - cx, 25.5)) + 1, (*SLATES[0], 255))
    if kind == "bridge":                                                   # a hole in this one, down to the battens
        for y in range(8, 25):
            for x in range(50, 64):
                if hypot((x - 56) / 6, (y - 17) / 4) + (noise(x // 2, y // 2, seed + 13) - .5) * .7 < 1 and s.get_at((x, y))[3] == 255:
                    put(s, x, y, (*(TIMBER[2] if (y + x // 4) % 4 == 0 else (22, 20, 30)), 255))
    for y in range(0, 6):                                                  # and a brass ball on a spike
        put(s, int(cx) - 1, y, (*BRASS[3], 255))
        put(s, int(cx), y, (*BRASS[1], 255))
    for x, y, tone in ((-2, 3, 3), (-2, 4, 2), (1, 3, 2), (1, 4, 1), (-1, 3, 4), (0, 3, 2)):
        put(s, int(cx) + x, y, (*BRASS[tone], 255))
    for side in (-1, 1):                                                   # two perches a side, for whoever has just come in
        for y in (61, 75):
            x0 = round(cx + side * (shaft(y) - 1))
            for k in range(8):
                put(s, x0 + side * k, y, (*TIMBER[3 if side < 0 else 2], 255))
                put(s, x0 + side * k, y + 1, (*TIMBER[1], 255))
            put(s, x0 + side * 7, y - 1, (*TIMBER[3], 255))
    for turn, y in ((0, 58), (-24, 67), (24, 67)) if kind != "last" else ((-30, 60), (30, 60)):      # slits
        half = shaft(y)
        dx = half * sin(turn * pi / 180)
        for k in range(6):
            x, down = int(cx + dx), int(y + PR.dip(dx, half)) + k
            put(s, x, down, (18, 18, 28, 255))
            put(s, x + 1, down, (*STONE[1], 255))
            put(s, x - 1, down, (*STONE[5], 255))
    scratched_horn(s, 40, 77)                                              # the Order's horn, over the door
    doorway(s, cx, h, seed)
    if kind == "first":                                                    # a beam and a pulley, and the chain to the winch
        plank(s, 0, 27, 28, 30, 3.4, seed + 19)
        for x in range(2, 6):
            for y in range(30, 34):
                if hypot(x - 3.5, y - 31.5) < 2.2:
                    put(s, x, y, (*RUST[2 if x < 4 else 1], 255))
    if kind == "last":                                                     # a burning-glass let into the wall, looking down
        for y in range(55, 71):
            for x in range(36, 52):
                d = hypot(x + .5 - cx, y + .5 - 63)
                if d < 7.4:
                    put(s, x, y, (*(ramp(BRASS, 4.2 - (x - 38 + y - 57) * .16) if d > 4.8 else ramp(GLASS, 2.8 - (x - 40 + y - 59) * .24)), 255))
    if kind != "first":                                                    # ivy, on the side the weather doesn't come from
        for n in range(90):
            grown = noise(n, 1, seed + 20)
            side = -1 if kind == "last" else 1
            y = h - 6 - int(grown * grown * 62)
            x = round(cx + side * 23 + (noise(n, 2, seed + 20) - .5) * 14 * (1.1 - grown * .6))
            for dx, dy, tone in ((0, 0, 3), (1, 0, 2), (0, 1, 1), (-1, 0, 2)):
                if s.get_at((max(0, min(w - 1, x + dx)), min(h - 1, y + dy)))[3] == 255:
                    put(s, x + dx, y + dy, (*ramp(GORSE, tone * .9 + noise(x, y, n) - .3), 255))
    soft_outline(s)
    return s


def doorway(s, cx, foot, seed, dark=False):
    """A door as wide as a tile, set back under an arch of its own in the thickness of the wall, with a step before it. foot:
    where the step ends. dark: there's no door in it any more."""
    spring = foot - 16                                                     # where the arch begins
    for y in range(spring - 12, foot):
        for x in range(int(cx) - 12, int(cx) + 12):
            dx, up = x + .5 - cx, y + .5 - spring
            d = hypot(dx, min(0, up))
            if y >= foot - 2:                                              # the step, worn in the middle
                if abs(dx) < 9:
                    put(s, x, y, (*ramp(STONE, 5.6 - (y == foot - 1) * 1.7 - (abs(dx) < 3) * .4 - (dx > 0) * .5), 255))
            elif d < 6.6:
                if dark:
                    put(s, x, y, (*mix((16, 16, 26), (36, 34, 44), max(0, up) / 20), 255))
                else:
                    tone = 2.6 - ((x - int(cx) + 7) % 4 == 3) * 1.2 - dx * .05 + (noise(x, y // 5, seed + 18) - .5) * .8
                    tone -= max(0, 1.6 - (6.6 - d) * .5) if up < 0 else (dx < -4) * .9       # the shade of the arch, on the door
                    put(s, x, y, (*ramp(TIMBER, tone), 255))
            elif d < 8.6:                                                  # how thick the wall is: dark on the left, and catching the light on the right
                put(s, x, y, (*ramp(STONE, 1.0 if dx < 0 or up < -4 else 3.4), 255))
            elif d < 10.8:                                                 # and the arch round it
                part = int((atan2(min(0, up), dx) + pi) * 11 / pi) if up < 0 else y // 4
                put(s, x, y, (*ramp(STONE, 5.4 - (dx > 0) * 1.0 - (part % 2) * .7 - (d > 10) * .9), 255))
    for x in range(int(cx) - 6, int(cx) + 6) if not dark else ():
        for y in (spring + 2, spring + 9):
            put(s, x, y, (*RUST[1 + (x % 3 == 0)], 255))


def lantern(frame):
    """The lamp burning in a lantern room: laid over the tower, with its light coming out between the posts."""
    w, h = LANTERN
    s = surface(w, h)
    cx, cy = w / 2, 28
    size = (21, 23, 20, 22)[frame]
    for y in range(h):
        for x in range(w):
            d = hypot((x + .5 - cx) / 1.6, y + .5 - cy)
            if d < size + 3:
                put(s, x, y, (255, 206, 116, round(120 * max(0, 1 - d / (size + 3)) ** 1.3)))
            if see_through(x, y):
                d = hypot((x + .5 - cx) * .8, (y + .5 - 32) * .9) + (noise(x, y, 640 + frame) - .5) * 1.4
                put(s, x, y, (*(FIRE[3] if d < 3.4 else FIRE[2] if d < 6 else mix(FIRE[1], (120, 66, 40), max(0, min(1, (d - 6) / 7)))), 255))
    return s


def cage(lit=False):
    """The lamp out of First Roost, in its cage, at the end of its chain."""
    s = surface(18, 22)
    T.ground_shadow(s, 10, 20, 7, 1.6)
    for y in range(0, 5):
        put(s, 8 + (y % 2), y, (*RUST[2], 255))
    for x in range(5, 13):
        put(s, x, 5, (*BRASS[3 if x < 9 else 2], 255))
        put(s, x, 6, (*BRASS[1], 255))
    for y in range(7, 18):
        for x in range(4, 14):
            bar = x in (4, 13) or x == 8
            put(s, x, y, (*(ramp(BRASS, 3.2 - (x - 4) * .2) if bar else FIRE[2] if lit else ramp(GLASS, 1.6 - (x - 5) * .16 - (y > 14) * .5)), 255))
    for x in range(3, 15):
        put(s, x, 18, (*BRASS[3 if x < 9 else 2], 255))
        put(s, x, 19, (*BRASS[1], 255))
    soft_outline(s)
    return s


def leaf(step, steps=4):
    """The lifting part of the Drover Bridge, four tiles long and two deep, hinged at its west end. 0 is up, and `steps` down."""
    long, deep, tall = 64, 32, 66
    s = surface(long + 8, deep + tall + 10)
    lean = (1 - step / steps) * pi / 2 * .97
    base = tall + 2
    if step == steps:                                                      # what it throws on the water
        for y in range(base + deep, base + deep + 8):
            for x in range(4, long + 4):
                put(s, x, y, (*SHADE, 150))
    edge = []
    for d in range(deep):
        for i in range(long * 3):
            along = i / 3
            x, y = 4 + along * cos(lean), base + d - along * sin(lean)
            board = int(along // 5)
            tone = 3.3 + (noise(board, d // 11, 651) - .5) * 1.1 - (along % 5 > 4.2) * 1.5 - lean * .9 + (noise(int(along), d, 652) - .5) * .5
            if d < 3 or d > deep - 4:
                tone += .6 - (d in (2, deep - 1)) * 1.2                     # a kerb along either side
            colour = ramp(TIMBER, tone)
            if d in (6, deep - 8) and board % 2:
                colour = RUST[2]
            put(s, x, y, (*colour, 255))
    for d in (1, deep - 2):                                                # the chains it hangs by
        x1, y1 = 4 + long * cos(lean), base + d - long * sin(lean)
        if step < steps:
            for i in range(60):
                t = i / 59
                x, y = x1 + (4 + 3 - x1) * t, y1 + (base + d - 34 - y1) * t + sin(t * pi) * 3
                if i % 3:
                    put(s, x, y, (*RUST[2 if i % 2 else 1], 255))
    soft_outline(s)
    return s


def waystone(marks_):
    """A milestone of the Order's: the horn scratched off it, and under that a bell, small, great or middling, and one, two
    or three strokes."""
    s = surface(18, 29)
    T.ground_shadow(s, 11, 27, 7, 1.8)
    for y in range(1, 27):
        for x in range(2, 15):
            if y < 5 and abs(x + .5 - 8.5) > 3.2 + (y - 1) * .95:
                continue
            tone = 4.9 - (x - 2) * .2 - (y - 2) * .045 + (noise(x, y, 661) - .5) * .7
            colour = ramp(STONE, tone)
            if y > 22 + noise(x, 0, 662) * 4 or noise(x // 2, y // 2, 663) > .92:
                colour = mix(colour, ramp(LICHEN, noise(x, y, 664) * 2.4), .5)
            put(s, x, y, (*colour, 255))
    scratched_horn(s, 4, 3, lambda x, y: 3 <= x < 14)
    for y, half in enumerate(((0, 1, 1), (0, 1, 2, 2, 3, 3), (0, 1, 1, 2, 2))[marks_ - 1]):
        for x in range(8 - half, 9 + half):
            put(s, x, 14 + y, (*(STONE[6] if x == 8 + half else STONE[0]), 255))
    x0 = 8 - marks_ + 1
    for n in range(marks_):
        for y in range(21, 24):
            put(s, x0 + n * 2, y, (*STONE[0], 255))
            put(s, x0 + n * 2 + 1, y, (*STONE[6], 255))
    soft_outline(s)
    return s


def winch(turn=None):
    """A drum of chain between two posts. turn: which way its handle points, or None while somebody has it."""
    s = surface(24, 25)
    T.ground_shadow(s, 13, 23, 10, 1.8)
    for x0 in (2, 17):
        plank(s, x0, 6, x0 + 3, 23, 3.4, 670 + x0)
    for y in range(9, 18):
        for x in range(5, 17):
            put(s, x, y, (*ramp(RUST, 2.9 - (y - 9) * .3 - ((x + y) % 3 == 0) * 1.1), 255))
    for x in range(1, 21):
        put(s, x, 22, (*TIMBER[2], 255))
        put(s, x, 23, (*TIMBER[1], 255))
    for y in range(11, 16):                                               # the square end of its axle
        for x in range(19, 22):
            put(s, x, y, (*ramp(BRASS, 3.4 - (y - 11) * .4), 255))
    if turn is not None:
        dx, dy = ((0, -1), (1, 0), (0, 1), (-1, 0))[turn % 4]
        for k in range(7):
            put(s, 20 + dx * k * (.45 if dx else 1), 13 + dy * k, (*RUST[3], 255))
            put(s, 21 + dx * k * (.45 if dx else 1), 13 + dy * k, (*RUST[2], 255))
        for k in range(3):
            put(s, 21 + k + dx * 3, 13 + dy * 7, (*TIMBER[4], 255))
    soft_outline(s)
    return s


def bell(size, swing=0):
    """A call bell on its own post. size 0 to 2. swing: -1, 0 or 1."""
    s = surface(26, 34)
    T.ground_shadow(s, 14, 32, 8, 1.8)
    plank(s, 3, 6, 6, 32, 3.4, 680 + size)
    plank(s, 2, 5, 22, 8, 3.8, 684 + size)
    for k in range(6):
        put(s, 6 + k, 14 - k, (*TIMBER[2], 255))
    high = (9, 12, 15)[size]
    cx = 15 + swing
    for y in range(9, 9 + high):
        t = (y - 9) / high
        half = (2.2 + t * 1.6 + t ** 4 * 2.2) * (.8 + size * .24)
        for x in range(26):
            u = (x + .5 - cx - swing * t * 2.4) / half
            if abs(u) <= 1:
                put(s, x, y, (*ramp(BRASS, 3.6 - u * 1.5 - (y == 8 + high) * .9 + (noise(x, y, 688) - .5) * .5), 255))
                if noise(x // 2, y // 2, 689) > .8:
                    put(s, x, y, (96, 142, 118, 255))
    for k in (0, 1):
        put(s, cx - swing * 2, 9 + high + k, (*BRASS[2], 255))
    soft_outline(s)
    return s


def mirror(stands, lit=False, big=False):
    """A brass sun-mirror on a post, standing "/" or "\\" to whoever looks down on it."""
    w, h = (26, 34) if big else (20, 26)
    s = surface(w, h)
    cx = w // 2 - 1
    T.ground_shadow(s, cx + 2, h - 2, w * .36, 1.8)
    plank(s, cx - 1, h // 2, cx + 2, h - 2, 3.4, 690)
    r = 9.4 if big else 7.0
    cy = r + 2
    for y in range(h):
        for x in range(w):
            u, v = x + .5 - cx - .5, y + .5 - cy
            across = (u * .7071 + v * .7071) if stands == "/" else (u * .7071 - v * .7071)
            along = (u * .7071 - v * .7071) if stands == "/" else (u * .7071 + v * .7071)
            d = hypot(along / r, across / (r * .52))
            if d <= 1:
                rim = d > .76
                tone = 3.9 - (u + v) / r * 1.2
                put(s, x, y, (*(ramp(BRASS, tone) if rim else (ramp(FIRE, 3.6 - d * 2.2) if lit else ramp(GLASS, 2.6 - (u + v) / r * 1.5))), 255))
    soft_outline(s)
    return s


RAY = ((0, (255, 252, 224), 235), (1, (255, 236, 160), 190), (2, (255, 214, 110), 118), (3, (250, 190, 84), 56), (4, (244, 176, 72), 22))


def ray(across):
    """Eight pixels of a tower's light on its way over the tops, either way it goes. They are laid end to end."""
    s = surface(8, 9) if across else surface(9, 8)
    for off, colour, alpha in RAY:
        for n in range(8):
            for side in {off, -off}:
                s.set_at((n, 4 + side) if across else (4 + side, n), (*colour, alpha))
    return s


def ray_up():
    """What the first mirror catches: Bridge Roost's light, coming up the pass, brighter the nearer it is."""
    w, h = 68, 72
    s = surface(w, h)
    long = hypot(w, h)
    for y in range(h):
        for x in range(w):
            off = abs((x + .5) * h - (y + .5) * w) / long
            near = 1 - ((x + .5) * w + (y + .5) * h) / long ** 2
            wide = 4.4 + (1 - near) * 2
            if off < wide:
                k = off / wide
                s.set_at((x, y), (*T.mix((255, 250, 220), (250, 196, 92), min(1, k * 1.4)), round(230 * (1 - k) ** 1.2 * min(1, near * 1.5))))
    return s


def glint():
    """Where the light turns: a star on the glass."""
    s = surface(17, 17)
    for y in range(17):
        for x in range(17):
            dx, dy = abs(x - 8), abs(y - 8)
            star = max(0, 1 - (dx + dy * 5) / 9, 1 - (dy + dx * 5) / 9, .8 - hypot(dx, dy) / 5)
            if star > 0:
                s.set_at((x, y), (*T.mix((250, 206, 104), (255, 254, 236), min(1, star * 1.5)), round(255 * min(1, star * 1.6))))
    return s


def fence(wide, broken=False):
    """The front of the corral: whatever the Dregs could pull up, lashed together, and a chain round the gate."""
    s = surface(wide, 22)
    for x in range(wide):
        gap = broken and abs(x - wide * .46) < 20 + noise(x // 3, 0, 700) * 8
        if gap:
            continue
        for y0, tone in ((6, 3.6), (13, 3.0)):
            sag = round(sin(x / 21) * .9)
            for k in range(3):
                put(s, x, y0 + sag + k, (*ramp(TIMBER, tone - k * .8 + (noise(x // 6, y0, 701) - .5) * .9), 255))
        if x % 17 < 3:
            for y in range(2, 21):
                put(s, x, y, (*ramp(TIMBER, 3.8 - (x % 17) * .8 + (noise(x, y // 4, 702) - .5) * .7), 255))
            for y in (7, 8, 14):
                put(s, x, y, (*ROPE[1 + (x % 17 == 0)], 255))
    if broken:
        middle = round(wide * .46)                                         # and the pieces of it, in a heap right across the gap
        for n, (x0, y0, x1, y1) in enumerate(((-31, 18, 8, 12), (-4, 11, 32, 18), (-27, 11, 5, 19), (-14, 20, 29, 13), (-33, 14, -6, 17), (6, 20, 34, 16))):
            for x in range(x0, x1):
                y = round(y0 + (y1 - y0) * (x - x0) / (x1 - x0))
                split = x - x0 < 2 or x1 - x < 3
                for k in range(3):
                    if not split or k == 1 + (x + n) % 2:
                        put(s, middle + x, y + k, (*((206, 178, 130) if split else ramp(TIMBER, 4.0 - k * 1.1 - n % 3 * .25 + (noise(x // 6, n, 703) - .5) * .8)), 255))
                if y + 3 < 22 and s.get_at((middle + x, y + 3))[3] == 0:
                    put(s, middle + x, y + 3, (0, 0, 0, 90))
        for n in range(9):                                                # and splinters
            x, y = middle + round((noise(n, 1, 703) - .5) * 74), 17 + round(noise(n, 2, 703) * 4)
            for k in range(2 + n % 3):
                put(s, x + k, y - k * (n % 2), (*TIMBER[3 + n % 2], 255))
    else:
        for k in range(9):
            put(s, wide // 2 - 8 + k, 10 + round(sin(k) * 1.2), (*RUST[2 + k % 2], 255))
    soft_outline(s)
    return s


def fence_side(tall):
    s = surface(8, tall)
    for y in range(tall):
        for x in range(2, 6):
            put(s, x, y, (*ramp(TIMBER, 3.6 - (x - 2) * .7 - (y % 13 > 10) * 1.1 + (noise(x, y // 5, 705) - .5) * .8), 255))
    soft_outline(s)
    return s


def cart(broken=False, wheels=None):
    """A two-wheeled Dreg cart, with straw in it. broken: it has one, and no straw. wheels: where the middle of each it has is."""
    s = surface(44, 32)
    T.ground_shadow(s, 23, 29, 19, 2.2)
    for y in range(12, 22):
        for x in range(4, 38):
            put(s, x, y, (*ramp(TIMBER, 3.4 - (y - 12) * .16 - ((y - 12) % 4 == 3) * 1.3 + (noise(x // 7, (y - 12) // 4, 710) - .5) * 1.0 - (x > 30) * .4), 255))
    for x in (4, 20, 37):
        plank(s, x, 10, x + 2, 23, 3.0, 711 + x)
    for x in range(36, 43):
        put(s, x, 21 + (x - 36) // 2, (*TIMBER[2], 255))
        put(s, x, 22 + (x - 36) // 2, (*TIMBER[1], 255))
    for cx in wheels if wheels is not None else (12, 30) if not broken else (12,):
        for y in range(16, 31):
            for x in range(cx - 8, cx + 8):
                d = hypot(x + .5 - cx, y + .5 - 23)
                spoke = min(abs(x + .5 - cx), abs(y + .5 - 23), abs(x + .5 - cx - y - .5 + 23) * .7, abs(x + .5 - cx + y + .5 - 23) * .7) < .8
                if 5.4 < d < 7.3 or d < 1.8 or d < 6 and spoke:
                    put(s, x, y, (*ramp(TIMBER, 3.2 - (x - cx + y - 23) * .14 - (d > 6.6) * .8), 255))
    if not broken:
        for y in range(8, 13):
            for x in range(8, 35):
                if y > 9 or 12 < x < 28:
                    put(s, x, y, (*ramp(((94, 78, 44), (138, 116, 62), (180, 154, 86)), noise(x // 2, y, 715) * 3), 255))
    soft_outline(s)
    return s


def lain(who, wool=None, shadow=False, **how):
    """A Dreg in profile, with his own blanket colors if asleep."""
    import prepare_dregs as D
    inks = D.inks(who)
    inks.update(zip("CcVQU", (wool or "").split()))
    dots = D.lying(who, **how)
    wide, tall = (max(d[n] for d in dots) + 1 for n in (0, 1))
    s = surface(wide + wide % 2, tall + 1)
    if shadow:
        T.ground_shadow(s, wide / 2, tall - .5, wide / 2 - 1, 1.5)
    for (x, y), ink in dots.items():
        put(s, x, y, pygame.Color("#" + inks[ink]))
    return s


def sleeper(who, wool):
    import prepare_dregs as D
    return lain(who, wool, shadow=True, body=D.BLANKET, at=(11, 4))


def chain(long):
    """From the corral's gate to the nearest thing that wasn't going anywhere. As it turned out, his boot."""
    s = surface(long, 14)
    for x in range(long - 1):
        y = round(8 + sin(x / 9) * 2.2 + sin(x / 23 + 1) * 2 - max(0, x - long + 12) * .5)
        link = x % 5
        if link < 3:
            put(s, x, y, (*BRIGHT[link == 1], 255))
            put(s, x, y + 1, (*((92, 98, 110) if link else (66, 70, 84)), 255))
        else:
            put(s, x, y + 1, (*((60, 62, 74) if link == 3 else (120, 126, 138)), 255))
        put(s, x, y + 2, (0, 0, 0, 70))
    return s


def zed(n):
    """What comes off somebody asleep."""
    s = surface(9, 9)
    size = (3, 4, 5)[n]
    for k in range(size):
        for x, y in ((k, 0), (k, size - 1), (size - 1 - k, k)):
            put(s, 1 + x, 1 + y, (244, 240, 224, 255))
            if not s.get_at((2 + x, 2 + y))[3]:
                put(s, 2 + x, 2 + y, (40, 40, 60, 200))
    return s


def campfire(frame):
    """A ring of stones, and a fire in it. frame None: gone out."""
    s = surface(20, 22)
    for y in range(13, 21):
        for x in range(1, 19):
            d = hypot((x - 9.5) / 8, (y - 17) / 3.6)
            if d <= 1:
                put(s, x, y, (*ramp(((24, 20, 22), (44, 38, 38), (70, 62, 58)), noise(x, y, 725) * 3), 255))
            if .82 < d < 1.25 and noise((x + y) // 3, y // 3, 726) > .25:
                put(s, x, y, (*ramp(STONE, 4 - (x - 2) * .13 - (y - 13) * .1), 255))
    for k in range(9):
        put(s, 5 + k, 18 - k // 3, (*TIMBER[1], 255))
        put(s, 14 - k, 18 - k // 3, (*TIMBER[2], 255))
    if frame is not None:
        lean = (0, 1, 0, -1)[frame]
        for y in range(2, 18):
            t = (17 - y) / 15
            half = 4.6 * (1 - t) ** .7 * (1 + .18 * sin(y + frame * 1.7))
            for x in range(20):
                u = abs(x + .5 - 10 - lean * t * 2.4) / max(.6, half)
                if u <= 1 and noise(x, y, 727 + frame) > t * .35:
                    put(s, x, y, (*FIRE[3 if u < .3 and t < .5 else 2 if u < .62 and t < .75 else 1 if t < .9 else 0], 255))
    soft_outline(s) if frame is None else None
    return s


def door_open():
    """Last Roost's door, with a light behind it: laid over the tower's own."""
    s = surface(16, 24)
    for y in range(24):
        for x in range(16):
            d = hypot(x + .5 - 8, min(0, y + .5 - 10))
            if d < 6.6:
                put(s, x, y, (*mix((255, 214, 132), (86, 50, 36), min(1, d / 7 + max(0, 10 - y) * .05)), 255))
    for y in range(6, 24):
        put(s, 1, y, (*TIMBER[3], 255))
        put(s, 2, y, (*TIMBER[1], 255))
    return s


def pieces():
    art = {f"tower-{kind}": tower(kind) for kind in M.ORDER}
    art.update({f"lantern-{n}": lantern(n) for n in range(4)})
    art.update({"cage": cage(), "cage-lit": cage(True), "door-open": door_open()})
    art.update({f"leaf-{n}": leaf(n) for n in range(5)})
    art.update({f"waystone-{n}": waystone(n) for n in (1, 2, 3)})
    art["winch"] = winch()
    art.update({f"winch-{n}": winch(n) for n in range(4)})
    for size, name in enumerate(("small", "middle", "great")):
        art.update({f"bell-{name}{tail}": bell(size, swing) for tail, swing in (("", 0), ("-left", -1), ("-right", 1))})
    for name, stands in (("rise", "/"), ("fall", "\\")):
        art[f"mirror-{name}"], art[f"mirror-{name}-lit"] = mirror(stands), mirror(stands, True)
    art["mirror-first"], art["mirror-first-lit"] = mirror("/", big=True), mirror("/", True, True)
    art["fence"], art["fence-broken"], art["fence-side"] = fence(192), fence(192, True), fence_side(60)
    art.update({"cart": cart(), "cart-broken": cart(broken=True), "sleeper-drover": lain("drover"), "drover-dragged": lain("drover", body=DRAGGED, awake=True), "chain": chain(92)})
    art.update({"sleeper-midge": sleeper("midge", "a87850 7c5440 52362f d8a868 9c6c48"),
                "sleeper-pim": sleeper("pim", "7c9088 566c6a 36484c b8c4ac 74887c")})
    art.update({f"zed-{n}": zed(n) for n in range(3)})
    art.update({f"fire-{n}": campfire(n) for n in range(4)})
    art["fire-out"] = campfire(None)
    art.update({"beam-across": ray(True), "beam-down": ray(False), "beam-up": ray_up(), "glint": glint()})
    return art



# --- where they are fought ------------------------------------------------------------------------------------------------------------------
# At 480 x 160 the rear row's feet are at y=73. Leave room for the wall, its
# shadow and a strip of open moor between the fighters and the wall.
HORIZON = 49


def small(picture, w, h):
    """A picture a long way off: each dot the middle of what it covers."""
    return pygame.transform.smoothscale(picture, (w, h))


def backdrop(frame, lit):
    """The moor behind a fight: the Sunrest hills seen from higher up and later on, heather, a drystone wall, and First
    Roost on its shoulder of rock, dark till they have been there."""
    field = pygame.image.load(str(OUT.parent / "battle" / "sunrest-field.png")).convert_alpha()
    s = pygame.Surface((480, 160))
    s.blit(pygame.transform.scale(field.subsurface((0, 12, 960, 152)), (480, HORIZON)), (0, 0))
    s.blit(pygame.transform.scale(field.subsurface((0, 164, 960, field.get_height() - 164)),
                                  (480, 160 - HORIZON)), (0, HORIZON))
    for y in range(160):
        for x in range(480):
            r, g, b = s.get_at((x, y))[:3]
            if y < HORIZON - 1 and b > r + 14 and b > 150 or y < 24 and min(r, g, b) > 175:      # the sky: later in the day
                t = y / HORIZON
                colour = mix(mix((r, g, b), (132, 128, 176), .45), (240, 190, 158), max(0, t - .25) * .85)
            elif y < HORIZON:                                        # rock and hill, gone to purple
                colour = mix((r, g, b), (98, 88, 122), .3)
            else:
                deep = y - HORIZON + 5
                wx, wz = (x - 240) * 26 / deep + 400, 2400 / deep
                colour = mix((r, g, b), HEATH, .5)
                colour = mix(colour, (52, 50, 56), .12)
                thick = smooth(wx, wz * 2.2, 34, 801) * .62 + smooth(wx, wz * 3, 9, 802) * .38
                if thick > .47:
                    cell = 5 if y < 104 else 7 if y < 128 else 10
                    d, size, px, py, seed = clump(x, round(y * 1.5), cell)
                    size *= cell / 8 * 1.1
                    if d < size * min(1, (thick - .47) * 9):
                        tone = 2.4 - ((x - px) * .8 + (y * 1.5 - py) * 1.2) / size * 1.1 + (noise(x, y, 805) - .5) * 1.4 + (noise(seed, 1, 804) - .5)
                        colour = mix(ramp(GORSE, tone), HEATH, .3) if noise(seed, 2, 804) > .82 else ramp(HEATHER, tone)
                        colour = mix(colour, (112, 98, 126), max(0, .3 - (y - HORIZON) / 90))
            s.set_at((x, y), colour)
    lamp = (0, 1, 2)[frame]
    roost = small(tower("last"), 25, 40)
    left, foot = 349, HORIZON - 3
    for y in range(roost.get_height()):
        for x in range(roost.get_width()):
            p = roost.get_at((x, y))
            if p[3] > 120:
                s.set_at((left + x, foot - roost.get_height() + y), mix(p[:3], (108, 96, 132), .3))
    cx, cy = left + 12, foot - roost.get_height() + 7
    for y in range(max(0, cy - 26), cy + 27 if lit else 0):
        for x in range(cx - 34, cx + 35):
            d = hypot((x - cx) / 1.35, y - cy)
            reach = 19 + lamp * 2
            if d < reach:
                s.set_at((x, y), mix(s.get_at((x, y))[:3], (255, 214, 132), (1 - d / reach) ** 1.5 * (.7 + lamp * .1)))
    for x, y in ((cx - 4, cy), (cx - 3, cy), (cx, cy), (cx + 1, cy), (cx, cy - 1), (cx + 4, cy), (cx + 5, cy), (cx, cy + 1), (cx + 1, cy + 1)) if lit else ():
        s.set_at((x, y), FIRE[3])
    for x in range(480):                                              # the wall along the road, down in two places
        top = HORIZON + round(1.5 * sin(x / 37) + noise(x // 5, 0, 811) * 1.6)
        gap = 112 < x < 140 or 398 < x < 412
        foot = HORIZON + 11 + round(sin(x / 60))
        for y in range(top + (7 if gap else 0), foot):
            v = y - top
            if gap and noise(x // 4, y // 3, 812) > .45:
                continue
            if v < 4 and not gap:
                tone = 4.2 - ((x + v // 2) % 5) * .5 + (noise((x + v // 2) // 5, 1, 813) - .5) * 1.2
                colour = ramp(STONE, tone)
            else:
                colour = stones(x, y, 2.9 - v * .09, 814)
            s.set_at((x, y), mix(colour, (96, 84, 116), .22))
        for y in range(foot, foot + 3):
            if not gap:
                s.set_at((x, y), mix(s.get_at((x, y))[:3], SHADE, .4 - (y - foot) * .12))
    for y in range(HORIZON - 18, HORIZON + 18):                      # and the cloud coming up over the edge
        for x in range(480):
            thick = smooth(x + frame * 5, y * 3, 44, 821) - .5 - abs(y - HORIZON + 2) / 60
            if thick > 0:
                s.set_at((x, y), mix(s.get_at((x, y))[:3], (206, 200, 214), min(.5, thick * 1.8)))
    return pygame.transform.scale(s, (960, 320))


def main(what=""):
    pygame.display.init()
    pygame.display.set_mode((1, 1), pygame.HIDDEN)
    OUT.mkdir(parents=True, exist_ok=True)
    if what != "props":
        ground, floor, placed = paint_ground()
        pygame.image.save(ground, str(OUT / "ground.png"))
        pygame.image.save(floor, str(OUT / "floor.png"))
        PW.write_down(placed, OUT / "pines.txt")
        with ProcessPoolExecutor(FRAMES) as others:
            for f, frame in enumerate(others.map(stream, range(FRAMES))):
                pygame.image.save(pygame.image.frombytes(frame, (W, H), "RGBA"), str(OUT / f"water-{f}.png"))
    for name, picture in pieces().items():
        pygame.image.save(picture, str(OUT / f"{name}.png"))
    for n in range(3):
        for name, lit in (("drovers", False), ("drovers-lit", True)):
            pygame.image.save(backdrop(n, lit), str(OUT.parent / "battle" / f"{name}-glow-{n}.png"))


if __name__ == "__main__":
    main(*sys.argv[1:])
