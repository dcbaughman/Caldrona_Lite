"""The look of the mine over the cave's own tiles: the excavation, Astral Hollow and the Lower Workings.

    python prepare_mine.py                  writes assets/mine/ (mine_look.py lays it)

    cover.png       the excavation and Astral Hollow, 84 x 36 tiles, see-through
    workings.png    the Lower Workings, 44 x 40 tiles from row 40, see-through
    beam.png        the beam over a shaft's mouth, which the party walks under
    lamp-0..3.png   a miner's lamp, flickering: small, and hung only where somebody was working
    cart-loaded.png, cart-ore.png, tools.png, broken-prop.png, ledger-lamp.png
                    what the diggers left behind (cave_story.SIGNS says what each one tells)
    lockbox-closed.png, lockbox-open.png
                    the box things are found in, here and everywhere else

It is done the way the lair is (prepare_depths.py): the game lays the cave's tiles, and this goes over them,
black to darken what the lanterns don't reach and a little colour where they do. Props are painted in steps
of the lair's own material ramps, with the cave's own timber and iron (cave_paint.py), then lit. Nothing has a
black line round it: a thing has a lit side and a side in shade, and sits in the floor's own broken rock.
Three rules keep it clean:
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
import cave_paint as P
from prepare_depths import AMBER, EMBER, FACE, GHOST, ICE, ICY, IRON, ROCK, SILK, WOOD, bayer, ihash, shade
from prepare_depths import RAMPS as LAIR_RAMPS
from prepare_woods import smooth as vnoise

TILE = 16
OUT = Path(__file__).resolve().parent / "assets" / "mine"
RUDDY, SOUR = (255, 96, 44), (150, 176, 70)
RUSSET, WORN, RUST, STEEL = range(len(LAIR_RAMPS), len(LAIR_RAMPS) + 4)   # two more woods, what comes off the iron, and the lockbox
RAMPS = tuple({WOOD: P.TIMBER, IRON: P.IRONWORK}.get(n, r) for n, r in enumerate(LAIR_RAMPS)) + (P.RUSSET, P.WORN, P.RUST, P.STEEL)
WORKED = {WOOD, IRON, RUSSET, WORN, RUST, STEEL}        # sawn and forged: painted in clean flat steps, not broken up like the rock
WATER = ((12, 18, 40), (18, 28, 58), (28, 44, 84), (44, 68, 118), (84, 120, 172), (150, 190, 226))


def fbm(x, y, cell, seed):
    return vnoise(x, y, cell, seed) * .57 + vnoise(x, y, cell / 2, seed + 1) * .29 + vnoise(x, y, cell / 4, seed + 2) * .14


def wood(along, across, seed=0):
    """Which of the three woods shows at this spot of a baulk: they run into each other in long soft patches."""
    drift = vnoise(along, across * 5 + seed * 31, 17, 300 + seed) + (ihash(along // 3, across, 301 + seed) - .5) * .1
    return RUSSET if drift > .64 else WORN if drift < .32 else WOOD


def grain(along, across, seed=0):
    """The run of the wood, in steps: long faint streaks, and a knot here and there."""
    return (vnoise(along, across * 9 + seed * 17, 9, 310 + seed) - .5) * 1.1 - (ihash(along // 3, across // 2, 311 + seed) > .955) * 1.1


class Sheet:
    """One picture being painted: what each pixel is, the props on it, and the lights."""

    def __init__(self, box, floor_tiles, rooms, dim):
        self.box, self.floor, self.dim = box, floor_tiles, dim
        self.x0, self.y0 = box[0] * TILE, box[1] * TILE
        self.w, self.h = (box[2] - box[0]) * TILE, (box[3] - box[1]) * TILE
        self.rooms = rooms                                         # [(tiles, how bright it is out of the lanterns' reach)]
        self.prop, self.film, self.shadow, self.lights = {}, {}, {}, []
        self.water = set()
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
                            rough = .5 if prop[0] in WORKED else bayer(x, y)
                            c = ramp[max(0, min(len(ramp) - 1, floor(prop[1] + steps * .8 + rough)))]
                            if colour:
                                k = tint if prop[0] in WORKED else floor(tint * 10 + bayer(x + 1, y + 2)) / 10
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
        chip = ihash(X // 2, Y, 48)
        gone = ihash(tie, seed, 41) > .93
        if rail:
            lit = off * (uy if abs(uy) > abs(ux) else -ux) > 0      # the rail nearer the light
            rusty = vnoise(i, off + seed * 9, 11, 42) > .7            # worn bright by the wheels, but for the odd rusted length
            s.paint(X, Y, RUST if rusty else IRON, 3.9 + lit * .7)
        elif i % 7 < 3 and abs(off) < 7.2 + (ihash(tie, seed, 43) - .5) * 1.6 and not gone:
            worn = abs(off) > 6                                    # trodden into the floor at its ends
            s.paint(X, Y, (WOOD, RUSSET, WORN)[int(ihash(tie, seed, 44) * 3)], 3.5 - (i % 7) * .75 - worn * .5 + (ihash(X // 2, Y // 2, 45) - .5) * .5)
        elif abs(off) < 9.4 and chip > .9 + abs(off) * .005:         # the crushed rock they are bedded in
            s.paint(X, Y, ROCK, 5.2 + (chip - .9) * 14)
        elif abs(off) < 9 - vnoise(X, Y, 5, 45) * 2.5:
            s.shade_at(X, Y, -.55 - (ihash(X, Y, 46) > .7) * .5)
        if (rail or i % 7 < 3 and not gone) and abs(off) < 8 and (X + 1, Y + 1) not in s.prop:
            s.shade_at(X + 1, Y + 1, -1.1)
    if end:
        x, y = line[-1]
        for n in range(-9, 10):
            for k in range(4):
                if s.is_floor(x + n, y - 3 + k):
                    s.paint(x + n, y - 3 + k, wood(int(x) + n, k, 47), 4.6 - k * .95 + grain(int(x) + n, k, 47) * .6 - (n in (-9, 9)) * .7)
                    s.shade_at(x + n + 1, y + 1, -1.4)
                    s.shade_at(x + n + 1, y + 2, -.7)


# --- timber, water, rock -----------------------------------------------------------------------------------
def footing(s, x, foot, wide, seed=0):
    """The broken rock packed round the foot of whatever has been stood in the floor."""
    for n in range(3):
        cx = x + (n - 1) * wide * .62 + (ihash(n, seed, 320) - .5) * 2
        r = 1.5 + ihash(n, seed, 321) * 1.1
        for Y in range(int(foot - r), int(foot + r) + 1):
            for X in range(int(cx - r * 1.4), int(cx + r * 1.4) + 1):
                if hypot((X + .5 - cx) / 1.4, Y + .5 - foot) < r:
                    s.paint(X, Y, ROCK, 5.4 - (X - cx) / r * .9 - (Y - foot) / r * 1.5)
        s.shade_at(cx + r, foot + r, -1.3)


def post(s, x, top, foot, wide=5, lean=0.0, seed=0, tone=4.7):
    """An upright prop against the rock: lit down its left side, rounding away into the dark on its right."""
    for y in range(int(top), int(foot)):
        shift = round((foot - y) * lean)
        for n in range(-1, wide + 1):
            t = (n + 1) / (wide + 1)
            value = tone - t * t * 2.7 - (n == -1) * .5 + grain(y, n, seed) * .8 + (.7 if y - top < 2 else 0)
            damp = max(0, 4 - (foot - y)) * .35                      # it has stood in the wet a long time
            s.paint(x + n + shift, y, wood(y, n, seed), value - damp)
        s.shade_at(x + wide + 1 + shift, y, -1.5)
        s.shade_at(x + wide + 2 + shift, y, -.7)
    footing(s, x + wide / 2, foot, wide, seed)


def cap(s, x0, x1, y, thick=5, seed=0):
    """A beam along the wall, over the posts."""
    for x in range(int(x0), int(x1)):
        for n in range(-1, thick + 1):
            t = (n + 1) / (thick + 1)
            s.paint(x, y + n, wood(x, n, 61 + seed), 4.9 - t * t * 3.0 + grain(x, n, 61 + seed) * .8 - (x == int(x1) - 1) * 1.1)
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

    def dot(x, y, ramp, value):
        out.set_at((x, y), (*RAMPS[ramp][max(0, min(6, floor(value + .5 + (bayer(x, y) - .5) * .3)))], 255))

    for x in range(w):
        for y in range(8):
            t = y / 7
            value = 4.0 - t * t * 2.9 + grain(x, y, 91) * .8 - (x == w - 1) * 1.0 - (x == 0 and y in (0, 7)) * .8
            if x % 23 == 11 and 0 < y < 7:                            # the adze has left its mark every so often
                value -= .6
            dot(x, y, wood(x, y, 91), value)
        for y, deep in ((8, 96), (9, 48)):                          # and it throws a shade on whatever is under it
            out.set_at((x, y), (12, 9, 24, deep))
    for side in (0, 1):
        for n in range(7):                                         # a knee at each corner
            for k in range(7 - n):
                x = M.PORTAL_REACH + n if side == 0 else w - 1 - M.PORTAL_REACH - n
                dot(x, 8 + k, RUSSET, 2.6 - side * .5 - (k == 6 - n) * 1.1 - (k == 0) * .7)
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
    s.water.update(deep)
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
            s.paint(x, y + k, wood(i, k, 81 + seed), 3.5 - (k + 1) / (thick + 1) * 2.2 + grain(i, k, 81 + seed) * .5)
        s.shade_at(x + 1, y + thick + 1, -1.4)


def lamp_posts(s, spots):
    """A post let into the rock with a buttress to either side of its foot, a short arm strapped across its
    head, and a lamp hung from the arm (the lamp is its own picture, so that it can flicker)."""
    for n, (tx, ty) in enumerate(spots):
        x, foot = (tx + .5) * TILE, ty * TILE
        brace(s, x - 11, foot - 2, x - 2, foot - 15, seed=n)
        brace(s, x + 12, foot - 2, x + 3, foot - 15, seed=n + 9)
        post(s, x - 2, foot - 29, foot, wide=4, seed=40 + n, tone=4.1)
        for X in range(int(x) - 5, int(x) + 11):                       # the arm
            for k in range(-1, 4):
                s.paint(X, foot - 28 + k, wood(X, k, 62 + n), 4.4 - (k + 1) * .8 + grain(X, k, 62 + n) * .5 - (X == int(x) + 10) * .9)
        for k in range(5):                                             # and the iron strap that holds it
            s.paint(x - 3 + k, foot - 25, IRON, 3.6 - k * .4)
            s.paint(x - 3 + k, foot - 24, IRON, 1.6)
        lx, ly = x + M.LAMP_OFF[0], foot + M.LAMP_OFF[1] + 7
        s.light(lx, ly + 10, 96, 2.7, AMBER, .16)
        s.light(lx, ly, 24, 1.1, AMBER, .22)


def lamp(frame):
    """A miner's lamp, eight pixels wide: a ring, a cap, glass with a flame in it, a base. Its iron is lit by its own
    flame and by nothing else, so it goes off into the dark at the top."""
    flame = ((3, 4, 1), (4, 4, 1), (3, 3, 2), (4, 5, 1))[frame]
    out = pygame.Surface((9, 14), pygame.SRCALPHA)
    art = ("...bba...", "...b.a...", "...cba...", "..cdcba..", ".cddcbba.", ".cgggggb.", ".dghhhgb.", ".dghhhgb.", ".cgggggb.", ".cdedcba.", ".abbbbaa.")
    iron = P.IRONWORK
    paint = {"a": iron[1], "b": iron[2], "c": iron[3], "d": P.mix(iron[4], AMBER, .25), "e": P.mix(iron[5], AMBER, .35),
             "g": (118, 60, 44), "h": (164, 88, 48)}
    for y, row in enumerate(art):
        for x, ch in enumerate(row):
            if ch in paint:
                out.set_at((x, y), (*paint[ch], 255))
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


def rope(s, x, y, long=10):
    """A coil of rope hung on the rock over a peg, its end left dangling."""
    x, y = int(x), int(y)
    for turn, (rx, ry) in enumerate(((3.0, long / 2), (1.9, long / 2 - 1.2))):
        for i in range(int(long * 4)):
            a = i / (long * 4) * 2 * pi
            X, Y = int(x + .5 + cos(a) * rx), int(y + long / 2 + sin(a) * ry)
            s.paint(X, Y, WORN, 4.9 - turn * .7 - (X + Y) % 3 * .8 - cos(a) * .5)       # laid in strands
            s.shade_at(X + 1, Y + 1, -1.5)
    for n in range(3):
        s.paint(x + 2 + n // 2, y + long - 1 + n, WORN, 4.2 - n % 3 * .8)
    for n in range(3):
        s.paint(x - 1 + n, y - 1, WOOD, 5.2 - n)


# --- what the diggers left behind ------------------------------------------------------------------------------
class Thing:
    """A small thing being drawn on its own picture, in the same materials as the sheets."""

    def __init__(self, w, h, dim=0.0):
        self.w, self.h, self.dim = w, h, dim
        self.out = pygame.Surface((w, h), pygame.SRCALPHA)

    def dot(self, x, y, ramp, value):
        x, y = int(x), int(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            c, rough = RAMPS[ramp], .5 + (bayer(x, y) - .5) * (.3 if ramp in WORKED else .8)
            self.out.set_at((x, y), (*c[max(0, min(len(c) - 1, floor(value - self.dim + rough)))], 255))

    def ink(self, x, y, colour):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.out.set_at((int(x), int(y)), (*colour, 255))

    def baulk(self, x0, y0, x1, y1, thick, tone=4.6, seed=0, split=(False, False)):
        """A squared timber from one spot to another, lit along its upper side. split: its ends are splinters."""
        n = int(max(abs(x1 - x0), abs(y1 - y0)))
        for i in range(n + 1):
            x, y = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n
            for k in range(thick):
                torn = (split[0] and i < 1 + ihash(k, seed, 331) * 3) or (split[1] and n - i < 1 + ihash(k, seed, 332) * 3)
                if not torn:
                    self.dot(x, y + k, wood(i, k, seed), tone - k * 2.7 / thick + grain(i, k, seed) * .6 + (i in (0, n)) * .4)

    def rock(self, cx, cy, r, tone=5.6):
        for y in range(int(cy - r) - 1, int(cy + r) + 2):
            for x in range(int(cx - r * 1.25) - 1, int(cx + r * 1.25) + 2):
                dx, dy = (x + .5 - cx) / r / 1.25, (y + .5 - cy) / r
                if hypot(dx, dy) < 1:
                    self.dot(x, y, ROCK, tone - dx * 1.2 - dy * 1.7)

    def done(self, foot, **edge):
        return P.grounded(P.formed(self.out, **edge), foot)


def cart(load):
    """A mine cart across its rails, seen a little from above: an iron-strapped tub of planks that narrows to
    its frame, two spoked wheels, and its load. "shale" is heaped and the side is raked by something's claws;
    "ore" is half empty, and a tally paper is pinned to it with lines struck out."""
    w, h = 36, 25
    s = Thing(w, h, dim=.7)
    dot = s.dot

    for y in range(19, 21):                                              # the frame, and its buffers
        for x in range(3, 31):
            dot(x, y, IRON, 3.6 if y == 19 else 2.0)
    for cx in (9.5, 24.5):                                               # wheels
        for y in range(16, 25):
            for x in range(int(cx) - 5, int(cx) + 6):
                d = hypot(x + .5 - cx, y + .5 - 20.8)
                if d < 3.9:
                    spoke = abs((x + .5 - cx) * (y + .5 - 20.8)) < 1.2
                    turned = (x + .5 - cx + y + .5 - 20.8) * .28          # which way that bit of the rim faces
                    dot(x, y, IRON, 4.3 - turned if d > 2.75 else 4.4 if d < 1.1 else 3.4 if spoke else 1.0)
    top, foot = 8, 19
    for y in range(top, foot):                                           # the near side, narrowing downwards
        t = (y - top) / (foot - top)
        left, right = 2 + t * 3.5, 32 - t * 3.5
        for x in range(int(left), int(right)):
            plank, across = divmod(y - top, 4)
            value = 4.9 - plank * .35 - (x - left) / (right - left) * 1.3 + grain(x, across, 191 + plank) * .8
            value += .4 if across == 0 else -1.1 if across == 3 else 0       # each plank's own lit edge, and the gap under it
            strap = int(x) in (8, 9, 24, 25)
            dot(x, y, IRON if strap else wood(x, across, 191 + plank), (4.6 - (x in (9, 25)) * 1.3 - t) if strap else value)
            if strap and (y - top) % 5 == 2:
                dot(x, y, IRON, 5.8)
    for x in range(1, 33):                                               # the rim, and the dark inside it
        dot(x, top - 1, IRON, 5.6 - x * .06)
        dot(x, top, IRON, 2.8)
    for y in range(4, top - 1):
        inset = (top - 2 - y) * .5
        for x in range(int(3 + inset), int(31 - inset)):
            dot(x, y, WOOD, 1.3 if y > 4 else 3.4)
    rng = random.Random(7 if load == "shale" else 8)
    full = 4.5 if load == "shale" else 1.5
    lumps = sorted(((17 + rng.uniform(-12.5, 12.5), rng.random()) for _ in range(58)), key=lambda l: abs(l[0] - 17), reverse=True)
    for lx, pick in lumps:                                               # what it carries
        height = full * max(0, 1 - ((lx - 17) / 15) ** 2)
        ly, r = 7 - (height + 1) * rng.uniform(.1, 1), rng.uniform(1.6, 2.5)
        ramp = EMBER if load == "ore" and pick > .78 else ROCK
        for y in range(int(ly - r), int(ly + r) + 2):
            for x in range(int(lx - r), int(lx + r) + 2):
                d = hypot(x + .5 - lx, y + .5 - ly) / r
                if d < 1 and y < top - 1 and 2 < x < 32:
                    value = 7.4 - (x - lx) / r * 1.4 - (y - ly) / r * 1.9 - (d > .8) * .9
                    dot(x, y, ramp, value * .5 if ramp == EMBER else value)
    if load == "shale":                                                  # four claws, dragged down across the planks
        for n in range(4):
            for i in range(7):
                x, y = 12 + n * 3 + i * .45, 10 + i + (n % 2)
                dot(x, y, WOOD, 1.4)
                dot(int(x) + 1, y, WOOD, 5.6)
    else:
        for y in range(10, 18):
            for x in range(14, 21):
                struck = y in (12, 14, 16) and 14 < x < 20
                s.ink(x, y, (128, 74, 74) if struck else (188, 172, 152) if x < 20 and y < 17 else (134, 116, 112))
        s.ink(17, 10, (176, 70, 56))
    return s.done(21)


def broken_prop():
    """A pit prop burst from below: a splintered stump, the length it held thrown down beside it, and the floor
    heaved up round its foot."""
    s = Thing(30, 24, dim=.8)
    s.baulk(12, 17, 27, 18, 5, seed=401, split=(True, False))              # the rest of it, thrown clear
    for k in range(5):                                                   # its sawn end
        s.dot(27, 18 + k, WORN, 4.6 - k * .5)
    for x in range(6, 12):                                               # the stump, its top all splinters
        top = (7, 4, 8, 3, 6, 9)[x - 6]
        for y in range(top, 21):
            fresh = max(0, 3 - (y - top)) * .45                             # pale where it tore
            s.dot(x, y, wood(y, x - 6, 402), 4.9 - ((x - 6) / 5) ** 2 * 2.7 + grain(y, x - 6, 402) * .8 + fresh)
    for cx, cy, r in ((3.2, 21, 2.3), (14, 21.8, 1.7), (5.6, 21.9, 1.6), (10.4, 21.4, 2.4)):
        s.rock(cx, cy, r)
    return s.done(16)


def dropped_tools():
    """A pick let fall across the brace that snapped. The pick is as long as the one who dropped it is wide."""
    s = Thing(22, 15, dim=.3)
    s.baulk(0, 9, 11, 10, 4, seed=418, split=(False, True))                # the brace, in two halves that no longer meet
    s.baulk(12, 12, 20, 9, 4, seed=423, split=(True, False))
    under = s.out.copy()
    pick = Thing(22, 15, dim=.3)
    for row, line in enumerate(("..hhss......", "...hsssm....", ".......sm...", "......wWsm..", ".....wW..sm.", "....wW...sm.", "...wW....sm.", "..wW.....h..",
                                ".wW.........", "wW..........")):
        for col, ch in enumerate(line):
            if ch != ".":
                pick.dot(5 + col, 1 + row, WOOD if ch in "wW" else IRON, {"h": 6, "s": 4.8, "m": 2.9, "w": 5.2, "W": 3.0}[ch])
    s.out = under
    for y in range(14):                                                  # the pick's shade, on the timber under it
        for x in range(21):
            if pick.out.get_at((x, y))[3] and not pick.out.get_at((x + 1, y + 1))[3]:
                c = s.out.get_at((x + 1, y + 1))
                s.out.set_at((x + 1, y + 1), (*P.mix(c, P.DUSK, .55), 255) if c[3] == 255 else (12, 9, 24, 104))
    P.grounded(P.formed(s.out), 8)
    s.out.blit(pick.out, (0, 0))
    return s.out


def ledger_lamp():
    """The shift boss's table: a powder box turned over, with his lamp on it still alight and the ledger open beside it."""
    s = Thing(22, 20, dim=.2)
    for x in range(1, 19):                                               # the top of the box, seen from a little above
        for y in range(10, 14):
            s.dot(x, y, wood(x, y - 10, 421), 5.3 - (x - 1) * .05 - (y == 10) * .4 + grain(x, y - 10, 421) * .5)
    for x in range(1, 19):                                               # and its side: two boards, nailed at the corners
        for y in range(14, 19):
            board, across = divmod(y - 14, 3)
            value = 3.6 - (x - 1) * .06 - (across == 2) * .9 + grain(x, across, 422 + board) * .6 - (y == 14) * .5
            s.dot(x, y, wood(x, across, 422 + board), value - (x in (3, 16)) * .8)
    P.formed(s.out)
    for y in range(9, 13):                                               # two pages and the fold between them
        for x in range(10, 18):
            page = (204, 184, 150) if x < 14 else (184, 164, 138)
            line = y in (10, 12) and x not in (10, 13, 14, 17)
            s.ink(x, y, (150, 128, 112) if line else (122, 98, 88) if x == 14 else page)
    for x in range(10, 18):
        s.ink(x, 13, (92, 62, 62))
    for x in range(2, 10):                                               # the lamp's light on the wood
        s.ink(x, 12, P.mix(s.out.get_at((x, 12)), AMBER, .4))
        s.ink(x, 13, P.mix(s.out.get_at((x, 13)), AMBER, .25))
    s.out.blit(lamp(2), (1, 1))
    return P.grounded(s.out, 16)


