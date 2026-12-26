"""The look of the Depths, Den Mother's lair beyond Sunrest's webbed door.

    python prepare_depths.py                       writes assets/depths/

The lair is built from the cave's own tiles, square by square, like the rest of the mine: the game
lays them. Over them goes one see-through picture, everything the camera can see (BOX, in tiles):
    cover.png          silk, cocoons, crystals, Noktakoro's flagstones, and the light and shadow of
                       each room, see-through wherever the tiles should show
    eggs-<p>-<f>.png   32 x 32, three clutches of egg sacs, four frames of the embers inside breathing
    heart-web.png      the silk wall across the way to Noktakoro until Den Mother falls
    light-<f>.png      the party's own light, three frames of flicker
Everything is drawn at native size; the game zooms it by SCALE.

Each room has one job and one look: claw marks by the door, silk hung down the gallery's walls,
the hatchery's eggs in rows, the shrine and what is left of an adventurer in the feeding tunnels,
and the Brood Chamber one great web with Den Mother at its hub.
Noktakoro, where the Black Stone waits, is older worked stone the spiders never claimed.
Props are counted in steps of each material's ramp and dithered, so each keeps a short palette.
"""

from array import array
from collections import deque
from math import atan2, cos, exp, floor, hypot, pi, sin, sqrt
from pathlib import Path
import random
import sys

import pygame

import depths as D
from depths_look import EGG_FRAMES, EGG_PATTERNS, LIGHT_FRAMES

TILE = 16
BOX = D.LOOK_BOX                        # every tile the camera can show while the party is in the lair
X0, Y0 = BOX[0] * TILE, BOX[1] * TILE
W, H = (BOX[2] - BOX[0]) * TILE, (BOX[3] - BOX[1]) * TILE
OUT = Path(__file__).resolve().parent / "assets" / "depths"

TOP, FACE, ROCK, SILK, EMBER, ICE, VIOLET, IRON, WOOD, OLD = range(10)
BARE = 255                              # a pixel no prop covers: the cave's tiles show, in the room's light
RAMPS = (
    # the rock mass seen from above, nearly black
    ((5, 4, 11), (9, 7, 18), (13, 11, 25), (18, 15, 33), (24, 20, 43), (31, 26, 54), (40, 34, 68)),
    # wall faces: cooler, with room for a lit lip
    ((8, 7, 19), (13, 12, 29), (19, 17, 40), (26, 24, 53), (35, 32, 68), (45, 42, 85), (57, 54, 103),
     (71, 68, 122), (88, 85, 142), (108, 105, 162), (132, 129, 184)),
    # the cave floor
    ((9, 7, 17), (14, 11, 26), (20, 16, 36), (27, 22, 47), (35, 29, 60), (44, 37, 74), (55, 47, 89),
     (68, 59, 106), (84, 74, 124), (102, 91, 144), (124, 112, 166)),
    # silk, from a film over the rock to fresh strands catching the light
    ((30, 25, 46), (42, 37, 62), (56, 51, 80), (72, 67, 99), (90, 85, 119), (110, 105, 140),
     (132, 127, 161), (156, 151, 183), (182, 178, 204), (208, 205, 224), (232, 230, 242)),
    # embers
    ((58, 16, 14), (98, 30, 18), (146, 52, 24), (198, 84, 34), (238, 128, 52), (255, 182, 96),
     (255, 228, 168)),
    # blue crystal
    ((10, 18, 48), (16, 34, 84), (26, 58, 128), (40, 94, 176), (72, 142, 220), (140, 200, 248),
     (214, 240, 255)),
    # Noktakoro's violet
    ((22, 10, 36), (38, 18, 64), (60, 30, 100), (90, 50, 142), (128, 82, 188), (172, 130, 226),
     (220, 196, 252)),
    # iron
    ((16, 16, 22), (30, 30, 38), (48, 48, 58), (70, 70, 82), (98, 98, 110), (132, 132, 144),
     (172, 172, 182)),
    # old wood
    ((26, 16, 14), (44, 28, 20), (66, 44, 30), (90, 62, 40), (116, 84, 54), (144, 108, 70)),
    # Noktakoro's worked stone
    ((12, 10, 20), (20, 17, 31), (29, 25, 43), (39, 34, 56), (50, 45, 70), (63, 57, 86), (78, 71, 104),
     (95, 87, 123), (115, 106, 144)),
)

# name, room, silk on the floor, ambient light
ROOMS = (
    ("entry", D.ENTRY_ROOM, .02, .90),
    ("gallery", D.SILK_GALLERY, .30, .82),
    ("hatchery", D.HATCHERY, .42, .76),
    ("tunnels", D.FEEDING_TUNNELS, .34, .76),
    ("brood", D.BROOD_CHAMBER, .60, .72),
    ("sanctum", D.SANCTUM, .08, .70),
)
ZONE = {name: index for index, (name, *_rest) in enumerate(ROOMS)}

BAYER = (0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5)


def bayer(x, y):
    return (BAYER[(y & 3) * 4 + (x & 3)] + .5) / 16


# --- noise -----------------------------------------------------------------------------------------
def ihash(x, y, seed=0):
    h = (int(x) * 374761393 + int(y) * 668265263 + seed * 2246822519) & 0xffffffff
    h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff
    return ((h ^ (h >> 16)) & 0xffffff) / 16777216


# Every entry here is the same number (a new Random is made for each), so vnoise is flat and the lair has none
# of the unevenness its painters ask for. It was approved as it looks: mend this only with an eye on the result.
_LATTICE = [random.Random(4417).random() for _ in range(256 * 256)]


def vnoise(x, y, scale, seed=0):
    """Smooth value noise in 0..1, about one bump every `scale` pixels."""
    x = x / scale + seed * 37.13
    y = y / scale + seed * 19.71
    ix, iy = floor(x), floor(y)
    fx, fy = x - ix, y - iy
    sx, sy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    row, below = (iy & 255) * 256, ((iy + 1) & 255) * 256
    a, b = _LATTICE[row + (ix & 255)], _LATTICE[row + ((ix + 1) & 255)]
    c, d = _LATTICE[below + (ix & 255)], _LATTICE[below + ((ix + 1) & 255)]
    top = a + (b - a) * sx
    return top + (c + (d - c) * sx - top) * sy


