"""The party's portraits: assets/portraits/cast/<hero>.png (128 x 128) for Retri, Temur and Seren,
each with a -64.png for the menus and a -22.png for the battle's turn order.

    python prepare_party_portraits.py

The three were generated together, in the cast's style, as one strip: assets/portraits/party-strip.png,
three panels side by side, each the portrait enlarged three times (Seren's from her concept painting,
assets/portraits/seren-concept.png). This cuts each panel out, samples each of its 128 x 128 pixels
from the middle of its cell, sets the background to the cast's exact teal, and makes the two small
versions: a smooth reduction of the whole, and a close crop of the face (FACE, in portrait pixels).
If the strip is replaced, check PANELS against it.
"""
from pathlib import Path
import sys

import pygame

N = 128
TEAL = (0x00, 0x7E, 0x80)
ROOT = Path(__file__).resolve().parent / "assets" / "portraits"
STRIP = ROOT / "party-strip.png"
OUT = ROOT / "cast"
PANEL = 384                               # each panel's side in the strip
# hero, where their panel starts across the strip, and the square round their face (left, top, side)
PANELS = (("retri", 0, (48, 20, 58)), ("temur", 394, (52, 18, 58)), ("seren", 788, (50, 22, 56)))


def portrait(strip, left):
    """One panel brought to 128 x 128, each pixel from the middle of its cell, its background (and
    anything near that colour, as in gaps in the hair) made the cast's teal."""
    img = [[tuple(strip.get_at((left + int((x + .5) * PANEL / N), int((y + .5) * PANEL / N))))[:3]
            for x in range(N)] for y in range(N)]
    ground = img[0][0]
    for y in range(N):
        for x in range(N):
            if sum((a - b) ** 2 for a, b in zip(img[y][x], ground)) < 24 ** 2:
                img[y][x] = TEAL
    s = pygame.Surface((N, N))
    for y in range(N):
        for x in range(N):
            s.set_at((x, y), img[y][x])
    return s


def small(full, face):
    left, top, side = face
    mid = pygame.transform.smoothscale(full, (64, 64))
    tiny = pygame.transform.smoothscale(full.subsurface((left, top, side, side)).copy(), (22, 22))
    return mid, tiny


def main(folder=OUT, strip=STRIP):
    pygame.init()
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    sheet = pygame.image.load(str(strip))
    for hero, left, face in PANELS:
        full = portrait(sheet, left)
        mid, tiny = small(full, face)
        pygame.image.save(full, str(folder / f"{hero}.png"))
        pygame.image.save(mid, str(folder / f"{hero}-64.png"))
        pygame.image.save(tiny, str(folder / f"{hero}-22.png"))


if __name__ == "__main__":
    main(*sys.argv[1:])
