"""A corner of the Sunrest fields to try living trees in: the edge of the pine wood, where the river runs out through it.

    python tree_lab.py

The trees are the game's own (field_grass.py), so what is changed there shows here. Nothing here is saved.

    arrows   walk          W     the wind: a breeze, a gale, nearly still
    TAB      the painted pines, to compare
    F        how fast it is being drawn                       ESC   leave
"""

from field_grass import available, fields
from grass_lab import Lab
from river import RIVER
from woods import BLOCKED, FIELD_SIZE

FIELD = 20, 17, *FIELD_SIZE                             # the south-east of the fields, in tiles: left, top, right, bottom


class TreeLab(Lab):
    TITLE, NEW, OLD = "Living trees: a test", "living trees", "the painted pines"
    FIELD, START = FIELD, (47, 30)

    def goes(self, x, y):
        return FIELD[0] <= x < FIELD[2] and FIELD[1] < y < FIELD[3] and (x, y) not in BLOCKED and (x, y) not in RIVER

    def country(self):
        return fields()

    def lamps_at(self):
        return ()

    def _compare(self):
        """Both are the same meadow in the same wind; only the trees change."""
        self.showing_today = not self.showing_today
        self.meadow = fields(still=True) if self.showing_today else self.country()
        self.layer.turn(self.meadow)
        self.adrift.clear()


if __name__ == "__main__":
    if not available():
        raise SystemExit("The test wood draws straight through Windows, so it only runs there for now.")
    TreeLab().run()
