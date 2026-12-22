"""Bake the Crew Bunks close-up using the game's field heads and Windehus quilts."""
import json
import random
from pathlib import Path

import pygame as pg

from prepare_field_cast import palette, pose

ASSETS = Path(__file__).resolve().parent / "assets"
OUT = ASSETS / "waterway"


def build():
    rng = random.Random(708)
    image = pg.Surface((32, 24), pg.SRCALPHA)

    def box(x, y, w, h, color):
        image.fill("#" + color, (x, y, w, h))

    def save(name):
        pg.image.save(image, str(OUT / (name + ".png")))

    # The two leaves swing back into the jambs. Keep a clear path down the middle.
    for x in (0, 26):
        box(x, 0, 6, 24, "171625")
        wood = 3 if not x else 27
        box(wood, 4, 2, 18, "865334")
        box(wood, 5, 1, 16, "a46d40")
        for y in (6, 18):
            box(wood, y, 2, 2, "40404d")
            box(wood, y, 2, 1, "70707b")
        box(wood, 12, 2, 2, "c68d43")
        post = 0 if not x else 29
        box(post, 0, 3, 23, "28313a")
        box(post+1, 0, 1, 22, "455361")
        for y in range(2, 23, 6):
            box(post, y, 3, 1, "19232e")
    box(0, 0, 32, 3, "33414a")
    box(1, 0, 30, 1, "65717b")
    box(2, 3, 28, 1, "171625")
    save("bunk-door-open")

    image = pg.Surface((160, 90))
    box(0, 0, 160, 90, "101324")
    for y in range(0, 41, 6):
        for x in range(-(y % 12), 160, 13):
            box(x, y, 12, 5, rng.choice(("28263a", "2e3047", "222638", "25283f")))
            box(x, y, 11, 1, "38384e")
            box(x+1, y+4, 10, 1, "1e2031")
    # Three vaulted spillway arches with dark water beyond.
    for cx in (8, 80, 152):
        for r, color in ((22, "111324"), (21, "454359"), (19, "373448"),
                         (16, "191929"), (14, "0d1022")):
            pg.draw.circle(image, "#"+color, (cx, 20), r)
            box(cx-r, 20, 2*r, 20, color)
        box(cx-3, 0, 6, 6, "555067")
        box(cx-2, 5, 4, 2, "2d3044")
        for y in range(14, 40, 6):
            for x in (cx-21, cx+16):
                box(x, y, 5, 1, "191929")
        for x in range(cx-11, cx+14, 7):
            box(x, 12, 2, 24, "171b30")
        for y in range(21, 39):
            box(cx-14, y, 28, 1, rng.choice(("132338", "122035", "182d40")))
            box(cx+rng.randrange(-14, 8), y, rng.randrange(1, 7), 1, "254051")
    for y in range(40, 90, 5):
        for x in range(-rng.randrange(30), 160, 32):
            box(x, y, 31, 4, rng.choice(("352638", "372736", "3f2b3b")))
            box(x+1, y, 29, 1, "4e3441")
            box(x+4, y+2, rng.randrange(2, 16), 1, "282031")
    for x in (24, 128):
        box(x-1, 0, 10, 49, "161521")
        box(x, 0, 7, 47, "523237")
        box(x+1, 0, 2, 45, "71433a")
        for y in (4, 38, 42):
            box(x-1, y, 9, 3, "262133")
            box(x-1, y, 8, 1, "534956")
    for y, color in ((0, "13131d"), (2, "36212c"), (4, "54323a")):
        box(0, y, 160, 2, color)
    for x in (44, 116):
        for y in range(6, 16):
            box(x, y, 1+(y % 2), 1, "171422")
        for r, col in ((12, "553637"), (8, "7e4633"), (6, "b66430")):
            pg.draw.circle(image, "#"+col, (x, 19), r)
        box(x-4, 15, 9, 10, "261926")
        box(x-3, 14, 7, 12, "553136")
        box(x-3, 16, 7, 8, "ec9437")
        box(x-2, 16, 5, 7, "ffcb52")
        box(x-4, 15, 8, 1, "c68d48")
    room = ASSETS / "town/rooms"
    sheet = pg.image.load(str(room/"furniture.png"))
    furniture = json.loads((room/"furniture.json").read_text())
    for i, x in enumerate((44, 80, 116)):
        bed = sheet.subsurface(furniture[f"bed-{i}"])
        box(x-13, 42, 29, 36, "171525")
        image.blit(pg.transform.scale(bed, (26, 52)), (x-13, 26))
        for dx in (-12, 10):
            box(x+dx, 25, 3, 5, "55312b")
            box(x+dx, 25, 3, 1, "c28b52")
        for dx in (-7, 0, 7):
            box(x+dx-1, 29, 3, 1, "b47b46")
            box(x+dx, 28, 1, 3, "cb9655")
    save("bunks-night")
    for hero in ("retri", "temur"):
        ink = palette(hero, "Unbound")
        image = pg.Surface((32, 13), pg.SRCALPHA)
        for (x, y), key in pose(hero, "down", None).items():
            if y >= 12:
                continue
            box(x, y, 1, 1, ink[key])
            if y in (7, 8, 9) and x in (5, 6, 9, 10):
                key = "k" if y == 9 else "f"
            box(x+16, y, 1, 1, ink[key])
        save("bunks-"+hero)


if __name__ == "__main__":
    build()

