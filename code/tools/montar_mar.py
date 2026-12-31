"""Builds the page that sets the sea crossings of three ages side by side, from the hand-read file trail/sea.json.
Usage: python -I -X utf8 tools/montar_mar.py        (run tools/montar_william.py first: William's crossings are taken from his trail)
Reads:  trail/sea.json (havens, crossings, lengths, ships, shores: all read by hand from the pages it cites);
        trail/william.json and site/public/trail-william.json (William's havens and crossings, as his trail has them);
        gazetteer/GB-, FR-, BE-, JE- and GG-places.txt; the texts of the collection that the hand file quotes (read, never written)
Writes: site/public/sea.json
Prints: every check it makes (places found, quotations of held texts found word for word, each way over the water with its sea miles,
        the hours each text gives and the pace they need, each ancient figure of length against the way drawn).
Every check is made before the file is written. A mistake in a hand file is reported as a problem, not as a traceback; with any
problem nothing is written and the exit code is 1.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import eras, mar, passagem, viagem
import trilha as t

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load = lambda p: json.load(open(os.path.join(ROOT, p), encoding="utf-8"))
SEA = load("trail/sea.json")
WT, WB = load(SEA["william"]["trail"]), load(SEA["william"]["built"])
ERAS = {e["id"]: e for e in SEA["eras"]}
UNITS = SEA["units"]
problems, checked = [], 0
one = lambda x: f"{x:.1f}".rstrip("0").rstrip(".")
mid = passagem.mid          # a label in the middle of a sentence
r4 = lambda cs: [[round(v, 4) for v in c] for c in cs]

# ---- sources: the hand file's own, and William's under the keys his trail gives them -------------------------------------------
SRC = {k: dict(v, held=bool(v.get("file"))) for k, v in SEA["sources"].items()}
W_SHORT = SEA["william"].get("short", {})          # a short name of its own where his trail's would be that of another source of this page
for wk, k in SEA["william"]["sources"].items():
    v = WT["sources"][wk]
    SRC[k] = dict(short=W_SHORT.get(wk, v["short"]), title=f"{v['title']}, {v['imprint']}", kind=v["kind"], url=v["url"], file=v["file"], body=v.get("body"), held=True)
TEXT = {}          # each held text below the notes of whoever copied it, by the marks its source gives in its hand file
for k, v in SRC.items():
    if v["held"]:
        try:
            TEXT[k] = t.body(open(os.path.join(ROOT, v["file"]), encoding="utf-8").read(), **v["body"])
        except (KeyError, TypeError, ValueError) as e:
            problems.append(f"source {k}: its text could not be set apart from the collector's notes ({e!r})")
shorts = [v["short"] for v in SRC.values()]
for x in sorted({x for x in shorts if shorts.count(x) > 1}):
    problems.append(f"sources: two sources are both called {x!r} for short")
used_src = set()


def cite(k, what):
    if k not in SRC:
        problems.append(f"{what}: unknown source {k!r}")
    used_src.add(k)
    return k


def said(q, what):
    """A quotation as [words, source, where, held]. One from a text held here must stand in it word for word."""
    global checked
    words, k, where = q
    cite(k, what)
    held = bool(SRC.get(k, {}).get("held"))
    if k in TEXT:
        if t.quote_in(words, TEXT[k]):
            checked += 1
        else:
            problems.append(f"{what}: not found word for word in {SRC[k]['short']}: {words[:80]}")
    return [words, k, where, held]


# ---- places: the gazetteers of both shores, and the same map of land and sea that William's trail uses -------------------------
CCS, BOX = ("GB", "FR", "BE", "JE", "GG"), (-7.0, 47.0, 4.6, 57.3)
NAMES, POINTS = {}, []
for cc in CCS:
    NAMES[cc] = {}
    for l in open(f"{ROOT}/gazetteer/{cc}-places.txt", encoding="utf-8"):
        c = l.split("\t")
        lon, lat = float(c[5]), float(c[4])
        NAMES[cc].setdefault(c[1].lower(), []).append((int(c[0]), [round(lon, 5), round(lat, 5)], c[6]))
        if c[6] and c[6] in "PSALVR" and BOX[0] < lon < BOX[2] and BOX[1] < lat < BOX[3]:
            POINTS.append((lon, lat, c[6]))
SHORE = viagem.Land([(x, y) for x, y, cls in POINTS if cls in "PA"], reach=3.0)
WATER = mar.Water(SHORE, cell=2.0, lat=50.5)

SITE_WORDS = WT["sites"]
HAVEN = {}
print("HAVENS")
for hid, h in SEA["havens"].items():
    if h.get("from_william") and h["from_william"] not in WT["places"]:
        problems.append(f"haven {hid}: William's trail has no place {h['from_william']!r}"); continue
    p = dict(WT["places"][h["from_william"]]) if h.get("from_william") else h
    near = sorted((cls != "P", t.miles([p["near"], pt]), gid, pt) for gid, pt, cls in NAMES[p["cc"]].get(p["name"].lower(), []) if t.miles([p["near"], pt]) <= 3)
    if not near:
        problems.append(f"haven {hid}: {p['name']!r} is not in the gazetteer of {p['cc']} within 3 miles of the point given"); continue
    label, site = p.get("label") or p["name"], p.get("site", "known")
    if site not in SITE_WORDS:
        problems.append(f"haven {hid}: unknown site status {site!r}"); continue
    ages = {}
    for era, a in h["in"].items():
        if era not in ERAS:
            problems.append(f"haven {hid}: unknown age {era!r}")
        ages[era] = dict(name=a["as"], on_map=a.get("map"), text=a["text"], proposed=bool(a.get("proposed")), src=[cite(k, f"haven {hid}") for k in a["src"]], crossings=[])
    HAVEN[hid] = dict(id=hid, label=label, name=p["name"], cc=p["cc"], gid=near[0][2], c=near[0][3], site=site, site_word=SITE_WORDS[site][0],
                      site_text=p.get("site_text") or (f"The marker stands at {p['name']}." if p["name"] in label or label in p["name"] else f"The marker stands at {p['name']}, for {mid(label)}."),
                      ages=ages, helper=bool(h.get("helper")), sea_from=h.get("sea_from"), of_william=bool(h.get("from_william")))
    print(f"  {hid:12} {p['cc']} {site:9} {near[0][3][0]:8.4f}, {near[0][3][1]:7.4f}  {p['name']}  (GeoNames {near[0][2]})")
W_PLACE = {(p.get("label") or p.get("name")): pid for pid, p in WT["places"].items()}          # a label of his trail -> the id of its place there
W_HAVEN = {h["from_william"]: hid for hid, h in SEA["havens"].items() if h.get("from_william") and hid in HAVEN}          # a place of his trail -> the haven of this page taken from it

# ---- ways over the water: one rule for every age ------------------------------------------------------------------------------
WAYS = {}


def way(a, b, along=False):
    """The way drawn over the water between two havens (either order gives the same miles), worked out once.
    A hop along one coast is too short for a grid of 2 sea miles whose shore is drawn too far out: it is a straight line."""
    if along and (a, b) not in WAYS:
        cs = [HAVEN[a]["c"], HAVEN[b]["c"]]
        WAYS[(a, b)] = dict(a=a, b=b, coords=cs, nm=round(mar.nm(cs), 1), straight=True, courses="",
                            notes=["A straight line from marker to marker along the coast: the map of land and sea used here is too coarse to work out a way so short."])
    if (b, a) in WAYS:
        w = WAYS[(b, a)]
        return dict(w, coords=w["coords"][::-1], a=a, b=b)
    if (a, b) not in WAYS:
        pa, pb = (HAVEN[HAVEN[x]["sea_from"] or x] for x in (a, b))
        used = None
        for approach in (15.0, 30.0):
            try:
                r = WATER.route(pa["c"], pb["c"], approach=approach); used = approach; break
            except ValueError:
                continue
        if not used:
            problems.append(f"no way over the water could be drawn from {a} to {b}")
            WAYS[(a, b)] = dict(a=a, b=b, coords=[pa["c"], pb["c"]], nm=round(mar.nm([pa["c"], pb["c"]]), 1), straight=True, notes=["No way over the water could be worked out; a straight line is shown."], courses="")
            return WAYS[(a, b)]
        notes = []
        for x, p, d in ((a, pa, r["approach"][0]), (b, pb, r["approach"][1])):
            if HAVEN[x]["sea_from"]:
                notes.append(f"For {HAVEN[x]['label']} the sea miles are counted from {mid(p['label'])}; the river above it is not drawn.")
            if passagem.approach_note(d, p["label"]):
                notes.append(passagem.approach_note(d, p["label"]))
        if used > 15:
            notes.append("Open water lies more than 15 sea miles from one of the markers on the map of land and sea used here, which cannot see the narrow waters behind an island or up an estuary.")
        WAYS[(a, b)] = dict(a=a, b=b, coords=r4(r["coords"]), nm=round(r["nm"], 1), straight=False, notes=notes, courses=mar.courses_words(mar.courses(r["coords"])))
    return WAYS[(a, b)]


def timed(tm, lines, what):
    """A span of hours from a text's marks of time, and the pace it needs over each way drawn: reckoned by tools/passagem.py, as
    William's trail reckons his own. None, with a problem reported, when the marks cannot be reckoned."""
    try:
        for k in (tm["start"], tm["end"]):
            if not passagem.mark_words(k):
                raise ValueError(f"no words for the mark of time {k!r}")
        told = passagem.told_hours(tm)
        pick = [l for l in lines if not tm.get("pair") or [l["a"], l["b"]] == tm["pair"]]
        if not pick or any(not (l["a"] and l["b"]) for l in pick):
            raise ValueError("the hours are given for a pair of havens that is not drawn")
        over = [dict(a=l["a"], b=l["b"], nm=l["nm"], knots=passagem.pace(l["nm"], told["hours"])) for l in pick]
    except (KeyError, ValueError) as e:
        problems.append(f"{what}: {e}")
        return None
    span = [min(o["knots"][0] for o in over), None if any(o["knots"][1] is None for o in over) else max(o["knots"][1] for o in over)]          # no fastest pace when the hours may be none at all
    ends = lambda o: [mid(HAVEN[x]["label"]) for x in ((o["b"], o["a"]) if tm.get("back") else (o["a"], o["b"]))]
    text = (passagem.span_words(tm, told) + ". " + ("Over the way drawn, " if len(over) == 1 else "Over the ways drawn, ")
            + "; ".join(f"{one(o['nm'])} sea miles from {ends(o)[0]} to {ends(o)[1]} needs {eras.knots_words(o['knots'])}" for o in over) + ".")
    return dict(label=tm["label"], start=tm["start"], end=tm["end"], sun=told["sun"], hours=told["hours"], hours_words=passagem.hours_told(told["hours"]), over=over, knots=span,
                knots_words=eras.knots_words(span), text=text, day_why=tm["day_why"], day_src=cite(tm["day_src"], what), back=bool(tm.get("back")), says=[said(q, what) for q in tm.get("says", [])])


