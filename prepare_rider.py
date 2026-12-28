"""Draw Claret, Emeric's maroon sheep-bird, and Emeric in her saddle: assets/mounts/claret/.

She is the farm's own sheep-bird (assets/mounts/sheep-bird, the user's design, as prepare_town_tiles.py brings it
down to the town's size) with her wool dyed. The mount sheet only stands and breathes, so her stride is made here:
the two legs swing, and the rest of her rises between steps. Whoever is in the saddle is the top half of Emeric's
field sheet, his own or the stand-in's, so a new emeric.png needs only this run again (import_townsfolk.py does).

    right-<0..2>.png          hitched, breathing: 32x32, as the farm's birds are
    ride-<way>-<0..3>.png     ridden, at the size of the screen: she is drawn at the town's 3 to a dot, the same as
                              the birds in the pen, and he is drawn at a person's 2, the same as the party
    rail.png                  the post she is tied to
"""
from pathlib import Path

import pygame

import townsfolk
from field_actors import SPRITE_SCALE as PERSON, TILE_PIXELS
from prepare_town_tiles import _bird_frames, ground_shadow, soft_outline

ASSETS = Path(__file__).resolve().parent / "assets"
OUT = ASSETS / "mounts" / "claret"
BIRD = 3                                # screen pixels to one of her dots
SIZE = 32 * BIRD
HEADROOM = 12                           # over a ridden picture's 32x32, for his hat
# A ridden picture is placed by its middle, like a person's. Its feet come to the bottom of the tile.
RIDDEN = (SIZE, 2 * (HEADROOM + SIZE - TILE_PIXELS // 2))
LEGS = 23                               # her legs are the rows from here down
# Cream wool to maroon, light to dark. Horn, beak, saddle and feet stay as they are.
WOOL = {(249, 206, 145): (186, 70, 74), (235, 187, 126): (164, 54, 64), (219, 163, 105): (142, 42, 56), (196, 143, 97): (118, 33, 48),
        (166, 116, 77): (94, 26, 41), (137, 107, 75): (94, 26, 41), (131, 98, 67): (84, 24, 38), (124, 88, 57): (84, 24, 38),
        (114, 79, 54): (72, 21, 34), (100, 66, 45): (64, 20, 31)}
CLOAK, HEM = ((66, 18, 38), (98, 26, 50), (132, 38, 62)), (222, 158, 54)
TROUSERS, BOOT, INK = ((44, 52, 92), (74, 88, 140)), ((112, 58, 36), (156, 92, 52)), (30, 20, 34)
# Each beat of the stride: (how far she has risen, the near leg's (dx, dy), the far leg's), ahead being negative.
SIDE = ((0, (-2, 0), (2, 0)), (1, (0, -1), (-1, 0)), (0, (2, 0), (-2, 0)), (1, (-1, 0), (0, -1)))
BACK = ((0, (0, -2), (0, 0)), (1, (0, 0), (0, 0)), (0, (0, 0), (0, -2)), (1, (0, 0), (0, 0)))
SADDLE = {"left": (20, 12), "right": (11, 12), "up": (15, 14)}     # where the rider's hips come to, on her
ROWS = {"down": 0, "left": 1, "right": 2, "up": 3}
HIPS = 16                               # a field sheet's rows from the hat down to there


def pixels(picture):
    """{(x, y): colour} of everything solid: the shadow under her is drawn again afterwards."""
    return {(x, y): tuple(picture.get_at((x, y)))[:3] for y in range(picture.get_height()) for x in range(picture.get_width())
            if picture.get_at((x, y))[3] > 200}


def claret(way, frame):
    return {spot: WOOL.get(colour, colour) for spot, colour in pixels(_bird_frames()[way, frame]).items()}


def picture(px, high=32, wide=11):
    out = pygame.Surface((32, high), pygame.SRCALPHA)
    for (x, y), colour in px.items():
        if 0 <= x < 32 and 0 <= y < high:
            out.set_at((x, y), (*colour, 255))
    ground_shadow(out, 18, high - 2, wide, 1.6)
    return out


def stride(way, beat, body=None):
    """({pixels}, how far she has risen) at one beat of her run. Claret, unless it is somebody else's body."""
    rise, near, far = (SIDE if way in ("left", "right") else BACK)[beat]
    body = body or claret(way, 0)
    middle = 15.5 if way != "right" else 15.5
    ahead = -1 if way == "right" else 1
    out = {}
    for (x, y), colour in body.items():
        if y >= LEGS:
            dx, dy = near if (x < middle) == (way != "right") else far
            if y + dy >= LEGS - 1:
                out[x + dx * ahead, y + dy] = colour
    out.update({(x, y - rise): colour for (x, y), colour in body.items() if y < LEGS})
    if rise:                                                 # nothing between the wool and the legs when she is up
        out.update({(x, LEGS - 1): colour for (x, y), colour in list(out.items()) if y == LEGS and (x, LEGS - 1) not in out})
    return out, rise


def inked(part):
    """The part with a line round it, as everybody's own sprite has."""
    line = {(x + dx, y + dy): INK for x, y in part for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))}
    return {**line, **part}


