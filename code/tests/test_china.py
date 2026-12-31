"""The Chinese documents: how a download is judged whole, and how a work of the Kanseki Repository becomes one text.
Run: .venv/Scripts/python.exe -X utf8 -B -m unittest tests.test_china"""
import importlib.util, io, pathlib, tempfile, unittest, zipfile
W = pathlib.Path(__file__).resolve().parents[1] / "trail" / "china" / "work"


def load(name):
    s = importlib.util.spec_from_file_location("china_" + name, W / f"{name}.py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


HEAD = "# -*- mode: mandoku-view -*-\n#+TITLE: 尚書\n#+PROPERTY: JUAN 1\n"


class Whole(unittest.TestCase):
    def setUp(self): self.m = load("baixa"); self.d = pathlib.Path(self.enterContext(tempfile.TemporaryDirectory()))
    def put(self, n, b): p = self.d / n; p.write_bytes(b); return self.m.whole(p)
    def test_a_good_zip(self):
        b = io.BytesIO(); z = zipfile.ZipFile(b, "w"); z.writestr("a.txt", "漢" * 400); z.close(); self.assertEqual(self.put("a.zip", b.getvalue()), "")
        self.assertIn("not a whole zip", self.put("b.zip", b.getvalue()[:-60]))
    def test_an_error_page_is_no_text(self): self.assertIn("web page", self.put("a.txt", b"<!DOCTYPE html>" + b"x" * 500))
    def test_a_missing_file(self): self.assertTrue(self.m.whole(self.d / "none.txt"))


class Join(unittest.TestCase):
    def setUp(self): self.m = load("junta")
    def test_marks_of_the_repository_are_taken_out_and_the_words_stay(self):
        t = self.m.clean([HEAD + "<pb:KR1b0001_tls_001-1a>¶\n** 1 《堯典》\n\n昔在帝堯，¶\n聰明文思，¶\n# src: SHU 1.1; tr. Karlgren p. 1ff\n"])
        self.assertEqual(t, "[p. 001-1a]\n1 《堯典》\n\n昔在帝堯，\n聰明文思，\n")
    def test_a_page_is_marked_only_when_enough_has_been_read(self):
        page = lambda n: f"<pb:KR2a0001_WYG_002-{n}>¶\n" + "漢王\n" * 100
        t = self.m.clean([HEAD + "".join(page(n) for n in ("1a", "1b", "2a", "2b", "3a", "3b", "4a"))])
        self.assertEqual([l for l in t.splitlines() if l.startswith("[")], ["[p. 002-1a]", "[p. 002-3b]"]); self.assertEqual(t.count("漢王"), 700)
    def test_a_mark_inside_a_line_does_not_cut_the_words(self):
        self.assertEqual(self.m.clean([HEAD + "<pb:K_W_001-1a>¶\n漢<pb:K_W_001-1b>王¶\n"]), "[p. 001-1a]\n漢王\n")
    def test_every_part_begins_with_its_own_page(self):
        t = self.m.clean([HEAD + "<pb:K_W_001-1a>¶\n漢¶\n", HEAD + "<pb:K_W_002-1a>¶\n王¶\n"]); self.assertIn("[p. 002-1a]\n王", t)
    def test_a_chapter_of_the_qing_draft(self):
        y = "canonical_identifier: x/juan/3\nseq: 3\nfront:\n  text: ''\nbody:\n  text: 清史稿卷三本紀三\n  hash: sha256:00\nback:\n  text: ''\n"; self.assertEqual(self.m.chapter(y), "[p. ch. 3]\n清史稿卷三本紀三\n")
    def test_the_extra_part_of_a_work_is_read_last(self):
        b = io.BytesIO(); z = zipfile.ZipFile(b, "w"); [z.writestr(f"K-master/K_{n}.txt", n) for n in ("ext", "001", "000")]; z.writestr("K-master/Readme.org", "no"); self.assertEqual(self.m.parts(z, "K"), ["000", "001", "ext"])
    def test_every_work_has_a_name_in_english(self): self.assertEqual(len(self.m.english()), 566)


if __name__ == "__main__": unittest.main()
