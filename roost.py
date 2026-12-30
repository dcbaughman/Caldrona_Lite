"""The Roost: Nessa's stable, the courier line she keeps, and the birds the party comes to own.

The High Order used to send its couriers over the tops on Ramoa, from roost to roost, and Nessa's family kept
the birds. A bird goes home to any roost she has eaten at, if there is a lamp lit in it. When the Order left Windehus
it left the roosts as well, and nobody has written a riding license since.

    the pen        once the well is clear, the Dregs come by night for the birds in it. Nessa gives the party her
                   gran's lantern and sends them up the Drovers' Road, to light its three towers (drovers_road.py)
    the license    with the birds home, she opens the book again: a Riding License, and the whistle to go with it
    the counter    she sells a cream bird at once. The other colors find their own way in as more lamps are lit. Each
                   is given to one of the party to ride (roost_desk.py)
    the loan       one is all they need to buy: Nessa lends a cream one to everybody who hasn't their own (coat_of)
    the posts      a post by the road with a trough and a lamp. Any of them can be lit from the lantern, and somebody
                   with a bird can ride from one that is lit to any other (roost_board.py)

Nobody rides red but Emeric. riding.py is what happens in the saddle.

    cave_story["roost"]: {"stage", "birds": {coat: name}, "riders": {person: coat}, "mounted", "posts": [keys],
                          "told": [coats, and LOAN]}
"""
from dataclasses import dataclass, replace
import tkinter as tk

import brothers
from dialogue import DialogueLine
import drovers_map
import lamp_road_map
from item_slots import draw_item_slot
from roost_board import LineBoard
from roost_desk import Desk
import townsfolk
import windehus_rooms

TILE, SCALE = 16, 3
KEY = "roost"
STAGES = ("", "robbed", "freed", "licensed")     # what Nessa has asked of them, and how far they have got
LANTERN, LICENSE, WHISTLE, LAST_PAGE = "Roost Lantern", "Riding License", "Courier's Whistle", "Ledger's Last Page"
LENT, LOAN = "cream", "loan"                     # the coat of the ones she lends, and what she has told them of that
FRAMES, FRAME_SECONDS = 4, .13                   # a lit post's lamp: pictures 1 to 4. Picture 0 is dark


@dataclass(frozen=True)
class Coat:
    title: str
    price: int
    lamps: int                      # how many posts are lit before one of these finds its way in
    looks: str
    names: tuple
    arrives: str = ""               # what Nessa says of it then


COATS = {
    "cream": Coat("Cream", 1200, 0, "The valley's own. Steady, and always hungry.",
                  ("Biscuit", "Clover", "Dumpling", "Thimble", "Pudding")),
    "slate": Coat("Slate", 1500, 5, "Off the high tops. Looks like rain, and isn't.",
                  ("Pebble", "Drizzle", "Flint", "Smudge", "Thunder"),
                  "A slate one was standing in the yard this morning. Nobody's seen a slate down here since my gran. No faster than yours, mind. None of them are."),
    "moss": Coat("Moss", 1500, 6, "From the river woods. You could walk straight past her.",
                 ("Bracken", "Pickle", "Nettle", "Sorrel", "Fern"),
                 "And a moss one, out of the river woods. I'd only ever seen them in the book."),
    "dusk": Coat("Dusk", 2000, 8, "Nobody knows where they come from. Only when.",
                 ("Damson", "Vesper", "Juniper", "Bramble", "Plum"),
                 "Every lamp on the line's lit. And last night, a dusk one. She walked in as if she'd only been out for the day."),
}


@dataclass(frozen=True)
class Post:
    title: str
    place: str                      # "town", "fields", "towpath" or "drovers"
    tile: tuple                     # the post itself. Its trough is on the next tile to the right
    arrive: tuple                   # where somebody riding in gets down
    lit: str = ""                   # what they see as the lamp takes


POSTS = {
    "windehus": Post("Windehus", "town", (15, 34), (15, 35)),
    "chapel": Post("The Fallen Chapel", "fields", (15, 22), (15, 23),
                   "The light falls on the chapel's floor. For a moment every tile of it looks new."),
    "sunrest": Post("Sunrest Gate", "fields", (34, 15), (34, 16),
                    "Korward looks round at the light, and goes back to watching the road. He's smiling."),
    "landing": Post("The Towpath", "towpath", (70, 4), (70, 5), "The flame leans out over the river, and so does its reflection."),
    "stones": Post("The Boundary Stones", "towpath", (103, 4), (103, 5),
                   "Somewhere in under the trees, a very long way off, a green light answers it."),
    **{key: Post(title, "drovers", tile, (tile[0], tile[1] + 1)) for key, (title, tile) in drovers_map.POSTS.items()},
}
TOWERS = tuple(drovers_map.POSTS)

