"""Builds the trail shown in the site from the hand-read files in trail/.
Usage: python -I -X utf8 tools/montar_trilha.py
Reads:  trail/roads-1675.json, trail/hopkins-1645.json, the source text it cites, gazetteer/GB-places.txt,
        piloto/ocr and piloto/anot for the maps it uses, catalogo/mapas.csv
Writes: site/public/trail.json, site/public/export/hopkins-1645-stops.csv, site/public/export/hopkins-1645.geojson,
        and this person's line in site/public/trails.json (the list the person picker reads)
Prints: every check it makes (miles printed against miles on the map, headings read, places not found).
"""
import csv, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image
from rapidfuzz import fuzz
import trilha as t
from montagem import feature, gazetteer, overlay, register
Image.MAX_IMAGE_PIXELS = None

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = lambda p: json.load(open(os.path.join(ROOT, p), encoding="utf-8"))
ROADS, TRAIL = J("trail/roads-1675.json"), J("trail/hopkins-1645.json")
CAT = {r["id"]: r for r in csv.DictReader(open(f"{ROOT}/catalogo/mapas.csv", encoding="utf-8"))}
# Allowance added to the printed miles before a corridor is drawn, in miles: a quarter for each of the two places
# (the gazetteer gives a town's centre, not the spot of the mile mark) and a quarter more for each end whose
# mile was read off the strip's mile marks and not taken from its printed table.
PLACE, READ = 0.25, 0.25
OVERLAYS = [("1665-blaeu-essexia", "449", "Essex by Blaeu", "Joan Blaeu"), ("1665-blaeu-suffolcia", "451", "Suffolk by Blaeu", "Joan Blaeu")]
# Willdey's sheet of 1717 is a diagram of the same survey, not drawn to scale: it is used to check figures, not laid on the map.
DIAGRAM = dict(id="1717-willdey-roads", cat="210", title="A Map of the Roads of England, laid down according to Mr. Ogilby's survey", author="George Willdey", year=1717, region=[7100, 4300, 2400, 2600],
               agrees=[["Chelmsford", "28"], ["Braintree", "11"], ["Sudbury", "25"], ["Laneham", "32"], ["Edmunds Bury", "43"], ["Colchester", "50"], ["Maningtree", "59"], ["Ipswich", "68"], ["Wulpit", "55"]],
               note="Lavenham is 31 3/4 on the strip and 32 here; Woolpit is 54 3/4 on the strip and 55 here. The diagram gives whole miles.")
BOOK_YEARS = (1644, 1645)  # the years the Essex statements can belong to: sworn from March 1644/5 to May 1645, printed 1645
problems = []


def norm(s):
    return re.sub(r"[^a-z]", "", s.lower().replace("ſ", "s"))


GENERIC = {"street", "green", "great", "little", "heath", "parva", "smith"}


def label_scores(printed, mile, ocr, strips):
    """How well each text the reader saw matches this printed name, looking only on the ribbon that holds its mile."""
    ws = printed.split()
    words = [norm(printed)] + [norm(w) for w in ws if len(norm(w)) >= 5 and norm(w) not in GENERIC] + [norm(a + b) for a, b in zip(ws, ws[1:])]
    x0, y0, x1, y1 = next(s[:4] for s in strips if s[4] <= mile <= s[5])
    out = []
    for i, o in enumerate(ocr):
        text = norm(o["t"])
        if len(text) < 4 or not (x0 <= o["x"] <= x1 and y0 <= o["y"] <= y1) or re.match(r"to[A-Z ]", o["t"].strip()) or text.endswith("hall"):  # "to Codnam" is a turning and "Glenham hall" a house, not the place
            continue
        sc = max(max(fuzz.ratio(w, text), fuzz.partial_ratio(w, text) - 5 if len(w) >= 6 and len(text) >= len(w) else 0) for w in words)
        if sc >= 80:
            out.append((sc, i))
    return out


need = {p["gid"] for r in ROADS["roads"] for p in r["points"] if p["gid"]} | {s["gid"] for s in TRAIL["stops"]} | {v[1] for v in TRAIL["hunt"]["places"].values()}
GEO = gazetteer(ROOT, need)
for g in need - set(GEO):
    problems.append(f"gazetteer id {g} not found")

