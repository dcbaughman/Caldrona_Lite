"""Draw the three astral stones afloat over their pedestals, each moved by its own energy.

    ondastela   the Wave Star. It rides a slow swell over a basin of water: a band of water rolls
                round it, and each time it sinks a ring spreads across the basin.
    noktakoro   the Heart of Night. It hangs still, then beats twice, and rests. Its cracks light
                with each beat, and in the rest it draws the dark in from round it.
    senbranka   Without Fracture. It barely moves at all. One unbroken ring turns round it with a
                single light on it, and motes rise from its plinth in straight lines.

Writes assets/stones/<name>.png: a strip of frames, each stones.SIZE, lit from the top left like
the rest of the world. The pedestal stands on the frame's bottom edge and keeps within its own tile, and the
stone rides more than a tile above it, so anyone who walks behind shows through the gap.

Run with the project venv (pygame):  python prepare_stones.py [folder]
"""
from math import cos, exp, hypot, pi, sin
from pathlib import Path
import sys

import pygame

from prepare_town_tiles import BRONZE, INK, noise, put, ramp, surface
from stones import FRAMES, SIZE

OUT = Path(__file__).resolve().parent / "assets" / "stones"
W, H = SIZE
CX = W // 2
TAU = 2 * pi
BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))


def rgb(*colors):
    return tuple(tuple(int(c[i:i+2], 16) for i in (0, 2, 4)) for c in colors)


BLUE = rgb("0b1c4a", "123a8c", "1c5cc0", "3b86e6", "7cb8fa", "c4e6ff")
WATER = rgb("12304e", "1c4c74", "2f78a8", "58aed2", "9fe0ee", "e6fbff")
NIGHT = rgb("08070d", "14101f", "221a33", "362a4e", "50406e", "7a6698")
VIOLET = rgb("3a2468", "6238ac", "9560e0", "c8a0ff", "f2e4ff")
IVORY = rgb("77788c", "9c9caf", "c3c0c8", "e2dccf", "f5eeda", "fffdf2")
GOLD = rgb("8c6a34", "c49a50", "ecd08a", "fff4cc")
BASIN = rgb("1b2434", "2b394d", "415468", "5c7285", "8096a4", "a9bbc2")      # wave-worn slate
SHALE = rgb("110e1a", "1d182b", "2c253f", "3f3655", "56496e", "756789")
MARBLE = rgb("4a4a5c", "72717f", "9c9a9f", "c4bfb8", "e2dbcb", "f8f2e0")


def dither(x, y, amount):
    """True on a share of pixels, in the fixed 4 x 4 pattern of the old consoles."""
    return amount * 16 > BAYER[y % 4][x % 4] + .5


def join_rows(s):
    """Make the gaps in each row a hair short of clear (1 part in 255). Tk works out an outline for
    every separate run of pixels, and dithered light is thousands of them: a tenth of a second each."""
    for y in range(s.get_height()):
        drawn = [x for x in range(s.get_width()) if s.get_at((x, y))[3]]
        for x in range(drawn[0], drawn[-1]) if drawn else ():
            if not s.get_at((x, y))[3]:
                s.set_at((x, y), (0, 0, 0, 1))
    return s


def polygon(s, points, color, ox=0, oy=0):
    edges = list(zip(points, points[1:] + points[:1]))
    for y in range(int(min(p[1] for p in points)), int(max(p[1] for p in points)) + 1):
        scan = y + .5
        cross = sorted(x1 + (scan - y1) * (x2 - x1) / (y2 - y1)
                       for (x1, y1), (x2, y2) in edges if min(y1, y2) <= scan < max(y1, y2))
        for left, right in zip(cross[::2], cross[1::2]):
            for x in range(round(left), round(right)):
                put(s, x + ox, y + oy, color)


def gem(facets, marks=()):
    """A cut stone on its own small surface, with one ink rim round the outside."""
    s = surface(40, 40)
    for color, points in facets:
        polygon(s, points, color, 2, 2)
    for color, points in marks:
        for x, y in points:
            if s.get_at((x + 2, y + 2))[3]:
                put(s, x + 2, y + 2, color)
    rim = [(x, y) for y in range(40) for x in range(40) if not s.get_at((x, y))[3]
           and any(0 <= x+dx < 40 and 0 <= y+dy < 40 and s.get_at((x+dx, y+dy))[3] for dx, dy in ((1,0),(-1,0),(0,1),(0,-1)))]
    for spot in rim:
        s.set_at(spot, INK)
    return s