timed_all = lambda tms, lines, what: [x for x in (timed(tm, lines, what) for tm in tms) if x]


# ---- crossings ------------------------------------------------------------------------------------------------------------------
LENGTH = {l["id"]: l for l in SEA["lengths"]}
RANK = {"both": "Both havens are named by the text.", "proposed": "The text names no haven that can be put on the map; the havens drawn are proposals.", "one": "One haven is named.", "none": "No haven is named."}
crossings = []
print("\nCROSSINGS")
for c in SEA["crossings"]:
    cid, what = c["id"], f"crossing {c['id']}"
    if c["era"] not in ERAS or c["rank"] not in RANK:
        problems.append(f"{what}: unknown age or rank"); continue
    strangers = [x for x in [*c["from"], *c["to"], *c.get("then", [])] if x not in HAVEN]
    if strangers:
        problems.append(f"{what}: unknown haven {', '.join(map(repr, strangers))}"); continue
    n = (bool(c["from"]), bool(c["to"]))
    if {"both": n != (True, True), "proposed": n != (True, True), "one": sum(n) != 1, "none": any(n)}[c["rank"]]:
        problems.append(f"{what}: the rank {c['rank']!r} does not agree with the havens given")
    pairs = [(a, b) for a in c["from"] for b in c["to"]]
    solid = c["rank"] == "both" and len(pairs) == 1
    lines = [dict(way(a, b), kind="recorded" if solid else "proposed") for a, b in pairs]
    if c.get("then"):
        lines.append(dict(way(*c["then"], along=True), kind="proposed", along=True))
    for l in lines:
        l["label"] = f"{HAVEN[l['a']]['label']} to {mid(HAVEN[l['b']]['label'])}"
    for x in {*c["from"], *c["to"], *c.get("then", [])} & set(HAVEN):
        if c["era"] not in HAVEN[x]["ages"]:
            problems.append(f"{what}: haven {x} has no entry for the age {c['era']}")
        else:
            HAVEN[x]["ages"][c["era"]]["crossings"].append(cid)
    by = {k: v for k, v in c.get("by", {}).items()}
    for k in by:
        if k not in [*c["from"], *c["to"], *c.get("then", [])]:
            problems.append(f"{what}: a proposal is given for {k!r}, which is not one of its havens")
    crossings.append(dict(id=cid, era=c["era"], year=c["year"], when=c["when"], title=c["title"], who=c["who"], rank=c["rank"], rank_text=RANK[c["rank"]], a=c["from"], b=c["to"], then=c.get("then", []),
                          from_says=c["from_says"], to_says=c["to_says"], by=by, text=c["text"], says=[said(q, what) for q in c["says"]], src=[cite(k, what) for k in c.get("src", [])],
                          times=timed_all(c["times"], [l for l in lines if not l.get("along")], what), lengths=c["lengths"], unknown=c["unknown"], lines=lines, page="", not_in_trail=bool(c.get("not_in_trail"))))

