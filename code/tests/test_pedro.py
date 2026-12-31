"""The trail of Dom Pedro II as the site gets it: three journeys, checked against the saved diary, the station table, the coast and each other language.
Build first: tools/linhas_pedro.py (the lines), then tools/montar_pedro.py. Run: python -m unittest tests.test_pedro
"""
import collections, csv, io, json, os, re, sys, unittest, zipfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import numpy as np
import linhas, vapor
from trilha import quote_in

S = os.path.join(ROOT, "site", "public")
LANGS = ("en", "pt", "fr")
def text(p, enc="utf-8"):
    with open(p, encoding=enc, newline="" if enc != "utf-8" else None) as f: return f.read()
def read(p): return json.loads(text(os.path.join(S, p)))
def name(l): return "trail-pedro-ii.json" if l == "en" else f"trail-pedro-ii.{l}.json"


def pages(vol):
    t = text(f"{ROOT}/documents/dom_pedro_ii/diaries/text/{vol}.txt")
    q = re.split(r"^=== PDF page (\d+) ===$", t, flags=re.M)
    return dict(zip(q[1::2], q[2::2]))


VOL = {k: pages(v) for k, v in dict(d2="VOL02", d8="VOL08", d24="VOL24", d11="VOL11", d27="VOL27", d29="VOL29").items()}
VOL |= {f"d{n}": pages(f"VOL{n:02d}") for n in (9, *range(30, 43))}          # the volumes that only the people around him are quoted from
T = {l: read(name(l)) for l in LANGS}
E = T["en"]


def numbers(s):
    """The numbers of a sentence, a quarter past and half past written out: '8 ¾' and '8.45' are the same. The editors' note marks (004) are not his."""
    s = re.sub(r"(?<!\d)0\d\d(?!\d)", "", s)
    for f, m in (("¼", " 15 "), ("½", " 30 "), ("¾", " 45 ")):
        s = s.replace(f, m)
    return collections.Counter(int(x) for x in re.findall(r"\d+", s))


def cuts(a, b, ring):
    """How many edges of an outline the straight line from a to b cuts."""
    p, q = ring[:-1], ring[1:]; side = lambda u, v, w: (v[..., 0] - u[..., 0]) * (w[..., 1] - u[..., 1]) - (v[..., 1] - u[..., 1]) * (w[..., 0] - u[..., 0])
    a, b = np.array(a, float), np.array(b, float)
    return int(np.count_nonzero(((side(a, b, p) > 0) != (side(a, b, q) > 0)) & ((side(p, q, a) > 0) != (side(p, q, b) > 0))))


def said(t):
    """Every quotation of a file, as (where it stands, words, source, page, translation)."""
    for s in t["stops"]:
        for q in s["quotes"]:
            yield s["id"], q[0], q[1], q[2], q[3] if len(q) > 3 else None
        for w in s["why"]:
            for q in w["quotes"]:
                yield s["id"] + "/" + w["k"], q[0], q[1], q[2], q[3] if len(q) > 3 else None
    for p in t["people"]:
        for x in p["seen"]:
            if x.get("quote"):
                yield "person " + p["id"], x["quote"], x["src"], x["where"], x.get("quote_tr")
    for m in t["hours"]["marks"]:
        yield "mark " + m["id"], m["q"], m["src"], m["page"], m.get("tr")


