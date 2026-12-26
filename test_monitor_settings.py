"""Tests for persisted monitor selection."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, call, patch

from display_settings import (DisplayConfig, Monitor, _move_window,
                              configure_display_window, load_display, save_display)


class MonitorSettingsTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.path = Path(self.temporary_directory.name) / "display.json"
        self.monitors = (
            Monitor("\\\\.\\DISPLAY1", "DISPLAY 1", 0, 0, 1920, 1080, True),
            Monitor("\\\\.\\DISPLAY2", "DISPLAY 2", 1920, 0, 2560, 1600),
        )

    def tearDown(self):
        self.temporary_directory.cleanup()

    def test_selected_monitor_and_its_supported_window_size_are_persisted(self):
        config = DisplayConfig("fullscreen", 1920, 1440, "\\\\.\\DISPLAY2")
        save_display(self.path, config)

        loaded = load_display(self.path, ((960, 720),), self.monitors)

        self.assertEqual(loaded, config)

    def test_missing_monitor_falls_back_to_primary_and_valid_size(self):
        self.path.write_text(json.dumps({
            "mode": "windowed", "width": 1920, "height": 1440,
            "monitor_id": "\\\\.\\DISPLAY3",
        }), encoding="utf-8")

        loaded = load_display(self.path, ((960, 720),), self.monitors)

        self.assertEqual(loaded.monitor_id, "\\\\.\\DISPLAY1")
        self.assertEqual((loaded.width, loaded.height), (960, 720))

    def test_old_display_settings_default_to_primary_monitor(self):
        self.path.write_text(json.dumps({
            "mode": "windowed", "width": 960, "height": 720,
        }), encoding="utf-8")

        loaded = load_display(self.path, ((960, 720),), self.monitors)

        self.assertEqual(loaded.monitor_id, "\\\\.\\DISPLAY1")

    def test_fullscreen_reapplies_the_selected_monitor_after_tk_fullscreen(self):
        root = Mock()
        operations = Mock()
        operations.attach_mock(root.attributes, "attributes")
        operations.attach_mock(root.update_idletasks, "update_idletasks")
        monitor = self.monitors[1]

        with patch("display_settings.position_window") as position_window, \
                patch("display_settings._move_window") as move_window:
            operations.attach_mock(move_window, "move_window")
            configure_display_window(root, monitor, monitor.width, monitor.height, fullscreen=True)

        position_window.assert_called_once_with(root, monitor, monitor.width, monitor.height)
        self.assertEqual(operations.mock_calls, [
            call.attributes("-fullscreen", True),
            call.update_idletasks(),
            call.move_window(root, monitor, monitor.width, monitor.height),
        ])

    def test_geometry_fallback_preserves_negative_monitor_coordinates(self):
        root = Mock()
        root.winfo_screenwidth.return_value = 1920
        root.winfo_screenheight.return_value = 1080
        monitor = Monitor("\\\\.\\DISPLAY2", "DISPLAY 2", -2560, -360, 2560, 1440)

        with patch("display_settings.os.name", "posix"):
            _move_window(root, monitor, monitor.width, monitor.height)

        root.geometry.assert_called_once_with("2560x1440-1920-0")

    def test_windows_placement_targets_the_toplevel_window(self):
        root = Mock()
        root.winfo_id.return_value = 12345
        user32 = Mock()
        user32.GetAncestor.return_value = 54321
        user32.SetWindowPos.return_value = True
        monitor = self.monitors[1]

        with patch("display_settings.os.name", "nt"), \
                patch("ctypes.WinDLL", return_value=user32):
            _move_window(root, monitor, monitor.width, monitor.height)

        user32.GetAncestor.assert_called_once_with(12345, 2)
        user32.SetWindowPos.assert_called_once_with(
            54321, None, monitor.x, monitor.y, monitor.width, monitor.height, 0x0014,
        )


if __name__ == "__main__":
    unittest.main()