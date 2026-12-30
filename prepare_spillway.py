"""Bake the Spillway under Windehus: its floor and walls, its moving water, and what stands in it.

Writes into assets/spillway/:
    ground.png        the whole map (spillway.GRID), walls and lamplight and daylight baked in
    water-<f>.png     six frames of the water alone, clear everywhere else, for laying on ground
    pillar.png        24 x 46, standing on its bottom row
    shaft.png         the daylight that falls from the well onto Senbranka's island
    arch-town.png     the drain arch in the retaining wall under the square (32 x 32)
    arch-cliff.png    the culvert in the cliff beside the grassland falls (16 x 32)

The stone is the town's own retaining-wall slate, gone dark and wet, and every slab of it is cracked
or patched. The chamber round Senbranka is the one place laid in pale stone, without a joint.

Run with the project venv (pygame):  python prepare_spillway.py [folder]
"""
from math import atan2, exp, hypot, sin
from pathlib import Path
import sys

import pygame

from prepare_river import WATER as RIVER_WATER, ripples, tile_wave
from prepare_stones import join_rows
from prepare_town_tiles import BRONZE, INK, IRON, MOSS, SHADE, TUFT, WALL, mix, noise, put, ramp, surface
import spillway as S

OUT = Path(__file__).resolve().parent / "assets" / "spillway"
TILE = S.TILE
W, H = S.WIDTH * TILE, S.HEIGHT * TILE
FACE_H = 32                          # a wall's face fills the two rows above the floor it stands on
BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))


def rgb(*colors):
    return tuple(tuple(int(c[i:i+2], 16) for i in (0, 2, 4)) for c in colors)


COOL = rgb("0a0c12", "131821", "1e2631", "2c3744", "3d4a58", "52606e", "6c7a86", "8c989f")
WARM = rgb("0e0b0d", "1e1719", "332724", "4d3b32", "6b5342", "8c6e54", "b08d68", "d2b082")
PALE = rgb("15161f", "2a2c3a", "474a5a", "6b6d7b", "9493a0", "bab5b8", "dcd5cb", "f4eddc")
GLOW = rgb("1c1512", "3c2c22", "63492f", "94703f", "c09a58", "e0c07c", "f4dea4", "fff4d0")
DEEP = rgb("080d14", "0e1a26") + RIVER_WATER
CX, CY = S.STONE[0] * TILE + 8, S.STONE[1] * TILE + 8       # the middle of the chamber
ISLAND, MOAT = 43, 58
RX, RY, ROUND = 104, 73, 2.6                                 # the chamber wall's curve


def threshold(x, y):
    return (BAYER[y % 4][x % 4] + .5) / 16


