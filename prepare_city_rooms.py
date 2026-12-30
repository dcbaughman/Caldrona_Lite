"""Paints the insides of Velakanta's houses into the city's ground picture. prepare_city.py calls furnish().

Every piece is drawn where it stands, in the light that falls there, in the city's own stone with old wood,
wool and clay added to it. A person is ten px across and about eighteen tall: a table comes to the hip, a
bed is a person long. Nothing is outlined: the shade under a thing and the light on its near edge hold it
off the floor. In the market's houses the same pieces have had a hundred years of river over them.
"""
from math import cos, hypot, pi, sin

import city_map as M
import city_rooms as R
import prepare_lower_workings as PLW
import prepare_tomb as T
from prepare_town_tiles import mix, noise

TILE, FACE_H, LIME, GLOW, BRASS, VOID = T.TILE, T.FACE_H, T.LIME, T.GLOW, T.BRASS, T.VOID
smooth, threshold = T.smooth, T.threshold
WOOD = T.rgb("1f1613", "35241c", "4e3627", "6c4b34", "8c6646", "ac8659", "caa678")
WOOL = T.rgb("33323b", "524f59", "787379", "9f9997", "c1b9b0", "dcd4c7", "f0e9dc")
BLUE = T.rgb("161f36", "21345c", "304d84", "476cac", "6f97cb", "9fbfe1", "cfe0ef")
RUST = T.rgb("2c1617", "4d2522", "76392d", "9d553b", "bf7a51", "d8a578", "ebcba4")
CLAY = T.rgb("33211f", "543631", "76503f", "98694f", "b88a68", "d2ac88", "e6cbaa")
PLASTER = T.rgb("2c2d38", "424450", "5a5b67", "757580", "928f97", "aeaaab", "c8c2bd")
RIVER = (44, 66, 72)                     # what a hundred years of it leaves on everything
WEED = T.rgb("1c2e30", "294440", "3a5c50", "527a62")


