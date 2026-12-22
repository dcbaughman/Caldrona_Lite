"""Corsair & Senbranka 2026-12-21: emblems, v4g cutlasses, and boarding axes, now playable."""
import hashlib
import json
import random
import struct
import unittest
import zlib
from pathlib import Path

import classes
from classes import BLUE_STONE, EMBLEMS, HOME_STONES, JOBS, SENBRANKA, STONE_PATHS, bind_job
from equipment import CATALOG, can_wear, class_kit, equip

ROOT = Path(__file__).resolve().parent
DATA = json.loads((ROOT / "data" / "corsair_senbranka_assets_20261221.json").read_text(encoding="utf-8"))
EMBLEM_ROWS = DATA["stored_only_emblems"]
WEAPONS = DATA["stored_only"]
NEW_CLASSES = {"Corsair", "Ensifer", "Warden"}
EQUIP_NAME_LIMIT = 24  # game_menu._short(name, 24)
CUTLASS_SET = "corsair-cutlasses-20261221"
AXE_SET = "corsair-boarding-axes-20261221"
# Hashes of the shipped bytes. Cutlasses and boarding axes are the v4g pack
# (ship_corsair_weapons_v4g_20261221). Emblems are unchanged from PR #14.
ASSET_SHA256 = {
    "assets/sync/corsair-emblem.png": "558e5669bf78a1875cd637a1e9896f63db5994517a0b809a4d2fd5cf19a48ccb",
    "assets/sync/ensifer-emblem.png": "eec79cae0db10bf89ee247f562a3edd2488511cc16eca3366180155a660dd95b",
    "assets/sync/warden-emblem.png": "21cdef17ceff1013fcdbc032afb19196adb7caa0f1d92e7e40f2d5dd12350b46",
    "assets/items/corsair/deckhands_cutlass.png": "fa2fc93c9f15e087466a0fbd758609032d9d7523c1e713c318ea093efb0ef159",
    "assets/items/corsair/brass_guard_cutlass.png": "2404232592eaed960bf615ccc9a3c23712c634e2a2bdd4a377c676b4cf92db72",
    "assets/items/corsair/stormsteel_saber.png": "ccdc04a4dbe25a279d991d8b7be2be5f09406195909263b82c917a6b8aa8311a",
    "assets/items/corsair/admirals_cutlass.png": "54e3051916d5f1c0ebb8f23a1d8d19d479ae814e63ae3a4b53831458a65f77b7",
    "assets/items/corsair/deckhands_boarding_axe.png": "382c614791f508e1ee10605911f813c76cbadb47852c8b8ba07bc53063fd59a8",
    "assets/items/corsair/brassbound_boarding_axe.png": "a4fa108db2b0dae80c85d7aac3b048ceb56f634a3c61b974967ae9f7863d04d7",
    "assets/items/corsair/stormsteel_boarding_axe.png": "cef733ff850f71b332c22a824f747400720c7b2d8a9fa9582378c63ab245b084",
    "assets/items/corsair/admirals_boarding_axe.png": "f1d5963c3a9eb62d8ff2c054a9fae8f4b6bd3e484c3adacbcbfc9c32c2504aef",
}
# v1 concept cutlasses this pack replaces. They must not come back.
V1_CUTLASS_SHA256 = {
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
EXPECTED_IDS = {
    CUTLASS_SET: (
        "deckhands_cutlass", "brass_guard_cutlass", "stormsteel_saber", "admirals_cutlass",
    ),
    AXE_SET: (
        "deckhands_boarding_axe", "brassbound_boarding_axe",
        "stormsteel_boarding_axe", "admirals_boarding_axe",
    ),
}
EXPECTED_NAMES = {
    CUTLASS_SET: (
        "Deckhand's Cutlass", "Brass-Guard Cutlass", "Stormsteel Saber", "Admiral's Cutlass",
    ),
    AXE_SET: (
        "Deckhand's Boarding Axe", "Brassbound Boarding Axe",
        "Stormsteel Boarding Axe", "Admiral's Boarding Axe",
    ),
}


def _png_size(path):
    return struct.unpack(">II", path.read_bytes()[16:24])


def _rgba_rows(data):
    """Decode a non-interlaced 8-bit RGBA PNG into rows of RGBA bytes."""
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a png")
    pos = 8
    width = height = None
    idat = b""
    while pos + 8 <= len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        kind = data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if kind == b"IHDR":
            width, height, bit, color, comp, filt, inter = struct.unpack(">IIBBBBB", chunk)
            if (bit, color, comp, filt, inter) != (8, 6, 0, 0, 0):
                raise ValueError(f"unexpected png header {(bit, color, comp, filt, inter)}")
        elif kind == b"IDAT":
            idat += chunk
        elif kind == b"IEND":
            break
    raw = zlib.decompress(idat)
    stride = width * 4
    rows = []
    index = 0
    prev = bytearray(stride)

    def _paeth(left, up, up_left):
        estimate = left + up - up_left
        da, db, dc = abs(estimate - left), abs(estimate - up), abs(estimate - up_left)
        if da <= db and da <= dc:
            return left
        return up if db <= dc else up_left

    for _y in range(height):
        filter_type = raw[index]
        index += 1
        row = bytearray(raw[index:index + stride])
        index += stride
        for x in range(stride):
            left = row[x - 4] if x >= 4 else 0
            up = prev[x]
            up_left = prev[x - 4] if x >= 4 else 0
            if filter_type == 1:
                row[x] = (row[x] + left) & 255
            elif filter_type == 2:
                row[x] = (row[x] + up) & 255
            elif filter_type == 3:
                row[x] = (row[x] + ((left + up) // 2)) & 255
            elif filter_type == 4:
                row[x] = (row[x] + _paeth(left, up, up_left)) & 255
            elif filter_type != 0:
                raise ValueError(f"bad png filter {filter_type}")
        rows.append(row)
        prev = row
    return width, height, rows


def _outer_border_alpha(rows):
    """Alpha values of the 1px outer border."""
    height = len(rows)
    width = len(rows[0]) // 4
    found = []
    for y in range(height):
        for x in range(width):
            if x == 0 or y == 0 or x == width - 1 or y == height - 1:
                found.append(rows[y][x * 4 + 3])
    return found


class CorsairSenbranka20261221Tests(unittest.TestCase):
    def test_counts(self):
        self.assertEqual(len(EMBLEM_ROWS), 3)
        self.assertEqual(len(WEAPONS), 8)
        self.assertEqual({r["path"] for r in EMBLEM_ROWS + WEAPONS}, set(ASSET_SHA256))

    def test_assets_are_32x32_rgba_and_byte_for_byte(self):
        for rel, expected in ASSET_SHA256.items():
            path = ROOT / rel
            self.assertTrue(path.is_file(), rel)
            data = path.read_bytes()
            self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n", rel)
            self.assertEqual(_png_size(path), (32, 32), rel)
            self.assertEqual(data[24], 8, rel)  # bit depth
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
        by_set = {}
        for row in WEAPONS:
            by_set.setdefault(row["set"], []).append(row)
        self.assertEqual(set(by_set), {CUTLASS_SET, AXE_SET})
        for set_id, rows in by_set.items():
            rows = sorted(rows, key=lambda r: r["rung"])
            self.assertEqual(tuple(r["id"] for r in rows), EXPECTED_IDS[set_id])
            self.assertEqual(tuple(r["name"] for r in rows), EXPECTED_NAMES[set_id])
            self.assertEqual([r["rung"] for r in rows], [1, 2, 3, 4])
            self.assertEqual([r["rung_label"] for r in rows],
                             ["early find", "mid find", "late find", "late prize"])
            self.assertEqual([r["price"] for r in rows], [55, 110, 175, 250])
            self.assertEqual([r["signature"] for r in rows], [False, False, False, True])
            kind = "cutlass" if set_id == CUTLASS_SET else "boarding_axe"
            for row in rows:
                self.assertEqual(row["class"], "Corsair")
                self.assertEqual(row["type"], kind)
                self.assertEqual(row["slot"], "weapon")
                self.assertEqual(row["path"], f"assets/items/corsair/{row['id']}.png")
                self.assertIn("v4g", row["art_status"])
                self.assertLessEqual(len(row["name"]), EQUIP_NAME_LIMIT)

    def test_v4g_weapons_keep_a_clear_outer_pixel(self):
        for row in WEAPONS:
            data = (ROOT / row["path"]).read_bytes()
            width, height, rows = _rgba_rows(data)
            self.assertEqual((width, height), (32, 32), row["id"])
            border = _outer_border_alpha(rows)
            self.assertEqual(len(border), 32 * 4 - 4, row["id"])
            self.assertEqual(sum(alpha != 0 for alpha in border), 0, row["id"])

    def test_cutlasses_replaced_the_v1_concepts(self):
        for rel, old in V1_CUTLASS_SHA256.items():
            self.assertNotEqual(ASSET_SHA256[rel], old, rel)
            digest = hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()
            self.assertNotEqual(digest, old, rel)

    def test_classes_are_on_their_stones_with_emblems(self):
        self.assertEqual(STONE_PATHS[BLUE_STONE], ("Seer", "Tidecaller", "Corsair"))
        self.assertEqual(STONE_PATHS[SENBRANKA], ("Saint", "Ensifer", "Warden"))
        self.assertTrue(NEW_CLASSES <= set(JOBS))
        self.assertEqual(set(EMBLEMS), set(JOBS))
        self.assertEqual(EMBLEMS["Corsair"], "corsair-emblem.png")
        self.assertEqual(EMBLEMS["Ensifer"], "ensifer-emblem.png")
        self.assertEqual(EMBLEMS["Warden"], "warden-emblem.png")
        self.assertEqual(classes.DESCRIPTIONS["Corsair"][:6], "Cursar")
        self.assertTrue(classes.DESCRIPTIONS["Ensifer"].startswith("Oath-blade"))
        self.assertEqual(classes.DESCRIPTIONS["Warden"][:7], "Vigilor")
        self.assertNotIn("Corsair", classes.OUTFIT_JOBS)
        self.assertNotIn("Ensifer", classes.OUTFIT_JOBS)
        self.assertNotIn("Warden", classes.OUTFIT_JOBS)

    def test_corsair_weapons_are_equippable_by_corsair_only(self):
        ids = [item_id for group in EXPECTED_IDS.values() for item_id in group]
        for group in EXPECTED_IDS.values():
            self.assertEqual([CATALOG[i].rung for i in group], [1, 2, 3, 4])
            self.assertEqual([CATALOG[i].suggested_price for i in group], [55, 110, 175, 250])
        self.assertEqual(CATALOG["admirals_cutlass"].basic_attack_fx, "sword_strike")
        self.assertEqual(CATALOG["admirals_cutlass"].weapon_type, "cutlass")
        self.assertEqual(CATALOG["admirals_boarding_axe"].basic_attack_fx, "blunt_impact")
        self.assertEqual(CATALOG["admirals_boarding_axe"].weapon_type, "boarding_axe")
        for item_id in ids:
            item = CATALOG[item_id]
            self.assertEqual(item.jobs, ("Corsair",), item_id)
            self.assertTrue(item.icon.startswith("corsair/"), item_id)
            self.assertLessEqual(len(item.name), EQUIP_NAME_LIMIT, item_id)
            for job in JOBS:
                member = {"name": "Tester", "job": job, "hp": 10}
                allowed = job == "Corsair"
                self.assertEqual(can_wear(member, item), allowed, (job, item_id))
                ok, message = equip(member, "weapon", item_id, {item_id: 1}, [member])
                self.assertEqual(ok, allowed, (job, item_id, message))
        for job in JOBS:
            self.assertFalse({item.id for item in class_kit(job)} & set(ids))

    def test_limotex_and_hoods_stay_stored(self):
        self.assertNotIn("Limotex", JOBS)
        for item_id in ("reedbound_flint_knife", "mirestone_dagger", "mirestone_sickle",
                        "travelers_hood", "cutpurse_hood", "seers_hood", "stargazers_cowl"):
            self.assertNotIn(item_id, CATALOG, item_id)

    def test_attune_equip_and_fight(self):
        from dataclasses import replace

        from battle import BattleModel, ENEMIES
        from player_motion import action_motion
        from research import kit_for
        from stats import RETRI, member

        cases = (
            ("Corsair", BLUE_STONE, "admirals_cutlass", "sword"),
            ("Corsair", BLUE_STONE, "admirals_boarding_axe", "mace"),
            ("Ensifer", SENBRANKA, "oathcleaver_falchion", "sword"),
            ("Warden", SENBRANKA, "topazsteel_vigil_spear", "pike"),
        )
        foe = replace(ENEMIES[0], hp=8000)
        for job, stone, weapon, style in cases:
            person = member("Retri", RETRI)
            self.assertTrue(bind_job(person, job, stone), job)
            self.assertEqual((person["job"], person["attuned_stone"]), (job, stone))
            self.assertEqual(HOME_STONES[job], stone)
            ok, message = equip(person, "weapon", weapon, {weapon: 1}, [person])
            self.assertTrue(ok, message)
            self.assertEqual(action_motion(person).style, style)
            person.update(level=30, mp=200, max_mp=200, hp=60,
                          researched=[lesson.id for lesson in kit_for(job)])
            model = BattleModel(foe, party=[person], rng=random.Random(1))
            self.assertTrue(model.command("Attack"), model.message)
            model.reply()
            self.assertTrue(model.command("Guard"), model.message)
            model.reply()
            for lesson in kit_for(job):
                model.pending_reply = False
                model.outcome = None
                model.health[0] = 8000
                self.assertTrue(model.command("Ability", ability_id=lesson.id, target=0),
                                (lesson.id, model.message))
                model.reply()


if __name__ == "__main__":
    unittest.main()
