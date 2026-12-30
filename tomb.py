"""The Keepers' Tomb: the visit. The map, the seals' answers and every word on its walls are in
tomb_map.py; seal.py is the puzzle at each door.

What happens, in the order the map lets it:
    the mourners' room, and the keepers' door: keepers_door.py
    the porch          Temur knows teaching stones when he sees them: a rubbing of each teaches a glyph
    the porch seal     over it, who lies here. Set the sockets to match and it parts down its seam
    the gallery        the keepers' niches (Odra's says what she said at the end), the great mural,
                       the wings: the scriptorium and the hall of the waking, a stone in each
    the gallery seal   what the keepers did, to whom, and how it ended
    the singers' hall  the law, the keeper they turned their backs on, and the struck niche: Veskar
    the singers' seal  the law
    the undercroft     the Red Night in four panels, and where to look for the last answer
    the vault seal     Odra's words
    odra's vault       her testament. From here, the way on is upriver after the Dregs

Progress is app.cave_story["tomb"]. The party counts as in town in here, like the towpath below it.
What the keepers left on guard walks everywhere past the door.
"""
import time

import arms
from consumables import item_gain_text
from dialogue import DialogueLine
from loot import loot_name
from item_slots import hold_up, put_down
import keepers_door
import odras_flute
import river_key
from seal import SealPuzzle
from spillway import TILE, Underground
import tomb_map as M
from towpath import upriver_objective

TAG = "tomb"
PALLBEARER_FLAG = "pallbearer_defeated"
WAKE_SECONDS = 1.9
WAKE_FX_TAG = "tomb_wake_fx"
LAMP_MS = (170, 210, 160, 200)
OPEN_SECONDS = 1.5

# The walls' faces, as the tile the party faces from the floor in front of them.
NICHE_FACES = {(x, y - 1): name for (x, y), (name, _) in M.NICHES.items()}
MURAL_FACES = {(x, y - 1): key for key, (tiles, _) in M.MURALS.items() for x, y in tiles}
STRUCK_FACE = frozenset((x, y - 1) for x, y in M.STRUCK_NICHE)
RIVER_FACE = frozenset((x, y - 1) for x, y in M.RIVER_DOOR)     # shut; and once it is open, the way through
SEAL_AT = {tile: key for key in M.SEALS for tile in M.seal_tiles(key)}
STONE_AT = dict(M.STELES)
CHEST_AT = dict(M.CHESTS)


