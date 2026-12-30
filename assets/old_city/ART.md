# The old city under the Sunrest fields

The chapel south of the west road was never alone: it stood on the plaza of a city that ran down
to the woods. What is left of it is drawn as text in `old_city.py` (`OLD_CITY_MAP`, one character a
tile, the whole 64 x 52 field), and `prepare_old_city.py` draws this folder from that map. Run it
again after changing the map. `test_old_city.py` checks the paving keeps off the river, the road
and the woods, runs from the road to the tree line, and that every chest can be reached.

- `ground.png` is a see-through picture of the whole field at native size (1024 x 832), laid over
  the field's own grass (and the river's banks) wherever the field is built: worn limestone
  flagstones in uneven courses (`P`), the chapel's floor of cream and grey marble with a sun inlaid
  in ochre at its heart and a border of plain stone (`M`), and broken paving at the edges where
  only a few stones are left in the grass (`p`). The stone is the chapel's own limestone, lit from
  the top left. All of it is ground the party walks on.
- South of the avenue chest, the paving widens into a riverside court. The arch faces south
  and a fallen column marks the open side toward the meadow.
- The standing ruins are pieces in `assets/ruins` placed by `ruins.py`. `statue.png` (a hooded
  guardian with his sword point down, on a plinth) and `basin.png` (the dry fountain) are drawn by
  `prepare_old_city.py` too; to replace either with a hand-drawn piece, save it over the file and
  take its line out of `prepare_old_city.main`.
- The chests (`C`) and what each holds are in `OLD_CITY_CHESTS`. Opened chests are saved by key in
  the story's `field_chests`; a new chest needs a new key.

- `chapel-stair.png`: the way down to the sunken city in the floor of the fallen chapel, once it has been
  opened from below. Painted by `prepare_city.py`; `city.ChapelStair` says where it lies.

## Building on it later

- **More city:** add `P`, `M` or `p` to the map and run `python prepare_old_city.py`. Keep it off
  the road, the river and the trees (the test will say so).
- **More ruins:** add pieces to `ruins.LAYOUT`, a tile of open ground clear of every road and
  fence, as `test_ruins.py` asks.
