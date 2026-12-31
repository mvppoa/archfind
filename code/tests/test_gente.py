"""The register of great people and what links them (tools/montar_gente.py): nations, family, shared people, shared days and places.
Run: .venv/Scripts/python.exe -X utf8 -B -m unittest tests.test_gente"""
import json, pathlib, sys, tempfile, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "tools"))
import montar_gente as g

HAND = """
person | ann | Ann the Elder | f | Kent | a queen | Kent 100 120 | Anna
person | bob | Bob | m | Kent; Sark | her son | Kent 120 130 |
person | cat | Cat | f | Kent | her daughter | |
person | dan | Dan | m | China | nobody's kin | |
person | eve | Eve | f | Sark | granddaughter of Bob | |
same | bob | ann:robert
both | ann:smith = bob:schmidt
kin | mid | Mid | m | who joins two
child | ann | bob, cat | ann:birth
child | bob | mid | -
child | mid | eve | -
page | https://example.org/ | A book
look | ann | kent; sark | ann; anna | Dover; white cliff
"""


def trail(id, name, people=(), stops=(), first="0100-01-01", last="0130-01-01", **more):
    s = [dict(id=i, title=f"{id} {i}", label=place, place=place, c=c, lo=lo, hi=hi, grade="A", quotes=[["words here", "book", "p. 1"]]) for i, place, c, lo, hi in stops]
    return dict(dict(id=id, person=name, days=dict(born=first, died=last, first=first, last=last), sources=dict(book=dict(short="Book")), stops=s, people=[dict(id=id, name=name, also=[], role="", kind="", seen=[])] + [dict(id=i, name=n, also=[], role=r, kind="", seen=[dict(stop=x, lo="0101-01-01", hi="0101-01-01", c=[0, 0], place="X", what="there")for x in seen]) for i, n, r, seen in people]), **more)


ANN = trail("ann", "Ann", [("robert", "Bob", "her son", ["b"]), ("smith", "Smith", "a smith", ["a"]), ("carl", "Carl", "a cook", ["a"]), ("lord", "The Lord", "of Ann's day", ["a"])], [("birth", "Dover", [1.3, 51.1], "0100-01-01", "0100-01-01"), ("a", "Dover", [1.3, 51.1], "0101-01-01", "0101-01-01"), ("b", "Deal", [1.4, 51.2], "0125-05-01", "0125-05-10"), ("far", "Rome", [12.5, 41.9], "0126-01-01", "0126-12-31")])
BOB = trail("bob", "Bob", [("schmidt", "Schmidt", "a smith", ["x"]), ("carl", "Carl", "the cook", ["x"]), ("lord", "Another Lord", "of Bob's day", ["x"])], [("x", "Deal", [1.41, 51.2], "0125-05-04", "0125-05-04"), ("y", "Rome", [12.5, 41.9], "0126-01-01", "0126-12-31"), ("z", "Dover", [1.3, 51.1], "0101-02-01", "0101-02-01")], first="0110-01-01")
OTHERS = {i: trail(i, i.title(), first=a, last=b) for i, a, b in (("cat", "0112-01-01", "0140-01-01"), ("dan", "2800-01-01", "2801-01-01"), ("eve", "0150-01-01", "0190-01-01"))}
OTHERS["dan"]["year_shift"] = 2800
ALL = dict(ann=ANN, bob=BOB, **OTHERS)


