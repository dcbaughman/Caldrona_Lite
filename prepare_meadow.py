"""Paint the open ground: the meadow that lies under everything, and the dirt roads across it.

    python prepare_meadow.py

    assets/grassland/meadow.png         the meadow, 512 x 512, which repeats without a seam. It is wider
                                        and taller than the screen (320 x 180), so nobody sees it repeat
    assets/grassland/fields.png         the Sunrest fields' ground, 64 x 52 tiles: the meadow and the
                                        roads (grassland.ROAD, TOWN_ROAD). The cliffs, the river, the
                                        paving and the woods are laid over it (field_look.py, river.py)
    assets/opening-trail/ground.png     the first screen's, 320 x 180, with the trail down from the mine

Windehus is baked on the same meadow (prepare_town_tiles.py), so run that after changing it.

The grass is the Sunrest tiles' own pixels, cut into scraps and quilted, its clumps and flowers strewn and
its gold grass drifting, so no detail lines up with the 16 px grid the party walks on. The
roads are the town's own dirt (prepare_town_tiles.dirt_texture), worn paler down the middle and ragged
at the edges.
"""
from math import hypot
from pathlib import Path

import pygame

import grassland as G
import prepare_town_tiles as T

ASSETS = Path(__file__).resolve().parent / "assets"
TILE, SIZE = 16, 512
noise, mix, ramp = T.noise, T.mix, T.ramp
GRASS = ((52, 66, 28), (63, 77, 29), (74, 88, 30), (84, 97, 31), (95, 105, 32))   # what grows back through a road
ROAD_HALF = 12.0                        # from the middle of a road to its edge, px


