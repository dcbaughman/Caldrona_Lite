"""What everything in the first cave is painted with, so that it all belongs to the same rock.

There is no black line round anything here. A thing is told from the rock by its own light and shade: lit along the
top and the left, falling away to the cave's violet dusk along the bottom and the right, and it throws a soft shadow
on the floor. prepare_mine.py, prepare_seams.py, prepare_lower_workings.py, prepare_side_drift.py and
prepare_sealed_passage.py all use it.
"""
from functools import wraps


DUSK = (25, 20, 44)                     # what a shadow is down here: the floor's own violet, a few steps down
# Dark to light, every one of them starting out of that dusk. The timber is three woods, and a baulk drifts between them.
TIMBER = ((30, 23, 42), (46, 34, 48), (66, 47, 54), (90, 64, 60), (116, 85, 70), (142, 109, 84), (168, 135, 104))
RUSSET = ((30, 23, 41), (47, 33, 47), (68, 46, 53), (93, 62, 59), (120, 82, 68), (146, 105, 80), (172, 131, 99))
WORN = ((31, 25, 45), (47, 38, 57), (66, 54, 69), (88, 74, 84), (112, 96, 99), (138, 121, 116), (164, 148, 136))
IRONWORK = ((26, 22, 42), (38, 34, 57), (55, 51, 77), (76, 73, 102), (101, 99, 129), (130, 130, 159), (164, 167, 192))
STEEL = ((29, 28, 40), (44, 45, 57), (62, 65, 77), (84, 88, 99), (109, 114, 124), (139, 144, 152), (171, 175, 181))      # the lockbox: it has to sit in every place there is
RUST = ((28, 22, 41), (44, 34, 54), (66, 48, 66), (92, 66, 80), (118, 88, 96), (142, 114, 118), (170, 146, 146))


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a[:3], b[:3]))


def luma(c):
    return c[0] * .3 + c[1] * .59 + c[2] * .11


def ink(picture, dark=30):
    """How much of a picture's solid paint is as good as black."""
    solid = [c for y in range(picture.get_height()) for x in range(picture.get_width()) if (c := picture.get_at((x, y)))[3] == 255]
    return sum(luma(c) < dark for c in solid) / max(1, len(solid))


def formed(s, lit=.16, shade=.34):
    """Turn a thing's edges by light alone: its top and left rim catch it, its bottom and right rim fall into the dusk."""
    w, h = s.get_size()
    open_ = lambda x, y: not (0 <= x < w and 0 <= y < h) or s.get_at((x, y))[3] < 200
    edge = {}
    for y in range(h):
        for x in range(w):
            if open_(x, y):
                continue
            c = tuple(s.get_at((x, y))[:3])
            if open_(x + 1, y) or open_(x, y + 1):
                edge[x, y] = mix(c, DUSK, shade)
            elif open_(x, y - 1) or open_(x - 1, y):
                edge[x, y] = mix(c, (214, 200, 222), lit)
    for spot, c in edge.items():
        s.set_at(spot, (*c, 255))
    return s


def grounded(s, foot, deep=118, reach=2):
    """Let it stand on the floor: a soft shadow thrown to the right along its foot, under everything solid.
    foot: the rows, from this one down, that touch the ground."""
    w, h = s.get_size()
    solid = {(x, y) for y in range(foot, h) for x in range(w) if s.get_at((x, y))[3] > 200}
    cast = {}
    for x, y in solid:
        for dx, dy, share in ((1, 0, 1), (0, 1, 1), (1, 1, .9), (reach, 0, .5), (reach, 1, .55), (-1, 1, .5), (reach + 1, 1, .3)):
            spot = x + dx, y + dy
            if spot not in solid and 0 <= spot[0] < w and 0 <= spot[1] < h and s.get_at(spot)[3] < 60:
                cast[spot] = max(cast.get(spot, 0), share)
    for spot, share in cast.items():
        s.set_at(spot, (12, 9, 24, round(deep * share)))
    return s


def seated(dim=36, tint=.12, keep=lambda c: False, hold=()):
    """For a thing already drawn in ink: each dark line takes the colour of what it runs round, a few steps down, softer on
    the lit side, and all of its paint leans a little to the cave's violet. hold: boxes (x0, y0, x1, y1) that are really
    dark, such as the mouth of a stair, and stay so, in the cave's own dark. keep(colour): paint to leave alone, such as light."""
    def wrap(draw):
        @wraps(draw)
        def drawn(*args, **kwargs):
            s = draw(*args, **kwargs)
            w, h = s.get_size()
            px = [[tuple(s.get_at((x, y))) for x in range(w)] for y in range(h)]
            held = lambda x, y: any(x0 <= x < x1 and y0 <= y < y1 for x0, y0, x1, y1 in hold)
            line = [[c[3] == 255 and luma(c) < dim and not held(x, y) for x, c in enumerate(row)] for y, row in enumerate(px)]
            for y in range(h):
                for x in range(w):
                    c = px[y][x]
                    if c[3] != 255 or keep(c):
                        continue
                    if held(x, y):
                        if luma(c) < dim:
                            s.set_at((x, y), mix(c, (15, 12, 28), .6))
                        continue
                    if not line[y][x]:
                        s.set_at((x, y), mix(c, (70, 58, 110), tint))
                        continue
                    near = []
                    for reach in (1, 2, 3):
                        near = [px[v][u] for v in range(max(0, y - reach), min(h, y + reach + 1)) for u in range(max(0, x - reach), min(w, x + reach + 1))
                                if px[v][u][3] == 255 and not line[v][u] and not held(u, v)]
                        if near:
                            break
                    if not near:
                        s.set_at((x, y), mix(c, DUSK, .7))
                        continue
                    out = lambda u, v: not (0 <= u < w and 0 <= v < h) or px[v][u][3] < 255
                    step = .74 if out(x - 1, y) or out(x, y - 1) else .5 if out(x + 1, y) or out(x, y + 1) else .6
                    s.set_at((x, y), mix(tuple(sum(p[i] for p in near) / len(near) * step for i in range(3)), DUSK, .3))
            return s
        return drawn
    return wrap
