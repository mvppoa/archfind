"""Places where finds may lie along the lives of the two emperors (tools/montar_achados.py, from trail/<person>-achados.txt)."""
import csv, json, math, os, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT + "/tools")
import montar_achados as A
LANGS = ("en", "pt", "fr"); SITE = ROOT + "/site/public"

SAMPLE = """
# a comment
page folha || https://example.org/a || Folha, 2022 | Folha, 2022 | Folha, 2022 || opened
page booklet || https://example.org/b || A booklet | Um folheto | Une brochure || summary
place wall 1859-11-28 old -34.87 -8.05 1.5 open
n The wall | O muro | Le mur
q 3 p. 10 || uns alicerces à flor do chão || foundations level with the ground | des fondations à fleur de sol
why He knew them. | Ele os reconheceu. | Il les reconnut.
+ seen fixed lasting
- town
now Nothing found. | Nada achado. | Rien trouvé. || folha booklet
reg PE1 || another wall | outro muro | un autre mur
was open
place shed 1859-10-20 own -38.2 -9.4 3 open
n The shed | O barracão | Le hangar
q 2 p. 26 || o barracão || the shed | le hangar
why Built for him. | Feito para ele. | Fait pour lui.
+ built
- light
now Nothing found. | Nada achado. | Rien trouvé.
"""


def km(a, b):
    k = math.pi / 180
    return 6371 * math.hypot((b[0] - a[0]) * k * math.cos((a[1] + b[1]) * k / 2), (b[1] - a[1]) * k)


class Reading(unittest.TestCase):
    def test_a_place_is_read_with_its_words_reasons_and_pages(self):
        P = A.read(SAMPLE)
        w = P[0]
        self.assertEqual((w["id"], w["d"], w["kind"], w["c"], w["km"], w["state"]), ("wall", "1859-11-28", "old", [-34.87, -8.05], 1.5, "open"))
        self.assertEqual(w["n"]["pt"], "O muro")
        self.assertEqual(w["quotes"], [dict(src="3", page="p. 10", q="uns alicerces à flor do chão", tr=dict(en="foundations level with the ground", fr="des fondations à fleur de sol"))])
        self.assertEqual((w["plus"], w["minus"]), (["seen", "fixed", "lasting"], ["town"]))
        self.assertEqual([(p["url"], p["opened"]) for p in w["pages"]], [("https://example.org/a", True), ("https://example.org/b", False)])
        self.assertEqual(P[1]["pages"], [])
        self.assertEqual((w["reg"], w["was"]), ([dict(code="PE1", t=dict(en="another wall", pt="outro muro", fr="un autre mur"))], "open")); self.assertEqual((P[1]["reg"], P[1].get("was")), ([], None))

    def test_the_reasons_are_counted_apart_and_never_joined(self):
        w, s = A.read(SAMPLE)
        self.assertEqual((w["for"], w["against"]), (4, 1))          # seen counts two
        self.assertEqual((s["for"], s["against"]), (2, 1))
        self.assertFalse({"score", "chance", "probability"} & set(w))

    def test_a_line_that_cannot_be_read_is_named(self):
        for old, new in (("+ seen fixed lasting", "+ seen shiny"), (" 1.5 open", " 0.2 open"), (" 1.5 open", " 1.5 maybe"), ("n The wall | O muro | Le mur", "n The wall | O muro"), ("|| folha booklet", "|| nowhere"), ("1859-11-28 old", "1859-11-28 new")):
            with self.assertRaises(ValueError) as e:
                A.read(SAMPLE.replace(old, new))
            self.assertIn("line ", str(e.exception), old)

    def test_a_place_without_words_or_reasons_stops_the_build(self):
        for gone in ("q 3 p. 10 || uns alicerces à flor do chão || foundations level with the ground | des fondations à fleur de sol\n", "+ seen fixed lasting\n", "why He knew them. | Ele os reconheceu. | Il les reconnut.\n"):
            with self.assertRaises(ValueError) as e:
                A.read(SAMPLE.replace(gone, ""))
            self.assertIn("wall", str(e.exception))

    def test_words_that_are_not_in_the_source_stop_the_build(self):
        P = A.read(SAMPLE.replace("uns alicerces à flor do chão", "uns alicerces de ouro"))
        with self.assertRaises(SystemExit) as e:
            A.check_words(P[:1], lambda src, page: "havia uns alicerces à flor do chão sobre")
        self.assertIn("uns alicerces de ouro", str(e.exception))
        A.check_words(A.read(SAMPLE)[:1], lambda src, page: "havia uns alicerces à flor do chão sobre")

    def test_words_broken_by_an_old_print_are_found_as_they_are_shown(self):
        P = A.read(SAMPLE)[:1]; A.check_words(P, lambda src, page: "vi uns alicer- ces à flor do chão , e segui")
        with self.assertRaises(SystemExit):
            A.check_words(P, lambda src, page: "vi uns alicerces à beira do chão")

    def test_the_order_is_the_open_places_first_and_the_best_supported_of_them_first(self):
        P = A.read(SAMPLE + SAMPLE.split("\n", 4)[4].replace("place wall", "place wall2").replace("place shed", "place shed2").replace("3 open", "3 found"))
        self.assertEqual([p["id"] for p in A.order(P)], ["wall", "wall2", "shed", "shed2"])


