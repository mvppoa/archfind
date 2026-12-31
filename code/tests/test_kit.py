"""The shared reader and builder of a life told by hand: trail/kit."""
import os, sys, tempfile, unittest, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT / "trail" / "kit"), str(ROOT / "tools")]
import leitor, dias

VIDA = """group a || First years
@one york 1470-04-03 court A
T York: a gift
W The city gave wine.
L It does not say how long he stayed.
q book || gave the kyng a tonne of wyne || || p. 3
P wife came too
@two york 1470-05 army B x 5
T York again
W He came back.
Q base:old
@three leeds 1471..1472 none C
T Leeds
W Said later.
Q base:old 2
"""


def folder(d, name, files):
    p = pathlib.Path(d, "trail", name); (p / "work" / "text").mkdir(parents=True)
    for f, t in files.items():
        (p / f).write_text(t, encoding="utf-8")
    return p


def small(d, vida=VIDA, seal=""):
    texts = pathlib.Path(d, "documents", "x", "texts"); texts.mkdir(parents=True, exist_ok=True)
    (texts / "book_1900.txt").write_text("And they gave the kyng a ton-\nne of wyne, and he was glad of it.", encoding="utf-8")
    (texts / "old_1850.txt").write_text("the olde wordes stand here; and other wordes here", encoding="utf-8")
    folder(d, "base", {"pessoa.py": "CFG = dict(texts=['x'])", "places.txt": "york | York | the Minster | -1.08 53.96 | GB | known |\n", "people.txt": "old | Old Man | | his friend | lord\n", "roads.txt": "",
                       "sources.txt": "old | old_ | Old | The Old Book | someone, 1850 | a chronicle\n", "vida.txt": "group g || G\n@old york 1470 court A\nT x\nW y\nq old || the olde wordes || || p. 1\nq old || and other wordes || || p. 2\nP old sat there\n"})
    folder(d, "me", {"pessoa.py": "CFG = dict(base='base', texts=['x'])", "places.txt": "leeds | Leeds | the church | -1.54 53.79 | GB | known | A note.\n", "people.txt": "wife | Anne | Queen Anne; Anne N | his wife | queen\n",
                     "sources.txt": "book | book_ | Book | The Book | someone, 1900 | a chronicle\n", "vida.txt": vida, "seal.txt": seal})
    return leitor.Life("me", root=d, gazetteer=str(ROOT / "gazetteer"))


def small2(seal):
    d = tempfile.mkdtemp(); return small(d, seal=seal)


