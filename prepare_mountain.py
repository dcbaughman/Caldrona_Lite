"""Give the mountain over the Sunrest fields its height: the cliffs along the top of the field and the
ridge that runs down from them (grassland.RIDGE), drawn as one see-through picture laid over the field.

    python prepare_mountain.py              writes assets/mountain/cover.png

Seen from above and to the south, like everything in the field:
    - the bottom two tiles of every column of rock that meets the grass are a cliff face: layered
      rock, cracked, darker toward its foot, moss on its ledges, a lit lip along its top;
    - above that is the mountain's top: broken rock and boulders, grass in its hollows;
    - the further from the grass, the higher the rock stands: the ridge rises to a crest along its
      middle, lit on its western slope and shaded on its eastern;
    - its west edges catch the light, its east edges are in shade and throw a shadow on the grass,
      and the grass at the foot of each cliff lies in its shadow;
    - the cave mouth into the excavation is cut into the cliff, timbered like a mine, and where the
      town road runs north through the cliffs its two walls face each other.
Light comes from the top left. Nothing solid is drawn where the party can walk.
"""
from math import hypot, sin
from pathlib import Path

import pygame

import prepare_town_tiles as T
from grassland import ENTRANCE, RIDGE, TOWN_ROAD
from river import RIVER

TILE = 16
COLS, ROWS = 64, 40
W, H = COLS * TILE, ROWS * TILE
FACE = 2                                     # how many tiles tall a cliff face stands
OUT = Path(__file__).resolve().parent / "assets" / "mountain"
# The falls come down through the cliffs; the river's own strips draw them, so the rock leaves them be.
MOUNTAIN = ({(x, y) for x in range(COLS) for y in range(3)} | set(RIDGE)) - set(TOWN_ROAD) - set(RIVER)
# Cool grey rock, dark to light, the olive moss on it, and the mountain-top grass.
ROCK = ((34, 36, 44), (50, 52, 62), (70, 72, 82), (94, 96, 104), (120, 120, 126), (148, 146, 148),
        (178, 174, 170), (206, 200, 190))
MOSS = ((56, 70, 32), (78, 94, 38), (104, 118, 46), (136, 146, 60))
GRASS = ((52, 66, 30), (70, 86, 34), (92, 106, 40), (118, 128, 50))
TIMBER = ((46, 30, 22), (72, 48, 32), (102, 70, 44), (134, 98, 62))
SHADE = (20, 18, 34)


def rock(x, y):
    return (x, y) in MOUNTAIN


