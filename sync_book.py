"""The Sync book: every stone there is, and what each of them makes of people.

A stone nobody has found yet is a dark shape and a pair of question marks, with whatever people say about where
it lies. One that has been found opens on its three classes, each on its own panel (class_page.py). Nothing is
chosen here: a class is only ever taken at its stone (astral_scene.py). Granina's red is in it too, and has
nothing to offer anybody.
"""
import tkinter as tk

import class_page
from classes import BLUE_STONE, NOKTAKORO, SENBRANKA, STONE_NAMES, STONE_PATHS, current_job

GRANINA = "granina"
# In the order anybody is likely to come to them. {stone: (its name, what it is, where they say it lies)}
STONES = {
    BLUE_STONE: (STONE_NAMES[BLUE_STONE], "The blue stone", "Something blue, deep in the Sunrest excavation."),
    NOKTAKORO: (STONE_NAMES[NOKTAKORO], "The black stone", "Somewhere without light, below the old mine. Follow the silk."),
    SENBRANKA: (STONE_NAMES[SENBRANKA], "The white stone", "They say a white one lies under a town with a mill."),
    GRANINA: ("Granina", "The red stone", "People change the subject when you ask about this one."),
}
RED_CLUE = ("Vetch said his gang hauled a red stone upriver.",
            "The chips in their whips made the toads obey.",
            "", "What did they take up there?")
RED = ("Granina is the mountain itself.",
       "The Dregs carried its echo upriver in glass.", "",
       "A Call Stone binds no one to a class.", "It calls, and something answers.")
CARD_X, CARD_W, CARD_TOP, CARD_H, CARD_STEP = 34, 176, 64, 97, 105
CARD_ART_Y, CARD_LABEL_Y = 37, 80
TAB_TOP, TAB_BOTTOM = 64, 116
UNKNOWN = "??"


def found_stones(app):
    """The stones this journey has come to so far."""
    story = app.cave_story
    met = {BLUE_STONE: app.astral_sync, NOKTAKORO: story.get("black_stone_attuned"), SENBRANKA: story.get("white_stone_seen"),
           GRANINA: (story.get("waterway") or {}).get("boss")}
    return {stone for stone in STONES if met[stone]}


def tab_box(index, tabs=3, left=class_page.LEFT, right=class_page.RIGHT, gap=8):
    wide = (right - left - gap * (tabs - 1)) / tabs
    x = left + index * (wide + gap)
    return round(x), TAB_TOP, round(x + wide), TAB_BOTTOM


