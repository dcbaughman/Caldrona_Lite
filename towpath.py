"""The East Woods and the Towpath: the way upriver from the Sunrest fields, once the watch pulls the
bar off its fence across the old trail east (sentry.py).

Past the fence the trail runs on under the trees into the East Woods: damp dirt, mossy roots, alders
leaning over the path. Then the canopy breaks open onto the towpath, a broad stone-and-mud walk
along the foot of slate and rust-clay bluffs, beside a river twelve tiles wide. West to east, which
is upriver:
    the woods      the trail winds through the trees; the river comes out from under them at the bend
    the port       a boardwalk along the quay and two jetties out from it, boats tied up at them, and a
                   freight flatboat sunk to her rails between. There isn't an oar or a pole left in any
    the lock       an old stone barge lock beside the path, the weir across the river beside it, and
                   the mill's grain barge tied up above it
    the markers    two Selvar river-markers in the bank, one whole and one freshly cut; Temur stops
    the landing    the old ferry landing: a stone pier out into the water with a shrine on it, and
                   the far bank's own landing across the river; a quiet place to stop
    the shoals     boulders in the shallows, two more posts
    the stair      the keepers' steps, up through a cut in the bluff to a ledge over it, out of sight of the
                   road. In the back of the ledge, under the mountain, is the front of the Keepers' Tomb
                   (tomb.py), which the way on goes through in the end
    the headland   the path climbs over its shoulder, past two old boundary stones, and on under
                   the trees: the Hushwood (hushwood.py), where nobody from Windehus goes
Fenn, who runs the port's steam crane, went up the bluff when the Dregs came down the row. Once their boat
is gone he is back at his bench across the path from it, buying whatever the river gives up (traders.py). While the
party has business in the Keepers' Tomb he has the bench up there (keepers_door.py), and a slate stands here instead.
He has his own way up: steps behind the bench, and a path along the top of the bluff that comes out on the ledge by the
tomb. His cart stands across the end of it while he is up there, and a hurdle while he isn't.
The first time the party walks on past the landing, the Dregs are loading their flatboat at the last
posts. They see who it is and pole off upriver, the red glow under their tarp. The view holds still and
lets them go; once they are out of it, the boat is gone.
From the pier's steps there is an old way over to the far landing, for whoever knows the tune for it (old_crossing.py).
No monsters come this far yet.

MAP draws it one character a tile, WIDTH x HEIGHT, from the top-left:
    T  trees                 ,  the woods path         <  the way back to the fields
    B  the bluff's top       b  the bluff's face       =  the towpath
    q  the quay's edge       k  a muddy bank, reeds    ~  the river
    P  a mooring post        w  the sunk flatboat      s  a boulder in the river
    L  the lock's chamber    G  a lock gate            W  the lock's river wall
    v  the weir              M  the whole marker       X  the cut marker
    F  the landing's pier    e  its edge               o  a bollard on it
    S  its steps down        h  the shrine             f  the far bank's old landing
    r  the far bank          ^  the keepers' steps     D  the tomb's door
    C  the bluff, come down into the river              Y  a boundary stone of the Hushwood
    j  the port's planks, underfoot                    c  something stood on them, in the way
    >  the way on, into the Hushwood                    u  Fenn's own steps up the bluff: a hurdle's across them
    m  the mountain's face, over the ledge              H  its top
    p  Fenn's path along the ledge, behind his hurdle or his cart
HIGH draws what is over it, on top of the bluff.
prepare_towpath.py paints it all (assets/towpath), and prepare_tomb_front.py what is up there. test_towpath.py checks the party never meets a
wall it can't see.
"""
from math import sin
import time

import brothers
from dialogue import DialogueLine
import old_crossing
import roost
from spillway import Underground
import thorn_song
import townsfolk
import traders

TILE = 16
FRAMES = 6
FRAME_SECONDS = .14
TAG = "towpath"

