import math
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import terreno as t  # noqa: E402


class WalkingSpeed(unittest.TestCase):
    def test_one_kilometre_on_the_flat_takes_about_twelve_minutes(self):
        self.assertAlmostEqual(t.tobler_hours(1000, 0), 1 / (6 * math.exp(-0.175)), places=6)

    def test_a_gentle_descent_is_the_fastest_ground(self):
        self.assertAlmostEqual(t.tobler_hours(1000, -50), 1 / 6, places=6)
        self.assertLess(t.tobler_hours(1000, -50), t.tobler_hours(1000, 0))

    def test_a_climb_is_slower_than_the_same_descent(self):
        self.assertGreater(t.tobler_hours(1000, 100), t.tobler_hours(1000, -100))


class PathsOverTheGround(unittest.TestCase):
    def test_on_flat_ground_the_path_is_the_straight_line(self):
        p = t.terrain_path(np.zeros((5, 12)), 10, (2, 1), (2, 10))
        self.assertEqual(p["cells"], [(2, c) for c in range(1, 11)])
        self.assertAlmostEqual(p["metres"], 90)

    def test_a_slanting_line_is_not_measured_as_a_staircase(self):
        p = t.terrain_path(np.zeros((12, 22)), 10, (0, 0), (10, 20))
        self.assertAlmostEqual(p["metres"], 10 * 10 * math.hypot(1, 2), places=3)

    def test_cells_longer_one_way_than_the_other_are_measured_as_such(self):
        along = t.terrain_path(np.zeros((3, 12)), (10, 20), (1, 1), (1, 10))
        down = t.terrain_path(np.zeros((12, 3)), (10, 20), (1, 1), (10, 1))
        self.assertAlmostEqual(along["metres"], 180)
        self.assertAlmostEqual(down["metres"], 90)

    def test_the_time_is_the_walking_time_of_the_steps(self):
        p = t.terrain_path(np.zeros((3, 12)), 100, (1, 1), (1, 11))
        self.assertAlmostEqual(p["hours"], t.tobler_hours(1000, 0), places=6)

    def test_start_and_goal_in_the_same_cell(self):
        p = t.terrain_path(np.zeros((3, 3)), 10, (1, 1), (1, 1))
        self.assertEqual((p["cells"], p["metres"]), ([(1, 1)], 0))

    def test_a_steep_ridge_is_gone_round_by_its_low_end(self):
        h = np.zeros((9, 21))
        h[0:8, 10] = 40  # a wall of ground 40 m high, open at the bottom row
        p = t.terrain_path(h, 10, (1, 2), (1, 18))
        self.assertIn((8, 10), p["cells"])

    def test_a_low_rise_is_simply_crossed(self):
        h = np.zeros((41, 21))
        h[0:40, 10] = 0.5
        p = t.terrain_path(h, 10, (1, 2), (1, 18))
        self.assertTrue(all(r <= 2 for r, c in p["cells"]))


class WetGround(unittest.TestCase):
    def test_ground_below_the_level_is_wet_and_so_is_ground_with_no_reading(self):
        h = np.array([[5.0, 2.9, np.nan], [3.0, -1.0, 12.0]])
        self.assertEqual(t.wet_mask(h, 3.0).tolist(), [[False, True, True], [False, True, False]])

    def test_the_path_makes_for_the_one_dry_way_across(self):
        h = np.zeros((9, 30))
        wet = np.zeros(h.shape, bool)
        wet[3:6, :] = True
        wet[3:6, 25] = False  # a causeway
        p = t.terrain_path(h, 10, (0, 2), (8, 2), wet=wet, wet_slow=50)
        self.assertTrue({(3, 25), (4, 25), (5, 25)} <= set(p["cells"]))
        self.assertEqual(p["wet_metres"], 0)

    def test_wet_ground_slows_but_does_not_stop(self):
        h = np.zeros((9, 9))
        wet = np.zeros(h.shape, bool)
        wet[4, :] = True
        p = t.terrain_path(h, 10, (0, 4), (8, 4), wet=wet, wet_slow=10)
        self.assertEqual(sum(wet[r, c] for r, c in p["cells"]), 1)
        self.assertGreater(p["wet_metres"], 0)
        self.assertAlmostEqual(p["metres"], 80)

    def test_a_wide_marsh_is_crossed_where_it_is_narrowest(self):
        h = np.zeros((12, 40))
        wet = np.zeros(h.shape, bool)
        wet[2:10, :] = True
        wet[2:10, 30] = True
        wet[2:5, 28:33] = False
        wet[7:10, 28:33] = False  # the marsh is 2 cells wide here and 8 everywhere else
        p = t.terrain_path(h, 10, (0, 5), (11, 5), wet=wet, wet_slow=10)
        self.assertTrue(all(28 <= c <= 32 for r, c in p["cells"] if wet[r, c]))

    def test_a_slanting_step_cannot_jump_a_ditch(self):
        h = np.zeros((5, 9))
        wet = np.zeros(h.shape, bool)
        wet[2, :] = True
        p = t.terrain_path(h, 10, (0, 0), (4, 8), wet=wet, wet_slow=10)
        self.assertGreater(p["wet_metres"], 0)

    def test_no_reading_is_flat_for_the_slope(self):
        h = np.zeros((3, 9))
        h[:, 4] = np.nan
        p = t.terrain_path(h, 10, (1, 0), (1, 8), wet=t.wet_mask(h, -5), wet_slow=2)
        self.assertEqual(len(p["cells"]), 9)
        self.assertTrue(math.isfinite(p["hours"]))


