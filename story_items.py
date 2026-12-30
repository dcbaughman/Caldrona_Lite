"""The Story page of the Items menu: what the party is carrying that matters to what they're doing.

Nothing here is bought, sold or used from the menu. Each is there for as long as the story says the
party has it, worked out from the journey itself, so there is no second list to keep in step.
"""
from dataclasses import dataclass
from typing import Callable

import gates
import glasshouse_map
import headwaters_map
import mill_road_map
import odras_flute
import river_key
import roost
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


def _road(story):
    return story.get("mill_road") or mill_road_map.fresh_progress()


def _refrain(story):
    p = headwaters_map.progress(story)
    left = " and ".join(where for where, up in (("off the end of the quay in the Headwaters", p["ferry"]), ("off the towpath's old pier", p["over"])) if not up)
    return "Five notes, cut in the rib of half a boat. They ask the river for the old way over: " + (left if left else "both his crossings are up") + "."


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
              lambda story: "Korward's map of the road to Windehus: west below the ridge, then north past the beacon. Press M to look at it.",
              lambda app, story: bool(app.route_map)),
    StoryItem("The Beacon's Stone", "goods/crystal_shard.png",
              lambda story: "Blue, as long as a thumb, and as warm as bread. It belongs in the beacon on the Mill Road.",
              lambda app, story: _road(story)["stone"] and not _road(story)["beacon"]),
    StoryItem("Cobb's Goods", "goods/cloth_sack.png",
              lambda story: "Breastplates, bucklers and a very old cheese, out of the lost wagon. Cobb is by the beacon, on the Mill Road.",
              lambda app, story: _road(story)["goods"] == "found"),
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
    StoryItem(river_key.NAME, "story/river_key.png", river_key.about, lambda app, story: river_key.held(story)),
    StoryItem("The First Verse", "story/verse.png",
              lambda story: f"Rung by the bells of Velakanta. \"{' '.join(thorn_song.FIRST_VERSE)}\"",
              lambda app, story: bool(story.get("keepers_verse"))),
    StoryItem(odras_flute.NAME, "story/flute.png", lambda story: odras_flute.ABOUT, lambda app, story: odras_flute.held(story)),
    StoryItem(odras_flute.SONG, "story/song.png",
              lambda story: ("Five notes, off the bells of Velakanta. The black thorn let them by for it." if story.get(odras_flute.OPEN) else
                             "Five notes, off the bells of Velakanta. It's how the first keeper asked. Temur knows it by heart."),
              lambda app, story: odras_flute.knows_song(story)),
    StoryItem("The Ferryman's Refrain", "story/refrain.png", _refrain, lambda app, story: headwaters_map.progress(story)["refrain"]),
    StoryItem("Averil's Key", "story/averils_key.png",
              lambda story: ("The door it belongs to is open." if glasshouse_map.progress(story)["door"] else "It opens the third door in the Glasshouse's long passage.")
              + " She left it for whoever asked.",
              lambda app, story: glasshouse_map.progress(story)["met"]),
    StoryItem("The Blue Lantern", "story/blue_lantern.png",
              lambda story: "Retri's lantern, with a blue glass he blew himself. It leans a little. Whoever walks behind it on the lamp road ought to stay awake.",
              lambda app, story: glasshouse_map.progress(story)["lantern"]),
    StoryItem(roost.LANTERN, "story/roost_lantern.png",
              lambda story: "Nessa's family has kept it alight for a hundred years. Any roost on the couriers' line will take a light from it.",
              lambda app, story: bool(roost.state(app)["stage"])),
    StoryItem(roost.LAST_PAGE, "story/ledger.png",
              lambda story: "The bottom of the last page of the line's ledger. \"Veskar has taken a red bird west. Shut the road. Put out the lamps behind him.\"",
              lambda app, story: bool((story.get("drovers") or {}).get("ledger"))),
    StoryItem(roost.LICENSE, "story/license.png",
              lambda story: "\"The bearer rides for the Roost.\" Made out to Retri, and signed by Nessa, Roostwarden.",
              lambda app, story: roost.licensed(app)),
    StoryItem(roost.WHISTLE, "story/whistle.png",
              lambda story: "Out of doors, it calls everybody's birds, or sends them off again. ENTER / CROSS to blow it now, or press R, or TRIANGLE, any time.",
              lambda app, story: roost.licensed(app)),
)
ICONS = {item.name: item.icon for item in STORY_ITEMS}


def carried(app):
    """{name: what it is} for everything they have now, in the order it comes into the story."""
    return {item.name: item.about(app.cave_story) for item in STORY_ITEMS if item.held(app, app.cave_story)}
