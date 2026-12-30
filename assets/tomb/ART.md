# The Keepers' Tomb

Cut into the mountain above the towpath, in at the front on the keepers' ledge (`../towpath/ART.md`). The map is `tomb_map.py`:
the rooms and halls as boxes of floor, the four seals, the teaching stones, the niches and murals
on the walls, the lamps and the chests. `prepare_tomb.py` paints this folder from it (about 35 s);
run it again after changing the map. `test_tomb.py` checks every seal can be solved with glyphs
taught before it, and plays the tomb through.

Built the same tile-by-tile way as the Spillway, the Old Waterway and the caves: the floor seen
from above, laid in 16 px flagstones; each north wall's face two rows tall (a cornice, a frieze of
small cut marks, three courses of ashlar); the tops of the walls a pale coping, then black. The
stone is a pale limestone gone grey in the dark, lit by the keepers' blue lamps; daylight comes up
the stair from the ledge, into the mourners' room.

- `ground.png`: the whole tomb at native size (960 x 1760), every seal open. Cut into the walls:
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

## The keepers' door

`prepare_tomb.py` paints the room in front of it (the slate line in the floor and the places worn in front of it, the
benches, the two murals either side), the bearer's walk past it (the groove, the two tracks worn either side of that, the empty
plinth at the first turn) and `wall-0.png` .. `-4.png`, the porch's south wall over the mouth of the walk, shut (0) to nearly
drawn apart (4), over `tomb_map.WALL_BOX`. Shut, it is the tomb painted as though no hall had ever been dug there, and the box
takes in all of the hall that can be seen from the porch, so there is nothing left to see (a test checks both). `prepare_tomb_door.py` makes the rest, from `ground.png`, so run it after that one (add
`pictures` to leave the sounds as they are):

- `dark-0.png` .. `-5.png`: the porch as it lights, 320 x 180, laid over the view `tomb_map.WOKEN_VIEW`: one spark, then more
  of the lamps in `tomb_map.WAKING` each time.
- `gloom.png`: the passage as the front room sees it before that.
- `pool-0.png` .. `-2.png`: what little they can see round them in the walk, coming up as their eyes get used to it. 104 x 92,
  black all round its edge, and four black rectangles go round it. Keep it small: at full screen it is what the hall costs to
  draw. `flare-door-0.png` .. `-2.png` and `flare-crook-0.png` ..
  `-2.png` are the same with a light in Retri's hand, at either place he tries one (`tomb_map.FLARES`): catching, held up, and
  going out. They are cut to the ground under them, so the rock past the walls stays black.
- `stands.png`: who stands in the alcove till the lamps are lit. It is `../battle/pallbearer.png` at half its size, under dust.
- `gold-0.png` .. `-5.png`: the light off the word on the wall, coming in under their feet the first time.
- `circuit-0.png` .. `-3.png`: the light running round the groove in the porch's floor.
- `bind-0.png` .. `-6.png`: the word across the wall catching from one end (0-2), then breathing (3-6). Gold, because it is
  Ancient. The old hand is written down a stone, so along a wall it lies on its side.
- `bowl.png`, `fenn-lantern.png`, `fenn-glow.png`, and `../towpath/fenns-slate.png`, which he leaves at the port.
- `../audio/tomb-strike`, `-pinched`, `-bump`, `-feet`, `-gutter`, `-catch`, `-wakes`, `-wall` and `-binds.wav`, in the
  order they are heard, and `tomb-door.wav`, when the wall opens. `tomb-spirit.mp3` is the user's own sound
  (TombSpirit): what they hear in the dark of the porch, before the first lamp.

`assets/audio/damp-concrete-walls.mp3` plays in here, and on down into Velakanta.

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
