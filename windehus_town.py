"""Windehus in the field, and the rooms behind its doors.

The town's flat layer (grass, paving, walls, stairs and shade) comes baked into one image by
prepare_town_tiles.py, and the world chunks are cut from it. Every house, tree, fence and prop is
its own canvas image, stacked back to front, and the party is slotted in among them by the row it
stands on, so it walks behind a house or in front of it. The mill's sails turn, the sheep-birds in
the hay pen breathe and the square's lamps flicker. Where the computer can draw living grass
(field_grass.py), that is the ground instead, with the shade of all this on it, and the pines and
the flower beds are living too.

Walking into the door of the inn, a shop or the mill goes inside (windehus_rooms.py). A room works
the same way: its floor and walls come baked by prepare_town_rooms.py, and its furniture stands
in sorted order round the party. Hearth fires and the forge flicker and the mill's spur wheel
turns. Stepping out through the doorway goes back to the street, in front of the door.
"""
from bisect import bisect_right
import json
import tkinter as tk

from bunk_rest import InnRest
from consumables import item_gain_text
from dialogue import DialogueLine
from field_grass import street_art
from field_actors import STEP_BEATS, walk_frame
from item_slots import draw_item_slot
from loot import loot_name
from spillway import CLIFF_DOORSTEP, CULVERT, DRAIN, GALLERY_TOP, STAIR_DOWN, Spillway, TOWN_ARCH
from waterway import Waterway
from woods import TRAIL_INSIDE
import arms
import brothers
import city
import drovers_road
import emeric
import mill_road
import tomb
import gates
import glasshouse
import lake
import lamp_road
import headwaters
import hushwood
import roost
import townsfolk
import traders
import towpath
import windehus
import windehus_rooms

TILE = windehus.TILE
TAG = "windehus_town"
FATHER = "Tobin"
MILLER = windehus_rooms.ROOMS["mill"].npc_spots["miller"]
THANKS_GOLD = 240                      # what the town collected for whoever cleaned the well
# After the thanks, over Temur's rubbing of the seal: what the cuts mean, and where it leads.
UPRIVER = (
    (FATHER, "You did more than deliver bearings, Retri. You could take the west road back around the ridge tonight with a clean conscience."),
    ("Retri", "I've been thinking about it since the cave came down. Branto's probably out of oil by now, and Ena's still waiting on word I made it through."),
    ("Temur", "You've already gone miles out of your way for us. Go home, Retri\u2014I mean it."),
    ("Retri", "...I want to. I really do. Just\u2014show me the rubbing first. If the mountain's coming loose, that road home isn't going to stay standing either."),
    ("", "Temur's father clears a space beside the mill lamp and flattens the charcoal sheet."),
    (FATHER, "A journeyman's hand, Temur\u2014rushed on the bottom edge, steady on the top. You didn't panic when you took it."),
    ("Temur", "I knew something was wrong with the lettering. Those slashes across the prayer\u2014Hesk's crew down in the workings called them Veskar cuts."),
    (FATHER, "That's the old quarry word for it. Deliberate cuts driven through a Selvar tablet so the binding breaks."),
    ("Retri", "Binding what?"),
    (FATHER, "The mountain guardian. Half stone, half spirit. Inscriptionists have kept those tablets whole for generations\u2014not as monuments, Retri, as a lullaby. Keep it sleeping, and both sides of the ridge stay quiet."),
    ("Temur", "That's why I went up there. I thought if I logged the weathering, I'd finally have something worth a master's mark. I didn't expect someone to be cutting them on purpose."),
    ("Retri", "Wait. Down in the waterway, Vetch said something before he ran\u2014that they'd moved a red stone miles upriver. Made it sound like it's what had the toads stirred up, and his gang too."),
    ("", "Temur's father goes still."),
    (FATHER, "Nobody moves Granina. You'd sooner haul the mountain itself."),
    ("Temur", "Then what did they haul?"),
    (FATHER, "A Call Stone. Glass, about the size of a ball\u2014infused with a piece of a landmark's power. Only an enchanter can make one without it shattering, and there are barely a handful of them left in the whole realm\u2014all answering to the High Order."),
    ("Retri", "Why would an order like that make something so dangerous?"),
    (FATHER, "A blue Call Stone can steady a spring miles from its shrine. Red could carry a song just as far. Think what that would mean to a man tending a hundred tablets."),
    (FATHER, "Now put that voice upriver, just as somebody's cutting the lullaby out of the stone..."),
    ("Retri", "Loosen the lock from one side, call it awake from the other."),
    (FATHER, "And if that guardian wakes, it won't stop at Windehus. The whole ridge\u2014your side of the mountain included\u2014takes the hit."),
    ("Retri", "So much for the short road home."),
    ("Temur", "I'm going upriver. I'm only a journeyman, Father, I know\u2014but I'm the one who saw the cuts, and if an enchanter's stone is out there, we need to find out how it got loose."),
    ("Retri", "I'm coming with you. Soon as we sort out what's upriver, I'm heading straight back over the pass."),
    (FATHER, "Look for word of the Order upriver\u2014if one of their enchanters infused a red stone, someone's going to know whose hand was on the glass."),
    (FATHER, "Head back down to the fields and take the east trail by the woods. Tell the watchman I sent you\u2014after what you did for the well, he'll pull the bar."),
)
# Straight after the reunion: why there's a barrel in the mill, and where the water ought to come from.
FOUR_GOLD = (
    ("", "He knocks the lid off a barrel and fills three cups. FOUR GOLD is chalked on the lid."),
    ("Temur", "You're buying water? There's a well in the square."),
    (FATHER, "There was. It went brown not long after you went over the ridge. Three weeks now."),
    (FATHER, "Some men with a cart bring us spring water, four gold the barrel. They're always very sorry about it."),
    ("Retri", "Has nobody asked where they get it?"),
    (FATHER, "Everybody's asked. Just not out loud, and not to them."),
    ("Temur", "What about the rubbing?"),
    (FATHER, "It wants a night under a flat board before anybody leans on it. It won't run off. The spring might."),
)
THE_ARCH = (
    ("Retri", "Where does the water come up?"),
    (FATHER, "Under the square. There's a drain arch in the wall below the well. The old channel runs back from there."),
    ("Temur", "I used to play in there. You'd tan me for it."),
    (FATHER, "I did. Then I had a gate put on it."),
)
# He has the only key to the old channel, and it's theirs from the first time they call.
THE_KEY = (
    ("", "He lifts a heavy iron key off its nail by the millstones, and wipes the flour from it."),
    (FATHER, "It's the only one there is. It turns both gates, but each from its own side. The one by the falls has its lock within."),
)
KEEP_BOOTS = ((FATHER, "Keep your boots on this time."),)
KEY_ALREADY = ((FATHER, "You've had the key off me. The drain arch, below the well. Keep your boots on this time."),)
ON_HIS_OWN = (
    ("Retri", "What's wrong with the well?"),
    (FATHER, "You're the first to ask me that out loud. It comes up under the square, by the old channel. There's an arch below the well."),
)
BEEN_DOWN = (
    ("Retri", "We've been down to look. Below the white stone the whole channel's brown."),
    (FATHER, "Then you've gone further than the watch has. Mind yourselves."),
)
WELL = frozenset((x, y) for x in (19, 20) for y in (20, 21))      # windehus.OBJECTS' well, on the square
RANDO = brothers.SPOTS["Rando"]                                    # by the inn's hearth
RANDO_AGAIN = (("Rando", "At Shalehorn's gate, head southeast. Follow the red signs. Larvel will be at the top of the stair, pretending he's not worried."),)
LAST_PAGE = (
    ("Rando", "You're the one who went through that crawl. I'm Rando. Larvel's told me four times now, and it gets narrower every time."),
    ("Retri", "It was narrow enough."),
    ("Rando", "Hesk sent this on for you. The foreman's last page. He'd put it in the stove, and Hesk had it back out."),
    ("", "\"Buyer came in person. Old woman, grey hood. Asked after everybody's chests.\""),
    ("", "\"Said keep all hands out of the lower seam that day, and paid extra for it. Kept the extra. Didn't see the need to mention it.\""),
    ("Temur", "She tried to warn them."),
    ("Retri", "She warned the one man who'd sell it."),
)
GROUND = "windehus-ground.png"
BIRDS = tuple(f"roost-{coat}-" for coat in roost.COATS)      # the party's own, about the place
SAIL_SECONDS = .3              # each frame is a sixteenth turn of the sails
YARD_GATE_FRAMES, YARD_GATE_SECONDS = 4, .045      # The Roost's yard's gate, from shut to open, and how long each shows
BIRD_MS = (650, 250, 150)      # the sheep-bird idle cycle, as the mount manifest times it
BIRD_PHASE_MS = 370            # so the birds don't breathe together
# The lamp flame's loop, timed like the trail lanterns: rest, left, peak, right, dip, ember.
# Each lamp runs three frames behind the one before, so they never flicker together.
LAMP_MS = (110, 100, 90, 110, 120, 130)
LAMP_PHASE_MS = sum(LAMP_MS[:3])
# Indoors: {sprite prefix: frame times in ms}. The spur wheel turns a quarter cog a frame, in
# step with the sails outside, and wall lanterns flicker like the lamps in the square.
ROOM_MOTION = {"hearth-": (140, 120, 160), "forge-": (190, 170, 210),
               "spurwheel-": (round(SAIL_SECONDS * 1000),) * 4, "lantern-": LAMP_MS}


