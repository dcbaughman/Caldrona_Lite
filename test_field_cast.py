"""Asset checks that complement viewing the cast in motion and in dialogue."""
import tkinter as tk
import unittest

import pygame
from pathlib import Path
from tempfile import TemporaryDirectory

from classes import OUTFIT_JOBS
import field_grass
import prepare_drovers_faces
from field_actors import STEP_BEATS, HEIGHT, PHASES, STEP_SECONDS, stack, stand, walk_frame
from prepare_field_cast import CAST, EYES, build, palette
from dialogue import DialogueBox, portrait_icon
from display_settings import ScaledCanvas

ASSETS = Path(__file__).resolve().parent / "assets"
NAMES = "retri temur miller branto korward larvel rando hesk theo merren".split()
VILLAGERS = "neighbour elder shepherd millhand seamstress fiddler".split()


class FieldArtTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = tk.Tk()
        cls.root.withdraw()
        cls.addClassCleanup(cls.root.destroy)

    def test_portraits(self):
        for name in NAMES + VILLAGERS:
            with self.subTest(name=name):
                portrait = tk.PhotoImage(master=self.root, file=str(ASSETS / "portraits/cast" / f"{name}.png"))
                self.assertEqual((portrait.width(), portrait.height()), (128, 128))
                for x in (0, 127):
                    for y in (0, 1, 2, 3, 4, 5):
                        self.assertEqual(portrait.get(x, y), (0, 126, 128))
                        self.assertFalse(portrait.transparency_get(x, y))

    def test_party_miniatures(self):
        box = DialogueBox(None, self.root, None)
        for hero in ("retri", "temur", "seren"):
            image = box.portrait(ASSETS / "portraits/cast" / f"{hero}.png", None)
            for factor, side in ((2, 64), (6, 22)):
                icon = portrait_icon(image, factor)
                self.assertEqual((icon.width(), icon.height()), (side, side))
                self.assertNotEqual(icon.tk.call(icon, "data", "-format", "png"),
                                    image.tk.call(image.subsample(factor), "data", "-format", "png"))

    def test_road_portraits_and_turn_icons_match_the_atlas(self):
        for key, picture in prepare_drovers_faces.portraits():
            with self.subTest(key=key):
                kept = pygame.image.load(ASSETS / "portraits/cast" / f"{key}.png")
                side = 22 if key.endswith("-22") else 128
                self.assertEqual(kept.get_size(), (side, side))
                self.assertEqual(pygame.image.tobytes(kept, "RGB"), pygame.image.tobytes(picture, "RGB"))

    def test_named_cast_have_distinct_faces_and_field_silhouettes(self):
        # A palette swap changes the file and every color, but leaves the outline intact.
        sheets = {"burr": "rustler0", "tick": "rustler1", "ragwort": "drover"}
        faces, walkers = {}, {}
        for path in (ASSETS / "portraits/cast").glob("*.png"):
            portrait = pygame.image.load(path)
            if portrait.get_size() != (128, 128) or path.stem == "vetch-defeated":
                continue
            key = path.stem
            if key.endswith("-stand-in"):                  # a recolour on purpose, only till the real one comes
                continue
            with self.subTest(key=key):
                mask = pygame.mask.from_threshold(portrait, (0, 126, 128), (16, 16, 16, 255))
                outline = pygame.image.tobytes(mask.to_surface(), "RGB")
                self.assertEqual(faces.setdefault(outline, key), key)
                sheet = pygame.image.load(ASSETS / "field-cast" / f"{sheets.get(key, key)}.png")
                silhouette = pygame.image.tobytes(sheet, "RGBA")[3::4]
                self.assertEqual(walkers.setdefault(silhouette, key), key)

    def test_field_faces_leave_the_space_below_the_eyes_clear(self):
        # Whites and dark lip marks on this row read as a mouth at field scale.
        for key in ("cobb", "pim", "rustler0", "emeric", "baker", "child", "greengrocer",
                    "fiddler", "seamstress", "fenn", "smith", "drover", "midge"):
            for way in ("down", "left"):
                head = CAST[key]["head", way]
                chin = 1 + max(y for (x, y), ink in head.items() if ink == "u")
                self.assertFalse(any(ink in ("w", "t") for (x, y), ink in head.items() if y == chin),
                                 (key, way))
                if key == "cobb":
                    # Even a moustache in hair ink reads as an open mouth at 16 px.
                    cheek = range(5, 11) if way == "down" else range(5, 8)
                    self.assertTrue(all(head[x, chin] == "f" for x in cheek), way)

    def test_boots_stand_on_the_floor_row_of_the_tile(self):
        atlas = tk.PhotoImage(master=self.root, file=str(ASSETS / "field-cast" / "retri.png"))
        for boots in (HEIGHT - 1, HEIGHT - 3):
            pose = tk.PhotoImage(master=self.root, width=16, height=HEIGHT)
            pose.tk.call(pose, "copy", atlas, "-from", 0, 0, 16, boots + 1)
            picture = stand(self.root, pose)
            bottom = max(y for y in range(picture.height())
                         if any(not picture.transparency_get(x, y) for x in range(picture.width())))
            self.assertEqual((picture.width(), picture.height()), (32, 48))
            self.assertEqual(bottom - picture.height() // 2 + 8 * 3, 47)

    def test_camera_scroll_does_not_drift_at_fractional_display_scale(self):
        from display_settings import ScaledCanvas
        canvas = ScaledCanvas(self.root, 13)
        self.addCleanup(canvas.destroy)
        item = canvas.create_image(0, 0)
        for x in range(0, 16, 2):
            canvas.scroll_layer(item, (x, 0), (x+2, 0), 3)
        self.assertEqual(canvas.coords(item), [-52, 0])

    def test_whoever_stands_further_south_is_drawn_in_front(self):
        canvas = tk.Canvas(self.root)
        self.addCleanup(canvas.destroy)
        picture = tk.PhotoImage(master=self.root, width=32, height=48)
        near, middle, scenery, far, aside = (canvas.create_image(x, y, image=picture) for x, y in
                                             ((100, 172), (100, 136), (300, 0), (100, 100), (132, 100)))
        order = lambda: [item for item in canvas.find_all() if item != scenery]
        stack(canvas, (near, middle, far, aside))
        self.assertEqual([item for item in order() if item != aside], [far, middle, near])
        canvas.tag_raise(scenery, far)                   # a wall between two people stays there
        canvas.tag_raise(near)
        before = canvas.find_all()
        stack(canvas, (near, middle, far, aside))
        self.assertEqual(canvas.find_all(), before)

    def test_field_cast(self):
        names = NAMES + VILLAGERS + ["crew0", "crew1", "crew2", "vetch", "dreg0", "dreg1", "drover", "rustler0", "rustler1"]
        names += ["innkeep", "bartender", "shopkeeper_m", "shopkeeper_f", "quest_giver", "fenn"]
        names += ["pim", "midge", "emeric", "cobb", "baker", "greengrocer", "smith", "cheesemonger", "child"]
        names += [hero + "-" + job.lower() for hero in NAMES[:2] for job in OUTFIT_JOBS]
        with TemporaryDirectory() as tmp:
            build(Path(tmp))
            for name in names:
                with self.subTest(name=name):
                    path = ASSETS / "field-cast" / f"{name}.png"
                    # Pixels, not bytes: another Python packs the same picture into a different file.
                    kept, fresh = (pygame.image.load(str(sheet)) for sheet in (path, Path(tmp) / path.name))
                    self.assertEqual(pygame.image.tobytes(kept, "RGBA"), pygame.image.tobytes(fresh, "RGBA"))
                    atlas = tk.PhotoImage(master=self.root, file=str(path))
                    self.assertEqual((atlas.width(), atlas.height()), (144, 4 * HEIGHT))
                    for y in range(0, 4 * HEIGHT, HEIGHT):
                        frames = set()
                        for x in range(0, atlas.width(), 16):
                            foot = [i for i in range(16) if not atlas.transparency_get(x+i, y+HEIGHT-1)]
                            self.assertTrue(foot)
                            if x == 0:
                                self.assertLessEqual(max(foot) - min(foot) + 1, 12)
                            frames.add(atlas.tk.call(atlas, "data", "-from", x, y, x+16, y+HEIGHT, "-format", "png"))
                        self.assertEqual(len(frames), 9 if y in (HEIGHT, 2 * HEIGHT) else 3)
                    who = name.split("-")[0]
                    iris = tuple(bytes.fromhex(EYES[who]))
                    front_iris = tuple(bytes.fromhex(palette(who)["Z"])) if who == "korward" else iris
                    for x in (6, 9):
                        self.assertEqual(atlas.get(x, {"theo": 8, "child": 12}.get(who, 9)), front_iris)
                        if who == "theo":
                            self.assertEqual(atlas.get(x, 9), (248, 192, 136))
                    for col in range(9):
                        if who in VILLAGERS:
                            eyes = {i for i in range(16) for j in range(7, 12) if atlas.get(col*16+i, j) == iris}
                            self.assertEqual(eyes, {6, 9}, (who, col))
                        for row, count in enumerate((2, 1, 1)):
                            eye_rows = range(10, 15) if who == "child" else range(7, 12)
                            pixels = [atlas.get(col*16+i, row*HEIGHT+j) for i in range(16) for j in eye_rows]
                            if who == "korward" and row == 0:
                                for eye in (6, 9):
                                    strip = [atlas.get(col*16+eye, y) for y in range(8, 13)]
                                    skin = (248, 192, 136)
                                    brow = (24, 20, 32)
                                    self.assertIn([brow, front_iris, front_iris, skin], (strip[:4], strip[1:]))
                            else:
                                self.assertGreaterEqual(pixels.count(iris), count)
                            if who == "theo":
                                self.assertEqual(pixels.count(iris), count)
                                self.assertEqual(pixels.count((255, 248, 220)), count)


                    # The swing foot lifts and crosses the planted foot. Measuring the
                    # legs alone catches a frozen lower body even if both arms move.
                    skin = ((248, 192, 136), (200, 104, 56))
                    if who in VILLAGERS or who == "cheesemonger":
                        skin = tuple(tuple(bytes.fromhex(palette(who)[v])) for v in ("f", "s"))
                    for row in (1, 2):
                        soles = set()
                        for phase in range(PHASES):
                            x, y = 16 * (phase + 1), HEIGHT * row
                            hands = [i for i in range(16) for j in range(14, 20)
                                     if atlas.get(x+i, y+j) in skin]
                            # The far hand peeks out only at full extension.
                            if phase in (0, 4):
                                self.assertGreaterEqual(max(hands) - min(hands), 4)
                            soles.add(atlas.tk.call(atlas, "data", "-from", x, y+20, x+16, y+24, "-format", "png"))
                            foot = [i for i in range(16) if not atlas.transparency_get(x+i, y+23)]
                            if row == 2:
                                foot = [15-i for i in reversed(foot)]
                            toe = 1 + 2 * (phase % 4)
                            self.assertEqual(foot[:6], list(range(toe, toe + 6)))
                            self.assertEqual(len(foot), 9 if phase % 4 == 0 else 6)
                        self.assertEqual(len(soles), PHASES)

    def test_the_rescue_party_and_elders_have_different_head_silhouettes(self):
        for group in (("hesk", "crew0", "crew1", "crew2"), ("elder", "theo"), ("neighbour", "shopkeeper_f")):
            for row in (0, 1, 3):
                outlines = set()
                for key in group:
                    sheet = pygame.image.load(ASSETS / "field-cast" / f"{key}.png")
                    head = sheet.subsurface((0, row * HEIGHT, 16, 12))
                    outlines.add(pygame.image.tobytes(head, "RGBA")[3::4])
                self.assertEqual(len(outlines), len(group), (group, row))


class FieldMovementTests(unittest.TestCase):
    def setUp(self):
        import test_battle_ui
        self.game = test_battle_ui.BattleIntegrationTests()
        self.game.setUp()
        self.addCleanup(self.game.tearDown)
        self.a = self.game.app

    def test_a_tap_glides_one_tile_and_the_follower_turns_its_own_corner(self):
        from unittest.mock import Mock, patch
        from stats import TEMUR, member
        from Caldrona_Lite import SCALE
        a = self.a
        a.temur_story = "joined"
        a._recruit(member("Temur", TEMUR))
        a._update_world()
        a.encounters.step = Mock(return_value=False)
        pixel = 12 / (SCALE * a.canvas.scale_units)
        start = a.x, a.y
        with patch("Caldrona_Lite.time.monotonic") as now:
            for step, direction in enumerate(("right", "up")):
                t = 100 + step
                behind = a.field_followers["temur"][2][:2]
                a.keys = {direction}
                now.return_value = t
                self.game.tick()
                a.keys.clear()
                goal = a.x, a.y
                self.assertEqual(sum(abs(u-v) for u, v in zip(start, goal)), 16)
                follower, _, pos = a.field_followers["temur"]
                self.assertEqual(pos[:2], start)
                if step:
                    self.assertEqual(pos[2], "right")
                for beat in range(STEP_BEATS):
                    done = (beat + .25) / STEP_BEATS
                    now.return_value = t + done * STEP_SECONDS
                    self.game.tick()
                    self.assertEqual((a.x, a.y), goal)              # they count as there from the first moment
                    self.assertEqual(a.walk_frame, walk_frame(beat))
                    for item, who, face in ((a.player_item, "Retri", direction), (follower, "Temur", pos[2])):
                        picture = a.world_frames[who][face][walk_frame(beat)]
                        self.assertEqual(a.canvas.itemcget(item, "image"), str(a.canvas._image(picture)))
                    drawn = {item: (x, y) for x, y, item in a.field_walkers}
                    for item, origin, end in ((a.player_item, start, goal), (follower, behind, start)):
                        for axis in range(2):                       # and are drawn part of the way over
                            self.assertAlmostEqual(drawn[item][axis], origin[axis] + (end[axis] - origin[axis]) * done, delta=pixel)
                        screen = [a.canvas._value((v-c)*SCALE) for v, c in zip(drawn[item], a.world_camera)]
                        self.assertEqual(a.canvas.coords(item), screen)
                    self.assertEqual(a.encounters.step.call_count, step)
                now.return_value = t + STEP_SECONDS + .01
                self.game.tick()
                self.assertIsNone(a.field_step)
                self.assertEqual(a.walk_frame, 0)
                self.assertEqual(a.field_walkers[0][:2], goal)
                self.assertEqual(a.encounters.step.call_count, step+1)      # what a tile holds waits till they arrive
                start = goal

    def test_held_walking_keeps_one_even_pace_across_the_tiles_and_release_finishes_the_tile(self):
        from unittest.mock import Mock, patch
        from Caldrona_Lite import SCALE
        a = self.a
        a.encounters.step = Mock(return_value=False)
        origin = a.x, a.y
        pixel = 12 / (SCALE * a.canvas.scale_units)
        self.assertEqual(STEP_SECONDS, .135)
        a.keys = {"right"}
        with patch("Caldrona_Lite.time.monotonic") as now:
            for frame in range(24):                                 # nearly three tiles at sixty frames a second
                gone = frame / 60
                now.return_value = 100 + gone
                self.game.tick()
                self.assertAlmostEqual(a.field_walkers[0][0], origin[0] + 16 * gone / STEP_SECONDS, delta=pixel, msg=frame)
                self.assertEqual(a.walk_frame, walk_frame(int(gone * STEP_BEATS / STEP_SECONDS + 1e-8)))
                self.assertEqual(a._world_tile(), (int(origin[0] // 16) + int(gone / STEP_SECONDS) + 1, int(origin[1] // 16)))
            a.keys.clear()
            now.return_value = 101
            self.game.tick()
            self.assertEqual(a.field_walkers[0][:2], (origin[0]+48, origin[1]))
            self.assertEqual(a.walk_frame, 0)
            self.assertEqual(a.encounters.step.call_count, 3)

    def test_the_ground_and_what_stands_on_it_scroll_together(self):
        """Every tile of the way, whatever the size of the window: nothing shivers against the ground."""
        from unittest.mock import Mock, patch
        a = self.a
        a.encounters.step = Mock(return_value=False)
        sizes = []                                                  # the canvas may still be showing the last size's
        for units in (12, 16, 24):
            a.canvas.scale_units = units
            sizes.append(a.canvas._images)
            a.canvas._images = {}
            a._update_world(force=True)
            apart = set()
            a.keys = {"right"}
            with patch("Caldrona_Lite.time.monotonic") as now:
                for frame in range(20):
                    now.return_value = 200 + units * 10 + frame / 60
                    self.game.tick()
                    key, block = next(iter(a.chunk_items.items()))
                    chest = a.canvas.coords(a.chest_item)[0]
                    apart.add((round(chest - a.canvas.coords(block)[0] + key[0] * 384 * units / 12, 3)))
                a.keys.clear()
                now.return_value += 1
                self.game.tick()
            self.assertEqual(len(apart), 1, (units, apart))

    def test_a_button_pressed_between_two_tiles_is_answered_on_the_next(self):
        from unittest.mock import Mock, patch
        a = self.a
        a.encounters.step = Mock(return_value=False)
        with patch("Caldrona_Lite.time.monotonic") as now:
            now.return_value = 100
            a.keys = {"right"}
            self.game.tick()
            a.keys.clear()
            now.return_value = 100.05
            self.game.tick()
            a._toggle_game_menu()
            self.assertFalse(a.game_menu.active)
            self.assertIsNotNone(a.field_step)
            now.return_value = 100.2
            self.game.tick()
            self.assertIsNone(a.field_step)
            self.assertTrue(a.game_menu.active)

    def test_the_map_ahead_is_painted_before_it_comes_into_view(self):
        a = self.a
        a.meadow_wind = field_grass.Breeze(a, 3, (320, 180))        # the living grass has no use for blocks of map
        a.grass_intro_seen = True
        a._change_area(True)
        a.dialogue.clear()
        a.x, a.y = 27.5 * 16, 14.5 * 16
        a._update_world(force=True)
        soon = a._view_chunks(a.world_camera, 48)
        self.assertGreater(len(soon), len(a._view_chunks(a.world_camera)))
        for _ in range(len(soon)):
            self.game.tick()
        self.assertLessEqual(soon, set(a.chunk_cache))
        kept = len(a.canvas._images)
        a.chunk_cache.clear()                                       # and let go of when the party leaves
        self.assertLessEqual(len(a.canvas._images), kept)

    def test_the_map_is_the_same_picture_whichever_way_it_is_enlarged(self):
        a = self.a
        a.meadow_wind = field_grass.Breeze(a, 3, (320, 180))
        a.grass_intro_seen = True
        a._change_area(True)
        a.dialogue.clear()
        a.x, a.y = 27.5 * 16, 14.5 * 16
        a._update_world(force=True)
        photo = next(iter(a.chunk_cache.values()))
        looks = lambda picture: picture.tk.call(picture, "data", "-format", "ppm")
        for units in (16, 24, 32):
            with self.subTest(units=units):
                canvas = ScaledCanvas(a.root, units)
                slowly = looks(canvas._image(photo))
                canvas.forget_image(photo)
                canvas.on_grid(photo)
                self.assertEqual(looks(canvas._image(photo)), slowly)
                canvas.destroy()

    def test_on_the_trail_he_glides_and_cannot_walk_through_branto(self):
        a = self.a
        a._draw_menu()
        a.selection = 0
        a._activate()
        trail = a.opening_trail
        a.dialogue.clear()
        trail.branto_gifted = True
        start = trail.position
        trail.update("left", 100)
        self.assertEqual(trail.position, start)
        self.assertIsNone(trail.stride)
        trail.update("right", 101)
        self.assertIsNotNone(trail.stride)
        self.assertEqual(trail.position, (start[0]+1, start[1]))
        here, goal = trail.point(start), trail.point((start[0]+1, start[1]))
        self.assertEqual(a.canvas.coords(trail.hero_item), [a.canvas._value(v) for v in here])
        trail.update(None, 101 + STEP_SECONDS / 2)
        self.assertAlmostEqual(a.canvas.coords(trail.hero_item)[0], a.canvas._value((here[0]+goal[0]) / 2), delta=1)
        self.assertEqual(trail.stride.beat, STEP_BEATS // 2)
        trail.update(None, 102)
        self.assertIsNone(trail.stride)
        self.assertEqual(a.canvas.coords(trail.hero_item), [a.canvas._value(v) for v in goal])
        self.assertEqual(a.canvas.itemcget(trail.hero_item, "image"), str(a.canvas._image(trail.hero_frames["right"][0])))