def rider(way):
    """The rider as far as the hips, and a leg down her side, in a person's dots from the saddle."""
    sheet = pygame.image.load(str(ASSETS / "field-cast" / f"{townsfolk.sheet(ASSETS, 'emeric')}.png"))
    cell = pixels(sheet.subsurface((0, ROWS[way] * 24, 16, 24)))
    out = {(x - 8, y - HIPS): colour for (x, y), colour in cell.items() if y < HIPS}
    if way in ("left", "right"):
        s = -1 if way == "left" else 1
        leg = {(s * dx, y): TROUSERS[shade] for y, row in enumerate(((-2, 2), (-2, 4), (0, 5), (2, 5), (3, 5)))
               for shade, dx in ((dx == row[1], dx) for dx in range(row[0], row[1] + 1))}
        leg.update({(s * dx, y): BOOT[dx == 5 and y < 7] for y, row in ((5, (3, 5)), (6, (3, 5)), (7, (3, 7))) for dx in range(row[0], row[1] + 1)})
        out = {**inked(leg), **out}
    return out


def flying(way, beat):
    """The cloak behind him, on the wind, in the same dots, with its gold hem."""
    dark, mid, light = CLOAK
    lift = (0, 1, 2, 1)[beat]
    out = {}
    if way in ("left", "right"):
        s = 1 if way == "left" else -1
        for i in range(13):
            top, deep = -7 + i // 3 - (i * lift) // 6, 5 - i // 5
            for j in range(deep + 1):
                out[s * (3 + i), top + j] = HEM if j == deep or i == 12 else light if j == 0 else dark if (i + beat) % 5 == 4 else mid
    elif way == "up":
        for y in range(-7, 6):
            wide = 4 + (y + 8) // 4
            sway = (0, 1, 0, -1)[beat] if y > 0 else 0
            for x in range(-wide, wide):
                out[x + sway, y] = HEM if y == 5 else light if x == -wide else dark if x == wide - 1 or (x == 0 and y > -3) else mid
    return inked(out)


def ridden(way, beat):
    bird, rise = stride(way, beat)
    out = pygame.Surface(RIDDEN, pygame.SRCALPHA)
    out.blit(pygame.transform.scale_by(picture(bird), BIRD), (0, HEADROOM))
    x0, y0 = SADDLE[way]
    man = rider(way)
    if way == "up":                                          # from behind, the cloak hides all of him below the collar
        man = {(x, y): colour for (x, y), colour in man.items() if y < -6}
    for part in (flying(way, beat), man):
        for (x, y), colour in part.items():
            out.fill((*colour, 255), (x0 * BIRD + x * PERSON, HEADROOM + (y0 - rise) * BIRD + y * PERSON, PERSON, PERSON))
    return out


def rail():
    """A post and a bar, worn pale where the reins go, with a loop of rein over it."""
    s = pygame.Surface((16, 20), pygame.SRCALPHA)
    dark, mid, pale = (84, 52, 34), (124, 80, 50), (168, 118, 76)
    for x in (2, 11):
        for y in range(5, 19):
            for i, colour in enumerate((pale, mid, dark)):
                s.set_at((x + i, y), colour)
        for i in range(3):
            s.set_at((x + i, 4), pale)
    for x in range(0, 16):
        for y, colour in ((7, pale), (8, mid), (9, dark)):
            s.set_at((x, y), colour)
    for x, y in ((6, 7), (6, 8), (6, 9), (6, 10), (7, 11), (8, 10), (8, 9), (8, 8), (8, 7), (7, 6)):
        s.set_at((x, y), (72, 21, 34))
    soft_outline(s, lit_mix=.3)
    ground_shadow(s, 8, 19, 7, 1.2)
    return s


def draw(folder=OUT):
    folder.mkdir(parents=True, exist_ok=True)
    save = lambda art, name: pygame.image.save(art, str(folder / f"{name}.png"))
    for frame in range(3):
        save(picture(claret("right", frame)), f"right-{frame}")
    for way in ("left", "up"):
        for beat in range(4):
            save(ridden(way, beat), f"ride-{way}-{beat}")
    save(rail(), "rail")


if __name__ == "__main__":
    draw()
    print("Claret, and Emeric riding her, are in", OUT)
