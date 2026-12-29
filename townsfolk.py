"""The people of Windehus: who they are, where they stand, and what they say.

Their pictures come from outside: a sheet in assets/field-cast under their key is all it takes
(prepare_field_cast.py draws some; for the rest, assets/town/people/README.md has a brief for an image
generator and import_townsfolk.py brings the results in). Until somebody's sheet is there they simply
aren't: nobody is drawn, nothing is in the way, and nothing needs changing when they arrive. Harl can't be
missing, since his shop needs him, so <key>-stand-in.png does until smith.png is there. Nor can Emeric, who
undoes bindings in the red house: emeric.py speaks for him.

What they say follows the well and the road: while the water is foul, once it runs clear, and once
Temur's father has sent the party upriver. Orrin, who keeps the town's list, names whatever on it is
still to be done (the_list). Lighting the beacon on the Mill Road is the talk of the town for a day (FROM_THE_ROAD).
"""
from dataclasses import dataclass

STREET = "street"
PORT = "port"                 # not in town at all: the towpath, where towpath.py stands them and speaks for them
FOUL, CLEAR, UPRIVER = "foul", "clear", "upriver"


@dataclass(frozen=True)
class Person:
    key: str                    # their files: field-cast/<key>.png, portraits/cast/<key>.png
    name: str
    where: str                  # STREET, or the room's name in windehus_rooms.ROOMS
    tile: tuple
    facing: str
    says: dict                  # {FOUL / CLEAR / UPRIVER: (what they say, a page or two)}
    looks: str                  # for the generator's brief


