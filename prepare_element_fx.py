"""Draw the battle animations of the nine elemental spells (research.ELEMENTAL) into assets/battle/fx/element_moves.

Each is drawn in its element's own colours, whatever stone its caster carries: 16 frames of 128x128, centred on the
target, with the ground at y=94. Hard edges only; the end thins out pixel by pixel, like the other moves.
Run this again after changing a drawing.
"""
import json
import math
from pathlib import Path

FX = Path(__file__).resolve().parent / "assets" / "battle" / "fx"
SIZE, FRAMES, GROUND = 128, 16, 94
HIT = 6                                      # the frame that lands
RAMPS = {                                    # core, light, middle, dark, deepest
    "fire": ("#fff6bd", "#ffc53a", "#f4682a", "#b5301f", "#5c1a1c"),
    "ice": ("#ffffff", "#d6f6ff", "#86dcf7", "#4b9cc8", "#2a5a8c"),
    "earth": ("#f4dcae", "#e0b272", "#ad7540", "#6f4627", "#40281a"),
    "wind": ("#ffffff", "#d2ffe6", "#62dba6", "#2f9a78", "#1d5c52"),
}


def ease(t, a, b):
    """0 before a, 1 after b, smooth between."""
    t = max(0.0, min(1.0, (t - a) / (b - a)))
    return t * t * (3 - 2 * t)


def flame(s, x, base, width, height, lean, phase, ramp):
    """A teardrop of fire standing on ``base``, brightest low in the middle."""
    for color, wide, tall in ((ramp[3], 1, 1), (ramp[2], .8, .86), (ramp[1], .52, .62), (ramp[0], .26, .36)):
        rows = int(height * tall)
        for row in range(rows):
            up = row / max(1, rows)
            half = width * wide * math.sin(math.pi * min(1, .28 + up * .72)) * (1 - up * .35)
            shift = lean * up * up + math.sin(phase + up * 5) * width * .22 * up
            left, right = round(x + shift - half), round(x + shift + half)
            if right > left:
                s.fill(color, (left, base - row, right - left, 1))


