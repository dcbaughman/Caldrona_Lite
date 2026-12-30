"""The Mill Road: the visit. Where everything stands is in mill_road_map.py, and how its animals fight in battle.MillBattle.

It lies between the Sunrest fields and Windehus, and it is what Retri was sent over the mountain to do besides the bearings:
ten road lamps, dark for weeks, and a beacon halfway with nothing in it. None of that has to be done to get to Windehus. The
road goes by all of it.

How it works. In the burner of every lamp there is a chip of the same blue stone the beacon has, and light with that in it
keeps wild things off, by day as well. While the beacon burns the lamps wake from it by themselves, and burn blue. Nobody in
Windehus had touched one for as long as anybody remembers, so when the beacon went dark they had to send over the ridge for
somebody who knew how. One that has been filled by hand burns gold, off its own oil, whatever the beacon is doing.
    a lamp             lit by hand it keeps its own stretch of the road at once (M.STRETCH), sounds the next note up, and
                       gets the two of them talking. The mill pays for those, and has something put by for all ten
    the cart           a trader, Cobb, on top of a cart with a wheel off, and two animals walking round it
    the beacon         its stone is gone. With it back, whatever lamps are dark wake up blue, nothing comes near the road, and
                       a drawer in the foot of it has the key to the gate at the bottom of the old stair
    the old watch      over the bridge, under the mountain: a chest, and who took the stone the last time, in charcoal
    the lost wagon     Cobb's other cart. Its last wheel mends the first one, and its iron goes to Brisa's shelves in Windehus
    the climb          a hay golem that has nowhere else to be, and up in Mill Country something that calls its friends
    the hollow         Harrow, asleep round the beacon's stone. The prints go all the way to him (M.HIS_WAY). He takes it when
                       he is cold. It is nearly harvest, and the ground there has gone cold: the hill's warmth is following the
                       red stone upriver. With the beacon lit he comes and lies by it, and the party can rest against him
    the river          the spring's, so it is as foul as the well in Windehus until that has been put right (field_grass.MURK)
    the west road      Retri's way home: four days, round the end of the ridge. The end of the cave he came in by is the end
                       that fell in; this one, the Sunrest end, is open

A scene is a Reel, and whoever moves in one a
Mover, as on the Drovers' Road (drovers_road.py). Progress is app.cave_story["mill_road"] (mill_road_map.fresh_progress).
"""
from math import hypot
import time
import tkinter as tk

import brothers
from bunk_rest import InnRest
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
LAMP_PAY, BEACON_PAY, COBB_PAY = 25, 100, 120                  # gold: for each lamp lit by hand, for the beacon, and for the lost goods
COBB_THANKS = (("Potion", 2), ("Remedy", 1))                   # for getting him down off his cart
TUFT = "harrow_tuft"                                           # what always comes off Harrow
GLASS = "lamplighters_glass"                                   # what the mill has put by for whoever lights all ten by hand
STRONG = 18                                                    # from this level on, nothing that is waiting here stays to fight
FLAME_SECONDS, BREATH_SECONDS, GATE_SECONDS = .13, 1.1, .16
WON = {"cart": "cart", "ram": "ram", "pack": "pack", "wagon": "wagon", "beast": "stone"}      # a fight, and what winning it settles
ON_THE_CART = 28 * TILE, 37 * TILE + 2                         # where Cobb's middle is, till it is safe to get down
WAITING = {                                                    # who can be seen from outside each fight: (which, x, y, facing)
    "cart": (("ditch-badger", 25.4, 39.3, "right"), ("burr-crow", 30.6, 37.4, "left")),
    "ram": (("hay-golem", 14, 24.2, "left"),), "pack": (("scarecrow-stalk", 31, 17.6, "left"),)}

