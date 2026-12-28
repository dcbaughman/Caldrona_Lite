"""The Dregs on the Drovers' Road, by name: their faces, and what tells one of them from the next.

    python prepare_drovers_faces.py

prepare_dregs.py draws the men. This is the rest of it. The faces are made out of the cast's own portraits, dressed as the
drawings are, until there are paintings of their own: Ragwort and Midge from the Bruiser's, and Burr, Tick and Pim from the
Lookout's. Ragwort has Emeric's hat on, with the red taken out of it, and Tick has a pair of goggles like Fenn's.

    assets/portraits/cast/<burr, tick, midge, pim, ragwort>.png        128x128, on the cast's teal
    assets/portraits/cast/<burr, tick, ragwort>-22.png                 for the battle's turn order
    assets/field-cast/midge.png, pim.png                               Dregs of Windehus in other colors

To give one of them his real face, put the painting there under the same name, take him out of FACES so that nobody draws
over it, and run this for the small one, after pointing SMALL at where his face is in it.
"""
from colorsys import rgb_to_hsv

import pygame

from prepare_drovers_cast import FIELD, load, ROOT, shade
from prepare_party_portraits import small

CAST = ROOT / "portraits" / "cast"
TEAL = (0, 126, 128)


def ramp(inks):
    return tuple(tuple(int(ink[i:i + 2], 16) for i in (0, 2, 4)) for ink in inks.split())


TAN = ramp("160e10 3c2220 683a2c 9a5a3c cc8c50 f2c878")
MOSS = ramp("101410 26301e 405030 64783a 96a650 ccd482")
ASH = ramp("16121a 3a3340 645a68 968a94 c6bcc0 ece6e2")
STRAW = ramp("1c120c 5a3c1c 946a2c c89c48 e6c678 fbe8ae")
GINGER = ramp("1a0c0c 54201a 8c3c22 c0602c e08c48 f6bc78")
COAL = ramp("0e0c14 201c2a 343044 504c62 7a7688 a8a4b0")
SLATE = ramp("0e1018 242c3c 3e4c62 5e7088 8a9cb0 c0ccd4")
NAVY = ramp("12121c 262a3c 3c4660 566684 8496b0 b8c4d0")
WINE = ramp("160c14 3c1a2c 662c44 94485c bc7478 e0a898")
FELT = ramp("180e10 3c2018 68382a 965a36 c48450 eeb878")
SCARLET = ramp("1c0a10 4a141c 7c2024 b03028 d85038 f4864c")
# The same for the small pictures, color by color.
BLOND = {"38424e": "2c384c", "5c6a74": "52647c", "4b2020": "4a3018", "863321": "946a2c", "c65924": "c89c48", "f49433": "f0d488",
         "6d7891": "52647c", "383449": "242c3c", "c1ced5": "a9bccc", "384a26": "3c1a2c", "718334": "662c44", "acc159": "94485c",
         "de5214": "8a9cb0", "ff9226": "c0ccd4"}
BLUE = {"3b5224": "2c384c", "78943b": "52647c", "bcd258": "93a6ba", "96371c": "946a2c", "eb5617": "d0a850", "ff9d2c": "f0d488"}


def swapped(picture, colors):
    table = {tuple(pygame.Color("#" + a))[:3]: tuple(pygame.Color("#" + b))[:3] for a, b in colors.items()}
    out = picture.copy()
    for y in range(out.get_height()):
        for x in range(out.get_width()):
            p = tuple(out.get_at((x, y)))
            if p[3] and p[:3] in table:
                out.set_at((x, y), (*table[p[:3]], 255))
    return out


def hsv(color):
    h, s, v = rgb_to_hsv(*(c / 255 for c in color[:3]))
    return h * 360, s, v


