"""Catalog, pose, animation lab and combat integration checks."""
from pathlib import Path
from types import SimpleNamespace
import unittest

from judge_equipment_layers import judge
from player_motion import WEAPON_CHOICES


class EquipmentLayerTests(unittest.TestCase):
    def test_tidecaller_and_weaver_weapon_tracks(self):
        from equipment import WEAPONS_BATCH_20261221
        from player_motion import action_motion
        for key, item in WEAPONS_BATCH_20261221.items():
            actor = {"job": item.jobs[0], "equipment": {"weapon": key}}
            style = {"whip": "whip", "shears": "dagger"}[item.weapon_type]
            self.assertIn(key, WEAPON_CHOICES[style])
            for tag in ("attack", "weapon"):
                self.assertEqual(action_motion(actor, tag).style, style)

    def test_equipment_layers(self):
        self.assertEqual(judge(Path(__file__).resolve().parent / "assets"), [])

    def test_preview_and_battle(self):
        from battle import BattleModel, ENEMIES
        from equipment import item_for
        from stats import TEMUR, member
        from test_battle_ui import BattleIntegrationTests
        case = BattleIntegrationTests()
        case.setUp()
        self.addCleanup(case.tearDown)
        app = case.app
        scene = app.battle
        actor = member("Temur", TEMUR)
        actor.update(agility=40, job="Saint", equipment={"weapon": "shalehorn_crook"})
        scene.start(BattleModel(ENEMIES[0], party=[actor]), 0)
        scene.confirm(0)
        scene.confirm(0)
        release = scene._motion_timing(scene.attack_fx)[1]
        scene.update((release+1)/1000)
        self.assertIs(scene.party_image(0), scene.player_art.frame(actor, "staff", 2))
        self.assertIsNot(scene.party_image(0), scene.player_art.frame(
            dict(actor, equipment={}), "staff", 2))
        scene.close()
        app._draw_menu()
        app._key_down(SimpleNamespace(keysym="t"))
        app._change_lab_tab(-1)
        app._change_lab_tab(-1)
        lab = app.player_move_lab

        def sprites():
            return [app.canvas.itemcget(item, "image") for _, item in lab.actors]

        for style, choices in WEAPON_CHOICES.items():
            with self.subTest(style=style):
                lab.index = lab.MOVES.index(style)
                app._draw_player_move_lab()
                lab.step(1)
                before = lab.rendered, lab.paused
                for index, key in enumerate(("w", "s")):
                    previous = sprites()
                    app._key_down(SimpleNamespace(keysym=key))
                    app.keys.discard(key)
                    self.assertEqual(before, (lab.rendered, lab.paused))
                    self.assertNotEqual(previous[index], sprites()[index])
                    self.assertEqual(previous[1-index], sprites()[1-index])
                for _ in choices:
                    lab.cycle_weapon("Retri")
                    selected = lab._weapon("Retri")
                    self.assertIn(item_for(selected).name, app.canvas.itemcget(lab.title, "text"))
                    if style == "staff":
                        self.assertEqual(WEAPON_CHOICES["cast_staff"][
                            lab.weapon_indices["cast_staff"]["Retri"]], selected)
        self.assertEqual(actor["equipment"]["weapon"], "shalehorn_crook")
