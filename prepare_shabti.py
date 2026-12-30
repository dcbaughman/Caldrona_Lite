"""Draw the dead soldier in the Feeding Tunnels and the shabti he was holding.

    python prepare_shabti.py

    assets/depths/soldier-0..2.png   his bones, 32 x 32, two tiles wide; the figure in his ribs catches the light
    assets/depths/soldier-taken.png  the same, once it has been taken
    assets/items/story/shabti.png    the figure itself, for the Story page (32 x 32)

Lit from the top left with a dark outline, like the eggs beside him and the rest of assets/items.
"""
from math import cos, hypot, pi, sin, sqrt
from pathlib import Path
import sys

import pygame

from prepare_story_items import outline

ROOT = Path(__file__).resolve().parent / "assets"
INK = (12, 9, 18)
BONE = ((44, 34, 40), (82, 66, 62), (124, 104, 88), (166, 146, 118), (204, 186, 152), (232, 220, 188), (250, 244, 222))
IRON = ((18, 18, 26), (36, 38, 48), (58, 62, 76), (88, 94, 110), (126, 134, 150), (172, 180, 194), (220, 228, 236))
CLOAK = ((26, 10, 16), (48, 16, 22), (74, 24, 28), (102, 36, 34), (130, 54, 44))
SILK = ((72, 67, 99), (110, 105, 140), (156, 151, 183), (208, 205, 224))
GLAZE = ((5, 26, 40), (8, 52, 72), (14, 86, 106), (28, 128, 144), (66, 174, 180), (134, 216, 210), (218, 250, 240))
GLINT = (0, 1, 2)                   # how brightly the figure catches the light, frame by frame


def tone(ramp, value):
    return ramp[max(0, min(len(ramp) - 1, round(value)))]


def blank(size=32):
    return pygame.Surface((size, size), pygame.SRCALPHA)


def dot(s, x, y, colour):
    if 0 <= x < s.get_width() and 0 <= y < s.get_height():
        s.set_at((int(x), int(y)), (*colour, 255))


def ball(s, cx, cy, rx, ry, ramp, bright=5.6, edge=True):
    """A round thing lit from the upper left, with a dark rim where it turns away."""
    for y in range(int(cy - ry) - 2, int(cy + ry) + 3):
        for x in range(int(cx - rx) - 2, int(cx + rx) + 3):
            dx, dy = (x + .5 - cx) / rx, (y + .5 - cy) / ry
            n = dx * dx + dy * dy
            if n < 1:
                dot(s, x, y, tone(ramp, bright * max(0, -.5 * dx - .6 * dy + .62 * sqrt(1 - n)) + .9))
            elif edge and hypot((x + .5 - cx) / (rx + 1), (y + .5 - cy) / (ry + 1)) < 1:
                dot(s, x, y, INK)


def bone(s, x0, y0, x1, y1, ramp=BONE, thick=1.0, knobs=True):
    """A long bone: a lit shaft two pixels through, knuckled at both ends, inked round."""
    steps = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
    shaft = {}
    for k in range(steps + 1):
        t = k / steps
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        r = thick + (.55 if knobs and (t < .12 or t > .88) else 0)
        for py in range(int(y - r) - 1, int(y + r) + 2):
            for px in range(int(x - r) - 1, int(x + r) + 2):
                dx, dy = px + .5 - x, py + .5 - y
                if hypot(dx, dy) <= r:
                    value = 4.0 - (dx * .7 + dy * 1.1) / r * 1.7
                    shaft[px, py] = max(value, shaft.get((px, py), -9))
    for px, py in shaft:
        for ax, ay in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (px + ax, py + ay) not in shaft:
                dot(s, px + ax, py + ay, INK)
    for (px, py), value in shaft.items():
        dot(s, px, py, tone(ramp, value))


def shade(s, cx, cy, rx, ry):
    for y in range(32):
        for x in range(32):
            d = ((x + .5 - cx) / rx) ** 2 + ((y + .5 - cy) / ry) ** 2
            if d < 1:
                s.set_at((x, y), (10, 6, 18, 150 if d < .6 else 80))


