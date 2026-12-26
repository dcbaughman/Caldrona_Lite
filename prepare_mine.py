"""The look of the mine over the cave's own tiles: the excavation, Astral Hollow and the Lower Workings.

    python prepare_mine.py                  writes assets/mine/ (mine_look.py lays it)

    cover.png       the excavation and Astral Hollow, 84 x 36 tiles, see-through
    workings.png    the Lower Workings, 44 x 40 tiles from row 40, see-through
    beam.png        the beam over a shaft's mouth, which the party walks under
    lamp-0..3.png   a miner's lamp, flickering: small, and hung only where somebody was working
    cart-loaded.png, cart-ore.png, tools.png, broken-prop.png, ledger-lamp.png
                    what the diggers left behind (cave_story.SIGNS says what each one tells)

It is done the way the lair is (prepare_depths.py): the game lays the cave's tiles, and this goes over them,
black to darken what the lanterns don't reach and a little colour where they do. Props are painted in steps
of the lair's own material ramps, then lit. Three rules keep it clean:
    - one line leads through it. The cart track runs from the cave mouth to the forecourt of Shalehorn's
      gate, by way of every room the party has to cross, so following it is always right
    - everything says what the place was for: timber where a shaft was cut through, the carts on their own
      sidings, water in the rooms the crew's ledger says are flooded, a pump in the Sump
    - nothing is in the way. Things on the floor lie flat; things that stand up stand in the wall
"""
from math import atan2, cos, floor, hypot, pi, sin
from pathlib import Path
import random
import sys

import pygame

import lower_workings as L
import mine_look as M
from prepare_depths import AMBER, EMBER, FACE, GHOST, ICE, ICY, IRON, RAMPS, ROCK, SILK, WOOD, bayer, ihash, shade
from prepare_woods import smooth as vnoise

TILE = 16
OUT = Path(__file__).resolve().parent / "assets" / "mine"
RUDDY, SOUR = (255, 96, 44), (150, 176, 70)
WATER = ((12, 18, 40), (18, 28, 58), (28, 44, 84), (44, 68, 118), (84, 120, 172), (150, 190, 226))


def fbm(x, y, cell, seed):
    return vnoise(x, y, cell, seed) * .57 + vnoise(x, y, cell / 2, seed + 1) * .29 + vnoise(x, y, cell / 4, seed + 2) * .14