UP_AHEAD = (("", "A beacon, with nothing in it. From here to there, a lamp at every bend, and not one of them lit."),)
COMING_IN = (
    ("Temur", "They were burning when I left. You could see them from our kitchen."),
    ("Retri", "Ten lamps, a beacon, and the bearings to the mill. That's the job."),
    ("Retri", "Why send over the ridge for it, though? It's oil and a match."),
    ("Temur", "Nobody here's ever lit one. They wake by themselves, off the beacon."),
    ("Retri", "Where I'm from, if a lamp's out, somebody goes and looks. Come on."),
)
COMING_LATE = (
    ("Retri", "The road lamps. I told Branto I'd see to these."),
    ("Temur", "How long ago was that?"),
    ("Retri", "...Let's not write and tell him."),
    ("Temur", "Nobody here would know how. They wake by themselves, off the beacon."),
)
FIRST_LAMP = (
    ("", "He wipes the glass, and fills it from the can. In the burner there's a chip of blue stone, no bigger than a tooth."),
    ("", "The flame catches on it, and holds. Out in the grass, something that had been following them goes home."),
    ("Temur", "That's all there is to it?"),
    ("Retri", "That's all there is to it. You just have to be there."),
    ("Retri", "Nothing'll trouble this bit of road now."),
)
# What the next ones get them talking about, by how many are lit. It is Temur he is talking to, so without Temur he just lights them.
LAMP_TALK = {
    2: (("Temur", "Do you always talk to them?"), ("Retri", "Somebody's got to. Branto swears at his.")),
    3: (("Retri", "Ena says a lamp's a promise with oil in it."), ("Temur", "Who's Ena?"),
        ("Retri", "She was still up on our ridge when the cave came down. I lit those for her.")),
    4: (("Temur", "I used to count these out of the window, when I couldn't sleep. I never got past six."), ("Retri", "What's wrong with seven?"),
        ("Temur", "Nothing. I was asleep.")),
    5: (("Retri", "Halfway."), ("Temur", "You're enjoying this."), ("Retri", "It's the first thing since the cave that's done what I expected.")),
    6: (("", "He tips the can to see how much there is, and doesn't say."), ("Temur", "Is there enough?"),
        ("Retri", "Branto filled it. There'll be enough, and he'll have written down how much.")),
    7: (("Temur", "Any of us could have walked out here with a can. Any night."), ("Retri", "What stopped you?"),
        ("Temur", "I suppose we all thought somebody would.")),
    8: (("Temur", "If they all went out at once. Everywhere. Which would you do first?"), ("Retri", "The nearest.")),
    9: (("Temur", "One more."), ("Retri", "Don't count them out loud. That's when they go out.")),
}
LAST_LAMP = (("", "Ten. Behind them the road runs back to the fields like beads on a string, and nothing in the grass beside it makes a sound."),)
THE_BEACON_NEXT = (("Retri", "That's all of them by hand. That leaves the beacon."),)
NOT_BORROWED = (("Retri", "There. If that stone goes for another walk, these won't even notice."),)
FIRST_FILLED = (
    ("", "It's burning already, blue, off the beacon. He fills it all the same, and the flame goes gold."),
    ("Temur", "It didn't need that."),
    ("Retri", "It did last month."),
)
RIVER_FOUL = (
    ("", "The river keeps the road company here. It's the colour of old tea, and it smells like a drain."),
    ("Temur", "That's our spring, out of the cliff under Windehus. You could see the bottom when I left."),
    ("Retri", "Is your well off the same spring?"),
    ("Temur", "...Yes."),
)
RIVER_CLEAR = (
    ("", "The river keeps the road company here. You can see every stone on the bottom, and a fish making up its mind."),
    ("Temur", "That's how it goes. That's how it's meant to go."),
    ("Retri", "All the way down to the fields."),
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
    ("", "Somebody is standing on a cart with a wheel off. A badger is prowling round it, and something with wings is waiting its turn."),
    (COBB, "They've had the cheese. I think I'm next."),
)
AT_THE_CART_AGAIN = ((COBB, "They came back! And so did you! Oh, good!"),)
COBB_SAVED = (
    (COBB, "Oh, well done. Well done. Cobb. Bottles, mostly. And iron, when I can find it."),
    (COBB, "Here, hold these. No, keep them. That's thank you."),
    ("", "  \u00b7  ".join(item_gain_text(*thanks) for thanks in COBB_THANKS)),
    ("Retri", "You've a wheel off."),
    (COBB, "I've a whole cart off. There were two when I set out. A hornet got the mule, and the mule went west with the other one."),
    (COBB, "It'll be down in the bottom corner somewhere, past the long grass. That was good iron. It was going to Brisa, up in Windehus."),
    (COBB, "Bring me that, and a wheel if it's got one left, and I'll see you right."),
    (COBB, "And I'm open. I'm always open. I can't shut, it's a cart."),
)
COBB_SAYS = {
    "stone": ((COBB, "That beacon went out the night Harrow came down off the tops. Big grey lad. He walks over a field, and it wants no ploughing."),
              (COBB, "I'm not saying anything. I'm saying it was warm, and now it's gone. And there's prints.")),
    "lit": ((COBB, "Look at that. I could sell by that. I could sell all night."),),
    "": ((COBB, "Still here. Still open."),),
    "wheel": ((COBB, "Still here. Still open. Still a wheel short."),),
    "mule": ((COBB, "The mule's turned up, did you hear? It walked into Windehus by itself and got into somebody's carrots."),
             (COBB, "They want me to pay for them. I've said they can have the cheese.")),
}
GOODS_BACK = (
    (COBB, "That's it! That's my iron! And my wheel! And... no, that was the cheese. I'll let you have the cheese."),
    (COBB, "Hold that end. No, that end. Up a bit."),
)
WHEEL_ON = (
    (COBB, "Listen to that. It doesn't even creak."),
    (COBB, "The mill's cart can take the iron up. Brisa'll have it on her shelves before you've found the place."),
    (COBB, "And it's friends' prices from now on. That's you. You're the friends."),
)
STOPS_FOR_THE_LIGHT = ((COBB, "Me? I'm not going anywhere. A light, a road, and people on it. I've never had a pitch like this."),)
STOPS_FOR_THE_DARK = ((COBB, "Me? I'm not going a yard till that beacon's lit. I've met what's out there."),)
IN_THE_WAGON = (
    ("", "Cobb's other cart. The harness has been bitten through, and there's no sign of the mule."),
    ("", "Something has papered the inside of it from end to end, and is humming."),
)
WAGON_WON = (
    ("", "Under the paper there are four breastplates, a stack of little round shields, and a very old cheese."),
    ("Retri", "And a wheel. He's short of a wheel."),
    ("", "Took Cobb's goods, and the wheel."),
)
THE_RAM = (
    ("", "A heap of hay blocks the road. Two eyes open in it."),
    ("Temur", "Korward said to guard if the coals burn bright."),
    ("Retri", "He did, didn't he."),
)
THE_RAM_AGAIN = (("", "It hasn't moved. It has had time to think about them, though."),)
THE_RAM_GOES = (("", "It gives the matter some thought, and goes and stands somewhere else."),)
THE_PACK = (
    ("", "Something dark gets up out of the grass by the road. It looks at them, and puts its head back."),
    ("Temur", "It's going to call the others."),
    ("Retri", "That one first, then."),
)
THE_PACK_AGAIN = (("", "It has been waiting for them. It puts its head back."),)
THE_PACK_GOES = (("", "The grass shuts behind them. A long way off, whatever they were calling thinks better of it."),)
BACKS_OFF = {                                                   # what they do instead, for a party that has been a lot further than this
    "cart": ((COBB, "Don't come over here! ...No. Do. Do come over here."),
             ("", "A badger is prowling round a cart, with somebody on top of it. It looks up, and sees who it is, and stops walking round the cart.")),
    "ram": (("", "A heap of hay blocks the road. Two eyes open in it. It looks them up and down."),),
    "pack": (("", "Something dark gets up out of the grass by the road, and puts its head back to call the others. Then it sees who it is."),),
}
NO_STONE = (
    ("", "The beacon of the Mill Road. The glass is clean, the brass has been polished, and there's nothing in it at all."),
    ("Temur", "\"The stone keeps the road, and the road keeps the town.\" A blue one, as long as your thumb. All ten lamps run off it."),
    ("Retri", "And now there's a hole the shape of one."),
    ("", "There are prints round the foot of it. Retri puts a boot in one. There's room for the other boot as well."),
    ("Temur", "They go off west, by the road. If anybody ever saw this before, it was the old watch, over the bridge."),
)
STILL_NO_STONE = (("", "An empty setting, about as long as a thumb. The prints go off west, by the road."),)
SET_IT = (("", "The stone goes back into its setting with a click, as if it had only been out for a walk."),)
BEACON_LIT = (
    ("Temur", "They'll see that from the mill. They'll be standing out on the step."),
    ("", "Something clicks in the foot of the beacon, and a drawer slides out. There's a key in it, with a tag. THE OLD STAIR."),
    ("", "Out in the long grass, things are moving off. Nothing will come near the road while the beacon burns."),
)
BLUE_ONES = (("Retri", "The blue ones are only borrowing. I'll still fill any we pass."),)
THE_OTHER_WAY = (("", "One of them is coming the other way."),)
HE_FOLLOWED = (
    ("", "Harrow turns round twice, lies down in the light, and puts his nose under his tail."),
    ("Retri", "There. Enough to go round."),
)
CHARCOAL = (
    ("", "The door stands open. Behind it there's only the roof. Over it there are letters, cut a hand high."),
    ("Temur", "\"The watch keeps the road.\" That's a soldier's spelling, on good Selvar lettering. Somebody was proud of it."),
    ("", "Under that, in old charcoal: \"BIG SNOW, SECOND NIGHT. STONE GONE, LAMPS OUT. PRINTS WEST, THEN UP TO THE HOLLOW."),
    ("", "\"IT'S HARROW. HE FEELS THE COLD. LET HIM KEEP IT TILL THE THAW.\" And under that: \"HE'S BROUGHT IT BACK.\""),
    ("Temur", "I remember that. I was seven. He went by our window. I thought he was a hill."),
    ("Retri", "So he takes it when he's cold, and he brings it back when he isn't."),
    ("Temur", "It's nearly harvest."),
    ("Retri", "Then what's he got to be cold about?"),
)
CHARCOAL_AGAIN = (("", "\"PRINTS WEST, THEN UP TO THE HOLLOW. IT'S HARROW. HE FEELS THE COLD. LET HIM KEEP IT TILL THE THAW.\""),)
CHARCOAL_NEW = (("", "There's new charcoal under the old. \"BEACON BACK. HARROW WITH IT. WATCH IS UP HERE AGAIN, FIRST OF THE MONTH. BRING A CUSHION.\""),)
FAST_ASLEEP = (
    ("", "It isn't a hill. It's breathing. It has been there long enough for daisies, and something blue is shining through its fur."),
    ("Temur", "(That's Harrow. That's the beacon's stone.)"),
    ("Retri", "(He's using it for a hot brick.)"),
)
TAKING_IT = (
    ("Retri", "(Gently...)"),
    ("", "It comes out like a loaf out of an oven. One yellow eye opens, and watches it go."),
)
TAKING_IT_AGAIN = (("", "He's asleep again, with one paw on it this time."),)
HE_KNOWS_BETTER = (("", "He has a look at who has hold of the other end of it. He looks for some time. Then he lets go."),)
HE_GIVES_UP = (
    ("", "Harrow sits down. He looks at the stone, and he looks at them, and lets out a very long breath."),
    ("", "Retri puts a hand flat on the ground where he was lying. It's cold, a long way down, like a cellar floor."),
    ("Temur", "It's never cold up here. It's the first place the snow goes."),
    ("Retri", "It's cold now. ...The stone's wanted, big lad. Come and lie under it. There'll be enough to go round."),
    ("", "Took the beacon's stone. It's as warm as bread."),
)
WARM = (
    ("", "Harrow, in the light of the beacon, with his feet twitching. He opens one eye, and moves over."),
    ("Temur", "I think that's for us."),
)
WARM_AGAIN = (("", "He opens one eye, and moves over. It's like leaning on an oven."),)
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