# William's crossings, as his trail has them. A line is one of three kinds: "recorded" when a text names both havens; "assumed" when
# his trail chose the pair of havens by the least time; "onward" when a text records the journey by sea and one end of it is the
# place his trail next (or last) has him, which no text names as a haven.
W_SRC = SEA["william"]["sources"]
w_leg = {l["id"]: l for l in WB["legs"]}
haven_of = lambda label: W_HAVEN.get(W_PLACE.get(label))          # the haven of this page that stands at a place of his trail, by its label there
bare = lambda s: s.replace(", haven not named", "")
cap = lambda s: s[0].upper() + s[1:]
for wc in WB["crossings"]["list"]:
    what = f"William's crossing {wc['id']}"
    rank = "both" if wc["havens"].startswith("both") else "none" if wc["havens"].startswith("none") else "one"
    told = [("not named" not in x) for x in (wc["a"], wc["b"])]
    if sum(told) != {"both": 2, "one": 1, "none": 0}[rank]:
        problems.append(f"{what}: his trail says of its havens {wc['havens']!r}, which does not agree with its ends ({wc['a']}; {wc['b']})")
    lines, ab, kind = [], [None, None], None
    leg = w_leg.get(wc["leg"]) if wc["leg"] else None
    if wc["leg"]:
        part = next((p for p in leg["routes"][0]["travel"].get("parts", []) if p["kind"] == "sea"), None) if leg else None
        ab = [haven_of(x) for x in wc["drawn"] or [None, None]]
        kind = "assumed" if leg and leg.get("assumed") else "recorded" if rank == "both" else "onward"
        if not part:
            problems.append(f"{what}: its way over the water could not be taken from his trail")
        elif kind != "onward" and None in ab:
            problems.append(f"{what}: an end of its way is not a haven of this page ({wc['drawn']})")
        elif any(x and "norman" not in HAVEN[x]["ages"] for x in ab):
            problems.append(f"{what}: a haven it is drawn to has no entry for the Norman age ({wc['drawn']})")
        elif any(t and not x for t, x in zip(told, ab)):
            problems.append(f"{what}: a haven his trail names is not a haven of this page ({wc['drawn']})")
        else:
            notes = [n for n in (passagem.approach_note(d, label) for d, label in zip(part["approach"], wc["drawn"])) if n]
            lines = [dict(a=ab[0], b=ab[1], coords=r4(part["coords"]), nm=part["nm"], straight=False, notes=notes, courses=part["courses"], kind=kind, label=f"{wc['drawn'][0]} to {mid(wc['drawn'][1])}")]
    named = [x for x, t_ in zip(ab, told) if x and t_] if lines else []
    for x in named:
        HAVEN[x]["ages"]["norman"]["crossings"].append(wc["id"])
    text = ("The text records the crossing." if wc["recorded"] else "No text records this crossing: his trail infers it from a record on one shore followed by a record on the other." if lines else "No text records this crossing.") + (
        f" The wind: {wc['wind']}." if wc["wind"] else "") + (" " + wc["undrawn"] if wc["undrawn"] else "")
    if lines and kind == "assumed":          # his trail chose what is not named: the haven or the pair that gives the least time for the whole journey between the two records
        text += (" No haven is named: the pair drawn is the pair" if rank == "none" else f" The haven he {('left', 'came to')[told.index(False)]} is not named: the one drawn is the haven") + (
            ", among those his texts name, that gives the least time for the journey between his two records. It is an assumption, not a proposal anyone has made.")
    if lines and kind == "onward":
        for i in (0, 1):
            if not told[i]:
                text += (f" No text names the haven he {('left', 'came to')[i]}. The line is drawn {('from', 'to')[i]} {mid(wc['drawn'][i])}, where his trail {('last', 'next')[i]} has him: "
                         "that end of it is a place of his record, not a haven.")
    crossings.append(dict(id=wc["id"], era="norman", year=wc["year"] + (0.5 if wc["id"].endswith("b") else 0), when=wc["when"], title=f"{cap(bare(wc['a']))} to {bare(wc['b'])}", who="William", rank=rank, rank_text=RANK[rank],
                          a=[ab[0]] if lines and ab[0] else [], b=[ab[1]] if lines and ab[1] else [], then=[], from_says=cap(wc["a"]) + ".", to_says=cap(wc["b"]) + ".", by={}, text=text,
                          says=[said([q[0], W_SRC[q[1]], q[2]], what) if q[1] in W_SRC else problems.append(f"{what}: the hand file gives no key for his source {q[1]!r}") or q for q in wc["quotes"]], src=[],
                          times=timed_all(SEA["william_times"].get(wc["id"], []), lines, what),
                          lengths=[k for k, l in LENGTH.items() if lines and {lines[0]["a"], lines[0]["b"]} in [set(p) for p in l["pairs"]]], unknown="", lines=lines, page=SEA["william"]["page"], leg=wc["leg"],
                          not_in_trail=False, recorded=wc["recorded"]))
