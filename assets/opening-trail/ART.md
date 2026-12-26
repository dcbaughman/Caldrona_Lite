# Opening trail: the mountain's foot

`prepare_opening_trail.py` draws these from the same rock, moss and timber as the fields' mountain
(`prepare_mountain.py`), so both sides of the ridge look like one place. Run it again after changing
the trail's layout.

- `cliff.png`: the face across the top of the trail scene, rows 2-4, with the dig's mouth (a timbered
  adit with two more sets of shoring going back into the dark), the two shoulders of rock that come
  forward at either end, an ore cart, stacked pit props, shale at the foot and trodden earth in front
  of the mouth. It is 2 px wider than the scene on each side so the rumble can shake it.
- `portal-front.png`: the mouth's front timbers and a shade over its opening, drawn over the people so
  Temur walks in under the lintel and fades into the dark.
- `shale.png`: five chips of shale the mouth sheds in the rumble.

`opening_trail.UNDER_FACE` lists the tiles the face stands on. The party walks on none of them, and
every one of them is drawn solid, so there are no invisible walls. Change both together.
Any of these can be replaced by hand-drawn art of the same size.

`ground.png` is the meadow and the trail for the whole screen, 320 x 180, from `prepare_meadow.py`.
