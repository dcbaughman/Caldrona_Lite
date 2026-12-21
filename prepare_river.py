"""Draw the river set: animated water with earth banks, a waterfall, a footbridge, rocks and plants.

Original art on the game's 16 px grid, lit from the top left like the town tiles, over the
overworld's own meadow. Everything moving loops in six frames. Writes into assets/river/:

    water-<frame>.png     256 x 256: column = corner mask (0-15), row = sub-tile (0-15) of a
                          seamless 64 x 64 texture, as in the town's ground sheets. A tile at
                          (x, y) uses row (y % 4) * 4 + x % 4.
    waterfall-<frame>.png 48 x 56: falls down three rows of cliff onto a river three tiles wide
    rock-<n>-<frame>.png  16 x 16, with the water breaking round it
    bridge-l|m|r.png      16 x 32: the deck is rows 8-23, with a rail behind and a shaded beam below
    reeds-<n>.png         16 x 24
    lily-<n>.png          16 x 16

Corner masks: bit 1 top-left, 2 top-right, 4 bottom-left, 8 bottom-right. Unlike the town's paving,
a corner is water only if all four tiles round it are river, so the banks stay inside the river's
own tiles and the grass beside them is whole. A river needs to be at least two tiles wide.

Run with the project venv (pygame):  python prepare_river.py [folder]
"""
from math import cos, hypot, pi, sin
from pathlib import Path
import random
import sys

import pygame

from prepare_town_tiles import INK, LEAF, SHADE, TUFT, WALL, WOOD, noise, put, ramp, surface

OUT = Path(__file__).resolve().parent / "assets" / "river"
FRAMES = 6
TEX = 64
# Deep to foam: cool slate blue-green, so it sits between the cliffs and the olive grass.
WATER = ((18, 34, 50), (28, 56, 74), (38, 75, 92), (54, 100, 112), (90, 143, 148), (152, 196, 192), (224, 240, 228))
EARTH = ((36, 26, 22), (56, 40, 30), (80, 58, 40), (104, 78, 52), (130, 100, 66), (158, 126, 86))
PETAL = ((176, 84, 118), (226, 142, 166), (250, 206, 214))
CATTAIL = ((58, 34, 24), (96, 58, 36), (134, 88, 54))
GRASS_RIM = LEAF[1]


def tile_wave(x, y, seed):
    """Smooth noise from -1 to 1 that repeats every TEX px."""
    a, total = 2 * pi / TEX, 0
    for i, (fx, fy) in enumerate(((1, 2), (3, -1), (-2, 3), (4, 3), (5, -2))):
        total += sin(a * (fx * x + fy * y) + seed * 1.7 + i * 2.1) / (1 + i * .35)
    return total / 3.1


