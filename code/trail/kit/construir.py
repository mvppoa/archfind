"""Builds the trail of one person for the site from the hand files of trail/<id>/ (read and checked by leitor.py).
Usage: python -X utf8 -B trail/kit/construir.py ID OUTFOLDER        (site/public to put it on the site; any other folder for a trial)
Reads:  trail/<id>/pessoa.py, vida.txt, seal.txt, places.txt, roads.txt, people.txt, sources.txt; gazetteer/GB-, FR-, BE-places.txt;
        trail/alfred-travel.json (forests, marshes and moors); site/public/roman-roads-channel.geojson
Writes: trail-<id>.json, the roads file named in pessoa.py, export/<id>.csv, export/<id>.geojson and, when OUTFOLDER is site/public,
        the person's line in trails.json. With any problem it writes nothing. The rules are those of trail/richard-iii/build.py."""
import atexit, csv, hashlib, json, os, pickle, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import leitor
from leitor import ROOT
import dias, mar, portos, trilhos, viagem, vias
from trilha import miles
from montagem import feature, register
from mundo import of

ID = sys.argv[1]; OUT = os.path.abspath(sys.argv[2]); K = leitor.Life(ID); C = K.cfg; PLACES, PEOPLE, SOURCES = K.places, K.people, K.sources; HE = C["name"]; TIME = K.time; MODERN = C.get("calendar") == "gregorian"; her = lambda s: of(s, C.get("sex", "m"))
problems = K.problems()
if problems: sys.exit("\n".join(["PROBLEMS, nothing written:"] + problems))
K._text.clear()          # the books are checked; the rolls alone take a gigabyte
one = lambda x: f"{x:.1f}"
s_ = lambda n, w: f"{n} {w}" + ("" if n == 1 else "s")
said_n = lambda n, w: ("one two three four five six seven eight nine ten".split()[n - 1] if n < 11 else str(n)) + " " + (w.split("/")[n != 1] if "/" in w else w + "s" * (n != 1))          # "meeting of his council/meetings of his council" where an s at the end will not do
up = lambda s: s[:1].upper() + s[1:]

# ---- the stops: what is told, and the stays shown by dated letters ----
STOPS = [dict(s, quotes=s["q"], who=s["people"], kind="told") for s in K.vida]; SEAL = C.get("seal"); RUNS = []
if SEAL:
    gone = [(TIME.span(a)[0], TIME.span(b)[1]) for a, b in SEAL.get("abroad", [])]          # while he was over the sea, letters given at home show only where the office was
    stayed = [x for x in K.seal if PLACES[x["place"]]["cc"] == "GB" and any(a <= x["d"] <= b for a, b in gone)]; K.seal = [x for x in K.seal if x not in stayed]
    def about(quotes):
        """What the letters of a stay speak of, sorted by key words (pessoa.py)."""
        found = [w for r, w in SEAL["about"] if any(re.search(r, SEAL["body"](q).lower()) for q in quotes)]; return found[:3]
    list_of = lambda xs: xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]
    RUNS = K.runs(STOPS, SEAL["gap"], SEAL["seat"], SEAL["seat_gap"]); TOLD = sorted((s["lo"], s["group"]) for s in STOPS)
    group_of = lambda d: next(g for g, to in SEAL["groups"] if d <= TIME.span(to)[1]) if SEAL["groups"] else next((g for lo, g in reversed(TOLD) if lo <= d), TOLD[0][1])          # without a list of its own, a letter belongs to the chapter being told
    for r in RUNS:
        n = {}          # several volumes of one series count as one kind
        for k, w in SEAL["kinds"].items(): w = (w, SEAL["under"].get(k, "")); n[w] = n.get(w, 0) + sum(k == "all" or q[1] == k for q in r["quotes"])
        words = " and ".join(said_n(v, w) + under for (w, under), v in n.items() if v); seat = r["place"] in SEAL["seat"]
        host = next((s for s in STOPS if s["kind"] == "told" and s["place"] == r["place"] and s["lo"] - 1 <= r["lo"] and r["hi"] <= s["hi"] + 1), None)
        few = r["quotes"][:SEAL["show"]]; more = "" if len(few) == len(r["quotes"]) else f" The first {len(few)} are shown here."
        if host:
            host["quotes"] = host["quotes"] + few; host["what"] += f" {up(words)} {'was' if len(r['quotes']) == 1 else 'were'} given here in these days.{more}" if not SEAL.get("says") else " " + SEAL["says"].format(n=words) + more; continue
        label = PLACES[r["place"]]["label"]; topics = about(r["quotes"]); word = SEAL["title"][seat] + (f": {list_of(topics[:2])}" if topics else "")
        STOPS.append(dict(id="d" + r["date"] + ("" if not any(s["id"] == "d" + r["date"] for s in STOPS) else "-" + r["place"]), place=r["place"], lo=r["lo"], hi=r["hi"], party="court", grade="D" if seat else "B", battle=0, title=f"{label}: {word}", group=group_of(r["lo"]), kind="dated", who=[], quotes=few,
                          what=(SEAL["says"].format(n=words) if SEAL.get("says") else f"{up(words)} {'was' if len(r['quotes']) == 1 else 'were'} given here{' this day' if r['lo'] == r['hi'] else ''}.") + (f" By the words in them they speak of {list_of(topics)}." if topics else "") + more, limits=SEAL["limits"][seat], proves=SEAL["proves"][seat]))
