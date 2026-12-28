"""The insides of Velakanta's houses: nine of them, on the avenue and off the market.

Every dark doorway on those two streets can be walked in at. What a room holds says who lived there and
what they were doing when they stopped, and nobody explains any of it: the player looks, and puts it
together. The avenue's houses stayed dry and are as they were left. The market's were under the river for
a hundred years.

Each room is laid out in tiles from the floor's top left corner. city_map.py sets them down in the dark
under the streets, the same map; prepare_city_rooms.py paints them; city.py does the going in and out, and
the searching. Everything in them is painted into the ground, so nothing may stand taller than its own
tiles unless it is against the north wall: that is what keeps it from ever covering somebody.
"""
from dataclasses import dataclass

GOLD, RP = "Gold", "RP"                 # the two finds that aren't things


@dataclass(frozen=True)
class Look:
    """Something in a room worth facing: what is said of it, and what is in it the first time."""
    tiles: tuple
    lines: tuple
    finds: tuple = ()
    label: str = "INSPECT"
    after: tuple = ()                   # said once it has been searched; if empty, the first line again


@dataclass(frozen=True)
class Room:
    title: str
    size: tuple                         # of the floor. Always an odd number across: the way out is in the middle
    slot: tuple                         # which place in the dark it is set down in
    pieces: tuple                       # (painter, x, y, tiles wide, tiles deep). y = -1 hangs on the wall; depth 0 lies flat
    looks: dict                         # {key: Look}. Keys are saved once anything is found, so never rename one
    lamps: tuple                        # the columns the small lamps hang over
    chest: tuple = ()                   # (x, y, key): what is in it is in city_map.CHESTS


def across(x0, x1, y):
    return tuple((x, y) for x in range(x0, x1 + 1))


