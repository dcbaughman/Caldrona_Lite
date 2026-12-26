"""The stage: people walk to their marks in a scene, and back into line after it.

A scene says where it wants everybody, not how they get there:

    app.stage.walk({"Retri": ((7, 9), "right"), "Temur": ((8, 9), "right")}, then=self._speak)

Whoever is named walks there from wherever they happen to be, round whatever is in the way, however the
player came in. The rest of the party finds places beside them. `then` runs once everybody has stopped.
When the scene is over, release() brings anybody out of place back into line behind the leader, and eases the
view home if a scene had taken it somewhere, so nobody ever jumps and nor does the camera.

While people are walking the screen is "level_scene" (Caldrona_Lite._scene_host); pressing on hurries them.
Somebody who isn't in the party can be brought on with bring() and sent off with dismiss().
"""
from collections import deque
import time

from field_actors import walk_frame
from party_walk import DIRECTIONS, PartyTrail

TILE = 16
PACE = .15                      # seconds a tile, at a walk
LONGEST = 1.7                   # nobody is kept waiting longer than this for a walk: the pace picks up instead
STAGGER = .45                   # each follower sets off this many tiles behind the one before
STEPS = 4                       # drawings of the walk to a tile, as in the field


def route(start, goal, walkable, avoid=()):
    """The shortest way from tile to tile, or None if there isn't one."""
    if start == goal:
        return [start]
    before, todo = {start: None}, deque([start])
    while todo:
        here = todo.popleft()
        for dx, dy in DIRECTIONS.values():
            tile = here[0] + dx, here[1] + dy
            if tile in before or len(before) > 4000 or tile != goal and (tile in avoid or not walkable(tile)):
                continue
            before[tile] = here
            if tile == goal:
                path = [tile]
                while before[path[-1]] is not None:
                    path.append(before[path[-1]])
                return path[::-1]
            todo.append(tile)
    return None


class Walker:
    """One person's walk: along these tiles, then facing this way."""

    def __init__(self, path, facing, delay):
        self.path, self.facing, self.delay = path, facing, delay

    def at(self, steps):
        """(x, y in map px, facing, which drawing) this many tiles into the scene."""
        gone = max(0.0, steps - self.delay)
        n = len(self.path) - 1
        if gone >= n:
            x, y = self.path[-1]
            return (x + .5) * TILE, (y + .5) * TILE, self.facing, 0
        i = int(gone)
        (x, y), (nx, ny) = self.path[i], self.path[i + 1]
        along = gone - i
        facing = "right" if nx > x else "left" if nx < x else "down" if ny > y else "up"
        drawing = walk_frame(int(gone * STEPS)) if gone else 0
        return (x + (nx - x) * along + .5) * TILE, (y + (ny - y) * along + .5) * TILE, facing, drawing


