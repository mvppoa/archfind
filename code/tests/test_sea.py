"""Tests of the sea page's data: the file tools/montar_mar.py builds (site/public/sea.json) against the hand file trail/sea.json,
the held texts and William's built trail. The builder runs its whole work when it is loaded, so it is tested by what it writes:
rebuild William's trail, then the sea page, then run these.
Run: python -I -X utf8 -B -m unittest discover -s tests -p "test_sea.py"
"""
import json, os, re, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import mar
import passagem
import trilha as t

load = lambda p: json.load(open(os.path.join(ROOT, p), encoding="utf-8"))
S = load("trail/sea.json")
B = load("site/public/sea.json")
WT = load("trail/william.json")
WB = load("site/public/trail-william.json")
CROSS = {c["id"]: c for c in B["crossings"]}
HAVEN = {h["id"]: h for h in B["havens"]}
W_LEG = {l["id"]: l for l in WB["legs"]}
W_CROSS = {c["id"]: c for c in WB["crossings"]["list"]}
read = lambda v: t.body(open(os.path.join(ROOT, v["file"]), encoding="utf-8").read(), **v["body"])
TEXT = {k: read(v) for k, v in S["sources"].items() if v.get("file")}
TEXT.update({k: read(WT["sources"][wk]) for wk, k in S["william"]["sources"].items()})


def quotations(o):
    """Every quotation of the built file: [words, source, where, held]."""
    if isinstance(o, list):
        if len(o) == 4 and isinstance(o[0], str) and isinstance(o[3], bool):
            yield o
        else:
            for x in o:
                yield from quotations(x)
    elif isinstance(o, dict):
        for v in o.values():
            yield from quotations(v)


def sea_part(leg):
    return next(p for p in W_LEG[leg]["routes"][0]["travel"]["parts"] if p["kind"] == "sea")


class TheBuiltSeaPage(unittest.TestCase):
    def test_the_builder_checks_before_it_writes(self):
        src = open(os.path.join(ROOT, "tools/montar_mar.py"), encoding="utf-8").read()
        self.assertLess(src.index("sys.exit(1)"), src.index("json.dump("))

    def test_a_quotation_marked_as_held_stands_in_its_text_below_the_collectors_notes(self):
        qs = list(quotations(B))
        held = [q for q in qs if q[3]]
        self.assertGreater(len(held), 20)
        self.assertEqual([q[0][:60] for q in held if not t.quote_in(q[0], TEXT[q[1]])], [])
        self.assertEqual([q[1] for q in qs if q[3] != (q[1] in TEXT)], [])

    def test_no_two_sources_share_a_short_name(self):
        shorts = [s["short"] for s in B["sources"].values()]
        self.assertEqual(sorted(x for x in set(shorts) if shorts.count(x) > 1), [])

    def test_a_way_is_as_long_as_its_line(self):
        n = 0
        for c in B["crossings"]:
            for l in c["lines"]:
                n += 1
                self.assertAlmostEqual(mar.nm(l["coords"]), l["nm"], delta=0.15, msg=f"{c['id']} {l['label']}")
        self.assertGreater(n, 20)

    def test_the_courses_of_a_way_add_up_to_it(self):
        for c in B["crossings"]:
            for l in c["lines"]:
                if l["courses"]:
                    told = [int(x) for x in re.findall(r" for (\d+)", l["courses"])]
                    self.assertLessEqual(abs(sum(told) - l["nm"]), 0.55, f"{c['id']} {l['label']}: {l['courses']}")

    def test_a_solid_line_only_where_both_havens_are_named(self):
        for c in B["crossings"]:
            for l in c["lines"]:
                if l["kind"] == "recorded":
                    self.assertEqual(c["rank"], "both", c["id"])
                    self.assertTrue(l["a"] and l["b"], c["id"])
            if c["rank"] in ("one", "none"):
                self.assertTrue(all(l["kind"] in ("assumed", "onward") for l in c["lines"]), c["id"])

    def test_the_kinds_of_line_are_those_the_page_can_draw(self):
        self.assertEqual({l["kind"] for c in B["crossings"] for l in c["lines"]} - {"recorded", "proposed", "assumed", "onward"}, set())


class WilliamsCrossingsAsHisTrailHasThem(unittest.TestCase):
    def test_every_crossing_of_his_trail_is_on_the_page_and_no_other(self):
        self.assertEqual(sorted(c["id"] for c in B["crossings"] if c["who"] == "William" and c["page"]), sorted(W_CROSS))

    def test_his_ways_are_those_of_his_trail_with_their_courses_and_the_note_on_a_long_approach(self):
        n = 0
        for cid, wc in W_CROSS.items():
            c = CROSS[cid]
            if not wc["leg"]:
                self.assertEqual(c["lines"], [], cid)
                continue
            p, l = sea_part(wc["leg"]), c["lines"][0]
            n += 1
            self.assertEqual((l["nm"], l["courses"]), (p["nm"], p["courses"]), cid)
            for d, label in zip(p["approach"], wc["drawn"]):
                note = passagem.approach_note(d, label)
                self.assertEqual(note in l["notes"], bool(note), f"{cid}: {label} {d}")
        self.assertGreater(n, 8)

    def test_least_time_is_claimed_only_for_a_pair_of_havens_that_was_chosen_by_it(self):
        for cid, wc in W_CROSS.items():
            c = CROSS[cid]
            chosen = bool(wc["leg"]) and bool(W_LEG[wc["leg"]].get("assumed"))
            self.assertEqual("least time" in c["text"], chosen, cid)
            for l in c["lines"]:
                self.assertEqual(l["kind"] == "assumed", chosen, cid)

    def test_a_recorded_journey_to_a_place_that_is_not_a_haven_has_a_line_of_its_own_kind(self):
        c = CROSS["x1067a"]
        self.assertEqual([l["kind"] for l in c["lines"]], ["onward"])
        self.assertIn("Fécamp", c["text"])
        self.assertIsNone(c["lines"][0]["b"])

    def test_a_crossing_no_text_records_says_so(self):
        for cid, wc in W_CROSS.items():
            self.assertEqual(CROSS[cid]["text"].startswith("No text records this crossing"), not wc["recorded"], cid)

    def test_his_rank_agrees_with_what_his_trail_says_of_the_havens(self):
        for cid, wc in W_CROSS.items():
            want = "both" if wc["havens"].startswith("both") else "none" if wc["havens"].startswith("none") else "one"
            self.assertEqual(CROSS[cid]["rank"], want, cid)

    def test_his_two_timed_crossings_have_the_same_hours_and_pace_on_both_pages(self):
        timed = {x["crossing"]: x for x in WB["sea"]["timed"]}
        self.assertEqual(sorted(timed), sorted(S["william_times"]))
        for cid, x in timed.items():
            tm = CROSS[cid]["times"][0]
            self.assertEqual((tm["hours"], tm["knots"], tm["sun"]), (x["hours"], x["knots"], x["sun"]), cid)
            self.assertEqual(tm["knots_words"], x["knots_words"], cid)
        self.assertEqual(B["william"]["knots"], WB["sea"]["knots"])
        self.assertEqual(B["william"]["knots_why"], WB["sea"]["knots_why"])


