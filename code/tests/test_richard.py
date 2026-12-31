"""Richard III's trail: the words of every source, the order of the days, the places, the ways and the people.
Run: .venv/Scripts/python.exe -X utf8 -B -m unittest tests.test_richard        (RICHARD_OUT=folder tests a build that is not on the site yet)"""
import csv, json, math, os, re, sys, unittest, pathlib
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "tools"), os.path.join(ROOT, "trail", "richard-iii")]
import dias
import ler
from trilha import miles
OUT = os.environ.get("RICHARD_OUT") or os.path.join(ROOT, "site", "public")
J = lambda name: json.loads(pathlib.Path(OUT, name).read_text(encoding="utf-8"))
N = lambda iso: dias.day_no(*map(int, iso.split("-")))


class HandFiles(unittest.TestCase):
    """What was read by hand agrees with the saved texts."""
    def test_every_quotation_stands_in_its_saved_text(self):
        missing = [f"{s['id']}: {k}: {q[:70]}" for s in ler.VIDA for q, k, *_ in s["q"] if not ler.stands(q, k)]
        self.assertEqual(missing, [], "\n".join(missing))

    def test_a_quotation_that_was_made_up_is_caught(self):
        self.assertFalse(ler.stands("the King rode to Lincoln with nine hundred spears", "croyland"))

    def test_every_dated_letter_has_its_place_and_day_in_the_register(self):
        bad = [x for s in ler.SIGNET for x in s["bad"]]
        self.assertEqual(bad, [], "\n".join(bad))
        self.assertGreater(len(ler.SIGNET), 190)

    def test_feasts_and_weekdays_named_by_the_texts_fall_on_the_days_used(self):
        for day, name, why in (("1471-04-14", "Sunday", "Barnet, Easter Day"), ("1483-11-02", "Sunday", "All Souls at Salisbury"), ("1485-08-21", "Sunday", "he left Leicester"), ("1485-08-22", "Monday", "Bosworth"),
                               ("1483-06-13", "Friday", "Hastings"), ("1483-06-16", "Monday", "the younger prince"), ("1471-04-11", "Thursday", "London"), ("1471-03-12", "Tuesday", "Cromer"), ("1482-05-22", "Wednesday", "the raid on Dumfries"),
                               ("1471-04-27", "Saturday", "Abingdon"), ("1485-04-03", "Sunday", "Easter 1485"), ("1468-07-01", "Friday", "Margate")):
            self.assertEqual(dias.weekday(N(day)), name, why)

    def test_towns_stand_where_the_gazetteer_has_them(self):
        towns = {"exeter": "Exeter", "york": "York", "lincoln": "Lincoln", "cambridge": "Cambridge", "salisbury": "Salisbury", "worcester": "Worcester", "gloucester": "Gloucester", "durham": "Durham", "scarborough": "Scarborough", "swansea": "Swansea", "dumfries": "Dumfries",
                 "berwick": "Berwick-Upon-Tweed", "middleham": "Middleham", "tutbury": "Tutbury", "kenilworth": "Kenilworth", "crowland": "Crowland", "buckden": "Buckden", "tuxford": "Tuxford", "grantham": "Grantham", "fotheringhay": "Fotheringhay", "stonystratford": "Stony Stratford",
                 "walsingham": "Little Walsingham", "margate": "Margate", "sandwich": "Sandwich", "cirencester": "Cirencester", "ludlow": "Ludlow", "reading": "Reading", "woodstock": "Woodstock", "northampton": "Northampton", "doncaster": "Doncaster", "pontefract": "Pontefract", "lynn": "King's Lynn", "nottingham": "Nottingham"}
        far = {k: round(d, 1) for k, name in towns.items() if (d := min((miles([ler.PLACES[k]["c"], c]) for c in ler.named(name)), default=999)) > 1.6}
        self.assertEqual(far, {})


