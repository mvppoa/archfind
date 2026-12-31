"""The trail of Dom Pedro I as the site gets it: his stops, his voyages and the places worked out for the days at sea, against the saved sources and in three languages.
Build first: tools/passagens_pedro_i.py, tools/linhas_pedro_i.py, tools/montar_pedro_i.py. Run: python -m unittest tests.test_trilha_pedro_i"""
import csv, json, os, re, sys, unittest
from datetime import date, timedelta
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT + "/tools")
import vapor as V
import vida
from trilha import quote_in
from montar_dias_pedro import whole
S, LANGS = ROOT + "/site/public/", ("en", "pt", "fr")


def text(p, enc="utf-8"):
    with open(p, encoding=enc) as f:
        return f.read()


def read(name):
    return json.loads(text(S + name))


T = {l: read("trail-pedro-i.json" if l == "en" else f"trail-pedro-i.{l}.json") for l in LANGS}
E, W = T["en"], json.loads(text(ROOT + "/trail/pedro-i/ways.json"))
DOC = ROOT + "/documents/dom_pedro_i/texts/"
HELD = dict(filhos=ROOT + "/trail/pedro-i/text/filhos.txt", cartas1822=DOC + "cartas_1822_lisboa_excerpt.txt", atos=DOC + "abdicacao_1831_testamentos_1832_1834_fala_1823.txt", proclama=DOC + "proclamacao_1822-09-08_paulistanos.txt",
            smith=DOC + "despatches_1807_departure_from_lisbon_smith_strangford.txt", graham=DOC + "graham_journal_1823_excerpts.txt", walsh=ROOT + "/documents/dom_pedro_ii/texts/walsh_notices_of_brazil_1830_vol1_pedro_ii_excerpts.txt")
HELD.update(mins=DOC + "mins_naval_expedition_portugal_1833_excerpts.txt", armitage1=DOC + "armitage_history_of_brazil_1836_vol1_excerpts.txt", armitage2=DOC + "armitage_history_of_brazil_1836_vol2_excerpts.txt")
HELD.update(leopoldina=ROOT + "/trail/pedro-i/text/leopoldina.txt", sissonjb=ROOT + "/documents/dom_pedro_ii/texts/sisson_galeria_1861_jose_bonifacio_excerpt.txt")
HELD.update(debret=ROOT + "/documents/dom_pedro_ii/texts/debret_1839_vol3_excerpts.txt", oneill=DOC + "oneill_concise_account_1809_excerpts.txt")
HELD.update({k: DOC + f"santos_memorias_reino_do_brazil_1825_vol{n}_excerpts.txt" for k, n in (("santos", 1), ("santos2", 2))})
SAID = {m["id"]: m["said"] for m in vida.read(text(ROOT + "/trail/pedro-i/vida.txt"))["marks"]}
STOP, MARK = {s["id"]: s for s in E["stops"]}, {m["id"]: m for m in E["hours"]["marks"]}


def quotes(t):
    for s in t["stops"]:
        yield from ((q[1], q[2], q[0], q[3] if len(q) > 3 else "") for q in s["quotes"])
    for p in t["people"]:
        yield from ((x["src"], x["where"], x["quote"], x.get("quote_tr", "")) for x in p["seen"] if x.get("quote"))
    for m in t["hours"]["marks"]:
        if m["q"]:
            yield m["src"], m["page"], m["q"], m.get("tr", "")


