"""A pixel-aligned curtain of light that follows the defeated boss's silhouette."""
from math import sin
import tkinter as tk


class Dissolve:
    def __init__(self, scene, now):
        c = self.canvas = scene.canvas
        self.started = now
        self.tags = scene.TAG, "boss_dust"
        self.source = src = scene.enemy_poses[0]
        w, h = src.width(), src.height()
        cx, cy = scene.enemy_positions[0]
        self.x, self.y = cx - w//2, cy - h//2
        for item in scene.enemy_items:
            c.itemconfigure(item, state="hidden")
        self.rest = tk.PhotoImage(master=c, width=w, height=h)
        c.create_image(self.x, self.y, anchor="nw", image=self.rest, tags=self.tags)
        # Stagger narrow strips so pieces of the silhouette break off at different heights.
        self.strips = [(x, min(x+8, w), ((x//8)*7 % 19)*2 - 18)
                       for x in range(0, w, 8)]
        # Sample opaque pixels only. The spell never outlines the sprite's bounding box.
        step = max(4, int((w*h/440)**.5))
        self.points = []
        for y in range(1, h, step):
            for x in range(1, w, step):
                if not src.transparency_get(x, y):
                    seed = (x*71 + y*103 + x*y*3) % 101
                    self.points.append((x, y, seed))
        self.update(now)

    def update(self, now):
        c, src = self.canvas, self.source
        t = max(0., now - self.started)
        if t >= 1.18:
            c.delete("boss_dust")
            return True
        h = src.height()
        edge = h - 2*int(h*t/1.34)
        spread = min(1, max(0, t*12), max(0, (.67-t)*12))
        self.rest.blank()
        for left, right, shift in self.strips:
            bottom = min(h, edge + 2*round(spread*shift/2))
            if bottom > 0:
                self.rest.tk.call(self.rest, "copy", src, "-from", left, 0, right, bottom, "-to", left, 0)
        c.refresh_image(self.rest)
        c.delete("boss_mote")
        tags = (*self.tags, "boss_mote")
        for x, y, seed in self.points:
            age = (t - .67*(1-y/h) + .04) / (.34 + seed*.002)
            if not 0 <= age < 1:
                continue
            u = self.x + x + 2*round(age*(seed-50)*.23 + 3*sin(seed+age*6))
            v = self.y + y - 2*round(age*(14+seed*.19))
            color = ("#fffbd4", "#ffed76", "#ffca36", "#e49321")[int(4*age)]
            r = 2 if age < .62 else 1
            c.create_rectangle(u-r, v-r, u+r, v+r, outline="", fill=color, tags=tags)
            if seed % 6 == 0 and .1 < age < .68:
                c.create_line(u-5, v, u+5, v, width=2, fill="#fff9ba", tags=tags)
                c.create_line(u, v-7, u, v+7, width=2, fill="#fff9ba", tags=tags)
        return False

