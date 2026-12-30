"""Draw the old city under the Sunrest fields (old_city.py): its paving, and the chapel's new pieces.

    python prepare_old_city.py

writes
    assets/old_city/ground.png   a see-through picture of the whole field (64 x 52 tiles, native size)
                                 holding only the paving, laid over the field's own grass: worn
                                 limestone flagstones in a running bond, the chapel's marble floor
                                 framed in a border, and broken paving at the edges, a few stones
                                 left in the grass. Grass grows in the joints and where stones are gone.
    assets/ruins/statue.png      a headless statue on its plinth
    assets/ruins/basin.png       the old fountain, dry, its spout broken

The stone is the ruins' own (the pale limestone of the chapel's walls and columns) and light comes
from the top left like everything else. Nothing is drawn on the river, the road or the woods.
"""
from math import hypot, sin
from pathlib import Path

import pygame

import old_city as M
import prepare_town_tiles as T
from grassland import ROAD
from river import RIVER
from woods import BLOCKED as WOODS_BLOCKED, TRAIL

TILE = 16
COLS, ROWS = len(M.OLD_CITY_MAP[0]), len(M.OLD_CITY_MAP)
W, H = COLS * TILE, ROWS * TILE
ROOT = Path(__file__).resolve().parent
OUT = ROOT / "assets" / "old_city"
RUINS = ROOT / "assets" / "ruins"
# The chapel's limestone, dark to light, and the ivy on it (sampled from assets/ruins).
STONE = ((64, 60, 52), (90, 84, 72), (118, 110, 94), (146, 138, 118), (172, 164, 142), (206, 194, 164),
         (230, 220, 192))
IVY = ((42, 58, 28), (62, 82, 34), (86, 106, 40), (116, 134, 46), (154, 168, 58))
MARBLE = ((132, 128, 122), (166, 162, 154), (198, 194, 184), (222, 218, 206), (240, 236, 224), (250, 248, 240))
INK = (22, 17, 22)
SHADE = (26, 20, 44, 118)
JOINT = (44, 46, 30)
KEEP_OFF = set(RIVER) | set(ROAD) | WOODS_BLOCKED | set(TRAIL)


def mark(x, y):
    tx, ty = x // TILE, y // TILE
    if not (0 <= tx < COLS and 0 <= ty < ROWS):
        return "."
    return M.OLD_CITY_MAP[ty][tx]


ROW_H = 8


