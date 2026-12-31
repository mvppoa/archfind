"""The usual way of sailing ships from their logbooks: passages picked out, the middle course and its breadth, the usual pace, and how far off a ship falls when she is placed by the others. Made-up ships only."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import rotas as R

A, B = (-25, 27, -9, 40), (-40, -16, -22, -9)


def ship(name, lon0, days=20, start=730000, lat0=30, lat1=-10, bend=0.0):
    """One noon a day, straight down the ocean from lat0 to lat1, a degree of longitude west for every four of latitude."""
    return [(name, start + i, lat0 + (lat1 - lat0) * i / days, lon0 - (lat0 - lat1) * i / days / 4 + bend * i) for i in range(days + 1)]


class Usual(unittest.TestCase):
    def test_a_passage_is_from_the_last_noon_in_the_first_waters_to_the_first_in_the_second(self):
        P = R.passages(ship("ann", -20), A, B, range(1, 13), 60)
        self.assertEqual(len(P), 1); self.assertEqual(P[0]["ship"], "ann"); self.assertGreaterEqual(P[0]["track"][0][1], 27); self.assertLess(P[0]["track"][1][1], 28.1); self.assertLessEqual(P[0]["track"][-1][1], -9)

    def test_a_logbook_with_a_hole_or_a_leap_is_two_voyages(self):
        s = ship("ann", -20); self.assertEqual(R.passages(s[:8] + s[16:], A, B, range(1, 13), 60), [])
        far = [(n, d, la, lo - 30 * (i > 9)) for i, (n, d, la, lo) in enumerate(s)]; self.assertEqual(R.passages(far, A, B, range(1, 13), 60), [])

    def test_only_the_months_asked_and_no_passage_longer_than_asked(self):
        s = ship("ann", -20); m = R.date.fromordinal(730000).month
        self.assertEqual(len(R.passages(s, A, B, [m], 60)), 1); self.assertEqual(R.passages(s, A, B, [m % 12 + 1], 60), []); self.assertEqual(R.passages(s, A, B, [m], 10), [])

    def test_ships_that_sailed_together_count_once(self):
        P = [p for n, lon in (("ann", -20), ("bea", -20.4), ("cyd", -16)) for p in R.passages(ship(n, lon), A, B, range(1, 13), 60)]
        self.assertEqual([p["ship"] for p in R.apart(P)], ["ann", "cyd"])

    def test_the_middle_course_and_its_breadth(self):
        P = [p for i in range(9) for p in R.passages(ship(f"s{i}", -20 + (i - 4) * 0.5), A, B, range(1, 13), 60)]
        M = R.middle(P, [20, 0, -8]); self.assertEqual([m["lat"] for m in M], [20, 0, -8])
        self.assertAlmostEqual(M[0]["lon"], -22.5); self.assertAlmostEqual(M[1]["lon"], -27.5); self.assertEqual(M[0]["n"], 9)
        self.assertAlmostEqual(M[0]["lon"] - M[0]["west"], 1.6, 3); self.assertAlmostEqual(M[0]["east"] - M[0]["lon"], 1.6, 3)

    def test_the_usual_share_of_the_time_spent_by_each_latitude(self):
        P = R.passages(ship("even", -20), A, B, range(1, 13), 60); self.assertAlmostEqual(R.shares(P, [20, 10, 0, -8])[1], (20 - 10) / 28, 3)
        slow = [("slow", 730000 + i, la, -20 - i / 4) for i, la in enumerate([30, 28, 24, 20, 16, 12, 8, 6, 5, 4, 3, 2, 1, 0, -4, -8, -10])]          # calms near the line
        Q = R.passages(slow, A, B, range(1, 13), 60); s = R.shares(Q, [20, 8, 0, -8]); self.assertEqual((s[0], s[-1]), (0, 1)); self.assertGreater(s[2] - s[1], 0.4)

    def test_a_ship_placed_by_the_others_and_how_far_off_she_falls(self):
        same = [dict(p, ship=f"s{i}") for i in range(5) for p in R.passages(ship("x", -20), A, B, range(1, 13), 60)]
        self.assertLess(max(R.misses(same, [20, 10, 0, -8])), 1.0)
        off = same[:4] + R.passages(ship("wide", -23), A, B, range(1, 13), 60); m = R.misses(off, [20, 10, 0, -8]); self.assertGreater(max(m), 150); self.assertLess(sorted(m)[len(m) // 2], 60)

    def test_noons_of_a_voyage_at_the_usual_pace_stretched_to_the_days_she_took(self):
        """Ten usual days, 100 km in the first two and 100 in the other eight, sailed in twenty: she is at 100 km after four days."""
        N = R.noons([0, 100, 200], [0, 2, 10], 1000.5, 1020.5)          # days with their fraction: noon is .5
        self.assertEqual(len(N), 19); self.assertEqual(N[0], (1001.5, 25.0)); self.assertEqual(N[3], (1004.5, 100.0)); self.assertAlmostEqual(N[-1][1], 100 + 100 * 15 / 16)
        self.assertEqual(R.noons([0, 10], [0, 1], 5.9, 6.4), [])          # no noon between: none is made up


if __name__ == "__main__":
    unittest.main()
