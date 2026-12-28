"""Odra's Flute, and the five notes that go with it.

The first keeper asked the mountain to sleep, and this is what she asked it with. The Pallbearer guards it in her
tomb, along with the River Key (tomb.py). The notes are the songhouse's, in Velakanta: its bells ring them once
the river is down, and Temur has them for good once the Drowned Colossus has been answered (city.py). With both, he
can ask the black thorn across the way upriver to let them by (hushwood.py, thorn_song.py).

    cave_story: odras_flute, once they have it; thorn_open, once the thorn has gone. The song has no flag of its
    own: whoever has keepers_verse and colossus_defeated knows it.

Other tunes it may learn one day, none of them written yet: the Keeper's Lullaby, the Ferryman's Refrain, the
Shepherd's Call, the Song of Remembrance, Hollow Resonance, and the Forgotten Sixth, which has to do with the great
door at the top of Velakanta. Pictures and sounds: prepare_flute.py.
"""
import river_key

FLAG, OPEN = "odras_flute", "thorn_open"
NAME = "Odra's Flute"
SONG = "The Breath of the Keepers"
NOTES = ("shala", "rivo", "luma", "kanta", "dorma")          # city_map.VERSE: the order the songhouse rings them in
ABOUT = ("Ancient ivory-colored stone with gold fittings and blue crystalline inlays. An instrument carried by the first "
         "Keeper. Five small openings run along its length. Even without breath, it hums faintly beside flowing water.")

FOUND = (("", "Odra's stone hands have come apart. Something's under them, wrapped in very old cloth."),
         ("Temur", "It isn't bone. It's stone. It's got holes down it, look. Five."),
         ("", "He holds it up. Nobody's near it, and it hums, the way a bottle does in the wind."),
         ("Temur", "\"Ask kindly,\" she said. I think this is what she asked with."),
         ("Retri", "Can you play it?"),
         ("Temur", "I can play a reed pipe. Badly."))
# For a journey that had already beaten the Pallbearer before there was a flute to find.
LATE = (("", "There's something else from Odra's tomb in Temur's satchel. It hums when the river's near."),
        ("Temur", "It's a flute. It was under her hands."),
        ("Temur", "Five holes, look. I think it's what she asked the mountain with."))
LATE_SONG = (("Temur", "And I think I know what goes on it. The bells rang it for us."),)


def held(story):
    return bool(story.get(FLAG))


def knows_song(story):
    return bool(story.get("keepers_verse") and story.get("colossus_defeated"))


def ready(story):
    """Whether Temur has what the thorn wants: the flute, and all five notes."""
    return held(story) and knows_song(story)


def received(name):
    return "", f"Received {name}. It's with the Story items."


def catch_up(story):
    """An older journey that has already beaten the Pallbearer gets what he now leaves behind. What to say about it."""
    story.pop("river_key_tries", None)                       # from when the key was a rare find
    if not story.get("pallbearer_defeated"):
        return ()
    story[river_key.FLAG] = True
    if held(story):
        return ()
    story[FLAG] = True
    return (*LATE, *(LATE_SONG if knows_song(story) else ()), received(NAME))
