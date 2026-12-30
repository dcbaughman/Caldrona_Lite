"""Paint the glade at night, into assets/hushwood/ (hushwood.py shows it once, in the scene by the log).

    python prepare_night_ridge.py

    night-ridge.png      the end of Retri's ridge across the river, seen through the trees after
                         dark (320 x 180, the whole view; the dialogue box covers the bottom third)
    lamp-amber-<f>.png   one of Branto's trail lamps, three frames of its flicker
    lamp-green-<f>.png   Ena's green lamp, three frames
    chip-glow.png        the red of the Call Stone's chip, alight in Temur's satchel

Everything stands on the 16 px grid's scale and is lit by a little moon at the top left, like the day.
POSTS and GREEN_WALK say where the lamps go; hushwood.py keeps the same two (the game doesn't load the
painters), and test_hushwood.py checks they agree.
"""
from math import hypot, sin
from pathlib import Path
import random
import sys

import pygame

import prepare_town_tiles as T
import prepare_towpath as P
import prepare_woods as PW

W, H = 320, 180
OUT = Path(__file__).resolve().parent / "assets" / "hushwood"
noise, mix, smooth = T.noise, T.mix, P.smooth

SKY = ((8, 11, 28), (12, 17, 40), (18, 26, 54), (26, 38, 70), (38, 54, 88))
ROCK = ((11, 15, 30), (18, 25, 45), (27, 37, 61), (39, 52, 80), (60, 77, 108), (98, 118, 150))
RIVER = ((8, 13, 28), (12, 21, 42), (20, 36, 62), (42, 66, 98), (92, 122, 152))
MOON = (214, 222, 226)
# The ridge's top, as (x, y) steps: level ledges and sheer drops, like the mountain over the fields.
PROFILE = ((0, 62), (22, 56), (44, 49), (62, 40), (80, 33), (100, 28), (124, 28), (142, 33), (158, 39),
           (184, 44), (208, 50), (236, 55), (262, 60), (290, 64), (320, 68))
POSTS = ((92, 41), (127, 37))                       # Branto's two trail lamps
GREEN_WALK = ((120, 63), (292, 75))                 # Ena's lamp, along the lower trail and off upriver


