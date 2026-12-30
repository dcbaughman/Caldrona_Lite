"""Per-member Tome progress and the four playable paths' research entries."""
from dataclasses import dataclass

from classes import RIQIZAURKEIS, current_job
from statuses import AILMENTS, PLAYER_AILMENTS

# Rank drives both the turn preview and the actual recovery after the move.
FAST_ACTIONS = {"unbound_quick_cut": 2, "sollers_knife_flick": 2, "ensifer_sheath_step": 1,
                "pruinor_hold_breath": 2, "tidecaller_swell": 2, "reliquary_lid_shut": 2}
# A move that only sets something up costs less time than a blow, or it is never worth the turn. A move not
# named here or above goes by its effect and level (Lesson.action_rank).
MOVE_RANKS = {
    "seer_foretell": 2, "seer_twist_of_fate": 2, "seer_forewarn": 3, "seer_prophecy": 4,
    "tidecaller_rolling_tide": 3, "tidecaller_rinse": 3, "tidecaller_ebb": 3, "tidecaller_sea_mist": 3,
    "weaver_read_the_strand": 2, "weaver_black_thread": 2, "weaver_tether_pact": 2,
    "weaver_weft_snare": 3, "weaver_hush": 3, "weaver_closing_verse": 5,
    "sollers_smokescreen": 2, "sollers_sleight_of_hand": 3,
    "reliquary_twin_reliquary": 2, "reliquary_grave_weight": 3, "reliquary_ashen_hush": 3,
    "saint_vigil_strike": 3, "saint_purify": 3,
    "corsair_cutlass_cut": 3, "corsair_admirals_cut": 5,
    "ensifer_drawing_cut": 3, "ensifer_edge_mirror": 2, "ensifer_bearers_oath": 2,
    "warden_challenge": 2, "warden_intercept": 2, "warden_vigil": 2, "warden_last_watch": 2,
    "warden_sentrys_call": 3, "warden_vadimon": 3,
}

CATEGORIES = ("Combat", "Healing", "Arcane", "Support")
QUARRY_ANALECT = "Quarry Analect"
ECHO_ANALECT = "Echo Analect"
SELVAR_ANALECT = "Selvar Analect"  # bound from every rubbing in Larvel's sidequest
ANALECTS = (QUARRY_ANALECT, ECHO_ANALECT, SELVAR_ANALECT)


@dataclass(frozen=True)
class Lesson:
    id: str
    name: str
    category: str
    level: int
    rp: int
    mp: int
    effect: str
    power: int
    source: str = ""
    command: str = ""
    motion: str = ""

    @property
    def menu(self):
        return self.command or ("Magic" if self.category in ("Healing", "Arcane") or self.effect == "ward" else "Abilities")

    @property
    def actor_motion(self):
        if self.motion:
            return self.motion
        return "magic" if self.menu == "Magic" or self.effect == "arcane" else ""

    @property
    def action_rank(self):
        if self.id in FAST_ACTIONS:
            return FAST_ACTIONS[self.id]
        if self.id in MOVE_RANKS:
            return MOVE_RANKS[self.id]
        if self.effect == "steal":
            return 3
        if self.effect in ("ward", "mark"):
            return 2
        if self.effect in ("heal", "restore"):
            return 3
        return 6 if self.level >= 12 else 4

    @property
    def target(self):
        if self.effect == "kit":
            return KIT_TARGETS.get(self.id, "single enemy")
        if self.effect in ("heal", "ward", "restore"):
            return "single ally"
        if self.effect == "link":
            return "two enemies"
        if self.effect == "reliquary":
            return "party"
        return "single enemy"

    @property
    def description(self):
        if self.id in KIT_TEXT:
            return KIT_TEXT[self.id]
        description = {
            "physical": f"A physical hit with +{self.power} power. Strength raises damage, and armor reduces it.",
            "arcane": f"Deal twice Magic + {self.power}, ignoring armor.",
            "heal": (f"Restore {self.power} HP + Magic + {HEAL_SHARE[self.id]}% of max to one ally."
                     if self.id in HEAL_SHARE else f"Restore {self.power} HP plus Magic to one ally."),
            "restore": f"Restore up to {self.power} MP to one ally.",
            "ward": f"Reduce one ally's damage by {self.power}% for the next enemy round.",
            "mark": f"Add {self.power} damage to the next hit against this enemy.",
            "steal": "Roll all three of this enemy's steal slots.",
            "link": f"Link two foes. The next spell on either echoes {self.power}% of its damage to the other.",
            "reliquary": "Store half the party's harm for 3 phases, then release it. Lost if you fall first.",
        }[self.effect]
        if self.id in PLAYER_AILMENTS:
            status, chance = PLAYER_AILMENTS[self.id]
            info = AILMENTS[status]
            description += (f" {int(chance*100)}%: {info.label} until cured." if info.duration==-1 else f" {int(chance*100)}%: {info.label} ({info.duration} target turns).")
        if self.id == "saint_mend":
            description += " Also cures Poison."
        elif self.id == "saint_litany":
            description += " Also cleanses all ailments."
        return description


