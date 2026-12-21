"""Corsair & Senbranka 2026-12-21: 3 class emblems and 4 v1 Corsair cutlass icons, all stored only."""
import hashlib
import json
import struct
import unittest
from pathlib import Path

import classes
from classes import EMBLEMS, JOBS, STONE_PATHS
from equipment import CATALOG, class_kit

ROOT = Path(__file__).resolve().parent
DATA = json.loads((ROOT / "data" / "corsair_senbranka_assets_20261221.json").read_text(encoding="utf-8"))
EMBLEM_ROWS = DATA["stored_only_emblems"]
WEAPONS = DATA["stored_only"]
NEW_CLASSES = {"Corsair", "Ensifer", "Warden"}
EQUIP_NAME_LIMIT = 24  # game_menu._short(name, 24)
# Hashes Decorum shipped (ship_corsair_senbranka_20261221, 2026-12-21). Byte for byte.
ASSET_SHA256 = {
    "assets/sync/corsair-emblem.png": "558e5669bf78a1875cd637a1e9896f63db5994517a0b809a4d2fd5cf19a48ccb",
    "assets/sync/ensifer-emblem.png": "eec79cae0db10bf89ee247f562a3edd2488511cc16eca3366180155a660dd95b",
    "assets/sync/warden-emblem.png": "21cdef17ceff1013fcdbc032afb19196adb7caa0f1d92e7e40f2d5dd12350b46",
    "assets/items/corsair/deckhands_cutlass.png": "8db94789d3aa15bfe672924fb2e5df00e8960df09c89b2a1c1fc91fa65831e8c",
    "assets/items/corsair/brass_guard_cutlass.png": "66e5fd8b8e8cfefa8bbdeddff82dd47e147bfd123555fd59717f3522ef88f5a8",
    "assets/items/corsair/stormsteel_saber.png": "f7adf0a4be0b99fa13b0746ac8d5c647199bd7a0d52f50376a507fbcd37dd3fc",
    "assets/items/corsair/admirals_cutlass.png": "e2467aea8ecdc80764ef8aca11bcf6ab7a81a297adad925efa6e9c1ecdae1e48",
}
# Existing files that must stay as they are on main.
EXISTING_EMBLEMS = {
    "seer-emblem.png", "tidecaller-emblem.png", "cutpurse-emblem.png",
    "saint-emblem.png", "weaver-emblem.png", "riqizaurkeis-emblem.png",
}


def _png_size(path):
    return struct.unpack(">II", path.read_bytes()[16:24])


class CorsairSenbranka20261221Tests(unittest.TestCase):
    def test_counts(self):
        self.assertEqual(len(EMBLEM_ROWS), 3)
        self.assertEqual(len(WEAPONS), 4)
        self.assertEqual({r["path"] for r in EMBLEM_ROWS + WEAPONS}, set(ASSET_SHA256))

    def test_assets_are_32x32_rgba_and_byte_for_byte(self):
        for rel, expected in ASSET_SHA256.items():
            path = ROOT / rel
            self.assertTrue(path.is_file(), rel)
            data = path.read_bytes()
            self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n", rel)
            self.assertEqual(_png_size(path), (32, 32), rel)
            self.assertEqual(data[25], 6, rel)  # PNG colour type 6 = RGBA
            self.assertEqual(hashlib.sha256(data).hexdigest(), expected, rel)

    def test_manifest_matches_files(self):
        for row in EMBLEM_ROWS + WEAPONS:
            self.assertTrue(row["stored_only"], row["id"])
            self.assertEqual(row["dest_sha256"], ASSET_SHA256[row["path"]], row["id"])
            self.assertEqual(hashlib.sha256((ROOT / row["path"]).read_bytes()).hexdigest(),
                             row["dest_sha256"], row["id"])

    def test_emblem_rows(self):
        by_id = {r["id"]: r for r in EMBLEM_ROWS}
        self.assertEqual(set(by_id), {"corsair", "ensifer", "warden"})
        self.assertEqual((by_id["corsair"]["stone"], by_id["corsair"]["alias"]), ("Ondastela", "Cursar"))
        self.assertEqual((by_id["ensifer"]["stone"], by_id["ensifer"]["alias"]), ("Senbranka", None))
        self.assertEqual((by_id["warden"]["stone"], by_id["warden"]["alias"]), ("Senbranka", "Vigilor"))
        self.assertEqual(by_id["warden"]["source_file"], "emblems/warden_vigilor_emblem.png")
        for row in EMBLEM_ROWS:
            self.assertEqual(row["path"], f"assets/sync/{row['id']}-emblem.png")

    def test_existing_emblems_are_still_there(self):
        names = {p.name for p in (ROOT / "assets" / "sync").glob("*-emblem.png")}
        self.assertTrue(EXISTING_EMBLEMS <= names)

    def test_weapon_rungs_and_prices(self):
        rows = sorted(WEAPONS, key=lambda r: r["rung"])
        self.assertEqual([r["rung"] for r in rows], [1, 2, 3, 4])
        self.assertEqual([r["price"] for r in rows], [55, 110, 175, 250])
        self.assertEqual([r["signature"] for r in rows], [False, False, False, True])
        for row in rows:
            self.assertEqual(row["class"], "Corsair")
            self.assertEqual(row["path"], f"assets/items/corsair/{row['id']}.png")
            self.assertIn("v1 concept", row["art_status"])
            self.assertLessEqual(len(row["name"]), EQUIP_NAME_LIMIT)

    def test_new_classes_are_not_in_jobs(self):
        self.assertFalse(NEW_CLASSES & set(JOBS))
        for paths in STONE_PATHS.values():
            self.assertFalse(NEW_CLASSES & set(paths))

    def test_classes_and_emblem_map_are_untouched(self):
        self.assertEqual(JOBS, ("Seer", "Tidecaller", "Weaver", "Sollers", classes.RIQIZAURKEIS, "Saint"))
        self.assertEqual(STONE_PATHS[classes.SENBRANKA], ("Saint",))
        self.assertEqual(STONE_PATHS[classes.BLUE_STONE], ("Seer", "Tidecaller"))
        self.assertEqual(set(EMBLEMS), set(JOBS))
        self.assertFalse({Path(v).name for v in EMBLEMS.values()}
                         & {"corsair-emblem.png", "ensifer-emblem.png", "warden-emblem.png"})

    def test_stored_only_weapons_not_in_catalog_or_kits(self):
        ids = {r["id"] for r in WEAPONS}
        self.assertFalse(ids & set(CATALOG))
        for job in JOBS:
            self.assertFalse({item.id for item in class_kit(job)} & ids)
        corsair_dir = "assets/items/corsair/"
        for item in CATALOG.values():
            icon = str(getattr(item, "icon", "") or "")
            self.assertFalse(icon.startswith("corsair/"), item.id)

    def test_nothing_else_references_the_new_assets(self):
        names = [Path(p).name for p in ASSET_SHA256] + [r["id"] for r in WEAPONS]
        skip = {"test_corsair_senbranka_20261221.py"}
        for path in ROOT.glob("*.py"):
            if path.name in skip:
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            for name in names:
                self.assertNotIn(name, text, (path.name, name))
        for path in (ROOT / "data").glob("*.json"):
            if path.name == "corsair_senbranka_assets_20261221.json":
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            for name in names:
                self.assertNotIn(name, text, (path.name, name))


if __name__ == "__main__":
    unittest.main()
