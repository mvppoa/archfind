"""Tests for tools/trilha.py: dates as printed, road lengths, routes and their alternatives.
Run: .venv\\Scripts\\python.exe -m unittest discover -s tests -v
"""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import trilha as t


class PrintedDates(unittest.TestCase):
    def test_reads_day_of_month_form(self):
        self.assertEqual(t.printed_date("taken upon Oath before us the 25th day of March. 1645."), (1645, 3, 25))

    def test_reads_month_first_form(self):
        self.assertEqual(t.printed_date("before the said Justices, April 29. 1645."), (1645, 4, 29))

    def test_reads_old_spelling_of_april(self):
        self.assertEqual(t.printed_date("the said Justices the 18th of Aprill. 1645."), (1645, 4, 18))

    def test_reads_dotted_day_without_suffix(self):
        self.assertEqual(t.printed_date("at Mannyntree, the 21. of March, 1645."), (1645, 3, 21))

    def test_text_without_a_date_gives_none(self):
        self.assertIsNone(t.printed_date("THis Informant saith, That about Christmas last"))

    def test_shows_both_years_before_lady_day(self):
        # the English year began on 25 March, so 21 March of our 1645 was still 1644 to most writers
        self.assertEqual(t.show_date(1645, 3, 21), "21 March 1644/5")

    def test_shows_one_year_from_lady_day_on(self):
        self.assertEqual(t.show_date(1645, 3, 25), "25 March 1645")

    def test_iso_form_is_sortable(self):
        self.assertEqual(t.iso(1645, 4, 18), "1645-04-18")


class Lengths(unittest.TestCase):
    def test_one_degree_of_latitude_is_about_69_miles(self):
        self.assertAlmostEqual(t.miles([(1.0, 52.0), (1.0, 53.0)]), 69.1, delta=0.2)

    def test_length_adds_up_along_a_bent_line(self):
        a = t.miles([(1.0, 52.0), (1.0, 52.5)]) + t.miles([(1.0, 52.5), (1.5, 52.5)])
        self.assertAlmostEqual(t.miles([(1.0, 52.0), (1.0, 52.5), (1.5, 52.5)]), a, places=6)

    def test_days_at_twenty_miles_a_day(self):
        self.assertEqual(t.days(45, 20), 2.25)


def net(*edges):
    """edges: (a, b, miles, kind)"""
    n = t.Network()
    for a, b, m, k in edges:
        n.add(a, b, m, k, road=a + "-" + b)
    return n


class Routes(unittest.TestCase):
    def test_quickest_route_takes_the_shorter_road(self):
        n = net(("A", "B", 10, "surveyed"), ("B", "D", 10, "surveyed"), ("A", "C", 20, "surveyed"), ("C", "D", 20, "surveyed"))
        r = n.quickest("A", "D")
        self.assertEqual(r["places"], ["A", "B", "D"])
        self.assertEqual(r["miles"], 20)

    def test_a_computed_link_counts_as_slower_than_a_surveyed_road(self):
        # the straight computed link is 18 miles, the surveyed road 20: the surveyed road still wins
        n = net(("A", "B", 10, "surveyed"), ("B", "D", 10, "surveyed"), ("A", "D", 18, "computed"))
        self.assertEqual(n.quickest("A", "D")["places"], ["A", "B", "D"])

    def test_no_road_between_two_places_gives_none(self):
        n = net(("A", "B", 10, "surveyed"), ("C", "D", 10, "surveyed"))
        self.assertIsNone(n.quickest("A", "D"))

    def test_route_can_be_forced_through_a_recorded_place(self):
        n = net(("A", "B", 10, "surveyed"), ("B", "D", 10, "surveyed"), ("A", "C", 20, "surveyed"), ("C", "D", 20, "surveyed"))
        self.assertEqual(n.quickest("A", "D", via=["C"])["places"], ["A", "C", "D"])

    def test_alternatives_include_a_really_different_road(self):
        n = net(("A", "B", 10, "surveyed"), ("B", "D", 10, "surveyed"), ("A", "C", 12, "surveyed"), ("C", "D", 12, "surveyed"))
        alts = n.alternatives("A", "D")
        self.assertEqual([r["places"] for r in alts], [["A", "B", "D"], ["A", "C", "D"]])

    def test_alternatives_drop_near_copies_of_the_first_route(self):
        # the second route shares 18 of its 21 miles with the first: a near copy, not an alternative
        n = net(("A", "B", 9, "surveyed"), ("B", "C", 9, "surveyed"), ("C", "D", 2, "surveyed"), ("C", "E", 1.5, "surveyed"), ("E", "D", 1.5, "surveyed"))
        self.assertEqual(len(n.alternatives("A", "D")), 1)

    def test_alternatives_drop_roads_far_longer_than_the_best(self):
        n = net(("A", "B", 10, "surveyed"), ("B", "D", 10, "surveyed"), ("A", "C", 40, "surveyed"), ("C", "D", 40, "surveyed"))
        self.assertEqual(len(n.alternatives("A", "D")), 1)

    def test_route_reports_how_many_miles_are_on_each_kind_of_road(self):
        n = net(("A", "B", 10, "surveyed"), ("B", "D", 4, "computed"))
        self.assertEqual(n.quickest("A", "D")["by_kind"], {"surveyed": 10, "computed": 4})

    def test_segments_used_by_every_alternative_are_marked_shared(self):
        n = net(("A", "B", 5, "surveyed"), ("B", "C", 10, "surveyed"), ("C", "D", 10, "surveyed"), ("B", "E", 11, "surveyed"), ("E", "D", 11, "surveyed"))
        alts = n.alternatives("A", "D")
        self.assertEqual(len(alts), 2)
        self.assertEqual(t.shared_segments(alts), {("A", "B")})