BACK_DOWN, UP_THE_ROAD = (3, 2, 1, 0), tuple(range(4, len(M.LAMPS)))      # the lamps, going away from the beacon
BY_THE_RIVER = M.box(54, 46, 57, 48)                            # where the road first has the river beside it
# Harrow follows his tracks down the pass and waits just west of the shrine.
TO_SHRINE = ((9, 18), (13, 21), (13, 25), (14, 27), (14, 31), (15, 32), (25, 32))
HE_COMES = (TO_SHRINE[-1], (32, 32), (33, 31), (40, 31), (40.5, 33), (40.5, 36))
# Each way out ends beyond the encounter camera. Only the crow can fly over a wall.
ESCAPE = {
    "ditch-badger": ((23, 39), (20, 41), (13, 41), (9, 40)),
    "burr-crow": ((34, 35), (43, 27)),
    "hay-golem": ((12, 25), (11, 28), (11, 32), (10, 36)),
    "scarecrow-stalk": ((35, 18), (39, 17), (47, 17), (51, 16)),
}


def _prints():
    """Where Harrow's feet went, left and right: [(picture, x, y of its middle)], in map px."""
    out, stride, side = [], 13, 1
    for (x0, y0), (x1, y1) in zip(M.HIS_WAY, M.HIS_WAY[1:]):
        far = hypot(x1 - x0, y1 - y0) * TILE
        across, down = (x1 - x0) * TILE / far, (y1 - y0) * TILE / far
        way = ("right" if across > 0 else "left") if abs(across) > abs(down) else "down" if down > 0 else "up"
        for n in range(int(far / stride)):
            side = -side
            along = n * stride + 6
            out.append((f"print-{way}", round((x0 + .5) * TILE + across * along - down * 4.5 * side), round((y0 + .5) * TILE + down * along + across * 4.5 * side)))
    return tuple(out)


