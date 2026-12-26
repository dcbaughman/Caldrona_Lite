"""Draw the ore the diggers never got to, for ore_seams.py.

    python prepare_seams.py

    assets/mine/seam-silver.png, seam-gold.png    a seam in the wall, 26 x 26, anchored at its foot
    assets/mine/seam-dug.png                      the hole once it has been worked out, propped and swept
    assets/audio/pick-strike.wav                  a pick going into it
"""
from math import hypot, pi, sin
from pathlib import Path
import random
import sys

import pygame

from prepare_depths import ROCK, RAMPS
from prepare_gates import strike, write

ROOT = Path(__file__).resolve().parent / "assets"
W = H = 26
INK = (16, 12, 24)
ORES = {"silver": ((58, 62, 96), (104, 116, 156), (160, 178, 208), (214, 228, 244), (255, 255, 255)),
        "gold": ((92, 46, 30), (158, 86, 32), (220, 138, 44), (250, 198, 84), (255, 244, 190))}
WOOD = ((44, 28, 26), (78, 50, 34), (118, 78, 44), (156, 108, 60))


# Where the wall has cracked open: a split up it, broken rock either side, and lumps of ore wedged in the gap.
# (centre x, centre y, half width, half height, whether it is ore), back to front.
VEINS = {"silver": ((8, 21, 3.4, 2.6, 0), (17, 9.5, 3, 2.4, 0), (13, 20, 3, 2.4, 0), (9, 12.5, 2.6, 2.2, 0), (18.5, 15, 2.8, 2.6, 0),
                    (15, 11.5, 2.2, 2, 1), (12, 15.5, 3, 2.6, 1), (16, 18.5, 1.8, 1.6, 1), (9.5, 18.5, 1.8, 1.6, 1)),
         "gold": ((9, 9.5, 3, 2.4, 0), (18, 21, 3.4, 2.6, 0), (12.5, 20.5, 3, 2.4, 0), (17, 11.5, 2.6, 2.2, 0), (7.5, 15.5, 2.8, 2.6, 0),
                  (10.5, 12, 2.2, 2, 1), (14, 15.5, 3, 2.6, 1), (9.8, 18, 1.8, 1.6, 1), (17.5, 17.5, 1.8, 1.6, 1))}
CRACKS = {"silver": ((18, 5), (19, 4), (19, 3), (6, 24), (5, 24)), "gold": ((7, 6), (6, 5), (6, 4), (20, 24), (21, 24))}


def seam(kind):
    """Good ore wedged in a split in the wall, about as wide as the one who will dig it out."""
    s = pygame.Surface((W, H), pygame.SRCALPHA)
    ore, rock = ORES[kind], RAMPS[ROCK]
    for x, y in CRACKS[kind]:
        s.set_at((x, y), (*INK, 255))
    for cx, cy, rx, ry, good in VEINS[kind]:
        for y in range(H):
            for x in range(W):
                dx, dy = (x + .5 - cx) / rx, (y + .5 - cy) / ry
                size = max(abs(dx), abs(dy), (abs(dx) + abs(dy)) * .72)                         # squared off, with its corners knocked in
                lit = dx + dy * 1.3
                if size <= 1:
                    face = 0 if lit < -.9 else 1 if lit < -.1 else 2 if lit < .8 else 3
                    s.set_at((x, y), (*((ore[4], ore[3], ore[2], ore[1])[face] if good else (rock[9], rock[7], rock[6], rock[4])[face]), 255))
                elif size <= 1 + 1 / min(rx, ry):
                    s.set_at((x, y), (*INK, 255))
    return s


def dug():
    """A square-cut hollow with a prop across its mouth, and the broken stone swept to one side."""
    s = pygame.Surface((W, H), pygame.SRCALPHA)
    rock = RAMPS[ROCK]
    for y in range(6, 24):
        for x in range(4, 22):
            edge = min(x - 4, 21 - x, y - 6)
            s.set_at((x, y), (*(INK if edge > 1 else rock[1] if edge == 1 else rock[4]), 255))
    for x in range(2, 24):
        for y in range(4, 8):
            s.set_at((x, y), (*(INK if y in (4, 7) or x in (2, 23) else WOOD[3 if y == 5 else 2]), 255))
    for left in (3, 19):
        for y in range(8, 24):
            for x in range(left, left + 4):
                s.set_at((x, y), (*(INK if x in (left, left + 3) or y == 23 else WOOD[2 if x == left + 1 else 1]), 255))
    for cx, cy, r in ((9, 22, 2.2), (12.5, 22.6, 1.8), (10.8, 20.4, 1.6)):
        for y in range(17, 25):
            for x in range(6, 16):
                d = hypot(x + .5 - cx, y + .5 - cy) / r
                if d < 1:
                    s.set_at((x, y), (*rock[max(2, min(8, int(6 - (x - cx) - (y - cy) * 1.4)))], 255))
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