ROOMS = {
    # --- the avenue: dry, and as it was left ---
    "watch": Room(
        "The River Watch", (7, 5), (3, 0),
        (("coats", 0, 0, 2, 1), ("gauge", 3, -1, 1, 0), ("desk", 5, 0, 2, 1), ("stool", 5, 1, 1, 1),
         ("bunk", 0, 2, 1, 2), ("rope", 6, 3, 1, 1)),
        {"coats": Look(across(0, 1, 0), (("", "Three oilskins on pegs, and three pairs of boots under them. One coat has something in the pocket."),),
                       (("Remedy", 2), (GOLD, 40)), "SEARCH", (("", "Three oilskins on pegs. Nobody stopped to put one on."),)),
         "gauge": Look(across(3, 3, -1),
                       (("", "A gauge cut up the wall, with a mark for every bell of every night. All of them are knee high."),
                        ("", "All but the last. Somebody stood on a chair to cut that one."))),
         "night book": Look(across(5, 6, 0),
                            (("", "The night book. FOURTH BELL, RIVER LOW. FIFTH BELL, RIVER LOW. SIXTH BELL, RIVER RED."),
                             ("Retri", "There isn't a seventh.")), label="READ"),
         "watch bunk": Look(((0, 2), (0, 3)), (("", "A bunk with the blanket turned down, ready for whoever came off the watch."),))},
        (2, 4)),
    "table": Room(
        "A House on the Avenue", (9, 6), (2, 0),
        (("dresser", 0, 0, 2, 1), ("hearth", 3, 0, 3, 1), ("bigbed", 7, 0, 2, 2), ("rug", 2, 2, 5, 0),
         ("cushion", 4, 2, 1, 1), ("supper", 3, 3, 3, 1), ("stool", 2, 3, 1, 1), ("stool", 6, 3, 1, 1),
         ("cot", 0, 3, 1, 1), ("wool", 8, 4, 1, 1)),
        {"supper": Look(across(3, 5, 3),
                        (("", "Five bowls, five spoons, and a loaf like a stone. One stool has a cushion on it, for somebody small."),
                         ("Retri", "They got up in the middle of it."))),
         "dresser": Look(across(0, 1, 0), (("", "Jars with the wax still tight on them. Whoever put these up knew what they were doing."),),
                         (("Potion", 3),), "SEARCH", (("", "Plates for five, and a gap where the jars were."),)),
         "hearth": Look(across(3, 5, 0), (("", "The pot is still on its hook. Whatever was in it is a black ring round the inside."),)),
         "mattress": Look(((7, 0), (8, 0), (7, 1), (8, 1)),
                          (("", "Something under the mattress is not straw."),), ((GOLD, 120),), "SEARCH",
                          (("", "A big bed, neatly made. They must have thought they'd be back to sleep in it."),)),
         "cot": Look(((0, 3),), (("", "A cot, with a wooden boat in it. It has a stub of candle where the mast should be."),))},
        (2, 6)),
    "lampkeeper": Room(
        "The Lamp Keeper's House", (9, 5), (1, 0),
        (("lampshelf", 0, 0, 3, 1), ("wicks", 4, -1, 1, 0), ("oiljars", 5, 0, 2, 1), ("desk", 7, 0, 2, 1), ("rug", 3, 2, 3, 0),
         ("stool", 7, 1, 1, 1), ("bunk", 8, 3, 1, 2)),
        {"little lamps": Look(across(0, 2, 0),
                              (("", "Forty little lamps on a shelf, and four of them are burning."),
                               ("Temur", "On what? Who's been filling them?"))),
         "rota": Look(across(7, 8, 0),
                      (("", "A rota in a neat hand. AVENUE, MARKET, SONGHOUSE."),
                       ("", "LIGHT THEM FROM THE TOP DOWN. FOR EACH, THE RIVER GOES DOWN ONE STREET."),
                       ("", "At the foot, underlined twice: NEVER ALL THREE OUT.")), label="READ"),
         "oil": Look(across(5, 6, 0), (("", "Two jars of lamp oil, each big enough to hide in. Both of them are full."),))},
        (3, 7), (0, 3, "avenue")),
    "school": Room(
        "The Scribes' School", (11, 6), (0, 0),
        (("tablets", 0, 0, 3, 1), ("slate", 4, -1, 3, 0), ("tablets", 8, 0, 3, 1), ("lectern", 5, 1, 1, 1),
         ("schooldesk", 2, 2, 2, 1), ("schooldesk", 7, 2, 2, 1), ("schooldesk", 2, 4, 2, 1), ("schooldesk", 7, 4, 2, 1)),
        {"lesson": Look(across(4, 6, -1),
                        (("", "The day's lesson, cut large: THE MOUNTAIN SLEEPS. Under it a class has copied it out eleven times."),
                         ("", "The twelfth stops at THE MOUNTAIN.")), label="READ"),
         "tablets": Look(across(8, 10, 0),
                         (("", "Lesson tablets. How to breathe, how to stand, how to hold a note until it holds you."),),
                         ((RP, 4),), "SEARCH", (("", "Lesson tablets, the easy ones at the bottom, where a child could reach."),)),
         "other tablets": Look(across(0, 2, 0), (("", "Lists of names, a class to a tablet. The last one has only been half filled in."),)),
         "school desk": Look(across(7, 8, 4), (("", "Under the lid, right at the back, where a teacher wouldn't look:"),), (("Ether", 1),), "SEARCH",
                             (("", "Somebody has cut a very small boat into the lid."),))},
        (3, 7)),
    "weaver": Room(
        "The Weaver's House", (9, 5), (0, 1),
        (("wool", 1, 0, 1, 1), ("loom", 3, 0, 3, 1), ("clothshelf", 7, 0, 2, 1), ("bunk", 0, 2, 1, 2), ("rug", 3, 2, 3, 0),
         ("smalltable", 7, 3, 1, 1)),
        {"loom": Look(across(3, 5, 0),
                      (("", "A loom as wide as the wall. The cloth on it is the river, every bend of it, from the mountain down."),
                       ("", "It stops a hand's width short of the city. The last thread is red."))),
         "folded cloth": Look(across(7, 8, 0), (("", "Folded cloth, and at the bottom of the pile a sash somebody had already finished."),),
                              (("riverweave_sash", 1),), "SEARCH", (("", "Blue cloth, folded square. It still smells of cedar."),))},
        (2, 6)),
    # --- off the market: a hundred years under the river ---
    "potter": Room(
        "The Potter's", (11, 6), (1, 1),
        (("potshelf", 1, 0, 3, 1), ("kiln", 7, 0, 3, 1), ("wheel", 5, 2, 1, 1), ("claybin", 0, 2, 1, 2), ("drying", 7, 3, 2, 1),
         ("weed", 3, 4, 2, 0)),
        {"kiln": Look(across(7, 9, 0),
                      (("", "The last firing is still in it. Little lamps, dozens of them, stacked mouth to mouth and never taken out."),)),
         "pots": Look(across(1, 3, 0), (("", "Bowls, nested by size. A hundred years under a river, and not a crack in one of them."),)),
         "wheel": Look(((5, 2),), (("", "A lump of clay on the wheel, set hard. There are two thumbprints in it."),)),
         "clay bin": Look(((0, 2), (0, 3)), (("", "A bin of clay, and a row of river stones somebody kept for smoothing it."),), (("Toadstone", 3),), "SEARCH",
                          (("", "A bin of clay. It's still good."),))},
        (5,), (10, 3, "potters")),
    "inn": Room(
        "The Ferrymen's Rest", (11, 6), (2, 1),
        (("mugs", 0, -1, 4, 0), ("counter", 0, 1, 4, 1), ("tally", 5, -1, 2, 0), ("hearth", 8, 0, 3, 1),
         ("table", 2, 4, 2, 1), ("stool", 1, 4, 1, 1), ("stool", 4, 4, 1, 1), ("table", 7, 3, 2, 1), ("stool", 9, 3, 1, 1),
         ("casks", 10, 4, 1, 2)),
        {"till": Look(across(0, 3, 1), (("", "The till is shut, and it isn't locked. The coins have a lamp on one side and nothing at all on the other."),),
                      ((GOLD, 160),), "SEARCH", (("", "A stone counter, worn into a dip where people leaned on it."),)),
         "ferries": Look(across(5, 6, -1),
                         (("", "The ferries, with a peg to hang up when each is in: KINGFISHER. OLD MOTHER. SECOND HELPING. ASK ME LATER."),
                          ("", "Every peg is out but one."), ("Retri", "Ask Me Later stayed.")), label="READ"),
         "casks": Look(((10, 4), (10, 5)), (("", "Two casks. One is full of river. The other was sealed by somebody who meant it."),), (("Greater Potion", 2),), "SEARCH",
                       (("", "Two casks, both of them full of river now."),))},
        (4, 7)),
    "nets": Room(
        "The Netmaker's", (9, 6), (3, 1),
        (("nets", 0, -1, 3, 0), ("nets", 6, -1, 3, 0), ("boat", 3, 2, 3, 2), ("floats", 0, 4, 1, 1), ("rope", 8, 3, 1, 1), ("weed", 6, 4, 2, 0)),
        {"nets": Look((*across(0, 2, -1), *across(6, 8, -1)), (("", "Nets, hung up to dry."), ("Retri", "They had a wait."))),
         "boat": Look(tuple((x, y) for x in (3, 4, 5) for y in (2, 3)),
                      (("", "Half mended, and the new planks are better than the old ones. There's a locker under the bow."),),
                      (("ferrymans_knot", 1),), "SEARCH", (("", "A boat, half mended. It would float, if there were anywhere to float it."),)),
         "floats": Look(((0, 4),), (("", "A crate of floats, and what somebody hid at the bottom of it."),), (("Remedy", 2),), "SEARCH",
                        (("", "A crate of clay floats. They've finished floating."),))},
        (4,)),
    "lampwright": Room(
        "The Lampwrights' Workshop", (13, 6), (1, 2),
        (("lampshelf", 0, 0, 4, 1), ("furnace", 5, 0, 3, 1), ("tools", 9, -1, 4, 0), ("cagebench", 2, 3, 3, 1), ("glassbench", 8, 3, 3, 1),
         ("weed", 5, 4, 2, 0)),
        {"furnace": Look(across(5, 7, 0), (("", "The glass went hard in the pot all at once, with the ladle still standing up in it."),)),
         "finished lamps": Look(across(0, 3, 0), (("", "Finished lamps, each with a paper tag and a name. The river has had the names."),)),
         "cage": Look(across(2, 4, 3),
                      (("", "The cage for a great lamp, half built. It's the twin of the three out in the streets."),
                       ("Retri", "So they knew they might need another."))),
         "glass bench": Look(across(8, 10, 3), (("", "Glass, wire, and a row of tiny brass keys. The drawer sticks, and then it doesn't."),),
                             (("Greater Ether", 1), ("Silver Ore", 2)), "SEARCH", (("", "Glass, wire, and a row of tiny brass keys."),))},
        (4, 8), (12, 4, "lampwrights")),
}

FLAT = {"rug", "weed"}                  # lies on the floor, and is walked on


def solid(room):
    """The floor tiles in this room that something is standing on, chest and all."""
    out = {(x + dx, y + dy) for name, x, y, w, d in room.pieces if y >= 0 and name not in FLAT for dx in range(w) for dy in range(d)}
    return out | ({room.chest[:2]} if room.chest else set())
