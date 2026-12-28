"""Draw the old gate at the head of the Drovers' Road, as it stands in the Sunrest fields: assets/drovers/gate/.

    python prepare_drovers_gate.py

    pillar.png                 one of the two stone pillars, the horn chiselled off its face
    leaf-shut.png              the gate across the road, seen along its length, with the chain round it
    leaf-open.png              the same, swung back against the trees
    chain-cut.png              the chain, where it fell
    tracks.png                 cart ruts and three-toed prints, from the gate to the corner of the road

Stone and timber are the town's own (prepare_town_tiles.py), lit from the top left, with no hard outline.
"""
from math import hypot
from pathlib import Path

import pygame

import prepare_town_tiles as T

OUT = Path(__file__).resolve().parent / "assets" / "drovers" / "gate"
# The tops' own stone: the mountain's slate with the warmth of old lichen in it.
STONE = ((40, 40, 48), (58, 58, 66), (80, 80, 86), (104, 103, 106), (130, 128, 126), (158, 154, 146), (186, 180, 166))
SCAR = ((150, 142, 130), (188, 180, 164), (212, 204, 186))
OAK = ((38, 30, 28), (58, 46, 40), (82, 66, 54), (108, 90, 72), (136, 116, 92))
RUST = ((50, 30, 26), (84, 46, 34), (122, 66, 42), (158, 92, 56))
BRIGHT = ((150, 160, 170), (206, 216, 222))
LICHEN = ((112, 122, 78), (150, 156, 96), (184, 180, 118))
SHADE = (12, 18, 10)
noise, ramp, mix = T.noise, T.ramp, T.mix