class PrintedMiles(unittest.TestCase):
    def test_whole_miles(self):
        self.assertEqual(t.printed_miles("43"), 43)

    def test_miles_and_a_fraction(self):
        self.assertEqual(t.printed_miles("28 1/4"), 28.25)

    def test_three_quarters(self):
        self.assertEqual(t.printed_miles("31 3/4"), 31.75)


class HeadingPlaces(unittest.TestCase):
    """The place a printed heading gives for a statement, in the 1645 Essex pamphlet's own spelling."""

    def test_place_after_the_persons_name(self):
        self.assertEqual(t.heading_place("The Information of Elizabeth Otley of Wyvenhoe taken upon oath before the said Justices, April 25. 1645."), "Wyvenhoe")

    def test_place_set_off_by_commas(self):
        self.assertEqual(t.heading_place("The Information of Matthew Honkins, of Mannintree, Gent. taken upon Oath before us the 25th day of March. 1645."), "Mannintree")

    def test_husbands_name_is_not_the_place(self):
        self.assertEqual(t.heading_place("The Information of Prudence Hart, the wife of Thomas Hart of Lawford, taken upon oath before us the 23. of Aprill, 1645."), "Lawford")

    def test_wife_of_someone_with_no_place_gives_none(self):
        self.assertIsNone(t.heading_place("The Information of Elizabeth Durden, the wife of Edw〈…〉 〈…〉 Mary Philips, taken upon oath before the said Justices the 〈…〉 day of May 1645."))

    def test_county_is_not_the_place(self):
        self.assertEqual(t.heading_place("The Information of Ioseph Long Minister of Clacton in the County of Essex, taken before the said Just: April 29. 1645."), "Clacton")

    def test_place_where_the_statement_was_taken_wins(self):
        self.assertEqual(t.heading_place("The Information of Susan Sparrow, taken upon oath before the said Justices the 25th day of Aprill. An. Dom. 1645. at Little Bentley."), "Little Bentley")

    def test_taken_at_a_place_before_the_date(self):
        self.assertEqual(t.heading_place("The Confession of Rebecca West, [Note: Found by the grand Jury, but acquitted by the Jury of life and death.] taken before the said Justices at Mannyntree, the 21. of March, 1645."), "Mannyntree")

    def test_saint_in_the_name(self):
        self.assertEqual(t.heading_place("The Information of Robert Turner of St. Osith Carpenter, taken upon oath before the said Justices, May 6. 1465."), "St. Osith")

    def test_hyphenated_name(self):
        self.assertEqual(t.heading_place("The Examination of Anne Cate, alias Maidenhead, of Much-Holland, in the County aforesaid, taken before the said Justices the 9th day of May, 1645."), "Much-Holland")

    def test_damaged_name_is_kept_as_printed(self):
        self.assertEqual(t.heading_place("The Information of Bridget Reynolds, the wife of Edmond Reynolds of 〈…〉amsey in the said County of Essex, taken upon oath before the said Justices the 〈…〉 of May. 1645."), "〈…〉amsey")

    def test_no_place_in_the_heading_gives_none(self):
        self.assertIsNone(t.heading_place("The Information of John Sterne, Gent. taken upon Oath before us the 25th day of March. 1645."))

    def test_two_people_and_a_place(self):
        self.assertEqual(t.heading_place("The Information of Ric. Carter and Heary-Cornwall of Thorp, taken upon oath before the said Justices, April 29. 1645."), "Thorp")

    def test_place_followed_by_aforesaid(self):
        self.assertEqual(t.heading_place("The Information of Richard Edwards of Mannintree aforesaid, taken before the said Justices the 23. day of April, 1645."), "Mannintree")

    def test_note_in_the_heading_is_ignored(self):
        self.assertEqual(t.heading_place("The Examination of Rebecca Jones of St Osyth, [Note: Executed at Chelmesford, and the first that was arraigned.] taken before the said Justices the 9th of May. 1645."), "St Osyth")


