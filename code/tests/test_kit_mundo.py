"""The parts of trail/kit that serve lives outside Britain: the calendar with years before Christ (tempo.py), the ground (chao.py) and the lunar months of the Far East (lua.py)."""
import json, os, pathlib, sys, types, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT / "trail" / "kit"), str(ROOT / "tools")]
import types
import chao, dias, leitor, lua, mundo, tempo


class Time(unittest.TestCase):
    def test_a_day_before_christ_is_kept_so_many_years_later_and_told_as_it_was(self):
        t = tempo.Tempo(shift=2800); lo, hi = t.span("b331-10-01"); self.assertEqual((t.iso(lo), lo), ("2470-10-01", hi)); self.assertEqual(t.words(lo, hi), "1 October 331 BC"); self.assertEqual(t.year(lo), "331 BC")
        self.assertEqual(t.words(*t.span("b331")), "some day in 331 BC"); self.assertEqual(t.words(*t.span("b48-10", "b47-03")), "1 October 48 BC to 31 March 47 BC")

    def test_a_shift_keeps_the_days_of_the_week(self):
        with self.assertRaises(ValueError): tempo.Tempo(shift=1000)
        self.assertEqual(dias.day_no(2470, 10, 1) % 7, (dias.day_no(-330, 10, 1)) % 7)

    def test_the_old_calendar_without_a_shift_is_that_of_the_english_lives(self):
        t = tempo.Tempo(); self.assertEqual(t.span("1470-04", None), leitor.span("1470-04")); self.assertEqual(t.words(*t.span("1470-04-03")), "3 April 1470"); self.assertEqual(t.iso(t.span("1470-04-03")[0]), "1470-04-03")

    def test_the_calendar_of_today(self):
        t = tempo.Tempo(gregorian=True); lo, _ = t.span("1597-10-26"); self.assertEqual(t.iso(lo), "1597-10-26"); self.assertEqual(lo, dias.day_no(1597, 10, 16)); self.assertEqual(t.words(lo, lo + 5), "26 to 31 October 1597")
        self.assertEqual(t.words(*t.span("1598")), "some day in 1598"); self.assertEqual(t.iso(t.span("1600-02")[1]), "1600-02-29")


class Moon(unittest.TestCase):
    def test_days_known_from_other_books(self):
        for lunar, real in (("1592-4-13", "1592-05-23"), ("1592-7-8", "1592-08-14"), ("1597-9-16", "1597-10-26"), ("1598-11-19", "1598-12-16"), ("1598-8-18", "1598-09-18"), ("1545-3-8", "1545-04-28")): self.assertEqual(lua.gregorian(lunar), real, lunar)

    def test_leap_months(self):
        self.assertEqual(lua.leap(1593), 11); self.assertEqual(lua.leap(1596), 8); self.assertIsNone(lua.leap(1597)); self.assertEqual(lua.leap(1595), None)


