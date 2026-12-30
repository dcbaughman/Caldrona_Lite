"""The Roost and what comes of it: the robbed pen, the license, the birds for sale, the lamps, and riding between them."""
import json
import time
import unittest
from unittest.mock import Mock, patch

import Caldrona_Lite
import riding
import roost
import roost_board
from research import initialize_research
from save_game import capture, SaveError, validate
from stats import SEREN, TEMUR, member
import story_items
import test_battle_ui
import windehus
import windehus_rooms
import windehus_town as W
import woods
import drovers_map
import towpath
import townsfolk


class RoostCase(unittest.TestCase):
    def setUp(self):
        self.case = test_battle_ui.BattleIntegrationTests()
        self.case.setUp()
        self.addCleanup(self.case.tearDown)
        a = self.a = self.case.app
        a._play_music, a._play_sfx = Mock(), Mock()
        a.grass_intro_seen = a.route_map = a.cordon_open = True
        a.encounters.step = Mock(return_value=False)
        seren = member("Seren", SEREN)
        initialize_research(seren)
        a.party.append(seren)
        a.cave_story.update(rider_seen=True, rider_home=True, emeric_met=True)
        self.town = a.windehus
        self.well(True)
        a._change_area(True)

    def crew(self):
        """Three of them, in the order they joined."""
        a = self.a
        temur = member("Temur", TEMUR)
        initialize_research(temur)
        a.party.insert(1, temur)
        a._update_world(force=True)

    def well(self, thanked):
        """Whether the well runs clear, and they have been thanked for it."""
        story = self.a.cave_story
        story["waterway"] = {**self.town.deep.progress, "thanked": thanked}

    def licensed(self, *birds, posts=("windehus",)):
        self.a.cave_story["roost"] = {**roost.fresh(), "stage": "licensed", "posts": list(posts), "birds": {coat: roost.COATS[coat].names[0] for coat in birds},
                                      "riders": dict(zip(("Retri", "Temur", "Seren"), birds))}

    def settle(self, limit=20):
        a, until = self.a, time.monotonic() + limit
        while time.monotonic() < until:
            if a.dialogue.active:
                a._activate()
            elif a.screen == "level_scene":
                a._scene_host().hurry_scene()
            else:
                return
            self.case.tick()
        self.fail(f"still {a.screen}")

    def stand(self, x, y, way="up"):
        a = self.a
        a.x, a.y, a.direction = (x + .5) * 16, (y + .5) * 16, way
        a.held_direction = a.field_step = None
        a._update_world(force=True)

    def street(self):
        self.town._clear() if self.a.in_town else None
        self.town.enter()
        self.settle()


