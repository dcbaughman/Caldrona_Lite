# The Depths in the field

The lair is laid from the cave's own tiles, square by square, the same as the mine and the Lower
Workings: the game lays them from `DEN_DRAWN` in `depths.py`. Past the walls the cave is dark.
`prepare_depths.py` draws everything in this folder over them; run it again after changing the
lair's map in `depths.py` (`DEN_MAP`: rooms, tunnels, the egg sacs, the shrine, the nest, the Black
Stone and the silk wall are all drawn there as text).
`test_depths_look.py` checks that the lair still keeps to whole tiles and square rooms.

- `cover.png` is a see-through picture of the whole lair the camera can see (`LOOK_BOX`), at native
  size, laid over the tiles: silk, cocoons, crystals, Noktakoro's flagstones, and each room's light
  and shadow. Each room has one look: claw marks by the door, silk hung down the gallery's walls, the
  hatchery's eggs in rows, the shrine and a fallen adventurer in the feeding tunnels, and the Brood
  Chamber one great web with Den Mother at its hub.
- `eggs-<clutch>-<frame>.png` are the three clutches of egg sacs, four frames of the embers inside
  breathing. Each clutch keeps its own beat.
- `light-<frame>.png` is the party's warm light, three frames of flicker.
- `heart-web.png` is the silk curtain across the way to Noktakoro until Den Mother falls.
- `soldier-<frame>.png` is the dead soldier in the corner of the Feeding Tunnels, two tiles wide, with
  the shabti in his ribs catching the light; `soldier-taken.png` is him without it. `prepare_shabti.py`
  draws these and the figure's icon, `assets/items/story/shabti.png`. His shield, helm and spear are
  the ones by the shrine, in the cover.

Props are shaded in steps of their own short colour ramps and dithered, so the palette stays small.
These are first versions, drawn by code; hand-drawn replacements can take their place file for file.
