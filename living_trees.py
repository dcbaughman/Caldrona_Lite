"""Living trees: pines grown by rule, one layer of boughs on another, that give to the same wind as the grass (living_grass.py).

Nothing here is drawn by hand and no frame is stored on disk. A pine is a trunk with four to six skirts of boughs on it, and
each skirt is a picture of its own. A gust bends the trunk, the more the higher up; the boughs swing on it by themselves,
quicker than it does, the lee side lifting and the weather side pressed in; and what is blown over shows its paler side. So a
gust can be seen to come over the meadow, go into the wood, and run on through it from crown to crown.

    Pines     pictures of skirts and trunks, each made the first time it is wanted
    Grove     where the trees of one country stand, and a painter for all of them in view

They are painted at the ground's own size (16 dots a tile), over the grass and under the clouds' shadows (Layer in
living_grass.py). Where they stand is settled by whoever painted the woods (prepare_woods.py). field_grass.py is where the game
has them, round the Sunrest fields and along the Mill Road, and tree_lab.py a corner of the fields to try things in.
"""

from bisect import bisect_left
from math import floor, pi, sin
from random import Random

import pygame

from living_grass import CLEAR, _ramp

WIDE = 32                                               # how wide a pine is, in dots. It is 48, 64 or 80 high
MIDDLE = 16.0
LEANS = range(-2, 7)                                    # how many dots the hem of a skirt is blown over
LIGHTS = 4
STEP, TONES = 6, 36                                     # a tone is one part in STEP of the way from one green to the next
BARK = 40                                               # from here on it's the trunk's colours

# Foot to tip, as the pines have always been (prepare_town_tiles.PINES), with one paler at the end for a bough blown over.
GREENS = {
    "deep": ((16, 30, 26), (26, 44, 34), (38, 60, 42), (54, 78, 50), (74, 98, 58), (98, 120, 68), (126, 144, 84)),
    "fir": ((14, 28, 34), (22, 42, 46), (32, 58, 58), (46, 76, 70), (64, 96, 84), (90, 120, 100), (118, 144, 118)),
    "moss": ((24, 34, 20), (36, 50, 26), (52, 68, 32), (72, 88, 40), (98, 110, 50), (130, 136, 66), (156, 158, 84)),
}
WOOD = ((42, 24, 22), (68, 40, 30), (98, 60, 42), (128, 82, 56), (156, 108, 74))


class Skirt(dict):
    """One layer of a pine's boughs, blown over by this many dots: {lean: picture}, in numbers that say how light each dot is.
    The boughs hang from the trunk like the slats of a fan, the ones at the sides behind and those towards us before them."""

    def __init__(self, tiers, seed, layer):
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
        n = max(3, round(self.half * 2 / 3.7)) | 1
        self.boughs = []
        for k in range(n):
            out = 2 * k / (n - 1) - 1
            self.boughs.append((out + rng.uniform(-.5, .5) / n, rng.uniform(-1.3, 1.1), rng.uniform(-.35, .35), rng.randrange(3)))
        self.boughs.sort(key=lambda b: -abs(b[0]))
        self.left, self.up = -10, int(self.top) - 4     # where a picture of it goes, from the tree's own corner
        self.size = WIDE + 20, int(self.hem - self.top) + 12

    def __missing__(self, lean):
        wide, high = self.size
        dots = bytearray(wide * high)
        cx, top, deep = MIDDLE - self.left, self.top - self.up, self.hem - self.top
        # The dark in among the boughs, so that nothing shows through between two of them.
        for y in range(round(top), round(top + deep) - 1):
            t = max(0, (y - top) / deep)
            half = self.root + (self.half - self.root) * t ** .9 - (2.2 if self.layer else .4)
            for x in range(round(cx - half + lean * t * t * .8), round(cx + half + lean * t * t * .8)) if t > .15 or not self.layer else ():
                dots[y * wide + x] = 1 + STEP // 2
        for out, longer, tone, spray in self.boughs:
            self._bough(dots, cx, top, deep, lean, out, longer, tone, spray)
        if not self.layer:                              # the leader, at the very top
            dots[(round(top) - 1) * wide + round(cx)] = 1 + 3 * STEP
        self[lean] = pic = pygame.image.frombuffer(dots, self.size, "P")
        return pic

    def _bough(self, dots, cx, top, deep, lean, out, longer, tone, spray):
        lift = lean * (.42 * max(0, out) - .14 * max(0, -out))              # the lee side lifts, the weather side is pressed down
        x0, x1 = cx + out * self.root, cx + out * self.half
        y1 = top + deep - 1.2 + 2.6 * out * out + longer * min(1, deep / 9)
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
                dots[row + px] = 1 + (0 if tone < 0 else last if tone > last else tone)


class Pines:
    """Pictures of the parts of pines, in their greens."""

    def __init__(self):
        self.skirts, self.banks, self.feet = {}, {}, {}
        self.inks = [{hue: self._ink(greens, light) for hue, greens in GREENS.items()} for light in range(LIGHTS)]

    @staticmethod
    def _ink(greens, light):
        ink = [CLEAR] * 256
        for k in range(TONES):
            tone = k / STEP
            ink[1 + k] = _ramp(greens, tone + (light - 1) * .5 * min(1, tone / 2))      # what's in the shade stays there
        for k in range(16):
            ink[BARK + k] = _ramp(WOOD, k / 4)
        return ink

    def pine(self, tiers, hue, seed):
        """A pine's skirts, the lowest first: (skirt, bank) each. bank[lean, light] is its picture, once it's been made."""
        parts = []
        for layer in reversed(range(tiers + 1)):
            key = tiers, seed, layer
            if key not in self.skirts:
                self.skirts[key] = Skirt(*key)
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
        return left + MIDDLE + rng.uniform(-1, 1) * 14 * (1 - up), foot, up * (foot - top), _ramp(GREENS[hue], rng.uniform(3.4, 5.4))

    def _pose(self, shift):
        """Every tree in view as it stands: (picture, x, y) for each of its parts, back to front."""
        trunk, boughs, mask, strength = self.trunk, self.boughs, self.wind.MASK, self.wind.strength
        grow, shown = self.pines.grow, []
        if strength != self.strength:
            self._blow(strength)
        poses = self.poses
        for foot, left, top, hue, at, base, parts in self.near:
            shown.append((base, left, foot - 16))
            over = .06 + trunk[(at + shift) & mask] * strength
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