PRINTS = _prints()


def progress_of(app):
    return app.cave_story.get("mill_road") or M.fresh_progress()


def goods_for_sale(app):
    """What was on the lost wagon has got to Brisa's shelves."""
    return progress_of(app)["goods"] == "returned"


def mill_owes(app):
    """(lamps lit by hand, whether the beacon is one of the things, gold) that the mill hasn't paid for yet."""
    p = progress_of(app)
    lamps = max(0, len(p["lamps"]) - p["paid"])
    beacon = p["beacon"] and "beacon paid" not in p["read"] and p["paid"] <= len(M.LAMPS)
    return lamps, beacon, lamps * LAMP_PAY + beacon * BEACON_PAY


def glass_owed(app):
    """All ten of them by hand, and the miller hasn't yet handed over what goes with that."""
    p = progress_of(app)
    return len(p["lamps"]) == len(M.LAMPS) and "glass" not in p["read"]


def mill_settles(app):
    """Whether the miller has anything to settle with them."""
    return bool(mill_owes(app)[-1]) or glass_owed(app)


def news(app, key):
    """What this person in town has to say about the road, the first time they are asked after it has happened. Or None."""
    p, (what, lines) = progress_of(app), townsfolk.FROM_THE_ROAD.get(key, ("", ()))
    if not lines or f"told {key}" in p["read"] or not (p["beacon"] if what == "beacon" else p["goods"] == "returned"):
        return None
    p["read"].append(f"told {key}")
    return lines


def mill_pays(app, father):
    """The miller settles up: for the lamps they lit themselves, and for the beacon. The lines of it."""
    lamps, beacon, gold = mill_owes(app)
    glass, p = glass_owed(app), app.cave_story["mill_road"]
    first = not p["paid"] and "beacon paid" not in p["read"]
    p["paid"] = max(p["paid"], len(p["lamps"]))
    app.gold += gold
    lines = []
    if beacon:
        p["read"].append("beacon paid")
        lines += [(father, "The beacon's lit. I stood out on the step and looked at it like a fool. I haven't done that since Temur was small enough to carry."),
                  ("Temur", "You dropped me."), (father, "Once.")]
    if lamps:
        lines += [(father, f"There's {'a lamp' if lamps == 1 else f'{lamps} lamps'} burning gold on the road. I can count them from the sails."),
                  (father, f"Gold's oil. Somebody stood there and lit {'that' if lamps == 1 else 'those'}.")]
        if first:
            lines += [("Retri", "Branto sent the oil."), (father, "Then the mill pays for the lighting of it.")]
    if gold:
        lines.append(("", f"+{gold} gold"))
    if beacon:
        lines += harrow_at_harvest(father, bool(app.cave_story.get("call_stone_lead")))
    if glass:
        p["read"].append("glass")
        app._receive_loot(GLASS, 1)
        lines += [(father, "All ten, and every one by hand. The beacon would have done it for you."), ("Retri", "Then they'd only be as good as the beacon."),
                  (father, "This is out of the first of them, from when they were all lit by hand. It's been on that nail since my grandfather."),
                  (father, "It ought to be out on a road."),
                  ("", item_gain_text(loot_name(GLASS)))]
    return lines


def harrow_at_harvest(father, knows):
    """What the miller makes of why the stone had gone. knows: he has told them about the red one, and where that is going."""
    asked = [("Retri", "It was Harrow. The ground's gone cold under him, up in the hollow."), (father, "In the hollow? At harvest?")]
    if knows:
        return [*asked, (father, "...Red's the warm one, Retri. Carry it off upriver, and the hill would feel it go."),
                ("Temur", "Then he knew before any of us."), (father, "I'd say he did.")]
    return [*asked, ("", "He looks at the floorboards for rather longer than there's anything on them."), (father, "...Well. Old hills have draughts."),
            ("Temur", "Father?"), (father, "Mind the step on your way out.")]