for k in SEA["william_times"]:
    if k not in {c["id"] for c in crossings}:
        problems.append(f"hours are given for {k!r}, which is not one of William's crossings")
crossings.sort(key=lambda c: c["year"])
for c in crossings:
    print(f"  {c['id']:15} {c['era']:7} {c['rank']:8} " + ("; ".join(f"{l['label']} {l['nm']} nm ({l['kind']})" for l in c["lines"]) or "no line"))
    for tm in c["times"]:
        print(f"      {tm['label']}: {tm['hours_words']}, {tm['knots_words']}")

# ---- what the texts say the sea measures, set against the ways drawn ------------------------------------------------------------
lengths = []
print("\nLENGTHS")
UNIT_WORDS = {"roman miles": "Roman miles", "stadia": "stadia", "miles": "miles", "sea miles": "sea miles"}
for l in SEA["lengths"]:
    if l["unit"] not in UNIT_WORDS:
        problems.append(f"length {l['id']}: unknown measure {l['unit']!r}"); continue
    nm = eras.to_nm(l["n"], l["unit"], UNITS)
    rows = []
    for a, b in l["pairs"]:
        if a not in HAVEN or b not in HAVEN:
            problems.append(f"length {l['id']}: unknown haven in {a}, {b}"); continue
        wc = next((x for c in crossings for x in c["lines"] if {x["a"], x["b"]} == {a, b}), None)
        w = wc or way(a, b)
        verdict, share = eras.against(nm, w["nm"])
        rows.append(dict(a=a, b=b, label=f"{HAVEN[a]['label']} to {mid(HAVEN[b]['label'])}", nm=w["nm"], verdict=verdict, share=share, coords=w["coords"]))
    unit = UNIT_WORDS[l["unit"]]
    lengths.append(dict(id=l["id"], n=l["n"], unit=unit, what=l["what"], says=said([l["says"], l["src"], l["where"]], f"length {l['id']}") if l["says"] else None, src=cite(l["src"], f"length {l['id']}"), where=l["where"],
                        nm=round(nm, 1), note=l["note"], against=rows, fits=[r["label"] for r in rows if r["verdict"] == "agrees"]))
    print(f"  {l['id']:12} {l['n']} {unit} = {nm:.1f} nm: " + "; ".join(f"{r['label']} {r['nm']} ({r['verdict']}, {r['share']})" for r in rows))
