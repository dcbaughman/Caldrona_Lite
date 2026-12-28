"""What is said at the black thorn, and by the log that night (hushwood.py stages it), and what to do about it.

At the thorn, Temur says the keepers' line and the wood hears it. Then the dead chip of the Call
Stone wakes in his satchel, first in Ena's voice, then in Averil's: she keeps the High Order's vault,
she took the red stone, and hers is the slash on the foreman's silver, the freight tag and the seal at
the dig. Back at the glade Seren owns up to whose breath is in the glass, and in the night they see
Ena's green lamp on the ridge, going the wrong way.

The thorn wants asking the way the first keeper asked: with her flute, and all five notes (odras_flute.py). The
flute is in the Keepers' Tomb and the notes are in Velakanta, under it, so the way on goes through both. Whoever
has been there already gets another scene at the thorn, and only has to come back once it is morning. Then THE_ASKING
is played, and the way to the Headwaters is open for good.

Everything here is text. (speaker, line); "" is narration. Rando's and Larvel's lines are only spoken by whichever
of them is walking with the party (brothers.py). Flags live at the top of the cave story:
    thorns_answered    the scene at the thorn has played
    red_chip_kept      Retri kept the chip (absent if he left it in the thorn)
    glade_truth        the night by the log has played
    lamp_recut         they have found the carved lamp cut over, sharp as new
    thorn_open         the thorn has let them by
"""
import odras_flute
import river_key

BACK_TO_GLADE = "Go back to the glade and rest"
SEEK_KEEPERS = "Seek the first keeper, in the tomb above the towpath"
TAKE_STAIR = "Take the low door behind Odra, and the stair down"
FIND_SONG = "Find the keepers' song in Velakanta"
ANSWER_CITY = "Answer what woke under the songhouse"
PLAY_IT = "Play the keepers' song to the black thorn"
HEADWATERS = "Follow the river to the Headwaters"
CHIP_OPTIONS = ("Keep the chip", "Leave it in the thorn")


def objective(story, otherwise):
    """What to do next once Seren is along; `otherwise` until they've come to the thorn."""
    if story.get("glade_truth"):
        return way_on(story)
    return BACK_TO_GLADE if story.get("thorns_answered") else otherwise


def way_on(story):
    """What the thorn still wants of them, in the order they can get it."""
    if story.get(odras_flute.OPEN):
        return HEADWATERS
    if not odras_flute.held(story):
        return SEEK_KEEPERS
    if not story.get("keepers_verse"):
        return FIND_SONG if story.get(river_key.DOOR) else TAKE_STAIR
    return PLAY_IT if odras_flute.knows_song(story) else ANSWER_CITY


TOUCH = ("", "He lays his palm flat on the nearest stem, the way he'd steady a stone before a cut.")
LIFTS = ("", "He stands in close to the nearest stem, and lifts the flute. This near the river, it's humming already.")


def at_the_thorn(tomb_done, verse=False, flute=False, song=False):
    """verse: Temur has the start of the song as well as the end of it, from the bells of the sunken city. flute, song:
    he has Odra's flute, and all five notes for it. Whichever it is, he goes up to the thorn at TOUCH or LIFTS."""
    if flute:
        asks = (("Temur", "And I've got what she asked with."), LIFTS,
                ("", "The first note, and the second. The stems lean in to hear it. He has the third one ready.") if song else
                ("", "He plays the end of the verse, the only part he has, the way his father says it over the lamp."))
    else:
        asks = (TOUCH, *((("Temur", line) for line in FIRST_VERSE) if verse else ()), ("Temur", "Sleep, mountain. We keep the song."))
    return (
        ("", "The path stops at a wall of black thorn. The stems are thick as a wrist, and still wet."),
        ("Seren", "This wasn't here when I came down. The stone's stirring the wood as it goes."),
        ("Retri", "Can we cut it?"),
        ("Seren", "You can try. It'll grow faster than you swing."),
        ("Temur", "Maybe it isn't for cutting. The boundary stone says walk quiet. That's manners, not a warning."),
        ("Temur", "Odra said they never made it sleep. They asked. So somebody ought to ask.") if tomb_done else
        ("Temur", "There's a line every tablet I've ever logged ends on. My father says it over the lamp when he shuts up the mill."),
        *asks,
    )


