"""Draw the woods round the Sunrest fields (woods.py) as one see-through picture laid over the field.

    python prepare_woods.py                 writes assets/woods/cover.png

The field's own tiles stay underneath; the cover holds only what stands on them, at native size
(64 x 40 tiles), and the game zooms it by SCALE:
    - the wood itself: a roof of dark needles over every T tile, broken at its edges into the
      tips and skirts of the trees, and pines standing in it back to front, the deeper ones darker,
      so it reads as a wood the party could never push into. Along the top their tips stand up in
      front of the cliffs; where the river runs out through the trees, boughs hang over its banks;
    - the shade the trees throw on the grass beside them, to the lower right like everything else;
    - the old trail east: a faint track worn into the grass, starting a little way off the road so
      it never reads as the road itself, running on under the trees into the dark;
    - the pine fallen across it, and the waystone at the fork that points the way to Windehus.
The pines are Windehus's own (prepare_town_tiles.pine), in its three greens. Light comes from the
top left. Nothing solid is drawn on a tile the party can walk (the track is ground, not solid).
"""
from collections import deque
from math import hypot, pi, sin, cos
from pathlib import Path
import random

import pygame

import prepare_town_tiles as T
import woods as M
from river import RIVER

TILE = 16
COLS, ROWS = len(M.WOODS_MAP[0]), len(M.WOODS_MAP)
W, H = COLS * TILE, ROWS * TILE
CLIFF_ROWS = 3                         # the cliffs along the top: the wood runs right up to them
ROOT = Path(__file__).resolve().parent
OUT = ROOT / "assets" / "woods"
DEEP, FIR, MOSS = T.PINES["deep"], T.PINES["fir"], T.PINES["moss"]
GREENS = {"deep": DEEP, "fir": FIR, "moss": MOSS}
SHADE = (12, 18, 10)
# Bark gone grey where a fallen pine has lain out in the weather, and the rust of its dead needles.
DRIFTWOOD = ((44, 40, 38), (68, 62, 56), (96, 88, 78), (126, 116, 100), (156, 146, 126), (184, 176, 156))
RUST = ((70, 38, 22), (104, 58, 30), (138, 82, 40), (170, 108, 54))
TRACK_GAP = 2                           # grass tiles between the road and the start of the track
BANK = 8                                # how far boughs lean out over a river bank, in px


def wooded(x, y):
    """Under the trees: a T tile, or past the field's edge beside one, or the cliffs above one."""
    if y < CLIFF_ROWS:
        return wooded(x, CLIFF_ROWS)
    x, y = max(0, min(COLS - 1, x)), min(ROWS - 1, y)
    return (x, y) in M.WOODS


def solid_allowed(x, y):
    """Where something solid may be drawn: anywhere the party cannot walk that belongs to the
    woods (trees, the trail under them, the fallen pine, the waystone, the cliffs above the trees)."""
    if y < CLIFF_ROWS:
        return wooded(x, y)
    if x < 0 or x >= COLS or y >= ROWS:
        return True                                              # off the picture anyway
    return (x, y) in M.BLOCKED


def wave(x, seed, amp=1.0):
    """A smooth, irregular line: never the same bump twice."""
    return amp * (.55 * sin(x * .37 + seed) + .3 * sin(x * .151 + seed * 2.7) + .15 * sin(x * .83 + seed * .4))


