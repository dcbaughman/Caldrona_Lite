"""The courier line, on its painted board: pick a lamp that is lit, and ride to it.

The same board hangs on The Roost's wall, where it is only for looking at. The lamps on it are the posts (roost.POSTS).
A dark one can't be ridden to. Once they have picked, their little birds run there along the line, and they are there.
prepare_mounts.py paints it.
"""
from collections import deque
from math import hypot
import time
import tkinter as tk

SCALE = 3
TAG = "line_board"
# Where each lamp is on the board, in its own px, and the crossroads the line runs through on the way.
SPOTS = {"last": (38, 92), "bridge": (74, 70), "first": (104, 102), "windehus": (142, 60), "chapel": (156, 116), "sunrest": (184, 98),
         "landing": (226, 108), "stones": (268, 92), "gate": (134, 104)}
LINE = (("last", "bridge"), ("bridge", "first"), ("first", "gate"), ("gate", "windehus"), ("gate", "chapel"), ("chapel", "sunrest"),
        ("sunrest", "landing"), ("landing", "stones"))
# Where a lamp's name goes, in screen px from the lamp: clear of the line, the towers and the river.
NAMES = {"bridge": (-13, 49, "center"), "windehus": (-28, 0, "e"), "sunrest": (36, 32, "center"), "landing": (0, -32, "center"),
         "stones": (12, 40, "center")}
UNDER = (0, 32, "center")
ORDER = ("last", "bridge", "first", "windehus", "chapel", "sunrest", "landing", "stones")          # west to east
PX_A_SECOND, LEAST, MOST = 105.0, .9, 2.2      # how fast the little bird goes, and how long she may take over it
SETTLE = .3                                    # a moment on the board before they set off, and after they get there
BEHIND = 13                                    # px on the board from one of them to the next
CREAM, GOLD, DIM = "#f3ead2", "#f7d58c", "#7f9a8e"


def way(start, goal):
    """The posts and crossroads from one to the other, along the line."""
    before, todo = {start: None}, deque([start])
    while todo:
        here = todo.popleft()
        if here == goal:
            path = [here]
            while before[path[-1]] is not None:
                path.append(before[path[-1]])
            return path[::-1]
        for a, b in LINE:
            for one, other in ((a, b), (b, a)):
                if one == here and other not in before:
                    before[other] = here
                    todo.append(other)
    raise ValueError(goal)


