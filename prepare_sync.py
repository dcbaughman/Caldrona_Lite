"""Build the game's Sync cards and three-frame reveals from the four transparent relics.

Run this module after replacing art in assets/astral/sources. The game only needs
the small PNGs at the top of assets/astral. Card edges, silhouettes and auras all
follow the same cut of the glass, including the spaces in Senbranka's ring.
"""
from pathlib import Path

import pygame

ASTRAL = Path(__file__).resolve().parent / "assets" / "astral"
SIZE = 64
OUTLINE = (8, 7, 11, 255)
SILHOUETTE = (47, 64, 111, 255)  # Still visible against the selected card.
# The two broadest stones need slightly less height to balance the narrow pair.
#                 glass height, light
STONES = {
    "ondastela": (54, (64, 189, 255)),
    "noktakoro": (54, (172, 98, 255)),
    "senbranka": (52, (255, 231, 150)),
    "granina":   (50, (255, 94, 63)),
}


def _glass(source, height):
    """Fit the painted area, ignoring transparent padding and stray faint pixels."""
    bounds = source.get_bounding_rect(128)
    width = round(bounds.width * height / bounds.height)
    if max(width, height) > SIZE - 10:
        raise ValueError("Leave space for the outline and four pixels of light.")
    # Average the covered pixels only. Otherwise the transparent matte bleeds
    # into the tips and turns fine details such as the gold ring muddy.
    # premul_alpha needs contiguous rows, even for a crop inside a wider image.
    crop = source.subsurface(bounds).copy()
    small = pygame.transform.smoothscale(crop.premul_alpha(), (width, height))
    glass = pygame.Surface((SIZE, SIZE), pygame.SRCALPHA)
    left, top = (SIZE - width + 1) // 2, (SIZE - height) // 2
    for y in range(height):
        for x in range(width):
            r, g, b, a = small.get_at((x, y))
            if a >= 112:
                rgb = tuple(min(255, round(v * 255 / a)) for v in (r, g, b))
                glass.set_at((left + x, top + y), rgb)
    # Restore the fine seams between facets lost to averaging. Only sharpen
    # inside the silhouette so there is no bright fringe along the ink.
    result = glass.copy()
    for y in range(top, top + height):
        for x in range(left, left + width):
            tone = glass.get_at((x, y))
            if not tone.a:
                continue
            around = [glass.get_at(p) for p in ((x-1, y), (x+1, y), (x, y-1), (x, y+1))]
            if all(px.a for px in around):
                result.set_at((x, y), tuple(max(0, min(255, round(v + .6 * (v - sum(channel) / 4))))
                                            for v, channel in zip(tone, zip(*around))))
    return result


def _expand(mask):
    """Grow the contour by one native pixel."""
    out = mask.copy()
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        out.draw(mask, (dx, dy))
    return out


def _paint(mask, color):
    return mask.to_surface(setcolor=color, unsetcolor=(0, 0, 0, 0))


def _reveal(card, edge, color, frame):
    """Pulse light from the rim while the cut and dark outline stay still."""
    rings = []
    for alpha in (148, 85, 38, 13):
        edge = _expand(edge)
        rings.append((edge, round(alpha * (.65, 1, 1.4)[frame])))
    out = pygame.Surface((SIZE, SIZE), pygame.SRCALPHA)
    for band, alpha in reversed(rings):
        out.blit(_paint(band, (*color, alpha)), (0, 0), special_flags=pygame.BLEND_RGBA_MAX)
    out.blit(card, (0, 0))
    return out


def draw(folder=ASTRAL):
    folder.mkdir(parents=True, exist_ok=True)
    for name, (height, color) in STONES.items():
        body = _glass(pygame.image.load(ASTRAL / "sources" / f"{name}.png"), height)
        mask = pygame.mask.from_surface(body)
        edge = _expand(mask)
        card = _paint(edge, OUTLINE)
        card.blit(body, (0, 0))
        pygame.image.save(card, folder / f"{name}-card.png")
        pygame.image.save(_paint(edge, SILHOUETTE), folder / f"{name}-card-shape.png")
        pygame.image.save(_paint(mask, SILHOUETTE), folder / f"{name}-shape.png")
        for frame in range(3):
            art = _reveal(card, edge, color, frame)
            pygame.image.save(art, folder / f"{name}-{frame}.png")
            if name == "granina" and frame == 1:
                pygame.image.save(art, folder / "granina.png")


if __name__ == "__main__":
    draw()
