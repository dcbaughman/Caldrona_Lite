"""How the mine is dressed over the cave's tiles (prepare_mine.py), the way the lair is (depths_look.py).

Two see-through pictures, one for the excavation and Astral Hollow, one for the Lower Workings, hold the
light of each room and everything laid flat or fixed to a wall: the cart track, the timbering, the standing
water. Over them the lamps flicker, and the party walks under the beams at the mouths of the shafts.
Nothing here is ever in the way: what is on the floor is flat, and what stands up stands in the rock.
"""
from math import sin
from pathlib import Path
import tkinter as tk
from puddles import Footfalls

ART = Path(__file__).resolve().parent / "assets" / "mine"
TILE = 16
# What each picture covers, in tiles: left, top, right, bottom.
MINE_BOX, WORKINGS_BOX = (0, 0, 84, 36), (0, 40, 44, 80)
# Lamps, only where somebody would be working by one: the mouth where the carts were tallied, the junction,
# both ends of the seam still being cut, the gate, and Larvel's drift; and below, the timbering, the foreman's
# cache and the refuge. Each hangs from a braced post on the wall above one of these floor tiles.
MINE_LAMPS = ((5, 3), (15, 21), (25, 2), (32, 2), (44, 5), (18, 14), (57, 3), (67, 3), (75, 2))
WORKINGS_LAMPS = ((22, 45), (17, 64), (34, 63))
LAMP_FRAMES, LAMP_BEAT = 4, .13
LAMP_OFF = 7, -24                       # from the middle of the tile's top edge to the top of the lamp, px
# Shafts that open in a room's north wall: the left of the three tiles across, and the wall's upper row.
MINE_PORTALS, WORKINGS_PORTALS = ((10, 19), (28, 19)), ((20, 54), (5, 68))
PORTAL_REACH = 10                       # how far a beam runs on past the opening at each end, px
TAG = "mine_look"


def _patch(x, y, seed):
    """0 to 1, slow to change from tile to tile: where the seam comes near the surface."""
    return .5 + .25 * (sin(x * .71 + seed) + sin(y * .93 - x * .37 + seed * 1.7))


def drawn(tile, floor):
    """Whether the game lays anything here: floor, or the wall round it. Past that the cave is dark."""
    x, y = tile
    return (tile in floor or (x, y + 1) in floor or (x, y + 2) in floor or (x, y - 1) in floor
            or any((x + dx, y + rise) in floor for dx in (1, -1) for rise in (-1, 0, 1, 2)))


def dark_runs(tile, floor, reach=5):
    """Where the cave is dark within reach of a tile, as runs along each row: [(left, y, right)]. The party's
    light is covered over there, so the dark past the walls stays dark."""
    runs = []
    for y in range(tile[1] - reach, tile[1] + reach + 1):
        start = None
        for x in range(tile[0] - reach, tile[0] + reach + 2):
            dark = x <= tile[0] + reach and not drawn((x, y), floor)
            if dark and start is None:
                start = x
            elif not dark and start is not None:
                runs.append((start, y, x))
                start = None
    return runs


def floor_kind(tile, floor):
    """Which of the cave's four floor tiles lies here: plain rock (0 or 2), or a streak of blue ore (1) or
    of ember stone (3). The ore shows in runs along the foot of the walls, not out in the open."""
    x, y = tile
    roll = ((x * 73856093) ^ (y * 19349663)) & 0xffffffff
    plain = 2 if roll % 100 < 30 else 0
    by_wall = any((x + dx, y + dy) not in floor for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
    near = by_wall or any((x + dx, y + dy) not in floor for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2)))
    if near and _patch(x, y, 2.0) > (.74 if by_wall else .88) and roll % 5:
        return 3 if _patch(x, y, 7.3) > .62 else 1
    return plain


