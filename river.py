"""The river through the Sunrest fields, and the footbridge that carries the west road over it.

It falls from the northern cliffs beside the Windehus road, runs down the west side of the ridge,
passes under the bridge and winds below the fallen chapel to the south edge. The art comes from
prepare_river.py. Everything in the river stands on its own tiles, which nobody can walk on but the
bridge, so the whole of it lies flat under the party.
"""
import tkinter as tk
from woods import FIELD_SIZE

TILE = 16
SCREEN = (320, 180)
TAG = "field_river"
FRAMES = 6
FRAME_SECONDS = .16
STRIP_ROWS = 3

# {row: (first column, last column)}
COURSE = {**{y: (9, 11) for y in range(3, 10)}, 10: (9, 12), **{y: (10, 12) for y in range(11, 21)},
          21: (9, 12), **{y: (9, 11) for y in range(22, 25)}, 25: (9, 12), 26: (10, 12), 27: (10, 13),
          28: (10, 15), 29: (11, 18), 30: (12, 21), 31: (14, 24), 32: (17, 26), 33: (20, 27),
          34: (23, 28), **{y: (25, 28) for y in range(35, 40)},
          40: (24, 28), 41: (23, 27), 42: (22, 26), **{y: (22, 25) for y in range(43, FIELD_SIZE[1])}}
RIVER = {(x, y) for y, (first, last) in COURSE.items() for x in range(first, last + 1)}
FALLS = {(x, y) for x in range(9, 12) for y in range(3)}
BRIDGE = {(x, 18) for x in range(10, 13)}
BLOCKED = RIVER - BRIDGE
# (picture, left, top) in px, in drawing order. A name ending in "-" is animated.
PIECES = (
    ("waterfall-", 9 * TILE, 0),
    ("rock-0-", 10 * TILE - 4, 6 * TILE), ("rock-1-", 11 * TILE - 4, 14 * TILE),
    ("rock-0-", 10 * TILE - 4, 23 * TILE), ("rock-1-", 15 * TILE - 4, 30 * TILE),
    ("rock-0-", 27 * TILE - 4, 36 * TILE),
    ("rock-1-", 25 * TILE - 4, 42 * TILE),
    ("lily-0", 27 * TILE + 2, 39 * TILE),
    ("reeds-0", 22 * TILE + 4, 43 * TILE + 8),
    ("lily-1", 10 * TILE + 4, 12 * TILE), ("lily-0", 11 * TILE - 2, 25 * TILE),
    ("lily-1", 13 * TILE, 29 * TILE), ("lily-0", 21 * TILE, 32 * TILE), ("lily-1", 26 * TILE, 34 * TILE),
    ("reeds-0", 9 * TILE + 5, 7 * TILE + 8), ("reeds-1", 12 * TILE - 6, 14 * TILE + 8),
    ("reeds-0", 10 * TILE + 1, 20 * TILE + 8), ("reeds-1", 9 * TILE + 6, 24 * TILE + 8),
    ("reeds-0", 17 * TILE, 29 * TILE + 8), ("reeds-1", 25 * TILE + 6, 37 * TILE + 8),
    ("bridge-l", 10 * TILE, 17 * TILE + 8), ("bridge-m", 11 * TILE, 17 * TILE + 8),
    ("bridge-r", 12 * TILE, 17 * TILE + 8),
)


def _wet(tile):
    # The river comes in under the falls and runs on past the south edge.
    last = FIELD_SIZE[1] - 1
    return tile in RIVER or tile in FALLS or (tile[0], last) in RIVER and tile[1] > last


def water_mask(x, y):
    """Corner bits (1 TL, 2 TR, 4 BL, 8 BR) where all four tiles round the corner are river."""
    return sum(bit for bit, cx, cy in ((1, x, y), (2, x + 1, y), (4, x, y + 1), (8, x + 1, y + 1))
               if all(_wet((cx - dx, cy - dy)) for dx in (0, 1) for dy in (0, 1)))


def strips():
    """The river cut into short bands of rows: (left, top, right, bottom) in tiles."""
    tiles = RIVER | FALLS
    for top in range(0, FIELD_SIZE[1], STRIP_ROWS):
        bottom = min(top + STRIP_ROWS, FIELD_SIZE[1])
        columns = [x for x, y in tiles if top <= y < bottom]
        yield min(columns), top, max(columns) + 1, bottom


