"""The Mill Road: the visit. Where everything stands is in mill_road_map.py, and how its animals fight in battle.MillBattle.

It lies between the Sunrest fields and Windehus, and it is what Retri was sent over the mountain to do besides the bearings:
ten road lamps, dark for weeks, and a beacon halfway with nothing in it. None of that has to be done to get to Windehus. The
road goes by all of it.
    the cart           a trader, Cobb, on top of a cart with a wheel off, and two animals walking round it
    the beacon         its stone is gone. With it back, every lamp on the road burns, nothing comes near the road, and there
                       is a key behind the glass for the gate at the foot of the old stair
    the old watch      over the bridge, under the mountain: a chest, and who took the stone, in charcoal
    the lost wagon     Cobb's other cart. What was on it goes to Brisa's shelves in Windehus
    the climb          a ram that has nowhere else to be, and up in Mill Country something that calls its friends
    the hollow         Harrow, asleep round the beacon's stone
    the west road      Retri's way home: four days, round the end of the ridge. The end of the cave he came in by is the end
                       that fell in; this one, the Sunrest end, is open

Cobb and Harrow are standing in for the pictures that are to be made of them. A scene is a Reel, and whoever moves in one a
Mover, as on the Drovers' Road (drovers_road.py). Progress is app.cave_story["mill_road"] (mill_road_map.fresh_progress).
"""
import time
import tkinter as tk

import brothers
from consumables import item_gain_text
from drovers_road import DroversRoad, ease
from loot import loot_name
import mill_road_map as M
from spillway import TILE, Underground
import townsfolk
import traders

TAG = "mill_road"
RESUME = M.RESUME
FIELD_DOORSTEP = (7, 7)                                        # where they come down into the fields, with room behind them there too
COBB, HARROW = "Cobb", "Harrow"
LAMP_PAY, BEACON_PAY, COBB_PAY = 25, 100, 120                  # gold: for each lamp, for the beacon, and for the lost goods
FLAME_SECONDS, BREATH_SECONDS, GATE_SECONDS = .13, 1.1, .16
WON = {"cart": "cart", "ram": "ram", "pack": "pack", "wagon": "wagon", "beast": "stone"}      # a fight, and what winning it settles
ON_THE_CART = 28 * TILE, 37 * TILE + 2                         # where Cobb's middle is, till it is safe to get down
WAITING = {                                                    # who can be seen from outside each fight: (which, x, y, facing)
    "cart": (("sorrel-wolf", 25.4, 39.3, "right"), ("thistle-hornet", 30.6, 37.4, "left")),
    "ram": (("millstone-ram", 14, 24.2, "left"),), "pack": (("hedge-howler", 31, 17.6, "left"),)}

