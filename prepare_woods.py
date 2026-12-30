"""Draw the woods round the Sunrest fields (woods.py) as one see-through picture laid over the field.

    python prepare_woods.py                 writes assets/woods/cover.png, trail-fence.png and
                                            trail-fence-open.png; and floor.png and pines.txt, the same
                                            wood with its pines apart, for the ones that move (living_trees.py)

The field's own tiles stay underneath; the cover holds only what stands on them, at native size
(64 x 52 tiles), and the game zooms it by SCALE:
    - the wood itself: a roof of dark needles over every T tile, broken at its edges into the
      tips and skirts of the trees, and pines standing in it back to front, the deeper ones darker,
      so it reads as a wood the party could never push into. Along the top their tips stand up in
      front of the cliffs; where the river runs out through the trees, boughs hang over its banks;
    - the shade the trees throw on the grass beside them, to the lower right like everything else;
    - the old trail east: a faint track worn into the grass, starting a little way off the road so
      it never reads as the road itself, running on under the trees into the dark;
    - the waystone at the fork that points the way to Windehus;
    - the track west from the corner of the road, as faint, and on under the trees behind the old gate there
      (the gate is a picture of its own: prepare_drovers_gate.py).
The watch's fence across the trail where it meets the trees, with its notice, is a picture of its
own (trail-fence.png), so the sentry (sentry.py) can drag it aside once the trail is open: then it
stands leaning against the trees beside the mouth (trail-fence-open.png) and the trail runs on
under the trees past where it stood.
The pines are Windehus's own (prepare_town_tiles.pine), in its three greens. Light comes from the
top left. Nothing solid is drawn on a tile the party can walk (the track is ground, not solid).
"""
from collections import deque
from math import hypot, sin
from pathlib import Path
import random

import pygame

import prepare_fences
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
NOTICE = ((92, 70, 50), (70, 60, 56), (214, 204, 178), (168, 48, 40), (184, 172, 144))   # its rim, its writing, the board, its band, its foot
TRACK_GAP = 2                           # grass tiles between the road and the start of the track
BANK = 8                                # how far boughs lean out over a river bank, in px


def wooded(x, y):
    """Under the trees: a T tile, or past the field's edge beside one, or the cliffs above one."""
    if y < CLIFF_ROWS:
        return wooded(x, CLIFF_ROWS)
    x, y = max(0, min(COLS - 1, x)), min(ROWS - 1, y)
    return (x, y) in M.WOODS


def grown(x, y):
    """Where the trees grew before anybody cut a road west through them. place_pines() goes by this, and the ones in the
    road's way are taken out afterwards, so the rest of the wood stands as it always has."""
    return wooded(x, y) or (max(0, x), y) in M.WEST_UNDER_TREES


def solid_allowed(x, y):
    """Where something solid may be drawn: anywhere the party cannot walk that belongs to the
    woods (trees, the trail under them, the fence, the waystone, the cliffs above the trees)."""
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


