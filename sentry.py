"""A sentry of the Windehus watch who walks the edge of the east woods, up and down past the mouth of
the trail that runs in under the trees, and the watch's fence across it.

He walks a beat north and south along the trees (BEAT), stops at the trail's mouth to look down it,
and turns at each end. He waits rather than walk into the party, and stands still while anyone talks.
The tile he stands on, and the one he is stepping onto, are solid. He turns travellers back, until
Temur's father has sent Retri and Temur after the red Call Stone (windehus_town.UPRIVER): then he
tells them what the watch has seen on the river, pulls the bar off the fence and drags its rail
clear, and from then on stands by the trail's mouth (POSTS) while the party comes and goes through
it into the East Woods (towpath.py). The fence is his: he draws it, shut or dragged aside.
"""
from pathlib import Path
import tkinter as tk

import brothers
from dialogue import DialogueLine
from field_actors import STEP_BEATS, walk_frame
import lamp_road_map
from woods import STOCKADE_ORIGIN, TRAIL_FENCE, TRAIL_INSIDE

TILE = 16
OPEN_AT = (-13, -15)                 # px from the fence's tile to where it leans once dragged aside
BEAT = ((53, 11), (53, 24))          # the two ends of his beat, north and south along the woods
TRAIL_MOUTH = (53, 18)               # where the trail runs in under the trees, just east of here
TILE_SECONDS = .42                   # an unhurried patrol
TURN_SECONDS = 1.8                   # how long he stands at each end of his beat
LOOK_SECONDS = 1.2                   # and at the trail's mouth, looking down it
DRAG_SECONDS = 1.1                   # the fence is heavier than it looks
NAME = "Hans"
# Where he stands once the trail is open, beside its mouth: the north side, or the south if the
# party is standing there when he opens it.
POSTS = (((53, 17), "down"), ((53, 19), "up"))
FENCE_ART = Path(__file__).resolve().parent / "assets" / "woods"
OPENING = (
    (NAME, "Same answer as before. East trail's closed by order of the Windehus watch."),
    ("Temur", "My father sent us\u2014the miller. We're the ones who cleared the waterway under town."),
    ("", "Hans eyes them both, then softens a fraction."),
    (NAME, "Word came down from the square an hour ago. Half the town's standing round the well like they've never seen clean water before."),
    ("Rando", "That was us. Well, it was them. I've been very supportive."),
    ("Larvel", "Whoever nailed this fence up wants telling about bracing."),
    ("Retri", "We need to follow the river east. Past the bend."),
    ("", "He glances at Retri's pack."),
    (NAME, "You're the courier from over the ridge, aren't you? Your road home runs west, lad. You're walking the wrong way."),
    ("Retri", "I know. I'm taking the west road as soon as we settle what's upriver."),
    (NAME, "Suit yourself. Just keep your eyes on the water once the trees thin out."),
    ("Temur", "Why? Have you seen the Dregs up there?"),
    (NAME, "Worse\u2014or quieter, anyway. Two nights running, a flatboat poled past the shallows with no lantern on the bow. Just a dull red glow under a tarp, like hot iron cooling in the dark."),
    ("Retri", "The Call Stone."),
    (NAME, "Whatever's under that tarp, it had the watch jittery enough to nail this fence up in the first place."),
)
OPENED = (
    ("", "Hans unhooks the bar and drags the fence rail clear of the trail mouth."),
    (NAME, "Trail's open. If you run into whoever's poling that boat, don't wait for the watch to come bail you out."),
    ("Temur", "We won't. Come on, Retri\u2014let's see how far upriver they got."),
)
STANDING_BY = (NAME, "Follow the bank east once you're past the trees. And courier\u2014when you're done up there, don't forget which way home is.")


def _step(a, b):
    return (b > a) - (b < a)


