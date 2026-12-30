"""The Roost's yard in Windehus: a stone wall no Ramoa is getting over, a timber gate, and what they eat and drink.

prepare_town_tiles.py packs these with the town's other tiles; there is nothing to run here.

    yard-wall-l, yard-wall-r    each side of the yard in one piece, two tiles wide and eight tall: the side wall, seen from
                                above, from the terrace down to the front, and the front wall as far as the gate
    yard-gate-<0..3>            the two leaves of the gate, shut, and swinging in till they stand along the way through
    yard-hay, yard-butt         two bales and a rain butt, in the corners behind the front wall where nobody could be seen

Everything is in map pixels: a person is 16 tall and the wall 27, so the birds have to look up at it.
"""
from math import cos, radians, sin

import prepare_town_tiles as T
from prepare_town_tiles import FLAG, IRON, MOSS, SHADE, STRAW, TUFT, WOOD, noise, put, ramp

TALL = 128                              # a side of the yard: rows 26 to 33, from the face of the terrace wall
FOOT = 125                              # the bottom of the front wall in it
HIGH, DEEP = 27, 4                      # how high the wall stands, and how much of its top shows
TERRACE = 32                            # the ground at the foot of the terrace wall
SIDE = (3, 13)                          # the side wall's columns
PIER, RISE = 11, 5                      # either side of the gate: across, and how far it stands over the wall
RIM = (30, 27, 26)
SWING = (0, 32, 62, 90)                 # degrees
LEAF = 22                               # the gate's height
GATE_SIZE = (32, 44)


def coping(s, x0, x1, y, seed):
    """Flat stones along the top of a wall facing us: the top of them in the light, their edge, and the dark under it."""
    ends = [x0]
    while ends[-1] < x1:
        ends.append(min(x1, ends[-1] + 8 + int(noise(len(ends), seed, 201) * 4)))
    if len(ends) > 2 and ends[-1] - ends[-2] < 5:
        ends.pop(-2)
    for n, (a, b) in enumerate(zip(ends, ends[1:])):
        own = (noise(n, seed, 202) - .5) * .7
        for x in range(a, b):
            joint = x == b - 1 and b < x1
            for k in range(DEEP + 2):
                tone = 5.3 if k == 0 else 4.7 if k < DEEP else 3.5 if k == DEEP else 2.4
                put(s, x, y + k, ramp(FLAG, tone + own - joint * 1.8 + (noise(x, y + k, 203) - .5) * .7))
            put(s, x, y + DEEP + 2, ramp(FLAG, .4))


