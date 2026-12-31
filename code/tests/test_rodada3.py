"""The third round of searches: how a row of buscas3.txt becomes sources and a true sentence about what was looked for."""
import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "trail/wiki"))
import rodada3 as R

class Rows(unittest.TestCase):
    def test_sources_texts_and_searched_without_result(self):
        pages, texts, asked = R.read(["# note", "5 | C | https://a.org/x | A page", "5 | T | New words.", "7 | S", "8 | A | https://b.org | B | opened"])
        self.assertEqual(pages, {5: [("C", "https://a.org/x", "A page", False)], 8: [("A", "https://b.org", "B", True)]})
        self.assertEqual(texts, {5: "New words."}); self.assertEqual(asked, {5, 7, 8})
    def test_a_row_that_cannot_be_read_stops_the_run(self):
        for bad in ("5 | X | https://a.org | A", "5 | C | https://a.org", "5 | C | a.org | A"):
            with self.assertRaises(ValueError): R.read([bad])

class Sentence(unittest.TestCase):
    def test_it_no_longer_says_that_nobody_looked(self):
        self.assertEqual(R.asked_now("The walls stand. No search was made about digs here."), "The walls stand. The search found no report of a dig.")
        self.assertEqual(R.asked_now("A field. The search did not ask for digs here."), "A field. The search found no report of a dig.")
        self.assertEqual(R.asked_now("A field. The search did not ask for finds of the camp."), "A field. The search found no report of finds.")
        self.assertEqual(R.asked_now("Gone. The search did not ask what is left of it."), "Gone. The search found nothing more about it.")
    def test_a_statement_that_told_of_its_search_stays(self):
        self.assertEqual(R.asked_now("The search found repairs and plans."), "The search found repairs and plans.")

if __name__ == "__main__": unittest.main()
