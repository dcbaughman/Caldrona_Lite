"""Paint the Mill Road (mill_road.py) into assets/mill-road/.

    python prepare_mill_road.py             the whole of it, in about half a minute
    python prepare_mill_road.py props       only what stands on it
    python prepare_mill_road.py foes        only its animals (assets/battle, and the one asleep in the hollow)
    python prepare_mill_road.py sounds      only the notes its lamps catch with (assets/audio)

    ground.png          the country at native size: the fields' own meadow carried on north, the same dirt road, the mountain
                        on the east of it with its great ledges and its snow, tall grass, walled hay and ploughland
    floor.png           the same without its pines, and pines.txt, where each of them stands: they are drawn living
                        (living_trees.py). ground.png is for a computer that can't draw them
    water-<f>.png       six frames of the river over it: the fields' river, higher up
    (what stands on it is listed at pieces())

It is laid square on the fields' north edge, so the meadow, the cut in the cliff and the river all run on from one to the
other. What it is made of comes from the painters of the places round it: prepare_meadow.py, prepare_mountain.py,
prepare_woods.py, prepare_river.py, and prepare_drovers.py for the walls and the stair. The field cast and Harrow's resting poses
are painted separately at native map scale by prepare_mill_walkers.
"""
from concurrent.futures import ProcessPoolExecutor
from math import asin, cos, exp, hypot, pi, sin
from pathlib import Path
from types import SimpleNamespace
import json
import sys

import pygame

import mill_road_map as M
import prepare_drovers as PD
import prepare_meadow as ME
import prepare_mountain as PM
import prepare_round as PR
import prepare_story_items as I
import prepare_town_tiles as T
import prepare_woods as PW

TILE, FRAMES = 16, 6
COLS, ROWS = M.WIDTH + 4, M.HEIGHT                     # a little past the edge, so that nothing is cut short at it
W, H = COLS * TILE, ROWS * TILE
FIELDS = 49                                            # the fields begin at this column: their pass is this road
ASSETS = Path(__file__).resolve().parent / "assets"
OUT, BATTLE = ASSETS / "mill-road", ASSETS / "battle"
noise, mix, ramp, put, surface = T.noise, T.mix, T.ramp, T.put, T.surface
SHADE = PD.SHADE
GRASS = ((48, 60, 26), (74, 86, 32), (108, 114, 42), (146, 142, 58), (184, 170, 82), (214, 198, 116))      # tall grass, foot to tip
SLATE = ((38, 36, 48), (54, 50, 64), (74, 68, 82), (98, 90, 102), (128, 118, 126))
STONE_LIGHT = ((26, 58, 96), (44, 104, 150), (88, 164, 204), (160, 216, 236), (232, 250, 255))
LAMPLIGHT = ((122, 58, 28), (206, 104, 34), (244, 164, 62), (255, 216, 124), (255, 244, 204))
STONELIGHT = ((30, 78, 128), (52, 126, 178), (96, 180, 220), (170, 226, 244), (238, 252, 255))      # and the same off the beacon
DARK_GLASS = ((26, 30, 40), (38, 46, 58), (54, 66, 78), (92, 112, 122))
SNOW = ((150, 162, 186), (188, 200, 218), (222, 230, 240), (244, 248, 252))


def tiles(marks):
    return {(x, y) for y in range(ROWS) for x in range(COLS) if M.at(x, y) in marks}


TALL, HAY, PLOUGH, WALL, WOODS, ROCK = tiles('"'), tiles("hH"), tiles("p"), tiles("w"), tiles("T"), tiles("B")
RIVER, FALLS, STAIR = tiles("~#"), tiles("F"), set(M.STAIR)
EAST = 61                                              # the mountain, from this column on
# Its great ledges, one behind the other. Where each begins on the west, (up to this row, column), and how far it comes
# forward, (up to this column, row).
LEDGES = ((((12, 71), (28, 70), (99, 69)), ((75, 45), (83, 47), (91, 46), (199, 48))),
          (((10, 77), (24, 76), (99, 75)), ((82, 35), (90, 37), (199, 36))),
          (((8, 83), (18, 82), (99, 81)), ((88, 25), (95, 27), (199, 26))))