# --- the pen ------------------------------------------------------------------------------------------------------
ROAD_BY_THE_PEN = frozenset((x, y) for x in range(17, 23) for y in range(29, 38))      # and as far down as the lane
PEN_GATE = (31, 29)
# --- where she walks them: from the pen, along the lane to the yard's gate, and in at the doors ----------------------
AT_THE_PEN, HER_PLACE = (21, 33), (22, 33)
AT_THE_GATE = (12, 34)
BY_THE_GATE = ((11, 36), (12, 36), (13, 36), (14, 36))      # the party, in a row across the lane, where they can see in
DOORWAY, INSIDE = (5, 34), (6, 7)       # the doorway from the street, and where she is as they come in after her
LANE = 36
LONG_WALK = 4.0                         # seconds. It is a walk, and she takes it at one
NESSA = townsfolk.BY_KEY["shepherd"].name
ROBBED = (
    (NESSA, "Mind that gate. It's only the rope holding it up."),
    ("Retri", "What happened to it?"),
    (NESSA, "Men in moss green, last night, with a cart. Took two of my Ramoa. Button and Admiral. Left me the one that bites."),
    (NESSA, "She got two of them first. I found the end of a glove."),
    ("Temur", "Dregs. What would Dregs want with your birds?"),
    (NESSA, "Something heavy moved, somewhere steep. That's all a bird is to some people."),
    (NESSA, "They went west. There's a gate at the end of the field road that's been chained since before my gran was born, and the chain's cut."),
    ("Retri", "I came round that ridge from the west. Nobody ever told me there was a road over it."),
    (NESSA, "The Drovers' Road. The High Order ran its couriers along it, over the tops, and my family kept the roosts for them."),
    (NESSA, "Then one night the Order went. They didn't take the birds, and they didn't say why."),
    (NESSA, "A bird goes home to any roost she's eaten at, if there's a lamp lit in it. There are three towers up there, and not one lamp."),
    (NESSA, "Light them, and I don't care how many Dregs are holding the rope. They'll come home."),
    ("Retri", "I'm the lamplighter back home. Three more on my rounds won't hurt."),
)
LANTERN_LINE = f"Received the {LANTERN}. Somebody in Nessa's family has sat up with it every night for a hundred years. None of them could say why."
FIRST_LAMP = (
    (NESSA, "Any post on the line will take a light from it. Come over here, and I'll show you."),
    ("", "She opens the lamp by the yard and holds the lantern to it. Over in the pen, the one that bites lifts her head, and looks west."),
    (NESSA, "There. That's one."),
)
WAITING = {
    0: ((NESSA, "West end of the field road, where the chain's cut. You'll see their tracks. Three toes, and a lot of mud."),),
    1: ((NESSA, "One of the towers is lit. I can see it from the mill ridge. I've been up there four times."),),
    2: ((NESSA, "Two! The one that bites won't come away from the fence. She knows something."),),
    3: ((NESSA, "That's all three. I left the gate open."),),
    "home": ((NESSA, "They're in! All of them. I've counted twice, and I got a different number, and I don't care."),
             (NESSA, "Did you look inside the last tower? That's where they kept the book. My gran always said so.")),
}
HOME = (
    ("", "The hay pen is full. Birds that nobody in Windehus has ever seen are standing at the fence, waiting to be fed."),
    (NESSA, "They came down that road at a gallop with their tails up. Button had a chain in her beak, and there was a Dreg on the other end of it."),
    (NESSA, "His boot came off at the bridge. And then she turned round and went back up for you."),
    ("Retri", "And Admiral?"),
    (NESSA, "Walked in last. He had half a breastplate on, and he wouldn't let anybody take it off him but Wick."),
    ("Retri", "We found the dispatch ledger in the last tower. This is the bottom of the last page."),
    ("", "Nessa reads it twice. Then she folds it along its old crease, and gives it back."),
    (NESSA, "\"Put out the lamps.\" So that's who did it. It was us."),
    (NESSA, "And nobody ever sent to say we could light them again. So we've been sitting up with that lantern, waiting to be told."),
    (NESSA, "...Well. It's a bit late to ask now. Come with me. I want to show you something."),
)
THE_YARD = (
    (NESSA, "This is the yard. A courier's bird waits in here while the courier's in town."),
    ("Temur", "That's a high wall for something that can't fly."),
    (NESSA, "It used to be a low one. Then we got Admiral."),
    (NESSA, "There's never been a bird in it, all my life. I've swept it every week."),
    (NESSA, "Come on in. It's behind the counter."),
)
OPENS_THE_BOOK = (
    ("", "There is a card on the counter: LICENSES: SHUT. Nessa turns it over. The other side has never been in the sun."),
    (NESSA, "I'm the Roostwarden. I've never said it out loud before. It sounds all right."),
    (NESSA, "Retri. You carry things to people, and you take the long way round if the short one's wrong."),
    (NESSA, "So this is yours. Courier of the Roost. There hasn't been one in a hundred years."),
    ("", f"Received the {LICENSE}, and a {WHISTLE}."),
    (NESSA, "There's a cream Ramoa out back who's taken a shine to you. Mind your pockets. That little fleecebeak can smell a biscuit through leather."),
)
HOW_TO_RIDE = (
    (NESSA, "Blow the whistle out of doors and she'll come. In the town she'll wait for you in the yard."),
    ("", "Press R, or TRIANGLE, to get up or down. The whistle is also with the Story items."),
    (NESSA, "And any post with a lamp in it, she knows the way to. So will you."),
)
THE_LOAN = (
    (NESSA, "And the rest of you needn't stand there like that. I sent you for two and you brought me six. Nobody's walking."),
    ("Temur", "...One each?"),
    (NESSA, "One each. They're a loan, mind. They'll come to the same whistle, and take themselves home after."),
    (NESSA, "If anybody wants a color of their own, that's what the book's for. You buy her, and you say who she's for."),
)
AT_THE_COUNTER = (
    ("What can the line do for you?",), ("Yours is looking well. She's had my lunch.",),
    ("Somebody from Sunrest asked me if it's true. I said, go and look at the lamp.",),
)
WICK = {"robbed": ("They took Button. They took Admiral. They didn't take that one.", "I heard one of them yell. I hope it was the thumb."),
        "home": ("Admiral lets me sit on him now. He won't let anybody else. He's got a breastplate.",)}

