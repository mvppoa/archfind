"""Tests for tools/mar.py: the sea as a ship meets it, the way over the water, the hours, the daylight.
Run: .venv\\Scripts\\python.exe -m unittest discover -s tests -v
"""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import mar as m
from dias import day_no
from trilha import miles

# A toy Channel: England is everything from 51.0 north, France everything from 50.0 south, sea between (60 nautical miles).
channel = lambda p: p[1] >= 51.0 or p[1] <= 50.0
# The same with a headland 0.3 degrees wide that runs from England down to 50.4, so a ship must round it.
HEAD = lambda p: channel(p) or (-0.15 <= p[0] <= 0.15 and p[1] >= 50.4)
# Two lakes with land between them and all round.
lakes = lambda p: not ((0.0 < p[0] < 0.3 or 0.6 < p[0] < 0.9) and 50.4 < p[1] < 50.6)
PEVENSEY_BAY = [(0.2, 50.95), (0.6, 50.95), (0.6, 51.2), (0.2, 51.2)]       # a ring north of the toy coast: land today
SANDBANK = [(-0.9, 50.4), (-0.7, 50.4), (-0.7, 50.6), (-0.9, 50.6)]         # a ring in mid-channel: water today


def all_wet(sea, coords, skip_ends=0.0, step=0.5):
    """Whether a line keeps to the water, sampled every half nautical mile, leaving out so many miles at each end."""
    for p, q in zip(coords, coords[1:]):
        n = max(1, int(m.nm([p, q]) / step))
        for i in range(n + 1):
            x = (p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n)
            if min(m.nm([x, coords[0]]), m.nm([x, coords[-1]])) >= skip_ends and not sea.wet_at(x):
                return False
    return True


class NauticalMiles(unittest.TestCase):
    def test_a_degree_of_latitude_is_sixty_nautical_miles(self):
        self.assertAlmostEqual(m.nm([(0, 50), (0, 51)]), 60.0, delta=0.1)

    def test_nautical_miles_are_statute_miles_times_a_fixed_figure(self):
        line = [(-1.0, 50.2), (0.3, 50.9), (1.2, 50.7)]
        self.assertAlmostEqual(m.nm(line), miles(line) * 1.609344 / 1.852, places=6)

    def test_a_line_of_one_point_has_no_length(self):
        self.assertEqual(m.nm([(0, 50)]), 0.0)


class WaterAndLand(unittest.TestCase):
    def test_mid_channel_is_wet(self):
        self.assertTrue(m.Water(channel).wet_at((0.0, 50.5)))

    def test_the_land_is_not_wet(self):
        sea = m.Water(channel)
        self.assertFalse(sea.wet_at((0.0, 51.3)))
        self.assertFalse(sea.wet_at((0.0, 49.7)))

    def test_a_haven_since_silted_up_is_water_then(self):
        self.assertFalse(m.Water(channel).wet_at((0.4, 51.1)))
        self.assertTrue(m.Water(channel, water_then=[PEVENSEY_BAY]).wet_at((0.4, 51.1)))

    def test_ground_since_lost_to_the_sea_is_land_then(self):
        self.assertTrue(m.Water(channel).wet_at((-0.8, 50.5)))
        self.assertFalse(m.Water(channel, land_then=[SANDBANK]).wet_at((-0.8, 50.5)))

    def test_off_gives_the_nautical_miles_to_the_nearest_land(self):
        sea = m.Water(channel, cell=2.0)
        self.assertAlmostEqual(sea.off((0.0, 50.5)), 30.0, delta=3.0)
        self.assertAlmostEqual(sea.off((0.0, 50.9)), 6.0, delta=3.0)

    def test_off_is_nothing_on_the_land(self):
        self.assertEqual(m.Water(channel).off((0.0, 51.3)), 0.0)

    def test_off_stops_looking_at_its_limit(self):
        self.assertEqual(m.Water(lambda p: False).off((0.0, 50.5), limit=40), 40)


