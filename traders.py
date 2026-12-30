"""The two who buy what the party finds, and what each of them sells.

Merren, in the Sunrest fields, takes what the first country gives: silk, wings, shale, silver ore and pelts. Fenn, at the
towpath's port, takes everything that comes after: what the river, the tomb and the drowned city give up. He has the
stronger bottles that road wants, too; Merren keeps to what sees a party through the first country. Selling
to either opens their Bazaar, a piece at a time. The page they share is Caldrona_Lite._draw_shop; the lists are in
loot.py, and Fenn himself stands in towpath.py.

Toadstones occur in both regions and count toward both bazaars. Merren also trades spare gear.
Cobb on the Mill Road and Pell in Windehus only sell supplies. The porter of the Glasshouse has those, and what nobody ever came for.
"""
from dataclasses import dataclass, replace

from consumables import KEY_ITEMS, SECOND_STAGE, SUPPLIES
from loot import BAZAAR, BAZAAR_MATERIALS, MERREN_BUYS, MERREN_TOADSTONE_PRICE, SALVAGE


@dataclass(frozen=True)
class Trader:
    name: str
    title: str
    supplies: dict              # {supply: (price, what it does)}
    buys: dict                  # {material: what one fetches}
    bazaar: dict                # {gear: (price, {material: how many sold opens it})}
    haggles: bool = False       # whether Rando can talk the prices down
    trades_gear: bool = False
    elsewhere: str = ""         # said over the counter when the party has something only the other one buys
    shelf: str = "BAZAAR"       # what the page of gear is called


BASIC_STOCK = {name: offer for name, offer in SUPPLIES.items() if name not in SECOND_STAGE}
MERREN = Trader("Merren", "MERREN'S WARES", {**BASIC_STOCK, **KEY_ITEMS},
                {**{name: BAZAAR_MATERIALS[name] for name in MERREN_BUYS}, "Toadstone": MERREN_TOADSTONE_PRICE},
                BAZAAR, haggles=True, trades_gear=True,
                elsewhere="River finds? Not my trade. Ask at the port, on the towpath.")
FENN = Trader("Fenn", "FENN'S SALVAGE", {name: SUPPLIES[name] for name in (*SECOND_STAGE, "Potion", "Ether", "Ember Feather", "Remedy")},
              {name: price for name, price in BAZAAR_MATERIALS.items() if name not in MERREN_BUYS}, SALVAGE,
              elsewhere="Silk and shale? Merren's the one for that.")
COBB = Trader("Cobb", "COBB'S OTHER CART", {name: SUPPLIES[name] for name in ("Potion", "Ether", "Remedy", "Ember Feather")}, {}, {})
# Once they have brought back what he lost: a fifth off everything.
COBB_TO_FRIENDS = replace(COBB, title="COBB'S CART", supplies={name: (price * 4 // 5, what) for name, (price, what) in COBB.supplies.items()})
# What was sent up to the Glasshouse for people who had left it. There is one of each, and nothing has to be sold to him first.
UNCLAIMED = {"glassblowers_apron": (420, {}), "lamp_road_coat": (560, {}), "chapter_robe": (620, {}), "answering_bead": (380, {})}
THE_PORTER = Trader("The porter", "UNCLAIMED PARCELS", {name: SUPPLIES[name] for name in (*SECOND_STAGE, "Ether", "Ember Feather", "Remedy")},
                    {}, UNCLAIMED, shelf="UNCLAIMED")
PELL = Trader("Pell", "WINDEHUS GOODS", {**BASIC_STOCK, **KEY_ITEMS}, {}, {})
