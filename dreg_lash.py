"""The Lookout's red clasp flashes, the lash cracks, then the toad strikes.

Coordinates are in the same 960 x 540 space as the battle canvas. Enemy
formations can be mirrored and the handler need not be the first enemy.
"""
from math import pi, sin
from enemy_motion import DREG_CONTACT, DREG_STRIKE, STRIKE_FPS
import frog_motion

TAG = "dreg_lash"
CRACK, HIT, LAND = .22, .39, .60
RECOIL = DREG_STRIKE.index(6) / STRIKE_FPS

def toad_pose(elapsed):
    """A forced breath, red eye on release and a quick recovery."""
    if elapsed < 0 or elapsed >= LAND:
        return 0
    if elapsed <= CRACK:
        return min(7, int(36*elapsed))
    if elapsed < .27:
        return 10
    if elapsed < .47:
        return frog_motion.DRIVEN
    if elapsed < .53:
        return 13
    return 2


def hop(elapsed):
    if not CRACK < elapsed < LAND:
        return 0, 0
    t = ((elapsed-CRACK)/(HIT-CRACK) if elapsed < HIT
         else (LAND-elapsed)/(LAND-HIT))
    return 2*round(22*t), -2*round(8*sin(t*pi*.65))


def draw(canvas, scene_tag, elapsed, handler, toad=None, zoom=1):
    canvas.delete(TAG)
    canvas.delete("garnet_sparks")
    if toad is not None and CRACK <= elapsed < LAND:
        t = (elapsed-CRACK)/(LAND-CRACK)
        for i in range(14):
            angle = i*pi/7
            x = toad[0]+2*zoom*round((17+9*t)*sin(angle))
            y = toad[1]+2*zoom*round((11+6*t)*sin(angle+pi/2)-10*t)
            r = zoom*(2 if t < .5 else 1)
            canvas.create_rectangle(x-r, y-r, x+r, y+r, outline="",
                                    fill=("#ff8d68" if i%3 == 0 else "#fa143d"),
                                    tags=(scene_tag, "garnet_sparks"))
    if not 0 <= elapsed < HIT:
        return
    tags = scene_tag, TAG
    hx, hy = handler

    def rect(x, y, w, h, color):
        canvas.create_rectangle(x-w*zoom, y-h*zoom, x+w*zoom, y+h*zoom,
                                fill=color, outline="", tags=tags)

    def spark(x, y, size):
        for radius, color in ((size, "#910f39"), (size-2, "#fc3437"), (2, "#ffdfad")):
            for w, h in ((radius, 1), (1, radius)):
                rect(x, y, w, h, color)

    if toad is None:
        # A normal melee attack cracks the whip straight ahead.
        tx, ty = hx+94*zoom, hy+6*zoom
    else:
        tx, ty = toad[0]-6*zoom, toad[1]-12*zoom
        if elapsed < CRACK:
            spark(hx-6*zoom, hy+4*zoom, 6 if elapsed < .10 else 10)
    if DREG_CONTACT <= elapsed < RECOIL:
        # Pay out from the extended grip. Arc clear of the hood even if
        # the toad occupies the back column of the formation.
        reach = min(1, (elapsed-DREG_CONTACT)/.04, (RECOIL-elapsed)/.04)
        x, y = hx+26*zoom, hy-2*zoom
        points = []
        for step in range(17):
            t = reach*step/16
            arc = sin(pi*t) * zoom * (16 + 22*(1-reach))
            if tx < hx:
                arc *= 2 if ty <= hy else -2
            grid = 2*zoom
            points.extend((grid*round((x + (tx-x)*t + abs(arc)*.5)/grid),
                           grid*round((y + (ty-y)*t - arc)/grid)))
        for ink, width in (("#211522", 5), ("#eb8832", 2)):
            canvas.create_line(*points, fill=ink, width=width*zoom, tags=tags)
    if toad is not None and CRACK-.015 <= elapsed < HIT:
        spark(tx, ty, 10 if elapsed < .29 else 6)

