"""Crescendo loadouts and per-character charge."""
from dataclasses import dataclass

from classes import RIQIZAURKEIS, current_job


MAX_CHARGE = 100
HIT_CHARGE = 16
SUPPORT_CHARGE = 12
# What a full meter is worth, whatever the level: N plain Attacks, or N plain spells. The powers below are
# floors, and still decide it for the first few levels.
ATTACKS_WORTH = {"strike": 3.0, "riposte": 2.2, "sweep": 1.7}
SPELLS_WORTH = {"arcane": 2.8, "magic_sweep": 1.6}
HEAL_SHARE = 20          # and this much of each ally's own maximum HP


@dataclass(frozen=True)
class Crescendo:
    id: str
    name: str
    effect: str
    power: int
    description: str
    action_rank: int = 5
    # Extra behaviour handled by kit_effects.py (empty for the original moves).
    rider: str = ""

    @property
    def target(self):
        if self.effect in ("sweep", "magic_sweep", "field"):
            return "all enemies"
        if self.effect in ("strike", "arcane", "riposte"):
            return "single enemy"
        return "party"


LOADOUTS = {
    "Unbound": (
        Crescendo("rising_edge", "Rising Edge", "strike", 18,
                  "Heavy weapon strike against one enemy."),
        Crescendo("quarry_break", "Quarry Break", "sweep", 7,
                  "Sweep every enemy with a physical strike."),
        Crescendo("second_wind", "Second Wind", "heal", 14,
                  "Restore 14 HP, Magic and a fifth of maximum HP to every standing ally."),
    ),
    # Order is the unlock order: C1 is free on bind, C2-C3 follow the class counter (C3 also needs mastery).
    "Seer": (
        Crescendo("starbreak", "Starbreak", "arcane", 18,
                  "Concentrate starlight into one heavy magical hit."),
        Crescendo("clear_sky", "Clear Sky", "mp", 5,
                  "Restore 5 MP, or a quarter of the maximum, to every standing ally."),
        Crescendo("constellation_sweep", "Constellation Sweep", "magic_sweep", 11,
                  "Scatter starlight across every enemy."),
    ),
    "Tidecaller": (
        Crescendo("flood_tide", "Flood Tide", "heal", 12,
                  "Heal the party 12, Magic and a fifth of maximum HP, then more for 3 turns.", rider="tide_again"),
        Crescendo("riptide", "Vortex Marble", "arcane", 22,
                  "True water damage to one enemy and pull it back one turn slot.", rider="delay"),
        Crescendo("return_tide", "Return Tide", "party", 0,
                  "Rewind every ally to the HP they had before the last enemy round.", rider="rewind"),
    ),
    "Weaver": (
        Crescendo("onyx_sever", "Onyx Sever", "arcane", 19,
                  "Snap a shadow strand for heavy Onyx damage to one enemy."),
        Crescendo("shadow_canopy", "Shadow Canopy", "ward", 50,
                  "Ward the standing party against 50% of incoming damage until their next turns."),
        Crescendo("black_silk_storm", "Black Silk Storm", "magic_sweep", 11,
                  "Sweep every enemy's shadow with Onyx silk."),
    ),
    "Sollers": (
        Crescendo("gilded_strike", "Gilded Strike", "strike", 20,
                  "A heavy physical strike against one enemy."),
        Crescendo("curtain_call", "Curtain Call", "riposte", 10,
                  "Strike one enemy and gain a 45% ward until your next turn."),
        Crescendo("knife_rain", "Knife Rain", "sweep", 8,
                  "Fling blades at every enemy."),
    ),
    RIQIZAURKEIS: (
        Crescendo("lid_crack", "Lid Crack", "arcane", 18,
                  "One heavy hit. x1.5 while the reliquary is open.", rider="relic_x15"),
        Crescendo("mourning_bell", "Mourning Bell", "magic_sweep", 10,
                  "A bell on every enemy. They deal 20% less damage for 2 turns.", rider="weaken_all"),
        Crescendo("nox_sepulta", "Nox Sepulta", "party", 0,
                  "For one round no ally falls below 1 HP. Lethal harm is stored.", rider="nox"),
    ),
    "Saint": (
        Crescendo("dawn_chorus", "Dawn Chorus", "heal", 22,
                  "Restore 22 HP, Magic and a fifth of maximum HP to every standing ally."),
        Crescendo("radiant_verdict", "Radiant Verdict", "arcane", 18,
                  "Deliver a heavy burst of Radiance against one enemy."),
        Crescendo("last_light", "Last Light", "revive", 30,
                  "Revive every fallen ally with 30% of their maximum HP."),
    ),
    "Corsair": (
        Crescendo("boarding_rush", "Boarding Rush", "strike", 18,
                  "Overwhelm one enemy with a phantom crew and push back their turn.", rider="delay"),
        Crescendo("powder_line", "Powder Line", "sweep", 7,
                  "Sweep every enemy with the cutlass."),
        Crescendo("sea_chest", "Sea Chest", "party", 0,
                  "Plunder the deep: Gold Doubloons, Dead Man's Compass, or Kraken's Tentacle.",
                  rider="plunder_deep"),
    ),
    "Ensifer": (
        Crescendo("oath_cut", "Oath Cut", "strike", 18,
                  "A heavy cut. Critical if it opens the fight.", rider="first_crit"),
        Crescendo("bearers_vow", "Bearer's Vow", "ward", 50,
                  "Ward the party and swear: +40% physical damage.", rider="vow"),
        Crescendo("arsenal_sky", "Arsenal Sky", "sweep", 9,
                  "Sweep every foe, then a rain of edges.", rider="blade_rain"),
    ),
    "Warden": (
        Crescendo("sentry_beacon", "Sentry Beacon", "party", 0,
                  "Allies step up in the turn order.", rider="beacon"),
        Crescendo("unbroken_watch", "Unbroken Watch", "ward", 55,
                  "Ward the party. You cover allies and take half damage.", rider="unbroken"),
        Crescendo("last_reckoning", "Last Reckoning", "strike", 16,
                  "A heavy strike plus a share of the blows you took.", rider="reckoning"),
    ),
}


