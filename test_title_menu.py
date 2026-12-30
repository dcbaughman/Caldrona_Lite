"""Title-menu behavior stays on PLAY, LOAD GAME, and SETTINGS."""
import json
import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import Caldrona_Lite as game
from display_settings import DisplayConfig, Monitor


def _texts(canvas):
    return [canvas.itemcget(item, "text") for item in canvas.find_all()
            if canvas.type(item) == "text"]


class TitleMenuTests(unittest.TestCase):
    def setUp(self):
        def no_controller(app):
            app.pygame = app.controller_api = None

        self._display = tempfile.TemporaryDirectory()
        self.display_path = Path(self._display.name) / "display_settings.json"
        self.audio_path = Path(self._display.name) / "audio_settings.json"
        patcher = patch.object(game, "DISPLAY_FILE", self.display_path)
        patcher.start()
        self.addCleanup(patcher.stop)
        audio_patcher = patch.object(game, "AUDIO_FILE", self.audio_path)
        audio_patcher.start()
        self.addCleanup(audio_patcher.stop)
        self.addCleanup(self._display.cleanup)
        monitors = (
            Monitor("primary", "DISPLAY 1", 0, 0, 1920, 1080, True),
            Monitor("secondary", "DISPLAY 2", 1920, 0, 2560, 1600),
        )
        with patch.object(tk.Tk, "mainloop"), patch.object(game.CaldronaLite, "_init_controller", no_controller), \
                patch.object(game, "available_monitors", return_value=monitors), \
                patch.object(game, "configure_display_window"), \
                patch.object(game, "load_display", return_value=DisplayConfig()):
            self.app = game.CaldronaLite()
        self.addCleanup(self.app._close)
        self.app.root.withdraw()

    def test_menu_items_load_game_and_settings_are_unchanged(self):
        app = self.app
        self.assertEqual(app.menu_items, ("PLAY", "LOAD GAME", "SETTINGS"))
        labels = _texts(app.canvas)
        self.assertIn("NEW JOURNEY", labels)
        self.assertIn("CONTINUE", labels)
        self.assertIn("SETTINGS", labels)
        self.assertNotIn("PLAY", labels)
        self.assertNotIn("LOAD GAME", labels)

        app.keys.add("down")
        app.menu_nav_after = 0
        app._tick()
        self.assertEqual(app.selection, 1)
        self.assertEqual(app.screen, "menu")
        app.keys.clear()

        app._activate()
        self.assertEqual(app.screen, "save_slots")
        self.assertIn("CONTINUE JOURNEY", _texts(app.canvas))
        app._back()
        self.assertEqual(app.screen, "menu")

        app.selection = 2
        app._activate()
        self.assertEqual(app.screen, "settings")
        labels = _texts(app.canvas)
        self.assertIn("DISPLAY SETTINGS", labels)
        self.assertIn("MODE", labels)
        self.assertIn("WINDOW SIZE", labels)
        self.assertIn("MONITOR", labels)
        self.assertIn("APPLY", labels)
        self.assertIn("WINDOWED", labels)

        app._navigate_settings("right", time.monotonic())
        self.assertEqual(app.pending_display.mode, "fullscreen")
        self.assertIn("FULLSCREEN", _texts(app.canvas))
        self.assertIn("DESKTOP", _texts(app.canvas))
        app.settings_selection = 2
        app._activate()
        self.assertEqual(app.pending_display.monitor_id, "secondary")
        self.assertIn("DISPLAY 2 · 2560 x 1600", _texts(app.canvas))
        app.settings_selection = 3
        app._activate()
        self.assertEqual(app.saved_display.mode, "fullscreen")
        self.assertIn("SAVED · RESTART GAME TO APPLY", _texts(app.canvas))
        saved = json.loads(self.display_path.read_text(encoding="utf-8"))
        self.assertEqual(saved["mode"], "fullscreen")
        self.assertEqual(saved["monitor_id"], "secondary")
        self.assertEqual((saved["width"], saved["height"]), (app.pending_display.width, app.pending_display.height))

        app._back()
        self.assertEqual(app.screen, "menu")
        self.assertIn("RESTART TO APPLY DISPLAY CHANGE", _texts(app.canvas))

        event = type("E", (), {"x": 480, "y": game._menu_row_y(0)})()
        app._click(event)
        # A new journey opens on the mountain trail before the cavern.
        self.assertEqual(app.screen, "opening_trail")
        self.assertEqual(app.root.title(), "Caldrona Lite · Mountain Trail")

    def test_window_size_choices_follow_the_selected_monitor(self):
        app = self.app
        app._open_settings()
        app.pending_display = DisplayConfig("windowed", 1280, 960, "primary")
        app.settings_selection = 2
        app._activate()
        self.assertEqual(app.pending_display.monitor_id, "secondary")

        app._cycle_window_size(1)

        self.assertEqual((app.pending_display.width, app.pending_display.height), (1600, 1200))

    def test_volume_tab_adjusts_and_persists_music_and_effect_levels(self):
        app = self.app
        app._open_settings()
        labels = _texts(app.canvas)
        self.assertIn("VOLUME CONTROLS", labels)

        app._click(type("E", (), {
            "x": app.canvas._value(570), "y": app.canvas._value(176),
        })())
        self.assertIn("MUSIC", _texts(app.canvas))
        self.assertIn("SOUND FX", _texts(app.canvas))

        app.pygame = Mock(error=RuntimeError)
        app.pygame.mixer.get_init.return_value = True
        app.pygame.mixer.music.get_busy.return_value = True
        app._music_gain = game.MUSIC_VOLUME
        app.settings_selection = 0
        app._navigate_settings("left", time.monotonic())
        self.assertAlmostEqual(app.audio_settings.music, 0.95)
        app._navigate_settings("down", time.monotonic())
        app._navigate_settings("left", time.monotonic())
        self.assertAlmostEqual(app.audio_settings.effects, 0.95)

        app._play_sfx("test-sound.wav", volume=0.5)

        app.pygame.mixer.music.set_volume.assert_called_with(game.MUSIC_VOLUME * app.audio_settings.music)
        app.pygame.mixer.Sound.return_value.set_volume.assert_called_with(0.475)
        from audio_settings import load_audio_settings
        self.assertEqual(load_audio_settings(self.audio_path), app.audio_settings)

    def test_title_fades_out_before_the_cavern_theme_fades_in(self):
        app = self.app
        app.pygame = Mock(error=RuntimeError)
        music = app.pygame.mixer.music
        music.get_busy.return_value = True
        app._music_track = game.TITLE_MUSIC
        app._music_gain = game.MUSIC_VOLUME
        with patch.object(game.time, "monotonic", return_value=10):
            app._begin_gameplay_music()
        app._flush_pending_music(10.35)
        music.load.assert_not_called()
        self.assertAlmostEqual(app._music_gain, game.MUSIC_VOLUME / 2)
        app._flush_pending_music(10.71)
        music.load.assert_called_once_with(str(game.CAVERN_MUSIC))
        self.assertEqual(app._music_gain, 0)
        app._flush_pending_music(11.5)
        self.assertEqual(app._music_gain, game.MUSIC_VOLUME)

    def test_music_faded_for_a_scene_comes_back_where_it_was(self):
        app = self.app
        app.pygame = Mock(error=RuntimeError)
        music = app.pygame.mixer.music
        music.get_busy.return_value = True
        app._music_track = app._area_music()
        app._music_gain = game.MUSIC_VOLUME
        for heard_until in (12, 10.5):                       # faded right out, and hurried on halfway
            with patch.object(game.time, "monotonic", return_value=10):
                app._fade_music(1)
            app._flush_pending_music(heard_until)
            self.assertAlmostEqual(app._music_gain, 0 if heard_until == 12 else game.MUSIC_VOLUME / 2)
            with patch.object(game.time, "monotonic", return_value=20):
                app._raise_music(2)
            app._flush_pending_music(22)
            self.assertEqual(app._music_gain, game.MUSIC_VOLUME)
        music.load.assert_not_called()                       # it never stopped, so it doesn't start over

        app._music_track = game.BATTLE_MUSIC                 # anything else playing gives way to this place's own
        app._raise_music(2)
        self.assertEqual(app._pending_music[0], app._area_music())

    def test_automatic_dialogue_fades_once_and_restores_the_same_track(self):
        a = self.app
        a._start_cavern()
        a.pygame = Mock(error=RuntimeError)
        music = a.pygame.mixer.music
        a._set_music_gain(.4)
        a.mine_story.warning()
        a._flush_pending_music(0)
        a._flush_pending_music(game.DIALOGUE_FADE_OUT / 2)
        self.assertAlmostEqual(music.set_volume.call_args.args[0], .2)
        a.dialogue.advance()
        a._flush_pending_music(1)
        music.set_volume.assert_called_with(0)
        a.dialogue.clear()
        a.screen = "level_scene"
        a._flush_pending_music(2)
        a._flush_pending_music(3)
        music.set_volume.assert_called_with(0)
        a.screen = "game"
        a._flush_pending_music(4)
        a._flush_pending_music(4 + game.DIALOGUE_FADE_IN / 2)
        self.assertAlmostEqual(music.set_volume.call_args.args[0], .2)
        a._flush_pending_music(5)
        music.set_volume.assert_called_with(.4)
        music.play.assert_not_called()
        music.stop.assert_not_called()

    def test_forced_boss_warning_and_early_exit_reverse_the_fade_smoothly(self):
        a = self.app
        a._start_cavern()
        a.pygame = Mock(error=RuntimeError)
        music = a.pygame.mixer.music
        a._set_music_gain(.4)
        a._meet_shalehorn()
        a.dialogue.player_initiated = True  # Even pressing Talk cannot dismiss this warning.
        a._flush_pending_music(0)
        a._flush_pending_music(game.DIALOGUE_FADE_OUT / 2)
        self.assertAlmostEqual(music.set_volume.call_args.args[0], .2)
        a.dialogue.clear()
        a._flush_pending_music(game.DIALOGUE_FADE_OUT / 2)
        self.assertAlmostEqual(music.set_volume.call_args.args[0], .2)
        a._flush_pending_music(2)
        music.set_volume.assert_called_with(.4)

    def test_dialogue_does_not_cancel_an_area_change_or_unmute_a_silent_scene(self):
        a = self.app
        a._start_cavern()
        a.pygame = Mock(error=RuntimeError)
        music = a.pygame.mixer.music
        a._set_music_gain(.4)
        a._music_track = game.TITLE_MUSIC
        with patch.object(game.time, "monotonic", return_value=10):
            a._start_area_music()
        a.mine_story.warning()
        a._flush_pending_music(10)
        a._flush_pending_music(10.5)
        music.load.assert_called_once_with(str(a._area_music()))
        a._flush_pending_music(12)
        music.set_volume.assert_called_with(0)
        with patch.object(game.time, "monotonic", return_value=12):
            a._fade_music(.2)
        a.dialogue.clear()
        a._flush_pending_music(13)
        a._flush_pending_music(14)
        music.set_volume.assert_called_with(0)

    def test_quick_area_changes_keep_the_latest_music_request(self):
        app = self.app
        app.pygame = Mock(error=RuntimeError)
        music = app.pygame.mixer.music
        music.get_busy.return_value = True
        app._music_track = game.CAVERN_MUSIC
        app._music_gain = game.MUSIC_VOLUME
        with patch.object(game.time, "monotonic", return_value=10):
            app._play_music(game.DEN_MUSIC)
        app._flush_pending_music(10.2)
        with patch.object(game.time, "monotonic", return_value=10.2):
            app._play_music(game.GOLDENLANDS_MUSIC)
        app._flush_pending_music(10.41)
        music.load.assert_called_once_with(str(game.GOLDENLANDS_MUSIC))

        app._flush_pending_music(11.2)
        with patch.object(game.time, "monotonic", return_value=12):
            app._play_music(game.DEN_MUSIC)
        app._flush_pending_music(12.2)
        with patch.object(game.time, "monotonic", return_value=12.2):
            app._play_music(game.GOLDENLANDS_MUSIC)
        app._flush_pending_music(12.5)
        self.assertEqual(app._music_gain, game.MUSIC_VOLUME)
        music.load.assert_called_once()


if __name__ == "__main__":
    unittest.main()