def face(s, x0, x1, y0, y1, seed):
    """Squared stones in courses, each lit along its top and its left edge, darker and damper toward the ground."""
    y, course = y0, 0
    while y < y1:
        tall = min(y1 - y, 5 + (course % 3 == 1))
        if y1 - y - tall < 3:
            tall = y1 - y
        x, n = x0 - int(noise(course, seed, 204) * 6), 0
        while x < x1:
            wide = 7 + int(noise(n, course + seed * 9, 205) * 5)
            own = 2.6 + (noise(n, course, 206 + seed) - .5) * 1.3
            for yy in range(y, y + tall):
                for xx in range(max(x0, x), min(x1, x + wide)):
                    seam = xx == x + wide - 1 or yy == y + tall - 1
                    tone = .8 if seam else own + (yy == y) * .9 + (xx == x) * .5 + (noise(xx // 2, yy, 207) - .5) * .5
                    put(s, xx, yy, ramp(FLAG, tone - max(0, 4 - (y1 - yy)) * .28))
            x, n = x + wide, n + 1
        y, course = y + tall, course + 1
    for x in range(x0, x1):                                         # moss in the low joints, and grass along its foot
        if noise(x // 2, seed, 208) > .62:
            put(s, x, y1 - 1 - int(noise(x, seed, 209) * 3), MOSS[int(noise(x, seed, 210) * 1.9)])


def pier(s, x0, x1, foot, tall, seed):
    """A gate pier: squarer stones than the wall's, a step taller, under a cap of its own."""
    top = foot - tall
    face(s, x0 + 1, x1 - 1, top + 6, foot + 1, seed)
    for y in range(top + 6, foot + 1):
        put(s, x1 - 2, y, ramp(FLAG, 1.0))
    for y in range(top, top + 7):
        k = y - top
        for x in range(x0 + (k == 0), x1 - (k == 0)):
            light = 5.4 if k == 0 else 4.9 if k < 4 else 3.4 if k == 4 else 2.2 if k == 5 else .4
            put(s, x, y, ramp(FLAG, light - (x == x1 - 1) * 1.3 + (noise(x, y, 211 + seed) - .5) * .6))


def side_top(s):
    """The side wall from above: its coping stones end to end across it, lit along their west edge."""
    x0, x1 = SIDE
    y, end, n = TERRACE - HIGH, FOOT - HIGH, 0
    while y < end:
        long = min(end - y, 9 + int(noise(n, 5, 212) * 4))
        own = (noise(n, 6, 213) - .5) * .8
        for yy in range(y, y + long):
            joint = yy == y + long - 1
            for x in range(x0, x1):
                edge = 5.2 if x == x0 else 4.5 if x < x1 - 4 else 3.9 if x < x1 - 2 else 2.6 if x == x1 - 2 else 1.5
                put(s, x, yy, ramp(FLAG, edge + own + (yy == y) * .4 - joint * 1.9 + (noise(x, yy // 2, 214) - .5) * .7))
            if noise(yy // 2, 7, 215) > .74:
                put(s, x0 + 1 + int(noise(yy, 8, 215) * 3), yy, MOSS[1 + (yy % 3 == 0)])
        y, n = y + long, n + 1


def wall(end):
    s = T.surface(32, TALL)
    side_top(s)
    top = FOOT - HIGH
    coping(s, 1, 32 - PIER + 1, top - DEEP, 3)
    face(s, 2, 32 - PIER + 1, top + 3, FOOT + 1, 4)
    pier(s, 32 - PIER, 32, FOOT, HIGH + RISE, 6)
    if end == "r":                                                  # the same stones, but the light still comes from the left
        s = turned(s)
    T.soft_outline(s, RIM, .5)
    x0, x1 = SIDE if end == "l" else (32 - SIDE[1], 32 - SIDE[0])
    shade = T.surface(32, TALL)
    for y in range(TERRACE, TALL):                                  # what it throws: into the yard, or on the grass outside
        for x in range(x1, min(32, x1 + 8)):
            if y - TERRACE >= 8 - (x - x1) and y < FOOT - (0 if end == "l" else (x - x1)):
                shade.set_at((x, y), SHADE)
    for x in range(3, 32):
        for y in (FOOT + 1, FOOT + 2):
            shade.set_at((x, y), SHADE)
    shade.blit(s, (0, 0))
    for x in range(1, 31):
        if noise(x, 9, 216) > .55:
            for k in range(1 + int(noise(x, 10, 217) * 2.4)):
                put(shade, x, FOOT + 1 - k, TUFT[min(2, k + (noise(x, 11, 218) > .6))])
    return shade


def turned(s):
    """The other side of the yard. The front of it is laid again, so the light still comes from the left."""
    out = T.surface(32, TALL)
    top = FOOT - HIGH
    strip = s.subsurface((SIDE[0], 0, SIDE[1] - SIDE[0], TALL))
    out.blit(strip, (32 - SIDE[1], 0))
    coping(out, PIER - 1, 31, top - DEEP, 7)
    face(out, PIER - 1, 30, top + 3, FOOT + 1, 8)
    pier(out, 0, PIER, FOOT, HIGH + RISE, 9)
    return out


def leaf():
    """One leaf of the gate, 16 across, hung on its left: upright boards, two iron straps, and a brace."""
    s = T.surface(16, LEAF)
    for x in range(16):
        board, row = divmod(x, 4)
        top = 1 if x in (0, 1) else 0
        for y in range(top, LEAF):
            tone = 3.9 + (noise(board, 0, 220) - .5) * 1.1 - (row == 3) * 1.8 + (row == 0) * .5
            tone += (y == top) * 1.2 + (noise(x, y // 5, 221) - .5) * .7 - max(0, y - LEAF + 4) * .3
            s.set_at((x, y), ramp(WOOD, tone))
    for y0 in (4, LEAF - 6):
        for x in range(0, 13):
            s.set_at((x, y0), IRON[3 if x < 4 else 2])
            s.set_at((x, y0 + 1), IRON[1])
            if x % 5 == 2:
                s.set_at((x, y0), T.mix(IRON[3], (255, 255, 255), .35))
    for i in range(9):                                              # the brace, from the hinge up to the latch
        x, y = 3 + i, LEAF - 8 - i
        s.set_at((x, y), WOOD[5])
        s.set_at((x, y + 1), WOOD[1])
    for y in (9, 10, 11):
        s.set_at((14, y), IRON[3 if y == 9 else 2])
    return s


def gate(frame):
    """Both leaves, so far round. A board further along the leaf is further up the yard, and so further up the picture."""
    s, turn = T.surface(*GATE_SIZE), radians(SWING[frame])
    own, base = leaf(), GATE_SIZE[1] - 2 - LEAF
    for side in (0, 1):
        for i in range(15, -1, -1):
            for thick in (1, 0) if SWING[frame] > 40 else (0,):
                x, up = round(i * cos(turn)) + thick * 2, round(i * sin(turn))
                for wide in range(2 if thick else 1):
                    xx = x - wide if thick else x
                    for y in range(LEAF):
                        colour = own.get_at((i, y))[:3]
                        if colour and own.get_at((i, y))[3]:
                            dim = .28 * sin(turn) * (side == 0) + .16 * bool(thick)
                            s.set_at((xx if side == 0 else 31 - xx, base + y - up), T.mix(colour, T.INK, dim))
    T.soft_outline(s, RIM, .5)
    out = T.surface(*GATE_SIZE)
    for x in range(32):
        if any(s.get_at((x, y))[3] for y in range(GATE_SIZE[1] - 4, GATE_SIZE[1])):
            out.set_at((x, GATE_SIZE[1] - 1), SHADE)
    out.blit(s, (0, 0))
    return out


def bales():
    """Two bales of hay, one on the other, tied with twine."""
    s = T.surface(16, 30)
    for n, (x0, x1, y0) in enumerate(((1, 16, 16), (2, 15, 4))):
        for y in range(y0, y0 + 13):
            k = y - y0
            for x in range(x0, x1):
                if k in (0, 12) and x in (x0, x1 - 1):
                    continue
                tone = 4.4 if k < 4 else 2.7 - (k - 4) * .12
                put(s, x, y, ramp(STRAW, tone - (x > x1 - 3) * .9 + (noise(x // 2 if k < 4 else x, y, 230 + n) - .5) * 1.7))
        for x in (x0 + 4, x1 - 5):
            for y in range(y0, y0 + 13):
                put(s, x, y, T.TWINE[2 if y - y0 < 4 else 1])
    for x, y in ((1, 3), (13, 3), (0, 15), (15, 12), (8, 3)):
        put(s, x, y, STRAW[3])
    T.soft_outline(s, RIM, .5)
    return s


def butt():
    """A rain butt in the corner, full to the brim."""
    s = T.surface(16, 28)
    cx = 11.0
    for y in range(6, 27):
        k = (y - 6) / 20
        half = 4.4 + sin(k * 3.14) * 1.0
        for x in range(16):
            off = x + .5 - cx
            if abs(off) <= half:
                stave = int((off + half) / (2 * half) * 5)
                tone = (4.0, 4.4, 3.5, 2.6, 1.5)[min(4, stave)] + (noise(stave, y // 6, 235) - .5) * .7
                put(s, x, y, IRON[3 if off < -2 else 2 if off < 2 else 1] if y in (10, 11, 23) else ramp(WOOD, tone))
    for y in range(3, 9):
        for x in range(16):
            d = ((x + .5 - cx) / 4.6) ** 2 + ((y + .5 - 6) / 2.7) ** 2
            if d <= 1:
                rim = d > .55
                put(s, x, y, ramp(WOOD, 5.2 if x < cx else 4.2) if rim else ((126, 166, 178) if y < 6 and x < cx else (62, 100, 122)))
    T.soft_outline(s, RIM, .5)
    return s


def pictures():
    return {"yard-wall-l": wall("l"), "yard-wall-r": wall("r"), "yard-hay": bales(), "yard-butt": butt(),
            **{f"yard-gate-{frame}": gate(frame) for frame in range(len(SWING))}}
