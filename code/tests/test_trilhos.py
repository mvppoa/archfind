"""The railways of a life of the 1800s: only lines already open are used, and a place far from a station is reached by road first."""
import pathlib, sys, unittest
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parents[1] / "trail" / "kit")]
import trilhos
L = trilhos.read(["Great Western | 1838 | Paddington@-0.176,51.516; Slough@-0.592,51.512; Reading@-0.972,51.459", "Windsor branch | 1849 | Slough@-0.592,51.512; Windsor@-0.610,51.485", "South Western | 1840 | Nine Elms@-0.132,51.480; Gosport@-1.128,50.799"])


class Rails(unittest.TestCase):
    def test_a_line_not_yet_open_is_not_used(self):
        r = trilhos.route(L, [-0.142, 51.501], [-0.604, 51.484], 1842); self.assertEqual([s for s in r["stations"]], ["Paddington", "Slough"]); self.assertEqual(r["lines"], ["Great Western"])
        r = trilhos.route(L, [-0.142, 51.501], [-0.604, 51.484], 1850); self.assertEqual(r["stations"][-1], "Windsor"); self.assertEqual(r["lines"], ["Great Western", "Windsor branch"])

    def test_no_railway_before_the_first_one_and_none_where_it_leads_nowhere(self):
        self.assertIsNone(trilhos.route(L, [-0.142, 51.501], [-0.604, 51.484], 1837)); self.assertIsNone(trilhos.route(L, [-3.19, 55.95], [-3.40, 56.4], 1870))

    def test_a_short_way_stays_on_the_road(self):
        self.assertIsNone(trilhos.route(L, [-0.142, 51.501], [-0.150, 51.505], 1850))

    def test_miles_are_those_of_the_line(self):
        r = trilhos.route(L, [-0.176, 51.516], [-0.972, 51.459], 1850); self.assertAlmostEqual(r["miles"], 34.8, delta=1.5); self.assertEqual(r["coords"][0], [-0.176, 51.516])


if __name__ == "__main__": unittest.main()