def smooth(x, y, cell, seed):
    """Value noise from 0 to 1 that changes smoothly over about `cell` px."""
    gx, gy = x / cell, y / cell
    x0, y0 = int(gx // 1), int(gy // 1)
    fx, fy = gx - x0, gy - y0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = T.noise(x0, y0, seed), T.noise(x0 + 1, y0, seed)
    c, d = T.noise(x0, y0 + 1, seed), T.noise(x0 + 1, y0 + 1, seed)
    return a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy


def undergrowth(x, y, tone):
    """The colour between the trunks: deep green, with bluer and mossier growth drifting through it in
    patches a few tiles across that follow no grid."""
    where = smooth(x, y, 34, 501) + (T.noise(x // 2, y // 2, 502) - .5) * .3
    if where > .78:
        return T.mix(T.ramp(DEEP, tone), T.ramp(FIR, tone), .4)          # only a little bluer: more reads as water
    return T.ramp(MOSS if where < .2 else DEEP, tone)


def roof(cover, far):
    """Fill every wood tile with the roof of needles, open at its edges into tips and skirts."""
    def bank(x, y, toward):
        """A river tile whose bank on the side `toward` the wood is covered by it."""
        return (x, y) in RIVER and toward in bank_reach(x, y)

    for tx, ty in M.WOODS:
        # The roof runs on over a river bank beside it; its ragged edge is at the water instead.
        # and right up to the old trail once it is under the trees, where the dark takes over.
        open_up = not wooded(tx, ty - 1) and not bank(tx, ty - 1, (0, 1)) and (tx, ty - 1) not in M.TRAIL_UNDER_TREES | M.WEST_UNDER_TREES
        open_down = not wooded(tx, ty + 1) and (tx, ty + 1) not in M.TRAIL_UNDER_TREES | M.WEST_UNDER_TREES
        open_left = not wooded(tx - 1, ty) and not bank(tx - 1, ty, (1, 0))
        open_right = not wooded(tx + 1, ty) and not bank(tx + 1, ty, (-1, 0))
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
                cover.set_at((x, y), undergrowth(x, y, tone))
        if ty == CLIFF_ROWS:                # up against the cliffs, the needles end in tips on the rock
            for u in range(TILE):
                x = tx * TILE + u
                a = x + round(T.noise(x // 9, 3, 63) * 5)
                tips = 1 + 5 * (1 - abs((a % 9) - 4.5) / 4.5) + T.noise(x, 2, 64) * 1.5
                for v in range(int(tips)):
                    y = CLIFF_ROWS * TILE - 1 - v
                    if not cover.get_at((x, y))[3]:
                        cover.set_at((x, y), undergrowth(x, y, needles(x, y) + (1.0 if v > tips - 3 else .3)))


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
            if not (grown(tx, ty) or sides):
                continue
            # Keep swaying boughs on the forest side of Hans's rails, including in a gust.
            by_rail = M.TRAIL_FENCE and tx == M.TRAIL_FENCE[0] and ty <= M.BROKEN_RAIL[1]
            for v in range(TILE):
                for u in range(11 if by_rail else 0, TILE):
                    if sides and not grown(tx, ty):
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
        return any(not grown(left + c, foot - r) for c in (-1, 2) for r in range(3))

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


def clear_the_road(placed, pool):
    """The pines, without those that would stand in the road west or hang down over it."""
    top = min((y for _, y in M.WEST_UNDER_TREES), default=ROWS) * TILE
    wide = (max((x for x, _ in M.WEST_UNDER_TREES), default=-1) + 1) * TILE

    def over(foot, left, key):
        tree, outline = pool[key]
        return any(left + x < wide and top + 3 <= foot - tree.get_height() + y < top + TILE - 3 for x, y in outline)

    return [pine for pine in placed if not (pine[1] < wide and over(*pine))]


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
                        cover.set_at((x, y), undergrowth(x, y, tone))
                        break


def track_mask():
    """The trail's worn ground: {(x, y): how worn, 0..1}, starting TRACK_GAP tiles off the road,
    narrow and broken by grass, so it reads as an old footpath and never as the road."""
    tiles = sorted(M.TRAIL | M.TRAIL_UNDER_TREES | ({M.TRAIL_FENCE} if M.TRAIL_FENCE else set()))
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
    base = road[x % T.TEX, y % T.TEX]                            # the roads' own dirt
    return T.mix(base, (58, 66, 34), .35 * (1 - worn))           # its edges blend into the grass


def track(cover, road, worn):
    """The trail in the open: worn ground only, no darkness."""
    for (x, y), how in worn.items():
        if (x // TILE, y // TILE) in M.TRAIL and not cover.get_at((x, y))[3]:
            cover.set_at((x, y), track_colour(road, x, y, how))


def trail_into_dark(cover, road, worn):
    """Past the fence the trail runs on under the trees, into the dark, boughs hanging over
    both its edges."""
    under = M.TRAIL_UNDER_TREES | ({M.TRAIL_FENCE} if M.TRAIL_FENCE else set())
    if not M.TRAIL_UNDER_TREES:
        return
    xs = [x for x, _ in under]
    first, last = min(xs), max(xs)
    for tx, ty in under:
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


def way_west(cover, road):
    """The track from the corner of the road to the old gate, and on behind it into the dark."""
    if not M.WEST_UNDER_TREES:
        return
    row = M.WEST_GATE[1]
    end, mouth = (max(x for x, _ in M.TRACK_WEST) + 1) * TILE, M.WEST_GATE[0] * TILE
    for x in range(end):
        for v in range(TILE):
            y = row * TILE + v
            off = abs(v + .5 - 8 - wave(x, 2.6, 1.3))
            half = 3.4 + wave(x, 4.4, .9)
            worn = off <= half and T.noise(x, y, 54) < min(1, (end - x) / (2.2 * TILE)) and not (
                T.noise(x // 2, y // 2, 55) > .8 or off > half - 1 and T.noise(x, y, 56) > .55)
            if x >= mouth:
                if worn and not cover.get_at((x, y))[3]:
                    cover.set_at((x, y), track_colour(road, x, y, 1 - off / (half + 1)))
                continue
            t = 1 - x / mouth                                    # and west of it, under the boughs
            top, bottom = 3 + wave(x, 3.1, 1.6) + T.noise(x // 2, 5, 41) * 1.5, 2.5 + wave(x, 5.2, 1.5) + T.noise(x // 2, 6, 42) * 1.5
            if v < top or v > TILE - 1 - bottom:
                cover.set_at((x, y), T.ramp(DEEP, needles(x, y) - (.6 if v > 8 else 0) - t * .8))
                continue
            dark = min(236, 96 + 136 * t + max(0, 3 - min(v - top, TILE - 1 - bottom - v)) * 30)
            cover.set_at((x, y), T.mix(track_colour(road, x, y, .6), (6, 10, 8), dark / 255) if worn else (6, 10, 8, round(dark)))


def trail_fence():
    """The watch's fence across the old trail where it meets the trees: a panel of Korward's own
    cordon (prepare_fences.py, the same posts and rails as round the quarry), a post at either end, shut
    across the gap between the pines, with a notice nailed to its rails facing the road. Its shade
    falls to the lower right, on the trail. None where the map has no fence."""
    if not M.TRAIL_FENCE:
        return None
    s = T.surface(TILE, TILE)
    s.blit(prepare_fences.front(TILE, (0, 11), 0, TILE, seed=9, bare=True), (0, -5))
    # The notice: a small pale board nailed to the top rail between the posts, a red band (the
    # watch's colour) over two lines of writing, so the rails still show either side of it.
    board = ("rrrrrr",
             "rBBBBr",
             "rppppr",
             "rwwpwr",
             "rpwwpr",
             "rffffr",
             "rrrrrr")
    ink = {"r": NOTICE[0], "B": NOTICE[3], "w": NOTICE[1], "p": NOTICE[2], "f": NOTICE[4]}
    for v, row in enumerate(board):
        for u, mark in enumerate(row):
            s.set_at((5 + u, 2 + v), ink[mark])
    out = T.surface(TILE + 2, TILE + 2)
    for y in range(TILE):                              # its shade on the trail, to the lower right
        for x in range(TILE):
            if s.get_at((x, y))[3]:
                out.set_at((x + 2, y + 2), SHADE + (120,))
    out.blit(s, (0, 0))
    return out


def trail_stockade():
    """Follow the eastern pines, then turn west across the south edge of the clearing."""
    if not M.TRAIL_FENCE:
        return None
    f = prepare_fences
    left, top = M.STOCKADE_ORIGIN
    east = (M.TRAIL_FENCE[0] - left) * TILE
    gate = (M.TRAIL_FENCE[1] - top) * TILE
    bottom = (M.BROKEN_RAIL[1] - top) * TILE
    s = T.surface(east + TILE, bottom + TILE + 4)
    # Looking along the split rails, leaving a full tile clear for the trail.
    for start, stop in ((0, gate-1), (gate+TILE+2, bottom+4)):
        for y in range(start, stop):
            x = east + 5 + round(1.4 * sin(y / 13))
            for k, light in enumerate((4.7, 3.7, 2.2)):
                T.put(s, x+k, y, T.ramp(T.WOOD, light + T.noise(k, y//4, 73) - .5))
        for i, foot in enumerate(range(stop, start+10, -19)):
            x = east + 4 + round(1.4 * sin(foot / 13))
            f.post(s, x, foot, 11, foot, wide=5, band=i == 0 or foot < start+31)
            # Pegged caps show the joints even when looking straight along the rail.
            for k in range(7):
                T.put(s, x-1+k, foot-10, T.ramp(T.WOOD, 5.8 - .24*k))
                T.put(s, x-1+k, foot-9, T.ramp(T.WOOD, 3.9 - .28*k))
                T.put(s, x-1+k, foot-8, f.RIM)
            T.put(s, x+2, foot-9, f.IRON[1])
            f.grass(s, x, foot, foot)

    # The last bay has sheared away. Keep the splinters inside the blocked row.
    gap = (M.BROKEN_RAIL[0] - left) * TILE
    for rail in (bottom+2, bottom+8):
        f.rail(s, 4, gap-6, rail, rail, sag=.7)
        for k, tone in enumerate((4.7, 3.5, 2.0)):
            for n in range((10, 7, 9)[k]):
                T.put(s, gap-5+n, rail+k+n//4, T.ramp(T.WOOD, tone))
            for n in range((8, 10, 7)[k]):
                T.put(s, east+4-n, rail+k, T.ramp(T.WOOD, tone))
            for n in range((12, 10, 11)[k]):
                T.put(s, gap+3+n, bottom+15-n//3+k, T.ramp(T.WOOD, tone-.7))
        for x, y in ((gap+4, rail+2), (gap+3, rail+4), (east-5, rail+1)):
            T.put(s, x, y, T.ramp(T.WOOD, 5.2))
    for x in (2, gap-9, east+3):
        f.post(s, x, bottom+13, 13, x+21, wide=5, band=x > east)
        f.grass(s, x, bottom+13, x)
    T.soft_outline(s, f.RIM, .52)
    out = T.surface(*s.get_size())
    out.blit(pygame.mask.from_surface(s).to_surface(setcolor=(*SHADE, 125), unsetcolor=None), (2, 3))
    out.blit(s, (0, 0))
    return out


def trail_fence_open():
    """The same panel once the sentry has dragged it clear: stood on end against the trees just
    north and west of the trail's mouth, leaning a little, out of everyone's way."""
    panel = trail_fence()
    if panel is None:
        return None
    w, h = panel.get_size()
    out = T.surface(w + 4, h)
    for y in range(h):                                 # a lean back against the trunks
        lean = (h - 1 - y) // 6
        for x in range(w):
            colour = panel.get_at((x, y))
            if colour[3]:
                out.set_at((x + lean, y), colour)
    return out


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


def draw(standing=True):
    """The cover, or without its pines what is under them."""
    pygame.init()
    cover = pygame.Surface((W, H), pygame.SRCALPHA)
    cover.fill((0, 0, 0, 0))
    road = T.dirt_texture()[0]
    worn = track_mask()
    far = depth()
    track(cover, road, worn)
    trail_into_dark(cover, road, worn)
    way_west(cover, road)
    roof(cover, far)
    river_banks(cover)
    if standing:
        pool = pine_pool()
        draw_pines(cover, far, clear_the_road(place_pines(pool), pool), pool)
    waystone(cover)
    cast_shade(cover)
    return cover


def floor(cover, bare, placed):
    """The wood without its pines (bare), but with their shade: on the grass beside the wood, and round the foot of each."""
    for y in range(H):
        for x in range(W):
            there = cover.get_at((x, y))
            if bare.get_at((x, y))[3] < 255 and there[3] < 255:
                bare.set_at((x, y), there)
    shade_the_feet(bare, placed)
    return bare


def shade_the_feet(bare, placed):
    """The dark on the ground round the foot of each pine, to the lower right."""
    (wide, high), foot_shade = bare.get_size(), set()
    for foot, left, _ in placed:
        for y in range(foot - 5, foot + 1):
            for x in range(left + 9, left + 32):
                if ((x + .5 - left - 20) / 11) ** 2 + ((y + .5 - foot + 2.4) / 2.4) ** 2 < 1 and 0 <= x < wide and 0 <= y < high:
                    foot_shade.add((x, y))
    for x, y in foot_shade:
        *colour, thick = bare.get_at((x, y))
        bare.set_at((x, y), T.mix(colour, SHADE, .5) + (255,) if thick == 255 else (*SHADE, max(118, thick)))


def write_down(placed, path):
    """Where each pine stands, for whoever draws them living (living_trees.py): foot, left, tiers, green, seed."""
    with open(path, "w", encoding="utf8", newline="\n") as pines:
        for foot, left, (tiers, green, seed) in placed:
            print(foot, left, tiers, green, seed, file=pines)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cover, pool = draw(), pine_pool()
    pygame.image.save(cover, str(OUT / "cover.png"))
    placed = clear_the_road(place_pines(pool), pool)
    pygame.image.save(floor(cover, draw(standing=False), placed), str(OUT / "floor.png"))
    write_down(placed, OUT / "pines.txt")
    for name, picture in (("trail-fence", trail_fence()), ("trail-fence-open", trail_fence_open()),
                          ("trail-stockade", trail_stockade())):
        if picture is not None:
            pygame.image.save(picture, str(OUT / f"{name}.png"))


if __name__ == "__main__":
    main()