class Tomb(Underground):
    title, tag, map = "The Keepers' Tomb", TAG, M

    def __init__(self, app, assets, scale):
        self.lamp_images = None
        super().__init__(app, assets / "tomb", scale, self._lamps, size=(M.WIDTH, M.HEIGHT), floor=M.floor(),
                         strips=(), lamps=(*M.LAMPS, *M.DOOR_LAMPS))
        self.rumble = assets / "audio" / "selvar-rumble.wav"
        self.items = {}
        self.opening = None            # [seal key, when it started, frame shown]
        self.awakening = None          # [when started, frame shown] while Odra's sarcophagus splits open
        self.boss_pending = False
        self.boss_just_beaten = False
        self.puzzle = None
        self.door = keepers_door.KeepersDoor(self)

    def _lamps(self):
        if self.lamp_images is None:
            self.lamp_images = [self.scaled(f"lamp-{frame}") for frame in range(len(LAMP_MS))]
        return self.lamp_images, LAMP_MS

    # --- progress ------------------------------------------------------------------------------------
    @property
    def progress(self):
        """What the party has done here. Read this freely; change it through record()."""
        progress = self.app.cave_story.get("tomb") or M.fresh_progress()
        if any(flag not in progress for flag in M.DOOR_FLAGS):      # from before the mourners' room was built
            progress.update(M.upgraded(progress))
        return progress

    def record(self, *flags, **found):
        progress = self.app.cave_story.setdefault("tomb", M.fresh_progress())
        progress.update(M.upgraded(progress))
        for flag in flags:
            progress[flag] = True
        for key, value in found.items():
            if value not in progress[key]:
                progress[key].append(value)

    def known(self):
        """The words Retri can read, in the order the seals' sockets turn through them."""
        words = set(self.progress["words"])
        return [word for word in M.WORDS if word in words]

    def is_open(self, key):
        return key in self.progress["seals"]

    def walkable(self, px, py):
        tile = int(px // TILE), int(py // TILE)
        if tile not in self.floor or self.door.blocks(tile):
            return False
        key = SEAL_AT.get(tile)
        return key is None or self.is_open(key)

    def location(self):
        return f"Keepers' Tomb \u00b7 {M.room(self.app._world_tile())}"

    def objective(self):
        p = self.progress
        if p["done"] and self.app.cave_story.get(PALLBEARER_FLAG):
            return upriver_objective(self.app.cave_story)
        if self.is_open("vault"):
            return "Find the first keeper"
        if not self.door.awake():
            return "Feel your way up the hall" if self.app._world_tile()[1] < M.DOOR[1] else "Go in by the keepers' door"
        return f"Open the keepers' seals ({len(p['seals'])} of {len(M.SEALS)})"

    def with_temur(self):
        return any(person["name"] == "Temur" for person in self.app.party)

    # --- coming and going ------------------------------------------------------------------------------
    def enter(self):
        """Up the stair from the towpath, into the mourners' room."""
        self.door.before()
        self.arrive(*M.ARRIVAL, "up")
        self.door.after()

    def arrive(self, x, y, direction):
        if not self.door.awake() and y < M.DOOR[1]:             # past the door already: picked up there, or up from the city
            self.record("woken")
        super().arrive(x, y, direction)

    def on_step(self, tile):
        return self.door.on_step(tile)

    def exit_at(self, tile):
        return tile in M.WAY_OUT or tile in RIVER_FACE and self.river_open

    # --- the river door -----------------------------------------------------------------------------------
    @property
    def river_open(self):
        return bool(self.app.cave_story.get(river_key.DOOR))

    def finish_battle(self, model, outcome):
        """Record The Pallbearer's defeat when the vault boss fight ends."""
        if self.boss_pending:
            self.boss_pending = False
            if outcome == "victory":
                # What Odra was buried with: her flute, and the key to the river door. The way on needs them both.
                self.app.cave_story.update({PALLBEARER_FLAG: True, odras_flute.FLAG: True, river_key.FLAG: True})
                self.boss_just_beaten = True

    def after_battle(self):
        if self.boss_just_beaten:
            self.boss_just_beaten = False
            shut = self.door.shut()
            self.door.open_up()
            self.sync()
            self.app._update_world()
            self.say(("", "The split stone settles back into stillness. Odra's little blue lamp burns softly on."),
                     ("Temur", "It was guarding her—or whatever was left awake inside it."),
                     *((keepers_door.HE_IS_DOWN,) if shut else ()),
                     *odras_flute.FOUND, then=self._take_flute)

    def _take_flute(self):
        hold_up(self.app, odras_flute.NAME)
        self.say(odras_flute.received(odras_flute.NAME), then=lambda: (put_down(self.app), self.say(*river_key.FOUND, then=self._take_key)))

    def _take_key(self):
        hold_up(self.app, river_key.NAME)
        self.say(odras_flute.received(f"the {river_key.NAME}"), then=lambda: put_down(self.app))

    def _river_door(self):
        if not river_key.held(self.app.cave_story):
            self.say(("", "A low stone door in the vault's back wall, sealed with two glyphs Retri has never seen."),
                     ("", "Cold air moves round its edges. Between the glyphs is a slot, about as big as a thumb."),
                     ("Temur", "Not one of the stones out there taught those. Somebody in here had the key to it, once."),
                     ("Retri", "Then ask her."))
            return
        self.solved("river")

    def _river_opened(self):
        self.app.cave_story.update({river_key.FLAG: True, river_key.DOOR: True})
        self.sync()
        self.app._update_world()
        self.say(("", "The chip goes in as if it had never been out. Both glyphs light, and the door folds back on the dark."),
                 ("", "Behind it a stair goes down, a long way, toward the sound of water."),
                 ("Temur", "Odra's got her back to it."),
                 ("Retri", "Or she's guarding it."))

    # --- what stands here -------------------------------------------------------------------------------
    def _stand(self):
        a = self.app
        self.items.clear()

        def keep(name, image, x, y, anchor="s"):
            self.items[name] = self._image(image, x, y, anchor)
            return self.items[name]

        for (x, y), word in M.STELES.items():
            yield (y + 1) * TILE, keep(("stone", word), "", (x + .5) * TILE, (y + 1) * TILE)
        for x, y in M.PILLARS:
            yield (y + 1) * TILE, self._image(self.scaled("pillar"), x * TILE - 2, (y + 1) * TILE, "sw")
        (x, y), _ = M.SARCOPHAGUS
        yield (y + 1) * TILE, keep("sarcophagus", self.scaled("sarcophagus"), (x + 1) * TILE, (y + 1) * TILE + 2)
        (x, y), _ = M.TABLET
        yield (y + 1) * TILE, keep("tablet", self.scaled("tablet"), (x + 1) * TILE, (y + 1) * TILE)
        for (x, y), (key, _) in M.CHESTS.items():
            yield (y + 1) * TILE, keep(("chest", key), "", (x + .5) * TILE, (y + 1) * TILE)
        yield from self.door.stand()
        x, y = M.SHRINE
        item = keep("shrine", a.save_sphere_frames[0], (x + .5) * TILE, (y + 1) * TILE)
        a.canvas.addtag_withtag("save_sphere", item)
        yield (y + 1) * TILE, item

    def _place(self):
        super()._place()
        c = self.app.canvas
        for key in M.SEALS:
            x0, y0 = M.SEALS[key][0] * TILE - 6, M.SEALS[key][1] * TILE - 4
            item = self.items[("seal", key)] = self._image("", x0, y0)
            c.tag_lower(item, self.standing[0][1] if self.standing else self.app.player_item)
        x, y = M.RIVER_DOOR[0]
        item = self.items[("seal", "river")] = self._image("", x * TILE, (y - 2) * TILE)
        c.tag_lower(item, self.standing[0][1])
        self.door.place()
        self.sync()

    def render(self, camera):
        self.door.render(camera)
        super().render(camera)

    def _cover(self):
        self.door.cover()

    def animate(self, now):
        super().animate(now)
        self.door.animate(now)

    def sync(self):
        """Make everything that changes look the way the story says it should."""
        a, c, p = self.app, self.app.canvas, self.progress
        for word in M.WORDS:
            c.itemconfigure(self.items[("stone", word)],
                            image=self.scaled(f"stone-{word}-rubbed" if word in p["words"] else f"stone-{word}"))
        for key, _ in M.CHESTS.values():
            c.itemconfigure(self.items[("chest", key)], image=a.chest_images[int(key in p["chests"])])
        for key in M.SEALS:
            item = self.items[("seal", key)]
            if self.opening and self.opening[0] == key:
                continue
            if self.is_open(key):
                c.itemconfigure(item, state="hidden", image="")
            else:
                c.itemconfigure(item, state="normal", image=self.scaled(f"seal-{key}-0"))
        c.itemconfigure(self.items[("seal", "river")], image=self.scaled("seal-river-4") if self.river_open else "")
        if "sarcophagus" in self.items and not self.awakening:
            c.itemconfigure(self.items["sarcophagus"], image=self.scaled("sarcophagus"))
        self.door.sync()

    def leave(self):
        super().leave()
        self.app.canvas.delete(WAKE_FX_TAG)
        self.app.dialogue_actors.pop("fenn", None)
        self.items.clear()
        self.door.clear()
        self.opening = None
        self.awakening = None

    # --- talk ---------------------------------------------------------------------------------------------
    def say(self, *lines, then=None):
        """Show (speaker, text) lines, without those of anybody who is elsewhere."""
        a = self.app
        a.keys.clear()
        a.held_direction = None
        a.canvas.itemconfigure(a.interaction_hint, state="hidden")
        a.dialogue.show([DialogueLine(*line) for line in keepers_door.spoken(self, lines)], on_complete=then)

    def _first(self, name):
        """True the first time something is read, and remembers it."""
        first = name not in self.progress["read"]
        self.record(read=name)
        return first

    # --- what the party can press ---------------------------------------------------------------------------
    def hint(self, tile):
        if tile in M.SHRINES:
            return "SAVE"
        if self.door.hint(tile):
            return self.door.hint(tile)
        if tile in STONE_AT:
            return "READ" if STONE_AT[tile] in self.progress["words"] else "RUB"
        if tile in SEAL_AT and not self.is_open(SEAL_AT[tile]):
            return "SEAL"
        if tile in CHEST_AT:
            return None if CHEST_AT[tile][0] in self.progress["chests"] else "OPEN"
        if tile in RIVER_FACE:
            return None if self.river_open else "UNLOCK" if river_key.held(self.app.cave_story) else "READ"
        if (tile in NICHE_FACES or tile in MURAL_FACES or tile in STRUCK_FACE
                or tile in M.SARCOPHAGUS or tile in M.TABLET):
            return "READ"
        return None

    def interact(self):
        """Use whatever the party is facing. True if there was something."""
        a, tile = self.app, self.app._facing_tile()
        if tile in M.SHRINES:
            a._open_save_slots("save")
        elif self.door.interact(tile):
            pass
        elif tile in STONE_AT:
            self._rub(STONE_AT[tile])
        elif tile in SEAL_AT and not self.is_open(SEAL_AT[tile]):
            self._at_seal(SEAL_AT[tile])
        elif tile in CHEST_AT:
            self._open_chest(tile)
        elif tile in NICHE_FACES:
            self._niche(NICHE_FACES[tile])
        elif tile in MURAL_FACES:
            self._mural(MURAL_FACES[tile])
        elif tile in STRUCK_FACE:
            self._struck()
        elif tile in RIVER_FACE and not self.river_open:
            self._river_door()
        elif tile in M.SARCOPHAGUS:
            self._odra()
        elif tile in M.TABLET:
            first = self._first("tablet")
            self.say(("", "A tablet on a trestle, its verse half cut. The chisel still lies in the groove where the keeper stopped."),
                     *((("Temur", "Every rack in here is verses. Hundreds of them."),
                        ("Retri", "Of one song?"),
                        ("Temur", "One song. They cut it into stone so it would go on singing after they'd stopped.")) if first else ()))
        else:
            return False
        return True

    # --- the teaching stones ---------------------------------------------------------------------------------
    def _rub(self, word):
        meaning = M.WORDS[word]
        if word in self.progress["words"]:
            self.say(("Retri", f"I've rubbed this one. The glyph is {word.upper()}: \"{meaning}\"."))
            return
        first = not self.progress["words"]
        self.record(words=word)
        self.sync()
        lines = []
        if first:
            lines += [("Temur", "A teaching stone. Apprentices learned the old hand from these."),
                      ("Temur", "Rub it. Take the charcoal. Next to the others it'll read plain enough.")]
        lines += [("", "Temur's charcoal takes a clean rubbing. The cut glyph answers with a little blue light."),
                  ("", f"Glyph learned: {word.upper()}, \"{meaning}\".  ({len(self.progress['words'])} of {len(M.WORDS)})")]
        if word == "granina":
            lines += [("Retri", "Granina. That's its name, isn't it? The mountain's."),
                      ("Temur", "Cut on a teaching stone, so apprentices would know it. They weren't afraid to say it.")]
        elif word == "veska":
            lines += [("Retri", "Veska. \"Cut.\""),
                      ("Temur", "The cutter. That's what they wrote to every roost. They took his name and left him what he did.") if self._read_the_ledger() else
                      ("Temur", "Veskar's not a quarry word, then. It's 'the cutter'. They took his name and left him what he did.")]
        self.say(*lines)

    # --- the seals ------------------------------------------------------------------------------------------------
    def _knows_some(self):
        """Whether Retri has rubbed the workings' stones for either word the two places share."""
        rubbed = (self.app.cave_story.get("workings") or {}).get("rubbings") or ()
        return "r1" in rubbed or "r6" in rubbed

    def _at_seal(self, key):
        if not self.known():
            self.say(("", "A slab of pale stone fills the doorway. Empty sockets are cut across it, waiting for glyphs."),
                     ("Retri", "I know a few of these from the seam. Not enough.") if self._knows_some() else
                     ("Retri", "I can't read the old hand. Not a stroke of it."),
                     ("Temur", "Those stones by the walls. Take a rubbing of each and you'll learn them."))
            return
        self.open_puzzle(key)

    def open_puzzle(self, key):
        self.puzzle = SealPuzzle(self.app, self, key)

    def solved(self, key):
        """The puzzle reports the seal answered: part it, then let them through."""
        a = self.app
        self.puzzle = None
        a.screen = "level_scene"
        a.keys.clear()
        a.held_direction = None
        a.canvas.itemconfigure(a.interaction_hint, state="hidden")
        self.opening = [key, time.monotonic(), 0]
        a.shalehorn_shake_started = time.monotonic()
        a._update_shalehorn_shake(a.shalehorn_shake_started)
        a._play_sfx(self.rumble, volume=.6)

    # What the door is asking them (Caldrona_Lite's level_choice).
    choice = property(lambda self: self.door.choice)

    def select(self, choice):
        self.door.select(choice)

    def choose(self):
        self.door.choose()

    def decline(self):
        self.door.decline()

    def hurry_scene(self):
        self.door.hurry_scene()
        if self.opening:
            self.opening[1] -= OPEN_SECONDS + 1     # and a little more, past any rounding
        if self.awakening:
            self.awakening[0] -= WAKE_SECONDS + 1

    def _wake_pallbearer(self):
        """Rumble and split Odra's sarcophagus open, revealing amber light & stone hands before combat."""
        a = self.app
        a._update_world()
        a.screen = "level_scene"
        a.keys.clear()
        a.held_direction = None
        a.canvas.itemconfigure(a.interaction_hint, state="hidden")
        now = time.monotonic()
        self.awakening = [now, -1]
        a.shalehorn_shake_started = now
        a._update_shalehorn_shake(now)
        a._play_sfx(self.rumble, volume=.65)

    def _update_awakening(self, now):
        a, c = self.app, self.app.canvas
        started, shown = self.awakening
        elapsed = now - started
        frame = int(elapsed / WAKE_SECONDS * 5)
        item = self.items.get("sarcophagus")
        if frame < 5:
            if frame != shown and item is not None:
                self.awakening[1] = frame
                c.itemconfigure(item, image=self.scaled(f"sarcophagus-awake-{frame}"))
            c.delete(WAKE_FX_TAG)
            if item is not None and frame >= 1:
                cx, bot = c.coords(item)
                for i in range(6 + frame * 2):
                    spread = (i - 3 - frame) * (6 * self.scale / 3)
                    rise = ((elapsed * 44 + i * 11) % 36) * (self.scale / 2)
                    col = "#ffe680" if i % 2 == 0 else "#d88a32"
                    sz = 3 if frame >= 3 and i % 3 == 0 else 2
                    c.create_rectangle(cx + spread - sz, bot - 16 * self.scale - rise - sz,
                                       cx + spread + sz, bot - 16 * self.scale - rise + sz,
                                       fill=col, outline="", tags=WAKE_FX_TAG)
            return
        self.awakening = None
        c.delete(WAKE_FX_TAG)
        self.boss_pending = True
        a._begin_battle(now)

    def update_scene(self, now):
        self.animate(now)
        if self.door.reel is not None:
            self.door.update_scene(now)
            return
        if self.awakening:
            self._update_awakening(now)
            return
        if not self.opening:
            return
        key, started, shown = self.opening
        frame = int((now - started) / OPEN_SECONDS * 5)
        item = self.items.get(("seal", key))
        if frame < 5:
            if frame != shown and item is not None:
                self.opening[2] = frame
                self.app.canvas.itemconfigure(item, image=self.scaled(f"seal-{key}-{frame}"))
            return
        self.opening = None
        a = self.app
        a.screen = "game"
        a.next_step_at = now
        if key == "river":
            self._river_opened()
            return
        self.record(seals=key)
        self.sync()
        a._update_world()
        lines = [("", "The seam blazes blue. The slab parts down the middle and grinds back into the walls.")]
        if key == "porch":
            lines += [("Temur", "It read them. It actually read them."),
                      ("Retri", "Then the rest will too. Come on.")]
        elif key == "vault":
            lines += [("", "Beyond, a small vault. Brass rings set in the floor, and a tomb at their heart.")]
        self.say(*lines)

    # --- the walls ----------------------------------------------------------------------------------------------
    def _niche(self, name):
        if name == "the stone":
            first = self._first("niche:the stone")
            self.say(("", "A niche with no name. Someone has left a glass ball in it, blue, the size of a plum. It's cold and dark."),
                     *((("Temur", "A Call Stone. A blue one, gone out."),
                        ("Retri", "What was it calling?"),
                        ("Temur", "The song, I think. Out to the markers on the river, so they'd all hear it.")) if first else ()))
            return
        self._first(f"niche:{name}")
        epitaph = M.NICHES[next(tile for tile, (n, _) in M.NICHES.items() if n == name)][1]
        self.say(*(("", line) for line in epitaph),
                 *((("Temur", "Sleep, mountain. We keep the song. That's how every tablet I've ever logged ends."),)
                   if name == "Odra" and self.with_temur() else ()))

    def _mural(self, key):
        first = self._first(key)
        lines = [("", line) for line in M.MURALS[key][1]]
        if first and key == "waking":
            lines += ([("Temur", "The Red Night. So this is what they put the lamps out for."),
                       ("Retri", "And nobody told the roosts why.")] if self._read_the_ledger() else
                      [("Temur", "The Red Night. Father told it as a children's story. The night the river ran red."),
                       ("Retri", "Doesn't look like a children's story.")])
        elif first and key == "carry":
            lines += [("Temur", "An enchanter, walking with the keepers. That's a Call Stone in her hands. A blue one.")]
        elif first and key == "night4":
            lines += [("Retri", "Her niche. Up in the gallery, the first one on the left.")]
        self.say(*lines)

    def _read_the_ledger(self):
        """Whether the last page of the couriers' ledger, up on the Drovers' Road, has told them of him already."""
        return bool((self.app.cave_story.get("drovers") or {}).get("ledger"))

    def _struck(self):
        first = self._first("struck")
        self.say(("", "A niche whose name has been cut away, stroke by stroke. A newer hand has scratched one word under it."),
                 ("", "VESKAR."),
                 *((("Temur", "Veskar. He had a niche here, the same as the rest of them.") if self._read_the_ledger() else
                    ("Temur", "Veskar... like the cuts. It was a keeper."),
                    ("", "Below, small and careful: HE CUT THE FIRST VERSE TO HEAR ITS ANSWER. THE RED NIGHT WAS ITS ANSWER."),
                    ("Retri", "So whoever's cutting the tablets now knows exactly what they're doing."),
                    ("Temur", "Or they're doing it for the same reason he did.")) if first else ()))

    def _odra(self):
        first = not self.progress["done"]
        self.record("done", read="sarcophagus")
        lines = [("", "Odra lies carved on her lid, her hands folded round a little lamp. Words run round the edge."),
                 ("", "\"Granina is not a beast and not a god. It is the mountain, dreaming.\""),
                 ("", "\"While the song is whole it dreams of the river and the spring. Cut the song, and it dreams of us.\""),
                 ("", "\"Keepers who come after: we did not make it sleep. We asked it to. Ask kindly.\"")]
        if first:
            lines += [("Temur", "Ask kindly. I did. Averil just asked louder."),
                      ("Seren", "Averil shouted. It isn't the same."),
                      ("Retri", "Then how did she ask?")] if self.app.cave_story.get("glade_truth") else [
                      ("Temur", "Someone's cutting verses all the way from the dig to the river."),
                      ("Retri", "And there's a red stone upriver with its voice in it. That isn't asking."),
                      ("Temur", "No. That's shouting in its ear."),
                      ("Retri", "Then we find the stone before it wakes up. The Dregs went upriver. So do we.")]
        if not self.app.cave_story.get(PALLBEARER_FLAG):
            lines += [("", "Under Odra's words, something shifts. Stone grinds on stone."),
                      ("Temur", "Wait—that's not the river door."),
                      *((("Retri", "No. It's got four feet. Temur, I think you two have met."),) if self.progress["walked"] and self.with_temur() else ())]
            self.say(*lines, then=self._wake_pallbearer)
        else:
            self.say(*lines, then=self.app._update_world)

    # --- chests --------------------------------------------------------------------------------------------------
    def _open_chest(self, tile):
        a, (key, rewards) = self.app, CHEST_AT[tile]
        if key in self.progress["chests"]:
            self.say(("", "The chest is empty."))
            return
        rewards = arms.with_find(a, key, rewards)
        for item, count in rewards:
            a._receive_loot(item, count)
        self.record(chests=key)
        self.sync()
        self.say(("", "  \u00b7  ".join(item_gain_text(loot_name(item), count) for item, count in rewards)))