class Trail(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.T = J("trail-richard-iii.json"); cls.S = cls.T["stops"]; cls.by = {s["id"]: s for s in cls.S}

    def test_from_birth_to_grave(self):
        self.assertEqual((self.S[0]["lo"], self.S[0]["label"]), ("1452-10-02", "Fotheringhay"))
        self.assertEqual(self.by["bosworth"]["lo"], "1485-08-22"); self.assertEqual(self.S[-1]["id"], "burial")
        self.assertEqual((self.T["days"]["born"], self.T["days"]["died"]), ("1452-10-02", "1485-08-22"))

    def test_stops_stand_in_order_with_numbers_and_unique_ids(self):
        self.assertEqual([s["n"] for s in self.S], list(range(1, len(self.S) + 1))); self.assertEqual(len(self.by), len(self.S))
        self.assertEqual([s["lo"] for s in self.S], sorted(s["lo"] for s in self.S))

    def test_no_day_puts_him_in_two_distant_places(self):
        """Two records that each give a single day never ask more than a hard ride between them."""
        one = [s for s in self.S if s["days"] == 1]
        bad = [(a["id"], b["id"], round(miles([a["c"], b["c"]]))) for a, b in zip(one, one[1:]) if miles([a["c"], b["c"]]) > 45 * max(1, N(b["lo"]) - N(a["lo"]))]
        self.assertEqual(bad, [])

    def test_the_segments_cover_every_day_once(self):
        g = self.T["days"]["segments"]; self.assertEqual((g[0]["a"], g[-1]["b"]), (self.T["days"]["first"], self.T["days"]["last"]))
        for a, b in zip(g, g[1:]):
            self.assertEqual(N(b["a"]), N(a["b"]) + 1)
        self.assertTrue(all(i in self.by for x in g for i in x["has"]))

    def test_every_move_has_a_way_that_joins_its_two_places(self):
        legs = {(l["a"], l["b"]): l for l in self.T["legs"]}
        for a, b in zip(self.S, self.S[1:]):
            if miles([a["c"], b["c"]]) < 0.3:
                continue
            l = legs.get((a["id"], b["id"])); self.assertIsNotNone(l, f"{a['id']} to {b['id']}")
            tv = l["routes"][0]["travel"]; way = [p for x in tv.get("parts") or [tv] for p in x["coords"]]
            self.assertLess(miles([way[0], a["c"]]), 1.5, l["id"]); self.assertLess(miles([way[-1], b["c"]]), 1.5, l["id"])
            self.assertGreaterEqual(tv["miles"] + 1, miles([a["c"], b["c"]]), l["id"])
            self.assertTrue(tv["directions"], l["id"])

    def test_the_sea_is_crossed_by_ship_and_only_there(self):
        side = lambda s: s["cc"] == "GB"
        sea = {(l["a"], l["b"]) for l in self.T["legs"] if l["sea"]}
        need = {(a["id"], b["id"]) for a, b in zip(self.S, self.S[1:]) if side(a) != side(b)}
        self.assertEqual(sea, need); self.assertEqual(len(need), 6)
        for l in self.T["legs"]:
            if l["sea"]:
                self.assertTrue(any(p["kind"] == "sea" and p["nm"] > 15 for p in l["routes"][0]["travel"]["parts"]), l["id"])

    def test_a_way_between_dated_letters_fits_the_days_or_says_that_it_does_not(self):
        for l in self.T["legs"]:
            tv = l["routes"][0]["travel"]
            if not l["assumed"]:
                nights = N(self.by[l["b"]]["hi"]) - N(self.by[l["a"]]["lo"])
                self.assertEqual(tv["fits"], tv["days"] <= max(0.5, nights) + 0.25, l["id"])
        close = [l for l in self.T["legs"] if not l["assumed"]]; self.assertGreater(len(close), 40)
        self.assertLess(sum(not l["routes"][0]["travel"]["fits"] for l in close) / len(close), 0.1)

    def test_a_long_gap_is_never_told_as_a_journey_on_record(self):
        for l in self.T["legs"]:
            gap = N(self.by[l["b"]]["lo"]) - N(self.by[l["a"]]["hi"])
            if gap > 14:
                self.assertTrue(l["assumed"], l["id"])

    def test_people_are_named_with_words_and_places(self):
        P = {p["id"]: p for p in self.T["people"]}
        self.assertEqual(self.T["people"][0]["id"], "richard-iii"); self.assertGreater(len(P), 45)
        for i in ("anne", "buckingham", "edward4", "hastings", "lovell", "stanley", "tudor", "clarence"):
            self.assertIn(i, P)
        for p in self.T["people"][1:]:
            self.assertTrue(p["seen"], p["id"])
            for x in p["seen"]:
                self.assertTrue(x["quote"] and x["src"] in self.T["sources"] and x["stop"] in self.by, p["id"])

    def test_the_measured_error_is_told(self):
        e = self.T["days"]["error"]; self.assertGreater(e["n"], 100); self.assertIsNotNone(e["median"]); self.assertIn("hidden", e["text"])

    def test_the_error_of_the_years_without_letters_is_told_apart(self):
        by = self.T["days"]["error"]["by"]; early = [b for b in by if b.get("to")]; late = [b for b in by if b.get("from")]
        self.assertTrue(early and late and len(early) + len(late) == len(by)); self.assertEqual({b["to"] for b in early}, {"1483-04-30"}); self.assertGreater(max(b["median"] for b in early), 10)

    def test_every_source_is_named_and_used(self):
        used = {q[1] for s in self.S for q in s["quotes"]}
        self.assertEqual(used, set(self.T["sources"])); self.assertTrue(all(v["url"].startswith("https://") for v in self.T["sources"].values()))

    def test_stops_say_what_they_do_not_show(self):
        for s in self.S:
            self.assertTrue(s["what"] and s["limits"] and s["quotes"] and s["proves"], s["id"])
        self.assertIn("seal", self.by[next(s["id"] for s in self.S if s["quotes"][0][1] == "e404" and s["id"].startswith("d"))]["limits"])

    def test_modern_registers_are_not_copied_out(self):
        """The two modern editions are used for a place, a day and a page: no more than the dating words."""
        for s in self.S:
            for q, k, *_ in s["quotes"]:
                if k in ("harley", "e404"):
                    self.assertLessEqual(len(q.split()), 26, s["id"])

    def test_the_roads_of_the_1400s_are_told_apart_from_the_roman_ones(self):
        R = J(self.T["roman"]["file"])["features"]; own = [f for f in R if f["properties"].get("era")]
        self.assertGreater(len(own), 30); self.assertTrue(all(f["properties"]["why"] for f in own))
        self.assertTrue(any("Great North Road" in r for l in self.T["legs"] for r in l["routes"][0]["travel"]["roads"]))

    def test_the_table_to_take_away_has_a_row_for_every_quotation(self):
        with open(os.path.join(OUT, "export", "richard-iii.csv"), encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), sum(len(s["quotes"]) for s in self.S))

    def test_no_markup_or_control_marks_in_the_words(self):
        t = json.dumps(self.T, ensure_ascii=False)
        self.assertFalse(re.search(r"[\x00-\x08\ufffd]|<script", t)); self.assertNotIn("\u2014", "".join(s["what"] + s["title"] + s["limits"] for s in self.S))


