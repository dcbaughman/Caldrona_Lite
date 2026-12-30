# The Drovers' Road

The High Order's courier road over the tops, west of the Sunrest fields. `drovers_map.py` is the map, one character a
tile, with the towers, the puzzles and the chests; `prepare_drovers.py` paints this folder from it in about 8 seconds
(`prepare_drovers.py props` for the small pictures alone, 3 seconds). Run it again after changing the map.
`test_drovers.py` walks every tile of it, checks that the mirrors have exactly one answer, and plays it through.

The country is the fields' own grass gone to moor: heather, bent and gorse over it, the mine's rock for its cliffs, and
the valley a long way down past the last wall, with cloud heaped against the foot of every cliff, so that no edge of the rock is a straight line (`bank`). The pines by the way
in stand one by one at the edge of their wood, with the ridge going on behind them. Nothing is ringed in black.

- `ground.png`, `water-<0..5>.png`: the whole road at native size, and the falls and the stream in the gorge over it.
- `floor.png`, `pines.txt`: the same without its pines, and where each of them stands. The game grows them there by rule and
  the wind moves them (`living_trees.py`, `MOOR_PINE`): not the fields' green ones but the moor's own, grey-green, slate and
  bleached, on silver trunks, thin, and grown away from the wind. Its grass and heather run in under the first of them.
  `ground.png` still has them painted, for a computer that can't draw them living. All come out of the painter together.
- `tower-first|bridge|last.png`, 88 x 114: the three roost-towers, their feet at the bottom. They are five tiles wide so that the door is
  over the middle one, and round the way Windehus's mill is (`prepare_round.py`: rows, floors and eaves that bow toward whoever looks).
  The rock behind each stands back in a hollow (`hollow` in the painter). `lantern-<n>.png` goes over the top of one: its lamp, in four flames. `cage.png` is First Roost's, at the bottom of its chain.
- `winch*.png`, `leaf-<0..4>.png`: the winch, and the drawbridge from standing up to lying down.
- `waystone-<1..3>.png`, `bell-<small|middle|great>*.png`: the couriers' stones, each with the bell it is about under a horn somebody took a chisel to
  (`prepare_drovers_gate.scratched_horn`, which is on the gate and the towers too), and the bells.
- `mirror-rise|fall*.png`: a turning mirror standing "/" or "\\", dark and lit. `mirror-first*.png` doesn't turn.
  `beam-across`, `beam-down` (8 px of light, laid end to end), `beam-up` (up the pass from Bridge Roost), `glint`.
- `fence*.png`, `cart*.png`, `chain.png`, `zed-<n>.png`, `fire*.png`: the Dregs' camp, asleep and after.
- `sleeper-*.png`: who is asleep in it: Pim, Midge and Ragwort (`sleeper-drover`). These and `drover-dragged.png` are people, so 2 screen px a dot, not 3.
- `drover-dragged.png`: how he leaves. All of these are `prepare_dregs.lying`: a man's own head turned on its side, and a body or a blanket.
- `gate/`: the old gate out of the fields (`prepare_drovers_gate.py`).

People here are 2 screen px a dot, as everywhere, and birds 3, as in the pen. A bird with somebody on her is put
together at both (`riding.compose`).

`prepare_drovers_faces.py` exports the 128×128 dialogue faces from `assets/portraits/road-cast.png`.
The top row holds Burr, Tick and Ragwort. The bottom row holds Pim, Midge and Cobb.
The first three also have 22×22 battle icons.

`prepare_dregs.py` supplies the heads for the five Dregs, including the sleepers. `prepare_drovers_cast.py` draws the
Gorse Hornet, adds the ice mane and the ram's bell to the field creatures, and puts Ragwort on Admiral.
The Ramoa still use the original mount art under `assets/mounts/sheep-bird/`.
