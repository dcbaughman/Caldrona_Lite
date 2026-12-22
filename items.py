"""Icon paths for supplies, loot materials, and equipment.

Prices and effects live in ``consumables.py``. Gear stats and who may wear a
piece live in ``equipment.py``. This module only finds the 32×32 pictures.
"""
from pathlib import Path

from consumables import RARE_SUPPLIES, SUPPLIES

ROOT = Path(__file__).resolve().parent
ITEMS_DIR = ROOT / "assets" / "items"

SUPPLY_ICONS = {
    "Potion": "potions/health_potion.png",
    "Ether": "potions/mana_potion.png",
    "Remedy": "potions/antidote_potion.png",
    "Ember Feather": "potions/ember_feather.png",
    "Ember Talisman": "potions/ember_talisman.png",
    "Pitch Torch": "goods/torch.png",
}

# Kill and steal drops sold to Merren. Echo Wing uses the polished feather;
# silk drops reuse the existing linen thread spool; shale uses crystal shard.
MATERIAL_ICONS = {
    "Toadstone": "goods/emerald.png",
    "Spider Silk": "goods/linen_thread.png",
    "Echo Wing": "goods/feather.png",
    "Shale Chip": "goods/crystal_shard.png",
    "Brood Silk": "goods/linen_thread.png",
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


def item_icon(name: str) -> Path | None:
    """Supply picture, or a loot-material picture when the name is a drop."""
    return supply_icon(name) or material_icon(name)


def gear_icon(item) -> Path | None:
    relative = getattr(item, "icon", "") if item is not None else ""
    return _icon_path(relative)


def known_supply(name: str) -> bool:
    return name in SUPPLIES or name in RARE_SUPPLIES
