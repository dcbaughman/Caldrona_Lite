"""The River Key: a chip of stone with two glyphs on it, for the river door behind Odra in the Keepers' Tomb.

Only what walks in the tomb carries it, and there is only the one. It starts to turn up once Odra's vault is
open. The first fight won in there after that has a 2 in 100 chance of it, and every one that doesn't drop it
makes the next 2 better: eight or nine fights as a rule, nine parties in ten inside 14, and 50 at the very worst.

    cave_story: river_key, once they have it; river_key_tries, the fights that didn't have it;
    river_door_open, once it has been used. Any battle won in the tomb counts
    (Caldrona_Lite._finish_battle).
"""
FLAG, TRIES, DOOR = "river_key", "river_key_tries", "river_door_open"
NAME = "River Key"
FIRST, MORE = 2, 2                       # chances in a hundred
# FOR TESTING: the party has the key from the start, in new journeys and saved ones. Nothing is written into a save
# until the door is opened with it. Set this to False and the key has to be won in the tomb again.
LENT = True
FOUND = (("", "Something small drops out of the dust and rolls. A chip of blue stone, with two glyphs cut in it."),
         ("Temur", "Those two. That's the door behind Odra."))


def held(story):
    """Whether the party has the key, won or lent."""
    return LENT or bool(story.get(FLAG))


def chance(story):
    """How many times in a hundred the next fight won in the tomb will drop it."""
    vault = "vault" in (story.get("tomb") or {}).get("seals", ())
    if held(story) or not vault:
        return 0
    return min(100, FIRST + MORE * story.get(TRIES, 0))


def won(story, rng):
    """A fight has been won in the tomb. True if it left the key behind."""
    odds = chance(story)
    if not odds:
        return False
    if rng.random() * 100 < odds:
        story[FLAG] = True
        return True
    story[TRIES] = story.get(TRIES, 0) + 1
    return False


def valid(story):
    """Whether what a save says about the key could have happened."""
    tries = story.get(TRIES, 0)
    return type(tries) is int and 0 <= tries < 100 // MORE and (not story.get(DOOR) or bool(story.get(FLAG)))


def about(story):
    """What the Story page says of it."""
    if story.get(DOOR):
        return "It opened the low door behind Odra, and the stair down to Velakanta."
    return "A chip of blue stone with two glyphs cut in it, the same two as on the low door in Odra's vault."