MAP = (
    "TTTTTTTTTTTTTTTTTTTTTTTTTTTBBBBBBBBBBBBBBBBBBBBuBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB^^BBBTTTTTTTTTTTT",
    "TTTTTTTTTTTTTTTTTTTTTTTTbbbbbbbbbbbbbbbbbbbbbbbubbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb^^bbbTTTTTTTTTTTT",
    "TTTTTTTTTTTTTTTTTTTTTTTTbbbbbbbbbbbbbbbbbbbbbbbubbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb^^bbbTTTTTTTTTTTT",
    "TTTTTTTTTTTTTTTTTTTTTTTTbbbbbbbbbbbbbbbbbbbbbbbubbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb^^bbbTYTTTTTTTTTT",
    "TTTTTTTTTT,,,,TT,,,,,,==============================================================================,,,,,,,,,,TT",
    "<,,,TTTT,,,,,,,,,,,,,,==============================================================================,,,,,,,,,,,>",
    "TT,,,,,,,,TTT,,,,,,,,,==============================================================================,,,,,,,,,,,T",
    "TTTT,,,,,TTTTTTTTTTTTTkkkkccjjjjjccjcjjjjjqqqqqqqqqqqqqqqqqqqMqqqXqqqqqqqFFFFFqqqqqqqPqqqqqPqqqqqCCCTYTTTTTTTTTT",
    "TTTTTTTTTTTTTTTTTTTTT~~~~~~~~jjwwwwwwwjj~~GLLLLLLLLLLLLG~~~~~~~~~~~~~~~~ehFFFFe~~~~~~~~~~~~~~~~~~~CCTTTTTTTTTTTT",
    "TTTTTTTTTTTTTTTTTTTTT~~~~~~~~jjwwwwwwwjj~~GLLLLLLLLLLLLG~~~~~~~~~~~~~~~~oFFFFFo~~~~~~~~~~~~~~~~~~~CCTTTTTTTTTTTT",
    "TTTTTTTTTTTTTTTTTTTT~~~~~~~~~jj~~~~~~~jj~~WWWWWWWWWWWWWW~~~~~~~~~~~~~~~~eFFFFFe~~~~~~~~~~~~~~~~~~~CCkkkkkkkkkkkk",
    "TTTTTTTTTTTTTTTTTTT~~~~~~~~~~jj~~~~~~~jj~~~~~~~~~~v~~~~~~~~~~~~~~~~~~~~~eFFFFFe~~s~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~",
    "TTTTTTTTTTTTTTTTTTT~~~~~~~~~~jj~~~~~~~jj~~~~~~~~~~v~~~~~~~~~~~s~~~~~~~~~oFFFFFo~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~",
    "TTTTTTTTTTTTTTTTTT~~~~~~~s~~~~~~~~~~~~~~~~~~~~~~~~v~~~~~~~~~~~~~~~~~~~~~eeSSSee~~~~s~~~~~~~~~~~~~~~~~~~~~~~~~~~~",
    "TTTTTTTTTTTTTTTTT~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~v~~~~~~~~s~~~~~~~~~~~~~~~~~~~~~s~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~",
    "TTTTTTTTTTTTTTTT~~~~~~~~~~~s~~~~~~~~~~~~~~~~~~~~~v~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~s~~~~~~~~~~~~s~~~~~~",
    "TTTTTTTTTTTTTTTT~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~v~~~~~~~~~~~~~~~~s~~~~~~~~~~~~~~~~~~~~s~~~~~~~~~~~~~~~~~~~~~~~~",
    "TTTTTTTTTTTTTTT~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~v~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~s~~~~~~~~~~~~~~~~~",
    "TTTTTTTTTTTTTT~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~v~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~",
    "TTTTTTTTTTTTTT~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~v~~~~~~~~~~~~~~~~~~~~~~~fffffff~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~",
    "TTTTTTTTTTTTTrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrfffffffrrrrrrrrrrrrrrrrrrrrrTTTTTTTTTTTT",
    "TTTTTTTTTTTTrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrTTTTTTTTTTTT",
)
# And what is up on the bluff over the headland, from HIGH_LEFT east: the cut the steps climb through, the ledge, and the
# keepers' door. The rows count up from the road's, so the first of them is TOP and the last is row -1.
HIGH = (
    "HHHHHHHHHHHHHHHHHHHHHHHHHHHHTTTTTTTTTTTT",
    "HHHHHHHHHHHHHHHHHHHHHHHHHHHHTTTTTTTTTTTT",
    "HHHHHHHHHHHHHHHHHHHHHHHHHHHHTTTTTTTTTTTT",
    "HHHHHHHHHHHHHHmmmmmmmmmmmmHHTTTTTTTTTTTT",
    "HHHHHHHHHHHHHHmmmmmmmmmmmmHHTTTTTTTTTTTT",
    "mmmmmmmmmmmmmmmmmmmmmmmmmmmmTTTTTTTTTTTT",
    "mmmmmmmmmmmmmmmmmmmmmmmmmmmmTTTTTTTTTTTT",
    "mmmmmmmmmmmmmmmmmmmmmmmmmmmmTTTTTTTTTTTT",
    "mmmmmmmmmmmmmmmmmmmDDmmmmmmmTTTTTTTTTTTT",
    "mmmmmmmmmmmmmmmmmmmDDmmmmmmmTTTTTTTTTTTT",
    "mmmmmmmmmmmmmmmmmmm^^mmmmmmmTTTTTTTTTTTT",
    "mmmmmmmmmmmmmmmmmmm^^mmmmmmmTTTTTTTTTTTT",
    "mmmmmmmmmmmmmm============mmTTTTTTTTTTTT",
    "mmmmmmmmmmmmmm============mmTTTTTTTTTTTT",
    "pppppppppppppp============BBTTTTTTTTTTTT",
    "BBBBBBBBBBBBBB============BBTTTTTTTTTTTT",
    "BBBBBBBBBBBBBBBBBBBBBBB^^BBBTTTTTTTTTTTT",
    "BBBBBBBBBBBBBBBBBBBBBBB^^BBBTTTTTTTTTTTT",
)
HIGH_LEFT, TOP = 72, -len(HIGH)
WIDTH, HEIGHT = len(MAP[0]), len(MAP)
WALKED = ",=F^j"                   # what the party walks on
WET = "~wsvLGSf"                   # where the water moves, or laps
WOODS_END = 22                     # east of this the trees are behind the party, and it is the towpath
WOODS_START = 100                  # and from here east, under the trees again: the edge of the Hushwood
LEAD = 26                          # the camera looks this far (px) below the party, out over the water
LEDGE_LEAD = 50                    # and this far above it, up on the ledge
OBJECTIVE = "Take the east trail upriver \u2014 trace the red Call Stone"
DREGS_OBJECTIVE = "Follow the Dregs upriver"
HUSHWOOD_OBJECTIVE = "Follow the Dregs upriver, into the Hushwood"


def upriver_objective(story):
    """What to do next, once Temur's father has sent them east. Once the Dregs are away the way on is the Hushwood,
    as far as the black thorn, and then whatever the thorn wants (thorn_song.way_on): what is in the tomb, and
    under it. They can search either before they are sent."""
    if not story.get("towpath_dregs_fled"):
        return OBJECTIVE
    hushwood = story.get("hushwood") or {}
    if hushwood.get("seren") == "joined":
        return thorn_song.objective(story, "Follow the red Call Stone upriver, with Seren")
    if hushwood.get("met"):
        return "Talk to Seren by the broken ward-post"
    return HUSHWOOD_OBJECTIVE


def everything():
    """((x, y), its mark) for every tile there is."""
    yield from (((x, y), m) for y, row in enumerate(MAP) for x, m in enumerate(row))
    yield from (((HIGH_LEFT + x, TOP + y), m) for y, row in enumerate(HIGH) for x, m in enumerate(row))


def marks(mark):
    return frozenset(tile for tile, m in everything() if m == mark)


