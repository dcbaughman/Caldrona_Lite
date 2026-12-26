"""Weapons batch 2026-12-05: 44 icons in 8 sets, each locked to its job."""
import hashlib
import json
from dataclasses import replace
import unittest
from pathlib import Path

from classes import JOBS
from equipment import (CATALOG, LIVE_ARMS, SIGNATURE, WEAPONS_BATCH_20261205, can_wear, class_kit, equip,
                       stat_value)
from items import gear_icon

ROOT = Path(__file__).resolve().parent
DATA = json.loads((ROOT / "data" / "weapons_batch_20261205.json").read_text(encoding="utf-8"))
GEAR = DATA["weapons"]
EQUIP_NAME_LIMIT = 24  # game_menu._short(name, 24)
PLAYABLE = {"Tidecaller", "Weaver", "Saint", "Ensifer", "Warden"}
NOT_YET_PLAYABLE = {"Limotex"}
# Hashes Decorum shipped (manifest 2026-12-05). Byte for byte.
ICON_SHA256 = {
    "driftwood_wand": "8ecff11d044b9c5743eb9ea371fd0d6443777f136a92d8e2e0e6ceb607cbd92a",
    "saltcedar_wand": "11c28a0da8d865143bed8c213d525896271f38b0a79d6089a814f2afa65973a6",
    "harbor_ash_wand": "ceeaad7d30038fb289a9b86e08c4d560b77f948098717259dd9c7564a37c4e4f",
    "deepwood_wand": "7e68313de9379aea4090f21f71c76802df041e27001154b17ac288e87f6ef609",
    "pearl_lipped_conch": "675dd856adfb678ce649b7f78f8cb4ea494b2363f0f8df4a582ba6533a0dedea",
    "verdigris_tide_bell": "7a4547904293d8709553e9b10fe3d179d8fcdb9c3fa27533134437c4202ac706",
    "undine_flask": "c77ad8c2c424b26ff41fa8dc388116a154d7b50884d0742f415e431b20dab3f5",
    "pearlcrest_orb": "00e96ed8518350e1367456bb0e3e84aa1e82ce2dfd69e6b933012be14e45760e",
    "spinners_blackthorn_wand": "9bf246e5535afd7cd23da1eeaeab67b4a713be1ef8f9a41d720d707ff35b3b2a",
    "yew_verse_wand": "6a2ee3332377e2392b5ee704880025806a40b53f2a44b4bd806270be3f5457a3",
    "ebony_whorl_wand": "03e5f923a6876c51e71fcc6d26b00e7149949652a6f2239f937aaeab3ab65b1e",
    "nightwood_wand": "4d0e26fc655f64591963e69c4f0e6f82dc2a19f57b9e5e08426233b4d28cecbf",
    "ebony_drop_spindle": "d7e787f7627f04388ad466139d36aa63eb9660122381e69585750f6d4493df6a",
    "thread_bound_verse_scroll": "1f061e3ae47bd732fac2314640e4f039cd6c6050367ced3ebaed589f35f27d2e",
    "onyx_flanged_spool": "b7565842a811e1e6533df0f8313c88eb6effa4516a97c332b57663178a191309",
    "nightloom_hand_frame": "69cf661455c77bb50b3bbdffedf72d803b37566c962eb3183c7ad8ac226dadc0",
    "chapel_flanged_mace": "2c1775f0753a9b641ee018fa33e1fb3e4e13919c21c14b1af66a88d28e58ab2a",
    "cloister_stone_mace": "4c5748c2487ae96a3af125b870e86e59969194ff2e8db4bf5c6803d51aadc218",
    "vigil_censer_mace": "caad397782d31677db372fec0d681c7efae870642eecb06c17046b143a5b28c7",
    "bastion_warmace": "961a55db9a4fc9560eee516187c5b0b4ef94673384f70d9f315903c92a6dda27",
    "wayfarers_breviary": "41239a4ad26d540ff14c0bf80ec6dcf6b83d8501cbffbc697a35e7d12ff3e071",
    "chained_missal": "b0aa5def5bbc9ef8c8c3a3a1a512ef5925f948ad095a9a512e9cdca4354c5a70",
    "silverbound_antiphonal": "3008ddf5a5676320e9da9cdf40b85a37a603c3796b266c7a504d06926125254d",
    "dawnward_codex": "5f1d385242ea499c9d978aace62cdf6676d404e027575948fc5475413273b587",
    "marsh_reed_staff": "0feaba095cad7659b9238f93d3a0e1c8d662b983ba453509e0b5b6c63b203470",
    "rootknot_staff": "acc55c7455bc8251169fdc2e401ed5dde02cf703198502362c871fc161945531",
    "kilnwright_crook": "7f3aa426649e080eb833a03ce45e149cc099330d51c5c04889b66314e5bdc73d",
    "mirestone_staff": "f4750b315424c1e969a458a05ec7b0fa6c12e79c361ce94439416aeb9cc42277",
    "bearers_bastard_sword": "2bbec019109bd4a937a5b25a8a2dced4bad7aef0c66dca83024d328abb3010c2",
    "ensifer_estoc": "38ad0c1ccef1196d148a2a5bf18a3366641d90ac069105dd72483cf280e0598b",
    "flamecut_flamberge": "a154323f6ca6f814d6d3ccd70a78d95500b81d6bc357c55d348e6f47bf96db09",
    "oathbearer_zweihander": "947295a4c13aa19db5dab764c41a6556c77ac2fb76c1e952084bafd2a0b7cd4e",
    "ash_watch_hammer": "241f54145ff7185c084572641acbbf32e1a4574e7b53ff89043f8fc8564a552c",
    "bellwrights_hammer": "817f0bc8c50cd2540606bf43d29b5ffcaf7fca0302d59d6dd06230851d85e19a",
    "crowsbeak_watch_hammer": "1d490ae817551c932696e1daca6d8eb578616f0152182b2aa922d148401d99cf",
    "topazsteel_vigil_hammer": "200f75cc940d7b6e453cc2630e5d02888f9faa1a2aa87211acc37ba8f52f0c7d",
    "netfloat_staff": "044c5ab865743e4e9e3934c9c479bd17e908766cadea837501b0ea2495dff115",
    "reefbranch_staff": "9594c78cef06265b8cd9ba9cc1693009461660aadd42b8cf294d44b7fe07d67d",
    "tidewrights_leister": "abcead507094107b22f9b82829c865eee0961e3082300d8689351f00be4f486e",
    "deepcurrent_staff": "5448bfade07ac7f9c068e883ede35488bce99b411df787616a17cadd830bba79",
    "spinners_distaff": "226171341d6dfeadf7347e5c9712149969ad09f886f04b755ca03eb7e0af27bf",
    "yew_lantern_distaff": "3825c20031cd9f40964fc72a030d889a9be61e4baac6d0bf459a8a43a10b3029",
    "ebony_fork_distaff": "04025b23e68a5ee5471b15e93d38751ffcdbba19beaf032de9e85bb7acb3a16d",
    "nightwood_distaff": "62839496b592e0d9b0a4105287954dd96f90853727c82e0edc6d2db4c4bfc572",
}
SET_JOBS = {
    "tidecaller-wands-offhands-20261127": "Tidecaller", "weaver-wands-offhands-20261128": "Weaver",
    "saint-expansion-20261130": "Saint", "limotex-staves-20261201": "Limotex",
    "ensifer-greatswords-20261202": "Ensifer", "warden-hammers-20261203": "Warden",
    "tidecaller-staves-20261204": "Tidecaller", "weaver-distaffs-20261205": "Weaver",
}
# Names Decorum knows are over the Equip list limit. Kept full until Caleb picks shorter ones.
KNOWN_CLIPPED = {"spinners_blackthorn_wand", "thread_bound_verse_scroll"}


