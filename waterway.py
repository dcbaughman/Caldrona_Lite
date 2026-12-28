"""The Old Waterway: the visit below the Spillway, and what has gone wrong with the town's water.

The story, in the order the map (waterway_map.py) lets it happen:
    the Spillway's gallery runs foul, though the water round the white stone is clear
    down the stair it is far worse. The camera goes on ahead to look, and the music turns with it
    the Dregs run freight under Windehus and sell the town its own spring
    the red stone at the head of their route binds the toads and sharpens the gang's greed
    two sluice wheels shut the gates. The west one turns; the east one has lost its crank
    the Dregs have it. Beaten, Vetch hands it over and says why nobody goes past the gates
    with both wheels turned the gates go up, and the channel leads down to the sump
    Sumpmaw, fed on slops until it filled the drain
    behind it the main sluice. Turned, the water runs clean here, in the Spillway and in the well

Progress is app.cave_story["waterway"], made the first time something happens. The party counts as in
town down here, so the town hands this level its steps, its button presses and its battles.
"""
import time
import tkinter as tk

import arms
from consumables import item_gain_text
from dialogue import DialogueLine
from departures import Departure
from bunk_rest import BunkRest
from loot import loot_name
from party_walk import facing
from spillway import TILE, Underground
import waterway_map as M

TAG = "waterway"
# The chance of a fight on each step once the first few are safe, by how bad this part of it is.
ENCOUNTER_ODDS = {1: .065, 2: .085}
TURN_SECONDS, TURN_FRAMES = 1.1, 14
# The first look down the long channel: a breath at the foot of the stair, the way out, the way back.
HOLD_SECONDS, OUT_SECONDS, BACK_SECONDS = .7, 3.6, 1.2
LOOK_AHEAD = (44, 24)