COMING_IN = (
    ("", "A lamp on a post. A bend further on there's another, and another past that. Not one of them is lit."),
    ("Retri", "There they are. Ten road lamps and a beacon, and the bearings to the mill. That's the job."),
    ("Temur", "They were burning when I left. You could see them from our kitchen."),
    ("Retri", "Then let's see how far this oil goes."),
)
COMING_LATE = (
    ("", "A lamp on a post, by the side of the road. There's another at the bend, and another past that. Not one of them is lit."),
    ("Retri", "The road lamps. I told Branto I'd see to these."),
    ("Temur", "How long ago was that?"),
    ("Retri", "...Let's not write and tell him."),
)
FIRST_LAMP = (
    ("", "He wipes the glass with his sleeve, fills it from the can, and lights it. The road comes back, as far as the next bend."),
    ("Temur", "That's all there is to it?"),
    ("Retri", "That's all there is to it. You just have to be there."),
)
LAST_LAMP = (
    ("", "Ten. Behind them the road runs back through the dusk like beads on a string."),
    ("Retri", "That leaves the beacon."),
)
UNDER_THE_MOUNTAIN = (
    ("", "The river has gone quiet. Over the ruin the mountain goes up, and up, and has snow on it."),
    ("Retri", "Home's the other side of that. Four days, if you walk round it."),
    ("Retri", "I came through the middle. I don't recommend it."),
    ("Temur", "Nobody can, now. It's your end that came down."),
)
NEARLY_THERE = (
    ("Temur", "That's our hay. That's our wall, and I mended that bit."),
    ("Retri", "Which bit?"),
    ("Temur", "...The bit that's fallen over. Come on. Up between the trees, and it's Windehus."),
)
AT_THE_CART = (
    (COBB, "Don't come over here! ...No. Do. Do come over here."),
    ("", "Somebody is standing on a cart with a wheel off. A wolf is walking round it, and something with wings is waiting its turn."),
    (COBB, "They've had the cheese. I think I'm next."),
)
AT_THE_CART_AGAIN = ((COBB, "They came back! And so did you! Oh, good!"),)
COBB_SAVED = (
    (COBB, "Oh, well done. Well done. Cobb. Bottles, mostly. And iron, when I can find it."),
    ("Retri", "You've a wheel off."),
    (COBB, "I've a whole cart off. There were two when I set out. A hornet got the mule, and the mule went west with the other one."),
    (COBB, "It'll be down in the bottom corner somewhere, past the long grass. That was good iron. It was going to Brisa, up in Windehus."),
    (COBB, "If it's still in one piece I'd see you right. And I'm open. I'm always open. I can't shut, it's a cart."),
)
COBB_SAYS = {
    "stone": ((COBB, "That beacon went out the night Harrow came down off the tops. Big grey lad. He walks over a field, and it wants no ploughing."),
              (COBB, "I'm not saying anything. I'm saying it was warm, and now it's gone.")),
    "lit": ((COBB, "Look at that. I could sell by that. I could sell all night."),),
    "": ((COBB, "Still here. Still open."),),
}
GOODS_BACK = (
    (COBB, "That's it! That's my iron! And... no, that was the cheese. I'll let you have the cheese."),
    (COBB, "The mill's cart is coming down for it in the morning. Brisa'll have it on her shelves before you've found the place."),
)
IN_THE_WAGON = (
    ("", "Cobb's other cart. The harness has been bitten through, and there's no sign of the mule."),
    ("", "Something has papered the inside of it from end to end, and is humming."),
)
WAGON_WON = (
    ("", "Under the paper there are four breastplates, a stack of little round shields, and a very old cheese."),
    ("", "Took Cobb's goods."),
)
THE_RAM = (
    ("", "A ram is standing in the middle of the road. It might have been there since the road was."),
    ("Temur", "Korward said to guard, if one of them lowers its head."),
    ("Retri", "He did, didn't he."),
)
THE_RAM_AGAIN = (("", "It hasn't moved. It has had time to think about them, though."),)
THE_RAM_GOES = (("", "It gives the matter some thought, and goes and stands somewhere else."),)
THE_PACK = (
    ("", "Something grey gets up out of the grass by the road. It looks at them, and puts its head back."),
    ("Temur", "It's going to call the others."),
    ("Retri", "That one first, then."),
)
THE_PACK_AGAIN = (("", "It has been waiting for them. It puts its head back."),)
THE_PACK_GOES = (("", "The grass shuts behind them. A long way off, whatever they were calling thinks better of it."),)
NO_STONE = (
    ("", "The beacon of the Mill Road. The glass is clean, and the brass has been polished, and there's nothing in it at all."),
    ("Temur", "\"The stone keeps the road, and the road keeps the town.\" It ran on a blue stone. A little one, as long as I can remember."),
    ("Retri", "And now there's a hole the shape of one."),
    ("Temur", "Somebody's had it away. There's an old watch over the bridge, by the river. If anybody saw..."),
)
STILL_NO_STONE = (("", "An empty setting, about as long as a thumb. It's still a little warm."),)
SET_IT = (("", "The stone goes back into its setting with a click, as if it had only been out for a walk."),)
BEACON_LIT = (
    ("Temur", "They'll see that from the mill. They'll be standing out on the step."),
    ("Retri", "That's all of them. That's the job."),
    ("", "Behind the glass there's a hook, and on the hook a key, with a paper tag. THE OLD STAIR."),
    ("", "Out in the long grass, things are moving off. Nothing will come near the road while the beacon burns."),
)
HE_FOLLOWED = (("", "Something large lies down in the light, and puts its nose under its tail."),)
CHARCOAL = (
    ("", "The door stands open. Behind it there's only the roof. Over it there are letters, cut a hand high."),
    ("Temur", "\"The watch keeps the road.\" That's a soldier's spelling, on good Selvar lettering. Somebody was proud of it."),
    ("", "And under that, a good deal newer, in charcoal: \"BEACON STONE GONE. BIG PRINTS, NORTH-WEST, UP TO THE HOLLOW."),
    ("", "\"IT'S HARROW AGAIN. HE FEELS THE COLD. LET HIM KEEP IT TILL SPRING.\""),
    ("Temur", "It's nearly harvest."),
    ("Retri", "How big was Harrow, the last time you saw him?"),
    ("Temur", "...I was seven. I thought he was a hill."),
)
CHARCOAL_AGAIN = (("", "\"BIG PRINTS, NORTH-WEST, UP TO THE HOLLOW. IT'S HARROW AGAIN. HE FEELS THE COLD.\""),)
FAST_ASLEEP = (
    ("", "He's asleep, nose to tail, in a bed he has trodden for himself. Something blue is shining through his fur."),
    ("Temur", "(That's Harrow. That's the beacon's stone.)"),
    ("Retri", "(He's using it for a hot brick.)"),
)
TAKING_IT = (
    ("Retri", "(Gently...)"),
    ("", "It comes out like a loaf out of an oven. One yellow eye opens, and watches it go."),
)
TAKING_IT_AGAIN = (("", "He's asleep again, with one paw on it this time."),)
HE_GIVES_UP = (
    ("", "Harrow sits down. He looks at the stone, and he looks at them, and lets out a very long breath."),
    ("Retri", "It's wanted, big lad. Come and lie under it. There'll be enough to go round."),
    ("", "Took the beacon's stone. It's as warm as bread."),
)
WARM_AGAIN = (("", "Harrow, in the light of the beacon, with his feet twitching. He's getting enough to go round."),)
WEST = (
    ("", "A carter's gate, on the latch. Past it the road goes off round the end of the ridge."),
    ("Retri", "The west road. That's me, once the lamps are lit and the mill has its bearings."),
    ("Temur", "Four days?"),
    ("Retri", "Four days round. The way I came was a morning, and there's a mountain sitting in it."),
)
WEST_DELIVERED = (
    ("Retri", "The mill has its bearings. I could shut this behind me and be home in four days."),
    ("Temur", "You could."),
    ("Retri", "...I'd like to know what's the matter with your water, first."),
)
WEST_LATER = (
    ("Retri", "Four days, and I'm home."),
    ("Temur", "Go on, then. I mean it."),
    ("Retri", "So do I. When we've seen what's upriver. It won't stop at the ridge."),
)
STAIR_SHUT = (("", "A gate, across the foot of a stair that goes straight up through the cliff. A board says: SHUT WHILE THE BEACON'S DARK. KEY'S IN THE BEACON."),)
STAIR_OPEN = (("", "The key turns as if it had been oiled yesterday. Up the stair, and it's Mill Country."),)
SIGNS = {
    "bridge": "OVER THE BRIDGE: THE OLD WATCH. Under it, smaller: MIND YOUR HEAD.",
    "beacon": "WINDEHUS BY THE ROAD. A second arm, WINDEHUS BY THE STAIR, has been turned to face the ground.",
    "west": "THE WEST ROAD. ROUND THE RIDGE, FOUR DAYS. Somebody has scratched under it: BY CART.",
    "town": "WINDEHUS. In smaller letters: GOOD BREAD.",
}