# --- what a bird of theirs does when somebody comes up to her in the yard ---------------------------------------------
IN_THE_YARD = {"cream": "{name} goes through your pockets, and finds the one with the biscuit in it.",
               "slate": "{name} lets you lean on her. It's like leaning on a warm hill.",
               "moss": "{name} was behind you. She has been for a while.",
               "dusk": "{name} looks at you, and then at the sky, and then at you again."}
YARD = {"cream": ((10, 30), "right"), "slate": ((12, 29), "left"), "moss": ((12, 31), "left"), "dusk": ((10, 28), "right")}
STALLS = {"cream": 1, "slate": 4, "moss": 7, "dusk": 10}
LINE_BOARD = frozenset((x, 2) for x in (14, 15, 16))      # on The Roost's back wall


def fresh():
    return {"stage": "", "birds": {}, "riders": {}, "mounted": False, "posts": [], "told": []}


def state(app):
    """Where things stand. Until the pen is robbed nothing is written down, so there is nothing to change either."""
    story = app.cave_story.get(KEY)
    if story and "with" in story:
        app.cave_story[KEY] = story = everybody_rides(story)
    return story or fresh()


def everybody_rides(story):
    """A save from when only the leader rode, and "with" was the bird they were on."""
    coat = story["with"]
    return {**{key: value for key, value in story.items() if key != "with"}, "riders": {"Retri": coat} if coat is not None else {}}


def coat_of(app, name):
    """What this one rides: the bird they were given, or one of Nessa's."""
    return state(app)["riders"].get(name, LENT)


def rider_of(app, coat):
    """Who was given this one of theirs, or None if she keeps the yard."""
    return next((name for name, theirs in state(app)["riders"].items() if theirs == coat), None)


