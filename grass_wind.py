"""Wind through the short meadow grass and the seed heads on the Mill Road."""

from math import floor, sin, tau
from random import Random
import tkinter as tk

from grassland import ROAD, TOWN_ROAD
import mill_road_map as mill
from river import RIVER
from wind_clock import wind_time


TAG = "meadow_wind"
TILE = 16
PALETTES = {
    "green": ("#36441a", "#47551d", "#646d24", "#81832c", "#a49a3d"),
    "gold": ("#4e4c19", "#736221", "#947424", "#bd9030", "#e0b54e"),
    "tall": ("#303c1a", "#4a5620", "#6c722a", "#928e3a", "#b8aa52", "#d6c674"),
}


def _blades(root, kind, shape, lean):
    """Each pose grows from the same roots. Bend the tips and shorten the arc in a gust."""
    rng = Random(shape)
    tall = kind == "tall"
    palette = PALETTES[kind]
    pic = tk.PhotoImage(master=root, width=36, height=24)
    for foot in (rng.randint(15, 18), rng.randint(20, 22)):
        centre = rng.randint(12, 23)
        for _ in range(10 if tall else rng.randint(4, 10)):
            x, y = centre + rng.randint(-4, 4), foot + rng.randint(-1, 1)
            length = rng.randint(4, 7) if tall else rng.randint(3, 6)      # knee high, like the grass painted under it
            bend = rng.uniform(-1.4, 1.4) + lean * length * (.15 if tall else .18)
            height = length - round(bend * bend / (2 * length))
            light = rng.uniform(2.4, 4.5) + lean * .15 - tall * .5
            for k in range(height + 1):
                t = k / height
                px = x + round(bend * t * t)
                pic.put(palette[int(light * t)], (px, y - k))
            if tall and light > 3.8:
                pic.put(palette[-1], (px, y - height - 1))
    return pic


class MeadowWind:
    def __init__(self, app, scale, view):
        self.app, self.scale, self.view = app, scale, view
        self.frames = {}
        self.visible = {}
        self.area = self.camera = self.bounds = None
        self.tick = 0

    def _patch(self, tx, ty):
        a = self.app
        tile = tx, ty
        if self.area == "road":
            if not (0 <= tx < mill.WIDTH and 0 <= ty < mill.HEIGHT and mill.at(tx, ty) in ('.', '"')):
                return
            ground = a.windehus.road.picture("ground")
            tall = mill.at(tx, ty) == '"'
        else:
            if (tile not in a.grassland_map.floor or tile in ROAD or tile in TOWN_ROAD or tile in RIVER
                    or any(tile in layer.near for layer in a.field_look.layers)):
                return
            ground, tall = a.fields_ground, False

        # The painted tracks wander past their tile edges. Check the ground under each tuft.
        rng = Random(ty * 1024 + tx)
        x = tx * TILE + rng.randint(4, 12)
        y = ty * TILE + rng.randint(8, 15)
        if not tall and rng.random() < .13:
            return
        if x < 5 or x + 5 >= ground.width():
            return
        colors = [ground.get(x + dx, y - dy) for dx, dy in ((-5, 5), (0, 2), (5, 5))]
        if any(r > g and b > g * .45 for r, g, b in colors):
            return
        kind = "tall" if tall else "gold" if sum(r - g for r, g, b in colors) > 15 else "green"
        phase = .037 * x + .018 * y + .65 * sin(y * .06) + rng.uniform(-.25, .25)
        return x, y, kind, rng.randrange(8), phase

    def _pose(self, phase):
        # Two ripples in each long gust, with a brief recoil as the wind lets up.
        t = tau * self.tick / 48
        return round(.65 + 1.25 * sin(2 * t - phase) + .85 * sin(t - .55 * phase))

    def _picture(self, kind, shape, pose):
        key = kind, shape, pose
        if key not in self.frames:
            pic = _blades(self.app.root, *key)
            self.frames[key] = self.app.canvas.on_grid(pic.zoom(self.scale))
        return self.frames[key]

    def render(self, camera):
        a, c = self.app, self.app.canvas
        area = None
        if a.in_town and a.windehus.road.inside:
            area = "road"
        elif a.outdoors and not a.in_town:
            area = "fields"
        if area != self.area:
            c.delete(TAG)
            self.visible.clear()
            self.area, self.bounds, self.camera = area, None, camera
        if not area:
            return
        c.scroll_layer(TAG, self.camera, camera, self.scale)
        self.camera = camera
        cx, cy = camera
        left, top = floor(cx / TILE), floor(cy / TILE)
        if self.bounds == (left, top):
            return
        self.bounds = left, top
        width, height = self.view
        tiles = {(x, y) for y in range(top - 1, top + height // TILE + 3)
                 for x in range(left - 1, left + width // TILE + 2)}
        for tile in self.visible.keys() - tiles:
            c.delete(self.visible.pop(tile)[0])
        for tile in sorted(tiles - self.visible.keys()):
            patch = self._patch(*tile)
            if not patch:
                continue
            x, y, kind, shape, phase = patch
            pose = self._pose(phase)
            item = c.create_image((x - cx) * self.scale, (y - cy) * self.scale, anchor="s",
                                  image=self._picture(kind, shape, pose), tags=TAG)
            self.visible[tile] = item, kind, shape, phase, pose
        c.tag_raise(TAG, "world")

    def animate(self, now):
        tick = int(wind_time(now) * 10) % 48
        if tick == self.tick or not self.area:
            return
        self.tick = tick
        for tile, (item, kind, shape, phase, old) in self.visible.items():
            pose = self._pose(phase)
            if pose != old:
                self.app.canvas.itemconfigure(item, image=self._picture(kind, shape, pose))
                self.visible[tile] = item, kind, shape, phase, pose
