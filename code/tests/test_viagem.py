"""Tests for tools/viagem.py: who travels, over what ground, by which way and in how many days.
Run: .venv\\Scripts\\python.exe -m unittest discover -s tests -v
"""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import viagem as v
from trilha import miles

COURT = dict(per_day=20, slow=dict(road=1, open=1.5, forest=8, marsh=10, moor=2))
HOST = dict(per_day=15, slow=dict(road=1, open=1.3, forest=2.5, marsh=6, moor=2))
RIDERS = dict(per_day=35, slow=dict(road=1, open=1.2, forest=3, marsh=8, moor=2))
A, B = (-2.0, 51.0), (-1.0, 51.0)                      # about 43.5 miles apart, due east
WOOD = dict(kind="forest", name="a wood", ring=[(-1.6, 50.8), (-1.4, 50.8), (-1.4, 51.2), (-1.6, 51.2)])   # across the straight line
everywhere = lambda p: True


class PointsInAreas(unittest.TestCase):
    def test_a_point_inside(self):
        self.assertTrue(v.inside((-1.5, 51.0), WOOD["ring"]))

    def test_a_point_outside(self):
        self.assertFalse(v.inside((-1.3, 51.0), WOOD["ring"]))

    def test_ground_is_the_kind_of_the_area_it_lies_in(self):
        self.assertEqual(v.ground_at((-1.5, 51.0), [WOOD]), "forest")

    def test_ground_outside_every_area_is_open(self):
        self.assertEqual(v.ground_at((-1.3, 51.0), [WOOD]), "open")


class LandFromPlaces(unittest.TestCase):
    """No coastline is in the collection: ground counts as land when a named place lies within reach of it."""

    def setUp(self):
        self.land = v.Land([(-1.0, 51.0), (-1.2, 51.1)], reach=3.0)

    def test_beside_a_place_is_land(self):
        self.assertTrue(self.land((-1.02, 51.01)))

    def test_far_from_any_place_is_not(self):
        self.assertFalse(self.land((-1.0, 50.8)))

    def test_just_past_the_reach_is_not(self):
        self.assertFalse(self.land((-1.0, 51.0 + 3.3 / 69.05)))


class LandFarNorth(unittest.TestCase):
    def test_a_point_within_reach_is_land_however_narrow_the_degrees_of_longitude(self):
        place, point = (0.069, 56.33), (0.1446, 56.33)          # 2.9 miles apart, two cells of the lookup apart at this latitude
        self.assertLess(miles([place, point]), 3.0)
        self.assertTrue(v.Land([place], reach=3.0)(point))

    def test_a_point_out_of_reach_far_north_is_not_land(self):
        self.assertFalse(v.Land([(0.069, 56.33)], reach=3.0)((0.155, 56.33)))