class Ground(unittest.TestCase):
    square = [[[0, 0], [10, 0], [10, 5], [0, 5], [0, 0]], [[12, 0], [15, 0], [15, 5], [12, 5], [12, 0]]]
    party = dict(name="Riders", per_day=60, slow=dict(road=1, open=1.5, moor=3, marsh=3))

    def test_a_way_takes_a_road_that_is_worth_it(self):
        g = chao.Ground((-1, -1, 16, 6), self.square, [dict(name="King's road", line=[[1, 1], [9, 1]])], cell=0.1); w = g.route([1, 1.05], [9, 1.05], self.party); self.assertGreater(w["by"]["road"], 0.9 * w["km"]); self.assertEqual(w["roads"], ["King's road"]); self.assertAlmostEqual(w["days"], w["km"] / 60, delta=0.6)

    def test_no_way_by_land_over_the_sea(self):
        g = chao.Ground((-1, -1, 16, 6), self.square, [], cell=0.1)
        with self.assertRaises(ValueError): g.route([9, 2], [13, 2], self.party)

    def test_mountains_are_gone_round_or_crossed_by_the_pass(self):
        wall = [("moor", "The Wall", [[4, 1], [5, 1], [5, 5], [4, 5]])]; g = chao.Ground((-1, -1, 16, 6), self.square, [], cell=0.1, areas=wall); w = g.route([3, 2], [6, 2], self.party); self.assertEqual(w["by"].get("moor", 0), 0); self.assertLess(min(c[1] for c in w["coords"]), 1.05)
        g = chao.Ground((-1, -1, 16, 6), self.square, [dict(name="The pass", line=[[3, 3], [6, 3]])], cell=0.1, areas=wall); self.assertIn("The pass", g.route([3, 3], [6, 3], self.party)["roads"])

    def test_the_stretches_add_up(self):
        g = chao.Ground((-1, -1, 16, 6), self.square, [dict(name="King's road", line=[[3, 1], [9, 1]])], cell=0.1); w = g.route([1, 3], [9, 3], self.party); self.assertAlmostEqual(sum(s["km"] for s in w["stretches"]), w["km"], delta=1); self.assertEqual((w["coords"][0], w["coords"][-1]), ([1, 3], [9, 3]))

    def test_a_ship_stays_on_the_water(self):
        g = chao.Ground((-1, -1, 16, 6), self.square, [], cell=0.1); w = g.sail([10, 2], [12, 4]); self.assertGreater(w["km"], 150); self.assertEqual((w["coords"][0], w["coords"][-1]), ([10, 2], [12, 4]))


class RoundTheWorld(unittest.TestCase):
    def test_a_box_that_runs_west_of_the_date_line_has_the_land_of_the_other_side(self):
        g = chao.Ground((-240, 5, -170, 15), mundo.shore((-240, 5, -170, 15)), [], cell=0.25); self.assertTrue(g.land([-236.3, 10.6])); self.assertFalse(g.land([-200, 10]))          # Cebu, and the open Pacific

    def test_the_towns_of_the_other_side_are_found_too(self):
        names = [c for c in mundo.cities((-237, 9, -235, 11)) if c[0] == "Cebu City"]; self.assertEqual(len(names), 1); self.assertAlmostEqual(names[0][1], 123.89 - 360, delta=0.1)

    def test_an_ordinary_box_has_the_shore_it_always_had(self):
        self.assertEqual(len(mundo.shore((-10, 36, 0, 44))), len(chao.coast((-10, 36, 0, 44))))


class Words(unittest.TestCase):
    def test_chinese_words_are_looked_up_too(self):
        self.assertEqual(leitor.fold("二十七年，始皇巡隴西、北地，"), "二十七年始皇巡隴西北地")
        self.assertEqual(leitor.fold("羽柴筑前守、備中へ罷立"), "羽柴筑前守備中へ罷立")
        self.assertEqual(leitor.fold("وفد خرج\u200f كنك موسی، الى الحج"), "وفدخرجكنكموسیالىالحج")          # Arabic, without the marks that turn the writing

    def test_a_stop_that_tells_nothing_or_a_quotation_without_its_place_is_named(self):
        K = leitor.Life("genghis-khan"); self.assertEqual(K.problems(), []); a, b = K.vida[3], K.vida[4]; a["what"] = ""; b["q"][0][2] = ""
        self.assertEqual(K.problems(), [f"{a['id']}: does not tell what happened", f"{b['id']}: a quotation without the place in its book"])

    def test_a_road_that_is_called_known_must_name_a_source(self):
        K = leitor.Life("genghis-khan"); r = next(x for x in K.roads if x.get("sure") == "known"); r["src"] = []; self.assertEqual(K.problems(), [f"road {r['name']}: called known, but no source"])

    def test_the_builder_says_her_of_a_woman(self):
        import mundo
        self.assertEqual(mundo.of("He made this journey, and the text brings him to his ship. The theme stays.", "f"), "She made this journey, and the text brings her to her ship. The theme stays."); self.assertEqual(mundo.of("where he was", "m"), "where he was")

    def test_a_walk_inside_one_town_is_drawn_straight(self):
        import mundo
        W = mundo.World(leitor.Life("cleopatra"), kept=False); w = W.by_land([29.9045, 31.2035], [29.9085, 31.2085], "court", ("one gate", "another")); self.assertLess(w["km"], 1); self.assertEqual(len(w["coords"]), 2); self.assertEqual(w["directions"][0]["text"], "From one gate, 0.7 km through the town, to another.")

    def test_two_places_closer_than_the_ground_map_can_tell_apart_are_joined_straight(self):
        import mundo
        W = mundo.World(leitor.Life("mansa-musa"), kept=False); a, b = [31.260, 30.046], [31.242, 29.985]; w = W.by_land(a, b, "caravan", ("Cairo", "the pond")); self.assertAlmostEqual(w["km"], chao.km(a, b), delta=0.1); self.assertEqual(w["directions"][0]["text"], "From Cairo, 7.0 km in a straight line, to the pond."); self.assertIn("too close together", w["why"])


