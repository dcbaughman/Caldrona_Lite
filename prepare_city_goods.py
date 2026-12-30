"""Paint the two things Velakanta's drowned watch leaves behind: assets/items/goods/drowned_bronze.png
and sea_glass_chip.png, 32x32, lit and shadowed like the tomb's two beside them.

    python prepare_city_goods.py [folder]
"""
import math
import random
import sys
from pathlib import Path

import pygame

from prepare_tomb_goods import GOODS, edged, finish, within

BRONZE = ((52, 31, 24), (94, 56, 32), (138, 86, 44), (182, 122, 62), (220, 166, 96), (248, 214, 152))
GREEN = ((20, 48, 50), (32, 76, 74), (50, 108, 100), (80, 144, 128), (122, 180, 156), (176, 216, 192))   # what the river did to it
GLASS = ((16, 62, 92), (24, 92, 124), (38, 126, 154), (72, 164, 182), (124, 202, 208), (182, 232, 228), (236, 252, 246))

# Half the bell's width, from its crown down to its lip.
BELL = (3.4, 5.6, 7, 7.8, 8.2, 8.4, 8.5, 8.6, 8.8, 9, 9.3, 9.6, 10, 10.5, 11.1, 11.9, 12.8, 13.6, 13.8, 13.2)
LEAN = math.radians(-9)


def bronze():
    """A small bell with a piece out of its lip, gone green, and bare metal where it has been knocked and rubbed."""
    rng, pixels, broken = random.Random(4), {}, set()
    bite = ((.6, 24), (1.8, 18), (3.6, 16.6), (3.4, 14), (5.6, 12.6), (6.6, 15), (8.4, 16.4), (8, 24))
    crack = {(5, 11), (5, 10), (4, 9), (5, 8), (4, 7)}
    for py in range(32):
        for px in range(32):
            dx, dy = px + .5 - 15.6, py + .5 - 17.5
            x, y = dx * math.cos(LEAN) + dy * math.sin(LEAN), dy * math.cos(LEAN) - dx * math.sin(LEAN) + 10.5
            if y < 0:                                        # the loop it hung by
                far = math.hypot(x, y + 1.6)
                if 1.3 <= far < 3.7:
                    pixels[px, py] = BRONZE[4 if x < -.5 else 3 if x < 1 else 1]
                continue
            if y >= len(BELL) or abs(x) > BELL[int(y)] or within(x - .5, y - .5, bite):
                continue
            across = x / BELL[int(y)]
            tone = 3.7 - abs(across + .45) * 2.7 + (rng.random() < .07) * rng.choice((-.7, .7))
            lip, band = y >= 16, 4.4 <= y < 6
            tone += (.7 if y < 17.6 else -.7) if lip else .5 if band else -.9 if 6 <= y < 7 else 0      # it rolls out into the light, and under
            worn = lip or band or math.hypot(x + 4.2 - (y - 11) * .5, (y - 11) * .7) < 1.5
            pixels[px, py] = (BRONZE if worn else GREEN)[max(1, min(5, round(tone)))]
            if (math.floor(x), math.floor(y)) in crack:
                pixels[px, py] = GREEN[0]
            if within(x + .9, y - .5, bite) or within(x - .5, y + .7, bite):
                broken.add((px, py))
    was = dict(pixels)
    edged(pixels, GREEN[0], GREEN[5])
    for spot, colour in was.items():                         # bare metal keeps its own edge
        if colour in BRONZE and pixels[spot] != colour:
            pixels[spot] = BRONZE[0] if pixels[spot] == GREEN[0] else BRONZE[5]
    for spot in broken:                                      # clean metal where it broke
        pixels[spot] = BRONZE[4]
    return finish(pixels)


def glass():
    """A piece of a net float, rolled round by the river: no sharp edge on it, frosted, and a bubble still inside."""
    pixels, rng = {}, random.Random(5)
    for y in range(32):
        for x in range(32):
            dx, dy = x + .5 - 15.6, (y + .5 - 16.4) * 1.12
            turn = math.atan2(dy, dx)
            deep = 11.6 + 1.7 * math.cos(3 * turn + .5) + 1.2 * math.cos(2 * turn + .9) - math.hypot(dx, dy)
            if deep <= 0:
                continue
            slant = -(dx + dy) / 18                          # 1 at the upper left, -1 at the lower right
            tone = 1.6 + slant * .5 if deep > 3.2 else 2.6 + slant * 2.2                # see-through inside, milky at the rim
            tone += max(0, 2.6 - math.hypot(dx - 4.5, dy - 5) / 2.1)                    # and the light coming out on the far side
            tone += (rng.random() < .1) * rng.choice((-.6, .6))                         # the frosting
            pixels[x, y] = GLASS[max(0, min(5, round(tone)))]
    edged(pixels, GLASS[0], GLASS[5])
    for x, y in ((8, 11), (9, 10), (10, 9), (11, 9), (9, 11), (10, 10), (8, 12)):
        pixels[x, y] = GLASS[6]
    for x, y, tone in ((13, 15, 4), (14, 14, 4), (15, 14, 3), (13, 16, 3), (16, 15, 0), (15, 17, 0), (16, 16, 0), (14, 17, 0),
                       (14, 15, 6), (15, 15, 1), (14, 16, 1), (15, 16, 2), (18, 11, 4), (12, 20, 4), (12, 21, 0)):
        pixels[x, y] = GLASS[tone]
    return finish(pixels)


def main():
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else GOODS
    pygame.image.save(bronze(), str(folder / "drowned_bronze.png"))
    pygame.image.save(glass(), str(folder / "sea_glass_chip.png"))


if __name__ == "__main__":
    main()