class Words(unittest.TestCase):
    def test_every_quotation_stands_word_for_word_on_its_page(self):
        n = 0
        for l in LANGS:
            for at, q, src, page, _ in said(T[l]):
                if src.startswith(("sisson", "jobim")):          # a text saved without pages: tests/test_pessoas.py reads its words
                    continue
                with self.subTest(at=at, lang=l):
                    self.assertTrue(quote_in(q, VOL[src][re.search(r"\d+", page)[0]]), q); n += 1
        self.assertGreater(n, 3 * 100)

    def test_the_original_is_the_same_in_every_language(self):
        for l in ("pt", "fr"):
            self.assertEqual([x[:3] for x in said(T[l])], [x[:3] for x in said(E)])

    def test_every_quotation_has_a_translation_and_portuguese_needs_none(self):
        for l in LANGS:
            for at, q, _, _, tr in said(T[l]):
                with self.subTest(at=at, lang=l):
                    self.assertFalse(tr) if l == "pt" else self.assertTrue(tr)

    def test_a_translation_keeps_the_numbers_and_the_names(self):
        names = ["Arsenal", "Abrolhos", "Apa", "Amazonas", "Belmonte", "Comandatuba", "Una", "Contas", "Castelhanos", "Paulo", "Tinharé", "Itajaí", "Bahia", "Correias", "Pedro do Rio", "Posse", "Piabanha",
                 "Julioca", "Luís Gomes", "Carlos Gomes", "Paraibuna", "Cachoeira", "Minas", "Simão Pereira", "Matias Barbosa", "Zamba", "Juiz de Fora", "Imperador", "Petrópolis", "Cristóvão", "Piraí",
                 "Mantiqueira", "Barbacena", "Saraiva", "Dantas", "Homem de Melo", "Martinho", "Halfeld", "Lages", "Prados", "Roussin", "Palmeira", "Marques Lisboa", "Gomensoro", "Ponte Ribeiro", "Feijó", "Bertioga", "Weber", "Keller",
                 "Cabo Frio", "Fernando", "Vicente", "Anaga", "Tenerife", "Teyde", "Granadilla", "Dakar", "Itabapoana", "Riachuelo", "Bugio", "Espichel", "Croskill", "Rosendo Muniz Barreto", "Nioac", "Seibold", "Rebouças", "Dória", "Espírito Santo"]
        for l in ("en", "fr"):
            for at, q, _, _, tr in said(T[l]):
                with self.subTest(at=at, lang=l):
                    self.assertEqual(numbers(q), numbers(tr), (q, tr))
                    for w in names:
                        if re.search(rf"(?<!\w){w}(?!\w)", q):
                            self.assertIn(w, tr)


class Ways(unittest.TestCase):
    def setUp(self):
        self.H = E["hours"]; self.runs = {r["id"]: r for r in self.H["runs"]}

    def test_the_ship_never_crosses_the_land(self):
        with zipfile.ZipFile(f"{ROOT}/trail/pedro/download/ne_10m_land.zip") as z:
            shp = z.read(next(n for n in z.namelist() if n.endswith(".shp")))
        land = [np.array(g) for g in vapor.shp_rings(shp, (-50, -25, 0, 42))]
        sea = [r for r in self.H["runs"] if r["mode"] == "sea"]
        self.assertEqual({r["id"] for r in sea}, {"apa", "apa6", "douroa", "dourob", "douroc", "dourod", "girondea", "girondeb", "alagoasa", "alagoasb"})
        for r in sea:
            line = linhas.Line(r["coords"]); first = 1.7 if r["id"] in ("apa", "dourod", "alagoasb") else 0          # the quay of Rio and the anchorage of Mindelo lie a sea mile inside the rough coastline:
            last = 1.7 if r["id"] == "alagoasa" else 0                                                       # there the count begins, or ends, off them
            c = line.part(first, line.length - last)
            with self.subTest(r["id"]):
                self.assertFalse([p for p in (c[0], c[-1]) if any(vapor._inside([p], g).any() for g in land)])
                for a, b in zip(c, c[1:]):          # begun in the water, it stays there if no leg cuts an edge of the coastline
                    self.assertEqual(sum(cuts(a, b, g) for g in land), 0, (a, b))

    def test_no_train_runs_on_a_line_not_yet_open(self):
        st = [(n, k, d) for n, k, d in E["railway"]["stations"]]
        a, b = (next(k for n, k, d in st if n == x) for x in ("São Cristóvão", "Barbacena"))
        linhas.must_be_open(st, a, b, "1881-03-26")
        with self.assertRaises(ValueError):
            linhas.must_be_open(st, a, b, "1861-06-23")          # when he went by road, the railway stopped at Belém
        self.assertEqual([r["mode"] for r in self.H["runs"] if any(m["iso"] < "1881" and m.get("run") == r["id"] for m in self.H["marks"])].count("rail"), 0)
        for m in self.H["marks"]:
            self.assertNotRegex(m["place"], "Ressaquinha|Carandaí")

    def test_the_marks_of_a_way_follow_each_other_and_lie_on_it(self):
        from datetime import date
        for r in self.H["runs"]:
            line = linhas.Line(r["coords"]); ms = [m for m in self.H["marks"] if m.get("run") == r["id"]]
            t = [date.fromisoformat(m["iso"]).toordinal() * 1440 + m["u"] for m in ms]
            self.assertEqual(t, sorted(t), r["id"]); self.assertEqual([m["km"] for m in ms], sorted(m["km"] for m in ms), r["id"])
            for m in ms:
                with self.subTest(m["id"]):
                    self.assertLess(linhas.km([line.at(m["km"]), m["c"]]), 0.2)

    def test_lengths_agree_with_the_records(self):
        k = {m["id"]: m["km"] for m in self.H["marks"] if "km" in m}
        self.assertAlmostEqual(k["barbacena"] - k["cristovao"], 374.732, delta=6)          # the official table of 1960
        self.assertAlmostEqual((k["station23"] - k["carriage"]) / 147, 1, delta=0.08)       # 24½ leagues of 6 km, by the diary
        self.assertAlmostEqual((k["run66"] - k["noon2"]) / 1.852, 66, delta=0.2)

    def test_the_clock_of_bahia_runs_ahead_of_that_of_rio(self):
        m = {x["id"]: x for x in self.H["marks"]}
        self.assertEqual(m["watch6"]["said"], "08:07"); self.assertAlmostEqual(m["watch6"]["u"], 487 - 18.6, delta=0.6)
        self.assertEqual(m["weigh6"]["u"], 375)

    def test_an_hour_or_a_place_that_is_worked_out_is_marked_so(self):
        for m in self.H["marks"]:
            with self.subTest(m["id"]):
                self.assertEqual(m["level"], "worked" if m["by"] in ("nohour", "reckoned") else "written")
                self.assertEqual(m["said"] == "", m["level"] == "worked")
                self.assertEqual(m["spot"], "worked" if m["by"] == "pace" else "record")