class Words(unittest.TestCase):
    def test_every_quotation_stands_word_for_word_in_the_saved_source(self):
        n = 0
        with open(ROOT + "/trail/pedro-i/pedro_i_acts.csv", encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        table = dict(egas=" // ".join([r["quote"] for r in rows if "Egas" in r["source"]] + [text(ROOT + "/trail/pedro-i/text/egas.txt")]))
        for src, page, q, _ in quotes(E):
            t = table.get(src) or text(HELD[src])
            if src in ("santos", "santos2", "leopoldina"):
                t = whole(t)
            if src in ("filhos", "leopoldina"):
                t = t.split(f"=== PDF page {page.split()[-1]} ===")[1].split("=== PDF page")[0]
            self.assertTrue(quote_in(q, t) or quote_in(q, whole(t)), (src, page, q)); n += 1
        self.assertGreater(n, 40)

    def test_nothing_is_quoted_from_the_museum_or_the_modern_study(self):
        for l in LANGS:
            self.assertFalse([q for q in quotes(T[l]) if q[0] in ("queluz", "light")])
        for s in E["stops"]:
            if s["grade"] == "C":
                self.assertTrue(s["refs"] or s["quotes"], s["id"]); self.assertLessEqual({q[1] for q in s["quotes"]}, {"armitage1"}, s["id"])          # of the later works only the one of 1836 is old enough to quote

    def test_a_translation_stands_beside_the_words_only_where_the_page_is_in_another_language(self):
        for l in LANGS:
            for src, _, q, tr in quotes(T[l]):
                self.assertEqual(bool(tr), E["sources"][src]["lang"] != l, (l, q))
            self.assertTrue(T[l]["quote_note"])


class Life(unittest.TestCase):
    def test_from_queluz_to_queluz_every_day_once(self):
        seg = E["days"]["segments"]; self.assertEqual((seg[0]["a"], seg[-1]["b"]), ("1798-10-12", "1834-09-24")); self.assertEqual((E["stops"][0]["id"], E["stops"][-1]["id"]), ("birth", "death"))
        for a, b in zip(seg, seg[1:]):
            self.assertEqual(date.fromisoformat(a["b"]) + timedelta(1), date.fromisoformat(b["a"]))

    def test_what_a_later_work_says_is_graded_so_and_says_it_proves_nothing_by_itself(self):
        later = [s for s in E["stops"] if s["grade"] == "C"]; self.assertGreater(len(later), 15); self.assertIn("ipiranga", [s["id"] for s in later])
        for s in E["stops"]:
            self.assertEqual("later work" in s["proves"], s["grade"] == "C", s["id"])
        self.assertEqual(STOP["fico"]["grade"], "A"); self.assertEqual(STOP["leave1807"]["grade"], "B")

    def test_his_boyhood_in_rio_is_told_by_a_man_of_the_time(self):
        for i, d in (("rio1808in", "1808-03-07"), ("landed1808", "1808-03-08"), ("queen1808", "1808-03-10"), ("corpus1808", "1808-06-16"), ("thanks1808", "1808-12-21"), ("fountain1809", "1809-05-13"), ("sister1810", "1810-05-13"), ("birthday1810", "1810-10-12"), ("tedeum1814", "1814-06-19")):
            self.assertEqual((STOP[i]["lo"], STOP[i]["grade"]), (d, "B")); self.assertEqual({q[1] for q in STOP[i]["quotes"]}, {"santos"})
        self.assertNotIn("1809 to 1816", E["scope"]); self.assertIn("1811 to 1813", E["scope"])

    def test_his_years_as_a_young_man_in_rio_are_told_by_the_same_man(self):
        for i, d in (("ajuda1816", "1816-03-29"), ("review1816", "1816-05-13"), ("audience1817", "1817-05-13"), ("bride1817", "1817-11-05"), ("landed1817", "1817-11-06"), ("wedding1", "1817-11-06"), ("night1817", "1817-11-06"), ("acclaim1818", "1818-02-06"), ("thanks1818", "1818-02-12"),
                     ("maria1819", "1819-04-04"), ("tedeum1819", "1819-04-05"), ("baptism1819", "1819-05-03"), ("gloria1819", "1819-06-27"), ("thornton1819", "1819-11-18"), ("oath1821", "1821-02-26"), ("joao1821", "1821-03-09"), ("baptism1821", "1821-03-27")):
            self.assertEqual((STOP[i]["lo"], STOP[i]["grade"]), (d, "B"), i); self.assertEqual({q[1] for q in STOP[i]["quotes"]} - {"debret"}, {"santos2"})
        self.assertNotIn("1818 to 1820", E["scope"]); self.assertNotIn("his first wedding", dict(E["method"])["Later works."])

    def test_the_day_of_his_coronation_goes_by_the_hour(self):
        """Debret, painter to the court, tells it: in by the Campo de Santana at half past nine, on foot to the chapel at a quarter past eleven, the oath signed at half past five."""
        day = [(s["id"], SAID[s["id"]]) for s in E["stops"] if s["lo"] == "1822-12-01"]
        self.assertEqual(day, [("crownride", "09:30"), ("crownwalk", "11:15"), ("crowned", ""), ("crownoath", "17:30")])
        for i, _ in day:
            self.assertIn("debret", {q[1] for q in STOP[i]["quotes"]}, i); self.assertEqual(STOP[i]["grade"], "B")

    def test_the_flight_begins_in_lisbon_and_goes_ashore_at_salvador(self):
        ids = [s["id"] for s in E["stops"]]; a = ids.index("leave1807")
        self.assertEqual(ids[a - 2:a], ["lisbon1807", "aboard1807"]); self.assertEqual(SAID["leave1807"], "07:00")
        self.assertEqual([i for i in ids if STOP[i]["lo"][:7] == "1808-01"], ["salvador", "landed0124", "bedford1808"]); self.assertEqual(STOP["london1808"]["lo"], "1808-06-04")
        for i in ("lisbon1807", "aboard1807", "landed0124", "bedford1808", "london1808"):
            self.assertTrue(re.search(r"name(s|d)? (him|the boy)", STOP[i]["limits"]), i)          # the book names his father only

    def test_where_two_books_give_two_days_both_are_told(self):
        self.assertIn("5 March", STOP["rio1808in"]["limits"]); self.assertIn("6 March", STOP["landed1808"]["limits"]); self.assertEqual((STOP["rio1808in"]["lo"], STOP["landed1808"]["lo"]), ("1808-03-07", "1808-03-08"))
        self.assertIn("Cherbourg", STOP["falmouth"]["limits"]); self.assertIn("9 June", STOP["cherbourg"]["limits"]); self.assertIn("22 April", STOP["farewell1821"]["limits"])

    def test_he_left_brazil_between_seven_and_eight(self):
        self.assertEqual(SAID["sail1831"], "07:30"); self.assertIn("entre sept et huit heures du matin", [q[0] for q in STOP["sail1831"]["quotes"]]); self.assertEqual(STOP["sail1831"]["grade"], "B")

    def test_the_title_of_perpetual_defender_stands_on_the_day_his_own_letter_gives(self):
        s = STOP["defender1822"]; self.assertEqual((s["lo"], s["grade"]), ("1822-05-13", "A")); self.assertEqual({q[1] for q in s["quotes"]}, {"egas", "debret"})
        self.assertIn("assumed", STOP["window1821"]["limits"])

    def test_the_acclamation_of_his_father_is_one_stop_with_two_witnesses(self):
        s = [s for s in E["stops"] if s["lo"] == "1818-02-06"]; self.assertEqual([x["id"] for x in s], ["acclaim1818"]); self.assertEqual({q[1] for q in s[0]["quotes"]}, {"santos2", "debret"})

    def test_the_assembly_he_opened_and_closed(self):
        self.assertEqual({q[1] for q in STOP["assembly"]["quotes"]}, {"graham", "armitage1"}); self.assertEqual(STOP["assembly"]["grade"], "B"); self.assertEqual(sum(s["lo"] == "1823-05-03" for s in E["stops"]), 1)
        for i, d in (("dissolves1823", "1823-11-12"), ("oath1824", "1824-03-25")):
            self.assertEqual((STOP[i]["lo"], STOP[i]["grade"]), (d, "C"))

    def test_the_days_counted_are_days_with_a_place(self):
        D = read("trail-pedro-i-days.json"); later = lambda r: D["sources"][r["s"]].get("other") == 3; held = [r for r in D["rows"] if D["places"][r["p"]]["c"] and not r.get("soft")]
        self.assertIn(f"{len({r['d'] for r in held})} days", E["scope"]); only = {r["d"] for r in held if later(r)} - {r["d"] for r in held if not later(r)}
        self.assertTrue(dict(E["method"])["Later works."].startswith(f"{len(only)} days"), only); self.assertNotIn("1808-03-08", only)

    def test_the_legs_join_the_stops_in_their_order(self):
        order = [s["id"] for s in E["stops"]]; self.assertEqual([(l["a"], l["b"]) for l in E["legs"]], list(zip(order, order[1:])))
        for l in E["legs"]:
            tv = l["routes"][0]["travel"]; self.assertEqual(bool(tv), l["close"]); self.assertTrue(tv or l["gap_text"])
            if tv:
                self.assertEqual(tv["coords"][0], STOP[l["a"]]["c"]); self.assertEqual(tv["coords"][-1], STOP[l["b"]]["c"])
        self.assertGreater(sum(l["close"] for l in E["legs"]), 9)


class Sea(unittest.TestCase):
    def test_every_day_at_sea_has_a_place(self):
        have = {m["iso"] for m in E["hours"]["marks"]}
        for a, b in (("1807-11-29", "1808-01-22"), ("1808-02-26", "1808-03-08"), ("1831-04-13", "1831-06-10"), ("1832-02-10", "1832-02-22"), ("1833-07-27", "1833-07-28")):
            d = date.fromisoformat(a)
            while d <= date.fromisoformat(b):
                self.assertIn(str(d), have); d += timedelta(1)

    def test_the_way_from_the_azores_to_the_landing_is_drawn_between_its_two_recorded_days(self):
        m = [x for x in E["hours"]["marks"] if x["run"] == "mindelo1832"]; self.assertEqual((m[0]["iso"], m[-1]["iso"], m[-1]["said"]), ("1832-06-27", "1832-07-08", "10:00")); self.assertEqual(len({x["iso"] for x in m}), 12)
        self.assertEqual((STOP["mindelo"]["grade"], STOP["wedding2"]["grade"], STOP["ipiranga"]["grade"], STOP["back1827"]["grade"]), ("B", "B", "C", "C")); self.assertEqual(len(E["hours"]["runs"]), 6)

    def test_the_marks_follow_each_other_along_the_way(self):
        for r in E["hours"]["runs"]:
            ms = [m for m in E["hours"]["marks"] if m.get("run") == r["id"]]; t = [(m["iso"], m["u"]) for m in ms]
            self.assertEqual(t, sorted(t)); self.assertEqual([m["km"] for m in ms], sorted(m["km"] for m in ms))
            for a, b in zip(ms, ms[1:]):
                days = (date.fromisoformat(b["iso"]) - date.fromisoformat(a["iso"])).days + (b["u"] - a["u"]) / 1440; knots = (b["km"] - a["km"]) / 1.852 / days / 24
                self.assertLess(knots, 12, (a["id"], b["id"]))

    def test_a_place_worked_out_is_never_called_recorded(self):
        for m in E["hours"]["marks"]:
            if re.match(r"n\d{4}", m["id"]):
                self.assertEqual((m["level"], m["spot"], m["q"]), ("worked", "worked", "")); self.assertIn("orked out", m["how"])
        self.assertEqual(MARK["sea1212"]["level"], "day"); self.assertEqual(MARK["sea1212"]["c"], [-14.28333, 37.78333]); self.assertEqual(MARK["gale1831"]["spot"], "worked"); self.assertEqual(MARK["faial"]["level"], "worked")

    def test_how_far_off_a_worked_out_place_may_be_is_told_with_it(self):
        for run, k in (("bahia1808", "south"), ("volage1831", "home")):
            w = W["waters"][k]; ms = [m for m in E["hours"]["marks"] if m.get("run") == run and m.get("near")]; self.assertGreater(len(ms), 30)
            for m in ms:
                self.assertEqual(m["near"], round(w["half"] * 1.852)); self.assertIn(str(w["half"]), m["how"]); self.assertIn(str(w["ships"]), m["how"])
            self.assertIn(f"{w['half']} sea miles", E["days"]["error"]["text"])
            band = next(r for r in E["hours"]["runs"] if r["id"] == run)["band"]; self.assertEqual(band[0], band[-1])
        self.assertFalse(MARK["n1807-12-03"].get("near"))          # between two recorded days an even pace is taken: no ships were asked

    def test_the_turn_for_salvador_falls_on_the_day_the_logs_give(self):
        """Not used in the reckoning: the study of the logs has the ship set her course for Salvador on 16 January. The usual way turns there at latitude 9.9 south."""
        m = MARK["n1808-01-16"]; self.assertLess(abs(m["c"][1] + 9.9), 1.0)

    def test_the_ship_enters_at_the_hour_told_and_he_lands_the_next_day(self):
        a, b, c = (MARK[k] for k in ("rio1808in", "anchored1808", "landed1808")); self.assertEqual([(m["iso"], m["said"]) for m in (a, b, c)], [("1808-03-07", "14:30"), ("1808-03-08", ""), ("1808-03-08", "16:00")])
        self.assertNotIn("n1808-03-08", MARK); self.assertNotEqual(b["level"], "worked"); l = next(l for l in E["legs"] if l["b"] == "landed1808"); self.assertNotIn("knots", l["routes"][0]["travel"]["text"]); self.assertIn("anchor", l["routes"][0]["travel"]["text"])

    def test_the_voyages_keep_to_the_water(self):
        for r in E["hours"]["runs"]:
            self.assertGreater(V.nm(r["coords"]), V.nm([r["coords"][0], r["coords"][-1]]) * 0.999)


class Languages(unittest.TestCase):
    def test_the_same_parts_in_each(self):
        def shape(x):
            return {k: shape(v) for k, v in x.items() if k not in ("tr", "quote_tr", "quote_note", "lang")} if isinstance(x, dict) else [shape(v) for v in x] if isinstance(x, list) else "text" if isinstance(x, str) and x else x
        def clean(t):
            t = json.loads(json.dumps(t))
            for s in t["stops"]:
                s["quotes"] = [q[:3] for q in s["quotes"]]
            return shape(t)
        for l in ("pt", "fr"):
            self.assertEqual(clean(T[l]), clean(E), l)

    def test_no_english_is_left_in_the_other_two(self):
        word = re.compile(r"\b(the|and|with|from|which|was|were|his|that|road|this|sea|day)\b", re.I)
        own = {q[2] for q in quotes(E)}
        def texts(x, k=""):
            if isinstance(x, dict):
                for a, b in x.items(): yield from texts(b, a)
            elif isinstance(x, list):
                for b in x: yield from texts(b, k)
            elif isinstance(x, str): yield k, x
        for l in ("pt", "fr"):
            for k, s in texts(T[l]):
                if k in ("url", "id", "k", "kind", "mode", "run", "a", "b", "stop", "stops", "has", "prev", "next", "zoom", "by", "level") or s in own or "the Gloria church" in s or s in {x["title"] for x in E["sources"].values()}: continue
                with self.subTest(lang=l, k=k):
                    self.assertIsNone(word.search(s), s)


class Site(unittest.TestCase):
    def test_he_stands_in_the_list_of_people_in_three_languages(self):
        p = next(x for x in read("trails.json") if x["id"] == "pedro-i"); self.assertEqual(list(p["languages"]), list(LANGS)); self.assertEqual(p["person"], "Dom Pedro I"); self.assertEqual(p["years"], "1798 to 1834")

    def test_the_tables_to_take_away(self):
        with open(S + "export/pedro-i-voyages.csv", encoding="utf-8-sig", newline="") as f:
            C = list(csv.DictReader(f))
        self.assertEqual(len(C), len(E["hours"]["marks"])); self.assertTrue(all(c["how_placed"] for c in C)); self.assertGreater(len(read("export/pedro-i.geojson")["features"]), len(C))
        for f, _ in E["exports"]:
            self.assertTrue(os.path.exists(S + f), f)


if __name__ == "__main__":
    unittest.main()