def cloak(s):
    """What the moths left of it, spread behind him and out over the floor."""
    for y in range(18, 31):
        t = (y - 18) / 12
        left, right = 7.5 - 4.5 * t ** .7, 17.0 + 3.0 * t
        for x in range(32):
            if left <= x + .5 <= right and y < 29.4 + 1.1 * sin(x * 1.9) + .8 * sin(x * .8 + 2):
                fold = cos((x - left) / (right - left) * 5.2 * pi)
                edge = x + .5 - left < 1 or right - x - .5 < 1
                dot(s, x, y, CLOAK[0] if edge else tone(CLOAK, 2.3 + 1.3 * fold + (1 - t) - (x - left) / (right - left)))


def ribs(s):
    """Open down the middle, and broken away low on one side: that is where it shows."""
    for y in range(20, 27):                                             # the dark inside him
        for x in range(32):
            if abs(x + .5 - 12.5) < 4.6 - .06 * (y - 23) ** 2:
                dot(s, x, y, INK)
    for n, y in enumerate((20, 22, 24)):
        for side in (-1, 1):
            for out in ((2, 3) if n == 0 else (3, 4) if n < 2 or side < 0 else (4,)):
                x = 12 + side * out + (side < 0)
                dot(s, x, y + (out > 3), tone(BONE, 4.8 - (side > 0) * 1.4 - (out > 3) * 1.1 - n * .3))


def figure_in_the_dark(s, glint):
    """A blue face and the wrapped length of him, wedged upright where the heart was."""
    for row, line in enumerate(("353", "454", "343", "232", "121")):
        for col, value in enumerate(line):
            dot(s, 11 + col, 21 + row, tone(GLAZE, int(value) + (glint > 0) * .6))
    if glint:
        dot(s, 12, 21, (240, 255, 250))
    if glint == 2:
        for ax, ay in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            dot(s, 12 + ax, 21 + ay, GLAZE[6])
            dot(s, 12 + ax * 2, 21 + ay * 2, GLAZE[4])


def skull(s, cx, cy):
    ball(s, cx, cy, 4.2, 3.7, BONE, bright=6.2)
    left, top = int(cx), int(cy)
    for y, x0, x1, value in ((top + 3, -2, 2, 3.4), (top + 4, -2, 2, 2.4)):                  # the jaw
        dot(s, left + x0 - 1, y, INK)
        dot(s, left + x1, y, INK)
        for x in range(x0, x1):
            dot(s, left + x, y, tone(BONE, value - x * .3))
    for x in (-3, -2, 1, 2):                                            # the eyes, one low: his head has tipped
        for y in (0, 1):
            dot(s, left + x, top + y + (x > 0), INK)
    dot(s, left - 1, top + 2, INK)
    for x in (-2, 0):
        dot(s, left + x, top + 4, BONE[0])


def soldier(glint=None):
    """Sat against the rock with his legs out, held up by the silk he was wound in, a head and shoulders
    the size of anybody's in the field. glint is None once the figure has gone from his ribs."""
    s = blank()
    shade(s, 15.5, 28.8, 13.0, 2.9)
    cloak(s)
    ball(s, 12.5, 27.2, 3.6, 1.5, BONE, bright=4.6)                     # the hips
    ribs(s)
    if glint is not None:
        figure_in_the_dark(s, glint)
    bone(s, 12, 28.2, 22, 28.8, thick=.8)                               # one leg flat along the floor
    bone(s, 15, 27.2, 18.4, 23.8, thick=.8)                             # and one knee up
    bone(s, 18.4, 23.8, 21.2, 27.4, thick=.8, knobs=False)
    ball(s, 22.6, 27.0, 1.8, 1.4, IRON, bright=4.6)                     # his boots
    ball(s, 24.0, 29.0, 2.1, 1.5, IRON, bright=4.4)
    bone(s, 7.4, 22, 6.0, 27.4, thick=.75)                              # an arm let fall
    for x, y in ((4, 29), (6, 29)):
        dot(s, x, y, BONE[4])
    bone(s, 17.2, 22, 14.8, 25.6, thick=.7, knobs=False)                # and the other still across his chest
    ball(s, 7.6, 20.6, 2.4, 1.9, IRON)                                  # what is left of his harness
    ball(s, 17.2, 20.6, 2.3, 1.8, IRON, bright=4.6)
    skull(s, 12.4, 14.6)
    for (x0, y0), (x1, y1), drop in (((2, 17), (10, 27), 2.0), ((20, 17), (14, 26), 1.0), ((2, 27), (20, 28), 1.5), ((8, 10), (3, 20), -1.0)):
        n = max(abs(x1 - x0), abs(y1 - y0))
        for k in range(n + 1):                                          # silk
            t = k / n
            if (k * 7 + x0) % 5 != 4:
                dot(s, x0 + (x1 - x0) * t, y0 + (y1 - y0) * t + drop * sin(pi * t), SILK[3 if k % 4 == 1 else 2 if t < .6 else 1])
    return s