class Sentry:
    def __init__(self, app, frames, scale):
        self.app, self.frames, self.scale = app, frames, scale
        self.faces = {direction: poses[0] for direction, poses in frames.items()}
        self.item = app.canvas.create_image(0, 0, image=self.faces["down"], state="hidden", tags=("sentry",))
        self.fences = {name: tk.PhotoImage(master=app.root, file=str(FENCE_ART / f"{name}.png")).zoom(scale)
                       for name in ("trail-fence", "trail-fence-open", "trail-stockade")}
        self.wings = app.canvas.create_image(0, 0, image=self.fences["trail-stockade"], anchor="nw",
                                             state="hidden", tags=("trail_fence",))
        self.fence = app.canvas.create_image(0, 0, image=self.fences["trail-fence"], anchor="nw", state="hidden",
                                             tags=("trail_fence",))
        start = 1 if (int(app.x // TILE), int(app.y // TILE)) == BEAT[0] else 0
        self.tile, self.next = BEAT[start], None
        self.goal = BEAT[1 - start]
        self.direction = "down"
        self.drag, self.drag_from, self.pulled = None, None, None      # while he opens the trail
        self.progress = 0.0
        self.beats = 0
        self.rest_until = 0.0
        self.last = None
        self.warned = False
        self._register()

    # --- where he is -------------------------------------------------------------------------------
    def here(self):
        a = self.app
        return a.outdoors and not getattr(a, "in_town", False)

    @property
    def away(self):
        """He walked up the lamp road in his sleep, with half the town (lamp_road.py)."""
        return NAME in lamp_road_map.away(self.app.cave_story)

    def blocks(self, tile):
        return self.here() and not self.away and tile in (self.tile, self.next)

    @property
    def open(self):
        """Whether the watch has let the party through onto the trail east."""
        return bool(self.app.cave_story.get("east_trail_open"))

    def fenced(self, tile):
        """A tile past the fence, shut to the party while the fence stands."""
        return tile in TRAIL_INSIDE and not self.open

    def _stand_by(self):
        """Once the trail is open he keeps to his post beside its mouth instead of walking the line."""
        taken = self._party_tiles()
        (tile, facing) = next((post for post in POSTS if post[0] not in taken), POSTS[0])
        if self.tile == tile and self.next is None:
            return
        self.tile, self.next, self.progress, self.goal = tile, None, 0.0, tile
        self.direction = facing
        self._register()
        self._show(self.faces[facing])

    def position(self):
        """His feet, in field pixels: between two tiles while he walks."""
        x, y = self.tile
        if self.next:
            x += (self.next[0] - x) * self.progress
            y += (self.next[1] - y) * self.progress
        return (x + .5) * TILE, (y + .5) * TILE

    def _register(self):
        """Let the dialogue turn him toward whoever talks to him, from the tile he stands on now."""
        self.app.dialogue_actors[NAME.casefold()] = (self.item, self.tile, self.faces)

    # --- walking -----------------------------------------------------------------------------------
    def _party_tiles(self):
        """Every tile the party stands on or is stepping across."""
        a = self.app
        spots = [(a.x, a.y)]
        for _item, _member, (x, y, _direction) in getattr(a, "field_followers", {}).values():
            spots.append((x, y))
        return {(int((x + dx) // TILE), int((y + dy) // TILE)) for x, y in spots for dx in (-7, 7) for dy in (-7, 7)}

    def update(self, now):
        a = self.app
        last, self.last = self.last, now
        if last is None or not self.here() or a.screen != "game" or a.dialogue.active:
            return
        dt = min(now - last, .06)                   # words stop him: he doesn't make up for them after
        if self.open:
            if self.tile not in [post for post, _ in POSTS]:
                self._stand_by()
                self.render(a.world_camera)
                a._stack_actors()
            return
        if self.next is None:
            if now < self.rest_until:
                return
            if self.tile == self.goal:                      # the end of his beat: turn round
                self.goal = BEAT[0] if self.goal == BEAT[1] else BEAT[1]
            step = _step(self.tile[1], self.goal[1])
            ahead = (self.tile[0], self.tile[1] + step)
            self.direction = "down" if step > 0 else "up"
            if ahead in self._party_tiles():                 # someone's in the way: wait for them
                self._show(self.faces[self.direction])
                return
            self.next, self.progress = ahead, 0.0
        self.progress += dt / TILE_SECONDS
        if self.progress >= 1:
            self.tile, self.next, self.progress = self.next, None, 0.0
            self.beats += STEP_BEATS
            self._register()
            if self.tile == self.goal:
                self.rest_until = now + TURN_SECONDS
                self.direction = "up" if self.direction == "down" else "down"
            elif self.tile == TRAIL_MOUTH:
                self.rest_until = now + LOOK_SECONDS
                self.direction = "right"
            self._show(self.faces[self.direction])
        else:
            beat = self.beats + int(self.progress * STEP_BEATS)
            self._show(self.frames[self.direction][walk_frame(beat)])
        self.render(a.world_camera)
        a._stack_actors()

    def _show(self, image):
        self.app.canvas.itemconfigure(self.item, image=image)

    # --- drawing and talking -----------------------------------------------------------------------
    def render(self, camera):
        c = self.app.canvas
        if not self.here():
            c.itemconfigure(self.item, state="hidden")
            c.itemconfigure(self.fence, state="hidden")
            c.itemconfigure(self.wings, state="hidden")
            return
        if NAME in self.app.stage.extras or self.away:       # he is on the stage, opening it; or up the lamp road
            c.itemconfigure(self.item, state="hidden")
            self._place_fence(camera)
            return
        if self.open and self.tile not in [post for post, _ in POSTS]:
            self._stand_by()
        x, y = self.position()
        c.coords(self.item, (x - camera[0]) * self.scale, (y - camera[1]) * self.scale)
        c.itemconfigure(self.item, state="normal")
        self._place_fence(camera)

    def _place_fence(self, camera):
        c = self.app.canvas
        if TRAIL_FENCE:
            fx, fy = TRAIL_FENCE
            sx, sy = STOCKADE_ORIGIN
            c.coords(self.wings, (sx*TILE - camera[0]) * self.scale, (sy*TILE - camera[1]) * self.scale)
            c.itemconfigure(self.wings, state="normal")
            c.tag_lower(self.wings, "world_party")
            dx, dy = OPEN_AT if self.open else (OPEN_AT[0] * self.drag, OPEN_AT[1] * self.drag) if self.drag else (0, 0)
            c.coords(self.fence, (fx * TILE + dx - camera[0]) * self.scale, (fy * TILE + dy - camera[1]) * self.scale)
            c.itemconfigure(self.fence, state="normal",
                            image=self.fences["trail-fence-open" if self.open else "trail-fence"])
            c.tag_lower(self.fence, "world_party")

    def talk(self):
        a = self.app
        if self.next is not None:                             # finish the step he is on first
            self.tile, self.next, self.progress = self.next, None, 0.0
            self._register()
            self.render(a.world_camera)
        self.rest_until = max(self.rest_until, (self.last or 0) + .8)
        if self.open:
            lines = [DialogueLine(*STANDING_BY)]
        elif a.cave_story.get("call_stone_lead"):
            a.dialogue.show(self._lines(OPENING), on_complete=self._open_trail)
            return
        elif self.warned:
            lines = [DialogueLine(NAME, "Authorized personnel only.")]
        else:
            self.warned = True
            lines = [DialogueLine(NAME, "Halt. Authorized personnel only."),
                     DialogueLine(NAME, "The east trail is closed by order of the Windehus watch. Move along.")]
        a.dialogue.show(lines)

    def _lines(self, lines):
        here = any(p["name"] == "Temur" for p in self.app.party)
        return [DialogueLine(*line) for line in brothers.spoken(self.app, lines) if line[0] != "Temur" or here]

    def _open_trail(self):
        """He pulls the bar and drags the rail aside, and takes his post by the trail."""
        a = self.app
        taken = self._party_tiles()
        post = next((post for post in POSTS if post[0] not in taken), POSTS[0])
        lines = self._lines(OPENED)
        a.dialogue.show(lines[:1], on_complete=lambda: self._drag(post, lines[1:]))

    def _drag(self, post, lines):
        """He walks to the fence, takes hold of it and walks it clear, then goes to stand by the trail."""
        a = self.app
        start = self.tile
        by_fence = (TRAIL_FENCE[0] - 1, TRAIL_FENCE[1]) if TRAIL_FENCE else TRAIL_MOUTH
        party = self._party_tiles()
        self.drag = 0.0
        a.canvas.itemconfigure(self.item, state="hidden")
        a.stage.bring(NAME, "Sentry", start, self.direction)
        clear = {person["name"]: None for person in a._field_party()}
        marks = {}
        if by_fence in party:                                # nobody stands between him and it
            marks[next(iter(clear))] = ((by_fence[0] - 2, by_fence[1]), "right")

        def opened():
            a.cave_story["east_trail_open"] = True
            self.drag = None
            a.stage.walk({NAME: post}, settled, others="stay")

        def settled():
            a.stage.dismiss(NAME)
            self.tile, self.next, self.progress, self.goal = post[0], None, 0.0, post[0]
            self.direction = post[1]
            self._register()
            self._show(self.faces[post[1]])
            a._update_world()
            a.dialogue.show(lines, on_complete=a.stage.release)

        def pull():
            self.pulled = opened
            self.drag_from = None
            a.screen = "level_scene"

        a.stage.walk({**marks, NAME: (by_fence, "right")}, pull, others="follow" if marks else "stay")

    def hurry_scene(self):
        self.drag_from = -1e9

    def update_scene(self, now):
        """The fence coming clear, a hand's breadth at a time."""
        if self.drag_from is None:
            self.drag_from = now
        t = min(1.0, (now - self.drag_from) / DRAG_SECONDS)
        self.drag = t * t * (3 - 2 * t)
        self.app._update_world()
        if t == 1:
            self.app.screen = "game"
            done, self.pulled = self.pulled, None
            done()
