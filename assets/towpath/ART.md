# The East Woods and the Towpath

Upriver from the Sunrest fields, through the watch's fence on the old trail east. The region is
drawn as text in `towpath.py` (`MAP`, one character a tile, 112 x 22). `prepare_towpath.py` paints the
ground and the water from that map, and `prepare_boats.py` draws the boats. Run them again after changing
either. `test_towpath.py` checks that the way is one piece from the woods to the keepers' door, that no
tree, water or hull is drawn on ground the party walks, and plays the story through it.

Seen from above and to the south, lit from the top left, on the 16 px grid. The road, the grass beside it
and the cliff over it are the fields' own, so the country carries on; the river is one deep clear blue, so
the boats stand out on it.

- `ground.png`: the whole region at native size (1792 x 352), opaque.
  - **The East Woods** (west of `WOODS_END`): the field's own pines (`prepare_town_tiles.pine`) and
    grey-green alders along a winding path of damp dark soil, mossy roots across it and sun coming
    through the leaves, shade under the trees' edges. The river comes out from under the trees at
    the bend, reeds standing in the mud at its edge.
  - **The towpath**: a road of packed earth between two strips of grass (`off_road()` says where it
    runs). It opens out at the port, at the landing and at the keepers' steps.
  - **The bluffs**: the mountain's own grey cliff (`prepare_mountain.face_colour`), three tiles tall, and
    its packed boulders on top. At the far end the keepers' steps go up through a cut in it
    (`keepers_steps()`), and at the port Fenn's rough ones go up behind his bench (`fenns_steps()`). Past the cut the bluff
    comes down into the river.
  - **The port** (`PORT`, marks `j` and `c`): a boardwalk along the quay on piles, and two jetties out
    from it (`JETTIES`) that the party can walk to the end of. No two boards are alike: `prepare_boats.board()`
    drifts between honey, umber and russet wood the way the fields' ground drifts between its colours,
    silvers them where people walk, turns them dark and green toward the water, and gives each one a lit
    edge, a dark seam, grain and the odd knot. Earth and grass come in over the back of the boardwalk, a
    copper pipe hangs on brass under its front, and the piles have copper caps, some gone green.
  - **The quay**: coping stones along the top and two courses of blocks down to the water. Mooring posts
    stand at it further up; the old lock's balance beams lie along it.
  - **The lock**: the chamber's low, still water, a timber gate with a walkway at each end, and the long
    river wall between it and the river.
  - **The landing**: a stone pier of uneven flags with a kerb and iron bollards, steps down off its end to
    the water, and a shrine on it. Across the river, the far bank's own old landing.
- `water-0.png` .. `water-5.png`: six frames of the moving water, see-through everywhere else. Ripples open,
  run a little way west (downriver) and close again (`ripples()`), so nothing jumps when the frames come
  round. Foam laps at the quay, the jetties and the pier; the weir pours white over its sill beside the lock
  and churns below it; boulders pile water on their upstream side and trail wakes; the lock's gates leak.
  The freight flatboat lies sunk to her rails between the jetties, her stern under, barrels in her stamped
  with the gang's mark. The boats' mooring lines are here too (`LINES`), each hull upside down in the water
  under her, and the lamps' light under the jetties' ends (`mirrored()`).
- `dock-net.png`, `dock-crates.png`, `dock-casks.png`: what stands on the boardwalk (`FREIGHT`).
- `dock-bench.png`: Fenn's bench, at the foot of the bluff across from the crane (`BENCH`): a brass scale, a green bell and
  two glass floats. He is `assets/field-cast/fenn.png`, drawn by `prepare_field_cast.py`.
- `dock-crane.png`, `steam-<n>.png`: the steam crane on the wall between the lock and the river, where nobody can
  stand behind it (`CRANE_AT`), and the breath off its boiler.
- `dock-lamp-<n>.png`: the crystal lamps on the jetties' end piles (`LAMPS`), four steps of a slow swell. Their light
  on the boards is painted into the ground. Lamps, steam and boats only move on when the water does, so the
  river is drawn once for all of them.
- `post.png`, `marker.png`, `marker-cut.png`: what stands up from the bank, slotted in front of or
  behind the party by the row it stands on. The cut marker is the whole one scored across with
  pale, fresh Veskar cuts.

The game plays the region like a level of the town's (`towpath.Towpath`, hosted by
`windehus_town.py`), so no monsters come this far yet. A journey can be saved at the landing's
shrine. If `assets/audio/towpath.mp3` exists it plays here; until then the fields' travelling theme
does.

## The boats

`prepare_boats.py` draws them all the same way: from the bank and a little above, so the deck shows, and
the side of the hull below the near rail, with a dark line round everything and light water along the hull.
They are made to the crew's size, in the port's own blended woods, their dark lines taken down into the colour of
what they run round (`prepare_boats.settled`, as is everything else that stands at the port), sheathed in copper below. Brass and steam for
what moves them, and something older about the rest: `boat-launch.png` has a boiler amidships, side wheels, and a
brass drake at her prow with a lit crystal at its chin; `boat-barge.png` a stern wheel and two funnels;
`boat-net.png` a geared winch; `boat-row.png` brass oarlocks. No cabins: they are open from end to end. All are tied
up along the way (`BOATS`), and each can be looked at. There isn't an oar, a pole or a valve wheel in any of them.

## The Dregs' boat

- `dreg-boat.png`: long, low and blackened, her bow plated in riveted iron to a ram, a red crystal hung over it, a
  tarp roped over her freight and red light leaking from under its hem. `boat-glow.png` is the red glow she throws on the water, `pole-<n>.png` the poles her crew push with,
  `wake-<n>.png` the water behind her. She is moored at the last posts until the party first walks on past
  the landing. Then the view moves once, to take in the party and the boat together (`STILL_VIEW`), and
  stays there while she poles off upriver and out of it (`BOAT_RUN`). As she leaves the frame she is taken
  off the map, and she is never drawn again.
  The crew are the Dregs' own field sprites (`assets/field-cast`).

## Past the keepers' door

The keepers' steps (`^`) leave the road at the foot of the bluff (`STEPS_FOOT`) and climb off the top of the map, to
the ledge. That part is `HIGH` in `towpath.py`, rows -18 to -1, over the east end only: `=` the paved ledge, `D` the
door, `p` Fenn's path along the top, `m` and `H` the mountain. Going in at the door goes into the Keepers' Tomb (`tomb.py`,
`assets/tomb/ART.md`), and coming back out sets the party down on the ledge (`FROM_TOMB`).

`prepare_tomb_front.py` paints all of it, from `ground.png`, so run it after `prepare_towpath.py`:

- `cut.png`: everything above the old top of the map there: the cut, the ledge, and the tomb's front carved in the rock.
- `keepers-post.png`: the two posts at the foot of the steps, with the keepers' mark (`POSTS_UP`).
- `clay-lamps.png`: what mourners have left along the foot of the rock.
- `handcart.png` and `hurdle.png`: what stands across the end of Fenn's path (`CART`), when he is up there and when he
  isn't. The hurdle is also at the foot of his own steps (`u`), behind his bench at the port.

## Into the Hushwood

Past the steps the towpath climbs over the headland's shoulder and goes back in under the trees
(`WOODS_START`): the same woods as at the west end, the path's stone and mud turning back into dirt.
`boundary.png` stands either side of the way in (`Y`), an old stone cut HUSHWOOD, WALK QUIET.
Stepping onto the way on (`>`, the east edge) goes into the Hushwood (`hushwood.py`,
`assets/hushwood/ART.md`); coming back out sets the party down two steps in (`FROM_HUSHWOOD`).
