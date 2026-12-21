"""Bake the Old Waterway under the Spillway: its stone, its water foul and clear, and its ironwork.

Writes into assets/waterway/:
    ground.png            the whole map (waterway_map.GRID), walls, planks, silt and lamplight baked in
    murk-<f>.png          six frames of the water while the sluices are shut
    clear-<f>.png         and six of it running clean
    gate, gate-up.png     48 x 40, the iron across a bank, shut and drawn up
    wheel-<f>.png         24 x 30, a sluice wheel on its stand, four frames of an eighth turn
    wheel-bare.png        the same stand with the crank gone
    hatch, hatch-open.png 16 x 16, flat in the landing's floor
    board, buckets.png    the Dregs' tally and what they feed the sump
    arch-up.png           32 x 32, the stair as the landing sees it
and into assets/spillway/ the Spillway's own gallery and basin gone foul (murk-<f>.png; the water
round the white stone never does) and the top of the stair (arch-down.png).

The stone, light and water are prepare_spillway.py's. Every pixel is worked out on its own, so the
map is baked in bands by a few processes. It takes about ten seconds.

Run with the project venv (pygame):
    python prepare_waterway.py [folder] [spillway folder]
    python prepare_waterway.py --look out.png kind frame left top right bottom   (one piece, in tiles)
"""
from functools import lru_cache
from math import cos, exp, hypot, pi, sin
from multiprocessing import Pool
from pathlib import Path
import os
import pickle
import sys
import tempfile

import pygame

import prepare_river
from prepare_river import ripples
from prepare_spillway import COOL, DEEP, FACE_H, WARM, course, rgb, slab, threshold, tint
from prepare_town_tiles import BRONZE, INK, IRON, MOSS, SHADE, WOOD, mix, noise, put, ramp, surface
import prepare_spillway
import spillway
import waterway_map as M

ART = Path(__file__).resolve().parent / "assets"
TILE = M.TILE
W, H = M.WIDTH * TILE, M.HEIGHT * TILE
FRAMES = spillway.FRAMES
SILT = "s"
WETS = (M.WATER, M.WEIR)
# The same steps as DEEP, from the bottom of a bad pond up to its scum.
MURK = rgb("0c0d0a", "14160e", "22230f", "303113", "41411a", "57552a", "787243", "a39a66", "cfc796")
MUD = rgb("120f0c", "211a13", "33291c", "473a27", "5e4e34", "786545", "95805a")
BANDS = 28
WORKERS = 5
REACH = 60                              # distances are kept in quarter px, up to this many px


@lru_cache(maxsize=None)
def _wave(x, y, seed):
    return prepare_river.tile_wave(x, y, seed)


def wave(x, y, seed):
    """prepare_river's tile_wave, which repeats every 64 px, looked up."""
    return _wave(int(x) & 63, int(y) & 63, seed)