class PenAndLicenseTests(RoostCase):
    def speak_to_nessa(self):
        x, y = self.town.walks["shepherd"].tile
        self.stand(x - 1, y, "right")
        self.assertEqual(self.town.hint((x, y)), "TALK")
        self.assertTrue(self.town.interact())

    def test_nothing_is_said_of_it_till_the_well_is_clear(self):
        self.well(False)
        self.assertFalse(self.a.roost.due())
        self.street()
        self.assertFalse(self.a.roost.on_street((20, 31)))
        self.assertNotIn("roost", self.a.cave_story)
        self.assertFalse(self.a.drovers_gate.open)
        self.assertEqual(self.a.roost.errand(), "")

    def test_the_pen_is_robbed_and_nessa_gives_them_the_lantern(self):
        a = self.a
        self.street()
        names = lambda: [name for _, _, steps in self.town._things() for name, *_ in steps]
        self.assertIn("fence-gate-broken", names())
        self.assertEqual(sum(name.startswith("sheepbird-") for name in names()), 1)
        for tile in roost.ROAD_BY_THE_PEN:
            self.assertFalse(a.roost.on_street(tile))
        self.assertNotIn("roost", a.cave_story)
        self.assertNotIn(roost.LANTERN, story_items.carried(a))
        self.assertFalse(a.drovers_gate.open)
        self.assertEqual(a.roost.errand(), "")
        self.speak_to_nessa()
        self.settle()
        self.assertEqual(roost.state(a)["stage"], "robbed")
        self.assertEqual(roost.state(a)["posts"], ["windehus"])
        self.assertIn(roost.LANTERN, story_items.carried(a))
        self.assertFalse(a.roost.on_street((20, 31)))                    # she says it once
        self.assertTrue(a.drovers_gate.open)
        self.assertIn("Drovers' Road", a.roost.errand())

    def test_the_last_page_brings_the_license_and_a_whistle(self):
        a = self.a
        a.cave_story["roost"] = {**roost.fresh(), "stage": "freed", "posts": ["windehus", *roost.TOWERS]}
        self.street()
        self.assertGreater(sum(steps[0][0].startswith("sheepbird-") for _, _, steps in self.town._things()), len(windehus.PEN_BIRDS))
        self.assertTrue(a.roost.on_street((20, 31)))
        self.settle()
        self.assertEqual(roost.state(a)["stage"], "licensed")
        self.assertEqual(self.town.room.name, "roost")
        self.assertTrue(a.roost.desk.active)
        self.assertLessEqual({roost.LICENSE, roost.WHISTLE}, set(story_items.carried(a)))
        self.assertEqual(a.roost.errand(), "")

    def street_scene(self, stage, watch):
        """Walk up to the pen at this stage of things, and call watch() on every tick until it is over."""
        a = self.a
        self.crew()
        a.cave_story["roost"] = {**roost.fresh(), "stage": stage, "posts": ["windehus", *roost.TOWERS] if stage else []}
        self.street()
        if stage:
            self.assertTrue(a.roost.on_street((20, 36)))
        else:
            self.speak_to_nessa()
        clock = [time.monotonic()]
        with patch("time.monotonic", lambda: clock[0]):
            for n in range(6000):
                clock[0] += 1 / 30
                if a.dialogue.active and n % 4 == 0:
                    a._activate()
                self.case.tick()
                watch()
                if a.screen != "level_scene" and not a.dialogue.active:
                    return
        self.fail("it never finished")

    def nessas(self):
        """How many of her can be seen."""
        a = self.a
        return sum(person.key == "shepherd" for person, _ in self.town.folk.values()) + (roost.NESSA in a.stage.extras)

    def test_she_walks_them_to_the_yard_and_in_at_the_doors(self):
        a, been, open_gate, both = self.a, [], [], set()

        def watch():
            both.add(self.nessas())
            if roost.NESSA in a.stage.extras:
                been.append((self.town.room and self.town.room.name, a.stage.extras[roost.NESSA].tile, a._world_tile()))
            if self.town.room is None and self.town.yard_gate[1] == W.YARD_GATE_FRAMES - 1:
                open_gate.append(a._world_tile())

        self.street_scene("freed", watch)
        self.assertLessEqual(both, {0, 1})                               # none for the moment she is through the door
        street = [her for room, her, _ in been if room is None]
        self.assertLess(street.index(roost.AT_THE_GATE), street.index(roost.DOORWAY))
        self.assertIn((None, roost.AT_THE_GATE, roost.BY_THE_GATE[0]), been)      # and they were there with her
        self.assertIn(roost.BY_THE_GATE[0], open_gate)                            # with the gate open to look in at
        for (room, her, they), (after, next_her, next_they) in zip(been, been[1:]):
            if room == after:                                                    # nobody jumps
                self.assertLessEqual(max(abs(her[0] - next_her[0]) + abs(her[1] - next_her[1]), abs(they[0] - next_they[0]) + abs(they[1] - next_they[1])), 2)
        self.assertEqual({room for room, *_ in been}, {None, "roost"})
        self.assertEqual((self.town.room.name, a._world_tile()), ("roost", windehus_rooms.ROOMS["roost"].npc_spots["customer"]))
        self.assertEqual((self.nessas(), a.roost.leading, a.roost.opening), (1, False, False))
        self.assertEqual(roost.state(a)["stage"], "licensed")

    def test_she_walks_them_to_the_post_to_light_it_and_goes_back_to_her_pen(self):
        a, lit_from, both = self.a, [], set()

        def watch():
            both.add(self.nessas())
            if a.roost.lit("windehus") and not lit_from:
                lit_from.append((a.stage.extras[roost.NESSA].tile, a._world_tile()))

        self.street_scene("", watch)
        self.assertEqual(both, {1})
        her, they = lit_from[0]
        self.assertEqual(her, roost.POSTS["windehus"].arrive)
        self.assertEqual(abs(her[0] - they[0]) + abs(her[1] - they[1]), 1)
        self.assertEqual((a.roost.leading, a.stage.extras, a.stage.camera), (False, {}, None))
        self.assertIn(roost.HER_PLACE, self.town.folk)
        self.assertIn("shepherd", self.town.walks)

    def test_there_is_only_one_nessa(self):
        """She waits by the pen till she asks them in, whichever way they came home."""
        a = self.a
        a.cave_story["roost"] = {**roost.fresh(), "stage": "freed", "posts": ["windehus", *roost.TOWERS]}
        people = townsfolk.arrived(a.roost.assets, townsfolk.STREET)
        nessas = lambda where, there: [p.key for p in a.roost.folk(there, where)].count("shepherd")
        self.assertEqual((nessas("street", people), nessas("roost", [])), (1, 0))
        self.licensed()
        self.assertEqual((nessas("street", people), nessas("roost", [])), (0, 1))

    def test_the_birds_are_home_before_anybody_has_read_the_last_page(self):
        a = self.a
        a.cave_story["roost"] = {**roost.fresh(), "stage": "robbed", "posts": ["windehus", *roost.TOWERS]}
        a.cave_story["drovers"] = {**drovers_map.fresh_progress(), "entered": True, "drover": True}
        self.street()
        names = [name for _, _, steps in self.town._things() for name, *_ in steps]
        self.assertIn("fence-gate", names)
        self.assertGreater(sum(name.startswith("sheepbird-") for name in names), len(windehus.PEN_BIRDS))
        self.assertIn("Last Roost", a.roost.errand())
        said = []
        with patch.object(a.roost, "say", side_effect=lambda *lines, then=None: said.extend(line for _, line in lines)):
            self.assertTrue(a.roost.talk(townsfolk.BY_KEY["shepherd"], lambda: None))
        self.assertIn("look inside the last tower", " ".join(said))

    def test_the_door_is_wide_enough_for_a_bird_and_leads_to_the_counter(self):
        doors = [door for door, room in self.town.entrances.items() if room == "roost"]
        self.assertEqual(len(doors), 2)
        self.assertEqual(abs(doors[0][0] - doors[1][0]), 1)
        room = windehus_rooms.ROOMS["roost"]
        self.assertEqual(room.door_wide, 2)
        self.assertIn(room.npc_spots["customer"], windehus_rooms.floor(room, self.town.room_sizes))


