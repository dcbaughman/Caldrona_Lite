"""Emeric, who undoes what the stones do.

He was an enchanter of the High Order until he worked out how to take a binding off again, which finished him
with the Order. He rides a maroon sheep-bird called Claret, and he has moved into the red house on Windehus's
mill ridge, empty for years.

    the ride       on the west road, the first time they come that way: he overtakes them at a gallop, and Temur
                   knows who it was
    the arrival    their first steps in Windehus: the view goes up the hill to where Claret is tied
    the red house  he undoes one binding at a time, at a price that grows with whoever is asking (bindings.py).
                   They come away unbound, and it is back to a stone to choose

Nobody has to see him. Pictures: prepare_rider.py for the two of them on the road, townsfolk.py for him indoors.

    cave_story: rider_seen, once he has gone by; rider_home, once they know where he went; emeric_met
"""
import time
import tkinter as tk

import bindings
from classes import current_job
from dialogue import DialogueLine
from grassland import TOWN_ROAD
from stage import Extra

NAME, BIRD = "Emeric", "Claret"
HOUSE = "house-red"
SEEN, HOME, MET = "rider_seen", "rider_home", "emeric_met"
TILE = 16
# --- the ride: along the west road from behind them, round the corner, and north for the town -----------------
ROAD_Y, CORNER_X = 18, 7
PASSING = frozenset((x, y) for x in range(13, 25) for y in range(16, 22))      # where he catches them up
VERGE_Y = 19                            # where they get out of his way to
TILES_A_SECOND, BEAT = 11.0, .085
BEHIND = 13                             # how far back he starts, in tiles: out of the picture
HEARD = (("Temur", "Do you hear that? Behind us."), ("Retri", "Something's coming. Fast."), ("Temur", "Get off the road!"))
KNOWN = (
    ("Retri", "He didn't even slow down."),
    ("Temur", "That was Emeric. It has to be. Nobody else has a bird that color."),
    ("Retri", "You know him?"),
    ("Temur", "I know of him. He was an enchanter in the High Order, and then he wasn't."),
    ("Temur", "There's nobody alive who knows more about the stones."),
)
BOUND_FOR_GOOD = (("Temur", "They say he can undo a binding, so you're free to choose again."),
                  ("Retri", "Theo said they don't let go."),
                  ("Temur", "They don't. He makes them. I don't think it's cheap."))
WHAT_STONES = (("Retri", "What stones?"),
               ("Temur", "The ones that make a journeyman into something more. They bind you, and it holds."),
               ("Temur", "They say he's the only one who can undo it."),
               ("Retri", "That sounds useful."), ("Temur", "It sounds expensive."))
GOING = (("Temur", "He's making for Windehus. We should find out where he's staying, and see him."),
         ("Retri", "We'll look for the bird."))

# --- the arrival: up the hill to the red house ----------------------------------------------------------------
HITCHED = (19, 11)                      # the left of the two tiles Claret stands on, beside the house
RAIL = (21, 11)
TIED_UP = frozenset({HITCHED, (HITCHED[0] + 1, HITCHED[1]), RAIL})
UP_THE_HILL, HOME_AGAIN = 2.0, 1.4      # seconds
THERE = (("", "Up on the mill ridge, a maroon bird is tied outside the red house."),)
THERE_SEEN = (("Temur", "That's her! That's the bird. So he's in the red house."),
              ("Retri", "Does somebody live there?"),
              ("Temur", "Nobody has since I was small. Let's go up and knock."))
THERE_FIRST = (("Temur", "I know that bird. Everybody does. That's Emeric's."),
               ("Retri", "Who's Emeric?"),
               ("Temur", "He was an enchanter in the High Order, and then he wasn't."),
               ("Temur", "They say he can undo what a stone does to you."),
               ("Temur", "That house has been empty since I was small. Let's go up and knock."))
AT_CLARET = (("", "She looks you over, and decides you haven't brought anything."),)

