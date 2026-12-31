"""Builds Alfred the Great's trail for the site from the hand-read file trail/alfred.json.
Usage: python -I -X utf8 tools/montar_alfred.py
Reads:  trail/alfred.json, the source texts it cites, gazetteer/GB-places.txt,
        piloto/img and piloto/anot for the old maps it uses, catalogo/mapas.csv,
        site/public/roman-roads.geojson (the Roman roads of Britain, made by tools/montar_romanas.py),
        trail/alfred-travel.json (who travels, how fast, over what ground: all of it assumption)
Writes: site/public/trail-alfred.json, site/public/export/alfred-stops.csv, site/public/export/alfred.geojson,
        and this person's line in site/public/trails.json (the list the person picker reads)
Prints: every check it makes (quotations found word for word, places found, miles of each line, straight and by Roman roads).
"""
import csv, itertools, json, math, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dias
import romanas
import viagem
import trilha as t
from montagem import feature, gazetteer, overlay, register

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRAIL = json.load(open(f"{ROOT}/trail/alfred.json", encoding="utf-8"))
CAT = {r["id"]: r for r in csv.DictReader(open(f"{ROOT}/catalogo/mapas.csv", encoding="utf-8"))}
SRC = TRAIL["sources"]
TEXT = {k: open(os.path.join(ROOT, v["file"]), encoding="utf-8").read() for k, v in SRC.items() if v.get("file")}
ORD = ["first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth"]
problems = []


def gids(x):
    return ([x["gid"]] if x.get("gid") else []) + list(x.get("between", []))


GEO = gazetteer(ROOT, {g for s in TRAIL["stops"] for x in [s, *s.get("candidates", [])] for g in gids(x)})


def where(x, what):
    """The point a stop or a proposed site is drawn at: given outright, one gazetteer place, or halfway between two."""
    if x.get("c"):
        return x["c"]
    pts, said = [], " ".join(str(x.get(k) or "") for k in ("name", "place", "marker_at")).lower()
    for g in gids(x):
        if g not in GEO:
            problems.append(f"{what}: GeoNames id {g} is not in the gazetteer")
            return None
        if not any(w in said for w in re.findall(r"[a-z]{4,}", GEO[g][0].lower())):
            problems.append(f"{what}: GeoNames id {g} is {GEO[g][0]!r}, which the entry does not name")
        pts.append(GEO[g][1])
    return t.middle(pts) if len(pts) > 1 else pts[0] if pts else None


def cite(refs, what):
    for k, _ in refs:
        if k not in SRC:
            problems.append(f"{what}: unknown source {k!r}")
    return refs


def date(s):
    """(date shown, sortable date, exact?, note): the year as the text gives it, with days reckoned from Easter where the text dates by Easter."""
    e, note = s.get("easter"), ""
    if not e:
        shown, key, exact = s["when"], f"{s['year']:04d}", s["exact"]
    else:
        y = e["year"]; m, d = t.easter_julian(y)
        fell = f"Easter fell on {d} {t.MONTHS[m - 1]} in {y}, reckoned by the rule of the old calendar."
        if "week" not in e:
            shown, key, exact, note = f"{y}, {'at' if e.get('at') else 'after'} Easter", t.iso(y, m, d), True, fell
        else:
            a, b = t.week_after_easter(y, e["week"]); week = f"the {ORD[e['week'] - 1]} week after Easter"
            if not e.get("plus"):
                shown, note = t.day_span(a, b), f"The text says {week}. {fell}"
            else:
                n = e["plus"]; week_span = t.day_span(a, b); a, b = t.add_days(a, n), t.add_days(b, n)
                shown = ("about " if e.get("about") else "") + t.day_span(a, b)
                note = f"Reckoned, not recorded: {n} day{'s' if n > 1 else ''} after the muster, which the text puts in {week} ({week_span})."
            key, exact = t.iso(*a), not e.get("about")
    m = re.fullmatch(r"A\.D\. (\d+)", s["printed"])
    if m and int(m[1]) != s["year"]:
        shown += f" [annal headed {m[1]}]"
    return shown, key, exact, " ".join(x for x in (note, s["date_note"]) if x)


# ---- stops --------------------------------------------------------------------------------------------------
group_of = {i: g["title"] for g in TRAIL["groups"] for i in g["stops"]}
in_leg = {x for l in TRAIL["legs"] for x in (l["from"], l["to"])}
stops, checked = [], 0
print("STOPS")
for s in TRAIL["stops"]:
    sid = s["id"]
    cands = [dict(name=k["name"], c=where(k, f"{sid}, {k['name']}"), gids=gids(k), marker_at=k.get("marker_at", ""), who=k["who"], src=k["src"], tradition=bool(k.get("tradition"))) for k in s.get("candidates", [])]
    cite([[k["src"], ""] for k in cands], sid)
    c = t.middle([k["c"] for k in cands]) if s.get("c_is") == "middle" else where(s, sid) if gids(s) or s.get("c") else None
    site = s["site"]
    if site not in TRAIL["sites"] or s["grade"] not in TRAIL["grades"]:
        problems.append(f"{sid}: unknown grade or site status")
    if (site == "unknown" and (c or cands)) or (site in ("known", "probable") and not c) or (site == "known" and cands) or (site == "disputed" and not cands):
        problems.append(f"{sid}: the site is given as {site}, which does not agree with its marker and proposed sites")
    if sid not in group_of:
        problems.append(f"{sid}: not in any period")
    for q in s["quotes"]:
        checked += 1
        if q[1] not in TEXT:
            problems.append(f"{sid}: a quotation cites {q[1]!r}, which has no text in the collection")
        elif not t.quote_in(q[0], TEXT[q[1]]):
            problems.append(f"{sid}: not found word for word in {SRC[q[1]]['short']}: {q[0][:80]}")
    shown, key, exact, note = date(s)
    o = dict(id=sid, name=s["name"], label=s.get("label", s["name"]), title=s["title"], place=s["place"], printed_place=s["printed_place"], gid=s.get("gid"), gids=gids(s), c=c, c_is=s.get("c_is", ""), marker_at=s.get("marker_at", ""),
             abroad=bool(s.get("abroad")), grade=s["grade"], in_line=sid in in_leg, place_uncertain=bool(c) and site != "known", site=site, site_text=s["site_text"], site_src=cite(s.get("site_src", []), sid),
             candidates=cands, group=group_of.get(sid, ""), year=s["year"], label_date=s.get("map_date") or str(s["year"]), date_shown=shown, date_iso=key, date_exact=exact, date_printed=s["printed"],
             date_note=note, date_src=cite(s.get("date_src", []), sid), what=s["what"], quotes=s["quotes"], proves=s["proves"], limits=s["limits"], limits_src=cite(s.get("limits_src", []), sid))
    pts = [p["c"] for p in t.placings(o)]
    o["spread_miles"] = round(max(t.miles([a, b]) for a, b in itertools.combinations(pts, 2))) if len(pts) > 1 else 0
    stops.append(o)
    print(f"  {sid:12} {s['grade']} {site:9} {shown:44} {('%.4f, %.4f' % tuple(c)) if c else 'no marker':20} {', '.join(GEO[g][0] for g in gids(s) if g in GEO)}")
    for k in cands:
        print(f"  {'':12}   proposed: {k['name']:48} {'%.4f, %.4f' % tuple(k['c'])}  {', '.join(GEO[g][0] for g in k['gids'] if g in GEO)}")
by_id = {s["id"]: s for s in stops}
for g in TRAIL["groups"]:
    for i in g["stops"]:
        if i not in by_id:
            problems.append(f"period {g['title']!r} names an unknown stop {i!r}")

