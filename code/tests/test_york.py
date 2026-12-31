"""The trails of Edward IV and of George, Duke of Clarence, both made with trail/kit: the words, the order of the days, the ways, the ships and the possible finds.
Run: .venv/Scripts/python.exe -X utf8 -B -m unittest tests.test_york        (YORK_OUT=trail/{id}/out tests builds that are not on the site yet)"""
import csv, json, os, pathlib, re, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT / "trail" / "kit"), str(ROOT / "tools")]
import dias, leitor
from trilha import miles
OUT = lambda id: pathlib.Path(ROOT, os.environ.get("YORK_OUT", "site/public").format(id=id))
N = lambda iso: dias.day_no(*map(int, iso.split("-")))
LIFE = {id: leitor.Life(id) for id in ("edward-iv", "clarence")}


class Life:
    """What holds for every life made with the kit. tested: the fewest records hidden to measure the error; least: the fewest possible finds."""
    tested, least, narrow = 25, 14, set()          # narrow: ferries over the Sound or the Solent, a mile or two of water
    @classmethod
    def setUpClass(cls):
        J = lambda name: json.loads((OUT(cls.id) / name).read_text(encoding="utf-8"))
        cls.K, cls.T, cls.F = LIFE[cls.id], J(f"trail-{cls.id}.json"), J(f"trail-{cls.id}-finds.json"); cls.R = J(cls.T["roman"]["file"]); cls.S = cls.T["stops"]; cls.by = {s["id"]: s for s in cls.S}

    def test_every_quotation_stands_in_its_saved_text(self):
        self.assertEqual(self.K.problems(), [])

    def test_towns_stand_where_the_gazetteer_has_them(self):
        G = leitor.towns(self.K.gazetteer); far = {}; full = {"Lynn": "King's Lynn", "Berwick": "Berwick-Upon-Tweed", "Kingston": "Kingston upon Thames", "Newark": "Newark on Trent", "Newcastle": "Newcastle upon Tyne", "Sheen": "Richmond", "Waltham": "Waltham Abbey", "Corfe": "Corfe Castle", "Wellow": "West Wellow", "Shoreham": "Shoreham-by-Sea"}
        for k, p in self.K.places.items():
            name = full.get(p["label"], p["label"])
            if k in {"clarendon", "kempton", "stdavids", "drayton", "balmoral", "frogmore", "drurylane", "dunrobin"}: continue          # the gazetteer of today bears these names only for other places: the palace by Salisbury, the manor by Sunbury, the city in Wales, the house by Thrapston, the castle on the Dee, the tomb at Windsor, the theatre in London, the castle in Sutherland
            if p["cc"] == "GB" and p["site"] == "known" and name in G and (d := min(miles([p["c"], c]) for _, c in G[name])) > 1.7: far[k] = round(d, 1)
        self.assertEqual(far, {})

    def test_stops_stand_in_order_with_numbers_and_names_of_their_own(self):
        self.assertEqual([s["n"] for s in self.S], list(range(1, len(self.S) + 1))); self.assertEqual(len(self.by), len(self.S)); self.assertEqual([s["lo"] for s in self.S], sorted(s["lo"] for s in self.S))

    def test_from_birth_to_grave(self):
        self.assertEqual((self.S[0]["lo"], self.S[0]["label"]), self.born); self.assertEqual((self.T["days"]["born"], self.T["days"]["died"]), (self.born[0], self.died)); self.assertEqual((self.S[-1]["id"], self.S[-1]["label"]), ("burial", self.grave))

    def test_no_day_puts_him_in_two_distant_places(self):
        one = [s for s in self.S if s["days"] == 1 and s["c"]]
        self.assertEqual([(a["id"], b["id"]) for a, b in zip(one, one[1:]) if miles([a["c"], b["c"]]) > 45 * max(1, N(b["lo"]) - N(a["lo"])) and not (a["cc"] != "GB" or b["cc"] != "GB")], self.fast)

    def test_the_segments_cover_every_day_once(self):
        g = self.T["days"]["segments"]; self.assertEqual((g[0]["a"], g[-1]["b"]), (self.T["days"]["first"], self.T["days"]["last"]))
        for a, b in zip(g, g[1:]): self.assertEqual(N(b["a"]), N(a["b"]) + 1)
        self.assertTrue(all(i in self.by for x in g for i in x["has"]))

    def test_every_move_has_a_way_that_joins_its_two_places(self):
        legs = {(l["a"], l["b"]): l for l in self.T["legs"]}
        for a, b in zip(self.S, self.S[1:]):
            if miles([a["c"], b["c"]]) < 0.3: continue
            l = legs.get((a["id"], b["id"])); self.assertIsNotNone(l, f"{a['id']} to {b['id']}"); tv = l["routes"][0]["travel"]; way = [p for x in tv.get("parts") or [tv] for p in x["coords"]]
            self.assertLess(miles([way[0], a["c"]]), 1.5, l["id"]); self.assertLess(miles([way[-1], b["c"]]), 1.5, l["id"]); self.assertGreaterEqual(tv["miles"] + 1, miles([a["c"], b["c"]]), l["id"]); self.assertTrue(tv["directions"], l["id"])

    def test_the_sea_is_crossed_by_ship(self):
        shore = lambda s: dict(dict.fromkeys(("FR", "BE", "NL", "DE", "AT", "IT", "ES"), "land"), GB="Britain", IL="the Holy Land", PS="the Holy Land").get(s["cc"], s["cc"]); sea = {(l["a"], l["b"]) for l in self.T["legs"] if l["sea"]}
        self.assertEqual({(a["id"], b["id"]) for a, b in zip(self.S, self.S[1:]) if shore(a) != shore(b)} - sea, set()); self.assertEqual(len(sea), self.passages)
        for l in self.T["legs"]:
            if l["sea"]: self.assertTrue(any(p["kind"] == "sea" and p["nm"] > (1 if (l["a"], l["b"]) in self.narrow else 8) for p in l["routes"][0]["travel"]["parts"]), l["id"])

    def test_a_long_gap_is_never_told_as_a_journey_on_record(self):
        for l in self.T["legs"]:
            if N(self.by[l["b"]]["lo"]) - N(self.by[l["a"]]["hi"]) > 14: self.assertTrue(l["assumed"], l["id"])

    def test_people_are_named_with_words_and_stops(self):
        self.assertEqual(self.T["people"][0]["id"], self.id); self.assertEqual(self.names - {p["id"] for p in self.T["people"]}, set())
        for p in self.T["people"][1:]:
            self.assertTrue(p["seen"], p["id"])
            for x in p["seen"]: self.assertTrue(x["quote"] and x["src"] in self.T["sources"] and x["stop"] in self.by, p["id"])

    def test_the_measured_error_is_told(self):
        e = self.T["days"]["error"]; self.assertGreaterEqual(e["n"], self.tested); self.assertIsNotNone(e["median"]); self.assertIn("hidden", e["text"])

    def test_every_source_is_named_and_used(self):
        self.assertEqual({q[1] for s in self.S for q in s["quotes"]}, set(self.T["sources"])); self.assertTrue(all(v["url"].startswith("https://") for v in self.T["sources"].values()))

    def test_stops_say_what_they_do_not_show(self):
        for s in self.S: self.assertTrue(s["what"] and s["limits"] and s["quotes"] and s["proves"], s["id"])

    def test_modern_editions_are_not_copied_out(self):
        """For books still in copyright: a place, a day and a few words only."""
        for s in self.S:
            for q, k, *_ in s["quotes"]:
                if k in ("harley", "e404", "scofield1", "scofield2", "yorkcivic"): self.assertLessEqual(len(q.split()), 26, (s["id"], q))

    def test_the_table_to_take_away_has_a_row_for_every_quotation(self):
        with open(OUT(self.id) / "export" / f"{self.id}.csv", encoding="utf-8-sig") as f: self.assertEqual(len(list(csv.DictReader(f))), sum(len(s["quotes"]) for s in self.S))

    def test_no_markup_or_control_marks_in_the_words(self):
        self.assertFalse(re.search(r"[\x00-\x08\ufffd]|<script", json.dumps(self.T, ensure_ascii=False))); self.assertNotIn("\u2014", "".join(s["what"] + s["title"] + s["limits"] for s in self.S) + json.dumps(dict(self.F, places=[{k: v for k, v in p.items() if k != "quotes"} for p in self.F["places"]]), ensure_ascii=False))          # the printed words keep their own marks

    # ---- the possible finds ----
    def test_every_find_rests_on_words_and_on_a_day_of_the_trail(self):
        self.assertEqual(self.T["finds"], f"trail-{self.id}-finds.json"); by = {tuple(q[:2]) for s in self.S for q in s["quotes"]}; self.assertGreaterEqual(len(self.F["places"]), self.least)
        for p in self.F["places"]:
            self.assertTrue(p["quotes"] and any(s["lo"] <= p["d"] <= s["hi"] for s in self.S), p["id"])
            for q in p["quotes"]: self.assertTrue((q["q"], q["src"]) in by or self.K.stands(q["q"], q["src"]), p["id"]); self.assertIn(q["src"], self.F["sources"])

    def test_every_find_says_what_is_known_today_and_names_a_page(self):
        for p in self.F["places"]:
            self.assertTrue(p["now"]["en"] and p["why"]["en"], p["id"]); self.assertTrue(p["pages"] or p.get("unchecked"), p["id"]); self.assertTrue(all(x["url"].startswith(("https://", "http://")) for x in p["pages"]), p["id"])

    def test_every_find_lies_near_the_place_where_he_was(self):
        for p in self.F["places"]:
            near = min(miles([p["c"], s["c"]]) for s in self.S if s["c"] and s["lo"] <= p["d"] <= s["hi"]); self.assertTrue(near < 5 or p["id"] in self.apart, (p["id"], near))