if C.get("trains"):          # from that day a ruler who went by carriage goes by railway, where a line was open
    for s in STOPS:
        if s["party"] == "court" and s["lo"] >= TIME.span(C["trains"])[0]: s["party"] = "train"
STOPS.sort(key=lambda s: (s["lo"], s["hi"], s["kind"])); by_id = {s["id"]: s for s in STOPS}
if len(by_id) < len(STOPS): sys.exit("the same name is used for two stops: " + ", ".join(sorted({s["id"] for s in STOPS if sum(x["id"] == s["id"] for x in STOPS) > 1})))

# ---- the ground ----
PT = []; SOUTH, NORTH, EAST = C.get("ground", (48.5, 57.3, 4.6))          # how far the ground of the gazetteer is laid out: a life that goes to Gascony or beyond the Tay asks for more
for cc in ("GB", "FR", "BE"):
    for l in open(f"{ROOT}/gazetteer/{cc}-places.txt", encoding="utf-8"):
        c = l.split("\t"); x, y = float(c[5]), float(c[4])
        if c[6] and c[6] in "PSALVR" and -7 < x < EAST and SOUTH < y < NORTH: PT.append((x, y, c[6], c[1], int(c[14] or 0)))
SHORE = [(x, y) for x, y, c, *_ in PT if c in "PA"]          # what tells land from sea for the ships; a trail with a passage from Ireland adds its places
for cc in C.get("shores", []):
    for l in open(f"{ROOT}/gazetteer/{cc}-places.txt", encoding="utf-8"):
        c = l.split("\t")
        if c[6] in ("P", "A"): SHORE.append((float(c[5]), float(c[4])))
TRAVEL = json.load(open(f"{ROOT}/trail/alfred-travel.json", encoding="utf-8")); AREAS = TRAVEL["ground"]; ROMAN = json.load(open(f"{ROOT}/site/public/roman-roads-channel.geojson", encoding="utf-8"))
OWN = []
for i, r in enumerate(K.roads, 1):
    line = [[round(v, 5) for v in K.town(t)] for t in r["towns"]]
    OWN.append(feature("LineString", line, id=f"m{i:02d}", name=r["name"], rank="Main Road", certainty="Hypothetical", era=C["era"], why=C["why_road"], itinerary="", drawn_by="this project", cites="", note="Towns on it: " + ", ".join(t.split("@")[0] for t in r["towns"]) + ".", miles=round(miles(line), 1), shore="Britain"))
