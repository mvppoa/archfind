"""Tests for tools/eras.py: old measures of length in sea miles, the unequal hours and watches of the old day,
the time a text gives a crossing, and the pace that time needs.
Run: .venv\\Scripts\\python.exe -m unittest discover -s tests -v
"""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import eras as e
import mar as m
from dias import day_no

UNITS = {"roman_mile_m": 1480.0, "stadia_per_roman_mile": 8}


class Lengths(unittest.TestCase):
    def test_roman_miles_become_sea_miles(self):
        self.assertAlmostEqual(e.to_nm(30, "roman miles", UNITS), 30 * 1480 / 1852, places=6)

    def test_stadia_go_eight_to_the_roman_mile(self):
        self.assertAlmostEqual(e.to_nm(450, "stadia", UNITS), 450 / 8 * 1480 / 1852, places=6)

    def test_the_caller_sets_the_length_of_the_roman_mile(self):
        self.assertAlmostEqual(e.to_nm(10, "roman miles", {"roman_mile_m": 1500.0, "stadia_per_roman_mile": 8}), 15000 / 1852, places=6)

    def test_statute_miles_become_sea_miles(self):
        self.assertAlmostEqual(e.to_nm(91, "miles", UNITS), 91 * 1.609344 / 1.852, places=6)

    def test_sea_miles_stay_as_they_are(self):
        self.assertEqual(e.to_nm(62.7, "sea miles", UNITS), 62.7)

    def test_an_unknown_measure_is_refused(self):
        with self.assertRaises(ValueError):
            e.to_nm(3, "leagues", UNITS)


class Clock(unittest.TestCase):
    """Hours after sunset, as (earliest, latest). The night has four watches and the day twelve hours, whatever their length."""

    def test_sunset_is_where_the_count_starts(self):
        self.assertEqual(e.clock("sunset", 12), (0.0, 0.0))

    def test_the_third_watch_at_the_equinox_runs_from_six_to_nine_hours_after_sunset(self):
        self.assertEqual(e.clock("watch 3", 12), (6.0, 9.0))

    def test_a_watch_is_longer_on_a_winter_night(self):
        self.assertEqual(e.clock("watch 1", 8), (0.0, 4.0))

    def test_midnight_is_the_middle_of_the_night(self):
        self.assertEqual(e.clock("midnight", 14), (5.0, 5.0))

    def test_sunrise_ends_the_night(self):
        self.assertEqual(e.clock("sunrise", 14), (10.0, 10.0))

    def test_the_fourth_hour_of_the_day_at_the_equinox(self):
        self.assertEqual(e.clock("hour 4", 12), (15.0, 16.0))

    def test_an_hour_of_the_day_is_longer_in_summer(self):
        self.assertEqual(e.clock("hour 3", 18), (9.0, 10.5))

    def test_midday_is_the_middle_of_the_day(self):
        self.assertEqual(e.clock("midday", 16), (16.0, 16.0))

    def test_morning_runs_from_sunrise_to_midday(self):
        self.assertEqual(e.clock("morning", 8), (16.0, 20.0))

    def test_the_start_of_a_watch_is_one_moment(self):
        self.assertEqual(e.clock("watch 2 start", 12), (3.0, 3.0))

    def test_a_watch_beyond_the_fourth_is_refused(self):
        with self.assertRaises(ValueError):
            e.clock("watch 5", 12)

    def test_an_hour_beyond_the_twelfth_is_refused(self):
        with self.assertRaises(ValueError):
            e.clock("hour 13", 12)

    def test_a_word_it_does_not_know_is_refused(self):
        with self.assertRaises(ValueError):
            e.clock("teatime", 12)


class AtSea(unittest.TestCase):
    def test_the_least_and_the_most_hours_between_two_marks(self):
        self.assertEqual(e.at_sea("watch 3", "hour 4", 12), (6.0, 10.0))        # leaves by 9, in by 15 at the soonest; leaves at 6, in by 16 at the latest

    def test_two_sharp_marks_give_one_figure(self):
        self.assertEqual(e.at_sea("sunset", "midday", 16), (16.0, 16.0))

    def test_an_end_that_comes_before_the_start_is_refused(self):
        with self.assertRaises(ValueError):
            e.at_sea("hour 4", "sunset", 12)

    def test_marks_that_touch_may_give_no_time_at_the_least(self):
        self.assertEqual(e.at_sea("watch 4", "sunrise", 12), (0.0, 3.0))

    def test_marks_that_overlap_cannot_give_less_than_no_time(self):
        self.assertEqual(e.at_sea("morning", "hour 3", 12), (0.0, 3.0))       # the morning runs to midday, the third hour ends before it

    def test_an_end_at_the_very_moment_of_the_start_is_refused(self):
        for start, end in (("sunrise", "sunrise"), ("midnight", "watch 2"), ("watch 2 start", "watch 1")):
            with self.assertRaises(ValueError, msg=(start, end)):
                e.at_sea(start, end, 12)