class Notes(unittest.TestCase):
    """What a careful reader would stumble over is said on the card."""
    M = {m["id"]: m for m in E["hours"]["marks"]}

    def test_fewer_miles_than_the_straight_line_are_called_impossible(self):
        for m in self.M.values():
            g = re.search(r"he wrote (\d+) sea miles; in a straight line there are (\d+)", m["how"])
            if g:
                self.assertEqual("cannot have had less" in m["how"], int(g[2]) > 1.05 * int(g[1]), m["id"])
        self.assertIn("cannot have had less", self.M["noon891202"]["how"]); self.assertNotIn("cannot have had less", self.M["noon870710"]["how"])

    def test_a_noon_written_down_later_says_so(self):
        for i, at in (("noon891124", "12:35"), ("noon891125", "12:25"), ("noon891202", "12:35")):
            self.assertIn(at, self.M[i]["note"] or "", i)


class Oceans(unittest.TestCase):
    """The three crossings: 1871 on the Douro, 1887 on the Gironde, 1889 into exile on the Alagoas."""
    RUNS = ("douroa", "dourob", "douroc", "dourod", "girondea", "girondeb", "alagoasa", "alagoasb")

    def setUp(self):
        self.M = {m["id"]: m for m in E["hours"]["marks"]}
        self.by = {r: [m for m in E["hours"]["marks"] if m.get("run") == r] for r in self.RUNS}

    def test_every_day_of_the_three_crossings_has_its_own_stop(self):
        from datetime import date, timedelta
        have = {s["lo"] for s in E["stops"]}
        for a, b in (("1871-05-25", "1871-06-12"), ("1887-06-30", "1887-07-15"), ("1889-11-19", "1889-12-07")):
            d = date.fromisoformat(a)
            while str(d) <= b:
                self.assertIn(str(d), have); d += timedelta(1)

    def test_longitudes_from_paris_are_told_from_greenwich(self):
        self.assertAlmostEqual(self.M["noon870702"]["c"][0], -(39 + 28 / 60) + 2.33722, delta=0.001)
        self.assertAlmostEqual(self.M["noon0610"]["c"][0], -(13 + 32 / 60), delta=0.001)
        self.assertIn("Paris", self.M["noon870702"]["how"]); self.assertNotIn("Paris", self.M["noon0610"]["how"])

    def test_the_ship_goes_at_the_speed_of_a_steamer_of_her_day(self):
        from datetime import date
        for r, ms in self.by.items():
            firm = [m for m in ms if m["spot"] == "record" and m["level"] == "written"]
            for a, b in zip(firm, firm[1:]):
                t = lambda m, k="u": date.fromisoformat(m["iso"]).toordinal() * 1440 + m.get(k, m["u"])
                hours = (t(b) - t(a, "leave") - (b["c"][0] - a["c"][0]) * 4) / 60; n = (b["km"] - a["km"]) / 1.852
                if n > 40:
                    with self.subTest(f"{a['id']} to {b['id']}"):
                        self.assertGreater(n / hours, 6.5); self.assertLess(n / hours, 15.5)

    def test_the_runs_he_wrote_are_those_the_map_measures(self):
        N = E["hours"]["noons"]; self.assertEqual(N["runs"]["n"], sum(1 for r in N["run_list"])); self.assertGreaterEqual(N["runs"]["n"], 18)
        self.assertLess(N["runs"]["median"], 6)
        far = {x["id"] for x in N["run_list"] if abs(x["measured"] - x["written"]) > 20}
        self.assertEqual(far, {"noon870707"}); self.assertTrue(self.M["noon870707"]["doubt"])
        for x in N["run_list"]:
            m = self.M[x["id"]]; self.assertRegex(VOL[m["src"]][m["page"][3:]], rf"(?<!\d){x['written']}(?!\d)")

    def test_the_noons_hidden_in_turn(self):
        import oceano
        N = E["hours"]["noons"]; self.assertGreaterEqual(N["n"], 18)
        self.assertLess(N["median"], 20); self.assertGreaterEqual(N["worst"], N["median"]); self.assertEqual(N["n"], len(N["list"]))
        a, x, b = (self.M[i] for i in ("noon891202", "noon891203", "noon891204"))
        self.assertAlmostEqual(next(k["nm"] for k in N["list"] if k["id"] == "noon891203"), oceano.hide_noons([dict(id=m["id"], t=i, c=m["c"]) for i, m in enumerate((a, x, b))])[0]["nm"], delta=0.2)

    def test_the_line_is_crossed_where_and_when_he_says(self):
        self.assertAlmostEqual(self.M["line71"]["c"][1], 0, delta=0.01); self.assertEqual(self.M["line71"]["u"], 810)
        m = self.M["line89"]; self.assertAlmostEqual(m["c"][1], 0, delta=0.01); self.assertEqual(m["level"], "worked"); self.assertLess(m["u"], 720); self.assertGreater(m["u"], 360)

    def test_the_hours_are_those_of_the_ship(self):
        for r, ms in self.by.items():
            for m in ms: self.assertEqual(m["clock"], "ship", m["id"])

    def test_the_exile_begins_at_the_first_position_and_says_so(self):
        self.assertEqual(self.by["alagoasa"][0]["id"], "noon891119"); s = next(s for s in E["stops"] if s["id"] == "noon891119")
        self.assertIn("does not say", s["limits"]); self.assertTrue(any(w["k"] == "unknown" for w in s["why"]))

    def test_an_entry_written_later_is_told_as_such(self):
        for i in ("calm71", "bahia71", "rio87"):
            s = next(s for s in E["stops"] if s["id"] == i); self.assertIn("later", s["how_text"])
        self.assertNotIn("later", next(s for s in E["stops"] if s["id"] == "noon0601")["how_text"])


