"""Weapons and hats 2026-12-15: 28 job-locked weapons, 16 art-only icons."""
import hashlib
import json
import struct
import unittest
from pathlib import Path

from classes import JOBS, RIQIZAURKEIS
from equipment import (CATALOG, LIVE_ARMS, SIGNATURE, SLOTS, WEAPONS_BATCH_20261215, can_wear, class_kit,
                       equip, stat_value)
from items import gear_icon

ROOT = Path(__file__).resolve().parent
DATA = json.loads((ROOT / "data" / "weapons_batch_20261215.json").read_text(encoding="utf-8"))
GEAR = DATA["weapons"]
STORED = DATA["stored_only"]
EQUIP_NAME_LIMIT = 24  # game_menu._short(name, 24)
WIRED_JOBS = {"Riqizaurkeis", "Saint", "Sollers", "Tidecaller", "Weaver"}
STORED_JOBS = {"Limotex"}
PROMOTED_JOBS = {"Ensifer", "Warden"}
# Hashes Decorum shipped (manifest 2026-12-15). Byte for byte.
ICON_SHA256 = {
    "sextons_lantern_staff": "b18d827150edc73d7317e3d61ab79af4f856d69818e9c3a9f3be09cc2b11ff12",
    "cypress_knell_staff": "b3a1a2a22e7d9bfdf08f16f05d8f87472185e9ef3aa5a6c9bef62810863a4254",
    "tithe_iron_crozier": "1ba5f71448904bb7858ef9143b274b4e9923536f63194cada7ada46ebcf13507",
    "sepulchre_staff": "8159515c5235af71242c4766c37622d2cba5c6f1efc338c9e561a5cf934689bc",
    "pilgrims_flail": "469799e0d24ed9c9ca996823bec4da8ab0d19d0e49477ae8db24452ae4537483",
    "chapel_flail": "14052b242a806f38954bcb1f28dc485f571aeb6ba0986fa028d5e20d8542ae02",
    "matins_flail": "3880cde0be1d6f35bfb7c347a49cf51d67248a8219ec5e113eb4fb4f396cf883",
    "dawnstar_flail": "5bb0bef6862f0cf751d5f18f075d6bef3bed247e4508110038cb13b2a344927a",
    "cutpurse_latchbow": "c67cd227663fdf6fcb6615f878235d2527771b25e6c17ef641cc99524e604b9b",
    "pinning_latchbow": "575ce118a0d5688a23f4027d7fee5d3eb6c6f682e9d995ae0aa1296838d3c100",
    "adder_latchbow": "1d9b4c3a1c2631e0bface74465c37dace8bbcd2c825d3ab901f107d414245bb0",
    "nightjar_latchbow": "111020b537d14244a82b1c67d8cce931e2a0f4a6755c46c2e6a2edd22c34d7cb",
    "netmenders_harpoon": "35afd09776895d631ecb45275edb00a51143a3c6213a9cb5834c026f499e0da2",
    "saltcedar_gaff_harpoon": "d14aafe9c36e042f471d2ca7fde7c53eedc67ca592982aa8aaca12ff19c22fa0",
    "harbor_toggle_harpoon": "db649a472389f0767932ffb4759b740c12e025335a796a56599e4378f07e1cb4",
    "deepcurrent_harpoon": "8d5f16833178481636d72426f5a97810d38c64de9dd29efdd5f372ecd06dfbc3",
    "spinners_batten": "a7ebe468ec54eaa4d77da823224136280969b103c178a99f6fae38bad95b3b47",
    "whalebone_batten": "e218adbc9ecad6cbf2f20d0b424c7511a44aaf851e9c53832f19e10d0e1dcade",
    "ironshod_ebony_batten": "a8f00bb995d268149c31a76da4faa04e9605a9f7e2c36b89a6cf5deda52bd882",
    "nightloom_batten": "9321a628f71c95674de1fcb51d507cb1b3b3480c340978c03f592fa08ceaee5b",
    "sextons_spade": "a66fc6812d5b47792219e79a2e7b1d55afa26557f7eb16376b16dcfe3a5db00c",
    "cypress_grave_spade": "f982687cd088875ed869823cdf29e8826a828997f375ea950bf9bf93f008c20e",
    "tithe_iron_spade": "5137da2a7d4d1eccb38e05ed0024f86f830d1d35c29287a317329344508ad69d",
    "sepulchre_spade": "ca83fdc3b27a4733e240e1bbdde8777a6f6a72692dac9bf4c5c4cb6ce2f71f9d",
    "pilgrims_arming_sword": "811b293f9b5b167ddc5cadebc50def414caad6ec0aa28e1fb52083a0596fad72",
    "chapel_sword": "45a2cbf2b0625eb1a19ef4fb1cba084232742d2ca8fb78621b12b014fc5d0edb",
    "matins_broadsword": "5df5e9e49ecdf2e0574d0866d0057050118eb0baa4827de35352e3374f824e5a",
    "dawnward_sword": "e0c66b6ddcffe0ec1b51068cc815018afa498fda89c2d9939871d2771df3c652",
    "reedcutters_sickle": "6ac5475f3dc5a323b63b0afe3138e9fe48003b8323eb9f37f675b5a0e3b009b5",
    "peatcutters_billhook": "6adc56cb6a17f5e7f2fedaa71abf4a06ebf3ad6f223a576bb596c791c291e640",
    "silt_honed_sickle": "e2ccda7501a79fbed8a7da959349ca4d24b2467b3f510b01ad4f2c5df28cc8c0",
    "mirestone_sickle": "68bb409dbc049b07e5316ce016aa43f172fbe516d564831ea844862afcebe5df",
    "drillmasters_rapier": "0ba76e59dc56f90d148ce8073735224cd76a5cf0fdd9bc0fc178d4a44901a12c",
    "cuphilt_rapier": "9a23843f8b6a5359a3277cc53d88aef13194b1c21691266ab3abad0f0c39999f",
    "swept_hilt_rapier": "3a35c123ea85106ffb212da7fb7d21401c6a0d40f2082424beb59121b80e786b",
    "oathlace_rapier": "41a56b1194e23cc28a6bf1ad5082d34aee3b46d1eab8ce95ceab1b29da549354",
    "watchmans_hatchet": "6220213b70abf60ca0fc9f088c6e08663833ff181223adc4392dcd985615fd5e",
    "lamplighters_axe": "e9ce0b296a5c57ed6d3942fc3a38d84d26be368fb141709273868d77f28b5227",
    "bearded_watch_axe": "941586f1c98de426284307045f92bcfedf772553d585bc8e9d8cdf88e0ce0638",
    "topazsteel_vigil_axe": "6c48e88bd33803660dfbf01b62814588aa2c5c22498bc4557390fbf59354b44a",
    "travelers_hood": "4c93000c87a34dd1b5c781672e25dcc9e2500453e6550b1cdef394c686446913",
    "cutpurse_hood": "56683270893ce4585b3e3f105cffc299ab92ba4ed9efff28eab0b89d88675fa6",
    "seers_hood": "f2348772e3ff1e3f41f7e33f2e2660b6be54062061ea0ae65182264e8625a7e5",
    "stargazers_cowl": "fcaa16417e2518d2850af8a7f8d342d39e2c9eca89e9821ebe9f87dc7b540d6f",
}


