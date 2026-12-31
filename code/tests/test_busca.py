"""Search inside the saved documents: old spellings, passages, who is named, what may be shown, and the small server of the site.
Run: .venv/Scripts/python.exe -X utf8 -B -m unittest tests.test_busca"""
import json, pathlib, sys, tempfile, threading, unittest, urllib.error, urllib.request
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "tools"))
import busca, servidor
from grafia import norm, tokens

ARRIVALL = "The begynnynge of the boke.\n\n" + "And so the Kynge came to Teuxbery, and the Duke of Clarens with hym, and gave battayle in the fielde there.\n\n" + "Of other maters of the reame. " * 30 + "Of the townes. " + "Of other maters of the reame. " * 60 + "\n\n[p. 12]\n\nThan the Kynge rode to London, and the citie opened the gates. " + "Of the maior and aldermen. " * 60 + "\n\n[p. 13]\n\nIndex. Battayle, 3, 14, 15. Battayles, 16, 27. Begger, 4, 5. Bell, 9, 81. Boke, 3."
MODERN = "In this passage the modern editor writes at length about the duke of Clarence and his household at Tutbury and his servants there in the year of the great plague."


def small(d):
    D = pathlib.Path(d) / "documents"; (D / "york").mkdir(parents=True); (D / "york" / "arrivall.txt").write_text(ARRIVALL, encoding="utf-8"); (D / "york" / "modern.txt").write_text(MODERN, encoding="utf-8"); (D / "han").mkdir(); (D / "han" / "shiji.txt").write_text("高祖，沛豐邑中陽里人。\n\n沛公至霸上。", encoding="utf-8")
    books = [dict(file="york/arrivall.txt", title="The Arrivall", date="1471", kind="chronicle", licence="public domain", url="https://archive.org/details/arrivall", folder="york", open=True), dict(file="york/modern.txt", title="A Modern Book", date="1999", kind="modern study", licence="in copyright", url="https://example.org/", folder="york", open=False),
             dict(file="han/shiji.txt", title="史記", date="", kind="history", licence="public domain", url="https://zh.wikisource.org/", folder="han", open=True)]
    look = {"clarence": dict(folders=["york"], names=["clarence", "clarens"]), "edward": dict(folders=["york"], names=["king", "kynge"]), "liu": dict(folders=["han"], names=["沛公"])}
    acts = [dict(person="clarence", file="york/arrivall.txt", quote="the Duke of Clarens with hym, and gave battayle", date="1471-05-04", to="1471-05-06", place="Tewkesbury", title="The battle"), dict(person="edward", file="", quote="the citie opened the gates", date="1471-04-11", to="1471-04-11", place="London", title="In London")]
    busca.build(D, books, look, acts, pathlib.Path(d) / "s.sqlite", workers=1); return busca.Search(pathlib.Path(d) / "s.sqlite")


class Many(unittest.TestCase):
    def test_a_quotation_cut_off_inside_its_last_word_is_found(self):
        """The dates of the Latin rolls are quoted as "vij die Nov", and the book says Novembris."""
        with tempfile.TemporaryDirectory() as d:
            (pathlib.Path(d) / "b.txt").write_text("Teste me ipso apud Oxoniam, vij die Novembris.", encoding="utf-8"); book = dict(file="b.txt", title="Rolls", date="", kind="", licence="public domain", url="", folder="f", open=True)
            busca.build(pathlib.Path(d), [book], {"a": dict(folders=["f"], names=["me"])}, [dict(person="a", file="b.txt", quote=q, date="1220-11-07", to="1220-11-07", place="Oxford", title="") for q in ("apud Oxoniam, vij die Nov", "Oxoniam, viij die Nov")], pathlib.Path(d) / "s.sqlite", workers=1)
            S = busca.Search(pathlib.Path(d) / "s.sqlite"); self.assertEqual([x is not None for x, in S.db.execute("select passage from trail order by quote desc")], [True, False]); S.close()

    def test_the_readers_do_not_run_far_ahead_of_the_writer(self):
        """Six hundred long Chinese books filled the memory: they were read faster than they were written down."""
        import multiprocessing.pool, time
        begun = []; pool = multiprocessing.pool.ThreadPool(3); out = []
        for x in busca.ahead(pool, lambda j: begun.append(j) or j * 2, range(40), 5):
            time.sleep(0.002); out.append(x); self.assertLessEqual(len(begun) - len(out), 5)
        self.assertEqual(out, [j * 2 for j in range(40)]); pool.close()

    def test_more_people_than_a_number_has_bits(self):
        """The people of the site are more than two hundred and fifty."""
        with tempfile.TemporaryDirectory() as d:
            (pathlib.Path(d) / "b.txt").write_text("Here is victoria at Osborne.\n\n" + "Of other matters. " * 80 + "\n\nHere is nobody.", encoding="utf-8"); book = dict(file="b.txt", title="Book", date="", kind="", licence="public domain", url="", folder="f", open=True)
            look = {f"p{i}": dict(folders=["f"], names=[f"nobody{i}"]) for i in range(300)} | {"victoria": dict(folders=["f"], names=["victoria"])}
            busca.build(pathlib.Path(d), [book], look, [], pathlib.Path(d) / "s.sqlite", workers=1); S = busca.Search(pathlib.Path(d) / "s.sqlite")
            self.assertEqual(S.search("here", ["victoria"], named=True)["total"], 1); self.assertEqual(S.search("here", ["p299"], named=True)["total"], 0); self.assertEqual(S.books()[0]["named"]["victoria"], 1); S.close()


