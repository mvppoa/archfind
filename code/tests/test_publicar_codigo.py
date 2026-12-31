"""The project's own code, as it goes on the web: an explicit list of files, no books, no tables, no names, no secrets, and the licence says what it does not cover."""
import sys, tempfile, unittest
from pathlib import Path
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R / "tools"))
import publicar, publicar_codigo as C
class Code(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.tmp = tempfile.TemporaryDirectory(); cls.to = Path(cls.tmp.name); C.write(cls.to); cls.files = {f.relative_to(cls.to).as_posix(): f for f in cls.to.rglob("*") if f.is_file()}
    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()
    def test_code_is_there_and_nothing_else(self):
        for n in ("LICENSE", "README.md", "code/tools/servidor.py", "code/trail/kit/leitor.py", "code/tests/test_kit.py", "code/tests/js/people.test.mjs", "code/site/public/day.js", "code/site/src/allmaps.js", "code/requirements.txt"): self.assertIn(n, self.files)
        kinds = {f.suffix for f in self.files.values()}; self.assertLessEqual(kinds, {".py", ".js", ".mjs", ".css", ".html", ".json", ".txt", ".md", ".cmd", ""})
        for n in self.files:
            self.assertFalse(n.startswith("code/documents/") and not n.startswith("code/documents/_scripts/"), n); self.assertNotIn("mock", n)
            if n.endswith(".json"): self.assertIn(n, ("code/site/package.json", "code/site/package-lock.json"))
            if n.startswith("code/trail/"): self.assertTrue(n.startswith("code/trail/kit/") or n == "code/trail/france/achados_lote.py", n)
    def test_no_names_paths_or_secrets(self):
        for n, f in self.files.items(): self.assertEqual(C.wrong(f.read_text(encoding="utf-8")), [], n)
    def test_the_check_sees_what_it_must(self):
        for bad in ("asked by Marcel" + "o", "someone@" + "gmail.com", "C:" + "\\Users\\x", "E:" + "/projects/x", "ghp_" + "a" * 36, "AKIA" + "B" * 16, 'api_key = "' + "k" * 20 + '"'): self.assertTrue(C.wrong(bad), bad)
        self.assertEqual(C.wrong("tokens = words(text)"), [])
    def test_code_still_compiles(self):
        for n, f in self.files.items():
            if n.endswith(".py"): compile(f.read_text(encoding="utf-8"), n, "exec")
    def test_licence_and_readme_name_the_limits(self):
        l = self.files["LICENSE"].read_text(encoding="utf-8"); r = self.files["README.md"].read_text(encoding="utf-8")
        self.assertIn("MIT License", l); self.assertIn("covers the code only", l); self.assertIn("covers the code only", r)
        for w in ("source texts", "quotations", "place data", "map tiles"): self.assertIn(w, r)
    def test_publishing_the_pages_keeps_the_code(self):
        self.assertTrue({"LICENSE", "README.md", "code"} <= publicar.KEEP)