def shard(s, x, base, width, height, lean, ramp):
    """A spike of ice, lit from the left."""
    import pygame
    tip = x + lean, base - height
    pygame.draw.polygon(s, ramp[3], [(x - width, base), (x + width, base), tip])
    pygame.draw.polygon(s, ramp[2], [(x - width, base), (x + width // 3, base), tip])
    pygame.draw.polygon(s, ramp[1], [(x - width, base), (x - width // 3, base), tip])
    pygame.draw.line(s, ramp[0], (x - width, base), tip)


def flake(s, x, y, r, ramp):
    import pygame
    for dx, dy in ((1, 0), (0, 1), (.7, .7), (.7, -.7)):
        pygame.draw.line(s, ramp[2], (x - dx * r, y - dy * r), (x + dx * r, y + dy * r))
    s.fill(ramp[0], (x - 1, y - 1, 3, 3))


def block(s, x, top, width, height, ramp, chip):
    """A rough pillar of rock, from ``top`` down to the ground, its top broken off at a slant."""
    import pygame
    if height <= 3:
        return
    drop, foot = min(height - 2, 5 + chip % 5), GROUND
    left, right = (top, top + drop) if chip % 2 else (top + drop, top)
    ridge = x + width // 2 + chip % 5 - 2
    body = [(x, foot), (x, left), (ridge, top + drop // 3), (x + width, right), (x + width, foot)]
    pygame.draw.polygon(s, ramp[4], [(px + (1 if px > ridge else -1), py - 1) for px, py in body])
    pygame.draw.polygon(s, ramp[2], body)
    pygame.draw.polygon(s, ramp[3], [(ridge, top + drop // 3), (x + width, right), (x + width, foot), (ridge + 3, foot)])
    pygame.draw.line(s, ramp[1], (x, foot), (x, left))
    pygame.draw.line(s, ramp[0], (x, left), (ridge, top + drop // 3))
    pygame.draw.line(s, ramp[1], (ridge, top + drop // 3), (x + width, right))
    if height > 22:                                          # one long crack down the lit side
        pygame.draw.lines(s, ramp[4], False, [(x + 4, left + 8), (x + 7, left + 14), (x + 4, left + 20), (x + 6, min(foot, left + 29))])
    if height > 40:
        pygame.draw.line(s, ramp[4], (ridge + 4, top + 26), (x + width - 1, top + 31))


def clods(s, t, ramp, count, reach, seed=0):
    """Broken ground thrown up and falling back. t runs 0 to 1."""
    for k in range(count):
        side = (k + .5) / count * 2 - 1
        wild = (k * 37 + seed * 11) % 17
        x = 64 + side * reach * (.35 + t * (.6 + wild / 20))
        y = GROUND - math.sin(math.pi * min(1, t * (.85 + wild / 40))) * (12 + wild * 2.6)
        size = 2 + wild % 3
        s.fill(ramp[4], (round(x), round(y) + 1, size + 1, size))
        s.fill(ramp[1 + k % 3], (round(x), round(y), size, size))


def fox_fire(s, i, t, ramp):
    """Three foxlights circle in, and go up together."""
    for k in range(3):
        if i < HIT:
            angle, r = k * math.tau / 3 + t * 9, 44 * (1 - ease(t, 0, .38)) + 4
            flame(s, 64 + math.cos(angle) * r, round(72 + math.sin(angle) * r * .45), 5, 17, -6 * math.cos(angle), i + k, ramp)
        else:
            tall = 58 * (1 - ease(t, .55, 1.05)) + 6
            flame(s, 64 + (k - 1) * 17, GROUND, 11, tall * (1 if k == 1 else .72), (k - 1) * 9, i * 1.3 + k * 2, ramp)


def votive_flame(s, i, t, ramp):
    """A small light sinks to the ground, and stands up as one tall, still flame."""
    import pygame
    if i < HIT - 2:
        y = round(24 + (GROUND - 34) * ease(t, 0, .27))
        flame(s, 64, y + 8, 4, 14, 0, 0, ramp)
        for k in range(3):
            s.fill(ramp[1], (64 + (k - 1) * 4, y - 8 - k * 5, 1, 2))
        return
    grown = ease(t, .2, .42) * (1 - ease(t, .7, 1.02))
    pygame.draw.ellipse(s, ramp[2], (64 - 36 * grown, GROUND - 7 * grown, 72 * grown, 14 * grown), 1)
    pygame.draw.ellipse(s, ramp[1], (64 - 26 * grown, GROUND - 5 * grown, 52 * grown, 10 * grown), 1)
    flame(s, 64, GROUND, 15, 78 * grown, 0, i * .5, ramp)


def powder_flash(s, i, t, ramp):
    """A spark runs along the powder, and the powder goes up."""
    import pygame
    if i < HIT - 1:
        run = ease(t, 0, .32)
        points = [(20 + 44 * u, GROUND - 2 - math.sin(u * 7) * 5 - 22 * u * u) for u in (k / 24 for k in range(25))]
        for k, (x, y) in enumerate(points):
            if k / 24 >= run:
                s.fill(ramp[4], (round(x), round(y), 2, 2))
        x, y = points[min(24, int(run * 24))]
        for k in range(5):
            a = k * math.tau / 5 + i
            pygame.draw.line(s, ramp[1], (x, y), (x + math.cos(a) * 7, y + math.sin(a) * 7))
        s.fill(ramp[0], (round(x) - 1, round(y) - 1, 4, 4))
        return
    grow, gone = ease(t, .28, .46), ease(t, .5, 1)
    # Lumps of fire thrown out unevenly, each cooling from white to smoke: (which way, how far, how big, when).
    lumps = [(.2, 25, 13, .1), (1.1, 30, 10, .16), (1.9, 22, 14, .06), (2.7, 32, 10, .2), (3.5, 24, 15, .08), (4.2, 33, 11, .18),
             (4.9, 27, 13, .12), (5.7, 34, 9, .22), (.6, 11, 17, 0), (3.0, 9, 18, .02), (4.6, 12, 17, .04)]
    for layer, color in enumerate((ramp[4], ramp[3], ramp[2], ramp[1], ramp[0])):
        for way, far, big, late in lumps:
            heat = 1 - ease(t, .36 + late * .5 + (4 - layer) * .085, .56 + late * .5 + (4 - layer) * .1)
            r = (big - layer * 2.6 + (2 if layer < 2 else 0)) * grow * heat
            if r > .8:
                d = far * grow + 9 * gone
                pygame.draw.circle(s, color, (64 + math.cos(way) * d, 64 + math.sin(way) * d * .82 - 14 * gone), r)
    for k in range(13):
        a, far = k * 2.399, (18 + (k * 29) % 30) * ease(t, .3, .75) + 8
        x, y = 64 + math.cos(a) * far, 64 + math.sin(a) * far * .85 + 22 * gone * gone
        s.fill(ramp[k % 2], (round(x), round(y), 2 + k % 2, 2))


def hoarfrost(s, i, t, ramp):
    """Frost creeps over the ground, and stands up in spikes."""
    import pygame
    spread = ease(t, 0, .3)
    pygame.draw.ellipse(s, ramp[3], (64 - 42 * spread, GROUND - 8 * spread, 84 * spread + 1, 15 * spread + 1))
    pygame.draw.ellipse(s, ramp[2], (64 - 36 * spread, GROUND - 6 * spread, 72 * spread + 1, 11 * spread + 1))
    for order, (x, w, h, lean) in enumerate(((34, 5, 24, -9), (94, 5, 26, 9), (46, 7, 40, -6), (83, 7, 38, 7), (64, 10, 62, 0))):
        up = ease(t, .12 + order * .045, .24 + order * .045)
        if up > .05:
            shard(s, x, GROUND + (order // 2) * 2 - 1, round(w * up) + 1, h * up, lean * up, ramp)
    if i >= HIT:
        for k in range(8):
            a, r = k * math.tau / 8 + .2, 20 + 34 * ease(t, .38, 1)
            flake(s, round(64 + math.cos(a) * r), round(56 + math.sin(a) * r * .8), 3 if k % 2 else 2, ramp)


def winter_weft(s, i, t, ramp):
    """A net of cold thread is drawn tight across the target, and freezes where the threads cross."""
    import pygame
    tight, snap = ease(t, 0, .36), ease(t, .68, .94)
    middle, half, rise = (64, 58), 46, 40
    gap = 15 - 1.5 * tight
    inside = lambda x, y: abs(x - middle[0]) / half + abs(y - middle[1]) / rise
    for way in (1, -1):
        for k in range(-3, 4):
            shown = [(x, y) for x in range(18, 111) for y in [middle[1] + way * (x - middle[0]) * .8 + k * gap] if inside(x, y) <= 1.08]
            if way < 0:
                shown.reverse()
            shown = shown[round(len(shown) * snap * .5):round(len(shown) * (tight - snap * .5))]
            for x, y in shown:
                s.fill(ramp[4], (x, round(y) + 1, 1, 1))
            for x, y in shown:
                s.fill(ramp[1] if (x + i * 3) % 14 < 4 else ramp[2], (x, round(y), 1, 1))
    bloom = ease(t, .3, .46) * (1 - ease(t, .84, 1.05))
    if bloom > .1:
        for a in range(-2, 3):
            for b in range(-2, 3):
                x, y = middle[0] + (a + b) * gap / 1.6 , middle[1] + (a - b) * gap / 2
                if inside(x, y) < .95:
                    big = 9 if a == b == 0 else 5 if (a + b) % 2 == 0 else 3
                    flake(s, round(x), round(y + 14 * ease(t, .72, 1)), round(big * bloom), ramp)


def open_grave(s, i, t, ramp):
    """The ground parts, two slabs heave up, and it closes."""
    import pygame
    part = ease(t, .05, .34) * (1 - ease(t, .74, .96))
    if part > .03:
        pygame.draw.ellipse(s, ramp[4], (64 - 44 * part, GROUND - 9 * part, 88 * part, 18 * part))
        pygame.draw.ellipse(s, "#120e10", (64 - 38 * part, GROUND - 7 * part, 76 * part, 14 * part))
    lift = ease(t, .18, .4) * (1 - ease(t, .7, .92))
    for side in (-1, 1):
        if lift > .05:
            foot, top = 64 + side * 40, GROUND - 52 * lift
            inner = 64 + side * (30 - 16 * lift)
            face = [(foot, GROUND + 3), (foot - side * 16, GROUND + 6), (inner - side * 2, top + 7), (inner + side * 13, top)]
            pygame.draw.polygon(s, ramp[4], [(x + side, y + 1) for x, y in face])
            pygame.draw.polygon(s, ramp[2] if side < 0 else ramp[3], face)
            pygame.draw.line(s, ramp[1], face[2], face[3], 2)
            pygame.draw.line(s, ramp[1] if side < 0 else ramp[2], face[0], face[3])
    if i >= HIT - 2:
        clods(s, ease(t, .26, .95), ramp, 13, 30, 3)


def bedrock(s, i, t, ramp):
    """Pillars of the rock below come up through the floor, the tallest last."""
    sink = ease(t, .74, 1.02)
    for order, (x, w, h) in enumerate(((24, 17, 24), (87, 17, 30), (38, 19, 42), (72, 19, 46), (52, 24, 66))):
        up = ease(t, .06 + order * .05, .17 + order * .05) * (1 - sink)
        block(s, x, round(GROUND - h * up), w, round(h * up), ramp, 3 + order * 4)
    if t > .1:
        clods(s, ease(t, .14, .8), ramp, 11, 36, 1)
        dust = ease(t, .1, .7)
        for k in range(12):
            x = 64 + (k - 5.5) * (6 + 5 * dust)
            s.fill(ramp[1 if k % 3 else 0], (round(x), GROUND + 1 - (k * 5 % 4), 5, 2))


def gale(s, i, t, ramp):
    """A small whirlwind walks onto the target."""
    import pygame
    grown = ease(t, 0, .34) * (1 - ease(t, .82, 1.05) * .4)
    x0 = 64 - 26 * (1 - ease(t, 0, .36))
    for k in range(9):
        up = k / 8
        w, y = (7 + 33 * up) * grown, GROUND - 4 - 70 * up * grown
        x = x0 + math.sin(t * 13 + up * 4) * 5 * up
        box = pygame.Rect(round(x - w), round(y - w * .2), max(4, round(2 * w)), max(4, round(w * .42)))
        turn = -t * 26 + k * 1.1
        pygame.draw.arc(s, ramp[4], box.move(0, 1), 0, math.tau, 1)
        pygame.draw.arc(s, ramp[3], box, turn + 2.6, turn + 5.4, 2)
        pygame.draw.arc(s, ramp[1 if k % 2 else 2], box, turn, turn + 2.7, 3)
    for k in range(8):
        a, up = t * 20 + k * 2.1, k / 8
        r = (14 + 36 * up) * grown
        s.fill(ramp[k % 2], (round(x0 + math.cos(a) * r), round(GROUND - 6 - 66 * up * grown + math.sin(a) * 6), 3, 1))


def crosswind(s, i, t, ramp):
    """Two long cuts of air, one across the other."""
    import pygame
    for side, start in ((1, .1), (-1, .3)):
        cut, fade = ease(t, start, start + .2), ease(t, start + .3, start + .62)
        if cut <= 0 or fade >= 1:
            continue
        for color, thick in ((ramp[4], 11), (ramp[2], 8), (ramp[1], 5), (ramp[0], 2)):
            top, bottom = [], []
            for k in range(25):
                u = fade + (cut - fade) * k / 24 if cut > fade else fade
                x, y = 64 + side * (u * 108 - 54), 26 + u * 66 + math.sin(u * math.pi) * 14 * (1 if side > 0 else -1)
                body = math.sin(math.pi * k / 24) * thick * .62 * (1 - fade * .5)
                top.append((x, y - body))
                bottom.append((x, y + body))
            pygame.draw.polygon(s, color, top + bottom[::-1])
        for k in range(5):
            u = (cut * .9 + k * .13) % 1
            x, y = 64 + side * (u * 100 - 50), 22 + u * 62 + (k - 2) * 9
            pygame.draw.line(s, ramp[2], (x, y), (x + side * 9, y + 6))


MOVES = {"seer_gale": ("wind", gale), "tidecaller_hoarfrost": ("ice", hoarfrost), "corsair_powder_flash": ("fire", powder_flash),
         "weaver_winter_weft": ("ice", winter_weft), "sollers_fox_fire": ("fire", fox_fire),
         "reliquary_open_grave": ("earth", open_grave), "saint_votive_flame": ("fire", votive_flame),
         "ensifer_crosswind": ("wind", crosswind), "warden_bedrock": ("earth", bedrock)}


def frame(name, i):
    import pygame
    element, draw = MOVES[name]
    ramp, t = tuple(pygame.Color(c) for c in RAMPS[element]), i / (FRAMES - 1)
    s = pygame.Surface((SIZE, SIZE), pygame.SRCALPHA)
    draw(s, i, t, ramp)
    keep = 8 if t <= .78 else max(0, round(8 * (1 - t) / .24))
    if keep < 8:
        for y in range(SIZE):
            for x in range(SIZE):
                if (x * 3 + y * 5) % 8 >= keep:
                    s.set_at((x, y), (0, 0, 0, 0))
    return s


def main():
    import pygame
    manifest = {}
    for name, (element, _) in MOVES.items():
        base = FX / "element_moves" / name
        (base / "frames").mkdir(parents=True, exist_ok=True)
        for i in range(FRAMES):
            pygame.image.save(frame(name, i), str(base / "frames" / f"{i:02d}.png"))
        times = [55] * FRAMES
        times[HIT] = 100
        (base / "effect.json").write_text(json.dumps({
            "frames": FRAMES, "ms_per_frame": times, "total_ms": sum(times), "frame_w": SIZE, "frame_h": SIZE,
            "scale_in_battle": 2, "target_center": [64, 64], "contact_ms": sum(times[:HIT]), "tier": 2,
            "camera_shake": 3 if element in ("earth", "fire") else 2, "camera_pan": 3, "flash_color": RAMPS[element][1]},
            indent=2) + "\n", encoding="utf-8")
        manifest[name] = {"untinted": {"json": f"element_moves/{name}/effect.json", "frames_dir": f"element_moves/{name}/frames"}}
    (FX / "element_moves" / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(len(MOVES), "elemental spells drawn")


if __name__ == "__main__":
    main()
