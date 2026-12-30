"""Living grass: every tuft grown by rule, bent by one wind, and pushed aside by whoever walks through it.

Nothing here is drawn by hand and no frame is stored on disk. A tuft is three or four blades, each a curve from its root;
the wind is one field of gusts that rolls over the whole country, so neighbours bend one after another and the pale side of
the blades shows as a wave going by. Every tuft is a spring: it lags behind the gust, swings back past upright, settles.

    Wind      the gusts, how hard they blow, and how much of that gets in behind things
    Clouds    their shadows
    Meadow    where the grass grows, how each tuft stands now, and a painter for one small patch of it at a time
    Layer     those patches on the game's canvas, with the grass in front of people's legs over them
    Adrift    seeds on the wind, and what people kick up

The meadow is painted at the ground's own size (16 dots a tile). Only Layer knows about the screen (sheet_image.py).
field_grass.py is where the game has it, and grass_lab.py a meadow to try things in.
"""

from math import floor, hypot, pi, sin, sqrt
from random import Random
import tkinter as tk

import pygame

from sheet_image import Sheet
from wind_clock import wind_time

TILE = 16
PATCH = 64, 48                          # dots: four tiles by three
LEAN, RISE = 11, 11                     # how far a tuft may lean out of its own ground, and stand up out of it
SIZES = (2, 3, 4, 5, 6, 7, 8)              # how high, in dots. A person is 16
LEANS, PRESSES, LIGHTS = 17, 3, 4
CLEAR = (255, 0, 255)
SHADE = (44, 56, 26)                    # the ground under long grass lies in the shade of it
PAST = (9, 9, 12)                       # beyond the edge of the map

# Foot to tip. The middle ones are the greens the ground is painted in, so that a tuft disappears into it when it's still.
RAMPS = {
    "deep": ((36, 50, 26), (50, 66, 28), (68, 86, 32), (92, 108, 40), (122, 132, 54), (160, 160, 80)),
    "green": ((42, 56, 24), (62, 76, 28), (88, 100, 32), (116, 120, 40), (146, 142, 54), (182, 170, 80)),
    "tall": ((46, 58, 26), (72, 84, 30), (106, 114, 40), (144, 142, 56), (184, 172, 84), (218, 202, 120)),
    "straw": ((62, 62, 30), (92, 88, 38), (128, 118, 50), (164, 148, 68), (200, 180, 98), (230, 214, 144)),
    "gold": ((72, 60, 24), (106, 82, 30), (146, 110, 36), (186, 142, 46), (218, 176, 74), (240, 208, 120)),
    # On high ground it is thin and cold, bleached where it stands long, and there's heather in it.
    "moor": ((42, 50, 34), (60, 70, 44), (84, 93, 54), (108, 114, 66), (136, 138, 84), (170, 166, 112)),
    "moss": ((38, 46, 34), (52, 62, 42), (72, 82, 52), (94, 102, 64), (118, 124, 80), (148, 148, 104)),
    "bent": ((58, 58, 40), (84, 84, 52), (116, 112, 68), (150, 142, 92), (184, 174, 122), (214, 204, 156)),
    "rust": ((64, 52, 34), (90, 72, 42), (120, 96, 54), (152, 122, 68), (184, 152, 92), (212, 184, 128)),
    "heather": ((56, 46, 50), (76, 58, 70), (102, 74, 96), (130, 94, 122), (158, 118, 148), (188, 154, 174)),
    "ling": ((44, 40, 40), (54, 46, 50), (72, 56, 66), (92, 68, 86), (116, 84, 108), (140, 104, 130)),
}
HUES = tuple(RAMPS)
FLOWERS = {
    "seed": ((188, 160, 84), (228, 204, 132)),
    "daisy": ((236, 230, 208), (222, 170, 62)),
    "bell": ((108, 98, 158), (152, 140, 196)),
    "cotton": ((206, 208, 200), (240, 240, 232)),
    # The ones Windehus has in its beds, as they were painted there (prepare_town_tiles.BLOOMS).
    "poppy": ((196, 66, 62), (214, 123, 120)),
    "cowslip": ((226, 190, 82), (235, 210, 134)),
    "violet": ((154, 104, 186), (184, 149, 207)),
}
BEDDED = "poppy", "cowslip", "violet"


def _mix(a, b, t):
    return tuple(int(p + (q - p) * t + .5) for p, q in zip(a, b))


def _ramp(colours, at):
    at = max(0, min(len(colours) - 1.001, at))
    return _mix(colours[int(at)], colours[int(at) + 1], at % 1)


class Noise:
    """Smooth noise that repeats after `wide` by `high` cells."""

    def __init__(self, wide, high, seed):
        rng = Random(seed)
        self.wide, self.high = wide, high
        self.grid = [[rng.random() for _ in range(wide)] for _ in range(high)]

    def __call__(self, x, y):
        i, j = floor(x), floor(y)
        u, v = x - i, y - j
        u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
        a, b = self.grid[j % self.high], self.grid[(j + 1) % self.high]
        i, k = i % self.wide, (i + 1) % self.wide
        return (a[i] + (a[k] - a[i]) * u) * (1 - v) + (b[i] + (b[k] - b[i]) * u) * v


