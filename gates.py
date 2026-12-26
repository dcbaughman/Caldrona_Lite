"""The old channel's two iron gates, and the one key that turns them.

The channel under Windehus has a gate at each end: the drain arch below the market square, and the
culvert beside the falls. Temur's father has the only key, and hands it over the first time the party
calls at the mill. One key, but each gate has its lock on its own side: the drain arch opens from the
town, the culvert only from within. So the way in is through the town, and opening that one does
nothing for the other: somebody has to walk down there, put the key in it, and let the day in.

    cave_story: gate_key, once it is theirs; town_gate_open; culvert_gate_open

Journeys saved before there were gates are brought level by catch_up(): the key if they have already
been welcomed home at the mill, and both gates standing open if they have already been down there.
prepare_gates.py draws the gates and makes their sounds.
"""
import time

from spillway import CLIFF_ARCH, CULVERT, TILE, TOWN_ARCH

KEY, TOWN, FALLS = "gate_key", "town_gate_open", "culvert_gate_open"
KEY_NAME = "Gate Key"
FRAMES = 8                          # how many steps a gate goes up in; at the last it is out of the way
KEY_SECONDS, WAIT_SECONDS, RISE_SECONDS = .8, .25, 1.6
TAG = "gate_key_turning"


def catch_up(story):
    """Bring a journey from before the gates level with where it has already been."""
    if story.get(KEY):
        return
    if (story.get("waterway") or {}).get("seen"):
        story[KEY] = story[TOWN] = story[FALLS] = True
    elif story.get("mill_reunion"):
        story[KEY] = True


class Gates:
    """Whether each gate stands open, what the party can do about it, and the opening itself."""

    def __init__(self, app, town, assets):
        self.app, self.town = app, town
        self.turn_sound = assets / "audio" / "gate-key.wav"
        self.rise_sound = assets / "audio" / "gate-raise.wav"
        self.opening = None         # [which flag, when it started, whether it has begun to rise]
        self.frame = 0

    @property
    def story(self):
        return self.app.cave_story

    def is_open(self, gate):
        return bool(self.story.get(gate))

    def shut_here(self, tile):
        """The gate on this tile, on whatever side the party is on, if it is in the way."""
        if self.app.in_town and self.town.underground is None and self.town.room is None:
            gate = TOWN if tile == TOWN_ARCH else None
        elif self.town.below.inside:
            gate = FALLS if tile == CULVERT else None
        else:
            gate = None
        return gate if gate and not self.is_open(gate) else None

    def barred_outside(self, tile):
        """The culvert seen from the fields, shut."""
        return self.app.outdoors and not self.app.in_town and tile == CLIFF_ARCH and not self.is_open(FALLS)

    def hint(self, tile):
        if self.shut_here(tile):
            return "UNLOCK" if self.story.get(KEY) else "INSPECT"
        return "INSPECT" if self.barred_outside(tile) else None

    def interact(self, tile):
        """True if there was a gate there to try."""
        gate, say = self.shut_here(tile), self.town._say
        if gate and self.story.get(KEY):
            self.unlock(gate)
        elif gate:
            say(("", "An iron gate, down to the sill. Cold air comes through the bars, and it smells like a boot."),
                ("Retri", "Locked. Somebody in town must have the key."))
        elif self.barred_outside(tile):
            say(("", "The old channel lets out here, behind an iron gate. There's no keyhole on this side of it."),
                ("Retri", "It'll have to be opened from inside.") if self.story.get(KEY) else
                ("Retri", "Shut, and locked from within."))
        else:
            return False
        return True

    # --- opening one ----------------------------------------------------------------------------------
    def picture(self, gate):
        """The picture's name for the drain arch or the culvert's floor, as it stands now."""
        frame = FRAMES if self.is_open(gate) else self.frame if self.opening and self.opening[0] == gate else 0
        if gate == TOWN:
            return "arch-town" if frame == FRAMES else f"gate-town-{frame}"
        return None if frame == FRAMES else f"gate-light-{frame}"

    def unlock(self, gate):
        a = self.app
        a.keys.clear()
        a.held_direction = None
        a.canvas.itemconfigure(a.interaction_hint, state="hidden")
        a.walk_frame = 0
        a._update_world()
        a.screen = "level_scene"
        self.frame = 0
        self.opening = [gate, time.monotonic(), False]
        a._play_sfx(self.turn_sound, volume=.8)
        self.update_scene(self.opening[1])

    def hurry_scene(self):
        self.opening[1] -= KEY_SECONDS + WAIT_SECONDS + RISE_SECONDS + 1

    def _draw_key(self, t):
        """The key at the lock, going round. t: 0 to 1, or None once it's done."""
        c, s = self.app.canvas, self.app.windehus.scale
        c.delete(TAG)
        if t is None:
            return
        gate = self.opening[0]
        x, y = TOWN_ARCH if gate == TOWN else CULVERT
        cx, cy = self.app.world_camera
        step = min(3, int(t * 4))
        reach = (8 - round(t * 8), 3, 0, 0)[step]               # in from the right, then round over the lock plate
        c.create_image(((x + .5) * TILE + reach - cx) * s, ((y + .5) * TILE - (1 if gate == TOWN else 0) - cy) * s,
                       image=self.town.below.scaled(f"key-{step}"), tags=TAG)

    def _show(self):
        self.town.show_gate(self.opening[0])

    def update_scene(self, now):
        gate, started, rising = self.opening
        t = now - started
        if t < KEY_SECONDS:
            self._draw_key(t / KEY_SECONDS)
            return
        t -= KEY_SECONDS + WAIT_SECONDS
        if t < 0:
            return
        a = self.app
        if not rising:
            self.opening[2] = True
            self._draw_key(None)
            a._play_sfx(self.rise_sound, volume=.75)
            a.shalehorn_shake_started = now
        frame = min(FRAMES, int(t / RISE_SECONDS * FRAMES))
        if frame != self.frame:
            self.frame = frame
            if frame < FRAMES:
                self._show()
        a._update_shalehorn_shake(now)
        if t >= RISE_SECONDS:
            self.story[gate] = True
            self._show()
            self.opening = None
            a.screen = "game"
            a.next_step_at = now
            a._area_step_latch = False
            a._update_world()
            self._opened(gate)

    def _opened(self, gate):
        if gate == TOWN:
            self.town._say(("", "The gate grinds up into the arch and stays there. Dust comes down after it for some time."),
                           ("Temur", "There. Smells just the way I remember."),
                           ("Retri", "The one by the falls will still be shut. We'll have to see to it from the inside."))
        else:
            self.town._say(("", "The gate goes up, and the day comes in under it, all the way across the floor."),
                           ("Retri", "That's the west road out there, by the falls. We can come and go this way now."))
