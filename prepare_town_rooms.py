"""Draw the rooms inside Windehus (windehus_rooms.py): their floors and walls, and the furniture.

Original art on the game's 16 px grid, in the town's view and light (from above and in front,
lit from the top left), with the town's palettes so a room matches its building outside.
Writes into assets/town/rooms/:

    <room>-ground.png   the room's flat layer baked into one opaque image: the dark around it,
                        the floor and its rugs, the back wall's face with its windows and what
                        hangs on it, the tops of the walls, and the doorway
    furniture.png       every piece that stands on the floor, packed
    furniture.json      {name: [x, y, w, h]} into furniture.png

Run with the project venv (pygame):  python prepare_town_rooms.py
"""
from math import asin, atan2, pi, sin, sqrt
import json
import random

import pygame

import prepare_town_tiles as T
from prepare_town_tiles import (BARK, BRICK, FIRE, FLAG, GLASS, GLOW, INK, IRON, LEAF, PLASTER, RUBBLE,
                                RUBBLE_MORTAR, STRAW, TWINE, WOOD, ground_shadow, mix, noise, put, ramp,
                                soft_outline, surface)
import windehus_rooms as R

OUT = T.OUT / "rooms"
TILE = R.TILE
VOID = (9, 9, 12)                       # the game canvas's own dark, so a room floats in it
BEAM = ((22, 15, 13), (36, 24, 19), (54, 36, 26), (76, 52, 36), (102, 70, 48), (128, 92, 64))
FLOORWOOD = ((52, 34, 24), (74, 50, 34), (98, 66, 44), (122, 84, 56), (146, 104, 70), (168, 126, 88))
STEEL = ((38, 42, 52), (66, 72, 86), (104, 112, 128), (152, 160, 174), (208, 214, 224))
GOLD = ((92, 60, 20), (146, 104, 34), (204, 158, 58), (242, 208, 108))
LINEN = ((140, 136, 126), (182, 178, 166), (216, 212, 200), (240, 238, 230))
FLOUR = ((112, 104, 92), (158, 150, 136), (198, 192, 178), (230, 226, 216))
QUILTS = (((90, 30, 34), (130, 46, 46), (168, 66, 58), (198, 96, 78)),
          ((40, 64, 50), (56, 90, 64), (78, 118, 80), (108, 146, 100)),
          ((44, 52, 96), (60, 74, 130), (84, 102, 160), (118, 136, 188)),
          ((104, 66, 28), (148, 98, 38), (190, 136, 54), (218, 172, 88)))
RUG = ((92, 24, 26), (138, 36, 34), (178, 58, 44), (214, 164, 72), (236, 206, 130))
RUGS = {"red": RUG, "maroon": ((58, 18, 32), (92, 28, 46), (120, 40, 58), (198, 152, 84), (226, 200, 142))}
SKY = ((120, 160, 196), (164, 196, 222), (206, 226, 240))
POTIONS = ((176, 40, 48), (52, 92, 190), (60, 150, 80), (196, 160, 50), (150, 70, 170))