class Hidden(unittest.TestCase):
    def test_the_errors_shown_are_those_the_marks_give(self):
        for r in E["hours"]["tests"]:
            with self.subTest(r["run"]):
                ms = [dict(id=m["id"], km=m["km"], t=m["t"], leave=m["t"] + m.get("leave", m["u"]) - m["u"]) for m in r["marks"]]
                each = linhas.hide_each(ms); sp = linhas.spread([x["off"] for x in each])
                self.assertEqual(r["each"]["n"], sp["n"]); self.assertAlmostEqual(r["each"]["median"], sp["median"], delta=0.6); self.assertAlmostEqual(r["each"]["worst"], sp["worst"], delta=0.6)
                al = linhas.spread([x["off"] for x in linhas.hide_all(ms)])
                self.assertAlmostEqual(r["all"]["median"], al["median"], delta=0.6); self.assertAlmostEqual(r["all"]["worst"], al["worst"], delta=0.6)
                self.assertGreaterEqual(sp["n"], 5)

    def test_a_place_worked_out_from_the_pace_is_not_used_to_test_the_pace(self):
        m = {x["id"]: x for x in E["hours"]["marks"]}
        used = {x["id"] for r in E["hours"]["tests"] for x in r["marks"]}
        self.assertFalse([i for i in used if m[i]["spot"] == "worked" or m[i]["level"] == "worked"])
        self.assertIn("minas", used); self.assertNotIn("pedra", used)

    def test_the_railway_day_says_it_cannot_be_tested(self):
        self.assertIn("train", E["hours"]["untested"]); self.assertTrue(E["hours"]["untested"]["train"])


