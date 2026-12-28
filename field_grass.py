"""The living grass (living_grass.py) where the game has it: the Sunrest fields, the Mill Road and the Drovers' Road.

One picture of everything in view lies under the people and the things that stand about: the ground, the water in it, and
the grass and the trees, with the clouds going over all of it. So where this is, the game builds none of its own ground pictures and the
river draws none of its strips. It is painted from the same art as they are, so what the fields look like is still settled by
prepare_meadow.py, prepare_river.py and field_look.py, and the roads by prepare_mill_road.py and prepare_drovers.py.

It draws through Windows (sheet_image.py). Anywhere else, or without pygame, the game keeps the breeze it had (grass_wind.py).
"""

from functools import lru_cache
from io import BytesIO
from math import sin
from pathlib import Path
import time
import tkinter as tk

import drovers_map as drovers
from field_look import LAYERS
from grass_wind import MeadowWind
from grassland import GrasslandInstance, ROAD, TOWN_ROAD
import mill_road_map as mill
import river
from woods import WOODS

try:
    import pygame
    from living_grass import Adrift, Clouds, Layer, Meadow, Moor, Noise, Tufts, Wind
    from living_trees import Grove, Pines, gloom
    from sheet_image import available
except ImportError:                                     # pygame is only there for the sound, and can be missing
    pygame = None

    def available():
        return False

ASSETS = Path(__file__).resolve().parent / "assets"
TILE = 16
FOOT = 7                                                # from the middle of somebody's picture to the soles of their feet
SHORT, LONG = 2.6, 6.2                                  # how high grass stands, in dots. A person is 16
FAR = 24                                                # further than this between two frames, and they haven't walked it


def meadow_wind(app, scale, view):
    """Whichever grass this computer can draw."""
    return FieldGrass(app, scale, view) if pygame and available() else Breeze(app, scale, view)


class Breeze(MeadowWind):
    """The grass as it was: a tuft here and there that stirs, over ground pictures the game builds itself."""
    living = False

    def covers(self):
        return False

    def wade(self):
        pass

    def close(self):
        pass


