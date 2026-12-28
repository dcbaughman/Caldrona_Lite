"""Restoratives shared by the field menu, merchant, and battle."""
from equipment import stat_value
from stats import GREATER_POTION_HEAL, GREATER_POTION_SHARE, POTION_HEAL, POTION_SHARE

SUPPLIES = {
    "Potion": (10, "Restores 30 HP, or a fifth of the maximum if that is more."),
    "Greater Potion": (45, "Restores 100 HP, or a third of the maximum if that is more."),
    "Ether": (18, "Restores up to 8 MP."),
    "Greater Ether": (80, "Restores up to 20 MP."),
    "Ember Feather": (30, "Revives a fainted ally at 25% HP."),
    "Remedy": (12, "Cures Poison, Frozen, Darkness, Silence, and Webbed."),
}

# Key items are bought or found, never used from the battle or field supply lists.
KEY_ITEMS = {
    "Pitch Torch": (8, "A pitch-soaked torch. Fire loosens the silk on the den gate."),
}

# Owned from a find, never from a shop. Sell price 0 is a placeholder.
RARE_SUPPLIES = {
    "Ember Talisman": "Revives a fainted ally at full HP. Not sold.",
}

# The bottles for the road past Windehus. Fenn sells them (traders.py), and the tomb and Velakanta give them up (loot.py).
SECOND_STAGE = ("Greater Potion", "Greater Ether")
RESTORES = {                    # what each fills, how much of it, and the share of the maximum it never falls under (None: no share)
    "Potion": ("hp", POTION_HEAL, POTION_SHARE),
    "Greater Potion": ("hp", GREATER_POTION_HEAL, GREATER_POTION_SHARE),
    "Ether": ("mp", 8, None),
    "Greater Ether": ("mp", 20, None),
}


def supply_names(held, potions):
    """Show only usable supplies in catalog order, including the stronger bottles."""
    return tuple(name for name in (*SUPPLIES, *RARE_SUPPLIES)
                 if (potions if name == "Potion" else held.get(name, 0)))


def item_gain_text(name, count=1):
    return f"+{count} {name}"


def apply_supply(name, member, ailments=None):
    """Return whether the item was used and a message for the player."""
    target = member["name"]
    if name in ("Ember Talisman", "Ember Feather"):
        if member["hp"] > 0:
            return False, f"{target} is still standing."
        max_hp = stat_value(member, "max_hp")
        member["hp"] = max_hp if name == "Ember Talisman" else max(1, max_hp // 4)
        member.pop("ailments", None)
        if ailments is not None:
            ailments.clear()
        return True, f"{target} rises with {member['hp']} HP!"
    if member["hp"] <= 0:
        return False, f"{name} cannot revive a fainted member."
    if name == "Remedy":
        if ailments is None:ailments=member.get("ailments")
        if not ailments:
            return False, f"{target} has no ailments to cure."
        ailments.clear()
        return True, f"{target}'s ailments are cleansed."
    if name in KEY_ITEMS:
        return False, "Key items are not used from the supply list."
    if name not in RESTORES:
        return False, "That supply cannot be used."
    key, amount, share = RESTORES[name]
    most, current = stat_value(member, f"max_{key}"), member.get(key, 0)
    if share:
        amount = max(amount, most // share)
    restored = min(amount, most - current)
    if restored <= 0:
        return False, f"{target} already has full {key.upper()}."
    member[key] = current + restored
    return True, f"{target} recovered {restored} {key.upper()}."