# ---- his own smaller acts: charters he granted, witnessed or consented to --------------------------------------
GROUPS = [dict(g, stops=list(g["stops"])) for g in TRAIL["groups"]]
ACTS_FILE, acts_rows, act_stops = f"{ROOT}/documents/alfred/acts/alfred_acts.csv", [], []
if os.path.exists(ACTS_FILE):
    ACTS = json.load(open(f"{ROOT}/trail/alfred-acts.json", encoding="utf-8"))
    acts_rows = list(csv.DictReader(open(ACTS_FILE, encoding="utf-8-sig")))
    place_names = {}
    for l in open(f"{ROOT}/gazetteer/GB-places.txt", encoding="utf-8"):
        c = l.split("\t")
        if c[6] in "PSAL":
            place_names.setdefault(c[1].lower(), []).append((int(c[0]), [round(float(c[5]), 5), round(float(c[4]), 5)]))

    def drawn_at(name, lon=0, lat=0):
        """(GeoNames id, point) for a gazetteer name near a rough point, or for one of his stops written @id."""
        if name.startswith("@"):
            return by_id[name[1:]]["gid"], (by_id[name[1:]]["c"] or (by_id[name[1:]]["candidates"] or [dict(c=None)])[0]["c"])
        near = sorted((t.miles([(lon, lat), g[1]]), g) for g in place_names.get(name.lower(), []))
        if not near or near[0][0] > 3:
            problems.append(f"acts: {name!r} is not in the gazetteer within 3 miles of the point given"); return None, None
        return near[0][1]

    def act_years(d):
        d = d.split(" for ")[-1].strip().lstrip("'?c. ")
        m = re.match(r"(before |by )?(\d{3,4})(?:(?:x|-)(\d{3,4})(?!-))?", d)
        return (0 if m[1] else int(m[2]), int(m[3] or m[2])) if m else (None, None)

    period = [(int(m[1]), int(m[2] or m[1])) if (m := re.search(r"(\d{3})(?: (?:to|and) (\d{3}))?$", g["title"])) else None for g in GROUPS]
    made = {}
    for r in acts_rows:
        r["y1"], r["y2"] = act_years(r["date"])
        r["spurious"] = "SPURIOUS" in r["authenticity"] or r["authenticity"].lower().startswith(("spurious", "not genuine", "later fabrication")) or "borrowed" in r["place_type"]
        r["fate"] = ""
        text = open(f"{ROOT}/documents/{r['source_file']}", encoding="utf-8").read() if r["source_file"] and os.path.exists(f"{ROOT}/documents/{r['source_file']}") else None
        if r["quote"]:
            checked += 1
            if text is None or not t.quote_in(r["quote"], text):
                problems.append(f"acts: {r['source']}: the quotation is not found word for word in {r['source_file'] or 'any file'}")
        if r["spurious"] or r["y1"] is None or not (r["place_type"] == "event place" or r["place_type"].startswith("issued here")):
            continue
        d = next((x for x in ACTS["drawn"] if x[0] in r["place"]), None)
        if not d:
            continue
        gid, c = drawn_at(*d[1:])
        if not c:
            continue
        span = r["y2"] - r["y1"]
        if any(min(t.miles([c, p["c"]]) for p in t.placings(s)) <= 3 and (r["y1"] - 1 <= s["year"] <= r["y2"] + 1) for s in stops if t.placings(s)):
            r["fate"] = "one of his stops already"; continue
        n = re.sub(r"\D", "", r["source"]); key = f"x{n}"
        if key not in SRC:
            SRC[key] = dict(short=f"Charter {r['source']}", title=f"Charter {r['source']} (Sawyer {n})", imprint=r["surviving_copy"] or "see the Electronic Sawyer", kind=r["authenticity"],
                            url=f"https://esawyer.robinson.cam.ac.uk/charter/{n}.html", edition=f"Electronic Sawyer, {r['source']}", file=f"documents/{r['source_file']}")
        sid = f"act-{d[0].lower()}-{r['y1']}"
        firm = span == 0 and not re.search(r"disputed|uncertain|likely", r["authenticity"] + r["place_type"])
        if sid not in made:
            m = re.match(r"(\d{3,4})-(\d\d)-(\d\d)", r["date"])
            iso = f"{r['y1']:04d}" + (f"-{m[2]}-{m[3]}" if m else "")
            gi = next((i for i, pr in enumerate(period) if pr and pr[0] <= r["y1"] <= pr[1]), None) if span <= 3 else None
            if gi is None and span <= 3:
                gi = max((i for i, pr in enumerate(period) if pr and pr[0] <= r["y1"]), default=0)
            gi = len(GROUPS) - 1 if gi is None else gi
            made[sid] = o = dict(id=sid, name=d[0], label=d[0], title=f"{d[0]}: a charter puts him here", place=d[1] if not d[1].startswith("@") else d[0], printed_place=r["place"], gid=gid, gids=[gid] if gid else [], c=c, c_is="", marker_at="",
                                 abroad=False, grade="A" if firm else "B" if span > 0 and "authentic" in r["authenticity"] else "D", in_line=False, place_uncertain=False, site="known",
                                 site_text=f"The record gives the place as “{r['place']}”.", site_src=[], candidates=[], group=GROUPS[gi]["title"], year=r["y1"], label_date=str(r["y1"]) if span == 0 else f"{r['y1']} to {r['y2']}",
                                 date_shown=r["date"], date_iso=iso, date_exact=r["date_exact_or_range"] != "range", date_printed="", date_note="The date is as the table of his acts gives it.", date_src=[],
                                 what="", quotes=[], proves="The charter names him among those present, and it says where it was drawn up or where the act was done.",
                                 limits="", limits_src=[], spread_miles=0, act=True, dated=span <= 3)
            order = GROUPS[gi]["stops"]
            at = next((i for i, x in enumerate(order) if by_id[x]["date_iso"] > iso), len(order)) if span <= 3 else len(order)
            order.insert(at, sid); by_id[sid] = o; stops.append(o); act_stops.append(o)
        o = made[sid]; r["fate"] = "a new point"
        if r["witnesses"] and r["witnesses"] not in o.setdefault("act_witnesses", []):
            o["act_witnesses"].append(r["witnesses"])
        o["what"] = " ".join(x for x in (o["what"], f"He {r['kind']} ({r['source']}).") if x)
        if r["quote"]:
            o["quotes"].append([r["quote"], key, r["place_type"]])
        o["limits"] = " ".join(dict.fromkeys(x for x in (o["limits"], f"{r['source']}: {r['authenticity']}." + (f" Kept by {r['archive_kept_by']}." if r["archive_kept_by"] else "") + (f" Surviving copy: {r['surviving_copy']}." if r["surviving_copy"] else "")) if x))
    print(f"\nHIS OWN ACTS\n  {len(acts_rows)} records, {sum(r['spurious'] for r in acts_rows)} spurious and not used. New points on the trail: " + "; ".join(f"{o['name']} {o['label_date']} ({o['grade']})" for o in act_stops))

# ---- ways by Roman roads ------------------------------------------------------------------------------------
ROMAN = json.load(open(f"{ROOT}/site/public/roman-roads.geojson", encoding="utf-8"))
NET = romanas.RoadNet([dict(name=f["properties"]["name"], certainty=f["properties"]["certainty"], line=f["geometry"]["coordinates"]) for f in ROMAN["features"]])
COUNTS = (1.25, 1.5, 2.0)   # how many miles of road a mile of open country is counted as: 1.5 is used, the others test it
one = lambda x: f"{x:.1f}"


def by_road(a, b, names):
    """What the Roman roads offer between two placings: the way at the count used, whether it holds at the other counts,
    and the words the site shows. coords is None when no road helps."""
    ways = {k: NET.way(a, b, slow=k) for k in COUNTS}
    low, w, high = (ways[k] for k in COUNTS)
    near = [round(NET.nearest(x)[1], 1) for x in (a, b)]
    if not w["on_road"]:
        text = (f"No Roman road of the dataset helps here: by road would take longer than straight across country. "
                f"The nearest road passes {one(near[0])} miles from {names[0]} and {one(near[1])} from {names[1]}.")
        check = f"Only with open country counted twice as slow as a road does a road come in, for {one(high['on_road'])} miles." if high["on_road"] else ""
        return dict(coords=None, steady=False, near=near, text=text, check=check)
    off_a, on, off_b = round(w["off_a"], 1), round(w["on_road"], 1), round(w["off_b"], 1)
    sure = " and ".join(f"{one(mi)} are marked {k.lower()}" for k, mi in sorted(w["by_certainty"].items()) if round(mi, 1))
    text = (f"By Roman roads: {one(off_a + on + off_b)} miles. {one(off_a)} across country from {names[0]} to the road, {one(on)} along the roads, {one(off_b)} from the road to {names[1]}. "
            f"Of the road miles, {sure}. The roads, by the names in the file: {', '.join(w['roads'])}.")
    steady = romanas.steady([x["on_road"] for x in ways.values()])
    check = (f"Steady. With open country counted 1.25 or 2 times slower than a road, not 1.5, {one(low['on_road'])} and {one(high['on_road'])} miles stay on the roads." if steady else
             f"Not steady. With open country counted 1.25 times slower than a road, {one(low['on_road'])} miles stay on the roads; counted twice as slow, {one(high['on_road'])}. Read it as one possibility, not as his road.")
    return dict(coords=[[round(v, 5) for v in x] for x in w["coords"]], miles=round(off_a + on + off_b, 1), off_a=off_a, on_road=on, off_b=off_b, roads=w["roads"],
                by_certainty={k: round(v, 1) for k, v in w["by_certainty"].items()}, steady=steady, near=near, text=text, check=check,
                counts={str(k): [round(round(x["off_a"], 1) + round(x["on_road"], 1) + round(x["off_b"], 1), 1), round(x["on_road"], 1)] for k, x in ways.items()})  # totals as shown: the three parts, each to a tenth


# ---- lines between stops ------------------------------------------------------------------------------------
legs = []
print("\nLINES (straight, so the least possible miles; then by Roman roads, where a road helps)")
for leg in TRAIL["legs"]:
    a, b, tm = by_id[leg["from"]], by_id[leg["to"]], leg["time"]
    checked += 1
    if not t.quote_in(tm["says"], TEXT[tm["src"]]):
        problems.append(f"{leg['id']}: not found word for word in {SRC[tm['src']]['short']}: {tm['says']}")
    kind = "order" if leg["class"] == 4 else "straight"
    routes = [dict(id=f"v{i + 1}", label=v["label"], why="", places=[v["a"], v["b"]], miles=round(t.miles(v["coords"]), 1), coords=v["coords"], kinds=[kind]) for i, v in enumerate(t.variants(a, b))]
    if not routes:
        problems.append(f"{leg['id']}: neither a marker nor a proposed site at one end, so no line can be drawn")
        continue
    lo, hi = min(r["miles"] for r in routes), max(r["miles"] for r in routes)
    span = lambda xs: f"{round(min(xs))} to {round(max(xs))}" if round(min(xs)) != round(max(xs)) else str(round(min(xs)))
    if leg["class"] == 4:
        cls_text = "The order is recorded and days or weeks lie between. The line shows the order, not a road."
        summary = f"Order only: “{tm['says']}”"
    else:
        for r in routes:
            r["by_road"] = by_road(*r["coords"], r["places"])
        held = [r["by_road"]["miles"] for r in routes if r["by_road"]["steady"]]
        roman = (f"{span(held)} by Roman roads" if len(held) == len(routes) else "no steady way by Roman roads" if not held else f"by Roman roads a steady way for {len(held)} of them")
        if len(routes) > 1:
            cls_text = "The order is recorded. One end is disputed, so each line is one proposal."
            summary = f"{len(routes)} lines, one for each proposed site: {span([lo, hi])} miles straight; {roman}"
        else:
            cls_text = "The order is recorded and both ends can be placed."
            summary = f"{round(lo)} miles in a straight line; {roman}"
    legs.append(dict(id=leg["id"], a=leg["from"], b=leg["to"], cls=leg["class"], cls_text=cls_text, summary=summary, note=leg["note"], time=tm, routes=routes, only_one=len(routes) == 1))
    for r in routes:
        w = r.get("by_road")
        print(f"  {leg['id']:6} {r['miles']:5.1f} straight  " + ("order only: no way sought        " if not w else "no road helps                    " if not w["coords"] else
              f"{w['miles']:5.1f} by road ({w['off_a']:4.1f} + {w['on_road']:4.1f} + {w['off_b']:4.1f}) {'steady' if w['steady'] else 'NOT steady':10}") + f"  {r['places'][0]} to {r['places'][1]}")