for c in crossings:
    for k in c["lengths"]:
        if k not in LENGTH:
            problems.append(f"crossing {c['id']}: unknown figure of length {k!r}")

# ---- pace: what the texts' own hours need, and what copies of old ships have done ----------------------------------------------
# A pace worked out here cites the text its marks of time are quoted from, and beside it, where it is another, the page the day is taken from.
pace = []
for c in crossings:
    for tm in c["times"]:
        marks = tm["says"][0][1] if tm["says"] else tm["day_src"]
        pace.append(dict(era=c["era"], who=f"{c['title']}, {c['when']}", what=tm["label"], figure=tm["knots_words"], basis=tm["text"], src=marks, src2=tm["day_src"] if tm["day_src"] != marks else None,
                         src2_for="for the day" if tm["day_src"] != marks else "", worked_out=True, crossing=c["id"]))
pace += [dict(era=p["era"], who=p["who"], what=p["what"], figure=p["figure"], basis=p["basis"], src=cite(p["src"], "pace"), src2=cite(p["src2"], "pace") if p.get("src2") else None, src2_for="", worked_out=False, crossing=None)
         for p in SEA["pace"]]
fleets = [dict(era=f["era"], year=f["year"], who=f["who"], ships=f["ships"], carried=f["carried"], src=[cite(k, "fleets") for k in f["src"]], says=said(f["says"], "fleets") if f.get("says") else None) for f in SEA["fleets"]]
coast = [dict(c, src=[cite(k, f"coast {c['id']}") for k in c["src"]]) for c in SEA["coast"]]
for c in coast:
    if any(e not in ERAS for e in c["eras"]):
        problems.append(f"coast {c['id']}: unknown age")