def lockbox(opened):
    """The mine's lockbox, dead square to whoever is about to open it: a riveted iron box with a pale latch. The game
    sets the same one down wherever there is something to be found. It has a lit lid and a shaded foot and no line round it."""
    shut = (".4555555554.", "444444444443", "33333LL33332", "54444LL44443", "11111ll11111", "333333333332", "353333333352", "222222222221")
    wide = (".4444444443.", "33333LL33332", "22222ll22221", "2i00000000i1", "2i00000000i1", "2i01100110i1", "55555LL55554", "33333ll33332",
            "353333333352", "222222222221")
    s = Thing(16, 16)
    rows = wide if opened else shut
    for y, line in enumerate(rows, 14 - len(rows)):
        for x, ch in enumerate(line, 2):
            if ch != ".":
                s.dot(x, y, WORN if ch in "Ll" else STEEL, {"L": 5.8, "l": 4.4, "i": 1.6}.get(ch) or int(ch))
    return P.grounded(s.out, 12)


def danger_board(kind="mouth"):
    """Split pit planks, marked in red ochre. The last one doubles as a tally."""
    s = Thing(18, 20)
    seed = {"mouth": 5, "bend": 9, "fire": 14, "rope": 19}[kind]
    for y in range(1, 18):
        for x in range(7, 10):
            s.dot(x, y, WOOD, (3.6, 2.7, 1.4)[x-7] - (y < 13))
    for y in range(9):
        for x in range(1, 16):
            if (x in (1, 15) and ihash(x, y, seed) < .32) or (kind == "fire" and x-y > 12):
                continue
            v = (4.5, 3.4, 3, 2.7, 1.2, 3.8, 3.1, 2.6, 1.6)[y]
            v += grain(x, y, seed) - .05*x
            if kind == "fire" and x > 9:
                v -= (x-9)*.32
            row = y + 2 + (kind == "bend" and x > 9)
            s.dot(x, row, wood(x, y, seed), v)
            if 1 <= y <= 7:
                if kind == "rope":
                    if x in (5, 7, 9, 11) and 2 <= y <= 6:
                        s.ink(x, row, (157, 134, 115) if y != 4 else (101, 85, 84))
                elif abs(x-8) in (abs(y-4), abs(y-4)+1):
                    s.ink(x, row, (105, 46, 46) if y == 4 else
                          (188, 80, 54) if (x+y) % 3 else (150, 57, 46))
    for x in (3, 13):
        y = 4 + (kind == "bend" and x > 9)
        s.dot(x, y+1, IRON, 1)
        s.dot(x, y, STEEL, 4)
    # A rag tied round the post matches the marks further along the drift.
    for y in (12, 13):
        for x in range(6, 11):
            s.ink(x, y, (152, 60, 46) if y == 12 else (91, 39, 46))
    for i in range(4):
        s.ink(10+i, 13+i//2, (130, 52, 46))
    s.rock(6, 17, 1.7, 3.8)
    s.rock(10, 17, 1.3, 3.3)
    return s.done(16, lit=.09)


def signal_rope(pull):
    """A pit rope over an iron roller. The red whipping moves with the line."""
    s = Thing(16, 26)
    for x in range(1, 10):
        for y in range(4, 8):
            s.dot(x, y, STEEL, (4, 5, 2, 1)[y-4])
    for y in range(2, 23):
        x = 7 + round(sin((y-2)*pi/21) * (3-pull))
        for k in range(3):
            s.dot(x+k, y, WOOD, (5.9, 4.8, 2.2)[k] - (y+k)%3*.65)
        if y in range(9+pull*2, 12+pull*2):
            for k, color in enumerate(((253, 173, 92), (220, 66, 43), (158, 45, 35), (93, 37, 43))):
                s.ink(x+k, y, color)
    for x in range(5, 12):
        for y in range(1, 8):
            if hypot(x-8, y-4) < 3.4:
                s.dot(x, y, IRON, 5-(x+y-8)*.6 if hypot(x-8, y-4)>1.5 else 2)
    return s.out


def survey_sheet():
    s = Thing(20, 16)
    for y in (4, 8, 12):
        s.baulk(1, y, 17, y, 4, 4.8, seed=y)
    for y in range(2, 11):
        for x in range(4, 15):
            if x + y < 8:
                continue
            s.ink(x, y, (169, 132, 95) if x == 9 or y == 6 else (239, 212, 155))
    for i in range(4):
        for k in range(3):
            s.dot(5 + i + k, 8-i, ROCK, 2)
    s.baulk(12, 2, 15, 5, 2, 2)
    return s.done(13)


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
    timbering(s, 59, 72, 3, gap=4, seed=35)
    timbering(s, 53, 55, 13, gap=2, seed=31)
    for x, y in ((57, 10), (62, 5), (71, 4), (78, 4)):
        cracks(s, x*TILE, y*TILE, 6, 32, x)
        cracks(s, x*TILE, y*TILE, 3, 20, x, ramp=EMBER, value=3.8)
        s.light(x*TILE, y*TILE, 54, 1.5, RUDDY, .32)
    rope(s, 79*TILE, 2*TILE-20)
    lamp_posts(s, M.MINE_LAMPS)
    # The upper seam is where they were still cutting: ore as it came down, a pick stood against the face, rope.
    heap(s, 28.6 * TILE, 2 * TILE, 38, 13, ICE, 1)
    heap(s, 34.6 * TILE, 2 * TILE, 22, 9, ICE, 2)
    leaning_pick(s, 30.1 * TILE, 2 * TILE - 1)
    rope(s, 31.1 * TILE, 2 * TILE - 22)
    # The lower room is where it was sorted: shale to one side, what was worth keeping to the other.
    heap(s, 18.6 * TILE, 21 * TILE, 40, 12, ROCK, 3)
    heap(s, 21.4 * TILE, 21 * TILE, 18, 8, EMBER, 4)
    rope(s, 4 * TILE + 1, 3 * TILE - 22)
    crystal_lights(s)
    s.light(35.5 * TILE, 24.4 * TILE, 72, 2.4, AMBER, .22)            # the lantern left burning on the floor
    s.light(47.5 * TILE, 6.4 * TILE, 58, 2.2, ICY, .22)               # the shrine
    s.light(16.5 * TILE, 15.6 * TILE, 40, 1.4, AMBER, .18)
    s.light(78 * TILE, 4 * TILE, 68, 2.3, RUDDY, .42)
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
    way_back(s, 70 * TILE, 21 * TILE)


def way_back(s, left, top):
    """The way out of Astral Hollow, from inside: the far side of the iron gate, standing open in the south wall. A
    stone jamb to either side, the two leaves swung back flat against the wall, and the lamplight of the excavation
    coming in across the floor, so the way back shows from the stone."""
    for y in range(top, top + TILE):                                  # the sill, and the passage running off into the dark
        for x in range(left, left + TILE):
            n = y - top
            flags = (n % 6 == 5) or (x - left + n // 6 * 5) % 9 == 8
            s.paint(x, y, ROCK, 6.0 - n * .12 - flags * 1.5 - max(0, n - 11) * 1.1 + (ihash(x // 2, y // 2, 171) - .5) * .7)
    for side in (0, 1):
        jamb = left - 6 if side == 0 else left + TILE
        for y in range(top - 8, top + TILE):
            k = y - top + 8
            for n in range(6):
                value = 4.6 - n * .45 - side * .3 - max(0, k - 15) * .16 + (ihash(jamb + n, y, 172) - .5) * .4
                value += 1.0 - k * .3 if k < 3 else -1.6 if k in (3, 11, 19) else 0      # the cap, and its courses
                s.paint(jamb + n, y, IRON, value)
        leaf = jamb - 11 if side == 0 else jamb + 6
        for y in range(top - 5, top + TILE - 1):                      # an iron leaf: a rim, two bands and their rivets
            k = y - top + 5
            for n in range(11):
                rim = n in (0, 10) or k in (0, 19)
                value = 3.3 - n * .1 - k * .05 - (n == 5) * .8 - rim * .9
                if k in (4, 14):
                    value = 5.0 - n * .1 + (n in (2, 8)) * 1.0
                elif k in (5, 15):
                    value -= 1.3
                s.paint(leaf + n, y, IRON, value - .5)
        for x in range(leaf, leaf + 11):
            s.shade_at(x, top + TILE - 1, -1.6)
    for x in range(left - 17, left + TILE + 17):                      # all of it stands on the floor in its own shade
        s.shade_at(x, top - 9 if left - 6 <= x < left + TILE + 6 else top - 6, -.8)
    s.light(left + TILE / 2, top + 2, 60, 3.4, AMBER, .2)


# --- the Lower Workings -----------------------------------------------------------------------------------------
def lower_workings():
    room = dict(L.ROOM_TILES)
    s = Sheet(M.WORKINGS_BOX, frozenset(L.OPEN_FLOOR), (
        (L.OPEN_FLOOR, .52), (room["Stair Foot"], .66), (room["Bad-Air Drift"], .5), (room["Knocking Gallery"], .46),
        (room["Seal Hall"], .56), (room["Crew Refuge"], .7)), .5)
    # Timber Gallery: what it is named for, and the head of the track down to the cut.
    timbering(s, 18, 25, 45, gap=2, seed=25)
    rope(s, 21 * TILE + 3, 45 * TILE - 20)
    for n, (x, y) in enumerate(((23.3, 50.2), (23.5, 50.7), (23.2, 51.2))):      # spare props, laid down by the wall
        for X in range(int(x * TILE), int(x * TILE) + 36):
            for k in range(5):
                s.paint(X, y * TILE + k, wood(X, k, 121 + n), 4.7 - k * .72 + grain(X, k, 121 + n) * .8 + (X == int(x * TILE)) * .5)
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
                s.paint(x + n, y, RUST if ihash((x + n) // 2, y // 3, 152) > .86 else IRON, 3.9 - n * .55 - band * 1.0 + (ihash(x + n, y, 151) - .5) * .5)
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
    """Crew Refuge: four blankets laid out along the walls, clear of the door. They have been in here a while."""
    cloth = {(28.9, 65): (WOOD, 1.0), (34.9, 63): (FACE, 3.0), (33.4, 65): (EMBER, -.2), (35.15, 65): (WOOD, .4)}
    for (left, row), (ramp, tone) in cloth.items():
        for Y in range(row * TILE + 2, (row + 1) * TILE - 2):
            for X in range(int(left * TILE), int(left * TILE) + 25):
                v = Y - row * TILE - 2
                edge = v in (0, 11) or X in (int(left * TILE), int(left * TILE) + 24)
                roll = X - int(left * TILE) < 6                      # rolled at the head for a pillow
                s.paint(X, Y, ramp, tone + (1.0 if roll else 0) + (v % 4 == 1) * .6 + (ihash(X // 3, Y // 3, 161) - .5) * .5 - edge * (.5 if v == 0 else 1.1))
            s.shade_at(int(left * TILE) + 25, Y, -1.4)


def water_mask(sheet):
    """The exact shoreline, separate from the tint of gas and torchlight."""
    out = pygame.Surface((sheet.w, sheet.h), pygame.SRCALPHA)
    for x, y in sheet.water:
        out.set_at((x - sheet.x0, y - sheet.y0), (255, 255, 255, 255))
    return out


def main(folder=OUT):
    pygame.init()
    from Caldrona_Lite import CavernInstance
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    pygame.image.save(excavation(frozenset(CavernInstance().public_floor)).finish(), str(folder / "cover.png"))
    workings = lower_workings()
    pygame.image.save(workings.finish(), str(folder / "workings.png"))
    pygame.image.save(water_mask(workings), str(folder / "workings-water.png"))
    pygame.image.save(beam(), str(folder / "beam.png"))
    for frame in range(M.LAMP_FRAMES):
        pygame.image.save(lamp(frame), str(folder / f"lamp-{frame}.png"))
    for pull in range(4):
        pygame.image.save(signal_rope(pull), str(folder / f"signal-rope-{pull}.png"))
    for name, picture in (("cart-loaded", cart("shale")), ("cart-ore", cart("ore")), ("broken-prop", broken_prop()),
                          ("tools", dropped_tools()), ("ledger-lamp", ledger_lamp()),
                          ("danger", danger_board()), ("survey-sheet", survey_sheet()),
                          *((f"danger-{kind}", danger_board(kind)) for kind in ("bend", "fire", "rope")),
                          ("lockbox-closed", lockbox(False)), ("lockbox-open", lockbox(True))):
        pygame.image.save(picture, str(folder / f"{name}.png"))


if __name__ == "__main__":
    main(*sys.argv[1:])