class Brush:
    """Draws one piece, in px from the top left corner of the tiles it stands on."""

    def __init__(self, s, lm, x, y, wide, deep, wet):
        self.s, self.lm, self.x, self.y, self.wet = s, lm, x * TILE, y * TILE, wet
        self.w, self.h = wide * TILE, deep * TILE
        self.seed = x * 31 + y * 17

    def lit(self, color, x, y):
        """A colour under the lamps that are near it."""
        bright, blue, _ = T.light(self.lm, x, y)
        k = min(1.12, .4 + .56 * bright)
        color = tuple(min(255, int(c * k)) for c in color)
        return mix(color, GLOW[4], min(1, blue / (blue + .55)) * .2)

    def color(self, u, v, color, light=True):
        x, y = self.x + int(u), self.y + int(v)
        if self.wet:
            color = mix(color, RIVER, .22 if noise(x // 2, y // 2, 61) > .3 else .36)
        self.s.set_at((x, y), self.lit(color, x, y) if light else color)

    def dot(self, u, v, ramp, tone):
        x, y = self.x + int(u), self.y + int(v)
        self.color(u, v, ramp[max(0, min(len(ramp) - 1, int(tone + threshold(x, y) * .85)))])

    def glow(self, u, v, tone):
        self.s.set_at((self.x + int(u), self.y + int(v)), GLOW[tone])

    def shade(self, u0, v0, u1, v1, dark=.45):
        for v in range(int(v0), int(v1)):
            for u in range(int(u0), int(u1)):
                at = self.x + u, self.y + v
                self.s.set_at(at, mix(self.s.get_at(at)[:3], VOID, dark))

    def box(self, u0, v0, u1, v1, ramp, tone, grain=0.0, along=True):
        """A flat face: lit along its top and left, dark along its right, with a grain running one way."""
        for v in range(int(v0), int(v1)):
            for u in range(int(u0), int(u1)):
                t = tone + (v == int(v0)) * .9 + (u == int(u0)) * .5 - (u == int(u1) - 1) * .9
                if grain:
                    a, b = (u // 7, v // 2) if along else (u // 2, v // 7)
                    t += (noise(a + self.seed, b, 62) - .5) * grain
                self.dot(u, v, ramp, t)

    def block(self, u0, top, front, foot, u1, ramp, tone=4.2, grain=.9, legs=0):
        """Something with a top seen from above and a front below it. legs: how much of the front is only legs."""
        self.shade(u0 + 1, foot - 1, u1 + 2, foot + 1, .3)
        self.box(u0, top, u1, front, ramp, tone, grain)
        for u in range(int(u0), int(u1)):                                # the near edge catches the light
            self.dot(u, front - 1, ramp, tone + 1)
        solid = foot - legs
        self.box(u0, front, u1, solid, ramp, tone - 1.9, grain * .7)
        for u in range(int(u0), int(u1)):
            self.dot(u, front, ramp, tone - 2.8)
        if legs:
            self.shade(u0 + 1, solid, u1 - 1, foot - 1, .5)
            for left in (u0, u1 - 3):
                self.box(left, solid, left + 3, foot, ramp, tone - 1.4)

    def oval(self, cu, cv, ru, rv, ramp, tone, fall=1.6):
        """Something round, lit from the upper left."""
        for v in range(int(cv - rv) - 1, int(cv + rv) + 2):
            for u in range(int(cu - ru) - 1, int(cu + ru) + 2):
                a, b = (u + .5 - cu) / ru, (v + .5 - cv) / rv
                if a * a + b * b <= 1:
                    self.dot(u, v, ramp, tone - (a + b) * fall * .5)

    def jar(self, cu, foot, r, tall, ramp=CLAY, tone=4.0, mouth=True):
        for k in range(int(tall)):
            v, t = foot - tall + k, k / tall
            half = r * .52 if t < .14 else r * .4 if t < .24 else r * sin(min(1, (t - .1) * 1.06) * pi * .84) + .4
            for u in range(int(cu - r) - 1, int(cu + r) + 2):
                a = u + .5 - cu
                if abs(a) < half:
                    self.dot(u, v, ramp, tone + .6 - (a / half + 1) * 1.1 - (t > .9) * .8)
        if mouth:
            for u in range(int(cu - r * .4), int(cu + r * .4) + 1):
                self.dot(u, foot - tall, ramp, 1.4)

    def little_lamp(self, cu, foot, lit=False):
        """One of the city's small lamps: a brass foot, a glass, a cap."""
        for u in (-1, 0, 1):
            self.dot(cu + u, foot - 1, BRASS, 3 - u)
        for v in (2, 3, 4):
            for u in (-1, 0, 1):
                if lit:
                    self.glow(cu + u, foot - v, 7 if u == 0 else 5)
                else:
                    self.dot(cu + u, foot - v, BLUE, 3.6 - u)
        self.dot(cu, foot - 5, BRASS, 4)

    def mug(self, u, foot, ramp=CLAY):
        self.box(u, foot - 4, u + 4, foot, ramp, 4)
        self.dot(u + 1, foot - 4, ramp, 1)
        self.dot(u + 2, foot - 4, ramp, 1)


# --- on the floor --------------------------------------------------------------------------------------------
def rug(b):
    """Woven by somebody on this street: a border, a band of river down the middle, a fringe at each end."""
    u0, v0, u1, v1 = 4, 2, b.w - 4, b.h - 2 if b.h else 2 * TILE + 6
    middle = (v0 + v1 - 1) / 2
    for v in range(v0, v1):
        for u in range(u0 - 2, u1 + 2):
            if u < u0 or u >= u1:
                if v % 2:
                    b.dot(u, v, WOOL, 2.8)
                continue
            edge = min(u - u0, u1 - 1 - u, v - v0, v1 - 1 - v)
            wave = v - middle - 2.6 * sin(u * .24)
            ramp, tone = (RUST, 2.4) if edge < 2 else (WOOL, 3.4) if edge == 2 else (BLUE, 2.2)
            if edge > 3 and abs(wave) < 1.7:
                ramp, tone = (BLUE, 4.4) if abs(wave) > .8 else (WOOL, 4.4)
            elif edge > 3 and (u + (v // 4) * 3) % 12 == 0 and v % 4 == 1:
                ramp, tone = RUST, 3.4
            b.dot(u, v, ramp, tone + (noise(u + b.seed, v, 63) - .5) * .9 - (smooth(u, v, 6, 64) > .74) * .6)


def weed(b):
    """What the river left when it went: a drift of silt, and weed lying the way the water ran."""
    for v in range(-2, 2 * TILE):
        for u in range(2 * TILE):
            d = hypot((u - TILE) / 17, (v - 13) / 12) + (smooth(u + b.seed, v, 4, 65) - .5) * .7
            if d < .9:
                at = b.x + u, b.y + v
                color = mix(b.s.get_at(at)[:3], (92, 90, 84), .34)
                if noise((u + v // 3) // 5, v, 66) > .72 and d < .7:
                    color = mix(color, WEED[2 + (v % 3 == 0)], .75)
                b.s.set_at(at, color)


# --- to sit, sleep and eat at --------------------------------------------------------------------------------
def stool(b, cushion=False):
    b.shade(3, 12, 14, 15, .35)
    for u in (4, 10):
        b.box(u, 8, u + 2, 14, WOOD, 2.2)
    b.oval(8, 7.4, 5.6, 3.6, WOOD, 3.4, 1)
    b.oval(8, 6.2, 5.4, 3.2, RUST if cushion else WOOD, 4.0 if cushion else 4.8, 1.2)
    if cushion:
        b.oval(8, 5, 4.6, 2.6, RUST, 4.6, 1.2)


def cushion(b):
    stool(b, True)


def bed(b, u0, u1, top, foot, ramp, pillows):
    """A bed with its head to the north, made."""
    b.shade(u0 + 1, foot - 1, u1 + 2, foot + 1, .35)
    b.box(u0, top, u1, foot, WOOD, 2.6, .8, along=False)
    b.box(u0, top, u1, top + 4, WOOD, 4.2, .8)
    b.box(u0 + 1, top + 4, u1 - 1, foot - 3, WOOL, 4.4, .5)
    wide = (u1 - u0 - 4) / pillows
    for n in range(pillows):
        b.oval(u0 + 2 + wide * (n + .5), top + 7.5, wide / 2 - .4, 3, WOOL, 5.4, 1)
    turn = top + 12
    for v in range(turn, foot - 3):
        for u in range(u0 + 1, u1 - 1):
            side = min(u - u0 - 1, u1 - 2 - u)
            stripe = v in (turn + 5, turn + 6) or v == foot - 7
            tone = 3.6 - (side == 0) * 1.2 + (smooth(u + b.seed, v, 5, 67) - .5) * 1.5
            b.dot(u, v, WOOL if v < turn + 2 or stripe else ramp, 5 if v < turn + 2 else 4 if stripe else tone)
    b.box(u0, foot - 4, u1, foot, WOOD, 3.4, .6)


def bunk(b):
    bed(b, 1, 15, 0, b.h - 2, BLUE, 1)


def bigbed(b):
    bed(b, 2, b.w - 2, -7, b.h - 3, RUST, 2)


def cot(b):
    """A child's bed, and the boat somebody left in it."""
    b.shade(2, 13, 15, 16, .35)
    b.box(1, 1, 15, 14, WOOD, 3.6, .8)
    b.box(3, 3, 13, 11, WOOL, 4.6, .5)
    b.box(3, 7, 13, 11, BLUE, 3.8, .8)
    for u in range(5, 12):                                               # the boat, and its stub of a candle
        b.dot(u, 6, WOOD, 4.8)
        if 5 < u < 11:
            b.dot(u, 7, WOOD, 2.6)
    b.dot(8, 4, WOOL, 6)
    b.dot(8, 5, WOOL, 5)
    for u in range(1, 15, 3):
        b.dot(u, 11, WOOD, 5)
        b.dot(u, 12, WOOD, 2)


def table(b, laid=False):
    b.block(1, 1, 10, 15, b.w - 1, WOOD, 4.0, 1.2, legs=3)
    if laid:
        for n in range(5):
            u = 6 + n * 9
            b.oval(u, 4.4 + n % 2 * 2.4, 2.9, 1.9, CLAY, 5, 1)
            b.oval(u, 4.2 + n % 2 * 2.4, 1.7, 1, CLAY, 1.6, 0)
            b.dot(u + 4, 5 + n % 2 * 2, WOOL, 5)                          # a spoon beside each
            b.dot(u + 4, 6 + n % 2 * 2, WOOL, 3)
    else:
        b.mug(6, 7)
        b.mug(b.w - 11, 6)
        b.oval(b.w / 2, 5, 3.4, 1.8, CLAY, 4, 1)


def supper(b):
    table(b, laid=True)


def smalltable(b):
    """A sewing table: shears, and a reel of red."""
    b.block(1, 2, 10, 15, 15, WOOD, 4.2, 1, legs=3)
    for n in range(5):
        b.dot(4 + n, 4 + n // 2, WOOL, 6)
        b.dot(4 + n, 6 - n // 2, WOOL, 4)
    b.box(10, 4, 13, 8, RUST, 4.4)


# --- along the walls --------------------------------------------------------------------------------------------
def case(b, top, rows, ramp=WOOD):
    """An open set of shelves against the north wall. Gives the row each shelf's things stand on."""
    b.shade(2, 13, b.w + 1, 16, .35)
    b.box(1, top, b.w - 1, 14, ramp, 1.2)
    b.box(1, top - 1, b.w - 1, top + 2, ramp, 4.8, .8)
    step = (14 - top - 2) / rows
    feet = [round(top + 2 + step * (n + 1)) - 2 for n in range(rows)]
    for foot in feet:
        b.box(1, foot, b.w - 1, foot + 2, ramp, 3.8, .8)
    for u in (1, b.w - 3):
        b.box(u, top, u + 2, 14, ramp, 3.4, .6, along=False)
    return feet


def dresser(b):
    """Plates standing in a rack above, jars on the shelf, a cupboard under them."""
    first, second, _ = case(b, -20, 3)
    for n in range(4):
        b.oval(7 + n * 6, first - 4, 2.8, 3.6, CLAY if n % 2 else BLUE, 4.6, 1.4)
    for n in range(4):
        b.jar(6 + n * 6.4, second, 2.5, 7, CLAY, 4.2)
        b.dot(6 + n * 6.4, second - 7, WOOL, 5)                           # wax
    b.box(3, second + 2, b.w / 2, 13, WOOD, 3.4, .8, along=False)
    b.box(b.w / 2, second + 2, b.w - 3, 13, WOOD, 3.2, .8, along=False)
    b.dot(b.w / 2 - 2, 8, BRASS, 4)
    b.dot(b.w / 2 + 1, 8, BRASS, 4)


def clothshelf(b):
    for n, foot in enumerate(case(b, -20, 3)):
        for k in range(3):
            ramp = (BLUE, WOOL, BLUE, RUST, BLUE, WOOL)[(n * 2 + k) % 6]
            tall = 5 + (n + k) % 3
            for v in range(tall):
                for u in range(8):
                    b.dot(4 + k * 9 + u, foot - 1 - v, ramp, 3.9 - (v % 2) * 1.3 + (v == tall - 1) - (u == 7))


def lampshelf(b):
    """Row on row of the city's small lamps. In the lamp keeper's house, four are burning."""
    n = 0
    for foot in case(b, -22, 3):
        for u in range(6, b.w - 5, 6):
            b.little_lamp(u, foot, lit=not b.wet and n in (3, 9, 10, 17))
            n += 1


def tablets(b):
    """Clay tablets on edge, in pigeonholes."""
    for n, foot in enumerate(case(b, -22, 3)):
        u = 4
        while u < b.w - 7:
            wide = 3 + int(noise(u, n, 68) * 3)
            tall = 6 + int(noise(u, n, 69) * 3)
            if noise(u, n, 70) > .1:
                for v in range(tall):
                    for k in range(wide):
                        b.dot(u + k, foot - 1 - v, WOOL if noise(u, n, 71) > .35 else CLAY,
                              4.4 - k * .5 + (v == tall - 1) - (1 < v < tall - 2 and v % 2 and 0 < k < wide - 1) * 1.6)
            u += wide + 1


def potshelf(b):
    """Bowls nested by size, and a few tall pots."""
    for n, foot in enumerate(case(b, -20, 3, LIME[2:9])):
        for k in range(5):
            cu = 7 + k * 8.6
            if (n + k) % 3 == 0:
                b.jar(cu, foot, 3.2, 8, CLAY, 4.4)
            else:
                for i, half in enumerate((1.6, 2.6, 3.4, 3.8, 3.2)):
                    for u in range(int(cu - half), int(cu + half) + 1):
                        b.dot(u, foot - 1 - i, CLAY, 3 + i % 2 * 1.6 - (u - cu) * .2)


def coats(b):
    """Three oilskins on pegs, and three pairs of boots on the bench under them."""
    b.box(1, -27, b.w - 1, -24, WOOD, 4.2, .8)
    b.block(1, 4, 8, 14, b.w - 1, WOOD, 4, 1, legs=4)
    for n in range(3):
        cu = 6 + n * 10
        b.dot(cu, -24, BRASS, 4)
        for v in range(-23, -2):
            half = 1.6 + min(3, (v + 23) * .8) + max(0, v + 10) * .08
            for u in range(int(cu - half), int(cu + half) + 1):
                a = (u - cu) / half
                b.dot(u, v, BRASS if n == 1 else BLUE, (2.4 if n == 1 else 3.2) - a * .9 - (abs(u - cu) < 1) * 1.1 - (int(u + n) % 4 == 0) * .5)
        for side in (-3, 1):
            b.box(cu + side, 0, cu + side + 2, 5, WOOD, 1.8)
            b.dot(cu + side + 2, 4, WOOD, 1.4)


def desk(b):
    """A writing desk against the wall: a book open on it, and a lamp that nobody has put out."""
    b.block(1, -2, 7, 15, b.w - 1, WOOD, 4.2, 1.1, legs=3)
    b.box(6, 0, 18, 6, WOOL, 5, .4)
    for v in (1, 3, 4):
        for u in range(7, 17):
            if u not in (11, 12) and noise(u, v, 72) > .3:
                b.dot(u, v, WOOL, 1.8)
    for v in range(0, 6):
        b.dot(12, v, WOOL, 3)
    b.little_lamp(25, 4, True)
    b.dot(b.w / 2, 10, BRASS, 4)


def wool(b):
    """A basket of it, wound in balls."""
    b.shade(2, 12, 15, 15, .35)
    b.oval(8, 9, 6.4, 5, WOOD, 3.4, 1.6)
    for v in range(7, 13):
        for u in range(2, 14):
            if hypot((u + .5 - 8) / 6.4, (v + .5 - 9) / 5) < 1 and (u + v) % 3 == 0:
                b.dot(u, v, WOOD, 5)
    for cu, cv, ramp in ((5, 5.6, BLUE), (10.4, 5.4, WOOL), (8, 4, RUST)):
        b.oval(cu, cv, 2.9, 2.6, ramp, 4.4, 1.8)


def loom(b):
    """As wide as the wall: the warp hanging white above, the woven river below, and one red thread."""
    top, edge, foot = -27, -9, 9
    b.shade(2, 12, b.w + 1, 16, .35)
    b.shade(3, top, b.w - 3, foot, .35)
    for v in range(top + 3, foot):
        for u in range(5, b.w - 5):
            if v < edge:
                if u % 2:
                    b.dot(u, v, WOOL, 3.6 + (v % 5 == 0) * .6)
            elif v == edge:
                b.dot(u, v, RUST, 4.6)
            else:
                bend = 24 + 11 * sin((v - edge) * .42) - u
                ramp, tone = (WOOL, 4.6) if abs(bend) < 1 else (BLUE, 4.6) if abs(bend) < 3.4 else (BLUE, 2.2)
                b.dot(u, v, ramp, tone + (noise(u, v, 73) - .5) * .7 - ((u + v) % 2) * .3)
    for u in (1, b.w - 5):
        b.box(u, top, u + 4, 14, WOOD, 3.8, .8, along=False)
    b.box(1, top - 1, b.w - 1, top + 3, WOOD, 4.8, .8)
    b.box(3, edge - 5, b.w - 3, edge - 3, WOOD, 4.4, .8)                  # the beater, still up
    b.box(1, foot, b.w - 1, foot + 4, WOOD, 4.8, .8)


def oiljars(b):
    for cu, r, tall in ((8.5, 7, 22), (24, 6.4, 19)):
        b.shade(cu - r + 1, 12, cu + r + 2, 16, .35)
        b.jar(cu, 15, r, tall, CLAY, 4)
        for u in range(int(cu - r * .6), int(cu + r * .6)):               # a band of blue glaze
            b.dot(u, 15 - tall + 9, BLUE, 4.4 - (u - cu) * .2)
            b.dot(u, 15 - tall + 10, BLUE, 3 - (u - cu) * .2)


def hearth(b):
    """A stone chimney breast with a mantel, the fire long out, and a pot on its hook."""
    b.shade(2, 14, b.w + 1, 16, .3)
    for v in range(-28, 15):
        for u in range(3, b.w - 3):
            x, y = b.x + u, b.y + v
            row = (v + 28) // 6
            seam = (v + 28) % 6 == 5 or (u + row % 2 * 5) % 11 == 10
            tone = 3.4 if seam else 7.2 + (noise((u + row % 2 * 5) // 11, row, 74) - .5) * 1.6 - (u > b.w - 6) * 2 + (u < 5)
            b.dot(u, v, LIME, tone)
    for v in range(-9, 12):                                              # the opening
        for u in range(12, b.w - 12):
            arch = 10 - (100 - min(100, (u + .5 - b.w / 2) ** 2)) ** .5 * .5 if v < -4 else -9
            if v >= -9 + max(0, abs(u + .5 - b.w / 2) - 8) * .8:
                b.dot(u, v, LIME, .6 + (v > 6) * (1.2 + noise(u, v, 75) * 1.6))
    b.box(1, -14, b.w - 1, -10, LIME, 9.2, .8)
    b.shade(3, -10, b.w - 3, -9, .4)
    b.box(8, 11, b.w - 8, 15, LIME, 8.2, .8)
    b.dot(b.w / 2, -8, BRASS, 2)
    b.dot(b.w / 2, -7, BRASS, 2)
    b.oval(b.w / 2, -1, 5.4, 4.6, LIME, 3.4, 2.2)
    b.box(b.w / 2 - 5, -6, b.w / 2 + 5, -4, LIME, 5)
    if not b.wet:
        b.jar(8, -14, 2.4, 7, BLUE, 4.6)
        b.jar(b.w - 8, -14, 2.4, 6, CLAY, 4.4)


def lectern(b):
    b.shade(3, 13, 14, 16, .35)
    b.box(5, 4, 11, 14, LIME, 7, .8)
    b.box(3, 12, 13, 15, LIME, 8, .8)
    b.box(2, -2, 14, 5, WOOD, 4.4, .8)
    b.box(4, -1, 12, 4, WOOL, 5, .4)
    for v in (0, 2):
        for u in range(5, 11):
            b.dot(u, v, WOOL, 2.2)


def schooldesk(b):
    """Low, for two, with a slate at each place."""
    b.block(1, 3, 10, 15, b.w - 1, WOOD, 4, 1.1, legs=3)
    for u in (4, 18):
        b.box(u, 4, u + 9, 9, LIME, 2.2)
        for k in range(1, 8):
            if noise(u + k, b.seed, 76) > .35:
                b.dot(u + k, 6, WOOL, 5)
            if noise(u + k, b.seed, 77) > .6:
                b.dot(u + k, 7, WOOL, 4)


# --- under the river ------------------------------------------------------------------------------------------------
def kiln(b):
    """A brick beehive with its mouth open, and what was in the last firing."""
    cu = b.w / 2
    b.shade(4, 13, b.w - 1, 16, .35)
    b.box(cu - 5, -30, cu + 5, -16, RUST, 2.6, 1.4)                       # the flue
    for v in range(-22, 15):
        half = 22 * (1 - max(0, (1 - v) / 23.5) ** 2) ** .5 if v < 1 else 22
        for u in range(int(cu - half), int(cu + half) + 1):
            row = (v + 24) // 4
            seam = (v + 24) % 4 == 3 or (u + row % 2 * 4) % 8 == 7
            a = (u + .5 - cu) / 22
            b.dot(u, v, RUST, 1.4 if seam else 3.7 - a * 1.5 - max(0, v + 4) * .05 + (noise((u + row % 2 * 4) // 8, row, 78) - .5) * 1.4)
    for v in range(-3, 14):
        for u in range(int(cu - 9), int(cu + 9)):
            if v >= 4 or hypot(u + .5 - cu, v - 4) < 8.6:
                b.dot(u, v, CLAY, .2)
        for side in (-10, 9):
            if v >= 4:
                b.dot(cu + side, v, LIME, 8)
    for row in range(3):                                                  # mouth to mouth, in stacks
        for n in range(5):
            b.oval(cu - 6 + n * 3.2, 12 - row * 3.6, 1.7, 1.6, CLAY, 4.4 - row * .8, 1.4)


def wheel(b):
    b.shade(3, 13, 15, 16, .35)
    b.box(6, 8, 10, 13, LIME, 5)
    b.oval(8, 13, 5.6, 2.2, LIME, 6, 1.4)
    b.oval(8, 7.4, 7, 3.8, LIME, 5, 1.4)
    b.oval(8, 6.4, 6.8, 3.6, LIME, 8, 1.4)
    b.oval(8, 4, 3.2, 2.8, CLAY, 4.4, 1.6)
    b.dot(7, 4, CLAY, 1.6)
    b.dot(9, 4, CLAY, 1.6)


def claybin(b):
    """A stone trough, half of it clay, and a row of smoothing stones along the edge."""
    b.block(1, 0, 25, 31, 15, LIME, 8, .8)
    for v in range(3, 22):
        for u in range(4, 12):
            b.dot(u, v, CLAY, 1 if v == 3 or u == 4 else 3.4 + (smooth(u, v, 4, 79) - .5) * 2.4)
    for n in range(3):
        b.oval(13, 5 + n * 6, 1.5, 1.9, BLUE, 4.4, 1.4)


def drying(b):
    """A plank of pots put out to dry."""
    b.block(1, 6, 11, 15, b.w - 1, WOOD, 3.6, 1.2, legs=3)
    for n, (r, tall) in enumerate(((2.8, 8), (3.2, 6), (2.6, 9), (3.2, 6))):
        b.jar(6 + n * 6.7, 10, r, tall, CLAY, 4.2)


def mugs(b):
    """Two long shelves on the wall behind the counter."""
    for foot in (13, 24):
        b.box(2, foot - TILE, b.w - 2, foot + 2 - TILE, WOOD, 4, .8)
        b.shade(3, foot + 2 - TILE, b.w - 2, foot + 4 - TILE, .35)
        for n in range(9):
            if noise(n, foot, 80) > .22:
                if (n + foot) % 4 == 0:
                    b.jar(6 + n * 6.4, foot - TILE, 2.6, 8, BLUE if n % 3 else CLAY, 4.4)
                else:
                    b.mug(4 + n * 6.4, foot - TILE)


def counter(b):
    """Stone, with a dip worn in it, and the till at one end."""
    b.block(0, 0, 8, 16, b.w, LIME, 9.6, .8)
    b.box(0, 9, b.w, 16, LIME, 5.4, .8)
    for u in range(3, b.w - 8, 15):
        b.box(u, 10, u + 12, 14, LIME, 4)
    b.box(0, 8, b.w, 9, LIME, 2)
    b.oval(b.w - 14, 4, 7, 2.2, LIME, 8, .8)
    b.box(5, -1, 15, 5, WOOD, 4.4, .8)
    b.box(5, 5, 15, 8, WOOD, 2.6)
    b.dot(10, 6, BRASS, 5)
    b.mug(24, 5)
    b.mug(31, 6)


def tally(b):
    """The ferries' board: a name to a line, and a peg for each."""
    b.box(2, -11, b.w - 2, 12, WOOD, 2.6, 1)
    for u0, v0, u1, v1 in ((2, -11, b.w - 2, -9), (2, 10, b.w - 2, 12)):
        b.box(u0, v0, u1, v1, WOOD, 4.6, .6)
    for n in range(4):
        v = -6 + n * 4
        for u in range(5, 19 - n % 2 * 3):
            if noise(u, n, 81) > .24:
                b.dot(u, v, WOOL, 4.8)
        b.dot(25, v, BRASS, 3)
        if n == 3:                                                        # Ask Me Later, in
            b.box(23, v, 27, v + 4, BRASS, 5)


def casks(b):
    for top in (0, 14):
        b.shade(2, top + 14, 15, top + 17, .3)
        for v in range(top, top + 16):
            half = 5.6 + 1.2 * sin((v - top) / 15 * pi)
            for u in range(int(8 - half), int(8 + half) + 1):
                hoop = v - top in (6, 12)
                b.dot(u, v, BRASS if hoop else WOOD, (3 if hoop else 3.8) - (u - 8) * .24 - (u % 4 == 0) * .9)
        b.oval(8, top + 2.6, 5.4, 2.6, WOOD, 4.8, .8)


def nets(b):
    """A net along the wall from three hooks, sagging between them, its floats at the bottom."""
    w = b.w
    sag = lambda u: 5 * sin((u % (w / 2)) / (w / 2) * pi)
    for u in range(3, w - 3):
        top = round(-26 + TILE + sag(u) * .8)
        low = round(-7 + TILE + sag(u + 6) * .8)
        b.shade(u, top, u + 1, low, .42)
        for v in range(top, low):
            if v == top or (u + v) % 6 == 0 or (u - v) % 6 == 0:
                b.dot(u, v, WOOL, 4.8 if v > top else 6)
        if u % 7 == 4:
            b.oval(u, low, 1.8, 1.8, CLAY, 4.6, 1.4)
    for u in (3, w // 2, w - 4):
        b.dot(u, -27 + TILE, BRASS, 4)
        b.dot(u, -26 + TILE, BRASS, 3)


def boat(b):
    """A river boat on two trestles, bow to the right, its near side half planked in new wood."""
    b.shade(5, 24, b.w - 3, 31, .35)
    for u in (9, 32):
        b.box(u, 18, u + 3, 30, WOOD, 2.4, .6, along=False)
        b.box(u - 2, 28, u + 5, 30, WOOD, 3)
    half = lambda u: (9.4 * min(1, .74 + u * .02) * (1 - max(0, (u - 15) / 32) ** 1.7)) if 1 < u < 47 else 0
    for u in range(2, 47):
        k = half(u)
        for v in range(int(11 - k), int(11 + k) + 7):
            deep = v - (11 + k)
            if deep > 0:                                                  # the side
                new = 12 < u < 27 and deep > 2.4
                b.dot(u, v, WOOD, (5.4 if new else 3) - deep * .24 - (int(deep) % 3 == 2) * 1.2 - (new and u == 26) * 1.6)
            elif min(v - (11 - k), -deep) < 1.6 or u < 4:                 # the gunwale
                b.dot(u, v, WOOD, 5.2 if v < 11 else 4.6)
            else:
                b.dot(u, v, WOOD, 1.3 + (u % 7 == 0) * 1.5)
    for u in (12, 24):                                                    # two thwarts, and the locker under the bow
        b.box(u, 11 - half(u) + 2, u + 4, 11 + half(u) - 1, WOOD, 4.2)
    for u in range(35, 44):
        for v in range(int(11 - half(u) + 1), int(11 + half(u))):
            b.dot(u, v, WOOD, 4 - (u == 35) * 2)
    b.dot(37, 11, BRASS, 5)


def rope(b):
    b.shade(3, 11, 15, 15, .3)
    for ring in range(3):
        for a in range(60):
            t = a / 60 * 2 * pi
            for r in (0, 1):
                b.dot(8 + cos(t) * (6 - ring * 1.7 - r * .5), 9 - ring * 1.5 + sin(t) * (3.8 - ring - r * .4), WOOL, 4 - sin(t) * .8 - (a % 4 == 0) * 1.6)


def floats(b):
    b.block(1, 3, 9, 15, 15, WOOD, 3, 1)
    b.box(3, 4, 13, 8, WOOD, .8)
    for cu, cv in ((5, 5), (9, 4.4), (12, 6), (7, 7)):
        b.oval(cu, cv, 2.1, 1.9, CLAY, 4.8, 1.6)
    for u in range(2, 14, 4):
        b.dot(u, 12, WOOD, .8)


def furnace(b):
    """The glass furnace: a low stone oven with a pot set in its top, and the ladle where it stuck."""
    cu = b.w / 2
    b.shade(3, 13, b.w - 1, 16, .35)
    b.box(cu - 6, -31, cu + 6, -13, LIME, 5.6, 1.2)
    for v in range(-15, 15):
        half = 21 if v > -4 else 21 * (1 - ((-4 - v) / 14) ** 2) ** .5
        for u in range(int(cu - half), int(cu + half) + 1):
            row = (v + 16) // 5
            seam = (v + 16) % 5 == 4 or (u + row % 2 * 5) % 10 == 9
            b.dot(u, v, LIME, 3.4 if seam else 7.6 - (u - cu) * .06 + (noise((u + row % 2 * 5) // 10, row, 82) - .5) * 1.6)
    for v in range(3, 13):
        for u in range(int(cu - 6), int(cu + 6)):
            if v > 7 or hypot(u + .5 - cu, v - 8) < 5.8:
                b.dot(u, v, LIME, .8)
    b.oval(cu, -6, 9, 4.6, LIME, 9, 1)
    b.oval(cu, -6, 7.2, 3.4, BLUE, 4.6, 2.4)
    for n in range(12):                                                   # the ladle
        b.dot(cu + 2 + n * .5, -6 - n, BRASS, 4)
        b.dot(cu + 3 + n * .5, -6 - n, BRASS, 2)


def tools(b):
    """The lampwrights' tools, each on its own nail, and some lamps on hooks."""
    b.box(2, -10, b.w - 2, -7, WOOD, 4, .8)
    for n in range(9):
        cu, long = 6 + n * 6.6, 9 + n * 5 % 8
        if n % 3 == 2:
            for v in range(-7, 0):
                b.dot(cu, v, BRASS, 2)
            b.little_lamp(int(cu), 6)
            continue
        for v in range(-7, long - 7):
            b.dot(cu, v, WOOD if v < long - 12 else LIME[3:10], 4)
            b.dot(cu + 1, v, WOOD if v < long - 12 else LIME[3:10], 2)
        for u in range(-1, 3):
            b.dot(cu + u, long - 7, LIME, 8 - (n % 2) * 2)


def cagebench(b):
    """A workbench, and on it the ribs of a great lamp's cage lying on their side."""
    b.block(1, 2, 11, 15, b.w - 1, WOOD, 3.8, 1.2, legs=3)
    for v in range(1, 10):
        for u in range(9, 38):
            a = (u - 23) / 14.5
            half = 4.6 * max(0, 1 - a * a) ** .5
            if abs(abs(v - 5.4) - half) < .8 or abs(v - 5.4) < .5 and abs(a) < 1 or (u - 9) % 14 == 0 and abs(v - 5.4) < half:
                b.dot(u, v, BRASS, 4.4 - (v - 5) * .3)
    b.mug(41, 8)


def glassbench(b):
    b.block(1, 2, 11, 15, b.w - 1, WOOD, 3.8, 1.2, legs=3)
    for n in range(4):
        b.oval(6 + n * 6, 5 + n % 2, 2.3, 2.6, BLUE, 4.8, 2.4)
    for n in range(4):
        b.dot(31 + n * 3, 5, BRASS, 5)
        b.dot(31 + n * 3, 6, BRASS, 3)
        b.dot(32 + n * 3, 7, BRASS, 3)
    b.box(18, 12, 30, 14, WOOD, 4.2)
    b.dot(24, 13, BRASS, 5)


# --- out in the streets ----------------------------------------------------------------------------------------------
def bench(b):
    """A stone bench, low, its edge worn round."""
    b.block(1, 3, 9, 14, b.w - 1, LIME, 8.6, .9)
    for u in range(5, b.w - 5):
        b.dot(u, 11, LIME, 4)
        b.dot(u, 12, LIME, 3.4)
        b.dot(u, 13, LIME, 2.4)


def crates(b):
    """Two crates roped shut, one with a sack on it."""
    for u0, top, wide in ((1, 1, 14), (17, 3, 13)):
        b.block(u0, top, top + 6, 15, u0 + wide, WOOD, 4, 1)
        for u in (u0 + 3, u0 + wide - 4):
            for v in range(top, 15):
                b.dot(u, v, WOOL, 3.4)
        for v in range(top + 7, 14, 3):
            for u in range(u0 + 1, u0 + wide - 1):
                b.dot(u, v, WOOD, 1)
    b.oval(23, 3, 4.6, 3.4, WOOL, 4, 1.6)
    b.dot(23, -1, WOOL, 4)
    b.dot(24, 0, RUST, 4)


def handcart(b):
    """Two wheels and a pair of shafts, loaded with bundles, and a chair tied on the back."""
    b.shade(2, 13, 31, 16, .35)
    b.box(20, 8, 31, 10, WOOD, 4.4, .6)                                   # the shafts
    b.box(20, 11, 31, 12, WOOD, 3)
    b.box(2, 6, 22, 12, WOOD, 3.2, 1)
    for cu, cv, ru, rv, ramp in ((7, 3, 5, 4, BLUE), (15, 2.4, 5.4, 4.4, RUST), (11, .4, 4.6, 3.2, WOOL), (18, 4.4, 3.6, 3, WOOL)):
        b.oval(cu, cv, ru, rv, ramp, 4, 2)
        for v in range(int(cv - rv) + 1, int(cv + rv)):
            b.dot(cu, v, WOOL, 2.4)
    for v in range(-3, 7):                                                # the chair, upside down
        b.dot(3, v, WOOD, 5)
        b.dot(7, v, WOOD, 4)
    for u in range(3, 8):
        b.dot(u, 1, WOOD, 5)
    for a in range(48):
        t = a / 48 * 2 * pi
        b.dot(11 + cos(t) * 4.6, 11 + sin(t) * 4.4, WOOD, 4.8)
        b.dot(11 + cos(t) * 3.8, 11 + sin(t) * 3.6, WOOD, 2)
    for k in range(-3, 4):
        b.dot(11 + k, 11, WOOD, 4)
        b.dot(11, 11 + k, WOOD, 4)
    b.dot(11, 11, BRASS, 5)


def hull(b):
    """A boat turned over on the quay, half of it tarred, and the pot beside it."""
    for u in range(47):
        a = abs(u + .5 - 23.5) / 23.5
        half = 11.5 * (1 - a ** 2.1)
        b.shade(u, 13 + half * .8, u + 1, 16 + half * .8, .4)
        for v in range(int(12 - half * .8), int(13 + half * .8) + 1):
            across = (v + .5 - 12.5) / max(.6, half * .8)                 # -1 at the far gunwale, 1 at the near one
            seam = (across * 3.5 + 8.75) % 1 < .24
            tarred = u > 28 + 2 * sin(v * .9)
            tone = (3.6 if tarred else 4.6) - across * 1.3 - seam * 1.4
            if abs(across) < .13:                                         # the keel
                tone = 4.6 if tarred else 6
            b.dot(u, v, LIME[:7] if tarred else WOOD, tone)
    b.shade(2, 27, 12, 30, .4)
    b.box(3, 22, 10, 29, LIME[1:8], 3.6, .8)                              # the pot, and the brush in it
    b.box(3, 22, 10, 24, LIME, 1)
    for n in range(7):
        b.dot(7 + n // 2, 23 - n, WOOD, 5)


def storeshelf(b):
    """What the keepers put by: jars of oil, coils of rope, hanks of wick, lamp glasses."""
    for n, foot in enumerate(case(b, -22, 3)):
        for k in range(4):
            cu, kind = 6 + k * 6.7, (n * 3 + k) % 4
            if kind == 0:
                b.jar(cu, foot, 2.8, 8, CLAY, 4.4)
            elif kind == 1:
                b.oval(cu, foot - 2.4, 3, 2.4, WOOL, 4, 1.6)
                b.dot(cu, foot - 3, WOOD, 1)
            elif kind == 2:
                b.little_lamp(int(cu), foot, True)
            else:
                b.box(cu - 2, foot - 6, cu + 3, foot, BLUE, 3.6, .8)


# --- hung on the wall ------------------------------------------------------------------------------------------------
def gauge(b):
    """A tall slab let into the wall, with the river's height cut in it every night: a crowd of marks low down, and
    one by itself."""
    b.box(1, -14, 15, 14, LIME, 9.2)
    b.box(2, -12, 14, 13, LIME[:8], 3.4, .8)
    for v in range(-10, 13, 4):                                           # its scale, down one side
        b.dot(3, v, WOOL, 4)
        b.dot(4, v, WOOL, 4)
    for n in range(6):
        for u in range(6, 13 - n * 5 % 3):
            b.dot(u, 11 - n, WOOL if n % 2 else BLUE, 4.6 if n % 2 else 3)
    for u in range(6, 13):
        b.color(u, -9, T.RED[4])
        b.color(u, -8, T.RED[2])


def slate(b):
    """The school's wall: a glyph for each word of the lesson, and under them the class's copies."""
    b.box(0, -13, b.w, 12, WOOD, 3.8, .8)
    for v in range(-11, 10):
        for u in range(2, b.w - 2):
            b.dot(u, v, LIME[:5], 2 + (smooth(u, v, 7, 83) - .5) * 1.4)
    for middle, word in ((14, "shala"), (33, "dorma")):
        for u, v in PLW.carve_mask(word, .085, (middle - 30 * .085, 0), (b.w, 2 * TILE)):
            b.dot(u, v - 10, WOOL, 5.6)
    for n in range(12):
        row, column = divmod(n, 4)
        for u in range(9 if n < 11 else 4):
            if u not in (4, 5) and noise(u, n % 3, 84) > .25:
                b.dot(4 + column * 11 + u, 3 + row * 2, WOOL, 3.8)
    b.box(0, 10, b.w, 12, WOOD, 4.8, .6)
    b.box(8, 9, 12, 10, WOOL, 5.4)                                         # the chalk


def wicks(b):
    """Two long poles for reaching a great lamp, and a hank of wick."""
    for u, top in ((5, -13), (10, -15)):
        b.box(u, top, u + 2, 14, WOOD, 4.4, .6, along=False)
        b.dot(u, top - 1, BRASS, 4)
        b.dot(u + 1, top - 1, BRASS, 5)
        b.dot(u + 2, top, BRASS, 4)
    b.box(3, -2, 14, 0, WOOD, 3.2)
    for v in range(0, 7):
        b.dot(8, v, WOOL, 4.6 - v % 2)


# --- the rooms themselves -----------------------------------------------------------------------------------------------
def walls(s, lm, key, room):
    """Plaster over the stone, with a painted line round the top of it. The river has had most of the market's."""
    x0, y0 = M.corner(key)
    foot, wide = y0 * TILE, room.size[0] * TILE
    wet = M.HEIGHTS[y0][x0] < M.AVENUE
    b = Brush(s, lm, x0, y0, room.size[0], 0, wet)
    for rise in range(4, FACE_H - 5):
        for u in range(wide):
            x, y = b.x + u, foot - 1 - rise
            gone = smooth(x, y, 9, 85) + (smooth(x, y, 4, 86) - .5) * .5
            if gone > (.62 if wet else .92):                                 # fallen away to the stone
                b.shade(u, -1 - rise, u + 1, -rise, .34)
                continue
            lip = gone > (.57 if wet else .89)
            tone = 4.2 + (smooth(x, y, 11, 87) - .5) * 1.1 - (rise < 7) * .8 - (min(u, wide - 1 - u) < 2) * 1.2 + lip * 1.4
            if rise in (FACE_H - 9, FACE_H - 8) and not lip:
                b.dot(u, -1 - rise, BLUE, 3.4 if rise % 2 else 2.4)
            else:
                b.dot(u, -1 - rise, PLASTER, tone)
        for u in range(0, wide) if rise == 4 else ():
            b.dot(u, -1 - rise, LIME, 9)


def threshold_stone(s, lm, tile):
    """The way out: a worn sill, and beyond it the street's own blue light, coming in."""
    x0, y0 = tile[0] * TILE, tile[1] * TILE
    for v in range(TILE):
        for u in range(TILE):
            x, y = x0 + u, y0 + v
            tone = 8.6 + (smooth(x, y, 5, 88) - .5) * .8 - (v == 5) * 3 - (u in (0, 15)) * 1.6 if v < 6 else 7.4
            color = mix(T.lit(tone, x, y, lm), GLOW[3], .2 + .3 * v / TILE)
            s.set_at((x, y), color if v < 6 else mix(color, VOID, (v - 6) / 10))


def furnish(s, lm):
    """Everything indoors, over floors and walls that are already painted; and what was left out in the streets."""
    for name, x, y, wide, deep in M.DRESSING:
        globals()[name](Brush(s, lm, x, y, wide, deep, M.HEIGHTS[y][x] < M.AVENUE))
    for key, room in R.ROOMS.items():
        x0, y0 = M.corner(key)
        wet = M.HEIGHTS[y0][x0] < M.AVENUE
        walls(s, lm, key, room)
        threshold_stone(s, lm, M.ROOM_DOOR[key])
        for name, x, y, wide, deep in sorted(room.pieces, key=lambda piece: (piece[0] not in R.FLAT, piece[2])):
            globals()[name](Brush(s, lm, x0 + x, y0 + y, wide, deep, wet))