# As the bells of Velakanta ring it (city.py), and as its songhouse has it cut on the wall (city_map.py).
FIRST_VERSE = ("From the mountain, the river. By the river, the lamp.", "By the lamp, the song. By the song, sleep.")


def the_gap(verse=False):
    """The wood hears him. With the whole verse it opens a good deal further, before it is stopped."""
    return (
        *((("", "The stem goes slack, and the one behind it, and the one behind that, all the way back like a breath let out."),
           ("", "A gap opens, wide enough for a shoulder. At the far end of it, for a moment, there's a blue light.")) if verse else
          (("", "The stem goes slack. Then the one behind it. A gap opens, no wider than a hand."),)),
        ("Retri", "...Temur."),
        ("Temur", "I know. Don't say anything."),
    )


THE_CHIP = (
    ("", "Something in Temur's satchel lights up red, straight through the paper."),
    ("Temur", "The chip from the drain. I kept it. It was dead. I swear it was dead."),
    ("A voice", "Retri? Is the lamp lit? I can't see it from here."),
    ("Retri", "...Ena?"),
    ("Seren", "Don't answer it. That's the stone. It does whatever voice you're listening for."),
    ("Another voice", "That's unkind, Seren. It isn't doing a voice. It's dreaming one."),
)


def averil(trail_search, flute=False):
    """trail_search: this journey began on the mountain trail, so it was she who shut Temur in. flute: he has Odra's."""
    hers = (
        ("Averil", "And is that Odra's flute? Thirty years, and that tomb never once opened for me."),
        ("Temur", "Did you ask it?"),
        ("Averil", "...No. I don't believe I ever did."),
    ) if flute else ()
    stair = (
        ("Averil", "And you've the lad with the charcoal. I'm sorry about the stair. I couldn't have that rubbing go down the hill before I was done."),
        ("Temur", "That was you? You shut me in with Shalehorn!"),
        ("Averil", "I thought you'd have the sense to sit still."),
    ) if trail_search else (
        ("Averil", "And the miller's lad, with his rubbing. Keep it dry. It may be the last one anybody takes."),
    )
    return (
        ("", "This one is older, and in no hurry at all. The gap in the thorn draws shut."),
        ("Seren", "Averil? You told me it was stolen."),
        ("Averil", "It was, my dear. You'd have broken it, and you'd never have forgiven yourself. It still knows your breath."),
        ("", "Temur looks at Seren. Seren looks at the burn on her hand."),
        *stair,
        *hers,
        ("Retri", "What do you want with the mountain?"),
        ("Averil", "Thirty years I've walked these markers. The letters are wearing through, and there's nobody left to cut them."),
        ("Averil", "It's going to wake. I'd sooner it woke with somebody sitting by the bed."),
        ("Retri", "There are people living on that bed."),
        ("Averil", "Then go home to them, courier. The west road's open. I'd start tonight."),
        ("Retri", "Everybody keeps telling me that."),
        ("Averil", "Walk quiet, all of you."),
    )


GONE_DARK = (
    ("", "The chip goes dark. Where the gap was, the thorn stands twice as thick."),
    ("Rando", "I've been thrown out of a lot of places. Never that politely."),
    ("Larvel", "So that's the grey hood. She paid to have us kept out of that seam. ...She needn't have. I'll give her that."),
    ("Seren", "That glass hears as well as it talks. Leave it here, or she comes with us."),
)
BACK = ("Seren", "Back to the glade. I owe you both something, and I won't pay it here.")
KEPT = (
    ("Retri", "That was Ena. I'm not leaving her in a hedge."),
    ("Seren", "Then wrap it up, and mind what you say near it."),
    ("", "Temur folds the chip in a rubbing, twice over, and hands it across. It weighs nothing at all."),
    BACK,
)
LEFT = (
    ("", "Retri sets the chip down among the roots. It takes him two goes to open his hand."),
    ("Temur", "You're sure?"),
    ("Retri", "No. Walk."),
    BACK,
)