class WaysAcrossCountry(unittest.TestCase):
    def test_open_country_gives_nearly_the_straight_line(self):
        w = v.Country(everywhere, []).route(A, B, COURT)
        self.assertLess(w["miles"], miles([A, B]) * 1.04)
        self.assertGreaterEqual(w["miles"], miles([A, B]) - 0.01)

    def test_the_way_starts_and_ends_at_the_two_places(self):
        w = v.Country(everywhere, []).route(A, B, COURT)
        self.assertEqual([tuple(w["coords"][0]), tuple(w["coords"][-1])], [A, B])

    def test_the_court_goes_round_a_forest(self):
        w = v.Country(everywhere, [WOOD]).route(A, B, COURT)
        self.assertLess(w["by_ground"].get("forest", 0), 0.6)
        self.assertGreater(w["miles"], miles([A, B]) * 1.15)

    def test_an_army_goes_through_it(self):
        w = v.Country(everywhere, [WOOD]).route(A, B, HOST)
        self.assertGreater(w["by_ground"]["forest"], 7)
        self.assertLess(w["miles"], miles([A, B]) * 1.04)

    def test_the_sea_is_never_crossed(self):
        dry = lambda p: not (-1.6 < p[0] < -1.4 and p[1] < 51.2)       # an inlet from the south across the line
        w = v.Country(dry, []).route(A, B, RIDERS)
        self.assertTrue(all(dry(p) for p in w["coords"]))
        self.assertGreater(w["miles"], miles([A, B]) * 1.1)

    def test_a_place_on_the_shore_can_still_be_left(self):
        dry = lambda p: p[0] > -1.98                                    # A itself falls just outside the land
        w = v.Country(dry, []).route(A, B, COURT)
        self.assertLess(w["miles"], miles([A, B]) * 1.05)

    def test_a_road_near_the_line_is_taken(self):
        road = dict(name="the street", certainty="Conjectured", line=[(-1.95, 51.04), (-1.05, 51.04)])
        w = v.Country(everywhere, [], [road]).route(A, B, COURT)
        self.assertGreater(w["by_ground"]["road"], 30)
        self.assertEqual(w["roads"], ["the street"])

    def test_a_road_carries_the_court_through_a_forest(self):
        road = dict(name="the street", certainty="Conjectured", line=[(-1.95, 51.0), (-1.05, 51.0)])
        w = v.Country(everywhere, [WOOD], [road]).route(A, B, COURT)
        self.assertLess(w["miles"], miles([A, B]) * 1.05)
        self.assertLess(w["by_ground"].get("forest", 0), 0.6)

    def test_a_place_inside_a_marsh_is_still_reached(self):
        fen = dict(kind="marsh", name="a fen", ring=[(-1.2, 50.9), (-0.8, 50.9), (-0.8, 51.1), (-1.2, 51.1)])
        w = v.Country(everywhere, [fen]).route(A, B, COURT)
        self.assertGreater(w["by_ground"]["marsh"], 5)

    def test_the_miles_by_ground_add_up_to_the_whole(self):
        w = v.Country(everywhere, [WOOD]).route(A, B, HOST)
        self.assertAlmostEqual(sum(w["by_ground"].values()), w["miles"], places=6)


class DaysOnTheWay(unittest.TestCase):
    def test_days_are_the_counted_miles_over_a_day_s_miles(self):
        w = v.Country(everywhere, []).route(A, B, COURT)
        self.assertAlmostEqual(w["days"], w["counted"] / 20, places=6)

    def test_open_country_counts_for_more_than_its_miles(self):
        w = v.Country(everywhere, []).route(A, B, COURT)
        self.assertAlmostEqual(w["counted"], w["miles"] * 1.5, delta=0.5)

    def test_riders_are_quicker_than_the_court(self):
        land = v.Country(everywhere, [])
        self.assertLess(land.route(A, B, RIDERS)["days"], land.route(A, B, COURT)["days"] / 2)

    def test_whole_days_are_rounded_up_and_a_short_way_is_within_a_day(self):
        self.assertEqual(v.days_text(0.4), "within a day")
        self.assertEqual(v.days_text(1.0), "1 day")
        self.assertEqual(v.days_text(2.2), "3 days")


class GroundHeCouldReach(unittest.TestCase):
    """Between two records a few days apart: every point he could go to from the first and still be at the second in time."""

    def setUp(self):
        self.land = v.Country(everywhere, [])
        self.c, self.e = (-1.5, 51.0), (-1.5 + 10 / 43.45, 51.0)      # e lies about 10 miles east of c

    def test_a_point_is_in_the_field_with_the_days_it_takes(self):
        f = self.land.field(self.c, COURT, 1.0)
        near = min(f, key=lambda p: miles([p, self.e]))
        self.assertLess(miles([near, self.e]), 1.0)
        self.assertAlmostEqual(f[near], 10 * 1.5 / 20, delta=0.1)

    def test_a_point_too_far_for_the_days_is_not(self):
        f = self.land.field(self.c, COURT, 0.5)                       # half a day: 10 counted miles, under 7 of open country
        self.assertTrue(all(miles([self.c, p]) < 8 for p in f))

    def test_riders_reach_further_than_the_court(self):
        self.assertGreater(len(self.land.field(self.c, RIDERS, 0.5)), 2 * len(self.land.field(self.c, COURT, 0.5)))

    def test_the_sea_is_not_in_the_field(self):
        dry = lambda p: p[1] > 50.95
        self.assertTrue(all(p[1] > 50.94 for p in v.Country(dry, []).field(self.c, COURT, 1.0)))

    def test_reach_keeps_only_points_that_leave_time_for_the_rest_of_the_way(self):
        pts = self.land.reach(self.c, self.e, COURT, 2.0)
        self.assertTrue(pts and all(p[2] + p[3] <= 2.0 + 1e-6 for p in pts))

    def test_reach_grows_with_the_days_allowed(self):
        self.assertGreater(len(self.land.reach(self.c, self.e, COURT, 3.0)), len(self.land.reach(self.c, self.e, COURT, 1.5)))

    def test_reach_is_empty_when_the_days_do_not_cover_the_way(self):
        self.assertEqual(self.land.reach(self.c, self.e, COURT, 0.5), [])