class LineBoard:
    def __init__(self, roost, folder):
        self.roost, self.app, self.folder = roost, roost.app, folder
        self.art = {}
        self.here = None                # the post they are at while the board is up
        self.looking = False            # only to look at
        self.choice = 0
        self.ride = None                # [corners in px, when they set off, seconds, everybody's coat, what comes then]
        self.held, self.repeat_at = None, 0.0

    @property
    def active(self):
        return self.here is not None

    def _photo(self, name):
        if name not in self.art:
            self.art[name] = tk.PhotoImage(master=self.app.root, file=str(self.folder / f"{name}.png")).zoom(SCALE)
        return self.art[name]

    # --- picking --------------------------------------------------------------------------------------------------------
    def rows(self):
        """Where they could ride to from here."""
        return [key for key in ORDER if self.roost.lit(key) and key != self.here]

    def open(self, here, looking=False):
        a = self.app
        self.here, self.looking, self.held = here, looking, "waiting"
        a.screen = "level_choice"
        a.keys.clear()
        a.held_direction = None
        a.canvas.itemconfigure(a.interaction_hint, state="hidden")
        rows = self.rows()
        self.choice = min(range(len(rows)), key=lambda i: abs(SPOTS[rows[i]][0] - SPOTS[here][0])) if rows else 0
        self._draw()

    def navigate(self, direction, now):
        rows = self.rows()
        if direction is None or not rows or self.looking:
            self.held = None
            return
        if self.held == "waiting" or direction == self.held and now < self.repeat_at:
            return
        self.held, self.repeat_at = direction, now + .22
        self.select((self.choice + (1 if direction in ("right", "down") else -1)) % len(rows))

    def select(self, choice):
        self.choice = choice
        self._draw()

    def pick_at(self, x, y):
        if self.looking or not self.rows():
            return self.choice
        spots = [(hypot(SPOTS[key][0] * SCALE - x, SPOTS[key][1] * SCALE - y), i) for i, key in enumerate(self.rows())]
        near, i = min(spots)
        return i if near < 48 else None

    def decline(self):
        self.close()

    def close(self):
        a = self.app
        a.canvas.delete(TAG)
        self.here = None
        a.screen = "game"
        a.next_step_at = time.monotonic() + .15

    def choose(self):
        rows = self.rows()
        if self.looking or not rows:
            self.close()
            return
        story = self.roost.story
        goal = rows[self.choice]

        def there():
            story["mounted"] = True
            self.roost.go_to(goal)

        self.run(self.here, goal, [self.app.riding.coat(person) for person in self.app._field_party()], there)

    # --- riding ----------------------------------------------------------------------------------------------------------
    def run(self, here, goal, coats, then):
        """Send the little birds along the line, and then whatever comes at the other end."""
        a = self.app
        corners = [SPOTS[stop] for stop in way(here, goal)]
        long = sum(hypot(bx - ax, by - ay) for (ax, ay), (bx, by) in zip(corners, corners[1:]))
        self.here, self.goal, self.looking = here, goal, False
        self.ride = [corners, time.monotonic(), max(LEAST, min(MOST, long / PX_A_SECOND)), coats, then]
        a.screen = "level_scene"
        a.keys.clear()
        a.held_direction = None
        a.canvas.itemconfigure(a.interaction_hint, state="hidden")
        a._play_sfx(a.riding.whistle, volume=.4)
        self._draw()

    def hurry_scene(self):
        if self.ride:
            self.ride[1] = float("-inf")

    def update_scene(self, now):
        if not self.ride:
            return
        corners, began, seconds, _, then = self.ride
        if now - began >= seconds + 2 * SETTLE:
            self.ride = None
            self.close()
            then()
            return
        self._draw_them(now)

    def _draw_them(self, now):
        """All of them, one after another, each stopping a little short of the one before."""
        corners, began, seconds, coats, _ = self.ride
        c = self.app.canvas
        t = min(1.0, max(0.0, (now - began - SETTLE) / seconds))
        steps = [hypot(bx - ax, by - ay) for (ax, ay), (bx, by) in zip(corners, corners[1:])]
        lead = t * t * (3 - 2 * t) * sum(steps)
        c.delete(TAG + "_bird")
        for k, coat in reversed(list(enumerate(coats))):
            gone = max(0.0, lead - k * BEHIND)
            if k and not gone:
                continue                                    # she hasn't set off
            for (ax, ay), (bx, by), long in zip(corners, corners[1:], steps):
                if gone <= long:
                    break
                gone -= long
            share = min(1.0, gone / long) if steps else 0
            x, y = (ax + (bx - ax) * share, ay + (by - ay) * share) if steps else corners[0]
            beat = (int(now / .11) + k) % 2 if 0 < t < 1 else 0
            c.create_image(round(x) * SCALE, (round(y) - 3 - beat) * SCALE, image=self._photo(f"token-{coat}-{'left' if bx < ax else 'right'}-{beat}"),
                           anchor="s", tags=(TAG, TAG + "_bird"))

    # --- the board ---------------------------------------------------------------------------------------------------------
    def _draw(self):
        a, c = self.app, self.app.canvas
        c.delete(TAG)
        c.create_image(0, 0, image=self._photo("board"), anchor="nw", tags=TAG)
        font = a.dialogue.font
        c.create_text(480, 62, text="THE COURIER LINE", fill=GOLD, font=font(26, True), tags=TAG)
        rows = self.rows()
        goal = self.goal if self.ride else rows[self.choice] if rows and not self.looking else None
        titles = self.roost.titles()
        for key in ORDER:
            x, y = (v * SCALE for v in SPOTS[key])
            lit = self.roost.lit(key)
            c.create_image(x, y, image=self._photo("lamp-lit" if lit else "lamp-dark"), tags=TAG)
            if key == goal:
                c.create_oval(x - 21, y - 21, x + 21, y + 21, outline=GOLD, width=3, tags=TAG)
            here = key == self.here and not self.looking
            dx, dy, anchor = NAMES.get(key, UNDER)
            tx, ty = x + dx, y + dy
            c.create_text(tx, ty, text=titles[key].upper() if lit else "DARK", fill=GOLD if key == goal else CREAM if lit else DIM,
                          font=font(14 if lit else 12, key == goal), anchor=anchor, tags=TAG)
            if here and not self.ride:
                c.create_text(tx, ty + (17 if dy >= 0 else -17), text="YOU ARE HERE", fill=DIM, font=font(11), anchor=anchor, tags=TAG)
        if self.ride:
            line = f"To {titles[goal]}"
        elif self.looking:
            dark = len(ORDER) - len(state_posts(self.roost))
            line = "Every lamp on the line is lit." if not dark else f"{dark} still dark. Any of them will take a light from the lantern."
        elif goal:
            line = f"Ride to {titles[goal]}?"
        else:
            line = "This is the only lamp lit on the line."
        c.create_text(480, 452, text=line, fill=CREAM, font=font(21), tags=TAG)
        if not self.ride:
            foot = "ENTER / CROSS · CLOSE" if self.looking or not goal else "ARROWS · CHOOSE     ENTER / CROSS · RIDE     ESC / CIRCLE · BACK"
            c.create_text(480, 484, text=foot, fill=DIM, font=font(14), tags=TAG)
        c.tag_raise(TAG)


def state_posts(roost):
    return [key for key in ORDER if roost.lit(key)]
