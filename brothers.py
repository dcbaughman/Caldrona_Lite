"""Rando and Larvel, the brothers from Sunrest: one of them comes along, and the other minds the crew.

Once Larvel's crew is out of the Lower Workings, Rando has something to ask by the hearth in Windehus Inn, and
Larvel walks in on it wanting to ask the same thing. The party picks. Whoever is left stays at the inn, and
will trade places with his brother whenever he's asked.

Neither is bound to a stone when he joins. What each brings, whatever path he takes:
    Rando     battle: Put a Word In (research.SIGNATURES). field: Merren's prices come down, and people in
              Windehus have something put by for him (townsfolk.FOR_RANDO)
    Larvel    battle: Shore Up. field: he can dig the seams in the old mine that nobody else can (ore_seams.py)

    cave_story: brothers_asked, once they have; brother_home, whoever has been along and gone back, as he was
"""
import windehus_rooms
from equipment import available_count, stat_value
from recruits import enlist, own_what_is_worn, welcome
from stats import KNACK, LARVEL as LARVEL_STATS, RANDO as RANDO_STATS, grow

RANDO, LARVEL = "Rando", "Larvel"
OTHER = {RANDO: LARVEL, LARVEL: RANDO}
SPOTS = {RANDO: windehus_rooms.ROOMS["inn"].npc_spots["by the hearth"], LARVEL: (9, 6)}
FACING = {RANDO: "down", LARVEL: "down"}
DOORWAY = (9, 11)
# Where the party stands to hear it, in field order. The way up from the door is left clear.
MARKS = (((8, 7), "up"), ((7, 7), "up"), ((7, 6), "right"))
STATS = {RANDO: RANDO_STATS, LARVEL: LARVEL_STATS}
GEAR = {RANDO: {"weapon": "steel_dirk", "armor": "leather_vest", "accessory": "lucky_charm"},
        LARVEL: {"weapon": "crowsbeak_watch_hammer", "armor": "cinder_coat"}}
DISCOUNT = 15                   # percent off Merren's prices with Rando there to do the talking

CARDS = {
    RANDO: ("The talker", ("Merren's prices drop 15%.", "Windehus folk open up to him."),
            "PUT A WORD IN", "An ally acts next, 30% stronger."),
    LARVEL: ("The miner", ("Digs ore out of the old mine.", "Hard to knock down. Slow to start."),
             "SHORE UP", "Halves the next hit on everybody."),
}

ASKING = (
    (RANDO, "Now. I've got something to ask, and I've practised it, so let me get to the end."),
    (RANDO, "Two days I stood at this fire asking people to be brave. Never once put my own name down."),
    (RANDO, "You're going on somewhere. I don't much mind where. I can get a price down, and I can get anybody talking."),
    (RANDO, "I'd like to come with you."),
    ("", "The door bangs. Somebody has come in without wiping his boots."),
)
WALKED_IN = (
    (LARVEL, "That's where the good bread went. You've packed it."),
    (RANDO, "I was going to tell you."),
    (LARVEL, "You were going to leave a note."),
    (RANDO, "It was a good note."),
    (LARVEL, "...I came to ask them the same thing."),
    (RANDO, "You what?"),
    (LARVEL, "They crawled down a hole for four people they'd never met. I stood at the top and held a rope. I don't like how that's sat with me."),
    (RANDO, "One of us has to stay. That's four miners with no foreman and no wages, sat on Odile's stairs eating her eggs."),
    (LARVEL, "Aye. One of us."),
    (RANDO, "We could toss for it."),
    (LARVEL, "You cheat."),
    (RANDO, "I do cheat."),
    (LARVEL, "Let Retri pick, then. No hard feelings, whoever it is."),
    (RANDO, "Some hard feelings."),
    ("Temur", "Don't look at me. I'd take whichever one carries the bags."),
)
PICKED = {
    RANDO: (("Retri", "Rando. Get your coat."),
            (RANDO, "I'm wearing my coat. I've been wearing it since breakfast."),
            (LARVEL, "He'll talk you into things. Then he'll talk you out of them. Just keep walking while he does it."),
            (LARVEL, "And you. Same number of teeth when you come back.")),
    LARVEL: (("Retri", "Larvel. If you'll have us."),
             (LARVEL, "Right. Before we go under anything, I'm looking at your boots."),
             (RANDO, "He's started already. You did this to yourselves."),
             (RANDO, "Go on. I'll mind the crew. I'll tell them it was my idea.")),
}
NOT_YET = (("Retri", "Let me think about it."),
           (LARVEL, "Think as long as you like. We're not going anywhere."),
           (RANDO, "That's what I'm worried about."))
