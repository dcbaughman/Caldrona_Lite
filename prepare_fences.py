"""The watch's fence round the quarry's shelter, and its gate: posts and rails out of the same wood as the Roost Posts.

    python prepare_fences.py        writes assets/grassland/fence-*.png

    fence-west.png, fence-east.png    the front of it, either side of the gate. Their foot is the bottom of the row
    fence-side.png                     the run up to the cliffs at each end, seen along its length
    fence-gate.png                     the gate, shut
    fence-gate-open.png                and swung right back, flat against the fence west of it

front() also makes the panel across the old trail east (prepare_woods.py). Everything is in map pixels: a person is
about 10 wide and 16 tall, so the top rail comes to their chest. Lit from the top left, like the rest of the fields.
"""
from math import pi, sin
from pathlib import Path

import pygame

import prepare_town_tiles as T
from grassland import FENCE, GATE
from prepare_town_tiles import IRON, MOSS, SHADE, TUFT, WOOD, noise, put, ramp

OUT = Path(__file__).resolve().parent / "assets" / "grassland"
TILE = 16
HIGH = 22                               # a front picture, down to the bottom of its row
FOOT = 19                               # where the posts go into the ground in it
RAILS = (7, 14)                         # the top of each rail, over the same ground
RIM = (44, 31, 25)                      # what its edges fall to: dark wood, not ink
WATCH = ((116, 38, 34), (168, 54, 42))  # a band of the watch's red round each post of the gate
BAY = 20                                # about this far from one post to the next
WEST, EAST = min(x for x, _ in FENCE), max(x for x, _ in FENCE)
SIDE_TOP = 40                           # map px: the rails run into the foot of the cliff there


