"""The whole life of Matthew Hopkins, made with trail/kit, and the places where finds may lie.
Run: .venv/Scripts/python.exe -X utf8 -B -m unittest tests.test_hopkins        (YORK_OUT=trail/{id}/out tests a build that is not on the site yet)"""
import json, pathlib, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT), str(ROOT / "trail" / "kit"), str(ROOT / "tools")]
import leitor
from tests import test_york as york
york.LIFE["hopkins"] = leitor.Life("hopkins")


class Hopkins(york.Life, unittest.TestCase):
    id, born, died, grave, passages, names = "hopkins", ("1620-01-01", "Great Wenham"), "1647-08-11", "Mistley", 0, {"stearne"}
    fast, apart, tested, least = [], {"millcommon"}, 5, 9          # the trials were at Huntingdon; the record puts him in the county, at Kimbolton

    def test_the_court_papers_name_him_as_a_witness_at_chelmsford(self):
        q = [q for q in self.by["chelmsford"]["quotes"] if q[1] == "ewen"]; self.assertTrue(q); self.assertLessEqual(max(len(x[0].split()) for x in q), 15)

    def test_what_later_writers_tell_is_not_taken_as_a_record(self):
        self.assertIn(self.by["birth"]["grade"], "CD"); self.assertTrue(any("swam" in s["limits"] or "swum" in s["limits"] or "ducked" in s["limits"] for s in self.S), "the tale that he was swum as a witch is answered")


if __name__ == "__main__":
    unittest.main()
