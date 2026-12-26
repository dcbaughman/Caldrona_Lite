"""The Hushwood (hushwood.py) and Seren, who joins there.

The map is one piece the party can walk from the towpath to the thorns, every thing in it stands
beside the path, the thorns close the way on, and the painted picture keeps the floor lit. In the
game: the towpath's end leads in and back out, the quiet comes down once at the threshold, Retri and
Temur stop once in the glade, Seren is met once at the ward-post, can be turned down and asked
again, and joins at the party's level on the Seer's path; she walks and fights as a third member,
her art lines up with Retri's sheet for sheet, and a journey saved in the wood picks up there."""
from pathlib import Path
import random
import unittest
from unittest.mock import Mock

import pygame

import Caldrona_Lite as game
import hushwood as M
import test_battle_ui
import towpath
from battle import BattleModel, ENEMIES
from classes import current_job
from equipment import CATALOG
from research import initialize_research, kit_for
from save_game import SaveError, capture, validate
from stats import SEREN, TEMUR, member
from test_river import reach

TILE = 16
ROOT = Path(__file__).resolve().parent / "assets"
ART = ROOT / "hushwood"
KNOWN = set("T,<gz~kYhlOKxd")


def beside(tile, ground):
    x, y = tile
    return [spot for spot in ((x, y + 1), (x - 1, y), (x + 1, y), (x, y - 1)) if spot in ground]


class HushwoodMapTests(unittest.TestCase):
    def test_the_map_is_drawn_in_known_marks(self):
        self.assertTrue(all(len(row) == M.WIDTH for row in M.MAP))
        self.assertLessEqual({m for row in M.MAP for m in row}, KNOWN)

    def test_the_way_is_one_piece_from_the_towpath_to_the_thorns(self):
        ground = M.floor()
        self.assertIn(M.ARRIVAL, ground)
        self.assertEqual(reach(M.ARRIVAL, ground), ground)
        for spot in (*M.STONES, M.SHRINE, *M.LOG, M.POST, *M.SKIFF):
            self.assertTrue(beside(spot, ground), spot)
        self.assertIn(M.SEREN_AT, ground)                               # free to walk once she's gone
        self.assertTrue(any(beside(spot, ground) for spot in M.THORNS))
        self.assertTrue(M.GLADE and M.CLEARING)
        self.assertTrue(all(t in ground for t in M.GLADE | M.CLEARING if M.at(*t) in M.WALKED))

    def test_the_only_way_off_is_back_west_and_the_thorns_close_the_way_on(self):
        ground = M.floor()
        self.assertFalse({t for t in ground if t[0] in (0, M.WIDTH - 1) or t[1] in (0, M.HEIGHT - 1)})
        self.assertEqual(M.WAY_BACK, (0, M.ARRIVAL[1]))
        past = {(x, y) for y in range(M.HEIGHT) for x in range(M.WIDTH) if M.at(x, y) == "d"}
        self.assertTrue(past)
        self.assertFalse(past & ground)
        self.assertGreater(min(x for x, _ in past), max(x for x, _ in M.THORNS))

    def test_the_scenes_come_in_order_along_the_path(self):
        self.assertLess(M.ARRIVAL[0], M.REST_AT)
        self.assertLess(M.REST_AT, M.MEET_AT)
        self.assertLess(M.MEET_AT, M.SEREN_AT[0])
        self.assertLess(M.SEREN_AT[0], min(x for x, _ in M.THORNS))
        self.assertTrue(all(x < M.MEET_AT for x, _ in M.GLADE))

    def test_saved_progress_has_to_make_sense(self):
        fresh = M.fresh_progress()
        self.assertTrue(M.valid_progress(fresh))
        self.assertTrue(M.valid_progress(dict(fresh, entered=True, rested=True, met=True, seren="joined")))
        for broken in (dict(fresh, met=True), dict(fresh, seren="joined"), dict(fresh, entered="yes"),
                       dict(fresh, entered=True, rested=True, met=True, seren="maybe"), {"entered": True}, "wood"):
            self.assertFalse(M.valid_progress(broken), broken)


class HushwoodLookTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        cls.ground = pygame.image.load(str(ART / "ground.png"))

    def test_the_pictures_are_there_and_the_size_of_the_map(self):
        self.assertEqual(self.ground.get_size(), (M.WIDTH * TILE, M.HEIGHT * TILE))
        for f in range(M.FRAMES):
            self.assertEqual(pygame.image.load(str(ART / f"water-{f}.png")).get_size(), self.ground.get_size())
        for name in ("boundary", "ward-post", "log", "skiff", *(f"thorns-{n}" for n in range(5))):
            self.assertTrue((ART / f"{name}.png").exists(), name)

    def test_the_path_is_lit_enough_to_walk_and_the_river_moves(self):
        for x, y in sorted(M.floor())[::11]:
            r, g, b = self.ground.get_at((x * TILE + 8, y * TILE + 8))[:3]
            self.assertGreater(r + g + b, 45, (x, y))
        a, b = (pygame.image.load(str(ART / f"water-{f}.png")) for f in (0, 1))
        self.assertNotEqual(pygame.image.tobytes(a, "RGBA"), pygame.image.tobytes(b, "RGBA"))

    def test_serens_sheets_line_up_with_retris(self):
        pairs = (("field-cast/seren.png", "field-cast/retri-seer.png"),
                 ("battle/party-profiles/seren-seer.png", "battle/party-profiles/retri-seer.png"),
                 ("battle/sword-layers/seren-seer.png", "battle/sword-layers/retri-seer.png"),
                 ("battle/equipment-layers/seren-seer.png", "battle/equipment-layers/retri-seer.png"),
                 ("battle/player-motion/seren-seer.png", "battle/player-motion/retri-seer.png"))
        for hers, his in pairs:
            self.assertEqual(pygame.image.load(str(ROOT / hers)).get_size(), pygame.image.load(str(ROOT / his)).get_size(), hers)
        self.assertEqual(pygame.image.load(str(ROOT / "battle/party-profiles/seren-poses.png")).get_size(), (32, 20 * 32))
        portrait = pygame.image.load(str(ROOT / "portraits/cast/seren.png"))
        self.assertEqual(portrait.get_size(), (128, 128))
        self.assertTrue(all(portrait.get_at((x, y))[:3] == (0, 126, 128) for x in (0, 127) for y in range(6)))
        for side in (64, 22):
            self.assertEqual(pygame.image.load(str(ROOT / f"portraits/cast/seren-{side}.png")).get_size(), (side, side))