def progress_of(app):
    return app.cave_story.get("mill_road") or M.fresh_progress()


def goods_for_sale(app):
    """What was on the lost wagon has got to Brisa's shelves."""
    return progress_of(app)["goods"] == "returned"


def mill_owes(app):
    """(lamps, whether the beacon is one of the things, gold) that the mill hasn't paid for yet."""
    p = progress_of(app)
    lamps = max(0, len(p["lamps"]) - p["paid"])
    beacon = p["beacon"] and p["paid"] <= len(M.LAMPS)
    return lamps, beacon, lamps * LAMP_PAY + beacon * BEACON_PAY


def news(app, key):
    """What this person in town has to say about the road, the first time they are asked after it has happened. Or None."""
    p, (what, lines) = progress_of(app), townsfolk.FROM_THE_ROAD.get(key, ("", ()))
    if not lines or f"told {key}" in p["read"] or not (p["beacon"] if what == "beacon" else p["goods"] == "returned"):
        return None
    p["read"].append(f"told {key}")
    return lines


def mill_pays(app, father):
    """The miller settles up for the lamps. The lines of it."""
    lamps, beacon, gold = mill_owes(app)
    first, p = not progress_of(app)["paid"], app.cave_story["mill_road"]
    p["paid"] = len(p["lamps"]) + p["beacon"]
    app.gold += gold
    if beacon:
        lines = [(father, "The beacon's lit. I stood out on the step and looked at it like a fool. I haven't done that since Temur was small enough to carry."),
                 ("Temur", "You dropped me."), (father, "Once.")]
    else:
        lines = [(father, f"There's {'a lamp' if lamps == 1 else f'{lamps} lamps'} lit on the road. I can count them from the sails.")]
    if first:
        lines += [("Retri", "Branto sent the oil."), (father, "Then the mill pays for the lighting of it. It always has.")]
    return [*lines, ("", f"+{gold} gold")]


