"""The lives made with trail/kit/mundo.py: each one named in LIVES is checked in the same way, from the files on the site.
Run: .venv/Scripts/python.exe -X utf8 -B -m unittest tests.test_vidas_mundo        (or tests.test_vidas_mundo.Test_akbar for one)"""
import csv, json, math, os, pathlib, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT / "trail" / "kit"), str(ROOT / "tools")]
import chao, leitor
SITE = ROOT / "site" / "public"
# id: (born, died) as told on the page, first place, last place, fewest stops, fewest finds, passages by sea at least
LIVES = {"qin-shi-huang": ("1 January to 28 February 259 BC", "12 July to 10 September 210 BC", "Handan", "Mount Li", 60, 15, 0),
         "alexander": ("15 July to 31 October 356 BC", "11 June 323 BC", "Pella", "Alexandria", 100, 20, 1),
         "genghis-khan": ("some day in 1162", "25 August 1227", "Deli'un-boldaq", "the grave", 90, 15, 0),
         "ogedei-khan": ("1 February 1186 to 10 January 1187", "11 December 1241", "his father's camp", "the grave", 70, 15, 0),
         "toyotomi-hideyoshi": ("2 February 1536 to 27 March 1537", "18 September 1598", "Nakamura, Owari", "Amidagamine", 100, 15, 6),
         "akbar": ("15 October 1542", "15 October 1605", "Umarkot", "Sikandra", 230, 18, 0),
         "cleopatra": ("1 September 70 BC to 12 August 69 BC", "10 to 12 August 30 BC", "the palace", "her tomb", 60, 18, 12),
         "mansa-musa": ("some day from 1280 to 1295", "1 May to 31 December 1337", "The Mandinka country", "His capital, not yet found", 50, 20, 0),
         "yi-sun-sin": ("28 April 1545", "16 December 1598", "Geoncheon-dong, Seoul", "Geumseong hill, Asan", 200, 15, 100)}
SPEED = 260          # km a day: nobody travelled farther between two days that are both on record


