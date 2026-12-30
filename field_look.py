"""How the Sunrest fields are dressed: see-through pictures the size of the whole field, laid in turn
over the field's own ground wherever it is built, the chunks the field is cut into and the river's
strips alike. Back to front:
    mountain   the cliffs and the ridge given height (prepare_mountain.py)
    old city   the paving round the ruins (prepare_old_city.py)
    woods      the pine wood round the field's edges (prepare_woods.py)
"""

from pathlib import Path
import tkinter as tk

from grassland import ENTRANCE, RIDGE, TOWN_ROAD
from old_city import PAVED
from river import RIVER
from woods import BLOCKED as WOODS_BLOCKED, FIELD_SIZE, TRACK_WEST, TRAIL

ASSETS = Path(__file__).resolve().parent / "assets"
TILE = 16
FIELD = FIELD_SIZE


def _around(tiles, reach=1):
    return frozenset((x + dx, y + dy) for x, y in tiles for dx in range(-reach, reach + 1)
                     for dy in range(-reach, reach + 1))


MOUNTAIN = frozenset(({(x, y) for x in range(FIELD[0]) for y in range(3)} | set(RIDGE)) - set(TOWN_ROAD) - set(RIVER))
LAYERS = (
    ("mountain", ASSETS / "mountain" / "cover.png", _around(MOUNTAIN, 1) | _around([ENTRANCE], 3)),
    ("old city", ASSETS / "old_city" / "ground.png", _around(PAVED, 1)),
    ("woods", ASSETS / "woods" / "cover.png", _around(WOODS_BLOCKED, 1) | TRAIL | TRACK_WEST),
)


class Layer:
    def __init__(self, root, name, path, near):
        self.name, self.near = name, near
        self.art = tk.PhotoImage(master=root, file=str(path))
        self.width, self.height = self.art.width(), self.art.height()

    def touches(self, left, top, right, bottom):
        """Whether this picture has anything over tiles left..right-1, top..bottom-1."""
        return any((x, y) in self.near for x in range(left, right) for y in range(top, bottom))


class FieldLook:
    def __init__(self, root, scale, layers=LAYERS):
        self.scale = scale
        self.layers = [Layer(root, *layer) for layer in layers]

    def layer(self, name):
        return next(layer for layer in self.layers if layer.name == name)

    def touches(self, left, top, right, bottom):
        """Whether any picture has anything over tiles left..right-1, top..bottom-1."""
        return any(layer.touches(left, top, right, bottom) for layer in self.layers)

    def lay(self, photo, left, top, right, bottom):
        """Lay every picture that reaches them over the field pixels left..right, top..bottom (native
        px), which `photo` holds at screen scale from its top-left corner."""
        s = self.scale
        tiles = left // TILE, top // TILE, -(-right // TILE), -(-bottom // TILE)
        for layer in self.layers:
            if not layer.touches(*tiles):
                continue
            x0, y0 = max(left, 0), max(top, 0)
            x1, y1 = min(right, layer.width), min(bottom, layer.height)
            if x0 < x1 and y0 < y1:
                photo.tk.call(photo, "copy", layer.art, "-from", x0, y0, x1, y1,
                              "-to", (x0 - left) * s, (y0 - top) * s, "-zoom", s, "-compositingrule", "overlay")

    def cover(self, photo, key, tiles):
        """Lay the pictures over field chunk `key`, `tiles` square."""
        left, top = key[0] * tiles * TILE, key[1] * tiles * TILE
        self.lay(photo, left, top, left + tiles * TILE, top + tiles * TILE)