class Corridors(unittest.TestCase):
    """Between two places a known number of road miles apart, the road must lie inside an ellipse."""
    A, B = (1.0, 52.0), (1.0, 52.1)

    def test_every_edge_point_is_as_far_round_as_the_road_is_long(self):
        ring = t.corridor(self.A, self.B, 9.0)
        for p in ring:
            self.assertAlmostEqual(t.miles([self.A, p]) + t.miles([p, self.B]), 9.0, delta=0.05)

    def test_width_follows_from_the_extra_miles(self):
        s = t.miles([self.A, self.B])
        ring = t.corridor(self.A, self.B, 1.25 * s)
        half_width = max(t.miles([(1.0, lat), (lon, lat)]) for lon, lat in ring)
        self.assertAlmostEqual(half_width, 0.375 * s, delta=0.05)

    def test_ring_is_closed(self):
        ring = t.corridor(self.A, self.B, 9.0)
        self.assertEqual(ring[0], ring[-1])

    def test_road_shorter_than_the_straight_line_gives_none(self):
        self.assertIsNone(t.corridor(self.A, self.B, 5.0))


class DamagedDates(unittest.TestCase):
    def test_date_with_the_day_lost_gives_none(self):
        self.assertIsNone(t.printed_date("before the said Justices the 〈…〉 day of May 1645."))

    def test_misprinted_year_is_returned_as_printed(self):
        self.assertEqual(t.printed_date("before the said Justices, May 6. 1465."), (1465, 5, 6))

    def test_a_year_with_two_figures_changed_places_is_a_slip_of_the_press(self):
        self.assertEqual(t.slip_of_the_press(1465, (1644, 1645)), 1645)

    def test_a_year_of_the_book_is_no_slip(self):
        self.assertIsNone(t.slip_of_the_press(1645, (1644, 1645)))
        self.assertIsNone(t.slip_of_the_press(1644, (1644, 1645)))

    def test_a_year_that_is_simply_different_is_not_explained_away(self):
        self.assertIsNone(t.slip_of_the_press(1646, (1644, 1645)))
        self.assertIsNone(t.slip_of_the_press(1545, (1644, 1645)))

    def test_a_slip_that_could_be_either_year_is_left_alone(self):
        self.assertIsNone(t.slip_of_the_press(4651, (1645, 1654)))


class EasterInTheOldCalendar(unittest.TestCase):
    """Ninth-century texts date by Easter. The days below are the ones modern editions give."""

    def test_easter_of_878_fell_on_23_march(self):
        self.assertEqual(t.easter_julian(878), (3, 23))

    def test_easter_of_871_fell_on_15_april(self):
        self.assertEqual(t.easter_julian(871), (4, 15))

    def test_the_seventh_week_after_easter_878_is_4_to_10_may(self):
        self.assertEqual(t.week_after_easter(878, 7), ((878, 5, 4), (878, 5, 10)))

    def test_the_first_week_begins_on_easter_day(self):
        self.assertEqual(t.week_after_easter(871, 1), ((871, 4, 15), (871, 4, 21)))

    def test_days_added_to_a_date_run_over_the_end_of_the_month(self):
        self.assertEqual(t.add_days((878, 5, 10), 37), (878, 6, 16))

    def test_adding_no_days_leaves_the_date_alone(self):
        self.assertEqual(t.add_days((871, 4, 15), 0), (871, 4, 15))

    def test_a_span_inside_one_month_names_the_month_once(self):
        self.assertEqual(t.day_span((878, 5, 4), (878, 5, 10)), "4 to 10 May 878")

    def test_a_span_across_two_months_names_both(self):
        self.assertEqual(t.day_span((878, 3, 30), (878, 4, 5)), "30 March to 5 April 878")


