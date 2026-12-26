# The Keepers' Tomb

Cut into the bluff above the towpath, up the steps to the keepers' door. The map is `tomb_map.py`:
the rooms and halls as boxes of floor, the four seals, the teaching stones, the niches and murals
on the walls, the lamps and the chests. `prepare_tomb.py` paints this folder from it (about 35 s);
run it again after changing the map. `test_tomb.py` checks every seal can be solved with glyphs
taught before it, and plays the tomb through.

Built the same tile-by-tile way as the Spillway, the Old Waterway and the caves: the floor seen
from above, laid in 16 px flagstones; each north wall's face two rows tall (a cornice, a frieze of
small cut marks, three courses of ashlar); the tops of the walls a pale coping, then black. The
stone is a pale limestone gone grey in the dark, lit by the keepers' blue lamps; daylight comes up
the stair from the towpath.

- `ground.png`: the whole tomb at native size (960 x 1152), every seal open. Cut into the walls:
  - the keepers' niches in the gallery (an urn in each, a name plate under it; the last has a dead
    blue Call Stone), and the struck niche, its name plate cut away;
  - the murals, low relief in a recessed panel: the singers' ring and the mountain lying down
    (the gallery), the keepers carrying tablets with an enchanter (the scriptorium), the Long
    Night (the hall of the waking), the law and the keeper they turned from (the singers' hall),
    and the Red Night in four panels (the undercroft). The law panel cuts its three glyphs;
  - racks of verse tablets in the scriptorium, the lamps' iron cups, and the sealed river door
    in Odra's vault, cut with two glyphs no stone in here teaches.
  On the floors: the porch's medallion, the gallery's runner of dark slate, the singers' ring
  (a polished floor inside, a worn band with footmarks where they stood), the undercroft's old
  stained flags, chips of stone in the scriptorium and the struck niche, cracks and fallen
  stones in the hall of the waking, and brass rings round Odra in her vault.
- `seal-<key>-0.png` .. `-4.png`: each seal shut (0), then its slab parting from the blue seam
  outward (1-4). Laid over the seal's gap, `prepare_tomb.patch_box(key)`, until it opens. Shut, a
  seal is a carved slab between pilasters with a row of empty sockets, one for each glyph it wants.
- `seal-river-0.png` .. `-4.png`: that door's two leaves folding back, as wide as the stair, on the stair to the sunken city, for the
  River Key. Painted by `prepare_city.py`, over `ground.png`, so run it again after `prepare_tomb.py`.
- `lamp-0.png` .. `-3.png`: a keepers' lamp's blue flame, 32 x 32, hung over the floor tiles in
  `tomb_map.LAMPS`.
- `stone-<word>.png`, `stone-<word>-rubbed.png`: the teaching stones, 26 x 54, one word cut down
  each in Selvar (the stroke data in `prepare_lower_workings`); blue in the cut once rubbed.
- `pillar.png`, `sarcophagus.png` (Odra, carved on her lid), `tablet.png` (a half-cut verse on a
  trestle, the chisel still in the groove).
- `socket-2.png` .. `socket-4.png`: the seal puzzle's close-up of a door with that many sockets.
- `glyph-<word>.png`, `glyph-<word>-lit.png`: a word as the puzzle shows it in a socket, cut dark,
  or answering in blue.

If `assets/audio/tomb.mp3` exists it plays in here; until then the caves' travelling theme does.

## The seals

Each seal fills a two-wide gap in a wall four rows deep. Its puzzle (`seal.py`) turns each socket
through the glyphs Retri has rubbed; pressing the seal lights every glyph that is right in the
right socket, and the seal parts once they all are. What each wants, and where it is written:

| Seal | Glyphs | Written |
|---|---|---|
| The Porch Seal | keep, song | over the door: who lies here |
| The Gallery Seal | song, Granina, sleep | the great mural either side of it |
| The Singers' Seal | never, cut, song | the law on the singers' hall's wall |
| The First Keeper's Seal | sleep, mountain, keep, song | Odra's niche, back in the gallery |

To change an answer, change `SEALS` in `tomb_map.py` (its answer must only use words some stone
before it teaches; the tests check) and run `prepare_tomb.py` so the slab has the right number
of sockets. To add a word, add it to `WORDS` and give it a stone in `STELES`; any word made of the
codex's signs can be cut.