class Languages(unittest.TestCase):
    def shape(self, x, at=""):
        if isinstance(x, dict):
            return {k: self.shape(v) for k, v in x.items()}
        if isinstance(x, list):
            return [self.shape(v) for v in x]
        return "text" if isinstance(x, str) and x else x if not isinstance(x, str) else ""

    def test_the_three_files_have_the_same_parts_and_the_same_figures(self):
        def clean(t):          # only the translation of a quotation may be missing, and only in Portuguese
            t = json.loads(json.dumps(t))
            for s in t["stops"]:
                s["quotes"] = [q[:3] for q in s["quotes"]]
                for w in s["why"]: w["quotes"] = [q[:3] for q in w["quotes"]]
            for p in t["people"]:
                for x in p["seen"]: x.pop("quote_tr", None)
            for m in t["hours"]["marks"]: m.pop("tr", None)
            t.pop("quote_note"); t.pop("lang"); return t
        base = self.shape(clean(E))
        for l in ("pt", "fr"):
            self.assertEqual(self.shape(clean(T[l])), base, l)

    def test_no_english_is_left_in_the_other_two(self):
        word = re.compile(r"\b(the|and|with|from|which|was|were|his|that|road|this)\b", re.I)
        def texts(x, k=""):
            if isinstance(x, dict):
                for a, b in x.items(): yield from texts(b, a)
            elif isinstance(x, list):
                for b in x: yield from texts(b, k)
            elif isinstance(x, str): yield k, x
        for l in ("pt", "fr"):
            for k, s in texts(T[l]):
                if k in ("url", "page", "file", "image", "edition", "licence", "id") or (k in ("k", "kind", "mode") and s in ("with", "road")): continue          # codes, never shown
                with self.subTest(lang=l, k=k):
                    self.assertIsNone(word.search(s), s)

    def test_every_sentence_of_the_pages_is_in_both_dictionaries(self):
        js = "".join(text(f"{S}/{f}") for f in ("day.js", "trail.js", "daylogic.mjs", "app.js", "finder.mjs"))
        asked = {m[1].replace("\\'", "'") for m in re.finditer(r"\btr\('((?:[^'\\]|\\.)*)'", js)}
        asked |= set(re.findall(r'data-tr(?:-\w+)?="([^"]+)"', text(f"{S}/day.html") + text(f"{S}/index.html")))
        asked |= set(re.findall(r"(?:\w+: |: |= )'([^']{20,})'", "".join(re.findall(r"export const UNCHECKED.*|const FAR.*|export const checked.*", text(f"{S}/finds.mjs")))))          # what is said beside a page
        self.assertGreater(len(asked), 80)
        for l in ("pt", "fr"):
            d = read(f"lang/{l}.json")
            self.assertEqual(sorted(asked - set(d)), [], l); self.assertEqual(sorted(set(d) - asked), [], l + ": words no page uses")
            for k, v in d.items():
                with self.subTest(lang=l, k=k):
                    self.assertTrue(v.strip()); self.assertEqual(sorted(re.findall(r"\{\w+\}", k)), sorted(re.findall(r"\{\w+\}", v)))

    def test_a_translation_is_marked_as_not_checked(self):
        self.assertIn("not yet checked by a person", E["quote_note"]); self.assertTrue(T["fr"]["quote_note"]); self.assertEqual(T["pt"]["quote_note"], "")


