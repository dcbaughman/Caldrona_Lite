"""What the Drover throws about: his rope, somebody else's birds, and a cart wheel.

The moves are cues in enemy_skill_fx.py, drawn from the left to the right of the battle's 960 x 540 the same as the rest. What
stays on the field between turns is here too (draw): the rope while it has hold of somebody, the birds while they bunch up,
and the wheel while he has it over his head. So is the moment Admiral has had enough of him (UNSEATED).
"""
from math import cos, pi, sin
from pathlib import Path
import tkinter as tk

TAG = "drover_fx"
ART = Path(__file__).resolve().parent / "assets" / "battle"
MOUNTED, AFOOT = "drover.png", "drover-afoot.png"
ROPE = ("#211522", "#a8601f", "#e8a04c")
DUST = ("#8d7850", "#b8a272", "#dccb9c")
NOTE = ("#241a30", "#ffe594")
HAND = 10, -22                                              # from the middle of him, up on Admiral or not
WAIST = 8                                                    # and of whoever the rope is round
STANDS = 262, 206                                            # his middle, up on Admiral
LANDS = 292, 262                                             # and where he gets to his feet without him
UNSEATED = 2.5
# Where the birds bunch up, at the back of him: (x, how low their feet are).
BUNCH = ((34, 226), (92, 214), (20, 310), (112, 304))
# And how they come through: (how far behind the first, how low their feet are).
CHARGE = ((0, 262), (90, 318), (150, 218), (260, 298), (330, 240), (440, 316), (470, 214))
BIRD_FEET = 60                                               # px under the middle of a running bird
RUN_FPS = 13


def photos(master, cache, name, count, flip=False):
    """An atlas from assets/battle, cut up at the battle's own two pixels to a dot."""
    key = "drover", name, flip
    if key not in cache:
        sheet = tk.PhotoImage(master=master, file=str(ART / f"{name}.png"))
        wide, frames = sheet.width() // count, []
        for i in range(count):
            frame = tk.PhotoImage(master=master, width=wide * 2, height=sheet.height() * 2)
            frame.tk.call(frame, "copy", sheet, "-from", i * wide, 0, (i + 1) * wide, sheet.height(), "-zoom", 2)
            if flip:
                frame = frame.subsample(-1, 1)
            frames.append(frame)
        cache[key] = frames
    return cache[key]


def snap(v):
    return 2 * round(v / 2)


def rope(canvas, tags, start, end, sag=0.0, slack=0.0):
    """A rope from one point to another, hanging by this much in the middle, on the two-pixel grid."""
    (x0, y0), (x1, y1) = start, end
    points = []
    for i in range(21):
        t = i / 20
        points += (snap(x0 + (x1 - x0) * t), snap(y0 + (y1 - y0) * t + sin(pi * t) * sag + sin(t * 19) * slack))
    for ink, wide in ((ROPE[0], 6), (ROPE[1], 4), (ROPE[2], 2)):
        canvas.create_line(*points, fill=ink, width=wide, tags=tags)


def loop(canvas, tags, at, wide, tall):
    """The end of it, round something, or on its way to be."""
    points = [snap(v) for i in range(25) for v in (at[0] + wide * cos(i * pi / 12), at[1] + tall * sin(i * pi / 12))]
    for ink, width in ((ROPE[0], 6), (ROPE[1], 4), (ROPE[2], 2)):
        canvas.create_line(*points, fill=ink, width=width, tags=tags)


def puff(canvas, tags, x, y, age):
    """A foot's worth of dust, age 0 to 1."""
    if not 0 <= age < 1:
        return
    y -= 18 * age
    for i, ink in enumerate(DUST[:2 if age > .5 else 3]):
        r = (12 - 4 * i) * (1 - age * .7)
        canvas.create_rectangle(snap(x - r), snap(y - r * .6 - i * 2), snap(x + r), snap(y + r * .6 - i * 2), fill=ink, outline="", tags=tags)