def draw_tab(canvas, font, tag, box, words, chosen, icon=None, bound=False, size=17):
    """One class across the top."""
    x0, y0, x1, y1 = box
    canvas.create_rectangle(x0, y0, x1, y1, fill="#24386f" if chosen else "#101b43",
                            outline="#ffe37e" if chosen else "#63749b", width=2, tags=tag)
    if icon is not None:
        canvas.create_image(x0 + 26, (y0 + y1) // 2, image=icon, tags=tag)
    canvas.create_text(x0 + 50 if icon is not None else (x0 + x1) // 2, (y0 + y1) // 2, text=words,
                       anchor="w" if icon is not None else "center", fill="#ffe37e" if chosen else "#f2f4fb",
                       font=font(size), tags=tag)
    if bound:
        canvas.create_text(x1 - 8, y1 - 5, text="BOUND", anchor="se", fill=class_page.GREEN, font=font(11), tags=tag)


def draw_heading(canvas, font, tag, title, member):
    canvas.create_text(36, 40, text=title, anchor="w", fill="#f4d98a", font=font(26, True), tags=tag)
    canvas.create_text(928, 40, text=f"L1  ·  {member['name'].upper()}  ·  {(current_job(member) or 'Unbound').upper()}  ·  R1",
                       anchor="e", fill="#dff4ff", font=font(18, True), tags=tag)


def stone_art(folder, master, stone, variant):
    """The book and the binding scene share the same four sets of relic art."""
    name = STONES[stone][0].lower()
    return tk.PhotoImage(master=master, file=str(folder / f"{name}-{variant}.png"))


class SyncBook:
    TAG = "astral"

    def __init__(self, scene, assets):
        """scene: the AstralScene, for its sky and its pictures."""
        self.scene, self.canvas, self.font = scene, scene.canvas, scene.font
        folder = assets / "astral"
        self.card_pictures = {s: stone_art(folder, self.canvas, s, "card") for s in STONES}
        self.card_shapes = {s: stone_art(folder, self.canvas, s, "card-shape") for s in STONES}
        self.shapes = {s: stone_art(folder, self.canvas, s, "shape").zoom(2) for s in STONES}
        self.pictures = {s: frames[1] for s, frames in scene.stone_frames.items()}
        self.pictures[GRANINA] = stone_art(folder, self.canvas, GRANINA, 1).zoom(2)
        self.active = False

    def start(self, party, found, now, *, red_named=False):
        self.party, self.found = party, set(found)
        self.red_named = red_named
        self.member_index = 0
        self.held, self.repeat_at = None, 0.0
        self.active = True
        self.scene.stone = BLUE_STONE
        self._open_on_member()
        self.draw()

    def close(self):
        self.canvas.delete(self.TAG)
        self.active = False

    @property
    def member(self):
        return self.party[self.member_index]

    @property
    def stone(self):
        return tuple(STONES)[self.stone_index]

    @property
    def paths(self):
        return STONE_PATHS.get(self.stone, ()) if self.stone in self.found else ()

    def _open_on_member(self):
        """On whatever class this person has, or the first stone."""
        job = current_job(self.member)
        self.stone_index, self.path_index = next(
            ((i, STONE_PATHS[stone].index(job)) for i, stone in enumerate(STONES)
             if stone in self.found and job in STONE_PATHS.get(stone, ())), (0, 0))

    # --- the page --------------------------------------------------------------------------------------------
    def draw(self):
        c, tag, font = self.canvas, self.TAG, self.font
        c.delete(tag)
        self.scene._background()
        draw_heading(c, font, tag, "ASTRAL SYNC", self.member)
        for i, stone in enumerate(STONES):
            self._card(i, stone)
        if self.paths:
            for i, job in enumerate(self.paths):
                draw_tab(c, font, tag, tab_box(i), job.upper(), i == self.path_index, self.scene.icons[job],
                         current_job(self.member) == job)
            job = self.paths[self.path_index]
            class_page.draw(c, font, tag, job, self.member, self.scene.icons[job])
        else:
            for i in range(3):
                draw_tab(c, font, tag, tab_box(i), UNKNOWN, False)
            self._blank()
        c.create_text(480, 491, text="A class is chosen at its stone, and holds.", fill="#ffe39a", font=font(15), tags=tag)
        c.create_text(480, 509, text="UP / DOWN: STONE   ·   LEFT / RIGHT: CLASS   ·   L1 / R1: PARTY MEMBER   ·   ESC / CIRCLE: BACK",
                      fill="#9adbe8", font=font(13), tags=tag)
        c.tag_raise(tag)

    def _card(self, index, stone):
        c, tag, font = self.canvas, self.TAG, self.font
        name, what, _ = STONES[stone]
        if stone == GRANINA and not self.red_named:
            name = "Red stone"
        known, chosen = stone in self.found, index == self.stone_index
        y = CARD_TOP + index * CARD_STEP
        c.create_rectangle(CARD_X, y, CARD_X + CARD_W, y + CARD_H, fill="#1b2a5a" if chosen else "#0f1838",
                           outline="#ffe37e" if chosen else "#63749b", width=3 if chosen else 2, tags=tag)
        x = CARD_X + CARD_W // 2
        c.create_image(x, y + CARD_ART_Y, image=(self.card_pictures if known else self.card_shapes)[stone], tags=tag)
        if not known:
            c.create_text(x, y + CARD_ART_Y, text=UNKNOWN, fill="#afbeeb", font=font(30, True), tags=tag)
        c.create_text(x, y + CARD_LABEL_Y, text=name.upper() if known else "NOT YET FOUND",
                      fill="#ffe37e" if chosen else "#f2f4fb" if known else "#7d8db8", font=font(15), tags=tag)

    def _blank(self):
        """A stone with no classes to show: one still out there, or the red one."""
        c, tag, font = self.canvas, self.TAG, self.font
        name, what, rumour = STONES[self.stone]
        class_page.panel(c, tag)
        middle = (class_page.LEFT + class_page.RIGHT) // 2
        known = self.stone in self.found
        c.create_image(middle, 220, image=(self.pictures if known else self.shapes)[self.stone], tags=tag)
        if not known:
            c.create_text(middle, 220, text=UNKNOWN, fill="#afbeeb", font=font(44, True), tags=tag)
        c.create_text(middle, 306, text=what.upper() if known else "YOU HAVEN'T FOUND THIS ONE YET", fill="#f4d98a",
                      font=font(19, True), tags=tag)
        lines = (RED if self.red_named else RED_CLUE) if known else (rumour,)
        for i, line in enumerate(lines):
            c.create_text(middle, 344 + 25 * i, text=line, fill="#c3dded", font=font(16), tags=tag)

    # --- finding your way about it -----------------------------------------------------------------------------
    def update(self, now):
        if self.active:
            self.scene.twinkle(now)

    def navigate(self, direction, now):
        if direction is None:
            self.held = None
            return
        if direction != self.held:
            self.held, self.repeat_at = direction, now
        if now < self.repeat_at:
            return
        self.repeat_at = now + .22
        step = -1 if direction in ("up", "left") else 1
        if direction in ("up", "down"):
            self.stone_index, self.path_index = (self.stone_index + step) % len(STONES), 0
        elif self.paths:
            self.path_index = (self.path_index + step) % len(self.paths)
        self.draw()

    def change_member(self, step):
        """The same page, for somebody else."""
        if len(self.party) > 1:
            self.member_index = (self.member_index + step) % len(self.party)
            self.draw()

    def confirm(self):
        """There is nothing to choose here."""

    def back(self):
        self.close()
        return "close"

    def click(self, x, y):
        for i in range(len(STONES)):
            top = CARD_TOP + i * CARD_STEP
            if CARD_X <= x <= CARD_X + CARD_W and top <= y <= top + CARD_H:
                self.stone_index, self.path_index = i, 0
                self.draw()
        for i in range(len(self.paths)):
            x0, y0, x1, y1 = tab_box(i)
            if x0 <= x <= x1 and y0 <= y <= y1:
                self.path_index = i
                self.draw()
