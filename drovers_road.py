"""The Drovers' Road: the visit. Where everything stands is in drovers_map.py, and what the birds are for is in roost.py.

What happens, going west:
    First Roost        two Rustlers in the sheepfold have the winch's handle in their fire. With it back on, the lamp goes
                       up on one end of the chain, and the middle of the Drover Bridge comes down on the other
    Bridge Roost       three call bells, rung in the order the waystones give them. Something on the tops answers, the
                       bolts lift, and the lamp throws its light up the pass
    the tops           the Dregs are asleep, and the corral's chain ends at the Drover's boot. The light comes in by the
                       Order's old mirror, and five more will turn it into Last Roost's burning-glass
    Last Roost         the birds see the lamp, and go home. The Drover is on the other end of the chain. After him, the
                       tower's door is open, and there is the ledger the Order's riders signed

A scene is a Reel: a list of (when, how long, what), and `what` is told how far through its time it is, 0 to 1. Whoever
moves about in one is a Mover, drawn among the party by where their feet are.

Progress is app.cave_story["drovers"] (drovers_map.fresh_progress); which towers are lit is roost.py's to remember.
"""
from math import hypot
import time
import tkinter as tk

import arms
import brothers
from consumables import item_gain_text
from dialogue import DialogueLine
import drovers_map as M
import field_grass
from item_slots import hold_up, put_down
from loot import loot_name
import riding
import roost
from spillway import TILE, Underground
from towpath import upriver_objective

TAG = "drovers"
FIELD_DOORSTEP, RESUME = (3, 18), M.RESUME
BUTTON, ADMIRAL, DROVER = "Button", "Admiral", "Ragwort"
BURR, TICK = (name for name, *_ in M.RUSTLERS)
PIM, MIDGE = "Pim", "Midge"
HANDLE = "winch handle"
RETREAT = {"rustlers": (70, 26), "drover": (40, 12)}           # where running away from them gets the party to
MET_AT, FACED_AT = (18, 10), (23, 10)                          # where the party stands to face him, and where he pulls up
LAST_STAND = 34                                                # once the birds are out, coming this far west finds him
BUTTON_WAITS = (6, 8)
FIRE_SECONDS, LAMP_SECONDS, ZED_SECONDS = .12, .16, .5
SLEEPING = (*(sheet for sheet, *_ in M.SLEEPERS), "drover")
CORRAL_BIRDS = ((27, 7.0, "right"), (30, 6.7, "down"), (33.2, 7.1, "left"), (28.6, 8.0, "right"), (34.4, 8.1, "left"), (31.4, 7.9, "down"))

COMING_IN = (
    ("", "Out of the pines the road goes on, paved, and a hundred years empty. The grass has been at it. So have the sheep."),
    ("Retri", "Three-toed tracks. And cart ruts. They came this way."),
    ("Temur", "There's a tower. I've looked at that ridge every day of my life, and I thought it was a rock."),
)
RUSTLERS = (
    (BURR, "Shut the gate, you're letting the... oh."),
    (TICK, "That's not Pim."),
    ("Retri", "You took two birds out of a pen in Windehus."),
    (BURR, "You want Ragwort. He's the drover. We're only here for the soup."),
    ("Temur", "That's a winch handle you're poking the fire with."),
    (TICK, "It's a poker. It's got a lovely reach."),
    (BURR, "Finders keepers. Come and find it."),
)
RUSTLERS_AGAIN = ((BURR, "It's them again. Mind the soup."),)
RUSTLERS_GONE = (
    ("", "They go over the back wall one after the other, and they don't stop for the soup."),
    ("", "Took back the winch handle. One end of it is still warm."),
)
WIND = (
    ("", "The handle goes on with a clank. Retri opens the cage, and holds Nessa's lantern to the wick."),
    ("Retri", "All right. Up you go."),
)
FIRST_LIT = (
    ("Temur", "One chain! The lamp goes up, and the bridge comes down. Nobody could ever cross in the dark."),
    ("Retri", "Somebody was looking after them."),
    ("", "First Roost is on the line again."),
)
CALL_RIGHT = (
    ("", "Small, great, middle. The last of it goes away up the valley, and for a while nothing happens."),
    ("", "High above the gorge, a Ramoa answers."),
    ("Temur", "That was Button. I'd know that noise anywhere. She does it at my hat."),
    ("", "Inside the tower three bolts lift, one after another. Retri takes the lantern up the stair."),
)
BRIDGE_LIT = (
    ("Retri", "There's a mirror up there. It was built to catch it."),
    ("", "Bridge Roost is on the line again."),
)
THE_TOPS = (
    ("", "The stair comes out on top of everything. The whole valley is down there, with a cloud lying in it."),
    ("", "Six Ramoa in a pen. A chain runs from the gate to a boot sticking out of a cart. The cart is snoring."),
    ("Temur", "(They're asleep. It's the middle of the day!)"),
    ("Retri", "(They were up all night stealing birds.)"),
)
BIRDS_LIFT = (("", "Six heads come up, all at once. All six of them are looking at the lamp."),)
CONFRONTED = (
    (DROVER, "Whoa! WHOA. ...Morning. Which of you lit that?"),
    ("Retri", "It was due."),
    (DROVER, "Do you know how long it takes to get six of these to lie down?"),
    ("Temur", "What do Dregs want with them, anyway?"),
    (DROVER, "There's a box going up the mountain. It doesn't like carts, and mules won't stand near it. Birds don't seem to mind."),
    ("Retri", "What's in it?"),
    (DROVER, "The man said not to ask. He said please."),
    (DROVER, "So I'll have my flock back. Hup!"),
)
CONFRONTED_AGAIN = ((DROVER, "You again. The birds and I were just getting on."),)
BEATEN = (
    (DROVER, "All right! All right. Have the birds. I never liked the birds."),
    ("", "The corral's chain is still round his boot. Button has picked up the other end of it."),
    (DROVER, "...Nice bird."),
    ("", "Button looks at him, and then at the lamp, and then at the long road down to Windehus."),
)
THEY_GO_HOME = (
    ("Temur", "Should we...?"),
    ("Retri", "She knows the way."),
    ("", "Behind them a bolt slides back. The door of Last Roost is open."),
)
LEDGER = (
    ("", "A cold stove, a kettle, a desk. On the desk, a ledger as thick as a doorstep. Every rider who came over the tops has signed it."),
    ("", "\"Two letters and a cheese, for Sunrest.\" \"Fog. Bird knew the way.\" \"Tell Nan at the Windehus roost her boy is walking.\""),
    ("Temur", "There are hundreds of them. They all say who they saw on the road."),
    ("", "The last page is in a different hand, and in a hurry. \"RED NIGHT. From the vault, to every roost.\""),
    ("", "\"One of the keepers has cut the seal, and taken what was under it. From tonight he has no name. Write VESKAR, the cutter. Do not carry for him.\""),
    ("", "\"Veskar has taken a red bird west. Shut the road. Put out the lamps behind him.\""),
)
# What they make of it, before the tomb has told them who he was, and after.
IT_WAS_SOMEBODY = (
    ("Temur", "The Red Night's a story. Father tells it with the lamp turned down."),
    ("Retri", "Whoever wrote this was in the middle of it."),
    ("Temur", "And Veskar's only what they call those cuts, down in the workings. I never thought it was a person."),
)
THAT_NIGHT = (
    ("Temur", "The one with no name on his niche. They'd struck him out before he was over the tops."),
    ("Retri", "Whoever wrote this was in the middle of it."),
)
NOBODY_SAID = (
    ("", "And under that, in the first hand again, very small: \"All out. We'll light them when somebody says.\""),
    ("Retri", "And nobody said."),
    ("Temur", "He went west. That's your road, Retri. That's the way you came."),
    ("Retri", "...Nessa ought to see this."),
)
TAKEN = (("", "Retri folds the last page along a crease that was already there."),)
BUTTON_CAME_BACK = (
    ("", "Something breathes on the back of Temur's neck. Button has come back up for them, and she has brought her friends."),
)
NOTE = (
    ("", "A note is pinned to his hat. The writing is small and very neat."),
    ("", "\"Mr. Ragwort. Six birds, steady on a slope. Please don't frighten them. With thanks.\""),
)
ASLEEP = {
    PIM: (("", "Fast asleep, with one arm round a boot that isn't his. Somebody has sewn PIM in the back of his hood."),
          (PIM, "...m'up, Tick. I'm up. Tell him I'm up...")),
    MIDGE: (("", "Flat on his back, with MIDGE scratched on his helmet. He's the biggest of them by a good way."),
            (MIDGE, "...four birds... five birds... six birds... one bird... two birds..."),
            ("Temur", "(He's counting them to get to sleep.)")),
}
STONE_LINES = {
    "I": "The Order's horn has been scratched off. Under it there's a small bell, and one stroke. Round the edge: RING THEM AS YOU MEET THEM.",
    "II": "Another of the couriers' stones. The horn is scratched off this one too. A great bell, and two strokes.",
    "III": "A middling bell, and three strokes. Somebody has sat here often enough to wear a dip in the top.",
}
IN_THE_WRONG_PLACE = {
    "birds": (("", "The light falls into the corral. Six birds look round at once. Under a blanket, somebody says, \"Five more minutes.\""),),
    "edge": (("", "The light goes over the wall and away down into the valley. Somebody's cow is going to wonder about that."),),
    "stone": (("", "The light stops on bare rock, and sits there looking pleased with itself."),),
}
CORRAL_LINES = (
    ("", "Six birds, and hay for about two of them. Button puts her head through the rails and goes through Retri's pockets."),
    ("", "The gate is chained. The chain goes off across the grass, up the side of the cart, and ends at a boot."),
    ("Temur", "(If we wake him up, there are three of them and a whip.)"),
    ("Retri", "(Nessa said they'd come home if they could see a lamp. She didn't say anything about gates.)"),
)
CORRAL_AGAIN = (("", "The chain goes from the gate to the cart, and up to a boot. The boot is snoring."),)


