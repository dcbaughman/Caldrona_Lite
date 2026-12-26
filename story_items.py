"""The Story page of the Items menu: what the party is carrying that matters to what they're doing.

Nothing here is bought, sold or used from the menu. Each is there for as long as the story says the
party has it, worked out from the journey itself, so there is no second list to keep in step.
"""
from dataclasses import dataclass
from typing import Callable

import gates
import river_key
import shabti
import thorn_song


@dataclass(frozen=True)
class StoryItem:
    name: str
    icon: str                       # under assets/items
    about: Callable                 # (cave_story) -> what the menu says about it
    held: Callable                  # (app, cave_story) -> whether they have it


def _key(story):
    if story.get(gates.TOWN) and story.get(gates.FALLS):
        return "The only key to the old channel. Both its gates stand open."
    where = ("The drain arch below the well is open. The gate by the falls has its lock on the inside."
             if story.get(gates.TOWN) else
             "It turns both gates, each from its own side: the drain arch from the town, the one by the falls from within.")
    return "The only key to the old channel. " + where


def _temur(app):
    return any(person["name"] == "Temur" for person in app.party)


def _chip(app, story):
    """Temur pockets it when Sumpmaw goes down. After the thorn, they have it only if Retri kept it."""
    if story.get("thorns_answered"):
        return bool(story.get("red_chip_kept"))
    return bool((story.get("waterway") or {}).get("boss")) and _temur(app)


STORY_ITEMS = (
    StoryItem("Mill Bearings", "story/mill_bearings.png",
              lambda story: "Bearings for the mill at Windehus, wrapped against the damp. Temur's father is waiting for them.",
              lambda app, story: not story.get("mill_reunion")),
    StoryItem("Route Map", "goods/world_map.png",
              lambda story: "Korward's map of the road to Windehus: west below the ridge, then north. Press M in the fields to look at it.",
              lambda app, story: bool(app.route_map)),
    StoryItem("Rubbing of the Seal", "story/rubbing.png",
              lambda story: "Temur's charcoal rubbing of the seal at the dig. Slashes run across the old letters.",
              lambda app, story: _temur(app)),
    StoryItem(gates.KEY_NAME, "goods/iron_key.png", _key, lambda app, story: bool(story.get(gates.KEY))),
    StoryItem("Red Glass Chip", "story/red_chip.png",
              lambda story: ("It has spoken once, in Ena's voice. Mind what you say near it." if story.get("thorns_answered") else
                             "It washed up when Sumpmaw went under. The glow has gone out of it."),
              _chip),
    StoryItem("Branto's Letter", "story/letter.png",
              lambda story: "Ena isn't down from the ridge, and her green lamp is off its hook. \"Don't fuss,\" he says.",
              lambda app, story: bool(story.get("ridge_letter"))),
    StoryItem("Foreman's Last Page", "story/last_page.png",
              lambda story: "An old woman in a grey hood paid him to keep the men out of the lower seam that day. He didn't pass it on.",
              lambda app, story: bool(story.get("rando_page"))),
    StoryItem(shabti.NAME, "story/shabti.png", shabti.about, lambda app, story: shabti.carried(story)),
    StoryItem(river_key.NAME, "story/river_key.png", river_key.about, lambda app, story: bool(story.get(river_key.FLAG))),
    StoryItem("The First Verse", "story/verse.png",
              lambda story: f"Rung by the bells of Velakanta. \"{' '.join(thorn_song.FIRST_VERSE)}\"",
              lambda app, story: bool(story.get("keepers_verse"))),
)
ICONS = {item.name: item.icon for item in STORY_ITEMS}


def carried(app):
    """{name: what it is} for everything they have now, in the order it comes into the story."""
    return {item.name: item.about(app.cave_story) for item in STORY_ITEMS if item.held(app, app.cave_story)}