def _lessons(prefix, rows):
    return tuple(Lesson(f"{prefix}_{key}", name, category, level, rp, mp, effect, power, *source)
                 for key, name, category, level, rp, mp, effect, power, *source in rows)


LESSONS = {
    "Unbound": _lessons("unbound", (
        ("quick_cut", "Quick Cut", "Combat", 1, 0, 1, "physical", 3, "", "", "weapon"),
        ("hard_edge", "Hard Edge", "Combat", 3, 2, 2, "physical", 7, QUARRY_ANALECT, "", "weapon"),
        ("low_sweep", "Low Sweep", "Combat", 5, 3, 2, "physical", 10, "", "", "weapon"),
        ("counter_cut", "Counter Cut", "Combat", 8, 4, 3, "physical", 14, "", "", "weapon"),
        ("last_stand", "Last Stand", "Combat", 14, 6, 5, "physical", 23, "", "", "weapon"),
        ("first_aid", "First Aid", "Healing", 2, 2, 2, "heal", 12),
        ("field_dress", "Field Dressing", "Healing", 6, 3, 3, "heal", 22),
        ("steady_breath", "Steady Breath", "Healing", 9, 4, 3, "restore", 5),
        ("spark", "Spark", "Arcane", 4, 2, 2, "arcane", 3, ECHO_ANALECT),
        ("flint_burst", "Flint Burst", "Arcane", 1, 0, 2, "arcane", 9),
        ("quarry_echo", "Quarry Echo", "Arcane", 5, 3, 4, "arcane", 13,
         "Witness Quarry Tremor"),
        ("ember_arc", "Ember Arc", "Arcane", 15, 6, 6, "arcane", 20),
        ("cover", "Cover", "Support", 2, 2, 2, "ward", 35),
        ("read_stance", "Read Stance", "Support", 4, 2, 1, "mark", 12),
        ("hold_line", "Hold the Line", "Support", 12, 5, 3, "ward", 70),
        ("sleepers_ward", "Sleeper's Ward", "Support", 6, 3, 3, "ward", 55, SELVAR_ANALECT),
    )),
    "Seer": _lessons("seer", (
        ("glimpse", "Glimpse", "Support", 1, 1, 1, "mark", 4, "", "Abilities"),
        ("farseal", "Farseal", "Support", 2, 2, 2, "ward", 30, "", "Abilities"),
        ("mind_flare", "Mind Flare", "Combat", 4, 2, 2, "arcane", 6, "", "Abilities"),
        ("echo_glass", "Echo Glass", "Combat", 6, 3, 3, "arcane", 10, ECHO_ANALECT, "Abilities"),
        ("premonition", "Premonition", "Support", 8, 3, 3, "ward", 50, "", "Abilities"),
        ("star_thread", "Star Thread", "Combat", 10, 4, 4, "arcane", 16, "", "Abilities"),
        ("destiny_mark", "Destiny Mark", "Support", 12, 4, 3, "mark", 15, "", "Abilities"),
        ("moon_pulse", "Moon Pulse", "Combat", 15, 5, 5, "arcane", 24, "", "Abilities"),
        ("veil_sight", "Veil Sight", "Support", 18, 6, 4, "ward", 70, "", "Abilities"),
        ("final_omen", "Final Omen", "Combat", 20, 7, 7, "arcane", 36, "", "Abilities"),
        ("gale", "Gale", "Arcane", 5, 3, 3, "arcane", 4, "", "Magic"),
        ("mist_ray", "Mist Ray", "Arcane", 4, 2, 3, "arcane", 8, "", "Magic"),
        ("lunar_drop", "Lunar Drop", "Arcane", 6, 3, 3, "arcane", 13, "", "Magic"),
        ("star_pulse", "Star Pulse", "Arcane", 9, 4, 5, "arcane", 19, "", "Magic"),
        ("dream_tide", "Dream Tide", "Arcane", 12, 5, 6, "arcane", 27, "", "Magic"),
        ("astral_flood", "Astral Flood", "Arcane", 16, 6, 8, "arcane", 38, "", "Magic"),
        # 7-move kit additions (movesets.md). Ids match the drawn manifest art.
        ("foretell", "Foretell", "Support", 2, 1, 2, "kit", 0, "", "Abilities"),
        ("starfall_omen", "Starfall Omen", "Arcane", 5, 2, 5, "kit", 4, "", "Magic"),
        ("forewarn", "Forewarn", "Support", 7, 3, 3, "kit", 30, "", "Abilities"),
        ("twist_of_fate", "Twist of Fate", "Support", 9, 4, 3, "kit", 0, "", "Abilities"),
        ("prophecy", "Prophecy", "Support", 12, 5, 6, "kit", 0, "", "Abilities"),
    )),
    "Sollers": _lessons("sollers", (
        ("knife_flick", "Knife Flick", "Combat", 1, 1, 0, "physical", 2, "", "Abilities", "throw"),
        ("pilfer", "Steal", "Support", 2, 2, 1, "steal", 0, "", "Abilities"),
        ("backstab", "Backstab", "Combat", 4, 3, 3, "physical", 11, "", "Abilities", "weapon"),
        ("feint", "Feint", "Support", 6, 3, 2, "mark", 7, "", "Abilities"),
        ("shadowstep", "Shadowstep", "Support", 8, 3, 3, "ward", 50, "", "Abilities"),
        ("venom_edge", "Venom Edge", "Combat", 8, 4, 3, "physical", 19, "", "Abilities", "weapon"),
        ("smokescreen", "Smoke Veil", "Support", 6, 3, 2, "kit", 0, "", "Magic"),
        ("cutpurse_mark", "Sollers' Mark", "Support", 15, 6, 3, "mark", 20, "", "Abilities"),
        ("stitch_up", "Stitch Up", "Healing", 2, 2, 2, "heal", 11, "", "Magic"),
        ("smoke_spark", "Smoke Spark", "Arcane", 3, 2, 2, "arcane", 5, ECHO_ANALECT, "Magic"),
        ("fox_fire", "Fox Fire", "Arcane", 8, 3, 3, "arcane", 4, "", "Magic"),
        ("sleight_of_hand", "Sleight of Hand", "Support", 10, 4, 4, "kit", 5, "", "Abilities"),
    )),
    "Saint": _lessons("saint", (
        ("vigil_strike", "Vigil Strike", "Combat", 1, 1, 1, "physical", 4, "", "Abilities", "weapon"),
        ("smite", "Smite", "Combat", 3, 2, 3, "physical", 11, "", "Abilities", "weapon"),
        ("mend", "Mend", "Healing", 1, 1, 3, "heal", 18, "", "Magic"),
        ("restoration", "Restoration", "Healing", 8, 4, 5, "heal", 39, "", "Magic"),
        ("litany", "Litany", "Healing", 11, 5, 4, "restore", 8, "", "Magic"),
        ("votive_flame", "Votive Flame", "Arcane", 5, 3, 3, "arcane", 4, "", "Magic"),
        ("sanctuary", "Sanctuary", "Support", 5, 3, 3, "ward", 65, "", "Magic"),
        ("purify", "Purify", "Healing", 7, 3, 4, "kit", 0, "", "Magic"),
        ("benediction", "Benediction", "Healing", 10, 4, 7, "kit", 14, "", "Magic"),
    )),
    "Weaver": _lessons("weaver", (
        ("silkbolt", "Silkbolt", "Arcane", 1, 1, 2, "arcane", 4),
        ("black_thread", "Black Thread", "Arcane", 8, 3, 4, "link", 40, "", "Magic"),
        ("read_the_strand", "Read the Strand", "Support", 7, 3, 1, "kit", 50, "", "Abilities"),
        ("onyx_lash", "Onyx Lash", "Arcane", 9, 4, 3, "kit", 4, "", "Magic"),
        ("weft_snare", "Weft Snare", "Arcane", 11, 4, 3, "kit", 80, "", "Magic"),
        ("hush", "Hush", "Support", 12, 5, 2, "kit", 80, "", "Abilities"),
        ("tether_pact", "Tether Pact", "Support", 14, 5, 3, "kit", 30, "", "Magic"),
        ("closing_verse", "Closing Verse", "Arcane", 17, 6, 7, "kit", 4, "", "Magic"),
        ("winter_weft", "Winter Weft", "Arcane", 8, 3, 3, "arcane", 4, "", "Magic"),
    )),
    RIQIZAURKEIS: _lessons("reliquary", (
        ("retribution", "Retribution", "Arcane", 10, 4, 6, "reliquary", 50, "", "Magic"),
        ("mourners_veil", "Mourner's Veil", "Support", 7, 3, 2, "ward", 50, "", "Magic"),
        ("lid_shut", "Lid Shut", "Support", 8, 3, 0, "kit", 60, "", "Abilities"),
        ("hollow_tithe", "Hollow Tithe", "Arcane", 11, 4, 3, "kit", 4, "", "Magic"),
        ("grave_weight", "Grave Weight", "Support", 13, 5, 3, "kit", 30, "", "Magic"),
        ("ashen_hush", "Ashen Hush", "Support", 15, 6, 4, "kit", 25, "", "Magic"),
        ("twin_reliquary", "Twin Reliquary", "Support", 17, 6, 3, "kit", 75, "", "Magic"),
        ("open_grave", "Open Grave", "Arcane", 8, 3, 3, "arcane", 4, "", "Magic"),
    )),
    "Tidecaller": _lessons("tidecaller", (
        ("tide_dart", "Tide Dart", "Arcane", 1, 1, 2, "arcane", 4),
        ("rolling_tide", "Rolling Tide", "Healing", 2, 1, 4, "kit", 8, "", "Magic"),
        ("undertow", "Undertow", "Arcane", 3, 2, 2, "kit", 4, "", "Abilities"),
        ("rinse", "Rinse", "Healing", 4, 2, 2, "kit", 6, "", "Magic"),
        ("swell", "Swell", "Support", 5, 2, 0, "kit", 50, "", "Abilities"),
        ("ebb", "Ebb", "Healing", 6, 3, 2, "kit", 40, "", "Magic"),
        ("sea_mist", "Sea Mist", "Support", 9, 4, 4, "kit", 20, "", "Magic"),
        ("spring_tide", "Spring Tide", "Healing", 12, 5, 8, "kit", 8, "", "Magic"),
        ("hoarfrost", "Hoarfrost", "Arcane", 5, 3, 3, "arcane", 4, "", "Magic"),
    )),
    # Corsair has no handler in kit_effects. These use the existing physical,
    # mark, arcane and ward effects so the class can fight on Ondastela.
    "Corsair": _lessons("corsair", (
        ("cutlass_cut", "Cutlass Cut", "Combat", 1, 1, 0, "physical", 4, "", "Abilities", "weapon"),
        ("bearing", "Bearing", "Support", 3, 2, 1, "mark", 8, "", "Abilities"),
        ("salt_spark", "Salt Spark", "Arcane", 4, 2, 2, "arcane", 6, "", "Magic"),
        ("boarding_lunge", "Boarding Lunge", "Combat", 6, 3, 2, "physical", 10, "", "Abilities", "weapon"),
        ("sea_brace", "Sea Brace", "Support", 8, 3, 2, "ward", 55, "", "Abilities"),
        ("rake", "Rake", "Combat", 10, 4, 3, "physical", 14, "", "Abilities", "weapon"),
        ("admirals_cut", "Admiral's Cut", "Combat", 12, 5, 5, "physical", 18, "", "Abilities", "weapon"),
        ("powder_flash", "Powder Flash", "Arcane", 5, 3, 3, "arcane", 4, "", "Magic"),
    )),
    # Ids match the handlers already in kit_effects.py.
    "Ensifer": _lessons("ensifer", (
        ("drawing_cut", "Drawing Cut", "Combat", 1, 1, 0, "kit", 0, "", "Abilities", "weapon"),
        ("sheath_step", "Sheath Step", "Support", 2, 1, 0, "kit", 0, "", "Abilities"),
        ("edge_mirror", "Edge Mirror", "Support", 4, 2, 2, "kit", 0, "", "Abilities"),
        ("sword_wheel", "Sword Wheel", "Combat", 6, 3, 3, "kit", 0, "", "Abilities", "weapon"),
        ("bearers_oath", "Bearer's Oath", "Support", 8, 3, 3, "kit", 20, "", "Abilities"),
        ("arsenal_fall", "Arsenal Fall", "Combat", 11, 4, 5, "kit", 0, "", "Abilities", "weapon"),
        ("thousand_edges", "Thousand Edges", "Combat", 14, 5, 7, "kit", 0, "", "Abilities", "weapon"),
        ("crosswind", "Crosswind", "Arcane", 5, 3, 3, "arcane", 4, "", "Magic"),
    )),
    "Warden": _lessons("warden", (
        ("challenge", "Challenge", "Support", 1, 1, 0, "kit", 0, "", "Abilities"),
        ("intercept", "Intercept", "Support", 2, 1, 1, "kit", 0, "", "Abilities"),
        ("vigil", "Vigil", "Support", 4, 2, 2, "kit", 0, "", "Abilities"),
        ("reprisal", "Reprisal", "Combat", 6, 3, 2, "kit", 0, "", "Abilities", "weapon"),
        ("sentrys_call", "Sentry's Call", "Support", 8, 3, 3, "kit", 0, "", "Abilities"),
        ("vadimon", "Vadimon", "Support", 10, 4, 3, "kit", 30, "", "Abilities"),
        ("last_watch", "Last Watch", "Support", 12, 5, 4, "kit", 0, "", "Abilities"),
        ("bedrock", "Bedrock", "Arcane", 5, 3, 3, "arcane", 4, "", "Magic"),
    )),
}

