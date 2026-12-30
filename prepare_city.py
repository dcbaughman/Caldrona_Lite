"""Paints Velakanta (city_map.py) into assets/city. Run it again after changing the map.

    python prepare_city.py [ground] [pieces] [sounds] [water]      nothing named: all of it. The water needs
                                                                   the first two

It is the tomb's stone and the tomb's lamps (prepare_tomb.py), built into houses. Nothing is ringed in
black: edges are darker limestone. The river is worked out, not drawn on: every pixel has a height, in
rows of wall above the low road, and wherever that is lower than the river's surface there is water over
it, deeper and darker the lower it goes. So steps go under tread by tread, and roofs stand out of it.

    ground.png              the whole city at native size, dry, its doors open
    water-<lamps>-<f>.png   the river over it with so many lamps lit, six frames
    drain-<lamp>-<n>.png    the view below a lamp as the river goes down a terrace (city_map's DRAIN_*)
    seal-store-<n>.png      the store's door, shut (0) and parting (1-4)
    rail-<i>.png            each balustrade, lit where it stands
    lamp-<which>.png, beacon-<f>.png, pool.png    the great lamps; their flame; its light on the ground
    bell-<word>.png         a bell in its frame, and -lit when it has sounded
    statue, pillar, post, stall, jars, bollard, stone-<word>, glyph-<word>
    day.png                 daylight down the chapel stair, once it is open

And, outside that folder: tomb/seal-river-<n>.png (the river door behind Odra), old_city/chapel-stair.png,
items/story/river_key.png and verse.png, and in audio the bells and the river going down.
"""
from array import array
from concurrent.futures import ProcessPoolExecutor
from math import cos, exp, hypot, pi, sin
from pathlib import Path
import sys
from tempfile import gettempdir

import pygame

import city_map as M
import prepare_city_rooms
import tomb_map as M_TOMB
import prepare_lower_workings as PLW
import prepare_round as PR
import prepare_tomb as T
from prepare_towpath import LIFE, RIPPLES
from prepare_town_tiles import mix, noise, ramp, soft_outline, surface

ASSETS = Path(__file__).resolve().parent / "assets"
OUT = ASSETS / "city"
TILE = M.TILE
W, H = M.WIDTH * TILE, M.HEIGHT * TILE
RIVER_H = M.STREETS * TILE               # the river's pictures stop where the streets do; the houses' rooms are below
FACE_H = M.FACE_ROWS * TILE
FRAMES = 6
LIME, GLOW, BRASS, VOID, smooth, threshold = T.LIME, T.GLOW, T.BRASS, T.VOID, T.smooth, T.threshold
EDGE = (34, 34, 46)                      # the darkest a standing thing's outline gets
WEED = T.rgb("1c2e30", "294440", "3a5c50", "527a62")
SILT = (96, 92, 84)
AMBIENT = {M.AVENUE: .44, M.MARKET: .56, M.SONGHOUSE: .54, M.LOW: .56}
DRY = 99.0
HEIGHTS = Path(gettempdir()) / "caldrona-city-heights"   # what the ground job leaves for the water jobs


# --- light ----------------------------------------------------------------------------------------------
LAMPS = [T.lamp_spot(tile) for tile in M.LAMPS] + [(x * TILE + 8, y * TILE - 14) for x, y in M.POSTS]