class Extra:
    """Somebody on the stage who isn't in the party."""

    def __init__(self, item, frames, tile, facing):
        self.item, self.frames, self.facing, self.drawing = item, frames, facing, 0
        self.x, self.y = (tile[0] + .5) * TILE, (tile[1] + .5) * TILE

    @property
    def tile(self):
        return int(self.x // TILE), int(self.y // TILE)


class Stage:
    def __init__(self, app):
        self.app = app
        self.reset()

    def reset(self):
        for extra in getattr(self, "extras", {}).values():
            self.app.canvas.delete(extra.item)
        self.extras = {}                # {name: Extra}
        self.play = None                # the walk under way
        self.drawings = {}              # {party member: which drawing of their walk} while it is
        self.camera = None              # where a scene has taken the view, or None to follow the party

    # --- who is where --------------------------------------------------------------------------------
    def _line(self):
        """[(name, x, y, facing)] for everyone in the field, leader first."""
        a = self.app
        party = a._field_party()
        if len(a.party_trail.positions) != len(party):
            a._place_player(a.world_camera)
        spots = [(a.x, a.y, a.direction), *a.party_trail.positions[1:]]
        return [(person["name"], *spot) for person, spot in zip(party, spots)]

    def _walkable(self, tile):
        a = self.app
        return a._follower_floor((tile[0] + .5) * TILE, (tile[1] + .5) * TILE)

    @staticmethod
    def _tile(x, y):
        return int(x // TILE), int(y // TILE)

    # --- moving them ----------------------------------------------------------------------------------
    def walk(self, marks, then=None, *, others="follow", camera=None, keep_off=()):
        """Walk people to {name: (tile, facing)}. others: "follow" finds the rest of the party places beside
        whoever was named last, "stay" leaves them where they are. camera: where to ease the view, in map px,
        while they go; otherwise it follows the leader. keep_off: tiles nobody should end up on."""
        line = self._line()
        at = {name: self._tile(x, y) for name, x, y, _ in line}
        at.update((name, extra.tile) for name, extra in self.extras.items())
        marks = {name: mark for name, mark in marks.items() if name in at}
        party = [name for name, *_ in line]
        facing = {name: way for name, _, _, way in line}
        if others == "follow" and marks:
            taken = {tile for tile, _ in marks.values()} | set(keep_off)
            last, way = next((marks[name] for name in reversed(party) if name in marks), next(iter(marks.values())))
            for name in party:
                if name not in marks:
                    spot = self._beside(last, way, taken) or at[name]
                    taken.add(spot)
                    marks[name] = spot, way
                    last = spot
        walkers, delay = {}, 0.0
        stops = {name: marks[name][0] if name in marks else tile for name, tile in at.items()}
        for name in [n for n in party if n in marks] + [n for n in marks if n not in party]:
            tile, way = marks[name]
            path = self._way_round(at[name], tile, {stop for other, stop in stops.items() if other != name})
            walkers[name] = Walker(path, way, delay if len(path) > 1 else 0)
            if len(path) > 1 and name in party:
                delay += STAGGER
        for name in party:
            walkers.setdefault(name, Walker([at[name]], facing[name], 0))
        longest = max(w.delay + len(w.path) - 1 for w in walkers.values()) if walkers else 0
        self._begin(walkers, longest, camera, then)

    def _way_round(self, start, goal, others):
        """From tile to tile without walking through anybody, unless that is the only way or a long way about."""
        short = route(start, goal, self._walkable)
        if short is None:
            return [start, goal]
        clear = route(start, goal, self._walkable, others - {goal})
        return clear if clear is not None and len(clear) <= len(short) + 6 else short

    def _beside(self, tile, way, taken):
        """The best free tile next to this one for somebody following: behind, then to either side."""
        dx, dy = DIRECTIONS[way]
        ring = [(-dx, -dy), (dy, dx), (-dy, -dx), (-2 * dx, -2 * dy), (-dx + dy, -dy + dx), (-dx - dy, -dy - dx), (dx, dy)]
        return next((spot for spot in ((tile[0] + ox, tile[1] + oy) for ox, oy in ring)
                     if spot not in taken and self._walkable(spot)), None)

    def _begin(self, walkers, longest, camera, then):
        a = self.app
        a.keys.clear()
        a.held_direction = None
        a.field_step = None
        a.canvas.itemconfigure(a.interaction_hint, state="hidden")
        start = a.world_camera
        a.screen = "level_scene"
        pace = min(PACE, LONGEST / longest) if longest else PACE
        self.play = {"walkers": walkers, "pace": pace, "length": longest, "from": start, "camera": camera,
                     "pan": max(longest * pace, .45 if camera is not None else 0), "then": then, "began": time.monotonic()}
        if not longest and camera is None:
            self._finish()

    def look(self, camera, then=None):
        """Ease the view to this corner, in map px, with everybody standing still."""
        self.walk({}, then, others="stay", camera=camera)

    def release(self, then=None):
        """The scene is over. Whoever is out of place walks back into line, and the view comes home."""
        a = self.app
        line = self._line()
        places = [self._tile(x, y) for _, x, y, _ in line]
        together = all(abs(ax - bx) + abs(ay - by) <= 1 for (ax, ay), (bx, by) in zip(places, places[1:]))
        marks = {}
        if not together:
            trail = PartyTrail(TILE)
            spots = trail.sample((a.x, a.y), a.direction, len(line), None, a._follower_floor)
            marks = {name: (self._tile(x, y), way) for (name, *_), (x, y, way) in zip(line[1:], spots)}
        if marks or self.camera is not None:
            self.walk(marks, then, others="stay", camera="home" if self.camera is not None else None)
            return
        a._update_world()
        if then is not None:
            then()

    # --- people who aren't in the line -------------------------------------------------------------------------
    def bring(self, name, sheet, tile, facing):
        """Put somebody on the stage, at this tile."""
        a = self.app
        self.dismiss(name)
        frames = a._load_player(sheet)
        item = a.canvas.create_image(0, 0, image=frames[facing][0], tags=("world_party", "stage_extra"))
        extra = self.extras[name] = Extra(item, frames, tile, facing)
        a.dialogue_actors[name.casefold()] = (item, tile, {way: poses[0] for way, poses in frames.items()})
        a._update_world()
        return extra

    def dismiss(self, name):
        extra = self.extras.pop(name, None)
        if extra is not None:
            self.app.canvas.delete(extra.item)
            self.app.dialogue_actors.pop(name.casefold(), None)

    def turn(self, name, facing):
        """Turn somebody on the spot."""
        a = self.app
        if name in self.extras:
            self.extras[name].facing = facing
        else:
            line = self._line()
            if line and line[0][0] == name:
                a.direction = facing
            a.party_trail.positions = [(x, y, facing if who == name else way) for who, x, y, way in line]
        a._update_world()

    def join(self, name, tile, facing, recruit=None):
        """Recruit somebody who is standing here. They start from where they stand, everybody else stays put,
        and they walk into line when the scene is released."""
        a = self.app
        spots = {who: (x, y, way) for who, x, y, way in self._line() if who != name}
        if recruit is not None:
            recruit()
        spots[name] = (tile[0] + .5) * TILE, (tile[1] + .5) * TILE, facing
        party = [person["name"] for person in a._field_party()]
        if all(who in spots for who in party):
            a.party_trail.area = (a.cave, a.in_chamber, a._in_den())
            a.party_trail.positions = [spots[who] for who in party]
        a._update_world()

    def place(self, camera):
        """Draw whoever isn't in the party, and tell the scenery they are there (called as the party is drawn)."""
        a, (cx, cy) = self.app, camera
        for extra in self.extras.values():
            a.canvas.coords(extra.item, (extra.x - cx) * 3, (extra.y - cy) * 3)
            a.canvas.itemconfigure(extra.item, image=extra.frames[extra.facing][extra.drawing], state="normal")
            a.field_walkers.append((extra.x, extra.y, extra.item))

    # --- the walk, frame by frame --------------------------------------------------------------------------------
    def hurry_scene(self):
        if self.play is not None:
            self.play["began"] -= LONGEST + self.play["pan"] + 1

    def update_scene(self, now):
        if self.play is None:
            return
        a, play = self.app, self.play
        gone = now - play["began"]
        self._pose(gone / play["pace"])
        if play["camera"] is not None:
            t = min(1.0, max(0.0, gone / play["pan"])) if play["pan"] else 1.0
            ease = t * t * (3 - 2 * t)
            self.camera = None
            goal = a._camera() if play["camera"] == "home" else play["camera"]
            self.camera = tuple(round((p + (q - p) * ease) * 3) / 3 for p, q in zip(play["from"], goal))
        a._update_world()
        if gone >= max(play["length"] * play["pace"], play["pan"]):
            self._finish()

    def _pose(self, steps):
        a, play = self.app, self.play
        spots = {name: walker.at(steps) for name, walker in play["walkers"].items()}
        line = [person["name"] for person in a._field_party()]
        self.drawings = {name: spots[name][3] for name in line if name in spots}
        if all(name in spots for name in line):
            a.party_trail.positions = [spots[name][:3] for name in line]
            a.x, a.y, a.direction = spots[line[0]][:3]
            a.walk_frame = spots[line[0]][3]
        for name, extra in self.extras.items():
            if name in spots:
                extra.x, extra.y, extra.facing, extra.drawing = spots[name]
                item, _, faces = a.dialogue_actors[name.casefold()]
                a.dialogue_actors[name.casefold()] = (item, extra.tile, faces)

    def _finish(self):
        a, play = self.app, self.play
        self._pose(1e9)
        self.play, self.drawings = None, {}
        a.walk_frame = 0
        if play["camera"] == "home":
            self.camera = None
        elif play["camera"] is not None:
            self.camera = play["camera"]
        a.screen = "game"
        a.next_step_at = time.monotonic()
        a._area_step_latch = False
        a._update_world()
        if play["then"] is not None:
            play["then"]()
