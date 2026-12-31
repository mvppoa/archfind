"""Tests of William's trail: the hand-read file trail/william.json against the table of his acts and the held texts,
and the file that tools/montar_william.py builds from them (site/public/trail-william.json).
The builder runs its whole work when it is loaded, so it is tested by what it writes: rebuild first, then run these.
Run: python -I -X utf8 -B -m unittest discover -s tests -p "test_william.py"
"""
import csv, json, os, re, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import mar
import passagem
import trilha as t

load = lambda p: json.load(open(os.path.join(ROOT, p), encoding="utf-8"))
T = load("trail/william.json")
B = load("site/public/trail-william.json")
SEA = load("trail/sea.json")
ROWS = list(csv.DictReader(open(os.path.join(ROOT, T["table"]), encoding="utf-8-sig")))
TEXT = {k: t.body(open(os.path.join(ROOT, v["file"]), encoding="utf-8").read(), **v["body"]) for k, v in T["sources"].items()}
STOP = {s["id"]: s for s in T["stops"]}
BUILT = {s["id"]: s for s in B["stops"]}
spurious = lambda r: r["authenticity"].startswith(("SPURIOUS", "doubtful"))
per_davis = lambda r: "per Davis" in r["place_type"]
rows_of = lambda s: [ROWS[i - 1] for i in s["rows"]]


def row_key(r):
    keys = [k for k, v in T["sources"].items() if os.path.basename(v["file"]) == os.path.basename(r["source_file"])]
    return ("ships" if r["source"].startswith("Ship List") else "wp") if len(keys) > 1 else keys[0]


def hand_quotations(o, path=""):
    """Every quotation of the hand file: [words, source, where] lists, and says / base_says / q beside src."""
    if isinstance(o, list):
        if len(o) == 3 and all(isinstance(x, str) for x in o) and o[1] in T["sources"] and not (o[0] in T["sources"] and o[2] in T["sources"]):
            yield path, o[0], o[1], o[2]
        for i, x in enumerate(o):
            yield from hand_quotations(x, f"{path}[{i}]")
    elif isinstance(o, dict):
        for q in ("says", "base_says", "q"):
            if isinstance(o.get(q), str) and o[q] and o.get("src") in T["sources"]:
                yield f"{path}.{q}", o[q], o["src"], o.get("where", "")
        for k, v in o.items():
            if k != "sources":
                yield from hand_quotations(v, f"{path}.{k}")


def table_span(date):
    """The earliest and the latest day that a date of the table's years as duke allows, as this page draws it:
    a year, a run of years, a month, the first half of a decade, and about a year or a year with a query as that year
    and the year on either side. None where the words are of no such shape."""
    m = re.match(r"(?:c\. (\d{4})|(\d{4})\?) \(", date)
    if m:
        y = int(m[1] or m[2])
        return f"{y - 1}-01-01", f"{y + 1}-12-31"
    m = re.match(r"(\d{4})(?:-(\d{4}))? \(", date)
    if m:
        return f"{m[1]}-01-01", f"{m[2] or m[1]}-12-31"
    m = re.match(r"August (\d{4}) \(", date)
    if m:
        return f"{m[1]}-08-01", f"{m[1]}-08-31"
    m = re.match(r"early (\d{3})0s \(", date)
    if m:
        return f"{m[1]}0-01-01", f"{m[1]}4-12-31"
    return None


def sea_parts():
    for l in B["legs"]:
        for p in l["routes"][0]["travel"].get("parts") or []:
            if p["kind"] == "sea":
                yield l, p