PEOPLE = (
    Person("innkeep", "Odile", "inn", (13, 5), "down", {
        FOUL: ("Beds are made and there's nobody in them. They're all out in that queue.",
               "I've put the good kettle away. No sense ruining it with that muck."),
        CLEAR: ("First clean pot of tea in three weeks. I cried into it. Don't tell anybody.",),
        UPRIVER: ("East? Take a blanket. Nobody ever came back sorry they'd brought a blanket.",)},
        "a warm woman of about forty, long auburn hair under a cream headscarf, blue eyes, a teal robe with a dark red sash"),
    Person("bartender", "Bram", "inn", (2, 4), "down", {
        FOUL: ("Ale I've got. Water's four gold. Strange times, when the ale's the cheap one.",),
        CLEAR: ("Washed every glass in the house this morning. Twice. Just because I could.",),
        UPRIVER: ("The Dregs drank in here once. Just the once. They asked for it warm. I've never forgiven them.",)},
        "a solid man of about forty-five, swept-back dark brown hair, a heavy dark moustache, a cream apron over a brown shirt with rolled sleeves"),
    Person("smith", "Harl", "weapons", (8, 4), "down", {
        FOUL: ("Can't quench a blade in four-gold water. Not at my prices.",
               "What's on the rack was done before it went bad. That I'll sell you. After that it's spoons."),
        CLEAR: ("Hear that hiss? That's proper water, that is. Listen to it.",
                "Everything I had waiting is finished. Go on, have a look."),
        UPRIVER: ("If it's the Dregs you're after, go for the pole, not the man. A boat's no use without a pole.",
                  "And take something with an edge on it.")},
        "a heavy-shouldered man of about forty, cropped black hair, thick black beard, bare forearms, a scorched brown leather apron over a dark grey shirt"),
    Person("shopkeeper_f", "Brisa", "armour", (9, 5), "down", {
        FOUL: ("Somebody ordered a chest off me, lined with lead, no bigger than a cabbage. Paid ahead, and thanked me twice.",
               "I never did ask what for. I've been wondering ever since. Anyway. What's your other hand doing?"),
        CLEAR: ("Water's back. I can wet a grindstone again without sending out for it.",
                "Have a look at the shelves. Your other hand could be earning its keep."),
        UPRIVER: ("That little chest I made? It was a Dreg came to fetch it. He carried it like it was hot.",)},
        "a sharp-eyed woman of about thirty-five, long copper-red hair under a gold headband, a plum shirt and a golden-yellow leather apron"),
    Person("shopkeeper_m", "Pell", "goods", (8, 4), "down", {
        FOUL: ("Buckets? Sold out. Barrels? Sold out. I've any amount of soap, and nobody to buy it.",),
        CLEAR: ("They're all bringing their buckets back. I don't do returns on buckets.",),
        UPRIVER: ("If you're going past the boundary stones, leave your bell at home. That's what my gran said. She wouldn't say why.",)},
        "a neat man of about fifty, thick brown hair, a brown moustache, green eyes, a bottle-green coat with gold buttons over a white shirt"),
    Person("quest_giver", "Orrin", STREET, (17, 22), "down", {},
        "a weathered old man with silver hair, golden-brown eyes and a short beard, a wide blue hat with a gold band, a deep blue travelling cloak"),
    Person("greengrocer", "Corin", STREET, (12, 20), "down", {
        FOUL: ("Don't buy the lettuce. I'm only being honest because you can see it.",),
        CLEAR: ("Lettuce is up! You did that, didn't you? Go on, take the compliment. The lettuce is extra.",),
        UPRIVER: ("River's been running warm some mornings. Not hot. Just warm, like somebody's had their hands in it.",)},
        "a cheerful young man of about twenty-five, curly brown hair, freckles, a straw hat pushed back, a leaf-green shirt and a tan apron"),
    Person("cheesemonger", "Sela", STREET, (26, 20), "down", {
        FOUL: ("Cheese doesn't need water. Cheese is a friend in hard times.",),
        CLEAR: ("Now they've got their water back, nobody wants cheese. I'm pleased for them. I am.",),
        UPRIVER: ("If you see my cousin's barge out past the weir, tell him he owes me for a whole wheel.",)},
        "a dark-skinned woman of about thirty, black hair in a long braid, a sky-blue headscarf and dress, a white apron, gold hoop earrings"),
    Person("neighbour", "Bett", STREET, (21, 21), "left", {
        FOUL: ("Don't bother with the bucket. I come every morning to check.",
               "I don't know what I think will be different."),
        CLEAR: ("I just keep pulling it up. Look at it. You can see right to the bottom.",),
        UPRIVER: ("My lad's named his bucket after you. Retri. It leaks a bit.",)},
        "a tired, kind woman of about forty, sandy hair in a loose bun, a faded lavender dress, a grey shawl"),
    Person("elder", "Old Tam", STREET, (25, 24), "down", {
        FOUL: ("Sixty years I've sat by this well. It's never once been rude to me before.",),
        CLEAR: ("There. That's the sound. You don't know it's gone till it's gone.",),
        UPRIVER: ("The miller's boy, going past the stones? Well. His grandfather only ever went as far as the stones, and he was a brave man.",)},
        "a very old, stooped man, long white moustache, a flat grey cap, a patched moss-green coat, a wooden walking stick"),
    Person("baker", "Hanne", STREET, (8, 23), "down", {
        FOUL: ("Four gold the barrel, and a loaf still costs two. You tell me how long that lasts.",),
        CLEAR: ("That's a proper crust. Hear it? Bad water makes bread that won't talk to you.",),
        UPRIVER: ("Rando has me bake the good bread. Says it's for his brother. Says it every time.",)},
        "a round, rosy woman of about forty-five, blonde hair under a white baker's cap, flour on her cheeks, a white smock over a terracotta skirt"),
    Person("child", "Wick", STREET, (25, 31), "right", {
        FOUL: ("They won't drink it either. That one looked at the bucket, and then he looked at me.",),
        CLEAR: ("That one's Button. That one's Admiral. That one bites.",),
        UPRIVER: ("Are you really going in the Hushwood? If you see something, will you tell me what it was? Mum won't.",)},
        "a child of about eight, messy ginger hair, scabbed knees, a too-big mustard jumper with rolled sleeves, brown short trousers"),
    Person("shepherd", "Nessa", STREET, (22, 33), "left", {
        FOUL: ("For the mill, take both flights of steps and turn right at the top.",
               "Mind your coat on the way past. That little ewe can undo a button at a trot."),
        CLEAR: ("Wick's named her Button. He says it's on account of those big brown eyes.",
                "That's very kind of him. I've sewn six back on this week."),
        UPRIVER: ("If you're going east, tell Hans I've found his glove.",
                  "I'll have the other one when Button lets go.")},
        "a sheep-bird keeper with brown skin, a black ponytail tied in red, a cream fleece mantle and a scarlet scarf over a green tunic"),
    Person("seamstress", "Maud", STREET, (6, 12), "down", {
        FOUL: ("Old Tam paid me a cup of clean water to patch one elbow.",
               "I did both. He'll never think to look behind him."),
        CLEAR: ("Tam's just brought me a whole bucket. Says I owe him a pair of trousers.",),
        UPRIVER: ("I used to stitch Temur's name inside his coat in case he lost it.",
                  "Last time he brought it in, he'd added a little map of the way home.")},
        "a sharp-eyed elderly seamstress with a silver bun, gold hairpins, low round spectacles and an embroidered plum shawl over a rose blouse"),
    Person("millhand", "Birk", STREET, (27, 12), "down", {
        FOUL: ("Tobin's in the mill. He lets me work the sails now. Won't let me tip a sack.",
               "I dropped one. In fairness to him, he was under it."),
        CLEAR: ("Hanne came up for flour before dawn. Said she'd bake till the sacks ran out.",
                "I've been sneaking full ones back beside her oven."),
        UPRIVER: ("Temur puts his ear to the millstone when it stops. Says he can hear the hill.",
                  "I never could. Till this morning.")},
        "a freckled young mill hand with straw-blond curls, wheat tucked in a floppy indigo cap and a leather apron over an ivory shirt"),
    Person("fiddler", "Jory", "inn", (14, 9), "left", {
        FOUL: ("They used to toss coins in my hat. Now they pass it round for water.",
               "I still play. It's a good hat."),
        CLEAR: ("This one's called Four Gold a Barrel.",
                "Stamp both feet when the cart tips over. Bram does it sitting down."),
        UPRIVER: ("I tried playing a round by myself down at the river last night.",
                  "Something came in on the second bar. A good deal lower than me.")},
        "a grinning dark-skinned fiddler with black curls, a pointed goatee, a feathered red beret, a gold scarf and a mulberry doublet"),
    Person("fenn", "Fenn", PORT, (43, 4), "down", {},
        "a wiry man of about thirty, sandy hair and a day's beard, a blue wool cap with brass goggles pushed up on it, a charcoal coat with a broad blue collar edged in brass"),
    Person("emeric", "Emeric", "house-red", (4, 4), "down", {},
        "a lean man of about fifty, dark hair going grey at the temples, a wide maroon hat with a gold band, a long maroon travelling cloak over dark clothes"),
)
BY_KEY = {person.key: person for person in PEOPLE}