def thorn_again(tomb_done, verse=False, flute=False, song=False):
    if flute and song:                                        # and it isn't morning yet
        return (("Temur", "I could finish it. I know how it goes."),
                ("Seren", "Not tonight. The glade first. You should hear what I did before you play that."))
    if flute:
        return (("", "Temur plays it what he has. The stems stir, and settle again."),
                ("Temur", "It's waiting for the rest. That's only how it ends. I haven't got how it starts."),
                ("Retri", "Then we find somebody who did."))
    if verse:
        return (
            ("", "Temur says the first verse to it, quietly, all the way through."),
            ("", "Every stem leans in a little, the way people do when they know the tune."),
            ("Seren", "It wants to. It's being told not to."),
            ("Retri", "Then next time there's three of us asking."),
        )
    return (
        ("", "The thorn has closed up tighter than before."),
        ("Temur", "It heard me, though."),
        ("Seren", "It did. It heard her better."),
        ("Retri", "Then next time there's three of us asking."),
        *(() if tomb_done else (("Temur", "There'll be more of the verse in that tomb over the towpath."),)),
    )


def by_the_log(trail_search, chip_kept):
    purple = (
        ("Temur", "A purple light came down behind me on that stair. I thought the mountain did it."),
        ("Seren", "The keepers' light is blue. Purple's ours. She taught me that one, too."),
    ) if trail_search else ()
    chip = (("", "The chip sits wrapped on the moss between them. Nobody sits very near it."),) if chip_kept else (
        ("Seren", "You still left it there."), ("Retri", "I know what I did."))
    return (
        ("", "The light goes early under these trees. They sit down along the trunk like people waiting for a cart."),
        ("Temur", "\"It still knows your breath.\""),
        ("Seren", "You asked whose hand was on the glass. Someone I trusted, I said. Well. I used to."),
        ("Retri", "You made it."),
        ("Seren", "Nine days on the ridge till Granina was breathing with me. Then one breath into the glass. It's the best thing I ever made."),
        ("Larvel", "You make a thing as well as you can. What it gets used for after isn't in the making."),
        ("Rando", "I've never made anything in my life. I'd be frightened to, after that."),
        ("Temur", "That's what the ring is. On your hand."),
        ("Seren", "The end of a blowpipe. It's got a memory, that stone."),
        ("Seren", "Averil keeps the Order's vault. She showed me how thin the letters were. A red stone could carry the song back in, she said."),
        ("Seren", "The Order said break it. Next morning it was gone. Averil came and told me herself. She sat by my bed all night."),
        *purple,
        ("Temur", "She's wrong, though. My father keeps every stone in that town. Hammer and chisel, one letter at a time."),
        ("Seren", "And how many of him are there?"),
        ("Temur", "...Him. And me."),
        ("Seren", "That's the trouble with Averil. She can count."),
        ("Temur", "Then I'll cut them again. Every marker she's been at. The thorn heard me say it. It'll hear it better in stone."),
        ("Seren", "Not while my stone's shouting over you. It has to be broken, and it has to be me that does it."),
        ("Retri", "What happens to Ena if you break it?"),
        ("Seren", "...I don't know."),
        ("Retri", "Then nobody breaks anything till we do."),
        ("Temur", "It might not even be her, Retri."),
        ("Retri", "She asked if the lamp was lit. Who else would ask me that?"),
        *chip,
    )


