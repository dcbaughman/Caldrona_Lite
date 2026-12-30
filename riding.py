"""Riding: everybody in the party gets up on a bird, out of doors.

The riders are put together here from their walking sheets, in whatever class they are dressed for, and the birds
under them from prepare_mounts.py. Birds are drawn at the farm's three screen pixels to a dot and people at their
two, the same as Emeric on Claret, so nobody grows by getting into a saddle.

    whose         a coat of theirs goes to whoever they gave it to at Nessa's counter. Anybody without one is on a
                  cream one of hers (roost.coat_of)
    where         the fields and the old city, the towpath, the Drovers' Road. Not in Windehus, not under a roof or
                  the ground, and not past the Hushwood's stones. Whoever rides up to one of those gets down there, and
                  comes back out on foot: the birds have gone home, and come again to the whistle (update)
    in line       two tiles from one bird to the next (party_walk.PartyTrail). Where there is no room for that they
                  come through one after another
    how fast      a moment to get going, then close to twice a walk
    monsters      a ride meets half as many as a walk over the same ground (counts)
    the whistle   the birds come running, each to her own rider, while the party makes room for them. Getting down,
                  the leader's bird stands by and the rest take themselves home
    talking       from the saddle. They only get down for a scene that has them walk about (step_down)

The birds themselves, the license and the posts are in roost.py. Nothing here changes what a step does.
"""
from collections import deque
import time
import tkinter as tk

from classes import current_job
import foot_tracks
from field_actors import SPRITE_SCALE as PERSON, STEP_SECONDS
from party_walk import DIRECTIONS
import roost
from stage import Walker, route

TILE = 16
BIRD = 3                                # screen pixels to one of her dots
HEADROOM = 21                           # over her 32x32, for the rider's head
SIZE = 32 * BIRD
WIDE, HIGH = SIZE, 2 * (HEADROOM + SIZE - 24)      # placed by its middle, with her feet at the bottom of the tile
PACES = (.11, .09, .075)                # seconds a tile: the first from a standstill, the second, and from then on
BEAT = .085                             # one of the four drawings of her run
IDLE_MS = (650, 250, 150)
GAP = 2                                 # tiles from one bird to the next in the line
CALL_FROM, CALL_SPEED = 13, 15.0        # how many tiles off they come running from, and how many a second
FILE = 1.8                              # and how many behind the one before each of them comes
HOME_SPEED = 11.0                       # going off again
MAKING_ROOM = .09                       # seconds a tile for the party, spreading out for them or closing up again
HIPS = 16                               # a field sheet's rows from the hair down to there
INK = "#1e1422"
# Where the rider's hips come to on her, in her dots.
SEAT = {"left": (20, 12), "right": (11, 12), "up": (15.5, 14), "down": (15.5, 9.67)}
# A leg down her side, facing left, in a person's dots from the seat: (y, from x, to x), thigh and then boot.
NECK, NOD = 14, 5                      # her picture's rows from the horns down to there, and how far she drops them, facing us
KNEE = ((7, 9), (7, 10), (8, 11), (9, 11), (9, 11), (9, 11), (9, 11), (9, 11), (9, 11), (9, 10))
THIGH = ((0, -2, 2), (1, -4, 2), (2, -5, 0), (3, -5, -2), (4, -5, -3))
BOOT = ((5, -5, -3), (6, -5, -3), (7, -7, -3))


def shade(colour):
    return colour[0] * .3 + colour[1] * .59 + colour[2] * .11


def leg_inks(frame):
    """(thigh dark, light, boot dark, light): the colour somebody mostly wears there, off their own sheet, standing
    side on, and a step either way of it."""
    def inks(top, bottom, fallback):
        seen = {}
        for y in range(top, bottom):
            for x in range(16):
                if not frame.transparency_get(x * PERSON, y * PERSON):
                    colour = frame.get(x * PERSON, y * PERSON)
                    if 34 < shade(colour) < 190:
                        seen[colour] = seen.get(colour, 0) + 1
        worn = max(sorted(seen), key=seen.get) if seen else fallback
        return tuple(round(v * .68) for v in worn), tuple(min(255, round(v * 1.18 + 8)) for v in worn)
    return *inks(16, 21, (66, 78, 128)), *inks(22, 24, (120, 70, 44))


