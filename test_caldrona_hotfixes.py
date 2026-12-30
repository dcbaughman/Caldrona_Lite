"""Cross-check the live canvas and story flags with real battle and map assets."""
import random
import unittest

import battle
import frog_motion
import waterway_map as M
from stats import RETRI, TEMUR, member, stat_value
import test_battle_ui
import test_waterway


class BattleChecks(unittest.TestCase):
    def setUp(self):
        case = test_battle_ui.BattleIntegrationTests()
        case.setUp()
        self.addCleanup(case.tearDown)
        self.app = case.app
        self.scene = case.app.battle
        self.hero = member("Retri", RETRI)
        self.hero.update(agility=60, level=20, hp=300, max_hp=300)

    def labels(self):
        c = self.app.canvas
        return [c.itemcget(i, "text") for i in c.find_all() if c.type(i) == "text"]

    def test_remedy_target_labels(self):
        a = self.app
        a.party[0]["ailments"] = {"poison": -1, "darkness": -1}
        a.supplies = {"Remedy": 1}
        menu = a.game_menu
        menu.open()
        menu.activate()
        menu.item_index = list(menu.inventory()).index("Remedy")
        menu.activate()
        self.assertIn("Poison, Darkness", self.labels())
        menu.back()
        menu.back()
        self.hero["ailments"] = {"silence": -1}
        m = battle.BattleModel(battle.ENEMIES[0], party=[self.hero, member("Temur", TEMUR)],
                               supplies={"Remedy": 1})
        s = self.scene
        s.start(m, 0)
        s.selection = s.COMMANDS.index("Items")
        s.confirm(0)
        s.selection = m.item_names().index("Remedy")
        s.confirm(0)
        self.assertTrue(any("Remedy" in t and "Silence" in t for t in self.labels()))
        s.navigate("down", .1)
        self.assertTrue(any("Temur" in t and "Healthy" in t for t in self.labels()))
        self.assertEqual(m.supply_count("Remedy"), 1)

    def test_all_bosses_dissolve_before_rewards(self):
        s = self.scene
        for kind in (battle.EmberWyvernBattle, battle.DenMotherBattle, battle.ShalehornBattle,
                     battle.SumpmawBattle):
            with self.subTest(kind=kind):
                args = [battle.SHALEHORN] if kind is battle.ShalehornBattle else []
                m = kind(*args, party=[self.hero.copy()])
                if kind is battle.EmberWyvernBattle:
                    self.assertEqual(m.enemy.level, 20)
                    m.stage = 3
                s.start(m, 0)
                m.health[:] = [0]*len(m.health)
                m._check_outcome()
                s._finish_action(1)
                self.assertEqual(s.phase, "boss_dust")
                self.assertIsNone(s.confirm(1.1))
                s.update(1.39)
                self.assertTrue(s.canvas.find_withtag("boss_mote"))
                s.update(2.3)
                self.assertFalse(s.canvas.find_withtag("boss_dust"))
                self.assertEqual(s.phase, "result")
                self.assertIn("BATTLE COMPLETE", self.labels())
                s.close()

    def test_formation_and_garnet_power(self):
        s = self.scene
        frog, handler = battle.DRAIN_TOAD, battle.DREG_LOOKOUT
        for group in ([frog, handler], [handler, frog], [frog, battle.MURKLING, handler]):
            m = battle.BattleModel(group, party=[self.hero], rng=random.Random(7))
            s.start(m, 0, backdrop="waterway")
            x, y = s.enemy_positions[group.index(frog)]
            hx, hy = s.enemy_positions[group.index(handler)]
            self.assertLess(hx, x)
            self.assertLess(hy, y)
            s.close()
        m = battle.BattleModel([frog, handler], hp=300, rng=random.Random(1), crit_rng=random.Random(4))
        m.pending_reply = True
        m.reply(1)
        self.assertEqual(m.garnet_toad, 0)
        self.assertIn("Garnet", m.enemy_intent(0))
        m.pending_reply = True
        m.reply(0)
        self.assertGreater(m.damage, frog.attack[1])
        self.assertIsNone(m.garnet_toad)
        self.assertNotIn("Garnet", m.enemy_intent(0))
        c = self.app.canvas
        frog_motion.draw(c, "test", frog_motion.HIT-.001, (300, 210), (740, 250))
        self.assertLess(c.bbox(frog_motion.TAG)[2], c._value(460))


class RoomChecks(unittest.TestCase):
    def test_dregs_run_and_bunks_are_safe(self):
        case = test_waterway.WaterwayStoryTests()
        case.setUp()
        self.addCleanup(case.doCleanups)
        case.go_down()
        a, deep = case.a, case.deep
        case.place((66, 28))
        deep._gang_gone()
        scene = a._departure
        self.assertEqual(len(scene.walkers), 3)
        for _, _, path, _ in scene.walkers:
            self.assertTrue(set(path) <= M.floor())
        scene.update(scene.start+3)
        self.assertIsNone(a._departure)
        case.place((69, 15), "up")
        self.assertTrue(deep.blocked(M.BUNK_DOOR[0]))
        self.assertTrue(deep.interact())
        self.assertFalse(any(map(deep.blocked, M.BUNK_DOOR)))
        door = deep.items["bunk-door"]
        self.assertEqual(a.canvas.itemcget(door, "state"), "normal")
        self.assertEqual(a.canvas.itemcget(door, "image"), str(a.canvas._image(deep.scaled("bunk-door-open"))))
        for tile in M.floor():
            if M.zone(tile)[0] == "Crew Bunks":
                self.assertEqual(deep.odds(tile), 0)
        for index, (x, y) in enumerate(sorted(M.BEDS)):
            a.party[0].update(hp=1, mp=0, ailments={"poison": -1})
            a.party[1]["hp"] = 0
            case.place((x, y+1), "up")
            self.assertEqual(deep.hint((x,y)), "REST")
            self.assertTrue(deep.interact())
            self.assertEqual(a.screen, "bunk_rest")
            rest = a.bunk_rest
            self.assertEqual(a._play_music.call_args.args[0], deep.lullaby)
            rest.update(rest.started + 3)
            self.assertEqual(len(rest.sleepers), 2)
            self.assertEqual(a.party[0]["hp"], 1)
            self.assertTrue(a.canvas.find_withtag("bunk_motion"))
            if index == 0:
                rest.update(rest.started+rest.DURATION+.1)
            elif index == 1:
                a._activate()
            else:
                a._back()
            self.assertEqual(a.screen, "game")
            self.assertFalse(a.canvas.find_withtag(rest.TAG))
            self.assertEqual(a._play_music.call_args.args[0], a._area_music())
            case.read()
            for person in a.party:
                self.assertEqual(person["hp"], stat_value(person, "max_hp"))
                self.assertEqual(person["mp"], stat_value(person, "max_mp"))
                self.assertNotIn("ailments", person)