class TownMap:
    """A floor in the shape the field code expects of an area: the town, or a room."""

    def __init__(self, floor, width=windehus.WIDTH, height=windehus.HEIGHT, spawn=windehus.ARRIVAL):
        self.floor = floor
        self.width, self.height = width, height
        self.spawn = ((spawn[0] + .5) * TILE, (spawn[1] + .5) * TILE)

    def walkable(self, px, py):
        return (int(px // TILE), int(py // TILE)) in self.floor


class StreetWalk:
    """A short errand on one row, so the walker keeps the same place among the scenery."""
    def __init__(self, person, frames):
        self.frames = frames
        self.end, self.look, self.pause = townsfolk.ROUTES[person.key]
        self.tile, self.facing = person.tile, person.facing
        self.goal, self.wait = self.end, self.pause
        self.next, self.progress, self.beat = None, 0.0, 0

    def stop(self, town, tile):
        """Stand on the tile just reached, or the one the player addressed mid-step."""
        person, item = town.folk.pop(self.tile)
        town.folk[tile] = person, item
        self.tile, self.next, self.progress = tile, None, 0.0
        if tile[0] == self.goal:
            home = tile == person.tile
            self.goal = self.end if home else person.tile[0]
            self.facing = person.facing if home else self.look
            self.wait = self.pause
        town.app.dialogue_actors[person.name.casefold()] = item, tile, town.folk_faces[person.key]
        self.draw(town, item, 0)

    def draw(self, town, item, frame):
        x, y = self.tile
        if self.next:
            x += (self.next[0] - x) * self.progress
        cx, cy = town.drawn_camera
        town.app.canvas.coords(item, ((x+.5)*TILE-cx)*town.scale, ((y+.5)*TILE-cy)*town.scale)
        town.app.canvas.itemconfigure(item, image=self.frames[self.facing][frame])

    def advance(self, town, elapsed, party):
        self.wait -= elapsed
        if self.wait > 0:
            return
        if self.next is None:
            x, y = self.tile
            step = 1 if self.goal > x else -1
            ahead = x + step, y
            if ahead in party or ahead not in town.map.floor or town.at_person(ahead):
                return
            self.next, self.facing = ahead, "right" if step > 0 else "left"
        self.progress += elapsed / .42
        if self.progress >= 1:
            self.beat += STEP_BEATS
            self.stop(town, self.next)
        else:
            self.draw(town, town.folk[self.tile][1], walk_frame(self.beat + int(self.progress * STEP_BEATS)))


class WindehusTown:
    def __init__(self, app, assets, scale):
        self.app, self.scale = app, scale
        self.art = assets / "town"
        self.spots = json.loads((self.art / "tileset.json").read_text(encoding="utf-8"))
        self.sizes = {name: (w, h) for name, (x, y, w, h) in self.spots.items()}
        self.map = TownMap(windehus.floor(self.sizes) - emeric.TIED_UP - roost.Roost.tiles("town"))
        self.room_art = self.art / "rooms"
        self.room_spots = json.loads((self.room_art / "furniture.json").read_text(encoding="utf-8"))
        self.room_sizes = {name: (w, h) for name, (x, y, w, h) in self.room_spots.items()}
        self.room_maps = {
            name: TownMap(windehus_rooms.floor(room, self.room_sizes), room.width, room.height,
                          windehus_rooms.arrival(room))
            for name, room in windehus_rooms.ROOMS.items()}
        self.entrances = windehus_rooms.entrances(self.sizes)
        self.miller_item = None
        self.miller_faces = {}
        self.brothers = brothers.Brothers(self)
        self.assets = assets
        self.folk = {}                 # {tile: (townsfolk.Person, canvas item)} for whoever is here
        self.folk_faces = {}           # {key: {direction: standing picture}}
        self.walk_frames = {}
        self.walks = {}
        self.last_walk = None
        app.dialogue.register_portrait(FATHER, assets / "portraits" / "cast" / "miller.png")
        # Under the square, and under that.
        self.deep = Waterway(app, assets, scale, self._lantern_frames, self._town_sprite)
        self.below = Spillway(app, assets, scale, self._lantern_frames, self.deep.foul)
        # The channel's gate at either end, and the miller's key to them both.
        self.gates = self.below.gates = gates.Gates(app, self, assets)
        self.arch_item = None
        # And east, out past the watch's fence: the East Woods and the towpath upriver.
        self.east = towpath.Towpath(app, assets, scale)
        # And up the stair from the towpath, the keepers' tomb in the bluff.
        self.tomb = tomb.Tomb(app, assets, scale)
        # And on past the boundary stones at the towpath's end, under the trees: the Hushwood.
        self.hushwood = hushwood.Hushwood(app, assets, scale)
        # And up past the thorn, beside the river: the Headwaters.
        self.headwaters = headwaters.Headwaters(app, assets, scale)
        # And in at the door of the High Order's house, by the top of the falls.
        self.glasshouse = glasshouse.Glasshouse(app, assets, scale)
        # And out again by the same door, once they have slept: the lamp road, by night.
        self.lamp_road = lamp_road.LampRoad(app, assets, scale)
        self.lake = lake.Lake(app, assets, scale)
        # And under the tomb, by the river door: the sunken city, which comes up again in the fields.
        self.city = city.City(app, assets, scale)
        self.chapel = city.ChapelStair(app, assets, scale)
        # And west, off the end of the field road: the Order's old courier road, over the tops.
        self.drovers = drovers_road.DroversRoad(app, assets, scale)
        # And south, the road down to the Sunrest fields: lamps, a beacon, and two lands of long grass.
        self.road = mill_road.MillRoad(app, assets, scale)
        self.room = None               # the Room the party is in, or None on the street
        self.door = None               # the town door it came in by
        self.atlas = self.ground = self.furniture = None
        self.solid, self.solids = None, {}         # the town's pictures without their shade, for over the living grass
        self.room_grounds = {}
        self.sprites = {}
        self.room_sprites = {}
        self.layers = []           # (foot y, lowest canvas item) back to front
        self.yard_gate = None      # [canvas item, frame, when it last moved] for the gate of The Roost's yard
        self.keys = []
        self.sails = None
        self.sail_frame = 0
        self.birds = []            # [item, pose, phase ms, frame]
        self.lamps = []            # [item, phase ms, frame]
        self.motions = []          # indoors: [item, prefix, frame times, phase ms, frame]
        self.drawn_camera = (0.0, 0.0)

    def here(self):
        return self.app.in_town

    def location(self):
        if self.road.inside:
            return self.road.location()
        if self.drovers.inside:
            return self.drovers.location()
        if self.city.inside:
            return self.city.location()
        if self.hushwood.inside:
            return self.hushwood.location()
        if self.headwaters.inside:
            return self.headwaters.location()
        if self.glasshouse.inside:
            return self.glasshouse.location()
        if self.lamp_road.inside:
            return self.lamp_road.location()
        if self.lake.inside:
            return self.lake.location()
        if self.tomb.inside:
            return self.tomb.location()
        if self.east.inside:
            return self.east.location()
        if self.deep.inside:
            return self.deep.location()
        if self.below.inside:
            return self.below.title
        return self.room.title if self.room else "Windehus"

    # --- art ---------------------------------------------------------------------------

    def _load(self):
        if self.atlas is None:
            self.atlas = tk.PhotoImage(master=self.app.root, file=str(self.art / "tileset.png"))

    def _load_furniture(self):
        if self.furniture is None:
            self.furniture = tk.PhotoImage(master=self.app.root, file=str(self.room_art / "furniture.png"))

    def _load_room(self, room):
        self._load_furniture()
        if room.name not in self.room_grounds:
            self.room_grounds[room.name] = tk.PhotoImage(
                master=self.app.root, file=str(self.room_art / f"{room.name}-ground.png"))

    def _crop(self, atlas, spots, cache, name):
        if name not in cache:
            x, y, w, h = spots[name]
            s = self.scale
            image = tk.PhotoImage(master=self.app.root, width=w * s, height=h * s)
            image.tk.call(image, "copy", atlas, "-from", x, y, x + w, y + h, "-zoom", s)
            cache[name] = self.app.canvas.on_grid(image)
        return cache[name]

    def sprite(self, name):
        """A town sprite, or a piece of furniture while indoors."""
        if name.startswith(("arch-town", "gate-town")):
            return self.below.scaled(name)
        if name.startswith("claret-"):
            return self.app.emeric.picture(name[len("claret-"):])
        if name.startswith("roost-") and name not in self.spots:
            return self.app.roost.picture(name[len("roost-"):])
        if self.room is not None:
            return self._crop(self.furniture, self.room_spots, self.room_sprites, name)
        if self.app.meadow_wind.covers():
            if self.solid is None:
                self.solid = tk.PhotoImage(master=self.app.root, data=street_art()[0])
            return self._crop(self.solid, self.spots, self.solids, name)
        self._load()
        return self._crop(self.atlas, self.spots, self.sprites, name)

    def chunk(self, key, tiles):
        """One world chunk of the flat layer, at screen scale. Past the edge of a room it is
        left clear, so the dark of the canvas shows."""
        if self.underground:
            return self.underground.chunk(key, tiles)
        size, s = tiles * TILE, self.scale
        if self.ground is None and not self.room:
            self.ground = tk.PhotoImage(master=self.app.root, file=str(self.art / GROUND))
        ground = self.room_grounds[self.room.name] if self.room else self.ground
        photo = tk.PhotoImage(master=self.app.root, width=size * s, height=size * s)
        x0, y0 = key[0] * size, key[1] * size
        cx0, cy0 = max(0, x0), max(0, y0)
        x1, y1 = min(x0 + size, ground.width()), min(y0 + size, ground.height())
        if x1 > cx0 and y1 > cy0:
            photo.tk.call(photo, "copy", ground, "-from", cx0, cy0, x1, y1, "-zoom", s,
                          "-to", (cx0 - x0) * s, (cy0 - y0) * s)
        return photo

    def _things(self):
        ours = self.app.roost.town_things(self.room)
        if self.room is not None:
            # The back of a stall goes behind whoever is in it, and its gate in front.
            things = [(foot - 2 * steps[0][0].startswith("stall-back"), left, steps)
                      for foot, left, steps in windehus_rooms.things(self.room, self.room_sizes)]
            return sorted(things + ours, key=lambda thing: thing[:2])
        # The drain arch stands against the lower retaining wall, over its own two rows.
        x, y = TOWN_ARCH
        arch = ((y + 1) * TILE, x * TILE, [(self.gates.picture(gates.TOWN), x * TILE - 8, (y - 1) * TILE)])
        # Emeric's bird, tied up beside the red house.
        (x, y), (post, foot) = emeric.HITCHED, emeric.RAIL
        claret = ((y + 1) * TILE, x * TILE, [("claret-right-0", x * TILE, (y + 1) * TILE - 32)])
        rail = ((foot + 1) * TILE, post * TILE, [("claret-rail", post * TILE, (foot + 1) * TILE - 20)])
        street = windehus.things(self.sizes)
        if self.app.roost.robbed():                              # the pen, with its gate in pieces and one bird in it
            kept = windehus.PEN_BIRDS[-1]
            street = [(foot, left, [("fence-gate-broken" if name == "fence-gate" else name, x, y) for name, x, y in steps])
                      for foot, left, steps in street if not steps[0][0].startswith("sheepbird-") or steps[0][0] == kept]
        elif self.app.roost.full():
            street = street + [((y + 1) * TILE, x * TILE, [(name, x * TILE, (y + 1) * TILE - 32)]) for name, x, y in windehus.HOME_BIRDS]
        return sorted(street + ours + [arch, claret, rail], key=lambda thing: thing[:2])

    def _lantern_frames(self):
        """The wall lanterns' pictures and times, for the spillway to hang too."""
        self._load_furniture()
        return ([self._crop(self.furniture, self.room_spots, self.room_sprites, f"lantern-{frame}")
                 for frame in range(len(LAMP_MS))], LAMP_MS)

    def _place_miller(self):
        a = self.app
        if FATHER in lamp_road.M.away(a.cave_story):
            return
        if not self.miller_faces:
            self.miller_faces = {direction: frames[0] for direction, frames
                                 in a._load_player("Miller").items()}
        x, y = MILLER
        self.miller_item = a.canvas.create_image(
            (x+.5)*TILE*self.scale, (y+.5)*TILE*self.scale,
            image=self.miller_faces["down"], tags=(TAG, "mill_father"))
        a.dialogue_actors[FATHER.casefold()] = (self.miller_item, MILLER, self.miller_faces)

    def _stand_among(self, foot, item):
        """Slot somebody into the things standing here, in front of whatever is behind them."""
        ahead = next((i for i, (key, _) in enumerate(self.layers) if key > foot), None)
        if ahead is None:
            self.layers.append((foot, item))
        else:
            self.app.canvas.tag_lower(item, self.layers[ahead][1])
            self.layers.insert(ahead, (foot, item))

    def _place_folk(self):
        """The townspeople who belong here and have been drawn (townsfolk.py)."""
        a = self.app
        where = self.room.name if self.room else townsfolk.STREET
        for person in a.roost.folk(townsfolk.arrived(self.assets, where), where):
            self._place_person(person)

    def _place_person(self, person, camera=(0.0, 0.0)):
        a, s, (cx, cy) = self.app, self.scale, camera
        if person.key not in self.folk_faces:
            frames = a._load_player(townsfolk.sheet(self.assets, person.key) or person.key)
            self.folk_faces[person.key] = {way: poses[0] for way, poses in frames.items()}
            if person.key in townsfolk.ROUTES:
                self.walk_frames[person.key] = frames
            portrait = self.assets / "portraits" / "cast" / f"{person.key}.png"
            if portrait.is_file():
                a.dialogue.register_portrait(person.name, portrait)
        (x, y), faces = person.tile, self.folk_faces[person.key]
        item = a.canvas.create_image(((x+.5)*TILE-cx)*s, ((y+.5)*TILE-cy)*s, image=faces[person.facing], tags=(TAG, "townsfolk"))
        self.folk[person.tile] = (person, item)
        if person.key in self.walk_frames and person.where == townsfolk.STREET:
            self.walks[person.key] = StreetWalk(person, self.walk_frames[person.key])
        a.dialogue_actors[person.name.casefold()] = (item, person.tile, faces)
        self._stand_among((y + 1) * TILE, item)
        return item

    def _clear_folk(self):
        for person, _ in self.folk.values():
            self.app.dialogue_actors.pop(person.name.casefold(), None)
        self.folk = {}
        self.walks.clear()
        self.last_walk = None

    def _walk_folk(self, now):
        previous, self.last_walk = self.last_walk, now
        a = self.app
        if previous is None or a.dialogue.active or a.game_menu.active or a.screen != "game":
            return
        elapsed = min(.06, max(0, now - previous))
        # Protect both ends of each party member's step, including the last follower.
        party = {(int(x // TILE), int(y // TILE)) for x, y, _ in a.party_trail.positions}
        if a.field_step:
            party.update((int(x // TILE), int(y // TILE)) for x, y in a.field_step.start)
        for walk in self.walks.values():
            walk.advance(self, elapsed, party)

    def _folk_at(self, tile):
        """Both ends of a step are solid and can be addressed."""
        if tile in self.folk:
            return self.folk[tile]
        return next((self.folk[w.tile] for w in self.walks.values() if w.next is not None and w.next == tile), None)

    def _place_things(self):
        a, c, s, a_roost = self.app, self.app.canvas, self.scale, self.app.roost
        c.delete(TAG)
        a_roost.lamps = []
        self.miller_item = None
        self.app.dialogue_actors.pop(FATHER.casefold(), None)
        self.brothers.clear()
        self._clear_folk()
        self.layers.clear()
        self.birds.clear()
        self.lamps.clear()
        self.motions.clear()
        self.sails = self.yard_gate = None
        things, alive = self._things(), {}
        if a.meadow_wind.covers():
            alive = a.meadow_wind.furnish([step for _, _, steps in things for step in steps], self.spots)
        for key, _, steps in things:
            first = None
            for name, px, py in steps:
                if (name, px, py) in alive:
                    tree = alive[name, px, py]
                    if tree:
                        first = c.create_image(tree.left * s, tree.top * s, image=tree.picture, anchor="nw", tags=(TAG,))
                    continue
                item = c.create_image(px * s, py * s, image=self.sprite(name), anchor="nw", tags=(TAG,))
                first = first or item
                if name.startswith(("arch-town", "gate-town")):
                    self.arch_item = item
                prefix = name.rsplit("-", 1)[0] + "-"
                if name.startswith("roost-") and name not in self.spots:
                    a_roost.placed(item, name)
                if self.room is not None and not name.startswith("roost-"):
                    if prefix in ROOM_MOTION:
                        times = ROOM_MOTION[prefix]
                        for frame in range(len(times)):
                            self.sprite(f"{prefix}{frame}")
                        phase = len(self.motions) * (LAMP_PHASE_MS if prefix == "lantern-" else 230)
                        self.motions.append([item, prefix, times, phase, 0])
                elif name == windehus.MILL_SAILS:
                    self.sails = item
                elif name.startswith("yard-gate-"):
                    self.yard_gate = [item, 0, 0.0]
                elif name.startswith(("sheepbird-", "claret-right-", *BIRDS)):
                    pose = name[:-2]
                    for frame in range(len(BIRD_MS)):
                        self.sprite(f"{pose}-{frame}")
                    self.birds.append([item, pose, len(self.birds) * BIRD_PHASE_MS, int(name[-1])])
                elif name.startswith("lamp-"):
                    for frame in range(len(LAMP_MS)):
                        self.sprite(f"lamp-{frame}")
                    self.lamps.append([item, len(self.lamps) * LAMP_PHASE_MS, int(name[-1])])
            if first:
                self.layers.append((key, first))
        if self.room is windehus_rooms.ROOMS["mill"]:
            self._place_miller()
        elif self.room is windehus_rooms.ROOMS["inn"]:
            self.brothers.place()
        self._place_folk()
        found = self._count_layers()
        # The town stands below the party and everything drawn over the field.
        if found:
            c.tag_lower(TAG, self.app.player_item)
        self.drawn_camera = (0.0, 0.0)

    def _count_layers(self):
        """Note what is standing here, and in what order, for _stack_party. Everything there is, back to front."""
        self.keys = [key for key, _ in self.layers]
        found = self.app.canvas.find_withtag(TAG)
        self.last_item = found[-1] if found else None
        return found

    def step_out(self, key):
        """Somebody leaves what they are doing here to be in a scene, and nobody else on the street stirs. Where they
        were, in map px, and the way they were facing; or None if they aren't about."""
        at = next((tile for tile, (person, _) in self.folk.items() if person.key == key), None)
        if at is None:
            return None
        (person, item), walk = self.folk.pop(at), self.walks.pop(key, None)
        x = at[0] + ((walk.next[0] - at[0]) * walk.progress if walk and walk.next else 0)
        self.app.canvas.delete(item)
        self.app.dialogue_actors.pop(person.name.casefold(), None)
        self.layers = [layer for layer in self.layers if layer[1] != item]
        self._count_layers()
        return ((x + .5) * TILE, (at[1] + .5) * TILE), walk.facing if walk else person.facing

    def step_in(self, key):
        """And goes back to it."""
        where = self.room.name if self.room else townsfolk.STREET
        for person in self.app.roost.folk(townsfolk.arrived(self.assets, where), where):
            if person.key == key and not any(there.key == key for there, _ in self.folk.values()):
                item = self._place_person(person, self.drawn_camera)
                self._count_layers()
                self.app._update_world()
                return item

    @property
    def underground(self):
        """The level under the town the party is on, or None up in the daylight."""
        return next((level for level in (self.below, self.deep, self.east, self.tomb, self.hushwood, self.headwaters, self.glasshouse, self.lamp_road, self.lake,
                                    self.city, self.drovers, self.road)
                     if level.inside), None)

    def _town_sprite(self, name):
        """A piece of furniture from the town's rooms, or something off the street."""
        if name in self.room_spots:
            self._load_furniture()
            return self._crop(self.furniture, self.room_spots, self.room_sprites, name)
        self._load()
        return self._crop(self.atlas, self.spots, self.sprites, name)

    def at_miller(self, tile):
        return self.miller_item is not None and tile == MILLER

    def at_person(self, tile):
        """Whether somebody is standing there, on two legs or a bird's."""
        return self.app.roost.in_the_way(tile) or self.at_miller(tile) or self.brothers.at(tile) is not None or self._folk_at(tile) is not None

    def _over(self, tile):
        """A counter or a fence: people talk across it."""
        if self.room is not None:
            return any(tile in windehus_rooms.footprint(name, x, bottom, self.room_sizes)
                       for name, x, bottom in self.room.things if name.startswith("counter"))
        return windehus.tile_code(*tile) in ("F", "G")

    def _within_reach(self, tile):
        """Whoever the party is talking to when it faces this tile: somebody on it, or just across it."""
        if self.app.in_town and self.underground is None and not self.at_person(tile) and self._over(tile):
            x, y = self.app._world_tile()
            return 2 * tile[0] - x, 2 * tile[1] - y
        return tile

    def at_well(self, tile):
        return self.app.in_town and self.underground is None and self.room is None and tile in WELL

    def at_claret(self, tile):
        return self.app.in_town and self.underground is None and self.room is None and tile in emeric.TIED_UP

    def at_bed(self, tile):
        """One of the inn's beds upstairs."""
        return (self.app.in_town and self.underground is None and self.room is not None and self.room.building == "inn"
                and any(tile in windehus_rooms.footprint(name, x, bottom, self.room_sizes)
                        for name, x, bottom in self.room.things if name.startswith("bed-")))

    def show_gate(self, gate):
        """Redraw a gate as it stands at this moment of opening."""
        name = self.gates.picture(gate)
        if gate == gates.FALLS:
            self.below.show_culvert(name)
        elif self.arch_item is not None:
            self.app.canvas.itemconfigure(self.arch_item, image=self.sprite(name))

    def hint(self, tile):
        """What the action button does here, on the street or in a room."""
        if self.gates.hint(tile):
            return self.gates.hint(tile)
        if self.app.roost.hint(tile):
            return self.app.roost.hint(tile)
        return ("TALK" if self.at_person(self._within_reach(tile)) or self.at_claret(tile) else
                "REST" if self.at_bed(tile) else
                "INSPECT" if self.at_well(tile) else None)

    def interact(self):
        """Talk to whoever the party is facing, or look in the well. True if there was either."""
        tile = self.app._facing_tile()
        near = self._within_reach(tile)
        if self.gates.interact(tile) or self.app.roost.interact():
            return True
        if folk := self._folk_at(near):
            self._talk_to_folk(*folk, tile=near)
        elif self.at_miller(tile):
            self.talk_to_miller()
        elif self.at_claret(tile):
            self._say(*emeric.AT_CLARET)
        elif self.brothers.at(tile):
            self._talk_to_brother(self.brothers.at(tile))
        elif self.at_bed(tile):
            self.app.bunk_rest = InnRest(self)
        elif self.at_well(tile):
            self._say(("", "Cold, and clear to the bottom. Somebody has hung a cup on the winch, and nobody's charging for it.")
                      if self.deep.progress["clear"] else
                      ("", "The bucket comes up brown. A card is tied to the winch: CLEAN WATER, FOUR GOLD. ASK AT THE CART."))
        else:
            return False
        return True

    def _say(self, *lines, then=None):
        a = self.app
        a.held_direction = None
        a.keys.clear()
        a.canvas.itemconfigure(a.interaction_hint, state="hidden")
        a.dialogue.show([DialogueLine(*line) for line in lines if line[0] != "Temur" or self._with_temur()],
                        on_complete=then)

    def _talk_to_folk(self, person, item, tile=None):
        """Whatever is on their mind; then they turn back to what they were doing."""
        walk = self.walks.get(person.key)
        if walk:
            walk.stop(self, tile or walk.tile)
            walk.wait = max(walk.wait, .9)

        def turn_back():
            if self.folk.get(walk.tile if walk else person.tile) == (person, item):
                facing = walk.facing if walk else person.facing
                self.app.canvas.itemconfigure(item, image=self.folk_faces[person.key][facing])

        if person.name == emeric.NAME:
            self.app.emeric.talk(turn_back)
            return
        if self.app.roost.talk(person, turn_back):
            return
        story, clear = self.app.cave_story, self.deep.progress["clear"]
        if brothers.along(self.app, "Rando") and person.key in townsfolk.FOR_RANDO and person.key not in story.get("rando_gifts", ()):
            self._say(*self._rando_asks(person.key), then=turn_back)
            return
        lines = mill_road.news(self.app, person.key) or (
            person.says[townsfolk.mood(clear, story.get("call_stone_lead"))] if person.says else townsfolk.the_list(story, clear))
        def finish():
            turn_back()
            if person.key in arms.TITLES:
                self.app.arms_shop.open(person.key)
            elif person.key == "shopkeeper_m":
                self.app._open_shop(traders.PELL)
        self._say(*((person.name, line) for line in lines), then=finish)

    def _rando_asks(self, key):
        """Somebody Rando has got round, and whatever they had put by. Only the once."""
        story = self.app.cave_story
        story["rando_gifts"] = [*story.get("rando_gifts", ()), key]
        lines, gifts = townsfolk.FOR_RANDO[key]
        for item, count in gifts:
            self.app._receive_loot(item, count)
        return *lines, *(("", item_gain_text(loot_name(item), count)) for item, count in gifts)

    def _talk_to_brother(self, name):
        """Rando came to raise a party for his brother's crew. Once they're out, he has something for Retri,
        and then he has something to ask (brothers.py)."""
        story = self.app.cave_story
        workings = story.get("workings") or {}
        if workings.get("stage") == "complete":
            first = () if story.get("rando_page") else LAST_PAGE
            story["rando_met"] = story["rando_page"] = True
            self.brothers.talk(name, first)
            return
        if story.get("rando_met"):
            self._say(*RANDO_AGAIN)
            return
        story["rando_met"] = True
        clear = self.deep.progress["clear"]
        knows_larvel = story.get("trail_search") or workings.get("stage", "unstarted") != "unstarted"
        self._say(("Rando", "If you're after a room, take your pick. The whole house is out at the well, looking at it.") if clear else
                  ("Rando", "If you're after a room, take your pick. The whole house is out queuing for water."),
                  ("Rando", "I'm Rando, from Sunrest. My brother works the excavation. Larvel. He'll have told you he's fine."),
                  ("Retri", "We've met. He came running when the roof fell in.") if knows_larvel else
                  ("Retri", "I came out through there. I must have missed him."),
                  ("Rando", "He would. Four of his crew are still under the side drift, and the foreman's gone off with his pockets full."),
                  ("Rando", "I came over to raise a party to fetch them out. Two days I've been asking. "
                            + ("Now they all say tomorrow." if clear else "Nobody'll lose their place in the queue.")),
                  ("Rando", "Larvel says stay off that stair unless you're ready for worse than Shalehorn. He doesn't say that sort of thing."))

    def _owed_water(self):
        """They're home, and nobody has told them yet why the mill buys its water."""
        story = self.app.cave_story
        return bool(self._with_temur() and story.get("mill_reunion") and not story.get("well_told")
                    and not self.deep.progress["clear"])

    def _four_gold(self):
        story = self.app.cave_story
        story["well_told"] = True
        if self.deep.progress["seen"]:
            self._say(*FOUR_GOLD, *BEEN_DOWN, then=self.app.stage.release)
        elif story.get(gates.KEY):
            self._say(*FOUR_GOLD, *THE_ARCH, *KEY_ALREADY, then=self.app.stage.release)
        else:
            self._say(*FOUR_GOLD, *THE_ARCH, *THE_KEY, then=lambda: self._hand_over_key(KEEP_BOOTS))

    def _hand_over_key(self, after):
        """The key, held up over the party's heads for a moment, then theirs."""
        a, c, s = self.app, self.app.canvas, self.scale
        a.cave_story[gates.KEY] = True
        cx, cy = a.world_camera
        x, y = (a.x - cx) * s, (a.y - cy) * s - 74
        draw_item_slot(c, x, y, a.game_menu._supply_photo(gates.KEY_NAME), "key_handed", size=52)
        a._play_sfx(self.gates.turn_sound, volume=.7)

        def put_away():
            c.delete("key_handed")
            if after:
                self._say(*after, then=a.stage.release)
            else:
                a.stage.release()

        self._say(("", f"Received the {gates.KEY_NAME}. It's with the Story items."), then=put_away)

    def _with_temur(self):
        return any(p["name"] == "Temur" for p in self.app.party)

    def objective(self):
        if self.road.inside:
            return self.road.objective()
        if self.drovers.inside:
            return self.drovers.objective()
        if self.city.inside:
            return self.city.objective()
        if self.hushwood.inside:
            return self.hushwood.objective()
        if self.headwaters.inside:
            return self.headwaters.objective()
        if self.glasshouse.inside:
            return self.glasshouse.objective()
        if self.lamp_road.inside:
            return self.lamp_road.objective()
        if self.lake.inside:
            return self.lake.objective()
        if self.tomb.inside:
            return self.tomb.objective()
        if self.east.inside:
            return self.east.objective()
        if self.underground:
            return self.deep.objective()
        return self.errand()

    def errand(self):
        """What the town has them doing, wherever they are."""
        if self.deep.progress["clear"] and self.deep.objective():
            return self.deep.objective()
        if self.app.cave_story.get("call_stone_lead"):
            return towpath.upriver_objective(self.app.cave_story)
        if not self._with_temur():
            return ""
        if self.app.cave_story.get("mill_reunion"):
            if self.deep.progress["clear"]:
                return ""
            if not self.app.cave_story.get("well_told"):
                return "Look in on Temur's father at the mill"
            if not self.gates.is_open(gates.TOWN):
                return "Unlock the drain arch, below the well"
            return self.deep.objective() or "Follow the old channel under the town"
        if self.room is None:
            return "Find Temur's father at the northeast windmill"
        return "Approach Temur's father" if self.miller_item is not None else ""

    def on_step(self, tile):
        """Start whatever this step walks into. True if it did."""
        if self.road.inside:
            return self.road.on_step(tile)
        if self.drovers.inside:
            return self.drovers.on_step(tile)
        if self.hushwood.inside:
            return self.hushwood.on_step(tile)
        if self.headwaters.inside:
            return self.headwaters.on_step(tile)
        if self.glasshouse.inside:
            return self.glasshouse.on_step(tile)
        if self.lamp_road.inside:
            return self.lamp_road.on_step(tile)
        if self.lake.inside:
            return self.lake.on_step(tile)
        if self.city.inside:
            return self.city.on_step(tile)
        if self.tomb.inside:
            return self.tomb.on_step(tile)
        if self.east.inside:
            return self.east.on_step(tile)
        if self.deep.inside:
            return self.deep.on_step(tile)
        if self.below.inside:
            if tile[1] < GALLERY_TOP or self.deep.progress["seen"]:
                return False
            self.deep.notice_foul_water()
            return True
        if self.room is None and (self.app.emeric.on_street() or self.app.roost.on_street(tile)):
            return True
        # Leave the doorway clear. The normal path up the aisle ends at the wheel.
        if self.miller_item is None or self.app.cave_story.get("mill_reunion"):
            return False
        dx, dy = tile[0]-MILLER[0], tile[1]-MILLER[1]
        if self._with_temur() and (abs(dx)+abs(dy) == 1 or (dx,dy) == (-2,0)):
            self.talk_to_miller()
            return True
        return False

    def talk_to_miller(self):
        a = self.app
        a.held_direction = None
        a.keys.clear()
        a.canvas.itemconfigure(a.interaction_hint, state="hidden")
        if self._with_temur() and not a.cave_story.get("mill_reunion") and not self._owed_thanks():
            self._stage_reunion()
            return
        x, y = a._world_tile()
        if y == MILLER[1]:
            a.direction = "right" if x < MILLER[0] else "left"
        else:
            a.direction = "down" if y < MILLER[1] else "up"
        a.walk_frame = 0
        a._update_world()
        if self._owed_thanks():
            self._thank_for_the_water()
        elif self._owed_talk():
            self._talk_upriver()
        elif self.app.cave_story.get("mill_reunion") and mill_road.mill_settles(a):
            a.dialogue.show([DialogueLine(*line) for line in mill_road.mill_pays(a, FATHER) if line[0] != "Temur" or self._with_temur()])
            a._update_world()
        elif self._owed_water():
            self._four_gold()
        elif not self._with_temur():
            if a.temur_story == "waiting" and a.cave_story.get("trail_search"):
                reply = "He's resting by the blue stone in Astral Hollow. I'll go back for him."
            else:
                reply = "We took different roads. I'll tell him you're here when I see him."
            a.dialogue.show([
                DialogueLine(FATHER, "Have you seen my son, Temur? He went up to the excavation."),
                DialogueLine("Retri", reply),
                DialogueLine(FATHER, "Thank you. I'll keep the lamp lit for him."),
            ] + ([] if self.deep.progress["clear"] else [
                DialogueLine(FATHER, "Have a cup while you're here. It's four gold the barrel, so mind you don't spill it."),
            ]) + ([] if a.cave_story.get(gates.KEY) else [DialogueLine(*line) for line in (*ON_HIS_OWN, *THE_KEY)]),
                on_complete=None if a.cave_story.get(gates.KEY) else lambda: self._hand_over_key(()))
        elif a.cave_story.get("call_stone_lead"):
            a.dialogue.show([
                DialogueLine(FATHER, "The east trail, by the woods. The watchman knows my name."),
            ])
        elif a.cave_story.get("mill_reunion"):
            a.dialogue.show([
                DialogueLine(FATHER, "Hear that? Just the grain. No more rattle."),
                DialogueLine("Temur", "And you said those bearings had another winter in them."),
            ])

    def _owed_thanks(self):
        """Clean water in the well, and he hasn't heard yet who to thank for it."""
        water = self.deep.progress
        return water["clear"] and not water["thanked"] and (self.app.cave_story.get("mill_reunion") or not self._with_temur())

    def _thank_for_the_water(self):
        a = self.app
        self.deep.record("thanked")
        a.gold += THANKS_GOLD
        a._receive_loot("Ether", 2)
        a.dialogue.show([DialogueLine(*line) for line in (
            (FATHER, "The well ran clear this morning. I drew a cup and just stood there with it."),
            ("Retri", "The Dregs had both sluices shut. They won't be back."),
            ("Temur", "There was a toad, Father. The size of this room."),
            (FATHER, "Paying four gold for our own water, and too proud to ask why."),
            (FATHER, "The whole square passed a hat round. Take it. It's what we'd have spent on barrels."),
            ("", f"+{THANKS_GOLD} gold  ·  +2 Ether"),
        ) if line[0] != "Temur" or self._with_temur()], on_complete=self._talk_upriver if self._owed_talk() else None)
        a._update_world()

    def _owed_talk(self):
        """The water is clean and thanked for, Temur is here, and they haven't yet sat down over his
        rubbing of the seal."""
        a = self.app
        return (self.deep.progress["thanked"] and self._with_temur() and a.cave_story.get("mill_reunion")
                and not a.cave_story.get("call_stone_lead"))

    def _talk_upriver(self):
        """Over Temur's rubbing: the Veskar cuts, the guardian the tablets keep asleep, and the red
        Call Stone Vetch's gang hauled upriver. It sends Retri and Temur east, past the watch."""
        a = self.app
        a.cave_story["call_stone_lead"] = True
        a.dialogue.show([DialogueLine(*line) for line in UPRIVER], on_complete=a._update_world)

    def _stage_reunion(self):
        """Temur goes up to his father and Retri stands by him, however they came in. The view settles low
        enough to keep all three clear of the dialogue."""
        a = self.app
        x, y = MILLER
        self.app.canvas.itemconfigure(a.cave_objective, text="")
        a.stage.walk({"Temur": ((x - 1, y), "right"), "Retri": ((x - 2, y), "right")}, self._reunion,
                     camera=(a._center_camera((x + .5) * TILE, y * TILE)[0], (y + .5) * TILE - 92))

    def _reunion(self):
        a = self.app
        a.canvas.itemconfigure(self.miller_item, image=self.miller_faces["left"])
        rescue = ("Shalehorn caught me by the blue stone. Retri got me out."
                  if a.cave_story.get("trail_search") else
                  "The entrance came down behind us. We made it out together.")
        a.dialogue.show([
            DialogueLine(FATHER, "Temur? Come here, lad. Let me look at you."),
            DialogueLine("Temur", "It's only dust, Father."),
            DialogueLine(FATHER, "Then why's Retri holding you up?"),
            DialogueLine("Temur", rescue),
            DialogueLine(FATHER, "And here I was waiting for a pair of mill bearings."),
            DialogueLine("Retri", "Here you go. Sorry about the wrapping."),
            DialogueLine(FATHER, "I can get bearings anywhere. You brought my son home."),
            DialogueLine("Temur", "There's something else. I took a rubbing of the seal."),
            DialogueLine("", "Temur unfolds the paper. His father brushes flour from his hands."),
            DialogueLine(FATHER, "Hold it up to the lamp. See how those cuts cross the old lines?"),
            DialogueLine("Temur", "Someone changed it."),
            DialogueLine(FATHER, "We'll look at it together. First, sit down. Both of you."),
        ], on_complete=self._finish_reunion)

    def _finish_reunion(self):
        a = self.app
        a.cave_story["mill_reunion"] = True
        a._update_world()
        if self._owed_water():
            self._four_gold()
        else:
            a.stage.release()

    # --- coming and going --------------------------------------------------------------

    def enter(self):
        """Arrive on the road from Sunrest."""
        a = self.app
        a.in_town = True
        a.outdoors, a.in_chamber = True, False
        self.room = self.door = None
        a.cave = self.map
        a.x, a.y = self.map.spawn
        a.direction = "up"
        self._arrive()
        self._place_things()
        a._update_world(force=True)
        a._start_area_music()
        self.lamp_road.come_home()
        self.lake.come_home()

    def leave(self, tile, direction="down"):
        """Walk back out to the grasslands: down the road from town, or west out of the woods."""
        a = self.app
        a.in_town = False
        self._clear()
        a.cave = a.grassland_map
        a.x, a.y = (tile[0] + .5) * TILE, (tile[1] + .5) * TILE
        a.direction = direction
        self._arrive()
        a._update_world(force=True)
        a._start_area_music()

    def _clear(self):
        """Take down the street or the room the party has just left."""
        self.room = self.door = self.arch_item = None
        self.app.canvas.delete("key_handed")
        self.miller_item = None
        self.app.dialogue_actors.pop(FATHER.casefold(), None)
        self.brothers.clear()
        self._clear_folk()
        self.app.canvas.delete(TAG)
        self.layers.clear()
        self.birds.clear()
        self.lamps.clear()
        self.motions.clear()
        self.sails = None

    def descend(self, door):
        """Go down into the spillway, by the drain arch in town or the culvert beside the falls."""
        self._go_under(lambda: self.below.enter(door))

    def _go_under(self, enter, town=True):
        """Hand over to a level. town: whether it needs the town's own pictures (the towpath doesn't)."""
        a = self.app
        if town:
            self._load()
        self._clear()
        a.in_town = True
        a.outdoors, a.in_chamber = True, False
        self._arrive()
        enter()
        a._update_world(force=True)
        a._start_area_music()

    def go_west(self):
        """Out by the chained gate at the end of the field road, onto the Drovers' Road."""
        self._go_under(self.drovers.enter, town=False)

    def resume_west(self, tile, direction):
        """Set the party down on the Drovers' Road, where it saved."""
        if not self.drovers.walkable((tile[0] + .5) * TILE, (tile[1] + .5) * TILE):   # a map that has since changed
            tile = drovers_road.RESUME
        self._go_under(lambda: self.drovers.arrive(*tile, direction), town=False)

    def go_up_the_road(self):
        """North out of the fields by the cut in their cliff, onto the Mill Road."""
        self._go_under(self.road.enter, town=False)

    def go_down_the_road(self):
        """South out of town, onto the other end of it."""
        self._go_under(lambda: self.road.enter(from_town=True), town=False)

    def resume_road(self, tile, direction):
        """Set the party down on the Mill Road, where it saved."""
        if tile not in mill_road.M.floor(self.road.progress["stair"]) - {mill_road.M.TRADER} - mill_road.M.BY_THE_LIGHT:      # a map that has since changed
            tile = mill_road.RESUME
        self._go_under(lambda: self.road.arrive(*tile, direction), town=False)

    def go_east(self):
        """In under the trees past the watch's fence, into the East Woods."""
        self._go_under(self.east.enter, town=False)

    def resume_east(self, tile, direction):
        """Set the party down on the towpath, where it saved."""
        if tile not in self.east.floor:                      # a map that has since changed
            tile = towpath.RESUME
        self._go_under(lambda: self.east.arrive(*tile, direction), town=False)

    def resume_tomb(self, tile, direction):
        """Set the party down in the keepers' tomb, where it saved."""
        if not self.tomb.walkable((tile[0] + .5) * TILE, (tile[1] + .5) * TILE):   # a map that has since changed
            tile = tomb.M.ARRIVAL
        self._go_under(lambda: self.tomb.arrive(*tile, direction), town=False)

    def resume_city(self, tile, direction):
        """Set the party down in the sunken city, where it saved."""
        if not self.city.walkable((tile[0] + .5) * TILE, (tile[1] + .5) * TILE):   # a map that has since changed
            tile = city.M.ARRIVAL
        self._go_under(lambda: self.city.arrive(*tile, direction), town=False)

    def go_down_chapel(self, tile):
        """Down through the floor of the fallen chapel, into the sunken city."""
        self._go_under(lambda: self.city.climb_down(tile[0] % 2), town=False)

    def resume_hushwood(self, tile, direction):
        """Set the party down in the Hushwood, where it saved."""
        if not self.hushwood.walkable((tile[0] + .5) * TILE, (tile[1] + .5) * TILE):   # a map that has since changed
            tile = hushwood.RESUME
        self._go_under(lambda: self.hushwood.arrive(*tile, direction), town=False)

    def resume_headwaters(self, tile, direction):
        """Set the party down on the climb to the Headwaters, where it saved."""
        if tile not in headwaters.M.floor(self.headwaters.progress["ferry"]):      # a map that has since changed
            tile = headwaters.M.RESUME
        if self.headwaters.night_at(tile):                  # a journey saved out in the yard, before there was a road to go up
            self.resume_lamp_road(tile, direction)
            return
        self._go_under(lambda: self.headwaters.arrive(*tile, direction), town=False)

    def resume_glasshouse(self, tile, direction):
        """Set the party down in the Glasshouse, where it saved."""
        if not self.glasshouse.walkable((tile[0] + .5) * TILE, (tile[1] + .5) * TILE):   # a map that has since changed
            tile = glasshouse.M.ARRIVAL
        self._go_under(lambda: self.glasshouse.arrive(*tile, direction), town=False)

    def resume_lamp_road(self, tile, direction):
        """Set the party down on the lamp road, where it saved."""
        if tile not in lamp_road.M.floor(self.lamp_road.stones_up):               # a map that has since changed
            tile = lamp_road.M.PORCH
        self._go_under(lambda: self.lamp_road.arrive(*tile, direction), town=False)

    def resume_lake(self, tile, direction):
        """Set the party down at the head of the river, where it saved."""
        if tile not in lake.M.floor(self.lake.progress):    # a map that has since changed
            tile = lake.M.ARRIVAL
        self._go_under(lambda: self.lake.arrive(*tile, direction), town=False)

    def resume_below(self, tile, direction):
        """Set the party down in the Old Waterway, where it saved."""
        if tile not in self.deep.floor or self.deep.blocked(tile):       # a map that has since changed
            tile = self.deep.landing
        self._go_under(lambda: self.deep.arrive(*tile, direction))

    def surface(self, door):
        """Leave a level by whichever way the party walked."""
        a = self.app
        if self.road.inside:
            self.road.leave()
            if door in mill_road.M.TO_TOWN:
                self.enter()
            else:
                self.leave(mill_road.FIELD_DOORSTEP)
            return
        if self.drovers.inside:
            self.drovers.leave()
            self.leave(drovers_road.FIELD_DOORSTEP, "right")
            return
        if self.hushwood.inside:
            self.hushwood.leave()
            if door in hushwood.WAY_UP:                      # on up beside the river
                self._go_under(lambda: self.headwaters.enter(door[1] - hushwood.WAY_UP[0][1]), town=False)
                return
            self._go_under(lambda: self.east.arrive(*towpath.FROM_HUSHWOOD, "left"), town=False)
            return
        if self.lake.inside:                                # down the last stair
            self.lake.leave()
            self._go_under(lambda: self.lamp_road.come_back_down(door[0]), town=False)
            return
        if self.lamp_road.inside and door in lamp_road.M.LAST_STAIR:
            self.lamp_road.leave()
            self._go_under(lambda: self.lake.arrive(door[0], lake.M.ARRIVAL[1], "up"), town=False)
            return
        if self.lamp_road.inside:                           # back over the river, and down the falls
            self.lamp_road.leave()
            self._go_under(lambda: self.headwaters.arrive(door[0] - 1, door[1], "left"), town=False)
            self.lamp_road.come_down()
            return
        if self.glasshouse.inside:                          # out onto its steps
            slept = self.glasshouse.progress["slept"]
            self.glasshouse.leave()
            x, y = min(headwaters.M.DOORS)
            half = door[0] - min(glasshouse.M.WAY_OUT)[0]
            if slept:                                       # and it is the middle of the night
                self._go_under(lambda: self.lamp_road.enter(half), town=False)
                return
            self._go_under(lambda: self.headwaters.arrive(x + half, y + 1, "down"), town=False)
            return
        if self.headwaters.inside:
            self.headwaters.leave()
            x, y = hushwood.WAY_UP[0]
            self._go_under(lambda: self.hushwood.arrive(x - 2, door[1] - min(y for _, y in headwaters.M.TO_WOOD) + y, "left"), town=False)
            return
        if self.city.inside:
            if self.city.through(door):                      # only in or out of one of its houses
                return
            self.city.leave()
            half = door[0] % 2                               # the doorways are two wide: they keep to their side
            if door in city.M.CHAPEL_DOOR:                   # up the long stair, into the chapel
                x, y = city.ChapelStair.DOORSTEP
                self.leave((x + half, y), "up")
            else:                                            # and up the other, in behind Odra
                self._go_under(lambda: self.tomb.arrive(*tomb.M.RIVER_DOOR[half], "down"), town=False)
            return
        if self.tomb.inside:
            self.tomb.door.goodbye()
            self.tomb.leave()
            if door in tomb.RIVER_FACE:
                self._go_under(lambda: self.city.enter(door[0] - tomb.M.RIVER_DOOR[0][0]), town=False)
                return
            self._go_under(lambda: self.east.arrive(*towpath.FROM_TOMB, "down"), town=False)
            return
        if self.east.inside:
            self.east.leave()
            if door in towpath.DOOR_IN:                      # up the steps, in at the keepers' door
                self._go_under(self.tomb.enter, town=False)
                return
            if door == towpath.WAY_ON:                       # on past the boundary stones
                self._go_under(self.hushwood.enter, town=False)
                return
            self.leave(TRAIL_INSIDE[0], "left")              # in the fence's gap, Temur a step behind
            self.lamp_road.come_home()
            self.lake.come_home()
            return
        if self.deep.inside:
            self.deep.leave()
            self.descend(STAIR_DOWN)
            return
        self.below.leave()
        if door == STAIR_DOWN:
            self._go_under(self.deep.enter)
            self.deep.arrived()
            return
        if door == CULVERT:
            self.leave(CLIFF_DOORSTEP)
            return
        a.cave = self.map
        a.x, a.y = (TOWN_ARCH[0] + .5) * TILE, (TOWN_ARCH[1] + 1.5) * TILE
        a.direction = "down"
        self._arrive()
        self._place_things()
        a._update_world(force=True)
        a._start_area_music()

    def passage(self, tile):
        """True if stepping onto this tile takes the party somewhere else: out of town down
        the road, in at a door, up or down a room's stairs, or out through its doorway."""
        if self.underground:
            return self.underground.exit_at(tile)
        if self.room is not None:
            return windehus_rooms.leaves_room(self.room, tile) or tile in windehus_rooms.stairs(self.room)
        return (windehus.leaves_town(tile) or tile == TOWN_ARCH and self.gates.is_open(gates.TOWN)
                or tile in self.entrances)

    def go(self, tile):
        """Take the passage onto this tile (see passage)."""
        if self.underground:
            self.surface(tile)
        elif self.room is not None:
            if self.room.above or tile in windehus_rooms.stairs(self.room):
                self._show_room(*windehus_rooms.other_floor(self.room, tile))
            else:
                self.exit_room()
        elif windehus.leaves_town(tile):
            self.go_down_the_road()
        elif tile == TOWN_ARCH:
            self.descend(DRAIN)
        else:
            self.enter_room(self.entrances[tile], tile)

    def enter_room(self, name, door):
        """Step in at a door: arrive just inside the room's doorway, facing in."""
        self.door = door
        room = windehus_rooms.ROOMS[name]
        self._show_room(room, windehus_rooms.arrival(room), "up")

    def _show_room(self, room, tile, facing):
        """Stand the party in a room: in from the street, or from another floor of the same house."""
        a = self.app
        self.room = room
        self._load_room(room)
        a.cave = self.room_maps[room.name]
        a.x, a.y = (tile[0] + .5) * TILE, (tile[1] + .5) * TILE
        a.direction = facing
        self._arrive()
        self._place_things()
        a._update_world(force=True)

    def exit_room(self):
        """Step out through the doorway, onto the street in front of the door."""
        a = self.app
        x, y = self.door
        self.room = self.door = None
        a.cave = self.map
        a.x, a.y = (x + .5) * TILE, (y + 1.5) * TILE
        a.direction = "down"
        self._arrive()
        self._place_things()
        a._update_world(force=True)

    def redraw(self):
        """Something about the street or the room has changed: stand it all up again."""
        self._place_things()
        self.app._update_world(force=True)

    def _arrive(self):
        a = self.app
        a.riding.arrived()
        a._area_step_latch = True
        a.encounters.reset()
        a.chunk_cache.clear()

    # --- every frame -------------------------------------------------------------------

    def render(self, camera):
        self.below.render_cliff(camera)
        self.chapel.render(camera)
        if self.underground:
            self.underground.render(camera)
            return
        if not self.here() or not self.layers:
            return
        c, s = self.app.canvas, self.scale
        c.scroll_layer(TAG, self.drawn_camera, camera, s)
        self.drawn_camera = camera
        self._stack_party()
        c.tag_raise(self.app.interaction_hint)

    def _stack_party(self):
        """Slot each walker just below the first thing standing in front of it, back to front,
        so a follower beside the leader keeps the order the field code gave it."""
        a, c = self.app, self.app.canvas
        walkers = [(y, item) for _, y, item in a.field_walkers]
        if self.miller_item is not None:
            walkers.append(((MILLER[1]+.5)*TILE, self.miller_item))
        for y, item in sorted(walkers, key=lambda walker: walker[0]):
            index = bisect_right(self.keys, y + TILE / 2)
            if index < len(self.layers):
                c.tag_lower(item, self.layers[index][1])
            else:
                c.tag_raise(item, self.last_item)

    def _swing_yard_gate(self, now):
        """The gate of The Roost's yard, a frame at a time: open while one of the party is by it, or Nessa is showing them
        round, and shut after them."""
        if self.yard_gate is None:
            return
        item, frame, moved = self.yard_gate
        a = self.app
        tiles = {a._world_tile(), *((int(x // TILE), int(y // TILE)) for x, y, _ in a.party_trail.positions), *(extra.tile for extra in a.stage.extras.values())}
        goal = YARD_GATE_FRAMES - 1 if tiles & windehus.YARD_GATE else 0
        if frame != goal and now - moved >= YARD_GATE_SECONDS:
            frame += 1 if goal > frame else -1
            self.yard_gate[1:] = frame, now
            a.canvas.itemconfigure(item, image=self.sprite(f"yard-gate-{frame}"))

    def animate(self, now):
        if self.underground:
            self.underground.animate(now)
            return
        if not self.here() or not self.layers:
            return
        if self.walks:
            self._walk_folk(now)
        c = self.app.canvas
        frame = int(now / SAIL_SECONDS) % 4
        if self.sails is not None and frame != self.sail_frame:
            self.sail_frame = frame
            c.itemconfigure(self.sails, image=self.sprite(f"windmill-sails-{frame}"))
        self._swing_yard_gate(now)
        for bird in self.birds:
            item, pose, phase, shown = bird
            frame = _frame_at((now * 1000 + phase) % sum(BIRD_MS), BIRD_MS)
            if frame != shown:
                bird[3] = frame
                c.itemconfigure(item, image=self.sprite(f"{pose}-{frame}"))
        for lamp in self.lamps:
            item, phase, shown = lamp
            frame = _frame_at((now * 1000 + phase) % sum(LAMP_MS), LAMP_MS)
            if frame != shown:
                lamp[2] = frame
                c.itemconfigure(item, image=self.sprite(f"lamp-{frame}"))
        for motion in self.motions:
            item, prefix, times, phase, shown = motion
            frame = _frame_at((now * 1000 + phase) % sum(times), times)
            if frame != shown:
                motion[4] = frame
                c.itemconfigure(item, image=self.sprite(f"{prefix}{frame}"))


def _frame_at(t, durations):
    """Which frame of a loop with these durations (ms) is showing t ms into it."""
    frame = 0
    while t >= durations[frame]:
        t -= durations[frame]
        frame += 1
    return frame