# Crescendo unlocks (3 per class): C1 free on bind, C2/C3 at the class counter
# thresholds; C3 also needs the class mastery move.
UNLOCKS = {
    "Seer": ("Foretell marks landed", (10, 30), "seer_prophecy"),
    "Tidecaller": ("HP restored", (500, 1500), "tidecaller_spring_tide"),
    "Weaver": ("hits through a Black Thread", (10, 30), "weaver_closing_verse"),
    "Sollers": ("gold stolen with Pilfer", (50, 150), "sollers_sleight_of_hand"),
    RIQIZAURKEIS: ("damage released by Retribution", (400, 1200), "reliquary_twin_reliquary"),
    "Saint": ("allies revived or saved", (5, 15), "saint_benediction"),
    "Corsair": ("cutlass hits landed", (10, 30), "corsair_admirals_cut"),
    "Ensifer": ("foes cut down", (5, 15), "ensifer_thousand_edges"),
    "Warden": ("hits taken for an ally", (5, 15), "warden_last_watch"),
}
PROGRESS_KEY = "crescendo_progress"


def choices_for(member):
    return LOADOUTS.get(current_job(member), LOADOUTS["Unbound"])


def progress(member):
    value = member.get(PROGRESS_KEY, 0)
    return value if type(value) is int and value > 0 else 0


def add_progress(member, job, amount):
    """Count toward a class's own counter; other classes' feats are ignored."""
    if amount > 0 and current_job(member) == job and job in UNLOCKS:
        member[PROGRESS_KEY] = progress(member) + int(amount)
        return True
    return False


def _knows(member, lesson_id):
    from research import researched_ids
    return lesson_id in researched_ids(member)


def is_unlocked(member, move):
    choices = choices_for(member)
    if move not in choices:
        return False
    job = current_job(member)
    rule = UNLOCKS.get(job)
    if rule is None:
        return True  # Unbound keeps its full original loadout.
    slot = choices.index(move)
    if slot == 0:
        return True
    _, thresholds, mastery = rule
    if progress(member) < thresholds[slot - 1]:
        return False
    return slot < 2 or _knows(member, mastery)


def unlock_text(member, move):
    """Short requirement line for the menu; empty when unlocked."""
    if is_unlocked(member, move):
        return ""
    label, thresholds, mastery = UNLOCKS[current_job(member)]
    slot = choices_for(member).index(move)
    need = f"{progress(member)}/{thresholds[slot - 1]} {label}"
    if slot == 2:
        from research import LESSONS
        name = next((x.name for x in LESSONS.get(current_job(member), ()) if x.id == mastery), mastery)
        need += f" + learn {name}"
    return need


def unlocked_choices(member):
    return tuple(move for move in choices_for(member) if is_unlocked(member, move))


def equipped_crescendo(member):
    choices = unlocked_choices(member)
    if not choices:
        return None
    return next((move for move in choices if move.id == member.get("crescendo_choice")), choices[0])


def charge(member):
    return member.get("crescendo_charge", 0)


def add_charge(member, amount):
    if member["hp"] > 0 and amount > 0:
        member["crescendo_charge"] = min(MAX_CHARGE, charge(member) + amount)
