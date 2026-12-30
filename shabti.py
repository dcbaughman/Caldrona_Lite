"""The dead soldier in the Feeding Tunnels of Den Mother's Lair, and the shabti in his ribs.

His shield, helm and spear lie by the shrine (depths.DEN_GEAR); he got as far as the corner past the
rocks (depths.DEN_SOLDIER), well off the way down. Nothing makes the party look. The lair stays open
once Den Mother is dead, so whoever missed him can come back.

A shabti is a figure buried with the dead to get up and answer when they are called. This one is what
the great door at the top of Velakanta wants (city.py): behind it is whatever rings the sixth bell. The
door will open only to a party that has the figure, so it should ask carried(app.cave_story). Until what
is behind it is built, the door says as much and stays shut. Nobody has to come here to go on.

cave_story: shabti, once they have it. Pictures: prepare_shabti.py.
"""
from pathlib import Path
import tkinter as tk

from brothers import along
from depths import DEN_GEAR, DEN_SOLDIER
from dialogue import DialogueLine
from item_slots import draw_item_slot

ART = Path(__file__).resolve().parent / "assets" / "depths"
FLAG, NAME = "shabti", "Shabti"
TILE = 16
HELD = "shabti_held"
GLINT = (0,) * 9 + (1, 2, 1)            # the figure in the dark, a beat at a time: still, then it catches the light
GLINT_BEAT = .16
LIFT = 114                              # the figure held up, in screen pixels: clear of his skull

FOUND = (("", "A soldier, or what's left of one, sat against the rock in old silk."),
         ("Retri", "That's his shield by the shrine, then. He got this far without it."),
         ("Temur", "Something's shining. In there, in his ribs."),
         ("Retri", "He was holding on to it. The rest of him fell away."))
WITH_SEREN = (("Seren", "A shabti. They're buried with the dead, to answer when the dead are called."),
              ("Seren", "So somewhere there's a tomb that is one short."))
WITHOUT_HER = (("Temur", "A little man, all wrapped up. What's he for?"),
               ("Retri", "I don't know. He looks like he's waiting for somebody."))
TAKEN = (("Retri", "He's let go of it now. Rest easy."),)
GEAR = (("", "A shield, a helm and a spear. Nobody in them."),
        ("Retri", "Then where did he get to?"))
GEAR_AFTER = (("Retri", "His. He won't be back for them."),)


def carried(story):
    """Whether the party has the shabti. The mummy's dungeon is to ask this."""
    return bool(story.get(FLAG))


def about(story):
    """What the Story page says: more, once Seren has told them what it is, or they have seen where it goes."""
    if "great door" in (story.get("city") or {}).get("read", ()):
        return "It would fit the hollow in the great door, at the top of Velakanta. Something behind there rings a sixth bell." \
            if story.get("colossus_defeated") else "It would fit the hollow in the great door, at the top of Velakanta. Something in there knocked."
    if (story.get("hushwood") or {}).get("seren") == "joined":
        return "Seren says they're buried with the dead, to answer when the dead are called. Some tomb is one short."
    return "A little blue figure, wrapped for burial, arms crossed. A dead soldier was holding it. It seems to be waiting."


class Soldier:
    def __init__(self, app, scale):
        self.app, self.scale = app, scale
        load = lambda name: tk.PhotoImage(master=app.root, file=str(ART / f"soldier-{name}.png")).zoom(scale)
        self.frames, self.empty = [load(n) for n in range(3)], load("taken")
        self.item = app.canvas.create_image(0, 0, image=self.frames[0], anchor="s", state="hidden")
        self.shown = self.frames[0]

    @property
    def story(self):
        return self.app.cave_story

    def render(self, camera, inside):
        c, s = self.app.canvas, self.scale
        if not self.app.dialogue.active:
            c.delete(HELD)
        c.itemconfigure(self.item, state="normal" if inside else "hidden")
        if inside:
            left, bottom = DEN_SOLDIER[0]
            c.coords(self.item, ((left + 1) * TILE - camera[0]) * s, ((bottom + 1) * TILE - camera[1]) * s)

    def animate(self, now):
        frame = self.empty if carried(self.story) else self.frames[GLINT[int(now / GLINT_BEAT) % len(GLINT)]]
        if frame is not self.shown:
            self.shown = frame
            self.app.canvas.itemconfigure(self.item, image=frame)
        self.app.canvas.tag_raise(HELD)

    def hint(self, tile):
        return "INSPECT" if tile in DEN_SOLDIER or tile == DEN_GEAR else None

    def interact(self, tile):
        if tile == DEN_GEAR:
            self._say(GEAR_AFTER if carried(self.story) else GEAR)
        elif tile not in DEN_SOLDIER:
            return False
        elif carried(self.story):
            self._say(TAKEN)
        else:
            self._say(FOUND, self._take)
        return True

    def _say(self, lines, then=None):
        """These lines, leaving out whoever isn't walking with them."""
        self.app.dialogue.show([DialogueLine(*line) for line in lines
                                if line[0] in ("", "Retri") or along(self.app, line[0])], on_complete=then)

    def _take(self):
        """Held up over their heads for a moment, then theirs."""
        a, s = self.app, self.scale
        self.story[FLAG] = True
        a._update_world(force=True)
        cx, cy = a.world_camera
        draw_item_slot(a.canvas, (a.x - cx) * s, (a.y - cy) * s - LIFT, a.game_menu._supply_photo(NAME), HELD, size=52)
        play = getattr(a, "_play_ui_sfx", None)
        if play is not None:
            play("relic-found", volume=.7)
        else:
            a._play_sfx(a.windehus.gates.turn_sound, volume=.6)
        self._say((("", f"Received the {NAME}. It's with the Story items."),), self._put_away)

    def _put_away(self):
        self.app.canvas.delete(HELD)
        self._say(WITH_SEREN if along(self.app, "Seren") else WITHOUT_HER)
