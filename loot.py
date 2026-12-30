"""Sunrest's four independent kill slots and three steal slots per foe."""
from collections import Counter
from dataclasses import dataclass

from equipment import item_for
from research import ANALECTS, ECHO_ANALECT, QUARRY_ANALECT, SELVAR_ANALECT

BAZAAR_MATERIALS = {"Spider Silk": 4, "Echo Wing": 3, "Shale Chip": 5, "Brood Silk": 12,
                    "Toadstone": 9, "Wolf Pelt": 6, "Silver Ore": 16, "Sunstone Shard": 28, "Gilded Ash": 22,
                    "Drowned Bronze": 36, "Sea-Glass Chip": 32, "Dream Pebble": 40}
LOOT_DESCRIPTIONS = {
    "Spider Silk": "Sticky silk gathered from Sunrest spiders.",
    "Echo Wing": "A thin wing from an Echo Bat.",
    "Shale Chip": "A flake of cavern shale.",
    "Brood Silk": "Dense silk spun by the brood.",
    "Toadstone": "A river-worn stone from the grasslands and the Old Waterway.",
    "Silver Ore": "Good ore, dug out of the old mine by somebody who knows how.",
    "Sunstone Shard": "A warm sliver cracked from a Buried Sun construct's core.",
    "Gilded Ash": "Fine gold-flecked tomb dust swept from the keepers' lamps.",
    "Drowned Bronze": "Green-patinated bronze salvaged from Velakanta's bells and mail.",
    "Sea-Glass Chip": "A cool blue glass float worn smooth in the sunken market.",
    "Dream Pebble": "River stone with a thread of red in it. It's warm, like something somebody has just put down.",
    "Wolf Pelt": "A coarse pelt from an Ashmane Wolf.",
}
ANALECT_DESCRIPTIONS = {
    QUARRY_ANALECT: "Quarry notes. Study them in the Tome to research abilities.",
    ECHO_ANALECT: "Echo notes. Study them in the Tome to research abilities.",
    SELVAR_ANALECT: "Selvar notes bound from Larvel's rubbings. Study them in the Tome.",
}
# What Merren takes: what the first country gives, the fields, the quarry and the den. Everything else, and whatever is
# added to BAZAAR_MATERIALS later, is for Fenn at the towpath's port.
MERREN_BUYS = ("Spider Silk", "Echo Wing", "Shale Chip", "Brood Silk", "Silver Ore", "Wolf Pelt")
# Both regions drop Toadstones and both bazaars use them. Fenn pays more at the port.
MERREN_TOADSTONE_PRICE = 8
# Gear, price, and cumulative materials sold to whoever keeps it: Merren's, then Fenn's.
BAZAAR = {
    "field_guard": (24, {"Spider Silk": 3, "Shale Chip": 2}),
    "quarry_mantle": (50, {"Echo Wing": 3, "Shale Chip": 4}),
    "pickpocket_dirk": (65, {"Spider Silk": 4, "Echo Wing": 3}),
    "silkweave_coat": (46, {"Spider Silk": 3, "Echo Wing": 2}),
    "embersteel_blade": (54, {"Shale Chip": 3, "Echo Wing": 2}),
    "toadstone_charm": (72, {"Toadstone": 3, "Wolf Pelt": 2}),
}
STEAL_ODDS = (0.55, 0.10, 0.15)
EQUIPPED_STEAL_ODDS = (0.80, 0.30, 0.22)
# First cave kills of these foes guarantee the matching Analect if the party has none.
ANALECT_GUARANTEES = {
    QUARRY_ANALECT: ("Ivory Spider", "Rock Crawler"),
    ECHO_ANALECT: ("Echo Bat",),
}
SALVAGE = {
    "mossheart_charm": (90, {"Toadstone": 4}),
    "sluice_ring": (90, {"Toadstone": 6}),
    "keepers_band": (240, {"Gilded Ash": 5, "Sunstone Shard": 3}),
    "chisel_charm": (240, {"Sunstone Shard": 5, "Gilded Ash": 3}),
    "velakantan_mail": (480, {"Drowned Bronze": 6, "Sea-Glass Chip": 4}),
}


@dataclass(frozen=True)
class LootProfile:
    rank: str
    rp: int
    drops: tuple[tuple[str, float], ...]
    steal: tuple[str, str, str]
    fixed: tuple[str, ...] = ()


