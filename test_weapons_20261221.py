"""Weapons 2026-12-21: 8 job-locked weapons (Tidecaller whips, Weaver shears), 12 art-only icons."""
import hashlib
import json
import struct
import unittest
from pathlib import Path

from classes import JOBS
from equipment import (CATALOG, LIVE_ARMS, SIGNATURE, WEAPONS_BATCH_20261221, can_wear, class_kit,
                       equip, stat_value)
from items import gear_icon

ROOT = Path(__file__).resolve().parent
DATA = json.loads((ROOT / "data" / "weapons_batch_20261221.json").read_text(encoding="utf-8"))
GEAR = DATA["weapons"]
STORED = DATA["stored_only"]
EQUIP_NAME_LIMIT = 24  # game_menu._short(name, 24)
WIRED_JOBS = {"Tidecaller", "Weaver"}
STORED_JOBS = {"Limotex"}
PROMOTED_JOBS = {"Ensifer", "Warden"}
# Hashes Decorum shipped (ship folder 2026-12-21). Byte for byte.
ICON_SHA256 = {
    "hemp_rigging_whip": "2e52b2e3b6128e990b7a57b40849bfd49abb8af2d7616362b15ed2a5cca523b1",
    "saltcedar_rope_whip": "41813860b6d4c4510e0d605ace2c675ee86631c8b6f31d1b5b73303f8c2722d9",
    "harbor_chain_whip": "4f4e47fc8734a8915fbf9b530a461a0c1769e8d18f1fd073e9083528ba13c0e5",
    "deepcurrent_whip": "56329852044a5382d73ed94b4f79689304bb87aeff81b8b714c71df298c79ba6",
    "spinners_shears": "3e73629fcfabbc533a315ff9c2e28eeda657e380f764f2854e07ea63d20ff40e",
    "loomwrights_shears": "77a85bc44b6bfc5f501f6b0e122b17b91b377e02b8ab801bb29c8aaffaa4091a",
    "ebony_iron_shears": "94cb6147c7b14ade55940d08150297d7da9cd79cbec7b3a0fbc0f4baba780d93",
    "nightloom_shears": "de5bd4326808ebdd0a7e51b42f163cab5168018c79a3994c323ffc8f75453885",
    "watchmans_half_spear": "47cdb2bba80a97ca9540280a9b0fd95cb75fb0714d408ad7177032a7be0bf69b",
    "lugged_boar_spear": "39945f278774ada5714f9a134f546fd42bfea22c2b79a1aabcd1d647cb9c7d78",
    "lantern_hook_spear": "5dcdaea77b98dc3cbb37c0916c7f94da5dab2802ba6b038372f218dc594fa797",
    "topazsteel_vigil_spear": "e0250e3d51c22a76d942fb5707f4c3317be193ca3aa2ffaacad34c652d902ceb",
    "reedbound_flint_knife": "e04ad38c96556c5a36a0d6ab19cb80b1737fcff0ce16d43954a131901afb25a4",
    "bog_iron_fettling_knife": "63ffbf9fcb0c4061d7505a4b28a33a79a56dbe0b9ed6d15d8a9859231ec1bd54",
    "kilnwrights_dagger": "e644ddd4090a58b7f9c9155508ca2d88807cf76a07ea4a91b1b2b8cebecaab6b",
    "mirestone_dagger": "dc79fa9da29d01fb2b1aa9a67d5e718c49074d7c4b852f4d2ef051ad0b61bf9f",
    "bearers_messer": "21e9f38c5bd168e5e0bbd77aba396422be87ffc9962286ceb49e1e311825d5c4",
    "clip_point_falchion": "da7d15018132162f0ec2816eada24e2684d473b8a73d533d6e9c4c39d81ee0d3",
    "blued_kriegsmesser": "52c5aba2a7d37a825bfc74dfaf3ebec2081801c74215c4a3abf3be02b1cec752",
    "oathcleaver_falchion": "b86f766f535038e8c6c064949ab1c8901ae956bc88686e75b56a7e99aecdf796",
}


def _png_size(path):
    data = path.read_bytes()
    return struct.unpack(">II", data[16:24])