# The 7 learnable moves per class, in learn order (movesets.md, fixed character levels).
# Other entries stay in LESSONS for old saves, enemy skill art, and FX lookups.
KITS = {
    "Seer": ("foretell", "mind_flare", "starfall_omen", "lunar_drop", "forewarn", "twist_of_fate", "prophecy"),
    "Tidecaller": ("rolling_tide", "undertow", "rinse", "swell", "ebb", "sea_mist", "spring_tide"),
    "Weaver": ("read_the_strand", "black_thread", "onyx_lash", "weft_snare", "hush", "tether_pact", "closing_verse"),
    "Sollers": ("knife_flick", "pilfer", "smoke_spark", "backstab", "smokescreen", "venom_edge", "sleight_of_hand"),
    RIQIZAURKEIS: ("mourners_veil", "lid_shut", "retribution", "hollow_tithe", "grave_weight", "ashen_hush", "twin_reliquary"),
    "Saint": ("mend", "vigil_strike", "smite", "sanctuary", "purify", "restoration", "benediction"),
    "Corsair": ("cutlass_cut", "bearing", "salt_spark", "boarding_lunge", "sea_brace", "rake", "admirals_cut"),
    "Ensifer": ("drawing_cut", "sheath_step", "edge_mirror", "sword_wheel", "bearers_oath",
                "arsenal_fall", "thousand_edges"),
    "Warden": ("challenge", "intercept", "vigil", "reprisal", "sentrys_call", "vadimon", "last_watch"),
}
MASTERY = {job: kit[-1] for job, kit in KITS.items()}
# One spell of the world's own elements for every path, beside its seven. Each stone teaches one of fire, which is
# what most of the dark places fear. Not part of the kit: nothing is mastered by it, and nobody starts with it.
ELEMENTAL = {
    "Seer": "gale", "Tidecaller": "hoarfrost", "Corsair": "powder_flash",             # wind, ice, fire
    "Weaver": "winter_weft", "Sollers": "fox_fire", RIQIZAURKEIS: "open_grave",       # ice, fire, earth
    "Saint": "votive_flame", "Ensifer": "crosswind", "Warden": "bedrock",             # fire, wind, earth
}
# What only these two can do, whatever path they are on (brothers.py). They know it from the start.
SIGNATURES = {
    "Rando": Lesson("rando_put_a_word_in", "Put a Word In", "Support", 1, 0, 4, "kit", 30, "", "Abilities"),
    "Larvel": Lesson("larvel_shore_up", "Shore Up", "Support", 1, 0, 5, "kit", 50, "", "Abilities"),
}
KEEP_LEGACY_LEARNED = True