def valid_progress(story):
    if isinstance(story, dict) and "with" in story and "riders" not in story:
        story = everybody_rides(story)
    if not isinstance(story, dict) or set(story) != set(fresh()) or story["stage"] not in STAGES or type(story["mounted"]) is not bool:
        return False
    birds, riders, posts, told = story["birds"], story["riders"], story["posts"], story["told"]
    return (isinstance(birds, dict) and all(coat in COATS and isinstance(name, str) and name.strip() and len(name) <= Desk.LONGEST for coat, name in birds.items())
            and isinstance(riders, dict) and all(isinstance(who, str) and isinstance(coat, str) and coat in birds for who, coat in riders.items())
            and len(set(riders.values())) == len(riders) and (birds or not story["mounted"])
            and (not birds or story["stage"] == "licensed")
            and all(isinstance(keys, list) and all(isinstance(k, str) for k in keys) and len(set(keys)) == len(keys) for keys in (posts, told))
            and all(key in POSTS for key in posts) and all(coat in COATS or coat == LOAN for coat in told))


def licensed(app):
    return state(app)["stage"] == "licensed"


def quest(app):
    """Whether they are up there looking for the birds."""
    return state(app)["stage"] == "robbed"


def rideable(app):
    """Whether a bird goes where the party is standing."""
    if not app.in_town:
        return bool(app.outdoors)
    town = app.windehus
    return town.east.inside or town.road.inside or town.drovers.inside and town.drovers.under_the_sky(app._world_tile())


def wont_come(app):
    town = app.windehus
    if app.in_town and town.underground is None:
        return "She's in the yard by The Roost. Nobody gallops through Windehus." if town.room is None else "Not indoors."
    if app.in_town and town.hushwood.inside:
        return "You blow the whistle, and the trees keep it. She won't come past the stones."
    if app.in_town and town.headwaters.inside:
        return "You blow the whistle, and the falls take it off you. She wouldn't care for the stairs, either."
    if app.in_town and town.lamp_road.inside:
        return "Not here. You'd only wake her, and she'd come."
    if app.in_town and town.lake.inside:
        return "You get the whistle as far as your mouth. It doesn't seem the place."
    if app.in_town and town.glasshouse.inside:
        return "Not in the house. He has only just done the floor."
    return "The whistle goes a long way down, and comes back by itself."


