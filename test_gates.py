"""The old channel's two gates, the miller's key, and the Story page it is kept on.

The way in is through the town, with a key only Temur's father has. Opening one gate does nothing for
the other: the culvert stays shut from both sides until somebody unlocks it from within. Journeys from
before the gates are neither locked out of where they've been nor locked in."""
from pathlib import Path
import time
import unittest
from unittest.mock import patch

import pygame

import gates as G
import river_key
import spillway as S
import story_items
import townsfolk
import windehus_town as W
from game_menu import ITEM_TAB_STORY, ITEM_TAB_Y
from save_game import STORY_FLAGS, SaveError, capture, validate
from test_story_scenes import CLEAN, StoryCase

ASSETS = Path(__file__).resolve().parent / "assets"
BELOW_ARCH, INSIDE_CULVERT = (S.TOWN_ARCH[0], S.TOWN_ARCH[1] + 1), (S.CULVERT[0], S.CULVERT[1] - 1)


def setUpModule():
    """These are about a party that hasn't the River Key, whether or not it is being lent for testing."""
    lent = patch.object(river_key, "LENT", False)
    lent.start()
    unittest.addModuleCleanup(lent.stop)


class GateCase(StoryCase):
    @property
    def gates(self):
        return self.a.windehus.gates

    def hint(self):
        self.a._update_interaction_hint()
        c, item = self.a.canvas, self.a.interaction_hint
        return c.itemcget(item, "text").split(" ")[0] if c.itemcget(item, "state") != "hidden" else None

    def at_arch(self):
        self.a.windehus.enter()
        self.place(BELOW_ARCH, "up")

    def at_culvert(self):
        self.a.windehus.enter()
        self.a.windehus.descend(S.DRAIN)
        self.place(INSIDE_CULVERT, "down")

    def at_cliff(self):
        self.a.windehus.enter()
        self.a.windehus.leave(S.CLIFF_DOORSTEP, "up")
        self.place(S.CLIFF_DOORSTEP, "up")

    def miller(self):
        self.room("mill", (W.MILLER[0] - 1, W.MILLER[1]), "right")
        self.a._activate()
        return self.words()


class KeyTests(GateCase):
    def test_temurs_father_gives_it_the_first_time_and_only_then(self):
        self.assertNotIn(G.KEY_NAME, story_items.carried(self.a))
        said = self.miller()
        self.assertIn("It's the only one there is", said)
        self.assertIn("Received the Gate Key", said)
        self.assertIn(G.KEY_NAME, story_items.carried(self.a))
        self.assertFalse(self.a.canvas.find_withtag("key_handed"))
        self.assertEqual(self.a.windehus.objective(), "Unlock the drain arch, below the well")
        self.assertNotIn("Received", self.miller())

    def test_retri_gets_it_too_if_he_calls_alone_and_isnt_given_two(self):
        temur = self.a.party.pop()
        self.a.temur_story = "waiting"
        said = self.miller()
        self.assertIn("You're the first to ask me that out loud", said)
        self.assertIn("Received the Gate Key", said)
        self.assertNotIn("Received", self.miller())
        self.a.party.append(temur)
        self.a.temur_story = "joined"
        said = self.miller()
        self.assertIn("You've had the key off me", said)
        self.assertNotIn("Received", said)

    def test_orrin_sends_them_to_the_miller_for_it(self):
        self.assertIn("the miller has the only key", " ".join(townsfolk.the_list({}, False)))
        self.assertNotIn("miller", " ".join(townsfolk.the_list({G.KEY: True}, False)))


