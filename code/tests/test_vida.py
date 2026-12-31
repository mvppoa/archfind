"""The hand file of a life told by its stops: days, places, words from sources in any language, and the ways by sea between them. Made-up lives only."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import vida as V

TEXT = """
# a comment
source log en B || https://example.org/log || Log of the Ann || The log | O livro | Le journal || printed 1800 | impresso 1800 | imprimé 1800 || by her master | do mestre | de son maître
source let pt A || https://example.org/let || Cartas || Letters | Cartas | Lettres || 1810 | 1810 | 1810 || his own | dele | de lui
source mod en C || https://example.org/mod || A study || Study | Estudo | Étude || modern | moderno | moderne || a later work | obra posterior | ouvrage postérieur
person bea || Bea || Beatrice || the girl | a filha | la fille
group sea || At sea | No mar | En mer || By ship. | De navio. | En navire.
run ann sea || the Ann | o Ann | l'Ann
@ 1800-01-01 09:30 go -9.3 38.6 place
pl The bar | A barra | La barre
n A note. | Uma nota. | Une note.
S He sails | Ele parte | Il part
w Out. | Fora. | Dehors.
l No hour. | Sem hora. | Pas d'heure.
q log p. 3 || We sailed. || Partimos. | Nous partîmes.
P bea with || aboard | a bordo | à bord || log p. 4 || Bea aboard. || Bea a bordo. | Bea à bord.
via -10 38
usual south 20 10 0 || canaries bahia
call cape -25 15 near
pl Cape | Cabo | Cap
q log p. 9 || Water. || Água. | De l'eau.
@ 1800-01-12 -- gale - - course
pl In a gale | Num temporal | Dans une tempête
@ 1800-01-20 -- land -38.5 -13 near worked
pl Bahia | Bahia | Bahia
S He lands | Ele chega | Il arrive
w Here. | Aqui. | Ici.
l Little. | Pouco. | Peu.
ref mod || The study gives the day. | O estudo dá o dia. | L'étude donne le jour.
ashore
@ 1800-02-02 -- town -38.4 -12.9 known
pl Town | Vila | Bourg
S He writes | Ele escreve | Il écrit
w A letter. | Uma carta. | Une lettre.
l Little. | Pouco. | Peu.
q let || Cheguei hontem. || I came yesterday. | Je suis arrivé hier.
"""


class Reading(unittest.TestCase):
    def setUp(self):
        self.v = V.read(TEXT); self.m = {x["id"]: x for x in self.v["marks"]}; self.s = {x["id"]: x for x in self.v["stops"]}

    def test_a_moment_with_an_hour_and_one_with_the_day_only(self):
        self.assertEqual((self.m["go"]["u"], self.m["go"]["level"], self.m["go"]["run"], self.m["go"]["c"]), (570, "written", "ann", [-9.3, 38.6]))
        self.assertEqual((self.m["land"]["u"], self.m["land"]["level"], self.m["land"]["site"]), (720, "worked", "near")); self.assertEqual(self.m["town"]["level"], "day"); self.assertNotIn("run", self.m["town"])

    def test_the_words_of_a_source_in_english_are_put_into_the_two_other_languages(self):
        q = self.s["go"]["quotes"][0]; self.assertEqual((q["q"], q["src"], q["page"]), ("We sailed.", "log", "p. 3")); self.assertEqual(q["tr"], {"pt": "Partimos.", "fr": "Nous partîmes."})
        self.assertEqual(self.s["town"]["quotes"][0]["tr"], {"en": "I came yesterday.", "fr": "Je suis arrivé hier."}); self.assertEqual(self.s["town"]["quotes"][0]["page"], "")

    def test_the_grade_is_that_of_the_best_source_the_stop_rests_on(self):
        self.assertEqual([self.s[k]["grade"] for k in ("go", "land", "town")], ["B", "C", "A"]); self.assertEqual(self.s["land"]["refs"], [dict(src="mod", t=dict(en="The study gives the day.", pt="O estudo dá o dia.", fr="L'étude donne le jour."))])

    def test_the_way_through_the_points_and_the_usual_course(self):
        self.assertEqual(self.v["ways"]["ann"], [("mark", "go"), ("via", [-10.0, 38.0]), ("usual", "south", [20, 10, 0], "canaries", "bahia"), ("call", "cape", [-25.0, 15.0]), ("pace", "gale"), ("mark", "land")])

    def test_a_call_whose_day_is_not_known_and_a_day_whose_place_is_not_known(self):
        c, g = self.m["cape"], self.m["gale"]; self.assertEqual((c["iso"], c["u"], c["level"], c["c"]), (None, None, "worked", [-25.0, 15.0])); self.assertEqual(c["quotes"][0]["tr"]["fr"], "De l'eau.")
        self.assertEqual((g["iso"], g["c"], g["level"], g["site"]), ("1800-01-12", None, "day", "course"))

    def test_the_people_and_the_words_that_name_them(self):
        p = self.v["people"][0]; self.assertEqual((p["id"], p["name"], p["also"], p["role"]["fr"]), ("bea", "Bea", ["Beatrice"], "la fille")); self.assertEqual(p["seen"][0]["stop"], "go")
        self.assertEqual((p["seen"][0]["kind"], p["seen"][0]["what"]["pt"], p["seen"][0]["quotes"][0]["q"]), ("with", "a bordo", "Bea aboard."))

    def test_what_cannot_be_read_names_its_line(self):
        for bad in ("zz x", "@ 1800-01-01 9h x 1 2 place", "@ 1800-01-01 -- x 1 2 somewhere", "w only one", "q nosuch || a || b | c"):
            with self.subTest(bad), self.assertRaisesRegex(ValueError, "line"):
                V.read(TEXT + "\n" + bad)

    def test_a_stop_without_a_text_a_limit_or_a_source_is_refused(self):
        for gone in ("w A letter. | Uma carta. | Une lettre.", "l Little. | Pouco. | Peu.\nq let || Cheguei hontem. || I came yesterday. | Je suis arrivé hier."):
            with self.assertRaisesRegex(ValueError, "town"):
                V.read(TEXT.replace(gone, ""))

    def test_days_out_of_order_are_refused(self):
        with self.assertRaisesRegex(ValueError, "order"):
            V.read(TEXT.replace("1800-02-02", "1799-02-02"))


if __name__ == "__main__":
    unittest.main()