class TheWayByWater(unittest.TestCase):
    def test_across_open_water_the_way_is_all_but_straight(self):
        a, b = (-0.5, 50.1), (0.5, 50.9)
        r = m.Water(channel).route(a, b)
        self.assertLessEqual(r["nm"], m.nm([a, b]) * 1.02)
        self.assertGreaterEqual(r["nm"], m.nm([a, b]) - 1e-6)

    def test_the_way_starts_and_ends_at_the_two_points(self):
        a, b = (-0.5, 50.1), (0.5, 50.9)
        r = m.Water(channel).route(a, b)
        self.assertEqual((tuple(r["coords"][0]), tuple(r["coords"][-1])), (a, b))

    def test_open_water_gives_a_few_long_courses_and_no_staircase(self):
        r = m.Water(channel).route((-0.5, 50.1), (0.5, 50.9))
        self.assertLessEqual(len(r["coords"]), 4)

    def test_the_way_rounds_a_headland(self):
        a, b = (-0.6, 50.8), (0.6, 50.8)                       # either side of the headland, which reaches down to 50.4
        r = m.Water(HEAD).route(a, b)
        self.assertGreater(r["nm"], m.nm([a, b]) * 1.3)
        self.assertLessEqual(min(c[1] for c in r["coords"]), 50.4)

    def test_the_way_never_crosses_the_land(self):
        sea = m.Water(HEAD)
        r = sea.route((-0.6, 50.8), (0.6, 50.8))
        self.assertTrue(all_wet(sea, r["coords"]))

    def test_a_port_on_the_land_is_joined_to_the_nearest_water(self):
        sea = m.Water(channel, cell=2.0)
        port = (0.0, 51.05)                                    # three nautical miles inland of the toy coast
        r = sea.route(port, (0.0, 50.2))                       # the grid row at 51.0 is land, so the nearest water is the row at 50.9667
        self.assertAlmostEqual(r["approach"][0], 5.0, delta=0.05)
        self.assertAlmostEqual(r["approach"][0], m.nm([port, r["coords"][1]]), places=6)
        self.assertEqual(r["approach"][1], 0.0)
        self.assertTrue(all_wet(sea, r["coords"], skip_ends=6.0))

    def test_the_miles_of_a_way_are_those_of_its_line_the_lines_of_approach_included(self):
        r = m.Water(channel, cell=2.0).route((0.0, 51.05), (0.3, 49.95))
        self.assertAlmostEqual(r["nm"], m.nm(r["coords"]), places=6)
        self.assertGreater(min(r["approach"]), 0.0)
        self.assertGreater(r["nm"], sum(r["approach"]) + 50)

    def test_a_port_is_joined_to_the_water_on_the_side_the_ship_is_going(self):
        sea = m.Water(HEAD)
        port = (-0.02, 50.7)                                   # on the headland, a little nearer its west shore than its east
        for goal in ((0.8, 50.7), (-0.8, 50.7)):
            r = sea.route(port, goal)
            self.assertLessEqual(r["nm"], m.nm([port, goal]) * 1.1, goal)

    def test_a_port_is_not_joined_to_water_far_beyond_the_nearest(self):
        sea = m.Water(HEAD)
        port = (-0.1, 50.7)                                    # 2 nautical miles from the west shore of the headland, 10 from the east
        r = sea.route(port, (0.8, 50.7))
        self.assertLess(r["approach"][0], 4.0)
        self.assertGreater(r["nm"], m.nm([port, (0.8, 50.7)]) * 1.3)

    def test_each_way_in_is_tried_by_itself_and_the_shortest_line_kept(self):
        slant = lambda p: p[1] >= 51.0 + 0.6 * p[0] or p[1] <= 50.0 - 0.3 * p[0]      # two coasts that run aslant of the grid
        a, b = (0.274, 51.188), (0.413, 49.821)                # all ways in searched at once give 82.76: the least before the line is pulled taut is not the least after
        self.assertLessEqual(m.Water(slant).route(a, b)["nm"], m.nm([a, b]) * 1.003)

    def test_the_way_is_as_long_one_way_as_the_other(self):
        sea = m.Water(HEAD)
        a, b = (0.397, 51.039), (-0.849, 50.372)               # round the headland: pulled taut from one end only it was 80.3 there and 78.4 back
        there, back = sea.route(a, b), sea.route(b, a)
        self.assertAlmostEqual(there["nm"], back["nm"], places=6)
        self.assertEqual(there["coords"], back["coords"][::-1])
        self.assertEqual(tuple(there["approach"]), tuple(back["approach"])[::-1])
        self.assertLessEqual(there["nm"], 78.5)

    def test_the_line_is_pulled_as_taut_as_its_points_allow(self):
        sea = m.Water(HEAD)
        r = sea.route((-0.6, 50.8), (0.6, 50.8))               # round the foot of the headland, which is 11.4 nautical miles wide
        foot = [(-0.6, 50.8), (-0.2, 50.37), (0.2, 50.37), (0.6, 50.8)]
        self.assertLessEqual(r["nm"], m.nm(foot) * 1.04)

    def test_a_way_cannot_slip_between_two_points_of_land(self):
        grid = m.Water(lambda p: False)

        def wall(p):                                           # a square of sea shut in by land, cut in two by a wall one grid point thick from corner to corner
            i, j = grid.cell_of(p)
            if not (0 <= i <= 12 and 1512 <= j <= 1524):
                return True
            return i == j - 1512 and m.nm([p, grid.at((i, j))]) < 0.3

        with self.assertRaisesRegex(ValueError, "no way by water"):
            m.Water(wall).route(grid.at((2, 1522)), grid.at((10, 1514)))

    def test_a_point_in_a_pool_cut_off_from_the_sea_is_joined_by_a_line_of_approach(self):
        pool = lambda p: channel(p) and not (abs(p[0] - 0.0105) < 0.004 and abs(p[1] - 51.2105) < 0.004)
        r = m.Water(pool).route((0.0105, 51.2105), (0.0, 50.2))
        self.assertAlmostEqual(r["approach"][0], 14.6, delta=0.3)

    def test_the_points_of_the_grid_are_two_nautical_miles_apart_each_way(self):
        sea = m.Water(channel, cell=2.0, lat=50.5)
        self.assertAlmostEqual(m.nm([sea.at((0, 1515)), sea.at((1, 1515))]), 2.0, delta=0.01)
        self.assertAlmostEqual(m.nm([sea.at((0, 1515)), sea.at((0, 1516))]), 2.0, delta=0.01)

    def test_no_way_by_water_from_one_lake_to_another(self):
        with self.assertRaisesRegex(ValueError, "no way by water"):
            m.Water(lakes, cell=1.0).route((0.15, 50.5), (0.75, 50.5))

    def test_a_point_too_far_inland_has_no_water_near(self):
        with self.assertRaisesRegex(ValueError, "no water within"):
            m.Water(channel).route((0.0, 52.5), (0.0, 50.5), approach=10)

    def test_the_way_goes_through_water_that_was_there_then(self):
        sea = m.Water(channel, water_then=[PEVENSEY_BAY])
        r = sea.route((0.4, 51.15), (0.4, 50.3))               # the first point is inside the old bay
        self.assertEqual(r["approach"][0], 0.0)