def the_ridge(oil_sent, letter_read):
    """Full dark, and Branto's lamps: both alight if he was sent the oil, one if he wasn't."""
    if oil_sent:
        lamps = (("", "High up, two small yellow lights, steady as nails."),
                 ("Retri", "He got the oil. Look at that. He's got them both lit."))
    else:
        lamps = (("", "High up, one small yellow light, where there ought to be two."),
                 ("Retri", "He's down to one. I should have sent the oil.") if letter_read else
                 ("Retri", "He's down to one. He'll be out of oil by now, and grumbling."))
    return (
        ("Temur", "Retri. Wake up. Come and look at this."),
        ("", "Full dark. The river's bent so far round up here that the end of the ridge shows through the trees."),
        ("Retri", "That's my side. That's our trail."),
        *lamps,
    )


THE_GREEN_LAMP = (
    ("", "Then a third. Lower down, where there isn't a post. It's green, and it's moving."),
    ("Retri", "Green glass. That's Ena's own lamp. That's her! She's on the trail, she's coming down!"),
    ("", "The green light goes along the ridge, slow and even, toward the head of the river."),
    ("Temur", "...Retri. Down's the other way."),
)
MORNING = (
    ("Seren", "The head of the river. That's where Averil's taking the stone."),
    ("Retri", "And that's where Ena's walking. Good. Then it's one road."),
    ("Temur", "With a hedge in it."),
)


def morning(story):
    """MORNING, and then what they mean to do about the hedge, which depends on what they have found already."""
    if odras_flute.ready(story):
        plan = (("Temur", "She stopped me at the third note. I don't think she'll want to hear the fifth."),
                ("Seren", "Then play it before she's awake."))
    elif odras_flute.held(story):
        plan = (("Seren", "It wanted to open for that flute. It was waiting for you to go on."),
                ("Temur", "There isn't any more. The end of the verse is all anybody's got."),
                ("Retri", "There's a stair behind Odra that goes down to the water. Somebody built that for a reason."))
    else:
        plan = (("Seren", "It wanted to open. She was louder than you, that's all."),
                ("Temur", "Odra asked it, and it listened to her. Nobody was louder than Odra.") if (story.get("tomb") or {}).get("done") else
                ("Temur", "The first keepers asked it, and it listened. If anybody knows how, it's them."),
                ("Retri", "They're a long time dead, Temur."),
                ("Temur", "They're up the steps over the towpath. And they never stopped writing things down."))
    return (*MORNING, *plan)


# The Breath of the Keepers. hushwood.py plays it: APPROACH, five notes on the flute, and then ANSWERED.
def approach(from_chapel):
    """from_chapel: they have opened the long stair from the city, up into the fields."""
    left = "the chapel" if from_chapel else "the city"
    return (
        ("Retri", "Well?"),
        ("Temur", "Give me a moment."),
        ("Retri", f"You've been playing that thing since we left {left}."),
        ("Temur", "And you've been complaining about it since we left " + left + "."),
        ("Seren", "Both of you. Listen."),
    )


ANSWERED = (
    ("Temur", "Did you hear that?"),
    ("Seren", "It remembers."),
    ("Retri", "Come on. We've kept Ena waiting long enough."),
)
OLD_STONE = (("", "A boundary stone, older than the two at the edge of the wood. There are two words left on it: ASK KINDLY."),)
OLD_STONE_LIT = (("", "A boundary stone, older than the two at the edge of the wood. ASK KINDLY, it says, in blue light."),)
# As far as the way goes, for now.
FIRST_LOOK = (
    ("", "Past the thorn the path climbs, and the river comes down to meet it, white over bare rock."),
    ("Seren", "The Headwaters. It's a day's climb, if it lets us."),
    ("Temur", "It's breathing. Between the falls. Can you hear it?"),
    ("Retri", "Then we go up rested. Once we start on that, I'm not turning round."),
)
LOOK_AGAIN = (("Retri", "Not yet. Once we start on that climb, I'm not turning round."),)
TO_COME = ("", "The Headwaters are the next chapter of this journey. The way up isn't open yet.")
LOG_RECUT = ("", "The little lamp carved in the bark has been cut over in the night, sharp as new.")
LOG_FOUND = (
    LOG_RECUT,
    ("Retri", "That's good."),
    ("Temur", "It's only a lamp."),
    ("Retri", "I know. It's good."),
)
