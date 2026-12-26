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
# the three. She joins already bound to the Seer's path (hushwood.recruit).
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
RETRI_HP_PER_LEVEL = 8
HP_PER_LEVEL = {"Temur": 10, "Seren": 6, "Rando": 7, "Larvel": 11}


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


def grow(member, old_level, new_level):
    """Apply a member’s individual level gains."""
    for level in range(old_level + 1, new_level + 1):
        job = current_job(member)
        hp_gain = HP_PER_LEVEL.get(member["name"], RETRI_HP_PER_LEVEL) + (2 if job == "Saint" else 0)
        member["max_hp"] += hp_gain
        if member["hp"] > 0:
            member["hp"] = min(stat_value(member, "max_hp"), member["hp"] + hp_gain)
        member["strength"] = member.get("strength", 8) + 1
        if level % 2 == 0:
            for stat in ("defense", "magic", "magic_defense", "agility"):
                member[stat] = member.get(stat, 0) + 1
            member["max_mp"] = member.get("max_mp", 0) + 1
            member["mp"] = min(stat_value(member, "max_mp"), member.get("mp", 0) + 1)
        if job in ("Seer", "Weaver", "Tidecaller"):
            member["magic"] = member.get("magic", 0) + 1
            member["max_mp"] = member.get("max_mp", 0) + 1
            member["mp"] = min(stat_value(member, "max_mp"), member.get("mp", 0) + 1)
            if level % 2 == 0:
                member["magic_defense"] = member.get("magic_defense", 0) + 1
        elif job == "Sollers":
            member["agility"] = member.get("agility", 0) + 1
            if level % 2 == 0:            # luck, not Strength: twice the turns and twice the arm was too much
                member["luck"] = member.get("luck", 0) + 1
            else:
                member["accuracy"] = member.get("accuracy", 0) + 1
        elif job == "Saint":
            stat = "defense" if level % 2 == 0 else "magic_defense"
            member[stat] = member.get(stat, 0) + 1
