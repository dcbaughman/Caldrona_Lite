"""Windehus in the field, and the rooms behind its doors.

The town's flat layer (grass, paving, walls, stairs and shade) comes baked into one image by
prepare_town_tiles.py, and the world chunks are cut from it. Every house, tree, fence and prop is
its own canvas image, stacked back to front, and the party is slotted in among them by the row it
stands on, so it walks behind a house or in front of it. The mill's sails turn, the sheep-birds in
the hay pen breathe and the square's lamps flicker.

Walking into the door of the inn, a shop or the mill goes inside (windehus_rooms.py). A room works
the same way: its floor and walls come baked by prepare_town_rooms.py, and its furniture stands
in sorted order round the party. Hearth fires and the forge flicker and the mill's spur wheel
turns. Stepping out through the doorway goes back to the street, in front of the door.
"""
from bisect import bisect_right
import json
import tkinter as tk

from dialogue import DialogueLine
from grassland import FROM_TOWN
from spillway import CLIFF_DOORSTEP, CULVERT, DRAIN, GALLERY_TOP, STAIR_DOWN, Spillway, TOWN_ARCH
from waterway import Waterway
import windehus
import windehus_rooms

TILE = windehus.TILE
TAG = "windehus_town"
FATHER = "Temur's Father"
MILLER = windehus_rooms.ROOMS["mill"].npc_spots["miller"]
THANKS_GOLD = 240                      # what the town collected for whoever cleaned the well
GROUND = "windehus-ground.png"
SAIL_SECONDS = .3              # each frame is a sixteenth turn of the sails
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