class QuotationsAreCheckedAgainstTheText(unittest.TestCase):
    def test_finds_a_quotation_broken_over_lines(self):
        self.assertTrue(t.quote_in("was born at the royal vill of Wantage", "Alfred, King of the Anglo-Saxons, was born at the\nroyal vill of Wantage, in Berkshire"))

    def test_ignores_the_editors_note_numbers(self):
        self.assertTrue(t.quote_in("made a stronghold in a place called Athelney, and from thence", "made a stronghold in a place called\nAthelney,[124] and from thence sallied"))

    def test_keeps_words_the_editor_put_in_brackets(self):
        self.assertTrue(t.quote_in("rests Saint Gueriir [and now also St. Neot reposes there]", "in which rests Saint\nGueriir [and now also St. Neot reposes there],[166] he had"))

    def test_a_changed_word_is_not_found(self):
        self.assertFalse(t.quote_in("was born at the royal town of Wantage", "was born at the royal vill of Wantage"))

    def test_an_empty_quotation_is_not_found(self):
        self.assertFalse(t.quote_in("  ", "any text"))

    def test_a_quotation_cut_inside_a_word_is_not_found(self):
        text = "the king returned from Normandy, and put earl Roger in confinement"
        self.assertFalse(t.quote_in("ing returned from Normandy", text))
        self.assertFalse(t.quote_in("the king returned from Norm", text))
        self.assertTrue(t.quote_in("king returned from Normandy,", text))

    def test_a_later_place_where_the_words_stand_whole_counts(self):
        self.assertTrue(t.quote_in("art of war", "the heart of war and the art of war"))

    def test_a_quotation_that_ends_the_text_or_ends_in_a_stop_is_found(self):
        self.assertTrue(t.quote_in("went south over sea to the Seine.", "and went south over sea to the Seine."))
        self.assertTrue(t.quote_in("to the Seine", "went south over sea to the Seine"))


class TheTextBelowTheCollectorsNotes(unittest.TestCase):
    FILE = ("A CHRONICLE, extracts.\nMy index: he came to Dover and to York.\n\n=== EXTRACT 1: the crossing ===\n\n"
            "Collector's summary: he sailed at night\nand landed at dawn.\n\nHe went over sea\nto Normandy.\n\n"
            "=== EXTRACT 2: the return ===\n\nHe came again to England.\n\nPART 2. MY READING\nHe was at Oissel.\n")

    def test_what_stands_above_the_start_is_left_out(self):
        self.assertNotIn("Dover", t.body(self.FILE, "=== EXTRACT 1"))
        self.assertIn("He went over sea\nto Normandy.", t.body(self.FILE, "=== EXTRACT 1"))

    def test_a_paragraph_that_begins_with_the_collectors_mark_is_left_out_whole(self):
        b = t.body(self.FILE, "=== EXTRACT 1", drop=("Collector's summary:", "==="))
        self.assertNotIn("landed at dawn", b)
        self.assertNotIn("EXTRACT 2", b)
        self.assertIn("He came again to England.", b)

    def test_what_stands_from_the_end_on_is_left_out(self):
        b = t.body(self.FILE, "=== EXTRACT 1", end="PART 2.")
        self.assertNotIn("Oissel", b)
        self.assertIn("He came again to England.", b)

    def test_a_start_or_an_end_that_is_not_in_the_file_is_an_error(self):
        with self.assertRaisesRegex(ValueError, "TEXT"):
            t.body(self.FILE, "TEXT")
        with self.assertRaisesRegex(ValueError, "PART 9"):
            t.body(self.FILE, "=== EXTRACT 1", end="PART 9")

    def test_a_start_that_begins_more_than_one_line_is_an_error(self):
        with self.assertRaisesRegex(ValueError, "begins 2 lines"):
            t.body(self.FILE, "===")

    def test_a_file_with_windows_line_ends_is_read_the_same(self):
        self.assertEqual(t.body(self.FILE.replace("\n", "\r\n"), "=== EXTRACT 1", end="PART 2.", drop=("===",)),
                         t.body(self.FILE, "=== EXTRACT 1", end="PART 2.", drop=("===",)))


