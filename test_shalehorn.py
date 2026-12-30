import copy
import random
import time
import tkinter as tk
import unittest
from unittest.mock import Mock, patch

import Caldrona_Lite as game
from battle import SHALEHORN, ShalehornBattle
from display_settings import DisplayConfig
from save_game import capture


class ShalehornTests(unittest.TestCase):
    def test_trail_search_gate_starts_solo_fight_and_does_not_replay_after_victory(self):
        with patch.object(tk.Tk, "mainloop"), patch.object(game.CaldronaLite, "_init_controller",
                lambda a: setattr(a, "pygame", None)), patch.object(game, "load_display", return_value=DisplayConfig()):
            a = game.CaldronaLite()
        self.addCleanup(a._close)
        a.root.withdraw()
        a._play_music = Mock()
        a._play_sfx = Mock()
        a.supplies = {}
        a._start_cavern(from_trail=True)

        def advance_dialogue():
            while a.dialogue.active:
                a._activate()

        advance_dialogue()
        a.mine_story.update_walk(a.mine_story.started + 2)
        a.mine_story.update(a.mine_story.started + 2)
        a.mine_story.update_walk(a.mine_story.started + 2)
        advance_dialogue()
        a.mine_story.update_walk(a.mine_story.started + 3)
        self.assertEqual((a.screen, a.temur_story), ("game", "searching"))

        door_x, door_y = a.outer_door
        a.x, a.y, a.direction = (door_x + .5) * game.TILE, (door_y + 1.5) * game.TILE, "up"
        a._activate()
        self.assertTrue(a.in_chamber and a.boss_intro)
        intro = a.shalehorn_intro
        self.assertEqual(a.screen, "shalehorn_intro")
        self.assertFalse(a.dialogue.active)
        self.assertEqual(a._world_tile(), (70, 20))
        a._update_dialogue_music(intro.started)
        self.assertTrue(a._dialogue_quiet)
        intro.update(intro.started + 2.8)
        self.assertEqual(a._world_tile(), (70, 17))
        self.assertEqual(a.canvas.itemcget(intro.stone.item, "state"), "normal")
        self.assertEqual(a.canvas.itemcget(a.ondastela_item, "state"), "hidden")
        self.assertNotIn(a.stone_tile, a.shalehorn_footprint)
        self.assertTrue(any(a.canvas.type(i) == "line" for i in a.canvas.find_withtag("hollow_fx")))
        intro.update(intro.started + 4.0)
        self.assertNotEqual(a.shalehorn_shake, (0, 0))
        self.assertEqual(a.canvas.itemcget(a.temur_item, "state"), "hidden")
        intro.update(intro.started + 4.6)
        self.assertEqual(a.canvas.itemcget(a.temur_item, "state"), "normal")
        self.assertEqual(a.canvas.itemcget(a.temur_item, "image"), str(a.mine_story.temur_drop))
        falling_y = a.canvas.coords(a.temur_item)[1]
        intro.update(intro.started + 4.83)
        self.assertGreater(a.canvas.coords(a.temur_item)[1], falling_y)
        self.assertEqual(a.canvas.itemcget(a.temur_item, "image"), str(a.mine_story.temur_impact))
        intro.update(intro.started + 5.14)
        self.assertEqual(a.canvas.itemcget(a.temur_item, "image"), str(a.mine_story.fallen_temur))
        intro.update(intro.started + 6)
        self.assertFalse(a.canvas.find_withtag("hollow_fx"))
        self.assertEqual(a.shalehorn_shake, (0, 0))
        self.assertEqual(a._world_tile(), (70, 16))
        self.assertTrue(a.dialogue.active)
        a._update_world(force=True)
        self.assertEqual(a.canvas.itemcget(a.cave_objective, "text"), "")
        self.assertEqual(a.canvas.itemcget(a.temur_item, "state"), "normal")
        advance_dialogue()
        self.assertEqual(a.screen, "battle_in")
        a._update_battle_transition(time.monotonic() + 1)
        self.assertIsNone(a.shalehorn_intro)
        a._play_music.assert_called_with(game.ASSETS / "audio" / "first-boss.mp3", restart=True)
        model = a.battle.model
        self.assertIsInstance(model, ShalehornBattle)
        self.assertEqual([member["name"] for member in model.party], ["Retri"])
        if a.battle.phase == "enemy_action":
            a.battle.update(a.battle.phase_at + a.battle.shalehorn_fx.duration + .01)
        model.enemy_hp = 1
        a.battle.confirm(0)
        a.battle.confirm(0)
        a.battle.update(1)
        self.assertEqual(a.battle.phase, "boss_dust")
        a.battle.update(2.3)
        for _ in range(6):
            if a.screen != "battle":
                break
            a._activate()
        self.assertEqual(a.screen, "battle_out")
        a._update_battle_transition(time.monotonic() + 1)
        self.assertTrue(a.boss_cleared)
        self.assertEqual(a.canvas.itemcget(a.cave_objective, "text"), "Help Temur")
        self.assertEqual(a.canvas.itemcget(a.temur_item, "image"), str(a.mine_story.fallen_temur))
        cleared = capture(a)

        def rescue():
            advance_dialogue()
            self.assertEqual(a.screen, "cave_walk")
            a.mine_story.update_walk(a.mine_story.started + 1)
            self.assertEqual(a.screen, "temur_rescue")
            a.mine_story.update_rescue(a.mine_story.started + .3)
            self.assertTrue(a.canvas.find_withtag("rescue_dust"))
            a.mine_story.update_rescue(a.mine_story.started + 1)
            self.assertFalse(a.canvas.find_withtag("rescue_dust"))
            self.assertEqual(len(a.party), 1)
            advance_dialogue()
            self.assertEqual((a.screen, a.temur_story), ("game", "joined"))
            self.assertEqual([p["name"] for p in a.party], ["Retri", "Temur"])

        rescue()

        # A journey saved when he could be left by the stone finds him there, on his feet.
        a._load_journey(dict(copy.deepcopy(cleared), temur_story="waiting"))
        self.assertEqual(a.temur_tile, (69, 15))
        self.assertFalse(a.dialogue.active)
        a.x, a.y, a.direction = 70.5 * game.TILE, 15.5 * game.TILE, "left"
        a._activate()
        advance_dialogue()
        self.assertEqual([p["name"] for p in a.party], ["Retri", "Temur"])

        # Outstanding searches from older, already-cleared journeys can still finish.
        a._load_journey(cleared)
        rescue()
        self.assertEqual(a.canvas.itemcget(a.cave_objective, "text"), "")
        self.assertEqual(a.canvas.itemcget(a.temur_item, "state"), "hidden")

        a._load_journey(capture(a))
        a.x, a.y, a.direction = (door_x + .5) * game.TILE, (door_y + 1.5) * game.TILE, "up"
        a.in_chamber = False
        a._activate()
        self.assertTrue(a.in_chamber and a.boss_cleared)
        self.assertFalse(a.boss_intro or a.dialogue.active)
        self.assertEqual([p["name"] for p in a.party], ["Retri", "Temur"])
        a.x, a.y, a.direction = 70.5 * game.TILE, 15.5 * game.TILE, "up"
        a.cave_story["stone_warning"] = True                 # Theo's part in it is test_emeric.py's
        a._activate()
        self.assertEqual((a.screen, a.astral_scene.phase), ("astral", "reveal"))

    def test_charge_fracture_tremor_and_burrow(self):
        party = [dict(name=name, hp=600, max_hp=600) for name in ("Retri", "Temur")]
        battle = ShalehornBattle(SHALEHORN, party=party, rng=random.Random(1))

        def round_of(*actions):
            for index, action in enumerate(actions):
                self.assertTrue(battle.command(action))
                self.assertEqual(battle.next_party_turn(), index < len(actions)-1)
            battle.reply()

        round_of("Guard", "Attack")
        self.assertTrue(battle.exposed)
        self.assertEqual(party[0]["hp"], 600)
        before = battle.enemy_hp
        round_of("Attack", "Attack")
        self.assertGreaterEqual(before-battle.enemy_hp, 8)
        self.assertEqual(battle.hits, {0: 10, 1: 10})
        round_of("Attack", "Attack")
        self.assertTrue(battle.buried)
        before = battle.enemy_hp
        round_of("Attack", "Guard")
        self.assertEqual(battle.enemy_hp, before)
        self.assertFalse(battle.buried)

    def test_formation_door_rewards_stone_and_exit(self):
        with patch.object(tk.Tk, "mainloop"), patch.object(game.CaldronaLite, "_init_controller",
                lambda a: setattr(a, "pygame", None)), patch.object(game, "load_display", return_value=DisplayConfig()):
            a = game.CaldronaLite()
        self.addCleanup(a._close)
        a.root.withdraw()
        a._play_music = Mock()
        a._start_cavern()
        a.dialogue.clear()
        for name in ("Temur", "Mira", "Orin"):
            a._recruit(dict(name=name, hp=60, max_hp=60))
        self.assertFalse(a.party[-1]["active"])
        menu = a.game_menu
        menu.open()
        menu.selection = 4
        menu.activate()
        menu.activate()  # Bench Retri.
        for n in range(3):
            menu.navigate("down", 10+n)
        menu.activate()  # Activate Orin.
        menu.close()
        door_x, door_y = a.outer_door
        a.x, a.y, a.direction = (door_x + .5) * game.TILE, (door_y + 1.5) * game.TILE, "up"
        a._activate()
        self.assertFalse(a.shalehorn_intro.search)
        a._activate()  # Skip the entrance on a journey where Temur is already with us.
        self.assertTrue(a.in_chamber and a.dialogue.active)
        while a.dialogue.active:
            a._activate()
        a._update_battle_transition(time.monotonic()+1)
        a._play_music.assert_called_with(game.ASSETS / "audio" / "first-boss.mp3", restart=True)
        model = a.battle.model
        self.assertEqual([p["name"] for p in model.party], ["Temur", "Mira", "Orin"])
        # Shalehorn can win the opening CTB turn. Resolve it before selecting Attack.
        if a.battle.phase == "enemy_action":
            a.battle.update(a.battle.phase_at + a.battle.shalehorn_fx.duration + .01)
        model.enemy_hp = 1
        a.battle.confirm(0)
        a.battle.confirm(0)
        a.battle.update(1)
        self.assertEqual(a.battle.phase, "boss_dust")
        a.battle.update(2.3)
        self.assertEqual(a.battle.phase, "result")
        labels = {a.canvas.itemcget(i, "text") for i in a.canvas.find_withtag("battle") if a.canvas.type(i) == "text"}
        self.assertTrue({"TEMUR", "MIRA", "ORIN"} <= labels)
        self.assertNotIn("RETRI", labels)
        for _ in range(6):
            if a.screen != "battle":
                break
            a._activate()  # Review each party member's level-up changes.
        self.assertEqual(a.screen, "battle_out")
        a._update_battle_transition(time.monotonic()+1)
        self.assertTrue(a.boss_cleared)
        a.dialogue.clear()
        a.x, a.y, a.direction = 70.5*game.TILE, 15.5*game.TILE, "up"
        a.cave_story["stone_warning"] = True
        a._activate()
        self.assertTrue(a.astral_sync)
        self.assertEqual(a.screen, "astral")
        self.assertEqual(a.astral_scene.phase, "reveal")
        a._activate()  # Finish the stone reveal.
        a._activate()  # Review Seer for Retri.
        self.assertEqual(a.astral_scene.phase, "confirm")
        a.astral_scene.navigate("left", 1)
        a._activate()  # Confirm the permanent choice.
        self.assertEqual(a.party[0]["job"], "Seer")
        a._back()
        menu.open()
        menu.selection = 8
        self.assertEqual(menu.activate(), "sync")
        menu.close()
        a.x, a.y, a.direction = 70.5*game.TILE, 20.5*game.TILE, "down"
        a._activate()
        self.assertFalse(a.in_chamber)
