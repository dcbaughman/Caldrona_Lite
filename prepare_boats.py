"""Draw the river's boats into assets/towpath/.

    python prepare_boats.py

    boat-row.png      an open rowing boat, two thwarts, brass oarlocks and a coil of rope
    boat-net.png      a fishing boat, her net hung to dry between two posts and a geared winch to haul it
    boat-launch.png   a steam launch: brass boiler, copper funnel, side wheels, a brass drake at her prow
    boat-barge.png    the grain barge above the lock: stern wheel, two funnels, sacks and crates down her deck
    dreg-boat.png     the Dregs' boat: blackened planks, an iron ram, a red crystal over it, a tarp roped over
                      her freight and red light under its hem
    boat-glow.png     the red light that throws on the water
    pole-<n>.png      a pole in her crew's hands, three places in its stroke
    wake-<n>.png      the water she leaves behind her, three frames
sunk_boat() is the freight flatboat between the jetties; prepare_towpath.py paints her into the water.

Every boat is seen the same way, from the bank and a little above: down into her deck, and at the side
of her hull below the near rail. hull() draws that; what she carries is set on the deck afterwards. They
are drawn to the crew's size, a person being about fifteen pixels tall and ten across, with a dark line
right round them so they stand clear of the water. All point upriver, to the right, lit from the top left.
"""
from functools import wraps
from math import atan2, hypot, pi, sin
from pathlib import Path

import pygame

import prepare_town_tiles as T

OUT = Path(__file__).resolve().parent / "assets" / "towpath"
INK = (20, 14, 18)
# Dark to light.
OAK = ((44, 24, 22), (70, 38, 30), (100, 58, 40), (132, 80, 52), (162, 104, 66), (192, 134, 86), (218, 168, 116))
GREY = ((44, 36, 36), (70, 58, 54), (98, 84, 76), (128, 112, 98), (158, 142, 124), (186, 172, 152), (212, 200, 180))
PINE = ((52, 34, 24), (82, 54, 36), (116, 80, 50), (148, 108, 68), (178, 138, 90), (206, 170, 118), (230, 202, 152))
TAR = ((20, 16, 18), (34, 26, 26), (52, 40, 36), (74, 56, 46), (98, 76, 60), (124, 98, 76), (150, 122, 94))
GREEN = ((28, 48, 36), (42, 72, 50), (62, 100, 66), (90, 132, 84))
RED = ((74, 26, 26), (112, 40, 34), (150, 62, 46), (186, 92, 64))
IRON = ((30, 30, 36), (54, 56, 64), (86, 90, 98), (124, 128, 134), (168, 172, 174))
ROPE = ((92, 68, 42), (138, 108, 68), (184, 152, 102), (216, 190, 142))
NET = ((60, 62, 58), (92, 94, 86), (130, 130, 116), (168, 166, 146))
SACK = ((110, 90, 64), (150, 128, 92), (190, 168, 126), (220, 202, 164))
TARP = ((26, 40, 30), (38, 58, 40), (54, 78, 50), (74, 100, 62), (98, 124, 78))
DUSK = (42, 40, 44)                         # what a shadow is out here
WET = (150, 200, 216)                       # the light water that laps along a hull
BRASS = ((46, 28, 20), (88, 56, 28), (136, 92, 38), (186, 136, 56), (226, 184, 90), (252, 232, 160))
COPPER = ((44, 22, 22), (86, 42, 32), (134, 68, 44), (180, 100, 62), (218, 144, 92), (248, 200, 150))
VERDIGRIS = ((22, 50, 50), (36, 82, 78), (62, 122, 112), (100, 162, 146), (150, 202, 182))
GLASS = ((14, 62, 78), (26, 122, 138), (74, 200, 202), (172, 244, 236), (240, 255, 250))       # a lit crystal
# The four woods a board can be, dark to light, and what the damp does to all of them.
HONEY = ((44, 27, 21), (74, 47, 32), (106, 71, 45), (138, 97, 61), (169, 125, 80), (200, 157, 105), (226, 190, 138))
UMBER = ((34, 22, 22), (58, 38, 32), (84, 56, 44), (110, 76, 56), (138, 98, 72), (166, 124, 92), (194, 154, 118))
RUSSET = ((42, 23, 21), (71, 40, 30), (102, 59, 42), (133, 80, 54), (163, 104, 70), (192, 134, 93), (218, 168, 122))
DRIFT = ((40, 38, 40), (66, 62, 62), (94, 88, 84), (122, 114, 106), (150, 141, 129), (178, 168, 152), (206, 196, 178))
DAMP = ((16, 28, 28), (28, 44, 38), (42, 62, 48), (60, 82, 58), (82, 104, 70), (108, 128, 88), (136, 152, 110))
SEAM = (58, 41, 34)                         # the gap between two boards: a shadow in the wood, not a line of ink

noise, ramp, mix, put, surface = T.noise, T.ramp, T.mix, T.put, T.surface


