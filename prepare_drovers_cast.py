"""The company on the Drovers' Road: its three beasts, the Dreg Rustlers, and the Drover.

    python prepare_drovers_cast.py

The Drover and his Rustlers are Dregs, and drawn with the rest of the cast: their faces, coats and poses in a fight are in
prepare_dregs.py, and they walk in prepare_field_cast.py. This puts them in their pictures. Admiral uses the Ramoa painting
at battle scale with half a suit of the Order's barding.

    assets/battle/<name>.png, and its atlas of poses as enemy_motion.py reads them
    assets/field-cast/rustler0.png, rustler1.png, drover.png
"""
from colorsys import rgb_to_hsv
from pathlib import Path

import pygame

from drover_sprites import finish, stamp
import prepare_dregs as dregs
import prepare_field_cast as cast

ROOT = Path(__file__).resolve().parent / "assets"
BATTLE, FIELD = ROOT / "battle", ROOT / "field-cast"
INK = (24, 20, 32)
STEEL = ((44, 48, 64), (78, 88, 108), (120, 134, 150), (172, 184, 192), (222, 230, 230))
HAT = ((52, 36, 30), (88, 60, 42), (126, 90, 60), (160, 120, 82))


def load(path):
    return pygame.image.load(str(path)).convert_alpha()


def redone(picture, change):
    """The picture with every pixel's color put through change(hue 0-360, saturation, value) -> (r, g, b)."""
    out = picture.copy()
    for y in range(out.get_height()):
        for x in range(out.get_width()):
            r, g, b, a = out.get_at((x, y))
            if a:
                h, s, v = rgb_to_hsv(r / 255, g / 255, b / 255)
                out.set_at((x, y), (*change(h * 360, s, v), a))
    return out


def shade(ramp, v):
    """A color between the steps of a ramp, 0 to 1."""
    p = max(0.0, min(1.0, v)) * (len(ramp) - 1)
    i = min(len(ramp) - 2, int(p))
    return tuple(round(a + (b - a) * (p - i)) for a, b in zip(ramp[i], ramp[i + 1]))


# --- the beasts ----------------------------------------------------------------------------------------------------------
FLEECE = ((14, 14, 24), (62, 62, 82), (124, 124, 140), (188, 186, 190), (236, 232, 224), (252, 250, 240))
HORN = ((20, 16, 22), (68, 56, 60), (112, 98, 92), (158, 142, 124), (204, 190, 164))
BLACKFACE = ((12, 10, 18), (30, 26, 36), (52, 46, 56), (80, 72, 80), (120, 108, 108))
PEAT = ((10, 9, 16), (34, 28, 34), (62, 50, 50), (96, 78, 70), (140, 118, 100), (196, 176, 152))
GALE = ((26, 34, 52), (66, 86, 112), (118, 144, 166), (178, 200, 210), (236, 246, 246))
BEAST_INK = {key: pygame.Color("#"+value) for key, value in zip(
    "knbBlcwvahtgyYRO",
    ("151421 272339 36425d 536986 8eabc5 bddce0 fff8d5 69463a 9a633a eda142 "
     "38482d 71833c dcc12e fff080 c23b13 ff7d18").split())}


def cairn_ram(h, s, v):
    """Torshield's cousin off the tops: a blackface, in a white coat, with horns like the slates."""
    if v < .14:
        return INK if v > .05 else (10, 10, 16)
    if 24 <= h <= 58 and s > .6:
        return shade(HORN, v ** 1.1)
    if h < 50 and s > .12 and v > .5:                       # its face and its legs
        return shade(BLACKFACE, (v - .3) * 1.1)
    return shade(FLEECE, min(1, v * 1.75 + .05))


def galemane(h, s, v):
    """An Ashmane with the fire blown out: a peat-brown wolf, and a mane like the top of a cloud."""
    if v < .1:
        return (12, 10, 18)
    if (h < 55 or h > 335) and s > .55 and v > .28:
        return shade(GALE, v * .72 + (55 - min(h, 55) if h < 60 else 55) / 55 * -.12 + .3)
    return shade(PEAT, v * 1.35)