# Status cures (movesets.md "Status cures"). Bleed and Curse are listed for when they
# exist; they are filtered against statuses.AILMENTS at use time.
RINSE_CURES = ("poison", "slow", "webbed", "bogged", "sinking", "bleed", "frozen")
PURIFY_CURES = ("silence", "darkness", "curse", "frozen")

KIT_TARGETS = {
    "rando_put_a_word_in": "single ally", "larvel_shore_up": "party",
    "seer_foretell": "single enemy", "seer_starfall_omen": "single enemy", "seer_forewarn": "single ally",
    "seer_twist_of_fate": "single enemy", "seer_prophecy": "single enemy",
    "sollers_smokescreen": "party", "sollers_sleight_of_hand": "single enemy",
    "saint_purify": "party", "saint_benediction": "party",
    "weaver_read_the_strand": "single enemy", "weaver_onyx_lash": "single enemy",
    "weaver_weft_snare": "single enemy", "weaver_hush": "single enemy",
    "weaver_tether_pact": "party", "weaver_closing_verse": "all enemies",
    "reliquary_lid_shut": "party", "reliquary_hollow_tithe": "single enemy",
    "reliquary_grave_weight": "single enemy", "reliquary_ashen_hush": "all enemies",
    "reliquary_twin_reliquary": "party",
    "tidecaller_rolling_tide": "party", "tidecaller_undertow": "single enemy",
    "tidecaller_rinse": "single ally", "tidecaller_swell": "party", "tidecaller_ebb": "single ally",
    "tidecaller_sea_mist": "party", "tidecaller_spring_tide": "party",
    "ensifer_drawing_cut": "single enemy", "ensifer_sheath_step": "single ally",
    "ensifer_edge_mirror": "single ally", "ensifer_sword_wheel": "single enemy",
    "ensifer_bearers_oath": "single ally", "ensifer_arsenal_fall": "single enemy",
    "ensifer_thousand_edges": "all enemies",
    "warden_challenge": "single enemy", "warden_intercept": "single ally",
    "warden_vigil": "single ally", "warden_reprisal": "single enemy",
    "warden_sentrys_call": "party", "warden_vadimon": "party", "warden_last_watch": "single ally",
}

