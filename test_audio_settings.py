"""Audio preferences load safely and survive a restart."""
import tempfile
import unittest
from pathlib import Path

from audio_settings import AudioSettings, load_audio_settings, save_audio_settings


class AudioSettingsTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.path = Path(self.temporary.name) / "audio_settings.json"

    def tearDown(self):
        self.temporary.cleanup()

    def test_missing_or_invalid_file_uses_existing_mix_defaults(self):
        self.assertEqual(load_audio_settings(self.path), AudioSettings())
        self.path.write_text('{"music": 4, "effects": -1}', encoding="utf-8")
        self.assertEqual(load_audio_settings(self.path), AudioSettings())

    def test_saved_volumes_round_trip(self):
        settings = AudioSettings(music=0.4, effects=0.9)

        save_audio_settings(self.path, settings)

        self.assertEqual(load_audio_settings(self.path), settings)


if __name__ == "__main__":
    unittest.main()