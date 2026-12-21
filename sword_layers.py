"""Sprite layers sampled on the same clock as the original 27 sword poses."""
import json
import tkinter as tk

SWORDS = ("training_sword", "practice_sword", "iron_shortsword", "miner_blade",
          "shadow_edge", "embersteel_blade", "sunsteel_blade")
RADIUS = 18
SIZE = 2 * RADIUS + 1


def pose_sheet(name, job):
    return name if job == "unbound" else f"{name}-{job}"


class SwordLayers:
    def __init__(self, canvas, folder):
        self.canvas = canvas
        self.folder = folder
        self.track = json.loads((folder / "swing.json").read_text())
        self.bodies = {}
        self.frames = {}
        self.blades = {}

    def load(self, name):
        return tk.PhotoImage(master=self.canvas, file=str(self.folder / (name + ".png")))

    def frame(self, name, job, index, weapon):
        key = name, job, index, weapon
        if key not in self.frames:
            # Keep a few complete swings, even when the lab visits all 98 combinations.
            if len(self.frames) >= 128:
                self.frames.pop(next(iter(self.frames)))
            sheet = pose_sheet(name, job)
            if sheet not in self.bodies:
                self.bodies[sheet] = self.load(sheet)
            self.frames[key] = self.compose(self.bodies[sheet], index, weapon)
        return self.frames[key]

    def compose(self, body, index, weapon):
        if weapon not in self.blades:
            self.blades[weapon] = self.load(weapon)
        x, y, angle = self.track[index]
        out = tk.PhotoImage(master=self.canvas, width=80, height=40)

        def overlay(source, left, top, width, height, dx=0, dy=0):
            # Some transparent margins extend above or below the action cell.
            u, v = max(0, -dx), max(0, -dy)
            out.tk.call(out, "copy", source, "-from", left+u, top+v,
                        left+min(width, 80-dx), top+min(height, 40-dy),
                        "-to", dx+u, dy+v, "-compositingrule", "overlay")

        left, top = index % 8 * 80, index // 8 * 40
        overlay(body, left, top, 80, 40)
        overlay(self.blades[weapon], angle % 8 * SIZE, angle // 8 * SIZE,
                SIZE, SIZE, x-RADIUS, y-RADIUS)
        overlay(body, left, top+160, 80, 40)
        return out.zoom(2)