# Menu text for kit moves and reused moves whose behaviour changed (from movesets.md).
KIT_TEXT = {
    "rando_put_a_word_in": "Another ally acts next, and hits 30% harder.",
    "larvel_shore_up": "Halve the next hit each ally takes.",
    "unbound_quick_cut": "Hits flying and agile foes harder.",
    "unbound_hard_edge": "Heavy strike against armored foes.",
    "unbound_flint_burst": "Fire spell. 50% chance of Darkness.",
    "unbound_cover": "Reduce damage by 35% until the ally's next turn.",
    "unbound_low_sweep": "Strike and delay one regular foe.",
    "seer_gale": "1.4x wind.",
    "tidecaller_hoarfrost": "1.4x ice.",
    "weaver_winter_weft": "1.4x ice.",
    "corsair_powder_flash": "1.5x fire, from the higher of Strength or Magic.",
    "sollers_fox_fire": "1.5x fire, from the higher of Strength or Magic.",
    "reliquary_open_grave": "1.5x earth, from the higher of Strength or Magic.",
    "saint_votive_flame": "1.5x fire, from the higher of Strength or Magic.",
    "ensifer_crosswind": "1.5x wind, from the higher of Strength or Magic.",
    "warden_bedrock": "1.5x earth, from the higher of Strength or Magic.",
    "seer_foretell": "Mark a foe: shows weakness, +20% damage 3 turns.",
    "seer_starfall_omen": "2.0x magic damage to one foe, ignoring armor.",
    "seer_lunar_drop": "1.4x magic damage. +35% on a Foretold foe.",
    "seer_forewarn": "Ally: +30% evasion 2 turns, next turn sooner.",
    "seer_twist_of_fate": "Push one foe back one slot in the turn order.",
    "seer_prophecy": "Foresee and cancel this foe's next action.",
    "tidecaller_rolling_tide": "Heal party 8 + Magic now and next turn.",
    "tidecaller_undertow": "1.2x magic water hit. Delays the foe a slot.",
    "tidecaller_rinse": "Cure body ailments on one ally, heal 6 + Magic.",
    "tidecaller_swell": "Gather water: next wave move +50% (to x2).",
    "tidecaller_ebb": "Restore 80% of an ally's last damage taken.",
    "tidecaller_sea_mist": "Party +20% evasion 2 turns; foes -10% accuracy.",
    "tidecaller_spring_tide": "Party regen 8 + Magic 3 turns, plus a 40% Ebb.",
    "weaver_read_the_strand": "Mark a foe: your next spell on it +50%.",
    "weaver_onyx_lash": "1.6x magic damage, +25% on a linked foe.",
    "weaver_weft_snare": "80%: Webbed, delayed, 20% softer. Both foes if linked.",
    "weaver_hush": "80% Silence; certain on a linked foe.",
    "weaver_tether_pact": "Link both allies 3 turns: share 30% of damage.",
    "weaver_closing_verse": "Detonate the thread: 2.0x magic to both foes. No thread: 2.4x to one.",
    "sollers_knife_flick": "0.8x attack thrown hit. Next turn comes sooner.",
    "sollers_pilfer": "Roll the steal slots; may pocket 5 gold.",
    "sollers_backstab": "1.6x attack. A 1.5x crit on a delayed or marked foe.",
    "sollers_venom_edge": "1.5x attack. 85% chance to Poison until cured.",
    "sollers_smoke_spark": "1.0x, from the higher of Strength or Magic. 75%: Darkness.",
    "saint_smite": "1.5x attack with the weapon's element. Heavy.",
    "saint_vigil_strike": "An Attack. The most hurt ally recovers a third of it.",
    "weaver_black_thread": "Link two foes for 3 turns. The next spell on one echoes 40% to the other.",
    "sollers_smokescreen": "Drop out of enemy targeting until next turn.",
    "sollers_sleight_of_hand": "Foe's next attack hits another foe. +5 gold.",
    "reliquary_mourners_veil": "One ally takes half damage until their next turn.",
    "reliquary_lid_shut": "Guard 60%; 25% of damage taken becomes MP.",
    "reliquary_retribution": "Store half the party's harm for 3 phases, then release it. Lost if you fall first.",
    "reliquary_hollow_tithe": "1.0x, from the higher of Strength or Magic. Heal half of it.",
    "reliquary_grave_weight": "One foe deals 30% less damage for 3 turns.",
    "reliquary_ashen_hush": "All foes deal 25% less damage for 2 turns.",
    "reliquary_twin_reliquary": "Once a battle: next Retribution stores 75% and skips the cooldown.",
    "saint_purify": "Party: cure Silence, Darkness and Frozen.",
    "saint_benediction": "Heal party 14 + Magic + 8% of max HP, then regen for 3 turns.",
    "corsair_cutlass_cut": "An Attack that counts as a quick strike.",
    "corsair_bearing": "Mark a foe: the next hit lands half an Attack harder.",
    "corsair_salt_spark": "1.2x water, from the higher of Strength or Magic.",
    "corsair_boarding_lunge": "1.5x attack. Heavy: cracks armored foes.",
    "corsair_sea_brace": "One ally takes 55% less damage until their next turn.",
    "corsair_rake": "1.9x attack.",
    "corsair_admirals_cut": "2.9x attack. Heavy: cracks armored foes.",
    "ensifer_drawing_cut": "A cut. Crits if sheathed, else often on the first swing.",
    "ensifer_sheath_step": "Sheathe and step in. Your next Drawing Cut crits.",
    "ensifer_edge_mirror": "The next physical blow is turned aside.",
    "ensifer_sword_wheel": "Four cuts at 0.5x attack.",
    "ensifer_bearers_oath": "3 turns: +20% physical damage, +15% crit, no miss.",
    "ensifer_arsenal_fall": "One heavy blow and three light ones, ignoring armor.",
    "ensifer_thousand_edges": "Ten light cuts, then a heavy finisher.",
    "warden_challenge": "Taunt one foe for 3 turns.",
    "warden_intercept": "Take the next hit for an ally. On yourself, brace.",
    "warden_vigil": "Until your next turn: take allies' hits, 25% softer. Counter once.",
    "warden_reprisal": "1.4x attack, then delay that foe.",
    "warden_sentrys_call": "Standing allies act sooner.",
    "warden_vadimon": "Spend 15% HP. Party takes 30% less for 2 turns.",
    "warden_last_watch": "Until your next turn, blows meant for allies hit you.",
}

