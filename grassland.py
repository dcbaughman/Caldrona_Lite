"""Sunrest's guarded shelter and the western route around the mountain.

The fence round it is drawn by prepare_fences.py, a run at a time. It stands on the ground: whoever is south of the
front of it goes over it, and whoever is north of it goes behind (Cordon.render, Cordon.cover_walkers).
"""

from itertools import groupby

from dialogue import DialogueLine
import mill_road_map
from old_city import OLD_CITY_CHESTS
from river import BLOCKED as DEEP_WATER, RIVER
from ruins import BLOCKED as RUINS
from woods import BLOCKED as WOODS_BLOCKED, FIELD_SIZE, TRAIL_INSIDE, WEST_INSIDE, WOODS


ENTRANCE = (32, 2)
GATE = (32, 13)
KORWARD = (33, 12)
ROAD = {(32, y) for y in range(3, 18)} | {(x, 18) for x in range(7, 33)} | {(7, y) for y in range(3, 18)}
# The west road runs on north through a cut in the cliffs. Stepping into the cut leads to Windehus.
TOWN_ROAD = {(7, y) for y in range(3)}
FROM_TOWN = (7, 3)
FENCE = ({(x, 13) for x in range(23, 43)} |
         {(x, y) for x in (23, 42) for y in range(3, 13)}) - {GATE}