class Weapons20261221Tests(unittest.TestCase):
    def test_counts_and_sets(self):
        self.assertEqual(len(GEAR), 8)
        self.assertEqual(len(WEAPONS_BATCH_20261221), 8)
        self.assertEqual(len(STORED), 12)
        self.assertEqual(len(DATA["sets"]), 2)
        for entry in DATA["sets"]:
            self.assertEqual(len(entry["ids"]), 4, entry["id"])
            self.assertEqual([CATALOG[i].rung for i in entry["ids"]], [1, 2, 3, 4], entry["id"])

    def test_wired_jobs_exist_and_stored_jobs_do_not(self):
        self.assertTrue(WIRED_JOBS <= set(JOBS))
        self.assertTrue(PROMOTED_JOBS <= set(JOBS))
        self.assertFalse(STORED_JOBS & set(JOBS))
        for row in GEAR:
            self.assertIn(row["class"], WIRED_JOBS)
        for row in STORED:
            self.assertIn(row["class"], STORED_JOBS | PROMOTED_JOBS)

    def test_every_item_is_locked_to_its_job(self):
        for row in GEAR:
            item = WEAPONS_BATCH_20261221[row["id"]]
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
        self.assertEqual(set(ICON_SHA256), set(WEAPONS_BATCH_20261221) | {r["id"] for r in STORED})
        for row in GEAR:
            path = gear_icon(WEAPONS_BATCH_20261221[row["id"]])
            self.assertIsNotNone(path, row["id"])
            self.assertEqual(path.parent.name, row["class"].lower())
            self.assertEqual(_png_size(path), (32, 32), row["id"])
            self.assertEqual(path.read_bytes()[25], 6, row["id"])  # PNG colour type 6 = RGBA
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            self.assertEqual(digest, ICON_SHA256[row["id"]], row["id"])
            self.assertEqual(digest, row["dest_sha256"], row["id"])

    def test_stored_only_art_is_on_disk_and_limotex_stays_unwired(self):
        for row in STORED:
            path = ROOT / row["path"]
            self.assertTrue(path.is_file(), row["path"])
            self.assertEqual(_png_size(path), (32, 32), row["id"])
            self.assertEqual(path.read_bytes()[25], 6, row["id"])
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            self.assertEqual(digest, ICON_SHA256[row["id"]], row["id"])
            self.assertEqual(digest, row["dest_sha256"], row["id"])
            self.assertNotIn(row["id"], WEAPONS_BATCH_20261221)
            if row["class"] in PROMOTED_JOBS:
                item = CATALOG[row["id"]]
                self.assertEqual(item.jobs, (row["class"],), row["id"])
                self.assertEqual(item.slot, "weapon", row["id"])
                wearer = {"name": "Tester", "job": row["class"], "hp": 10}
                self.assertTrue(can_wear(wearer, item), row["id"])
                ok, message = equip(wearer, "weapon", row["id"], {row["id"]: 1}, [wearer])
                self.assertTrue(ok, (row["id"], message))
                stranger = {"name": "Tester", "job": "Saint", "hp": 10}
                self.assertFalse(can_wear(stranger, item), row["id"])
            else:
                self.assertNotIn(row["id"], CATALOG)

    def test_attack_effects(self):
        # Strike stays tied to the weapon and hidden. Shears are blades, so they
        # use sword_strike like swords; whips get the default blunt_impact.
        for item in WEAPONS_BATCH_20261221.values():
            expected = {"shears": "sword_strike"}.get(item.weapon_type, "blunt_impact")
            self.assertEqual(item.basic_attack_fx, expected, item.id)

    def test_placeholder_hooks_are_stored(self):
        self.assertEqual(CATALOG["deepcurrent_whip"].hook_parts, (("ability", "Tidal Surge", 15, ""),))
        self.assertEqual(CATALOG["deepcurrent_whip"].element, "water")
        self.assertEqual(CATALOG["nightloom_shears"].hook_parts, (("ability", "Final Cut", 15, ""),))
        self.assertEqual(CATALOG["nightloom_shears"].element, "onyx")
        self.assertEqual(CATALOG["hemp_rigging_whip"].hook_parts,
                         (("ability", "Lash", 5, ""), ("ability", "Bind", 5, "")))
        for item in WEAPONS_BATCH_20261221.values():
            self.assertTrue(item.hook, item.id)
            self.assertTrue(item.hook_parts, item.id)

    def test_only_the_stats_in_live_arms_are_live(self):
        for job, weapon in (("Tidecaller", "deepcurrent_whip"), ("Weaver", "nightloom_shears")):
            member = {"name": "Tester", "job": job, "hp": 10, "magic": 9, "defense": 4, "strength": 5}
            stats = ("magic", "defense", "magic_defense", "max_hp", "max_mp", "strength", "agility")
            before = {s: stat_value(member, s, 0) for s in stats}
            member["equipment"] = {"weapon": weapon}
            live = [LIVE_ARMS[item][0] for item in member["equipment"].values()]
            self.assertEqual({s: before[s] + sum(b.get(s, 0) for b in live) for s in stats},
                             {s: stat_value(member, s, 0) for s in stats})
        for item in WEAPONS_BATCH_20261221.values():
            self.assertEqual(item.bonuses, {}, item.id)
            self.assertEqual(item.crit_bonus, 0, item.id)

    def test_existing_lineup_and_class_kits_are_untouched(self):
        self.assertEqual(len(SIGNATURE), 36)
        self.assertFalse(set(WEAPONS_BATCH_20261221) & set(SIGNATURE))
        for job in JOBS:
            self.assertFalse({item.id for item in class_kit(job)} & set(WEAPONS_BATCH_20261221))

    def test_no_name_clips_in_the_equip_list(self):
        over = {r["id"] for r in GEAR + STORED if len(r["name"]) > EQUIP_NAME_LIMIT}
        self.assertEqual(over, set())


if __name__ == "__main__":
    unittest.main()