class HoursAndPace(unittest.TestCase):
    def test_the_pace_is_the_sea_miles_shown_over_the_hours_shown(self):
        n = 0
        for c in B["crossings"]:
            for tm in c["times"]:
                n += 1
                self.assertIn(passagem.hours_told(tm["hours"]), tm["text"], c["id"])
                for o in tm["over"]:
                    self.assertEqual(o["knots"], passagem.pace(o["nm"], tm["hours"]), c["id"])
                    self.assertIn(f"{o['nm']:g} sea miles", tm["text"], c["id"])
        self.assertGreater(n, 4)

    def test_a_pace_worked_out_here_cites_the_text_its_marks_of_time_come_from(self):
        for p in B["pace"]:
            if p["worked_out"]:
                tm = next(tm for tm in CROSS[p["crossing"]]["times"] if tm["label"] == p["what"])
                self.assertEqual(p["src"], tm["says"][0][1], p["crossing"])
                self.assertNotEqual(p["src"], p["src2"], p["crossing"])

    def test_the_span_of_an_age_is_that_of_the_paces_of_its_crossings(self):
        for e in B["eras"]:
            ks = [k for c in B["crossings"] if c["era"] == e["id"] for tm in c["times"] for k in tm["knots"] if k is not None]
            if ks:
                self.assertIn(f"{min(ks):g} to {max(ks):g} knots", e["finding"], e["id"])


class TheAgesInASentence(unittest.TestCase):
    def test_the_count_of_crossings_with_both_havens_named_is_not_followed_by_a_span_that_leaves_one_out_unsaid(self):
        for e in B["eras"]:
            cs = [c for c in B["crossings"] if c["era"] == e["id"] and c["rank"] == "both"]
            argued = [c for c in cs if any(l["kind"] != "recorded" for l in c["lines"])]
            if argued:
                self.assertRegex(e["finding"], r"place of a named haven is itself argued", e["id"])
            for c in cs:
                for l in c["lines"]:
                    if not l.get("along"):          # a hop along one shore is not a way across
                        self.assertIn(f"{l['nm']:g}", e["finding"], f"{e['id']}: {c['id']} {l['label']}")

    def test_the_top_finding_names_the_havens_the_early_crossings_are_drawn_from(self):
        early = [c for c in B["crossings"] if c["era"] == "early" and c["lines"]]
        for c in early:
            self.assertIn(passagem.mid(HAVEN[c["a"][0]]["label"]), B["finding"], c["id"])


class WhatTheHandFileSaysInWordsOfTheWaysDrawn(unittest.TestCase):
    """Three sentences of trail/sea.json compare ways the builder draws. They are checked here so that a redrawn way cannot make them false."""
    across = staticmethod(lambda era: [l for c in B["crossings"] if c["era"] == era for l in c["lines"] if not l.get("along")])

    def test_the_roman_ferry_is_not_the_shortest_roman_way_drawn(self):
        self.assertIn("the way from Boulogne to Richborough is not the shortest way drawn on this page", S["eras"][0]["text"])
        ferry = next(l["nm"] for l in self.across("roman") if {l["a"], l["b"]} == {"boulogne", "richborough"})
        self.assertLess(min(l["nm"] for l in self.across("roman")), ferry)

    def test_the_ways_from_london_and_southampton_water_are_longer_than_the_roman_ferry(self):
        self.assertIn("the ways drawn from London and from Southampton Water are longer than the Roman ferry", S["eras"][1]["text"])
        ferry = next(l["nm"] for l in self.across("roman") if {l["a"], l["b"]} == {"boulogne", "richborough"})
        for a in ("london", "hamwic"):
            ways = [l["nm"] for l in self.across("early") if l["a"] == a]
            self.assertTrue(ways and min(ways) > ferry, a)

    def test_strabos_figure_is_a_third_more_than_caesars(self):
        by = {l["id"]: l for l in B["lengths"]}
        self.assertIn("forty Roman miles, a third more than Caesar's thirty", by["L-320stadia"]["note"])
        self.assertAlmostEqual(by["L-320stadia"]["nm"] / by["L-30miles"]["nm"], 4 / 3, places=2)


if __name__ == "__main__":
    unittest.main()
