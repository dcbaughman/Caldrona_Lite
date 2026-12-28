"""Paint Seren, the enchanter who joins in the Hushwood, from Retri's Seer sheets. Placeholder art.

    python prepare_seren.py

Seren walks and fights in Retri's Seer poses, so every frame, layer and swing track already lines up.
Each frame is repainted: Retri's gold hair turns crimson, its spikes trimmed into a smooth crown,
and let fall long, over her shoulders from the front and down her back from the side and behind; the
Seer's blue coat turns to the High Order's ivory, its blue glass trim kept. Hand-drawn sheets can
replace any of these files at the same size.

    field-cast/seren.png, seren-seer.png                      walking, 4 directions x 9 frames
    battle/party-profiles/seren-seer.png, seren-unbound.png   battle poses, 80 x 40 cells
    battle/party-profiles/seren-poses.png                     the 20 body poses, 32 x 32, one column
    battle/sword-layers/seren-seer.png, seren.png             bodies under a swung sword
    battle/equipment-layers/seren-seer.png, seren.png         bodies under every other weapon
    battle/player-motion/seren-seer.png, seren-unbound.png    the older action sheet
    (her portrait is prepare_party_portraits.py's)
                                                              her walking sprite's head, blown up 7x
"""
from pathlib import Path
import sys

import pygame
from fallen_poses import companion

ROOT = Path(__file__).resolve().parent / "assets"
OUTLINE = (0x18, 0x14, 0x20)
HAIR = {(0xff, 0xe8, 0x88): 0, (0xf8, 0xbb, 0x30): 1, (0xc8, 0x78, 0x18): 2}
SEREN_HAIR = ((0xf2, 0x8a, 0x78), (0xc8, 0x40, 0x44), (0x8e, 0x24, 0x3a), (0x5c, 0x16, 0x30))
SKIN = {(0xf8, 0xc0, 0x88), (0xc8, 0x68, 0x38)}
ROBE = {                                      # the Seer's blues, as the Order's ivory and plum
    (0x20, 0x15, 0x45): (0x2e, 0x22, 0x3a),
    (0x34, 0x34, 0x80): (0x6c, 0x5e, 0x84),
    (0x30, 0x38, 0x78): (0x6c, 0x5e, 0x84),
    (0x50, 0x4f, 0xa8): (0xb8, 0xae, 0xc8),
    (0x50, 0x58, 0xa8): (0xb8, 0xae, 0xc8),
    (0x90, 0x84, 0xed): (0xec, 0xe6, 0xf0),
    (0x80, 0x98, 0xd0): (0xec, 0xe6, 0xf0),
    (0x18, 0x20, 0x60): (0x2e, 0x22, 0x3a),
    (0x46, 0x39, 0x6e): (0x7a, 0x6a, 0x8c),
}
CLEAR = (0, 0, 0, 0)


def rgb(s, x, y):
    return tuple(s.get_at((x, y)))[:3]


def opaque(s, x, y):
    w, h = s.get_size()
    return 0 <= x < w and 0 <= y < h and s.get_at((x, y))[3] > 0


def head_hair(s, box):
    """The head's own hair in a cell: its biggest patch of hair colours (buckles share them)."""
    x0, y0, w, h = box
    hair = {(x, y) for y in range(y0, y0 + h) for x in range(x0, x0 + w)
            if opaque(s, x, y) and rgb(s, x, y) in HAIR}
    patches = []
    while hair:
        seed = hair.pop()
        patch, todo = {seed}, [seed]
        while todo:
            x, y = todo.pop()
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    q = (x + dx, y + dy)
                    if q in hair:
                        hair.discard(q)
                        patch.add(q)
                        todo.append(q)
        patches.append(patch)
    return max(patches, key=len) if patches else set()


