"""Paint the two things the Keepers' Tomb's servants leave behind: assets/items/goods/sunstone_shard.png
and gilded_ash.png, 32x32, in the colours of the sunstone already in that folder.

    python prepare_tomb_goods.py [folder]
"""
import os
import random
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame

GOODS = Path(__file__).resolve().parent / "assets" / "items" / "goods"
SHADOW = (14, 8, 18, 100)                                    # every picture in the folder has this one, a pixel down and right
AMBER = ((62, 32, 14), (118, 59, 19), (168, 78, 28), (214, 102, 32), (244, 134, 46), (250, 170, 84), (255, 204, 128), (255, 236, 196))
GLOW = ((255, 190, 74), (255, 222, 122), (255, 248, 214))
STONE = ((44, 36, 38), (70, 60, 60), (100, 88, 84), (136, 122, 112))
ASH = ((58, 50, 54), (82, 73, 76), (108, 98, 98), (138, 127, 123), (170, 158, 148), (202, 191, 175))
GOLD = ((92, 58, 20), (142, 94, 30), (194, 138, 44), (236, 186, 78), (255, 232, 158))


def within(x, y, shape):
    """Whether the middle of this pixel is inside the polygon."""
    x, y, inside = x + .5, y + .5, False
    for (ax, ay), (bx, by) in zip(shape, shape[1:] + shape[:1]):
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
            inside = not inside
    return inside


def finish(pixels):
    """The picture with its shadow under it."""
    out = pygame.Surface((32, 32), pygame.SRCALPHA)
    for x, y in pixels:
        if x < 31 and y < 31:
            out.set_at((x + 1, y + 1), SHADOW)
    for spot, colour in pixels.items():
        out.set_at(spot, colour)
    return out


def edged(pixels, dark, light):
    """Its lower right edge a shade darker and its upper left one lighter, instead of a line round it."""
    was = dict(pixels)
    for x, y in was:
        if (x + 1, y) not in was or (x, y + 1) not in was:
            pixels[x, y] = dark
        elif (x - 1, y) not in was or (x, y - 1) not in was:
            pixels[x, y] = light


def shard():
    """A splinter of the buried sun: hot down the middle, with tomb stone still on the end it broke from."""
    tip, left, right, heel, foot = (22, 0), (13, 9), (26, 9), (6, 23), (19, 26)
    ridge, elbow, end = (18, 9), (21, 13), (11, 29)
    facets = (((tip, ridge, end, heel, left), 5), ((tip, right, elbow, ridge), 4), ((right, foot, end, elbow), 3),
              (((26, 10), (23, 19), foot, (15, 28), (22, 14)), 2), ((ridge, elbow, (17, 22), end, (12, 21)), None),
              (((25, 17), (29, 20), (22, 28), (19, 26)), 3), (((27, 19), (29, 20), (22, 28), (21, 26)), 2))   # a spur beside it
    pixels = {}
    for shape, tone in facets:
        for y in range(32):
            for x in range(32):
                if within(x, y, shape):
                    if tone is None:                         # the hot heart of it, hottest at the top
                        pixels[x, y] = GLOW[2] if y < 14 + (x + y) % 2 else GLOW[1] if y < 19 + (x + y) % 2 else GLOW[0]
                    else:
                        pixels[x, y] = AMBER[tone]
    for x, y in ((17, 6), (16, 7), (15, 9), (14, 11), (13, 12), (12, 14), (11, 16)):       # light along the near face
        pixels[x, y] = AMBER[6]
    for x, y in ((24, 11), (23, 12), (23, 13), (22, 15)):                           # and a crack down the far one
        pixels[x, y] = AMBER[1]
    edged(pixels, AMBER[1], AMBER[7])
    crust = ((4, 22), (7, 22), (9, 25), (11, 24), (13, 27), (17, 25), (19, 27), (22, 26), (20, 30), (12, 31), (6, 28))
    stone = {(x, y): STONE[1 + ((x * 5 + y * 3) % 7 < 3)] for y in range(32) for x in range(32) if within(x, y, crust)}
    edged(stone, STONE[0], STONE[3])
    for spot in ((6, 24), (7, 25), (8, 26), (10, 27), (11, 27), (15, 28), (16, 28), (18, 28)):      # its gilding
        stone[spot] = GOLD[3]
    pixels.update(stone)
    for spot in ((19, 26), (20, 26), (21, 26)):              # no gap between the splinter and the crust
        pixels.setdefault(spot, AMBER[1])
    for x, y in ((14, 10), (13, 10), (15, 10), (14, 9), (14, 11)):                      # one glint, as the sunstone has
        pixels[x, y] = (255, 252, 240)
    return finish(pixels)


def ash():
    """A heap of lamp ash with gold in it, swept into a keeper's dish."""
    rng, pixels = random.Random(7), {}
    top = {x: 21 - 12.4 * max(0, 1 - (abs(x + .5 - 15) / 12.8) ** 1.45) ** 1.15 + (x in (9, 10, 19, 23)) for x in range(3, 29)}
    for x, high in top.items():
        for y in range(int(high), 24):
            lit = 4.3 - max(0, (x - 12) / 4) - (y - high) / 8 + (rng.random() < .16) * rng.choice((-1, 1))
            pixels[x, y] = ASH[max(0, min(5, round(lit)))]
    for x, high in top.items():
        pixels[x, int(high)] = ASH[5] if x < 16 else ASH[2]
    for _ in range(22):                                      # the gilding, thickest low down where it settles
        x = rng.randint(5, 26)
        y = rng.randint(int(top[x]) + 1, 22)
        pixels[x, y] = GOLD[3 if x < 19 else 2]
    for x, y in ((11, 15), (16, 12), (14, 19), (20, 18), (8, 20)):
        pixels[x, y] = GOLD[4]
        pixels[x + 1, y] = GOLD[3]
    for y in range(21, 30):                                  # the dish: a bright lip, a round belly, a foot
        half = {21: 14, 22: 14.5, 23: 14, 24: 13, 25: 11.5, 26: 9.5, 27: 7, 28: 5, 29: 6}[y]
        for x in range(32):
            across = (x + .5 - 16) / half
            if abs(across) > 1 or y < 23 and abs(across) < (.93 if y == 21 else .72):
                continue
            tone = 3 - (across + 1) * 1.05 - (y - 22) * .12 + (y in (22, 23)) * .9 - (y == 24) * .6
            pixels[x, y] = GOLD[max(0, min(4, round(tone)))]
    out = finish(pixels)
    for spot, tone in (((9, 6), 3), ((21, 6), 2), ((17, 3), 4), ((25, 10), 3), ((5, 12), 2)):       # what the air took
        out.set_at(spot, GOLD[tone])
    return out


def main():
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else GOODS
    pygame.image.save(shard(), str(folder / "sunstone_shard.png"))
    pygame.image.save(ash(), str(folder / "gilded_ash.png"))


if __name__ == "__main__":
    main()