class Letters(unittest.TestCase):
    """Dated letters in seal.txt become stops of a life outside Britain too, as they do for the kings of England."""
    def life(self):
        import tempfile, pathlib; d = pathlib.Path(tempfile.mkdtemp()); h = d / "trail" / "x"; h.mkdir(parents=True); (d / "documents" / "b" / "texts").mkdir(parents=True); w = lambda n, s: (h / n).write_text(s, encoding="utf-8")
        (d / "documents" / "b" / "texts" / "book.txt").write_text("Donne a Tours le 3 mai. Donne a Blois le 9 mai. Donne a Blois le 11 mai. Le roi mourut a Paris. Donne a Paris le 20 mai.", encoding="utf-8")
        w("pessoa.py", "CFG = dict(texts=['b'], box=[-5, 42, 9, 52], usual='court', parties=dict(court=dict(name='The court', per_day=30, why='x')), knots=(4.0, 'x'), seal=dict(gap=6, show=2, one='letter', many='letters', title='letters dated here', limits='The clerks may have been elsewhere.'))")
        w("sources.txt", "k | book | B | Book | 1900 | letters"); w("places.txt", "tours | Tours | the town | 0.69 47.39 | FR | known\nblois | Blois | the castle | 1.33 47.58 | FR | known\nparis | Paris | the palace | 2.35 48.85 | FR | known")
        w("vida.txt", "group a || First\n@born tours 1500-01-01 court A\nT Tours: born\nW Born.\nq k || Donne a Tours le 3 mai || || p. 1\ngroup b || Then\n@end paris 1510-05-18..1510-05-21 court A\nT Paris: he dies\nW He died.\nq k || Le roi mourut a Paris || || p. 2")
        w("seal.txt", "tours | 1510-05-03 | k | Donne a Tours le 3 mai | p. 1\nblois | 1510-05-09 | k | Donne a Blois le 9 mai | p. 1\nblois | 1510-05-11 | k | Donne a Blois le 11 mai | p. 1\nparis | 1510-05-20 | k | Donne a Paris le 20 mai | p. 2"); return leitor.Life("x", str(d))

    def test_letters_at_one_place_become_one_stop(self):
        import mundo
        K = self.life(); self.assertEqual(K.problems(), []); S = mundo.World(K, towns=[], kept=False).stops
        self.assertEqual([(s["id"], s["place"]) for s in S], [("born", "tours"), ("d1510-05-03", "tours"), ("d1510-05-09", "blois"), ("end", "paris")]); b = S[2]
        self.assertEqual((b["hi"] - b["lo"], len(b["q"]), b["title"], b["what"], b["group"], b["grade"]), (2, 2, "Blois: letters dated here", "2 letters were given here in these days.", "a", "B")); self.assertEqual(len(S[3]["q"]), 2); self.assertIn("1 letter was given here", S[3]["what"])

    def test_letters_in_another_tongue_get_their_place_and_day_in_english(self):
        import mundo
        K = self.life(); K.cfg["tongues"] = {"k": "fr"}; S = mundo.World(K, towns=[], kept=False).stops
        self.assertEqual([q[3] for q in S[2]["q"]], ["Given at Blois on 9 May 1510.", "Given at Blois on 11 May 1510."]); self.assertEqual(S[3]["q"][1][3], "Given at Paris on 20 May 1510.")
        self.assertEqual([q[3] for q in mundo.World(self.life(), towns=[], kept=False).stops[2]["q"]], ["", ""])

    def test_the_month_grade_says_that_letters_are_put_there_too(self):
        import mundo
        self.assertIn("letters", mundo.grades_of(self.life())["B"][1].lower()); K = self.life(); K.seal = []; self.assertNotIn("letters", mundo.grades_of(K)["B"][1].lower())