class Finds(unittest.TestCase):
    """The places where finds may lie along his life."""
    def setUp(self):
        self.T, self.F = J("trail-richard-iii.json"), J("trail-richard-iii-finds.json"); self.days = {(s["lo"], s["hi"]) for s in self.T["stops"]}

    def test_the_trail_names_the_file(self):
        self.assertEqual(self.T["finds"], "trail-richard-iii-finds.json")

    def test_every_place_rests_on_words_of_the_records_and_on_a_day_of_the_trail(self):
        by = {tuple(q[:2]) for s in self.T["stops"] for q in s["quotes"]}
        for p in self.F["places"]:
            self.assertTrue(p["quotes"], p["id"])
            for q in p["quotes"]:
                self.assertTrue((q["q"], q["src"]) in by or ler.stands(q["q"], q["src"]), p["id"]); self.assertIn(q["src"], self.F["sources"])
            self.assertTrue(any(lo <= p["d"] <= hi for lo, hi in self.days), p["id"])

    def test_the_two_counts_are_the_sums_of_the_reasons(self):
        R = self.F["reasons"]
        for p in self.F["places"]:
            self.assertEqual((p["for"], p["against"]), (sum(R[x]["n"] for x in p["plus"]), sum(R[x]["n"] for x in p["minus"])), p["id"])
            self.assertTrue(all(R[x]["side"] == "for" for x in p["plus"]) and all(R[x]["side"] == "against" for x in p["minus"]), p["id"])

    def test_the_law_and_what_is_known_today_are_told(self):
        self.assertIn("scheduled", self.F["law"]["en"]); self.assertIn("coroner", self.F["law"]["en"])
        for p in self.F["places"]:
            self.assertIn(p["state"], self.F["states"]); self.assertTrue(p["now"]["en"] and (p["pages"] or p.get("unchecked")), p["id"]); self.assertGreaterEqual(p["km"], 0.5, p["id"])
            for x in p["pages"]: self.assertTrue(x["url"].startswith(("https://", "http://")), x["url"])

    def test_the_grave_is_the_check_of_the_method(self):
        self.assertEqual(next(p["state"] for p in self.F["places"] if p["id"] == "greyfriars"), "found")


if __name__ == "__main__":
    unittest.main()
