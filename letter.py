"""News from Retri's side of the ridge: Branto's letter, waiting with Korward at Sunrest's gate.

It is owed from the talk over Temur's rubbing on, and handed over as the party passes below the gate on
the way to the east trail: he calls, and they walk up to him. Then he offers to send lamp oil back round on the cart.
Whether it was sent shows from the Hushwood at night: one lamp on the ridge, or two (thorn_song.py).

    cave_story: ridge_letter, once it has been read; ridge_oil_sent, once the oil has been paid for
"""
from dialogue import DialogueLine
from grassland import KORWARD

TILE = 16
LETTER = "Branto's letter"
OIL_GOLD = 60
OPTIONS = (f"Send the oil ({OIL_GOLD} gold)", "Not now")
WAY_PAST = frozenset((x, y) for x in (31, 32, 33) for y in range(14, 27))   # the road below the gate
AT_THE_GATE = (KORWARD[0] - 1, KORWARD[1] + 2)                               # just below it, looking up at him
HANDED_OVER = (
    ("Korward", "Courier! Hold there. I don't leave this gate for post, so don't make me shout it twice."),
    ("", "A folded paper, gone soft with lamp oil. On the front: RETRI, IF HE CAME OUT THE FAR SIDE."),
    ("Korward", "Came round by the west road on the salt cart. Carter says it took him four days, and he wants that known."),
    (LETTER, "\"Retri. I dug two days at that mouth. Then I thought, no, he'll have gone through. So I'm writing.\""),
    (LETTER, "\"Ena isn't down. Her green lamp's off its hook, so she's got light with her. I tell myself that.\""),
    (LETTER, "\"I've lit both the trail lamps every night since. I'm on the last can of oil. Don't fuss. Branto.\""),
    ("Retri", "He only says don't fuss when there's something to fuss about."),
    ("Temur", "Four days on a cart. She could be home by now."),
    ("Retri", "She could."),
    ("Korward", f"The cart goes back round at noon. I've sixty gold of lamp oil here, if you know anybody who needs it."),
)
STILL_HERE = (("Korward", "That oil's still here, courier."),)
SENT = (
    ("Korward", "Any message with it?"),
    ("Retri", "Tell him I'm taking the long way home."),
    ("Korward", "That's all?"),
    ("Retri", "He'll grumble about it for a week. He'll like that."),
    ("", f"Paid {OIL_GOLD} gold. The oil goes round to the ridge."),
)
NOT_NOW = (
    ("Retri", "Not yet. I'll need it for the road."),
    ("Korward", "Your money. The cart can wait a bit. Ask me if you change your mind."),
)
TOO_POOR = (
    ("Retri", "I haven't got sixty."),
    ("Korward", "Then come back when you have. The carter's in no hurry. He told me that, too."),
)


class RidgeLetter:
    def __init__(self, app):
        self.app = app
        self.choice = 0

    @property
    def story(self):
        return self.app.cave_story

    def in_fields(self):
        return self.app.outdoors and not self.app.in_town

    def owed(self):
        return bool(self.story.get("call_stone_lead")) and not self.story.get("ridge_letter")

    def say(self, *lines, then=None):
        a = self.app
        a.keys.clear()
        a.held_direction = None
        a.canvas.itemconfigure(a.interaction_hint, state="hidden")
        temur = any(p["name"] == "Temur" for p in a.party)
        a.dialogue.show([DialogueLine(*line) for line in lines if line[0] != "Temur" or temur], on_complete=then)

    def on_step(self, tile):
        """Korward calls out as they pass. True if he did."""
        if not self.in_fields() or tile not in WAY_PAST or not self.owed():
            return False
        self.hand_over(called=True)
        return True

    def talk(self):
        """Facing Korward: the letter if it's still owed, or the oil again. True if there was either."""
        if self.owed():
            self.hand_over()
        elif self.story.get("ridge_letter") and not self.story.get("ridge_oil_sent"):
            self.say(*STILL_HERE, then=self.offer)
        else:
            return False
        return True

    def hand_over(self, called=False):
        """Called to from the road, they walk up to the gate for it. From beside him they needn't move."""
        a = self.app
        self.story["ridge_letter"] = True
        speak = lambda: self.say(*HANDED_OVER, then=self.offer)
        if called:
            a.stage.walk({a._field_party()[0]["name"]: (AT_THE_GATE, "up")}, speak)
        else:
            speak()

    def offer(self):
        a = self.app
        a.screen = "level_choice"
        a.keys.clear()
        a.held_direction = None
        self.select(0)

    def select(self, choice):
        self.choice = choice
        self.app.dialogue.draw_choice(OPTIONS, choice)

    def decline(self):
        self.select(1)
        self.choose()

    def choose(self):
        a = self.app
        a.dialogue.clear()
        a.screen = "game"
        if self.choice:
            lines = NOT_NOW
        elif a.gold < OIL_GOLD:
            lines = TOO_POOR
        else:
            a.gold -= OIL_GOLD
            self.story["ridge_oil_sent"] = True
            lines = SENT
        self.say(*lines, then=a.stage.release)