class Pace(unittest.TestCase):
    def test_the_slowest_and_fastest_pace_a_span_of_hours_needs(self):
        self.assertEqual(e.knots(24.0, (6.0, 10.0)), (2.4, 4.0))

    def test_one_figure_when_the_hours_are_one_figure(self):
        self.assertEqual(e.knots(32.0, (16.0, 16.0)), (2.0, 2.0))

    def test_no_pace_can_be_reckoned_from_no_time(self):
        self.assertEqual(e.knots(24.0, (0.0, 3.0)), (8.0, None))

    def test_a_span_of_no_hours_at_all_is_refused(self):
        with self.assertRaisesRegex(ValueError, "no time"):
            e.knots(30.0, (0.0, 0.0))


class Words(unittest.TestCase):
    def test_a_span_of_hours_in_words(self):
        self.assertEqual(e.hours_words((6.2, 9.8)), "6 to 10 hours")

    def test_one_figure_of_hours_in_words(self):
        self.assertEqual(e.hours_words((15.9, 16.1)), "about 16 hours")

    def test_a_span_of_knots_in_words(self):
        self.assertEqual(e.knots_words((2.44, 4.0)), "2.4 to 4 knots")

    def test_one_figure_of_knots_in_words(self):
        self.assertEqual(e.knots_words((2.0, 2.04)), "about 2 knots")

    def test_knots_with_no_upper_limit_in_words(self):
        self.assertEqual(e.knots_words((8.0, None)), "8 knots or more")

    def test_one_knot_is_not_plural(self):
        self.assertEqual(e.knots_words((1.0, None)), "1 knot or more")

    def test_less_than_half_an_hour_is_not_told_as_no_hours(self):
        self.assertEqual(e.hours_words((0.3, 0.4)), "under an hour")

    def test_a_span_that_starts_at_nothing_is_told_as_up_to_its_end(self):
        self.assertEqual(e.hours_words((0.2, 3.0)), "up to 3 hours")


class Against(unittest.TestCase):
    def test_the_text_agrees_when_within_a_fifth_of_the_way_drawn(self):
        self.assertEqual(e.against(24.0, 27.0)[0], "agrees")

    def test_the_text_is_shorter(self):
        self.assertEqual(e.against(24.0, 45.0)[0], "shorter")

    def test_the_text_is_longer(self):
        self.assertEqual(e.against(79.0, 62.7)[0], "longer")

    def test_the_share_is_given_to_two_places(self):
        self.assertEqual(e.against(24.0, 30.0)[1], 0.8)

    def test_a_fifth_out_either_way_still_agrees(self):
        self.assertEqual([e.against(x, 100.0)[0] for x in (80.0, 120.0)], ["agrees", "agrees"])

    def test_a_shade_more_than_a_fifth_out_does_not_agree_though_its_share_rounds_to_a_fifth(self):
        self.assertEqual([e.against(x, 100.0) for x in (79.5, 120.4)], [("shorter", 0.8), ("longer", 1.2)])
        self.assertEqual([e.against(x, 100.0)[0] for x in (79.0, 121.0)], ["shorter", "longer"])

    def test_a_way_of_no_length_cannot_be_set_against_a_text(self):
        with self.assertRaisesRegex(ValueError, "no length"):
            e.against(24.0, 0.0)


class Sun(unittest.TestCase):
    def test_day_and_night_are_equal_near_the_spring_equinox(self):
        self.assertAlmostEqual(m.sun_hours(51.0, 80), 12.2, delta=0.3)

    def test_the_longest_day_in_the_strait(self):
        self.assertAlmostEqual(m.sun_hours(51.0, 172), 16.5, delta=0.3)

    def test_daylight_of_an_old_calendar_day_is_the_sun_of_that_day_of_the_suns_year(self):
        d = day_no(1066, 9, 27)                                 # 27 September of the old calendar was 3 October by the sun: day 276
        self.assertAlmostEqual(m.daylight(50.5, d), m.sun_hours(50.5, 276), places=6)


if __name__ == "__main__":
    unittest.main()