class HushwoodFieldTests(unittest.TestCase):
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
        a.temur_story = "joined"
        for person in a.party:
            person["level"] = 12
        a.encounters.step = Mock(return_value=False)
        a.cave_story.update(call_stone_lead=True, east_trail_open=True, towpath_cut_marker=True,
                            towpath_dregs_fled=True)

    @property
    def wood(self):
        return self.a.windehus.hushwood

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

    def read(self):
        said = []
        for _ in range(200):
            if not self.a.dialogue.active:
                if self.case.staged():
                    continue
                break
            said += [self.a.canvas.itemcget(item, "text") for item in self.a.canvas.find_withtag(self.a.dialogue.TAG)
                     if self.a.canvas.type(item) == "text"]
            self.a._activate()
        return " ".join(said).replace("\n", " ")

    def hurry(self):
        while self.a.screen == "level_scene":
            self.a._activate()
            self.case.tick()

    def go_in(self):
        """Along the towpath to its east end, and on past the boundary stones."""
        a = self.a
        a.windehus.go_east()
        self.place(towpath.FROM_HUSHWOOD, "right")
        self.step("right")
        self.step("right")
        self.assertTrue(self.wood.inside)

    def meet(self):
        self.go_in()
        self.read()
        self.wood.progress["rested"] = True
        self.place((M.MEET_AT - 1, 8), "right")
        self.step("right")
        said = self.read()
        self.assertEqual(self.a.screen, "level_choice")
        return said

    def test_in_past_the_boundary_stones_and_back_out(self):
        a = self.a
        self.go_in()
        self.assertEqual((a._world_tile(), a.direction), (M.ARRIVAL, "right"))
        said = self.read()
        self.assertIn("No birds", said)
        self.assertEqual(a.windehus.location(), "The Hushwood")
        self.assertEqual(a.windehus.objective(), "Follow the river through the Hushwood")
        self.assertEqual(a._play_music.call_args.args[0], game.CAVERN_MUSIC)
        self.place((M.WAY_BACK[0] + 1, M.WAY_BACK[1]), "left")
        self.step("left")
        self.assertTrue(a.windehus.east.inside and not self.wood.inside)
        self.assertEqual((a._world_tile(), a.direction), (towpath.FROM_HUSHWOOD, "left"))
        self.place(towpath.FROM_HUSHWOOD, "right")
        self.step("right")
        self.step("right")
        self.assertTrue(self.wood.inside)
        self.assertFalse(a.dialogue.active)                              # the quiet comes down once

    def test_nothing_attacks_in_the_hushwood(self):
        a = self.a
        a.random_encounters = True
        a.encounters.step = Mock(return_value=True)
        self.go_in()
        self.read()
        for _ in range(6):
            self.step("right")
        self.assertEqual(a.screen, "game")
        self.assertGreater(a._world_tile()[0], M.ARRIVAL[0])

    def test_retri_and_temur_stop_once_in_the_glade(self):
        a = self.a
        self.go_in()
        self.read()
        self.place((M.REST_AT - 1, 9), "right")
        self.step("right")
        said = self.read()
        self.assertIn("miller's boy", said)
        self.assertIn("Ena", said)
        self.assertTrue(self.wood.progress["rested"])
        self.step("left")
        self.step("right")
        self.assertFalse(a.dialogue.active)

    def test_seren_at_the_ward_post_turned_down_then_asked_along(self):
        a = self.a
        said = self.meet()
        self.assertIn("Enchanter of the High Order", said)
        self.assertIn("Granina's red", said)
        self.assertEqual(a.windehus.objective(), "Talk to Seren by the broken ward-post")
        a._back()                                                         # not yet
        self.assertIn("I'll be here", self.read())
        self.assertEqual(self.wood.progress["seren"], "waiting")
        self.assertEqual([p["name"] for p in a.party], ["Retri", "Temur"])
        self.place((M.SEREN_AT[0] - 1, M.SEREN_AT[1]), "right")
        self.step("right")
        self.assertEqual(a._world_tile(), (M.SEREN_AT[0] - 1, M.SEREN_AT[1]))   # she stands in the way
        a._update_interaction_hint()
        self.assertEqual(self.wood.hint(a._facing_tile()), "TALK")
        a._activate()
        self.assertIn("Made up your mind", self.read())
        self.assertEqual(a.screen, "level_choice")
        a._activate()                                                     # come with us
        self.assertIn("Seren joined the party", self.read())
        self.assertEqual(self.wood.progress["seren"], "joined")
        self.assertEqual(a.windehus.objective(), M.OBJECTIVE)
        self.assertIsNone(self.wood.hint(M.SEREN_AT))
        self.step("right")
        self.assertEqual(a._world_tile(), M.SEREN_AT)                      # and her place is free

    def test_seren_joins_at_the_partys_level_on_the_seers_path(self):
        a = self.a
        self.meet()
        a._activate()
        self.read()
        seren = a.party[-1]
        self.assertEqual(seren["name"], "Seren")
        self.assertEqual(seren["level"], 12)
        self.assertEqual(current_job(seren), "Seer")
        self.assertEqual(seren.get("attuned_stone"), "first_stone")
        self.assertTrue(seren["active"])
        self.assertEqual(seren["equipment"], {"weapon": "starglass_rod", "armor": "order_mantle"})
        self.assertIn("order_mantle", CATALOG)
        self.assertEqual(seren["researched"][:5], [lesson.id for lesson in kit_for("Seer")[:5]])
        self.assertGreater(seren["magic"], max(p["magic"] for p in a.party[:2]))
        self.assertEqual(seren["hp"], seren["max_hp"] + CATALOG["order_mantle"].bonuses.get("max_hp", 0))

    def test_seren_walks_with_the_party_and_fights_as_a_third(self):
        a = self.a
        self.meet()
        a._activate()
        self.read()
        self.place((76, 8), "right")
        for _ in range(3):
            self.step("right")
        self.assertIn("seren", a.field_followers)
        scene = a.battle
        scene.start(BattleModel(ENEMIES[0], party=a.party, rng=random.Random(1)), 0)
        self.assertEqual(len(scene.party_sprites), 3)
        self.assertTrue(all(image is not None for image in scene.party_sprites))
        self.assertEqual(len({tuple(p) for p in scene.party_positions}), 3)
        self.assertIs(scene.party_sprites[2], scene.class_sprites[("Seren", "Seer")])
        scene.close()

    def three_already(self):
        """Rando is along, so three can fight before Seren is ever asked."""
        self.a.windehus.brothers.recruit("Rando")
        self.a._update_world(force=True)

    def walking(self):
        """Who can be seen walking behind Retri, from the pictures on the screen."""
        a = self.a
        return {name for name, (item, _, _) in a.field_followers.items()
                if a.canvas.itemcget(item, "state") == "normal"}

    def test_seren_comes_along_when_three_can_already_fight(self):
        a = self.a
        self.three_already()
        self.meet()
        a._activate()                                                     # come with us
        said = self.read()
        self.assertIn("Seren joined the party", said)
        self.assertNotIn("full", said)
        self.assertEqual([p["name"] for p in a.party], ["Retri", "Temur", "Rando", "Seren"])
        self.assertEqual([p.get("active", True) for p in a.party], [True, True, True, False])
        self.assertFalse(a.stage.extras)                                  # nobody walked off
        self.place((76, 8), "right")
        for _ in range(4):
            self.step("right")
        self.assertEqual(self.walking(), {"temur", "rando", "seren"})
        spots = [(a.x, a.y), *(follower[2][:2] for follower in a.field_followers.values())]
        self.assertEqual(len(set(spots)), 4)                              # one behind the other
        menu = a.game_menu
        a._toggle_game_menu()
        menu.selection = [name for name, _ in menu.OPTIONS].index("Formation")
        menu.activate()
        for item in a.canvas.find_withtag("game_menu"):
            if a.canvas.type(item) == "text":
                self.assertLess(a.canvas.bbox(item)[2], a.canvas._value(925), a.canvas.itemcget(item, "text"))
        self.assertEqual(menu.party_names(), ["Retri", "Temur", "Rando", "Seren"])
        fighters = [p["name"] for p in a.party if p.get("active", True)]
        self.assertEqual(fighters, ["Retri", "Temur", "Rando"])           # three still fight

    def test_a_journey_saved_after_she_ran_off_has_her_back_in_line(self):
        a = self.a
        self.three_already()
        self.meet()
        a._activate()
        self.read()
        self.place((M.SHRINE[0], M.SHRINE[1] + 1), "up")
        state = validate(capture(a))
        self.assertEqual((state["party"][3]["name"], state["party"][3]["active"]), ("Seren", False))
        a._load_journey(state)
        for _ in range(4):
            self.step("right")
        self.assertIn("seren", self.walking())
        self.place((M.HEARD_FROM - 1, 8), "right")                        # and the story goes on with her there
        self.step("right")
        self.assertTrue(a.dialogue.active)
        self.assertIn("Is the lamp lit?", self.read())
        self.assertEqual(a.screen, "level_choice")
        a._activate()
        self.read()
        self.assertTrue(a.cave_story["thorns_answered"])
        self.assertIn("seren", self.walking())
        self.assertFalse(a.stage.extras)

    def test_the_thorns_close_the_way_on(self):
        a = self.a
        self.meet()
        a._activate()
        self.read()
        left = min(x for x, _ in M.THORNS)
        self.place((left - 1, 8), "right")
        self.step("right")
        self.assertEqual(a._world_tile(), (left - 1, 8))
        a._update_interaction_hint()
        self.assertEqual(self.wood.hint(a._facing_tile()), "INSPECT")
        a._activate()
        said = self.read()
        self.assertIn("Black thorn", said)
        self.assertIn("stirring the wood", said)

    def test_a_journey_saved_in_the_glade_is_picked_up_there_with_seren(self):
        a = self.a
        self.meet()
        a._activate()
        self.read()
        self.place((M.SHRINE[0], M.SHRINE[1] + 1), "up")
        spot = a._world_tile()
        self.assertEqual(self.wood.hint(M.SHRINE), "SAVE")
        a._activate()
        self.assertEqual((a.screen, a.save_scene.mode), ("save_slots", "save"))
        a.screen = "game"
        state = validate(capture(a))
        self.assertEqual(state["below"], "hushwood")
        self.assertEqual([p["name"] for p in state["party"]], ["Retri", "Temur", "Seren"])
        a._load_journey(state)
        self.assertTrue(a.in_town and a.windehus.hushwood.inside)
        self.assertEqual((a.screen, a._world_tile(), a.dialogue.active), ("game", spot, False))
        self.assertEqual([p["name"] for p in a.party], ["Retri", "Temur", "Seren"])
        self.assertIsNone(a.windehus.hushwood.seren_item)                 # she walks with them, not by the post
        a._load_journey(dict(state, x=.5 * TILE, y=.5 * TILE))           # a map that has since changed
        self.assertEqual(a._world_tile(), M.RESUME)
        broken = dict(state["cave_story"]["hushwood"], seren="maybe")
        with self.assertRaises(SaveError):
            validate(dict(state, cave_story=dict(state["cave_story"], hushwood=broken)))
        with self.assertRaises(SaveError):
            validate(dict(state, party=state["party"] + [dict(state["party"][2], name="Vetch")]))


if __name__ == "__main__":
    unittest.main()
