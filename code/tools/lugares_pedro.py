"""The places of the table of records of one of the two Pedros (documents/dom_pedro_ii/pedro_ii_acts.csv, documents/dom_pedro_i/pedro_i_acts.csv) as spots on the map, for tools/montar_pedro.py.
Without a name the tools work on the son, pedro-ii; with pedro-i on the command line, on the father.

A place is written in the table as a person would say it ("Arsenal de Marinha, Recife", "Baden-Baden (his base; the cure)"). The names in it are looked up in GeoNames (CC BY 4.0),
only in the countries and provinces he was in at that date, and where one name fits several places the one nearest to the record before is taken. What that cannot settle is written by
hand in places.txt of his folder (trail/pedro, trail/pedro-i), which goes first. A spot inside a town stands at the middle of the town, and the map says so.
Usage: python -I tools/lugares_pedro.py [pedro-i] [--take] [-v]          writes places.csv there and prints what is left"""
import calendar, csv, difflib, io, math, os, re, shutil, sys, unicodedata, zipfile
from datetime import date
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
LIVES = {"pedro-ii": dict(name="Dom Pedro II", person="Pedro II", dir="trail/pedro", docs="documents/dom_pedro_ii/pedro_ii_acts.csv", born="1825-12-02", died="1891-12-05"),
         "pedro-i": dict(name="Dom Pedro I", person="Pedro I", dir="trail/pedro-i", docs="documents/dom_pedro_i/pedro_i_acts.csv", born="1798-10-12", died="1834-09-24")}
ID = next((a for a in sys.argv[1:] if a in LIVES), "pedro-ii"); LIFE = LIVES[ID]; DIR = f"{ROOT}/{LIFE['dir']}"
DOWN = ROOT + "/trail/pedro/download"          # what was downloaded serves both
km = lambda a, b: 6371 * 2 * math.asin(math.sqrt(math.sin(math.radians(b[1] - a[1]) / 2) ** 2 + math.cos(math.radians(a[1])) * math.cos(math.radians(b[1])) * math.sin(math.radians(b[0] - a[0]) / 2) ** 2))
fold = lambda s: re.sub(r"[^a-z0-9]+", " ", unicodedata.normalize("NFKD", s.lower().replace("ß", "ss").replace("ø", "o")).encode("ascii", "ignore").decode()).strip()
CUT = re.compile(r"[:;,()/]| - |\bthen\b|\band\b|\bfor\b|\bto\b|\bnear\b|\bby\b|\bfrom\b|\bopposite\b|\bfacing\b|\bnorth of\b|\babove\b|\bbelow\b|\bin sight\b|\bwith\b")
LEAD = re.compile(r"^(back (on board|at|to|by)?|the|off|out|landing( at)?|leaving|bay of|bar of|port of|porto de|city of|house of|station|steamer|camp|village of|villa de|vila de|vila do|arraial de|arraial|entrance of|via|before|after|colony of|ruins of|road|mouth of|harbour of|old|small|matriz of|palace of)\s+", re.I)
TAIL = re.compile(r"\s+(station|harbour|railway station|camp|area|roads|colony|stream|hotel|ruins|terminus|engenho|fazenda|territory|observatory|theatre|by night|again|river)$", re.I)


def assumed(place):
    """Whether the words quoted do not name the place: the table puts it in brackets or parentheses, or says that it is an identification.
    A bracket about the house (which hotel) or about the print (how the source spells it) is not that."""
    return place.lstrip()[:1] in "([" or bool(re.search(r"\[[^\]]*(identification|inferred|my guess)", place)) and not re.search(r"Hotel B|Villa ", place)


def tokens(place):
    out = []
    for t in CUT.split(re.sub(r"\[[^\]]*\]?", " ", place)):
        t = t.strip(" .?\"'")
        while LEAD.match(t):
            t = LEAD.sub("", t)
        if len(t) > 2 and not t[0].isdigit() and t not in out:
            out.append(t)
    return out


def index(rows):
    g = {}
    for r in rows:
        for n in {fold(x) for x in r["names"]}:
            g.setdefault(n, []).append(r)
    return g


def find(g, names, areas, near):
    """The place a list of names stands for: the first name that fits any place of these areas, a town before a hill or a farm, the nearest to the record before."""
    ok = lambda r: any(r["area"] == a or r["area"].startswith(a + ".") for a in areas)
    for n in names:
        for t in (n, TAIL.sub("", n)):
            hit = [r for r in g.get(fold(t), []) if ok(r)]
            if hit:
                cost = lambda r: (km(near, r["c"]) if near else 0) / 60 - math.log10(max(r["pop"], 1)) * 1.3 + (0 if r["cls"] == "P" else 3)
                return min(hit, key=cost)
    return None


