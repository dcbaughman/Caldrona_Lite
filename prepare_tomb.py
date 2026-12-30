"""Paints the Keepers' Tomb (tomb_map.py) into assets/tomb. Run it again after changing the map.

The tomb is the same tile-by-tile build as the Spillway and the Old Waterway: floors seen from above,
each north wall's face two rows tall, and black beyond the tops of the walls. Its stone is a pale
limestone gone grey in the dark, lit by the keepers' blue lamps; daylight comes up the stair.

    ground.png          the whole tomb at native size, every seal open
    seal-<key>-<n>.png  each seal shut (0), splitting down its seam (1-4); laid over its gap till it opens
    lamp-<n>.png        a keepers' lamp's blue flame, four frames
    stone-<word>.png    a teaching stone, and -rubbed once Retri has taken a rubbing
    pillar.png, sarcophagus.png, tablet.png
    socket-<n>.png      the seal puzzle's close-up of a door with n sockets
    glyph-<word>.png    a word as the puzzle shows it in a socket, and -lit once it answers
    door-<n>.png        the keepers' door: its slab shut (0), and drawing back (1-4)
prepare_tomb_door.py paints whatever else that door wants: the dark, the light coming up, and what binds it.
"""
from math import atan2, cos, exp, hypot, pi, sin
from pathlib import Path
import random
import sys

import pygame

import prepare_lower_workings as PLW
import prepare_round as PR
from prepare_town_tiles import INK, mix, noise, put, ramp, soft_outline, surface
import tomb_map as M

OUT = Path(__file__).resolve().parent / "assets" / "tomb"
TILE = M.TILE
W, H = M.WIDTH * TILE, M.HEIGHT * TILE
FACE_H = M.FACE_ROWS * TILE
BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))


def rgb(*colors):
    return tuple(tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) for c in colors)


# Pale limestone gone grey in the dark, from black to its lit face.
LIME = rgb("07070b", "101017", "1a1a23", "25252f", "33333e", "43424e", "56545f", "6b6872", "838089",
           "9d98a0", "b9b2b5", "d6cdc8", "efe5da")
GLOW = rgb("0c1730", "132b55", "1b4682", "2a68ac", "4b92d4", "84c2ec", "c4e8fb", "eefbff")
SUN = rgb("2a1b10", "4d321a", "7a5428", "a87a3c", "d2a659", "f0cf8c", "fff0c8")
DUST = (164, 152, 138)
VOID = (5, 5, 8)
BRASS = rgb("2e2414", "54401f", "806230", "ac8a48", "d2b46e", "f0dea0")
EMBER = rgb("3a0e08", "7a1e0e", "c03a14", "f06a26", "ffb050")
RED = rgb("2a0808", "5a1010", "8e1a16", "c42a1e", "ec5034")
LICHEN = rgb("2c3a34", "3e5246", "587060")


def threshold(x, y):
    return (BAYER[y % 4][x % 4] + .5) / 16


