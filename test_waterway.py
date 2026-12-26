"""The Old Waterway under Windehus: its map, its story from the first look to clean water, and its fights."""
import random
import time
import unittest
from unittest.mock import Mock, patch

import Caldrona_Lite as game
from battle import (BattleModel, DREG_GANG, ENEMY_ROSTER, MURKLING, SUMPMAW, SumpmawBattle,
                    WATERWAY_BEASTS, gain_xp, waterway_encounter)
from equipment import item_for
from loot import BAZAAR_MATERIALS, PROFILES
from research import initialize_research
from consumables import RARE_SUPPLIES, SUPPLIES
from save_game import SaveError, capture, validate
from spillway import DRAIN, GALLERY_TOP, ROCK, STAIR_DOWN, STONE, TILE, WATER, WEIR, floor as spillway_floor
from stats import RETRI, TEMUR, member
from test_spillway import reach
import test_battle_ui
import waterway_map as M
import towpath


def beside(tile, ground):
    """The floor next to something the party can't stand on, south side first."""
    x, y = tile
    return next(spot for spot in ((x, y + 1), (x - 1, y), (x + 1, y), (x, y - 1)) if spot in ground)


class WaterwayMapTests(unittest.TestCase):
    def setUp(self):
        self.ground = M.floor()
        self.people = {*M.BARRICADE, M.VETCH, *M.DREGS}
        self.start = (M.STAIR[0], M.STAIR[1] + 1)

    def near(self, tile, seen):
        x, y = tile
        return any(spot in seen for spot in ((x, y + 1), (x - 1, y), (x + 1, y), (x, y - 1)))

    def test_the_gates_shut_off_the_far_half_until_both_wheels_are_reached(self):
        seen = reach(self.start, self.ground - self.people - M.gate_tiles() - M.SUMPMAW_TILES)
        self.assertTrue(self.near(M.WHEELS["west"], seen) and self.near(M.WHEELS["east"], seen))
        self.assertTrue(self.near(M.VETCH, seen))
        self.assertFalse(any(self.near(spot, seen) for spot in (M.WHEELS["main"], M.LADDER, M.SHRINES[1])))
        self.assertTrue(all(y < M.SUMP_LINE for _, y in seen))

    def test_everything_can_be_reached_once_the_gates_are_open(self):
        seen = reach(self.start, self.ground)
        self.assertEqual(seen, self.ground)
        for spot in (*M.CHESTS, *M.WHEELS.values(), *M.SHRINES, *M.NOTES.values(), M.HATCH, M.LADDER):
            self.assertTrue(self.near(spot, seen), spot)

    def test_nobody_walks_round_the_gang_or_sumpmaw(self):
        # Past the gang's line there is only the Cooperage; past the sump's line, only the sump.
        cooperage = {spot for spot in self.ground if M.zone(spot)[0] == "The Cooperage"}
        line = {spot for spot in cooperage if spot[0] >= M.GANG_LINE}
        seen = reach(self.start, self.ground - line - M.gate_tiles() - self.people)
        self.assertFalse(self.near(M.WHEELS["east"], seen))
        before = reach(self.start, {spot for spot in self.ground if spot[1] < M.SUMP_LINE})
        self.assertFalse(self.near(M.WHEELS["main"], before))
        self.assertIn(M.SUMP_RETREAT, before)
        self.assertIn(M.GANG_RETREAT, seen)

    def test_props_stand_on_stone_and_leave_the_landings_clear(self):
        for spot in M.FIXED:
            self.assertNotIn(M.at(*spot), (ROCK, WATER, WEIR), spot)
            self.assertNotIn(spot, self.ground)
        for spot in (self.start, (M.HATCH[0], M.HATCH[1] + 1), (M.LADDER[0], M.LADDER[1] + 1), M.GANG_RETREAT, M.SUMP_RETREAT):
            self.assertIn(spot, self.ground)
        self.assertGreater(M.WIDTH * M.HEIGHT, 5 * len(spillway_floor()))

    def test_every_strip_of_water_moves(self):
        covered = {(x, y) for x0, y0, x1, y1 in M.strips() for x in range(x0, x1) for y in range(y0, y1)}
        wet = {(x, y) for x in range(M.WIDTH) for y in range(M.HEIGHT) if M.at(x, y) in (WATER, WEIR)}
        self.assertTrue(wet <= covered)

    def test_every_chest_holds_something_real(self):
        self.assertEqual(len({key for key, _ in M.CHESTS.values()}), len(M.CHESTS))
        for key, rewards in M.CHESTS.values():
            for item, count in rewards:
                self.assertGreater(count, 0)
                self.assertTrue(item in SUPPLIES or item in RARE_SUPPLIES or item in BAZAAR_MATERIALS or item_for(item), item)

    def test_saved_progress_has_to_make_sense(self):
        progress = M.fresh_progress()
        self.assertTrue(M.valid_progress(progress))
        for change in ({"wheels": ["east"]}, {"boss": True}, {"clear": True}, {"chests": ["nowhere"]}, {"thanked": True},
                       {"wheels": ["west", "west"]}, {"seen": 1}, {"notes": "tally"}, {"extra": True}):
            self.assertFalse(M.valid_progress({**progress, **change}), change)
        done = {**{flag: True for flag in M.FLAGS}, "wheels": ["west", "east", "main"], "chests": ["sump"], "notes": []}
        self.assertTrue(M.valid_progress(done))