FEATURES = ROMAN["features"] + OWN; LAND = viagem.Land([(x, y) for x, y, *_ in PT], reach=3.0)
COUNTRY = (vias if "ground" in C else viagem).Country(LAND, AREAS, [dict(name=f["properties"]["name"], certainty=f["properties"]["certainty"], line=f["geometry"]["coordinates"]) for f in FEATURES], cell=1.0, lat=52.5)
NEAR = {}; WATER = None
for x, y, c, name, pop in PT:
    if c == "P": NEAR.setdefault((int(x // 0.05), int(y // 0.03)), []).append((name, x, y, pop))


def passed(coords, skip=()):
    """Up to four named places a stretch goes by, the ends of the journey left out."""
    out, since = [], 1.5
    for p, q in zip(coords, coords[1:]):
        since += miles([p, q])
        if since < 3: continue
        since = 0.0; cx, cy = int(q[0] // 0.05), int(q[1] // 0.03)
        near = sorted((-(pop > 0), miles([q, (x, y)]), name) for i in (cx - 1, cx, cx + 1) for j in (cy - 1, cy, cy + 1) for name, x, y, pop in NEAR.get((i, j), ()))
        near = [n for n in near if n[1] <= 1.25]
        if near and near[0][2] not in out and not any(near[0][2].lower() in k.lower() or k.lower() in near[0][2].lower() for k in skip): out.append(near[0][2])
    return out if len(out) <= 4 else [out[round(i * (len(out) - 1) / 3)] for i in range(4)]


area = lambda p, kind: next((a["name"] for a in AREAS if a["kind"] == kind and viagem.inside(p, a["ring"])), "")
thin = lambda cs, n=9: [[round(v, 4) for v in c] for c in (cs if len(cs) <= n else [cs[round(i * (len(cs) - 1) / (n - 1))] for i in range(n)])]
PARTY = {k: dict(v, slow=TRAVEL["parties"][v["slow"]]["slow"]) for k, v in C["parties"].items()}
WORD = dict(road="on roads", open="over open country", forest="through forest", marsh="through marsh", moor="over moor")
KEPT = os.path.join(K.here, "work", "ways.pickle")          # ways already worked out, kept by this program for the next run; thrown away when the roads or the rules change
STAMP = hashlib.sha256(json.dumps([OWN, AREAS, len(ROMAN["features"]), 1.0, 52.5] + ([C["ground"]] if "ground" in C else [])).encode() + open(viagem.__file__, "rb").read()).hexdigest(); WAYS = {}
if os.path.exists(KEPT):
    with open(KEPT, "rb") as f: _s, _w = pickle.load(f)
    WAYS = _w if _s == STAMP else {}


def keep():
    os.makedirs(os.path.dirname(KEPT), exist_ok=True)
    with open(KEPT, "wb") as f: pickle.dump((STAMP, WAYS), f)
atexit.register(keep)          # also when a later step fails: the ways took the longest

ABROAD = None
def abroad():
    """The ground map for ways and passages beyond Britain, France and Belgium (fora.py), made when it is first wanted. Roads there: roads_abroad.txt, name | place or name@lon,lat; ..."""
    global ABROAD
    if ABROAD is None:
        import fora
        at = lambda t: PLACES[t]["c"] if t in PLACES else [float(x) for x in t.partition("@")[2].split(",")]
        roads = [[x.strip() for x in l.split("|")] for who in K.chain for l in K._lines(who, "roads_abroad.txt")]; ABROAD = fora.Abroad(C["wide"], [dict(name=n, line=[at(t.strip()) for t in ts.split(";")]) for n, ts in roads], C.get("wide_cell", 0.06), C.get("straits", ()))
    return ABROAD


near_home = lambda p: any((i, j) in NEAR for i in range(int(p[0] // 0.05) - 1, int(p[0] // 0.05) + 2) for j in range(int(p[1] // 0.03) - 2, int(p[1] // 0.03) + 3))          # the gazetteer read here covers Britain, France and Belgium


RAILS = trilhos.read([l for who in K.chain for l in K._lines(who, "railways.txt")]) if C.get("trains") else []; NOW = 0          # NOW: the year of the journey being worked out


def by_train(a, b, names):
    """By railway, with a carriage to the first station and from the last one; by carriage all the way where no line was open or it saved nothing."""
    r = trilhos.route(RAILS, a, b, NOW)
    if not r: return by_land(a, b, "court", names)
    P = PARTY["train"]; first, last = r["stations"][0], r["stations"][-1]; legs = []; m = round(r["miles"], 1)
    if miles([a, r["coords"][0]]) > 0.4: legs.append(by_land(a, r["coords"][0], "court", (names[0], f"the station at {first}")))
    legs.append(dict(coords=[list(c) for c in r["coords"]], miles=m, days=m / P["per_day"], by_ground={"rail": m}, roads=[], text=f"{P['name']}: about {one(m)} miles by railway from {first} to {last} at 30 miles an hour. Lines: {', '.join(r['lines'][:5])}.",
                     directions=[dict(ground="rail", road=None, miles=m, coords=thin(r["coords"]), text=f"By railway from {first} to {last}, about {one(m)} miles" + (f", by {', '.join(r['stations'][1:-1][:5])}." if len(r["stations"]) > 2 else "."))]))
    if miles([r["coords"][-1], b]) > 0.4: legs.append(by_land(r["coords"][-1], b, "court", (f"the station at {last}", names[1])))
    days = sum(x["days"] for x in legs); by = {}
    for x in legs:
        for k, v in x["by_ground"].items(): by[k] = round(by.get(k, 0) + v, 1)
    return dict(coords=[c for x in legs for c in x["coords"]], miles=round(sum(x["miles"] for x in legs), 1), days=round(days, 2), days_text=viagem.days_text(days), party="train", by_ground=by, roads=[r_ for x in legs for r_ in x["roads"]], text=" ".join(x["text"] for x in legs), check="", fits=None,
                directions=[dict(d, n=i) for i, d in enumerate((d for x in legs for d in x["directions"]), 1)], why_way="The railway lines open in that year were tried, with a carriage to and from the stations. The lines are drawn town to town by this project, so the true track had more bends.")


def by_land(a, b, party, names):
    if party == "train": return by_train(a, b, names)
    if C.get("wide") and not (near_home(a) and near_home(b)): return abroad().land(a, b, PARTY[party], party, names)
    P = PARTY[party]; key = (tuple(a), tuple(b), party, P["per_day"])
    if key not in WAYS:
        try: WAYS[key] = COUNTRY.route(a, b, P)
        except ValueError: return dict(by_guess(a, b, party, names), why_way="Water lies between the two, or the map of the ground does not join them. A straight line is drawn, with a fifth added.")
        if len(WAYS) % 300 == 0: keep()
    w = WAYS[key]; by = {k: round(x, 1) for k, x in w["by_ground"].items() if round(x, 1)}; total = round(sum(by.values()), 1)
    lines = viagem.directions(viagem.stretches(w["steps"], least=1.0), names[0], names[1], lambda cs: passed(cs, names), area); straight = miles([a, b])
    text = f"{P['name']}: {one(total)} miles, {viagem.days_text(w['days'])} on the way at {P['per_day']} miles a day on a road. Of the miles, {', '.join(f'{one(by[k])} {WORD[k]}' for k in WORD if k in by)}." + (f" Roads: {', '.join(w['roads'][:6])}." if w["roads"] else "")
    why = f"The model takes the way that costs {P['name'].lower()} the least time. It is {one(total)} miles against {one(straight)} in a straight line" + (f", and keeps to a road for {one(by['road'])} of them." if by.get("road", 0) >= 1 else ".")
    return dict(coords=[[round(x, 4) for x in c] for c in w["coords"]], miles=total, days=round(w["days"], 2), days_text=viagem.days_text(w["days"]), party=party, by_ground=by, roads=w["roads"], text=text, check="", fits=None, directions=[dict(x, coords=thin(x["coords"])) for x in lines], why_way=why)


def by_guess(a, b, party, names):
    """The Low Countries north of Bruges: no gazetteer or road file is in the collection, so a straight line with a fifth more miles."""
    P = PARTY[party]; m = round(miles([a, b]) * 1.2, 1); d = m / P["per_day"]
    return dict(coords=[list(a), list(b)], miles=m, days=round(d, 2), days_text=viagem.days_text(d), party=party, by_ground={"open": m}, roads=[], text=f"{P['name']}: about {one(m)} miles, {viagem.days_text(d)}. The straight line, with a fifth added for the bends.", check="", fits=None,
                directions=[dict(n=1, ground="open", road=None, miles=m, coords=[list(a), list(b)], text=f"From {names[0]} to {names[1]}, about {one(m)} miles. The way is not worked out.")], why_way=C.get("why_guess", "No roads or rivers of this country are in the collection, so the way is a straight line."))


def leg_sail(a, b, names):
    global WATER
    if C.get("wide"): return abroad().sea(a, b, names)
    WATER = WATER or mar.Water(viagem.Land(SHORE, reach=3.0), cell=2.0, lat=52.0)
    w = WATER.route(a, b, approach=15.0); runs = mar.courses(w["coords"]); told = mar.courses_told(runs)
    return dict(coords=[[round(x, 4) for x in c] for c in w["coords"]], nm=round(w["nm"], 1), approach=[round(x, 1) for x in w["approach"]], courses=mar.courses_words(runs),
                directions=[dict(ground="sea", road=None, miles=round(r["nm"] / mar.NM_PER_MILE, 1), coords=thin(r["coords"]), text=(f"From {names[0]}, " if i == 0 else "") + f"{told[i]} sea miles {r['point']} over the water" + (f" to {names[1]}." if i == len(runs) - 1 else ".")) for i, r in enumerate(runs)])


HAVENS = dict({"Dover": [1.3150, 51.1230], "Calais": [1.8500, 50.9585], "Sandwich": [1.3410, 51.2750], "Sluys": [3.3870, 51.3080]}, **C.get("havens", {})); SEA = C.get("sea", {}); KNOTS, KNOTS_WHY = C.get("knots", (3.5, ""))


def stages_of(a, b):
    """The stages of a passage: as written in pessoa.py, or else by Dover and Calais, and what is known of the havens."""
    if (a["id"], b["id"]) in SEA:
        way, note = SEA[a["id"], b["id"]]; names = [PLACES[a["place"]]["label"]] + [n for _, n in way]; return [(k, names[i], n) for i, (k, n) in enumerate(way)], note
    A, B = PLACES[a["place"]], PLACES[b["place"]]; home, away = ("Dover", "Calais") if A["cc"] == "GB" else ("Calais", "Dover")
    if b["party"] == "ship" and C.get("wide") and not (C.get("ports") and portos.shore(A["cc"]) != portos.shore(B["cc"])): return [("sea", A["label"], B["label"])], her("The text says that he went by ship. The way over the water is worked out.")
    if C.get("ports"):          # the havens in use in those years; the one that is the stop itself needs no road
        n, m = portos.pair((A["c"], A["cc"]), (B["c"], B["cc"]), C["ports"]); HAVENS.update({k: C["ports"][k][0] for k in (n, m)})
        return [("land", A["label"], n), ("sea", n, m), ("land", m, B["label"])], "No text read here names the havens. Of those in use at the time, the two that make the shortest journey are assumed."
    return ([("land", A["label"], home)] if A["label"] not in HAVENS or A["label"] == "Sandwich" else []) + [("sea", A["label"] if A["label"] in HAVENS and A["label"] != "Sandwich" else home, away)] + ([("land", away, B["label"])] if B["label"] != away else []), "No text saved here names the havens. Dover and Calais, the usual passage of the time, are assumed."


def by_sea(a, b, party):
    stages, note = stages_of(a, b); at, parts, dirs, text, days, land_mi, nm, hrs, coords, roads, by = PLACES[a["place"]]["c"], [], [], [], 0, 0, 0, 0, [], [], {}
    for i, (kind, na, nb) in enumerate(stages):
        to = PLACES[b["place"]]["c"] if i == len(stages) - 1 else HAVENS[nb]
        if kind == "sea":
            w = leg_sail(at, to, (na, nb)); h = round(w["nm"] / KNOTS, 2); nm += w["nm"]; hrs += h; days += h / 24; parts.append(dict(kind="sea", coords=w["coords"], nm=w["nm"], hours=h, approach=w["approach"], courses=w["courses"])); dirs += w["directions"]
            text.append(f"By sea from {na} to {nb}: {w['nm']:.0f} sea miles, {mar.hours_text(h)} at {KNOTS:g} knots."); by["sea"] = round(by.get("sea", 0) + w["nm"] / mar.NM_PER_MILE, 1)
        else:
            w = (by_guess if kind == "guess" else by_land)(at, to, party, (na, nb)); days += w["days"]; land_mi += w["miles"]; roads += w["roads"]; parts.append(dict(kind="land", coords=w["coords"])); dirs += w["directions"]; text.append(w["text"])
            for k, v in w["by_ground"].items(): by[k] = round(by.get(k, 0) + v, 1)
        coords += parts[-1]["coords"]; at = to
    return dict(coords=coords, miles=round(land_mi + nm / mar.NM_PER_MILE, 1), nm=round(nm, 1), hours=round(hrs, 2), days=round(days, 2), days_text=f"{mar.hours_text(hrs)} at sea" + (f" and {viagem.days_text(days - hrs / 24)} by land" if land_mi else ""), party=party, by_ground=by, roads=roads, text=" ".join(text) + " Wind, tide and waiting are not reckoned.",
                check="", fits=None, directions=[dict(x, n=i) for i, x in enumerate(dirs, 1)], parts=parts, havens=[x for k, na, nb in stages if k == "sea" for x in (na, nb)], why_way=note + " A ship went where the wind allowed, so the true track was longer than the line drawn.", note=note)


# ---- the lines between stops ----
LEGS, CROSS, CLOSE = [], [], 49
gap_words = lambda n: "no day" if n <= 0 else s_(n, "day") if n < 60 else f"about {round(n / 30.4)} months" if n < 700 else f"about {round(n / 365.25)} years"
SAILED = {k[1] for k in SEA if len(SEA[k]) > 1} & set(C.get("sailed", []))
for a, b in zip(STOPS, STOPS[1:]):
    A, B = PLACES[a["place"]], PLACES[b["place"]]
    if miles([A["c"], B["c"]]) < 0.3: continue
    low = "NL" in (A["cc"], B["cc"]) and not C.get("wide"); sea = (a["id"], b["id"]) in SEA or (A["cc"] == "GB") != (B["cc"] == "GB") or bool(C.get("ports")) and portos.shore(A["cc"]) != portos.shore(B["cc"]) or b["party"] == "ship" and bool(C.get("wide"))
    party = b["party"] if b["party"] in PARTY else "riders" if b["party"] == "ship" and not sea else "army" if b["party"] == "ship" and "army" in PARTY else C.get("usual", "court")
    NOW = TIME.date_of(b["lo"])[0]; tv = by_sea(a, b, party) if sea else (by_guess if low else by_land)(A["c"], B["c"], party, (A["label"], B["label"])); gap, most = b["lo"] - a["hi"], b["hi"] - a["lo"]; room = max(0.5, most); assumed = gap > 14; n = len(LEGS) + 1
    if not assumed:
        tv["fits"] = tv["days"] <= room + 0.25
        tv["check"] = f"The records leave {'part of a day' if room < 1 else s_(room, 'day')} at most. The model needs {tv['days']:.1f}, so it {'fits' if tv['fits'] else 'does not fit: ' + her(C.get('misfit', 'he rode faster than the pace taken here, or one of the two days is wrong'))}."
    cls = 7 if sea and assumed else 5 if assumed else 2; said = b["quotes"][0] if sea and b["id"] in SAILED else None
    cls_text = her("Assumption. More than two weeks lie between these two records, and no text saved here says where he was in between." if assumed else "Both ends are on record and stand close in time, so he made this journey. The way itself is worked out, not recorded.")
    LEGS.append(dict(id=f"r{n:03d}", a=a["id"], b=b["id"], cls=cls, cls_text=cls_text, summary=(f"By sea, {tv['nm']:.0f} sea miles; {tv['days_text']}" if sea else f"{round(tv['miles'])} miles by the travel model, {tv['days_text']}"), note=her("What would overturn it: a record that puts him somewhere else between the two.") if assumed else "", time=dict(says=said[0], src=said[1], where=said[2], label="The words that record the passage.") if said else None,
                     assumed=assumed, gap_years=max(0, gap) // 365, party=party, only_one=True, sea=sea, close=not assumed or most <= CLOSE, most_days=most, gap_text=gap_words(most) + " can lie between the two records",
                     routes=[dict(id="v1", label="", why="", places=[A["label"], B["label"]], miles=round(miles([A["c"], B["c"]]), 1), coords=[A["c"], B["c"]], kinds=["assumed" if assumed else "straight"], travel=tv)]))
    if sea: CROSS.append(dict(id=LEGS[-1]["id"], year=TIME.date_of(b["lo"])[0], when=TIME.words(b["lo"], b["hi"]), a=tv["havens"][0], b=tv["havens"][-1], havens=tv.pop("note"), wind="", leg=LEGS[-1]["id"], undrawn="", recorded=not assumed or b["id"] in SAILED, nm=tv["nm"], hours=tv["hours"], drawn=tv["havens"], quotes=b["quotes"][:1]))
in_leg = {i for l in LEGS if not l["assumed"] for i in (l["a"], l["b"])}

# ---- the days ----
records = [dict(id=s["id"], lo=s["lo"], hi=s["hi"], c=PLACES[s["place"]]["c"]) for s in STOPS]; FIRST, DIED, LAST = STOPS[0]["lo"], by_id[C["died"]]["hi" if C.get("died_last") else "lo"], max(s["hi"] for s in STOPS)
segs = [dict(a=TIME.iso(x["a"]), b=TIME.iso(x["b"]), has=x["has"], prev=x["prev"], next=x["next"], guess={k: v for k, v in x["guess"].items() if v is not None}) for x in dias.segments(records, [], FIRST, LAST)]
loo = dias.leave_one_out([r for r in records if r["id"] not in C.get("not_alive", [])], []); xs = sorted(x["miles"] for x in loo); q = lambda f: xs[int(f * (len(xs) - 1))]
kind = lambda x: "a record of the same year" if x["rule"] == "that year" else "the nearest record, within a month" if x["days_off"] <= 31 else "the nearest record, within a year" if x["days_off"] <= 366 else "the nearest record, more than a year away"
by_kind = [dict(rule=k, n=len(v), median=round(dias.median(v), 1), worst=max(v)) for k in dict.fromkeys(map(kind, loo)) for v in [[x["miles"] for x in loo if kind(x) == k]]]
error = dict(rows=[dict(x, day=TIME.iso(x["day"])) for x in loo], n=len(loo), median=round(dias.median(xs), 1), q1=round(q(.25), 1), q3=round(q(.75), 1), worst=xs[-1], by=by_kind,
             text=f"How far off the guess is was measured, not assumed. Each of the {len(loo)} records dated to a year or closer was hidden in turn, and its place guessed from all the others. The guess fell a median of {dias.median(xs):.0f} miles from the place on record. A quarter of them were more than {q(.75):.0f} miles off, and the worst {xs[-1]:.0f} miles.")
HOW = dict(text="The source gives the day.", span="The source gives a span, or the days are set by the records before and after.", year="Only a year or a season is known.", lodged="The table has the court here all through these days. A visit of a day or two may be listed on its own.")
SITES = dict(known=["Site known", "The place keeps its name, and the building or its ground is known."], probable=["Site probable", "The spot is known to within about a mile."], area=["Area only", "The text names a country, a coast or a lost place. The marker stands in it for the eye."], disputed=["Site disputed", "More than one spot is claimed."])
GRADES, MON = C["grades"], [m[:3] for m in dias.MONTHS]; title_of = {g["id"]: g["title"] for g in K.groups}; out_stops = []; n_told = sum(s["kind"] == "told" for s in STOPS)
for n, s in enumerate(STOPS, 1):
    P = PLACES[s["place"]]; lo, hi = s["lo"], s["hi"]; y, m, d = TIME.date_of(lo); exact = lo == hi; how = "text" if exact else "lodged" if C.get("whole") and TIME.iso(lo) >= C["whole"] else "span" if hi - lo < 180 else "year"          # `whole`: from this day on a table gives every stay from its first day to its last
    why = [dict(k="with", label="Who was there", text="; ".join(f"{PEOPLE[p]['name']}, {w}" for p, w in s["who"]) + ".", quotes=[], silent=False)] if s["who"] else []
    out_stops.append(dict(id=s["id"], n=n, name=P["label"], label=P["label"], title=s["title"], place=up(P["at"]), printed_place=P["label"], gids=[], c=P["c"], abroad=False, cc=P["cc"], grade=s["grade"], in_line=s["id"] in in_leg, place_uncertain=P["site"] != "known", site=P["site"], site_text=(f"The marker stands at {P['at']}. " + P["note"]).strip(), site_src=[], candidates=[], group=title_of[s["group"]],
                          year=y, label_date=f"{d} {MON[m - 1]} {y}" if exact else str(y), date_printed="", date_src=[], date_note="", what=s["what"], quotes=s["quotes"], proves=s.get("proves") or GRADES[s["grade"]][1], limits=s["limits"] or her("It does not say how long he stayed, or by what way he came."), limits_src=[], lo=TIME.iso(lo), hi=TIME.iso(hi), days=hi - lo + 1,
                          when=TIME.words(lo, hi), date_shown=TIME.words(lo, hi), date_iso=TIME.iso(lo), date_exact=exact, how=how, how_text=HOW[how], days_why="", days_src=[], stay=0, chain=None, why=why, refs=[]))

# ---- the people ----
seen_at = lambda s, what: dict(lo=TIME.iso(s["lo"]), hi=TIME.iso(s["hi"]), when=TIME.words(s["lo"], s["hi"]), c=PLACES[s["place"]]["c"], place=PLACES[s["place"]]["label"], rough="", stop=s["id"], what=what)
people = [dict(id=ID, name=C["person"], also=C["also"], role=C["role"], kind=C["kind"], seen=[dict(seen_at(s, s["title"]), n=n) for n, s in enumerate(STOPS, 1)])]
for p in PEOPLE.values(): people.append(dict(id=p["id"], name=p["name"], also=p["also"], role=p["role"], kind=p["kind"], seen=[dict(seen_at(s, w), quote=s["quotes"][0][0], src=s["quotes"][0][1], where=s["quotes"][0][2]) for s in STOPS for i, w in s["who"] if i == p["id"]]))

# ---- the file ----
used = {q[1] for s in STOPS for q in s["quotes"]}; url = {}
for folder in K.folders + C.get("lists", []):
    for f in (f"{ROOT}/documents/{folder}/files.json", f"{ROOT}/documents/{folder}/texts/files.json"):
        if os.path.exists(f): url.update({os.path.basename(x["dest"]): x["page"] for x in json.load(open(f, encoding="utf-8"))["files"]})
FIXED = dict({"e404": "https://www.nationalarchives.gov.uk/", "harley": "https://www.richardiii.net/"}, **C.get("urls", {}))
sources = {k: dict(short=v["short"], title=v["title"], imprint=v["imprint"], kind=v["kind"], url=FIXED.get(k) or url[os.path.basename(K.path(k))], edition="") for k, v in SOURCES.items() if k in used}
near = [l for l in LEGS if not l["assumed"]]; fit = sum(l["routes"][0]["travel"]["fits"] for l in near); land = sum(l["routes"][0]["travel"]["miles"] for l in LEGS if not l["sea"]); on_road = sum(l["routes"][0]["travel"]["by_ground"].get("road", 0) for l in LEGS if not l["sea"])
on_record = len({d for r in RUNS for d in r["days"]}); facts = dict(stops=len(STOPS), told=n_told, seals=len(K.seal), seal_days=len({x["d"] for x in K.seal}), stays=sum(s["kind"] == "dated" for s in STOPS), stayed=len(stayed) if SEAL else 0, gave_way=len(getattr(K, "gave_way", [])), days_on=on_record, crossings=len(CROSS), quotes=sum(len(s["q"]) for s in K.vida))
finding = C["finding"].format(**facts)
model = f"{len(LEGS)} moves are drawn. {len(near)} join two records no more than two weeks apart, and {fit} of these fit into the days the records leave. {len(LEGS) - len(near)} are assumed, because more time lies between." + (f" {C['sea_finding']}" if CROSS else "")
source = dict(ROMAN["source"], britain=ROMAN["source"]["britain"] + f" To these, {len(OWN)} main roads were added by this project for this page. They are drawn straight from town to town and marked hypothetical."); certainty = dict(ROMAN["source"]["certainty"])
count = {k: dict(lines=sum(f["properties"]["certainty"] == k for f in FEATURES), miles=round(sum(f["properties"]["miles"] for f in FEATURES if f["properties"]["certainty"] == k))) for k in certainty}
ground_note = TRAVEL["ground_note"].replace("in the ninth century", C["era_words"]) + " They were made for an earlier page. By then much of this forest had been cleared, so the model may keep away from woods that were gone."
guess_note = "On a day without a record the page shows the record whose span holds the day, or else the one nearest in time. That is a guess, and it is marked as one."; xy = [PLACES[s["place"]]["c"] for s in STOPS]
out = dict(id=ID, person=C["person"], **({"calendar": "gregorian"} if MODERN else {}), lead=dict(id=ID, name=HE, **({"woman": True} if C.get("sex") == "f" else {})), title=C["title"], quote_note="Put into plain English for this page, not checked by a scholar", words=True, scope=C["scope"], finding=finding, plain_stops=True, church=True, lines="straight",
           lines_note=f"The thick line is the way by the travel model{'; where it is blue, it is a passage by sea' if CROSS else ''}. The thin brown lines are Roman roads and the main roads {C['era_words']}. The texts give the places, not the ways.",
           roman=dict(file=C["roads_file"], source=source, lines=len(FEATURES), miles=round(sum(f["properties"]["miles"] for f in FEATURES)), by_certainty=count, count_used=None, use_note=f"Many Roman roads were still main roads {C['era_words']}, but the file does not say which. A road here is a road {her('he')} could have used, no more.",
                      finding=f"Of the {round(land):,} miles of ways drawn by land on this page, {round(on_road):,} run on roads. {len(OWN)} main roads were added to the Roman ones, town to town, as an assumption."),
           travel=dict(finding=model, note=C["pace_note"], sources=TRAVEL["speed_sources"], parties=PARTY, raids={}), ground=dict(note=ground_note, areas=AREAS),
           heat=[dict(c=PLACES[s["place"]]["c"], w=s["battle"] / 5, kind="battle" if s["battle"] == 5 else "siege", year=TIME.date_of(s["lo"])[0], stop=s["id"]) for s in STOPS if s["battle"]], thanes=None, court=None, danes=None,
           days=dict(note="Every record has an earliest and a latest day. Days are in the calendar of today, which England took up in September 1752." if MODERN else "Every record has an earliest and a latest day. Days are in the Julian calendar, and the year is taken from 1 January, not from 25 March as in England then." + C.get("calendar_note", ""), seasons="Lent is taken from Ash Wednesday of the year, reckoned from Easter, to the end of March.", first=TIME.iso(FIRST), last=TIME.iso(LAST), born=TIME.iso(FIRST), died=TIME.iso(DIED), how=HOW, chains=[], segments=segs, error=error,
                     reach_note=her("No ground he could have covered between two records is shaded for this trail yet."), close_days=CLOSE, start=dict(day=TIME.iso(by_id[C["start"]]["lo"]), who=[ID]), share_note="", guess_note=guess_note),
           people=people, why_rows={"with": "Who was there"}, grades=GRADES, sites=SITES, sources=sources, stops=out_stops, groups=[dict(title=g["title"], note="", stops=[s["id"] for s in STOPS if s["group"] == g["id"]]) for g in K.groups], legs=LEGS, overlays=[],
           crossings=dict(finding=C.get("sea_finding", ""), list=CROSS), sea=dict(note="The way by sea is the shortest line over the water on a grid of points 2 sea miles apart. Land is told from sea by the named places of the gazetteer, so harbours and river mouths are not seen. Holland and Zeeland are not in it at all.", havens_note="A haven that no text names is said to be assumed.", knots=KNOTS, knots_why=KNOTS_WHY, timed=[], marks="") if CROSS else None,
           method=[["Words.", "Every quotation was checked by program against the saved text. The scans have slips of the machine, and they are left as they stand. Translations from Latin and French were made for this page and not checked by a scholar."]] + [[a, b.format(**facts)] for a, b in C["method"]]
                  + [["Two marks.", her("The grade says how well a source shows that he was there. The site mark says how well the place is known.")], ["Ways by land.", f"The model finds the way that takes the least time over Roman roads and {len(OWN)} main roads {C['era_words']}. The second kind was drawn town to town by this project. " + model]] + ([["Sea.", KNOTS_WHY]] if CROSS else [])
                  + [["Ground.", ground_note], ["Guess.", guess_note + " " + error["text"]], ["Not done.", C["not_done"]]],
           exports=[[f"export/{ID}.csv", "Every quotation with its place, days and source (CSV)"], [f"export/{ID}.geojson", "Stops and ways (GeoJSON)"]], year_range=[TIME.date_of(FIRST)[0], TIME.date_of(LAST)[0]], grade_e_label=None, find_hint=C["find_hint"], index_note=C["index_note"], bbox=[min(x for x, _ in xy), min(y for _, y in xy), max(x for x, _ in xy), max(y for _, y in xy)])
if os.path.exists(os.path.join(K.here, "achados.py")): out["finds"] = f"trail-{ID}-finds.json"

os.makedirs(f"{OUT}/export", exist_ok=True)
def dump(name, x):
    with open(f"{OUT}/{name}", "w", encoding="utf-8", newline="\n") as f: json.dump(x, f, ensure_ascii=False, separators=(",", ":"))
dump(f"trail-{ID}.json", out); dump(C["roads_file"], dict(type="FeatureCollection", name=f"Roman roads and main roads {C['era_words']}", source=source, features=FEATURES))
with open(f"{OUT}/export/{ID}.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f); w.writerow("number,stop,period,title,place,marker_lon,marker_lat,site_status,grade,grade_meaning,earliest_day_old_calendar,latest_day_old_calendar,what,quotation,english,source,where_in_source,source_url,does_not_show,people".replace("_old_calendar", "" if MODERN else "_old_calendar").split(","))
    for s in out_stops:
        for t in s["quotes"]: w.writerow([s["n"], s["id"], s["group"], s["title"], s["label"], *s["c"], SITES[s["site"]][0], s["grade"], GRADES[s["grade"]][0], s["lo"], s["hi"], s["what"], t[0], t[3], f"{sources[t[1]]['title']} ({sources[t[1]]['imprint']})", t[2], sources[t[1]]["url"], s["limits"], s["why"][0]["text"] if s["why"] else ""])
fc = [feature("Point", s["c"], kind="stop", **{k: s[k] for k in ("id", "title", "label", "grade", "lo", "hi", "what", "limits")}) for s in out_stops]
fc += [feature("LineString", p["coords"], kind="passage_by_sea" if p["kind"] == "sea" else "way_by_travel_model", line_id=l["id"], journey=" to ".join(l["routes"][0]["places"]), status="assumed" if l["assumed"] else "both ends on record; the way is modelled") for l in LEGS for p in (l["routes"][0]["travel"].get("parts") or [dict(kind="land", coords=l["routes"][0]["travel"]["coords"])])]
dump(f"export/{ID}.geojson", dict(type="FeatureCollection", features=fc))
if OUT == os.path.abspath(f"{ROOT}/site/public"): register(ROOT, C["order"], id=ID, person=C["person"], years=C["years"], file=f"trail-{ID}.json")
print(finding); print(model); print(error["text"]); print(facts)
for l in near:
    tv = l["routes"][0]["travel"]
    if not tv["fits"]: print("  does not fit:", l["a"], l["b"], tv["miles"], "miles", tv["days"], "days;", tv["check"][:60])
