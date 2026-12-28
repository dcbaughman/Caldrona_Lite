"""Seer fans, Sollers katars, Saint ward shields, and updated party portraits."""
import hashlib
import json
import struct
import unittest
from pathlib import Path

from classes import JOBS
from equipment import (CATALOG, SIGNATURE, STARTING_GEAR, WEAPONS_BATCH_20261227,
                       can_wear, class_kit, equip, stat_value)
from items import gear_icon
from loot import BAZAAR, PROFILES
from shops import cave_exit_ids

ROOT = Path(__file__).resolve().parent
DATA = json.loads((ROOT / "data" / "weapons_batch_20261227.json").read_text(encoding="utf-8"))
GEAR = DATA["weapons"]
EQUIP_NAME_LIMIT = 24  # game_menu._short(name, 24)
FANS = ("hazel_fate_fan", "bronze_augur_fan", "steel_starblade_fan", "starglass_oracle_fan")
KATARS = ("iron_katar", "steel_katar", "adder_katar", "nightjar_katar")
SHIELDS = ("pilgrims_heater", "chapel_kite_shield", "matins_arch_shield", "dawnward_aegis")
ICON_SHA256 = {
    "hazel_fate_fan": "61115ad4a5b2cb81bad410dbd4f4483a456b56b67a5fca1e5e396d9f85b51e29",
    "bronze_augur_fan": "c25faeb213b88b342a0c115570f68f54343b093afa239cedc1970b16d9d88b0f",
    "steel_starblade_fan": "240741e4dc25f5b0dfd1e4e30e316b3199b8d829a5aad24cf217c18f4543112a",
    "starglass_oracle_fan": "700290779353821a7bb7312b23267c4c6bd3a89128db1873471c3b9e4707e52b",
    "iron_katar": "185ff40d0b4817f6aaaa228472b102406d25fb48fa3b68cd20b2a802ec467425",
    "steel_katar": "74fdcd4c89736b6fc2065d36a21b4fd37aed2d2f9f784ebc448bd53a09000cf6",
    "adder_katar": "61462291d304949cb1e164ff1326f3c59f4f441fb6cf4e65648a7ed1b9889229",
    "nightjar_katar": "e39c464ea89166df6fd1893d9a0d94cc4b51bb2c38054b3267b4eef5110bb48b",
    "pilgrims_heater": "3fdd2d63f9bfb4e0c96d6f7224749232d3d23f5f7e2e10d0f845f6e06bfbb840",
    "chapel_kite_shield": "6688a5e68ed332bef407e512ec67edc1f6639e5ca50fed2131bb247071e18c94",
    "matins_arch_shield": "f69eb0f05c79ff31d2597b60539b38515f22862a7744707daffe0ecbe9c00c8c",
    "dawnward_aegis": "6e3d01f2445b29ec4dad90ef172364557a0c4062ee0120a2c16769ccd8ae5843",
}
PORTRAIT_SHA256 = {
    "retri-v2.png": "2d1f3137a4a8e680600457a45cab00ed7bfb10e7a5834e2509ba558c8bbe2604",
    "seren.png": "f892ee289cddd5a0009cbb48d47a5ed7274d7617d88248b0e7cb027692fc3a71",
    "temur.png": "94df5f1606eacfc33b1c16b18655fab4a26fc086ac2b5fc8ee481e4292624b02",
    "retri-v2-source.png": "888b85f9c7adfbfd4e774f02ba41678355c3fa80dcd009e9313cd42dc2062948",
    "seren-source.png": "0b448db4a3e444e5bc2fd3500bb5a11d229d394faf5caac4e14f4c68fa44c12e",
    "temur-source.png": "816400ae049ce30c7967933c5c6d64d283f62a943978d1370e7dc776c8b3ea6b",
}


def _png_header(path):
    data = Path(path).read_bytes()
    width, height = struct.unpack(">II", data[16:24])
    return width, height, data[25]


def _loot_ids():
    ids = set()
    for profile in PROFILES.values():
        ids.update(item for item, _odds in profile.drops)
        ids.update(profile.steal)
        ids.update(profile.fixed)
    return ids