class Register(unittest.TestCase):
    """IPHAN's register of archaeological sites beside the places: names and codes only, and only of sites that lie in the zone."""
    S = {"PE1": ("Muro velho", (-34.875, -8.051)), "PE2": ("Outro", (-34.86, -8.05)), "PE3": ("Longe", (-34.5, -8.05))}

    def test_the_sites_of_a_zone_are_counted_and_the_named_ones_get_their_name(self):
        P = A.read(SAMPLE); A.check_register(P, self.S); self.assertEqual(P[0]["reg"], dict(n=2, list=[dict(code="PE1", name="Muro velho", t=dict(en="another wall", pt="outro muro", fr="un autre mur"))])); self.assertEqual(P[1]["reg"], dict(n=0, list=[]))

    def test_a_code_that_is_not_there_or_lies_far_away_stops_the_build(self):
        for code in ("PE9", "PE3"):
            with self.assertRaises(SystemExit) as e:
                A.check_register(A.read(SAMPLE.replace("reg PE1", "reg " + code)), self.S)
            self.assertIn(code, str(e.exception))

    def test_a_place_outside_brazil_has_no_entry(self):
        P = A.read(SAMPLE.replace("-34.87 -8.05", "-8.6 41.1").replace("reg PE1 || another wall | outro muro | un autre mur\n", "")); A.check_register(P, self.S); self.assertNotIn("reg", P[0])


