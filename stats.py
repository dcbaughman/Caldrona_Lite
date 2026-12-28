"""Starting statistics for the first party and cavern creatures."""
from classes import current_job
from equipment import stat_value

RETRI = {"max_hp": 60, "max_mp": 8, "strength": 8, "defense": 2,
         "magic": 3, "magic_defense": 3, "agility": 8, "luck": 8,
         "evasion": 5, "accuracy": 8}
TEMUR = {"max_hp": 82, "max_mp": 6, "strength": 11, "defense": 4,
         "magic": 2, "magic_defense": 3, "agility": 5, "luck": 7,
         "evasion": 3, "accuracy": 7}
# Seren, the High Order's enchanter met in the Hushwood: frail, quick, and the strongest magic of
# anybody. The red stone broke her binding along with her ward, so she joins unbound (hushwood.recruit).
SEREN = {"max_hp": 52, "max_mp": 14, "strength": 6, "defense": 2,
         "magic": 7, "magic_defense": 5, "agility": 7, "luck": 8,
         "evasion": 5, "accuracy": 7}
# The brothers from Sunrest, of whom one comes along (brothers.py). Rando is quick, lucky and easily knocked
# over; Larvel is neither quick nor easily knocked over.
RANDO = {"max_hp": 58, "max_mp": 10, "strength": 8, "defense": 2,
         "magic": 3, "magic_defense": 4, "agility": 9, "luck": 11,
         "evasion": 6, "accuracy": 8}
LARVEL = {"max_hp": 90, "max_mp": 7, "strength": 10, "defense": 5,
          "magic": 2, "magic_defense": 2, "agility": 4, "luck": 6,
          "evasion": 2, "accuracy": 7}
PARTY_NAMES = ("Retri", "Temur", "Seren", "Rando", "Larvel")
POTION_HEAL = 30
POTION_SHARE = 5        # or a fifth of the drinker's maximum, whichever is more
GREATER_POTION_HEAL = 100
GREATER_POTION_SHARE = 3
# What a level is worth to each of them, whatever stone they bind to: {stat: how much every ten levels}, dealt
# out evenly. Retri is even at everything. The others each have something they'll always be better at.
GROWTH = {
    "Retri": {"max_hp": 80, "max_mp": 5, "strength": 10, "defense": 5, "magic": 5, "magic_defense": 5, "agility": 5},
    "Temur": {"max_hp": 100, "max_mp": 4, "strength": 11, "defense": 5, "magic": 4, "magic_defense": 5, "agility": 4},
    "Seren": {"max_hp": 60, "max_mp": 7, "strength": 7, "defense": 4, "magic": 7, "magic_defense": 6, "agility": 5},
    "Rando": {"max_hp": 70, "max_mp": 5, "strength": 9, "defense": 4, "magic": 5, "magic_defense": 4, "agility": 7,
              "luck": 3},
    "Larvel": {"max_hp": 110, "max_mp": 4, "strength": 10, "defense": 6, "magic": 4, "magic_defense": 5, "agility": 4},
}
KNACK = {"Retri": "Even at everything", "Temur": "Strong arm, plenty of HP", "Seren": "Magic and MP",
         "Rando": "Quick and lucky", "Larvel": "Hard to knock down"}
# And what a class adds on top, the same way. It belongs to the class: it comes with the binding, for every level
# there has been, and goes with it (bindings.py), so nobody loses anything by waiting for the right stone.
CLASS_GROWTH = {
    **dict.fromkeys(("Seer", "Weaver", "Tidecaller"), {"magic": 10, "max_mp": 10, "magic_defense": 5}),
    "Sollers": {"agility": 10, "luck": 5, "accuracy": 5},
    "Saint": {"max_hp": 20, "defense": 5, "magic_defense": 5},
}
ODD = {("Sollers", "accuracy"), ("Saint", "magic_defense")}      # these come on the odd levels, turn about
RETRI_HP_PER_LEVEL = GROWTH["Retri"]["max_hp"] // 10
HP_PER_LEVEL = {name: rates["max_hp"] // 10 for name, rates in GROWTH.items()}


def member(name, base):
    result = {"name": name, **base}
    result.update(hp=base["max_hp"], mp=base["max_mp"], level=1, xp=0, equipment={})
    return result


def restore_party(party, *, clear_ailments=False):
    """Restore each member to full HP and MP, including fallen allies."""
    for person in party:
        if clear_ailments or person["hp"] <= 0:
            person.pop("ailments", None)
        person["hp"] = stat_value(person, "max_hp")
        if "max_mp" in person:
            person["mp"] = stat_value(person, "max_mp")


def _between(rate, old, new, late=0):
    return (rate * new + late) // 10 - (rate * old + late) // 10


def own_gains(name, old, new):
    """What this person's levels from one to the other are worth to them: {stat: how much}."""
    return {stat: _between(rate, old, new) for stat, rate in GROWTH.get(name, GROWTH["Retri"]).items()}


def class_gains(job, old, new):
    """And what the class adds over the same levels."""
    return {stat: _between(rate, old, new, 5 if (job, stat) in ODD else 0) for stat, rate in CLASS_GROWTH.get(job, {}).items()}


def gain(member, gains):
    """Add (or take, below nothing) this much of each stat. HP and MP in hand go with their maximums."""
    for stat, amount in gains.items():
        member[stat] = max(1 if stat in ("max_hp", "strength") else 0, member.get(stat, RETRI[stat] if stat == "strength" else 0) + amount)
    for now, most in (("hp", "max_hp"), ("mp", "max_mp")):
        if gains.get(most) and (now == "mp" or member["hp"] > 0):
            member[now] = max(now == "hp", min(stat_value(member, most), member.get(now, 0) + max(0, gains[most])))


def settle(member, base):
    """Somebody out of an older save, where everybody grew alike and a class only counted from the day it was
    chosen: whatever they would have by now, if it is more. Nobody has anything taken off them."""
    level = member.get("level", 1)
    for gains in (own_gains(member["name"], 1, level), class_gains(current_job(member), 1, level)):
        base = {stat: value + gains.get(stat, 0) for stat, value in base.items()}
    gain(member, {stat: value - member[stat] for stat, value in base.items() if value > member.get(stat, 0)})


def grow(member, old_level, new_level):
    """Apply a member’s individual level gains, and their class's."""
    gain(member, own_gains(member["name"], old_level, new_level))
    gain(member, class_gains(current_job(member), old_level, new_level))
BASE = {"Retri": RETRI, "Temur": TEMUR, "Seren": SEREN, "Rando": RANDO, "Larvel": LARVEL}
