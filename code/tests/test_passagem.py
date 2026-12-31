"""Tests for tools/passagem.py: the words and figures that William's trail and the sea page must tell in the same way.
Run: python -I -X utf8 -B -m unittest discover -s tests -p "test_passagem.py"
"""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import dias, mar
import passagem as p

X1066 = dict(start="sunset", end="hour 3", date="1066-09-27", lat=50.5)
X1067 = dict(start="watch 1", end="morning", date="1067-12-06", lat=50.5)


class ALabelInTheMiddleOfASentence(unittest.TestCase):
    def test_a_label_that_begins_with_the_article_loses_its_capital(self):
        self.assertEqual(p.mid("The mouth of the Dive"), "the mouth of the Dive")

    def test_a_name_keeps_its_capital(self):
        self.assertEqual(p.mid("Pevensey"), "Pevensey")
        self.assertEqual(p.mid("Theobald's hall"), "Theobald's hall")


class TheGapBetweenTwoRecords(unittest.TestCase):
    def test_a_close_gap_is_told_in_days_as_a_limit(self):
        self.assertEqual(p.gap_words(1, 49), "at most 1 day")
        self.assertEqual(p.gap_words(49, 49), "at most 49 days")

    def test_a_longer_gap_is_told_in_round_months_and_never_as_a_limit(self):
        # 167 days are 5.5 months: "up to 5 months" would be less than the days that can lie between
        self.assertEqual(p.gap_words(167, 49), "about 5 months")
        self.assertEqual(p.gap_words(61, 49), "about 2 months")
        self.assertEqual(p.gap_words(30, 20), "about 1 month")

    def test_a_gap_of_years(self):
        self.assertEqual(p.gap_words(549, 49), "about 18 months")
        self.assertEqual(p.gap_words(550, 49), "about 2 years")
        self.assertEqual(p.gap_words(365, 49), "about 12 months")
        self.assertEqual(p.gap_words(4000, 49), "about 11 years")


class TheHoursBetweenTwoMarksOfTime(unittest.TestCase):
    def test_the_sun_is_taken_from_the_day_of_the_old_calendar(self):
        t = p.told_hours(X1066)
        self.assertEqual(t["sun"], round(mar.daylight(50.5, dias.day_no(1066, 9, 27)), 1))

    def test_the_sun_can_be_given_by_the_day_of_the_year(self):
        t = p.told_hours(dict(start="watch 3", end="hour 4", sun_day=235, lat=51.0))
        self.assertEqual(t["sun"], round(mar.sun_hours(51.0, 235), 1))

    def test_the_hours_are_kept_to_one_decimal_least_first(self):
        t = p.told_hours(X1066)
        lo, hi = t["hours"]
        self.assertEqual((lo, hi), (round(lo, 1), round(hi, 1)))
        self.assertTrue(13.5 < lo < hi < 15.6, t)

    def test_an_unknown_mark_is_an_error_and_not_a_guess(self):
        with self.assertRaises(ValueError):
            p.told_hours(dict(X1066, end="cockcrow"))

    def test_an_end_before_the_start_is_an_error(self):
        with self.assertRaises(ValueError):
            p.told_hours(dict(X1066, start="midday", end="sunset"))


class ThePaceTheHoursNeed(unittest.TestCase):
    def test_the_pace_is_reckoned_from_the_hours_as_they_are_told(self):
        # the reader who divides the sea miles shown by the hours shown must get the knots shown
        hours = p.told_hours(X1066)["hours"]
        slow, fast = p.pace(62.5, hours)
        self.assertEqual(slow, round(62.5 / hours[1], 1))
        self.assertEqual(fast, round(62.5 / hours[0], 1))

    def test_no_fastest_pace_when_the_hours_may_be_none_at_all(self):
        self.assertEqual(p.pace(30.0, [0.0, 6.0]), [5.0, None])

    def test_no_pace_from_no_time(self):
        with self.assertRaises(ValueError):
            p.pace(30.0, [0.0, 0.0])

    def test_the_middle_of_a_span(self):
        self.assertEqual(p.middle([4.1, 4.4]), 4.25)
        self.assertIsNone(p.middle([5.0, None]))

    def test_the_pace_taken_is_the_mean_of_the_middles_to_the_nearest_half_knot(self):
        self.assertEqual(p.mean_pace([[4.1, 4.4], [3.1, 5.1]]), 4.0)
        self.assertEqual(p.mean_pace([[4.4, 4.6], [4.4, 4.8]]), 4.5)

    def test_no_mean_from_nothing_or_from_a_span_with_no_upper_end(self):
        with self.assertRaises(ValueError):
            p.mean_pace([])
        with self.assertRaises(ValueError):
            p.mean_pace([[4.1, 4.4], [5.0, None]])


class HoursInWords(unittest.TestCase):
    def test_a_span(self):
        self.assertEqual(p.hours_told([14.1, 15.1]), "14.1 to 15.1 hours")

    def test_whole_hours_drop_the_decimal(self):
        self.assertEqual(p.hours_told([12.0, 20.0]), "12 to 20 hours")

    def test_one_figure(self):
        self.assertEqual(p.hours_told([12.4, 12.4]), "about 12.4 hours")
        self.assertEqual(p.hours_told([1.0, 1.0]), "about 1 hour")

    def test_a_span_that_starts_at_nothing(self):
        self.assertEqual(p.hours_told([0.0, 3.2]), "up to 3.2 hours")


class MarksOfTimeInWords(unittest.TestCase):
    def test_the_marks_have_words(self):
        self.assertEqual(p.mark_words("hour 3"), "the third hour of the day")
        self.assertEqual(p.mark_words("watch 1"), "the first watch of the night")
        self.assertEqual(p.mark_words("sunrise"), "daybreak")

    def test_every_hour_and_watch_the_reckoning_knows_has_words(self):
        for k in [f"hour {i}" for i in range(1, 13)] + [f"watch {i}" for i in range(1, 5)] + ["watch 2 start", "sunset", "midnight", "sunrise", "midday", "morning"]:
            self.assertTrue(p.mark_words(k), k)

    def test_an_unknown_mark_has_none(self):
        self.assertIsNone(p.mark_words("cockcrow"))

    def test_the_span_in_a_sentence(self):
        t = p.told_hours(X1067)
        self.assertEqual(p.span_words(X1067, t), f"From the first watch of the night to the morning is {p.hours_told(t['hours'])} when the sun is up for {t['sun']} hours")


class TheStraightApproachToAMarker(unittest.TestCase):
    def test_a_long_approach_is_told(self):
        self.assertEqual(p.approach_note(6.24, "The mouth of the Dive"), "The 6.2 sea miles nearest the marker of the mouth of the Dive are a straight line to open water, not a way worked out.")

    def test_a_short_one_is_not(self):
        self.assertEqual(p.approach_note(3.9, "Pevensey"), "")


if __name__ == "__main__":
    unittest.main()
