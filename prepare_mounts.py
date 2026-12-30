"""Draw the birds the party can ride, and the posts that call them: assets/mounts/<color>/ and assets/mounts/roost/.

They are the farm's own sheep-bird (assets/mounts/sheep-bird, the user's design) in four coats. Cream is the farm's.
Slate, moss and dusk are its wool dyed; horn, beak, saddle and feet stay as they are. Nobody but Emeric rides a red
one, so there is no red here. Her stride is Claret's (prepare_rider.py), with one more for coming toward us.

    <color>/<way>-<0..2>.png        standing and breathing, 32x32
    <color>/run-<way>-<0..3>.png    the four beats of her run
    roost/post-<0..4>.png           a Roost Post: 0 dark and empty, 1..4 lit, two tiles wide
    roost/board.png, lamp-*.png     the courier line on its painted board (roost_board.py), and its lamps
    roost/token-<color>-<way>-<n>.png   the little bird that runs along it
    items/story/...                 the lantern, the whistle, the license and the ledger's last page, for the Items menu
    items/accessories/...           what there is to find on the Drovers' Road: a hat, a pair of spurs and a horn
    audio/roost-whistle.wav, roost-chirp.wav    two notes out of doors, and what comes back

Whoever is on her back is put there by riding.py from their own walking sheet, in whatever they are wearing.
Run with the project venv:  python prepare_mounts.py
"""
from math import atan2, exp, hypot, pi, sin
from pathlib import Path

import pygame

from prepare_gates import write
import prepare_rider as R
import prepare_story_items as I
import prepare_town_tiles as T
import roost_board as B
from prepare_town_tiles import FIRE, GLOW, IRON, STRAW, WOOD, _bird_frames, ground_shadow, mix, put, ramp, soft_outline, surface

ASSETS = Path(__file__).resolve().parent / "assets"
OUT = ASSETS / "mounts"
CREAM = ((249, 206, 145), (235, 187, 126), (219, 163, 105), (196, 143, 97), (166, 116, 77), (137, 107, 75), (131, 98, 67),
         (124, 88, 57), (114, 79, 54), (100, 66, 45))
# Light to dark, a step for each of cream's. The outline's browns are left alone, so all four stand on the same ground.
COATS = {
    "cream": CREAM,
    "slate": ((190, 202, 214), (164, 180, 197), (136, 154, 176), (109, 127, 152), (84, 100, 126), (68, 82, 104), (62, 76, 98),
              (56, 68, 90), (50, 60, 80), (44, 52, 70)),
    "moss": ((196, 202, 128), (170, 180, 104), (142, 156, 84), (114, 130, 68), (88, 104, 56), (72, 86, 48), (66, 80, 46),
             (60, 72, 42), (54, 64, 40), (46, 56, 36)),
    "dusk": ((214, 176, 208), (188, 146, 190), (158, 116, 166), (128, 90, 140), (98, 68, 112), (80, 56, 94), (74, 52, 88),
             (68, 46, 80), (60, 42, 72), (52, 36, 62)),
}
WAYS = ("down", "left", "right", "up")


def standing(px, way):
    """R.picture, with her shadow under the middle of her: she is half as wide from the front."""
    s = surface(32, 32)
    for (x, y), colour in px.items():
        put(s, x, y, (*colour, 255))
    ground_shadow(s, *((17, 30, 11) if way in ("left", "right") else (17, 30, 8)), 1.6)
    return s


def dyed(coat, way, frame):
    dye = dict(zip(CREAM, COATS[coat]))
    return {spot: dye.get(colour, colour) for spot, colour in R.pixels(_bird_frames()[way, frame]).items()}


# --- the Roost Post ----------------------------------------------------------------------------------------------
FLAMES = ((0, 3.4, 1.0), (-1, 3.8, 1.06), (0, 4.4, 1.14), (1, 3.6, 1.02))
IRON_BAND, SIGIL = (IRON[1], IRON[2], IRON[3]), (226, 186, 104)


