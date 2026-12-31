"""Tests for tools/travessia.py. Run: python -I -X utf8 -m unittest discover -s tests -p "test_travessia.py" """
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import travessia as x

# A toy sea: two havens on each shore. Days by land to and from them, and hours over the water between them.
TO = {"hastings": 1.0, "dover": 3.0}
FROM = {"dieppe": 2.0, "dives": 0.5}
SEA = {("hastings", "dieppe"): 12.0, ("hastings", "dives"): 60.0, ("dover", "dieppe"): 20.0}   # no way from dover to dives


def ranked(**change):
    kw = dict(havens_a=["hastings", "dover"], havens_b=["dieppe", "dives"], land_a=TO.get, land_b=FROM.get, sea=lambda a, b: SEA.get((a, b)))
    return x.ranked(**{**kw, **change})


class TheQuickestHavens(unittest.TestCase):
    def test_the_time_is_the_land_days_and_the_hours_at_sea_as_parts_of_a_day(self):
        best = ranked()[0]
        self.assertEqual((best["a"], best["b"]), ("hastings", "dieppe"))
        self.assertAlmostEqual(best["days"], 1.0 + 12.0 / 24 + 2.0)
        self.assertEqual((best["land_a"], best["sea"], best["land_b"]), (1.0, 12.0, 2.0))

    def test_every_pair_with_a_way_is_listed_quickest_first(self):
        got = ranked()
        self.assertEqual([(r["a"], r["b"]) for r in got], [("hastings", "dieppe"), ("hastings", "dives"), ("dover", "dieppe")])
        self.assertEqual([round(r["days"], 2) for r in got], [3.5, 4.0, 5.83])

    def test_a_pair_with_no_way_by_water_is_left_out(self):
        self.assertNotIn(("dover", "dives"), [(r["a"], r["b"]) for r in ranked()])

    def test_a_haven_that_cannot_be_reached_by_land_is_left_out(self):
        got = ranked(land_a=lambda h: None if h == "hastings" else TO[h])
        self.assertEqual([(r["a"], r["b"]) for r in got], [("dover", "dieppe")])

    def test_no_way_at_all_is_an_error_that_names_the_havens(self):
        with self.assertRaisesRegex(ValueError, "no crossing .*hastings.*dieppe"):
            x.ranked(["hastings"], ["dieppe"], TO.get, FROM.get, lambda a, b: None)

    def test_a_haven_given_by_the_text_is_the_only_one_tried_on_that_shore(self):
        got = ranked(havens_a=["dover"])
        self.assertEqual({r["a"] for r in got}, {"dover"})


class HowSureTheChoiceIs(unittest.TestCase):
    def test_rivals_are_the_pairs_within_a_share_of_the_quickest(self):
        rows = [dict(a="p", b="q", days=4.0), dict(a="p", b="r", days=4.3), dict(a="s", b="q", days=5.0)]
        self.assertEqual([(r["a"], r["b"]) for r in x.rivals(rows, share=0.1)], [("p", "r")])

    def test_the_quickest_alone_has_no_rivals(self):
        self.assertEqual(x.rivals([dict(a="p", b="q", days=4.0)]), [])

    def test_a_rival_exactly_at_the_share_counts(self):
        rows = [dict(a="p", b="q", days=10.0), dict(a="p", b="r", days=11.0)]
        self.assertEqual(len(x.rivals(rows, share=0.1)), 1)


class TheTimeInWords(unittest.TestCase):
    def test_land_then_sea_then_land(self):
        self.assertEqual(x.time_text(1.2, 12.4, 2.0), "2 days by land, about 12 hours at sea, 2 days by land")

    def test_a_part_with_no_land_is_left_out(self):
        self.assertEqual(x.time_text(0, 12.4, 0.9), "about 12 hours at sea, 1 day by land")
        self.assertEqual(x.time_text(0, 5.0, 0), "about 5 hours at sea")

    def test_under_three_quarters_of_a_day_by_land_is_within_a_day(self):
        self.assertEqual(x.time_text(0.4, 30.0, 0), "within a day by land, about 30 hours at sea")


class JoiningTheParts(unittest.TestCase):
    def test_the_line_runs_on_without_repeating_the_point_where_two_parts_meet(self):
        parts = [dict(kind="land", coords=[[0, 0], [1, 0]]), dict(kind="sea", coords=[[1, 0], [1, 1]]), dict(kind="land", coords=[[1, 1], [2, 1]])]
        self.assertEqual(x.line(parts), [[0, 0], [1, 0], [1, 1], [2, 1]])

    def test_a_gap_between_two_parts_is_kept_as_it_is(self):
        parts = [dict(kind="land", coords=[[0, 0], [1, 0]]), dict(kind="sea", coords=[[1.5, 0], [2, 0]])]
        self.assertEqual(x.line(parts), [[0, 0], [1, 0], [1.5, 0], [2, 0]])

    def test_an_empty_part_is_skipped(self):
        self.assertEqual(x.line([dict(kind="land", coords=[]), dict(kind="sea", coords=[[1, 0], [1, 1]])]), [[1, 0], [1, 1]])


if __name__ == "__main__":
    unittest.main()
