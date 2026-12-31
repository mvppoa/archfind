"""Ways along drawn lines (railways, roads), the day a stretch opened, and hours along a way. No downloaded file is read here."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import linhas as L

DEG = 111.195          # km in a degree of latitude on the sphere used


class Lengths(unittest.TestCase):
    def test_a_degree_of_latitude(self):
        self.assertAlmostEqual(L.km([[-43, -22], [-43, -21]]), DEG, places=1)

    def test_a_degree_of_longitude_is_shorter_away_from_the_equator(self):
        self.assertAlmostEqual(L.km([[-44, -60], [-43, -60]]), DEG / 2, places=1)

    def test_point_at_a_distance_along_a_line(self):
        line = L.Line([[0, 0], [0, 1], [1, 1]])
        self.assertAlmostEqual(line.at(DEG / 2)[1], 0.5, places=3)
        self.assertAlmostEqual(line.at(line.length)[0], 1.0, places=6)
        self.assertEqual(line.at(-5), [0, 0])

    def test_where_along_the_line_a_place_lies_and_how_far_off(self):
        line = L.Line([[0, 0], [0, 1], [0, 2]])
        k, off = line.locate([0.01, 1.5])
        self.assertAlmostEqual(k, 1.5 * DEG, places=1)
        self.assertAlmostEqual(off, 0.01 * DEG, places=1)

    def test_a_line_that_comes_back_is_searched_only_after_the_last_place(self):
        line = L.Line([[0, 0], [0, 1], [0.001, 0]])
        near, _ = line.locate([0, 0.5])
        far, _ = line.locate([0, 0.5], after=DEG)
        self.assertLess(near, DEG)
        self.assertGreater(far, DEG)

    def test_the_part_between_two_distances_keeps_the_bends(self):
        line = L.Line([[0, 0], [0, 1], [1, 1]])
        part = line.part(DEG / 2, DEG * 1.5)
        self.assertIn([0, 1], part)
        self.assertAlmostEqual(L.km(part), DEG, places=1)


class Networks(unittest.TestCase):
    ways = [dict(coords=[[0, 0], [0, 1]]), dict(coords=[[0, 1], [1, 1]]), dict(coords=[[0, 1], [0, 2]], cost=9.0),
            dict(coords=[[1, 1], [1, 2], [0, 2]])]

    def test_the_shortest_way_through_shared_ends(self):
        self.assertEqual(L.Net(self.ways).path([0, 0], [1, 1]), [[0, 0], [0, 1], [1, 1]])

    def test_a_dear_way_is_left_for_a_longer_cheap_one(self):
        got = L.Net(self.ways).path([0, 0], [0, 2])
        self.assertEqual(got, [[0, 0], [0, 1], [1, 1], [1, 2], [0, 2]])

    def test_ends_that_almost_meet_are_joined_only_within_the_distance_given(self):
        ways = [dict(coords=[[0, 0], [0, 1]]), dict(coords=[[0, 1.0005], [0, 2]])]
        self.assertIsNone(L.Net(ways).path([0, 0], [0, 2]))
        self.assertEqual(len(L.Net(ways, join_km=0.1).path([0, 0], [0, 2])), 4)

    def test_a_way_through_places_in_order(self):
        got = L.Net(self.ways).through([[0, 0], [1, 1], [0, 2]])
        self.assertEqual(got[0], [0, 0]); self.assertEqual(got[-1], [0, 2])
        self.assertEqual(len(got), len([p for i, p in enumerate(got) if not i or p != got[i - 1]]))


class Openings(unittest.TestCase):
    table = [("Rio", 0, "1858-03-29"), ("Halt", 40, "1897-04-13"), ("Belem", 62, "1858-11-08"), ("Barra", 108, "1864-08-07"), ("Barbacena", 378, "1880-06-27"), ("Carandai", 420, "1881-10-28")]

    def test_a_stretch_was_open_when_a_station_beyond_it_opened(self):
        self.assertEqual(L.opened(self.table, 35)[0], "1858-11-08")          # the later halt does not make the line later
        self.assertEqual(L.opened(self.table, 100)[0], "1864-08-07")
        self.assertEqual(L.opened(self.table, 300), ("1880-06-27", "Barbacena"))

    def test_beyond_the_last_station_nothing_is_known(self):
        self.assertIsNone(L.opened(self.table, 500))

    def test_a_journey_before_the_opening_is_refused(self):
        L.must_be_open(self.table, 0, 378, "1881-03-26")
        with self.assertRaisesRegex(ValueError, "Carandai.*1881-10-28"):
            L.must_be_open(self.table, 0, 420, "1881-03-26")
        with self.assertRaisesRegex(ValueError, "Barra"):
            L.must_be_open(self.table, 0, 108, "1861-06-23")


class Hours(unittest.TestCase):
    def test_hours_of_the_clock(self):
        self.assertEqual(L.minutes("07:35"), 455)
        self.assertEqual(L.clock(455), "07:35")
        self.assertEqual(L.clock(24 * 60 + 5), "00:05")

    marks = [dict(id="a", km=0, t=300), dict(id="b", km=10, t=360, leave=370), dict(id="c", km=30, t=490), dict(id="d", km=40, t=550)]

    def test_a_hidden_hour_is_worked_out_from_the_marks_on_each_side(self):
        got = L.hide_each(self.marks)
        self.assertEqual([r["id"] for r in got], ["b", "c"])
        # b: from a (0 km, 300) to c (30 km, 490): 10 of 30 km
        self.assertAlmostEqual(got[0]["guess"], 300 + 190 / 3, places=6)
        # c: from b's leaving (10 km, 370) to d (40 km, 550): 20 of 30 km
        self.assertAlmostEqual(got[1]["guess"], 370 + 120, places=6)
        self.assertAlmostEqual(got[1]["off"], 0, places=6)

    def test_a_hidden_stop_hides_its_leaving_too(self):
        r = L.hide_each(self.marks)[0]
        self.assertAlmostEqual(r["off"], 300 + 190 / 3 - 360, places=6)

    def test_all_the_hours_between_the_ends_hidden_at_once(self):
        got = L.hide_all(self.marks)
        self.assertAlmostEqual(got[0]["guess"], 300 + 250 * 10 / 40)
        self.assertAlmostEqual(got[1]["guess"], 300 + 250 * 30 / 40)

    def test_where_he_is_at_an_hour(self):
        self.assertAlmostEqual(L.km_at(self.marks, 330), 5)
        self.assertAlmostEqual(L.km_at(self.marks, 365), 10)          # standing at b
        self.assertAlmostEqual(L.km_at(self.marks, 430), 20)
        self.assertAlmostEqual(L.km_at(self.marks, 100), 0)
        self.assertAlmostEqual(L.km_at(self.marks, 9999), 40)

    def test_hours_or_places_that_run_backwards_are_refused(self):
        with self.assertRaises(ValueError):
            L.check_order([dict(id="a", km=0, t=300), dict(id="b", km=5, t=290)])
        with self.assertRaises(ValueError):
            L.check_order([dict(id="a", km=6, t=300), dict(id="b", km=5, t=310)])

    def test_the_error_in_figures(self):
        s = L.spread([-10, 2, 4, 30])
        self.assertEqual((s["n"], s["median"], s["worst"]), (4, 7, 30))


if __name__ == "__main__":
    unittest.main()
