"""Somebody new for the party: at everybody else's level, bound to no stone yet, with their own things."""
from abilities import remember
from equipment import stat_value
from research import KITS, UNBOUND_POOL, initialize_research, kit_for, lessons_for
from stats import grow, member


def head_start(level, lessons=5):
    """Enough RP for the first few lessons of whichever class they take, as if they'd been earning it all along."""
    return max(sum(lesson.rp for lesson in kit_for(job)[:lessons] if lesson.level <= level) for job in KITS)


def enlist(party, name, base, gear):
    """A new member, ready to walk with this party. Nothing is added to it yet."""
    level = max(p.get("level", 1) for p in party)
    person = member(name, base)
    grow(person, 1, level)
    person["level"], person["xp"] = level, 0
    person["equipment"] = dict(gear)
    person["hp"], person["mp"] = stat_value(person, "max_hp"), stat_value(person, "max_mp")
    initialize_research(person)
    for lesson in lessons_for(person):
        if lesson.id in UNBOUND_POOL and lesson.level <= level and lesson.id not in person["researched"]:
            person["researched"].append(lesson.id)
    person["rp"] = max(person["rp"], head_start(level))
    remember(person)
    return person


def own_what_is_worn(party, owned):
    """What somebody came in wearing is the party's from then on, so taking it off doesn't lose it."""
    worn = [item for person in party for item in person.get("equipment", {}).values() if item]
    for item in set(worn):
        owned[item] = max(owned.get(item, 0), worn.count(item))


def welcome(app, name):
    """What the party is told when somebody joins: that they have, and how to have them fight if three do already."""
    fights = any(p["name"] == name and p.get("active", True) for p in app.party)
    return (("", f"{name} joined the party!"),
            *(() if fights else (("", f"Three fight at a time, so {name} walks along and rests for now. "
                                      "Formation, in the menu, changes who fights."),)))
