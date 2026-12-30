"""Draw the Story page's icons that the item set hasn't got, into assets/items/story/ (32 x 32).

    python prepare_story_items.py

    mill_bearings.png   letter.png   rubbing.png   last_page.png   red_chip.png

Lit from the top left with a dark outline, like the rest of assets/items.
"""
from math import atan2, hypot, pi, sin
from pathlib import Path
import sys

import pygame

from prepare_town_tiles import BRONZE, noise, ramp

OUT = Path(__file__).resolve().parent / "assets" / "items" / "story"
INK = (22, 16, 22)
PAPER = ((112, 86, 58), (156, 126, 86), (196, 168, 122), (222, 200, 156), (240, 224, 188), (252, 242, 216))
CHAR = ((26, 24, 30), (48, 44, 52), (78, 72, 80), (116, 108, 112))
RED = ((62, 8, 20), (116, 14, 32), (178, 32, 44), (228, 74, 66), (255, 150, 122), (255, 224, 204))


def outline(s):
    w, h = s.get_size()
    solid = {(x, y) for y in range(h) for x in range(w) if s.get_at((x, y))[3]}
    for x, y in solid:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + dx, y + dy) not in solid and 0 <= x + dx < w and 0 <= y + dy < h:
                s.set_at((x + dx, y + dy), (*INK, 255))
    return s


def blank():
    return pygame.Surface((32, 32), pygame.SRCALPHA)


def bearings():
    """Three bronze rings, one leaning on the others."""
    s = blank()
    for cx, cy, r in ((11, 11, 7.6), (21, 13, 7.6), (15, 22, 8.0)):
        for y in range(32):
            for x in range(32):
                d = hypot(x + .5 - cx, y + .5 - cy)
                if d <= r and d >= r * .4:
                    a = atan2(y + .5 - cy, x + .5 - cx)
                    tone = 2.8 - 1.7 * sin(a + pi / 4) + (1.0 if abs(d - r * .72) < .7 else 0) - (d > r - 1) * .8
                    s.set_at((x, y), (*ramp(BRONZE, tone), 255))
                elif d < r * .4:
                    s.set_at((x, y), (*INK, 255))
                elif d <= r + 1 and s.get_at((x, y))[3]:
                    s.set_at((x, y), (*INK, 255))
    return outline(s)


def sheet(left, top, right, bottom, lean=0.0):
    s = blank()
    for y in range(top, bottom):
        for x in range(left, right):
            X = x + round((y - top) * lean)
            if (x in (left, right - 1) or y in (top, bottom - 1)) and noise(x, y, 71) > .74:
                continue
            tone = 4.2 - (x - left) / (right - left) * .9 - (y - top) / (bottom - top) * .7 + (noise(x // 2, y // 2, 72) - .5) * .7
            if 0 <= X < 32:
                s.set_at((X, y), (*ramp(PAPER, tone), 255))
    return s


def letter():
    """Branto's: folded in three, gone soft and dark at one corner with lamp oil."""
    s = sheet(4, 8, 28, 25)
    for x in range(4, 28):
        for y, tone in ((13, 2.0), (14, 4.8), (19, 1.8), (20, 4.4)):
            s.set_at((x, y), (*ramp(PAPER, tone), 255))
    for y0, x0, x1 in ((10, 7, 20), (11, 7, 15), (16, 8, 22), (17, 8, 18)):
        for x in range(x0, x1):
            if noise(x, y0, 73) > .3:
                s.set_at((x, y0), (*CHAR[2], 255))
    for y in range(8, 25):
        for x in range(4, 28):
            if hypot(x - 26, y - 24) < 7 + noise(x, y, 74) * 2 and s.get_at((x, y))[3]:
                r, g, b, _ = s.get_at((x, y))
                s.set_at((x, y), (int(r * .78), int(g * .72), int(b * .56), 255))
    return outline(s)


def rubbing():
    """Charcoal over a carved seal: a ring of old letters in white, and the slashes through them."""
    s = sheet(5, 3, 27, 29)
    for y in range(5, 27):
        for x in range(7, 25):
            d = hypot(x + .5 - 16, y + .5 - 16)
            grain = noise(x, y, 75)
            if d < 11 + noise(x // 3, y // 3, 76) * 2 and grain > .16:
                s.set_at((x, y), (*CHAR[1 if grain > .5 else 2], 255))
            if 6.2 < d < 8.4 and int((atan2(y - 16, x - 16) + pi) * 4.2) % 2 == 0 or d < 2.2:
                s.set_at((x, y), (*PAPER[4], 255))
    for k in (-5, 0, 5):
        for i in range(-8, 9):
            x, y = 16 + k + i // 2, 16 - i
            if 7 <= x < 25 and 6 <= y < 26:
                s.set_at((x, y), (*PAPER[5], 255))
    return outline(s)


def last_page():
    """Out of the foreman's ledger, and out of the stove: ruled columns, and a burned edge."""
    s = sheet(6, 3, 26, 29)
    for y in range(6, 27, 3):
        for x in range(8, 24):
            s.set_at((x, y), (*ramp(PAPER, 2.2), 255))
            if x < 19 and noise(x, y, 77) > .34:
                s.set_at((x, y - 1), (*CHAR[2], 255))
    for y in range(4, 28):
        s.set_at((20, y), (150, 60, 52, 255))
    for y in range(3, 29):
        for x in range(6, 26):
            if not s.get_at((x, y))[3]:
                continue
            burn = (25 - x) + (28 - y) * .55 - noise(x // 2, y // 2, 78) * 3.5
            if burn < 2.4:
                s.set_at((x, y), (0, 0, 0, 0))
            elif burn < 4.2:
                s.set_at((x, y), (*CHAR[0 if burn < 3.4 else 1], 255))
            elif burn < 6:
                s.set_at((x, y), (*ramp(PAPER, 1), 255))
    return outline(s)


def red_chip():
    """A splinter of the Call Stone: garnet glass, cut like nothing was meant to cut it."""
    s = blank()
    points = ((9, 21), (12, 8), (19, 4), (24, 12), (22, 23), (15, 28))
    pygame.draw.polygon(s, (*RED[2], 255), points)
    for facet, tone in ((((12, 8), (19, 4), (17, 13)), 4), (((9, 21), (12, 8), (17, 13), (14, 20)), 3), (((19, 4), (24, 12), (17, 13)), 2),
                        (((24, 12), (22, 23), (14, 20), (17, 13)), 1), (((9, 21), (14, 20), (22, 23), (15, 28)), 0)):
        pygame.draw.polygon(s, (*RED[tone], 255), facet)
    for x, y in ((13, 10), (13, 11), (14, 9), (12, 13)):
        s.set_at((x, y), (*RED[5], 255))
    for x, y in ((17, 13), (16, 14), (18, 14), (17, 15)):
        s.set_at((x, y), (*RED[4], 255))
    return outline(s)


def main(folder=OUT):
    pygame.init()
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for name, make in (("mill_bearings", bearings), ("letter", letter), ("rubbing", rubbing), ("last_page", last_page), ("red_chip", red_chip)):
        pygame.image.save(make(), str(folder / f"{name}.png"))


if __name__ == "__main__":
    main(*sys.argv[1:])