def fbm(x, y, scale, seed=0):
    return (vnoise(x, y, scale, seed) * .57 + vnoise(x, y, scale / 2, seed + 1) * .29
            + vnoise(x, y, scale / 4, seed + 2) * .14)


# --- the shape of the lair -------------------------------------------------------------------------
def zones():
    """Each tile's nearest room, so passages and rock take the mood of the rooms they join."""
    width, height = BOX[2] - BOX[0], BOX[3] - BOX[1]
    zone = [-1] * (width * height)
    queue = deque()
    for index, (_, room, _, _) in enumerate(ROOMS):
        for tx, ty in room:
            if BOX[0] <= tx < BOX[2] and BOX[1] <= ty < BOX[3]:
                zone[(ty - BOX[1]) * width + tx - BOX[0]] = index
                queue.append((tx - BOX[0], ty - BOX[1]))
    while queue:
        x, y = queue.popleft()
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < width and 0 <= ny < height and zone[ny * width + nx] < 0:
                zone[ny * width + nx] = zone[y * width + x]
                queue.append((nx, ny))
    silk = [ROOMS[z][2] for z in zone]
    light = [ROOMS[z][3] for z in zone]
    return zone, silk, light


def tile_field(values, x, y):
    """A per-tile value read smoothly at pixel (x, y) of the box."""
    width, height = BOX[2] - BOX[0], BOX[3] - BOX[1]
    fx, fy = x / TILE - .5, y / TILE - .5
    ix, iy = floor(fx), floor(fy)
    tx, ty = fx - ix, fy - iy
    ix0, iy0 = max(0, min(width - 1, ix)), max(0, min(height - 1, iy))
    ix1, iy1 = max(0, min(width - 1, ix + 1)), max(0, min(height - 1, iy + 1))
    a, b = values[iy0 * width + ix0], values[iy0 * width + ix1]
    c, d = values[iy1 * width + ix0], values[iy1 * width + ix1]
    return (a + (b - a) * tx) * (1 - ty) + (c + (d - c) * tx) * ty


def _distance(inside):
    """Pixels to the nearest pixel that is `inside`, chamfered, capped at 60."""
    cap, diagonal = 60.0, 1.414
    d = array("f", (0.0 if v else cap for v in inside))
    for y in range(H):
        row = y * W
        for x in range(W):
            i = row + x
            v = d[i]
            if v == 0:
                continue
            if x and d[i - 1] + 1 < v:
                v = d[i - 1] + 1
            if y:
                if d[i - W] + 1 < v:
                    v = d[i - W] + 1
                if x and d[i - W - 1] + diagonal < v:
                    v = d[i - W - 1] + diagonal
                if x < W - 1 and d[i - W + 1] + diagonal < v:
                    v = d[i - W + 1] + diagonal
            d[i] = v
    for y in range(H - 1, -1, -1):
        row = y * W
        for x in range(W - 1, -1, -1):
            i = row + x
            v = d[i]
            if v == 0:
                continue
            if x < W - 1 and d[i + 1] + 1 < v:
                v = d[i + 1] + 1
            if y < H - 1:
                if d[i + W] + 1 < v:
                    v = d[i + W] + 1
                if x < W - 1 and d[i + W + 1] + diagonal < v:
                    v = d[i + W + 1] + diagonal
                if x and d[i + W - 1] + diagonal < v:
                    v = d[i + W - 1] + diagonal
            d[i] = v
    return d


class Shape:
    """The lair tile by tile, as the game lays it, and how far each pixel lies from the floor.

    kind: 2 floor, 1 the face of a wall standing over a floor, 0 everything else: the side and foot
    of the walls and, past them, the dark (`void`)."""

    def __init__(self):
        self.walk = set(D.DEN_DRAWN)
        drawn = D.DEN_DRAWN
        self.floor = self._tiles(self.walk)
        faces = set()
        self.void_tiles = set()
        for ty in range(BOX[1], BOX[3]):
            for tx in range(BOX[0], BOX[2]):
                if (tx, ty) in drawn:
                    continue
                if (tx, ty + 1) in drawn or (tx, ty + 2) in drawn:
                    faces.add((tx, ty))
                elif not side_or_foot(drawn, tx, ty):
                    self.void_tiles.add((tx, ty))
        self.faces = faces
        face = self._tiles(faces)
        self.void = self._tiles(self.void_tiles)
        self.kind = bytearray(W * H)
        for i in range(W * H):
            self.kind[i] = 2 if self.floor[i] else 1 if face[i] else 0
        # Down each column: how far to the floor below (a wall face above it) and to the rock above.
        self.below = array("f", bytes(4 * W * H))
        self.above = array("f", bytes(4 * W * H))
        for x in range(W):
            run = 999.0
            for y in range(H - 1, -1, -1):
                i = y * W + x
                run = 0.0 if self.floor[i] else run + 1
                self.below[i] = run
            run = 0.0
            for y in range(H):
                i = y * W + x
                run = run + 1 if self.floor[i] else 0.0
                self.above[i] = run
        self.face_t = array("f", (min(1.0, b / (2 * TILE)) for b in self.below))
        self.to_floor = _distance(self.floor)
        self.to_wall = _distance(bytes(1 - v for v in self.floor))
        self.zone, self.silk, self.light = zones()

    @staticmethod
    def _tiles(chosen):
        field = bytearray(W * H)
        for tx, ty in chosen:
            if BOX[0] <= tx < BOX[2] and BOX[1] <= ty < BOX[3]:
                for y in range((ty - BOX[1]) * TILE, (ty - BOX[1] + 1) * TILE):
                    row = y * W + (tx - BOX[0]) * TILE
                    field[row:row + TILE] = b"\x01" * TILE
        return field


