"""Somebody new for the party: at everybody else's level, already on their path, with their own things."""
from abilities import attune, remember
from classes import bind_job
from equipment import stat_value
from research import initialize_research, kit_for
from stats import grow, member


def enlist(party, name, base, job, stone, gear, *, lessons=5):
    """A new member, ready to walk with this party. Nothing is added to it yet."""
    level = max(p.get("level", 1) for p in party)
    person = member(name, base)
    bind_job(person, job, stone)
    attune(person, stone)
    grow(person, 1, level)
    person["level"], person["xp"] = level, 0
    person["equipment"] = dict(gear)
    person["hp"], person["mp"] = stat_value(person, "max_hp"), stat_value(person, "max_mp")
    initialize_research(person)
    for lesson in kit_for(job)[:lessons]:
        if lesson.level <= level and lesson.id not in person["researched"]:
            person["researched"].append(lesson.id)
    person["rp"] = max(person["rp"], 4)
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