def at(x, y):
    if TOP <= y < 0 and HIGH_LEFT <= x < WIDTH:
        return HIGH[y - TOP][x - HIGH_LEFT]
    return MAP[y][x] if 0 <= x < WIDTH and 0 <= y < HEIGHT else "T"


def one(mark):
    (tile,) = marks(mark)
    return tile


WAY_BACK = one("<")                # stepping onto it walks back out to the fields
WAY_ON = one(">")                  # and this one walks on into the Hushwood
FROM_HUSHWOOD = (WAY_ON[0] - 2, WAY_ON[1])   # where the party comes back out of it, two steps in
STONES = tuple(sorted(marks("Y")))           # the Hushwood's boundary stones, either side of the way in
ARRIVAL = (WAY_BACK[0] + 2, WAY_BACK[1])   # two steps in, so whoever follows has room behind
SHRINE = one("h")
POSTS = tuple(sorted(marks("P")))
MARKER = one("M")                  # the whole one
CUT_MARKER = one("X")              # the freshly cut one
FLATBOAT = marks("w")
PORT = (26, 42)                    # the boardwalk's columns, first and one past the last
JETTIES = (29, 38)                 # where each jetty's two columns of planks start
LOCK = marks("L") | marks("G")
DOOR = marks("D")
DOOR_IN = frozenset((x, max(y for _, y in DOOR)) for x, _ in DOOR)   # stepping up onto these goes in
FROM_TOMB = (min(DOOR)[0], max(y for _, y in DOOR) + 3)              # where the party comes back out, at the foot of its steps
STEPS_FOOT = (95, 3)               # the keepers' steps up from the road: the bottom one, on the left
COURT = (86, -6, 97, -3)           # the ledge before the door: (left, top, right, bottom)
LANDING = marks("F")
OUT_ON_THE_WATER = LANDING | frozenset(tile for tile in marks("j") if tile[1] > 7)
MOORINGS = FLATBOAT                 # facing her from the boardwalk or either jetty
LOCK_SIDE = frozenset((x, 7) for x in range(min(LOCK)[0], max(LOCK)[0] + 1))   # the quay above it, from the path
# What is tied up here: (picture, the middle of it and the foot of it in px on the map, the tiles the party
# faces to look at it, what they see).
BOATS = (
    ("boat-net", 423, 180, frozenset((28, y) for y in range(8, 11)),
     "A fishing boat, her net hung up to dry and a geared winch to haul it. There isn't an oar in her."),
    ("boat-launch", 551, 222, frozenset((x, y) for x in (31, 37) for y in range(10, 13)),
     "A steam launch, a brass drake at her prow. Her boiler is cold, and somebody has unscrewed the valve wheel and taken it."),
    ("boat-row", 668, 208, frozenset((40, y) for y in range(11, 13)),
     "A rowing boat. The oarlocks are empty."),
    ("boat-barge", 984, 174, frozenset((x, 7) for x in range(57, 67)) - {MARKER, CUT_MARKER},
     "The mill's grain barge, tied up above the lock. The sacks are dry. Her valve wheel has been taken."),
)
# What stands on the boardwalk: (picture, the first of its tiles).
FREIGHT = (("dock-net", (26, 7)), ("dock-crates", (33, 7)), ("dock-casks", (36, 7)))
# The steam crane, on the wall between the lock and the river: its middle and foot in px, and where it is looked at from.
CRANE_AT, CRANE = (704, 166), frozenset(((43, 7), (44, 7)))
CRANE_SEEN = "The port's steam crane. Its boiler is still warm. Whoever runs it left in a hurry."
SLATE_SEEN = "A roofing slate, propped where Fenn's bench was. UP AT THE KEEPERS' DOOR. BRING MONEY. F."
CRANE_BANKED = "The port's steam crane. Its fire is banked, and somebody has put a sack over the boiler to keep her warm."
CRANE_KEPT = "The port's steam crane, with its boiler lit. Fenn says she sulks if she's let go cold."
FENN = townsfolk.BY_KEY["fenn"]            # back at his bench under the bluff, once the Dregs are gone
BENCH = ((44, 4), (45, 4))
FENN_UP_FROM = 88                          # past here he is on his way up with his bench, if they have anything to do in there
CREW_STEPS = max(marks("u"), key=lambda tile: tile[1])       # his own steps up the bluff, where the hurdle stands
CART = ((85, -4), (84, -4))                # his handcart, or the hurdle, across the end of his path
POSTS_UP = ((94, 3), (97, 3))              # the keepers' posts either side of the steps
FRONT = frozenset((x, -7) for x in range(88, 96) if x not in (91, 92))       # the front of the tomb, from the ledge
CLAY_LAMPS = ((86, -7), (96, -7))          # and what people have left along the foot of the rock, either side of it
BENCH_SEEN = "A brass scale, a coil of line, and a row of things the river gave back. Every one of them has a paper tag."
CREW_STEPS_SEEN = "Rough steps up the bluff, with a groove worn in either side by a cart's wheels. The board on the hurdle says CRANE HAND ONLY. F."
CREW_STEPS_LINES = (("Temur", "That comes out on the top. You could go the whole way to the headland along there, and nobody down here would see you."),)
CART_SEEN = "A handcart, stood across the end of a path. It's come a long way: there are two ruts behind it, all along the top of the bluff from the port."
CART_LINES = (("Retri", "That's Fenn's sack."), ("Temur", "So there is another way up. He's beaten us to it."))
HURDLE_SEEN = "A path goes off along the top of the bluff, back toward the port. The board on the hurdle says TO THE CRANE. NO CUSTOMERS PAST HERE. F."
POST_SEEN = "A keepers' post, waist high. The lamp on it is cut in the stone, so that it couldn't go out."
FRONT_SEEN = "Two hooded keepers, cut in the rock, each with a chip of blue stone for a lamp. The step under them is worn as smooth as a plate."
CLAY_SEEN = "Little clay lamps, set down along the foot of the rock, one for each of somebody's dead. Rain has got into all of them."
STEAM_AT = (695, 129)                      # the mouth of its funnel, in px
# The crystal lamps on the piles at the jetties' ends: the foot of each, in px.
LAMPS = tuple((x * TILE + side, 13 * TILE - 2) for x in JETTIES for side in (0, 2 * TILE))
LAMP_FRAMES, STEAM_FRAMES = 4, 8
# The mooring lines, over the water, from a pile or the quay to a boat: (x, y, x, y) in px.
LINES = ((464, 141, 455, 148), (498, 144, 507, 149), (498, 176, 514, 188), (606, 176, 588, 189),
         (643, 176, 649, 184), (1068, 119, 1056, 142), (903, 119, 934, 141))