class TheHandFileAgainstTheTableAndTheTexts(unittest.TestCase):
    def test_every_row_of_the_table_is_quoted_word_for_word_below_the_collectors_notes(self):
        self.assertEqual(len(ROWS), T["table_rows"])
        bad = [i for i, r in enumerate(ROWS, 1) if not t.quote_in(r["quote"], TEXT[row_key(r)])]
        self.assertEqual(bad, [])

    def test_every_quotation_of_the_hand_file_stands_in_its_text(self):
        found = list(hand_quotations(T))
        self.assertGreater(len(found), 90)
        self.assertEqual([(p, q[:60]) for p, q, k, _ in found if not t.quote_in(q, TEXT[k])], [])

    def test_every_row_is_used_once_as_a_stop_or_set_aside(self):
        used = [i for s in T["stops"] for i in s["rows"]]
        aside = {int(k) for k in T["rows_not_stops"]}
        self.assertEqual(sorted(set(range(1, len(ROWS) + 1)) - set(used) - aside), [])
        self.assertEqual(sorted(set(used) & aside), [])

    def test_grade_e_goes_with_charters_marked_forged_or_doubtful_and_with_the_group_kept_apart(self):
        apart = {i for g in T["groups"] if g.get("apart") for i in g["stops"]}
        for s in T["stops"]:
            e = s["grade"] == "E"
            self.assertEqual((all(map(spurious, rows_of(s))), any(map(spurious, rows_of(s))), s["id"] in apart), (e, e, e), s["id"])
            self.assertFalse(e and "proves" in s, s["id"])

    def test_grade_d_goes_with_davis_own_placings_unless_the_stop_says_itself_what_it_shows(self):
        for s in T["stops"]:
            if (s["grade"] == "D") != all(map(per_davis, rows_of(s))):
                self.assertIn("proves", s, s["id"])

    def test_a_feast_is_on_its_day_by_the_rule_of_the_old_calendar(self):
        import dias
        for s in T["stops"]:
            if s.get("feast"):
                y = int(s["lo"][:4]); em, ed = t.easter_julian(y)
                day = dias.day_no(y, em, ed) + (49 if s["feast"] == "pentecost" else 0)
                self.assertEqual(dias.iso(day), s["lo"], s["id"])
            elif s["how"] == "feast" and not s.get("why"):
                self.assertEqual(s["lo"][5:], "12-25", s["id"])

    def test_the_stops_are_in_an_order_their_days_allow(self):
        order = [i for g in T["groups"] if not g.get("apart") and not g.get("loose") for i in g["stops"]]
        self.assertEqual(sorted(i for g in T["groups"] for i in g["stops"]), sorted(STOP))
        for a, b in zip(order, order[1:]):
            self.assertLessEqual(STOP[a]["lo"], STOP[b].get("hi", STOP[b]["lo"]), f"{a} before {b}")

    def test_a_place_has_a_marker_unless_its_site_is_unknown(self):
        for pid, p in T["places"].items():
            self.assertEqual(p.get("site", "known") == "unknown", not (p.get("name") or p.get("c")), pid)

    def test_no_recorded_passage_by_sea_is_still_given_one_night(self):
        # the hours of his two timed crossings come from the marks of time kept in trail/sea.json, on both pages
        self.assertEqual([l["id"] for l in T["legs"] if l.get("by") == "sea" and "nights" in l["time"]], [])
        self.assertNotIn("night", T["sea"])
        legs = {x["leg"]: x["id"] for x in T["crossings"] if "leg" in x}
        self.assertEqual(sorted(k for k in SEA["william_times"] if k not in legs.values()), [])

    def test_a_note_on_the_scan_names_a_row_of_the_table(self):
        for k in T.get("scan_slips", {}):
            self.assertTrue(1 <= int(k) <= len(ROWS), k)
        self.assertGreater(len(T.get("scan_slips", {})), 10)


