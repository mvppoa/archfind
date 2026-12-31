"""Tests for tools/dias.py: days in the old calendar, an earliest and latest day for a record,
the calendars that fit a run of records, and where he may have been on one day.
Run: .venv\\Scripts\\python.exe -m unittest discover -s tests -v
"""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import dias as d
import trilha as t

N = d.day_no
MUSTER = N(878, 5, 4)      # first day of the seventh week after Easter 878


class OldCalendar(unittest.TestCase):
    def test_a_day_number_turns_back_into_its_date(self):
        for date in [(849, 1, 1), (871, 4, 15), (876, 2, 29), (878, 3, 23), (899, 10, 26), (900, 12, 31)]:
            self.assertEqual(d.date_of(N(*date)), date)

    def test_easter_day_878_is_a_sunday(self):
        self.assertEqual(d.weekday(N(878, 3, 23)), "Sunday")

    def test_easter_day_871_is_a_sunday(self):
        self.assertEqual(d.weekday(N(871, 4, 15)), "Sunday")

    def test_every_fourth_year_has_a_29_february(self):
        self.assertEqual(N(876, 3, 1) - N(876, 2, 28), 2)
        self.assertEqual(N(877, 3, 1) - N(877, 2, 28), 1)

    def test_counts_days_as_the_easter_reckoning_does(self):
        self.assertEqual(d.date_of(MUSTER + 37), t.add_days((878, 5, 4), 37))

    def test_iso_of_a_day_number(self):
        self.assertEqual(d.iso(N(878, 5, 6)), "0878-05-06")

    def test_a_day_in_words(self):
        self.assertEqual(d.words(N(878, 5, 6)), "6 May 878")


class SpanOfADate(unittest.TestCase):
    def test_a_full_date_is_one_day(self):
        self.assertEqual(d.span("0871-04-15"), (N(871, 4, 15), N(871, 4, 15)))

    def test_a_year_runs_from_its_first_day_to_its_last(self):
        self.assertEqual(d.span("0871"), (N(871, 1, 1), N(871, 12, 31)))

    def test_two_dates_give_a_span(self):
        self.assertEqual(d.span("0865", "0871-04-15"), (N(865, 1, 1), N(871, 4, 15)))

    def test_a_span_in_words_one_day(self):
        self.assertEqual(d.span_words(N(871, 1, 5), N(871, 1, 5)), "5 January 871")

    def test_a_span_in_words_within_a_month(self):
        self.assertEqual(d.span_words(N(878, 5, 4), N(878, 5, 10)), "4 to 10 May 878")

    def test_a_span_in_words_a_whole_year(self):
        self.assertEqual(d.span_words(N(868, 1, 1), N(868, 12, 31)), "some day in 868")

    def test_a_span_in_words_across_years(self):
        self.assertEqual(d.span_words(N(865, 1, 1), N(871, 4, 15)), "1 January 865 to 15 April 871")


class Tighten(unittest.TestCase):
    """A text that ties two records ('within one night') narrows the days each can fall on."""

    def test_one_night_after_a_week_is_a_week_shifted_by_a_day(self):
        s = d.tighten(dict(egbert=(MUSTER, MUSTER + 6), iglea=d.span("0878")), [("egbert", "iglea", 1, 1)])
        self.assertEqual(s["iglea"], (MUSTER + 1, MUSTER + 7))

    def test_a_tie_also_narrows_the_earlier_record(self):
        s = d.tighten(dict(a=d.span("0871"), b=(N(871, 1, 9), N(871, 1, 9))), [("a", "b", 3, 5)])
        self.assertEqual(s["a"], (N(871, 1, 4), N(871, 1, 6)))

    def test_ties_carry_along_a_run_of_records(self):
        s = d.tighten(dict(a=(MUSTER, MUSTER + 6), b=d.span("0878"), c=d.span("0878")), [("b", "c", 1, 1), ("a", "b", 1, 1)])
        self.assertEqual(s["c"], (MUSTER + 2, MUSTER + 8))

    def test_dates_that_cannot_both_hold_are_refused(self):
        with self.assertRaises(ValueError):
            d.tighten(dict(a=(10, 10), b=(30, 30)), [("a", "b", 1, 5)])

    def test_records_with_no_tie_are_left_alone(self):
        self.assertEqual(d.tighten(dict(a=(1, 9)), []), dict(a=(1, 9)))