def rail(s, x0, x1, y, seed, sag=0.0, tone=0.0):
    """A split rail, three across, with its grain along it."""
    for x in range(x0, x1):
        drop = round(sag * sin(pi * (x - x0) / max(1, x1 - x0)))
        for k, light in enumerate((4.7, 3.4, 2.0)):
            grain = (noise(x // 5, y + k, seed) - .5) * .9 - (noise(x, y + k, seed + 1) > .93) * .9
            put(s, x, y + drop + k, ramp(WOOD, light + tone + grain))


def post(s, x, foot, tall, seed, wide=4, band=False):
    """A post, sawn off square: its end in the light, its foot in the grass."""
    lights = (4.4, 3.8, 2.9, 1.7) if wide == 4 else (4.4, 4.0, 3.4, 2.6, 1.6)
    for y in range(foot - tall, foot + 1):
        for k in range(wide):
            if y == foot - tall and k in (0, wide - 1):
                continue
            tone = 5.2 - k * .35 if y <= foot - tall + 1 else lights[k] + (noise(x + k, y // 4, seed) - .5) * .8
            put(s, x + k, y, ramp(WOOD, tone - (y > foot - 2) * .9))
    if band:
        for k in range(wide):
            for y in (foot - tall + 4, foot - tall + 5):
                put(s, x + k, y, WATCH[1 if k < wide - 2 else 0])
    if noise(seed, 1, 61) > .45:                                    # moss on the shaded foot of it
        put(s, x + wide - 2, foot - 2, MOSS[1])
        put(s, x + wide - 1, foot - 3, MOSS[0])


def shaded(picture):
    """Its shade on the grass, a little down and to the right, under everything else."""
    out = T.surface(*picture.get_size())
    w, h = picture.get_size()
    for y in range(h):
        for x in range(w):
            if y in (FOOT, FOOT + 1) and x > 1 and picture.get_at((x - 2, FOOT - 1 if y == FOOT else FOOT))[3]:
                out.set_at((x, y), SHADE)
            elif y == FOOT + 1 and any(picture.get_at((x, k))[3] for k in (RAILS[1], RAILS[1] + 1)):
                if noise(x // 2, 3, 62) > .3:
                    out.set_at((x, y), (*SHADE[:3], SHADE[3] * 2 // 3))
    out.blit(picture, (0, 0))
    return out


def grass(s, x, foot, seed):
    """A few blades grown up against a post, where nobody can get at them."""
    for k in range(-2, 7):
        if noise(x + k, seed, 63) > .5:
            tall = 1 + int(noise(x + k, seed, 64) * 2.6)
            for n in range(tall):
                put(s, x + k, foot + 1 - n, TUFT[min(2, n + (noise(k, seed, 65) > .6))])


def front(wide, posts, x0=0, x1=None, tall=13, gate=(), mended=(), seed=1, bare=False):
    """A run of it facing the party: posts at those columns, and two rails from x0 to x1 behind them. gate: which of the
    posts the gate hangs between. mended: bays where the top rail is a new one, paler than the rest, tied on. bare: with
    no grass and no shade, for whoever is standing it somewhere else."""
    s = T.surface(wide, HIGH)
    x1 = wide if x1 is None else x1
    ends = [x0, *(x + 2 for x in posts if x0 < x + 2 < x1), x1]
    for bay, (a, b) in enumerate(zip(ends, ends[1:])):
        for n, y in enumerate(RAILS):
            new = n == 0 and bay in mended
            slip = round((noise(bay, n, seed + 7) - .5) * 1.4)      # no two were set quite level
            rail(s, a, b, y + slip * (b - a > 8), seed * 10 + bay * 3 + n, sag=.6 * (b - a > 14), tone=.9 if new else 0)
    for i, x in enumerate(posts):
        big = i in gate
        post(s, x, FOOT, tall + 4 * big + round(noise(x, seed, 66)), seed * 20 + i, 5 if big else 4, big)
        for y in RAILS:                                             # a peg through each rail
            put(s, x + 1, y + 1, WOOD[1])
        if i and i - 1 in mended or i in mended:                    # twine, where the new one was put on
            for k in range(4):
                put(s, x + k, RAILS[0], T.TWINE[3 - k // 2])
                put(s, x + k, RAILS[0] + 2, T.TWINE[2 - k // 2])
    T.soft_outline(s, RIM, .5)
    if bare:
        return s
    for i, x in enumerate(posts):
        grass(s, x, FOOT, seed + i)
    return shaded(s)


def side(tall):
    """The run up to the cliff, from its near end looking along it: the top rail end to end, and the posts under it."""
    s = T.surface(TILE, tall)
    for y in range(tall - 13):
        joint = (tall - y) % BAY == 11
        for k, light in enumerate((4.6, 3.6, 2.1)):
            put(s, 6 + k, y, ramp(WOOD, light - joint * 1.4 + (noise(k, y // 5, 71) - .5) * .9))
    for i, foot in enumerate(range(tall - 3 - BAY, 14, -BAY)):
        for k in range(5):                                          # its sawn end, and its shoulders either side of the rail
            for y in range(foot - 14, foot - 5):
                cap = y < foot - 11
                if not cap and 0 < k < 4 and y > foot - 10:
                    continue
                light = (5.2, 5.0, 4.8, 4.4, 3.7) if cap else (3.7, 3.0, 2.6, 2.2, 1.4)
                put(s, 5 + k, y, ramp(WOOD, light[k] - (y == foot - 6) * .8 + (noise(k, y // 4, 80 + i) - .5) * .6))
    T.soft_outline(s, RIM, .5)
    out = T.surface(TILE, tall)
    for y in range(4, tall - 2):
        for x in range(3, TILE):
            if s.get_at((x - 2, y))[3] and x > 8:
                out.set_at((x, y), SHADE)
    out.blit(s, (0, 0))
    for i, foot in enumerate(range(tall - 3 - BAY, 14, -BAY)):
        grass(out, 6, foot - 5, 40 + i)
    return out


def leaf(seed=5):
    """The gate itself, 14 across: a frame, a brace from the latch down to the hinge, and iron on both."""
    s = T.surface(TILE, HIGH)
    for n, y in enumerate((6, 14)):
        rail(s, 1, 15, y, seed + n, tone=.35)
    for i in range(12):
        y = 14 - round(i * 6 / 11)
        put(s, 2 + i, y, WOOD[4])
        put(s, 2 + i, y + 1, WOOD[1])
    for x in (1, 13):
        for y in range(5, 18):
            put(s, x, y, ramp(WOOD, 4.6 if y > 5 else 5.2))
            put(s, x + 1, y, ramp(WOOD, 2.6 if y > 5 else 4.4))
    for y in (7, 15):                                               # its straps
        for x in range(1, 6):
            put(s, x, y, IRON[2 if x < 4 else 1])
    for y in (10, 11, 12):
        put(s, 13, y, IRON[3 if y == 10 else 1])
    T.soft_outline(s, RIM, .5)
    return s


def pictures():
    x0, x1 = WEST * TILE, (EAST + 1) * TILE
    left, right = GATE[0] * TILE - x0, x1 - (GATE[0] + 1) * TILE
    bays = round((left - 12) / BAY)
    west = [6, *(round(6 + (left - 11) * n / bays) + (n % 2) for n in range(1, bays)), left - 5]
    bays = round((right - 14) / BAY)
    east = [0, *(round((right - 10) * n / bays) - (n % 2) for n in range(1, bays)), right - 10]
    shut = leaf()
    back = T.surface(TILE, HIGH)                                    # swung round to face the other way
    back.blit(pygame.transform.flip(shut, True, False), (0, 1))
    return {"west": front(left, west, 8, left, gate=(len(west) - 1,), mended=(2,), seed=3),
            "east": front(right, east, 0, right - 8, gate=(0,), mended=(4,), seed=4),
            "side": side((GATE[1] + 1) * TILE - SIDE_TOP - 1), "gate": shaded(shut), "gate-open": back}


def main():
    pygame.display.init()
    pygame.display.set_mode((1, 1), pygame.HIDDEN)
    for name, picture in pictures().items():
        pygame.image.save(picture, str(OUT / f"fence-{name}.png"))


if __name__ == "__main__":
    main()
