"""The Spillway: the old channel under Windehus, and the chamber of the white stone.

The town's spring rises beneath the market square. Its overflow runs south through a dressed
stone channel and out of the cliff as the waterfall by the Windehus road. North to south:
    the chamber     round, under the well. Its floor is one pale stone without a joint, and the
                    well shaft lets daylight down on Senbranka, afloat at the middle of a moat
    the causeway    one slab wide, with the channel on both sides
    the gallery     walks along both banks, a slab bridge at each end, and the drain arch that
                    opens in the retaining wall below the square
    the basin       down a flight of steps beside the weir: a settling pool, the lip where the
                    water leaves for the falls, a culvert out onto the grass beside them, and
                    the stair down to the Old Waterway (waterway.py)
The drain arch and the culvert each have an iron gate (gates.py).

GRID holds the map; prepare_spillway.py bakes the floor, the walls and six frames of moving
water. Spillway plays the same part as a room behind one of the town's doors (windehus_town.py),
so the party counts as in town the whole way, and no enemies come up this far. Until the sluices
below are open, the gallery and the basin run foul.
"""
from bisect import bisect_right
import tkinter as tk

TILE = 16
WIDTH, HEIGHT = 28, 46
FRAMES = 6
FRAME_SECONDS = .15
AHEAD = 64                            # how far out of view (px) the water is painted before it is needed
TAG = "spillway"
FLOOR, WATER, BRIDGE, STEPS, LEDGE, WEIR, DOORWAY, ROCK = ".~=SLCD#"
OPEN = FLOOR + WATER + BRIDGE + STEPS + LEDGE + WEIR + DOORWAY
WALKED = FLOOR + BRIDGE + STEPS
WET = WATER + BRIDGE + WEIR           # what the water runs through, or under

STONE = (14, 7)                       # Senbranka's pedestal
DRAIN = (23, 29)                      # the way out through the retaining wall
CULVERT = (8, 42)                     # the way out beside the falls
STAIR_DOWN = (22, 32)                 # in the basin's north wall
GALLERY_TOP = 20                      # the water is clean north of this row, whatever is wrong below
# Where those lead: the arch in the town's lower wall, and the one in the grassland cliff.
TOWN_ARCH = (24, 27)
CLIFF_ARCH = (8, 2)
CLIFF_DOORSTEP = (8, 3)
LIGHT_AT = (72, 612)                  # where prepare_gates.py's pictures of the culvert's light lie, px


def _layout():
    grid = [[ROCK] * WIDTH for _ in range(HEIGHT)]

    def fill(x0, y0, x1, y1, code):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                grid[y][x] = code

    # The chamber: a walk round a moat, and an island in it with three slabs across.
    for y, (x0, x1) in {3: (11, 17), 4: (9, 19), 5: (8, 20), 6: (8, 20), 7: (8, 20), 8: (8, 20),
                        9: (8, 20), 10: (9, 19), 11: (11, 17)}.items():
        fill(x0, y, x1, y, FLOOR)
    fill(12, 4, 16, 10, WATER)
    fill(11, 5, 17, 9, WATER)
    fill(12, 6, 16, 8, FLOOR)
    fill(13, 5, 15, 9, FLOOR)
    grid[7][11] = grid[7][17] = BRIDGE
    # The causeway.
    fill(12, 11, 16, 19, WATER)
    fill(14, 10, 14, 19, BRIDGE)
    # The gallery and its two bridges.
    fill(8, 20, 20, 30, FLOOR)
    fill(12, 20, 16, 20, BRIDGE)
    fill(13, 21, 15, 30, WATER)
    fill(13, 29, 15, 29, BRIDGE)
    # The drain arch's landing.
    fill(21, 25, 25, 28, FLOOR)
    grid[DRAIN[1]][DRAIN[0]] = DOORWAY
    # The weir, with steps down either side.
    fill(8, 31, 20, 32, LEDGE)
    fill(8, 31, 10, 32, STEPS)
    fill(18, 31, 20, 32, STEPS)
    fill(13, 31, 15, 32, WEIR)
    # The basin.
    fill(5, 33, 23, 41, FLOOR)
    fill(10, 33, 18, 39, WATER)
    fill(9, 34, 19, 38, WATER)
    fill(13, 39, 15, HEIGHT - 1, WATER)
    fill(13, 41, 15, 41, BRIDGE)
    grid[CULVERT[1]][CULVERT[0]] = DOORWAY
    return ["".join(row) for row in grid]