RIDGE = {(x, y) for y in range(3, 15)
         for x in range(12 + (y-3)//3, 23 - (y-3)//4)}
FRONT = min(x for x, _ in FENCE) * 16, (max(x for x, _ in FENCE) + 1) * 16      # map px, from one end of it to the other
CHOICES = ("Open the gate", "I'll prepare first")


class GrasslandInstance:
    width, height = FIELD_SIZE
    spawn = (32.5 * 16, 3.5 * 16)

    def __init__(self):
        self.floor = {(x, y) for y in range(3, self.height - 1)
                      for x in range(1, self.width - 1)} - FENCE - RIDGE - RUINS - DEEP_WATER - WOODS_BLOCKED
        self.floor -= {KORWARD} | set(OLD_CITY_CHESTS)
        self.floor |= set(TRAIL_INSIDE)          # through the watch's fence: sentry.py says when
        self.floor |= set(WEST_INSIDE)           # and the old gate west: drovers_gate.py does

    def walkable(self, px, py):
        return (int(px // 16), int(py // 16)) in self.floor

    @staticmethod
    def sheltered(tile):
        return 23 < tile[0] < 42 and 3 <= tile[1] < GATE[1]


class Cordon:
    TAG = "sunrest_cordon"
    MAP = "windehus_map"
    ART = ("side", "west", "east", "gate", "gate-open")     # assets/grassland/fence-<name>.png
    TOP, FOOT, HIGH = 40, (GATE[1] + 1) * 16, 22            # map px: how far up the sides run, and the foot and height of the front

    def __init__(self, app, art, scale, faces):
        self.app, self.scale = app, scale
        c = app.canvas
        west, east = min(x for x, _ in FENCE), max(x for x, _ in FENCE)
        piece = lambda name, x, y: (c.create_image(0, 0, image=art[name], anchor="nw", state="hidden", tags=self.TAG), x * 16, y)
        top = self.FOOT - self.HIGH
        self.sides = [piece("side", x, self.TOP) for x in (west, east)]
        self.guard = c.create_image(0, 0, image=faces["down"], state="hidden", tags=self.TAG)
        self.front = [piece("west", west, top), piece("east", GATE[0] + 1, top)]
        self.leaf = [piece("gate", GATE[0], top), piece("gate-open", GATE[0] - 1, top)]
        self.gate, self.back = (item for item, _, _ in self.leaf)

    def render(self, camera):
        a = self.app
        c = a.canvas
        cx, cy = camera
        here = a.outdoors and not getattr(a, "in_town", False)
        c.itemconfigure(self.TAG, state="normal" if here else "hidden")
        if not here:
            return
        c.tag_lower(self.TAG, "world_party")                 # on the ground, under everybody
        x, y = KORWARD
        c.coords(self.guard, ((x+.5)*16-cx)*self.scale, ((y+.5)*16-cy)*self.scale)
        for item, x, y in (*self.sides, *self.front, *self.leaf):
            c.coords(item, (x-cx)*self.scale, (y-cy)*self.scale)
        c.itemconfigure(self.gate if a.cordon_open else self.back, state="hidden")

    def cover_walkers(self):
        """Whoever is close behind the front of it goes under it. Run once they are drawn."""
        a, c = self.app, self.app.canvas
        if not a.outdoors or getattr(a, "in_town", False):
            return
        lowest = self.front[0][0]
        for x, y, walker in sorted(a.field_walkers, key=lambda w: -w[1]):
            if self.FOOT - self.HIGH - 8 < y + 8 < self.FOOT - 2 and FRONT[0] - 16 < x < FRONT[1] + 16:
                c.tag_lower(walker, lowest)

    def talk(self):
        a = self.app
        if a.cordon_open:
            if a.letter.talk():
                return
            a.dialogue.show([DialogueLine("Korward", "West below the ridge, then north for Windehus."
                                          if (a.cave_story.get("mill_road") or {}).get("beacon") else
                                          "West below the ridge, then north for Windehus. Keep to the road. The lamps are still out.")],
                            on_complete=self.show_map)
            return
        lines = []
        if not a.route_map:
            lines.extend([
                DialogueLine("Korward", "Hold there. What brought you to the quarry?"),
                *((DialogueLine("Retri", "I was carrying mill bearings to Windehus. A friend went into the cave ahead of me, and then the roof came down."),
                   DialogueLine("Retri", "I went in after him. I can't get back the way I came."))
                  if a.cave_story.get("trail_search") else
                  (DialogueLine("Retri", "I was carrying mill bearings to Windehus. Then I heard someone call from inside the cave."),
                   DialogueLine("Retri", "I went in to help. The roof came down behind me. I can't get back the way I came."))),
                DialogueLine("Korward", "Then take my map. Follow the road west below the ridge. Turn north once you're around the mountain."),
                DialogueLine("Korward", "It's a fair way, and the road lamps have been dark for weeks. The beacon went first."),
                DialogueLine("Retri", "That's my other job. I've still got the oil."),
                DialogueLine("", "Received the Windehus route map. Press M to view it."),
                DialogueLine("Korward", "Past this gate, watch the long grass. Stock up on Potions and a Remedy from Merren. If a ram lowers its head, guard."),
            ])
        lines.append(DialogueLine("Korward", "Ready for me to open the gate?"))
        a.dialogue.show(lines, on_complete=self.offer)

    def offer(self):
        a = self.app
        a.route_map = True
        a.screen = "cordon_choice"
        a.keys.clear()
        a.held_direction = None
        self.select(1)

    def select(self, choice):
        self.choice = choice
        self.app.dialogue.draw_choice(CHOICES, choice)

    def choose(self):
        a = self.app
        a.dialogue.clear()
        a.screen = "game"
        if self.choice == 0:
            a.cordon_open = True
            a.encounters.reset()
            self.render(a.world_camera)
            a.dialogue.show([DialogueLine("Korward", "Gate's open. Keep the ridge on your right.")])

    def show_map(self):
        """Korward's map: the fields at the foot of it, and the Mill Road above them as far as Windehus. A red dot for the party."""
        a = self.app
        a.screen = "route_map"
        c, tag = a.canvas, self.MAP
        ink, rock, water, wood = "#3e3023", "#857555", "#7f9c98", "#6f7a4c"
        c.create_rectangle(247, 25, 713, 515, fill="#30291f", outline="#9e8456", width=4, tags=tag)
        c.create_rectangle(259, 37, 701, 503, fill="#d0b883", outline="#634b30", width=2, tags=tag)
        c.create_text(480, 64, text="ROAD TO WINDEHUS", font=a._font(27, True), fill=ink, tags=tag)
        left, top, east, south = 286, 114, mill_road_map.TO_FIELDS_EAST, mill_road_map.HEIGHT        # px of the corner; and where the fields begin, in its tiles
        paper = lambda x, y: (left + x * 3.5, top + y * 4)

        def patch(x0, x1, y, colour):
            c.create_rectangle(*paper(x0, y), *paper(x1, y + 1), fill=colour, outline="", tags=tag)

        def country(row, y, first=0):
            """A row of marks, a run of the same at a time."""
            colours = {"B": rock, "R": rock, "T": wood, "~": water, "F": water}
            for mark, run in groupby(enumerate(row, first), key=lambda tile: colours.get(tile[1])):
                tiles = [x for x, _ in run]
                if mark:
                    patch(tiles[0], tiles[-1] + 1, y, mark)

        for y, row in enumerate(mill_road_map.MAP):
            country(row + "B" * (110 - len(row)), y)
        for y in range(21):                                      # the rest runs off below the road, under the directions
            tiles = {**dict.fromkeys(WOODS, "T"), **dict.fromkeys(RIDGE, "B"), **dict.fromkeys(RIVER, "~")}
            row = [("." if (x, y) in TOWN_ROAD else tiles.get((x, y), "B" if y < 3 else ".")) for x in range(110 - east)]
            country(row, south + y, east)
        route = [(32, 3), (32, 18), (7, 18), (7, 0)]
        route = [paper(x + east + .5, y + south + .5) for x, y in route] + [paper(x + .5, y + .5) for x, y in mill_road_map.TURNS]
        c.create_line(*(v for spot in route for v in spot), fill="#824936", width=3, arrow="last", tags=tag)
        c.create_line(*paper(0, 31.5), *paper(14.5, 31.5), fill="#824936", width=1, tags=tag)
        for text, x, y, anchor in (("WINDEHUS", 44.5, -3, "center"), ("SUNREST", 84, 65, "w"), ("BEACON", 40, 36, "w"), ("WEST ROAD", 5, 41, "w"),
                                   ("THE RIDGE", 88, 30, "center")):
            c.create_text(*paper(x, y), text=text, anchor=anchor, font=a._font(17), fill=ink, tags=tag)
        x, y = paper(36, 36)
        c.create_rectangle(x - 4, y - 5, x + 4, y + 5, fill="#f0e2b4", outline=ink, width=2, tags=tag)
        here = self._on_the_map()
        if here:
            x, y = paper(*here)
            c.create_rectangle(x - 5, y - 5, x + 5, y + 5, fill="#c33719", outline="#f0e2b4", width=2, tags=tag)
        c.create_text(481, 452, text="West below the ridge, then north.", font=a._font(19), fill=ink, tags=tag)
        c.create_text(481, 482, text="ENTER / CROSS · CLOSE", font=a._font(17), fill=ink, tags=tag)

    def _on_the_map(self):
        """Where the party is on it, in its tiles, or None if they have gone off the edge of the paper."""
        a = self.app
        x, y = a._world_tile()
        if a.in_town:
            return (x + .5, y + .5) if a.windehus.road.inside else None
        return (x + .5 + mill_road_map.TO_FIELDS_EAST, y + .5 + mill_road_map.HEIGHT) if a.outdoors and y < 21 else None

    def close_map(self):
        a = self.app
        a.canvas.delete(self.MAP)
        a.screen = "game"
        a.keys.clear()
        a.held_direction = None
