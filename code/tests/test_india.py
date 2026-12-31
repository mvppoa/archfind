"""The shelf of India and Pakistan: its paces, wording and places are its own, and the European shelves stay as they were."""
import os, sys, unittest
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(R, "trail", "kit"))
import continente


class India(unittest.TestCase):
    def cfg(self, year, **own): return continente.person("india", year, **dict(dict(name="X", person="X"), **own))

    def test_paces_are_those_of_indian_marches(self):
        p = self.cfg(1550)["parties"]
        self.assertEqual((p["court"]["per_day"], p["army"]["per_day"], p["riders"]["per_day"]), (17, 20, 50))
        self.assertIn("Akbar", p["court"]["why"]); self.assertIn("foot", p); self.assertIn("boat", p)

    def test_the_roads_are_not_said_to_be_european(self):
        c = self.cfg(1550); self.assertIn("India", c["roads_note"]); self.assertNotIn("France", c["days_note"]); self.assertEqual(c["base"], "india")
        w, s, e, n = c["box"]; self.assertTrue(w < 65 and e > 90 and s < 8.1 and n > 35)

    def test_railways_come_only_late(self):
        self.assertLess(self.cfg(1840)["parties"]["court"]["per_day"], 60); self.assertGreater(self.cfg(1890)["parties"]["court"]["per_day"], 200)

    def test_people_who_did_not_rule_have_no_court(self):
        c = self.cfg(1830, kind="scholar"); self.assertNotIn("court", c["parties"]["court"]["name"].lower())

    def test_europe_is_unchanged(self):
        c = continente.person("france", 1550, name="X", person="X"); self.assertEqual(c["parties"]["court"]["per_day"], 35); self.assertNotIn("foot", c["parties"]); self.assertIn("France", c["days_note"])

    def test_places_have_no_double_and_lie_in_the_box(self):
        import leitor
        K = leitor.Life("india"); w, s, e, n = continente.INDIA["box"]
        self.assertGreater(len(K.places), 120)
        for p in K.places.values():
            if p["cc"] in ("IN", "PK", "BD", "NP", "AF"): self.assertTrue(w < p["c"][0] < e and s < p["c"][1] < n, p["id"])
        self.assertFalse([r["name"] for r in K.roads if r.get("src")], "a key named in a road would count as read for every life")


if __name__ == "__main__": unittest.main()