def compose(root, bird, person, way, rise):
    """One picture of somebody in the saddle. bird: her 32x32 picture. person: their standing pictures by facing,
    as the field shows them. rise: how far up her step has carried them, in her dots."""
    out = tk.PhotoImage(master=root, width=WIDE, height=HIGH)
    seat_x, seat_y = SEAT[way]
    left = round(seat_x * BIRD)
    top = HEADROOM + round((seat_y - rise) * BIRD)
    dark, light, boot_dark, boot_light = ("#%02x%02x%02x" % tuple(ink) for ink in leg_inks(person["left"][0]))

    def dots(y, x0, x1, ink):
        """A run of the rider's dots, from the seat."""
        out.put(ink, to=(left + x0 * PERSON, top + y * PERSON, left + (x1 + 1) * PERSON, top + (y + 1) * PERSON))

    def her():
        out.tk.call(out, "copy", bird, "-to", 0, HEADROOM, "-zoom", BIRD)

    def them(rows=HIPS):
        out.tk.call(out, "copy", person[way][0], "-from", 0, 0, 16 * PERSON, rows * PERSON,
                    "-to", left - 8 * PERSON, top - HIPS * PERSON)

    if way == "down":                                        # she puts her head down to run, and there they are over it
        out.tk.call(out, "copy", bird, "-from", 0, NECK, 32, 32, "-to", 0, HEADROOM + NECK * BIRD, "-zoom", BIRD)
        them(HIPS + 6)
        out.tk.call(out, "copy", bird, "-from", 0, 0, 32, NECK, "-to", 0, HEADROOM + NOD * BIRD, "-zoom", BIRD)
        for side in (-1, 1):                                 # a knee either side of her, and a boot under it
            for y, (x0, x1) in enumerate(KNEE):
                a, b = sorted((x0 * side, x1 * side))
                dots(y + 8, a - 1 - (side < 0), b + 1 - (side < 0), INK)
            for y, (x0, x1) in enumerate(KNEE[1:-1], 1):
                for x in range(x0, x1 + 1):
                    ink = (boot_light if y == 6 else boot_dark) if y > 5 else light if x < x1 else dark
                    dots(y + 8, x * side - (side < 0), x * side - (side < 0), ink)
        return out
    her()
    if way == "up":
        for side in (-1, 1):
            for y in range(-2, 6):
                reach = 7 + min(2, max(0, y + 2))
                x0, x1 = sorted((side * 5, side * reach))
                dots(y, x0 - 1 - (side < 0), x1 + 1 - (side < 0), INK)
            for y in range(-1, 3):
                reach = 7 + min(1, y + 1)
                x0, x1 = sorted((side * 5, side * reach))
                dots(y, x0 - (side < 0), x1 - (side < 0), light if y < 2 else dark)
            for y in (3, 4):
                x0, x1 = sorted((side * 7, side * 8))
                dots(y, x0 - (side < 0), x1 - (side < 0), boot_light if y == 3 else boot_dark)
        them()
        return out
    ahead = 1 if way == "left" else -1                       # the leg is drawn for facing left

    def run(y, x0, x1, ink):
        a, b = sorted((x0 * ahead, x1 * ahead))
        dots(y, a - (ahead < 0), b - (ahead < 0), ink)

    for y, x0, x1 in (*THIGH, *BOOT):
        run(y, x0 - 1, x1 + 1, INK)
    run(8, BOOT[-1][1], BOOT[-1][2], INK)
    for y, x0, x1 in THIGH:
        run(y, x0, x1, light)
        run(y, x1, x1, dark)
    for y, x0, x1 in BOOT:
        run(y, x0, x1, boot_dark)
        run(y, x0, x0 + 1, boot_light)
    for i in range(9):                                       # the reins, from their hand to her bit
        run(-3 - (i > 5), -5 - i, -4 - i, "#5a3420")
    them()
    return out


class Loose:
    """One of the birds with nobody on her: running to somebody, standing by, or off home."""

    def __init__(self, who, coat, path, way, began, speed, stays=True):
        self.who, self.coat, self.path, self.began, self.speed, self.stays = who, coat, path, began, speed, stays
        self.walk = Walker(path, way, 0)
        self.kicked = 0.0                   # when she last threw up some dust

    def gone(self, now):
        return max(0.0, now - self.began) * self.speed

    def there(self, now):
        return self.gone(now) >= len(self.path) - 1

    def at(self, now):
        """(x, y in map px, facing)"""
        return self.walk.at(self.gone(now))[:3]

    def tile(self, now):
        return self.path[round(min(len(self.path) - 1, self.gone(now)))]


