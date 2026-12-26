"""Draw what lives in the Old Waterway: Sumpmaw, the drain toads, the rats, the murklings and the Dregs.

Writes into assets/battle/ (native pixels, shown at 2x):
    sumpmaw.png, sumpmaw-breath.png, sumpmaw-swollen.png    the boss at rest, breathing, and holding a breath
    sumpmaw-call.png                                        the boss croaking the Red Call, its throat aglow
    drain-toad, bilge-rat, murkling .png and their -stride.png atlases
    dreg-vetch, dreg-bruiser, dreg-thief .png               32 x 32 fighters and their -stride.png atlases
    waterway-glow-0..2, waterway-clear-glow-0..2 .png        the backdrop, 960 x 320, foul and clean
and into assets/waterway/ sumpmaw-field.png, the boss in its pool: eyes shut, one open, both open.

The animals are built out of ellipsoids and lit from the upper right, then cut down to a few flat
steps of colour with ink where one part passes in front of another.

Run with the project venv (pygame):  python prepare_waterway_foes.py [battle folder] [waterway folder]
or, to redraw Sumpmaw alone:          python prepare_waterway_foes.py --sumpmaw
"""
from math import cos, exp, hypot, pi, sin, sqrt
from pathlib import Path
import random
import sys

import pygame

import prepare_dregs

from prepare_spillway import COOL, DEEP, WARM, rgb, threshold
from prepare_waterway import MURK, wave
from prepare_town_tiles import IRON, MOSS, WOOD, mix, noise, put, ramp, surface

ASSETS = Path(__file__).resolve().parent / "assets"
INK = (14, 13, 16)
HIDE = rgb("0b1110", "142220", "20362c", "345035", "54703c", "82924a", "b8b86a")
PALE = rgb("241a16", "45332a", "705640", "a08258", "cbb17c", "ebdcaa")
EYE = rgb("4a1f08", "a4520f", "e69a1d", "ffd446", "fff3a8")
MAW = rgb("22080f", "4c1220", "862636", "bf4c56")
BONE = rgb("6d5c40", "b09a6c", "e6d8a8", "fff6d4")
HOOP = rgb("1c1718", "45332c", "7a4e34", "b07a4a", "d8ab72")
STAVE = rgb("241610", "432a1c", "6b452c", "95653e", "bd8a58")
LIGHT = (.46, -.72, .52)


class Part:
    """An ellipsoid: centre and radii in px (z toward the viewer), turned in the picture plane."""

    def __init__(self, colors, center, radii, turn=0, bump=0, group=None, lift=0):
        self.colors, (self.x, self.y, self.z), (self.a, self.b, self.c) = colors, center, radii
        self.cos, self.sin, self.bump, self.group, self.lift = cos(turn), sin(turn), bump, group, lift

    def hit(self, x, y):
        """(depth, normal) of the surface under this pixel, or None."""
        dx, dy = x - self.x, y - self.y
        u, v = (dx * self.cos + dy * self.sin) / self.a, (dy * self.cos - dx * self.sin) / self.b
        inside = 1 - u * u - v * v
        if inside <= 0:
            return None
        w = sqrt(inside)
        nx, ny, nz = u / self.a, v / self.b, w / self.c
        nx, ny = nx * self.cos - ny * self.sin, nx * self.sin + ny * self.cos
        size = sqrt(nx * nx + ny * ny + nz * nz)
        return self.z + self.c * w, (nx / size, ny / size, nz / size)


def blotch(x, y, seed):
    """Smooth-edged dark patches, from 0 (none) to 1 (the middle of one)."""
    v = sin(x * .33 + seed) + sin(y * .41 + seed * 2.1) + sin((x + y) * .23 + seed * .7) + sin((x - y * 1.4) * .29 + seed * 1.3)
    return min(1, max(0, (v - 1.0) / .7))