# ---- each age in a sentence, and the ages side by side ------------------------------------------------------------------------
eras_out, spans = [], {}
def listed(xs):
    """Names or figures in a row: a, b and c. Where a name has a comma of its own the row is set off by semicolons."""
    if any("," in x for x in xs) and len(xs) > 2:
        return "; ".join(xs[:-1]) + "; and " + xs[-1]
    return " and ".join(filter(None, [", ".join(xs[:-1]), xs[-1]])) if xs else ""


for e in SEA["eras"]:
    cs = [c for c in crossings if c["era"] == e["id"]]
    hs = [h for h in HAVEN.values() if e["id"] in h["ages"] and not h["helper"]]
    across = lambda c: [l for l in c["lines"] if not l.get("along")]
    both = [c for c in cs if c["rank"] == "both"]
    sure = [l for c in both for l in across(c) if l["kind"] == "recorded"]          # a way between two havens that a text names and whose places are agreed
    argued = [c for c in both if any(l["kind"] != "recorded" for l in across(c))]          # both havens named, and the place of one of them argued: more than one way
    sure_nm, argued_nm = sorted({l["nm"] for l in sure}), sorted({l["nm"] for c in argued for l in across(c)})
    drawn = sorted({l["nm"] for c in cs for l in across(c)})
    ks = [tm["knots"] for c in cs for tm in c["times"]]
    lo, hi, open_end = [k[0] for k in ks], [k[1] for k in ks if k[1] is not None], any(k[1] is None for k in ks)
    spans[e["id"]] = dict(sure=sure, drawn=drawn, lines=[(c, l) for c in cs for l in across(c)])
    ranks = {r: sum(c["rank"] == r for c in cs) for r in RANK}
    finding = (f"{len(cs)} crossings are listed for this age and {len(hs)} havens. The texts name both havens for {ranks['both']}"
               + (f", one haven for {ranks['one']}" if ranks["one"] else "") + (f", none for {ranks['none']}" if ranks["none"] else "")
               + (f"; for {ranks['proposed']} the havens drawn are modern proposals" if ranks["proposed"] else "") + ". "
               + (f"The ways drawn between named havens measure {listed([one(x) for x in sure_nm])} sea miles. " if len(sure_nm) > 1 else f"The one way drawn between two named havens measures {one(sure_nm[0])} sea miles. " if sure_nm else "")
               + (f"For {len(argued)} of the {ranks['both']} the place of a named haven is itself argued, so more than one way is drawn: {listed([one(x) for x in argued_nm])} sea miles. " if argued else "")
               + (f"Where a text gives marks of time, they need {one(min(lo + hi))} to {one(max(lo + hi))} knots over the ways drawn" + (", or more where the hours told may be none at all." if open_end else ".") if ks
                  else "No text of this age gives the hours of a crossing."))
    eras_out.append(dict(id=e["id"], title=e["title"], years=e["years"], colour=e["colour"], text=e["text"], finding=finding, crossings=len(cs), havens=len(hs)))
    print(f"\n{e['title'].upper()}\n  {finding}")