def smooth(x, y, size, seed):
    """noise() with its corners rounded off: slow changes over `size` px."""
    x, y = x / size, y / size
    i, j = int(x // 1), int(y // 1)
    u, v = x - i, y - j
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    a, b, c, d = noise(i, j, seed), noise(i + 1, j, seed), noise(i, j + 1, seed), noise(i + 1, j + 1, seed)
    return (a + (b - a) * u) * (1 - v) + (c + (d - c) * u) * v


def shade(palette, tone):
    """A colour between two steps of a ramp."""
    tone = max(0.0, min(len(palette) - 1.001, tone))
    return mix(palette[int(tone)], palette[int(tone) + 1], tone % 1)


def dusty(colour):
    """A colour with the road's dust on it: a little less of its own hue, and its brightest lights held down."""
    light = colour[0] * .3 + colour[1] * .59 + colour[2] * .11
    dust = tuple(min(255, int(light * k)) for k in (1.05, .98, .84))
    return tuple(int(v * (.93 if light > 165 else 1)) for v in mix(colour, dust, .24))


def settled(draw):
    """Seat a drawn thing in the country round it. Ink is only how it is drawn: here each dark line takes the colour of what
    it runs round, a few steps down, softer on the lit side, the way the old city's stones are edged; and the paint is
    knocked back toward the road's dust. Lit crystal is left alone."""
    @wraps(draw)
    def seated(*args):
        s = draw(*args)
        w, h = s.get_size()
        px = [[tuple(s.get_at((x, y))) for x in range(w)] for y in range(h)]
        dim = [[c[3] == 255 and c[0] * .3 + c[1] * .59 + c[2] * .11 < 34 for c in row] for row in px]
        for y in range(h):
            for x in range(w):
                c = px[y][x]
                if c[3] != 255:
                    continue
                if dim[y][x]:
                    for reach in (1, 2):
                        near = [px[v][u] for v in range(max(0, y - reach), min(h, y + reach + 1)) for u in range(max(0, x - reach), min(w, x + reach + 1))
                                if px[v][u][3] == 255 and not dim[v][u]]
                        if near:
                            break
                    if not near:
                        s.set_at((x, y), mix(c[:3], DUSK, .35))
                        continue
                    open_ = lambda u, v: not (0 <= u < w and 0 <= v < h) or px[v][u][3] < 255
                    lit = open_(x - 1, y) or open_(x, y - 1)
                    step = .56 if lit else .4 if open_(x + 1, y) or open_(x, y + 1) else .5
                    s.set_at((x, y), mix(tuple(int(sum(p[i] for p in near) / len(near) * step) for i in range(3)), DUSK, .22))
                elif c[2] <= c[0] + 12:
                    s.set_at((x, y), dusty(c[:3]))
        return s
    return seated


def board(x, y, along, across, wide, name, seed=0, wood=(HONEY, UMBER, RUSSET), damp=0.0, worn=0.0, tone=3.4):
    """One pixel of one board. x, y say where it is, so colour drifts from board to board the way it does
    over the fields' ground; along and across say where on the board, whose grain, edges and knots are its own.

    name   which board it is        damp   0 dry, 1 dark and green with the river     worn   0 to 1, silvered by sun and boots
    """
    if across >= wide:
        return SEAM
    own = noise(name, 3, seed)
    first, second = wood[int(own * 97) % len(wood)], wood[int(own * 31 + 1) % len(wood)]
    patch = smooth(x, y, 22, seed + 1) + (noise(x // 2, y // 2, seed + 2) - .5) * .34       # soft patches, broken into small steps
    tone += (noise(name, 5, seed) - .5) * 1.0 + (smooth(x, y, 13, seed + 3) - .5) * .9
    streak = noise((along + int(own * 40)) // 7, across, seed + name * 3)
    tone += -.75 if streak > .8 else .35 if streak < .16 else 0                                  # the grain
    if across == 0:
        tone += .95                                                                              # its lit edge
    elif across == wide - 1:
        tone -= .8
    if wide > 3:                                                                                 # a knot
        slot = (along + int(own * 60)) // 17
        if noise(slot, name, seed + 6) > .86:
            du, dv = (along + int(own * 60)) % 17 - 8, across - wide // 2
            if abs(du) <= 1 and dv == 0:
                tone -= 2.0
            elif abs(du) <= 2 and abs(dv) <= 1:
                tone -= .7
    colour = mix(shade(first, tone), shade(second, tone), max(0.0, min(1.0, patch * 1.5 - .25)))
    silver = worn + (smooth(x, y, 17, seed + 7) - .5) * .7 + (noise(x // 2, y, seed + 8) - .5) * .3
    if silver > .3:
        colour = mix(colour, shade(DRIFT, tone + .3), min(.8, (silver - .3) * 1.5))
    wet = damp + (smooth(x, y, 9, seed + 9) - .5) * .5 * (damp > 0) + (noise(x // 2, y // 2, seed + 10) - .5) * .3 * (damp > 0)
    if wet > .25:
        colour = mix(colour, shade(DAMP, tone - .6), min(.8, (wet - .25) * 1.2))
    return colour


def cuts(length, widths, seed):
    """Where the boards of a floor lie: for each px of it, (which board, how far across it, how wide it is)."""
    out, name = [], 0
    while len(out) < length:
        wide = widths[int(noise(name, 0, seed) * len(widths))]
        out += [(name, k, wide - 1) for k in range(wide)]                                        # the last px is the gap
        name += 1
    return out[:length]


def picture(s, x0, y0, rows, inks):
    for y, row in enumerate(rows):
        for x, letter in enumerate(row):
            if letter in inks:
                put(s, x0 + x, y0 + y, inks[letter])


def box(s, x0, y0, x1, y1, colour, edge=INK):
    """A filled block with a line round it."""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            rim = x in (x0, x1) or y in (y0, y1)
            put(s, x, y, edge if rim else colour(x, y) if callable(colour) else colour)


def stroke(s, x0, y0, x1, y1, colour, thick=1, edge=INK):
    """A pole or a rope: a line of one colour, dark on either side if it is a solid thing."""
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    spots = [(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n)) for i in range(n + 1)]
    steep = abs(y1 - y0) >= abs(x1 - x0)
    body = [(x + d, y) if steep else (x, y + d) for x, y in spots for d in range(thick)]
    if edge:
        for x, y in body:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if (x + dx, y + dy) not in body:
                    put(s, x + dx, y + dy, edge)
    for k, (x, y) in enumerate(body):
        put(s, x, y, colour[k % thick] if isinstance(colour[0], tuple) else colour)


class Hull:
    """A boat's hull on its own picture, and where her deck lies.

    long   how far she reaches from stern to stem      deep   half the depth of deck that shows
    side   how much of her side stands out of the water   room   px left above her for what she carries
    """

    def __init__(self, long, deep, side, room, wood=(HONEY, UMBER, RUSSET), rail=HONEY, floor=(HONEY, UMBER, RUSSET), open_=False,
                 stripe=None, seed=0, sheath=COPPER, aged=VERDIGRIS, aft=0, fore=0):
        self.long, self.deep, self.side, self.room = long, deep, side, room
        self.left, self.lift, self.sheath, self.aged = 5 + aft, 6, sheath, aged
        self.mid = room + self.lift + deep
        self.s = surface(long + 10 + aft + fore, self.mid + deep + side + 5)
        self.wood, self.seed = wood, seed
        self._water()
        for i in range(long):
            self._slice(i, wood, rail, floor, open_, stripe)
        for i in (0, long - 1):                                    # her two ends
            far, near, foot = self.lines(i)
            for y in range(round(far), round(foot) + 1):
                put(self.s, self.left + i, y, INK)

    def lines(self, i):
        """The far rail, the near rail and the waterline under one slice of her, in px down the picture."""
        t = (i + .5) / self.long
        half = 1.0
        if t < .14:
            half = .58 + .42 * sin(pi / 2 * t / .14)
        elif t > .56:
            half = max(0.0, 1 - ((t - .56) / .44) ** 2.4)
        rise = self.lift * max(0.0, (t - .45) / .55) ** 2 + 2.2 * max(0.0, (.24 - t) / .24) ** 1.5
        mid = self.mid - rise
        far, near = mid - self.deep * half, mid + self.deep * half
        foot = near + self.side * (1 - .72 * max(0.0, (t - .74) / .26) ** 1.7) * min(1.0, .72 + t / .1 * .28)
        return far, near, min(foot, self.mid + self.deep + self.side)

    def _water(self):
        """The light water along her, seen through at its edge."""
        for i in range(-4, self.long + 2):
            _, _, foot = self.lines(max(0, min(self.long - 1, i)))
            low = self.mid + self.deep + self.side
            if foot < low - self.side * .62:
                continue
            ends = min(i + 4, self.long + 1 - i)
            for k in range(1, 4 if ends > 3 else 3):
                put(self.s, self.left + i, round(min(foot, low)) + k, WET + ((150, 96, 44)[k - 1],))

    def _slice(self, i, wood, rail, floor, open_, stripe):
        x, seed = self.left + i, self.seed
        far, near, foot = (round(v) for v in self.lines(i))
        flat = i / self.long
        for y in range(far, foot + 1):
            if y == far or y == foot:
                colour = INK
            elif y <= far + 1 and near - far > 4:
                colour = board(x, y, i, 0, 9, 40 + i // 21, seed, (rail,), tone=4.2) if i % 21 else SEAM       # the far rail, in the light
            elif y < near - 2:
                down = y - far
                if down <= 3:
                    colour = shade(wood[0], .9 if open_ else 1.6)                    # the inside of her far side
                    if i % 12 in (5, 6):
                        colour = shade(wood[0], 2.8 if i % 12 == 5 else .4)          # a rib
                else:
                    row, across = divmod(y - self.mid + 40, 4)
                    if (i + row * 9) % 27 == 0:
                        colour = SEAM
                    else:
                        colour = board(x, y, i, across, 3, row * 31 + (i + row * 9) // 27, seed, floor, worn=.2, damp=.16 if open_ else 0,
                                       tone=3.3 - (.5 if open_ else 0) - max(0, (.12 - flat) * 8) - (y > near - 5) * .7 - (down == 4) * .6)
            elif y < near:
                colour = board(x, y, i, 0 if y == near - 2 else 3, 9, 60 + i // 23, seed, (rail,), tone=4.3) if i % 23 else SEAM   # the near rail
            elif y == near:
                colour = INK if near - far > 4 else shade(rail, 5)
            else:                                                                    # her side, strake under strake
                down = y - near - 1
                strake, across = divmod(down, 4)
                low = foot - y
                if (i + strake * 13) % 31 == 0:
                    colour = SEAM
                else:
                    colour = board(x, y, i, across, 3, 200 + strake * 17 + (i + strake * 13) // 31, seed, wood, damp=max(0.0, .5 - low * .09),
                                   tone=3.3 - strake * .5 - 1.0 * max(0.0, flat - .8) / .2)
                if stripe and strake == 0 and across < 3:
                    colour = mix(ramp(stripe, 2.9 - down * .7), colour, .25 + .35 * (noise(i // 2, down, seed) > .72))   # painted, and wearing off
                if self.sheath and 1 <= low <= 3:                                    # sheathed below in metal, and how it has aged
                    plate = i % 9
                    tone = 2.6 - (3 - low) * .5 - max(0.0, flat - .8) * 4
                    colour = mix(shade(self.sheath, tone + (plate == 1) * .9), shade(self.aged, tone), min(.9, smooth(x, y, 9, seed + 12) * 1.3))
                    if plate == 0:
                        colour = shade(self.sheath, .5)
                if low <= 1:
                    colour = mix(colour, (30, 54, 66), .45)                          # wet at the waterline
            put(self.s, x, y, colour)

    def deck(self, x):
        """How far down the picture the middle of the deck lies this far along her."""
        far, near, _ = self.lines(x - self.left)
        return round((far + near) / 2)

    def thwart(self, x, wide=4):
        """A plank seat across her."""
        for i in range(wide):
            far, near, _ = self.lines(x - self.left + i)
            for y in range(round(far) + 2, round(near) - 1):
                edge = i in (0, wide - 1)
                put(self.s, x + i, y, INK if edge and i else board(x + i, y, y, i, 9, x, 5, worn=.3, tone=4.0 - .3 * i))

    def paint(self):
        return self.s


# --- what a boat carries ---------------------------------------------------------------------------------
def shadow(s, x0, x1, y):
    """The shade under something stood on the deck."""
    for x in range(x0, x1 + 1):
        for k in (0, 1):
            if T.solid(s, x, y + k):
                put(s, x, y + k, mix(s.get_at((x, y + k))[:3], INK, .5 - .2 * k))


def cask(s, cx, foot, mark=None):
    """A barrel to the hip, on end, hooped in brass."""
    shadow(s, cx - 3, cx + 5, foot + 1)
    rows = ("..iiiii..", ".iWWWWWi.", "iWWWWWWWi", "iiiiiiiii", "ibbbbbbbi", "iwwwwwwwi", "iwwwwwwwi", "iwwwwwwwi", "ibbbbbbbi", ".iwwwwwi.", "..iiiii..")
    for v, row in enumerate(rows):
        for u, letter in enumerate(row):
            x, y = cx - 4 + u, foot - 10 + v
            if letter == "i":
                put(s, x, y, INK if v != 3 or u in (0, 8) else shade(UMBER, 1))
            elif letter == "b":
                put(s, x, y, rounded(BRASS, u - 1, 7, 4.6))
            elif letter == "W":
                put(s, x, y, shade(HONEY, 4.6 - (u % 3 == 0) * 1.4 - v * .2))
            elif letter == "w":
                stave = u // 2
                put(s, x, y, mix(rounded(RUSSET, u - 1, 7, 4.5 - (u % 2 == 0) * .5), rounded(UMBER, u - 1, 7, 4.5), noise(stave, cx, 91)))
    if mark:
        for x, y in ((0, -4), (1, -5), (-1, -3)):
            put(s, cx + x, foot + y, mark)


def crate(s, x, foot, w=11, h=8, lid=4, seed=0):
    """A crate, its lid showing, a board nailed across its face and brass at its corners."""
    shadow(s, x + 1, x + w + 1, foot + 1)
    top = foot - h - lid
    for v in range(top, foot + 1):
        for u in range(x, x + w):
            rim = u in (x, x + w - 1) or v in (top, top + lid, foot)
            if v < top + lid:
                colour = board(u, v, u - x, (v - top) % 3, 3, 300 + seed * 9 + (v - top) // 3, seed, (HONEY, DRIFT), tone=4.7)
            else:
                name, across = divmod(v - top - lid - 1, 3)
                colour = board(u, v, u - x, across, 3, 330 + seed * 9 + name, seed, (HONEY, UMBER), tone=3.5 - (u - x) / w * .9)
                if across == 2:
                    colour = mix(colour, SEAM, .55)
            put(s, u, v, INK if rim else colour)
    for k in range(min(w - 2, h - 1)):
        put(s, x + 1 + round(k * (w - 3) / (h - 2)), foot - 1 - k, HONEY[5])
        if k:
            put(s, x + 1 + round(k * (w - 3) / (h - 2)), foot - k, UMBER[1])
    for u, v, tone in ((x + 1, top + lid + 1, 5), (x + 2, top + lid + 1, 4), (x + 1, top + lid + 2, 4), (x + w - 2, top + lid + 1, 4), (x + w - 3, top + lid + 1, 3),
                       (x + w - 2, top + lid + 2, 3), (x + 1, foot - 1, 4), (x + 2, foot - 1, 3), (x + w - 2, foot - 1, 3), (x + w - 3, foot - 1, 2)):
        put(s, u, v, BRASS[tone])


def sack(s, cx, foot, seed=0):
    shadow(s, cx - 4, cx + 6, foot + 1)
    picture(s, cx - 5, foot - 6, (
        "...iiiii...",
        "..iWwwwmi..",
        ".iWwwwwwmi.",
        "iWwwwwwmmdi",
        "iwwwwwmmddi",
        "immmmmdddi.",
        ".iiiiiiii.."), {"i": INK, "W": SACK[3], "w": SACK[2], "m": SACK[1], "d": SACK[0]})


def coil(s, cx, cy, r=4):
    """A rope coiled down flat on the deck."""
    for y in range(cy - r, cy + r + 1):
        for x in range(cx - r - 1, cx + r + 2):
            d = hypot((x - cx) / 1.25, y - cy)
            if d <= r + .3:
                put(s, x, y, INK if d > r - .7 else ROPE[0] if d < .8 else ROPE[3 if int(d * 2) % 2 else 1])


def hung_net(s, x0, x1, top, foot, floats=True):
    """Two posts and a rail with a net hung over it to dry."""
    for x in range(x0 + 2, x1):
        sag = round(2 * sin((x - x0) / (x1 - x0) * pi))
        for y in range(top + 2, foot - 5 + sag):
            weave = (x + y) % 3 == 0 or (x - y) % 3 == 0
            if weave:
                put(s, x, y, ramp(NET, 2.4 - (y - top) * .06 + noise(x // 3, y // 3, 4)))
            elif not s.get_at((x, y))[3]:
                put(s, x, y, (34, 40, 48, 150))
        if floats and (x - x0) % 6 == 3 and x < x1 - 1:               # blown-glass floats along its foot
            tint = GLASS if (x - x0) % 12 == 3 else (BRASS[1], BRASS[3], BRASS[4], BRASS[5], BRASS[5])
            picture(s, x - 1, foot - 6 + sag, (".i.", "iWi", "igi", ".i."), {"i": INK, "W": tint[4], "g": tint[2]})
    stroke(s, x0, top + 1, x1, top + 1, (HONEY[5], HONEY[3]), 2)
    for x in (x0, x1):
        stroke(s, x, top - 1, x, foot, (HONEY[5], HONEY[3]), 2)
        for k in (0, 1):                                                # brass caps on the posts
            put(s, x + k, top - 1, BRASS[5 - k])
            put(s, x + k, top, BRASS[4 - k])


def heap_net(s, cx, foot, rx=9, ry=4):
    """The rest of the net, in a heap on the deck."""
    for y in range(foot - ry * 2, foot + 1):
        for x in range(cx - rx, cx + rx + 1):
            d = hypot((x - cx) / rx, (y - foot + ry) / ry) + (noise(x // 2, y // 2, 6) - .5) * .25
            if d <= 1:
                weave = (x + 2 * y) % 4 == 0 or (x - 2 * y) % 5 == 0
                put(s, x, y, INK if d > .86 else ramp(NET, (3.4 if weave else 1.6) - (y - foot + ry) / ry * .7))
    for x, y in ((cx - 5, foot - 3), (cx + 1, foot - 6), (cx + 5, foot - 2)):
        put(s, x, y, RED[3])


def rounded(palette, k, wide, bright=4.6):
    """The tone across something round and polished, lit from the upper left: k px in from its lit edge, of wide."""
    t = (k + .5) / wide
    return shade(palette, bright - abs(t - .28) * 5.2 + (.55 if abs(t - .28) < .1 else 0))


def boiler(s, x0, foot, long, tall, fire=True, bands=3, metal=BRASS):
    """A riveted boiler lying along the deck on two iron feet: a fire door at its near end, a dome on top."""
    top = foot - tall - 2
    shadow(s, x0 + 1, x0 + long + 2, foot + 1)
    for x in (x0 + 4, x0 + 5, x0 + long - 6, x0 + long - 5):
        for y in (foot - 2, foot - 1, foot):
            put(s, x, y, IRON[1] if x % 2 else INK)
    for x in range(x0, x0 + long):
        trim = 2 if x in (x0, x0 + long - 1) else 1 if x in (x0 + 1, x0 + long - 2) else 0
        for k in range(trim, tall - trim):
            rim = k in (trim, tall - trim - 1) or x in (x0, x0 + long - 1)
            put(s, x, top + k, INK if rim else rounded(metal, k - 1, tall - 2, 4.3 + (smooth(x, k, 5, 61) - .5) * .9))
    for n in range(bands):                                            # strapped in copper, a rivet at the turn
        x = x0 + round((n + .5 + (.35 if fire else 0)) * long / (bands + (.35 if fire else 0)))
        for k in range(1, tall - 1):
            put(s, x, top + k, rounded(COPPER, k - 1, tall - 2, 4.8))
            put(s, x + 1, top + k, mix(s.get_at((x + 1, top + k))[:3], INK, .45))
        put(s, x, top + 3, BRASS[5])
        put(s, x, top + tall - 4, BRASS[4])
    if fire:                                                          # the fire door, cold
        cx, cy = x0 + 5, top + tall // 2
        for y in range(cy - 4, cy + 5):
            for x in range(cx - 4, cx + 5):
                d = hypot(x - cx, y - cy)
                if d < 4.4:
                    put(s, x, y, INK if d > 3.5 else IRON[3 if x + y < cx + cy - 2 else 2] if d > 2.4 else IRON[0] if (y - cy) % 2 else (70, 34, 28))
    x = x0 + long // 2 + 2                                            # the steam dome
    picture(s, x - 3, top - 4, ("..iii..", ".iLLmi.", "iLlmmdi", "iLlmmdi", "iiiiiii"),
            {"i": INK, "L": metal[5], "l": metal[4], "m": metal[3], "d": metal[1]})


def funnel(s, x, foot, tall, wide=6, metal=COPPER, crown=BRASS):
    """A tall funnel with a flared crown and a band round its middle."""
    top = foot - tall
    for y in range(top, foot + 1):
        for k in range(wide + 2):
            rim = k in (0, wide + 1)
            tone = 4.6 - (y - top < 6) * .8 + (smooth(x + k, y, 5, 63) - .5) * 1.0
            put(s, x + k, y, INK if rim else rounded(metal, k - 1, wide, tone))
    for y in (top + tall // 2, top + tall // 2 + 1):
        for k in range(1, wide + 1):
            put(s, x + k, y, rounded(crown, k - 1, wide, 4.9 - (y > top + tall // 2) * 1.2))
    for v, flare in enumerate((2, 2, 1, 1)):                           # the crown, and the soot in it
        for k in range(-flare, wide + 2 + flare):
            rim = k in (-flare, wide + 1 + flare)
            put(s, x + k, top - 3 + v, INK if rim else rounded(crown, k + flare - 1, wide + 2 * flare, 4.9 - v * .4))
    for k in range(-1, wide + 3):
        put(s, x + k, top - 4, INK if k in (-1, wide + 2) else (34, 28, 32))
        put(s, x + k, top - 5, INK if 0 <= k <= wide + 1 else (0, 0, 0, 0)) if 0 <= k <= wide + 1 else None


def pipe(s, spots, metal=COPPER):
    """A pipe through these corners, three px thick, a brass collar at every turn."""
    for (x0, y0), (x1, y1) in zip(spots, spots[1:]):
        level = y0 == y1
        for n in range(max(abs(x1 - x0), abs(y1 - y0)) + 1):
            x = x0 + n * (1 if x1 > x0 else -1) * level
            y = y0 + n * (1 if y1 > y0 else -1) * (not level)
            for k, tone in ((-2, None), (-1, 4.4), (0, 3.2), (1, 1.6), (2, None)):
                px, py = (x, y + k) if level else (x + k, y)
                put(s, px, py, INK if tone is None else shade(metal, tone))
    for x, y in spots:
        for v in range(-2, 3):
            for u in range(-2, 3):
                put(s, x + u, y + v, INK if 2 in (abs(u), abs(v)) else BRASS[4 if u + v < 0 else 3 if u + v == 0 else 2])


def gauge(s, cx, cy):
    """A pressure gauge, its needle lying at nothing."""
    picture(s, cx - 3, cy - 3, ("..iii..", ".ibbbi.", "ibwwwbi", "ibwkwbi", "ibrwwbi", ".ibbbi.", "..iii.."),
            {"i": INK, "b": BRASS[4], "w": (238, 232, 208), "k": INK, "r": (190, 58, 44)})


COGS = {5: ("....iii....", ".iiiLLLiii.", ".iLlllllmi.", ".illiiilmi.", "iiliigiimii", "iLligLgimdi", "iiliigiimii", ".illiiimdi.",
            ".imlmmmddi.", ".iiidddiii.", "....iii...."),
        8: ("......iiiii......", "..ii..iLLLi..ii..", ".iLliiilllliilmi.", ".iLlllllllllllmi.", "..illliiiiilmmi..", "..iliikkikkiimi..",
            "iiilikkkikkkimiii", "iLllikkigikkimmmi", "iLlliiigLgiiimmmi", "iLllikkigikkimmmi", "iiilikkkikkkimiii", "..iliikkikkiimi..",
            "..illliiiiimmmi..", ".illllmmmmmmmmmi.", ".immiiimmmmiimmi.", "..ii..immmi..ii..", "......iiiii......")}


def cog(s, cx, cy, r, metal=BRASS):
    """A cogwheel, face on: 5 or 8 px from its middle to its teeth."""
    picture(s, cx - r, cy - r, COGS[r], {"i": INK, "L": metal[5], "l": metal[4], "m": metal[3], "d": metal[2], "g": IRON[3], "k": (44, 32, 32)})


def paddle_wheel(s, cx, cy, r, blades=8, wet=None, wood=RED):
    """A paddle wheel side on: iron rims, wooden floats, brass at the hub. Below `wet` it stands in the water."""
    for y in range(cy - r - 1, cy + r + 2):
        for x in range(cx - r - 1, cx + r + 2):
            dx, dy = x - cx, y - cy
            d = hypot(dx, dy)
            if d > r + .6:
                continue
            turn = (atan2(dy, dx) / (2 * pi) * blades) % 1
            if d > r - .4:
                colour = INK if turn > .34 else shade(wood, 3.0)
            elif d > r - 2.6:
                colour = shade(wood, 2.7 - (dx + dy) / r) if turn < .34 else INK if turn < .44 else shade(IRON, 3.0 - (dx + dy) / r) if d < r - 1.4 else None
            elif d < 2.6:
                colour = INK if d > 1.9 else shade(BRASS, 4.4 - (dx + dy) * .6)
            elif turn < .2:
                colour = shade(BRASS, 3.4 - (dx + dy) / r)
            elif abs(d - r * .55) < .7:
                colour = shade(IRON, 2.6 - (dx + dy) / r)
            else:
                colour = None
            if colour is None:
                colour = (18, 28, 44)                                  # the dark inside it
            if wet is not None and y > wet:
                colour = mix(colour, (30, 74, 110), .62)
            put(s, x, y, colour)
    if wet is not None:
        for x in range(cx - r, cx + r + 1):
            if hypot(x - cx, wet - cy) < r + 1 and noise(x // 2, 0, 65) > .25:
                put(s, x, wet, WET)


def paddle_box(s, cx, foot, r):
    """The half-round housing over a side wheel, ribbed like a rising sun, the floats showing under it."""
    for y in range(foot - r, foot + 1):
        for x in range(cx - r, cx + r + 1):
            dx, dy = x - cx, foot - y
            d = hypot(dx, dy)
            if d > r + .3:
                continue
            ray = (atan2(dy, dx) / pi * 9) % 1
            if d > r - .7 or y == foot:
                colour = INK
            elif d > r - 2.8:
                colour = shade(BRASS, 4.6 - (dx - dy * .4) / r * 1.5)
            elif d < 4:
                colour = INK if d > 3.1 else shade(GLASS, 3.6 - (dx - dy) * .3)
            elif ray < .2:
                colour = INK
            else:
                colour = shade(COPPER, 4.0 - (dx - dy * .5) / r * 1.4 - (ray > .8) * .9)
            put(s, x, y, colour)
    for x in range(cx - r + 1, cx + r):                                 # the floats, going down into the river
        for v in range(1, 6):
            float_ = (x - cx + r) % 5
            put(s, x, foot + v, mix(INK if float_ == 4 else shade(RUSSET, 3.6 - v * .3 - (float_ == 3) * 1.2), (30, 74, 110), .1 + v * .12))


def helm(s, cx, foot):
    """A ship's wheel on its post."""
    stroke(s, cx, foot - 4, cx, foot, UMBER[4])
    picture(s, cx - 4, foot - 12, ("....b....", ".b.iii.b.", "..iwwwi..", ".iw.w.wi.", "biwwbwwib", ".iw.w.wi.", "..iwwwi..", ".b.iii.b.", "....b...."),
            {"i": INK, "w": HONEY[5], "b": BRASS[4]})


def drake(s, x, y, metal=BRASS, lamp=True):
    """A drake's head and neck, cast in brass, snarling out over the prow from (x, y), a lit crystal hung at its chin."""
    picture(s, x, y - 22, (
        "ii..................",
        "iLii....ii..........",
        ".iLlii.iLi..........",
        "..iiLliiLi..........",
        "....iillLiii........",
        "..ii.iLlllLLiii.....",
        ".iLiiLlleellLLLii...",
        "..ilLllleillllLLLi..",
        "...iLlllllllllmmLLi.",
        "..iiLllmmmmmmmiimmdi",
        ".iLlLlmmmiwiwiwiidi.",
        "..iiLlmmi..i.i.iii..",
        "...iLlmmiiwiwiii....",
        "..iiLlmmmmmmmdi.....",
        ".iLlLlmmddiiii......",
        "..iiLlmmgi..........",
        "...iLlmmgi..........",
        "..iiLlmmgi..........",
        ".iLlLlmmgi..........",
        "..iiLlmmmgi.........",
        "...iLllmmgi.........",
        "...iLllmmgi........."),
        {"i": INK, "L": metal[5], "l": metal[4], "m": metal[3], "d": metal[2], "g": VERDIGRIS[2], "e": GLASS[4], "w": (244, 236, 210)})
    if lamp:
        crystal(s, x + 14, y - 8)


def crystal(s, cx, top):
    """A crystal lamp, lit."""
    picture(s, cx - 2, top, ("..b..", ".iii.", "iWGgi", "iWGgi", "iGgti", ".igi.", "..i.."),
            {"b": BRASS[4], "i": (12, 40, 52), "W": GLASS[4], "G": GLASS[3], "g": GLASS[2], "t": GLASS[1]})


# --- the boats ---------------------------------------------------------------------------------------------
@settled
def row_boat():
    b = Hull(46, 7, 8, 4, wood=(DRIFT, UMBER), floor=(DRIFT, UMBER), stripe=GREEN, open_=True, seed=11)
    b.thwart(b.left + 12)
    b.thwart(b.left + 25)
    for x in (18, 31):                                              # brass oarlocks, and nothing in them
        _, near, _ = b.lines(x)
        picture(b.s, b.left + x - 2, round(near) - 5, ("ib.bi", "ib.bi", "ibbbi", ".ibi."), {"b": BRASS[4], "i": INK})
    coil(b.s, b.left + 36, b.deck(b.left + 36), 2)
    return b.paint()


@settled
def net_boat():
    b = Hull(74, 10, 11, 20, seed=23)
    d = b.deck(b.left + 26)
    hung_net(b.s, b.left + 16, b.left + 40, d - 22, d + 1)
    heap_net(b.s, b.left + 27, d + 6, 8, 3)
    cask(b.s, b.left + 9, d + 5)
    x = b.left + 52                                                 # a bare pole with a line run down from it, off a geared winch
    stroke(b.s, x, b.deck(x) - 24, x, b.deck(x) + 2, (HONEY[5], HONEY[3]), 2)
    stroke(b.s, x + 1, b.deck(x) - 23, b.left + 71, b.deck(b.left + 71) - 1, ROPE[1], edge=None)
    box(b.s, x - 1, b.deck(x) - 1, x + 11, b.deck(x) + 5, lambda u, v: ROPE[3 if (u + v) % 3 == 0 else 1 + (u % 2)])
    cog(b.s, x + 2, b.deck(x) + 1, 5)
    return b.paint()


@settled
def launch():
    """The river launch, open from end to end: a boiler amidships, side wheels, a drake at her prow."""
    b = Hull(78, 11, 12, 34, stripe=RED, seed=31, fore=12)
    s, d = b.s, b.deck(b.left + 26)
    funnel(s, b.left + 22, d - 9, 26)
    boiler(s, b.left + 17, d + 5, 31, 14)
    gauge(s, b.left + 40, d - 4)
    pipe(s, ((b.left + 46, d - 1), (b.left + 52, d - 1), (b.left + 52, d + 7)))
    helm(s, b.left + 8, d + 6)
    _, near, _ = b.lines(38)
    paddle_box(s, b.left + 38, round(near) + 6, 12)
    coil(s, b.left + 61, b.deck(b.left + 61), 3)
    drake(s, b.left + 72, b.deck(b.left + 74) + 1)
    return b.paint()


@settled
def barge():
    """The mill's grain barge: a stern wheel to push her, her boiler and two funnels aft, and all the rest for sacks."""
    b = Hull(124, 11, 9, 26, wood=(HONEY, UMBER), stripe=GREEN, seed=47, aft=18)
    s, d = b.s, b.deck(b.left + 30)
    paddle_wheel(s, b.left - 5, b.mid + 9, 13, wet=b.mid + 16)
    for k in (0, 1):                                                # the beams that carry it
        stroke(s, b.left - 6, b.mid + 7 + k * 3, b.left + 7, b.mid + 5 + k * 3, HONEY[4 - k * 2], edge=INK if not k else None)
    funnel(s, b.left + 11, d - 7, 19, 4)
    funnel(s, b.left + 20, d - 7, 19, 4)
    boiler(s, b.left + 8, d + 5, 27, 12, bands=2, metal=COPPER)
    gauge(s, b.left + 32, d - 3)
    for x, foot in ((44, d - 1), (55, d - 1), (66, d - 1), (49, d + 6), (60, d + 6)):
        sack(s, b.left + x, foot)
    crate(s, b.left + 76, d + 5, 12, 8, 4, 8)
    crate(s, b.left + 89, d + 5, 10, 6, 4, 9)
    coil(s, b.left + 108, b.deck(b.left + 108), 3)
    return b.paint()


@settled
def sunk_boat():
    """The freight flatboat, whole: the painter of the water sinks her."""
    b = Hull(100, 12, 5, 6, wood=(DRIFT, UMBER), rail=DRIFT, floor=(UMBER, DRIFT, RUSSET), open_=True, seed=59, sheath=None)
    d = b.deck(b.left + 40)
    for x, foot in ((40, d + 1), (52, d + 1), (46, d + 7), (59, d + 7), (65, d)):
        cask(b.s, b.left + x, foot, mark=RED[2])
    return b.paint()


SMOKED = ((16, 13, 18), (26, 21, 26), (39, 31, 35), (55, 43, 45), (74, 58, 56), (96, 76, 70), (122, 98, 86))
RUST = ((38, 20, 20), (66, 32, 26), (100, 48, 32), (132, 68, 42), (160, 92, 58))
EMBER = ((74, 14, 20), (150, 30, 28), (232, 70, 40), (255, 150, 84), (255, 226, 176))


@settled
def dreg_boat():
    """Long, low and tarred, no name on her, her bow plated in riveted iron. The tarp is roped down over something that glows."""
    b = Hull(112, 12, 11, 16, wood=(SMOKED, TAR), rail=SMOKED, floor=(SMOKED, UMBER), stripe=RUST, seed=71, sheath=IRON, aged=RUST, fore=4)
    s, x0, x1 = b.s, b.left + 34, b.left + 72
    for i in range(86, 111):                                        # the plates, lapped one over the next
        _, near, foot = (round(v) for v in b.lines(i))
        for y in range(near + 1, foot):
            seam = (i - 86) % 8 == 0
            put(s, b.left + i, y, INK if seam else shade(IRON, 2.9 - (y - near) * .22 + ((i - 86) % 8 == 1) * .9 - (i - 86) * .03))
            if (i - 86) % 8 in (2, 6) and y in (near + 2, foot - 2):
                put(s, b.left + i, y, IRON[4])
    x, y = b.left + 107, b.deck(b.left + 110)                       # the ram at her stem, and a red crystal hung over it
    picture(s, x, y - 2, ("iiii.....", "iLlliii..", "imlllLLii", "idmmmmii.", "iddiii...", "iii......"),
            {"i": INK, "L": IRON[4], "l": IRON[3], "m": IRON[2], "d": IRON[1]})
    foot = b.deck(b.left + 52) + 7
    for x in range(x0, x1 + 1):
        u = (x - x0) / (x1 - x0) * 2 - 1
        rise = 21 * (1 - abs(u) ** 2.6) + 2.2 * sin(x * .5) * (1 - abs(u))
        fold = noise(x // 3, 0, 72)
        top = round(foot - rise)
        for y in range(top, foot + 1):
            rim = y == top or x in (x0, x1)
            down = (y - top) / max(1, rise)
            tone = 3.5 - down * 1.6 - u * .9 + (fold - .5) * 1.0 + (smooth(x, y, 6, 74) - .5) * .9
            put(s, x, y, INK if rim else shade(TARP, tone))
        if rise > 3:                                                # red light out from under its hem
            for k, light in enumerate((.95, .75, .4, .2)):
                y = foot - 1 + k
                if noise(x, k, 73) > .18 and T.solid(s, x, y):
                    put(s, x, y, mix(s.get_at((x, y))[:3], (244, 78, 42), light))
    for x in (x0 + 8, x0 + 19, x0 + 30):                            # roped down to the rail on either side
        u = (x - x0) / (x1 - x0) * 2 - 1
        for y in range(round(foot - 21 * (1 - abs(u) ** 2.6)) + 1, foot + 2):
            put(s, x, y, ROPE[2 if y % 3 else 0])
    cask(s, b.left + 82, b.deck(b.left + 82) + 3)
    x, y = b.left + 99, b.deck(b.left + 99)
    for v in range(-24, -6):                                        # its light, small and close
        for u in range(-6, 13):
            d = hypot(u - 3.5, (v + 14) * 1.1) / 8.5
            if d < 1:
                old = s.get_at((x + u, y + v))
                if old[3] == 255:
                    s.set_at((x + u, y + v), mix(old[:3], EMBER[2], .4 * (1 - d)))
                else:
                    s.set_at((x + u, y + v), (*EMBER[2], int(130 * (1 - d))))
    stroke(s, x, y - 21, x, y, IRON[2])
    stroke(s, x, y - 21, x + 4, y - 21, IRON[3])
    picture(s, x + 1, y - 19, ("..b..", ".iii.", "iWGgi", "iWGgi", "iGgti", ".igi.", "..i.."),
            {"b": IRON[4], "i": INK, "W": EMBER[4], "G": EMBER[3], "g": EMBER[2], "t": EMBER[1]})
    return b.paint()


@settled
def pole(frame):
    """A quant pole in the crew's hands, three places in its stroke: planted, pushed, and lifted out."""
    s = surface(24, 40)
    top, foot = ((18, 2), (13, 38)) if frame == 0 else ((13, 1), (13, 38)) if frame == 1 else ((9, 3), (17, 34))
    stroke(s, *top, *foot, PINE[4])
    return s


def wake(frame):
    """The water a moving boat leaves behind her stern, and the foam at it."""
    s = surface(52, 18)
    for y in range(18):
        for x in range(52):
            back = 51 - x
            spread = 2.5 + back * .13
            off = abs(y + .5 - 9)
            edge = abs(off - spread) < 1.1
            fade = max(0.0, 1 - back / 50)
            churn = off < spread and noise((x + frame * 5) // 3, y // 2, 81) > .52 + back / 90
            if (edge and (x + frame * 5) % 9 < 6) or churn:
                put(s, x, y, (206, 232, 236, int(230 * fade ** .8)) if back < 14 or edge else (120, 178, 198, int(200 * fade)))
    return s


def glow():
    """A red glow on the water round the Dregs' boat."""
    w, h = 132, 44
    s = surface(w, h)
    for y in range(h):
        for x in range(w):
            d = ((x + .5 - w / 2) / (w / 2)) ** 2 + ((y + .5 - h / 2) / (h / 2)) ** 2
            if d < 1:
                s.set_at((x, y), (228, 62, 34, int(84 * (1 - d) ** 1.5)))
    return s


def pieces():
    pygame.init()
    art = {"boat-row": row_boat(), "boat-net": net_boat(), "boat-launch": launch(), "boat-barge": barge(),
           "dreg-boat": dreg_boat(), "boat-glow": glow()}
    art.update({f"pole-{n}": pole(n) for n in range(3)})
    art.update({f"wake-{n}": wake(n) for n in range(3)})
    return art


def main(folder=OUT):
    for name, art in pieces().items():
        pygame.image.save(art, str(Path(folder) / f"{name}.png"))


if __name__ == "__main__":
    main()
