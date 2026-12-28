"""Tile-map layout for the first-floor cavern."""

from cave_story import ENTRY_SHOULDERS
from depths import DEN_FLOOR
from lower_workings import WORKINGS_FLOOR
from side_drift import DRIFT_PATH, DRIFT_ROOM

TILE = 16


class CavernInstance:
    """A fixed first-floor cave, built once and kept as a light tile map."""

    width, height = 84, 36

    def __init__(self) -> None:
        rooms = ((3, 3, 14, 13), (22, 2, 36, 15), (42, 5, 53, 18),
                 (5, 21, 23, 32), (29, 21, 48, 32), (64, 9, 77, 21))
        old_halls = (((13, 8), (25, 8)), ((34, 9), (45, 11)), ((10, 12), (11, 25)),
                     ((20, 26), (33, 26)), ((40, 16), (39, 25)))
        self.floor = set()
        for room in rooms:
            self._room(*room)
        for start, end in old_halls:
            self._hall(start, end, 3)
        self.legacy_floor = set(self.floor)
        self.floor = set()
        for room in rooms:
            self._room(*room)
        # A single backbone: entry -> lower workings -> upper seam -> boss forecourt.
        for start, end in (((10, 12), (11, 25)), ((20, 26), (33, 26)),
                           ((34, 22), (29, 14)), ((34, 9), (45, 11))):
            self._hall(start, end, 3)
        self.floor.add((28, 24))  # Clear the rock spur where the two workings meet.
        self._hall((47, 28), (55, 28), 3)
        # The old stair landing remains accessible as a survey nook, even on old saves.
        self._hall((12, 16), (14, 16), 1)
        self._room(15, 14, 20, 19)
        for start, end in zip(DRIFT_PATH, DRIFT_PATH[1:]):
            self._hall(start, end, 3)
        self._room(*DRIFT_ROOM)
        self.floor.difference_update(ENTRY_SHOULDERS)
        self.public_floor = self.floor.copy()
        # The drift passes above the Hollow. Light cannot spill between the two.
        self.hollow_floor = {(x, y) for x, y in self.public_floor if x >= 64 and y >= 9}
        self.excavation_floor = self.public_floor - self.hollow_floor
        self.floor.update(DEN_FLOOR)
        self.floor.update(WORKINGS_FLOOR)
        self.blocked = set()
        self.spawn = (8 * TILE + TILE / 2, 8 * TILE + TILE / 2)

    def _room(self, left: int, top: int, right: int, bottom: int) -> None:
        self.floor.update((x, y) for y in range(top, bottom) for x in range(left, right))

    def _hall(self, start: tuple[int, int], end: tuple[int, int], width: int) -> None:
        x, y = start
        ex, ey = end
        radius = width // 2
        while True:
            self.floor.update((x + dx, y + dy)
                              for dy in range(-radius, radius + 1)
                              for dx in range(-radius, radius + 1))
            if (x, y) == (ex, ey):
                return
            if x != ex:
                x += 1 if ex > x else -1
            elif y != ey:
                y += 1 if ey > y else -1

    def walkable(self, px: float, py: float) -> bool:
        return (int(px // TILE), int(py // TILE)) in self.floor and (int(px // TILE), int(py // TILE)) not in self.blocked
