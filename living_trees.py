"""Living trees: pines grown by rule, one layer of boughs on another, that give to the same wind as the grass (living_grass.py).

Nothing here is drawn by hand and no frame is stored on disk. A pine is a trunk with four to six skirts of boughs on it, and
each skirt is a picture of its own. A gust bends the trunk, the more the higher up; the boughs swing on it by themselves,
quicker than it does, the lee side lifting and the weather side pressed in; and what is blown over shows its paler side. So a
gust can be seen to come over the meadow, go into the wood, and run on through it from crown to crown.

    Kind      what sort of pine grows somewhere: its colours, and what the weather has made of its shape
    Pines     pictures of skirts and trunks of one kind, each made the first time it is wanted
    Grove     where the trees of one country stand, and a painter for all of them in view
    Lone      one that stands among houses, where people can walk behind it: a picture of its own on the canvas

They are painted at the ground's own size (16 dots a tile), over the grass and under the clouds' shadows (Layer in
living_grass.py). Where they stand is settled by whoever painted the woods (prepare_woods.py). field_grass.py is where the game
has them, round the Sunrest fields, along the Mill Road and at the gate of the Drovers' Road, and tree_lab.py a corner of the
fields to try things in.
"""

from bisect import bisect_left
from math import floor, pi, sin
from random import Random
from typing import NamedTuple

import pygame

from living_grass import CLEAR, _mix, _ramp
from sheet_image import Sheet

WIDE = 32                                               # how wide a pine is, in dots. It is 48, 64 or 80 high
MIDDLE = 16.0
LEANS = range(-2, 7)                                    # how many dots the hem of a skirt is blown over
LIGHTS = 4
STEP, TONES = 6, 36                                     # a tone is one part in STEP of the way from one green to the next
BARK = 40                                               # from here on it's the trunk's colours,
BURNT = 60                                              # and from here needles the wind has browned

# Foot to tip, as the pines have always been (prepare_town_tiles.PINES), with one paler at the end for a bough blown over.
GREENS = {
    "deep": ((16, 30, 26), (26, 44, 34), (38, 60, 42), (54, 78, 50), (74, 98, 58), (98, 120, 68), (126, 144, 84)),
    "fir": ((14, 28, 34), (22, 42, 46), (32, 58, 58), (46, 76, 70), (64, 96, 84), (90, 120, 100), (118, 144, 118)),
    "moss": ((24, 34, 20), (36, 50, 26), (52, 68, 32), (72, 88, 40), (98, 110, 50), (130, 136, 66), (156, 158, 84)),
}
WOOD = ((42, 24, 22), (68, 40, 30), (98, 60, 42), (128, 82, 56), (156, 108, 74))


class Kind(NamedTuple):
    greens: dict = GREENS
    wood: tuple = WOOD
    burnt: tuple = None                                 # what colour some of its boughs have gone on the weather side
    thin: float = 0                                     # how sparse its boughs are
    flag: float = 0                                     # how much shorter they have grown on the weather side
    stoop: float = .06                                  # how far over it stands on a still day, for how far a gale puts it


PINE = Kind()
# Up on the Drovers' Road, where it blows all year: grey-green and slate, violet in the shade like the ridge behind them, the
# palest of them bleached like the bent grass, on silver trunks. They have few boughs, and those have grown away from the wind.
MOOR_PINE = Kind({
    "deep": ((26, 30, 36), (36, 46, 44), (50, 64, 54), (68, 84, 64), (90, 106, 78), (118, 130, 96), (150, 154, 122)),
    "fir": ((26, 30, 40), (38, 48, 54), (54, 68, 70), (74, 90, 88), (98, 114, 106), (126, 140, 128), (158, 166, 152)),
    "moss": ((34, 34, 34), (50, 52, 40), (70, 72, 48), (92, 94, 60), (118, 118, 76), (146, 142, 98), (176, 168, 128)),
}, ((42, 36, 42), (66, 58, 60), (94, 86, 84), (124, 116, 110), (154, 146, 136)),
    ((38, 34, 36), (54, 48, 44), (76, 66, 52), (100, 86, 62), (126, 108, 76), (152, 134, 96), (178, 160, 120)), .8, .34, .3)