STILL_WAITING = {RANDO: ((RANDO, "Well? Him or me? You can say me."),),
                 LARVEL: ((LARVEL, "Made your mind up? He's not sat still since you left."),)}
AT_HOME = {
    RANDO: ((RANDO, "Is he eating? He'll say he's eating."),
            (RANDO, "The crew's grand. I've got them a better rate than the foreman ever did. I just asked for it.")),
    LARVEL: ((LARVEL, "He still talking? Good. It's when he stops you want to worry."),
             (LARVEL, "Crew's mending. Hesk's started a clean ledger. First line says who dug us out.")),
}
TRADED = {
    RANDO: ((LARVEL, "My turn with the crew, then. Mind his left. He drops it."),
            (RANDO, "I do not. Come on, before he shows you how to hold things."),
            ("", "Rando joined the party. Larvel is at the inn.")),
    LARVEL: ((RANDO, "Fine. My feet hurt anyway. Don't let him lift everything."),
             (LARVEL, "I'll lift what wants lifting. Lead on."),
             ("", "Larvel joined the party. Rando is at the inn.")),
}


def along(app, name):
    """Whether this one is with the party just now, fighting or resting."""
    return any(p["name"] == name for p in app.party)


def spoken(app, lines):
    """These (speaker, words), without whatever a brother who isn't here would have said."""
    return [line for line in lines if line[0] not in OTHER or along(app, line[0])]


def asking_price(app, price):
    """What Merren wants for something, once Rando has had a word."""
    return max(1, round(price * (100 - DISCOUNT) / 100)) if along(app, RANDO) else price


