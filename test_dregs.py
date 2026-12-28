"""The Waterway crew share the party's scale and play by the normal turn rules."""
from pathlib import Path
from tempfile import TemporaryDirectory
import random
import unittest

from battle import BattleModel, DRAIN_TOAD, DREG_GANG, DREG_LOOKOUT, SUMPLING, waterway_encounter
import dreg_lash
from enemy_motion import DREG_CONTACT, enemy_pose_frame, idle_duration
import prepare_dregs
import test_battle_ui


class DregTests(unittest.TestCase):
    def test_source_rebuilds_the_live_files(self):
        with TemporaryDirectory() as tmp:
            prepare_dregs.build(Path(tmp))
            files = list(Path(tmp).glob("*.png"))
            self.assertEqual(len(files), 2 * (len(prepare_dregs.ROLES) - 1))     # Ragwort's have his bird in them
            for file in files:
                live = Path(__file__).parent / "assets/battle" / file.name
                self.assertEqual(file.read_bytes(), live.read_bytes())

    def test_the_whole_crew_has_one_build(self):
        """Party height, boots on row 27 in every pose, and the same two pixels to look out of. In town and on the tops."""
        for role, who in prepare_dregs.ROLES.items():
            with self.subTest(role=role):
                rows = {y for _, y in prepare_dregs.pose(role, 0)}
                self.assertEqual((min(rows), max(rows)), (2, 27))
                for n in range(len(prepare_dregs.POSES)):
                    self.assertEqual(max(y for _, y in prepare_dregs.pose(role, n)), 27)
                front, side, _ = (part.splitlines() for part in prepare_dregs.HEADS[who].strip().split("\n=\n"))
                eyes = lambda face: {(x, y) for y, row in enumerate(face) for x, ink in enumerate(row) if ink == "u"}
                self.assertEqual(eyes(front), {(6, 9), (9, 9), (6, 10), (9, 10)})
                self.assertEqual(eyes(side), {(5, 9), (5, 10)})

    def test_a_man_lying_down_is_about_as_long_as_he_is_tall(self):
        for who in ("drover", "dreg0", "dreg1"):
            for body, at in ((prepare_dregs.ASLEEP, (10, 4)), (prepare_dregs.DRAGGED, (10, 4)), (prepare_dregs.BLANKET, (11, 4))):
                across = {x for x, _ in prepare_dregs.lying(who, body, at)}
                self.assertLessEqual(max(across) - min(across) + 1, 30)

    def test_patrols_keep_group_size_and_stop_after_the_barricade(self):
        rng = random.Random(30)
        patrols = [waterway_encounter(rng, 2, 2) for _ in range(150)]
        groups = [p for p in patrols if DREG_LOOKOUT in p and len(p) > 1]
        self.assertTrue(groups)
        self.assertTrue(all(DRAIN_TOAD in p and len(set(p)) == len(p) for p in groups))
        self.assertTrue(all(DREG_LOOKOUT not in waterway_encounter(rng, 2, 2, gang_gone=True)
                            for _ in range(100)))
        self.assertTrue(all(foe.loot.rank == "Elite" for foe in DREG_GANG))

    def test_one_lash_one_hit_no_extra_turn(self):
        def strike(silenced):
            m = BattleModel([DRAIN_TOAD, DREG_LOOKOUT], hp=250, rng=random.Random(7))
            if silenced:
                m.apply_status(("enemy", 1), "silence")
            m.pending_reply = True
            m.reply(1)
            self.assertEqual(m.enemy_turns, [0, 1])
            self.assertEqual(m.hits, {0: m.damage})
            return m
        driven, normal = strike(False), strike(True)
        self.assertEqual(driven.driven_toad, 0)
        self.assertIsNone(normal.driven_toad)
        self.assertEqual(driven.damage, normal.damage + 4)
        self.assertEqual(driven.enemy_intent(1), "Fistful of Grit")

    def test_lash_requires_a_live_mobile_toad(self):
        m = BattleModel([DREG_LOOKOUT, DRAIN_TOAD])
        self.assertEqual(m.enemy_intent(0), "Drive Toad")
        m.apply_status(("enemy", 1), "frozen")
        self.assertIsNone(m.lash_target(0))
        m.statuses.remove(("enemy", 1), "frozen")
        self.assertEqual(m.lash_target(0), 1)
        m.health[1] = 0
        self.assertIsNone(m.lash_target(0))
        self.assertIsNone(BattleModel([DREG_LOOKOUT, SUMPLING]).lash_target(0))
        self.assertIsNone(BattleModel(DREG_GANG).lash_target(2))


