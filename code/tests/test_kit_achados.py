"""The shared maker of the lists of possible finds: trail/kit/achados.py."""
import json, os, pathlib, sys, tempfile, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT / "trail" / "kit"), str(ROOT / "tools")]
import achados

TRAIL = dict(id="me", stops=[
    dict(id="camp", lo="1470-04-03", hi="1470-04-04", c=[-1.0, 52.0], quotes=[["he lay in the feld", "book", "p. 3", ""], ["by the brigge", "book", "p. 4", "by the bridge"]]),
    dict(id="hall", lo="1471-01-01", hi="1471-01-31", c=[-2.0, 51.0], quotes=[["in aula sua", "roll", "m. 2", "in his hall"]]),
    dict(id="lost", lo="1472-01-01", hi="1472-01-01", c=None, quotes=[["somewhere", "book", "p. 9"]])],
    sources=dict(book=dict(short="Book", url="https://example.org/b"), roll=dict(short="Roll", url="https://example.org/r"), never=dict(short="Never", url="https://example.org/n")))


def made(d, langs=("en",), trail=TRAIL):
    for l in langs: pathlib.Path(d, "trail-me.json" if l == "en" else f"trail-me.{l}.json").write_text(json.dumps(trail), encoding="utf-8")
    return achados.Finds("me", d, stands=lambda q, k: q == "words of the book", langs=langs, latin=("roll",))


class Places(unittest.TestCase):
    def test_a_place_takes_its_day_its_spot_and_its_words_from_the_stop(self):
        with tempfile.TemporaryDirectory() as d:
            F = made(d); F.place("one", "camp", 2.0, "open", "The camp", "An army lay here.", "No dig was found.", "built fixed", "light", take=2); F.write("26 December 2026", "Laws.", "Intro.")
            p, = json.load(open(d + "/trail-me-finds.json", encoding="utf-8"))["places"]
            self.assertEqual((p["d"], p["c"], p["km"], p["state"], p["kind"], p["n"]), ("1470-04-03", [-1.0, 52.0], 2.0, "open", "own", dict(en="The camp")))
            self.assertEqual([(q["q"], q["src"], q["page"], q["lang"], q["tr"]) for q in p["quotes"]], [("he lay in the feld", "book", "p. 3", "en", dict(en="")), ("by the brigge", "book", "p. 4", "en", dict(en="by the bridge"))])

    def test_the_reasons_are_counted_apart(self):
        with tempfile.TemporaryDirectory() as d:
            F = made(d); F.place("one", "camp", 2.0, "open", "n", "w", "x", "built fixed", "light town"); self.assertEqual((F.P[0]["for"], F.P[0]["against"]), (3, 2)); self.assertNotIn("score", F.P[0])

    def test_words_may_be_picked_by_number_and_the_spot_given_by_hand(self):
        with tempfile.TemporaryDirectory() as d:
            F = made(d); F.place("one", "camp", 2.0, "open", "n", "w", "x", "built", "", take=[1], c=[-1.1, 52.1]); self.assertEqual([q["q"] for q in F.P[0]["quotes"]], ["by the brigge"]); self.assertEqual(F.P[0]["c"], [-1.1, 52.1])
            F.place("two", "hall", 2.0, "open", "n", "w", "x", "built", ""); self.assertEqual(F.P[1]["quotes"][0]["lang"], "la")

    def test_other_words_must_stand_in_the_saved_text(self):
        with tempfile.TemporaryDirectory() as d:
            F = made(d); F.place("one", "camp", 2.0, "open", "n", "w", "x", "built", "", take=0, words=[("words of the book", "book", "p. 1")]); self.assertEqual(F.problems(), [])
            F.place("two", "camp", 2.0, "open", "n", "w", "x", "built", "", take=0, words=[("words made up", "book", "p. 1")]); self.assertTrue(any("two" in b and "words made up" in b for b in F.problems()))

    def test_a_source_that_the_trail_does_not_know_is_named(self):
        with tempfile.TemporaryDirectory() as d:
            F = made(d); F.place("one", "camp", 2.0, "open", "n", "w", "x", "built", "", take=0, words=[("words of the book", "other", "p. 1")]); F.stands = lambda q, k: True
            self.assertTrue(any("one" in b and "other" in b and "no stop" in b for b in F.problems()))

    def test_what_is_missing_or_unknown_is_named_and_nothing_is_written(self):
        for bad, say in ((dict(state="maybe"), "state"), (dict(plus="built shiny"), "shiny"), (dict(take=0), "no words"), (dict(stop="nowhere"), "nowhere"), (dict(km=0.05), "too small"), (dict(stop="lost"), "no spot"), (dict(plus=""), "no reason")):
            with tempfile.TemporaryDirectory() as d:
                F = made(d); a = dict(stop="camp", km=2.0, state="open", plus="built", take=1); a.update(bad)
                F.place("one", a["stop"], a["km"], a["state"], "n", "w", "x", a["plus"], "", take=a["take"])
                with self.assertRaises(SystemExit) as e: F.write("26 December 2026", "Laws.", "Intro.")
                self.assertIn(say, str(e.exception)); self.assertFalse(os.path.exists(d + "/trail-me-finds.json"))

    def test_the_same_name_twice_is_named(self):
        with tempfile.TemporaryDirectory() as d:
            F = made(d); [F.place("one", "camp", 2.0, "open", "n", "w", "x", "built", "") for _ in "ab"]; self.assertTrue(any("twice" in b for b in F.problems()))


