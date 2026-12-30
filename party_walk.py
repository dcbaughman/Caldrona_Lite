"""Keep the field party on the leader's last walkable tiles."""

DIRECTIONS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}


FIGHTERS = 3                    # how many fight at once. Everybody else aboard walks along, resting


def field_order(roster, preferred):
    """Everybody aboard, in the order they walk: the leader, the others who fight, then whoever is resting."""
    active = [member for member in roster if member.get("active", True)]
    if not active:
        return roster[:1]
    standing = [member for member in active if member["hp"] > 0]
    leader = next((member for member in standing if member["name"] == preferred), (standing or active)[0])
    return [leader, *(member for member in active if member is not leader),
            *(member for member in roster if not member.get("active", True))]


def facing(source, target, default):
    dx, dy = target[0] - source[0], target[1] - source[1]
    if abs(dx) > abs(dy):
        return "right" if dx > 0 else "left"
    if dy:
        return "down" if dy > 0 else "up"
    return default


class PartyTrail:
    """One slot per actor, ordered from the leader back to the last follower.

    path is where the leader has been, newest first, and back is how far along it each of them is. On foot everybody
    is one tile behind the next. Birds want more room than that: with a gap of two, whoever is too close stands till
    the one ahead is far enough off, and nobody is ever set down on a tile somebody ahead has just taken."""

    LONGEST = 24

    def __init__(self, tile_size):
        self.tile_size = tile_size
        self.area = None
        self.positions = []
        self.path, self.back = [], []

    def sample(self, point, direction, count, area, walkable, gap=1):
        old = self.positions
        if area == self.area and len(old) == count and count:
            x, y = old[0][:2]
            distance = abs(point[0] - x) + abs(point[1] - y)
            if distance == 0:
                return old[1:]
            if distance == self.tile_size and (point[0] == x or point[1] == y):
                self._trace()
                self.path = [tuple(point), *self.path[:max(self.LONGEST, self.back[-1] + 1)]]
                back = [0]
                for was in self.back[1:]:
                    closest, still = back[-1] + gap, was + 1
                    if gap > 1:
                        taken = {self.path[b] for b in back}
                        closest = max(closest, still - gap)
                        closest = next((b for b in range(closest, still + 1) if self.path[b] not in taken), closest)
                    back.append(min(still, closest))
                self.back = back
                trail = [(point[0], point[1], direction)]
                for previous, b in zip(old[1:], back[1:]):
                    trail.append((*self.path[b], facing(previous, self.path[b], previous[2])))
                self.positions = trail
                return trail[1:]

        # On a load, room change, or recruitment, place the line on nearby
        # floor. Prefer the tile behind the leader, even at a dead end.
        self.area = area
        self.positions = [(*point, direction)]
        used = {point}
        dx, dy = DIRECTIONS[direction]
        for _ in range(count - 1):
            x, y, _ = self.positions[-1]
            for ox, oy in ((-dx, -dy), (-dy, dx), (dy, -dx), (dx, dy)):
                neighbor = (x + ox*self.tile_size, y + oy*self.tile_size)
                if neighbor not in used and walkable(*neighbor):
                    self.positions.append((*neighbor, facing(neighbor, (x, y), direction)))
                    used.add(neighbor)
                    break
            else:
                # A single-tile entrance can form the rest of the line as it moves.
                self.positions.append((x, y, direction))
        self._trace()
        if gap > 1:
            self.place(*self.drawn_out(gap, walkable))
        return self.positions[1:]

    def _trace(self):
        """Take the line as it stands for the way they came, if a scene has moved anybody."""
        spots = [tuple(spot[:2]) for spot in self.positions]
        if len(self.back) == len(spots) and all(b < len(self.path) and self.path[b] == spot for b, spot in zip(self.back, spots)):
            return
        self.path, self.back = [], []
        for spot in spots:
            if self.path:                               # two tiles on: there is one between
                (x, y), size = self.path[-1], self.tile_size
                if abs(spot[0] - x) + abs(spot[1] - y) == 2 * size:
                    self.path.append((x + (spot[0] - x) / 2, spot[1]) if spot[1] == y else (x, y + (spot[1] - y) / 2) if spot[0] == x else (spot[0], y))
            self.back.append(len(self.path))
            self.path.append(spot)

    def way_back(self, length, walkable):
        """This many tiles in a row from the leader's: the way they came, without its loops, as far as it can be gone on
        from over whatever floor there is. Fewer if there is no room for that anywhere."""
        self._trace()
        size, way = self.tile_size, []
        for tile in self.path:
            if tile in way:
                del way[way.index(tile) + 1:]
            elif way and (abs(tile[0] - way[-1][0]) + abs(tile[1] - way[-1][1]) != size or not walkable(*tile)):
                break
            else:
                way.append(tile)
        del way[length:]
        longest = way
        for kept in range(len(way), 0, -1):
            if len(longest) == length:
                break
            other = [*way[:kept], *self._further(way[:kept], length - kept, walkable)]
            longest = max(longest, other, key=len)
        return longest

    def _further(self, way, more, walkable):
        """This many tiles on from the end of the way, or as far as there is room for, and straight on where it can be."""
        size, (x, y) = self.tile_size, way[-1]
        ahead = ((x - way[-2][0]) / size, (y - way[-2][1]) / size) if len(way) > 1 else tuple(-d for d in DIRECTIONS[self.positions[0][2]])
        before, line, last = {way[-1]: None}, [(way[-1], 0, ahead)], way[-1]
        for tile, steps, (dx, dy) in line:
            last = tile
            if steps == more:
                break
            for ox, oy in ((dx, dy), (-dy, dx), (dy, -dx), (-dx, -dy)):
                on = tile[0] + ox * size, tile[1] + oy * size
                if on not in before and on not in way and walkable(*on):
                    before[on] = tile
                    line.append((on, steps + 1, (ox, oy)))
        out = [last]
        while before[out[-1]] is not None:
            out.append(before[out[-1]])
        return out[-2::-1]

    def drawn_out(self, gap, walkable):
        """(path, back) with everybody this many tiles behind the next, or as far as there is room for."""
        behind = len(self.positions) - 1
        path = self.way_back(gap * behind + 1, walkable)
        room = len(path) - 1
        return path, [min(k * gap, round(k * room / behind) if room < gap * behind else room) for k in range(behind + 1)]

    def spots(self, path, back):
        """[(x, y, facing)] for a (path, back), everybody turned to the one ahead."""
        way = self.positions[0][2]
        return [(*path[b], facing(path[b], path[b - 1], way) if b else way) for b in back]

    def place(self, path, back):
        self.positions, self.path, self.back = self.spots(path, back), list(path), list(back)
