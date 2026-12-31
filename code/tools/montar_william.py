"""Builds William the Conqueror's trail for the site from the hand-read file trail/william.json.
Usage: python -I -X utf8 tools/montar_william.py
Reads:  trail/william.json (stops by the rows of the table, dates, legs, crossings, people: all read by hand);
        documents/william/william_acts.csv and the texts it cites (another thread's files: read, never written);
        trail/sea.json (read only: the marks of time of his two timed crossings, so that his trail and the sea page reckon them alike);
        gazetteer/GB-, FR-, BE-, JE- and GG-places.txt; trail/alfred-travel.json (who travels, how fast, over what ground:
        all of it assumption, shared with Alfred's page); site/public/roman-roads.geojson (Britain) and
        trail/roman/download/itinere_roads.gpkg, from which the Roman roads of northern France are cut here
Writes: site/public/trail-william.json, site/public/roman-roads-channel.geojson, site/public/export/william-stops.csv,
        site/public/export/william.geojson, and this person's line in site/public/trails.json
Prints: every check it makes (rows of the table accounted for, quotations found word for word, feast days reckoned, places found,
        the miles and days of each way by land and by sea).
Every check is made before anything is written. With any problem it writes nothing, registers nothing and ends with exit code 1.
"""
import csv, json, math, os, re, sys, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dias, eras, mar, passagem, romanas, travessia, viagem
import trilha as t
from baixar_estradas import DEST as GPKG, check as check_roads_file
from montagem import feature, register

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRAIL = json.load(open(f"{ROOT}/trail/william.json", encoding="utf-8"))
SRC = TRAIL["sources"]
ROWS = list(csv.DictReader(open(os.path.join(ROOT, TRAIL["table"]), encoding="utf-8-sig")))
LEAD = TRAIL["lead"]
N, one, mid = dias.day_no, lambda x: f"{x:.1f}", passagem.mid
problems, found = [], 0
TEXT = {}          # each held text below the notes of whoever copied it, by the marks its source gives in the hand file
for _k, _v in SRC.items():
    try:
        TEXT[_k] = t.body(open(os.path.join(ROOT, _v["file"]), encoding="utf-8").read(), **_v["body"])
    except (KeyError, TypeError, ValueError) as e:
        problems.append(f"source {_k}: its text could not be set apart from the collector's notes ({e!r})")
fold = lambda s: "".join(c for c in unicodedata.normalize("NFD", s.lower()) if not unicodedata.combining(c))
slug = lambda s: re.sub(r"[^a-z0-9]+", "-", fold(s)).strip("-")
thin = lambda cs, n=9: [[round(v, 4) for v in c] for c in (cs if len(cs) <= n else [cs[round(i * (len(cs) - 1) / (n - 1))] for i in range(n)])]


def said(q, k, what):
    """Looks for a quotation in its text, word for word; counts it when it stands there and reports it when it does not."""
    global found
    if k not in TEXT:
        problems.append(f"{what}: a quotation cites {k!r}, which has no text in the collection")
    elif not t.quote_in(q, TEXT[k]):
        problems.append(f"{what}: not found word for word in {SRC[k]['short']}: {q[:80]}")
    else:
        found += 1


# ---- the table of his acts: which text a row rests on, and where in it ------------------------------------------------------
FILE_KEYS = {}
for _k, _v in SRC.items():
    FILE_KEYS.setdefault(os.path.basename(_v["file"]), []).append(_k)
WHERE = dict(asc=(r"Anglo-Saxon Chronicle (\d{4})", "annal {}"), flor=(r"Florence of Worcester (\d{4})", "under {}"), ord1=(r"Orderic Vitalis (book .+)", "{}"), ord2=(r"Orderic Vitalis (book .+)", "{}"),
             wp=(r"\((Giles [^)]+)\)", "{}"), ships=(r"\((Giles [^)]+)\)", "{}"), bt=(r"\((Fowke [^)]+)\)", "{}"), reg=(r"Regesta I (nos?\. .+)", "{}"), itin=(r"Davis 1913 itinerary, (citing .+)", "{}"),
             wpf=(r"\((Giles [^)]+)\)", "{}"), wj=(r"Gesta Normannorum Ducum (VII ch\. .+)", "book {}"), flor0=(r"Florence of Worcester (\d{4})", "under {}"), asc51=(r"Anglo-Saxon Chronicle (\d{4})", "annal {}"),
             regf=(r"Regesta I (nos?\. .+)", "{}"))
CALENDAR = {"reg", "regf"}          # the sources that are Davis's calendar of the charters: a list of names from one of them is a list of witnesses as he gives it
if len(ROWS) != TRAIL["table_rows"]:
    problems.append(f"the table has {len(ROWS)} rows; the hand file was read against {TRAIL['table_rows']}")


def row_src(i):
    """(source key, where in it) for row i of the table, counted from 1."""
    r = ROWS[i - 1]
    keys = FILE_KEYS.get(os.path.basename(r["source_file"]), [])
    if not keys:
        problems.append(f"row {i}: its file {r['source_file']!r} is not among the sources of the hand file")
        return None, r["source"]
    k = ("ships" if r["source"].startswith("Ship List") else "wp") if len(keys) > 1 else keys[0]
    if k not in WHERE:
        problems.append(f"row {i}: no rule says where in {k!r} a row stands")
        return k, r["source"]
    m = re.search(WHERE[k][0], r["source"])
    return k, WHERE[k][1].format(m[1]) if m else r["source"]


SLIPS = TRAIL["scan_slips"]          # rows whose words are quoted as the scan reads, with a misreading that is said beside them
for _k in SLIPS:
    if not 1 <= int(_k) <= len(ROWS):
        problems.append(f"scan_slips: there is no row {_k} in the table")
short_of = lambda k: SRC[k]["short"] if k in SRC else "a text that is not among the sources"


def quoted(i):
    """Row i of the table as a quotation: [words, source key, where in it], with the note on the scan where there is one."""
    k, wh = row_src(i)
    return [ROWS[i - 1]["quote"], k, wh + (f"; {SLIPS[str(i)]}" if str(i) in SLIPS else "")]


def names_of(text):
    """A list of names of the table as it is told: each name as the hand file has it where the hand file corrects the table's."""
    return "; ".join(y.strip() for x in text.split(";") for y in TRAIL["witness_names"].get(x.strip(), x.strip()).split(";"))


spurious = lambda r: r["authenticity"].startswith(("SPURIOUS", "doubtful"))
per_davis = lambda r: "per Davis" in r["place_type"]
for i, r in enumerate(ROWS, 1):
    said(r["quote"], row_src(i)[0], f"row {i} of the table")
used = [i for s in TRAIL["stops"] for i in s["rows"]]
aside = {int(k): v for k, v in TRAIL["rows_not_stops"].items()}
lost = sorted(set(range(1, len(ROWS) + 1)) - set(used) - set(aside))
twice = sorted(set(used) & set(aside))
if lost or twice:
    problems.append(f"rows of the table not accounted for: {lost}; rows both used and set aside: {twice}")
print(f"TABLE\n  {len(ROWS)} rows. {len(set(used))} make the stops, {len(aside)} are told elsewhere (crossings, the fleet), {sum(map(spurious, ROWS))} rest on charters marked forged or doubtful, "
      f"{sum(map(per_davis, ROWS))} are Davis's own placings.")

# ---- places: the gazetteers of both shores ------------------------------------------------------------------------------------
CCS, BOX = ("GB", "FR", "BE", "JE", "GG"), (-7.0, 47.0, 4.6, 57.3)
NAMES, POINTS = {}, []
for cc in CCS:
    NAMES[cc] = {}
    for l in open(f"{ROOT}/gazetteer/{cc}-places.txt", encoding="utf-8"):
        c = l.split("\t")
        lon, lat = float(c[5]), float(c[4])
        NAMES[cc].setdefault(c[1].lower(), []).append((int(c[0]), [round(lon, 5), round(lat, 5)], c[6]))
        if c[6] and c[6] in "PSALVR" and BOX[0] < lon < BOX[2] and BOX[1] < lat < BOX[3]:
            POINTS.append((lon, lat, c[6], c[1], int(c[14] or 0)))
PLACE = {}
print("\nPLACES")
for pid, p in TRAIL["places"].items():
    o = dict(id=pid, label=p.get("label") or p.get("name") or pid, name=p.get("name") or p.get("drawn_at", ""), cc=p.get("cc", "GB"), site=p.get("site", "known"), site_text=p.get("site_text", ""), gid=None, c=p.get("c"))
    if p.get("name"):
        near = sorted((cls != "P", t.miles([p["near"], pt]), gid, pt) for gid, pt, cls in NAMES[o["cc"]].get(p["name"].lower(), []) if t.miles([p["near"], pt]) <= 3)
        if not near:
            problems.append(f"place {pid}: {p['name']!r} is not in the gazetteer of {o['cc']} within 3 miles of the point given")
        else:
            o["gid"], o["c"] = near[0][2], near[0][3]
    if o["site"] not in TRAIL["sites"]:
        problems.append(f"place {pid}: unknown site status {o['site']!r}")
    if (o["site"] == "unknown") != (o["c"] is None):
        problems.append(f"place {pid}: the site is given as {o['site']}, which does not agree with its marker")
    if not o["site_text"]:
        o["site_text"] = f"The marker stands at {o['name']}." if o["name"] == o["label"] else f"The texts say {mid(o['label'])}. The marker stands at {o['name']}."
    PLACE[pid] = o
    print(f"  {pid:14} {o['cc']} {o['site']:9} {('%.4f, %.4f' % tuple(o['c'])) if o['c'] else 'no marker':20} {o['name']}" + (f"  (GeoNames {o['gid']})" if o["gid"] else ""))