def music(canvas, tags, x, y, size=1):
    for dx, dy, w, h in ((0, 0, 8, 6), (6, -16, 2, 18), (8, -16, 6, 4)):
        canvas.create_rectangle(snap(x + dx - 2), snap(y + dy - 2), snap(x + dx + w * size + 2), snap(y + dy + h * size + 2), fill=NOTE[0], outline="", tags=tags)
    for dx, dy, w, h in ((0, 0, 8, 6), (6, -16, 2, 18), (8, -16, 6, 4)):
        canvas.create_rectangle(snap(x + dx), snap(y + dy), snap(x + dx + w * size), snap(y + dy + h * size), fill=NOTE[1], outline="", tags=tags)


def hand(at):
    return at[0] + HAND[0], at[1] + HAND[1]


def waist(at):
    return at[0], at[1] + WAIST


# --- the moves: each is told how far it is to the blow (a.w), and then how far past it (a.r) ---------------------------------
def long_lash(a):
    src, dst = hand(a.caster), a.targets[0]
    if not a.landed:
        if a.w < .6:                                         # back over his shoulder
            k = a.w / .6
            rope(a.canvas, a.tags, src, (src[0] - 96 * k, src[1] - 34 * k), sag=-40 * k)
        else:
            k = (a.w - .6) / .4
            rope(a.canvas, a.tags, src, (src[0] + (dst[0] - src[0]) * k, src[1] + (dst[1] - src[1]) * k), sag=-90 * (1 - k * .8))
        return
    if a.r < .3:
        rope(a.canvas, a.tags, src, dst, sag=-14 + 60 * a.r, slack=26 * a.r)
        for i in range(8):
            angle, r = i * pi / 4 + .3, 14 + 90 * a.r
            a.line((dst, (dst[0] + r * cos(angle), dst[1] + r * sin(angle)))[0:2], a.white if i % 2 else a.light, 2)
    elif a.r < .75:
        k = (a.r - .3) / .45
        rope(a.canvas, a.tags, src, (dst[0] + (src[0] - dst[0]) * k, dst[1] + (src[1] + 60 - dst[1]) * k), sag=50 * (1 - k), slack=10)
    a.pixel_burst(dst, a.r, 84, 16, gravity=22, seed=311)


def lasso(a):
    """Round, and round, and out; and it comes down over somebody, and is pulled tight."""
    src, dst = hand(a.caster), waist(a.targets[0])
    if not a.landed and a.w < .62:
        turn = a.w * 34
        end = src[0] + 8 + 44 * cos(turn), src[1] - 44 + 9 * sin(turn)
        rope(a.canvas, a.tags, src, end, sag=0)
        loop(a.canvas, a.tags, end, 28, 9)
    elif not a.landed:
        k = (a.w - .62) / .38
        end = src[0] + (dst[0] - src[0]) * k, src[1] - 44 + (dst[1] - 46 - src[1] + 44) * k - 70 * sin(pi * k)
        rope(a.canvas, a.tags, src, end, sag=34, slack=5)
        loop(a.canvas, a.tags, end, 32, 11)
    else:
        k = min(1.0, a.r / .4)
        at = dst[0], dst[1] - 46 * (1 - k)
        rope(a.canvas, a.tags, src, at, sag=40 * (1 - k) + 2)
        loop(a.canvas, a.tags, at, 32 - 12 * k, 11 - 5 * k)
        if k == 1:
            for x in (-26, 26):
                a.line(((dst[0] + x, dst[1] - 10), (dst[0] + x * 1.5, dst[1] - 16)), a.white, 2)


def dragged(elapsed, cue):
    """How far along the ground whoever is on the rope has been pulled, in px."""
    hit = elapsed - cue.contact_ms / 1000
    if hit < 0:
        return 0
    k = min(1.0, hit / .18)
    back = max(0.0, min(1.0, (hit - .34) / .3))
    return round(84 * (k * (2 - k)) * (1 - back))


