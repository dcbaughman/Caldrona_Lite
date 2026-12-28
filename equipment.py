"""Equipment definitions and the shared party gear inventory.

Add items to CATALOG with a unique id, one of the four SLOTS, and stat bonuses.
The inventory stores total owned copies; equipment on party members reserves
copies, so the same sword cannot be worn by two characters at once.

Pack weapons are extra catalog rows. Their ATK, SPD, REACH, PEN, magic bonus,
and suggested price are stored and are not added to ``bonuses``, so they do
not change the damage, defense, or shop prices already in the game.

Signature weapons from ``data/signature_lineup.json`` are four rungs per
weapon type. Main hands use the weapon slot. Saint spellbooks, Sollers
coshes, and Seer foci use the shield slot. Hooks are stored and not applied.
The borrowed bronze/iron pool stays in the catalog so old ids still resolve.
It is not part of ``class_kit`` and the cave-exit stall does not sell it.
"""
import hashlib
import json
import re
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Mapping

from classes import current_job

SLOTS = ("armor", "weapon", "shield", "accessory")
SLOT_LABELS = {"armor": "Armor", "weapon": "Weapon", "shield": "Shield", "accessory": "Accessory"}
STAT_LABELS = (
    ("max_hp", "Max HP"), ("max_mp", "Max MP"), ("strength", "Strength"),
    ("defense", "Defense"), ("magic", "Magic"), ("magic_defense", "Magic Def"),
    ("agility", "Agility"), ("luck", "Luck"), ("evasion", "Evasion"),
    ("accuracy", "Accuracy"),
)
WEAPON_CRIT_BONUS = 3


@dataclass(frozen=True)
class Equipment:
    id: str
    name: str
    slot: str
    bonuses: Mapping[str, int] = field(default_factory=dict)
    description: str = ""
    # Empty tuples allow everyone. These can restrict future equipment.
    characters: tuple[str, ...] = ()
    jobs: tuple[str, ...] = ()
    icon: str = ""
    # Suggested pack numbers. Battle and menus do not read these.
    atk: int = 0
    spd: int = 0
    reach: str = ""
    pen: int = 0
    tier: int = 0
    magic_bonus: int = 0
    basic_attack_fx: str = ""
    suggested_price: int = 0
    # Signature lineup. ``rung`` 0 means this row is not part of the kit.
    # ``tier`` stays the old bronze/iron suggestion when the row had one.
    weapon_type: str = ""
    rung: int = 0
    hook: str = ""
    element: str = ""
    status_immunities: tuple[str, ...] = ()
    # Parsed placeholder. Each tuple is (kind, label, amount, qualifier).
    hook_parts: tuple = ()
    lineup_id: str = ""
    crit_bonus: int = 0
    fire_resistance: int = 0

    def __post_init__(self):
        if self.slot not in SLOTS:
            raise ValueError(f"Unknown equipment slot: {self.slot}")
        unknown = set(self.bonuses) - {key for key, _ in STAT_LABELS}
        if unknown:
            raise ValueError(f"Unknown equipment stats: {', '.join(sorted(unknown))}")


# A small starter collection makes every slot usable while the larger catalog
# is being written. Nothing is automatically equipped or added to base stats.
CATALOG = {
    item.id: item for item in (
        Equipment("leather_vest", "Leather Vest", "armor", {"defense": 1}, "A simple, flexible vest.",
                  icon="armor/leather_vest.png"),
        Equipment("quarry_coat", "Quarry Coat", "armor", {"defense": 2, "agility": -1}, "Sturdy protection for the caves.",
                  icon="armor/quarry_coat.png"),
        Equipment("cinder_coat", "Cinder Coat", "armor", {"defense": 1},
                  "Heat-lined miner's coat. Cuts incoming fire damage by 50%.",
                  icon="armor/cinder_coat.png", fire_resistance=50),
        Equipment("training_sword", "Training Sword", "weapon", {"strength": 1}, "A reliable starter blade.",
                  basic_attack_fx="sword_strike", weapon_type="sword", icon="weapons/training_sword.png"),
        Equipment("miner_blade", "Miner's Blade", "weapon", {"strength": 2, "agility": -1}, "A heavier blade with a strong edge.",
                  basic_attack_fx="sword_strike", weapon_type="sword", icon="weapons/miner_blade.png"),
        Equipment("wood_shield", "Wooden Shield", "shield", {"defense": 1}, "A light wooden shield.",
                  icon="armor/wood_shield.png"),
        Equipment("lucky_charm", "Lucky Charm", "accessory", {"luck": 1}, "A small trinket for good fortune.",
                  icon="accessories/lucky_charm.png"),
        Equipment("quartz_pendant", "Quartz Pendant", "accessory", {"magic_defense": 1, "max_mp": 2}, "A stone that steadies magic.",
                  icon="accessories/quartz_pendant.png"),
        Equipment("field_guard", "Field Guard", "shield", {"defense": 2}, "A light guard bound with spider silk.",
                  icon="armor/field_guard.png"),
        Equipment("quarry_mantle", "Quarry Mantle", "armor", {"defense": 3, "max_hp": 8}, "Tough cloth lined with brood silk.",
                  icon="armor/padded_gambeson.png"),
        Equipment("silkweave_coat", "Silkweave Coat", "armor", {"defense": 2, "magic_defense": 1},
                  "Webbing slides off the treated silk. Immune to Webbed.",
                  icon="armor/linen_vest.png", status_immunities=("webbed",)),
        Equipment("broodguard_seal", "Broodguard Seal", "accessory", {"defense": 2, "max_hp": 10},
                  "A dark brood crest. Immune to Webbed and Poison.",
                  icon="goods/onyx.png", status_immunities=("webbed", "poison")),
        Equipment("pit_lantern", "Pit Lantern", "accessory", {"accuracy": 3, "luck": 1},
                  "Larvel's lamp. Its flame holds in any dark. Immune to Darkness.",
                  icon="accessories/pit_lantern.png", status_immunities=("darkness",)),
        Equipment("embersteel_blade", "Embersteel Blade", "weapon", {"strength": 2},
                  "Its flame edge deals bonus damage to spiders.",
                  icon="weapons/sunsteel_blade.png", basic_attack_fx="sword_strike", element="fire", weapon_type="sword"),
        Equipment("pickpocket_dirk", "Pickpocket Dirk", "weapon", {"strength": 3, "agility": 1},
                  "Improves Steal odds to 80 / 30 / 6 percent.", jobs=("Sollers",), basic_attack_fx="sword_strike",
                  weapon_type="dagger", icon="weapons/pickpocket_dirk.png"),
        Equipment("shalehorn_crook", "Shalehorn Crook", "weapon", {"strength": 3, "magic": 3, "max_mp": 3},
                  "A Saint's weapon carved from Shalehorn's fallen horn.", jobs=("Saint",), basic_attack_fx="blunt_impact",
                  weapon_type="staff"),
        Equipment("toadstone_charm", "Toadstone Charm", "accessory",
                  {"magic_defense": 2, "max_mp": 3, "luck": 1},
                  "A grassland river-stone set in wire. Steadies magic.",
                  icon="goods/toadstone.png"),
    )
}
STARTING_GEAR = {
    "leather_vest": 1, "quarry_coat": 1,
    "training_sword": 1, "miner_blade": 1,
    "wood_shield": 1, "lucky_charm": 1, "quartz_pendant": 1,
}