def light_map():
    """As prepare_tomb.light_map: (brightness, how blue, daylight) at every few pixels."""
    wide, tall, cell = W // T.CELL + 2, H // T.CELL + 2, T.CELL
    blue = [[0.0] * wide for _ in range(tall)]
    for lx, ly in LAMPS:
        for j in range(max(0, int((ly + 18 - 121) // cell)), min(tall, int((ly + 18 + 121) // cell) + 2)):
            for i in range(max(0, int((lx - 148) // cell)), min(wide, int((lx + 148) // cell) + 2)):
                near = ((i * cell - lx) / 66) ** 2 + ((j * cell - ly - 18) / 54) ** 2
                if near < 5:
                    blue[j][i] += .62 * exp(-near * 1.4)

    def at(i, j):
        height = M.HEIGHTS[min(M.HEIGHT - 1, j * cell // TILE)][min(M.WIDTH - 1, i * cell // TILE)]
        base = next((AMBIENT[h] for h in AMBIENT if height is not None and height >= h), .4)
        base += (j * cell >= RIVER_H) * .14                               # a room gives its lamps' light back
        return base + min(blue[j][i], .8), min(blue[j][i], .8), 0.0

    return [[at(i, j) for i in range(wide)] for j in range(tall)]


# --- what is where --------------------------------------------------------------------------------------------
def faces():
    """{pixel index: how far above the floor} for every pixel of wall seen from the front."""
    out = {}
    for tx in range(M.WIDTH):
        for ty in (*range(1, 56), *range(M.STREETS, M.HEIGHT)):
            if M.at(tx, ty) in (M.ROCK, M.HOUSE) or M.at(tx, ty - 1) != M.ROCK:
                continue
            for rise in range(FACE_H):
                y = ty * TILE - 1 - rise
                if y < 0 or M.at(tx, y // TILE) != M.ROCK:
                    break
                for u in range(TILE):
                    out[y * W + tx * TILE + u] = rise, M.HEIGHTS[ty][tx]
    return out


def wall_distance(face):
    """How far each pixel of rock is from the nearest street or wall front, in px (chamfer)."""
    far = 999
    d = [0] * (W * H)
    for ty in range(M.HEIGHT):
        for tx in range(M.WIDTH):
            if M.at(tx, ty) in (M.ROCK, M.HOUSE):
                for y in range(ty * TILE, (ty + 1) * TILE):
                    for i in range(y * W + tx * TILE, y * W + (tx + 1) * TILE):
                        if i not in face:
                            d[i] = far
    for order, back in ((range(W * H), -1), (range(W * H - 1, -1, -1), 1)):
        for i in order:
            v = d[i]
            if v:
                x = i % W
                j = i + back * W
                if 0 <= x + back < W:
                    v = min(v, d[i + back] + 1)
                if 0 <= j < W * H:
                    v = min(v, d[j] + 1)
                    if x:
                        v = min(v, d[j - 1] + 1.4)
                    if x < W - 1:
                        v = min(v, d[j + 1] + 1.4)
                d[i] = v
    return d


def tread(x, y):
    """(height, tone) of the step at this pixel of a stair."""
    for (x0, y0, x1, y1), top, foot in M.STAIRS.values():
        if x0 * TILE <= x < (x1 + 1) * TILE and y0 * TILE <= y < (y1 + 1) * TILE:
            v, n = y - y0 * TILE, (y1 - y0 + 1) * 2
            k, r = divmod(v, 8)
            height = top - (k + .5) / n * (top - foot)
            left, right = x - x0 * TILE, (x1 + 1) * TILE - 1 - x
            wide = x1 - x0 > 1
            if wide and min(left, right) < 6:                                # a broad flight has a stone rail each side
                u = min(left, right)
                tone = 9.6 if u in (1, 2) else 5.0 if u == 5 else 7.8
                return height + .7, tone - (y % 16 == 15) * 2.6
            mid = 1 - abs(left - right) / ((x1 - x0 + 1) * TILE)
            tone = (8.6 if r == 0 else 7.2 + mid * .5) if r < 5 else 5.2 if r < 7 else 3.6
            return height, tone + (noise(x // 4, y // 8, 31) - .5) * .7
    raise ValueError((x, y))


# --- the streets --------------------------------------------------------------------------------------------------
def setts(x, y, seed):
    """Small paving, eight to a tile across and laid like bricks."""
    row = y // 8
    u, v = (x + 4 * (row % 2)) % 8, y % 8
    if u == 7 or v == 7:
        return 4.9
    return 6.8 + (noise((x + 4 * (row % 2)) // 8, row, seed) - .5) * 1.5 + (u == 0 or v == 0) * .6


def ring(x, y, cx, cy, rx, ry):
    """A ring worked into the paving round a lamp, or None outside it."""
    u, v = (x + .5 - cx) / rx, (y + .5 - cy) / ry
    d = hypot(u, v)
    if d > 1.02:
        return None
    if abs(d - 1) < .025 or abs(d - .8) < .025:
        return 9.0 if v < 0 else 5.0
    if d > .8:
        return 6.1 + (smooth(x, y, 4, 21) - .5) * .5
    return 7.7 + (smooth(x, y, 7, 22) - .5) * .4 - (abs((d * 5) % 1 - .5) < .035) * 1.1


def street(x, y):
    """The tone of the paving here."""
    tx, ty = x // TILE, y // TILE
    if M.at(tx, ty) == M.DEEP:
        return setts(x, y, 9) - .6
    if ty >= M.STREETS:
        return T.flag(x, y, 9) - .4
    name = M.room((tx, ty))
    if name in ("The Avenue", "The River Landing"):
        if name == "The River Landing":
            t = ring(x, y, 69 * TILE, 13.6 * TILE, 40, 28)
            if t is not None:
                return t
        top, bottom = 13 * TILE + 8, 15 * TILE + 8
        if x < 62 * TILE and top <= y < bottom:                       # a band of darker stone runs the length of it
            edge = min(y - top, bottom - 1 - y)
            if edge < 2:
                return 8.8 if edge == 0 else 4.6
            tone = 6.1 + (noise(x // 32, y // TILE, 14) - .5) * .8 + (smooth(x, y, 8, 15) - .5) * .4
            return tone - (x % 32 == 31) * 1.8
        return T.flag(x, y, 3)
    if name == "The Market":
        t = ring(x, y, 32 * TILE, 24.8 * TILE, 62, 44)
        return setts(x, y, 5) if t is None else t
    if name == "The Songhouse":
        for reach, tone in ((1.0, None), (1.22, 7.0)):
            t = ring(x, y, 32 * TILE, 40 * TILE, 98 * reach, 70 * reach)
            if t is not None:
                return t if tone is None else tone + (y % 8 == 7) * -1.2
        return T.flag(x, y, 6) - .2
    if name == "The Keepers' Store":
        return T.flag(x, y, 4) + .5
    if name == "The Low Road":
        t = ring(x, y, 32 * TILE, 52.8 * TILE, 74, 36)
        return T.flag(x, y, 8) - .3 if t is None else t - .3
    return setts(x, y, 7)


def paving(x, y, lm, height):
    """A pixel of street: its stone, the shade under a wall, and on the drowned terraces the silt the river left."""
    tone = street(x, y)
    for back, less in ((1, 2.2), (2, 1.6), (4, 1.0), (7, .45)):
        if y >= back and M.at(x // TILE, (y - back) // TILE) in (M.ROCK, M.HOUSE):
            tone -= less
            break
    silt = 0
    if height < M.AVENUE:
        near = min((abs(d) for d in (-14, -8, -4, 4, 8, 14)
                    if M.at((x + d) // TILE, y // TILE) in (M.ROCK, M.HOUSE)), default=20)
        silt = smooth(x, y, 11, 51) + max(0, 14 - near) * .022 - .66 + (smooth(x, y, 4, 52) - .5) * .22
        if silt > 0:
            tone -= .5
    color = T.lit(tone, x, y, lm)
    if silt > 0:
        color = mix(color, SILT if silt > .12 else (70, 76, 84), .26)
        if silt > .2 and noise(x, y // 2, 53) > .93:
            color = WEED[2]
    return color


# --- walls and houses ------------------------------------------------------------------------------------------------
def weathered(color, x, height):
    """A wall as the river left it: a pale crust where it stood longest, dark below, weed on the ledges."""
    if height >= M.SURFACES[0] + .3:
        return color
    for surface_ in M.SURFACES[:3]:
        if abs(height - surface_) < .1 + noise(x // 3, 1, 55) * .12:
            return mix(color, (176, 184, 188), .3)
    color = mix(color, (34, 58, 70), .16)
    if noise(x // 2, int(height * 5), 56) > .9 and noise(x, int(height * 16), 57) > .4:
        color = mix(color, WEED[2 if height % 1 > .5 else 1], .75)
    return color


def arch(s, lm, cx, foot, w, h, inner=(9, 12, 21), sill=False, way=False):
    """An arched door or window cut in a wall, its foot on this row. way: it can be walked in at, and there is a
    floor inside, and a light."""
    for y in range(foot - h, foot):
        for x in range(cx - w // 2 - 2, cx + w // 2 + 2):
            u, v = x + .5 - cx, y - (foot - h)
            r, out = w / 2, w / 2 + 2
            top = r - (r * r - u * u) ** .5 if abs(u) < r else DRY
            rim = out - (out * out - u * u) ** .5 - 2 if abs(u) < out else DRY
            if v >= top and abs(u) < r:
                color = LIME[2] if v < top + 1 or u < 1 - r else mix(inner, (24, 44, 70), max(0, (v - h * .5) / h) * .6)
                if way and v >= h - 9 and u >= 1 - r:                     # the floor, going back into the lamplight
                    near = (v - h + 9) / 9
                    if abs(u) < r * (.62 + .38 * near):
                        color = mix(GLOW[2], LIME[8], .3 + .4 * near) if (v - h) % 4 else GLOW[2]
                elif way and v >= h - 15:
                    color = mix(color, GLOW[2], .45)
                s.set_at((x, y), color)
            elif v >= rim:
                s.set_at((x, y), T.lit((9.4 if u < 0 else 8.0) - ((y // 4 + (u > 0)) % 4 == 0) * 3, x, y, lm))
    if sill:
        for x in range(cx - w // 2 - 2, cx + w // 2 + 2):
            s.set_at((x, foot), T.lit(9.2, x, foot, lm))
            s.set_at((x, foot + 1), T.lit(4.2, x, foot + 1, lm))


def house(s, high, lm, box, n):
    """One house: its front, two rows to a storey, and its slab roof from above, fallen in here and there."""
    x0, y0, x1, y1, storeys, base, inside = box
    left, right, foot = x0 * TILE, (x1 + 1) * TILE, (y1 + 1) * TILE
    eaves, back = foot - storeys * FACE_H, y0 * TILE
    top = base + 2 * storeys
    for y in range(back, foot):
        for x in range(left, right):
            if y >= eaves:
                rise = foot - 1 - y
                tone = T.course(x + n * 7, rise % FACE_H, 40 + n)
                if x == left or x == right - 1:
                    tone = 9.0 if x == left else 4.2
                height = base + rise / TILE
                color = weathered(T.lit(tone, x, y, lm, glow=.36), x, height)
            else:
                height = top
                edge = min(x - left, right - 1 - x, y - back)
                near = eaves - 1 - y
                gone = lambda x, y: noise((x + n * 40) // 40, (y + n * 9) // 30, 60 + n) > .74 and smooth(x // 8, y // 8, 2.2, 61 + n) > .5
                chip = round((noise(x // 3, y // 3, 66) - .5) * 3)
                if near < 3:
                    tone = 9.8 if near else 8.6
                elif edge < 3:
                    tone = 9.2 if edge < 2 else 4.4
                elif gone(x + chip, y + chip):                            # slabs that have fallen in, and the lip they left
                    tone = 2.2 if gone(x + chip, y + chip - 3) else 4.0
                elif gone(x + chip, y + chip - 2):
                    tone = 9.4
                else:
                    tone = T.flag(x + n * 5, y, 20 + n) - .5
                fade = min(1, max(0, (y - back) / 26)) if base == M.AVENUE else 1
                color = mix(VOID, T.lit(tone, x, y, lm, glow=.3), fade)
                if tone in (2.2, 4.0):
                    color = mix(color, (18, 26, 44), .6 * fade)           # the dark inside, never quite black
            s.set_at((x, y), color)
            high[y * W + x] = height
    if base == M.SONGHOUSE and storeys == 1 and y1 < 40 and x0 > 40:
        doors = ()
    else:
        doors = ((left + right) // 2,)
    lamps = [lx for lx, ly in LAMPS if left <= lx < right and abs(ly - (foot - 15)) < 20]
    span = right - left
    for cx in doors:
        arch(s, lm, cx, foot, 15, 25, way=inside is not None)
    for k in range(1, 6):                                                 # windows, wherever a door or a lamp isn't
        cx = left + span * k // 6
        if min((abs(cx - x) for x in (*doors, *lamps)), default=99) >= 15 and span * min(k, 6 - k) // 6 >= 10:
            arch(s, lm, cx, foot - 10, 8, 12, sill=True)
    if storeys == 2:
        for k in (1, 3, 5) if span < 130 else (1, 2, 3, 4, 5):
            cx = left + span * k // 6
            alight = noise(k, n, 62) > .74
            arch(s, lm, cx, foot - FACE_H - 8, 9, 16, GLOW[1] if alight else (9, 12, 21), sill=True)
            if alight:                                                    # a lamp still burning on the sill
                for y in range(foot - FACE_H - 21, foot - FACE_H - 8):
                    for x in range(cx - 3, cx + 4):
                        far = hypot(x + .5 - cx, (y - foot + FACE_H + 13) * .8)
                        if far < 5:
                            s.set_at((x, y), GLOW[7 if far < 1 else 5 if far < 2 else 3 if far < 3.6 else 2])


def far_roofs(s):
    """The rest of the city above the avenue, only its edges caught by the light."""
    for left, wide, top, seed in ((300, 70, 30, 1), (372, 40, 22, 2), (420, 60, 40, 3), (560, 60, 14, 4), (640, 80, 6, 5),
                                  (712, 30, 22, 6), (806, 60, 26, 7), (872, 50, 34, 8), (930, 64, 48, 9)):
        for x in range(left, left + wide):
            for y in range(top, 11 * TILE):
                d = y - top
                if s.get_at((x, y))[:3] != VOID:
                    continue
                color = (22, 30, 48) if d == 0 else (12, 16, 27) if d < 3 else (8, 10, 17)
                if d > 6 and (x - left) % 12 in (4, 5, 6) and d % 14 in range(6, 12):
                    color = (4, 5, 9) if noise((x - left) // 12, d // 14, seed) > .1 else (40, 74, 116)
                s.set_at((x, y), color)


# --- what is cut in the walls -------------------------------------------------------------------------------------------
def glyph_in(paint, word, scale, cx, w, h):
    """A word cut in a wall and still faintly alight, its spine on this column."""
    _, units = PLW.word_strokes(word)
    carved = PLW.carve_mask(word, scale, (cx - 30 * scale, max(0, (h - units * scale) / 2)), (w, h))
    for x, y in carved:
        paint[x, y] = GLOW[6]
        if (x + 1, y + 1) not in carved:
            paint.setdefault((x + 1, y + 1), LIME[3])


def mural_art(key, w, h):
    """(raised mask, {(x, y): colour} painted on it), as prepare_tomb.mural_art."""
    white = (255, 255, 255)
    m = pygame.Surface((w, h))
    paint = {}

    def lamp(x, y):
        paint[x, y] = GLOW[6]
        paint[x, y + 1] = GLOW[4]

    def water(x0, x1, y0, shade=GLOW[3]):
        for y in range(y0, h - 1, 3):
            for x in range(x0, x1):
                if (x + y) % 5:
                    paint[x, max(0, min(h - 1, y + round(1.2 * sin(x * .5 + y))))] = shade

    if key == "name":
        for n, word in enumerate(("vela", "kanta")):
            glyph_in(paint, word, .105, 18 + n * 24, w, h)
        for x, top in ((3, 12), (9, 8), (w - 11, 8), (w - 5, 12)):
            pygame.draw.rect(m, white, (x - 2, top, 5, h - top - 2))
            lamp(x, top + 2)
    elif key == "bargain":
        T.figure(m, 12, 5, 12, arms=(24, 7))
        lamp(25, 7)
        for y in range(3, h - 1):                                        # the flood, stood back like a wall
            m.set_at((34 + y // 4, y), white)
        water(38, w - 2, 5)
    elif key == "trade":
        pygame.draw.arc(m, white, (14, 2, 34, 22), 0, pi, 2)
        pygame.draw.rect(m, white, (22, h - 6, 18, 3))
        T.figure(m, 28, h - 14, 8)
        T.figure(m, 6, 5, 11, arms=(12, 6))
        T.figure(m, w - 8, 5, 11, arms=(w - 14, 6))
        lamp(12, 5)
        water(16, 46, h - 3)
    elif key in ("verse1", "verse2"):
        words = ("shala", "rivo", "luma") if key == "verse1" else ("kanta", "dorma")
        for n, word in enumerate(words):
            glyph_in(paint, word, .1, (n + 1) * w / (len(words) + 1), w, h)
    elif key == "dark":
        for n in range(6):
            x = 5 + n * (w - 10) // 5
            pygame.draw.rect(m, white, (x, 6, 2, h - 9))
            if n < 2:
                lamp(x, 4)
            else:
                paint[x, 4] = LIME[2]
        water(2, w - 2, h - 5, T.RED[2])
    elif key == "leaving":
        for n in range(7):
            pygame.draw.rect(m, white, (18 + n * 6, h - 4 - n * 2, w, 1))
        for n in range(4):
            x, y = 23 + n * 11, h - 15 - n * 3
            T.figure(m, x, max(2, y), 8)
            lamp(min(w - 2, x + 4), max(2, y) + 2)
        T.figure(m, 8, h - 13, 9)
        lamp(4, h - 9)
    return m, paint


def great_door(s, lm):
    """At the top of the great stair: a slab in an arch, and in the slab a hollow the shape of a figure wrapped for burial."""
    cx, foot = 48 * TILE, 4 * TILE
    arch(s, lm, cx, foot, 28, 30)
    for y in range(foot - 27, foot):
        for x in range(cx - 11, cx + 11):
            u, v = abs(x + .5 - cx), y - (foot - 27)
            if v < 11 and hypot(u, 11 - v) > 11:
                continue
            body = 7 <= v < 22 and u < 3.4 - abs(v - 12) * .13 or hypot(u, v - 6.5) < 2.6
            tone = 2.4 if body else 7.4 - v * .05 + (noise(x, y, 63) - .5) * .7 - (u > 9.6) * 2
            if not body and (7 <= v < 23 and u < 4.6 - abs(v - 12) * .13 or hypot(u, v - 6.5) < 3.8):
                tone = 9.6 if x > cx else 4.4
            s.set_at((x, y), T.lit(tone, x, y, lm))


def oval(s, cx, cy, rx, ry, strength=.42):
    """Soft shade on the ground at the foot of something."""
    for y in range(max(0, int(cy - ry)), min(H, int(cy + ry) + 1)):
        for x in range(max(0, int(cx - rx)), min(W, int(cx + rx) + 1)):
            d = ((x + .5 - cx) / rx) ** 2 + ((y + .5 - cy) / ry) ** 2
            if d <= 1:
                s.set_at((x, y), mix(s.get_at((x, y))[:3], VOID, strength * (1 - d * .6)))


# --- the whole city ---------------------------------------------------------------------------------------------------------
def city(lm):
    """(the city dry, how high every pixel of it stands)."""
    s = pygame.Surface((W, H))
    s.fill(VOID)
    high = array("f", [DRY]) * (W * H)
    face = faces()
    far = wall_distance(face)
    for y in range(H):
        ty = y // TILE
        for x in range(W):
            i, code = y * W + x, M.at(x // TILE, ty)
            if code == M.HOUSE:
                continue
            if code == M.ROCK:
                if i in face:
                    rise, foot = face[i]
                    height = foot + rise / TILE
                    tone = T.course(x, rise, 40)
                    if rise < 6 and noise(x // 2, rise, 44) > .78 + rise * .03:
                        tone -= 1.4
                    s.set_at((x, y), weathered(T.lit(tone, x, y, lm, glow=.36), x, height))
                    high[i] = height
                else:
                    t = T.top_tone(far[i], x, y)
                    if t is not None:
                        color = T.lit(t, x, y, lm, glow=.18)
                        s.set_at((x, y), mix(color, VOID, min(1, max(0, (far[i] - 6) / 6) * .8)))
                continue
            if code == M.OUT and ty < M.STREETS:
                s.set_at((x, y), mix(LIME[3], VOID, 1 - y % TILE / TILE))
                continue
            if code == M.STEPS:
                height, tone = tread(x, y)
                s.set_at((x, y), mix(T.lit(tone, x, y, lm), (34, 58, 70), .12 if height < 5.5 else 0))
            elif 56 <= ty < M.STREETS:                                   # the quay's wall, going down into the river
                down = y - 56 * TILE
                height = -down / TILE
                quay = 6 * TILE <= x < 55 * TILE
                tone = T.course(x, max(0, 31 - down), 47) if quay else 3.4 + noise(x // 5, y // 4, 48) * 2.4
                s.set_at((x, y), mix(T.lit(tone, x, y, lm, glow=.2), (16, 30, 46), min(.8, down / 60)))
            else:
                height = M.HEIGHTS[ty][x // TILE]
                s.set_at((x, y), paving(x, y, lm, height))
            high[i] = height
    for n, box in enumerate(M.HOUSES):
        house(s, high, lm, box, n)
    far_roofs(s)
    return s, high


def details(s, lm):
    for key, (tiles, _) in M.MURALS.items():
        T.paint_mural(s, key, tiles, lm, mural_art)
    great_door(s, lm)
    prepare_city_rooms.furnish(s, lm)
    T.paint_sconces(s, lm, [T.lamp_spot(tile) for tile in M.LAMPS])
    for x, y in (*M.STATUES, *M.PILLARS, *M.STELES, *M.JARS):
        oval(s, x * TILE + 10, (y + 1) * TILE - 1, 9, 3.4)
    for x, y in (*M.POSTS, *M.BOLLARDS):
        oval(s, x * TILE + 9, (y + 1) * TILE - 1, 6, 2.6)
    for x, y in M.STALLS:
        oval(s, x * TILE + 26, (y + 1) * TILE, 26, 4)
    for (x, y), _ in M.GREAT_LAMPS.values():
        oval(s, x * TILE + 18, (y + 1) * TILE - 1, 19, 6, .5)
    for tiles in M.BELLS.values():
        oval(s, bell_x(tiles) + 2, (tiles[0][1] + 1) * TILE - 1, 12, 3.4)


def paint_ground():
    pygame.init()
    lm = light_map()
    s, high = city(lm)
    details(s, lm)
    pygame.image.save(s, str(OUT / "ground.png"))
    shut = s.copy()
    x0, y0 = M.SEALS["store"][0] * TILE, M.SEALS["store"][1] * TILE
    for y in range(y0, y0 + 2 * TILE):                                   # over a shut door there is wall, and dark
        for x in range(x0, x0 + 2 * TILE):
            t = T.top_tone(min(2 * TILE - (y - y0), y - y0 + 1) + 2, x, y)
            shut.set_at((x, y), VOID if t is None else T.lit(t, x, y, lm, glow=.18))
    T.paint_seal(shut, "store", lm, M.SEALS)
    river_slab(shut, "store")
    for f, frame in enumerate(T.seal_frames("store", shut, s, M.SEALS)):
        pygame.image.save(frame, str(OUT / f"seal-store-{f}.png"))
    for i, (left, right, row) in enumerate(M.RAILS):
        pygame.image.save(rail(left, right, row, lm), str(OUT / f"rail-{i}.png"))
    with open(HEIGHTS, "wb") as keep:                                    # for the water, which is painted after
        high.tofile(keep)


# --- standing things ----------------------------------------------------------------------------------------------------------
def stone(tone, x, y, glow=.16):
    """Limestone for something that stands in more than one place, in the lamps' light wherever it is."""
    color = LIME[max(0, min(len(LIME) - 1, int(tone + threshold(x, y) * .8)))]
    return mix(color, GLOW[max(0, min(7, int(tone * .6)))], glow)


def rail(left, right, row, lm):
    """A balustrade along the edge of a drop, seen from inside: it stands on the last row before it."""
    # The party can stand on this row. Keep the cap below their faces.
    w, h = (right + 1 - left) * TILE, 7
    s = surface(w, h)
    for x in range(w):
        X = left * TILE + x
        post_ = x % 48 < 5 or x >= w - 5
        for y in range(h):
            Y = row * TILE + TILE - h + y
            if post_:
                tone = 10.0 if y == 0 else 8.4 - (x % 48 == 4) * 3 - (y == 1) * .6
            elif y < 2:
                tone = (9.8, 5.2)[y]
            elif y == h - 1:
                tone = 6.8
            elif x % 6 in (1, 2, 3):
                tone = (8.4, 7.4, 5.0)[x % 6 - 1] - (y == 2) * 1.4
            else:
                continue
            s.set_at((x, y), T.lit(tone, X, Y, lm, glow=.36))
    return s


def statue():
    """A keeper in a hood, holding a little lamp up; on a plinth, no taller than a person and a half."""
    w, h = 20, 38
    s = surface(w, h)
    for y in range(28, h):
        for x in range(2, 18):
            tone = 9.4 if y == 28 else 4.6 if y in (30, h - 1) else 7.8 - (x - 2) * .16 + (noise(x, y, 171) - .5) * .5
            s.set_at((x, y), stone(tone, x, y))
    for y in range(1, 28):
        half = 3.9 if y < 10 else 5.0 if y < 14 else 4.6 + (y - 14) * .12
        cx = 9.5
        for x in range(w):
            u = x + .5 - cx
            if abs(u) > half or y < 5 and hypot(u, y - 5) > 4.1 or y == 10 and abs(u) > 4.2:
                continue
            tone = 9.2 - (u + half) / (2 * half) * 3.6 + (noise(x, y, 172) - .5) * .4
            if 4 <= y <= 8 and abs(u + .2) < 2.3 - (y in (4, 8)) * .8:
                tone = 6.6 if y >= 6 and abs(u + .2) < 1.3 else 2.6       # a face, deep in the hood
            if y == 10:
                tone -= 2
            if y > 14 and int(u + 9) % 3 == 0:
                tone -= 1.1                                              # the robe's folds
            s.set_at((x, y), stone(tone, x, y))
    for x, y in ((13, 13), (14, 12), (14, 13), (15, 11), (15, 12), (14, 14)):
        s.set_at((x, y), stone(8.4, x, y))
    for y in range(6, 10):
        for x in range(14, 18):
            s.set_at((x, y), GLOW[6 if (x, y) in ((15, 7), (15, 8), (16, 8)) else 4] if 14 < x < 17 or y in (7, 8) else BRASS[2])
    soft_outline(s, EDGE)
    return s


def pillar():
    """The tomb's column, in the city's bluer light, and as tall as the wall it holds up."""
    s = T.pillar(46)
    for y in range(s.get_height()):
        for x in range(s.get_width()):
            r, g, b, a = s.get_at((x, y))
            if a:
                s.set_at((x, y), (*(EDGE if r + g + b < 90 else mix((r, g, b), GLOW[min(7, (r + g + b) // 90)], .16)), a))
    return s


def post():
    """A lamp post: brass on a stone foot. Its flame is one of the tomb's lamps, laid over the cup."""
    w, h = 12, 30
    s = surface(w, h)
    for y in range(6, h - 4):
        for x in range(5, 8):
            s.set_at((x, y), BRASS[4 - (x - 5)] if y % 9 else BRASS[1])
    for x in range(2, 11):
        s.set_at((x, 5), BRASS[4 if x < 6 else 3])
        s.set_at((x, 6), BRASS[2 if 2 < x < 10 else 1])
    for y in range(h - 4, h - 1):
        for x in range(3, 10):
            s.set_at((x, y), stone(8.6 - (y - h + 4) * 1.2 - (x > 7), x, y))
    soft_outline(s, EDGE)
    return s


def river_slab(s, key):
    """A seal as this city cuts it: the same grey-blue as its walls, and the river across it under the sockets."""
    x0, y0 = M.SEALS[key][0] * TILE, (M.SEALS[key][1] + 2) * TILE
    for v in range(FACE_H):
        for u in range(2 * TILE):
            x, y = x0 + u, y0 + v
            if 8 <= u <= 24 and v > 18 and u not in (15, 16):             # smooth it, below the sockets
                s.set_at((x, y), s.get_at((x0 + 6 + (x + y) % 2, y)))
            if u in (15, 16) and v >= 4:
                continue                                                  # the seam keeps its light
            color = mix(s.get_at((x, y))[:3], (44, 54, 78), .42)
            wave = v - (23 + (0, 0, 1, 2, 2, 1)[u % 6])
            if 5 <= u <= 26 and wave in (0, 1):
                color = mix(color, LIME[2] if wave == 0 else LIME[9], .55)
            s.set_at((x, y), color)


def smoothed(base, much, seed=181):
    """Dressed limestone on something round: how light it is, and how much of that is the light."""
    return lambda a, v, light, x, y: stone(base + light * much + (noise(x, y, seed) - .5) * .4, x, y)


def beacon(sockets):
    """A keepers' great lamp, unlit: a round foot with sockets in it, a column drawn in to its waist, and a glass in a brass
    cage under a cone of brass."""
    w, h = 36, 68
    s = surface(w, h)
    cx = w / 2
    PR.drum(s, cx, h - 7, h - 5, 17, smoothed(3.6, 5.2))                      # the foot: a step, and a drum on it
    PR.disc(s, cx, h - 7, 17, lambda a, d, light, x, y: stone(3.4 + PR.light(a / 17) * 5.2, x, y))
    PR.drum(s, cx, h - 18, h - 8, 15, smoothed(3.4, 5.6))
    PR.shade_under(s, cx, h - 17, 15, EDGE, ((0, .4),))
    PR.disc(s, cx, h - 18, 15, lambda a, d, light, x, y: stone(5.8 + light * 3.2 - max(0, .72 - d) * 9 + (d > .9) * .8, x, y))
    for n in range(sockets):                                              # what it has to be told, a glyph a socket
        left = int(cx - sockets * 3.5 + n * 7 + .5) + 1
        for x in range(left, left + 5):
            down = round(PR.dip(x + .5 - cx, 15)) - 4
            for y in range(h - 12 + down, h - 5 + down):
                s.set_at((x, y), LIME[2] if y < h - 6 + down else LIME[8])
            if x == left + 2:
                s.set_at((x, h - 9 + down), GLOW[2])
    if not sockets:                                                       # and the last wants a song: a row of notes
        for n, y in enumerate((h - 9, h - 11, h - 10, h - 12, h - 8)):
            for x in range(int(cx) - 10 + n * 4, int(cx) - 8 + n * 4):
                down = round(PR.dip(x + .5 - cx, 15)) - 4
                s.set_at((x, y + down), LIME[2])
                s.set_at((x, y + 1 + down), LIME[9])
    waist = lambda y: 4.2 + ((y - 38) / 12) ** 2 * 3.4 if y > 38 else 4.2 + (38 - y) * .5

    def fluted(a, v, light, x, y):
        cut = min(abs(a / waist(v) - way) for way in (-.9, -.3, .3, .9))
        return stone(3.6 + light * 6.0 - (cut < .13) * 1.4, x, y)

    PR.drum(s, cx, 33, h - 18, waist, fluted)                             # the column

    ramped = lambda base, much: lambda a, v, light, x, y: ramp(BRASS, base + light * much)
    PR.drum(s, cx, 29, 34, lambda y: 9.0 - (y - 29) * .7, ramped(.8, 3.2))      # the dish it stands in, round and shallow
    PR.drum(s, cx, 28, 29, 9.4, ramped(1.2, 3.4))
    PR.disc(s, cx, 28, 9.4, ramped(.6, 1.6))
    belly = lambda y: 6.9 + 1.8 * sin(max(0, min(1, (y - 10) / 18)) * pi)

    def glass(a, v, light, x, y):
        turn = a / belly(v)
        if min(abs(turn - r) for r in (-1.32, -.44, .44, 1.32)) < .085 or abs(v - 19) < .8:
            return ramp(BRASS, .8 + light * 3.4)
        shine = max(0, 1 - hypot((turn + .5) * 2.2, (v - 15) / 5))
        return mix(GLOW[0], GLOW[2 if light > .7 else 1], .35 + light * .5) if shine < .35 else mix(GLOW[2], GLOW[5], shine)

    PR.drum(s, cx, 10, 28, belly, glass)                                  # the glass, in its cage
    PR.shade_under(s, cx, 11, 8, EDGE, ((0, .5), (1, .3)))
    PR.cone(s, cx, 2, 9, 10.4, lambda a, t, light, x, y: ramp(BRASS, .9 + light * 3.3 - (t * 4 % 1 > .74) * .9), bell=1.2)      # and its cap
    for x in range(int(cx) - 10, int(cx) + 10):
        s.set_at((x, int(9 + PR.dip(x + .5 - cx, 10.4)) + 1), BRASS[0])
    for x, y, tone in ((17, 0, 4), (18, 0, 3), (16, 1, 4), (17, 1, 4), (18, 1, 3), (19, 1, 2), (17, 2, 3), (18, 2, 2)):
        s.set_at((x, y), BRASS[tone])
    soft_outline(s, EDGE)
    return s


def beacon_flame(f):
    """What a great lamp's light adds: the flame in the glass, and a halo round it. The glass is 45 up from its foot."""
    size, c = 104, 52
    s = surface(size, size)
    pulse = 1 + .05 * sin(f / 4 * 2 * pi)
    for y in range(size):
        for x in range(size):
            d = hypot(x + .5 - c, y + .5 - c)
            r = 50 * pulse
            if d < r:
                a = int(96 * (1 - d / r) ** 1.7)
                if a > 3:
                    s.set_at((x, y), (*GLOW[5 if d < 24 else 4], a - a % 4))
    sway = (0, 1, 0, -1)[f]
    for y in range(c - 11, c + 9):
        k = (y - (c - 11)) / 20
        half = 5.4 * sin(k * pi * .95) + .4
        mid = c + sway * (1 - k)
        for x in range(c - 8, c + 8):
            u = abs(x + .5 - mid)
            if u < half:
                s.set_at((x, y), GLOW[7 if u < half * .5 and k > .3 else 6 if u < half * .8 else 5])
    return s


def pool():
    """A lit lamp's light on the paving round it."""
    w, h = 304, 176
    s = surface(w, h)
    for y in range(h):
        for x in range(w):
            d = hypot((x + .5 - w / 2) / (w / 2), (y + .5 - h / 2) / (h / 2))
            if d < 1:
                a = 58 * (1 - d) ** 1.3 + (threshold(x, y) - .5) * 6
                if a > 3:
                    s.set_at((x, y), (*GLOW[5], int(a) // 6 * 6))
    return s


def bell(word, lit):
    """A bronze bell in a round house of its own: a drum with its glyph cut in it, four columns, and a cone of stone over
    them. Low enough to see somebody over."""
    w, h = 28, 32
    s = surface(w, h)
    cx = w / 2
    floor, eaves = h - 10, 10
    PR.drum(s, cx, floor, h - 5, 11.4, smoothed(4.2, 4.8, 191))             # the drum, and its floor
    PR.disc(s, cx, floor, 11.4, smoothed(5.6, 3.2, 191))
    PR.shade_under(s, cx, floor + 1, 11.4, EDGE, ((0, .35),))

    def column(turn, dark):
        x, y = cx + 9.2 * sin(turn * pi / 180), PR.K * 9.2 * cos(turn * pi / 180)
        PR.drum(s, x, eaves + y, floor + y, 1.4, smoothed(3.4 - dark, 5.8, 192))
        PR.drum(s, x, floor + y - 1, floor + y, 1.9, smoothed(4.4 - dark, 5, 192))

    for turn in (-128, 128):                                              # the two at the back
        column(turn, .8)
    side = lambda y: 1.6 + 2.7 * (max(0, y - 11) / 9) ** 1.5 + (y > 19) * .7

    def bronze(a, v, light, x, y):
        colour = ramp(BRASS, .4 + light * 3.8 + (int(v) in (16, 17)) * .6 - (int(v) == 18) * .8)
        return mix(colour, GLOW[6], .5 - (v - 11) / 10 * .2) if lit else mix(colour, (40, 92, 96), .22)

    for y in range(20, 24):                                               # its clapper, and the dark in its mouth
        for x in (13, 14):
            s.set_at((x, y), BRASS[3 if x == 13 else 1])
    PR.drum(s, cx, 11, 20, side, bronze)
    for x in (13, 14):
        for y in (22, 23):
            s.set_at((x, y), BRASS[2 if x == 13 else 1])
    for turn in (-52, 52):                                                # and the two at the front
        column(turn, 0)
    PR.shade_under(s, cx, eaves - 1, 9.4, EDGE, ((0, .5), (1, .45), (2, .35), (3, .2)))
    PR.drum(s, cx, eaves - 1, eaves, 11.4, smoothed(3.8, 5.0, 193))       # the ring they carry, and the cone on it
    PR.cone(s, cx, 1, eaves - 1, 11.8, lambda a, t, light, x, y: stone(3.8 + light * 5.8 - (t * 5 % 1 > .7) * 1.4, x, y), bell=1.9)
    s.set_at((13, 0), BRASS[4])
    s.set_at((14, 0), BRASS[2])
    s.set_at((13, 1), BRASS[3])
    s.set_at((14, 1), BRASS[1])
    _, units = PLW.word_strokes(word)
    carved = PLW.carve_mask(word, .105, (14 - 30 * .105, 8 + (21 - units * .105) / 2), (w, h + 20))
    # A glyph is tall and the drum is wide, so it lies on its side, as it would on a lintel, and bends round with it.
    for x, y in carved:
        px, py = 14 + (y - 18), h - 6 - (x - 14)
        if 4 <= px < w - 4:
            py += round(PR.dip(px + .5 - cx, 11.4)) - 3
            if s.get_at((px, py))[3]:
                s.set_at((px, py), GLOW[6] if lit else LIME[3])
    soft_outline(s, EDGE)
    return s


def bell_x(tiles):
    """The middle of a bell, in px: of its tile, or of its two."""
    return (min(x for x, _ in tiles) + max(x for x, _ in tiles) + 1) * TILE // 2


def stall():
    """A market counter of stone, a trough for fish let into the top, two posts left of its awning."""
    w, h = 50, 34
    s = surface(w, h)
    for left in (2, w - 5):
        for y in range(0, 22):
            for x in range(left, left + 3):
                s.set_at((x, y), stone(8.8 - (x - left) * 1.3 - (y == 0) * -1.2, x, y))
    for y in range(13, h - 1):
        for x in range(1, w - 1):
            if y < 21:                                                   # its top, from above
                tone = 9.4 if y == 13 or x == 1 else 8.0 + (noise(x // 3, y, 201) - .5) * .5
                if 7 <= x < 30 and 15 <= y < 19:
                    tone = 3.6 if y == 15 or x == 7 else 5.4
                if y == 20:
                    tone = 9.8
            else:
                tone = 6.8 - (y - 21) * .1 - (y == 21) * 2.4 - (x % 16 == 0) * 1.8 + (noise(x, y, 202) - .5) * .4
            s.set_at((x, y), stone(tone, x, y))
    for cx, r in ((37, 3), (43, 2.6)):                                   # two jars left standing on it
        for y in range(9, 19):
            for x in range(int(cx - 4), int(cx + 5)):
                half = r * (1 - ((y - 14) / 5.6) ** 2) ** .5 if y > 10 else 1.4
                if abs(x + .5 - cx) < half:
                    s.set_at((x, y), CLAY[max(0, min(4, int(3.4 - (x + .5 - cx) / r * 1.5)))])
    soft_outline(s, EDGE)
    return s


CLAY = T.rgb("4a3230", "6a4640", "8a5e50", "a87a64", "c49a80")


def jars():
    """Three tall jars against a wall, one on its side."""
    w, h = 22, 24
    s = surface(w, h)
    for cx, foot, r, tall in ((6, 20, 4.2, 16), (14, 22, 3.6, 13)):
        for y in range(foot - tall, foot):
            k = (y - (foot - tall)) / tall
            half = 1.9 if k < .16 else 1.3 if k < .24 else r * sin(min(1, (k - .1) * 1.05) * pi * .86) + .6
            for x in range(w):
                u = x + .5 - cx
                if abs(u) < half:
                    s.set_at((x, y), CLAY[max(0, min(4, int(3.6 - (u / half + 1) * 1.3 - (k > .9))))])
    for y in range(15, 22):
        for x in range(15, 22):
            if ((x - 18.4) / 3.4) ** 2 + ((y - 18.6) / 3) ** 2 < 1:
                s.set_at((x, y), CLAY[max(0, min(3, int(3 - (y - 15) * .4)))] if x > 16 else LIME[1])
    soft_outline(s, EDGE)
    return s


def bollard():
    w, h = 12, 15
    s = surface(w, h)
    for y in range(1, h - 1):
        half = 4.4 if y < 5 else 3.2 if y < h - 4 else 4.2
        for x in range(w):
            u = x + .5 - 6
            if abs(u) < half and not (y == 1 and abs(u) > 3):
                s.set_at((x, y), stone(9.6 - (y > 1) * 1 - (u + half) / (2 * half) * 3 - (y == 5) * 2.6, x, y))
    soft_outline(s, EDGE)
    return s


def day():
    """Daylight falling down the chapel stair: strongest at its top, gone two thirds of the way down."""
    w, h = 6 * TILE, 15 * TILE
    s = surface(w, h)
    sun = T.SUN
    for y in range(h):
        for x in range(w):
            u = abs(x + .5 - w / 2) / TILE
            down = y / h
            reach = max(0, 1 - down) ** 1.4 * (1 if u < 1 else max(0, 1 - (u - 1) * 1.6) * .5)
            a = 150 * reach + (threshold(x, y) - .5) * 14
            if a > 6:
                s.set_at((x, y), (*sun[6 if down < .2 else 5], int(a) // 8 * 8))
    return s


def river_door(f):
    """The river door behind Odra, its two leaves folding back from the seam on a stair as wide as they are: a patch
    of the tomb's wall."""
    w, h, jamb = 2 * TILE, FACE_H, 3
    x0, y0 = M_TOMB.RIVER_DOOR[0][0] * TILE, M_TOMB.RIVER_DOOR[0][1] * TILE - h
    shut = pygame.image.load(str(ASSETS / "tomb" / "ground.png"))
    s = pygame.Surface((w, h))
    leaf = w / 2 - jamb
    reach = (f + 1) / 5 * (leaf - 1)                                      # an edge of each leaf still shows, folded flat
    for y in range(h):
        for x in range(w):
            u, down = abs(x + .5 - w / 2), y - 4
            color = shut.get_at((x0 + x, y0 + y))[:3]
            if down >= 0 and u < reach:
                step = down % 5
                color = mix(LIME[9 if step == 3 else 7 if step < 3 else 3], GLOW[2], .4)
                color = mix(color, (6, 9, 18), min(1, 1.02 - down / 32))  # it goes down, away from the light
                if u > reach - 1 and f < 4:
                    color = GLOW[5]
            elif down >= 0 and u < leaf:                                  # the leaf, turned a little further each time
                across = (u - reach) / (leaf - reach) * leaf
                far = int(w / 2 + (across if x >= w / 2 else -across - 1))
                color = shut.get_at((x0 + max(jamb, min(w - 1 - jamb, far)), y0 + y))[:3]
                color = mix(color, GLOW[4] if f < 4 else LIME[2], .22 if f < 4 else .35)
            s.set_at((x, y), color)
    return s


def chapel_stair():
    """The way down in the floor of the fallen chapel, by day: two tiles by two, and its kerb."""
    w = 40
    s = surface(w, w)
    for y in range(w):
        for x in range(w):
            inside = 4 <= x < 36 and 4 <= y < 36
            if inside:
                k, r = divmod(y - 4, 5)
                tone = (10.6 if r == 0 else 9.0 if r < 3 else 5.6) - k * 1.15 - (x < 7) * 1.6
                color = LIME[max(1, min(11, int(tone + threshold(x, y) * .7)))]
                color = mix(color, (214, 190, 150), max(0, .22 - k * .05))      # daylight on the top treads
                color = mix(color, GLOW[1], min(.6, k * .1))
            elif y < 4:
                continue                                                 # open on this side: here you walk in
            else:
                edge = x in (0, w - 1) or y == w - 1
                tone = 6.4 if edge else 11.2 if x in (1, 36) or y == 36 else 10.0
                color = mix(LIME[int(tone)], (214, 196, 160), .3)
                if (x + y) % 13 == 0 and not edge:
                    color = mix(color, LIME[6], .5)
            s.set_at((x, y), color)
    return s


def key_icon():
    """The River Key, for the Story page: a chip of blue stone, two glyphs cut in it and still alight."""
    s = surface(32, 32)
    for y in range(32):
        for x in range(32):
            u, v = (x - 16) * .94 + (y - 16) * .34, (y - 16) * .94 - (x - 16) * .34
            if abs(u) < 8.4 - (v < -7) * (-7 - v) * 1.4 and -11 < v < 11.5 + u * .12 and not (u > 5.6 and v > 7.4):
                rim = abs(u) > 7 or v < -9.6 or v > 10
                tone = 4.6 - (u + v) * .1 + (noise(x, y, 211) - .5) * .8 + (rim and u + v < 0) * 1.6 - (rim and u + v > 0) * 1.4
                s.set_at((x, y), mix(GLOW[max(1, min(6, int(tone)))], LIME[6], .35))
    for n, word in enumerate(("rivo", "luma")):
        for x, y in PLW.carve_mask(word, .1, (12.6 + n * 7 - 3, 8.4 + n * .8), (32, 32)):
            if s.get_at((x, y))[3]:
                s.set_at((x, y), GLOW[7])
    soft_outline(s, (16, 18, 30))
    return s


def rubbed_bell():
    """What a rubbing of the big one shows: the bell, close to, and the stone it is over."""
    w, h = 28, 30
    s = surface(w, h)
    for y in range(5, 17):
        k = (y - 5) / 11
        half = 2.2 + 3.4 * k ** 1.6 + (y > 14) * .9
        for x in range(w):
            u = x + .5 - 14
            if abs(u) < half:
                s.set_at((x, y), mix(ramp(BRASS, 3.9 - (u + half) / (2 * half) * 3.2 + (y in (12, 13)) * .7), GLOW[6], .5 - k * .2))
    for x, tone in ((13, 2), (14, 1)):
        s.set_at((x, 17), BRASS[tone])
    for y in range(19, h - 1):
        for x in range(1, w - 1):
            s.set_at((x, y), stone(9.6 if y == 19 else 7.8 - x * .05 - (y == h - 2) * 2, x, y))
    _, units = PLW.word_strokes("kanta")
    for x, y in PLW.carve_mask("kanta", .105, (14 - 30 * .105, 8 + (21 - units * .105) / 2), (w, h + 20)):
        px, py = 14 + (y - 18), 24 - (x - 14)
        if 2 <= px < w - 2 and 20 <= py < h - 2:
            s.set_at((px, py), GLOW[6])
    soft_outline(s, EDGE)
    return s


def verse_icon():
    """The first verse, for the Story page: a rubbing of a bell, with the song's glyph beside it."""
    s = pygame.image.load(str(ASSETS / "items" / "story" / "rubbing.png")).convert_alpha() if pygame.display.get_surface() else \
        pygame.image.load(str(ASSETS / "items" / "story" / "rubbing.png"))
    s = s.copy()
    small = rubbed_bell()
    for y in range(7, 24):
        for x in range(6, 22):
            r, g, b, a = small.get_at((x, y))
            if a and s.get_at((x + 2, y + 1))[3]:
                s.set_at((x + 2, y + 1), (r, g, b, 255))
    return s


def sounds():
    """The bells, each its own note; one with a hand on it; and the river going down a flight of steps."""
    import random
    from prepare_gates import write
    audio = ASSETS / "audio"
    partials = ((.5, .30, 1.1), (1, .42, 1.5), (1.19, .16, 2.4), (1.5, .14, 2.8), (2, .20, 3.4), (2.74, .09, 5), (4.07, .05, 8))

    def toll(note, damp=1.0):
        return lambda t: sum(loud * exp(-t * fall * damp) * sin(2 * pi * note * ratio * t) for ratio, loud, fall in partials) * min(1, t * 260)

    for word, note in (("shala", 440.0), ("rivo", 587.33), ("luma", 659.26), ("kanta", 739.99), ("dorma", 293.66)):
        write(audio / f"bell-{word}.wav", 2.4, toll(note))
    write(audio / "bell-dull.wav", .5, toll(207.65, 7))
    rng, held = random.Random(8), [0.0, 0.0]

    def falls(t):
        held[0] += .22 * (rng.uniform(-1, 1) - held[0])                 # a rush, and a slower pouring under it
        held[1] += .03 * (rng.uniform(-1, 1) - held[1])
        swell = min(1, t / .8) * min(1, max(0, (3.6 - t) / 1.5))
        return (held[0] * .7 + held[1] * 2.2) * swell * (.8 + .2 * sin(t * 9))

    write(audio / "river-falls.wav", 3.6, falls)


def paint_pieces():
    pygame.init()
    for f in range(5):
        pygame.image.save(river_door(f), str(ASSETS / "tomb" / f"seal-river-{f}.png"))
    pygame.image.save(chapel_stair(), str(ASSETS / "old_city" / "chapel-stair.png"))
    pygame.image.save(key_icon(), str(ASSETS / "items" / "story" / "river_key.png"))
    pygame.image.save(verse_icon(), str(ASSETS / "items" / "story" / "verse.png"))
    save = lambda name, s: pygame.image.save(s, str(OUT / f"{name}.png"))
    for make in (statue, pillar, post, pool, stall, jars, bollard, day):
        save(make.__name__, make())
    for key in M.GREAT_LAMPS:
        save(f"lamp-{key}", beacon(len(M.SEALS[key][2]) if key in M.SEALS else 0))
    for f in range(4):
        save(f"beacon-{f}", beacon_flame(f))
    for word in M.BELLS:
        save(f"bell-{word}", bell(word, False))
        save(f"bell-{word}-lit", bell(word, True))
    for word in set(M.STELES.values()):
        save(f"stone-{word}", T.teaching_stone(word, False))
        save(f"stone-{word}-rubbed", T.teaching_stone(word, True))
        save(f"glyph-{word}", T.glyph(word, False))
        save(f"glyph-{word}-lit", T.glyph(word, True))


# --- the river ------------------------------------------------------------------------------------------------------------------
def standing():
    """(picture, left, top, its foot's height) for everything that stands where the river can reach, back to front."""
    load = lambda folder, name: pygame.image.load(str(ASSETS / folder / f"{name}.png"))
    out = []

    def stand(image, cx, row, tile):
        foot = (row + 1) * TILE
        out.append((foot, image, cx - image.get_width() // 2, foot - image.get_height(), M.HEIGHTS[tile[1]][tile[0]]))

    for tiles, folder, name in ((M.PILLARS, "city", "pillar"), (M.JARS, "city", "jars"), (M.BOLLARDS, "city", "bollard"),
                                (M.STATUES, "city", "statue"), (M.POSTS, "city", "post")):
        image = load(folder, name)
        for x, y in tiles:
            stand(image, x * TILE + 8, y, (x, y))
    for x, y in M.STALLS:
        stand(load("city", "stall"), x * TILE + 24, y, (x, y))
    for key, ((x, y), _) in M.GREAT_LAMPS.items():
        stand(load("city", f"lamp-{key}"), (x + 1) * TILE, y, (x, y))
    for word, tiles in M.BELLS.items():
        stand(load("city", f"bell-{word}"), bell_x(tiles), tiles[0][1], tiles[0])
    for i, (left, right, row) in enumerate(M.RAILS):
        stand(load("city", f"rail-{i}"), (left + right + 1) * TILE // 2, row, (left, row))
    return sorted(out, key=lambda thing: thing[0])


def heights():
    """How high every pixel stands, with everything on the streets in its place."""
    high = array("f")
    with open(HEIGHTS, "rb") as kept:
        high.fromfile(kept, W * H)
    for foot, image, left, top, base in standing():
        for v in range(image.get_height()):
            for u in range(image.get_width()):
                x, y = left + u, top + v
                if 0 <= x < W and 0 <= y < H and image.get_at((u, v))[3] > 200:
                    high[y * W + x] = base + (foot - 1 - y) / TILE
    return high


def ripple_marks(f, open_water, box):
    """{pixel: how bright} for the ripples in one frame, the towpath's own, out in open water only."""
    x0, y0, x1, y1 = box
    marks = {}
    for cy in range(y0 // 13 - 1, y1 // 13 + 1):
        for cx in range(x0 // 34 - 1, x1 // 34 + 1):
            if noise(cx, cy, 320) > .42:
                continue
            age = (f + int(noise(cx, cy, 321) * FRAMES)) % FRAMES
            ox, oy = cx * 34 + int(noise(cx, cy, 322) * 22), cy * 13 + int(noise(cx, cy, 323) * 8)
            for dx, dy, long in RIPPLES[int(noise(cx, cy, 324) * len(RIPPLES))]:
                n = max(1, round(long * LIFE[age]))
                left, y = ox + dx - age + (long - n) // 2, oy + dy
                for x in range(left, left + n):
                    if x0 <= x < x1 and y0 <= y < y1 and open_water(x, y):
                        marks[x, y] = 2 if x == left or n < 4 else 1
    return marks


SHALLOW, DARK = (34, 84, 122), (9, 22, 42)
BRIGHT = ((62, 122, 154), (118, 176, 198))


def river(high, surface_, frames, box=(0, 0, W, RIVER_H)):
    """The river over the city with its surface at this height, in px `box`: a picture for each frame asked for."""
    x0, y0, x1, y1 = box
    ground = pygame.image.load(str(OUT / "ground.png"))
    w = x1 - x0
    up, down = {}, {}                                                    # how far open water runs above and below each pixel
    for x in range(x0, x1):
        run = 0
        for y in range(max(0, y0 - 40), y1):
            run = run + 1 if high[y * W + x] < surface_ else 0
            if run and y >= y0:
                up[x, y] = run
        run = 0
        for y in range(min(H, y1 + 12) - 1, y0 - 1, -1):
            run = run + 1 if high[y * W + x] < surface_ else 0
            if run and y < y1:
                down[x, y] = run
    still = surface(w, y1 - y0)
    for (x, y), k in up.items():
        depth = surface_ - high[y * W + x]
        deep = min(1.0, int(depth * 4) / 4 / 4.2)
        color = mix(SHALLOW, DARK, deep ** .8)
        alpha = 120 + int(deep * 8) * 14
        over = y - 2 * k + 1
        if 1 < k < 30 and over >= 0 and (y % 4 or k < 8):                # the wall it stands against, upside down in it
            r, g, b = ground.get_at((min(W - 1, max(0, x + round(1.3 * sin(y * .9)))), over))[:3]
            bright = (r + g + b) // 3
            if bright > 60:
                color = mix(color, ramp(GLOW, bright / 34), .3 * (1 - k / 30))
                alpha = min(236, alpha + 16)
        if 2 < k < 7:
            color = mix(color, DARK, .35)
        still.set_at((x - x0, y - y0), (*color, min(236, alpha)))
    posts = [(px * TILE + 8, py) for px, py in M.POSTS if M.HEIGHTS[py][px] > surface_]
    out = []
    for f in frames:
        s = still.copy()
        for (x, y), k in up.items():
            if k > 2 and down[x, y] > 1:
                continue
            lap = (noise(x // 4, y // 24, 309) + f / FRAMES) % 1
            if k == 1 and lap < .7:
                s.set_at((x - x0, y - y0), (*BRIGHT[lap < .34], 235))
            elif k == 2 and lap < .3:
                s.set_at((x - x0, y - y0), (*BRIGHT[0], 220))
            elif down[x, y] == 1 and lap < .5:
                s.set_at((x - x0, y - y0), (*BRIGHT[0], 210))
        calm = lambda x, y: up.get((x, y), 0) >= 9 and down.get((x, y), 0) >= 5 and (x + 4, y) in up and (x - 4, y) in up
        for (x, y), bright in ripple_marks(f, calm, box).items():
            s.set_at((x - x0, y - y0), (*BRIGHT[bright - 1], 150 if bright == 1 else 190))
        for px, row in posts:                                            # the lamps along the edge, long in the water
            for step in range(34):
                y = (row + 1) * TILE + 18 + step
                wide = 2 if 6 < step < 22 else 1
                if (step + f) % 6 > 3 or noise(px + f, step // 2, 310) < .2:
                    continue
                shift = round(1.4 * sin(step * .8 + f * pi / 3))
                for x in range(px - wide + shift, px + wide + shift):
                    if (x, y) in up and x0 <= x < x1 and y0 <= y < y1:
                        s.set_at((x - x0, y - y0), (*GLOW[5 if wide == 2 and step % 3 else 4], 190))
        out.append(s)
    return out


def paint_water(lamps):
    pygame.init()
    for f, frame in enumerate(river(heights(), M.SURFACES[lamps], range(FRAMES))):
        pygame.image.save(frame, str(OUT / f"water-{lamps}-{f}.png"))


def paint_drain(key):
    """The view below a lamp, as the river goes from where it stood to where that lamp sends it."""
    pygame.init()
    n = M.LAMP_ORDER.index(key)
    high, start, end = heights(), M.SURFACES[n], M.SURFACES[n + 1]
    left, top = M.drain_view(key)
    box = (max(0, left - M.DRAIN_MARGIN), max(0, top - M.DRAIN_MARGIN),
           min(W, left + 320 + M.DRAIN_MARGIN), min(RIVER_H, top + 180 + M.DRAIN_MARGIN))
    for step in range(M.DRAIN_STEPS):
        t = (step + 1) / M.DRAIN_STEPS
        frame, = river(high, start + (end - start) * t, (step % FRAMES,), box)
        pygame.image.save(frame, str(OUT / f"drain-{key}-{step}.png"))


def main(*only):
    OUT.mkdir(parents=True, exist_ok=True)
    wanted = lambda job: not only or job in only
    with ProcessPoolExecutor(6) as pool_:
        first = [pool_.submit(job) for name, job in (("ground", paint_ground), ("pieces", paint_pieces), ("sounds", sounds)) if wanted(name)]
        for job in first:
            job.result()
        if wanted("water"):
            for job in [*(pool_.submit(paint_water, n) for n in range(4)), *(pool_.submit(paint_drain, key) for key in M.LAMP_ORDER)]:
                job.result()


if __name__ == "__main__":
    main(*sys.argv[1:])
