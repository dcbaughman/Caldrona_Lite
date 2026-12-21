"""Exercise the actual Tk composites, battle selection and preview controls."""
from pathlib import Path
from types import SimpleNamespace
import tkinter as tk
import unittest

from equipment import CATALOG
from player_motion import PlayerMotionArt, PROFILE_HEROES, PROFILE_JOBS
from sword_layers import SWORDS


class SwordLayerTests(unittest.TestCase):
    def test_sheets_and_original_swing(self):
        root = tk.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        assets = Path(__file__).resolve().parent / "assets"
        art = PlayerMotionArt(root, assets)
        original = tk.PhotoImage(master=root, file=str(
            assets / "battle/party-profiles/retri-unbound.png"))
        ref = tk.PhotoImage(master=root, width=80, height=40)
        self.assertCountEqual(SWORDS, [k for k, v in CATALOG.items() if v.weapon_type == "sword"])
        for slot in range(19, 46):
            x, y = slot % 8 * 80, slot // 8 * 40
            ref.tk.call(ref, "copy", original, "-from", x, y, x+80, y+40, "-compositingrule", "set")
            images = set()
            for weapon in SWORDS:
                frame = art.profile(slot, weapon=weapon)
                self.assertIs(frame, art.profile(slot, weapon=weapon, full=True))
                self.assertEqual((frame.width(), frame.height()), (160, 80))
                small = frame.subsample(2)
                data = small.tk.call(small, "data", "-format", "png")
                if weapon == "training_sword":
                    self.assertEqual(data, ref.tk.call(ref, "data", "-format", "png"), slot)
                images.add(data)
            self.assertEqual(len(images), len(SWORDS), slot)
        for name in PROFILE_HEROES:
            for job in PROFILE_JOBS:
                for slot in range(19, 46):
                    images = set()
                    for weapon in SWORDS:
                        frame = art.profile(slot, name, job, weapon=weapon)
                        images.add(frame.tk.call(frame, "data", "-format", "png"))
                    self.assertEqual(len(images), len(SWORDS), (name, job, slot))
        self.assertEqual(len(art.swords.blades), 7)
        self.assertEqual(len(art.swords.bodies), 14)
        self.assertLessEqual(len(art.swords.frames), 128)

    def test_equipped_blade_at_contact_and_preview(self):
        from battle import BattleModel, ENEMIES
        from stats import RETRI, TEMUR, member
        from test_battle_ui import BattleIntegrationTests
        case = BattleIntegrationTests()
        case.setUp()
        self.addCleanup(case.tearDown)
        app = case.app
        scene = app.battle
        actor = member("Retri", RETRI)
        actor.update(job="Sollers", agility=40, equipment={"weapon": "shadow_edge"})
        scene.start(BattleModel(ENEMIES[0], party=[actor]), 0)
        scene.confirm(0)
        scene.confirm(0)
        release = scene._motion_timing(scene.attack_fx)[1]
        scene.update((release+1)/1000)
        self.assertIs(scene.party_image(0), scene.player_art.profile(30, "Retri", "Sollers", weapon="shadow_edge"))
        scene.close()
        ally = member("Temur", TEMUR)
        ally.update(job="Saint", agility=40, equipment={"weapon": "sunsteel_blade"})
        scene.start(BattleModel(ENEMIES[0], party=[ally]), 0)
        scene.confirm(0)
        scene.confirm(0)
        release = scene._motion_timing(scene.attack_fx)[1]
        scene.update((release+1)/1000)
        self.assertIs(scene.party_image(0), scene.player_art.profile(
            30, "Temur", "Saint", weapon="sunsteel_blade"))
        app._draw_menu()
        app._key_down(SimpleNamespace(keysym="t"))
        app._change_lab_tab(-1)
        app._change_lab_tab(-1)
        lab = app.player_move_lab
        for compare in (False, True):
            if compare:
                lab.toggle_comparison()
            lab.index = lab.MOVES.index("sword")
            app._draw_player_move_lab()
            lab.step(11)
            before = lab.rendered, lab.paused, lab.scale
            def sprites():
                return [app.canvas.itemcget(item, "image") for _, item in lab.actors]
            first = sprites()
            app._key_down(SimpleNamespace(keysym="w"))
            app.keys.discard("w")
            self.assertEqual(before, (lab.rendered, lab.paused, lab.scale))
            self.assertNotEqual(first[0], sprites()[0])
            self.assertEqual(first[1], sprites()[1])
            retri = sprites()[0]
            app._key_down(SimpleNamespace(keysym="s"))
            app.keys.discard("s")
            self.assertEqual(before, (lab.rendered, lab.paused, lab.scale))
            self.assertEqual(retri, sprites()[0])
            self.assertNotEqual(first[1], sprites()[1])
            for _ in SWORDS[1:]:
                lab.cycle_sword()
                lab.cycle_sword("Temur")
            self.assertEqual(lab.sword_indices, {"Retri": 0, "Temur": 0})
            if compare:
                app._change_player_move_outfit()
                lab.cycle_sword("Temur")
                self.assertEqual(lab.job, "Seer")
                self.assertEqual(before, (lab.rendered, lab.paused, lab.scale))
                self.assertIn("Practice Sword", app.canvas.itemcget(lab.title, "text"))
        self.assertEqual(actor["equipment"]["weapon"], "shadow_edge")