# In Windehus they are out of the wind between their walls, and somebody sees to them: full, upright and neat at the hem. They
# stand before gold and green, so they are a deep, cool green themselves, as they were painted, with a little of the gold
# on the tips.
TOWN_PINE = Kind({
    "deep": ((12, 22, 24), (18, 34, 32), (28, 52, 40), (44, 76, 48), (66, 102, 56), (98, 128, 66), (138, 150, 82)),
    "fir": ((12, 22, 32), (18, 36, 44), (28, 54, 58), (46, 80, 74), (70, 106, 88), (102, 132, 104), (138, 156, 120)),
    "moss": ((18, 28, 20), (28, 42, 24), (44, 62, 30), (66, 86, 38), (94, 110, 46), (128, 134, 58), (162, 158, 78)),
}, WOOD, None, -.1, 0, 0)


class Skirt(dict):
    """One layer of a pine's boughs, blown over by this many dots: {lean: picture}, in numbers that say how light each dot is.
    The boughs hang from the trunk like the slats of a fan, the ones at the sides behind and those towards us before them."""

    def __init__(self, tiers, seed, layer, kind=PINE):
        super().__init__()
        rng = Random(f"{tiers} {seed} {layer}")
        ground = tiers * 16 - 3
        apex, low, layers = 1, ground - 7, tiers + 1
        widest = 13.0 if tiers <= 3 else 14.2
        hem = lambda i: apex + (low - apex) * ((i + 1) / layers) ** .88
        cone = lambda y: widest * max(0.0, (y - apex) / (low - apex)) ** .92
        self.top = apex if not layer else hem(layer - 1) - 5
        self.hem = hem(layer)
        self.half = cone(self.hem) + 1.6 + rng.uniform(-.5, .5)
        self.root = 0 if not layer else cone(self.top) * .2
        self.layer, self.high = layer, max(0, (low - self.hem) / (low - apex))      # how far up the tree its hem is, 0 to 1
        self.flag, self.thin = kind.flag, kind.thin
        n = max(3, round(self.half * 2 / (3.7 + kind.thin))) | 1
        self.boughs = []
        for k in range(n):
            out = 2 * k / (n - 1) - 1
            self.boughs.append((out + rng.uniform(-.5, .5) / n, rng.uniform(-1.3, 1.1), rng.uniform(-.35, .35), rng.randrange(3)))
        self.boughs.sort(key=lambda b: -abs(b[0]))
        self.burnt = {b for b in self.boughs if kind.burnt and b[0] < -.3 and layer and rng.random() < .16}
        self.left, self.up = -10, int(self.top) - 4     # where a picture of it goes, from the tree's own corner
        self.size = WIDE + 20, int(self.hem - self.top) + 12

    def __missing__(self, lean):
        wide, high = self.size
        dots = bytearray(wide * high)
        cx, top, deep = MIDDLE - self.left, self.top - self.up, self.hem - self.top
        # The dark in among the boughs, so that nothing shows through between two of them.
        for y in range(round(top), round(top + deep - self.thin * 3) - 1):
            t = max(0, (y - top) / deep)
            half = self.root + (self.half - self.root) * t ** .9 - (2.2 + self.thin if self.layer else .4)
            weather = half * (1 - self.flag * t)
            for x in range(round(cx - weather + lean * t * t * .8), round(cx + half + lean * t * t * .8)) if t > .15 or not self.layer else ():
                dots[y * wide + x] = 1 + STEP // 2
        for bough in self.boughs:
            self._bough(dots, cx, top, deep, lean, *bough, BURNT if bough in self.burnt else 1)
        if not self.layer:                              # the leader, at the very top
            dots[(round(top) - 1) * wide + round(cx)] = 1 + 3 * STEP
        self[lean] = pic = pygame.image.frombuffer(dots, self.size, "P")
        return pic

    def _bough(self, dots, cx, top, deep, lean, out, longer, tone, spray, ink):
        lift = lean * (.42 * max(0, out) - .14 * max(0, -out))              # the lee side lifts, the weather side is pressed down
        reach = self.half * (1 + self.flag * (out if out < 0 else out * .2))
        x0, x1 = cx + out * self.root, cx + out * reach
        y1 = top + deep - 1.2 + 2.6 * out * out + longer * (1 + self.thin) * min(1, deep / 9) + self.flag * min(0, out) * 5
        broad = min(2.9, 1.0 + self.half * .15) * (1 - abs(out) * .15)
        steps, wide, last = max(4, round((y1 - top) * 1.25)), self.size[0], TONES - 1
        shine = .35 + tone - out * .85 + (self.high - .4) * 1.1             # the crown is up in the light, the skirts below it aren't
        for k in range(steps + 1):
            t = k / steps
            x = x0 + (x1 - x0) * t ** .8 + lean * t ** 1.4
            y = top + (y1 - top) * t + sin(t * pi) * abs(out) * -1.4 - lift * t * t
            half = broad * min(1, (.2 + t * 1.4) if self.layer else (.1 + t * .8)) * min(1, (1 - t) * 2.6 + .1)
            row, needles, along = round(y) * wide, round(y) + spray, shine + 2.45 * t
            for px in range(round(x - half), round(x + half) + 1):
                side = (px - x) / (broad + .5)
                light = along - side * .7
                light += (.5, .3, -.3, -.45)[(needles + abs(round(px - x))) % 4] * min(1, .3 + t)      # needles, either side of a twig
                if t > .86 and side < .4:
                    light += .75                        # and pale at the end, where this year's grew
                if not self.layer:
                    light += 1.5 * (1 - t)              # the very top of it is in the sun
                elif t < .3:
                    light = min(light, .55 - out * .3)  # in the shade of the skirt above
                tone = round(light * STEP)
                dots[row + px] = ink + (0 if tone < 0 else last if tone > last else tone)


