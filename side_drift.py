"""The warning boards lead east from Shalehorn's forecourt to the Old Workings."""
import tkinter as tk
import time

from dialogue import DialogueLine

TILE = 16
# Three tiles across. The bend keeps the firelight out of the main gallery.
DRIFT_PATH = ((52, 14), (57, 14), (57, 4), (74, 4))
DRIFT_ROOM = (73, 2, 81, 6)
STAIRWELL = (77, 3)
STAIRWELL_TILES = frozenset((STAIRWELL[0] + dx, STAIRWELL[1] + dy) for dx in (0, 1) for dy in (0, 1))
WARNINGS = {
    "drift_mouth": ((53, 13), "danger", "DANGER   OLD WORKINGS. Fire below. For the blue seam, turn back to the rails."),
    "drift_bend": ((58, 9), "danger-bend", "Two pulls for all safe. Three for help. If the rope burns through, run."),
    "drift_fire": ((64, 3), "danger-fire", "EMBER WYVERN. The last word is scorched into the board."),
    "drift_rope": ((70, 3), "danger-rope", "Four tally marks in fresh chalk. Underneath, in a shaky hand, 'All four still answering.'"),
}


def in_drift(tile):
    x, y = tile
    return 53 <= x <= 58 and 3 <= y <= 15 or 59 <= x < DRIFT_ROOM[2] and 2 <= y < DRIFT_ROOM[3]


class SideDrift:
    def __init__(self, app, assets, scale):
        self.app, self.scale = app, scale
        self.image = tk.PhotoImage(
            master=app.root, file=str(assets / "mine-polish" / "drift-stairwell.png")
        ).zoom(scale)
        self.item = app.canvas.create_image(0, 0, image=self.image, anchor="nw", tags=("drift_stairwell",))
        app.canvas.tag_lower(self.item, "player")
        self.line = [tk.PhotoImage(master=app.root, file=str(assets / "mine" / f"signal-rope-{n}.png")).zoom(scale)
                     for n in range(4)]
        self.rope = app.canvas.create_image(0, 0, image=self.line[0], anchor="nw", state="hidden")
        app.canvas.tag_raise(self.rope, self.item)
        self.signal_at = None

    def signal(self):
        self.signal_at = time.monotonic()

    def animate(self, now):
        if self.signal_at is None:
            return
        elapsed = now - self.signal_at
        pull = max(0., *(1 - abs(elapsed - beat) / .17 for beat in (.23, .65, 1.45, 1.87)))
        self.app.canvas.itemconfigure(self.rope, image=self.line[round(3*pull)])
        if elapsed > 2.1:
            self.signal_at = None

    def _here(self):
        a = self.app
        return not (a.outdoors or a.in_chamber or a._in_den() or a.lower_workings.here())

    def is_stairwell(self, tile):
        return self._here() and tile in STAIRWELL_TILES

    def blocked(self, tile):
        return tile in STAIRWELL_TILES

    def render(self, camera):
        cx, cy = camera
        canvas = self.app.canvas
        canvas.coords(self.item, (STAIRWELL[0] * TILE - cx) * self.scale, (STAIRWELL[1] * TILE - cy) * self.scale)
        canvas.itemconfigure(self.item, state="normal" if self._here() else "hidden")
        canvas.coords(self.rope, (STAIRWELL[0]*TILE - 4 - cx)*self.scale, (STAIRWELL[1]*TILE + 1 - cy)*self.scale)
        canvas.itemconfigure(self.rope, state="normal" if self._here() else "hidden")

    def interact(self):
        a = self.app
        if not self.is_stairwell(a._facing_tile()):
            return False
        lines = [DialogueLine("Retri", "Stairs, cut down through the drift floor. Someone's lantern is burning far below.",
                              thought=True)]
        if a.cave_story.get("trail_search"):
            lines.append(DialogueLine("Retri", "Larvel said his crew was down this side drift.", thought=True))
        a.dialogue.show(lines)
        return True