class DrainArchTests(GateCase):
    def test_shut_without_the_key(self):
        self.at_arch()
        self.assertEqual(self.hint(), "INSPECT")
        self.step("up", 2)
        self.assertEqual(self.a._world_tile(), BELOW_ARCH)
        self.a._activate()
        self.assertIn("Somebody in town must have the key", self.words())
        self.assertEqual(self.a.screen, "game")

    def test_the_key_opens_it_and_it_stays_open(self):
        self.story[G.KEY] = True
        self.at_arch()
        self.assertEqual(self.hint(), "UNLOCK")
        shut = self.a.canvas.itemcget(self.a.windehus.arch_item, "image")
        self.a._activate()
        self.assertEqual(self.a.screen, "level_scene")
        seen = {shut}
        for seconds in (.1, .4, 1.3, 1.6, 2.0, 2.4):
            self.gates.opening[1] = time.monotonic() - seconds
            self.a._scene_host().update_scene(time.monotonic())
            seen.add(self.a.canvas.itemcget(self.a.windehus.arch_item, "image"))
        self.assertGreater(len(seen), 3)                                  # it goes up in steps
        self.assertFalse(self.gates.is_open(G.TOWN))                      # and isn't open till it's up
        self.scene()
        self.assertTrue(self.gates.is_open(G.TOWN))
        self.assertFalse(self.gates.is_open(G.FALLS))
        self.assertFalse(self.a.canvas.find_withtag(G.TAG))
        self.assertIn("The one by the falls will still be shut", self.words())
        self.assertEqual(self.a.canvas.itemcget(self.a.windehus.arch_item, "image"), str(self.a.windehus.below.scaled("arch-town")))
        self.step("up")
        self.assertTrue(self.a.windehus.below.inside)
        self.a.windehus.surface(S.DRAIN)
        self.assertIsNone(self.hint())


class CulvertTests(GateCase):
    def setUp(self):
        super().setUp()
        self.story[G.KEY] = self.story[G.TOWN] = True

    def test_shut_from_the_fields_even_with_the_key(self):
        self.at_cliff()
        self.assertEqual(self.hint(), "INSPECT")
        self.step("up", 2)
        self.assertEqual((self.a.in_town, self.a._world_tile()), (False, S.CLIFF_DOORSTEP))
        self.a._activate()
        self.assertIn("It'll have to be opened from inside", self.words())
        self.assertIsNone(self.gates.opening)

    def test_shut_from_within_until_it_is_unlocked_there_then_open_both_ways(self):
        a, below = self.a, self.a.windehus.below
        self.at_culvert()
        self.assertEqual(self.hint(), "UNLOCK")
        self.assertIsNotNone(below.culvert_item)
        self.step("down", 2)
        self.assertEqual(a._world_tile(), INSIDE_CULVERT)
        a._activate()
        self.scene()
        self.assertIn("the day comes in under it", self.words())
        self.assertIsNone(below.culvert_item)
        self.assertTrue(self.gates.is_open(G.FALLS))
        self.step("down")
        self.assertFalse(a.in_town)
        self.assertEqual(a.canvas.itemcget(below.cliff_item, "image"), str(below.scaled("arch-cliff")))
        self.step("up", 2)
        self.assertTrue(below.inside)

    def test_the_cliff_shows_the_gate_down_until_then(self):
        below = self.a.windehus.below
        self.at_cliff()
        self.assertEqual(self.a.canvas.itemcget(below.cliff_item, "image"), str(below.scaled("gate-cliff")))


class SavedGateTests(GateCase):
    def test_gates_and_key_are_kept(self):
        self.assertLessEqual({G.KEY, G.TOWN, G.FALLS}, set(STORY_FLAGS))
        self.story[G.KEY] = self.story[G.TOWN] = True
        self.a._change_area(True)
        state = self.reload()
        self.assertEqual([self.gates.is_open(gate) for gate in (G.TOWN, G.FALLS)], [True, False])
        with self.assertRaises(SaveError):
            validate(dict(state, cave_story=dict(state["cave_story"], gate_key="yes")))

    def test_older_journeys_are_brought_level(self):
        for story, key, open_ in (({}, False, False), ({"mill_reunion": True}, True, False),
                                  ({"waterway": {"seen": True}}, True, True), ({"mill_reunion": True, "waterway": {"seen": True}}, True, True),
                                  ({"mill_reunion": True, "waterway": {"seen": False}}, True, False),
                                  ({G.KEY: True, G.TOWN: True, "waterway": {"seen": True}}, True, None)):
            G.catch_up(story)
            self.assertEqual(bool(story.get(G.KEY)), key, story)
            if open_ is None:                                             # a journey from since: the culvert is its own affair
                self.assertFalse(story.get(G.FALLS))
            else:
                self.assertEqual((bool(story.get(G.TOWN)), bool(story.get(G.FALLS))), (open_, open_), story)

    def test_a_party_saved_in_the_waterway_before_the_gates_can_walk_out(self):
        self.water(seen=True, landing=True)
        self.a.windehus._go_under(self.a.windehus.deep.enter)
        self.assertFalse({G.KEY, G.TOWN, G.FALLS} & set(self.story))
        self.reload()
        self.assertTrue(self.a.windehus.deep.inside)
        self.assertTrue(self.gates.is_open(G.TOWN) and self.gates.is_open(G.FALLS))


