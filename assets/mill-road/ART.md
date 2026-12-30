# The Mill Road

The country between the Sunrest fields and Windehus. `mill_road_map.py` is the map, one character a tile;
`prepare_mill_road.py` paints this folder from it in about half a minute (`props` for what stands on it, `foes` for its
animals, a few seconds each). Run it again after changing the map. `test_mill_road.py` walks every tile of it and plays it.

It is laid square on the fields' north edge, 49 tiles in from the left, so the meadow, the road and the river run on from one
to the other. The mountain is on the right hand the whole way: Retri's home is the far side of it. Nothing is ringed in black.

- `ground.png`, `water-<0..5>.png`: the whole country at native size, and the river with its falls over it.
- `floor.png`, `pines.txt`: the same without its pines, and where each of them stands. The game grows them there by rule and
  the wind moves them (`living_trees.py`), as round the fields (`assets/woods/ART.md`). `ground.png` still has them painted,
  for a computer that can't draw them living. All three come out of the painter together.
- `lamp.png`, `lamp-<0..5>.png`: a road lamp, dark, and in six flames. `lamp-light.png` is the light it throws on the ground.
  `lamp-blue-<0..5>.png` and `lamp-light-blue.png` are the same off the beacon: gold is one that somebody has filled.
- `print-<way>.png`: one of Harrow's feet, going up, left, down or right. They are laid along `mill_road_map.HIS_WAY`.
- `beacon.png`, `beacon-lit.png`, `beacon-light.png`: the beacon without its stone, with it, and the light of that.
- `stair-gate-<0..3>.png`: the gate at the foot of the old stair, from shut to open.
- `watchtower.png`: its door is 26 px from the left, over the middle of the tile the path comes to. It and the beacon are round the way
  Windehus's mill is (`prepare_round.py`), and the mountain stands back from it (`stand_back` in the painter).
- `cart-mended.png`, `wagon-bare.png`: Cobb's cart with its wheel back, and the lost one without it.
- `wagon.png`, `cart.png`, `west-gate.png`, `signpost.png`, `haystack.png`, `crate*.png` and the rest: what stands about.
- `harrow-asleep-<0, 1>.png`: Harrow round the stone, breathing, with daisies on him. `harrow-warm-<0, 1>.png`: Harrow by the lit beacon.
- `beast-<animal>.png`: an animal waiting on the road: four beats of it facing right, and the same facing left. Harrow's is
  him trotting down to the beacon, and is drawn three to a dot where the others are two.
- The river is painted clear. The game turns it brown itself while the well is foul (`field_grass.MURK`).
- `python prepare_mill_road.py sounds` makes `assets/audio/lamp-<0..9>.wav` and `beacon-wakes.wav`: ten notes going up, which
  have Velakanta's five bells among them. `assets/items/accessories/lamplighters_glass.png` comes out with the props.

Cobb's field poses come from `prepare_field_cast.py`. His portrait is in the bottom right of
`assets/portraits/road-cast.png`, exported by `prepare_drovers_faces.py`.

## Standing in

These are recolors, so that the road can be played. They are waiting for pictures of their own. Put one in under the same
name and take the old one out of `prepare_mill_road.py`, so that nobody paints over it.

| Who | Pictures | Now |
| --- | --- | --- |
| Harrow, the beast in the hollow | `assets/battle/harrow.png`, `harrow-prowl.png`, `assets/portraits/cast/harrow-22.png`, and the four `harrow-*` and `beast-harrow.png` here | The Ashmane Wolf in grey |
| Thistle and Chaff Hornet, Sorrel Wolf, Hedge Howler, Bracken and Millstone Ram | `assets/battle/<name>.png` and its strip, `assets/portraits/cast/<name>-22.png`, `beast-<name>.png` here | The fields' hornet, wolf and ram |
