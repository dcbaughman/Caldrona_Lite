"""The seal puzzle: a close-up of one of the Keepers' Tomb's doors, a row of empty sockets across it. The
sunken city's lamps have the same sockets in their feet, and its store the same door (city.py).

Turn each socket through the glyphs Retri has learned from the teaching stones, then press the seal.
Every glyph that is right, in the right socket, answers with blue light; once all of them do, the
slab parts down its seam. What belongs in the sockets is written on the walls nearby (tomb_map.py,
city_map.py): the place passes its own map, for its seals, its words and the size of a socket.

    LEFT / RIGHT  choose a socket        UP / DOWN  turn it through the glyphs
    ENTER         press the seal         ESC        step back from the door
"""
import time

TAG = "seal_ui"
SCALE = 3
TOP = 112                                  # the close-up's top edge, on the 960 x 540 screen
REPEAT = .22
GOLD, CREAM, MINT, MUTED, DARK = "#f0d28c", "#eee9d6", "#b1f0dd", "#a9bacb", "#05060a"


class SealPuzzle:
    def __init__(self, app, tomb, key):
        self.app, self.tomb, self.map, self.key = app, tomb, tomb.map, key
        self.answer = self.map.SEALS[key][2]
        self.options = [None, *tomb.known()]                # None: the socket left empty
        self.turned = [0] * len(self.answer)                # which option each socket shows
        self.cursor = 0
        self.lit = None                                     # after a press: which sockets answered
        self.message = ""
        self.held, self.repeat_at = None, 0.0
        self.answered = False
        app.screen = "tomb_seal"
        app.keys.clear()
        app.pad_keys.clear()
        app.held_direction = None
        app.canvas.itemconfigure(app.interaction_hint, state="hidden")
        self.draw()

    # --- what it shows ---------------------------------------------------------------------------
    def word(self, i):
        return self.options[self.turned[i] % len(self.options)]

    def missing(self):
        """Whether the answer needs a glyph Retri hasn't learned yet."""
        return any(word not in self.options for word in self.answer)

    def panel(self):
        n = len(self.answer)
        image = self.tomb.scaled(f"socket-{n}")
        return image, 480 - image.width() / 2, TOP

    def socket_box(self, i):
        """(left, top, right, bottom) of socket i on the screen."""
        _, px, py = self.panel()
        sx, sy = self.map.socket_spot(len(self.answer), i)
        return (px + sx * SCALE, py + sy * SCALE,
                px + (sx + self.map.SOCKET_W) * SCALE, py + (sy + self.map.SOCKET_H) * SCALE)

    def draw(self):
        a, c = self.app, self.app.canvas
        c.delete(TAG)
        name, prompt = self.map.SEALS[self.key][3:5]
        font = a._font

        def text(x, y, value, size=20, color=CREAM, **kw):
            c.create_text(x, y, text=value, font=font(size), fill=color, tags=TAG, **kw)

        c.create_rectangle(0, 0, 960, 540, fill=DARK, outline="", tags=TAG)
        text(480, 30, name.upper(), 26, GOLD)
        reader = "Temur reads it" if self.tomb.with_temur() else "Retri reads it"
        text(480, 62, f"{reader}: {prompt}", 18, CREAM, width=880)
        if self.missing():
            text(480, 90, "Some of the glyphs it wants aren't on any stone you've rubbed yet.", 15, MUTED)
        image, px, py = self.panel()
        c.create_image(px, py, image=image, anchor="nw", tags=TAG)
        for i in range(len(self.answer)):
            left, top, right, bottom = self.socket_box(i)
            word = self.word(i)
            if word is not None:
                lit = self.lit is not None and self.lit[i]
                c.create_image(left, top, image=self.tomb.scaled(f"glyph-{word}-lit" if lit else f"glyph-{word}"),
                               anchor="nw", tags=TAG)
            if i == self.cursor:
                c.create_rectangle(left - 7, top - 7, right + 7, bottom + 7, outline=MINT, width=3, tags=TAG)
            label = "\u2014" if word is None else self.map.WORDS[word]
            text((left + right) / 2, py + image.height() + 20, label, 18,
                 MINT if self.lit is not None and self.lit[i] else CREAM if word else MUTED)
        text(480, 470, self.message, 18, MINT if self.message.startswith("The seal") else CREAM, width=880)
        text(480, 510, "LEFT / RIGHT SOCKET  \u00b7  UP / DOWN TURN  \u00b7  ENTER PRESS THE SEAL  \u00b7  ESC STEP BACK", 15, MUTED)
        c.tag_raise(TAG)

    # --- controls ------------------------------------------------------------------------------------
    def navigate(self, direction, now):
        if self.answered:
            return
        if direction not in ("up", "down", "left", "right"):
            self.held = None
            return
        if direction == self.held and now < self.repeat_at:
            return
        self.held, self.repeat_at = direction, now + REPEAT
        if direction in ("left", "right"):
            self.cursor = (self.cursor + (-1 if direction == "left" else 1)) % len(self.answer)
        else:
            self.turn(self.cursor, -1 if direction == "up" else 1)
        self.draw()

    def turn(self, i, step):
        self.turned[i] = (self.turned[i] + step) % len(self.options)
        if self.lit is not None:
            self.lit[i] = False
        self.message = ""

    def activate(self):
        """Press the seal: light whatever is right, and open if it all is."""
        if self.answered:
            return
        self.lit = [self.word(i) == word for i, word in enumerate(self.answer)]
        right = sum(self.lit)
        if right == len(self.answer):
            self.answered = True
            self.message = "The seal answers."
            self.draw()
            self.app.root.after(450, self._open)
            self.app.screen = "level_scene"                  # nothing more to press while it answers
            return
        if right == 0:
            self.message = "The seam stays dark."
        else:
            self.message = f"{right} of the {len(self.answer)} glyphs catch the light. The rest stay dark."
        self.draw()

    def _open(self):
        if self.tomb.puzzle is not self:                     # already done
            return
        self.app.canvas.delete(TAG)
        self.tomb.solved(self.key)

    def back(self):
        if self.answered:
            return
        a = self.app
        a.canvas.delete(TAG)
        a.keys.clear()
        a.pad_keys.clear()
        a.screen = "game"
        a.held_direction = None
        a.next_step_at = time.monotonic() + .25
        self.tomb.puzzle = None
        a._update_world()

    def click(self, x, y):
        if self.answered:
            return
        for i in range(len(self.answer)):
            left, top, right, bottom = self.socket_box(i)
            if left - 7 <= x <= right + 7 and top - 7 <= y <= bottom + 7:
                if i == self.cursor:
                    self.turn(i, 1)
                self.cursor = i
                self.draw()
                return
        image, px, py = self.panel()
        if px <= x <= px + image.width() and py <= y <= py + image.height():
            self.activate()
