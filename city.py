"""Velakanta, the sunken city: the visit. Where everything stands, how high, and every word on its walls
are in city_map.py; seal.py is the puzzle on two of its lamps and on the store's door.

What happens, in the order the river lets it:
    the avenue         two teaching stones, for the two glyphs on the key. Set them in the first lamp
    the market         comes up out of the river when it lights. The second lamp wants what is cut on the wall
    the songhouse      the same again. Its lamp has no sockets: five bells, and a verse that says their order
    the low road       the store, and the long stair to the chapel in the fields, which opens from below

Nine of the houses open off the streets (city_rooms.py): through() goes in and out of them, and the view stands
still while the party is in one. What there is to search in them pays out once, as the chests do.

Each lamp that lights sends the river down a terrace: the view goes down the steps with it (drain-*.png),
and what was under it can be walked on. What still stands in the water is drawn beneath it.

Progress is app.cave_story["city"]. The way in, through the tomb, is river_key.py; the way out is
chapel_stair_open, which ChapelStair draws in the fields. keepers_verse is the verse, once the bells have
rung it, and once the Drowned Colossus has been answered Temur has the notes as well: the black thorn
won't let anybody by without them (thorn_song.py, odras_flute.py), so the way upriver goes through here.

The great door at the top of the city does not have to be opened. It wants the shabti out of Den Mother's
Lair, and what is behind it is still to be made: the Forgotten Sixth. The bells are answered from there
once all five have rung, and the door, the night book and the shabti's own page point the same way.
"""
import math
import time
import tkinter as tk

import arms
import city_map as M
from city_rooms import GOLD, RP
from consumables import item_gain_text
from dialogue import DialogueLine
from loot import loot_name
import odras_flute
from research import initialize_research
from seal import SealPuzzle
import shabti
from spillway import FRAMES, TILE, Underground
import thorn_song
from towpath import upriver_objective

TAG = "city"
STAIR, VERSE = "chapel_stair_open", "keepers_verse"          # in the cave story
COLOSSUS_FLAG = "colossus_defeated"
WAKE_SECONDS = 3.85
WAKE_FX_TAG = "city_wake_fx"
WAKE_CENTER = (32 * TILE, 40 * TILE)                         # center of the engraved Songhouse rings (native px)
WAKE_VIEW = (WAKE_CENTER[0] - 160, WAKE_CENTER[1] - 90)      # frames all five bells, the lamp, and the cracked ring
WAKE_ZONE = (25, 36, 38, 44)                                 # Songhouse retry ring; leaves the Shrine (22, 44) safe
# Haunting bell-chime awakening melody using real bell WAVs (D4, A4, D5, E5, F#5, tritone G#2):
#   (offset_s, bells, volume, triggers_rumble)
WAKE_CHIMES = (
    (0.05, ("dorma",), 0.72, True),
    (0.45, ("shala",), 0.75, False),
    (0.83, ("rivo",), 0.78, False),
    (1.18, ("luma",), 0.80, False),
    (1.52, ("kanta",), 0.86, False),
    (1.96, ("luma",), 0.80, False),
    (2.30, ("rivo",), 0.82, False),
    (2.64, ("shala",), 0.86, False),
    (3.04, ("dorma", "dull"), 0.94, True),
)
# Deterministic branching tile-crack fissures radiating 360° from WAKE_CENTER across the Songhouse rings (native px).
WAKE_CRACKS = (
    ((0, 0), (-18, -4), (-34, -10), (-56, -12), (-78, -18), (-100, -20), (-124, -28)),
    ((0, 0), (16, -6), (36, -8), (58, -14), (80, -16), (104, -22), (124, -26)),
    ((0, 0), (-12, 12), (-26, 22), (-46, 34), (-64, 46), (-86, 52)),
    ((0, 0), (14, 14), (30, 24), (48, 36), (70, 46), (92, 54)),
    ((0, 0), (-4, 16), (-6, 30), (-2, 46), (-8, 60), (-4, 72)),
    ((0, 0), (6, 16), (10, 32), (8, 48), (12, 62)),
    ((0, 0), (-20, 6), (-42, 10), (-68, 12), (-96, 18)),
    ((0, 0), (20, 4), (44, 8), (72, 14), (98, 20)),
    # North-reaching fractures so the entire carved stone circle splits behind the lamp.
    ((0, 0), (-10, -18), (-22, -34), (-34, -52), (-44, -68)),
    ((0, 0), (12, -18), (24, -36), (38, -54), (48, -70)),
    ((0, 0), (-2, -22), (-6, -40), (2, -58), (0, -76)),
    ((0, 0), (-28, -16), (-50, -32), (-70, -48), (-88, -60)),
    ((0, 0), (30, -16), (52, -30), (72, -46), (92, -58)),
    # Secondary forks branching along flagstone seams.
    ((-34, -10), (-42, -26), (-58, -34)),
    ((36, -8), (44, -24), (62, -32)),
    ((-56, -12), (-68, -28), (-82, -36)),
    ((58, -14), (70, -28), (86, -34)),
    ((-22, -34), (-38, -44), (-54, -56)),
    ((24, -36), (40, -44), (56, -56)),
    ((-46, 34), (-58, 22), (-74, 24)),
    ((48, 36), (62, 22), (76, 26)),
    ((-26, 22), (-30, 40), (-44, 52)),
    ((30, 24), (34, 42), (48, 54)),
    ((-6, 30), (-20, 38), (-28, 52)),
    ((10, 32), (24, 42), (34, 54)),
    ((-42, 10), (-52, 2), (-66, 0)),
    ((44, 8), (56, 0), (70, -4)),
)
LAMP_MS = (170, 210, 160, 200)
BEACON_SECONDS = .17
OPEN_SECONDS = 1.5
# How a lamp's scene goes: it catches, the view goes down the steps, the river goes with it, and back.
CATCH, GLIDE, FALL, REST, BACK = 1.0, 1.3, 3.4, .6, 1.2
SCENE = CATCH + GLIDE + FALL + REST + BACK
MUSIC_BACK = 1.6                                             # the river goes down without music; this is it coming back after
LOOK_OUT, LOOK_BACK = 3.6, 2.0                              # the first sight of it, along the avenue and home again
RAIL_VIEW = (M.drain_view("avenue")[0], 128)                # as far as it goes: doorways, the lamp, and the river below
RAISE = 1.6                                                  # the slab over the chapel stair

