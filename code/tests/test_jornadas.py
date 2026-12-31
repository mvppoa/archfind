"""The hand file of a journey: moments, words in three languages, stops and the people seen, read from plain lines. Made-up journeys only."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import jornadas as J, vapor as V

TEXT = """
# a comment
group g || A voyage | Uma viagem | Un voyage || By sea. | Por mar. | Par mer.
source d9 VOL09 9 || Uma viagem, 1/1 a 3/1/1870
person ana || Ana || Ana Maria, Aninha || a friend | uma amiga | une amie
run boat sea ship || the boat | o barco | le bateau
@ 1870-01-01 08:00 go near -43.16 -22.9 p1
q Largamos às 8h.
tr We cast off at 8. | Nous larguâmes à 8 h.
pl Rio | Rio | Rio
via -43.0 -23.1
S He sails | Ele parte | Il part
w It rains. | Chove. | Il pleut.
l No quay is named. | Nenhum cais é citado. | Aucun quai n'est nommé.
y with | She is there. | Ela está lá. | Elle est là.
yq Ana veio. || Ana came. | Ana vint. || 1
P ana with || comes on board | vem a bordo | vient à bord || Ana veio. || Ana came. | Ana vint. || 1
port dakar
@ 1870-01-02 12:00 n2 pos 21º20’15”S 41º59’W Paris p2 run=233 togo=2510
q Lat. 21º 20’ 15”
tr Lat. 21° 20' 15" | Lat. 21° 20' 15"
nt A note. | Uma nota. | Une note.
S
@ 1870-01-02 --:-- line lat 0º0’N p2 nohour
q Passagem da linha
tr The line is crossed | Passage de la ligne
pl The line | A linha | La ligne
@ 1870-01-03 07:30 end place -9.3 38.7 p3 leave=09:00 est
q Chegada
tr Arrival | Arrivée
pl Lisbon | Lisboa | Lisbonne
S Lisbon | Lisboa | Lisbonne
late
"""


class Reading(unittest.TestCase):
    def setUp(self):
        self.j = J.read(TEXT); self.m = {x["id"]: x for x in self.j["marks"]}

    def test_the_moments_keep_day_hour_page_and_words(self):
        g = self.m["go"]
        self.assertEqual((g["iso"], g["h"], g["run"], g["clock"], g["page"], g["src"], g["by"]), ("1870-01-01", "08:00", "boat", "ship", 1, "d9", "near"))
        self.assertEqual(g["at"], {"c": [-43.16, -22.9]}); self.assertEqual(g["tr"], {"en": "We cast off at 8.", "fr": "Nous larguâmes à 8 h."}); self.assertEqual(g["place"]["pt"], "Rio")

    def test_a_position_is_turned_to_the_meridian_of_today(self):
        n = self.m["n2"]
        self.assertAlmostEqual(n["at"]["c"][0], -(41 + 59 / 60 - V.PARIS), places=4); self.assertAlmostEqual(n["at"]["c"][1], -(21 + 20 / 60 + 15 / 3600), places=4)
        self.assertEqual((n["by"], n["meridian"], n["ran"], n["togo"]), ("position", "Paris", 233, 2510))
        self.assertEqual(n["port"], "dakar"); self.assertEqual(set(J.PORTS["dakar"][1]), {"en", "pt", "fr"})
        self.assertEqual(n["place"]["en"], "At sea, 21°20' S 39°39' W"); self.assertEqual(n["place"]["pt"], "No mar, 21°20' S 39°39' O"); self.assertEqual(n["place"]["fr"], "En mer, 21°20' S 39°39' O")

    def test_an_hour_not_written_and_one_reckoned_are_told_apart(self):
        self.assertIsNone(self.m["line"]["h"]); self.assertTrue(self.m["line"]["nohour"]); self.assertEqual(self.m["line"]["by"], "nohour"); self.assertEqual(self.m["line"]["at"], {"latitude": 0.0})
        self.assertEqual((self.m["end"]["by"], self.m["end"]["h"], self.m["end"]["leave"]), ("reckoned", "07:30", "09:00")); self.assertNotIn("nohour", self.m["end"])

    def test_the_way_goes_through_the_places_known_and_the_points_between(self):
        self.assertEqual(self.j["ways"]["boat"], [["go", [-43.16, -22.9]], [None, [-43.0, -23.1]], ["n2", self.m["n2"]["at"]["c"]], ["end", [-9.3, 38.7]]])

    def test_a_stop_belongs_to_the_moment_above_it(self):
        a, b, c = self.j["stops"]
        self.assertEqual((a["mark"], a["iso"], a["title"]["en"], a["what"]["fr"], a["group"]), ("go", "1870-01-01", "He sails", "Il pleut.", "g")); self.assertEqual(a["q"][0][:3], ["Largamos às 8h.", "d9", 1])
        self.assertEqual(a["why"]["with"]["q"], [["Ana veio.", "d9", 1, {"en": "Ana came.", "fr": "Ana vint."}]])
        self.assertEqual(b["title"], None); self.assertEqual(b["mark"], "n2"); self.assertFalse(b.get("late")); self.assertTrue(c["late"])

    def test_the_people_are_read_with_what_is_said_of_them(self):
        p = self.j["people"][0]
        self.assertEqual((p["id"], p["also"], p["role"]["pt"]), ("ana", ["Ana Maria", "Aninha"], "uma amiga"))
        self.assertEqual(p["seen"], [["go", "with", {"en": "comes on board", "pt": "vem a bordo", "fr": "vient à bord"}, "Ana veio.", "d9", 1, {"en": "Ana came.", "fr": "Ana vint."}]])

    def test_what_cannot_be_read_is_an_error_that_names_the_line(self):
        for bad in ("@ 1870-01-01 08:00 x near -43 p1", "zz what", "tr only one", "@ 1870-01-01 8h x pace p1", "@ 1870-01-01 08:00 x pace"):
            with self.subTest(bad), self.assertRaisesRegex(ValueError, "line"):
                J.read(TEXT + "\n" + bad)

    def test_a_moment_without_words_or_translation_is_refused(self):
        with self.assertRaisesRegex(ValueError, "no words"):
            J.read(TEXT + "\n@ 1870-01-04 08:00 z pace p3\npl a | b | c")


class Gaps(unittest.TestCase):
    def test_the_time_between_two_records_in_three_languages(self):
        self.assertEqual(J.between("1887-07-15", "1889-11-19")["en"], "28 months")
        self.assertEqual(J.between("1861-06-27", "1871-05-25"), {"en": "nearly 10 years", "pt": "quase 10 anos", "fr": "près de 10 ans"})
        self.assertEqual(J.between("1870-01-01", "1870-01-13")["fr"], "12 jours"); self.assertEqual(J.between("1870-01-01", "1870-01-02")["pt"], "1 dia")
        self.assertEqual(J.between("1871-06-12", "1881-06-20")["en"], "10 years")



class Ports(unittest.TestCase):
    def test_miles_to_go_need_a_port(self):
        with self.assertRaisesRegex(ValueError, "line"):
            J.read(TEXT.replace("port dakar\n", ""))
        with self.assertRaisesRegex(ValueError, "line"):
            J.read(TEXT.replace("port dakar", "port atlantis"))


if __name__ == "__main__":
    unittest.main()
