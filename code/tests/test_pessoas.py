"""The people around the two emperors: every row of the documents' table of them (people_around_acts.csv) is told on the map once, with its words, its place and how it is known."""
import csv, json, math, os, re, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
sys.path.insert(0, ROOT + "/tools")
import montar_pessoas as M
from trilha import quote_in, whole
from tres import LANGS

SITE = ROOT + "/site/public/"
km = lambda a, b: 6371 * 2 * math.asin(math.sqrt(math.sin(math.radians(b[1] - a[1]) / 2) ** 2 + math.cos(math.radians(a[1])) * math.cos(math.radians(b[1])) * math.sin(math.radians(b[0] - a[0]) / 2) ** 2))


def read(name):
    with open(SITE + name, encoding="utf-8") as f:
        return json.load(f)


T = {(i, l): read(f"trail-{i}.json" if l == "en" else f"trail-{i}.{l}.json") for i in ("pedro-i", "pedro-ii") for l in LANGS}
WHO = {k: {p["id"]: p for p in t["people"]} for k, t in T.items()}
of = lambda life, who, day, l="en": [x for x in WHO[life, l][who]["seen"] if x["lo"] == day]


class Table(unittest.TestCase):
    def test_every_row_is_told_once_in_each_life_that_holds_its_day(self):
        rows = M.table(); told = M.told()
        for r in rows:
            for life in M.lives(r):
                self.assertEqual(len(told.get((life, r["row"]), [])), 1, (life, r["row"], r["person"], r["date"]))
        self.assertEqual({r["row"] for r in rows}, {n for _, n in told})

    def test_a_row_told_by_a_stop_has_that_person_at_that_stop_on_that_day(self):
        for (life, n), ((kind, stop),) in M.told().items():
            if kind == "stop":
                r = next(r for r in M.table() if r["row"] == n); hit = [x for x in WHO[life, "en"][M.who(life, r["person"])]["seen"] if x.get("stop") == stop]
                self.assertEqual([x["lo"] for x in hit], [r["date"][:10]], (n, stop))

    def test_the_records_of_a_person_follow_the_days(self):
        for (life, l), W in WHO.items():
            for p in W.values():
                self.assertEqual([x["lo"] for x in p["seen"]], sorted(x["lo"] for x in p["seen"]), (life, l, p["id"]))


