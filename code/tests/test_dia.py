"""A date written as a day is 'the day the source gives' only when a source gives it, and a dated letter keeps its day."""
import json, os, re, sys, unittest
sys.path.insert(0, "trail/kit")
import dia
A = "A source gives the day, or days so close that no more than a week is open."
B = "A source gives the month, the season or an event whose time is known, not the day."
C = "The sources give the year, or only what came before and after."
LETTERS = B + " Dated letters stand here too, even when the day is written on them, because the clerks may have worked apart from the ruler."
SCAN = "Letters dated there, or a text that leaves the day or the place open."
D = "15 May 1602"


class Dia(unittest.TestCase):
    def test_a_day_on_record_stays_a_day(self):
        for grade, limits, i in ((A, "", "x"), (A, "The place is estimated.", "x"), (B, "The letter gives the place and the day.", "d1296-01-09"), (LETTERS, "The paper shows where the chancery worked that day.", "d1320-07-18"), (SCAN, "", "tower"), (C, "", "d1303-01-02")):
            self.assertEqual(dia.how(D, grade, limits, i), ("text", True, D), (grade[:20], limits, i))

    def test_an_estimated_day_says_so(self):
        for grade, limits in ((C, "The month is estimated."), (B, "The day is estimated within the month Magh."), (A, "The date is estimated."), (B, "Only the year is known."), (C, "The day is a guess."), (B, "The day is rough.")):
            self.assertEqual(dia.how(D, grade, limits, "x"), ("guess", False, "about " + D), limits)

    def test_a_day_from_later_books_says_so(self):
        for grade, limits in ((B, "The day is the usual one in later books."), (A, "The day comes from other histories."), (C, "The day is the one usually given. Firishta has no date."), (B, "The day is known from other writers."), (C, "The day is the one commonly given.")):
            self.assertEqual(dia.how(D, grade, limits, "x"), ("later", False, D), limits)

    def test_a_record_graded_without_a_day_does_not_claim_one(self):
        for grade, limits in ((C, ""), (B, "It does not say how long he stayed, or by what way he came."), (B, "The day is reckoned.")):
            self.assertEqual(dia.how(D, grade, limits, "hostage"), ("open", False, D), limits)

    def test_a_known_month_is_not_a_known_day(self):
        for x in ("The month is in the book.", "Only the month is known.", "The month is in the book. The town is assumed."): self.assertEqual(dia.how(D, A, x)[0], "guess", x)
        for x in ("The month is in the book. The day is the usual one in later books.", "The month is the usual one in later books."): self.assertEqual(dia.how(D, A, x)[0], "later", x)
        self.assertEqual(dia.how(D, A, "The day is reckoned from the Muslim date.")[0], "text")

    def trails(self):
        for x in sorted(os.listdir("site/public")):
            if re.fullmatch(r"trail-(?!.*-finds).+\.json", x): yield x[6:-5], json.load(open("site/public/" + x, encoding="utf-8"))

    def test_the_site_follows_the_rule_both_ways(self):
        bad, letters = [], 0
        for i, d in self.trails():
            g = d.get("grades") or {}
            for s in d.get("stops", []):
                if not s.get("lo") or s["lo"] != s.get("hi") or s.get("how_text") not in dia.HOW.values(): continue
                k = dia.how(D, g[s["grade"]][1], s.get("limits") or "", s["id"])[0]; bad += [(i, s["id"], k)] if dia.HOW[k] != s["how_text"] else []; letters += k == "text" and bool(dia.DATED.match(s["id"]))
        self.assertEqual((len(bad), bad[:10]), (0, [])); self.assertGreater(letters, 13000)
