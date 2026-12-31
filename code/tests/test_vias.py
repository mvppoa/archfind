"""trail/kit/vias.py. Run: .venv/Scripts/python.exe -X utf8 -B -m unittest tests.test_vias"""
import pathlib, random, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT / "trail" / "kit"), str(ROOT / "tools")]
import viagem, vias

random.seed(4); PTS = [(x / 20, 51 + y / 30) for x in range(-20, 21) for y in range(0, 31)]
ROADS = [dict(name="up", certainty="", line=[(-0.9, 51.1), (0.0, 51.5), (0.9, 51.9)]), dict(name="over", certainty="", line=[(-0.8, 51.9), (0.0, 51.5), (0.8, 51.1)])]
AREAS = [dict(name="wood", kind="forest", ring=[(-0.4, 51.2), (-0.1, 51.2), (-0.1, 51.45), (-0.4, 51.45)])]
P = dict(per_day=20, slow=dict(road=1, open=1.4, forest=2.5, marsh=3, moor=2))


class SameWays(unittest.TestCase):
    def test_the_way_is_as_cheap_as_that_of_the_full_search(self):
        A, B = (c(viagem.Land(PTS, 3.0), AREAS, ROADS, cell=1.0, lat=51.5) for c in (viagem.Country, vias.Country))
        for _ in range(25):
            p, q = ((random.uniform(-0.9, 0.9), random.uniform(51.1, 51.9)) for _ in range(2)); x, y = A.route(p, q, P), B.route(p, q, P)
            self.assertAlmostEqual(x["counted"], y["counted"], delta=0.012 * x["counted"] + 1e-6)

    def test_the_module_is_left_as_it_was(self):
        import heapq; self.assertIs(viagem.heapq, heapq)


if __name__ == "__main__": unittest.main()