def ease(p):
    return p * p * (3 - 2 * p)


class Mover:
    """Somebody or something that isn't in the party and won't stand still: x and y are where a person's middle would be."""

    def __init__(self, item, x, y, look, way="down"):
        self.item, self.x, self.y, self.look, self.way = item, x, y, look, way
        self.shown, self.running, self.lift = True, False, 0
        self.stands = 0                                       # px its feet are below where a person's would be, if it is bigger
        self.picture = None
        self.last_contact = None

    def along(self, points, p):
        """Put it this far, 0 to 1, along a line of (x, y) tiles, facing the way it goes."""
        points = [((x + .5) * TILE, (y + .5) * TILE) for x, y in points]
        lengths = [hypot(bx - ax, by - ay) for (ax, ay), (bx, by) in zip(points, points[1:])]
        gone = max(0.0, min(1.0, p)) * sum(lengths)
        for (ax, ay), (bx, by), long in zip(points, points[1:], lengths):
            if gone <= long or (bx, by) == points[-1]:
                k = min(1, gone / long) if long else 1
                self.x, self.y = ax + (bx - ax) * k, ay + (by - ay) * k
                if long:
                    self.way = ("right" if bx > ax else "left") if abs(bx - ax) >= abs(by - ay) * .6 else "down" if by > ay else "up"
                return
            gone -= long


class Ray:
    """A piece of the light: its canvas item, its picture's name, where its top left dot and its foot are, and whether the
    canvas is showing it."""

    def __init__(self, item, name, x, y, picture, foot):
        self.item, self.name, self.x, self.y, self.foot = item, name, x, y, foot
        self.wide, self.high, self.shown = picture.width(), picture.height(), True


