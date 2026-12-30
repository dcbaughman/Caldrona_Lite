"""A fallen chapel in the Sunrest fields, just south of the west road, and what stands of the old city
round it: a statue and a dry fountain on its plaza, the columns that lined its avenue down to the
woods, and a column or two left on the river's far bank. The paving is in old_city.py.

Every piece is a 32×32 picture in ``assets/ruins`` standing on the 16 px field grid. A piece hides
the row behind it but blocks only the row it stands on, so the party walks behind a column or in
front of it.
"""
from bisect import bisect_right

TILE = 16
SIZE = 32
TAG = "field_ruins"

# {piece: (shift in px that sets its base on the tile, tiles it blocks from there)}
PIECES = {
    "column-broken": (-6, 1), "column-capital": (-6, 1), "column-fallen": (0, 2),
    "wall-arch": (0, 2), "wall-low": (0, 2),
    "shrub": (0, 2), "wildflowers": (0, 2), "sapling": (-8, 1),
    "statue": (-8, 1), "basin": (0, 2),
}
# (piece, column, row it stands on). The back wall faces the road; the nave opens south and east.
LAYOUT = (
    ("shrub", 14, 21), ("wall-arch", 16, 21), ("wall-low", 18, 21), ("sapling", 22, 21),
    ("column-capital", 16, 24), ("column-broken", 20, 24), ("wildflowers", 22, 25),
    ("wildflowers", 13, 26), ("column-broken", 16, 27), ("column-fallen", 19, 27),
    ("shrub", 22, 28),
    # The plaza east of the chapel, and the avenue's columns, two by two down to the woods.
    ("statue", 25, 21), ("basin", 25, 24),
    ("column-capital", 28, 21), ("column-broken", 33, 21),
    ("column-broken", 28, 29), ("column-capital", 33, 29),
    ("column-broken", 28, 32), ("column-capital", 33, 32),
    # A riverside court off the end of the avenue. Its eastern wall has fallen into the grass.
    ("column-broken", 33, 35), ("wall-arch", 35, 35), ("wall-low", 37, 35),
    ("sapling", 40, 35), ("column-capital", 30, 38), ("column-fallen", 39, 38),
    ("column-broken", 33, 41), ("wildflowers", 35, 41), ("column-capital", 38, 41),
    # The far bank, where the river cut the city in two.
    ("column-broken", 8, 30), ("column-fallen", 5, 31),
)
BLOCKED = {(x + i, y) for name, x, y in LAYOUT for i in range(PIECES[name][1])}


class FieldRuins:
    def __init__(self, app, assets, scale, photo):
        """photo(path) loads a picture at screen scale."""
        self.app, self.scale = app, scale
        c = app.canvas
        self.images = {name: photo(assets / "ruins" / f"{name}.png") for name in PIECES}
        # Back to front: (foot y, left, top, canvas item).
        self.pieces = [
            ((y + 1) * TILE, x * TILE + PIECES[name][0], (y + 1) * TILE - SIZE,
             c.create_image(0, 0, image=self.images[name], anchor="nw", state="hidden", tags=TAG))
            for name, x, y in sorted(LAYOUT, key=lambda piece: (piece[2], piece[1]))]
        self.feet = [piece[0] for piece in self.pieces]
        c.tag_lower(TAG, app.player_item)

    def render(self, camera):
        """Run after the cave's own props, which lift the party to the top of the canvas."""
        a, c, s = self.app, self.app.canvas, self.scale
        visible = a.outdoors and not a.in_town
        c.itemconfigure(TAG, state="normal" if visible else "hidden")
        if not visible:
            return
        cx, cy = camera
        for _, left, top, item in self.pieces:
            c.coords(item, (left - cx) * s, (top - cy) * s)
        # Slot each walker just below the first piece standing in front of it, back to front, so
        # a follower beside the leader keeps the order the field code gave it.
        walkers = [(y, item) for _, y, item in a.field_walkers]
        for y, item in sorted(walkers, key=lambda walker: walker[0]):
            index = bisect_right(self.feet, y + TILE / 2)
            if index < len(self.pieces):
                c.tag_lower(item, self.pieces[index][3])
            else:
                c.tag_raise(item, self.pieces[-1][3])
