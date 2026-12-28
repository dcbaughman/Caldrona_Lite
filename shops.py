"""Weapon-shop stock for Merren, the cave-exit stall list, and Windehus smiths.

The stall lists rung-1 signature weapons (the first of each type) plus Potion
and Ether. Mana Potion in the pack file is Ether. Live shops sell class kits
and those stall weapons at catalog suggested prices. Merren's supply prices
stay in ``consumables.py``.
"""
from __future__ import annotations

import json
from pathlib import Path

from equipment import CATALOG, CLASS_KITS

ROOT = Path(__file__).resolve().parent
CAVE_EXIT_STOCK_PATH = ROOT / "data" / "cave_exit_merchant_stock.json"

# The pack's "Mana Potion" is the existing Ether.
CAVE_EXIT_NAME_TO_ID = {
    "Potion": "Potion",
    "Mana Potion": "Ether",
}


def _stock():
    return json.loads(CAVE_EXIT_STOCK_PATH.read_text(encoding="utf-8"))


def cave_exit_ids() -> list[str]:
    data = _stock()
    weapons = [row["id"] for row in data["weapons"] if row["id"] in CATALOG]
    supplies = []
    for row in data["consumables"]:
        item_id = CAVE_EXIT_NAME_TO_ID.get(row["name"])
        if item_id:
            supplies.append(item_id)
    return weapons + supplies


def cave_exit_prices() -> dict[str, int]:
    """Suggested gold for the stall. Catalog and Merren prices are not these."""
    data = _stock()
    prices = {row["id"]: int(row["price_gold_suggested"]) for row in data["weapons"]}
    for row in data["consumables"]:
        item_id = CAVE_EXIT_NAME_TO_ID.get(row["name"])
        if item_id:
            prices[item_id] = int(row["price_gold_suggested"])
    return prices


def weapon_shop_ids(jobs=()) -> list[str]:
    """Class-kit weapons first, then the cave-exit stall list, without duplicates."""
    ids = []
    wanted = tuple(jobs) if jobs else tuple(CLASS_KITS)
    for job in wanted:
        for item_id in CLASS_KITS.get(job, ()):
            if item_id in CATALOG and item_id not in ids:
                ids.append(item_id)
    for item_id in cave_exit_ids():
        if item_id in CATALOG and item_id not in ids:
            ids.append(item_id)
    return ids


def weapon_shop_prices() -> dict[str, int]:
    prices = {}
    stall = cave_exit_prices()
    for item_id in weapon_shop_ids():
        item = CATALOG[item_id]
        prices[item_id] = stall.get(item_id) or item.suggested_price or 50
    return prices