# --- the ground -------------------------------------------------------------------------------------------------------
def inside(where, x, y, soft=6):
    """In these tiles, with an edge that wanders."""
    x += (ME.haze(x, y, 14, 901) - .5) * soft * 2
    y += (ME.haze(x, y, 14, 902) - .5) * soft * 2
    return (int(x // TILE), int(y // TILE)) in where


def tall_grass(g):
    for y in range(H):
        for x in range(W):
            if inside(TALL, x, y, 11):
                g.set_at((x, y), mix(g.get_at((x, y))[:3], ramp(GRASS, .5 + noise(x, y, 903)), .8))
    for by in range(0, H + 8, 2):
        for i in range(0, W, 2):
            bx, foot = i + int(noise(i, by, 904) * 2), by + int(noise(i, by, 905) * 2)
            if not (0 <= bx < W and inside(TALL, bx, foot, 11)):
                continue
            gust = sin(bx * .045 + foot * .03) * 1.6 + (noise(i, by, 906) - .5) * 2
            tall = 4 + int(noise(i, by, 907) * 3 + ME.haze(bx, foot, 30, 908) * 2)      # to the knee: a person is 16 dots high
            pale = ME.haze(bx, foot, 44, 909) * 2.1 - .2 + noise(i, by, 910) * .5
            for k in range(tall):
                x, y = round(bx + gust * (k / tall) ** 2), foot - k
                if 0 <= x < W and 0 <= y < H:
                    g.set_at((x, y), mix(g.get_at((x, y))[:3], ramp(GRASS, min(4, .7 + (k + 1) / tall * (1.2 + pale))), .82))
            if noise(i, by, 911) > .9:                                        # gone to seed
                x, y = round(bx + gust), foot - tall
                if 0 <= x < W and 0 <= y < H:
                    g.set_at((x, y), GRASS[4])


def crops(g):
    for y in range(H):
        for x in range(W):
            if inside(HAY, x, y, 2):
                band, base = (y + int(sin(x * .03) * 2)) % 16, g.get_at((x, y))[:3]
                c = mix(base, (150, 142, 62) if band < 8 else (116, 120, 48), .62)
                if band in (0, 1) and noise(x // 2, y, 912) > .25:
                    c = mix((196, 172, 88), (150, 124, 58), noise(x, y, 913))
                g.set_at((x, y), mix(c, (60, 66, 28), (noise(x, y, 914) - .5) * .25 + .06))
            elif inside(PLOUGH, x, y, 2):
                v = (y + int(noise(x // 7, y // 8, 915) * 1.4)) % 8
                c = ramp(T.DIRT, (3.4, 3.0, 2.4, 1.6, .8, .5, 1.2, 2.4)[v] + (noise(x, y, 916) - .5) * 1.1)
                if v in (0, 7, 1) and noise(x // 3, y // 8, 917) > .34 and x % 3 != 2:
                    c = ramp(ME.GRASS, 2.4 + noise(x, y, 918) * 2)
                g.set_at((x, y), c)


def paint_ground():
    g = pygame.Surface((W, H))
    ME.lay(g, pygame.image.load(str(ASSETS / "grassland" / "meadow.png")).convert(), (-FIELDS * TILE) % ME.SIZE, (-H) % ME.SIZE)
    crops(g)
    tall_grass(g)
    ME.pave(g, ME.along(M.TURNS), (0, 0, 62 * TILE, H))
    for points, box, wide in ((((-1, 31), (14, 31)), (0, 29, 15, 34), 9),                    # the west road, and three paths
                              (((31.5, 29.5), (31.5, 34)), (30, 30, 34, 34), 8), (((31.5, 19), (31.5, 24)), (30, 19, 34, 24), 8),
                              (((56, 44), (62, 44), (62, 37)), (55, 36, 66, 47), 6)):
        ME.pave(g, ME.along(points), tuple(n * TILE for n in box), wide)
    # Where it lies in the hollow: trodden bare, with the grass pushed up round it.
    ME.pave(g, lambda x, y: hypot((x - 9 * TILE) / 3.0, (y - 10.6 * TILE) / 2.0), (5 * TILE, 7 * TILE, 13 * TILE, 15 * TILE), 12)
    PD.STAIR = (min(x for x, _ in STAIR) * TILE, min(y for _, y in STAIR) * TILE, (max(x for x, _ in STAIR) + 1) * TILE,
                (max(y for _, y in STAIR) + 1) * TILE)
    PD.at = lambda x, y: "w" if (x, y) in WALL else "."
    PD.ground_here = lambda x, y: g.get_at((x, y))[:3]
    for tx, ty in STAIR:
        for v in range(TILE):
            for u in range(TILE):
                g.set_at((tx * TILE + u, ty * TILE + v), PD.stair(tx * TILE + u, ty * TILE + v))
    stones = {(tx * TILE + u, ty * TILE + v): PD.wall(tx * TILE + u, ty * TILE + v) for tx, ty in WALL for u in range(TILE) for v in range(TILE)}
    for spot, colour in stones.items():
        if colour:
            g.set_at(spot, colour)
    for tile in sorted(tiles("o")):
        PD.boulder(g, *tile)
    for tile in sorted(tiles("g")):
        PD.gorse(g, *tile)
    return g


# --- the mountain --------------------------------------------------------------------------------------------------------
def level(tx, ty):
    return sum(tx >= next(x for y, x in west if ty < y) and ty < next(y for x, y in south if tx < x) for west, south in LEDGES)


def _below(x, y):
    """As the mountain's own, but the rock goes on under the south edge: the fields' cliffs are there."""
    n = 0
    while n < 4 and (y + n + 1 >= ROWS or PM.rock(x, y + n + 1)):
        n += 1
    return n


def ledges(c):
    levels = {(x, y): level(x, y) for x in range(58, COLS + 1) for y in range(-4, ROWS + 1)}
    at = lambda x, y: levels.get((min(COLS, x), y), 0)
    for tx, ty in sorted(tile for tile in ROCK if tile[0] >= EAST):
        here, drop = at(tx, ty), next((n for n in (1, 2, 3, 4) if at(tx, ty - n) > at(tx, ty)), 0)
        if not here and not drop:
            continue
        for v in range(TILE):
            for u in range(TILE):
                x, y, high = tx * TILE + u, ty * TILE + v, here
                if drop:                                                       # the face of the step above
                    top = (ty - drop + 1) * TILE
                    edge, high = PM.lip(x, top), at(tx, ty - drop)
                    if y >= edge:
                        colour = PM.face_colour(x, y, top, top + 4 * TILE)
                        if at(tx - 1, ty - drop) < high and u < 2:
                            colour = mix(colour, PM.ROCK[6], .45)
                        c.set_at((x, y), colour)
                        continue
                    colour = ramp(PM.ROCK, 5.8) if y >= edge - 2 else PM.top_colour(x, y)
                else:
                    colour = PM.top_colour(x, y)
                colour = mix(colour, (214, 216, 222), min(.3, high * .055))
                white = ((high - 3) * .55 - .05 + (ME.haze(x, y, 34, 934) - .5) * 1.1 + (ME.haze(x, y, 9, 937) - .5) * .35
                         + (noise(x, y, 935) - .5) * .12)
                if white > 0:
                    colour = mix(colour, ramp(SNOW, 1.6 + ME.haze(x, y, 26, 936) * 1.6 + noise(x, y, 938) * .4), min(.93, .45 + white * 2))
                if at(tx - 1, ty) < here and u < 9 + noise(y // 3, tx, 939) * 4:
                    colour = mix(colour, PM.ROCK[7], .62 if u < 2 else .34 - u * .02)
                if at(tx + 1, ty) < here and u > 12:
                    colour = mix(colour, SHADE, .35)
                if at(tx - 1, ty) > here and u < 6:
                    colour = mix(colour, SHADE, .3 - u * .04)
                c.set_at((x, y), colour)


def paint_mountain():
    for name, value in dict(COLS=COLS, ROWS=ROWS, W=W, H=H, MOUNTAIN=ROCK, TOWN_ROAD=STAIR, RIVER=RIVER, cave_mouth=lambda c: None, below=_below).items():
        setattr(PM, name, value)
    PM.HEIGHT_OF = PM._heights()
    # What the ledges will be painted over needn't be painted twice.
    PM.sorted = lambda rock: sorted(tile for tile in rock if tile[0] < EAST + 1 or not any(level(tile[0], tile[1] - n) for n in range(5)))
    c = PM.draw()
    ledges(c)
    stand_back(c)
    return c


# The rock stands back from the old watchtower, to the north of it and to the east: this far, out of this middle, in px.
AWAY, BY_THE_WATCH = 11, (63 * TILE, 36 * TILE)


def stand_back(c):
    """Push the mountain away from the tower, most where it is nearest, so that there's a hollow in it."""
    was, (cx, cy) = c.copy(), BY_THE_WATCH
    for y in range(cy - 9 * TILE, cy + 7 * TILE):
        for x in range(60 * TILE, cx + 9 * TILE):
            east = max(0, 1 - ((y - cy) / (5.4 * TILE)) ** 4) * max(0, min(1, (cx + 9 * TILE - x) / (4 * TILE))) * (x > cx)
            north = max(0, 1 - ((x - cx - 4) / (3.6 * TILE)) ** 4) ** .5 * max(0, min(1, (y - cy + 9 * TILE) / (4 * TILE))) * (y < cy + 8)
            dx, dy = round(east * AWAY + (PW.smooth(3, y, 7, 951) - .5) * 5 * east), round(north * AWAY + (PW.smooth(x, 3, 7, 952) - .5) * 4 * north)
            if not dx and not dy:
                continue
            colour = was.get_at((x - dx, min(H - 1, y + dy)))
            if colour[3] == 255 and north and x < cx and dy:
                colour = (*mix(colour[:3], SHADE, .22 * north), 255)
            c.set_at((x, y), colour)


def borrow_the_woods():
    """Have prepare_woods.py work on this map instead of its own."""
    none = frozenset()
    PW.M = SimpleNamespace(WOODS=frozenset(WOODS), TRAIL=none, TRAIL_UNDER_TREES=none, WEST_UNDER_TREES=none, WEST_PILLARS=none, WEST_GATE=None,
                           TRAIL_FENCE=None, TRACK_WEST=none, WAYSTONE=None, BLOCKED=frozenset(WOODS))
    for name, value in dict(COLS=COLS, ROWS=ROWS, W=W, H=H, CLIFF_ROWS=1, RIVER=RIVER).items():
        setattr(PW, name, value)


def paint_woods():
    """The woods with their pines, and under those what floor.png has of them."""
    borrow_the_woods()
    far, pool = PW.depth(), PW.pine_pool()
    bare = surface(W, H)
    PW.roof(bare, far)
    PW.river_banks(bare)
    c, placed = bare.copy(), PW.place_pines(pool)
    PW.draw_pines(c, far, placed, pool)
    PW.cast_shade(c)
    PW.write_down(placed, OUT / "pines.txt")
    both = surface(W, H * 2)
    both.blit(c, (0, 0))
    both.blit(PW.floor(c, bare, placed), (0, H))
    return both


# --- the river -------------------------------------------------------------------------------------------------------------
# What stands in it: (picture, left, top) in px. A name ending in "-" has six frames.
IN_THE_RIVER = (("waterfall-", 58 * TILE, 27 * TILE), ("waterfall-", 58 * TILE, 7 * TILE),
                ("rock-0-", 59 * TILE - 4, 33 * TILE), ("rock-1-", 59 * TILE + 4, 39 * TILE), ("rock-0-", 59 * TILE, 50 * TILE), ("rock-1-", 59 * TILE - 6, 21 * TILE),
                ("lily-1", 58 * TILE + 6, 36 * TILE), ("lily-0", 59 * TILE + 4, 47 * TILE), ("lily-0", 59 * TILE, 16 * TILE), ("reeds-0", 58 * TILE + 4, 34 * TILE),
                ("reeds-1", 60 * TILE - 2, 41 * TILE), ("reeds-0", 58 * TILE + 4, 52 * TILE), ("reeds-1", 58 * TILE + 4, 18 * TILE),
                ("reeds-0", 60 * TILE + 1, 18 * TILE), ("reeds-1", 60 * TILE + 3, 20 * TILE),
                ("bridge-l", 58 * TILE, 43 * TILE + 8), ("bridge-m", 59 * TILE, 43 * TILE + 8), ("bridge-r", 60 * TILE, 43 * TILE + 8))


def river(frame):
    c, river_art = surface(W, H), ASSETS / "river"
    load = lambda name: pygame.image.load(str(river_art / f"{name}.png")).convert_alpha()
    wet = lambda t: t in RIVER or t in FALLS or t[1] >= ROWS and (t[0], ROWS - 1) in RIVER
    sheet = load(f"water-{frame}")
    for x, y in RIVER:
        mask = sum(bit for bit, cx, cy in ((1, x, y), (2, x + 1, y), (4, x, y + 1), (8, x + 1, y + 1))
                   if all(wet((cx - dx, cy - dy)) for dx in (0, 1) for dy in (0, 1)))
        if mask:
            c.blit(sheet, (x * TILE, y * TILE), (mask * TILE, (y % 4 * 4 + x % 4) * TILE, TILE, TILE))
    for name, x, y in IN_THE_RIVER:
        c.blit(load(f"{name}{frame}" if name.endswith("-") else name), (x, y))
    return c


def job(what):
    pygame.display.init()
    pygame.display.set_mode((1, 1), pygame.HIDDEN)
    return pygame.image.tobytes({"ground": paint_ground, "mountain": paint_mountain, "woods": paint_woods}[what](), "RGBA")


def paint():
    names = ("ground", "mountain", "woods")
    with ProcessPoolExecutor(3) as pool:
        ground, mountain, woods = (pygame.image.frombytes(data, (W, len(data) // W // 4), "RGBA") for data in pool.map(job, names))
    ground.blit(mountain, (0, 0))
    from mill_road_landscape import dress
    dress(ground)
    crop = (0, 0, M.WIDTH * TILE, H)
    for f in range(FRAMES):
        pygame.image.save(river(f).subsurface(crop), str(OUT / f"water-{f}.png"))
    for name, top in (("ground", 0), ("floor", H)):
        whole = ground.copy()
        whole.blit(woods, (0, 0), (0, top, W, H))
        pygame.image.save(whole.subsurface(crop).convert(24), str(OUT / f"{name}.png"))


# --- what stands on it --------------------------------------------------------------------------------------------------------
def beacon(lit):
    """The beacon halfway along the road, round like the mill it was put up for: two steps, a shaft that draws in as it goes
    up, a glass in a brass cage, and a cone of slates on that."""
    w, h = 44, 78
    s, cx = surface(w, h), w / 2
    stone = lambda tone, seed: lambda a, v, light, x, y: PD.courses(a, v, light, seed, tone, x, y)
    pale = lambda a, d, light, x, y: ramp(PD.STONE, 3.2 + light * 2.2 + (d > .9) * .7 + (noise(x // 3, y, 802) - .5) * .5)
    for y in range(h - 10, h):
        for x in range(w):
            if hypot((x - 26) / 18, (y - h + 5) / 5) <= 1:
                put(s, x, y, (*SHADE, 100))
    for half, foot, seed in ((19, h - 6, 801), (14.5, h - 12, 803)):          # two steps round it
        PR.drum(s, cx, foot - 6, foot, half, stone(3.8, seed))
        PR.disc(s, cx, foot - 6, half, pale)
    PR.shade_under(s, cx, h - 18, 11.5, SHADE, ((0, .4), (1, .3), (2, .15)))
    PR.drum(s, cx, 36, h - 19, lambda y: 7.4 + (y - 36) / 23 * 3.6, stone(4.0, 805))      # the shaft
    PR.drum(s, cx, 33, 35, 12.5, lambda a, v, light, x, y: ramp(PD.STONE, 1.6 + light * 3.2 - (v > 34.5) * 1.2 - (int(a) % 8 == 0) * .7))
    PR.disc(s, cx, 33, 12.5, pale)                                            # the slab the lamp stands on, and its shade
    PR.shade_under(s, cx, 36, 8, SHADE, ((0, .45), (1, .25)))

    def glass(a, v, light, x, y):
        turn = a / 9
        rib = min(abs(turn - r) for r in (-.5, .5)) < .1 or abs(turn) > 1.12
        if rib or v < 18 or v > 31.4:
            return ramp(PD.BRASS, .9 + light * 3.2 - (v > 32) * .8)
        if lit:
            return ramp(STONE_LIGHT, 4.7 - hypot((x + .5 - cx) * 1.1, (y + .5 - 27) * .8) * .42)
        if -.42 < turn < -.1 and v < 25 - turn * 8:                           # the sky in it
            return ramp(PD.GLASS, 1.6 - (v - 18) * .12)
        return mix((20, 24, 36), PD.GLASS[0], light * .62)

    PR.drum(s, cx, 16, 32, 9, glass)                                          # the lamp
    for y in range(21, 35) if lit else ():                                    # and the stone, back where it goes
        half = min(y - 20, (35 - y) * .8, 4)
        for x in range(round(cx - half), round(cx + half)):
            put(s, x, y, (*ramp(STONE_LIGHT, 4.4 - (x - cx + 3) * .3), 255))
    PR.shade_under(s, cx, 17, 9, SHADE, ((0, .4), (1, .2)))
    PR.cone(s, cx, 4, 15, 14, lambda a, t, light, x, y: PD.slates(a, t, light, x, y, 5, 809), bell=1.15)      # its cap
    for x in range(int(cx) - 13, int(cx) + 13):
        put(s, x, int(15 + PR.dip(x + .5 - cx, 14)) + 1, (*PD.SLATES[0], 255))
    for y in range(1, 6):                                                     # and a finial
        put(s, 21, y, (*PD.BRASS[4 if y == 3 else 3], 255))
        put(s, 22, y, (*PD.BRASS[1], 255))
    put(s, 20, 3, (*PD.BRASS[3], 255))
    put(s, 23, 3, (*PD.BRASS[1], 255))
    T.soft_outline(s, (44, 40, 48))
    return s


def light(w, h, colour, strong):
    """Light on the ground, to be laid over it."""
    s = surface(w, h)
    for y in range(h):
        for x in range(w):
            d = hypot((x + .5 - w / 2) / (w / 2), (y + .5 - h / 2) / (h / 2))
            if d < 1:
                s.set_at((x, y), (*colour, round(strong * (1 - d) ** 1.4)))
    return s


def lamp(frame=None, inks=LAMPLIGHT):
    """A road lamp: an oak post in a stone foot, and a lantern on it no wider than whoever lights it. It burns gold if somebody
    has filled it, and blue if it only has its light off the beacon."""
    s = surface(16, 34)
    for x in range(3, 15):
        for y in (31, 32, 33):
            if hypot((x - 9.5) / 4.6, (y - 32) / 1.6) <= 1:
                put(s, x, y, (*SHADE, 95))
    for y in range(17, 31):
        for x, tone in ((7, 3.3), (8, 2.4), (9, 1.3)):
            put(s, x, y, (*ramp(PD.OAK, tone + (noise(x, y // 3, 841) - .5) * .8), 255))
    for y in range(27, 32):
        half = 2 if y < 29 else 3
        for x in range(8 - half, 9 + half):
            put(s, x, y, (*ramp(PD.STONE, 4.2 - (x - 5) * .32 - (y - 27) * .3 + (noise(x // 2, y // 2, 842) - .5)), 255))
    for y, half in ((4, 0), (5, 1), (6, 2), (7, 3), (15, 3), (16, 2), (17, 1)):      # its slate cap, and the iron it sits in
        for x in range(8 - half, 9 + half):
            put(s, x, y, (*ramp(SLATE, 3.8 - (x - 5) * .34 - (y in (7, 16)) * .8), 255))
    sway = 0 if frame is None else sin(frame * 2.1) * .5
    for y in range(8, 15):
        for x in range(5, 12):
            if x in (5, 11):
                c = ramp(SLATE, 3.2 if x == 5 else 1.6)
            elif frame is None:
                c = ramp(DARK_GLASS, 2.2 - (x - 6) * .3 - (y - 8) * .08 + (x + y == 16) * 1.4)
            else:
                c = ramp(inks, 4.3 - hypot((x - 8 - sway) * 1.25, (y - 11.6 - (frame % 3) * .3) * .75) * 1.15)
            put(s, x, y, (*c, 255))
    T.soft_outline(s, (58, 50, 54))
    return s


def watchtower():
    """What is left of it: the bottom of a round tower, open at the top so that the far side of it shows inside, and the rest
    lying where it fell."""
    w, h = 84, 70
    s, cx = surface(w, h), 26                                                 # (its door is over the middle of a tile)
    for y in range(h - 13, h):
        for x in range(w):
            if hypot((x - 35) / 31, (y - h + 7) / 7) <= 1:
                put(s, x, y, (*SHADE, 110))
    foot, half = h - 7, lambda y: 19.6 + (y - 20) / 43 * 2.6

    def top(turn):
        """Where the wall ends, this far round it: highest at the back, and broken down on the right."""
        return 25 + (noise(int(turn * 5 + 40), 1, 821) - .5) * 9 + max(0, sin(turn)) ** 2 * 15 - (cos(turn) < 0) * 4

    for x in range(w):
        dx = x + .5 - cx
        if abs(dx) > 21:
            continue
        side = asin(dx / 21)
        back, front = top(pi - side), top(side)
        for y in range(h):                                                    # the far side, from within, and what it's like in there
            deep = y - back + PR.dip(dx, 21)
            if 0 <= deep and y < front + PR.dip(dx, 21) + 2:
                colour = PD.courses(-dx, y + 3, .35 + (dx > 0) * .3, 824, 3.0, x, y)
                put(s, x, y, (*(ramp(PD.STONE, 5.0) if deep < 1.5 else mix(colour, SHADE, min(.75, .25 + deep * .035))), 255))
        for y in range(h):                                                    # and this side, from without
            v = y - PR.dip(dx, half(y))
            if front <= v <= foot:
                put(s, x, y, (*(ramp(PD.STONE, 5.6 - (dx > 8)) if v < front + 2 else PD.courses(PR.around(dx, half(v)), v, PR.light(dx / half(v)), 822, 4.0, x, y)), 255))
    PR.drum(s, cx, foot - 6, foot, 23, lambda a, v, light, x, y: PD.courses(a, v, light, 827, 3.9, x, y) if v > foot - 5 else ramp(PD.STONE, 3.0 + light * 3))
    PD.doorway(s, cx, h, 830, dark=True)
    for n in range(17):                                                       # the top of it, in the grass
        r = 2.2 + noise(n, 1, 823) * 3.6
        px, py = 53 + noise(n, 2, 823) * 18, h - 7 - noise(n, 3, 823) * 17 * (1 - (n % 3) * .2)
        for y in range(int(py - r), int(py + r) + 3):
            for x in range(int(px - r), int(px + r) + 3):
                if hypot((x + .5 - px) / r, (y + .5 - py) / (r * .8)) + (noise(x // 2, y // 2, 824 + n) - .5) * .2 <= 1:
                    put(s, x, y, (*ramp(PD.STONE, 4.2 - (x - px) / r * 1.3 - (y - py) / r * 1.4 + (noise(x, y, 825) - .5) * .5), 255))
                elif hypot((x - 1 - px) / r, (y - 2 - py) / (r * .8)) <= 1 and 0 <= x < w and 0 <= y < h and not s.get_at((x, y))[3]:
                    put(s, x, y, (*SHADE, 100))
    for n in range(70):                                                       # ivy
        a = noise(n, 1, 826)
        x, y = round(9 + (noise(n, 2, 826) - .5) * 11), h - 7 - int(a * a * 32)
        for dx, dy, tone in ((0, 0, 3), (1, 0, 2), (0, 1, 1)):
            if s.get_at((max(0, min(w - 1, x + dx)), min(h - 1, y + dy)))[3] == 255:
                put(s, x + dx, y + dy, (*ramp(PD.GORSE, tone * .9), 255))
    T.soft_outline(s, (44, 40, 48))
    return s


def shard():
    """The piece of blue stone the beacon burns."""
    s = surface(11, 11)
    for y in range(2, 10):
        half = min(y - 1, (10 - y) * 1.1, 3.2)
        for x in range(round(5.5 - half), round(5.5 + half)):
            put(s, x, y, (*ramp(STONE_LIGHT, 4.2 - (x - 3) * .55 - (y - 2) * .12), 255))
    T.soft_outline(s, (30, 34, 52))
    return s


def print_(way):
    """Where one of Harrow's feet has been: a pad and four toes, pressed into the ground. way: the way he was going."""
    turn = {"up": lambda x, y: (x, y), "left": lambda x, y: (-y, x), "down": lambda x, y: (-x, -y), "right": lambda x, y: (y, -x)}[way]
    s = surface(11, 11)
    for v in range(11):
        for u in range(11):
            x, y = turn(u - 5, v - 5)
            pad = hypot(x / 2.7, (y - 1.6) / 2.1)
            toe = min(hypot((x - tx) / 1.15, (y - ty) / 1.35) for tx, ty in ((-3.6, -1.4), (-1.4, -3.4), (1.4, -3.4), (3.6, -1.4)))
            if min(pad, toe) <= 1:
                s.set_at((u, v), (40, 30, 26, 205 if pad <= .75 or toe <= .6 else 160))
    for v in range(1, 11):                                                    # the lip the light catches, on the far side of it
        for u in range(1, 11):
            if not s.get_at((u, v))[3] and s.get_at((u - 1, v - 1))[3] >= 96 and s.get_at((u - 1, v - 1))[0] == 40:
                s.set_at((u, v), (232, 214, 168, 84))
    return s


def cobbs_cart():
    """Cobb's cart, once it has its other wheel back: what he sells stands along the inside of it."""
    s, load = surface(44, 42), lambda x, name, y: s.blit(from_town(name), (x, y))
    load(4, "crate", 6)
    load(26, "sacks", 5)
    load(16, "barrel", 6)
    s.blit(PD.cart(broken=True, wheels=(12, 30)), (0, 10))
    return s


def bare_wagon():
    """The one that was lost, down on its belly, with the last of its wheels gone back up the road."""
    s = surface(44, 32)
    s.blit(pygame.transform.flip(PD.cart(broken=True, wheels=()), True, False), (0, 5))
    return s


def glass_icon():
    """What the mill gives for all ten: the chip out of the first of the lamps, in its brass claw, on a cord."""
    s, brass = I.blank(), ((74, 48, 30), (124, 84, 40), (176, 128, 58), (222, 178, 92), (250, 226, 156))
    for i in range(90):                                                       # the cord it hangs by
        t = i / 89 * 2 * pi
        s.set_at((round(15.5 + 6.5 * sin(t)), round(8 - 5.4 * cos(t))), ((150, 104, 66, 255), (104, 66, 46, 255))[i // 4 % 2])
    for y in range(12, 30):
        half = min((y - 11) * 1.15, (30 - y) * .9, 6.2)
        for x in range(32):
            if abs(x + .5 - 16) <= half:
                facet = 1.1 if x < 13 else 0 if x < 18 else -1
                s.set_at((x, y), (*ramp(STONE_LIGHT, 2.7 + facet - (y - 20) * .07 + (12 <= x <= 13 and 16 < y < 23) * 1.2), 255))
    for y in range(11, 15):                                                   # the claw: a cap, and an arm down either side
        for x in range(12 - (y > 12), 20 + (y > 12)):
            s.set_at((x, y), (*ramp(brass, 3.6 - (x - 11) * .28 - (y - 11) * .3), 255))
    for y in range(15, 22):
        for x in (9 + (y < 17), 10 + (y < 17), 21 - (y < 17), 22 - (y < 17)):
            s.set_at((x, y), (*ramp(brass, 3.2 - (x > 16) * 1.4 - (y - 15) * .1), 255))
    return I.outline(s)


def sounds():
    """What a lamp catches with: ten notes going up, one for each that is lit. They are the notes of the drowned bells of
    Velakanta (prepare_city.py) and the ones between; and the beacon, which has all of them in it."""
    from prepare_gates import write
    audio = ASSETS / "audio"
    notes = (293.66, 329.63, 369.99, 440.0, 493.88, 587.33, 659.26, 739.99, 880.0, 987.77)
    glass = ((1, .5, 2.6), (2, .16, 3.8), (3.01, .10, 6), (5.4, .05, 12))
    chime = lambda note, t: sum(loud * exp(-t * fall) * sin(2 * pi * note * ratio * t) for ratio, loud, fall in glass) * min(1, t * 180)
    for n, note in enumerate(notes):
        write(audio / f"lamp-{n}.wav", 1.6, lambda t, note=note: chime(note, t) * min(1, (1.6 - t) * 5))
    low = lambda t: (sin(2 * pi * 146.83 * t) * .30 + sin(2 * pi * 220 * t) * .16 + sin(2 * pi * 293.66 * t) * .12) * min(1, t / .5) * min(1, max(0, 3.4 - t) / 1.6)
    write(audio / "beacon-wakes.wav", 3.4, lambda t: low(t) + sum(chime(note, t - at) * .42 for at, note in ((.12, 293.66), (.2, 440.0), (.28, 739.99)) if t > at))


def from_town(name):
    """A piece off the streets of Windehus."""
    boxes = json.loads((ASSETS / "town" / "tileset.json").read_text())
    return pygame.image.load(str(ASSETS / "town" / "tileset.png")).convert_alpha().subsurface(boxes.get("pieces", boxes)[name]).copy()


def pieces():
    cart = lambda name: pygame.image.load(str(ASSETS / "drovers" / f"{name}.png")).convert_alpha()
    return {"beacon": beacon(False), "beacon-lit": beacon(True), "beacon-light": light(190, 150, (120, 200, 240), 96),
            "lamp": lamp(), **{f"lamp-{n}": lamp(n) for n in range(6)}, "lamp-light": light(92, 66, (255, 186, 84), 92),
            **{f"lamp-blue-{n}": lamp(n, STONELIGHT) for n in range(6)}, "lamp-light-blue": light(92, 66, (120, 200, 240), 84),
            "stone-light": light(86, 60, (110, 196, 240), 110), "watchtower": watchtower(), "shard": shard(),
            **{f"print-{way}": print_(way) for way in ("up", "left", "down", "right")}, "cart-mended": cobbs_cart(), "wagon-bare": bare_wagon(),
            "cart": cart("cart-broken"), "wagon": pygame.transform.flip(cart("cart-broken"), True, False),
            "west-gate": PD.fence_side(24), "hedge": from_town("hedge-solo"),
            **{f"stair-gate-{n}": from_town(f"yard-gate-{n}") for n in range(4)},
            **{name: from_town(name) for name in ("signpost", "haystack", "gatepost", "crates", "barrel", "sacks", "crate")}}


# --- its animals ----------------------------------------------------------------------------------------------------------------
def dyed(picture, change):
    """A coat of another colour: change(luminance 0..1, which part) gives the ink."""
    out = picture.copy()
    for y in range(out.get_height()):
        for x in range(out.get_width()):
            r, g, b, a = out.get_at((x, y))
            if a and (ink := change(r, g, b)):
                out.set_at((x, y), (*ink, a))
    return out


def bright(r, g, b):
    return (r * .3 + g * .59 + b * .11) / 255


def by_light(inks, value, low=.12, high=.85):
    return ramp(inks, (value - low) / (high - low) * (len(inks) - 1))


def wolf(coat, mane, dark=(.09, .1, .55), pale=(.14, .66)):
    """The mane and the tail are the red of it, and the rest is coat. dark, pale: how light its edge is, and each of those from
    end to end, in the picture it is cut from."""
    def change(r, g, b):
        v = bright(r, g, b)
        if v < dark[0] or v > .8:                           # its edge, and its teeth
            return None
        if r > b + 40:
            return by_light(mane, v, *pale)
        return by_light(coat, v, *dark[1:])
    return change


def ram(wool, horn):
    def change(r, g, b):
        v = bright(r, g, b)
        if v < .09:
            return None
        if r > 150 and b < 110 and r > g + 18:              # the horns are gold
            return by_light(horn, v, .3, .85)
        return by_light(wool, v, .12, .8)
    return change


def hornet(body, wing):
    def change(r, g, b):
        v = bright(r, g, b)
        if v < .09:
            return None
        return by_light(wing if v > .62 else body, v, .62 if v > .62 else .12, .95 if v > .62 else .62)
    return change


SORREL = wolf(((40, 26, 30), (74, 46, 42), (112, 72, 54), (150, 104, 74), (190, 144, 104)),
              ((78, 34, 22), (134, 62, 30), (186, 100, 44), (222, 148, 74), (244, 196, 124)))
HOWLER = wolf(((26, 28, 38), (46, 48, 60), (70, 72, 84), (102, 102, 110), (140, 138, 140)),
              ((92, 70, 38), (142, 110, 54), (188, 154, 78), (222, 194, 116), (244, 226, 166)))
# Harrow is grey, all of him, and has gone white along the top. He is cut from a bigger picture than the others, and a darker one.
GRIZZLED = wolf(((34, 36, 48), (60, 64, 78), (90, 96, 110), (126, 132, 146), (168, 174, 184)),
                ((62, 66, 82), (102, 110, 126), (146, 154, 168), (190, 198, 208), (232, 238, 242)), (.05, .06, .36), (.1, .5))
BRACKEN = ram(((52, 30, 26), (92, 52, 36), (134, 80, 48), (172, 114, 68), (212, 160, 106), (236, 200, 152)),
              ((88, 74, 58), (146, 128, 100), (200, 184, 150), (236, 226, 200)))
MILLSTONE = ram(((34, 38, 50), (62, 68, 82), (94, 102, 116), (130, 138, 150), (170, 178, 186), (212, 218, 222)),
                ((42, 34, 40), (76, 60, 58), (116, 92, 80), (160, 132, 110)))
THISTLE = hornet(((34, 40, 30), (62, 84, 44), (104, 126, 54), (150, 92, 156), (196, 130, 200)), ((180, 206, 196), (226, 242, 236)))
CHAFF = hornet(((54, 34, 26), (104, 64, 36), (164, 112, 54), (212, 168, 90), (240, 212, 146)), ((226, 214, 178), (250, 244, 222)))
COATS = {                      # new picture: (the one it is cut from, the name of its other frames, the coat)
    "thistle-hornet": ("cinder-hornet-wild", "wings", THISTLE), "chaff-hornet": ("cinder-hornet-wild", "wings", CHAFF),
    "sorrel-wolf": ("ashmane-wolf-wild", "prowl", SORREL), "hedge-howler": ("ashmane-wolf-wild", "prowl", HOWLER),
    "bracken-ram": ("torshield-ram-wild", "stride", BRACKEN), "millstone-ram": ("torshield-ram-wild", "stride", MILLSTONE),
    "harrow": ("ashmane-wolf", "prowl", GRIZZLED)}


def foes():
    load = lambda name: pygame.image.load(str(BATTLE / f"{name}.png")).convert_alpha()
    out = {}
    for name, (old, tail, change) in COATS.items():
        out[f"{name}"] = dyed(load(old), change)
        out[f"{name}-{tail}"] = dyed(load(f"{old}-{tail}"), change)
    return out


def asleep(breath, stone=False):
    """Harrow lying down, with the grass he has pushed up in front of him. breath: 0 or 1 px of it. stone: he is curled round it,
    and has been for weeks: there are things growing on him."""
    body = dyed(pygame.image.load(str(BATTLE / "ashmane-wolf.png")).convert_alpha(), GRIZZLED)
    w, h = 66, 40
    s = surface(w, h)
    s.blit(body, (3, 6 - breath), (0, 4, 60, 28 + breath))                     # his legs are under him
    if stone:
        s.blit(shard(), (33, 25))
        for x, y, tall in ((23, 16, 5), (25, 15, 6), (27, 15, 4), (40, 11, 5), (42, 12, 4), (11, 19, 4)):
            for k in range(tall):
                put(s, x + (k > 2) * (1 if x % 2 else -1), y - k - breath, (*ramp(GRASS, 1.2 + k * .7), 255))
        for x, y in ((26, 9), (41, 7)):                                        # a daisy, and another
            for dx, dy, ink in ((0, 0, (240, 196, 72)), (-1, 0, SNOW[3]), (1, 0, SNOW[3]), (0, -1, SNOW[3]), (0, 1, SNOW[1])):
                put(s, x + dx, y + dy - breath, (*ink, 255))
    for i in range(0, w, 2):
        lean, tall = (noise(i, 1, 861) - .5) * 4, 7 + int(noise(i, 2, 861) * 4) + int(abs(i - w / 2) * .06) - 3 * (stone and 31 < i < 46)
        for k in range(tall):
            x, y = round(i + lean * (k / tall) ** 2), h - 1 - k
            put(s, x, y, (*ramp(GRASS, .4 + k / tall * 3 + noise(i, 3, 861)), 255))
    return s


FIELD_BEASTS = {"sorrel-wolf": "prowl", "thistle-hornet": "wings", "millstone-ram": "stride", "hedge-howler": "prowl", "harrow": "prowl"}


def in_the_field(name, tail, animals):
    """An animal to stand on the road: at rest and three beats of it, facing right, and the same again facing left."""
    still, moves = animals[name], animals[f"{name}-{tail}"]
    w, h = still.get_size()
    s = surface(w * 8, h)
    for n in range(4):
        frame = still if not n else moves.subsurface(((n - 1) * w, 0, w, h))
        s.blit(frame, (n * w, 0))
        s.blit(pygame.transform.flip(frame, True, False), ((n + 4) * w, 0))
    return s


HEADS = {"harrow": (37, 16), "wolf": (22, 6), "howler": (22, 6), "ram": (18, 1), "hornet": (8, 1)}      # where one is in its picture


def face(name, animal):
    """Its head, for the battle's turn order."""
    s = pygame.Surface((22, 22))
    s.fill((0, 126, 128))
    x, y = HEADS[name.split("-")[-1]]
    s.blit(animal, (0, 0), (x, y, 22, 22))
    return s


def main(what=""):
    pygame.display.init()
    pygame.display.set_mode((1, 1), pygame.HIDDEN)
    OUT.mkdir(parents=True, exist_ok=True)
    if not what:
        paint()
    if what in ("", "sounds"):
        sounds()
    if what in ("", "props"):
        for name, picture in pieces().items():
            pygame.image.save(picture, str(OUT / f"{name}.png"))
        pygame.image.save(glass_icon(), str(ASSETS / "items" / "accessories" / "lamplighters_glass.png"))
    if what in ("", "foes"):
        import prepare_mill_walkers
        prepare_mill_walkers.build()
        animals = foes()
        for name, picture in animals.items():
            pygame.image.save(picture, str(BATTLE / f"{name}.png"))
        for breath in (0, 1):
            pygame.image.save(asleep(breath, True), str(OUT / f"harrow-asleep-{breath}.png"))
            pygame.image.save(asleep(breath), str(OUT / f"harrow-warm-{breath}.png"))
        for name, tail in FIELD_BEASTS.items():
            pygame.image.save(in_the_field(name, tail, animals), str(OUT / f"beast-{name}.png"))
        for name, picture in animals.items():
            if name.split("-")[-1] in HEADS:
                pygame.image.save(face(name, picture), str(ASSETS / "portraits" / "cast" / f"{name.replace('-', ' ')}-22.png"))


if __name__ == "__main__":
    main(*sys.argv[1:])