class Links(unittest.TestCase):
    def setUp(self): self.H = g.read(HAND.splitlines()); self.P = g.people(self.H, ALL, {"ann": dict(places=[1, 2])}, {}); self.L = g.links(self.H, ALL)
    def pair(self, a, b): return next(x for x in self.L if {x["a"], x["b"]} == {a, b})

    def test_each_person_has_nation_years_and_counts(self):
        a = self.P["people"][0]; self.assertEqual((a["id"], a["nations"], a["stops"], a["quotes"], a["finds"]), ("ann", ["Kent"], 4, 4, 2))
        d = next(p for p in self.P["people"] if p["id"] == "dan"); self.assertEqual((d["from"], d["to"]), (0, 1))          # the years of a trail that counts from another year are turned back
        self.assertEqual([(n["name"], n["n"]) for n in self.P["nations"]], [("Kent", 3), ("Sark", 2), ("China", 1)])

    def test_a_life_kept_with_shifted_years_says_by_how_many(self):
        self.assertEqual([p["shift"] for p in self.P["people"]], [0, 0, 0, 2800, 0])

    def test_words_to_try_in_the_documents_come_from_the_hand_file(self):
        self.assertEqual([p["words"] for p in self.P["people"][:2]], [["Dover", "white cliff"], []])

    def test_family_is_told_in_one_word_and_step_by_step(self):
        k = self.pair("ann", "bob")["kin"]; self.assertEqual((k["short"], [s["id"] for s in k["steps"]]), ("Ann the Elder is the mother of Bob", ["ann", "bob"]))
        k = self.pair("bob", "cat")["kin"]; self.assertEqual(k["short"], "Bob and Cat are brother and sister")
        k = self.pair("ann", "eve")["kin"]; self.assertEqual((k["short"], [s["name"] for s in k["steps"]]), ("Eve is a descendant of Ann the Elder, 3 generations on", ["Ann the Elder", "Bob", "Mid", "Eve"])); self.assertEqual([s["word"] for s in k["steps"]], ["", "mother of", "father of", "father of"])
        k = self.pair("cat", "eve")["kin"]; self.assertEqual(k["short"], "Cat and Eve both descend from Ann the Elder"); self.assertEqual([s["word"] for s in k["steps"]], ["", "daughter of", "mother of", "father of", "father of"])

    def test_no_link_is_said_plainly(self):
        x = self.pair("ann", "dan"); self.assertIsNone(x["kin"]); self.assertIsNone(x["both_alive"]); self.assertEqual((x["people"], x["days"]), ([], []))

    def test_steps_from_reference_works_are_told_apart_from_words_of_the_records(self):
        k = self.pair("ann", "eve")["kin"]; self.assertEqual([s["ground"] for s in k["steps"]], ["", "ann:birth", "", ""])

    def test_people_in_both_indexes_are_matched_by_name_or_by_hand_never_by_id_alone(self):
        self.assertEqual([(p["a"], p["b"]) for p in self.pair("ann", "bob")["people"]], [("carl", "carl"), ("smith", "schmidt")])          # not "lord", which is two men with one id

    def test_two_men_of_one_name_who_lived_in_other_ages_are_not_one(self):
        """Philip II of Macedon is not Philip II of France."""
        far = json.loads(json.dumps(ALL)); far["bob"]["days"].update(first="0400-01-01", last="0430-01-01", born="0400-01-01", died="0430-01-01")
        self.assertEqual([p["a"] for p in g.shared_people(self.H, far, "ann", "bob")], ["smith"])          # the pair set by hand stays

    def test_days_on_which_both_are_on_record_at_one_place(self):
        d = self.pair("ann", "bob")["days"]; both = [x for x in d if x["kind"] == "both"]
        self.assertEqual([(x["lo"], x["hi"], x["a"], x["b"]) for x in both], [("0125-05-04", "0125-05-04", "b", "x")])          # Rome is known only to the year, and at Dover the days differ
        self.assertEqual([x["a"] for x in d if x["kind"] == "named"], [])          # the record that names Bob is of the same days and place, so it is not told twice

    def test_a_letter_that_shows_only_where_the_office_was_does_not_bring_two_people_together(self):
        weak = json.loads(json.dumps(ALL)); weak["bob"]["stops"][0]["grade"] = "D"; d = g.shared_days(self.H, weak, "ann", "bob")
        self.assertEqual([(x["kind"], x["a"]) for x in d], [("named", "b")])          # the record of hers that names him is still told

    def test_one_meeting_told_by_two_records_is_told_once(self):
        twice = json.loads(json.dumps(ALL)); twice["bob"]["stops"].append(dict(twice["bob"]["stops"][0], id="x2")); self.assertEqual(len([x for x in g.shared_days(self.H, twice, "ann", "bob") if x["kind"] == "both"]), 1)

    def test_years_both_alive(self):
        self.assertEqual(self.pair("ann", "bob")["both_alive"], [110, 130])

    def test_the_family_tree_leaves_out_children_who_lead_to_nobody(self):
        H = dict(person={"cat": dict(name="Cat", who="queen, died 1030")}, kin={k: dict(name=k, who="died 1050") for k in ("ann", "son", "girl", "boy")}, child=[(["ann"], "cat", None), (["cat"], "son", None), (["cat"], "girl", None), (["cat"], "boy", None)])
        self.assertEqual(g.tree(H, ALL)["edges"], [])

    def test_the_family_tree_keeps_the_great_and_the_places_where_it_forks(self):
        t = g.tree(self.H, ALL); self.assertEqual([(n["id"], n["great"]) for n in t["nodes"]], [("ann", True), ("bob", True), ("cat", True), ("eve", True)])          # Mid joins two and is told on the line; Dan has no kin here
        self.assertEqual([(e["a"], e["b"], e["n"], e["via"]) for e in t["edges"]], [("ann", "bob", 1, []), ("ann", "cat", 1, []), ("bob", "eve", 2, ["Mid"])])

    def test_a_hand_file_with_a_slip_is_refused(self):
        for bad in ("same | zed | ann:robert", "same | bob | ann:nobody", "both | ann:smith = bob:nobody", "child | ann | nobody | -", "child | ann | bob | ann:nostop"):
            with self.assertRaises(SystemExit, msg=bad): H = g.read((HAND + bad).splitlines()); g.check(H, ALL)
        g.check(self.H, ALL)