def redyed(name, *dyes):
    """Somebody's portrait, with whatever each dye picks out (x, y, hue, saturation, value) put into its colors."""
    source = load(CAST / f"{name}.png")
    out = source.copy()
    for y in range(source.get_height()):
        for x in range(source.get_width()):
            spot = x, y, *hsv(source.get_at((x, y)))
            into = next((colors for picks, colors in dyes if picks(*spot)), None)
            if into:
                out.set_at((x, y), (*shade(into, spot[-1]), 255))
    return out


def cloth(x, y, h, s, v):
    """Everything the Dregs wear in green."""
    return 45 < h < 150 and s > .25


def scarf(x, y, h, s, v):
    """The orange on them, below the eyes."""
    return y > 50 and (h < 36 or h > 350) and s > .74 and v > .2


# The Bruiser's skin, which is nearly the color of his beard: his face, his chin, his ear and his neck.
SKIN = (
    ((62, 28), (70, 23), (98, 23), (100, 34), (100, 50), (92, 46), (82, 46), (70, 47), (62, 50), (60, 54), (57, 50), (55, 46), (56, 41), (58, 35)),
    ((71, 55), (76, 57), (84, 61), (95, 61), (99, 65), (99, 69), (95, 66), (88, 66), (84, 69), (80, 69), (74, 61)),
    ((82, 55), (98, 55), (98, 62), (84, 62)),
    ((34, 46), (38, 42), (45, 43), (48, 48), (46, 54), (46, 60), (40, 60), (34, 53)),
    ((39, 61), (44, 66), (46, 72), (49, 78), (52, 82), (60, 83), (65, 90), (88, 90), (96, 94), (98, 112), (62, 104), (62, 97), (50, 95), (36, 93),
     (31, 88), (23, 86), (23, 81), (29, 80), (29, 74), (33, 69), (37, 62)),
)


def within(x, y, corners):
    inside = False
    for (ax, ay), (bx, by) in zip(corners, corners[1:] + corners[:1]):
        if (ay > y) != (by > y) and x < ax + (y - ay) * (bx - ax) / (by - ay):
            inside = not inside
    return inside


def bare(x, y):
    return any(within(x + .5, y + .5, corners) for corners in SKIN)


def locks(x, y, h, s, v):
    """The Lookout's hair, where it comes out of his hood."""
    return 34 < x and 18 < y < 80 and (h < 30 or h > 340) and .3 < s < .76 and .1 < v < (.62 if y < 46 else .5) and not (x < 62 and y > 58)


def sash(x, y, h, s, v):
    """The Bruiser's, over one shoulder, but for the stone it is pinned with."""
    return y > 84 and x < 84 and scarf(x, y, h, s, v) and (x - 44) ** 2 + (y - 106) ** 2 > 81 and not bare(x, y)


def helmet(x, y, h, s, v):
    return y < 42 and x < 104 and v > .1 and (s < .5 or y < 23) and not 170 < h < 190 and not bare(x, y)


def whiskers(x, y, h, s, v):
    """The Bruiser's hair and beard."""
    return (h < 32 or h > 345) and s > .55 and v > .1 and y < (86 if x < 40 else 98) and not bare(x, y)


def hat_of(portrait):
    """The tiles of Emeric's hat: its reds and golds, and the ink in and round them."""
    felt = set()
    for y in range(66):
        for x in range(portrait.get_width()):
            h, s, v = hsv(portrait.get_at((x, y)))
            if (h > 325 or h < 6) and s > .6 and v > .2 or y < 36 and 20 < h < 60 and s > .5 and v > .3:
                felt.add((x, y))
    found, line = set(), [(60, 12)]
    while line:
        x, y = line.pop()
        if (x, y) in felt and (x, y) not in found:
            found.add((x, y))
            line += [(x + dx, y + dy) for dx in range(-2, 3) for dy in range(-2, 3)]
    near = lambda x, y: sum((x + dx, y + dy) in found for dx in range(-3, 4) for dy in range(-3, 4))
    ink = {(x, y) for y in range(66) for x in range(portrait.get_width()) if (x, y) not in found
           and hsv(portrait.get_at((x, y)))[2] < .3 and near(x, y) >= 9}
    return found | ink


