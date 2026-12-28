"""Fit every field character inside a tile, keeping the source art on an integer pixel grid."""
import tkinter as tk

HEIGHT = 24
PHASES = 8
TILE_PIXELS = 48                    # 16 map pixels at 3x
SPRITE_SCALE = TILE_PIXELS // HEIGHT
# A planted boot shifts two source pixels per drawing. Change feet three times
# per tile at 2x, continuing the eight drawings across consecutive tiles.
BEATS_PER_TILE = TILE_PIXELS // (2 * SPRITE_SCALE)
# The party glides one tile per footfall, the same .135 seconds a tile however smooth the screen is.
STEP_BEATS = PHASES // 2
STEP_SECONDS = .135


def walk_frame(beat):
    """Column zero is rest. Enter the loop on a passing foot, two beats before contact."""
    return 1 + (beat + 2) % PHASES


class Stride:
    """One step to the next tile, alternating legs on held input. Whoever is stepping counts as being on
    the new tile from the first moment; only the drawing travels, from where it stood (start)."""

    def __init__(self, now, first_beat=0, start=(), seconds=STEP_SECONDS, reach=1):
        self.started, self.seconds = now, seconds
        self.reach = reach                      # how many tiles anybody can cover in it
        self.first_beat = first_beat
        self.start = tuple(start)
        self.beat = 0
        self.progress = 0.0

    @property
    def frame(self):
        return walk_frame(self.first_beat + self.beat)

    @property
    def next_beat(self):
        return (self.first_beat + STEP_BEATS) % PHASES

    def advance(self, now):
        elapsed = max(0, now - self.started)
        self.beat = min(STEP_BEATS, int(elapsed * STEP_BEATS / self.seconds + 1e-8))
        self.progress = min(1.0, elapsed / self.seconds + 1e-8)

    def between(self, place, goal, tile, unit):
        """Where to draw whoever stands this far back in the line, on the way to goal: on the screen's own
        pixels (unit of them to one of goal's), so nothing round them shivers. Somebody who has just been
        put in line, further off than that, doesn't fly there."""
        if place >= len(self.start):
            return goal
        origin = self.start[place]
        if max(abs(p - q) for p, q in zip(origin, goal)) > tile * self.reach:
            return goal
        return tuple(round((p + (q - p) * self.progress) * unit) / unit for p, q in zip(origin, goal))

    def next_start(self, now):
        """When a step straight after this one began: on the dot, so held walking keeps an even pace."""
        due = self.started + self.seconds
        return due if 0 <= now - due < self.seconds / 2 else now


def stand(root, sprite):
    """Bottom-align the boots, then enlarge the entire cell without filtering or cropping."""
    width = sprite.width()
    boots = next((y for y in range(sprite.height() - 1, -1, -1)
                  if any(not sprite.transparency_get(x, y) for x in range(width))), sprite.height() - 1)
    picture = tk.PhotoImage(master=root, width=width, height=HEIGHT)
    picture.tk.call(picture, "copy", sprite, "-from", 0, 0, width, boots + 1, "-to", 0, HEIGHT - 1 - boots)
    return picture.zoom(SPRITE_SCALE)


def stand_behind(canvas, people, props):
    """Put people and the things standing about in order of their feet, so whoever is north of an egg or a cart
    goes behind it. people are anchored at their middle, props at their foot. Only what is out of order moves,
    and only relative to the rest, so whatever lies over or under them all stays there."""
    half = TILE_PIXELS / 2 * getattr(canvas, "scale_units", 12) / 12
    seen = set()
    feet = []
    for items, drop in ((people, half), (props, 0)):
        for item in items:
            if item not in seen and canvas.itemcget(item, "state") != "hidden":
                seen.add(item)
                feet.append((canvas.coords(item)[1] + drop, drop == 0, item))
    feet.sort(key=lambda f: f[:2])
    place = {item: n for n, item in enumerate(canvas.find_all())}
    top = None
    for _, _, item in feet:
        if top is not None and place[item] < place[top]:
            canvas.tag_raise(item, top)
            place = {other: n for n, other in enumerate(canvas.find_all())}
        top = item


def stack(canvas, items, wide=16, tall=HEIGHT):
    """Draw whoever stands further south over the people behind them. Only a pair that overlaps and is
    the wrong way round moves, so scenery already slotted between two people stays between them.
    wide, tall: the most room one of them takes up, in their own dots."""
    scale = SPRITE_SCALE * getattr(canvas, "scale_units", 12) / 12
    people = sorted((y, x, item) for item in set(items) if canvas.itemcget(item, "state") != "hidden"
                    for x, y in (canvas.coords(item),))
    order = None
    for front, (y, x, item) in enumerate(people):
        for behind_y, behind_x, behind in people[:front]:
            if behind_y == y or abs(x - behind_x) >= wide * scale or y - behind_y >= tall * scale:
                continue
            order = order or canvas.find_all()
            if order.index(item) < order.index(behind):
                canvas.tag_raise(item, behind)
                order = None
