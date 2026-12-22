"""Red Stone pulses and crew signals for the Cooperage battle."""
from math import cos, pi, sin

TAG = "vetch_signal"
SURGE_SECONDS = 1.45
ORDER_SECONDS = 1.2


def stone_frames(frames, stage):
    """Tint copies on the native two-pixel grid, leaving ink and transparent pixels intact."""
    result = []
    for frame in frames:
        image = frame.copy()
        for y in range(0, frame.height(), 2):
            for x in range(0, frame.width(), 2):
                if frame.transparency_get(x, y):
                    continue
                r, g, b = frame.get(x, y)
                if max(r, g, b) < 60:
                    continue
                # Keep the cloak folds and blade glints legible through the red.
                light = (3*r + 5*g + 2*b) // 10
                red = min(255, (r * (2-stage) + (light * 3 // 2 + 18) * stage) // 2)
                green = (g * (2-stage) + max(10, light-110) * stage) // 2
                blue = (b * (2-stage) + (14 + light // 5) * stage) // 2
                image.put(f"#{red:02x}{green:02x}{blue:02x}", to=(x, y, x+2, y+2))
        result.append(image)
    return tuple(result)


def draw(scene, now):
    c, m = scene.canvas, scene.model
    c.delete(TAG)
    if not m.health[0] or m.outcome:
        return
    tags = scene.TAG, TAG
    elapsed = now - scene.glow_started
    dx, dy = scene._camera_offset
    x, y = scene.enemy_positions[0]
    x, y = x + dx, y + dy

    def pixel(px, py, color, r=1):
        c.create_rectangle(px-r, py-r, px+r, py+r, outline="", fill=color, tags=tags)

    def jewel(px, py, color):
        for i, ink in enumerate(("#35132b", color, "#fff3bd")):
            r = 6 - i * 2
            for j in range(-r+1, r, 2):
                w = r - abs(j) + 1
                c.create_rectangle(px-w, py+j-1, px+w, py+j+1, fill=ink, outline="", tags=tags)

    if m.order:
        hand, mark = m.order
        hx, hy = scene.enemy_positions[hand]
        px, py = scene._party_position(mark)
        bounce = 2 * round(sin(elapsed * 7))
        jewel(hx + dx, hy + dy - 33 + bounce, "#f69433")
        jewel(px + dx, py + dy - 36 + bounce, "#f69433")
        if scene.phase == "enemy_action" and m.effect == "order":
            t = (now - scene.phase_at) / ORDER_SECONDS
            for i in range(6):
                f = 1.6*t - i*.047
                if 0 < f < 1:
                    pixel(x + 2*round((hx+dx-x)*f/2), y + 2*round((hy+dy-y-34)*f/2 - 12*sin(pi*f)),
                          "#ffe594" if i < 2 else "#e57934", 2 if i == 0 else 1)

    stage = scene.vetch_stage
    if not stage:
        return
    if stage == 2 and scene.phase in ("command", "target", "ally_target"):
        px, py = scene._party_position(m.weakest())
        jewel(px, py-36, "#f41c3a")
    for i in range(4 * stage):
        t = (elapsed * (.65 + i%3*.12) + i*.37) % 1
        side = 1 if i%2 else -1
        pixel(x + side*2*round(9 + 2*sin(pi*t*2 + i)), y + 20 - 2*int(t*24),
              "#ffbb70" if t < .24 else "#f32d49", 2 if t < .52 else 1)
    if scene.phase == "stone_surge":
        t = min(1, (now - scene.phase_at)/SURGE_SECONDS)
        for i in range(16):
            a = i*pi/8 + t
            radius = round(6 + 17*t)
            pixel(x + 2*round(radius*cos(a)), y + 2*round(radius*sin(a)),
                  "#ffb378" if i%3 == 0 else "#ff2135", 2 if t < .6 else 1)
        jewel(x, y - 32, "#ff2242")
