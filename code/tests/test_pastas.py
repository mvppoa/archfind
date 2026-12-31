"""Every folder of books that the site looks in has its table of quotations and its lines in sources.csv.
Run: .venv/Scripts/python.exe -X utf8 -B -m unittest tests.test_pastas"""
import csv, io, json, pathlib, re, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]; D = ROOT / "documents"


class Folders(unittest.TestCase):
    def setUp(self):
        self.look = {}
        for l in (ROOT / "trail" / "gente.txt").read_text(encoding="utf-8").splitlines():
            if l.startswith("look |"): c = [x.strip() for x in l.split("|")]; self.look.setdefault(c[2].split(";")[0].strip(), []).append(c[1])
        self.ours = [f for f in self.look if re.match(r"(france|spain|portugal|aragon|kings|india)_", f)]

    def test_every_saved_book_has_its_line(self):
        have = {r[0] for r in csv.reader(io.StringIO((D / "sources.csv").read_text(encoding="utf-8-sig")))}
        for f in self.ours:
            with self.subTest(f): self.assertEqual([p.name for p in (D / f / "texts").glob("*.txt") if f"{f}/texts/{p.name}" not in have], [])

    def test_the_table_of_a_folder_tells_of_its_own_people(self):
        for f in (f for f in self.ours if not f.startswith("kings_")):          # the kings of England changed houses between two folders: some of them have their rows in the other one
            with self.subTest(f):
                t = D / f / f"{f}_acts.csv"; self.assertTrue(t.exists()); told = {r["person"] for r in csv.DictReader(io.StringIO(t.read_text(encoding="utf-8-sig")))}
                self.assertEqual(told, {json.loads((ROOT / "site" / "public" / f"trail-{i}.json").read_text(encoding="utf-8"))["person"] for i in self.look[f]})


if __name__ == "__main__": unittest.main()