# --- pedestals ---------------------------------------------------------------------------------
def disc(s, cy, rx, ry, height, pal, lit=1.0, x0=CX):
    """A round slab seen from above and in front: its top face, then its side below."""
    for y in range(int(cy - ry), int(cy + ry + height) + 2):
        for x in range(x0 - rx - 1, x0 + rx + 2):
            u = (x + .5 - x0) / rx
            if abs(u) >= 1:
                continue
            edge = ry * (1 - u * u) ** .5
            v = (y + .5 - cy)
            grain = (noise(x, y, 7) - .5) * .5
            if abs(v) <= edge:
                rim = v < -edge + 1.2 or v > edge - 1.2
                put(s, x, y, ramp(pal, 3.3 - u * .5 + rim * .8 * lit + grain))
            elif 0 < v <= edge + height:
                last = v > edge + height - 1
                put(s, x, y, INK if last else ramp(pal, 2.4 - u * 1.7 - (u > .55) * .6 + (v < edge + 1.2) * .5 + grain))


def ground(s, rx, color, strength):
    """The shade it casts east, and the light it throws on the floor round its foot."""
    for y in range(H):
        for x in range(W):
            d = hypot((x + .5 - CX - 3) / rx, (y + .5 - (H - 5)) / 5)
            if d < 1:
                put(s, x, y, (20, 16, 34, 110))
    for y in range(H - 14, H):
        for x in range(W):
            d = hypot((x + .5 - CX) / (W / 2), (y + .5 - (H - 6)) / 7)
            if d < 1 and s.get_at((x, y))[3] == 0 and dither(x, y, (1 - d) * strength):
                put(s, x, y, (*color, 120))


def basin_pedestal(s, t):
    disc(s, H - 5, 13, 4, 2, BASIN)
    disc(s, H - 8, 8, 3, 3, BASIN)
    disc(s, H - 12, 13, 4.5, 3, BASIN, 1.3)
    # Water stands in the bowl. A ring runs out across it each time the stone comes down.
    for y in range(H - 17, H - 7):
        for x in range(CX - 12, CX + 12):
            d = hypot((x + .5 - CX) / 11, (y + .5 - (H - 12)) / 3.5)
            if d < 1:
                tone = 1.3 + .5 * (y < H - 13)
                for start in (.5, .72):
                    age = (t - start) % 1
                    if age < .55 and abs(d - age / .55) < .17:
                        tone = 4.6 - age * 4 if start == .5 else 3.4 - age * 3
                put(s, x, y, ramp(WATER, tone))


def shale_pedestal(s, beat):
    # Broken shale stands up out of the floor on both sides, leaning in toward the stone.
    for points, tone in ((((4, 63), (7, 47), (11, 40), (14, 50), (17, 63)), 2), (((7, 47), (11, 40), (12, 52), (9, 60)), 4),
                         (((W-4, 63), (W-6, 49), (W-11, 43), (W-14, 51), (W-18, 63)), 1), (((W-11, 43), (W-14, 51), (W-12, 60), (W-9, 52)), 3),
                         (((0, 63), (2, 55), (5, 52), (7, 63)), 1), (((W, 63), (W-2, 56), (W-4, 54), (W-7, 63)), 1)):
        polygon(s, points, SHALE[tone], 0, H - 64)
    disc(s, H - 6, 14, 4, 3, SHALE)
    disc(s, H - 12, 12, 4, 4, SHALE, .6)
    # Its cracks carry the beat down into the floor.
    glow = ramp(VIOLET, .3 + beat * 3.6)
    for points in (((-1, -9), (0, -8), (0, -7), (-1, -6), (-2, -5)), ((5, -10), (5, -9), (6, -8), (6, -7)),
                   ((-7, -10), (-8, -9), (-7, -8)), ((-2, -4), (-1, -3), (0, -3)), ((8, -4), (9, -3))):
        for x, y in points:
            put(s, CX + x, H + y, glow)