class GroundWindows(unittest.TestCase):
    def setUp(self):
        self.w = t.Window.around([(1.05, 51.95), (1.07, 51.99)], margin_m=1000)

    def test_the_window_holds_the_places_and_the_margin(self):
        lon0, lat0, lon1, lat1 = self.w.lonlat_box()
        self.assertLess(lon0, 1.05 - 0.01)
        self.assertGreater(lat1, 51.99 + 0.008)

    def test_a_grid_of_ten_metres_has_cells_of_ten_true_metres(self):
        w = self.w.grid(10)
        lon0, lat0, lon1, lat1 = self.w.lonlat_box()
        self.assertAlmostEqual(w.cells_m[0], 10, delta=0.1)
        self.assertAlmostEqual(w.cells_m[1], 10, delta=0.1)
        self.assertAlmostEqual((lat1 - lat0) * 111250 / w.shape[0], 10, delta=0.1)  # true metres, not map metres
        self.assertAlmostEqual((lon1 - lon0) * 111320 * math.cos(math.radians(51.97)) / w.shape[1], 10, delta=0.1)

    def test_a_place_goes_to_a_cell_and_back_within_one_cell(self):
        w = self.w.grid(10)
        r, c = w.cell(1.06, 51.97)
        lon, lat = w.lonlat(r, c)
        self.assertLess(abs(lon - 1.06) * 68500, 10)
        self.assertLess(abs(lat - 51.97) * 111200, 10)

    def test_north_is_at_the_top(self):
        w = self.w.grid(10)
        self.assertLess(w.cell(1.06, 51.99)[0], w.cell(1.06, 51.95)[0])

    def test_the_window_is_read_from_the_image_the_survey_sends_not_from_what_was_asked(self):
        # the placing written inside a height image: map metres per cell and the map position of its top left corner
        placing = (17.38473012054939, 0.0, 0.0, 111481.7277220624, 0.0, -16.61376725042831, 0.0, 6805268.33546768, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0)
        w = t.Window.of_image(placing, (1173, 661))
        self.assertAlmostEqual(w.x0, 111481.7277, places=3)
        self.assertAlmostEqual(w.x1, 111481.7277 + 661 * 17.38473012, places=3)
        self.assertAlmostEqual(w.y1, 6805268.3355, places=3)
        self.assertAlmostEqual(w.y0, 6805268.3355 - 1173 * 16.61376725, places=3)
        self.assertAlmostEqual(w.cells_m[0], 10.23, delta=0.03)  # north to south
        self.assertAlmostEqual(w.cells_m[1], 10.73, delta=0.03)  # west to east

    def test_an_image_turned_on_the_map_is_refused(self):
        with self.assertRaises(ValueError):
            t.Window.of_image((17.0, 0.4, 0.0, 111481.0, 0.4, -17.0, 0.0, 6805268.0, 0, 0, 0, 0, 0, 0, 0, 1), (10, 10))


class ShadedRelief(unittest.TestCase):
    def test_flat_ground_is_one_even_grey(self):
        img = t.relief(np.full((6, 6), 12.0), (10, 10))
        self.assertEqual(img.shape, (6, 6, 4))
        self.assertEqual(len(np.unique(img[..., 0])), 1)
        self.assertTrue((img[..., 3] == 255).all())

    def test_a_slope_facing_the_north_west_light_is_brighter_than_one_facing_away(self):
        r, c = np.mgrid[0:20, 0:20]
        facing_nw = (r + c) * 1.0   # ground rising to the south east, so it faces north west
        facing_se = -(r + c) * 1.0
        self.assertGreater(t.relief(facing_nw, (10, 10))[10, 10, 0], t.relief(facing_se, (10, 10))[10, 10, 0])

    def test_ground_with_no_reading_is_left_clear(self):
        h = np.zeros((5, 5))
        h[2, 2] = np.nan
        img = t.relief(h, (10, 10))
        self.assertEqual(img[2, 2, 3], 0)
        self.assertEqual(img[0, 0, 3], 255)

    def test_wet_ground_is_tinted_blue(self):
        h = np.zeros((5, 5))
        wet = np.zeros((5, 5), bool)
        wet[1, 1] = True
        img = t.relief(h, (10, 10), wet=wet)
        self.assertGreater(int(img[1, 1, 2]) - int(img[1, 1, 0]), 20)
        self.assertEqual(img[3, 3, 0], img[3, 3, 2])


if __name__ == "__main__":
    unittest.main()
