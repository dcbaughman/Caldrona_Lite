"""Paint Rando and Larvel for the party, from sheets the game already has. Placeholder art.

    python prepare_brothers.py

Their walking sheets (field-cast/rando.png, larvel.png) and portraits are their own. What neither has is a
battle sheet, so each borrows Retri's poses in the outfit of the path he joins on: Rando the Sollers's,
Larvel the Warden's. The gold hair goes to the brothers' brown and loses its spikes, and the outfit takes
the olive and leather they walk about in. Hand-drawn sheets can replace any of these files at the same size.

    field-cast/<name>-<job>.png                                    their own walking sheet again, for the path
    battle/party-profiles/<name>-<job>.png, <name>-unbound.png     battle poses, 80 x 40 cells
    battle/party-profiles/<name>-poses.png                         the 20 body poses, 32 x 32, one column
    battle/sword-layers, battle/equipment-layers                   bodies under a swung weapon
    battle/player-motion/<name>-<job>.png, <name>-unbound.png      the older action sheet
    portraits/cast/<name>-64.png, <name>-22.png                    for the menus and the battle's turn order
"""
from pathlib import Path
import sys

import pygame

import prepare_seren
from fallen_poses import companion
from prepare_party_portraits import small

ROOT = Path(__file__).resolve().parent / "assets"
RETRI_COLUMNS = {"seer": 1, "sollers": 2, "warden": 9}               # his outfits' columns in poses.png
WHO = {
    "rando": {
        "job": "sollers", "face": (42, 30, 56),
        "hair": ((0xd0, 0x9a, 0x5c), (0xa2, 0x68, 0x3a), (0x6e, 0x40, 0x24), (0x3a, 0x20, 0x20)),
        "cloth": {(0x37, 0x33, 0x42): (0x5a, 0x43, 0x23), (0x54, 0x49, 0x5c): (0x7a, 0x70, 0x30),
                  (0x88, 0x72, 0x78): (0x9c, 0x94, 0x4a), (0x21, 0x1d, 0x2e): (0x32, 0x23, 0x2a),
                  (0xbd, 0x82, 0x50): (0xa8, 0x79, 0x4c), (0x18, 0x20, 0x60): (0x32, 0x23, 0x2a)},
    },
    "larvel": {
        "job": "warden", "face": (42, 22, 56),
        "hair": ((0xe2, 0xb0, 0x6a), (0xa2, 0x68, 0x3a), (0x6e, 0x40, 0x24), (0x3a, 0x20, 0x20)),
        "cloth": {(0x32, 0x48, 0x57): (0x5a, 0x43, 0x23), (0x69, 0x7e, 0x88): (0x89, 0x80, 0x37),
                  (0xbf, 0xd0, 0xca): (0xb4, 0xac, 0x62), (0x17, 0x24, 0x33): (0x32, 0x23, 0x2a),
                  (0xdf, 0x80, 0x2d): (0xa8, 0x79, 0x4c), (0x18, 0x20, 0x60): (0x32, 0x23, 0x2a)},
    },
}


def cells(sheet, size, look):
    w, h = sheet.get_size()
    for y in range(0, h, size[1]):
        for x in range(0, w, size[0]):
            prepare_seren.repaint(sheet, (x, y, *size), "left", 0, look["hair"])
    for y in range(h):
        for x in range(w):
            p = tuple(sheet.get_at((x, y)))
            if p[3] and p[:3] in look["cloth"]:
                sheet.set_at((x, y), (*look["cloth"][p[:3]], p[3]))
    return sheet


def pieces(name):
    look = WHO[name]
    job = look["job"]
    load = lambda path: pygame.image.load(str(ROOT / path))

    def battle(folder):
        source = f"battle/{folder}/retri-{job}.png"                  # the older action sheet was never cut for every path
        return cells(load(source if (ROOT / source).is_file() else f"battle/{folder}/retri-unbound.png"), (80, 40), look)

    poses = pygame.Surface((32, 20 * 32), pygame.SRCALPHA)
    poses.blit(load("battle/party-profiles/poses.png"), (0, 0), (RETRI_COLUMNS[job] * 32, 0, 32, 20 * 32))
    profile, sword, layers, motion = (battle(folder) for folder in ("party-profiles", "sword-layers", "equipment-layers", "player-motion"))
    companion(profile, name, job, look["cloth"])
    companion(cells(poses, (32, 32), look), name, job, look["cloth"])
    mid, tiny = small(load(f"portraits/cast/{name}.png"), look["face"])
    return {
        f"field-cast/{name}-{job}.png": load(f"field-cast/{name}.png"),
        f"battle/party-profiles/{name}-{job}.png": profile, f"battle/party-profiles/{name}-unbound.png": profile,
        f"battle/party-profiles/{name}-poses.png": poses,
        f"battle/sword-layers/{name}-{job}.png": sword, f"battle/sword-layers/{name}.png": sword,
        f"battle/equipment-layers/{name}-{job}.png": layers, f"battle/equipment-layers/{name}.png": layers,
        f"battle/player-motion/{name}-{job}.png": motion, f"battle/player-motion/{name}-unbound.png": motion,
        f"portraits/cast/{name}-64.png": mid, f"portraits/cast/{name}-22.png": tiny,
    }


def main(root=ROOT):
    pygame.init()
    for who in WHO:
        for name, picture in pieces(who).items():
            path = Path(root) / name
            path.parent.mkdir(parents=True, exist_ok=True)
            pygame.image.save(picture, str(path))


if __name__ == "__main__":
    main(*sys.argv[1:])
