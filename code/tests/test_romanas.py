"""Tests for tools/romanas.py: reading the Roman roads file, joining its roads into a network, and ways along them.
Run: .venv\\Scripts\\python.exe -m unittest discover -s tests -v
"""
import math, os, sqlite3, struct, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import romanas as r
from trilha import miles


def gp(lines, envelope=False, heights=False, empty=False):
    """A GeoPackage geometry holding these lines, built by hand from the published layout."""
    dims = 3 if heights else 2
    def line(pts):
        return struct.pack("<BII", 1, 1002 if heights else 2, len(pts)) + b"".join(struct.pack(f"<{dims}d", *(p if not heights else (*p, 7.0))) for p in pts)
    body = line(lines[0]) if len(lines) == 1 else struct.pack("<BII", 1, 1005 if heights else 5, len(lines)) + b"".join(line(l) for l in lines)
    flags = 1 | (2 if envelope else 0) | (16 if empty else 0)
    return b"GP" + bytes([0, flags]) + struct.pack("<i", 3395) + (struct.pack("<4d", 0, 0, 0, 0) if envelope else b"") + (b"" if empty else body)


class WorldMercator(unittest.TestCase):
    """The file's coordinates are metres on the World Mercator projection (EPSG:3395), which allows for the earth's flattening."""

    def test_origin(self):
        self.assertEqual(r.lonlat(0, 0), (0.0, 0.0))

    def test_known_northing_of_45_degrees(self):
        lon, lat = r.lonlat(0, 5591295.92)
        self.assertAlmostEqual(lat, 45.0, places=6)

    def test_there_and_back(self):
        lon, lat = r.lonlat(*r.mercator(-1.3099, 51.0632))
        self.assertAlmostEqual(lon, -1.3099, places=7)
        self.assertAlmostEqual(lat, 51.0632, places=7)

    def test_is_not_the_projection_of_web_maps(self):
        # read as a web map's coordinates, a point in Wessex would land some 13 miles too far south
        web = math.degrees(2 * math.atan(math.exp(6600000 / 6378137.0)) - math.pi / 2)
        self.assertGreater(r.lonlat(0, 6600000)[1] - web, 0.15)


class GeometryInTheFile(unittest.TestCase):
    def test_reads_a_line(self):
        self.assertEqual(r.parts(gp([[(1.0, 2.0), (3.0, 4.0)]])), [[(1.0, 2.0), (3.0, 4.0)]])

    def test_reads_a_road_drawn_in_several_lines(self):
        self.assertEqual(r.parts(gp([[(1.0, 2.0), (3.0, 4.0)], [(5.0, 6.0), (7.0, 8.0), (9.0, 1.0)]])), [[(1.0, 2.0), (3.0, 4.0)], [(5.0, 6.0), (7.0, 8.0), (9.0, 1.0)]])

    def test_steps_over_the_bounding_box_in_the_header(self):
        self.assertEqual(r.parts(gp([[(1.0, 2.0), (3.0, 4.0)]], envelope=True)), [[(1.0, 2.0), (3.0, 4.0)]])

    def test_leaves_heights_out(self):
        self.assertEqual(r.parts(gp([[(1.0, 2.0), (3.0, 4.0)], [(5.0, 6.0), (7.0, 8.0)]], heights=True)), [[(1.0, 2.0), (3.0, 4.0)], [(5.0, 6.0), (7.0, 8.0)]])

    def test_an_empty_geometry_has_no_lines(self):
        self.assertEqual(r.parts(gp([[]], empty=True)), [])

    def test_refuses_what_is_not_a_line(self):
        point = b"GP" + bytes([0, 1]) + struct.pack("<i", 3395) + struct.pack("<BI2d", 1, 1, 1.0, 2.0)
        with self.assertRaises(ValueError):
            r.parts(point)

    def test_refuses_what_is_not_a_geopackage_geometry(self):
        with self.assertRaises(ValueError):
            r.parts(b"XX" + bytes(40))