class EdwardIV(Life, unittest.TestCase):
    id, born, died, grave, passages, names = "edward-iv", ("1442-04-28", "Rouen"), "1483-04-09", "Windsor", 9, {"clarence", "gloucester", "warwick", "woodville", "hastings"}
    fast, apart = [("d1463-08-20", "dover63"), ("d1482-05-30", "d1482-05-31"), ("d1482-07-12", "d1482-07-12-tower")], set()          # the records themselves clash here, and the page says so

    def test_feasts_and_weekdays_named_by_the_texts_fall_on_the_days_used(self):
        for day, name in (("1461-03-29", "Sunday"), ("1461-06-28", "Sunday"), ("1465-05-26", "Sunday"), ("1471-04-14", "Sunday"), ("1471-04-11", "Thursday"), ("1470-03-12", "Monday"), ("1471-05-04", "Saturday"), ("1464-05-01", "Tuesday"), ("1483-04-09", "Wednesday")):
            self.assertEqual(dias.weekday(N(day)), name, day)

    def test_dated_letters_carry_most_of_the_trail(self):
        self.assertGreater(len(self.K.seal), 1500); self.assertGreater(sum(s["id"][0] == "d" and s["id"][1:5].isdigit() for s in self.S), 300)

    def test_while_he_was_in_france_no_letter_puts_him_at_home(self):
        a, b = N("1475-07-05"), N("1475-09-03"); self.assertEqual([s["id"] for s in self.S if a <= N(s["lo"]) and N(s["hi"]) <= b and s["cc"] == "GB"], [])


class Clarence(Life, unittest.TestCase):
    id, born, died, grave, passages, names = "clarence", ("1449-10-21", "Dublin"), "1478-02-18", "Tewkesbury", 10, {"edward4", "gloucester", "warwick", "isabel", "ankarette"}
    fast, apart = [], {"keyford"}          # his men went to Keyford, he did not

    def test_he_is_not_put_at_keyford(self):
        self.assertNotIn("Keyford", {s["label"] for s in self.S}); self.assertIn("It does not put him at Keyford", self.by["warwick77"]["limits"])


if __name__ == "__main__":
    unittest.main()
