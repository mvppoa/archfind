"""No reference on the site is an encyclopedia anybody can edit: what stood on one now names what was read for it, or says that nothing was. See tools/referencias.py.
Run: .venv/Scripts/python.exe -X utf8 -B -m unittest tests.test_referencias"""
import copy, json, pathlib, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]; S = ROOT / "site" / "public"; sys.path.insert(0, str(ROOT / "tools"))
import referencias as r

W = "https://en.wikipedia.org/wiki/A"
def F(now, pages, **more):
    return dict(limits=dict(en="Known from searches, and only their summaries were read; the pages named were not opened. More."),
                places=[dict(id="a", now=dict(en=now, **more), pages=[dict(url=u, title={"en": t, **dict.fromkeys(more, t)}, opened=False) for u, t in pages])])
REFS = {"Dug in 1950.": dict(pages=[dict(url="http://x.org/1", title="X", opened=True, how="says")]),
        "It stands.": dict(pages=[dict(url="https://x.org/2", title="Y", opened=True, how="place")]),
        "Dug in 2019.": dict(now=dict(en="Dug in 2018.", pt="Escavado em 2018."), pages=[dict(url="https://x.org/3", title="Z", opened=False, how="part")])}


class Apply(unittest.TestCase):
    def test_an_encyclopedia_gives_way_to_the_page_that_was_read(self):
        f = F("Dug in 1950.", [(W, "Wikipedia, A"), ("https://k.org", "Kept")]); r.apply(f, REFS); p = f["places"][0]
        self.assertEqual([(x["url"], x.get("how"), x["title"]["en"]) for x in p["pages"]], [("http://x.org/1", "says", "X"), ("https://k.org", None, "Kept")]); self.assertNotIn("unchecked", p)

    def test_a_statement_without_a_source_that_speaks_of_it_is_marked(self):
        for now in ("It stands.", "Nobody knows."):
            f = F(now, [(W, "Wikipedia, A")]); r.apply(f, REFS); self.assertTrue(f["places"][0]["unchecked"], now)

    def test_a_page_that_was_there_beside_it_still_counts(self):
        f = F("It stands.", [(W, "w"), ("https://k.org", "Kept")]); r.apply(f, REFS); self.assertNotIn("unchecked", f["places"][0])

    def test_a_wrong_statement_is_changed_in_every_language(self):
        f = F("Dug in 2019.", [(W, "w")], pt="Escavado em 2019."); r.apply(f, REFS); p = f["places"][0]
        self.assertEqual(p["now"], dict(en="Dug in 2018.", pt="Escavado em 2018.")); self.assertEqual(p["pages"][0]["title"], dict(en="Z", pt="Z"))

    def test_a_change_that_lacks_a_language_stops(self):
        with self.assertRaises(ValueError): r.apply(F("Dug in 2019.", [(W, "w")], fr="Fouillé en 2019."), REFS)

    def test_no_text_points_to_a_page_that_is_gone(self):
        f = F("Kept by the state. No search was made about digs here. The page is given to read on.", [(W, "w")]); r.apply(f, {})
        self.assertEqual(f["places"][0]["now"]["en"], "Kept by the state. No search was made about digs here.")

    def test_doing_it_twice_changes_nothing(self):
        for now in [*REFS, "Nobody knows."]:
            f = F(now, [(W, "w"), ("https://k.org", "Kept")], pt="x"); f["places"][0]["now"].pop("pt") if now not in ("Dug in 2019.",) else None
            r.apply(f, REFS); g = copy.deepcopy(f); r.apply(f, REFS); self.assertEqual(f, g)

    def test_the_note_on_method_says_what_was_opened(self):
        f = F("It stands.", []); r.apply(f, REFS); self.assertNotIn("were not opened", f["limits"]["en"]); self.assertIn("Beside each page", f["limits"]["en"])

    def test_copies_of_the_encyclopedia_are_known(self):
        for u in (W, "https://wikipedia.com/wiki/A", "https://www.wikiwand.com/en/A", "https://commons.wikimedia.org/wiki/File:A", "https://pt.m.wikipedia.org/wiki/A"): self.assertTrue(r.open_to_all(u), u)
        for u in ("https://en.wikisource.org/wiki/A_(DNB00)", "https://whc.unesco.org/en/list/1", "https://x.org/?from=wikipedia.org"): self.assertFalse(r.open_to_all(u), u)

    def test_the_scan_of_an_old_document_is_not_an_article(self):
        self.assertFalse(r.LINK.search("https://commons.wikimedia.org/wiki/File:Plan_1865.jpg")); self.assertTrue(r.LINK.search("https://commons.wikimedia.org/wiki/Uruguaiana")); self.assertTrue(r.LINK.search("see https://en.wikipedia.org/wiki/File:A.jpg"))

    def test_titles_lose_the_marks_of_the_encyclopedia(self):
        self.assertEqual(r.tidy("[https://w.org/a?b=1 ''The Castle''] {{webarchive|url=https:/", "https://w.org/a"), "The Castle")
        self.assertEqual(r.tidy("[https://whc.unesco.org/en/list/232 Humayun's Tomb, Delhi] [[World Heritage Committee]], UNESCO.", ""), "Humayun's Tomb, Delhi World Heritage Committee, UNESCO")
        self.assertEqual(r.tidy("Kensal Green &#124; British History Online", ""), "Kensal Green | British History Online"); self.assertEqual(r.tidy("[http://www.x.org/a]", "http://www.x.org/a"), "x.org")


class OnTheSite(unittest.TestCase):
    def test_no_file_of_the_site_refers_to_one(self):
        self.assertEqual([f.name for f in [*S.glob("*.json"), *S.glob("export/*.csv"), *S.glob("export/*.geojson")] if r.LINK.search(f.read_text(encoding="utf-8"))], [])

    def test_every_statement_has_a_page_or_the_mark(self):
        for f in S.glob("trail-*-finds.json"):
            for p in json.loads(f.read_text(encoding="utf-8"))["places"]:
                for x in p["pages"]: self.assertIn(x.get("how"), (None, *r.HOW), (f.name, p["id"])); self.assertTrue(x["title"]["en"].strip() and not set("[]{}") & set(x["title"]["en"]), (f.name, p["id"], x["title"]["en"]))
                self.assertNotIn("page is given to read on", p["now"]["en"]); self.assertNotIn("Wikipedia", p["now"]["en"])


if __name__ == "__main__":
    unittest.main()