class FieldRiver:
    def __init__(self, app, assets, scale):
        self.app, self.scale = app, scale
        self.folder = assets / "river"
        self.art = {}
        self.frame = 0
        c = app.canvas
        # [bounds in tiles, canvas item, pictures (drawn when the strip is first seen)]
        self.strips = [[bounds, c.create_image(0, 0, anchor="nw", state="hidden", tags=TAG), None]
                       for bounds in strips()]
        self.shown = []
        c.tag_lower(TAG)                    # the ground is always lowered beneath this

    def _picture(self, name):
        if name not in self.art:
            self.art[name] = tk.PhotoImage(master=self.app.root, file=str(self.folder / f"{name}.png"))
        return self.art[name]

    def _draw_strip(self, bounds, frame):
        """One solid picture of a strip: the field's own ground, the water, then what stands in it."""
        left, top, right, bottom = bounds
        s = self.scale
        photo = tk.PhotoImage(master=self.app.root, width=(right-left)*TILE*s, height=(bottom-top)*TILE*s)
        water = self._picture(f"water-{frame}")
        self.app.lay_fields(photo, left * TILE, top * TILE, right * TILE, bottom * TILE)
        for y in range(top, bottom):
            for x in range(left, right):
                at = ((x - left) * TILE * s, (y - top) * TILE * s)
                mask = water_mask(x, y) if (x, y) in RIVER else 0
                if mask:
                    u, v = mask * TILE, (y % 4 * 4 + x % 4) * TILE
                    photo.tk.call(photo, "copy", water, "-from", u, v, u + TILE, v + TILE, "-zoom", s, "-to", *at)
        look = getattr(self.app, "field_look", None)
        if look:                            # the field's dressing: cliffs, paving and woods by the water
            look.lay(photo, left * TILE, top * TILE, right * TILE, bottom * TILE)
        for name, px, py in PIECES:
            art = self._picture(f"{name}{frame}" if name.endswith("-") else name)
            x0, y0 = max(px, left * TILE), max(py, top * TILE)
            x1, y1 = min(px + art.width(), right * TILE), min(py + art.height(), bottom * TILE)
            if x0 < x1 and y0 < y1:
                photo.tk.call(photo, "copy", art, "-from", x0 - px, y0 - py, x1 - px, y1 - py, "-zoom", s,
                              "-to", (x0 - left * TILE) * s, (y0 - top * TILE) * s)
        self.app.canvas.on_grid(photo)
        self.app.canvas.prepare_image(photo)
        return photo

    def render(self, camera):
        a, c, s = self.app, self.app.canvas, self.scale
        cx, cy = camera
        visible = a.outdoors and not a.in_town and not a.meadow_wind.covers()      # the living grass paints the river too
        self.shown = []
        for strip in self.strips:
            (left, top, right, bottom), item, pictures = strip
            if not (visible and left * TILE < cx + SCREEN[0] and right * TILE > cx
                    and top * TILE < cy + SCREEN[1] and bottom * TILE > cy):
                c.itemconfigure(item, state="hidden")
                continue
            if pictures is None:
                pictures = strip[2] = [None] * FRAMES
            if pictures[self.frame] is None:
                pictures[self.frame] = self._draw_strip(strip[0], self.frame)
            c.coords(item, (left * TILE - cx) * s, (top * TILE - cy) * s)
            c.itemconfigure(item, state="normal", image=pictures[self.frame])
            self.shown.append(strip)

    def animate(self, now):
        frame = int(now / FRAME_SECONDS) % FRAMES
        if self.shown and frame != self.frame:
            self.frame = frame
            for _, item, pictures in self.shown:
                if pictures[frame]:         # one that isn't drawn yet keeps the picture it has for a moment
                    self.app.canvas.itemconfigure(item, image=pictures[frame])
        else:
            self._draw_ahead()

    def _draw_ahead(self):
        """Draw one picture of what is in view, soonest needed first, so no step waits for all six."""
        for step in range(FRAMES):
            frame = (self.frame + step) % FRAMES
            for bounds, _, pictures in self.shown:
                if pictures[frame] is None:
                    pictures[frame] = self._draw_strip(bounds, frame)
                    return
