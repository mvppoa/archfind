"""Ways and passages of an English life beyond Britain, France and Belgium: trail/kit/fora.py."""
import pathlib, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT / "trail" / "kit"), str(ROOT / "tools")]
import fora

P = dict(name="A court on the move", per_day=20, slow=dict(road=1, open=1.4, forest=2, marsh=3, moor=2))
RIBE, ISEFJORD, SANDWICH, VIBORG = [8.77, 55.33], [11.75, 56.02], [1.341, 51.275], [9.40, 56.45]


class Abroad(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.A = fora.Abroad([-8, 48, 15, 60], [dict(name="The Army Road", line=[VIBORG, [9.47, 55.5], RIBE])], cell=0.08)

    def test_a_way_by_land_is_told_in_miles_and_takes_the_road(self):
        w = self.A.land(VIBORG, RIBE, P, "court", ("Viborg", "Ribe")); self.assertEqual(w["roads"], ["The Army Road"]); self.assertGreater(w["miles"], 75); self.assertLess(w["miles"], 120)
        self.assertAlmostEqual(sum(w["by_ground"].values()), w["miles"], delta=0.5); self.assertIn("miles", w["text"]); self.assertNotIn(" km", w["text"] + " ".join(d["text"] for d in w["directions"])); self.assertEqual(w["coords"][0], VIBORG); self.assertEqual(w["coords"][-1], RIBE)
        self.assertEqual({"coords", "miles", "days", "days_text", "party", "by_ground", "roads", "text", "check", "fits", "directions", "why_way"}, set(w))

    def test_a_passage_goes_round_the_land(self):
        w = self.A.sea(SANDWICH, ISEFJORD, ("Sandwich", "the Isefjord")); self.assertGreater(w["nm"], 600); self.assertGreater(max(y for _, y in w["coords"]), 57.5)          # round the Skaw, not over Jutland
        self.assertEqual({"coords", "nm", "approach", "courses", "directions"}, set(w)); self.assertTrue(w["directions"][-1]["text"].endswith("to the Isefjord."))

    def test_two_places_in_one_town_make_a_straight_line(self):
        w = self.A.land(RIBE, [8.775, 55.332], P, "court", ("Ribe", "the church")); self.assertLess(w["miles"], 1); self.assertEqual(len(w["coords"]), 2)


if __name__ == "__main__": unittest.main()