def gazetteer():
    out = {}
    for name, keep in (("cities500", None), ("BR", "PSHTL"), ("PT", "PSHT"), ("EG", "PSHT")):
        for l in io.TextIOWrapper(zipfile.ZipFile(f"{DOWN}/geonames-{name}.zip").open(name + ".txt"), encoding="utf-8"):
            c = l.rstrip("\n").split("\t")
            if keep and c[6] not in keep or int(c[0]) in out:
                continue
            out[int(c[0])] = dict(id=int(c[0]), name=c[1], names=[c[1], c[2], *c[3].split(",")], c=[round(float(c[5]), 5), round(float(c[4]), 5)], cls=c[6], pop=int(c[14] or 0), area=f"{c[8]}.{c[10]}")
    return out


DOCS = f"{ROOT}/{LIFE['docs']}"; TABLE = f"{DIR}/{os.path.basename(DOCS)}"


def read(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def table():
    """His rows of the documents' table as it was when it was last taken (--take): the documents grow while the map is built. Each keeps its row number there.
    A row of another person (who read a speech for him while he was away) says nothing of where he was."""
    return [dict(r, row=i) for i, r in enumerate(read(TABLE), 2) if r["person"] == LIFE["person"]]


def hand():
    """places.txt: 'when FROM TO AREA AREA ...' says where to look at a date; 'AREA-or-date-free pattern = answer' names a place outright.
    An answer is 'lat, lon | name', '@name[, area] ' (a place of GeoNames), 'like: another place of the table', 'before' (where the record before was), 'none', 'sea lat, lon'."""
    when, rules = [], []
    for n, l in enumerate(open(DIR + "/places.txt", encoding="utf-8"), 1):
        l = l.strip()
        if not l or l.startswith("#"):
            continue
        if l.startswith("when "):
            _, a, b, *areas = l.split(); when.append((a, b, areas)); continue
        if l.startswith(("name ", "doubt ", "did ", "read ", "after ")):
            continue
        k, sep, v = l.partition(" = ")
        if not sep:
            raise SystemExit(f"places.txt line {n}: no ' = ' in it: {l}")
        m = re.match(r"(\d{4}(?:-\d\d){0,2}) (.+)", k); rules.append((m[1] if m else "", m[2] if m else k, v.strip()))
    return when, rules


POS = re.compile(r"lat\.? ?~?\"?(\d+)°(\d+)?'?\"? ?([NS])?.*?long\.? ?\"?(\d+)°(\d+)?'?")


def fits(p, place):
    if p.startswith("*"):
        return p.strip("*").strip() in place if p.endswith("*") else place.endswith(p[1:])
    return place.startswith(p[:-1]) if p.endswith("*") else place == p


def lines(word):
    """The lines of places.txt that begin with a word and end in three languages: 'name X = English | Portuguese | French', 'doubt DATE @ PLACE = ...',
    'did DATE @ PLACE @ WHAT THE TABLE SAYS OF IT = ...' (what the record tells, for a life whose table is short enough to put into three languages)."""
    out = {}
    for l in open(DIR + "/places.txt", encoding="utf-8"):
        if l.startswith(word + " "):
            k, _, v = l[len(word) + 1:].strip().partition(" = "); t = [x.strip() for x in v.split(" | ")]
            if len(t) != 3 or k in out:
                raise SystemExit(f"places.txt: three languages, once for each: {l.strip()}")
            out[k] = dict(zip(("en", "pt", "fr"), t))
    return out


def reads():
    """'read ROW = words': the words of a record whose letters the scan reads wrongly, put right by hand. They must stay the words of the table but for those letters."""
    out, letters = {}, lambda s: "".join(c for c in s.lower() if c.isalpha()); R = {r["row"]: r for r in table()}
    for l in open(DIR + "/places.txt", encoding="utf-8"):
        if m := re.match(r"read (\d+) = (.+)", l):
            n, t = int(m[1]), m[2].strip(); like = difflib.SequenceMatcher(None, letters(t), letters(R[n]["quote"]), autojunk=False).ratio() if n in R else 0
            if like < 0.85 or n in out:
                raise SystemExit(f"places.txt: read {n}: no such row, or told twice, or not the words of the table ({like:.2f}): {t}")
            out[n] = t
    return out


def afters():
    """'after ROW = ROW': a record without an hour that tells the same as another of that day, or follows it, stands after it. {row: the row it stands after}"""
    out = {}
    for l in open(DIR + "/places.txt", encoding="utf-8"):
        if m := re.match(r"after (\d+) = (\d+)\s*$", l):
            out[int(m[1])] = int(m[2])
    return out


names = lambda: lines("name")
doubts = lambda: {tuple(k.split(" @ ", 1)): v for k, v in lines("doubt").items()}
dids = lambda: {tuple(k.split(" @ ", 2)): v for k, v in lines("did").items()}


def dated(r):
    """Whether the record gives a day. Some give a month or a run of years only."""
    return bool(re.match(r"\d{4}-\d\d-\d\d", r["date"]))


def span(r):
    """The first and the last day a record without a day can be of: the range the table states, or the month or year of its date."""
    m = re.match(r"range: (\d{4}(?:-\d\d)?) to (\d{4}(?:-\d\d)?)\b", r["date_exact_or_range"]); a, b = m.groups() if m else (r["date"], r["date"])
    last = b if len(b) == 7 else b + "-12"; y, n = int(last[:4]), int(last[5:7])
    if len(b) == 7 and (e := re.search(rf"before the \w+ of (\d+) {calendar.month_abbr[n]}", r["date_exact_or_range"])):          # ends the day before the one it names
        return a + "-01", f"{last}-{int(e[1]) - 1:02d}"
    return (a if len(a) == 7 else a + "-01") + "-01", f"{last}-{calendar.monthrange(y, n)[1]}"


def order(R, after=None):
    """The rows in the order of time. One without an hour comes after the row of the same day that stands before it in the table, or after the one that places.txt names for it."""
    last, key, after = {}, [], afters() if after is None and R and "row" in R[0] else after or {}; at = {r["row"]: i for i, r in enumerate(R)} if after else {}
    for i, r in enumerate(R):
        d = r["date"][:10]; u = int(r["date"][11:13]) * 60 + int(r["date"][14:16]) if len(r["date"]) > 10 else last.get(d, -1)
        last[d] = u; key.append((d, u, i, 0, i))
    for n, m in after.items():
        if n not in at or m not in at or m in after or len(R[at[n]]["date"]) != 10 or R[at[m]]["date"][:10] != R[at[n]]["date"]:
            raise SystemExit(f"places.txt: after {n} = {m}: no such row, another day, or a row that has its hour")
        key[at[n]] = (*key[at[m]][:3], 1, at[n])
    return [k[4] for k in sorted(key)]


def resolve(R):
    """An answer for each row, worked out in the order of time: {how, c, name, id}. how: town (the place named is a town), inside (a spot inside the town, drawn at its middle),
    near (set by hand, or only the neighbourhood is known), sea, none."""
    G = gazetteer(); g = index(G.values()); when, rules = hand(); out = [None] * len(R); before = None; missing = {}; used = set()
    for i in order(R):
        d, place = R[i]["date"][:10], R[i]["place"]; areas = next((a for x, y, a in when if x <= d <= y), None)
        if areas is None:
            raise SystemExit(f"places.txt has no 'when' line for {d} ({place})")
        near = before["c"] if before else None
        rule = next(((k, v) for k, (t, p, v) in enumerate(rules) if d.startswith(t) and fits(p, place)), None)
        ans = None
        if rule:
            used.add(rule[0]); v = rule[1]
            if m := re.match(r"(sea )?(-?\d+\.?\d*), (-?\d+\.?\d*)(?: \| (.+))?$", v):
                ans = dict(how="sea" if m[1] else "near", c=[float(m[3]), float(m[2])], name="" if m[1] else m[4] or tokens(place)[0], id="")
            elif v.startswith("@"):
                n, _, a = v[1:].partition(", "); hit = find(g, [n], a.split() if a else areas, near)
                if not hit:
                    missing.setdefault(v, place); continue
                ans = dict(how="town" if fold(n) in fold(place) and not inside(place, n) else "inside", c=hit["c"], name=hit["name"], id=hit["id"])
            elif v == "before":
                ans = dict(before, how="near") if before else None
            elif v == "none":
                ans = dict(how="none", c=None, name="", id="")
            else:
                raise SystemExit(f"places.txt: answer not understood: {v}")
        elif place.startswith("At sea") and (m := POS.search(place)):
            ans = dict(how="sea", c=[-(int(m[4]) + int(m[5] or 0) / 60), (int(m[1]) + int(m[2] or 0) / 60) * (-1 if m[3] == "S" else 1)], name="", id="")
        else:
            t = tokens(place); hit = find(g, t, areas, near)
            if hit:
                ans = dict(how="town" if not inside(place, next(x for x in t if any(r is hit for y in (x, TAIL.sub("", x)) for r in g.get(fold(y), [])))) else "inside", c=hit["c"], name=hit["name"], id=hit["id"])
        out[i] = ans or dict(how="?", c=None, name="", id="")
        if out[i]["c"]:
            before = out[i]
    if missing:
        raise SystemExit("places.txt: GeoNames does not have " + "; ".join(f"{v} ({p})" for v, p in missing.items()))
    return out, [rules[k][1] for k in range(len(rules)) if k not in used]


def inside(place, town):
    """Whether the words name a spot in the town rather than the town: more than the town, its station, his lodging there."""
    rest = fold(re.sub(r"\[[^\]]*\]?|\([^)]*\)", " ", place)).replace(fold(town), " ")
    return bool(re.sub(r"\b(station|hotel|his|base|camp|the|at|in|to|for|out|back|city|vila|area)\b", " ", rest).strip())


def placed(R):
    L = {(r["from"], r["place"]): r for r in csv.DictReader(open(DIR + "/places.csv", encoding="utf-8"))}
    return [dict(how=x["how"], c=[float(x["lon"]), float(x["lat"])] if x["lon"] else None, name=x["name"], id=x["geonames"]) for x in (L[r["date"], r["place"]] for r in R)]


def leaps(R, at):
    """Neighbouring records that would need more than a train of his day: over 75 km an hour between two written hours, or over 1,100 km from one day to the next."""
    o = [i for i in order(R) if at[i]["c"] and dated(R[i])]; out = []
    for i, j in zip(o, o[1:]):
        d = km(at[i]["c"], at[j]["c"]); a, b = R[i]["date"], R[j]["date"]; days = date.fromisoformat(b[:10]).toordinal() - date.fromisoformat(a[:10]).toordinal()
        hours = days * 24 + (int(b[11:13]) + int(b[14:16]) / 60 - int(a[11:13]) - int(a[14:16]) / 60) if len(a) > 10 and len(b) > 10 else days * 24 + (12 if days == 0 else 20)
        if d > 25 + 75 * max(hours, 0) or d > 1100 * (days + 1):
            out.append((round(d), round(hours, 1), a, R[i]["place"][:60], at[i]["name"], b, R[j]["place"][:60], at[j]["name"]))
    return out


if __name__ == "__main__":
    if "--take" in sys.argv:
        shutil.copyfile(DOCS, TABLE)
    if len(read(DOCS)) != len(read(TABLE)):
        print(f"AVISO: the documents hold {len(read(DOCS))} rows, the copy built from {len(read(TABLE))}; --take brings the new ones")
    R = table(); out, idle = resolve(R); done = {}
    for r, a in zip(R, out):
        done.setdefault((r["date"], r["place"]), a)
    with open(DIR + "/places.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f); w.writerow(["from", "place", "how", "lat", "lon", "name", "geonames"])
        for (d, p), a in done.items():
            w.writerow([d, p, a["how"], *(([f"{a['c'][1]:.5f}", f"{a['c'][0]:.5f}"]) if a["c"] else ["", ""]), a["name"], a["id"]])
    left = [(r["date"], r["place"]) for r, a in zip(R, out) if a["how"] == "?"]
    print(len(R), "rows;", {k: sum(a["how"] == k for a in out) for k in ("town", "inside", "near", "sea", "none", "?")}, "| rules never used:", idle[:10])
    if "-v" in sys.argv:
        for d, p in left:
            print("?", d, p)
        for x in leaps(R, out):
            print("leap", *x)
        o = [i for i in order(R) if out[i]["c"]]
        for h, i, j in zip(o, o[1:], o[2:]):          # a place far off the way between its two neighbours is likely the wrong one of its name
            a, b, c = (out[k]["c"] for k in (h, i, j)); d = km(a, b) + km(b, c) - km(a, c)
            if d > 60 and out[i]["how"] != "sea" and max(km(a, b), km(b, c)) > 30 and km(a, c) < 3 * d:
                print("detour", round(d), R[i]["date"], R[i]["place"][:70], "=", out[i]["name"], out[i]["id"], "|", out[h]["name"], "|", out[j]["name"])