# the campaign of 878 as the texts tie it: the muster in a week of seven days, the camp one night after, the battle one more,
# the pursuit to the fortress the same day and fourteen days before it
C878 = [dict(id="athelney", lo=N(878, 3, 23), hi=N(878, 3, 23), base=True),
        dict(id="egbert", lo=MUSTER, hi=MUSTER + 6, least=1),
        dict(id="iglea", lo=MUSTER + 1, hi=MUSTER + 7, least=1, most=1),
        dict(id="edington", lo=MUSTER + 2, hi=MUSTER + 8, least=1, most=1),
        dict(id="chippenham", lo=MUSTER + 2, hi=MUSTER + 8, least=0, most=0, stay=14)]
C871 = [dict(id="reading", lo=N(871, 1, 5), hi=N(871, 1, 5)), dict(id="ashdown", lo=N(871, 1, 8), hi=N(871, 1, 9), least=3, most=5)]


class Calendars(unittest.TestCase):
    """Every way of giving each record of a run one day, within its span and its ties, is one calendar."""

    def test_a_week_for_the_muster_gives_seven_calendars(self):
        self.assertEqual(d.calendars(C878), 7)

    def test_two_free_records_multiply(self):
        self.assertEqual(d.calendars(C871 + [dict(id="x", lo=N(871, 4, 15), hi=N(871, 4, 17))]), 6)

    def test_on_6_may_878_four_calendars_keep_him_at_athelney_or_riding(self):
        got = dict(d.shares(C878, N(878, 5, 6))[0])
        self.assertEqual(got[("base", "athelney", "egbert")], 4)

    def test_on_6_may_878_one_calendar_each_for_muster_camp_and_battle(self):
        got = dict(d.shares(C878, N(878, 5, 6))[0])
        self.assertEqual([got[("at", k)] for k in ("egbert", "iglea", "edington")], [1, 1, 1])

    def test_the_total_is_the_number_of_calendars(self):
        self.assertEqual(d.shares(C878, N(878, 5, 6))[1], 7)

    def test_a_stay_keeps_him_there_for_its_nights(self):
        got = dict(d.shares(C878, N(878, 5, 10))[0])
        self.assertEqual(got[("at", "chippenham")], 5)

    def test_after_the_last_stay_ends_he_is_past_the_run(self):
        got = dict(d.shares(C878, MUSTER + 2 + 15)[0])   # the earliest battle day and fourteen nights: that calendar's stay is over
        self.assertEqual(got[("after", "chippenham")], 1)

    def test_between_two_records_with_no_base(self):
        self.assertEqual(dict(d.shares(C871, N(871, 1, 6))[0]), {("between", "reading", "ashdown"): 2})

    def test_a_day_that_may_or_may_not_be_the_battle(self):
        got = dict(d.shares(C871, N(871, 1, 8))[0])
        self.assertEqual((got[("at", "ashdown")], got[("between", "reading", "ashdown")]), (1, 1))

    def test_before_the_first_record(self):
        self.assertEqual(dict(d.shares(C871, N(871, 1, 2))[0]), {("before", "reading"): 2})

    def test_the_commonest_comes_first(self):
        self.assertEqual(d.shares(C878, N(878, 5, 6))[0][0], (("base", "athelney", "egbert"), 4))


