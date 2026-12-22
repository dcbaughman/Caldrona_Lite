"""Drain Toad animation beats and pixel effects shared by battle and Enemy Moves."""
from math import pi, sin

SPRITE = "waterway-frog.png"
TAG = "frog_attack"
FPS = 18
DRIVEN = 15
VENOM = {5: 16, 6: 17, 7: 18, 10: 19, 11: 20, 12: 21}
# Small intake, slow release, a quick blink and a pause. Attacks use the full sac.
BREATH = (0, 1, 1, 2, 2, 3, 3, 3, 3, 2, 2, 2, 1, 1, 8, 9, 8, 1, 0, 0, 0, 0, 0, 0)
STRIKE = (1, 2, 3, 4, 5, 6, 7, 7, 7, 10, 11, 12, 12, 12, 12, 12, 12, 13, 14, 2, 1, 0)
RELEASE, HIT, RETURN, END = (n/FPS for n in (11, 13, 15, 17))
DURATION = len(STRIKE) / FPS


def travel(elapsed):
    # Weight goes back, then the hind legs thrust and the body settles.
    if elapsed < 0 or elapsed >= DURATION:
        return 0, 0
    if elapsed < 9/FPS:
        return -2*min(3, int(elapsed*9)), 0
    t = (elapsed-9/FPS)/(20/FPS-9/FPS)
    if t >= 1:
        return 0, 0
    return 2*round(18*sin(pi*t)-3*(1-t)), -2*round(6*sin(pi*t))


def draw(canvas, scene_tag, age, center, target, *, spit=False, miss=False, zoom=1, driven=False):
    """The tongue is anchored to pose 12. Quantize the arc to the art grid."""
    canvas.delete(TAG)
    if not RELEASE <= age < (END if driven else END + .15):
        return
    tags = (scene_tag, TAG)
    unit = 2*zoom
    x, y = center[0]+17*unit, center[1]+8*unit
    tx, ty = target
    if miss:
        ty -= 40*zoom

    def pixel(cx, cy, half_w, half_h, color):
        canvas.create_rectangle(cx-half_w*zoom, cy-half_h*zoom, cx+half_w*zoom, cy+half_h*zoom,
                                fill=color, outline="", tags=tags)

    # A tongue flick is local to the jaw. Only the venom projectile crosses the field.
    reach_scale = 1 if spit else min(.62, 78*zoom / max(1, abs(tx-x), abs(ty-y)))

    def arc(t):
        fall = -52 if spit else 18
        return (unit*round((x+(tx-x)*t*reach_scale)/unit),
                unit*round((y+(ty-y)*t*reach_scale + fall*zoom*sin(pi*t))/unit))

    if spit and age < HIT:
        t = (age-RELEASE)/(HIT-RELEASE)
        for i, r in ((2, 3), (1, 5), (0, 9)):
            sx, sy = arc(max(0, t-.095*i))
            for w, h, color in ((r+2, r//2, "#162023"), (r, r-1, "#162023"),
                                (r//2, r+1, "#162023"), (r, r//2, "#6ca62d"),
                                (r-2, r-2, "#91bc21"), (r//2, r-1, "#91bc21")):
                pixel(sx, sy, w, h, color)
            pixel(sx-zoom, sy-2*zoom, max(1, r-4), max(1, r//2), "#d6ee48")
            pixel(sx+zoom, sy-3*zoom, 2, 1, "#fffbe7")
    elif not spit and age < END:
        recoil = HIT if driven else RETURN
        reach = min(1, (age-RELEASE)/(HIT-RELEASE), (END-age)/(END-recoil))
        points = [arc(reach*i/32) for i in range(33)]
        for width, dy, color in ((10, 0, "#1b1122"), (6, 0, "#ae3453"),
                                 (4, -1, "#f06276"), (2, -2, "#ffb68a")):
            coords = [v for px, py in points for v in (px, py+dy*zoom)]
            canvas.create_line(*coords, fill=color, width=width*zoom, tags=tags)
        sx, sy = points[-1]
        for w, h, color in ((12, 4, "#1b1122"), (9, 7, "#1b1122"), (5, 9, "#1b1122"),
                            (10, 3, "#ab2846"), (7, 5, "#ab2846"), (4, 7, "#cd3652"),
                            (6, 4, "#f26072"), (3, 6, "#f26072")):
            pixel(sx, sy, w, h, color)
        pixel(sx+2*zoom, sy-3*zoom, 3, 1, "#ffdfb2")

    if age >= HIT and not miss:
        # Droplets separate on impact. The normal poison effect also plays for Foul Spit.
        t = (age-HIT)/(.15+END-HIT)
        color = "#dcf847" if spit else "#ffc487"
        if t < .30:
            for w, h in ((2, 15), (13, 2)):
                pixel(tx, ty, w, h, "#fff6cf")
        for dx, dy in ((-26, -32), (14, -42), (28, -15), (15, 10), (-18, 4)):
            sx = tx+unit*round(dx*t/2)
            sy = ty+unit*round((dy*t+24*t*t)/2)
            pixel(sx, sy, 2, 3 if t < .6 else 1, color)