class OnTheSite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.F = {k: json.load(open(f"{SITE}/trail-{k}-finds.json", encoding="utf-8")) for k in ("pedro-i", "pedro-ii")}
        cls.D = {k: json.load(open(f"{SITE}/trail-{k}-days.json", encoding="utf-8")) for k in ("pedro-i", "pedro-ii")}

    def test_both_lives_have_places_of_both_kinds_where_the_records_give_them(self):
        self.assertGreaterEqual(len(self.F["pedro-ii"]["places"]), 25); self.assertGreaterEqual(len(self.F["pedro-i"]["places"]), 4)
        self.assertEqual({p["kind"] for p in self.F["pedro-ii"]["places"]}, {"old", "own"})

    def test_each_place_stands_on_a_day_of_the_life_that_brings_him_near_it(self):
        for k, F in self.F.items():
            for p in F["places"]:
                at = [self.D[k]["places"][r["p"]]["c"] for r in self.D[k]["rows"] if r["d"] == p["d"] and r.get("p") is not None]
                self.assertTrue(at, (p["id"], "no record of the day"))
                self.assertLess(min(km(c, p["c"]) for c in at if c), 45, p["id"])

    def test_everything_is_said_in_the_three_languages(self):
        def walk(x, path):
            if isinstance(x, dict):
                if set(x) & set(LANGS) and set(x) <= set(LANGS) and "tr" not in path[-1:]:
                    self.assertEqual(set(x), set(LANGS), path); self.assertTrue(all(isinstance(v, str) and v.strip() for v in x.values()), path)
                else:
                    [walk(v, path + [a]) for a, v in x.items()]
            elif isinstance(x, list):
                [walk(v, path + [i]) for i, v in enumerate(x)]
        for F in self.F.values():
            walk(F, [])
            for p in F["places"]:
                for q in p["quotes"]:
                    self.assertEqual(len(q["tr"]), 2)

    def test_no_place_is_a_point_and_no_chance_is_given(self):
        for k, F in self.F.items():
            self.assertTrue(all(p["km"] >= 1 for p in F["places"]))
            G = json.load(open(f"{SITE}/export/{k}-finds.geojson", encoding="utf-8"))
            self.assertEqual({f["geometry"]["type"] for f in G["features"]}, {"Polygon"}); self.assertEqual(len(G["features"]), len(F["places"]))
            self.assertNotRegex(json.dumps([[p["why"]["en"], p["now"]["en"]] for p in F["places"]]), r"%|\bprobab|\blikely to find")

    def test_the_counts_are_those_of_the_reasons_shown_and_every_reason_is_explained(self):
        for F in self.F.values():
            for p in F["places"]:
                self.assertEqual(p["for"], sum(F["reasons"][r]["n"] for r in p["plus"])); self.assertEqual(p["against"], len(p["minus"]))
                self.assertLessEqual(p["for"], F["most"]["for"]); self.assertLessEqual(p["against"], F["most"]["against"])
                self.assertFalse(p["state"] == "found" and not p["pages"], p["id"]); self.assertFalse(p["state"] == "lost" and "gone" not in p["minus"], p["id"])

    def test_the_law_is_told_for_every_country_with_a_place(self):
        self.assertIn("3.924", self.F["pedro-ii"]["law"]["pt"]); self.assertIn("IPHAN", self.F["pedro-i"]["law"]["en"]); self.assertIn("Portugal", self.F["pedro-i"]["law"]["en"])

    def test_the_register_shows_names_and_codes_and_never_where_a_site_lies(self):
        for k, F in self.F.items():
            self.assertIn("IPHAN", F["register"]["t"]["en"]); n = 0
            for p in F["places"]:
                self.assertEqual("reg" in p, -74 < p["c"][0] < -32 and p["c"][1] < 6, p["id"])
                for x in p.get("reg", {}).get("list", []):
                    self.assertEqual(set(x), {"code", "name", "t"}); self.assertRegex(x["code"], r"^[A-Z]{2}\d{7}BAST\d{5}$"); n += 1
            self.assertGreater(n, 5); self.assertNotRegex(json.dumps([p.get("reg") for p in F["places"]], ensure_ascii=False), r"\d+ ?(m|km|metres|metros|mètres)\b|\d+°")

    def test_what_the_register_proves_wrong_is_no_longer_told(self):
        """The quay where he landed was listed as never dug; the register has it as a site, its masonry kept."""
        P = {p["id"]: p for p in self.F["pedro-i"]["places"]}; self.assertEqual((P["quay"]["state"], P["quay"]["was"]), ("known", "open")); self.assertIn("RJ3304557BAST00029", [x["code"] for x in P["quay"]["reg"]["list"]])
        self.assertEqual([P[i]["state"] for i in ("arsenal", "theatre", "fountain", "curro")], ["near"] * 4)
        for F in self.F.values():
            for p in F["places"]:
                self.assertTrue("was" not in p or p["was"] != p["state"] and p["reg"]["list"], p["id"])

    def test_the_test_of_the_method_is_told_with_its_numbers_and_what_it_does_not_show(self):
        with open(ROOT + "/trail/achados-teste.json", encoding="utf-8") as f:
            t = json.load(f)
        self.assertEqual((t["n"], t["hit"]), (30, 21)); self.assertLess(t["p"], 0.01); self.assertLess(t["exp"], t["hit"]); self.assertGreater(t["lo"] / t["nlo"], t["hi"] / t["nhi"])          # more reasons do not mean more sites
        for F in self.F.values():
            for l, no in (("en", "not a ranking"), ("pt", "não é uma classificação"), ("fr", "n'est pas un classement")):
                s = F["limits"][l]; self.assertNotIn("{", s); self.assertIn(no, s); self.assertTrue(all(str(t[k]) in s for k in ("n", "hit", "exp", "lo", "nlo", "hi", "nhi")), s)

    def test_the_table_for_other_programs_has_a_row_for_each_place(self):
        for k, F in self.F.items():
            R = list(csv.DictReader(open(f"{SITE}/export/{k}-finds.csv", encoding="utf-8-sig", newline="")))
            self.assertEqual([r["id"] for r in R], [p["id"] for p in F["places"]])
            for r in R:
                self.assertTrue(r["words"] and r["source"] and r["reasons_for"] and r["known_today"] and r["zone_radius_km"]); self.assertEqual(r["registered_sites_in_zone"] != "", "reg" in next(p for p in F["places"] if p["id"] == r["id"]))

    def test_the_trail_files_point_to_their_places(self):
        for k in self.F:
            for l in LANGS:
                T = json.load(open(f"{SITE}/trail-{k}{'' if l == 'en' else '.' + l}.json", encoding="utf-8"))
                self.assertEqual(T["finds"], f"trail-{k}-finds.json"); self.assertIn(f"export/{k}-finds.csv", [e[0] for e in T["exports"]])


if __name__ == "__main__":
    unittest.main()