GRID = _layout()
# Pillars down the gallery and round the basin: they stand on one tile each.
PILLARS = ((9, 23), (19, 23), (9, 27), (19, 27), (7, 36), (21, 36), (7, 40), (21, 40))
# Lanterns hang on the wall two rows over these floor tiles. The chamber needs none.
LANTERNS = ((9, 20), (19, 20), (24, 25), (6, 33))
# Pipes in the wall that let the hill's own seep in, over a drain in the floor.
SPOUTS = ((11, 20), (17, 20))


def at(x, y):
    return GRID[y][x] if 0 <= x < WIDTH and 0 <= y < HEIGHT else ROCK


def floor():
    """Every tile the party can stand on. (The doorways are ways out, not places to stand.)"""
    return ({(x, y) for y in range(HEIGHT) for x in range(WIDTH) if at(x, y) in WALKED} - {STONE} - set(PILLARS))


def strips(rows=3):
    """Boxes of tiles round the moving water: (left, top, right, bottom)."""
    for top in range(0, HEIGHT, rows):
        bottom = min(top + rows, HEIGHT)
        columns = [x for y in range(top, bottom) for x in range(WIDTH) if at(x, y) in WET]
        columns += [x for x, y in SPOUTS if top <= y < bottom or top <= y - 2 < bottom or top <= y - 1 < bottom]
        if columns:
            yield min(columns), top, max(columns) + 1, bottom


