"""The old channel's two iron gates (gates.py works them), and what they sound like.

    python prepare_gates.py

    assets/spillway/
      gate-town-0..7.png    the drain arch under the square, from shut (0) up. Raised, it is
                            arch-town.png exactly: the teeth of the gate already show in the top of it
      gate-cliff.png        the culvert's mouth beside the falls, shut (raised, it is arch-cliff.png)
      gate-light-0..7.png   the culvert from inside, laid over the floor: shut, with a little day
                            coming between the bars, and going up. Open, it is the baked floor itself
      key-0..3.png          the key going into a lock, and round
    assets/audio/
      gate-key.wav          the key: in, and over
      gate-raise.wav        the gate: its chain clanking over the pawl, and home
"""
from math import exp, hypot, sin, tau
from pathlib import Path
import random
import struct
import sys
import wave

import pygame

import prepare_spillway as P
import spillway as S

FRAMES = 8
TILE = 16
OUT = P.OUT
AUDIO = P.OUT.parent / "audio"
RUST = ((58, 36, 30), (96, 56, 38), (138, 82, 50))


def ease(t):
    return t * t * (3 - 2 * t)


# --- from outside: a portcullis in its arch ----------------------------------------------------------------
def gate_in(arch, opening, top, seed, frame):
    """The arch with its gate raised frame/FRAMES of the way. The bars are the ones whose ends already
    hang in the top of the open arch, run down to the sill, with rails across them and a lock plate."""
    if frame == FRAMES:
        return arch
    s = arch.copy()
    w = s.get_width()
    cx, spring = w / 2, top + opening
    inside = lambda x, y: (hypot(x + .5 - cx, y + .5 - spring) if y < spring else abs(x + .5 - cx)) <= opening
    up = ease(frame / FRAMES)
    foot = 30 - up * 17                                      # the gate's bottom rail
    for x in range(w):
        dx = x + .5 - cx
        if abs(dx) >= opening:
            continue
        bar = x % 3 == 1
        hung = int(spring) - 2 + int(P.noise(x, 3, seed) * 4)          # where this bar ends in the open arch
        for y in range(int(top), 31):
            if not inside(x, y):
                continue
            rail = any(int(foot - n) == y for n in (1, 8, 15, 22))
            if bar and y <= max(hung, foot + 1):
                tone = 2 if dx < 0 else 1
                s.set_at((x, y), (*(RUST[1] if P.noise(x, y, 88) > .86 else P.IRON[tone]), 255))
            elif rail and y < foot:
                s.set_at((x, y), (*P.IRON[2 if dx < 0 else 1], 255))
            elif y < foot:
                r, g, b, _ = s.get_at((x, y))
                s.set_at((x, y), (r * 3 // 4, g * 3 // 4, b * 3 // 4, 255))
    lock = int(foot) - 9
    for y in range(lock, lock + 5):                          # the lock plate, and its keyhole
        for x in range(int(cx) - 2, int(cx) + 3):
            if inside(x, y) and y > top + 1:
                edge = y == lock or x == int(cx) - 2
                s.set_at((x, y), (*(P.IRON[3] if edge else P.IRON[2]), 255))
    if lock > top:
        for y in (lock + 2, lock + 3):
            if inside(int(cx), y):
                s.set_at((int(cx), y), (10, 10, 16, 255))
    rng = random.Random(frame * 7 + seed)
    if 0 < frame < 7:                                        # rust and grit shaken out of the groove
        for _ in range(7):
            x, y = int(cx) + rng.randrange(-int(opening), int(opening)), int(foot) + rng.randrange(1, 12)
            if inside(x, y) and y < 31:
                s.set_at((x, y), (*rng.choice(RUST), 255))
    return s


# --- from inside: the day it keeps out ------------------------------------------------------------------------
def culvert_views():
    """(where the pictures go in the spillway, native px), [frame 0..8]. The floor is painted again with
    no light at the culvert; each frame lets some more of it back in."""
    lit = pygame.image.load(str(OUT / "ground.png"))
    keep = P.DAYLIGHT.pop("culvert")
    try:
        dark, _ = P.ground()
    finally:
        P.DAYLIGHT["culvert"] = keep
    x0, y0 = S.CULVERT[0] * TILE, S.CULVERT[1] * TILE
    left, top, w, h = max(0, x0 - 56), y0 - 60, 0, 0
    right, bottom = x0 + 72, min(lit.get_height(), y0 + 40)
    w, h = right - left, bottom - top
    frames = []
    for frame in range(FRAMES + 1):
        s = pygame.Surface((w, h), pygame.SRCALPHA)
        t = ease(frame / FRAMES)
        for y in range(h):
            for x in range(w):
                X, Y = left + x, top + y
                day, night = lit.get_at((X, Y))[:3], dark.get_at((X, Y))[:3]
                u, v = X - x0, Y - y0
                if 1 <= u < 15 and 0 <= v < TILE:
                    risen = v >= TILE * (1 - t)              # the light comes in under the gate as it goes up
                    bar = u % 3 == 1 or v in (4, 11)
                    if frame == FRAMES or risen:
                        colour = day
                    elif bar:
                        colour = P.IRON[2] if u % 3 == 1 and v not in (5, 12) else P.IRON[1]
                    else:
                        slit = .2 + v / TILE * .22
                        colour = tuple(int(a * slit + b * (.6 - slit * .5) * .5) for a, b in zip(day, P.COOL[1]))
                    if frame < FRAMES and not risen and 6 <= u <= 9 and 6 <= v <= 9:
                        colour = (10, 10, 16) if (u, v) in ((7, 8), (8, 8)) else P.IRON[3]
                elif day == night:
                    continue
                else:
                    # A soft edge to it: the day reaches out over the floor dither by dither.
                    share = max(0.0, min(1.0, t * 1.25 - hypot(u - 8, v - 8) / 260))
                    colour = tuple(round(n + (d - n) * share) for d, n in zip(day, night))
                s.set_at((x, y), (*colour, 255))
        frames.append(s)
    return (left, top), frames


def key_frames():
    """The gate key in the lock's face: its bit going in from the right, then round, and home, with a glint."""
    shades = {"k": P.IRON[0], "D": P.IRON[2], "M": (152, 156, 168), "L": (214, 220, 228)}
    shapes = (("........kkkk.", ".......kLMMDk", "kkkkkkkkMkkDk", "kLMMMMMMMkkDk", "kDkDkkkkMMDDk", ".k.k...kDDDk.", "........kkkk."),
              (".......kkkk..", "......kLMMDk.", "......kMkkDk.", "......kMkDDk.", ".....kLMDDk..", "....kLMkkk...", "...kLMk......", "..kMDk.......", "...kDk.......", "....k........"),
              ("....kkkkk....", "...kLMMDDk...", "...kMkkkDk...", "...kMkkkDk...", "...kLMMDDk...", "....kkMkk....", ".....kMk.....", ".....kMkk....", ".....kMDk....", ".....kDkk....", "......k......"))
    frames = []
    for step in range(4):
        s = pygame.Surface((13, 13), pygame.SRCALPHA)
        shape = shapes[min(step, 2)]
        drop = (13 - len(shape)) // 2
        for y, row in enumerate(shape):
            for x, ch in enumerate(row):
                if ch in shades:
                    s.set_at((x, y + drop), (*shades[ch], 255))
        if step == 3:
            for x, y in ((9, 2), (9, 1), (9, 3), (8, 2), (10, 2)):
                s.set_at((x, y), (255, 246, 214, 255))
        frames.append(s)
    return frames


# --- sounds ------------------------------------------------------------------------------------------------------
def strike(t, partials, fall):
    """A struck piece of iron, t seconds after the blow."""
    return 0.0 if t < 0 else sum(level * sin(tau * hz * t) * exp(-t * fall * (1 + n * .5)) for n, (hz, level) in enumerate(partials))


def write(path, seconds, sample):
    rate = 22050
    pcm = bytearray()
    for i in range(round(rate * seconds)):
        pcm.extend(struct.pack("<h", max(-32000, min(32000, round(sample(i / rate) * 15000)))))
    with wave.open(str(path), "wb") as file:
        file.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        file.writeframes(pcm)


def sounds(folder):
    folder.mkdir(parents=True, exist_ok=True)
    rng = random.Random(12)
    grit = [0.0]

    def scrape():
        grit[0] += .3 * (rng.uniform(-1, 1) - grit[0])
        return grit[0]

    small = ((2350, .28), (3410, .2), (5120, .1))
    heavy = ((212, .5), (538, .3), (904, .16))
    write(folder / "gate-key.wav", .85, lambda t: strike(t - .01, small, 34) + strike(t - .12, small, 40) * .7
          + scrape() * .5 * (.2 < t < .44) + strike(t - .47, heavy, 17) * 1.1 + strike(t - .475, small, 30) * .6)
    clanks = [.04 + n * .185 for n in range(8)]
    link = ((388, .34), (731, .26), (1187, .18), (1930, .08))
    write(folder / "gate-raise.wav", 2.0, lambda t: sum(strike(t - c, link, 19 + n % 2 * 4) * (.8 + n % 3 * .12) for n, c in enumerate(clanks) if 0 <= t - c < .5)
          + scrape() * .55 * min(1, t * 6) * max(0, min(1, (1.6 - t) * 5)) + sin(tau * 47 * t) * .22 * max(0, min(1, (1.6 - t) * 4))
          + strike(t - 1.56, ((92, .7), (188, .4), (420, .25)), 9))


def main(folder=OUT, audio=AUDIO):
    pygame.init()
    folder = Path(folder)
    town, cliff = P.arch_town(), P.arch_cliff()
    for frame in range(FRAMES):
        pygame.image.save(gate_in(town, 7.5, 6, 90, frame), str(folder / f"gate-town-{frame}.png"))
    pygame.image.save(gate_in(cliff, 5, 12, 95, 0), str(folder / "gate-cliff.png"))
    at, views = culvert_views()
    for frame, view in enumerate(views[:FRAMES]):
        pygame.image.save(view, str(folder / f"gate-light-{frame}.png"))
    for frame, picture in enumerate(key_frames()):
        pygame.image.save(picture, str(folder / f"key-{frame}.png"))
    sounds(Path(audio))
    print("the culvert's pictures go at", at)


if __name__ == "__main__":
    main(*sys.argv[1:])
