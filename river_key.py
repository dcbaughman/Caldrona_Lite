"""The River Key: a chip of stone with two glyphs on it, for the river door behind Odra in the Keepers' Tomb.

The Pallbearer leaves it behind, with Odra's flute (odras_flute.py), and nothing else does: whoever beats him has it.

    cave_story: river_key, once they have it; river_door_open, once it has been used.
"""
FLAG, DOOR = "river_key", "river_door_open"
NAME = "River Key"
# FOR TESTING: the party has the key from the start, in new journeys and saved ones. Nothing is written into a save
# until the door is opened with it. Set this to False and the key has to be won in the tomb again.
LENT = True
FOUND = (("", "Something small drops out of the dust and rolls. A chip of blue stone, with two glyphs cut in it."),
         ("Temur", "Those two. That's the door behind Odra."))


def held(story):
    """Whether the party has the key, won or lent."""
    return LENT or bool(story.get(FLAG))


def valid(story):
    """Whether what a save says about the key could have happened."""
    return not story.get(DOOR) or bool(story.get(FLAG))


def about(story):
    """What the Story page says of it."""
    if story.get(DOOR):
        return "It opened the low door behind Odra, and the stair down to Velakanta."
    return "A chip of blue stone with two glyphs cut in it, the same two as on the low door in Odra's vault."