# --- what is where, pixel by pixel ----------------------------------------------------------------
def regions():
    rows = [[M.at(x // TILE, y // TILE) for x in range(W)] for y in range(H)]
    cx, cy = (M.SUMPMAW[0] + 1.5) * TILE, M.SUMPMAW[1] * TILE + 5
    for y in range(int(cy) - 20, int(cy) + 21):
        for x in range(int(cx) - 46, int(cx) + 47):
            wobble = 2.2 * sin(x * .31) + 1.6 * sin(y * .47 + x * .13)
            if hypot((x + .5 - cx) / 41, (y + .5 - cy) / 15.5) < 1 + wobble * .025:
                rows[y][x] = SILT
    # What is left of the west bank: a few blocks still above the water.
    for bx, by, wide, high in ((39.1, 22.9, 1.1, .5), (40.7, 23.4, .7, .5), (39.5, 24.3, .7, .5),
                               (40.4, 25.4, 1.3, .7), (39, 25.6, .8, .5)):
        for y in range(int(by * TILE), int((by + high) * TILE)):
            for x in range(int(bx * TILE), int((bx + wide) * TILE)):
                if rows[y][x] == M.WATER and noise(x // 2, y // 2, 201) > .12:
                    rows[y][x] = M.FLOOR
    return ["".join(row) for row in rows]


def faces(rows):
    """How far up a wall's face each pixel is, a byte each; 255 where there is no face."""
    out = [bytearray(b"\xff" * W) for _ in range(H)]
    for y in range(1, H):
        row, over = rows[y], rows[y-1]
        for x in range(W):
            if row[x] != M.ROCK and over[x] == M.ROCK:
                for rise in range(FACE_H):
                    if y - 1 - rise < 0 or rows[y-1-rise][x] != M.ROCK:
                        break
                    out[y-1-rise][x] = rise
    return [bytes(row) for row in out]


def near(edge):
    """Quarter px from each pixel to the nearest one where edge() holds, up to REACH (chamfer)."""
    top = REACH * 4
    d = [[0 if edge(x, y) else top for x in range(W)] for y in range(H)]
    for step in (1, -1):
        for y in (range(H) if step == 1 else range(H - 1, -1, -1)):
            row, back = d[y], d[y-step] if 0 <= y - step < H else None
            before = top
            for x in (range(W) if step == 1 else range(W - 1, -1, -1)):
                best = row[x]
                if best:
                    best = min(best, before + 4)
                    if back is not None:
                        best = min(best, back[x] + 4, (back[x-1] if x else top) + 6, (back[x+1] if x < W - 1 else top) + 6)
                    row[x] = best
                before = best
    return [bytes(min(255, value) for value in row) for row in d]


def depths(rows):
    """How many px of water lie straight above each pixel of it, counting itself (up to 255)."""
    out, above = [], bytes(W)
    for row in rows:
        above = bytes(min(255, above[x] + 1) if row[x] == M.WATER else 0 for x in range(W))
        out.append(above)
    return out


def survey():
    rows = regions()
    face = faces(rows)
    return dict(rows=rows, face=face, depth=depths(rows),
                walls=near(lambda x, y: rows[y][x] != M.ROCK or face[y][x] != 255),
                dry=near(lambda x, y: rows[y][x] in WETS))


# --- light --------------------------------------------------------------------------------------------
CELL = 64
LAMPS = {}
for _x, _y in M.LANTERNS:
    _px, _py = _x * TILE + 8, _y * TILE - 14
    for _gx in range((_px - 160) // CELL, (_px + 160) // CELL + 1):
        for _gy in range((_py - 124) // CELL, (_py + 144) // CELL + 1):
            LAMPS.setdefault((_gx, _gy), []).append((_px, _py))
# Daylight that finds a way down through a street grate: (x, y) in tiles, reach in px, strength.
GRATES = ((44.5, 7, 74, .85), (16.5, 25.5, 66, .7), (44.5, 51, 84, .6), (15.5, 51.5, 60, .55),
          (74.5, 52, 66, .6), (45, 83, 110, .5))


def light(x, y):
    """(how bright, how warm) at a pixel."""
    warm = day = 0
    for lx, ly in LAMPS.get((x // CELL, y // CELL), ()):
        dx, dy = (x - lx) / 74, (y - ly - 10) / 62
        far = dx * dx + dy * dy
        if far < 4:
            warm += .95 * exp(-far * 1.5)
    for gx, gy, reach, power in GRATES:
        dx, dy = x - gx * TILE, y - gy * TILE
        far = (dx * dx + dy * dy * 1.7) / (reach * reach)
        if far < 5:
            day += power * exp(-far * 1.1)
    return .42 + min(1.05, warm) + day, warm / (warm + day + .16)


# --- stone and boards ------------------------------------------------------------------------------------
def inside(x, y, box):
    x0, y0, x1, y1 = box
    return x0 * TILE <= x < (x1 + 1) * TILE and y0 * TILE <= y < (y1 + 1) * TILE


VAULT, BUNKS, STAGE = (6, 43, 24, 58), (64, 7, 74, 13), (62, 23, 72, 29)


def planks(x, y):
    """Boards laid over the wet by people who meant to stay."""
    row, v = y // 8, y % 8
    shift = int(noise(row, 7, 210) * 40)
    bx, u = (x + shift) // 44, (x + shift) % 44
    if v == 7 or u == 43 or u in (2, 40) and v == 3:
        return 1.1
    return 2.9 + (noise(bx, row, 211) - .5) * 1.5 + (v == 0) * .7 + (noise((x + shift) // 7, y, 212) - .5) * .9


def foot_shade(rows, x, y):
    """The shade along the foot of a wall."""
    return next((less for back, less in ((1, 1.5), (3, .9), (6, .4)) if rows[y-back][x] == M.ROCK), 0)


def ground_pixel(x, y, world):
    rows, rise, far = world["rows"], world["face"][y][x], world["walls"][y][x] / 4
    code = rows[y][x]
    if code == M.ROCK and rise == 255 and far > 40:
        return COOL[0]
    if code in WETS:
        return DEEP[1]                                           # the water frames lie over this
    lit = light(x, y)
    vault, sump = inside(x, y, VAULT), y > 72 * TILE
    if code == M.ROCK:
        if rise != 255:
            color = tint(COOL, WARM, course(x, rise, 40), x, y, lit)
            if rise < 6 and not vault and noise(x // 5, 9, 45) > .5:     # a tidemark, where it has stood
                color = mix(color, MUD[3], .35)
            climb, share = (16, .5) if vault else (11, .62) if sump else (7, .72)
            if rise < climb and noise(x // 2, rise // 2, 44) > share + rise * .03:
                color = mix(color, MOSS[1 if lit[0] > .8 else 0], .6)
            return color
        if far <= 9:                                             # seen from above: coping, then rough rock
            tone = 4.6 if far <= 2 else 3.6 if far <= 8 else 1.3
            tone -= ((x + y) % 18 == 0) * 1.2 if far <= 8 else 0
            return tint(COOL, WARM, tone + (noise(x, y, 51) - .5) * .5 - .5, x, y, lit)
        rough = 1.7 - (far - 9) * .055 + (noise(x // 3, y // 2, 52) - .5) * 1.1 + (noise(x, y, 53) - .5) * .6
        return ramp(COOL, max(0, rough + (threshold(x, y) - .5) * .6)) if rough > .25 else COOL[0]
    if code == M.LEDGE:
        color = tint(COOL, WARM, course(x, 43 * TILE - 1 - y, 60), x, y, lit)
        return mix(color, MOSS[0], .5) if y > 42 * TILE + 5 and noise(x // 2, y // 2, 46) > .6 else color
    if code == M.STEPS:
        v = (y - 41 * TILE) % 8
        tone = 5.2 if v == 0 else 4.3 if v < 5 else 2.6 if v < 7 else 1.3
        return tint(COOL, WARM, tone + (noise(x // 5, y // 8, 61) - .5) * .7, x, y, lit)
    if code == SILT:
        tone = 3.4 + wave(x * 2, y * 3, 4) * .9 + (noise(x, y, 220) - .5) * .8
        tone += (rows[y-1][x] != SILT) * .9 - (rows[y+1][x] != SILT) * 2
        return ramp(MUD, tone + (lit[0] - 1) * 1.8)
    line = rows[y]
    if code == M.BRIDGE:
        tone = 4.7 + (noise(x // 16, y // 16, 63) - .5) * .5 + (noise(x, y, 64) - .5) * .5
        across = line[x // TILE * TILE - 1] == M.WATER and line[(x // TILE + 1) * TILE] == M.WATER
        if line[x-1] == M.WATER or rows[y-1][x] == M.WATER:
            tone = 6.0
        elif line[x+1] == M.WATER or rows[y+1][x] == M.WATER:
            tone = 2.0
        elif (y if across else x) % TILE == 15:                  # joints run across the way you walk
            tone = 1.8
        color = tint(COOL, WARM, tone, x, y, lit)
        return mix(color, MOSS[1], .4) if noise(x // 2, y // 2, 65) > .8 else color
    if inside(x, y, BUNKS) or inside(x, y, STAGE) and noise(x // 44, y // 8, 213) > .16:
        return ramp(WOOD, max(0, planks(x, y) - foot_shade(rows, x, y) + (lit[0] - 1) * 2 + threshold(x, y) * .6 - .3))
    tone, wet = slab(x, y), world["dry"][y][x] / 4
    if wet <= 5:                                                 # the channel's coping stones
        along = (x if line[max(0, x-5)] == line[min(W-1, x+5)] == M.FLOOR else y) % 20
        tone = (2.1 if wet <= 1 else 5.4 if wet <= 2 else 4.6 if wet <= 4 else 1.7) - (along == 0) * 1.8
    tone -= foot_shade(rows, x, y)
    color = tint(COOL, WARM, tone, x, y, lit)
    damp = wave(x, y, 9) * .5 + noise(x // 2, y // 2, 65) * .7
    if (wet < 14 and damp > .52 + wet * .02) or damp > (.5 if vault else .84):
        return mix(color, MOSS[min(2, int(lit[0] * 1.3))], .5 if noise(x, y, 66) > .35 else .25)
    if sump and wet < 48 and damp > .08 + wet * .012:             # what it drags up out of the pool
        return mix(color, MUD[min(6, max(0, int(tone + (lit[0] - 1) * 2)))], .7)
    return color


# --- water ------------------------------------------------------------------------------------------------
def bubbles(cx, cy):
    """Where the gas comes up in one 48 px square of foul water: (x, y, when)."""
    if noise(cx, cy, 240) < .45:
        return None
    return cx * 48 + 6 + int(noise(cx, cy, 241) * 36), cy * 48 + 6 + int(noise(cx, cy, 242) * 36), int(noise(cx, cy, 243) * 6)


def water_pixel(rows, x, y, since, above, frame, arcs, foul, weirs, lit):
    """One pixel of moving water, on either map: its channel wall, its ripples, its foam or scum."""
    bright, warmth = lit
    if above != M.WEIR and since <= 6:                           # the channel's own wall, over the waterline
        tone = 2.9 - since * .22 + (noise(x // 12, 3, 71) - .5) * .6 - (x % 12 == 0) * .9
        color = INK if since == 1 else tint(COOL, WARM, tone - (since == 6) * 1.2, x, y, lit)
        return mix(color, MUD[2], .45) if foul and since > 3 else color
    line, w, h = rows[y], len(rows[0]), len(rows)
    left = next((i for i in range(1, 5) if line[max(0, x-i)] not in WETS), 9)
    edge = (line[min(w-1, x+1)] not in WETS or y + 1 < h and rows[y+1][x] not in WETS)
    turn = frame / FRAMES * 2 * pi
    # Foul water goes nowhere: the swell rises and falls in place where clean water slides south.
    tone = 3.0 + wave(x, y if foul else y - frame * 64 / FRAMES, 3) * .55
    if foul:
        tone += .35 * sin(turn + wave(x, y, 6) * 5)
    tone += (since < 10) * .6 - (left < 5) * (5 - left) * .32
    arc = arcs[frame].get((x & 63, y & 63))
    if arc is not None and (not foul or noise(x // 9, y // 9, 230) > .66):
        tone = arc + (1.7 if arc > 1 else 1.0)
    if edge:                                                     # lapping at the near edges
        tone = 5.6 + sin((x + y) * .33 + turn) * 1.2 - foul * .8
    elif foul:
        drift = x + 2 * sin(turn)
        # Three scales that never line up, so the patches don't repeat with the 64 px waves.
        scum = (wave(drift * .37, y * .41, 11) * .75 + wave(drift * .9 + y * .3, y * 1.1, 13) * .6
                + wave(drift * 2.3, y * 2.7, 12) * .4 + (noise(x, y, 231) - .5) * .25)
        if scum > .74:
            tone = 5.3 + (scum - .74) * 2.6 + (noise(x, y, 232) > .8) * .9
        elif scum > .67:
            tone = 2.2
        spot = bubbles(x // 48, y // 48)
        if spot is not None and abs(x - spot[0]) < 6 and abs(y - spot[1]) < 5:
            age, d = (frame + spot[2]) % FRAMES, hypot(x - spot[0], (y - spot[1]) * 1.3)
            if age < 4 and abs(d - .6 - age * .9) < .6:
                tone = 7.2 - age * .6
    for x0, x1, foot in weirs:                                   # the churn, spreading from a weir's foot
        if foot <= y < foot + 48 and x0 - 40 < x < x1 + 40:
            spread = hypot(max(0, x0 - x, x - x1 + 1) * .8, y - foot) + noise(x // 3, y // 2, 74) * 4
            if spread < 22:
                tone = max(tone, 5.6 - spread * .12)
                if noise(x // 2 + frame * 3, (y - frame) // 2, 72) > .3 + spread * .045:
                    tone = 8.4 - spread * .16
    color = ramp(MURK if foul else DEEP, tone + (bright - 1) * 1.5 + (threshold(x, y) - .5) * .5)
    return mix(color, (224, 192, 124), .35) if warmth > .45 and tone > 4.2 else color


def fall_pixel(x, v, frame, foul, bright):
    strand = wave(x * 5, (v - frame * 32 / FRAMES) * 2, 5) + wave(x * 9, 3, 2) * .7
    tone = 5.2 + strand * 1.7 - v * .02 + (v < 3) * 1.0
    if v > 25 and noise(x, v + frame * 7, 70) > .9 - (v - 25) * .09:
        tone = 8.6
    return ramp(MURK if foul else DEEP, tone + (bright - 1) * 1.1)


def spout(s, tx, ty, index, frame, pal):
    px, py = tx * TILE + 8, ty * TILE - 19
    for v in range(26):
        half = 1.6 + v * .05
        for x in range(-3, 4):
            if abs(x + .5) < half + .6:
                strand = noise(x + index * 9, (v - frame * 26 // FRAMES) // 3, 73)
                put(s, px + x, py + v, (*ramp(pal, 5.0 + strand * 3.2 - (abs(x) > 1) * .8), 235))
    for k in range(7):
        put(s, px - 6 + (k * 5 + frame * 3) % 13, ty * TILE + 4 + (k * 3 + frame) % 5, pal[7 if k % 2 else 8])


# Each fall of water on the map: its columns in px, and the row its foot is on.
WEIRS = ((42 * TILE, 47 * TILE, 5 * TILE), (42 * TILE, 47 * TILE, 43 * TILE))


def piece(world, kind, frame, x0, y0, x1, y1):
    """Part of the ground or of one frame of water, in px."""
    s = surface(x1 - x0, y1 - y0)
    rows, depth, arcs, foul = world["rows"], world["depth"], ripples(), kind == "murk"
    for y in range(y0, y1):
        line = rows[y]
        for x in range(x0, x1):
            if kind == "ground":
                color = ground_pixel(x, y, world)
            elif line[x] == M.WATER:
                since = depth[y][x]
                above = rows[y-since][x] if y >= since else M.WATER
                color = water_pixel(rows, x, y, since, above, frame, arcs, foul, WEIRS, light(x, y))
            elif line[x] == M.WEIR:
                color = fall_pixel(x, y - (3 if y < 5 * TILE else 41) * TILE, frame, foul, light(x, y)[0])
            else:
                continue
            s.set_at((x - x0, y - y0), color)
    return s


def spillway_murk(frame):
    """The Spillway's gallery and basin. North of the gallery the stone keeps the water clear."""
    P, arcs = prepare_spillway, ripples()
    rows = P.regions()
    s = surface(P.W, P.H)
    weirs = ((13 * TILE, 16 * TILE, 33 * TILE),)
    for x in range(P.W):
        since = 0
        for y in range(P.H):
            code = rows[y][x]
            since = since + 1 if code == M.WATER else 0
            if y < 21 * TILE or code not in WETS:
                continue
            lit = P.light(x, y)
            if code == M.WEIR:
                s.set_at((x, y), fall_pixel(x, y - 31 * TILE, frame, True, lit[0]))
            else:
                above = rows[y-since][x] if y >= since else M.WATER
                s.set_at((x, y), water_pixel(rows, x, y, since, above, frame, arcs, True, weirs, lit))
    return s


# --- ironwork and other props ----------------------------------------------------------------------------------
def shade_under(s, cx, cy, rx, ry):
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            if hypot((x + .5 - cx) / rx, (y + .5 - cy) / ry) < 1:
                put(s, x, y, SHADE)


def gate(up):
    """Two dressed posts with a grille between them. Drawn up, only its teeth show under the beam."""
    s = surface(48, 40)
    rust = rgb("3a1c12", "6a3018", "9a4a22")
    drop = 13 if up else 36
    for x in range(7, 41, 6):
        for y in range(6, drop):
            color = rust[int(noise(x, y // 3, 250) * 3)] if noise(x, y // 2, 251) > .72 else IRON[1 if y % 9 == 8 else 2]
            put(s, x, y, IRON[3] if noise(x, y // 4, 252) > .8 else color)
            put(s, x + 1, y, IRON[1])
            put(s, x + 2, y, INK)
        put(s, x, drop, IRON[2]); put(s, x + 1, drop, IRON[1]); put(s, x, drop + 1, IRON[1])
    for y in ((9,) if up else (13, 23, 31)):
        for x in range(4, 45):
            put(s, x, y, IRON[3] if x % 6 else IRON[2])
            put(s, x, y + 1, IRON[2])
            put(s, x, y + 2, INK)
    for left in (0, 43):                                         # the posts it runs in
        for y in range(3, 40):
            for x in range(5):
                tone = 4.6 - x * .7 - ((y - 3) % 9 == 8) * 2 + (noise(left + x, y, 253) - .5) * .8
                put(s, left + x, y, INK if y == 39 else ramp(COOL, tone))
    for y in range(8):                                           # and the beam
        for x in range(48):
            tone = 5.6 if y == 0 else 4.4 if y < 5 else 3 if y < 7 else 1
            put(s, x, y, ramp(COOL, tone - (x % 16 == 15) * 1.8 + (noise(x, y, 254) - .5) * .6))
    return s


def wheel(frame, bare=False):
    """An iron wheel facing the player on a squat stone stand. Four frames make an eighth of a turn."""
    s = surface(24, 30)
    shade_under(s, 13, 27, 10, 3)
    for y in range(15, 29):
        for x in range(5, 19):
            tone = 4.8 - (x - 5) * .16 + (y == 15) * 1.2 - (y == 21) * 1.4 + (noise(x, y, 260) - .5) * .7
            put(s, x, y, INK if x in (5, 18) or y == 28 else ramp(COOL, tone))
    if bare:
        for y in range(-3, 4):
            for x in range(-3, 4):
                if hypot(x, y) < 3.2:
                    put(s, 11 + x, 12 + y, INK if hypot(x, y) > 2.4 else IRON[3 if x + y < 0 else 2])
        return s
    cx, cy, turn = 11.5, 11.5, frame * pi / 16
    for y in range(24):
        for x in range(24):
            dx, dy = x - cx, y - cy
            r, lit = hypot(dx, dy), (-dx - dy) / 11
            spoke = r < 10 and min(abs(dx * sin(turn + k * pi / 4) - dy * cos(turn + k * pi / 4)) for k in range(4)) < .8
            if 8.4 < r < 11.4:
                put(s, x, y, INK if r > 10.7 or r < 8.9 else ramp(BRONZE, max(0, 2.6 + lit * 2.2)))
            elif r < 2.8:
                put(s, x, y, BRONZE[4 if lit > 0 else 2])
            elif spoke:
                put(s, x, y, IRON[2 if lit > -.05 else 1])
    for k in range(8):                                           # knobs round the rim
        a = turn + k * pi / 4
        put(s, round(cx + 9.8 * cos(a)), round(cy + 9.8 * sin(a)), BRONZE[5])
    return s


def hatch(open_):
    s = surface(16, 16)
    for y in range(16):
        for x in range(16):
            rim, frame = x in (0, 15) or y in (0, 15), x in (1, 2, 13, 14) or y in (1, 2, 13, 14)
            if rim:
                color = INK
            elif frame:
                color = IRON[(2 if open_ else 3) if x + y < 15 else 1]
            elif open_:
                color = WOOD[3] if 4 <= x <= 11 and y % 4 == 1 else WOOD[1] if x in (4, 11) else COOL[0]
            else:
                color = (IRON[2], IRON[1], COOL[0], COOL[0])[x % 4]
                if 7 <= x <= 8 and 7 <= y <= 8:
                    color = BRONZE[3 if x + y < 16 else 1]
            put(s, x, y, color)
    return s


def board():
    """The tally: a plank on two legs, chalked in rows of three."""
    s = surface(18, 22)
    shade_under(s, 10, 20, 8, 2)
    for x in (4, 13):
        for y in range(12, 21):
            put(s, x, y, WOOD[2])
            put(s, x + 1, y, WOOD[1])
    for y in range(1, 14):
        for x in range(1, 17):
            tone = 2.6 + (y == 2) - (y == 7) + (noise(x // 3, y, 270) - .5) * .8
            put(s, x, y, INK if x in (1, 16) or y in (1, 13) else ramp(WOOD, tone))
    for left, top, marks in ((3, 3, 3), (10, 3, 3), (3, 9, 3), (10, 9, 2)):
        for i in range(marks):
            for y in range(3):
                put(s, left + i * 2, top + y, (226, 220, 204))
    return s


def buckets():
    s = surface(20, 16)
    shade_under(s, 11, 13, 9, 2.5)
    for left, top in ((1, 3), (10, 5)):
        for y in range(top, top + 9):
            half = 4.4 - (y - top) * .16
            for x in range(9):
                if abs(x - 4) <= half:
                    side = half - abs(x - 4) < .9
                    put(s, left + x, y, INK if side or y == top + 8 else MUD[5] if y == top
                        else IRON[2] if y in (top + 3, top + 6) else ramp(WOOD, 4 - x * .3))
        for x, y, c in ((2, -1, (150, 170, 176)), (3, -2, (196, 210, 208)), (4, -1, (120, 138, 148)),
                        (5, -2, (150, 170, 176)), (6, -1, (196, 210, 208)), (3, -1, (90, 104, 116)), (5, -1, (178, 58, 44))):
            put(s, left + x, top + y, c)                          # tails and heads
    return s


def arch(up):
    """The stair between the Spillway's basin and the landing, seen from either end."""
    s = surface(32, 32)
    cx, spring, opening = 16, 13.5, 8.5
    for y in range(32):
        for x in range(32):
            dx = x + .5 - cx
            r = hypot(dx, y + .5 - spring) if y < spring else abs(dx)
            if r <= opening:
                step, v = divmod(y - 6, 5)
                if up:                                           # lit from the basin's lanterns above
                    tone = 3.6 - step * .28 + (v == 0) * 1.3 - (v == 4) * 1.6 if y > 6 else 3.4
                else:                                            # going down into the dark
                    tone = .4 if y < 14 else .6 + (y - 14) * .19 + (v == 0) * 1.3
                put(s, x, y, mix(ramp(COOL, max(0, tone)), ramp(WARM, max(0, tone)), .75 if up else .3))
            elif r <= opening + 5:
                block = int((dx * 1.4 + (spring - y) * .8 + 60) // 4.6) if y < spring else y // 6
                tone = 3.9 + (.7 if dx < 0 else -.28) + (noise(block, 2, 281) - .5) * 1.2
                tone -= (r > opening + 4.1) * 1.6 + (y >= spring and y % 6 == 5) * 1.6 - (r < opening + 1) * .6
                put(s, x, y, mix(ramp(COOL, tone), ramp(WARM, tone), .35))
    if not up:                                                   # the town's grate, forced and left hanging
        for i, x in enumerate(range(19, 24, 2)):
            for y in range(8 + i, 30):
                put(s, x, y, IRON[2 + i % 2])
                put(s, x + 1, y, IRON[1])
        for y in (13, 24):
            for x in range(18, 25):
                put(s, x, y, IRON[3])
    return s


def fixtures(s):
    """Pipe mouths and their drains, the stair arch, and the shaft over the ladder."""
    for tx, ty in M.SPOUTS:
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
    s.blit(arch(True), (M.STAIR[0] * TILE - 8, (M.STAIR[1] - 1) * TILE))
    x, y = M.LADDER[0] * TILE, (M.LADDER[1] + 1) * TILE
    for row in range(-34, 0):
        for col in range(-1, 17):
            put(s, x + col, y + row, INK if col in (-1, 16) or row == -34 else ramp(COOL, .2 + (row + 34) * .03))


# --- baking ---------------------------------------------------------------------------------------------------
_WORLD = {}


def _load(path):
    _WORLD.update(pickle.loads(Path(path).read_bytes()))


def _job(job):
    kind, band, frame = job
    s = (spillway_murk(frame) if kind == "spillway"
         else piece(_WORLD, kind, frame, 0, H * band // BANDS, W, H * (band + 1) // BANDS))
    return job, s.get_size(), pygame.image.tostring(s, "RGBA")


def props():
    return {"gate": gate(False), "gate-up": gate(True), "wheel-bare": wheel(0, bare=True), "hatch": hatch(False),
            "hatch-open": hatch(True), "board": board(), "buckets": buckets(), "arch-up": arch(True),
            **{f"wheel-{frame}": wheel(frame) for frame in range(4)}}


def main(folder=ART / "waterway", upper=ART / "spillway"):
    pygame.init()
    folder, upper = Path(folder), Path(upper)
    folder.mkdir(parents=True, exist_ok=True)
    upper.mkdir(parents=True, exist_ok=True)
    jobs = ([("spillway", 0, frame) for frame in range(FRAMES)] + [("ground", band, 0) for band in range(BANDS)]
            + [(kind, band, frame) for kind in ("murk", "clear") for frame in range(FRAMES) for band in range(BANDS)])
    handle, path = tempfile.mkstemp(suffix=".pickle")
    with os.fdopen(handle, "wb") as file:
        file.write(pickle.dumps(survey()))
    sheets = {}
    try:
        with Pool(min(WORKERS, max(1, (os.cpu_count() or 2) - 2)), _load, (path,)) as pool:
            for (kind, band, frame), size, raw in pool.imap_unordered(_job, jobs):
                part = pygame.image.fromstring(raw, size, "RGBA")
                if kind == "spillway":
                    pygame.image.save(part, str(upper / f"murk-{frame}.png"))
                else:
                    sheets.setdefault((kind, frame), surface(W, H)).blit(part, (0, H * band // BANDS))
    finally:
        os.unlink(path)
    fixtures(sheets["ground", 0])
    for (kind, frame), sheet in sheets.items():
        if kind != "ground":
            for index, (x, y) in enumerate(M.SPOUTS):
                spout(sheet, x, y, index, frame, MURK if kind == "murk" else DEEP)
        pygame.image.save(sheet, str(folder / ("ground.png" if kind == "ground" else f"{kind}-{frame}.png")))
    for name, picture in props().items():
        pygame.image.save(picture, str(folder / f"{name}.png"))
    pygame.image.save(arch(False), str(upper / "arch-down.png"))


def look(out, kind, frame, *box):
    """One piece of the map, with the ground under the water, for checking by eye."""
    pygame.init()
    world, box = survey(), [int(v) * TILE for v in box]
    s = piece(world, "ground", 0, *box)
    s.blit(piece(world, kind, int(frame), *box), (0, 0))
    pygame.image.save(s, out)


if __name__ == "__main__":
    look(*sys.argv[2:]) if sys.argv[1:2] == ["--look"] else main(*sys.argv[1:3])
