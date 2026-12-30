"""The Hushwood: the forbidden forest past the towpath's boundary stones, along the river upriver.

Nobody from Windehus goes in. The Dregs went through on the water, and the bank is the only road
that follows them, so Retri and Temur walk it. West to east, which is upriver:
    the threshold    two more boundary stones, and the quiet comes down; they go on anyway
    the slope        the path drops through the trees toward the water
    the glade        moss by the river, a fallen trunk, a shrine: Retri and Temur stop for breath
    the narrows      the path climbs away from the water between close trunks
    the ward-post    a clearing run down to the bank, scorched black round an Order ward-post with
                     its glass head cracked through; an enchanter's skiff stove in at the water;
                     Seren, of the High Order, who set the ward last night and felt the stone break it
    the thorns       black thorn grown right across the path in a night, between two old boundary stones
With Seren along, the thorns listen, and somebody answers; then back at the glade it gets dark
(thorn_song.py has the words). Once Temur has Odra's flute and the five notes for it, he plays them to
the thorn (asking()), it goes back into the ground, and the path is open for good: on up beside the
river, to the Headwaters (headwaters.py). No monsters come this far.

MAP draws it one character a tile, WIDTH x HEIGHT, from the top-left:
    T  trees            ,  the path           <  the way back to the towpath
    g  moss, open       z  scorched ground    ~  the river          k  a muddy bank
    Y  a boundary stone h  the shrine         l  the fallen trunk   O  the ward-post
    K  Seren's skiff    x  black thorn        d  the path on, past the thorns
prepare_hushwood.py paints it (assets/hushwood). test_hushwood.py plays it through.
"""
from math import sin
import time

import brothers
from dialogue import DialogueLine
import odras_flute
from recruits import enlist, own_what_is_worn, welcome
from spillway import Underground
from stats import SEREN, restore_party
import thorn_song

TILE = 16
FRAMES = 6
TAG = "hushwood"

MAP = (
    "TTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTT",
    "TTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTT",
    "TTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTT",
    "TTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTT",
    "TTTTTTYTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTT",
    "T,,,,,,,,,,,,,,,TTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTT",
    "<,,,,,,,,,,,,,,,,,,TTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTYxxTT",
    "T,,,,,,,,,,,,,,,,,,,,,TTTTTTTTTTTgggggggggTTTTTTTTTTT,,,,,TTggggggggggggTT,,,,,,,,,,,,xxdd",
    "TTTTTTYTTTTTTTTT,,,,,,,,,TTTTTggghgggggggggggTTTT,,,,,,,,,gggggggggggggggg,,,,,,,,,,,,xxdd",
    "TTTTTTTTTTTTTTTTTTT,,,,,,,,,,gggggggggggggggg,,,,,,,,TTTTTggggggzzzzzggggg,,,,,,,,,,,,xxdd",
    "TTTTTTTTTTTTTTTTTTTTTT,,,,,,,ggggggglllgggggg,,,,TTTTTTTTTgggggzzzOzzzggggTTTTTTTTTTTYxxTT",
    "TTTTTTTTTTTTTTTTTTTTTTTTT,,,,,gggggggggggggggTTTTTTTTTTTTTTgggggzzzzzggggTTTTTTTTTTTTTTTTT",
    "TTTTTTTTTTTTTTTTTTTTTTTTTTTTTTkkgggggggggggkkTTTTTTTTTTTTTkkkggggggggKKkkkTTTTTTTTTTTTTTTT",
    "kkkkkkkkkkkkkkkkkkTTTTTTTTTTkk~~~~~~~~~~~~~~~kTTTTTTTTTTTkk~~~~~~~~~~~~~~kkkTTTTTTTTTTkkkk",
    "~~~~~~~~~~~~~~~~~~kkkkkkkkkk~~~~~~~~~~~~~~~~~~kkkkkkkkkkk~~~~~~~~~~~~~~~~~~~kkkkkkkkkk~~~~",
    "~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~",
    "~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~",
    "~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~",
    "~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~",
    "~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~",
    "~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~",
    "TTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTT",
    "TTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTT",
    "TTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTT",
)
WIDTH, HEIGHT = len(MAP[0]), len(MAP)
WALKED = ",gz"                   # what the party walks on
WET = "~"                        # where the water moves
LEAD = 22                        # the camera looks this far (px) below the party, toward the water
NAME = "Seren"
OBJECTIVE = "Follow the red Call Stone upriver, with Seren"


def marks(mark):
    return frozenset((x, y) for y, row in enumerate(MAP) for x, m in enumerate(row) if m == mark)


def at(x, y):
    return MAP[y][x] if 0 <= x < WIDTH and 0 <= y < HEIGHT else "T"


def one(mark):
    (tile,) = marks(mark)
    return tile


