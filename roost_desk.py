"""Nessa's counter in The Roost: buying a bird, naming her, and saying who she is for.

One page with a row for every coat, then a page of names, and a page of the party. The last row of the names is for
writing one of their own, on the keyboard.
"""
import time

GOLD, CREAM, BLUE, DIM, RED = "#f7d58c", "#ffffff", "#80eaf5", "#c9cfdd", "#ff9587"
TOP, STEP = 132, 76                 # the first row's top, and how tall a row is
NAME_TOP, NAME_STEP = 206, 40
NOBODY = "nobody"                   # on the page of the party: she keeps the yard


class Desk:
    LONGEST = 10                    # letters in a name

    def __init__(self, roost):
        self.roost, self.app = roost, roost.app
        self.page = None                # "birds", "hers" (one of theirs), "names" or "riders" while the book is open
        self.choice = 0
        self.coat = None
        self.new = None                 # while they say who a new one is for: "first" if she is their first, or "another"
        self.typed = None               # what they have written so far, while they are writing
        self.note = ""
        self.held, self.repeat_at = None, 0.0

    @property
    def active(self):
        return self.page is not None

    @property
    def typing(self):
        return self.typed is not None

    def open(self):
        a = self.app
        a.screen = "level_choice"
        a.keys.clear()
        a.held_direction = None
        a.canvas.itemconfigure(a.interaction_hint, state="hidden")
        self._turn_to("birds", 0)

    def _turn_to(self, page, choice, note=""):
        self.page, self.choice, self.note, self.typed, self.held = page, choice, note, None, "waiting"
        self._draw()

    def close(self):
        a = self.app
        a.dialogue.clear()
        self.page = self.typed = None
        a.screen = "game"
        a.next_step_at = time.monotonic() + .15
        a._update_world()

    # --- the rows of each page ------------------------------------------------------------------------------------------
    def rows(self):
        from roost import COATS
        if self.page == "birds":
            return [*COATS, None]
        if self.page == "hers":
            return ["riders", "rename", None]
        if self.page == "riders":
            return [*self.roost.aboard(), NOBODY, *(() if self.new else (None,))]
        return [*COATS[self.coat].names, "write", None]

    @property
    def story(self):
        return self.roost.story

    def select(self, choice):
        self.choice, self.note = choice, ""
        self._draw()

    def navigate(self, direction, now):
        if self.typing:
            return
        if direction not in ("up", "down"):
            self.held = None
            return
        if self.held == "waiting" or direction == self.held and now < self.repeat_at:
            return
        self.held, self.repeat_at = direction, now + .22
        self.select((self.choice + (1 if direction == "down" else -1)) % len(self.rows()))

    def pick_at(self, x, y):
        if not 150 <= x <= 810:
            return None
        top, step = (TOP, STEP) if self.page == "birds" else (NAME_TOP - NAME_STEP / 2, NAME_STEP)
        row = int((y - top) // step)
        return row if 0 <= row < len(self.rows()) and y >= top else None

    # --- choosing ----------------------------------------------------------------------------------------------------------
    def decline(self):
        if self.typing:
            self.typed = None
            self._draw()
        elif self.page == "birds":
            self.close()
        elif self.page == "riders" and self.new:
            self._settled()                                       # as she suggested
        else:
            self._back_to_birds()

    def _back_to_birds(self, note=""):
        from roost import COATS
        self._turn_to("birds", list(COATS).index(self.coat), note)

    def choose(self):
        from roost import COATS
        if self.typing:
            if name := self.typed.strip():
                self._named(name)
            return
        row = self.rows()[self.choice]
        if row is None:
            self.decline()
        elif self.page == "birds":
            self.coat = row
            kind = COATS[row]
            if row in self.story["birds"]:
                self._turn_to("hers", 0)
            elif row not in self.roost.for_sale():
                more = kind.lamps - len(self.story["posts"])
                self.note = f"Nobody has seen one yet. {more} more lamp{'s' if more > 1 else ''} on the line might bring one in."
                self._draw()
            elif kind.price > self.app.gold:
                self.note = f"She's {kind.price} gold, and you have {self.app.gold}."
                self._draw()
            else:
                self._turn_to("names", 0)
        elif self.page == "hers":
            if row == "riders":
                self._ask_who()
            else:
                self._turn_to("names", 0)
        elif self.page == "riders":
            self.roost.give(self.coat, None if row == NOBODY else row)
            self._settled()
        elif row == "write":
            self.typed = ""
            self._draw()
        else:
            self._named(row)

    def type(self, event):
        """A key, while they are writing a name."""
        key, letter = str(event.keysym).lower(), getattr(event, "char", "") or ""
        if key == "return":
            self.choose()
        elif key == "escape":
            self.decline()
        else:
            if key == "backspace":
                self.typed = self.typed[:-1]
            elif len(self.typed) < self.LONGEST and (letter.isalpha() or letter in "'- " and letter and self.typed):
                self.typed += letter.upper() if not self.typed or self.typed[-1] in " -" else letter
            self._draw()

    def _named(self, name):
        from roost import COATS
        a, story, kind = self.app, self.story, COATS[self.coat]
        new, first = self.coat not in story["birds"], not story["birds"]
        if not new:
            story["birds"][self.coat] = name
            self._back_to_birds(f"{name}. She'll answer to it by Thursday.")
            return
        a.gold -= kind.price
        self.roost.own(self.coat, name)
        a._play_sfx(a.riding.chirp, volume=.5)
        a.windehus.redraw()                                   # out of her stall, and into the yard
        self.new = "first" if first else "another"
        if len(self.roost.aboard()) > 1:
            self._ask_who()
        else:
            self._settled()

    def _ask_who(self):
        """The page of the party, at whoever has her now."""
        from roost import rider_of
        self._turn_to("riders", 0)
        self.select(self.rows().index(rider_of(self.app, self.coat) or NOBODY))

    def _settled(self):
        """They have said who she is for."""
        from roost import rider_of
        new, self.new = self.new, None
        if new == "first":
            self.close()
            self.roost.bought_first()
            return
        name, who = self.story["birds"][self.coat], rider_of(self.app, self.coat)
        self._back_to_birds(f"{name} and {who}. They'll get on." if who else f"{name} can keep the yard for now.")

    # --- the page -------------------------------------------------------------------------------------------------------------
    def _draw(self):
        from roost import COATS, rider_of
        a, c, d = self.app, self.app.canvas, self.app.dialogue
        c.delete(d.TAG)
        rows, story = self.rows(), self.story

        def text(x, y, words, size, color, bold=False, **more):
            c.create_text(x, y, text=words, fill=color, font=d.font(size, bold), tags=d.TAG, **{"anchor": "w", **more})

        def bar(top, bottom):
            c.create_rectangle(150, top, 810, bottom, fill="#242181", outline="#82b4cb", tags=d.TAG)

        if self.page == "birds":
            d._frame(132, 66, 828, 526)
            text(160, 100, "THE ROOST", 25, GOLD, True)
            text(800, 100, f"{a.gold} GOLD", 21, GOLD, anchor="e")
            for i, coat in enumerate(rows):
                chosen, top = i == self.choice, TOP + i * STEP
                if coat is None:
                    if chosen:
                        bar(top + 2, top + 32)
                    text(480, top + 17, "That's all, thanks", 18, GOLD if chosen else CREAM, anchor="center")
                    continue
                if chosen:
                    bar(top, top + STEP - 6)
                kind, mine = COATS[coat], story["birds"].get(coat)
                y = top + STEP // 2 - 3
                here = mine or coat in self.roost.for_sale()
                if here:
                    c.create_image(200, top + STEP - 10, image=self._bird(coat), anchor="s", tags=d.TAG)
                text(256, y - 13, mine or f"{kind.title} Ramoa" if here else "?", 20, GOLD if chosen else CREAM)
                text(256, y + 14, (f"{kind.title}. {kind.looks}" if mine else kind.looks) if here else "Not on the line yet", 15, DIM)
                if mine:
                    who = rider_of(a, coat)
                    text(792, y - 13, f"{who}'s" if who else "in the yard", 18, BLUE if who else DIM, anchor="e")
                elif here:
                    text(792, y - 13, f"{kind.price} gold", 20, CREAM if kind.price <= a.gold else RED, anchor="e")
            said = "Whoever hasn't one of yours rides one of mine." if story["birds"] else "You only need the one. I'll lend the rest of you mine."
            text(480, 492, self.note or (said if len(self.roost.aboard()) > 1 else ""), 16, GOLD if self.note else DIM, anchor="center")
        else:
            kind, mine = COATS[self.coat], story["birds"].get(self.coat)
            bottom = NAME_TOP + len(rows) * NAME_STEP
            d._frame(232, 74, 728, bottom + 34)
            c.create_image(300, 172, image=self._bird(self.coat), anchor="s", tags=d.TAG)
            text(356, 118, {"hers": mine, "riders": f"Who is {mine} for?"}.get(self.page, "What will you call her?"), 22, GOLD, True)
            text(356, 148, f"{kind.title} Ramoa", 17, DIM)
            labels = {"riders": "Say who rides her", "rename": "Give her another name", "write": "Something else...",
                      NOBODY: "Nobody yet", None: "Back"}
            for i, row in enumerate(rows):
                y, chosen = NAME_TOP + i * NAME_STEP, i == self.choice
                if chosen:
                    c.create_rectangle(250, y - 17, 710, y + 17, fill="#242181", outline="#82b4cb", tags=d.TAG)
                label = labels.get(row, row)
                if row == "write" and self.typing:
                    label = f"{self.typed}_"
                text(278, y, label, 20, GOLD if chosen else CREAM)
                if self.page == "hers" and row == "riders":
                    text(692, y, rider_of(a, self.coat) or "nobody", 17, DIM, anchor="e")
                elif self.page == "riders" and row not in (NOBODY, None):
                    text(692, y, "on " + (story["birds"].get(story["riders"].get(row)) or "a borrowed one"), 17, DIM, anchor="e")
            foot = ("TYPE A NAME     ENTER · DONE     ESC · BACK" if self.typing else "ENTER / CROSS · CHOOSE" if self.page == "riders" and self.new
                    else "ENTER / CROSS · CHOOSE     ESC / CIRCLE · BACK")
            text(480, bottom + 12, foot, 14, DIM, anchor="center")
        c.tag_raise(d.TAG)

    def _bird(self, coat):
        """Two screen pixels to a dot, so four of them fit on the page."""
        art = self.roost.art
        key = "small", coat
        if key not in art:
            import tkinter as tk
            path = self.roost.assets / "mounts" / coat / "left-0.png"
            art[key] = tk.PhotoImage(master=self.app.root, file=str(path)).zoom(2)
        return art[key]
