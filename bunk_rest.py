"""A short musical interlude. Story and healing commit together at wake-up."""
from math import sin, pi
from time import monotonic
import tkinter as tk

from stats import restore_party


class BunkRest:
    TAG = "bunk_rest"
    DURATION = 12.4  # 180 ms transition, then the full 12.2 s cue
    SHUTTER = .42
    RESTED = ("", "The party wakes refreshed. HP and MP restored. Ailments cleared.")

    def __init__(self, waterway, bed):
        self.room = waterway
        self.app = a = waterway.app
        self.canvas = a.canvas
        self.bed = bed
        self.sleepers = []
        self.shown = False
        a.keys.clear()
        a.held_direction = None
        a._bookmark_area_music()
        a._play_music(waterway.lullaby, loops=0, fade_ms=60, out_ms=180, restart=True)
        self.started = monotonic()
        a.screen = "bunk_rest"
        self.update(self.started)

    def picture(self, key, source, x, y, w, h):
        cache = ("rest", key, x, y, w, h)
        if cache in self.room.art:
            return self.room.art[cache]
        image = tk.PhotoImage(master=self.canvas, width=w, height=h)
        image.tk.call(image, "copy", source, "-from", x, y, x+w, y+h)
        self.room.art[cache] = image.zoom(6)
        return self.room.art[cache]

    def scene(self):
        c = self.canvas
        bg = self.room.picture("bunks-night")
        c.create_image(0, 0, image=self.picture("room", bg, 0, 0, 160, 90),
                       anchor="nw", tags=self.TAG)
        for index, person in enumerate(self.app.party):
            name = person["name"].lower()
            if name not in ("retri", "temur"):
                continue
            x = 44 + 36*((self.bed+index) % 3)
            source = self.room.picture("bunks-"+name)
            heads = [self.picture(name, source, col, 0, 16, 13) for col in (0, 16)]
            fold = self.picture("fold", bg, x-9, 46, 18, 5)
            self.sleepers.append((x, heads, fold))
        self.shown = True

    def update(self, now):
        c = self.canvas
        t = max(0, now-self.started)
        if t >= self.DURATION:
            self.finish()
            return
        c.delete("bunk_motion")
        tags = (self.TAG, "bunk_motion")

        def rect(x, y, w, h, color):
            c.create_rectangle(x*6, y*6, (x+w)*6, (y+h)*6, fill=color, outline="", tags=tags)

        if t >= self.SHUTTER and not self.shown:
            self.scene()
        if self.shown and t >= self.DURATION-self.SHUTTER:
            c.delete(self.TAG)
            self.sleepers.clear()
        elif self.shown:
            for i, x in enumerate((44, 116)):
                flame = (0, 1, 0, 2, 1)[(int(t*7)+i)%5]
                rect(x-1, 19-flame, 3, 4+flame, "#fff5a8")
                rect(x, 20, 1, 3, "#ffffff")
            for i in range(9):
                x = (0, 67, 139)[i//3] + (i*5+int(t*6))%16
                rect(x, 22+(i%3)*2, 3, 1, "#437188")
            for i, (x, heads, fold) in enumerate(self.sleepers):
                asleep = 1.1+i*.35 < t < 10.45+i*.24
                lift = int(asleep and sin(pi*(t+i*.6)) > .1)
                c.create_image((x-8)*6, (35-lift)*6, image=heads[asleep], anchor="nw", tags=tags)
                c.create_image((x-9)*6, (46-lift)*6, image=fold, anchor="nw", tags=tags)
                if asleep:
                    # A tiny drifting, pixel-drawn Z over the pillow.
                    age = (t-1.1-i*.35)%2
                    if age < 1.7:
                        left, top = x+7+round(3*sin(age*2)), 32-int(age*8)
                        for j, row in enumerate(("11111", "00010", "00100", "01000", "11111")):
                            for k, bit in enumerate(row):
                                if bit == "1":
                                    rect(left+k, top+j, 1, 1, "#d8ecff" if age<1.3 else "#7793ae")
                if 9.1 < t < 11.5:
                    for n in range(8):
                        age = (t-9.1-n*.19)
                        if 0 < age < .84:
                            u, v = x+(n*7)%23-11, 58-round(age*33)
                            rect(u-1, v, 3, 1, "#ffe697")
                            rect(u, v-1, 1, 3, "#fffbd9")
        # Close over the field, open on the beds and reverse at the last chord.
        edge = min(t, self.DURATION-t)
        depth = round(45*max(0, 1-abs(edge-self.SHUTTER)/self.SHUTTER))
        if depth:
            for y in (0, 90-depth):
                rect(0, y, 160, depth, "#080913")

    def finish(self):
        a = self.app
        if a.screen != "bunk_rest":
            return
        self.canvas.delete(self.TAG)
        a.screen = "game"
        a.bunk_rest = None
        self.wake()
        a._resume_area_music()
        a._update_world()
        self.room.say(self.RESTED)

    def wake(self):
        a = self.app
        restore_party(a.party, clear_ailments=True)
        a.hp = a.party[0]["hp"]


class InnRest(BunkRest):
    """A night in one of the inn's beds: the shutters close, and open again on the morning."""
    DURATION = 3.0
    SHUTTER = .9

    def __init__(self, town):
        self.town = town
        self.app = a = town.app
        self.canvas = a.canvas
        a.keys.clear()
        a.held_direction = None
        a.canvas.itemconfigure(a.interaction_hint, state="hidden")
        self.started = monotonic()
        a.screen = "bunk_rest"
        self.update(self.started)

    def update(self, now):
        t = max(0, now - self.started)
        if t >= self.DURATION:
            self.finish()
            return
        self.canvas.delete(self.TAG)
        depth = round(45 * min(1, t / self.SHUTTER, (self.DURATION - t) / self.SHUTTER))
        for y in (0, 90 - depth):
            self.canvas.create_rectangle(0, y * 6, 960, (y + depth) * 6, fill="#080913", outline="", tags=self.TAG)

    def finish(self):
        a = self.app
        if a.screen != "bunk_rest":
            return
        self.canvas.delete(self.TAG)
        a.screen = "game"
        a.bunk_rest = None
        self.wake()
        a._update_world()
        self.town._say(self.RESTED)