# Coming up on the cut marker from downriver, Temur sees it.
CUT_SEEN_FROM = CUT_MARKER[0] - 2
RESUME = (SHRINE[0] + 1, SHRINE[1])  # a save made here that no longer fits the map wakes by the shrine
# The Dregs' flatboat, moored under the bluff till the party walks on past the landing. Boat and crew in
# px on the map; the way it goes once it casts off, as (seconds in, x px, y px). The view the scene is
# played in shows the party and the boat both, and never moves: by the end of the run she is out of it.
DREGS_SEEN_FROM = 79
BOAT_AT = (88.5 * TILE, 10 * TILE + 4)
BOAT_LONG = 122                            # how far she reaches, end to end, in px
STILL_VIEW = (84.3 * TILE, 8.4 * TILE)     # its middle
LAST_POST = max(POSTS)                     # where they were tied up, and what they left nailed to it
TAG_SEEN_AT = (LAST_POST[0] - 2, LAST_POST[0] - 1, LAST_POST[0])        # the columns of path beside it
FREIGHT_TAG = (
    ("", "\"One night at each marker, down the river and back up. Keep it covered. Please don't talk near it, and please don't chip it.\""),
    ("", "\"Mind the weir. With thanks.\" There's no name under it. Just one slash, cut clean through the paper."),
)
CREW = ((-42, -16, "Dreg0", "up"), (-27, -10, "Dreg1", "right"), (32, -15, "Vetch", "left"))
POLING = ((-34, 6), (-19, 11))             # where the two of them set their poles
BOAT_RUN = ((0.0, 88.5 * TILE, 10 * TILE + 4), (1.4, 89.6 * TILE, 10.9 * TILE), (2.8, 92.2 * TILE, 12.0 * TILE),
            (4.0, 95.4 * TILE, 12.6 * TILE), (5.2, 99.2 * TILE, 12.8 * TILE))
GONE_SECONDS = .8                          # the river, empty, before the view goes back to the party
LOOK_SECONDS, BACK_SECONDS = 1.4, 1.2


def floor():
    """Every tile the party can stand on. (The way back is a way out, not a place to stand.)"""
    return frozenset(tile for tile, m in everything() if m in WALKED)


def strips(rows=3, columns=16):
    """Boxes of tiles round the moving water: (left, top, right, bottom)."""
    for top in range(0, HEIGHT, rows):
        bottom = min(top + rows, HEIGHT)
        wet = {x for y in range(top, bottom) for x in range(WIDTH) if at(x, y) in WET}
        for left in range(0, WIDTH, columns):
            here = [x for x in wet if left <= x < left + columns]
            if here:
                yield min(here), top, max(here) + 1, bottom