WAY_BACK = one("<")                       # stepping onto it walks back out to the towpath
ARRIVAL = (WAY_BACK[0] + 2, WAY_BACK[1])   # two steps in, so whoever follows has room behind
STONES = tuple(sorted(marks("Y")))
OLD_STONES = tuple(tile for tile in STONES if tile[0] > WIDTH // 2)      # the two the thorn has grown between
SHRINE = one("h")
LOG = tuple(sorted(marks("l")))
POST = one("O")
SKIFF = tuple(sorted(marks("K")))
THORNS = marks("x")
BEYOND = marks("d")                         # the path past it
WAY_UP = tuple(sorted(t for t in BEYOND if t[0] == WIDTH - 1))      # and stepping onto these goes on up it, to the Headwaters
SEREN_AT = (POST[0] - 1, POST[1])           # where she stands, by the post, till she joins
REST_AT = min(x for x, _ in marks("g"))     # the first step onto the glade's moss
MEET_AT = 58                                # into the ward-post's clearing
MEET_MARK = (SEREN_AT[0] - 3, SEREN_AT[1])   # as near as she lets anybody come
SEATS = tuple((x, LOG[0][1] + 1) for x in sorted(tile[0] for tile in LOG))      # along the trunk, looking at the river
GLADE = frozenset(t for t in marks("g") if t[0] < 50)
CLEARING = frozenset(t for t in marks("g") | marks("z") if t[0] >= 50)
RESUME = (SHRINE[0], SHRINE[1] + 1)          # a save made here that no longer fits the map wakes by the shrine
HEARD_FROM = min(x for x, _ in THORNS) - 2   # right up at the thorn
BY_THE_LOG = 41                             # coming back west through the glade, beside the log
SHUT_SECONDS = .9                           # the view closing over, or opening again
DARK_SECONDS = 1.1                          # and how long it stays shut
NIGHT = "hushwood_night"
# The asking: when each of the five notes is played, how long the thorn takes going down after the last, when the
# mountain answers, and how long it is all given. In seconds.
NOTE_AT = (0.3, 2.5, 4.7, 6.9, 9.1)
SINK_SECONDS, ECHO_AT, ANSWER_AT, ASKED = 3.0, 12.3, 13.4, 16.6
SINKS, LEAF_STAGES = 9, 3                   # as many pictures of each as prepare_hushwood.py draws
MOTES, MOTE = 46, "hushwood_mote"           # the blue it lets go of at the fourth
MOTE_INKS = ("#5aa0dc", "#8cc8f0", "#b4e1ff")
# The lamps in night-ridge.png, native px (prepare_night_ridge.py paints the posts and the trail for them).
LAMP_POSTS = ((92, 41), (127, 37))
GREEN_WALK = ((120, 63), (292, 75))
GREEN_SPEED = 4.5                           # px a second, slow and even


def floor():
    """Every tile the party can stand on. (The way back is a way out, not a place to stand.)"""
    return frozenset((x, y) for y, row in enumerate(MAP) for x, m in enumerate(row) if m in WALKED)


def strips(rows=3, columns=16):
    """Boxes of tiles round the moving water: (left, top, right, bottom)."""
    for top in range(0, HEIGHT, rows):
        bottom = min(top + rows, HEIGHT)
        wet = {x for y in range(top, bottom) for x in range(WIDTH) if at(x, y) in WET}
        for left in range(0, WIDTH, columns):
            here = [x for x in wet if left <= x < left + columns]
            if here:
                yield min(here), top, max(here) + 1, bottom


def fresh_progress():
    return {"entered": False, "rested": False, "met": False, "seren": ""}


def valid_progress(p):
    return (isinstance(p, dict) and set(p) == set(fresh_progress())
            and all(type(p[k]) is bool for k in ("entered", "rested", "met"))
            and p["seren"] in ("", "waiting", "joined")
            and (p["seren"] == "" or p["met"]) and (not p["met"] or p["rested"]) and (not p["rested"] or p["entered"]))


def recruit(app):
    """Seren joins: at the party's level, bound to nothing any more, in the High Order's mantle with a starglass rod."""
    seren = enlist(app.party, NAME, SEREN, {"weapon": "starglass_rod", "armor": "order_mantle"})
    before = len(app.party)
    app._recruit(seren)
    own_what_is_worn(app.party, app.gear_inventory)
    if len(app.party) > before:
        play = getattr(app, "_play_ui_sfx", None)
        if play is not None:
            play("party-join", volume=.7)
    return seren


class Hushwood(Underground):
    """The forest as one baked picture with the river moving, played like a level of the town's (the
    party counts as in town the whole way, so nothing attacks it here, for now)."""

    title, tag = "The Hushwood", TAG

    def __init__(self, app, assets, scale):
        super().__init__(app, assets / "hushwood", scale, lambda: ((), ()), size=(WIDTH, HEIGHT), floor=floor(),
                         strips=strips(), lamps=())
        self.rumble = assets / "audio" / "selvar-rumble.wav"
        self.dread = assets / "audio" / "dark-spillway-of-light.mp3"   # when the chip wakes
        self.shrine_item = None
        self.seren_item = None
        self.seren_frames = None
        self.choice = 0
        self.thorn_rows = []           # (canvas item, row)
        self.glow = None               # the chip, alight
        self.held_flute = None         # Odra's flute, at Temur's mouth
        self.glow_root = None          # the light in the ground under the thorn, during the asking
        self.old_stones = []           # the canvas items of OLD_STONES
        self.playing = None            # [when the asking began, notes played, what the thorn looks like, answered]
        self.water_sound = None        # the river, by itself, while the music is out
        self.quiet = {name: assets / "audio" / f"{name}.wav" for name in ("river-quiet", "mountain-answer")}
        self.notes = [assets / "audio" / f"flute-{word}.wav" for word in odras_flute.NOTES]
        self.shutter = None            # [when, seconds shut before it moves, 1 closing or -1 opening, what next]
        self.night = None              # the ridge after dark: {"lamps": [(item, phase)], "green": item or None, ...}

    @property
    def story(self):
        return self.app.cave_story

    @property
    def progress(self):
        if not valid_progress(self.story.get("hushwood")):
            self.story["hushwood"] = fresh_progress()
        return self.story["hushwood"]

    def with_seren(self):
        return any(p["name"] == NAME for p in self.app.party)

    def with_temur(self):
        return any(p["name"] == "Temur" for p in self.app.party)

    def location(self):
        return "The Hushwood"

    @property
    def thorn_open(self):
        return bool(self.story.get(odras_flute.OPEN))

    def objective(self):
        p = self.progress
        if p["seren"] == "joined":
            return thorn_song.objective(self.story, OBJECTIVE)
        if p["met"]:
            return "Talk to Seren by the broken ward-post"
        return "Follow the river through the Hushwood"

    def focus(self, x, y):
        return x, y + LEAD

    def walkable(self, px, py):
        tile = int(px // TILE), int(py // TILE)
        return tile in self.floor and not (tile == SEREN_AT and self.seren_item is not None)

    # --- coming and going ------------------------------------------------------------------------
    def enter(self):
        self.arrive(*ARRIVAL, "right")
        if not self.progress["entered"]:
            self.progress["entered"] = True
            self._threshold()

    def exit_at(self, tile):
        return tile == WAY_BACK or self.thorn_open and tile in WAY_UP

    def arrive(self, x, y, direction):
        self.floor = floor() | (THORNS | BEYOND if self.thorn_open else frozenset())
        super().arrive(x, y, direction)

    def leave(self):
        super().leave()
        self._hush()
        self.app.canvas.delete(MOTE)
        self.playing = self.glow_root = None
        self.shrine_item = self.seren_item = self.glow = None
        self.shutter = self.night = None
        self.app.canvas.delete(NIGHT)

    # --- what stands here --------------------------------------------------------------------------
    def _stand(self):
        a = self.app
        self.old_stones = []
        for x, y in STONES:
            old = (x, y) in OLD_STONES
            item = self._image(self.scaled("boundary-lit-2" if old and self.thorn_open else "boundary"), (x + .5) * TILE, (y + 1) * TILE, "s")
            if old:
                self.old_stones.append(item)
            yield (y + 1) * TILE, item
        x, y = POST
        yield (y + 1) * TILE, self._image(self.scaled("ward-post"), (x + .5) * TILE, (y + 1) * TILE, "s")
        x0, y0 = LOG[0]
        yield (y0 + 1) * TILE, self._image(self.scaled("log"), (x0 + len(LOG) / 2) * TILE, (y0 + 1) * TILE, "s")
        x0, y0 = SKIFF[0]
        yield (y0 + 1) * TILE, self._image(self.scaled("skiff"), (x0 + len(SKIFF) / 2) * TILE, (y0 + 1) * TILE - 2, "s")
        left = min(x for x, _ in THORNS)
        self.thorn_rows = []
        for n, row in enumerate([] if self.thorn_open else sorted({y for _, y in THORNS})):
            item = self._image(self.scaled(f"thorns-{n % 5}"), (left + 1) * TILE, (row + 1) * TILE + 2, "s")
            self.thorn_rows.append((item, row))
            yield (row + 1) * TILE, item
        x, y = SHRINE
        self.shrine_item = self._image(a.save_sphere_frames[0], (x + .5) * TILE, (y + .5) * TILE, "center")
        a.canvas.addtag_withtag("save_sphere", self.shrine_item)
        yield (y + 1) * TILE, self.shrine_item
        self.seren_item = None
        if self.progress["seren"] != "joined" and not self.with_seren():
            if self.seren_frames is None:
                self.seren_frames = a._load_player(NAME)
            x, y = SEREN_AT
            facing = "left" if self.progress["met"] else "down"
            self.seren_item = self._image(self.seren_frames[facing][0], (x + .5) * TILE, (y + 1) * TILE, "s")
            yield (y + 1) * TILE, self.seren_item

    # --- scenes ----------------------------------------------------------------------------------------
    def say(self, *lines, then=None):
        """Show (speaker, text) lines. Temur's and Seren's are left out while they're elsewhere, and so are
        whatever the brothers would have said (brothers.py) if they're not in the line."""
        a = self.app
        a.keys.clear()
        a.held_direction = None
        a.canvas.itemconfigure(a.interaction_hint, state="hidden")
        keep = lambda who: (who != "Temur" or self.with_temur()) and (who != NAME or self.seren_item is not None
                                                                      or self.with_seren())
        a.dialogue.show([DialogueLine(*line) for line in brothers.spoken(a, lines) if keep(line[0])], on_complete=then)

    def _threshold(self):
        self.say(("", "Past the boundary stones the trees close overhead. The river's roar drops to a murmur, then to nothing at all."),
                 ("Temur", "...Listen. No birds."),
                 ("Rando", "I talk when I'm nervous. I'd like it noted that I'm not talking."),
                 ("Larvel", "Ground's soft. Roots go down a long way here. Something's kept them watered."),
                 ("Retri", "The stone said walk quiet. I'm starting to see why."),
                 ("Temur", "My grandfather used to say the Hushwood listens. Nobody ever told me what for."),
                 ("Retri", "The Dregs went through here on the water. The bank's the only road that follows them."),
                 ("Temur", "Then there's no other way round."),
                 ("Retri", "No. So we keep moving, and we keep our voices down."))

    def on_step(self, tile):
        """Start whatever this step walks into. True if it did."""
        p = self.progress
        if tile[0] >= REST_AT and tile in GLADE and not p["rested"]:
            p["rested"] = True
            self.rest()
            return True
        if tile[0] >= MEET_AT and p["rested"] and not p["met"]:
            p["met"] = True
            self.meet()
            return True
        if tile[0] >= HEARD_FROM and p["seren"] == "joined" and not self.story.get("thorns_answered"):
            self.at_the_thorn()
            return True
        if tile[0] >= HEARD_FROM and self.can_ask():
            self.asking()
            return True
        if tile[0] >= WIDTH - 3 and self.thorn_open and not self.story.get("headwaters_seen"):
            self.look_up_the_river()
            return True
        if (tile in GLADE and tile[0] <= BY_THE_LOG and self.story.get("thorns_answered")
                and not self.story.get("glade_truth")):
            self.by_the_log()
            return True
        return False

    def rest(self):
        """In the glade, Retri and Temur stop for breath, and say what they haven't."""
        self.say(("", "The trees open onto a glade by the water. A fallen trunk lies across the moss, as good as any bench."),
                 then=lambda: self._sit(self._rest))

    def _sit(self, then):
        """Everybody to a place along the trunk, whichever way they came into the glade."""
        party = [person["name"] for person in self.app._field_party()]
        order = [name for name in ("Retri", "Temur", NAME) if name in party] + [name for name in party if name not in ("Retri", "Temur", NAME)]
        self.app.stage.walk({name: (seat, "down") for name, seat in zip(order, SEATS)}, then)

    def _rest(self):
        wrote = self.story.get("ridge_letter")
        self.say(
                 ("Retri", "Five minutes. Nothing's followed us, and my legs have opinions."),
                 ("Temur", "...Can I tell you something stupid?"),
                 ("Retri", "We're sitting in a forest nobody walks out of. Go on."),
                 ("Temur", "I didn't go up to that cave for the weathering logs. Not really. Years I've been a journeyman, and every rubbing I bring home, my father calls it clean work. Clean. Never good."),
                 ("Temur", "Half the stones in the square are his. Everybody knows his hand. I thought if I found something up there nobody else had, they'd stop calling me the miller's boy."),
                 ("Retri", "So you went in alone."),
                 ("Temur", "And you had to come in after me. Some master's mark that turned out to be."),
                 ("Retri", "You saw the cuts before anyone did. And your father read your rubbing like it was the last word on it. I was there."),
                 ("Temur", "...He did, didn't he."),
                 ("Temur", "What about you? You keep saying you're going home. What's there?"),
                 ("Retri", "A village up on the ridge. Lamps on poles all down the trail, and Branto, who keeps them lit and grumbles the whole time."),
                 ("Retri", "And Ena. She was still up on the ridge when the cave came down. I lit the lamps so she'd find her way. Branto wrote. She hasn't come down.") if wrote else
                 ("Retri", "And Ena. She was still up on the ridge when the cave came down. The last thing Branto asked me was to light the lamps so she'd find her way. I never saw if she did."),
                 ("Temur", "Then why are you still here? You could've gone back over the pass days ago."),
                 ("Retri", "Because if this mountain wakes, there won't be a pass. And because you'd have come in here alone."),
                 ("Temur", "...Probably."),
                 ("Retri", "So. We find the stone, we stop whoever's carrying it, and then I go home and find Ena, and tell her about the miller's boy who wasn't.") if wrote else
                 ("Retri", "So. We find the stone, we stop whoever's carrying it, and then I go home and tell Ena about the miller's boy who wasn't."),
                 ("Temur", "Deal. On your feet, courier."),
                 ("Rando", "I wasn't listening. I'd like that noted as well."),
                 ("Larvel", "Good clean work's nothing to be sorry for. I'd hire you."), then=self.app.stage.release)

    def meet(self):
        """The ward-post's clearing: Seren, and what she knows."""
        a = self.app

        def walk_up():
            a.stage.walk({a._field_party()[0]["name"]: (MEET_MARK, "right")}, talk)

        def talk():
            if self.seren_item is not None:
                a.canvas.itemconfigure(self.seren_item, image=self.seren_frames["left"][0])
            self.say(("", "A woman in a green cloak kneels by it, one hand pressed to the burn. She's on her feet before Retri can speak, a rod of faceted glass levelled at his chest."),
                     (NAME, "Stop there. One more step and I find out how fast a Dreg swims."),
                     ("Retri", "We're not with them. We're following them."),
                     ("Temur", "From Windehus. They've got something red under a tarp, and somebody's been cutting the keepers' stones all the way upriver."),
                     (NAME, "...Windehus. Nobody from Windehus comes into the Hushwood."),
                     ("Retri", "So everyone keeps telling us."),
                     ("Rando", "We're from Sunrest, if that helps. Some of us. One of us."),
                     ("Larvel", "I'm Sunrest. Put the rod down, miss. I've a bad back, I can't be diving about."),
                     (NAME, "Seren. Enchanter of the High Order."),
                     ("Temur", "An enchanter, out here? My father says there are barely a handful of you left."),
                     (NAME, "Fewer every year. And one of that handful made the stone on that boat."),
                     ("Retri", "The red one."),
                     (NAME, "Granina's red. Forbidden since the Red Night. Somebody infused it anyway, and it went missing from an Order vault before it could be broken."),
                     (NAME, "I've followed it for weeks. The Dregs are only the boat. Somebody paid them to carry it upriver, and I mean to know who."),
                     (NAME, "Last night I set a ward across the water here to stop them. The stone answered it."),
                     ("", "She turns her hand over. The palm is burned red, in the shape of a ring."),
                     (NAME, "It doesn't like being told no."),
                     ("Retri", "And the boat?"),
                     (NAME, "Went through an hour before you came. Upriver, deeper in."),
                     ("Temur", "You said one of you made it. Whose hand was on the glass?"),
                     (NAME, "...Someone I trusted. Not yet. Ask me again when it's in pieces."),
                     (NAME, "You're going after it. Through the Hushwood, on foot, with no ward and no light."),
                     ("Retri", "That's the plan."),
                     (NAME, "It's a terrible plan. ...I'd rather not be on it alone."),
                     then=self.seren_joins)

        self.say(("", "The trees give onto a clearing run down to the water. The ground round a tall carved post is scorched black, and the post's glass head is cracked straight through."),
                 then=walk_up)

    # At the thorn: Temur asks it, it listens, and somebody else is listening too.
    def _tomb_done(self):
        return bool((self.story.get("tomb") or {}).get("done"))

    def _rumble(self):
        a = self.app
        a.shalehorn_shake_started = time.monotonic()
        a._update_shalehorn_shake(a.shalehorn_shake_started)
        a._play_sfx(self.rumble, volume=.55)

    def _part_thorn(self, px):
        """Hold the thorn open this far either side of the path's middle row, or 0 to let it close."""
        rows = dict(self.thorn_rows)
        middle = sorted(rows.values())[len(rows) // 2]
        self.places = [(item, x, y) if item not in rows else
                       (item, x, (rows[item] + 1) * TILE + 2 + (px if rows[item] > middle else -px))
                       for item, x, y in self.places]
        self.drawn = None
        self.app._update_world()

    def _light_chip(self):
        follower = self.app.field_followers.get("temur")
        x, y = follower[2][:2] if follower else (self.app.x - TILE, self.app.y)
        self.glow = self._image(self.scaled("chip-glow"), x + 2, y + 3, "center")
        self.drawn = None
        self.app._update_world()

    def at_the_thorn(self):
        a = self.app
        a.direction, a.walk_frame = "right", 0
        a._update_world()
        a._fade_music(1.4)

        def gives():
            self._part_thorn(3)
            self.say(*thorn_song.the_gap(verse), then=wakes)

        def wakes():
            self._put_flute_away()
            self._light_chip()
            self._rumble()
            a._play_music(self.dread, fade_ms=2200)
            self.say(*thorn_song.THE_CHIP, then=answers)

        def answers():
            self._part_thorn(0)
            self._rumble()
            self.say(*thorn_song.averil(bool(self.story.get("trail_search")), flute), then=dark)

        def dark():
            self._rumble()
            if self.glow is not None:
                a.canvas.delete(self.glow)
                self.places = [place for place in self.places if place[0] != self.glow]
                self.glow = None
            a._start_area_music()
            self.say(*thorn_song.GONE_DARK, then=self.offer)

        verse = bool(self.story.get("keepers_verse"))
        flute, song = odras_flute.held(self.story), odras_flute.knows_song(self.story)
        lines = thorn_song.at_the_thorn(self._tomb_done(), verse, flute, song)
        touch = next(i for i, line in enumerate(lines) if line in (thorn_song.TOUCH, thorn_song.LIFTS))
        row = a._world_tile()[1]
        face = min(x for x, y in THORNS if y == row) - 1

        def up_to_it():
            back = {name: ((face - 1 - n, row), "right") for n, name in
                    enumerate(person["name"] for person in a._field_party() if person["name"] != "Temur")}
            a.stage.walk({"Temur": ((face, row), "right"), **back}, asks)

        def asks():
            if not flute:
                self.say(*lines[touch:], then=gives)
                return
            self._hold_flute()
            self.say(lines[touch], then=lambda: (a._play_sfx(self.notes[0 if song else -1], volume=.6), self.say(*lines[touch + 1:], then=gives)))

        self.say(*lines[:touch], then=up_to_it)

    # The Breath of the Keepers: he asks it properly.
    def can_ask(self):
        """Whether Temur has everything the thorn wants, and nothing is keeping him from it."""
        return (bool(self.story.get("glade_truth")) and not self.thorn_open and odras_flute.ready(self.story)
                and self.with_temur())

    def asking(self):
        """The music goes, and leaves the river. They come up to the thorn, and say what they say."""
        a = self.app
        row = sorted({y for x, y in marks(",") if x == HEARD_FROM})[1]
        face = min(x for x, _ in THORNS) - 1
        places = {"Temur": (face - 1, row), "Retri": (face - 2, row + 1), NAME: (face - 2, row - 1)}
        spare = iter(((face - 3, row), (face - 4, row)))
        marks_ = {person["name"]: (places.get(person["name"]) or next(spare), "right") for person in a._field_party()}

        def silence():
            self._hush(900)
            a.stage.walk({"Temur": ((face, row), "right")}, self._play, others="stay")

        a._fade_music(2.6)
        self._river_alone()
        a.stage.walk(marks_, lambda: self.say(*thorn_song.approach(bool(self.story.get("chapel_stair_open"))), then=silence), others="stay")

    def _river_alone(self):
        a = self.app
        if a.pygame is None:
            return
        try:
            if not a.pygame.mixer.get_init():
                a.pygame.mixer.init()
            self.water_sound = a.pygame.mixer.Sound(str(self.quiet["river-quiet"]))
            self.water_sound.set_volume(.8 * a.audio_settings.effects)
            self.water_sound.play(loops=-1, fade_ms=2200)
        except (a.pygame.error, OSError):
            self.water_sound = None

    def _hush(self, fade_ms=200):
        if self.water_sound is not None:
            self.water_sound.fadeout(fade_ms)
            self.water_sound = None

    def _temur_at(self):
        a = self.app
        follower = a.field_followers.get("temur")
        return follower[2][:2] if follower and a._field_party()[0]["name"] != "Temur" else (a.x, a.y)

    def _hold_flute(self):
        x, y = self._temur_at()
        self.held_flute = self._image(self.scaled("flute-held"), x + 1, y - 1, "nw")
        self.drawn = None
        self.app._update_world()

    def _forget(self, item):
        self.app.canvas.delete(item)
        self.places = [place for place in self.places if place[0] != item]

    def _put_flute_away(self):
        if self.held_flute is not None:
            self._forget(self.held_flute)
            self.held_flute = None

    def _play(self):
        a = self.app
        self._hold_flute()
        rows = sorted(row for _, row in self.thorn_rows)
        self.glow_root = self._image("", (min(x for x, _ in THORNS) + 1) * TILE, (sum(rows) / len(rows) + .5) * TILE, "center")
        for item in (item for _, item in self.standing):
            a.canvas.tag_raise(item, self.glow_root)
        self.drawn = None
        a.screen = "level_scene"
        a.keys.clear()
        a.held_direction = None
        a.canvas.itemconfigure(a.interaction_hint, state="hidden")
        self.playing = [time.monotonic(), 0, "", 0]

    def _play_on(self, now):
        """However far into the five notes this is: everything the wood is doing about it."""
        a, c = self.app, self.app.canvas
        began, played, look, answered = self.playing
        t = max(0.0, now - began)
        due = sum(t >= at for at in NOTE_AT)
        if due > played:
            self.playing[1] = due
            a._play_sfx(self.notes[due - 1], volume=.8)
            if due == 5:
                self._rumble()
        if answered < 1 and t >= ECHO_AT:
            self.playing[3] = 1
            a._play_sfx(self.notes[-1], volume=.22)
        if answered < 2 and t >= ANSWER_AT:
            self.playing[3] = 2
            a._play_sfx(self.quiet["mountain-answer"], volume=.95)
            self._rumble()
        since = [t - at for at in NOTE_AT]
        # One: a pulse under the roots, and with every note after it. It goes as the thorn does.
        beat = min((s for s in since if s >= 0), default=9)
        bright = 0 if since[0] < 0 else 3 if beat < .5 else 2 if beat < 1.0 else 1
        if since[4] > SINK_SECONDS * .5:
            bright = 0 if since[4] > SINK_SECONDS * .8 else 1
        shown = since[0] >= 0 and since[4] < SINK_SECONDS
        c.itemconfigure(self.glow_root, image=self.scaled(f"root-glow-{bright}") if shown else "")
        # Two: the old stones.
        if since[1] >= 0:
            for item in self.old_stones:
                c.itemconfigure(item, image=self.scaled(f"boundary-lit-{min(2, int(since[1] / .35))}"))
        # Three: its leaves. Five: back into the ground.
        if since[4] >= 0:
            step = int(since[4] / SINK_SECONDS * SINKS)
            wants = "gone" if step >= SINKS else f"-down-{step}" if step else f"-leaf-{LEAF_STAGES}"
        else:
            wants = f"-leaf-{min(LEAF_STAGES, 1 + int(since[2] / .4))}" if since[2] >= 0 else ""
        if wants != look:
            self.playing[2] = wants
            for n, (item, _) in enumerate(self.thorn_rows):
                c.itemconfigure(item, image="" if wants == "gone" else self.scaled(f"thorns-{n % 5}{wants}"))
        self._motes(since[3])
        if t >= ASKED:
            self._asked()

    def _motes(self, since):
        """Four: small blue lights off the leaves, up into the trees."""
        c, s = self.app.canvas, self.scale
        c.delete(MOTE)
        if since < 0:
            return
        (cx, cy), left = self.app.world_camera, min(x for x, _ in THORNS) * TILE
        top = min(y for _, y in THORNS) * TILE
        for n in range(MOTES):
            wait, life = (n * 37 % 100) / 100 * 5.2, 2.6 + (n * 53 % 100) / 100 * 1.8
            age = (since - wait) / life
            if not 0 <= age < 1:
                continue
            x = left - 6 + (n * 61 % 100) / 100 * 44 + sin(age * 5 + n) * (3 + 7 * age)
            y = top + 6 + (n * 29 % 100) / 100 * 76 - age * (34 + n % 5 * 7)
            size = s * (2 if n % 3 == 0 and age < .6 else 1)
            x, y = round(x - cx) * s, round(y - cy) * s
            c.create_rectangle(x, y, x + size, y + size, fill=MOTE_INKS[2 if age < .35 else 1 if age < .7 else 0], outline="", tags=MOTE)

    def _asked(self):
        """The way is open, and stays open."""
        a = self.app
        self.playing = None
        self.story[odras_flute.OPEN] = True
        a.canvas.delete(MOTE)
        self._forget(self.glow_root)
        self.glow_root = None
        gone = {item for item, _ in self.thorn_rows}
        self.standing = [thing for thing in self.standing if thing[1] not in gone]
        for item in gone:
            self._forget(item)
        self.thorn_rows = []
        for item in self.old_stones:
            a.canvas.itemconfigure(item, image=self.scaled("boundary-lit-2"))
        self.floor = floor() | THORNS | BEYOND
        self._put_flute_away()
        a.screen = "game"
        a.next_step_at = time.monotonic()
        a._update_world()
        self.say(*thorn_song.ANSWERED, then=lambda: (a._start_area_music(), a.stage.release()))

    def look_up_the_river(self):
        """The last of the trees, and the rest of the way."""
        self.story["headwaters_seen"] = True
        self.say(*thorn_song.FIRST_LOOK)

    # Back by the log: whose breath is in the glass. Then night, and the ridge.
    def by_the_log(self):
        a = self.app
        a.walk_frame = 0
        a._update_world()

        def nightfall():
            a._fade_music(.2)
            restore_party(a.party)
            a.hp = a.party[0]["hp"]
            self._show_night()
            self._shutters(-1, wake, hold=DARK_SECONDS)

        def wake():
            self.say(*thorn_song.the_ridge(self.story.get("ridge_oil_sent"), self.story.get("ridge_letter")), then=green)

        def green():
            self.night["green"] = self._night_image("lamp-green-0", *GREEN_WALK[0])
            self.night["set_out"] = time.monotonic()
            self.say(*thorn_song.THE_GREEN_LAMP, then=lambda: self._shutters(1, dawn))

        def dawn():
            a.canvas.delete(NIGHT)
            self.night = None
            self.story["glade_truth"] = True
            a._update_world()
            a._start_area_music()
            self._shutters(-1, lambda: self.say(*thorn_song.morning(self.story), then=a.stage.release), hold=DARK_SECONDS)

        self._sit(lambda: self.say(*thorn_song.by_the_log(self.story.get("trail_search"), self.story.get("red_chip_kept")),
                                   then=lambda: self._shutters(1, nightfall)))

    def _night_image(self, name, x, y, anchor="center"):
        s = self.scale
        return self.app.canvas.create_image(x * s, y * s, image=self.scaled(name), anchor=anchor, tags=NIGHT)

    def _show_night(self):
        self._night_image("night-ridge", 0, 0, "nw")
        lit = LAMP_POSTS if self.story.get("ridge_oil_sent") else LAMP_POSTS[:1]
        self.night = {"lamps": [(self._night_image("lamp-amber-0", *spot), i * 170) for i, spot in enumerate(lit)],
                      "green": None, "set_out": 0}

    def _animate_night(self, now):
        c, s = self.app.canvas, self.scale
        frame = lambda phase: (0, 1, 0, 2, 1, 0)[int(now * 1000 + phase) // 140 % 6]
        for item, phase in self.night["lamps"]:
            c.itemconfigure(item, image=self.scaled(f"lamp-amber-{frame(phase)}"))
        if self.night["green"] is not None:
            (x0, y0), (x1, y1) = GREEN_WALK
            x = min(x1, x0 + (now - self.night["set_out"]) * GREEN_SPEED)
            y = y0 + (y1 - y0) * (x - x0) / (x1 - x0) + sin(x * .06) * 1.5 - 2
            c.itemconfigure(self.night["green"], image=self.scaled(f"lamp-green-{frame(60)}"))
            c.coords(self.night["green"], round(x) * s, round(y) * s)

    def _shutters(self, way, then, hold=0.0):
        """Close the view over from top and bottom (way 1), or open it again (-1), as the bunks do."""
        a = self.app
        a.screen = "level_scene"
        a.keys.clear()
        a.held_direction = None
        a.canvas.itemconfigure(a.interaction_hint, state="hidden")
        self.shutter = [time.monotonic(), hold, way, then]
        self._draw_shutter(0 if way == 1 else 1)

    def _draw_shutter(self, shut):
        c = self.app.canvas
        c.delete("hushwood_shutter")
        depth = round(90 * shut) * self.scale
        if depth:
            for top, bottom in ((0, depth), (540 - depth, 540)):
                c.create_rectangle(0, top, 960, bottom, fill="#05070f", outline="", tags=(NIGHT, "hushwood_shutter"))

    def _cover(self):
        """The night, and the shutters over it, hide the wood and its labels while they're up."""
        super()._cover()
        if self.held_flute is not None:
            self.app.canvas.tag_raise(self.held_flute)
        if self.glow is not None:
            self.app.canvas.tag_raise(self.glow)

    def render(self, camera):
        super().render(camera)
        if self.night is not None or self.shutter is not None:
            self._raise_night()

    def _raise_night(self):
        c = self.app.canvas
        c.tag_raise(NIGHT)
        if c.find_withtag("hushwood_shutter"):
            c.tag_raise("hushwood_shutter")
        c.tag_raise("dialogue")

    def animate(self, now):
        super().animate(now)
        if self.night is not None:
            self._animate_night(now)
            self._raise_night()

    def seren_joins(self):
        """She comes, whatever anybody thinks of it. What the stone did to her is hers to tell."""
        a = self.app
        self.progress["seren"] = "joined"
        self._remove_seren()
        a.stage.join(NAME, SEREN_AT, "left", lambda: recruit(a))
        self.say(("Retri", "Then come with us."),
                 (NAME, "Keep up, then. And keep your voices down. The wood's been listening since the stone went by."),
                 (NAME, "One thing you ought to know. I was bound, until last night. A Seer, eleven years. The red stone took that when it took the ward."),
                 ("Temur", "It can do that?"),
                 (NAME, "It wasn't meant to. So I've got a rod, a cloak and my wits. If we pass a stone, I'd be glad of it."),
                 *welcome(a, NAME), then=a.stage.release)

    def offer(self):
        """Whether to keep the chip."""
        a = self.app
        a._update_world()
        a.screen = "level_choice"
        a.keys.clear()
        a.held_direction = None
        self.select(0)

    def select(self, choice):
        self.choice = choice
        self.app.dialogue.draw_choice(thorn_song.CHIP_OPTIONS, choice)

    def decline(self):
        """The back button does nothing here: the chip has to be decided one way or the other."""

    def choose(self):
        a = self.app
        a.dialogue.clear()
        a.screen = "game"
        self.story["thorns_answered"] = True
        if self.choice == 0:
            self.story["red_chip_kept"] = True
        self.say(*(thorn_song.LEFT if self.choice else thorn_song.KEPT), then=a.stage.release)

    def _remove_seren(self):
        if self.seren_item is not None:
            self.app.canvas.delete(self.seren_item)
            self.standing = [thing for thing in self.standing if thing[1] != self.seren_item]
            self.places = [place for place in self.places if place[0] != self.seren_item]
            self.seren_item = None
        self.app._update_world()

    def hurry_scene(self):
        if self.shutter is not None:
            self.shutter[0] -= self.shutter[1] + SHUT_SECONDS + 1      # and a little more, past any rounding
        elif self.playing is not None:                                 # on to the next note, or to the end
            t = time.monotonic() - self.playing[0]
            self.playing[0] -= next((at for at in (*NOTE_AT, ANSWER_AT, ASKED) if at > t), t) - t + .01

    def _move_shutter(self, now):
        started, hold, way, then = self.shutter
        t = min(1, max(0, (now - started - hold) / SHUT_SECONDS))
        self._draw_shutter(t if way == 1 else 1 - t)
        if self.night is not None:
            self._animate_night(now)
        self._raise_night()
        if t == 1:
            self.shutter = None
            self.app.screen = "game"
            self.app.next_step_at = now
            then()

    def update_scene(self, now):
        if self.shutter is not None:
            self._move_shutter(now)
        elif self.playing is not None:
            self._play_on(now)

    def hint(self, tile):
        if tile == SHRINE:
            return "SAVE"
        if tile == SEREN_AT and self.seren_item is not None:
            return "TALK"
        if self.thorn_open and tile in THORNS:
            return None
        if tile in THORNS and self.can_ask():
            return "PLAY"
        if tile in STONES or tile == POST or tile in SKIFF or tile in THORNS or tile in LOG:
            return "INSPECT"
        return None

    def interact(self):
        """Use whatever the party is facing. True if there was something."""
        a, tile = self.app, self.app._facing_tile()
        if tile == SHRINE:
            a._open_save_slots("save")
        elif tile == SEREN_AT and self.seren_item is not None:
            if self.progress["met"]:
                self.say((NAME, "Made up your mind?"), then=self.seren_joins)
            else:
                return False
        elif tile in OLD_STONES:
            self.say(*(thorn_song.OLD_STONE_LIT if self.thorn_open else thorn_song.OLD_STONE))
        elif tile in STONES:
            self.say(("", "Another boundary stone. This side of it is cut too: YOU WERE TOLD."))
        elif tile == POST:
            self.say(("", "An Order ward-post, carved all over with circles inside circles. Its glass head is cracked straight through, and the wood beneath is scorched."),
                     (NAME, "It held for three breaths. Then the stone found the crack in it."))
        elif tile in SKIFF:
            self.say(("", "A narrow skiff in ivory paint, pulled up on the bank, a blue glass bead on its prow. Its planks are stove in."),
                     (NAME, "They rammed it on the way past. Vetch laughed the whole time."))
        elif tile in THORNS and self.thorn_open:
            return False
        elif tile in THORNS and self.can_ask():
            self.asking()
        elif tile in THORNS and self.story.get("thorns_answered"):
            self.say(*thorn_song.thorn_again(self._tomb_done(), bool(self.story.get("keepers_verse")), odras_flute.held(self.story),
                                             odras_flute.knows_song(self.story)))
        elif tile in THORNS:
            self.say(("", "Black thorn, grown right across the path. The stems are thick as a wrist, and still wet."),
                     ("Temur", "Nobody planted this. It grew."),
                     (NAME, "It wasn't here when I came down. The stone's stirring the wood as it goes."),
                     ("Retri", "Then we'll need more than a knife."))
        elif tile in LOG and self.story.get("glade_truth"):
            found = self.story.get("lamp_recut")
            self.story["lamp_recut"] = True
            self.say(*((thorn_song.LOG_RECUT,) if found else thorn_song.LOG_FOUND))
        elif tile in LOG:
            self.say(("", "A fallen trunk, soft with moss. Somebody sat here long ago and carved a little lamp into the bark."))
        else:
            return False
        return True
