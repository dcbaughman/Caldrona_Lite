# The mine

The excavation, Astral Hollow and the Lower Workings are laid from the cave's own tiles by the game, like the
lair. `prepare_mine.py` draws everything here and `mine_look.py` lays it over them. Run it again after moving a
room, a cart, a ledger or a lamp. It borrows the lair's rock and dithering (`prepare_depths.py`); the timber, the iron and the
shade are the cave's own (`cave_paint.py`).

Nothing is outlined in black. A thing is told from the rock by its lit side and its shaded side, every ramp starts from the
floor's violet dusk, and it throws a soft shadow and stands in a little broken rock. `test_mine_look.py` measures the rims.

- `cover.png` (the excavation and Astral Hollow) and `workings.png` (the Lower Workings, from row 40) are
  see-through pictures at native size: the light of each room, and everything flat on the floor or fixed to a
  wall.
- The way out of Astral Hollow is part of `cover.png` (`way_back`): two jambs, the iron leaves swung back against the south
  wall, and lamplight on the floor, so it shows from the blue stone.
- `beam.png` is the beam over a shaft's mouth. It is its own picture because the party walks under it.
- `workings-water.png` marks the exact pixels of the Flooded Cut and Sump pools. The same pass in
  `prepare_mine.py` paints the pools and writes the mask. `puddles.py` uses it for footsteps and shoreline clipping.
- `lamp-0..3.png` is a miner's lamp, flickering. They hang only where somebody was working (`MINE_LAMPS` and
  `WORKINGS_LAMPS`), each from a post against the wall with a buttress to either side.
- `cart-loaded.png`, `cart-ore.png`, `tools.png`, `broken-prop.png` and `ledger-lamp.png` are what the diggers left.
  The ledger and its lamp are on an upturned powder box. They all stand on the floor, take up the tiles
  `cave_story.WIDE` says, and people go behind them. A pick is about as long as its owner is wide, on the floor or leaned against the wall (`test_mine_look.py` measures them).
- `lockbox-closed.png` and `lockbox-open.png` are the box things are found in, here and wherever else the game sets one down
  (`Caldrona_Lite.chest_images`).
- `seam-silver.png`, `seam-gold.png` and `seam-dug.png` are the ore that Larvel can dig, before and after
  (`prepare_seams.py` draws them, `ore_seams.py` says where they are and what is in them).

Three rules keep it clean:

1. One line leads through it. The cart track runs from the cave mouth to the forecourt of Shalehorn's gate, by
   way of every room the party has to cross.
2. Everything says what the place was for: timber where a shaft was cut, carts on their sidings, water and a
   pump in the rooms Hesk's ledger says are flooded, cobwebs only by the lair's door.
3. Nothing is in the way. The way through is clear; what stands up stands in the rock, or on its own siding.

The streaks of ore are the cave's own floor tiles, set in runs along the foot of the walls (`floor_kind`).
Past the walls the cave is `CAVE_DARK`, and the party's light is covered over there.