def gorse_hornet(beat):
    """Two wing pairs hinge from the thorax. The legs trail below the stinger."""
    out = pygame.Surface((28, 24), pygame.SRCALPHA)
    far, near = (
        ((7, 1, "cc/.cwc/..cwwc/...lcwwc/....lcwc/.....lccc/......lcc"), (2, 3, "cwcc/.wwwwc/.cwwwcc/..cwcwwc/...lcwwwc/....llccwc/......lcccc/........lll")),
        ((5, 3, "cc/.cwwc/..ccwwc/....lccwc/......llcc/........ll"), (1, 7, "ccwwcccc/.cwwwwwccc/..lccwcwwwcc/.....lllllccc")),
        ((2, 8, "ccccccc/.lccccccwc/...lllllccc"), (1, 10, "lcwwwwccccc/.lccccwwwwccc/.....lllllll")),
        ((3, 11, "..ccccwwcccc/lcccwwcccc/..lllllll"), (4, 11, "......ccwwwc/...ccwwwccc/.cwwwcccc/cwwcccll/llll")),
    )[beat]
    stamp(out, BEAST_INK, *far)
    stamp(out, BEAST_INK, 17, 6, "...nn..n/..n...n/n.n..n/.n..n")
    stamp(out, BEAST_INK, 3, 10, ".........YggkyYy/.......gyYytYwwYgn/.....gyktygnhROOyg/....yYyntgnnhRRgny/"
          "...gkgyttnkntgttktn/..yYnnttnk..ntn..n/..gyykt..n...knn..n/.ntggn...kn..k.n..n/.ykkn.....n....n...n/th.......n.....n/k")
    stamp(out, BEAST_INK, *near)
    return finish(out)


def ram_details(pic, beat):
    """Ridged horn and a tarnished bell on an old courier strap."""
    x, y = ((0, 0), (0, -1), (0, -2), (1, 1))[beat]
    stamp(pic, BEAST_INK, 16+x, 3+y,
          "......kkkkkk/....kkcclvcckk/...kwcllvalcllk/..kcclbvvbbvallk/.kclvbbnknnbvabk/"
          ".klabbnk..kbblbk/.kllbnk.kkknclnk/.kclbnk.kclknbnk/.klavbn.kblkknk/"
          "..klbbnkkbbk/...kclvvllbk/....kkbbnnk/......kkkk")
    stamp(pic, BEAST_INK, 30+x, 14+y, "kkkn/.Yhk/..k")
    stamp(pic, BEAST_INK, 19, 15, "vv/akv/.avv/..kav/...kahh/....kva/.....kk")
    stamp(pic, BEAST_INK, 22+x, 20, "..kk/.kyak/.kYhak/kYyhvak/kavvvvk/.kkhkk/...k")


def wolf_details(pic, beat):
    """The pale ruff blows back in three staggered locks."""
    x, y = ((0, 0), (0, 1), (0, 2), (2, -1))[beat]
    stamp(pic, BEAST_INK, 16, 4+(0, 0, 1, -1)[beat],
          "....kk...kkk/....klckklccck/.....klcclccwck/..kkkklccwwwccl/kblccccwwcclllB/"
          ".kBllccccllBBbb/...kkbBBlcccllb/..kBlccllllBBb/.kllBBBbbbbk/kBbkkk")
    stamp(pic, BEAST_INK, 29+x, 4+y, "kk/kBbk/klvbk/.klvvk/.kBlvbk/..kBBbk")
    stamp(pic, BEAST_INK, 35+x, 16+y, "knkkk/.hYyk/..kk")
    stamp(pic, BEAST_INK, 35+x, 21+y, "kvwwkcw/.kck.kc/..k...k")





# --- Admiral ----------------------------------------------------------------------------------------------------------------------
DOT = 5                                                      # px of the painting to a dot
BIRD = 60, 60