class Wind:
    """Gusts, in cells of four dots, all in one long list. Reading it from further along is the wind blowing.

    Grass is a spring: it lags behind a gust, swings back past upright when it has gone by, and settles. Every tuft meets
    the same gusts, only sooner or later, so how it answers them is worked out once, along the list, and looked up."""

    WIDE, HIGH, CELL = 256, 64, 4
    MASK = WIDE * HIGH - 1
    SPEED = 17                                          # cells a second: a little over four tiles
    SPRING, DRAG = 62.0, 5.4                            # it swings back past upright once or twice, and is still
    LEVELS, LEAST, MOST = 96, -.45, 1.35                # how far over grass goes, for its height, in this many steps
    GIVES = .84, 1.0, 1.16                              # some is stiffer than the rest
    LEES = 1.0, .6, .3                                  # and this much of the wind gets to it: in the open, behind something, close up to it

    def __init__(self, seed=7):
        broad, streak = Noise(26, 3, seed), Noise(64, 11, seed + 1)
        fine, flutter = Noise(128, 64, seed + 2), Noise(80, 64, seed + 3)
        self.gusts, push = [], []
        for y in range(self.HIGH):
            for x in range(self.WIDE):
                slant = x + y * .35                     # the fronts lean, as weather does
                g = (.56 * broad(slant * 26 / self.WIDE, y * 3 / self.HIGH) + .32 * streak(slant * 64 / self.WIDE, y * 11 / self.HIGH)
                     + .12 * fine(x / 2, y))
                g = max(0.0, min(1.0, (g - .40) / .34))
                g = g * g * (3 - 2 * g)
                self.gusts.append(g)
                push.append(.78 * g + (flutter(x * 80 / self.WIDE, y) - .5) * (.12 + .5 * g))
        self.push = push
        self.bend = [self.level(lean) for lean in self.answer(self.SPRING, self.DRAG)]      # the level each cell has grass at
        # How a tuft gives is a number: which of the LEES it stands in, times three, and which of the GIVES it has.
        self.gives = [give * lee for lee in self.LEES for give in self.GIVES]
        self.poses = {(size, give): [0] * self.LEVELS for size in SIZES for give in range(len(self.gives))}
        self.known = {}                                 # strength: all of those, for as often as it comes back to it
        self.pace = 1.0                                 # how fast a gust goes by. What air there is among houses is in no hurry
        self._strength = None
        self.strength = 1.0

    def answer(self, spring, drag):
        """How far over something stands in each cell, that is this stiff and settles this soon."""
        leans, lean, speed = [0.0] * len(self.push), 0.0, 0.0
        since = 1 / self.SPEED / 3
        for k in range(len(self.push) + 200, -1, -1):   # time runs down the list. A little over once round, to join up
            want = self.push[k & self.MASK]
            for _ in range(3):
                speed = (speed + (want - lean) * spring * since) * (1 - drag * since)
                lean += speed * since
            leans[k & self.MASK] = lean
        return leans

    def level(self, lean):
        at = int((lean - self.LEAST) / (self.MOST - self.LEAST) * self.LEVELS)
        return max(0, min(self.LEVELS - 1, at))

    @property
    def strength(self):
        return self._strength

    @strength.setter
    def strength(self, strength):
        """How hard it blows. For every size of tuft, which of its pictures each level is."""
        if strength == self._strength:
            return
        self._strength = strength
        self.leans = [.10 + strength * (self.LEAST + (self.MOST - self.LEAST) * (k + .5) / self.LEVELS) for k in range(self.LEVELS)]
        self.lights = [[3 if lean * lee > .72 else 2 if lean * lee > .42 else 1 for lean in self.leans] for lee in self.LEES]
        if strength not in self.known:
            if len(self.known) > 99:
                self.known.clear()
            self.known[strength] = {(size, give): [pose(lean * self.gives[give] * size, 0, light) for lean, light
                                                   in zip(self.leans, self.lights[give // len(self.GIVES)])] for size, give in self.poses}
        for key, poses in self.known[strength].items():
            self.poses[key][:] = poses

    def index(self, x, y):
        return (int(x) // self.CELL + int(y) // self.CELL * self.WIDE) & self.MASK

    def shift(self, now):
        """How far along the list to read at this moment."""
        return -int(wind_time(now) * self.SPEED * self.pace) & self.MASK


def pose(tip, press, light):
    """Which of a tuft's pictures: its tip this many dots over, trodden this flat, in this light."""
    lean = max(0, min(LEANS - 1, int(tip + LEANS // 2 + .5)))
    return lean + LEANS * (press + PRESSES * light)


class Clouds:
    """Their shadows going over. One soft picture that repeats, laid on dark wherever a patch of the meadow is painted."""

    WIDE, HIGH, DRIFT = 640, 384, (15, 4)               # dots, and how many a second

    def __init__(self, seed=5, dark=(196, 204, 212)):
        broad, ragged = Noise(5, 3, seed), Noise(16, 10, seed + 1)
        small = pygame.Surface((80, 48), 0, 32)
        for y in range(48):
            for x in range(80):
                c = .72 * broad(x / 16, y / 16) + .28 * ragged(x / 5, y / 4.8)
                small.set_at((x, y), _mix((255, 255, 255), dark, max(0.0, min(1.0, (c - .58) / .12))))
        around = pygame.Surface((96, 64), 0, 32)
        for x in (0, 80):
            for y in (0, 48):
                around.blit(small, (x, y))
        self.picture = pygame.transform.smoothscale(around, (768, 512))

    def shade(self, sheet, left, top, now):
        x = int(left - now * self.DRIFT[0]) % self.WIDE
        y = int(top - now * self.DRIFT[1]) % self.HIGH
        sheet.blit(self.picture, (0, 0), (x, y, *sheet.get_size()), pygame.BLEND_RGB_MULT)


class Tufts:
    """Pictures of tufts, each made the first time it is wanted. A shape is grown once and then only coloured, which is
    several times quicker, so that nothing has to be got ready beforehand."""

    SHAPES, FLOWERED = 9, 4

    def __init__(self):
        self.shapes, self.banks, self.inks = {}, {}, {}

    def bank(self, size, hue, shape, flower=None):
        key = size, hue, shape, flower
        if key not in self.banks:
            if (size, shape, flower) not in self.shapes:
                self.shapes[size, shape, flower] = Shape(size, shape, flower)
            self.banks[key] = Bank(self.shapes[size, shape, flower], hue, self.inks)
        return self.banks[key]


class Shape(dict):
    """One tuft in every way it can stand: {(lean, press): picture}, in numbers that say how far up its blade each dot is,
    how light that blade is, and which side of it. It is a clump first and blades second: each blade has its dark side
    against the next one's light, so that a tuft reads as one thing at any distance and not as a scatter of dots."""

    UP, TONES, TIP = 12, 7, 13                          # steps up a blade, how many tones of blade, and the very end of it
    FLOWER = 240

    def __init__(self, size, shape, flower):
        super().__init__()
        rng = Random(f"{size} {shape} {flower}")
        self.size, self.flower = size, flower
        self.half, self.high = size + 7, size + 5
        n = 3 if size < 4 else 4 if size < 8 else 5
        fan, tone = (.5, .62, .8)[(size > 3) + (size > 7)], rng.uniform(-.45, .45) + (size == 8) * .3
        middle, self.blades = (n - 1) / 2 + rng.uniform(-.7, .7), []
        for k in range(n):
            out = (k - middle) / n                      # the middle blades are the tallest, the outer ones splay
            height = max(2, round(size * (1.08 - abs(out) * .75) + rng.uniform(-.6, .6)))
            light = round((tone + rng.uniform(-.18, .18)) / .25) + self.TONES // 2
            self.blades.append((round((k - (n - 1) / 2) * 2.1 + rng.uniform(-.8, .8)), rng.randint(-1, 1), height,
                                out * fan + rng.uniform(-.06, .06), max(0, min(self.TONES - 1, light)), abs(out)))
        self.blades.sort(key=lambda b: (b[1], -b[5]))
        self.stem = max(range(n), key=lambda i: self.blades[i][2] - self.blades[i][1])

    def __missing__(self, key):
        lean, press = key
        self[key] = pic = pygame.Surface((self.half * 2 + 1, self.high + 2), 0, 8)
        for i, (root, down, height, splay, tone, _) in enumerate(self.blades):
            x0, y0 = self.half + root, self.high + down
            tip = lean * height / self.size + splay * height
            if press:
                tip += (1 if tip >= 0 else -1) * height * (.35, .8)[press - 1]
            tip = max(-height, min(height, tip))        # no blade reaches further than it is long
            up = sqrt(max(1.0, height * height - tip * tip * .72)) * (1, .62, .3)[press]
            steps = max(2, round(max(up, abs(tip))) + 1)
            row = 1 + tone * (self.TIP + 1)
            for k in range(steps + 1):
                t = k / steps
                x, y = round(x0 + tip * t ** 1.7), round(y0 - up * (t if not press else sin(t * pi / 2)))
                if k < steps and not pic.get_at_mapped((x - 1, y)):
                    pic.set_at((x - 1, y), row + round(t * self.UP) + self.TONES * (self.TIP + 1))
                pic.set_at((x, y), row + (self.TIP if k == steps else round(t * self.UP)))
            if i == self.stem:
                bloom = x, y, 1 if tip >= 0 else -1
        if self.flower and press < 2:
            self._bloom(pic, *bloom, lean)
        return pic

    def _bloom(self, pic, x, y, side, lean):
        dark, pale, lit = range(self.FLOWER, self.FLOWER + 3)
        if self.flower == "cotton":                     # a wisp of it, blown out behind
            pic.set_at((x, y), dark)
            pic.set_at((x, y - 1), pale)
            pic.set_at((x + side, y - 1), pale)
            pic.set_at((x + side * 2, y - 1), dark)
        elif self.flower == "daisy":
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                pic.set_at((x + dx, y - 1 + dy), dark)
            pic.set_at((x, y - 1), pale)
        elif self.flower in BEDDED:
            pic.set_at((x, y - 1), dark)
            pic.set_at((x + 1, y - 1), pale)
        elif self.flower == "bell":
            pic.set_at((x, y), dark)
            pic.set_at((x, y - 1), pale)
            pic.set_at((x + side, y), dark)
        else:
            pic.set_at((x, y), dark)
            pic.set_at((x, y - 1), lit)
            pic.set_at((x + (lean > 1) - (lean < -1), y - 2), pale)


class Bank(list):
    """A shape in one of the meadow's colours: a picture for every lean, press and light, once it has been wanted."""

    def __init__(self, shape, hue, inks):
        super().__init__([None] * (LEANS * PRESSES * LIGHTS))
        self.shape, self.hue, self.inks, self.ramp = shape, hue, inks, RAMPS[hue]
        self.half, self.high = shape.half, shape.high

    def _ink(self, press, light):
        size, flower = self.shape.size, self.shape.flower
        foot, side = (1.15, .4) if size < 4 else (.75, .4) if size < 5 else (.2, .7)    # short grass has no shade at its feet
        key = self.hue, foot, flower, press, light
        if key not in self.inks:
            ink = [CLEAR] * 256
            for tone in range(Shape.TONES):
                for k in range(Shape.TIP + 1):
                    t = min(1, k / Shape.UP)
                    glow = foot + t * (2.65 - foot + .8 * (light - 1) + (tone - Shape.TONES // 2) * .25 - press * .5) + (k == Shape.TIP) * .35
                    at = 1 + tone * (Shape.TIP + 1) + k
                    ink[at], ink[at + Shape.TONES * (Shape.TIP + 1)] = _ramp(self.ramp, glow), _ramp(self.ramp, glow - side)
            if flower:
                dark, pale = FLOWERS[flower]
                ink[Shape.FLOWER:Shape.FLOWER + 3] = dark, pale, pale if light > 1 else dark
            self.inks[key] = ink
        return self.inks[key]

    def grow(self, key):
        rest = key // LEANS
        press, light = rest % PRESSES, rest // PRESSES
        plain = self.shape[key % LEANS - LEANS // 2, press]
        plain.set_palette(self._ink(press, light))
        self[key] = pic = pygame.Surface(plain.get_size(), 0, 32)
        pic.blit(plain, (0, 0))
        pic.set_colorkey(CLEAR, pygame.RLEACCEL)
        return pic


class Patch:
    """One piece of the meadow: whose roots are in it, and everything that shows in it, back to front."""
    __slots__ = ("key", "own", "quick", "draw", "bent", "when", "picture", "bare", "growing", "base", "wave")

    def __init__(self, key, growing):
        self.key, self.own, self.quick, self.draw, self.bent = key, [], [], None, {}
        self.when, self.picture, self.bare = None, None, True
        self.growing = growing                          # what is left of its planting, or None once it's all there
        self.base, self.wave = None, 0                  # the ground under it, once for each way its water looks


class Meadow:
    EARTHY = .45                            # ground that is redder than it's green is bare earth if it has this much blue in it
    SHADE = SHADE

    def __init__(self, ground, height, wind=None, seed=3, tall_from=4.4, water=(), wave_seconds=.16, tufts=None):
        """ground: a picture of the bare country. height(x, y): how high grass stands at that dot, 0 for none.
        water: the same picture again for each way moving water looks, the ground itself first, or nothing if there's none."""
        self.ground, self.height, self.wind = ground, height, wind or Wind()
        self.waves, self.wave_seconds = tuple(water) or (ground,), wave_seconds
        self.tall_from = tall_from
        self.tufts = tufts or Tufts()
        self.lee = lambda x, y: 0                       # which of the wind's LEES somewhere is in
        self.lie, self.tint, self.bloom = Noise(97, 89, seed), Noise(61, 67, seed + 1), Noise(53, 59, seed + 2)
        self.x, self.y, self.size, self.at, self.give, self.mend = [], [], [], [], [], []
        self.banks, self.shown = [], []
        self.patches = {}
        self.sky = None                                 # Clouds, if there are any
        self.high_wall = None                             # scenery above row zero, aligned with the ground
        self.grove = None                               # and trees (living_trees.py)
        self.walkers = []                               # (x, y, vx, vy): feet, in dots, and how fast they go
        w, h = PATCH
        # Tufts are only ever put on this one surface, and what is painted is copied off it. SDL gets a picture ready for
        # the surface it goes on, and going from one to another it would do that again for every tuft, every time.
        self.bench = pygame.Surface(PATCH, 0, 32)
        self.columns, self.rows = -(-ground.get_width() // w), -(-ground.get_height() // h)

    # --- planting -----------------------------------------------------------------------------------------------------
    def patch(self, key):
        """A piece of the meadow, planted here and now if nobody has got round to it."""
        patch = self._begin(key)
        if patch.growing:
            for _ in patch.growing:
                pass
            patch.growing = None
        return patch

    def tend(self, key):
        """Plant one more row of a patch. True once it is all there."""
        patch = self._begin(key)
        if patch.growing and next(patch.growing, self) is self:
            patch.growing = None
        return patch.growing is None

    def _begin(self, key):
        patch = self.patches.get(key)
        if patch is None:
            patch = self.patches[key] = Patch(key, None)
            if 0 <= key[0] < self.columns and 0 <= key[1] < self.rows:
                patch.growing = self._planting(patch)
        return patch

    def _planting(self, patch):
        """Row by row, so that it can be done a little at a time."""
        w, h = PATCH
        left, top = patch.key[0] * w, patch.key[1] * h
        rng = Random(f"{left} {top}")
        width, height = self.ground.get_size()
        y = top
        while y < top + h:
            x = left + rng.uniform(0, 2)
            while x < left + w:
                px, py = int(x), y + rng.randint(0, 2)
                x += rng.uniform(3.4, 6.4)
                if px >= left + w or py >= min(top + h, height) or px >= width:
                    continue
                stand = self.height(px, py)
                if stand < 1.5 or (stand < self.tall_from and rng.random() < .42):
                    continue
                if self._bare(px, py):
                    continue
                self._tuft(patch, px, py, stand, rng)
            y += 3
            yield
        patch.own.sort(key=lambda i: (self.y[i], self.x[i]))
        patch.quick = [(i, self.banks[i], self.wind.poses[self.size[i], self.give[i]], self.at[i]) for i in patch.own]

    def _colour(self, x, y):
        width, height = self.ground.get_size()
        r = g = b = n = 0
        for dx, dy in ((0, 0), (-2, -1), (2, -1), (0, -3), (-1, 1)):
            if 0 <= x + dx < width and 0 <= y + dy < height:
                c = self.ground.get_at((x + dx, y + dy))
                r, g, b, n = r + c[0], g + c[1], b + c[2], n + 1
        return r / n, g / n, b / n

    def _bare(self, x, y):
        """Trodden earth, browner than it's green but not gold; or stone, or water."""
        r, g, b = self.ground.get_at((x, y))[:3]
        if r > g and b > g * self.EARTHY or b > g * .86:
            return True
        r, g, b = self._colour(x, y)
        return r > g * 1.04 and b > g * self.EARTHY

    def _hue(self, x, y, tall, shade):
        r, g, _ = self._colour(x, y)
        if r - g > 14:
            return "gold"
        if tall:
            return "straw" if shade > .74 else "tall" if shade > .36 else "green"
        return "green" if shade > .34 else "deep"

    def _flower(self, x, y, tall, rng):
        """What is in flower here, if it is, and how high that stands at least."""
        bed = self.bloom(x / 30, y / 26)
        if tall and rng.random() < .03 + .22 * max(0, self.lie(x / 19 + 40, y / 15) - .45):
            return "seed", 0
        if bed > .74 and rng.random() < .26:
            return "daisy", 3
        if bed < .2 and rng.random() < .24:
            return "bell", 3
        return None, 0

    def _tuft(self, patch, x, y, stand, rng):
        tall = stand >= self.tall_from
        hue = self._hue(x, y, tall, self.tint(x / 23, y / 17) + rng.uniform(-.16, .16))
        size = max(SIZES[0], min(7, round(stand + (self.lie(x / 13, y / 11) - .5) * 2.4 + rng.uniform(-.7, .7))))
        if tall and rng.random() < .07:
            size = 8                                    # a clump that stands clear of the rest
        flower, least = self._flower(x, y, tall, rng)
        size = max(size, least)
        self._root(patch, x, y, size, hue, flower, rng)

    def _root(self, patch, x, y, size, hue, flower, rng, give=None):
        self.banks.append(self.tufts.bank(size, hue, rng.randrange(Tufts.FLOWERED if flower else Tufts.SHAPES), flower))
        patch.own.append(len(self.x))
        self.x.append(x); self.y.append(y); self.size.append(size)
        self.at.append(self.wind.index(x + rng.randint(-4, 4) + 4096, y + rng.randint(-3, 3)))
        self.give.append((rng.randrange(len(Wind.GIVES)) if give is None else give) + len(Wind.GIVES) * self.lee(x, y))
        self.mend.append(rng.uniform(.28, .62))
        self.shown.append(None)

    def _lay_out(self, patch):
        """Everything that shows in this patch, its own tufts and those that lean in from the ones round it."""
        cx, cy = patch.key
        w, h = PATCH
        left, top = cx * w, cy * h
        seen = []
        for dy in (0, 1):
            for dx in (-1, 0, 1):
                near = self.patch((cx + dx, cy + dy))
                for i in near.own:
                    x, y, bank = self.x[i], self.y[i], self.banks[i]
                    if left - bank.half <= x < left + w + bank.half and top <= y + 2 and y - bank.high < top + h:
                        seen.append(i)
                        if self.shown[i] is None:
                            self.shown[i] = bank[LEANS // 2 + LEANS * PRESSES] or bank.grow(LEANS // 2 + LEANS * PRESSES)
        above = self.patch((cx, cy - 1))
        seen += [i for i in above.own if self.y[i] + 2 >= top]
        seen.sort(key=lambda i: (self.y[i], self.x[i]))
        for i in seen:
            if self.shown[i] is None:
                self.shown[i] = self.banks[i].grow(LEANS // 2 + LEANS * PRESSES)
        patch.draw = [(i, (self.x[i] - left - self.banks[i].half, self.y[i] - top - self.banks[i].high)) for i in seen]
        patch.bare = not seen
        self._dress(patch)

    def _dress(self, patch):
        """Cut the ground out for it, and put what lies under long grass in the shade."""
        (cx, cy), (w, h) = patch.key, PATCH
        left, top = cx * w, cy * h
        cuts = []
        for ground in self.waves:
            cut = pygame.Surface(PATCH, 0, 32)
            cut.fill(PAST)
            cut.blit(ground, (0, 0), (left, top, w, h))
            cuts.append(cut)
        if len(cuts) > 1:                               # most of the country has no water in it
            still = pygame.image.tobytes(cuts[0], "RGB")
            if all(pygame.image.tobytes(cut, "RGB") == still for cut in cuts[1:]):
                del cuts[1:]
        if patch.own:
            # Every fourth dot, with one more all round it, smoothed out: neighbours have the same ones where they meet.
            small, dark = pygame.Surface((w // 4 + 2, h // 4 + 2), pygame.SRCALPHA, 32), False
            for y in range(h // 4 + 2):
                for x in range(w // 4 + 2):
                    stand = self.height(max(0, left + x * 4 - 2), max(0, top + y * 4 - 2))
                    deep = max(0.0, min(.82, (stand - 3.4) * .5))
                    small.set_at((x, y), (*self.SHADE, int(deep * 255)))
                    dark = dark or deep > 0
            if dark:
                shade = pygame.transform.smoothscale(small, (w + 8, h + 8))
                for cut in cuts:
                    cut.blit(shade, (-4, -4))
        patch.base = cuts

    def wave(self, now):
        """Which way the water looks at this moment."""
        return int(now / self.wave_seconds) % len(self.waves)

    # --- the wind, and people --------------------------------------------------------------------------------------------
    def stir(self, patch, now):
        """Bring this patch up to this moment: its water and its tufts."""
        if patch.draw is None:
            self._lay_out(patch)
        patch.wave = self.wave(now)
        since = 1 / 60 if patch.when is None else max(0, min(.1, now - patch.when))
        patch.when = now
        if not patch.own:
            return
        bend, mask, shift, shown = self.wind.bend, self.wind.MASK, self.wind.shift(now), self.shown
        for i, bank, poses, at in patch.quick:
            key = poses[bend[(at + shift) & mask]]
            shown[i] = bank[key] or bank.grow(key)
        near = self._near(patch)
        if near or patch.bent:
            self._shove(patch, near, since, shift)

    def _near(self, patch):
        w, h = PATCH
        left, top = patch.key[0] * w, patch.key[1] * h
        return [p for p in self.walkers if left - 14 < p[0] < left + w + 14 and top - 10 < p[1] < top + h + 12]

    def _shove(self, patch, walkers, since, shift):
        """What people do to it: it bends away from their legs, and along with them if they are moving. Where they have
        trodden it lies flat, and gets up in its own time. patch.bent: tuft: [how far over, how fast, how flat]."""
        bent, wind = patch.bent, self.wind
        pushed = {}
        for i in patch.own:
            push = tread = 0.0
            for px, py, vx, _ in walkers:
                dx, dy = self.x[i] - px, (self.y[i] - py + 1) * 1.45
                if -13 < dx < 13 and -13 < dy < 13 and (far := hypot(dx, dy)) < 13:
                    near = 1 - far / 13
                    push += (1 if dx > 0 else -1 if dx < 0 else (i % 2) * 2 - 1) * near * 2.1 + vx * near * .008
                    if far < 7 * wind.GIVES[self.give[i] % len(wind.GIVES)]:
                        tread = max(tread, 1.0 if far < 4.6 else .6)
            if push or tread:
                pushed[i] = push, tread
                if i not in bent:
                    bent[i] = [0.0, 0.0, 0.0]
        steps = max(1, round(since * 40))
        part = since / steps
        for i, state in list(bent.items()):
            push, tread = pushed.get(i, (0.0, 0.0))
            over, speed, flat = state
            for _ in range(steps):
                speed = (speed + (push - over) * wind.SPRING * part) * (1 - wind.DRAG * part)
                over += speed * part
            flat = max(tread, flat - self.mend[i] * since)
            if not (push or tread) and flat <= 0 and abs(over) < .04 and abs(speed) < .3:
                del bent[i]
                continue
            state[:] = over, speed, flat
            level = wind.bend[(self.at[i] + shift) & wind.MASK]
            press = 2 if flat > .62 else 1 if flat > .25 else 0
            light = 1 if press else wind.lights[self.give[i] // len(wind.GIVES)][level]     # lying flat, it has no pale side to show
            key = pose((wind.leans[level] * wind.gives[self.give[i]] + over) * self.size[i], press, light)
            self.shown[i] = self.banks[i][key] or self.banks[i].grow(key)

    # --- painting ---------------------------------------------------------------------------------------------------------
    def paint(self, patch):
        """This patch as it stands: the ground, then its tufts from the back to the front."""
        if patch.picture is None:
            patch.picture = pygame.Surface(PATCH, 0, 32)
        sheet, shown = self.bench, self.shown
        sheet.blit(patch.base[patch.wave % len(patch.base)], (0, 0))
        sheet.blits([(shown[i], place) for i, place in patch.draw], False)
        patch.picture.blit(sheet, (0, 0))
        return patch.picture

    def before(self, x, y, picture, wide, high, deep, light):
        """The grass between us and somebody whose feet are at x, y, painted on this picture. Its top-left dot, or None.
        light(surface, left, top) puts it in the same light as the rest."""
        w, h = PATCH
        x, y = floor(x), floor(y)
        left, top = x - wide, y - high
        found = []
        for cy in range((y + 1) // h, (y + deep + RISE) // h + 1):
            for cx in range((left - LEAN) // w, (x + wide + LEAN) // w + 1):
                patch = self.patches.get((cx, cy))
                if patch:
                    found += [i for i in patch.own if y < self.y[i] <= y + deep + RISE and abs(self.x[i] - x) < wide + LEAN and self.shown[i]]
        if not found:
            return None
        found.sort(key=lambda i: (self.y[i], self.x[i]))
        surface, bench = picture.surface, self.bench
        bench.fill(CLEAR)
        bench.blits([(self.shown[i], (self.x[i] - left - self.banks[i].half, self.y[i] - top - self.banks[i].high)) for i in found], False)
        surface.blit(bench, (0, 0))
        holes = pygame.mask.from_threshold(surface, CLEAR, (1, 1, 1, 255))
        holes.to_surface(picture.mask, setcolor=(255, 255, 255), unsetcolor=(0, 0, 0))
        light(surface, left, top)
        holes.to_surface(surface, setcolor=(0, 0, 0), unsetcolor=None)
        return left, top


class Moor(Meadow):
    """High ground. The painter's cushions of heather have sprigs of it standing on them, that nod where grass would bow."""
    EARTHY = .7
    SHADE = 50, 54, 40

    def _heather(self, x, y):
        r, g, b = self.ground.get_at((x, y))[:3]
        return r > g * 1.12 and b > g

    def _bare(self, x, y):
        return not self._heather(x, y) and super()._bare(x, y)

    def _hue(self, x, y, tall, shade):
        r, g, _ = self._colour(x, y)
        if tall:
            return "bent" if shade > .42 else "rust" if shade < .2 else "moor"
        return "rust" if r - g > 6 else "moor" if shade > .4 else "moss"

    def _flower(self, x, y, tall, rng):
        if tall and rng.random() < .04 + .2 * max(0, self.lie(x / 19 + 40, y / 15) - .45):
            return "seed", 0
        if self.bloom(x / 26, y / 20) > .7 and rng.random() < .22:
            return "cotton", 4
        return None, 0

    def _tuft(self, patch, x, y, stand, rng):
        if not self._heather(x, y):
            return super()._tuft(patch, x, y, stand, rng)
        # Each cushion was painted lit on its upper left, and keeps that.
        self._root(patch, x, y, rng.choice((3, 3, 4)), "heather" if sum(self._colour(x, y)) > 224 else "ling", None, rng, 0)


class Lawn(Meadow):
    """A town's grass, that people walk on and see to: there are daisies in it, and beds of flowers."""

    def __init__(self, *args, beds=(), **how):
        super().__init__(*args, **how)
        self.beds = dict(beds)                          # tile: which of the BEDDED flowers it's full of

    def _flower(self, x, y, tall, rng):
        if tall:
            return super()._flower(x, y, tall, rng)
        return ("daisy", 3) if self.bloom(x / 24, y / 20) > .68 and rng.random() < .17 else (None, 0)

    def _bare(self, x, y):
        return (x // TILE, y // TILE) not in self.beds and super()._bare(x, y)

    def _tuft(self, patch, x, y, stand, rng):
        bed = self.beds.get((x // TILE, y // TILE))
        if not bed:
            return super()._tuft(patch, x, y, stand, rng)
        for side in (0, 2 if x % TILE < TILE - 2 else -2):                      # planted close
            flower = bed if rng.random() < .7 else None
            self._root(patch, x + side, y, rng.choice((3, 4, 4)), "green", flower, rng)


class Layer:
    """The meadow on the game's canvas: one picture of all of it in view, at the art's own size, that Windows enlarges.

    Not every tuft moves every frame. The patches in view take turns, the stalest first, and the ones people are wading
    through come round twice as often. What time is left goes on planting the country round about, the nearest first, so
    that by the time anybody gets there it has long been growing."""

    EVERY, WADED = 1 / 17, 1 / 30                       # seconds between two looks at a patch. The wind has a new one 17 times
    WIDE, HIGH, DEEP = 12, 15, 7                        # the grass before somebody's legs: dots to each side, up and down
    REACH = 128                                         # how far out of view a patch is got ready for painting

    def __init__(self, canvas, meadow=None, scale=3, view=(320, 180), tag="living_grass", budget=.004, sowing=.002):
        self.canvas, self.view, self.tag, self.budget, self.sowing = canvas, view, tag, budget, sowing
        self.dot = scale * getattr(canvas, "scale_units", 12) / 12      # the window's own pixels to one of ours
        self.sheet = pygame.Surface((view[0] + 2, view[1] + 2), 0, 32)  # a dot over, for when the camera is between two
        self.picture = Sheet(canvas, self.sheet, self.dot)
        self.item = tk.Canvas.create_image(canvas, 0, 0, anchor="nw", image=self.picture.name, tags=tag)
        self.fronts = []                                # (item, picture) for the grass before one person's legs
        self.lights = ()                                # what shines on the ground: (picture, left, top)
        self.stirred = 0
        self.turn(meadow)

    def turn(self, meadow):
        """To another country."""
        self.meadow, self.camera, self.corner, self.now = meadow, None, (0, 0), 0.0
        self.seen, self.ahead, self.within = [], [], None

    def close(self):
        """Give its pictures back. The canvas items go with the canvas."""
        for picture in (self.picture, *(picture for _, picture in self.fronts)):
            picture.close()
        self.fronts = []

    def _across(self, dots, camera):
        """Where on the canvas something is, across or down."""
        return round(dots * self.dot) - round(camera * self.dot)

    def update(self, camera, now, clock):
        """Move with the camera, and stir what there is time for. clock: a stopwatch, in seconds."""
        started, meadow, (w, h) = clock(), self.meadow, PATCH
        self.now = now
        if camera != self.camera:
            self.camera = camera
            self.corner = left, top = floor(camera[0]), floor(camera[1])
            within = left // w, top // h, (left + self.view[0] + 1) // w, (top + self.view[1] + 1) // h
            if within != self.within:
                self.within = x0, y0, x1, y1 = within
                self.seen = [meadow.patch((x, y)) for y in range(max(0, y0), min(meadow.rows, y1 + 1))
                             for x in range(max(0, x0), min(meadow.columns, x1 + 1))]
                self._look_ahead()
        waiting, wave = [], meadow.wave(now)
        for patch in self.seen:
            if patch.when is None:
                self._stir(patch, now)
                continue
            flows = len(patch.base) > 1 and patch.wave != wave
            if patch.bare and not flows:
                continue
            age = (now - patch.when) / (self.WADED if meadow._near(patch) else self.EVERY)
            if age >= 1 or age < 0 or flows:
                waiting.append((-abs(age), patch.key, patch))
        for _, _, patch in sorted(waiting):
            if clock() - started > self.budget:
                break
            self._stir(patch, now)
        left, top = self.corner
        wide, high = meadow.ground.get_size()
        if left < 0 or top < 0 or left + self.sheet.get_width() > wide or top + self.sheet.get_height() > high:
            self.sheet.fill(PAST)                       # a view that shakes can look over the edge of the map
        if top < 0 and meadow.high_wall:
            art, x = meadow.high_wall
            self.sheet.blit(art, (x - left, -art.get_height() - top))
        self.sheet.blits([(patch.picture, (patch.key[0] * w - left, patch.key[1] * h - top)) for patch in self.seen], False)
        if meadow.grove:
            meadow.grove.paint(self.sheet, left, top, now)
        self.light(self.sheet, left, top)
        tk.Canvas.coords(self.canvas, self.item, self._across(left, camera[0]), self._across(top, camera[1]))
        self.picture.changed()
        until = clock() + self.sowing
        while self.ahead and clock() < until:
            _, key, ready = self.ahead[-1]
            if not ready:
                done = meadow.tend(key)
            else:
                patch, done = meadow.patch(key), True
                if patch.draw is None:
                    meadow._lay_out(patch)
            if done:
                self.ahead.pop()
        if meadow.grove and not self.ahead:
            meadow.grove.tend(clock, until)

    def light(self, surface, left, top):
        """What the sky and the lamps make of a picture of this part of the meadow."""
        if self.meadow.sky:
            self.meadow.sky.shade(surface, left, top, self.now)
        for picture, x, y in self.lights:
            surface.blit(picture, (x - left, y - top))

    def _look_ahead(self):
        """What there is still to be planted, and got ready to be painted. The next thing to do is the last in the list."""
        (w, h), (wide, high), meadow = PATCH, self.view, self.meadow
        x, y = self.corner[0] + wide / 2, self.corner[1] + high / 2
        self.ahead = []
        for cy in range(meadow.rows):
            for cx in range(meadow.columns):
                patch = meadow.patches.get((cx, cy))
                if patch and patch.draw is not None:
                    continue
                far = max(abs((cx + .5) * w - x) - (wide + w) / 2, abs((cy + .5) * h - y) - (high + h) / 2)
                if patch is None or patch.growing:
                    self.ahead.append((far, (cx, cy), False))
                if far < self.REACH:                    # it needs the ones round it, so they go first
                    self.ahead.append((far + w + 1, (cx, cy), True))
        self.ahead.sort(reverse=True)

    def _stir(self, patch, now):
        self.meadow.stir(patch, now)
        self.meadow.paint(patch)
        self.stirred += 1

    def wade(self, people, stack=True):
        """The grass that stands before people's legs. people: (canvas item, x, y) with x, y the dot between their feet.
        stack: put each just over whoever it is in front of. Nothing need be if nobody has moved."""
        c, size = self.canvas, (self.WIDE * 2 + 1, self.HIGH + self.DEEP)
        while len(self.fronts) < len(people):
            picture = Sheet(c, pygame.Surface(size, 0, 32), self.dot, pygame.Surface(size, 0, 32))
            self.fronts.append((tk.Canvas.create_image(c, 0, 0, anchor="nw", image=picture.name, tags=self.tag + "_front", state="hidden"), picture))
        for n, (item, picture) in enumerate(self.fronts):
            place = n < len(people) and self.meadow.before(*people[n][1:], picture, self.WIDE, self.HIGH, self.DEEP, self.light)
            if not place:
                c.itemconfigure(item, state="hidden")
                continue
            picture.changed()
            tk.Canvas.coords(c, item, self._across(place[0], self.camera[0]), self._across(place[1], self.camera[1]))
            c.itemconfigure(item, state="normal")
            if stack:
                c.tag_raise(item, people[n][0])


class Adrift:
    """What the wind shakes loose and people kick up: seeds that sail off on a gust, and bits of grass that don't."""

    SEEDS, BITS = 14, 12

    def __init__(self, layer, seed=9):
        self.layer, self.rng = layer, Random(seed)
        self.items = [tk.Canvas.create_rectangle(layer.canvas, 0, 0, 0, 0, width=0, outline="", state="hidden", tags=layer.tag + "_adrift")
                      for _ in range(self.SEEDS + self.BITS)]
        self.flying = [None] * len(self.items)          # x, y, height, going across, up, age, life, and what: a seed, a needle, or neither
        self.when = None

    @property
    def meadow(self):
        return self.layer.meadow

    def clear(self):
        self.flying = [None] * len(self.items)
        self.layer.canvas.itemconfigure(self.layer.tag + "_adrift", state="hidden")

    def _launch(self, slots, x, y, up, across, rise, life, colour, seed):
        n = next((k for k in slots if self.flying[k] is None), None)
        if n is not None:
            self.flying[n] = [x, y, up, across, rise, 0.0, life, seed]
            self.layer.canvas.itemconfigure(self.items[n], fill="#%02x%02x%02x" % colour, state="normal")

    def kick(self, x, y, across):
        """Somebody has put a foot down in long grass here."""
        near = self.meadow.patch((int(x) // PATCH[0], int(y) // PATCH[1])).own
        for i in self.rng.sample(near, min(len(near), 24)):
            if self.meadow.size[i] > 4 and abs(self.meadow.x[i] - x) < 9 and abs(self.meadow.y[i] - y) < 7:
                self._launch(range(self.SEEDS, len(self.items)), self.meadow.x[i], y, 4, across * .25 + self.rng.uniform(-16, 16),
                             self.rng.uniform(24, 46), 1.1, _ramp(self.meadow.banks[i].ramp, self.rng.uniform(3, 4.6)), None)
                break

    def update(self, now, camera):
        since = 0 if self.when is None else min(.05, now - self.when)
        self.when = now
        m, wind, rng, layer = self.meadow, self.meadow.wind, self.rng, self.layer
        shift = wind.shift(now)
        if layer.seen and rng.random() < since * 5 * wind.strength:
            patch = rng.choice(layer.seen)
            if patch.own:
                i = rng.choice(patch.own)
                if m.size[i] > 4 and wind.gusts[(m.at[i] + shift) & wind.MASK] > .6:
                    self._launch(range(self.SEEDS), m.x[i], m.y[i], 6, 0, rng.uniform(5, 12), rng.uniform(2.4, 4.6),
                                 rng.choice(((250, 240, 206), (236, 214, 150), (244, 236, 220))), "seed")
        if m.grove and rng.random() < since * 7 * wind.strength:
            off = m.grove.shed(now, rng)
            if off:
                x, y, up, colour = off
                self._launch(range(self.SEEDS), x, y, up, 10, -4, 6, colour, "needle")
        dot = layer.dot
        for n, f in enumerate(self.flying):
            if f is None:
                continue
            f[5] += since
            if f[5] > f[6] or f[2] < 0:
                self.flying[n] = None
                layer.canvas.itemconfigure(self.items[n], state="hidden")
                continue
            if f[7]:                                    # it goes with the gust it is in, a seed up and down, a needle always down
                g = wind.gusts[(wind.index(f[0] + 4096, f[1]) + shift) & wind.MASK] * wind.strength
                f[3] += (14 * min(1, wind.strength * 1.6) + 66 * g - f[3]) * min(1, since * 3)
                rise = 5 * sin(f[5] * 3.1 + n) + 5 * g - 1.5 if f[7] == "seed" else 5 * sin(f[5] * 5 + n) - 13
                f[4] += (rise - f[4]) * min(1, since * 4)
            else:
                f[3] *= 1 - 2.2 * since
                f[4] -= 95 * since
            f[0] += f[3] * since
            f[2] += f[4] * since
            x, y = layer._across(floor(f[0]), camera[0]), layer._across(floor(f[1] - f[2]), camera[1])
            tk.Canvas.coords(layer.canvas, self.items[n], x, y, x + dot, y + dot)
