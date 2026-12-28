"""The two who buy what the party finds, and what each of them sells.

Merren, in the Sunrest fields, takes what the first country gives: silk, wings, shale, silver ore. Fenn, at the
towpath's port, takes everything that comes after: what the river, the tomb and the drowned city give up. He has the
stronger bottles that road wants, too; Merren keeps to what sees a party through the first country. Selling
to either opens their Bazaar, a piece at a time. The page they share is Caldrona_Lite._draw_shop; the lists are in
loot.py, and Fenn himself stands in towpath.py.

Cobb, halfway along the Mill Road with a wheel off (mill_road.py), only sells.
"""
from dataclasses import dataclass

from consumables import SECOND_STAGE, SUPPLIES
from loot import BAZAAR, BAZAAR_MATERIALS, MERREN_BUYS, SALVAGE


@dataclass(frozen=True)
class Trader:
    name: str
    title: str
    supplies: dict              # {supply: (price, what it does)}
    buys: dict                  # {material: what one fetches}
    bazaar: dict                # {gear: (price, {material: how many sold opens it})}
    haggles: bool = False       # whether Rando can talk the prices down
    elsewhere: str = ""         # said over the counter when the party has something only the other one buys


MERREN = Trader("Merren", "MERREN'S WARES", {name: offer for name, offer in SUPPLIES.items() if name not in SECOND_STAGE},
                {name: BAZAAR_MATERIALS[name] for name in MERREN_BUYS}, BAZAAR, haggles=True,
                elsewhere="River finds? Not my trade. Ask at the port, on the towpath.")
FENN = Trader("Fenn", "FENN'S SALVAGE", {name: SUPPLIES[name] for name in (*SECOND_STAGE, "Potion", "Ether", "Ember Feather", "Remedy")},
              {name: price for name, price in BAZAAR_MATERIALS.items() if name not in MERREN_BUYS}, SALVAGE,
              elsewhere="Silk and shale? Merren's the one for that.")
COBB = Trader("Cobb", "COBB'S OTHER CART", {name: SUPPLIES[name] for name in ("Potion", "Ether", "Remedy", "Ember Feather")}, {}, {})
