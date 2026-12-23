"""Opening fairness, starter skills, stakes, weapon ATK, and battle impact."""
import random
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock

from battle import (BattleModel, DEN_MOTHER, ENEMIES, GRASSLAND_ENEMIES, SHALEHORN,
                    ShalehornBattle, DenMotherBattle)
from classes import bind_job
from combat_math import physical_damage
from equipment import CATALOG, STARTER_LOADOUT, weapon_atk
from research import LESSONS, grant_opening_skill, initialize_research, kit_for
from stats import RETRI, TEMUR, member
import test_battle_ui


ROOT = Path(__file__).resolve().parent


class OpeningAndSkillTests(unittest.TestCase):
    def test_fast_enemies_wait_for_every_party_opening_turn(self):
        retri, temur = member("Retri", RETRI), member("Temur", TEMUR)
        wolf = next(foe for foe in GRASSLAND_ENEMIES if foe.name == "Ashmane Wolf")
        stalker = replace(ENEMIES[0], name="Brood Stalker", agility=13)
        for foe in (wolf, stalker, SHALEHORN, DEN_MOTHER):
            with self.subTest(foe=foe.name):
                model = BattleModel(foe, party=[dict(retri), dict(temur)])
                if foe.name == "Den Mother":
                    model = DenMotherBattle(party=[dict(retri), dict(temur)])
                elif foe.name == "Shalehorn":
                    model = ShalehornBattle(foe, party=[dict(retri), dict(temur)])
                model.begin_ctb()
                preview = model.ctb.preview(4)
                self.assertEqual(preview[0][0], "party")
                self.assertEqual({key for key in preview[:2]}, {("party", 0), ("party", 1)})
                self.assertTrue(all(key[0] == "party" for key in preview[:2]))

    def test_shalehorn_ctb_lets_the_marked_ally_guard_before_charge(self):
        party = [member("Retri", RETRI), member("Temur", TEMUR)]
        battle = ShalehornBattle(SHALEHORN, party=party, rng=random.Random(1))
        battle.begin_ctb()
        self.assertEqual(battle.ctb.current[0], "party")
        battle.actor = battle.ctb.current[1]
        self.assertTrue(battle.command("Guard"))
        battle.finish_ctb_turn()
        while battle.ctb.current[0] == "party":
            battle.command("Guard")
            battle.finish_ctb_turn()
        self.assertEqual(battle.ctb.current, ("enemy", 0))
        battle.pending_reply = True
        battle.reply(0)
        self.assertTrue(battle.exposed)
        self.assertEqual(battle.hits[battle.mark], 0)

    def test_paths_start_with_their_opener_and_cheap_openers_are_rank_three(self):
        retri = member("Retri", RETRI)
        initialize_research(retri)
        self.assertEqual(retri["researched"], ["unbound_quick_cut"])
        self.assertEqual(LESSONS["Unbound"][0].action_rank, 3)
        self.assertTrue(bind_job(retri, "Sollers"))
        self.assertIn("sollers_knife_flick", retri["researched"])
        self.assertEqual(kit_for("Sollers")[0].id, "sollers_knife_flick")
        saint = member("Temur", TEMUR)
        initialize_research(saint)
        grant_opening_skill(saint)
        self.assertEqual(saint["researched"], ["unbound_quick_cut"])


class WeaponAndStakesTests(unittest.TestCase):
    def test_weapon_atk_adds_to_physical_damage(self):
        plain = member("Retri", RETRI)
        armed = member("Retri", RETRI)
        armed["equipment"] = {"weapon": "practice_sword"}
        self.assertEqual(weapon_atk(armed), CATALOG["practice_sword"].atk)
        self.assertGreater(CATALOG["practice_sword"].atk, 0)
        rng = Mock()
        rng.randint.return_value = 256
        crit = Mock()
        crit.randint.return_value = 99
        a = BattleModel(ENEMIES[0], party=[plain], rng=rng, crit_rng=crit)
        b = BattleModel(ENEMIES[0], party=[armed], rng=rng, crit_rng=crit)
        a.command("Attack")
        b.command("Attack")
        self.assertEqual(a.damage, physical_damage(8, 1, 256))
        self.assertEqual(b.damage, a.damage + CATALOG["practice_sword"].atk)

    def test_new_journey_equips_starters_and_defeat_keeps_potion_hoard(self):
        case = test_battle_ui.BattleIntegrationTests()
        case.setUp()
        self.addCleanup(case.tearDown)
        app = case.app
        self.assertEqual(app.party[0]["equipment"]["weapon"], STARTER_LOADOUT["Retri"]["weapon"])
        self.assertEqual(app.party[0]["researched"], ["unbound_quick_cut"])
        app._recruit(member("Temur", TEMUR))
        self.assertEqual(app.party[1]["equipment"]["weapon"], "miner_blade")
        app.gold = 20
        app.potions = 7
        app.party[0]["hp"] = 12
        app.battle.model = BattleModel(ENEMIES[0], party=app.party, potions=7)
        app.battle.model.party[0]["hp"] = 12
        app._finish_battle("defeat")
        self.assertEqual(app.gold, 10)
        self.assertEqual(app.potions, 7)
        self.assertEqual(app.party[0]["hp"], RETRI["max_hp"])

    def test_victory_revives_ko_allies_and_restores_modest_mp(self):
        case = test_battle_ui.BattleIntegrationTests()
        case.setUp()
        self.addCleanup(case.tearDown)
        app = case.app
        app._recruit(member("Temur", TEMUR))
        app.party[0]["mp"] = 3
        app.party[1]["hp"] = 0
        model = BattleModel(ENEMIES[0], party=app.party)
        model.party[1]["hp"] = 0
        model.outcome = "victory"
        app.battle.model = model
        app._finish_battle("victory")
        self.assertGreater(app.party[1]["hp"], 0)
        self.assertLessEqual(app.party[1]["hp"], app.party[1]["max_hp"] // 4 + 1)
        self.assertEqual(app.party[0]["mp"], 5)


class ImpactTests(unittest.TestCase):
    def test_battle_sfx_files_exist_and_headless_playback_is_safe(self):
        for name in ("hit", "crit", "guard", "miss"):
            path = ROOT / "assets" / "audio" / f"battle-{name}.wav"
            self.assertTrue(path.is_file(), name)
            self.assertGreater(path.stat().st_size, 44)
        case = test_battle_ui.BattleIntegrationTests()
        case.setUp()
        self.addCleanup(case.tearDown)
        case.app.pygame = None
        case.app._play_battle_sfx("hit")
        case.app.battle.play_sfx("guard")

    def test_hitstop_and_hold_to_skip_change_action_timing(self):
        case = test_battle_ui.BattleIntegrationTests()
        case.setUp()
        self.addCleanup(case.tearDown)
        scene = case.app.battle
        actor = member("Retri", RETRI)
        actor["agility"] = 40
        model = BattleModel(replace(ENEMIES[0], hp=80), party=[actor], rng=random.Random(1))
        scene.start(model, 0)
        scene.confirm(0)
        scene.confirm(0)
        impact = scene.attack_contact_ms / 1000
        scene.update(impact + 0.01)
        self.assertTrue(scene._impact_cued)
        frozen = scene._impact_clock(impact + 0.02, impact, missed=False)
        self.assertAlmostEqual(frozen, impact + 0.01)
        scene.skip_held = True
        scene._reset_impact()
        scene.phase, scene.phase_at = "hero_action", 0
        self.assertGreater(scene._paced_now(0.2), 0.2)


if __name__ == "__main__":
    unittest.main()
