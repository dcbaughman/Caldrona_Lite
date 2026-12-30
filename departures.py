"""Short, skippable exits on walkable tiles, after the story flags have advanced."""
from collections import deque
from time import monotonic

from field_actors import walk_frame, TILE_PIXELS

DIRECTIONS = {(1, 0): "right", (0, 1): "down", (-1, 0): "left", (0, -1): "up"}


def path_to_edge(start, camera, walkable, avoid):
    """Stop when the whole tile has left the logical 960 by 540 viewport."""
    queue = deque([[start]])
    seen = {start, avoid}
    while queue:
        path = queue.popleft()
        x, y = path[-1]
        sx, sy = (x*16-camera[0])*3, (y*16-camera[1])*3
        if sx >= 960 or sy >= 540 or sx <= -TILE_PIXELS or sy <= -TILE_PIXELS:
            return path
        for dx, dy in DIRECTIONS:
            tile = x+dx, y+dy
            if tile not in seen and walkable(tile):
                seen.add(tile)
                queue.append([*path, tile])
    return []


class Departure:
    def __init__(self, app, actors, walkable, *, seconds=.12):
        self.app, self.seconds = app, seconds
        self.origin = app._world_tile()
        self.walkers = []
        occupied = set()
        for name, start in actors:
            path = path_to_edge(start, app.world_camera, walkable, self.origin)
            if not path:
                path = path_to_edge(start, app.world_camera, walkable, None)
            if len(path) < 2:
                continue
            # Leave space when two paths merge in the gallery doorway.
            delay = len(self.walkers)
            while any((tile, delay+i) in occupied for i, tile in enumerate(path)):
                delay += 1
            occupied.update((tile, delay+i+j) for i, tile in enumerate(path) for j in (-1, 0, 1))
            item = app.canvas.create_image(0, 0, tags=("departure",))
            self.walkers.append((item, app._load_player(name), path, delay))
        app.keys.clear()
        app.held_direction = None
        app._departure = self
        self.start = monotonic()
        self.update(self.start)

    def close(self):
        self.app.canvas.delete("departure")
        self.app._departure = None

    def skip(self):
        consume = self.app._world_tile() == self.origin
        self.close()
        return consume

    def update(self, now):
        a = self.app
        if a._world_tile() != self.origin:
            self.close()
            return
        cx, cy = a.world_camera
        active = False
        for item, frames, path, delay in self.walkers:
            step = (now-self.start)/self.seconds - delay
            if step >= len(path)-1:
                a.canvas.itemconfigure(item, state="hidden")
                continue
            active = True
            i = max(0, int(step))
            x, y = path[i]
            dx, dy = path[i+1][0]-x, path[i+1][1]-y
            f = max(0, step-i)
            a.canvas.coords(item, round(((x+.5+dx*f)*16-cx)*3), round(((y+.5+dy*f)*16-cy)*3))
            frame = walk_frame(int(4*step)) if step > 0 else 0
            a.canvas.itemconfigure(item, image=frames[DIRECTIONS[dx, dy]][frame])
        if not active:
            self.close()