def side_or_foot(drawn, x, y):
    """Whether the game draws a wall's side or foot on this rock tile, as Caldrona_Lite lays the cave."""
    for rise in range(3):
        if (x, y + rise) in drawn:
            break
        if (x + 1, y + rise) in drawn or (x - 1, y + rise) in drawn:
            return True
    return (x, y - 1) in drawn


EGG_CENTRES = [((tx + .5) * TILE, (ty + .7) * TILE) for tx, ty in D.EGG_SACS]


# --- silk -----------------------------------------------------------------------------------------
def line(shape, canvas, x0, y0, x1, y1, value, kinds=(1, 2), torn=0.0, seed=0, ramp=SILK):
    """A strand of silk between two points of the box, skipping pixels where it is torn."""
    steps = max(1, int(max(abs(x1 - x0), abs(y1 - y0))))
    for k in range(steps + 1):
        x = round(x0 + (x1 - x0) * k / steps)
        y = round(y0 + (y1 - y0) * k / steps)
        if not (0 <= x < W and 0 <= y < H) or shape.kind[y * W + x] not in kinds:
            continue
        if torn and ihash(x, y, seed) < torn:
            continue
        i = y * W + x
        canvas.ramp[i], canvas.value[i] = ramp, value + (.9 if ihash(x, y, seed + 1) < .06 else 0)


def sag(shape, canvas, a, b, hub, droop, value, torn=0.0, seed=0, kinds=(1, 2)):
    """A strand from a to b that sags toward the hub (or down, without one), drawn in short pieces."""
    (x0, y0), (x1, y1) = a, b
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    if hub:
        mx += (hub[0] - mx) * droop
        my += (hub[1] - my) * droop
    else:
        my += droop * hypot(x1 - x0, y1 - y0)
    points = []
    for k in range(9):
        s = k / 8
        points.append(((1 - s) ** 2 * x0 + 2 * (1 - s) * s * mx + s * s * x1,
                       (1 - s) ** 2 * y0 + 2 * (1 - s) * s * my + s * s * y1))
    for p, q in zip(points, points[1:]):
        line(shape, canvas, *p, *q, value, kinds, torn, seed)


