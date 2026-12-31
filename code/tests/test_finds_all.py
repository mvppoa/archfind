"""The possible finds of every great person of the site, whoever's builder made them: the same fields, words that stand, a day of the trail, pages to check.
Run: .venv/Scripts/python.exe -X utf8 -B -m unittest tests.test_finds_all"""
import json, pathlib, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]; S = ROOT / "site" / "public"; sys.path.insert(0, str(ROOT / "tools"))
J = lambda f: json.loads((S / f).read_text(encoding="utf-8"))
LINES = [t for t in J("trails.json") if t["id"] != "hopkins-1645"]
STATES = {"open", "near", "found", "lost"}


class EveryPerson(unittest.TestCase):
    def test_everybody_has_possible_finds(self):
        self.assertEqual([t["id"] for t in LINES if not (S / f"trail-{t['id']}-finds.json").exists()], [])

    def test_each_place_has_a_day_reasons_words_and_a_page(self):
        for t in LINES:
            F, T = J(f"trail-{t['id']}-finds.json"), J(t["file"]); lo, hi = T["days"].get("first") or T["days"]["born"], T["days"].get("last") or T["days"]["died"]; ids = [p["id"] for p in F["places"]]
            self.assertEqual(len(ids), len(set(ids)), t["id"]); self.assertGreaterEqual(len(ids), 5, t["id"])
            for p in F["places"]:
                with self.subTest(who=t["id"], place=p["id"]):
                    self.assertIn(p["state"], F["states"]); self.assertTrue(lo <= p["d"] <= hi); self.assertTrue(p["quotes"] and p["for"]); self.assertEqual(len(p["c"]), 2); self.assertGreater(p["km"], 0)
                    for l in (t.get("languages") or {"en": 1}):
                        self.assertTrue(p["n"][l] and p["why"][l] and p["now"][l], l)
                    self.assertTrue(all(x["url"].startswith(("https://", "http://")) for x in p.get("pages", [])))

    def test_the_law_is_told_for_everybody(self):
        for t in LINES:
            F = J(f"trail-{t['id']}-finds.json"); self.assertTrue(F["law"] and F["intro"] and F["states"], t["id"])


if __name__ == "__main__":
    unittest.main()