def stonework(s, x0, y0, x1, y1, seed, tone=3.4, course=5):
    """Dressed blocks, lit on the left, dark on the right."""
    for y in range(y0, y1):
        row = (y - y0) // course
        for x in range(x0, x1):
            shift = (row % 2) * 4 + 1
            joint = (y - y0) % course == course - 1 or (x - x0 + shift) % 8 == 7
            block = (x - x0 + shift) // 8
            t = tone + (noise(block, row, seed) - .5) * 1.1 - (x - x0) / max(1, x1 - x0) * 1.5 - joint * 1.1
            t += ((y - y0) % course == 0) * .5 + (noise(x, y, seed + 1) - .5) * .4
            colour = ramp(STONE, t)
            if noise(x // 2, y // 2, seed + 2) > .84:
                colour = mix(colour, ramp(LICHEN, 1.4 + noise(x, y, seed + 3)), .5)
            s.set_at((x, y), (*colour, 255))


HORN = ("...####..", "..######.", ".###..###", ".##....##", ".##.##.##", "..#..#.##", ".....###.", "...####..", "#####....", "####.....")


def scratched_horn(s, x0, y0, keep=lambda x, y: True):
    """The Order's mark, a curled horn cut into the stone, and the two strokes somebody took a chisel across it with."""
    for y, row in enumerate(HORN):
        for x, dot in enumerate(row):
            if dot == "#" and keep(x0 + x, y0 + y):
                s.set_at((x0 + x, y0 + y), (*STONE[0], 255))
                if (x + 1 >= len(row) or row[x + 1] == ".") and keep(x0 + x + 1, y0 + y):
                    s.set_at((x0 + x + 1, y0 + y), (*STONE[4], 255))              # the light on the far side of the cut
    for shift in (0, 5):
        for k in range(8):
            x, y = x0 - 1 + shift + k * 3 // 4, y0 + 8 - k
            if keep(x, y):
                s.set_at((x, y), (*SCAR[2 - (k in (0, 7))], 255))


def pillar():
    """14 px across, a cap of one slab, and what is left of the horn."""
    s = T.surface(18, 27)
    T.ground_shadow(s, 10, 25, 9, 2)
    stonework(s, 3, 7, 15, 26, 21)
    for y in range(3, 8):                                              # the cap
        for x in range(1, 17):
            if y == 3 and x in (1, 16):
                continue
            s.set_at((x, y), (*ramp(STONE, 5.4 - x * .09 - (y - 3) * .3 - (y == 7) * 2.2 + (noise(x, y, 25) - .5) * .5), 255))
    for y in range(0, 4):                                              # and a round stone on that
        for x in range(5, 13):
            if hypot((x - 8.5) / 3.6, (y - 3) / 3.2) <= 1:
                s.set_at((x, y), (*ramp(STONE, 5.0 - (x - 5) * .35 + (3 - y) * .2), 255))
    scratched_horn(s, 5, 10, lambda x, y: 3 <= x < 15)
    T.soft_outline(s)
    return s


def leaf_shut():
    """Running away from whoever looks at it: the top rail and the near post, with the chain hanging down the near side."""
    s = T.surface(8, 26)
    for y in range(4, 25):
        for x in range(1, 6):
            if x in (1, 5) and y < 20:
                continue
            s.set_at((x, y), (*ramp(OAK, 3.6 - (x - 1) * .5 - (y > 19) * .8 + (noise(x, y // 5, 31) - .5) * .8 - (y % 6 == 5) * .9), 255))
    for n, y in enumerate(range(8, 21)):                                # three turns of it, and the lock
        for x in range(0, 7):
            if (n // 2) % 2 == 0 and (x + n) % 3 != 2:
                s.set_at((x, y), (*ramp(RUST, 2.8 - x * .3), 255))
    for y in range(15, 20):
        for x in range(4, 8):
            s.set_at((x, y), (*ramp(RUST, 3.2 - (x - 4) * .5 - (y - 15) * .3), 255))
    s.set_at((5, 17), (20, 14, 16, 255))
    T.soft_outline(s)
    return s


def leaf_open():
    """Five bars and a brace, face on."""
    s = T.surface(20, 17)
    for y in range(1, 15):
        for x in range(1, 19):
            post = x < 3 or x > 16
            bar = (y - 2) % 3 == 0 and y < 15
            brace = abs((x - 2) * .72 - (14 - y)) < .9
            if post or bar or brace:
                s.set_at((x, y), (*ramp(OAK, 3.4 - (x > 16) * .8 + (y < 3) * .5 - brace * .5 + (noise(x // 4, y, 33) - .5) * .9), 255))
    for x, y in ((17, 6), (18, 7), (18, 8), (17, 9)):
        s.set_at((x, y), (*RUST[2], 255))
    T.soft_outline(s)
    return s


def chain_cut():
    s = T.surface(14, 8)
    links = ((1, 5), (3, 4), (5, 5), (7, 4), (8, 2), (10, 3), (12, 4))
    for n, (x, y) in enumerate(links):
        for dx, dy, tone in ((0, 0, 2.6), (1, 0, 1.6), (0, 1, 1.2)):
            s.set_at((x + dx, y + dy), (*ramp(RUST, tone), 255))
        s.set_at((x + 1, y + 2), (*SHADE, 90))
    for x, y, ink in ((12, 3, BRIGHT[1]), (13, 4, BRIGHT[0]), (0, 5, BRIGHT[1])):
        s.set_at((x, y), (*ink, 255))
    return s


def tracks(wide=7 * 16):
    """Two ruts, and any number of birds in a hurry between and beside them."""
    s = T.surface(wide, 16)
    for x in range(wide):
        fade = min(1, x / 10, (wide - x) / 26)
        for lane in (4, 11):
            y = lane + round(T.sin(x * .13 + lane) * .7)
            for dy, dark in ((0, 120), (1, 80)):
                if noise(x // 2, lane, 41) > .18 and noise(x, lane + dy, 42) < fade + .1:
                    s.set_at((x, y + dy), (*SHADE, round(dark * fade)))
    for n in range(26):                                                  # three toes, and they were going west
        x, y = 5 + round(n * (wide - 16) / 26 + noise(n, 1, 43) * 4), 2 + round(noise(n, 2, 43) * 11)
        deep = round(170 * min(1, (wide - x) / 40))
        for dx, dy in ((0, 0), (-1, -1), (-2, -2), (-1, 0), (-2, 0), (-1, 1), (-2, 2), (1, 0)):
            if 0 <= y + dy < 16 and 0 <= x + dx < wide:
                s.set_at((x + dx, y + dy), (*SHADE, deep if dx > -2 else deep * 2 // 3))
    return s


def main(folder=OUT):
    pygame.display.init()
    pygame.display.set_mode((1, 1), pygame.HIDDEN)
    folder.mkdir(parents=True, exist_ok=True)
    for name, art in (("pillar", pillar()), ("leaf-shut", leaf_shut()), ("leaf-open", leaf_open()), ("chain-cut", chain_cut()), ("tracks", tracks())):
        pygame.image.save(art, str(folder / f"{name}.png"))


if __name__ == "__main__":
    main()