class DroversRoad(Underground):
    title, tag = M.NAME, TAG

    def __init__(self, app, assets, scale):
        super().__init__(app, assets / "drovers", scale, lambda: ((), ()), size=(M.WIDTH, M.HEIGHT), floor=M.floor(False),
                         strips=((57, 17, 63, 25), (57, 25, 63, 32), (57, 32, 63, 36)), lamps=())
        audio = assets / "audio"
        self.bells = {"small": audio / "bell-luma.wav", "middle": audio / "bell-shala.wav", "great": audio / "bell-dorma.wav"}
        self.wrong, self.catch, self.rumble = audio / "bell-dull.wav", audio / "trail-lamp.wav", audio / "selvar-rumble.wav"
        self.winding = audio / "gate-raise.wav"
        self.strips = self.boxes
        self.items, self.movers = {}, []
        for name in (DROVER, BURR, TICK, PIM, MIDGE):
            face = assets / "portraits" / "cast" / f"{name.lower()}.png"
            if face.is_file():
                app.dialogue.register_portrait(name, face)
        self.tied = None                                     # (Button, the Drover), while there is a chain between them
        self.fires, self.lanterns_lit, self.zeds, self.light = [], [], [], []
        self.rays, self.behind = [], None                    # the light, a piece at a time, and what stands behind which
        self.men, self.saddled = {}, {}
        self.beat = (-1, -1, -1)
        self.camera = self.reel = None
        self.rung, self.swinging = [], None
        self.pending = self.aftermath = None

    # --- what they have done -------------------------------------------------------------------------------------------
    @property
    def progress(self):
        """Read this freely; change it through record()."""
        return self.app.cave_story.get("drovers") or M.fresh_progress()

    def record(self, *flags, **found):
        progress = self.app.cave_story.setdefault("drovers", M.fresh_progress())
        for flag in flags:
            progress[flag] = True
        for key, value in found.items():
            if value not in progress[key]:
                progress[key].append(value)

    def _first(self, name):
        first = name not in self.progress["read"]
        self.record(read=name)
        return first

    def lit(self, key):
        return self.app.roost.lit(key)

    @property
    def asleep(self):
        """The Dregs on the tops haven't been woken yet."""
        return not self.lit("last")

    @property
    def loose(self):
        """The birds are out, and he is up on Admiral."""
        return self.lit("last") and not self.progress["drover"]

    @property
    def button_waits(self):
        return self.progress["ledger"] and roost.state(self.app)["stage"] == "freed"

    def location(self):
        x, y = self.app._world_tile()
        where = M.zone((x, y))
        return M.NAME if where == M.NAME else f"{M.NAME} \u00b7 {where}"

    def objective(self):
        a, p = self.app, self.progress
        stage = roost.state(a)["stage"]
        if stage == "robbed":
            lit = a.roost.towers_lit()
            if lit == len(M.ORDER):
                return "Look inside Last Roost" if p["drover"] else f"Get the birds back from {DROVER}"
            if lit == 0 and p["handle"]:
                return "Put the handle back on First Roost's winch"
            if lit == 0 and "winch" in p["read"]:
                return "Find the handle for First Roost's winch"
            return f"Light the roost-towers ({lit} of {len(M.ORDER)})"
        if stage == "freed":
            return "Take the last page home to Nessa"
        return upriver_objective(a.cave_story)

    # --- coming and going -------------------------------------------------------------------------------------------------
    def enter(self):
        self.arrive(*M.ARRIVAL, "left")
        if not self.progress["entered"]:
            self.record("entered")
            self.say(*COMING_IN)

    def arrive(self, x, y, direction):
        self._lay()
        super().arrive(x, y, direction)

    def exit_at(self, tile):
        return tile in M.WAY_BACK

    def leave(self):
        super().leave()
        self._drop(self.movers)
        self.app.canvas.delete("drover_chain")
        self.tied = None
        self.items.clear()
        self.fires, self.lanterns_lit, self.zeds, self.light = [], [], [], []
        self.camera = self.reel = self.swinging = self.pending = self.aftermath = None
        self.rung.clear()

    def _lay(self):
        """What can be walked on, as things stand."""
        p, taken = self.progress, set(roost.Roost.tiles("drovers"))
        if not self.lit("first"):
            taken.add((M.WINCH[0] + 1, M.WINCH[1]))                # the lamp, in its cage, at the foot of its chain
        if not p["rustlers"]:
            taken |= {tile for _, tile, _ in M.RUSTLERS}
        if self.asleep:
            taken |= {tile for _, tile, _ in M.SLEEPERS}
        if self.button_waits:
            taken |= {BUTTON_WAITS, (BUTTON_WAITS[0] - 1, BUTTON_WAITS[1])}
        self.floor = M.floor(self.lit("first")) - taken

    def under_the_sky(self, tile):
        """Whether a bird of theirs would come here. She doesn't care for stairs, but she'll take them."""
        return True

    def odds(self, tile):
        return 0 if self.loose else M.odds(tile)

    def focus(self, x, y):
        """Where the view centres for a party at (x, y): up, near the foot of a tower, till all of it shows; and out, along
        the edge of the tops, so that they can see what they are standing over."""
        ty = y / TILE
        beside = lambda key: max(0.0, min(1.0, 1.6 - abs(x / TILE - M.DOOR[key][0] - .5) / 6))
        if ty < M.TOPS + 1:
            return x, y + 26 * max(0.0, min(1.0, (ty - 9.5) / 4)) - 46 * beside("last") * max(0.0, min(1.0, (13 - ty) / 3))
        near = max(beside("first"), beside("bridge"))
        return x, y - 46 * near * max(0.0, min(1.0, (27.5 - ty) / 3))

    # --- what stands here ----------------------------------------------------------------------------------------------------
    def picture(self, name):
        """(A name with a space in it is part of a picture: see field_grass.moor_art.)"""
        if " " in name and name not in self.art:
            self.art[name] = tk.PhotoImage(master=self.app.root, data=field_grass.png(name))
        return super().picture(name)

    def _lamp(self, key, frame):
        """The lamp in this tower."""
        return self.scaled(f"lantern-{frame} {key} solid" if self.app.meadow_wind.living else f"lantern-{frame}")

    def _put(self, key, picture, x, foot, anchor="s"):
        item = self.items[key] = self._image(self.scaled(picture) if picture else "", x, foot, anchor)
        return item

    def _place(self):
        self.items.clear()
        self._drop(self.movers)
        self.fires, self.lanterns_lit, self.zeds, self.light = [], [], [], []
        self.boxes = () if self.app.meadow_wind.living else self.strips           # the living grass paints the stream too
        super()._place()
        self._cast()
        self.sync()

    def _stand(self):
        a = self.app
        middle = lambda x: (x + .5) * TILE
        # Flat, or as good as, and under everybody: the part of the bridge that lifts.
        a.canvas.tag_lower(self._put("leaf", None, 58 * TILE - 4, 25 * TILE - 68, "nw"), a.player_item)
        yield from a.roost.stand_in(self, "drovers")
        for key, (x, y) in M.DOOR.items():
            x, foot = middle(x), (y + 1) * TILE
            yield foot, self._put(("tower", key), f"tower-{key}" + " solid" * a.meadow_wind.living, x, foot)
            yield foot + .1, self._put(("lantern", key), None, x, foot - 114 + 29, "center")
        yield 7 * TILE + .2, self._put("door", None, middle(M.DOOR["last"][0]), 7 * TILE - 2)
        x, y = M.WINCH
        yield (y + 1) * TILE, self._put("winch", None, middle(x), (y + 1) * TILE)
        yield (y + 1) * TILE + .3, self._put("cage", None, *self._cage_at(0))
        for (x, y), size in M.BELLS.items():
            yield (y + 1) * TILE, self._put(("bell", size), f"bell-{size}", middle(x), (y + 1) * TILE)
        for (x, y), (number, _) in M.WAYSTONES.items():
            yield (y + 1) * TILE, self._put(("stone", number), f"waystone-{len(number)}", middle(x), (y + 1) * TILE)
        x, y = M.FIRST_MIRROR
        yield (y + 1) * TILE, self._put("first mirror", "mirror-first", middle(x), (y + 1) * TILE)
        for n, (x, y) in enumerate(M.MIRRORS):
            yield (y + 1) * TILE, self._put(("mirror", n), None, middle(x), (y + 1) * TILE)
        for (x, y), (key, _) in M.CHESTS.items():
            item = self.items["chest", key] = self._image("", middle(x), (y + 1) * TILE, "s")
            yield (y + 1) * TILE, item
        x, y = M.SHRINE
        shrine = self._image(a.save_sphere_frames[0], middle(x), middle(y), "center")
        a.canvas.addtag_withtag("save_sphere", shrine)
        yield (y + 1) * TILE, shrine
        for tile in ((38, 8), M.FOLD_FIRE):
            x, y = tile
            item = self._put(("fire", tile), "fire-out", middle(x), (y + 1) * TILE)
            self.fires.append((item, tile))
            yield (y + 1) * TILE, item
        yield 31 * TILE, self._put("fold cart", "cart", 68 * TILE, 31 * TILE)
        yield 7 * TILE, self._put("cart", None, 43 * TILE, 7 * TILE)
        yield 7 * TILE + .1, self._put(("sleeper", "drover"), None, 43 * TILE - 2, 7 * TILE - 17)
        yield 6 * TILE, self._put("chain", None, 37 * TILE - 6, 7 * TILE - 2, "sw")
        left, right = min(x for x, _ in M.CORRAL), max(x for x, _ in M.CORRAL) + 1
        yield 10 * TILE, self._put("fence", None, left * TILE, 10 * TILE, "sw")
        for x in (left * TILE - 1, right * TILE - 7):
            yield 9 * TILE + 6, self._put(("side", x), "fence-side", x, 9 * TILE + 10, "sw")
        for sheet, (x, y), _ in M.SLEEPERS:
            yield (y + 1) * TILE, self._put(("sleeper", sheet), None, x * TILE + 9, (y + 1) * TILE - 1)

    def _person(self, name):
        """A picture of somebody who isn't on a sheet, at the size people are: two screen pixels to a dot."""
        if name not in self.men:
            self.men[name] = tk.PhotoImage(master=self.app.root, file=str(self.folder / f"{name}.png")).zoom(2)
        return self.men[name]

    @staticmethod
    def _cage_at(p):
        """The lamp in its cage, this far up the chain: its middle, and its foot."""
        x = M.TOWER_AT["first"] * TILE
        return x - .5, (M.TOWER_ROW["first"] + 1) * TILE - p * 62

    def sync(self):
        """Make everything that changes look the way the story says it does."""
        a, c, p = self.app, self.app.canvas, self.progress
        show = lambda key, name: c.itemconfigure(self.items[key], image=self.scaled(name) if name else "", state="normal" if name else "hidden")
        first = self.lit("first")
        show("leaf", f"leaf-{4 if first else 0}")
        show("winch", "winch-0" if first or p["handle"] and "wound" in p["read"] else "winch")
        show("cage", None if first else "cage")
        self.lanterns_lit = []
        for key in M.ORDER:
            show(("lantern", key), None)
            if self.lit(key):
                self._burn(key)
        show("door", "door-open" if p["drover"] else None)
        for key, _ in M.CHESTS.values():
            c.itemconfigure(self.items["chest", key], image=a.chest_images[int(key in p["chests"])])
        show("cart", "cart" if self.asleep else "cart-broken")
        show("chain", "chain" if self.asleep else None)
        show("fence", "fence" if self.asleep else "fence-broken")
        for sheet in SLEEPING:
            c.itemconfigure(self.items["sleeper", sheet], image=self._person(f"sleeper-{sheet}") if self.asleep else "", state="normal" if self.asleep else "hidden")
        for item, _ in self.fires:
            c.itemconfigure(item, image=self.scaled("fire-out"))
        self.beat = (-1, -1, -1)
        self._shine()

    def _burn(self, key):
        self.app.canvas.itemconfigure(self.items["lantern", key], image=self._lamp(key, 0), state="normal")
        self.lanterns_lit.append(key)

    # --- the birds, and the men who took them --------------------------------------------------------------------------------------
    def _faces(self, sheet):
        if sheet not in self.men:
            self.men[sheet] = self.app._load_player(sheet)
        return self.men[sheet]

    def _drop(self, movers):
        """These have gone, and whatever they had to say has gone with them."""
        gone = {mover.item for mover in movers}
        for name in [name for name, (item, *_) in self.app.dialogue_actors.items() if item in gone]:
            self.app.dialogue_actors.pop(name)
        for item in gone:
            self.app.canvas.delete(item)
        self.movers = [mover for mover in self.movers if mover.item not in gone]

    def _mover(self, x, y, look, way):
        item = self.app.canvas.create_image(0, 0, state="hidden", tags=("world_party", TAG + "_mover"))
        mover = Mover(item, (x + .5) * TILE, (y + .5) * TILE, look, way)
        self.movers.append(mover)
        return mover

    def _bird(self, x, y, way):
        phase = x * 1.7

        def look(mover, now):
            ride = self.app.riding
            if mover.running:
                self._footfall(mover, now)
                return ride.alone("cream", f"run-{mover.way}-{int((now + phase) / riding.BEAT) % 4}")
            return ride.alone("cream", f"{mover.way}-{riding.frame_at(now + phase)}")

        return self._mover(x, y, look, way)

    def _footfall(self, mover, now):
        if mover.lift:
            return
        if mover.last_contact:
            x, y, when = mover.last_contact
            if now - when < riding.BEAT or abs(x - mover.x) + abs(y - mover.y) < 5:
                return
        mover.last_contact = mover.x, mover.y, now
        self.app.riding.kick(mover.x, mover.y, now, mover.way)

    def _man(self, sheet, x, y, way):
        def look(mover, now):
            faces = self._faces(sheet)[mover.way]
            return faces[1 + int(now * 14) % (len(faces) - 1)] if mover.running else faces[0]

        return self._mover(x, y, look, way)

    def _rider(self, x, y, way):
        """The Drover, up on Admiral."""
        def look(mover, now):
            if mover.running:
                self._footfall(mover, now)
            beat = int(now / riding.BEAT) % 4
            name, rise = (f"run-{mover.way}-{beat}", beat % 2) if mover.running else (f"{mover.way}-{riding.frame_at(now)}", 0)
            if name not in self.saddled:
                a = self.app
                self.saddled[name] = riding.compose(a.root, a.riding.bird("cream", name), self._faces("drover"), mover.way, rise)
            return self.saddled[name]

        return self._mover(x, y, look, way)

    def _cast(self):
        """Whoever is about."""
        a, p = self.app, self.progress
        self.flock, self.rustlers, self.rider = [], [], None
        if self.asleep:
            self.flock = [self._bird(*spot) for spot in CORRAL_BIRDS]
        elif self.loose:
            self.flock = [self._bird(*spot) for i, spot in enumerate(CORRAL_BIRDS) if i != 2]
            self.rider = self._rider(30, 10, "left")
        if self.button_waits:
            self.flock = [self._bird(x, y, way) for x, y, way in ((*BUTTON_WAITS, "right"), (5, 11.4, "right"), (5.6, 7.3, "right"))]
        if not p["rustlers"]:
            for (name, (x, y), way), sheet in zip(M.RUSTLERS, ("rustler0", "rustler1")):
                man = self._man(sheet, x, y, way)
                self.rustlers.append(man)
                a.dialogue_actors[name.casefold()] = (man.item, (x, y), {way: poses[0] for way, poses in self._faces(sheet).items()})
        if self.asleep:
            for i, (_, (x, y), _) in enumerate((*M.SLEEPERS, (None, (42.1, 5), None))):
                self.zeds.append([self._image("", x * TILE + 4, y * TILE, "s"), i, -1])

    # --- the light ----------------------------------------------------------------------------------------------------------------------
    def _shine(self):
        """Put the light, if there is any, where the mirrors send it."""
        c, stands = self.app.canvas, self.progress["mirrors"]
        gone = {item for item in self.light}
        for item in gone:
            c.delete(item)
        self.places = [place for place in self.places if place[0] not in gone]
        self.standing = [thing for thing in self.standing if thing[1] not in gone]
        self.light, self.rays, self.behind = [], [], None
        lit = self.lit("bridge")
        touched = set()
        if lit:
            corners, _ = M.beam(stands)
            touched = set(corners)
            middle = lambda tile: ((tile[0] + .5) * TILE, tile[1] * TILE - 1)      # a mirror's, on its post

            def ray(name, x, y, foot):
                whole = self.picture(name)
                left, top = round(x) - whole.width() // 2, round(y) - whole.height() // 2
                cut = self.app.meadow_wind.living and max(whole.width(), whole.height()) > 20
                for part, dx, dy in field_grass.moor_cells(name) if cut else ((name, 0, 0),):
                    item = self._image(self.scaled(part), left + dx, top + dy)
                    c.tag_lower(item, self.app.player_item)
                    self.light.append(item)
                    self.standing.append((foot, item))
                    self.rays.append(Ray(item, part, left + dx, top + dy, self.picture(part), foot))

            ray("beam-up", (M.FIRST_MIRROR[0] + .5) * TILE + 34, M.FIRST_MIRROR[1] * TILE - 6 + 36, 17 * TILE)
            for start, end in zip(corners, corners[1:]):
                (x0, y0), (x1, y1) = middle(start), middle(end)
                if end == corners[-1] and M.beam(stands)[1] == "glass":
                    y1 = 7 * TILE - 114 + 63                          # up the tower's front, to its burning-glass
                across = y0 == y1
                long = abs(x1 - x0) if across else abs(y1 - y0)
                for n in range(int(long // 8)):
                    k = (n * 8 + 4) / long
                    x, y = x0 + (x1 - x0) * k, y0 + (y1 - y0) * k
                    ray("beam-across" if across else "beam-down", x, y, max(y + TILE - 4, 7 * TILE + 1))
            for corner in corners[:-1]:
                ray("glint", *middle(corner), (corner[1] + 1) * TILE + .5)
        for n, tile in enumerate(M.MIRRORS):
            c.itemconfigure(self.items["mirror", n], image=self.scaled(
                f"mirror-{'rise' if stands[n] == '/' else 'fall'}{'-lit' if tile in touched else ''}"))
        c.itemconfigure(self.items["first mirror"], image=self.scaled("mirror-first-lit" if lit else "mirror-first"))
        self.standing.sort(key=lambda thing: thing[0])
        for _, item in self.standing:
            c.tag_lower(item, self.app.player_item)
        self.drawn = None

    def on_the_ground(self, camera):
        """For the living grass, which paints the light on the country wherever it has nothing but country behind it: the
        name, left and top of each piece. The rest, and only the rest, are left to the canvas."""
        c, left, top = self.app.canvas, *camera
        near = lambda x, y, wide, high: x < left + 322 and x + wide > left - 2 and y < top + 182 and y + high > top - 2
        for key, (x, y) in M.DOOR.items():
            x, foot = x * TILE + 8, (y + 1) * TILE
            if near(x - 44, foot - 114, 88, 116):
                yield f"tower-{key} soft", x - 44, foot - 114
                if key in self.lanterns_lit:
                    yield f"lantern-{max(0, self.beat[1])} {key} soft", x - 44, foot - 114
        if not self.rays:
            return
        if self.behind is None and self.drawn is not None:
            self._look_behind()
        wide, high = (18, 46) if self.app.riding.up else (12, 26)
        people = [(x, y, wide, high) for x, y, _ in self.app.field_walkers]
        people += [(mover.x, mover.y - mover.lift, 18, 46) for mover in self.movers if mover.shown]
        for ray in self.rays:
            seen = near(ray.x, ray.y, ray.wide, ray.high)
            over = seen and (self.behind is None or ray.item in self.behind
                             or any(ray.x < x + w and ray.x + ray.wide > x - w and ray.y < y + 10 and ray.y + ray.high > y - h and y + 8 < ray.foot
                                    for x, y, w, h in people))
            if over != ray.shown:
                ray.shown = over
                c.itemconfigure(ray.item, state="normal" if over else "hidden")
            if seen and not over:
                yield ray.name, ray.x, ray.y

    def _look_behind(self):
        """Which pieces of the light pass in front of something that stands here."""
        c, dot, (left, top) = self.app.canvas, self.app.meadow_wind.layer.dot, self.drawn
        light, boxes = set(self.light), []
        for foot, item in self.standing:
            box = item not in light and c.bbox(item)
            if box:
                boxes.append((foot, *(n / dot + at for n, at in zip(box, (left, top, left, top)))))
        self.behind = {ray.item for ray in self.rays if any(
            foot < ray.foot and ray.x < x1 and ray.x + ray.wide > x0 and ray.y < y1 and ray.y + ray.high > y0 for foot, x0, y0, x1, y1 in boxes)}

    # --- every frame -------------------------------------------------------------------------------------------------------------------------
    def render(self, camera):
        a, c, s = self.app, self.app.canvas, self.scale
        now = time.monotonic()
        for mover in self.movers:
            near = mover.shown and -60 < mover.x - camera[0] < 380 and -40 < mover.y - camera[1] < 250
            if near:
                picture = mover.look(mover, now)
                if picture is not mover.picture:
                    mover.picture = picture
                    c.itemconfigure(mover.item, image=picture)
                c.coords(mover.item, (mover.x - camera[0]) * s, (mover.y - mover.lift - camera[1]) * s)
                a.field_walkers.append((mover.x, mover.y, mover.item))
            c.itemconfigure(mover.item, state="normal" if near else "hidden")
        self._draw_chain(camera)
        super().render(camera)

    def _draw_chain(self, camera):
        """The corral's chain, from Button's beak to the Drover's boot: slack till she goes, and then not."""
        c, s = self.app.canvas, self.scale
        c.delete("drover_chain")
        if self.tied is None:
            return
        bird, man = self.tied
        away = 1 if bird.way == "right" else -1
        x0, y0, x1, y1 = man.x + (12 if man.running else 3), man.y + (4 if man.running else 9) - man.lift, bird.x + away * 11, bird.y - 9
        long = max(1.0, hypot(x1 - x0, y1 - y0))
        sag = max(0.0, 9 - max(0.0, long - 34) * .4)
        links = max(2, int(long / 3.2))
        for n in range(links + 1):
            k = n / links
            x, y = x0 + (x1 - x0) * k, min(y0 + (y1 - y0) * k + sag * 4 * k * (1 - k), max(man.y, bird.y) + 11)
            sx, sy = round((x - camera[0]) * s), round((y - camera[1]) * s)
            c.create_rectangle(sx, sy, sx + 4, sy + (4 if n % 2 else 2), fill="#c8ccd4" if n % 2 else "#5c6070", outline="", tags=("drover_chain", "world_party"))
        c.tag_lower("drover_chain", self.app.player_item)

    def animate(self, now):
        super().animate(now)
        c = self.app.canvas
        fire, lamp, zed = int(now / FIRE_SECONDS) % 4, int(now / LAMP_SECONDS) % 4, int(now / ZED_SECONDS)
        was, self.beat = self.beat, (fire, lamp, zed)
        if fire != was[0]:
            for n, (item, tile) in enumerate(self.fires):
                if self.burning(tile):
                    c.itemconfigure(item, image=self.scaled(f"fire-{(fire + n * 2) % 4}"))
        if lamp != was[1]:
            for key in self.lanterns_lit:
                c.itemconfigure(self.items["lantern", key], image=self._lamp(key, lamp))
        if zed != was[2]:
            for item, n, _ in self.zeds:
                step = (zed + n) % 4
                c.itemconfigure(item, image=self.scaled(f"zed-{step}") if step < 3 and self.asleep else "", state="normal")
        if self.swinging is not None:
            size, began = self.swinging
            gone = now - began
            way = "" if gone > 1.1 else ("-left", "", "-right", "")[int(gone / .13) % 4]
            c.itemconfigure(self.items["bell", size], image=self.scaled(f"bell-{size}{way}"))
            if gone > 1.1:
                self.swinging = None
        # Birds blink, and men poke fires, whether or not anybody is walking.
        a = self.app
        if a.screen == "game" and a.field_step is None and self.drawn is not None:
            for mover in self.movers:
                if mover.shown and -60 < mover.x - self.drawn[0] < 380 and -40 < mover.y - self.drawn[1] < 250:
                    picture = mover.look(mover, now)
                    if picture is not mover.picture:
                        mover.picture = picture
                        c.itemconfigure(mover.item, image=picture)

    def burning(self, tile):
        return tile == M.FOLD_FIRE or self.asleep

    # --- scenes ---------------------------------------------------------------------------------------------------------------------------------
    def with_temur(self):
        return any(person["name"] == "Temur" for person in self.app.party)

    def say(self, *lines, then=None):
        """Show (speaker, text) lines. Those of anybody who isn't along are left out."""
        a = self.app
        a.keys.clear()
        a.held_direction = None
        a.canvas.itemconfigure(a.interaction_hint, state="hidden")
        a.dialogue.show([DialogueLine(*line) for line in brothers.spoken(a, lines) if line[0] != "Temur" or self.with_temur()],
                        on_complete=then)

    def play(self, beats, then):
        """Run a reel. It leaves the view where it took it: bring_home() at the end of it, or follow() after."""
        a = self.app
        a.keys.clear()
        a.held_direction = None
        a.field_step = None
        a.canvas.itemconfigure(a.interaction_hint, state="hidden")
        a.screen = "level_scene"
        self.reel = [time.monotonic(), sorted(beats, key=lambda beat: beat[0]), then]

    def hurry_scene(self):
        if self.reel is not None:
            self.reel[0] = float("-inf")

    def update_scene(self, now):
        if self.reel is None:
            return
        a, (began, beats, then) = self.app, self.reel
        gone, waiting = now - began, []
        self.animate(now)                                        # the water goes on falling, and the lamps burn
        a.roost.animate(now)
        for beat in beats:
            start, seconds, act = beat
            if gone < start:
                waiting.append(beat)
                continue
            p = min(1.0, (gone - start) / seconds) if seconds else 1.0
            act(p)
            if p < 1:
                waiting.append(beat)
        self.reel[1] = waiting
        a._update_world()
        if not waiting:
            self.reel = None
            a.screen = "game"
            a.next_step_at = now
            then()

    def _pan(self, goal):
        """A beat that takes the view to a corner, in map px, from wherever the one before it left it."""
        start = []

        def act(p):
            if not start:
                start.append(self.camera or self.app.world_camera)
            k = ease(p)
            self.camera = tuple(round((q + (r - q) * k) * self.scale) / self.scale for q, r in zip(start[0], goal()))
        return act

    def _on(self, x, y):
        """The view with this tile in the middle of it."""
        return lambda: self.app._center_camera((x + .5) * TILE, (y + .5) * TILE)

    def _home(self):
        """Where the view would be if nothing had hold of it."""
        was, self.camera = self.camera, None
        try:
            return self.app._camera()
        finally:
            self.camera = was

    def follow(self):
        self.camera = None
        self.app._update_world(force=True)

    @staticmethod
    def _once(act):
        """A beat that happens the moment its time comes, and only then."""
        return lambda p: act()

    def _shake(self, volume=.6):
        a = self.app
        a.shalehorn_shake_started = time.monotonic()
        a._update_shalehorn_shake(a.shalehorn_shake_started)
        a._play_sfx(self.rumble, volume=volume)

    def _chirp(self, volume=.45):
        self.app._play_sfx(self.app.riding.chirp, volume=volume)

    def _fight(self, kind):
        self.pending = kind
        self.app._begin_battle(time.monotonic())

    @property
    def spawn(self):
        """Where a beaten party wakes: by the shrine, if they had got as far as the tops, or by the gate."""
        x, y = M.RESUME if self.app._world_tile()[1] <= M.TOPS else M.ARRIVAL
        return (x + .5) * TILE, (y + .5) * TILE

    # --- walking into things ------------------------------------------------------------------------------------------------------------------------
    def on_step(self, tile):
        """Start whatever this step walks into. True if it did."""
        p = self.progress
        if tile in M.FOLD and not p["rustlers"]:
            first = self._first("rustlers")
            self.say(*(RUSTLERS if first else RUSTLERS_AGAIN), then=lambda: self._fight("rustlers"))
            return True
        if tile[1] < M.TOPS and "tops" not in p["read"] and self.asleep:
            self._first("tops")
            see = self._on(35, 9)
            home = [(0, 1.0, self._pan(self._home))]
            self.play([(0, 1.5, self._pan(see)), (1.9, 0, self._once(lambda: None))],
                      lambda: self.say(*THE_TOPS, then=lambda: self.play(home, self.follow)))
            return True
        if tile[1] < M.TOPS and tile[0] <= LAST_STAND:
            # Recover journeys saved with the beam on the glass but no lamp.
            if self.asleep and self.lit("bridge") and M.beam(p["mirrors"])[1] == "glass":
                self._last_lamp()
                return True
            if self.loose:
                self._face_him(CONFRONTED if self._first("drover") else CONFRONTED_AGAIN)
                return True
        return False

    # --- First Roost -------------------------------------------------------------------------------------------------------------------------------------
    def _at_winch(self):
        if self.lit("first"):
            self.say(("", "The chain is tight, and the pawl is down. It isn't going anywhere."))
        elif self.progress["handle"]:
            self.record(read="wound")
            self.app.canvas.itemconfigure(self.items["winch"], image=self.scaled("winch-0"))
            self.say(*WIND, then=self._wind)
        else:
            first = self._first("winch")
            self.say(("", "A winch. One end of its chain goes up to a pulley and down to a lamp in a cage. The other goes off along the road."),
                     ("", "There's a square end to its axle, and nothing on it. Somebody has gone off with the handle."),
                     *((("Temur", "Lately, too. The rust's still bright."),
                        ("Retri", "There's smoke behind that wall over the road.")) if first and not self.progress["rustlers"] else ()))

    def _wind(self):
        """The lamp goes up the front of the tower, and lights it; the view goes to the bridge, and the bridge comes down."""
        a, c = self.app, self.app.canvas
        c.itemconfigure(self.items["cage"], image=self.scaled("cage-lit"))
        a._play_sfx(self.winding, volume=.6)

        def wind(p):
            c.itemconfigure(self.items["winch"], image=self.scaled(f"winch-{int(p * 13) % 4 if p < 1 else 0}"))
            self._move("cage", *self._cage_at(p))

        def take():
            a.roost.light("first")
            self.sync()
            c.itemconfigure(self.items["leaf"], image=self.scaled("leaf-0"))
            a._play_sfx(self.catch, volume=.8)

        def lower(p):
            # It hangs, and then it comes all at once.
            c.itemconfigure(self.items["leaf"], image=self.scaled(f"leaf-{min(4, int(p * p * 5))}"))

        def land():
            self._shake()
            now = time.monotonic()
            for x in (59, 61, 62):
                for y in (25 * TILE + 4, 27 * TILE - 2):
                    a.riding.scatter(x * TILE + 8, y, now)

        def done():
            self._lay()
            self.follow()
            self.say(*FIRST_LIT)

        self.play([(0, 2.4, wind), (2.5, 0, self._once(take)), (3.3, 1.3, self._pan(self._on(61, 24))),
                   (4.4, 0, self._once(lambda: a._play_sfx(self.winding, volume=.7))), (4.7, 1.0, lower), (5.7, 0, self._once(land)),
                   (6.7, 1.3, self._pan(self._home))], done)

    def _move(self, key, x, y):
        item = self.items[key]
        self.places = [(it, x, y) if it == item else (it, px, py) for it, px, py in self.places]
        self.drawn = None

    # --- Bridge Roost ------------------------------------------------------------------------------------------------------------------------------------------
    def _ring(self, size):
        a = self.app
        if self.swinging is not None:
            a.canvas.itemconfigure(self.items["bell", self.swinging[0]], image=self.scaled(f"bell-{self.swinging[0]}"))
        self.swinging = [size, time.monotonic()]
        if self.lit("bridge"):
            a._play_sfx(self.bells[size], volume=.7)
            return
        self.rung.append(size)
        if tuple(self.rung) != M.CALL[:len(self.rung)]:
            wrong = len(self.rung) > 1
            self.rung = [size] if size == M.CALL[0] else []
            a._play_sfx(self.bells[size], volume=.7)
            if wrong:
                a._play_sfx(self.wrong, volume=.5)
            if self._first("bells"):
                self.say(("", "It rings out over the gorge, and nothing in the world takes any notice."),
                         ("Retri", "Three bells and a tower with the door bolted. There'll be an order to it."))
            return
        a._play_sfx(self.bells[size], volume=.8)
        if len(self.rung) == len(M.CALL):
            self.rung = []
            self.say(*CALL_RIGHT, then=self._throw_light)

    def _throw_light(self):
        a = self.app

        def take():
            a.roost.light("bridge")
            self.sync()
            a._play_sfx(self.catch, volume=.8)

        beats = [(0, .8, self._pan(self._on(48.5, 19))), (.9, 0, self._once(take)),
                 (2.0, 1.6, self._pan(self._on(42, 11.5)))]
        if M.beam(self.progress["mirrors"])[1] == "glass":
            # They aimed the mirrors in the dark. Follow the beam all the way
            # up the pass, but keep the party at the bells until they walk up.
            beats.append((3.8, 1.5, self._pan(self._on(22, 10))))
            self.play(beats, lambda: self._last_lamp(from_bridge=True))
        else:
            beats.append((4.4, 1.5, self._pan(self._home)))
            self.play(beats, lambda: (self.follow(), self.say(*BRIDGE_LIT)))

    # --- the tops --------------------------------------------------------------------------------------------------------------------------------------------------
    def _turn(self, n):
        """A mirror swings round, and the light with it."""
        a = self.app
        if self.lit("last"):
            self.say(("", "It's warm. It's exactly where somebody wanted it, and they had to wait a hundred years."))
            return
        progress = self.app.cave_story.setdefault("drovers", M.fresh_progress())
        stands = progress["mirrors"]
        progress["mirrors"] = stands[:n] + ("\\" if stands[n] == "/" else "/") + stands[n + 1:]
        a._play_sfx(a.windehus.gates.turn_sound, volume=.35)
        self._shine()
        a._update_world(force=True)
        if not self.lit("bridge"):
            if self._first("mirror"):
                self.say(("", "A mirror on a post. It swings round at a touch, and stops at the other corner. There's no light up here for it to catch."))
            return
        end = M.beam(progress["mirrors"])[1]
        if end == "glass":
            self._last_lamp()
        elif self._first(f"light {end}"):
            self.say(*IN_THE_WRONG_PLACE[end])

    def _last_lamp(self, *, from_bridge=False):
        """The lamp catches, the birds see it, and nothing that was tied to them is where it was."""
        a, c = self.app, self.app.canvas
        flock, admiral = self.flock, self.flock[2]
        drover = [None]

        def take():
            a.roost.light("last")
            self._burn("last")
            a._play_sfx(self.catch, volume=.8)

        def look_up():
            for bird in flock:
                bird.way = "left"
            for item, *_ in self.zeds:
                c.itemconfigure(item, state="hidden")
            self.zeds = []
            self._chirp()

        def out():
            """All of it at once: the gate goes, the men get up, and the chain comes tight."""
            for key, name in (("fence", "fence-broken"), ("cart", "cart-broken")):
                c.itemconfigure(self.items[key], image=self.scaled(name))
            for key in (*(("sleeper", sheet) for sheet in SLEEPING), "chain"):
                c.itemconfigure(self.items[key], state="hidden")
            self._shake()
            now = time.monotonic()
            for x in (28, 29, 30, 31, 32):
                a.riding.scatter(x * TILE, 10 * TILE - 2, now)
            for bird in flock:
                bird.running = True
            drover[0] = self._man("drover", 42, 6, "down")
            for sheet, (x, y), _ in M.SLEEPERS:
                man = self._man(sheet, x, y, "right")
                man.running = True
                runaways.append((man, [(x, y), (41, 9), (41, 14), (41, 17), (41, 24)]))

        runaways = []
        spots = ((26.4, 10), (28, 9.9), None, (27.4, 11.2), (30, 10.4), (29, 11.6))
        paths = [[(bird.x / TILE - .5, bird.y / TILE - .5), (30, 8.4), (30, 10), spot or (31.2, 10)] for bird, spot in zip(flock, spots)]

        def gallop(p):
            for n, (bird, path) in enumerate(zip(flock, paths)):
                bird.along(path, max(0, min(1, p * 1.5 - n * .08)))
            if p == 1:
                for bird in flock:
                    bird.running, bird.way = False, "left"

        def bolt(p):
            for man, path in runaways:
                man.along(path, p)
                man.shown = p < 1

        def yank(p):
            """Out of the cart by one boot, over in the air, and down on the first thing that is under him."""
            man = drover[0]
            x0, x1 = 42.6 * TILE, admiral.x
            man.x, man.y = x0 + (x1 - x0) * p, 6.6 * TILE + (admiral.y + 1 - 6.6 * TILE) * p
            man.lift = 4 * p * (1 - p) * 44 + p * 14
            man.way = ("down", "right", "up", "left")[int(p * 9) % 4]
            if p == 1:
                man.shown = admiral.shown = False
                self.rider = self._rider(admiral.x / TILE - .5, admiral.y / TILE - .5, "left")
                self._chirp(.6)

        def done():
            self.flock = [bird for bird in flock if bird is not admiral]
            self.beat = (-1, -1, -1)
            self.sync()
            self._lay()
            if from_bridge:
                self.play([(0, 1.3, self._pan(self._home))], back_at_bells)
                return
            self._first("drover")
            self._face_him(CONFRONTED)

        def back_at_bells():
            self.follow()
            self.say(("Retri", "All three lamps! Come on, they're breaking out of the pen!"))

        self.play([(0, .8, self._pan(self._on(11, 5))), (.9, 0, self._once(take)), (2.1, 1.2, self._pan(self._on(33, 8.5))),
                   (3.3, 0, self._once(look_up)), (4.5, 0, self._once(out)), (4.5, 1.7, gallop), (4.55, 2.2, bolt), (5.0, .9, yank), (6.9, 0, self._once(lambda: None))],
                  done)

    def _face_him(self, lines):
        """The party on the road by the last tower, and the Drover pulling up in front of them."""
        a = self.app
        if self.rider is None:
            self.rider = self._rider(30, 10, "left")
        x0, y0 = self.rider.x / TILE - .5, self.rider.y / TILE - .5
        leader = a._field_party()[0]["name"]

        def ride(p):
            self.rider.running = p < 1
            self.rider.along([(x0, y0), (min(x0, 28), 10), FACED_AT], p)
            self.rider.way = "left"

        def there():
            a.stage.camera = None
            self.play([(0, .1, self._pan(self._on(20.5, 9.5))), (0, .9, ride), (1.0, 0, self._once(self._chirp))],
                      lambda: self.say(*lines, then=lambda: self._fight("drover")))

        self.camera = None
        a.stage.walk({leader: (MET_AT, "right")}, there, camera=self._on(20.5, 9.5)(), seconds=1.0)

    # --- the fights ------------------------------------------------------------------------------------------------------------------------------------------------------
    def battle(self, party_size, battle_args):
        from battle import BattleModel, BURR, DroverBattle, drovers_encounter, TICK
        self.fighting, self.pending = self.pending, None
        if self.fighting == "drover":
            return DroverBattle(**battle_args)
        if self.fighting == "rustlers":
            model = BattleModel([BURR, TICK], **battle_args)
            model.message = "\"Mind the soup!\""
            return model
        return BattleModel(drovers_encounter(self.app.encounters.rng, party_size, self.asleep), **battle_args)

    @property
    def backdrop(self):
        return "drovers-lit" if self.app.roost.towers_lit() else "drovers"

    def finish_battle(self, model, outcome):
        kind, self.fighting = getattr(self, "fighting", None), None
        self.camera = self.app.stage.camera = None
        if kind and outcome == "victory":
            self.aftermath = kind
            self.record(kind)
            if kind == "rustlers":
                self.record("handle")
        elif kind and outcome == "fled":
            x, y = RETREAT[kind]
            self.app.x, self.app.y = (x + .5) * TILE, (y + .5) * TILE
            if kind == "drover" and self.rider:                  # he goes back to counting them
                self.rider.x, self.rider.y = 30.5 * TILE, 10.5 * TILE

    def after_battle(self):
        kind, self.aftermath = self.aftermath, None
        if kind == "rustlers":
            self._rustlers_run()
        elif kind == "drover":
            self._button_goes_home()

    def _rustlers_run(self):
        a = self.app
        men = self.rustlers

        def over(p):
            for n, man in enumerate(men):
                q = max(0.0, min(1.0, p * 1.3 - n * .25))
                x, y = M.RUSTLERS[n][1]
                man.running, man.way = True, "right"
                man.along([(x, y), (73.5, 30), (78, 30), (88, 28)], q)
                man.lift = 14 * max(0, 1 - abs(man.x / TILE - 75.5) / 1.2)
                man.shown = q < 1

        def gone():
            self._drop(men)
            self.rustlers = []
            self._lay()
            a._update_world(force=True)
            self.say(*RUSTLERS_GONE)

        self.play([(0, 1.8, over)], gone)

    def _button_goes_home(self):
        """The Drover, on foot, with the chain still round his boot, and Button with the other end of it."""
        a = self.app
        self._drop(self.movers)
        at = FACED_AT
        man = self._man("drover", at[0], at[1], "left")
        still, dragged = man.look, self._person("drover-dragged")
        man.look = lambda mover, now: dragged if mover.running else still(mover, now)
        birds = [self._bird(*spot) for spot in ((26, 10, "left"), (28.5, 11, "left"), (28, 9.4, "left"), (30.4, 10.3, "left"), (31.6, 11.4, "left"))]
        admiral = self._bird(20.4, 10.6, "right")
        self.flock, self.rider = [*birds, admiral], None
        self.tied = birds[0], man
        self.sync()
        a.x, a.y, a.direction = (MET_AT[0] + .5) * TILE, (MET_AT[1] + .5) * TILE, "right"
        a.party_trail.area = (a.cave, a.in_chamber, a._in_den())
        a.party_trail.positions = [(a.x - n * TILE, a.y, "right") for n in range(len(a._field_party()))]
        self.camera = self._on(22, 9.5)()
        a._update_world(force=True)

        def haul(p):
            for n, bird in enumerate(birds):
                x, y = (26, 28.5, 28, 30.4, 31.6)[n], (10, 11, 9.4, 10.3, 11.4)[n]
                q = max(0.0, p - n * .03) ** 1.5
                bird.running = p > 0
                bird.along([(x, y), (43 + n, 10)], q)
            lag = max(0.0, p - .1) ** 1.5
            man.running = lag > 0
            man.along([at, (39, 10)], lag)                       # on his back, feet first
            man.way = "left"
            man.lift = 2 if lag and int(p * 30) % 3 else 0
            if lag and p < .9:
                now = time.monotonic()
                if not man.last_contact or now - man.last_contact[2] > .06:
                    man.last_contact = man.x, man.y, now
                    a.riding.scatter(man.x, man.y + 7, now)

        def walk(p):
            admiral.running = 0 < p < 1
            admiral.along([(20.4, 10.6), (24, 10.6), (40, 10.4)], p)

        def off():
            self._drop(self.movers)
            self.flock, self.tied = [], None
            self._lay()
            self.follow()
            play = getattr(a, "_play_ui_sfx", None)
            if play is not None:
                play("story-beat", volume=.7)
            else:
                a._play_sfx(a.windehus.gates.turn_sound, volume=.5)
            self.say(*THEY_GO_HOME)

        go = lambda: self.play([(0, 0, self._once(lambda: self._chirp(.6))), (0, 1.9, haul), (1.5, 2.2, walk), (3.0, 1.0, self._pan(self._home))], off)
        self.say(*BEATEN, then=go)

    # --- Last Roost --------------------------------------------------------------------------------------------------------------------------------------------------------------
    def _last_door(self):
        a = self.app
        if not self.progress["drover"]:
            self.say(("", "Bolted, from the inside. Over the door, somebody has scratched at the Order's horn until it stopped being one."))
        elif self.progress["ledger"]:
            self.say(("", "The kettle is where they left it. The ledger is shut, with a pencil on it, sharpened."))
        else:
            tomb = (self.app.cave_story.get("tomb") or {}).get("read") or ()
            self.say(*LEDGER, *(THAT_NIGHT if "struck" in tomb else IT_WAS_SOMEBODY), *NOBODY_SAID, then=self._take_page)

    def _take_page(self):
        a = self.app
        self.record("ledger")
        a.roost.story["stage"] = "freed"
        hold_up(a, roost.LAST_PAGE)

        def after():
            put_down(a)
            self._cast()
            self._lay()
            self._chirp()
            a._update_world(force=True)
            self.say(*(BUTTON_CAME_BACK if self.with_temur() else (("", "Button has come back up for them, and she has brought her friends."),)))

        self.say(*TAKEN, ("", f"Took the {roost.LAST_PAGE}."), then=after)

    def _ride_home(self):
        a = self.app
        coats = ["cream"] * len(a._field_party())            # Button and her friends: nobody has a bird of their own yet
        go = lambda: a.roost.board.run("last", "windehus", coats, lambda: a.roost.go_to("windehus"))
        self.say(("", "Button looks over her shoulder till everybody is on. She has already decided where they're going."), then=go)

    # --- what they can press ----------------------------------------------------------------------------------------------------------------------------------------------------------
    def _thing(self, tile):
        """(what is on the prompt, what pressing it does) for a tile, or None."""
        p = self.progress
        if tile == M.SHRINE:
            return "SAVE", lambda: self.app._open_save_slots("save")
        if tile in M.CHESTS:
            return None if M.CHESTS[tile][0] in p["chests"] else "OPEN", lambda: self._open_chest(tile)
        if tile == M.WINCH:
            return "WIND" if p["handle"] and not self.lit("first") else "INSPECT", self._at_winch
        if tile == (M.WINCH[0] + 1, M.WINCH[1]) and not self.lit("first"):
            return "INSPECT", lambda: self.say(("", "The tower's lamp, in a brass cage, at the bottom of its chain. The wick is dry, and it's good."))
        if tile in M.BELLS:
            return "RING", lambda: self._ring(M.BELLS[tile])
        if tile in M.WAYSTONES:
            return "READ", lambda: self.say(("", STONE_LINES[M.WAYSTONES[tile][0]]))
        if tile in M.MIRRORS:
            return "TURN" if not self.lit("last") else "INSPECT", lambda: self._turn(M.MIRRORS.index(tile))
        if tile == M.FIRST_MIRROR:
            return "INSPECT", lambda: self.say(("", "A big brass mirror, bolted to the rock. This one doesn't turn. It looks down the pass, at Bridge Roost." if not self.lit("bridge") else
                                                "Bridge Roost's light comes up the pass into it, and goes off along the wall."))
        for key, tiles in M.DOORS.items():
            if tile in tiles:
                if key == "last":
                    return "ENTER" if p["drover"] and not p["ledger"] else "INSPECT", self._last_door
                return "INSPECT", lambda: self.say(("", "A stair goes up inside, worn in the middle. Somebody has swept it." if self.lit(key) else
                                                    "The lamp's out, and the door is bolted. Over it, somebody has scratched at a curled horn until it stopped being one."))
        if tile in M.CART_ASLEEP:
            if self.asleep:
                return "READ", lambda: self.say(("", "A large man, asleep in a cart, with his hat over his face and a chain round one boot."), *NOTE)
            return "INSPECT", lambda: self.say(("", "One wheel, and a hollow in the straw the shape of a large man."))
        for who, spot, _ in M.SLEEPERS if self.asleep else ():
            if tile == spot:
                return "INSPECT", lambda: self.say(*(line for line in ASLEEP[who.title()] if line[0] != "Temur" or self.with_temur()))
        if tile in M.CORRAL_FACE:
            if self.asleep:
                return "LOOK", lambda: self.say(*(CORRAL_LINES if self._first("corral") else CORRAL_AGAIN))
            return "INSPECT", lambda: self.say(("", "There was a gate here. Now there's a heap of one."))
        if tile in M.SLIDE:
            return "INSPECT", lambda: self.say(("", "The mountain has come down across the road. Under all of it the paving goes on, west."),
                                               ("Retri", "Home's about four days past that. I came round by the ridge. I never knew there was a road."))
        if tile in M.DRAW and not self.lit("first"):
            return "INSPECT", lambda: self.say(("", "The middle of the bridge is standing on end on the far side. A chain runs from it, all the way back along the road to the tower."))
        if tile == M.FOLD_FIRE:
            return "INSPECT", lambda: self.say(("", "Soup. It has a boot in it, or something that has been near one."))
        if self.button_waits and tile in (BUTTON_WAITS, (BUTTON_WAITS[0] - 1, BUTTON_WAITS[1])):
            return "RIDE HOME", self._ride_home
        return None

    def hint(self, tile):
        a = self.app
        thing = self._thing(tile)
        return thing[0] if thing else a.roost.hint(tile)

    def interact(self):
        """Use whatever the party is facing. True if there was something."""
        thing = self._thing(self.app._facing_tile())
        if thing is None:
            return self.app.roost.interact()
        if thing[0] is not None:
            thing[1]()
        return True

    def at_a_dark_post(self, key):
        """A tower's post takes its light from the tower."""
        self.say(("", {"first": "The post's lamp is fed from the tower's, and the tower's is on the ground. There's a winch by the door.",
                       "bridge": "The post's lamp is fed from the tower's, and the tower is bolted. There are three bells by the door.",
                       "last": "The post's lamp is fed from the tower's. The tower's bolted, but there's a round glass in the front of it, looking down at the road."}[key]))

    def _open_chest(self, tile):
        a, (key, (kind, item, count)) = self.app, M.CHESTS[tile]
        if kind == "gold":
            a.gold += item
            said = f"+{item} Gold"
        else:
            a._receive_loot(item, count)
            said = item_gain_text(loot_name(item), count)
        self.record(chests=key)
        a.canvas.itemconfigure(self.items["chest", key], image=a.chest_images[1])
        if key == "camp" and self.asleep:
            self.say(("", "Retri lifts the lid very, very slowly. One of the blankets turns over."), ("", said))
        else:
            self.say(("", said))
