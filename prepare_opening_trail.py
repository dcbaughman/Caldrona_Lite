"""The mountain face over the opening trail, where Retri lights the lamps and Temur goes into the dig.

    python prepare_opening_trail.py         writes assets/opening-trail/

It is the same mountain as the Sunrest fields (prepare_mountain.py): the same layered grey rock, moss on
its ledges and timbers, so the two sides of the ridge look like one place. The trail scene shows only
the foot of it, so the face stands two tiles tall across the top of the screen:
    cliff.png         the face itself across the whole scene, rows 2-3 of the trail, with:
                        - the dig's mouth, a mine adit two tiles tall: heavy posts and a lintel, a second
                          and third set of shoring timbers going back into the dark, trodden earth and
                          shale on its floor running out onto the trail;
                        - its two ends coming forward a row as shoulders of rock, their boulder tops
                          showing, so the mouth sits back in a recess between them;
                        - an ore cart heaped with shale against the face left of the mouth, room for the
                          cave lamp right of it, split pit props stacked further along, and the trodden
                          earth in front of the mouth;
                        - loose shale fanned out at the foot in a few places, boulders, roots hanging over
                          the mouth, and the grass at the foot in the face's shadow.
                      It is drawn 2 px wider than the scene on each side so the rumble can shake it.
    portal-front.png  the mouth's posts and lintel alone, and a shade over the opening that darkens
                      toward the back, laid over the people so Temur walks in under the lintel and
                      fades into the dark.
    shale.png         five chips of shale side by side, the rock the mouth sheds in the rumble.
Light comes from the top left. opening_trail.UNDER_FACE holds the tiles the face stands on: the party
walks on none of them, and on everything the band leaves see-through.
"""
from math import hypot
from pathlib import Path

import pygame

import prepare_town_tiles as T
from grassland import ENTRANCE
from opening_trail import SHOULDERS
from prepare_mountain import GRASS, MOSS, ROCK, SHADE, TIMBER, _top_rock, face_colour, wave

TILE = 16
LEFT, TOP = 22, 2                  # the trail scene's top-left tile (opening_trail.point)
COLS = 20                          # tiles across the scene
MARGIN = 2                         # extra pixels each side, so a shake never shows the edge
W, H = COLS * TILE + MARGIN * 2, 3 * TILE + 7
OUT = Path(__file__).resolve().parent / "assets" / "opening-trail"
EARTH = ((40, 32, 30), (58, 46, 38), (78, 62, 48), (100, 82, 62), (124, 104, 80))
IRON = ((30, 24, 24), (56, 42, 38), (86, 60, 48), (122, 84, 58), (150, 112, 80))   # rusted
DARK = (10, 8, 14)
# The mouth, in band pixels: its middle, the opening's half width, and where its lintel sits.
HALF, LINTEL = 8, 4
FRONT = (HALF + 5) * 2, 2 * TILE   # portal-front.png's size; it sits with its middle on the mouth's
CART, LOGS = ENTRANCE[0] - 2, (ENTRANCE[0] + 3, ENTRANCE[0] + 5)
BOULDERS = ((23, 44, 3), (26, 45, 2), (28, 29, 2), (37, 29, 2), (39, 45, 2), (41, 43, 4))   # (tile, v, radius)
FANS = ((ENTRANCE[0], 1.0), (ENTRANCE[0] - 4, .5), (ENTRANCE[0] + 5, .55), (24, .45), (40, .5))


def at(tx):
    """The band's x for the left edge of a trail tile column."""
    return (tx - LEFT) * TILE + MARGIN


MID = at(ENTRANCE[0]) + TILE // 2


def world(u, v):
    """The field pixel a band pixel stands for, so the rock matches the fields' own mountain."""
    return LEFT * TILE + u - MARGIN, TOP * TILE + v


def shoulder(u):
    """Which shoulder a band column stands under: -1 the left, 1 the right, 0 the recess between."""
    left, right = at(SHOULDERS[0][-1] + 1), at(SHOULDERS[1][0])
    return -1 if u < left else 1 if u >= right else 0


