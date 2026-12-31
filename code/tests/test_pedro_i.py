"""The trail of Dom Pedro I as the site gets it. Build first: tools/lugares_pedro.py, tools/montar_dias_pedro.py and tools/montar_pedro.py, each with pedro-i. Run: python -m unittest tests.test_pedro_i"""
import csv, difflib, json, os, re, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT + "/tools")
import lugares_pedro as P
import montar_dias_pedro as M
S, LANGS = ROOT + "/site/public/", ("en", "pt", "fr")


def read(name):
    with open(S + name, encoding="utf-8") as f:
        return json.load(f)


D = read("trail-pedro-i-days.json")
R = {i: r for i, r in enumerate(P.read(ROOT + "/trail/pedro-i/pedro_i_acts.csv"), 2)}
ALL = D["rows"] + D["loose"]
with open(ROOT + "/trail/pedro-i/places.txt", encoding="utf-8") as f:
    READ = {int(m[1]): m[2].strip() for m in re.finditer(r"^read (\d+) = (.+)$", f.read(), re.M)}          # words of a bad scan, put right by hand


class Days(unittest.TestCase):
    def test_every_record_is_there_with_its_day_or_its_month(self):
        self.assertEqual(sorted(x["row"] for x in ALL), sorted(R)); self.assertEqual([x["d"] for x in D["rows"]], sorted(x["d"] for x in D["rows"]))
        for x in ALL:
            self.assertEqual("d" in x, P.dated(R[x["row"]])); self.assertTrue(x.get("d", x.get("a", "")).startswith(R[x["row"]]["date"][:7]))

    def test_a_later_work_is_never_taken_for_a_record_of_the_time(self):
        later = {x["row"] for x in ALL if D["sources"][x["s"]].get("other") == 3}
        self.assertEqual(later, {i for i, r in R.items() if r["authenticity"].startswith(("LEAD", "text of the decree as printed in a contemporary biography", "near-contemporary history"))}); self.assertGreaterEqual(len(later), 24)

    def test_the_words_of_the_museum_are_not_copied(self):
        for x in ALL:
            lead = R[x["row"]]["authenticity"].startswith("LEAD"); self.assertEqual(x["q"], "" if lead else READ.get(x["row"]) or M.words(R[x["row"]]))

    def test_what_is_not_a_letter_is_told_in_three_languages(self):
        for x in ALL:
            r = R[x["row"]]
            if r["kind"] != "letter" or r["authenticity"].startswith("LEAD"):
                self.assertIsInstance(x.get("did"), dict, r["place_type"]); self.assertTrue(all(x["did"][l] for l in LANGS))

    def test_the_record_of_the_city_council_is_not_called_his_own(self):
        council = [x for x in ALL if R[x["row"]]["authenticity"].startswith("the Senado")]
        self.assertTrue(council); self.assertTrue(all(x["o"] == 2 for x in council)); self.assertFalse(any("o" in x for x in ALL if x not in council))

    def test_what_his_wife_wrote_of_him_is_hers_and_does_not_place_him(self):
        """Leopoldina in Rio tells where he is as far as she knows: her letters are not his, stand under their own title, and make no day of his life a known one."""
        hers = [x for x in ALL if R[x["row"]]["drafted_by"] == "Leopoldina"]; self.assertEqual([x["d"] for x in hers], ["1822-04-15", "1822-08-20", "1822-09-12"])
        for x in hers:
            s = D["sources"][x["s"]]; self.assertEqual(s.get("other"), 1); self.assertIn("Leopoldina", s["short"]["en"]); self.assertEqual(x.get("soft"), 1); self.assertIn("as far as she knew", D["notes"][x["note"]]["en"])
        self.assertEqual([x["d"] for x in ALL if x.get("soft") and x not in hers], ["1808-03-05", "1808-03-06", "1810-10-12", "1818-10-12", "1818-10-19", "1831-06-09"])

    def test_a_feast_of_the_royal_family_that_does_not_name_him_does_not_place_him(self):
        for x in (x for x in D["rows"] if x["d"] in ("1818-10-12", "1818-10-19") or x["d"] == "1810-10-12" and x["u"] == 960):
            self.assertEqual(x["soft"], 1); self.assertIn("without naming him", D["notes"][x["note"]]["en"])

    def test_his_first_wedding_is_told_by_a_man_of_the_time_hour_by_hour(self):
        at = lambda d: [(x.get("u"), D["places"][x["p"]]["n"]["en"]) for x in D["rows"] if x["d"] == d and x["s"] == "santos2"]
        self.assertEqual(at("1817-11-05"), [(1140, "behind Ilha das Cobras, Guanabara Bay")])
        self.assertEqual(at("1817-11-06"), [(840, "Navy Arsenal, Rio"), (None, "Rua Direita, Rio, now Rua Primeiro de Março"), (990, "Royal Chapel, Rio"), (1290, "Paço da Cidade, Rio")])
        self.assertEqual(D["sources"]["santos2"].get("other"), 1); self.assertNotEqual(D["sources"]["santos2"]["url"], D["sources"]["santos"]["url"])

    def test_a_date_reckoned_from_a_feast_says_so(self):
        for d in ("1808-06-16", "1808-06-23"):
            x = next(x for x in D["rows"] if x["d"] == d); self.assertIn("names the feast", D["notes"][x["note"]]["en"])
        self.assertIn("several days", D["notes"][next(x for x in D["rows"] if x["d"] == "1808-12-19")["note"]]["en"]); self.assertIn("about right", D["notes"][next(x for x in D["rows"] if x["d"] == "1810-10-12" and x["u"] == 960)["more"]]["en"])          # two things are said of that date: that he is not named, and that the hour is about right

    def test_the_print_is_shown_without_its_broken_words(self):
        x = next(x for x in D["rows"] if x["d"] == "1808-03-08" and x["q"]); self.assertEqual(x["q"], "Sereníssimos Senhores Principe da Beira, Infantes, e Infantas")

    def test_the_letters_a_scan_reads_wrongly_are_put_right_and_the_card_says_so(self):
        self.assertGreaterEqual(len(READ), 10); letters = lambda s: "".join(c for c in s.lower() if c.isalpha())
        for n, good in READ.items():
            x = next(x for x in ALL if x["row"] == n); self.assertEqual(x["q"], good); self.assertGreater(difflib.SequenceMatcher(None, letters(good), letters(R[n]["quote"]), autojunk=False).ratio(), 0.85, n)
            for l, word in (("en", "scan"), ("pt", "digitalização"), ("fr", "numérisation")):
                self.assertIn(word, x["doubt"][l])
        for x in ALL:          # nothing left of what the machine could not read
            if x["s"] in ("debret", "oneill"):
                self.assertNotRegex(x["q"], r"[\^>]|o\^|\b\w \w \w \w\b|\w-\s\w", x["row"])

    def test_the_two_books_that_do_not_name_him_say_so(self):
        for x in (x for x in ALL if x["s"] == "oneill"):
            self.assertTrue("is not named" in " ".join(D["notes"][x[k]]["en"] for k in ("note", "more") if k in x), x["d"])

    def test_a_book_that_gives_another_day_does_not_place_him_there(self):
        at = lambda d, s: next(x for x in D["rows"] if x["d"] == d and x["s"] == s)
        for d, s in (("1808-03-05", "oneill"), ("1808-03-06", "oneill"), ("1831-06-09", "debret")):
            x = at(d, s); self.assertEqual(x["soft"], 1); self.assertIn("another day", D["notes"][x["note"]]["en"])
        self.assertFalse(any(x.get("soft") for x in D["rows"] if x["d"] in ("1808-03-07", "1808-03-08", "1831-06-10")))

    def test_the_coronation_by_the_hour(self):
        self.assertEqual([x["s"] for x in D["rows"] if x["d"] == "1822-12-01"], ["debret"] * 4 + ["queluz", "armitage1"] + ["debret"] * 2)          # the books that give only the day stand beside the crowning
        day = [(x.get("u"), D["places"][x["p"]]["n"]["en"]) for x in D["rows"] if x["d"] == "1822-12-01" and x["s"] == "debret"]
        self.assertEqual(day, [(360, "palace of São Cristóvão, Rio"), (570, "Campo de Santana, Rio"), (675, "Paço da Cidade, Rio"), (None, "Imperial Chapel, Rio"), (1050, "Paço da Cidade, Rio"), (None, "palace of São Cristóvão, Rio")])

    def test_a_date_that_we_set_says_so(self):
        for d, word in (("1821-02-26", "gives no date"), ("1822-05-13", "gives no date")):
            x = next(x for x in D["rows"] if x["d"] == d and x["s"] == "debret"); self.assertIn(word, D["notes"][x["note"]]["en"])
        self.assertIn("22 April", next(x for x in D["rows"] if x["d"] == "1821-04-26")["doubt"]["en"]); self.assertIn("no date", next(x for x in D["rows"] if x["d"] == "1808-01-24")["doubt"]["en"])

    def test_every_place_named_is_on_the_map(self):
        none = {R[x["row"]]["place"] for x in ALL if D["places"][x["p"]]["c"] is None}
        self.assertEqual(len(none), 6, none)          # the towns on the road, the port left blank, what his wife in Rio wrote of him on his two rides of 1822, and a day at sea without a position
        for p in D["places"]:
            self.assertTrue(all(p["n"][l] for l in LANGS)); self.assertNotEqual(p["how"], "?")

    def test_the_landing_and_the_first_fight_at_porto_rest_on_a_man_who_was_there(self):
        for d in ("1832-02-10", "1832-06-27", "1832-07-08", "1832-07-10"):
            self.assertIn("mins", [x["s"] for x in D["rows"] if x["d"] == d], d)
        self.assertEqual(D["sources"]["mins"].get("other"), 1); self.assertEqual({x["u"] for x in D["rows"] if x["d"] == "1832-07-08" and x["s"] == "mins"}, {600, 1140})

    def test_a_history_written_later_does_not_confirm_a_day_of_1822_or_1826_and_a_resident_does_for_1829(self):
        self.assertEqual((D["sources"]["armitage1"].get("other"), D["sources"]["armitage2"].get("other")), (3, 1))
        self.assertEqual({x["d"] for x in D["rows"] if x["s"] == "armitage1"}, {"1822-08-14", "1822-09-07", "1822-09-15", "1822-10-12", "1822-12-01", "1823-05-03", "1823-11-12", "1824-03-25", "1826-04-01", "1826-05-06", "1826-11-24", "1827-01-15"})
        self.assertIn("1829-10-17", {x["d"] for x in D["rows"] if x["s"] == "armitage2"})

    def test_the_table_to_take_away(self):
        with open(S + "export/pedro-i-days.csv", encoding="utf-8-sig", newline="") as f:
            C = list(csv.DictReader(f))
        self.assertEqual(len(C), len(ALL)); self.assertTrue(all(c["source"] and c["address"].startswith("https://") for c in C))


if __name__ == "__main__":
    unittest.main()
