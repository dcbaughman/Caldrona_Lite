"""Five-pose weapon tracks. Each item sheet is shared by all costumes."""
import json
import tkinter as tk

from sword_layers import pose_sheet


class EquipmentLayers:
    def __init__(self, canvas, folder):
        self.canvas = canvas
        self.folder = folder
        self.tracks = json.loads((folder / "tracks.json").read_text())
        self.sheets = {}
        self.frames = {}

    def sheet(self, key):
        if key not in self.sheets:
            self.sheets[key] = tk.PhotoImage(master=self.canvas, file=str(self.folder / (key + ".png")))
        return self.sheets[key]

    def frame(self, name, job, style, column, weapon):
        track = self.tracks[style]
        row = track["items"].get(weapon, 0)
        key = name, job, style, column, row
        if key not in self.frames:
            if len(self.frames) >= 128:
                self.frames.pop(next(iter(self.frames)))
            body = self.sheet(pose_sheet(name, job))
            gear = self.sheet(style)
            out = tk.PhotoImage(master=self.canvas, width=80, height=40)
            x = column * 80
            # Positions were baked from the same lead and rear grip as the pose.
            for image, y in ((body, track["body"]), (gear, row), (body, track["body"] + 1)):
                out.tk.call(out, "copy", image, "-from", x, y*40, x+80, y*40+40,
                            "-compositingrule", "overlay")
            self.frames[key] = out.zoom(2)
        return self.frames[key]