def _heights():
    """How far each tile of rock lies from the grass, in tiles: the mountain's height. Past the top
    and sides of the field the mountain carries on."""
    from collections import deque
    inside = lambda x, y: rock(x, y) or y < 0 or x < 0 or x >= COLS
    far = {t: None for t in MOUNTAIN}
    queue = deque()
    for x, y in MOUNTAIN:
        if any(not inside(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            far[x, y] = 1
            queue.append((x, y))
    while queue:
        x, y = queue.popleft()
        for t in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if t in far and far[t] is None:
                far[t] = far[x, y] + 1
                queue.append(t)
    return far


HEIGHT_OF = _heights()


def height(x, y):
    """The mountain's height under pixel (x, y), smoothed between the tiles' centres."""
    fx, fy = x / TILE - .5, y / TILE - .5
    x0, y0 = int(fx // 1), int(fy // 1)
    tx, ty = fx - x0, fy - y0
    total = 0.0
    for dx, dy, w in ((0, 0, (1 - tx) * (1 - ty)), (1, 0, tx * (1 - ty)), (0, 1, (1 - tx) * ty), (1, 1, tx * ty)):
        t = (x0 + dx, y0 + dy)
        total += w * (HEIGHT_OF.get(t) or (3 if t[1] < 0 or t[0] < 0 or t[0] >= COLS else 0))
    return total


def below(x, y):
    """How many tiles of rock lie under this one before the grass."""
    n = 0
    while rock(x, y + n + 1) and y + n + 1 < ROWS:
        n += 1
    return n


def wave(x, seed, amp=1.0):
    return amp * (.55 * sin(x * .37 + seed) + .3 * sin(x * .151 + seed * 2.7) + .15 * sin(x * .83 + seed * .4))


def lip(x, top_of_face):
    """Where the face's top edge runs: a ragged line near the top of its upper tile (px)."""
    return top_of_face + 3 + wave(x, 1.7, 2.2) + T.noise(x // 2, top_of_face, 3) * 1.5


def face_colour(x, y, top, bottom):
    """A cliff face: tilted layers of rock of uneven height, each lit along its top, split here and
    there by a long fissure, streaked by rain and darker toward the foot."""
    tilt = y + x * .09 + wave(x, 4.1, 2.0)
    layer, height = 0, 0
    edge = -40.0
    while True:                                      # walk down the layers to the one holding y
        height = 4 + int(T.noise(layer, 0, 5) * 5)
        if edge + height > tilt:
            break
        edge += height
        layer += 1
    in_band = (tilt - edge) / height
    depth = (y - top) / max(1, bottom - top)
    tone = 3.9 + (T.noise(layer, 0, 6) - .5) * 1.0 - depth * 1.5 + (T.noise(x // 2, 0, 7) - .5) * .5
    if in_band * height < 1.2:
        tone += 1.0                                  # the lit top of each layer
    elif in_band * height > height - 1.3:
        tone -= .9                                   # its shadowed underside
    group = x // 13
    fissure = group * 13 + 3 + int(T.noise(group, 0, 8) * 8)
    if T.noise(group, 1, 8) > .45 and abs(x - fissure - (y - top) * .15) < .6 and \
            (y - top) < 10 + T.noise(group, 2, 8) * 22:
        tone -= 1.7
    tone += (T.noise(x, y, 9) - .5) * .35
    colour = T.ramp(ROCK, tone)
    if in_band * height < 1.6 and T.noise(x // 3, layer, 10) > .74:
        colour = T.ramp(MOSS, 1 + T.noise(x, y, 11) * 2.2)  # moss on a ledge
    return colour


def _boulders(x, y):
    """The nearest and second-nearest boulder centres to (x, y): jittered points, one per 11 px cell."""
    cell = 11
    cx, cy = x // cell, y // cell
    best = []
    for gx in range(cx - 1, cx + 2):
        for gy in range(cy - 1, cy + 2):
            px = gx * cell + 2 + T.noise(gx, gy, 12) * (cell - 4)
            py = gy * cell + 2 + T.noise(gx, gy, 13) * (cell - 4)
            best.append((hypot(x + .5 - px, (y + .5 - py) * 1.15), px, py, gx, gy))
    best.sort()
    return best[0], best[1]


def top_colour(x, y):
    """The mountain's top: rounded boulders packed together, each lit on its upper left and dark on
    its lower right, dark cracks between them, grass in a few of the hollows; lighter the higher it
    stands, and lit where it slopes toward the light."""
    here = height(x, y)
    base = _top_rock(x, y)
    if base is None:
        return None
    slope = (height(x + 7, y + 7) - height(x - 7, y - 7)) / 3.5   # rising away from the light: lit
    lift = min(here, 5) * .16 + slope * 2.2
    return T.mix(base, ROCK[7] if lift > 0 else SHADE, min(abs(lift) * .3, .36))


def _top_rock(x, y):
    (d1, px, py, gx, gy), (d2, *_rest) = _boulders(x, y)
    if T.noise(gx, gy, 14) < .12:                    # a hollow grown over with grass
        return T.ramp(GRASS, 1.0 + T.noise(x, y, 15) * 1.8 + (1 if d2 - d1 < 1.5 else 0) * -.6)
    if d2 - d1 < 1.1:
        return T.ramp(ROCK, 1.0 + T.noise(x, y, 16) * .6)   # the crack between two boulders
    lean = ((px - x - .5) + (py - y - .5)) / max(d1, 1)   # toward the light: lit; away: dark
    size = max(d1 + (d2 - d1) * .5, 1)
    tone = 3.6 + (T.noise(gx, gy, 17) - .5) * .9 + lean * (d1 / size) * 1.4 - (d1 / size) * .3
    tone += (T.noise(x, y, 18) - .5) * .3
    colour = T.ramp(ROCK, tone)
    if d2 - d1 < 2.4 and T.noise(x // 2, y // 2, 19) > .72:
        colour = T.ramp(MOSS, 1.2 + T.noise(x, y, 20) * 1.8)   # moss in the cracks
    return colour


def draw():
    pygame.init()
    cover = pygame.Surface((W, H), pygame.SRCALPHA)
    cover.fill((0, 0, 0, 0))
    for tx, ty in sorted(MOUNTAIN):
        under = below(tx, ty)
        face_top_tile = ty - (FACE - 1 - under) if under < FACE else None
        left_open, right_open = not rock(tx - 1, ty), not rock(tx + 1, ty)
        for v in range(TILE):
            for u in range(TILE):
                x, y = tx * TILE + u, ty * TILE + v
                if face_top_tile is not None:
                    top_px = face_top_tile * TILE
                    bottom_px = (ty + under + 1) * TILE
                    if y >= lip(x, top_px):
                        colour = face_colour(x, y, top_px, bottom_px)
                        if left_open and u < 2 or right_open and u > 13:
                            colour = T.mix(colour, ROCK[6] if left_open else SHADE, .45)   # the face's ends
                    elif y >= lip(x, top_px) - 1:
                        colour = T.ramp(ROCK, 5.4)                   # the lit lip of the cliff
                    else:
                        colour = top_colour(x, y)
                else:
                    colour = top_colour(x, y)
                if face_top_tile is None or y < lip(x, face_top_tile * TILE):
                    if left_open and u < 3:
                        colour = T.mix(colour, ROCK[7], .35 if u else .55)   # the west edge, in the light
                    if right_open and u > 12:
                        colour = T.mix(colour, SHADE, .3 if u < 15 else .5)  # the east edge, in shade
                cover.set_at((x, y), colour)
    cave_mouth(cover)
    shadows(cover)
    return cover


def cave_mouth(cover):
    """The way into the excavation: a dark mouth in the cliff, propped with timbers like a mine."""
    tx, ty = ENTRANCE
    ox, oy = tx * TILE, ty * TILE
    for v in range(-6, TILE):
        for u in range(1, 15):
            d = hypot((u + .5 - 8) / 6.4, max(0, 7 - (v + .5)) / 9.5)
            if v >= 1 and d <= 1:
                depth = 1 - (v / TILE) * .5
                cover.set_at((ox + u, oy + v), T.mix((14, 12, 18), (34, 30, 38), (1 - depth) * .6))
    for v in range(1, TILE):                                     # the two posts
        for u in (2, 3, 12, 13):
            cover.set_at((ox + u, oy + v), T.ramp(TIMBER, 2.6 if u in (2, 12) else 1.2))
    for u in range(1, 15):                                       # and the lintel across them
        for v in (1, 2):
            cover.set_at((ox + u, oy + v), T.ramp(TIMBER, 3 if v == 1 else 1.4))
    for u, v in ((5, 3), (9, 3), (7, 3)):                         # a few nails and a dark gap under it
        cover.set_at((ox + u, oy + v), T.ramp(TIMBER, .4))


def shadows(cover):
    """The grass at the foot of the cliffs, and beside their east edges, lies in their shadow."""
    for tx, ty in sorted(MOUNTAIN):
        if not rock(tx, ty + 1) and ty + 1 < ROWS:
            for v in range(5):
                for u in range(TILE):
                    x, y = tx * TILE + u, (ty + 1) * TILE + v
                    if not cover.get_at((x, y))[3]:
                        cover.set_at((x, y), SHADE + (int(110 - v * 22),))
        if not rock(tx + 1, ty) and tx + 1 < COLS and (tx + 1, ty) not in TOWN_ROAD:
            for v in range(TILE):
                for u in range(6):
                    x, y = (tx + 1) * TILE + u, ty * TILE + v + 2
                    if y < H and not cover.get_at((x, y))[3]:
                        cover.set_at((x, y), SHADE + (int(96 - u * 15),))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    pygame.image.save(draw(), str(OUT / "cover.png"))


if __name__ == "__main__":
    main()