class Reader(unittest.TestCase):
    def test_reads_stops_with_their_dates_and_words(self):
        with tempfile.TemporaryDirectory() as d:
            k = small(d); one, two, three = k.vida
            self.assertEqual((one["id"], one["place"], one["grade"], one["title"]), ("one", "york", "A", "York: a gift"))
            self.assertEqual((one["lo"], two["hi"] - two["lo"] + 1), (dias.day_no(1470, 4, 3), 31)); self.assertEqual(two["battle"], 5); self.assertEqual(one["people"], [("wife", "came too")])

    def test_takes_places_and_sources_from_the_trail_it_is_based_on(self):
        with tempfile.TemporaryDirectory() as d:
            k = small(d); self.assertEqual(k.places["york"]["label"], "York"); self.assertEqual(k.sources["old"]["short"], "Old"); self.assertNotIn("old", k.people)

    def test_takes_checked_words_from_another_trail(self):
        with tempfile.TemporaryDirectory() as d:
            k = small(d); self.assertEqual([q[0] for q in k.vida[1]["q"]], ["the olde wordes", "and other wordes"]); self.assertEqual([q[0] for q in k.vida[2]["q"]], ["and other wordes"])

    def test_no_problems_when_every_word_stands(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(small(d).problems(), [])

    def test_names_words_that_are_not_in_the_text_and_unknown_places(self):
        with tempfile.TemporaryDirectory() as d:
            bad = small(d, VIDA.replace("a tonne of wyne", "a tonne of ale").replace("@one york", "@one atlantis")).problems()
            self.assertTrue(any("tonne of ale" in b for b in bad)); self.assertTrue(any("atlantis" in b for b in bad))

    def test_names_a_person_nobody_meets(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertTrue(any("wife" in b for b in small(d, VIDA.replace("P wife came too\n", "")).problems()))


class Seals(unittest.TestCase):
    SEAL = "york | 1470-03-01 | book | gave the kyng | no. 1\nyork | 1470-03-09 | book | glad of it | no. 2\nyork | 1470-05-20 | book | glad of it | no. 3\nleeds | 1470-05-22 | book | glad of it | no. 4\nyork | 1470-05-24 | book | glad of it | no. 5\n"

    def test_joins_records_at_one_place_that_stand_close(self):
        with tempfile.TemporaryDirectory() as d:
            runs = small(d, seal=self.SEAL).runs([], gap=14)
            self.assertEqual([(r["place"], r["hi"] - r["lo"], len(r["quotes"])) for r in runs], [("york", 8, 2), ("york", 0, 1), ("leeds", 0, 1), ("york", 0, 1)])

    def test_a_told_day_elsewhere_breaks_a_run(self):
        with tempfile.TemporaryDirectory() as d:
            away = [dict(place="leeds", lo=dias.day_no(1470, 3, 5), hi=dias.day_no(1470, 3, 5))]
            self.assertEqual([r["hi"] - r["lo"] for r in small(d, seal=self.SEAL).runs(away, gap=14)][:2], [0, 0])

    def test_the_seat_of_the_office_gives_way_to_a_place_elsewhere(self):
        with tempfile.TemporaryDirectory() as d:
            seal = "york | 1470-03-01 | book | glad of it | 1\nleeds | 1470-03-02 | book | glad of it | 2\nyork | 1470-03-04 | book | glad of it | 3\nleeds | 1470-03-06 | book | glad of it | 4\nyork | 1470-04-01 | book | glad of it | 5\n"
            runs = small(d, seal=seal).runs([], gap=14, seat={"york"}, seat_gap=40)
            self.assertEqual([(r["place"], len(r["quotes"])) for r in runs], [("york", 1), ("leeds", 2), ("york", 1)])

    def test_a_letter_of_the_seat_gives_way_when_he_could_not_have_ridden_there(self):
        """York and Leeds are 22 miles apart, so a day is enough; London is 170 miles off, and a day is not."""
        with tempfile.TemporaryDirectory() as d:
            seal = "york | 1470-03-01 | book | glad of it | 1\nyork | 1470-03-19 | book | glad of it | 2\nyork | 1470-03-26 | book | glad of it | 3\n"; k = small(d, seal=seal); k.places["london"] = dict(k.places["leeds"], id="london", c=[-0.12, 51.5])
            told = lambda place: [dict(id="t", place=place, lo=dias.day_no(1470, 3, 20), hi=dias.day_no(1470, 3, 20))]
            self.assertEqual([len(r["quotes"]) for r in k.runs(told("london"), seat={"york"}, seat_gap=40)], [1, 1]); self.assertEqual(len(k.gave_way), 1)
            self.assertEqual([len(r["quotes"]) for r in k.runs(told("leeds"), seat={"york"}, seat_gap=40)], [2, 1])

    def test_the_seat_is_joined_over_a_longer_time(self):
        with tempfile.TemporaryDirectory() as d:
            seal = "york | 1470-03-01 | book | glad of it | 1\nyork | 1470-04-01 | book | glad of it | 5\n"
            self.assertEqual(len(small(d, seal=seal).runs([], gap=14, seat={"york"}, seat_gap=40)), 1); self.assertEqual(len(small2(seal).runs([], gap=14)), 2)

    def test_letters_of_one_day_at_one_place_are_one_stay(self):
        with tempfile.TemporaryDirectory() as d:
            seal = "york | 1470-10-12 | book | glad of it | 1\nyork | 1470-10-12 | book | glad of it | 2\nyork | 1470-10-12 | book | gave the kyng | 3\n"
            month = [dict(id="m", place="leeds", lo=dias.day_no(1470, 10, 1), hi=dias.day_no(1470, 10, 31))]
            self.assertEqual([(r["place"], len(r["quotes"])) for r in small(d, seal=seal).runs(month)], [("york", 3)])

    def test_a_story_known_only_to_the_month_breaks_a_run_once(self):
        with tempfile.TemporaryDirectory() as d:
            seal = "".join(f"york | 1470-10-{n:02d} | book | glad of it | {n}\n" for n in (2, 12, 15, 20, 24, 29))
            month = [dict(id="m", place="leeds", lo=dias.day_no(1470, 10, 1), hi=dias.day_no(1470, 10, 31))]
            self.assertEqual([len(r["quotes"]) for r in small(d, seal=seal).runs(month)], [1, 5])

    def test_words_of_a_seal_that_do_not_stand_are_named(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertTrue(any("nowhere to be read" in b for b in small(d, seal="york | 1470-03-01 | book | nowhere to be read | no. 1\n").problems()))


if __name__ == "__main__":
    unittest.main()
