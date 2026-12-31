"""Henry I's trail: the words of every source, the charters, the order of the days, the places, the ways and the people.
Run: .venv/Scripts/python.exe -X utf8 -B -m unittest tests.test_henry_i        (HENRY_OUT=folder tests a build that is not on the site yet)"""
import csv, json, os, re, sys, unittest, pathlib
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for m in ("ler",): sys.modules.pop(m, None)            # Richard's reader has the same name
sys.path[:0] = [os.path.join(ROOT, "tools"), os.path.join(ROOT, "trail", "henry-i")]
import dias
import ler
from trilha import miles
sys.modules.pop("ler"); sys.path.remove(os.path.join(ROOT, "trail", "henry-i"))
OUT = os.environ.get("HENRY_OUT") or os.path.join(ROOT, "site", "public")
J = lambda name: json.loads(pathlib.Path(OUT, name).read_text(encoding="utf-8"))
N = lambda iso: dias.day_no(*map(int, iso.split("-")))


def easter(y):
    """Easter Sunday in the Julian calendar."""
    d = (19 * (y % 19) + 15) % 30; e = (2 * (y % 4) + 4 * (y % 7) - d + 34) % 7
    return dias.day_no(y, (d + e + 114) // 31, (d + e + 114) % 31 + 1)


class HandFiles(unittest.TestCase):
    """What was read by hand agrees with the saved texts."""
    def test_the_reader_finds_no_problem(self):
        self.assertEqual(ler.problems(), [])

    def test_every_quotation_stands_in_its_saved_text(self):
        missing = [f"{s['id']}: {k}: {q[:70]}" for s in ler.VIDA for q, k, *_ in s["q"] if not ler.stands(q, k)]
        self.assertEqual(missing, [], "\n".join(missing))

    def test_a_quotation_that_was_made_up_is_caught(self):
        self.assertFalse(ler.stands("the king swam the Severn in his armour with forty knights", "ord3"))

    def test_every_charter_names_its_place_and_can_belong_to_its_year(self):
        bad = [x for c in ler.CHARTERS for x in c["bad"]]
        self.assertEqual(bad, [], "\n".join(bad)); self.assertGreater(sum(len(c["nos"]) for c in ler.CHARTERS), 500)

    def test_a_charter_put_at_the_wrong_place_or_year_is_caught(self):
        x = ler.charter("75", "lincoln", N("1103-06-29"), N("1103-06-29")); self.assertFalse(x["names"])
        x = ler.charter("148", "rockingham", N("1131-02-11"), N("1131-02-14")); self.assertTrue(x["names"]); self.assertFalse(x["fits"])
        x = ler.charter("148", "rockingham", N("1106-02-11"), N("1106-02-14")); self.assertTrue(x["fits"])

    def test_a_place_that_the_charter_only_talks_about_is_caught(self):
        """A church, a gift or Farrer's own story can name a town. That does not show where the charter was given."""
        for no, wrong, right, day in (("167", "evreux", "rouen", "1106-11-07"), ("406", "cerisy", "barfleur", "1120-11-21"), ("114", "sparsholt", "romsey", "1105-02-20"), ("534", "westminster", "winchester", "1127-01-15"), ("595", "caen", "rouen", "1129-06-15"),
                                      ("215", "ely", "london", "1108-06-01"), ("672", "london", "woodstock", "1132-04-15"), ("686", "winchester", "oxford", "1133-04-10"), ("412", "winchester", "windsor", "1121-01-31"), ("371", "westbourne", "odiham", "1116-04-02")):
            self.assertFalse(ler.charter(no, wrong, N(day), N(day))["names"], (no, wrong)); self.assertTrue(ler.charter(no, right, N(day), N(day))["names"], (no, right))
        for no, wrong in (("461", "windsor"), ("572", "caen"), ("584", "bayeux"), ("23", "rochester"), ("326", "morville"), ("105", "evreux"), ("286", "oxford"), ("370", "odiham"), ("345", "rouen")):
            self.assertFalse(ler.charter(no, wrong, N("1110-01-01"), N("1110-01-01"))["names"], (no, wrong))

    def test_a_charter_of_the_queen_does_not_place_the_king(self):
        for no in ("39", "40", "42", "104", "147", "178"): self.assertTrue(ler.charter(no, "london", N("1103-01-01"), N("1103-01-01"))["queens"], no)
        self.assertFalse(ler.charter("148", "rockingham", N("1106-02-11"), N("1106-02-14"))["queens"])
        self.assertEqual([x["no"] for c in ler.CHARTERS for x in c["items"] if x["queens"]], [])

    def test_footnotes_do_not_run_into_the_words(self):
        for c in ler.CHARTERS:
            for x in c["items"]: self.assertNotRegex(x["quote"], r"Mon\. Ang|Chartul|Lib\. El|Durham Treasury|Chron\. ;|ibid|Cal\.? of|, p\. \d", x["no"])
        self.assertTrue(ler.charter("293", "rouen", N("1111-10-01"), N("1111-10-01"))["quote"].startswith("Notification to Richard bishop of Bayeux"))

    def test_shortened_years_are_read_as_years(self):
        self.assertEqual(ler.charter("44", "blyth", N("1102-08-28"), N("1102-09-05"))["years"], (1100, 1107))
        self.assertEqual(ler.charter("271", "brampton", N("1110-07-10"), N("1110-07-20"))["years"], (1100, 1116))

    def test_a_witness_is_not_a_man_the_charter_is_addressed_to(self):
        """No. 75 is addressed to Archbishop Anselm among others; Robert of Lincoln and Henry of Warwick stand among its witnesses."""
        who = {i for i, _ in ler.charter("75", "geddington", N("1103-06-29"), N("1103-06-29"))["who"]}
        self.assertTrue({"bloet", "warwick", "fitzhamon", "urse"} <= who, who); self.assertNotIn("anselm", who)

    def test_every_witness_stands_in_farrers_words_and_was_alive(self):
        n = 0
        for c in ler.CHARTERS:
            for x in c["items"]:
                for i, words in x["who"]:
                    self.assertIn(i, ler.PEOPLE); self.assertTrue(ler.stands(words, "farrer"), (x["no"], words)); n += 1
        self.assertGreater(n, 700)

    def test_easter_and_whitsun_courts_fall_on_the_feast(self):
        n = 0
        for s in ler.VIDA:
            y = dias.date_of(s["lo"])[0]; t = s["title"]
            if s["lo"] == s["hi"] and t.startswith(("Easter", "Whitsun")):
                self.assertEqual(dias.iso(s["lo"]), dias.iso(easter(y) + (49 if t.startswith("Whitsun") else 0)), s["id"]); n += 1
        self.assertGreater(n, 20)

    def test_weekdays_named_by_the_texts_fall_on_the_days_used(self):
        for day, name, why in (("1100-08-02", "Thursday", "Rufus slain"), ("1100-08-05", "Sunday", "crowned"), ("1100-11-11", "Sunday", "the wedding"), ("1121-03-13", "Sunday", "Abingdon"), ("1123-01-10", "Wednesday", "the bishop of Lincoln"), ("1123-06-11", "Monday", "sailed"),
                               ("1115-12-28", "Tuesday", "St Albans"), ("1116-03-19", "Sunday", "Salisbury"), ("1133-08-02", "Wednesday", "the eclipse"), ("1135-11-25", "Monday", "came to Lyons"), ("1135-12-01", "Sunday", "died"), ("1135-12-02", "Monday", "the body carried"), ("1130-05-04", "Sunday", "Canterbury"), ("1124-05-18", "Sunday", "the abbot of Bec")):
            self.assertEqual(dias.weekday(N(day)), name, why)

    def test_towns_stand_where_the_gazetteer_has_them(self):
        towns = dict(winchester="Winchester", dover="Dover", rochester="Rochester", stalbans="St Albans", pevensey="Pevensey", windsor="Windsor", norwich="Norwich", arundel="Arundel", bridgnorth="Bridgnorth", shrewsbury="Shrewsbury", reading="Reading", canterbury="Canterbury", romsey="Romsey", brill="Brill", northampton="Northampton", rockingham="Rockingham", stamford="Stamford",
                     bath="Bath", cirencester="Cirencester", gloucester="Gloucester", hereford="Hereford", worcester="Worcester", ely="Ely", lincoln="Lincoln", nottingham="Nottingham", pickering="Pickering", woodstock="Woodstock", oxford="Oxford", tamworth="Tamworth", durham="Durham", carlisle="Carlisle", york="York", dunstable="Dunstable", berkhamsted="Berkhamsted", colchester="Colchester",
                     rouen="Rouen", caen="Caen", bayeux="Bayeux", barfleur="Barfleur", carentan="Carentan", falaise="Falaise", argentan="Argentan", tinchebray="Tinchebray", domfront="Domfront", lisieux="Lisieux", evreux="Évreux", gisors="Gisors", lyons="Lyons-la-Forêt", alencon="Alençon", belleme="Bellême", laigle="L'Aigle", chartres="Chartres", dieppe="Dieppe", sees="Sées", vernon="Vernon", brionne="Brionne",
                     arques="Arques-la-Bataille", caudebec="Caudebec-en-Caux", noyon="Charleval", verneuil="Verneuil-sur-Avre", renouard="Le Renouard", leufroy="La Croix-Saint-Leufroy", arganchy="Arganchy", epernon="Épernon", pontstpierre="Pont-Saint-Pierre")
        far = {k: round(d, 1) for k, name in towns.items() if (d := min((miles([ler.PLACES[k]["c"], c]) for c in ler.named(name)), default=999)) > 1.6}
        self.assertEqual(far, {})


class Trail(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.T = J("trail-henry-i.json"); cls.S = cls.T["stops"]; cls.by = {s["id"]: s for s in cls.S}

    def test_from_birth_to_grave(self):
        self.assertEqual((self.S[0]["id"], self.S[0]["grade"], self.S[0]["site"]), ("birth", "D", "area"))
        self.assertEqual(self.by["lyons1135"]["hi"], "1135-12-01"); self.assertEqual((self.S[-1]["id"], self.S[-1]["label"]), ("reading1136", "Reading"))
        self.assertEqual(self.T["days"]["died"], "1135-12-01")

    def test_stops_stand_in_order_with_numbers_and_unique_ids(self):
        self.assertEqual([s["n"] for s in self.S], list(range(1, len(self.S) + 1))); self.assertEqual(len(self.by), len(self.S))
        self.assertEqual([s["lo"] for s in self.S], sorted(s["lo"] for s in self.S)); self.assertGreater(len(self.S), 400)

    def test_no_day_puts_him_in_two_distant_places(self):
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
            self.assertGreaterEqual(tv["miles"] + 1, miles([a["c"], b["c"]]), l["id"]); self.assertTrue(tv["directions"], l["id"])

    def test_the_channel_is_crossed_by_ship_and_only_there(self):
        side = lambda s: s["cc"] == "GB"
        sea = {(l["a"], l["b"]) for l in self.T["legs"] if l["sea"]}; need = {(a["id"], b["id"]) for a, b in zip(self.S, self.S[1:]) if side(a) != side(b)}
        self.assertEqual(sea, need); self.assertEqual(len(need), len(self.T["crossings"]["list"])); self.assertGreater(len(need), 25)
        for l in self.T["legs"]:
            if l["sea"]:
                self.assertTrue(any(p["kind"] == "sea" and p["nm"] > 15 for p in l["routes"][0]["travel"]["parts"]), l["id"])

    def test_the_white_ship_night_is_drawn_from_barfleur(self):
        s = self.by["barfleur1120"]; self.assertEqual((s["lo"], s["hi"], s["grade"]), ("1120-11-25", "1120-11-25", "A"))
        l = next(l for l in self.T["legs"] if l["a"] == "barfleur1120"); self.assertTrue(l["sea"]); c = next(c for c in self.T["crossings"]["list"] if c["leg"] == l["id"]); self.assertIn("Barfleur", c["a"])

    def test_a_way_between_close_records_fits_the_days_or_says_that_it_does_not(self):
        close = [l for l in self.T["legs"] if not l["assumed"]]; self.assertGreater(len(close), 150)
        for l in close:
            tv = l["routes"][0]["travel"]; nights = N(self.by[l["b"]]["hi"]) - N(self.by[l["a"]]["lo"])
            self.assertEqual(tv["fits"], tv["days"] <= max(0.5, nights) + 0.25, l["id"])
        self.assertLess(sum(not l["routes"][0]["travel"]["fits"] for l in close) / len(close), 0.1)

    def test_a_long_gap_is_never_told_as_a_journey_on_record(self):
        for l in self.T["legs"]:
            if N(self.by[l["b"]]["lo"]) - N(self.by[l["a"]]["hi"]) > 14:
                self.assertTrue(l["assumed"], l["id"])

    def test_a_journey_that_rests_on_farrers_order_says_so(self):
        n = 0
        for l in self.T["legs"]:
            if not l["assumed"] and "C" in (self.by[l["a"]]["grade"], self.by[l["b"]]["grade"]) and (l["a"][:1] + l["b"][:1]).count("c") and any(x.startswith("c1") for x in (l["a"], l["b"])):
                self.assertIn("order", l["cls_text"], l["id"]); n += 1
        self.assertGreater(n, 60)

    def test_a_charter_placed_by_order_only_never_claims_the_day(self):
        n = 0
        for s in self.S:
            if s["id"].startswith("c1") and s["grade"] == "C":
                self.assertIn("Farrer", s["limits"], s["id"]); self.assertNotEqual(s["how"], "text", s["id"]); n += 1
        self.assertGreater(n, 100)

    def test_people_are_named_with_words_and_places(self):
        P = {p["id"]: p for p in self.T["people"]}
        self.assertEqual(self.T["people"][0]["id"], "henry-i"); self.assertGreater(len(P), 60)
        for i in ("matilda", "adeliza", "etheling", "empress", "robert", "rufus", "belleme", "anselm", "stephen", "rogers", "louis", "nigel", "ranulf"):
            self.assertIn(i, P)
        for p in self.T["people"][1:]:
            self.assertTrue(p["seen"], p["id"])
            for x in p["seen"]:
                self.assertTrue(x["quote"] and x["src"] in self.T["sources"] and x["stop"] in self.by, p["id"])

    def test_the_measured_error_is_told_for_the_years_before_and_after_the_crown(self):
        e = self.T["days"]["error"]; self.assertGreater(e["n"], 200); self.assertIn("hidden", e["text"])
        early = [b for b in e["by"] if b.get("to")]; late = [b for b in e["by"] if b.get("from")]
        self.assertTrue(early and late and len(early) + len(late) == len(e["by"])); self.assertEqual({b["to"] for b in early}, {"1100-08-01"})

    def test_every_source_is_named_and_used(self):
        used = {q[1] for s in self.S for q in s["quotes"]}
        self.assertEqual(used, set(self.T["sources"])); self.assertTrue(all(v["url"].startswith("https://") for v in self.T["sources"].values()))

    def test_stops_say_what_they_do_not_show(self):
        for s in self.S:
            self.assertTrue(s["what"] and s["limits"] and s["quotes"] and s["proves"], s["id"])

    def test_the_roads_of_the_1100s_are_told_apart_from_the_roman_ones(self):
        R = J(self.T["roman"]["file"])["features"]; own = [f for f in R if f["properties"].get("era")]
        self.assertGreater(len(own), 60); self.assertTrue(all(f["properties"]["why"] and f["properties"]["certainty"] == "Hypothetical" for f in own)); self.assertNotIn("own", self.T["roman"])

    def test_the_tables_to_take_away_are_whole(self):
        with open(os.path.join(OUT, "export", "henry-i.csv"), encoding="utf-8-sig") as f:
            self.assertEqual(len(list(csv.DictReader(f))), sum(len(s["quotes"]) for s in self.S))
        with open(os.path.join(OUT, "export", "henry-i-charters.csv"), encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
        self.assertGreater(len(rows), 700); self.assertEqual(len({r["number"] for r in rows}), len(rows)); self.assertGreater(sum(bool(r["stop"]) for r in rows), 500)

    def test_no_markup_or_control_marks_in_the_words(self):
        t = json.dumps(self.T, ensure_ascii=False)
        self.assertFalse(re.search(r"[\x00-\x08\ufffd]|<script", t)); self.assertNotIn("\u2014", "".join(s["what"] + s["title"] + s["limits"] for s in self.S))


class Finds(unittest.TestCase):
    """The places where finds may lie along his life."""
    def setUp(self):
        self.T, self.F = J("trail-henry-i.json"), J("trail-henry-i-finds.json"); self.days = {(s["lo"], s["hi"]) for s in self.T["stops"]}

    def test_the_trail_names_the_file(self):
        self.assertEqual(self.T["finds"], "trail-henry-i-finds.json"); self.assertGreater(len(self.F["places"]), 14)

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
        law = self.F["law"]["en"]
        for w in ("scheduled", "coroner", "France"): self.assertIn(w, law)
        for p in self.F["places"]:
            self.assertIn(p["state"], self.F["states"]); self.assertTrue(p["now"]["en"] and (p["pages"] or p.get("unchecked")), p["id"]); self.assertGreaterEqual(p["km"], 0.3, p["id"])
            for x in p["pages"]: self.assertTrue(x["url"].startswith(("https://", "http://")), x["url"])

    def test_the_grave_at_reading_is_open(self):
        self.assertIn(next(p["state"] for p in self.F["places"] if p["id"] == "tomb"), ("open", "near"))


if __name__ == "__main__":
    unittest.main()
