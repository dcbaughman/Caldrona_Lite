"""Paint the mine and the mountain rising out of the Sunrest map, at field scale."""
from functools import lru_cache
from math import cos, hypot, pi, sin
from random import Random

import pygame as pg

from living_trees import Pines, MOOR_PINE, MIDDLE
from prepare_town_tiles import mix, noise, ramp
from prepare_woods import smooth

HALF, RISE, FOOT = 304, 112, 160
STONE = ((22, 23, 33), (36, 36, 47), (49, 49, 61), (64, 65, 76), (79, 81, 92),
         (99, 100, 109), (123, 122, 125), (150, 146, 143), (183, 175, 157), (213, 202, 173))
MOSS = ((31, 43, 34), (50, 63, 36), (70, 82, 40), (96, 109, 44), (131, 139, 57), (175, 169, 76))


def clamp(value, low=0, high=1):
    return min(high, max(low, value))


def chisel(x, y, cell, seed, tall=1):
    """Headwaters-style rock planes. The two closest faces meet along a dark fissure."""
    y /= tall
    cx, cy = int(x // cell), int(y // cell)
    nearest = second = float("inf")
    for i in range(cx - 1, cx + 2):
        for j in range(cy - 1, cy + 2):
            u = x - (i + .08 + noise(i, j, seed) * .84) * cell
            v = y - (j + .08 + noise(i, j, seed + 1) * .84) * cell
            d = hypot(u, v)
            if d < nearest:
                second, nearest = nearest, d
                n, dx, dy = i * 7919 + j, u, v
            elif d < second:
                second = d
    angle = noise(n, 1, seed + 2) * 2 * pi
    steep = .35 + noise(n, 2, seed + 3) * .65
    nx, ny = cos(angle), sin(angle)
    lit = -(nx * .62 + ny * .78) * steep
    return lit * 1.25 + (dx * nx + dy * ny) / cell * steep * .55, second - nearest, n


def ledge(x, shape, seed):
    """The shelf pinches out between projecting buttresses."""
    for (a, h), (b, k) in zip(shape, shape[1:]):
        if a <= x < b:
            return round(h + (k - h) * (x - a) / (b - a) +
                         (smooth(x, 0, 11, seed) - .5) * 7 + (smooth(x, 0, 4, seed) - .5) * 3)


@lru_cache(maxsize=2048)
def relief(x, y, seed):
    """A folded mass of rock. Both the vertical ribs and the steps catch light."""
    u = x + .19 * y + 8 * smooth(x, y, 18, seed)
    wide = 1 - abs(2 * smooth(u, y * .24, 32, seed + 1) - 1)
    narrow = 1 - abs(2 * smooth(u, y * .44, 14, seed + 2) - 1)
    step = y + 26 * smooth(x, 5, 42, seed) + 7 * smooth(x, 5, 9, seed)
    return 23 * wide ** 1.4 + 6 * narrow + 7 * clamp((step % 51 - 26) / 3) * clamp((smooth(x, 6, 26, seed) - .3) * 3)


def wall(pic, seed, rim, turf):
    """A cliff face under the rolling edge of a strip of broken ground."""
    rng = Random(seed)
    for x in range(pic.get_width()):
        u = x - HALF
        lip = ledge(u, rim, seed)
        depth = max(0, ledge(u, turf, seed + 12))
        fringe = int(smooth(x, 8, 6, seed) * 4 + 2) if depth > 4 else 0
        start = max(0, lip - depth)
        for y in range(max(0, start - 9), {107: 68, 729: 126, 146: FOOT}[seed]):
            down = y - lip
            grain = noise(x, y, seed)
            if y < start:
                c = pic.get_at((x, y))
                pic.set_at((x, y), mix(c, STONE[0], (1 - (start - y) / 9) * .77))
                continue
            if down < fringe:
                level = 1.6 + smooth(x, y, 9, seed) * 2.3 + grain * .72
                level -= clamp((start + 7 - y) / 7) * 2
                if down >= 0:
                    level = 4.4 + grain - down / fringe * 4
                c = mix(ramp(MOSS, level), (45, 76, 56), .34)
                if grain > .98 and down < 0:
                    c = ramp(STONE, level)
                pic.set_at((x, y), c)
                continue
            gx = (relief(x + 1, y, seed) - relief(x - 1, y, seed)) / 2
            gy = (relief(x, y + 1, seed) - relief(x, y - 1, seed)) / 2
            cut, gap, n = chisel(x + 4 * smooth(x, y, 11, seed), y, 15, seed, 1.67)
            chip = chisel(x, y, 6, 92, 1.2)[0]
            level = 4.1 + 1.8 * clamp(gx, -1, 1) + 1.45 * clamp(gy, -1.4, 1)
            level += cut * 1.36 + chip * .62 + grain * .37
            level -= (1.7 if gap < .85 and noise(n, 2, seed) > .37 else 0)
            level -= 2.2 * clamp((y - 140) / 19)
            if fringe:
                level -= 2.5 * clamp(1 - (down - fringe) / 6)
            c = ramp(STONE, level)
            moss = smooth(x, y * .5, 10, 14) + chip * .09
            if (gy > .72 and moss > .49) or moss > .78:
                c = mix(c, ramp(MOSS, level * .65), .74)
            if seed == 729:
                c = mix(c, (67, 84, 105), .15)
            if seed == 107:
                c = mix(c, (97, 120, 151), .19)
            pic.set_at((x, y), c)
        if not fringe:
            continue
        if rng.random() < .52:
            pg.draw.line(pic, rng.choice(MOSS[3:]), (x, lip + 1), (x + 1, lip - rng.randrange(3)))
        if rng.random() < .18:
            length = rng.randrange(7, 33)
            for dy in range(length):
                v = lip + dy
                at = x + round(4 * smooth(x, v, 9, seed)), v
                pic.set_at(at, ramp(MOSS, 3.1 - dy / length * 2 + rng.random()))
                if rng.random() < .63:
                    pic.set_at((at[0] - 1, v), rng.choice(MOSS[1:4]))


def root(pic, x, y, size):
    """Contact shadow, roots, and broken stones in the turf under a tree."""
    rng = Random(x + 13 * y)
    for v in range(-6, 6):
        for u in range(-size, size + 7):
            shade = clamp(1 - hypot((u - 3) / size, v / 5))
            at = x + u, y + v
            if shade and 0 <= at[1] < FOOT:
                pic.set_at(at, mix(pic.get_at(at), (13, 21, 22), shade * .93))
    for i in range(12):
        u, v = x + rng.randint(-size, size), y + rng.randrange(-3, 5)
        if i % 3:
            pg.draw.line(pic, rng.choice(MOSS[:4]), (u, v), (u + 1, v - 2))
        else:
            pg.draw.ellipse(pic, STONE[1], (u, v, 5, 3))
            pg.draw.ellipse(pic, STONE[4], (u, v, 4, 2))
            pic.set_at((u + 1, v), STONE[6])


def pines(pic, stands):
    pool = Pines(MOOR_PINE)
    for offset, y, height, hue in stands:
        x, seed = HALF + offset, abs(offset) % 17
        crown = pg.Surface((64, 60), pg.SRCALPHA)
        crown.blit(pool.foot(3, seed), (16, 38))
        for skirt, bank in pool.pine(3, hue, seed):
            needles = pool.grow(skirt, bank, hue, 1, 1)
            crown.blit(needles, (16 + skirt.left + round(5 * skirt.high ** 2), 6 + skirt.up))
        tree = pg.transform.scale(crown, (height, height))
        pic.blit(tree, (x - height // 2, y - round(.88 * height)))


@lru_cache(maxsize=1)
def paint():
    pic = pg.Surface((HALF * 2, FOOT))
    wall(pic, 107, [(-305, -5), (305, -5)], [(-305, 0), (305, 0)])
    wall(pic, 729,
         [(-305, 42), (-156, 52), (-117, 62), (-87, 53), (-48, 40), (-32, 26),
          (24, 53), (37, 66), (78, 79), (124, 57), (155, 36), (305, 43)],
         [(-305, 10), (-150, 17), (-101, 22), (-60, 0), (-16, -14), (25, 2),
          (44, 14), (69, 22), (95, 8), (131, -6), (305, 15)])
    for x, y in [(-143, 46), (-109, 53), (-91, 47), (58, 64), (82, 68)]:
        root(pic, x + HALF, y, 9)
    pines(pic, [(-143, 48, 45, 'fir'), (-109, 56, 38, 'deep'), (-91, 50, 26, 'fir'),
                (58, 66, 38, 'fir'), (82, 70, 53, 'deep')])
    wall(pic, 146,
         [(-305, 99), (-150, 93), (-132, 112), (-95, 120), (-59, 112), (-45, 98),
          (-4, 95), (19, 105), (44, 106), (71, 97), (101, 119), (156, 96), (305, 101)],
         [(-305, 11), (-142, 17), (-85, 24), (-44, 4), (-9, -10), (22, -5),
          (49, 2), (95, 7), (117, 21), (143, 14), (305, 8)])
    entrance(pic)
    scree(pic)
    moss_line(pic)
    stands = [(-126, 108, 4, 'deep'), (-102, 111, 3, 'moss'), (-78, 108, 3, 'fir'),
              (112, 110, 4, 'fir'), (139, 102, 3, 'deep'),
              (-155, 156, 4, 'fir'), (-59, 155, 5, 'deep'), (-38, 157, 3, 'fir'),
              (78, 155, 3, 'deep'), (135, 154, 5, 'deep')]
    trees = sorted((y - RISE, x - int(MIDDLE), tiers, hue, abs(x) % 13) for x, y, tiers, hue in stands)
    for x, y, tiers, _ in stands:
        root(pic, HALF + x, y - 2, tiers * 3)
    bare = pic.copy()
    pool = Pines()
    for foot, left, tiers, hue, seed in trees:
        x, y = HALF + left, RISE + foot
        pic.blit(pool.foot(tiers, seed), (x, y - 16))
        for skirt, bank in pool.pine(tiers, hue, seed):
            pic.blit(pool.grow(skirt, bank, hue, 0, 1), (x + skirt.left, y - tiers * 16 + skirt.up))
    return pic, bare, trees


def scree(pic):
    rng = Random(83)
    for _ in range(142):
        x = rng.randrange(pic.get_width())
        if abs(x - HALF) < 21:
            continue
        width = rng.randrange(2, 7) if rng.random() < .6 else rng.randrange(6, 13)
        height = rng.randrange(width // 2, width + 1)
        base = FOOT - rng.randrange(7)
        seam = rng.uniform(-.75, .65)
        for v in range(-height, 1):
            for u in range(-width, width):
                if hypot(u / width, v / height) + .09 * noise(u, v) > 1:
                    continue
                tone = 2.4 - 2 * u / width - 2 * v / height + noise(u, v) * .9
                if u > v * seam:
                    tone -= 1.6
                if v < -.65 * height + .2 * u * seam:
                    tone += 1.3
                pic.set_at((x + u, base + v), ramp(STONE, tone))


def moss_line(pic):
    """Uneven mats of moss growing into the cracks along the scree line."""
    rng = Random(643)
    for x in range(HALF - 208, HALF + 208):
        if abs(x - HALF) < 18:
            continue
        height = round(2 + 8 * smooth(x, 4, 15, 81) + rng.uniform(-2, 2))
        for v in range(height):
            shade = height - v + rng.random()
            if shade < 2 and rng.random() < .45:
                continue
            k = 2.7 - 2.8 * v / height + .89 * rng.random() + .84 * smooth(x, 6, 9, 89)
            pic.set_at((x, FOOT - height + v), ramp(MOSS, k))
    for dx in [-131, -122, -78, -58, -42, -25, 26, 39, 64, 83, 102, 121, 139]:
        x = HALF + dx
        for i in range(4):
            u = x + rng.randint(-6, 6)
            y = FOOT - rng.randint(0, 3)
            w = rng.randint(4, 10)
            pg.draw.ellipse(pic, STONE[0], (u - 1, y - 2, w + 2, 4))
            pg.draw.ellipse(pic, STONE[3], (u, y - w // 2, w, w // 2 + 1))
            pg.draw.ellipse(pic, STONE[5], (u, y - w // 2, w - 2, 3))
            pg.draw.line(pic, STONE[7], (u + 1, y - w // 2), (u + w // 2, y - w // 2))


def settle(cover, pic, cx):
    """Join the outlying cliffs and feather gravel onto the walkable track."""
    for u in range(-HALF, HALF):
        for y in range(FOOT - RISE):
            at = cx + u, y
            blend = clamp((HALF - abs(u) - 6 * smooth(u, y, 7, 9)) / 28)
            cover.set_at(at, mix(cover.get_at(at), pic.get_at((u + HALF, RISE + y)), blend))
    rng = Random(191)
    for v in range(32):
        for u in range(-144, 144):
            d = hypot(u * .64, v)
            reach = 4 + 11 * smooth(u, 18, 16, 13) + 3 * smooth(u, 6, 5, 14)
            shade = max(clamp(1.35 - v / reach), clamp(1 - d / 32))
            at = cx + u, FOOT - RISE + v
            if shade:
                gravel = smooth(u, v, 4, 49) + rng.random() * .35
                tone = .3 + gravel * 4 - shade * 3
                colour = mix(ramp(STONE, tone), (149, 112, 72), .28 if d < 26 else 0)
                cover.set_at(at, (*colour, int(125 * shade)))
            if rng.random() < .068 * shade and v > 0:
                pg.draw.line(cover, (*STONE[1], 120), at, (at[0] + 2, at[1]))
                cover.set_at((at[0], at[1] - 1), (*STONE[8], 125))


    for u in (-130, -93, -59, -39, -26, 30, 49, 81, 98, 132):
        for i in range(4):
            x, y = cx + u + rng.randint(-6, 5), FOOT - RISE + rng.randint(1, 7)
            w = rng.randint(3, 8)
            pg.draw.ellipse(cover, (9, 13, 13, 126), (x, y, w + 1, 3))
            pg.draw.ellipse(cover, (*STONE[4], 126), (x, y - 1, w, 3))
            pg.draw.line(cover, (*STONE[8], 126), (x, y), (x + w // 2, y))


def entrance(pic):
    """The timber sets get narrower and cooler inside the excavation."""
    cx = HALF
    for y in range(114, FOOT):
        for x in range(cx - 36, cx + 36):
            d = hypot((x - cx) * 1.38, max(0, 147 - y)) + 7 * (smooth(x, y, 6, 6) - .5)
            if d < 42:
                c = pic.get_at((x, y))
                shade = clamp((42 - d) / 14)
                inside = mix((11, 10, 18), (80, 64, 56), clamp((y - 151) / 9))
                if d > 26:
                    inside = ramp(STONE, 1 + (d - 26) * .44 + chisel(x, y, 8, 10)[0] - (x < cx))
                pic.set_at((x, y), mix(c, inside, shade))
    wood = ((32, 20, 23), (57, 35, 28), (93, 57, 36), (133, 82, 44), (181, 121, 62), (211, 159, 88))
    line = pg.draw.line
    for side in (-1, 1):
        for i, c in enumerate(STONE[:2]):
            line(pic, c, (cx + side * (8 + i), 142), (cx + side * (8 + i), 154))
            line(pic, c, (cx, 141 + i), (cx + side * 9, 141 + i))
        x = cx + 14 * side
        for i, shade in enumerate((0, 4, 3, 2, 0)):
            line(pic, wood[shade], (x - 2 + i, 134), (x - 2 + i, 159))
            line(pic, wood[shade], (x - 2 + i, 145), (x - side * 9 - 2 + i, 136))
        for y in (144, 154):
            pg.draw.rect(pic, STONE[0], (x - 2, y, 5, 3))
            line(pic, STONE[4], (x - 2, y), (x + 1, y))
            pic.set_at((x - 1, y + 1), STONE[7])
    for i, shade in enumerate((0, 4, 3, 2, 1, 0)):
        line(pic, wood[shade], (cx - 19, 131 + i), (cx + 19, 131 + i))
    for side in (-1, 1):
        for dx in (8, 15):
            bolt = cx + dx * side
            pg.draw.rect(pic, STONE[0], (bolt - 1, 132, 3, 4))
            pic.set_at((bolt, 133), STONE[6])
        x = cx + 19 * side
        pg.draw.rect(pic, STONE[0], (x - 2, 137, 5, 8))
        pg.draw.rect(pic, (246, 149, 52), (x - 1, 139, 3, 4))
        line(pic, (255, 248, 165), (x, 139), (x, 141))
        for u in range(-13, 14):
            for v in range(-13, 14):
                at = x + u, 141 + v
                glow = clamp(1 - hypot(u, v) / 13) ** 2
                col = pic.get_at(at)
                pic.set_at(at, tuple(min(255, round(a + glow * b)) for a, b in zip(col, (149, 74, 13))))
