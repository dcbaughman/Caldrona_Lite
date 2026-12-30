"""Icon paths for supplies, loot materials, and equipment.

Prices and effects live in ``consumables.py``. Gear stats and who may wear a
piece live in ``equipment.py``. This module only finds the 32×32 pictures.
"""
from pathlib import Path

from consumables import KEY_ITEMS, RARE_SUPPLIES, SUPPLIES

ROOT = Path(__file__).resolve().parent
ITEMS_DIR = ROOT / "assets" / "items"

SUPPLY_ICONS = {
    "Potion": "potions/health_potion.png",
    "Greater Potion": "potions/greater_health_potion.png",
    "Ether": "potions/mana_potion.png",
    "Greater Ether": "potions/greater_mana_potion.png",
    "Remedy": "potions/antidote_potion.png",
    "Ember Feather": "potions/ember_feather.png",
    "Ember Talisman": "potions/ember_talisman.png",
    "Pitch Torch": "goods/torch.png",
}

# Kill and steal drops sold to Merren, plus upcoming Waterway finds.
MATERIAL_ICONS = {
    "Spider Silk": "goods/spider_silk.png",
    "Echo Wing": "goods/echo_wing.png",
    "Shale Chip": "goods/shale_chip.png",
    "Brood Silk": "goods/brood_silk.png",
    "Toadstone": "goods/toadstone.png",
    "Silver Ore": "goods/silver_ore.png",
    "Sunstone Shard": "goods/sunstone_shard.png",
    "Gilded Ash": "goods/gilded_ash.png",
    "Drowned Bronze": "goods/drowned_bronze.png",
    "Sea-Glass Chip": "goods/sea_glass_chip.png",
    "Dream Pebble": "goods/dream_pebble.png",
    "Wolf Pelt": "goods/wolf_pelt.png",
}

ANALECT_ICONS = {
    "Quarry Analect": "goods/quarry_analect.png",
    "Echo Analect": "goods/echo_analect.png",
    "Selvar Analect": "goods/selvar_analect.png",
}


def _icon_path(relative: str) -> Path | None:
    if not relative:
        return None
    path = ITEMS_DIR / relative
    return path if path.is_file() else None


def supply_icon(name: str) -> Path | None:
    return _icon_path(SUPPLY_ICONS.get(name, ""))


def material_icon(name: str) -> Path | None:
    return _icon_path(MATERIAL_ICONS.get(name, ""))


def analect_icon(name: str) -> Path | None:
    return _icon_path(ANALECT_ICONS.get(name, ""))


def story_icon(name: str) -> Path | None:
    from story_items import ICONS
    return _icon_path(ICONS.get(name, ""))


def item_icon(name: str) -> Path | None:
    """Supply picture, a loot-material picture, an Analect picture, or a Story item's."""
    return supply_icon(name) or material_icon(name) or analect_icon(name) or story_icon(name)


def gear_icon(item) -> Path | None:
    relative = getattr(item, "icon", "") if item is not None else ""
    return _icon_path(relative)


def known_supply(name: str) -> bool:
    return name in SUPPLIES or name in RARE_SUPPLIES or name in KEY_ITEMS