# --- water -------------------------------------------------------------------------------------
def ripples():
    """{(x, y): tone} for each frame: short arcs that open, slide downstream and close again."""
    rng = random.Random(41)
    frames = [{} for _ in range(FRAMES)]
    spots = []
    while len(spots) < 62:
        x, y = rng.randrange(TEX), rng.randrange(TEX)
        if all(min(abs(x-u), TEX-abs(x-u)) > 6 or min(abs(y-v), TEX-abs(y-v)) > 3 for u, v in spots):
            spots.append((x, y))
    for x, y in spots:
        phase, size, bright = rng.randrange(FRAMES), rng.choice((.7, 1, 1, 1.35)), rng.random() < .3
        for frame in range(FRAMES):
            age = (frame + phase) % FRAMES
            width = round((0, 3, 5, 7, 5, 2)[age] * size)
            for i in range(width):
                px = (x - width // 2 + i) % TEX
                dip = 0 if width < 5 or 0 < i < width - 1 else -1
                py = (y + age + dip) % TEX
                frames[frame][px, py] = 5 if bright and age in (2, 3) and dip == 0 and i < width * .6 else 4
                frames[frame].setdefault((px, (py + 1) % TEX), 1)
    return frames


def bank(mask, x, y, wx, wy):
    """Distance into the water from the bank (px) and the direction from land to water."""
    tl, tr, bl, br = (float(bool(mask & bit)) for bit in (1, 2, 4, 8))

    def field(u, v):
        u, v = u / 16, v / 16
        f = (tl*(1-u) + tr*u) * (1-v) + (bl*(1-u) + br*u) * v
        return f + .13 * tile_wave(wx + u*16 - x, wy + v*16 - y, 3) * 4 * f * (1-f)

    x, y = x + .5, y + .5
    f = field(x, y)
    gx, gy = field(x+.5, y) - field(x-.5, y), field(x, y+.5) - field(x, y-.5)
    size = hypot(gx, gy)
    if size < 1e-6:
        return (99 if f > .5 else -99), 0, 0
    return (f - .5) / max(size, .03), gx / size, gy / size


def water_sheets():
    waves = ripples()
    sheets = [surface(256, 256) for _ in range(FRAMES)]
    for sub in range(16):
        ox, oy = sub % 4 * 16, sub // 4 * 16
        for mask in range(1, 16):
            for y in range(16):
                for x in range(16):
                    wx, wy = ox + x, oy + y
                    d, nx, ny = bank(mask, x, y, wx, wy)
                    for frame, color in enumerate(water_pixel(d, nx, ny, wx, wy, waves)):
                        if color:
                            sheets[frame].set_at((mask*16 + x, sub*16 + y), color)
    return sheets


def water_pixel(d, nx, ny, x, y, waves):
    """The pixel's color in each frame, or None where the meadow shows."""
    grain = noise(x, y, 7)
    if d < 0:
        # A thick lip of grass: lit along the top of a bank that faces us, dark elsewhere.
        if d > -1.1:
            return [TUFT[int(grain * 3)] if ny > .35 and grain > .35 else GRASS_RIM] * FRAMES
        if d > -2.2 and grain > .62:
            return [LEAF[2]] * FRAMES
        return [None] * FRAMES
    # The bank's earth shows where it faces us; a bank on the near side hides its own.
    height = max(.9, 1.3 + 4.0 * max(0, ny) + .9 * abs(nx) * (ny > -.4))
    if d < height:
        if ny > .3 and d < 1 + 1.6 * (noise(x, 3, 19) > .55):
            return [LEAF[1 + (grain > .5)]] * FRAMES                    # blades hanging over the edge
        if ny < -.3:
            return [EARTH[1]] * FRAMES
        tone = 3.1 - 1.5 * nx - 1.7 * d / height + (grain - .5) * 1.4
        if noise(x // 3, y // 2, 23) > .84:
            return [ramp(WALL, tone + 1)] * FRAMES                      # a stone in the bank
        return [ramp(EARTH, tone)] * FRAMES
    d -= height
    shaded = max(ny, nx) > .3                                           # under a north or west bank
    if d < 1:
        return [WATER[0]] * FRAMES if shaded else lap(x, y, grain, ny < -.3)
    depth = 1.55 + .75 * tile_wave(x, y, 11) + (((x + 2*y) % 4) - 1.5) * .16
    if shaded and d < 3:
        depth = .6 + (grain > .7) * .5
    elif d < 5:
        depth = max(depth, 3.3 - d * .28 + ((x + y) % 2) * .35)         # shallows
    base = max(0, min(3, int(depth)))
    if d < 1.8:
        return [WATER[base]] * FRAMES
    here = x % TEX, y % TEX
    return [WATER[wave.get(here, base) if not (shaded and d < 3) else base] for wave in waves]


def lap(x, y, grain, near):
    """Foam that comes and goes along the near bank, and more faintly along the east one."""
    crest, wash = (6, 5) if near else (5, 4)
    phase = (noise(x // 3, y // 3, 31) + grain * .15) % 1
    return [WATER[crest if (phase + f / FRAMES) % 1 < .2 else wash if (phase + f / FRAMES) % 1 < .42 else 3]
            for f in range(FRAMES)]


# --- pieces ------------------------------------------------------------------------------------
def waterfall(frame):
    s = surface(48, 56)
    left = [round(7.5 + 1.6 * sin(y * .41) + 1.2 * sin(y * .97 + 1)) for y in range(56)]
    right = [round(40 + 1.5 * sin(y * .37 + 2) + 1.2 * sin(y * .83)) for y in range(56)]
    for y in range(50):
        for x in range(48):
            if left[y] <= x < right[y]:
                # Every strand falls 4 px a frame and repeats every 24.
                run = (y - 4 * frame) % 24
                strand = noise(x // 2, 0, 61)
                value = 2.1 + 1.3 * sin(2*pi * (run / 24 + strand)) + (noise(x, run // 3, 67) - .5) * 2.4
                value += 1.0 * (strand > .7) - .9 * (strand < .2)
                edge = min(x - left[y], right[y] - 1 - x)
                if edge < 2:
                    value -= 1.3 - edge * .4
                if y < 6:                                               # smooth where it bends over the lip
                    value += (6 - y) * .32 - (y == 0) * 1.2
                put(s, x, y, WATER[max(1, min(6, round(value)))])
            else:
                near = left[y] - x if x < left[y] else x - right[y] + 1
                if near <= 5 + 2 * noise(y // 5, x // 24, 71):
                    block = noise((x + y // 6 * 3) // 5, y // 6, 73)
                    tone = 1.4 + 2.6 * block - (y % 6 == 5) * 1.6 + (y % 6 == 0) * 1.1 - (near == 1) * 1.3
                    put(s, x, y, ramp(WALL, tone + (x < 24) * .3))
    # Spray boils up in puffs where it lands, each rising and sinking in its own time.
    rng = random.Random(29)
    puffs = [(x + rng.uniform(-1, 1), 50 + row * 2.4 + rng.uniform(-.8, .8), 3.5 - row * .7, rng.random())
             for row in range(2) for x in range(left[48] + 1 + row, right[48], 4)]
    for px, py, size, phase in puffs:
        swell = sin(2*pi * (frame / FRAMES + phase))
        r, cy = size + .7 * swell, py - .9 * swell
        for y in range(56):
            for x in range(left[48] - 1, right[48] + 1):
                u, v = (x + .5 - px) / r, (y + .5 - cy) / (r * .8)
                if hypot(u, v) <= 1:
                    light = -.45 * u - .9 * v
                    put(s, x, y, WATER[6 if light > .22 else 5 if light > -.3 else 4 if light > -.75 else 3])
    for i in range(9):                                                  # flecks carried off downstream
        x, drift = left[48] + 2 + i * 3.6, (frame + i * 5) % FRAMES
        put(s, round(x), 52 + drift * 3 // 4, WATER[5 if drift < 3 else 4])
    return s


def rock(kind, frame):
    s = surface(16, 16)
    cx, cy, rx, ry = ((7.5, 7, 5.2, 4.6), (8, 8, 6.2, 3.7))[kind]
    for y in range(16):
        for x in range(16):
            u, v = (x - cx) / rx, (y - cy) / ry
            r = hypot(u, v) + .09 * sin(5 * u + 3 * v + kind * 2)
            if r <= 1:
                tone = 3.0 - 1.6 * u - 2.1 * v + (noise(x, y, 89 + kind) - .5) * 1.1
                moss = v < -.15 and noise(x // 2, y // 2, 97 + kind) > .52
                put(s, x, y, ramp(LEAF, tone - .8) if moss else ramp(WALL, tone))
    body = {(x, y) for y in range(16) for x in range(16) if s.get_at((x, y))[3]}
    for x in range(16):
        column = [y for u, y in body if u == x]
        if column:
            foot = max(column) + 1
            put(s, x, foot, WATER[0])
            pulse = sin(x * 1.1 + frame * 2*pi / FRAMES)
            put(s, x, foot + 1, WATER[6 if pulse > .35 else 5 if pulse > -.4 else 4])
            if pulse > .55:
                put(s, x, foot + 2, WATER[4])
    # Wake trailing off either side.
    for side in (-1, 1):
        for i in range(4):
            if (i + frame) % 3:
                x, y = round(cx + side * (rx + .6 - i * .25)), round(cy + 1 + i * 1.6)
                if (x, y) not in body:
                    put(s, x, y, WATER[5 if i < 2 else 4])
    return s


def bridge(end):
    s = surface(16, 32)
    seed = "lmr".index(end) * 16
    for x in range(16):
        plank = (x + seed) // 4
        worn = noise(plank, 1, 101)
        for y in range(8, 24):                                          # planks laid across the walk
            tone = 3.1 + worn * 1.3 + (noise((x + seed), y // 3, 103) - .5) * .9
            if x % 4 == 3:
                tone = 1.2
            elif x % 4 == 0:
                tone += .7
            if y == 8:
                tone -= 1.6                                             # under the back rail
            if y == 23:
                tone += .8
            put(s, x, y, ramp(WOOD, tone))
        for y in (10, 21):
            if x % 4 == 1:
                put(s, x, y, WOOD[1])
        for y, tone in ((24, 2), (25, 1.4), (26, 1), (27, 0)):          # front beam
            put(s, x, y, ramp(WOOD, tone + (noise(x + seed, y, 107) > .75) * .8))
        for y in range(28, 32):
            if (x + y) % 2 or y < 30:
                put(s, x, y, SHADE)
        for y, tone in ((2, 5), (3, 3.6), (4, 1)):                      # back rail
            put(s, x, y, ramp(WOOD, tone))
    posts = {"l": (1, 12), "m": (6,), "r": (3, 13)}[end]
    for px in posts:
        for y in range(0, 9):
            for i, tone in enumerate((4.6, 3.2, 1)):
                put(s, px + i, y, ramp(WOOD, tone + (y == 0) * .8))
        for y in range(19, 27):                                         # stub posts along the front
            for i, tone in enumerate((4.8, 3.4, .6)):
                put(s, px + i, y, ramp(WOOD, tone + (y == 19) * .9))
    if end != "m":                                                      # the deck beds into the bank
        for y in range(9, 24):
            for i in range(1 + int(noise(y // 2, seed, 109) * 2.6)):
                x = i if end == "l" else 15 - i
                put(s, x, y, EARTH[3 + (noise(x, y, 113) > .5)] if i else LEAF[2 + (y % 3 == 0)])
        for y in range(24, 32):
            for i in range(5 - (y - 24) // 3):
                put(s, i if end == "l" else 15 - i, y, (0, 0, 0, 0))
    return s


def reeds(kind):
    s = surface(16, 24)
    rng = random.Random(7 + kind * 4)
    for i in range(15):
        x0, lean, tall = rng.uniform(3, 13), rng.uniform(-2.8, 2.8), rng.randrange(8, 17)
        tone = rng.choice((1, 2, 2, 3, 3, 4))
        for h in range(tall):
            x = round(x0 + lean * (h / tall) ** 2)
            put(s, x, 22 - h, LEAF[min(5, tone + (h > tall * .6))])
            if h < tall * .5:
                put(s, x + 1, 22 - h, LEAF[max(0, tone - 2)])
    for x, top in (((4, 4), (9, 1), (12, 6)), ((3, 7), (7, 2), (11, 4)))[kind]:
        for y in range(top + 5, 21):
            put(s, x, y, LEAF[3 if y % 5 else 4])
        for y in range(top, top + 5):
            put(s, x, y, CATTAIL[2 if y < top + 3 else 1])
            put(s, x + 1, y, CATTAIL[0])
        put(s, x, top - 1, LEAF[4])
    for x in range(2, 15):
        if noise(x, kind, 127) > .25:
            put(s, x, 23, WATER[4 if noise(x, kind, 131) > .5 else 0])
    return s


def lily(kind):
    s = surface(16, 16)
    pads = (((5, 6, 3.6, 0), (11, 10, 3.2, 2), (4, 12, 2.2, 4)), ((10, 5, 3.4, 3), (5, 10, 3.8, 1), (13, 12, 2.1, 5)))[kind]
    for cx, cy, r, notch in pads:
        for y in range(16):
            for x in range(16):
                u, v = x - cx, (y - cy) * 1.35
                d = hypot(u, v)
                if d > r or (d > .8 and (u*cos(notch) + v*sin(notch)) / d > .88):
                    continue
                put(s, x, y, LEAF[5 if d > r - 1 and u + v < -1 else 2 if u + v > r * .7 else 4 if u + v < 0 else 3])
                if s.get_at((x, min(15, y+1)))[3] == 0:
                    put(s, x, y + 1, WATER[0])
    fx, fy = ((9, 8), (7, 8))[kind]
    for x, y, tone in ((0, -2, 2), (-1, -1, 2), (0, -1, 1), (1, -1, 1), (-2, 0, 1), (-1, 0, 2), (1, 0, 0), (2, 0, 0),
                       (-1, 1, 0), (0, 1, 1), (1, 1, 0)):
        put(s, fx + x, fy + y, PETAL[tone])
    put(s, fx, fy, (246, 206, 96))
    put(s, fx, fy + 2, INK)
    put(s, fx + 2, fy + 1, INK)
    return s


def pieces():
    """{file stem: picture} for the whole set."""
    art = {f"water-{f}": sheet for f, sheet in enumerate(water_sheets())}
    for f in range(FRAMES):
        art[f"waterfall-{f}"] = waterfall(f)
        art.update({f"rock-{kind}-{f}": rock(kind, f) for kind in range(2)})
    art.update({f"bridge-{end}": bridge(end) for end in "lmr"})
    for kind in range(2):
        art[f"reeds-{kind}"] = reeds(kind)
        art[f"lily-{kind}"] = lily(kind)
    return art


if __name__ == "__main__":
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT
    folder.mkdir(parents=True, exist_ok=True)
    for stem, image in pieces().items():
        pygame.image.save(image, str(folder / f"{stem}.png"))