R = [dict(id="a", lo=N(868, 1, 1), hi=N(868, 12, 31), c=(-1.15, 52.95)), dict(id="b", lo=N(871, 1, 5), hi=N(871, 1, 5), c=(-0.97, 51.45)),
     dict(id="wide", lo=N(865, 1, 1), hi=N(871, 4, 15), c=(-1.8, 51.3))]
COURTS = [dict(year=870, name="Wantage", c=(-1.42, 51.59), source="S 000")]


class BestGuess(unittest.TestCase):
    """Outside a run of tied records the place is not known; the guess follows three rules, in order."""

    def test_a_record_dated_to_that_year_comes_first(self):
        g = d.guess(N(868, 6, 1), R, COURTS)
        self.assertEqual((g["rule"], g["id"]), ("that year", "a"))

    def test_then_a_charter_of_that_year_with_the_court_assumed(self):
        g = d.guess(N(870, 6, 1), R, COURTS)
        self.assertEqual((g["rule"], g["name"]), ("court", "Wantage"))

    def test_then_the_record_nearest_in_time(self):
        g = d.guess(N(869, 3, 1), R, COURTS)
        self.assertEqual((g["rule"], g["id"], g["days_off"]), ("nearest", "a", N(869, 3, 1) - N(868, 12, 31)))

    def test_a_record_dated_only_to_a_span_of_years_is_never_the_guess(self):
        self.assertNotEqual(d.guess(N(866, 6, 1), R, [])["id"], "wide")

    def test_the_nearest_may_be_the_one_that_follows(self):
        self.assertEqual(d.guess(N(870, 12, 1), R, [])["id"], "b")


class Segments(unittest.TestCase):
    """The life cut into stretches of days over which the answer does not change."""

    def setUp(self):
        self.segs = d.segments(R, COURTS, N(868, 1, 1), N(871, 12, 31))

    def test_they_cover_every_day_once(self):
        self.assertEqual(self.segs[0]["a"], N(868, 1, 1)); self.assertEqual(self.segs[-1]["b"], N(871, 12, 31))
        for x, y in zip(self.segs, self.segs[1:]):
            self.assertEqual(y["a"], x["b"] + 1)

    def test_a_stretch_names_the_records_whose_span_covers_it(self):
        s = next(x for x in self.segs if x["a"] <= N(868, 6, 1) <= x["b"])
        self.assertEqual(s["has"], ["a", "wide"])

    def test_a_stretch_names_the_record_before_and_the_one_after(self):
        s = next(x for x in self.segs if x["a"] <= N(869, 6, 1) <= x["b"])
        self.assertEqual((s["prev"], s["next"]), ("a", "b"))

    def test_the_guess_is_the_same_at_both_ends_of_a_stretch(self):
        what = lambda g: (g["rule"], g["id"], g["name"])
        for s in self.segs:
            self.assertEqual(what(d.guess(s["a"], R, COURTS)), what(d.guess(s["b"], R, COURTS)))


class LeaveOneOut(unittest.TestCase):
    """How far off the guess is: hide each record in turn, guess where he was on its day, measure to where it puts him."""

    def test_one_row_for_each_record_that_can_be_guessed(self):
        self.assertEqual([x["id"] for x in d.leave_one_out(R, [])], ["a", "b"])

    def test_the_error_is_the_miles_from_the_guess_to_the_record(self):
        row = d.leave_one_out(R, [])[0]            # with "a" hidden the nearest record is "b"
        self.assertAlmostEqual(row["miles"], t.miles([R[0]["c"], R[1]["c"]]), 1)

    def test_it_says_how_far_off_in_time_the_guess_was(self):
        self.assertEqual(d.leave_one_out(R, [])[1]["days_off"], N(871, 1, 5) - N(868, 12, 31))

    def test_the_middle_of_some_numbers(self):
        self.assertEqual(d.median([5, 1, 9]), 5); self.assertEqual(d.median([1, 3]), 2)


if __name__ == "__main__":
    unittest.main()
