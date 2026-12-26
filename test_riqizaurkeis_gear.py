"""Riqizaurkeis gear: 4 wands and 4 reliquary off-hands locked to the job."""
import hashlib
import json
from dataclasses import replace
import unittest
from pathlib import Path

from classes import JOBS, OUTFIT_JOBS, RIQIZAURKEIS
from equipment import (CATALOG, LIVE_ARMS, RIQIZAURKEIS_GEAR, RIQIZAURKEIS_JOB, SIGNATURE, can_wear, class_kit,
                       equip, stat_value)
from items import gear_icon

ROOT = Path(__file__).resolve().parent
GEAR = json.loads((ROOT / "data" / "riqizaurkeis_gear.json").read_text(encoding="utf-8"))["weapons"]
WANDS = ("mourners_ash_wand", "cypress_grave_wand", "tithe_iron_hornbeam_wand", "sepulchre_wand")
OFF_HANDS = ("iron_banded_casket", "pewter_pyx", "silver_chasse_reliquary", "black_reliquary")
# Hashes Decorum approved for the 8 icons (casket is variant A). Byte for byte.
ICON_SHA256 = {
    "mourners_ash_wand": "c3d96f5499284f674ec8e38d4900edad470fd936f8542062e07e8d461c3889cb",
    "cypress_grave_wand": "4f7ea057db9411a8fb0754994c6a8f701d144f1847f913e5912cd88cb2bea4cb",
    "tithe_iron_hornbeam_wand": "16826819b776c5df78eee4afb89ceffcc16514e3786ce5db7e342316803520f9",
    "sepulchre_wand": "b87c4b298799a0a2c9d862356b359e5348d3e5521527e36ecaa172c96eaaa1d4",
    "iron_banded_casket": "e6c2263b2c6d2ccedd8948de2d09268abddce9169c85b76963c8c86eebcab887",
    "pewter_pyx": "b580bbf3bf4afdcf555968a2f43c19081b00e0f5a21a6e2953157c0f5864ca87",
    "silver_chasse_reliquary": "e91341d8aef6e4dfdf2df41b564f7234ad434ede641192763eb8a5023132c111",
    "black_reliquary": "820b69f47f112c372976f1ff0501aaa8ac578a5dccd8545681a772698a334af6",
}
EQUIP_NAME_LIMIT = 24  # game_menu._short(name, 24)


def _png_size(path):
    data = Path(path).read_bytes()
    return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")


