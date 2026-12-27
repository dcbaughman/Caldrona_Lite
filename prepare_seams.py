"""Draw the ore the diggers never got to, for ore_seams.py.

    python prepare_seams.py

    assets/mine/seam-silver.png, seam-gold.png    a seam in the wall, 26 x 26, anchored at its foot
    assets/mine/seam-dug.png                      the hole once it has been worked out, propped and swept
    assets/audio/pick-strike.wav                  a pick going into it
"""
from math import hypot
from pathlib import Path
import random
import sys

import pygame

import cave_paint as P
from prepare_depths import FACE, ROCK, RAMPS, bayer, ihash
from prepare_gates import strike, write

ROOT = Path(__file__).resolve().parent / "assets"
W = H = 26
# Dark to light. The darkest is the rock's own violet, so the ore comes up out of the wall and is not set on it.
ORES = {"silver": ((38, 35, 68), (62, 64, 104), (98, 108, 148), (134, 150, 186), (172, 188, 216), (214, 226, 242)),
        "gold": ((46, 30, 56), (92, 52, 56), (146, 86, 54), (186, 122, 62), (222, 166, 88), (246, 214, 150))}
# The split runs up the wall through these spots (x, y, half its width there), and what is in and round it, back to front:
# (centre x, centre y, half width, half height, whether it is ore). The rest is the wall's own rock, broken loose.
SPLITS = {"silver": ((5.5, 24, .5), (8.5, 20.5, 2.2), (12, 16, 2.8), (15.5, 11, 2.2), (18, 7, .9), (18.4, 5, .4)),
          "gold": ((20.5, 24, .5), (17.5, 20.5, 2.2), (14, 16, 2.8), (10.5, 11, 2.2), (8, 7, .9), (7.6, 5, .4))}
LUMPS = {"silver": ((8, 15, 2.8, 2.6, 0), (18.4, 15.6, 2.8, 2.7, 0), (13.8, 21.4, 2.9, 2.2, 0), (12.6, 8.6, 2.2, 2, 0), (19.2, 10, 1.7, 1.6, 0),
                    (9, 20.6, 2, 1.8, 1), (16.4, 9.8, 1.8, 2, 1), (14.8, 13.6, 2.4, 2.1, 1), (11.4, 17, 2.7, 2.4, 1), (15.3, 17.6, 1.4, 1.3, 1)),
         "gold": ((18.4, 14.8, 2.8, 2.6, 0), (7.6, 15.8, 2.8, 2.7, 0), (12.2, 21.5, 2.9, 2.2, 0), (13.6, 8.6, 2.2, 2, 0), (6.9, 10, 1.7, 1.6, 0),
                  (17, 20.6, 2, 1.8, 1), (9.8, 9.8, 1.8, 2, 1), (11.4, 13.6, 2.4, 2.1, 1), (14.8, 17, 2.7, 2.4, 1), (10.9, 17.8, 1.4, 1.3, 1))}


def seam(kind):
    """Good ore wedged in a split in the wall, about as wide as the one who will dig it out. What it is set in is the
    wall's own rock and the wall's own shade, thinning out into it, so there is no line where one stops and the other starts."""
    s = pygame.Surface((W, H), pygame.SRCALPHA)
    ore, rock, line = ORES[kind], RAMPS[ROCK], SPLITS[kind]
    walk = [(ax + (bx - ax) * k / 12, ay + (by - ay) * k / 12, ar + (br - ar) * k / 12)
            for (ax, ay, ar), (bx, by, br) in zip(line, line[1:]) for k in range(12)]
    for y in range(1, H - 1):                                       # the split, and the shade in it
        for x in range(1, W - 1):
            deep = max(r - hypot(x + .5 - cx, y + .5 - cy) for cx, cy, r in walk) + (ihash(x, y, 351) - .5) * .8
            if deep > -1.6:
                s.set_at((x, y), (*rock[2], round(196 * min(1, (deep + 1.6) / 1.9))))
    for cx, cy, rx, ry, good in LUMPS[kind]:
        for y in range(H):
            for x in range(W):
                dx, dy = (x + .5 - cx) / rx, (y + .5 - cy) / ry
                size = max(abs(dx), abs(dy), (abs(dx) + abs(dy)) * .7)                          # squared off, with its corners knocked in
                if size > 1:
                    continue
                lit = dx + dy * 1.25
                if good:
                    face = 5 if lit < -1.35 else 4 if lit < -.65 else 3 if lit < .35 else 2 if lit < 1.1 else 1
                    s.set_at((x, y), (*ore[face], 255))
                else:
                    face = 7 if lit < -1.1 else 6 if lit < -.2 else 5 if lit < .7 else 4
                    fade = 1 if abs(x + .5 - 13) < 6.5 else .6        # the outermost of it is hardly loose at all
                    s.set_at((x, y), (*(P.mix(s.get_at((x, y)), rock[face], fade) if s.get_at((x, y))[3] == 255 else rock[face]), round(255 * fade)))
    return s