class Told(unittest.TestCase):
    def test_the_same_records_in_three_languages(self):
        for life in ("pedro-i", "pedro-ii"):
            for i, p in WHO[life, "en"].items():
                for l in ("pt", "fr"):
                    q = WHO[life, l][i]; self.assertEqual([(x["lo"], x["hi"], x["c"], x.get("quote")) for x in p["seen"]], [(x["lo"], x["hi"], x["c"], x.get("quote")) for x in q["seen"]])
                    for x, y in zip(p["seen"], q["seen"]):
                        if "row" in x:
                            self.assertNotEqual(x["what"], y["what"]); self.assertNotEqual(x["trust"], y["trust"]); self.assertTrue(y["what"] and y["when"] and y["trust"])

    def test_a_translation_stands_under_words_of_another_language_only(self):
        for (life, l), W in WHO.items():
            for p in W.values():
                for x in p["seen"]:
                    if "row" in x:
                        self.assertEqual("quote_tr" in x, l != ("en" if x["src"].startswith("armitage") else "pt"), (life, l, x["row"]))

    def test_the_words_shown_stand_in_the_saved_source_on_the_page_named(self):
        for (life, l), W in WHO.items():
            for p in W.values():
                for x in p["seen"]:
                    if "row" in x:
                        n = re.search(r"p\. (\d+)", x["where"]); t = M.text(M.BY[x["row"]], n and int(n[1]))
                        self.assertTrue(quote_in(x["quote"], t) or quote_in(x["quote"], whole(t)), (x["row"], x["quote"]))

    def test_every_source_named_is_in_the_file(self):
        for (life, l), t in T.items():
            for p in t["people"]:
                for x in p["seen"]:
                    if x.get("src"):
                        self.assertTrue(t["sources"][x["src"]]["url"].startswith("https://"), x["src"])

    def test_the_little_ones_are_named_by_us_and_the_card_says_so(self):
        for who in ("isabel", "leopoldina2"):
            for day in ("1861-06-24", "1861-06-25", "1862-06-15"):
                for l, word in (("en", "identification"), ("pt", "identificação"), ("fr", "identification")):
                    hit = of("pedro-ii", who, day, l); self.assertTrue(hit, (who, day))
                    for x in hit:
                        self.assertIn("as pequenas", x["trust"]); self.assertIn(word, x["trust"])

    def test_the_two_leopoldinas_are_two(self):
        self.assertNotIn("leopoldina2", WHO["pedro-i", "en"]); self.assertNotIn("leopoldina", WHO["pedro-ii", "en"])
        self.assertTrue(all(x["lo"] < "1827" for x in WHO["pedro-i", "en"]["leopoldina"]["seen"])); self.assertTrue(all(x["lo"] > "1847" for x in WHO["pedro-ii", "en"]["leopoldina2"]["seen"]))
        self.assertIn("grandmother", WHO["pedro-ii", "en"]["leopoldina2"]["role"])

    def test_isabel_goes_into_exile_with_him_and_rejoins_him_in_porto(self):
        self.assertTrue(of("pedro-ii", "isabel", "1889-11-26")[0]["c"]); self.assertLess(km(of("pedro-ii", "isabel", "1889-12-02")[0]["c"], (-23.217, 19.95)), 1)
        x, = of("pedro-ii", "isabel", "1889-12-30"); self.assertIn("rejoins", x["what"]); self.assertIn("about 12:40", x["when"]); self.assertLess(km(x["c"], (-8.607, 41.148)), 2)
        self.assertFalse(of("pedro-ii", "isabel", "1889-12-28"))

    def test_the_letter_of_january_1822_says_that_its_month_is_doubtful(self):
        x, = of("pedro-i", "leopoldina", "1822-01-04"); self.assertIn("February", x["trust"])

    def test_a_letter_places_her_who_wrote_it_and_not_him(self):
        x, = of("pedro-i", "leopoldina", "1822-04-15"); self.assertTrue(x["c"]); self.assertFalse(of("pedro-i", "leopoldina", "1822-04-25"))


    def test_his_sister_comes_to_lisbon(self):
        A = of("pedro-ii", "francisca", "1850-02-02"); self.assertEqual(len(A), 2); self.assertIn("about 22:00", A[1]["when"]); self.assertLess(km(A[1]["c"], (-9.171, 38.707)), 1)
        self.assertIn("sister", WHO["pedro-ii", "en"]["francisca"]["role"]); self.assertEqual({x["src"] for x in A}, {"jobim"}); self.assertNotIn("francisca", WHO["pedro-i", "en"])

    def test_his_wife_in_white_plumes_at_the_acclamation(self):
        x, = of("pedro-i", "leopoldina", "1818-02-06"); self.assertEqual((x["stop"], x["src"]), ("acclaim1818", "debret"))


class Places(unittest.TestCase):
    def test_who_is_with_him_is_where_he_is(self):
        D = read("trail-pedro-ii-days.json"); his = {}
        for r in D["rows"]:
            if D["places"][r["p"]]["c"]:
                his.setdefault(r["d"], []).append(D["places"][r["p"]]["c"])
        for p in WHO["pedro-ii", "en"].values():
            for x in p["seen"]:
                if "row" in x and x["c"] and x["lo"] in his:
                    self.assertLess(min(km(x["c"], c) for c in his[x["lo"]]), 100 if "train" in x["place"] else 60, (p["id"], x["lo"], x["place"], his[x["lo"]]))

    def test_the_lake_and_the_hill_of_june_1861_lie_by_the_house_he_stayed_in(self):
        house = next(m["c"] for m in T["pedro-ii", "en"]["hours"]["marks"] if m["id"] == "home24")
        for x in WHO["pedro-ii", "en"]["isabel"]["seen"]:
            if "row" in x and x["lo"][:7] == "1861-06" and "arch" not in x["place"]:
                self.assertLess(km(x["c"], house), 0.6, x["place"])

    def test_a_mark_says_how_it_was_set(self):
        for (life, l), W in WHO.items():
            for p in W.values():
                for x in p["seen"]:
                    if "row" in x:
                        self.assertEqual(bool(x["c"]), bool(x["rough"]), (p["id"], x["row"]))

    def test_the_table_to_take_away(self):
        for life in ("pedro-i", "pedro-ii"):
            with open(SITE + f"export/{life}-people.csv", encoding="utf-8-sig", newline="") as f:
                R = list(csv.DictReader(f))
            self.assertEqual(sorted(int(r["row_in_table"]) for r in R), sorted(n for i, n in M.told() if i == life))
            for r in R:
                self.assertTrue(r["person"] and r["day"] and r["words"] and r["source"] and r["how_known"], r)
            for l in LANGS:
                self.assertIn(f"export/{life}-people.csv", [e[0] for e in T[life, l]["exports"]])


if __name__ == "__main__":
    unittest.main()