# ---- roads -------------------------------------------------------------------------------------------------
net, node, roads, f_roads, f_corr, short = t.Network(), {}, [], [], [], 0
print("ROADS: printed miles against the straight line between the places (a road is never shorter than the straight line)")
for r in ROADS["roads"]:
    row = CAT[r["catalogue"]]
    W, H = Image.open(f"{ROOT}/piloto/img/{r['map']}.jpg").size
    ocr = J(f"piloto/ocr/{r['map']}.json")
    pts, cand, taken, seen = [], [], set(), {}
    for k, p in enumerate(r["points"]):
        cand += [(sc, k, i) for sc, i in label_scores(p["printed"], t.printed_miles(p["mile"]), ocr, r["strips"])]
    for sc, k, i in sorted(cand, reverse=True):  # best matches first; a text on the image stands for one place only
        if k not in seen and i not in taken:
            seen[k] = ocr[i]; taken.add(i)
    for k, p in enumerate(r["points"]):
        o = seen.get(k)
        q = dict(printed=p["printed"], mile=p["mile"], mi=t.printed_miles(p["mile"]), read=p["from"], side=p["side"], modern=p["modern"], gid=p["gid"], note=p.get("note", ""))
        if p["gid"] in GEO:
            q["c"] = GEO[p["gid"]][1]
        if o:
            q.update(x=round(o["x"]), y=round(o["y"]), w=round(o["w"]), seen=o["t"])
        pts.append(q)
    on = [p for p in pts if p["side"] == "on" and "c" in p]
    segs = []
    for a, b in zip(on, on[1:]):
        printed, straight = b["mi"] - a["mi"], t.miles([a["c"], b["c"]])
        slack = 2 * PLACE + READ * ((a["read"] == "strip") + (b["read"] == "strip"))
        ring = t.corridor(a["c"], b["c"], printed + slack)
        short += straight > printed
        segs.append(dict(a=a["modern"], b=b["modern"], printed=printed, straight=round(straight, 2), allowance=slack, fits=ring is not None))
        net.add(a["modern"], b["modern"], printed, "surveyed", road=r["id"])
        node[a["modern"]], node[b["modern"]] = a["c"], b["c"]
        if ring:
            f_corr.append(feature("Polygon", [ring], kind="corridor", road=r["id"], plate=r["plate"], a=a["modern"], b=b["modern"], printed_miles=printed, straight_miles=round(straight, 2), allowance_miles=slack))
        else:
            problems.append(f"plate {r['plate']}: {a['printed']} to {b['printed']} is printed as {printed} miles but the places are {straight:.2f} miles apart in a straight line, more than the allowance of {slack}")
        print(f"  plate {r['plate']:>2}  {a['printed'][:22]:22} {b['printed'][:22]:22} printed {printed:5.2f}  straight {straight:5.2f}  allowance {slack:.2f}  {'ok' if straight <= printed else 'ok with allowance' if ring else 'DOES NOT FIT'}")
    tot_p, tot_s = on[-1]["mi"] - on[0]["mi"], sum(s["straight"] for s in segs)
    print(f"  plate {r['plate']:>2}  whole stretch used: printed {tot_p:.2f}, joined straight {tot_s:.2f} ({100 * tot_s / tot_p:.0f}%)")
    f_roads.append(feature("LineString", [p["c"] for p in on], kind="road", road=r["id"], plate=r["plate"], title=r["title"], survey=1675, edition=1780,
                           geometry_note="places named on the strip, in order, joined by straight lines; the real road winds between them", source=row["pagina"]))
    roads.append(dict(id=r["id"], plate=r["plate"], title=r["title"], year=1675, edition=1780, zero=r["from_mile_zero"], table=r["table"], notes=r["notes"], page=row["pagina"],
                      list_no=row["lista"], iiif=row["imagem_iiif"], w=W, h=H, points=pts, segments=segs, printed_miles=tot_p, straight_miles=round(tot_s, 2),
                      found_on_strip=sum("x" in p for p in pts)))
    print(f"  plate {r['plate']:>2}  names found on the image by the text reader: {roads[-1]['found_on_strip']} of {len(pts)}; not found: {', '.join(p['printed'] for p in pts if 'x' not in p) or 'none'}")
    print("            matched as: " + "; ".join(f"{p['printed']} = {p['seen']!r}" for p in pts if "x" in p))