class Pines:
    """Pictures of the parts of one kind of pine, in its greens."""

    def __init__(self, kind=PINE):
        self.kind, self.skirts, self.banks, self.feet = kind, {}, {}, {}
        self.inks = [{hue: self._ink(greens, light) for hue, greens in kind.greens.items()} for light in range(LIGHTS)]

    def _ink(self, greens, light):
        ink = [CLEAR] * 256
        dead = [_mix(a, b, .55) for a, b in zip(greens, self.kind.burnt or greens)]
        for first, colours in ((1, greens), (BURNT, dead)):
            for k in range(TONES):
                tone = k / STEP
                ink[first + k] = _ramp(colours, tone + (light - 1) * .5 * min(1, tone / 2))     # what's in the shade stays there
        for k in range(16):
            ink[BARK + k] = _ramp(self.kind.wood, k / 4)
        return ink

    def pine(self, tiers, hue, seed):
        """A pine's skirts, the lowest first: (skirt, bank) each. bank[lean, light] is its picture, once it's been made."""
        parts = []
        for layer in reversed(range(tiers + 1)):
            key = tiers, seed, layer
            if key not in self.skirts:
                self.skirts[key] = Skirt(*key, self.kind)
            parts.append((self.skirts[key], self.banks.setdefault((key, hue), {})))
        return parts

    def grow(self, skirt, bank, hue, lean, light):
        plain = skirt[lean]
        plain.set_palette(self.inks[light][hue])
        bank[lean, light] = pic = self._cut(plain)
        return pic

    @staticmethod
    def _cut(plain):
        pic = pygame.Surface(plain.get_size(), 0, 32)
        pic.blit(plain, (0, 0))
        pic.set_colorkey(CLEAR, pygame.RLEACCEL)
        return pic

    def foot(self, tiers, seed):
        """The trunk where it shows below the boughs, and its roots. The shade round it is on the ground (floor.png)."""
        key = seed % 3
        if key not in self.feet:
            rng = Random(f"foot {key}")
            pic = pygame.Surface((WIDE, 16), 0, 8)
            for y in range(2, 14):
                for x, tone in ((14, 2.6), (15, 3.4), (16, 2.4), (17, 1.3)):
                    if x > 14 or y > 11:
                        pic.set_at((x, y), BARK + max(0, min(15, round((tone - (rng.random() > .75) * .9) * 4))))
            for x, y, tone in ((13, 13, 2.6), (18, 12, 1.2), (18, 13, 1.6), (19, 13, 1.0), (12, 14, 2.0), (20, 14, .8), (16, 14, 1.4)):
                pic.set_at((x, y), BARK + round(tone * 4))
            pic.set_palette(self.inks[1]["deep"])
            self.feet[key] = self._cut(pic)
        return self.feet[key]