class Brothers:
    """The two of them at the inn. `town` is the windehus_town.WindehusTown they are in."""

    def __init__(self, town):
        self.town, self.app = town, town.app
        self.faces, self.items = {}, {}
        self.clear()

    def clear(self):
        """The room has gone, and they with it."""
        for name in self.items:
            self.app.dialogue_actors.pop(name.casefold(), None)
        self.items = {}                 # {name: canvas item}, whoever is standing in the inn
        self.choice, self.asking = 0, None

    @property
    def story(self):
        return self.app.cave_story

    @property
    def crew_is_out(self):
        return (self.story.get("workings") or {}).get("stage") == "complete"

    def with_party(self):
        return next((p["name"] for p in self.app.party if p["name"] in OTHER), None)

    def here(self, name):
        """Whether he's at the inn. Rando always was; Larvel comes in once, and stays."""
        return self.with_party() != name and (name == RANDO or bool(self.story.get("brothers_asked")))

    # --- standing about ------------------------------------------------------------------------------------
    def place(self):
        for name in SPOTS:
            if self.here(name):
                self._stand(name)

    def _stand(self, name, camera=(0, 0)):
        """By the inn's hearth, sorted among the tables and stools like anything else that stands there."""
        a, town = self.app, self.town
        if name not in self.faces:
            self.faces[name] = {way: frames[0] for way, frames in a._load_player(name).items()}
        x, y = SPOTS[name]
        cx, cy = camera
        item = a.canvas.create_image(((x + .5) * 16 - cx) * town.scale, ((y + .5) * 16 - cy) * town.scale,
                                     image=self.faces[name][FACING[name]], tags=("windehus_town", f"inn_{name.lower()}"))
        self.items[name] = item
        a.dialogue_actors[name.casefold()] = (item, SPOTS[name], self.faces[name])
        town._stand_among((y + 1) * 16, item)

    def _go(self, name):
        """Off his spot, to walk with the party."""
        item = self.items.pop(name, None)
        if item is not None:
            self.app.canvas.delete(item)
            self.town.layers = [layer for layer in self.town.layers if layer[1] != item]
            self.town.keys = [key for key, _ in self.town.layers]
            self.app.dialogue_actors.pop(name.casefold(), None)

    def _come(self, name):
        """Onto his spot again, with the room already drawn."""
        self._stand(name, self.town.drawn_camera)
        self.town.keys = [key for key, _ in self.town.layers]
        self.app._stack_actors()

    def at(self, tile):
        """The brother standing on this tile, or None."""
        return next((name for name in self.items if SPOTS[name] == tile), None)

    # --- the scene -------------------------------------------------------------------------------------------
    def talk(self, name, first=()):
        """What he says, now his brother's crew is out. first: what Rando has to get said before he asks."""
        if not self.story.get("brothers_asked"):
            places = zip((p["name"] for p in self.app._field_party()), MARKS)
            self.app.stage.walk(dict(places), lambda: self.town._say(*first, *ASKING, then=self._walks_in), others="stay")
        elif self.with_party() is None:
            self.town._say(*STILL_WAITING[name], then=lambda: self._offer("join"))
        else:
            self.town._say(*AT_HOME[name], then=lambda: self._offer("trade", name))

    def _walks_in(self):
        a = self.app
        self._turn(RANDO, "right")
        for person in a._field_party():
            a.stage.turn(person["name"], "right")
        a.stage.bring(LARVEL, LARVEL, DOORWAY, "up")
        a.stage.walk({LARVEL: (SPOTS[LARVEL], "left")}, self._brothers_talk, others="stay")

    def _brothers_talk(self):
        self.story["brothers_asked"] = True
        self.town._say(*WALKED_IN, then=lambda: self._offer("join"))

    def _turn(self, name, way):
        if name in self.items:
            self.app.canvas.itemconfigure(self.items[name], image=self.faces[name][way])

    # --- the choice (Caldrona_Lite's level_choice) -------------------------------------------------------------
    @property
    def sideways(self):
        """The two cards lie side by side; anything else is a list."""
        return self.asking == "join"

    def _offer(self, asking, name=None):
        a = self.app
        self.asking, self.host = asking, name
        a.screen = "level_choice"
        a.keys.clear()
        a.held_direction = None
        self.select(0)

    def select(self, choice):
        self.choice = choice
        if self.asking == "join":
            self._draw_cards()
        else:
            self.app.dialogue.draw_choice((f"Trade places with {OTHER[self.host]}", "Just looking in"), choice)

    def pick_at(self, x, y):
        """Which of the two a click is on, or None."""
        if self.asking == "join":
            return next((i for i in (0, 1) if CARD_X[i] <= x <= CARD_X[i] + CARD_W and CARD_Y <= y <= CARD_Y + CARD_H), None)
        return min(1, int((y - 410) // 42)) if 288 <= x <= 672 and 410 <= y < 495 else None

    def _draw_cards(self):
        """Who they are, and what each of them would bring, side by side."""
        a, c, d = self.app, self.app.canvas, self.app.dialogue
        c.delete(d.TAG)
        for i, name in enumerate((RANDO, LARVEL)):
            title, field, move, does = CARDS[name]
            x, y, chosen = CARD_X[i], CARD_Y, i == self.choice
            d._frame(x, y, x + CARD_W, y + CARD_H)
            c.create_rectangle(x + 24, y + 24, x + 160, y + 160, fill="#1e235f",
                               outline="#f7d58c" if chosen else "#63829a", width=3, tags=d.TAG)
            picture = d.portrait(*d.speaker_portraits[name.casefold()])
            if picture is not None:
                c.create_image(x + 92, y + 92, image=picture, tags=d.TAG)
            text = lambda tx, ty, words, colour, size, bold=False, **k: c.create_text(
                tx, ty, text=words, anchor="nw", fill=colour, font=d.font(size, bold), tags=d.TAG, **k)
            text(x + 176, y + 26, name.upper(), "#f7d58c" if chosen else "#ffffff", 27, True)
            text(x + 176, y + 62, title, "#80eaf5", 20)
            text(x + 176, y + 92, KNACK[name], "#c9cfdd", 18)
            for n, line in enumerate(field):
                text(x + 26, y + 176 + n * 25, line, "#ffffff", 17)
            text(x + 26, y + 238, move, "#f7d58c", 18, True)
            text(x + 26, y + 264, does, "#ffffff", 17)
            if chosen:
                c.create_rectangle(x - 3, y - 3, x + CARD_W + 3, y + CARD_H + 3, outline="#f7d58c", width=3, tags=d.TAG)
        d._frame(CARD_X[0], CARD_Y + CARD_H + 16, CARD_X[1] + CARD_W, CARD_Y + CARD_H + 62)
        c.create_text(480, CARD_Y + CARD_H + 39, text="LEFT / RIGHT  WHO COMES     ENTER / CROSS  ASK HIM     ESC / CIRCLE  NOT YET",
                      fill="#c9cfdd", font=d.font(16), tags=d.TAG)
        c.tag_raise(d.TAG)

    def decline(self):
        self.choice = None if self.asking == "join" else 1
        self.choose()

    def choose(self):
        a, asking, choice = self.app, self.asking, self.choice
        a.dialogue.clear()
        a.screen = "game"
        self.asking, self.choice = None, 0
        if asking == "trade":
            if choice == 0:
                self.trade(self.host)
            else:
                a._update_world()
            return
        if choice is None:
            self._settle()
            self.town._say(*NOT_YET, then=a.stage.release)
            return
        name = (RANDO, LARVEL)[choice]
        self._settle()
        self._joins(name, lambda: self.recruit(name))
        self.town._say(*PICKED[name], *welcome(a, name), then=a.stage.release)

    def _settle(self):
        """Larvel, who walked in, is one of the people in the room now."""
        self.app.stage.dismiss(LARVEL)
        if self.here(LARVEL) and LARVEL not in self.items:
            self._come(LARVEL)

    def _joins(self, name, recruit):
        """From where he stands, into line once everybody has had their say."""
        self._go(name)
        self.app.stage.join(name, SPOTS[name], "left" if name == LARVEL else "right", recruit)

    # --- who is in the party ------------------------------------------------------------------------------------
    def _fresh(self, name):
        return enlist(self.app.party, name, STATS[name], GEAR[name])

    def recruit(self, name):
        """He joins, and his things with him."""
        a = self.app
        person = self._fresh(name)
        before = len(a.party)
        a._recruit(person)
        own_what_is_worn(a.party, a.gear_inventory)
        if len(a.party) > before:
            play = getattr(a, "_play_ui_sfx", None)
            if play is not None:
                play("party-join", volume=.7)
        return person

    def swap(self, coming):
        """One comes and the other goes home, in the same place in the line. What the party gave whoever is
        leaving stays with the party; he puts his own things back on, if they're free, when he returns."""
        a = self.app
        leaving = next(p for p in a.party if p["name"] == OTHER[coming])
        place = a.party.index(leaving)
        rest = [p for p in a.party if p is not leaving]
        back = self.story.pop("brother_home", None)
        person = back or self._fresh(coming)
        level = max(p.get("level", 1) for p in a.party)
        if person["level"] < level:
            grow(person, person["level"], level)
            person["level"], person["xp"] = level, 0
        if back:
            person["equipment"] = {slot: item for slot, item in person["equipment"].items()
                                   if item and available_count(a.gear_inventory, rest, item)}
        person["hp"], person["mp"] = stat_value(person, "max_hp"), stat_value(person, "max_mp")
        person.pop("ailments", None)
        person["active"] = leaving.get("active", True)
        a.party[place] = person
        self.story["brother_home"] = leaving
        own_what_is_worn(a.party, a.gear_inventory)
        if a.field_leader == leaving["name"]:
            a.field_leader = "Retri"
        return person

    def trade(self, coming):
        """The one at the inn gets up, and the one with the party walks over and takes his place by the fire."""
        a, leaving = self.app, OTHER[coming]
        spot = next((a.stage._tile(x, y), way) for name, x, y, way in a.stage._line() if name == leaving)
        self._joins(coming, lambda: self.swap(coming))
        a.stage.bring(leaving, leaving, *spot)
        lines = TRADED[coming]

        def home():
            a.stage.dismiss(leaving)
            self._come(leaving)
            self.town._say(lines[-1], then=a._update_world)

        self.town._say(*lines[:-1], then=lambda: a.stage.walk({leaving: (SPOTS[leaving], FACING[leaving])},
                                                              lambda: a.stage.release(home), others="stay"))


CARD_W, CARD_H, CARD_Y = 380, 312, 62
CARD_X = (92, 488)