def haul(a):
    src, dst = hand(a.caster), waist(a.targets[0])
    if not a.landed:
        rope(a.canvas, a.tags, src, dst, sag=2, slack=3 * sin(a.w * 60))
        loop(a.canvas, a.tags, dst, 20, 6)
        return
    x = dst[0] - 84 * min(1.0, a.r * 3) * (1 - max(0.0, a.r - .55) / .45)
    if a.r < .5:
        rope(a.canvas, a.tags, src, (x, dst[1]), sag=1)
        loop(a.canvas, a.tags, (x, dst[1]), 20, 6)
    for i in range(6):
        puff(a.canvas, a.tags, dst[0] - i * 15, dst[1] + 26, a.r * 1.7 - i * .1)
    a.pixel_burst((x, dst[1]), a.r, 92, 18, gravity=26, seed=317)


def loose_rope(a):
    """He heaves, and there's nobody on the other end."""
    src = hand(a.caster)
    k = min(1.0, a.w * .6 + a.r)
    rope(a.canvas, a.tags, src, (src[0] + 190 * (1 - k) + 12, src[1] + 66), sag=26, slack=12)
    for i in range(3):
        puff(a.canvas, a.tags, a.caster[0] - 40 - i * 16, a.caster[1] + 74, a.r * 1.4 - i * .12)


def _bird(a, x, feet, when, flip=False, name="drover-birds", first=0, count=4):
    frames = photos(a.canvas, a.textures, name, count, flip)
    a.canvas.create_image(snap(x), snap(feet - BIRD_FEET + 4), image=frames[first + int(when) % (count - first)], tags=a.tags)


def round_up(a):
    """A whistle through his teeth, and they come up behind him."""
    x, y = a.caster
    p = a.w * .5 + a.r * .5
    for i in range(3):
        k = p * 1.8 - i * .25
        if 0 < k < 1:
            music(a.canvas, a.tags, x - 20 - 70 * k, y - 80 - 26 * sin(k * 3) - i * 6)
    for i, (bx, feet) in enumerate(sorted(BUNCH, key=lambda spot: spot[1])):
        k = max(0.0, min(1.0, p * 1.7 - .3 - i * .1))
        if k:
            _bird(a, -80 + (bx + 80) * k, feet, p * 22 + i if k < 1 else 3)
            if k < 1:
                puff(a.canvas, a.tags, -110 + (bx + 80) * k, feet, (p * 9 + i * .4) % 1)


def bunched(canvas, tags, cache, now):
    """The birds, while they wait for the word."""
    frames = photos(canvas, cache, "drover-birds", 4)
    for i, (x, feet) in enumerate(sorted(BUNCH, key=lambda spot: spot[1])):
        beat = now * 5 + i * .7
        canvas.create_image(snap(x + 3 * sin(beat * 1.3)), snap(feet - BIRD_FEET + 4 - 3 * abs(sin(beat))), image=frames[int(beat) % 2 * 3], tags=tags)
        puff(canvas, tags, x - 30, feet, (beat * .4) % 1)


def stampede(a):
    """All of them, all the way across."""
    k = a.w * .5 if not a.landed else .5 + a.r * .72
    for i, (behind, feet) in enumerate(sorted(CHARGE, key=lambda bird: bird[1])):
        x = -120 - behind + k * 1720
        if -110 < x < 1080:
            for n in range(4):
                puff(a.canvas, a.tags, x - 66 - n * 34, feet - 2, .2 + n * .2)
            _bird(a, x, feet, k * 26 + i * 1.7)
    if a.landed:
        for n, dst in enumerate(a.targets):
            a.pixel_burst(dst, a.r, 96, 14, gravity=24, seed=331 + n * 7)


def scattered(a):
    """They think better of it, and go off to look at the grass."""
    k = a.w * .4 + a.r * .6
    for i, (x, feet) in enumerate(sorted(BUNCH, key=lambda spot: spot[1])):
        gone = max(0.0, k * 1.6 - i * .1)
        at = x - 260 * gone * gone
        if at > -90:
            _bird(a, at, feet, k * 24 + i, flip=True)
            puff(a.canvas, a.tags, at + 60, feet, (k * 7 + i * .3) % 1)


