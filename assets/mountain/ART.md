# The mountain over the Sunrest fields

`prepare_mountain.py` gives the cliffs along the top of the field and the ridge running down from
them (`grassland.RIDGE`) their height, as one see-through picture laid over the field wherever it is
built. Run it again after changing the ridge or the artwork in `sunrest_heights.py`.

- `heights.png` extends the cliff seven tiles above the field for the first camera pan.
  The animated renderer uses `bluffs.png` for the bare rock across the map boundary and
  adds the trees from `pines.txt` to the field grove. Their positions are relative to the
  mine centerline and row zero. The static renderer uses the finished painting instead.
  Both leave the playable map unchanged.

- `cover.png` is the whole field at native size (1024 x 832). Every column of rock that meets the
  grass ends in a cliff face two tiles tall: tilted layers of rock, each lit along its top, split by
  long fissures, moss on the ledges, darker toward the foot, and a lit lip along its top. Above
  that the mountain's top is boulders packed together, lit from the top left, grass in a few of the
  hollows; the further a tile lies from the grass the higher it stands, so the ridge rises to a
  crest, lit on its west slope and shaded on its east. West edges catch the light, east edges are
  shaded and throw a shadow, and the grass at every cliff's foot lies in its shadow. The cave mouth
  into the excavation is cut into the cliff and timbered like a mine.
- The falls and the town road are left open: the river's own strips draw the falls, and the
  Spillway's arch is drawn over the cliff by `spillway.py`.
- `field_look.py` lays this picture, the old city's paving and the woods over the field, in that
  order.