class Site(unittest.TestCase):
    def test_the_list_of_people_offers_him_with_three_languages_and_the_others_as_before(self):
        t = read("trails.json"); p = next(x for x in t if x["id"] == "pedro-ii")
        self.assertEqual(list(p["languages"]), list(LANGS)); self.assertEqual(p["file"], name("en"))
        for l in LANGS: self.assertTrue(os.path.exists(f"{S}/{p['languages'][l]}"))
        self.assertEqual([x["id"] for x in t if x["id"] not in {l.split(" ")[0] for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "iberia_franca.txt"), encoding="utf-8")}], ["alfred", "edward-the-elder", "athelstan", "edmund-i", "eadred", "eadwig", "edgar", "edward-the-martyr", "aethelred", "sweyn", "edmund-ironside", "cnut", "harold-i", "harthacnut", "edward-the-confessor", "harold-ii", "william", "william-ii", "henry-i", "stephen", "henry-ii", "richard-i", "john", "henry-iii", "edward-i", "edward-ii", "edward-iii", "richard-ii", "henry-iv", "henry-v", "henry-vi", "edward-iv", "edward-v", "clarence", "richard-iii", "henry-vii", "henry-viii", "edward-vi", "mary-i", "elizabeth-i", "james-i", "charles-i", "charles-ii", "james-ii", "william-iii", "mary-ii", "anne", "george-i", "george-ii", "george-iii", "george-iv", "william-iv", "victoria", "pedro-i", "pedro-ii", "liu-bang",
                                                "qin-shi-huang", "genghis-khan", "ogedei-khan", "alexander", "toyotomi-hideyoshi", "yi-sun-sin", "akbar", "cleopatra", "mansa-musa"])
        self.assertFalse([x for x in t if not x["id"].startswith("pedro-") and x["id"] != "liu-bang" and "languages" in x]); self.assertEqual(list(next(x for x in t if x["id"] == "liu-bang")["languages"]), ["en", "zh"])

    def test_every_stop_and_leg_the_file_names_is_there(self):
        ids = {s["id"] for s in E["stops"]}
        self.assertEqual({i for g in E["groups"] for i in g["stops"]}, ids)
        for l in E["legs"]:
            self.assertIn(l["a"], ids); self.assertIn(l["b"], ids)
            self.assertTrue(l["gap_text"] or l["close"])
        order = [s["id"] for s in E["stops"]]; self.assertEqual([(l["a"], l["b"]) for l in E["legs"]], list(zip(order, order[1:])))
        self.assertEqual([s["lo"] for s in E["stops"]], sorted(s["lo"] for s in E["stops"])); self.assertEqual([s["n"] for s in E["stops"]], list(range(1, len(order) + 1)))
        for s in E["days"]["segments"]:
            for k in s["has"] + [s["prev"], s["next"]]: self.assertTrue(k is None or k in ids)
        self.assertEqual(E["calendar"], "gregorian"); self.assertEqual(E["units"], "km"); self.assertIsNone(E["roman"])

    def test_the_segments_cover_every_day_of_his_life_once(self):
        from datetime import date, timedelta
        seg = E["days"]["segments"]
        self.assertEqual((seg[0]["a"], seg[-1]["b"]), ("1825-12-02", "1891-12-05"))
        for a, b in zip(seg, seg[1:]): self.assertEqual(date.fromisoformat(a["b"]) + timedelta(1), date.fromisoformat(b["a"]))

    def test_the_table_to_take_away_has_the_words_and_the_translations_in_their_own_columns(self):
        rows = list(csv.DictReader(io.StringIO(text(f"{S}/export/pedro-ii-hours.csv", "utf-8-sig"), newline="")))
        self.assertEqual(len(rows), len(E["hours"]["marks"]))
        for r, m in zip(rows, E["hours"]["marks"]):
            self.assertEqual(r["words_of_the_diary"], m["q"]); self.assertEqual(r["english_by_claude_unchecked"], m["tr"]); self.assertTrue(r["french_by_claude_unchecked"]); self.assertTrue(r["page"])
        g = read("export/pedro-ii.geojson"); self.assertGreater(len(g["features"]), len(rows))

    def test_no_page_offers_old_maps(self):
        for f in ("index.html", "people.html", "documents.html", "day.html", "sea.html", "app.js", "trail.js", "finder.mjs"):
            with self.subTest(page=f): self.assertNotRegex(text(f"{S}/{f}"), r"(?i)old maps?\b|allmaps|openseadragon|data\.json")
        for f in ("data.json", "vendor/osd", "vendor/allmaps.mjs"): self.assertFalse(os.path.exists(f"{S}/{f}"), f)


if __name__ == "__main__":
    unittest.main()