class Towpath(Underground):
    """The region as one baked picture with moving water, played like a level of the town's (the
    party counts as in town the whole way, so nothing attacks it here)."""

    title, tag = "The Towpath", TAG

    def __init__(self, app, assets, scale):
        # No lanterns out here in the daylight, so none of the town's pictures are needed.
        super().__init__(app, assets / "towpath", scale, lambda: ((), ()), size=(WIDTH, HEIGHT), floor=floor(),
                         strips=strips(), lamps=())
        self.top = TOP
        self.assets = assets
        self.old_way = old_crossing.OldCrossing(self)
        self.shrine_item = None
        self.camera = None             # where the getaway has taken the view, or None to follow the party
        self.pan = None                # [when it started, seconds, from, to, what comes next]
        self.run = None                # [when the boat cast off, what comes next] while it heads upriver
        self.boat = []                 # (canvas item, dx, dy) for the boat, its glow and its crew
        self.poles, self.wake = [], None   # what shows only while she is under way
        self.afloat = []               # [its place in self.places, x px, foot px, how far she has dipped] for each boat
        self.lit, self.steam, self.beat = [], None, 0      # the crystal lamps, the crane's steam, and what moves them on
        self.tried_boats = False       # whether they have found the oars gone yet
        self.fenns = []                # the canvas items that are his, here or up on the ledge
        self.looked_at = set()         # what somebody has already said their piece about
        self.crew = {}                 # {name: standing picture}
        self.fenn_faces = None         # {facing: standing picture}

    @property
    def story(self):
        return self.app.cave_story

    def location(self):
        if self.app.y < 0:
            return "The Keepers' Ledge"
        if self.app.x < WOODS_END * TILE:
            return "East Woods"
        return "Edge of the Hushwood" if self.app.x >= WOODS_START * TILE else "The Towpath"

    def objective(self):
        return upriver_objective(self.story)

    def focus(self, x, y):
        """Where the camera centres for a party at (x, y): a little below it, so the river shows, and
        further out the further the party walks along a jetty or the landing, until the far bank is in view. Going up
        the keepers' steps it goes the other way, and gets ahead of them, till the whole front of the tomb is."""
        out = max(0.0, min(4.0, y / TILE - 8.5)) if (int(x // TILE), int(y // TILE)) in OUT_ON_THE_WATER else 0.0
        up = max(0.0, min(1.0, (4.5 - y / TILE) / 7))
        return x, y + LEAD + out * 12 - up * (LEAD + LEDGE_LEAD)

    def _cut_above(self, photo, x0, y0, x1, y1):
        s, left, top = self.scale, max(x0, HIGH_LEFT), max(y0, TOP)
        if x1 > left and y1 > top:
            photo.tk.call(photo, "copy", self.picture("cut"), "-from", (left - HIGH_LEFT) * TILE, (top - TOP) * TILE,
                          (min(x1, WIDTH) - HIGH_LEFT) * TILE, (y1 - TOP) * TILE, "-to", (left - x0) * TILE * s, (top - y0) * TILE * s,
                          "-zoom", s, "-compositingrule", "set")

    def animate(self, now):
        """The lamps, the steam and the boats all move when the water does, so the river is drawn once for all of them."""
        was = self.frame
        super().animate(now)
        if self.frame == was or not self.lit or self.drawn is None:
            return
        self.beat += 1
        self.old_way.animate(self.beat)
        c = self.app.canvas
        c.itemconfigure(self.steam, image=self.scaled(f"steam-{self.beat % STEAM_FRAMES}"))
        if self.beat % 2 == 0:
            for n, item in enumerate(self.lit):
                c.itemconfigure(item, image=self.scaled(f"dock-lamp-{(self.beat // 2 + n) % LAMP_FRAMES}"))
        for n, boat in enumerate(self.afloat):                 # riding the river at their moorings, a pixel's worth
            index, x, foot, dipped = boat
            dip = int(sin(self.beat * .42 + n * 1.9) > 0)
            if dip != dipped:
                boat[3] = dip
                item = self.places[index][0]
                self.places[index] = (item, x, foot + dip)
                c.coords(item, (x - self.drawn[0]) * self.scale, (foot + dip - self.drawn[1]) * self.scale)

    # --- coming and going --------------------------------------------------------------------------
    def enter(self):
        self.arrive(*ARRIVAL, "right")

    def arrive(self, x, y, direction):
        self.floor = self.open_floor()
        super().arrive(x, y, direction)

    def open_floor(self):
        return (floor() | self.old_way.floor()) - (self.fenns_tiles() if self.fenn_is_back() else set()) - roost.Roost.tiles("towpath")

    def exit_at(self, tile):
        return tile in (WAY_BACK, WAY_ON) or tile in DOOR_IN

    def leave(self):
        super().leave()
        self.shrine_item = self.steam = None
        self.boat, self.poles, self.wake = [], [], None
        self.afloat, self.lit = [], []
        self.camera = self.pan = self.run = None
        self.app.dialogue_actors.pop(FENN.name.casefold(), None)

    # --- what stands here ------------------------------------------------------------------------------
    def _stand(self):
        a = self.app
        yield from a.roost.stand_in(self, "towpath")
        yield from self.old_way.stand()
        for x, y in POSTS:
            yield (y + 1) * TILE, self._image(self.scaled("post"), (x + .5) * TILE, (y + 1) * TILE, "s")
        for (x, y), name in ((MARKER, "marker"), (CUT_MARKER, "marker-cut"), *((stone, "boundary") for stone in STONES)):
            yield (y + 1) * TILE, self._image(self.scaled(name), (x + .5) * TILE, (y + 1) * TILE, "s")
        for x, y in POSTS_UP:
            yield (y + 1) * TILE, self._image(self.scaled("keepers-post"), (x + .5) * TILE, (y + 1) * TILE + 1, "s")
        for x, y in CLAY_LAMPS:
            yield (y + 1) * TILE, self._image(self.scaled("clay-lamps"), x * TILE + 5, (y + 1) * TILE + 7, "sw")
        x, y = CREW_STEPS
        yield (y + 1) * TILE, self._image(self.scaled("hurdle"), (x + .5) * TILE, (y + 1) * TILE + 2, "s")
        x, y = SHRINE
        self.shrine_item = self._image(a.save_sphere_frames[0], (x + .5) * TILE, (y + .5) * TILE, "center")
        a.canvas.addtag_withtag("save_sphere", self.shrine_item)
        yield (y + 1) * TILE, self.shrine_item
        self.afloat = []
        for name, middle, foot, _, _ in BOATS:
            self.afloat.append([len(self.places), middle, foot, 0])
            yield foot, self._image(self.scaled(name), middle, foot, "s")
        for name, (x, y) in FREIGHT:
            yield (y + 1) * TILE, self._image(self.scaled(name), x * TILE, (y + 1) * TILE, "sw")
        yield CRANE_AT[1], self._image(self.scaled("dock-crane"), *CRANE_AT, "s")
        self.lit = [self._image(self.scaled("dock-lamp-0"), x, foot, "s") for x, foot in LAMPS]
        yield from ((foot, item) for (_, foot), item in zip(LAMPS, self.lit))
        self.steam = self._image(self.scaled("steam-0"), *STEAM_AT, "s")
        yield CRANE_AT[1], self.steam
        self.boat, self.poles, self.wake = [], [], None
        fenns = list(self._fenns_things())
        self.fenns = [item for _, item in fenns]
        yield from fenns
        if not self.fenn_is_back():
            yield from self._dregs()

    # --- Fenn ------------------------------------------------------------------------------------------
    def fenn_is_back(self):
        return bool(self.story.get("towpath_dregs_fled"))

    def fenn_is_up(self):
        """Whether he has carried his bench up to the keepers' door."""
        return bool((self.story.get("tomb") or {}).get("fenn"))

    def fenns_tiles(self):
        return {BENCH[0]} if self.fenn_is_up() else {FENN.tile, *BENCH}

    def _fenns_things(self):
        """What shuts the end of his path, up on the ledge, and whatever of his is at the port."""
        x, y = CART[0]
        if self.fenn_is_back() and self.fenn_is_up():
            yield (y + 1) * TILE, self._image(self.scaled("handcart"), (x + 1) * TILE + 3, (y + 1) * TILE + 1, "se")
        else:
            yield (y + 1) * TILE, self._image(self.scaled("hurdle"), (x + .5) * TILE + 2, (y + 1) * TILE + 1, "s")
        if self.fenn_is_back():
            yield from self._fenn()

    def _fenn(self):
        """Him and his bench, against the foot of the bluff, where nobody can be behind them."""
        a, (x, y), (left, _) = self.app, FENN.tile, BENCH[0]
        if self.fenn_is_up():
            yield (y + 1) * TILE, self._image(self.scaled("fenns-slate"), (left + .5) * TILE, (y + 1) * TILE - 2, "s")
            return
        if self.fenn_faces is None:
            assets = self.folder.parent
            self.fenn_faces = {way: frames[0] for way, frames in a._load_player(townsfolk.sheet(assets, FENN.key)).items()}
            portrait = assets / "portraits" / "cast" / f"{FENN.key}.png"
            if portrait.is_file():
                a.dialogue.register_portrait(FENN.name, portrait)
        yield (y + 1) * TILE, self._image(self.scaled("dock-bench"), left * TILE, (y + 1) * TILE, "sw")
        him = self._image(self.fenn_faces[FENN.facing], (x + .5) * TILE, (y + .5) * TILE, "center")
        a.dialogue_actors[FENN.name.casefold()] = (him, FENN.tile, self.fenn_faces)
        yield (y + 1) * TILE, him

    def _fenn_moves(self):
        """He is somewhere else now, and nobody is near enough to either place to have seen him go. (His things come after the
        boats in self.places, which know themselves by where they are in it.)"""
        c, gone = self.app.canvas, set(self.fenns)
        for item in gone:
            c.delete(item)
        self.standing = [thing for thing in self.standing if thing[1] not in gone]
        self.places = [place for place in self.places if place[0] not in gone]
        self.app.dialogue_actors.pop(FENN.name.casefold(), None)
        self.floor = self.open_floor()
        things = list(self._fenns_things())
        self.fenns = [item for _, item in things]
        for foot, item in things:
            c.tag_lower(item, self.app.player_item)
        self.standing = sorted([*self.standing, *things], key=lambda thing: thing[0])
        self.drawn = None

    def talk_to_fenn(self):
        """Whatever he has to say, and then his bench: Fenn buys what Merren doesn't."""
        a, story = self.app, self.story
        if not story.get("fenn_met"):
            story["fenn_met"] = True
            lines = [("Fenn", "Easy. If you're Dregs, your boat's gone. If you're not, you're my first customers all week."),
                     ("Retri", "The crane's boiler was still warm. That was you, leaving in a hurry?"),
                     ("Fenn", "Up the bluff, flat on my belly. I watched them go down the whole row. Oars, poles, valve wheels."),
                     ("Fenn", "They'd have had the crane, too, if they could have lifted it."),
                     ("Temur", "They're upriver now. They won't be back for it."),
                     ("Fenn", "Then I'm open. Fenn. I haul up what the river drops, and I buy what other people pull out of it."),
                     ("Fenn", "Toadstone, sunstone, lamp ash, old bronze. Merren's the one for silk and shale."),
                     ("Fenn", "But put something off a riverbed on that stall, and all you'll get is a shrug."),
                     ("Fenn", "And look at the big bottles while you're here. You'll want them, the way you're heading.")]
            if brothers.along(a, "Rando"):
                lines += [("Rando", "Now, about your prices, friend..."),
                          ("Fenn", "They're on the slate. The slate's stone. So am I.")]
        else:
            lines = self.fenns_bronze() or [("Fenn", "What did the river give you?")]
        self.say(*lines, then=self._open_bench)

    def fenns_bronze(self):
        """What he says the first time he sees any of it, wherever he is. Nothing after that."""
        if not self.app.materials.get("Drowned Bronze") or self.story.get("fenn_bronze"):
            return []
        self.story["fenn_bronze"] = True
        return [("Fenn", "That's bell bronze. That green doesn't come in under a hundred years."),
                ("Fenn", "My gran used to say there was a town under this river. You could hear it, some nights, if the water was low."),
                ("Retri", "What did she say it sounded like?"),
                ("Fenn", "Like somebody ringing for supper. ...Go on, then. Let's have it on the scale.")]

    def _open_bench(self):
        self.app.canvas.itemconfigure(self.app.dialogue_actors[FENN.name.casefold()][0], image=self.fenn_faces[FENN.facing])
        self.app._open_shop(traders.FENN)

    def _dregs(self):
        """The Dregs' boat with the three of them aboard, and their poles and her wake for later."""
        a, (bx, by) = self.app, BOAT_AT

        def aboard(image, dx, dy, foot, anchor="s"):
            item = self._image(image, bx + dx, by + dy, anchor)
            self.boat.append((item, dx, dy))
            return foot, item

        yield aboard(self.scaled("boat-glow"), 0, -4, by - 2 * TILE, "center")
        self.wake = aboard(self.scaled("wake-0"), -BOAT_LONG // 2 - 18, -4, by - 2 * TILE + 1, "center")
        yield self.wake
        self.wake = self.wake[1]
        yield aboard(self.scaled("dreg-boat"), 2, 8, by - TILE)
        for dx, dy, sheet, facing in CREW:
            if sheet not in self.crew:
                self.crew[sheet] = a._load_player(sheet)
            yield aboard(self.crew[sheet][facing][0], dx, dy, by - 8 + dy / 8)      # on her deck, back to front
        for n, (dx, dy) in enumerate(POLING):
            thing = aboard(self.scaled(f"pole-{n}"), dx, dy, by + n)
            self.poles.append(thing[1])
            yield thing
        for item in (self.wake, *self.poles):
            a.canvas.itemconfigure(item, state="hidden")

    def render(self, camera):
        super().render(camera)
        if self.run is not None and self.boat:
            now = time.monotonic()
            bx, by = self.boat_at(now)
            c, s = self.app.canvas, self.scale
            for item, dx, dy in self.boat:
                c.coords(item, (bx + dx - camera[0]) * s, (by + dy - camera[1]) * s)
            t = now - self.run[0]
            c.itemconfigure(self.wake, state="normal" if t > 1 else "hidden", image=self.scaled(f"wake-{int(t / .14) % 3}"))
            for n, item in enumerate(self.poles):                   # the two of them turn about, push and lift
                c.itemconfigure(item, state="normal", image=self.scaled(f"pole-{int(t / .42 + n * 1.5) % 3}"))

    # --- scenes ------------------------------------------------------------------------------------------
    def with_temur(self):
        return any(p["name"] == "Temur" for p in self.app.party)

    def say(self, *lines, then=None):
        """Show (speaker, text) lines. Temur's and the brothers' are left out while they are elsewhere."""
        a = self.app
        a.keys.clear()
        a.held_direction = None
        a.canvas.itemconfigure(a.interaction_hint, state="hidden")
        a.dialogue.show([DialogueLine(*line) for line in brothers.spoken(a, lines) if line[0] != "Temur" or self.with_temur()],
                        on_complete=then)

    def on_step(self, tile):
        """Start whatever this step walks into. True if it did."""
        if tile[1] > max(y for _, y in LANDING):               # over the river
            return False
        door = self.app.windehus.tomb.door
        if tile[0] >= FENN_UP_FROM and not self.fenn_is_up() and door.in_view():
            door.fenn_goes_up()                                 # they are headed for the tomb, and he has gone along the top
            self._fenn_moves()
        if tile[1] < 0:                                         # up on the ledge, and everything else happens on the road
            return False
        if tile[0] >= CUT_SEEN_FROM and self.with_temur() and not self.story.get("towpath_cut_marker"):
            self.story["towpath_cut_marker"] = True
            self.say(("Temur", "Retri, hold on. That marker in the bank."),
                     ("", "Pale slashes cross its old binding lines. The stone dust is still bright in them."),
                     ("Temur", "Veskar cuts, like the seal at the dig. Days old, not years. Someone did this on the way past."),
                     ("Retri", "Then the boat came this way. Keep to the bank."))
            return True
        if tile[0] >= DREGS_SEEN_FROM and not self.story.get("towpath_dregs_fled"):
            self.getaway()
            return True
        if tile[0] in TAG_SEEN_AT and self.story.get("towpath_dregs_fled") and not self.story.get("freight_tag"):
            self.story["freight_tag"] = True
            ledger = "p2" in ((self.story.get("workings") or {}).get("pages") or ())
            self.say(("", "A freight tag is nailed to the last post, where the Dregs' boat was tied. The writing is small and very neat."),
                     *FREIGHT_TAG,
                     ("Retri", "They chipped it."),
                     ("Temur", "For toads."),
                     ("Retri", "\"Mind the weir.\" That's a careful sort of person."),
                     ("Temur", "That's worse."),
                     ("Rando", "I've haggled with that sort. You walk off thinking you've won, and then you notice you've no trousers."),
                     ("Larvel", "That's the hand that paid our foreman to look the other way. I'd like to shake it. Hard."),
                     *((("Retri", "It's the same mark as the foreman's buyer. Hesk had it in the ledger."),) if ledger else ()))
            return True
        return False

    def getaway(self):
        """The Dregs at the last posts: they see who it is, and pole off upriver. The view is set once, on
        the party and the boat both, and holds there till she is out of it and gone."""
        a = self.app
        a.direction, a.walk_frame = "right", 0
        here = a.world_camera
        still = a._center_camera(*STILL_VIEW)

        def talk():
            self.say(("", "Past the landing a flatboat rides at the last posts under the bluff. Three men in moss green are lashing a tarp down over something that glows red."),
                     ("Temur", "Retri. That's Vetch."),
                     ("Vetch", "Well. The well boy and his courier. Come to buy a barrel?"),
                     ("Retri", "What's under the tarp, Vetch?"),
                     ("Vetch", "Freight. Paid for, and running late. Push off, lads!"),
                     ("", "Poles bite the riverbed. The flatboat swings out into the current."),
                     then=cast_off)

        def cast_off():
            a.screen = "level_scene"
            self.run = [time.monotonic(), back]

        def back():
            self.story["towpath_dregs_fled"] = True
            self._boat_gone()
            self._fenn_moves()                                  # back at his bench, by the time anybody walks that way
            self._pan_to(self.camera, BACK_SECONDS, after, goal=here, wait=GONE_SECONDS)

        def after():
            self.say(("Temur", "Upriver, with the stone. Past the headland there's nothing but the Hushwood."),
                     ("Retri", "The forest past the boundary stones? Branto used to say nobody comes back out of it the same."),
                     ("Temur", "Nobody from Windehus goes in at all. Not loggers, not hunters. The river's the only road through, and they've just taken it."),
                     ("Retri", "Then we take the bank. They're counting on nobody following them in there."),
                     ("Temur", "...Retri. The stair in the bluff. It goes up to a door, and there's keepers' marks on the posts."),
                     ("Temur", "If anyone wrote down how the binding holds, it's up there. It's on the way, if we want it."),
                     ("Retri", "Your call. But the boat won't wait."),
                     then=self._end_scene)

        self._pan_to(here, LOOK_SECONDS, talk, goal=still)

    def boat_at(self, now):
        """Where the boat is, px on the map, as it heads upriver."""
        if self.run is None:
            return BOAT_AT
        t = now - self.run[0]
        for (t0, x0, y0), (t1, x1, y1) in zip(BOAT_RUN, BOAT_RUN[1:]):
            if t <= t1:
                k = max(0.0, (t - t0) / (t1 - t0))
                k = k * k * (3 - 2 * k) if t0 == 0 else k
                return x0 + (x1 - x0) * k, y0 + (y1 - y0) * k + (1 if int(t * 3) % 2 else 0)
        return BOAT_RUN[-1][1:]

    def _pan_to(self, start, seconds, then, goal=None, wait=0):
        a = self.app
        a.screen = "level_scene"
        a.keys.clear()
        a.held_direction = None
        a.canvas.itemconfigure(a.interaction_hint, state="hidden")
        self.camera = start
        self.pan = [time.monotonic() + wait, seconds, start, start if goal is None else goal, then]

    def _boat_gone(self):
        """She is out of sight, and that is the last of her: nothing is left to put back at the posts."""
        gone = {item for item, _, _ in self.boat}
        for item in gone:
            self.app.canvas.delete(item)
        self.standing = [thing for thing in self.standing if thing[1] not in gone]
        self.places = [place for place in self.places if place[0] not in gone]
        self.boat, self.poles, self.wake = [], [], None

    def _end_scene(self):
        self.camera = None
        self.app._update_world()

    def hurry_scene(self):
        """The player pressed on: finish this move of the camera, or send the boat on its way."""
        if self.old_way.reel is not None:
            self.old_way.hurry()
        elif self.pan is not None:
            self.pan[0], self.pan[1] = time.monotonic(), 0
        elif self.run is not None:
            self.run[0] -= BOAT_RUN[-1][0] + 1      # and a little more, past any rounding

    def update_scene(self, now):
        a = self.app
        if self.old_way.reel is not None:
            self.old_way.update_scene(now)
            return
        if self.run is not None:
            a._update_world()                       # the boat moves; the view doesn't
            if now - self.run[0] >= BOAT_RUN[-1][0]:
                then = self.run[1]
                self.run = None
                then()
            return
        if self.pan is None:
            return
        started, seconds, start, goal, then = self.pan
        progress = min(1, max(0, (now - started) / seconds)) if seconds else 1
        ease = progress * progress * (3 - 2 * progress)
        camera = tuple(round((p + (q - p) * ease) * self.scale) / self.scale for p, q in zip(start, goal))
        if camera != self.camera:
            self.camera = camera
            a._update_world()
        if progress == 1:
            self.pan = None
            a.screen = "game"
            a.next_step_at = now
            then()

    # --- what the party can press ----------------------------------------------------------------------
    def hint(self, tile):
        if tile == SHRINE:
            return "SAVE"
        if self.old_way.hint(tile):
            return self.old_way.hint(tile)
        if self.app.roost.hint(tile):
            return self.app.roost.hint(tile)
        if self.fenn_is_back() and tile in self.fenns_tiles():
            return "READ" if self.fenn_is_up() else "TALK" if tile == FENN.tile else "INSPECT"
        if (tile in (MARKER, CUT_MARKER) or tile in MOORINGS or tile in LOCK_SIDE or tile in STONES
                or tile in (CREW_STEPS, CART[0], *POSTS_UP) or tile in FRONT or tile in CLAY_LAMPS or any(tile in tiles for _, _, _, tiles, _ in BOATS)):
            return "INSPECT"
        if tile == LAST_POST and self.story.get("freight_tag"):
            return "INSPECT"
        return None

    def interact(self):
        """Use whatever the party is facing. True if there was something."""
        a, tile = self.app, self.app._facing_tile()
        if tile == SHRINE:
            a._open_save_slots("save")
        elif a.roost.interact() or self.old_way.interact(tile):
            pass
        elif self.fenn_is_back() and self.fenn_is_up() and tile in self.fenns_tiles():
            self.say(("", SLATE_SEEN))
        elif self.fenn_is_back() and not self.fenn_is_up() and tile == FENN.tile:
            self.talk_to_fenn()
        elif self.fenn_is_back() and not self.fenn_is_up() and tile in BENCH:
            self.say(("", BENCH_SEEN))
        elif tile == CREW_STEPS:
            self.say(("", CREW_STEPS_SEEN), *(CREW_STEPS_LINES if self._first("crew steps") else ()))
        elif tile == CART[0]:
            up = self.fenn_is_back() and self.fenn_is_up()
            self.say(("", CART_SEEN if up else HURDLE_SEEN), *(CART_LINES if up and self.story.get("fenn_met") and self._first("cart") else ()))
        elif tile in POSTS_UP:
            self.say(("", POST_SEEN))
        elif tile in FRONT:
            self.say(("", FRONT_SEEN))
        elif tile in CLAY_LAMPS:
            self.say(("", CLAY_SEEN), *((("Temur", "We've got one at home. You light it, you set it down, and you walk back without looking round."),)
                                        if self._first("clay lamps") else ()))
        elif tile == MARKER:
            self.say(("", "An old Selvar river-marker. Its binding lines are worn soft, and whole."))
        elif tile == CUT_MARKER:
            self.say(("", "Fresh Veskar cuts across the binding lines. The dust in them hasn't weathered."))
        elif tile in MOORINGS:
            self.say(("", "A freight flatboat, sunk to its rails. The barrels in its hold are stamped FOUR GOLD."))
        elif tile == LAST_POST and self.story.get("freight_tag"):
            self.say(*FREIGHT_TAG)
        elif tile in CRANE:
            self.say(("", CRANE_SEEN if not self.fenn_is_back() else CRANE_BANKED if self.fenn_is_up() else CRANE_KEPT))
        elif tile in LOCK_SIDE:
            self.say(("", "An old barge lock, built for freight. Its gate hinges have been greased, and not long ago."))
        elif tile in STONES:
            self.say(("", "An old boundary stone, cut deep: HUSHWOOD. Under it, worn nearly smooth, WALK QUIET."),
                     ("Temur", "The keepers set these. My grandfather wouldn't even fish past them."))
        else:
            for _, _, _, tiles, seen in BOATS:
                if tile in tiles:
                    self.look_at_boat(seen)
                    return True
            return False
        return True

    def _first(self, what):
        """True the first time they look at it this visit."""
        first = what not in self.looked_at
        self.looked_at.add(what)
        return first

    def look_at_boat(self, seen):
        """Every boat on the river has been left without a way to move her. They work it out once."""
        lines = [("", seen)]
        if not self.tried_boats:
            self.tried_boats = True
            lines += [("Temur", "No oars, no poles, no valve wheels. Not on one of them."),
                      ("Retri", "Somebody went down the whole row. They didn't want to be followed by water."),
                      ("Temur", "Then we walk.")]
        self.say(*lines)