# --- floors and walls ---------------------------------------------------------------------------
def _planks(x, y, seed):
    """Floorboards running across the room, 4 px wide, their ends staggered."""
    board, r = divmod(y, 4)
    length = 24 + int(noise(board, 0, seed) * 4) * 8
    offset = int(noise(board, 1, seed) * length)
    piece, along = divmod(x + offset, length)
    tone = 2.6 + (noise(board, piece, seed + 2) - .5) * 1.4
    if r == 3:
        tone -= 1.3                                     # the gap between boards
    elif r == 0:
        tone += .4
    if along == 0:
        return FLOORWOOD[0]
    if along == 2 and r == 1:
        return IRON[1]                                  # a nail head
    tone += (noise(x // 3, y, seed + 3) - .5) * .5
    return ramp(FLOORWOOD, tone)


def _flags(x, y, seed):
    """Big worn flagstones in staggered courses, for a smithy floor."""
    course, r = divmod(y, 12)
    w = 18 + int(noise(course, 0, seed) * 3) * 4
    piece, along = divmod(x + int(noise(course, 1, seed) * w), w)
    if r == 11 or along == 0:
        return FLAG[0]
    if r == 0 or along == 1:
        return FLAG[3]                                  # the lit edge
    if noise(x // 2, y, seed + 3) > .975:
        return FLAG[1]                                  # a chip here and there
    return FLAG[2] if noise(piece, course, seed + 2) > .3 else mix(FLAG[1], FLAG[2], .5)


def _barn(x, y, seed):
    """Trodden earth and straw on wide old boards: bare where the birds go, deeper toward the walls."""
    board, r = divmod(y, 6)
    tone = 1.9 + (noise(board, (x + board * 17) // 40, seed) - .5) * .8 - (r == 5) * 1.0 + (r == 0) * .3
    base = mix(ramp(FLOORWOOD, tone), (86, 66, 44), .35)
    # Swept out to the edges: thick by the stalls and the walls, next to nothing down the middle.
    swept = min(1, min(abs(y - 5 * TILE), x - TILE, 17 * TILE - x, 10 * TILE - y) / 26)
    drift = noise(x // 14, y // 9, seed + 8) * .06
    if noise(x // 3, y, seed + 4) > .84 + .14 * swept - drift + .02 or noise(x, y // 2, seed + 5) > .95 + .04 * swept:
        return mix(ramp(T.STRAW, 1.6 + noise(x, y, seed + 6) * 2), base, .3)
    return mix(base, (40, 28, 22), .18 * (noise(x // 2, y // 2, seed + 7) > .8))


def _wall_face(room, x, y, seed):
    """The back wall's face, y counted down from the coping (0) to the floor (31)."""
    if room.wall == "barn":
        if y < 3:
            return ramp(BEAM, 3.6 - y * .8)
        if y in (15, 16):
            return WOOD[3 if y == 15 else 1]                # a rail along the middle
        board, r = divmod(x, 7)
        tone = 2.3 + (noise(board, 0, seed) - .5) * 1.0 - (r == 6) * 1.4 + (r == 0) * .5 - (y < 7) * .7 - (y > 28) * .8
        return mix(ramp(WOOD, tone + (noise(x, y // 5, seed + 1) - .5) * .4), (74, 62, 56), .28)
    if room.wall == "plaster":
        if y < 3:
            return ramp(BEAM, 3.6 - y * .8)             # the head beam
        if (x - 8) % 16 in (0, 1):
            return WOOD[3] if (x - 8) % 16 == 0 else WOOD[1]   # timber studs
        if y >= 21:
            if y in (21, 30):
                return WOOD[4] if y == 21 else WOOD[1]
            return ramp(WOOD, 2.6 - ((x % 6) == 5) * 1.0 - (y > 27) * .4)  # plank wainscot
        return PLASTER[1 if y < 6 or noise(x // 3, y // 2, seed) > .95 else 2]                  # smooth, with a scuff or two
    if room.wall == "stone":
        if y < 3:
            return ramp(BEAM, 3.6 - y * .8)
        if y >= 29:
            return ramp(FLAG, 1.4 if y == 29 else .8)      # the plinth course
        course, row = divmod(y - 3, 5)
        bx = (x + (course % 2) * 6) % 12
        if row == 4 or bx == 11:
            return FLAG[0]
        block = ((x + (course % 2) * 6) // 12, course)
        tone = 2.3 + (noise(*block, seed) - .5) * 1.2 + (row == 0) * .8 + (bx == 0) * .3 - (row == 3) * .5
        return ramp(FLAG, tone - (y < 7) * .7)
    # Rubble, like the mill tower outside, but indoors and out of the sun: its four colours only just show.
    if y < 2:
        return ramp(BEAM, 3.2 - y)
    course, row = divmod(y - 2, 6)
    block, along = divmod(x + course * 5, 10)
    if along == 0 or row == 5:
        return FLAG[0]
    pal = RUBBLE[int(noise(block, course, seed) * len(RUBBLE))]
    tone = 2 + (row == 0) - (row == 4)
    return mix(mix(ramp(pal, tone), ramp(FLAG, tone), .6), INK, .3 if y < 8 else .12)


def _window(g, x0, y0):
    """A deep-set window in the back wall: a lit sill, daylight in the panes, a cross bar,
    and its light falling in a pale patch on the floor below."""
    for y in range(y0, y0 + 15):
        for x in range(x0 + 2, x0 + 14):
            edge = x in (x0 + 2, x0 + 13) or y in (y0, y0 + 14)
            if edge:
                g.set_at((x, y), BEAM[2] if x == x0 + 13 or y == y0 + 14 else BEAM[4])
            elif x == x0 + 7 or y == y0 + 6:
                g.set_at((x, y), WOOD[2])
            else:
                g.set_at((x, y), SKY[2] if (x - x0) + (y - y0) < 9 else SKY[1] if y < y0 + 10 else SKY[0])
    for x in range(x0 + 1, x0 + 15):
        g.set_at((x, y0 + 15), FLAG[4])
        g.set_at((x, y0 + 16), FLAG[1])
    # Daylight on the floor under it.
    for y in range(y0 + 18, y0 + 34):
        spread = (y - y0 - 18) // 3
        for x in range(x0 + 3 - spread, x0 + 13 + spread):
            if 0 <= x < g.get_width() and y < g.get_height():
                g.set_at((x, y), mix(g.get_at((x, y))[:3], (236, 214, 160), .16 - (y - y0 - 18) * .008))


def _decor(g, piece, x0, y0):
    """Something hung on the back wall, in a 16 px column, y0 the top of the wall face."""
    if piece == "notice":
        for y in range(y0 + 12, y0 + 22):
            for x in range(x0 + 2, x0 + 14):
                edge = x in (x0 + 2, x0 + 13) or y in (y0 + 12, y0 + 21)
                g.set_at((x, y), WOOD[4 if y == y0 + 12 else 1] if edge else ramp(WOOD, 3.2 + (noise(x, y, 40) - .5)))
        for px, py, w, h in ((4, 14, 3, 5), (8, 13, 4, 4), (8, 18, 3, 2)):
            for y in range(y0 + py, y0 + py + h):
                for x in range(x0 + px, x0 + px + w):
                    g.set_at((x, y), LINEN[3] if (y - py - y0) % 2 == 0 else LINEN[1])
            g.set_at((x0 + px + w // 2, y0 + py), (170, 40, 40))
    elif piece == "plaque-shield":
        _picture(g, x0 + 4, y0 + 11, ("hhhhssss", "hrrRGggm", "hrrRGggm", "hrrRGggm", "hGGGrrRm", "hGGgrrRm", "sGGgrrRm", ".sGgrRm.", "..sgRm..", "...sm..."),
                 {**METAL, "r": (164, 48, 46), "R": (128, 34, 38)})
    elif piece == "plaque-swords":
        _picture(g, x0 + 3, y0 + 10, ("h........h", "sh.bbbb.hs", ".shBBBBhs.", "..shBBhs..", ".bBshhsBv.", ".bBBshmBv.", ".bBshmshv.", ".gshBBmsg.", ".ogBBBvgo.", "l.og.vgo.l", "...bBBv..."),
                 {**METAL, "b": WOOD[4], "B": WOOD[2], "v": WOOD[1], "l": BARK[2]})
    elif piece == "skeins":
        # A peg rail with thread wound on it, a skein for each of the stones' colors.
        for x in range(x0, x0 + 16):
            for y, tone in ((y0 + 8, 4), (y0 + 9, 2)):
                g.set_at((x, y), WOOD[tone])
        for i, (light, mid, dark) in enumerate((((124, 164, 222), (72, 108, 180), (42, 62, 118)), ((122, 104, 150), (78, 62, 104), (48, 36, 68)),
                                                ((236, 232, 220), (200, 194, 182), (150, 142, 134)), ((206, 96, 96), (150, 44, 58), (94, 26, 41)))):
            cx = x0 + 2 + 4 * i
            for y in range(y0 + 10, y0 + 19 - i % 2):
                for x, ink in ((cx - 1, light), (cx, mid if (y + i) % 3 else dark), (cx + 1, dark)):
                    g.set_at((x, y), ink)
            g.set_at((cx, y0 + 14), GOLD[2])
    elif piece == "tack":
        # Bridles and a coil of rein on pegs.
        for x in range(x0 + 1, x0 + 15):
            g.set_at((x, y0 + 8), WOOD[5])
            g.set_at((x, y0 + 9), WOOD[2])
        for cx, long, ink in ((x0 + 3, 11, (150, 86, 48)), (x0 + 11, 9, (176, 52, 44))):
            for y in range(long):
                half = 2 if 1 < y < long - 2 else 1
                for side in (-1, 1):
                    g.set_at((cx + side * half, y0 + 10 + y), mix(ink, INK, .35 * (side > 0)))
            for x in (-1, 0, 1):
                g.set_at((cx + x, y0 + 10 + long), GOLD[2] if x == 0 else ink)
        for x, y in ((6, 10), (7, 9), (8, 10), (6, 11), (8, 11), (6, 12), (8, 12), (7, 13), (7, 11)):
            g.set_at((x0 + x, y0 + y + 2), TWINE[2])
    elif piece == "line-board":
        # The Order's courier line, painted on a board two tiles wide. The lamps on it are lit as the posts are (roost.py).
        for y in range(y0 + 4, y0 + 27):
            for x in range(x0 + 1, x0 + 47):
                rim = x in (x0 + 1, x0 + 46) or y in (y0 + 4, y0 + 26)
                g.set_at((x, y), WOOD[5 if y == y0 + 4 or x == x0 + 1 else 1] if rim else
                         mix(T.SIGN_GREEN[1], T.SIGN_GREEN[0], .8 * (noise(x // 3, y // 2, 41) > .7)))
        T.horn_mark(g, x0 + 4, y0 + 7, light=T.HORN[1])
        for x in range(x0 + 16, x0 + 30):
            if x % 2:
                g.set_at((x, y0 + 9), T.HORN[0])
        spots = [(x0 + R.LINE_LAMPS[key][0], y0 + R.LINE_LAMPS[key][1]) for key in R.LINE_ORDER]
        for (ax, ay), (bx, by) in zip(spots, spots[1:]):
            steps = max(abs(bx - ax), abs(by - ay))
            for i in range(steps):
                x, y = round(ax + (bx - ax) * i / steps), round(ay + (by - ay) * i / steps)
                if (x + y) % 3:
                    g.set_at((x, y), T.HORN[0])
        for x, y in spots:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if abs(dx) + abs(dy) < 2:
                        g.set_at((x + dx, y + dy), (20, 26, 28) if dx == dy == 0 else (74, 88, 84))
    elif piece == "herbs":
        for i, cx in enumerate((x0 + 3, x0 + 8, x0 + 13)):
            for y in range(y0 + 7, y0 + 9):
                g.set_at((cx, y), TWINE[1])
            for y in range(y0 + 9, y0 + 14 + i % 2):
                spread = (y - y0 - 8) // 3
                for x in range(cx - spread, cx + 1 + spread):
                    g.set_at((x, y), ramp(LEAF, 3.6 - (x - cx) - (x + y) % 2) if i != 1 else ramp(STRAW, 3 - (x - cx) - (x + y) % 2))


def _rug(g, x0, y0, x1, y1, cloth="red"):
    """A woven rug: a red field with a gold and cream border, a diamond medallion, and
    fringe at its ends."""
    RUG = RUGS[cloth]
    px0, py0, px1, py1 = x0 * TILE + 3, y0 * TILE + 3, (x1 + 1) * TILE - 3, (y1 + 1) * TILE - 3
    cx, cy = (px0 + px1) / 2, (py0 + py1) / 2
    for y in range(py0, py1):
        for x in range(px0, px1):
            inset = min(x - px0, px1 - 1 - x, y - py0, py1 - 1 - y)
            if inset == 0:
                c = RUG[0]
            elif inset in (1, 3):
                c = RUG[3]
            elif inset == 2:
                c = RUG[0]
            else:
                d = abs(x + .5 - cx) / ((px1 - px0) / 2 - 4) + abs(y + .5 - cy) / ((py1 - py0) / 2 - 4)
                c = RUG[4] if abs(d - .6) < .06 else RUG[3] if d < .25 else RUG[1] if d < .6 else RUG[2]
                if (x + y) % 4 == 0 and d > .7:
                    c = RUG[1]
            g.set_at((x, y), c)
    for x in range(px0, px1, 2):
        for y in (py0 - 1, py1):
            g.set_at((x, y), LINEN[2])


def _beam_band(g, x0, y0, w, h, vertical):
    """The top of a wall seen from above: a dark beam, lit along its upper or left edge."""
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            k = (x - x0) if vertical else (y - y0)
            n = w if vertical else h
            tone = 2.4 - k / n * 1.4 + (k == 0) * 1.4 + (noise(x // 4 if not vertical else x, y // 4 if vertical else y, 9) - .5) * .4
            g.set_at((x, y), ramp(BEAM, tone))


FLOORS = {"planks": _planks, "flag": _flags, "barn": _barn}


def room_ground(room):
    """The room's flat layer, opaque."""
    rows = R.grid(room)
    w, h = room.width, room.height
    g = pygame.Surface((w * TILE, h * TILE))
    g.fill(VOID)
    seed = sum(map(ord, room.name))
    if room.wall == "rubble":
        _mill_ground(g, room, seed)
        return g
    # Floor, under the doorway too.
    for ty, row in enumerate(rows):
        for tx, ch in enumerate(row):
            if ch in (R.FLOOR, R.DOORWAY):
                for y in range(ty * TILE, (ty + 1) * TILE):
                    for x in range(tx * TILE, (tx + 1) * TILE):
                        g.set_at((x, y), FLOORS[room.floor](x, y, seed))
    for rug in room.rugs:
        _rug(g, *rug, room.cloth)
    # Shade where the back and left walls stand over the floor.
    for y in range(3 * TILE, 3 * TILE + 8):
        for x in range(TILE, (w - 1) * TILE):
            g.set_at((x, y), mix(g.get_at((x, y))[:3], INK, .5 - (y - 3 * TILE) * .06))
    for x in range(TILE, TILE + 5):
        for y in range(3 * TILE, (h - 1) * TILE):
            g.set_at((x, y), mix(g.get_at((x, y))[:3], INK, .3 - (x - TILE) * .06))
    # The back wall's face, its windows and what hangs on it.
    for y in range(TILE, 3 * TILE):
        for x in range(TILE, (w - 1) * TILE):
            g.set_at((x, y), _wall_face(room, x, y - TILE, seed))
    for col in room.windows:
        _window(g, col * TILE, TILE + 7)
    for piece, col in room.decor:
        _decor(g, piece, col * TILE, TILE)
    # Wall tops: the coping along the back, the side walls, the front wall with its doorway.
    _beam_band(g, TILE - 6, TILE - 6, (w - 2) * TILE + 12, 6, False)
    _beam_band(g, TILE - 6, TILE - 6, 6, (h - 2) * TILE + 12, True)
    _beam_band(g, (w - 1) * TILE, TILE - 6, 6, (h - 2) * TILE + 12, True)
    dx = R.doorway(room)[0] * TILE
    for x0, x1 in ((TILE - 6, dx), (dx + room.door_wide * TILE, (w - 1) * TILE + 6)):
        _beam_band(g, x0, (h - 1) * TILE, x1 - x0, 6, False)
    if room.above:
        _stairhead(g, dx, (h - 1) * TILE)
    else:
        for tile in range(room.door_wide):
            _doorway(g, dx + tile * TILE, (h - 1) * TILE)
        if room.door_wide > 1:                               # one opening, with a jamb at either end of it only
            for tile in range(1, room.door_wide):
                x = dx + tile * TILE
                for y in range((h - 1) * TILE - 4, (h - 1) * TILE + 9):
                    for xx in (x - 1, x):
                        g.set_at((xx, y), g.get_at((x - 4 - (xx + y) % 2, y)))
    return g


def _stairhead(g, x0, y0):
    """The top of the stairs, looking down them: the flight stairs_up() draws, going away into the dark below."""
    for y in range(y0, y0 + TILE):
        step, row = divmod(y - y0, 4)
        for x in range(x0, x0 + 2 * TILE):
            k = x - x0
            ink = WOOD[(5, 4, 2, 0)[row]]
            if 8 <= k < 24:
                ink = RUG[(2, 2, 0, 0)[row]] if 9 <= k < 23 else RUG[3] if row < 2 else GOLD[0]
            if k in (0, 1, 30, 31):
                ink = WOOD[4 if k in (0, 30) else 2]
            g.set_at((x, y), mix(ink, VOID, min(.95, (y - y0) / 17)))
    for left in (x0 - 2, x0 + 2 * TILE - 2):                     # a newel post either side
        for y in range(y0 - 7, y0 + 6):
            for k in range(4):
                g.set_at((left + k, y), WOOD[5 if y == y0 - 7 else 4 if k == 0 else 1 if k == 3 else 3])


def _doorway(g, x0, y0):
    """The way out: a stone sill and a mat between the jambs, daylight beyond."""
    for y in range(y0, y0 + TILE):
        for x in range(x0, x0 + TILE):
            if y >= y0 + 9:
                g.set_at((x, y), mix((236, 214, 160), VOID, (y - y0 - 9) / 8))
            elif y >= y0 + 6:
                g.set_at((x, y), FLAG[4] if y == y0 + 6 else FLAG[2])
            else:
                g.set_at((x, y), (130, 54, 44) if (x + y) % 2 else (104, 42, 36))
    for y in range(y0 - 4, y0 + 9):
        for x, c in ((x0 - 1, BEAM[4]), (x0, BEAM[2]), (x0 + TILE - 1, BEAM[1]), (x0 + TILE, BEAM[3])):
            g.set_at((x, y), c)


def _curved_window(g, centre_x, cx, cy, rx, ry, face_h):
    """A window set in the mill's round wall, drawn on the wall itself: its rows follow the
    curve of the courses, it narrows as the wall turns away toward the sides, and the jamb on
    the side facing the room shows its depth."""
    s0 = asin(max(-1.0, min(1.0, (centre_x - cx) / rx))) * rx      # its centre, measured round the wall
    half, top, bottom = 7.0, 7, 22                                  # around the wall, and down the face
    turn = (centre_x - cx) / rx                                     # < 0 on the left: its right jamb shows
    for x in range(int(centre_x - half - 2), int(centre_x + half + 3)):
        dx = (x + .5 - cx) / rx
        if abs(dx) >= 1:
            continue
        u = asin(dx) * rx - s0
        if abs(u) > half + 1:
            continue
        arc = cy - ry * sqrt(1 - dx * dx)
        face_top = arc - face_h
        for v in range(top, bottom + 3):
            y = int(face_top + v)
            if not 0 <= y < g.get_height():
                continue
            if v >= bottom:
                if abs(u) <= half + 1:
                    g.set_at((x, y), FLAG[4] if v == bottom else FLAG[1])        # the sill
                continue
            if abs(u) > half:
                continue
            frame = abs(u) > half - 1.2 or v in (top, bottom - 1)
            reveal = (u > half - 2.6 if turn < 0 else u < -half + 2.6) and not frame
            if frame:
                g.set_at((x, y), BEAM[2] if v == bottom - 1 or (u > 0) == (turn < 0) else BEAM[4])
            elif reveal:
                g.set_at((x, y), ramp(RUBBLE[0], 2.4 - (v - top) * .06))   # the deep jamb, catching light
            elif abs(u) < .6 or v == top + 6:
                g.set_at((x, y), WOOD[2])                                # the cross bar
            else:
                g.set_at((x, y), SKY[2] if (u + half) + (v - top) < 9 else SKY[1] if v < top + 10 else SKY[0])


def _mill_ground(g, room, seed):
    """The mill's round room: worn floorboards in an oval, the rubble wall's face round the
    back of it, its coping round the whole, and the doorway at the front."""
    cx, cy, rx, ry = R.MILL_OVAL
    cx, cy, rx, ry = cx * TILE, cy * TILE, rx * TILE + 4, ry * TILE + 4
    face_h = 2 * TILE
    W, H = g.get_size()
    dusty = [((tx + (1.5 if name.startswith("mill") else 1)) * TILE, (bottom + 1) * TILE, 30 if name.startswith("mill") else 24)
             for name, tx, bottom in room.things if name.startswith(("millstones", "flour-sacks"))]
    for y in range(H):
        for x in range(W):
            dx = (x + .5 - cx) / rx
            d = dx * dx + ((y + .5 - cy) / ry) ** 2
            if d <= 1:
                c = _planks(x, y, seed)
                near = max(1 - sqrt((x - fx) ** 2 + ((y - fy) * 1.7) ** 2) / reach for fx, fy, reach in dusty)
                if near > 0 and noise(x, y, seed + 7) < near * .5:
                    c = mix(c, FLOUR[2], .45)                     # flour, where it is ground and where it is stacked
                g.set_at((x, y), mix(c, INK, max(0.0, d - .55) * .9))
                continue
            if abs(dx) < 1:
                arc = cy - ry * sqrt(1 - dx * dx)
                if arc - face_h <= y + .5 < arc:
                    round_wall = int(asin(dx) * rx + 400)              # measured along the wall, so its courses follow it
                    g.set_at((x, y), _wall_face(room, round_wall, int(y + .5 - (arc - face_h)), seed))
                    continue
            # The coping: a band just outside the floor and over the face.
            outer = (dx / 1.06) ** 2 + ((y + .5 - cy + (face_h * .5 if y < cy else 0)) / (ry + (face_h * .5 if y < cy else 0) + 6)) ** 2
            if outer <= 1:
                g.set_at((x, y), BEAM[2])
    for col in room.windows:
        _curved_window(g, col * TILE + 8, cx, cy, rx, ry, face_h)
    for piece, col in room.decor:
        x = col * TILE
        dx = (x + 8 - cx) / rx
        arc = cy - ry * sqrt(max(0.0, 1 - dx * dx))
        _decor(g, piece, x, int(arc - face_h))
    dx, dy = R.doorway(room)
    _doorway(g, dx * TILE, dy * TILE)


# --- furniture -------------------------------------------------------------------------------------
def _box(s, x0, y0, w, depth, h, top, front, seed=0, lip=True):
    """A block seen from above and in front: a top face `depth` rows deep, then a front face
    `h` rows tall. Lit on the top-left; the right end and the foot fall into shade."""
    for y in range(y0, y0 + depth):
        for x in range(x0, x0 + w):
            tone = 3.9 - (x - x0) / w * .8 + (y == y0) * .6 - (x == x0 + w - 1) * .8
            s.set_at((x, y), ramp(top, tone + (noise(x // 3, y, seed) - .5) * .4))
    for y in range(y0 + depth, y0 + depth + h):
        for x in range(x0, x0 + w):
            tone = 2.5 - (x - x0) / w * .8 - (y - y0 - depth) / max(1, h) * .5 + (x == x0) * .6 - (x == x0 + w - 1) * .7
            if lip and y == y0 + depth:
                tone += 1.0
            s.set_at((x, y), ramp(front, tone + (noise(x, y // 3, seed + 1) - .5) * .4))


def _picture(s, x0, y0, rows, inks):
    """Set down a small drawing given as rows of letters; anything without an ink is see-through."""
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in inks:
                put(s, x0 + x, y0 + y, inks[ch])


METAL = {"h": STEEL[4], "s": STEEL[3], "m": STEEL[2], "d": STEEL[1], "k": STEEL[0], "i": INK, "g": GOLD[2], "G": GOLD[3], "o": GOLD[1]}
PAPER = {"W": LINEN[3], "w": LINEN[2], "v": LINEN[1], "~": (168, 158, 146), "r": (150, 44, 44)}


def stool(cx=11):
    """A stool drawn up to the table on its right, or with cx = 5 to one on its left."""
    s = surface(16, 16)
    ground_shadow(s, cx + 1, 14.2, 3.8, 1)
    for x, tone in ((cx - 3, 2), (cx, 2), (cx + 2, 1)):
        for y in range(10, 14):
            s.set_at((x, y), WOOD[tone])
    for y in range(6, 11):
        for x in range(cx - 4, cx + 4):
            dx, dy = (x + .5 - cx) / 4, (y + .5 - 8.4) / 2
            if dx * dx + dy * dy <= 1:
                s.set_at((x, y), WOOD[2 if dy > .5 else 5 if dy < -.4 and dx < .3 else 4 if dx < .4 else 3])
    soft_outline(s)
    return s


def table(laid=0):
    """A round tavern table on one stout leg, up to the waist: laid for one (0), or cleared but for a jug and two cups (1)."""
    s = surface(32, 20)
    ground_shadow(s, 17, 17.6, 7, 1.4)
    for y in range(11, 17):                                      # the leg, and its splayed foot
        reach = 2 if y < 15 else 3 if y == 15 else 5
        for x in range(16 - reach, 16 + reach):
            s.set_at((x, y), WOOD[3 if x < 16 - reach + 1 or y == 15 else 2 if x < 17 else 1])
    for drop in (2, 1, 0):                                       # the top, two pixels thick
        for y in range(1, 13):
            for x in range(4, 28):
                dx, dy = (x + .5 - 16) / 11.5, (y + .5 - 6 - drop) / 4.2
                if dx * dx + dy * dy <= 1:
                    rim = dx * dx + dy * dy > .78
                    s.set_at((x, y), WOOD[2 if x < 19 else 1] if drop else WOOD[5 if rim and dx + dy < -.3 else 4 if rim or (y - 2) % 4 else 3])
    if laid == 0:
        _picture(s, 14, 1, (".f.", ".c.", ".c.", "ooo"), {"f": FIRE[2], "c": LINEN[3], "o": GOLD[1]})
        _picture(s, 20, 4, ("WW", "sm", "md"), {**METAL, **PAPER})
        _picture(s, 8, 5, (".WWW.", "wbBbw", ".vvv."), {**PAPER, "b": (186, 126, 62), "B": (218, 166, 96)})
    else:
        _picture(s, 15, 2, (".p.", "Ppq", "Ppq", ".qq"), {"P": CLAY_POT[3], "p": CLAY_POT[2], "q": CLAY_POT[1]})
        for x, y in ((10, 5), (21, 6)):
            _picture(s, x, y, ("sm", "md"), METAL)
    soft_outline(s)
    return s


def _bottle(s, x, foot, color, tall=5):
    """A stoppered bottle two pixels across, standing on foot."""
    for y in range(foot - tall, foot):
        if y < foot - tall + 2:
            put(s, x, y, (150, 112, 70) if y == foot - tall else color)
        else:
            put(s, x, y, mix(color, (255, 255, 255), .35))
            put(s, x + 1, y, color)


def bar_shelf():
    """The shelving behind the bar: two rows of bottles and mugs, and a cask on its cradle below."""
    s = surface(64, 32)
    _shelf(s, 64, 26, (9, 17, 24))
    rng = random.Random(51)
    for foot in (9, 17):
        x = 3
        while x < 59:
            if rng.random() < .62:
                _bottle(s, x, foot, rng.choice(((70, 120, 70), (140, 54, 50), (72, 84, 140), (170, 126, 58))), rng.choice((5, 6)))
                x += 3
            else:
                _picture(s, x, foot - 3, ("ss.", "smd", "sm."), METAL)
                x += 4
    for y in range(19, 24):                                      # the cask, lying down
        for x in range(23, 41):
            s.set_at((x, y), IRON[2] if x in (26, 37) else WOOD[(4, 5, 3, 3, 2)[y - 19]])
    for y in range(20, 23):
        s.set_at((22, y), WOOD[4])
    put(s, 21, 22, GOLD[2])
    for x in (6, 11, 47, 52):
        _picture(s, x, 20, (".pp.", "Pppq", "Pppq", ".pq."), {"P": CLAY_POT[3], "p": CLAY_POT[2], "q": CLAY_POT[1]})
    _against_the_wall(s, 26)
    return s


def _against_the_wall(s, h):
    """Finish a piece h tall that stands with its back to the wall: its rim, and its shade on the floor in front."""
    soft_outline(s)
    for x in range(s.get_width()):
        if s.get_at((x, h - 1))[3]:
            put(s, x, h, INK)
            for y in (h + 1, h + 2):
                if not s.get_at((x, y))[3]:
                    put(s, x, y, T.SHADE)


def hearth(frame):
    """A stone fireplace: its chimney breast up the wall, a mantel at head height with a pot and a candlestick, the
    firebox with logs and a fire (frame 0-2 of its flicker), and a hearthstone on the floor."""
    s = surface(32, 48)
    for y in range(0, 40):
        for x in range(4, 28):
            course, row = divmod(y, 5)
            bx = (x + (course % 2) * 4) % 8
            joint = row == 4 or bx == 7
            tone = 2.6 - (x - 4) / 24 * 1.0 + (row == 0) * .6 + (noise((x + (course % 2) * 4) // 8, course, 61) - .5) * 1.0
            s.set_at((x, y), FLAG[0] if joint else ramp(FLAG, tone))
    for x in range(2, 30):
        for y, tone in ((25, 5), (26, 3), (27, 2)):
            s.set_at((x, y), WOOD[tone - (x > 25 and tone > 2)])
    _picture(s, 6, 22, (".ii.", "Iiik", ".ik."), {"I": IRON[2], "i": IRON[1], "k": IRON[0]})
    _picture(s, 23, 20, (".f.", ".c.", ".c.", ".g.", "ggo"), {**METAL, "f": FIRE[2], "c": LINEN[3]})
    for y in range(30, 40):                                      # the firebox
        for x in range(9, 23):
            if not (y == 30 and x in (9, 22)):
                s.set_at((x, y), mix(INK, (60, 20, 10), (y - 30) / 10 * .6))
    for x in range(11, 21):
        s.set_at((x, 38), BARK[2 - (x % 5 == 0)])
        s.set_at((x, 37), BARK[3 - (x % 5 == 0)])
    rng = random.Random(70 + frame)
    for tongue in range(4):
        fx = 12 + tongue * 2 + rng.choice((0, 1))
        height = rng.randint(4, 6) if tongue in (1, 2) else rng.randint(2, 4)
        for i in range(height):
            y, core = 36 - i, i < height * .5
            wobble = round(sin(i * .9 + frame * 2.1 + tongue) * .6)
            for x in range(fx + wobble, fx + wobble + 1 + (i < height - 1)):
                put(s, x, y, FIRE[2 if core else 1] if i < height - 1 else FIRE[0])
    for x in range(12, 20):
        if noise(x, frame, 72) > .4:
            s.set_at((x, 36), FIRE[3])
    for y in range(40, 46):                                      # the hearthstone
        for x in range(3, 29):
            s.set_at((x, y), ramp(FLAG, 4.2 - (y - 40) * .4 - (x > 24) * .7 - (x % 9 == 8) * .8 if y < 44 else 1.4))
    for y in range(40, 43):
        for x in range(10, 22):
            s.set_at((x, y), mix(s.get_at((x, y))[:3], FIRE[1], .18 - (y - 40) * .04))
    soft_outline(s)
    return s


def forge(frame):
    """A smith's forge: a waist-high brick hearth under a stone hood that narrows up into the wall, coals glowing on
    its bed (frame 0-2), the bellows on its left and tongs hung on its right."""
    s = surface(32, 48)
    for y in range(0, 24):                                       # the hood, wider as it comes down
        half = 6 + max(0, y - 6) // 3
        for x in range(16 - half, 16 + half):
            tone = 2.4 - (x - 4) / 24 * 1.2 + (y % 6 == 0) * .5 - (y % 6 == 5) * .7
            s.set_at((x, y), ramp(FLAG, tone + (noise(x // 5, y // 6, 81) - .5) * .7))
    for x in range(4, 28):
        s.set_at((x, 24), FLAG[4])
        s.set_at((x, 25), FLAG[1])
    for y in range(26, 32):                                      # under it, the sooty back wall in the coals' light
        for x in range(6, 26):
            s.set_at((x, y), mix(INK, FIRE[0], .06 + (y - 26) * (.05 + frame * .012)))
    for y in range(32, 45):                                      # the hearth: a bed of coals, and the bricks it stands on
        for x in range(4, 28):
            if y < 37:
                heat = (noise(x, y, 82 + frame) + 1 - abs(x + .5 - 16) / 12) / 2
                rim = y in (32, 36) or x in (4, 27)
                s.set_at((x, y), BRICK[4 if y == 36 or x == 4 else 2] if rim else FIRE[3] if heat > .82 else FIRE[2] if heat > .66 else
                         FIRE[1] if heat > .5 else (150, 48, 26) if heat > .35 else (66, 28, 22))
                continue
            course, row = divmod(y - 37, 3)
            joint = row == 2 or (x + course * 3) % 6 == 5
            s.set_at((x, y), BRICK[0] if joint or y == 44 else ramp(BRICK, 3.2 - (x - 4) / 24 * 1.2 + (row == 0) * .6))
    _picture(s, 0, 36, ("..w.", "..w.", "LLlk", "llkk", "LLlk", "llkk", ".lk."), {"w": WOOD[4], "L": (140, 92, 62), "l": (112, 70, 50), "k": (76, 46, 36)})
    _picture(s, 28, 35, ("s.s", "s.s", ".s.", "m.m", "m.m", "m.m", "d.d"), METAL)
    soft_outline(s)
    return s


def stairs_up():
    """The inn's stairs: one straight flight, the same width from the floor to the dark at the top, up through an
    opening in the back wall, with a string and a newel post either side."""
    s = surface(32, 48)
    for y in range(0, 47):
        for x in range(0, 32):
            if y < 34 and (x in (0, 31) or y < 3):               # the opening's posts and lintel
                s.set_at((x, y), BEAM[4 if x == 0 or y == 0 else 2])
            elif y < 34 and x in (1, 30):
                s.set_at((x, y), BEAM[1])
    for y in range(3, 47):                                       # eleven steps, each a lit tread and a shaded riser
        step, row = divmod(46 - y, 4)
        fade = max(0.0, (step - 3) / 8) ** 1.1                    # and the upper ones lost in the stairwell
        for x in range(2, 30):
            ink = WOOD[(0, 2, 4, 5)[row]]
            if 8 <= x < 24:                                      # a runner up the middle, gold at its edges
                ink = RUG[(0, 0, 2, 2)[row]] if 9 <= x < 23 else RUG[3] if row > 1 else GOLD[0]
            if x in (2, 29):
                ink = WOOD[1]
            s.set_at((x, y), mix(ink, INK, min(.96, fade + (x > 26) * .12)))
    for left in (0, 29):                                         # the strings, and the posts at the foot
        for y in range(34, 47):
            for k in range(3):
                s.set_at((left + k, y), WOOD[4 if k == 0 else 1 if k == 2 else 3])
        for k in range(3):
            s.set_at((left + k, 32), WOOD[5])
            s.set_at((left + k, 33), WOOD[2])
    soft_outline(s)
    return s


def bed(quilt):
    """A bed with its head to the wall, a little longer than whoever sleeps in it: a carved headboard, a pillow, a
    quilt with its sheet turned down, and a footboard."""
    s = surface(16, 32)
    pal = QUILTS[quilt]
    for y in range(0, 26):
        for x in range(1, 15):
            if y < 5:
                ink = WOOD[5 if y == 0 else 2 if y == 4 or x > 12 else 4]
            elif x in (1, 14):
                ink = WOOD[4 if x == 1 else 1]
            elif y < 9:
                ink = LINEN[1] if x in (2, 13) else LINEN[3] if y < 7 and x < 10 else LINEN[2]
            elif y == 9:
                ink = LINEN[0]
            elif y < 12:
                ink = LINEN[3 if y == 10 else 2]
            elif y < 23:
                ink = ramp(pal, 2.6 - (x - 2) / 12 * .9 + (y == 12) * .8 - ((x + y * 2) % 6 == 0) * .7)
            else:
                ink = WOOD[4 if y == 23 else 3 if y == 24 else 1]
            s.set_at((x, y), ink)
    _against_the_wall(s, 26)
    return s


def nightstand():
    """A stand by a bed, with a candle and a book on it."""
    s = surface(16, 22)
    _picture(s, 4, 7, ("55555554", "44444443", "44444443", "22222221", "33333332", "3111111v", "31333312", "313gg312", "31111112", "22222221"),
             {**{str(n): WOOD[n] for n in range(6)}, "v": WOOD[2], "g": GOLD[2]})
    _picture(s, 5, 3, (".f.", ".c.", ".c.", "ooo"), {"f": FIRE[2], "c": LINEN[3], "o": GOLD[1]})
    _picture(s, 8, 7, ("RRR", "www"), {"R": QUILTS[2][1], "w": LINEN[2]})
    _against_the_wall(s, 17)
    return s


def wardrobe():
    """A two-door wardrobe, taller than a person by a hat."""
    s = surface(32, 26)
    for y in range(0, 20):
        for x in range(5, 27):
            if y < 2:
                ink = WOOD[5 if y == 0 else 2]
            elif y > 17:
                ink = WOOD[1 if y == 18 else 0]
            elif x in (5, 26):
                ink = WOOD[4 if x == 5 else 1]
            elif x in (15, 16):
                ink = WOOD[1 if x == 15 else 4]
            else:
                col = (x - 6) if x < 15 else (x - 17)
                sunk = 1 <= col <= 7 and (4 <= y <= 9 or 11 <= y <= 16)
                edge = sunk and (y in (4, 11) or col == 1)
                ink = WOOD[1 if edge else 2 if sunk else 3]
            s.set_at((x, y), ink)
    for x in (14, 17):
        s.set_at((x, 10), GOLD[2])
    _against_the_wall(s, 20)
    return s


def bookcase():
    """Two shelves of books people have left behind, and a stack nobody has put away."""
    s = surface(32, 30)
    _shelf(s, 32, 24, (8, 15, 22))
    rng = random.Random(63)
    spines = ((150, 52, 46), (64, 92, 138), (80, 118, 74), (178, 134, 62), (116, 72, 120), (188, 176, 150))
    for foot in (8, 15, 22):
        x = 3
        while x < 29:
            if rng.random() < .12:
                x += 2
                continue
            ink, tall = rng.choice(spines), rng.choice((4, 5, 5))
            for wide in range(rng.choice((1, 2, 2))):
                for y in range(foot - tall, foot):
                    put(s, x + wide, y, mix(ink, INK, .3 * wide) if y != foot - tall + 1 else mix(ink, (255, 236, 190), .45))
            x += wide + 1
    _against_the_wall(s, 24)
    return s


def anvil():
    """An anvil on its stump, at the hip: the horn to the left, a flat face, a narrow waist and spread feet."""
    s = surface(16, 16)
    ground_shadow(s, 9, 14, 5, 1.2)
    _picture(s, 2, 4, (
        "....hhhhhhh.",
        ".hhsssssssm.",
        "...dsssmd...",
        "....msmd....",
        "...hsssmd...",
        "..tttttttt..",
        "..uTTTTTTv..",
        "..uuvuuvuv..",
        "..xxvxxvxx.."), {**METAL, "t": BARK[4], "T": BARK[3], "u": BARK[2], "v": BARK[1], "x": BARK[1]})
    soft_outline(s)
    return s


def grindstone():
    """A round grindstone turning in its trough, with a crank to work it."""
    s = surface(16, 16)
    ground_shadow(s, 9, 14.2, 5.5, 1.1)
    for y in range(2, 13):
        for x in range(2, 12):
            d = sqrt((x + .5 - 7) ** 2 + (y + .5 - 7) ** 2)
            if d <= 4.2:
                light = (x + .5 - 7) + (y + .5 - 7)
                s.set_at((x, y), FLAG[5 if light < -3 else 3 if light < 3 else 2] if d > 3.1 else FLAG[1] if d > 2.5 else FLAG[3 if light < 1 else 2])
    _picture(s, 6, 6, ("sm....", "mddddh", ".....b"), {**METAL, "b": WOOD[4]})
    _picture(s, 2, 10, ("Bbbbbbbbbb", "BaAaaaAaac", "Bccccccccc", "B........c"),
             {"B": WOOD[4], "b": WOOD[3], "c": WOOD[1], "a": (70, 104, 128), "A": (128, 164, 184)})
    soft_outline(s)
    return s


def rack_swords():
    """Five swords stood point down in a rack to the waist: pommel, grip and guard above the rail, the blades below it."""
    s = surface(32, 26)
    for x in range(3, 29):
        for y in range(11, 19):
            s.set_at((x, y), mix(WOOD[1], INK, .35))                                  # the back board, in shade
        for y, tone in ((9, 5), (10, 2), (19, 4), (20, 2)):
            s.set_at((x, y), WOOD[tone])
    for x in (1, 28):
        for y in range(7, 21):
            for k in range(3):
                s.set_at((x + k, y), WOOD[5 if y == 7 else 4 if k == 0 else 1 if k == 2 else 3])
    for i, x in enumerate((4, 9, 14, 19, 24)):
        fine = i % 2 == 0
        inks = {**METAL, "p": GOLD[3] if fine else STEEL[4], "q": GOLD[2] if fine else STEEL[2], "l": BARK[2] if fine else (70, 60, 92), "e": BARK[1] if fine else (48, 42, 66)}
        _picture(s, x, 4, (".p..", ".l..", ".e..", "pqqq", *(".hm.",) * 11), inks)
    for x in range(3, 29):
        s.set_at((x, 19), WOOD[4])
    _against_the_wall(s, 21)
    return s


def rack_axes():
    """Two axes, a war hammer and a mace hung on a board, heads up, the board standing to the shoulder."""
    s = surface(32, 26)
    for x in range(3, 29):
        for y in range(6, 19):
            s.set_at((x, y), mix(WOOD[1], INK, .35))
        for y, tone in ((5, 5), (6, 2), (12, 4), (13, 2), (19, 4), (20, 2)):
            s.set_at((x, y), WOOD[tone])
    for x in (1, 28):
        for y in range(4, 21):
            for k in range(3):
                s.set_at((x + k, y), WOOD[5 if y == 4 else 4 if k == 0 else 1 if k == 2 else 3])
    haft = {"w": BARK[4], "W": BARK[3], "l": BARK[1], "g": GOLD[2]}
    heads = ((5, ("hsswW..", "hsmwW..", "ssmwW..", ".smwW..", "...wW..")), (10, (".hsssm.", ".hssmd.", ".ggggg.", "...wW..", "...wW..")),
             (16, ("..hsm..", ".hssmd.", ".hsmmd.", "..smd..", "...wW..")), (22, ("hsswWsh", "hsmwWsm", "ssmwWmm", ".smwWm.", "...wW..")))
    for x, rows in heads:
        _picture(s, x, 2, (*rows, *("...wW..",) * 8, "...ll..", "...ll..", "...gg.."), {**METAL, **haft})
    for x in range(3, 29):
        if s.get_at((x, 13))[:3] == WOOD[2][:3] or x % 6 != 3:
            put(s, x, 19, WOOD[4])
    _against_the_wall(s, 21)
    return s


def coal_bin():
    """Charcoal for the forge, in a low plank bin."""
    s = surface(16, 16)
    ground_shadow(s, 9, 14.2, 5.5, 1.1)
    for y in range(4, 10):
        for x in range(2, 14):
            if (x - 8) ** 2 / 36 + (y - 9) ** 2 / 26 <= 1:
                lump = noise(x // 2, y // 2, 171)
                s.set_at((x, y), (78, 78, 90) if lump > .8 and (x + y) % 2 else (48, 46, 56) if lump > .4 else (28, 26, 34))
    for y in range(9, 14):
        for x in range(2, 14):
            s.set_at((x, y), WOOD[5 if y == 9 else 1 if y == 11 or x == 13 else 3 if y < 11 else 2])
    for x in (2, 13):
        s.set_at((x, 8), WOOD[4])
    soft_outline(s)
    return s


def quench_trough():
    """The trough beside the anvil. A blade is only as good as the water it goes into."""
    s = surface(16, 16)
    ground_shadow(s, 9, 14.2, 5.8, 1.1)
    for y in range(6, 14):
        for x in range(1, 15):
            if y < 10:
                rim = x in (1, 2, 13, 14) or y == 6
                s.set_at((x, y), WOOD[5 if y == 6 or x == 1 else 3] if rim else (70, 112, 140) if y > 7 else (44, 74, 98))
            else:
                s.set_at((x, y), WOOD[5 if y == 10 else 1 if y == 13 or x == 14 else 3 if y == 11 else 2])
    for x, y in ((5, 8), (6, 8), (9, 9), (10, 9)):
        s.set_at((x, y), (156, 196, 212))
    for x in (4, 11):
        for y in range(10, 14):
            s.set_at((x, y), IRON[3 if x == 4 else 2])
    soft_outline(s)
    return s


def rack_spears():
    """Two spears and a halberd in a stand, heads up, a head taller than whoever carries one."""
    s = surface(16, 28)
    for y, tone in ((13, 4), (14, 2), (20, 4), (21, 2)):
        for x in range(2, 14):
            s.set_at((x, y), WOOD[tone])
    for x in (1, 13):
        for y in range(12, 23):
            s.set_at((x, y), WOOD[4 if x == 1 else 3])
            s.set_at((x + 1, y), WOOD[2 if x == 1 else 1])
    for x, top, head in ((4, 5, ("h..", "sm.", "sm.")), (7, 0, (".h..", ".sh.", ".ssm", ".smd", ".sm.")), (12, 5, ("h..", "sm.", "sm."))):
        for y in range(top + 3, 21):
            s.set_at((x, y), WOOD[4])
        _picture(s, x - (len(head[0]) == 4), top, head, METAL)
    for x in range(2, 14):
        s.set_at((x, 14), WOOD[2])
        s.set_at((x, 21), WOOD[2])
    _against_the_wall(s, 23)
    return s


def _cask(s, cx, foot):
    """A barrel to the hip, seen from above and in front: a lid in its chime ring, bowed staves and three hoops."""
    tall, ry = 7.6, 1.7
    top = foot - tall
    half = lambda y: 3.9 + .9 * sin(pi * max(0.0, min(1.0, (y - top) / tall)))
    for y in range(int(top - ry), int(foot + ry) + 1):
        for x in range(int(cx - 5), int(cx + 6)):
            yy = y + .5
            dx = (x + .5 - cx) / half(yy)
            if abs(dx) >= 1:
                continue
            arc = ry * sqrt(1 - dx * dx)
            lid = ((x + .5 - cx) / half(top)) ** 2 + ((yy - top) / ry) ** 2
            if lid <= 1:
                put(s, x, y, WOOD[(5 if yy < top else 2) if lid > .5 else 4 - ((x - int(cx)) % 3 == 1)])
            elif top + arc <= yy <= foot + arc:
                down = round(yy - top - arc)
                if down in (1, 4, 7):
                    put(s, x, y, IRON[3 if dx < -.3 else 2 if dx < .3 else 1])
                else:
                    put(s, x, y, WOOD[max(1, min(4, int(3.6 - dx * 1.5)) - (x % 3 == 0))])


def barrel():
    s = surface(16, 16)
    ground_shadow(s, 9.5, 14, 4.6, 1.2)
    _cask(s, 8, 12.4)
    soft_outline(s)
    return s


def weapon_barrel():
    """A barrel stood full of blades somebody means to get to, hilts up."""
    s = surface(16, 20)
    ground_shadow(s, 9.5, 18, 4.6, 1.2)
    _cask(s, 8, 16.4)
    for x, y, rows, fine in ((4, 3, (".p.", ".l.", "qqq", ".s.", ".m."), True), (7, 1, (".p.", ".l.", ".l.", "qqq", ".s.", ".s.", ".m."), False),
                             (10, 4, (".p.", ".l.", "qqq", ".m."), True)):
        _picture(s, x - 1, y, rows, {**METAL, "p": GOLD[3] if fine else STEEL[4], "q": GOLD[2] if fine else STEEL[2], "l": BARK[2]})
    soft_outline(s)
    return s


def crate():
    """A crate to the hip, its lid showing."""
    s = surface(16, 16)
    ground_shadow(s, 9.5, 14.2, 5, 1.2)
    T._crate(s, 3, 6, 10, 8, 4, 150)
    soft_outline(s)
    return s


def crates():
    """Three crates: a big one with a small one on its lid, and another beside it."""
    s = surface(32, 24)
    ground_shadow(s, 17, 22.2, 12, 1.4)
    return _heap(s, (T._crate, 4, 12, 12, 10, 4, 151), (T._crate, 6, 5, 9, 6, 3, 152), (T._crate, 17, 14, 10, 8, 4, 153))


_STAND = ("....WX....", "....WX....", "..WWWWXX..")


def armor_mail():
    """A mail shirt on a stand, under an open helm: the size of the person it was made for."""
    s = surface(16, 20)
    ground_shadow(s, 8.8, 18, 4.4, 1)
    _picture(s, 3, 1, (
        "....hs....",
        "...hssm...",
        "..hsssmd..",
        "..gggggo..",
        "..siiimd..",
        "...msmd...",
        ".smsmsmdd.",
        "smsmsmsmdd",
        "ms.msmsd.d",
        "sm.smsmd.d",
        "...bbgbb..",
        "..smsmsmd.",
        "..msmsmdd.",
        "..s.sm.dd.", *_STAND), {**METAL, "b": BARK[2], "W": WOOD[4], "X": WOOD[2]})
    soft_outline(s)
    return s


def armor_plate():
    """A suit of plate on a stand: a visored helm with a plume, pauldrons, and a breastplate catching the light."""
    s = surface(16, 20)
    ground_shadow(s, 8.8, 18, 4.4, 1)
    _picture(s, 3, 1, (
        "....hsrr..",
        "...hssmrr.",
        "..hsssmdr.",
        "..iigiimd.",
        "..hsgsmd..",
        "...msmd...",
        "hss.gg.mmd",
        "hsmhhssmsd",
        ".mdhhssdmd",
        "...hhsmd..",
        "...hssmd..",
        "...gggoo..",
        "..hsmsmmd.",
        "..sm.ds.d.", *_STAND), {**METAL, "r": (184, 48, 50), "W": WOOD[4], "X": WOOD[2]})
    soft_outline(s)
    return s


def shield_rack():
    """Three shields stood along a rail, each as big as the arm it goes on: a round one of boards with an iron boss, a
    kite shield with a chevron, and a steel one."""
    s = surface(32, 22)
    for x in range(1, 31):
        for y, tone in ((7, 5), (8, 2), (15, 4), (16, 2)):
            s.set_at((x, y), WOOD[tone])
    for x in (1, 29):
        for y in range(5, 17):
            s.set_at((x, y), WOOD[4 if x == 1 else 3])
            s.set_at((x + 1, y), WOOD[2 if x == 1 else 1])
    rings = lambda inks: {**METAL, **inks}
    _picture(s, 4, 6, ("..hhss..", ".hbbcbs.", "hbbhhcbm", "hbbhscbm", "sbbsmcbm", "sbbccbbd", ".sbbcbd.", "..mmdd.."),
             rings({"b": WOOD[4], "c": WOOD[2]}))
    _picture(s, 12, 4, ("hhhhssss", "hBBBNNNm", "hBBGGNNm", "hBGGGGNm", "hGGBNGGm", "hGBBNNGm", "sBBBNNNm", ".sBBNNm.", "..sBNm..", "...sm..."),
             rings({"B": QUILTS[2][1], "N": QUILTS[2][0]}))
    _picture(s, 20, 6, ("..hhss..", ".hssmms.", "hssssmmm", "hssGgmmd", "ssmgomdd", "ssmmmmdd", ".smmmdd.", "..mddd.."), METAL)
    _against_the_wall(s, 17)
    return s


def _shelf(s, w, h, shelves):
    """An open shelving unit against the wall, h tall, its back in shade."""
    for y in range(h):
        for x in range(w):
            if x == 0 or y == 0:
                ink = WOOD[4]
            elif x == w - 1:
                ink = WOOD[1]
            else:
                ink = mix(WOOD[1], INK, .4)
            s.set_at((x, y), ink)
    for sy in shelves:
        for x in range(1, w - 1):
            s.set_at((x, sy), WOOD[4])
            s.set_at((x, sy + 1), WOOD[2])


def helm_shelf():
    """Helms on a shelf (a nasal helm, a kettle hat, a great helm), and folded gambesons, gauntlets and boots below."""
    s = surface(32, 30)
    _shelf(s, 32, 24, (8, 15, 22))
    _picture(s, 3, 2, ("..hs..", ".hssm.", "hsssmm", "gggggo", "siismd", ".s.sm."), METAL)
    _picture(s, 12, 3, ("..hssm..", "..hssm..", "..ggoo..", "hsssssmd", ".kkkkkk."), METAL)
    _picture(s, 23, 2, (".hssm.", "hsgsmd", "iigiid", "hsgsmd", "sisimd", ".smmd."), METAL)
    cloth = {**METAL, "P": QUILTS[0][2], "p": QUILTS[0][3], "N": QUILTS[2][1], "n": QUILTS[2][2], "v": LINEN[0], "V": LINEN[2], "b": BARK[3], "B": BARK[2], "c": BARK[1]}
    _picture(s, 3, 10, ("ppppppp", "PPPPPPP", "VVVVVVV", "vvvvvvv", "nnnnnnn"), cloth)
    _picture(s, 3, 19, ("VVVVVVV", "ppppppp", "PPPPPPP"), cloth)
    for x in (13, 18, 24):
        _picture(s, x, 10, ("s.sm", "hssm", ".hs.", "gggo", "hsmd"), cloth)
    for x in (13, 21):
        _picture(s, x, 18, ("bB.bB.", "bB.bB.", "bB.bB.", "bBBbBB"), cloth)
    _against_the_wall(s, 24)
    return s


def _heap(s, *pieces):
    """Set pieces down one in front of another, each with its own rim: (draw, where it goes...)."""
    for draw, *where in pieces:
        one = surface(*s.get_size())
        draw(one, *where)
        soft_outline(one)
        s.blit(one, (0, 0))
    return s


def _pot(s, x, foot, lid=False):
    """A clay crock, or a lidded jar of something green."""
    inks = {"P": CLAY_POT[3], "p": CLAY_POT[2], "q": CLAY_POT[1]} if not lid else {"P": (166, 196, 172), "p": (110, 142, 118), "q": (70, 96, 82), "l": WOOD[4]}
    _picture(s, x, foot - 4 - lid, ("lll.",) * lid + ((".pp.", "Pppq", "Pppq", ".pq.") if not lid else ("Ppq.", "Ppq.", "Ppq.", "Ppq.")), inks)


def shelf_jars():
    """General goods: crocks and jars, loaves, a cheese, and a box and a coil of rope at the bottom."""
    s = surface(32, 30)
    _shelf(s, 32, 24, (8, 15, 22))
    bread = {"b": (218, 164, 92), "B": (176, 118, 60), "g": GOLD[3], "G": GOLD[2], "o": GOLD[1], "h": GOLD[0]}
    for foot, row in ((8, "jjc.cjL"), (15, "cLKjcj")):
        x = 3
        for ch in row:
            if ch in "jc":
                _pot(s, x, foot, ch == "j")
            elif ch == "L":
                _picture(s, x, foot - 2, (".bb.", "bBBB"), bread)
            elif ch == "K":
                _picture(s, x, foot - 3, ("gggg", "GGho", "GGGo"), bread)
            x += 2 if ch == "." else 4 + (ch != "j")
    _picture(s, 3, 18, ("bbbbbbb", "BBBBBBv", "vvvvvvv", "BBBBBBv"), {"b": WOOD[5], "B": WOOD[3], "v": WOOD[1]})
    _picture(s, 14, 18, ("..RRRR..", ".RqqqqQ.", "RrRRRrrQ", ".QqqqQQ."), {"R": STRAW[4], "r": STRAW[2], "q": STRAW[0], "Q": STRAW[1]})
    _pot(s, 25, 22)
    _against_the_wall(s, 24)
    return s


CLAY_POT = ((90, 46, 30), (128, 70, 44), (166, 100, 62), (196, 132, 86))


def shelf_potions():
    """Potions and tonics in stoppered flasks, with boxes below."""
    s = surface(32, 30)
    _shelf(s, 32, 24, (8, 15, 22))
    for foot, row in ((8, (0, 1, 2, 0, 3, 1, 4)), (15, (1, 2, 4, 0, 0, 3, 2))):
        for i, which in enumerate(row):
            color = POTIONS[which]
            _picture(s, 3 + i * 4, foot - 5, (".k.", ".n.", "hpp", "ppd", "ppd"),
                     {"k": (160, 118, 72), "n": mix(color, (255, 255, 255), .25), "h": mix(color, (255, 255, 255), .6), "p": color, "d": mix(color, INK, .35)})
    for x in (3, 12, 21):
        _picture(s, x, 18, ("bbbbbbb", "BBBgBBv", "BBBBBBv", "vvvvvvv"), {"b": WOOD[5], "B": WOOD[3], "v": WOOD[1], "g": GOLD[2]})
    _against_the_wall(s, 24)
    return s


def gourds():
    """Three yellow gourds in a heap, ribbed, with curled stalks."""
    s = surface(16, 16)
    ground_shadow(s, 8.8, 14, 5.4, 1.2)
    inks = {str(n): T.GOURD[n] for n in range(5)}
    inks["g"], inks["G"] = (84, 96, 40), (62, 74, 32)
    one = ("...G.", "..g..", ".343.", "34321", "33221", ".211.")
    return _heap(s, *((_picture, x, y, one, inks) for x, y in ((6, 4), (3, 8), (9, 8))))


def sacks():
    """Two sacks of meal, one stood in front of the other."""
    s = surface(16, 16)
    ground_shadow(s, 8.6, 14, 6.6, 1.2)
    return _heap(s, (_sack, 6, 2, T.BURLAP), (_sack, 1, 5, T.BURLAP))


# What each shop keeps on its counter, either side of whoever is behind it: (x, top, rows).
SCALES = (".....G.....", ".ggggggggg.", ".o...g...o.", "ggg..g..ggg", ".o...g...o.", ".....g.....", "...ooooo...")
ON_TOP = {
    "inn": ((4, 3, ("WWW.", "smd.", "smdd", "smd.")), (9, 5, ("WWW.", "smd.", "smdd", "smd.")),
            (33, 5, (".WWWWvWWWW.", "W~~~WvW~~~W", "WWWWWvWWWWW", "rrrrrrrrrrr"))),
    "arms": ((3, 5, ("..hsm......", "..smdbbbbbb", "..smd......")), (36, 0, ("WWWWWWW", "W~~~~~W", "WWWWWWW", "W~~~~WW", "WWWWWrW", "WWWWWWw", "vvvvvvv"))),
    "armour": ((4, 3, ("ppppppp.", "PPPPPPPp", "nnnnnnn.", "NNNNNNNn", "vvvvvvv.")), (35, 4, (".hsssm.", "hsggsmd", "ssoosmd", ".mmddd."))),
    "goods": ((3, 3, SCALES), (34, 1, (".CC.", "jJJj", "JJjk", "JJjk", "Jjjk", ".jk.")), (40, 6, (".Gg", "Ggo"))),
    # Emeric's bench: a lens on its stand, a bit of each stone's glass, and the end of somebody's thread.
    "glass": ((3, 1, (".ggg.", "gCCCg", "gCCWg", "gCCCg", ".ggg.", "..o..", ".ooo.")),
              (12, 5, (".aA.", "aaAA", "aAAz", ".Az.")), (18, 6, (".e.", "eEE", "EEf")), (23, 5, (".W.", "WWC", "WCC", ".C.")), (28, 6, (".q.", "qQQ", "Qxx")),
              (34, 4, ("..WWWWW.", "..W~~~W.", "..WW~WW.", "q.WWWWW.", ".q......", "..qqqqqq"))),
    # Nessa's: the licence ledger lying open, a stamp, and a hand bell.
    "roost": ((4, 5, (".WWWWvWWWW.", "W~~~WvW~~~W", "WWWWWvWWWWW", "rrrrrrrrrrr")), (20, 5, (".qQ.", ".qQ.", "qQQx")), (35, 3, ("..o..", ".gGo.", ".gGo.", "gGGoo", ".mmm."))),
}


def counter(shop):
    """A shop counter three tiles long and waist high: whoever serves behind it shows from the belt up."""
    w, top, deep, tall = 3 * TILE, 5, 8, 8
    s = surface(w, 23)
    ground_shadow(s, w / 2, 21.6, w / 2 - 1, 1.3)
    for x in range(1, w - 1):
        for y in range(top, top + deep):
            s.set_at((x, y), WOOD[5 if y == top or x == 1 else 3 if y == top + 4 else 4])        # two boards
        for y in range(top + deep, top + deep + tall):
            row, col = y - top - deep, (x - 1) % 15
            if row == 0:
                ink = WOOD[5]                                                                      # the lip
            elif row == tall - 1:
                ink = WOOD[0]
            elif col == 0 or x == w - 2 or row == 1:
                ink = WOOD[2]
            else:
                ink = WOOD[1] if row == 2 or col == 1 else WOOD[3] if row == tall - 2 or col == 14 else WOOD[2]    # a sunk panel
            s.set_at((x, y), ink)
    inks = {**METAL, **PAPER, "b": WOOD[2], "P": QUILTS[0][2], "p": QUILTS[0][3], "N": QUILTS[2][1], "n": QUILTS[2][2],
            "C": LINEN[2], "J": CLAY_POT[3], "j": CLAY_POT[2], "k": CLAY_POT[1],
            "a": (150, 206, 244), "A": (72, 122, 206), "z": (40, 66, 132), "e": (134, 118, 168), "E": (74, 60, 104), "f": (44, 34, 64),
            "q": (214, 92, 92), "Q": (164, 40, 52), "x": (100, 24, 38)}
    for x, y, rows in ON_TOP[shop]:
        for dx in range(max(map(len, rows))):                                                      # what it stands in
            if y + len(rows) < top + deep and dx < len(rows[-1]) and rows[-1][dx] != ".":
                put(s, x + dx + 1, y + len(rows), WOOD[3])
        _picture(s, x, y, rows, inks)
    soft_outline(s)
    return s


# --- the mill's machinery ------------------------------------------------------------------------
# The mill's gearing: the great spur wheel turns on the main shaft at MILL_GEAR_Y px down
# from the top of the room, and its cogs drive a stone nut on each pair of millstones,
# up on the stones' spindles at the same height.
MILL_GEAR_Y = 70
WHEEL_RX, WHEEL_RY = 62, 15
NUT_X = 44            # the stone nut's centre, from the left of the (unflipped) millstones sprite


def millstones(flip=False):
    """A pair of millstones in their wooden tun on a low platform, waist high: the hopper above on its horse frame
    feeding grain to the eye of the runner stone, a spout of meal into a sack at the front, and the stone spindle rising
    from the platform to the stone nut, a small cog wheel up at the height of the great spur wheel. Flipped, the spindle
    is on the left, so the right-hand pair's nut meets the spur wheel too."""
    s = surface(48, 72)
    ground_shadow(s, 27, 69.5, 21, 1.8)
    _box(s, 2, 58, 44, 5, 5, WOOD, WOOD, seed=101)
    cx, top, tall, rx, ry = 22, 52, 7, 13, 4
    for y in range(top - ry - 1, top + tall + ry + 1):
        for x in range(cx - rx, cx + rx):
            dx = (x + .5 - cx) / rx
            arc = ry * sqrt(max(0.0, 1 - dx * dx))
            if y + .5 < top - arc or y + .5 > top + tall + arc:
                continue
            if y + .5 < top + arc:
                rr = sqrt(dx * dx + ((y + .5 - top) / ry) ** 2)
                s.set_at((x, y), ramp(WOOD, 4.4 - dx * .8) if rr > .8 else ramp(FLAG, 3.8 - dx * .8 - (int(rr * 5) % 2) * .5))   # the tun's rim, the runner stone
            else:
                board = int((asin(max(-1.0, min(1.0, dx))) + pi / 2) / .4)
                hoop = round(y + .5 - top - arc) in (2, 6)
                s.set_at((x, y), IRON[2 if dx < 0 else 1] if hoop else ramp(WOOD, 3.0 - dx * 1.4 - (board % 2) * .5))
    for y in range(4, 61):                                       # the spindle, up from the platform to the stone nut
        band = y % 12 == 0
        s.set_at((NUT_X, y), IRON[3] if band else WOOD[3])
        s.set_at((NUT_X + 1, y), IRON[1] if band else WOOD[1])
    for x in (cx - 9, cx + 7):                                   # the horse frame, the hopper on it and the shoe
        for y in range(40, 53):
            s.set_at((x, y), WOOD[4 if x < cx else 3])
            s.set_at((x + 1, y), WOOD[1])
    for y in range(38, 46):
        half = 8 - (y - 38) * .8
        for x in range(round(cx - half), round(cx + half)):
            s.set_at((x, y), WOOD[5] if y == 38 else STRAW[4 - (x % 3 == 0) - (y == 40)] if y < 41 and abs(x + .5 - cx) < half - 1 else
                     ramp(WOOD, 3.6 - (x - cx + half) / (2 * half) * 1.4))
    for y in range(46, 51):
        s.set_at((cx, y), STRAW[3])
        s.set_at((cx + 1, y), WOOD[2])
    s.set_at((cx, 51), INK)
    s.set_at((cx + 1, 51), INK)
    _picture(s, cx - 4, 62, (                                    # the sack it runs into, its mouth rolled down
        ".FFFFFf.", "3FFFFff1", "33222211", ".222111.", ".232211.", ".222111.", ".111100."),
             {**{str(n): SACKING[n] for n in range(5)}, "F": FLOUR[3], "f": FLOUR[2]})
    # The stone nut: a small cog wheel on the spindle's head, seen from above.
    for y in range(0, 9):
        for x in range(NUT_X - 5, NUT_X + 7):
            dx, dy = (x + .5 - NUT_X - 1) / 5.5, (y + .5 - 3.5) / 2.6
            r = dx * dx + dy * dy
            if r <= 1 and 0 <= x < 48:
                s.set_at((x, y), ramp(WOOD, 3.8 - dx * 1.0 - (dy > .3) * 1.2))
            elif r <= 1.5 and (x + y) % 2 == 0 and 0 <= x < 48:
                s.set_at((x, y), ramp(WOOD, 2.8 - dx))               # its cogs
    soft_outline(s)
    return pygame.transform.flip(s, True, False) if flip else s


def hoist():
    """The sack hoist's chain hanging down through the trap, with a full sack on its hook."""
    s = surface(16, 48)
    for y in range(0, 36):
        s.set_at((8, y), IRON[3] if y % 3 else IRON[1])
    for x, y in ((7, 35), (7, 36), (8, 37), (9, 36)):
        s.set_at((x, y), IRON[2])
    _sack(s, 4, 37)
    soft_outline(s)
    return s


def _sack(s, x, y, cloth=None):
    """A full sack to the hip, its neck gathered and tied: square in the shoulder, sagging at the foot."""
    cloth = cloth or SACKING
    _picture(s, x, y, (
        "...3.42..",
        "....tt...",
        "..34432..",
        ".3443322.",
        ".3433332.",
        ".3433322.",
        "334333221",
        "333333221",
        ".3222211."), {**{str(n): cloth[n] for n in range(5)}, "t": TWINE[1]})


def flour_sacks():
    """Three full flour sacks: two stood side by side and one set on top."""
    s = surface(32, 20)
    ground_shadow(s, 16.5, 18, 11, 1.2)
    return _heap(s, (_sack, 6, 9), (_sack, 16, 9), (_sack, 11, 1))


SACKING = ((104, 92, 72), (146, 134, 110), (184, 174, 150), (214, 206, 184), (234, 230, 214))


def wheelbarrow():
    """A wooden barrow half full of grain, about as long as whoever pushes it is tall."""
    s = surface(32, 16)
    ground_shadow(s, 17, 14.2, 10, 1.1)
    _picture(s, 5, 3, (
        ".......GgGGgGg......",
        ".....GgGGgGGgGgG....",
        "WWWWBBBBBBBBBBBBB...",
        "wwwwwbbbbbbbbbbbv...",
        ".....wbbbbbbbbbv.kk.",
        "......wbbbbbbbvBkwwk",
        "......wvvvvvvvwwwxwk",
        "......w......w.kwwk.",
        "......w......w..kk.."), {"G": STRAW[4], "g": STRAW[2], "W": WOOD[5], "w": WOOD[2], "B": WOOD[5], "b": WOOD[3], "v": WOOD[1], "k": IRON[1], "x": IRON[3]})
    soft_outline(s)
    return s


def fern():
    """A fern in a clay pot, to the shoulder."""
    s = surface(16, 18)
    ground_shadow(s, 9, 16.4, 4, 1)
    _picture(s, 4, 11, ("PPPpppqq", ".Pppqqq.", ".Pppqqq.", "..Pppq..", "..Pppq.."),
             {"P": CLAY_POT[3], "p": CLAY_POT[2], "q": CLAY_POT[1]})
    for reach, rise, tone in ((-6, 3.5, 2), (6, 3.5, 1), (-5, 7, 3), (5, 7, 2), (-2.5, 9.5, 4), (2.5, 9.5, 3), (0, 8.5, 3)):
        for i in range(11):                                      # each frond goes up, over and down
            t = i / 10
            x, y = 8 + reach * t, 11 - rise * sin(t * pi * .72)
            put(s, x, y, LEAF[min(5, tone + (t < .75))])
            if .15 < t < .95:
                put(s, x, y + 1, LEAF[tone if i % 2 else max(0, tone - 1)])
    soft_outline(s)
    return s


def spurwheel(frame):
    """The mill's main upright shaft, from its bearing on the floor up out of sight, and the
    great spur wheel turning on it overhead: four arms crossing at the shaft, a deep rim, and
    cogs standing on the rim's top. The rim's far side passes behind the shaft and its near
    side in front. Frames 0-3 turn it a quarter cog each."""
    W, H = 144, 128
    s = surface(W, H)
    cx = W // 2
    wy = MILL_GEAR_Y - (9 * TILE - H)                          # the room's gear height, in this sprite
    rx, ry = WHEEL_RX, WHEEL_RY
    ground_shadow(s, cx + 5, H - 3, 12, 2)
    _box(s, cx - 9, H - 12, 18, 4, 7, WOOD, WOOD, seed=110)

    def wheel(half):
        """Draw the wheel's far (half < 0) or near (half > 0) side."""
        for y in range(wy - ry - 4, wy + ry + 8):
            for x in range(W):
                dx, dy = (x + .5 - cx) / rx, (y + .5 - wy) / ry
                if (dy < 0) != (half < 0):
                    continue
                r = sqrt(dx * dx + dy * dy)
                angle = (pi + atan2(dy, dx)) / (2 * pi)
                if r <= 1:
                    if r > .78:
                        cog = r > .86 and int((angle * 56 + frame / 4) % 1 * 2) == 0
                        tone = 4.3 - dx * .9 - (dy > 0) * .5 + (cog * .7) - (not cog and r > .86) * .5
                        s.set_at((x, y), ramp(WOOD, tone))                    # the rim's top and its cogs
                    elif r > .12 and any(abs((angle * 4) % 1 - k) < .03 for k in (0, 1)):
                        s.set_at((x, y), ramp(WOOD, 3.5 - dx * .8))          # an arm
                # The rim's outer face below its top, on the near side.
        if half > 0:
            for x in range(W):
                dx = (x + .5 - cx) / rx
                if abs(dx) >= 1:
                    continue
                front = wy + ry * sqrt(1 - dx * dx)
                for k in range(1, 6):
                    put(s, x, int(front + k), ramp(WOOD, 2.6 - dx * 1.1 - k * .15) if k != 3 else IRON[2 if dx < 0 else 1])

    wheel(-1)
    # The shaft, eight-sided, lit on its left faces, iron-banded.
    for y in range(0, H - 9):
        for x in range(cx - 6, cx + 6):
            face = (x - (cx - 6)) // 3
            tone = (4.0, 3.2, 2.4, 1.6)[face]
            band = y % 32 in (0, 1)
            s.set_at((x, y), IRON[2 + (face < 2)] if band else ramp(WOOD, tone + (noise(x, y // 4, 111) - .5) * .4))
    wheel(1)
    soft_outline(s)
    return s


def ladder():
    """A ladder up through the hatch in the ceiling."""
    s = surface(16, 56)
    for y in range(0, 6):
        for x in range(0, 16):
            s.set_at((x, y), mix(INK, BEAM[1], y / 8))
    for y in range(2, 55):
        for x, c in ((3, WOOD[4]), (4, WOOD[2]), (11, WOOD[3]), (12, WOOD[1])):
            s.set_at((x, y), c)
        if y % 6 == 4:
            for x in range(5, 11):
                s.set_at((x, y), WOOD[4])
                s.set_at((x, y + 1), WOOD[1])
    soft_outline(s)
    return s


def stall_back():
    """The inside of a stall, three tiles wide: boards at its back and down one side, deep straw, a rack of hay."""
    s = surface(48, 40)
    for y in range(8, 40):
        for x in range(48):
            if y < 14:
                s.set_at((x, y), mix(ramp(WOOD, 1.4 + (noise(x // 6, y, 81) - .5) - (x % 6 == 5)), INK, .3))
            else:
                deep = 2.5 + (noise(x, y, 82) - .5) * 2.4 - max(0, 18 - y) * .4 - (x < 8) * .7
                s.set_at((x, y), ramp(T.STRAW, deep) if noise(x // 2, y // 2, 83) > .14 else FLOORWOOD[1])
    for y in range(0, 38):                                   # the partition, end on, at the left
        for x in range(4):
            s.set_at((x, y), ramp(WOOD, (5 if y < 2 else 4, 3.4, 2.4, 1.2)[x]))
    for y in range(9, 19):                                   # the hay rack
        for x in range(32, 47):
            if (x - 32) % 4 == 0 or y in (11, 18):
                s.set_at((x, y), WOOD[3 if y != 18 else 1])
            elif y > 9 or noise(x, y, 84) > .4:
                s.set_at((x, y), ramp(T.STRAW, 2.6 + (noise(x, y, 85) - .5) * 2.4))
    return s


def stall_gate():
    """The front of a stall: posts and three rails, with a slate on it for whoever lives there."""
    s = surface(48, 20)
    for y, tone in ((4, 5), (5, 3), (6, 1), (10, 4.6), (11, 2.6), (12, 1), (16, 4), (17, 2)):
        for x in range(48):
            s.set_at((x, y), ramp(WOOD, tone + (noise(x // 5, y, 86) - .5) * .7))
    for px in (0, 44):
        for y in range(1, 20):
            for x in range(4):
                s.set_at((px + x, y), ramp(WOOD, 5 if y < 3 else (4.4, 3.4, 2.6, 1.3)[x]))
    for y in range(7, 13):
        for x in range(18, 30):
            s.set_at((x, y), WOOD[4] if y == 7 or x == 18 else WOOD[1] if y == 12 or x == 29 else (52, 60, 66))
    for x in (20, 21, 23, 24, 25, 27):
        s.set_at((x, 9 + x % 2), (188, 196, 192))
    soft_outline(s)
    return s


def saddles():
    """Two saddles side on over a rail, each with its cloth and a stirrup hanging."""
    s = surface(32, 26)
    ground_shadow(s, 17, 24.4, 14, 1.4)
    for x in (2, 28):
        for y in range(11, 25):
            s.set_at((x, y), WOOD[4])
            s.set_at((x + 1, y), WOOD[1])
    for x in range(1, 31):
        for y, tone in ((11, 5), (12, 3), (13, 1)):
            s.set_at((x, y), WOOD[tone])
    hide = {"h": (200, 136, 84), "l": (160, 98, 56), "m": (124, 72, 42), "d": (86, 48, 30), "g": GOLD[2], "i": IRON[3]}
    side = ("..........h..", "hh.......hlm.", "hlh.....hllm.", ".hllhhhhllm..", "..mllllllmd..", ".crmmmmmmdrC.", ".crrmllmdrrC.", ".crrmllmdrrC.",
            ".crrmllmdrrC.", ".crrrmmdrrrC.", ".crrrrdrrrrC.", ".ggggggggggg.", ".....d.......", ".....i.......", "....i.i......", "....iii......")
    for x0, (red, deep) in ((3, ((178, 58, 44), (128, 38, 36))), (16, ((52, 100, 92), (34, 68, 66)))):
        _picture(s, x0, 5, side, {**hide, "c": red, "r": red, "C": deep})
    soft_outline(s)
    return s


def feed_bin():
    """A lidded bin with the lid up and a scoop in the corn."""
    s = surface(16, 20)
    ground_shadow(s, 9.5, 18.6, 6.5, 1.3)
    for y in range(2, 8):
        for x in range(2, 14):
            s.set_at((x, y), ramp(WOOD, 4.2 - (y == 7) * 2 - (x == 13) * 1.4 + (y == 2) * .8))
    for y in range(8, 11):
        for x in range(2, 14):
            s.set_at((x, y), ramp(T.STRAW, 3.4 + (noise(x, y, 87) - .5) * 2.4))
    for x, y in ((9, 8), (10, 7), (11, 6), (8, 9), (9, 9)):
        s.set_at((x, y), IRON[3])
    for y in range(11, 19):
        for x in range(2, 14):
            s.set_at((x, y), ramp(WOOD, 4.6 if y == 11 else (3.2, 2.8, 2.6, 1.4)[(x - 2) % 4] - (y == 18) * 1.4))
    soft_outline(s)
    return s


def bales():
    """Two bales and one on top."""
    s = surface(32, 26)
    ground_shadow(s, 17, 24.4, 14, 1.5)
    for x0, top in ((1, 13), (16, 13), (8, 3)):
        for y in range(top, top + 11):
            for x in range(x0, x0 + 15):
                r = y - top
                tone = 4.2 if r < 3 else 2.7 - (r > 8) * .7
                tone += (noise(x // 2, y, 88) - .5) * 1.5 - (x == x0 + 14) * .9
                s.set_at((x, y), TWINE[1 if r > 2 else 2] if x - x0 in (4, 10) else ramp(T.STRAW, tone))
    soft_outline(s)
    return s


def line_lamp():
    s = surface(5, 5)
    for x, y in ((2, 0), (0, 2), (4, 2), (2, 4), (1, 1), (3, 1), (1, 3), (3, 3)):
        s.set_at((x, y), (232, 152, 62, 120))
    for x, y, ink in ((2, 2, FIRE[3]), (1, 2, FIRE[2]), (3, 2, FIRE[1]), (2, 1, FIRE[2]), (2, 3, FIRE[1])):
        s.set_at((x, y), ink)
    return s


def wall_lantern(frame):
    """A lantern hung from an iron bracket on the wall, its four-pane cage lit by a flame
    behind the middle bar. The frames are the town lamps' and the trail lanterns' loop (rest,
    lean left, peak, lean right, dip, ember), and its warm light spills well past the cage
    onto the wall around it, brighter as the flame peaks. The cage's middle is 16 px across
    and 14 down."""
    lean, height, bright = T.LAMP_FLAMES[frame]
    s = surface(32, 36)
    height *= .7
    fx, base = 16.0, 17
    # The bracket: a plate on the wall and an arm out over the lantern.
    for y in range(5, 10):
        s.set_at((20, y), IRON[2] if y > 5 else IRON[3])
        s.set_at((21, y), IRON[1])
    for x in range(15, 21):
        s.set_at((x, 6), IRON[3] if x < 18 else IRON[2])
    s.set_at((16, 7), IRON[2])
    # The cap.
    for y, x0, x1 in ((8, 15, 17), (9, 14, 18), (10, 13, 19)):
        for x in range(x0, x1):
            s.set_at((x, y), IRON[3] if x < 16 else IRON[1])
    # The cage and its panes.
    for y in range(11, 19):
        for x in range(13, 19):
            if x in (13, 18) or y in (11, 18):
                s.set_at((x, y), IRON[2] if x == 13 or y == 11 else IRON[0])
                continue
            d = sqrt((x + .5 - fx) ** 2 + ((y + .5 - (base - height / 2)) * .8) ** 2)
            s.set_at((x, y), ramp(GLOW, (3.4 - d * .6) * bright))
    for y in range(base - round(height) + 1, base + 1):
        rise = (base - y) / height
        half = (1 - rise) * 1.4 + .45
        cx = fx + lean * rise
        for x in range(14, 18):
            off = abs(x + .5 - cx)
            if off <= half:
                core = off <= half * .45 and rise < .7
                s.set_at((x, y), FIRE[3 if core and bright > 1 else 2 if core else 1 if off <= half * .8 else 0])
    for x in range(14, 18):
        s.set_at((x, 19), IRON[1] if x < 16 else IRON[0])
    soft_outline(s)
    # Warm light on the wall round it, on the clear pixels only.
    for y in range(36):
        for x in range(32):
            if s.get_at((x, y))[3]:
                continue
            d = sqrt((x + .5 - fx) ** 2 + ((y + .5 - 14) * 1.1) ** 2)
            reach = 14 * bright
            if d < reach:
                s.set_at((x, y), (255, 184, 92, round(84 * bright * (1 - d / reach) ** 1.3)))
    return s


def furniture():
    out = {"stool": stool(), "stool-r": stool(5), "table": table(), "table-b": table(1), "bar-shelf": bar_shelf(), "stairs-up": stairs_up(),
           "anvil": anvil(), "grindstone": grindstone(), "rack-swords": rack_swords(), "rack-spears": rack_spears(), "rack-axes": rack_axes(),
           "coal-bin": coal_bin(), "quench-trough": quench_trough(),
           "weapon-barrel": weapon_barrel(), "armor-mail": armor_mail(), "armor-plate": armor_plate(),
           "shield-rack": shield_rack(), "helm-shelf": helm_shelf(), "shelf-jars": shelf_jars(),
           "shelf-potions": shelf_potions(), "millstones": millstones(), "ladder": ladder(),
           "millstones-r": millstones(flip=True), "hoist": hoist(), "flour-sacks": flour_sacks(),
           "wheelbarrow": wheelbarrow(),
           "barrel": barrel(), "crate": crate(), "crates": crates(), "sacks": sacks(), "gourds": gourds(), "fern": fern(),
           "nightstand": nightstand(), "wardrobe": wardrobe(), "bookcase": bookcase(), **ROOST()}
    for shop in ON_TOP:
        out[f"counter-{shop}"] = counter(shop)
    for frame in range(3):
        out[f"hearth-{frame}"] = hearth(frame)
        out[f"forge-{frame}"] = forge(frame)
    for frame in range(4):
        out[f"spurwheel-{frame}"] = spurwheel(frame)
    for frame in range(len(T.LAMP_FLAMES)):
        out[f"lantern-{frame}"] = wall_lantern(frame)
    # A bed per quilt, so a row of beds isn't all one colour.
    for i in range(len(QUILTS)):
        out[f"bed-{i}"] = bed(i)
    return out


ROOST = lambda: {"stall-back": stall_back(), "stall-gate": stall_gate(), "saddles": saddles(), "feed-bin": feed_bin(), "bales": bales(),
                 "line-lamp": line_lamp(), "counter-roost": counter("roost")}


def add(pictures):
    """Put these on the end of the atlas, or over what they were, leaving everything else in it where it is."""
    path, index = OUT / "furniture.png", OUT / "furniture.json"
    atlas, spots = pygame.image.load(str(path)), json.loads(index.read_text(encoding="utf-8"))
    fresh = {name: art for name, art in pictures.items() if name not in spots or tuple(spots[name][2:]) != art.get_size()}
    more, places = T.pack(fresh, atlas.get_width()) if fresh else (surface(1, 0), {})
    foot = atlas.get_height() + 1 if fresh else atlas.get_height()
    out = surface(atlas.get_width(), foot + more.get_height())
    out.blit(atlas, (0, 0))
    spots.update({name: [x, y + foot, w, h] for name, (x, y, w, h) in places.items()})
    for name, art in pictures.items():
        out.fill((0, 0, 0, 0), spots[name])
        out.blit(art, spots[name][:2])
    pygame.image.save(out, str(path))
    index.write_text(json.dumps(spots, indent=1, sort_keys=True), encoding="utf-8")


def main():
    pygame.display.init()
    pygame.display.set_mode((1, 1), pygame.HIDDEN)
    OUT.mkdir(parents=True, exist_ok=True)
    for room in R.ROOMS.values():
        pygame.image.save(room_ground(room), str(OUT / f"{room.name}-ground.png"))
    atlas, spots = T.pack(furniture())
    pygame.image.save(atlas, str(OUT / "furniture.png"))
    (OUT / "furniture.json").write_text(json.dumps(spots, indent=1, sort_keys=True), encoding="utf-8")


if __name__ == "__main__":
    import sys
    if "roost" in sys.argv:                                  # only The Roost's room, added to the atlas as it stands
        pygame.display.init()
        pygame.display.set_mode((1, 1), pygame.HIDDEN)
        pygame.image.save(room_ground(R.ROOMS["roost"]), str(OUT / "roost-ground.png"))
        add(ROOST())
    else:
        main()
