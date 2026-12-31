"""A steamer's way over the sea: clear of land and of shallow ground, and positions written in degrees and minutes.
Small made-up coasts; no downloaded file is read here."""
import os, struct, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import vapor as V

ISLAND = [[-39.5, -20.5], [-38.5, -20.5], [-38.5, -19.5], [-39.5, -19.5], [-39.5, -20.5]]
BOX = (-41, -22, -37, -18)


class Positions(unittest.TestCase):
    def test_degrees_and_minutes_as_he_wrote_them(self):
        self.assertAlmostEqual(V.degrees("21º 28’"), 21 + 28 / 60)
        self.assertAlmostEqual(V.degrees("39º 51’"), 39.85)
        self.assertAlmostEqual(V.degrees("1º 55'"), 1 + 55 / 60)
        self.assertAlmostEqual(V.degrees("21º 20’ 15”"), 21 + 20 / 60 + 15 / 3600)
        self.assertAlmostEqual(V.degrees("0º8’45”"), 8 / 60 + 45 / 3600)

    def test_a_longitude_of_paris_is_brought_to_greenwich(self):
        self.assertAlmostEqual(V.west_of_greenwich(40.0, "Greenwich"), -40.0)
        self.assertAlmostEqual(V.west_of_greenwich(40.0, "Paris"), -37.6627, places=3)
        with self.assertRaises(ValueError):
            V.west_of_greenwich(40.0, "Rio")

    def test_a_minute_of_latitude_is_a_sea_mile(self):
        self.assertAlmostEqual(V.nm([[-38, -18], [-38, -19]]), 60, delta=0.15)

    def test_the_hour_of_one_place_told_in_the_hour_of_another(self):
        # Rio 43.17 W, Bahia 38.51 W: the sun is at Bahia about 18.6 minutes sooner
        self.assertAlmostEqual(V.sun_minutes(-43.17, -38.51), 18.64, places=1)


class Coasts(unittest.TestCase):
    def test_a_line_over_land_is_found_out(self):
        self.assertGreater(V.over_land([[-40, -20], [-38, -20]], [ISLAND]), 50)
        self.assertEqual(V.over_land([[-40, -21], [-38, -21]], [ISLAND]), 0)

    def test_the_straight_way_is_kept_when_it_is_clear(self):
        sea = V.Sea(BOX, [ISLAND])
        self.assertEqual(sea.way([-40, -21.2], [-38, -21.2]), [[-40, -21.2], [-38, -21.2]])

    def test_the_way_goes_round_an_island_and_keeps_off_it(self):
        sea = V.Sea(BOX, [ISLAND], keep_off_nm=3)
        w = sea.way([-40, -20.2], [-38, -20.2])
        self.assertEqual(V.over_land(w, [ISLAND]), 0)
        self.assertGreater(min(sea.off_land(p) for p in V.dense(w, 1.0)), 2.0)
        straight = V.nm([[-40, -20.2], [-38, -20.2]])
        self.assertLess(V.nm(w), straight * 1.25)
        self.assertLess(len(w), 12)                       # pulled tight, not a staircase

    def test_shallow_ground_is_gone_round_like_land(self):
        bank = [[-39.2, -21.6], [-38.8, -21.6], [-38.8, -20.6], [-39.2, -20.6], [-39.2, -21.6]]
        sea = V.Sea(BOX, [ISLAND], shallow=[bank])
        w = sea.way([-40, -21], [-38, -21])
        self.assertEqual(V.over_land(w, [bank, ISLAND]), 0)

    def test_a_port_close_under_the_land_can_be_left(self):
        sea = V.Sea(BOX, [ISLAND], keep_off_nm=3)
        w = sea.way([-39.52, -20], [-40.5, -20])
        self.assertEqual(w[0], [-39.52, -20]); self.assertEqual(V.over_land(w, [ISLAND]), 0)

    def test_no_way_is_said_and_not_invented(self):
        ring = [[-40.5, -21.5], [-37.5, -21.5], [-37.5, -18.5], [-40.5, -18.5], [-40.5, -21.5]]
        hole = [[-39.6, -20.6], [-38.4, -20.6], [-38.4, -19.4], [-39.6, -19.4], [-39.6, -20.6]]
        with self.assertRaises(ValueError):
            V.Sea(BOX, [ring], lakes=[hole]).way([-39, -20], [-40.8, -20])


class Shapefile(unittest.TestCase):
    def test_polygons_that_touch_the_box_are_read(self):
        def rec(i, rings):
            pts = [p for r in rings for p in r]; parts, n = [], 0
            for r in rings:
                parts.append(n); n += len(r)
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            c = struct.pack("<i4d2i", 5, min(xs), min(ys), max(xs), max(ys), len(parts), len(pts)) + struct.pack(f"<{len(parts)}i", *parts) + b"".join(struct.pack("<2d", *p) for p in pts)
            return struct.pack(">2i", i, len(c) // 2) + c
        far = [[10, 10], [11, 10], [11, 11], [10, 10]]
        data = b"\0" * 100 + rec(1, [ISLAND]) + rec(2, [far])
        got = V.shp_rings(data, BOX)
        self.assertEqual(len(got), 1)
        self.assertEqual([list(p) for p in got[0]], ISLAND)


if __name__ == "__main__":
    unittest.main()
