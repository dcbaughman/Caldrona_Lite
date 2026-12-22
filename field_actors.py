"""Fit every field character inside a tile, keeping the source art on an integer pixel grid."""
import tkinter as tk

HEIGHT = 24
PHASES = 8
TILE_PIXELS = 48                    # 16 map pixels at 3x
SPRITE_SCALE = TILE_PIXELS // HEIGHT
# A planted boot shifts two source pixels per drawing. Change feet three times
# per tile at 2x, continuing the eight drawings across consecutive tiles.
BEATS_PER_TILE = TILE_PIXELS // (2 * SPRITE_SCALE)
# Direct input snaps one tile per footfall. Scripted walks still travel smoothly.
STEP_BEATS = PHASES // 2
STEP_SECONDS = .135


def walk_frame(beat):
    """Column zero is rest. Enter the loop on a passing foot, two beats before contact."""
    return 1 + (beat + 2) % PHASES


class Stride:
    """Animate a footfall on a fixed tile, alternating legs on held input."""

    def __init__(self, now, first_beat=0):
        self.started = now
        self.first_beat = first_beat
        self.beat = 0

    @property
    def frame(self):
        return walk_frame(self.first_beat + self.beat)

    @property
    def next_beat(self):
        return (self.first_beat + STEP_BEATS) % PHASES

    def advance(self, now):
        elapsed = max(0, now - self.started)
        self.beat = min(STEP_BEATS, int(elapsed * STEP_BEATS / STEP_SECONDS + 1e-8))


def stand(root, sprite):
    """Bottom-align the boots, then enlarge the entire cell without filtering or cropping."""
    width = sprite.width()
    boots = next((y for y in range(sprite.height() - 1, -1, -1)
                  if any(not sprite.transparency_get(x, y) for x in range(width))), sprite.height() - 1)
    picture = tk.PhotoImage(master=root, width=width, height=HEIGHT)
    picture.tk.call(picture, "copy", sprite, "-from", 0, 0, width, boots + 1, "-to", 0, HEIGHT - 1 - boots)
    return picture.zoom(SPRITE_SCALE)


def stack(canvas, items):
    """Draw whoever stands further south over the people behind them. Only a pair that overlaps and is
    the wrong way round moves, so scenery already slotted between two people stays between them."""
    scale = SPRITE_SCALE * getattr(canvas, "scale_units", 12) / 12
    people = sorted((y, x, item) for item in set(items) if canvas.itemcget(item, "state") != "hidden"
                    for x, y in (canvas.coords(item),))
    order = None
    for front, (y, x, item) in enumerate(people):
        for behind_y, behind_x, behind in people[:front]:
            if behind_y == y or abs(x - behind_x) >= 16 * scale or y - behind_y >= HEIGHT * scale:
                continue
            order = order or canvas.find_all()
            if order.index(item) < order.index(behind):
                canvas.tag_raise(item, behind)
                order = None
