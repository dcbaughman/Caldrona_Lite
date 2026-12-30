"""How the Depths are drawn over the cave's tiles (prepare_depths.py), and what moves there.

The cover is one see-through picture of everything the camera can see while the party is in the lair:
silk, props, the chasm and the light of each room, laid over the tiles the game lays. The egg sacs
breathe, each to its own beat, and the party carries a small warm light through the dark.
"""

from pathlib import Path
import tkinter as tk

from depths import EGG_SACS, LOOK_BOX as BOX

ART = Path(__file__).resolve().parent / "assets" / "depths"
TILE = 16
EGG_PATTERNS, EGG_FRAMES, LIGHT_FRAMES = 3, 4, 3
EGG_BEAT = .32                  # seconds per frame of the embers' breathing
LIGHT_BEAT = .17                # and of the party's light flickering


class DepthsLook:
    def __init__(self, root, scale):
        self.root, self.scale = root, scale
        self.cover_art = tk.PhotoImage(master=root, file=str(ART / "cover.png"))
        self.width, self.height = self.cover_art.width(), self.cover_art.height()
        self.eggs = [[self._load(f"eggs-{pattern}-{frame}.png") for frame in range(EGG_FRAMES)]
                     for pattern in range(EGG_PATTERNS)]
        self.lights = [self._load(f"light-{frame}.png") for frame in range(LIGHT_FRAMES)]
        self.heart_web = self._load("heart-web.png")
        self.nothing = tk.PhotoImage(master=root, width=TILE * scale, height=TILE * scale)
        # Neighbouring clutches never breathe together.
        self.egg_phase = {tile: (tile[0] * 7 + tile[1] * 3) % EGG_FRAMES for tile in EGG_SACS}

    def _load(self, name):
        return tk.PhotoImage(master=self.root, file=str(ART / name)).zoom(self.scale)

    def cover(self, photo, key, tiles):
        """Lay the cover's piece for chunk `key`, `tiles` square, over the tiles already in `photo`."""
        s = self.scale
        x0, y0 = (key[0] * tiles - BOX[0]) * TILE, (key[1] * tiles - BOX[1]) * TILE
        left, top = max(x0, 0), max(y0, 0)
        right, bottom = min(x0 + tiles * TILE, self.width), min(y0 + tiles * TILE, self.height)
        if left < right and top < bottom:
            photo.tk.call(photo, "copy", self.cover_art, "-from", left, top, right, bottom,
                          "-to", (left - x0) * s, (top - y0) * s, "-zoom", s, "-compositingrule", "overlay")

    def egg_frame(self, tile, pattern, now):
        return self.eggs[pattern][(int(now / EGG_BEAT) + self.egg_phase[tile]) % EGG_FRAMES]

    def light_frame(self, now):
        return self.lights[int(now / LIGHT_BEAT) % len(self.lights)]
