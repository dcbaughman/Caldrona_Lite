"""The gate at the west end of the field road, where the Drovers' Road begins.

Two stone pillars at the edge of the trees, with a gate between them that has been chained shut for a hundred years.
Somebody has chiselled the horn off each pillar. The night the pen in Windehus is robbed (roost.py) the Dregs cut the
chain, and leave their tracks and the birds' behind them. Once Nessa has told the party what the road is, they can
follow: through the gate, a step on under the trees, and the step after that is the road (drovers_road.py).

    assets/drovers/gate/pillar.png, leaf-shut.png, leaf-open.png, chain-cut.png, tracks.png     (prepare_drovers_gate.py)
"""
import tkinter as tk

import roost
from woods import WEST_GATE, WEST_INSIDE, WEST_PILLARS

TILE, SCALE = 16, 3
TAG = "drovers_gate"
SHUT = (("", "A gate, chained shut. The chain has rusted into one piece. On both pillars, something has been chiselled off: a curled horn, by what's left."),
        ("Retri", "Where does it go?"),
        ("Temur", "West. There's a mountain that way, and then there isn't anything."))
CUT = (("", "The chain has been cut, and the cut is still bright. Cart ruts go through the gate, and a good many three-toed prints."),
       ("Retri", "Ramoa tracks. Somebody in Windehus is short a few birds."),
       ("Temur", "Nessa. She keeps the pen, down by the south road. We should tell her."))


class DroversGate:
    def __init__(self, app, assets):
        self.app = app
        c, folder = app.canvas, assets / "drovers" / "gate"

        def art(name):
            return c.on_grid(tk.PhotoImage(master=app.root, file=str(folder / f"{name}.png")).zoom(SCALE))

        self.art = {name: art(name) for name in ("pillar", "leaf-shut", "leaf-open", "chain-cut", "tracks")}
        self.items = {name: c.create_image(0, 0, image=self.art[picture], anchor="sw", state="hidden", tags=(TAG,))
                      for name, picture in (("tracks", "tracks"), ("chain", "chain-cut"), ("north", "pillar"), ("leaf", "leaf-shut"), ("south", "pillar"))}

    @property
    def cut(self):
        """Whether the Dregs have been through it."""
        return bool(roost.state(self.app)["stage"]) or self.app.roost.due()

    @property
    def open(self):
        """Whether the party can go through as well."""
        return bool(roost.state(self.app)["stage"])

    def here(self):
        return self.app.outdoors and not self.app.in_town

    def blocks(self, tile):
        return tile in WEST_INSIDE and not self.open

    def hint(self, tile):
        return "INSPECT" if self.blocks(tile) else None

    def interact(self):
        if not self.here() or not self.blocks(self.app._facing_tile()):
            return False
        self.app.roost.say(*(CUT if self.cut else SHUT))
        return True

    def render(self, camera):
        a, c = self.app, self.app.canvas
        if not self.here() or camera[0] > 8 * TILE:
            c.itemconfigure(TAG, state="hidden")
            return
        (gx, gy), (north, south) = WEST_GATE, sorted(WEST_PILLARS, key=lambda tile: tile[1])
        spots = {"tracks": (0, (gy + 1) * TILE), "chain": (gx * TILE + 9, (gy + 1) * TILE - 1),
                 "north": (north[0] * TILE, (north[1] + 1) * TILE), "south": (south[0] * TILE, (south[1] + 1) * TILE),
                 "leaf": (gx * TILE - 15, gy * TILE + 3) if self.cut else (gx * TILE + 5, (gy + 1) * TILE + 2)}
        for name, item in self.items.items():
            x, y = spots[name]
            c.coords(item, (x - camera[0]) * SCALE, (y - camera[1]) * SCALE)
            shown = name in ("north", "south", "leaf") or self.cut and (name != "tracks" or not roost.licensed(a))
            c.itemconfigure(item, state="normal" if shown else "hidden")
            c.tag_lower(item, a.player_item)
        c.itemconfigure(self.items["leaf"], image=self.art["leaf-open" if self.cut else "leaf-shut"])

    def cover_walkers(self):
        """Whoever goes through passes behind the nearer pillar."""
        a = self.app
        if not self.here():
            return
        x, y = max(WEST_PILLARS, key=lambda tile: tile[1])
        for wx, wy, walker in sorted(a.field_walkers, key=lambda w: -w[1]):
            if x * TILE - 24 < wx < (x + 1) * TILE + 24 and y * TILE - 24 < wy < y * TILE:
                a.canvas.tag_lower(walker, self.items["south"])