# --- the red house --------------------------------------------------------------------------------------------
FIRST = (
    (NAME, "If it's about the road, you were standing in it."),
    ("Temur", "You're Emeric. You were with the High Order."),
    (NAME, "I was. I don't answer to the Order now."),
    ("Retri", "Is it true that you can undo what the stones do?"),
    (NAME, "The Order teaches you that a binding is a law. It isn't. It's a knot."),
    (NAME, "They taught me to tie it. I taught myself the other half."),
    (NAME, "That was the end of me and the Order."),
    (NAME, "I can untie one for you. What the stone gave goes back to the stone."),
    (NAME, "What you've learned stays with you. It sleeps, until you take that class again."),
    (NAME, "Then you find yourself a stone, and choose again."),
    (NAME, f"It costs {bindings.GOLD_A_LEVEL} gold for every level you've climbed. Every time."),
    (NAME, "If it were cheap, nobody would ever make up their mind."),
)
AGAIN = ((NAME, "Back again. Who is it this time?"),)
NOBODY = ((NAME, "But none of you is bound to anything. Stay that way until you find something worth it."),)
NOT_TODAY = ((NAME, "Good. Go and find out what you've got first."),)
TOO_POOR = "That's {price} gold, and you have {gold}. It'll hold until you're back. That's what it does."
UNTIED = (("", "He turns {name}'s hand over, finds something nobody else can see, and pulls."),
          ("", "It comes away like a thread."),
          (NAME, "There. You're nobody's but your own. Go and find a stone."))
ROW_TOP, ROW_STEP = 168, 46


def undoing(story):
    """What they know about getting out of a binding, for the line under a stone's page."""
    if story.get(MET):
        return "Only Emeric can undo it, in the red house in Windehus."
    if story.get(SEEN):
        return "They say Emeric can undo it, if you can find him."
    return "It holds."


