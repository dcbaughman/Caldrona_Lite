"""Plant the wood round Windehus on the town's baked ground (prepare_town_tiles.py calls plant(), and for the ground that the
living grass and trees go on, living()).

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


def lay(dark, spot, colour, thick):
    """Shade over whatever shade is there already, on a picture that is nothing else."""
    r, g, b, a = dark.get_at(spot)
    under = a / 255 * (1 - thick)
    whole = under + thick
    dark.set_at(spot, (*(round((p * under + q * thick) / whole) for p, q in zip((r, g, b), colour)), round(whole * 255)))


def shade(ground, cast=lambda ground, spot, thick: ground.set_at(spot, mix(ground.get_at(spot)[:3], PW.SHADE, thick))):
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
                        cast(ground, (x, y), .42 - near / reach * .3)


def plant(ground):
    with town():
        far = P.woods_depth()
        shade(ground)
        roof(ground, far)
        P.draw_trees(ground, far, P.place_trees(PW.pine_pool(), [], P.tree_ground()), set())
    return ground


def living(ground, dark):
    """The same wood without its pines, which the game grows itself (living_trees.py): its roof on the ground, its shade on a
    picture of its own, and where each of the pines stands."""
    with town():
        shade(dark, lambda dark, spot, thick: lay(dark, spot, PW.SHADE, thick))
        bare = ground.copy()
        roof(ground, P.woods_depth())
        for tx, ty in M.WOODS:                           # the grass that shows between the teeth of its edge is as dark as any
            for x in range(tx * TILE, (tx + 1) * TILE):
                for y in range(ty * TILE, (ty + 1) * TILE):
                    if ground.get_at((x, y)) == bare.get_at((x, y)):
                        lay(dark, (x, y), PW.SHADE, .42)
        pool = PW.pine_pool()
        names = {id(tree): key for key, (tree, _) in pool.items()}
        placed = [(foot, left, names[id(tree)]) for foot, left, tree in P.place_trees(pool, [], P.tree_ground())]
    PW.shade_the_feet(ground, placed)
    return placed