links = []
for l in TRAIL["links"]:
    for k in ("a", "b"):
        if l.get("gid_" + k):
            node[l[k]] = GEO[l["gid_" + k]][1]
    mi = round(t.miles([node[l["a"]], node[l["b"]]]), 2)
    net.add(l["a"], l["b"], mi, "computed", road="link")
    links.append(dict(a=l["a"], b=l["b"], miles=mi, why=l["why"]))
    f_roads.append(feature("LineString", [node[l["a"]], node[l["b"]]], kind="link", a=l["a"], b=l["b"], straight_miles=mi, why=l["why"],
                           geometry_note="no surveyed road known here: a straight line between the two places, shorter than any real track"))

# ---- stops --------------------------------------------------------------------------------------------------
stops = []
for s in TRAIL["stops"]:
    d = s.get("date") or s.get("before")
    shown = t.show_date(*s["date"]) if s.get("date") else ("before " + t.show_date(*s["before"]) if s.get("before") else "no date")
    stops.append(dict(id=s["id"], title=s.get("title", s["place"]), place=s["place"], printed_place=s["printed_place"], gid=s["gid"], c=GEO[s["gid"]][1], grade=s["grade"], in_line=s["in_line"],
                      place_uncertain=bool(s.get("place_uncertain")), date_shown=shown, date_iso=t.iso(*d) if d else "", date_exact=bool(s.get("date")),
                      date_printed=s["date_printed"], date_note=s["date_note"], what=s["what"], quotes=s["quotes"], proves=s["proves"], limits=s["limits"]))
by_id = {s["id"]: s for s in stops}

# ---- the hunt's places, from the headings of the source ----------------------------------------------------
src = TRAIL["sources"][TRAIL["hunt"]["source"]]
page, hunt, unplaced = "", {}, []
for line in open(os.path.join(ROOT, src["file"]), encoding="utf-8"):
    line = line.strip()
    m = re.fullmatch(r"\[p\. (\d+)\]", line)
    if m:
        page = "p. " + m[1]
    if not re.match(r"The (Information|Examination|Confession|Testimony) of ", line):
        continue
    place, d = t.heading_place(line), t.printed_date(line)
    if place not in TRAIL["hunt"]["places"]:
        unplaced.append((page, line))
        continue
    modern, gid = TRAIL["hunt"]["places"][place]
    h = hunt.setdefault(modern, dict(place=modern, gid=gid, c=GEO[gid][1], printed=[], entries=[], note=""))
    if place not in h["printed"]:
        h["printed"].append(place)
    h["note"] = h["note"] or TRAIL["hunt"]["notes"].get(place, "")
    fix = t.slip_of_the_press(d[0], BOOK_YEARS) if d else None
    h["entries"].append(dict(heading=line, page=page, date_iso=t.iso(fix or d[0], *d[1:]) if d else "", date_shown=(t.show_date(*d) + (f" [for {fix}]" if fix else "")) if d else "date lost in the scan",
                             note=f"The year is printed {d[0]}, a slip of the press for {fix}. The book was printed in 1645 and its other headings run from March to May of that year." if fix else ""))
for h in hunt.values():
    h["entries"].sort(key=lambda e: e["date_iso"] or "9")
print(f"\nHUNT: {sum(len(h['entries']) for h in hunt.values())} headings name a place, in {len(hunt)} places; {len(unplaced)} headings name none")
for h in hunt.values():
    print(f"  {h['place']:16} as printed {h['printed']}  {list(dict.fromkeys(e['date_shown'] for e in h['entries']))}")

