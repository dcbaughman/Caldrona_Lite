"""Boot splashes and broken rings, drawn on the native map pixel grid."""
from collections import OrderedDict
from math import cos, sin, tau
import tkinter as tk


BEAT = .045
FRAMES = 10
RADIUS = 12
RIM = ("#acd6ed", "#76abcd", "#5986b2", "#456891", "#395477", "#2c3d63")


def spray(frame):
    """Yield offsets from the planted boot. Only the airborne drops can cross a bank."""
    radius = 3 + frame
    for i in range(56):
        if (i + 4) % 14 < 2 + frame // 2 or (i * 13) % 23 < frame:
            continue
        angle = tau * i / 56
        x, y = round(radius * cos(angle)), round(.42 * radius * sin(angle))
        yield x, y, RIM[frame // 2 + (i % 7 > 2)], True
    for dx, dy, height, duration in ((-9, 1, 6, 5), (7, -1, 5, 4), (10, 2, 3, 5), (-6, 2, 3, 3)):
        if frame >= duration:
            continue
        t = (frame + .5) / duration
        x = round(dx * (.38 + .62 * t))
        y = round(dy * t - 4 * height * t * (1 - t))
        yield x, y, RIM[0 if t < .65 else 2], False
        if frame == 0:
            yield x, y + 1, RIM[2], False


class Footfalls:
    def __init__(self, app, path, origin, scale):
        self.app, self.scale = app, scale
        self.path, self.origin = path, origin
        self.mask = None
        self.pictures = OrderedDict()
        self.live = []
        self.last = None

    def wet(self, x, y):
        if self.mask is None:
            self.mask = tk.PhotoImage(master=self.app.root, file=str(self.path))
            self.width, self.height = self.mask.width(), self.mask.height()
        u, v = x - self.origin[0], y - self.origin[1]
        return 0 <= u < self.width and 0 <= v < self.height and not self.mask.transparency_get(u, v)

    def plant(self, step, now):
        if self.last is step or not self.app.lower_workings.here():
            return
        self.last = step
        # The walk cycle plants a foot halfway through each stride. Use world
        # coordinates even on a frame that skipped straight to the end.
        seen = set()
        for (x, y), (tx, ty, _) in zip(step.start, self.app.party_trail.positions):
            dx, dy = tx - x, ty - y
            if abs(dx) + abs(dy) != 16:
                continue
            side = 1 if step.first_beat else -1
            px, py = round(x + dx/2 - side*dy/8), round(y + dy/2 + side*dx/8 + 7)
            if (px, py) in seen or not self.wet(px, py):
                continue
            seen.add((px, py))
            item = self.app.canvas.create_image(0, 0, tags="puddle")
            self.live.append((now, px, py, item, -1))

    def picture(self, x, y, frame):
        key = x, y, frame
        if key not in self.pictures:
            # Limit both the original frames and the canvas's scaled copies.
            if len(self.pictures) >= 128:
                _, old = self.pictures.popitem(last=False)
                self.app.canvas.forget_image(old)
            pic = tk.PhotoImage(master=self.app.root, width=2*RADIUS+1, height=15)
            for dx, dy, color, surface in spray(frame):
                if not surface or self.wet(x + dx, y + dy):
                    pic.put(color, (RADIUS + dx, 7 + dy))
            self.pictures[key] = pic.zoom(self.scale)
        self.pictures.move_to_end(key)
        return self.pictures[key]

    def draw(self, now):
        if not self.live:
            return
        a, c = self.app, self.app.canvas
        if not a.lower_workings.here():
            c.delete("puddle")
            self.live.clear()
            return
        cx, cy = a.world_camera
        keep = []
        for start, x, y, item, previous in self.live:
            frame = max(previous, 0, int((now - start) / BEAT))
            if frame >= FRAMES:
                c.delete(item)
                continue
            if frame != previous:
                c.itemconfigure(item, image=self.picture(x, y, frame))
            c.coords(item, (x - cx)*self.scale, (y - cy)*self.scale)
            keep.append((start, x, y, item, frame))
        self.live = keep
        if keep:
            c.tag_raise("puddle", a.den_light_item)