class CounterTests(RoostCase):
    def buy(self, coat):
        desk = self.a.roost.desk
        desk.open()
        desk.select(desk.rows().index(coat))
        desk.choose()

    def test_a_bird_is_bought_and_named(self):
        a, desk = self.a, self.a.roost.desk
        self.licensed()
        a.gold = 1200
        self.town.enter_room("roost", next(door for door, room in self.town.entrances.items() if room == "roost"))
        self.settle()
        self.buy("cream")
        desk.select(1)
        desk.choose()
        self.assertEqual((desk.page, desk.rows()[desk.choice]), ("riders", "Retri"))        # and who is she for?
        desk.choose()
        self.assertEqual((desk.page, a.dialogue.active), (None, True))
        self.settle()
        self.assertEqual(a.gold, 0)
        self.assertEqual(roost.state(a)["birds"], {"cream": "Clover"})
        self.assertEqual(roost.state(a)["riders"], {"Retri": "cream"})
        self.assertEqual(roost.state(a)["told"], [roost.LOAN])
        self.assertEqual({roost.coat_of(a, name) for name in ("Temur", "Seren")}, {roost.LENT})
        self.assertTrue(roost.valid_progress(roost.state(a)))
        self.assertTrue(a.riding.owned())

    def test_she_wont_sell_what_they_cant_pay_for_or_what_isnt_there(self):
        a = self.a
        self.licensed()
        a.gold = 1199
        self.town.enter_room("roost", next(door for door, room in self.town.entrances.items() if room == "roost"))
        self.settle()
        self.buy("cream")
        self.buy("dusk")
        self.assertEqual((a.gold, roost.state(a)["birds"]), (1199, {}))

    def test_each_of_theirs_goes_to_somebody(self):
        """The next one goes to the next who hasn't one, and giving somebody a bird that was somebody else's is a swap."""
        a, desk = self.a, self.a.roost.desk
        self.crew()
        self.licensed("cream", posts=roost.POSTS)
        a.gold = 3500
        self.town.enter_room("roost", next(door for door, room in self.town.entrances.items() if room == "roost"))
        self.settle()
        for coat, to in (("slate", "Temur"), ("dusk", "Seren")):
            self.buy(coat)
            desk.choose()
            self.assertEqual((desk.page, desk.rows()[desk.choice]), ("riders", to))
            self.assertNotIn(None, desk.rows())
            desk.decline()                                               # as she suggested
            self.assertEqual((desk.page, roost.rider_of(a, coat)), ("birds", to))

        def give(coat, who):
            self.buy(coat)
            desk.select(desk.rows().index("riders"))
            desk.choose()
            desk.select(desk.rows().index(who))
            desk.choose()
            self.assertTrue(roost.valid_progress(roost.state(a)))
            return roost.state(a)["riders"]

        self.assertEqual(give("dusk", "Retri"), {"Retri": "dusk", "Temur": "slate", "Seren": "cream"})
        self.assertEqual(give("dusk", "Retri"), {"Retri": "dusk", "Temur": "slate", "Seren": "cream"})
        self.assertEqual(give("dusk", "nobody"), {"Temur": "slate", "Seren": "cream"})
        self.assertEqual(roost.coat_of(a, "Retri"), roost.LENT)
        self.assertEqual(give("dusk", "Temur"), {"Temur": "dusk", "Seren": "cream"})

    def test_the_colors_come_as_the_lamps_are_lit(self):
        self.licensed()
        order = list(roost.POSTS)
        seen = {}
        for lit in range(len(order) + 1):
            roost.state(self.a)["posts"] = order[:lit]
            for coat in self.a.roost.for_sale():
                seen.setdefault(coat, lit)
        self.assertEqual(seen, {"cream": 0, "slate": 5, "moss": 6, "dusk": len(order)})
        self.assertNotIn("claret", roost.COATS)                          # nobody rides red but him
        self.assertTrue(all(coat.price >= 1200 for coat in roost.COATS.values()))


