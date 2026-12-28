"""Compile the 3-by-2 road cast atlas into dialogue portraits and battle icons."""

from pathlib import Path

import pygame

from prepare_party_portraits import PANEL, portrait, small


ROOT = Path(__file__).resolve().parent / "assets" / "portraits"
NAMES = ("burr", "tick", "ragwort", "pim", "midge", "cobb")
SMALL = {"burr": (32, 8, 74), "tick": (34, 6, 78), "ragwort": (35, 15, 78)}


def portraits():
    sheet = pygame.image.load(str(ROOT / "road-cast.png"))
    for index, name in enumerate(NAMES):
        rect = pygame.Rect(index % 3 * 512, index // 3 * 512, 512, 512)
        # Match the party's source scale first. Use the same center sample
        # and teal cleanup for dialogue, reserving full averaging for icons.
        panel = pygame.transform.smoothscale(sheet.subsurface(rect), (PANEL, PANEL))
        face = portrait(panel, 0)
        yield name, face
        if name in SMALL:
            yield name + "-22", small(face, SMALL[name])[1]


def main(folder=ROOT / "cast"):
    for name, face in portraits():
        pygame.image.save(face, str(folder / f"{name}.png"))


if __name__ == "__main__":
    main()