def render(size, parts, seed=0, ambient=.22, outline=True, mottled=(), light=LIGHT, dither=.55):
    """Light the parts, step the colours, and ink the edges between groups. Palettes named in
    mottled get dark patches."""
    w, h = size
    s, seen = surface(w, h), {}
    for y in range(h):
        for x in range(w):
            best = None
            for index, part in enumerate(parts):
                hit = part.hit(x + .5, y + .5)
                if hit and (best is None or hit[0] > best[0]):
                    best = hit[0], hit[1], part, index
            if best is None:
                continue
            depth, (nx, ny, nz), part, index = best
            if part.bump:
                nx += (noise(x // 2, y // 2, seed + 1) - .5) * part.bump + (noise(x, y, seed + 2) - .5) * part.bump * .5
                ny += (noise(x // 2, y // 2, seed + 3) - .5) * part.bump + (noise(x, y, seed + 4) - .5) * part.bump * .5
            lamp = max(0, nx * light[0] + ny * light[1] + nz * light[2])
            under = max(0, ny) * .12                                # a little of the water's own light from below
            tone = (ambient + lamp * .92 + under) * (len(part.colors) - 1) + part.lift
            if part.colors in mottled:
                tone -= 1.5 * blotch(x - part.x * .3, y - part.y * .3, seed)
            s.set_at((x, y), ramp(part.colors, max(0, tone + (threshold(x, y) - .5) * dither)))
            seen[x, y] = depth, part.group if part.group is not None else index
    for (x, y), (depth, group) in seen.items():                      # ink on the far side of every step in depth
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            other = seen.get((x + dx, y + dy))
            if other is not None and other[1] != group and other[0] - depth > 2.2:
                put(s, x, y, INK)
                break
    if outline:
        ink_round(s)
    return s, seen


def ink_round(s, ink=INK):
    w, h = s.get_size()
    solid = {(x, y) for y in range(h) for x in range(w) if s.get_at((x, y))[3]}
    for x, y in solid:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            at = x + dx, y + dy
            if at not in solid and 0 <= at[0] < w and 0 <= at[1] < h:
                put(s, *at, ink)


def stroke(s, points, color, only=None):
    """A one-pixel line through the points, over what is drawn already."""
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        steps = max(1, int(max(abs(x1 - x0), abs(y1 - y0)) * 1.5))
        for i in range(steps + 1):
            x, y = round(x0 + (x1 - x0) * i / steps), round(y0 + (y1 - y0) * i / steps)
            if 0 <= x < s.get_width() and 0 <= y < s.get_height() and s.get_at((x, y))[3] and (only is None or only(x, y)):
                put(s, x, y, color)


def curve(a, b, c, steps=22):
    return [((1-t)**2 * a[0] + 2*t*(1-t) * b[0] + t*t * c[0], (1-t)**2 * a[1] + 2*t*(1-t) * b[1] + t*t * c[1])
            for t in (i / steps for i in range(steps + 1))]


# --- Sumpmaw ---------------------------------------------------------------------------------------------
# The boss's colours are the drain frogs' own (waterway-frog.png), with the sump's grime added to them.
SKIN = rgb("120f1e", "19212d", "193532", "23503b", "417344", "7c994c", "b7c26a")
BELLY = rgb("19212d", "3a3a2c", "50573e", "7a7a44", "929149", "cebd68")
GOLD = rgb("b4491d", "ff8121", "ffcc52", "fff0ad")
FROG_INK = (18, 15, 30)
SCUM = rgb("1d2018", "2f3320", "4a4a2a")
SLIME = rgb("7c994c", "b7c26a", "dfe8a0")
EMBER = rgb("4c1220", "8a2430", "d0402a", "ff7a4a", "ffd2a0")
SCAR = rgb("4a2e34", "9c7a72", "cfb0a0")
FROG_LIGHT = (-.5, -.74, .46)      # from the upper left, like the drain frogs


def sumpmaw(breath=0.0, lids=0.0, swollen=False, call=0.0):
    """The boss facing right: a drain toad grown to fill the sump on the Dregs' slops. A chip of the red
    stone they fed it smoulders in its gullet and shows through the skin of its throat; call is how hard
    it glows, 1 while it croaks the Red Call. Whip scars across its back, from the last of the Dregs who
    tried the whip on it."""
    w, h = 134, 94
    b = breath * 1.6
    puff = 11 if swollen else breath * 3.5 + call * 6
    rise = 4 if swollen else call * 3
    top = -b * .5 - rise * .4
    parts = [
        Part(SKIN, (46, 52 + top, 0), (42 + b * .3, 32 + b * .4, 30), bump=.12, group="body"),
        Part(SKIN, (35, 40 + top, 2), (30, 22, 24), -.25, bump=.14, group="body"),
        Part(BELLY, (60, 71, 6), (37, 17, 24), bump=.05, group="belly"),
        Part(SKIN, (84, 40 + top - rise * .5, 8), (32, 21, 26), .06, bump=.12, group="head"),
        Part(BELLY, (88 + puff * .35, 59 + puff * .22, 13), (27 + puff * .8, 16 + puff * .95, 23 + puff * .5), .05,
             bump=.03, group="throat"),
        Part(SKIN, (103, 37 + top, 14), (15, 11.5, 16), .2, bump=.1, group="head"),
        # the glands behind the eyes, ridged and weeping
        Part(SKIN, (63, 27 + top - rise * .4, 17), (15, 7.5, 10), -.28, bump=.2, group="gland", lift=.4),
        # the far foreleg, under everything
        Part(SKIN, (106, 72, -8), (7, 13, 7), -.12, bump=.1, group="far", lift=-1.2),
        Part(SKIN, (111, 85, -4), (11, 4, 6), .02, group="farfoot", lift=-1),
        # the hind leg, folded
        Part(SKIN, (22, 67, 20), (20, 17, 16), -.35, bump=.14, group="thigh"),
        Part(SKIN, (33, 78, 24), (17, 7, 10), .18, bump=.1, group="shin"),
        # the near foreleg
        Part(SKIN, (69, 69, 30), (9.5, 15, 10), .22, bump=.1, group="arm"),
        Part(SKIN, (67, 81, 32), (8, 8, 9), 0, bump=.1, group="arm"),
    ]
    for i, (x, y) in enumerate(((21, 86), (29, 88), (38, 88), (46, 86))):
        parts.append(Part(SKIN, (x, y, 28 + i), (6.5, 3.1, 6), .1 * (i - 1.5), group=f"toe{i}", lift=-.3))
    for i, (x, y) in enumerate(((60, 87), (69, 88.5), (78, 87.5), (84, 84))):
        parts.append(Part(SKIN, (x, y, 36 + i), (6.2, 3.1, 6), .16 * (i - 1.2), group=f"claw{i}", lift=-.2))
    for i, (x, y) in enumerate(((107, 87), (117, 86))):
        parts.append(Part(SKIN, (x, y, 2 + i), (5.5, 2.7, 4), 0, group=f"farclaw{i}", lift=-.6))
    eyes = ((103, 18, 8, 7.4, "fareye"), (80, 15, 24, 10.6, "eye"))
    for x, y, z, r, name in eyes:
        y += top - rise * .6
        parts.append(Part(SKIN, (x, y, z), (r, r * .95, r), bump=.1, group=name))
        parts.append(Part(GOLD, (x + r * .22, y + r * .08, z + r * .5), (r * .74, r * .72, r * .7), group=name + "ball", lift=.5))
    rng = random.Random(7)
    hosts = [parts[0], parts[1], parts[3], parts[6], parts[9]]
    for _ in range(24):                                              # warts: fewer and bolder than noise
        x, y = rng.uniform(6, 100), rng.uniform(16, 66)
        host = max(((hit[0], part) for part in hosts if (hit := part.hit(x, y))), key=lambda found: found[0], default=None)
        if host is None:
            continue
        r = rng.choice((2.2, 2.8, 3.4, 4.2))
        parts.append(Part(SKIN, (x, y, host[0] - r * .3), (r, r * .9, r), group=host[1].group, lift=.5))
    s, seen = render((w, h), parts, seed=11, ambient=.06, light=FROG_LIGHT, dither=.3, outline=False)
    owner = lambda x, y: seen.get((x, y), (0, None))[1]
    skin = lambda x, y: owner(x, y) in ("body", "head", "gland", "thigh")

    # Toad markings: dark patches with clean edges over the back and flanks.
    for (x, y), (_, group) in seen.items():
        color = s.get_at((x, y))[:3]
        if group in ("body", "thigh", "gland") and color in SKIN[2:]:
            if blotch(x * 1.15, y * 1.3, 17) > .5:
                put(s, x, y, SKIN[SKIN.index(color) - 1])
    # Scum: patches of olive grime low on the flanks and round the legs, where the sump water stands.
    for (x, y), (_, group) in seen.items():
        if group in ("body", "thigh", "shin", "arm") and y > 50 + top and s.get_at((x, y))[:3] in SKIN[1:5]:
            if blotch(x * .9 + 40, y * 1.6, 29) > .42 - (y - 50) * .012:
                put(s, x, y, SCUM[2] if s.get_at((x, y))[:3] in SKIN[3:5] else SCUM[1])
    # Bands across the limbs.
    for (x, y), (_, group) in seen.items():
        if group in ("thigh", "shin", "arm", "far"):
            across = {"thigh": x * .35 + y * .5, "shin": x * .42, "arm": y * .5 - x * .1, "far": y * .5}[group]
            color = s.get_at((x, y))[:3]
            if color in SKIN[3:] and sin(across + noise(x // 3, y // 3, 33) * .8) > .7:
                put(s, x, y, SKIN[SKIN.index(color) - 1])

    # The chip in its gullet, glowing through the throat; with the call it floods the whole sac.
    cx, cy = 92 + puff * .3, 64 + puff * .3
    reach = 9 + call * 14 + (4 if swollen else 0)
    for (x, y), (_, group) in seen.items():
        if group == "throat":
            d = hypot((x - cx) / 1.25, y - cy) / reach
            heat = max(0, 1 - d) ** 1.4 * (.45 + call * .55)
            if heat > .06:
                level = min(len(EMBER) - 1 if heat > .9 else len(EMBER) - 2, int(heat * len(EMBER) * 1.1))
                put(s, x, y, mix(s.get_at((x, y))[:3], EMBER[level], min(1, heat * 1.6)))
    veins = (((70, 61), (82, 67), (89, 79)), ((101, 54), (110, 62), (113, 74)), ((84, 57), (96, 66), (101, 82)),
             ((66, 69), (76, 76), (79, 86)))
    for a, m, c in veins:
        shift = lambda p: (p[0] + puff * .3, p[1] + puff * .3)
        vein = EMBER[3] if call > .5 else EMBER[1] if call or swollen else BELLY[2]
        stroke(s, curve(shift(a), shift(m), shift(c), 14), vein, only=lambda x, y: owner(x, y) == "throat")
    if not swollen:
        for drop in (7, 12, 17):
            stroke(s, curve((66, 49 + drop), (88, 59 + drop + puff), (112, 46 + drop), 18), BELLY[2],
                   only=lambda x, y: owner(x, y) == "throat" and s.get_at((x, y))[:3] in BELLY)

    # Whip scars: three pale slashes across its back, each with a dark lip under it.
    for (x0, y0), (x1, y1) in (((24, 29), (38, 42)), ((37, 24), (50, 37))):
        line = [(x0 + (x1 - x0) * i / 20 + sin(i * .7) * .6, y0 + top + (y1 - y0) * i / 20) for i in range(21)]
        stroke(s, [(x + 1, y + 1) for x, y in line], SCAR[0], only=skin)
        stroke(s, line, SCAR[1], only=skin)
        stroke(s, [(x, y - 1) for x, y in line[5:-5]], SCAR[1], only=skin)
        stroke(s, line[6:-6], SCAR[2], only=skin)

    # The mouth, from under the near eye right round the snout, with a pale lip under it.
    lip = curve((58, 44 + top), (84, 59 + top * .5 - rise), (118, 40 + top))
    if swollen:
        lip = curve((57, 43), (84, 52), (117, 37))
    stroke(s, lip, FROG_INK)
    stroke(s, [(x, y + 1) for x, y in lip], BELLY[4], only=lambda x, y: owner(x, y) != "arm")
    stroke(s, [(x, y - 1) for x, y in lip], SKIN[5], only=lambda x, y: owner(x, y) == "head" and (x + y) % 4)
    for x, y in ((106, 28), (111, 29)):                              # nostrils
        put(s, x, round(y + top), FROG_INK)
        put(s, x + 1, round(y + top), FROG_INK)
        put(s, x, round(y + top) - 1, SKIN[5])
    # Pupils: a wide slot with a glint. The lids come down with the breath.
    for x, y, r in ((103, 18, 7.4), (80, 15, 10.6)):
        ex, ey = x + r * .28, y + r * .1 + top - rise * .6
        wide = round(r * .5)
        for dx in range(-wide, wide + 1):
            for dy in ((-1, 0, 1) if abs(dx) < wide - 1 else (0,)):
                put(s, round(ex) + dx, round(ey) + dy, FROG_INK)
        put(s, round(ex + r * .2), round(ey - r * .38), GOLD[3])
        put(s, round(ex + r * .2) + 1, round(ey - r * .38), (255, 252, 236))
        for dx in range(-round(r * .85), round(r * .85) + 1):        # the heavy upper lid
            drop = round(r * (.44 + lids * .6) + dx * .34)
            for dy in range(-1, drop):
                px, py = round(ex) + dx, round(ey - r * .74) + dy
                if str(owner(px, py)).startswith(("eye", "fareye")) and hypot(dx, dy - r * .74) < r * .98:
                    put(s, px, py, FROG_INK if dy == drop - 1 else ramp(SKIN, 4.4 + dx * .06 - dy * .3))
    # Tidemarks on the belly.
    for (x, y), (_, group) in seen.items():
        if group == "belly" and s.get_at((x, y))[:3] in BELLY[2:]:
            level = BELLY.index(s.get_at((x, y))[:3])
            if blotch(x * .8, y * 1.3, 5) > .3 + threshold(x, y) * .6:
                put(s, x, y, BELLY[level - 1])
    # The glands weep: drops of slime down from them.
    for x, length in ((57, 5), (64, 7), (70, 4)):
        y0 = next((y for y in range(h) if owner(x, y) == "gland"), None)
        if y0 is not None:
            for i in range(length):
                y = y0 + 6 + i
                if s.get_at((x, y))[3]:
                    put(s, x, y, SLIME[2] if i == length - 1 else SLIME[1] if i < 2 else SLIME[0])
    # Wet light: a few bright glints where the skin faces the lamp.
    for (x, y), (_, group) in seen.items():
        if group in ("body", "head", "gland") and s.get_at((x, y))[:3] == SKIN[6] and noise(x, y, 70) > .86:
            put(s, x, y, SLIME[2])
    ink_round(s, FROG_INK)
    # A lit rim where the outline faces the light.
    for (x, y), (_, group) in seen.items():
        if group in ("body", "head", "gland", "thigh") and s.get_at((x - 1, y - 1) if x and y else (x, y))[:3] == FROG_INK:
            if s.get_at((x, y))[:3] in SKIN[3:6]:
                put(s, x, y, SKIN[min(6, SKIN.index(s.get_at((x, y))[:3]) + 1)])
    # Drool off the lip: two strings, each ending in a drop.
    for x, length in ((99, 6), (109, 10)):
        y = next((yy for xx, yy in lip if round(xx) >= x), None)
        if y is not None:
            for i in range(length):
                put(s, x, round(y) + 2 + i, SLIME[1] if i < length - 2 else SLIME[2])
            for dx, dy, c in ((1, length, 1), (-1, length, 0), (0, length + 1, 0), (0, length, 2)):
                put(s, x + dx, round(y) + 2 + dy, SLIME[c])
    return s


def strip(pictures):
    w, h = pictures[0].get_size()
    out = surface(w * len(pictures), h)
    for i, picture in enumerate(pictures):
        out.blit(picture, (i * w, 0))
    return out


# --- the small ones -----------------------------------------------------------------------------------------
TOAD = rgb("16110d", "2e2417", "4e4022", "756331", "a08c45", "cdbd6c")


def drain_toad(crouch=0.0, throat=0.0):
    w, h = 40, 30
    d = crouch * 2.2
    parts = [
        Part(TOAD, (15, 17 + d, 0), (13, 9.5 - d * .3, 10), -.18, bump=.4, group="body"),
        Part(TOAD, (25, 14 + d, 4), (9.5, 7, 8), .05, bump=.3, group="head"),
        Part(TOAD, (32, 14.6 + d, 5), (5.6, 4.2, 6), .16, bump=.2, group="head"),
        Part(PALE, (27, 20 + d * .8, 5), (8.5 + throat * 2, 4.6 + throat * 2.4, 7), group="throat"),
        Part(PALE, (18, 23, 4), (11, 4, 7), group="belly"),
        Part(TOAD, (8, 21 + d * .4, 9), (7, 6, 6), -.4, bump=.3, group="thigh"),
        Part(TOAD, (11, 26, 11), (7.5, 2.4, 4), group="foot", lift=.4),
        Part(TOAD, (22, 23, 12), (3.2, 5, 4), .2, bump=.2, group="arm"),
        Part(TOAD, (24, 27, 13), (5.4, 1.9, 3), group="hand", lift=.5),
        Part(TOAD, (33, 25, 0), (2.4, 3.4, 3), group="fararm", lift=-1),
        Part(TOAD, (33, 7.5 + d, 2), (2.8, 2.8, 3), group="fareye"),
        Part(EYE, (33.6, 7.6 + d, 4), (2, 2, 2.4), group="fareyeball", lift=.6),
        Part(TOAD, (25, 6.5 + d, 9), (4, 3.8, 4), group="eye"),
        Part(EYE, (26, 6.8 + d, 11.5), (2.9, 2.8, 3), group="eyeball", lift=.6),
    ]
    rng = random.Random(3)
    for _ in range(16):
        x, y = rng.uniform(4, 25), rng.uniform(8, 18)
        host = max((hit[0] for part in parts[:2] if (hit := part.hit(x, y + d))), default=None)
        if host is not None:
            r = rng.choice((1, 1.3, 1.8))
            parts.append(Part(TOAD, (x, y + d, host - r * .3), (r, r, r), group="body", lift=.9))
    s, _ = render((w, h), parts, seed=21, mottled=(TOAD,))
    y = round(17 + d)
    stroke(s, curve((19, y), (27, y + 4), (36, y - 2), 12), INK)
    for x in (26, 27):
        put(s, x, round(7 + d), INK)
    put(s, 34, round(8 + d), INK)
    put(s, 28, round(5.4 + d), (255, 255, 240))
    return s


FUR = rgb("14110f", "2a2320", "463a34", "68564a", "8f7a66", "b9a48a")
RAW = rgb("3a1c1c", "6f3a38", "a8645c", "d59a8a")


def bilge_rat(step=0.0, dip=0.0):
    w, h = 50, 32
    swing = sin(step * 2 * pi)
    parts = [
        Part(FUR, (19, 17 - dip, 0), (12, 8.6, 9), -.08, bump=.55, group="body"),
        Part(FUR, (11, 19 - dip, 3), (8, 7.6, 8), bump=.5, group="body"),
        Part(FUR, (30, 17 + dip, 3), (8, 6.4, 7), .22, bump=.45, group="head"),
        Part(FUR, (37, 20 + dip * 1.5, 4), (6.4, 3.6, 4.6), .2, bump=.2, group="head"),
        Part(RAW, (43, 21 + dip * 1.5, 5), (1.8, 1.5, 2), group="nose", lift=.6),
        Part(FUR, (27, 11 + dip, -1), (3, 3.6, 2), -.2, group="farear", lift=-1),
        Part(RAW, (29.5, 11 + dip, 9), (3, 3.8, 2), .15, group="ear"),
        Part(FUR, (11 + swing * 2, 25, 8), (3.2, 4.6, 3), .3, bump=.3, group="hind"),
        Part(RAW, (13 + swing * 2.5, 29, 9), (4, 1.3, 2), group="hindfoot"),
        Part(FUR, (27 - swing * 2, 25, 8), (2.2, 4.4, 3), -.1, bump=.3, group="fore"),
        Part(RAW, (28.5 - swing * 2.5, 29, 9), (3, 1.2, 2), group="forefoot"),
        Part(FUR, (17 - swing * 2, 25.5, -4), (2.6, 4, 3), group="farhind", lift=-1.2),
        Part(FUR, (32 + swing * 2, 25, -4), (2, 4, 3), group="farfore", lift=-1.2),
    ]
    s, _ = render((w, h), parts, seed=31)
    tail = curve((5, 20 - dip), (-3, 12 + swing), (6, 5 + swing * 2), 18)
    for i, (x, y) in enumerate(tail):                                # a bald tail, thicker at the root
        x = max(1, round(x + 1))
        for dy in (0, 1) if i < 13 else (0,):
            if not s.get_at((x, round(y) + dy))[3]:
                put(s, x, round(y) + dy, RAW[2 if dy == 0 else 1])
    ink_round(s)
    e = round(16 + dip)
    for x, y, c in ((34, e, (255, 88, 48)), (35, e, (255, 190, 96)), (34, e + 1, (150, 30, 24)), (33, e, INK), (34, e - 1, INK), (35, e - 1, INK)):
        put(s, x, y, c)
    m = round(23 + dip * 1.5)
    stroke(s, [(34, m), (41, m)], INK)
    for x in (39, 41):
        put(s, x, m, BONE[3])
        put(s, x, m + 1, BONE[2])
    for i in range(4):                                               # ribs under a wet coat
        stroke(s, curve((15 + i * 3, 13 - dip), (16.5 + i * 3, 17), (15 + i * 3, 21), 6), FUR[1])
    return s


SLUDGE = rgb("0d1210", "18241c", "28402c", "406036", "658646", "9cb45e", "d8e492")


def murkling(sway=0.0, squash=0.0):
    """Foul water that has started to walk, with a drowned lantern still inside it."""
    w, h = 44, 38
    lean = sway * 2.4
    parts = [
        Part(SLUDGE, (21, 32, 0), (15 + squash * 2, 4.6, 12), group="ooze"),
        Part(SLUDGE, (7, 34, 3), (5, 2.2, 5), group="ooze"),
        Part(SLUDGE, (35, 34, 3), (6, 2.4, 5), group="ooze"),
        Part(SLUDGE, (12, 29, 2), (7, 5, 7), group="ooze"),
        Part(SLUDGE, (30, 29, 2), (6, 5, 7), group="ooze"),
        Part(SLUDGE, (20 + lean * .3, 24 + squash, 1), (13 + squash, 10.5, 12), group="ooze"),
        Part(SLUDGE, (22 + lean * .7, 16 + squash * 2, 2), (10.5, 9.4, 10), group="ooze"),
        Part(SLUDGE, (25 + lean, 9 + squash * 3, 2), (6.4, 6, 6), group="ooze"),
        Part(SLUDGE, (33 + lean * .6, 20 + squash, 6), (6.5, 3.4, 4), .5, group="reach"),
        Part(SLUDGE, (8 + lean * .4, 22 + squash, 5), (5.5, 3, 4), -.6, group="arm"),
    ]
    s, seen = render((w, h), parts, seed=41, ambient=.26, mottled=(SLUDGE,))
    cx, cy = round(20 + lean * .4), round(22 + squash)
    for y in range(-6, 7):                                           # the lantern, seen through it
        for x in range(-4, 5):
            frame = abs(x) == 3 or y in (-4, 4) or (abs(x) <= 1 and y == -5)
            glass = abs(x) < 3 and -4 < y < 4
            if (frame and abs(x) <= 3 and -5 <= y <= 4) or glass:
                under = s.get_at((cx + x, cy + y))[:3]
                color = IRON[1] if frame else mix((255, 176, 64), (255, 236, 150), max(0, 1 - hypot(x, y) / 3))
                put(s, cx + x, cy + y, mix(under, color, .72 if frame else .8))
    for y in range(-9, 10):
        for x in range(-9, 10):
            far = hypot(x, y)
            at = cx + x, cy + y
            if 4 < far < 9 and seen.get(at) and s.get_at(at)[:3] != INK and threshold(*at) < (9 - far) * .13:
                put(s, *at, mix(s.get_at(at)[:3], (232, 196, 96), .4))
    hx, hy = round(26 + lean), round(9 + squash * 3)
    for x in (hx - 2, hx + 2):                                       # two hollows for eyes and a hole for a mouth
        for y in (hy - 1, hy):
            put(s, x, y, SLUDGE[0])
        put(s, x, hy - 2, SLUDGE[5])
    for x in range(hx - 1, hx + 3):
        put(s, x, hy + 3, SLUDGE[0])
    put(s, hx, hy + 4, SLUDGE[0])
    for x, y in ((14, 27), (29, 25), (18, 13), (31, 30), (9, 31), (25, 33)):
        x, y = round(x + lean * .4), round(y + squash)
        if seen.get((x, y)):
            put(s, x, y, SLUDGE[6])
            put(s, x + 1, y + 1, SLUDGE[2])
    return s


# --- in the field --------------------------------------------------------------------------------------------
def field_sumpmaw(open_eyes):
    """The boss from the front, sunk to the chin in its pool: 56 x 40. Shut, it could be a bank of silt.
    The same skin as in battle, its weeping glands either side of its head."""
    w, h = 56, 40
    parts = [
        Part(SKIN, (28, 24, 0), (25, 17, 20), bump=.14, group="body"),
        Part(SKIN, (28, 30, 8), (22, 11, 18), bump=.12, group="head"),
        Part(BELLY, (28, 36, 10), (20, 6, 16), group="throat", lift=-.4),
        Part(SKIN, (5, 35, 12), (5, 4, 5), bump=.1, group="left"),
        Part(SKIN, (51, 35, 12), (5, 4, 5), bump=.1, group="right"),
        Part(SKIN, (8, 18, 10), (6, 4, 6), .5, bump=.2, group="body", lift=.3),
        Part(SKIN, (48, 18, 10), (6, 4, 6), -.5, bump=.2, group="body", lift=.3),
    ]
    for x, name in ((16, "l"), (40, "r")):
        parts.append(Part(SKIN, (x, 17, 14), (7, 6.4, 7), bump=.1, group=name))
        if open_eyes > (name == "l"):
            parts.append(Part(GOLD, (x, 17.6, 18), (5, 4.6, 5), group=name + "ball", lift=.5))
    rng = random.Random(5)
    for _ in range(14):
        x, y = rng.uniform(6, 50), rng.uniform(8, 27)
        host = max(((hit[0], part) for part in parts[:2] if (hit := part.hit(x, y))), key=lambda found: found[0], default=None)
        if host:
            r = rng.choice((1.4, 1.8, 2.2))
            parts.append(Part(SKIN, (x, y, host[0] - r * .3), (r, r, r), group=host[1].group, lift=.5))
    s, seen = render((w, h), parts, seed=51, ambient=.06, light=FROG_LIGHT, dither=.3, outline=False)
    for (x, y), (_, group) in seen.items():
        color = s.get_at((x, y))[:3]
        if group == "body" and color in SKIN[2:] and blotch(x * 1.2, y * 1.4, 17) > .5:
            put(s, x, y, SKIN[SKIN.index(color) - 1])
    ink_round(s, FROG_INK)
    stroke(s, curve((8, 30), (28, 38), (48, 30), 26), FROG_INK)
    for x in (24, 31):
        put(s, x, 25, FROG_INK)
    for x, name in ((16, 0), (40, 1)):
        if open_eyes > (1 - name if name else 1):
            for dx in range(-2, 3):
                put(s, x + dx, 18, FROG_INK)
            put(s, x + 2, 15, (255, 252, 236))
        else:
            stroke(s, curve((x - 5, 18), (x, 21), (x + 5, 18), 8), FROG_INK)
    for x in range(w):                                               # the waterline takes everything under it
        line = 34 + round(1.1 * sin(x * .42))
        for y in range(line, h):
            if s.get_at((x, y))[3]:
                put(s, x, y, (120, 114, 66) if y == line else (66, 65, 34) if y == line + 1 else (0, 0, 0, 0))
    return s


# --- the backdrop ---------------------------------------------------------------------------------------------------
def backdrop(glow, foul):
    """A vault over the channel, seen from the bank: 480 x 160, shown at 2x."""
    w, h, edge = 480, 160, 52
    s = surface(w, h)
    lamps = ((84, 25), (396, 25))
    flicker = (0, .10, .05)[glow]
    pal, arcs = MURK if foul else DEEP, ((120, 15), (240, 21), (360, 15))
    for y in range(h):
        for x in range(w):
            warm = sum(1.1 * exp(-(((x - lx) / 74) ** 2 + ((y - ly) / 46) ** 2)) for lx, ly in lamps) * (1 + flicker)
            cold = .5 * exp(-(((x - 240) / 90) ** 2 + ((y - 58) / 52) ** 2))
            bright = .52 + warm + cold - (abs(x - 240) / 240) ** 3 * .28
            share = min(1, warm / (warm + cold + .3))

            def stone(tone):
                tone += (bright - 1) * 2.5
                return mix(ramp(COOL, max(0, tone + (threshold(x, y) - .5) * .7)), ramp(WARM, max(0, tone + (threshold(x, y) - .5) * .7)), int(share * 4 + threshold(x, y)) / 4)
            if y < edge:
                mouth = next(((x + .5 - ax, r) for ax, r in arcs if abs(x + .5 - ax) < r + 6), None)
                if mouth:
                    dx, r = mouth
                    spring = edge - 1 - (12 if r > 20 else 9)
                    d = hypot(dx, (y + .5 - spring)) if y < spring else abs(dx)
                    if d < r:                                    # down the tunnel: rings of stone, then daylight far off
                        depth = d / r
                        if y > edge - 7 and abs(dx) < r * .62:
                            strand = noise(int(dx) + 40, (y * 2 - glow * 3) // 3, 300 + int(r))
                            s.set_at((x, y), ramp(pal, 4.2 + strand * 2.6 - (1 - bright)))
                        elif r > 20 and hypot(dx, y - 30) < 5:
                            s.set_at((x, y), ramp(COOL, 6.6 - hypot(dx, y - 30) * .7))
                        else:
                            ring = int(depth * 6)
                            s.set_at((x, y), ramp(COOL, .3 + depth * depth * 2.2 - (depth * 6 % 1 > .82) * .8 + (r > 20) * (1 - depth) * .9 + (noise(x, y, 301) - .5) * .5 + ring * .02))
                        continue
                    if d < r + 5:                                # its ring of cut blocks
                        block = int((dx * 1.4 + (spring - y) * .9 + 90) // 5) if y < spring else y // 6
                        s.set_at((x, y), stone(4.7 + (noise(block, 2, 302) - .5) * 1.3 - (d > r + 4.1) * 1.7 + (d < r + 1) * .7 - (y >= spring and y % 6 == 5) * 1.5))
                        continue
                row, v = y // 8, y % 8
                bx, u = (x + (row % 2) * 9) // 18, (x + (row % 2) * 9) % 18
                tone = 3.5 + (noise(bx, row, 303) - .5) * 1.5 + (v == 0) * .8 + (u == 0) * .4 + (noise(x, y, 304) - .5) * .7
                if v == 7 or u == 17:
                    tone = 1.3
                rib = min(abs(x - rx) for rx in (30, 180, 300, 450))
                if rib < 7:                                      # piers between the arches
                    tone = 4.4 - (x - min((30, 180, 300, 450), key=lambda rx: abs(x - rx))) * .16 - (y % 13 == 12) * 1.8 + (noise(x, y, 305) - .5) * .5
                color = stone(tone - max(0, 9 - y) * .16)
                if y > edge - 11 and noise(x // 2, y // 2, 306) > .56 + (edge - y) * .035:
                    color = mix(color, MOSS[1 if bright > .9 else 0], .6)
                s.set_at((x, y), color)
            elif y < edge + 15:                                  # the channel along the back
                v = y - edge
                if v < 2:
                    s.set_at((x, y), INK if v == 0 else stone(1.4))
                    continue
                tone = 3.1 + wave(x, y * 3 + glow * 7, 3) * .7 + (v < 5) * .5
                ripple = (noise(x // 7, y, 307 + glow) > .86) * 1.7
                if foul and wave(x * .6, y * 2.1, 11) + wave(x * 1.3, y * 4, 12) * .5 > .5:
                    tone = 5.4
                lamp = max((max(0, 1 - abs(x - lx + sin(y * 1.7 + glow) * 2.5) / 5) for lx, _ in lamps))
                color = ramp(pal, tone + ripple + (bright - 1) * 1.4)
                s.set_at((x, y), mix(color, (244, 178, 84), lamp * .7) if lamp > threshold(x, y) * .8 else color)
            else:                                                # slabs, getting bigger toward the viewer
                v = y - edge - 15
                if v < 3:
                    s.set_at((x, y), stone(5.8 if v == 0 else 4.7 if v == 1 else 1.4))
                    continue
                depth, ahead = 520 / (y - 20), 520 / (y - 19)
                row, far, step = int(depth), depth % 1, depth - ahead
                px = depth / 260                                 # one screen pixel, in slabs across
                across = (x - 240) * px + row * .37 + 50
                col, u = int(across), across % 1
                tone = 4.3 + (noise(col, row, 308) - .5) * 1.4 + (noise(x, y, 309) - .5) * .55 + (noise(x // 5, y // 2, 310) - .5) * .5
                crack = .3 + .4 * noise(col, row, 312) + (far - .5) * .5 + .05 * sin(far * 17) + (noise(row, y, 314) - .5) * .05
                if u < px * 1.4 or far < step:
                    tone = 1.5
                elif u < px * 2.8 or far > 1 - step * 1.5:
                    tone += .8
                elif noise(col, row, 311) > .62 and abs(u - crack) < px * .8:
                    tone = 1.7
                color = stone(tone)
                pool = wave(x * .5, y * 1.6, 7) + wave(x * .23, y * .9, 8) * .8
                if pool > .78:                                   # standing water, holding the lamps
                    color = mix(ramp(pal, 3.2 + (pool - .78) * 5 + (bright - 1) * 1.6 + (noise(x // 5, y, 313 + glow) > .9) * 1.6), color, .25)
                elif pool > .7:
                    color = mix(color, COOL[1], .5)
                s.set_at((x, y), color)
    for lx, ly in lamps:                                          # the lanterns, on their brackets
        for x in range(-1, 9):
            put(s, lx - 8 + x, ly - 7, IRON[1])
        for y in range(-7, 7):
            for x in range(-3, 4):
                cage = abs(x) == 3 or y in (-4, 5, 6) or y < -4 and abs(x) < 2
                if cage and (y >= -4 or abs(x) < 2):
                    put(s, lx + x, ly + y, IRON[1 if x > 0 else 2])
                elif y > -4:
                    put(s, lx + x, ly + y, (255, 238, 160) if abs(x) < 2 and abs(y - 1) < 2 + (glow == 1) else (244, 160, 60))
    return pygame.transform.scale(s, (w * 2, h * 2))


def boss_pictures():
    """Sumpmaw's own pictures: in battle, breathing, swollen and calling, and in its pool."""
    return {
        "sumpmaw": sumpmaw(), "sumpmaw-breath": strip([sumpmaw(.45), sumpmaw(1, .35), sumpmaw(.6, 1)]),
        "sumpmaw-swollen": sumpmaw(1, 0, swollen=True), "sumpmaw-call": sumpmaw(.6, 0, call=1),
    }


def save_boss(battle=ASSETS / "battle", field=ASSETS / "waterway"):
    """Write Sumpmaw's pictures alone, leaving every other picture in the folders as it is."""
    pygame.init()
    for name, picture in boss_pictures().items():
        pygame.image.save(picture, str(Path(battle) / f"{name}.png"))
    pygame.image.save(strip([field_sumpmaw(eyes) for eyes in range(3)]), str(Path(field) / "sumpmaw-field.png"))


def main(battle=ASSETS / "battle", field=ASSETS / "waterway"):
    pygame.init()
    battle, field = Path(battle), Path(field)
    for folder in (battle, field):
        folder.mkdir(parents=True, exist_ok=True)
    pictures = {
        **boss_pictures(),
        "drain-toad": drain_toad(), "drain-toad-stride": strip([drain_toad(.7), drain_toad(1, .6), drain_toad(0, 1)]),
        "bilge-rat": bilge_rat(), "bilge-rat-stride": strip([bilge_rat(.2, .4), bilge_rat(.5, 1), bilge_rat(.8, .4)]),
        "murkling": murkling(), "murkling-stride": strip([murkling(.6, .3), murkling(1, .8), murkling(-.6, .3)]),
    }
    prepare_dregs.build(battle)
    for glow in range(3):
        pictures[f"waterway-glow-{glow}"] = backdrop(glow, True)
        pictures[f"waterway-clear-glow-{glow}"] = backdrop(glow, False)
    for name, picture in pictures.items():
        pygame.image.save(picture, str(battle / f"{name}.png"))
    pygame.image.save(strip([field_sumpmaw(eyes) for eyes in range(3)]), str(field / "sumpmaw-field.png"))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--sumpmaw"]:
        save_boss(*sys.argv[2:4])
    else:
        main(*sys.argv[1:3])