class DregSceneTests(unittest.TestCase):
    def setUp(self):
        self.case = test_battle_ui.BattleIntegrationTests()
        self.case.setUp()
        self.addCleanup(self.case.tearDown)
        self.scene = self.case.app.battle

    def test_preview_runs_the_strike_and_resets_the_toad_on_replay(self):
        app = self.case.app
        app._open_sprite_lab()
        app._change_lab_tab(-1)
        lab, c = app.enemy_move_lab, app.canvas
        for foe in DREG_GANG:
            lab.index = lab.MOVES.index(foe)
            app._draw_enemy_move_lab()
            start = c.coords(lab.sprite_item)
            lab.step(round((idle_duration(foe) + .22) * lab.FPS))
            self.assertEqual(c.itemcget(lab.sprite_item, "image"), str(lab.frames[5]))
            self.assertGreater(c.coords(lab.sprite_item)[0], start[0])
            if foe is DREG_LOOKOUT:
                self.assertTrue(c.find_withtag(dreg_lash.TAG))
                lab.step(5)
                self.assertGreater(c.coords(lab.toad_item)[0], 550)
            lab.replay(0)
            self.assertFalse(c.find_withtag(dreg_lash.TAG))
            self.assertEqual(c.coords(lab.sprite_item), start)

    def test_unpaired_basic_hits_wait_for_contact(self):
        scene, c = self.scene, self.case.app.canvas
        for foe in DREG_GANG:
            m = BattleModel(foe, hp=250, rng=random.Random(4))
            m.party[0]["agility"] = 99
            scene.start(m, 0, backdrop="waterway")
            m.ctb.current = ("enemy", 0)
            scene._begin_ctb_actor(1)
            hit = dreg_lash.CRACK if foe is DREG_LOOKOUT else DREG_CONTACT
            scene.update(1 + hit - .01)
            self.assertFalse(c.find_withtag("damage_number"))
            scene.update(1 + hit + .01)
            self.assertTrue(c.find_withtag("damage_number"))
            scene.close()

    def test_live_player_dimensions_ground_line_and_motion(self):
        def height(image):
            rows = [y for y in range(image.height())
                    if any(not image.transparency_get(x,y) for x in range(image.width()))]
            return rows[0], rows[-1]
        scene = self.scene
        self.assertEqual(height(scene.hero), height(scene.temur))
        for foe in DREG_GANG:
            frames = scene.enemy_frames[foe.sprite]
            self.assertEqual(len(frames), 8)
            self.assertEqual(height(frames[0]), height(scene.hero))
            self.assertEqual(len({frame.tk.call(frame, "data", "-format", "png") for frame in frames}), 8)
            for image in frames:
                self.assertEqual((image.width(), image.height()), (scene.hero.width(), scene.hero.height()))
                self.assertEqual(height(image)[1], height(scene.hero)[1])
            self.assertEqual(enemy_pose_frame(foe, 1, action_elapsed=.18), 5)
            self.assertEqual(enemy_pose_frame(foe, 1, action_elapsed=.64), 0)

    def test_lash_and_damage_are_staged_on_the_same_turn(self):
        scene, c = self.scene, self.case.app.canvas
        m = BattleModel([DRAIN_TOAD, DREG_LOOKOUT], hp=250, rng=random.Random(4))
        m.party[0]["agility"] = 99
        scene.start(m, 0, backdrop="waterway")
        m.ctb.current = ("enemy", 1)
        scene._begin_ctb_actor(1)
        scene.update(1.22)
        self.assertTrue(c.find_withtag(dreg_lash.TAG))
        self.assertFalse(c.find_withtag("damage_number"))
        scene.update(1.40)
        self.assertFalse(c.find_withtag(dreg_lash.TAG))
        self.assertTrue(c.find_withtag("damage_number"))
        self.assertGreater(scene.enemy_positions[0][0], scene.enemy_stances[0][0])
        scene.update(1.62)
        self.assertEqual(scene.enemy_positions[0], scene.enemy_stances[0])
        scene.close()
        self.assertFalse(c.find_withtag(dreg_lash.TAG))