class MillRoad(Underground):
    title, tag = M.NAME, TAG
    puzzle = choice = None

    # How a reel is run, and the view with it, are the Drovers' Road's.
    play, hurry_scene, update_scene = DroversRoad.play, DroversRoad.hurry_scene, DroversRoad.update_scene
    _pan, _on, _home, _once, follow = DroversRoad._pan, DroversRoad._on, DroversRoad._home, staticmethod(DroversRoad._once), DroversRoad.follow
    _mover, _drop, _put, _fight = DroversRoad._mover, DroversRoad._drop, DroversRoad._put, DroversRoad._fight
    say, with_temur, _first = DroversRoad.say, DroversRoad.with_temur, DroversRoad._first

    def __init__(self, app, assets, scale):
        super().__init__(app, assets / "mill-road", scale, lambda: ((), ()), size=(M.WIDTH, M.HEIGHT), floor=M.floor(False),
                         strips=tuple((57, y, 61, min(y + 8, M.HEIGHT)) for y in range(7, M.HEIGHT, 8)), lamps=())
        self.assets, self.strips = assets, self.boxes
        self.catch, self.turned = assets / "audio" / "trail-lamp.wav", assets / "audio" / "gate-raise.wav"
        self.items, self.movers, self.beasts = {}, [], {}
        self.glow = {}                                       # light on the ground: {key: (picture, x, y of its middle)}
        self.faces = None                                    # Cobb's, {facing: standing picture}
        self.camera = self.reel = None
        self.pending = self.fighting = self.aftermath = None
        self.beat = (-1, -1)
        self.stepped = M.FROM_FIELDS                         # where they were when a fight began

    # --- what they have done -------------------------------------------------------------------------------------------
    @property
    def progress(self):
        """Read this freely; change it through record()."""
        return progress_of(self.app)

    def record(self, *flags, goods=None, **found):
        progress = self.app.cave_story.setdefault("mill_road", M.fresh_progress())
        for flag in flags:
            progress[flag] = True
        if goods:
            progress["goods"] = goods
        for key, value in found.items():
            if value not in progress[key]:
                progress[key].append(value)

    def location(self):
        return f"{M.NAME} \u00b7 {M.zone(self.app._world_tile())}"

    def objective(self):
        a, p = self.app, self.progress
        first = a.windehus.errand() if a.cave_story.get("mill_reunion") else "Follow the road to Windehus"
        if p["beacon"]:
            job = ""
        elif p["stone"]:
            job = "Put the stone back in the beacon"
        elif len(p["lamps"]) == len(M.LAMPS):
            job = "Find the beacon's stone"
        else:
            job = f"Road lamps lit: {len(p['lamps'])} of {len(M.LAMPS)}"
        return "\n".join(filter(None, (first, job)))

    # --- coming and going -------------------------------------------------------------------------------------------------
    def enter(self, from_town=False):
        self.arrive(*(M.FROM_TOWN if from_town else M.FROM_FIELDS), "down" if from_town else "up")
        if not self.progress["entered"]:
            self.record("entered")
            self.say(*(COMING_LATE if self.app.cave_story.get("mill_reunion") else COMING_IN))

    def arrive(self, x, y, direction):
        self._lay()
        super().arrive(x, y, direction)

    def exit_at(self, tile):
        return tile in M.TO_FIELDS or tile in M.TO_TOWN

    def leave(self):
        super().leave()
        self._drop(self.movers)
        self.app.dialogue_actors.pop(COBB.casefold(), None)
        self.items.clear()
        self.camera = self.reel = self.pending = self.fighting = self.aftermath = None

    def _lay(self):
        """What can be walked on, as things stand."""
        p = self.progress
        self.floor = M.floor(p["stair"]) | (M.BEAST if p["stone"] else frozenset())
        self.floor -= (M.BY_THE_LIGHT if p["beacon"] else frozenset()) | ({M.TRADER} if p["cart"] else frozenset())

    def odds(self, tile):
        return M.odds(tile, self.progress["beacon"])

    @property
    def spawn(self):
        """Where a beaten party wakes: by the shrine, once they have got as far as that."""
        x, y = M.FROM_FIELDS if self.app._world_tile()[0] > 40 and self.app._world_tile()[1] > M.UPPER else RESUME
        return (x + .5) * TILE, (y + .5) * TILE

    # --- what stands here ----------------------------------------------------------------------------------------------------
    def _place(self):
        self.items.clear()
        self._drop(self.movers)
        self.boxes = () if self.app.meadow_wind.living else self.strips           # the living grass paints the river too
        super()._place()
        self._cast()
        self.sync()

    def _stand(self):
        a = self.app
        middle = lambda x: (x + .5) * TILE
        # Light, on the ground and under everybody. The living grass lays it on for itself.
        self.lit = {("light", n): (middle(x), (y + 1) * TILE - 4) for n, (x, y) in enumerate(M.LAMPS)}
        self.lit.update({"beacon light": (36 * TILE, 37 * TILE - 6), "stone light": (9 * TILE, 11 * TILE - 4)})
        if not a.meadow_wind.living:
            for key, (x, y) in self.lit.items():
                a.canvas.tag_lower(self._put(key, None, x, y, "center"), a.player_item)
        for n, (x, y) in enumerate(M.LAMPS):
            yield (y + 1) * TILE, self._put(("lamp", n), None, middle(x), (y + 1) * TILE + 1)
        for x, y in M.SIGNS:
            yield (y + 1) * TILE, self._put(("sign", x), "signpost", middle(x), (y + 1) * TILE)
        for name, left, right, row, sprite in (("beacon", 35, 37, 36, None), ("cart", 27, 29, 38, "cart"), ("wagon", 15, 18, 46, "wagon"),
                                               ("tower", 61, 66, 36, "watchtower")):
            yield (row + 1) * TILE, self._put(name, sprite, (left + right) * TILE / 2, (row + 1) * TILE)
        for (x, y), sprite in (((14, 46), "crate"), ((18, 46), "crates"), ((42, 0), "gatepost"), ((46, 0), "gatepost"), ((41, 0), "hedge"), ((47, 0), "hedge")):
            yield (y + 1) * TILE, self._put((sprite, x), sprite, middle(x), (y + 1) * TILE)
        for left, foot in ((49, 9), (53, 10)):
            yield foot * TILE, self._put(("hay", left), "haystack", (left + 1) * TILE, foot * TILE)
        x, y = M.WEST_GATE
        yield (y + 1) * TILE, self._put("west gate", "west-gate", middle(x), (y + 1) * TILE + 2)
        (left, y), _ = sorted(M.STAIR_GATE)
        yield (y + 1) * TILE, self._put("stair gate", None, (left + 1) * TILE, (y + 1) * TILE)
        for (x, y), (key, _) in M.CHESTS.items():
            yield (y + 1) * TILE, self._put(("chest", key), None, middle(x), (y + 1) * TILE)
        x, y = M.SHRINE
        shrine = self._image(a.save_sphere_frames[0], middle(x), middle(y), "center")
        a.canvas.addtag_withtag("save_sphere", shrine)
        yield (y + 1) * TILE, shrine
        yield 11 * TILE, self._put("harrow", None, 9 * TILE, 11 * TILE)
        yield 37 * TILE + .1, self._put("harrow warm", None, 40.5 * TILE, 37 * TILE)
        yield 39 * TILE + .1, self._cobb()

    def _cobb(self):
        """On the cart, or standing beside it."""
        a = self.app
        if self.faces is None:
            self.faces = {way: frames[0] for way, frames in a._load_player("cobb").items()}
            portrait = self.assets / "portraits" / "cast" / "cobb.png"
            if portrait.is_file():
                a.dialogue.register_portrait(COBB, portrait)
        x, y = ((M.TRADER[0] + .5) * TILE, (M.TRADER[1] + .5) * TILE) if self.progress["cart"] else ON_THE_CART
        item = self.items["cobb"] = self._image(self.faces["down"], x, y, "center")
        a.dialogue_actors[COBB.casefold()] = item, M.TRADER, self.faces
        return item

    def sync(self):
        """Make everything that changes look the way the story says it does."""
        c, p = self.app.canvas, self.progress
        self.glow.clear()

        def show(key, name):
            if key in self.lit:
                self._shine(key, name)
            else:
                c.itemconfigure(self.items[key], image=self.scaled(name) if name else "", state="normal" if name else "hidden")

        for n in range(len(M.LAMPS)):
            show(("lamp", n), "lamp-0" if n in p["lamps"] else "lamp")
            show(("light", n), "lamp-light" if n in p["lamps"] else None)
        show("beacon", "beacon-lit" if p["beacon"] else "beacon")
        show("beacon light", "beacon-light" if p["beacon"] else None)
        show("harrow", None if p["stone"] else "harrow-asleep-0")
        show("stone light", None if p["stone"] else "stone-light")
        show("harrow warm", "harrow-warm-0" if p["beacon"] else None)
        show("stair gate", "stair-gate-3" if p["stair"] else "stair-gate-0")
        for key, _ in M.CHESTS.values():
            c.itemconfigure(self.items["chest", key], image=self.app.chest_images[int(key in p["chests"])], state="normal")
        self.beat = (-1, -1)

    def _shine(self, key, name):
        """Light on the ground, or none any more."""
        if name:
            self.glow[key] = name, *self.lit[key]
        else:
            self.glow.pop(key, None)
        if key in self.items:
            self.app.canvas.itemconfigure(self.items[key], image=self.scaled(name) if name else "", state="normal" if name else "hidden")

    def _cast(self):
        """The animals that can be seen waiting."""
        self.waiting = {kind: [self._beast(*spot) for spot in spots] for kind, spots in WAITING.items() if not self.progress[kind]}

    def _frames(self, kind):
        if kind not in self.beasts:
            a, strip = self.app, self.picture(f"beast-{kind}")
            w, h = strip.width() // 8, strip.height()

            def cut(n):
                image = tk.PhotoImage(master=a.root, width=w * 2, height=h * 2)
                image.tk.call(image, "copy", strip, "-from", n * w, 0, (n + 1) * w, h, "-zoom", 2)
                return image                                # two to a dot, as people are: not the scenery's three

            self.beasts[kind] = {"right": [cut(n) for n in range(4)], "left": [cut(n) for n in range(4, 8)]}
        return self.beasts[kind]

    def _beast(self, kind, x, y, way):
        rate = 9 if "hornet" in kind else 2.4

        def look(mover, now):
            frames = self._frames(kind)["left" if mover.way == "left" else "right"]
            return frames[(0, 1, 2, 3, 2, 0)[int(now * (11 if mover.running else rate) + x) % 6]]

        mover = self._mover(x, y, look, way)
        mover.lift = 7 if "hornet" in kind else 0
        return mover

    # --- every frame -------------------------------------------------------------------------------------------------------------------------
    def render(self, camera):
        a, c, s = self.app, self.app.canvas, self.scale
        now = time.monotonic()
        for mover in self.movers:
            near = mover.shown and -60 < mover.x - camera[0] < 380 and -40 < mover.y - camera[1] < 250
            if near:
                self._look(mover, now)
                c.coords(mover.item, (mover.x - camera[0]) * s, (mover.y - mover.lift - camera[1]) * s)
                a.field_walkers.append((mover.x, mover.y, mover.item))
            c.itemconfigure(mover.item, state="normal" if near else "hidden")
        super().render(camera)

    def _look(self, mover, now):
        picture = mover.look(mover, now)
        if picture is not mover.picture:
            mover.picture = picture
            self.app.canvas.itemconfigure(mover.item, image=picture)

    def animate(self, now):
        super().animate(now)
        c, a = self.app.canvas, self.app
        flame, breath = int(now / FLAME_SECONDS) % 6, int(now / BREATH_SECONDS) % 2
        was, self.beat = self.beat, (flame, breath)
        if flame != was[0]:
            for n in self.progress["lamps"]:
                c.itemconfigure(self.items["lamp", n], image=self.scaled(f"lamp-{(flame + n) % 6}"))
        if breath != was[1]:
            for key, name in (("harrow", "harrow-asleep"), ("harrow warm", "harrow-warm")):
                if c.itemcget(self.items[key], "state") != "hidden":
                    c.itemconfigure(self.items[key], image=self.scaled(f"{name}-{breath}"))
        if a.screen == "game" and a.field_step is None and self.drawn is not None:
            for mover in self.movers:
                if mover.shown and -60 < mover.x - self.drawn[0] < 380 and -40 < mover.y - self.drawn[1] < 250:
                    self._look(mover, now)

    # --- walking into things ------------------------------------------------------------------------------------------------------------------------
    def on_step(self, tile):
        """Start whatever this step walks into. True if it did."""
        p = self.progress
        for kind, scene, again in (("cart", AT_THE_CART, AT_THE_CART_AGAIN), ("ram", THE_RAM, THE_RAM_AGAIN), ("pack", THE_PACK, THE_PACK_AGAIN)):
            if tile in M.AMBUSH[kind] and not p[kind]:
                self._met(kind, tile, scene if self._first(kind) else again)
                return True
        if M.zone(tile) == "The Old Watch" and "mountain" not in p["read"]:
            self._first("mountain")
            self.say(*UNDER_THE_MOUNTAIN)
            return True
        if tile[1] < 12 and tile[0] > 38 and "hay" not in p["read"] and not self.app.cave_story.get("mill_reunion") and self.with_temur():
            self._first("hay")
            self.say(*NEARLY_THERE)
            return True
        return False

    def _met(self, kind, tile, lines):
        """The view goes over to whoever is waiting, and they say what there is to say about it."""
        self.stepped = tile
        beasts = self.waiting[kind]
        for beast in beasts:
            beast.way = "left" if beast.x > self.app.x else "right"
        x, y = sum(b.x for b in beasts) / len(beasts) / TILE - .5, sum(b.y for b in beasts) / len(beasts) / TILE - .5
        half = lambda: tuple((p + q) / 2 for p, q in zip(self._home(), self._on(x, y + 1.5)()))
        self.play([(0, .7, self._pan(half))], lambda: self.say(*lines, then=lambda: self._fight(kind)))

    # --- the fights ------------------------------------------------------------------------------------------------------------------------------------------------------
    def battle(self, party_size, battle_args):
        from battle import CHAFF_HORNET, HEDGE_HOWLER, HarrowBattle, MILLSTONE_RAM, MillBattle, mill_encounter, SORREL_WOLF, THISTLE_HORNET
        self.fighting, self.pending = self.pending, None
        if self.fighting == "beast":
            return HarrowBattle(**battle_args)
        foes = {"cart": [SORREL_WOLF, THISTLE_HORNET], "ram": [MILLSTONE_RAM], "pack": [HEDGE_HOWLER, CHAFF_HORNET],
                "wagon": [THISTLE_HORNET] * 3}.get(self.fighting)
        if foes is None:
            foes = mill_encounter(self.app.encounters.rng, party_size, self.app._world_tile()[1] < M.UPPER)
        return MillBattle(foes[:party_size + 1], **battle_args)

    def finish_battle(self, model, outcome):
        kind, self.fighting = self.fighting, None
        self.camera = self.app.stage.camera = None
        if kind and outcome == "victory":
            self.aftermath = kind
            self.record(WON[kind])
            if kind == "wagon":
                self.record(goods="found")
        elif kind and outcome == "fled":
            x, y = M.way_back(kind, self.stepped)
            self.app.x, self.app.y = (x + .5) * TILE, (y + .5) * TILE

    def after_battle(self):
        kind, self.aftermath = self.aftermath, None
        if kind in self.waiting:
            self._they_run(kind)
        elif kind == "wagon":
            self.say(*WAGON_WON)
        elif kind == "beast":
            self.say(*HE_GIVES_UP, then=self._stone_taken)

    def _they_run(self, kind):
        """Whoever was waiting clears off, away from the party."""
        beasts = self.waiting.pop(kind)
        starts = [(b.x / TILE - .5, b.y / TILE - .5) for b in beasts]

        def off(p):
            for (x, y), beast in zip(starts, beasts):
                beast.running = True
                beast.along([(x, y), (x + (13 if x * TILE > self.app.x else -13), y - 1.5)], p ** 1.4)
                beast.shown = p < 1

        def gone():
            self._drop(beasts)
            if kind == "cart":
                self._cobb_gets_down()
            else:
                self.follow()
                self.say(*(THE_RAM_GOES if kind == "ram" else THE_PACK_GOES))

        self.play([(0, 1.5 if kind != "ram" else 2.6, off)], gone)

    def _cobb_gets_down(self):
        c, cobb = self.app.canvas, self.items["cobb"]
        (x0, y0), (x1, y1) = ON_THE_CART, ((M.TRADER[0] + .5) * TILE, (M.TRADER[1] + .5) * TILE)

        def hop(p):
            x, y = x0 + (x1 - x0) * p, y0 + (y1 - y0) * p - 40 * p * (1 - p)
            self.places = [(item, x, y) if item == cobb else (item, px, py) for item, px, py in self.places]
            self.drawn = None

        def down():
            self._lay()
            self.follow()
            self.say(*COBB_SAVED, then=self._shop)

        self.play([(0, .8, self._pan(self._on(29, 39))), (.5, .45, hop)], down)

    # --- the lamps ------------------------------------------------------------------------------------------------------------------------------------------------------
    def _light(self, n, *, quietly=False):
        c, a = self.app.canvas, self.app
        self.record(lamps=n)
        c.itemconfigure(self.items["lamp", n], image=self.scaled("lamp-0"))
        self._shine(("light", n), "lamp-light")
        a._play_sfx(self.catch, volume=.35 if quietly else .7)
        if quietly:
            return
        lit = len(self.progress["lamps"])
        a._update_world(force=True)                          # there is one fewer to find
        if lit == 1:
            self.say(*FIRST_LAMP)
        elif lit == len(M.LAMPS):
            self.say(*LAST_LAMP)

    def _at_beacon(self):
        p = self.progress
        if p["beacon"]:
            self.say(("", "It hums, very quietly, if you put your hand on the glass."))
        elif p["stone"]:
            self.say(*SET_IT, then=self._light_the_beacon)
        else:
            self.say(*(NO_STONE if self._first("beacon") else STILL_NO_STONE))

    def _light_the_beacon(self):
        """The beacon first, and then every lamp along the road that he hadn't got to, both ways from it."""
        a = self.app
        dark = [n for n in range(len(M.LAMPS)) if n not in self.progress["lamps"]]
        beats = [(.2, 0, self._once(self._it_takes)), (0, .8, self._pan(self._on(35, 34)))]
        at = 1.6
        for n in dark:
            beats.append((at, 0, self._once(lambda n=n: self._light(n, quietly=True))))
            at += .28
        # Up over the cliff, along the road to town, and home again.
        beats += [(1.5, 1.6, self._pan(self._on(27, 22))), (3.2, 1.6, self._pan(self._on(41, 9))), (5.4, 1.2, self._pan(self._home))]

        def done():
            self.record("beacon")
            self._lay()
            self.sync()
            self.follow()
            self.say(*BEACON_LIT, *HE_FOLLOWED)

        if a._world_tile() in M.BY_THE_LIGHT:                # nobody is lain down on
            a.x, a.y = (37 + .5) * TILE, (37 + .5) * TILE
        self.play(beats, done)

    def _it_takes(self):
        c = self.app.canvas
        c.itemconfigure(self.items["beacon"], image=self.scaled("beacon-lit"))
        self._shine("beacon light", "beacon-light")
        self.app._play_sfx(self.catch, volume=.9)

    def _at_stair(self):
        if not self.progress["beacon"]:
            self.say(*STAIR_SHUT)
            return
        a = self.app
        leaf = lambda n: self._once(lambda: a.canvas.itemconfigure(self.items["stair gate"], image=self.scaled(f"stair-gate-{n}")))

        def open_():
            self.record("stair")
            self._lay()
            self.follow()

        go = lambda: self.play([(.1, 0, self._once(lambda: a._play_sfx(self.turned, volume=.6)))]
                               + [(.2 + n * GATE_SECONDS, 0, leaf(n)) for n in (1, 2, 3)] + [(1, 0, self._once(lambda: None))], open_)
        self.say(*STAIR_OPEN, then=go)

    # --- Harrow -----------------------------------------------------------------------------------------------------------------------------------------------------------
    def _take_the_stone(self):
        self.stepped = self.app._world_tile()
        self.say(*(TAKING_IT if self._first("taking") else TAKING_IT_AGAIN), then=lambda: self._fight("beast"))

    def _stone_taken(self):
        self._lay()
        self.sync()
        self.app._update_world(force=True)

    # --- Cobb -------------------------------------------------------------------------------------------------------------------------------------------------------------
    def _shop(self):
        self.app._open_shop(traders.COBB)

    def _at_wagon(self):
        p = self.progress
        if p["wagon"]:
            self.say(("", "Straw, and a good deal of grey paper. Whatever made it isn't coming back."))
        elif self._first("wagon"):
            self.say(*IN_THE_WAGON)
        else:
            self.stepped = self.app._world_tile()
            self.say(("", "It stops humming."), then=lambda: self._fight("wagon"))

    def _talk_to_cobb(self):
        a, p = self.app, self.progress
        x, y = a._world_tile()
        way = "down" if y > M.TRADER[1] else "up" if y < M.TRADER[1] else "right" if x > M.TRADER[0] else "left"
        a.canvas.itemconfigure(self.items["cobb"], image=self.faces[way])
        if p["goods"] == "found":
            self.record(goods="returned")
            a.gold += COBB_PAY
            a._receive_loot("Ether", 1)
            lines = (*GOODS_BACK, ("", f"+{COBB_PAY} gold  \u00b7  +1 Ether"))
        else:
            lines = COBB_SAYS["lit" if p["beacon"] else "" if p["stone"] else "stone"]
        self.say(*lines, then=self._shop)

    # --- what they can press ----------------------------------------------------------------------------------------------------------------------------------------------------------
    def _thing(self, tile):
        """(what is on the prompt, what pressing it does) for a tile, or None."""
        a, p = self.app, self.progress
        if tile in M.LAMPS:
            n = M.LAMPS.index(tile)
            return None if n in p["lamps"] else ("LIGHT", lambda: self._light(n))
        if tile == M.SHRINE:
            return "SAVE", lambda: a._open_save_slots("save")
        if tile in M.CHESTS:
            return None if M.CHESTS[tile][0] in p["chests"] else ("OPEN", lambda: self._open_chest(tile))
        if tile in M.SIGNS:
            return "READ", lambda: self.say(("", SIGNS[M.SIGNS[tile]]))
        if tile in M.BEACON:
            return "INSPECT" if p["beacon"] or not p["stone"] else "SET THE STONE", self._at_beacon
        if tile in M.STAIR_GATE and not p["stair"]:
            return "UNLOCK" if p["beacon"] else "READ", self._at_stair
        if tile == M.TRADER and p["cart"]:
            return "TALK", self._talk_to_cobb
        if tile in M.CART:
            return "INSPECT", lambda: self.say(("", "A cart, with a wheel off, and a plank across it for a counter."))
        if tile in M.WAGON:
            return "INSPECT" if p["wagon"] or "wagon" not in p["read"] else "OPEN IT UP", self._at_wagon
        if tile in M.TOWER:
            return "READ", lambda: self.say(*(CHARCOAL if self._first("charcoal") else CHARCOAL_AGAIN))
        if tile in M.BEAST and not p["stone"]:
            if "harrow" in p["read"]:
                return "TAKE THE STONE", self._take_the_stone
            return "LOOK", lambda: (self._first("harrow"), self.say(*FAST_ASLEEP))
        if tile in M.BY_THE_LIGHT and p["beacon"]:
            return "LOOK", lambda: self.say(*WARM_AGAIN)
        if tile == M.WEST_GATE:
            story = a.cave_story
            return "LOOK", lambda: self.say(*(WEST_LATER if story.get("call_stone_lead") else WEST_DELIVERED if story.get("mill_reunion") else WEST))
        return None

    def hint(self, tile):
        thing = self._thing(tile)
        return thing[0] if thing else None

    def interact(self):
        """Use whatever the party is facing. True if there was something."""
        thing = self._thing(self.app._facing_tile())
        if thing is None:
            return False
        thing[1]()
        return True

    def _open_chest(self, tile):
        a, (key, (_, item, count)) = self.app, M.CHESTS[tile]
        a._receive_loot(item, count)
        self.record(chests=key)
        a.canvas.itemconfigure(self.items["chest", key], image=a.chest_images[1])
        self.say(("", item_gain_text(loot_name(item), count)))
