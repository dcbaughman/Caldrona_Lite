"""The seams the diggers never got to: good ore in the old mine's walls, for anybody who can dig it.

Larvel can. With him walking with the party, facing one and pressing the button has him step up to it and swing
three times, and out it comes. Anybody else can see it's there and knows better than to try.
prepare_seams.py draws them.

    cave_story: dug_seams, the names of the ones that have been worked out
"""
from math import pi, sin
from pathlib import Path

import tkinter as tk

from brothers import LARVEL, along
from consumables import item_gain_text
from dialogue import DialogueLine
from loot import loot_name

ART = Path(__file__).resolve().parent / "assets" / "mine"
STRIKE = Path(__file__).resolve().parent / "assets" / "audio" / "pick-strike.wav"
TILE = 16
SWING_SECONDS, SWINGS = .42, 3
# name: the wall tile it shows in (the party stands below it), its picture, what is in it, and what Larvel says
SEAMS = {
    "entry": ((12, 2), "silver", (("Silver Ore", 2), ("Shale Chip", 3)), 0,
              "Walked past this every morning for a year. Foreman said it wasn't worth the timber."),
    "long_seam": ((23, 1), "gold", (("Silver Ore", 1),), 120,
                  "There. That's the colour you want. Stand back, it spits."),
    "flooded": ((8, 20), "silver", (("Silver Ore", 2), ("Ether", 2)), 0,
                "Somebody's lunch tin in behind it. Hesk's. He'll want that back. The bottles, he won't."),
    "last_room": ((45, 20), "gold", (("Ember Talisman", 1),), 60,
                  "Warm. Feel that? That's not ore. Something got left in here before there was a mine."),
    "timbers": ((17, 55), "silver", (("Silver Ore", 3),), 80,
                "Props first, then the pick. That's the whole trade. The rest is lifting."),
    "sump": ((25, 70), "gold", (("seamheart", 1), ("Silver Ore", 2)), 0,
             "...I've heard of these. My gran had a song about one. I thought it was just a song."),
}
WITHOUT_HIM = "There's good ore in there, right up against the roof. I'd have the whole wall down on us. You'd want a miner."
WORKED_OUT = "Worked out. He's even swept up."


def valid_progress(dug):
    return isinstance(dug, list) and all(isinstance(name, str) and name in SEAMS for name in dug) and len(set(dug)) == len(dug)


class OreSeams:
    def __init__(self, app, scale):
        self.app, self.scale = app, scale
        self.items, self.images = {}, None
        self.swing = None                   # [the seam, when the swinging started]
        self.struck = 0
        self.choice = 0

    @property
    def dug(self):
        return self.app.cave_story.get("dug_seams") or []

    def at(self, tile):
        return next((name for name, (spot, *_) in SEAMS.items() if spot == tile), None)

    def _here(self):
        a = self.app
        return not a.outdoors and not a._in_den() and not a.in_chamber

    def hint(self, tile):
        name = self.at(tile) if self._here() else None
        return None if name is None or name in self.dug else "DIG" if along(self.app, LARVEL) else "INSPECT"

    def _make(self):
        load = lambda name: tk.PhotoImage(master=self.app.root, file=str(ART / f"seam-{name}.png")).zoom(self.scale)
        self.images = {name: load(name) for name in ("silver", "gold", "dug")}
        for name in SEAMS:
            self.items[name] = self.app.canvas.create_image(0, 0, anchor="s", state="hidden", tags=("ore_seam",))

    def render(self, camera):
        c, s, here = self.app.canvas, self.scale, self._here()
        if self.images is None:
            if not here:
                return
            self._make()
        cx, cy = camera
        for name, item in self.items.items():
            (x, y), kind, *_ = SEAMS[name]
            if here:
                c.coords(item, ((x + .5) * TILE - cx) * s, ((y + 1) * TILE - 1 - cy) * s)
                c.itemconfigure(item, image=self.images["dug" if name in self.dug else kind])
                c.tag_raise(item, "world")
            c.itemconfigure(item, state="normal" if here else "hidden")

    def interact(self):
        a = self.app
        name = self.at(a._facing_tile()) if self._here() else None
        if name is None:
            return False
        if name in self.dug:
            a.dialogue.show([DialogueLine("Retri", WORKED_OUT, thought=True)])
        elif not along(a, LARVEL):
            a.dialogue.show([DialogueLine("Retri", WITHOUT_HIM, thought=True)])
        else:
            x, y = SEAMS[name][0]
            a.stage.walk({LARVEL: ((x, y + 1), "up")}, lambda: self._say(name))
        return True

    def _say(self, name):
        self.app.dialogue.show([DialogueLine(LARVEL, SEAMS[name][4])], on_complete=lambda: self._start(name))

    # --- swinging (Caldrona_Lite's level_scene) --------------------------------------------------------------------
    def _start(self, name):
        self.swing, self.struck = [name, None], 0
        self.app.screen = "level_scene"

    def hurry_scene(self):
        if self.swing is not None:
            self.swing[1] = -1e9

    def update_scene(self, now):
        if self.swing is None:
            return
        a, c, s = self.app, self.app.canvas, self.scale
        name, began = self.swing
        if began is None:
            began = self.swing[1] = now
        gone = (now - began) / SWING_SECONDS
        c.delete("ore_chips")
        if gone >= SWINGS + .35:
            self._out(name)
            return
        blow, part = divmod(gone, 1)
        if part > .5 and self.struck <= blow and blow < SWINGS:
            self.struck = int(blow) + 1
            a._play_sfx(STRIKE, volume=.6)
        a._update_world()
        him = next((item for person, item in zip(a._field_party(), (a.player_item, *a.follower_items))
                    if person["name"] == LARVEL), None)
        if him is not None and blow < SWINGS:                       # back, then into it
            c.move(him, 0, (sin(min(1, part * 2) * pi) * 2 if part < .5 else -sin((part - .5) * 2 * pi) * 5) * s)
        if self.struck:
            (x, y), kind, *_ = SEAMS[name]
            t = gone - (self.struck - .5)
            cx, cy = a.world_camera
            for n in range(7):
                way = (n - 3) * 5 + (self.struck * 7 + n * 5) % 5 - 2
                px = (x + .5) * TILE + way * t
                py = (y + .7) * TILE - (10 + n * 3 % 9) * t + 34 * t * t
                if t < .8:
                    size = 2 if n % 3 else 1
                    colour = (("#e8f2ff", "#9fb4d2", "#5a5590") if kind == "silver" else ("#ffe9a0", "#e8a03c", "#5a5590"))[n % 3]
                    sx, sy = (px - cx) * s, (py - cy) * s
                    c.create_rectangle(sx, sy, sx + size * s, sy + size * s, fill=colour, outline="", tags=("ore_chips",))

    def _out(self, name):
        a = self.app
        self.swing = None
        a.screen = "game"
        a.canvas.delete("ore_chips")
        a.cave_story["dug_seams"] = [*self.dug, name]
        _, _, finds, gold, _ = SEAMS[name]
        lines = []
        for key, count in finds:
            a._receive_loot(key, count)
            lines.append(DialogueLine("", item_gain_text(loot_name(key), count)))
        if gold:
            a.gold += gold
            lines.append(DialogueLine("", f"+{gold} Gold"))
        a._update_world(force=True)
        a.dialogue.show(lines, on_complete=a.stage.release)