# --- what is where, pixel by pixel --------------------------------------------------------------
def regions():
    """Rows of one code a pixel: the map's tiles, with the chamber cut round."""
    rows = [[S.at(x // TILE, y // TILE) for x in range(W)] for y in range(H)]
    for y in range(3 * TILE - 2, 12 * TILE):
        for x in range(8 * TILE, 21 * TILE):
            u, v = (x + .5 - CX) / RX, (y + .5 - CY) / RY
            d = hypot(x + .5 - CX, y + .5 - CY)
            if 192 <= x < 272 and y >= CY + 50:
                rows[y][x] = S.BRIDGE if 224 <= x < 240 else S.WATER
            elif abs(u) ** ROUND + abs(v) ** ROUND > 1:
                rows[y][x] = S.ROCK
            elif ISLAND < d < MOAT:
                slab = 112 <= y < 128 or 224 <= x < 240 and y > CY
                rows[y][x] = S.BRIDGE if slab else S.WATER
            else:
                rows[y][x] = S.FLOOR
    return rows


def faces(rows):
    """{(x, y): height above the floor} for every pixel of wall seen from the front."""
    out = {}
    for x in range(W):
        for y in range(1, H):
            if rows[y][x] != S.ROCK and rows[y-1][x] == S.ROCK:
                for rise in range(FACE_H):
                    if y - 1 - rise < 0 or rows[y-1-rise][x] != S.ROCK:
                        break
                    out[x, y - 1 - rise] = rise
    return out


def distances(inside):
    """How far each pixel is from the nearest one that isn't inside (chamfer, in px)."""
    far = 999
    d = [[far if inside(x, y) else 0 for x in range(W)] for y in range(H)]
    for y in range(H):
        for x in range(W):
            if d[y][x]:
                d[y][x] = min(d[y][x], (d[y-1][x] if y else far) + 1, (d[y][x-1] if x else far) + 1,
                              (d[y-1][x-1] if x and y else far) + 1.4, (d[y-1][x+1] if y and x < W-1 else far) + 1.4)
    for y in range(H - 1, -1, -1):
        for x in range(W - 1, -1, -1):
            if d[y][x]:
                d[y][x] = min(d[y][x], (d[y+1][x] if y < H-1 else far) + 1, (d[y][x+1] if x < W-1 else far) + 1,
                              (d[y+1][x+1] if x < W-1 and y < H-1 else far) + 1.4, (d[y+1][x-1] if x and y < H-1 else far) + 1.4)
    return d


# --- light -----------------------------------------------------------------------------------------
LAMPS = [(x * TILE + 8, y * TILE - 14) for x, y in S.LANTERNS]
# Daylight at the ways out: (x, y, how far it reaches, how bright). prepare_gates.py paints the culvert without its own.
DAYLIGHT = {"drain": (S.DRAIN[0]*16+8, S.DRAIN[1]*16+14, 28, .55), "culvert": (S.CULVERT[0]*16+8, S.CULVERT[1]*16+14, 28, .55),
            "lip": (CX, H + 12, 74, 1.15)}


def light(x, y):
    """(how bright, how warm) at a pixel."""
    warm = 0
    for lx, ly in LAMPS:
        dx, dy = (x - lx) / 74, (y - ly - 10) / 62
        near = dx * dx + dy * dy
        if near < 4:
            warm += .95 * exp(-near * 1.5)
    day = 0
    if y < 330:                                             # the well shaft, spilling down the causeway
        day += .98 * exp(-(((x - CX) / 60) ** 2 + ((y - CY) / 56) ** 2) * .8) + .1 * exp(-((x - CX) / 130) ** 2 - ((y - CY) / 100) ** 2)
        day += .3 * exp(-(((x - CX) / 40) ** 2 + ((y - 210) / 60) ** 2))
    for dx, dy, r, power in DAYLIGHT.values():
        far = ((x - dx) ** 2 + (y - dy) ** 2) / (r * r)
        if far < 6:
            day += power * exp(-far)
    return .42 + warm + day, warm / (warm + day + .16)


def tint(cool, warm, tone, x, y, lit=None):
    """A stone colour at this tone, under the light here."""
    bright, warmth = lit or light(x, y)
    index = tone + (bright - 1) * 2.7
    index = max(0, min(len(cool) - 1, int(index + threshold(x, y) * .7)))
    share = int(max(0, warmth) * 4 + threshold(x, y)) / 4
    return mix(cool[index], warm[index], min(1, share))


# --- stone ---------------------------------------------------------------------------------------------
def slab(x, y):
    """The floor's worn slabs: joints, a crack through about one in three, chipped corners."""
    row = y // 16
    shift = (row % 3) * 9
    bx, u, v = (x + shift) // 26, (x + shift) % 26, y % 16
    seed = noise(bx, row, 11)
    if u == 25 or v == 15:
        return 1.5
    tone = 3.6 + (seed - .5) * 1.1 + (noise(x, y, 12) - .5) * .7 + (v == 0 or u == 0) * .7 - (v == 14 or u == 24) * .6
    if seed > .74:
        run = 5 + seed * 12 + (v - 8) * (.55 if seed > .87 else -.45) + 2.4 * sin(v * .7 + bx) + noise(v // 2, bx, 14) * 2
        if abs(u - run) < .8:
            return 1.4
        if abs(u - run - 1) < .7:
            tone += .7
    if noise(x // 2, y // 2, 13) > .985:
        tone -= .9
    return tone


def course(x, rise, seed=0):
    """A dressed wall face: big blocks at the foot, a coping along the top."""
    v = FACE_H - 1 - rise
    if v < 5:                                                # coping
        return (4.9 if v < 2 else 3.9 if v < 4 else 1.2) + (noise(x // 14, 0, seed) - .5) * .6 - ((x % 14) == 13) * 1.6
    row = (v - 5) // 7
    r = (v - 5) % 7
    shift = 8 if row % 2 else 0
    bx, u = (x + shift) // 16, (x + shift) % 16
    if r == 6 or u == 15:
        return 1.2
    tone = 3.1 + (noise(bx, row, seed + 1) - .5) * 1.3 + (r == 0) * .8 + (u == 0) * .4 - (r == 5) * .5
    tone += (noise(x, v, seed + 2) - .5) * .7 - (rise < 4) * .7
    damp = noise(x // 3, 5, seed + 3)
    return tone - (damp > .7) * (v > 10) * .7


def inlay(x, y):
    """The chamber floor: one pale stone, set with rings and an eight-pointed star.
    Returns (tone, bronze?)."""
    dx, dy = x + .5 - CX, y + .5 - CY
    d = hypot(dx, dy)
    tone = 4.3 + (noise(x // 2, y, 21) - .5) * .25 + .25 * sin(dx * .05 + dy * .09)
    for r, wide in ((39, .8), (34.5, .55), (63, .8), (68, .55)):
        if abs(d - r) < wide:
            return 4.6 + (dx + dy < 0) * 1.2, True
    if 15 < d < 33:                                         # star rays, each folded down the middle
        best = None
        for i in range(8):
            ax, ay = ((1, 0), (.7071, .7071), (0, 1), (-.7071, .7071), (-1, 0), (-.7071, -.7071), (0, -1), (.7071, -.7071))[i]
            along, across = dx * ax + dy * ay, -dx * ay + dy * ax
            reach = 32 if i % 2 == 0 else 25
            if along > 0 and abs(across) < (reach - along) * .3:
                best = across < 0
        if best is not None:
            return 5.9 if best else 3.2, False
    if 63 < d < 68:                                          # a running band between the outer rings
        return (5.9 if int(x // 4 + y // 4) % 2 else 4.4), False
    if d > 70:                                               # out of the daylight the floor is bare, and waves
        tone -= min(1.5, (d - 70) * .045)                    # are cut round it, faint as a tidemark
        swell = (d - 80 + 2.2 * sin(8 * atan2(dy, dx))) % 14
        tone += .8 if swell < 1.2 else -.35 if swell < 2.4 else 0
    return tone, False


def in_chamber(x, y):
    return y < 12 * TILE and 8 * TILE - 24 <= x < 21 * TILE + 24


def ground():
    rows = regions()
    face = faces(rows)
    walls = distances(lambda x, y: rows[y][x] == S.ROCK and (x, y) not in face)
    dry = distances(lambda x, y: rows[y][x] not in (S.WATER, S.WEIR))
    s = surface(W, H)
    for y in range(H):
        for x in range(W):
            code, chamber = rows[y][x], in_chamber(x, y)
            lit = light(x, y)
            if code == S.ROCK:
                if (x, y) in face:
                    rise = face[x, y]
                    if chamber:
                        u = (x - CX) / RX                        # pale piers round the curve, bronze above
                        pier = abs(((u * 5.5 + .5) % 1) - .5) < .17
                        v = FACE_H - 1 - rise
                        tone = 4.1 - u * .8 + pier * 1.0 - (v > 27) * .8 + (v < 3) * .9 + (noise(x, y, 31) - .5) * .3
                        gilt = v in (4, 5) or v == 25
                        s.set_at((x, y), tint(GLOW, GLOW, 4.4 - u, x, y, lit) if gilt else tint(PALE, PALE, tone if v != 3 else 2, x, y, lit))
                    else:
                        color = tint(COOL, WARM, course(x, rise, 40), x, y, lit)
                        if rise < 7 and noise(x // 2, rise // 2, 44) > .72 + rise * .03:
                            color = mix(color, MOSS[1 if lit[0] > .8 else 0], .55)
                        s.set_at((x, y), color)
                    continue
                d = walls[y][x] if not (21*16 <= x < 24*16 and 29*16 <= y < 31*16) else min(8, walls[y][x])   # seen from above: coping, then rough rock
                if d <= 9:
                    pal = (PALE, PALE) if chamber else (COOL, WARM)
                    tone = 4.6 if d <= 2 else 3.6 if d <= 8 else 1.3
                    tone -= ((x + y) % 18 == 0) * 1.2 if d <= 8 else 0
                    s.set_at((x, y), tint(*pal, tone + (noise(x, y, 51) - .5) * .5 - .5, x, y, lit))
                else:
                    rough = 1.7 - (d - 9) * .055 + (noise(x // 3, y // 2, 52) - .5) * 1.1 + (noise(x, y, 53) - .5) * .6
                    s.set_at((x, y), ramp(COOL, max(0, rough + (threshold(x, y) - .5) * .6)) if rough > .25 else COOL[0])
                continue
            if code in (S.WATER, S.WEIR):
                s.set_at((x, y), DEEP[1])                        # the water frames lie over this
                continue
            if code == S.LEDGE:                                  # the drop beside the weir
                s.set_at((x, y), tint(COOL, WARM, course(x, 527 - y, 60), x, y, lit))
                continue
            if code == S.STEPS:
                v = (y - 31 * TILE) % 8
                tone = 5.2 if v == 0 else 4.3 if v < 5 else 2.6 if v < 7 else 1.3
                s.set_at((x, y), tint(COOL, WARM, tone + (noise(x // 5, y // 8, 61) - .5) * .7, x, y, lit))
                continue
            if code == S.DOORWAY:
                v = y % TILE
                s.set_at((x, y), ramp(GLOW, 3.2 + v * .28 + (noise(x, y, 62) - .5) * .5) if 1 <= x % TILE < 15 else COOL[1])
                continue
            wet = dry[y][x]
            if code == S.BRIDGE:
                u, v = x % TILE, y % TILE
                side = (rows[y][x-1], rows[y][min(W-1, x+1)], rows[y-1][x], rows[min(H-1, y+1)][x])
                tone = 4.7 + (noise(x // 16, y // 16, 63) - .5) * .5 + (noise(x, y, 64) - .5) * .5
                if side[0] == S.WATER or side[2] == S.WATER:
                    tone = 6.0
                elif side[1] == S.WATER or side[3] == S.WATER:
                    tone = 2.0
                elif (v if rows[y][(x // TILE) * TILE - 1] == S.WATER and rows[y][min(W-1, (x // TILE + 1) * TILE)] == S.WATER else u) == 15:
                    tone = 1.8                                   # joints run across the way you walk
                pal = (PALE, PALE) if y < 20 * TILE else (COOL, WARM)
                s.set_at((x, y), tint(*pal, tone, x, y, lit))
                continue
            if chamber:
                tone, bronze = inlay(x, y)
                if wet <= 3:
                    tone, bronze = (6.4 if wet > 1.5 else 2.6), False
                if y and rows[y-1][x] == S.ROCK or y > 1 and rows[y-2][x] == S.ROCK:
                    tone -= 1.5
                s.set_at((x, y), tint(BRONZE + ((255, 244, 200),) * 2, BRONZE + ((255, 244, 200),) * 2, tone, x, y, lit) if bronze
                         else tint(PALE, GLOW, tone, x, y, (lit[0], .12)))
                continue
            tone = slab(x, y)
            if wet <= 5:                                         # the channel's coping stones
                along = (x if rows[y][max(0, x-5)] == rows[y][min(W-1, x+5)] == S.FLOOR else y) % 20
                tone = 2.1 if wet <= 1 else 5.4 if wet <= 2 else 4.6 if wet <= 4 else 1.7
                tone -= (along == 0) * 1.8
            for back, less in ((1, 1.5), (3, .9), (6, .4)):      # the shade at a wall's foot
                if y >= back and rows[y-back][x] == S.ROCK:
                    tone -= less
                    break
            color = tint(COOL, WARM, tone, x, y, lit)
            damp = tile_wave(x, y, 9) * .5 + noise(x // 2, y // 2, 65) * .7
            if (wet < 14 and damp > .52 + wet * .02) or damp > .86:
                color = mix(color, MOSS[min(2, int(lit[0] * 1.3))], .5 if noise(x, y, 66) > .35 else .25)
            s.set_at((x, y), color)
    for tx, ty in S.SPOUTS:                                      # a pipe mouth, and a drain under it
        px, py = tx * TILE + 8, ty * TILE - 21
        for y in range(-4, 5):
            for x in range(-5, 6):
                d = hypot(x, y * 1.1)
                if d < 5:
                    put(s, px + x, py + y, IRON[0] if d < 2.8 else IRON[3] if x + y < -2 else IRON[2] if x + y < 3 else IRON[1])
        for y in range(2, 11):
            for x in range(-7, 8):
                bar = x % 3 == 0 or y in (2, 10)
                put(s, px + x, ty * TILE + y, IRON[1 if y > 8 else 2] if bar else COOL[0])
    return s, rows


# --- water ---------------------------------------------------------------------------------------------
def water(rows, frame, arcs):
    s = surface(W, H)
    t = frame / S.FRAMES
    for x in range(W):
        since = 0                                               # px of water straight up from here
        for y in range(H):
            code = rows[y][x]
            if code == S.WEIR:
                v = y - 31 * TILE
                strand = tile_wave(x * 5, (v - frame * 32 / S.FRAMES) * 2, 5) + tile_wave(x * 9, 3, 2) * .7
                tone = 5.2 + strand * 1.7 - v * .02 + (v < 3) * 1.0
                if v > 25 and noise(x, v + frame * 7, 70) > .9 - (v - 25) * .09:
                    tone = 8.6
                s.set_at((x, y), ramp(DEEP, tone + (light(x, y)[0] - 1) * 1.1))
                since = 0
                continue
            if code != S.WATER:
                since = 0
                continue
            above = rows[y - since - 1][x] if y - since - 1 >= 0 else S.WATER
            since += 1
            bright, warmth = light(x, y)
            if above != S.WEIR and since <= 6:                   # the channel's own wall, above the waterline
                pale = y < 20 * TILE
                tone = 2.9 - since * .22 + (noise(x // 12, 3, 71) - .5) * .6 - (x % 12 == 0) * .9
                s.set_at((x, y), INK if since == 1 else tint(PALE if pale else COOL, PALE if pale else WARM, tone - (since == 6) * 1.2, x, y, (bright, warmth)))
                continue
            left = next((i for i in range(1, 5) if rows[y][max(0, x-i)] not in (S.WATER, S.WEIR)), 9)
            right = next((i for i in range(1, 4) if rows[y][min(W-1, x+i)] not in (S.WATER, S.WEIR)), 9)
            under = next((i for i in range(1, 4) if y + i < H and rows[y+i][x] not in (S.WATER, S.WEIR)), 9)
            tone = 3.0 + tile_wave(x, y - frame * 64 / S.FRAMES * (y > 180), 3) * .55
            tone -= (left < 5) * (5 - left) * .32 + (since < 10) * .6
            arc = arcs[frame].get((x % 64, y % 64))
            if arc is not None:
                tone = arc + (1.7 if arc > 1 else 1.0)
            if right <= 1 or under <= 1:
                tone = 5.6 + sin((x + y) * .33 + t * 6.283) * 1.2     # lapping at the near edges
            if 33 * TILE <= y < 36 * TILE:                        # the churn, spreading from the weir's foot
                spread = hypot(max(0, 13 * TILE - x, x - 16 * TILE + 1) * .8, y - 33 * TILE) + noise(x // 3, y // 2, 74) * 4
                if spread < 22:
                    tone = max(tone, 5.6 - spread * .12)
                    if noise(x // 2 + frame * 3, (y - frame) // 2, 72) > .3 + spread * .045:
                        tone = 8.4 - spread * .16
            if y > H - 44:                                        # quickening to the lip, into the daylight
                tone += (y - H + 44) * .06 + tile_wave(x * 4, y - frame * 64 / S.FRAMES, 6) * .9
            color = ramp(DEEP, tone + (bright - 1) * 1.5 + (threshold(x, y) - .5) * .5)
            if warmth > .45 and tone > 4.2:
                color = mix(color, GLOW[5], .35)                 # lamplight on the ripples
            s.set_at((x, y), color)
    for i, (tx, ty) in enumerate(S.SPOUTS):                       # the two pipes
        px, py = tx * TILE + 8, ty * TILE - 19
        for v in range(26):
            half = 1.6 + v * .05
            for x in range(-3, 4):
                if abs(x + .5) < half + .6:
                    strand = noise(x + i * 9, (v - frame * 26 // S.FRAMES) // 3, 73)
                    put(s, px + x, py + v, (*ramp(DEEP, 5.0 + strand * 3.2 - (abs(x) > 1) * .8), 235))
        for k in range(7):
            put(s, px - 6 + (k * 5 + frame * 3) % 13, ty * TILE + 4 + (k * 3 + frame) % 5, DEEP[7 if k % 2 else 8])
    return s


# --- what stands in it, and the ways in --------------------------------------------------------------
def pillar():
    s = surface(24, 46)
    for y in range(36, 46):                                      # shade east of the foot
        for x in range(24):
            if hypot((x - 14.5) / 9.5, (y - 41.5) / 3.8) < 1:
                put(s, x, y, SHADE)

    def drum(cy, rx, ry, height, base):
        for y in range(int(cy - ry), int(cy + ry + height) + 2):
            for x in range(24):
                u = (x + .5 - 11) / rx
                if abs(u) >= 1:
                    continue
                edge, v = ry * (1 - u * u) ** .5, y + .5 - cy
                if abs(v) <= edge:
                    put(s, x, y, ramp(WALL, base + 1.5 - u * .6 + (noise(x, y, 80) - .5) * .5))
                elif 0 < v <= edge + height:
                    down = v - edge
                    tone = base - u * 1.7 - (u > .5) * .5 + (noise(x, y, 81) - .5) * .6 - (int(down) % 9 == 8) * 1.4 + (int(down) % 9 == 0) * .5
                    put(s, x, y, INK if down > height - 1 else ramp(WALL, tone))
    drum(39, 9, 3, 3, 2.6)
    drum(10, 6.4, 2.2, 28, 2.5)
    drum(6, 8.6, 3, 4, 3)
    for x, y in ((6, 34), (7, 35), (7, 33), (8, 36), (5, 37), (12, 37), (13, 38), (9, 30), (8, 31), (4, 39), (5, 40)):
        if s.get_at((x, y))[3] > 200:
            put(s, x, y, MOSS[1 if x % 2 else 2])
    crack = 12
    for y in range(17, 30):
        crack += (noise(3, y, 82) > .55) - (noise(4, y, 83) > .6)
        put(s, crack, y, WALL[0])
    return s


def shaft():
    """Daylight down the well: a soft cone, narrow at the top, pooling on the island."""
    w, h = 96, 146
    s = surface(w, h)
    for y in range(h):
        half = 17 + y * .185
        for x in range(w):
            u = (x + .5 - w / 2) / half
            streak = .75 + .25 * sin(x * .8 + y * .012) + .18 * sin(x * .31 + 2)
            if abs(u) < 1:
                if y > h - 26 and hypot((x + .5 - w / 2) / half, (y - h + 26) / 25) > 1:
                    continue
                strength = (1 - abs(u) ** 2.4) * streak * (.55 + .45 * (1 - y / h)) * min(1, y / 10 + .3)
                if strength * 1.25 > threshold(x, y):
                    put(s, x, y, (255, 246, 214, 46 if strength < .62 else 70))
    return s


def _arch(w, opening, top, pal, seed):
    """A round-headed opening in dressed stone: voussoirs round a dark mouth, water at the sill."""
    s = surface(w, 32)
    cx, spring = w / 2, top + opening
    for y in range(32):
        for x in range(w):
            dx = x + .5 - cx
            r = hypot(dx, y + .5 - spring) if y < spring else abs(dx)
            if r <= opening:
                depth = (y - top) / (32 - top)
                put(s, x, y, ramp(COOL, .2 + depth * 1.6 + (noise(x, y, seed) - .5) * .5) if y < 27 else ramp(COOL, 3.4 if y == 27 else 2.6))
            elif r <= opening + 4.5:
                block = int((dx * 1.4 + (spring - y) * .8 + 60) // 4.4) if y < spring else y // 5
                joint = (y % 5 == 4) if y >= spring else noise(block, 1, seed) < 0
                lit = 1.3 if dx < 0 else -.4
                tone = 3.2 + lit * .7 + (noise(block, 2, seed + 1) - .5) * 1.2 - (r > opening + 3.6) * 1.6 - joint * 1.6 + (r < opening + 1) * .6
                put(s, x, y, ramp(pal, tone))
    for x in range(w):                                            # iron bars, long since bent up out of the way
        dx = x + .5 - cx
        if abs(dx) < opening and int(x) % 3 == 1:
            for y in range(int(top), int(spring) - 1 + int(noise(x, 3, seed) * 4)):
                if hypot(dx, y + .5 - spring) <= opening:
                    put(s, x, y, IRON[2 if dx < 0 else 1])
    run = int(cx) - 1                                             # a thread of the overflow still finds this way
    for y in range(24, 32):
        run += (y == 26) - (y == 30)
        for x in range(run - (y > 29), run + 1 + (y > 27)):
            put(s, x, y, RIVER_WATER[5 if (x + y) % 3 == 0 else 3] if y < 31 else RIVER_WATER[2])
    return s


def arch_town():
    s = _arch(32, 7.5, 6, WALL, 90)
    for x, y in ((3, 25), (4, 27), (5, 28), (27, 26), (26, 28), (28, 27), (6, 29), (25, 29)):
        put(s, x, y, TUFT[(x + y) % 3])
    return s


def arch_cliff():
    return _arch(16, 5, 12, WALL, 95)


def main(folder=OUT):
    pygame.init()
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    base, rows = ground()
    pygame.image.save(base, str(folder / "ground.png"))
    arcs = ripples()
    for frame in range(S.FRAMES):
        pygame.image.save(water(rows, frame, arcs), str(folder / f"water-{frame}.png"))
    for name, image in (("pillar", pillar()), ("shaft", join_rows(shaft())), ("arch-town", arch_town()), ("arch-cliff", arch_cliff())):
        pygame.image.save(image, str(folder / f"{name}.png"))


if __name__ == "__main__":
    main(*sys.argv[1:2])
