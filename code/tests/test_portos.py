"""trail/kit/portos.py. Run: .venv/Scripts/python.exe -X utf8 -B -m unittest tests.test_portos"""
import pathlib, sys, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "trail" / "kit"))
import portos
from reinos import PORTS_1200 as P


class Havens(unittest.TestCase):
    def go(self, a, b): return portos.pair(a, b, P)
    def test_london_to_arras_is_by_dover(self): self.assertEqual(self.go(((-0.12, 51.5), "GB"), ((2.78, 50.29), "FR")), ("Dover", "Wissant"))
    def test_winchester_to_caen_is_by_portsmouth(self): self.assertEqual(self.go(((-1.31, 51.06), "GB"), ((-0.37, 49.18), "FR"))[0], "Portsmouth")
    def test_winchester_to_bordeaux_goes_round_brittany_or_through_normandy(self): self.assertEqual(self.go(((-1.31, 51.06), "GB"), ((-0.58, 44.84), "FR"))[0], "Portsmouth")
    def test_pembroke_to_waterford(self): self.assertEqual(self.go(((-4.92, 51.68), "GB"), ((-7.11, 52.26), "IE")), ("Milford Haven", "Waterford Harbour"))
    def test_chester_to_dublin(self): self.assertEqual(self.go(((-2.89, 53.19), "GB"), ((-6.27, 53.34), "IE"))[1], "Dublin Bay")


if __name__ == "__main__": unittest.main()