class File(unittest.TestCase):
    def write(self, d, **more):
        F = made(d, **more); F.place("b", "camp", 2.0, "found", "n", "w", "x", "built", ""); F.place("a", "hall", 2.0, "open", "n", "w", "x", "built", "town"); F.place("c", "camp", 2.0, "open", "n", "w", "x", "built fixed", "")
        F.write("26 December 2026", "Laws.", "Intro."); return json.load(open(d + "/trail-me-finds.json", encoding="utf-8"))

    def test_the_open_places_come_first_and_the_best_supported_of_them(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual([p["id"] for p in self.write(d)["places"]], ["c", "a", "b"])

    def test_it_says_when_the_web_was_searched_and_what_was_read(self):
        with tempfile.TemporaryDirectory() as d:
            F = self.write(d); self.assertIn("26 December 2026", F["limits"]["en"]); self.assertIn("only their summaries were read", F["limits"]["en"]); self.assertIn("In 1 of the 3 places", F["limits"]["en"]); self.assertEqual(F["law"]["en"], "Laws.")

    def test_only_the_sources_in_use_are_named(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(set(self.write(d)["sources"]), {"book", "roll"})

    def test_it_holds_all_that_the_day_view_reads(self):
        with tempfile.TemporaryDirectory() as d:
            a = set(self.write(d)); b = set(json.load(open(ROOT / "site" / "public" / "trail-henry-i-finds.json", encoding="utf-8"))); self.assertEqual(a, b)


class TwoLanguages(unittest.TestCase):
    def test_every_text_is_given_in_both(self):
        with tempfile.TemporaryDirectory() as d:
            F = made(d, langs=("en", "zh")); F.place("one", "camp", 2.0, "open", ("n", "名"), ("w", "因"), ("x", "今"), "built", "light"); F.write(("26 December 2026", "2026年12月26日"), ("Laws.", "法。"), ("Intro.", "引。"))
            out = json.load(open(d + "/trail-me-finds.json", encoding="utf-8")); p = out["places"][0]; self.assertEqual((p["n"], p["why"]), (dict(en="n", zh="名"), dict(en="w", zh="因")))
            for t in (out["law"], out["intro"], out["count"], out["limits"], out["kinds"]["own"], *(r["t"] for r in out["reasons"].values()), *(x for s in out["states"].values() for x in s.values())): self.assertEqual(set(t), {"en", "zh"}); self.assertTrue(all(t.values()))

    def test_a_text_in_one_language_only_is_named(self):
        with tempfile.TemporaryDirectory() as d:
            F = made(d, langs=("en", "zh")); F.place("one", "camp", 2.0, "open", "only English", ("w", "因"), ("x", "今"), "built", "light"); self.assertTrue(any("one" in b and "zh" in b for b in F.problems()))


if __name__ == "__main__":
    unittest.main()