class WaterwayStoryTests(unittest.TestCase):
    def setUp(self):
        self.case = test_battle_ui.BattleIntegrationTests()
        self.case.setUp()
        self.addCleanup(self.case.tearDown)
        a = self.a = self.case.app
        a._play_music, a._play_sfx = Mock(), Mock()
        a.grass_intro_seen = a.route_map = a.cordon_open = True
        a._change_area(True)
        a.party.append(member("Temur", TEMUR))
        initialize_research(a.party[-1])
        a.random_encounters = True
        a.encounters.step = Mock(return_value=False)
        self.town, self.deep = a.windehus, a.windehus.deep

    # --- moving about ------------------------------------------------------------------------
    def place(self, tile, direction="down"):
        a = self.a
        a.x, a.y = (tile[0] + .5) * TILE, (tile[1] + .5) * TILE
        a.direction = direction
        a._area_step_latch = False
        a._update_world(force=True)

    def step(self, direction):
        self.a.keys = {direction}
        self.a.next_step_at = 0
        self.case.tick()
        self.a._finish_field_step()
        self.a.keys = set()
        self.case.tick()

    def face(self, tile):
        """Stand next to this tile and look at it."""
        x, y = tile
        ground = {spot for spot in self.deep.floor if not self.deep.blocked(spot)}
        spot = beside(tile, ground)
        self.place(spot, {(0, 1): "up", (-1, 0): "right", (1, 0): "left", (0, -1): "down"}[spot[0] - x, spot[1] - y])
        self.assertEqual(self.a._facing_tile(), tile)

    def read(self):
        """Press through whatever is being said, and return it."""
        said = []
        while self.a.dialogue.active:
            said += [self.a.canvas.itemcget(item, "text") for item in self.a.canvas.find_withtag(self.a.dialogue.TAG)
                     if self.a.canvas.type(item) == "text"]
            self.a._activate()
        return " ".join(said).replace("\n", " ")

    def tick_at(self, seconds):
        with patch.object(game.time, "monotonic", return_value=seconds):
            self.case.tick()

    def play_out(self, seconds=20):
        """Let time pass until the camera is handed back, reading as it goes."""
        said, now = "", time.monotonic()
        for step in range(int(seconds / .1)):
            if self.a.screen != "waterway_scene" and not self.a.dialogue.active:
                return said
            said += self.read() if self.a.dialogue.active else ""
            now += .1
            self.tick_at(now)
        self.fail("the scene never ended")

    def go_down(self, seen=True):
        """Down the stair, past the first look unless it is what is being tested."""
        self.town.descend(DRAIN)
        if seen:
            self.deep.record("seen", "landing")
        self.place((STAIR_DOWN[0], STAIR_DOWN[1] + 1), "up")
        self.step("up")
        self.assertTrue(self.deep.inside)

    def music(self):
        return self.a._play_music.call_args.args[0]

    def win(self):
        model = self.a.battle.model
        self.a._finish_battle("victory")
        self.finish_wipe()
        return model

    def finish_wipe(self):
        with patch.object(self.a.battle_transition, "update", return_value=1):
            self.a._update_battle_transition(time.monotonic())

    # --- the story, in order -------------------------------------------------------------------
    def test_the_gallery_runs_foul_and_says_where_to_look(self):
        a = self.a
        self.town.descend(DRAIN)
        self.assertEqual(self.music(), game.SPILLWAY_MUSIC)
        self.assertEqual(self.town.below.water_layers(2), ("water-2", "murk-2"))
        self.assertEqual(self.town.objective(), "")
        self.assertGreater(a._world_tile()[1], GALLERY_TOP)
        self.step("up")
        self.assertIn("basin", self.read())
        self.assertEqual(self.town.objective(), "Find what is fouling the water")
        self.step("up")
        self.assertFalse(a.dialogue.active)

    def test_the_first_look_down_the_channel_brings_the_dark_music(self):
        a = self.a
        self.go_down(seen=False)
        self.assertEqual(a.screen, "waterway_scene")
        self.assertEqual(self.music(), game.SPILLWAY_MUSIC)
        self.assertFalse(self.deep.progress["landing"])
        home, start = a.world_camera, self.deep.pan[0]
        self.tick_at(start + .8)
        self.assertEqual(self.music(), game.DARK_SPILLWAY_MUSIC)
        heard = self.deep.pan[0]
        for _ in range(3):                                   # nobody walks off in the middle of it
            a.keys = {"down"}
            self.tick_at(heard + 1.8)
        a._back()
        self.assertEqual(a._world_tile(), self.deep.landing)
        self.assertGreater(a.world_camera[1], home[1] + 40)
        said = self.play_out()
        self.assertIn("roar", said)
        self.assertEqual((a.screen, a.world_camera), ("game", home))
        self.assertIsNone(self.deep.camera)
        # Up and down again: the look is not repeated, and the music goes with the water.
        self.place(self.deep.landing, "up")
        self.step("up")
        self.assertTrue(self.town.below.inside)
        self.assertEqual(a._world_tile(), (STAIR_DOWN[0], STAIR_DOWN[1] + 1))
        self.assertEqual(self.music(), game.SPILLWAY_MUSIC)
        self.place((STAIR_DOWN[0], STAIR_DOWN[1] + 1), "up")
        self.step("up")
        self.assertEqual((a.screen, self.deep.inside, self.music()), ("game", True, game.DARK_SPILLWAY_MUSIC))

    def test_pressing_on_hurries_the_first_look(self):
        a = self.a
        self.go_down(seen=False)
        for _ in range(20):
            a._activate()
            self.case.tick()
        self.assertEqual((a.screen, a.dialogue.active, self.deep.camera), ("game", False, None))

    def test_the_whole_way_from_the_landing_to_clean_water(self):
        a, deep = self.a, self.deep
        self.go_down()
        # The gates are shut, and the east wheel has no crank.
        self.face((M.GATES[0][0] + 1, M.GATES[0][1]))
        self.assertFalse(a._can_walk_world((M.GATES[0][0] + 1.5) * TILE, (M.GATES[0][1] + .5) * TILE))
        a._activate()
        self.assertIn("iron", self.read())
        self.face(M.WHEELS["west"])
        a._activate()
        self.read()
        self.assertEqual(deep.objective(), "Turn the other sluice wheel")
        self.face(M.WHEELS["east"])
        a._activate()
        self.assertIn("crank", self.read())
        self.assertEqual(deep.progress["wheels"], ["west"])

        # The Dregs stop anybody who walks in. Backing out of the talk is not an answer.
        self.place((M.GANG_LINE - 1, 28), "right")
        self.step("right")
        self.assertTrue(a.dialogue.active)
        a._back()
        self.assertTrue(a.dialogue.active)
        self.read()
        self.assertEqual((a.screen, deep.pending), ("battle_in", "gang"))
        self.finish_wipe()
        self.assertEqual(tuple(a.battle.model.enemies), DREG_GANG)
        a._finish_battle("fled")
        self.finish_wipe()
        self.assertEqual(a._world_tile(), M.GANG_RETREAT)
        self.assertFalse(deep.progress["gang"] or a.dialogue.active)
        self.place((M.GANG_LINE - 1, 28), "right")
        self.step("right")
        confrontation = self.read()
        self.assertIn("slag", confrontation)
        self.assertIn("lashes a toad", confrontation)
        self.finish_wipe()
        self.win()
        surrender = self.read()
        self.assertIn("Sluice Crank", surrender)
        self.assertIn("Miles upriver", surrender)
        self.assertIn("red stone", surrender)
        self.assertIn("split a silver", surrender)
        self.assertTrue(deep.progress["gang"])
        for spot in (M.VETCH, *M.DREGS, *M.BARRICADE):
            self.assertTrue(a._can_walk_world((spot[0] + .5) * TILE, (spot[1] + .5) * TILE))

        # Both wheels: the gates go up.
        self.face(M.WHEELS["east"])
        a._activate()
        self.assertIn("Both gates", self.read())
        self.assertTrue(deep.open())
        self.assertTrue(a._can_walk_world((M.GATES[0][0] + 1.5) * TILE, (M.GATES[0][1] + .5) * TILE))
        self.assertEqual(deep.objective(), "Follow the channel down")

        # The ladder opens the hatch, and from then on it works from both ends.
        self.face(M.LADDER)
        a._activate()
        self.read()
        self.assertEqual(a._world_tile(), (M.HATCH[0], M.HATCH[1] + 1))
        self.face(M.HATCH)
        a._activate()
        self.assertEqual(a._world_tile(), (M.LADDER[0], M.LADDER[1] + 1))

        # Sumpmaw.
        self.place((M.SUMP_RETREAT[0], M.SUMP_LINE - 1), "down")
        self.step("down")
        self.read()
        self.assertEqual((a.screen, deep.pending), ("battle_in", "boss"))
        self.finish_wipe()
        self.assertIsInstance(a.battle.model, SumpmawBattle)
        self.assertEqual(self.music(), game.SUMPMAW_MUSIC)
        a._finish_battle("fled")
        self.finish_wipe()
        self.assertEqual(a._world_tile(), M.SUMP_RETREAT)
        self.assertEqual(self.music(), game.DARK_SPILLWAY_MUSIC)
        self.place((M.SUMP_RETREAT[0], M.SUMP_LINE - 1), "down")
        self.step("down")
        self.read()
        self.finish_wipe()
        self.win()
        self.read()
        self.assertEqual(deep.objective(), "Turn the main sluice")
        self.assertEqual(a.canvas.itemcget(deep.items["sumpmaw"], "state"), "hidden")

        # The main sluice: clean water on both levels, and the light music again.
        self.assertEqual(deep.water_layers(0), ("murk-0",))
        self.face(M.WHEELS["main"])
        a._activate()
        self.assertIn("spring", self.read())
        self.assertEqual(deep.water_layers(0), ("clear-0",))
        self.assertEqual(self.town.below.water_layers(0), ("water-0",))
        self.assertEqual(self.music(), game.SPILLWAY_MUSIC)
        self.assertTrue(validate(capture(a)))

    def test_temurs_father_hears_about_the_water_once(self):
        a, deep = self.a, self.deep
        a.cave_story["mill_reunion"] = True
        deep.record("seen", "landing", "gang", "boss", "clear")
        for wheel in M.WHEELS:
            deep.record(wheels=wheel)
        self.town.enter()
        self.assertEqual(self.town.objective(), "Tell Temur's father the water is clean")
        gold = a.gold
        self.town.talk_to_miller()
        self.assertIn("well", self.read())
        self.assertGreater(a.gold, gold)
        self.assertEqual(a.supplies.get("Ether"), 2)
        # Then the talk over Temur's rubbing (towpath.py) sends them east, once.
        self.assertEqual(self.town.objective(), towpath.OBJECTIVE)
        gold = a.gold
        self.town.talk_to_miller()
        self.assertIn("watchman", self.read())
        self.assertEqual(a.gold, gold)

    # --- things to find and press ----------------------------------------------------------------
    def test_every_chest_pays_out_once(self):
        a, deep = self.a, self.deep
        self.go_down()
        deep.record("gang")
        for wheel in ("west", "east"):
            deep.record(wheels=wheel)
        deep.sync()
        for tile, (key, rewards) in M.CHESTS.items():
            with self.subTest(chest=key):
                def held():
                    return {item: a.potions if item == "Potion" else sum(bag.get(item, 0) for bag in
                            (a.supplies, a.materials, a.gear_inventory)) for item, _ in rewards}
                before = held()
                self.face(tile)
                a._activate()
                self.read()
                self.assertEqual(held(), {item: before[item] + count for item, count in rewards})
                self.assertEqual(a.canvas.itemcget(deep.items["chest", key], "image"), str(a.chest_images[1]))
                a._activate()
                self.assertIn("empty", self.read())
                self.assertEqual(held(), {item: before[item] + count for item, count in rewards})

    def test_hints_name_what_the_button_does(self):
        self.go_down()
        for tile, label in ((M.SHRINES[0], "SAVE"), (M.WHEELS["west"], "TURN"), (M.WHEELS["east"], "INSPECT"),
                            (M.HATCH, "INSPECT"), (M.NOTES["tally"], "INSPECT")):
            self.face(tile)
            self.case.tick()
            self.assertIn(label, self.a.canvas.itemcget(self.a.interaction_hint, "text"))
        for name in M.NOTES:
            self.face(M.NOTES[name])
            self.a._activate()
            first = self.read()
            self.a._activate()
            self.assertTrue(first and len(self.read()) < len(first))

    def test_fights_come_only_where_it_is_dangerous(self):
        a, deep = self.a, self.deep
        self.go_down()
        tanks = next([(x, y), (x, y + 1)] for x, y in sorted(deep.floor) if M.zone((x, y))[0] == "Settling Tanks"
                     and {(x, y + 1), (x, y + 2)} <= deep.floor)
        a.encounters.step.reset_mock()
        self.step("down")
        a.encounters.step.assert_not_called()                # the landing is safe
        a.encounters.step.return_value = True
        self.assertGreater(deep.odds(tanks[1]), 0)
        self.assertEqual(deep.odds((62, 27)), 0)             # so is the gang's own floor, while they hold it
        self.place(tanks[0])
        self.step("down")
        self.assertEqual(a.screen, "battle_in")
        self.finish_wipe()
        self.assertIs(a.battle.glow_frames, a.battle.named_backgrounds["waterway"])
        self.assertTrue(all(foe in (*WATERWAY_BEASTS, MURKLING, DREG_GANG[2]) for foe in a.battle.model.enemies))
        a._finish_battle("fled")
        self.finish_wipe()
        self.assertEqual(a._world_tile(), tanks[1])
        a.random_encounters = False
        self.step("down")
        self.assertEqual(a.screen, "game")

    def test_a_beaten_party_wakes_at_the_foot_of_the_stair(self):
        a = self.a
        self.go_down()
        self.place((36, 9))
        a._begin_battle(time.monotonic())
        self.finish_wipe()
        a._finish_battle("defeat")
        self.finish_wipe()
        self.assertTrue(a.in_town and self.deep.inside)
        self.assertEqual(a._world_tile(), self.deep.landing)
        self.assertTrue(all(person["hp"] > 0 for person in a.party))

    def test_a_journey_saved_below_is_picked_up_there(self):
        a = self.a
        self.go_down()
        self.deep.record(chests="landing")
        self.face(M.SHRINES[0])
        spot = a._world_tile()
        a._activate()
        self.assertEqual((a.screen, a.save_scene.mode), ("save_slots", "save"))
        a.screen = "game"
        state = validate(capture(a))
        self.assertEqual(state["below"], "waterway")
        a._load_journey(state)
        deep = a.windehus.deep
        self.assertTrue(a.in_town and deep.inside)
        self.assertEqual((a.screen, a._world_tile(), a.dialogue.active), ("game", spot, False))
        self.assertEqual(self.music(), game.DARK_SPILLWAY_MUSIC)
        self.assertEqual(deep.progress["chests"], ["landing"])
        deep.record(chests="sump")
        self.assertEqual(state["cave_story"]["waterway"]["chests"], ["landing"])
        # If the map has changed under the party, the foot of the stair will do.
        a._load_journey(dict(state, x=.5 * TILE, y=.5 * TILE))
        self.assertEqual(a._world_tile(), a.windehus.deep.landing)
        with self.assertRaises(SaveError):
            validate(dict(state, below="nowhere"))
        with self.assertRaises(SaveError):
            validate(dict(state, cave_story=dict(state["cave_story"], waterway={"seen": True})))
        # The same journey, up in the fields, says nothing about the waterway.
        a.windehus.deep.leave()
        a.windehus.leave((32, 3))
        self.assertNotIn("below", capture(a))

    def test_the_screen_can_shake_at_every_wheel(self):
        """A wheel by the edge of the map shakes the camera past it. The game has to carry on."""
        a, deep = self.a, self.deep
        self.go_down()
        deep.record("gang")
        deep.sync()
        for name in ("west", "east", "main"):
            with self.subTest(wheel=name):
                if name == "main":
                    deep.record("boss")
                    deep.sync()
                self.face(M.WHEELS[name])
                a._activate()
                clock, shaken, cameras = a.shalehorn_shake_started, set(), set()
                for frame in range(45):                     # the whole shake and the wheel turning, frame by frame
                    clock += 1 / 60
                    self.tick_at(clock)
                    shaken.add(a.shalehorn_shake)
                    cameras.add(a.world_camera)
                self.assertGreater(len(shaken), 2)
                self.assertEqual(a.shalehorn_shake, (0, 0))
                if name == "west":
                    self.assertLess(min(x for x, _ in cameras), 0)     # it really did look past the edge
                self.assertTrue(a.chunk_items)
                self.assertTrue(all(a.canvas.itemcget(item, "image") for item in a.chunk_items.values()))
                self.read()
                self.assertIn(name, deep.progress["wheels"])
        # Past the edge, a piece of floor is dark rather than missing.
        corner = deep.chunk((-1, -1), 8)
        self.assertEqual((corner.width(), corner.height()), (8 * TILE * deep.scale,) * 2)
        self.assertTrue(corner.transparency_get(0, 0))

    def test_only_water_near_the_screen_is_kept(self):
        a, deep = self.a, self.deep
        self.go_down()
        self.assertTrue(any(pictures for _, _, pictures in deep.water))
        first = [strip for strip in deep.water if strip[2]]
        self.place((M.SUMP_RETREAT[0], 60))
        kept = [box for box, _, pictures in deep.water if pictures]
        self.assertTrue(kept)
        self.assertTrue(all(strip[2] is None for strip in first))
        self.assertLess(len(kept), 30)