# --- the countries -----------------------------------------------------------------------------------------------------------
def lie_of_the_land(marks, taken=None, long=LONG):
    """How high the grass stands at any dot: knee high where a tile's mark is True, short where it's False, and thinning out
    over a tile between the two. None grows on a tile with no mark, or where something else is painted (taken, a mask)."""
    drift, fray = Noise(83, 79, 11), Noise(71, 73, 12)

    def height(x, y):
        if (x // TILE, y // TILE) not in marks:
            return 0
        if taken and x < taken.get_size()[0] and y < taken.get_size()[1] and taken.get_at((x, y)):
            return 0
        u = (x + (fray(x / 9, y / 9) - .5) * 15) / TILE - .5
        v = (y + (fray(x / 9 + 30, y / 9) - .5) * 13) / TILE - .5
        i, j = int(u // 1), int(v // 1)
        u, v = u - i, v - j
        a, b, c, d = (marks.get((i + p, j + q), False) for q in (0, 1) for p in (0, 1))
        part = (a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v
        return SHORT + (long - SHORT) * min(1, max(0, (part - .2) / .55)) + (drift(x / 34, y / 30) - .5) * 1.6
    return height


def _load(path):
    return pygame.image.load(str(path))


def _solid(picture):
    solid = pygame.Surface(picture.get_size(), 0, 32)
    solid.blit(picture, (0, 0))
    return solid


def _covered(size, *pictures):
    """Where any of these has something painted."""
    taken = pygame.mask.Mask(size)
    for picture, at in pictures:
        taken.draw(pygame.mask.from_surface(picture, 24), at)
    return taken


def _meadow(waves, height, seconds, kind=None):
    meadow = (kind or Meadow)(waves[0], height, _wind(), water=waves, wave_seconds=seconds, tufts=_tufts())
    meadow.sky = _sky()
    return meadow


@lru_cache(None)
def _wind():
    return Wind()


@lru_cache(None)
def _tufts():
    return Tufts()


@lru_cache(None)
def _sky():
    return Clouds()


@lru_cache(None)
def fields(still=False):
    """The Sunrest fields: their meadow, the river, and what field_look.py dresses them in, in the order the game lays them.
    Its pines are living trees (living_trees.py). still: as they were painted instead, never moving."""
    meadow = _load(ASSETS / "grassland" / "fields.png")
    looks = [_load(path if still or name != "woods" else path.with_name("floor.png")) for name, path, _ in LAYERS]
    strips = [pygame.Rect(left * TILE, top * TILE, (right - left) * TILE, (bottom - top) * TILE)
              for left, top, right, bottom in river.strips()]
    art = {}

    def picture(name):
        if name not in art:
            art[name] = _load(ASSETS / "river" / f"{name}.png")
        return art[name]

    waves, wet = [], []
    for frame in range(river.FRAMES):
        ground, water = _solid(meadow), pygame.Surface(meadow.get_size(), pygame.SRCALPHA, 32)
        for x, y in sorted(river.RIVER):
            mask = river.water_mask(x, y)
            if mask:
                water.blit(picture(f"water-{frame}"), (x * TILE, y * TILE), (mask * TILE, (y % 4 * 4 + x % 4) * TILE, TILE, TILE))
        ground.blit(water, (0, 0))
        for look in looks:
            ground.blit(look, (0, 0))
        standing = pygame.Surface(meadow.get_size(), pygame.SRCALPHA, 32)
        for name, x, y in river.PIECES:                 # they show only where the river has a strip to draw them in
            piece = picture(f"{name}{frame}" if name.endswith("-") else name)
            for strip in strips:
                seen = strip.clip(pygame.Rect((x, y), piece.get_size()))
                standing.blit(piece, seen, seen.move(-x, -y))
        ground.blit(standing, (0, 0))
        waves.append(ground)
        wet = wet or [(water, (0, 0)), (standing, (0, 0))]
    taken = _covered(meadow.get_size(), *wet, *((look, (0, 0)) for look in looks))
    country = _meadow(waves, lie_of_the_land(field_marks(taken), taken, 5.8), river.FRAME_SECONDS)
    if not still:
        country.grove = _grove(ASSETS / "woods", meadow.get_size(), WOODS)
    return country


def _grove(folder, size, wood):
    """The living trees of a country this big, whose painter keeps its pictures in this folder. wood: the tiles they stand on."""
    return Grove(_trees(folder / "pines.txt"), _wind(), _pines(), gloom(size, wood))


def _trees(path):
    """Where a wood's trees stand, as whoever painted it wrote it down."""
    rows = (line.split() for line in path.read_text(encoding="utf8").splitlines())
    return [(int(foot), int(left), int(tiers), hue, int(seed)) for foot, left, tiers, hue, seed in rows]


@lru_cache(None)
def _pines():
    return Pines()


def field_marks(taken):
    """Nobody has marked where the fields' grass is long. It is in drifts, out in the open, and short round the shelter, along
    the roads and against anything that stands there."""
    wide, high = GrasslandInstance.width, GrasslandInstance.height
    swell = Noise(29, 31, 21)
    middle = lambda x, y: (x * TILE + 8, y * TILE + 8)
    open_ = {(x, y) for x in range(wide) for y in range(high)
             if (x, y) not in ROAD | TOWN_ROAD and not taken.get_at(middle(x, y)) and not GrasslandInstance.sheltered((x, y))}
    inland = {(x, y) for x, y in open_ if all((x + dx, y + dy) in open_ for dx in (-1, 0, 1) for dy in (-1, 0, 1))}
    return {(x, y): (x, y) in inland and swell(x / 5.5, y / 4) > .52 for x in range(wide) for y in range(high)}


@lru_cache(None)
def _glow(name):
    return _load(ASSETS / "mill-road" / f"{name}.png")


def _baked(folder, name="ground"):
    """A road's ground with each way its stream looks, how long it looks so, and where the stream is."""
    from spillway import FRAME_SECONDS, FRAMES
    ground, waves = _solid(_load(folder / f"{name}.png")), []
    for frame in range(FRAMES):
        water = _load(folder / f"water-{frame}.png")
        waves.append(ground.copy())
        waves[-1].blit(water, (0, 0))
        if not frame:
            taken = _covered(ground.get_size(), (water, (0, 0)))
    return waves, FRAME_SECONDS, taken


@lru_cache(None)
def road(still=False):
    """The Mill Road, whose map says where the grass is long. Its pines are living too. still: as they were painted instead."""
    waves, seconds, taken = _baked(ASSETS / "mill-road", "ground" if still else "floor")
    marks = {(x, y): mark == '"' for y, row in enumerate(mill.MAP) for x, mark in enumerate(row) if mark in '."'}
    country = _meadow(waves, lie_of_the_land(marks, taken), seconds)
    if not still:
        country.grove = _grove(ASSETS / "mill-road", waves[0].get_size(), mill.marks("T"))
    return country


@lru_cache(None)
def moor():
    """The Drovers' Road: the moor along the gorge, and the tops."""
    waves, seconds, taken = _baked(ASSETS / "drovers")
    boulder = pygame.Surface((TILE, TILE), pygame.SRCALPHA, 32)
    pygame.draw.ellipse(boulder, "white", (0, 2, 16, 13))
    taken.draw(_covered(taken.get_size(), *((boulder, (x * TILE, y * TILE)) for x, y in drovers.marks("o"))), (0, 0))
    return _meadow(waves, lie_of_the_land(moor_marks(), taken, 6.0), seconds, Moor)


def moor_marks():
    """The moor goes on under the boulders and round the foot of whatever the Order put up, and it's short there, by the
    fires and along the road. Out in the open it stands in drifts, as it does in the fields."""
    grown = {(x, y): mark for y, row in enumerate(drovers.MAP) for x, mark in enumerate(row) if mark in ".oSuMmCsk"}
    swell = Noise(29, 31, 25)
    fires = drovers.marks("f") | drovers.marks("F")
    open_ = lambda x, y: all(grown.get((x + dx, y + dy), "") == "." for dx in (-1, 0, 1) for dy in (-1, 0, 1))
    camped = lambda x, y: any(abs(x - fx) < 4 and abs(y - fy) < 4 for fx, fy in fires)
    return {(x, y): open_(x, y) and not camped(x, y) and swell(x / 4.5, y / 3.5) > .4 for x, y in grown}


# Tk is slow to draw a picture that can be seen through, and the bigger it is the slower; over a country that is painted
# afresh every frame, it has all of them to draw every time. So the light on the Drovers' Road is painted on the country
# itself wherever there is only country behind it, and what is solid is drawn without it.
LAMP_ON_TOWER = 8, 6                                    # how far into a lantern's picture its tower's begins
CELL = 8


@lru_cache(None)
def moor_art(name):
    """A picture of the Drovers' Road, or part of one:
    "beam-up 8,16"          the eight dots by eight of it that begin there
    "tower-last solid"      what can't be seen through, and "tower-last soft", what can
    "lantern-0 last solid"  a lamp's light where it falls on that tower, and "lantern-0 last soft", on the country behind"""
    name, *part = name.split()
    whole = _load(ASSETS / "drovers" / f"{name}.png")
    if not part:
        return whole
    if "," in part[0]:
        return whole.subsurface(pygame.Rect(*map(int, part[0].split(",")), CELL, CELL).clip(whole.get_rect()))
    piece, solid = pygame.Surface(whole.get_size(), pygame.SRCALPHA, 32), part[-1] == "solid"
    tower = moor_art(f"tower-{part[0]}") if len(part) > 1 else None
    dx, dy = LAMP_ON_TOWER
    for y in range(whole.get_height()):
        for x in range(whole.get_width()):
            colour, behind = whole.get_at((x, y)), None
            if tower and tower.get_rect().collidepoint(x - dx, y - dy):
                behind = tower.get_at((x - dx, y - dy))
            if behind and behind[3] == 255 and colour[3]:
                colour = tuple(round(b + (c - b) * colour[3] / 255) for b, c in zip(behind[:3], colour)) + (255,)
            if colour[3] and (colour[3] == 255) == solid:
                piece.set_at((x, y), colour)
    return piece


@lru_cache(None)
def moor_cells(name):
    """A big picture's parts, eight dots square, that have anything in them: ("beam-up 8,16", 8, 16) and so on."""
    whole = moor_art(name)
    return tuple((f"{name} {x},{y}", x, y) for y in range(0, whole.get_height(), CELL) for x in range(0, whole.get_width(), CELL)
                 if moor_art(f"{name} {x},{y}").get_bounding_rect().width)


def png(name):
    out = BytesIO()
    pygame.image.save(moor_art(name), out, "piece.png")
    return out.getvalue()


COUNTRIES = {"fields": lambda: fields(), "road": lambda: road(), "moor": lambda: moor()}
ON_THE_TOPS = .4                                        # how much harder it blows up there than down by the bridge


# --- in the game ----------------------------------------------------------------------------------------------------------------
class FieldGrass:
    """What the game asks of its grass. In one frame: render, once the party has been placed and before anything is stacked;
    wade, when everybody is in order; and animate, which does both by itself if nobody has moved."""

    living = True

    def __init__(self, app, scale, view):
        self.app = app
        self.layer = Layer(app.canvas, None, scale, view)
        self.adrift = Adrift(self.layer)
        app.canvas.itemconfigure(self.layer.tag, state="hidden")
        self.area = self.camera = None
        self.feet = {}                                  # who: x, y, when, how fast across and down
        self.people = []                                # (item, x, y) whoever stands on the ground here, back to front
        self.fresh = False                              # painted since the last animate

    def where(self):
        a = self.app
        if a.in_town:
            return "road" if a.windehus.road.inside else "moor" if a.windehus.drovers.inside else None
        return "fields" if a.outdoors else None

    def covers(self):
        """Whether the ground in view is ours to paint."""
        return self.where() is not None

    def close(self):
        self.layer.close()

    # --- a frame --------------------------------------------------------------------------------------------------------------
    def render(self, camera):
        c, layer, area = self.app.canvas, self.layer, self.where()
        if area != self.area:
            self.area = area
            self.feet.clear()
            self.people = []
            self.adrift.clear()
            c.itemconfigure(layer.tag, state="normal" if area else "hidden")
            c.itemconfigure(layer.tag + "_front", state="hidden")
            if area:
                layer.turn(COUNTRIES[area]())
        if not area:
            return
        self.camera = camera
        self._blow(time.monotonic())
        c.tag_lower(layer.tag)

    def _lights(self):
        """What shines on the ground of the roads: (picture, left, top)."""
        if self.area == "road":
            for name, x, y in self.app.windehus.road.glow.values():
                picture = _glow(name)
                yield picture, round(x - picture.get_width() / 2), round(y - picture.get_height() / 2)
        elif self.area == "moor":
            for name, left, top in self.app.windehus.drovers.on_the_ground(self.camera):
                yield moor_art(name), left, top

    def _blow(self, now):
        # It freshens and drops again over a minute or so, in steps too small to see.
        blows = .22 * sin(now / 11) + .16 * sin(now / 4.7)
        if self.area == "moor":
            blows += ON_THE_TOPS * max(0.0, min(1.0, (drovers.TOPS + 4 - self.camera[1] / TILE - 5.5) / 6))
        self.layer.meadow.wind.strength = 1 + round(blows * 20) / 20
        self.layer.lights = tuple(self._lights())
        self.layer.meadow.walkers = [(x, y, *self.feet[item][3:]) for item, x, y in self.people]
        self.layer.update(self.camera, now, time.perf_counter)

    def wade(self):
        """Everybody has been drawn, and is in order: put the grass before their legs."""
        if not self.area:
            return
        c, now = self.app.canvas, time.monotonic()
        self._meet(now)
        self.layer.wade(self.people)
        self.adrift.update(now, self.camera)
        c.tag_lower(self.layer.tag + "_adrift", "hud")
        self.fresh = True

    def animate(self, now):
        if not self.area or self.app.game_menu.active:
            return
        if self.fresh:                                  # somebody moved, so it has all just been done
            self.fresh = False
            return
        self._blow(now)
        self._meet(now)
        self.layer.wade(self.people, stack=False)
        self.adrift.update(now, self.camera)

    def _meet(self, now):
        """Who is out there, where their feet are, and how fast they are going."""
        a, c = self.app, self.app.canvas
        level = {"road": a.windehus.road, "moor": a.windehus.drovers}.get(self.area)
        flying = {mover.item for mover in level.movers if mover.lift} if level else ()
        feet, people = {}, []
        (left, top), (wide, high) = self.camera, self.layer.view
        for x, y, item in (*a.field_walkers, *self._standing()):
            if (item in feet or item in flying or not (-24 < x - left < wide + 24 and -24 < y - top < high + 24)
                    or c.itemcget(item, "state") == "hidden"):
                continue
            y += FOOT
            across = down = 0.0
            was = self.feet.get(item)
            if was:
                since, dx, dy = now - was[2], x - was[0], y - was[1]
                if since < .004:                        # drawn twice in one frame
                    across, down = was[3:]
                    now_or_then = was[2]
                elif max(abs(dx), abs(dy)) < FAR and since < .25:
                    across, down = (max(-240.0, min(240.0, d / since)) for d in (dx, dy))
                    now_or_then = now
                    self._tread(was, x, y, across)
                else:
                    now_or_then = now
            else:
                now_or_then = now
            feet[item] = x, y, now_or_then, across, down
            people.append((item, x, y))
        self.feet = feet
        self.people = sorted(people, key=lambda p: p[2])

    def _standing(self):
        """People who live here, and stand on the ground they are said to."""
        a, c = self.app, self.app.canvas
        dot = self.layer.dot
        for item, (tx, ty), _ in (*a.dialogue_actors.values(), a.grass_temur_actor):
            if item == a.player_item or c.itemcget(item, "state") == "hidden":
                continue
            at = tk.Canvas.coords(c, item)
            if at:
                x, y = at[0] / dot + self.camera[0], at[1] / dot + self.camera[1]
                if abs(x - (tx + .5) * TILE) < 3 and abs(y - (ty + .5) * TILE) < 3:
                    yield x, y, item

    def _tread(self, was, x, y, across):
        """Bits of long grass fly up as somebody goes from one tile to the next through it."""
        if (int(was[0] // TILE), int(was[1] // TILE)) != (int(x // TILE), int(y // TILE)):
            height = self.layer.meadow.height(max(0, int(x)), max(0, int(y)))
            if height >= self.layer.meadow.tall_from:
                self.adrift.kick(x, y, across)