# Old learned ids that map to a kit move when a save is loaded.
# "N x attack" moves (movesets.md): N times a normal Attack on Caleb's combat_math curve
# (power 0), so they keep their ratio to Attack at every level. Without this their flat
# power was worth 2.6x at level 1 and about 1.05x by level 30.
ATTACK_MULTIPLIERS = {"sollers_knife_flick": .8, "sollers_backstab": 1.6,
                      "sollers_venom_edge": 1.5, "saint_smite": 1.5, "saint_vigil_strike": 1.0,
                      "corsair_cutlass_cut": 1.0, "corsair_boarding_lunge": 1.5, "corsair_rake": 1.9,
                      "corsair_admirals_cut": 2.9}
# The same for spells: N times (twice Magic + 4, and the curve in combat_math.magic_damage).
SPELL_MULTIPLIERS = {"seer_lunar_drop": 1.4, "corsair_salt_spark": 1.2, "sollers_smoke_spark": 1.0,
                     "seer_gale": 1.4, "tidecaller_hoarfrost": 1.4, "weaver_winter_weft": 1.4,
                     "corsair_powder_flash": 1.5, "sollers_fox_fire": 1.5, "reliquary_open_grave": 1.5,
                     "saint_votive_flame": 1.5, "ensifer_crosswind": 1.5, "warden_bedrock": 1.5}
