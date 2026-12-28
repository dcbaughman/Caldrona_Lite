"""Class weapons 2026-12-24: Riqizaurkeis scythes, Corsair bucklers and grapples."""
import hashlib
import json
import struct
import unittest
from pathlib import Path

from classes import JOBS
from equipment import (CATALOG, CLASS_WEAPONS_20261224, SIGNATURE, can_wear, class_kit,
                       equip, stat_value)
from items import gear_icon

ROOT = Path(__file__).resolve().parent
DATA = json.loads((ROOT / "data" / "class_weapons_20261224.json").read_text(encoding="utf-8"))
GEAR = DATA["weapons"]
EQUIP_NAME_LIMIT = 24  # game_menu._short(name, 24)
SCYTHES = ("mourners_scythe", "cypress_vesper_scythe", "tithe_iron_scythe", "sepulchre_scythe")
BUCKLERS = ("deckhands_buckler", "brassbound_buckler", "stormsteel_buckler", "admirals_anchor_buckler")
GRAPPLES = ("deckhands_gaff_hook", "brassbound_twin_hook", "stormsteel_grapple", "admirals_anchor_grapple")
ICON_SHA256 = {
    "mourners_scythe": "12d4f82190017e41e407e871c0316901770210467566b9788f2043fe43fbd8ae",
    "cypress_vesper_scythe": "6b13ef3e7c5eabb3b3275e4c5a645231ce06716d441ec1567f778d7058a67fa5",
    "tithe_iron_scythe": "99b0d7f73168d81e40acf2b110bc98e61b6641cc9d40721b3e38c957fa11cd73",
    "sepulchre_scythe": "8bbffc61eef53b6a59ceb62654b329894558e863acc8fd5d1591ccb66f78dfd6",
    "deckhands_buckler": "ec2fd27757e69ffc25f6437dd2dae1cd62e94709db21280ee9e04f28e1c6907e",
    "brassbound_buckler": "912a9fe0e2a4d7e58dfa985eb46be27792c9d4ae32af87f8ee768260637e4ddd",
    "stormsteel_buckler": "3110ef170ced0a4e8a91f171457f03b9388d39a385a6801825a9beef71ba30b0",
    "admirals_anchor_buckler": "894e5e6c77acccff450f1b65b5ae76fa2d0840361ea0b060f7abaf645f8241a5",
    "deckhands_gaff_hook": "90f8abf93107bfb7a5c3c38ef15f4cfd0338192283c5675203179d0da4856a37",
    "brassbound_twin_hook": "fff3385925f2378798bab2837304789c70908fd264b3b7d79121b1787af08f43",
    "stormsteel_grapple": "b548d167dd163ccd4d07d43fd6a583a649dac3e26e196cb58487a80b51ed8d0f",
    "admirals_anchor_grapple": "75ea5d7d04dcb21400cabea5e68944a42672c3674dbde14ac191e819b92f0942",
}


def _png_size(path):
    data = path.read_bytes()
    return struct.unpack(">II", data[16:24])


class ClassWeapons20261224Tests(unittest.TestCase):
    def test_twelve_entries_exist_with_class_type_and_tier(self):
        self.assertEqual(len(GEAR), 12)
        self.assertEqual(len(CLASS_WEAPONS_20261224), 12)
        self.assertEqual(tuple(CLASS_WEAPONS_20261224), SCYTHES + BUCKLERS + GRAPPLES)
        expected = {
            **{item_id: ("Riqizaurkeis", "scythe", "weapon", rung)
               for rung, item_id in enumerate(SCYTHES, 1)},
            **{item_id: ("Corsair", "buckler", "shield", rung)
               for rung, item_id in enumerate(BUCKLERS, 1)},
            **{item_id: ("Corsair", "grapple", "weapon", rung)
               for rung, item_id in enumerate(GRAPPLES, 1)},
        }
        for item_id, (job, kind, slot, rung) in expected.items():
            item = CATALOG[item_id]
            self.assertIs(CLASS_WEAPONS_20261224[item_id], item)
            self.assertEqual(item.jobs, (job,), item_id)
            self.assertEqual(item.weapon_type, kind, item_id)
            self.assertEqual(item.slot, slot, item_id)
            self.assertEqual(item.rung, rung, item_id)
            self.assertEqual(item.suggested_price, {1: 55, 2: 110, 3: 175, 4: 250}[rung], item_id)
            self.assertLessEqual(len(item.name), EQUIP_NAME_LIMIT, item.name)

    def test_icons_load_as_32x32(self):
        for row in GEAR:
            item = CLASS_WEAPONS_20261224[row["id"]]
            path = gear_icon(item)
            self.assertIsNotNone(path, row["id"])
            self.assertTrue(path.is_file(), row["id"])
            self.assertEqual(_png_size(path), (32, 32), row["id"])
            self.assertEqual(path.read_bytes()[25], 6, row["id"])
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            self.assertEqual(digest, ICON_SHA256[row["id"]], row["id"])
            self.assertEqual(digest, row["dest_sha256"], row["id"])

    def test_locked_to_job_and_not_in_class_kit(self):
        self.assertEqual(len(SIGNATURE), 36)
        self.assertFalse(set(CLASS_WEAPONS_20261224) & set(SIGNATURE))
        for job in JOBS:
            self.assertFalse({item.id for item in class_kit(job)} & set(CLASS_WEAPONS_20261224))
        for item_id, item in CLASS_WEAPONS_20261224.items():
            for job in JOBS:
                member = {"name": "Tester", "job": job, "hp": 10}
                allowed = job == item.jobs[0]
                self.assertEqual(can_wear(member, item), allowed, (job, item_id))
                ok, message = equip(member, item.slot, item_id, {item_id: 1}, [member])
                self.assertEqual(ok, allowed, (job, item_id, message))

    def test_attack_effects_and_live_stats(self):
        for item_id in SCYTHES:
            self.assertEqual(CATALOG[item_id].basic_attack_fx, "sword_strike", item_id)
        for item_id in GRAPPLES:
            self.assertEqual(CATALOG[item_id].basic_attack_fx, "thrown_blade", item_id)
        for item_id in BUCKLERS:
            self.assertEqual(CATALOG[item_id].basic_attack_fx, "", item_id)
        for item in CLASS_WEAPONS_20261224.values():
            self.assertTrue(item.bonuses, item.id)
            self.assertIs(item, CATALOG[item.id])
        riqi = {"name": "Tester", "job": "Riqizaurkeis", "hp": 10, "magic": 9, "strength": 5}
        riqi["equipment"] = {"weapon": "sepulchre_scythe"}
        self.assertGreater(stat_value(riqi, "magic"), 9)
        corsair = {"name": "Tester", "job": "Corsair", "hp": 10, "magic": 9, "strength": 5}
        corsair["equipment"] = {"weapon": "admirals_anchor_grapple"}
        self.assertGreater(stat_value(corsair, "magic"), 9)
        corsair["equipment"] = {"shield": "admirals_anchor_buckler"}
        self.assertGreater(stat_value(corsair, "magic"), 9)


if __name__ == "__main__":
    unittest.main()