class Change:
    """The party getting up, or closing up again once they are down: who walks where, and where that leaves the line."""

    def __init__(self, up, now, walks, line):
        self.up, self.began, self.walks, self.line = up, now, walks, line
        self.seated = set()                 # who has got up so far

    def steps(self, now):
        return (now - self.began) / MAKING_ROOM

    def in_place(self, k, now):
        return self.steps(now) >= len(self.walks[k].path) - 1


class Riding:
    def __init__(self, app, assets):
        self.app, self.folder = app, assets / "mounts"
        self.whistle, self.chirp = assets / "audio" / "roost-whistle.wav", assets / "audio" / "roost-chirp.wav"
        self.art, self.birds = {}, {}
        self.up = False                 # whether they are riding this moment
        self.run = 0                    # how many tiles they have gone without stopping
        self.odd = False                # every other tile of a ride is one nothing notices
        self.loose = []                 # the birds in sight with nobody on them
        self.items = []                 # and what they are drawn with
        self.dust = []                  # world px, time, material, variation, direction
        self.contacts = foot_tracks.Contacts()
        self.print_number = 0
        self.kicked = None              # the last step that threw some up
        self.shown = None
        self.coming = None              # a Change, while they get up or down

    # --- what they look like ---------------------------------------------------------------------------------------
    def coat(self, person):
        return roost.coat_of(self.app, person["name"])

    def bird(self, coat, name):
        """Her own picture, 32x32: "<way>-<0..2>" standing, "run-<way>-<0..3>"."""
        key = coat, name
        if key not in self.birds:
            self.birds[key] = tk.PhotoImage(master=self.app.root, file=str(self.folder / coat / f"{name}.png"))
        return self.birds[key]

    def alone(self, coat, name):
        """Her with nobody on her back, at the size of the screen, and placed as a person is: by its middle."""
        key = "alone", coat, name
        if key not in self.art:
            out = tk.PhotoImage(master=self.app.root, width=SIZE, height=2 * (SIZE - 24))
            out.tk.call(out, "copy", self.bird(coat, name), "-to", 0, 0, "-zoom", BIRD)
            self.art[key] = out
        return self.art[key]

    def ridden(self, person, way, name, rise=0):
        coat = self.coat(person)
        key = coat, person["name"], current_job(person), name
        if key not in self.art:
            a = self.app
            costume = a._field_costume(person) or a.player_frames
            self.art[key] = compose(a.root, self.bird(coat, name), costume, way, rise)
        return self.art[key]

    def picture(self, person, way, now, place=0, moving=False):
        """Somebody in the saddle, as they are this moment. No two in the line are in step."""
        if moving:
            beat = (int(now / BEAT) + place) % 4
            return self.ridden(person, way, f"run-{way}-{beat}", beat % 2)
        return self.ridden(person, way, f"{way}-{frame_at(now + place * .31)}")

    # --- when ----------------------------------------------------------------------------------------------------------
    def owned(self):
        story = roost.state(self.app)
        return bool(story["stage"] == "licensed" and story["birds"])

    def riding(self):
        return self.owned() and roost.state(self.app)["mounted"]

    def mounted(self):
        """Whether they are to be drawn in the saddle."""
        return self.up and self.riding() and roost.rideable(self.app)

    def gap(self):
        return GAP if self.mounted() else 1

    def want(self):
        """Whether they belong in the saddle right now. Up, they stay up; down, they wait till whatever it is is over."""
        a = self.app
        if self.coming or not self.riding() or not roost.rideable(a):
            return False
        return self.up or a.screen == "game" and not a.dialogue.active and not a.stage.extras and a.stage.camera is None

    def toggle(self):
        """The whistle: call them, or get down."""
        a = self.app
        if not self.owned() or a.screen != "game" or a.dialogue.active or a.game_menu.active or self.coming:
            return False
        if a._after_this_step(self.toggle):
            return True
        story = roost.state(a)
        if story["mounted"] and roost.rideable(a):
            story["mounted"] = False
            self._get_down()
            return True
        a._play_sfx(self.whistle, volume=.5)
        if not roost.rideable(a):
            a.windehus._say(("", roost.wont_come(a)))
            return True
        story["mounted"] = True
        self._call()
        return True

    # --- the whistle -----------------------------------------------------------------------------------------------------
    def _line(self):
        """[(person, tile)] as they stand, leader first."""
        a = self.app
        party = a._field_party()
        if len(a.party_trail.positions) != len(party):
            a._place_player(a.world_camera)
        return [(person, (int(x // TILE), int(y // TILE))) for person, (x, y, _) in zip(party, a.party_trail.positions)]

    def _walks(self, line, goal):
        """A Walker for everybody, from where they stand to their place in the line to be."""
        a = self.app
        out = []
        for (_, tile), (x, y, way) in zip(line, a.party_trail.spots(*goal)):
            there = int(x // TILE), int(y // TILE)
            out.append(Walker(route(tile, there, a.stage._walkable) or [there], way, 0))
        return out

    def _hold(self):
        a = self.app
        a.keys.clear()
        a.held_direction = None
        a.canvas.itemconfigure(a.interaction_hint, state="hidden")
        a.screen = "level_scene"

    def _call(self):
        """They come running, from wherever they were left or from out of sight, round whatever is in the way, each to
        her own rider. Whoever has furthest to go is first, so they come up the line and not through each other."""
        a, now = self.app, time.monotonic()
        line = self._line()
        goal = a.party_trail.drawn_out(GAP, a._follower_floor)
        walks = self._walks(line, goal)
        here = {bird.who: (bird.tile(now), bird.coat) for bird in self.loose}
        far = self._way_in(line[0][1])[0]
        paths = []
        for (person, _), walk in zip(line, walks):
            start, coat = here.get(person["name"], (far, None))
            if coat != self.coat(person):
                start = far
            paths.append((start == far, route(start, walk.path[-1], a.stage._walkable) or [walk.path[-1]]))
        self.loose = []
        if max(len(path) for _, path in paths) < 3:
            self.update(now)
            return
        behind = 0
        for k in sorted(range(len(line)), key=lambda k: -len(paths[k][1])):
            afar, path = paths[k]
            self.loose.append(Loose(line[k][0]["name"], self.coat(line[k][0]), path, walks[k].facing,
                                    now + (behind * FILE / CALL_SPEED if afar else 0), CALL_SPEED))
            behind += afar
        self._hold()
        self.coming = Change(True, now, walks, goal)

    def _way_in(self, here):
        """A path to the party from CALL_FROM tiles away, or as far as there is, over ground they can cross."""
        a = self.app
        before, line, far = {here: None}, deque([(here, 0)]), here
        while line:
            tile, steps = line.popleft()
            far = tile
            if steps >= CALL_FROM:
                break
            for dx, dy in DIRECTIONS.values():
                ahead = tile[0] + dx, tile[1] + dy
                if ahead not in before and a.stage._walkable(ahead):
                    before[ahead] = tile
                    line.append((ahead, steps + 1))
        path = [far]
        while before[path[-1]] is not None:
            path.append(before[path[-1]])
        return path

    def hurry_scene(self):
        if self.coming:
            self.coming.began = float("-inf")
            for bird in self.loose:
                if self.coming.up:
                    bird.began = float("-inf")

    def update_scene(self, now):
        change = self.coming
        if not change:
            return
        a = self.app
        everybody = all(change.in_place(k, now) for k in range(len(change.walks)))
        if change.up:
            for bird in list(self.loose):
                k = next((k for k, person in enumerate(a._field_party()) if person["name"] == bird.who), None)
                if k is None or bird.there(now) and change.in_place(k, now):
                    self.loose.remove(bird)
                    if k is not None:
                        x, y = change.walks[k].path[-1]
                        self._land((x + .5) * TILE, (y + .5) * TILE, now)
                        a._play_sfx(self.chirp, volume=.22 if change.seated else .45)
                        change.seated.add(k)
            everybody = everybody and not self.loose
        if everybody:
            self.coming = None
            a.party_trail.place(*change.line)
            a.screen = "game"
            a.next_step_at = now
            self.up, self.run = change.up, 0
            a.drawn_player_frame = None
        a._update_world()

    # --- step by step ------------------------------------------------------------------------------------------------------
    def seconds(self, following):
        """How long the step they are setting off on takes. following: whether it goes on from the last one."""
        if not self.up:
            return STEP_SECONDS
        self.run = self.run + 1 if following else 0
        return PACES[min(self.run, len(PACES) - 1)]

    def counts(self):
        """Whether anything lying in wait takes notice of this tile. Half of a ride's tiles, so half as many fights
        over the same ground as walking it."""
        if not self.up:
            return True
        self.odd = not self.odd
        return self.odd

    def arrived(self):
        """Somewhere else altogether: nobody's tracks lead there."""
        self.dust.clear()
        self.kicked = None
        self.app.canvas.delete("ride_dust")
        self.loose, self.coming = [], None
        self.run = 0

    # --- getting up and down ---------------------------------------------------------------------------------------------------
    @property
    def standing(self):
        """The leader's bird, while she waits for them, if she is in sight."""
        return next((bird for bird in self.loose if bird.stays), None) if not self.coming or not self.coming.up else None

    def update(self, now):
        """Once a tick. Get them up or down if that has changed, and let the birds breathe."""
        a = self.app
        if a.screen == "game" and self.riding() and not roost.rideable(a):
            roost.state(a)["mounted"] = False                # they are on foot from here on, till somebody whistles
        want = self.want()
        if want and not self.up:
            self._line()                                     # everybody has a place
            self.up, self.run, self.loose = True, 0, []
            a.party_trail.place(*a.party_trail.drawn_out(GAP, a._follower_floor))
            for x, y, _ in a.party_trail.positions:
                self._land(x, y, now)
            a.drawn_player_frame = None
            a._update_world()
        elif self.up and not want:
            self.step_down()
            a._update_world()
        elif self.up and a.field_step is None and a.screen == "game" and not a.game_menu.active:
            if self.run >= 2:
                self.run = 0
                self._burst(a.x, a.y, now, a.direction, braking=True)
            shown = [frame_at(now + place * .31) for place in range(len(a._field_party()))]
            if shown != self.shown or self.dust:
                self.shown = shown
                a._update_world()
        elif self.loose and a.screen == "game":
            shown = frame_at(now + .4)
            if shown != self.shown or self.dust or not all(bird.there(now) for bird in self.loose):
                self.shown = shown
                a._update_world()

    def step_down(self):
        """Out of the saddle, where they are: a scene is about to walk them somewhere, or birds can't go in here."""
        if not self.up:
            return
        a = self.app
        a.field_step = None
        a.walk_frame = 0
        self.up, self.run = False, 0
        a.drawn_player_frame = None
        self.loose = []
        if roost.rideable(a):
            line = self._line()
            self._turn_loose(line, {tile for _, tile in line}, time.monotonic())

    def _get_down(self):
        """Down, for a walk: they close up on foot, and the birds go their own way."""
        a, now = self.app, time.monotonic()
        line = self._line()
        goal = a.party_trail.drawn_out(1, a._follower_floor)
        walks = self._walks(line, goal)
        self.up, self.run = False, 0
        a.drawn_player_frame = None
        for x, y, _ in a.party_trail.positions:
            self._land(x, y, now)
        self._turn_loose(line, {walk.path[-1] for walk in walks}, now)
        self._hold()
        self.coming = Change(False, now, walks, goal)
        self.update_scene(now)

    def _turn_loose(self, line, taken, now):
        """The leader's bird goes and stands behind them all, or beside them if there is no room. The others go off the
        way they'd come if somebody whistled."""
        a = self.app
        here = line[0][1]
        way = [(int(x // TILE), int(y // TILE)) for x, y in a.party_trail.way_back(len(line) + 3, a._follower_floor)]
        beside = [(here[0] + dx, here[1] + dy) for dx, dy in ((2, 0), (-2, 0), (0, 1), (0, -1), (1, 0), (-1, 0), (2, 1), (-2, 1))]
        spot = next((tile for tile in (*way[len(line):], *beside) if tile not in taken and a.stage._walkable(tile)), None)
        far = self._way_in(here)[0]
        self.loose = []
        for k, (person, tile) in enumerate(line):
            goal = far if k else spot
            path = goal and route(tile, goal, a.stage._walkable)
            if path and len(path) > 1:
                (x, _), (nx, _) = path[-1], here
                self.loose.append(Loose(person["name"], self.coat(person), path, "right" if nx > x else "left", now,
                                        HOME_SPEED, stays=not k))

    def _land(self, x, y, now):
        """A puff on either side of somebody getting up or down."""
        self.kick(x, y, now, "left")
        self.kick(x, y, now, "right", audible=False)

    def kick(self, x, y, now, way, audible=True):
        kind = foot_tracks.surface(self.app, x, y)
        if kind:
            self.scatter(x, y + 6, now, kind, way)
            if audible:
                self.contacts.play(self.app, kind, now)

    def _burst(self, x, y, now, way, braking=False):
        """Push off behind the feet, skid ahead when coming to rest."""
        kind = foot_tracks.surface(self.app, x, y)
        if kind not in ('dirt', 'grass', 'straw'):
            return
        dx, dy = DIRECTIONS[way]
        if braking:
            way = {'down': 'up', 'up': 'down', 'left': 'right', 'right': 'left'}[way]
        for side in (-4, 4):
            self.scatter(x - side*dy, y + 6 + side*dx, now, kind, way)

    def scatter(self, x, y, now, kind="dirt", way="down"):
        """Also used for scripted impacts, which throw dirt regardless of terrain."""
        self.print_number += 1
        self.dust.append((x, y, now, kind, self.print_number, *DIRECTIONS[way]))

    # --- drawing ---------------------------------------------------------------------------------------------------------------
    def look(self, place, person, spot, now, moving=False):
        """(x, y, picture) for somebody in the party, or None if they are on foot and it is none of our business."""
        change = self.coming
        if change and place < len(change.walks):
            x, y, way, drawing = change.walks[place].at(change.steps(now))
            if place in change.seated:
                return x, y, self.picture(person, way, now, place)
            frames = self.app._field_costume(person) or self.app.player_frames
            return x, y, frames[way][drawing]
        if self.mounted():
            x, y, way = spot
            return x, y, self.picture(person, way, now, place, moving)
        return None

    def place(self, camera):
        """The birds nobody is on, and the dust. Called once the party is drawn."""
        a, c, now = self.app, self.app.canvas, time.monotonic()
        there = roost.rideable(a)
        if a.field_step is not None and a.field_step is not self.kicked and self.mounted():
            self.kicked = a.field_step
            for place, ((x, y), (nx, ny, way)) in enumerate(zip(a.field_step.start, a.party_trail.positions)):
                if abs(nx - x) + abs(ny - y) == TILE:
                    self.kick(x, y, now, way, audible=place == 0)
                    if place == 0 and self.run == 1:
                        self._burst(x, y, now, way)
        shown = 0
        for bird in list(self.loose) if there else ():
            x, y, way = bird.at(now)
            near = -48 < x - camera[0] < 368 and -48 < y - camera[1] < 260
            running = not bird.there(now)
            if not (self.coming and self.coming.up) and (not near if bird.stays and not running else not bird.stays and (not near or not running)):
                self.loose.remove(bird)                      # out of sight, she goes off about her own business
                continue
            if not near or now < bird.began:
                continue
            if running and now - bird.kicked >= BEAT:
                bird.kicked = now
                self.kick(x, y, now, way)
            if shown == len(self.items):
                self.items.append(c.create_image(0, 0, tags=("world_party", "roost_bird")))
            item, shown = self.items[shown], shown + 1
            c.itemconfigure(item, state="normal", image=self.alone(
                bird.coat, f"run-{way}-{int(now / BEAT) % 4}" if running else f"{way}-{frame_at(now + .4)}"))
            c.coords(item, (x - camera[0]) * 3, (y - camera[1]) * 3)
            leader = a.field_walkers[0][1] if a.field_walkers else a.y
            (c.tag_raise if y > leader else c.tag_lower)(item, a.player_item)
            a.field_walkers.append((x, y, item))
        for item in self.items[shown:]:
            c.itemconfigure(item, state="hidden")
        self._draw_dust(camera, now)

    def drawn(self):
        """The birds on the canvas, for whoever puts everybody in order of their feet."""
        return tuple(self.items)

    def _draw_dust(self, camera, now):
        """What their feet throw up behind them, blown away in a third of a second."""
        foot_tracks.draw_scuffs(self.app, self.dust, camera, now, 3, "ride_dust")


def frame_at(now):
    t = now * 1000 % sum(IDLE_MS)
    for frame, lasts in enumerate(IDLE_MS):
        if t < lasts:
            return frame
        t -= lasts
    return 0