# ---- stops ----------------------------------------------------------------------------------------------------------------------
HOW = dict(text="The text gives the day, or counts the days.", feast="The text names the feast; its day is reckoned by the rule of the old calendar.", reckoned="Reckoned here from another record.",
           modern="The day comes from a modern editor, not from the texts.", season="The text names a season; the days are an assumption.", month="The record gives the month only.",
           year="The text gives the year only.", span="The text gives limits, not a day.",
           dating="The text gives no year: the year is a modern dating, as the table of his acts gives it.")
SMALL = {"the", "and", "sur", "les", "mer", "near", "saint", "river", "mouth", "old", "new", "isle", "for"}
GROUPS = [dict(g, stops=list(g["stops"])) for g in TRAIL["groups"]]
group_of = {i: g["title"] for g in GROUPS for i in g["stops"]}
apart = {i for g in GROUPS if g.get("apart") for i in g["stops"]}
loose = [i for g in GROUPS if g.get("loose") for i in g["stops"]]          # dated only within a span of years: no place in the order, no line
order = [i for g in GROUPS if not g.get("apart") and not g.get("loose") for i in g["stops"]]
in_leg = {x for l in TRAIL["legs"] for x in (l["from"], l["to"])}
# What a stop shows, by the kind of its first row. A stop of the hand file that gives its own "proves" says it in its own words:
# that is how a stop is told whose rows do not bear the generic sentence (a calendar entry that is held, a place the record does not name).
PROVES = [(lambda r: per_davis(r), "That Davis's itinerary of 1913 gives this place and day for him. The source Davis cites is not in the collection, so his reading cannot be checked here."),
          (lambda r: r["place_type"].startswith("issued here"), "The record says where the act was done or the charter given, and names him as doing it or as present."),
          (lambda r: r["place_type"].startswith("summoned"), "That the knights were ordered to this place by this day. The writ does not say he was there."),
          (lambda r: "fleet assembly" in r["place_type"], "That his fleet lay here. The text does not name him at the place on any day."),
          (lambda r: r["place_type"].startswith("crossing"), "The text names this haven for his crossing."),
          (lambda r: True, "The text puts him at this place.")]
stops, first = [], {}
for s in TRAIL["stops"]:
    sid, P, rows = s["id"], PLACE.get(s["at"]), [ROWS[i - 1] for i in s["rows"]]
    if not P:
        problems.append(f"{sid}: unknown place {s['at']!r}"); continue
    words = set(re.findall(r"[a-z]{3,}", fold(P["label"] + " " + P["name"]))) - SMALL
    for i, r in zip(s["rows"], rows):
        if i not in s.get("unnamed_rows", ()) and not words & set(re.findall(r"[a-z]{3,}", fold(r["place"]))):
            problems.append(f"{sid}: row {i} of the table is at {r['place']!r}, which does not name {P['label']}")
    if s["grade"] not in TRAIL["grades"] or sid not in group_of:
        problems.append(f"{sid}: unknown grade, or in no period")
    if (s["grade"] == "E") != all(map(spurious, rows)) or (s["grade"] == "E") != any(map(spurious, rows)) or (s["grade"] == "E") != (sid in apart):
        problems.append(f"{sid}: grade E must go with charters marked forged or doubtful, all of them, and with the group kept apart")
    if (s["grade"] == "D") != all(map(per_davis, rows)) and "proves" not in s:
        problems.append(f"{sid}: grade D must go with rows that are Davis's own placings, and only with them, unless the stop says itself what it shows")
    if s["grade"] == "E" and "proves" in s:
        problems.append(f"{sid}: a stop of grade E shows nothing by itself and cannot say what it shows")
    quotes = [quoted(i) for i in s["rows"]] if "quote" not in s else []
    for q in ([s["quote"]] if "quote" in s else []) + s.get("quotes_more", []):
        said(q[0], q[1], sid); quotes.append(list(q))
    lo, hi = dias.span(s["lo"], s.get("hi"))
    if s["how"] not in HOW:
        problems.append(f"{sid}: unknown way of dating {s['how']!r}")
    why = s.get("why", "")
    y = dias.date_of(lo)[0]
    if s.get("feast"):
        em, ed = t.easter_julian(y); day = N(y, em, ed) + (49 if s["feast"] == "pentecost" else 0)
        if day != lo:
            problems.append(f"{sid}: {s['feast']} of {y} fell on {dias.words(day)} by the rule of the old calendar, not on {dias.words(lo)}")
        why = why or (f"Easter fell on {dias.words(day)}, reckoned by the rule of the old calendar." if s["feast"] == "easter" else f"Pentecost, seven weeks after Easter, fell on {dias.words(day)} by the rule of the old calendar.")
    elif s["how"] == "feast" and not why:
        if dias.date_of(lo)[1:] != (12, 25):
            problems.append(f"{sid}: dated by a feast that is neither named nor Christmas")
        why = "Christmas Day."
    first[sid] = (lo, hi, s["how"], why or HOW.get(s["how"], ""))
    kinds = list(dict.fromkeys(r["kind"] for r in rows))
    limits = " ".join(dict.fromkeys(f"{short_of(row_src(i)[0])}, {row_src(i)[1]}: {r['authenticity']}." + (f" Kept by {r['archive_kept_by']}." if r["archive_kept_by"] else "") + (f" Surviving copy: {r['surviving_copy']}." if r["surviving_copy"] else "")
                                    for i, r in zip(s["rows"], rows)))
    about, hy = [re.match(r"c\. (\d{4}) \(", r["date"]) for r in rows], dias.date_of(hi)[0]     # "about a year" and a year with a query are said as the table says them
    query = [re.match(r"(\d{4})\? \(", r["date"]) for r in rows]
    label_date = (dias.words(lo).replace(t.MONTHS[dias.date_of(lo)[1] - 1], t.MONTHS[dias.date_of(lo)[1] - 1][:3]) if lo == hi else f"about {about[0][1]}" if all(about) else f"{query[0][1]}?" if all(query) else
                  str(y) if hy == y else f"{y} or {hy}" if hy - y == 1 else f"{y} to {hy}")
    stops.append(dict(id=sid, name=P["label"], label=P["label"], title=s["title"], place=P["name"] or P["label"], printed_place=rows[0]["place"], gid=P["gid"], gids=[P["gid"]] if P["gid"] else [], c=P["c"], c_is="",
                      marker_at=P["name"] if P["name"] != P["label"] else "", abroad=False, cc=P["cc"], grade=s["grade"], in_line=sid in in_leg, place_uncertain=bool(P["c"]) and P["site"] != "known", site=P["site"],
                      site_text=P["site_text"], site_src=[], candidates=[], group=group_of.get(sid, ""), year=y, label_date=label_date, date_printed="", date_src=[],
                      date_note="The table of his acts dates it: " + "; ".join(dict.fromkeys(r["date"] for r in rows)) + ".",
                      what=s.get("what") or "The table of his acts has, for this place and time: " + "; ".join(kinds) + ".", quotes=quotes,
                      proves="Nothing by itself: the charter that gives this place and day is one its editor marks as forged or doubtful." if s["grade"] == "E" else s.get("proves") or next(text for test, text in PROVES if test(rows[0])),
                      limits=limits, limits_src=[], spread_miles=0, rows=s["rows"], own_stay=s.get("stay", 0), after_death=bool(s.get("after_death")), loose=sid in loose,
                      witnesses=[(i, r["witnesses"]) for i, r in zip(s["rows"], rows) if r["witnesses"] and not spurious(r)]))
by_id = {s["id"]: s for s in stops}
for i in loose:
    if i in by_id and (first[i][1] - first[i][0] <= dias.YEAR or i in in_leg):
        problems.append(f"{i}: a record kept out of the order must be dated more loosely than a year and stand at neither end of a recorded journey")
for a, b in zip(order, order[1:]):
    if first[a][0] > first[b][1]:
        problems.append(f"order: {a} cannot come before {b}: its earliest day is after the latest day of {b}")
marked = [s for s in stops if s["c"]]
print(f"\nSTOPS\n  {len(stops)} stops from the table: {len(marked)} with a marker, {sum(s['cc'] == 'GB' for s in marked)} of them in Britain and {sum(s['cc'] != 'GB' for s in marked)} on the continent; "
      f"{len(apart)} kept apart. By grade: " + ", ".join(f"{g} {sum(s['grade'] == g for s in stops)}" for g in TRAIL["grades"]))

