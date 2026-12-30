"""A small meadow to try living grass in. It is a corner of the Mill Road, with its lamps and two people to walk through it.

    python grass_lab.py

The grass is the game's own (field_grass.py), so what is changed there shows here. Nothing here is saved.

    arrows   walk          W     the wind: a breeze, a gale, nearly still
    TAB      the breeze it took the place of, to compare
    F        how fast it is being drawn                       ESC   leave
"""

from collections import deque
from pathlib import Path
import time
import tkinter as tk
from types import SimpleNamespace

import display_settings
from field_actors import HEIGHT, PHASES, STEP_SECONDS, stand, stand_behind, walk_frame
import mill_road_map as mill
from field_grass import available, road
from living_grass import TILE, Adrift, Layer

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
SCALE, VIEW = 3, (320, 180)
FIELD = 27, 37, 59, 54                                  # the corner of the road we have: tiles, from left, top to right, bottom
START = 43, 48
WAYS = {"Up": (0, -1), "Down": (0, 1), "Left": (-1, 0), "Right": (1, 0)}
WINDS = (("a breeze", 1.0), ("a gale", 1.7), ("nearly still", .3))


def on_the_road(x, y):
    return FIELD[0] <= x < FIELD[2] and FIELD[1] <= y < FIELD[3] and mill.at(x, y) in mill.WALKED


class Walker:
    """The party, one tile behind the other, gliding from tile to tile as they do in the game."""

    def __init__(self, count, start=START, goes=None):
        x, y = start
        self.goes = goes or on_the_road
        self.line = [(x - n, y) for n in range(count)]
        self.was, self.facing = list(self.line), ["down"] * count
        self.since, self.beat, self.moving = 0.0, 0, False

    def step(self, way, now):
        """Off to the next tile, if there is one that way."""
        dx, dy = WAYS[way]
        self.facing[0] = way.lower()
        x, y = self.line[0][0] + dx, self.line[0][1] + dy
        if not self.goes(x, y):
            return False
        self.was = list(self.line)
        self.line = [(x, y), *self.line[:-1]]
        for n in range(1, len(self.line)):
            ax, ay = self.was[n]
            bx, by = self.line[n]
            self.facing[n] = next((w.lower() for w, d in WAYS.items() if d == (bx - ax, by - ay)), self.facing[n])
        self.since, self.moving = now, True
        return True

    def places(self, now):
        """(x, y, way, going across, going down) for each of them, in dots, at the middle of their feet."""
        part = min(1.0, (now - self.since) / STEP_SECONDS) if self.moving else 1.0
        for (ax, ay), (bx, by), way in zip(self.was, self.line, self.facing):
            fast = TILE / STEP_SECONDS if part < 1 else 0
            yield ((ax + (bx - ax) * part + .5) * TILE, (ay + (by - ay) * part + 1) * TILE - 1, way, (bx - ax) * fast, (by - ay) * fast)

    def frame(self, now):
        return walk_frame(self.beat + int((now - self.since) / STEP_SECONDS * PHASES / 2)) if self.moving else 0