class TheBuiltTrail(unittest.TestCase):
    def test_the_builder_checks_before_it_writes(self):
        src = open(os.path.join(ROOT, "tools/montar_william.py"), encoding="utf-8").read()
        stop = src.index("sys.exit(1)")
        self.assertLess(stop, src.index("json.dump("))
        self.assertLess(stop, src.index("register(ROOT"))
        self.assertLess(stop, src.index("csv.writer("))

    def test_the_built_stops_are_those_of_the_hand_file(self):
        self.assertEqual(sorted(BUILT), sorted(STOP))
        for sid, s in STOP.items():
            self.assertEqual(BUILT[sid]["grade"], s["grade"], sid)

    def test_what_a_stop_shows_is_the_hand_files_when_it_gives_it(self):
        for sid, s in STOP.items():
            if "proves" in s:
                self.assertEqual(BUILT[sid]["proves"], s["proves"], sid)

    def test_no_stop_says_a_calendar_entry_is_missing_when_it_is_held(self):
        reg = open(os.path.join(ROOT, T["sources"]["reg"]["file"]), encoding="utf-8").read()
        for sid, s in STOP.items():
            for r in rows_of(s):
                for no in re.findall(r"Calendar,? (?:no\. )?(\d+ ?a?)", r["source"] + " " + r["quote"]) + re.findall(r"citing Regesta I nos?\. (\d+ ?a?)", r["source"]):
                    if f"=== Calendar no. {no.replace(' ', '')} ===" in reg:
                        self.assertNotIn("cannot be checked here", BUILT[sid]["proves"], f"{sid}: no. {no} is held")

    def test_a_quotation_from_a_row_with_a_slip_of_the_scan_says_so(self):
        for sid, s in STOP.items():
            if "quote" in s:
                continue
            for i in s["rows"]:
                if str(i) in T["scan_slips"]:
                    q = next(q for q in BUILT[sid]["quotes"] if q[0] == ROWS[i - 1]["quote"])
                    self.assertIn(T["scan_slips"][str(i)], q[2], f"{sid}, row {i}")

    def test_his_two_timed_crossings_are_reckoned_from_the_marks_kept_for_the_sea_page(self):
        timed = B["sea"]["timed"]
        self.assertEqual(sorted(x["crossing"] for x in timed), sorted(SEA["william_times"]))
        for x in timed:
            tm = SEA["william_times"][x["crossing"]][0]
            told = passagem.told_hours(tm)
            self.assertEqual((x["start"], x["end"], x["sun"], x["hours"]), (tm["start"], tm["end"], told["sun"], told["hours"]), x["crossing"])
            self.assertEqual(x["knots"], passagem.pace(x["nm"], x["hours"]), x["crossing"])
            self.assertEqual(x["middle"], passagem.middle(x["knots"]))
            self.assertEqual(x["hours_words"], passagem.hours_told(x["hours"]))

    def test_the_pace_taken_is_the_mean_of_the_middles_of_those_two(self):
        self.assertEqual(B["sea"]["knots"], passagem.mean_pace([x["knots"] for x in B["sea"]["timed"]]))
        self.assertIn(f"{B['sea']['knots']:g} knots", B["sea"]["knots_why"])
        for x in B["sea"]["timed"]:
            self.assertIn(f"{x['nm']:.1f} sea miles", B["sea"]["knots_why"])
            self.assertIn(x["hours_words"], B["sea"]["knots_why"])
            self.assertIn(x["knots_words"], B["sea"]["knots_why"])

    def test_nothing_reckons_a_crossing_as_one_night_from_sunset_to_sunrise(self):
        whole = json.dumps(B, ensure_ascii=False)
        for words in ("sunset to sunrise", "gives the crossing one night", "the sun was down for"):
            self.assertNotIn(words, whole)

    def test_a_way_over_the_water_is_as_long_as_its_line(self):
        n = 0
        for l, p in sea_parts():
            n += 1
            self.assertAlmostEqual(mar.nm(p["coords"]), p["nm"], delta=0.15, msg=l["id"])
            self.assertEqual(p["hours"], round(p["nm"] / B["sea"]["knots"], 2), l["id"])
        self.assertGreater(n, 8)

    def test_a_way_over_the_water_has_its_approaches_and_its_courses(self):
        for l, p in sea_parts():
            self.assertEqual(len(p["approach"]), 2, l["id"])
            self.assertEqual(p["courses"], mar.courses_words(mar.courses(p["coords"])), l["id"])

    def test_sea_miles_stand_to_one_decimal_beside_hours_and_pace(self):
        for l, p in sea_parts():
            tv = l["routes"][0]["travel"]
            self.assertIn(f"{p['nm']:.1f} sea miles", tv["text"], l["id"])
            self.assertIn(f"{p['nm']:.1f} sea miles", l["summary"], l["id"])

    def test_the_courses_told_line_by_line_add_up_to_the_way(self):
        for l, p in sea_parts():
            told = [int(m) for d in l["routes"][0]["travel"]["directions"] if d["ground"] == "sea" for m in re.findall(r"(\d+) sea miles", d["text"])]
            self.assertTrue(told, l["id"])
            self.assertLessEqual(abs(sum(told) - p["nm"]), 0.55, l["id"])          # they add up to the way as it is told to the nearest sea mile

    def test_the_hours_of_a_passage_read_the_same_in_its_summary_and_in_its_text(self):
        for l, p in sea_parts():
            words = mar.hours_text(p["hours"])
            self.assertIn(words, l["routes"][0]["travel"]["text"], l["id"])
            self.assertIn(words, l["summary"] if not l.get("assumed") else l["routes"][0]["travel"]["days_text"], l["id"])

    def test_a_label_in_the_middle_of_a_sentence_has_no_capital_article(self):
        self.assertEqual(sorted(set(re.findall(r"[a-z,;:] The (?:mouth|river|Isle) [a-z]+ [a-zA-Z]+", json.dumps(B, ensure_ascii=False)))), [])

    def test_a_passage_along_one_shore_is_not_called_a_crossing(self):
        for l in B["legs"]:
            if l["sea"] and not l.get("assumed") and BUILT[l["a"]]["cc"] == BUILT[l["b"]]["cc"]:
                self.assertNotIn("crossing", l["cls_text"], l["id"])
                self.assertIn("passage by sea", l["cls_text"], l["id"])

    def test_a_gap_told_in_round_months_or_years_is_not_told_as_a_limit(self):
        for l in B["legs"]:
            for words in (l["gap_text"], l["summary"], l["cls_text"]):
                self.assertIsNone(re.search(r"up to \d+ (month|year)", words), f"{l['id']}: {words}")
            self.assertTrue(l["gap_text"].startswith(passagem.gap_words(l["most_days"], B["days"]["close_days"])), l["id"])

    def test_the_directions_do_not_pass_the_journeys_own_ends(self):
        for l in B["legs"]:
            ends = {BUILT[l["a"]]["place"], BUILT[l["b"]]["place"]}
            for d in l["routes"][0]["travel"]["directions"]:
                m = re.search(r" past (.+?)(?: to [^.]*)?\.$", d["text"])
                names = set(re.split(r", | and ", m[1])) if m else set()
                self.assertEqual(names & ends, set(), f"{l['id']}: {d['text']}")

    def test_the_pairs_of_havens_are_told_with_the_time_they_were_ranked_by(self):
        n = 0
        for l in B["legs"]:
            if l["cls"] == 7:
                n += 1
                self.assertRegex(l["routes"][0]["travel"]["why_way"], r"\d+\.\d days in all\) takes the least time", l["id"])
        self.assertGreater(n, 5)

    def test_a_crossing_no_text_records_is_marked_so_and_counted_so(self):
        cs = {c["id"]: c for c in B["crossings"]["list"]}
        for x in T["crossings"]:
            self.assertEqual(cs[x["id"]]["recorded"], x.get("recorded", True), x["id"])
        not_recorded = sum(not c["recorded"] for c in cs.values())
        self.assertGreater(not_recorded, sum(x.get("recorded") is False for x in T["crossings"]))
        self.assertIn(f"{not_recorded} are not recorded at all", B["crossings"]["finding"])
        self.assertIn(f"at least {len(cs)} times", B["crossings"]["finding"])

    def test_a_crossing_drawn_has_the_sea_miles_of_its_way(self):
        legs = {l["id"]: l for l in B["legs"]}
        for c in B["crossings"]["list"]:
            if c["leg"]:
                p = next(p for p in legs[c["leg"]]["routes"][0]["travel"]["parts"] if p["kind"] == "sea")
                self.assertEqual((c["nm"], c["hours"]), (p["nm"], p["hours"]), c["id"])

    def test_the_method_counts_the_quotations_found(self):
        stops = next(m[1] for m in B["method"] if m[0] == "Stops.")
        self.assertRegex(stops, r"All \d+ quotations on this page were found word for word")
        self.assertIn("slips of the scan", stops)