def dug():
    """The hollow it came out of, with a prop let in across its mouth, and the broken stone swept to one side."""
    s = pygame.Surface((W, H), pygame.SRCALPHA)
    rock, face = RAMPS[ROCK], RAMPS[FACE]
    for y in range(5, 25):
        for x in range(3, 23):
            r = hypot((x + .5 - 13) / 8.6, max(0, 14 - y - .5) / 9) + (ihash(x // 2, y // 2, 361) - .5) * .12
            if r < 1:                                              # black goes no further than the back of it
                back = min(1, (1 - r) * 2.4)
                value = 3.6 - back * 2.2 + max(0, y - 18) * .32 + (bayer(x, y) - .5) * .7
                s.set_at((x, y), (*(rock if y > 19 else face)[max(1, min(5, round(value)))], 255))
            elif r < 1.16:
                s.set_at((x, y), (*face[7 if x + y < 22 else 4], round(255 * (1.16 - r) / .16 * .8)))

    def timber(x, y, value, seed):
        ramp = (P.TIMBER, P.RUSSET, P.WORN)[int(ihash((x + y) // 6, seed, 362) * 3)]
        s.set_at((x, y), (*ramp[max(0, min(6, round(value)))], 255))

    for left in (5, 18):
        for y in range(9, 25):
            for n in range(3):
                timber(left + n, y, 4.0 - n * 1.1 - max(0, y - 21) * .4, left)
    for x in range(3, 23):
        for n in range(3):
            timber(x, 6 + n, 4.6 - n * 1.2 - (x == 22) * .8, 7)
        if 5 < x < 21:
            s.set_at((x, 9), P.mix(s.get_at((x, 9)), P.DUSK, .5))
    for cx, cy, r in ((9.6, 23, 2), (12.6, 23.6, 1.6), (11, 21.4, 1.5)):
        for y in range(18, 26):
            for x in range(7, 16):
                if hypot((x + .5 - cx) / 1.2, y + .5 - cy) < r:
                    s.set_at((x, y), (*rock[max(3, min(8, round(6 - (x - cx) * .8 - (y - cy) * 1.3)))], 255))
    return s


def main(root=ROOT):
    pygame.init()
    root = Path(root)
    (root / "mine").mkdir(parents=True, exist_ok=True)
    for name, picture in (("silver", seam("silver")), ("gold", seam("gold")), ("dug", dug())):
        pygame.image.save(picture, str(root / "mine" / f"seam-{name}.png"))
    rng = random.Random(3)
    (root / "audio").mkdir(parents=True, exist_ok=True)
    write(root / "audio" / "pick-strike.wav", .4, lambda t: strike(t - .004, ((1870, .42), (2960, .26), (4410, .14)), 26)
          + strike(t - .004, ((164, .5), (301, .24)), 30) + rng.uniform(-1, 1) * .3 * max(0, 1 - t * 14))


if __name__ == "__main__":
    main(*sys.argv[1:])