class MineLook:
    def __init__(self, app, scale):
        self.app, self.scale = app, scale
        self.footfalls = Footfalls(app, ART / "workings-water.png", (WORKINGS_BOX[0]*TILE, WORKINGS_BOX[1]*TILE), scale)
        self.art = {}
        self.lamps = {}                 # {tile: canvas item}, made the first time the mine is seen
        self.beams = {}
        self.frames = None

    def _picture(self, name, zoom=1):
        if (name, zoom) not in self.art:
            image = tk.PhotoImage(master=self.app.root, file=str(ART / f"{name}.png"))
            self.art[name, zoom] = image.zoom(zoom) if zoom > 1 else image
        return self.art[name, zoom]

    def cover(self, photo, key, tiles, workings, dark):
        """Lay the piece for chunk `key`, `tiles` square, over the tiles already in `photo`."""
        box, name, s = (WORKINGS_BOX, "workings", self.scale) if workings else (MINE_BOX, "cover", self.scale)
        art = self._picture(name)
        x0, y0 = (key[0] * tiles - box[0]) * TILE, (key[1] * tiles - box[1]) * TILE
        left, top = max(x0, 0), max(y0, 0)
        right, bottom = min(x0 + tiles * TILE, art.width()), min(y0 + tiles * TILE, art.height())
        if left < right and top < bottom:
            photo.tk.call(photo, "copy", art, "-from", left, top, right, bottom,
                          "-to", (left - x0) * s, (top - y0) * s, "-zoom", s, "-compositingrule", "overlay")
        if not workings:
            # The drift and Astral Hollow share an atlas, but are on different levels.
            # Keep the other level beyond the rock even with the camera against the wall.
            holes = ((0, 0, 84, 7), (0, 7, 62, 36)) if self.app.in_chamber else ((62, 7, 84, 36),)
            for x, y, end_x, end_y in holes:
                l, t = max(0, x - key[0] * tiles), max(0, y - key[1] * tiles)
                r, b = min(tiles, end_x - key[0] * tiles), min(tiles, end_y - key[1] * tiles)
                if l < r and t < b:
                    photo.put(dark, to=tuple(v * TILE * s for v in (l, t, r, b)))

    def _make(self):
        c = self.app.canvas
        self.frames = [self._picture(f"lamp-{frame}", self.scale) for frame in range(LAMP_FRAMES)]
        for tile in MINE_LAMPS + WORKINGS_LAMPS:
            self.lamps[tile] = c.create_image(0, 0, anchor="n", state="hidden", image=self.frames[0], tags=(TAG,))
        beam = self._picture("beam", self.scale)
        for spot in MINE_PORTALS + WORKINGS_PORTALS:
            self.beams[spot] = c.create_image(0, 0, anchor="nw", state="hidden", image=beam, tags=(TAG,))

    def render(self, camera):
        """After the field has placed the party: the lamps behind them, the beams over their heads."""
        a, c, s = self.app, self.app.canvas, self.scale
        here = not a.outdoors and not a._in_den() and not a.in_chamber
        if not here:
            c.itemconfigure(TAG, state="hidden")
            return
        if self.frames is None:
            self._make()
        workings = a.lower_workings.here()
        cx, cy = camera
        for tile, item in self.lamps.items():
            shown = (tile in WORKINGS_LAMPS) == workings
            if shown:
                c.coords(item, ((tile[0] + .5) * TILE + LAMP_OFF[0] - cx) * s, (tile[1] * TILE + LAMP_OFF[1] - cy) * s)
                c.tag_raise(item, "world")
            c.itemconfigure(item, state="normal" if shown else "hidden")
        for spot, item in self.beams.items():
            shown = (spot in WORKINGS_PORTALS) == workings
            if shown:
                c.coords(item, (spot[0] * TILE - PORTAL_REACH - cx) * s, (spot[1] * TILE - 4 - cy) * s)
                c.tag_raise(item, "world_party")
            c.itemconfigure(item, state="normal" if shown else "hidden")

    def animate(self, now):
        if self.frames is None:
            return
        for n, item in enumerate(self.lamps.values()):
            beat = int(now / LAMP_BEAT) + n * 3
            self.app.canvas.itemconfigure(item, image=self.frames[(0, 1, 0, 2, 3, 1, 0, 2)[beat % 8]])
