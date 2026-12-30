# The woods round the Sunrest fields

Wherever the field ends and the cliffs or the river don't, a pine wood stands, so the party never
walks into a wall it cannot see. The woods are drawn as text in `woods.py` (`WOODS_MAP`, one
character a tile, the whole 64 x 52 field). `prepare_woods.py` draws this folder from that map;
run it again after changing the map. `test_woods.py` checks that every edge the party can reach is
something it can see, that no tree stands where it can walk, and that the woods leave no pockets.

- `cover.png` is a see-through picture of the whole field at native size (1024 x 832), laid over
  the field's own grass and the river: a roof of needles over every wood tile, pines standing in it
  back to front (darker deeper in, their tips up in front of the cliffs, leaning out over the
  river's banks where it runs out through the trees), their soft shade on the grass to the lower
  right, the old trail east as a faint worn track that starts two tiles off the road, the trail
  running on into the dark under the trees past where the watch's fence stands, and
  the waystone at the fork with its chalked arrow west to Windehus. The pines are Windehus's own (`prepare_town_tiles.pine`,
  the same three greens), so the field and the town are one country. Nothing solid is drawn on a
  tile the party can walk.

- `floor.png` is the same picture without its pines, and `pines.txt` says where each of them stands (its foot and its left
  side in dots, how many tiles high, its green, and which of three). They are for the living trees (`living_trees.py`):
  the same pines, in the same places and greens, grown by rule and moved by the wind that moves the grass. That is the wood
  the game shows; `cover.png` is for a computer that can't draw it (`field_grass.py`). `prepare_woods.py` writes all three
  together. `python tree_lab.py` opens a corner of the wood by itself, with the painted pines to compare.

## Opening a way later

Each mark on the map can come off it, and every part of the game copes:

- **The old trail east** waits behind the watch's fence (`F`), and the sentry in `sentry.py` walks
  the tree line beside it. The fence is its own picture: `trail-fence.png` (Korward's own cordon
  posts, `prepare_fences.front`, with a notice nailed to it) shut across the trail, and
  `trail-fence-open.png`, the same panel stood against the trees beside the mouth. Once Temur's
  father has sent Retri and Temur after the red Call Stone, the sentry opens it with the story
  (`east_trail_open`): through the fence and a step on (`woods.TRAIL_INSIDE`) is then ground, and
  the step after that (`woods.TRAIL_EAST`) goes on into the East Woods (`towpath.py`,
  `assets/towpath/ART.md`). Both pictures come from `prepare_woods.py`.
- **Hans's fixed rails** run from the north cliff to the southeast corner in `trail-stockade.png`.
  The first wooded tile south of the gate in the column just west of it sets `woods.BROKEN_RAIL`.
  The party can face the break from the north. The woods still block passage there.
- **The Drovers' Road** leaves by the old gate at the west end of the field road: `:` is its track, `G` the gate, `P` the
  pillars either side of it and `,` the ground under the trees beyond. `drovers_gate.py` keeps it shut till Nessa sends
  the party through (`woods.WEST_INSIDE`), and `prepare_drovers_gate.py` draws it.
- **A new clearing or path** anywhere else: turn its `T` into `.` (grass) or `=` (track). The trees
  round it redraw themselves to the new edge.
- **The waystone** (`S`) can be moved to wherever a fork needs one; its words are in
  `_interact_woods` in `Caldrona_Lite.py`.
- Keep a tile of open ground between the trees and every road, fence and ruin, as the tests ask, so
  there is always a way round them.

Between the trunks here, on the towpath, in the Hushwood and round Windehus the green is `undergrowth()` in
`prepare_woods.py`: deep green, with a little of the bluer and mossier greens drifting through it. After changing
it run `prepare_woods.py`, `prepare_towpath.py`, `prepare_hushwood.py` and `prepare_town_tiles.py`.