# ---- routes by the travel model, for the recorded lines and for the gaps between them -------------------------
TRAVEL = json.load(open(f"{ROOT}/trail/alfred-travel.json", encoding="utf-8"))
PARTY, AREAS = TRAVEL["parties"], TRAVEL["ground"]
GROUND_WORD = dict(road="on Roman roads", open="over open country", forest="through forest", marsh="through marsh", moor="over moor")
for sid in [*TRAVEL["arrives_as"], *TRAVEL["fights"], *TRAVEL["raids"]]:
    if sid not in by_id:
        problems.append(f"travel file: unknown stop {sid!r}")
west, south, east, north = -6.2, 49.8, 2.0, 53.6
LAND = viagem.Land([(float(c[5]), float(c[4])) for c in (l.split("\t") for l in open(f"{ROOT}/gazetteer/GB-places.txt", encoding="utf-8"))
                    if c[6] in "PSALVR" and south < float(c[4]) < north and west < float(c[5]) < east], reach=3.0)
COUNTRY = viagem.Country(LAND, AREAS, NET.roads)


PLACES = {}          # the named places of the gazetteer, for telling what a way passes
for _c in (l.split("\t") for l in open(f"{ROOT}/gazetteer/GB-places.txt", encoding="utf-8")):
    if _c[6] == "P":
        PLACES.setdefault((int(float(_c[5]) // 0.05), int(float(_c[4]) // 0.03)), []).append((_c[1], float(_c[5]), float(_c[4]), int(_c[14] or 0)))


def passed(coords, skip=()):
    """Up to four named places a stretch goes by: every three miles or so, the place within a mile and a quarter of the way
    (one with a population given first, then the nearest). The two ends of the journey are left out."""
    out, since = [], 1.5
    for p, q in zip(coords, coords[1:]):
        since += t.miles([p, q])
        if since < 3:
            continue
        since = 0.0
        cx, cy = int(q[0] // 0.05), int(q[1] // 0.03)
        near = sorted((-(pop > 0), t.miles([q, (x, y)]), name) for i in (cx - 1, cx, cx + 1) for j in (cy - 1, cy, cy + 1) for name, x, y, pop in PLACES.get((i, j), ()))
        near = [n for n in near if n[1] <= 1.25]
        if near and near[0][2] not in out and not any(near[0][2].lower() in k.lower() or k.lower() in near[0][2].lower() for k in skip):
            out.append(near[0][2])
    return out if len(out) <= 4 else [out[round(i * (len(out) - 1) / 3)] for i in range(4)]


def area_name(p, kind):
    return next((a["name"] for a in AREAS if a["kind"] == kind and viagem.inside(p, a["ring"])), "")


def why_this_way(a, b, P, w):
    """Why the model takes this way and not the straight line: what the roads save, and what ground it keeps away from."""
    n = max(2, round(t.miles([a, b])))
    straight, crossed = {}, {}
    for i in range(n):
        q = (a[0] + (b[0] - a[0]) * (i + 0.5) / n, a[1] + (b[1] - a[1]) * (i + 0.5) / n)
        g = viagem.ground_at(q, AREAS); straight[g] = straight.get(g, 0) + t.miles([a, b]) / n
        if g != "open":
            crossed.setdefault(g, [])
            if area_name(q, g) not in crossed[g]:
                crossed[g].append(area_name(q, g))
    slow, by = P["slow"], w["by_ground"]
    out = [f"The model takes the way that costs {P['name'].lower()} the least time. A mile on a Roman road counts as one mile, a mile of open country as {slow['open']}, of moor {slow['moor']}, of forest {slow['forest']}, of marsh {slow['marsh']}."]
    across = sum(mi * slow[g] for g, mi in straight.items()) / P["per_day"]
    if by.get("road", 0) >= 1:
        out.append(f"It keeps to Roman roads for {one(by['road'])} of its {one(sum(by.values()))} miles. Straight across, the {one(t.miles([a, b]))} miles would count as {across:.1f} days; this way counts as {w['days']:.1f}.")
    else:
        out.append("No Roman road of the dataset helps here, so it goes across country.")
    for g in ("forest", "marsh", "moor"):
        if straight.get(g, 0) - by.get(g, 0) >= 1:
            out.append(f"The straight line would cross about {round(straight[g])} miles of {g} ({', '.join(x for x in crossed[g] if x)}); this way has {one(by.get(g, 0))}.")
    return " ".join(out)


def travel(a, b, party, nights=None, names=None):
    """The way the travel model gives a party between two points, with the words the site shows.
    With the names of the two ends it is also told stretch by stretch, with the reason for the way."""
    P = PARTY[party]; w = COUNTRY.route(a, b, P)
    by = {k: round(x, 1) for k, x in w["by_ground"].items() if round(x, 1)}
    parts = ", ".join(f"{one(by[k])} {GROUND_WORD[k]}" for k in GROUND_WORD if k in by)
    text = (f"{P['name']}: {one(sum(by.values()))} miles, {viagem.days_text(w['days'])} on the way at {P['per_day']} miles a day on a road. Of the miles, {parts}."
            + (f" Roads, by the names in the file: {', '.join(w['roads'][:6])}{' and others' if len(w['roads']) > 6 else ''}." if w["roads"] else ""))
    check, fits = "", None
    if nights is not None:
        fits = w["days"] <= nights + 0.25
        check = (f"The text allows {nights} night{'s' if nights > 1 else ''}. The model needs {w['days']:.1f} days of travel, so it {'fits' if fits else 'does not fit: either the party was faster, or one of the two sites is wrong'}.")
    out = dict(coords=[[round(x, 4) for x in c] for c in w["coords"]], miles=round(sum(by.values()), 1), days=round(w["days"], 2), days_text=viagem.days_text(w["days"]), party=party,
               by_ground=by, roads=w["roads"], text=text, check=check, fits=fits)
    if names:
        thin = lambda cs: [[round(v, 4) for v in c] for c in (cs if len(cs) <= 9 else [cs[round(i * (len(cs) - 1) / 8)] for i in range(9)])]
        lines = viagem.directions(viagem.stretches(w["steps"], least=1.0), names[0], names[1], lambda cs: passed(cs, names), area_name)
        out["directions"] = [dict(x, coords=thin(x["coords"])) for x in lines]
        out["why_way"] = why_this_way(a, b, P, w)
    return out


def usual(s):
    """(point, name) a stop is routed from when no text settles it: its marker, or the first site proposed."""
    if s["c"] and not s["c_is"]:
        return s["c"], s["name"]
    if s["candidates"]:
        return s["candidates"][0]["c"], f"{s['name']} ({s['candidates'][0]['name']})"
    return None, s["name"]


print("\nROUTES BY THE TRAVEL MODEL (recorded lines)")
for l in legs:
    party = TRAVEL["arrives_as"].get(l["b"], "court")
    for r in l["routes"]:
        r["travel"] = travel(*r["coords"], party, l["time"].get("nights"), names=r["places"])
        print(f"  {l['id']:6} {party:7} {r['travel']['miles']:6.1f} miles {r['travel']['days']:5.2f} days  {r['travel']['check'][:60]:60}  {r['places'][0]} to {r['places'][1]}")
    tv = [r["travel"] for r in l["routes"]]
    l["summary"] += f"; {span([x['miles'] for x in tv]) if len(tv) > 1 else round(tv[0]['miles'])} miles by the travel model, {tv[0]['days_text'] if len({x['days_text'] for x in tv}) == 1 else 'up to ' + max(tv, key=lambda x: x['days'])['days_text']}"
    l["party"] = party
recorded = {(l["a"], l["b"]): l for l in legs}
chain = [by_id[i] for g in GROUPS if g["title"] != "Time not known" for i in g["stops"] if not by_id[i]["abroad"] and usual(by_id[i])[0]]
print("\nASSUMED ROUTES (the gaps, in order of time)")
joined, n_assumed = [], 0
for a, b in zip(chain, chain[1:]):
    if (a["id"], b["id"]) in recorded:
        joined.append(recorded[a["id"], b["id"]]); continue
    n_assumed += 1
    (pa, na), (pb, nb) = usual(a), usual(b)
    party, gap = TRAVEL["arrives_as"].get(b["id"], "court"), b["year"] - a["year"]
    tv = travel(pa, pb, party, names=(na, nb))
    if gap >= 1:
        cls, cls_text = 6, (f"Assumption. {gap} year{'s' if gap > 1 else ''} lie between these two records and no text says where he was in between. "
                            "The line joins the last place he is recorded at to the next. It is not a journey he is known to have made.")
        summary = f"Assumed: {gap} year{'s' if gap > 1 else ''} apart. {round(tv['miles'])} miles, {tv['days_text']} for {PARTY[party]['name'].lower()}"
    else:
        cls, cls_text = 5, ("Assumption. Both records fall in the same year. Their order within the year is not known, and no text says he went from one to the other." if a.get("act") or b.get("act") else
                            "Assumption. Both records fall in the same year and the texts put them in this order, but none says he went straight from one to the other.")
        summary = f"Assumed: same year. {round(tv['miles'])} miles, {tv['days_text']} for {PARTY[party]['name'].lower()}"
    note = "What would overturn it: a record that puts him somewhere else between the two, or a different site for either end."
    if na != a["name"] or nb != b["name"]:
        note += " A site here is disputed, so the route uses the first site proposed."
    joined.append(dict(id=f"g{n_assumed:02d}", a=a["id"], b=b["id"], cls=cls, cls_text=cls_text, summary=summary, note=note, time=None, assumed=True, gap_years=gap, party=party, only_one=True,
                       routes=[dict(id="v1", label="", why="", places=[na, nb], miles=round(t.miles([pa, pb]), 1), coords=[pa, pb], kinds=["assumed"], travel=tv)]))
    print(f"  g{n_assumed:02d}  {party:7} {tv['miles']:6.1f} miles {tv['days']:5.2f} days  {gap:2} years  {na} to {nb}")
legs = joined + [l for l in legs if l not in joined]
fit = [(l, r["travel"]) for l in legs for r in l["routes"] if r["travel"]["fits"] is not None]
travel_finding = (f"All {len(chain)} places in Britain that can be put on the map are joined in order of time: {len(recorded)} journeys the texts record and {n_assumed} assumed links. "
                  f"Where a text gives the time between two stops, the travel model can be tested: it fits for {sum(x['fits'] for _, x in fit)} of {len(fit)} lines.")
print(f"  {travel_finding}")

# ---- dated acts with no place of issue: assumed at the royal estate nearest his last known stop -----------------
court_acts = None
if acts_rows:
    estates = []
    for name, ref, why, *pt in ACTS["estates"]:
        gid, c = drawn_at(ref, *pt)
        if c:
            estates.append(dict(name=name, c=c, gid=gid, why=why, acts=[]))
    loose = []
    for r in acts_rows:
        if r["fate"] or r["spurious"] or r["y1"] is None or r["y1"] < 849 or r["y2"] - r["y1"] > 3 or not r["source"].startswith("S ") or "?" in r["date"] or r["place_type"].startswith(("issued here", "event place")):
            continue
        before = [s for s in chain if s["year"] <= r["y1"]]
        last = before[-1] if before else chain[0]
        land = next(([x[1], x[2]] for x in ACTS["land"] if x[0] in r["place"]), None)
        if not land:
            problems.append(f"acts: {r['source']}: the land {r['place']!r} has no rough point in trail/alfred-acts.json"); continue
        e = min((x for x in estates if not x.get("near_land")), key=lambda x: t.miles([x["c"], land]))
        if t.miles([e["c"], land]) > ACTS["far_miles"]:
            name = re.split(r"[,(]| and ", r["place"])[0].strip()
            e = next((x for x in estates if x["name"] == name), None)
            if not e:
                e = dict(name=name, c=land, gid=None, acts=[], near_land=True, why=f"The texts do not call it one. No royal estate they name lies within {ACTS['far_miles']} miles of this land, so the court is assumed near the land itself; the point is rough.")
                estates.append(e)
        act = dict(date=r["date"], y1=r["y1"], kind=r["kind"], land=r["place"], source=r["source"], quote=r["quote"], trust=r["authenticity"], archive=r["archive_kept_by"], copy=r["surviving_copy"], witnesses=r["witnesses"],
                   last=last["id"], last_year=last["year"], miles=round(t.miles([e["c"], usual(last)[0]])), far=round(t.miles([e["c"], land])))
        e["acts"].append(act); loose.append(act)
    estates = [e for e in estates if e["acts"]]
    for e in estates:
        e["acts"].sort(key=lambda x: x["y1"])
    court_acts = dict(why=ACTS["court_why"], estates=estates,
                 finding=(f"The table of his own acts has {len(acts_rows)} records. {len(act_stops)} put him at a place and time not on the trail before, and are added to it. "
                          f"{sum(r['spurious'] for r in acts_rows)} are forgeries and are left out. {len(loose)} are dated but do not say where he was: each is assumed at the royal estate nearest the land granted, or near the land itself where no such estate lies within 40 miles."))
    print(f"  {court_acts['finding']}")
    for e in estates:
        print(f"  assumed at {e['name']:12} " + "; ".join(f"{a['date'][:12]} {a['source']}" for a in e["acts"]))

# ---- the Danish armies, year by year, from the Chronicle ---------------------------------------------------------
DANES = json.load(open(f"{ROOT}/trail/alfred-danes.json", encoding="utf-8"))
dane_names = {}
for l in open(f"{ROOT}/gazetteer/GB-places.txt", encoding="utf-8"):
    c = l.split("\t")
    if c[6] in "PA":
        dane_names.setdefault(c[1].lower(), []).append((int(c[0]), [round(float(c[5]), 5), round(float(c[4]), 5)]))
camps = []
for k in DANES["camps"]:
    checked += 1
    if not t.quote_in(k["quote"], TEXT["asc"]):
        problems.append(f"danes: {k['year']} {k['place']}: not found word for word in the Chronicle: {k['quote'][:60]}")
    near = sorted((t.miles([k["at"], g[1]]), g) for g in dane_names.get(k["name"].lower(), []))
    found = near and near[0][0] <= 3
    if not found and not k.get("rough"):
        problems.append(f"danes: {k['name']!r} is not in the gazetteer within 3 miles of the point given")
    camps.append(dict(army=k["army"], year=k["year"], printed=k["printed"], place=k["place"], drawn_at=k["name"], gid=near[0][1][0] if found else None, c=near[0][1][1] if found else k["at"],
                      rough=k.get("rough", ""), what=k["what"], quote=k["quote"]))
danes = dict(note=DANES["note"], camps=camps, line=[k["c"] for k in camps if k["army"] == "great"], line_years=[k["year"] for k in camps if k["army"] == "great"],
             finding=f"The Chronicle places a Danish army at {len(camps)} camps, forts and sieges in Britain between {camps[0]['year']} and {camps[-1]['year']}. {sum(k['army'] == 'great' for k in camps)} belong to the first great army, whose camps are joined in the order of the annals.")
print(f"\nDANISH ARMIES\n  {danes['finding']}")

# ---- heat of the fighting -------------------------------------------------------------------------------------
heat = []
for sid, (kind, w) in TRAVEL["fights"].items():
    s = by_id[sid]; pts = [k["c"] for k in s["candidates"]] or [s["c"]]
    heat += [dict(c=p, w=round(w / len(pts), 3), kind=kind, year=s["year"], stop=sid) for p in pts]
    if s["year"] == 871 and kind == "battle":
        k = TRAVEL["skirmishes_871"]
        heat += [dict(c=x["c"], w=round(x["w"] * k["weight"] / len(pts), 3), kind="skirmish", year=871, stop=sid) for p in pts for x in viagem.raid_points(p, k["reach"], LAND, step=4)]
for sid, k in TRAVEL["raids"].items():
    heat += [dict(c=x["c"], w=round(x["w"] * 0.5, 3), kind="raid", year=by_id[sid]["year"], stop=sid) for x in viagem.raid_points(by_id[sid]["c"], k["used"], LAND)]
print(f"\nHEAT\n  {len(heat)} points: " + ", ".join(f"{sum(h['kind'] == k for h in heat)} {k}" for k in sorted({h['kind'] for h in heat})))

# ---- his ealdormen and thanes: where the records put them --------------------------------------------------------
THANE_DIR = f"{ROOT}/documents/alfred/thanes"
thanes = None
if os.path.exists(f"{THANE_DIR}/thane_sightings.csv"):
    rows = list(csv.DictReader(open(f"{THANE_DIR}/thane_sightings.csv", encoding="utf-8-sig")))
    DRAWN = json.load(open(f"{ROOT}/trail/alfred-thanes-places.json", encoding="utf-8"))["places"]
    names = {}
    for l in open(f"{ROOT}/gazetteer/GB-places.txt", encoding="utf-8"):
        c = l.split("\t")
        if c[6] in "PSAL":
            names.setdefault(c[1].lower(), []).append((int(c[0]), [round(float(c[5]), 5), round(float(c[4]), 5)]))

    def years(d):
        """(first, last) year of a date as the table writes it: 878, 878-10-19, 871x877, before 867 (first year 0)."""
        d = d.split(" for ")[-1].strip()      # "'835' for 871x899": the year written, then the years it can be
        m = re.match(r"(before )?(\d{3,4})(?:x(\d{3,4}))?", d)
        return (0 if m[1] else int(m[2]), int(m[3] or m[2])) if m else (None, None)

    spots, unplaced, court = {}, [], 0
    for r in rows:
        y1, y2 = years(r["date"])
        if y1 is None:
            problems.append(f"thanes: no year in the date {r['date']!r} of {r['person']}")
        if r["source_file"] and not os.path.exists(f"{ROOT}/documents/{r['source_file']}"):
            problems.append(f"thanes: {r['person']}, {r['source']}: the file {r['source_file']} is not in the collection")
        sight = dict(person=r["person"], role=r["role"], date=r["date"], y1=y1, y2=y2, exact=r["date_exact_or_range"], kind=r["kind"], source=r["source"], quote=r["quote"], trust=r["authenticity"],
                     archive=r["archive_kept_by"], copy=r["surviving_copy"], drafted=r["drafted_by"], witnesses=r["witnesses"], place=r["place"])
        if not r["place"]:
            court += 1; unplaced.append(sight); continue
        if r["place"] not in DRAWN:
            problems.append(f"thanes: the place {r['place']!r} has no entry in trail/alfred-thanes-places.json"); continue
        d = DRAWN[r["place"]]
        if not d:
            unplaced.append(sight); continue
        if r["place"] not in spots:
            if d[0].startswith("@"):
                gid, c, name = None, by_id[d[0][1:]]["c"], by_id[d[0][1:]]["place"]
            else:
                near = sorted((t.miles([(d[1], d[2]), g[1]]), g) for g in names.get(d[0].lower(), []))
                if not near or near[0][0] > 3:
                    problems.append(f"thanes: {d[0]!r} is not in the gazetteer within 3 miles of the point given"); continue
                gid, c, name = near[0][1][0], near[0][1][1], d[0]
            spots[r["place"]] = dict(place=r["place"], drawn_at=name, gid=gid, c=c, note=d[3] if len(d) > 3 else "", sightings=[], ties=[])
        spots[r["place"]]["sightings"].append(sight)
    # a tie: a man recorded within 3 miles of one of Alfred's own stops in a year that covers the stop's year
    n_ties = 0
    for sp in spots.values():
        for s in stops:
            pts = [p["c"] for p in t.placings(s)]
            if not pts or s["abroad"] or min(t.miles([sp["c"], p]) for p in pts) > 3:
                continue
            who = sorted({x["person"] for x in sp["sightings"] if x["y1"] and x["y1"] <= s["year"] <= x["y2"] and not x["kind"].startswith("held land") and x["y2"] - x["y1"] <= 3})
            if who:
                sp["ties"].append(dict(stop=s["id"], who=who)); s.setdefault("with", []).extend(dict(person=w, at=sp["place"]) for w in who); n_ties += len(who)
    kinds = lambda k: "held" if k.startswith(("held", "given land", "lost land")) else "died" if k.startswith(("died", "buried")) else "fought" if "fought" in k else "there"
    men = {}
    for x in [y for sp in spots.values() for y in sp["sightings"]] + unplaced:
        m = men.setdefault(x["person"], dict(name=x["person"], role=x["role"], n=0, placed=0)); m["n"] += 1; m["placed"] += bool(x["place"] and DRAWN.get(x["place"]))
    for sp in spots.values():
        ks = {kinds(x["kind"]) for x in sp["sightings"]}
        sp["mark"] = "fought" if "fought" in ks else "there" if "there" in ks else "died" if "died" in ks else "held"
    # a trail for each man recorded at two or more places with dates: his places in order of time, joined by the travel model
    trails = {}
    for name in men:
        seen = sorted(((x["y2"], x["y1"], sp) for sp in spots.values() for x in sp["sightings"]
                       if x["person"] == name and x["y1"] and x["y2"] - x["y1"] <= 3 and kinds(x["kind"]) != "held"), key=lambda v: v[:2])
        path = []
        for y2, y1, sp in seen:
            if not path or path[-1][1] is not sp:
                path.append((y2, sp))
        if len(path) > 1:
            legs_ = []
            for (ya, a), (yb, b) in zip(path, path[1:]):
                fought = any(x["person"] == name and "fought" in x["kind"] for x in b["sightings"])
                tv = travel(a["c"], b["c"], "riders" if fought else "court")
                legs_.append(dict(a=a["drawn_at"], b=b["drawn_at"], ya=ya, yb=yb, party=PARTY[tv["party"]]["name"], miles=tv["miles"], days=tv["days_text"], coords=tv["coords"]))
            trails[name] = legs_; men[name]["trail"] = len(path)
    print(f"  trails for {len(trails)} men: " + "; ".join(f"{n} ({len(v) + 1} places)" for n, v in sorted(trails.items(), key=lambda kv: -len(kv[1]))[:12]))
    thanes = dict(trails=trails, spots=sorted(spots.values(), key=lambda x: x["place"]), unplaced=unplaced, men=sorted(men.values(), key=lambda m: (-m.get("trail", 0), -m["n"], m["name"])),
                  finding=(f"The records name {len(men)} men around him in {len(rows)} sightings. {sum(len(sp['sightings']) for sp in spots.values())} of them can be put on the map, at {len(spots)} places. "
                           f"{court} put a man at court as a witness without saying where the court was, and {len(unplaced) - court} name a place that cannot be drawn. "
                           f"{n_ties} sightings fall at one of his own stops in the year of that stop."),
                  note=("From the table of sightings in the collection, made from charters, the Chronicle, Asser and Æthelweard's chronicle of about 980. A witness to a charter was present when it was granted; "
                        "a man who held land at a place was not thereby there. Men who share a name were told apart with the PASE database where it could be done. "
                        "A sighting dated to a span of more than three years is not used to tie a man to one of the king's stops."))
    print(f"\nTHANES\n  {thanes['finding']}")
    for sp in thanes["spots"]:
        for tie in sp["ties"]:
            print(f"  tie: {sp['place'][:34]:34} with his stop {tie['stop']:10} {', '.join(tie['who'])}")

# ---- order in time, and an earliest and a latest day for every record ---------------------------------------------
DAYS = json.load(open(f"{ROOT}/trail/alfred-days.json", encoding="utf-8"))
RAW = {s["id"]: s for s in TRAIL["stops"]}
N, HOW = dias.day_no, dict(text="The text gives the day, or counts the days.", reckoned="Reckoned here from Easter or from another record.", modern="The day comes from a modern writer, not from the texts.",
                           season="The text names a season; the months are an assumption.", year="The text gives the year only.", span="The text gives no year, only limits.")


def first_span(s):
    """(earliest day, latest day, how, why, sources) of a stop, before the ties between records narrow it."""
    e = DAYS["spans"].get(s["id"])
    if e:
        if e["how"] not in HOW:
            problems.append(f"days: {s['id']}: unknown way of dating {e['how']!r}")
        return (*dias.span(e["lo"], e.get("hi")), e["how"], e["why"], cite(e.get("src", []), s["id"]))
    if s.get("act"):
        if len(s["date_iso"]) == 10:
            return (*dias.span(s["date_iso"]), "text", "The charter gives the day.", [])
        y = [int(x) for x in re.findall(r"\d{3,4}", s["label_date"])]
        return (N(y[0], 1, 1), N(y[-1], 12, 31), "year" if len(y) == 1 else "span", "The charter gives the year only." if len(y) == 1 else "The charter can be dated only to these years.", [])
    e = RAW[s["id"]].get("easter")
    if e and "week" in e:
        a, b = t.week_after_easter(e["year"], e["week"]); n = e.get("plus", 0)
        return (N(*t.add_days(a, n)), N(*t.add_days(b, n)), "reckoned", s["date_note"], [])
    if e:
        day = N(e["year"], *t.easter_julian(e["year"]))
        return (day, day, "reckoned", s["date_note"], [])
    return (*dias.span(f"{s['year']:04d}"), "year", "The text gives the year only.", [])


for k in DAYS["spans"]:
    if k not in by_id:
        problems.append(f"days: unknown stop {k!r}")
first = {s["id"]: first_span(s) for s in stops}
ties, in_chain = [], {}
for ch in DAYS["chains"]:
    for a, b in zip(ch["records"], ch["records"][1:]):
        ties.append((a["id"], b["id"], b.get("least", 1), b.get("most", 10 ** 6)))
    for r in ch["records"]:
        in_chain[r["id"]] = ch["id"]
        for k in ("says", "base_says"):
            if k in r:
                checked += 1
                if not t.quote_in(r[k], TEXT[r["src"]]):
                    problems.append(f"days: {ch['id']}, {r['id']}: not found word for word in {SRC[r['src']]['short']}: {r[k][:70]}")
try:
    spans = dias.tighten({k: v[:2] for k, v in first.items()}, ties)
except ValueError as e:
    problems.append(f"days: {e}"); spans = {k: v[:2] for k, v in first.items()}
order = [i for g in GROUPS if g["title"] != "Time not known" for i in g["stops"]]
stay_of = {r["id"]: r.get("stay", 0) for ch in DAYS["chains"] for r in ch["records"]}
print("\nDAYS (earliest and latest day of every record, in the order of the trail)")
for s in stops:
    lo, hi = spans[s["id"]]; _, _, how, why, srcs = first[s["id"]]
    if (lo, hi) != first[s["id"]][:2] and how == "year":
        how, why = "reckoned", "Reckoned from the record before it."
    s.update(n=order.index(s["id"]) + 1 if s["id"] in order else None, lo=dias.iso(lo), hi=dias.iso(hi), days=hi - lo + 1, when=dias.span_words(lo, hi), how=how, how_text=HOW.get(how, ""),
             days_why=why, days_src=srcs, stay=stay_of.get(s["id"], 0), chain=in_chain.get(s["id"]))
for i in order:
    s = by_id[i]
    print(f"  {s['n']:2} {i:22} {s['lo']} to {s['hi']}  {s['how']:9} {s['when']}")

# ---- the six questions of each stop ---------------------------------------------------------------------------------
WHY = json.load(open(f"{ROOT}/trail/alfred-why.json", encoding="utf-8"))
for k in WHY["stops"]:
    if k not in by_id:
        problems.append(f"why: unknown stop {k!r}")
n_why = 0
for s in stops:
    rows = WHY["stops"].get(s["id"])
    if rows is None and s.get("act"):
        rows = dict(why=[s["what"]], against=["Nobody: a grant of land."], unknown=["Why the court was at this place, and the road to it."])
        if s.get("act_witnesses"):
            rows["with"] = ["Those the charter lists as witnesses: " + " Another list: ".join(s["act_witnesses"]) + "."]
    if rows is None:
        problems.append(f"why: {s['id']} has no answers in trail/alfred-why.json"); rows = {}
    s["why"] = []
    for k, label in WHY["rows"].items():
        text, *qs = rows.get(k, [WHY["silent"]])
        for q in qs:
            checked += 1; n_why += 1
            if q[1] not in TEXT or not t.quote_in(q[0], TEXT[q[1]]):
                problems.append(f"why: {s['id']}, {k}: not found word for word in {SRC.get(q[1], {}).get('short', q[1])}: {q[0][:70]}")
        s["why"].append(dict(k=k, label=label, text=text, quotes=qs, silent=k not in rows))
print(f"\nWHY\n  six questions for each of {len(stops)} stops, resting on {n_why} quotations")

# ---- how long may lie between two records joined by an assumed link ------------------------------------------------
CLOSE = 49      # an assumed link is drawn as a way only where at most this many days can lie between the two records
for l in legs:
    lo, hi = spans[l["a"]], spans[l["b"]]
    most = hi[1] - lo[0]
    l["most_days"] = most
    l["close"] = not l.get("assumed") or most <= CLOSE
    l["gap_text"] = (f"at most {most} days" if most <= CLOSE else f"up to {round(most / 30.4)} months" if most < 550 else f"up to {round(most / 365.25)} years") + " can lie between the two records"
    if l.get("assumed") and not l["close"]:
        l["cls_text"] += f" No way is drawn on the first view, because {l['gap_text']}."

# ---- runs of records the texts tie together: every calendar that fits, and where each puts him day by day -------------
chains = []
print("\nCALENDARS")
for ch in DAYS["chains"]:
    recs = [dict(r, lo=spans[r["id"]][0], hi=spans[r["id"]][1]) for r in ch["records"]]
    total = dias.calendars(recs)
    if not total:
        problems.append(f"days: no calendar fits the run {ch['id']}"); continue
    a, b = recs[0]["lo"], recs[-1]["hi"] + recs[-1].get("stay", 0)
    days = {dias.iso(d): [[k[0], k[1], k[2] if len(k) > 2 else None, n] for k, n in dias.shares(recs, d)[0]] for d in range(a, b + 1)}
    chains.append(dict(id=ch["id"], title=ch["title"], note=ch["note"], total=total, first=dias.iso(a), last=dias.iso(b), days=days,
                       records=[dict({k: r[k] for k in ("id", "least", "most", "stay", "base", "says", "base_says", "src", "where", "about") if k in r}, lo=dias.iso(r["lo"]), hi=dias.iso(r["hi"])) for r in recs]))
    print(f"  {ch['id']}: {len(recs)} records, {total} calendars fit, {len(days)} days from {dias.words(a)} to {dias.words(b)}")

# ---- outside those runs: the stretches of his life over which the answer does not change, and the guess ----------------
guessable = [dict(id=s["id"], lo=spans[s["id"]][0], hi=spans[s["id"]][1], c=None if s["abroad"] else usual(s)[0]) for s in stops]
courts = [dict(year=a["y1"], name=e["name"], c=e["c"], source=a["source"]) for e in (court_acts["estates"] if court_acts else []) for a in e["acts"]]
BORN, DIED = N(849, 1, 1), spans["death"][1]
segs = [dict(a=dias.iso(x["a"]), b=dias.iso(x["b"]), has=x["has"], prev=x["prev"], next=x["next"],
             guess={k: v for k, v in x["guess"].items() if v is not None}) for x in dias.segments(guessable, courts, BORN, DIED)]
loo = dias.leave_one_out(guessable, courts)
kind = lambda x: ("a record of the same year" if x["rule"] == "that year" else "a charter of that year, court assumed" if x["rule"] == "court" else
                  "the nearest record, within a month" if x["days_off"] <= 31 else "the nearest record, within a year" if x["days_off"] <= 366 else "the nearest record, more than a year away")
quart = lambda xs: (dias.median(sorted(xs)[:len(xs) // 2] or xs), dias.median(xs), dias.median(sorted(xs)[(len(xs) + 1) // 2:] or xs))
by_kind = []
for k in dict.fromkeys(map(kind, loo)):
    xs = [x["miles"] for x in loo if kind(x) == k]
    by_kind.append(dict(rule=k, n=len(xs), median=round(dias.median(xs), 1), worst=max(xs)))
q1, med, q3 = quart([x["miles"] for x in loo])
error = dict(rows=[dict(x, day=dias.iso(x["day"])) for x in loo], n=len(loo), median=round(med, 1), q1=round(q1, 1), q3=round(q3, 1), worst=max(x["miles"] for x in loo), by=by_kind,
             text=(f"How far off the guess is was measured, not assumed. Each of the {len(loo)} records that can be placed and is dated to a year or closer was hidden in turn, and its place guessed from all the others by the same rules. "
                   f"The guess fell a median of {round(med)} miles from the place the record gives; half of them fell between {round(q1)} and {round(q3)} miles, and the worst {round(max(x['miles'] for x in loo))} miles. "
                   "So a guess on this page means about that part of the country, never that place."))
print(f"\nGUESS\n  {len(segs)} stretches of days. {error['text']}")
for b in by_kind:
    print(f"  {b['n']:2} guessed from {b['rule']:44} median {b['median']:6.1f} miles, worst {b['worst']:6.1f}")

# ---- between two records a few days apart: the ground he could have reached ---------------------------------------------
print("\nGROUND HE COULD REACH")
for lid, allowed in DAYS["reach"]["legs"].items():
    l = next((x for x in legs if x["id"] == lid), None)
    if not l:
        problems.append(f"days: reach: unknown line {lid!r}"); continue
    r, P = l["routes"][0], PARTY[l["party"]]
    days = min(allowed, spans[l["b"]][1] - spans[l["a"]][0] - by_id[l["a"]]["stay"])
    pts = COUNTRY.reach(*r["coords"], P, days)
    k = max(1, math.ceil(math.sqrt(len(pts) / 1500)))
    thin = [p for p in pts if all(v % k == 0 for v in COUNTRY.cell_of(p))]
    l["reach"] = dict(days=days, party=P["name"], cell=k, leave=dias.iso(spans[l["a"]][0] + by_id[l["a"]]["stay"]), arrive=dias.iso(spans[l["b"]][1]), places=r["places"], cells=thin)
    print(f"  {lid:6} {days:2} days for {P['name'].lower():28} {len(pts):6} points within reach, {len(thin):5} kept (one every {k} miles)  {r['places'][0]} to {r['places'][1]}")
    if not thin:
        problems.append(f"days: reach: no ground is within reach for {lid}")

# ---- the index of people: Alfred, the kings, bishops and Danish leaders the texts name, and his ealdormen and thanes -------
PEOPLE = json.load(open(f"{ROOT}/trail/alfred-people.json", encoding="utf-8"))
camp_at = {(k["year"], k["place"]): k for k in camps}
slug = lambda name: re.sub(r"[^a-z0-9]+", "-", name.lower().replace("æ", "ae").replace("þ", "th").replace("ð", "th")).strip("-")
iso2 = lambda lo, hi: dict(lo=dias.iso(lo), hi=dias.iso(hi), when=dias.span_words(lo, hi))
people = [dict(id="alfred", name="Alfred", also=["Ælfred", "Alfred the Great", "King Alfred"], role="king of the West Saxons 871 to 899", kind="alfred",
               seen=[dict(iso2(*spans[i]), c=usual(by_id[i])[0], place=by_id[i]["label"], what=by_id[i]["title"], stop=i, n=by_id[i]["n"]) for i in [*order, *[x for g in GROUPS if g["title"] == "Time not known" for x in g["stops"]]]])]
for p in PEOPLE["people"]:
    seen = []
    for x in p["seen"]:
        checked += 1
        if not t.quote_in(x["q"], TEXT[x["src"]]):
            problems.append(f"people: {p['name']}, {x['year']}: not found word for word in {SRC[x['src']]['short']}: {x['q'][:70]}")
        lo, hi = dias.span(f"{x['year']:04d}"); c, place, rough = None, "", ""
        if "stop" in x:
            st_ = by_id.get(x["stop"])
            if not st_:
                problems.append(f"people: {p['name']}: unknown stop {x['stop']!r}"); continue
            c, place, (lo, hi) = usual(st_)[0] or st_["c"], st_["label"], spans[st_["id"]]
        elif "camp" in x:
            k = camp_at.get(tuple(x["camp"]))
            if not k:
                problems.append(f"people: {p['name']}: no Danish camp {x['camp']}"); continue
            c, place = k["c"], k["place"]
        elif "at" in x:
            _, c = drawn_at(*x["at"]); place = x["at"][0]
        elif "far" in x:
            c, place, rough = x["far"][1:], x["far"][0], "a rough point, outside the gazetteer"
        if "span" in x:
            lo, hi = dias.span(*x["span"])
        seen.append(dict(iso2(lo, hi), c=c, place=place, rough=rough, what=x["what"], quote=x["q"], src=x["src"], where=x["where"], stop=x.get("stop")))
    people.append(dict(id=p["id"], name=p["name"], also=p["also"], role=p["role"], kind=p["kind"], seen=sorted(seen, key=lambda v: (v["lo"], v["hi"]))))
if camps:
    people.append(dict(id="danish-army", name="The Danish army", also=["the heathen army", "the great army", "the army", "Danes", "Vikings"], role="the armies the Chronicle follows from camp to camp, 865 to 896", kind="army",
                       seen=[dict(iso2(*dias.span(f"{k['year']:04d}")), c=k["c"], place=k["place"], rough=k["rough"], what=k["what"] if k["army"] == "great" else f"{k['army']}: {k['what']}",
                                  quote=k["quote"], src="asc", where=f"annal {k['printed']}") for k in sorted(camps, key=lambda k: k["year"])]))
if thanes:
    def man_span(x):
        m = re.match(r"(\d{3,4})-(\d\d)-(\d\d)", x["date"])
        if m:
            return (N(int(m[1]), int(m[2]), int(m[3])),) * 2
        return N(x["y1"] or max(x["y2"] - 10, 800), 1, 1), N(x["y2"], 12, 31)
    for m in thanes["men"]:
        rows = [(x, sp) for sp in thanes["spots"] for x in sp["sightings"] if x["person"] == m["name"]] + [(x, None) for x in thanes["unplaced"] if x["person"] == m["name"]]
        seen = [dict(iso2(*man_span(x)), c=sp["c"] if sp else None, place=sp["drawn_at"] if sp else (x["place"] or "at court; the record does not say where"), what=x["kind"], quote=x["quote"],
                     source=x["source"], trust=x["trust"], open_start=not x["y1"]) for x, sp in rows if x["y2"]]
        people.append(dict(id="m-" + slug(m["name"]), name=m["name"], also=[], role=m["role"], kind="ealdorman" if re.search(r"dux|ealdorman|alderman", m["role"]) else "thane", man=m["name"],
                           seen=sorted(seen, key=lambda v: (v["lo"], v["hi"]))))
if len({p["id"] for p in people}) != len(people):
    problems.append("people: two people share an id")
print(f"\nPEOPLE\n  {len(people)} people in the index: Alfred, {sum(p['kind'] in ('king', 'bishop') for p in people)} kings, queens and churchmen, {sum(p['kind'] == 'dane' for p in people)} Danish leaders, the Danish army, "
      f"{sum(p['kind'] in ('ealdorman', 'thane') for p in people)} of his men. {sum(len(p['seen']) for p in people)} sightings, {sum(bool(x['c']) for p in people for x in p['seen'])} with a place.")
day_model = dict(note=DAYS["note"], seasons=DAYS["seasons"], born=dias.iso(BORN), died=dias.iso(DIED), how=HOW, chains=chains, segments=segs, error=error, reach_note=DAYS["reach"]["note"], close_days=CLOSE,
                 share_note="Every calendar that fits the texts is counted as equally likely. That is an assumption: the texts give no ground for preferring one day to another.",
                 guess_note="Outside a run of tied records the place is not known. The guess follows three rules in order: a record dated to that year; a charter of that year, with the court assumed at the nearest royal estate; the record nearest in time.")

# ---- old maps to lay under the trail ------------------------------------------------------------------------
overlays = []
print("\nOLD MAPS UNDER THE TRAIL")
for name, cid, title, author in TRAIL["overlays"]:
    o = overlay(ROOT, CAT[cid], name, title, author); overlays.append(o)
    print(f"  {name}: {o['points']} public points, typical error {o['error_km']:.2f} km, worst {o['error_max_km']:.2f} km")

# ---- write --------------------------------------------------------------------------------------------------
# ---- what the Roman roads come to -----------------------------------------------------------------------------
ways = [(l, r, r["by_road"]) for l in legs for r in l["routes"] if "by_road" in r]
n_steady, n_none = sum(w["steady"] for *_, w in ways), sum(w["coords"] is None for *_, w in ways)
served = [f"{by_id[l['a']]['name']} to {by_id[l['b']]['name']}" for l in legs if any("by_road" in r for r in l["routes"]) and all(r["by_road"]["steady"] for r in l["routes"])]
far = sorted({(round(NET.nearest(s["c"])[1], 1), s["place"]) for s in stops if s["in_line"] and s["c"] and s["c_is"] != "middle"}, reverse=True)
far = [f"{name} ({one(mi)} miles)" for mi, name in far if mi >= 4]
src = ROMAN["source"]
roman = dict(file="roman-roads.geojson", source=src, lines=len(ROMAN["features"]), miles=ROMAN["miles"], by_certainty=ROMAN["by_certainty"], count_used=1.5,
             finding=(f"Of the {len(ways)} lines that join stops in order, the Roman roads of the dataset give a steady way for {n_steady}"
                      + (f" ({'; '.join(served)})" if served else "") + f". For {n_none} no road helps at all, and for {len(ways) - n_steady - n_none} the way changes with how open country is counted."
                      + (f" Stops that lie far from any road of the dataset: {'; '.join(far)}." if far else "")))
print(f"\nROMAN ROADS\n  {roman['finding']}")
if not n_steady or n_steady + n_none > len(ways):
    problems.append("the ways by Roman roads do not add up")

marked = [s for s in stops if s["c"]]
n_cand = sum(len(s["candidates"]) for s in stops)
count = {k: sum(s["site"] == k for s in stops) for k in TRAIL["sites"]}
finding = (f"The texts give {len(stops)} places and events. {len(marked)} have a marker on the map. For {count['disputed']} the site is disputed, "
           f"and {count['unknown']} name no place or a place now lost. {TRAIL['finding_more']}")
method = [
    ["Stops.", f"Each stop quotes the words that put him there. All {checked} quotations were checked by program, word for word, against the texts in the collection. The Chronicle is read in Ingram's translation of 1823, whose place-names are often not the ones used today, so both are given."],
    ["Two marks.", "The grade says how well the text shows he was there. It says nothing of where the place is. That is the second mark: site known, probable, disputed or unknown. A stop with no certain site gets a marker with a question mark, or no marker at all."],
    ["Dates.", "Years are kept as printed. Where modern writers give another year it is shown first, with the printed year in brackets: for his last war this translation's years run a year later than the first of the two years modern writers give. Days that hang on Easter are reckoned by the rule of the old calendar, which puts Easter on 15 April in 871 and on 23 March in 878."],
    ["Lines.", "A coloured line joins two stops where a text gives the order and the time between them. A grey line is an assumption: it joins one record to the next in order of time where no text says he made that journey. Where a site is disputed a recorded journey has one line for each proposal, and an assumed one uses the first site proposed. The straight line, the least possible distance, is kept as a figure and can be switched on."],
    ["Travel model.", "No road survey exists for his century, so each line is the way a travelling party would find quickest over the ground as this page models it: Roman roads where they serve, open country elsewhere, forest, marsh and moor slower. " + " ".join(f"{v['name']}: {v['per_day']} miles a day on a road; a mile of open country counts as {v['slow']['open']}, of moor {v['slow']['moor']}, of forest {v['slow']['forest']}, of marsh {v['slow']['marsh']}. {v['why']}" for v in PARTY.values()) + " " + TRAVEL["note"]],
    ["Ground.", TRAVEL["ground_note"] + " Land is told from sea by whether a named place of the gazetteer lies within 3 miles, since no coastline is in the collection; water under 6 miles wide, such as the Severn above Avonmouth, is therefore not seen."],
    ["Heat.", "The heat shows fighting he took part in. A battle or siege is placed at its site, shared between the proposals where the site is disputed. " + TRAVEL["skirmishes_871"]["why"] + " " + TRAVEL["raids"]["athelney"]["why"] + " The heat of raids and skirmishes shows where they could have reached, not where they happened."],
    ["Roman roads.", f"No survey of roads exists for his century. The roads drawn are Roman ones, from {src['name']}: {src['title']}, version {src['version']} ({src['by']}; {src['licence']}). {src['period']} {src['britain']} "
                     "Many Roman roads were still used in the ninth century, but the file does not say which, and it holds no ridgeway or Saxon army path. A road here is a road he could have used, no more."],
    ["Ways by road.", "For each line the program seeks the quickest way that goes straight across country to a Roman road, along the roads, and straight to the stop, joining and leaving the roads once. "
                      "A mile of open country is counted as 1.5 miles of road. That figure is an assumption, not a measurement, so each way is worked again at 1.25 and at 2. "
                      "A way is called steady, and drawn on the first view, only when the smallest of the three counts of miles on the roads is at least seven tenths of the largest. "
                      "Lines that show the order only are given no way."],
    ["Days.", "Every record has an earliest and a latest day in the old calendar. Where the text gives a day or counts days from Easter, the span is short; where it gives a year, the span is the year. The battles of 871 are counted in nights by the Chronicle and fixed to days of the month by the feast of the bishop who fell at Meretun, 22 March; the source is named on each card. " + DAYS["seasons"]],
    ["Day by day.", day_model["share_note"] + " Where the texts tie records together, as in 871 and 878, every calendar that fits is counted and the page says in how many of them he is at each place on a chosen day. " + DAYS["reach"]["note"]],
    ["Guess.", day_model["guess_note"] + " " + error["text"]],
    ["Not done.", "No person has checked these readings. The modern placings come from the pages named on each card, read online in December 2026; most of the scholars' own books are in copyright and not in the collection. Later sources, such as Æthelweard and the Burghal Hidage, were not used. The Old English and Latin are put into plain words by the builder of this page, not by a scholar."]]
box = [s["c"] for s in marked if not s["abroad"]] + [k["c"] for s in stops for k in s["candidates"]]
exports = [["export/alfred-stops.csv", "Stops with quotations (CSV)"], ["export/alfred.geojson", "Everything on the map (GeoJSON)"]]
lines_note = ("The thick line is the way by the travel model. A dashed line is straight and gives the least possible miles. A thinner solid line is the way by Roman roads alone. "
              "Whether he took any of these ways is not recorded.")
out = dict(id=TRAIL["id"], person=TRAIL["person"], title=TRAIL["title"], scope=TRAIL["scope"], finding=finding, lines="straight", lines_note=lines_note, roman=roman,
           travel=dict(finding=travel_finding, note=TRAVEL['note'], parties=PARTY, sources=TRAVEL['speed_sources'], raids=TRAVEL['raids']), ground=dict(note=TRAVEL['ground_note'], areas=AREAS), heat=heat, thanes=thanes, court=court_acts, danes=danes, days=day_model, people=people, why_rows=WHY["rows"], grades=TRAIL["grades"], sites=TRAIL["sites"],
           sources={k: {x: v[x] for x in ("short", "title", "imprint", "kind", "url", "edition")} for k, v in SRC.items()},
           stops=stops, groups=GROUPS, legs=legs, overlays=overlays, exports=exports, method=method,
           bbox=[min(c[0] for c in box), min(c[1] for c in box), max(c[0] for c in box), max(c[1] for c in box)])
json.dump(out, open(f"{ROOT}/site/public/trail-alfred.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))

os.makedirs(f"{ROOT}/site/public/export", exist_ok=True)
full = lambda k: f"{SRC[k]['title']} ({SRC[k]['imprint']})"
proposed = lambda s: "; ".join(f"{k['name']} ({k['c'][0]}, {k['c'][1]}): {k['who']} [{SRC[k['src']]['short']}]" for k in s["candidates"])
with open(f"{ROOT}/site/public/export/alfred-stops.csv", "w", encoding="utf-8-sig", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["order", "stop", "period", "title", "place_as_printed", "place_today", "site_status", "site_note", "marker_lon", "marker_lat", "marker_stands_for", "geonames_ids", "proposed_sites",
                "proposals_up_to_miles_apart", "year", "date_shown", "date_as_printed", "date_sortable", "date_note", "grade", "grade_meaning", "what", "quotation", "plain_rendering_not_a_published_translation",
                "source", "where_in_source", "source_url", "what_it_proves", "limits", "joined_by_a_line", "number_in_order_of_time", "earliest_day_old_calendar", "latest_day_old_calendar", "how_dated", "note_on_the_days"])
    order = [i for g in GROUPS for i in g["stops"]]
    for n, i in enumerate(order, 1):
        s = by_id[i]
        for q in s["quotes"]:
            w.writerow([n, s["id"], s["group"], s["title"], s["printed_place"], s["place"] or "", TRAIL["sites"][s["site"]][0], s["site_text"], *(s["c"] or ["", ""]),
                        ("the middle of the proposed sites" if s["c_is"] else s["marker_at"] or s["place"]) if s["c"] else "no marker", " ".join(map(str, s["gids"])), proposed(s), s["spread_miles"] or "",
                        s["year"], s["date_shown"], s["date_printed"], s["date_iso"], s["date_note"], s["grade"], TRAIL["grades"][s["grade"]][0], s["what"], q[0], q[3] if len(q) > 3 else "",
                        full(q[1]), q[2], SRC[q[1]]["url"], s["proves"], s["limits"], "yes" if s["in_line"] else "no", s["n"] or "", s["lo"], s["hi"], s["how_text"], s["days_why"]])
fc = [feature("Point", s["c"], kind="stop", marker_stands_for="the middle of the proposed sites, not a proposal" if s["c_is"] else s["marker_at"] or s["place"],
              **{k: s[k] for k in ("id", "title", "place", "printed_place", "grade", "year", "date_shown", "date_printed", "what", "limits", "in_line")}, site_status=TRAIL["sites"][s["site"]][0], site_note=s["site_text"],
              geonames_ids=s["gids"], sources="; ".join(f"{SRC[q[1]]['short']}, {q[2]}" for q in s["quotes"])) for s in marked]
fc += [feature("Point", k["c"], kind="proposed_site", for_stop=s["id"], stop=s["title"], proposed=k["name"], who=k["who"], source=full(k["src"]), source_url=SRC[k["src"]]["url"], geonames_ids=k["gids"],
               status="a tradition, not a scholar's proposal" if k["tradition"] else "one proposal among several") for s in stops for k in s["candidates"]]
fc += [feature("LineString", r["coords"], kind="line_between_stops", journey=f"{by_id[l['a']]['name']} to {by_id[l['b']]['name']}", condition=r["label"], a=r["places"][0], b=r["places"][1], straight_miles=r["miles"],
               time_the_text_allows=l["time"]["says"], source=f"{SRC[l['time']['src']]['short']}, {l['time']['where']}",
               status="shows the order only, not a road" if l["cls"] == 4 else "a straight line between two placings: the least possible distance, not a road",
               by_roman_roads="" if "by_road" not in r else f"{r['by_road']['text']} {r['by_road']['check']}".strip()) for l in legs if l["time"] for r in l["routes"]]
fc += [feature("LineString", w["coords"], kind="way_by_roman_roads", journey=f"{by_id[l['a']]['name']} to {by_id[l['b']]['name']}", condition=r["label"], a=r["places"][0], b=r["places"][1],
               miles=w["miles"], miles_across_country_at_start=w["off_a"], miles_on_roman_roads=w["on_road"], miles_across_country_at_end=w["off_b"], miles_straight=r["miles"],
               roads_as_named_in_the_file=w["roads"], road_miles_by_certainty=w["by_certainty"], holds_steady="yes" if w["steady"] else "no",
               miles_and_road_miles_with_open_country_counted_as=w["counts"], roads_from=f"{src['title']}, version {src['version']}, doi {src['doi']}, {src['licence']}",
               status="a possible way, not a recorded one: the quickest by the Roman roads of the dataset with a mile of open country counted as 1.5 miles of road") for l, r, w in ways if w["coords"]]
fc += [feature("LineString", r["travel"]["coords"], kind="route_by_travel_model", journey=f"{by_id[l['a']]['name']} to {by_id[l['b']]['name']}", condition=r["label"], a=r["places"][0], b=r["places"][1],
               status="ASSUMED link between two records; not a journey he is recorded as making" if l.get("assumed") else "a recorded journey; the way itself is modelled, not recorded",
               years_between_the_two_records=l.get("gap_years", 0), party=PARTY[l["party"]]["name"], miles=r["travel"]["miles"], days_of_travel=r["travel"]["days"], miles_by_ground=r["travel"]["by_ground"],
               miles_straight=r["miles"], test_against_the_text=r["travel"]["check"], assumptions=TRAVEL["note"]) for l in legs for r in l["routes"]]
fc += [feature("Point", sp["c"], kind="sighting_of_one_of_his_men", person=x["person"], role=x["role"], date=x["date"], what=x["kind"], place_as_in_the_table=sp["place"], drawn_at=sp["drawn_at"], drawn_note=sp["note"],
               geonames_id=sp["gid"], source=x["source"], quotation=x["quote"], authenticity=x["trust"], archive=x["archive"], surviving_copy=x["copy"], witnesses=x["witnesses"]) for sp in (thanes["spots"] if thanes else []) for x in sp["sightings"]]
fc += [feature("Point", k["c"], kind="danish_army", army=k["army"], year=k["year"], annal_headed=k["printed"], place=k["place"], drawn_at=k["drawn_at"], geonames_id=k["gid"], rough_point=k["rough"], what=k["what"],
               quotation=k["quote"], source=full("asc")) for k in camps]
fc += [feature("LineString", l["coords"], kind="assumed_route_of_one_of_his_men", person=n, a=l["a"], b=l["b"], year_at_a=l["ya"], year_at_b=l["yb"], party=l["party"], miles=l["miles"], days=l["days"],
               status="ASSUMED: joins two dated records of the man in order of time by the travel model; no text records the journey") for n, ls in (thanes["trails"] if thanes else {}).items() for l in ls]
fc += [feature("Polygon", [[*a["ring"], a["ring"][0]]], kind="ground_assumed", ground=a["kind"], name=a["name"], why=a["why"], status=TRAVEL["ground_note"]) for a in AREAS]
json.dump({"type": "FeatureCollection", "name": TRAIL["title"], "note": f"{finding} {method[3][1]} {method[5][1]} Stops with no marker are in the CSV only.", "features": fc},
          open(f"{ROOT}/site/public/export/alfred.geojson", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

register(ROOT, 2, id=TRAIL["id"], person=TRAIL["person"], years=TRAIL["years"], file="trail-alfred.json")
print(f"\nWROTE trail-alfred.json ({os.path.getsize(f'{ROOT}/site/public/trail-alfred.json') // 1024} KB): {len(stops)} stops, {len(marked)} with a marker, {n_cand} proposed sites, "
      f"{len(recorded)} recorded journeys and {n_assumed} assumed links with {sum(len(l['routes']) for l in legs)} lines, {sum(bool(w['coords']) for *_, w in ways)} ways by Roman roads ({n_steady} steady), {len(overlays)} old maps, {checked} quotations checked")
print("PROBLEMS:" if problems else "No problems found.")
for p in problems:
    print("  -", p)