class WaterwayBattleTests(unittest.TestCase):
    def party(self):
        return [member("Retri", RETRI), member("Temur", TEMUR)]

    def test_who_comes_out_of_the_dark(self):
        rng = random.Random(4)
        foul = [waterway_encounter(rng, 2, 2, True, False) for _ in range(300)]
        self.assertEqual({len(foes) for foes in foul}, {1, 2, 3})
        self.assertEqual({foe.name for foes in foul for foe in foes},
                         {"Drain Toad", "Bilge Rat", "Murkling", "Dreg Lookout"})
        clean = [waterway_encounter(rng, 2, 2, False, True) for _ in range(300)]
        self.assertEqual({foe.name for foes in clean for foe in foes}, {"Drain Toad", "Bilge Rat"})
        self.assertTrue(all(len(waterway_encounter(rng, 2, 1)) == 1 for _ in range(40)))
        for foe in (*WATERWAY_BEASTS, MURKLING, *DREG_GANG, SUMPMAW):
            self.assertIn(foe, ENEMY_ROSTER)
            self.assertIn(foe.name, PROFILES)

    def test_the_deeper_it_goes_the_stronger_they_are(self):
        self.assertEqual({foe.level for foe in (*WATERWAY_BEASTS, MURKLING, DREG_GANG[2])}, {12})
        self.assertEqual([foe.level for foe in (DREG_GANG[1], DREG_GANG[0], SUMPMAW)], [13, 14, 15])
        # A dozen fights and the gang carry a party from level 12 to about 15 by the time it meets Sumpmaw.
        rng = random.Random(8)
        earned = sum(BattleModel(waterway_encounter(rng, 1, 2)).xp_reward for _ in range(12))
        earned += BattleModel(list(DREG_GANG)).xp_reward
        self.assertIn(gain_xp(12, 0, earned)[0], (15, 16))

    def swollen(self):
        model = SumpmawBattle(party=self.party(), rng=random.Random(1), status_rng=random.Random(1))
        model.beat = 1
        model._reply(0)
        self.assertIs(model.enemy_skill, model.SWELL)
        self.assertIn("Guard", model.enemy_intent(0))
        return model

    def test_guarding_halves_the_belly_flop(self):
        model = self.swollen()
        for person in model.party:
            person.update(defense=0, hp=400, max_hp=400)
        model.guarded = {0}
        before = [person["hp"] for person in model.party]
        model._reply(0)
        self.assertIs(model.enemy_skill, model.BELLY_FLOP)
        lost = [hp - person["hp"] for hp, person in zip(before, model.party)]
        self.assertEqual(lost[0] * 2, lost[1])
        self.assertFalse(model.swollen)

    def test_enough_damage_knocks_the_breath_out_of_it(self):
        model = self.swollen()
        model.health[0] -= model.BREAK_DAMAGE - 1
        self.assertIn("1 more", model.tell())
        self.assertFalse(model.winded)
        model.health[0] -= 1
        self.assertEqual(model.enemy_intent(0), "Winded")
        before = [person["hp"] for person in model.party]
        model._reply(0)
        self.assertEqual(before, [person["hp"] for person in model.party])
        self.assertFalse(model.swollen)

    def test_it_calls_every_few_turns_and_drinks_twice(self):
        model = SumpmawBattle(party=self.party(), rng=random.Random(2), status_rng=random.Random(2))
        used = []
        for turn in range(40):
            if turn == 12:
                model.health[0] = SUMPMAW.hp // 2
            for person in model.party:
                person["hp"] = 400
            model.guarded = {0, 1}                       # everyone braced: every call is broken
            model._reply(0)
            used.append(model.enemy_skill)
        calls = [turn for turn, skill in enumerate(used) if skill is model.RED_CALL]
        self.assertGreaterEqual(len(calls), 6)
        self.assertTrue(all(b - a >= model.CALL_EVERY for a, b in zip(calls, calls[1:])))
        self.assertTrue(all(used[turn + 1] is model.SHAKEN_OFF for turn in calls if turn + 1 < len(used)))
        self.assertNotIn(model.GULP, used)
        self.assertEqual(used.count(model.DRINK), model.DRINKS)
        self.assertEqual(model.health[0], SUMPMAW.hp // 2 + model.DRINKS * (SUMPMAW.hp * 8 // 100))
        self.assertEqual(len(model.enemies), 1)          # it fights alone: no brood

    def called(self, seed=3):
        model = SumpmawBattle(party=self.party(), rng=random.Random(seed), status_rng=random.Random(seed))
        for person in model.party:
            person.update(defense=0, hp=400, max_hp=400)
        model.enemy_turns[0] = 1
        model._reply(0)
        self.assertIs(model.enemy_skill, model.RED_CALL)
        self.assertIsNotNone(model.called)
        name = model.party[model.called]["name"]
        self.assertIn(name, model.message)
        self.assertIn(f"{name}, Guard", model.tell())
        self.assertIn("Gulp", model.enemy_intent(0))
        return model

    def test_guarding_breaks_the_red_call(self):
        model = self.called()
        who = model.called
        model.guarded = {who}
        before = [person["hp"] for person in model.party]
        model._reply(0)
        self.assertIs(model.enemy_skill, model.SHAKEN_OFF)
        self.assertEqual(before, [person["hp"] for person in model.party])
        self.assertIsNone(model.called)
        self.assertIsNone(model.tell())

    def test_not_guarding_gets_gulped_and_it_drinks_back_half(self):
        model = self.called()
        who = model.called
        model.health[0] = 1000
        model._reply(0)
        self.assertIs(model.enemy_skill, model.GULP)
        lost = 400 - model.party[who]["hp"]
        self.assertEqual(lost, model.GULP_DAMAGE)
        self.assertEqual(model.health[0], 1000 + lost // 2)
        self.assertIsNone(model.called)

    def test_the_gulp_waits_until_the_called_one_has_had_a_turn(self):
        model = SumpmawBattle(party=self.party(), rng=random.Random(5), status_rng=random.Random(5))
        model.begin_ctb()
        model.enemy_turns[0] = 1
        model._reply(0)
        who = model.called
        self.assertIsNotNone(who)
        model._reply(0)                                  # it acts again before they could answer
        self.assertIs(model.enemy_skill, model.TONGUE_LASH)
        self.assertEqual(model.called, who)
        model.ctb.current = ("party", who)
        model._prepare_ctb_actor()
        self.assertEqual(model.next_enemy_skill(0), model.GULP)

    def test_the_call_lets_go_of_anyone_who_falls(self):
        model = self.called()
        model.party[model.called]["hp"] = 0
        model._check_outcome()
        self.assertIsNone(model.called)
        self.assertIsNot(model.next_enemy_skill(0), model.GULP)

    def test_beating_sumpmaw_ends_it(self):
        model = SumpmawBattle(party=self.party())
        model.health = [0]
        model._check_outcome()
        self.assertEqual(model.outcome, "victory")

if __name__ == "__main__":
    unittest.main()