class Courses(unittest.TestCase):
    def test_the_points_of_the_compass(self):
        self.assertEqual([m.compass(d) for d in (0, 22, 23, 90, 180, 225, 270, 315, 359)],
                         ["north", "north", "north-east", "east", "south", "south-west", "west", "north-west", "north"])

    def test_a_bearing_due_north_and_due_east(self):
        self.assertAlmostEqual(m.bearing((0, 50), (0, 51)), 0.0, delta=0.5)
        self.assertAlmostEqual(m.bearing((0, 50), (1, 50)), 90.0, delta=1.0)

    def test_a_bearing_allows_for_the_narrowing_of_the_degrees_of_longitude(self):
        self.assertAlmostEqual(m.bearing((0, 50), (1, 51)), 32.1, delta=0.5)      # a degree each way is not north-east at this latitude

    def test_a_scrap_at_the_start_is_folded_into_the_course_after_it(self):
        line = [(0, 50.0), (0.05, 50.0), (0.05, 50.5)]
        cs = m.courses(line, least=3.0)
        self.assertEqual([c["point"] for c in cs], ["north"])
        self.assertAlmostEqual(cs[0]["nm"], m.nm(line), places=6)
        self.assertEqual(cs[0]["coords"], [list(p) for p in line])

    def test_a_line_north_then_east_is_two_courses(self):
        cs = m.courses([(0, 50.0), (0, 50.5), (0.8, 50.5)])
        self.assertEqual([c["point"] for c in cs], ["north", "east"])
        self.assertAlmostEqual(cs[0]["nm"], 30.0, delta=0.1)

    def test_steps_on_the_same_point_of_the_compass_are_one_course(self):
        cs = m.courses([(0, 50.0), (0.01, 50.2), (0, 50.5)])
        self.assertEqual(len(cs), 1)
        self.assertAlmostEqual(cs[0]["nm"], m.nm([(0, 50.0), (0.01, 50.2), (0, 50.5)]), places=6)

    def test_a_scrap_of_a_course_is_folded_into_its_neighbour(self):
        cs = m.courses([(0, 50.0), (0, 50.5), (0.02, 50.5), (0.02, 50.9)], least=3.0)
        self.assertEqual([c["point"] for c in cs], ["north"])

    def test_the_courses_keep_every_mile(self):
        line = [(0, 50.0), (0, 50.5), (0.8, 50.5), (0.9, 50.9)]
        self.assertAlmostEqual(sum(c["nm"] for c in m.courses(line)), m.nm(line), places=6)


