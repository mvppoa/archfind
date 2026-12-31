"""Ocean crossings from noon positions: which meridian the longitudes count from, the day's run, and a noon found again from its neighbours. Made-up figures, plus the ones
of the Gironde in July 1887, which the diary gives with the miles run and the miles still to go."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import oceano as O, vapor as V

DAKAR = [-17.42, 14.67]
GIRONDE = [("1887-07-01", -21.3375, 41.9833, None, 2510), ("1887-07-02", -17.3167, 39.4667, 285, 2225), ("1887-07-03", -13.1958, 36.9167, 289, 1936), ("1887-07-06", -0.1458, 28.7042, None, 1009),
           ("1887-07-07", 4.3833, 25.2333, 315, 694), ("1887-07-08", 9.1583, 22.7917, 340, 354), ("1887-07-09", 13.8917, 20.1667, 318, 54)]


class Meridian(unittest.TestCase):
    def test_the_miles_still_to_go_tell_the_meridian(self):
        r = O.meridian([(lat, lon, togo) for _, lat, lon, _, togo in GIRONDE], DAKAR)
        self.assertEqual(r["meridian"], "Paris")
        self.assertLess(r["off"]["Paris"], 30); self.assertGreater(r["off"]["Greenwich"], 80)

    def test_positions_counted_from_greenwich_are_known_too(self):
        port = [-25.0, 16.9]; here = [(8.3, 28.5167), (12.15, 27.2), (15.5333, 25.65)]
        r = O.meridian([(la, lo, V.nm([[-lo, la], port])) for la, lo in here], port)
        self.assertEqual(r["meridian"], "Greenwich"); self.assertLess(r["off"]["Greenwich"], 1)

    def test_when_two_meridians_fit_alike_none_is_chosen(self):
        self.assertIsNone(O.meridian([(0.0, 20.0, 60 * 10)], [-20.0 + V.PARIS / 2, 10.0])["meridian"])          # the port lies on the line half way between the two readings


class Clock(unittest.TestCase):
    def test_a_ship_going_east_has_short_days(self):
        # noon to noon by the ship's clock, 3 degrees farther east: 12 minutes less than a day went by
        self.assertAlmostEqual(O.elapsed(720, 720 + 1440, -30, -27), 1428)
        self.assertAlmostEqual(O.elapsed(720, 720 + 1440, -27, -30), 1452)


class Latitude(unittest.TestCase):
    def test_where_a_way_crosses_a_latitude(self):
        k = O.at_latitude([[-31, -1], [-30, 1]], 0)
        self.assertAlmostEqual(k, V.nm([[-31, -1], [-30.5, 0]]) * V.NM, delta=0.05)

    def test_after_a_distance_and_never_invented(self):
        way = [[-30, -1], [-30, 1], [-29, -1]]
        self.assertGreater(O.at_latitude(way, 0, after_km=150), 300)
        with self.assertRaises(ValueError):
            O.at_latitude(way, 5)


class Distance(unittest.TestCase):
    def test_a_latitude_and_the_miles_to_a_port_give_the_longitude(self):
        port = [-25.0, 16.89]; c = O.by_distance(8 + 28 / 60, port, 540, "W")
        self.assertAlmostEqual(V.nm([c, port]), 540, delta=0.5); self.assertAlmostEqual(c[1], 8.4667, places=3); self.assertLess(c[0], port[0])
        self.assertGreater(O.by_distance(8 + 28 / 60, port, 540, "E")[0], port[0])
        with self.assertRaises(ValueError):
            O.by_distance(8.4667, port, 400, "W")          # the latitude alone lies farther off than that


class Runs(unittest.TestCase):
    def test_the_days_run_is_measured_against_the_one_written(self):
        n = [dict(id=d, c=[V.west_of_greenwich(lo, "Paris"), la], run=r) for d, la, lo, r, _ in GIRONDE]
        got = O.runs(n)
        self.assertEqual([x["id"] for x in got], ["1887-07-02", "1887-07-03", "1887-07-07", "1887-07-08", "1887-07-09"])
        off = {x["id"]: x["measured"] - x["written"] for x in got}
        self.assertGreater(off.pop("1887-07-07"), 25)          # latitude 4º 23' as printed: this run comes out too long and the next one too short, so the figure is doubted on the page
        self.assertLess(off["1887-07-08"], -15); self.assertLess(max(map(abs, off.values())), 20)

    def test_a_noon_is_found_again_from_those_on_each_side(self):
        n = [dict(id=i, c=[-30 + i, 0.0], t=1440 * i) for i in range(4)]
        self.assertEqual([x["id"] for x in O.hide_noons(n)], [1, 2])
        self.assertLess(max(x["nm"] for x in O.hide_noons(n)), 0.01)
        n[1]["c"] = [-29.0, 0.5]
        self.assertAlmostEqual(O.hide_noons(n)[0]["nm"], 30, delta=0.2)


if __name__ == "__main__":
    unittest.main()