class Roost:
    def __init__(self, app, assets):
        self.app, self.assets = app, assets
        self.art = {}
        self.lamps = []                 # [canvas item, its post, which picture] for the posts in sight in this place
        self.board, self.desk = LineBoard(self, assets / "mounts" / "roost"), Desk(self)
        self.field_items = {}           # {post: canvas item} for the ones out in the fields
        self.yard = {}                  # {tile: coat} for the birds standing in the yard
        self.stand_by = None            # what comes after a scene's walk
        self.leading = False            # Nessa is walking them somewhere, and is on the stage instead of on the street
        self.opening = False            # she is behind her counter, and about to open the book
        for key, post in POSTS.items():
            if post.place == "fields":
                self.field_items[key] = app.canvas.create_image(0, 0, image=self.picture("post-0"), anchor="nw", state="hidden", tags=("roost_field",))

    # --- pictures ----------------------------------------------------------------------------------------------------
    def picture(self, name):
        """A post ("post-<0..4>"), or one of the birds ("<coat>-<way>-<0..2>"), at the size of the screen."""
        if name not in self.art:
            head, rest = name.split("-", 1)
            path = self.assets / "mounts" / ("roost" if head == "post" else head) / (f"{name}.png" if head == "post" else f"{rest}.png")
            self.art[name] = self.app.canvas.on_grid(tk.PhotoImage(master=self.app.root, file=str(path)).zoom(SCALE))
        return self.art[name]

    # --- what they have done --------------------------------------------------------------------------------------------
    @property
    def story(self):
        return self.app.cave_story.setdefault(KEY, fresh())

    def lit(self, key):
        return key in state(self.app)["posts"]

    def towers_lit(self):
        return sum(self.lit(key) for key in TOWERS)

    def light(self, key):
        if not self.lit(key):
            self.story["posts"].append(key)
        for lamp in self.lamps:
            if lamp[1] == key:
                lamp[2] = -1
        if key in self.field_items:
            self.lamps.append([self.field_items[key], key, -1])

    def due(self):
        """The well is clear and Nessa can offer the rescue when spoken to."""
        a = self.app
        return not state(a)["stage"] and a.windehus.deep.progress["thanked"]

    def robbed(self):
        """Whether the pen stands broken open."""
        return (self.due() or quest(self.app)) and not self.full()

    def full(self):
        """Whether they have all come home, and brought their friends."""
        return state(self.app)["stage"] in ("freed", "licensed") or bool((self.app.cave_story.get("drovers") or {}).get("drover"))

    def errand(self):
        """What Nessa has them doing, for under the rest of what they are doing: out in the fields, and in the street."""
        stage = state(self.app)["stage"]
        if self.here() not in ("fields", "mill road", "town") or stage not in ("robbed", "freed"):
            return ""
        if stage == "freed":
            return "Take the last page home to Nessa"
        return "Look inside Last Roost, up on the Drovers' Road" if self.full() else "Follow the Drovers' Road, west of the fields"

    def for_sale(self):
        """The coats Nessa has in: there from the start, or home by now."""
        lamps = len(state(self.app)["posts"])
        return [coat for coat, kind in COATS.items() if lamps >= kind.lamps]

    def own(self, coat, name):
        """A bird of theirs. She goes to whoever leads if she is the first, and then to the next who hasn't one."""
        story = self.story
        story["birds"][coat] = name
        self.give(coat, next((who for who in self.aboard() if who not in story["riders"]), None))

    def aboard(self):
        """Everybody's name, leader first."""
        return [person["name"] for person in self.app._field_party()]

    def give(self, coat, who):
        """She is this one's to ride from now on, or nobody's. If somebody else had her they swap."""
        riders = self.story["riders"]
        had, before = riders.pop(who, None), rider_of(self.app, coat)
        if before is not None:
            del riders[before]
            if had is not None:
                riders[before] = had
        if who is not None:
            riders[who] = coat

    # --- saying things ----------------------------------------------------------------------------------------------------
    def say(self, *lines, then=None):
        a = self.app
        a.keys.clear()
        a.held_direction = None
        a.canvas.itemconfigure(a.interaction_hint, state="hidden")
        temur = any(person["name"] == "Temur" for person in a.party)
        a.dialogue.show([DialogueLine(*line) for line in brothers.spoken(a, lines) if line[0] != "Temur" or temur], on_complete=then)

    def _hold_up(self, item, tag="roost_gift"):
        """Something new, over the party's heads for a moment."""
        a = self.app
        cx, cy = a.world_camera
        draw_item_slot(a.canvas, (a.x - cx) * SCALE, (a.y - cy) * SCALE - 74, a.game_menu._supply_photo(item), tag, size=52)

    # --- the street -----------------------------------------------------------------------------------------------------------
    def on_street(self, tile):
        """Only greet returning rescuers here. Talking to Nessa starts the optional trip."""
        a = self.app
        if tile not in ROAD_BY_THE_PEN:
            return False
        if state(a)["stage"] == "freed":
            self._meet(self._hears_the_news)
            return True
        return False

    def _meet(self, then):
        """Nessa leaves off what she is doing, and comes along the fence to them."""
        a = self.app
        self._lead_out()
        a.stage.walk({a._field_party()[0]["name"]: (AT_THE_PEN, "right"), NESSA: (HER_PLACE, "left")}, then)

    def _lead_out(self):
        """Take Nessa off the street and put her on the stage, just where she was."""
        a = self.app
        was = a.windehus.step_out("shepherd")
        if was is not None:
            (x, y), way = was
            self.leading = True
            nessa = a.stage.bring(NESSA, townsfolk.sheet(self.assets, "shepherd"), (int(x // TILE), int(y // TILE)), way)
            nessa.x, nessa.y = x, y

    def _back_to_work(self):
        """And back again."""
        self.app.stage.dismiss(NESSA)
        self.leading = False
        self.app.windehus.step_in("shepherd")

    def _follow_her(self, tile, way, then, by, marks=()):
        """She goes there, by way of these tiles, and they go after her, each to a mark if there are any."""
        theirs = {name: (mark, "up") for name, mark in zip(self.aboard(), marks)}
        self.app.stage.walk({**theirs, NESSA: (tile, way)}, then, behind=NESSA, by=by, longest=LONG_WALK)

    def _look_at_the_gate(self):
        """What she is talking about, and then her."""
        a = self.app
        gate = a._center_camera((PEN_GATE[0] - 1.5) * TILE, (PEN_GATE[1] + 2.5) * TILE)
        back = lambda: a.stage.look("home", lambda: self.say(*ROBBED[2:], then=self._lantern), seconds=.8)
        a.stage.look(gate, lambda: self.say(*ROBBED[:2], then=back), seconds=.8)

    def _lantern(self):
        a = self.app
        self.story["stage"] = "robbed"
        self._hold_up(LANTERN)
        play = getattr(a, "_play_ui_sfx", None)
        if play is not None:
            play("relic-found", volume=.65)
        else:
            a._play_sfx(a.windehus.gates.turn_sound, volume=.4)
        self.say(("", LANTERN_LINE), then=self._first_lamp)

    def _first_lamp(self):
        a = self.app
        a.canvas.delete("roost_gift")
        spot = POSTS["windehus"].arrive
        speak, light, last = FIRST_LAMP

        def lamp():
            self.light("windehus")
            a._play_sfx(a.riding.chirp, volume=.4)
            self.say(light, then=lambda: (a.stage.turn(NESSA, "right"), self.say(last, then=goes_back)))

        def goes_back():
            a.stage.walk({NESSA: (HER_PLACE, "left")}, lambda: (self._back_to_work(), a.stage.release()), others="stay")

        self.say(speak, then=lambda: self._follow_her(spot, "up", lamp, ((AT_THE_PEN[0], spot[1]),)))

    # --- the last page, and in at the doors -----------------------------------------------------------------------------------
    def _hears_the_news(self):
        self.say(*HOME, then=lambda: self._follow_her(AT_THE_GATE, "down", self._shows_the_yard,
                                                           ((AT_THE_PEN[0], LANE), (BY_THE_GATE[-1][0] + 1, LANE), (AT_THE_GATE[0], LANE - 1)), BY_THE_GATE))

    def _shows_the_yard(self):
        self.say(*THE_YARD, then=lambda: self._follow_her(DOORWAY, "up", self._after_her, ((AT_THE_GATE[0], LANE - 1), (DOORWAY[0], LANE - 1))))

    def _after_her(self):
        """She has gone in. So do they."""
        a = self.app
        a.stage.dismiss(NESSA)
        a.stage.walk({a._field_party()[0]["name"]: (DOORWAY, "up")}, self._come_inside)

    def _come_inside(self):
        """She goes on ahead, past the stalls and round behind her counter, and they come up to the front of it."""
        a, spots = self.app, windehus_rooms.ROOMS["roost"].npc_spots
        a.windehus.enter_room("roost", DOORWAY)
        if self.leading:
            a.stage.bring(NESSA, townsfolk.sheet(self.assets, "shepherd"), INSIDE, "up")
        a.stage.walk({NESSA: (spots["roostwarden"], "down"), a._field_party()[0]["name"]: (spots["customer"], "up")}, self._opens_the_book,
                     behind=NESSA, wait=1, longest=LONG_WALK)

    def _opens_the_book(self):
        self.opening = True
        self._back_to_work()
        self.say(*OPENS_THE_BOOK[:-1], then=self._license)

    def _license(self):
        a = self.app
        self.story["stage"], self.opening = "licensed", False
        self._hold_up(LICENSE)
        a._play_sfx(a.riding.whistle, volume=.45)

        def after():
            a.canvas.delete("roost_gift")
            a.stage.release(then=self.desk.open)

        self.say(OPENS_THE_BOOK[-1], then=after)

    # --- Nessa -------------------------------------------------------------------------------------------------------------------
    def folk(self, people, where):
        """The townspeople of a place, with Nessa where she is these days: by the pen till she opens the book again,
        and behind her counter from then on. Whoever has walked up the lamp road in their sleep isn't in it."""
        away = lamp_road_map.away(self.app.cave_story)
        people = [person for person in people if person.name not in away]
        behind = licensed(self.app)
        out = [person for person in people if person.key != "shepherd" or not behind and not self.leading]
        if where == "roost" and (behind or self.opening):
            nessa = next((p for p in townsfolk.arrived(self.assets, townsfolk.STREET) if p.key == "shepherd"), None)
            if nessa:
                out.append(replace(nessa, where="roost", tile=windehus_rooms.ROOMS["roost"].npc_spots["roostwarden"], facing="down"))
        return out

    def talk(self, person, turn_back):
        """Nessa and Wick, once it is about the birds. True if they had something to say."""
        a = self.app
        stage = state(a)["stage"]
        if person.key == "child" and (self.robbed() or self.full()):
            self.say(*((person.name, line) for line in WICK["robbed" if self.robbed() else "home"]), then=turn_back)
            return True
        if person.key != "shepherd" or not stage and not self.due():
            return False
        if self.due():
            self._meet(self._look_at_the_gate)
        elif stage == "robbed":
            self.say(*WAITING["home" if self.full() else self.towers_lit()], then=turn_back)
        elif stage == "freed":
            self._meet(self._hears_the_news)
        else:
            self._at_the_counter(turn_back)
        return True

    def _at_the_counter(self, turn_back):
        story = self.story
        new = [coat for coat in self.for_sale() if COATS[coat].arrives and coat not in story["told"]]
        if new:
            story["told"] += new
            lines = [(NESSA, COATS[coat].arrives) for coat in new]
        else:
            lines = [(NESSA, line) for line in AT_THE_COUNTER[len(story["posts"]) % len(AT_THE_COUNTER)]]
        lines += self._the_loan()                                # for whoever bought one before she'd thought of it

        def open_book():
            turn_back()
            self.desk.open()

        self.say(*lines, then=open_book)

    @staticmethod
    def titles():
        return {key: post.title for key, post in POSTS.items()}

    def bought_first(self):
        self.say(*HOW_TO_RIDE, *self._the_loan())

    def _the_loan(self):
        """What she says to the rest of them, once."""
        told = self.story["told"]
        if LOAN in told or not self.story["birds"] or len(self.aboard()) < 2:
            return ()
        told.append(LOAN)
        return THE_LOAN

    # --- the birds about the place --------------------------------------------------------------------------------------------------
    def town_things(self, room):
        """[(foot, left, [(picture, x, y)])] for WindehusTown: the post, and the birds in the yard or in the stalls."""
        self.yard = {}
        story = state(self.app)
        if room is None:
            x, y = POSTS["windehus"].tile
            out = [((y + 1) * TILE, x * TILE, [(f"roost-post-{int(self.lit('windehus'))}", x * TILE, (y + 1) * TILE - 34)])]
            for coat in story["birds"]:
                (x, y), way = YARD[coat]
                self.yard[x, y] = self.yard[x + 1, y] = coat
                out.append(((y + 1) * TILE, x * TILE, [(f"roost-{coat}-{way}-0", x * TILE, (y + 1) * TILE - 32)]))
            return out
        if room.name != "roost":
            return []
        out = []
        if licensed(self.app):
            for coat in self.for_sale():
                if coat not in story["birds"]:
                    x = STALLS[coat]
                    out.append((5 * TILE - 1, x * TILE, [(f"roost-{coat}-down-0", x * TILE + 5, 5 * TILE - 37)]))
        lamps = windehus_rooms.LINE_LAMPS
        for key in story["posts"]:
            x, y = lamps[key]
            out.append((TILE, x, [("line-lamp", 14 * TILE + x - 2, TILE + y - 2)]))
        return out

    def in_the_way(self, tile):
        """Whether one of their birds is standing there, in the yard."""
        a = self.app
        return a.in_town and a.windehus.underground is None and a.windehus.room is None and tile in self.yard

    # --- the posts --------------------------------------------------------------------------------------------------------------------
    def here(self):
        """The part of the world the party is in, as POSTS names it."""
        a, town = self.app, self.app.windehus
        if not a.in_town:
            return "fields" if a.outdoors else None
        return ("towpath" if town.east.inside else "drovers" if town.drovers.inside else "mill road" if town.road.inside else
                "town" if town.underground is None and town.room is None else None)

    def post_at(self, tile):
        place = self.here()
        return next((key for key, post in POSTS.items() if post.place == place and tile in (post.tile, (post.tile[0] + 1, post.tile[1]))), None)

    def blocks(self, tile):
        """In the fields, where nothing else knows about them."""
        return self.post_at(tile) is not None

    @staticmethod
    def tiles(place):
        return frozenset((post.tile[0] + i, post.tile[1]) for post in POSTS.values() if post.place == place for i in (0, 1))

    def stand_in(self, level, place):
        """The posts of a level, for its _stand()."""
        self.lamps = []
        for key, post in POSTS.items():
            if post.place == place:
                x, foot = post.tile[0] * TILE, (post.tile[1] + 1) * TILE
                item = level._image(self.picture(f"post-{int(self.lit(key))}"), x, foot, "sw")
                self.lamps.append([item, key, -1])
                yield foot, item

    def placed(self, item, name):
        """WindehusTown has put one of town_things() on the street."""
        if name.startswith("roost-post-"):
            self.lamps = [[item, "windehus", -1]]

    def render(self, camera):
        """The ones in the fields. Run once the party has been drawn."""
        a, c = self.app, self.app.canvas
        if self.here() != "fields":
            c.itemconfigure("roost_field", state="hidden")
            return
        cx, cy = camera
        for key, item in self.field_items.items():
            (x, y), foot = POSTS[key].tile, (POSTS[key].tile[1] + 1) * TILE
            c.coords(item, (x * TILE - cx) * SCALE, (foot - 34 - cy) * SCALE)
            c.itemconfigure(item, state="normal", image=self.picture("post-0") if not self.lit(key) else c.itemcget(item, "image"))
            c.tag_lower(item, "world_party")                 # over the fence behind it, and under everybody
            if not any(lamp[1] == key for lamp in self.lamps):
                self.lamps.append([item, key, -1])

    def cover_walkers(self):
        """In the fields: whoever stands close behind a post goes under it."""
        a = self.app
        if self.here() != "fields":
            return
        for key, item in self.field_items.items():
            x, y = POSTS[key].tile
            left, foot = x * TILE, (y + 1) * TILE
            for wx, wy, walker in sorted(a.field_walkers, key=lambda w: -w[1]):
                if left - 24 < wx < left + 56 and foot - 46 < wy + TILE / 2 < foot:
                    a.canvas.tag_lower(walker, item)

    def animate(self, now):
        frame = int(now / FRAME_SECONDS) % FRAMES
        for lamp in self.lamps:
            item, key, shown = lamp
            if self.lit(key) and frame != shown:
                lamp[2] = frame
                self.app.canvas.itemconfigure(item, image=self.picture(f"post-{1 + frame}"))

    def hint(self, tile):
        a = self.app
        if self.in_the_way(tile):
            return "PET"
        if a.in_town and a.windehus.room is not None and a.windehus.underground is None:
            return "INSPECT" if a.windehus.room.name == "roost" and tile in LINE_BOARD else None
        key = self.post_at(tile)
        if key is None:
            return None
        if not self.lit(key):
            return "LIGHT" if state(a)["stage"] else "INSPECT"
        return "RIDE" if licensed(a) and state(a)["birds"] else "INSPECT"

    def interact(self):
        """A post, a bird of theirs, or the board on the wall. True if it was one of those."""
        a, tile = self.app, self.app._facing_tile()
        if self.in_the_way(tile):
            coat = self.yard[tile]
            a._play_sfx(a.riding.chirp, volume=.45)
            self.say(("", IN_THE_YARD[coat].format(name=state(a)["birds"][coat])))
            return True
        if a.in_town and a.windehus.underground is None and a.windehus.room is not None:
            if a.windehus.room.name == "roost" and tile in LINE_BOARD:
                self.board.open("windehus", looking=True)
                return True
            return False
        key = self.post_at(tile)
        if key is None:
            return False
        if self.lit(key):
            if licensed(a) and state(a)["birds"]:
                self.board.open(key)
            else:
                self.say(("", f"The lamp is lit, and there's corn in the trough. {POSTS[key].title} is on the line again."))
        elif not state(a)["stage"]:
            self.say(("", "A post, with a trough beside it. There's a lamp on the post, long dark, and a curled horn burned into the wood."))
        else:
            self.light_post(key)
        return True

    def light_post(self, key):
        """A light from the lantern. A tower's lamp is another matter: drovers_road.py sees to those."""
        a = self.app
        if a.windehus.drovers.inside:
            a.windehus.drovers.at_a_dark_post(key)
            return
        self.light(key)
        a._play_sfx(a.riding.chirp, volume=.45)
        waiting = [coat for coat, kind in COATS.items() if kind.lamps == len(state(a)["posts"]) and kind.arrives]
        lines = [("", f"The wick takes. {POSTS[key].title} is on the line again."), ("", POSTS[key].lit)]
        if waiting and licensed(a):
            lines.append(("", "Off in the hills, something answers it. It sounds like a sheep that has had an idea."))
        self.say(*lines)

    # --- from post to post -----------------------------------------------------------------------------------------------------------------
    def go_to(self, key):
        """Set the party down beside a post, wherever in the world they were."""
        a, town, post = self.app, self.app.windehus, POSTS[key]
        if town.underground:
            town.underground.leave()
        x, y = post.arrive
        if post.place == "town":
            town._clear()
            town.enter()
            a.x, a.y, a.direction = (x + .5) * TILE, (y + .5) * TILE, "down"
            a._update_world(force=True)
        elif post.place == "fields":
            town.leave(post.arrive, "down")
        else:
            level = town.east if post.place == "towpath" else town.drovers
            town._go_under(lambda: level.arrive(x, y, "down"), town=False)
        a.riding.arrived()
