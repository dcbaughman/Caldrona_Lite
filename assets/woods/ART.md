# The woods round the Sunrest fields

Wherever the field ends and the cliffs or the river don't, a pine wood stands, so the party never
walks into a wall it cannot see. The woods are drawn as text in `woods.py` (`WOODS_MAP`, one
character a tile, the whole 64 x 40 field). `prepare_woods.py` draws this folder from that map;
run it again after changing the map. `test_woods.py` checks that every edge the party can reach is
something it can see, that no tree stands where it can walk, and that the woods leave no pockets.

- `cover.png` is a see-through picture of the whole field at native size (1024 x 640), laid over
  the field's own grass and the river: a roof of needles over every wood tile, pines standing in it
  back to front (darker deeper in, their tips up in front of the cliffs, leaning out over the
  river's banks where it runs out through the trees), their soft shade on the grass to the lower
  right, the old trail east as a faint worn track that starts two tiles off the road, the trail
  running on into the dark under the trees, the watch's fence across it where it meets the trees
  (Korward's own cordon posts, `assets/grassland/cordon-rail.png`, with a notice nailed to it), and
  the waystone at the fork with its chalked arrow west to Windehus. The pines are Windehus's own (`prepare_town_tiles.pine`,
  the same three greens), so the field and the town are one country. Nothing solid is drawn on a
  tile the party can walk.

## Opening a way later

Each mark on the map can come off it, and every part of the game copes:

- **The old trail east** waits behind the watch's fence (`F`), and the sentry in `sentry.py` walks
  the tree line beside it. Turn the `F` and the `-` after it into `=`, and run
  `python prepare_woods.py`: the fence is gone, the track runs on, and the notice and Retri's line
  at the fence go with it. Move or remove the sentry too. Give the trail's far end somewhere to go, the way `grassland.py` hands the
  party to Windehus at the top of the town road.
- **Opening it with the story** (say once Windehus is done) rather than for every save: draw the
  fence and the dark stretch of trail as their own picture instead of into `cover.png`, and take
  `TRAIL_FENCE` and `TRAIL_UNDER_TREES` out of the field's floor only while a story flag is unset,
  the way Korward's gate uses `cordon_open`. That is worth doing when the land beyond is built.
- **A new clearing or path** anywhere else: turn its `T` into `.` (grass) or `=` (track). The trees
  round it redraw themselves to the new edge.
- **The waystone** (`S`) can be moved to wherever a fork needs one; its words are in
  `_interact_woods` in `Caldrona_Lite.py`.
- Keep a tile of open ground between the trees and every road, fence and ruin, as the tests ask, so
  there is always a way round them.