class WeaponsPortraits20261227Tests(unittest.TestCase):
    def test_twelve_items_load_in_the_right_slots(self):
        self.assertEqual(len(GEAR), 12)
        self.assertEqual(len(WEAPONS_BATCH_20261227), 12)
        self.assertEqual(list(WEAPONS_BATCH_20261227), list(FANS + KATARS + SHIELDS))
        for item_id in FANS:
            item = CATALOG[item_id]
            self.assertEqual((item.slot, item.weapon_type, item.jobs), ("weapon", "fan", ("Seer",)))
        for item_id in KATARS:
            item = CATALOG[item_id]
            self.assertEqual((item.slot, item.weapon_type, item.jobs), ("weapon", "katar", ("Sollers",)))
        for item_id in SHIELDS:
            item = CATALOG[item_id]
            self.assertEqual((item.slot, item.weapon_type, item.jobs), ("shield", "ward shield", ("Saint",)))
            self.assertEqual(item.basic_attack_fx, "")

    def test_icons_are_32x32_rgba_and_byte_for_byte(self):
        self.assertEqual(set(ICON_SHA256), set(WEAPONS_BATCH_20261227))
        for row in GEAR:
            item = WEAPONS_BATCH_20261227[row["id"]]
            path = gear_icon(item)
            self.assertIsNotNone(path, row["id"])
            self.assertEqual(path.parent.name, row["class"].lower())
            width, height, color = _png_header(path)
            self.assertEqual((width, height), (32, 32), row["id"])
            self.assertEqual(color, 6, row["id"])  # PNG colour type 6 = RGBA
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            self.assertEqual(digest, ICON_SHA256[row["id"]], row["id"])
            self.assertEqual(digest, row["dest_sha256"], row["id"])

    def test_every_item_is_locked_to_its_job(self):
        for row in GEAR:
            item = WEAPONS_BATCH_20261227[row["id"]]
            for job in (*JOBS, None, "Unbound"):
                member = {"name": "Tester", "job": job, "hp": 10}
                allowed = job == row["class"]
                self.assertEqual(can_wear(member, item), allowed, (job, row["id"]))
                ok, message = equip(member, item.slot, row["id"], {row["id"]: 1}, [member])
                self.assertEqual(ok, allowed, (job, row["id"], message))

    def test_saint_shields_use_the_off_hand_slot(self):
        saint = {"name": "Tester", "job": "Saint", "hp": 10}
        owned = {item_id: 1 for item_id in SHIELDS}
        for item_id in SHIELDS:
            member = dict(saint)
            ok, message = equip(member, "shield", item_id, owned, [member])
            self.assertTrue(ok, (item_id, message))
            self.assertEqual(member["equipment"]["shield"], item_id)
            blocked, reason = equip(dict(saint), "weapon", item_id, owned, [saint])
            self.assertFalse(blocked, item_id)
            self.assertIn("cannot go in this slot", reason)

    def test_kept_out_of_class_kit_shops_loot_and_starting_bags(self):
        ids = set(WEAPONS_BATCH_20261227)
        self.assertEqual(len(SIGNATURE), 36)
        self.assertFalse(ids & set(SIGNATURE))
        for job in JOBS:
            self.assertFalse({item.id for item in class_kit(job)} & ids)
        self.assertFalse(ids & set(STARTING_GEAR))
        self.assertFalse(ids & set(cave_exit_ids()))
        shop_ids = set()
        shops = json.loads((ROOT / "data" / "shops.json").read_text(encoding="utf-8"))
        for stock in shops.values():
            shop_ids.update(stock)
        self.assertFalse(ids & shop_ids)
        self.assertFalse(ids & set(BAZAAR))
        self.assertFalse(ids & _loot_ids())

    def test_live_stats_and_rung_prices(self):
        for group in (FANS, KATARS, SHIELDS):
            self.assertEqual([CATALOG[i].rung for i in group], [1, 2, 3, 4])
            self.assertEqual([CATALOG[i].suggested_price for i in group], [55, 110, 175, 250])
        # The catalog applies the same live bonuses as the other class batches.
        expected = {
            **{key: {"magic": value} for key, value in zip(FANS, (2, 3, 3, 4))},
            **{key: {"strength": value} for key, value in zip(KATARS, (3, 4, 6, 7))},
            **{key: {"magic": value} for key, value in zip(SHIELDS, (2, 3, 4, 6))},
        }
        expected["bronze_augur_fan"]["max_mp"] = 4
        stats = ("magic", "defense", "magic_defense", "max_hp", "max_mp", "strength", "agility")
        for key, bonuses in expected.items():
            with self.subTest(item=key):
                item = WEAPONS_BATCH_20261227[key]
                self.assertIs(item, CATALOG[key])
                self.assertEqual(item.bonuses, bonuses)
                member = {"name": "Tester", "job": item.jobs[0], "hp": 10, "max_hp": 10,
                          "magic": 9, "defense": 4, "strength": 5, "max_mp": 7}
                before = {stat: stat_value(member, stat) for stat in stats}
                self.assertTrue(equip(member, item.slot, key, {key: 1}, [member])[0])
                self.assertEqual({stat: stat_value(member, stat) - before[stat] for stat in stats},
                                 {stat: bonuses.get(stat, 0) for stat in stats})
                self.assertTrue(equip(member, item.slot, None, {key: 1}, [member])[0])
                self.assertEqual({stat: stat_value(member, stat) for stat in stats}, before)

    def test_names_fit_the_equip_list(self):
        for item in WEAPONS_BATCH_20261227.values():
            self.assertLessEqual(len(item.name), EQUIP_NAME_LIMIT, item.name)
            self.assertEqual(item.name, item.name[:EQUIP_NAME_LIMIT])

    def test_portraits_exist_as_128_rgb_with_sources(self):
        portraits = ROOT / "assets" / "portraits"
        for name, digest in PORTRAIT_SHA256.items():
            path = portraits / name
            self.assertTrue(path.is_file(), name)
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), digest, name)
            width, height, color = _png_header(path)
            self.assertEqual(color, 2, name)  # PNG colour type 2 = RGB
            if name.endswith("-source.png"):
                self.assertGreaterEqual(width, 128, name)
                self.assertEqual(width, height, name)
            else:
                self.assertEqual((width, height), (128, 128), name)

    def test_new_seren_portrait_is_separate_from_the_hushwood_cast(self):
        import Caldrona_Lite as game
        import hushwood

        # The local story already recruits Seren and uses the matching cast art.
        self.assertIn(hushwood.NAME, game.PARTY_NAMES)
        self.assertEqual(game.SEREN_PORTRAIT, ROOT / "assets" / "portraits" / "cast" / "seren.png")
        self.assertTrue(game.SEREN_PORTRAIT.is_file())
        self.assertNotEqual(game.SEREN_PORTRAIT, ROOT / "assets" / "portraits" / "seren.png")


if __name__ == "__main__":
    unittest.main()