class AHeadingGluedToItsText(unittest.TestCase):
    FILE = "My notes on the charters.\n\n=== Calendar no. 2 ===\nGrant by William\nto the church.\n\n=== Calendar no. 3 ===\nWrit of the king.\n"

    def test_a_line_that_begins_with_a_mark_to_skip_is_left_out_alone(self):
        b = t.body(self.FILE, "=== Calendar no. 2 ===", skip=("=== ",))
        self.assertNotIn("Calendar", b)
        self.assertIn("Grant by William\nto the church.", b)
        self.assertIn("Writ of the king.", b)

    def test_dropping_the_paragraph_would_lose_the_text_under_the_heading(self):
        self.assertNotIn("Grant by William", t.body(self.FILE, "=== Calendar no. 2 ===", drop=("=== ",)))


class PlacesWhoseSiteIsDisputed(unittest.TestCase):
    KNOWN = dict(name="Athelney", place="Athelney", c=[-2.93, 51.06])
    LOST = dict(name="Egbert's Stone", place=None, c=None, candidates=[dict(name="Kingston Deverill", c=[-2.22, 51.13]), dict(name="Shaftesbury", c=[-2.19, 51.01])])
    USUAL = dict(name="Edington", place="Edington, Wiltshire", c=[-2.11, 51.28], candidates=[dict(name="Heddington", c=[-2.0, 51.4])])
    AREA = dict(name="Ashdown", place="the Berkshire Downs", c=[-1.2, 51.52], c_is="middle", candidates=[dict(name="Aldworth", c=[-1.2, 51.51]), dict(name="Compton", c=[-1.26, 51.52])])

    def test_a_known_place_has_one_placing(self):
        self.assertEqual(t.placings(self.KNOWN), [dict(at="Athelney", c=[-2.93, 51.06], usual=True)])

    def test_a_lost_place_has_one_placing_for_each_candidate(self):
        self.assertEqual([p["at"] for p in t.placings(self.LOST)], ["Kingston Deverill", "Shaftesbury"])

    def test_the_usual_placing_comes_first_and_the_others_follow(self):
        got = t.placings(self.USUAL)
        self.assertEqual([(p["at"], p["usual"]) for p in got], [("Edington, Wiltshire", True), ("Heddington", False)])

    def test_a_marker_put_in_the_middle_of_the_candidates_is_not_a_placing(self):
        self.assertEqual([p["at"] for p in t.placings(self.AREA)], ["Aldworth", "Compton"])

    def test_a_place_with_no_marker_and_no_candidate_has_no_placing(self):
        self.assertEqual(t.placings(dict(name="Langandene", place=None, c=None)), [])

    def test_a_journey_between_known_places_has_one_line_without_a_condition(self):
        got = t.variants(self.KNOWN, dict(name="Aller", place="Aller", c=[-2.86, 51.06]))
        self.assertEqual([(v["label"], v["a"], v["b"]) for v in got], [("", "Athelney", "Aller")])

    def test_a_journey_to_a_lost_place_has_one_line_for_each_candidate(self):
        got = t.variants(self.KNOWN, self.LOST)
        self.assertEqual([v["label"] for v in got], ["If Egbert's Stone was at Kingston Deverill", "If Egbert's Stone was at Shaftesbury"])
        self.assertEqual(got[1]["coords"], [[-2.93, 51.06], [-2.19, 51.01]])

    def test_a_journey_from_a_lost_place_names_the_candidate_it_starts_from(self):
        got = t.variants(self.LOST, self.KNOWN)
        self.assertEqual([(v["label"], v["a"], v["b"]) for v in got], [("If Egbert's Stone was at Kingston Deverill", "Kingston Deverill", "Athelney"), ("If Egbert's Stone was at Shaftesbury", "Shaftesbury", "Athelney")])

    def test_the_usual_placing_is_named_as_such(self):
        got = t.variants(self.KNOWN, self.USUAL)
        self.assertEqual([v["label"] for v in got], ["Edington at Edington, Wiltshire, the usual placing", "If Edington was at Heddington"])

    def test_a_journey_with_an_end_that_cannot_be_placed_has_no_line(self):
        self.assertEqual(t.variants(self.KNOWN, dict(name="Langandene", place=None, c=None)), [])

    def test_the_middle_of_several_points_is_their_mean(self):
        self.assertEqual(t.middle([[-2.0, 51.0], [-1.0, 52.0], [-3.0, 53.0]]), [-2.0, 52.0])


if __name__ == "__main__":
    unittest.main()