class StretchesOfAWay(unittest.TestCase):
    """A way told stretch by stretch: so many miles over open country, so many along a road, and what it passes."""

    def setUp(self):
        road = dict(name="the street", certainty="Conjectured", line=[(-1.95, 51.04), (-1.05, 51.04)])
        self.w = v.Country(everywhere, [], [road]).route(A, B, COURT)
        self.runs = v.stretches(self.w["steps"])

    def test_the_steps_add_up_to_the_way(self):
        self.assertAlmostEqual(sum(s["miles"] for s in self.w["steps"]), self.w["miles"], places=6)

    def test_the_steps_run_from_one_end_to_the_other(self):
        self.assertEqual((tuple(self.w["steps"][0]["coords"][0]), tuple(self.w["steps"][-1]["coords"][-1])), (A, B))

    def test_a_way_by_a_road_is_open_country_then_the_road_then_open_country(self):
        self.assertEqual([s["ground"] for s in self.runs], ["open", "road", "open"])

    def test_a_road_stretch_carries_the_name_of_the_road(self):
        self.assertEqual(self.runs[1]["road"], "the street")

    def test_the_stretches_add_up_to_the_way(self):
        self.assertAlmostEqual(sum(s["miles"] for s in self.runs), self.w["miles"], places=6)

    def test_each_stretch_begins_where_the_one_before_ends(self):
        for a, b in zip(self.runs, self.runs[1:]):
            self.assertEqual(a["coords"][-1], b["coords"][0])

    def test_a_scrap_of_ground_is_folded_into_its_neighbour(self):
        steps = [dict(ground="open", road=None, miles=4.0, coords=[(0, 0), (1, 0)]), dict(ground="marsh", road=None, miles=0.1, coords=[(1, 0), (2, 0)]),
                 dict(ground="open", road=None, miles=3.0, coords=[(2, 0), (3, 0)])]
        runs = v.stretches(steps, least=0.3)
        self.assertEqual([(s["ground"], round(s["miles"], 1)) for s in runs], [("open", 7.1)])

    def test_directions_number_the_stretches_and_name_the_ends(self):
        lines = v.directions(self.runs, "A", "B", passed=lambda coords: [], area=lambda p, kind: "")
        self.assertEqual(len(lines), 3)
        self.assertTrue(lines[0]["text"].startswith("From A, "))
        self.assertTrue(lines[-1]["text"].endswith(" to B."))

    def test_directions_name_the_road_and_the_places_passed(self):
        lines = v.directions(self.runs, "A", "B", passed=lambda coords: ["Ham", "Stoke"], area=lambda p, kind: "")
        self.assertIn("along the Roman road the file calls the street", lines[1]["text"])
        self.assertIn("past Ham and Stoke", lines[1]["text"])

    def test_directions_name_the_forest_or_marsh_crossed(self):
        steps = [dict(ground="marsh", road=None, miles=4.0, coords=[(0, 0), (1, 0)])]
        lines = v.directions(v.stretches(steps), "A", "B", passed=lambda coords: [], area=lambda p, kind: "the Levels")
        self.assertIn("4.0 miles through marsh (the Levels)", lines[0]["text"])


class HeatOfRaids(unittest.TestCase):
    def test_raids_fade_with_distance_and_stop_at_the_reach(self):
        pts = v.raid_points((-2.9, 51.06), reach=15, land=everywhere)
        far = max(miles([(-2.9, 51.06), p["c"]]) for p in pts)
        self.assertLessEqual(far, 15)
        near = min(pts, key=lambda p: miles([(-2.9, 51.06), p["c"]]))
        edge = max(pts, key=lambda p: miles([(-2.9, 51.06), p["c"]]))
        self.assertGreater(near["w"], edge["w"])

    def test_no_raid_at_sea(self):
        pts = v.raid_points((-2.9, 51.06), reach=15, land=lambda p: p[1] < 51.1)
        self.assertTrue(all(p["c"][1] < 51.1 for p in pts))


if __name__ == "__main__":
    unittest.main()