def item_for(item_id):
    return CATALOG.get(item_id)


def worn_id(member, slot):
    return member.get("equipment", {}).get(slot)


def owned_items(owned, slot):
    """All owned items in this category, including copies being worn."""
    return sorted((item for item in CATALOG.values()
                   if item.slot == slot and owned.get(item.id, 0) > 0),
                  key=lambda item: (item.name.casefold(), item.id))


def available_count(owned, roster, item_id):
    in_use = sum(1 for member in roster for equipped in member.get("equipment", {}).values()
                 if equipped == item_id)
    return max(0, owned.get(item_id, 0) - in_use)


def stat_bonus(member, stat, equipment=None):
    equipped = member.get("equipment", {}) if equipment is None else equipment
    return sum(item.bonuses.get(stat, 0) for item_id in equipped.values()
               if (item := item_for(item_id)) is not None)


def stat_value(member, stat, default=0, equipment=None):
    value = member.get(stat, default) + stat_bonus(member, stat, equipment)
    return max(1 if stat in ("max_hp", "strength") else 0, value)


def equipment_crit_bonus(member):
    return sum(item.crit_bonus + (WEAPON_CRIT_BONUS if item.slot == "weapon" else 0)
               for item_id in member.get("equipment", {}).values()
               if (item := item_for(item_id)) is not None)


def resist_fire(member, damage):
    resistance = sum(item.fire_resistance for item_id in member.get("equipment", {}).values()
                     if (item := item_for(item_id)) is not None)
    return damage * max(0, 100 - resistance) // 100


def preview_value(member, slot, item_id, stat):
    equipment = dict(member.get("equipment", {}))
    if item_id is None:
        equipment.pop(slot, None)
    else:
        equipment[slot] = item_id
    return stat_value(member, stat, equipment=equipment)


def can_wear(member, item):
    return ((not item.characters or member.get("name") in item.characters)
            and (not item.jobs or (current_job(member) or "Unbound") in item.jobs))


def equip(member, slot, item_id, owned, roster):
    """Equip or remove gear and return a message; invalid choices never mutate."""
    if slot not in SLOTS:
        return False, "Unknown equipment slot."
    previous = worn_id(member, slot)
    if item_id == previous:
        return False, "Already equipped." if item_id else "That slot is already empty."
    item = item_for(item_id) if item_id else None
    if item_id is not None:
        if item is None or item.slot != slot:
            return False, "That item cannot go in this slot."
        if not can_wear(member, item):
            return False, f"{member['name']} cannot equip that."
        if available_count(owned, roster, item_id) <= 0:
            return False, "All copies are equipped by other members."
    equipment = member.setdefault("equipment", {})
    if item is None:
        equipment.pop(slot, None)
    else:
        equipment[slot] = item.id
        if item.hook_parts:
            # TODO: no-op. Hook numbers stay on the item and do not change stats.
            apply_signature_hook(member, item)
    # Reducing maximum HP/MP never revives or heals a character.
    if "hp" in member:
        member["hp"] = min(member["hp"], stat_value(member, "max_hp"))
    if "mp" in member:
        member["mp"] = min(member["mp"], stat_value(member, "max_mp"))
    return True, f"Equipped {item.name}." if item else f"Removed {SLOT_LABELS[slot].lower()}."


# lineup id -> Equipment, in lineup order. Class kits read this, not the
# borrowed pool that remains in CATALOG.
SIGNATURE: dict[str, Equipment] = {}

_ELEMENT_WORDS = {"holy", "ice", "dark", "poison", "fire", "starlight"}
_ABILITY_VS = re.compile(r"\+(\d+)%\s+(.+?)\s+vs\s+(.+)")
_ABILITY = re.compile(r"\+(\d+)%\s+(.+)")
_STATUS = re.compile(r"(\d+)%\s+(.+)")
_MAX_HP = re.compile(r"\+(\d+)\s+Max HP")
_MAX_MP = re.compile(r"\+(\d+)\s+Max MP")


def class_kit(job: str) -> tuple:
    """Signature weapons this class may equip, in lineup order.

    Practice swords, bronze/iron tiers, Saint wands and staves, and Sollers
    shortswords stay in CATALOG. They are not returned here.
    """
    return tuple(item for item in SIGNATURE.values() if job in item.jobs)