class Away(unittest.TestCase):
    """the owner took Matthew Hopkins off the lists on 27 December 2026. His files stay, and taking the `away` line out of gente.txt brings him back."""
    LINES = ["person | a | Ann | f | England | queen | | ", "person | h | Hob | m | England | finder | | ", "old | h-1 | h | a study", "look | h | f | hob | x", "look | a | f | ann | x"]
    def test_a_person_away_is_in_no_list(self):
        H = g.read(self.LINES + ["away | h"]); self.assertEqual((list(H["person"]), H["old"], list(H["look"]), H["away"]), (["a"], [], ["a"], {"h", "h-1"})); self.assertEqual(list(g.read(self.LINES)["person"]), ["a", "h"])

    def test_the_line_of_a_person_away_is_kept_and_put_back(self):
        L = [dict(id="h-1", order=1), dict(id="h", order=1.5), dict(id="a", order=2)]
        here, kept = g.put_away(L, [], {"h", "h-1"}); self.assertEqual(([x["id"] for x in here], [x["id"] for x in kept]), (["a"], ["h-1", "h"]))
        here, kept = g.put_away(here, kept, set()); self.assertEqual(([x["id"] for x in here], kept), (["h-1", "h", "a"], []))

    def test_hopkins_is_away(self):
        S = ROOT / "site" / "public"
        for f in ("trails.json", "people.json", "links.json"): self.assertNotIn("hopkins", (S / f).read_text(encoding="utf-8").lower(), f)
        self.assertTrue((S / "trail-hopkins.json").exists())


class OneByOne(unittest.TestCase):
    """The pages read the links of one person, not the table of all pairs."""
    def test_a_person_gets_every_pair_they_are_in(self):
        L = [dict(a="x", b="y"), dict(a="x", b="z"), dict(a="y", b="z")]
        self.assertEqual(g.by_person(L), {"x": L[:2], "y": [L[0], L[2]], "z": L[1:]})
    def test_the_files_say_what_the_table_says(self):
        S = ROOT / "site" / "public"; want = g.by_person(json.loads((S / "links.json").read_text(encoding="utf-8")))
        self.assertEqual(want, {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in (S / "links").glob("*.json")})


