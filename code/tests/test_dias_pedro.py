"""The days of his diary as the pages read them (site/public/trail-pedro-ii-days.json, built by tools/montar_dias_pedro.py): every row of the table, in order, with its own words."""
import csv, json, os, re, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT + "/tools")
import lugares_pedro as P
import montar_dias_pedro as M
from tres import MONTHS
FILE = ROOT + "/site/public/trail-pedro-ii-days.json"
with open(FILE, encoding="utf-8") as f:
    D = json.load(f)
R = P.table(); BY = {r["row"]: r for r in R}; LANGS = ("en", "pt", "fr")


class Days(unittest.TestCase):
    def test_every_row_of_the_table_is_there_in_the_order_of_time(self):
        self.assertEqual({r["d"] for r in D["rows"]}, {r["date"][:10] for r in R if P.dated(r)}); self.assertTrue(all(P.dated(BY[r["row"]]) for r in D["rows"]))
        self.assertEqual([r["d"] for r in D["rows"]], sorted(r["d"] for r in D["rows"])); self.assertEqual(sorted(r["row"] for r in D["rows"] + D["loose"]), [r["row"] for r in R])
        for r in D["rows"]:
            t = BY[r["row"]]
            self.assertEqual(r["d"], t["date"][:10])
            if "u" in r:
                self.assertEqual(f"{r['u'] // 60:02d}:{r['u'] % 60:02d}", t["date"][11:16])
            else:
                self.assertEqual(len(t["date"]), 10)

    def test_a_record_of_another_person_in_his_table_is_not_his(self):
        """On six days his daughter or a minister read the speech from the throne while he was abroad or ill."""
        A = P.read(P.TABLE); other = [i for i, r in enumerate(A, 2) if r["person"] != "Pedro II"]
        self.assertGreaterEqual(len(other), 6); self.assertFalse(set(other) & {r["row"] for r in D["rows"] + D["loose"]}); self.assertEqual({r["row"] for r in R}, set(range(2, len(A) + 2)) - set(other))
        self.assertFalse(any(r["d"] in ("1871-09-30", "1877-02-01", "1888-05-03") and D["places"][r["p"]]["n"]["en"].endswith("Rio") for r in D["rows"]))
        for r in R:
            self.assertEqual({k: v for k, v in r.items() if k != "row"}, A[r["row"] - 2])

    def test_a_record_with_no_day_keeps_its_span_and_stands_on_no_day(self):
        self.assertEqual(P.span(dict(date="1838", date_exact_or_range="range: 1837 to 1840 (Kidder's years in Rio); one afternoon")), ("1837-01-01", "1840-12-31"))
        self.assertEqual(P.span(dict(date="1822-04", date_exact_or_range="month; no day given")), ("1822-04-01", "1822-04-30")); self.assertEqual(P.span(dict(date="1832-02", date_exact_or_range="month")), ("1832-02-01", "1832-02-29"))
        self.assertEqual(P.span(dict(date="1838", date_exact_or_range="year")), ("1838-01-01", "1838-12-31")); self.assertGreaterEqual(len(D["loose"]), 1)
        for r in D["loose"]:
            self.assertFalse(P.dated(BY[r["row"]])); self.assertEqual((r["a"], r["b"]), P.span(BY[r["row"]])); self.assertNotIn("d", r); self.assertNotIn("u", r); self.assertNotIn("note", r); self.assertEqual(r["q"], M.words(BY[r["row"]]))

    def test_a_month_that_ends_before_a_named_day_is_cut_there(self):
        self.assertEqual(P.span(dict(date="1865-09", date_exact_or_range="range: Sept. 1865, before the surrender of 18 Sept. [later histories give 11 Sept.]")), ("1865-09-01", "1865-09-17"))
        self.assertEqual(P.span(dict(date="1865-09", date_exact_or_range="range: after his arrival and before the surrender of 18 Sept.")), ("1865-09-01", "1865-09-17"))
        self.assertEqual(P.span(dict(date="1865-08", date_exact_or_range="range: Aug. to early Sept. 1865 [the text gives no dates]")), ("1865-08-01", "1865-08-31"))

    def test_his_daughter_comes_to_porto_two_days_after_the_empress_died(self):
        came = [(r["d"], r.get("u")) for r in D["rows"] if "Chegaram minha filha" in r["q"]]; self.assertIn(("1889-12-30", 760), came); self.assertFalse([r for r in D["rows"] if r["d"] == "1889-12-28" and "arrival of his daughter" in r["say"]])

    def test_a_day_whose_entry_names_no_place_says_from_which_day_the_place_is_taken(self):
        n = 0
        for r in D["rows"]:
            t = BY[r["row"]]["date_exact_or_range"]; m = re.search(r"base carried over from (\d+) (\w+) (\d{4})", t)
            if m:
                n += 1; self.assertEqual(r["e"], 1); self.assertEqual(r["from"], f"{m[3]}-{MONTHS['en'].index(m[2]) + 1:02d}-{int(m[1]):02d}"); self.assertLess(r["from"], r["d"])
                self.assertIn(r["from"], {x["d"] for x in D["rows"]})
            elif "[the entry mentions" in t:
                self.assertNotIn("e", r)
            else:
                self.assertNotIn("from", r)
        self.assertGreater(n, 1000)
        for d in ("1889-11-08", "1872-11-10", "1862-03-08"):          # his residence, or a day in town, by an identification and not by the entry
            r = next(r for r in D["rows"] if r["d"] == d and BY[r["row"]]["kind"] == "stay"); self.assertEqual(r["e"], 1); self.assertIn("names no place", D["notes"][r["note"]]["en"]); self.assertNotIn("soft", r)

    def test_where_he_lived_in_the_last_two_autumns(self):
        at = lambda d: {D["places"][r["p"]]["n"]["en"] for r in D["rows"] if r["d"] == d and BY[r["row"]]["kind"] == "stay"}
        self.assertEqual(at("1890-10-20"), {"Paris"}); self.assertEqual(at("1890-11-08"), {"Paris"}); self.assertEqual(at("1890-11-14"), {"Cannes"}); self.assertEqual(at("1891-10-10"), {"Versailles"}); self.assertEqual(at("1890-09-18"), {"Villa Hügel, Essen"})
        self.assertEqual({D["places"][r["p"]]["n"]["en"] for r in D["rows"] if r["d"] == "1890-06-27"} - {"Cannes"}, {"Les Arcs", "Draguignan", "dolmen of Draguignan", "Fréjus"})

    def test_two_appointments_of_august_1868_are_not_told_as_kept(self):
        """His physician writes on the 20th what he did on the 19th and what he means to do: only the first is a record of where he was."""
        x = [r for r in D["rows"] if r["s"] == "jobim"]; self.assertEqual([(r["d"], r["u"], bool(r.get("soft"))) for r in x], [("1868-08-19", 660, False), ("1868-08-20", 660, True), ("1868-08-20", 840, True)])
        self.assertIn("day of the week", D["notes"][x[0]["note"]]["en"])
        for r in x[1:]:
            self.assertNotIn("journey", D["notes"][r["note"]]["en"]); self.assertIn("21", r["doubt"]["en"])
        self.assertEqual(D["places"][x[1]["p"]]["n"]["en"], "church of Santa Cruz dos Militares, Rio"); self.assertEqual(x[1]["a"], 1); self.assertEqual(D["sources"]["jobim"].get("other"), 1)

    def test_the_siege_of_uruguaiana(self):
        W = {d: [r for r in D["rows"] if r["d"] == d] for d in ("1865-07-10", "1865-07-16", "1865-09-18")}; at = lambda r: D["places"][r["p"]]
        self.assertIn("8", D["notes"][W["1865-07-10"][0]["note"]]["en"]); self.assertNotIn("soft", W["1865-07-10"][0])          # the day differs from the one expected before
        self.assertEqual(at(W["1865-07-16"][0])["n"]["en"], "Rio Grande"); self.assertIn("names no port", W["1865-07-16"][0]["doubt"]["en"])
        quarters, house = W["1865-09-18"]; self.assertEqual(quarters["soft"], 1); self.assertIn("does not say", D["notes"][quarters["note"]]["en"]); self.assertNotIn("soft", house)          # the plan marks the headquarters, not him there
        self.assertLess(abs(at(house)["c"][0] + 57.0866) + abs(at(house)["c"][1] + 29.7509), .001); self.assertEqual({r["b"] for r in D["loose"] if r["a"] == "1865-09-01"}, {"1865-09-17"})
        self.assertFalse([r for r in D["rows"] if "1865-07-17" <= r["d"] <= "1865-09-17"])          # the day of his arrival at the siege stays open

    def test_a_line_of_the_print_is_joined_to_the_next_and_nothing_else_is_touched(self):
        self.assertEqual(M.words(dict(quote="The emperor and em-\npress passed in\nfrom the building")), "The emperor and empress passed in from the building"); self.assertEqual(M.words(dict(quote="half-past  three d´amanhãa")), "half-past three d´amanhãa")
        self.assertEqual(M.words(dict(quote="A sexta- feira")), "A sexta- feira"); self.assertEqual(M.words(dict(quote="com soli- citude,", surviving_copy="printed book (1889); Internet Archive OCR of the Google scan")), "com solicitude,")

    def test_the_words_are_those_of_the_table_and_a_translator_is_quoted_briefly(self):
        for r in D["rows"]:
            t = BY[r["row"]]; late = bool(D["sources"][r["s"]].get("late"))
            self.assertEqual(late, "translation" in t["authenticity"], r); self.assertTrue(not late or r["s"] in ("14", "20", "21")); src = D["sources"][r["s"]]
            self.assertEqual(src.get("l"), "fr" if "in French" in t["authenticity"] else "en" if re.search("American|Agassiz|British embassy", t["authenticity"]) else "es" if t["drafted_by"] == "F. A. Grivot" else None, t); self.assertEqual(src.get("other", 0), 0 if t["authenticity"].startswith("his own") else 2 if t["authenticity"].startswith("official") else 3 if t["authenticity"].startswith("contemporary biography") else 1, t)
            if late:
                self.assertLessEqual(len(r["q"]), 121); self.assertTrue(t["quote"].startswith(r["q"].rstrip("…").rstrip()), r)
            else:
                self.assertEqual(r["q"], M.words(t))

    def test_places_volumes_and_types_are_said_in_three_languages(self):
        for x in D["places"]:
            self.assertTrue(all(x["n"][l] for l in LANGS), x); self.assertIn(x["how"], ("town", "inside", "near", "sea", "none")); self.assertTrue(x["c"] is None if x["how"] == "none" else -125 < x["c"][0] < 40 and -33 < x["c"][1] < 52, x)
        for x in D["types"]:
            self.assertTrue(all(x[l] for l in LANGS))
        self.assertEqual({r["s"] for r in D["rows"] + D["loose"]}, set(D["sources"]))
        for v in D["sources"].values():
            self.assertRegex(v["url"], r"^https://(museuimperial\.museus\.gov\.br|pt\.wikisource\.org|archive\.org|www\.gutenberg\.org|commons\.wikimedia\.org)/"); self.assertTrue(all(v["short"][l] for l in LANGS))
        for r in D["rows"]:
            self.assertTrue(0 <= r["p"] < len(D["places"]) and 0 <= r["t"] < len(D["types"]))

    def test_what_the_table_assumes_is_marked(self):
        for r in D["rows"]:
            self.assertFalse(r.get("a") and r.get("e")); self.assertTrue(r.get("e") or bool(r.get("a")) == P.assumed(BY[r["row"]]["place"]))

    def test_a_kind_of_record_for_each_wording_of_the_table(self):
        self.assertEqual([M.kind(t) for t in ("stay (diary entry of the day)", "departure (late because of fog)", "arrival, lunch", "passing (at dusk)", "visited (on foot)", "noon position (estimated)", "aground", "stop, lunch (left 11:20)", "embarks by galeota", "lodging", "departure, arrival", "writes to his sister Januária, Condessa d'Áquila (in Europe)", "official dinner, so he is not at Petrópolis", "inauguration of the equestrian statue of his father, Pedro I", "a quick trip to see improvements made on the estate during his ten years away")],
                         ["stay", "departure", "arrival", "passing", "visit", "sea", "note", "stop", "embark", "stay", "trip", "letter", "visit", "visit", "visit"])

    def test_what_the_table_says_of_the_date_is_not_lost(self):
        """A day planned, a presence not stated, a date that is not his own: each says so on the card, and the first two are not told as known."""
        plain = re.compile(r"(day|exact .*|range \((hours|day)\).*|range|day \([^)]*\b(mass|chamber|Corpus Christi)\)|day \((date of the letter|date of the act|after the coronation)\)|day \[(the entry mentions|day trip|travel day).*)$")
        for r in D["rows"]:
            t = BY[r["row"]]["date_exact_or_range"]
            if not plain.match(t) or "uncertain" in t or "garbled" in t:
                self.assertTrue("note" in r or "doubt" in r or "from" in r, t)
            self.assertEqual(bool(r.get("soft")), "planned" in t or "not stated" in t or "does not say he was" in t, t)
        for n in D["notes"]:
            self.assertTrue(all(n[l] for l in LANGS))
        at = lambda d, i: next(r for r in D["rows"] if r["d"] == d and i in r["say"]); x, y = at("1878-09-24", "for São Paulo"), next(r for r in D["rows"] if r["d"] == "1878-09-24" and r["say"] == "São Paulo")
        self.assertNotIn("u", x); self.assertIn("16", x["doubt"]["en"]); self.assertNotIn("doubt", y); self.assertIn("latest", D["notes"][y["note"]]["en"])          # he cannot have left at four and arrived before five
        t = at("1876-06-08", "Concord"); self.assertEqual(t["u"], 330); self.assertIn("7 June", t["doubt"]["en"]); self.assertLess(P.km(D["places"][t["p"]]["c"], (-71.53, 43.18)), 6)
        self.assertEqual(sum(bool(r.get("soft")) for r in D["rows"]), 7)          # so many days are only planned, or do not say that he was there

    def test_the_table_to_take_away_holds_every_record_with_its_place_and_source(self):
        with open(ROOT + "/site/public/export/pedro-ii-days.csv", encoding="utf-8-sig", newline="") as f:
            C = list(csv.DictReader(f))
        self.assertEqual(len(C), len(R)); self.assertTrue(all(c["address"].startswith("https://") and c["source"] and c["how_placed"] for c in C))
        self.assertTrue(all(len(c["words"]) <= 121 for c in C if "translation" in c["standing"])); self.assertEqual([c["day"] for c in C], [r["d"] for r in D["rows"]] + [f"{r['a']} to {r['b']}" for r in D["loose"]])

    def test_the_file_is_small_enough_to_open_at_once(self):
        self.assertLess(os.path.getsize(FILE), 1_000_000)


if __name__ == "__main__":
    unittest.main()