class Lab:
    PARTY = "retri", "temur"
    TITLE, NEW, OLD = "Living grass: a test", "living grass", "the old breeze"
    FIELD, START = FIELD, START
    goes = staticmethod(on_the_road)

    def country(self):
        return road()

    @property
    def on_blocks(self):
        """Whether the old breeze is up, over a ground picture of its own, and the living grass away."""
        return self.showing_today and self.today

    def lamps_at(self):
        return [(x, y) for y, row in enumerate(mill.MAP) for x, mark in enumerate(row) if mark == "l"]

    def __init__(self, units=None, clock=time.monotonic):
        from Caldrona_Lite import _register_bundled_fonts
        _register_bundled_fonts()
        self.clock = clock
        self.root = tk.Tk()
        self.root.title(self.TITLE)
        self.root.configure(background="#08090c")
        self.canvas = display_settings.ScaledCanvas(self.root, units or self._window(), background="#09090c", highlightthickness=0, borderwidth=0)
        self.canvas.pack(expand=True)
        c = self.canvas
        self.words = c.create_text(18, 522, anchor="sw", fill="#e1e2d6", font=("VT323", -24), text="Growing the grass...", tags="words")
        self.root.update()

        self.meadow = self.country()
        self.layer = Layer(c, self.meadow, SCALE, VIEW)
        self.adrift = Adrift(self.layer)
        self.people = [self._person(name) for name in self.PARTY]
        self.walker = Walker(len(self.people), self.START, self.goes)
        self.items = [c.create_image(0, 0, image=frames["down"][0], tags="people") for frames in self.people]
        lamp = tk.PhotoImage(master=self.root, file=str(ASSETS / "mill-road" / "lamp.png")).zoom(SCALE)
        self.kept = [lamp]                              # Tk forgets a picture that nobody holds
        self.lamps = [(c.create_image(0, 0, anchor="s", image=c.on_grid(lamp), tags="props"), (x + .5) * TILE, (y + 1) * TILE + 1)
                      for x, y in self.lamps_at()]
        self.today = None                               # the breeze as it was, made when it is first asked for
        self.showing_today = False
        self.wind, self.keys, self.stats = 0, [], False
        self.took, self.frames = deque(maxlen=120), deque(maxlen=120)
        self.root.bind("<KeyPress>", self._press)
        self.root.bind("<KeyRelease>", self._release)
        self.root.bind("<FocusOut>", lambda event: self.keys.clear())
        self.root.focus_force()
        self._say()

    def _window(self):
        """The same screen and size the game opens at."""
        monitors = display_settings.available_monitors(self.root.winfo_screenwidth(), self.root.winfo_screenheight())
        first = next((m for m in monitors if m.primary), monitors[0])
        saved = display_settings.load_display(ROOT / "display_settings.json", display_settings.available_sizes(first.width, first.height), monitors)
        monitor = next((m for m in monitors if m.identifier == saved.monitor_id), first)
        full = saved.mode == "fullscreen"
        width, height = (monitor.width, monitor.height) if full else (saved.width, saved.height)
        display_settings.configure_display_window(self.root, monitor, width, height, fullscreen=full)
        return display_settings.pixel_scale(width, height)

    def _person(self, name):
        sheet = tk.PhotoImage(master=self.root, file=str(ASSETS / "field-cast" / f"{name}.png"))
        frames = {}
        for row, way in enumerate(("down", "left", "right", "up")):
            frames[way] = []
            for col in range(1 + PHASES):
                cell = tk.PhotoImage(master=self.root, width=TILE, height=HEIGHT)
                cell.tk.call(cell, "copy", sheet, "-from", col * TILE, row * HEIGHT, (col + 1) * TILE, (row + 1) * HEIGHT)
                frames[way].append(stand(self.root, cell))
        return frames

    # --- keys ---------------------------------------------------------------------------------------------------------------
    def _press(self, event):
        key = event.keysym
        if key in WAYS:
            if key not in self.keys:
                self.keys.append(key)
        elif key == "Escape":
            self.root.destroy()
            return
        elif key in ("w", "W"):
            self.wind = (self.wind + 1) % len(WINDS)
        elif key == "Tab":
            self._compare()
        elif key in ("f", "F"):
            self.stats = not self.stats
        self._say()

    def _release(self, event):
        if event.keysym in self.keys:
            self.keys.remove(event.keysym)

    def _say(self):
        grass = self.OLD if self.showing_today else self.NEW
        self.canvas.itemconfigure(self.words, text=f"{grass}, {WINDS[self.wind][0]}    ARROWS walk   W wind   TAB compare   F speed   ESC leave")

    def _compare(self):
        from grass_wind import MeadowWind
        c = self.canvas
        self.showing_today = not self.showing_today
        if self.today is None:
            left, top, right, bottom = (n * TILE for n in FIELD)
            ground = tk.PhotoImage(master=self.root, file=str(ASSETS / "mill-road" / "ground.png"))
            part = tk.PhotoImage(master=self.root)
            part.tk.call(part, "copy", ground, "-from", left, top - 32, right, min(bottom + 32, ground.height()), "-zoom", SCALE)
            item = c.create_image(0, 0, anchor="nw", image=c.on_grid(part), tags="world")
            app = SimpleNamespace(root=self.root, canvas=c, in_town=True, outdoors=True,
                                  windehus=SimpleNamespace(road=SimpleNamespace(inside=True, picture=lambda name: ground)))
            self.kept += [part, ground]
            self.today = item, (left, top - 32), MeadowWind(app, SCALE, VIEW)
        c.itemconfigure(self.layer.tag, state="hidden" if self.showing_today else "normal")
        for tag in (self.layer.tag + "_front", self.layer.tag + "_adrift"):
            c.itemconfigure(tag, state="hidden")
        self.adrift.flying = [None] * len(self.adrift.items)
        c.itemconfigure(self.today[0], state="normal" if self.showing_today else "hidden")
        c.itemconfigure("meadow_wind", state="normal" if self.showing_today else "hidden")

    # --- a frame ---------------------------------------------------------------------------------------------------------------
    def camera(self, x, y):
        left, top, right, bottom = (n * TILE for n in self.FIELD)
        return min(max(x - VIEW[0] / 2, left), right - VIEW[0]), min(max(y - TILE / 2 - VIEW[1] / 2, top), bottom - VIEW[1])

    def tick(self):
        now, began = self.clock(), time.perf_counter()
        walk, c, units = self.walker, self.canvas, self.canvas.scale_units
        if walk.moving and now >= walk.since + STEP_SECONDS:
            due = walk.since + STEP_SECONDS
            walk.beat = (walk.beat + PHASES // 2) % PHASES
            walk.moving = False
            x, y = walk.line[0]
            if self.meadow.height(x * TILE + 8, y * TILE + 8) >= self.meadow.tall_from and not self.on_blocks:
                self.adrift.kick((x + .5) * TILE, (y + 1) * TILE - 1, (walk.line[0][0] - walk.was[0][0]) * 118)
            if self.keys:
                walk.step(self.keys[-1], due if now - due < STEP_SECONDS / 2 else now)
        elif not walk.moving and self.keys:
            walk.step(self.keys[-1], now)
        places = list(walk.places(now))
        camera = self.camera(*places[0][:2])
        wind = self.meadow.wind
        wind.strength += (WINDS[self.wind][1] - wind.strength) * .02
        frame = walk.frame(now)
        for item, frames, (x, y, way, _, _) in zip(self.items, self.people, places):
            tk.Canvas.coords(c, item, *(round(n * SCALE * units / 12) - round(k * SCALE * units / 12) for n, k in zip((x, y - 7), camera)))
            c.itemconfigure(item, image=frames[way][frame])
        for item, x, y in self.lamps:
            tk.Canvas.coords(c, item, *(round(n * SCALE * units / 12) - round(k * SCALE * units / 12) for n, k in zip((x, y), camera)))
        if self.on_blocks:
            item, (left, top), breeze = self.today
            tk.Canvas.coords(c, item, *(round(n * SCALE * units / 12) - round(k * SCALE * units / 12) for n, k in zip((left, top), camera)))
            c.tag_lower(item)
            breeze.render(camera)
            breeze.animate(now)
        else:
            self.meadow.walkers = [(x, y, vx, vy) for x, y, _, vx, vy in places]
            self.layer.update(camera, now, time.perf_counter)
            c.tag_lower(self.layer.tag)
        stand_behind(c, self.items, [item for item, _, _ in self.lamps])
        if not self.on_blocks:
            order = sorted(zip(self.items, places), key=lambda p: p[1][1])
            self.layer.wade([(item, x, y) for item, (x, y, *_) in order])
            self.adrift.update(now, camera)
            c.tag_raise(self.layer.tag + "_adrift")
        c.tag_raise(self.words)
        self.took.append(time.perf_counter() - began)
        self.frames.append(began)
        if self.stats and len(self.frames) > 30:
            fps = (len(self.frames) - 1) / (self.frames[-1] - self.frames[0])
            c.itemconfigure(self.words, text=f"{fps:.0f} pictures a second, {sum(self.took) / len(self.took) * 1000:.1f} ms of work in each")

    def run(self):
        def again():
            began = time.perf_counter()
            self.tick()
            self.root.update_idletasks()
            self.root.after(max(1, 16 - int((time.perf_counter() - began) * 1000)), again)
        again()
        self.root.mainloop()


if __name__ == "__main__":
    if not available():
        raise SystemExit("The test meadow draws straight through Windows, so it only runs there for now.")
    Lab().run()