class WindehusTown:
    def __init__(self, app, assets, scale):
        self.app, self.scale = app, scale
        self.art = assets / "town"
        self.spots = json.loads((self.art / "tileset.json").read_text(encoding="utf-8"))
        self.sizes = {name: (w, h) for name, (x, y, w, h) in self.spots.items()}
        self.map = TownMap(windehus.floor(self.sizes))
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
        app.dialogue.register_portrait(FATHER, assets / "portraits" / "cast" / "miller.png")
        # Under the square, and under that.
        self.deep = Waterway(app, assets, scale, self._lantern_frames, self._town_sprite)
        self.below = Spillway(app, assets, scale, self._lantern_frames, self.deep.foul)
        self.room = None               # the Room the party is in, or None on the street
        self.door = None               # the town door it came in by
        self.atlas = self.ground = self.furniture = None
        self.room_grounds = {}
        self.sprites = {}
        self.room_sprites = {}
        self.layers = []           # (foot y, lowest canvas item) back to front
        self.keys = []
        self.sails = None
        self.sail_frame = 0
        self.birds = []            # [item, facing, phase ms, frame]
        self.lamps = []            # [item, phase ms, frame]
        self.motions = []          # indoors: [item, prefix, frame times, phase ms, frame]
        self.drawn_camera = (0.0, 0.0)

    def here(self):
        return self.app.in_town

    def location(self):
        if self.deep.inside:
            return self.deep.location()
        if self.below.inside:
            return self.below.title
        return self.room.title if self.room else "Windehus"

    # --- art ---------------------------------------------------------------------------

    def _load(self):
        if self.ground is not None:
            return
        root = self.app.root
        self.atlas = tk.PhotoImage(master=root, file=str(self.art / "tileset.png"))
        self.ground = tk.PhotoImage(master=root, file=str(self.art / GROUND))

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
            cache[name] = image
        return cache[name]

    def sprite(self, name):
        """A town sprite, or a piece of furniture while indoors."""
        if name == "arch-town":
            return self.below.scaled(name)
        if self.room is not None:
            return self._crop(self.furniture, self.room_spots, self.room_sprites, name)
        return self._crop(self.atlas, self.spots, self.sprites, name)

    def chunk(self, key, tiles):
        """One world chunk of the flat layer, at screen scale. Past the edge of a room it is
        left clear, so the dark of the canvas shows."""
        if self.underground:
            return self.underground.chunk(key, tiles)
        size, s = tiles * TILE, self.scale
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
        if self.room is not None:
            return windehus_rooms.things(self.room, self.room_sizes)
        # The drain arch stands against the lower retaining wall, over its own two rows.
        x, y = TOWN_ARCH
        arch = ((y + 1) * TILE, x * TILE, [("arch-town", x * TILE - 8, (y - 1) * TILE)])
        return sorted(windehus.things(self.sizes) + [arch], key=lambda thing: thing[:2])

    def _lantern_frames(self):
        """The wall lanterns' pictures and times, for the spillway to hang too."""
        self._load_furniture()
        return ([self._crop(self.furniture, self.room_spots, self.room_sprites, f"lantern-{frame}")
                 for frame in range(len(LAMP_MS))], LAMP_MS)

    def _place_miller(self):
        a = self.app
        if not self.miller_faces:
            self.miller_faces = {direction: frames[0] for direction, frames
                                 in a._load_player("Miller").items()}
        x, y = MILLER
        self.miller_item = a.canvas.create_image(
            (x+.5)*TILE*self.scale, (y+.5)*TILE*self.scale,
            image=self.miller_faces["down"], tags=(TAG, "mill_father"))
        a.dialogue_actors[FATHER.casefold()] = (self.miller_item, MILLER, self.miller_faces)

    def _place_things(self):
        c, s = self.app.canvas, self.scale
        c.delete(TAG)
        self.miller_item = None
        self.app.dialogue_actors.pop(FATHER.casefold(), None)
        self.layers.clear()
        self.birds.clear()
        self.lamps.clear()
        self.motions.clear()
        self.sails = None
        for index, (key, _, steps) in enumerate(self._things()):
            first = None
            for name, px, py in steps:
                item = c.create_image(px * s, py * s, image=self.sprite(name), anchor="nw", tags=(TAG,))
                first = first or item
                prefix = name.rsplit("-", 1)[0] + "-"
                if self.room is not None:
                    if prefix in ROOM_MOTION:
                        times = ROOM_MOTION[prefix]
                        for frame in range(len(times)):
                            self.sprite(f"{prefix}{frame}")
                        phase = len(self.motions) * (LAMP_PHASE_MS if prefix == "lantern-" else 230)
                        self.motions.append([item, prefix, times, phase, 0])
                elif name == windehus.MILL_SAILS:
                    self.sails = item
                elif name.startswith("sheepbird-"):
                    facing = name.split("-")[1]
                    for frame in range(len(BIRD_MS)):
                        self.sprite(f"sheepbird-{facing}-{frame}")
                    self.birds.append([item, facing, len(self.birds) * BIRD_PHASE_MS, int(name[-1])])
                elif name.startswith("lamp-"):
                    for frame in range(len(LAMP_MS)):
                        self.sprite(f"lamp-{frame}")
                    self.lamps.append([item, len(self.lamps) * LAMP_PHASE_MS, int(name[-1])])
            self.layers.append((key, first))
        if self.room is windehus_rooms.ROOMS["mill"]:
            self._place_miller()
        self.keys = [key for key, _ in self.layers]
        found = c.find_withtag(TAG)
        self.last_item = found[-1] if found else None
        # The town stands below the party and everything drawn over the field.
        if found:
            c.tag_lower(TAG, self.app.player_item)
        self.drawn_camera = (0.0, 0.0)

    @property
    def underground(self):
        """The level under the town the party is on, or None up in the daylight."""
        return next((level for level in (self.below, self.deep) if level.inside), None)

    def _town_sprite(self, name):
        """A piece of furniture from the town's rooms, or something off the street."""
        if name in self.room_spots:
            self._load_furniture()
            return self._crop(self.furniture, self.room_spots, self.room_sprites, name)
        self._load()
        return self._crop(self.atlas, self.spots, self.sprites, name)

    def at_miller(self, tile):
        return self.miller_item is not None and tile == MILLER

    def _with_temur(self):
        return any(p["name"] == "Temur" for p in self.app.party)

    def objective(self):
        if self.underground or self.deep.progress["clear"] and self.deep.objective():
            return self.deep.objective()
        if not self._with_temur() or self.app.cave_story.get("mill_reunion"):
            return ""
        if self.room is None:
            return "Find Temur's father at the northeast windmill"
        return "Approach Temur's father" if self.miller_item is not None else ""

    def on_step(self, tile):
        """Start whatever this step walks into. True if it did."""
        if self.deep.inside:
            return self.deep.on_step(tile)
        if self.below.inside:
            if tile[1] < GALLERY_TOP or self.deep.progress["seen"]:
                return False
            self.deep.notice_foul_water()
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
        x, y = a._world_tile()
        if y == MILLER[1]:
            a.direction = "right" if x < MILLER[0] else "left"
        else:
            a.direction = "down" if y < MILLER[1] else "up"
        a.walk_frame = 0
        a._update_world()
        if self._owed_thanks():
            self._thank_for_the_water()
        elif not self._with_temur():
            if a.temur_story == "waiting" and a.cave_story.get("trail_search"):
                reply = "He's resting by the blue stone in Astral Hollow. I'll go back for him."
            else:
                reply = "We took different roads. I'll tell him you're here when I see him."
            a.dialogue.show([
                DialogueLine(FATHER, "Have you seen my son, Temur? He went up to the excavation."),
                DialogueLine("Retri", reply),
                DialogueLine(FATHER, "Thank you. I'll keep the lamp lit for him."),
            ])
        elif a.cave_story.get("mill_reunion"):
            a.dialogue.show([
                DialogueLine(FATHER, "Hear that? Just the grain. No more rattle."),
                DialogueLine("Temur", "And you said those bearings had another winter in them."),
            ])
        else:
            self._stage_reunion()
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
        ) if line[0] != "Temur" or self._with_temur()])
        a._update_world()

    def _stage_reunion(self):
        # The dialogue panel covers the aisle behind the leader. Bring both
        # heroes up beside the wheel without changing formation or party order.
        a = self.app
        c = a.canvas
        c.itemconfigure(a.cave_objective, text="")
        c.itemconfigure("world_party", state="hidden")
        c.itemconfigure(self.miller_item, image=self.miller_faces["left"])
        # Leave a strip of floor above the top edge of the dialogue panel.
        c.move(self.miller_item, 0, -4*self.scale)
        cx, cy = a.world_camera
        for name, offset in (("Retri", -2), ("Temur", -1)):
            person = next(p for p in a.party if p["name"] == name)
            c.create_image(((MILLER[0]+offset+.5)*TILE-cx)*self.scale,
                           ((MILLER[1]+.5)*TILE-cy-4)*self.scale,
                           image=a._field_costume(person)["right"][0], tags=(TAG, "mill_reunion"))

    def _finish_reunion(self):
        a = self.app
        a.cave_story["mill_reunion"] = True
        a.canvas.delete("mill_reunion")
        a.canvas.move(self.miller_item, 0, 4*self.scale)
        a.canvas.itemconfigure(a.player_item, state="normal")
        a._update_world()

    # --- coming and going --------------------------------------------------------------

    def enter(self):
        """Arrive on the road from Sunrest."""
        a = self.app
        self._load()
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

    def leave(self, tile):
        """Walk back down the road to the grasslands, at the north end of the west road."""
        a = self.app
        a.in_town = False
        self._clear()
        a.cave = a.grassland_map
        a.x, a.y = (tile[0] + .5) * TILE, (tile[1] + .5) * TILE
        a.direction = "down"
        self._arrive()
        a._update_world(force=True)
        a._start_area_music()

    def _clear(self):
        """Take down the street or the room the party has just left."""
        self.room = self.door = None
        self.miller_item = None
        self.app.dialogue_actors.pop(FATHER.casefold(), None)
        self.app.canvas.delete(TAG)
        self.layers.clear()
        self.birds.clear()
        self.lamps.clear()
        self.motions.clear()
        self.sails = None

    def descend(self, door):
        """Go down into the spillway, by the drain arch in town or the culvert beside the falls."""
        self._go_under(lambda: self.below.enter(door))

    def _go_under(self, enter):
        a = self.app
        self._load()
        self._clear()
        a.in_town = True
        a.outdoors, a.in_chamber = True, False
        self._arrive()
        enter()
        a._update_world(force=True)
        a._start_area_music()

    def resume_below(self, tile, direction):
        """Set the party down in the Old Waterway, where it saved."""
        if tile not in self.deep.floor or self.deep.blocked(tile):       # a map that has since changed
            tile = self.deep.landing
        self._go_under(lambda: self.deep.arrive(*tile, direction))

    def surface(self, door):
        """Leave a level by whichever way the party walked."""
        a = self.app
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
        the road, in at a door, or out through a room's doorway."""
        if self.underground:
            return self.underground.exit_at(tile)
        if self.room is not None:
            return windehus_rooms.leaves_room(self.room, tile)
        return windehus.leaves_town(tile) or tile == TOWN_ARCH or tile in self.entrances

    def go(self, tile):
        """Take the passage onto this tile (see passage)."""
        if self.underground:
            self.surface(tile)
        elif self.room is not None:
            self.exit_room()
        elif windehus.leaves_town(tile):
            self.leave(FROM_TOWN)
        elif tile == TOWN_ARCH:
            self.descend(DRAIN)
        else:
            self.enter_room(self.entrances[tile], tile)

    def enter_room(self, name, door):
        """Step in at a door: arrive just inside the room's doorway, facing in."""
        a = self.app
        self.room, self.door = windehus_rooms.ROOMS[name], door
        self._load_room(self.room)
        a.cave = self.room_maps[name]
        a.x, a.y = a.cave.spawn
        a.direction = "up"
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

    def _arrive(self):
        a = self.app
        a._area_step_latch = True
        a.encounters.reset()
        a.chunk_cache.clear()

    # --- every frame -------------------------------------------------------------------

    def render(self, camera):
        self.below.render_cliff(camera)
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

    def animate(self, now):
        if self.underground:
            self.underground.animate(now)
            return
        if not self.here() or not self.layers:
            return
        c = self.app.canvas
        frame = int(now / SAIL_SECONDS) % 4
        if self.sails is not None and frame != self.sail_frame:
            self.sail_frame = frame
            c.itemconfigure(self.sails, image=self.sprite(f"windmill-sails-{frame}"))
        for bird in self.birds:
            item, facing, phase, shown = bird
            frame = _frame_at((now * 1000 + phase) % sum(BIRD_MS), BIRD_MS)
            if frame != shown:
                bird[3] = frame
                c.itemconfigure(item, image=self.sprite(f"sheepbird-{facing}-{frame}"))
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
