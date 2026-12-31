"""trail/kit/lugares.py: puts the place names of a printed itinerary on the map.
Run: .venv/Scripts/python.exe -X utf8 -B -m unittest tests.test_lugares"""
import pathlib, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "trail" / "kit"))
import lugares


class Places(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.L = lugares.Atlas([("westminster", "Westminster", -0.1246, 51.4998, "GB"), ("clarendon", "Clarendon", -1.742, 51.069, "GB")], countries=("GB", "FR"))

    def where(self, *rows):
        return [(r["name"], r["key"]) if r else None for r in self.L.follow([(d, n) for d, n in rows])]

    def test_a_name_borne_by_many_towns_is_the_one_on_the_road(self):
        got = self.L.follow([("1300-05-01", "Newcastle-upon-Tyne"), ("1300-05-02", "Newton"), ("1300-05-03", "Durham")]); self.assertTrue(-2.2 < got[1]["c"][0] < -1.2 and 54.4 < got[1]["c"][1] < 55.4, got[1])

    def test_a_slip_of_the_reading_machine_is_mended_from_the_hand_list(self):
        self.assertEqual(self.where(("1300-05-01", "Westmiuster"), ("1300-05-02", "W estminster")), [("Westminster", "westminster")] * 2)

    def test_a_town_no_rider_could_reach_is_left_out(self):
        got = self.L.follow([("1300-05-01", "Westminster"), ("1300-05-02", "Carlisle"), ("1300-05-03", "Westminster"), ("1300-05-04", "Westminster")]); self.assertIsNone(got[1]); self.assertEqual(got[2]["key"], "westminster")

    def test_words_that_are_no_place_find_nothing(self):
        self.assertEqual(self.where(("1300-05-01", "Westminster"), ("1300-05-02", "Qzxvv Bbrrt")), [("Westminster", "westminster"), None])


class Gazetteer(unittest.TestCase):
    """trail/iberia-france/work/lugares.py: the town meant by a name of the hand list. In December 2026 Milan, Florence and Simancas had been put on hamlets and a street quarter of the same name."""
    @classmethod
    def setUpClass(cls):
        import importlib.util
        spec = importlib.util.spec_from_file_location("lista", ROOT / "trail" / "iberia-france" / "work" / "lugares.py"); cls.M = importlib.util.module_from_spec(spec); spec.loader.exec_module(cls.M)

    def near(self, name, cc, x, y):
        got = self.M.pick(name, cc)[0]; self.assertLess(lugares.miles(got, (x, y)), 5, (name, got))

    def test_a_quarter_of_a_city_does_not_stand_for_the_town(self): self.near("Simancas", "ES", -4.829, 41.591)

    def test_the_name_in_its_own_tongue_finds_the_city(self): self.near("Milano", "IT", 9.19, 45.464); self.near("Firenze", "IT", 11.25, 43.77)

    def test_every_place_of_the_lists_is_where_the_gazetteer_has_it(self):
        for shelf, name, x, y in [("france", "milan", 9.19, 45.464), ("france", "milano", 9.19, 45.464), ("france", "florence", 11.25, 43.77), ("france", "stmaixent", -0.21, 46.41), ("spain", "simancas", -4.829, 41.591), ("spain", "buitrago", -3.637, 40.993), ("spain", "roda", 0.529, 42.285)]:
            r = next(l.split("|") for l in open(ROOT / "trail" / shelf / "places.txt", encoding="utf-8") if l.startswith(name + " |")); c = [float(v) for v in r[3].split()]
            self.assertLess(lugares.miles(c, (x, y)), 5, (shelf, name, c))


if __name__ == "__main__":
    unittest.main()