class ByHarrow(InnRest):
    """A rest with their backs against him, under the beacon."""
    RESTED = ("", "They wake up warm all down one side. HP and MP restored. Ailments cleared.")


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
        audio = assets / "audio"
        self.catch, self.turned, self.knock, self.rumble = (audio / f"{name}.wav" for name in ("trail-lamp", "gate-raise", "pick-strike", "selvar-rumble"))
        self.notes, self.wakes = [audio / f"lamp-{n}.wav" for n in range(len(M.LAMPS))], audio / "beacon-wakes.wav"
        self.items, self.movers, self.beasts = {}, [], {}
        self.glow = {}                                       # light on the ground: {key: (picture, x, y of its middle)}
        self.faces = None                                    # Cobb's, {facing: standing picture}
        self.camera = self.reel = None
        self.pending = self.fighting = self.aftermath = None
        self.beat = (-1, -1)
        self.stepped = M.FROM_FIELDS                         # where they were when a fight began
        self.woken = set()                                   # the lamps the beacon has got to, while it is being lit
        self.coming = False                                  # Harrow is on his way to it, and isn't there yet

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
        if self.woken:                                       # (it is being done)
            job = ""
        elif p["beacon"]:
            job = "" if len(p["lamps"]) == len(M.LAMPS) else f"Road lamps filled by hand: {len(p['lamps'])} of {len(M.LAMPS)}"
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
            late = self.app.cave_story.get("mill_reunion") or from_town
            self._look_along_the_road((38, 16) if from_town else (49, 44), COMING_LATE if late else COMING_IN)

    def _look_along_the_road(self, by, lines):
        """What there is to do here, all at once: the view goes by the dead lamps to the dead beacon, and comes back."""
        home = lambda: self.play([(0, 1.1, self._pan(self._home))], lambda: (self.follow(), self.say(*lines)))
        self.play([(.35, 1.3, self._pan(self._on(*by))), (1.65, 1.5, self._pan(self._on(37, 36))), (3.5, 0, self._once(lambda: None))],
                  lambda: self.say(*UP_AHEAD, then=home))

    def arrive(self, x, y, direction):
        self._lay()
        super().arrive(x, y, direction)

    def exit_at(self, tile):
        return tile in M.TO_FIELDS or tile in M.TO_TOWN

    def leave(self):
        super().leave()
        self._drop(self.movers)
        self.harrow = self.departed = None
        self.app.dialogue_actors.pop(COBB.casefold(), None)
        self.items.clear()
        self.camera = self.reel = self.pending = self.fighting = self.aftermath = None
        self.woken.clear()
        self.coming = False

    def _lay(self):
        """What can be walked on, as things stand."""
        p = self.progress
        self.floor = M.floor(p["stair"]) | (M.BEAST if p["stone"] else frozenset())
        self.floor -= (M.BY_THE_LIGHT if p["beacon"] else frozenset()) | ({M.TRADER} if p["cart"] else frozenset())

    def odds(self, tile):
        return M.odds(tile, self.progress["lamps"], self.progress["beacon"])

    def settled(self, kind):
        """Whether whoever stands in the road there has gone. The beacon moves on what the party hasn't."""
        return self.progress[kind] or self.progress["beacon"] and kind != "cart"

    @property
    def spawn(self):
        """Where a beaten party wakes: by the shrine, once they have got as far as that."""
        x, y = M.FROM_FIELDS if self.app._world_tile()[0] > 40 and self.app._world_tile()[1] > M.UPPER else RESUME
        return (x + .5) * TILE, (y + .5) * TILE

    # --- what stands here ----------------------------------------------------------------------------------------------------
    def _place(self):
        self.items.clear()
        self._drop(self.movers)
        self.harrow = self.departed = None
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
            for n, (name, x, y) in enumerate(PRINTS):
                a.canvas.tag_lower(self._put(("print", n), None, x, y, "center"), a.player_item)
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
        yield 37 * TILE + .1, self._put("harrow warm", None, 41 * TILE, 37 * TILE)
        yield 39 * TILE + .1, self._cobb()

    def _cobb(self):
        """On the cart, or standing beside it."""
        a = self.app
        if self.faces is None:
            self.cobb_walk = a._load_player("cobb")
            self.faces = {way: frames[0] for way, frames in self.cobb_walk.items()}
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
            self._catch(n)
        for n, (name, _, _) in enumerate(PRINTS):
            if ("print", n) in self.items:
                show(("print", n), None if p["beacon"] else name)
        show("cart", "cart-mended" if p["goods"] == "returned" else "cart")
        show("wagon", "wagon-bare" if p["wagon"] else "wagon")
        show("beacon", "beacon-lit" if p["beacon"] else "beacon")
        show("beacon light", "beacon-light" if p["beacon"] else None)
        show("harrow", None if p["stone"] else "field-asleep-0")
        show("stone light", None if p["stone"] else "stone-light")
        show("harrow warm", "field-warm-0" if p["beacon"] and not self.coming else None)
        show("stair gate", "stair-gate-3" if p["stair"] else "stair-gate-0")
        for key, _ in M.CHESTS.values():
            c.itemconfigure(self.items["chest", key], image=self.app.chest_images[int(key in p["chests"])], state="normal")
        self.beat = (-1, -1)

    def _flame(self, n):
        """What a lamp burns with: gold if they have filled it, blue if it has it off the beacon, or nothing."""
        p = self.progress
        return "lamp" if n in p["lamps"] else "lamp-blue" if p["beacon"] or n in self.woken else ""

    def _catch(self, n):
        """Have one lamp look the way it burns."""
        flame = self._flame(n)
        self.app.canvas.itemconfigure(self.items["lamp", n], image=self.scaled(f"{flame}-0" if flame else "lamp"), state="normal")
        self._shine(("light", n), {"lamp": "lamp-light", "lamp-blue": "lamp-light-blue", "": None}[flame])

    def on_the_ground(self, camera):
        """What the living grass is to lay on the ground in view: light, and where Harrow has been. (picture, x, y of its middle)"""
        yield from self.glow.values()
        if not self.progress["beacon"]:
            for name, x, y in PRINTS:
                if -8 < x - camera[0] < 328 and -8 < y - camera[1] < 188:
                    yield name, x, y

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
        self.waiting = {kind: [self._beast(*spot) for spot in spots] for kind, spots in WAITING.items() if not self.settled(kind)}

        if self.progress["stone"] and not self.progress["beacon"]:
            self.harrow = self._beast("harrow", *TO_SHRINE[-1], "right")
            self.harrow.sitting = True

    def _frames(self, kind):
        if kind not in self.beasts:
            a, strip = self.app, self.picture(f"walk-{kind}")
            w, h, dot = strip.width() // 4, strip.height() // 4, self.scale

            def cut(row, n):
                image = tk.PhotoImage(master=a.root, width=w * dot, height=h * dot)
                image.tk.call(image, "copy", strip, "-from", n * w, row * h, (n + 1) * w, (row + 1) * h, "-zoom", dot)
                return a.canvas.on_grid(image)

            self.beasts[kind] = {way: [cut(row, n) for n in range(4)]
                                 for row, way in enumerate(("right", "left", "down", "up"))}
        return self.beasts[kind]

    def _beast(self, kind, x, y, way):
        def look(mover, now):
            if mover.sitting:
                return self.scaled(f"field-sit-{int(now / BREATH_SECONDS) % 2}")
            if mover.lift:
                phase = int(now * 10) % 4
            elif mover.running:
                phase = int(mover.distance / (5 if kind == "harrow" else 4)) % 4
            else:
                phase = 0
            return self._frames(kind)[mover.way][phase]

        mover = self._mover(x, y, look, way)
        self.app.canvas.itemconfigure(mover.item, anchor="s")
        mover.kind, mover.lift = kind, 7 if kind == "burr-crow" else 0
        mover.distance, mover.sitting = 0, False
        return mover

    @staticmethod
    def _stride(mover, path, p):
        x, y = mover.x, mover.y
        mover.along(path, p)
        mover.distance += hypot(mover.x - x, mover.y - y)
        mover.sitting, mover.running = False, p < 1

    # --- every frame -------------------------------------------------------------------------------------------------------------------------
    def render(self, camera):
        a, c, s = self.app, self.app.canvas, self.scale
        now = time.monotonic()
        for mover in self.movers:
            near = mover.shown and -60 < mover.x - camera[0] < 380 and -40 < mover.y - camera[1] < 250
            if near:
                self._look(mover, now)
                c.coords(mover.item, (mover.x - camera[0]) * s, (mover.y + TILE / 2 - mover.lift - camera[1]) * s)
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
        if self.departed is not None and a.screen == "game":
            p = min(1, max(0, (now - self.departed) / 5.4))
            self._stride(self.harrow, TO_SHRINE, p)
            if p == 1:
                self.harrow.sitting = True
                self.departed = None
            if self.drawn and (self.harrow.shown and -60 < self.harrow.x - self.drawn[0] < 380
                               and -40 < self.harrow.y - self.drawn[1] < 250):
                a._update_world()
        flame, breath = int(now / FLAME_SECONDS) % 6, int(now / BREATH_SECONDS) % 2
        was, self.beat = self.beat, (flame, breath)
        if flame != was[0]:
            for n in range(len(M.LAMPS)):
                if burning := self._flame(n):
                    c.itemconfigure(self.items["lamp", n], image=self.scaled(f"{burning}-{(flame + n) % 6}"))
        if breath != was[1]:
            for key, name in (("harrow", "field-asleep"), ("harrow warm", "field-warm")):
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
            if tile in M.AMBUSH[kind] and not self.settled(kind):
                self._met(kind, tile, scene if self._first(kind) else again)
                return True
        if tile in BY_THE_RIVER and not self.app.cave_story.get("mill_reunion") and self._foul() and self._first("river"):
            self.say(*RIVER_FOUL)
            return True
        if tile in BY_THE_RIVER and not self.app.windehus.deep.foul() and self._first("river clear"):
            self.say(*RIVER_CLEAR)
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

    def _foul(self):
        """Whether the river can be seen to be. (Only the living grass paints it so.)"""
        return self.app.meadow_wind.living and self.app.windehus.deep.foul()

    def _met(self, kind, tile, lines):
        """The view goes over to whoever is waiting, and they say what there is to say about it. Then it's a fight, unless
        whoever is waiting has more sense."""
        self.stepped = tile
        no_contest = self.app.level >= STRONG
        beasts = self.waiting[kind]
        for beast in beasts:
            beast.way = "left" if beast.x > self.app.x else "right"
        x, y = sum(b.x for b in beasts) / len(beasts) / TILE - .5, sum(b.y for b in beasts) / len(beasts) / TILE - .5
        half = lambda: tuple((p + q) / 2 for p, q in zip(self._home(), self._on(x, y + 1.5)()))
        self.play([(0, .7, self._pan(half))],
                  lambda: self.say(*(BACKS_OFF[kind] if no_contest else lines), then=lambda: self._no_contest(kind) if no_contest else self._fight(kind)))

    def _no_contest(self, kind):
        self.record(WON[kind])
        self._they_run(kind)

    # --- the fights ------------------------------------------------------------------------------------------------------------------------------------------------------
    def battle(self, party_size, battle_args):
        from battle import BURR_CROW, DITCH_BADGER, HarrowBattle, HAY_GOLEM, MillBattle, mill_encounter, SCARECROW_STALK, WINNOWING_OWL
        self.fighting, self.pending = self.pending, None
        if self.fighting == "beast":
            return HarrowBattle(**battle_args)
        foes = {"cart": [DITCH_BADGER, BURR_CROW], "ram": [HAY_GOLEM], "pack": [SCARECROW_STALK, WINNOWING_OWL],
                "wagon": [BURR_CROW] * 3}.get(self.fighting)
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
            self._wagon_emptied()
        elif kind == "beast":
            self._yield_stone()
            self.say(*HE_GIVES_UP, then=self._stone_taken)

    def _wagon_emptied(self):
        self.sync()                                          # (its wheel has gone)
        self.say(*WAGON_WON)

    def _they_run(self, kind):
        """Whoever was waiting clears off, away from the party."""
        beasts = self.waiting.pop(kind)
        off = self._running(beasts)

        def gone():
            self._drop(beasts)
            if kind == "cart":
                self._cobb_gets_down()
            else:
                self.follow()
                self.say(*(THE_RAM_GOES if kind == "ram" else THE_PACK_GOES))

        self.play([(0, 2.15 if kind != "ram" else 2.7, off)], gone)

    def _running(self, beasts):
        """A beat that takes these out of the picture, away from the party."""
        paths = [((b.x / TILE - .5, b.y / TILE - .5), *ESCAPE[b.kind]) for b in beasts]

        def off(p):
            for path, beast in zip(paths, beasts):
                self._stride(beast, path, p * (.65 + .35 * p))
                if beast.kind == "burr-crow":
                    beast.lift = 7 + 25 * ease(p)
                beast.shown = p < 1
        return off

    def _cobb_gets_down(self):
        c, cobb = self.app.canvas, self.items["cobb"]
        (x0, y0), (x1, y1) = ON_THE_CART, ((M.TRADER[0] + .5) * TILE, (M.TRADER[1] + .5) * TILE)
        ground = y1 - TILE

        def pose(x, y, way, step=0):
            self.places = [(item, x, y) if item == cobb else (item, px, py) for item, px, py in self.places]
            c.itemconfigure(cobb, image=self.cobb_walk[way][step])
            self.drawn = None

        def feet(p, way):
            return 0 if p == 1 else 1 + int(p * (len(self.cobb_walk[way]) - 1))

        def cross(p):
            pose(x0 + 15 * p, y0, "right", feet(p, "right"))

        def lower(p):
            pose(x0 + 15 + (x1 - x0 - 15) * ease(p), y0 + (ground - y0) * p*p, "right", 1)

        def land(p):
            pose(x1, ground + 8 * p * (1 - p), "down")

        def walk(p):
            pose(x1, ground + TILE * p, "down", feet(p, "down"))

        def down():
            self._lay()
            for name, count in COBB_THANKS:
                self.app._receive_loot(name, count)
            self.say(*COBB_SAVED, then=lambda: (self.follow(), self._shop()))      # the view stays on him till he has finished

        self.play([(0, .8, self._pan(self._on(29, 39))), (.35, .42, cross),
                   (.88, .31, lower), (1.19, .16, land), (1.43, .37, walk)], down)

    # --- the lamps ------------------------------------------------------------------------------------------------------------------------------------------------------
    def _light(self, n):
        """By hand, with oil. Each one is a note higher than the last."""
        a, beacon = self.app, self.progress["beacon"]
        self.record(lamps=n)
        lit = len(self.progress["lamps"])
        self._catch(n)
        a._play_sfx(self.catch, volume=.5)
        a._play_sfx(self.notes[lit - 1], volume=.8)
        a._update_world(force=True)                          # there is one fewer to find
        if lit == len(M.LAMPS):
            self.say(*LAST_LAMP, *(NOT_BORROWED if beacon else THE_BEACON_NEXT))
        elif beacon and self._first("filled"):
            self.say(*FIRST_FILLED)
        elif lit == 1:
            self.say(*FIRST_LAMP)
        elif self.with_temur():
            self.say(*LAMP_TALK[lit])

    def _at_beacon(self):
        p = self.progress
        if p["beacon"]:
            self.say(("", "It hums, very quietly, if you put your hand on the glass."))
        elif p["stone"]:
            self.say(*SET_IT, then=self._light_the_beacon)
        else:
            self.say(*(NO_STONE if self._first("beacon") else STILL_NO_STONE))

    def _light_the_beacon(self):
        """The beacon first, and then the lamps, going away from it: the four back towards the fields, and then up the road to
        Windehus, one after another, with the view going along. Whatever was standing in that road leaves it."""
        if self.departed is not None:
            self._stride(self.harrow, TO_SHRINE, 1)
            self.harrow.sitting = True
            self.departed = None
        a, beats = self.app, [(.2, 0, self._once(self._it_takes)), (0, .8, self._pan(self._on(35, 35)))]
        at = 1.5
        for note, n in enumerate(BACK_DOWN):
            beats.append((at + note * .3, 0, self._once(lambda n=n, note=note: self._wake(n, note))))
        at += len(BACK_DOWN) * .3
        for note, n in enumerate(UP_THE_ROAD, len(BACK_DOWN)):
            x, y = M.LAMPS[n]
            beats += [(at, .68, self._pan(self._on(x, y))), (at + .6, 0, self._once(lambda n=n, note=note: self._wake(n, note)))]
            if n == 6 and "pack" in self.waiting:            # it goes by them next
                beats.append((at + .7, 1.6, self._running(self.waiting["pack"])))
            at += .7
        beats.append((at + .8, 1.3, self._pan(self._home)))

        def done():
            self.record("beacon")
            self.woken.clear()
            for kind in [kind for kind in self.waiting if self.settled(kind)]:
                self._drop(self.waiting.pop(kind))
            self.coming = True
            self._lay()
            self.sync()
            self.follow()
            self.say(*BEACON_LIT, *(BLUE_ONES if len(self.progress["lamps"]) < len(M.LAMPS) else ()), *THE_OTHER_WAY, then=self._harrow_comes)

        if a._world_tile() in M.BY_THE_LIGHT:                # nobody is lain down on
            a.x, a.y = (37 + .5) * TILE, (37 + .5) * TILE
        self.play(beats, done)

    def _it_takes(self):
        c = self.app.canvas
        c.itemconfigure(self.items["beacon"], image=self.scaled("beacon-lit"))
        self._shine("beacon light", "beacon-light")
        self.app._play_sfx(self.wakes, volume=.9)

    def _wake(self, n, note):
        """One of the lamps has it off the beacon. (One they have filled only answers.)"""
        self.woken.add(n)
        self._catch(n)
        self.app._play_sfx(self.notes[note], volume=.6)

    def _harrow_comes(self):
        """Round the back of the beacon, turn twice, then curl up in the light."""
        a = self.app
        harrow = self.harrow or self._beast("harrow", *HE_COMES[0], "right")
        self.departed = None

        def trot(p):
            self._stride(harrow, HE_COMES, p)

        def circle(p):
            self._stride(harrow, ((40.5, 36), (40, 36), (40, 35.5), (41, 35.5), (41, 36), (40.5, 36)), p)

        def there():
            self.coming = False
            self._drop([harrow])
            self.harrow = None
            self.sync()
            a._play_sfx(self.rumble, volume=.3)
            self.say(*HE_FOLLOWED, then=self.follow)

        self.play([(0, .9, self._pan(self._on(34, 32))), (.3, 3.6, trot),
                   (2.1, 1.8, self._pan(self._on(39, 36))), (3.9, .8, circle), (4.7, .8, circle)], there)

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
        a, lines = self.app, TAKING_IT if self._first("taking") else TAKING_IT_AGAIN
        self.stepped = a._world_tile()
        if a.level < STRONG:
            self.say(*lines, then=lambda: self._fight("beast"))
            return
        self.record(WON["beast"])
        a._receive_loot(TUFT, 1)
        self._yield_stone()
        self.say(*lines, *HE_KNOWS_BETTER, *HE_GIVES_UP, ("", item_gain_text(loot_name(TUFT))), then=self._stone_taken)

    def _yield_stone(self):
        """Replace the curled pose in place, before the first line after the fight."""
        self._lay()
        self.sync()
        if self.harrow is None:
            self.harrow = self._beast("harrow", 8.5, 10, "down")
        self.harrow.x, self.harrow.y = 9 * TILE, 10.5 * TILE
        self.harrow.sitting = True
        self.app._update_world(force=True)

    def _stone_taken(self):
        # Leave on the free side of the party, then pick up his own tracks.
        col = 7 if self.app._world_tile()[0] >= 9 else 10
        path = ((8.5, 10), (col, 10), (col, 13), (9, 15), TO_SHRINE[0])

        def out(p):
            self._stride(self.harrow, path, p * (.55 + .45 * p))

        def follow_tracks():
            # Give control back as soon as he leaves the hollow.
            self.departed = time.monotonic()
            self.follow()

        self.play([(.18, 2.15, out), (.5, 1, self._pan(self._on(9, 13))),
                   (1.7, .75, self._pan(self._home))], follow_tracks)

    # --- Cobb -------------------------------------------------------------------------------------------------------------------------------------------------------------
    def _shop(self):
        self.app._open_shop(traders.COBB_TO_FRIENDS if goods_for_sale(self.app) else traders.COBB)

    def _wheel_goes_on(self):
        """Three knocks, and the cart stands on two of them."""
        a, cart = self.app, self.items["cart"]

        def on():
            a.canvas.itemconfigure(cart, image=self.scaled("cart-mended"))
            a._play_sfx(self.knock, volume=.8)

        def done():
            self.follow()
            self.say(*WHEEL_ON, *(STOPS_FOR_THE_LIGHT if self.progress["beacon"] else STOPS_FOR_THE_DARK),
                     ("", f"+{COBB_PAY} gold  \u00b7  +1 Ether"), then=self._shop)

        knock = self._once(lambda: a._play_sfx(self.knock, volume=.5))
        self.play([(0, .7, self._pan(self._on(28.5, 38))), (.7, 0, knock), (1.1, 0, knock), (1.6, 0, self._once(on)), (1.7, .7, self._pan(self._home))], done)

    def _at_wagon(self):
        p = self.progress
        if p["wagon"]:
            self.say(("", "Straw, and a good deal of grey paper. Whatever made it isn't coming back."))
        elif self._first("wagon"):
            self.say(*IN_THE_WAGON)
        else:
            self.stepped = self.app._world_tile()
            if self.app.level < STRONG:
                self.say(("", "It stops humming."), then=lambda: self._fight("wagon"))
            else:
                self.record("wagon", goods="found")
                self.say(("", "It stops humming, has a look at who is knocking, and goes out by the other end."), then=self._wagon_emptied)

    def _talk_to_cobb(self):
        a, p = self.app, self.progress
        x, y = a._world_tile()
        way = "down" if y > M.TRADER[1] else "up" if y < M.TRADER[1] else "right" if x > M.TRADER[0] else "left"
        a.canvas.itemconfigure(self.items["cobb"], image=self.faces[way])
        if p["goods"] == "found":
            self.record(goods="returned")
            a.gold += COBB_PAY
            a._receive_loot("Ether", 1)
            self.say(*GOODS_BACK, then=self._wheel_goes_on)
            return
        if p["goods"] == "returned" and self._first("mule"):
            what = "mule"
        else:
            what = "stone" if not p["stone"] else "lit" if p["beacon"] else "" if p["goods"] else "wheel"
        self.say(*COBB_SAYS[what], then=self._shop)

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
            return "INSPECT", lambda: self.say(("", "A cart, with two wheels on it, and he's very proud of both." if p["goods"] == "returned" else
                                                "A cart, with a wheel off, and a plank across it for a counter."))
        if tile in M.WAGON:
            return "INSPECT" if p["wagon"] or "wagon" not in p["read"] else "OPEN IT UP", self._at_wagon
        if tile in M.TOWER:
            return "READ", lambda: self.say(*(CHARCOAL_NEW if p["beacon"] else CHARCOAL if self._first("charcoal") else CHARCOAL_AGAIN))
        if tile in M.BEAST and not p["stone"]:
            if "harrow" in p["read"]:
                return "TAKE THE STONE", self._take_the_stone
            return "LOOK", lambda: (self._first("harrow"), self.say(*FAST_ASLEEP))
        if self.harrow and self.harrow.sitting and tile == TO_SHRINE[-1]:
            return "LOOK", lambda: self.say(("", "Harrow watches the dark beacon. One ear turns as you come up beside him."))
        if tile in M.BY_THE_LIGHT and p["beacon"]:
            return "REST", self._rest
        if tile == M.WEST_GATE:
            story = a.cave_story
            return "LOOK", lambda: self.say(*(WEST_LATER if story.get("call_stone_lead") else WEST_DELIVERED if story.get("mill_reunion") else WEST))
        return None

    def _rest(self):
        self.say(*(WARM if self._first("rest") else WARM_AGAIN), then=lambda: setattr(self.app, "bunk_rest", ByHarrow(self)))

    _say = say                                               # which is what a rest calls it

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