def bird(column):
    """A pose out of the painting, facing right, at the battle's own size: each dot the color most of it is."""
    source = pygame.image.load(str(ROOT / "mounts" / "sheep-bird" / "source.png")).convert_alpha()
    left, top = column * 362 + 40, 724 + 52
    s = pygame.Surface(BIRD, pygame.SRCALPHA)
    for y in range(BIRD[1]):
        for x in range(BIRD[0]):
            votes = {}
            for dy in range(DOT):
                for dx in range(DOT):
                    px, py = left + x * DOT + dx, top + y * DOT + dy
                    p = source.get_at((px, py)) if px < (column + 1) * 362 and py < 1448 else (0, 0, 0, 0)
                    key = (p[0] // 20, p[1] // 20, p[2] // 20) if p[3] > 128 else None
                    votes.setdefault(key, []).append(p)
            key, best = max(votes.items(), key=lambda vote: len(vote[1]))
            if key is not None:
                s.set_at((x, y), (*(sum(p[i] for p in best) // len(best) for i in range(3)), 255))
    return s


def barding(s):
    """What the Order dressed its birds in: a breastplate, and a plate down the face. Admiral has kept half of his."""
    out = s.copy()
    w, h = s.get_size()
    for y in range(h):
        for x in range(w):
            r, g, b, a = s.get_at((x, y))
            if not a:
                continue
            hue, sat, val = rgb_to_hsv(r / 255, g / 255, b / 255)
            hue *= 360
            dark = val < .34
            red = (hue < 24 or hue > 345) and sat > .55 and val > .5
            if red and 13 < x < 34 and 24 < y < 46:                          # his saddle-cloth: the Dregs' moss, over whatever it used to say
                out.set_at((x, y), shade(((40, 50, 28), (82, 98, 42), (128, 148, 62)), val * 1.05 - .15))
            chest = (x - 41) ** 2 / 64 + (y - 34) ** 2 / 90
            if chest <= 1 and not dark and x > 32:
                lit = .92 - (x - 34) * .032 - (y - 24) * .022
                band = (y + x // 3) % 6 == 0
                out.set_at((x, y), shade(STEEL, lit - band * .3))
                if (x * 7 + y * 3) % 29 == 0:
                    out.set_at((x, y), (150, 92, 58))        # rust
            elif chest <= 1.22 and not dark and x > 32:
                out.set_at((x, y), (196, 150, 72))           # a brass edge
            face = 40 < x < 48 and 5 < y < 13 and sat < .55 and val > .6 and y < 21 - (x - 30) * .62
            if face:
                out.set_at((x, y), shade(STEEL, 1 - (y - 5) * .06 - (x - 40) * .04))
    return out


def sheared(s, lean, size, at, squash=0):
    """The picture leaning forward (lean > 0) or back, its feet where they were."""
    out = pygame.Surface(size, pygame.SRCALPHA)
    foot = s.get_bounding_rect().bottom
    for y in range(s.get_height()):
        shift = round((foot - y) * lean)
        out.blit(s, (at[0] + shift, at[1] + y + (round((foot - y) * squash))), (0, y, s.get_width(), 1))
    return out


MOUNTED = 84, 88                                             # the whole of them
IN_THE_SADDLE = "kkkkk/kBBbbkk/kbBbbbbk/.kkbbbbk/...kbbdk/...kbdk/...kPmk/...kook/...kaook/...kaaaok/...kkkkkk"   # his near leg


def mounted(column, rider, lean=0.0, up=0):
    """The Drover up on Admiral. rider: one of his poses afoot, sat down."""
    size = MOUNTED
    out = pygame.Surface(size, pygame.SRCALPHA)
    beast = barding(bird(column))
    layer = sheared(beast, lean, size, (6, 27 - up))
    man = rider.copy()
    for y in range(23, 32):                                  # from the knee down he is behind the saddle-flap
        for x in range(32):
            man.set_at((x, y), (0, 0, 0, 0))
    seat = 9 + round(27 * lean), 24 - up
    out.blit(layer, (0, 0))
    out.blit(man, seat)
    x0 = 34 + round(40 * lean)                               # his neck, his horn and his head are nearer to us than the rope is
    out.blit(layer, (x0, 27 - up), (x0, 27 - up, size[0] - x0, 23))
    inks = {ink: pygame.Color("#" + color) for ink, color in dregs.inks("drover").items()}
    stamp(out, inks, seat[0] + 16, 46 - up, IN_THE_SADDLE)
    return out


STRIDES = (((-6, -2), (5, -2), 0), ((-1, -3), (1, -3), -3), ((5, 0), (-5, 0), 1), ((0, -1), (0, -1), -1))   # each leg, and the rest of it
RUNNING = 72, 68


def running(beast, beat):
    """A bird at a gallop: the painting's own legs, one before the other, under the rest of it."""
    (bx, by), (fx, fy), up = STRIDES[beat]
    s = pygame.Surface((BIRD[0] + 4, BIRD[1] + 6), pygame.SRCALPHA)
    s.blit(beast, (16 + bx, 4 + by + 43), (14, 43, 14, 17))
    s.blit(beast, (30 + fx, 4 + fy + 43), (28, 43, 16, 17))
    s.blit(beast, (2, 4 + up), (0, 0, BIRD[0], 45))
    out = pygame.Surface(RUNNING, pygame.SRCALPHA)
    for y in range(s.get_height()):                          # leaning into it
        out.blit(s, (round((60 - y) * .1), y + 2), (0, y, s.get_width(), 1))
    return out


def cart_wheel(turn):
    """One of a cart's wheels, a quarter of a spoke further round each time."""
    from math import cos, hypot, pi, sin
    size, mid = 28, 13.5
    s = pygame.Surface((size, size), pygame.SRCALPHA)
    for y in range(size):
        for x in range(size):
            r = hypot(x - mid, y - mid)
            if r > 12.6:
                continue
            lit = (mid - x + mid - y) / 28                   # the light is over its left shoulder
            if r > 11.4:
                s.set_at((x, y), INK)
            elif r > 9.6:
                s.set_at((x, y), shade(STEEL, .42 + lit * .5))
            elif r > 8:
                s.set_at((x, y), shade(HAT, .62 + lit * .6))
            elif r < 3.2:
                s.set_at((x, y), INK if r > 2.6 else shade(HAT, .8 + lit))
            else:
                for n in range(3):
                    a = pi * n / 3 + turn * pi / 12
                    if abs((x - mid) * sin(a) - (y - mid) * cos(a)) < 1.1:
                        s.set_at((x, y), shade(HAT, .55 + lit * .5))
                        break
    return s


def fighting(role, n):
    """One of the Dregs in a fight. 0 rest, 1 and 2 breathing, 3 and 4 the rope going round, 5 the throw, 6 and 7 drawing it in."""
    out, inks = pygame.Surface((32, 32), pygame.SRCALPHA), dregs.inks(dregs.ROLES[role])
    for spot, ink in dregs.pose(role, n).items():
        out.set_at(spot, pygame.Color("#" + inks[ink]))
    return out


def atlas(frames):
    w, h = frames[0].get_size()
    out = pygame.Surface((w * len(frames), h), pygame.SRCALPHA)
    for i, frame in enumerate(frames):
        out.blit(frame, (i * w, 0))
    return out


def pieces():
    out = {}
    for new, old, tail, change, detail in (
        ("cairn-ram", "torshield-ram-wild", "stride", cairn_ram, ram_details),
        ("galemane-wolf", "ashmane-wolf-wild", "prowl", galemane, wolf_details),
    ):
        still = redone(load(BATTLE / f"{old}.png"), change)
        motion = redone(load(BATTLE / f"{old}-{tail}.png"), change)
        detail(still, 0)
        w, h = still.get_size()
        for i in range(3):
            detail(motion.subsurface((w*i, 0, w, h)), i+1)
        out[BATTLE / f"{new}.png"] = still
        out[BATTLE / f"{new}-{tail}.png"] = motion
    out[BATTLE / "gorse-hornet.png"] = gorse_hornet(0)
    out[BATTLE / "gorse-hornet-wings.png"] = atlas([gorse_hornet(i) for i in (1, 2, 3)])
    still = fighting("drover", 0)
    moves = [fighting("drover", n) for n in range(1, 8)]
    out[BATTLE / "drover-afoot.png"] = still
    out[BATTLE / "drover-afoot-stride.png"] = atlas(moves)
    out[BATTLE / "drover.png"] = mounted(0, still)
    # 1 and 2 breathing, 3 the rope going round over his head, 4 the throw, 5 Admiral up on his toes, 6 the bolt.
    out[BATTLE / "drover-stride.png"] = atlas([mounted(1, moves[0]), mounted(0, moves[1]), mounted(1, moves[2]), mounted(0, moves[3]),
                                               mounted(1, moves[2], lean=-.16, up=3), mounted(0, moves[4], lean=.2)])
    # The rest of the fight's company: Admiral with nobody on him, up on his toes and then away; the birds; and a wheel.
    his = [barding(bird(n)) for n in (0, 1)]
    rearing = pygame.Surface(RUNNING, pygame.SRCALPHA)
    rearing.blit(sheared(his[1], -.16, RUNNING, (12, 4)), (0, 0))
    out[BATTLE / "drover-admiral.png"] = atlas([rearing, *(running(his[0], beat) for beat in range(4))])
    out[BATTLE / "drover-birds.png"] = atlas([running(bird(beat == 2), beat) for beat in range(4)])
    out[BATTLE / "drover-wheel.png"] = atlas([cart_wheel(turn) for turn in range(4)])
    return out


def main():
    pygame.display.init()
    pygame.display.set_mode((1, 1), pygame.HIDDEN)
    for path, picture in pieces().items():
        pygame.image.save(picture, str(path))
    dregs.build(BATTLE, ("burr", "rustler"))
    cast.build(FIELD, ("rustler0", "rustler1", "drover", "pim", "midge"))


if __name__ == "__main__":
    main()
