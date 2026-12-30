"""Exercise both flooded rooms and the dry passages around them."""
import time

from test_story_scenes import StoryCase


class PuddleTests(StoryCase):
    def setUp(self):
        super().setUp()
        self.a._change_area(False)
        self.a.in_chamber = False
        self.a.chunk_cache.clear()
        self.fx = self.a.mine_look.footfalls

    def test_a_footfall_per_walker_even_if_a_step_is_finished_early(self):
        a = self.a
        self.place((22, 59), "right")
        now = time.monotonic()
        a._set_off(a.x+16, a.y, now, 0, now)
        a.next_step_at = now + .135
        a._advance_field_step(now + .08)
        self.assertEqual(len(self.fx.live), 2)
        _, x, y, item, _ = self.fx.live[0]
        a._finish_field_step()
        self.assertEqual(len(self.fx.live), 2)
        cx, cy = a.world_camera
        self.assertEqual(a.canvas.coords(item), [(x-cx)*3, (y-cy)*3])
        self.fx.draw(now + 1)
        self.assertFalse(a.canvas.find_withtag("puddle"))

    def test_dry_ground_sump_and_leaving_the_workings(self):
        self.place((18, 46), "right")
        self.step("right")
        self.assertFalse(self.fx.live)
        self.place((38, 58), "right")
        self.step("right")
        self.assertTrue(self.fx.live)
        self.a._change_area(True)
        self.assertFalse(self.fx.live)
        self.assertFalse(self.a.canvas.find_withtag("puddle"))

    def test_waterline_clips_the_fading_ring(self):
        fx = self.fx
        y = 59*16 + 8
        x = next(u for u in range(14*16, 26*16) if fx.wet(u, y))
        frame = fx.picture(x, y, 7)
        visible = [(u, v) for u in range(25) for v in range(15) if not frame.transparency_get(u*3, v*3)]
        self.assertTrue(visible)
        self.assertTrue(all(fx.wet(x+u-12, y+v-7) for u, v in visible))