# Short walks along one row. At the far end, turn to the pen, the stall
# or the mill. At the near end, resume the pose in PEOPLE.
# key: (far column, facing there, seconds stopped at each end)
ROUTES = {
    "shepherd": (24, "right", 3.4),
    "neighbour": (24, "up", 4.8),
    "millhand": (30, "right", 2.7),
}


def mood(clear, sent_upriver):
    """How things stand in town: which of their lines they're on."""
    return UPRIVER if sent_upriver else CLEAR if clear else FOUL


def the_list(story, clear):
    """Orrin's list: what the town still wants doing, the most pressing of it first."""
    workings = (story.get("workings") or {}).get("stage")
    if not clear:
        return ("There's one job on my list, and everybody in this town knows what it is.",
                "The drain arch, below the well. Somebody ought to go down and look. I've written 'somebody' very large."
                if story.get("gate_key") else
                "The drain arch, below the well. It's locked, and the miller has the only key. Somebody ought to ask him for it.")
    if workings != "complete":
        return ("Four miners still under the side drift, over at the excavation. That's next on the list.",
                "Rando's got the particulars. He's by the hearth in the inn, telling them to people." if workings in (None, "unstarted") else
                "Larvel's holding the rope at the top of the stair. He'll hold it till you're back, that one.")
    if not story.get("brothers_asked"):
        return ("That's the miners crossed off. Good work, whoever you are. I've written 'somebody', and underlined it.",
                "Rando's been walking up and down by the inn's hearth ever since. He's working up to something. I'd go and let him.")
    if story.get("towpath_dregs_fled") and not (story.get("tomb") or {}).get("done"):
        return ("There's a door up the bluff, off the towpath. All my list says is 'keepers', and a question mark.",
                "It's said that since before my time. I'd like to know what the question was.")
    return ("That's the list done. All of it.", "I've never seen the back of this piece of paper before. It's very clean.")


