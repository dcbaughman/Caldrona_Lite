"""Binding to a stone, and having it undone.

A stone offers its three classes to a journeyman, and holds whoever takes one (astral_scene.py). What a class
adds each level counts from level one whenever it is taken, so waiting for the right stone costs nothing.

A binding doesn't wear off. One man can undo it, Emeric of the red house in Windehus, for a price that grows
with whoever is asking (undo, price). They come away unbound: the class's stats and its gear go, what they
learned stays with them, asleep until they take that class again, and it is back to a stone to choose.
"""
from abilities import remember
from classes import BLUE_STONE, bind_job, current_job
from equipment import SLOTS, can_wear, item_for, stat_value, worn_id
from research import initialize_research
from stats import class_gains, gain

GOLD_A_LEVEL = 100


def bind(member, job, stone=None):
    """Take this class, if they are free to and the stone has it. True if they did."""
    if not bind_job(member, job, stone):
        return False
    gain(member, class_gains(job, 1, member.get("level", 1)))
    initialize_research(member)
    remember(member)
    return True


def price(member):
    return GOLD_A_LEVEL * member.get("level", 1)


def undo(member):
    """Unbound again. Gives back the names of whatever they can no longer wear, which goes in the pack."""
    job = current_job(member)
    if job is None:
        return []
    gain(member, {stat: -amount for stat, amount in class_gains(job, 1, member.get("level", 1)).items()})
    member.pop("job", None)
    member.pop("crescendo_choice", None)
    member["attuned_stone"] = BLUE_STONE
    put_away = []
    for slot in SLOTS:
        item = item_for(worn_id(member, slot))
        if item is not None and not can_wear(member, item):
            member["equipment"].pop(slot)
            put_away.append(item.name)
    for now, most in (("hp", "max_hp"), ("mp", "max_mp")):
        member[now] = min(member[now], stat_value(member, most))
    remember(member)
    return put_away
