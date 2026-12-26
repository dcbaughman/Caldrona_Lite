"""Plant the wood round Windehus on the town's baked ground (prepare_town_tiles.py calls plant()).

The same pines as the fields' and the East Woods', placed by the same rules (prepare_towpath): each
stands wholly inside the wood, so nothing hangs over a tile the party can walk. Between the trunks lies
one deep green roof of needles, with bluer and mossier growth drifting through it in patches that
follow no grid. The wood throws a little shade onto the grass below and to the right of it, since the
light comes from the top left.
"""
from contextlib import contextmanager

import pygame

import prepare_town_tiles as T
import prepare_towpath as P
import prepare_woods as PW
import windehus as M

TILE = 16
COLS, ROWS = M.WIDTH, M.HEIGHT
noise, mix = T.noise, T.mix


class _Wood:
    """windehus.WOODS, as prepare_towpath expects to read a map."""
    WIDTH, HEIGHT, WET = COLS, ROWS, ""
    MAP = tuple("".join("T" if (x, y) in M.WOODS else "." for x in range(COLS)) for y in range(ROWS))

    @staticmethod
    def at(x, y):
        """Off the map counts as wood beside wood, so the trees run on out of the picture."""
        x, y = max(0, min(COLS - 1, x)), max(0, min(ROWS - 1, y))
        return "T" if (x, y) in M.WOODS else "."


@contextmanager
def town():
    """Point the towpath's forester at Windehus while this plants."""
    names = ("M", "COLS", "ROWS", "W", "H")
    saved = {name: getattr(P, name) for name in names}
    P.M, P.COLS, P.ROWS, P.W, P.H = _Wood, COLS, ROWS, COLS * TILE, ROWS * TILE
    try:
        yield
    finally:
        for name, value in saved.items():
            setattr(P, name, value)


def wooded(x, y):
    return _Wood.at(x, y) == "T"


def roof(ground, far):
    for tx, ty in sorted(M.WOODS, key=lambda t: (t[1], t[0])):
        up, down = not wooded(tx, ty - 1), not wooded(tx, ty + 1)
        left, right = not wooded(tx - 1, ty), not wooded(tx + 1, ty)
        wall_above = up and ty > 0 and M.STRUCT[ty - 1][tx] == "W"       # growing right up to a terrace wall
        wall_below = down and ty < ROWS - 1 and M.STRUCT[ty + 1][tx] == "W"
        for v in range(TILE):
            for u in range(TILE):
                x, y = tx * TILE + u, ty * TILE + v
                if up and not wall_above and v < 5 + PW.wave(x, 1.3, 2.4) + noise(x, ty, 11) * 1.5:
                    continue
                if down and not wall_below and v > 10 + PW.wave(x, 2.1, 1.2) + noise(x // 2, ty, 12) * 2:
                    continue
                teeth = 3 + PW.wave(y, tx * .7, 2.2) + noise(tx, y // 2, 13) * 1.5
                if left and u < teeth or right and u > TILE - 1 - teeth:
                    continue
                tone = PW.needles(x, y)
                tone += 1.0 * (up and v < 8) + .8 * (left and u < 6)
                tone -= .6 * (right and u > 9 or down and v > 7)
                tone -= min(1.2, max(0, far.get((tx, ty), 1) - 2) * .28)
                ground.set_at((x, y), PW.undergrowth(x, y, tone))


def shade(ground):
    """The wood's shade on whatever lies just below it, or just to its right."""
    for ty in range(ROWS):
        for tx in range(COLS):
            if (tx, ty) in M.WOODS or M.STRUCT[ty][tx] in M.WALLISH:
                continue
            above, west = wooded(tx, ty - 1) and ty > 0, wooded(tx - 1, ty) and tx > 0
            if not (above or west):
                continue
            for v in range(TILE):
                for u in range(TILE):
                    near = min(v if above else 99, u if west else 99)
                    x, y = tx * TILE + u, ty * TILE + v
                    reach = 6 + PW.wave(x + y, 4.1, 2.0)
                    if near < reach and P.smooth(x, y, 5, 81) < .8:
                        ground.set_at((x, y), mix(ground.get_at((x, y))[:3], PW.SHADE, .42 - near / reach * .3))


def plant(ground):
    with town():
        far = P.woods_depth()
        shade(ground)
        roof(ground, far)
        P.draw_trees(ground, far, P.place_trees(PW.pine_pool(), [], P.tree_ground()), set())
    return ground