class Sheet:
    """One picture being painted: what each pixel is, the props on it, and the lights."""

    def __init__(self, box, floor_tiles, rooms, dim):
        self.box, self.floor, self.dim = box, floor_tiles, dim
        self.x0, self.y0 = box[0] * TILE, box[1] * TILE
        self.w, self.h = (box[2] - box[0]) * TILE, (box[3] - box[1]) * TILE
        self.rooms = rooms                                         # [(tiles, how bright it is out of the lanterns' reach)]
        self.prop, self.film, self.shadow, self.lights = {}, {}, {}, []
        self.level = {}
        for tiles, bright in rooms:
            for tile in tiles:
                self.level[tile] = bright

    def is_floor(self, x, y):
        return (int(x) // TILE, int(y) // TILE) in self.floor

    def drawn(self, tile):
        return M.drawn(tile, self.floor)

    def paint(self, x, y, ramp, value):
        self.prop[int(x), int(y)] = ramp, value

    def shade_at(self, x, y, steps):
        spot = int(x), int(y)
        self.shadow[spot] = min(self.shadow.get(spot, 0), steps)

    def light(self, x, y, radius, steps, colour, tint):
        self.lights.append((x, y, radius, steps, colour, tint))

    def brightness(self, x, y):
        """The room's own brightness, blended between tiles so no light stops at a tile's edge."""
        fx, fy = x / TILE - .5, y / TILE - .5
        i, j = floor(fx), floor(fy)
        tx, ty = fx - i, fy - j
        total = weight = 0.0
        for dx, wx in ((0, 1 - tx), (1, tx)):
            for dy, wy in ((0, 1 - ty), (1, ty)):
                tile = i + dx, j + dy
                level = self.level.get(tile)
                if level is None:                                  # in the wall: as bright as the floor beside it
                    level = next((self.level[n] for n in ((tile[0], tile[1] + 1), (tile[0], tile[1] + 2), (tile[0] - 1, tile[1]),
                                 (tile[0] + 1, tile[1]), (tile[0], tile[1] - 1)) if n in self.level), self.dim)
                total += level * wx * wy
                weight += wx * wy
        return total / weight

    def finish(self):
        cells = {}
        for light in self.lights:
            x, y, r = light[:3]
            for cy in range(int(y - r) // 32, int(y + r) // 32 + 1):
                for cx in range(int(x - r) // 32, int(x + r) // 32 + 1):
                    cells.setdefault((cx, cy), []).append(light)
        out = bytearray(4 * self.w * self.h)
        for ty in range(self.box[1], self.box[3]):
            for tx in range(self.box[0], self.box[2]):
                if not self.drawn((tx, ty)):
                    continue
                walk = (tx, ty) in self.floor
                for v in range(TILE):
                    for u in range(TILE):
                        x, y = tx * TILE + u, ty * TILE + v
                        steps, colour, tint = self.lit(x, y, cells, walk)
                        prop = self.prop.get((x, y))
                        if prop is None:
                            if walk:                               # the rock's own unevenness, wider than its tiles
                                steps += (fbm(x, y, 46, 3) - .5) * 1.5 + (vnoise(x, y, 11, 5) - .5) * .5
                            rgba = shade(steps + self.shadow.get((x, y), 0) + (bayer(x, y) - .5) * .45, colour, tint, x, y)
                        else:
                            ramp = RAMPS[prop[0]]
                            c = ramp[max(0, min(len(ramp) - 1, floor(prop[1] + steps * .8 + bayer(x, y))))]
                            if colour:
                                k = floor(tint * 10 + bayer(x + 1, y + 2)) / 10
                                c = tuple(round(a + (b - a) * k) for a, b in zip(c, colour))
                            rgba = (*c, 255)
                        film = self.film.get((x, y))
                        if film:                                   # water, over whatever is under it
                            (r, g, b), a = film
                            lift = max(.35, min(1.25, 1 + steps * .16))
                            A = a + rgba[3] / 255 * (1 - a)
                            rgba = tuple(min(255, round((top * lift * a + under * rgba[3] / 255 * (1 - a)) / A))
                                         for top, under in zip((r, g, b), rgba)) + (round(A * 255),)
                        i = ((y - self.y0) * self.w + x - self.x0) * 4
                        out[i:i + 4] = bytes(rgba)
        return pygame.image.frombuffer(bytes(out), (self.w, self.h), "RGBA").copy()

    def lit(self, x, y, cells, walk):
        steps = (self.brightness(x, y) - 1) * 6.2 - (0 if walk else .5)
        r = g = b = tint = lift = 0.0
        for lx, ly, radius, power, colour, strength in cells.get((x // 32, y // 32), ()):
            d = hypot(x + .5 - lx, (y + .5 - ly) * 1.12)
            if d < radius:
                k = (1 - d / radius) ** 1.5
                lift += power * k
                weight = strength * k
                tint += weight
                r, g, b = r + colour[0] * weight, g + colour[1] * weight, b + colour[2] * weight
        return min(.35, steps + lift), (r / tint, g / tint, b / tint) if tint else None, min(.4, tint)


# --- the cart track --------------------------------------------------------------------------------------
def line_through(points, bend=22):
    """A smooth line a pixel at a time through these tile positions, its corners rounded."""
    spots = [(x * TILE, y * TILE) for x, y in points]
    path = [spots[0]]
    for i in range(1, len(spots)):
        (px, py), (x, y) = spots[i - 1], spots[i]
        if i + 1 < len(spots):
            nx, ny = spots[i + 1]
            a, b = hypot(x - px, y - py), hypot(nx - x, ny - y)
            r = min(bend, a / 2, b / 2)
            start, end = (x - (x - px) / a * r, y - (y - py) / a * r), (x + (nx - x) / b * r, y + (ny - y) / b * r)
            path.append(start)
            for n in range(1, 13):
                t = n / 12
                path.append(tuple((1 - t) ** 2 * s + 2 * t * (1 - t) * m + t * t * e for s, m, e in zip(start, (x, y), end)))
        else:
            path.append((x, y))
    line = []
    for (ax, ay), (bx, by) in zip(path, path[1:]):
        n = max(1, round(hypot(bx - ax, by - ay)))
        line += [(ax + (bx - ax) * k / n, ay + (by - ay) * k / n) for k in range(n)]
    return line + [path[-1]]


def track(s, points, seed=0, end=False, sunk=lambda x, y: False):
    """Rails and sleepers along the line, bedded in crushed rock. end: a buffer of two crossed timbers."""
    line = line_through(points)
    near = {}
    for i, (x, y) in enumerate(line):
        for Y in range(int(y) - 10, int(y) + 11):
            for X in range(int(x) - 10, int(x) + 11):
                d = (X + .5 - x) ** 2 + (Y + .5 - y) ** 2
                if d < 100 and d < near.get((X, Y), (1e9,))[0]:
                    near[X, Y] = d, i
    for (X, Y), (_, i) in near.items():
        if not s.is_floor(X, Y):
            continue
        (ax, ay), (bx, by) = line[max(0, i - 2)], line[min(len(line) - 1, i + 2)]
        length = hypot(bx - ax, by - ay) or 1
        ux, uy = (bx - ax) / length, (by - ay) / length
        x, y = line[i]
        off = (X + .5 - x) * -uy + (Y + .5 - y) * ux                # to one side or the other
        along = (X + .5 - x) * ux + (Y + .5 - y) * uy
        if abs(along) > 1.2:
            continue                                               # past an end of it
        rail, tie = abs(abs(off) - 4) < .95, i // 7
        gone = ihash(tie, seed, 41) > .93
        if rail:
            lit = off * (uy if abs(uy) > abs(ux) else -ux) > 0      # the rail nearer the light
            s.paint(X, Y, IRON, 4.3 + lit * .8 - (ihash(X // 5, Y // 5, 42) > .8) * 1.4)
        elif i % 7 < 3 and abs(off) < 7.2 + (ihash(tie, seed, 43) - .5) * 1.6 and not gone:
            s.paint(X, Y, WOOD, 3.0 - (i % 7) * .55 + (ihash(X // 2, Y // 2, 44) - .5) * .9)
        elif abs(off) < 9 - vnoise(X, Y, 5, 45) * 2.5:
            s.shade_at(X, Y, -.55 - (ihash(X, Y, 46) > .7) * .5)
        if (rail or i % 7 < 3 and not gone) and abs(off) < 8 and (X + 1, Y + 1) not in s.prop:
            s.shade_at(X + 1, Y + 1, -1.1)
    if end:
        x, y = line[-1]
        for n in range(-9, 10):
            for k in range(4):
                if s.is_floor(x + n, y - 3 + k):
                    s.paint(x + n, y - 3 + k, WOOD, 4.2 - k * .9 + (ihash(int(x) + n, k, 47) - .5) * .6)
                    s.shade_at(x + n + 1, y + 1, -1.4)


# --- timber, water, rock -----------------------------------------------------------------------------------
def post(s, x, top, foot, wide=5, lean=0.0, seed=0):
    """An upright prop against the rock, lit down its left side."""
    for y in range(int(top), int(foot)):
        shift = round((foot - y) * lean)
        for n in range(-1, wide + 1):
            edge = n in (-1, wide)
            value = .2 if edge else 4.4 - n * .75 + (ihash((x + n), y // 6, 51 + seed) - .5) * .8
            if y - top < 2 and not edge:
                value += .6
            s.paint(x + n + shift, y, WOOD, value)
        s.shade_at(x + wide + 1 + shift, y, -1.6)


def cap(s, x0, x1, y, thick=5, seed=0):
    """A beam along the wall, over the posts."""
    for x in range(int(x0), int(x1)):
        for n in range(-1, thick + 1):
            edge = n in (-1, thick) or x in (int(x0), int(x1) - 1)
            s.paint(x, y + n, WOOD, .2 if edge else 4.7 - n * .8 + (ihash(x // 7, n, 61 + seed) - .5) * .9)
        s.shade_at(x, y + thick + 1, -1.8)
        s.shade_at(x, y + thick + 2, -1.0)


def timbering(s, left, right, room_top, gap=3, seed=0):
    """Props and a cap along the face of a north wall, tiles left..right, above the floor row room_top."""
    top, foot = (room_top - 2) * TILE + 5, room_top * TILE
    spots = list(range(left * TILE + 4, right * TILE + 10, gap * TILE))
    for n, x in enumerate(spots):
        post(s, x, top + 4, foot, seed=seed + n)
    cap(s, left * TILE + 1, spots[-1] + 9, top, seed=seed)


def portal(s, left, top):
    """The posts of a shaft's mouth, in the wall on either side, and the shade its beam throws on the floor."""
    y0, foot = top * TILE + 1, (top + 2) * TILE
    post(s, left * TILE - 7, y0, foot, wide=6, seed=70)
    post(s, (left + 3) * TILE + 1, y0, foot, wide=6, seed=80)
    for x in range(left * TILE, (left + 3) * TILE):
        for n in range(9):
            s.shade_at(x, y0 + 4 + n, -1.9 + n * .19)


def beam():
    """The beam itself: a squared trunk, its ends proud of the posts, a wedge knocked in at each side."""
    w = 3 * TILE + 2 * M.PORTAL_REACH
    out = pygame.Surface((w, 16), pygame.SRCALPHA)
    ramp = RAMPS[WOOD]
    for x in range(w):
        for y in range(8):
            edge = y in (0, 7) or x in (0, w - 1)
            value = .3 if edge else 4.9 - y * .55 + (ihash(x // 9, y, 91) - .5) * 1.0 - (x % 23 == 11) * .9
            out.set_at((x, y), (*ramp[max(0, min(5, floor(value + bayer(x, y) * .8)))], 255))
    for side in (0, 1):
        for n in range(7):                                         # a knee at each corner
            for k in range(7 - n):
                x = M.PORTAL_REACH + n if side == 0 else w - 1 - M.PORTAL_REACH - n
                out.set_at((x, 8 + k), (*ramp[0 if k == 6 - n else 3 - side if n else 1], 255))
    return out


def pool(s, inside, seed=0):
    """Still water a hand deep: the floor shows through, its edge is dark and wet, and it holds a few lights.
    inside(x, y) is over 0 where it lies, and how deep it is, up to 1."""
    deep = {}
    for ty in range(s.box[1], s.box[3]):
        for tx in range(s.box[0], s.box[2]):
            if (tx, ty) not in s.floor:
                continue
            for y in range(ty * TILE, ty * TILE + TILE):
                for x in range(tx * TILE, tx * TILE + TILE):
                    d = inside(x, y) + (vnoise(x, y, 17, 100 + seed) - .5) * .7 + (vnoise(x, y, 6, 101 + seed) - .5) * .25
                    if d > 0:
                        deep[x, y] = d
                    elif d > -.12:
                        s.shade_at(x, y, -1.5)                       # wet rock round it
    for (x, y), d in deep.items():
        rim = (x, y - 1) not in deep or (x - 1, y) not in deep
        tone = 1.9 + (vnoise(x, y * 2.4, 19, 102 + seed) - .5) * 2.0 - min(1, d) * .5
        if rim:
            tone = .2
        elif (x, y - 2) not in deep:
            tone = 3.6                                               # the far edge catches what light there is
        glint = y % 5 == 2 and vnoise(x, y // 5 * 9, 11, 103 + seed) > .74
        colour = WATER[5 if glint and vnoise(x, y, 4, 104) > .5 else 4 if glint else max(0, min(4, floor(tone + bayer(x, y))))]
        s.film[x, y] = colour, (.8 if glint else .5 + min(1, d) * .3)


def crystals(s, x, foot, seed, tall=11, ramp=ICE):
    """A cluster growing out of the foot of a wall."""
    rng = random.Random(seed)
    for n in range(rng.randint(3, 5)):
        cx, height, half = x + rng.randint(-8, 8), tall * rng.uniform(.45, 1), rng.uniform(1.4, 2.8)
        lean = (cx - x) * .035
        for k in range(int(height)):
            t = k / height
            width = half * (1 - max(0, t - .55) / .45) if t > .55 else half
            for m in range(-3, 4):
                if abs(m) <= width:
                    value = 2.2 + t * 2.6 - m * .7 + (m == round(-width)) * 1.4
                    s.paint(cx + m + lean * k, foot - k, ramp, value)
    s.light(x, foot - 4, 46, 1.7, ICY if ramp == ICE else AMBER, .26)


def cracks(s, cx, cy, count, reach, seed, ramp=None, value=0.0, start=0.0):
    """Cracks running out from a point. ramp: what glows in them, or None for dark."""
    rng = random.Random(seed)
    for n in range(count):
        angle = n / count * 2 * pi + rng.uniform(-.25, .25)
        x, y = cx + cos(angle) * start, cy + sin(angle) * start * .78
        for step in range(int(reach * rng.uniform(.6, 1))):
            angle += rng.uniform(-.34, .34) * .6
            x, y = x + cos(angle), y + sin(angle) * .78
            if not s.is_floor(x, y):
                break
            t = step / reach
            if ramp is None:
                s.shade_at(x, y, -3.4 + t * 1.6)
                s.shade_at(x + 1, y, -1.4)
            else:
                s.paint(x, y, ramp, value * (1 - t) + .5)


def cobweb(s, x, y, reach, way, seed=0):
    """A web across a corner under a north wall: threads run out from it, others sag between them.
    way: 1 if it opens to the right, -1 to the left. It hangs on the wall and trails over the floor's edge."""
    angles = [n / 5 * pi / 2 * .96 + .03 for n in range(6)]
    ends = [reach * (.72 + .28 * ihash(n, seed, 171)) for n in range(6)]

    def thread(X, Y, value):
        if M.drawn((int(X) // TILE, int(Y) // TILE), s.floor):
            s.paint(X, Y, SILK, value)

    for a, end in zip(angles, ends):
        for k in range(int(end)):
            thread(x + way * cos(a) * k, y - TILE * 1.6 + sin(a) * k, 6.4 - k / end * 3.2)
    for ring in range(1, 5):
        for n in range(5):
            r0, r1 = ends[n] * ring / 4.6, ends[n + 1] * ring / 4.6
            if ihash(ring, n, 172 + seed) > .86:
                continue                                             # torn
            for k in range(14):
                t = k / 13
                a, r = angles[n] + (angles[n + 1] - angles[n]) * t, (r0 + (r1 - r0) * t) * (1 - .16 * sin(pi * t))
                thread(x + way * cos(a) * r, y - TILE * 1.6 + sin(a) * r, 5.4 - ring * .5)


def boulders(s, spots, seed=0):
    """Loose rock, too small to stand in the way: a stone or two on a wall's foot."""
    for n, (x, y, r) in enumerate(spots):
        for Y in range(int(y - r), int(y + r) + 1):
            for X in range(int(x - r * 1.3), int(x + r * 1.3) + 1):
                d = hypot((X + .5 - x) / 1.3, Y + .5 - y) / r + (ihash(X, Y, 111 + seed) - .5) * .2
                if d < 1:
                    s.paint(X, Y, ROCK, 5.6 - (X - x) / r * 1.3 - (Y - y) / r * 1.6)
        s.shade_at(x + r, y + r * .8, -1.6)


# --- the excavation -------------------------------------------------------------------------------------------
def tiles(left, top, right, bottom):
    return {(x, y) for x in range(left, right) for y in range(top, bottom)}


def crystal_lights(s):
    """The crystals the game sets in the walls (Caldrona_Lite._build_chunk) throw a little of their colour."""
    for x, y in {(x, y - 1) for x, y in s.floor} - set(s.floor):
        roll = ((x * 73856093) ^ (y * 19349663)) & 0xffffffff
        if roll % 13 == 0:
            blue = (roll // 13) % 4 < 2
            s.light((x + .5) * TILE, (y + .8) * TILE, 34, 1.2, ICY if blue else AMBER, .2)


def brace(s, x0, y0, x1, y1, thick=3, seed=0):
    """A strut laid slantwise against the rock, lit along its upper edge."""
    n = int(max(abs(x1 - x0), abs(y1 - y0)))
    for i in range(n + 1):
        x, y = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n
        for k in range(-1, thick + 1):
            edge = k in (-1, thick)
            s.paint(x, y + k, WOOD, .2 if edge else 4.3 - k * 1.0 + (ihash(i // 5, k, 181 + seed) - .5) * .8)
        s.shade_at(x + 1, y + thick + 1, -1.4)


def lamp_posts(s, spots):
    """A post let into the rock with a buttress to either side of its foot, a short arm strapped across its
    head, and a lamp hung from the arm (the lamp is its own picture, so that it can flicker)."""
    for n, (tx, ty) in enumerate(spots):
        x, foot = (tx + .5) * TILE, ty * TILE
        brace(s, x - 11, foot - 2, x - 2, foot - 15, seed=n)
        brace(s, x + 12, foot - 2, x + 3, foot - 15, seed=n + 9)
        post(s, x - 2, foot - 29, foot, wide=4, seed=40 + n)
        for X in range(int(x) - 5, int(x) + 11):                       # the arm
            for k in range(-1, 4):
                edge = k in (-1, 3) or X in (int(x) - 5, int(x) + 10)
                s.paint(X, foot - 28 + k, WOOD, .2 if edge else 4.8 - k * .9)
        for k in range(5):                                             # and the iron strap that holds it
            s.paint(x - 3 + k, foot - 25, IRON, 3.6 - k * .4)
            s.paint(x - 3 + k, foot - 24, IRON, 1.6)
        lx, ly = x + M.LAMP_OFF[0], foot + M.LAMP_OFF[1] + 7
        s.light(lx, ly + 10, 96, 2.7, AMBER, .16)
        s.light(lx, ly, 24, 1.1, AMBER, .22)


def lamp(frame):
    """A miner's lamp, eight pixels wide: a ring, a cap, glass with a flame in it, a base."""
    flame = ((3, 4, 1), (4, 4, 1), (3, 3, 2), (4, 5, 1))[frame]
    out = pygame.Surface((9, 14), pygame.SRCALPHA)
    art = ("...kkk...", "...k.k...", "...kIk...", "..kIIDk..", ".kIIDDDk.", ".kgggggk.", ".kgggggk.", ".kgggggk.", ".kgggggk.", ".kIDDDDk.", ".kkkkkkk.")
    iron = RAMPS[IRON]
    ink = {"k": (16, 12, 18), "I": iron[5], "D": iron[2], "g": (92, 44, 26)}
    for y, row in enumerate(art):
        for x, ch in enumerate(row):
            if ch in ink:
                out.set_at((x, y), (*ink[ch], 255))
    ember = RAMPS[EMBER]
    fx, tall, wide = 4, flame[0], flame[2]
    for y in range(tall):
        for x in range(-wide, wide + 1):
            if abs(x) <= wide - (y > tall // 2):
                out.set_at((fx + x, 8 - y), (*ember[6 if x == 0 and y < 2 else 5 if y < tall - 1 else 4], 255))
    return out


def heap(s, x, foot, wide, tall, fleck, seed=0):
    """Broken ore tipped against a wall: lumps in the wall's shade, a few with colour in them."""
    rng = random.Random(seed)
    lumps = []
    for n in range(int(wide * tall / 7)):
        u = rng.uniform(-1, 1)
        top = tall * (1 - u * u) * rng.uniform(.82, 1)
        lumps.append((x + u * wide / 2, foot - rng.uniform(0, max(1, top)), rng.uniform(1.8, 3.2), rng.random()))
    for lx, ly, r, pick in sorted(lumps, key=lambda l: l[1]):
        for Y in range(int(ly - r), int(ly + r) + 2):
            for X in range(int(lx - r * 1.2), int(lx + r * 1.2) + 2):
                d = hypot((X + .5 - lx) / 1.2, Y + .5 - ly) / r
                if d < 1 and Y < foot + 3:
                    value = 6.4 - (X - lx) / r * 1.5 - (Y - ly) / r * 2.0 - (d > .8) * 1.6
                    s.paint(X, Y, fleck if pick > .8 else ROCK, value * .62 if pick > .8 else value)
    for X in range(int(x - wide / 2), int(x + wide / 2) + 4):
        s.shade_at(X, foot + 3, -1.8)
        s.shade_at(X + 1, foot + 4, -.9)


def leaning_pick(s, x, foot):
    """A pick stood against the wall where it was last put down: chest high to whoever swung it."""
    rows = ("..hssm...", "hs.wW.sm.", "h..wW..m.", "...wW....", "...wW....", "..wW.....", "..wW.....", "..wW.....", ".wW......",
            ".wW......", ".wW......")
    for row, line in enumerate(rows):
        for col, ch in enumerate(line):
            if ch != ".":
                s.paint(x + col, foot - len(rows) + 1 + row, WOOD if ch in "wW" else IRON, {"h": 6.4, "s": 5, "m": 3, "w": 4.6, "W": 2.4}[ch])


def rope(s, x, y, long=13):
    """A coil of rope over a peg."""
    for turn in range(4):
        for i in range(int(long * 2.4)):
            a = i / (long * 2.4) * 2 * pi
            s.paint(x + cos(a) * (1.6 + turn * .55), y + long / 2 + sin(a) * (long / 2 - turn * .7), WOOD, 5.2 - (i + turn) % 3 * 1.3)


# --- what the diggers left behind ------------------------------------------------------------------------------
def drawing(rows, inks, w=None):
    out = pygame.Surface((w or max(map(len, rows)), len(rows)), pygame.SRCALPHA)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in inks:
                out.set_at((x, y), (*inks[ch], 255))
    return out


def ring(out, colour=(16, 12, 20)):
    """A dark outline round whatever is drawn."""
    w, h = out.get_size()
    solid = {(x, y) for y in range(h) for x in range(w) if out.get_at((x, y))[3] == 255}
    for x, y in solid:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + dx, y + dy) not in solid and 0 <= x + dx < w and 0 <= y + dy < h:
                out.set_at((x + dx, y + dy), (*colour, 255))
    return out


def cart(load):
    """A mine cart across its rails, seen a little from above: an iron-strapped tub of planks that narrows to
    its frame, two spoked wheels, and its load. "shale" is heaped and the side is raked by something's claws;
    "ore" is half empty, and a tally paper is pinned to it with lines struck out."""
    w, h = 34, 25
    out = pygame.Surface((w, h), pygame.SRCALPHA)
    wood, iron, rock = RAMPS[WOOD], RAMPS[IRON], RAMPS[ROCK]

    def dot(x, y, ramp, value):
        if 0 <= x < w and 0 <= y < h:
            out.set_at((int(x), int(y)), (*ramp[max(0, min(len(ramp) - 1, floor(value + bayer(int(x), int(y)) * .7)))], 255))

    for y in range(19, 21):                                              # the frame, and its buffers
        for x in range(3, 31):
            dot(x, y, iron, 3.4 if y == 19 else 1.6)
    for cx in (9.5, 24.5):                                               # wheels
        for y in range(16, 25):
            for x in range(int(cx) - 5, int(cx) + 6):
                d = hypot(x + .5 - cx, y + .5 - 20.8)
                if d < 3.9:
                    spoke = abs((x + .5 - cx) * (y + .5 - 20.8)) < 1.2
                    dot(x, y, iron, .6 if d > 3.2 else 4.6 - (x - cx + y - 20.8) * .3 if d > 2.1 else 3.6 if spoke or d < 1.1 else .4)
    top, foot = 8, 19
    for y in range(top, foot):                                           # the near side, narrowing downwards
        t = (y - top) / (foot - top)
        left, right = 2 + t * 3.5, 32 - t * 3.5
        for x in range(int(left), int(right)):
            plank = (y - top) // 4
            value = 4.3 - plank * .35 - (x - left) / (right - left) * 1.2 + (ihash(x // 9, plank, 191) - .5) * .7
            if (y - top) % 4 == 3:
                value -= 1.8
            strap = int(x) in (8, 9, 24, 25)
            dot(x, y, iron if strap else wood, (4.4 - (x in (9, 25)) * 1.6 - t) if strap else value)
            if strap and (y - top) % 5 == 2:
                dot(x, y, iron, 6)
    for x in range(1, 33):                                               # the rim, and the dark inside it
        dot(x, top - 1, iron, 5.6 - x * .05)
        dot(x, top, iron, 2.4)
    for y in range(4, top - 1):
        inset = (top - 2 - y) * .5
        for x in range(int(3 + inset), int(31 - inset)):
            dot(x, y, wood, .5 if y > 4 else 3.4)
    rng = random.Random(7 if load == "shale" else 8)
    full = 4.5 if load == "shale" else 1.5
    lumps = sorted(((17 + rng.uniform(-12.5, 12.5), rng.random()) for _ in range(58)), key=lambda l: abs(l[0] - 17), reverse=True)
    for lx, pick in lumps:                                               # what it carries
        height = full * max(0, 1 - ((lx - 17) / 15) ** 2)
        ly, r = 7 - (height + 1) * rng.uniform(.1, 1), rng.uniform(1.6, 2.5)
        ramp = RAMPS[EMBER] if load == "ore" and pick > .72 else rock
        for y in range(int(ly - r), int(ly + r) + 2):
            for x in range(int(lx - r), int(lx + r) + 2):
                d = hypot(x + .5 - lx, y + .5 - ly) / r
                if d < 1 and y < top - 1 and 2 < x < 32:
                    value = 7.4 - (x - lx) / r * 1.5 - (y - ly) / r * 2.1 - (d > .78) * 2
                    dot(x, y, ramp, value * .55 if ramp is not rock else value)
    ring(out)
    if load == "shale":                                                  # four claws, dragged down across the planks
        for n in range(4):
            for i in range(7):
                x, y = 12 + n * 3 + i * .45, 10 + i + (n % 2)
                out.set_at((int(x), int(y)), (*wood[0], 255))
                out.set_at((int(x) + 1, int(y)), (*wood[5], 255))
    else:
        for y in range(10, 18):
            for x in range(14, 21):
                struck = y in (12, 14, 16) and 14 < x < 20
                out.set_at((x, y), ((96, 40, 36) if struck else (222, 208, 172) if x < 20 and y < 17 else (166, 148, 112)) + (255,))
        out.set_at((17, 10), (200, 60, 44, 255))
    return out


def broken_prop():
    """A pit prop burst from below: a splintered stump, the length it held thrown down beside it, and the floor
    heaved up round its foot."""
    out = pygame.Surface((30, 24), pygame.SRCALPHA)
    wood, rock = RAMPS[WOOD], RAMPS[ROCK]
    put = lambda x, y, ink: 0 <= x < 30 and 0 <= y < 24 and out.set_at((int(x), int(y)), (*ink, 255))
    for i in range(16):                                                  # the rest of it, thrown clear
        for k in range(4):
            if not (i == 0 and k in (0, 2) or i == 1 and k == 2):
                put(12 + i, 17 + k + (i > 8), wood[min(len(wood) - 1, (4, 3, 2, 1)[k] + (i == 15))])
    for x in range(6, 11):                                               # the stump, its top all splinters
        top = (6, 3, 7, 4, 8)[x - 6]
        for y in range(top, 21):
            put(x, y, wood[-1 if y < top + 2 else max(0, (4, 3, 3, 2, 1)[x - 6] - ((x * 3 + y) % 7 == 0))])
    for cx, cy, r in ((3.5, 20.5, 2.6), (13, 21.5, 2), (8.5, 21.5, 2.6)):
        for y in range(int(cy - r), 24):
            for x in range(int(cx - r), int(cx + r) + 2):
                lit = (x + .5 - cx) + (y + .5 - cy) * 1.4
                if hypot(x + .5 - cx, y + .5 - cy) < r:
                    put(x, y, rock[-2 if lit < -r * .8 else -4 if lit < r * .5 else 2])
    return ring(out)


def dropped_tools():
    """A pick let fall across the brace that snapped. The pick is as long as the one who dropped it is wide."""
    out = pygame.Surface((22, 15), pygame.SRCALPHA)
    wood, iron = RAMPS[WOOD], RAMPS[IRON]
    inks = {"a": wood[-2], "b": wood[-3], "c": wood[1], "w": wood[-1], "W": wood[2], "h": iron[-1], "s": iron[-3], "m": iron[-5]}
    rows = lambda x0, y0, lines: [out.set_at((x0 + x, y0 + y), (*inks[ch], 255)) for y, line in enumerate(lines) for x, ch in enumerate(line) if ch in inks]
    rows(1, 9, ("aaaaaa.a", "bbbbbbb.", "ccccccc.c"))                      # the brace, in two halves that no longer meet
    rows(12, 10, ("a.aaaaaa", ".bbbbbbbb", "c.ccccccc"))
    ring(out)
    pick = pygame.Surface((22, 15), pygame.SRCALPHA)
    brace, out = out, pick
    rows(5, 1, ("..hhss......", "...hsssm....", ".......sm...", "......wWsm..", ".....wW..sm.", "....wW...sm.", "...wW....ss.", "..wW.....hs.",
                ".wW......h..", "wW.........."))
    ring(pick)
    brace.blit(pick, (0, 0))
    return brace


def ledger_lamp():
    """The shift's lamp, stood on the floor and still alight, with the ledger open beside it."""
    out = pygame.Surface((22, 20), pygame.SRCALPHA)
    for y in range(13, 17):                                              # two pages and the fold between them
        for x in range(11, 20):
            page = (232, 216, 178) if x < 15 else (214, 196, 156)
            line = y in (14, 16) and x not in (11, 15, 19)
            out.set_at((x, y), (*((172, 152, 126) if line else (128, 104, 80) if x == 15 else page), 255))
    for x in range(11, 20):
        out.set_at((x, 17), (96, 52, 40, 255))
    ring(out)
    out.blit(lamp(2), (1, 5))
    return out


def excavation(floor_tiles):
    hollow = tiles(64, 9, 77, 21)
    s = Sheet(M.MINE_BOX, floor_tiles, (
        (floor_tiles, .66), (tiles(3, 3, 14, 13), .74), (tiles(42, 5, 53, 18), .72), (tiles(48, 27, 57, 30), .5), (hollow, .52)), .5)
    # One line, from the mouth to the gate, and a siding for each cart.
    track(s, ((8.5, 4.2), (8.5, 10.6), (11.5, 14.2), (11.5, 26.5), (29.5, 26.5), (29.5, 9.5), (45.6, 9.5), (45.6, 5.9)), seed=1, end=True)
    track(s, ((15.5, 26.5), (13.2, 28.75), (6.4, 28.75)), seed=2, end=False)
    track(s, ((29.5, 11.5), (28.4, 5.8), (23.0, 5.8)), seed=3)
    for spot in M.MINE_PORTALS:
        portal(s, *spot)
    timbering(s, 23, 27, 25, gap=4, seed=5)                          # the ends of the two level halls
    timbering(s, 37, 41, 8, gap=4, seed=15)
    lamp_posts(s, M.MINE_LAMPS)
    # The upper seam is where they were still cutting: ore as it came down, a pick stood against the face, rope.
    heap(s, 28.6 * TILE, 2 * TILE, 38, 13, ICE, 1)
    heap(s, 34.6 * TILE, 2 * TILE, 22, 9, ICE, 2)
    leaning_pick(s, 30.1 * TILE, 2 * TILE - 1)
    rope(s, 32.5 * TILE - 1, 2 * TILE - 21)
    # The lower room is where it was sorted: shale to one side, what was worth keeping to the other.
    heap(s, 18.6 * TILE, 21 * TILE, 40, 12, ROCK, 3)
    heap(s, 21.4 * TILE, 21 * TILE, 18, 8, EMBER, 4)
    rope(s, 5 * TILE + 7, 3 * TILE - 21)
    crystal_lights(s)
    s.light(35.5 * TILE, 24.4 * TILE, 72, 2.4, AMBER, .22)            # the lantern left burning on the floor
    s.light(47.5 * TILE, 6.4 * TILE, 58, 2.2, ICY, .22)               # the shrine
    s.light(17 * TILE, 15.6 * TILE, 40, 1.4, AMBER, .18)              # somebody's lamp, down the stairwell
    boulders(s, ((3.6 * TILE, 12.4 * TILE, 3.2), (4.3 * TILE, 12.7 * TILE, 2.2), (13.3 * TILE, 11.8 * TILE, 2.8), (22.6 * TILE, 31.3 * TILE, 3.4),
                 (47.4 * TILE, 31.4 * TILE, 3.6), (46.6 * TILE, 31.7 * TILE, 2.2), (52.4 * TILE, 17.3 * TILE, 3.2), (22.5 * TILE, 14.4 * TILE, 3)))
    # Nobody works the last hall, and something has been coming out of it at night.
    cobweb(s, 48 * TILE, 27 * TILE, 34, 1, seed=1)
    cobweb(s, 57 * TILE - 1, 27 * TILE, 30, -1, seed=2)
    cobweb(s, 48 * TILE - 1, 21 * TILE, 26, -1, seed=3)
    astral_hollow(s)
    return s


def astral_hollow(s):
    """Shalehorn's ground: a ring it has worn into the rock round the blue stone, the floor split from the
    middle with the stone's light in the cracks, and crystal grown up round the walls."""
    cx, cy = 70.5 * TILE, 14.9 * TILE
    for y in range(9 * TILE, 21 * TILE):
        for x in range(64 * TILE, 77 * TILE):
            a = atan2((y - cy) / .8, x - cx)
            d = hypot(x - cx, (y - cy) / .8) + (vnoise(x, y, 13, 131) - .5) * 9
            if 64 < d < 84:                                          # trodden to a trough, its outer lip broken up
                deep = 1 - abs(d - 74) / 10
                s.shade_at(x, y, -2.4 * deep)
                if d > 80 and vnoise(x, y, 6, 132) > .6:
                    s.paint(x, y, ROCK, 5.4 + ihash(x // 2, y // 2, 133) * 1.6)
            elif d < 66 and abs(sin(a * 6 + vnoise(x, y, 21, 134) * 3)) < .045 and d > 24:
                s.shade_at(x, y, -2.0)                               # slabs heaved up inside it
    cracks(s, cx, cy, 11, 96, 9, start=20)
    cracks(s, cx, cy, 7, 54, 4, ramp=ICE, value=4.4, start=10)
    for n, (x, foot, tall) in enumerate(((64.7, 9.1, 13), (76.3, 9.1, 15), (66.6, 9, 9), (74.4, 9, 11), (63.6, 14.3, 10), (77.5, 13.2, 11),
                                         (63.5, 19.6, 13), (77.5, 19.2, 12))):
        crystals(s, x * TILE, foot * TILE, 200 + n, tall)
    s.light(cx, cy - 6, 118, 3.1, ICY, .24)


# --- the Lower Workings -----------------------------------------------------------------------------------------
def lower_workings():
    room = dict(L.ROOM_TILES)
    s = Sheet(M.WORKINGS_BOX, frozenset(L.OPEN_FLOOR), (
        (L.OPEN_FLOOR, .52), (room["Stair Foot"], .66), (room["Bad-Air Drift"], .5), (room["Knocking Gallery"], .46),
        (room["Seal Hall"], .56), (room["Crew Refuge"], .7)), .5)
    # Timber Gallery: what it is named for, and the head of the track down to the cut.
    timbering(s, 18, 25, 45, gap=2, seed=25)
    rope(s, 20 * TILE + 6, 45 * TILE - 21)
    for n, (x, y) in enumerate(((23.3, 50.2), (23.5, 50.7), (23.2, 51.2))):      # spare props, laid down by the wall
        for X in range(int(x * TILE), int(x * TILE) + 36):
            for k in range(5):
                s.paint(X, y * TILE + k, WOOD, (.3 if k in (0, 4) else 4.4 - k * .7) + (ihash(X // 8, n, 121) - .5) * .8)
            s.shade_at(X + 1, y * TILE + 5, -1.6)

    def cut(x, y):                                                   # "Water's over the cart rail."
        return 1 - hypot((x - 23.6 * TILE) / 92, (y - 59.4 * TILE) / 30)

    track(s, ((21.5, 47.6), (21.5, 59.2), (28.9, 59.2)), seed=4, end=True)
    pool(s, cut, seed=1)
    pool(s, lambda x, y: 1 - hypot((x - 38.6 * TILE) / 38, (y - 58.6 * TILE) / 32), seed=2)      # "Sump's flooding."
    pump(s, 38.75 * TILE, 55 * TILE)
    for spot in M.WORKINGS_PORTALS:
        portal(s, *spot)
    # The Knocking Gallery: "timbers cracked from beneath", and the heat under the floor.
    for n, (x, lean) in enumerate(((10, .16), (13.2, -.12), (17.4, .22), (20.6, -.05))):
        post(s, x * TILE, 68.6 * TILE + n % 2 * 9, 70 * TILE, lean=lean, seed=30 + n)
    cx, cy = (L.CRACK[0] + 1) * TILE, (L.CRACK[1] + 1) * TILE
    cracks(s, cx, cy, 9, 60, 12, start=12)
    cracks(s, cx, cy, 6, 30, 13, ramp=EMBER, value=4.2, start=9)
    s.light(cx, cy, 92, 3.0, RUDDY, .3)
    # The Bad-Air Drift: something heavy and yellow lies along its floor.
    for x in range(32 * TILE, 37 * TILE):
        for y in range(45 * TILE, 50 * TILE):
            lies = vnoise(x, y * 1.8, 30, 141) * .6 + (y / TILE - 45) / 5 * .5 - .34
            if lies > 0:
                s.film[x, y] = SOUR, min(.24, floor(lies * 14 + bayer(x, y)) / 40)
    s.light(34.5 * TILE, 48.6 * TILE, 60, .9, SOUR, .16)
    refuge(s)
    lamp_posts(s, M.WORKINGS_LAMPS)
    crystal_lights(s)
    s.light((L.STAIR_UP[0] + 1) * TILE, (L.STAIR_UP[1] + 1) * TILE, 52, 1.8, GHOST, .14)
    s.light((L.DOOR[0] + 1) * TILE, (L.DOOR[1] + 1.8) * TILE, 74, 2.6, ICY, .24)              # the Selvar door
    boulders(s, ((4.5 * TILE, 66.2 * TILE, 3.4), (5.3 * TILE, 66.5 * TILE, 2.2), (8.4 * TILE, 57.6 * TILE, 2.6), (36.5 * TILE, 49.3 * TILE, 3), (4.6 * TILE, 75.3 * TILE, 3.6)))
    return s


def pump(s, x, foot):
    """The Sump's old pump, bolted to the wall: a barrel, its long handle, and the pipe down into the water."""
    x, foot = int(x), int(foot)
    for y in range(foot - 22, foot + 1):
        for n in range(-4, 5):
            if n * n <= 14:
                band = (y - foot) % 8 == 0
                s.paint(x + n, y, IRON, .3 if abs(n) == 3 and not band else 4.4 - n * .6 - band * 1.2 + (ihash(x + n, y, 151) - .5) * .6)
        s.shade_at(x + 5, y, -1.6)
    for n in range(15):                                              # the handle, let fall
        for k in range(2):
            s.paint(x + 4 + n, foot - 19 + n // 2 + k, WOOD, 4.4 - k * 1.6)
    for y in range(foot - 14, foot + 26):                            # the pipe
        for n in range(3):
            if s.is_floor(x - 7, y) or y < foot:
                s.paint(x - 8 + n, y, IRON, 3.8 - n * 1.0 - (y % 9 == 0) * 1.4)
    for n in range(-7, 0):
        s.paint(x + n, foot - 14, IRON, 3.6)
        s.paint(x + n, foot - 13, IRON, 2.0)


def refuge(s):
    """Crew Refuge: four blankets laid out along the far wall. They have been in here a while."""
    cloth = {28.5: (WOOD, 1.0), 30.6: (FACE, 3.0), 33.0: (EMBER, -.2), 35.0: (WOOD, .4)}
    for left, (ramp, tone) in cloth.items():
        for Y in range(int(65 * TILE) + 2, int(66 * TILE) - 2):
            for X in range(int(left * TILE), int(left * TILE) + 25):
                v = Y - 65 * TILE - 2
                edge = v in (0, 11) or X in (int(left * TILE), int(left * TILE) + 24)
                roll = X - int(left * TILE) < 6                      # rolled at the head for a pillow
                s.paint(X, Y, ramp, 0 if edge else tone + (1.0 if roll else 0) + (v % 4 == 1) * .6 + (ihash(X // 3, Y // 3, 161) - .5) * .5)
            s.shade_at(int(left * TILE) + 25, Y, -1.4)


def main(folder=OUT):
    pygame.init()
    from Caldrona_Lite import CavernInstance
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    pygame.image.save(excavation(frozenset(CavernInstance().public_floor)).finish(), str(folder / "cover.png"))
    pygame.image.save(lower_workings().finish(), str(folder / "workings.png"))
    pygame.image.save(beam(), str(folder / "beam.png"))
    for frame in range(M.LAMP_FRAMES):
        pygame.image.save(lamp(frame), str(folder / f"lamp-{frame}.png"))
    for name, picture in (("cart-loaded", cart("shale")), ("cart-ore", cart("ore")), ("broken-prop", broken_prop()),
                          ("tools", dropped_tools()), ("ledger-lamp", ledger_lamp())):
        pygame.image.save(picture, str(folder / f"{name}.png"))


if __name__ == "__main__":
    main(*sys.argv[1:])