class ASharedShelf(unittest.TestCase):
    """Many lives share one list of places; a life at home must not be stopped by the ports of a crusader."""

    def test_places_outside_the_box_that_the_life_does_not_use_are_left_out(self):
        import types
        P = lambda id, x, y: dict(id=id, c=[x, y])
        K = types.SimpleNamespace(cfg=dict(box=[0, 40, 10, 50], base="shelf"), places={p["id"]: p for p in (P("a", 1, 45), P("b", 2, 45), P("c", 3, 45), P("far", 35, 32), P("used", 30, 32))}, vida=[dict(place="a"), dict(place="used")], seal=[],
                                  roads=[dict(name="r", towns=["a", "b", "far", "c"]), dict(name="gone", towns=["far", "c"]), dict(name="named", towns=["a", "Town@35,32", "b", "c"])], town=lambda t: K.places[t]["c"] if t in K.places else [float(x) for x in t.split("@")[1].split(",")])
        mundo.within(K)
        self.assertEqual(sorted(K.places), ["a", "b", "c", "used"])
        self.assertEqual([(r["name"], r["towns"]) for r in K.roads], [("r", ["a", "b"]), ("named", ["b", "c"])])


class Straits(unittest.TestCase):
    def test_a_ship_can_leave_the_red_sea_and_the_mediterranean_on_a_coarse_map(self):
        box = [-10, 5, 60, 45]; G = chao.Ground(box, chao.coast(box), [], 0.25)
        self.assertLess(G.sail([59, 18], [32.55, 29.9])["km"], 5200)          # from Oman to Suez through Bab el Mandeb
        self.assertLess(G.sail([29.9, 31.3], [-9.6, 38.5])["km"], 5000)       # from Alexandria to Lisbon by Gibraltar


class DateLine(unittest.TestCase):
    def test_a_ship_that_crosses_the_date_line_goes_on_past_180_degrees(self):
        def sea(a, b, names): return dict(coords=[list(a), list(b)], km=1852.0, nm=1000.0, hours=100.0, days=100 / 24, courses="", text="", directions=[dict(ground="sea", coords=[list(a), list(b)], text="")])
        K = types.SimpleNamespace(places={"yokohama": dict(c=[139.6, 35.4], label="Yokohama"), "vancouver": dict(c=[-123.1, 49.3], label="Vancouver")}, town=lambda t: [float(x) for x in t.split("@")[1].split(",")])
        W = types.SimpleNamespace(her=str, K=K, C=dict(usual="court", sea={("a", "b"): ([("sea", "the date line@180,48"), ("sea", "vancouver")], "")}), party={}, by_sea=sea)
        tv, _ = mundo.World.leg(W, dict(id="a", place="yokohama"), dict(id="b", place="vancouver", party="ship"))
        self.assertEqual(tv["coords"], [[139.6, 35.4], [180, 48], [180, 48], [236.9, 49.3]])
        self.assertEqual([p["coords"][-1][0] for p in tv["parts"]], [180, 236.9])
        self.assertEqual(tv["directions"][1]["coords"][-1], [236.9, 49.3])
        W.C["sea"] = {("a", "b"): ([("sea", "the date line@-180,40"), ("sea", "yokohama")], "")}
        self.assertEqual(mundo.World.leg(W, dict(id="a", place="vancouver"), dict(id="b", place="yokohama", party="ship"))[0]["coords"][-1], [-220.4, 35.4])


if __name__ == "__main__": unittest.main()