class CoursesInWords(unittest.TestCase):
    def test_the_courses_in_words_add_up_to_the_whole_way(self):
        runs = [dict(point="north-west", nm=4.4), dict(point="north", nm=32.4), dict(point="west", nm=4.1)]      # 40.9 in all; rounded one by one they would come to 40
        self.assertEqual(m.courses_words(runs), "north-west for 4, then north for 33, then west for 4 sea miles")

    def test_one_course_in_words(self):
        self.assertEqual(m.courses_words([dict(point="north", nm=22.6)]), "north for 23 sea miles")

    def test_no_courses_no_words(self):
        self.assertEqual(m.courses_words([]), "")

    def test_the_whole_sea_miles_of_each_course_are_those_of_the_words(self):
        runs = [dict(point="north-west", nm=4.4), dict(point="north", nm=32.4), dict(point="west", nm=4.1)]
        self.assertEqual(m.courses_told(runs), [4, 33, 4])
        self.assertEqual(m.courses_told([]), [])


class Hours(unittest.TestCase):
    def test_sixty_miles_at_five_knots_is_twelve_hours(self):
        self.assertEqual(m.hours(60, 5), 12.0)

    def test_a_ship_with_no_speed_goes_nowhere(self):
        with self.assertRaises(ValueError):
            m.hours(60, 0)

    def test_hours_in_words(self):
        self.assertEqual([m.hours_text(h) for h in (0.4, 1.0, 11.6, 30.2, 47.9)],
                         ["under an hour", "about 1 hour", "about 12 hours", "about 30 hours", "about 48 hours"])

    def test_half_an_hour_goes_up_as_the_page_script_rounds_it(self):
        # the trail screen rounds the same hours with Math.round, which takes a half up; the words must not say one hour less
        self.assertEqual([m.hours_text(h) for h in (22.5, 23.5, 15.5)], ["about 23 hours", "about 24 hours", "about 16 hours"])

    def test_more_than_two_days_is_told_in_days_and_nights(self):
        self.assertEqual(m.hours_text(60), "about 2 and a half days, sailing day and night")
        self.assertEqual(m.hours_text(96), "about 4 days, sailing day and night")

    def test_a_passage_under_sail_and_under_oars(self):
        p = m.passage(60, dict(sail=[4, 6], oars=[2, 3]))
        self.assertEqual((p["sail"], p["oars"]), ((10.0, 15.0), (20.0, 30.0)))

    def test_a_ship_that_is_not_rowed_has_no_hours_under_oars(self):
        self.assertIsNone(m.passage(60, dict(sail=[4, 6]))["oars"])


class Daylight(unittest.TestCase):
    def test_the_old_calendar_ran_behind_the_sun(self):
        self.assertEqual([m.calendar_slip(y) for y in (-54, 43, 878, 1066, 1582)], [-2, -2, 4, 6, 10])

    def test_the_slip_grows_only_when_the_old_leap_day_of_a_hundredth_year_has_passed(self):
        self.assertEqual([m.calendar_slip(900, 1), m.calendar_slip(900, 3)], [4, 5])
        self.assertEqual([m.calendar_slip(1100, 2), m.calendar_slip(1100, 3)], [6, 7])
        self.assertEqual([m.calendar_slip(1066, 1), m.calendar_slip(1066, 12)], [6, 6])

    def test_daylight_in_january_of_a_hundredth_year_uses_the_slip_before_the_leap_day(self):
        self.assertAlmostEqual(m.daylight(51.0, day_no(1100, 1, 15)), m.sun_hours(51.0, 15 + 6), places=6)

    def test_about_eleven_and_a_half_hours_of_day_when_william_sailed(self):
        self.assertAlmostEqual(m.daylight(50.5, day_no(1066, 9, 28)), 11.5, delta=0.3)

    def test_a_long_day_at_midsummer(self):
        self.assertAlmostEqual(m.daylight(51.0, day_no(878, 6, 16)), 16.5, delta=0.3)

    def test_a_short_day_at_midwinter(self):
        self.assertAlmostEqual(m.daylight(51.0, day_no(1066, 12, 15)), 8.0, delta=0.3)

    def test_day_and_night_are_equal_at_the_equinox(self):
        self.assertAlmostEqual(m.daylight(51.0, day_no(1066, 3, 15)), 12.1, delta=0.3)

    def test_by_day_alone_tells_whether_a_passage_fits_the_daylight(self):
        self.assertTrue(m.by_day(8.0, 50.5, day_no(1066, 9, 28)))
        self.assertFalse(m.by_day(13.0, 50.5, day_no(1066, 9, 28)))


if __name__ == "__main__":
    unittest.main()
