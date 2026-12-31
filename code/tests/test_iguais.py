"""Every person of the site has the same: a map of the life, days, an evidence table, a story, possible finds and documents (the owner, 26 December 2026)."""
import json, pathlib, re, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parent.parent; SITE = ROOT / "site" / "public"; sys.path[:0] = [str(ROOT / "tools")]
import igualar
J = lambda f: json.loads((SITE / f).read_text(encoding="utf-8"))
PEOPLE = J("people.json"); LINES = {t["id"]: t for t in J("trails.json")}
WHO = [p["id"] for p in PEOPLE["people"]]; OLD = {o["id"] for p in PEOPLE["people"] for o in p["old"]}
ENGLISH = re.compile(r"\b(the|and|of|was|he|his|to|him|with|for|by|king|this|at|on|in|is|farm|perhaps|she)\b", re.I)


class Same(unittest.TestCase):
    def each(self):
        return [(i, J(LINES[i]["file"])) for i in WHO]

    def test_everybody_has_a_line_of_his_own(self):
        self.assertEqual({t for t in LINES if t not in OLD}, set(WHO))

    def test_the_days(self):
        for i, t in self.each():
            d = t["days"]; self.assertTrue(d["segments"] and d["error"], i); self.assertGreaterEqual(len(t["stops"]), 8)          # Fruela II of León ruled for a year, Louis the Stammerer for eighteen months
            self.assertTrue(t["people"][0]["seen"] and t["groups"] and t["legs"])

    def test_the_finds(self):
        for i, t in self.each():
            self.assertEqual(t.get("finds"), f"trail-{i}-finds.json"); f = J(t["finds"]); self.assertGreaterEqual(len(f["places"]), 5); self.assertTrue(f["law"] and f["limits"] and f["intro"])
            for p in f["places"]: self.assertTrue(p["c"] and p["why"]["en"] and p["n"]["en"] and p["now"]["en"] and p["plus"], p["id"])

    def test_the_words(self):
        for i, t in self.each():
            self.assertTrue(t.get("quote_note"), i)
            for s in t["stops"]:
                self.assertTrue(s["limits"], s["id"]); self.assertTrue(s["quotes"] or s.get("refs"), s["id"])
                for q in s["quotes"] + [q for w in s["why"] for q in w["quotes"]]:
                    if i in ("alfred", "william") and not ENGLISH.search(q[0]) and re.search(r"[a-z]{4}", q[0]) and not re.match(r"[\W\d]*(1080 \? )?(c\. )?(Jan|Feb|March|April|May|June|July|Aug|Sept|Oct|Nov|Dec|10\d\d)\b", q[0]): self.assertTrue(len(q) > 3 and q[3], f"{i} {s['id']}: {q[0]}")

    def test_the_documents(self):
        for i, t in self.each(): self.assertTrue(next(p for p in PEOPLE["people"] if p["id"] == i)["words"], i)


class Tool(unittest.TestCase):
    def test_english_is_put_under_the_words(self):
        t = dict(stops=[dict(quotes=[["Apud Cadomum", "reg", "p. 1"], ["At Caen", "x", ""]], why=[dict(quotes=[["Apud Cadomum", "reg", ""]])])], people=[dict(id="w"), dict(id="m", seen=[dict(quote="Apud Cadomum")])])
        n = igualar.english(t, {"Apud Cad": "At Caen"}); self.assertEqual(n, 3); self.assertEqual(t["stops"][0]["quotes"], [["Apud Cadomum", "reg", "p. 1", "At Caen"], ["At Caen", "x", ""]]); self.assertEqual(t["people"][1]["seen"][0]["quote_tr"], "At Caen"); self.assertEqual(igualar.english(t, {"Apud Cad": "At Caen"}), 0)

    def test_a_line_that_fits_nothing_is_told(self):
        with self.assertRaises(SystemExit): igualar.read(["no bars here"])


if __name__ == "__main__": unittest.main()