# Classes that live by a weapon strike with their arm behind the spell, or it is worth nothing by level 12.
EITHER_ARM = frozenset(("corsair_salt_spark", "sollers_smoke_spark", "reliquary_hollow_tithe",
                        "corsair_powder_flash", "sollers_fox_fire", "reliquary_open_grave",
                        "saint_votive_flame", "ensifer_crosswind", "warden_bedrock"))
# A share of the ally's own maximum on top of the flat amount, so a Mend is still a Mend at level 25.
HEAL_SHARE = {"saint_mend": 8, "saint_restoration": 15, "saint_benediction": 8}
KIT_MIGRATION = {"seer_glimpse": "seer_foretell", "seer_premonition": "seer_forewarn"}
# Pure renames: same move, new id. Saves are rewritten on load (see rename_researched).
RENAMED_LESSONS = {"reliquary_return_the_wound": "reliquary_retribution"}


def rename_researched(member):
    """Rewrite renamed lesson ids in a loaded member, keeping order and dropping duplicates."""
    out = []
    for lesson_id in member.get("researched", ()):
        lesson_id = RENAMED_LESSONS.get(lesson_id, lesson_id)
        if lesson_id not in out:
            out.append(lesson_id)
    if "researched" in member:
        member["researched"] = out
    return member

_LEARNABLE = {job: frozenset(kit) for job, kit in KITS.items()}