class RiqizaurkeisGearTests(unittest.TestCase):
    def test_eight_items_in_the_right_slots_locked_to_riqizaurkeis(self):
        self.assertEqual(RIQIZAURKEIS_JOB, RIQIZAURKEIS)
        self.assertIn(RIQIZAURKEIS, JOBS)
        self.assertIn(RIQIZAURKEIS, OUTFIT_JOBS)
        self.assertEqual(list(RIQIZAURKEIS_GEAR), list(WANDS + OFF_HANDS))
        self.assertEqual(len(GEAR), 8)
        for item_id in WANDS:
            self.assertEqual(CATALOG[item_id].slot, "weapon", item_id)
            self.assertEqual(CATALOG[item_id].weapon_type, "wand", item_id)
        for item_id in OFF_HANDS:
            self.assertEqual(CATALOG[item_id].slot, "shield", item_id)
        for item_id, item in RIQIZAURKEIS_GEAR.items():
            if item_id in LIVE_ARMS:                 # the catalogue's copy has its live stats, and the rest is the pack's
                self.assertEqual(replace(CATALOG[item_id], bonuses=item.bonuses, element=item.element), item)
            else:
                self.assertIs(CATALOG[item_id], item)
            self.assertEqual(item.jobs, (RIQIZAURKEIS,))
            self.assertEqual(item.characters, ())

    def test_rungs_and_prices_ladder_with_signatures_on_top(self):
        for group in (WANDS, OFF_HANDS):
            self.assertEqual([CATALOG[i].rung for i in group], [1, 2, 3, 4])
            self.assertEqual([CATALOG[i].suggested_price for i in group], [55, 110, 175, 250])
        self.assertEqual(CATALOG["iron_banded_casket"].rung, 1)  # starter
        self.assertEqual(CATALOG["sepulchre_wand"].rung, 4)
        self.assertEqual(CATALOG["black_reliquary"].rung, 4)

    def test_only_riqizaurkeis_can_equip_them(self):
        for job in (*JOBS, None, "Unbound", "Cutpurse", "Saint Warrior"):
            for item_id, item in RIQIZAURKEIS_GEAR.items():
                member = {"name": "Tester", "job": job, "hp": 10}
                ok, message = equip(member, item.slot, item_id, {item_id: 1}, [member])
                self.assertEqual(can_wear(member, item), job == RIQIZAURKEIS, (job, item_id))
                self.assertEqual(ok, job == RIQIZAURKEIS, (job, item_id, message))

    def test_only_the_stats_in_live_arms_are_live(self):
        member = {"name": "Tester", "job": RIQIZAURKEIS, "hp": 10, "magic": 9, "defense": 4}
        before = {s: stat_value(member, s, 0) for s in ("magic", "defense", "magic_defense", "max_hp")}
        member["equipment"] = {"weapon": "sepulchre_wand", "shield": "black_reliquary"}
        after = {s: stat_value(member, s, 0) for s in before}
        live = [LIVE_ARMS[item][0] for item in member["equipment"].values()]
        self.assertEqual({s: before[s] + sum(b.get(s, 0) for b in live) for s in before}, after)
        for item in RIQIZAURKEIS_GEAR.values():
            self.assertEqual(item.bonuses, {}, item.id)

    def test_existing_lineup_and_class_kits_are_untouched(self):
        self.assertEqual(len(SIGNATURE), 36)
        self.assertFalse(set(RIQIZAURKEIS_GEAR) & set(SIGNATURE))
        for job in JOBS:
            self.assertFalse({item.id for item in class_kit(job)} & set(RIQIZAURKEIS_GEAR))

    def test_icons_are_32x32_and_byte_for_byte(self):
        for row in GEAR:
            item = RIQIZAURKEIS_GEAR[row["id"]]
            path = gear_icon(item)
            self.assertIsNotNone(path, row["id"])
            self.assertEqual(path.parent.name, "riqizaurkeis")
            self.assertEqual(_png_size(path), (32, 32), row["id"])
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            self.assertEqual(digest, ICON_SHA256[row["id"]], row["id"])
            self.assertEqual(digest, row["dest_sha256"], row["id"])

    def test_placeholder_hooks_are_stored(self):
        self.assertEqual(CATALOG["mourners_ash_wand"].hook_parts, (("ability", "Mourner's Veil", 10, ""),))
        self.assertEqual(CATALOG["cypress_grave_wand"].hook_parts, (("ability", "Grave Weight", 10, ""),))
        self.assertEqual(CATALOG["tithe_iron_hornbeam_wand"].hook_parts, (("ability", "Hollow Tithe", 15, ""),))
        self.assertEqual(CATALOG["sepulchre_wand"].hook_parts, (("ability", "Retribution", 15, ""),))
        self.assertEqual(CATALOG["iron_banded_casket"].hook_parts, (("ability", "Lid Shut", 10, ""),))
        self.assertEqual(CATALOG["pewter_pyx"].hook_parts, (("ability", "Ashen Hush", 10, ""),))
        self.assertEqual(CATALOG["silver_chasse_reliquary"].hook_parts, (("magic", "MAG", 0, ""),))
        self.assertEqual(CATALOG["black_reliquary"].hook_parts, (("note", "+Twin Reliquary", 0, ""),))
        nox = {i for i, item in RIQIZAURKEIS_GEAR.items() if item.element == "nox"}
        self.assertEqual(nox, {"sepulchre_wand", "silver_chasse_reliquary", "black_reliquary"})

    def test_names_fit_the_equip_list(self):
        for item in RIQIZAURKEIS_GEAR.values():
            self.assertLessEqual(len(item.name), EQUIP_NAME_LIMIT, item.name)


if __name__ == "__main__":
    unittest.main()
