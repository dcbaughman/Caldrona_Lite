# Velakanta, the sunken city

Under the Keepers' Tomb, down the stair behind Odra. The map is `city_map.py`: the streets, stairs and
houses as boxes, each at its own height, the lamps that hold the river back, the bells, the chests and
every word on the walls. `city_rooms.py` is the insides of nine of the houses, and `prepare_city_rooms.py`
paints them. `prepare_city.py` paints this folder from all of it in about 13 seconds; run it again
after changing the map. `test_city.py` checks that each lamp opens the next terrace and no more, that
the water lies exactly where the map says a tile is drowned, and plays the city through.

The tomb's own limestone and the tomb's own lamps, built into houses: 16 px paving seen from above, wall
faces two rows tall, roofs with slabs missing, and black past the last wall. **Nothing is ringed in
black.** An edge is a darker shade of the stone it belongs to, and a test keeps it that way.

- `ground.png`: the whole city at native size (1280 x 1600), dry, with its doors open. The streets are the
  top 960 px. The houses' rooms are set down in the dark below them, far enough apart that the view, which
  stands still indoors, never shows two at once. Furniture is part of this picture, indoors and out, so a
  person is always drawn over it: nothing in it may be taller than its own tiles unless it is against a
  north wall (a test says so).
- `water-<lamps>-<f>.png`: the river over the streets with that many lamps lit (0 to 3), in six frames. It isn't
  drawn by hand. Every pixel of the city has a height, and wherever that is under the surface there is
  water over it, darker the deeper it goes. That is why steps go under tread by tread and the drowned
  roofs stand out of it.
- `drain-<lamp>-<n>.png`: the view below a lamp while the river goes down, twelve pictures.
- `lamp-<which>.png`: the three great lamps. The foot says what each one wants: two sockets, three
  sockets, or a row of notes for the one the bells light. `beacon-<f>.png` is the flame, and `pool.png`
  its light on the paving.
- `seal-store-<n>.png`: the store's door, shut (0) and parting (1 to 4), with the river cut across it.
- `bell-<word>.png` and `-lit`: the five bells, and each once it has sounded.
- `rail-<i>.png`, `statue`, `pillar`, `post`, `stall`, `jars`, `bollard`: what stands on the streets,
  drawn against a person 15 px tall. Nothing hides somebody standing behind it (a test says so), which
  is why the columns and statues stand against the walls and the bells hang low. The lamps, the bells' houses
  and the columns are round the way Windehus's mill is (`prepare_round.py`). After changing any of them, repaint
  the river too (`prepare_city.py ground pieces water`): it stands round their feet.
- `stone-<word>` and `glyph-<word>`: the two teaching stones here, river and lamp, as in the tomb.
- `day.png`: daylight down the long stair, once it is open.

Painted by the same script into other folders: `tomb/seal-river-<n>.png` (the river door behind Odra),
`old_city/chapel-stair.png` (the way down in the chapel floor), `items/story/river_key.png` and
`verse.png`, and in `audio` five bells, a dull one, and the river going down.

## Building on it later

- **Its music:** `assets/audio/damp-concrete-walls.mp3`, the tomb's too, so it plays straight on through the
  river door. `CITY_MUSIC` in `Caldrona_Lite.py` is where to give the city one of its own.
- **What a lamp or door wants:** `SEALS` in `city_map.py`, and `VERSE` for the bells. A test checks that
  whatever is asked for can be learned and read first.
- **Another room, or another thing in one:** `ROOMS` in `city_rooms.py`: its size, its pieces, and what each
  says and holds. A house that can be walked into is an odd number of tiles across, so its doorway is in the
  middle of it and of a tile. `DRESSING` in `city_map.py` is what was left out in the streets.
- **Something living here:** nothing does yet. The party counts as in town, so nothing attacks it. The
  streets are open enough for it; `M.indoors(tile)` tells a room from a street, to keep the houses quiet.
- **The great door** at the top of the city has a hollow the shape of the shabti, and stays shut. What is
  behind it isn't decided. `City._great_door` in `city.py` is where it would open.