def ragwort(at=(-4, -5)):
    """The Drover: a gray beard, a slate coat, and a hat that has been rained on."""
    out = redyed("dreg0", (helmet, FELT), (whiskers, ASH), (sash, SCARLET), (cloth, NAVY))
    owner = load(CAST / "emeric.png")
    worn = {}
    for x, y in hat_of(owner):
        worn.setdefault(x, []).append(y)
    for x, rows in worn.items():
        if not 0 <= x + at[0] < 128:
            continue
        for y in range(max(0, min(rows) + at[1])):           # nothing of the helmet over it
            out.set_at((x + at[0], y), (*TEAL, 255))
        felt = [y for y in rows if hsv(owner.get_at((x, y)))[2] >= .3] or rows
        for y in sorted({*rows, *range(min(rows), max(y for y in felt if y < 40 or x < 22 or x > 104) + 1 if min(rows) < 26 else 0)}):
            h, s, v = hsv(owner.get_at((x, y)))
            band = 14 < h < 60 and v > .3
            if y + at[1] >= 0:
                out.set_at((x + at[0], y + at[1]), (*shade(SCARLET if band else FELT, v * (.8 if band else 1.1)), 255))
    return out


# Fenn's goggles: the two glasses, what is between them, and the strap.
GOGGLES = (
    ((70, 8), (74, 1), (78, -1), (86, -1), (92, 6), (95, 13), (99, 12), (100, 19), (92, 18), (90, 20), (75, 20), (70, 15)),
    ((99, 12), (102, 8), (107, 8), (114, 16), (117, 24), (114, 28), (107, 27), (99, 18)),
    ((26, 41), (30, 31), (47, 18), (49, 15), (58, 13), (60, 8), (71, 7), (73, 16), (62, 21), (56, 23), (52, 27), (47, 27), (36, 36), (28, 42)),
)


def tick(at=(-3, 6)):
    """A leather hood, with goggles pushed up on it."""
    out = redyed("dreg1", (cloth, TAN), (scarf, SCARLET), (locks, COAL))
    owner = load(CAST / "fenn.png")
    for y in range(44):
        for x in range(24, 120):
            if any(within(x + .5, y + .5, part) for part in GOGGLES):
                color = owner.get_at((x, y))
                h, s, v = hsv(color)
                if not (195 < h < 250 and s > .5 and v < .6) and not 170 < h < 190:        # not his cap, nor what is behind it
                    out.set_at((x + at[0], y + at[1]), color)
    return out


FACES = {
    "burr": lambda: redyed("dreg1", (cloth, MOSS), (scarf, SCARLET), (locks, GINGER)),
    "tick": tick,
    "midge": lambda: redyed("dreg0", (helmet, SLATE), (whiskers, STRAW), (sash, SLATE), (cloth, WINE)),
    "pim": lambda: redyed("dreg1", (cloth, SLATE), (scarf, STRAW)),
    "ragwort": ragwort,
}
SMALL = {"burr": (50, 18, 66), "tick": (50, 14, 66), "ragwort": (32, 6, 82)}     # those who fight: left, top and side of the face


def main():
    pygame.display.init()
    pygame.display.set_mode((1, 1), pygame.HIDDEN)
    for name, face in FACES.items():
        pygame.image.save(face(), str(CAST / f"{name}.png"))
    pygame.image.save(swapped(load(FIELD / "dreg0.png"), BLOND), str(FIELD / "midge.png"))
    pygame.image.save(swapped(load(FIELD / "dreg1.png"), BLUE), str(FIELD / "pim.png"))
    for name, face in SMALL.items():
        pygame.image.save(small(load(CAST / f"{name}.png"), face)[1], str(CAST / f"{name}-22.png"))


if __name__ == "__main__":
    main()