class Underground:
    """One level under the town: a baked map with moving water, lanterns, and things standing in it.
    WindehusTown hands over to a level while its `inside` is true."""

    title = tag = ""

    def __init__(self, app, folder, scale, lanterns, *, size, floor, strips, lamps):
        """lanterns() gives the town's wall-lantern pictures, and the ms each one shows for."""
        self.app, self.folder, self.scale, self.lanterns = app, folder, scale, lanterns
        self.inside = False
        self.art = {}
        self.water = []                # [box, canvas item, its six pictures (None till painted) while it is near]
        self.flames = []               # [canvas item, phase ms, frame]
        self.places = []               # (canvas item, x, y) on the map, in px
        self.standing = []             # (foot y, canvas item), back to front
        self.frame = 0
        self.drawn = None              # the camera everything was last placed for
        (self.width, self.height), self.floor, self.boxes, self.lamps = size, floor, tuple(strips), lamps
        self.painted = self.height     # how many rows there are pictures of; a level can keep the view to fewer
        self.top = 0                   # its first row; one that goes on up past where its map was begun counts on below nothing

    def walkable(self, px, py):
        return (int(px // TILE), int(py // TILE)) in self.floor

    def picture(self, name):
        if name not in self.art:
            self.art[name] = tk.PhotoImage(master=self.app.root, file=str(self.folder / f"{name}.png"))
        return self.art[name]

    def scaled(self, name):
        key = name, self.scale
        if key not in self.art:
            self.art[key] = self.app.canvas.on_grid(self.picture(name).zoom(self.scale))
        return self.art[key]

    def water_layers(self, frame):
        """The pictures laid over the ground, in order, for this frame of the water."""
        return (f"water-{frame}",)

    # --- the picture -----------------------------------------------------------------------
    def _cut(self, x0, y0, x1, y1, frame=None):
        """Part of the baked map at screen scale, in tiles, with a frame of water laid on it. Whatever
        lies past the edge of the map stays dark: a shaking camera can look a few pixels beyond it."""
        s, root = self.scale, self.app.root
        photo = tk.PhotoImage(master=root, width=(x1-x0)*TILE*s, height=(y1-y0)*TILE*s)
        left, top = max(x0, 0) * TILE, max(y0, 0) * TILE
        right, bottom = min(x1, self.width) * TILE, min(y1, self.painted) * TILE
        if right > left and bottom > top:
            # Laid over each other at the art's own size, and only then enlarged: a ninth of the work.
            art = tk.PhotoImage(master=root, width=right - left, height=bottom - top)
            for name in ("ground", *(() if frame is None else self.water_layers(frame))):
                art.tk.call(art, "copy", self.picture(name), "-from", left, top, right, bottom,
                            "-compositingrule", "overlay")
            photo.tk.call(photo, "copy", art, "-to", (left - x0*TILE) * s, (top - y0*TILE) * s,
                          "-zoom", s, "-compositingrule", "set")
        if y0 < 0:
            self._cut_above(photo, x0, y0, x1, min(y1, 0))
        return self.app.canvas.on_grid(photo)

    def _cut_above(self, photo, x0, y0, x1, y1):
        """Lay what there is over the map's first row on this picture of these tiles, for a level that has anything there."""

    def chunk(self, key, tiles):
        x, y = key[0] * tiles, key[1] * tiles
        return self._cut(x, y, x + tiles, y + tiles)

    def _image(self, image, x, y, anchor="nw"):
        """An item at a place on the map, in px. render() puts it there."""
        item = self.app.canvas.create_image(0, 0, image=image, anchor=anchor, tags=self.tag)
        self.places.append((item, x, y))
        return item

    def _place(self):
        c = self.app.canvas
        self.drawn = None
        self.places = []
        self.water = [[box, self._image("", box[0] * TILE, box[1] * TILE), None] for box in self.boxes]
        images, _ = self.lanterns()
        self.flames = [[self._image(images[0], x * TILE - 8, y * TILE - 32), i * 330, 0]
                       for i, (x, y) in enumerate(self.lamps)]
        c.tag_lower(self.tag, self.app.player_item)
        self.standing = sorted(self._stand(), key=lambda thing: thing[0])
        for _, item in self.standing:       # each goes just under the party, so over the last
            c.tag_lower(item, self.app.player_item)

    def _stand(self):
        """(foot y, canvas item) for everything that stands on this level's floor."""
        return ()

    # --- coming and going ----------------------------------------------------------------------
    @property
    def spawn(self):
        """Where a party that has been beaten down here wakes up: where it came in."""
        return tuple((n + .5) * TILE for n in self.woke)

    def arrive(self, x, y, direction):
        """Put the party on this tile and set the level up round it."""
        a = self.app
        self.inside = True
        self.woke = x, y
        a.cave = self
        a.x, a.y = (x + .5) * TILE, (y + .5) * TILE
        a.direction = direction
        self._place()

    def leave(self):
        self.inside = False
        self.app.canvas.delete(self.tag)
        for strip in self.water:
            self._let_go(strip)
        self.water, self.flames, self.standing, self.places = [], [], [], []

    def refresh_water(self):
        """The water has changed: draw it again as it comes into view."""
        for strip in self.water:
            self.app.canvas.itemconfigure(strip[1], state="hidden", image="")
            self._let_go(strip)

    def _let_go(self, strip):
        for picture in strip[2] or ():
            if picture:
                self.app.canvas.forget_image(picture)
        strip[2] = None

    def _in_reach(self, box, reach=0):
        """Whether this box of tiles is in view, or within `reach` px of it."""
        (x0, y0, x1, y1), (cx, cy) = box, self.drawn
        return (x0*TILE < cx + 320 + reach and x1*TILE > cx - reach
                and y0*TILE < cy + 180 + reach and y1*TILE > cy - reach)

    def _paint_water(self, strip, frame):
        if strip[2] is None:
            strip[2] = [None] * FRAMES
        if strip[2][frame] is None:
            strip[2][frame] = self._cut(*strip[0], frame)
            self.app.canvas.prepare_image(strip[2][frame])
        return strip[2][frame]

    def _paint_ahead(self):
        """Paint one picture of the water, soonest needed first: six for every strip in view or just out of it.
        Doing them all as a strip comes into view would hold up whoever is walking."""
        for reach in (0, AHEAD):
            waiting = [strip for strip in self.water if (strip[2] is None or None in strip[2]) and self._in_reach(strip[0], reach)]
            for step in range(FRAMES):
                frame = (self.frame + step) % FRAMES
                for strip in waiting:
                    if strip[2] is None or strip[2][frame] is None:
                        self._paint_water(strip, frame)
                        return

    # --- every frame ---------------------------------------------------------------------------
    def render(self, camera):
        """Run after the field has placed the party and the stone."""
        a, c, s = self.app, self.app.canvas, self.scale
        cx, cy = camera
        if self.drawn != camera:
            self.drawn = camera
            for item, x, y in self.places:
                c.coords(item, (x - cx) * s, (y - cy) * s)
        for strip in self.water:
            box, item, pictures = strip
            if self._in_reach(box):
                if pictures is None or c.itemcget(item, "state") == "hidden":
                    c.itemconfigure(item, state="normal", image=self._paint_water(strip, self.frame))
            else:
                c.itemconfigure(item, state="hidden")
                # Keep what is just out of sight, and let go of what has been left well behind.
                if pictures and not self._in_reach(box, 160):
                    c.itemconfigure(item, image="")
                    self._let_go(strip)
        stand_among(c, a, self.standing)
        self._cover()
        c.tag_raise("hud")
        c.tag_raise("dialogue")
        c.tag_raise(a.interaction_hint)

    def _cover(self):
        """Put whatever hangs over everybody back on top."""

    def animate(self, now):
        c = self.app.canvas
        frame = int(now / FRAME_SECONDS) % FRAMES
        if frame != self.frame:
            self.frame = frame
            for _, item, pictures in self.water:
                # (One that isn't painted yet keeps the picture it has for a moment.)
                if pictures and pictures[frame] and c.itemcget(item, "state") != "hidden":
                    c.itemconfigure(item, image=pictures[frame])
        elif self.drawn is not None:
            self._paint_ahead()
        images, times = self.lanterns()
        for flame in self.flames:
            item, phase, shown = flame
            t, frame = (now * 1000 + phase) % sum(times), 0
            while t >= times[frame]:
                t -= times[frame]
                frame += 1
            if frame != shown:
                flame[2] = frame
                c.itemconfigure(item, image=images[frame])


class Spillway(Underground):
    title, tag = "The Spillway", TAG

    def __init__(self, app, assets, scale, lanterns, foul=lambda: False):
        """foul() says whether the water below the chamber has gone bad."""
        super().__init__(app, assets / "spillway", scale, lanterns, size=(WIDTH, HEIGHT), floor=floor(),
                         strips=strips(), lamps=LANTERNS)
        self.foul = foul
        self.gates = None              # gates.Gates, once the town has them
        self.culvert_item = None       # the shut gate over the culvert's light
        self.cliff_item = app.canvas.create_image(0, 0, anchor="nw", state="hidden", tags="spillway_culvert")

    def water_layers(self, frame):
        return (f"water-{frame}", f"murk-{frame}") if self.foul() else (f"water-{frame}",)

    def _stand(self):
        for x, y in (*PILLARS, STONE):
            yield (y + 1) * TILE, (self.app.stones["senbranka"].item if (x, y) == STONE else
                                   self._image(self.scaled("pillar"), x * TILE - 3, (y + 1) * TILE, "sw"))

    def _place(self):
        super()._place()
        x, y = STAIR_DOWN
        arch = self._image(self.scaled("arch-down"), x * TILE - 8, (y - 1) * TILE)
        self.app.canvas.tag_lower(arch, self.water[0][1])
        x, y = STONE
        self.shaft = self._image(self.scaled("shaft"), x * TILE + 8, y * TILE + 34, "s")
        self.culvert_item = None
        self.show_culvert(self.gates.picture("culvert_gate_open") if self.gates else None)

    def show_culvert(self, name):
        """The culvert's gate at this step of the way up (a picture's name), or None once it's out of the way."""
        c = self.app.canvas
        if self.culvert_item is None and name:
            self.culvert_item = self._image(self.scaled(name), *LIGHT_AT)
            c.tag_lower(self.culvert_item, self.water[0][1])
            self.drawn = None
        elif self.culvert_item is not None and name:
            c.itemconfigure(self.culvert_item, image=self.scaled(name))
        elif self.culvert_item is not None:
            c.delete(self.culvert_item)
            self.places = [place for place in self.places if place[0] != self.culvert_item]
            self.culvert_item = None

    def _cover(self):
        self.app.canvas.tag_raise(self.shaft)

    def enter(self, door):
        """Come in by one of its doors, onto the tile in front of it."""
        x, y = door
        self.arrive(x, y + 1 if door == STAIR_DOWN else y - 1, "down" if door == STAIR_DOWN else "up")

    def at_stone(self, tile):
        return self.inside and tile == STONE

    def exit_at(self, tile):
        return tile in (DRAIN, STAIR_DOWN) or tile == CULVERT and (self.gates is None or self.gates.is_open("culvert_gate_open"))

    def render_cliff(self, camera):
        """The culvert's mouth in the cliff, seen from the fields."""
        a, c, s = self.app, self.app.canvas, self.scale
        if not a.outdoors or a.in_town:
            c.itemconfigure(self.cliff_item, state="hidden")
            return
        x, y = CLIFF_ARCH
        c.coords(self.cliff_item, (x * TILE - camera[0]) * s, ((y - 1) * TILE - camera[1]) * s)
        shut = self.gates is not None and not self.gates.is_open("culvert_gate_open")
        c.itemconfigure(self.cliff_item, state="normal", image=self.scaled("gate-cliff" if shut else "arch-cliff"))


def stand_among(canvas, app, standing):
    """Slot each walker just below the first thing standing in front of it, back to front, so a
    follower beside the leader keeps the order the field code gave it."""
    if not standing:
        return
    feet = [foot for foot, _ in standing]
    walkers = [(y, item) for _, y, item in app.field_walkers]
    for y, item in sorted(walkers, key=lambda walker: walker[0]):
        index = bisect_right(feet, y + TILE / 2)
        if index < len(standing):
            canvas.tag_lower(item, standing[index][1])
        else:
            canvas.tag_raise(item, standing[-1][1])