def gloom(size, wood, tile=16):
    """How dark it is in under the trees, as a picture to lay over them: the further in from the edge of the wood, the darker.
    wood: the tiles it stands on."""
    wide, high = size[0] // tile, size[1] // tile
    deep = {t: 0 for t in wood}
    edge = {(x, y) for x, y in wood if any((x + dx, y + dy) not in wood and 0 <= x + dx < wide and 0 <= y + dy < high
                                           for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))}
    left, at = set(wood) - edge, 0
    while edge:
        at += 1
        deep.update(dict.fromkeys(edge, at))
        edge = {(x + dx, y + dy) for x, y in edge for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))} & left
        left -= edge
    small = pygame.Surface((wide + 2, high + 2), 0, 32)
    for y in range(high + 2):
        for x in range(wide + 2):
            level = round(255 * (1 - min(.4, max(0, deep.get((max(0, min(wide - 1, x - 1)), max(0, min(high - 1, y - 1))), 0) - 1) * .1)))
            small.set_at((x, y), (level, level, min(255, level + 4)))
    whole = pygame.transform.smoothscale(small, ((wide + 2) * tile, (high + 2) * tile))
    return whole.subsurface((tile, tile, *size)).copy()


class Grove:
    """The trees of one country. trees: (foot, left, tiers, hue, seed) for each, in dots, the furthest back first.

    They meet the same gusts the grass does, in the same place and at the same moment, but are slower to answer: a tree is a
    great weight on a long spring, and its boughs small ones on short springs."""

    TRUNK, BOUGHS = (9.0, 1.5), (30.0, 3.2)             # how stiff, and how soon it settles
    GIVES = .062                                        # how far a crown goes over, for the height of the tree
    HEM = 3.6                                           # and the hem of a skirt, in dots

    def __init__(self, trees, wind, pines=None, gloom=None):
        self.wind, self.pines, self.gloom = wind, pines or Pines(), gloom
        self.trunk = wind.answer(*self.TRUNK)
        self.boughs = [wind.level(swing) for swing in wind.answer(*self.BOUGHS)]
        self.poses, self.strength = [], None            # for each level, which picture of a skirt it is, at this strength
        self.trees = []
        rng = Random(41)
        for foot, left, tiers, hue, seed in sorted(trees, key=lambda t: t[:2]):
            at = wind.index(left + MIDDLE + 4096, foot)
            give = tiers * 16 * self.GIVES * rng.uniform(.8, 1.2)
            top = foot - tiers * 16
            parts = [(skirt, bank, left + skirt.left, top + skirt.up, give * skirt.high ** 1.5,
                      (at + skirt.layer + rng.randrange(3)) & wind.MASK) for skirt, bank in self.pines.pine(tiers, hue, seed)]
            self.trees.append((foot, left, top, hue, at, self.pines.foot(tiers, seed), parts))
        self.feet = [tree[0] for tree in self.trees]
        self.near, self.within, self.shown, self.when = [], None, [], None
        self.waiting = self._wanted()

    def _blow(self, strength):
        """Which picture a skirt has at each level its boughs can have swung to: how far its hem is over, and how light it is."""
        self.strength, self.poses, wind = strength, [], self.wind
        for level in range(wind.LEVELS):
            swing = strength * (wind.LEAST + (wind.MOST - wind.LEAST) * (level + .5) / wind.LEVELS)
            lean = floor(swing * self.HEM + .5)
            self.poses.append((max(LEANS[0], min(LEANS[-1], lean)), 3 if swing > .8 else 2 if swing > .5 else 1 if swing > .12 else 0))

    def _wanted(self):
        """Every picture there will be a use for sooner or later."""
        self._blow(1.0)
        poses, done = sorted({self.poses[level] for level in self.boughs}), set()
        for _, _, _, hue, _, _, parts in self.trees:
            for skirt, bank, *_ in parts:
                if id(bank) not in done:
                    done.add(id(bank))
                    for pose in poses:
                        yield skirt, bank, hue, pose

    def tend(self, clock, until):
        """Paint the pictures nobody has wanted yet, while there is time."""
        while self.waiting and clock() < until:
            skirt, bank, hue, pose = next(self.waiting, (None,) * 4)
            if skirt is None:
                self.waiting = None
            elif pose not in bank:
                self.pines.grow(skirt, bank, hue, *pose)

    def shed(self, now, rng):
        """Somewhere a gust has hold of a tree, and a needle comes off it: x, y, how high up, and its colour. Or None."""
        if not self.near:
            return None
        foot, left, top, hue, at, _, _ = rng.choice(self.near)
        if self.wind.gusts[(at + self.wind.shift(now)) & self.wind.MASK] < .6:
            return None
        up = rng.uniform(.25, .9)                       # the higher, the nearer the trunk
        return left + MIDDLE + rng.uniform(-1, 1) * 14 * (1 - up), foot, up * (foot - top), _ramp(self.pines.kind.greens[hue], rng.uniform(3.4, 5.4))

    def _pose(self, shift):
        """Every tree in view as it stands: (picture, x, y) for each of its parts, back to front."""
        trunk, boughs, mask, strength = self.trunk, self.boughs, self.wind.MASK, self.wind.strength
        grow, stoop, shown = self.pines.grow, self.pines.kind.stoop, []
        if strength != self.strength:
            self._blow(strength)
        poses = self.poses
        for foot, left, top, hue, at, base, parts in self.near:
            shown.append((base, left, foot - 16))
            over = stoop + trunk[(at + shift) & mask] * strength
            for skirt, bank, x, y, give, own in parts:
                pose = poses[boughs[(own + shift) & mask]]
                shown.append((bank.get(pose) or grow(skirt, bank, hue, *pose), int(x + over * give + .5), y))
        return shown

    def paint(self, sheet, left, top, now):
        """Every tree in view, on this picture of the country from left, top."""
        w, h = sheet.get_size()
        shift = self.wind.shift(now)
        within = left // 16, top // 16
        if within != self.within:
            self.within = within
            x0, y0 = within[0] * 16, within[1] * 16
            x1, y1 = x0 + w + 16, y0 + h + 16
            self.near = [t for t in self.trees[bisect_left(self.feet, y0):bisect_left(self.feet, y1 + 80)]
                         if x0 - WIDE - 12 < t[1] < x1 + 6 and t[2] < y1]
            self.when = None
        if not self.near:
            return
        if self.when != (shift, self.wind.strength):
            self.when = shift, self.wind.strength
            self.shown = self._pose(shift)
        sheet.blits([(picture, (x - left, y - top)) for picture, x, y in self.shown], False)
        if self.gloom:
            sheet.blit(self.gloom, (0, 0), (left, top, w, h), pygame.BLEND_RGB_MULT)