# ---- journeys -----------------------------------------------------------------------------------------------
legs = []
print("\nJOURNEYS")
for leg in TRAIL["legs"]:
    a, b = by_id[leg["from"]], by_id[leg["to"]]
    if "routes" in leg:
        found = [(r, net.quickest(a["place"], b["place"], via=r["via"])) for r in leg["routes"]]
    else:
        found = [(dict(id=f"r{i + 1}", label="The surveyed road" if i == 0 else f"Another surveyed road {i}", why=""), r) for i, r in enumerate(net.alternatives(a["place"], b["place"]))]
    out = []
    for spec, r in found:
        if r is None:
            problems.append(f"{leg['id']} {spec['id']}: no road joins these places")
            continue
        sv, cp = r["by_kind"].get("surveyed", 0), r["by_kind"].get("computed", 0)
        plates = [x for x in dict.fromkeys(s[3] for s in r["segs"]) if x != "link"]
        out.append(dict(id=spec["id"], label=spec["label"], why=spec["why"], places=r["places"], surveyed_miles=sv, straight_link_miles=round(cp, 2), miles=round(sv + cp, 2),
                        days=round(t.days(sv + cp, TRAIL["speed"]["miles_per_day"]), 1), plates=[next(x["plate"] for x in roads if x["id"] == p) for p in plates],
                        coords=[node[p] for p in r["places"]], kinds=[s[2] for s in r["segs"]]))
        print(f"  {leg['id']} {spec['id']:11} {sv + cp:6.2f} miles ({sv:.2f} surveyed, {cp:.2f} straight link)  {' > '.join(r['places'])}")
    legs.append(dict(id=leg["id"], a=leg["from"], b=leg["to"], cls=leg["class"], note=leg["note"], routes=out, only_one=len(out) == 1 and "routes" not in leg))

# ---- old maps to lay under the trail ------------------------------------------------------------------------
overlays = []
print("\nOLD MAPS UNDER THE TRAIL")
for name, cid, title, author in OVERLAYS:
    overlays.append(overlay(ROOT, CAT[cid], name, title, author))
    o = overlays[-1]
    print(f"  {name}: {o['points']} public points, typical error {o['error_km']:.2f} km, worst {o['error_max_km']:.2f} km")

row = CAT[DIAGRAM["cat"]]
diagram = dict({k: DIAGRAM[k] for k in ("id", "title", "author", "year", "region", "agrees", "note")}, iiif=row["imagem_iiif"], page=row["pagina"], list_no=row["lista"])
nseg = sum(len(r["segments"]) for r in roads)
checks = dict(stretches=nseg, shorter_than_straight=short, not_fitting=sum(not s["fits"] for r in roads for s in r["segments"]),
              printed_miles=sum(r["printed_miles"] for r in roads), straight_miles=round(sum(r["straight_miles"] for r in roads), 1))
print(f"\nCHECK: {nseg} stretches, {checks['printed_miles']} printed miles against {checks['straight_miles']} joined straight; {short} stretches are printed shorter than the straight line, {checks['not_fitting']} still do not fit with the allowance")

# ---- the trial of the laser survey of the ground, if tools/terreno.py has been run -----------------------------
terrain = J("trail/terrain/trial.json") if os.path.exists(f"{ROOT}/trail/terrain/trial.json") else None
if terrain:
    print("\nGROUND BY LASER SURVEY (trial)")
    for x in terrain["trials"]:
        print(f"  {x['title']}: path {x['path_miles']} miles, straight {x['straight_miles']}, printed {x['printed_miles']}")
        if not os.path.exists(f"{ROOT}/site/public/{x['image']}"):
            problems.append(f"the picture of the ground for {x['id']} is missing: run tools/terreno.py")
else:
    print("\nNo trial of the laser survey found (tools/terreno.py not run): the site will not show one.")

# ---- write --------------------------------------------------------------------------------------------------
allc = np.array([s["c"] for s in stops if s["grade"] != "E"] + [c for r in legs for x in r["routes"] for c in x["coords"]])
out = dict(id=TRAIL["id"], person=TRAIL["person"], title=TRAIL["title"], scope=TRAIL["scope"], finding=TRAIL["finding"], speed=TRAIL["speed"], grades=TRAIL["grades"],
           sources={k: {x: v[x] for x in ("short", "title", "imprint", "kind", "url", "edition")} for k, v in TRAIL["sources"].items()},
           stops=stops, hunt=dict(what=TRAIL["hunt"]["what"], source=TRAIL["hunt"]["source"], places=list(hunt.values()), unplaced=len(unplaced)),
           exports=[["export/hopkins-1645-stops.csv", "Stops with quotations (CSV)"], ["export/hopkins-1645.geojson", "Everything on the map (GeoJSON)"]],
           roads=roads, reading=ROADS["reading"], miles_note=ROADS["miles"], allowance=dict(place=PLACE, read=READ), checks=checks, diagram=diagram, links=links, legs=legs, overlays=overlays, terrain=terrain,
           geo=dict(roads={"type": "FeatureCollection", "features": f_roads}, corridors={"type": "FeatureCollection", "features": f_corr}),
           bbox=[round(float(v), 4) for v in (*allc.min(0), *allc.max(0))])