def whistle(a):
    """A long one, and a short one. Nobody comes."""
    x, y = a.caster
    p = a.w * .4 + a.r * .6
    for i in range(3):
        k = p * 2.2 - i * .3
        if 0 < k < 1:
            music(a.canvas, a.tags, x + 14 + 56 * k, y - 40 - 40 * k)
    if p > .72:                                              # three dots, and no more
        for i in range(3):
            if p > .72 + i * .07:
                for r, ink in ((5, NOTE[0]), (3, "#ffffff")):
                    a.canvas.create_rectangle(snap(x - 14 + i * 16 - r), snap(y - 56 - r), snap(x - 14 + i * 16 + r), snap(y - 56 + r), fill=ink, outline="", tags=a.tags)


def wrench_off(a):
    """The cart is out of the picture to his left. Its wheel isn't, for long."""
    p = a.w * .5 + a.r * .5
    x, y = a.caster
    k = min(1.0, p * 1.5)
    frames = photos(a.canvas, a.textures, "drover-wheel", 4)
    a.canvas.create_image(snap(x - 180 * (1 - k) ** 2), snap(y + 24 - 80 * k), image=frames[int(p * 12) % 4 if k < 1 else 0], tags=a.tags)


def held_wheel(canvas, tags, cache, at, now):
    frames = photos(canvas, cache, "drover-wheel", 4)
    canvas.create_image(snap(at[0]), snap(at[1] - 56 + 2 * sin(now * 9)), image=frames[0], tags=tags)


def cart_wheel(a):
    """It bounces twice, goes through all of them, and carries on."""
    frames = photos(a.canvas, a.textures, "drover-wheel", 4)
    x0, y0 = a.caster[0], a.caster[1] - 56
    if not a.landed:
        k = a.w
        x, y = x0 + (700 - x0) * k, y0 + (286 - y0) * min(1.0, k * 2.4) - 46 * abs(sin(k * pi * 2.4)) * (k > .4)
    else:
        k = min(1.0, a.r * 1.6)
        x, y = 700 + 340 * k, 286 - 150 * k - 30 * sin(k * pi)
    for n in range(3):
        puff(a.canvas, a.tags, x - 34 - 26 * n, min(312, y + 28), .25 + n * .22)
    if x < 1010:
        a.canvas.create_image(snap(x), snap(y), image=frames[int(x / 22) % 4], tags=a.tags)
    if a.landed:
        for n, dst in enumerate(a.targets):
            a.pixel_burst(dst, a.r, 104, 16, gravity=26, seed=347 + n * 5)


def trip_rope(a):
    """A Rustler's rope, along the grass and round an ankle."""
    src, dst = hand(a.caster), (a.targets[0][0], a.targets[0][1] + 28)
    k = min(1.0, a.w * 1.1) if not a.landed else 1 - max(0.0, a.r - .4) / .6
    end = src[0] + (dst[0] - src[0]) * k, src[1] + 50 + (dst[1] - src[1] - 50) * k
    rope(a.canvas, a.tags, src, end, sag=44 * (1 - k * .7), slack=7 * (1 - a.r))
    if a.landed:
        loop(a.canvas, a.tags, end, 16, 5)
        a.pixel_burst(dst, a.r, 66, 12, gravity=18, seed=353)
        for x in (-18, 18):
            puff(a.canvas, a.tags, dst[0] + x, dst[1], a.r * 1.4)