# Preserve researched progress when loading a journey made before the pool revision.
LEGACY_SEER_IDS = dict(zip(
    ("threadcut", "split_omen", "fate_edge", "second_wind", "mindspring", "silver_spark",
     "echo_lance", "starfall_omen", "nightglass", "astral_ray", "dark_meridian",
     "foretell", "forewarn", "shale_reading", "fate_screen"),
    ("mind_flare", "echo_glass", "star_thread", "farseal", "premonition", "gale",
     "mist_ray", "lunar_drop", "star_pulse", "dream_tide", "astral_flood",
     "glimpse", "premonition", "destiny_mark", "veil_sight")))

def researched_ids(member):
    known = set(member.get("researched", ()))
    if member.get("name") in SIGNATURES:
        known.add(SIGNATURES[member["name"]].id)
    if current_job(member) == "Seer":
        known.update("seer_" + new for old, new in LEGACY_SEER_IDS.items() if "seer_" + old in known)
    known.update(new for old, new in KIT_MIGRATION.items() if old in known)
    known.update(new for old, new in RENAMED_LESSONS.items() if old in known)
    return known


# Seven ordinary Unbound moves, plus discoveries earned through exploration.
# Retired upgrades remain playable on every journey that already learned them.
UNBOUND_CORE = ("quick_cut", "flint_burst", "first_aid", "cover", "low_sweep", "steady_breath", "read_stance")
UNBOUND_POOL = frozenset("unbound_" + key for key in UNBOUND_CORE)


def lessons_for(member):
    own = SIGNATURES.get(member.get("name"))
    return (*((own,) if own else ()), *_path_lessons(member))


def _path_lessons(member):
    job = current_job(member)
    entries = LESSONS.get(job, LESSONS["Unbound"])
    kit = KITS.get(job)
    if kit is None:
        known = researched_ids(member)
        return tuple(move for move in entries if move.id in UNBOUND_POOL or move.source or move.id in known)
    by_key = {lesson.id.split("_", 1)[1]: lesson for lesson in entries}
    pool = tuple(by_key[key] for key in (*kit, ELEMENTAL[job]))
    if not KEEP_LEGACY_LEARNED:
        return pool
    # Caleb's earlier pool rule: a journey keeps moves it already researched, but
    # nothing outside the 7-move kit and the path's elemental spell can be newly learned.
    known = set(member.get("researched", ()))
    if job == "Seer":
        known.update("seer_" + new for old, new in LEGACY_SEER_IDS.items() if "seer_" + old in known)
    kept = tuple(lesson for lesson in entries if lesson.id in known and lesson not in pool
                 and lesson.id not in KIT_MIGRATION)
    return pool + kept


def kit_for(job):
    """The class's 7 learnable moves, ignoring anything an old save kept."""
    entries = {lesson.id.split("_", 1)[1]: lesson for lesson in LESSONS.get(job, ())}
    return tuple(entries[key] for key in KITS.get(job, ()))


def moves_for(job):
    """Everything the class can learn: its 7, and its elemental spell."""
    entries = {lesson.id.split("_", 1)[1]: lesson for lesson in LESSONS.get(job, ())}
    return kit_for(job) + ((entries[ELEMENTAL[job]],) if job in ELEMENTAL else ())


def initialize_research(member):
    member.setdefault("rp", 2)
    member.setdefault("researched", [])
    member.setdefault("observations", [])
    # Never charge RP at the start of a journey or just to try a new path.
    # Also runs on load and level-up, for old saves and early bindings.
    job = current_job(member)
    known = researched_ids(member)
    starters = kit_for(job)[:1] if job else LESSONS["Unbound"]
    for lesson in starters:
        if (job or lesson.rp == 0) and lesson.level <= member.get("level", 1) and lesson.id not in known:
            member["researched"].append(lesson.id)


def record_observation(party, move):
    """Keep witnessed move names so a later class can use the same discoveries."""
    for member in party:
        if member["hp"] > 0 and "researched" in member:
            seen = member.setdefault("observations", [])
            if move not in seen:
                seen.append(move)


def research_status(member, lesson, analects):
    if lesson.id in researched_ids(member):
        return "Learned"
    if member.get("level", 1) < lesson.level:
        return f"Reach Lv {lesson.level}"
    if lesson.source in ANALECTS and not analects.get(lesson.source, 0):
        return f"Find {lesson.source}"
    if lesson.source.startswith("Witness ") and lesson.source[8:] not in member.get("observations", ()):
        return lesson.source
    if member.get("rp", 0) < lesson.rp:
        return "Need more RP"
    return "Ready"


def research_lesson(member, lesson, analects):
    if lesson not in lessons_for(member) or (current_job(member) in KITS and lesson not in moves_for(current_job(member))
                                              and lesson.id not in researched_ids(member)):
        return "That entry belongs to another path."
    status = research_status(member, lesson, analects)
    if status != "Ready":
        return status
    member["rp"] -= lesson.rp
    member["researched"].append(lesson.id)
    return f"Learned {lesson.name}."