PROFILES = {
    "Ivory Spider": LootProfile("Regular", 1,
        (("Spider Silk", 0.38), ("Potion", 0.12), ("leather_vest", 0.025), (QUARRY_ANALECT, 0.008)),
        ("Spider Silk", "Potion", QUARRY_ANALECT)),
    "Echo Bat": LootProfile("Regular", 1,
        (("Echo Wing", 0.36), ("Ether", 0.09), ("lucky_charm", 0.02), (ECHO_ANALECT, 0.008)),
        ("Echo Wing", "Potion", ECHO_ANALECT)),
    "Rock Crawler": LootProfile("Regular", 1,
        (("Shale Chip", 0.42), ("Potion", 0.10), ("field_guard", 0.025), (QUARRY_ANALECT, 0.008)),
        ("Shale Chip", "Ether", QUARRY_ANALECT)),
    "Cinder Hornet": LootProfile("Regular", 2,
        (("Remedy", .28), ("Potion", .14), ("Toadstone", .22), ("lucky_charm", .02)),
        ("Remedy", "Potion", "Toadstone")),
    "Ashmane Wolf": LootProfile("Regular", 2,
        (("Wolf Pelt", .34), ("Potion", .32), ("Ether", .10), ("quarry_coat", .025)),
        ("Wolf Pelt", "Potion", "Ether")),
    "Torshield Ram": LootProfile("Regular", 2,
        (("Shale Chip", .30), ("Potion", .22), ("Toadstone", .18), ("field_guard", .02)),
        ("Potion", "Shale Chip", "Toadstone")),
    "Hollow Weaver": LootProfile("Regular", 2,
        (("Spider Silk", .72), ("Remedy", .28), ("Brood Silk", .24), ("silkweave_coat", .045)),
        ("Spider Silk", "Remedy", "silkweave_coat")),
    "Emberwraith": LootProfile("Regular", 2,
        (("Ether", .31), ("Remedy", .18), ("Ember Feather", .12), ("embersteel_blade", .04)),
        ("Ether", "Ember Feather", "embersteel_blade")),
    "Silk Sarcophagus": LootProfile("Regular", 3,
        (("Brood Silk", .48), ("Remedy", .32), ("silkweave_coat", .07), ("Ember Talisman", .025)),
        ("Brood Silk", "Remedy", "Ember Talisman")),
    "Brood Stalker": LootProfile("Elite", 3,
        (("Brood Silk", .66), ("Remedy", .40), ("silkweave_coat", .08), ("embersteel_blade", .05)),
        ("Brood Silk", "Remedy", "silkweave_coat")),
    "Drain Toad": LootProfile("Regular", 2,
        (("Toadstone", .40), ("Remedy", .16), ("Potion", .12), ("mossheart_charm", .01)),
        ("Toadstone", "Remedy", "Ether")),
    "Bilge Rat": LootProfile("Regular", 2,
        (("Potion", .30), ("Remedy", .14), ("Ether", .06), ("lucky_charm", .02)),
        ("Potion", "Remedy", "Ether")),
    "Murkling": LootProfile("Regular", 3,
        (("Ether", .30), ("Toadstone", .20), ("Remedy", .14), ("sluice_ring", .015)),
        ("Ether", "Toadstone", "sluice_ring")),
    "Dreg Lookout": LootProfile("Elite", 2,
        (("Potion", .30), ("Ether", .14), ("Remedy", .12), ("barrel_buckler", .03)),
        ("Potion", "Ether", "barrel_buckler")),
    "Dreg Bruiser": LootProfile("Elite", 3,
        (("Potion", .50), ("Remedy", .20), ("Shale Chip", .20), ("barrel_buckler", .05)),
        ("Potion", "Shale Chip", "barrel_buckler")),
    "Vetch": LootProfile("Elite", 4,
        (("Ether", .60), ("Remedy", .50), ("Ember Feather", .20), ("lucky_charm", .05)),
        ("Ether", "Ember Feather", "sluice_ring")),
    "Sumpmaw": LootProfile("Boss", 7,
        (("Toadstone", .75), ("Ether", .40), ("Ember Feather", .20), ("siltwalkers", .05)),
        ("Toadstone", "Ether", "Ember Feather"), ("sumpmaw_hide",)),
    "Den Mother": LootProfile("Boss", 8,
        (("Brood Silk", 0.75), ("Ember Feather", 0.24), ("quarry_mantle", 0.20), ("pickpocket_dirk", 0.045)),
        ("Brood Silk", "Ember Feather", "pickpocket_dirk"), ("broodguard_seal", "silkweave_coat")),
    "Shalehorn": LootProfile("Boss", 5,
        (("Shale Chip", 0.75), ("Ether", 0.25), ("Ember Feather", 0.12), ("Ember Talisman", 0.035)),
        ("Shale Chip", "Ether", "Ember Talisman"), ("shalehorn_crook",)),
    "Ember Wyvern": LootProfile("Boss", 4,
        (("Shale Chip", 0.75), ("Ether", 0.30), ("Remedy", 0.20), ("quarry_coat", 0.06)),
        ("Shale Chip", "Ether", "Remedy")),
    "Cinder Scarab": LootProfile("Regular", 4,
        (("Sunstone Shard", .45), ("Remedy", .24), ("Greater Potion", .16), ("Ember Talisman", .03)),
        ("Sunstone Shard", "Remedy", "Ember Talisman")),
    "Votive": LootProfile("Regular", 4,
        (("Gilded Ash", .50), ("Greater Ether", .16), ("Ember Feather", .14), ("keepers_band", .025)),
        ("Gilded Ash", "Greater Ether", "keepers_band")),
    "Gravehand": LootProfile("Regular", 4,
        (("Gilded Ash", .44), ("Greater Potion", .20), ("Sunstone Shard", .24), ("chisel_charm", .025)),
        ("Gilded Ash", "Sunstone Shard", "chisel_charm")),
    "Sepulcher Hound": LootProfile("Elite", 5,
        (("Sunstone Shard", .52), ("Gilded Ash", .32), ("Ember Feather", .18), (SELVAR_ANALECT, .035)),
        ("Sunstone Shard", "Ember Feather", SELVAR_ANALECT)),
    "The Pallbearer": LootProfile("Boss", 10,
        (("Sunstone Shard", .85), ("Gilded Ash", .70), ("Ember Feather", .35), ("lullaby_veil", .08)),
        ("Sunstone Shard", "Ember Feather", "odras_chime"), ("odras_chime", "keepers_band")),
    "Briar Shrike": LootProfile("Regular", 3,
        (("Remedy", .30), ("Potion", .22), ("Ether", .12), ("mossheart_charm", .01)),
        ("Remedy", "Ether", "Ember Feather")),
    "Crag Lynx": LootProfile("Regular", 3,
        (("Potion", .34), ("Ether", .16), ("Greater Potion", .06), ("siltwalkers", .01)),
        ("Potion", "Ether", "Greater Potion")),
    "Marker Golem": LootProfile("Regular", 3,
        (("Shale Chip", .40), ("Potion", .24), ("Silver Ore", .14), ("Greater Potion", .06)),
        ("Shale Chip", "Silver Ore", "Greater Potion")),
    "Burr Crow": LootProfile("Regular", 2,
        (("Remedy", .24), ("Potion", .16), ("Ether", .08), ("Echo Analect", .05)),
        ("Remedy", "Potion", "Ether")),
    "Ditch Badger": LootProfile("Regular", 2,
        (("Potion", .26), ("Ether", .10), ("Echo Analect", .05), ("lucky_charm", .02)),
        ("Potion", "Ether", "Ember Feather")),
    "Bracken Boar": LootProfile("Regular", 2,
        (("Shale Chip", .34), ("Potion", .22), ("Ether", .08), ("Quarry Analect", .05)),
        ("Shale Chip", "Potion", "Ether")),
    "Winnowing Owl": LootProfile("Regular", 3,
        (("Remedy", .28), ("Potion", .20), ("Ether", .12), ("Echo Analect", .07)),
        ("Remedy", "Potion", "Ember Feather")),
    "Scarecrow Stalk": LootProfile("Regular", 3,
        (("Potion", .32), ("Ether", .14), ("Echo Analect", .07), ("Ember Feather", .05)),
        ("Potion", "Ether", "Ember Feather")),
    "Hay-Golem": LootProfile("Regular", 3,
        (("Shale Chip", .40), ("Potion", .24), ("Quarry Analect", .07), ("Silver Ore", .06)),
        ("Shale Chip", "Potion", "Silver Ore")),
    "Harrow": LootProfile("Boss", 6,
        (("Ether", .60), ("Potion", .50), ("Remedy", .40), ("Ember Feather", .30)),
        ("Potion", "Ether", "Ember Feather"), ("harrow_tuft",)),
    **dict.fromkeys(("Dreg Rustler", "Burr", "Tick"), LootProfile("Elite", 3,
        (("Potion", .36), ("Ether", .18), ("Remedy", .16), ("barrel_buckler", .04)),
        ("Potion", "Ether", "barrel_buckler"))),
    "Ragwort": LootProfile("Boss", 8,
        (("Greater Potion", .80), ("Greater Ether", .50), ("Ember Feather", .30), ("Silver Ore", .60)),
        ("Greater Potion", "Ember Feather", "drovers_hat"), ("drovers_hat",)),
    "Chime Wraith": LootProfile("Regular", 5,
        (("Drowned Bronze", .48), ("Greater Ether", .18), ("Remedy", .18), ("songhouse_mantle", .025)),
        ("Drowned Bronze", "Greater Ether", "songhouse_mantle")),
    "Kiln-Drowned": LootProfile("Regular", 5,
        (("Sea-Glass Chip", .50), ("Greater Potion", .24), ("Drowned Bronze", .22), ("riverglass", .025)),
        ("Sea-Glass Chip", "Greater Potion", "riverglass")),
    "Sluice Eel": LootProfile("Regular", 5,
        (("Sea-Glass Chip", .42), ("Greater Potion", .22), ("Ember Feather", .14), ("lampwrights_lantern", .025)),
        ("Sea-Glass Chip", "Greater Potion", "lampwrights_lantern")),
    "Watch-Husk": LootProfile("Elite", 6,
        (("Drowned Bronze", .58), ("Ember Feather", .22), ("velakantan_mail", .03), (SELVAR_ANALECT, .04)),
        ("Drowned Bronze", "Ember Feather", "velakantan_mail")),
    "Blind Mason": LootProfile("Regular", 6,
        (("Dream Pebble", .52), ("Greater Potion", .24), ("Silver Ore", .30), ("chisel_charm", .02)),
        ("Dream Pebble", "Greater Potion", "chisel_charm")),
    "Unlit Bearer": LootProfile("Regular", 6,
        (("Dream Pebble", .46), ("Ember Feather", .20), ("Remedy", .18), ("lampwrights_lantern", .02)),
        ("Dream Pebble", "Ember Feather", "lampwrights_lantern")),
    "Hushed Chorister": LootProfile("Regular", 6,
        (("Dream Pebble", .46), ("Greater Ether", .24), ("Remedy", .18), ("riverglass", .02)),
        ("Dream Pebble", "Greater Ether", "riverglass")),
    "Spate Hound": LootProfile("Regular", 6,
        (("Dream Pebble", .34), ("Greater Potion", .24), ("Greater Ether", .16), ("sluice_ring", .03)),
        ("Dream Pebble", "Greater Potion", "sluice_ring")),
    "Granina": LootProfile("Boss", 18, (), ("Dream Pebble",) * 3),               # he had nothing they wanted
    "The Drowned Colossus": LootProfile("Boss", 14,
        (("Drowned Bronze", .90), ("Sea-Glass Chip", .80), ("Ember Feather", .45), ("velakantan_mail", .12)),
        ("Drowned Bronze", "Ember Feather", "riverglass"), ("songhouse_mantle", "lampwrights_lantern")),
}