class StoryPageTests(GateCase):
    def names(self):
        return list(story_items.carried(self.a))

    def test_it_holds_what_the_journey_has_put_in_their_hands(self):
        self.a.route_map = False
        self.assertEqual(self.names(), ["Mill Bearings", "Rubbing of the Seal"])
        self.a.route_map = True
        self.story.update(mill_reunion=True, gate_key=True, ridge_letter=True, rando_page=True)
        self.water(**CLEAN)
        self.assertEqual(self.names(), ["Route Map", "Rubbing of the Seal", "Gate Key", "Red Glass Chip", "Branto's Letter", "Foreman's Last Page"])
        self.story["thorns_answered"] = True                              # and left it in the thorn
        self.assertNotIn("Red Glass Chip", self.names())
        self.story["red_chip_kept"] = True
        self.assertIn("Ena's voice", story_items.carried(self.a)["Red Glass Chip"])

    def test_what_the_key_says_follows_the_gates(self):
        self.story[G.KEY] = True
        about = lambda: story_items.carried(self.a)[G.KEY_NAME]
        self.assertIn("each from its own side", about())
        self.story[G.TOWN] = True
        self.assertIn("lock on the inside", about())
        self.story[G.FALLS] = True
        self.assertIn("Both its gates stand open", about())

    def test_the_menu_page(self):
        self.story.update(mill_reunion=True, gate_key=True, ridge_letter=True, rando_page=True)
        menu, c = self.a.game_menu, self.a.canvas
        self.a._toggle_game_menu()
        menu.activate()
        for tab in ("loot", "story", "story"):                            # right, right, and no further
            menu._step_item_tab(1)
            self.assertEqual(menu.item_tab, tab)
        menu._set_item_tab("supplies")
        menu.click(ITEM_TAB_STORY[0] + 8, ITEM_TAB_Y)
        self.assertEqual(menu.item_tab, "story")
        potions = self.a.potions
        for index, (name, about) in enumerate(menu._item_entries()):
            menu.item_index = index
            menu.draw()
            texts = {c.itemcget(i, "text"): c.bbox(i) for i in c.find_withtag(menu.TAG) if c.type(i) == "text"}
            self.assertIn(about, texts)
            self.assertLess(texts[about][2], 905, name)                   # inside the panel, and clear of the hint
            self.assertLess(texts[about][3], 380, name)
            self.assertIsNotNone(menu._supply_photo(name), name)
        menu.activate()
        self.assertIn("used where they're needed", menu.feedback)
        self.assertEqual((self.a.potions, menu.item_targeting), (potions, False))


class GateArtTests(unittest.TestCase):
    def test_every_step_of_both_gates_is_drawn(self):
        pygame.init()
        load = lambda name: pygame.image.load(str(ASSETS / "spillway" / f"{name}.png"))
        steps = {pygame.image.tobytes(load(f"gate-town-{n}"), "RGBA") for n in range(G.FRAMES)}
        self.assertEqual(len(steps), G.FRAMES)
        self.assertEqual({load(f"gate-town-{n}").get_size() for n in range(G.FRAMES)}, {load("arch-town").get_size()})
        self.assertEqual(load("gate-cliff").get_size(), load("arch-cliff").get_size())
        ground, shut = load("ground"), load("gate-light-0")
        x, y = S.LIGHT_AT
        self.assertTrue(ground.get_rect().contains(shut.get_rect(topleft=(x, y))))
        bright = lambda s, at: sum(s.get_at(at)[:3])
        door = (S.CULVERT[0] * 16 + 8, S.CULVERT[1] * 16 + 13)
        self.assertGreater(bright(ground, door), 1.6 * bright(shut, (door[0] - x, door[1] - y)))   # dark till it opens
        for name in ("gate-key", "gate-raise"):
            self.assertTrue((ASSETS / "audio" / f"{name}.wav").is_file())


if __name__ == "__main__":
    unittest.main()
