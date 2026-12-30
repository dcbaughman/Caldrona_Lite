"""The three astral stones in the world, afloat over their pedestals.

Each is a loop of drawn frames (prepare_stones.py) at the pace of its own energy: Ondastela rides a
slow swell, Noktakoro beats twice and rests, and Senbranka hardly moves inside a turning ring.
"""
import tkinter as tk

TILE = 16
SIZE = (56, 78)                     # one frame; the pedestal's foot is the bottom edge
FRAMES = {"ondastela": 24, "noktakoro": 20, "senbranka": 32}
LOOP_SECONDS = {"ondastela": 2.9, "noktakoro": 1.9, "senbranka": 5.6}


class FloatingStone:
    """One stone and its pedestal. The pedestal stands on `tile`; anyone north of it is behind it."""

    def __init__(self, app, assets, scale, name, tile, visible):
        self.app, self.scale, self.name, self.tile, self.visible = app, scale, name, tile, visible
        self.path = assets / "stones" / f"{name}.png"
        self.strip, self.frames, self.frame = None, {}, 0
        self.item = app.canvas.create_image(0, 0, anchor="s", state="hidden", tags="astral_stone")

    def _picture(self):
        """The frame it is on, cut from the strip the first time round."""
        picture = self.frames.get(self.frame)
        if picture is None:
            root, (w, h) = self.app.root, SIZE
            if self.strip is None:
                self.strip = tk.PhotoImage(master=root, file=str(self.path))
            picture = self.frames[self.frame] = tk.PhotoImage(master=root, width=w * self.scale, height=h * self.scale)
            picture.tk.call(picture, "copy", self.strip, "-from", self.frame * w, 0, (self.frame + 1) * w, h,
                            "-zoom", self.scale)
        return picture

    def render(self, camera):
        """Run after the field has placed the party."""
        c, s, (cx, cy) = self.app.canvas, self.scale, camera
        if not self.visible():
            c.itemconfigure(self.item, state="hidden")
            return
        x, foot = (self.tile[0] + .5) * TILE, (self.tile[1] + 1) * TILE
        c.coords(self.item, (x - cx) * s, (foot - cy) * s)
        c.itemconfigure(self.item, state="normal", image=self._picture())

    def cover_walkers(self):
        """Put a walker standing close behind the stone under it. The field code has just lifted
        the whole party over everything, so nobody else needs moving."""
        a = self.app
        if not self.visible():
            return
        x, foot = (self.tile[0] + .5) * TILE, (self.tile[1] + 1) * TILE
        walkers = a.field_walkers
        for wx, wy, item in sorted(walkers, key=lambda walker: -walker[1]):
            if abs(wx - x) < SIZE[0] and foot - SIZE[1] - TILE < wy + TILE / 2 < foot:
                a.canvas.tag_lower(item, self.item)

    def animate(self, now):
        if not self.visible():
            return
        count = FRAMES[self.name]
        frame = int(now / LOOP_SECONDS[self.name] * count) % count
        if frame != self.frame:
            self.frame = frame
            self.app.canvas.itemconfigure(self.item, image=self._picture())
