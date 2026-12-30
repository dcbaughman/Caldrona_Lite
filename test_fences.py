"""The pictures in the game are the ones their painters draw."""
import json
import os
from pathlib import Path
import unittest

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame

import prepare_fences
import prepare_woods
import prepare_yard

ASSETS = Path(__file__).resolve().parent / "assets"


class FenceTests(unittest.TestCase):
    def setUp(self):
        pygame.display.init()
        pygame.display.set_mode((1, 1), pygame.HIDDEN)
        self.addCleanup(pygame.display.quit)

    def same(self, picture, path, box=None):
        shown = pygame.image.load(str(path)).convert_alpha()
        shown = shown.subsurface(box) if box else shown
        self.assertEqual(picture.get_size(), shown.get_size(), path)
        self.assertTrue(all(picture.get_at((x, y)) == shown.get_at((x, y)) or not picture.get_at((x, y))[3] and not shown.get_at((x, y))[3]
                            for y in range(picture.get_height()) for x in range(picture.get_width())), path)

    def test_the_cordon(self):
        for name, picture in prepare_fences.pictures().items():
            self.same(picture, ASSETS / "grassland" / f"fence-{name}.png")

    def test_the_panel_across_the_old_trail(self):
        self.same(prepare_woods.trail_fence(), ASSETS / "woods" / "trail-fence.png")
        self.same(prepare_woods.trail_fence_open(), ASSETS / "woods" / "trail-fence-open.png")
        self.same(prepare_woods.trail_stockade(), ASSETS / "woods" / "trail-stockade.png")

    def test_the_yard(self):
        spots = json.loads((ASSETS / "town" / "tileset.json").read_text(encoding="utf-8"))
        for name, picture in prepare_yard.pictures().items():
            self.same(picture, ASSETS / "town" / "tileset.png", spots[name])

    def test_the_wall_is_taller_than_anybody(self):
        self.assertGreater(prepare_yard.HIGH, 16 * 1.5)
        self.assertGreater(prepare_yard.LEAF, 16)


if __name__ == "__main__":
    unittest.main()