class Waterway(Underground):
    title, tag = "The Old Waterway", TAG

    def __init__(self, app, assets, scale, lanterns, furniture):
        """furniture(name) gives one of the town's own barrels, crates or beds at screen scale."""
        super().__init__(app, assets / "waterway", scale, lanterns, size=(M.WIDTH, M.HEIGHT), floor=M.floor(),
                         strips=M.strips(), lamps=M.LANTERNS)
        self.cast_dir = assets / "portraits" / "cast"
        self.lullaby = assets / "audio" / "crew-bunks.mp3"
        self.bunks_open = False
        self.furniture = furniture
        self.scrape = assets / "audio" / "shalehorn-scrape.wav"
        self.rumble = assets / "audio" / "selvar-rumble.wav"
        self.items = {}                # what changes as the story goes: {name: canvas item}
        self.people = {}               # {name: its standing pictures by direction}
        self.eyes = None               # Sumpmaw in its pool: eyes shut, one open, both
        self.turning = None            # (wheel, when it started)
        self.camera = None             # where a scene has taken the view, or None to follow the party
        self.pan = None                # [when it started, seconds, from, to, what comes next]
        self.pending = None            # the fight a scene has just started: "gang" or "boss"
        self.aftermath = None          # and the scene to play once it is won

    # --- progress ------------------------------------------------------------------------------
    @property
    def progress(self):
        """What the party has done here. Read this freely; change it through record()."""
        return self.app.cave_story.get("waterway") or M.fresh_progress()

    def record(self, *flags, **found):
        """Note that something has happened: flags to raise, or an item for one of the lists."""
        progress = self.app.cave_story.setdefault("waterway", M.fresh_progress())
        for flag in flags:
            progress[flag] = True
        for key, value in found.items():
            if value not in progress[key]:
                progress[key].append(value)

    def foul(self):
        return not self.progress["clear"]

    def dark(self):
        """Whether the party is down in the worst of it, for the music."""
        return self.inside and self.foul() and self.progress["landing"]

    def open(self):
        return M.gates_open(self.progress)

    def with_temur(self):
        return any(person["name"] == "Temur" for person in self.app.party)

    def location(self):
        return f"Old Waterway · {M.zone(self.app._world_tile())[0]}"

    def objective(self):
        p = self.progress
        if not p["seen"] or p["thanked"]:
            return ""
        if p["clear"]:
            told = self.with_temur() and self.app.cave_story.get("mill_reunion")
            return "Tell Temur's father the water is clean" if told else ""
        if p["boss"]:
            return "Turn the main sluice"
        if self.open():
            return "Follow the channel down"
        turned = len(p["wheels"])
        if p["gang"] and not turned:
            return "Turn both sluice wheels"
        return "Turn the other sluice wheel" if turned else "Find what is fouling the water"

    # --- what stands here ------------------------------------------------------------------------
    def water_layers(self, frame):
        return (f"murk-{frame}" if self.foul() else f"clear-{frame}",)

    def _barrels(self):
        """Three of the town's barrels, stacked."""
        if "barrels" not in self.art:
            s, one = self.scale, self.furniture("barrel")
            pile = self.art["barrels"] = tk.PhotoImage(master=self.app.root, width=26 * s, height=23 * s)
            for x, y in ((0, 7), (10, 7), (5, 0)):
                pile.tk.call(pile, "copy", one, "-to", x * s, y * s, "-compositingrule", "overlay")
        return self.art["barrels"]

    def _clutter(self, name, x, y):
        """A picture standing on this tile (and the next one east, if it is that wide)."""
        image = self._barrels() if name == "barrels" else self.furniture(name)
        middle = (x + (1 if name in M.WIDE else .5)) * TILE
        return (y + 1) * TILE, self._image(image, middle, (y + 1) * TILE, "s")

    def _stand(self):
        a, at = self.app, lambda x, y: ((x + .5) * TILE, (y + 1) * TILE)
        self.items.clear()

        def keep(name, x, y, image="", tall=0):
            """Something that changes later, so sync() can find it."""
            px, foot = at(x, y)
            self.items[name] = self._image(image, px, foot + tall, "s")
            return foot, self.items[name]

        yield keep("bunk-door", 69.5, 14, self.scaled("bunk-door"))
        for x, y in M.PILLARS:
            yield (y + 1) * TILE, self._image(self.pillar(), x * TILE - 3, (y + 1) * TILE, "sw")
        for (x, y), name in M.CLUTTER.items():
            yield self._clutter(name, x, y)
        for name, picture in (("tally", "board"), ("buckets", "buckets")):
            yield keep(name, *M.NOTES[name], self.scaled(picture))
        yield keep("barrels", *M.NOTES["barrels"], self._barrels())
        for x, y in M.SHRINES:
            foot, item = keep(("shrine", x), x, y)
            a.canvas.addtag_withtag("save_sphere", item)
            a.canvas.itemconfigure(item, image=a.save_sphere_frames[0])
            yield foot, item
        for (x, y), (key, _) in M.CHESTS.items():
            yield keep(("chest", key), x, y)
        for name, (x, y) in M.WHEELS.items():
            yield keep(("wheel", name), x, y)
        for x, y in M.GATES:
            foot, item = keep(("gate", x), x + 1, y)
            yield foot, item
        for x, y in M.BARRICADE:
            yield keep(("barricade", x), x, y, self._barrels())
        yield keep("ladder", *M.LADDER, self.furniture("ladder"))
        foot, item = keep("hatch", *M.HATCH)
        yield foot - TILE, item                                  # flat, so everybody stands on this side of it
        for name, sheet, (x, y) in (("vetch", "Vetch", M.VETCH), ("dreg0", "Dreg0", M.DREGS[0]), ("dreg1", "Dreg1", M.DREGS[1])):
            if name not in self.people:
                self.people[name] = {direction: frames[0] for direction, frames in a._load_player(sheet).items()}
            faces = self.people[name]
            item = self.items[name] = self._image(faces["left"], (x + .5) * TILE, (y + .5) * TILE, "center")
            yield (y + 1) * TILE, item
        if self.eyes is None:
            strip = self.picture("sumpmaw-field")
            wide, self.eyes = strip.width() // 3, []
            for i in range(3):
                eye = tk.PhotoImage(master=a.root, width=wide * self.scale, height=strip.height() * self.scale)
                eye.tk.call(eye, "copy", strip, "-from", i * wide, 0, (i + 1) * wide, strip.height(), "-zoom", self.scale)
                self.eyes.append(eye)
        yield keep("sumpmaw", M.SUMPMAW[0] + 1, M.SUMPMAW[1], self.eyes[0], tall=3)

    def pillar(self):
        """The Spillway's pillar, from its own folder."""
        return self.app.windehus.below.scaled("pillar")

    def sync(self):
        """Make everything that changes look the way the story says it should."""
        a, c, p = self.app, self.app.canvas, self.progress
        show = lambda name, visible, **options: c.itemconfigure(
            self.items[name], state="normal" if visible else "hidden", **options)
        # A save made beyond the threshold must always have a way back out.
        if M.zone(a._world_tile())[0] == "Crew Bunks":
            self.bunks_open = True
        show("bunk-door", True, image=self.scaled("bunk-door-open" if self.bunks_open else "bunk-door"))
        for key, _ in M.CHESTS.values():
            show(("chest", key), True, image=a.chest_images[int(key in p["chests"])])
        for name in M.WHEELS:
            bare = name == "east" and not p["gang"]
            show(("wheel", name), True, image=self.scaled("wheel-bare" if bare else "wheel-0"))
        for x, _ in M.GATES:
            show(("gate", x), True, image=self.scaled("gate-up" if self.open() else "gate"))
        for x, _ in M.BARRICADE:
            show(("barricade", x), not p["gang"])
        show("hatch", True, image=self.scaled("hatch-open" if p["hatch"] else "hatch"))
        for name in ("vetch", "dreg0", "dreg1"):
            show(name, not p["gang"])
        show("sumpmaw", not p["boss"], image=self.eyes[0])
        actors = a.dialogue_actors
        for speaker, key, tile in (("vetch", "vetch", M.VETCH), ("knuck", "dreg0", M.DREGS[0]),
                                   ("louse", "dreg1", M.DREGS[1])):
            if p["gang"]:
                actors.pop(speaker, None)
            else:
                actors[speaker] = self.items[key], tile, self.people[key]

    def _place(self):
        super()._place()
        self.sync()

    def leave(self):
        super().leave()
        self.items.clear()
        self.bunks_open = False
        self.turning = self.pending = self.aftermath = self.camera = self.pan = None
        for speaker in ("vetch", "knuck", "louse"):
            self.app.dialogue_actors.pop(speaker, None)

    # --- coming and going --------------------------------------------------------------------------
    landing = (M.STAIR[0], M.STAIR[1] + 1)

    @property
    def spawn(self):
        """Where a beaten party wakes up: the foot of the stair."""
        return (self.landing[0] + .5) * TILE, (self.landing[1] + .5) * TILE

    def enter(self):
        self.arrive(*self.landing, "down")

    def exit_at(self, tile):
        return tile == M.STAIR

    def _move(self, tile, direction):
        a = self.app
        a.x, a.y = (tile[0] + .5) * TILE, (tile[1] + .5) * TILE
        a.direction = direction
        a._update_world(force=True)

    def blocked(self, tile):
        """People, gates and barrels that are only in the way for now."""
        p = self.progress
        return (tile in M.BUNK_DOOR and not self.bunks_open
                or not p["gang"] and tile in (*M.BARRICADE, M.VETCH, *M.DREGS)
                or not self.open() and tile in M.gate_tiles())

    # --- fights ------------------------------------------------------------------------------------------
    def odds(self, tile):
        """The chance of being attacked on this step."""
        title, danger = M.zone(tile)
        if not danger or title == "The Cooperage" and not self.progress["gang"]:
            return 0                                             # the Dregs keep their own floor clear
        return ENCOUNTER_ODDS[danger] / (1 if self.foul() else 2)

    def battle(self, party_size, battle_args):
        from battle import BattleModel, SumpmawBattle, VetchBattle, waterway_encounter
        pending, self.pending = self.pending, None
        if pending == "boss":
            return SumpmawBattle(**battle_args)
        if pending == "gang":
            return VetchBattle(**battle_args)
        danger = M.zone(self.app._world_tile())[1]
        model = BattleModel(waterway_encounter(self.app.encounters.rng, danger, party_size,
                                               self.foul(), self.progress["gang"]), **battle_args)
        if any(model.lash_target(i) is not None for i in range(len(model.enemies))):
            model.message = "The Lookout drives the toad. Silence the handler to break the command!"
        return model

    def finish_battle(self, model, outcome):
        from battle import SumpmawBattle
        kind = "boss" if isinstance(model, SumpmawBattle) else "gang" if getattr(model, "gang", False) else None
        self.aftermath = kind if outcome == "victory" else None
        if kind and outcome == "fled":
            x, y = M.SUMP_RETREAT if kind == "boss" else M.GANG_RETREAT
            self.app.x, self.app.y = (x + .5) * TILE, (y + .5) * TILE

    def after_battle(self):
        """Back in the tunnels: play the scene the fight led to, if there is one."""
        scene, self.aftermath = self.aftermath, None
        if scene == "gang":
            self._gang_beaten()
        elif scene == "boss":
            self._boss_beaten()

    def _fight(self, kind):
        self.pending = kind
        self.app._begin_battle(time.monotonic())

    # --- scenes -----------------------------------------------------------------------------------------------
    def say(self, *lines, then=None):
        """Show (speaker, text) lines. Lines for Temur are dropped while Temur is elsewhere."""
        a = self.app
        a.keys.clear()
        a.held_direction = None
        a.canvas.itemconfigure(a.interaction_hint, state="hidden")
        lines = [DialogueLine(*line) for line in lines if line[0] != "Temur" or self.with_temur()]
        a.dialogue.show(lines, on_complete=then)

    def in_scene(self):
        """Something is waiting for the last line here, so the talk can't be waved away."""
        return self.inside and self.app.dialogue.scripted

    def shake(self, sound=None, volume=.6):
        a = self.app
        a.shalehorn_shake_started = time.monotonic()
        a._update_shalehorn_shake(a.shalehorn_shake_started)
        if sound is not None:
            a._play_sfx(sound, volume=volume)

    def notice_foul_water(self):
        """In the gallery above, the first time the party walks out along it."""
        self.record("seen")
        self.say(("", "The channel is thick and brown, and it smells like a boot."),
                 ("Temur", "The spring doesn't run like that. I grew up on it."),
                 ("Retri", "It's clear up by the white stone. Whatever's wrong is further down."),
                 ("", "Past the weir, by the basin, someone has forced the grate off an old stair."))
        self.app._update_world()

    def arrived(self):
        """At the foot of the stair. The first time, look down the channel before moving off."""
        if self.progress["landing"]:
            return
        a, here = self.app, self.app.world_camera
        ahead = a._center_camera((LOOK_AHEAD[0] + .5) * TILE, (LOOK_AHEAD[1] + .5) * TILE)

        def look():
            self.record("seen", "landing")
            a._play_music(a._area_music(), out_ms=1500, fade_ms=2600)
            self._pan_to(ahead, OUT_SECONDS, talk)

        def talk():
            self.say(("", "Below the grate the water is black and slow, with a skin on it."),
                     ("Temur", "Hear that? A channel this size should roar."),
                     ("Retri", "It's hardly moving. Something has it shut."),
                     ("", "A whip cracks. Three toads haul a raft of ore under the arch, all in step."),
                     ("Temur", "That tunnel runs right under the mill. They used to bring grain through there."),
                     then=lambda: self._pan_to(here, BACK_SECONDS, self._end_pan))
        self._pan_to(here, HOLD_SECONDS, look)

    def _pan_to(self, goal, seconds, then):
        a = self.app
        a.screen = "waterway_scene"
        a.keys.clear()
        a.held_direction = None
        a.canvas.itemconfigure(a.interaction_hint, state="hidden")
        self.camera = a.world_camera
        self.pan = [time.monotonic(), seconds, self.camera, goal, then]

    def _end_pan(self):
        self.camera = None
        self.app._update_world()

    def hurry_scene(self):
        """The player pressed on: finish this move of the camera."""
        if self.pan is not None:
            self.pan[1] = 0

    def update_scene(self, now):
        self.animate(now)
        if self.pan is None:
            return
        a, (started, seconds, start, goal, then) = self.app, self.pan
        progress = min(1, max(0, (now - started) / seconds)) if seconds else 1
        ease = progress * progress * (3 - 2 * progress)
        camera = tuple(round((p + (q - p) * ease) * self.scale) / self.scale for p, q in zip(start, goal))
        if camera != self.camera:
            self.camera = camera
            a._update_world()
        if progress == 1:
            self.pan = None
            a.screen = "game"
            a.next_step_at = now
            then()

    def on_step(self, tile):
        """Start whatever this step walks into. True if it did."""
        p = self.progress
        if not p["gang"] and M.zone(tile)[0] == "The Cooperage" and tile[0] >= M.GANG_LINE:
            self._meet_gang()
            return True
        if not p["boss"] and tile[1] >= M.SUMP_LINE:
            self._meet_sumpmaw()
            return True
        return False

    def _look_at(self, tile):
        a = self.app
        a.direction = facing((a.x, a.y), ((tile[0] + .5) * TILE, (tile[1] + .5) * TILE), a.direction)
        a.walk_frame = 0
        a._update_world()

    def _gang_portraits(self, defeated=False):
        captain = "vetch-defeated" if defeated else "vetch"
        for name, key in (("Vetch", captain), ("Knuck", "dreg0"), ("Louse", "dreg1")):
            portrait = self.cast_dir / f"{key}.png"
            if portrait.is_file():
                self.app.dialogue.register_portrait(name, portrait)

    def _meet_gang(self):
        self._gang_portraits()
        self._look_at(M.VETCH)
        self.say(("", "An orange sash hangs over a bunk. A man in moss green tips a pail of slag into the channel."),
                 ("Vetch", "Shop's shut. Buy your water up top, same as everybody."),
                 ("Retri", "You live down here. Why foul your own water?"),
                 ("Vetch", "We keep a clean cistern. Windehus pays four gold a barrel."),
                 ("Temur", "My father drinks from that well."),
                 ("Knuck", "Louse, you said nobody could get past that gate."),
                 ("Louse", "I said nobody could get past it quiet, Knuck. I heard 'em."),
                 ("", "Louse lashes a toad. A red spark jumps from his clasp to its eyes."),
                 ("Retri", "Let it go. You've got the whole river hauling for you."),
                 ("Vetch", "Four gold... Make it eight. And take their packs."),
                 then=lambda: self._fight("gang"))

    def _gang_beaten(self):
        self._gang_portraits(defeated=True)
        self._look_at(M.VETCH)
        self.say(("Vetch", "Enough! Take the crank. Take it!"),
                 ("", item_gain_text("Sluice Crank")),
                 ("Retri", "Where did you get those red chips?"),
                 ("Vetch", "Miles upriver, where our freight run starts. We took the red stone there."),
                 ("Vetch", "A chip for each whip. One crack and every toad in the tunnels pulls for us."),
                 ("Temur", "And who pulls your strings, Vetch?"),
                 ("Vetch", "Before the stone, I'd split a silver six ways. Now I count the coins in my boys' pockets while they sleep."),
                 ("Knuck", "We know, Cap. Took to sleeping on our purses."),
                 ("", "His hand closes around the glowing clasp."),
                 ("Vetch", "Take the whole run. Just let me keep my chip. And stay out of the sump."),
                 ("Retri", "What's down there?"),
                 ("Vetch", "A toad. Fist-sized when we moved in. We fed it scraps."),
                 ("Vetch", "Then one of my boys fed it a chip off the stone, to make it pull for us. It didn't pull. It grew."),
                 ("Vetch", "Now it fills the drain. The last man who tried the whip on it never came back."),
                 ("", "The Dregs kick the barrels aside and bolt. The tow ropes fall slack."),
                 then=self._gang_gone)

    def _gang_gone(self):
        self.record("gang")
        self.sync()
        self.app._update_world()
        floor = M.floor()
        Departure(self.app, (("Vetch", M.VETCH), ("Dreg0", M.DREGS[0]), ("Dreg1", M.DREGS[1])),
                  lambda tile: tile in floor and not self.blocked(tile), seconds=.09)

    def _meet_sumpmaw(self):
        c = self.app.canvas
        self._look_at(M.SUMPMAW)
        self.shake(self.rumble)

        def wake():
            c.itemconfigure(self.items["sumpmaw"], image=self.eyes[2])
            self.shake(self.rumble, .8)
            self.say(("Temur", "Retri. The mud's looking at us."), ("Retri", "That's what's blocking the drain."),
                     ("", "Sumpmaw drags itself up out of the pool."), then=lambda: self._fight("boss"))
        c.itemconfigure(self.items["sumpmaw"], image=self.eyes[1])
        self.say(("", "The bank of silt in the middle of the pool opens one yellow eye."), then=wake)

    def _boss_beaten(self):
        self.record("boss")
        self.sync()
        self.shake(self.rumble)
        self.say(("", "Sumpmaw folds up with a long wet sigh and slides under. The pool drops a hand's width."),
                 ("", "Something small washes up at the edge: a chip of red glass. Its glow gutters, and goes out."),
                 ("Temur", "The same red as Vetch's clasp. Whatever it was calling to, it's still out there."),
                 *((("", "Temur folds the dead chip into a scrap of rubbing paper and puts it in his satchel."),)
                   if self.with_temur() else ()),
                 ("Retri", "There's the main sluice. On the far side."))
        self.app._update_world()

    # --- what the party can press ------------------------------------------------------------------------------
    def hint(self, tile):
        p = self.progress
        if tile in M.BUNK_DOOR and not self.bunks_open:
            return "OPEN" if p["gang"] else "INSPECT"
        if tile in M.BEDS:
            return "REST"
        if tile in M.SHRINES:
            return "SAVE"
        for name, spot in M.WHEELS.items():
            if tile == spot and name not in p["wheels"]:
                return "TURN" if name != "east" or p["gang"] else "INSPECT"
        if tile == M.LADDER:
            return "CLIMB"
        if tile == M.HATCH:
            return "CLIMB" if p["hatch"] else "INSPECT"
        if tile in M.NOTES.values() or self.blocked(tile) and tile not in (M.VETCH, *M.DREGS):
            return "INSPECT"
        return None

    def interact(self):
        """Use whatever the party is facing. True if there was something."""
        a, tile, p = self.app, self.app._facing_tile(), self.progress
        if tile in M.BUNK_DOOR and not self.bunks_open:
            if p["gang"]:
                self.bunks_open = True
                self.sync()
                a._update_world()
            else:
                self.say(("Retri", "The Dregs have this place locked up tight."))
        elif tile in M.BEDS:
            a.bunk_rest = BunkRest(self, sorted(M.BEDS).index(tile))
        elif tile in M.SHRINES:
            a._open_save_slots("save")
        elif tile in M.CHESTS:
            self._open_chest(tile)
        elif tile in M.WHEELS.values():
            self._turn(next(name for name, spot in M.WHEELS.items() if spot == tile))
        elif tile in M.NOTES.values():
            self._read(next(name for name, spot in M.NOTES.items() if spot == tile))
        elif tile == M.LADDER:
            self._climb()
        elif tile == M.HATCH:
            if p["hatch"]:
                self._move((M.LADDER[0], M.LADDER[1] + 1), "down")
            else:
                self.say(("Retri", "A shaft, straight down. It's bolted from below."))
        elif tile in M.gate_tiles() and not self.open():
            self.say(("Retri", "Solid iron. It must lift from somewhere else."))
        elif tile in M.BARRICADE and not p["gang"]:
            self.say(("Retri", "Barrels, wedged tight from the other side. Someone doesn't want visitors."))
        else:
            return False
        return True

    def _open_chest(self, tile):
        a, (key, rewards) = self.app, M.CHESTS[tile]
        if key in self.progress["chests"]:
            self.say(("", "The chest is empty."))
            return
        rewards = arms.with_find(a, key, rewards)
        for item, count in rewards:
            a._receive_loot(item, count)
        self.record(chests=key)
        self.sync()
        self.say(("", "  ·  ".join(item_gain_text(loot_name(item), count) for item, count in rewards)))

    def _read(self, name):
        first = name not in self.progress["notes"]
        self.record(notes=name)
        if name == "barrels":
            self.say(("", "A price is chalked on every lid. WINDEHUS SPRING WATER, FOUR GOLD."),
                     ("", "A freight stamp under the chalk reads ORE IN / MILL TIMBER OUT. An orange knot seals each barrel."),
                     *((("Retri", "Clean water. They're selling the town its own spring."),) if first else ()))
        elif name == "tally":
            self.say(("", "The Dregs' ledger lists the same run every week. Ore and dye into Windehus. Timber and tools back out."),
                     ("", "The crew's share dwindles down the page. Beside the first cut, a red thumbprint and the words STONE TAKEN."),
                     ("", "\"Keep both sluices shut. No flow, foul well. Foul well, good week.\" It's signed V."),
                     *((("Temur", "There's a second wheel, then. East of the channel."),) if first else ()))
        else:
            self.say(("", "Split tow ropes and broken whips lie in the water. A note hangs over a bucket of fish heads."),
                     ("", "\"Feed it Tuesdays.\" Someone has crossed out Tuesdays and written \"daily\"."),
                     *((("Retri", "Feed what?"),) if first else ()))

    def _climb(self):
        a = self.app
        if self.progress["hatch"]:
            self._move((M.HATCH[0], M.HATCH[1] + 1), "down")
            return
        self.record("hatch")
        a._play_sfx(self.scrape, volume=.4)
        self.say(("Retri", "The bolt's on this side. That's the landing up there."),
                 then=lambda: (self.sync(), self._move((M.HATCH[0], M.HATCH[1] + 1), "down")))

    def _turn(self, name):
        p = self.progress
        if name in p["wheels"]:
            self.say(("", "It won't turn any further."))
            return
        if name == "east" and not p["gang"]:
            self.say(("Retri", "The spindle's bare. Somebody has walked off with the crank."))
            return
        self.record(wheels=name)
        self.turning = name, time.monotonic()
        self.shake(self.scrape, .5)
        if name == "main":
            self.record("clear")
            self.say(("", "The main sluice drags open. For a moment nothing happens."), then=self._run_clean)
        elif self.open():
            self.say(("", "The wheel turns a full round. North along the channel, iron grinds up out of the water."),
                     ("Retri", "Both gates. We can follow it down."), then=self._raise_gates)
        else:
            self.say(("", "The wheel fights every inch, then gives. Something shifts out in the channel."),
                     ("Retri", "That's one. The gates are still holding."))
            self.app._update_world()

    def _raise_gates(self):
        self.sync()
        self.shake(self.rumble)
        self.app._update_world()

    def _run_clean(self):
        a = self.app
        self.refresh_water()
        self.shake(self.rumble, .8)
        a._update_world()
        a._play_music(a._area_music(), out_ms=900, fade_ms=2200)
        self.say(("", "Then cold water comes down the long channel all at once, and takes the brown with it."),
                 ("Temur", "That's it. That's the spring."),
                 ("Retri", "Let's see them sell a barrel now."))

    # --- every frame -----------------------------------------------------------------------------------------------
    def animate(self, now):
        super().animate(now)
        if self.turning is not None:
            name, started = self.turning
            frame = int((now - started) / TURN_SECONDS * TURN_FRAMES)
            if frame >= TURN_FRAMES:
                self.turning, frame = None, 0
            self.app.canvas.itemconfigure(self.items["wheel", name], image=self.scaled(f"wheel-{max(0, frame) % 4}"))