FACES = {(x, y - 1): key for key, (tiles, _) in M.MURALS.items() for x, y in tiles}
GREAT_FACE = frozenset((x, y - 1) for x, y in M.GREAT_DOOR)
LAMP_AT = {(x + dx, y): key for key, ((x, y), _) in M.GREAT_LAMPS.items() for dx in (0, 1)}
BELL_AT = {tile: word for word, tiles in M.BELLS.items() for tile in tiles}
SEAL_AT = {tile: key for key in M.DOORS for tile in M.seal_tiles(key)}

# The first time down. What it is, the party has to find out: this only says where to start looking.
FIRST_SIGHT = (("", "The stair goes a long way down, and the air that comes up it smells of the river."),
               ("", "Then there are lamps. Hundreds of them, small and blue, and nobody has ever put them out."),
               ("Temur", "It's a street."))
FROM_THE_RAIL = (("", "Houses, shoulder to shoulder, with every door standing open and not a footprint in the dust."),
                 ("", "Past the railing the street goes on down, flight after flight, with the river lying on top of it."),
                 ("Retri", "It's a lot of streets."))
WHERE_TO_START = (("Temur", "The paving in the fields. The statue, the fountain. That's no ruin. That's the roof."),
                  ("Temur", "Father knows every story about the keepers. This isn't in any of them."),
                  ("Retri", "Then we'll have to ask the houses."))
LIT = {
    "avenue": (("", "The river goes down the steps one at a time, like somebody backing out of a room."),
               ("Temur", "It moved. It moved for a lamp."),
               ("Retri", "There's a market down there. And another lamp.")),
    "market": (("", "The water draws off the next street, and off the roofs, and stands there waiting."),
               ("Temur", "They never had a wall to keep it out. Just somebody to mind the lamps."),
               ("Retri", "And then one night there wasn't.")),
}
SUNG = (("", "The bells go on by themselves, each into the next, until it isn't five notes any more."),
        ("", "Under the songhouse the last of the river lets go of the steps."))
SUNG_TEMUR = (*(("Temur", line) for line in thorn_song.FIRST_VERSE),
              ("Temur", "That's how it starts. Every tablet I've ever logged has the end of it. Nobody's got the start."),
              ("Retri", "You'd better write it down."),
              ("Temur", "I won't need to."))
LEARNED = (("", "The five notes go round again, softer. Temur lifts the flute, and gives them back."),
           ("Temur", "That's it. That's all of it. That's what she asked with."))
LEARNED_ALONE = (("", "The five notes go round again, softer. Temur hums them back until he has them."),
                 ("Temur", "I've got it. I just haven't got anything to play it on."))
# The Forgotten Sixth: something behind the great door answers the other five. Nobody has to go and see.
SIXTH = (("", "Far up the steps, from behind the great door, a sixth note answers."),
         ("Retri", "What was that one?"),
         ("Temur", "I don't know. There are only five bells in here."))
SIXTH_BOOK = (("Temur", "Sixth bell. The songhouse only has five."),)
SUNG_ALONE = (("Retri", thorn_song.FIRST_VERSE[0]), ("Retri", "...Temur ought to hear this."))


