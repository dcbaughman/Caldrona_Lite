"""Walking into Windehus from the Sunrest grasslands by the Mill Road, around the town, and back out."""
import unittest
from unittest.mock import Mock, patch

from Caldrona_Lite import GRASSLAND_MUSIC
from grassland import FROM_TOWN, KORWARD, TOWN_ROAD
import mill_road
import mill_road_map
from stats import TEMUR, member
import test_battle_ui
import windehus
import windehus_rooms
from windehus_town import TAG


class WindehusTownTests(unittest.TestCase):
    def setUp(self):
        self.case = test_battle_ui.BattleIntegrationTests()
        self.case.setUp()
        self.addCleanup(self.case.tearDown)
        a = self.a = self.case.app
        a._play_music = Mock()
        a.grass_intro_seen = a.route_map = a.cordon_open = True
        a._change_area(True)
        a.party.append(member("Temur", TEMUR))
        a.cave_story.update(rider_seen=True, rider_home=True)          # Emeric's own scenes are test_emeric.py's
        a.encounters.step = Mock(return_value=False)

    def place(self, x, y, direction="down"):
        a = self.a
        a.x, a.y = (x + .5) * 16, (y + .5) * 16
        a.direction = direction
        a._update_world(force=True)

    def step(self, direction):
        self.a.keys = {direction}
        self.a.next_step_at = 0
        self.case.tick()
        self.a._finish_field_step()
        self.a.keys = set()
        self.case.tick()

    def walk_in(self):
        """Out of the fields onto the Mill Road, and off the far end of it. The road itself is test_mill_road.py's."""
        self.place(FROM_TOWN[0], FROM_TOWN[1] + 1, "up")
        self.step("up")
        self.assertFalse(self.a.in_town)
        self.step("up")
        self.assertTrue(self.a.windehus.road.inside)
        self.assertEqual(self.a._world_tile(), mill_road_map.FROM_FIELDS)
        for _ in range(60):                          # the view goes up the road and back, and then they talk
            if self.a.dialogue.active:
                self.a._activate()
            elif self.a.screen == "level_scene":
                self.a._scene_host().hurry_scene()
                self.case.tick()
        self.assertEqual((self.a.screen, self.a.dialogue.active), ("game", False))
        self.place(mill_road_map.FROM_TOWN[0], 1, "up")
        self.a._area_step_latch = False              # they have let go of the stick since
        self.step("up")
        self.assertFalse(self.a.windehus.road.inside)

    def test_the_road_runs_north_through_the_cliffs_to_the_mill_road_and_into_town(self):
        a = self.a
        self.assertIn((FROM_TOWN[0], FROM_TOWN[1] - 1), TOWN_ROAD)
        red, green, blue = a.fields_ground.get(7 * 16 + 8, 2 * 16 + 8)       # dirt, not grass, right through the cut
        self.assertTrue(red > green > blue)
        a._play_music.reset_mock()
        self.walk_in()
        self.assertTrue(a.in_town and a.outdoors)
        self.assertEqual(a._world_tile(), windehus.ARRIVAL)
        self.assertEqual(a.direction, "up")
        self.assertEqual(a.canvas.itemcget(a.location_label, "text"), "Windehus")
        a._play_music.assert_called_with(GRASSLAND_MUSIC)
        self.assertTrue(a.canvas.find_withtag(TAG))
        # Nothing from the fields shows in town.
        for item in (a.merren_item, a.stones["senbranka"].item, a.windehus.below.cliff_item, a.cordon.guard, a.cordon.gate):
            self.assertEqual(a.canvas.itemcget(item, "state"), "hidden")
        # The town is safe: walking it never rolls an encounter.
        a.encounters.step.reset_mock()
        a.encounters.step.return_value = True
        for _ in range(6):
            self.step("up")
        self.assertEqual(a._world_tile(), (windehus.ARRIVAL[0], windehus.ARRIVAL[1] - 6))
        a.encounters.step.assert_not_called()
        self.assertEqual(a.screen, "game")

    def test_walls_and_houses_stop_the_party_and_stairs_do_not(self):
        a = self.a
        self.walk_in()
        self.place(10, 16, "up")     # below the great retaining wall
        self.step("up")
        self.assertEqual(a._world_tile(), (10, 16))
        self.place(19, 16, "up")     # at the foot of the stair up to the mill ridge
        self.step("up")
        self.step("up")
        self.assertEqual(a._world_tile(), (19, 14))
        self.place(5, 13, "up")      # the cottage's stoop, then its door
        self.step("up")
        self.assertEqual(a._world_tile(), (5, 12))
        self.step("up")
        self.assertEqual(a._world_tile(), (5, 12))

    def test_the_party_walks_behind_a_house_and_in_front_of_it(self):
        a = self.a
        self.walk_in()
        house = next(i for i in a.canvas.find_withtag(TAG)
                     if a.canvas.itemcget(i, "image") == str(a.windehus.sprite("roost")))

        def stacked_above_house(item):
            order = a.canvas.find_all()
            return order.index(item) > order.index(house)

        self.place(7, 31, "up")      # beside The Roost's back wall
        self.assertFalse(stacked_above_house(a.player_item))
        self.place(7, 35, "up")      # out front, past its door row
        self.assertTrue(stacked_above_house(a.player_item))
        # The follower one tile behind is slotted by its own row.
        follower = next(iter(a.field_followers.values()))[0]
        self.assertTrue(stacked_above_house(follower))
        # The interaction hint and the location stay over the town.
        order = a.canvas.find_all()
        self.assertGreater(order.index(a.interaction_hint), order.index(house))
        self.assertGreater(order.index(a.location_label), order.index(house))

    def test_the_sails_turn_the_sheep_birds_breathe_and_the_lamps_flicker(self):
        a = self.a
        self.walk_in()
        town = a.windehus
        self.assertIsNotNone(town.sails)
        self.assertEqual(len(town.birds), 4)                           # the three in the yard, and Claret at her rail
        self.assertEqual(len(town.lamps), 4)
        seen_sails, seen_birds, seen_flames = set(), set(), set()
        for tick in range(120):
            town.animate(tick * .033)
            seen_sails.add(a.canvas.itemcget(town.sails, "image"))
            seen_birds.add(a.canvas.itemcget(town.birds[0][0], "image"))
            seen_flames.add(a.canvas.itemcget(town.lamps[0][0], "image"))
        self.assertEqual(len(seen_sails), 4)
        self.assertEqual(len(seen_birds), 3)
        self.assertEqual(len(seen_flames), 6)
        # Neighbouring lamps don't flicker in step.
        town.animate(0)
        self.assertNotEqual(town.lamps[0][2], town.lamps[1][2])

    def test_town_tiles_never_answer_for_the_fields(self):
        a = self.a
        self.walk_in()
        # Korward stands on this tile in the fields; in town it is the lane by the mill.
        self.place(KORWARD[0], KORWARD[1] + 1, "up")
        a._update_interaction_hint()
        self.assertEqual(a.canvas.itemcget(a.interaction_hint, "state"), "hidden")
        a._activate()
        self.assertFalse(a.dialogue.active)
        self.assertEqual(a.screen, "game")

    def test_the_road_south_leads_back_to_the_grasslands(self):
        a = self.a
        self.walk_in()
        self.place(windehus.ROAD_OUT[0] - 1, windehus.HEIGHT - 1, "down")
        self.step("down")
        self.assertTrue(a.in_town)
        self.place(windehus.ROAD_OUT[-1], windehus.HEIGHT - 1, "down")
        a._play_music.reset_mock()
        self.step("down")
        self.assertTrue(a.windehus.road.inside)
        self.assertEqual((a._world_tile(), a.direction), (mill_road_map.FROM_TOWN, "down"))
        self.assertFalse(a.canvas.find_withtag(TAG))
        self.place(mill_road_map.FROM_FIELDS[0], mill_road_map.HEIGHT - 2, "down")
        a._area_step_latch = False
        self.step("down")
        self.assertFalse(a.in_town)
        self.assertTrue(a.outdoors)
        self.assertIs(a.cave, a.grassland_map)
        self.assertEqual(a._world_tile(), mill_road.FIELD_DOORSTEP)
        self.assertEqual(a.direction, "down")
        self.assertFalse(a.canvas.find_withtag(TAG))
        self.assertEqual(a.canvas.itemcget(a.location_label, "text"), "Sunrest Grasslands")
        self.assertEqual(a.canvas.itemcget(a.merren_item, "state"), "normal")
        a._play_music.assert_called()
        # Back on the road, the fields roll encounters again.
        with patch.object(a.encounters, "step", return_value=False) as roll:
            self.step("down")
            roll.assert_called_once()

    def walk_in_at(self, room_name):
        a = self.a
        door = next(t for t, name in a.windehus.entrances.items() if name == room_name)
        self.place(door[0], door[1] + 1, "up")
        self.step("up")
        return door

    def test_walking_into_the_inn_door_goes_inside_and_out_again(self):
        a = self.a
        self.walk_in()
        door = self.walk_in_at("inn")
        inn = windehus_rooms.ROOMS["inn"]
        self.assertIs(a.windehus.room, inn)
        self.assertTrue(a.in_town)
        self.assertEqual(a._world_tile(), windehus_rooms.arrival(inn))
        self.assertEqual(a.direction, "up")
        self.assertEqual(a.canvas.itemcget(a.location_label, "text"), "Windehus Inn")
        # Narrower than the screen, the room sits in the middle of it.
        self.assertLess(a._camera()[0], 0)
        self.assertEqual(a._camera()[0], (inn.width * 16 - 320) / 2)
        # Holding up walks on into the room; the tables stand in the way further up.
        self.step("up")
        self.step("up")
        self.assertEqual(a._world_tile(), (windehus_rooms.arrival(inn)[0], windehus_rooms.arrival(inn)[1] - 2))
        # Back down and out through the doorway, onto the street in front of the door.
        self.step("down")
        self.step("down")
        self.step("down")
        self.assertIsNone(a.windehus.room)
        self.assertEqual(a._world_tile(), (door[0], door[1] + 1))
        self.assertEqual(a.direction, "down")
        self.assertEqual(a.canvas.itemcget(a.location_label, "text"), "Windehus")
        self.assertTrue(a.canvas.find_withtag(TAG))

    def test_every_shop_and_the_mill_can_be_entered(self):
        a = self.a
        self.walk_in()
        for name, room in windehus_rooms.ROOMS.items():
            if room.above:
                continue                                         # reached by its stairs, not from the street
            door = self.walk_in_at(name)
            self.assertIs(a.windehus.room, room, name)
            self.assertEqual(a.canvas.itemcget(a.location_label, "text"), room.title)
            self.step("down")
            self.assertIsNone(a.windehus.room, name)
            self.assertEqual(a._world_tile(), (door[0], door[1] + 1), name)

    def test_the_inns_stairs_go_up_to_the_beds_and_back_down(self):
        a, rooms = self.a, windehus_rooms.ROOMS
        self.walk_in()
        door = self.walk_in_at("inn")
        for side in (0, 1):
            x, y = windehus_rooms.stairs(rooms["inn"])[side]
            self.place(x, y + 1, "up")
            self.step("up")
            self.assertIs(a.windehus.room, rooms["inn-upstairs"])
            self.assertEqual(a.canvas.itemcget(a.location_label, "text"), "Windehus Inn, Upstairs")
            ax, ay = windehus_rooms.arrival(rooms["inn-upstairs"])
            self.assertEqual((a._world_tile(), a.direction), ((ax + side, ay), "up"))
            self.step("up")                                      # there is a room up there to walk about in
            self.assertEqual(a._world_tile(), (ax + side, ay - 1))
            self.step("down")
            self.step("down")
            self.assertIs(a.windehus.room, rooms["inn"])
            self.assertEqual((a._world_tile(), a.direction), ((x, y + 1), "down"))
        # The street door is still the one they came in by.
        ix, iy = windehus_rooms.arrival(rooms["inn"])
        self.place(ix, iy, "down")
        self.step("down")
        self.assertIsNone(a.windehus.room)
        self.assertEqual(a._world_tile(), (door[0], door[1] + 1))

    def test_a_night_in_one_of_the_inns_beds_puts_the_party_right(self):
        a = self.a
        self.walk_in()
        self.walk_in_at("inn")
        x, y = windehus_rooms.stairs(windehus_rooms.ROOMS["inn"])[0]
        self.place(x, y + 1, "up")
        self.step("up")
        for who in a.party:
            who["hp"], who["mp"] = 1, 0
        a.hp = 1
        self.place(1, 5, "up")
        self.assertEqual(a.windehus.hint(a._facing_tile()), "REST")
        self.assertTrue(a.windehus.interact())
        self.assertEqual(a.screen, "bunk_rest")
        started = a.bunk_rest.started
        for t in (.2, 1.0, 1.6, 2.5):                            # shuts, stays shut, opens
            a.bunk_rest.update(started + t)
            self.assertEqual(a.screen, "bunk_rest")
            self.assertEqual(len(a.canvas.find_withtag("bunk_rest")), 2)
        a.bunk_rest.update(started + 3.1)
        self.assertEqual(a.screen, "game")
        self.assertFalse(a.canvas.find_withtag("bunk_rest"))
        for who in a.party:
            self.assertEqual((who["hp"], who["mp"]), (who["max_hp"], who["max_mp"]))
        self.assertEqual(a.hp, a.party[0]["hp"])
        self.assertTrue(a.dialogue.active)
        # Nobody lies down on the nightstand, or on the common room's tables.
        self.assertIsNone(a.windehus.hint((2, 3)))

    def test_the_other_houses_stay_shut(self):
        a = self.a
        self.walk_in()
        self.place(5, 12, "up")      # the cottage's stoop, under its door
        self.step("up")
        self.assertIsNone(a.windehus.room)
        self.assertEqual(a._world_tile(), (5, 12))

    def test_the_fire_flickers_and_the_mill_wheel_turns(self):
        a = self.a
        self.walk_in()
        self.walk_in_at("mill")
        town = a.windehus
        wheel = next(m for m in town.motions if m[1] == "spurwheel-")
        seen = set()
        for tick in range(40):
            town.animate(tick * .1)
            seen.add(a.canvas.itemcget(wheel[0], "image"))
        self.assertEqual(len(seen), 4)
        # The wall lanterns flicker through all six flame frames, out of step with each other.
        lanterns = [m for m in town.motions if m[1] == "lantern-"]
        self.assertEqual(len(lanterns), 2)
        seen = set()
        for tick in range(120):
            town.animate(tick * .033)
            seen.add(a.canvas.itemcget(lanterns[0][0], "image"))
        self.assertEqual(len(seen), 6)
        town.animate(0)
        self.assertNotEqual(lanterns[0][4], lanterns[1][4])
        self.step("down")
        self.walk_in_at("weapons")
        forge = next(m for m in town.motions if m[1] == "forge-")
        seen = set()
        for tick in range(40):
            town.animate(tick * .05)
            seen.add(a.canvas.itemcget(forge[0], "image"))
        self.assertEqual(len(seen), 3)

    def test_the_party_walks_behind_and_in_front_of_furniture(self):
        a = self.a
        self.walk_in()
        self.walk_in_at("inn")
        tables = [i for i in a.canvas.find_withtag(TAG)
                  if a.canvas.itemcget(i, "image") == str(a.windehus.sprite("table"))]
        table = min(tables, key=lambda i: (a.canvas.coords(i)[1], a.canvas.coords(i)[0]))

        def above_table(item):
            order = a.canvas.find_all()
            return order.index(item) > order.index(table)

        self.place(5, 6, "down")     # behind the front-left table, which stands on row 8
        self.assertFalse(above_table(a.player_item))
        self.place(5, 9, "up")       # in front of it
        self.assertTrue(above_table(a.player_item))


if __name__ == "__main__":
    unittest.main()