def top(x):
    """The ridge's edge at column x: flat ledges, stepping where the profile steps."""
    y = PROFILE[0][1]
    for (x0, y0), (x1, y1) in zip(PROFILE, PROFILE[1:]):
        if x0 <= x < x1:
            y = y0 if x < (x0 + x1) / 2 + (noise(x0, 1, 401) - .5) * 8 else y1
    return y + (1 if noise(x // 3, 0, 402) > .7 else 0)


def lower_trail(x):
    """The height of the trail that runs along the ridge's side toward the head of the river."""
    (x0, y0), (x1, y1) = GREEN_WALK
    return y0 + (y1 - y0) * (x - x0) / (x1 - x0) + sin(x * .06) * 1.5


def upper_trail(x):
    """The trail up past the lamp posts."""
    (x0, y0), (x1, y1) = POSTS
    return y0 + 5 + (y1 - y0) * (x - x0) / (x1 - x0)


def paint_view():
    s = pygame.Surface((W, H))
    rng = random.Random(21)
    shore = 97
    for y in range(H):
        for x in range(W):
            crest = top(x)
            if y < crest:                                            # the sky, a shade per band, paler low down
                t = y / 70 * 3.2 + smooth(x, y * 2, 40, 403) * .9 - .2
                k = max(0, min(4, int(t + (noise(x, y, 404) - .5) * .35)))
                s.set_at((x, y), SKY[k])
            elif y < shore:                                          # the ridge: strata in ledges, lit from the left
                layer = (y + int(smooth(x, 0, 30, 405) * 6)) % 9
                tone = 2.2 - (y - crest) / 34 + smooth(x, y, 12, 406) * .8 - (x / W) * .5
                if layer == 0:
                    tone += 1.1
                elif layer == 8:
                    tone -= .9
                if noise(x // 5, y // 9, 407) > .8 and x % 5 == 0:
                    tone -= .8                                       # a crack
                if y - crest < 2:
                    tone = 4.6 - (x / W) * 1.6 - (y - crest)         # the moon along its edge
                s.set_at((x, y), ROCK[max(0, min(5, int(tone + (noise(x, y, 408) - .5) * .5)))])
            else:                                                    # the river
                tone = .8 + smooth(x, y * 3, 26, 409) * 1.3
                if (y % 4 == 0) and noise(x // 7, y, 410) > .76:
                    tone = 3
                if 34 < x < 62 and noise(x // 4, y, 411) > .45 and y % 3 == 0:
                    tone = 4 if noise(x, y, 412) > .4 else 3         # the moon on it
                s.set_at((x, y), RIVER[max(0, min(4, int(tone)))])
    for _ in range(46):                                              # stars
        x, y = rng.randrange(W), rng.randrange(2, 56)
        if y < top(x) - 3:
            s.set_at((x, y), rng.choice(((92, 108, 140), (130, 146, 172), (188, 198, 208))))
    for y in range(8, 21):                                           # the moon, a thin one
        for x in range(40, 54):
            if hypot(x - 46.5, y - 14) < 5.6 and hypot(x - 49.4, y - 12.6) > 5.2:
                s.set_at((x, y), MOON)
    for x in range(70, 150):                                         # the trails, a shade paler than the rock
        y = round(upper_trail(x))
        if y > top(x) + 2 and noise(x // 2, 0, 413) > .2:
            s.set_at((x, y), ROCK[4] if x % 7 else ROCK[3])
    for x in range(0, W):
        y = round(lower_trail(x))
        if noise(x // 2, 1, 414) > .24:
            s.set_at((x, y), ROCK[5] if x % 5 == 1 else ROCK[4])
    for x, y in POSTS:                                               # the posts themselves
        for k in range(1, 6):
            s.set_at((x, y + k), (6, 8, 16))
    return s


def frame_with_trees(s):
    """The glade's own pines, near and black, round the edges of the view."""
    rng = random.Random(5)
    pines = sorted((tree for tree, _ in PW.pine_pool().values()), key=lambda tree: tree.get_height())
    low, tall = pines[:len(pines) // 3], pines[len(pines) * 2 // 3:]

    def plant(x, foot, grow, shade, of):
        picture = rng.choice(of)
        big = pygame.transform.scale(picture, (picture.get_width() * grow, picture.get_height() * grow))
        for v in range(big.get_height()):
            for u in range(big.get_width()):
                r, g, b, a = big.get_at((u, v))
                X, Y = x - big.get_width() // 2 + u, foot - big.get_height() + v
                if a > 127 and 0 <= X < W and 0 <= Y < H:
                    light = (r + g + b) / 765
                    s.set_at((X, Y), tuple(int(base + light * shade * k) for base, k in zip((3, 5, 10), (22, 34, 44))))

    for x in range(-4, W + 20, 17):                                  # the near bank's low trees
        plant(x + rng.randrange(-5, 6), 146 + rng.randrange(0, 12), 1, 1.0, low)
    for x, foot in ((-6, 150), (14, 170), (306, 166), (326, 146)):   # and the glade's own, close to
        plant(x, foot, 2, .6, tall)
    return s


def lamp(core, mid, glow, size):
    s = pygame.Surface((17, 17), pygame.SRCALPHA)
    for y in range(17):
        for x in range(17):
            d = hypot(x - 8, y - 8)
            if d < 1.0:
                s.set_at((x, y), (*core, 255))
            elif d < 1.9:
                s.set_at((x, y), (*mid, 255))
            elif d < size and (x + y) % 2 == 0:
                s.set_at((x, y), (*glow, int(150 * (1 - d / size)) + 40))
            elif d < size * .6:
                s.set_at((x, y), (*glow, 110))
    return s


def chip_glow():
    s = pygame.Surface((21, 17), pygame.SRCALPHA)
    for y in range(17):
        for x in range(21):
            d = hypot((x - 10) / 10.5, (y - 8) / 8.5)
            if d < .14:
                s.set_at((x, y), (255, 196, 168, 255))
            elif d < .28:
                s.set_at((x, y), (236, 62, 58, 255))
            elif d < 1 and (x + y) % 2 == 0:
                s.set_at((x, y), (220, 40, 48, int(190 * (1 - d))))
    return s


def pieces():
    pygame.init()
    art = {"night-ridge": frame_with_trees(paint_view())}
    for f, size in enumerate((6.4, 7.4, 5.6)):
        art[f"lamp-amber-{f}"] = lamp((255, 246, 200), (252, 196, 92), (232, 140, 50), size)
        art[f"lamp-green-{f}"] = lamp((226, 255, 224), (112, 236, 142), (52, 178, 104), size)
    art["chip-glow"] = chip_glow()
    return art


def main(folder=OUT):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for name, picture in pieces().items():
        pygame.image.save(picture, str(folder / f"{name}.png"))


if __name__ == "__main__":
    main(*sys.argv[1:])