def _parse_hook(hook: str) -> tuple:
    """Split a suggested hook into data. Combat does not read the result.

    ``+N% Name`` is an ability percent. ``N% Name`` is a status chance.
    Element words are stored on ``element`` and are not repeated here.
    """
    parts = []
    for chunk in (hook or "").split("·"):
        text = chunk.strip()
        if not text or text.casefold() in _ELEMENT_WORDS:
            continue
        if (match := _ABILITY_VS.fullmatch(text)):
            parts.append(("ability_vs", match.group(2), int(match.group(1)), match.group(3)))
            continue
        if (match := _ABILITY.fullmatch(text)):
            parts.append(("ability", match.group(2), int(match.group(1)), ""))
            continue
        if (match := _STATUS.fullmatch(text)):
            parts.append(("status", match.group(2), int(match.group(1)), ""))
            continue
        if (match := _MAX_HP.fullmatch(text)):
            parts.append(("max_hp", "Max HP", int(match.group(1)), ""))
            continue
        if (match := _MAX_MP.fullmatch(text)):
            parts.append(("max_mp", "Max MP", int(match.group(1)), ""))
            continue
        if text == "+MAG":
            parts.append(("magic", "MAG", 0, ""))
            continue
        parts.append(("note", text, 0, ""))
    return tuple(parts)


# Status hooks that combat can actually apply. Delay and Sleep stay stored only.
LIVE_STATUS_HOOKS = {"slow": "slow", "poison": "poison", "frozen": "frozen",
                     "darkness": "darkness", "silence": "silence", "webbed": "webbed"}
CLASS_KITS = {
    "Seer": ("yew_seer_wand", "slate_rune_focus"),
    "Saint": ("pilgrims_mace", "prayer_book"),
    "Sollers": ("purse_knife", "leather_sap"),
    "Tidecaller": ("driftwood_wand", "pearl_lipped_conch"),
    "Weaver": ("spinners_blackthorn_wand", "ebony_drop_spindle"),
    "Riqizaurkeis": ("mourners_ash_wand", "iron_banded_casket"),
    "Corsair": ("deckhands_cutlass",),
    "Ensifer": ("bearers_bastard_sword",),
    "Warden": ("watchmans_bec_de_corbin", "nightwatch_heater_shield"),
}


def apply_signature_hook(member, item=None):
    """Hooks live on the item. Equip already reads them through stat_bonus."""
    return None


def equipped_items(member):
    return [item for item_id in member.get("equipment", {}).values()
            if (item := item_for(item_id)) is not None]


def ability_bonus_percent(member, ability_name, qualifier=""):
    """Sum +N% hooks whose ability name matches the move being used."""
    if not ability_name:
        return 0
    wanted = ability_name.casefold()
    total = 0
    for item in equipped_items(member):
        for kind, label, amount, extra in item.hook_parts:
            if kind == "ability" and label.casefold() == wanted:
                total += amount
            elif kind == "ability_vs" and label.casefold() == wanted:
                if not qualifier or extra.casefold() == qualifier.casefold():
                    total += amount
    return total


def status_hook_chances(member):
    """Implemented status procs from equipped gear. Delay and Sleep are omitted."""
    chances = {}
    for item in equipped_items(member):
        for kind, label, amount, _extra in item.hook_parts:
            status = LIVE_STATUS_HOOKS.get(label.casefold())
            if kind == "status" and status:
                chances[status] = max(chances.get(status, 0), amount)
    return chances


def gear_traits(item):
    """Short Equip-preview lines for element, immunity, resist, Steal, and hooks."""
    if item is None:
        return ()
    lines = []
    if item.element:
        lines.append(f"Element: {item.element}")
    if item.status_immunities:
        labels = ", ".join(status.title() for status in item.status_immunities)
        lines.append(f"Immune: {labels}")
    if item.fire_resistance:
        lines.append(f"Fire resist {item.fire_resistance}%")
    if item.id == "pickpocket_dirk":
        lines.append("Steal odds 80 / 30 / 22 percent")
    if item.magic_bonus:
        lines.append(f"Magic +{item.magic_bonus}")
    for kind, label, amount, extra in item.hook_parts:
        if kind == "ability":
            lines.append(f"+{amount}% {label}")
        elif kind == "ability_vs":
            lines.append(f"+{amount}% {label} vs {extra}")
        elif kind == "status":
            live = label.casefold() in LIVE_STATUS_HOOKS
            lines.append(f"{amount}% {label}" + ("" if live else " (not in combat yet)"))
        elif kind in ("max_hp", "max_mp"):
            lines.append(f"+{amount} {label}")
        elif kind == "magic":
            lines.append("+MAG")
        elif kind == "note":
            lines.append(label)
    return tuple(lines)