# With Rando along, people have something put by for him: {key: (lines, ((item, how many), ...))}. Only the once.
FOR_RANDO = {
    "innkeep": ((("Odile", "Rando. You never paid for that broken stool."),
                 ("Rando", "Odile, I've told everybody between here and Sunrest that you keep the best house on the road."),
                 ("Odile", "...Did you."),
                 ("Rando", "I did. I cried a bit, telling it."),
                 ("Odile", "Oh, take these. A chandler left them behind. I don't know what I'd do with them anyway.")),
                (("Ether", 2),)),
    "bartender": ((("Rando", "Bram! How's the knee?"),
                   ("Bram", "Bad. You're the only one who asks."),
                   ("Rando", "Keep it up on a stool. Not that stool."),
                   ("Bram", "Here. For the road. They're not ale, but nobody's perfect.")),
                  (("Potion", 3),)),
    "shopkeeper_f": ((("Rando", "That lead-lined chest you made, Brisa. Best joint work I ever saw. What did you do with the offcuts?"),
                      ("Brisa", "Nobody's ever asked me about the offcuts."),
                      ("Rando", "I'm asking."),
                      ("Brisa", "I made a locket. Couldn't think who'd want one. It's heavy, and it's ugly, and the dark doesn't seem to like it.")),
                     (("leadlined_locket", 1),)),
    "shopkeeper_m": ((("Pell", "No returns, Rando."),
                      ("Rando", "I haven't bought anything."),
                      ("Pell", "You've got a returning sort of face."),
                      ("Rando", "What if I took something away, and never brought it back?"),
                      ("Pell", "...That's the best offer I've had all month.")),
                     (("Remedy", 3),)),
    "quest_giver": ((("Orrin", "Rando. I've had you on this list eleven years. It says 'stool'."),
                     ("Rando", "Put your pen down a minute. What's not on the list?"),
                     ("Orrin", "...There's good ore still in that hill. Six seams. The diggers left them, for want of anybody who could dig them out without bringing the roof in."),
                     ("Rando", "I know a man who could. He's got no conversation, but he could."),
                     ("Orrin", "Don't tell anybody I told you. I've written it down that I didn't.")),
                    ()),
}


# What gets up to town from the Mill Road, the first time each of them is spoken to after it: {key: (what has happened, lines)}.
FROM_THE_ROAD = {
    "child": ("beacon", ("The big light's back! Mum says I'm not to look straight at it.", "I looked straight at it.")),
    "elder": ("beacon", ("I can see the beacon from here, if I lean. I've been leaning all morning.",)),
    "millhand": ("beacon", ("I was up on the top sail when the beacon came on. You can see all ten lamps from there, like a street.",
                            "I nearly waved. I needed that hand.")),
    "cheesemonger": ("beacon", ("My aunt walked up from Sunrest last night, after dark, by herself. She says she whistled the whole way.",)),
    "quest_giver": ("beacon", ("Road lamps, ten. Beacon, one.", "I hadn't even written it down yet. I'm writing it down now, so that I can cross it off.")),
    "greengrocer": ("goods", ("There's a mule in my carrots. It came up the road by itself, with half a harness on.",
                              "If it's Cobb's, Cobb owes me for carrots.")),
    "shopkeeper_f": ("goods", ("Cobb's iron came up on the mill's cart. Four breastplates, and every one of them smells of cheese.",
                               "It's good iron, though. Have a look.")),
}


def valid_gifts(given):
    return isinstance(given, list) and all(isinstance(key, str) and key in FOR_RANDO for key in given) and len(set(given)) == len(given)


def sheet(assets, key):
    """The name of the sheet somebody is drawn with: their own, or failing that a stand-in's, or None."""
    return next((name for name in (key, f"{key}-stand-in") if (assets / "field-cast" / f"{name}.png").is_file()), None)


def arrived(assets, where):
    """Whoever belongs here and has a picture to be drawn with."""
    return [person for person in PEOPLE if person.where == where and sheet(assets, person.key)]