def smooth(x, y, cell, seed):
    """Value noise, smooth over cells this many px across."""
    gx, gy = x / cell, y / cell
    x0, y0 = int(gx // 1), int(gy // 1)
    fx, fy = gx - x0, gy - y0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = noise(x0, y0, seed), noise(x0 + 1, y0, seed)
    c, d = noise(x0, y0 + 1, seed), noise(x0 + 1, y0 + 1, seed)
    return (a + (b - a) * fx) * (1 - fy) + (c + (d - c) * fx) * fy


# --- what is where ----------------------------------------------------------------------------
def solid_grid(open_seals, walk=True):
    """The map's codes, with the seals' gaps open or shut. walk: whether the hall south of the porch is there at all."""
    rows = [list(row) for row in M.GRID]
    for key in M.SEALS:
        for x, y in M.seal_tiles(key):
            rows[y][x] = M.FLOOR if open_seals else M.ROCK
    if not walk:
        for y in range(M.WALK_TOP, M.DOOR[1]):
            rows[y] = [M.ROCK] * M.WIDTH
    return rows


def faces(grid):
    """{(x, y): how far above the floor} for every pixel of wall seen from the front."""
    out = {}
    for tx in range(M.WIDTH):
        for ty in range(1, M.HEIGHT):
            if grid[ty][tx] != M.ROCK and grid[ty - 1][tx] == M.ROCK:
                for rise in range(FACE_H):
                    y = ty * TILE - 1 - rise
                    if y < 0 or grid[y // TILE][tx] != M.ROCK:
                        break
                    for u in range(TILE):
                        out[tx * TILE + u, y] = rise
    return out


def wall_distance(grid, face):
    """How far each pixel of wall-top is from the nearest floor or face, in px (chamfer)."""
    far = 999
    d = [[0] * W for _ in range(H)]
    for y in range(H):
        row, g = d[y], grid[y // TILE]
        for x in range(W):
            if g[x // TILE] == M.ROCK and (x, y) not in face:
                row[x] = far
    for y in range(H):
        row, up = d[y], d[y - 1] if y else None
        for x in range(W):
            if row[x]:
                v = row[x]
                if up is not None:
                    v = min(v, up[x] + 1, (up[x - 1] + 1.4) if x else far, (up[x + 1] + 1.4) if x < W - 1 else far)
                if x:
                    v = min(v, row[x - 1] + 1)
                row[x] = v
    for y in range(H - 1, -1, -1):
        row, down = d[y], d[y + 1] if y < H - 1 else None
        for x in range(W - 1, -1, -1):
            if row[x]:
                v = row[x]
                if down is not None:
                    v = min(v, down[x] + 1, (down[x + 1] + 1.4) if x < W - 1 else far, (down[x - 1] + 1.4) if x else far)
                if x < W - 1:
                    v = min(v, row[x + 1] + 1)
                row[x] = v
    return d


# --- light ----------------------------------------------------------------------------------------
def lamp_spot(tile):
    x, y = tile
    return x * TILE + 8, y * TILE - 15


LAMPS = [lamp_spot(t) for t in M.LAMPS]
FOOT = (M.WAY_OUT[0][1] + 1) * TILE
DAYLIGHT = ((30 * TILE, FOOT + 6, 50, 1.1), (30 * TILE, FOOT - 5 * TILE, 108, .34))     # up the stair from the towpath, and into the room over it
CELL = 4


def _light_at(x, y):
    blue = 0.0
    for lx, ly in LAMPS:
        dx, dy = (x - lx) / 66, (y - ly - 18) / 54
        near = dx * dx + dy * dy
        if near < 5:
            blue += .9 * exp(-near * 1.4)
    for tx, ty in M.BOWLS:
        near = ((x - tx * TILE - 8) / 40) ** 2 + ((y - ty * TILE - 10) / 30) ** 2
        if near < 5:
            blue += .62 * exp(-near * 1.4)
    day = 0.0
    for dx, dy, r, power in DAYLIGHT:
        far = ((x - dx) ** 2 + ((y - dy) * .55) ** 2) / (r * r)
        if far < 8:
            day += power * exp(-far)
    vault = .35 * exp(-(((x - 30 * TILE) / 70) ** 2 + ((y - 4.5 * TILE) / 40) ** 2))
    return .5 + blue + day + vault, blue + vault, day


def light_map():
    cols, rows = W // CELL + 2, H // CELL + 2
    return [[_light_at(i * CELL, j * CELL) for i in range(cols)] for j in range(rows)]


def light(lm, x, y):
    gx, gy = x / CELL, y / CELL
    i, j = int(gx), int(gy)
    fx, fy = gx - i, gy - j
    a, b, c, d = lm[j][i], lm[j][i + 1], lm[j + 1][i], lm[j + 1][i + 1]
    return tuple((a[k] * (1 - fx) + b[k] * fx) * (1 - fy) + (c[k] * (1 - fx) + d[k] * fx) * fy for k in range(3))


def lit(tone, x, y, lm, glow=.42):
    """Limestone at this tone under the light here: the lamps turn it blue, the stair's daylight warm."""
    bright, blue, day = light(lm, x, y)
    index = tone + (bright - 1) * 3.2
    color = LIME[max(0, min(len(LIME) - 1, int(index + threshold(x, y) * .8)))]
    share = min(1.0, blue / (blue + .55)) * glow
    if share > .04:
        color = mix(color, GLOW[max(0, min(len(GLOW) - 1, int(index * .62 + threshold(x, y) * .6)))], share)
    if day > .05:
        color = mix(color, SUN[max(0, min(len(SUN) - 1, int(index * .55 + threshold(x, y) * .6)))], min(.62, day * .7))
    return color


# --- floors -------------------------------------------------------------------------------------------
def flag(x, y, seed=0, long=16):
    """Flagstones laid tile by tile: a tone round 7, a dark joint, a lit edge; now and then two
    tiles are one long stone, and now and then one is cracked."""
    tx, ty = x // TILE, y // TILE
    u, v = x % TILE, y % TILE
    joined = noise(tx // 2, ty, 15 + seed) > .72 and tx % 2 == 0      # this tile and the next one east are one stone
    s = noise(tx // 2 if joined else tx, ty, 11 + seed)
    tone = 7.0 + (s - .5) * 1.1 + (smooth(x, y, 6, 12 + seed) - .5) * .6
    right = u == TILE - 1 and not joined
    if v == TILE - 1 or right or (u == TILE - 1 and joined and tx % 2 == 1):
        return tone - 2.6
    if v == 0 or (u == 0 and not (joined and tx % 2 == 1)):
        tone += .7
    if v == TILE - 2 or u == TILE - 2:
        tone -= .4
    if s > .9:                                                  # a crack across about one in ten
        run = 3 + s * 9 + (v - 8) * .45 + 1.5 * sin(v * .7 + tx)
        if abs(u - run) < .6:
            return tone - 2.0
    if noise(x // 2, y // 2, 13 + seed) > .988:
        tone -= 1.1
    return tone


def runner(x, y):
    """The gallery's long runner: four rows of darker slate set into the floor, with a bright border."""
    top, bottom = 44 * TILE + 2, 48 * TILE - 2
    if not (top <= y < bottom and 8 * TILE + 2 <= x < 52 * TILE - 2):
        return None
    edge = min(y - top, bottom - 1 - y, x - 8 * TILE - 2, 52 * TILE - 3 - x)
    if edge < 1:
        return 8.6
    if edge < 2:
        return 4.4
    u, v = x % TILE, y % TILE
    tone = 6.0 + (noise(x // TILE, y // TILE, 14) - .5) * .7 + (smooth(x, y, 8, 15) - .5) * .4
    if u == TILE - 1 or v == TILE - 1:
        return tone - 1.8
    if (u, v) in ((7, 7), (8, 8), (7, 8), (8, 7)):
        return tone + 1.6                                       # a small inlaid stud in each
    return tone + (u == 0 or v == 0) * .5


def ring(x, y):
    """The singers' ring: a polished floor inside, a worn band where they stood, footmarks in it."""
    cx, cy, rx, ry = (M.RING[0] * TILE, M.RING[1] * TILE, M.RING[2] * TILE, M.RING[3] * TILE)
    u, v = (x + .5 - cx) / rx, (y + .5 - cy) / ry
    d = hypot(u, v)
    a = atan2(v, u)
    if abs(d - 1.0) < .03 or abs(d - .8) < .03:
        return 9.2 if v < 0 else 5.0                            # the band's cut edges, lit on the far side
    if .8 < d < 1.0:
        tone = 6.0 + (smooth(x, y, 4, 21) - .5) * .5
        step = (a / (2 * pi) * 20) % 1
        if abs(step - .5) < .12 and abs(d - .9) < .045:
            tone -= 1.4                                         # a footmark, worn into the stone
        return tone
    if 1.03 < d < 1.13 and int((a / (2 * pi) * 48) % 3) == 0 and abs(d - 1.08) < .025:
        return 5.0                                              # marks cut round it
    if d < .8:
        tone = 7.8 + (smooth(x, y, 7, 22) - .5) * .4
        return tone - (abs((d * 6) % 1 - .5) < .03) * 1.0
    return None


def inlay(x, y):
    """The vault's floor: rings of brass round Odra, and a star."""
    cx, cy = 30 * TILE, 4.6 * TILE
    dx, dy = (x + .5 - cx) / 1.45, y + .5 - cy
    d = hypot(dx, dy)
    for r in (30, 34, 54):
        if abs(d - r) < .75:
            return "brass", 3.6 + (dy < 0) * 1.0
    if 34 < d < 54 and int((atan2(dy, dx) / (2 * pi) * 16) % 2) == 0 and 40 < d < 48:
        return "stone", 8.4
    return None


def circuit():
    """The groove cut in the porch's floor, from its ring round by every lamp: {(x, y): how far along it from the ring, px}."""
    cx, cy = 30 * TILE, 59 * TILE
    left, right = (tx * TILE + 8 for tx in (M.BOWLS[0][0], M.BOWLS[1][0]))
    top, foot = 54 * TILE + 5, M.BOWLS[2][1] * TILE + 6
    out = {}
    for y in range(top, cy - 23):                               # north from the ring, and along under the wall
        out[cx, y] = cy - 23 - y
    for x in range(left, right + 1):
        out[x, top] = cy - 23 - top + abs(x - cx)
    for side, edge in ((-1, left), (1, right)):                 # and out to either side, past the stands
        for x in range(cx + side * 31, edge, side):
            out[x, cy] = abs(x - cx) - 31
        for y in range(top, foot + 1):
            out[edge, y] = min(abs(edge - cx) - 31 + abs(y - cy), out.get((edge, y), 999), cy - 23 - top + abs(edge - cx) + y - top)
    return out


CIRCUIT = circuit()


def walk_line():
    """The groove up the middle of the bearer's walk, from the door round both its turns to the ring in the porch:
    {(x, y): how far along it from the door, px}."""
    out, far = {}, 0
    for (x0, y0), (x1, y1) in zip(M.WALK_LINE, M.WALK_LINE[1:]):
        dx, dy = (x1 > x0) - (x1 < x0), (y1 > y0) - (y1 < y0)
        for k in range(abs(x1 - x0) + abs(y1 - y0)):
            out[x0 + dx * k, y0 + dy * k] = far
            far += 1
    return out


WALK = walk_line()


def walked(x, y):
    """The bearer's walk: narrow flags laid across it, and two tracks worn in them either side of the groove, where the same feet
    had always gone."""
    tone = flag(x, y, 12, 14) - .3
    near = min((abs(x + .5 - x0) if x0 == x1 else abs(y + .5 - y0) for (x0, y0), (x1, y1) in zip(M.WALK_LINE, M.WALK_LINE[1:])
                if min(x0, x1) - 12 <= x <= max(x0, x1) + 12 and min(y0, y1) - 12 <= y <= max(y0, y1) + 12), default=99)
    track = max(0.0, 1 - abs(near - 7.5) / 3.4)
    if (x, y) in WALK:
        return 3.2
    tone += (7.3 - tone) * track * .7 + track * .2
    return tone + ((x - 1, y) in WALK or (x, y - 1) in WALK) * 1.1


def plinth(x, y):
    """The low block in the alcove, and the four places worn in it by somebody who stood there a very long time."""
    u, v = x - M.BEARER[0][0] * TILE, y - M.BEARER[0][1] * TILE
    if not (2 <= u < 30 and 3 <= v < 16):
        return walked(x, y) - 1.4
    if v >= 13:
        return 3.4 - (v - 13) * .5
    for cx, cy in ((7, 6), (25, 6), (6, 10), (26, 10)):
        d = hypot((u + .5 - cx) / 3.6, (v + .5 - cy) / 1.9)
        if d < 1:
            return 4.9 + d * 1.6
    return 8.7 + (v == 3 or u == 2) * .9 - (u == 29) * 1.6 - (v == 12) * .6 + (noise(x, y, 36) - .5) * .5


def steps(x, y):
    """The stair down to the ledge: treads every 8 px, worn in the middle."""
    v = (y - 64 * TILE) % 8
    mid = 1 - abs(x - 30 * TILE) / 16
    return (7.6 + mid * .6 if v < 5 else 5.0 if v < 7 else 3.4) + (noise(x // 4, y // 8, 31) - .5) * .7


def waiting_room(x, y):
    """The mourners' room: plain flags, worn smooth up the middle by everybody who ever came in, as far as the line. The line is
    a strip of slate, and the floor just short of it is worn down in a row of places, where they all stood."""
    line = M.LINE * TILE + 9
    if 0 <= y - line < 5 and 25 * TILE <= x < 35 * TILE:
        v = y - line
        end = x < 25 * TILE + 1 or x >= 35 * TILE - 1
        return 8.8 if v == 0 else 8.2 if v == 4 or end else 3.4 + (noise(x // 5, v, 32) - .5) * .8
    for n, cx in enumerate((26, 27.7, 29.3, 30.7, 32.3, 34)):
        d = hypot((x + .5 - cx * TILE) / (8 + n % 2 * 2), (y + .5 - (line + 12 + n * 5 % 3)) / 4.5)
        if d < 1:
            return 6.5 + d * 1.3 + (noise(x, y, 35) - .5) * .4
    tone = flag(x, y, 10, 20)
    worn = max(0.0, 1 - abs(x + .5 - 30 * TILE) / 30) * (y > line)
    return tone + (8.0 + (smooth(x, y, 7, 33) - .5) * .5 - tone) * worn * .75


def paint_benches(s, lm):
    """The two benches along the walls, seen from above: a slab each, worn into hollows, on three blocks."""
    for side, tx in ((1, 21), (-1, 38)):
        top, foot = M.BENCHES[0][1] * TILE + 3, (M.BENCHES[3][1] + 1) * TILE - 9
        wall = tx * TILE if side > 0 else (tx + 1) * TILE - 1
        for y in range(top, foot + 7):
            for k in range(12):
                x = wall + side * k
                if y < foot:
                    seat = (y - top) / (foot - top) * 3 % 1
                    tone = 9.0 - (k > 10) * 1.4 + (noise(x, y, 34) - .5) * .5
                    dip_ = hypot((seat - .5) * 2.3, (k - 5.5) / 4.4)
                    if dip_ < 1:
                        tone -= 1.5 * (1 - dip_ * .6) - (seat > .5) * dip_ * .8
                    tone += (y == top) * .8
                elif k < 11:
                    tone = 5.6 - (y - foot) * .35 - (y == foot) * 1.8
                else:
                    continue
                s.set_at((x, y), lit(tone, x, y, lm))
            for k in range(12, 16):                                  # what it throws on the floor
                x = wall + side * k
                s.set_at((x, y), mix(s.get_at((x, y))[:3], VOID, .42 - (k - 12) * .1))


def chips(x, y, seed, density):
    """Pale stone dust and chips: a tone bump, or None."""
    if noise(x, y, seed) > 1 - density:
        return 1.6 + noise(x, y, seed + 1) * 1.2
    return None


def floor_tone(x, y, grid):
    tx, ty = x // TILE, y // TILE
    code = grid[ty][tx]
    name = M.room((tx, ty))
    if code == M.OUT:
        return 3.0 - (y % TILE) * .18
    if name == "The Keepers' Stair":
        return steps(x, y)
    if name == "The Mourners' Room":
        return waiting_room(x, y)
    if name == "The Keepers' Door":
        return walked(x, y) if y >= M.DOOR[1] * TILE + 96 - 2 * TILE or (x, y) in WALK else flag(x, y, 2) + .5 * (1 - abs(x + .5 - 30 * TILE) / 16)
    if name == "The Bearer's Walk":
        return plinth(x, y) if (tx, ty) in M.BEARER else walked(x, y)
    if name == "Odra's Vault":
        hit = inlay(x, y)
        if hit:
            return hit
        return flag(x, y, 4, 34) + .6
    if name == "The Singers' Hall":
        t = ring(x, y)
        if t is not None:
            return t
        return flag(x, y, 3)
    if name == "The Gallery of Keepers":
        t = runner(x, y)
        return flag(x, y, 1) if t is None else t
    if name == "The Undercroft":
        t = flag(x, y, 5, 24) - .7
        if smooth(x, y, 14, 51) > .72:
            t -= .8                                             # old stains
        return t
    if name == "The Scriptorium":
        t = flag(x, y, 6)
        c = chips(x, y, 61, .035)
        return t + c if c else t
    if name == "The Hall of the Waking":
        t = flag(x, y, 7) - .3
        crack = abs(((x * .7 + y * .4) % 37) - 18) < .6 and smooth(x, y, 20, 71) > .55
        return t - 2.6 if crack else t
    if name == "The Struck Niche":
        t = flag(x, y, 8, 22) - .5
        c = chips(x, y, 81, .05)
        return t + c if c else t
    if name == "The Porch":
        cx, cy = 30 * TILE, 59 * TILE
        d = hypot(x + .5 - cx, (y + .5 - cy) * 1.3)
        if abs(d - 30) < .7 or abs(d - 24) < .6:
            return 9.0 if y < cy else 4.6
        if 24 < d < 30 and abs(((atan2(y - cy, x - cx) / (2 * pi) * 24) % 1) - .5) < .08:
            return 5.0
        if d < 24:
            return 7.9 + (smooth(x, y, 7, 23) - .5) * .4 - (d < 5) * 1.2 + (d < 2.5) * 2.4
        if (x, y) in CIRCUIT or (x, y) in WALK:
            return 3.6
        return flag(x, y, 2) + ((x - 1, y) in CIRCUIT or (x, y - 1) in CIRCUIT) * 1.0
    return flag(x, y, 9)


# --- walls ---------------------------------------------------------------------------------------------
def course(x, rise, seed=0):
    """A dressed limestone face: a cornice, a frieze of small cut marks, three courses of ashlar."""
    v = FACE_H - 1 - rise
    if v < 3:
        return (10.4 if v == 0 else 9.0 if v == 1 else 3.6) + (noise(x // 18, 0, seed) - .5) * .5
    if v < 7:                                                   # the frieze
        mark = (x % 6 in (1, 2) and v in (4, 5)) or (x % 12 == 7 and v == 5)
        return (5.2 if mark else 7.6) - (v == 6) * 1.6
    row, r = (v - 7) // 8, (v - 7) % 8
    shift = 10 if row % 2 else 0
    bx, u = (x + shift) // 20, (x + shift) % 20
    if r == 7 or u == 19:
        return 4.0
    tone = 7.6 + (noise(bx, row, seed + 1) - .5) * 1.2 + (r == 0) * .9 + (u == 0) * .5 - (r == 6) * .7
    tone += (noise(x, v, seed + 2) - .5) * .6 - (rise < 3) * 1.2
    if smooth(x, v, 4, seed + 3) > .82:
        tone -= .9                                              # a worn patch
    return tone


def top_tone(d, x, y):
    """The top of a wall seen from above: a pale coping at its edge, then rough stone, then black."""
    if d <= 2:
        return 9.6 - d * .8
    if d <= 4:
        return 4.2
    if d <= 11:
        return 5.4 - (d - 5) * .35 + (noise(x // 3, y // 3, 41) - .5) * 1.4
    return None


# --- what is cut into the walls ------------------------------------------------------------------------
def relief(surf_mask, w, h, base=7.4):
    """Shade a mask of raised pixels as low relief lit from the top left: {(x, y): tone}."""
    out = {}
    for y in range(h):
        for x in range(w):
            if surf_mask.get_at((x, y))[0] < 128:
                continue
            up = y == 0 or surf_mask.get_at((x, y - 1))[0] < 128
            left = x == 0 or surf_mask.get_at((x - 1, y))[0] < 128
            down = y == h - 1 or surf_mask.get_at((x, y + 1))[0] < 128
            right = x == w - 1 or surf_mask.get_at((x + 1, y))[0] < 128
            tone = base + (up or left) * 2.0 - (down or right) * 1.6
            out[x, y] = tone
    return out


def figure(m, x, y, h=11, back=False, arms=None):
    """A little keeper: head, shoulders, robe."""
    pygame.draw.circle(m, (255, 255, 255), (x, y), 2)
    pygame.draw.polygon(m, (255, 255, 255), ((x - 2, y + 2), (x + 2, y + 2), (x + 4, y + h), (x - 4, y + h)))
    if arms:
        pygame.draw.line(m, (255, 255, 255), (x + 2, y + 4), arms, 1)


def mural_art(key, w, h):
    """(raised mask, {(x, y): colour} of anything painted) for one mural panel, w x h px."""
    m = pygame.Surface((w, h))
    m.fill((0, 0, 0))
    paint = {}
    rng = random.Random(key)
    if key == "ring":
        for i in range(6):
            x = 6 + i * (w - 12) // 5
            figure(m, x, 4 + (i % 2), 12)
            paint[x, h - 3] = GLOW[5]
            paint[x + 1, h - 3] = GLOW[4]
    elif key == "rest":
        pygame.draw.polygon(m, (255, 255, 255), ((4, h - 2), (w // 2, 3), (w - 4, h - 2)))
        for x0 in (0, w - 14):
            pygame.draw.polygon(m, (255, 255, 255), ((x0, h - 2), (x0 + 7, h - 9), (x0 + 14, h - 2)))
        for ex in (w // 2 - 5, w // 2 + 3):
            for i in range(3):
                paint[ex + i, 12] = LIME[2]                     # its eyes, shut
    elif key == "bearer":                                       # stooped, going in at the door with somebody on its back
        pygame.draw.rect(m, (255, 255, 255), (w - 8, 1, 8, h - 2))
        for y in range(4, h - 1):
            for x in range(w - 6, w - 1):
                paint[x, y] = LIME[1]
        for i in range(2):
            figure(m, 2 + i * 4, 10, 8)
        shape = ("....bbbbbb...",                               # b: who it is carrying. x: the bearer
                 "...bbbbbbbb..",
                 "....bbbbbbxx.",
                 ".....xxxxxxxx",
                 "....xxxxxxxxx",
                 "....xxxxxxxx.",
                 "...xxxxxxx...",
                 "...xxxxxx....",
                 "...xxx.xxx...",
                 "...xx...xx...",
                 "..xxx...xxx..")
        for y, row in enumerate(shape):
            for x, c in enumerate(row):
                if c != ".":
                    m.set_at((8 + x, y + h - 12), (255, 255, 255))
                    paint[8 + x, y + h - 12] = LIME[10 if c == "b" else 7 if y < 5 else 6]
        for x in (12, 15):
            paint[x, h - 11] = LIME[6]                          # the cloth, tied
        paint[19, h - 9] = SUN[5]
    elif key == "wait":                                         # two lines of the old hand
        for row in range(2):
            for i in range(5 - row):
                word = ("vela", "dorma", "shala", "nul", "kanta")[(i + row * 2) % 5]
                for x, y in PLW.carve_mask(word, .055, (2 + i * 5 + row * 2 - 30 * .055, 1 + row * 9), (w, h)):
                    if y < 9 + row * 9:
                        paint[x, y] = LIME[3]
    elif key == "carry":
        for i in range(3):
            x = 6 + i * 10
            figure(m, x, 5, 12)
            pygame.draw.rect(m, (255, 255, 255), (x - 3, 1, 7, 4))
        figure(m, 40, 2, 15)
        paint[43, 9] = GLOW[6]
        paint[44, 9] = GLOW[5]
        paint[43, 10] = GLOW[4]
        for y in range(4, h - 2, 4):
            for x in range(50, w - 2):
                if int(2 * sin(x * .5 + y)) == 0:
                    paint[x, y + int(1.5 * sin(x * .45 + y))] = LIME[4]
    elif key == "waking":
        for y in range(h - 6, h - 1, 3):
            for x in range(2, w - 2):
                if (x + y) % 3:
                    paint[x, y + int(1.4 * sin(x * .5 + y))] = RED[2]
        pts = [(2, h - 9)] + [(x, h - 12 - (x % 9 < 5) * 4) for x in range(6, w - 4, 5)] + [(w - 2, h - 9)]
        pygame.draw.lines(m, (255, 255, 255), False, pts, 2)
        pygame.draw.ellipse(m, (255, 255, 255), (w // 2 - 9, 1, 18, 14))
        for ex in (w // 2 - 4, w // 2 + 3):
            paint[ex, 6] = EMBER[4]
            paint[ex + 1, 6] = EMBER[3]
    elif key == "law":
        words = ("nul", "veska", "kanta")
        scale = .1
        for i, word in enumerate(words):
            carved = PLW.carve_mask(word, scale, (6 + i * 18 - 30 * scale, 1), (w, h))
            for p in carved:
                m.set_at(p, (255, 255, 255))
    elif key == "turned":
        for i in range(4):
            figure(m, 6 + i * 9, 5, 12)
        figure(m, w - 10, 4, 13, arms=(w - 4, 6))
        for y in range(3, 8):
            for x in range(w - 13, w - 7):
                if rng.random() < .6:
                    paint[x, y] = LIME[3]                       # scraped off
    elif key.startswith("night"):
        n = int(key[-1])
        if n == 1:
            figure(m, 10, 6, 12, arms=(16, 4))
            pygame.draw.rect(m, (255, 255, 255), (20, 4, 5, h - 6))
            paint[22, 9] = LIME[2]
        elif n == 2:
            pygame.draw.polygon(m, (255, 255, 255), ((2, h - 8), (12, 3), (20, h - 8)))
            pygame.draw.polygon(m, (255, 255, 255), ((26, h - 8), (36, 4), (w - 2, h - 8)))
            for y in range(h - 6, h - 1, 3):
                for x in range(2, w - 2):
                    if (x + y) % 3:
                        paint[x, y + int(sin(x * .6 + y))] = RED[2]
        elif n == 3:
            for i in range(5):
                x = 5 + i * (w - 10) // 4
                figure(m, x, 4, 11)
                paint[x, h - 3] = LIME[2] if i % 2 else GLOW[4]
        else:
            pygame.draw.polygon(m, (255, 255, 255), ((14, h - 2), (32, 6), (w - 2, h - 2)))
            figure(m, 10, 6, 13, arms=(16, 10))
            for x in range(2, w - 2, 3):
                paint[x, 2] = SUN[4]
    return m, paint


def paint_mural(s, key, tiles, lm, art=mural_art):
    """art(key, w, h) draws the panel, as mural_art does."""
    xs = [t[0] for t in tiles]
    floor_y = tiles[0][1] * TILE
    x0, x1 = min(xs) * TILE + 2, (max(xs) + 1) * TILE - 2
    y0, y1 = floor_y - FACE_H + 8, floor_y - 4
    w, h = x1 - x0, y1 - y0
    for y in range(y0 - 1, y1 + 1):                             # the panel's frame, then its recessed ground
        for x in range(x0 - 1, x1 + 1):
            edge = x in (x0 - 1, x1) or y in (y0 - 1, y1)
            tone = (9.2 if (x == x0 - 1 or y == y0 - 1) else 4.2) if edge else 6.0 + (noise(x, y, 91) - .5) * .7
            s.set_at((x, y), lit(tone, x, y, lm))
    mask, paint = art(key, w, h)
    for (x, y), tone in relief(mask, w, h).items():
        s.set_at((x0 + x, y0 + y), lit(tone, x0 + x, y0 + y, lm))
    for (x, y), color in paint.items():
        if 0 <= x < w and 0 <= y < h:
            s.set_at((x0 + x, y0 + y), color)


def paint_niche(s, tile, lm, struck=False, stone=False):
    """An arched burial niche in the face over this floor tile, with what was left in it."""
    tx, ty = tile
    cx, top, bottom = tx * TILE + 8, ty * TILE - FACE_H + 7, ty * TILE - 6
    for y in range(top, bottom):
        for x in range(cx - 6, cx + 6):
            u = x + .5 - cx
            if y < top + 6 and hypot(u, y + .5 - (top + 6)) > 6:
                continue
            depth = min(abs(u + 6), abs(6 - u), y - top + 1)
            tone = 2.2 + (depth < 1.5) * 2.2 * (u < 0 or y < top + 2) - (depth < 1.5) * .6 * (u > 0)
            s.set_at((x, y), lit(tone, x, y, lm, glow=.2))
    base = bottom - 1
    if stone:                                                   # a blue Call Stone, gone dark
        for y in range(base - 5, base):
            for x in range(cx - 3, cx + 3):
                if hypot(x + .5 - cx, y + .5 - (base - 2.5)) < 2.8:
                    s.set_at((x, y), GLOW[1] if x + y > cx + base - 3 else GLOW[2])
        s.set_at((cx - 1, base - 4), GLOW[4])
    elif not struck:                                            # an urn
        for y in range(base - 8, base):
            for x in range(cx - 4, cx + 4):
                bulge = 3.2 - abs(y - (base - 4)) * .35
                if abs(x + .5 - cx) < bulge or (y == base - 8 and abs(x + .5 - cx) < 2.5):
                    s.set_at((x, y), ramp(BRASS, 3.4 - (x - cx) * .5 + (y == base - 8)))
    for x in range(cx - 5, cx + 5):                             # the name plate under it
        for y in (bottom, bottom + 1, bottom + 2):
            tone = 8.6 if y == bottom else 7.0
            if not struck and y == bottom + 1 and x % 2 == 0 and abs(x - cx) < 4:
                tone = 4.2
            if struck and noise(x, y, 97) > .35:
                tone = 3.4 + noise(x, y, 98) * 2                # cut away, stroke by stroke
            s.set_at((x, y), lit(tone, x, y, lm))


def paint_river_door(s, lm):
    """The river door in the vault's north wall, behind Odra: two leaves as wide as the stair they shut off, a glyph
    on each that nobody here has learned, and between them a slot for the key."""
    (x0t, ty), _ = M.RIVER_DOOR
    x0, y0 = x0t * TILE, ty * TILE - FACE_H
    for v in range(FACE_H):
        for u in range(2 * TILE):
            x, y = x0 + u, y0 + v
            side = min(u, 31 - u)                               # both halves the same, but for the light
            left = u < 16
            if side < 3:                                        # pilasters
                tone = (9.6, 7.6, 4.8)[side] if left else (4.8, 6.8, 8.2)[side]
                tone -= (v in (4, 27)) * 1.6
            elif v < 4:                                         # the lintel
                tone = 10.0 if v == 0 else 7.8 if v < 3 else 3.6
            else:
                tone = 6.4 + (smooth(x, y, 5, 99) - .5) * .8 - (v > 28) * 1.0
                if side in (4, 14) or v in (6, 29):
                    tone = 4.4 if (side == 4) == left or v == 6 else 8.2      # a panel sunk in each leaf
            s.set_at((x, y), lit(tone, x, y, lm))
    for middle, word in ((9.5, "rivo"), (22.5, "luma")):
        carved = {(x0 + u, y0 + v) for u, v in PLW.carve_mask(word, .105, (middle - 30 * .105, 9), (2 * TILE, FACE_H))}
        for x, y in carved:
            s.set_at((x, y), LIME[2])
        for x, y in carved:
            if (x + 1, y + 1) not in carved:
                s.set_at((x + 1, y + 1), LIME[8])
    for y in range(y0 + 4, y0 + FACE_H):                        # a cold seam between them
        s.set_at((x0 + 15, y), GLOW[3] if y % 3 else GLOW[2])
        s.set_at((x0 + 16, y), GLOW[2] if y % 3 else GLOW[1])
    for y in range(y0 + 16, y0 + 21):                           # and the slot, about as big as a thumb
        for x in range(x0 + 14, x0 + 18):
            s.set_at((x, y), LIME[1] if y < y0 + 20 else LIME[8])


def paint_shelves(s, lm):
    """Racks of verse tablets in the scriptorium's north wall."""
    for tx in (2, 3, 11, 12, 13):
        for shelf in range(2):
            top = 18 * TILE + 8 + shelf * 11
            for x in range(tx * TILE + 1, tx * TILE + 15):
                s.set_at((x, top + 9), lit(9.0, x, top + 9, lm))
                s.set_at((x, top + 10), lit(4.0, x, top + 10, lm))
                for y in range(top, top + 9):
                    slot = (x - tx * TILE - 1) % 5
                    tone = 2.4 if slot == 4 else 7.2 - slot * .3 + (y == top) * 1.2 + (noise(x // 5, y, 101) - .5)
                    s.set_at((x, y), lit(tone, x, y, lm))


def paint_sconces(s, lm, lamps=LAMPS):
    for x, y in lamps:
        x, y = int(x), int(y)
        for dy in range(6, 13):
            s.set_at((x, y + dy), lit(3.4 if dy < 12 else 6.0, x, y + dy, lm, glow=.2))
        for dx in range(-3, 4):
            s.set_at((x + dx, y + 5), lit(8.0 if dx < 0 else 5.4, x + dx, y + 5, lm, glow=.2))
            s.set_at((x + dx, y + 6), lit(3.0, x + dx, y + 6, lm, glow=.2))


def paint_seal(s, key, lm, seals=M.SEALS):
    """A seal, shut: a carved slab between pilasters, a row of empty sockets for its glyphs, a ring
    cut below them, and the blue seam down the middle where it will part."""
    x0t, top, answer = seals[key][:3]
    x0, y0 = x0t * TILE, (top + 2) * TILE
    n = len(answer)
    for v in range(FACE_H):
        for u in range(2 * TILE):
            x, y = x0 + u, y0 + v
            if u < 3 or u > 28:                                 # pilasters
                tone = 9.6 if u in (0, 29) else 7.2 if u in (1, 30) else 4.6
                tone -= (v in (4, 27)) * 1.6
            elif v < 4:                                         # the lintel
                tone = 10.0 if v == 0 else 7.6 if v < 3 else 3.8
            else:
                tone = 8.6 + (smooth(x, y, 6, 111) - .5) * .7 - (v > 28) * 1.2
                if u in (4, 27) or v == 5:
                    tone = 6.0                                  # an inset border
            s.set_at((x, y), lit(tone, x, y, lm, glow=.3))
    span = 22 / n
    for i in range(n):                                          # the sockets, empty
        cx = x0 + 5 + span * (i + .5)
        for y in range(y0 + 9, y0 + 18):
            for x in range(int(cx - 2), int(cx + 3)):
                tone = 2.4 if (x > int(cx - 2) and y > y0 + 9) else 4.2
                if y == y0 + 17:
                    tone = 9.4
                s.set_at((x, y), lit(tone, x, y, lm, glow=.15))
        s.set_at((int(cx), y0 + 13), GLOW[2])
    cx, cy = x0 + 16, y0 + 24                                   # a ring cut below them
    for y in range(cy - 5, cy + 5):
        for x in range(cx - 6, cx + 6):
            d = hypot(x + .5 - cx, (y + .5 - cy) * 1.2)
            if abs(d - 4.4) < .7:
                s.set_at((x, y), lit(4.0 if y > cy else 9.6, x, y, lm))
    for y in range(y0 + 4, y0 + FACE_H):
        s.set_at((x0 + 16, y), GLOW[5] if y % 3 else GLOW[4])
        s.set_at((x0 + 15, y), mix(s.get_at((x0 + 15, y))[:3], GLOW[3], .45))


def wall_letters():
    """[(x, y)] of the word that lies across the porch's south wall while it is shut, three times over, in map px. The old hand is
    written down a stone, so along a wall it lies on its side."""
    _, units = PLW.word_strokes(M.DOOR_WORD)
    scale, tall = min(.16, 27 / units), 12
    word = PLW.carve_mask(M.DOOR_WORD, scale, (tall / 2 - 30 * scale, 1), (tall, 30))
    top, long = min(y for _, y in word), max(y for _, y in word) - min(y for _, y in word) + 1
    middle, foot = (M.DOOR[0] + 1) * TILE, M.WALK_TOP * TILE + 4
    return [{(round(middle + n * (long + 3) - long / 2) + y - top, foot + tall - 1 - x) for x, y in word} for n in (-1, 0, 1)]


# --- the whole tomb -------------------------------------------------------------------------------------
def paint(open_seals, lm, walk=True):
    grid = solid_grid(open_seals, walk)
    face = faces(grid)
    dist = wall_distance(grid, face)
    s = pygame.Surface((W, H))
    for y in range(H):
        g = grid[y // TILE]
        row = dist[y]
        for x in range(W):
            code = g[x // TILE]
            if code == M.ROCK:
                if (x, y) in face:
                    rise = face[x, y]
                    tone = course(x, rise, 40)
                    if rise < 6 and noise(x // 2, rise, 44) > .78 + rise * .03:
                        tone -= 1.4                             # grime at the foot
                    s.set_at((x, y), lit(tone, x, y, lm, glow=.36))
                    continue
                t = top_tone(row[x], x, y)
                if t is None:
                    s.set_at((x, y), VOID)
                else:
                    color = lit(t, x, y, lm, glow=.18)
                    fade = max(0, (row[x] - 6) / 6)
                    s.set_at((x, y), mix(color, VOID, min(1, fade * .8)))
                continue
            tone = floor_tone(x, y, grid)
            brass = False
            if isinstance(tone, tuple):
                kind, tone = tone
                brass = kind == "brass"
            for back, less in ((1, 2.2), (2, 1.6), (4, 1.0), (7, .45)):    # shade at a wall's foot
                if y >= back and grid[(y - back) // TILE][x // TILE] == M.ROCK:
                    tone -= less
                    break
            if brass:
                bright = light(lm, x, y)[0]
                s.set_at((x, y), ramp(BRASS, tone + (bright - 1) * 1.6 + threshold(x, y) * .6))
            else:
                s.set_at((x, y), lit(tone, x, y, lm))
    return s, grid


def shadows(s):
    """Soft shade at the foot of everything that stands."""
    def oval(cx, cy, rx, ry, strength=.45):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            for x in range(int(cx - rx), int(cx + rx) + 1):
                d = ((x + .5 - cx) / rx) ** 2 + ((y + .5 - cy) / ry) ** 2
                if d <= 1 and 0 <= x < W and 0 <= y < H:
                    s.set_at((x, y), mix(s.get_at((x, y))[:3], VOID, strength * (1 - d * .5)))
    for x, y in M.PILLARS:
        oval(x * TILE + 10, (y + 1) * TILE - 1, 9, 3.2)
    for x, y in M.STELES:
        oval(x * TILE + 10, (y + 1) * TILE - 1, 9, 3)
    for x, y in M.BOWLS:
        oval(x * TILE + 9, (y + 1) * TILE - 1, 7, 2.6)
    oval(M.DOOR_SHRINE[0] * TILE + 9, (M.DOOR_SHRINE[1] + 1) * TILE - 1, 9, 3)
    (x, y), _ = M.SARCOPHAGUS
    oval(x * TILE + 18, (y + 1) * TILE, 19, 4)
    (x, y), _ = M.TABLET
    oval(x * TILE + 17, (y + 1) * TILE - 1, 17, 3.4)


def details(s, lm):
    """What is cut into the walls and lies on the floor."""
    for tile, (name, _) in M.NICHES.items():
        paint_niche(s, tile, lm, stone=name == "the stone")
    paint_niche(s, M.STRUCK_NICHE[0], lm, struck=True)
    for key, (tiles, _) in M.MURALS.items():
        paint_mural(s, key, tiles, lm)
    paint_river_door(s, lm)
    paint_shelves(s, lm)
    paint_sconces(s, lm)
    paint_sconces(s, lm, [lamp_spot(tile) for tile in M.DOOR_LAMPS])
    paint_benches(s, lm)
    rng = random.Random(5)
    for cx, cy, n in ((56 * TILE, 26 * TILE, 9), (46 * TILE + 6, 21 * TILE, 6), (15 * TILE, 32 * TILE, 5)):
        for _ in range(n):                                      # fallen stones in the corners
            bx, by, r = cx + rng.uniform(-10, 10), cy + rng.uniform(-6, 8), rng.uniform(2, 4.5)
            for y in range(int(by - r), int(by + r) + 1):
                for x in range(int(bx - r), int(bx + r) + 1):
                    d = hypot(x + .5 - bx, (y + .5 - by) * 1.3)
                    if d < r:
                        s.set_at((x, y), lit(7.6 - (x - bx + y - by) / r * 1.6 - (d > r - 1) * 1.4, x, y, lm))


# --- standing things ----------------------------------------------------------------------------------
def stone_shape(x, y, w, h):
    """The teaching stone's slab: rounded shoulders."""
    if y < 4:
        return hypot(max(0, abs(x + .5 - w / 2) - (w / 2 - 5)), 4 - y) < 4.6
    return 2 <= x < w - 2


def teaching_stone(word, rubbed):
    """A pale upright slab on a plinth, one word cut down its face; blue in the cut once rubbed."""
    w, h = 26, 54
    s = surface(w, h)
    body_h = 44
    for y in range(body_h, h - 1):                              # the plinth
        for x in range(1, w - 1):
            tone = 8.0 - (y - body_h) * .7 - ((x + (y > body_h + 4) * 4) % 8 == 0) * 2 + (noise(x, y, 121) - .5)
            s.set_at((x, y), ramp(LIME, tone))
    for y in range(body_h + 1):
        for x in range(w):
            if not stone_shape(x, y, w, body_h):
                continue
            light_ = (w - x) / w * .55 + (body_h - y) / body_h * .45
            tone = 6.0 + light_ * 3.6 + (noise(x, y, 122) - .5) * .7
            if not stone_shape(x - 1, y, w, body_h) or not stone_shape(x, y - 1, w, body_h):
                tone += 1.6
            s.set_at((x, y), ramp(LIME, tone))
    _, units = PLW.word_strokes(word)
    scale = min(.18, 36 / units)
    gh = units * scale
    carved = PLW.carve_mask(word, scale, (w / 2 - 30 * scale - .4, 5 + (36 - gh) / 2), (w, h))
    carved = {p for p in carved if stone_shape(*p, w, body_h) and p[1] < body_h - 1}
    for x, y in carved:
        s.set_at((x, y), (150, 206, 244) if rubbed else ramp(LIME, 3.4))
    for x, y in carved:
        below = (x, y + 1)
        if below not in carved and stone_shape(*below, w, body_h):
            s.set_at(below, mix(s.get_at(below)[:3], (70, 130, 200) if rubbed else LIME[10], .55))
    if rubbed:
        for y in range(6, body_h - 4):
            for x in range(4, w - 4):
                if (x, y) not in carved and noise(x, y, 123) > .55 and stone_shape(x, y, w, body_h):
                    s.set_at((x, y), mix(s.get_at((x, y))[:3], (52, 48, 56), .28))   # charcoal haze
    soft_outline(s)
    return s


def pillar(h=50):
    """A column, round from its foot to its top: a stepped base, a fluted shaft that draws in as it goes up, and a capital that
    opens out again under the slab it carries."""
    w = 20
    s, cx = surface(w, h), w / 2
    tone = lambda base, much: lambda a, v, light, x, y: ramp(LIME, base + light * much + (noise(x, y, 131) - .5) * .4)
    PR.drum(s, cx, h - 7, h - 4, 9.4, tone(4.2, 4.8))                         # the base, in two rings
    PR.disc(s, cx, h - 7, 9.4, tone(6.4, 3.4))
    PR.drum(s, cx, h - 10, h - 8, 7.9, tone(5.0, 5.0))
    PR.disc(s, cx, h - 10, 7.9, tone(5.6, 3.0))
    shaft = lambda y: 5.5 + (y - 7) / (h - 17) * 1.4

    def fluted(a, v, light, x, y):
        turn = a / shaft(v)                                                   # the flutes are closer together toward the edges
        cut = min(abs(turn - way) for way in (-.98, -.5, 0, .5, .98))
        return ramp(LIME, 3.9 + light * 6.0 - (cut < .1) * 1.6 + (noise(x, y, 131) - .5) * .4)

    PR.drum(s, cx, 6, h - 10, shaft, fluted)
    PR.shade_under(s, cx, 10, 5.5, INK, ((0, .42), (1, .26), (2, .12)))
    PR.drum(s, cx, 9, 9.6, 6.4, tone(4.6, 5.4))                               # a ring round its neck,
    PR.drum(s, cx, 6, 8.6, lambda y: 8.4 - (y - 6) * 1.0, tone(3.6, 4.6))     # the capital, opening out,
    PR.drum(s, cx, 2.5, 5, 9.5, tone(4.8, 5.4))                               # and the slab it carries
    PR.disc(s, cx, 2.5, 9.5, tone(7.0, 2.6))
    soft_outline(s)
    return s


def sarcophagus():
    w, h = 36, 32
    s = surface(w, h)
    for y in range(h):
        for x in range(w):
            if y < 18:                                          # the lid, seen from above
                if 2 <= x < w - 2 and y >= 2:
                    tone = 9.0 - (y - 2) * .08 - x / w * 1.6 + (noise(x, y, 141) - .5) * .5
                    if x in (2, w - 3) or y == 2:
                        tone += 1.2
                    s.set_at((x, y), ramp(LIME, tone))
            elif 1 <= x < w - 1:                                # its side
                tone = 6.2 - (y - 18) * .15 + ((x - 1) % 7 == 0) * -1.6 - (y == 18) * 2
                s.set_at((x, y), ramp(LIME, tone))
    # Odra, carved on the lid: head, hands folded on a little lamp.
    for y in range(4, 16):
        for x in range(8, 28):
            hx = (x + .5 - 18)
            body = abs(hx) < 4.5 - abs(y - 10) * .12 and 5 < y < 16
            head = hypot(x + .5 - 9.5, y + .5 - 10) < 3.2
            if head or (x > 11 and abs(y + .5 - 10) < 3.6 - (x - 12) * .08):
                s.set_at((x, y), ramp(LIME, 10.6 - (y > 10) * 1.6))
    s.set_at((19, 10), GLOW[5])
    s.set_at((20, 10), GLOW[4])
    soft_outline(s)
    return s


def tablet():
    w, h = 34, 26
    s = surface(w, h)
    for x0 in (3, w - 6):                                       # the trestle's legs
        for y in range(14, h):
            for x in range(x0, x0 + 3):
                s.set_at((x, y), ramp(rgb("2a1d14", "4a3322", "6c4c32", "8e6a48"), 2.4 - (x - x0) * .8))
    for y in range(9, 15):
        for x in range(1, w - 1):
            s.set_at((x, y), ramp(rgb("2a1d14", "4a3322", "6c4c32", "8e6a48"), 3.2 - (y - 9) * .5))
    for y in range(1, 11):                                      # the tablet, half cut
        for x in range(4, w - 4):
            tone = 9.4 - (y - 1) * .1 - x / w * 1.4 + (noise(x, y, 151) - .5) * .4
            if x < 17 and y in (3, 5, 7) and (x % 3):
                tone = 4.4
            s.set_at((x, y), ramp(LIME, tone))
    for x, y in ((21, 5), (22, 5), (23, 4)):                    # the chisel, where she stopped
        s.set_at((x, y), (120, 124, 134))
    s.set_at((24, 4), (66, 50, 36))
    s.set_at((25, 3), (66, 50, 36))
    soft_outline(s)
    return s


def lamp_frames():
    """A keepers' lamp: a small blue flame in its cup, with a halo. 32 x 32, the flame at (16, 17)."""
    frames = []
    for f in range(4):
        s = surface(32, 32)
        sway = (0, 1, 0, -1)[f]
        for y in range(32):
            for x in range(32):
                d = hypot(x + .5 - 16, (y + .5 - 15) * 1.15)
                if d < 11:
                    a = int(44 * (1 - d / 11) ** 2 * (1 + (f % 2) * .15))
                    if a > 2:
                        s.set_at((x, y), (*GLOW[5], a))
        for y in range(9, 19):
            k = (y - 9) / 9
            half = 2.6 * sin(k * pi * .95) + .3
            cx = 16 + sway * (1 - k)
            for x in range(13, 20):
                u = x + .5 - cx
                if abs(u) < half:
                    tone = 7 if abs(u) < half * .4 and y > 12 else 5 if abs(u) < half * .75 else 4
                    s.set_at((x, y), (*GLOW[tone], 255))
        frames.append(s)
    return frames


# --- the puzzle's own pictures -------------------------------------------------------------------------
GLYPH_SCALE = .2
SOCKET_W, SOCKET_H = M.SOCKET_W, M.SOCKET_H


def glyph(word, lit_):
    """A word as the puzzle shows it in a socket: cut dark, or answering in blue."""
    s = surface(SOCKET_W, SOCKET_H)
    _, units = PLW.word_strokes(word)
    gh = units * GLYPH_SCALE
    carved = PLW.carve_mask(word, GLYPH_SCALE, (SOCKET_W / 2 - 30 * GLYPH_SCALE - .5, (SOCKET_H - gh) / 2 - 2),
                            (SOCKET_W, SOCKET_H))
    for x, y in carved:
        s.set_at((x, y), (178, 226, 252, 255) if lit_ else (*LIME[2], 255))
        below = (x, y + 1)
        if below not in carved and y + 1 < SOCKET_H:
            s.set_at(below, (*GLOW[3], 200) if lit_ else (*LIME[10], 180))
    if lit_:
        for x, y in carved:
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y - 1)):
                if (nx, ny) not in carved and 0 <= nx < SOCKET_W and 0 <= ny < SOCKET_H and s.get_at((nx, ny))[3] == 0:
                    s.set_at((nx, ny), (*GLOW[4], 120))
    return s


def socket_panel(n):
    """The close-up of a seal with n sockets: the slab between its jambs, lit from above."""
    w, h = 28 + n * (SOCKET_W + 8), 100
    s = pygame.Surface((w, h))
    rng = random.Random(n)
    for y in range(h):
        for x in range(w):
            if x < 8 or x >= w - 8:
                tone = 9.4 if x in (0, w - 8) else 6.0 - (x % 8 == 7) * 2
            elif y < 10:
                tone = 10.4 if y == 0 else 8.0 if y < 8 else 3.6
            else:
                tone = 8.4 + (smooth(x, y, 9, 161) - .5) * 1.0 - (y - 10) / h * 1.4 + (noise(x, y, 162) - .5) * .5
            s.set_at((x, y), ramp(LIME, tone))
    for i in range(n):
        x0, y0 = 14 + i * (SOCKET_W + 8), 22
        for y in range(y0 - 2, y0 + SOCKET_H + 2):
            for x in range(x0 - 2, x0 + SOCKET_W + 2):
                inside = x0 <= x < x0 + SOCKET_W and y0 <= y < y0 + SOCKET_H
                if inside:
                    tone = 3.5 + (y - y0) / SOCKET_H * .9 - (x == x0 or y == y0) * 1.4
                else:
                    tone = 10.0 if (x < x0 or y < y0) else 5.0
                s.set_at((x, y), ramp(LIME, tone))
    seam = w // 2
    for y in range(10, h):
        if not any(14 + i * (SOCKET_W + 8) - 2 <= seam < 14 + i * (SOCKET_W + 8) + SOCKET_W + 2 and 20 <= y < 84 for i in range(n)):
            s.set_at((seam, y), GLOW[4] if y % 5 else GLOW[3])
    for _ in range(18):                                         # weathering
        x, y = rng.randrange(10, w - 10), rng.randrange(12, h - 4)
        for k in range(rng.randrange(2, 6)):
            put(s, x + k, y + (k % 2), LIME[5])
    return s


# --- out ---------------------------------------------------------------------------------------------
def patch_box(key, seals=M.SEALS):
    x0t, top = seals[key][:2]
    return x0t * TILE - 6, top * TILE - 4, (x0t + 2) * TILE + 6, (top + 4) * TILE + 9


def seal_frames(key, shut, open_, seals=M.SEALS):
    """The seal over its gap: shut, then its slab parting from the seam outward."""
    x0, y0, x1, y1 = patch_box(key, seals)
    left = seals[key][0] * TILE
    seam = left + TILE
    frames = []
    for f in range(5):
        s = pygame.Surface((x1 - x0, y1 - y0))
        reach = f / 5 * (TILE + 1)
        for y in range(y0, y1):
            for x in range(x0, x1):
                gone = left <= x < left + 2 * TILE and abs(x + .5 - seam) < reach
                s.set_at((x - x0, y - y0), (open_ if gone else shut).get_at((x, y)))
        frames.append(s)
    return frames


def wall_frames(walled, open_):
    """The porch's south wall over the mouth of the walk: shut (0), then drawing apart (1-4) with the hall coming up behind it.
    walled: the tomb painted as though there were no hall there."""
    x0, y0, x1, y1 = M.WALL_BOX
    left, foot = M.DOOR[0] * TILE, (M.WALK_TOP + 4) * TILE
    seam = left + TILE
    frames = []
    for f in range(5):
        s = pygame.Surface((x1 - x0, y1 - y0))
        back = round(f / 5 * TILE)
        for y in range(y0, y1):
            for x in range(x0, x1):
                off = abs(x + .5 - seam)
                here = mix(walled.get_at((x, y))[:3], open_.get_at((x, y))[:3], f / 5)
                if left <= x < left + 2 * TILE and y < foot and off > back:       # the leaf itself moves
                    here = walled.get_at((x - back if x >= seam else x + back, y))[:3]
                    if f and off < back + 2:                    # and shows its edge
                        here = mix(here, LIME[8 if off < back + 1 else 4], .75 * max(0, 1 - (y - y0) / 26))
                s.set_at((x - x0, y - y0), here)
        frames.append(s)
    return frames


def main(folder=OUT):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    pygame.init()
    lm = light_map()
    print("light", flush=True)
    open_, _ = paint(True, lm)
    details(open_, lm)
    shadows(open_)
    print("open", flush=True)
    shut, _ = paint(False, lm)
    details(shut, lm)
    shadows(shut)
    for key in M.SEALS:
        paint_seal(shut, key, lm)
    print("shut", flush=True)
    for f, frame in enumerate(wall_frames(paint(True, lm, walk=False)[0], open_)):
        pygame.image.save(frame, str(folder / f"wall-{f}.png"))
    pygame.image.save(open_, str(folder / "ground.png"))
    for key in M.SEALS:
        for f, frame in enumerate(seal_frames(key, shut, open_)):
            pygame.image.save(frame, str(folder / f"seal-{key}-{f}.png"))
    for f, frame in enumerate(lamp_frames()):
        pygame.image.save(frame, str(folder / f"lamp-{f}.png"))
    for word in M.WORDS:
        pygame.image.save(teaching_stone(word, False), str(folder / f"stone-{word}.png"))
        pygame.image.save(teaching_stone(word, True), str(folder / f"stone-{word}-rubbed.png"))
        pygame.image.save(glyph(word, False), str(folder / f"glyph-{word}.png"))
        pygame.image.save(glyph(word, True), str(folder / f"glyph-{word}-lit.png"))
    for n in sorted({len(answer) for _, _, answer, _, _ in M.SEALS.values()}):
        pygame.image.save(socket_panel(n), str(folder / f"socket-{n}.png"))
    pygame.image.save(pillar(), str(folder / "pillar.png"))
    pygame.image.save(sarcophagus(), str(folder / "sarcophagus.png"))
    pygame.image.save(tablet(), str(folder / "tablet.png"))
    print("done", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
