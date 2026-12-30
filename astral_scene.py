"""At a stone: its reveal, and the choice of a class there, one person at a time.

Each of the stone's three classes opens on its whole page (class_page.py), so whoever is choosing sees what it
would make of them first. A binding holds; bindings.py has the rules, and the one way out.
"""
from __future__ import annotations

import random
import tkinter as tk
from pathlib import Path

from bindings import bind
import class_page
from classes import BLUE_STONE, NOKTAKORO, SENBRANKA, STONE_NAMES, STONE_PATHS, EMBLEMS, current_job
from sync_book import draw_heading, draw_tab, stone_art, tab_box

STONE_AT = (122, 178)                   # the stone, and under it the class's stars
STARS_AT = (122, 364)
NOT_TODAY = "Not today"
WAIT = ("Nobody has to choose here, or now. There are other stones.", "",
        "Nothing is lost by waiting. Whatever the class,", "it makes up for every level already gained.")


class AstralScene:
    TAG = "astral"
    REVEAL_SECONDS = 2.8

    def __init__(self, canvas, font, assets: Path):
        self.canvas, self.font = canvas, font
        folder = assets / "astral"
        self.sky = tk.PhotoImage(master=canvas, file=str(folder / "starfield.png"))
        # Smaller pieces avoid large temporary Tk images at fractional fullscreen scales.
        self.sky_tiles = []
        for row in range(3):
            for col in range(3):
                x, y = col * 320, row * 180
                width, height = min(321, 960-x), min(181, 540-y)
                tile = tk.PhotoImage(master=canvas, width=width, height=height)
                tile.tk.call(tile, "copy", self.sky, "-from", x, y, x+width, y+height)
                self.sky_tiles.append((x, y, tile))
        self.stone_frames = {
            stone: [stone_art(folder, canvas, stone, i).zoom(2) for i in range(3)]
            for stone in (BLUE_STONE, NOKTAKORO, SENBRANKA)
        }
        self.stones = self.stone_frames[BLUE_STONE]
        self.noktakoro_art = self.stone_frames[NOKTAKORO][1]
        self.senbranka_art = self.stone_frames[SENBRANKA][1]
        self.silhouettes = {
            job: tk.PhotoImage(master=canvas, file=str(folder / "constellations" / f"{job.lower()}.png"))
            for job in EMBLEMS
        }
        self.icons = {job: tk.PhotoImage(master=canvas, file=str(assets / "sync" / EMBLEMS[job]))
                      for job in EMBLEMS}
        rng = random.Random(731)
        self.stars = [(rng.randrange(35, 925), rng.randrange(24, 514),
                       rng.choice(("#375c9a", "#608fca", "#9ecbea")))
                      for _ in range(28)]
        self.twinkle_stars = [(rng.randrange(40, 920), rng.randrange(30, 510),
                               rng.randrange(4)) for _ in range(14)]
        self.twinkle_items = []
        self.twinkle_step = None
        self.active = False

    def start(self, party, now, reveal=True, *, stone=BLUE_STONE, undoing="Nobody here can undo it."):
        """undoing: what they know about getting out of a binding."""
        self.stone = stone
        self.paths = STONE_PATHS[stone]
        self.party = party
        self.member_index = 0
        self.selection = 0
        self.confirm_bind = False
        self.phase = "reveal" if reveal else "choose"
        self.started = now
        self.stone_index = 0
        self.held = None
        self.repeat_at = 0.0
        self.feedback = ""
        self.undoing = undoing
        self.active = True
        self.draw()

    def close(self):
        self.canvas.delete(self.TAG)
        self.active = False

    def _background(self):
        c, tag = self.canvas, self.TAG
        for x, y, tile in self.sky_tiles:
            c.create_image(x, y, image=tile, anchor="nw", tags=tag)
        if self.stone == NOKTAKORO:
            c.create_rectangle(0, 0, 960, 540, fill="#180e2b", stipple="gray50", outline="", tags=tag)
        c.create_rectangle(15, 15, 945, 525, outline="#bc9a5a", width=3, tags=tag)
        c.create_rectangle(21, 21, 939, 519, outline="#355d9d", width=2, tags=tag)
        for x, y, color in self.stars:
            c.create_rectangle(x, y, x+2, y+2, fill=color, outline="", tags=tag)
        self.twinkle_items = []
        self.twinkle_step = None
        for x, y, offset in self.twinkle_stars:
            horizontal = c.create_line(x-3, y, x+3, y, fill="#7295c6", tags=tag)
            vertical = c.create_line(x, y-3, x, y+3, fill="#7295c6", tags=tag)
            self.twinkle_items.append((horizontal, vertical, offset))

    def _stone_image(self):
        return self.stone_frames[self.stone][self.stone_index]

    def draw(self):
        c, tag = self.canvas, self.TAG
        c.delete(tag)
        self._background()
        if self.phase == "reveal":
            epithet = {BLUE_STONE: "WAVE STAR", NOKTAKORO: "HEART OF NIGHT", SENBRANKA: "WITHOUT FRACTURE"}
            name = f"{STONE_NAMES[self.stone].upper()} · {epithet[self.stone]}"
            c.create_text(480, 90, text=name, fill="#f4d98a",
                          font=self.font(32, True), tags=tag)
            self.stone_item = c.create_image(480, 244, image=self._stone_image(), tags=tag)
            whisper = ("Pinch where your shadow meets your fingers. Now pull." if self.stone == NOKTAKORO
                       else "A quiet light answers your touch.")
            c.create_text(480, 389, text=whisper, fill="#c4eaff",
                          font=self.font(25), tags=tag)
            c.create_text(480, 461, text="ENTER / CROSS TO CONTINUE", fill="#9adbe8",
                          font=self.font(19), tags=tag)
            return

        member = self.party[self.member_index]
        bound = current_job(member)
        draw_heading(c, self.font, tag, STONE_NAMES[self.stone].upper(), member)
        self.stone_item = c.create_image(*STONE_AT, image=self._stone_image(), tags=tag)
        for index, words in enumerate((*self.paths, NOT_TODAY)):
            job = words if index < len(self.paths) else None
            draw_tab(c, self.font, tag, tab_box(index, len(self.paths) + 1), words.upper() if job else words,
                     self.selection == index, self.icons.get(job), bound is not None and bound == job, size=15)
        if self.selection < len(self.paths):
            job = self.paths[self.selection]
            c.create_image(*STARS_AT, image=self.silhouettes[job], tags=tag)
            class_page.draw(c, self.font, tag, job, member, self.icons[job])
        else:
            class_page.panel(c, tag)
            middle = (class_page.LEFT + class_page.RIGHT) // 2
            c.create_text(middle, 220, text=NOT_TODAY.upper(), fill="#f4d98a",
                          font=self.font(22, True), tags=tag)
            for i, line in enumerate(WAIT):
                c.create_text(middle, 262 + 27 * i, text=line, fill="#c3dded", font=self.font(17), tags=tag)
        message = self.feedback or (f"{member['name']} is bound to {bound}. {self.undoing}" if bound
                                    else "A binding holds. Read what each one is before you take it.")
        c.create_text(480, 491, text=message, fill="#ffe39a", font=self.font(15), tags=tag)
        c.create_text(480, 509, text="LEFT / RIGHT: CLASS   ·   L1 / R1: PARTY MEMBER   ·   ENTER / CROSS: CHOOSE   ·   ESC / CIRCLE: BACK",
                      fill="#9adbe8", font=self.font(13), tags=tag)
        if self.phase == "confirm":
            c.create_rectangle(232, 160, 728, 363, fill="#10183e", outline="#d1bc7f", width=4, tags=tag)
            c.create_text(480, 195, text=f"BIND {member['name'].upper()} TO {self.paths[self.selection].upper()}?",
                          fill="#ffe399", font=self.font(25, True), tags=tag)
            c.create_text(480, 233, text="It holds. Choose with care.", fill="#ffffff",
                          font=self.font(22), tags=tag)
            for i, text in enumerate(("BIND", "GO BACK")):
                selected = (i == 0) == self.confirm_bind
                c.create_text(365 + 230*i, 301, text=("▶ " if selected else "  ") + text,
                              fill="#ffe37e" if selected else "#ffffff", font=self.font(23), tags=tag)

    def update(self, now):
        if not self.active:
            return
        if self.phase == "reveal" and now - self.started >= self.REVEAL_SECONDS:
            self.phase = "choose"
            self.draw()
        index = (0, 1, 2, 1)[int(max(0.0, now - self.started) / 0.35) % 4]
        if index != self.stone_index:
            self.stone_index = index
            self.canvas.itemconfigure(self.stone_item, image=self._stone_image())
        self.twinkle(now)

    def twinkle(self, now):
        step = int(max(0.0, now) / 0.35)
        if step != self.twinkle_step:
            self.twinkle_step = step
            colors = ("#35537f", "#7295c6", "#c5edff", "#7295c6")
            for horizontal, vertical, offset in self.twinkle_items:
                color = colors[(step + offset) % len(colors)]
                self.canvas.itemconfigure(horizontal, fill=color)
                self.canvas.itemconfigure(vertical, fill=color)

    def change_member(self, step):
        if not self.active or self.phase != "choose" or len(self.party) < 2:
            return
        self.member_index = (self.member_index + step) % len(self.party)
        self.feedback = ""
        self.draw()

    def navigate(self, direction, now):
        if self.phase == "reveal":
            return
        if direction is None or self.phase == "confirm" and direction in ("up", "down"):
            self.held = None
            return
        if direction != self.held:
            self.held = direction
            self.repeat_at = now
        if now < self.repeat_at:
            return
        if self.phase == "confirm":
            self.confirm_bind = direction == "left"
        else:
            self.selection = (self.selection + (-1 if direction in ("up", "left") else 1)) % (len(self.paths) + 1)
            self.feedback = ""
        self.repeat_at = now + 0.22
        self.draw()

    def confirm(self):
        if self.phase == "reveal":
            self.phase = "choose"
        elif self.phase == "confirm":
            if self.confirm_bind:
                member = self.party[self.member_index]
                job = self.paths[self.selection]
                if bind(member, job, self.stone):
                    self.feedback = f"{member['name']} is bound to {job}."
                else:
                    self.feedback = "This member is already bound."
            self.phase = "choose"
        elif self.selection == len(self.paths):
            self.close()
            return "close"
        elif current_job(self.party[self.member_index]):
            self.feedback = ""                               # the line under the page already says so
        else:
            self.phase = "confirm"
            self.confirm_bind = False
        self.draw()
        return None

    def back(self):
        if self.phase == "confirm":
            self.phase = "choose"
            self.draw()
        else:
            self.close()
            return "close"
        return None

    def click(self, x, y):
        if self.phase == "reveal":
            return self.confirm()
        if self.phase == "confirm":
            if 270 <= y <= 332 and 270 <= x <= 460:
                self.confirm_bind = True
                return self.confirm()
            if 270 <= y <= 332 and 500 <= x <= 690:
                self.confirm_bind = False
                return self.confirm()
            return None
        for index in range(len(self.paths) + 1):
            x0, y0, x1, y1 = tab_box(index, len(self.paths) + 1)
            if x0 <= x <= x1 and y0 <= y <= y1:
                if index == self.selection:                  # a second click on the one that is open takes it
                    return self.confirm()
                self.selection, self.feedback = index, ""
                self.draw()
        return None
