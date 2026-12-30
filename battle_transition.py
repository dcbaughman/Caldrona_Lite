"""Shutter transition used when entering and leaving battles."""

TRANSITION_SECONDS = 0.45


class BattleTransition:
    """A twelve-strip shutter, updated by the normal game tick."""

    TAG = "battle_transition"

    def __init__(self, canvas):
        self.canvas = canvas
        self.items = []

    def start(self, now):
        self.started = now
        self.canvas.delete(self.TAG)
        self.items = [self.canvas.create_rectangle(0, y * 45, 0, (y + 1) * 45,
                      fill="#08090c", outline="", tags=self.TAG) for y in range(12)]

    def update(self, now):
        progress = min(1.0, (now - self.started) / TRANSITION_SECONDS)
        edge = int(960 * progress)
        for i, item in enumerate(self.items):
            left, right = (0, edge) if i % 2 == 0 else (960 - edge, 960)
            self.canvas.coords(item, left, i * 45, right, (i + 1) * 45)
        self.canvas.tag_raise(self.TAG)
        return progress

    def close(self):
        self.canvas.delete(self.TAG)