def gear_sell_price(item):
    if item is None:
        return 0
    if item.suggested_price:
        return max(4, item.suggested_price // 2)
    live = sum(abs(value) for value in item.bonuses.values())
    return max(4, 6 + live * 3)


def _live_bonuses(item):
    """Turn stored magic, ATK, and Max HP/MP hooks into combat bonuses."""
    if item.bonuses and item.id in {
        "leather_vest", "quarry_coat", "cinder_coat", "training_sword", "miner_blade",
        "wood_shield", "lucky_charm", "quartz_pendant", "field_guard", "quarry_mantle",
        "silkweave_coat", "broodguard_seal", "pit_lantern", "embersteel_blade",
        "pickpocket_dirk", "shalehorn_crook", "toadstone_charm",
        "hooded_watch_lantern", "nightwatch_heater_shield", "vigil_pavise", "wardens_alarum_horn",
    }:
        return dict(item.bonuses)
    bonuses = dict(item.bonuses)
    if item.magic_bonus:
        bonuses["magic"] = bonuses.get("magic", 0) + item.magic_bonus
    for kind, label, amount, _extra in item.hook_parts:
        if kind == "max_hp":
            bonuses["max_hp"] = bonuses.get("max_hp", 0) + amount
        elif kind == "max_mp":
            bonuses["max_mp"] = bonuses.get("max_mp", 0) + amount
        elif kind == "magic" and not item.magic_bonus:
            bonuses["magic"] = bonuses.get("magic", 0) + 1
    if item.slot == "weapon" and not item.magic_bonus:
        strength = item.atk if item.atk else (2 if item.rung else 0)
        if item.id == "practice_sword":
            strength = 1
        if strength:
            bonuses["strength"] = bonuses.get("strength", 0) + strength
    if item.slot == "shield" and not bonuses and item.rung:
        bonuses["defense"] = 1
    return bonuses


def _apply_live_catalog():
    for item_id in list(CATALOG):
        bonuses = _live_bonuses(CATALOG[item_id])
        if bonuses != dict(CATALOG[item_id].bonuses):
            CATALOG[item_id] = replace(CATALOG[item_id], bonuses=bonuses)
    practice = CATALOG.get("practice_sword")
    if practice is not None:
        CATALOG["practice_sword"] = replace(
            practice, jobs=(), bonuses={"strength": 1},
            description="A blunt wooden trainer anyone can swing.",
        )
    for lineup_id, item in list(SIGNATURE.items()):
        live = CATALOG.get(item.id)
        if live is not None:
            SIGNATURE[lineup_id] = live
    for bucket in (WEAPONS_BATCH_20261205, WEAPONS_BATCH_20261215, WEAPONS_BATCH_20261221,
                   WARDEN_GEAR, RIQIZAURKEIS_GEAR, CLASS_WEAPONS_20261224):
        for item_id in list(bucket):
            if item_id in CATALOG:
                bucket[item_id] = CATALOG[item_id]


def _signature_price(row, existing):
    """Placeholder gold. Existing catalog prices are left as they were."""
    if existing is not None and existing.suggested_price:
        return existing.suggested_price
    if int(row["rung"]) == 1:
        if row["type"] == "mace":
            return 60
        if row["type"] in {"dagger", "thrown knife", "cosh", "rod", "focus"}:
            return 50
        return 55
    return {2: 110, 3: 175, 4: 250}[int(row["rung"])]


def _icon_file(relative: str) -> Path:
    return Path(__file__).resolve().parent / "assets" / "items" / relative

# Weapons and portraits 2026-12-27: Seer fans, Sollers katars, and Saint ward
# shields, by id in file order. Each item is locked to its job. Kept apart
# from SIGNATURE so the 36-piece lineup and class_kit stay as they were.
WEAPONS_BATCH_20261227: dict[str, Equipment] = {}


def _load_weapons_batch_20261227():
    """Add the 12 wired items from ``data/weapons_batch_20261227.json``.

    Kept apart from SIGNATURE so the 36-piece lineup and ``class_kit`` stay as
    they were. No live stat bonuses: ATK/SPD/REACH/PEN and the magic bonus are
    stored suggestions. Hooks are parsed and stored; none are applied. Lite has
    no two-handed rule. Fans and katars use the weapon slot. Saint ward shields
    use the existing shield (off-hand) slot.
    """
    path = Path(__file__).resolve().parent / "data" / "weapons_batch_20261227.json"
    if not path.is_file():
        return
    for row in json.loads(path.read_text(encoding="utf-8"))["weapons"]:
        if row["id"] in CATALOG:
            raise RuntimeError(f"Batch id {row['id']} is already in the catalog")
        digest = hashlib.sha256(_icon_file(row["icon"]).read_bytes()).hexdigest()
        if digest != row["dest_sha256"]:
            raise RuntimeError(f"{row['icon']} sha256 {digest} != {row['dest_sha256']}")
        stats = row["suggested_stats"]
        element = row.get("element") or ""
        hook = row.get("hook") or ""
        hook_parts = tuple(part for part in _parse_hook(hook)
                           if not (element and part[0] == "note" and part[1].casefold() == element))
        item = Equipment(
            row["id"], row["name"], row["slot"], dict(row.get("bonuses") or {}),
            row.get("flavor") or row["name"],
            jobs=(row["class"],),
            icon=row["icon"],
            atk=int(stats.get("ATK") or 0),
            spd=int(stats.get("SPD") or 0),
            reach=str(stats.get("REACH") if stats.get("REACH") is not None else ""),
            pen=int(stats.get("PEN") or 0),
            magic_bonus=int(row.get("suggested_magic_bonus") or 0),
            basic_attack_fx=(_basic_attack_effect({"weapon_type": row["type"], "id": row["id"],
                                                   "classes": (row["class"],),
                                                   "basic_attack_fx": row.get("basic_attack_fx")})
                             if row["slot"] == "weapon" else ""),
            suggested_price=int(row["price"]),
            weapon_type=row["type"],
            rung=int(row["rung"]),
            hook=hook,
            element=element,
            hook_parts=hook_parts,
            lineup_id=row["id"],
        )
        CATALOG[item.id] = item
        WEAPONS_BATCH_20261227[item.id] = item


# Weapons 2026-12-21: Tidecaller whips and Weaver shears, by id in file order.
# Each item is locked to its job. Limotex daggers stay art only. Warden spears
# and Ensifer falchions are promoted from stored_only once those jobs exist.
# Does not depend on the Warden (#9), Riqizaurkeis (#10), 2026-12-05 (#11) or
# weapons/hats (#12) loaders.
WEAPONS_BATCH_20261221: dict[str, Equipment] = {}


def _load_weapons_batch_20261221():
    """Add the 8 wired items from ``data/weapons_batch_20261221.json``.

    Kept apart from SIGNATURE so the 36-piece lineup and ``class_kit`` stay as
    they were. No live stat bonuses: ATK/SPD/REACH/PEN and the magic bonus are
    stored suggestions. Hooks are parsed and stored; none are applied. Lite has
    no two-handed rule, so every item uses the weapon slot like any weapon.
    """
    path = Path(__file__).resolve().parent / "data" / "weapons_batch_20261221.json"
    if not path.is_file():
        return
    for row in json.loads(path.read_text(encoding="utf-8"))["weapons"]:
        if row["id"] in CATALOG:
            raise RuntimeError(f"Batch id {row['id']} is already in the catalog")
        digest = hashlib.sha256(_icon_file(row["icon"]).read_bytes()).hexdigest()
        if digest != row["dest_sha256"]:
            raise RuntimeError(f"{row['icon']} sha256 {digest} != {row['dest_sha256']}")
        stats = row["suggested_stats"]
        element = row.get("element") or ""
        hook = row.get("hook") or ""
        # water/onyx/nox are not lineup element words; keep them on ``element`` only.
        hook_parts = tuple(part for part in _parse_hook(hook)
                           if not (element and part[0] == "note" and part[1].casefold() == element))
        item = Equipment(
            row["id"], row["name"], row["slot"], dict(row.get("bonuses") or {}),
            row.get("flavor") or row["name"],
            jobs=(row["class"],),
            icon=row["icon"],
            atk=int(stats.get("ATK") or 0),
            spd=int(stats.get("SPD") or 0),
            reach=str(stats.get("REACH") if stats.get("REACH") is not None else ""),
            pen=int(stats.get("PEN") or 0),
            magic_bonus=int(row.get("suggested_magic_bonus") or 0),
            basic_attack_fx=_basic_attack_effect({"weapon_type": row["type"], "id": row["id"],
                                                  "classes": (row["class"],),
                                                  "basic_attack_fx": row.get("basic_attack_fx")}),
            suggested_price=int(row["price"]),
            weapon_type=row["type"],
            rung=int(row["rung"]),
            hook=hook,
            element=element,
            hook_parts=hook_parts,
            lineup_id=row["id"],
        )
        CATALOG[item.id] = item
        WEAPONS_BATCH_20261221[item.id] = item


# Weapons and hats 2026-12-15: Riqizaurkeis staves and spades, Saint flails and
# swords, Sollers latchbows, Tidecaller harpoons and Weaver battens, by id in
# file order. Each item is locked to its job. Limotex and the four v3 hoods
# stay art only (no Limotex job, no head slot). Ensifer and Warden weapons in
# stored_only are promoted by _load_promoted_stored_weapons. Does not depend
# on the Warden (#9), Riqizaurkeis (#10) or 2026-12-05 (#11) loaders.
WEAPONS_BATCH_20261215: dict[str, Equipment] = {}


def _load_weapons_batch_20261215():
    """Add the 28 wired items from ``data/weapons_batch_20261215.json``.

    Kept apart from SIGNATURE so the 36-piece lineup and ``class_kit`` stay as
    they were. No live stat bonuses: ATK/SPD/REACH/PEN and the magic bonus are
    stored suggestions. Hooks are parsed and stored; none are applied. Lite has
    no two-handed rule, so every item uses the weapon slot like any weapon.
    """
    path = Path(__file__).resolve().parent / "data" / "weapons_batch_20261215.json"
    if not path.is_file():
        return
    for row in json.loads(path.read_text(encoding="utf-8"))["weapons"]:
        if row["id"] in CATALOG:
            raise RuntimeError(f"Batch id {row['id']} is already in the catalog")
        digest = hashlib.sha256(_icon_file(row["icon"]).read_bytes()).hexdigest()
        if digest != row["dest_sha256"]:
            raise RuntimeError(f"{row['icon']} sha256 {digest} != {row['dest_sha256']}")
        stats = row["suggested_stats"]
        element = row.get("element") or ""
        hook = row.get("hook") or ""
        # water/onyx/nox are not lineup element words; keep them on ``element`` only.
        hook_parts = tuple(part for part in _parse_hook(hook)
                           if not (element and part[0] == "note" and part[1].casefold() == element))
        item = Equipment(
            row["id"], row["name"], row["slot"], dict(row.get("bonuses") or {}),
            row.get("flavor") or row["name"],
            jobs=(row["class"],),
            icon=row["icon"],
            atk=int(stats.get("ATK") or 0),
            spd=int(stats.get("SPD") or 0),
            reach=str(stats.get("REACH") if stats.get("REACH") is not None else ""),
            pen=int(stats.get("PEN") or 0),
            magic_bonus=int(row.get("suggested_magic_bonus") or 0),
            basic_attack_fx=_basic_attack_effect({"weapon_type": row["type"], "id": row["id"],
                                                  "classes": (row["class"],),
                                                  "basic_attack_fx": row.get("basic_attack_fx")}),
            suggested_price=int(row["price"]),
            weapon_type=row["type"],
            rung=int(row["rung"]),
            hook=hook,
            element=element,
            hook_parts=hook_parts,
            lineup_id=row["id"],
        )
        CATALOG[item.id] = item
        WEAPONS_BATCH_20261215[item.id] = item


def _pack_description(row):
    if row["id"] == "practice_sword":
        return "A blunt wooden trainer."
    if row["id"] == "sunsteel_blade":
        return "A blade from Sunrest Arms."
    notes = (row.get("notes") or "").strip()
    return notes[:96] if notes else row["name"]


def _basic_attack_effect(row):
    existing = row.get("basic_attack_fx")
    if existing:
        return existing
    kind = row["weapon_type"]
    if kind in ("thrown knife", "grapple"):
        return "thrown_blade"
    if kind == "scythe":
        return "sword_strike"
    if kind in ("focus", "focus (off-hand)", "scepter") or row["id"] == "scrying_orb_staff":
        return "focus_pulse"
    if kind in ("wand", "rod") or (kind == "staff" and "Seer" in row["classes"]):
        return "wand_bolt"
    return "blunt_impact"


# Weapons batch 2026-12-05: Tidecaller, Weaver, Saint, Limotex, Ensifer and
# Warden sets by id, in file order. Each item is locked to its job. Limotex
# is not in classes.JOBS, so nobody can equip those staves. Ensifer and Warden
# can. Does not depend on the Warden (#9) or Riqizaurkeis (#10) loaders.
WEAPONS_BATCH_20261205: dict[str, Equipment] = {}


def _load_weapons_batch_20261205():
    """Add the 44 batch items from ``data/weapons_batch_20261205.json``.

    Kept apart from SIGNATURE so the 36-piece lineup and ``class_kit`` stay as
    they were. No live stat bonuses: ATK/SPD/REACH/PEN and the magic bonus are
    stored suggestions. Hooks are parsed and stored; none are applied. Lite has
    no two-handed rule, so greatswords use the weapon slot like any weapon.
    """
    path = Path(__file__).resolve().parent / "data" / "weapons_batch_20261205.json"
    if not path.is_file():
        return
    for row in json.loads(path.read_text(encoding="utf-8"))["weapons"]:
        if row["id"] in CATALOG:
            raise RuntimeError(f"Batch id {row['id']} is already in the catalog")
        digest = hashlib.sha256(_icon_file(row["icon"]).read_bytes()).hexdigest()
        if digest != row["dest_sha256"]:
            raise RuntimeError(f"{row['icon']} sha256 {digest} != {row['dest_sha256']}")
        stats = row["suggested_stats"]
        element = row.get("element") or ""
        hook = row.get("hook") or ""
        # water/onyx/earth/topaz are not lineup element words; keep them on ``element`` only.
        hook_parts = tuple(part for part in _parse_hook(hook)
                           if not (element and part[0] == "note" and part[1].casefold() == element))
        item = Equipment(
            row["id"], row["name"], row["slot"], dict(row.get("bonuses") or {}),
            row.get("flavor") or row["name"],
            jobs=(row["class"],),
            icon=row["icon"],
            atk=int(stats.get("ATK") or 0),
            spd=int(stats.get("SPD") or 0),
            reach=str(stats.get("REACH") if stats.get("REACH") is not None else ""),
            pen=int(stats.get("PEN") or 0),
            magic_bonus=int(row.get("suggested_magic_bonus") or 0),
            basic_attack_fx=(_basic_attack_effect({"weapon_type": row["type"], "id": row["id"],
                                                   "classes": (row["class"],),
                                                   "basic_attack_fx": row.get("basic_attack_fx")})
                             if row["slot"] == "weapon" else ""),
            suggested_price=int(row["price"]),
            weapon_type=row["type"],
            rung=int(row["rung"]),
            hook=hook,
            element=element,
            hook_parts=hook_parts,
            lineup_id=row["id"],
        )
        CATALOG[item.id] = item
        WEAPONS_BATCH_20261205[item.id] = item

def _load_pack_equipment():
    """Add starter-pack weapons beside the existing rows. Never replaces them."""
    path = Path(__file__).resolve().parent / "data" / "weapons_manifest.json"
    if not path.is_file():
        return
    data = json.loads(path.read_text(encoding="utf-8"))
    for row in data["weapons"]:
        if row["id"] in CATALOG:
            continue
        stats = row.get("suggested_stats") or {}
        item = Equipment(
            row["id"],
            row["name"],
            "weapon",
            {},
            _pack_description(row),
            jobs=tuple(row.get("classes") or ()),
            icon=row.get("icon") or "",
            atk=int(stats.get("ATK") or 0),
            spd=int(stats.get("SPD") or 0),
            reach=str(stats.get("REACH") if stats.get("REACH") is not None else ""),
            pen=int(stats.get("PEN") or 0),
            tier=int(row.get("suggested_tier") or 0),
            magic_bonus=int(row.get("suggested_magic_bonus") or 0),
            basic_attack_fx=_basic_attack_effect(row),
            weapon_type=row["weapon_type"],
            suggested_price=int(row.get("suggested_price_gold") or 0),
        )
        CATALOG[item.id] = item
    if "spellbook" not in CATALOG:
        # Shield slot, Saint only. No picture. The magic bonus stays 0.
        CATALOG["spellbook"] = Equipment(
            "spellbook", "Spellbook", "shield", {},
            "A Saint's notes. Its magic bonus is stored and not applied.",
            jobs=("Saint",), icon="weapons/spellbook.png",
        )


def _signature_icon(row) -> str:
    return f"signature/{row['class'].lower()}/{Path(row['icon']).name}"


def _same_art(existing, row) -> bool:
    """True when this catalog id is already the lineup icon, byte for byte."""
    if not existing.icon:
        return False
    path = _icon_file(existing.icon)
    if not path.is_file():
        return False
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return digest == row["dest_sha256"]


def _load_signature_lineup():
    """Add the signature kit. Never deletes a catalog id or a PNG.

    An id whose current icon already matches the lineup is updated in place
    (same weapon, now carrying rung and hook data). An id that points at
    different art keeps that row, and the signature weapon is added beside it.
    """
    path = Path(__file__).resolve().parent / "data" / "signature_lineup.json"
    if not path.is_file():
        return
    data = json.loads(path.read_text(encoding="utf-8"))
    for row in data["weapons"]:
        relative = _signature_icon(row)
        icon_path = _icon_file(relative)
        digest = hashlib.sha256(icon_path.read_bytes()).hexdigest()
        if digest != row["dest_sha256"]:
            raise RuntimeError(f"{relative} sha256 {digest} != {row['dest_sha256']}")
        stats = row["suggested_stats"]
        lineup_id = row["id"]
        existing = CATALOG.get(lineup_id)
        if existing is not None and _same_art(existing, row):
            catalog_id = lineup_id
            basic_attack_fx = existing.basic_attack_fx
            tier = existing.tier
            bonuses = dict(existing.bonuses)
            characters = existing.characters
        else:
            catalog_id = lineup_id if existing is None else f"lineup_{lineup_id}"
            if catalog_id in CATALOG:
                raise RuntimeError(f"Signature id {catalog_id} is already in the catalog")
            # New lineup weapons pick their swing art by family, like the starter pack.
            basic_attack_fx = ("sword_strike" if row["type"] == "dagger" else _basic_attack_effect(
                {"weapon_type": row["type"], "id": catalog_id, "classes": (row["class"],)}))
            tier = 0
            bonuses = {}
            characters = ()
            existing = None
        reach = stats.get("REACH")
        item = Equipment(
            catalog_id,
            row["name"],
            row["slot"],
            bonuses,
            row.get("flavor") or row["name"],
            characters=characters,
            jobs=(row["class"],),
            icon=relative,
            atk=int(stats.get("ATK") or 0),
            spd=int(stats.get("SPD") or 0),
            reach=str(reach if reach is not None else ""),
            pen=int(stats.get("PEN") or 0),
            tier=tier,
            magic_bonus=int(row.get("suggested_magic_bonus") or 0),
            basic_attack_fx=basic_attack_fx,
            suggested_price=_signature_price(row, existing),
            weapon_type=row["type"],
            rung=int(row["rung"]),
            hook=row.get("hook") or "",
            element=row.get("element") or "",
            hook_parts=_parse_hook(row.get("hook") or ""),
            lineup_id=lineup_id,
        )
        if item.slot not in ("weapon", "shield"):
            raise RuntimeError(f"{lineup_id} slot {item.slot} is not weapon or shield")
        CATALOG[item.id] = item
        SIGNATURE[lineup_id] = item


WARDEN_JOB = "Warden"
# Warden gear by id, in file order. Locked to Warden, a Senbranka class.
WARDEN_GEAR: dict[str, Equipment] = {}


def _load_warden_gear():
    """Add the Warden polearms and off-hands from ``data/warden_gear.json``.

    These rows are separate from SIGNATURE so the 36-piece lineup and
    ``class_kit`` stay as they were. Weapons store suggested numbers only.
    Shields carry real bonuses, like the Wooden Shield. Hooks are parsed and
    stored; none are applied.
    """
    path = Path(__file__).resolve().parent / "data" / "warden_gear.json"
    if not path.is_file():
        return
    for row in json.loads(path.read_text(encoding="utf-8"))["weapons"]:
        if row["id"] in CATALOG:
            raise RuntimeError(f"Warden id {row['id']} is already in the catalog")
        stats = row["suggested_stats"]
        item = Equipment(
            row["id"], row["name"], row["slot"], dict(row.get("bonuses") or {}),
            row.get("flavor") or row["name"],
            jobs=(row["class"],),
            icon=row["icon"],
            atk=int(stats.get("ATK") or 0),
            spd=int(stats.get("SPD") or 0),
            reach=str(stats.get("REACH") if stats.get("REACH") is not None else ""),
            pen=int(stats.get("PEN") or 0),
            basic_attack_fx=(_basic_attack_effect({"weapon_type": row["type"], "id": row["id"],
                                                   "classes": (row["class"],)})
                             if row["slot"] == "weapon" else ""),
            suggested_price=_signature_price(row, None),
            weapon_type=row["type"],
            rung=int(row["rung"]),
            hook=row.get("hook") or "",
            element=row.get("element") or "",
            hook_parts=_parse_hook(row.get("hook") or ""),
            lineup_id=row["id"],
        )
        CATALOG[item.id] = item
        WARDEN_GEAR[item.id] = item


RIQIZAURKEIS_JOB = "Riqizaurkeis"
# Riqizaurkeis wands and reliquary off-hands by id, in file order.
RIQIZAURKEIS_GEAR: dict[str, Equipment] = {}


def _load_riqizaurkeis_gear():
    """Add the Riqizaurkeis wands and reliquaries from ``data/riqizaurkeis_gear.json``.

    Kept apart from SIGNATURE so the 36-piece lineup and ``class_kit`` stay as
    they were. No live stat bonuses: ATK/SPD/REACH/PEN and the magic bonus are
    stored suggestions. Hooks are parsed and stored; none are applied.
    """
    path = Path(__file__).resolve().parent / "data" / "riqizaurkeis_gear.json"
    if not path.is_file():
        return
    for row in json.loads(path.read_text(encoding="utf-8"))["weapons"]:
        if row["id"] in CATALOG:
            raise RuntimeError(f"Riqizaurkeis id {row['id']} is already in the catalog")
        digest = hashlib.sha256(_icon_file(row["icon"]).read_bytes()).hexdigest()
        if digest != row["dest_sha256"]:
            raise RuntimeError(f"{row['icon']} sha256 {digest} != {row['dest_sha256']}")
        stats = row["suggested_stats"]
        element = row.get("element") or ""
        hook = row.get("hook") or ""
        # "nox" is not one of the lineup's element words; keep it on ``element`` only.
        hook_parts = tuple(part for part in _parse_hook(hook)
                           if not (element and part[0] == "note" and part[1].casefold() == element))
        item = Equipment(
            row["id"], row["name"], row["slot"], dict(row.get("bonuses") or {}),
            row.get("flavor") or row["name"],
            jobs=(row["class"],),
            icon=row["icon"],
            atk=int(stats.get("ATK") or 0),
            spd=int(stats.get("SPD") or 0),
            reach=str(stats.get("REACH") if stats.get("REACH") is not None else ""),
            pen=int(stats.get("PEN") or 0),
            magic_bonus=int(row.get("suggested_magic_bonus") or 0),
            basic_attack_fx=(_basic_attack_effect({"weapon_type": row["type"], "id": row["id"],
                                                   "classes": (row["class"],)})
                             if row["slot"] == "weapon" else ""),
            suggested_price=_signature_price(row, None),
            weapon_type=row["type"],
            rung=int(row["rung"]),
            hook=hook,
            element=element,
            hook_parts=hook_parts,
            lineup_id=row["id"],
        )
        CATALOG[item.id] = item
        RIQIZAURKEIS_GEAR[item.id] = item


# Classes whose stored_only weapon rows become equippable. Limotex stays out,
# and anything in the head slot stays out (Lite has no head slot).
PROMOTED_STORED_JOBS = frozenset({"Corsair", "Ensifer", "Warden"})
_BLADE_TYPES = frozenset({"cutlass", "falchion", "rapier", "saber", "messer", "sword", "greatsword"})
_STORED_PRICE = {1: 55, 2: 110, 3: 175, 4: 250}


def _stored_icon(row) -> str:
    icon = row.get("icon") or ""
    if icon:
        return icon
    path = row.get("path") or ""
    marker = "assets/items/"
    return path[len(marker):] if path.startswith(marker) else path


def _load_promoted_stored_weapons():
    """Equip Corsair, Ensifer and Warden weapons that were committed as art only.

    The JSON lists stay stored_only so the asset record is unchanged. Limotex
    and the v3 hoods are not loaded. No live stat bonuses. Hooks are stored
    and not applied. Lite has no two-handed rule.
    """
    root = Path(__file__).resolve().parent / "data"
    files = ("weapons_batch_20261215.json", "weapons_batch_20261221.json",
             "corsair_senbranka_assets_20261221.json")
    for name in files:
        path = root / name
        if not path.is_file():
            continue
        for row in json.loads(path.read_text(encoding="utf-8")).get("stored_only") or ():
            if row.get("class") not in PROMOTED_STORED_JOBS or row.get("slot") != "weapon":
                continue
            if row["id"] in CATALOG:
                raise RuntimeError(f"Stored id {row['id']} is already in the catalog")
            icon = _stored_icon(row)
            icon_path = _icon_file(icon)
            digest = hashlib.sha256(icon_path.read_bytes()).hexdigest()
            if digest != row["dest_sha256"]:
                raise RuntimeError(f"{icon} sha256 {digest} != {row['dest_sha256']}")
            stats = row.get("suggested_stats") or {}
            element = row.get("element") or ""
            hook = row.get("hook") or ""
            kind = row.get("type") or ""
            basic = "sword_strike" if kind in _BLADE_TYPES else _basic_attack_effect(
                {"weapon_type": kind, "id": row["id"], "classes": (row["class"],),
                 "basic_attack_fx": row.get("basic_attack_fx")})
            rung = int(row.get("rung") or 1)
            item = Equipment(
                row["id"], row["name"], "weapon", dict(row.get("bonuses") or {}),
                row.get("flavor") or row["name"],
                jobs=(row["class"],),
                icon=icon,
                atk=int(stats.get("ATK") or 0),
                spd=int(stats.get("SPD") or 0),
                reach=str(stats.get("REACH") if stats.get("REACH") is not None else ""),
                pen=int(stats.get("PEN") or 0),
                magic_bonus=int(row.get("suggested_magic_bonus") or 0),
                basic_attack_fx=basic,
                suggested_price=int(row["price"]) if row.get("price") else _STORED_PRICE.get(rung, 55),
                weapon_type=kind,
                rung=rung,
                hook=hook,
                element=element,
                hook_parts=_parse_hook(hook),
                lineup_id=row["id"],
            )
            CATALOG[item.id] = item


# Class weapons 2026-12-24: Riqizaurkeis scythes, Corsair bucklers and grapples,
# by id in file order. Each item is locked to its job. Kept apart from
# SIGNATURE so the 36-piece lineup and class_kit stay as they were.
CLASS_WEAPONS_20261224: dict[str, Equipment] = {}


def _load_class_weapons_20261224():
    """Add the 12 wired items from ``data/class_weapons_20261224.json``.

    No live stat bonuses: ATK/SPD/REACH/PEN and the magic bonus are stored
    suggestions. Hooks are stored and not applied. Lite has no two-handed
    rule, so scythes and grapples use the weapon slot like any weapon.
    Bucklers use the existing shield (off-hand) slot.
    """
    path = Path(__file__).resolve().parent / "data" / "class_weapons_20261224.json"
    if not path.is_file():
        return
    for row in json.loads(path.read_text(encoding="utf-8"))["weapons"]:
        if row["id"] in CATALOG:
            raise RuntimeError(f"Class weapon id {row['id']} is already in the catalog")
        digest = hashlib.sha256(_icon_file(row["icon"]).read_bytes()).hexdigest()
        if digest != row["dest_sha256"]:
            raise RuntimeError(f"{row['icon']} sha256 {digest} != {row['dest_sha256']}")
        stats = row["suggested_stats"]
        element = row.get("element") or ""
        hook = row.get("hook") or ""
        item = Equipment(
            row["id"], row["name"], row["slot"], dict(row.get("bonuses") or {}),
            row.get("flavor") or row["name"],
            jobs=(row["class"],),
            icon=row["icon"],
            atk=int(stats.get("ATK") or 0),
            spd=int(stats.get("SPD") or 0),
            reach=str(stats.get("REACH") if stats.get("REACH") is not None else ""),
            pen=int(stats.get("PEN") or 0),
            magic_bonus=int(row.get("suggested_magic_bonus") or 0),
            basic_attack_fx=(_basic_attack_effect({"weapon_type": row["type"], "id": row["id"],
                                                   "classes": (row["class"],),
                                                   "basic_attack_fx": row.get("basic_attack_fx")})
                             if row["slot"] == "weapon" else ""),
            suggested_price=int(row["price"]),
            weapon_type=row["type"],
            rung=int(row["rung"]),
            hook=hook,
            element=element,
            hook_parts=_parse_hook(hook),
            lineup_id=row["id"],
        )
        if item.slot not in ("weapon", "shield"):
            raise RuntimeError(f"{row['id']} slot {item.slot} is not weapon or shield")
        CATALOG[item.id] = item
        CLASS_WEAPONS_20261224[item.id] = item


_load_pack_equipment()
_load_signature_lineup()
_load_weapons_batch_20261227()
_load_weapons_batch_20261221()
_load_warden_gear()
_load_riqizaurkeis_gear()
_load_weapons_batch_20261205()
_load_weapons_batch_20261215()
_load_promoted_stored_weapons()
_load_class_weapons_20261224()
_apply_live_catalog()