class Emeric:
    def __init__(self, app, assets, scale):
        self.app, self.scale = app, scale
        self.folder = assets / "mounts" / "claret"
        self.art = {}
        self.riding = None              # [when he set off, the party's view, the last beat drawn] while he goes by
        self.asking = None              # "who" or "sure", while he waits for an answer
        self.choice = 0
        self.held, self.repeat_at = None, 0.0

    @property
    def story(self):
        return self.app.cave_story

    def picture(self, name):
        if name not in self.art:
            art = tk.PhotoImage(master=self.app.root, file=str(self.folder / f"{name}.png"))
            self.art[name] = art if name.startswith("ride-") else art.zoom(self.scale)      # those are drawn at screen size
        return self.art[name]

    def say(self, *lines, then=None):
        a = self.app
        a.keys.clear()
        a.held_direction = None
        a.canvas.itemconfigure(a.interaction_hint, state="hidden")
        temur = any(person["name"] == "Temur" for person in a.party)
        a.dialogue.show([DialogueLine(*line) for line in lines if line[0] != "Temur" or temur], on_complete=then)

    # --- on the road --------------------------------------------------------------------------------------------
    def on_step(self, tile):
        """In the fields. True if he comes by."""
        a = self.app
        if (not a.outdoors or a.in_town or tile not in PASSING or self.story.get(SEEN)
                or not any(person["name"] == "Temur" for person in a.party)):
            return False
        self.story[SEEN] = True
        self.say(*HEARD, then=self._off_the_road)
        return True

    def _off_the_road(self):
        a = self.app
        x = min(max(a._world_tile()[0], 13), 22)
        places = [(x, VERGE_Y), (x + 1, VERGE_Y), (x - 1 if x > 13 else x + 2, VERGE_Y), (x + 2 if x > 13 else x + 3, VERGE_Y)]
        a.stage.walk({person["name"]: (spot, "up") for person, spot in zip(a._field_party(), places)}, self._ride, others="stay")

    def _path(self, tiles):
        """Where he is this many tiles into the ride: (x, y in tiles, facing), or None once he is out of sight."""
        along = self.start - CORNER_X
        if tiles < along:
            return self.start - tiles, ROAD_Y, "left"
        north = ROAD_Y - (tiles - along)
        return (CORNER_X, north, "up") if north > min(y for _, y in TOWN_ROAD) - 2 else None

    def _ride(self):
        a = self.app
        self.start = a._world_tile()[0] + BEHIND
        frames = {way: [self.picture(f"ride-{way}-{beat}") for beat in range(4)] for way in ("left", "up")}
        item = a.canvas.create_image(0, 0, image=frames["left"][0], tags=("world_party", "stage_extra"))
        a.stage.extras[NAME] = Extra(item, frames, (self.start, ROAD_Y), "left")
        a.screen = "level_scene"
        self.riding = [time.monotonic(), a.world_camera, None]

    def hurry_scene(self):
        if self.riding:
            self.riding[0] -= 60

    def update_scene(self, now):
        if not self.riding:
            return
        a = self.app
        began, home, _ = self.riding
        gone = max(0.0, now - began)
        spot = self._path(gone * TILES_A_SECOND)
        if spot is None:
            self.riding = None
            a.canvas.delete("claret_dust")
            a.canvas.delete(a.stage.extras.pop(NAME).item)
            a.stage.walk({}, self._who_was_that, others="stay", camera="home", seconds=HOME_AGAIN)
            return
        extra = a.stage.extras[NAME]
        x, y, extra.facing = spot
        extra.x, extra.y = (x + .5) * TILE, (y + .5) * TILE
        extra.drawing = int(gone / BEAT) % 4
        # The view lets him come level with them, and then goes with him as far as the edge of the fields.
        view = a._center_camera((x + .5) * TILE, (y + .5) * TILE)
        a.stage.camera = tuple(round(min(at, to) * 3) / 3 for at, to in zip(home, view))
        a._update_world()
        self._dust(gone)

    def _dust(self, gone):
        """What Claret's feet throw up behind her."""
        a, c, s = self.app, self.app.canvas, self.scale
        c.delete("claret_dust")
        cx, cy = a.world_camera
        for puff in range(5):
            age = (puff + (gone / BEAT) % 1) / 5
            was = self._path(max(0.0, gone * TILES_A_SECOND - .8 - age * 2.6))
            if was is None:
                continue
            x, y = ((was[0] + .5) * TILE - cx) * s, ((was[1] + 1) * TILE - cy) * s - age * 14 + (puff % 2) * 9
            wide, tall = round(5 - 3 * age) * s, round(3 - 2 * age) * s
            for dx, dy, ink in ((0, 0, "#a5835a"), (-s, -s, "#bf9d70")):
                c.create_rectangle(x + dx - wide / 2, y + dy - tall / 2, x + dx + wide / 2, y + dy + tall / 2, fill=ink, outline="",
                                   tags=("claret_dust", "world_party"))
        c.tag_lower("claret_dust", a.player_item)

    def _who_was_that(self):
        a = self.app
        leader, *rest = [person["name"] for person in a._field_party()]
        for name in (leader, *rest):
            a.stage.turn(name, "left")
        known = BOUND_FOR_GOOD if self.story.get("stone_warning") or a.astral_sync else WHAT_STONES
        self.say(*KNOWN, *known, *GOING, then=a.stage.release)

    # --- in the street -------------------------------------------------------------------------------------------
    def on_street(self):
        """Their first steps in Windehus. True if the view goes up the hill."""
        a = self.app
        if self.story.get(HOME) or not any(person["name"] == "Temur" for person in a.party):
            return False
        self.first_heard = not self.story.get(SEEN)          # they came some other way round
        self.story[SEEN] = self.story[HOME] = True
        x, y = HITCHED
        a.stage.look(a._center_camera(x * TILE, y * TILE), self._there, seconds=UP_THE_HILL)
        return True

    def _there(self):
        self.say(*THERE, *(THERE_FIRST if self.first_heard else THERE_SEEN),
                 then=lambda: self.app.stage.walk({}, self.app.stage.release, others="stay", camera="home", seconds=HOME_AGAIN))

    # --- at home ---------------------------------------------------------------------------------------------------
    def talk(self, done=None):
        """He says his piece the first time, and then asks who it is for."""
        met, self.done = self.story.get(MET), done
        self.story[MET] = True
        if self.bound():
            self.say(*(AGAIN if met else FIRST), then=self._ask)
        else:
            self.say(*(() if met else FIRST), *NOBODY, then=self._finish)

    def bound(self):
        return [person for person in self.app.party if current_job(person)]

    def _finish(self):
        if self.done is not None:
            self.done()
        self.app._update_world()

    def _ask(self):
        self.asking, self.held = "who", "waiting"            # whatever is still held down doesn't move it
        self.app.screen = "level_choice"
        self.app.keys.clear()
        self.app.held_direction = None
        self.select(0)

    def rows(self):
        return [*self.bound(), None]

    def select(self, choice):
        self.choice = choice
        if self.asking == "who":
            self._draw()
        else:
            who = self.chosen
            self.app.dialogue.draw_choice((f"Undo it for {bindings.price(who)} gold", f"Leave {who['name']} as is"), choice)

    def navigate(self, direction, now):
        if direction not in ("up", "down"):
            self.held = None
            return
        if self.held == "waiting" or direction == self.held and now < self.repeat_at:
            return
        self.held, self.repeat_at = direction, now + .22
        count = len(self.rows()) if self.asking == "who" else 2
        self.select((self.choice + (1 if direction == "down" else -1)) % count)

    def pick_at(self, x, y):
        if self.asking == "who":
            row = int((y - ROW_TOP + ROW_STEP / 2) // ROW_STEP)
            return row if 150 <= x <= 810 and 0 <= row < len(self.rows()) else None
        return min(1, int((y - 410) // 42)) if 288 <= x <= 672 and 410 <= y < 495 else None

    def _draw(self):
        """Who is bound, to what, and what it would cost to undo."""
        a, c, d = self.app, self.app.canvas, self.app.dialogue
        c.delete(d.TAG)
        rows = self.rows()
        bottom = ROW_TOP + len(rows) * ROW_STEP
        d._frame(132, 82, 828, bottom + 50)
        text = lambda x, y, words, size, color, bold=False, **more: c.create_text(
            x, y, text=words, fill=color, font=d.font(size, bold), tags=d.TAG, **{"anchor": "w", **more})
        text(160, 116, "UNDO A BINDING", 25, "#f7d58c", True)
        text(800, 116, f"{a.gold} GOLD", 21, "#f7d58c", anchor="e")
        for i, person in enumerate(rows):
            y, chosen = ROW_TOP + i * ROW_STEP, i == self.choice
            if chosen:
                c.create_rectangle(150, y - 20, 810, y + 20, fill="#242181", outline="#82b4cb", tags=d.TAG)
            color = "#f7d58c" if chosen else "#ffffff"
            if person is None:
                text(172, y, "Nobody today", 21, color)
                continue
            price = bindings.price(person)
            text(172, y, person["name"], 21, color)
            text(300, y, current_job(person), 21, "#80eaf5")
            text(510, y, f"Level {person.get('level', 1)}", 19, "#c9cfdd")
            text(792, y, f"{price} gold", 21, "#ffffff" if price <= a.gold else "#ff9587", anchor="e")
        text(480, bottom + 18, "What they learned stays with them, asleep until they take that class again.", 16, "#c9cfdd", anchor="center")
        c.tag_raise(d.TAG)

    def decline(self):
        self.choice = len(self.rows()) - 1 if self.asking == "who" else 1
        self.choose()

    def choose(self):
        a, asking = self.app, self.asking
        if asking == "who":
            person = self.rows()[self.choice]
            a.dialogue.clear()
            a.screen, self.asking = "game", None
            if person is None:
                self.say(*NOT_TODAY, then=self._finish)
            elif bindings.price(person) > a.gold:
                self.say((NAME, TOO_POOR.format(price=bindings.price(person), gold=a.gold)), then=self._finish)
            else:
                self.chosen = person
                self.say((NAME, f"{person['name']}, then. {current_job(person)}. Are you certain?"), then=self._sure)
            return
        a.dialogue.clear()
        a.screen, self.asking = "game", None
        if self.choice:
            self.say(*NOT_TODAY, then=self._finish)
        else:
            self._untie(self.chosen)

    def _sure(self):
        self.asking, self.held = "sure", "waiting"
        self.app.screen = "level_choice"
        self.select(1)

    def _untie(self, person):
        a, price, name = self.app, bindings.price(person), person["name"]
        a.gold -= price
        put_away = bindings.undo(person)
        a.game_menu.gear_changed(person)
        lines = [(speaker, words.format(name=name)) for speaker, words in UNTIED]
        lines.append(("", f"Paid {price} gold. {name} is unbound."))
        if put_away:
            lines.append(("", f"Back in the pack: {', '.join(put_away)}."))
        a._play_sfx(a.windehus.gates.turn_sound, volume=.5)
        self.say(*lines, then=self._finish)