class Spelling(unittest.TestCase):
    def test_one_word_in_many_old_spellings(self):
        for a, b in (("Clarence", "clarenc"), ("Kynge", "king"), ("Berwyk", "Berwick"), ("toune", "town"), ("Yorke", "York"), ("Iohn", "John"), ("vppon", "upon"), ("Petrópolis", "petropolis"), ("Ælfred", "Elfred"), ("Marche", "march"), ("Wyndesore", "windesore"), ("ſaid", "said"), ("cittie", "city")):
            self.assertEqual(norm(a), norm(b), (a, b))
        self.assertNotEqual(norm("Clarence"), norm("Florence")); self.assertNotEqual(norm("iii"), norm("i")); self.assertEqual(norm("iiij"), norm("iiii"))

    def test_words_are_cut_out_with_their_places(self):
        self.assertEqual([(w, t[a:b]) for t in ("Kynge, of Teux-bery", ) for w, a, b in tokens(t)], [("cing", "Kynge"), ("of", "of"), ("teux", "Teux"), ("beri", "bery")]); self.assertEqual([w for w, *_ in tokens("沛公至")], ["沛", "公", "至"])


class Small(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.d = tempfile.TemporaryDirectory(); cls.S = small(cls.d.name)
    @classmethod
    def tearDownClass(cls): cls.S.close(); cls.d.cleanup()
    texts = lambda self, r: ["".join(t for t, _ in h["snippet"]) for h in r["hits"]]

    def test_a_modern_spelling_finds_the_old_one_and_marks_it(self):
        r = self.S.search("clarence", ["clarence"]); self.assertEqual(r["total"], 2); h = next(h for h in r["hits"] if h["doc"]["title"] == "The Arrivall"); self.assertIn("Clarens", [t for t, hit in h["snippet"] if hit]); self.assertIn("clarens", r["also"]["clarence"])
        self.assertEqual(self.S.search("clarence", ["clarence"], loose=False)["total"], 1)

    def test_every_word_must_be_there_and_a_phrase_in_its_order(self):
        self.assertEqual(self.S.search("king london", [])["total"], 1); self.assertEqual(self.S.search("king tutbury", [])["total"], 0); self.assertEqual(self.S.search('"duke of clarence"', [])["total"], 1); self.assertEqual(self.S.search('"clarence of duke"', [])["total"], 0)

    def test_an_index_page_comes_after_the_story(self):
        self.assertEqual([h["page"] for h in self.S.search("battayle", [])["hits"]], ["", "13"])

    def test_a_page_mark_gives_the_page(self):
        self.assertEqual(self.S.search("citie gates", [])["hits"][0]["page"], "12"); self.assertEqual(self.S.search("begynnynge", [])["hits"][0]["page"], "")

    def test_a_book_still_in_copyright_shows_a_few_words_only(self):
        h = next(h for h in self.S.search("household", [])["hits"]); self.assertFalse(h["doc"]["open"]); self.assertLessEqual(len("".join(t for t, _ in h["snippet"]).split()), 14); self.assertIsNone(self.S.passage(h["id"])["text"])
        o = self.S.search("begynnynge", [])["hits"][0]; self.assertIn("begynnynge", self.S.passage(o["id"])["text"]); self.assertEqual(self.S.passage(o["id"])["next"], o["id"] + 1)

    def test_words_far_apart_in_a_passage_are_both_shown(self):
        s = "".join(t for t, _ in next(h for h in self.S.search("begynnynge townes", [])["hits"])["snippet"]); self.assertIn("begynnynge", s); self.assertIn("townes", s); self.assertIn(" … ", s)

    def test_only_passages_that_name_the_person(self):
        self.assertEqual(self.S.search("the", ["edward"], named=True)["total"], 2); self.assertGreater(self.S.search("the", ["edward"])["total"], 2)

    def test_words_used_on_a_trail_lead_to_their_day(self):
        h = next(h for h in self.S.search("clarens", [])["hits"] if h["doc"]["open"]); self.assertEqual([(t["person"], t["date"], t["to"], t["place"]) for t in h["trail"]], [("clarence", "1471-05-04", "1471-05-06", "Tewkesbury")])
        self.assertEqual([t["place"] for t in self.S.search("citie gates", [])["hits"][0]["trail"]], ["London"])          # the file was not told: the words are looked for in the books of that person

    def test_chinese_is_found_by_its_signs(self):
        r = self.S.search("沛公", ["liu"]); self.assertEqual((r["total"], [t for t, hit in r["hits"][0]["snippet"] if hit]), (1, ["沛公"]))

    def test_the_list_of_books_says_whose_they_are(self):
        b = {x["title"]: x for x in self.S.books()}; self.assertEqual(b["The Arrivall"]["people"], ["clarence", "edward"]); self.assertEqual(b["The Arrivall"]["quotes"], {"clarence": 1, "edward": 1})

    def test_odd_questions_do_no_harm(self):
        for q in ("", "   ", '"', "a OR b*", "NEAR(", "'; drop table docs; --", "()", "x" * 5000): self.assertIn("total", self.S.search(q, []))
        self.assertEqual(self.S.search("king", ["nobody"])["total"], 0)

    def test_an_index_that_cannot_be_read_is_told_and_does_not_stop_the_site(self):
        bad = pathlib.Path(self.d.name) / "bad.sqlite"; bad.write_bytes(b"not an index at all" * 90); s = servidor.serve(pathlib.Path(self.d.name), bad, 0); threading.Thread(target=s.serve_forever, daemon=True).start()
        try:
            for _ in range(2):
                with self.assertRaises(urllib.error.HTTPError) as e: urllib.request.urlopen(f"http://127.0.0.1:{s.server_port}/api/books", timeout=5)
                self.assertEqual(e.exception.code, 500); self.assertIn("tools/busca.py", json.loads(e.exception.read())["error"])
        finally: s.shutdown(); s.server_close()

    def test_the_server_answers_and_serves_only_the_site(self):
        site = pathlib.Path(self.d.name) / "public"; site.mkdir(exist_ok=True); (site / "a.html").write_text("page", encoding="utf-8"); s = servidor.serve(site, pathlib.Path(self.d.name) / "s.sqlite", 0); threading.Thread(target=s.serve_forever, daemon=True).start(); u = f"http://127.0.0.1:{s.server_port}"
        get = lambda p, **h: urllib.request.urlopen(urllib.request.Request(u + p, headers=h)).read().decode("utf-8")
        try:
            self.assertEqual(get("/a.html"), "page"); r = urllib.request.urlopen(u + "/a.html"); self.assertEqual((r.headers["Cache-Control"], r.headers["Clear-Site-Data"]), ("no-cache", '"cache"'))          # a browser that kept older copies of the pages throws them away
            self.assertEqual(json.loads(get("/api/search?q=clarence&who=clarence"))["total"], 2); self.assertEqual(len(json.loads(get("/api/books"))), 3)
            for p in ("/../s.sqlite", "/%2e%2e/s.sqlite", "/api/passage?id=x"):
                with self.assertRaises(urllib.error.HTTPError): get(p)
            with self.assertRaises(urllib.error.HTTPError): get("/api/books", Host="evil.example")          # a page of another site cannot read it by a name that points here
        finally: s.shutdown(); s.server_close()


class Rights(unittest.TestCase):
    def test_what_may_be_shown_whole(self):
        own = busca.OWN_WORDS + " (Brazil, life + 70); Museu Imperial transcription has no licence statement"
        for f, l, ok in (("a/x.txt", "public domain (1889)", True), ("dom_pedro_ii/diaries/VOL02.txt", own, True), ("dom_pedro_ii/diaries/VOL14.txt", own, False), ("dom_pedro_ii/diaries/VOL20.txt", "public domain", False), ("r/h.pdf", "modern edition, copyright of the Richard III Society or the author", False),
                         ("a/s.txt", "Electronic Sawyer, no licence stated", False), ("a/y.txt", "", False), ("m/t.txt", "EEBO-TCP, public domain (CC0)", True), ("l/t.txt", "public domain text; Wikisource pages CC BY-SA 4.0", True), ("m/e.txt", "printed 1929, the rights were not cleared: for research here", False)):
            self.assertEqual(busca.free(f, l), ok, (f, l))


class Anew(unittest.TestCase):
    def test_an_index_built_while_the_site_is_open_is_taken_up(self):
        with tempfile.TemporaryDirectory() as d:
            small(d).close(); s = servidor.serve(pathlib.Path(d), pathlib.Path(d) / "s.sqlite", 0); threading.Thread(target=s.serve_forever, daemon=True).start(); ask = lambda: json.loads(urllib.request.urlopen(f"http://127.0.0.1:{s.server_port}/api/search?q=tutbury").read())["total"]
            try:
                self.assertEqual(ask(), 1); D = pathlib.Path(d) / "documents"; busca.build(D, [dict(file="han/shiji.txt", title="x", date="", kind="", licence="", url="", folder="han", open=True)], {"liu": dict(folders=["han"], names=[])}, [], pathlib.Path(d) / "s.sqlite", workers=1); self.assertEqual(ask(), 0)
            finally: s.shutdown(); s.server_close()


@unittest.skipUnless(busca.DB.exists(), "the index is not built: run tools/busca.py")
class OnTheSite(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.S = busca.Search(busca.DB)
    @classmethod
    def tearDownClass(cls): cls.S.close()

    def test_every_great_person_has_books(self):
        people = {p["id"] for p in json.loads((ROOT / "site" / "public" / "people.json").read_text(encoding="utf-8"))["people"]}; have = {w for b in self.S.books() for w in b["people"]}; self.assertEqual(people - have, set())

    def test_edward_and_george_can_be_searched_together(self):
        r = self.S.search("tewkesbury clarence", ["edward-iv", "clarence"]); self.assertGreater(r["total"], 20); self.assertTrue(any(h["trail"] for h in r["hits"]) or r["total"]); self.assertGreater(len(r["books"]), 5)

    def test_what_is_not_free_is_never_shown_whole(self):
        shut = [b for b in self.S.books() if not b["open"]]; self.assertTrue(any("Harleian" in b["title"] for b in shut)); self.assertTrue(all(b["open"] is False for b in shut))
        for q in ("Middleham", "warrant"):
            for h in self.S.search(q, ["richard-iii"], limit=100)["hits"]:
                if not h["doc"]["open"]: self.assertLessEqual(len("".join(t for t, _ in h["snippet"]).split()), 14)

    def test_the_days_are_those_the_day_view_knows(self):
        for p in ("liu-bang", "edward-iv"):
            t = json.loads((ROOT / "site" / "public" / f"trail-{p}.json").read_text(encoding="utf-8"))["days"]; days = [d for d, in self.S.db.execute("select date from trail where person = ?", (p,))]
            self.assertGreater(len(days), 50); self.assertTrue(all(t["first"] <= d <= t["last"] for d in days), (p, min(days), max(days)))

    def test_most_words_of_the_trails_are_found_in_their_books(self):
        n, m = self.S.db.execute("select count(*), sum(passage is not null) from trail where instr(trim(quote), ' ') > 0 or passage is not null").fetchone(); self.assertGreater(m / n, 0.8, (m, n))


if __name__ == "__main__":
    unittest.main()
