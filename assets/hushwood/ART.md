# The Hushwood

The forbidden forest upriver of the towpath, past the boundary stones. The map is `hushwood.py`;
`prepare_hushwood.py` paints this folder from it (about 10 s). Run it again after changing the map.
`test_hushwood.py` checks the way is one piece and plays the visit through.

It is painted with the towpath's own woods (`prepare_towpath`, `prepare_woods`): the same pines and
alders, roof of needles and woods path, tile by tile, then graded down by how much light reaches
each kind of ground (`LIGHT`): the canopy toward black and blue-green, the path damp and dark, the
glade and the ward-post's clearing the only places with any sky, shafts of it slanting through. A
cold mist lies along the near bank.

- `ground.png`: the whole wood at native size (1440 x 384), opaque.
- `water-0.png` .. `-5.png`: the river, darker than on the towpath, its current running west.
- `boundary.png`: the inner boundary stones at the threshold (the towpath's own picture).
- `ward-post.png`: the High Order's ward-post, carved rings down a dark post, an iron cup at the top
  holding a glass sphere cracked straight through. Stands in the scorched ground (`z`).
- `log.png`: the fallen trunk in the glade, mossy on top, a little lamp carved in its bark.
- `skiff.png`: Seren's ivory skiff on the bank, a blue bead on its prow, its side stove in.
- `thorns-0.png` .. `-4.png`: the black thorn across the path at the east end, one row each, laid
  down the two columns of `x`; a dull red glint deep in the knots. The path goes on past them (`d`).

- `night-ridge.png`, `lamp-amber-0.png` .. `-2.png`, `lamp-green-0.png` .. `-2.png` and `chip-glow.png`
  are `prepare_night_ridge.py`'s: the end of Retri's ridge across the river after dark (320 x 180, the
  whole view, its bottom third behind the dialogue), the trail lamps and Ena's green one on it, and
  the red of the Call Stone's chip. The game hangs the lamps where `POSTS` and `GREEN_WALK` say; keep
  `LAMP_POSTS` and `GREEN_WALK` in `hushwood.py` the same.

If `assets/audio/hushwood.mp3` exists it plays in here; until then the caves' travelling theme does.

## Opening the way on

The thorns are where the next stretch upriver starts. To open them, mark the `x` tiles and the `d`
tiles past them as path (`,`), run `python prepare_hushwood.py`, and give the east edge somewhere to
go, the way the towpath's `>` hands the party to this wood.

## Seren

Seren's own art is made by `prepare_seren.py` from Retri's Seer sheets, so every pose, layer and
swing track already lines up: crimson hair, trimmed smooth and let fall long, and the High Order's
ivory in place of the Seer's blue. Placeholder art. Hand-drawn sheets can replace any of these at the
same size: `field-cast/seren.png` (and `-seer`), `battle/party-profiles/seren-seer.png`,
`seren-unbound.png` and `seren-poses.png`, `battle/sword-layers/seren-seer.png` and `seren.png`,
`battle/equipment-layers/seren-seer.png` and `seren.png`, `battle/player-motion/seren-seer.png` and
`seren-unbound.png`. Her portrait, `portraits/cast/seren.png` with its `-64` and `-22`, was
generated in the cast's style from her concept painting (`portraits/seren-concept.png`) and is
finished by `prepare_party_portraits.py` (see `assets/party-art-notes.md`). Both dress her in a green
cloak, which the placeholder sheets don't yet.

The ground changes without regard to the tiles: `share()` in `prepare_hushwood.py` blends each kind of ground
from the middles of the nearest four tiles and noise decides the line, so the moss creeps over the path, the
scorch burns out as far as it reached and the shore wanders (`wetness`). Water is never painted on a tile the
party can stand on. The sunbeams fade out over two tiles and the mist follows the shore (`shore_line`).
