"""The eight elements, which move carries which, and the small icons that show it.

This is the one place to change an element. Battle reads MOVE_ELEMENTS to deal the damage and every menu reads
the same table to draw the icon, so the two can't disagree. The rule on screen:

* a coloured element icon means the move deals damage of that element
* a weapon move takes its element from the weapon in hand (crossed marks: a plain weapon, no element)
* the sword is a physical attack and the wand a magical one; a move that does no damage has neither
* a move that does no damage shows the ailment it lays, or what it is for

What a foe is weak to or shrugs off is on the foe itself (battle.py, ``elements``), and follows its nature:

* spiders and silk fear Fire and Light, and Dark slides off them
* ember beasts fear Water, and Fire only feeds them
* whatever flies fears Wind, and Earth can't reach it
* stone and shell fear Water, and Earth does little
* what the red stone has touched (toads, Sumpmaw, Vetch) fears the Ancient
* 150 is the usual weakness, 125 a boss's, and 200 gets through armor, which already gives a spell 150
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import tkinter as tk

from equipment import item_for, worn_id
from statuses import AILMENTS, PLAYER_AILMENTS

ICON_ROOT = Path(__file__).resolve().parent / "assets" / "icons"

ELEMENTS = {"fire": "Fire", "water": "Water", "ice": "Ice", "earth": "Earth",
            "wind": "Wind", "light": "Light", "dark": "Dark", "ancient": "Ancient"}
COLORS = {"fire": "#ffa05a", "water": "#7cc0ff", "ice": "#b9eefc", "earth": "#dcae72",
          "wind": "#86e8bd", "light": "#fffbe6", "dark": "#c39af2", "ancient": "#ffd84a"}
# Older words still written on gear, and the element each one belongs to.
OLD_WORDS = {"holy": "light", "nox": "dark", "onyx": "dark", "starlight": "ancient", "topaz": "ancient"}

# Magical attacks. Stars and conjured blades are Ancient, the moon and the Saint's radiance are Light,
# and onyx, grave and shadow are Dark.
MOVE_ELEMENTS = {
    "unbound_flint_burst": "fire", "unbound_ember_arc": "fire", "unbound_quarry_echo": "earth",
    "unbound_spark": "light",
    "seer_mind_flare": "light", "seer_lunar_drop": "light", "seer_starfall_omen": "ancient",
    "seer_mist_ray": "ice", "seer_gale": "wind", "seer_echo_glass": "light", "seer_moon_pulse": "light",
    "seer_dream_tide": "light", "seer_star_thread": "ancient", "seer_star_pulse": "ancient",
    "seer_final_omen": "ancient", "seer_astral_flood": "ancient",
    "tidecaller_undertow": "water", "tidecaller_tide_dart": "water", "corsair_salt_spark": "water",
    "weaver_silkbolt": "dark", "weaver_onyx_lash": "dark", "weaver_closing_verse": "dark",
    "sollers_smoke_spark": "dark", "sollers_fox_fire": "fire",
    "reliquary_hollow_tithe": "dark", "reliquary_retribution": "dark",
    "saint_votive_flame": "fire",
    "tidecaller_hoarfrost": "ice", "weaver_winter_weft": "ice", "corsair_powder_flash": "fire",
    "reliquary_open_grave": "earth", "warden_bedrock": "earth", "ensifer_crosswind": "wind",
    "ensifer_arsenal_fall": "ancient", "ensifer_thousand_edges": "ancient",
    # Crescendos
    "starbreak": "ancient", "constellation_sweep": "ancient", "riptide": "water",
    "onyx_sever": "dark", "black_silk_storm": "dark", "lid_crack": "dark", "mourning_bell": "dark",
    "radiant_verdict": "light",
}
OFF_HAND_WARD = 25           # percent an elemental off-hand takes off attacks of its own element
PHYSICAL_KITS = {"ensifer_drawing_cut", "ensifer_sword_wheel", "warden_reprisal"}

MOVE_AILMENTS = {**{move: status for move, (status, _) in PLAYER_AILMENTS.items()},
                 "weaver_hush": "silence", "weaver_weft_snare": "webbed"}

# What a move that does no damage is for.
PURPOSES = {
    "heal": {"tidecaller_rolling_tide", "tidecaller_rinse", "tidecaller_ebb", "tidecaller_spring_tide",
             "saint_purify", "saint_benediction", "return_tide", "last_light"},
    "guard": {"larvel_shore_up", "tidecaller_sea_mist", "weaver_tether_pact", "sollers_smokescreen",
              "reliquary_lid_shut", "ensifer_edge_mirror", "warden_challenge", "warden_intercept", "warden_vigil",
              "warden_vadimon", "warden_last_watch", "nox_sepulta"},
    "boost": {"rando_put_a_word_in", "seer_forewarn", "tidecaller_swell", "reliquary_twin_reliquary",
              "ensifer_sheath_step", "ensifer_bearers_oath", "warden_sentrys_call", "sentry_beacon"},
    "weaken": {"seer_foretell", "seer_twist_of_fate", "seer_prophecy", "weaver_read_the_strand",
               "sollers_sleight_of_hand", "reliquary_grave_weight", "reliquary_ashen_hush"},
    "coin": {"sea_chest"},
}
_PURPOSE = {move: purpose for purpose, moves in PURPOSES.items() for move in moves}
_EFFECT_PURPOSE = {"heal": "heal", "restore": "heal", "mp": "heal", "self_restore": "heal", "revive": "heal",
                   "ward": "guard", "mark": "weaken", "link": "weaken", "steal": "coin"}
PURPOSE_WORDS = {"heal": "Healing", "guard": "Guard", "boost": "Strengthen", "weaken": "Weaken", "coin": "Plunder"}


@dataclass(frozen=True)
class Badge:
    icon: str                    # an element, "plain", an ailment, or a purpose
    kind: str | None = None      # "physical", "magical", or None when it does no damage
    ailment: str | None = None   # laid on top of the damage

    @property
    def words(self):
        """(icon, word, colour) for each mark, for the pages with room to spell them out."""
        name = ELEMENTS.get(self.icon) or PURPOSE_WORDS.get(self.icon)
        if name is None and self.icon in AILMENTS:
            name = AILMENTS[self.icon].label
        marks = [(self.icon, name, COLORS.get(self.icon, "#c5d8e4"))] if name else []
        if self.kind:
            marks.append((self.kind, self.kind.title(), "#ffffff"))
        if self.ailment:
            marks.append((self.ailment, AILMENTS[self.ailment].label, AILMENTS[self.ailment].color))
        return tuple(marks)


def element(word):
    """The element a word names, new or old, or None."""
    word = OLD_WORDS.get(word, word)
    return word if word in ELEMENTS else None


def weapon_element(member):
    weapon = item_for(worn_id(member, "weapon"))
    return element(weapon.element) if weapon is not None else None


def ward_element(item):
    """The element an off-hand turns aside, or None. Weapons deal theirs instead."""
    return element(item.element) if item is not None and item.slot == "shield" else None


def resist(member, word, damage):
    """What is left of elemental damage after everything the member wears."""
    worn = [item for item_id in member.get("equipment", {}).values() if (item := item_for(item_id)) is not None]
    turned = sum(OFF_HAND_WARD for item in worn if word and ward_element(item) == word)
    if word == "fire":
        turned += sum(item.fire_resistance for item in worn)
    return damage * max(0, 100 - turned) // 100


def gear_words(item):
    """The line an elemental off-hand adds to its description."""
    word = ward_element(item)
    return f"Cuts incoming {ELEMENTS[word].lower()} damage by {OFF_HAND_WARD}%. " if word else ""


def kind_of(move):
    """"physical" or "magical" for an attack, None for everything else."""
    effect = getattr(move, "effect", "")
    if effect in ("physical", "strike", "sweep", "riposte") or move.id in PHYSICAL_KITS:
        return "physical"
    return "magical" if move.id in MOVE_ELEMENTS else None


def badge(move, member):
    kind = kind_of(move)
    ailment = MOVE_AILMENTS.get(move.id)
    if kind == "physical":
        return Badge(weapon_element(member) or "plain", kind, ailment)
    if kind == "magical":
        return Badge(MOVE_ELEMENTS[move.id], kind, ailment)
    return Badge(ailment or _PURPOSE.get(move.id) or _EFFECT_PURPOSE.get(getattr(move, "effect", ""), "boost"))


def attack_badge(member):
    """The plain Attack command."""
    return Badge(weapon_element(member) or "plain", "physical")


def draw_icon(canvas, x, y, name, *tags):
    """One framed 15x15 icon beside words centred on x, y. Pictures are kept on the canvas they belong to."""
    photos = canvas.__dict__.setdefault("_move_icons", {})
    if name not in photos:
        photos[name] = tk.PhotoImage(master=canvas, file=str(ICON_ROOT / f"{name}.png"))
        if hasattr(canvas, "keep_whole"):
            canvas.keep_whole(photos[name])
    # The game's letters sit two pixels low in their line, so the icon does too. In the smallest windows it is
    # as tall as the line, with room for one.
    low = 2 if getattr(canvas, "scale_units", 12) >= 10 else 1
    return canvas.create_image(x, y + low, image=photos[name], tags=(*tags, "move_icon", f"move_icon_{name}"))


def draw_words(canvas, right, y, mark, font, *tags):
    """Each icon with its word, ending at ``right``."""
    for name, word, color in reversed(mark.words):
        item = canvas.create_text(right, y, text=word, anchor="e", fill=color, font=font, tags=tags)
        left = canvas.bbox(item)[0]
        left = canvas.logical_x(left) if hasattr(canvas, "logical_x") else left
        draw_icon(canvas, left - 13, y, name, *tags)
        right = left - 32