json.dump(out, open(f"{ROOT}/site/public/trail.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))

os.makedirs(f"{ROOT}/site/public/export", exist_ok=True)
with open(f"{ROOT}/site/public/export/hopkins-1645-stops.csv", "w", encoding="utf-8-sig", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["stop", "place_modern", "place_as_printed", "geonames_id", "lon", "lat", "place_is_uncertain", "date_as_printed", "date_shown", "date_sortable", "date_note", "grade", "grade_meaning",
                "what", "quotation", "source", "page", "source_url", "what_it_proves", "limits", "joined_by_a_line"])
    for s in stops:
        for q, k, pg in s["quotes"]:
            S = TRAIL["sources"][k]
            w.writerow([s["id"], s["place"], s["printed_place"], s["gid"], *s["c"], "yes" if s["place_uncertain"] else "no", s["date_printed"], s["date_shown"], s["date_iso"], s["date_note"], s["grade"],
                        TRAIL["grades"][s["grade"]][0], s["what"], q, f"{S['title']} ({S['imprint']})", pg, S["url"], s["proves"], s["limits"], "yes" if s["in_line"] else "no"])
fc = [feature("Point", s["c"], kind="stop", **{k: s[k] for k in ("id", "place", "printed_place", "gid", "grade", "date_shown", "date_iso", "date_printed", "what", "limits", "in_line", "place_uncertain")},
              sources="; ".join(f"{TRAIL['sources'][k]['short']}, {pg}" for _, k, pg in s["quotes"])) for s in stops]
fc += [feature("Point", h["c"], kind="hunt_place", place=h["place"], gid=h["gid"], as_printed=", ".join(h["printed"]), headings=len(h["entries"]),
               dates="; ".join(dict.fromkeys(e["date_shown"] for e in h["entries"])), source=src["title"], note="Hopkins is not named in these headings except at Manningtree") for h in hunt.values()]
fc += f_roads + f_corr
fc += [feature("LineString", r["coords"], kind="possible_route", journey=f"{by_id[l['a']]['place']} to {by_id[l['b']]['place']}", route=r["label"], why=r["why"], miles=r["miles"],
               surveyed_miles=r["surveyed_miles"], straight_link_miles=r["straight_link_miles"], days_at_20_miles=r["days"], plates=r["plates"], through=" > ".join(r["places"]),
               status="a possibility, not a record") for l in legs for r in l["routes"]]
fc += [feature("LineString", x["coords"], kind="path_laid_by_the_ground_trial", stretch=x["title"], miles=x["path_miles"], straight_miles=x["straight_miles"], printed_miles=x["printed_miles"],
               wet_metres=x["wet_metres"], ground=f"{terrain['source']['name']}, {terrain['source']['by']}, fetched {x['fetched']}", licence=terrain["source"]["licence"],
               method=f"quickest way on foot ({terrain['method']['speed']}) over cells of about {terrain['method']['cell_m'][0]} m; ground below {terrain['method']['wet_below_m']} m or with no reading taken as wet and {terrain['method']['wet_slow']:g} times slower",
               status="a trial of a method on today's ground, not a record of a road") for x in (terrain["trials"] if terrain else [])]
json.dump({"type": "FeatureCollection", "name": TRAIL["title"], "note": f"{TRAIL['finding']} Roads: {ROADS['what']} {ROADS['reading']}", "features": fc},
          open(f"{ROOT}/site/public/export/hopkins-1645.geojson", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

register(ROOT, 1, id=TRAIL["id"], person=TRAIL["person"], years="1645", file="trail.json")
print(f"\nWROTE trail.json ({os.path.getsize(f'{ROOT}/site/public/trail.json') // 1024} KB), {len(stops)} stops, {len(roads)} roads, {len(f_corr)} corridor pieces, {len(legs)} journeys, {len(overlays)} old maps")
print("PROBLEMS:" if problems else "No problems found.")
for p in problems:
    print("  -", p)