def _rows():
    """Where each row of flagstones is cut into stones: a list of stone left edges per row, the
    stones 9 to 16 px long, so the courses never line up."""
    rows, above = [], []
    for row in range(H // ROW_H + 1):
        x, cuts = -int(T.noise(row, 0, 3) * 12), []
        while x < W + 16:
            cuts.append(x)
            x += 9 + int(T.noise(row, len(cuts), 4) * 8)
            if any(abs(x - cut) < 3 for cut in above):     # never line a joint up with the row above
                x += 3
        rows.append(cuts)
        above = cuts
    return rows


ROWS_OF_STONES = _rows()


def flagstone(x, y):
    """The flagstone the pixel belongs to: (row, stone), where in it (u, v, its length), and its centre."""
    from bisect import bisect_right
    row = y // ROW_H
    cuts = ROWS_OF_STONES[row]
    i = bisect_right(cuts, x) - 1
    left, right = cuts[i], cuts[i + 1]
    return (row, i), x - left, y % ROW_H, right - left, ((left + right) // 2, row * ROW_H + ROW_H // 2)


def paving(ground):
    for y in range(H):
        for x in range(W):
            if (x // TILE, y // TILE) in KEEP_OFF:
                continue
            here = mark(x, y)
            if here == "M":
                colour = marble(x, y)
            else:
                (row, stone), u, v, length, centre = flagstone(x, y)
                kind = mark(*centre)
                if kind == "M":
                    kind = "P"
                if kind == "." or here == "." and T.noise(stone, row, 11) > .55:
                    continue                          # ragged edges: some stones reach past their tile
                colour = flagstone_colour(kind, row, stone, u, v, length, x, y)
            if colour:
                ground.set_at((x, y), colour)


def flagstone_colour(kind, row, stone, u, v, length, x, y):
    chance = T.noise(stone, row, 7)
    if kind in "PC" and chance < .06 or kind == "p" and chance > .4:
        return None                                   # the stone is gone; grass in its place
    if kind == "p" and T.noise(x, y, 13) < .18:
        return None                                   # crumbled at its edges
    if u == length - 1 or v == ROW_H - 1:              # the joint below and to the right of each stone
        if T.noise(x, y, 17) > .55:
            return None                               # grass grown up through it
        return T.ramp(IVY, .6 + T.noise(x // 2, y, 18) * 1.6) if T.noise(x, y, 19) > .5 else STONE[1]
    tone = 3.5 + (T.noise(stone, row, 9) - .5) * 1.1 - (.5 if kind == "p" else 0)
    if v == 0:
        tone += .55                                   # worn smooth; only the top edge catches the light
    elif v == ROW_H - 2:
        tone -= .45
    tone += (T.noise(x, y, 20) - .5) * .35
    crack = T.noise(stone, row, 21)
    if crack < .1 and abs(u - 2 - v * .9 - crack * 30) < .6:
        tone -= 1.2
    colour = T.ramp(STONE, tone)
    if T.noise(x // 3, y // 3, 23) > .82:
        colour = T.mix(colour, IVY[1], .4)            # lichen and moss on the stone
    return colour


SUN = (18.5 * TILE, 24.5 * TILE)                       # the middle of the chapel floor
INLAY = ((122, 92, 46), (164, 126, 62), (196, 160, 84))


def marble(x, y):
    """The chapel's floor: one slab a tile, cream and grey in a checker, framed by a band of plain
    stone, and at its heart a sun inlaid in ochre, worn faint."""
    tx, ty, u, v = x // TILE, y // TILE, x % TILE, y % TILE
    frame = any(M.OLD_CITY_MAP[ty + dy][tx + dx] not in "MC" for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                if 0 <= tx + dx < COLS and 0 <= ty + dy < ROWS)
    if frame:                                          # the border: long blocks of the chapel's stone
        long_way = ty in (22, 27)
        joint = (u if long_way else v) == 15 or (v if long_way else u) in (0,) and False
        if (u == 15 if long_way else v == 15) or (v == 15 if long_way else u == 15) and T.noise(tx, ty, 37) > .5:
            return STONE[1]
        tone = 3.2 + (T.noise(tx, ty, 33) - .5) * .6 + (.5 if v == 0 else -.4 if v == 14 else 0)
        return T.ramp(STONE, tone + (T.noise(x, y, 38) - .5) * .3)
    broken = T.noise(tx, ty, 31)
    if broken < .07 and T.noise(x // 2, y // 2, 32) < .55:
        return None                                    # part of a slab gone, grass in the gap
    if u == 15 or v == 15:
        return T.ramp(MARBLE, 1.4)
    light = (tx + ty) % 2 == 0
    tone = (4.1 if light else 2.9) + (T.noise(tx, ty, 34) - .5) * .4 + (T.noise(x, y, 39) - .5) * .25
    tone += .5 if v == 0 or u == 0 else -.4 if v == 14 or u == 14 else 0
    if abs(sin(x * .29 + y * .17 + T.noise(tx, ty, 35) * 9)) < .05 + (.04 if not light else 0):
        tone -= .9                                     # a vein
    colour = T.ramp(MARBLE, tone)
    d = hypot(x + .5 - SUN[0], y + .5 - SUN[1])
    ray = abs(sin((x + .5 - SUN[0]) * .0 + __import__("math").atan2(y + .5 - SUN[1], x + .5 - SUN[0]) * 6)) > .82
    if d < 7 or 9 < d < 10.5 or 12 < d < 17 and ray:
        inlay = T.ramp(INLAY, 1.4 + (T.noise(x, y, 40) - .5) * 1.2 + (.6 if d < 7 and d > 5 else 0))
        colour = T.mix(colour, inlay, .75 if T.noise(x // 2, y // 2, 41) > .2 else .25)   # worn faint
    if T.noise(x // 2, y // 2, 36) > .92:
        colour = T.mix(colour, IVY[2], .4)
    return colour


# --- the pieces ---------------------------------------------------------------------------------------
def statue():
    """A guardian of the old city on his plinth: a hooded figure in a long cloak, both hands on the
    hilt of a sword stood point down before him, weathered, ivy up the plinth's side."""
    s = T.surface(32, 32)
    T.ground_shadow(s, 19, 30.4, 9, 2)
    for y in range(22, 31):                            # the plinth: a lit top and a carved face
        for x in range(9, 24):
            if y < 25:
                tone = 5.0 - (x - 9) * .05
            else:
                tone = 3.5 - (x - 9) * .07 + (1.0 if x < 11 else 0) - (.9 if y == 27 else 0)
            s.set_at((x, y), T.ramp(STONE, tone + (T.noise(x, y, 41) - .5) * .4))
    # The cloak: narrow at the shoulders, falling wide to the plinth, folds lit on the left.
    for y in range(7, 23):
        half = 3.2 + (y - 7) * .19
        for x in range(32):
            d = x + .5 - 16
            if abs(d) <= half:
                fold = sin(d * 2.1 + y * .1)
                s.set_at((x, y), T.ramp(STONE, 4.3 - d / half * 1.4 + fold * .4))
    for y in range(2, 8):                              # the hooded head
        for x in range(32):
            d = hypot((x + .5 - 16) / 2.6, (y + .5 - 4.8) / 2.9)
            if d <= 1:
                s.set_at((x, y), T.ramp(STONE, 4.6 - (x - 14) * .35 - (1.6 if y >= 5 and 15 <= x <= 16 else 0)))
    for y in range(9, 22):                             # the sword: a blade down the front
        s.set_at((15, y), T.ramp(STONE, 5.6))
        s.set_at((16, y), T.ramp(STONE, 4.1))
    for x in range(13, 19):                            # its crossguard
        s.set_at((x, 11), T.ramp(STONE, 5.2 - (x - 13) * .4))
    for x, y in ((14, 9), (15, 9), (16, 9), (17, 9), (15, 10), (16, 10)):   # the hands on its hilt
        s.set_at((x, y), T.ramp(STONE, 4.9 - (x - 14) * .4))
    for k in range(30):                                # ivy up the plinth's left and the cloak's hem
        x = 9 + int(T.noise(k, 0, 43) * 7)
        y = 17 + int(T.noise(k, 1, 44) * 13)
        if s.get_at((x, y))[3]:
            s.set_at((x, y), T.ramp(IVY, 1 + T.noise(x, y, 45) * 3.4))
    T.soft_outline(s)
    return s


def basin():
    """The old fountain: a round stone basin, dry, a broken spout in the middle, grass in its bowl."""
    s = T.surface(32, 32)
    T.ground_shadow(s, 18, 28.6, 14, 2.6)
    cx, cy, rx, ry = 15.5, 20.5, 14.5, 6.5
    for y in range(32):
        for x in range(32):
            outer = hypot((x + .5 - cx) / rx, (y + .5 - cy) / ry)
            inner = hypot((x + .5 - cx) / (rx - 3), (y + .5 - cy + .8) / (ry - 2.2))
            wall = cy <= y + .5 <= cy + 6 and abs(x + .5 - cx) <= rx * (1 - ((y + .5 - cy) / 40) ** 2)
            if inner <= 1:                              # the dry bowl: earth, a little grass
                tone = 1.2 + (y - cy) * .25 + (T.noise(x, y, 51) - .5)
                colour = T.ramp(STONE, tone) if T.noise(x // 2, y // 2, 52) > .45 else T.ramp(IVY, 1.2 + T.noise(x, y, 53) * 2)
                s.set_at((x, y), colour)
            elif outer <= 1:                            # the rim, lit along its far edge
                tone = 4.6 - (y - cy) * .35 - (x - cx) * .04 + (T.noise(x, y, 54) - .5) * .6
                s.set_at((x, y), T.ramp(STONE, tone))
            elif wall and y + .5 > cy:                  # the basin's side, below the rim
                tone = 3.3 - (x - cx) * .07 - (y - cy) * .15 - (.7 if (x + (y // 3) * 3) % 6 == 0 else 0)
                s.set_at((x, y), T.ramp(STONE, tone))
    for y in range(11, 21):                              # the spout: a short column
        for x in range(14, 18):
            s.set_at((x, y), T.ramp(STONE, 4.8 - (x - 14) * .6 + (T.noise(x, y, 55) - .5) * .4))
    for y in range(7, 11):                               # and its bowl, a chip broken from its rim
        for x in range(10, 22):
            d = hypot((x + .5 - 16) / 6, (y + .5 - 9) / 2.2)
            if d <= 1 and not (x >= 19 and y == 7):
                s.set_at((x, y), T.ramp(STONE, (5.2 if y < 9 else 3.6) - (x - 10) * .12))
    for k in range(26):                                   # moss and grass over the rim
        x = 3 + int(T.noise(k, 0, 56) * 26)
        y = 15 + int(T.noise(k, 1, 57) * 12)
        if s.get_at((x, y))[3] and T.noise(x, y, 58) > .4:
            s.set_at((x, y), T.ramp(IVY, 1.5 + T.noise(x, y, 59) * 3))
    T.soft_outline(s)
    return s


def main():
    pygame.init()
    OUT.mkdir(parents=True, exist_ok=True)
    ground = pygame.Surface((W, H), pygame.SRCALPHA)
    ground.fill((0, 0, 0, 0))
    paving(ground)
    pygame.image.save(ground, str(OUT / "ground.png"))
    pygame.image.save(statue(), str(RUINS / "statue.png"))
    pygame.image.save(basin(), str(RUINS / "basin.png"))


if __name__ == "__main__":
    main()