def plinth(s):
    disc(s, H - 5, 14, 4, 2, MARBLE, 1.4)
    disc(s, H - 8, 10, 3, 3, MARBLE, 1.2)
    disc(s, H - 12, 12, 4, 4, MARBLE, 1.6)
    for x in range(CX - 11, CX + 11):                       # one bronze band, without a join
        u = (x + .5 - CX) / 11.5
        put(s, x, round(H - 12 + 4 * (1 - u * u) ** .5 + 2), ramp(BRONZE, 4.3 - u * 1.9))
    for y in range(H - 16, H - 8):
        for x in range(CX - 9, CX + 9):
            d = hypot((x + .5 - CX) / 8, (y + .5 - (H - 12)) / 2.6)
            if d < 1:
                put(s, x, y, IVORY[5] if d < .55 else GOLD[2] if d > .82 else IVORY[4])


# --- the stones --------------------------------------------------------------------------------
def ondastela_gem():
    facets = ((BLUE[2], ((5, 4), (14, 0), (21, 6), (23, 12), (16, 21), (9, 25), (3, 21), (0, 12))),
              (BLUE[4], ((5, 4), (14, 0), (17, 4), (9, 8))), (BLUE[5], ((8, 3), (13, 1), (14, 3), (9, 5))),
              (BLUE[3], ((0, 12), (5, 4), (9, 8), (6, 15))), (BLUE[2], ((0, 12), (6, 15), (9, 25), (3, 21))),
              (BLUE[3], ((9, 8), (17, 4), (18, 13), (11, 18), (6, 15))),
              (BLUE[1], ((17, 4), (21, 6), (23, 12), (18, 13))), (BLUE[1], ((18, 13), (23, 12), (16, 21), (11, 18))),
              (BLUE[0], ((11, 18), (16, 21), (9, 25))), (BLUE[1], ((6, 15), (11, 18), (9, 25))))
    bronze = (((7, 6), (6, 7), (5, 8), (5, 9), (6, 10), (4, 13), (4, 14), (5, 15), (6, 17), (7, 18)),
              ((16, 5), (17, 6), (17, 7), (16, 8), (15, 8), (15, 7), (19, 9), (19, 10), (18, 11), (17, 12), (16, 14), (15, 15),
               (14, 16), (13, 15), (12, 16), (13, 17), (10, 19), (9, 20)))
    return gem(facets, ((BRONZE[3], bronze[0]), (BRONZE[2], bronze[1]), (BRONZE[5], ((6, 7), (17, 6), (13, 15), (4, 13)))))


def noktakoro_gem(beat):
    facets = ((NIGHT[1], ((0, 18), (4, 8), (10, 11), (13, 21), (7, 28), (2, 25))), (NIGHT[3], ((0, 18), (4, 8), (7, 15), (4, 21))),
              (NIGHT[0], ((7, 15), (10, 11), (13, 21), (7, 28))),
              (NIGHT[1], ((8, 16), (16, 0), (23, 5), (27, 16), (19, 30), (12, 26))), (NIGHT[3], ((8, 16), (16, 0), (18, 11), (14, 18))),
              (NIGHT[4], ((16, 0), (23, 5), (18, 11))), (NIGHT[2], ((18, 11), (23, 5), (27, 16), (20, 18))),
              (NIGHT[1], ((8, 16), (14, 18), (20, 18), (19, 30), (12, 26))), (NIGHT[0], ((20, 18), (27, 16), (19, 30))),
              (NIGHT[5], ((14, 5), (16, 1), (17, 5), (16, 8))))
    heart = ((14, 18), (15, 17), (16, 17), (17, 18), (18, 18), (19, 17), (13, 17), (12, 16), (16, 19), (16, 20), (17, 21), (17, 22), (16, 23),
             (17, 16), (18, 15), (18, 14), (11, 20), (12, 21), (21, 19), (22, 20), (5, 20), (6, 19), (7, 18), (6, 21), (6, 22))
    core = ((16, 17), (15, 18), (16, 18), (17, 17), (17, 18), (16, 19))
    return gem(facets, ((ramp(VIOLET, beat * 3.9), heart), (ramp(VIOLET, 1 + beat * 3.9), core)))