def roll_kill(profile, rng):
    drops = Counter(profile.fixed)
    for item, odds in profile.drops:
        if rng.random() < odds:
            drops[item] += 1
    return drops


def roll_steal(profile, rng, enhanced=False):
    odds = EQUIPPED_STEAL_ODDS if enhanced else STEAL_ODDS
    return Counter(item for item, chance in zip(profile.steal, odds) if rng.random() < chance)


def loot_name(key):
    gear = item_for(key)
    return gear.name if gear else key


def guarantee_analects(drops, killed_names, owned):
    """Grant the first Quarry or Echo Analect after a matching cave kill."""
    for analect, foes in ANALECT_GUARANTEES.items():
        if owned.get(analect, 0) or drops.get(analect, 0):
            continue
        if any(name in foes for name in killed_names):
            drops[analect] += 1
    return drops


def loot_inspect(name):
    """Read-only Items-menu text: description, and who gives what for it."""
    if name in BAZAAR_MATERIALS:
        price = BAZAAR_MATERIALS[name]
        note = LOOT_DESCRIPTIONS.get(name, name)
        if name == "Toadstone":
            return f"{note} Sell to Merren for {MERREN_TOADSTONE_PRICE} gold or Fenn at the port for {price} gold."
        who = "Merren" if name in MERREN_BUYS else "Fenn, at the towpath port,"
        return f"{note} Sell to {who} for {price} gold."
    if name in ANALECTS:
        return ANALECT_DESCRIPTIONS.get(name, name) + " Not sold."
    if name in LOOT_DESCRIPTIONS:
        return LOOT_DESCRIPTIONS[name] + " Keep it for later trades."
    return name