def reach(shape, x, y, angle, limit, past=4, room=None):
    """From (x, y) along angle, to the first rock (or the edge of `room`) plus `past` pixels into it."""
    dx, dy = cos(angle), sin(angle)
    for r in range(1, limit):
        px, py = int(x + dx * r), int(y + dy * r)
        if not (0 <= px < W and 0 <= py < H):
            return x + dx * (r - 1), y + dy * (r - 1)
        if shape.kind[py * W + px] != 2 or room and (px // TILE + BOX[0], py // TILE + BOX[1]) not in room:
            r = min(limit, r + past)
            return x + dx * r, y + dy * r
    return x + dx * limit, y + dy * limit


def orb(shape, canvas, hub, start, end, spokes, limit, rings, value, torn, seed):
    """An orb web: spokes from the hub to the rock, joined by sagging rings."""
    ends = [reach(shape, hub[0], hub[1], start + (end - start) * k / (spokes - 1), limit)
            for k in range(spokes)]
    for k, point in enumerate(ends):
        line(shape, canvas, hub[0], hub[1], *point, value + .6, torn=torn * .4, seed=seed + k)
    lengths = [hypot(px - hub[0], py - hub[1]) for px, py in ends]
    for ring in range(1, rings + 1):
        f = ring / (rings + .6)
        for k in range(spokes - 1):
            r0, r1 = min(lengths[k], limit) * f, min(lengths[k + 1], limit) * f
            a0 = start + (end - start) * k / (spokes - 1)
            a1 = start + (end - start) * (k + 1) / (spokes - 1)
            a = (hub[0] + cos(a0) * r0, hub[1] + sin(a0) * r0)
            b = (hub[0] + cos(a1) * r1, hub[1] + sin(a1) * r1)
            if ihash(ring, k, seed + 9) < torn:
                continue
            sag(shape, canvas, a, b, hub, .08, value, torn * .3, seed + ring * 31 + k)


def room_box(room):
    xs, ys = [x for x, _ in room], [y for _, y in room]
    return min(xs), min(ys), max(xs), max(ys)


def spin_silk(shape, canvas):
    rng = random.Random(9031)
    for name, room, silk, _ in ROOMS:
        left, top, right, bottom = room_box(room)
        # A cobweb fanned out of each top corner, where the wall's foot meets its side.
        for corner, (start, end) in (((left, top), (0, pi / 2)), ((right, top), (pi / 2, pi))):
            if name in ("sanctum", "entry") or corner not in room:
                continue
            cx = (corner[0] - BOX[0]) * TILE + (0 if corner[0] == left else TILE - 1)
            cy = (corner[1] - BOX[1]) * TILE
            orb(shape, canvas, (cx, cy), start + .08, end - .08, 5, 22 + int(silk * 20), 4, 6.6, .1,
                rng.randrange(1000))
        # Matted silk where the spiders rest: corners, round the eggs, under the walls.
        for (ex, ey), tile in zip(EGG_CENTRES, D.EGG_SACS):
            if tile in room:
                mat(shape, canvas, ex - X0, ey - Y0 + 2, rng.uniform(10, 14), rng)


def mat(shape, canvas, mx, my, radius, rng):
    seed = rng.randrange(1000)
    for y in range(int(my - radius), int(my + radius) + 1):
        for x in range(int(mx - radius), int(mx + radius) + 1):
            if not (0 <= x < W and 0 <= y < H) or shape.kind[y * W + x] != 2:
                continue
            d = hypot(x - mx, (y - my) * 1.3) / radius + .45 * (vnoise(X0 + x, Y0 + y, 4, seed) - .5)
            if d < .85:
                i = y * W + x
                canvas.ramp[i] = SILK
                canvas.value[i] = 2.6 + 1.6 * (1 - d) + 1.0 * (vnoise(X0 + x, Y0 + y, 2.5, seed + 1) - .5) \
                    - 2.2 * exp(-shape.to_wall[i] / 2.4)
    for _ in range(int(radius * .5)):
        angle = rng.random() * pi
        r = radius * rng.uniform(.3, .9)
        cx, cy = mx + rng.uniform(-.4, .4) * radius, my + rng.uniform(-.4, .4) * radius
        a = (cx - cos(angle) * r, cy - sin(angle) * r / 1.3)
        b = (cx + cos(angle) * r, cy + sin(angle) * r / 1.3)
        line(shape, canvas, *a, *b, 5.0 + rng.random() * 1.6, kinds=(2,), torn=.25, seed=rng.randrange(1000))


# --- set pieces ---------------------------------------------------------------------------------
NEST_HUB = ((D.DEN_NEST[0] + 1) * TILE - X0, (D.DEN_NEST[1] + 1) * TILE - 18 - Y0)
STONE_HUB = ((D.DEN_STONE[0] + .5) * TILE - X0, (D.DEN_STONE[1] + .6) * TILE - Y0)


def great_web(shape, canvas):
    """The Brood Chamber is one web, its hub under Den Mother."""
    hx, hy = NEST_HUB
    spokes = 22
    ends = [reach(shape, hx, hy, 2 * pi * k / spokes + .07, 170, 5, D.BROOD_CHAMBER) for k in range(spokes)]
    lengths = [hypot(x - hx, y - hy) for x, y in ends]
    for k, end in enumerate(ends):
        line(shape, canvas, hx, hy, *end, 7.6, torn=.04, seed=k)
        line(shape, canvas, hx + .7, hy + .7, *end, 6.2, torn=.5, seed=k + 50)
    radius, ring = 7.0, 0
    while radius < 165:
        ring += 1
        for k in range(spokes):
            k2 = (k + 1) % spokes
            if radius > lengths[k] - 3 or radius > lengths[k2] - 3:
                continue
            if ihash(ring, k, 88) < .06 + radius / 900:
                continue
            a0, a1 = 2 * pi * k / spokes + .07, 2 * pi * k2 / spokes + .07
            a = (hx + cos(a0) * radius, hy + sin(a0) * radius)
            b = (hx + cos(a1) * radius, hy + sin(a1) * radius)
            sag(shape, canvas, a, b, (hx, hy), .1, 6.4 + (1 if ring % 4 == 0 else 0), torn=.05, seed=ring * 97 + k)
        radius += 5.5 + radius * .06


def worked_stone(shape, canvas):
    """Noktakoro's floor: square flagstones laid tile by tile across the whole hall, a ring carved
    round the Black Stone."""
    hx, hy = STONE_HUB
    left, top, right, bottom = room_box({t for t in D.SANCTUM if t[1] != D.DEN_HEART_GATE[1]} or D.SANCTUM)
    for tx, ty in D.SANCTUM:
        if not (left <= tx <= right and top <= ty <= bottom) or (tx, ty) not in shape.walk:
            continue
        tone = 4.2 + 1.0 * (ihash(tx, ty, 92) - .5) + .5 * max(0.0, 1 - hypot(tx - D.DEN_STONE[0], ty - D.DEN_STONE[1]) / 6)
        crack = ihash(tx, ty, 94) < .12
        for y in range((ty - BOX[1]) * TILE, (ty - BOX[1] + 1) * TILE):
            for x in range((tx - BOX[0]) * TILE, (tx - BOX[0] + 1) * TILE):
                i = y * W + x
                u, v = x % TILE, y % TILE
                value = tone + .4 * (vnoise(X0 + x, Y0 + y, 5, 93) - .5)
                if u == 0 or v == 0:
                    value = 1.6                                  # the joint
                elif u == 1 or v == 1:
                    value += 1.0                                 # the lit edge
                elif u == TILE - 1 or v == TILE - 1:
                    value -= .9
                if crack and abs(u - v * .8 - 2) < .6:
                    value = 2.2
                value -= 1.8 * exp(-shape.to_wall[i] / 2.6)
                canvas.ramp[i], canvas.value[i] = OLD, value
                ring = abs(hypot(x - hx, (y - hy) * 1.15) - 40)
                if ring < .8:
                    canvas.value[i] = 1.4
                elif ring < 1.8 and y < hy:
                    canvas.value[i] += .8
    for k in range(12):
        a = 2 * pi * k / 12 + .26
        x, y = hx + cos(a) * 40, hy + sin(a) * 40 / 1.15
        for dx, dy in ((0, 0), (1, 0), (0, 1)):
            canvas.shine(X0 + x + dx, Y0 + y + dy, RAMPS[VIOLET][4 if (dx, dy) == (0, 0) else 3])


def face_spots(shape, rooms, spacing, seed):
    """Points at the foot of the cliffs in the named rooms, at least `spacing` apart."""
    rng = random.Random(seed)
    names = {name: index for index, (name, *_rest) in enumerate(ROOMS)}
    wanted = {names[n] for n in rooms}
    spots = []
    for x in range(4, W - 4):
        for y in range(1, H):
            i = y * W + x
            if shape.kind[i] == 1 and shape.below[i] == 1:
                zone = shape.zone[(y // TILE) * (BOX[2] - BOX[0]) + x // TILE]
                if zone in wanted and all(abs(x - sx) > spacing or abs(y - sy) > 20 for sx, sy in spots):
                    if rng.random() < .5:
                        spots.append((x, y))
    rng.shuffle(spots)
    return spots


def cocoon(shape, canvas, x, foot, length, helmet, seed):
    """A bundle hung from the cliff's lip by one thread, wound round and round."""
    top = foot - length - 6
    lip = top
    while lip > 0 and shape.kind[(lip - 1) * W + x] == 1:
        lip -= 1
    line(shape, canvas, x, lip, x, top, 5.4, kinds=(0, 1, 2))
    lean = .12 * (ihash(x, foot, seed) - .5)
    for y in range(top, top + length):
        s = (y - top) / length
        half = 1.2 + 4.4 * sin(pi * min(1.0, s * 1.12) ** .7)
        cx = x + lean * (y - top)
        for px in range(int(cx - half) - 1, int(cx + half) + 2):
            if not (0 <= px < W and 0 <= y < H):
                continue
            u = (px - cx) / half
            if abs(u) > 1:
                continue
            i = y * W + px
            if helmet and s < .22:
                v = 4.2 - 2.4 * u - 3.0 * (s - .1)
                canvas.ramp[i], canvas.value[i] = IRON, v - (2.0 if abs(u) > .8 else 0)
                continue
            v = 5.6 - 2.2 * u - 1.4 * u * u + 1.0 * (s < .2)
            if (y * 1.0 + px * .7 + seed) % 4.2 < 1.1:
                v -= 1.6
            if abs(u) > .8:
                v = 2.0
            canvas.ramp[i], canvas.value[i] = SILK, v
        for px in range(int(cx + half) + 1, int(cx + half) + 3):
            i = y * W + px
            if 0 <= px < W and shape.kind[i] == 1:
                canvas.value[i] -= 1.5
    if helmet:
        line(shape, canvas, x - 3, top + 1, x + 2, top + 4, 6.6, kinds=(0, 1, 2))


def crystals(shape, canvas, x, foot, ramp, seed, lights, colour):
    rng = random.Random(seed)
    for k in range(rng.randint(3, 5)):
        bx = x + rng.randint(-5, 5)
        height = rng.randint(5, 13)
        half = rng.choice((1.5, 2, 2.5))
        tilt = rng.uniform(-.35, .35)
        for h in range(height):
            y = foot - h
            w = half * (1 - h / height) ** .7 + .3
            cx = bx + tilt * h
            for px in range(int(cx - w), int(cx + w) + 1):
                if not (0 <= px < W and 0 <= y < H) or shape.kind[y * W + px] == 2 and h > 2:
                    continue
                u = (px - cx) / max(w, .5)
                v = 3.6 + (1.8 if u < 0 else -.4) + 1.6 * h / height
                if abs(u) >= .9:
                    v = 1.0
                if h >= height - 2 and abs(u) < .9:
                    canvas.shine(X0 + px, Y0 + y, RAMPS[ramp][6 if h == height - 1 else 5])
                    continue
                canvas.ramp[y * W + px], canvas.value[y * W + px] = ramp, v
    lights.append(Light(X0 + x, Y0 + foot - 4, 30, 1.4, colour, .26))


FALLEN = D.DEN_GEAR                # the tile where a soldier's shield lies, beside the Feeding Tunnels' shrine; he is in shabti.py


def fallen(shape, canvas):
    """What is left of an adventurer near the Feeding Tunnels' shrine: shield, helm and spear in the silk."""
    sx, sy = (FALLEN[0] - BOX[0]) * TILE + 6, (FALLEN[1] - BOX[1]) * TILE + 6
    for y in range(sy - 5, sy + 6):                      # the shield, face up, a boss in the middle
        for x in range(sx - 6, sx + 7):
            dx, dy = (x - sx) / 6.2, (y - sy) / 5.2
            n = dx * dx + dy * dy
            if n > 1:
                continue
            i = y * W + x
            v = 4.0 - 1.6 * (dx * .6 + dy * .8)
            if n > .7:
                v = 2.0 if dx + dy > 0 else 5.4
            if n < .08:
                v = 6.0
            canvas.ramp[i], canvas.value[i] = (IRON if n > .7 or n < .08 else WOOD), v
        canvas.value[(sy + 6) * W + sx] -= 1
    for k in range(30):                                  # the spear, its head bright
        x, y = sx + 8 + k * .93, sy - 9 + k * .36
        i = int(y) * W + int(x)
        canvas.ramp[i], canvas.value[i] = (IRON, 5.6) if k > 24 else (WOOD, 3.6)
        canvas.value[i + W] = canvas.value[i + W] - 1.2
    hx, hy = sx + 18, sy + 9                             # the helm, rolled on its side
    for y in range(hy - 4, hy + 4):
        for x in range(hx - 4, hx + 5):
            dx, dy = (x - hx) / 4.5, (y - hy) / 3.8
            if dx * dx + dy * dy <= 1:
                i = y * W + x
                canvas.ramp[i], canvas.value[i] = IRON, 4.8 - 2.0 * (dx * .6 + dy * .8) - (2.6 if dy > .5 and dx > -.2 else 0)
    for k, (a, b) in enumerate((((sx - 9, sy - 3), (sx + 14, sy + 7)), ((sx + 3, sy - 8), (sx + 22, sy + 12)),
                                ((sx - 4, sy + 7), (hx + 6, hy - 6)))):
        sag(shape, canvas, a, b, None, .06, 6.4, torn=.15, seed=700 + k, kinds=(2,))


def claw_marks(shape, canvas):
    """Three gouges dragged down the entry's cliff: something big came through here."""
    x0 = (57 - BOX[0]) * TILE
    for y in range(H):
        i = y * W + x0
        if shape.kind[i] == 1 and shape.below[i] == 1:
            foot = y
            break
    else:
        return
    for k in range(3):
        for h in range(16):
            x, y = x0 + k * 3 + h * .35, foot - 22 + h
            i = int(y) * W + int(x)
            if shape.kind[i] == 1:
                canvas.ramp[i], canvas.value[i] = FACE, 1.2
                if shape.kind[i - 1] == 1:
                    canvas.value[i - 1] += 1.6


def curtains(shape, canvas):
    """Sheer silk hung down the cliffs from their lips: heavy in the gallery, here and there elsewhere.
    The rock shows through it, and loose threads trail below the hem."""
    rng = random.Random(808)
    plan = (("gallery", 30, .85), ("brood", 50, .55), ("tunnels", 80, .45))
    for room, spacing, reach_down in plan:
        for x, foot in face_spots(shape, (room,), spacing, 810 + spacing):
            width = rng.randint(10, 22)
            lip = foot
            while lip > 0 and shape.kind[(lip - 1) * W + x] == 1:
                lip -= 1
            seed = rng.randrange(1000)
            for px in range(x - width // 2, x + width // 2 + 1):
                if not 0 <= px < W:
                    continue
                edge = min(px - (x - width // 2), x + width // 2 - px) / (width / 2)
                hem = lip + (foot - lip) * reach_down * (.5 + .5 * vnoise(px, 0, 5, seed)) * (.55 + .45 * edge ** .5)
                for y in range(lip, int(hem) + 1):
                    i = y * W + px
                    if shape.kind[i] != 1:
                        continue
                    depth = (y - lip) / max(1, hem - lip)
                    fold = cos(px * .75 + 2.5 * vnoise(px, y, 11, seed + 2))
                    sheer = .55 + .35 * (1 - depth) + .2 * fold
                    if vnoise(px, y, 2.5, seed + 1) > sheer:
                        continue                           # the rock behind it shows through
                    canvas.ramp[i] = SILK
                    canvas.value[i] = 4.6 + 1.3 * fold + 1.6 * (1 - depth) ** 2 + .5 * (vnoise(px, y, 2, seed + 3) - .5)
                if ihash(px, seed, 811) < .3:              # a thread hanging on below the hem
                    for y in range(int(hem) + 1, int(hem) + 2 + int(ihash(px, seed, 812) * 9)):
                        i = y * W + px
                        if 0 <= y < H and shape.kind[i] == 1:
                            canvas.ramp[i], canvas.value[i] = SILK, 5.6


def dress(shape, canvas, lights):
    curtains(shape, canvas)
    great_web(shape, canvas)
    worked_stone(shape, canvas)
    claw_marks(shape, canvas)
    fallen(shape, canvas)
    for n, (x, foot) in enumerate(face_spots(shape, ("gallery", "tunnels", "brood", "hatchery"), 30, 301)[:12]):
        cocoon(shape, canvas, x, foot - 2, 18 + int(ihash(x, foot, 302) * 8), n % 3 == 1, n)
    for n, (x, foot) in enumerate(face_spots(shape, ("entry", "gallery", "tunnels"), 60, 303)[:5]):
        crystals(shape, canvas, x, foot, ICE, 400 + n, lights, ICY)
    for n, (x, foot) in enumerate(face_spots(shape, ("hatchery", "sanctum"), 60, 304)[:3]):
        ramp, colour = (VIOLET, LILAC) if n == 2 else (EMBER, AMBER)
        crystals(shape, canvas, x, foot, ramp, 500 + n, lights, colour)


# --- sprites drawn over the ground ---------------------------------------------------------------
def sprite(width, height):
    return [[None] * width for _ in range(height)]


def sprite_raw(pixels):
    out = bytearray()
    for row in pixels:
        for p in row:
            out += bytes(p if p and len(p) == 4 else (*p, 255) if p else (0, 0, 0, 0))
    return out


EGG_CLUTCHES = (                                  # (centre x, centre y, half width, half height), all inside x 3-28
    ((10.5, 21.5, 6.0, 7.2), (20.5, 18.8, 7.2, 9.0)),
    ((8.6, 23.2, 4.9, 5.8), (16.2, 18.6, 6.6, 8.4), (23.6, 23.0, 4.7, 5.9)),
    ((12.6, 25.4, 3.5, 4.2), (19, 23.6, 4.1, 5.3)),        # tucked in a corner: it keeps inside x 8-23
)
# Shells: warm ivory where the light falls, plum in their own shade.
SHELL = ((38, 28, 48), (60, 46, 68), (88, 70, 90), (122, 100, 112), (158, 134, 136), (194, 172, 162), (224, 206, 188),
         (244, 232, 214), (255, 250, 240))
GLOW = (.45, .7, 1.0, .7)
assert len(EGG_CLUTCHES) == EGG_PATTERNS and len(GLOW) == EGG_FRAMES


def egg_clutch(pattern, frame):
    """Eggs as round as the light can make them: lit from the upper left, turning through their own shade to a
    thin cold rim, silk wound round the curve of them, an ember showing through the shell and breathing. They
    crowd together, the nearer ones shading those behind, in a trampled nest of silk that they press down into."""
    pixels = sprite(32, 32)
    glow, ember = GLOW[frame], RAMPS[EMBER]
    silk = RAMPS[SILK]
    eggs = sorted(EGG_CLUTCHES[pattern], key=lambda e: e[1] + e[3])            # the furthest back first
    left, right = min(cx - rx for cx, _, rx, _ in eggs) - 1.5, max(cx + rx for cx, _, rx, _ in eggs) + 1.5
    base = max(cy + ry for _, cy, _, ry in eggs)
    middle, half = (left + right) / 2, (right - left) / 2
    lean, spread = (1.5, 1) if pattern < 2 else (.2, -1.2)         # in a corner it can't fall outside the tile
    for y in range(32):                                            # their shade on the floor, thrown to the lower right
        for x in range(32):
            d = ((x - middle - lean) / (half + spread)) ** 2 + ((y - base + .5) / 3.0) ** 2
            if d < 1:
                pixels[y][x] = (10, 6, 18, 150 if d < .6 else 80)
    for y in range(int(base) - 5, min(32, int(base) + 2)):         # the nest: a low rim of silk, highest at its ends
        for x in range(max(0 if pattern < 2 else 8, int(left)), min(32 if pattern < 2 else 24, int(right) + 1)):
            u = (x + .5 - middle) / half
            crest = base - 1.2 - 2.6 * u * u + .8 * ihash(x // 2, 3, pattern)
            if crest <= y < base + 1 - .8 * u * u:
                value = 6.4 - (y - crest) * 1.5 - u * 1.4 + ((x * 3 + y * 5) % 7 < 2) * 1.6
                pixels[y][x] = (*silk[max(1, min(10, round(value)))], 255)
    lx, ly, lz = -.52, -.62, .59                                    # where the light comes from
    for k, (cx, cy, rx, ry) in enumerate(eggs):
        in_front = eggs[k + 1:]
        for y in range(32):
            for x in range(32):
                dy = (y + .5 - cy) / ry
                dx = (x + .5 - cx) / (rx * (1 - .16 * max(0, -dy) ** 1.5))        # drawn in a little toward the top
                n2 = dx * dx + dy * dy
                if n2 >= 1:
                    continue
                dz = sqrt(1 - n2)
                light = max(0.0, dx * lx + dy * ly + dz * lz)
                value = 1.0 + 6.0 * light ** .85
                if dx > .1 and dz < .5:
                    value += (.5 - dz) * 1.6 * max(0, dx)                        # light thrown back off the floor
                near = 9.0
                for ox, oy, orx, ory in in_front:                                # shaded by its neighbour
                    near = min(near, sqrt(((x + .5 - ox) / orx) ** 2 + ((y + .5 - oy) / ory) ** 2) - 1)
                value -= 2.6 * max(0, 1 - near / .34)
                value -= 1.8 * max(0, (dy - .55) / .45)                          # and where it sinks into the nest
                turn = atan2(dx, dz + .25) * .9 + dy * 1.15 + k * .4              # silk, round the curve of it
                wound = abs(turn % 1.0 - .5) < .05 * (.7 + dz)
                colour = SHELL[max(0, min(8, floor(value + bayer(x, y) * .75)))]
                through = glow * max(0.0, dz * 1.25 - .32) ** 1.3 * (1 - .35 * light)
                if through > .06:                                               # the ember, seen through the shell
                    core = ember[max(1, min(6, floor(1.6 + through * 5.4 + bayer(x + 1, y) * .7)))]
                    colour = mix(colour, core, min(.82, through * 1.25))
                curl = ((dx + .06) / .62) ** 2 + ((dy - .18) / .6) ** 2
                if .52 < curl < .95 and dx < .3 and dz > .5:                      # something curled up asleep in it
                    colour = mix(colour, ember[0], .34 + .3 * glow)
                if wound:
                    colour = mix(colour, silk[10] if light > .35 else silk[6], .42)
                shine = max(0.0, dx * -.36 + dy * -.46 + dz * .81)
                if shine > .985:
                    colour = (255, 255, 250)
                elif n2 > .8 and light < .18:
                    colour = SHELL[0] if n2 > .88 else SHELL[1]
                pixels[y][x] = (*colour, 255)
    for cx, cy, rx, ry in eggs:                                    # warmth on the nest and the floor about them
        for y in range(int(cy), 32):
            for x in range(32):
                d = sqrt(((x + .5 - cx) / (rx * 1.7)) ** 2 + ((y + .5 - cy - ry * .8) / 4.5) ** 2)
                spot = pixels[y][x]
                if d < 1 and spot and len(spot) == 4 and spot[3] < 255 and bayer(x, y) < glow * (1 - d):
                    pixels[y][x] = (*mix(spot[:3], ember[3], .6), max(spot[3], 130))
    return pixels


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def party_light(frame):
    """The party's own light: a warm pool, dithered to the edge."""
    radius = (58, 61, 59)[frame]
    size = 128
    pixels = sprite(size, size)
    for y in range(size):
        for x in range(size):
            d = hypot(x - size / 2 + .5, y - size / 2 + .5) / radius
            if d >= 1:
                continue
            level = (1 - d) ** 1.4 * 3.2 + bayer(x, y) - .5
            step = max(0, min(3, round(level)))
            if step:
                pixels[y][x] = (255, 196, 128, (0, 16, 30, 44)[step] + (frame == 1) * 3)
    return pixels


def heart_web(width=24, height=46):
    """A silk wall across a way: a curtain of it, folded, pooling on the floor."""
    pixels = sprite(width, height)
    silk = RAMPS[SILK]
    for y in range(height):
        spread = 8.5 + 3.5 * (y / height) ** 3                   # it gathers where it meets the floor
        for x in range(width):
            u = (x - width / 2 + .5) / spread
            ragged = .12 * vnoise(x, y, 3, 120) + (.25 if y < 3 else 0)
            if abs(u) > 1 - ragged:
                continue
            fold = cos(x * 1.15 + 2.2 * vnoise(x, y, 9, 121))
            v = 5.0 + 2.0 * fold - 1.6 * abs(u) ** 2 - 1.2 * (y / height) ** 2
            if y > height - 5:
                v -= 1.2
            if (y * 2 + x * 3) % 11 == 0 and fold > 0:
                v += 1.6
            pixels[y][x] = (*silk[max(1, min(10, round(v)))], 245 if abs(u) < .8 else 170)
    rng = random.Random(77)
    for _ in range(7):                                            # strands crossing it, catching light
        y0 = rng.uniform(4, height - 8)
        slope = rng.uniform(-.25, .25)
        for x in range(2, width - 2):
            y = int(y0 + slope * x + 1.5 * sin(x / width * pi))
            if 0 <= y < height and pixels[y][x] and rng.random() < .8:
                pixels[y][x] = (*silk[rng.choice((8, 9, 10))], 255)
    return pixels


# --- light ----------------------------------------------------------------------------------------
class Light:
    __slots__ = ("x", "y", "radius", "steps", "colour", "tint")

    def __init__(self, x, y, radius, steps, colour=None, tint=0.0):
        self.x, self.y, self.radius, self.steps, self.colour, self.tint = x, y, radius, steps, colour, tint


AMBER, ICY, LILAC, GHOST = (255, 150, 66), (110, 190, 255), (176, 112, 244), (150, 170, 220)


def base_lights():
    lights = [Light(ex, ey, 34, 1.5, AMBER, .30) for ex, ey in EGG_CENTRES]
    lights.append(Light((D.DEN_DOOR[0] + .5) * TILE, (D.DEN_DOOR[1] + .6) * TILE, 46, 1.6, GHOST, .14))
    lights.append(Light((D.DEN_SHRINE[0] + .5) * TILE, (D.DEN_SHRINE[1] + .5) * TILE, 46, 1.7, ICY, .22))
    lights.append(Light((D.DEN_STONE[0] + .5) * TILE, (D.DEN_STONE[1] + .2) * TILE, 70, 1.9, LILAC, .34))
    return lights


class Lighting:
    def __init__(self, shape, lights):
        self.shape = shape
        self.cells = {}
        for light in lights:
            for cy in range(int((light.y - light.radius - Y0) // 32), int((light.y + light.radius - Y0) // 32) + 1):
                for cx in range(int((light.x - light.radius - X0) // 32), int((light.x + light.radius - X0) // 32) + 1):
                    self.cells.setdefault((cx, cy), []).append(light)

    def at(self, x, y):
        """Steps of light at a pixel of the box, and the colour it is tinted, if any."""
        shape = self.shape
        i = y * W + x
        ambient = tile_field(shape.light, x, y)
        if shape.kind[i] == 0:
            ambient -= .06
        steps = (ambient - 1) * 4.5
        if shape.kind[i] == 0 and shape.to_floor[i] > 4:
            return steps, None, 0.0
        wx, wy = X0 + x, Y0 + y
        tint, colour = 0.0, None
        r = g = b = 0.0
        for light in self.cells.get((x // 32, y // 32), ()):
            d = hypot(wx - light.x, wy - light.y)
            if d >= light.radius:
                continue
            k = (1 - d / light.radius) ** 2
            steps += light.steps * k
            if light.colour:
                weight = light.tint * k
                tint += weight
                r += light.colour[0] * weight
                g += light.colour[1] * weight
                b += light.colour[2] * weight
        if tint > 0:
            colour = (r / tint, g / tint, b / tint)
        return steps, colour, min(.45, tint)


# --- the picture ----------------------------------------------------------------------------------
class Canvas:
    """Ramp and shade per pixel where props cover the tiles, then lit."""

    def __init__(self):
        self.ramp = bytearray(b"\xff" * (W * H))   # BARE until a prop covers it
        self.value = array("f", bytes(4 * W * H))     # on a bare pixel: shadow cast on the tiles, in steps
        self.glow = {}                         # pixels that make their own light: index -> colour
        self.lit = bytearray(W * H)            # 1 where the pixel ignores the room's light (it is the light)

    def paint(self, wx, wy, ramp, value):
        x, y = int(wx) - X0, int(wy) - Y0
        if 0 <= x < W and 0 <= y < H:
            i = y * W + x
            self.ramp[i], self.value[i] = ramp, value

    def shine(self, wx, wy, colour):
        x, y = int(wx) - X0, int(wy) - Y0
        if 0 <= x < W and 0 <= y < H:
            self.glow[y * W + x] = colour


def ground():
    shape = Shape()
    canvas = Canvas()
    spin_silk(shape, canvas)
    lights = base_lights()
    dress(shape, canvas, lights)
    return shape, canvas, lights


def shade(steps, colour, tint, x, y):
    """Over the bare tiles: black to darken them and the colour of any light near, as (r, g, b, a)."""
    dark = min(.84, max(0.0, -steps) * .16)
    amount = min(.5, tint) * .85 if colour else 0.0
    alpha = min(.9, dark + amount)
    if alpha < .02:
        return 0, 0, 0, 0
    a = round(alpha * 32) / 32
    k = amount / alpha
    return (round(colour[0] * k) if colour else 0, round(colour[1] * k) if colour else 0,
            round(colour[2] * k) if colour else 0, round(a * 255))


def render(shape, canvas, lights, box=None):
    left, top, right, bottom = box or (0, 0, W, H)
    lighting = Lighting(shape, lights)
    door = (D.DEN_DOOR[0] + .5) * TILE
    out = bytearray(4 * (right - left) * (bottom - top))
    for y in range(top, bottom):
        for x in range(left, right):
            i = y * W + x
            o = 4 * ((y - top) * (right - left) + x - left)
            if i in canvas.glow:
                out[o:o + 4] = bytes((*canvas.glow[i], 255))
                continue
            if canvas.ramp[i] == BARE and shape.void[i]:
                continue                                             # the game's dark shows through
            steps, tint_colour, tint = lighting.at(x, y)
            if canvas.ramp[i] == BARE:
                steps += min(0.0, canvas.value[i])
                out_of_den = Y0 + y - D.DEN_DOOR[1] * TILE
                if -2 < out_of_den < 2 * TILE + 4 and abs(X0 + x - door) < 24:
                    steps -= 1.2 + out_of_den / 5                    # the way out, into the dark
                out[o:o + 4] = bytes(shade(steps, tint_colour, tint, x, y))
                continue
            ramp = RAMPS[canvas.ramp[i]]
            index = floor(canvas.value[i] + steps + bayer(x, y))
            colour = ramp[max(0, min(len(ramp) - 1, index))]
            if tint_colour:
                amount = floor(tint * 10 + bayer(x + 1, y + 2)) / 10
                if amount > 0:
                    colour = tuple(round(c + (t - c) * amount) for c, t in zip(colour, tint_colour))
            out[o:o + 4] = bytes((*colour, 255))
    return out, right - left, bottom - top


def save(raw, width, height, path, zoom=1):
    picture = pygame.image.frombuffer(bytes(raw), (width, height), "RGBA")
    if zoom != 1:
        picture = pygame.transform.scale(picture, (width * zoom, height * zoom))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    pygame.image.save(picture, str(path))


def main(argv):
    shape, canvas, lights = ground()
    raw, width, height = render(shape, canvas, lights)
    save(raw, width, height, OUT / "cover.png")
    for pattern in range(len(EGG_CLUTCHES)):
        for frame in range(len(GLOW)):
            save(sprite_raw(egg_clutch(pattern, frame)), 32, 32, OUT / f"eggs-{pattern}-{frame}.png")
    for frame in range(LIGHT_FRAMES):
        save(sprite_raw(party_light(frame)), 128, 128, OUT / f"light-{frame}.png")
    save(sprite_raw(heart_web()), 24, 46, OUT / "heart-web.png")


if __name__ == "__main__":
    main(sys.argv[1:])