def senbranka_gem(glint):
    outline = ((4, 5), (9, 0), (14, 5), (15, 20), (9, 29), (3, 20))
    facets = ((IVORY[3], outline), (IVORY[5], ((4, 5), (9, 0), (9, 8), (7, 9))), (IVORY[3], ((9, 0), (14, 5), (11, 9), (9, 8))),
              (IVORY[4], ((4, 5), (7, 9), (7, 21), (3, 20))), (IVORY[5], ((7, 9), (9, 8), (11, 9), (11, 21), (9, 23), (7, 21))),
              (IVORY[2], ((11, 9), (14, 5), (15, 20), (11, 21))), (IVORY[3], ((3, 20), (7, 21), (9, 23), (9, 29))),
              (IVORY[1], ((9, 23), (11, 21), (15, 20), (9, 29))))
    # A single gleam slides down the whole stone. It meets no flaw, so it never breaks.
    shine = [(x, y) for y in range(30) for x in range(16) if abs(y - x * .5 - glint) < 1.6]
    return gem(facets, (((255, 255, 255), shine),))


def ring(s, cx, cy, rx, ry, wave, front, paint, steps=220):
    """Half of a ring round a stone: the back half is drawn before the stone, the front after."""
    for i in range(steps):
        a = TAU * i / steps
        if (sin(a) >= 0) != front:
            continue
        x, y = cx + rx * cos(a), cy + ry * sin(a) + wave(a)
        color = paint(a, int(x), int(y))
        if color:
            put(s, int(x), int(y), color)


def ondastela(f):
    t = f / FRAMES["ondastela"]
    s = surface(W, H)
    ground(s, 15, WATER[3], .5)
    basin_pedestal(s, t)
    rise = round(3 * cos(TAU * t))                       # up at the start, down in the bowl halfway
    top, cy = 12 - rise, 26 - rise

    def crest(a):
        return 2.6 * sin(2 * a - TAU * t) + 1.1 * sin(3 * a - 2 * TAU * t)

    def water(level):
        def paint(a, x, y):
            tone = level + 1.5 * sin(2 * a - TAU * t + .9) + (sin(a) > 0) * .7
            return ramp(WATER, tone) if tone > .9 else None
        return paint

    for front in (False, True):
        if front:
            s.blit(ondastela_gem(), (CX - 14, top - 2))
            flare = .5 + .5 * cos(TAU * t * 2)
            x, y = CX - 1, top + 12
            for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                put(s, x + dx, y + dy, (255, 255, 255) if not dx and not dy else WATER[5])
            for reach in range(2, 3 + round(flare * 2)):
                for dx, dy in ((reach, 0), (-reach, 0), (0, reach), (0, -reach)):
                    put(s, x + dx, y + dy, WATER[4])
        for lift, level in ((0, 2.9), (1, 1.9), (2, 1.2)):
            ring(s, CX, cy + 3 + lift, 19 - lift * .6, 5.5, crest, front, water(level))
    for i in range(5):                                   # spray thrown up as it comes down
        age = (t - .5 - i * .035) % 1
        if age < .34:
            u = age / .34
            put(s, CX + (i - 2) * (2 + u * 3.2), H - 14 - (9 + i % 2 * 4) * 4 * u * (1 - u), WATER[5 if u < .6 else 4])
    return s


def heartbeat(t):
    """Lub, dub, and a long rest."""
    return min(1, sum(size * exp(-((t - at) / .045) ** 2) for at, size in ((.12, 1), (.31, .72), (1.12, 1))))


