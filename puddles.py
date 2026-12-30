"""Field footfalls, including splashes and broken rings on the native map pixel grid."""
from collections import OrderedDict
from math import cos, sin, tau
import tkinter as tk
from pathlib import Path
from random import Random
from foot_tracks import Contacts, draw_scuffs, walking_surface
import headwaters_map

HEADWATERS_MASK = Path(__file__).resolve().parent / "assets" / "headwaters" / "puddles.png"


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
        self.hw_mask = None
        self.pictures = OrderedDict()
        self.live = []
        self.last = None
        self.contacts = Contacts()
        self.scuffs = []
        self.steps = 0
        self.scuff_area = None
        self.drips = Contacts()
        self.next_drip = None
        self.weather = Random()

    def wet_in(self, mask_img, origin, x, y):
        u, v = x - origin[0], y - origin[1]
        return 0 <= u < mask_img.width() and 0 <= v < mask_img.height() and not mask_img.transparency_get(u, v)

    def wet(self, x, y):
        if self.mask is None:
            self.mask = tk.PhotoImage(master=self.app.root, file=str(self.path))
            self.width, self.height = self.mask.width(), self.mask.height()
        return self.wet_in(self.mask, self.origin, x, y)

    def _hw_wet(self, x, y):
        if self.hw_mask is None:
            if not HEADWATERS_MASK.is_file():
                return False
            self.hw_mask = tk.PhotoImage(master=self.app.root, file=str(HEADWATERS_MASK))
        return self.wet_in(self.hw_mask, (0, 0), x, y)

    def _headwaters_here(self):
        return bool(self.app.in_town and self.app.windehus.headwaters.inside)

    def _wet_spot(self, px, py, tx, ty):
        if self.app.lower_workings.here():
            return self.wet(px, py), True
        if self._headwaters_here() and self._hw_wet(px, py):
            return True, True
        return False, False

    def plant(self, step, now):
        if self.last is step:
            return
        self.last = step
        if self.app.riding.mounted():
            return
        self.steps += 1
        sound = None
        # The walk cycle plants a foot halfway through each stride. Use world
        # coordinates even on a frame that skipped straight to the end.
        seen = set()
        for (x, y), (tx, ty, _) in zip(step.start, self.app.party_trail.positions):
            dx, dy = tx - x, ty - y
            if abs(dx) + abs(dy) != 16:
                continue
            side = 1 if step.first_beat else -1
            px, py = round(x + dx/2 - side*dy/8), round(y + dy/2 + side*dx/8 + 7)
            if (px, py) in seen:
                continue
            seen.add((px, py))
            wet_here, clipped = self._wet_spot(px, py, tx, ty)
            if not wet_here:
                kind = walking_surface(self.app, tx, ty)
                if self._headwaters_here() and (tx // 16, ty // 16) in headwaters_map.STONES and kind == 'damp':
                    kind = 'pebble'
                sound = sound or kind
                if kind in ('leaves', 'ash') or kind == 'cave' and len(seen) == 1 and self.steps % 3 == 0:
                    self.scuff_area = self.app.cave
                    self.scuffs.append((px, py, now, kind, self.steps + len(seen), dx//16, dy//16))
                continue
            sound = 'water'
            item = self.app.canvas.create_image(0, 0, tags="puddle")
            self.live.append((now, px, py, item, -1))
        if sound:
            self.contacts.play(self.app, sound, now, .29 if sound == 'water' else .17)

    def ambience(self, now):
        a = self.app
        if not a.in_town or not (a.windehus.deep.inside or a.windehus.below.inside):
            self.next_drip = None
            return
        if a.screen != "game" or a.dialogue.active or a.game_menu.active:
            self.next_drip = None
        elif self.next_drip is None:
            self.next_drip = now + self.weather.uniform(1.8, 4.2)
        elif now >= self.next_drip:
            self.next_drip = now + self.weather.uniform(4., 9.)
            self.drips.play(a, 'drip', now, .21)

    def picture(self, x, y, frame, headwaters=False):
        key = x, y, frame, headwaters
        if key not in self.pictures:
            # Limit both the original frames and the canvas's scaled copies.
            if len(self.pictures) >= 128:
                _, old = self.pictures.popitem(last=False)
                self.app.canvas.forget_image(old)
            pic = tk.PhotoImage(master=self.app.root, width=2*RADIUS+1, height=15)
            inside = self._hw_wet if headwaters else self.wet
            for dx, dy, color, surface in spray(frame):
                if not surface or inside(x + dx, y + dy):
                    pic.put(color, (RADIUS + dx, 7 + dy))
            self.pictures[key] = pic.zoom(self.scale)
        self.pictures.move_to_end(key)
        return self.pictures[key]

    def draw(self, now):
        self.ambience(now)
        if self.scuffs:
            if self.scuff_area is not self.app.cave:
                self.scuffs.clear()
            draw_scuffs(self.app, self.scuffs, self.app.world_camera, now, self.scale, "boot_scuff")
        if not self.live:
            return
        a, c = self.app, self.app.canvas
        in_workings = a.lower_workings.here()
        in_headwaters = self._headwaters_here()
        if not (in_workings or in_headwaters):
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
                c.itemconfigure(item, image=self.picture(x, y, frame, headwaters=not in_workings))
            c.coords(item, (x - cx)*self.scale, (y - cy)*self.scale)
            keep.append((start, x, y, item, frame))
        self.live = keep
        if keep:
            if in_workings:
                c.tag_raise("puddle", a.den_light_item)
            else:
                c.tag_lower("puddle", a.player_item)