class OnTheSite(unittest.TestCase):
    @classmethod
    def setUpClass(cls): J = lambda f: json.loads((ROOT / "site" / "public" / f).read_text(encoding="utf-8")); cls.P, cls.L, cls.T = J("people.json"), J("links.json"), J("trails.json")
    def pair(self, a, b): return next(x for x in self.L if {x["a"], x["b"]} == {a, b})

    def test_every_trail_belongs_to_a_person_and_every_person_behaves_alike(self):
        ids = [p["id"] for p in self.P["people"]]; self.assertEqual(len(ids), 65 + sum(l.strip() != "" and l[0] != "#" for l in open(ROOT / "tests" / "iberia_franca.txt", encoding="utf-8"))); self.assertEqual({t["id"] for t in self.T}, set(ids) | {o["id"] for p in self.P["people"] for o in p["old"]})
        for p in self.P["people"]:
            self.assertTrue(p["nations"] and p["role"] and p["years"], p["id"]); self.assertGreaterEqual(p["finds"], 5, p["id"]); self.assertTrue((ROOT / "site" / "public" / p["finds_file"]).exists(), p["id"])

    def test_the_three_brothers_and_the_conqueror(self):
        self.assertEqual(self.pair("edward-iv", "clarence")["kin"]["short"], "Edward IV and George, Duke of Clarence are brothers"); self.assertEqual(self.pair("william", "henry-i")["kin"]["short"], "William the Conqueror is the father of Henry I"); self.assertEqual(self.pair("pedro-i", "pedro-ii")["kin"]["short"], "Dom Pedro I is the father of Dom Pedro II")
        self.assertIn("both descend from Edward III", self.pair("edward-iv", "pedro-ii")["kin"]["short"]); self.assertIsNone(self.pair("liu-bang", "alfred")["kin"])

    def test_the_tree_forks_at_edward_iii_and_at_the_duke_of_york(self):
        t = self.P["tree"]; e = {(x["a"], x["b"]): x["n"] for x in t["edges"]}; near = {l.split(" ")[0] for l in open(ROOT / "tests" / "iberia_franca.txt", encoding="utf-8")}
        self.assertEqual([e.get(x) for x in (("genghis-khan", "babur"), ("babur", "humayun"), ("humayun", "akbar"))], [14, 1, 1])
        self.assertEqual([e.get(x) for x in (("charlemagne", "louis-pious"), ("louis-iv", "lothair-france"), ("lothair-france", "louis-v"))], [1, 1, 1])
        english = {p["id"] for p in self.P["people"] if "England" in p["nations"]}; great = {n["id"] for n in t["nodes"] if n["great"]}
        self.assertEqual([e.get(x) for x in (("alfonso-viii", "berengaria-castile"), ("ferdinand-iii", "alfonso-x"), ("ferdinand-iii", "edward-ii"))], [1, 1, 2])          # Eleanor of Castile joins the houses of Castile and England
        while more := {b for a, b in e if a in near} - near - english - {"pedro-i"}: near |= more          # the houses of France, Spain and Portugal have trees of their own
        near |= {a for a, b in e if b in near and a not in great | {"gaunt"}}          # and so do the queens who only lead to them; John of Gaunt leads to England and to Castile
        e = {k: v for k, v in e.items() if k[1] not in near and k[0] not in near}
        self.assertEqual(e, {("alfred", "matildaf"): 7, ("alfred", "edward-the-elder"): 1, ("edward-the-elder", "athelstan"): 1, ("edward-the-elder", "edmund-i"): 1, ("edward-the-elder", "eadred"): 1, ("edmund-i", "eadwig"): 1, ("edmund-i", "edgar"): 1, ("edgar", "edward-the-martyr"): 1, ("edgar", "aethelred"): 1,
                             ("aethelred", "edmund-ironside"): 1, ("aethelred", "edward-the-confessor"): 1, ("sweyn", "cnut"): 1, ("cnut", "harold-i"): 1, ("cnut", "harthacnut"): 1, ("edmund-ironside", "henry-ii"): 5, ("william", "henry-i"): 1, ("william", "william-ii"): 1, ("william", "stephen"): 2, ("matildaf", "henry-i"): 1, ("matildaf", "william-ii"): 1, ("matildaf", "stephen"): 2,
                             ("henry-i", "henry-ii"): 2, ("henry-ii", "richard-i"): 1, ("henry-ii", "john"): 1, ("john", "henry-iii"): 1, ("henry-iii", "edward-i"): 1, ("edward-i", "edward-ii"): 1, ("edward-ii", "edward-iii"): 1, ("edward-iii", "richard-ii"): 2, ("edward-iii", "york"): 3, ("york", "edward-iv"): 1, ("edward-iv", "edward-v"): 1, ("york", "clarence"): 1, ("york", "richard-iii"): 1, ("edward-iii", "gaunt"): 1, ("gaunt", "henry-iv"): 1, ("henry-iv", "henry-v"): 1, ("henry-v", "henry-vi"): 1, ("gaunt", "henry-vii"): 4, ("edward-iv", "elizabethy"): 1, ("elizabethy", "henry-viii"): 1, ("elizabethy", "james-i"): 4, ("henry-vii", "james-i"): 4, ("james-i", "charles-i"): 1, ("charles-i", "charles-ii"): 1, ("charles-i", "james-ii"): 1, ("charles-i", "william-iii"): 2, ("james-ii", "mary-ii"): 1, ("james-ii", "anne"): 1, ("james-i", "george-i"): 3, ("george-i", "george-ii"): 1, ("george-ii", "george-iii"): 2, ("george-iii", "george-iv"): 1, ("george-iii", "william-iv"): 1, ("george-iii", "victoria"): 2, ("henry-vii", "henry-viii"): 1, ("henry-viii", "edward-vi"): 1, ("henry-viii", "mary-i"): 1, ("henry-viii", "elizabeth-i"): 1, ("pedro-i", "pedro-ii"): 1,
                             ("genghis-khan", "ogedei-khan"): 1})
        self.assertEqual({n["id"]: n["at"] for n in t["nodes"] if not n["great"] and n["id"] not in near | {"louisorleans", "louisferdinand"}}, {"matildaf": 1083, "york": 1460, "gaunt": 1399, "elizabethy": 1503})

    def test_edward_and_george_are_linked_by_people_and_by_days(self):
        x = self.pair("edward-iv", "clarence"); self.assertGreater(len(x["people"]), 15); self.assertGreater(len(x["days"]), 12); self.assertIn("Fotheringhay", {d["place"] for d in x["days"]})
        E = json.loads((ROOT / "site" / "public" / "trail-edward-iv.json").read_text(encoding="utf-8")); has = {s["id"] for s in E["stops"]}
        first = x["a"] == "edward-iv"; self.assertTrue(all((d["a"] if first else d["b"]) in has | {None} for d in x["days"]))


if __name__ == "__main__":
    unittest.main()