def repaint(s, box, facing, length, shades=SEREN_HAIR):
    """Seren's hair on one cell of a sheet facing this way, falling up to `length` px."""
    x0, y0, w, h = box
    inside = lambda p: x0 <= p[0] < x0 + w and y0 <= p[1] < y0 + h
    hair = head_hair(s, box)
    if len(hair) < 12:
        return
    top, bottom = min(y for _, y in hair), max(y for _, y in hair)
    left, right = min(x for x, _ in hair), max(x for x, _ in hair)
    lying = right - left > (bottom - top) * 1.4
    # Trim the spikes: hair in the crown with few hair neighbours goes, three times over.
    for _ in range(3):
        gone = {(x, y) for x, y in hair if y <= top + (bottom - top) * .55
                and sum((x + dx, y + dy) in hair for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy) <= 3}
        for p in gone:
            s.set_at(p, CLEAR)
        hair -= gone
    for y in range(y0, y0 + h):                                 # outline left floating where a spike was
        for x in range(x0, x0 + w):
            if opaque(s, x, y) and rgb(s, x, y) == OUTLINE and y <= top + (bottom - top) * .6:
                if not any(opaque(s, x + dx, y + dy) and rgb(s, x + dx, y + dy) != OUTLINE
                           for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    s.set_at((x, y), CLEAR)
    # Long hair, over the shoulders from the front, down the back from the side and behind.
    lowest = {}
    for x, y in hair:
        lowest[x] = max(lowest.get(x, -1), y)
    xs = sorted(lowest)
    left, right = xs[0], xs[-1]
    fall = set()
    for x in ([] if lying else xs):
        if facing == "down":
            take = x <= left + 1 or x >= right - 1
        elif facing == "up":
            take = True
        elif facing == "left":                                  # the back of the head is on the right
            take = x >= right - 2
        else:
            take = x <= left + 2
        if not take:
            continue
        for dy in range(1, length + 1):
            p = (x, lowest[x] + dy)
            if not inside(p) or (opaque(s, *p) and rgb(s, *p) in SKIN):
                break
            fall.add(p)
    for x, y in hair - fall:
        s.set_at((x, y), (*shades[HAIR[rgb(s, x, y)]], 255))
    hair |= fall
    for x, y in fall:
        edge = (x - 1, y) not in hair or (x + 1, y) not in hair
        s.set_at((x, y), (*shades[3 if edge else 2], 255))
    for x, y in list(hair):                                     # close the outline round it
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            p = (x + dx, y + dy)
            if inside(p) and not opaque(s, *p):
                s.set_at(p, (*OUTLINE, 255))


def robe(s):
    w, h = s.get_size()
    for y in range(h):
        for x in range(w):
            p = s.get_at((x, y))
            if p[3] and tuple(p)[:3] in ROBE:
                s.set_at((x, y), (*ROBE[tuple(p)[:3]], p[3]))


def cells(s, size, facing, length, rows=None):
    w, h = s.get_size()
    for y in range(0, h, size[1]):
        for x in range(0, w, size[0]):
            repaint(s, (x, y, *size), facing(y // size[1]) if callable(facing) else facing, length)
    robe(s)
    return s


def field():
    s = pygame.image.load(str(ROOT / "field-cast" / "retri-seer.png"))
    return cells(s, (16, 24), lambda row: ("down", "left", "right", "up")[row], 6)


def poses():
    """Retri's Seer column of the compact pose sheet, as Seren's own one-column sheet."""
    sheet = pygame.image.load(str(ROOT / "battle" / "party-profiles" / "poses.png"))
    column = 1                                                   # unbound, seer, ...
    out = pygame.Surface((32, 20 * 32), pygame.SRCALPHA)
    out.blit(sheet, (0, 0), (column * 32, 0, 32, 20 * 32))
    return companion(cells(out, (32, 32), "left", 7), "seren", "seer", ROBE)


def battle(folder, name):
    s = pygame.image.load(str(ROOT / "battle" / folder / name))
    return cells(s, (80, 40), "left", 8)


def pieces():
    walk = field()
    profile = battle("party-profiles", "retri-seer.png")
    companion(profile, "seren", "seer", ROBE)
    sword = battle("sword-layers", "retri-seer.png")
    layers = battle("equipment-layers", "retri-seer.png")
    motion = battle("player-motion", "retri-seer.png")
    return {
        "field-cast/seren.png": walk, "field-cast/seren-seer.png": walk,
        "battle/party-profiles/seren-seer.png": profile, "battle/party-profiles/seren-unbound.png": profile,
        "battle/party-profiles/seren-poses.png": poses(),
        "battle/sword-layers/seren-seer.png": sword, "battle/sword-layers/seren.png": sword,
        "battle/equipment-layers/seren-seer.png": layers, "battle/equipment-layers/seren.png": layers,
        "battle/player-motion/seren-seer.png": motion, "battle/player-motion/seren-unbound.png": motion,
    }


def main(root=ROOT):
    pygame.init()
    for name, picture in pieces().items():
        path = Path(root) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        pygame.image.save(picture, str(path))


if __name__ == "__main__":
    main(*sys.argv[1:])