class PostTests(RoostCase):
    def test_every_post_stands_where_it_can_be_reached_and_arrived_at(self):
        a = self.a
        self.licensed("cream", posts=roost.POSTS)
        for key, post in roost.POSTS.items():
            a.roost.go_to(key)
            self.settle()
            self.assertEqual(a._world_tile(), post.arrive, key)
            self.assertEqual(a.roost.here(), post.place, key)
            self.assertEqual(a.roost.post_at(post.tile), key)
            self.assertTrue(a.stage._walkable(post.arrive), key)
            self.assertFalse(a.stage._walkable(post.tile), key)

    def test_nobody_is_ever_set_down_somewhere_they_cannot_walk_away_from(self):
        """Set down by each post, as the game does it, and then as far as their feet will take them: out of the place."""
        a = self.a
        self.crew()
        self.licensed("cream", posts=roost.POSTS)
        a.cave_story["drovers"] = {**drovers_map.fresh_progress(), "entered": True}
        out = {"town": windehus.ARRIVAL, "drovers": drovers_map.ARRIVAL, "towpath": towpath.ARRIVAL, "fields": (7, 17)}
        for key, post in roost.POSTS.items():
            with self.subTest(post=key):
                a.roost.go_to(key)
                self.settle()
                self.assertEqual(a._world_tile(), post.arrive)
                seen, todo = {post.arrive}, [post.arrive]
                for x, y in todo:
                    for tile in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                        if tile not in seen and a._can_walk_world((tile[0] + .5) * 16, (tile[1] + .5) * 16):
                            seen.add(tile)
                            todo.append(tile)
                self.assertGreater(len(seen), 100)
                if post.place != "drovers":                      # up there it depends on what they have opened: test_drovers.py
                    self.assertIn(out[post.place], seen)

    def test_a_dark_post_takes_a_light_from_the_lantern_and_only_then(self):
        a = self.a
        x, y = roost.POSTS["chapel"].tile
        self.stand(x, y + 1)
        a._activate()
        self.settle()
        self.assertNotIn("chapel", roost.state(a)["posts"])
        a.cave_story["roost"] = {**roost.fresh(), "stage": "robbed", "posts": ["windehus"]}
        a._activate()
        self.settle()
        self.assertIn("chapel", roost.state(a)["posts"])

    def test_the_board_only_offers_lamps_that_are_lit(self):
        a, board = self.a, self.a.roost.board
        self.licensed("cream", posts=("windehus", "first", "sunrest"))
        self.street()
        x, y = roost.POSTS["windehus"].tile
        self.stand(x, y + 1)
        a._activate()
        self.assertTrue(board.active)
        self.assertEqual(set(board.rows()), {"first", "sunrest"})
        board.choice = board.rows().index("sunrest")
        a._activate()
        until = time.monotonic() + 8
        while a.screen != "game" and time.monotonic() < until:
            self.case.tick()
        self.assertEqual(a._world_tile(), roost.POSTS["sunrest"].arrive)
        self.assertFalse(board.active)

    def test_the_line_joins_every_post(self):
        self.assertEqual(set(roost_board.ORDER), set(roost.POSTS))
        for one in roost.POSTS:
            for other in roost.POSTS:
                path = roost_board.way(one, other)
                self.assertEqual((path[0], path[-1]), (one, other))

    def test_what_is_saved_is_checked(self):
        a = self.a
        self.licensed("cream", "slate", posts=("windehus", "first"))
        a.cave_story.pop("waterway")
        state = json.loads(json.dumps(validate(capture(a))))
        for bad in ({"stage": "gone"}, {"birds": {"claret": "Red"}}, {"riders": {"Retri": "dusk"}}, {"posts": ["moon"]}, {"posts": ["first", "first"]},
                    {"birds": {"cream": ""}}, {"birds": {"cream": "  "}}, {"mounted": 1}, {"stage": "robbed"},
                    {"posts": [[]]}, {"riders": []}, {"riders": {"Retri": []}}, {"riders": {"Retri": "cream", "Temur": "cream"}},
                    {"birds": {}, "riders": {}, "mounted": True}):
            story = dict(state["cave_story"], roost={**state["cave_story"]["roost"], **bad})
            with self.assertRaises(SaveError, msg=bad):
                validate(dict(state, cave_story=story))


    def test_a_save_from_when_only_the_leader_rode(self):
        a = self.a
        self.licensed("cream", "slate")
        story = a.cave_story["roost"]
        del story["riders"]
        story.update({"with": "slate", "mounted": True})
        a.cave_story.pop("waterway")
        state = validate(json.loads(json.dumps(validate(capture(a)))))
        a.cave_story["roost"] = state["cave_story"]["roost"]
        self.assertEqual(roost.state(a)["riders"], {"Retri": "slate"})
        self.assertNotIn("with", a.cave_story["roost"])
        self.assertTrue(roost.valid_progress(a.cave_story["roost"]) and a.riding.riding())
        story = dict(state["cave_story"], roost={**state["cave_story"]["roost"], "with": "dusk"})
        story["roost"].pop("riders", None)
        with self.assertRaises(SaveError):
            validate(dict(state, cave_story=story))