def foot(u):
    """Where the face meets the ground: a ragged line near the bottom of row 3, or of row 4 under a
    shoulder."""
    return 30.5 + (16 if shoulder(u) else 0) + wave(u, 2.3, 1.3) + T.noise(u // 3, 0, 31) * 1.1


def shoulder_lip(u):
    """The top edge of a shoulder's face, near the top of row 3."""
    return 19 + wave(u, 5.2, 1.6) + T.noise(u // 2, 1, 31) * 1.2


def opening(u, v):
    return abs(u + .5 - MID) <= HALF and v >= LINTEL + 4


def face(band):
    top, bottom = world(0, -26)[1], world(0, 32)[1]
    for u in range(W):
        for v in range(min(H, round(foot(u)) + 1)):
            colour = face_colour(*world(u, v), top, bottom)
            colour = T.mix(colour, SHADE, max(0, v - 18) / 14 * .3)   # the light fails toward the foot
            band.set_at((u, v), colour)
    shoulders(band)
    # The rock squared off around the mouth where it was cut back to take the frame.
    for u in range(MID - HALF - 7, MID + HALF + 7):
        for v in range(LINTEL - 2, round(foot(u)) + 1):
            if abs(u + .5 - MID) > HALF + 4:
                d = abs(u + .5 - MID) - HALF - 4
                band.set_at((u, v), T.mix(band.get_at((u, v))[:3], SHADE, .35 * (1 - d / 3)))


def shoulders(band):
    """The two ends of the face come forward a row: the main face behind, then the shoulder's top of
    packed boulders, its lit lip, and its own face down to row 4. The left one's inner end is in shade
    and throws a shadow into the recess; the right one's inner end catches the light."""
    for u in range(W):
        side = shoulder(u)
        if not side:
            continue
        lip = shoulder_lip(u)
        inner = (at(SHOULDERS[0][-1] + 1) - 1 - u) if side < 0 else (u - at(SHOULDERS[1][0]))
        for v in range(10, min(H, round(foot(u)) + 1)):
            x, y = world(u, v)
            if v < lip - 1:
                rim = lip - 1 - v
                if rim > 9 - max(0, 5 - inner):
                    continue                                      # the main face still shows above
                colour = _top_rock(x, y) or ROCK[3]
                if rim > 7 - max(0, 5 - inner):
                    colour = T.mix(colour, SHADE, .45)            # where the top meets the face behind
            elif v < lip:
                colour = T.ramp(ROCK, 5.4)                        # the lit lip
            else:
                colour = face_colour(x, y + 3, y - (v - lip) - 4, y - (v - lip) + 28)
                colour = T.mix(colour, SHADE, max(0, v - lip - 12) / 16 * .3)
            if inner < 2:
                colour = T.mix(colour, SHADE if side < 0 else ROCK[6], .5 if side < 0 else .35)
            band.set_at((u, v), colour)
    left_end = at(SHOULDERS[0][-1] + 1)
    for u in range(left_end, left_end + 6):                       # the left shoulder's shadow in the recess
        for v in range(round(foot(u)) + 1, round(foot(left_end - 1)) + 1):
            if v < H:
                band.set_at((u, v), SHADE + (int(130 - (u - left_end) * 20),))


def roots(band):
    """Roots from the slope above, hanging down over the face beside the mouth."""
    for start, length, drift in ((MID - 16, 11, .25), (MID - 13, 6, -.2), (MID + 15, 9, -.3), (MID + 19, 5, .2)):
        x = float(start)
        for v in range(0, length):
            x += drift * (1 if v % 3 else -1)
            u = round(x)
            band.set_at((u, v), T.ramp(TIMBER, 1.4 if v < length - 2 else .6))
            if v % 4 == 1:
                band.set_at((u + 1, v), T.ramp(MOSS, 2))


def ground_at_foot(band):
    """Shadow on the grass along the foot; gravel where the face meets the ground; shale fanned out
    in a few places, most of it below the mouth, where the dig has been tipping it."""
    for u in range(W):
        f = round(foot(u))
        for v in range(f + 1, H):
            band.set_at((u, v), SHADE + (max(0, int(124 - (v - f) * 19)),))
        for v in (f - 1, f):                                       # gravel along the meeting line
            if T.noise(u, v, 32) > .35:
                band.set_at((u, v), T.ramp(ROCK, 1.6 + T.noise(u, v, 33) * 1.4))
    for tile, weight in FANS:
        cu = at(tile) + 8 + (T.noise(tile, 0, 34) - .5) * 6
        spread, reach = 10 + weight * 14, 3 + weight * 4
        for u in range(int(cu - spread), int(cu + spread) + 1):
            if not 0 <= u < W:
                continue
            fall = (1 - abs(u - cu) / spread) * reach
            for v in range(round(foot(u)) - 1, min(H, round(foot(u) + fall) + 1)):
                n = T.noise(u // 2, v, 35)
                if n < .45 + weight * .15:
                    flake = T.noise(u // 2 + 1, v - 1, 35) >= .45 + weight * .15
                    band.set_at((u, v), T.ramp(ROCK, 4.6 + T.noise(u, v, 36) if flake else 2.2 + T.noise(u, v, 37)))
    for u in range(0, W, 2):                                      # grass tufts in the gaps
        if T.noise(u, 2, 38) > .8:
            v = round(foot(u)) + 2 + int(T.noise(u, 3, 38) * 3)
            for dv, du in ((0, 0), (-1, 0), (-2, 1), (-1, -1)):
                if 0 <= u + du < W and v + dv < H:
                    band.set_at((u + du, v + dv), T.ramp(GRASS, 3 if dv < -1 else 2))


def boulder(band, cu, cv, r):
    for u in range(cu - r, cu + r + 2):                           # the shadow it sits in
        v = cv + round(r * .82) + 1
        if 0 <= u < W and v < H:
            band.set_at((u, v), T.mix(band.get_at((u, v))[:3], SHADE, .55) + (255,))
    for v in range(cv - r - 1, cv + r + 1):
        for u in range(cu - r - 1, cu + r + 2):
            d = hypot((u + .5 - cu) / (r + .6), (v + .5 - cv) / (r * .82 + .5))
            if d <= 1 and 0 <= u < W and 0 <= v < H:
                lean = ((cu - u) + (cv - v)) / max(r, 1)
                tone = 3.4 + lean * 1.1 - d * .8 + (T.noise(u, v, 39) - .5) * .5
                band.set_at((u, v), T.ramp(ROCK, tone) if d < .86 else T.ramp(ROCK, 1.2))
                if v < cv - r * .3 and T.noise(u, v, 40) > .78:
                    band.set_at((u, v), T.ramp(MOSS, 2))


def frame(s, mid, top, inset, light):
    """One set of shoring: two posts and a cap across them. light 1 is the front set, lower further in."""
    left, right = mid - HALF - 3 + inset, mid + HALF + inset * -1
    for v in range(top + 3, 2 * TILE):
        for i in range(3):
            tone = (3.1 - i * 1.0) * light
            s.set_at((left + i, v), T.mix(DARK, T.ramp(TIMBER, tone), light ** .5))
            s.set_at((right + i, v), T.mix(DARK, T.ramp(TIMBER, (2.4 - i * .8) * light), light ** .5))
        if light == 1 and v % 6 == 3:
            s.set_at((left + 1, v), T.ramp(TIMBER, .6))
            s.set_at((right + 1, v), T.ramp(TIMBER, .5))
    for u in range(left - (2 if light == 1 else 0), right + (5 if light == 1 else 3)):
        for dv, tone in enumerate((3.4, 2.5, 1.6, .5)):
            s.set_at((u, top + dv), T.mix(DARK, T.ramp(TIMBER, tone * light + (u % 6 == 0) * -.6), light ** .5))
    if light == 1:
        for u in (left - 2, right + 4):                           # the beam's sawn ends
            s.set_at((u, top + 1), T.ramp(TIMBER, 3.6))
        for u in (left + 1, right + 1):                           # iron pegs through the joints
            s.set_at((u, top + 2), IRON[4])


def mouth(band):
    """The adit: dark going back, two more sets of timbers in it, and its floor of trodden earth."""
    for u in range(MID - HALF, MID + HALF):
        for v in range(LINTEL + 4, 2 * TILE + 1):
            depth = (v - LINTEL - 4) / (2 * TILE - LINTEL - 4)
            if depth < .5:
                colour = T.mix(DARK, (26, 22, 28), depth * 1.2)
            else:                                                 # the floor, lighter toward the trail
                floor = (depth - .5) * 2
                colour = T.mix((26, 22, 28), T.ramp(EARTH, 1.5 + floor * 2.4 + T.noise(u // 2, v, 41) * .8),
                               floor ** .8)
                if T.noise(u, v, 42) > .88:
                    colour = T.mix(colour, ROCK[4], floor)
            band.set_at((u, v), colour)
    frame(band, MID, LINTEL + 8, 4, .34)                           # the third set, deep in the dark
    frame(band, MID, LINTEL + 5, 2, .6)                            # the second
    for v in range(2 * TILE + 1, 3 * TILE + 4):                   # the trodden earth out in front, widening
        out = (v - 2 * TILE) / TILE
        reach = HALF + 1 + out * 9 + wave(v, 7.1, 1.5)
        for u in range(round(MID - reach), round(MID + reach)):
            edge = abs(u + .5 - MID) / reach
            if T.noise(u, v, 43) < 1.15 - edge * .9 - out * .45 and v < H:
                colour = T.ramp(EARTH, 3 + T.noise(u, v, 44) * 1.2 - edge * .8)
                if T.noise(u // 2, v, 48) > .86:
                    colour = T.ramp(ROCK, 3.5 + T.noise(u, v, 49) * 1.5)   # shale trodden in
                band.set_at((u, v), colour)
    frame(band, MID, LINTEL, 0, 1)


def ore_cart(band):
    """A rusted ore cart heaped with shale, pushed back against the face on the left of the mouth."""
    ox, oy = at(CART) + 2, 2 * TILE - 13
    for v in range(0, 4):                                         # the heap above the rim
        for u in range(1 + max(0, 2 - v) * 2, 12 - max(0, 2 - v) * 2):
            if T.noise(u, v, 45) > .15:
                band.set_at((ox + u, oy + v), T.ramp(ROCK, 2.8 + (3 - v) * .4 + T.noise(u, v, 46) * 1.6))
    for v in range(4, 11):                                        # the bin, plank sides banded with iron
        for u in range(0, 13):
            if u in (0, 12) or v in (4, 7, 10):
                tone = 4 if v == 4 else 2.6 - (u > 6) * .6 - (v == 10) * 1.2
                colour = T.ramp(IRON, tone)
            else:
                colour = T.ramp(TIMBER, 2.2 - (u > 6) * .5 - (v - 4) * .08)
            band.set_at((ox + u, oy + v), colour)
    for cu in (ox + 3, ox + 9):                                   # wheels
        for du, dv, c in ((0, 0, 1), (1, 0, 1), (-1, 0, 2), (2, 0, 2), (0, 1, 0), (1, 1, 0)):
            band.set_at((cu + du, oy + 11 + dv), IRON[c])
    for u in range(ox - 1, ox + 14):
        band.set_at((u, oy + 13), T.mix(band.get_at((u, oy + 13))[:3], SHADE, .55))


def logs(band):
    """Split pit props stacked against the face, waiting to go in."""
    left, right = at(LOGS[0]) + 1, at(LOGS[1]) - 2
    for inset, top in ((0, 26), (3, 22), (6, 18)):
        for u in range(left + inset, right - inset):
            for dv in range(4):
                tone = 2.8 - dv * .6 + (T.noise(u // 3, top, 47) - .5) * .5
                band.set_at((u, top + dv), T.ramp(TIMBER, tone))
        for dv in range(4):                                       # the sawn ends, rings showing
            band.set_at((right - inset - 1, top + dv), T.ramp(TIMBER, 3.6 if dv in (1, 2) else 2.6))
        band.set_at((right - inset - 2, top + 2), T.ramp(TIMBER, 1.4))
    for u in range(left - 1, right + 1):
        band.set_at((u, 30), T.mix(band.get_at((u, 30))[:3], SHADE, .5))


def cliff():
    band = T.surface(W, H)
    face(band)
    roots(band)
    ground_at_foot(band)
    for tile, v, r in BOULDERS:
        boulder(band, at(tile) + 8, v, r)
    mouth(band)
    ore_cart(band)
    logs(band)
    return band


def portal():
    """The front timbers again, and over the opening a shade that deepens toward the back."""
    s = T.surface(*FRONT)
    mid = FRONT[0] // 2
    for u in range(mid - HALF, mid + HALF):
        for v in range(LINTEL + 4, 2 * TILE):
            depth = 1 - (v - LINTEL - 4) / (2 * TILE - LINTEL - 12)
            if depth > 0:
                s.set_at((u, v), DARK + (int(235 * min(1, depth) ** 1.3),))
    frame(s, mid, LINTEL, 0, 1)
    return s


def shale():
    """Five chips of shale, 6 px each: flat flakes lit along their top edge."""
    atlas = T.surface(30, 6)
    shapes = ((1, 1, 5, 4), (0, 2, 6, 5), (1, 0, 4, 5), (0, 1, 5, 4), (1, 2, 6, 5))
    for i, (x0, y0, x1, y1) in enumerate(shapes):
        for y in range(y0, y1):
            for x in range(x0, x1):
                if (x, y) in ((x0, y0), (x1 - 1, y1 - 1)):
                    continue
                tone = 4.6 if y == y0 else 3.2 - (y - y0) * .5 + (x == x0) * .6
                atlas.set_at((i * 6 + x, y), T.ramp(ROCK, tone))
        atlas.set_at((i * 6 + x1 - 1, y1 - 2), ROCK[1])
    return atlas


def main():
    pygame.init()
    OUT.mkdir(parents=True, exist_ok=True)
    pygame.image.save(cliff(), str(OUT / "cliff.png"))
    pygame.image.save(portal(), str(OUT / "portal-front.png"))
    pygame.image.save(shale(), str(OUT / "shale.png"))


if __name__ == "__main__":
    main()