def drift(x, y, cell, seed):
    """Smooth noise from 0 to 1 over about `cell` px that wraps at SIZE. cell must divide it."""
    n = SIZE // cell
    gx, gy = x / cell, y / cell
    x0, y0 = int(gx // 1), int(gy // 1)
    fx, fy = gx - x0, gy - y0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    at = lambda i, j: noise((x0 + i) % n, (y0 + j) % n, seed)
    a, b, c, d = at(0, 0), at(1, 0), at(0, 1), at(1, 1)
    return a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy


def scatter(cell, chance, seed):
    """Points strewn over the meadow: at most one to each cell, anywhere in it, in a set order."""
    n = SIZE // cell
    for j in range(n):
        for i in range(n):
            if noise(i, j, seed) < chance:
                yield (i * cell + int(noise(i, j, seed + 1) * cell), j * cell + int(noise(i, j, seed + 2) * cell),
                       noise(i, j, seed + 3))


# --- the grass, out of the Sunrest tiles' own pixels ----------------------------------------------------
# meadow0-5.png are the field's original 16 px tiles (prepare_grassland_transitions.py). Laid side by side
# their details marched in rows, so here they are cut up instead: the plain grass is quilted together from
# small ragged scraps of them, and the clumps, dashes and flowers that stood in their middles are strewn.
def tiles():
    return [pygame.image.load(str(ASSETS / "grassland" / f"meadow{i}.png")) for i in range(6)]


def lum(c):
    return .3 * c[0] + .59 * c[1] + .11 * c[2]


def scraps(cell, seed):
    """Which scrap of cloth each pixel belongs to: the nearest of a jittered lattice of points, by number."""
    n = SIZE // cell
    spots = {(i, j): ((i + noise(i, j, seed)) * cell, (j + noise(i, j, seed + 1)) * cell) for i in range(n) for j in range(n)}

    def scrap(x, y):
        X, Y = x + (noise(x, y, seed + 2) - .5) * 4, y + (noise(x, y, seed + 3) - .5) * 4      # ragged edges
        ci, cj = int(X // cell), int(Y // cell)
        best = None
        for j in range(cj - 1, cj + 2):
            for i in range(ci - 1, ci + 2):
                px, py = spots[i % n, j % n]
                px, py = px + (i // n) * SIZE, py + (j // n) * SIZE
                d = (X - px) ** 2 + (Y - py) ** 2
                if best is None or d < best[0]:
                    best = d, i % n, j % n
        return best[1], best[2]
    return scrap


def plain(c):
    """Whether a tile's pixel is ordinary grass, not part of the detail in its middle."""
    return 66 < lum(c) < 112 and c[0] < 128


def meadow():
    art = tiles()
    pick = lambda tile, x, y: tile.get_at((x % TILE, y % TILE))[:3]
    scrap = scraps(8, 601)
    s = pygame.Surface((SIZE, SIZE))
    dry = {}
    for y in range(SIZE):
        for x in range(SIZE):
            i, j = scrap(x, y)
            dry[x, y] = gold_at(x, y)
            if dry[x, y] * 9 + (noise(x, y, 607) - .5) * 1.3 > .5:         # dried to gold, breaking up at its edge
                ox, oy = int(noise(i, j, 610) * 7) - 3, int(noise(i, j, 611) * 7) - 3
                colour = pick(art[3], 3 + (x + ox) % 10, 2 + (y + oy) % 10)
            else:
                for turn in range(4):                                     # a scrap of plain grass, from anywhere
                    tile = art[(1, 2, 5, 4)[int(noise(i, j, 612 + turn) * 3.6)]]
                    colour = pick(tile, x + int(noise(i, j, 616 + turn) * 16), y + int(noise(i, j, 620 + turn) * 16))
                    if plain(colour):
                        break
            light = 1 + (drift(x, y, 128, 624) - .5) * .16 + (drift(x, y, 32, 625) - .5) * .14
            s.set_at((x, y), tuple(min(255, int(v * light)) for v in colour))
    strew(s, art, dry)
    return s


def detail(tile, wanted):
    """The pixels that make up the detail in the middle of a tile: [(dx, dy, colour)] about its middle."""
    spots = [(x, y, tile.get_at((x, y))[:3]) for y in range(2, 14) for x in range(2, 14) if wanted(tile.get_at((x, y))[:3])]
    mx, my = sum(x for x, _, _ in spots) / len(spots), sum(y for _, y, _ in spots) / len(spots)
    near = [(x, y, c) for x, y, c in spots if abs(x - mx) < 5.5 and abs(y - my) < 4.5]
    return [(round(x - mx), round(y - my), c) for x, y, c in near]


def strew(s, art, dry):
    """Clumps of darker grass, little orange dashes and pale flowers, wherever they fall."""
    clump = detail(art[0], lambda c: lum(c) < 70)
    dash = detail(art[1], lambda c: c[0] > 140 or lum(c) < 58)
    flower = detail(art[2], lambda c: c[0] > 170)

    def set_down(spots, x, y, flip, thin=0.0):
        for dx, dy, colour in spots:
            X, Y = (x + (-dx if flip else dx)) % SIZE, (y + dy) % SIZE
            if noise(X, Y, 633) >= thin:
                s.set_at((X, Y), colour)

    for x, y, pick in scatter(32, .62, 630):                              # clumps, no two whole in the same way
        if dry[x, y] < .02:
            set_down(clump, x, y, pick > .5, .18 + pick * .4)
            if pick > .6:
                set_down(clump, x + 4 + int(pick * 5), y + 2, pick > .8, .5)
    for x, y, pick in scatter(32, .5, 640):
        if dry[x, y] < .04:
            set_down(dash, x, y, pick > .5)
    for x, y, pick in scatter(64, .7, 650):
        if dry[x, y] < 0:
            for dx, dy in ((0, 0), (4, 1), (1, 4))[:1 + int(pick * 2.9)]:
                set_down(flower, x + dx, y + dy, False)


def gold_at(x, y):
    """How far the grass here has dried to gold: below 0 not at all, up to about .3 in the middle of a drift."""
    x, y = x + (drift(x, y, 32, 614) - .5) * 30, y + (drift(x, y, 32, 615) - .5) * 30
    return drift(x, y, 128, 611) * .4 + drift(x, y, 32, 612) * .4 + drift(x, y, 8, 613) * .2 - .63


def lay(ground, grass, ox=0, oy=0):
    """Cover a picture with the meadow, starting this far into it."""
    for y in range(-(oy % SIZE), ground.get_height(), SIZE):
        for x in range(-(ox % SIZE), ground.get_width(), SIZE):
            ground.blit(grass, (x, y))


# --- roads ------------------------------------------------------------------------------------------------
_DIRT = []


def dirt(x, y, off=0.0):
    """The town's road dirt at a pixel; off is how far across the road it is, 0 its middle to 1 its edge."""
    if not _DIRT:
        _DIRT.append(T.dirt_texture()[0])
    base = _DIRT[0][x % T.TEX, y % T.TEX]
    wear = (1 - off) * .1 + (haze(x, y, 22, 651) - .5) * .2         # walked paler down the middle
    rut = .16 if .34 < off < .5 and haze(x, y, 9, 652) > .4 else 0   # and cart wheels to either side of it
    light = wear - rut
    return mix(base, T.DIRT[5], light) if light > 0 else mix(base, T.DIRT[0], -light)


def haze(x, y, cell, seed):
    """Smooth noise that need not wrap."""
    gx, gy = x / cell, y / cell
    x0, y0 = int(gx // 1), int(gy // 1)
    fx, fy = gx - x0, gy - y0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = noise(x0, y0, seed), noise(x0 + 1, y0, seed)
    c, d = noise(x0, y0 + 1, seed), noise(x0 + 1, y0 + 1, seed)
    return a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy


def along(points):
    """How far a pixel is from a line through these tiles' middles, px."""
    spots = [((x + .5) * TILE, (y + .5) * TILE) for x, y in points]

    def away(x, y):
        best = 1e9
        for (x0, y0), (x1, y1) in zip(spots, spots[1:]):
            dx, dy = x1 - x0, y1 - y0
            t = max(0, min(1, ((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy)))
            best = min(best, hypot(x - x0 - dx * t, y - y0 - dy * t))
        return best
    return away


def pave(ground, away, box, half=ROAD_HALF):
    """A dirt road on the picture wherever `away` says it runs, within box (left, top, right, bottom), px."""
    left, top, right, bottom = box
    worn = {}
    for y in range(max(0, top), min(ground.get_height(), bottom)):
        for x in range(max(0, left), min(ground.get_width(), right)):
            far = away(x + .5, y + .5)
            edge = half + (haze(x, y, 19, 661) - .5) * 5 + (haze(x, y, 6, 662) - .5) * 3 + (noise(x, y, 663) - .5) * 1.6
            if far < edge:
                worn[x, y] = min(1, far / half)
    for (x, y), off in worn.items():
        rim = any(n not in worn for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))
        if rim and noise(x, y, 664) > .4:
            colour = T.TUFT[int(noise(x, y, 665) * 2.99)]            # grass leaning in over it
        else:
            colour = dirt(x, y, off)
            if rim:
                colour = mix(colour, T.DIRT[0], .45)
            elif off > .55 and noise(x // 2, y // 2, 666) > .93:
                colour = GRASS[1 + int(noise(x, y, 667) * 3)]        # and growing back through its sides
        ground.set_at((x, y), colour)


FIELD_ROAD = ((32, 2), (32, 18), (7, 18), (7, -2))


def fields(grass):
    s = pygame.Surface((G.GrasslandInstance.width * TILE, G.GrasslandInstance.height * TILE))
    lay(s, grass)
    away = along(FIELD_ROAD)
    for box in ((31, 1, 34, 20), (6, 17, 34, 20), (5, 0, 10, 20)):
        pave(s, away, tuple(v * TILE for v in box))
    return s


def opening(grass):
    """The first screen: tile (22, 2) of the opening trail is its top left corner."""
    s = pygame.Surface((320, 180))
    lay(s, grass, 210, 300)
    pave(s, along(((10, 0), (10, 13))), (0, 0, 320, 180), half=9.0)
    return s


def main():
    pygame.init()
    grass = meadow()
    pygame.image.save(grass, str(ASSETS / "grassland" / "meadow.png"))
    pygame.image.save(fields(grass), str(ASSETS / "grassland" / "fields.png"))
    pygame.image.save(opening(grass), str(ASSETS / "opening-trail" / "ground.png"))


if __name__ == "__main__":
    main()
