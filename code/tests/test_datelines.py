"""Heads of letters as the scanning machine misread them: a day is kept only where the letters still tell which day it was."""
import sys, unittest
sys.path.insert(0, "trail/england-hanover/work")
import datelines


class Days(unittest.TestCase):
    def test_clean_days(self):
        for w, d in {"12th": 12, "1st": 1, "2nd": 2, "23rd": 23, "31st": 31, "7": 7, "2d": 2, "3d": 3}.items(): self.assertEqual(datelines.days_of(w), [d], w)

    def test_letters_that_stand_for_one_digit(self):
        for w, d in {"llth": 11, "lOth": 10, "loth": 10, "2oth": 20, "I3th": 13, "3lst": 31, "3l8t": 31, "2l8t": 21, "2Ist": 21, "19M": 19, "14M": 14, "lOtli": 10, "let": 1, "lst": 1, "Ist": 1, "lut": 1, "Srd": 3, "Srf": 3, "olst": 31, "ICtb": 16, "IGt": 16, "lllh": 11, "l": 1, "lith": 11, "Ilth": 11}.items(): self.assertEqual(datelines.days_of(w), [d], w)

    def test_an_s_may_be_a_five_or_an_eight(self):
        for w, d in {"Sth": [5, 8], "ISth": [15, 18], "2Sth": [25, 28], "S": [5, 8]}.items(): self.assertEqual(datelines.days_of(w), d, w)

    def test_a_year_or_a_broken_word_is_no_day(self):
        for w in ("1789", "1876", "1th", "2th", "Idth", "45th", "0", "2ith"): self.assertEqual(datelines.days_of(w), [], w)

    def test_the_letters_round_it_decide_between_five_and_eight(self):
        self.assertEqual(datelines.between([5, 8], "1839-05", "1839-05-04", "1839-05-07"), 5); self.assertEqual(datelines.between([5, 8], "1839-05", "1839-05-06", "1839-05-20"), 8); self.assertIsNone(datelines.between([5, 8], "1839-05", "1839-05-01", "1839-05-20")); self.assertIsNone(datelines.between([5, 8], "1839-05", None, None))

    def test_a_day_torn_in_two_by_a_space_is_not_kept(self):
        import re
        X = re.compile(rf"{datelines.MONTH}\s+{datelines.DAY}"); self.assertIsNone(X.search("March 1 7th, 1772")); self.assertEqual(X.search("March 1, 1772")[2], "1"); self.assertEqual(X.search("Mar. 14 th")[2], "14 th")


if __name__ == "__main__": unittest.main()