class RidingTests(RoostCase):
    def ride(self):
        a = self.a
        self.assertTrue(a.riding.toggle())
        until = time.monotonic() + 8
        while a.screen != "game" and time.monotonic() < until:
            self.case.tick()
        self.case.tick()

    def test_the_whistle_brings_her_and_puts_her_away(self):
        a = self.a
        self.crew()
        self.assertFalse(a.riding.toggle())                              # no license, no bird
        self.licensed()
        self.assertFalse(a.riding.toggle())                              # a license, and still no bird
        self.licensed("cream")
        self.stand(20, 17)
        self.ride()
        self.assertTrue(a.riding.up)
        self.assertEqual(self.gaps(), [2, 2])                            # everybody rides, with room between them
        self.assertTrue(all(a.canvas.itemcget(item, "state") != "hidden" for item in a.follower_items))
        self.assertEqual({a.root.tk.call("image", "width", a.canvas.itemcget(item, "image")) for item in a.follower_items}, {96})
        self.ride()                                                      # and down again
        self.assertEqual(self.gaps(), [1, 1])
        self.assertFalse(a.riding.up)
        self.assertIsNotNone(a.riding.standing)
        self.assertTrue(any(a.canvas.itemcget(item, "state") != "hidden" for item in a.follower_items))

    def gaps(self):
        """How many tiles from each of them to the next."""
        places = [(x // 16, y // 16) for x, y, _ in self.a.party_trail.positions]
        return [abs(ax - bx) + abs(ay - by) for (ax, ay), (bx, by) in zip(places, places[1:])]

    def go(self, way, tiles):
        """Ride this many tiles, with the clock on the game's side."""
        a, seen = self.a, []
        for _ in range(tiles):
            here = a._world_tile()
            until = time.monotonic() + 3
            while a._world_tile() == here and time.monotonic() < until:
                a.keys = {way}
                self.case.tick()
            a.keys = set()
            seen.append([spot[:2] for spot in a.party_trail.positions])
        while a.field_step is not None:
            self.case.tick()
        return seen

    def test_the_line_follows_and_turns_round(self):
        a = self.a
        self.crew()
        self.licensed("cream", "slate")
        self.stand(20, 17, "right")
        self.ride()
        for way, tiles in (("right", 4), ("left", 6), ("right", 1)):
            before = [spot[:2] for spot in a.party_trail.positions]
            for spots in self.go(way, tiles):
                self.assertEqual(len(set(spots)), 3)                     # never two of them on a tile
                self.assertLessEqual(max(abs(x - u) + abs(y - v) for (x, y), (u, v) in zip(spots, before)), 32)
                before = spots
        self.go("left", 6)
        self.assertEqual(self.gaps(), [2, 2])
        self.assertTrue(all(a.canvas.itemcget(item, "state") != "hidden" for item in a.follower_items))

    def test_everybody_rides_their_own(self):
        a = self.a
        self.crew()
        self.licensed("cream", "slate")
        self.assertEqual([a.riding.coat(person) for person in a.party], ["cream", "slate", "cream"])
        a._set_field_leader("Temur")
        self.assertEqual([a.riding.coat(person) for person in a._field_party()], ["slate", "cream", "cream"])

    def test_they_talk_from_the_saddle_and_get_down_for_a_scene(self):
        a = self.a
        self.crew()
        self.licensed("cream")
        self.stand(20, 17, "right")
        self.ride()
        a.roost.say(("Temur", "Which way?"), ("Retri", "West."))
        for _ in range(3):
            self.case.tick()
        self.assertTrue(a.riding.up)
        self.assertEqual({a.root.tk.call("image", "width", a.canvas.itemcget(item, "image")) for item in a.follower_items}, {96})
        self.settle()
        a.stage.walk({"Retri": ((23, 17), "right")}, lambda: a.roost.say(("Retri", "Here.")))
        self.assertFalse(a.riding.up)
        while a.screen == "level_scene":
            a.stage.hurry_scene()
            self.case.tick()
        self.case.tick()
        self.assertTrue(a.dialogue.active)
        self.assertFalse(a.riding.up)                                    # and stay down for the rest of it
        self.settle()
        self.case.tick()
        self.assertTrue(a.riding.up)
        self.assertEqual(self.gaps(), [2, 2])

    def test_there_is_a_place_for_everybody_at_every_post(self):
        a = self.a
        self.crew()
        self.licensed("cream", posts=roost.POSTS)
        roost.state(a)["mounted"] = True
        self.case.tick()
        for key, post in roost.POSTS.items():
            if post.place == "town":
                continue
            a.roost.go_to(key)
            self.settle()
            self.case.tick()
            self.assertTrue(a.riding.up, key)
            places = [(int(x // 16), int(y // 16)) for x, y, _ in a.party_trail.positions]
            self.assertEqual(len(set(places)), 3, key)
            self.assertFalse(set(places) & {post.tile, (post.tile[0] + 1, post.tile[1])}, key)

    def test_the_whistle_works_from_the_story_page(self):
        a = self.a
        self.licensed("cream")
        self.stand(20, 17)
        a.game_menu.open()
        self.assertFalse(a._use_story_item(roost.LICENSE))
        self.assertTrue(a._use_story_item(roost.WHISTLE))
        self.assertFalse(a.game_menu.active)
        self.assertTrue(roost.state(a)["mounted"])

    def test_she_goes_faster_and_half_as_much_notices_them(self):
        a = self.a
        self.licensed("cream")
        self.assertTrue(all(a.riding.counts() for _ in range(10)))
        on_foot = a.riding.seconds(True)
        self.stand(20, 17)
        self.ride()
        self.assertEqual(sum(a.riding.counts() for _ in range(100)), 50)
        a.riding.seconds(False)
        paces = [a.riding.seconds(True) for _ in range(6)]
        self.assertLess(max(paces), on_foot)
        self.assertLess(paces[-1], on_foot * .6)
        self.assertEqual(sorted(paces, reverse=True), paces)

    def test_half_as_many_fights_over_the_same_ground(self):
        """Through the game's own steps, not only the counter."""
        a = self.a
        self.licensed("cream")
        met = {}
        for mounted in (False, True):
            self.stand(20, 17, "right")
            roost.state(a)["mounted"] = mounted
            self.case.tick()
            self.assertEqual(a.riding.up, mounted)
            a.random_encounters = True
            a.encounters.step = Mock(return_value=False)
            for _ in range(40):
                a._roll_field_encounter((20, 17))
            met[mounted] = a.encounters.step.call_count
        self.assertEqual(met[False], 40)
        self.assertEqual(met[True], 20)

    def test_nobody_gallops_through_a_door(self):
        a = self.a
        self.licensed("cream")
        self.stand(20, 17)
        self.ride()
        self.street()
        self.case.tick()
        self.assertFalse(a.riding.up)
        self.assertFalse(roost.state(a)["mounted"])
        for level in (self.town.tomb, self.town.city, self.town.hushwood):
            self.town._go_under(level.enter, town=False)
            self.settle()
            self.case.tick()
            self.assertFalse(roost.rideable(a), level)
            self.assertFalse(a.riding.up, level)
            level.leave()
        for level in (self.town.east, self.town.drovers):
            self.town._go_under(level.enter, town=False)
            self.assertTrue(roost.rideable(a), level)
            level.leave()

    def test_they_come_back_out_on_foot(self):
        """Out of anywhere a bird won't go, till somebody whistles. From one riding country to the next they stay up."""
        a = self.a
        self.licensed("cream")
        for go_in in (self.street, lambda: self.town._go_under(self.town.tomb.enter, town=False)):
            self.stand(20, 17)
            self.ride()
            go_in()
            self.settle()
            self.case.tick()
            self.town.leave((20, 17))
            self.settle()
            for _ in range(3):
                self.case.tick()
            self.assertTrue(roost.rideable(a))
            self.assertFalse(a.riding.up)
            self.assertFalse(roost.state(a)["mounted"])
        self.ride()
        self.assertTrue(a.riding.up)
        for go_on in (self.town.go_east, self.town.go_west):
            go_on()
            self.settle()
            self.case.tick()
            self.assertTrue(a.riding.up)
            self.town.leave((20, 17))
            self.settle()
            self.case.tick()
            self.assertTrue(a.riding.up)

    def test_the_first_bird_comes_to_the_whistle_like_any_other(self):
        a = self.a
        self.licensed()
        self.street()
        a.roost.own("cream", "Biscuit")
        self.town.leave((20, 17))
        self.settle()
        self.case.tick()
        self.assertFalse(a.riding.up)
        self.ride()
        self.assertTrue(a.riding.up)

    def test_every_coat_has_all_its_pictures(self):
        a = self.a
        for coat in roost.COATS:
            for way in ("down", "left", "right", "up"):
                for name in (*(f"{way}-{n}" for n in range(3)), *(f"run-{way}-{n}" for n in range(4))):
                    picture = a.riding.bird(coat, name)
                    self.assertEqual((picture.width(), picture.height()), (32, 32), (coat, name))


class YardTests(RoostCase):
    """The yard by The Roost, and the posts that used to stand across a wall and a fence."""
    INSIDE = {(x, y) for x in range(10, 14) for y in range(28, 33)}

    def test_there_is_no_way_out_of_it_but_the_gate(self):
        self.street()
        floor = windehus.floor(self.town.sizes)
        gate = {(11, 33), (12, 33)}
        self.assertLessEqual(gate, floor)
        reached, line = set(), [(12, 30)]
        while line:
            x, y = tile = line.pop()
            if tile in reached or tile not in floor - gate:
                continue
            reached.add(tile)
            line += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
        self.assertLessEqual(reached, self.INSIDE)
        # Behind the front wall, which is taller than they are, there is nowhere to stand and not be seen.
        wall = self.town.sizes["yard-wall-l"]
        self.assertEqual(self.INSIDE - reached, {(10, 32), (13, 32)})
        self.assertEqual(wall, (32, 128))

    def test_the_gate_opens_for_them_and_shuts_behind_them(self):
        a, town = self.a, self.town
        self.crew()
        self.licensed("cream")
        self.street()
        self.stand(20, 34)
        a.party_trail.place(*a.party_trail.drawn_out(1, a._follower_floor))
        def wait():
            until = time.monotonic() + 3
            while time.monotonic() < until and town.yard_gate[1] not in (0, 3):
                self.case.tick()
            for _ in range(3):
                self.case.tick()
        wait()
        item = town.yard_gate[0]
        shows = lambda frame: self.assertEqual(a.canvas.itemcget(item, "image"), str(town.sprite(f"yard-gate-{frame}")))
        shows(0)
        self.stand(11, 34)
        for frame in (1, 2, 3):
            moved = town.yard_gate[2]
            town.animate(moved + 1)
            shows(frame)
        town.animate(moved + 9)
        shows(3)
        self.stand(11, 28)
        a.party_trail.positions = [(11.5 * 16, 28.5 * 16, "up"), (11.5 * 16, 29.5 * 16, "up"), (11.5 * 16, 31.5 * 16, "up")]
        town.animate(town.yard_gate[2] + 1)
        shows(3)                                                         # not on the last of them
        a.party_trail.positions[-1] = (11.5 * 16, 30.5 * 16, "up")
        for frame in (2, 1, 0):
            town.animate(town.yard_gate[2] + 1)
            shows(frame)

    def test_a_post_stands_clear_of_the_wall_and_of_the_fence(self):
        x, y = roost.POSTS["windehus"].tile
        self.assertFalse(any(windehus.STRUCT[row][column] for row in range(y - 2, y + 1) for column in (x, x + 1)))
        x, y = roost.POSTS["sunrest"].tile
        self.assertGreaterEqual((y + 1) * 16 - 34, self.a.cordon.FOOT - 2)
        a = self.a
        for post in roost.POSTS.values():
            if post.place == "fields":
                self.assertTrue(a._can_walk_world((post.arrive[0] + .5) * 16, (post.arrive[1] + .5) * 16))

    def test_everybody_goes_over_the_fence_or_under_it(self):
        """By where their feet are, on foot and in the saddle, and never under it because of the post beside it."""
        a = self.a
        self.crew()
        self.licensed("cream", "slate", posts=("windehus", "sunrest"))
        order = lambda item: a.canvas.find_all().index(item)
        front, post = [item for item, _, _ in a.cordon.front], a.roost.field_items["sunrest"]
        for mounted in (False, True):
            roost.state(a)["mounted"] = mounted
            for y, over in ((12, False), (14, True)):
                for x in (30, 35, 38):
                    self.stand(x, y, "left")
                    self.case.tick()
                    self.assertEqual(a.riding.up, mounted)
                    for _, wy, item in a.field_walkers:
                        if wy == (y + .5) * 16:
                            self.assertEqual([order(item) > order(fence) for fence in front], [over] * 2, (x, y, mounted))
                    self.assertTrue(all(order(post) > order(fence) for fence in front))

    def test_the_gate_of_the_cordon_is_drawn_open_or_shut(self):
        a = self.a
        for opened in (False, True):
            a.cordon_open = opened
            a._update_world(force=True)
            self.assertEqual([a.canvas.itemcget(item, "state") for item in (a.cordon.gate, a.cordon.back)],
                             ["hidden", "normal"] if opened else ["normal", "hidden"])


class OldGateTests(RoostCase):
    def test_it_is_shut_till_nessa_asks(self):
        a, gate = self.a, self.a.drovers_gate
        x, y = woods.WEST_GATE
        self.well(False)
        self.stand(x + 1, y, "left")
        self.assertFalse(gate.cut or gate.open)
        self.assertTrue(gate.blocks((x, y)))
        self.well(True)
        self.assertTrue(gate.cut)                                        # the Dregs have been, and nobody has asked them to go
        self.assertTrue(gate.blocks((x, y)))
        a.cave_story["roost"] = {**roost.fresh(), "stage": "robbed", "posts": ["windehus"]}
        self.assertFalse(gate.blocks((x, y)))
        self.town.go_west()
        self.settle()
        self.assertTrue(self.town.drovers.inside)


if __name__ == "__main__":
    unittest.main()
