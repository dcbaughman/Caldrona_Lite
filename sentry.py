"""A sentry of the Windehus watch who walks the edge of the east woods, up and down past the mouth of
the trail that runs in under the trees, and turns travellers back from it.

He walks a beat north and south along the trees (BEAT), stops at the trail's mouth to look down it,
and turns at each end. He waits rather than walk into the party, and stands still while anyone talks.
The tile he stands on, and the one he is stepping onto, are solid. To open the trail later, move or
remove him here and in Caldrona_Lite._start_cavern.
"""

from dialogue import DialogueLine
from field_actors import STEP_BEATS, walk_frame

TILE = 16
BEAT = ((53, 11), (53, 24))          # the two ends of his beat, north and south along the woods
TRAIL_MOUTH = (53, 18)               # where the trail runs in under the trees, just east of here
TILE_SECONDS = .42                   # an unhurried patrol
TURN_SECONDS = 1.8                   # how long he stands at each end of his beat
LOOK_SECONDS = 1.2                   # and at the trail's mouth, looking down it
NAME = "Sentry"


def _step(a, b):
    return (b > a) - (b < a)


class Sentry:
    def __init__(self, app, frames, scale):
        self.app, self.frames, self.scale = app, frames, scale
        self.faces = {direction: poses[0] for direction, poses in frames.items()}
        self.item = app.canvas.create_image(0, 0, image=self.faces["down"], state="hidden", tags=("sentry",))
        start = 1 if (int(app.x // TILE), int(app.y // TILE)) == BEAT[0] else 0
        self.tile, self.next = BEAT[start], None
        self.goal = BEAT[1 - start]
        self.direction = "down"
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

    def blocks(self, tile):
        return self.here() and tile in (self.tile, self.next)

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
        dt = min(now - last, .25)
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
            return
        x, y = self.position()
        c.coords(self.item, (x - camera[0]) * self.scale, (y - camera[1]) * self.scale)
        c.itemconfigure(self.item, state="normal")

    def talk(self):
        a = self.app
        if self.next is not None:                             # finish the step he is on first
            self.tile, self.next, self.progress = self.next, None, 0.0
            self._register()
            self.render(a.world_camera)
        self.rest_until = max(self.rest_until, (self.last or 0) + .8)
        if self.warned:
            lines = [DialogueLine(NAME, "Authorized personnel only.")]
        else:
            self.warned = True
            lines = [DialogueLine(NAME, "Halt. Authorized personnel only."),
                     DialogueLine(NAME, "The east trail is closed by order of the Windehus watch. Move along.")]
        a.dialogue.show(lines)