def shabti():
    """Glazed the blue of deep water: a striped wig, arms crossed, wrapped to the feet, with a column of
    small signs down his front."""
    s = blank()
    for y in range(10, 30):                                             # the wrapped length of him
        half = min(7.0, 4.6 + (y - 10) * 1.0) if y < 18 else 7.0 - (y - 18) * .32 if y < 27 else 4.6
        for x in range(32):
            u = (x + .5 - 16) / half
            if abs(u) < 1:
                dot(s, x, y, tone(GLAZE, 3.8 - 1.7 * u - 1.1 * u * u - (y > 26) * .6))
    for y in range(1, 15):                                              # the wig, striped, down over his shoulders
        half = 5.4 * sqrt(max(0, 1 - ((y + .5 - 7) / 6.0) ** 2)) if y < 8 else 5.5
        for x in range(32):
            u = x + .5 - 16
            if abs(u) < half and (y < 9 or abs(u) > 2.4):
                dot(s, x, y, tone(GLAZE, (3.2 if y % 2 else .9) - u * .16 + (y < 4) * .5))
    for y in range(4, 11):                                              # his face
        for x in range(32):
            dx, dy = (x + .5 - 16) / 3.2, (y + .5 - 7) / 3.6
            if dx * dx + dy * dy < 1:
                dot(s, x, y, tone(GLAZE, 5.0 - dx * .9 - max(0, dy) * .7))
    for x in (14, 17):
        dot(s, x, 7, INK)
        dot(s, x, 6, GLAZE[2])
    dot(s, 15, 7, GLAZE[6])
    dot(s, 15, 9, GLAZE[1])
    dot(s, 16, 9, GLAZE[1])
    for y in (11, 12, 13):                                              # a plaited beard
        dot(s, 15, y, GLAZE[2 - y % 2])
        dot(s, 16, y, GLAZE[0])
    for x0, x1, bright in ((21, 13, 4.2), (10, 18, 5.4)):               # his arms, one over the other
        n = abs(x1 - x0)
        for k in range(n + 1):
            x, y = x0 + (k if x1 > x0 else -k), round(19 - k * .5)
            dot(s, x, y, tone(GLAZE, bright))
            dot(s, x, y + 1, tone(GLAZE, bright - 1.2))
            dot(s, x, y + 2, GLAZE[0])
            if k > 1:
                dot(s, x, y - 1, GLAZE[1])
        for dx in (0, 1 if x1 > x0 else -1):                            # a fist
            dot(s, x1 + dx, 15, tone(GLAZE, bright + .8))
            dot(s, x1 + dx, 16, tone(GLAZE, bright))
    for y in range(22, 29):                                             # his column of signs
        dot(s, 13, y, GLAZE[1])
        dot(s, 18, y, GLAZE[0])
        for x in (14, 15, 16, 17):
            dot(s, x, y, GLAZE[5 if x < 16 else 4])
    for y, xs in ((22, (15, 16)), (23, (14,)), (24, (15, 16, 17)), (25, (14, 16)), (26, (15,)), (27, (14, 15, 17))):
        for x in xs:
            dot(s, x, y, INK)
    for x, y in ((13, 2), (12, 3), (10, 15), (10, 16), (11, 23), (11, 24)):                  # light, on the glaze
        if s.get_at((x, y))[3]:
            dot(s, x, y, GLAZE[6])
    return outline(s)


def main(root=ROOT):
    pygame.init()
    lair, items = Path(root) / "depths", Path(root) / "items" / "story"
    for folder in (lair, items):
        folder.mkdir(parents=True, exist_ok=True)
    for frame, glint in enumerate(GLINT):
        pygame.image.save(soldier(glint), str(lair / f"soldier-{frame}.png"))
    pygame.image.save(soldier(), str(lair / "soldier-taken.png"))
    pygame.image.save(shabti(), str(items / "shabti.png"))


if __name__ == "__main__":
    main(*sys.argv[1:])