class City(Underground):
    title, tag, map = M.NAME, TAG, M

    def __init__(self, app, assets, scale):
        self.lamp_images = None
        super().__init__(app, assets / "city", scale, self._lamps, size=(M.WIDTH, M.HEIGHT), floor=M.floor(),
                         strips=(), lamps=M.LAMPS)
        self.tomb_folder = assets / "tomb"                   # its glyphs, its sockets and its lamps' flame
        audio = assets / "audio"
        self.rumble, self.catch, self.falls = audio / "selvar-rumble.wav", audio / "trail-lamp.wav", audio / "river-falls.wav"
        self.bells = {word: audio / f"bell-{word}.wav" for word in M.BELLS}
        self.wrong = audio / "bell-dull.wav"
        self.items = {}
        self.rung = []                                       # the bells struck so far, while they are right
        self.beacons = []
        self.beacon_frame = 0
        self.camera = None
        self.puzzle = None
        self.scene = None                                    # [which: a lamp's key, "store", "stair" or "glide"; when it began]
        self.glide = None                                    # (seconds, the points the view goes by, what comes after)
        self.step = -1                                       # how far the river has got, in that scene
        self.awakening = None                                # [when started, chimes played, start_camera]
        self.boss_pending = False
        self.boss_just_beaten = False
        self._colossus_retreated = False

    def picture(self, name):
        if name not in self.art and not (self.folder / f"{name}.png").exists():
            self.art[name] = tk.PhotoImage(master=self.app.root, file=str(self.tomb_folder / f"{name}.png"))
        return super().picture(name)

    def _lamps(self):
        if self.lamp_images is None:
            self.lamp_images = [self.scaled(f"lamp-{frame}") for frame in range(len(LAMP_MS))]
        return self.lamp_images, LAMP_MS

    def water_layers(self, frame):
        return (f"water-{self.level}-{frame}",)

    # --- progress ------------------------------------------------------------------------------------
    @property
    def progress(self):
        """What the party has done here. Read this freely; change it through record()."""
        return self.app.cave_story.get("city") or M.fresh_progress()

    def record(self, *flags, **found):
        progress = self.app.cave_story.setdefault("city", M.fresh_progress())
        for flag in flags:
            progress[flag] = True
        for key, value in found.items():
            if value not in progress[key]:
                progress[key].append(value)

    @property
    def level(self):
        """How many terraces the river has gone down: one for each lamp alight."""
        return len(self.progress["lamps"])

    @property
    def stair_open(self):
        return bool(self.app.cave_story.get(STAIR))

    def known(self):
        """The words Retri can read, the tomb's and these, in the order the sockets turn through them."""
        words = {*self.progress["words"], *(self.app.cave_story.get("tomb") or {}).get("words", ())}
        return [word for word in M.WORDS if word in words]

    def is_open(self, key):
        return key in self.progress["seals"]

    def walkable(self, px, py):
        tile = int(px // TILE), int(py // TILE)
        if tile not in self.floor or not M.dry(tile, self.level):
            return False
        return tile not in SEAL_AT or self.is_open(SEAL_AT[tile])

    def location(self):
        return f"{M.NAME} \u00b7 {M.room(self.app._world_tile())}"

    def objective(self):
        if self.level < len(M.LAMP_ORDER):
            return f"Light the keepers' lamps ({self.level} of {len(M.LAMP_ORDER)})"
        if not self.app.cave_story.get(COLOSSUS_FLAG):
            return thorn_song.ANSWER_CITY
        if not self.stair_open:
            return "Take the low road to the long stair"
        return upriver_objective(self.app.cave_story)

    def with_temur(self):
        return any(person["name"] == "Temur" for person in self.app.party)

    # --- coming and going ------------------------------------------------------------------------------
    def arrive(self, x, y, direction):
        super().arrive(x, y, direction)
        self._frame((x, y))

    def _frame(self, tile):
        """In a room the view stands still, with the room in the middle of it. Out in the streets it goes with the
        party, and stops where the streets do."""
        house = M.indoors(tile)
        self.camera = M.room_view(house) if house else None
        self.height = M.HEIGHT if house else M.STREETS

    def enter(self, half=0):
        """Down from the tomb, on the side of the stair they came through the door on."""
        x, y = M.ARRIVAL
        self.arrive(x + half, y, "down")
        if not self.progress["entered"]:
            self.record("entered")
            self.say(*FIRST_SIGHT, then=self._look_out)

    def _look_out(self):
        """The view goes along the avenue ahead of them, to the railing and what is under it, and comes back."""
        home, rail = self.app.world_camera, RAIL_VIEW
        by = rail[0] + 150, 84                               # past the houses first, and only then down
        back = lambda: self._glide(LOOK_BACK, (rail, by, home), lambda: (self._frame(self.app._world_tile()), self.say(*WHERE_TO_START)))
        self._glide(LOOK_OUT, (home, by, rail), lambda: self.say(*FROM_THE_RAIL, then=back))

    def climb_down(self, half=0):
        """Down from the chapel in the fields."""
        x, y = M.FROM_CHAPEL
        self.arrive(x + half, y, "down")

    def exit_at(self, tile):
        return (tile in M.WAY_IN or tile in M.DOORWAYS or tile in M.WAYS_OUT
                or tile in M.CHAPEL_DOOR and self.stair_open)

    def through(self, door):
        """In at a house's doorway, or out of it again. False if this is one of the ways out of the city."""
        if door in M.DOORWAYS:
            (x, y), direction = M.ROOM_DOOR[M.DOORWAYS[door]], "up"
            y -= 1
        elif door in M.WAYS_OUT:
            (x, y), direction = M.STREET_DOOR[M.WAYS_OUT[door]], "down"
            y += 1
        else:
            return False
        a = self.app
        a.x, a.y, a.direction = (x + .5) * TILE, (y + .5) * TILE, direction
        a._area_step_latch = True
        a.encounters.reset()
        self._frame((x, y))
        a._update_world(force=True)
        return True

    # --- what stands here -------------------------------------------------------------------------------
    def _things(self):
        """(name, picture, middle in px, the row it stands on, a tile it stands on) for all of it, back to front."""
        a = self.app
        middle = lambda x: x * TILE + TILE // 2
        out = [(("stone", word), "", middle(x), y, (x, y)) for (x, y), word in M.STELES.items()]
        out += [(("chest", key), "", middle(x), y, (x, y)) for (x, y), (key, _) in M.CHESTS.items()]
        out += [(("shrine", x), a.save_sphere_frames[0], middle(x), y, (x, y)) for x, y in M.SHRINES]
        out += [(("bell", word), "", (tiles[0][0] + tiles[-1][0] + 1) * TILE // 2, tiles[0][1], tiles[0])
                for word, tiles in M.BELLS.items()]
        out += [(("lamp", key), self.scaled(f"lamp-{key}"), (x + 1) * TILE, y, (x, y)) for key, ((x, y), _) in M.GREAT_LAMPS.items()]
        for name, tiles in (("statue", M.STATUES), ("pillar", M.PILLARS), ("post", M.POSTS), ("jars", M.JARS),
                            ("bollard", M.BOLLARDS)):
            out += [((name, x, y), self.scaled(name), middle(x), y, (x, y)) for x, y in tiles]
        out += [(("stall", x, y), self.scaled("stall"), (x * 2 + 3) * TILE // 2, y, (x, y)) for x, y in M.STALLS]
        out += [(("rail", i), self.scaled(f"rail-{i}"), (left + right + 1) * TILE // 2, row, (left, row))
                for i, (left, right, row) in enumerate(M.RAILS)]
        return sorted(out, key=lambda thing: (thing[3], thing[0][0] == "rail"))

    def _place(self):
        """The base level's, but in two lots: what the river covers goes under it, and the rest over."""
        a, c = self.app, self.app.canvas
        images, _ = self.lanterns()
        self.drawn = None
        self.places, self.flames, self.standing, self.beacons = [], [], [], []
        self.items.clear()
        things, surface = self._things(), M.SURFACES[self.level]
        under = lambda tile: M.HEIGHTS[tile[1]][tile[0]] < surface

        def flames(drowned):
            for i, (x, y) in enumerate(self.lamps):
                if under((x, y)) == drowned:
                    self.flames.append([self._image(images[0], x * TILE - 8, y * TILE - 32), i * 330, 0])

        def put(name, image, x, row):
            item = self.items[name] = self._image(image, x, (row + 1) * TILE, "s")
            if name[0] == "shrine":
                c.addtag_withtag("save_sphere", item)
            return item

        c.prepare_image(self.scaled("pool"))                 # slow to make, and wanted the moment a lamp catches
        for key in self.progress["lamps"]:
            self._shine(key)
        if self.stair_open:
            self._image(self.scaled("day"), M.CHAPEL_DOOR[0][0] * TILE - 2 * TILE, 29 * TILE)
        for key in M.DOORS:
            x0, y0 = M.SEALS[key][0] * TILE - 6, M.SEALS[key][1] * TILE - 4
            self.items["seal", key] = self._image("", x0, y0)
        flames(True)
        for name, image, x, row, tile in things:
            if under(tile):
                put(name, image, x, row)
        self.boxes = tuple(M.strips(self.level))
        self.water = [[box, self._image("", box[0] * TILE, box[1] * TILE), None] for box in self.boxes]
        self.items["falling"] = self._image("", 0, 0)
        flames(False)
        c.tag_lower(TAG, a.player_item)
        for name, image, x, row, tile in things:             # each goes just under the party, so over the last
            if not under(tile):
                item = put(name, image, x, row)
                c.tag_lower(item, a.player_item)
                self.standing.append(((row + 1) * TILE + (name[0] == "rail"), item))
        for i, (x, y) in enumerate(M.POSTS):                 # the lamp posts' flames, in their cups
            item = self._image(images[0], x * TILE - 8, (y + 1) * TILE - 41)
            self.flames.append([item, i * 410, 0])
            c.tag_lower(item, a.player_item)
            self.standing.append(((y + 1) * TILE + .5, item))
        for key in self.progress["lamps"]:
            self._light_up(key)
        self.standing.sort(key=lambda thing: thing[0])
        self.sync()

    def _shine(self, key):
        """A lit lamp's light on the paving round it, which goes under everything."""
        (x, y), _ = M.GREAT_LAMPS[key]
        return self._image(self.scaled("pool"), (x + 1) * TILE, (y + 1) * TILE - 8, "center")

    def _light_up(self, key):
        """The flame in a great lamp's glass."""
        (x, y), _ = M.GREAT_LAMPS[key]
        item = self._image(self.scaled("beacon-0"), (x + 1) * TILE, (y + 1) * TILE - 45, "center")
        self.app.canvas.tag_lower(item, self.app.player_item)
        self.beacons.append(item)
        self.standing.append(((y + 1) * TILE + .5, item))

    def sync(self):
        """Make everything that changes look the way the story says it should."""
        a, c, p = self.app, self.app.canvas, self.progress
        for word in M.STELES.values():
            c.itemconfigure(self.items["stone", word],
                            image=self.scaled(f"stone-{word}-rubbed" if word in p["words"] else f"stone-{word}"))
        for key, _ in M.CHESTS.values():
            c.itemconfigure(self.items["chest", key], image=a.chest_images[int(key in p["chests"])])
        sung = "songhouse" in p["lamps"]
        for word in M.BELLS:
            c.itemconfigure(self.items["bell", word], image=self.scaled(f"bell-{word}-lit" if sung or word in self.rung else f"bell-{word}"))
        for key in M.DOORS:
            shut = not self.is_open(key)
            c.itemconfigure(self.items["seal", key], state="normal" if shut else "hidden",
                            image=self.scaled(f"seal-{key}-0") if shut else "")

    def _again(self):
        """Set the whole level up afresh, once the river has moved."""
        for strip in self.water:
            self._let_go(strip)
        self.app.canvas.delete(TAG)
        self._place()

    def leave(self):
        super().leave()
        self.app.canvas.delete(WAKE_FX_TAG)
        self.items.clear()
        self.beacons.clear()
        self.rung.clear()
        self.scene = self.glide = self.camera = None
        self.awakening = None
        self._colossus_retreated = False

    def on_step(self, tile):
        """Re-awaken the Drowned Colossus if the Songhouse is lit and it has not yet fallen."""
        x, y = tile
        x0, y0, x1, y1 = WAKE_ZONE
        inside_zone = x0 <= x <= x1 and y0 <= y <= y1
        if not inside_zone:
            self._colossus_retreated = False
            return False
        if ("songhouse" not in self.progress["lamps"]
                or self.app.cave_story.get(COLOSSUS_FLAG)
                or self.scene or self.awakening or self._colossus_retreated):
            return False
        self._wake_colossus()
        return True

    def finish_battle(self, model, outcome):
        """Record The Drowned Colossus's defeat (or pause retry trigger if fled)."""
        if outcome == "defeat":                              # they wake somewhere else: out in the streets, or in a room
            self._frame(self.app._world_tile())
        if not self.boss_pending:
            return
        self.boss_pending = False
        if outcome == "victory":
            self.app.cave_story[COLOSSUS_FLAG] = True
            self.boss_just_beaten = True
        elif outcome == "fled":
            self._colossus_retreated = True

    def after_battle(self):
        if self.boss_just_beaten:
            self.boss_just_beaten = False
            self.sync()
            self.app._update_world()
            self.say(("", "The cracked blue light sinks back under the Songhouse stones. All five bells settle into a quiet hum."),
                     ("Temur", "That wasn't a keeper's ward. That was the city itself waking up when we finished the verse."),
                     ("Retri", "And it still let us pass. Come on—the low road's open."),
                     *(LEARNED if odras_flute.held(self.app.cave_story) else LEARNED_ALONE),
                     ("", f"Learned: {odras_flute.SONG}, five notes."),
                     *SIXTH)
        elif self._colossus_retreated:
            self.say(("", "The light recedes down through the seams. Step clear of the ring to breathe, or touch the lamp when ready."))

    def animate(self, now):
        super().animate(now)
        frame = int(now / BEACON_SECONDS) % 4
        if frame != self.beacon_frame:
            self.beacon_frame = frame
            for item in self.beacons:
                self.app.canvas.itemconfigure(item, image=self.scaled(f"beacon-{frame}"))

    # --- talk ---------------------------------------------------------------------------------------------
    def say(self, *lines, then=None):
        """Show (speaker, text) lines. Temur's are left out while Temur is elsewhere."""
        a = self.app
        a.keys.clear()
        a.held_direction = None
        a.canvas.itemconfigure(a.interaction_hint, state="hidden")
        a.dialogue.show([DialogueLine(*line) for line in lines if line[0] != "Temur" or self.with_temur()],
                        on_complete=then)

    def _first(self, name):
        """True the first time something is read, and remembers it."""
        first = name not in self.progress["read"]
        self.record(read=name)
        return first

    # --- what the party can press ---------------------------------------------------------------------------
    def hint(self, tile):
        p = self.progress
        if tile in M.SHRINES:
            return "SAVE"
        if tile in M.STELES:
            return "READ" if M.STELES[tile] in p["words"] else "RUB"
        if tile in LAMP_AT:
            return "INSPECT" if LAMP_AT[tile] in p["lamps"] or LAMP_AT[tile] not in M.SEALS else "SEAL"
        if tile in BELL_AT:
            return f"{M.WORDS[BELL_AT[tile]].upper()} BELL"
        if tile in SEAL_AT and not self.is_open(SEAL_AT[tile]):
            return "SEAL"
        if tile in M.CHESTS:
            return None if M.CHESTS[tile][0] in p["chests"] else "OPEN"
        if tile in M.CHAPEL_DOOR and not self.stair_open:
            return "UNBAR"
        if tile in M.LOOK_AT:
            key = M.LOOK_AT[tile]
            return "INSPECT" if key in p["chests"] else M.LOOKS[key].label
        return "READ" if tile in FACES else "INSPECT" if tile in GREAT_FACE else None

    def interact(self):
        """Use whatever the party is facing. True if there was something."""
        a, tile = self.app, self.app._facing_tile()
        if tile in M.SHRINES:
            a._open_save_slots("save")
        elif tile in M.STELES:
            self._rub(M.STELES[tile])
        elif tile in LAMP_AT:
            self._at_lamp(LAMP_AT[tile])
        elif tile in BELL_AT:
            self._strike(BELL_AT[tile])
        elif tile in SEAL_AT and not self.is_open(SEAL_AT[tile]):
            self.open_puzzle(SEAL_AT[tile])
        elif tile in M.CHESTS:
            self._open_chest(tile)
        elif tile in M.CHAPEL_DOOR and not self.stair_open:
            self._unbar()
        elif tile in M.LOOK_AT:
            self._look(M.LOOK_AT[tile])
        elif tile in FACES:
            self._mural(FACES[tile])
        elif tile in GREAT_FACE:
            self._great_door()
        else:
            return False
        return True

    def _rub(self, word):
        meaning = M.WORDS[word]
        if word in self.progress["words"]:
            self.say(("Retri", f"I've rubbed this one. The glyph is {word.upper()}: \"{meaning}\"."))
            return
        self.record(words=word)
        self.sync()
        both = len(self.progress["words"]) == 2
        self.say(("", "Temur's charcoal takes a clean rubbing. The cut glyph answers with a little blue light.") if self.with_temur() else
                 ("", "Retri takes a rubbing. The cut glyph answers with a little blue light."),
                 ("", f"Glyph learned: {word.upper()}, \"{meaning}\"."),
                 ("Retri", "That's the other one off the key. River, and lamp.") if both else
                 ("Retri", "That's one of the two on the key."))

    # --- lamps and seals ---------------------------------------------------------------------------------------
    def _at_lamp(self, key):
        if key == "songhouse" and key in self.progress["lamps"] and not self.app.cave_story.get(COLOSSUS_FLAG):
            self._colossus_retreated = False
            self._wake_colossus()
            return
        if key in self.progress["lamps"]:
            self.say(("", "The lamp burns blue and steady. The river keeps its distance."))
        elif key in M.SEALS:
            self.open_puzzle(key)
        else:
            self.say(("", "A keepers' lamp, as tall as a door. The sockets in its foot have been filled in, neatly, with lead."),
                     ("Retri", "Then it isn't glyphs this one wants."),
                     ("Temur", "It's standing in the middle of a songhouse. It wants singing to."))

    def open_puzzle(self, key):
        self.puzzle = SealPuzzle(self.app, self, key)

    def solved(self, key):
        """The puzzle reports its answer taken: light the lamp, or part the door."""
        self.puzzle = None
        self._begin(key)
        if key in M.GREAT_LAMPS:
            self._catch(key)
        else:
            self._shake()

    def _begin(self, which):
        a = self.app
        a.screen = "level_scene"
        a.keys.clear()
        a.held_direction = None
        a.walk_frame = 0
        a.canvas.itemconfigure(a.interaction_hint, state="hidden")
        self.scene, self.step = [which, time.monotonic()], -1

    def _shake(self):
        a = self.app
        a.shalehorn_shake_started = time.monotonic()
        a._update_shalehorn_shake(a.shalehorn_shake_started)
        a._play_sfx(self.rumble, volume=.6)

    def _catch(self, key):
        """The first of a lamp's scene: the flame stands up in the glass."""
        a = self.app
        self.hushed = False
        a.canvas.tag_lower(self._shine(key), TAG)
        self._light_up(key)
        self.standing.sort(key=lambda thing: thing[0])
        self.view = a.world_camera
        a._play_sfx(self.catch, volume=.8)
        a._update_world(force=True)

    def _strike(self, word):
        a = self.app
        a._play_sfx(self.bells[word], volume=.8)
        if "songhouse" in self.progress["lamps"]:
            return
        if word == M.VERSE[len(self.rung)]:
            self.rung.append(word)
            self.sync()
            if len(self.rung) == len(M.VERSE):
                self.rung.clear()
                self._begin("songhouse")
                self._catch("songhouse")
                for bell in M.BELLS:
                    a.canvas.itemconfigure(self.items["bell", bell], image=self.scaled(f"bell-{bell}-lit"))
        else:                                                # out of turn: the rest go quiet
            others = bool(self.rung)
            self.rung = [word] if word == M.VERSE[0] else []
            self.sync()
            if others:
                a._play_sfx(self.wrong, volume=.7)
            if self._first("bells"):
                self.say(("", "It rings, and the others go quiet." if others else
                              "It rings once, and stops as if somebody had put a hand on it."),
                         ("Retri", "There's an order to them."))

    # --- scenes ----------------------------------------------------------------------------------------------------
    def hurry_scene(self):
        if self.scene:
            self.scene[1] = float("-inf")
        if self.awakening:
            self.awakening[0] = float("-inf")

    def _wake_colossus(self):
        """Play the Songhouse bell-chime melody while cyan->crimson light cracks through the ring tiles."""
        a = self.app
        a.screen = "level_scene"
        a.keys.clear()
        a.held_direction = None
        a.walk_frame = 0
        a.canvas.itemconfigure(a.interaction_hint, state="hidden")
        a._fade_music(0.25)
        now = time.monotonic()
        self.awakening = [now, 0, a.world_camera]
        self.scene = ["colossus", now]
        a._update_world()

    def _update_awakening(self, now):
        a, c = self.app, self.app.canvas
        started, fired, start_cam = self.awakening
        t = max(0.0, now - started)
        # Play scheduled bell chimes & trigger rumbles synced to cracks.
        while fired < len(WAKE_CHIMES) and t >= WAKE_CHIMES[fired][0]:
            _, words, vol, rumble = WAKE_CHIMES[fired]
            for word in words:
                snd = self.wrong if word == "dull" else self.bells[word]
                a._play_sfx(snd, volume=vol)
            if rumble:
                a.shalehorn_shake_started = now
                a._update_shalehorn_shake(now)
                a._play_sfx(self.rumble, volume=0.65 if fired == 0 else 0.90)
            fired += 1
            self.awakening[1] = fired
        if t >= WAKE_SECONDS:
            c.delete(WAKE_FX_TAG)
            self.awakening = self.scene = self.camera = None
            for bell in M.BELLS:
                if ("bell", bell) in self.items:
                    c.itemconfigure(self.items["bell", bell], image=self.scaled(f"bell-{bell}-lit"))
            self.boss_pending = True
            a._begin_battle(now)
            return
        # Gently frame the Songhouse ring so all 5 bells & cracked flagstones sit in shot.
        ease = lambda p: p * p * (3 - 2 * p)
        g = ease(min(1.0, t / 0.95))
        camera = tuple(round((p + (q - p) * g) * self.scale) / self.scale for p, q in zip(start_cam, WAKE_VIEW))
        if camera != self.camera:
            self.camera = camera
            a._update_world()
        a._update_shalehorn_shake(now)
        self._pulse_wake_bells(t)
        self._draw_wake_fx(t)

    def _pulse_wake_bells(self, t):
        c = self.app.canvas
        recent = set()
        for cue_t, words, _, _ in WAKE_CHIMES:
            if 0.0 <= t - cue_t < 0.34:
                recent.update(words)
        if 1.48 <= t < 1.88:
            recent.update(M.BELLS)
        for bell in M.BELLS:
            item = self.items.get(("bell", bell))
            if item is not None:
                bright = bell in recent or (t >= 3.04 and int(t * 14) % 2 == 0)
                c.itemconfigure(item, image=self.scaled(f"bell-{bell}-lit" if bright else f"bell-{bell}"))

    def _draw_wake_fx(self, t):
        """Render crisp chunky retro light fissures cracking across the Songhouse floor tiles."""
        a, c, s = self.app, self.app.canvas, self.scale
        c.delete(WAKE_FX_TAG)
        cx_cam, cy_cam = a.world_camera
        ox = (WAKE_CENTER[0] - cx_cam) * s
        oy = (WAKE_CENTER[1] - cy_cam) * s
        # Progress & palette shift: electric cyan -> amber -> Red Night crimson.
        spread = min(1.0, max(0.08, t / 1.95))
        spread = 1.0 - (1.0 - spread) ** 2
        if t >= 3.04:
            edge, glow, core = "#18060a", "#ff3e3a", "#fff3cf"
            seam_w, glow_w, core_w = 5 * s, 3 * s, s
        elif t >= 2.28:
            edge, glow, core = "#1b0d14", "#ff8d3e", "#fff0be"
            seam_w, glow_w, core_w = 4 * s, 2 * s, s
        else:
            edge, glow, core = "#081420", "#38d8ff", "#e2fdff"
            seam_w, glow_w, core_w = 4 * s, 2 * s, s
        # Pulse brightness along each bell strike.
        pulse = any(0.0 <= t - cue_t < 0.16 for cue_t, _, _, _ in WAKE_CHIMES)
        if pulse:
            core = "#ffffff"
        # Branching cracked tile seams radiating outward from the ring heart.
        for idx, poly in enumerate(WAKE_CRACKS):
            start_at = 0.0 if idx < 13 else 0.28 + (idx % 4) * 0.05
            if spread < start_at:
                continue
            local = min(1.0, (spread - start_at) / max(0.15, 1.0 - start_at))
            total_segs = len(poly) - 1
            drawn = local * total_segs
            pts = []
            for seg in range(total_segs):
                if drawn <= seg:
                    break
                frac = min(1.0, drawn - seg)
                x0, y0 = poly[seg]
                x1, y1 = poly[seg + 1]
                if not pts:
                    pts.extend((ox + x0 * s, oy + y0 * s))
                pts.extend((ox + (x0 + (x1 - x0) * frac) * s, oy + (y0 + (y1 - y0) * frac) * s))
            if len(pts) >= 4:
                c.create_line(*pts, fill=edge, width=seam_w, capstyle="projecting", joinstyle="miter", tags=WAKE_FX_TAG)
                c.create_line(*pts, fill=glow, width=glow_w, capstyle="projecting", joinstyle="miter", tags=WAKE_FX_TAG)
                if core_w > 0:
                    c.create_line(*pts, fill=core, width=core_w, capstyle="projecting", joinstyle="miter", tags=WAKE_FX_TAG)
        # Pixel ticks aligned right onto the two real carved Songhouse stone ring grooves.
        for rx, ry, delay, segs in ((70, 49, 0.25, 44), (96, 68, 0.85, 56)):
            if t < delay:
                continue
            lit = min(1.0, (t - delay) / 1.15)
            ring_col = "#ff4e3f" if t >= 3.04 else "#ffaa48" if t >= 2.30 else "#5ce6ff"
            hi_col = "#fff3cf" if t >= 2.30 else "#e2fdff"
            for i in range(segs):
                ang = (i / segs) * math.tau + (0.04 * (t * 4) if pulse else 0.0)
                if i / segs > lit and t < 2.15:
                    continue
                px = round((ox + math.cos(ang) * rx * s) / s) * s
                py = round((oy + math.sin(ang) * ry * s) / s) * s
                col = hi_col if (pulse or i % 4 == 0) else ring_col
                sz = 2 * s if i % 4 == 0 else s
                c.create_rectangle(px - sz, py - s, px + sz, py + s, fill=col, outline="", tags=WAKE_FX_TAG)
        # Rising water/ember pixel motes bursting out through the open tile cracks.
        mote_count = 16 + int(min(1.0, t / 3.0) * 28)
        for i in range(mote_count):
            poly = WAKE_CRACKS[i % len(WAKE_CRACKS)]
            px0, py0 = poly[min(len(poly) - 1, 1 + (i % (len(poly) - 1)))]
            if spread < (0.1 if i % len(WAKE_CRACKS) < 13 else 0.42):
                continue
            rise = ((t * (32 + (i % 5) * 14) + i * 13) % 54) * s
            sx = round((ox + px0 * s + ((i * 7) % 5 - 2) * s) / s) * s
            sy = round((oy + py0 * s - rise) / s) * s
            col = ("#fff3cf" if i % 3 == 0 else "#ff4c3d") if t >= 2.64 else ("#ffffff" if i % 3 == 0 else "#5be4ff")
            sz = 2 * s if t >= 3.04 and i % 4 == 0 else s
            c.create_rectangle(sx, sy, sx + sz, sy + sz, fill=col, outline="", tags=WAKE_FX_TAG)
        # Final multi-layer SNES Red Night eruption pillar & base flare before battle wipe.
        if t >= 3.04:
            flash_p = min(1.0, (t - 3.04) / 0.81)
            outer_w = round((22 + flash_p * 72) * s)
            mid_w = round((10 + flash_p * 42) * s)
            core_b = round((4 + flash_p * 18) * s)
            base_w = round((34 + flash_p * 86) * s)
            top_y = max(0, oy - round((110 + flash_p * 90) * s))
            # Ground impact flare hugging the lamp plinth.
            c.create_rectangle(ox - base_w // 2, oy - 5 * s, ox + base_w // 2, oy + 7 * s,
                               fill="#ff3e3a", stipple="gray50", outline="", tags=(WAKE_FX_TAG, "city_wake_top"))
            c.create_rectangle(ox - base_w // 3, oy - 2 * s, ox + base_w // 3, oy + 4 * s,
                               fill="#ffaa48", outline="", tags=(WAKE_FX_TAG, "city_wake_top"))
            # Three-band pixel light pillar (dithered red aura, amber shaft, white-gold spine).
            c.create_rectangle(ox - outer_w // 2, top_y, ox + outer_w // 2, oy + 6 * s,
                               fill="#ff3e3a", stipple="gray50", outline="", tags=(WAKE_FX_TAG, "city_wake_top"))
            c.create_rectangle(ox - mid_w // 2, top_y, ox + mid_w // 2, oy + 4 * s,
                               fill="#ff8d3e" if flash_p < 0.72 else "#fff2d0", stipple="gray75", outline="",
                               tags=(WAKE_FX_TAG, "city_wake_top"))
            c.create_rectangle(ox - core_b // 2, top_y, ox + core_b // 2, oy + 2 * s,
                               fill="#fff6dc", outline="", tags=(WAKE_FX_TAG, "city_wake_top"))
            if t >= 3.55:
                c.create_rectangle(0, 0, 320 * s, 180 * s,
                                   fill="#fff2d0" if t >= 3.70 else "#ff4e3f",
                                   stipple="" if t >= 3.72 else "gray50", outline="",
                                   tags=(WAKE_FX_TAG, "city_wake_top"))
        # Keep floor cracks underneath bells, lamp, and party; only the eruption beam rises over them.
        c.tag_raise(WAKE_FX_TAG, TAG)
        c.tag_raise(a.player_item, WAKE_FX_TAG)
        for _, item in self.standing:
            c.tag_raise(item, WAKE_FX_TAG)
        c.tag_raise("city_wake_top")
        c.tag_raise("hud")
        c.tag_raise("dialogue")

    def update_scene(self, now):
        self.animate(now)
        if not self.scene:
            return
        which, began = self.scene
        t = now - began
        if which == "colossus":
            self._update_awakening(now)
        elif which == "glide":
            self._gliding(t, now)
        elif which in M.GREAT_LAMPS:
            self._river_scene(which, t, now)
        elif t >= (RAISE if which == "stair" else OPEN_SECONDS):
            self._end_scene(now)
            self._stair_opened() if which == "stair" else self._store_opened(which)
        elif which != "stair":
            frame = int(t / OPEN_SECONDS * 5)
            if frame != self.step:
                self.step = frame
                self.app.canvas.itemconfigure(self.items["seal", which], image=self.scaled(f"seal-{which}-{frame}"))

    def _end_scene(self, now):
        a = self.app
        self.scene = self.camera = None
        a.screen = "game"
        a.next_step_at = now

    def _glide(self, seconds, points, then):
        """Send the view from the first of these points to the last, bending toward the one between; then go on."""
        self._begin("glide")
        self.glide, self.camera = (seconds, points, then), points[0]

    def _gliding(self, t, now):
        a, (seconds, points, then) = self.app, self.glide
        p = min(1, max(0, t / seconds))
        p = p * p * (3 - 2 * p)
        camera = tuple(round(((1 - p) ** 2 * start + 2 * p * (1 - p) * by + p * p * end) * self.scale) / self.scale
                       for start, by, end in zip(*points))
        if camera != self.camera:
            self.camera = camera
            a._update_world()
        if t >= seconds:
            self.scene = self.glide = None
            a.screen = "game"
            a.next_step_at = now
            then()

    def _river_scene(self, key, t, now):
        a = self.app
        if t >= SCENE:
            self._river_down(key, now)
            return
        if t >= CATCH and not self.hushed:                   # out by the time the water moves, and until they can walk again
            self.hushed = True
            a._fade_music(GLIDE)
        ease = lambda p: p * p * (3 - 2 * p)
        out = ease(min(1, max(0, (t - CATCH) / GLIDE)))
        home = ease(min(1, max(0, (t - SCENE + BACK) / BACK)))
        goal = M.drain_view(key)
        camera = tuple(round((p + (q - p) * out * (1 - home)) * self.scale) / self.scale for p, q in zip(self.view, goal))
        ready = min(M.DRAIN_STEPS, int((t + .2) / (CATCH + GLIDE) * (M.DRAIN_STEPS + 1)))
        for step in range(ready):                            # get the pictures ready while the lamp catches, one a frame
            if self._drain(key, step) is not None:
                break
        fallen = (t - CATCH - GLIDE) / FALL
        if fallen >= 0:
            if self.step < 0:
                self._shake()
                a._play_sfx(self.falls, volume=.8)
            step = min(M.DRAIN_STEPS - 1, int(fallen * M.DRAIN_STEPS))
            if step != self.step:
                self._show_drain(key, step)
        if camera != self.camera:
            self.camera = camera
            a._update_world()

    def _drain(self, key, step):
        """Get one picture of the river going down ready. None if it already was."""
        name = f"drain-{key}-{step}"
        if (name, self.scale) in self.art:
            return None
        self.app.canvas.prepare_image(self.scaled(name))
        return name

    def _show_drain(self, key, step):
        c = self.app.canvas
        if self.step < 0:                                    # from here the pictures stand in for the moving water
            left, top = M.drain_view(key)
            item = self.items["falling"]
            self.places = [(it, x, y) for it, x, y in self.places if it != item]
            self.places.append((item, max(0, left - M.DRAIN_MARGIN), max(0, top - M.DRAIN_MARGIN)))
            for _, water, _ in self.water:
                c.itemconfigure(water, state="hidden", image="")
            for strip in self.water:
                self._let_go(strip)
            self.water = []
            self.drawn = None
        self.step = step
        c.itemconfigure(self.items["falling"], image=self.scaled(f"drain-{key}-{step}"))
        if self.drawn is None:
            self.app._update_world()

    def _river_down(self, key, now):
        a = self.app
        self.record(lamps=key)
        self._end_scene(now)
        self._again()
        for step in range(M.DRAIN_STEPS):
            name = f"drain-{key}-{step}"
            picture = self.art.pop((name, self.scale), None)
            if picture is not None:
                a.canvas.forget_image(picture)
            self.art.pop(name, None)
        for name in [name for name in self.art if isinstance(name, str) and name.startswith(f"water-{self.level - 1}-")]:
            del self.art[name]
        a._update_world(force=True)
        music_back = lambda: a._raise_music(MUSIC_BACK)
        if key != "songhouse":
            self.say(*LIT[key], then=music_back)
            return
        a.cave_story[VERSE] = True
        if not a.cave_story.get(COLOSSUS_FLAG):
            self.say(*SUNG, *(SUNG_TEMUR if self.with_temur() else SUNG_ALONE),
                     ("", "Learned: the first verse of the keepers' song."),
                     ("", "For a heartbeat, the sunken hall goes dead still. Then light splits the stone beneath the lamp."),
                     ("Temur", "Wait—the bells aren't stopping. Something under the paving just answered!"),
                     then=self._wake_colossus)
            return
        self.say(*SUNG, *(SUNG_TEMUR if self.with_temur() else SUNG_ALONE), ("", "Learned: the first verse of the keepers' song."),
                 then=music_back)

    def _store_opened(self, key):
        self.record(seals=key)
        self.sync()
        self.app._update_world()
        self.say(("", "The seam blazes blue. The slab parts down the middle and grinds back into the walls."),
                 ("Temur", "It only wanted to hear its own name."))

    def _unbar(self):
        if self._first("chapel stair"):
            self.say(("", "The stair ends under a slab with an iron bar across it. Grass has grown down through the crack."),
                     ("Retri", "That's daylight."), then=lambda: (self._begin("stair"), self._shake()))
        else:
            self._begin("stair")
            self._shake()

    def _stair_opened(self):
        self.app.cave_story[STAIR] = True
        self._again()
        self.app._update_world(force=True)
        self.say(("", "The bar comes out of the wall in two pieces. The slab goes up, and the day comes down the stair."),
                 ("Temur", "That's the chapel. That's the floor of the chapel! We've had our lunch on this."),
                 ("Retri", "And there's the west road. We can come and go by here now."))

    # --- the walls ----------------------------------------------------------------------------------------------
    def _mural(self, key):
        first = self._first(key)
        lines = [("", line) for line in M.MURALS[key][1]]
        if first and key == "name":
            lines += [("Temur", "The same two that opened the porch. That wasn't a password. That was an address.")]
        elif first and key == "dark":
            lines += [("Temur", "The Red Night. I'd only ever seen it from the top.")]
        elif first and key == "leaving":
            lines += [("Retri", "So they got out."),
                      ("Temur", "Some of them. Count the lamps that are still down here.")]
        self.say(*lines)

    def _great_door(self):
        first = self._first("great door")
        self.say(("", "A door at the top of the city, with no handle and no sockets."),
                 ("", "Cut small, above it: five bells in a ring, and a sixth set apart, with a line struck through it."),
                 ("", "A hollow is cut in the middle: a small figure, wrapped, its arms crossed."),
                 *((("Temur", "The sixth note. It came from in there."),) if self.app.cave_story.get(COLOSSUS_FLAG) else ()),
                 *((("", "Retri holds the shabti up to it. It would fit. On the other side, something knocks, once."),
                    ("Temur", "No."), ("Retri", "No. Not today.")) if shabti.carried(self.app.cave_story) else
                   (("Retri", "Something goes there. We haven't got it."),) if first else ()))

    def _open_chest(self, tile):
        a, (key, rewards) = self.app, M.CHESTS[tile]
        if key in self.progress["chests"]:
            self.say(("", "The chest is empty."))
            return
        gained = self._receive(arms.with_find(a, key, rewards))
        self.record(chests=key)
        self.sync()
        self.say(gained)

    def _receive(self, rewards):
        """Take these, and give the line that says so."""
        a, said = self.app, []
        for item, count in rewards:
            if item == GOLD:
                a.gold += count
                said.append(f"+{count} Gold")
            elif item == RP:
                for person in a.party:
                    initialize_research(person)
                    person["rp"] += count
                said.append(f"+{count} RP each")
            else:
                a._receive_loot(item, count)
                said.append(item_gain_text(loot_name(item), count))
        return "", "  \u00b7  ".join(said)

    def _look(self, key):
        """Something in one of the houses: what it is, and the first time, what is in it."""
        look = M.LOOKS[key]
        if key == "night book" and self.app.cave_story.get(VERSE):
            self.say(*look.lines, *SIXTH_BOOK)
            return
        if look.finds and key in self.progress["chests"]:
            self.say(*(look.after or look.lines[:1]))
        elif look.finds:
            gained = self._receive(look.finds)
            self.record(chests=key)
            self.say(*look.lines, gained)
        else:
            self.say(*look.lines)


class ChapelStair:
    """The other end of the long stair: a hole in the floor of the fallen chapel, once it is open."""
    TOP = ((18, 25), (19, 25))                               # step on either and it is the way down
    WELL = ((18, 26), (19, 26))
    DOORSTEP = (18, 24)

    def __init__(self, app, assets, scale):
        self.app, self.scale = app, scale
        self.photo = tk.PhotoImage(master=app.root, file=str(assets / "old_city" / "chapel-stair.png")).zoom(scale)
        self.item = app.canvas.create_image(0, 0, image=self.photo, anchor="nw", state="hidden")
        app.canvas.tag_lower(self.item, app.player_item)     # flat on the floor: the columns come after, and over it

    @property
    def open(self):
        return bool(self.app.cave_story.get(STAIR))

    def leads_down(self, tile):
        return self.open and tile in self.TOP

    def blocks(self, tile):
        return self.open and tile in self.WELL

    def render(self, camera):
        a, c, s = self.app, self.app.canvas, self.scale
        if not (self.open and a.outdoors and not a.in_town):
            c.itemconfigure(self.item, state="hidden")
            return
        (x, y), _ = self.TOP
        c.coords(self.item, (x * TILE - 4 - camera[0]) * s, (y * TILE - 4 - camera[1]) * s)
        c.itemconfigure(self.item, state="normal")