def depth():
    """How many tiles each wood tile lies from the open field."""
    far = {t: 99 for t in M.WOODS}
    queue = deque()
    for x, y in M.WOODS:
        if any((x + dx, y + dy) not in M.WOODS and 0 <= x + dx < COLS and CLIFF_ROWS <= y + dy < ROWS
               for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            far[x, y] = 1
            queue.append((x, y))
    while queue:
        x, y = queue.popleft()
        for t in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if t in far and far[t] > far[x, y] + 1:
                far[t] = far[x, y] + 1
                queue.append(t)
    return far


def needles(x, y):
    """The wood's roof seen from above: dark sprays of needles with a few lit tips."""
    blob = T.noise(x // 3, y // 3, 7) * .6 + T.noise(x // 2, y // 2, 8) * .4
    spray = (y + wave(x, 3.0, 1.5)) % 4 < 1.2
    return 1.0 + blob * 1.6 + (.7 if spray else 0) - (.5 if T.noise(x, y, 9) > .86 else 0)


def roof(cover, far):
    """Fill every wood tile with the roof of needles, open at its edges into tips and skirts."""
    def bank(x, y, toward):
        """A river tile whose bank on the side `toward` the wood is covered by it."""
        return (x, y) in RIVER and toward in bank_reach(x, y)

    for tx, ty in M.WOODS:
        # The roof runs on over a river bank beside it; its ragged edge is at the water instead.
        open_up = not wooded(tx, ty - 1) and not bank(tx, ty - 1, (0, 1))
        open_down = not wooded(tx, ty + 1)
        open_left = not wooded(tx - 1, ty) and not bank(tx - 1, ty, (1, 0))
        open_right = not wooded(tx + 1, ty) and not bank(tx + 1, ty, (-1, 0))
        greens = (DEEP, DEEP, FIR, DEEP, MOSS)[(tx * 7 + ty * 3) % 5]
        for v in range(TILE):
            for u in range(TILE):
                x, y = tx * TILE + u, ty * TILE + v
                # Edges: crowns along the top, a skirt over the trunks at the foot, ragged sides.
                if open_up and v < 6 + wave(x, 1.3, 2.5) + T.noise(x, ty, 11) * 1.5:
                    continue
                if open_down and v > 9 + wave(x, 2.1, 1.2) + T.noise(x // 2, ty, 12) * 2:
                    continue
                teeth = 3 + wave(y, tx * .7, 2.2) + T.noise(tx, y // 2, 13) * 1.5
                if open_left and u < teeth or open_right and u > TILE - 1 - teeth:
                    continue
                tone = needles(x, y)
                if open_up and v < 9:
                    tone += 1.0                                  # the crowns catch the light
                if open_left and u < 7:
                    tone += .9                                   # lit on the left, like everything
                if open_right and u > 9 or open_down and v > 6:
                    tone -= .6
                tone -= min(1.0, max(0, far.get((tx, ty), 1) - 2) * .25)
                cover.set_at((x, y), T.ramp(greens, tone))
        if ty == CLIFF_ROWS:                # up against the cliffs, the needles end in tips on the rock
            for u in range(TILE):
                x = tx * TILE + u
                a = x + round(T.noise(x // 9, 3, 63) * 5)
                tips = 1 + 5 * (1 - abs((a % 9) - 4.5) / 4.5) + T.noise(x, 2, 64) * 1.5
                for v in range(int(tips)):
                    y = CLIFF_ROWS * TILE - 1 - v
                    if not cover.get_at((x, y))[3]:
                        cover.set_at((x, y), T.ramp(greens, needles(x, y) + (1.0 if v > tips - 3 else .3)))


def pine_pool():
    """Each pine picture with the pixels round its edge, which are all that need checking for
    where it may stand."""
    pool = {}
    for tiers in (3, 4, 5):
        for name, greens in GREENS.items():
            for seed in range(3):
                tree = T.pine(tiers, greens, seed=seed * 5 + tiers)
                w, h = tree.get_size()
                filled = lambda x, y: 0 <= x < w and 0 <= y < h and tree.get_at((x, y))[3] > 0
                outline = [(x, y) for y in range(h) for x in range(w) if filled(x, y)
                           and not all(filled(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
                pool[tiers, name, seed] = (tree, outline)
    return pool


def bank_reach(tx, ty):
    """For a river tile beside the woods: {side: True} for each side the woods are on."""
    return [(dx, dy) for dx, dy in ((-1, 0), (1, 0), (0, 1)) if (tx + dx, ty + dy) in M.WOODS]


def standing_ground():
    """Every pixel a pine may cover: the woods (and the cliffs just above them), and the half of
    the river's bank next to the woods, where boughs lean out over it. Never the open field, the
    trail under the trees, or the water itself."""
    ok = bytearray(W * H)
    for ty in range(CLIFF_ROWS - 1, ROWS):
        for tx in range(COLS):
            sides = bank_reach(tx, ty) if (tx, ty) in RIVER else []
            if not (wooded(tx, ty) or sides):
                continue
            for v in range(TILE):
                for u in range(TILE):
                    if sides and not wooded(tx, ty):
                        reach = {(-1, 0): u, (1, 0): TILE - 1 - u, (0, 1): TILE - 1 - v}
                        if min(reach[side] for side in sides) >= BANK:
                            continue
                    ok[(ty * TILE + v) * W + tx * TILE + u] = 1
    return ok


def place_pines(pool):
    """Pines in the wood, each wholly over ground they may stand on, staggered and nudged a few
    pixels so no two rows line up: [(foot y in px, left x in px, picture key)], back to front."""
    rng = random.Random(4021)
    placed = []
    ground = standing_ground()

    def fits(px, foot_px, key):
        tree, outline = pool[key]
        top = foot_px - tree.get_height()
        for x, y in outline:
            x, y = px + x, top + y
            if 0 <= x < W and y < H and (y < 0 or not ground[y * W + x]):
                return False
        return True

    def lean_x(left, foot):
        """Nudges that take a tree beside the river out over its bank."""
        rows = range(foot - 3, foot + 1)
        right = any((left + 2, y) in RIVER and bank_reach(left + 2, y) for y in rows)
        left_side = any((left - 1, y) in RIVER and bank_reach(left - 1, y) for y in rows)
        return (8, 6) * right + (-8, -6) * left_side

    def lean_y(left, foot):
        """Nudges that lift a tree's crown up over the bank of the river just above the wood."""
        above = any((left + c, y) in RIVER and bank_reach(left + c, y) for c in (0, 1)
                    for y in range(foot - 6, foot - 1))
        return (8, 10, 12) if above else ()       # down just enough that the tip sits on the bank

    def edge(left, foot):
        """A tree whose side faces the open field."""
        return any(not wooded(left + c, foot - r) for c in (-1, 2) for r in range(3))

    for foot in range(CLIFF_ROWS + 1, ROWS + 4):
        used = set()
        # Trees along the wood's edge first, wherever they fit, so no edge is left bare; then the
        # rest of the row, staggered against the row above.
        order = [left for left in range(-1, COLS + 1) if edge(left, foot)]
        order += [left for left in range(-1 + foot % 2, COLS + 1, 2)]
        for left in order:
            on_edge = edge(left, foot)
            if used & {left - 1, left, left + 1} or rng.random() < (.08 if on_edge else .14):
                continue
            name = ("deep", "deep", "fir", "deep", "moss")[(left * 7 + foot * 3 + rng.randrange(5)) % 5]
            nudges = [(rng.randint(-4, 4), -rng.choice((0, 0, 2, 3, 5))) for _ in range(3)] + [(0, 0)]
            leans = [(dx, dy) for dx in lean_x(left, foot) for dy in (0, 4, 7)] + \
                    [(dx, dy) for dx in (0, -3, 3) for dy in lean_y(left, foot)]
            if leans:                       # by the river: lean out over its bank first
                nudges = leans + nudges
            done = False
            for tiers in sorted((3, 4, 5), key=lambda t: (rng.random() + (t == 4) * .5), reverse=True):
                key = (tiers, name, rng.randrange(3))
                for dx, dy in nudges:
                    px, foot_px = left * TILE + dx, (foot + 1) * TILE + dy
                    if fits(px, foot_px, key):
                        placed.append((foot_px, px, key))
                        used |= {left}
                        done = True
                        break
                if done:
                    break
    return sorted(placed)


def draw_pines(cover, far, placed, pool):
    """Draw pines back to front. The deeper in, the darker."""
    for foot_px, px, key in placed:
        tree = pool[key][0].copy()
        col, row = (px + TILE) // TILE, (foot_px - 1) // TILE
        inside = far.get((max(0, min(COLS - 1, col)), min(ROWS - 1, max(CLIFF_ROWS, row))), 1)
        shade = 1.0 - min(.42, max(0, inside - 1) * .11)
        if shade < 1:
            level = round(255 * shade)
            tree.fill((level, level, level), special_flags=pygame.BLEND_RGB_MULT)
        cover.blit(tree, (px, foot_px - tree.get_height()))


def river_banks(cover):
    """Where the river runs out through the woods, the woods' undergrowth covers its bank on their
    side, ending raggedly at the water, so no strip of bank reads as a way out. The pines leaning
    out over it are drawn on top."""
    for tx, ty in RIVER:
        sides = bank_reach(tx, ty)
        if not sides:
            continue
        greens = (DEEP, DEEP, FIR, DEEP, MOSS)[(tx * 7 + ty * 3) % 5]
        for v in range(TILE):
            for u in range(TILE):
                x, y = tx * TILE + u, ty * TILE + v
                reach = {(-1, 0): u, (1, 0): TILE - 1 - u, (0, 1): TILE - 1 - v}
                along = {(-1, 0): y, (1, 0): y, (0, 1): x}
                for side in sides:
                    a = along[side] + round(T.noise(along[side] // 9, tx + ty, 62) * 5)
                    tip = abs((a % 9) - 4.5) / 4.5                  # the pointed tips of the boughs
                    limit = BANK - 5 + 5 * (1 - tip) + T.noise(along[side], ty, 61) * 1.5
                    if reach[side] < limit:
                        tone = needles(x, y) + (1.0 if reach[side] > limit - 3 else 0)   # lit tips at the water
                        cover.set_at((x, y), T.ramp(greens, tone))
                        break


def track_mask():
    """The trail's worn ground: {(x, y): how worn, 0..1}, starting TRACK_GAP tiles off the road,
    narrow and broken by grass, so it reads as an old footpath and never as the road."""
    tiles = sorted(M.TRAIL | M.TRAIL_UNDER_TREES | ({M.FALLEN_PINE} if M.FALLEN_PINE else set()))
    if not tiles:
        return {}
    start = (min(tiles)[0] + TRACK_GAP) * TILE
    worn = {}
    for tx, ty in tiles:
        for v in range(TILE):
            for u in range(TILE):
                x, y = tx * TILE + u, ty * TILE + v
                fade = min(1.0, max(0.0, (x - start) / (2.5 * TILE)))
                middle = ty * TILE + 8 + wave(x, 5.0, 1.4)
                half = 3.2 + wave(x, 8.0, .9)
                off = abs(y + .5 - middle)
                if off > half or T.noise(x, y, 52) > fade:
                    continue
                if T.noise(x // 2, y // 2, 51) > .8 or off > half - 1 and T.noise(x, y, 53) > .55:
                    continue                                     # grass grown back through it
                worn[x, y] = 1.0 - off / (half + 1)
    return worn


def track_colour(road, x, y, worn):
    base = road[(x // TILE + y // TILE) % 2].get_at((x % TILE, y % TILE))[:3]
    return T.mix(base, (58, 66, 34), .35 * (1 - worn))           # its edges blend into the grass


def track(cover, road, worn):
    """The trail in the open: worn ground only, no darkness."""
    for (x, y), how in worn.items():
        if (x // TILE, y // TILE) in M.TRAIL and not cover.get_at((x, y))[3]:
            cover.set_at((x, y), track_colour(road, x, y, how))


def trail_into_dark(cover, road, worn):
    """Past the fallen pine the trail runs on under the trees, into the dark, boughs hanging over
    both its edges."""
    if not M.TRAIL_UNDER_TREES:
        return
    xs = [x for x, _ in M.TRAIL_UNDER_TREES]
    first, last = min(xs), max(xs)
    for tx, ty in M.TRAIL_UNDER_TREES:
        for v in range(TILE):
            for u in range(TILE):
                x, y = tx * TILE + u, ty * TILE + v
                if cover.get_at((x, y))[3] == 255:
                    continue
                t = (x - first * TILE) / max(1, (last + 1 - first) * TILE)
                top = 3 + wave(x, 4.2, 1.6) + T.noise(x // 2, 1, 41) * 1.5
                bottom = 2.5 + wave(x, 6.9, 1.5) + T.noise(x // 2, 2, 42) * 1.5
                if v < top or v > TILE - 1 - bottom:
                    cover.set_at((x, y), T.ramp(DEEP, needles(x, y) - (.6 if v > 8 else 0) - t * .8))
                    continue
                edge = min(v - top, TILE - 1 - bottom - v)
                dark = min(240, 120 + 120 * t + max(0, 3 - edge) * 30)   # deepest under the boughs
                if (x, y) in worn:
                    cover.set_at((x, y), T.mix(track_colour(road, x, y, worn[x, y]), (6, 10, 8), dark / 255))
                else:
                    cover.set_at((x, y), (6, 10, 8, dark))


def fallen_pine(cover):
    """An old pine down across the trail: its root plate torn up and stood on end at the edge of
    the trees to the north, a thick trunk of weathered grey bark lying over the path on a slant,
    its dead crown thrown down into the trees to the south (drawn before them, so they stand over
    it). All of it on blocked tiles: the fallen pine's own and the woods either side."""
    if not M.FALLEN_PINE:
        return
    tx, ty = M.FALLEN_PINE
    s = T.surface(TILE * 4, TILE * 4)
    ox, oy = (tx - 1) * TILE, (ty - 2) * TILE                   # the picture's top-left, in the field
    root, end = (17.0, 21.0), (40.0, 58.0)                       # the trunk, from its foot to its top
    length = hypot(end[0] - root[0], end[1] - root[1])
    ux, uy = (end[0] - root[0]) / length, (end[1] - root[1]) / length
    nx, ny = uy, -ux                                             # across the trunk, toward the light
    # The dead crown first, under the trunk: rusty boughs splayed round its top.
    for k in range(48):
        a = k / 48 * 2 * pi
        spread = 8 + T.noise(k, 0, 71) * 6
        for step in range(int(spread)):
            x, y = end[0] - 4 + cos(a) * step * 1.3, end[1] - 2 + sin(a) * step * .8
            T.put(s, x, y, T.ramp(RUST, 2.8 - step / spread * 1.8 - (k % 3) * .35))
            if step % 2 and step > 2:                             # needles off each bough
                T.put(s, x + sin(a), y - cos(a) * .6, T.ramp(RUST, 1.6 - (k % 2) * .5))
    # The trunk: round and grey, lit on the side toward the light, split by furrows.
    for i in range(int(length) + 1):
        half = 5.6 - 1.8 * i / length
        for w10 in range(-60, 61, 4):
            w = w10 / 10
            if abs(w) > half:
                continue
            x, y = root[0] + ux * i + nx * w, root[1] + uy * i + ny * w
            lit = w / half                                        # 1 on the lit edge, -1 on the shaded
            tone = 2.6 + lit * 1.6 + (T.noise(int(i // 3), int(w), 31) - .5) * .8
            if (i + round(abs(w) * 1.5)) % 7 == 0:
                tone -= 1.2                                       # a furrow in the bark
            T.put(s, round(x), round(y), T.ramp(DRIFTWOOD, tone))
    for i, out, side in ((12, 5, 1), (19, 4, -1), (26, 4, 1)):     # snapped-off branches
        x0, y0 = root[0] + ux * i + nx * side * 5, root[1] + uy * i + ny * side * 5
        for step in range(out):
            T.put(s, round(x0 + nx * side * step + ux * step * .5), round(y0 + ny * side * step), T.ramp(DRIFTWOOD, 1.5 + side * .6))
    # The root plate, torn up and stood on end: a disc of dark earth webbed with roots.
    pcx, pcy = 14.0, 13.0
    for y in range(0, 28):
        for x in range(0, 30):
            d = hypot((x - pcx) / 10.5, (y - pcy) / 9.5)
            if d > 1 - T.noise(x, y, 35) * .1:
                continue
            tone = 3.2 - d * 1.8 - (y - pcy) * .08 - (x - pcx) * .06 + (T.noise(x, y, 33) - .5) * 1.1
            colour = T.ramp(T.CLAY, tone - .6) if T.noise(x // 2, y // 2, 34) > .3 else T.ramp(T.BARK, tone - 1)
            if d > .3 and (abs((x - pcx) * .7 - (y - pcy) * .6) < .6 or abs((x - pcx) * .35 + (y - pcy) * .9) < .6):
                colour = T.ramp(DRIFTWOOD, 1.8 + d)               # roots running out through the earth
            T.put(s, x, y, colour)
    for k in range(10):                                           # root ends reaching past the rim
        a = -pi * 1.05 + k * pi * 1.1 / 9
        for step in range(10, 12):
            T.put(s, pcx + cos(a) * step * 1.1, pcy + sin(a) * step * .95, T.ramp(DRIFTWOOD, 1.4 + (step % 2) * .5))
    T.soft_outline(s)
    # Keep it to its own tiles and the woods either side.
    for y in range(s.get_height()):
        for x in range(s.get_width()):
            if s.get_at((x, y))[3] and not solid_allowed(tx - 1 + x // TILE, ty - 2 + y // TILE):
                s.set_at((x, y), (0, 0, 0, 0))
    # Its shade on the ground first, thrown to the lower right, then the pine itself.
    for y in range(s.get_height()):
        for x in range(s.get_width()):
            if s.get_at((x, y))[3]:
                px, py = ox + x + 3, oy + y + 3
                if 0 <= px < W and 0 <= py < H and solid_allowed(px // TILE, py // TILE):
                    r, g, b, a = cover.get_at((px, py))
                    cover.set_at((px, py), T.mix((r, g, b), SHADE, .55) + (255,) if a == 255 else SHADE + (150,))
    cover.blit(s, (ox, oy))


def waystone(cover):
    """A low waymarker boulder at the fork, on its own tile: grey granite with lichen and a cap of
    moss, an arrow chalked on its face pointing west along the road to Windehus."""
    if not M.WAYSTONE:
        return
    tx, ty = M.WAYSTONE
    s = T.surface(TILE, TILE)
    T.ground_shadow(s, 9, 13.8, 7, 1.8)
    stone = T.RUBBLE[3]
    for y in range(4, 15):
        for x in range(1, 15):
            d = hypot((x + .5 - 8) / 6.6, (y + .5 - 10) / 5.0) + (T.noise(x, y, 84) - .5) * .12
            if d > 1 or y > 13 and d > .8:
                continue
            tone = 3.6 - (x - 1) * .16 - (y - 4) * .1 + (T.noise(x, y, 81) - .5) * .8
            colour = T.ramp(stone, tone)
            if y < 7 + T.noise(x, 0, 85) * 1.5:
                colour = T.ramp(T.MOSS, 1.4 + (T.noise(x, y, 86) - .3) * 1.4)     # moss on its back
            elif T.noise(x // 2 + 3, y // 2, 82) > .8:
                colour = T.ramp(T.LICHEN, 1 + (T.noise(x, y, 83) - .5))
            s.set_at((x, y), colour)
    chalk = (226, 220, 196)
    for x, y in ((4, 10), (5, 9), (5, 11), (6, 8), (6, 12)) + tuple((x, 10) for x in range(5, 12)):
        s.set_at((x, y), chalk)                                   # an arrow, west
    T.soft_outline(s)
    cover.blit(s, (tx * TILE, ty * TILE))


def cast_shade(cover):
    """The trees' shade on the grass beside them: their own outline thrown a few pixels to the
    lower right, soft, so the wood sits on the field instead of being cut out of it."""
    opaque = {(x, y) for y in range((CLIFF_ROWS - 1) * TILE, H) for x in range(W) if cover.get_at((x, y))[3] == 255}
    for y in range(CLIFF_ROWS * TILE, H):
        for x in range(W):
            if (x, y) in opaque or cover.get_at((x, y))[3] or (x // TILE, y // TILE) in M.BLOCKED:
                continue
            if any((x - dx, y - dy) in opaque for dx, dy in ((1, 1), (2, 1), (2, 2))):
                cover.set_at((x, y), SHADE + (88,))
            elif any((x - dx, y - dy) in opaque for dx, dy in ((3, 2), (4, 2), (4, 3))):
                cover.set_at((x, y), SHADE + (44,))


def draw():
    pygame.init()
    cover = pygame.Surface((W, H), pygame.SRCALPHA)
    cover.fill((0, 0, 0, 0))
    road = [pygame.image.load(str(ROOT / "assets" / "grassland" / f"road{i}.png")) for i in range(2)]
    worn = track_mask()
    far = depth()
    track(cover, road, worn)
    trail_into_dark(cover, road, worn)
    roof(cover, far)
    river_banks(cover)
    pool = pine_pool()
    placed = place_pines(pool)
    fallen_row = (M.FALLEN_PINE[1] + 1) * TILE if M.FALLEN_PINE else 0
    draw_pines(cover, far, [p for p in placed if p[0] <= fallen_row], pool)
    fallen_pine(cover)                                            # in front of the trees behind it,
    draw_pines(cover, far, [p for p in placed if p[0] > fallen_row], pool)   # behind those before it
    waystone(cover)
    cast_shade(cover)
    return cover


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    pygame.image.save(draw(), str(OUT / "cover.png"))


if __name__ == "__main__":
    main()