# The ages side by side. The names are those of the lines themselves, so that the sentence cannot say what the page does not draw.
ferry = sorted({(l["label"], l["nm"]) for l in spans["roman"]["sure"]})
no = sorted({l["nm"] for l in spans["norman"]["sure"]})
early = spans["early"]["lines"]
early_from = list(dict.fromkeys(mid(HAVEN[l["a"]]["label"]) for c, l in early))
finding = ""
if len(ferry) != 1:
    problems.append(f"the ages could not be set side by side: the Roman age should have one way between two named havens, and has {len(ferry)}")
elif len(no) != 2:
    problems.append(f"the ages could not be set side by side: William should have two ways with both havens named, and has {len(no)}")
elif not early:
    problems.append("the ages could not be set side by side: no way is drawn for the age between")
else:
    finding = (f"Measured by one rule, the Roman ferry from {ferry[0][0]} is {one(ferry[0][1])} sea miles and the two crossings of William for which both havens are named are {one(no[0])} and {one(no[1])}: "
               f"about {one(round(no[0] / ferry[0][1], 1))} times as far. Between them the crossings drawn are from {listed(early_from)}, and run from {one(spans['early']['drawn'][0])} to {one(spans['early']['drawn'][-1])} sea miles as drawn. "
               "No text of any of the three ages gives a speed; where a text gives marks of time, the pace they need is worked out here and set beside what copies of old ships have done.")

for h in HAVEN.values():
    if not h["ages"] and not h["helper"]:
        problems.append(f"haven {h['id']}: it is used in no age")
unused = sorted(k for k in set(SRC) - used_src if not k.startswith("w-"))
havens = [dict({k: v for k, v in h.items() if k not in ("helper", "sea_from", "gid")}, eras=[e["id"] for e in SEA["eras"] if e["id"] in h["ages"]]) for h in HAVEN.values() if not h["helper"]]
box = [c for h in havens for c in [h["c"]]]
out = dict(title=SEA["title"], scope=SEA["scope"], finding=finding, units_note=UNITS["note"], hours_note=SEA["hours_note"], model_note=SEA["model_note"], method=SEA["method"], eras=eras_out, havens=havens, crossings=crossings,
           lengths=lengths, pace=pace, fleets=fleets, coast=coast, sources={k: {x: v[x] for x in ("short", "title", "kind", "url", "held")} for k, v in SRC.items() if k in used_src},
           william=dict(page=SEA["william"]["page"], knots=WB["sea"]["knots"], knots_why=WB["sea"]["knots_why"]), site_words=SITE_WORDS,
           bbox=[min(c[0] for c in box), min(c[1] for c in box), max(c[0] for c in box), max(c[1] for c in box)])
print(f"\nCHECKS\n  {len(havens)} havens, {len(crossings)} crossings, {sum(len(c['lines']) for c in crossings)} ways drawn, {len(lengths)} figures of length, {len(pace)} rows of pace, {len(used_src)} sources cited"
      f" ({sum(SRC[k]['held'] for k in used_src)} held in the collection). {checked} quotations from held texts checked word for word." + (f" Sources in the hand file that nothing cites: {', '.join(unused)}." if unused else ""))
if problems:
    print("\nPROBLEMS\n  " + "\n  ".join(problems))
    sys.exit(1)
json.dump(out, open(f"{ROOT}/site/public/sea.json", "w", encoding="utf-8", newline="\n"), ensure_ascii=False, separators=(",", ":"))
print(f"  No problems found. Wrote site/public/sea.json ({os.path.getsize(f'{ROOT}/site/public/sea.json') // 1024} KB).")