def noktakoro(f):
    t = f / FRAMES["noktakoro"]
    beat = heartbeat(t)
    s = surface(W, H)
    ground(s, 17, VIOLET[1], .25 + .6 * beat)
    shale_pedestal(s, beat)
    cx, cy = CX, 27
    for y in range(4, 48):                               # the dark it gathers round itself
        for x in range(W):
            d = hypot((x + .5 - cx) / 23, (y + .5 - cy) / 21)
            if d < 1 and not s.get_at((x, y))[3] and dither(x, y, (1 - d) * (.95 - .55 * beat)):
                put(s, x, y, (*NIGHT[1], 190))
    for at, size in ((.12, 1), (.31, .72)):              # and the pulse it sends out
        age = (t - at) % 1
        if age < .24:
            u = age / .24
            ring(s, cx, cy, 13 + 13 * u, 14 + 9 * u, lambda a: 0, True, lambda a, x, y: ramp(VIOLET, 3.6 * size - 3 * u) if dither(x, y, 1.05 - u) else None)
            ring(s, cx, cy, 13 + 13 * u, 14 + 9 * u, lambda a: 0, False, lambda a, x, y: ramp(VIOLET, 3 * size - 3 * u) if dither(x, y, 1.05 - u) else None)
    for i in range(11):                                  # motes fall in toward it, faster as they near
        age = (t + i * .37) % 1
        r = 1 - age ** 1.8
        a = i * 2.399 + age * 2.6
        if r > .32:
            put(s, cx + 26 * r * cos(a), cy + 22 * r * sin(a), VIOLET[1 if r > .8 else 2 if r > .6 else 3])
    swell = 1 if beat > .55 else 0
    gem_at = (cx - 16, cy - 20 - swell)
    stone = noktakoro_gem(beat)
    for reach, tone in ((2, 0), (1, 2)):                 # light bleeding round its edge on the beat
        if beat > .2 * reach:
            glow = pygame.mask.from_surface(stone).to_surface(setcolor=ramp(VIOLET, tone + beat * 1.4), unsetcolor=(0, 0, 0, 0))
            for dx, dy in ((reach, 0), (-reach, 0), (0, reach), (0, -reach)):
                s.blit(glow, (gem_at[0] + dx, gem_at[1] + dy))
    s.blit(stone, gem_at)
    for i, (dx, dy) in enumerate(((-17, -9), (15, -12), (18, 5), (-15, 9))):   # splinters it will not let go
        pull = round(beat * 2)
        x, y = cx + dx - (pull if dx > 0 else -pull), cy + dy + round(1.2 * sin(TAU * (t + i * .27)))
        for ox, oy, tone in ((0, 0, 5), (1, 0, 3), (0, 1, 4), (1, 1, 2), (0, -1, 5), (1, 2, 1), (1, -1, 4), (0, 2, 2)):
            put(s, x + ox, y + oy, NIGHT[tone])
    return s


def senbranka(f):
    t = f / FRAMES["senbranka"]
    s = surface(W, H)
    ground(s, 16, IVORY[4], .6)
    plinth(s)
    cx, cy = CX, 26
    for y in range(0, H - 12):                           # a still column of light off the plinth
        for x in range(cx - 10, cx + 10):
            fade = (1 - abs(x + .5 - cx) / 10) * (.25 + .6 * y / (H - 12))
            if dither(x, y, fade * .75):
                put(s, x, y, (*GOLD[3], 70))
    for i in range(8):                                   # motes rise in straight lines
        age = (t + i * .125) % 1
        x, y = cx + (-9, 6, -4, 10, -11, 3, 8, -7)[i], H - 15 - age * 48
        if not s.get_at((x, max(0, int(y))))[3] or age > .05:
            put(s, x, y, IVORY[5] if age < .6 else GOLD[2])
    lift = 1 if .25 <= t < .75 else 0
    light = TAU * t

    def halo(a, x, y):
        away = abs((a - light + pi) % TAU - pi)
        return (255, 255, 255) if away < .16 else GOLD[3] if away < .55 else GOLD[2] if sin(a) > 0 else GOLD[1]

    ring(s, cx, cy, 19, 5.5, lambda a: 0, False, halo, 260)
    s.blit(senbranka_gem(t * 60 - 14), (cx - 11, cy - 17 - lift))
    ring(s, cx, cy, 19, 5.5, lambda a: 0, True, halo, 260)
    x, y = round(cx + 19 * cos(light)), round(cy + 5.5 * sin(light))
    if sin(light) > -.2:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            put(s, x + dx, y + dy, GOLD[3])
        put(s, x, y, (255, 255, 255))
    return s


DRAW = {"ondastela": ondastela, "noktakoro": noktakoro, "senbranka": senbranka}


def main(folder=OUT):
    pygame.init()
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for name, draw in DRAW.items():
        strip = surface(W * FRAMES[name], H)
        for f in range(FRAMES[name]):
            strip.blit(draw(f), (f * W, 0))
        pygame.image.save(join_rows(strip), str(folder / f"{name}.png"))


if __name__ == "__main__":
    main(*sys.argv[1:2])