def trough(s, x0, top, w, fed):
    """A plank trough on two short legs, with corn in it once somebody is keeping it."""
    for x in (x0 + 1, x0 + w - 3):
        for y in range(top + 5, top + 9):
            put(s, x, y, WOOD[3])
            put(s, x + 1, y, WOOD[1])
    for y in range(3):                                       # the hollow, seen from above
        for x in range(x0 + 1, x0 + w - 1):
            if fed:
                put(s, x, top + y, ramp(STRAW, 3.2 - y * .5 + (T.noise(x, y, 7) - .5) * 2.6))
            else:
                put(s, x, top + y, WOOD[0] if y < 2 else WOOD[1])
    for x in range(x0, x0 + w):
        put(s, x, top - 1, WOOD[4])
        for y in range(3, 7):
            put(s, x, top + y, ramp(WOOD, 4.4 if y == 3 else 3.2 - (y - 4) * .8 + (T.noise(x // 5, y, 9) - .5) * .8))
    for y in range(top, top + 4):
        put(s, x0, y, WOOD[4])
        put(s, x0 + w - 1, y, WOOD[2])
    for x in (x0 + 3, x0 + w - 4):                           # its straps
        for y in range(3, 7):
            put(s, x, top + y, IRON[2] if y < 5 else IRON[1])


def lantern(s, cx, top, flame):
    """A small lantern, five across, hanging from a hook."""
    put(s, cx, top - 1, IRON[2])
    for x in range(-1, 2):
        put(s, cx + x, top, IRON[3 if x < 1 else 1])
    for y in range(1, 6):
        for x in range(-2, 3):
            rim = abs(x) == 2 or y == 5
            if rim:
                put(s, cx + x, top + y, IRON[2] if x < 0 else IRON[1])
            elif flame:
                lean, tall, bright = flame
                d = hypot((x - lean * .4) * 1.2, (y - 3.4) * .8)
                put(s, cx + x, top + y, FIRE[3] if d < .8 else FIRE[2] if d < 1.5 * bright else FIRE[1])
            else:
                put(s, cx + x, top + y, (44, 50, 58) if x < 0 else (30, 34, 42))


def post(flame):
    """A post the birds come home to: a carved upright with a ram-horn sigil, a perch across the top with a lantern
    on its long end, a hitching ring, and a trough beside it."""
    s = surface(32, 34)
    ground_shadow(s, 9, 31.5, 6, 1.6)
    ground_shadow(s, 22, 31.5, 9.5, 1.6)
    for y in range(5, 32):                                   # the upright, four across
        for x in range(4):
            put(s, 5 + x, y, ramp(WOOD, (4.6, 3.8, 2.8, 1.4)[x] + (T.noise(x, y // 4, 3) - .5) * .9))
    for y, x0, x1 in ((3, 6, 8), (4, 5, 9)):
        for x in range(x0, x1):
            put(s, x, y, WOOD[5] if x < 7 else WOOD[3])
    for x in range(1, 26):                                   # the perch
        for y in range(3):
            put(s, x, 8 + y, ramp(WOOD, (5, 3.6, 1.8)[y] + (T.noise(x // 6, y, 5) - .5) * .8))
    for x in (4, 9):                                         # bound to the post with iron
        for y in range(8, 11):
            put(s, x, y, IRON[2 if x == 4 else 1])
    for i in range(5):                                       # a brace under the long end
        put(s, 9 + i, 15 - i, WOOD[3])
        put(s, 9 + i, 16 - i, WOOD[1])
    dull = mix(SIGIL, WOOD[2], .55)
    mark = SIGIL if flame else dull
    for x, y in ((5, 14), (5, 15), (6, 13), (8, 14), (8, 15), (7, 13), (6, 16), (7, 16), (6, 17), (7, 17)):
        put(s, x, y, mark)                                   # two horns and a beak
    for x, y in ((6, 21), (7, 21), (5, 22), (8, 22), (5, 23), (8, 23), (6, 24), (7, 24)):
        put(s, x, y, IRON[3] if y < 23 else IRON[1])         # the ring the reins go through
    trough(s, 13, 23, 18, bool(flame))
    lantern(s, 22, 12, flame)
    soft_outline(s, T.INK, .4)
    if flame:                                                # its light on the clear pixels round the glass
        for y in range(4, 27):
            for x in range(10, 32):
                if s.get_at((x, y))[3]:
                    continue
                d = hypot(x + .5 - 22.5, y + .5 - 15.5)
                reach = 8.5 * flame[2]
                if d < reach:
                    put(s, x, y, (255, 190, 100, round(78 * flame[2] * (1 - d / reach))))
    return s


# --- the line, on its board -------------------------------------------------------------------------------------------
GREEN = ((16, 32, 32), (22, 44, 42), (30, 56, 52), (40, 70, 62), (54, 88, 76))
LEAF_GOLD = ((116, 80, 36), (166, 120, 52), (212, 164, 76), (242, 210, 128))
FADED = ((60, 92, 84), (82, 116, 102), (112, 142, 120))


def board():
    """The whole valley in gold leaf and green paint, a hundred years old: the high tops in the west, the ridge and the
    river between, and the wood at the end of the line. 320 x 180, inside a carved frame."""
    s = surface(320, 180)
    for y in range(180):
        for x in range(320):
            plank = y // 30
            tone = 1.9 + (T.noise(plank, 0, 91) - .5) * .5 + (T.noise(x // 9, y, 92) - .5) * .35 - (y % 30 == 29) * 1.3 + (y % 30 == 0) * .35
            edge = min(x, y, 319 - x, 179 - y)
            tone -= max(0, 26 - edge) * .03
            s.set_at((x, y), ramp(GREEN, tone))
            if T.noise(x // 2, y // 2, 93) > .985:
                s.set_at((x, y), WOOD[1])                              # flaked down to the wood
    inks = lambda n: LEAF_GOLD[n]

    def stroke(points, ink):
        for x, y in points:
            if 10 < x < 309 and 10 < y < 169:
                s.set_at((x, y), ink)

    def peak(cx, foot, tall, light, dark):
        """A mountain as a sign painter does one: two strokes, and hatching down its shaded side."""
        for i in range(tall):
            stroke([(cx - round(i * .8), foot - tall + i)], light)
            stroke([(cx + round(i * .7), foot - tall + i)], dark)
            if i % 3 == 2:
                stroke([(cx + round(i * .7) - k, foot - tall + i + k // 2) for k in range(1, 2 + i // 4)], dark)

    for cx, foot, tall in ((22, 60, 16), (40, 54, 20), (60, 48, 24), (84, 54, 21), (102, 62, 15), (26, 128, 12), (52, 134, 14), (84, 130, 11)):
        peak(cx, foot, tall, FADED[2], FADED[0])
    for cx, foot, tall in ((168, 78, 17), (182, 72, 21), (197, 79, 15)):             # Sunrest's own ridge
        peak(cx, foot, tall, inks(1), inks(0))
    for x in range(120, 310):                                                          # the river, out of the wood and round by the port
        y = 128 + 9 * sin((x - 120) / 21) + (x - 215) * -.06
        for k in (0, 3):
            if (x + k * 2) % 9 < 7:
                stroke([(x, round(y) + k)], (74, 122, 132) if k == 0 else (48, 88, 100))
    for i in range(30):                                                                # the wood at the end of it, and pines about the place
        cx, foot = 276 + round(T.noise(i, 1, 94) * 30), 62 + round(T.noise(i, 2, 94) * 66)
        if hypot(cx - 268, foot - 92) > 12 and not (cx < 300 and 98 < foot < 122):           # and clear of the last lamp's name
            for k in range(6):
                stroke([(cx + j, foot - 6 + k) for j in range(-(k // 2), k // 2 + 1)], FADED[1] if k % 2 else FADED[0])
            stroke([(cx, foot)], WOOD[2])

    def house(cx, foot, w):
        for x in range(cx - w, cx + w + 1):
            stroke([(x, foot), (x, foot - 5)], inks(1))
        for y in range(foot - 5, foot + 1):
            stroke([(cx - w, y), (cx + w, y)], inks(1))
        for i in range(w + 2):
            stroke([(cx - w - 1 + i, foot - 5 - i * 5 // (w + 2)), (cx + w + 1 - i, foot - 5 - i * 5 // (w + 2))], inks(2))
        stroke([(cx, foot - 1), (cx, foot - 2)], inks(3))

    for cx, foot, w in ((130, 53, 4), (152, 51, 5), (141, 47, 4)):
        house(cx, foot, w)
    for cx, foot, w in ((192, 90, 4), (203, 92, 3)):
        house(cx, foot, w)
    for a in range(4):                                                                 # the mill
        for r in range(2, 8):
            t = a * pi / 2 + pi / 4
            stroke([(round(163 + r * sin(t)), round(43 - r * sin(t + pi / 2)))], inks(3))
    for y in range(44, 53):
        stroke([(161 - (y > 48), y), (165 + (y > 48), y)], inks(1))
    for name in ("last", "bridge", "first"):                                           # the three towers, behind their lamps
        cx, cy = B.SPOTS[name]
        for y in range(cy - 24, cy - 5):
            stroke([(cx - 3, y), (cx + 3, y)], inks(1))
        for x in range(cx - 5, cx + 6):
            stroke([(x, cy - 24), (x, cy - 21)], inks(2))
        for i in range(6):
            stroke([(cx - 5 + i, cy - 25 - i), (cx + 5 - i, cy - 25 - i)], inks(2))
        stroke([(cx, cy - 32), (cx + 1, cy - 32), (cx + 2, cy - 31)], inks(3))
    for x in (149, 152, 160, 163):                                                     # the chapel's columns
        for y in range(103, 110):
            stroke([(x, y)], inks(1))
        stroke([(x - 1, 102), (x, 102), (x + 1, 102)], inks(2))
    for start, goal in B.LINE:                                                         # and the line itself, dotted in gold
        (ax, ay), (bx, by) = B.SPOTS[start], B.SPOTS[goal]
        long = hypot(bx - ax, by - ay)
        for i in range(int(long)):
            if i % 5 < 3:
                x, y = round(ax + (bx - ax) * i / long), round(ay + (by - ay) * i / long)
                stroke([(x, y)], inks(3))
                stroke([(x, y + 1)], inks(0))
    for y in range(180):                                                               # the frame, carved, with a brass corner at each end
        for x in range(320):
            d = min(x, y, 319 - x, 179 - y)
            if d < 8:
                lit = d == min(x, y)
                s.set_at((x, y), ramp(WOOD, (1, 4.6, 3.8, 3.2, 2.8, 2.2, 4.0, .6)[d] - (0 if lit else .9) + (T.noise(x // 7, y // 7, 95) - .5) * .5))
            if d < 8 and min(x, 319 - x) < 14 and min(y, 179 - y) < 14 and min(x, 319 - x) + min(y, 179 - y) < 17:
                s.set_at((x, y), LEAF_GOLD[2 if d in (1, 2) else 0 if d in (0, 7) else 1])
    T.horn_mark(s, 62, 15, light=LEAF_GOLD[2], dark=LEAF_GOLD[0], beak=LEAF_GOLD[3])
    mark = surface(10, 7)
    T.horn_mark(mark, 0, 0, light=LEAF_GOLD[2], dark=LEAF_GOLD[0], beak=LEAF_GOLD[3])
    s.blit(pygame.transform.flip(mark, True, False), (248, 15))
    return s


def lamp(lit):
    """A lamp let into the board: a brass cup, dark or alight."""
    s = surface(17, 17)
    for y in range(17):
        for x in range(17):
            d = hypot(x - 8, y - 8)
            if lit and d < 8 and d > 3:
                put(s, x, y, (255, 188, 96, round(120 * (1 - d / 8))))
            if d <= 4.4:
                put(s, x, y, LEAF_GOLD[2 if x + y < 15 else 0] if d > 3.1 else
                    (FIRE[3] if d < 1.2 else FIRE[2] if d < 2.3 else FIRE[1]) if lit else ((18, 24, 26) if y < 8 else (34, 44, 44)))
    return s


# Her, seen from a long way off: wool, horn, beak and two legs, going left.
BODY = (".......hhh..", "......hhwww.", "......hhwewb", ".......wwww.", "ww.....www..", ".wwwwwwwww..", ".wwwwwwwww..", "..wwwwwww...")
TOKEN = ((*BODY, "...l...l....", "..l.....l..."), (*BODY, "....l.l.....", "....ll......"))


def token(coat, way, beat):
    s = surface(14, 12)
    light, mid, dark = COATS[coat][0], COATS[coat][2], COATS[coat][5]
    for j, row in enumerate(TOKEN[beat]):
        for i, ch in enumerate(row):
            if ch != ".":
                put(s, 1 + i, 1 + j, {"w": light if j < 5 else mid if j < 7 else dark, "h": (214, 176, 120), "e": T.INK, "b": (240, 158, 60), "l": (200, 118, 48)}[ch])
    soft_outline(s, T.INK, .8)
    return s if way == "right" else pygame.transform.flip(s, True, False)


# --- for the Items menu ------------------------------------------------------------------------------------------------------
def lantern_icon():
    """Nessa's lantern: an iron cage with horn panes, a ring to carry it by, and a curled horn on its cap."""
    s = I.blank()
    for a in range(200):                                                               # the ring
        t = pi + a * pi / 200
        for r in (5.2, 6.0):
            s.set_at((round(15.5 + r * 1.05 * -T.cos(t)), round(8 + r * sin(t))), (*IRON[3 if a < 90 else 2], 255))
    for y in range(8, 13):                                                             # the cap
        half = 2.5 + (y - 8) * 1.5
        for x in range(32):
            if abs(x - 15.5) <= half:
                s.set_at((x, y), (*ramp(LEAF_GOLD, 2.6 - (x - 15.5) / half * 1.2 - (y == 12) * .8), 255))
    for y in range(13, 26):
        for x in range(8, 24):
            bar = x in (8, 9, 22, 23, 15, 16) and y > 12
            d = hypot((x - 15.5) * .9, (y - 20) * .7)
            s.set_at((x, y), (*(ramp(IRON, 2.8 - (x > 14) * .8 - (x > 20) * .7) if bar and not (x in (15, 16) and d < 3) else
                                FIRE[3] if d < 1.7 else FIRE[2] if d < 3.1 else mix(FIRE[1], (250, 206, 130), .4) if d < 5 else (206, 142, 70)), 255))
    for y in range(26, 29):
        for x in range(7 - (y > 26), 25 + (y > 26)):
            s.set_at((x, y), (*ramp(LEAF_GOLD, 2.8 - (x - 7) / 9 - (y - 26) * .5), 255))
    return I.outline(s)


def whistle_icon():
    """A courier's whistle cut from a ram's horn, bound in brass, on a red cord."""
    s = I.blank()
    for i in range(64):                                                                # the cord, looped behind it
        t = i / 63 * 2 * pi
        x, y = round(12 + 8.5 * sin(t)), round(11 - 7 * T.cos(t))
        for k in (0, 1):
            s.set_at((x + k, y), ((196, 58, 48, 255), (132, 34, 36, 255))[(i // 3) % 2])
    horn = ((104, 72, 44), (150, 108, 66), (196, 152, 98), (228, 194, 142), (248, 226, 184))
    for i in range(140):                                                               # the horn: a curve that thins as it turns up
        k = i / 139
        t = .35 + k * 2.2
        cx, cy, r = 15 + 10.5 * T.cos(t), 13 + 11.5 * sin(t), 4.4 - k * 2.6
        for y in range(32):
            for x in range(32):
                d = hypot(x + .5 - cx, y + .5 - cy)
                if d <= r:
                    s.set_at((x, y), (*ramp(horn, 2.6 - ((x + .5 - cx) + (y + .5 - cy)) / r * 1.3 - (int(k * 22) % 4 == 0) * .8), 255))
    for t, r in ((.42, 5.0), (1.35, 4.0), (2.4, 2.4)):                                 # brass at the mouth, the middle and the tip
        cx, cy = 15 + 10.5 * T.cos(t), 13 + 11.5 * sin(t)
        for y in range(32):
            for x in range(32):
                along, across = -(x + .5 - cx) * sin(t) + (y + .5 - cy) * T.cos(t), (x + .5 - cx) * T.cos(t) + (y + .5 - cy) * sin(t)
                if abs(along) < 1.2 and abs(across) <= r:
                    s.set_at((x, y), (*ramp(LEAF_GOLD, 2.4 - across / r * 1.4), 255))
    return I.outline(s)


def license_icon():
    """A card of green leather with a gold edge, the horn on it, and a wax seal on a ribbon."""
    s = I.blank()
    for y in range(6, 25):
        for x in range(4, 28):
            edge = x in (4, 27) or y in (6, 24)
            inner = x in (6, 25) and 7 < y < 23 or y in (8, 22) and 5 < x < 26
            tone = 2.8 - (x - 4) * .05 - (y - 6) * .05 + (T.noise(x, y, 96) - .5) * .5
            s.set_at((x, y), (*(ramp(GREEN, tone + .6) if not edge and not inner else LEAF_GOLD[2 if inner else 1 if x + y > 28 else 3]), 255))
    T.horn_mark(s, 10, 11, light=LEAF_GOLD[2], dark=LEAF_GOLD[1], beak=LEAF_GOLD[3])
    for x in range(10, 21):
        if x % 4:
            s.set_at((x, 20), (*LEAF_GOLD[1], 255))
    for y in range(20, 30):                                                            # the ribbon and its seal
        for x in (21, 22, 24, 25):
            s.set_at((x + (y > 26) * (1 if x > 23 else -1), y), (*((176, 52, 44) if x % 3 else (128, 34, 38)), 255))
    for y in range(32):
        for x in range(32):
            d = hypot(x - 23, y - 21)
            if d <= 3.6:
                s.set_at((x, y), (*ramp(I.RED, 3.2 - (x - 23 + y - 21) * .4 + (2 < d < 2.9) * .6), 255))
    return I.outline(s)


def ledger_icon():
    """The last page of a dispatch ledger, along with some of its spine, and the bottom line pressed hardest."""
    s = I.sheet(7, 4, 25, 29)
    for y in range(7, 26, 2):
        last = y > 22
        for x in range(10, 22 if y % 4 == 3 else 20):
            if I.noise(x, y, 97) > (.05 if last else .28):
                s.set_at((x, y), (*I.CHAR[0 if last else 2], 255))
    for y in range(4, 29):
        for x, tone in ((6, 2), (7, 3), (8, 1)):
            if s.get_at((x + 1, y))[3]:
                s.set_at((x, y), (*WOOD[tone], 255))
    return I.outline(s)


# --- what they sound like ------------------------------------------------------------------------------------------------------
FELT = ((52, 36, 30), (88, 60, 42), (126, 90, 60), (160, 120, 82), (192, 154, 110))


def hat_icon():
    """The Drover's hat, seen from a little above: a wide brim turned up at the sides, and a pinched crown."""
    s = I.blank()
    for y in range(32):
        for x in range(32):
            dx, dy = x + .5 - 16, y + .5 - 21
            sides = max(0, abs(dx) - 9) * .55                                          # the brim lifts at its ends
            brim = (dx / 14.2) ** 2 + ((dy + sides) / 5.4) ** 2
            if brim <= 1:
                s.set_at((x, y), (*ramp(FELT, 2.7 - dx / 12 + (abs(dx) > 11) * .7 - (dy + sides > 2.6) * 1.1), 255))
            half = 7.6 - max(0, 12 - y) * .5 + max(0, y - 17) * .25
            top = 7 + (abs(dx) < 2.2) * 1.6                                            # and the pinch in the top of it
            if top <= y <= 21 - dx * dx * .02 and abs(dx) <= half:
                band = 17.4 <= y + dx * dx * .03 <= 20.4
                s.set_at((x, y), (*(ramp(((70, 30, 30), (120, 46, 40), (168, 74, 54), (206, 116, 84)), 2 - dx / 6) if band else
                                    ramp(FELT, 3.1 - (dx + 3) / half * 1.5 - (abs(dx) < 2.4 and y < 13) * 1.1)), 255))
    for x, y in ((21, 15), (22, 13), (22, 12), (23, 10), (23, 9), (24, 7), (22, 11), (23, 8), (22, 10)):       # one of Button's feathers
        s.set_at((x, y), (250, 226, 184, 255))
        s.set_at((x + 1, y), (214, 172, 120, 255))
    return I.outline(s)


def spurs_icon():
    """One of a pair of courier's spurs: a brass heel, a buckled strap, and a star of a wheel that has never touched a bird."""
    s = I.blank()
    leather = ((58, 32, 26), (92, 52, 36), (132, 80, 50), (172, 114, 72))
    for y in range(32):
        for x in range(32):
            dx, dy = x + .5 - 18.5, y + .5 - 13
            r = hypot(dx, dy * 1.08)
            if 6.4 <= r <= 9.4 and dx < 5:                                             # the heel
                s.set_at((x, y), (*ramp(LEAF_GOLD, 2.6 - (dx + dy) / 9), 255))
            elif 5 <= dx < 10.5 and 5.2 <= abs(dy) <= 8.4:                             # its two arms, and the strap on them
                s.set_at((x, y), (*(ramp(LEAF_GOLD, 1.9 - dy / 9) if dx < 7 else ramp(leather, 2.2 - dy / 8)), 255))
            elif 10 <= dx < 12.4 and abs(dy) <= 8.4:
                s.set_at((x, y), (*ramp(leather, 1.8 - dy / 8), 255))
            along, across = (-dx + dy) * .7071 - 8.6, (dx + dy) * .7071                # the neck, down and away behind
            if 0 <= along < 5.4 and abs(across) < 1.5:
                s.set_at((x, y), (*ramp(LEAF_GOLD, 2.6 - across * .6), 255))
            wx, wy = along - 8, across                                                 # and the wheel
            w = hypot(wx, wy)
            if w < 5.4:
                point = (atan2(wy, wx) / (pi / 4) + 8.5) % 1 - .5
                if w < 2.6 or abs(point) * w * pi / 4 < 1.25 - w * .12:
                    s.set_at((x, y), (*ramp(LEAF_GOLD if w < 1.2 else IRON, 3.4 - w * .35 - (wx + wy) * .12), 255))
    return I.outline(s)


def horn_icon():
    """What the roostwardens blew at dusk: a big ram's horn with silver at both ends."""
    s = I.blank()
    horn = ((58, 44, 48), (96, 76, 72), (142, 116, 100), (190, 162, 134), (226, 204, 172))
    for i in range(200):
        k = i / 199
        t = -.5 + k * 4.0
        cx, cy, r = 16.5 + (10 - k * 3.6) * T.cos(t), 15.5 + (10 - k * 3.6) * sin(t), 5.2 - k * 3.4
        silver = k < .07 or .46 < k < .52 or k > .95
        for y in range(32):
            for x in range(32):
                dx, dy = x + .5 - cx, y + .5 - cy
                if hypot(dx, dy) <= r:
                    s.set_at((x, y), (*(ramp(IRON, 3.4 - (dx + dy) / r * 1.1) if silver else
                                        ramp(horn, 2.7 - (dx + dy) / r * 1.4 - (int(k * 30) % 5 == 0) * .7)), 255))
    return I.outline(s)


def whistle(t):
    """Two notes, the second a fourth above and held, with breath in it; and the hills, a little later."""
    def one(t):
        out = 0.0
        for start, long, pitch in ((0, .15, 1174.7), (.17, .46, 1568.0)):
            u = t - start
            if 0 <= u < long + .2:
                loud = min(1, u / .025) * (1 if u < long else exp(-(u - long) * 22))
                bend = 1 + .012 * exp(-u * 26) * -1 + .003 * sin(2 * pi * 6.2 * u)
                out += loud * (.5 * sin(2 * pi * pitch * bend * u) + .1 * sin(4 * pi * pitch * bend * u)
                               + .09 * (T.noise(int(t * 11000), 3, 5) - .5))
        return out
    return .8 * one(t) + .24 * one(t - .31) + .1 * one(t - .58)


def chirp(t):
    """Half a bleat and half a chirrup: a throaty wobble that turns up at the end."""
    out = 0.0
    for start, long, low, high in ((0, .2, 520, 610), (.24, .28, 560, 1020)):
        u = t - start
        if 0 <= u < long:
            k = u / long
            loud = sin(pi * k) ** .6 * (.72 + .28 * sin(2 * pi * 27 * u))
            phase = 2 * pi * (low * u + (high - low) * u * k / 2)
            out += loud * (.42 * sin(phase) + .24 * sin(2 * phase + .5) + .13 * sin(3 * phase) + .06 * sin(5 * phase))
    return out


def draw(folder=OUT):
    pygame.init()
    for coat in COATS:
        to = folder / coat
        to.mkdir(parents=True, exist_ok=True)
        for way in WAYS:
            for frame in range(3):
                pygame.image.save(standing(dyed(coat, way, frame), way), str(to / f"{way}-{frame}.png"))
            for beat in range(4):
                px, _ = R.stride(way, beat, dyed(coat, way, 0))
                pygame.image.save(standing(px, way), str(to / f"run-{way}-{beat}.png"))
    roost = folder / "roost"
    roost.mkdir(parents=True, exist_ok=True)
    for i, flame in enumerate((None, *FLAMES)):
        pygame.image.save(post(flame), str(roost / f"post-{i}.png"))
    pygame.image.save(board(), str(roost / "board.png"))
    for lit in (False, True):
        pygame.image.save(lamp(lit), str(roost / f"lamp-{'lit' if lit else 'dark'}.png"))
    for coat in COATS:
        for way in ("left", "right"):
            for beat in range(2):
                pygame.image.save(token(coat, way, beat), str(roost / f"token-{coat}-{way}-{beat}.png"))
    icons = ASSETS / "items" / "story"
    for name, art in (("roost_lantern", lantern_icon), ("whistle", whistle_icon), ("license", license_icon), ("ledger", ledger_icon)):
        pygame.image.save(art(), str(icons / f"{name}.png"))
    for name, art in (("drovers_hat", hat_icon), ("couriers_spurs", spurs_icon), ("roostwardens_horn", horn_icon)):
        pygame.image.save(art(), str(ASSETS / "items" / "accessories" / f"{name}.png"))
    write(ASSETS / "audio" / "roost-whistle.wav", 1.5, whistle)
    write(ASSETS / "audio" / "roost-chirp.wav", .56, chirp)


if __name__ == "__main__":
    draw()
    print("The birds and their posts are in", OUT)