class ReadingTheFile(unittest.TestCase):
    def make(self, folder, srs=3395):
        path = os.path.join(folder, "roads.gpkg")
        con = sqlite3.connect(path)
        con.execute("create table gpkg_contents (table_name text, data_type text)")
        con.execute("create table gpkg_geometry_columns (table_name text, column_name text, srs_id integer)")
        con.execute("insert into gpkg_contents values ('roads', 'features')")
        con.execute("insert into gpkg_geometry_columns values ('roads', 'geom', ?)", (srs,))
        con.execute("create table roads (fid integer primary key, geom blob, Name text, Type text, Segment_s text, Itinerary text, Citation text, Bibliograp text, Descriptio text)")
        wessex = [[r.mercator(-1.31, 51.06), r.mercator(-1.80, 51.07)], [r.mercator(-1.80, 51.07), r.mercator(-1.83, 51.09)]]
        africa = [[r.mercator(-5.8, 35.7), r.mercator(-5.3, 35.6)]]
        con.execute("insert into roads values (7, ?, 'Venta-Sorviodunum', 'Secondary Road', 'Conjectured', 'Itinerarium Antonini', 'A. Digitiser', 'Margary 1955', null)", (gp(wessex, envelope=True),))
        con.execute("insert into roads values (8, ?, 'Tingi-Tamuda', 'Main Road', 'Hypothetical', null, 'B. Digitiser', null, 'Straight line conjecture')", (gp(africa),))
        con.commit(); con.close()
        return path

    def test_keeps_only_the_roads_inside_the_box_asked_for(self):
        with tempfile.TemporaryDirectory() as d:
            got = r.read(self.make(d), (-6.6, 49.8, 2.1, 56.2))
        self.assertEqual([(g["fid"], g["part"]) for g in got], [(7, 0), (7, 1)])

    def test_gives_each_line_in_degrees_with_what_the_file_says_of_it(self):
        with tempfile.TemporaryDirectory() as d:
            g = r.read(self.make(d), (-6.6, 49.8, 2.1, 56.2))[0]
        self.assertEqual([[round(v, 5) for v in p] for p in g["line"]], [[-1.31, 51.06], [-1.8, 51.07]])
        self.assertEqual((g["name"], g["rank"], g["certainty"], g["itinerary"], g["by"], g["books"], g["note"]),
                         ("Venta-Sorviodunum", "Secondary Road", "Conjectured", "Itinerarium Antonini", "A. Digitiser", "Margary 1955", ""))

    def test_refuses_a_file_on_another_projection(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                r.read(self.make(d, srs=4326), (-6.6, 49.8, 2.1, 56.2))


def road(name, certainty, *points):
    return dict(name=name, certainty=certainty, line=[list(p) for p in points])


class RoadsJoinedIntoANetwork(unittest.TestCase):
    def test_roads_that_share_an_end_are_joined(self):
        net = r.RoadNet([road("a", "Conjectured", (-2.0, 51.0), (-1.9, 51.0)), road("b", "Conjectured", (-1.9, 51.0), (-1.9, 51.1))], step=0.25)
        self.assertIn((-1.9, 51.1), net.joined_to((-2.0, 51.0)))

    def test_ends_drawn_under_a_metre_apart_are_joined(self):
        net = r.RoadNet([road("a", "Conjectured", (-2.0, 51.0), (-1.9, 51.0)), road("b", "Conjectured", (-1.900004, 51.000003), (-1.9, 51.1))], step=0.25)
        self.assertIn((-1.9, 51.1), net.joined_to((-2.0, 51.0)))

    def test_ends_a_hundred_metres_apart_are_not_joined(self):
        net = r.RoadNet([road("a", "Conjectured", (-2.0, 51.0), (-1.9, 51.0)), road("b", "Conjectured", (-1.9, 51.001), (-1.9, 51.1))], step=0.25)
        self.assertNotIn((-1.9, 51.1), net.joined_to((-2.0, 51.0)))

    def test_a_road_that_ends_on_a_point_of_another_is_joined_there(self):
        net = r.RoadNet([road("a", "Conjectured", (-2.0, 51.0), (-1.9, 51.0), (-1.8, 51.0)), road("b", "Conjectured", (-1.9, 51.0), (-1.9, 51.1))], step=0.25)
        self.assertIn((-1.9, 51.1), net.joined_to((-1.8, 51.0)))

    def test_a_long_stretch_gets_points_no_further_apart_than_the_step(self):
        net = r.RoadNet([road("a", "Conjectured", (-2.0, 51.0), (-1.0, 51.0))], step=0.25)
        self.assertLessEqual(max(mi for links in net.adj.values() for mi, _ in links.values()), 0.25)
        self.assertGreater(len(net.adj), 170)   # 43.5 miles at a quarter mile

    def test_the_length_of_a_road_is_kept(self):
        net = r.RoadNet([road("a", "Conjectured", (-2.0, 51.0), (-1.0, 51.0))], step=0.25)
        self.assertAlmostEqual(sum(mi for links in net.adj.values() for mi, _ in links.values()) / 2, miles([(-2.0, 51.0), (-1.0, 51.0)]), places=1)

    def test_keeping_one_network_drops_the_roads_not_joined_to_it(self):
        net = r.RoadNet([road("britain", "Conjectured", (-2.0, 51.0), (-1.9, 51.0)), road("gaul", "Conjectured", (1.6, 50.7), (1.9, 50.9))], step=0.25)
        net.keep(net.joined_to(net.nearest((-1.95, 51.02))[0]))
        self.assertEqual(net.used(), {0})
        self.assertNotIn((1.6, 50.7), net.adj)

    def test_nearest_point_of_the_roads_with_its_distance(self):
        net = r.RoadNet([road("a", "Conjectured", (-2.0, 51.0), (-1.0, 51.0))], step=0.25)
        node, mi = net.nearest((-2.0, 51.1))
        self.assertEqual(node, (-2.0, 51.0))
        self.assertAlmostEqual(mi, 6.9, places=1)


class WaysByRoad(unittest.TestCase):
    """1 degree of longitude is 43.5 miles at 51 north; 0.1 degree of latitude is 6.9 miles."""
    LONG = [road("Long road", "Conjectured", (-2.5, 51.0), (-1.0, 51.0))]
    HALF = miles([(-1.5, 51.0), (-1.0, 51.0)])   # half a degree along the 51st parallel: 21.7 miles

    def test_follows_a_road_that_runs_between_the_two_places(self):
        w = r.RoadNet(self.LONG, step=0.25).way((-2.0, 51.01), (-1.0, 51.01))
        self.assertGreater(w["on_road"], 40)
        self.assertLess(w["miles"], 45)
        self.assertEqual(w["roads"], ["Long road"])

    def test_goes_straight_when_the_road_leads_elsewhere(self):
        w = r.RoadNet([road("North road", "Conjectured", (-3.0, 51.0), (-3.0, 52.0))], step=0.25).way((-2.0, 51.0), (-1.0, 51.0))
        self.assertEqual((w["on_road"], w["roads"], w["coords"]), (0, [], [[-2.0, 51.0], [-1.0, 51.0]]))
        self.assertAlmostEqual(w["miles"], w["straight"], places=3)

    def test_joins_the_road_ahead_of_the_nearest_point(self):
        # 6.9 miles off the road and bound for a place far along it: a traveller cuts across at a slant
        w = r.RoadNet(self.LONG, step=0.25).way((-2.0, 51.1), (-1.0, 51.0))
        joined = w["coords"][1]
        self.assertTrue(-1.88 < joined[0] < -1.84, joined)
        self.assertAlmostEqual(w["off_a"], miles([(-2.0, 51.1), joined]), places=2)

    def test_with_open_country_as_quick_as_a_road_the_straight_line_wins(self):
        w = r.RoadNet(self.LONG, step=0.25).way((-2.0, 51.1), (-1.0, 51.0), slow=1.0)
        self.assertEqual(w["on_road"], 0)

    def test_does_not_hop_from_road_to_road_across_country(self):
        gap = [road("West piece", "Conjectured", (-2.0, 51.0), (-1.6, 51.0)), road("East piece", "Conjectured", (-1.5, 51.0), (-1.0, 51.0))]
        w = r.RoadNet(gap, step=0.25).way((-2.0, 51.0), (-1.0, 51.0))
        self.assertEqual(w["roads"], ["East piece"])
        self.assertAlmostEqual(w["on_road"], self.HALF, places=2)
        self.assertAlmostEqual(w["off_a"], self.HALF, places=2)

    def test_counts_the_miles_on_each_kind_of_road_and_names_the_roads_in_order(self):
        two = [road("East road", "Hypothetical", (-1.5, 51.0), (-1.0, 51.0)), road("West road", "Conjectured", (-2.0, 51.0), (-1.5, 51.0))]
        w = r.RoadNet(two, step=0.25).way((-2.0, 51.0), (-1.0, 51.0))
        self.assertEqual(w["roads"], ["West road", "East road"])
        self.assertAlmostEqual(w["by_certainty"]["Conjectured"], self.HALF, places=2)
        self.assertAlmostEqual(w["by_certainty"]["Hypothetical"], self.HALF, places=2)

    def test_runs_from_the_first_place_to_the_second_and_its_miles_are_those_of_the_line_drawn(self):
        a, b = (-2.0, 51.1), (-1.0, 50.95)
        w = r.RoadNet(self.LONG, step=0.25).way(a, b)
        self.assertEqual((w["coords"][0], w["coords"][-1]), ([-2.0, 51.1], [-1.0, 50.95]))
        self.assertAlmostEqual(w["miles"], miles(w["coords"]), places=2)
        self.assertAlmostEqual(w["miles"], w["off_a"] + w["on_road"] + w["off_b"], places=6)
        self.assertAlmostEqual(w["straight"], miles([a, b]), places=6)


class WaysThatHoldSteady(unittest.TestCase):
    """A way is worked three times, with open country counted 1.25, 1.5 and 2 times slower than a road.
    Each figure here is the miles that stay on the roads at one of those counts."""

    def test_steady_when_the_miles_on_the_road_hardly_change(self):
        self.assertTrue(r.steady([54.7, 57.6, 59.8]))

    def test_not_steady_when_the_road_is_all_but_dropped_at_one_count(self):
        self.assertFalse(r.steady([2.1, 23.1, 27.2]))

    def test_a_way_that_never_takes_a_road_is_not_a_steady_way(self):
        self.assertFalse(r.steady([0, 0, 0]))

    def test_the_line_is_drawn_at_seven_tenths_of_the_largest(self):
        self.assertTrue(r.steady([7.0, 9.0, 10.0]))
        self.assertFalse(r.steady([6.9, 9.0, 10.0]))


if __name__ == "__main__":
    unittest.main()