def _png_size(path):
    data = Path(path).read_bytes()
    return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")


class WeaponsBatch20261205Tests(unittest.TestCase):
    def test_44_items_in_eight_sets_each_locked_to_its_job(self):
        self.assertEqual(len(GEAR), 44)
        self.assertEqual(list(WEAPONS_BATCH_20261205), [row["id"] for row in GEAR])
        self.assertEqual({s["id"]: s["job"] for s in DATA["sets"]}, SET_JOBS)
        for row in GEAR:
            item = WEAPONS_BATCH_20261205[row["id"]]
            if item.id in LIVE_ARMS:                 # the catalogue's copy has its live stats, and the rest is the pack's
                self.assertEqual(replace(CATALOG[item.id], bonuses=item.bonuses, element=item.element), item)
            else:
                self.assertIs(CATALOG[item.id], item)
            self.assertEqual(item.jobs, (SET_JOBS[row["set"]],), item.id)
            self.assertEqual(item.characters, ())
            self.assertIn(item.slot, ("weapon", "shield"))

    def test_job_existence_is_as_documented(self):
        self.assertTrue(PLAYABLE <= set(JOBS))
        self.assertFalse(NOT_YET_PLAYABLE & set(JOBS))

    def test_rungs_and_prices_ladder_per_set_and_slot(self):
        for s in DATA["sets"]:
            for slot in ("weapon", "shield"):
                items = [CATALOG[i] for i in s["ids"] if CATALOG[i].slot == slot]
                if not items:
                    continue
                self.assertEqual([i.rung for i in items], [1, 2, 3, 4], (s["id"], slot))
                self.assertEqual([i.suggested_price for i in items], [55, 110, 175, 250], (s["id"], slot))
        for row in GEAR:
            self.assertEqual(row["signature"], row["rung"] == 4, row["id"])

    def test_only_the_locked_job_can_equip(self):
        for job in (*JOBS, *NOT_YET_PLAYABLE, None, "Unbound"):
            for item_id, item in WEAPONS_BATCH_20261205.items():
                member = {"name": "Tester", "job": job, "hp": 10}
                ok, message = equip(member, item.slot, item_id, {item_id: 1}, [member])
                allowed = job == item.jobs[0]
                self.assertEqual(can_wear(member, item), allowed, (job, item_id))
                # equip() reads the job string, so an unplayable job only matters once it is bindable.
                self.assertEqual(ok, allowed, (job, item_id, message))

    def test_greatswords_use_the_weapon_slot(self):
        for item_id in ("bearers_bastard_sword", "ensifer_estoc", "flamecut_flamberge", "oathbearer_zweihander"):
            item = CATALOG[item_id]
            self.assertEqual((item.slot, item.weapon_type, item.basic_attack_fx),
                             ("weapon", "greatsword", "sword_strike"))

    def test_only_the_stats_in_live_arms_are_live(self):
        for job, weapon, shield in (("Tidecaller", "deepwood_wand", "pearlcrest_orb"),
                                    ("Weaver", "nightwood_distaff", "nightloom_hand_frame"),
                                    ("Saint", "bastion_warmace", "dawnward_codex")):
            member = {"name": "Tester", "job": job, "hp": 10, "magic": 9, "defense": 4, "strength": 5}
            stats = ("magic", "defense", "magic_defense", "max_hp", "max_mp", "strength", "agility")
            before = {s: stat_value(member, s, 0) for s in stats}
            member["equipment"] = {"weapon": weapon, "shield": shield}
            live = [LIVE_ARMS[item][0] for item in member["equipment"].values()]
            self.assertEqual({s: before[s] + sum(b.get(s, 0) for b in live) for s in stats},
                             {s: stat_value(member, s, 0) for s in stats})
        for item in WEAPONS_BATCH_20261205.values():
            self.assertEqual(item.bonuses, {}, item.id)
            self.assertEqual(item.crit_bonus, 0, item.id)

    def test_existing_lineup_and_class_kits_are_untouched(self):
        self.assertEqual(len(SIGNATURE), 36)
        self.assertFalse(set(WEAPONS_BATCH_20261205) & set(SIGNATURE))
        for job in JOBS:
            self.assertFalse({item.id for item in class_kit(job)} & set(WEAPONS_BATCH_20261205))

    def test_icons_are_32x32_rgba_and_byte_for_byte(self):
        self.assertEqual(set(ICON_SHA256), set(WEAPONS_BATCH_20261205))
        for row in GEAR:
            item = WEAPONS_BATCH_20261205[row["id"]]
            path = gear_icon(item)
            self.assertIsNotNone(path, row["id"])
            self.assertEqual(path.parent.name, SET_JOBS[row["set"]].lower())
            self.assertEqual(_png_size(path), (32, 32), row["id"])
            self.assertEqual(path.read_bytes()[25], 6, row["id"])  # PNG colour type 6 = RGBA
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            self.assertEqual(digest, ICON_SHA256[row["id"]], row["id"])
            self.assertEqual(digest, row["dest_sha256"], row["id"])

    def test_placeholder_hooks_are_stored(self):
        self.assertEqual(CATALOG["deepwood_wand"].hook_parts, (("ability", "Riptide", 15, ""),))
        self.assertEqual(CATALOG["deepwood_wand"].element, "water")
        self.assertEqual(CATALOG["nightwood_wand"].element, "onyx")
        self.assertEqual(CATALOG["vigil_censer_mace"].hook_parts, (("ability", "Purify", 15, ""),))
        self.assertEqual(CATALOG["cloister_stone_mace"].hook_parts, (("max_hp", "Max HP", 4, ""),))
        self.assertEqual(CATALOG["dawnward_codex"].magic_bonus, 4)
        self.assertEqual(CATALOG["mirestone_staff"].element, "earth")
        self.assertEqual(CATALOG["oathbearer_zweihander"].element, "topaz")
        self.assertEqual(CATALOG["crowsbeak_watch_hammer"].hook_parts, (("ability", "Armor Break", 10, ""),))
        for item in WEAPONS_BATCH_20261205.values():
            self.assertTrue(item.hook, item.id)
            self.assertTrue(item.hook_parts, item.id)

    def test_only_the_two_known_names_clip_in_the_equip_list(self):
        over = {i.id for i in WEAPONS_BATCH_20261205.values() if len(i.name) > EQUIP_NAME_LIMIT}
        self.assertEqual(over, KNOWN_CLIPPED)


if __name__ == "__main__":
    unittest.main()