# ---- the ground: land and sea, the Roman roads of both shores, the country as a traveller meets it -----------------------------
TRAVEL = json.load(open(f"{ROOT}/{TRAIL['travel']['from']}", encoding="utf-8"))
PARTY, AREAS = TRAVEL["parties"], TRAVEL["ground"]
ARRIVES, SEA = TRAIL["travel"]["arrives_as"], TRAIL["sea"]
for sid in [*ARRIVES, *TRAIL["travel"]["fights"]]:
    if sid not in by_id:
        problems.append(f"travel: unknown stop {sid!r}")
LAND = viagem.Land([(x, y) for x, y, *_ in POINTS], reach=3.0)
SHORE = viagem.Land([(x, y) for x, y, cls, *_ in POINTS if cls in "PA"], reach=3.0)      # for the sea, towns and parishes only: a lighthouse or a tunnel is not land
WATER = mar.Water(SHORE, cell=2.0, lat=50.5)
bad = check_roads_file(GPKG)
if bad:
    problems.append("the roads file is not the one published: " + "; ".join(bad))
ROMAN_GB = json.load(open(f"{ROOT}/site/public/roman-roads.geojson", encoding="utf-8"))
BOX_FR = (-5.2, 47.2, 3.4, 51.2)
continent = lambda p: p[1] < 50.0 + max(0.0, p[0] + 1.5) * 0.33      # south of the Channel: a line drawn by hand from the Lizard to the Strait of Dover
have = {f["properties"]["id"] for f in ROMAN_GB["features"]}
cut = [x for x in romanas.read(GPKG, BOX_FR) if f"{x['fid']}-{x['part']}" not in have and continent(x["line"][len(x["line"]) // 2]) and t.miles(x["line"]) * 1609.344 >= 1]
fr_features = [feature("LineString", [[round(v, 5) for v in p] for p in x["line"]], id=f"{x['fid']}-{x['part']}", name=x["name"], rank=x["rank"], certainty=x["certainty"], itinerary=x["itinerary"],
                       drawn_by=x["by"], cites=x["books"], note=x["note"], miles=round(t.miles(x["line"]), 1), shore="continent") for x in cut]
road_features = ROMAN_GB["features"] + fr_features
ROADS = [dict(name=f["properties"]["name"], certainty=f["properties"]["certainty"], line=f["geometry"]["coordinates"]) for f in road_features]
by_sure = {k: dict(lines=sum(f["properties"]["certainty"] == k for f in road_features), miles=round(sum(f["properties"]["miles"] for f in road_features if f["properties"]["certainty"] == k)))
           for k in sorted({f["properties"]["certainty"] for f in road_features})}
fr_sure = {k: sum(f["properties"]["certainty"] == k for f in fr_features) for k in sorted({f["properties"]["certainty"] for f in fr_features})}
src_roads = dict(ROMAN_GB["source"])
src_roads["britain"] += (f" For this page {len(fr_features):,} more lines were cut from the same file for the continent south of the Channel, between {BOX_FR[1]} and {BOX_FR[3]} north and {abs(BOX_FR[0])} west and {BOX_FR[2]} east: "
                         + ", ".join(f"{n:,} marked {k.lower()}" for k, n in fr_sure.items()) + ". They were not checked for making one network.")
for k in by_sure:
    if k not in src_roads["certainty"]:
        problems.append(f"the file marks roads {k!r}, a word the paper does not define")
channel_roads = {"type": "FeatureCollection", "name": "Roman roads of Britain and of the continent south of the Channel, from Itiner-e", "source": src_roads, "box_continent": BOX_FR, "features": road_features}
print(f"\nROMAN ROADS\n  {len(ROMAN_GB['features'])} lines of Britain and {len(fr_features)} cut for the continent ({fr_sure})")
COUNTRY = viagem.Country(LAND, AREAS, ROADS, cell=1.0, lat=51.0)
GROUND_WORD = dict(road="on Roman roads", open="over open country", forest="through forest", marsh="through marsh", moor="over moor")
NAMED = {}          # the named places of the gazetteers, for telling what a way passes
for x, y, cls, name, pop in POINTS:
    if cls == "P":
        NAMED.setdefault((int(x // 0.05), int(y // 0.03)), []).append((name, x, y, pop))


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
        near = sorted((-(pop > 0), t.miles([q, (x, y)]), name) for i in (cx - 1, cx, cx + 1) for j in (cy - 1, cy, cy + 1) for name, x, y, pop in NAMED.get((i, j), ()))
        near = [n for n in near if n[1] <= 1.25]
        if near and near[0][2] not in out and not any(fold(near[0][2]) in fold(k) or fold(k) in fold(near[0][2]) for k in skip):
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


WAYS = {}


def by_land(a, b, party, names, nights=None, towns=()):
    """The way the travel model gives a party between two points on one shore, with the words the site shows, told stretch by stretch.
    names are the labels of the two ends; towns the gazetteer names their markers stand at, so that neither is told as a place passed."""
    P = PARTY[party]
    if t.miles([a, b]) < 0.2:
        return dict(coords=[list(a)], miles=0.0, days=0.0, days_text="no journey", party=party, by_ground={}, roads=[], text="The two are at the same place.", check="", fits=None, directions=[], why_way="")
    key = (tuple(a), tuple(b), party)
    if key not in WAYS:
        WAYS[key] = COUNTRY.route(a, b, P)
    w = WAYS[key]
    by = {k: round(x, 1) for k, x in w["by_ground"].items() if round(x, 1)}
    parts = ", ".join(f"{one(by[k])} {GROUND_WORD[k]}" for k in GROUND_WORD if k in by)
    text = (f"{P['name']}: {one(sum(by.values()))} miles, {viagem.days_text(w['days'])} on the way at {P['per_day']} miles a day on a road. Of the miles, {parts}."
            + (f" Roads, by the names in the file: {', '.join(w['roads'][:6])}{' and others' if len(w['roads']) > 6 else ''}." if w["roads"] else ""))
    check, fits = "", None
    if nights is not None:
        fits = w["days"] <= nights + 0.25
        check = f"The text allows {nights} night{'s' if nights > 1 else ''}. The model needs {w['days']:.1f} days of travel, so it {'fits' if fits else 'does not fit: either the party was faster, or one of the two sites is wrong'}."
    lines = viagem.directions(viagem.stretches(w["steps"], least=1.0), mid(names[0]), mid(names[1]), lambda cs: passed(cs, [*names, *(x for x in towns if x)]), area_name)
    return dict(coords=[[round(x, 4) for x in c] for c in w["coords"]], miles=round(sum(by.values()), 1), days=round(w["days"], 2), days_text=viagem.days_text(w["days"]), party=party, by_ground=by, roads=w["roads"],
                text=text, check=check, fits=fits, directions=[dict(x, coords=thin(x["coords"])) for x in lines], why_way=why_this_way(a, b, P, w))


SAILS = {}


def sail(a, b, names):
    """The shortest way over the water between two markers: its line, sea miles, the straight miles of approach at each end,
    and its courses in words."""
    key = (tuple(a), tuple(b))
    if key not in SAILS:
        w = WATER.route(a, b, approach=15.0)
        runs = mar.courses(w["coords"])
        told = mar.courses_told(runs)          # whole sea miles that add up to the whole way, as the courses in a line do
        lines = [dict(n=i + 1, ground="sea", road=None, miles=round(r["nm"] / mar.NM_PER_MILE, 1), coords=thin(r["coords"]),
                      text=(f"From {mid(names[0])}, " if i == 0 else "") + f"{told[i]} sea miles {r['point']} over the water" + (f" to {mid(names[1])}." if i == len(runs) - 1 else ".")) for i, r in enumerate(runs)]
        SAILS[key] = dict(coords=[[round(x, 4) for x in c] for c in w["coords"]], nm=round(w["nm"], 1), miles=round(w["nm"] / mar.NM_PER_MILE, 1), approach=[round(x, 1) for x in w["approach"]], directions=lines,
                          courses=mar.courses_words(runs))
    return SAILS[key]


def sea_part(s, hours):
    """A way over the water as one part of a journey: its line, sea miles, hours at the pace taken, straight approaches and courses."""
    return dict(kind="sea", coords=s["coords"], nm=s["nm"], hours=hours, approach=s["approach"], courses=s["courses"])


# ---- the pace at sea: what his own two timed crossings need ----------------------------------------------------------------------
# The marks of time are kept in trail/sea.json, with the words they come from, and are reckoned here by the same rule as on the
# sea page (tools/passagem.py), so that the two pages cannot give the same crossing different hours.
SEA_PAGE = json.load(open(f"{ROOT}/trail/sea.json", encoding="utf-8"))
W_TIMES = SEA_PAGE["william_times"]
SEA_KEY = {v: k for k, v in SEA_PAGE["william"]["sources"].items()}          # the sea page's key of one of his sources, back to his own
leg_crossing = {x["leg"]: x["id"] for x in TRAIL["crossings"] if "leg" in x}
for cid in W_TIMES:
    if cid not in leg_crossing.values():
        problems.append(f"sea: marks of time are kept for {cid!r}, which is not a crossing drawn from a recorded journey")


def marks_from(tm):
    """Which text the marks of time come from, in words."""
    k = tm["says"][0][1]
    if k in SEA_KEY:
        return f"The marks are from {SRC[SEA_KEY[k]]['short']}."
    return f"The marks are from the {SEA_PAGE['sources'][k]['short']}, a text that is not held in the collection; its words are quoted on the sea page from the page cited there."


timed = []
for leg in TRAIL["legs"]:
    cid = leg_crossing.get(leg["id"])
    if leg.get("by") == "sea" and cid in W_TIMES:
        tm = W_TIMES[cid][0]
        a, b = by_id[leg["from"]], by_id[leg["to"]]
        if leg.get("sails") != tm["date"]:
            problems.append(f"{leg['id']}: it sails on {leg.get('sails')}, and the marks of time kept for {cid} are for {tm['date']}")
        try:
            s = sail(a["c"], b["c"], (a["label"], b["label"])); told = passagem.told_hours(tm); k = passagem.pace(s["nm"], told["hours"])
            if passagem.middle(k) is None or not all(map(passagem.mark_words, (tm["start"], tm["end"]))):
                raise ValueError("its marks of time give no span of knots that can be told")
        except ValueError as e:
            problems.append(f"{leg['id']}: {e}"); continue
        timed.append(dict(leg=leg["id"], crossing=cid, a=a["label"], b=b["label"], nm=s["nm"], sails=dias.words(dias.span(tm["date"])[0]), start=tm["start"], end=tm["end"], sun=told["sun"], hours=told["hours"],
                          hours_words=passagem.hours_told(told["hours"]), knots=k, knots_words=eras.knots_words(k), middle=passagem.middle(k), span_words=passagem.span_words(tm, told), marks_from=marks_from(tm)))
timed_of = {x["leg"]: x for x in timed}
try:
    KNOTS = passagem.mean_pace([x["knots"] for x in timed])
except ValueError as e:
    problems.append(f"sea: {e}"); KNOTS = 4.0
knots_why = ("No ship's log survives and no text gives a speed. " + SEA["marks"] + " "
             + " ".join(f"{x['a']} to {mid(x['b'])} is {x['nm']:.1f} sea miles as drawn. {x['span_words']} on {x['sails']}; {x['nm']:.1f} sea miles in that time needs {x['knots_words']}, the time at anchor included. {x['marks_from']}" for x in timed)
             + f" The pace taken for every other passage is the mean of the middles of these spans, to the nearest half knot: {KNOTS:g} knots. It is a figure worked out here, not a record.")
print(f"\nPACE AT SEA\n  {knots_why}")


def by_sea(a, b, names, timed_as=None):
    """A passage by sea as the site shows it: the way over the water and its hours at the pace taken here. For one of his two
    timed crossings (timed_as), also what the marks of time in the texts give for it."""
    s = sail(a, b, names); h = round(s["nm"] / KNOTS, 2)          # the hours as they are kept: every place that tells them rounds this one figure
    reach = [f"the {'first' if i == 0 else 'last'} {one(x)} sea miles, from the marker of {mid(names[i])} to open water" for i, x in enumerate(s["approach"]) if x >= 0.5]
    text = (f"By sea: {s['nm']:.1f} sea miles ({s['miles']:.1f} miles) by the shortest way over the water, {mar.hours_text(h)} at {KNOTS:g} knots, the pace taken here for a fleet under sail."
            + (f" Straight lines, not ways worked out over water: {'; and '.join(reach)}. The map of land and sea used here is too coarse to show a harbour." if reach else "")
            + " Wind, tide and the wait for a wind are not reckoned.")
    check = ""
    if timed_as:
        x = timed_as
        check = (f"The texts give marks of time for this crossing. {x['span_words']} on {x['sails']}, and {x['nm']:.1f} sea miles in that time needs {x['knots_words']}, the time at anchor included. {x['marks_from']} "
                 "The pace taken for the other passages is the mean of the middles of what his two timed crossings need, so this is a measure of the texts, not a test of the model.")
    return dict(coords=s["coords"], miles=s["miles"], nm=s["nm"], hours=h, days=round(h / 24, 2), days_text=mar.hours_text(h) + " at sea", party="fleet", by_ground={"sea": s["miles"]}, roads=[], text=text, check=check, fits=None,
                directions=s["directions"], parts=[sea_part(s, h)],
                why_way="A ship of his day went where the wind allowed, so the true track was longer than the line drawn. " + SEA["note"])


# ---- lines between stops that the texts record ------------------------------------------------------------------------------------
legs = []
on_map = [i for i in order if by_id[i]["c"]]
print("\nRECORDED JOURNEYS")
for leg in TRAIL["legs"]:
    a, b, tm = by_id[leg["from"]], by_id[leg["to"]], leg["time"]
    said(tm["says"], tm["src"], leg["id"])
    tm["label"] = "The time the text allows." if "nights" in tm else "The words that record the journey."
    if not (a["id"] in on_map and b["id"] in on_map and on_map.index(b["id"]) - on_map.index(a["id"]) == 1):
        problems.append(f"{leg['id']}: {a['id']} and {b['id']} do not follow one another among the records of the trail that have a marker"); continue
    names, sea = (a["label"], b["label"]), leg.get("by") == "sea"
    party = "fleet" if sea else ARRIVES.get(b["id"], "court")
    try:
        tv = by_sea(a["c"], b["c"], names, timed_of.get(leg["id"])) if sea else by_land(a["c"], b["c"], party, names, tm.get("nights"), towns=(a["place"], b["place"]))
    except ValueError as e:
        problems.append(f"{leg['id']}: {e}"); continue
    straight = round(t.miles([a["c"], b["c"]]), 1)
    if sea:
        cls_text = ("The text records the passage by sea along the coast." if a["cc"] == b["cc"] else "The text records the crossing.") + " The way over the water is modelled, not recorded."
        summary = f"By sea: {tv['nm']:.1f} sea miles, {mar.hours_text(tv['hours'])} at {KNOTS:g} knots"
    elif leg["class"] == 4:
        cls_text = "The order is recorded and days or weeks lie between. The way is the one the travel model finds; no text says he went straight from one to the other."
        summary = f"Order only. {round(straight)} miles in a straight line; {round(tv['miles'])} miles by the travel model, {tv['days_text']}"
    else:
        cls_text = "The order is recorded and both ends can be placed."
        summary = f"{round(straight)} miles in a straight line; {round(tv['miles'])} miles by the travel model, {tv['days_text']}"
    legs.append(dict(id=leg["id"], a=a["id"], b=b["id"], cls=leg["class"], cls_text=cls_text, summary=summary, note=leg["note"], time=tm, only_one=True, party=party, sea=sea,
                     routes=[dict(id="v1", label="", why="", places=list(names), miles=straight, coords=[a["c"], b["c"]], kinds=["order" if leg["class"] == 4 else "straight"], travel=tv)]))
    print(f"  {leg['id']:7} {party:7} {tv['miles']:6.1f} miles " + (f"{tv['nm']:5.1f} sea miles {tv['hours']:5.1f} hours" if sea else f"{tv['days']:5.2f} days") + f"  {names[0]} to {names[1]}")
recorded = {(l["a"], l["b"]): l for l in legs}

# ---- order in time, and an earliest and a latest day for every record ---------------------------------------------------------------
ties, in_chain, model_about = [], {}, {}
for ch in TRAIL["chains"]:
    prev = None
    for r in ch["records"]:
        in_chain[r["id"]] = ch["id"]
        for k in ("says", "base_says"):
            if k in r:
                said(r[k], r["src"], f"days: {ch['id']}, {r['id']}")
        if prev and r.get("model"):
            l = recorded.get((prev["id"], r["id"]))
            if not l:
                problems.append(f"days: {ch['id']}: no recorded journey from {prev['id']} to {r['id']} to reckon the least days from"); prev = r; continue
            tv = l["routes"][0]["travel"]; need = max(1, math.ceil(tv["days"] - 1e-9))
            r["least"] = prev.get("stay", 0) + need
            r["about"] = (f"No text counts the days. At least {r['least']} are allowed here: " + (f"the {prev['stay']} at {by_id[prev['id']]['label']} and " if prev.get("stay") else "")
                          + f"the {need} that {PARTY[tv['party']]['name'].lower()} needs for the {round(tv['miles'])} miles by the travel model.")
        if prev:
            ties.append((prev["id"], r["id"], r.get("least", 1), r.get("most", 10 ** 6)))
        prev = r
try:
    spans = dias.tighten({k: v[:2] for k, v in first.items()}, ties)
except ValueError as e:
    problems.append(f"days: {e}"); spans = {k: v[:2] for k, v in first.items()}

# ---- assumed links: one record to the next in order of time, by land on one shore, or over the sea ------------------------------
HAVENS = SEA["havens"]
for h in [x for v in HAVENS.values() for x in v]:
    if h not in PLACE or not PLACE[h]["c"]:
        problems.append(f"sea: the haven {h!r} is not a place with a marker")
CROSS = {tuple(x["between"]): x for x in TRAIL["crossings"] if "between" in x}
CLOSE = 49      # an assumed link is drawn as a way only where at most this many days can lie between the two records
between = lambda most: passagem.gap_words(most, CLOSE)
party_name = lambda p: "A fleet under sail" if p == "fleet" else PARTY[p]["name"]


def cross(a, b, party, entry):
    """An assumed crossing between two records on opposite shores: every pair of havens tried, the quickest taken.
    Returns the journey as the site shows it and the list of pairs, quickest first."""
    ha = [entry["haven_from"]] if entry and entry.get("haven_from") else HAVENS[a["cc"] if a["cc"] == "GB" else "FR"]
    hb = [entry["haven_to"]] if entry and entry.get("haven_to") else HAVENS[b["cc"] if b["cc"] == "GB" else "FR"]
    la, lb = {}, {}

    def land_a(h):
        try:
            la[h] = by_land(a["c"], PLACE[h]["c"], party, (a["label"], PLACE[h]["label"]), towns=(a["place"], PLACE[h]["name"]))
        except ValueError:
            return None
        return la[h]["days"]

    def land_b(h):
        try:
            lb[h] = by_land(PLACE[h]["c"], b["c"], party, (PLACE[h]["label"], b["label"]), towns=(PLACE[h]["name"], b["place"]))
        except ValueError:
            return None
        return lb[h]["days"]

    def sea(x, y):
        try:
            return round(sail(PLACE[x]["c"], PLACE[y]["c"], (PLACE[x]["label"], PLACE[y]["label"]))["nm"] / KNOTS, 2)
        except ValueError:
            return None

    rows = travessia.ranked(ha, hb, land_a, land_b, sea)
    best = rows[0]; x, y = PLACE[best["a"]], PLACE[best["b"]]
    A, S, B = la[best["a"]], by_sea(x["c"], y["c"], (x["label"], y["label"])), lb[best["b"]]
    parts = [dict(kind="land", coords=A["coords"]), S["parts"][0], dict(kind="land", coords=B["coords"])]
    parts = [p for p in parts if len(p["coords"]) > 1]
    by = dict(A["by_ground"]); by["sea"] = S["miles"]
    for k, v in B["by_ground"].items():
        by[k] = round(by.get(k, 0) + v, 1)
    lines = [dict(d, n=i + 1) for i, d in enumerate([*A["directions"], *S["directions"], *B["directions"]])]
    # each pair is told with the whole time it was ranked by, since the parts in words are rounded and can read alike
    said_of = lambda r: f"{mid(PLACE[r['a']]['label'])} to {mid(PLACE[r['b']]['label'])} ({travessia.time_text(r['land_a'], r['sea'], r['land_b'])}; {r['days']:.1f} days in all)"
    close = travessia.rivals(rows)
    text = (f"{party_name(party)} by land, a fleet by sea. " + (f"{one(A['miles'])} miles by land from {mid(a['label'])} to {mid(x['label'])}; " if A["miles"] else "") + f"{S['nm']:.1f} sea miles from {mid(x['label'])} to {mid(y['label'])}"
            + (f"; {one(B['miles'])} miles by land from {mid(y['label'])} to {mid(b['label'])}" if B["miles"] else "") + f". In all: {travessia.time_text(best['land_a'], best['sea'], best['land_b'])}, at {KNOTS:g} knots at sea. The wait for a wind is not reckoned.")
    why = (f"The havens are an assumption. {SEA['havens_note']} Of the {len(rows)} pair{'s' if len(rows) > 1 else ''} tried, {said_of(best)} takes the least time. "
           + (f"Within a tenth of that: {'; '.join(map(said_of, close))}. So the choice is not settled even within the model. " if close else "No other pair comes within a tenth of that. " if len(rows) > 1 else "")
           + SEA["note"])
    tv = dict(coords=travessia.line(parts), miles=round(A["miles"] + S["miles"] + B["miles"], 1), nm=S["nm"], hours=S["hours"], days=round(best["days"], 2), days_text=travessia.time_text(best["land_a"], best["sea"], best["land_b"]),
              party=party, by_ground=by, roads=A["roads"] + B["roads"], text=text, check="", fits=None, directions=lines, why_way=why, parts=parts, havens=[x["label"], y["label"]])
    return tv, rows


chain = [by_id[i] for i in order if by_id[i]["c"]]
joined, n_assumed, n_cross, crossed = [], 0, 0, {}
print("\nASSUMED LINKS (the gaps, in order of time)")
for a, b in zip(chain, chain[1:]):
    if (a["id"], b["id"]) in recorded:
        joined.append(recorded[a["id"], b["id"]]); continue
    if t.miles([a["c"], b["c"]]) < 0.5:
        continue                                   # two records at one marker: nothing to draw between them
    party, names = ARRIVES.get(b["id"], "court"), [a["label"], b["label"]]
    least, most = max(0, spans[b["id"]][0] - spans[a["id"]][1]), spans[b["id"]][1] - spans[a["id"]][0]
    gap, apart_text = least // 365, between(most)
    over = (a["cc"] == "GB") != (b["cc"] == "GB")
    try:
        if over:
            entry = CROSS.get((a["id"], b["id"]))
            tv, pairs = cross(a, b, party, entry)
        else:
            tv = by_land(a["c"], b["c"], party, names, towns=(a["place"], b["place"]))
    except ValueError as e:
        problems.append(f"{a['id']} to {b['id']}: {e}"); continue
    note = "What would overturn it: a record that puts him somewhere else between the two" + (", or a text that names a haven." if over else ", or a different site for either end.")
    if over:
        n_cross += 1; lid = entry["id"] if entry else f"x{a['year']}-{b['id']}"
        tm = None
        if entry:
            q = quoted(entry["rows"][0]); tm = dict(says=q[0], src=q[1], where=q[2], label="The words that record the crossing.")
        named = "The Chronicle names the haven he left from, and not where he landed." if entry and entry.get("haven_from") else "The texts record that he crossed the sea, and name no haven." if entry else "No text in the collection records the crossing or names a haven."
        cls, cls_text = 7, f"Assumption. One record is in {'England' if a['cc'] == 'GB' else 'France'} and the next in {'England' if b['cc'] == 'GB' else 'France'}, so a crossing of the sea lies between them. {named} The havens drawn are the pair that gives the least time by the model."
        summary = f"Assumed crossing: {mid(tv['havens'][0])} to {mid(tv['havens'][1])}, {tv['nm']:.1f} sea miles; {tv['days_text']}. {apart_text[0].upper()}{apart_text[1:]} can lie between the two records."
        crossed[lid] = dict(pairs=pairs, tv=tv, a=a["id"], b=b["id"])
    else:
        n_assumed += 1; lid, tm = f"g{n_assumed:02d}", None
        if gap >= 1:
            cls, cls_text = 6, (f"Assumption. At least {gap} year{'s lie' if gap > 1 else ' lies'} between these two records and no text says where he was in between. "
                                "The line joins the last place he is recorded at to the next. It is not a journey he is known to have made.")
        else:
            cls, cls_text = 5, "Assumption. The two records are listed in this order, but no text says he went straight from one to the other."
        summary = f"Assumed: {round(tv['miles'])} miles, {tv['days_text']} for {PARTY[party]['name'].lower()}. {apart_text[0].upper()}{apart_text[1:]} can lie between the two records."
    joined.append(dict(id=lid, a=a["id"], b=b["id"], cls=cls, cls_text=cls_text, summary=summary, note=note, time=tm, assumed=True, gap_years=gap, party=party, only_one=True, sea=over,
                       routes=[dict(id="v1", label="", why="", places=names, miles=round(t.miles([a["c"], b["c"]]), 1), coords=[a["c"], b["c"]], kinds=["assumed"], travel=tv)]))
    print(f"  {lid:16} {party:7} {tv['miles']:6.1f} miles {tv['days']:5.2f} days  {apart_text:17}  {names[0]} to {names[1]}" + (f"  by {tv['havens'][0]} and {tv['havens'][1]}" if over else ""))
legs = joined + [l for l in legs if l not in joined]
n_sea = sum(l["sea"] for l in recorded.values())
travel_finding = (f"The {len(chain)} records that can be put on the map are joined in order of time: {len(recorded)} journeys the texts record, {n_sea} of them by sea; {n_assumed} assumed links by land; "
                  f"and {n_cross} assumed crossings of the sea, where one record is in England and the next on the continent. For each assumed crossing the havens are the pair that gives the least time.")
print(f"  {travel_finding}")

# ---- the crossings of the sea, as a list ------------------------------------------------------------------------------------------
crossings = []
for x in TRAIL["crossings"]:
    lid = x.get("leg") or (x["id"] if x["id"] in crossed else None)
    l = next((k for k in legs if k["id"] == lid), None)
    if "leg" in x and not l:
        problems.append(f"crossing {x['id']}: unknown journey {x['leg']!r}")
    if "between" in x and not l:
        problems.append(f"crossing {x['id']}: the two records {x['between']} do not follow one another on opposite shores")
    tv = l["routes"][0]["travel"] if l else None
    own = [list(q) for q in x.get("quotes_more", [])]
    for q in own:
        said(q[0], q[1], f"crossing {x['id']}")
    if x.get("recorded", True) != bool(x["rows"] or own):
        problems.append(f"crossing {x['id']}: a crossing that a text records rests on rows of the table or on words of its own, and one that no text records on none")
    crossings.append(dict(id=x["id"], year=x["year"], when=x["when"], a=x["from"], b=x["to"], havens=x["havens"], wind=x.get("wind", ""), leg=lid, undrawn=x.get("undrawn", ""), recorded=x.get("recorded", True),
                          nm=tv and tv["nm"], hours=tv and tv["hours"], drawn=tv and (tv.get("havens") or l["routes"][0]["places"]),
                          quotes=[quoted(i) for i in x["rows"]] + own))
for lid, k in crossed.items():
    if not any(c["leg"] == lid for c in crossings):
        a, b = by_id[k["a"]], by_id[k["b"]]
        crossings.append(dict(id=lid, year=b["year"], when=f"between {dias.words(first[a['id']][0])} and {dias.words(first[b['id']][1])}", a=f"{'England' if a['cc'] == 'GB' else 'the continent'}, haven not named",
                              b=f"{'England' if b['cc'] == 'GB' else 'the continent'}, haven not named", havens="none named", wind="", leg=lid, undrawn="", recorded=False, nm=k["tv"]["nm"], hours=k["tv"]["hours"], drawn=k["tv"]["havens"], quotes=[]))
crossings.sort(key=lambda c: (c["year"], c["id"]))
n_both, n_none = sum(c["havens"].startswith("both") for c in crossings), sum(c["havens"].startswith("none") for c in crossings)
sea_finding = (f"He crossed the sea at least {len(crossings)} times between {crossings[0]['year']} and {dias.date_of(spans['death'][1])[0]}, as far as the collected texts and the order of his records show. The texts name both havens for {n_both} of the crossings, "
               f"one haven for {len(crossings) - n_both - n_none}, and none for {n_none}. Of those, {sum(not c['recorded'] for c in crossings)} are not recorded at all and follow only from the order of his records: one in England followed by one on the continent, or the other way.")
print(f"\nCROSSINGS\n  {sea_finding}")
for c in crossings:
    print(f"  {c['id']:18} {c['year']} {c['havens']:28} " + (f"{c['nm']:5.1f} sea miles, {c['hours']:5.1f} hours, drawn {c['drawn'][0]} to {c['drawn'][1]}" if c["nm"] else "not drawn"))

# ---- heat of the fighting -----------------------------------------------------------------------------------------------------------
heat = [dict(c=by_id[sid]["c"], w=w, kind=kind, year=by_id[sid]["year"], stop=sid) for sid, (kind, w) in TRAIL["travel"]["fights"].items() if sid in by_id and by_id[sid]["c"]]

stay_of = {r["id"]: r.get("stay", 0) for ch in TRAIL["chains"] for r in ch["records"]}
print("\nDAYS (earliest and latest day of every record, in the order of the trail)")
for s in stops:
    lo, hi = spans[s["id"]]; _, _, how, why = first[s["id"]]
    if (lo, hi) != first[s["id"]][:2]:
        why += " Narrowed here by the days that the records before and after it need."
    s.update(n=order.index(s["id"]) + 1 if s["id"] in order else None, lo=dias.iso(lo), hi=dias.iso(hi), days=hi - lo + 1, when=dias.span_words(lo, hi), date_shown=dias.span_words(lo, hi), date_iso=dias.iso(lo), date_exact=lo == hi,
             how=how, how_text=HOW.get(how, ""), days_why=why, days_src=[], stay=s.pop("own_stay") or stay_of.get(s["id"], 0), chain=in_chain.get(s["id"]))
for i in order:
    s = by_id[i]
    print(f"  {s['n']:2} {i:20} {s['lo']} to {s['hi']}  {s['how']:9} {s['grade']} {s['when']}")

# ---- the six questions of each stop ---------------------------------------------------------------------------------------------------
n_why = 0
for k in TRAIL["why"]:
    if k not in by_id:
        problems.append(f"why: unknown stop {k!r}")
for s in stops:
    rows = dict(TRAIL["why"].get(s["id"], {}))
    if s["witnesses"]:
        cal, told = [w for i, w in s["witnesses"] if row_src(i)[0] in CALENDAR], [(row_src(i)[0], names_of(w)) for i, w in s["witnesses"] if row_src(i)[0] not in CALENDAR]
        listed = " ".join(([("Those listed as witnesses in Davis's calendar of the charters: " + ". Another list: ".join(w.rstrip(". ") for w in cal) + ".")] if cal else [])
                          + [f"Those {short_of(k)} names as putting their signs to the act: {w}." for k, w in told])
        rows["with"] = [rows["with"][0] + " " + listed, *rows["with"][1:]] if "with" in rows else [listed]
    s["why"] = []
    for k, label in TRAIL["why_rows"].items():
        text, *qs = rows.get(k, [TRAIL["why_silent"]])
        for q in qs:
            n_why += 1; said(q[0], q[1], f"why: {s['id']}, {k}")
        s["why"].append(dict(k=k, label=label, text=text, quotes=qs, silent=k not in rows))
print(f"\nWHY\n  six questions for each of {len(stops)} stops; {sum(not w['silent'] for s in stops for w in s['why'])} are answered, resting on {n_why} quotations; the rest say that the texts do not say")

# ---- how long may lie between two records joined by a line ---------------------------------------------------------------------------
for l in legs:
    most = spans[l["b"]][1] - spans[l["a"]][0]
    l["most_days"] = most
    l["close"] = not l.get("assumed") or most <= CLOSE
    l["gap_text"] = between(most) + " can lie between the two records"
    for i in order[order.index(l["a"]) + 1:order.index(l["b"])]:       # a line drawn over a record that cannot be put on the map says so
        if not by_id[i]["c"]:
            l["cls_text"] += f" A record with no marker lies between the two in the order of the trail: {by_id[i]['title']}."
    if l.get("assumed") and not l["close"]:
        l["cls_text"] += f" No way is drawn on the first view, because {l['gap_text']}."

# ---- runs of records the texts tie together: every calendar that fits, and where each puts him day by day ---------------------------
chains = []
print("\nCALENDARS")
for ch in TRAIL["chains"]:
    recs = [dict(r, lo=spans[r["id"]][0], hi=spans[r["id"]][1]) for r in ch["records"]]
    total = dias.calendars(recs)
    if not total:
        problems.append(f"days: no calendar fits the run {ch['id']}"); continue
    a, b = recs[0]["lo"], recs[-1]["hi"] + recs[-1].get("stay", 0)
    days = {dias.iso(d): [[k[0], k[1], k[2] if len(k) > 2 else None, n] for k, n in dias.shares(recs, d)[0]] for d in range(a, b + 1)}
    chains.append(dict(id=ch["id"], title=ch["title"], note=ch["note"], total=total, first=dias.iso(a), last=dias.iso(b), days=days,
                       records=[dict({k: r[k] for k in ("id", "least", "most", "stay", "base", "says", "base_says", "src", "where", "about") if k in r}, lo=dias.iso(r["lo"]), hi=dias.iso(r["hi"])) for r in recs]))
    print(f"  {ch['id']}: {len(recs)} records, {total:,} calendars fit, {len(days)} days from {dias.words(a)} to {dias.words(b)}")

# ---- outside those runs: the stretches of days over which the answer does not change, and the guess ---------------------------------
records = [dict(id=s["id"], lo=spans[s["id"]][0], hi=spans[s["id"]][1], c=s["c"], dead=s["after_death"]) for s in stops if s["grade"] != "E"]
FIRST, DIED, LAST = dias.span(TRAIL["first_day"])[0], spans["death"][1], max(spans[s["id"]][1] for s in stops)
segs = [dict(a=dias.iso(x["a"]), b=dias.iso(x["b"]), has=x["has"], prev=x["prev"], next=x["next"], guess={k: v for k, v in x["guess"].items() if v is not None}) for x in dias.segments(records, [], FIRST, LAST)]
loo = dias.leave_one_out([r for r in records if not r["dead"]], [])
kind = lambda x: ("a record of the same year" if x["rule"] == "that year" else "the nearest record, within a month" if x["days_off"] <= 31 else "the nearest record, within a year" if x["days_off"] <= 366 else "the nearest record, more than a year away")
quart = lambda xs: (dias.median(sorted(xs)[:len(xs) // 2] or xs), dias.median(xs), dias.median(sorted(xs)[(len(xs) + 1) // 2:] or xs))
by_kind = []
for k in dict.fromkeys(map(kind, loo)):
    xs = [x["miles"] for x in loo if kind(x) == k]
    by_kind.append(dict(rule=k, n=len(xs), median=round(dias.median(xs), 1), worst=max(xs)))
q1, med, q3 = quart([x["miles"] for x in loo])
error = dict(rows=[dict(x, day=dias.iso(x["day"])) for x in loo], n=len(loo), median=round(med, 1), q1=round(q1, 1), q3=round(q3, 1), worst=max(x["miles"] for x in loo), by=by_kind,
             text=(f"How far off the guess is was measured, not assumed. Each of the {len(loo)} records that can be placed and is dated to a year or closer was hidden in turn, and its place guessed from all the others by the same rules. "
                   f"The guess fell a median of {round(med)} miles from the place the record gives; half of them fell between {round(q1)} and {round(q3)} miles, and the worst {round(max(x['miles'] for x in loo))} miles. "
                   "He moved between England and Normandy, so a guess here means at best that side of the Channel, and often not even that."))
print(f"\nGUESS\n  {len(segs)} stretches of days. {error['text']}")
for b in by_kind:
    print(f"  {b['n']:2} guessed from {b['rule']:44} median {b['median']:6.1f} miles, worst {b['worst']:6.1f}")

# ---- the index of people: William, those the chronicles name at his stops, and the witnesses of his charters --------------------------
iso2 = lambda lo, hi: dict(lo=dias.iso(lo), hi=dias.iso(hi), when=dias.span_words(lo, hi))
at_stop = lambda s: dict(iso2(*spans[s["id"]]), c=s["c"], place=s["label"], rough="", stop=s["id"])
in_time = list(order)          # the order of the trail, with each record that has no place in it put before the first that begins after it
for i in loose:
    in_time.insert(next((k for k, j in enumerate(in_time) if j not in loose and spans[j][0] > spans[i][0]), len(in_time)), i)
people = [dict(id=LEAD["id"], name=LEAD["name"], also=LEAD["also"], role=LEAD["role"], kind="king", seen=[dict(at_stop(by_id[i]), what=by_id[i]["title"], n=by_id[i]["n"]) for i in in_time])]
hand = {}
for p in TRAIL["people"]:
    seen = []
    for x in p.get("seen", []):
        said(x["q"], x["src"], f"people: {p['name']}")
        if x["stop"] not in by_id:
            problems.append(f"people: {p['name']}: unknown stop {x['stop']!r}"); continue
        seen.append(dict(at_stop(by_id[x["stop"]]), what=x["what"], quote=x["q"], src=x["src"], where=x["where"]))
    hand[p["id"]] = dict(id=p["id"], name=p["name"], also=p["also"], role=p["role"], kind=p["kind"], seen=seen)
SKIP = ("many ", "bishops", "abbots", "french ", "abps.", "their sons", "his sons", "sons ")
HIMSELF = {"king william", "duke william", "count william", "william the king"}
listed, n_listed = {}, 0
for s in stops:
    for i, text in s["witnesses"]:
        _, k, wh = quoted(i); r = ROWS[i - 1]
        what = (f"listed among the witnesses of the charter in Davis's calendar of 1913, which gives the list as: {text}" if k in CALENDAR
                else f"named by {short_of(k)} among those who put their signs to the act; the names as the table of his acts gives them: {names_of(text)}")
        role = ("named among the witnesses of his charters; the name is as Davis's calendar of 1913 gives it" if k in CALENDAR
                else "named by a chronicle among those who put their signs to an act of his; the name is as the table of his acts gives it")
        entry = lambda: dict(at_stop(s), what=what, quote=r["quote"], src=k, where=wh, trust=r["authenticity"])
        for token in [y.strip() for x in text.split(";") for y in TRAIL["witness_names"].get(x.strip(), x.strip()).split(";")]:
            token = re.sub(r" and (many )?others$", "", token).strip()
            if fold(token) in HIMSELF:
                continue
            mine = [p for p in TRAIL["people"] if any(m in token for m in p["match"])]
            for p in mine:
                hand[p["id"]]["seen"].append(entry()); n_listed += 1
            if not mine and token[:1].isupper() and not fold(token).startswith(SKIP):
                listed.setdefault(token, dict(id="w-" + slug(token), name=token, also=[], role=role, kind="witness", seen=[]))["seen"].append(entry()); n_listed += 1
for p in [*hand.values(), *listed.values()]:
    if not p["seen"]:
        problems.append(f"people: {p['name']} has no record")
    people.append(dict(p, seen=sorted(p["seen"], key=lambda v: (v["lo"], v["hi"]))))
if len({p["id"] for p in people}) != len(people):
    problems.append("people: two people share an id")
print(f"\nPEOPLE\n  {len(people)} people in the index: William, {len(hand)} whom the texts name or who can be told apart by name, and {len(listed)} more named only in the lists of witnesses. "
      f"{sum(len(p['seen']) for p in people)} sightings, {n_listed} of them from lists of witnesses.")
day_model = dict(note=("An earliest and a latest day for every record of William's trail, and the ties between records that the texts give. Days are in the old (Julian) calendar. Easter and Pentecost are reckoned by its rule for each year. "
                       "A record dated by a charter marked forged or doubtful is left out of the day view."),
                 seasons="Lent is taken from Ash Wednesday of the year, reckoned from Easter, to the end of March.", first=dias.iso(FIRST), last=dias.iso(LAST), born=dias.iso(FIRST), died=dias.iso(DIED), how=HOW, chains=chains, segments=segs, error=error,
                 reach_note="No ground he could have covered between two records is shaded for this trail yet.", close_days=CLOSE, start=TRAIL["day_start"],
                 share_note="Every calendar that fits the texts is counted as equally likely. That is an assumption: the texts give no ground for preferring one day to another.",
                 guess_note="Outside a run of tied records the place is not known. The guess follows two rules in order: a record dated to that year or closer whose span holds the day; then the record nearest in time. The custom the Chronicle reports, that he wore his crown at Winchester at Easter, at Westminster at Pentecost and at Gloucester at midwinter when he was in England, is not used as a rule: the records show him elsewhere at those feasts too often.")

# ---- what the ways come to --------------------------------------------------------------------------------------------------------------
land_miles = sum(sum(v for k, v in r["travel"]["by_ground"].items() if k != "sea") for l in legs for r in l["routes"])
road_miles = sum(r["travel"]["by_ground"].get("road", 0) for l in legs for r in l["routes"])
roman = dict(file="roman-roads-channel.geojson", source=src_roads, lines=len(road_features), miles=round(sum(f["properties"]["miles"] for f in road_features)), by_certainty=by_sure, count_used=None,
             use_note="Many Roman roads were still in use in the eleventh century, but the file does not say which. A road here is a road he could have used, no more.",
             finding=f"Of the {round(land_miles):,} miles of ways drawn by land on this page, {round(road_miles):,} run on Roman roads of the dataset. That is what the model chooses, not what he is recorded as doing.")
print(f"\nROMAN ROADS\n  {roman['finding']}")

count = {k: sum(s["site"] == k for s in stops) for k in TRAIL["sites"]}
finding = (f"The table of his acts has {len(ROWS)} dated records for these years. They make {len(stops)} places and events here, {len(marked)} with a marker on the map. "
           f"{len(apart)} rest on charters their editor marks forged or doubtful: they are kept apart and nothing is built on them. {sum(s['grade'] == 'D' for s in stops)} are the placings of a modern editor. {TRAIL['finding_more']}")
method = [
    ["Stops.", f"Each stop is made from rows of the table of his acts in the collection, and quotes the words of each row. All {len(ROWS)} rows are accounted for: {len(set(used))} make the stops and {len(aside)} are told on the crossings or the sea page. "
               f"All {found} quotations on this page were found word for word, by program, in the texts in the collection, each below the notes of whoever copied it. A text is quoted as the scan in the collection reads, with the slips of the scan left in; where a slip changes a word, the line of the quotation says so. "
               "The Latin of William of Poitiers and of the charters is not translated; the line above each quotation says what it is taken to show."],
    ["Two marks.", "The grade says how well the text shows he was there: a text of his time, a later chronicle, an inference, a modern editor's placing, or a forged charter. It says nothing of where the place is. That is the second mark: site known, probable, area only, or unknown."],
    ["Later sources.", "Orderic Vitalis wrote forty to seventy years after the events and follows William of Poitiers for 1066 and 1067. Florence of Worcester wrote about 1110 to 1140. The Ship List is a record of about 1130. Davis's itinerary is a compilation of 1913, not a medieval record. Each is labelled where it is used."],
    ["Dates.", "Days are in the old calendar. Where a text names Easter or Pentecost, the day is reckoned by the rule of that calendar and checked by program. Where the sources disagree, as on the day of the landing and of the battle, both days are given on the stop."],
    ["Lines.", "A coloured line is a journey the texts record. A grey line is an assumption: it joins one record to the next in order of time. A blue line is a passage by sea. The straight line, the least possible distance, is kept as a figure and can be switched on."],
    ["Travel model.", "No road survey exists for his century, so each line by land is the way a travelling party would find quickest over the ground as this page models it: Roman roads where they serve, open country elsewhere, forest, marsh and moor slower. " + " ".join(f"{v['name']}: {v['per_day']} miles a day on a road." for v in PARTY.values()) + " " + TRAIL["travel"]["note"]],
    ["Ground.", TRAVEL["ground_note"].replace("in the ninth century", "in his day") + " Land is told from sea by whether a named place of the gazetteer lies within 3 miles, since no coastline is in the collection; water under 6 miles wide, such as the Solent, is therefore not seen."],
    ["Sea.", SEA["note"] + " " + knots_why],
    ["Crossings.", SEA["havens_note"] + " A pair of havens is taken by the least time: the days by land to the first haven, the hours at sea, the days by land from the second. Where another pair comes within a tenth of that time, it is named."],
    ["Ways by land.", f"The Roman roads are from {src_roads['name']}: {src_roads['title']}, version {src_roads['version']} ({src_roads['by']}; {src_roads['licence']}). {src_roads['period']} The model may join and leave the roads anywhere."],
    ["Days.", day_model["note"] + " " + day_model["seasons"]],
    ["Day by day.", day_model["share_note"] + " Where the texts tie records together, as from the landing to the crowning in 1066, every calendar that fits is counted and the page says in how many of them he is at each place on a chosen day. Between the battle and Christmas no text counts the days, so each stretch is given at least the days the travel model needs for it."],
    ["Guess.", day_model["guess_note"] + " " + error["text"]],
    *TRAIL["method_more"],
    ["Not done.", TRAIL["not_done"]]]
box = [s["c"] for s in marked]
exports = [["export/william-stops.csv", "Stops with quotations (CSV)"], ["export/william.geojson", "Everything on the map (GeoJSON)"]]
lines_note = "The thick line is the way by the travel model; where it is blue, it is a passage by sea. A dashed line is straight and gives the least possible miles. Whether he took any of these ways is not recorded."
out = dict(id=TRAIL["id"], person=TRAIL["person"], lead=dict(id=LEAD["id"], name=LEAD["name"]), title=TRAIL["title"], scope=TRAIL["scope"], finding=finding, lines="straight", lines_note=lines_note, roman=roman,
           travel=dict(finding=travel_finding, note=TRAIL["travel"]["note"], parties=PARTY, sources=TRAVEL["speed_sources"], raids={}), ground=dict(note=TRAVEL["ground_note"].replace("in the ninth century", "in his day"), areas=AREAS),
           heat=heat, thanes=None, court=None, danes=None, days=day_model, people=people, why_rows=TRAIL["why_rows"], grades=TRAIL["grades"], sites=TRAIL["sites"],
           sources={k: {x: v[x] for x in ("short", "title", "imprint", "kind", "url", "edition")} for k, v in SRC.items()},
           stops=[{k: v for k, v in s.items() if k not in ("witnesses", "after_death")} for s in stops], groups=GROUPS, legs=legs, overlays=TRAIL["overlays"], exports=exports, method=method,
           crossings=dict(finding=sea_finding, list=crossings), sea=dict(note=SEA["note"], havens_note=SEA["havens_note"], knots=KNOTS, knots_why=knots_why, timed=timed, marks=SEA["marks"]),
           year_range=[dias.date_of(FIRST)[0], dias.date_of(LAST)[0]], grade_e_label=TRAIL["grade_e_label"], find_hint=TRAIL["find_hint"], index_note="William, those the texts name with him, and the witnesses of his charters",
           bbox=[min(c[0] for c in box), min(c[1] for c in box), max(c[0] for c in box), max(c[1] for c in box)])

# ---- nothing is written unless every check passed ----------------------------------------------------------------------------------------
if problems:
    print(f"\nPROBLEMS: {len(problems)}. Nothing was written and the person was not registered.")
    for p in problems:
        print("  -", p)
    sys.exit(1)
json.dump(channel_roads, open(f"{ROOT}/site/public/roman-roads-channel.geojson", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
json.dump(out, open(f"{ROOT}/site/public/trail-william.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))

# ---- the files to take away ----------------------------------------------------------------------------------------------------------------
os.makedirs(f"{ROOT}/site/public/export", exist_ok=True)
full = lambda k: f"{SRC[k]['title']} ({SRC[k]['imprint']})"
with open(f"{ROOT}/site/public/export/william-stops.csv", "w", encoding="utf-8-sig", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["number_in_order_of_time", "stop", "period", "title", "place_in_the_table", "drawn_at", "site_status", "site_note", "marker_lon", "marker_lat", "geonames_id", "grade", "grade_meaning",
                "earliest_day_old_calendar", "latest_day_old_calendar", "how_dated", "note_on_the_days", "what", "quotation", "source", "where_in_source", "source_url", "what_it_shows", "standing_of_the_records", "rows_of_the_table", "joined_by_a_recorded_journey"])
    for i in [x for g in GROUPS for x in g["stops"]]:
        s = by_id[i]
        for q in s["quotes"]:
            w.writerow([s["n"] or "", s["id"], s["group"], s["title"], s["printed_place"], s["place"] if s["c"] else "no marker", TRAIL["sites"][s["site"]][0], s["site_text"], *(s["c"] or ["", ""]), s["gid"] or "", s["grade"], TRAIL["grades"][s["grade"]][0],
                        s["lo"], s["hi"], s["how_text"], s["days_why"], s["what"], q[0], full(q[1]), q[2], SRC[q[1]]["url"], s["proves"], s["limits"], " ".join(map(str, s["rows"])), "yes" if s["in_line"] else "no"])
fc = [feature("Point", s["c"], kind="stop", **{k: s[k] for k in ("id", "title", "place", "printed_place", "grade", "lo", "hi", "what", "limits", "in_line")}, grade_meaning=TRAIL["grades"][s["grade"]][0], site_status=TRAIL["sites"][s["site"]][0],
              site_note=s["site_text"], geonames_id=s["gid"], rows_of_the_table=s["rows"], sources="; ".join(dict.fromkeys(f"{SRC[q[1]]['short']}, {q[2]}" for q in s["quotes"]))) for s in marked]
for l in legs:
    r = l["routes"][0]; tv = r["travel"]
    status = ("ASSUMED crossing of the sea between two records; the havens are the pair that gives the least time by the model" if l["cls"] == 7 else "ASSUMED link between two records; not a journey he is recorded as making" if l.get("assumed")
              else "a recorded passage by sea; the way over the water is modelled, not recorded" if l["sea"] else "a recorded journey; the way itself is modelled, not recorded")
    common = dict(journey=f"{r['places'][0]} to {r['places'][1]}", line_id=l["id"], status=status, years_between_the_two_records=l.get("gap_years", 0), at_most_days_between_the_two_records=l["most_days"],
                  words_of_the_text=l["time"]["says"] if l["time"] else "", source=f"{SRC[l['time']['src']]['short']}, {l['time']['where']}" if l["time"] else "")
    for p in tv.get("parts") or [dict(kind="land", coords=tv["coords"])]:
        if len(p["coords"]) > 1:
            fc.append(feature("LineString", p["coords"], kind="passage_by_sea" if p["kind"] == "sea" else "route_by_travel_model", **common, party=party_name("fleet" if p["kind"] == "sea" else l["party"]),
                              sea_miles=p.get("nm"), hours_at_the_pace_taken=p.get("hours"), knots_taken=KNOTS if p["kind"] == "sea" else None,
                              miles_of_the_whole_journey=tv["miles"], days_of_the_whole_journey=tv["days"], miles_by_ground=tv["by_ground"], assumptions=SEA["note"] if p["kind"] == "sea" else TRAIL["travel"]["note"]))
fc += [feature("Polygon", [[*a["ring"], a["ring"][0]]], kind="ground_assumed", ground=a["kind"], name=a["name"], why=a["why"], status=TRAVEL["ground_note"]) for a in AREAS]
json.dump({"type": "FeatureCollection", "name": TRAIL["title"], "note": f"{finding} {method[4][1]} {method[7][1]} Stops with no marker are in the CSV only.", "features": fc},
          open(f"{ROOT}/site/public/export/william.geojson", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

register(ROOT, 3, id=TRAIL["id"], person=TRAIL["person"], years=TRAIL["years"], file="trail-william.json")
print(f"\nWROTE trail-william.json ({os.path.getsize(f'{ROOT}/site/public/trail-william.json') // 1024} KB): {len(stops)} stops, {len(marked)} with a marker, {len(recorded)} recorded journeys, {n_assumed} assumed links by land, "
      f"{n_cross} assumed crossings, {len(people)} people, {found} quotations found word for word; roman-roads-channel.geojson is {os.path.getsize(f'{ROOT}/site/public/roman-roads-channel.geojson') // 1024} KB")
print("No problems found.")