# --- between the moves --------------------------------------------------------------------------------------------------------------
def pose(m, action_elapsed, now):
    """Which of his pictures he is in: an index into his atlas, or None for whatever he would be doing anyway."""
    skill = m.enemy_skill if action_elapsed is not None else None
    if m.stage == 1:
        if skill in (m.LONG_LASH, m.LASSO):
            return 3 if action_elapsed < (.26 if skill is m.LONG_LASH else .5) else 4 if action_elapsed < .9 else 0
        if skill in (m.HAUL, m.SLIPPED, m.SCATTERED):
            return 5 if .12 < action_elapsed < .5 else 4
        if skill is m.ROUND_UP or skill is m.STAMPEDE:
            return 5 if int(action_elapsed * 4) % 2 == 0 else 6
        if m.roped is not None:
            return 4
        if m.massed:
            return 5 if int(now * 2.5) % 3 == 0 else 3
        return None
    if skill in (m.WHISTLE, m.WRENCH):
        return 4
    if skill is None and (m.wheel or m.roped is not None):
        return 4 if m.wheel else 5
    return None


def draw(scene, now):
    """Whatever stays on the field between turns."""
    c, m = scene.canvas, scene.model
    c.delete(TAG)
    if not m.health[0] or m.outcome or scene.phase in ("result", "unseated"):
        return
    dx, dy = scene._camera_offset
    x, y = scene.enemy_positions[0]
    at, tags = (x + dx, y + dy), (scene.TAG, TAG)
    acting = m.enemy_skill if scene.phase == "enemy_action" else None
    cache = scene.enemy_skill_fx.textures
    if m.massed and acting is not m.ROUND_UP:
        bunched(c, tags, cache, now)
        c.tag_lower(TAG, scene.enemy_items[0])
    if m.wheel and acting is not m.WRENCH:
        held_wheel(c, tags, cache, at, now)
    if m.roped is not None and acting is not m.LASSO:
        px, py = waist(scene._party_position(m.roped))
        rope(c, tags, hand(at), (px + dx, py + dy), sag=6 + 4 * sin(now * 3))
        loop(c, tags, (px + dx, py + dy), 20, 6)
    c.tag_raise("battle_ui")


def unseated(scene, now):
    """Admiral goes up on his toes, and the Drover goes on without him. True once he has got up again."""
    c, t = scene.canvas, now - scene.phase_at
    c.delete(TAG)
    tags = scene.TAG, TAG
    cache = scene.enemy_skill_fx.textures
    item = scene.enemy_items[0]
    (x0, y0), (x1, y1) = STANDS, LANDS
    if t < .55:                                              # up, and up again
        c.itemconfigure(item, image=scene.enemy_frames[MOUNTED][5 if int(t * 9) % 2 == 0 else 0])
        c.coords(item, x0 + (2 if int(t * 30) % 2 else -2), y0)
        return False
    k = min(1.0, (t - .55) / .55)                            # over his head, and down
    tumbling = scene.enemy_frames[AFOOT]
    c.itemconfigure(item, image=tumbling[(3, 6, 4, 7)[int(t * 14) % 4] if k < 1 else 6 if t < 1.8 else 0], state="normal")
    c.coords(item, snap(x0 - 20 + (x1 - x0 + 20) * k), snap(y0 - 46 + (y1 - y0 + 46) * k * k - 60 * sin(pi * k)) + (12 if k == 1 and t < 1.45 else 0))
    if k == 1:
        for i in range(4):
            puff(c, tags, x1 - 36 + i * 24, y1 + 30, (t - 1.1) * 2 - i * .08)
    if t < .95:
        c.create_image(x0, y0 + 24, image=photos(c, cache, "drover-admiral", 5)[0], tags=tags)
    else:                                                    # and Admiral is off home
        gone = (t - .95) / 1.1
        x = x0 - 520 * gone * (.4 + .6 * gone)
        if x > -100:
            frames = photos(c, cache, "drover-admiral", 5, flip=True)
            c.create_image(snap(x), y0 + 24, image=frames[1 + int(t * RUN_FPS) % 4], tags=tags)
            for n in range(3):
                puff(c, tags, x + 60 + n * 26, y0 + 86, .25 + n * .2)
    c.tag_raise("battle_ui")
    return t >= UNSEATED