class World:
    @classmethod
    def setUpClass(cls):
        J = lambda n: json.loads((SITE / n).read_text(encoding="utf-8")); cls.K = leitor.Life(cls.id); cls.T = J(f"trail-{cls.id}.json"); cls.F = J(f"trail-{cls.id}-finds.json"); cls.R = J(cls.T["roman"]["file"]); cls.S = cls.T["stops"]; cls.by = {s["id"]: s for s in cls.S}

    def test_every_quotation_stands_in_its_saved_text(self):
        self.assertEqual(self.K.problems(), [])

    def test_from_birth_to_grave(self):
        self.assertEqual((self.S[0]["when"], self.S[0]["label"], self.S[-1]["label"]), (self.want[0], self.want[2], self.want[3])); died = next(s for s in self.S if s["lo"] == self.T["days"]["died"] and s["id"] == self.K.cfg["died"]); self.assertEqual(died["when"], self.want[1]); self.assertGreaterEqual(len(self.S), self.want[4])

    def test_stops_stand_in_order_with_words_people_and_limits(self):
        self.assertEqual([s["n"] for s in self.S], list(range(1, len(self.S) + 1))); self.assertEqual([s["lo"] for s in self.S], sorted(s["lo"] for s in self.S)); self.assertEqual(len(self.by), len(self.S))
        for s in self.S: self.assertTrue(s["what"] and s["quotes"] and s["limits"] and s["lo"] <= s["hi"], s["id"]); self.assertTrue(all(q[0] and q[1] in self.T["sources"] and q[2] for q in s["quotes"]), s["id"])
        for p in self.T["people"][1:]: self.assertTrue(p["seen"] and p["role"], p["id"])

    def test_words_in_another_tongue_have_english_beside_them(self):
        L = self.T["sources"]; self.assertEqual([s["id"] for s in self.S for q in s["quotes"] if L[q[1]].get("lang", "en") != "en" and not q[3]], [])

    def test_the_days_are_covered_once_and_the_guess_was_measured(self):
        t = self.K.time; no = lambda iso: t.no(*map(int, iso.split("-"))); g = self.T["days"]["segments"]; self.assertEqual((g[0]["a"], g[-1]["b"]), (self.T["days"]["first"], self.T["days"]["last"]))
        for a, b in zip(g, g[1:]): self.assertEqual(no(b["a"]), no(a["b"]) + 1)
        self.assertGreater(self.T["days"]["error"]["n"], 15); self.assertIn(" km", self.T["days"]["error"]["text"])

    def test_every_move_has_a_way_that_joins_its_two_places(self):
        legs = {(l["a"], l["b"]): l for l in self.T["legs"]}
        for a, b in zip(self.S, self.S[1:]):
            if chao.km(a["c"], b["c"]) < 0.5: continue
            l = legs[a["id"], b["id"]]; tv = l["routes"][0]["travel"]; way = tv["coords"]; self.assertLess(chao.km(way[0], a["c"]), 2, l["id"]); self.assertLess(chao.km(way[-1], b["c"]), 2, l["id"]); self.assertGreaterEqual(tv["km"] * 1.01 + 1, chao.km(a["c"], b["c"]), l["id"]); self.assertLess(tv["km"], 60 + 3.2 * chao.km(a["c"], b["c"]), f"{a['id']} to {b['id']}: a long way round"); self.assertTrue(tv["directions"] and tv["text"], l["id"])
            self.assertAlmostEqual(sum(d["km"] for d in tv["directions"]), tv["km"], delta=max(3, tv["km"] * 0.03), msg=l["id"])

    def test_no_day_puts_the_person_in_two_distant_places(self):
        t = self.K.time; no = lambda iso: t.no(*map(int, iso.split("-"))); one = [s for s in self.S if s["days"] == 1]
        self.assertEqual([(a["id"], b["id"]) for a, b in zip(one, one[1:]) if chao.km(a["c"], b["c"]) > SPEED * max(1, no(b["lo"]) - no(a["lo"]))], [])

    def test_the_sea(self):
        sea = [l for l in self.T["legs"] if l["sea"]]; self.assertGreaterEqual(len(sea), self.want[6]); self.assertEqual(len(sea), len((self.T["crossings"] or dict(list=[]))["list"])); self.assertEqual(self.T["sea"] is None, not sea)

    def test_every_road_says_how_sure_it_is_and_why(self):
        for f in self.R["features"]: p = f["properties"]; self.assertIn(p["sure"], ("known", "likely", "assumed")); self.assertTrue(p["why_en"], p["en"]); self.assertTrue(all(k in self.T["sources"] for k in p["src"]), p["en"]); self.assertTrue(p["src"] or p["sure"] == "assumed", p["en"] + " says it is known, but no source")

    def test_the_finds(self):
        P = self.F["places"]; self.assertGreaterEqual(len(P), self.want[5]); self.assertTrue(any(p["state"] == "open" for p in P)); self.assertTrue(all(p["for"] and p["quotes"] and p["now"]["en"] for p in P)); self.assertNotIn("In England", self.F["law"]["en"])

    def test_the_table_for_other_programs_has_the_true_years(self):
        with open(SITE / "export" / f"{self.id}.csv", encoding="utf-8-sig", newline="") as f: rows = list(csv.DictReader(f))
        self.assertEqual({r["stop"] for r in rows}, set(self.by)); y = rows[0]["earliest_day"]; self.assertEqual(y.startswith("-"), self.K.time.shift > 0 and " BC" in self.S[0]["when"])

    def test_the_archive_side(self):
        d = (self.K.cfg["texts"] or [self.K.cfg.get("shelf") or self.K.folders[0]])[0]; self.assertTrue((ROOT / "documents" / d / f"{d}_acts.csv").exists()); self.assertTrue((ROOT / "documents" / d / "README.md").exists())


for i, w in LIVES.items(): globals()[f"Test_{i.replace('-', '_')}"] = type(f"Test_{i.replace('-', '_')}", (World, unittest.TestCase), dict(id=i, want=w))
if __name__ == "__main__": unittest.main()