class TheYearsAsDukeAndTheRecordsAddedFromTheWholeTexts(unittest.TestCase):
    def test_the_trail_begins_with_the_first_record_that_puts_the_duke_at_a_place(self):
        first = min(s["lo"] for s in B["stops"])
        self.assertLess(first, "1042")
        self.assertEqual(B["year_range"][0], int(first[:4]))
        self.assertEqual(B["days"]["first"], first)
        self.assertNotIn("1066 to 1087", B["title"])

    def test_a_year_that_rests_on_a_modern_historian_names_him_and_says_his_book_is_not_held(self):
        n = 0
        for s in T["stops"]:
            dates = [r["date"] for r in rows_of(s)]
            if all("Freeman, Norman Conquest" in d for d in dates):
                n += 1
                why = BUILT[s["id"]]["days_why"]
                self.assertEqual(s["how"], "dating", s["id"])
                self.assertIn("modern dating", BUILT[s["id"]]["how_text"], s["id"])
                self.assertIn("Freeman", why, s["id"])
                self.assertIn("not held", why, s["id"])
                self.assertNotIn("names no work", why, s["id"])
        self.assertGreater(n, 15)
        duke = next(m[1] for m in B["method"] if m[0] == "The years as duke.")
        self.assertIn("Freeman", duke)
        self.assertIn("not held", duke)
        self.assertNotIn("names no work", duke)

    def test_a_stop_dated_from_freeman_is_drawn_over_the_span_the_table_gives(self):
        n = 0
        for s in T["stops"]:
            dates = [r["date"] for r in rows_of(s)]
            if all("Freeman, Norman Conquest" in d for d in dates):
                spans = {table_span(d) for d in dates}
                self.assertEqual(len(spans), 1, s["id"])
                self.assertNotIn(None, spans, s["id"])
                n += 1
                self.assertEqual((BUILT[s["id"]]["lo"], BUILT[s["id"]]["hi"]), spans.pop(), s["id"])
        self.assertGreater(n, 15)

    def test_where_later_historians_date_it_differently_the_stop_says_so(self):
        n = 0
        for s in T["stops"]:
            if all("later historians date it differently" in r["date"] for r in rows_of(s)):
                n += 1
                self.assertIn("later historians date", BUILT[s["id"]]["days_why"], s["id"])
        self.assertGreater(n, 5)

    def test_about_a_year_or_a_year_with_a_query_is_drawn_as_that_year_and_the_year_on_either_side(self):
        n = 0
        for s in T["stops"]:
            dates = {r["date"] for r in rows_of(s)}
            m = len(dates) == 1 and re.match(r"(?:c\. (\d{4})|(\d{4})\?) \(", next(iter(dates)))
            if m:
                n += 1
                y = int(m[1] or m[2])
                self.assertEqual((BUILT[s["id"]]["lo"], BUILT[s["id"]]["hi"]), (f"{y - 1}-01-01", f"{y + 1}-12-31"), s["id"])
                self.assertIn("this page's allowance", BUILT[s["id"]]["days_why"], s["id"])
        self.assertGreater(n, 3)

    def test_the_built_file_tells_each_stop_with_the_date_and_place_the_table_gives_now(self):
        for s in B["stops"]:
            for i in s["rows"]:
                self.assertIn(ROWS[i - 1]["date"], s["date_note"], s["id"])
            self.assertEqual(s["printed_place"], ROWS[s["rows"][0] - 1]["place"], s["id"])

    def test_the_stops_of_the_duke_stand_in_the_order_of_the_years_the_table_now_gives(self):
        n = {k: s["n"] for k, s in BUILT.items()}
        chain = ["val-es-dunes", "brionne", "mouliherne", "domfront", "alencon", "domfront-taken", "ambrieres", "rouen-1049", "lyons", "england-1051", "eu-marriage", "rouen-marriage", "cotentin-1053", "arques",
                 "evreux-1054", "breteuil", "varaville", "le-mans-1063"]
        self.assertNotIn("rouen-1052", BUILT)
        self.assertIn("rouen-1049", BUILT)
        self.assertEqual(chain, sorted(chain, key=n.get))
        for g in B["groups"]:
            years = [int(BUILT[i]["hi"][:4]) for i in g["stops"]]
            for y in re.findall(r"\b1[01]\d\d\b", g["title"]):
                self.assertTrue(min(int(BUILT[i]["lo"][:4]) for i in g["stops"]) - 1 <= int(y) <= max(years) + 1, g["title"])
        self.assertTrue(any("1058" in g["title"] for g in B["groups"]))

    def test_the_truce_with_anjou_takes_its_year_from_the_margin_of_davis_and_stands_in_the_order_at_1078(self):
        s = BUILT["vallium"]
        self.assertIn("Davis's margin", ROWS[123]["date"])
        self.assertEqual((s["lo"], s["hi"], s["how"]), ("1078-01-01", "1078-12-31", "dating"))
        self.assertFalse(s["loose"])
        self.assertTrue(BUILT["caen-1077"]["n"] < s["n"] < BUILT["gerberoy"]["n"])
        for words in ("Davis", "margin", "square brackets", "takes it from there", "1081"):
            self.assertIn(words, s["days_why"])

    def test_the_castle_of_vallium_has_no_marker_while_the_table_calls_it_not_identified(self):
        s = BUILT["vallium"]
        for words in ("not identified", "OPEN QUESTION"):
            self.assertIn(words, ROWS[123]["place"])
        self.assertEqual(s["site"], "unknown")
        self.assertIsNone(s["c"])
        self.assertNotIn("Blanchelande", s["label"])
        for words in ("not identified", "open question", "no marker", "Davis", "La Flèche", "Freeman", "1081"):
            self.assertIn(words, s["site_text"])

    def test_what_orderic_tells_of_the_peace_is_not_told_as_the_story_of_the_truce(self):
        s, of_the_peace = BUILT["vallium"], lambda q: T["sources"][q[1]]["file"].endswith("peace_of_blanchelande_1078_forester1854.txt")
        from_orderic = [q for q in s["quotes"] if of_the_peace(q)]
        self.assertGreater(len(from_orderic), 1)
        self.assertTrue(any("Blanch-Land" in q[0] for q in from_orderic))
        for q in from_orderic:
            self.assertIn("the peace", q[2], q[0])
        answered = [w for w in s["why"] if any(of_the_peace(q) for q in w["quotes"])]
        self.assertGreater(len(answered), 1)
        for w in answered:
            self.assertIn("If the truce is the peace", w["text"], w["k"])
            self.assertIn("the peace", " ".join(q[2] for q in w["quotes"] if of_the_peace(q)), w["k"])
        unknown = next(w for w in s["why"] if w["k"] == "unknown")
        for words in ("one event", "open question"):
            self.assertIn(words, unknown["text"])

    def test_the_mark_of_a_row_entered_twice_is_not_told_as_what_was_done(self):
        self.assertIn("DUPLICATE", ROWS[40]["kind"])
        self.assertIn("DUPLICATE", ROWS[127]["kind"])
        for s in B["stops"]:
            self.assertNotIn("DUPLICATE", s["what"], s["id"])
        self.assertIn("marks", BUILT["salisbury-feb4"]["what"])
        self.assertIn("Wethenoc", BUILT["salisbury-feb4"]["what"])

    def test_a_note_on_the_scan_does_not_correct_a_page_the_table_gives_right(self):
        for k, v in T["scan_slips"].items():
            for p in re.findall(r"stand on p\. (\d+)", v):
                self.assertNotIn(f"p. {p})", ROWS[int(k) - 1]["source"], k)

    def test_a_record_with_no_marker_does_not_part_a_recorded_journey(self):
        tower, dover, wall = BUILT["broken-tower"], BUILT["dover"], BUILT["wallingford"]
        self.assertIsNone(tower["c"])
        self.assertTrue(dover["n"] < tower["n"] < wall["n"])
        self.assertIn(("dover", "wallingford"), {(l["a"], l["b"]) for l in B["legs"] if not l.get("assumed")})

    def test_a_record_dated_only_within_a_span_of_years_is_joined_by_no_line(self):
        loose = [i for g in T["groups"] if g.get("loose") for i in g["stops"]]
        self.assertTrue(loose)
        ends = {x for l in B["legs"] for x in (l["a"], l["b"])}
        for i in loose:
            self.assertTrue(BUILT[i]["loose"], i)
            self.assertIsNone(BUILT[i]["n"], i)
            self.assertNotIn(i, ends)
            self.assertGreater(BUILT[i]["days"], 366, i)
            self.assertIn(i, {x["stop"] for x in B["people"][0]["seen"]})
        self.assertEqual([s["id"] for s in B["stops"] if s.get("loose")], loose)

    def test_the_grant_at_salisbury_that_davis_enters_twice_is_one_stop(self):
        s = next(x for x in T["stops"] if 41 in x["rows"])
        self.assertEqual(s["rows"], [41, 128])
        for r in (ROWS[40], ROWS[127]):
            self.assertIn("St. Florent", r["archive_kept_by"])
            self.assertEqual(r["surviving_copy"], "Original in Archives of Maine-et-Loire")
        self.assertEqual((BUILT[s["id"]]["lo"], BUILT[s["id"]]["hi"]), ("1069-02-04", "1086-02-04"))
        self.assertIn("no. 46", BUILT[s["id"]]["days_why"])
        self.assertIn("no. 227", BUILT[s["id"]]["days_why"])

    def test_the_visit_of_1051_is_two_crossings_that_texts_record_and_neither_is_drawn(self):
        cs = {c["id"]: c for c in B["crossings"]["list"]}
        for k in ("x1051a", "x1051b"):
            self.assertTrue(cs[k]["recorded"], k)
            self.assertIsNone(cs[k]["leg"], k)
            self.assertTrue(cs[k]["undrawn"], k)
            self.assertTrue(cs[k]["quotes"], k)
        self.assertTrue(any("depart again" in q[0] for q in cs["x1051b"]["quotes"]))
        self.assertIn("between 1051 and 1087", B["crossings"]["finding"])
        self.assertIsNone(BUILT["england-1051"]["c"])

    def test_a_crossing_told_in_words_of_its_own_has_them_found_in_the_text(self):
        n = 0
        for x in T["crossings"]:
            for q in x.get("quotes_more", []):
                n += 1
                self.assertTrue(t.quote_in(q[0], TEXT[q[1]]), x["id"])
        self.assertGreater(n, 0)

    def test_names_listed_by_a_chronicle_are_not_called_a_list_of_daviss_calendar(self):
        lyons = BUILT["lyons"]
        with_him = next(w for w in lyons["why"] if w["k"] == "with")["text"]
        self.assertIn("Mauger", with_him)
        self.assertNotIn("Davis", with_him)
        seen = [x for p in B["people"] for x in p["seen"] if x.get("stop") == "lyons" and p["id"] != "william"]
        self.assertGreater(len(seen), 3)
        for x in seen:
            self.assertNotIn("Davis", x["what"])
            self.assertEqual(x["src"], "wj")
        self.assertFalse([p["name"] for p in B["people"] if "(" in p["name"]])

    def test_two_sons_named_in_one_breath_are_two_people(self):
        self.assertFalse([p["name"] for p in B["people"] if " and " in p["name"]])
        at = lambda pid: {x["stop"] for x in next(p for p in B["people"] if p["id"] == pid)["seen"]}
        self.assertIn("ala-chocha", at("henry"))
        self.assertIn("ala-chocha", at("william-rufus"))

    def test_a_man_spelt_two_ways_in_the_lists_is_one_person(self):
        names = [p["name"] for p in B["people"]]
        for a, b in (("Gosfrid Bp. of Coutances", "Geoffrey Bp. of Coutances"), ("Badoron", "Baderon brother of Wethenoc"), ("Ralph the monk of St. Florent", "Ralph monk of St. Florent"),
                     ("Hugo Bp. of Lisieux", "Hugh Bp. of Lisieux")):
            self.assertFalse(a in names and b in names, (a, b))
        self.assertFalse([n for n in names if n.startswith("Abp. ")])

    def test_every_row_is_told_with_its_place_in_its_text_and_not_with_the_whole_name_of_the_source(self):
        whole = {r["source"] for r in ROWS}
        for s in B["stops"]:
            for q in s["quotes"]:
                self.assertNotIn(q[2].split(";")[0], whole, s["id"])

    def test_the_recorded_journeys_of_the_duke_follow_the_order_of_the_trail(self):
        n = {s["id"]: s["n"] for s in B["stops"]}
        marked = [s["id"] for s in sorted((s for s in B["stops"] if s["n"] and s["c"]), key=lambda s: s["n"])]
        duke = [l for l in T["legs"] if BUILT[l["from"]]["hi"] < "1066"]
        self.assertGreater(len(duke), 7)
        for l in duke:
            self.assertEqual(marked.index(l["to"]) - marked.index(l["from"]), 1, l["id"])
            self.assertTrue(t.quote_in(l["time"]["says"], TEXT[l["time"]["src"]]), l["id"])

    def test_the_night_ride_to_alencon_is_checked_against_the_one_night_the_text_allows(self):
        l = next(x for x in B["legs"] if (x["a"], x["b"]) == ("domfront", "alencon"))
        tv = l["routes"][0]["travel"]
        self.assertEqual(l["time"]["nights"], 1)
        self.assertIn("The text allows 1 night.", tv["check"])
        self.assertIsNotNone(tv["fits"])

    def test_what_is_not_done_no_longer_says_his_life_before_1066_is_missing(self):
        text = next(m[1] for m in B["method"] if m[0] == "Not done.")
        self.assertNotIn("before 1066", text)
        self.assertIn("Guizot", text)
        self.assertNotIn("before 1066", B["scope"])

    def test_the_method_says_which_chapters_of_the_enlarged_gesta_are_later(self):
        text = " ".join(m[1] for m in B["method"])
        self.assertIn("William of Jumièges", text)
        self.assertIn("enlarged", text)

    def test_a_line_that_passes_over_a_record_with_no_marker_says_so(self):
        order = sorted((s for s in B["stops"] if s["n"] is not None), key=lambda s: s["n"])
        legs, seen = {(l["a"], l["b"]): l for l in B["legs"]}, []
        for i, s in enumerate(order):
            if s["c"] is not None:
                continue
            a = next((x for x in reversed(order[:i]) if x["c"] is not None), None)
            b = next((x for x in order[i + 1:] if x["c"] is not None), None)
            l = legs.get((a["id"], b["id"])) if a and b else None
            if l:
                seen.append(s["id"])
                self.assertIn(f"lies between the two in the order of the trail: {s['title']}.", l["cls_text"], l["id"])
        self.assertIn("england-1051", seen)
        self.assertIn("broken-tower", seen)
        for l in B["legs"]:
            self.assertEqual("with no marker lies between" in l["cls_text"], any(BUILT[i]["n"] is not None and BUILT[l["a"]]["n"] < BUILT[i]["n"] < BUILT[l["b"]]["n"] for i in seen), l["id"])

    def test_an_assumed_link_says_how_long_can_lie_between_its_records_and_not_how_long_did(self):
        wide = 0
        for l in B["legs"]:
            if l.get("assumed"):
                self.assertIn(" can lie between the two records", l["summary"], l["id"])
                a, b = BUILT[l["a"]], BUILT[l["b"]]
                wide += b["lo"] < a["hi"]
        self.assertGreater(wide, 8)

    def test_the_label_of_a_date_says_about_a_year_or_a_span_of_years_as_the_record_does(self):
        about = query = 0
        for s in B["stops"]:
            y0, y1 = int(s["lo"][:4]), int(s["hi"][:4])
            m = [re.match(r"c\. (\d{4}) \(", ROWS[i - 1]["date"]) for i in s["rows"]]
            q = [re.match(r"(\d{4})\? \(", ROWS[i - 1]["date"]) for i in s["rows"]]
            if all(m):
                about += 1
                self.assertEqual(s["label_date"], f"about {m[0][1]}", s["id"])
            elif all(q):
                query += 1
                self.assertEqual(s["label_date"], f"{q[0][1]}?", s["id"])
            elif y1 - y0 > 1:
                self.assertEqual(s["label_date"], f"{y0} to {y1}", s["id"])
        self.assertGreater(about, 0)
        self.assertGreater(query, 2)
        self.assertEqual(BUILT["salisbury-feb4"]["label_date"], "1069 to 1086")
        self.assertEqual(BUILT["domfront"]["label_date"], "1048 or 1049")
        self.assertEqual(BUILT["falaise"]["label_date"], "1040 to 1044")

    def test_two_lists_of_witnesses_at_one_stop_are_two_sentences(self):
        lists = [w["text"] for s in B["stops"] for w in s["why"] if "Another list:" in w["text"]]
        self.assertGreater(len(lists), 1)
        for text in lists:
            self.assertIsNone(re.search(r"[^.] Another list:", text), text)


if __name__ == "__main__":
    unittest.main()
