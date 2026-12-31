"""The great people of France, Spain and Portugal, made in batches with trail/kit/mundo.py. Each keeps the rules of tests/test_vidas_mundo.py.
tests/iberia_franca.txt names what must hold: id | died | first place | last place | fewest stops | fewest finds | fewest passages by sea.
Run: .venv/Scripts/python.exe -X utf8 -B -m unittest tests.test_iberia_franca        (IBERIA=odo,rudolph tests only those)"""
import json, math, os, pathlib, sys, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from tests import test_vidas_mundo as mundo
from tests.test_vidas_mundo import ROOT, SITE, chao
only = [x for x in os.environ.get("IBERIA", "").split(",") if x]
WANT = {p[0]: p[1:] for p in ([x.strip() for x in l.split("|")] for l in (ROOT / "tests" / "iberia_franca.txt").read_text(encoding="utf-8").splitlines() if l.strip() and l[0] != "#")}


def km(a, b):
    """Kilometres on the round earth, also over the date line. (chao.km measures on a flat map, which is too long over an ocean, and a way over the line runs on past 180 degrees.)"""
    x, y, u, v = map(math.radians, (*a[:2], *b[:2])); return 12742 * math.asin(math.sqrt(math.sin((v - y) / 2) ** 2 + math.cos(y) * math.cos(v) * math.sin((u - x) / 2) ** 2))


class One(mundo.World):
    def test_no_day_puts_the_person_in_two_distant_places(self):
        """From 1840 on steamers, and from 1855 on trains, went by day and by night: up to 600 km a day."""
        t = self.K.time; no = lambda iso: t.no(*map(int, iso.split("-"))); one = [s for s in self.S if s["days"] == 1]; sea = {(l["a"], l["b"]) for l in self.T["legs"] if l["sea"]}
        top = lambda a, b: 600 if a["lo"] >= "1855" or a["lo"] >= "1840" and (a["id"], b["id"]) in sea else mundo.SPEED
        self.assertEqual([(a["id"], b["id"]) for a, b in zip(one, one[1:]) if km(a["c"], b["c"]) > top(a, b) * max(1, no(b["lo"]) - no(a["lo"]))], [])

    def test_from_birth_to_grave(self):
        died = self.by[self.K.cfg["died"]]; self.assertEqual((died["lo"], self.S[0]["label"], self.S[-1]["label"]), tuple(self.want[:3])); self.assertEqual(self.T["days"]["died"], died["lo"]); self.assertGreaterEqual(len(self.S), int(self.want[3]))

    def test_the_days_are_covered_once_and_the_guess_was_measured(self):
        t = self.K.time; no = lambda iso: t.no(*map(int, iso.split("-"))); g = self.T["days"]["segments"]; self.assertEqual((g[0]["a"], g[-1]["b"]), (self.T["days"]["first"], self.T["days"]["last"]))
        for a, b in zip(g, g[1:]): self.assertEqual(no(b["a"]), no(a["b"]) + 1)
        near = sum(no(s["hi"]) - no(s["lo"]) <= 366 for s in self.S if s["id"] not in (self.K.cfg.get("not_alive") or []))          # many poets and ministers of China are known to be in a town for some years only: such records cannot test the guess
        n = self.T["days"]["error"]["n"]; self.assertGreaterEqual(n, 3); self.assertGreater(n, min(15, len(self.S) // 2 - 1, near // 2 - 1)); self.assertIn(" km", self.T["days"]["error"]["text"])

    def test_every_move_has_a_way_that_joins_its_two_places(self):
        """As in test_vidas_mundo, but over an ocean the sum of the short stretches may lie 6 per cent off the whole way, and a man who went home over the sea in between has a long way round."""
        home = {("chatham", "quebec08"), ("almazan", "barcelona"), ("provence", "nice"), ("mingzhou", "taizhou")}          # Champlain sailed to France and back between the two; Peter the Cruel rode to Seville for his fleet; Charles V went home to Spain by sea and came back; Emperor Gaozong fled out to sea round the islands of Zhoushan
        for a, b in zip(self.S, self.S[1:]):
            if km(a["c"], b["c"]) < 0.5: continue
            l = next(x for x in self.T["legs"] if (x["a"], x["b"]) == (a["id"], b["id"])); tv = l["routes"][0]["travel"]; way = tv["coords"]; far = l["sea"] and tv["km"] > 3000
            self.assertLess(km(way[0], a["c"]), 2, l["id"]); self.assertLess(km(way[-1], b["c"]), 2, l["id"]); self.assertGreaterEqual(tv["km"] * 1.01 + 1, km(a["c"], b["c"]), l["id"]); self.assertTrue(tv["directions"], l["id"])
            if (a["id"], b["id"]) not in home: self.assertLess(tv["km"], 60 + 3.2 * km(a["c"], b["c"]), f"{a['id']} to {b['id']}: a long way round")
            self.assertAlmostEqual(sum(d["km"] for d in tv["directions"]), tv["km"], delta=max(3, tv["km"] * (0.06 if far else 0.03)), msg=l["id"])

    def test_the_sea(self):
        self.want = [*self.want[:5], self.want[4], int(self.want[5])]; super().test_the_sea()

    def test_the_finds(self):
        self.want = [*self.want[:5], int(self.want[4])]; super().test_the_finds()

    def test_the_register_has_the_person(self):
        p = next(x for x in json.loads((SITE / "people.json").read_text(encoding="utf-8"))["people"] if x["id"] == self.id); self.assertTrue(set(p["nations"]) & {"France", "Spain", "Portugal", "India", "Pakistan", "China"}); self.assertEqual(p["sex"] == "f", bool(self.T["lead"].get("woman")))
        if p.get("crown"): self.assertLessEqual(p["crown"][1], p["crown"][2]); back = self.T.get("year_shift", 0); self.assertLessEqual(int(self.S[0]["lo"][:4]) - back, p["crown"][2]); self.assertGreaterEqual(int(self.want[0][:4]) - back, p["crown"][1])


for i, w in WANT.items():
    if not only or i in only: globals()[f"Test_{i.replace('-', '_')}"] = type(f"Test_{i.replace('-', '_')}", (One, unittest.TestCase), dict(id=i, want=w))
if __name__ == "__main__": unittest.main()