class Lone:
    """A tree that stands by itself on a street, with people going by before it and behind. Its picture goes on the canvas among
    everything else there: canvas.create_image(..., image=lone.picture), its top left corner at lone.left, lone.top."""

    def __init__(self, canvas, tree, wind, pines, dot):
        self.grove = Grove([tree], wind, pines)
        self.grove.near = self.grove.trees
        foot, left, tiers, *_ = tree
        self.left, self.top = left - 12, foot - tiers * 16 - 6
        size = WIDE + 32, tiers * 16 + 8
        self.picture = Sheet(canvas, pygame.Surface(size, 0, 32), dot, pygame.Surface(size, 0, 32))
        self.stands = None

    def paint(self, now, light):
        """As it stands at this moment. light(surface, left, top) puts it in the same light as the country round it."""
        grove, picture = self.grove, self.picture
        stands = grove._pose(grove.wind.shift(now))
        surface = picture.surface
        surface.fill(CLEAR)
        surface.blits([(part, (x - self.left, y - self.top)) for part, x, y in stands], False)
        if stands != self.stands:
            self.stands = stands
            self.holes = pygame.mask.from_threshold(surface, CLEAR, (1, 1, 1, 255))
            self.holes.to_surface(picture.mask, setcolor=(255, 255, 255), unsetcolor=(0, 0, 0))
        light(surface, self.left, self.top)
        self.holes.to_surface(surface, setcolor=(0, 0, 0), unsetcolor=None)
        picture.changed()

    def close(self):
        self.picture.close()