def _png_size(path):
    data = path.read_bytes()
    return struct.unpack(">II", data[16:24])


class WeaponsHats20261215Tests(unittest.TestCase):
    def test_counts_and_sets(self):
        self.assertEqual(len(GEAR), 28)
        self.assertEqual(len(WEAPONS_BATCH_20261215), 28)
        self.assertEqual(len(STORED), 16)
        self.assertEqual(len(DATA["sets"]), 7)
        for entry in DATA["sets"]:
            self.assertEqual(len(entry["ids"]), 4, entry["id"])
            self.assertEqual([CATALOG[i].rung for i in entry["ids"]], [1, 2, 3, 4], entry["id"])

    def test_wired_jobs_exist_and_stored_jobs_do_not(self):
        self.assertEqual(RIQIZAURKEIS, "Riqizaurkeis")
        self.assertTrue(WIRED_JOBS <= set(JOBS))
        self.assertTrue(PROMOTED_JOBS <= set(JOBS))
        self.assertFalse(STORED_JOBS & set(JOBS))
        self.assertNotIn("head", SLOTS)

    def test_every_item_is_locked_to_its_job(self):
        for row in GEAR:
            item = WEAPONS_BATCH_20261215[row["id"]]
            self.assertEqual(item.jobs, (row["class"],), row["id"])
            self.assertEqual(item.slot, "weapon", row["id"])
            for job in JOBS:
                member = {"name": "Tester", "job": job, "hp": 10}
                allowed = job == row["class"]
                self.assertEqual(can_wear(member, item), allowed, (job, row["id"]))
                ok, message = equip(member, "weapon", row["id"], {row["id"]: 1}, [member])
                self.assertEqual(ok, allowed, (job, row["id"], message))

    def test_prices_rungs_and_signature_is_highest(self):
        for row in GEAR:
            item = CATALOG[row["id"]]
            self.assertEqual(item.suggested_price, {1: 55, 2: 110, 3: 175, 4: 250}[item.rung], row["id"])
            self.assertEqual(row["signature"], item.rung == 4, row["id"])
        for entry in DATA["sets"]:
            prices = [CATALOG[i].suggested_price for i in entry["ids"]]
            self.assertEqual(max(prices), prices[-1], entry["id"])
            self.assertTrue(CATALOG[entry["ids"][-1]].rung == 4)

    def test_icons_are_32x32_rgba_and_byte_for_byte(self):
        self.assertEqual(set(ICON_SHA256), set(WEAPONS_BATCH_20261215) | {r["id"] for r in STORED})
        for row in GEAR:
            path = gear_icon(WEAPONS_BATCH_20261215[row["id"]])
            self.assertIsNotNone(path, row["id"])
            self.assertEqual(path.parent.name, row["class"].lower())
            self.assertEqual(_png_size(path), (32, 32), row["id"])
            self.assertEqual(path.read_bytes()[25], 6, row["id"])  # PNG colour type 6 = RGBA
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            self.assertEqual(digest, ICON_SHA256[row["id"]], row["id"])
            self.assertEqual(digest, row["dest_sha256"], row["id"])
        self.assertTrue(CATALOG["sepulchre_staff"].icon.endswith("sepulchre_staff.png"))
        self.assertTrue(ICON_SHA256["sepulchre_staff"].startswith("8159515c"))
        self.assertTrue(ICON_SHA256["sepulchre_staff"].endswith("89bc"))

    def test_stored_only_art_is_on_disk_and_limotex_and_hoods_stay_unwired(self):
        for row in STORED:
            path = ROOT / row["path"]
            self.assertTrue(path.is_file(), row["path"])
            self.assertEqual(_png_size(path), (32, 32), row["id"])
            self.assertEqual(path.read_bytes()[25], 6, row["id"])
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            self.assertEqual(digest, ICON_SHA256[row["id"]], row["id"])
            self.assertEqual(digest, row["dest_sha256"], row["id"])
            self.assertNotIn(row["id"], WEAPONS_BATCH_20261215)
            promoted = row["class"] in PROMOTED_JOBS and row["slot"] == "weapon"
            if promoted:
                item = CATALOG[row["id"]]
                self.assertEqual(item.jobs, (row["class"],), row["id"])
                wearer = {"name": "Tester", "job": row["class"], "hp": 10}
                self.assertTrue(can_wear(wearer, item), row["id"])
                ok, message = equip(wearer, "weapon", row["id"], {row["id"]: 1}, [wearer])
                self.assertTrue(ok, (row["id"], message))
            else:
                self.assertNotIn(row["id"], CATALOG, row["id"])

    def test_attack_effects(self):
        for item in WEAPONS_BATCH_20261215.values():
            expected = {"sword": "sword_strike", "latchbow": "thrown_blade"}.get(item.weapon_type, "blunt_impact")
            self.assertEqual(item.basic_attack_fx, expected, item.id)

    def test_placeholder_hooks_are_stored(self):
        self.assertEqual(CATALOG["sepulchre_staff"].hook_parts, (("ability", "Stored Harm", 15, ""),))
        self.assertEqual(CATALOG["sepulchre_staff"].element, "nox")
        self.assertEqual(CATALOG["adder_latchbow"].hook_parts, (("status", "Poison", 20, ""),))
        self.assertEqual(CATALOG["deepcurrent_harpoon"].element, "water")
        self.assertEqual(CATALOG["nightloom_batten"].element, "onyx")
        for item in WEAPONS_BATCH_20261215.values():
            self.assertTrue(item.hook, item.id)
            self.assertTrue(item.hook_parts, item.id)

    def test_only_the_stats_in_live_arms_are_live(self):
        for job, weapon in (("Saint", "dawnward_sword"), ("Sollers", "nightjar_latchbow"),
                            ("Tidecaller", "deepcurrent_harpoon"), ("Weaver", "nightloom_batten"),
                            ("Riqizaurkeis", "sepulchre_staff")):
            member = {"name": "Tester", "job": job, "hp": 10, "magic": 9, "defense": 4, "strength": 5}
            stats = ("magic", "defense", "magic_defense", "max_hp", "max_mp", "strength", "agility")
            before = {s: stat_value(member, s, 0) for s in stats}
            member["equipment"] = {"weapon": weapon}
            live = [LIVE_ARMS[item][0] for item in member["equipment"].values()]
            self.assertEqual({s: before[s] + sum(b.get(s, 0) for b in live) for s in stats},
                             {s: stat_value(member, s, 0) for s in stats})
        for item in WEAPONS_BATCH_20261215.values():
            self.assertEqual(item.bonuses, {}, item.id)
            self.assertEqual(item.crit_bonus, 0, item.id)

    def test_existing_lineup_and_class_kits_are_untouched(self):
        self.assertEqual(len(SIGNATURE), 36)
        self.assertFalse(set(WEAPONS_BATCH_20261215) & set(SIGNATURE))
        for job in JOBS:
            self.assertFalse({item.id for item in class_kit(job)} & set(WEAPONS_BATCH_20261215))

    def test_no_name_clips_in_the_equip_list(self):
        over = {r["id"] for r in GEAR + STORED if len(r["name"]) > EQUIP_NAME_LIMIT}
        self.assertEqual(over, set())


if __name__ == "__main__":
    unittest.main()
