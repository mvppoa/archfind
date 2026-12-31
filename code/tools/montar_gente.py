"""The register of the great people of the site and what links them: site/public/people.json, links.json (every pair: for the search and the tests) and links/<person>.json (the pairs of one person: what the pages read).
Read from trail/gente.txt (written by hand: nations, family, one person under two names) and from every trail on the site.
A link is one of these: family, step by step; a person who stands in both indexes; a day on which both are on record at one place; a record of one that names the other.
Run after any trail is built: .venv/Scripts/python.exe -X utf8 -B tools/montar_gente.py"""
import collections, datetime, itertools, json, math, pathlib, re, sys, unicodedata
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import igualar
ROOT = pathlib.Path(__file__).resolve().parents[1]
SITE = ROOT / "site" / "public"
AGE = 90          # years between two lives after which one name means two people
CLOSE, SPAN = 5, 45          # miles between two places that are taken to be one; days a record may span and still tell where he was

fold = lambda s: re.sub(r"[^a-z0-9]+", " ", "".join(c for c in unicodedata.normalize("NFKD", s.lower().replace("æ", "ae").replace("ð", "th").replace("þ", "th")) if not unicodedata.combining(c))).strip()
parts = lambda s, by=";": [x.strip() for x in s.split(by) if x.strip()]
year = lambda iso: int(iso[:4])
day = lambda iso: datetime.date.fromisoformat(iso).toordinal()


def miles(a, b):
    x = math.radians(b[0] - a[0]) * math.cos(math.radians((a[1] + b[1]) / 2)); return 3958.8 * math.hypot(x, math.radians(b[1] - a[1]))


def read(lines):
    H = dict(person={}, old=[], same=collections.defaultdict(dict), both=[], kin={}, child=[], page=[], look={}, away=set())
    for line in lines:
        if not line.strip() or line.startswith("#"): continue
        kind, *f = [x.strip() for x in line.split("|")]
        if kind == "person":
            crown = f[5].rsplit(" ", 2) if f[5] else None
            H["person"][f[0]] = dict(id=f[0], name=f[1], sex=f[2], nations=parts(f[3]), role=f[4], crown=crown and [crown[0], int(crown[1]), int(crown[2])], also=parts(f[6]))
        elif kind == "old": H["old"].append(dict(id=f[0], of=f[1], what=f[2]))
        elif kind == "same": H["same"][f[0]].update(x.split(":") for x in parts(f[1]))
        elif kind == "both": H["both"].append(tuple(tuple(x.strip().split(":")) for x in f[0].split("=")))
        elif kind == "kin": H["kin"][f[0]] = dict(name=f[1], sex=f[2], who=f[3])
        elif kind == "child": H["child"] += [(parts(f[0], ","), c, "" if f[2] == "-" else f[2]) for c in parts(f[1], ",")]
        elif kind == "look": H["look"][f[0]] = parts(f[3]) if len(f) > 3 else []          # the rest of the line is read by busca.py
        elif kind == "away": H["away"].add(f[0])          # taken off every list of the site; the files stay
        elif kind == "page": H["page"].append(dict(url=f[0], title=f[1]))
        else: sys.exit(f"gente.txt: a line of an unknown kind: {line.strip()}")
    gone = set(H["away"]); H["away"] |= {o["id"] for o in H["old"] if o["of"] in gone}; H["old"] = [o for o in H["old"] if o["of"] not in gone]
    for k in gone: H["person"].pop(k, None); H["look"].pop(k, None); H["same"].pop(k, None)
    return H


def put_away(lines, kept, away):
    """The lines of trails.json that stay, and those set aside. A line set aside comes back when its person is no longer away."""
    every = {x["id"]: x for x in [*kept, *lines]}.values(); order = lambda x: x["order"]
    return sorted((x for x in every if x["id"] not in away), key=order), sorted((x for x in every if x["id"] in away), key=order)


def check(H, trails):
    wrong, known = [], set(H["person"]) | set(H["kin"])
    index = {k: {p["id"] for p in t["people"]} for k, t in trails.items()}; stops = {k: {s["id"] for s in t["stops"]} for k, t in trails.items()}
    has = lambda t, i: i in index.get(t, ())
    for who, there in H["same"].items():
        if who not in H["person"]: wrong.append(f"same: no such person {who}")
        wrong += [f"same: {t}:{i} is not in that index" for t, i in there.items() if not has(t, i)]
    wrong += [f"both: {t}:{i} is not in that index" for pair in H["both"] for t, i in pair if not has(t, i)]
    for up, down, ground in H["child"]:
        wrong += [f"child: no such person {x}" for x in [*up, down] if x not in known]
        if ground: t, i = ground.split(":"); i in stops.get(t, ()) or has(t, i) or wrong.append(f"child: {ground} is neither a record nor a person")
    wrong += [f"person: {k} has no trail" for k in H["person"] if k not in trails]
    if wrong: sys.exit("gente.txt:\n  " + "\n  ".join(wrong))


def life(t):
    D, shift = t["days"], t.get("year_shift") or 0
    return year(D.get("born") or D["first"]) - shift, year(D.get("died") or D["last"]) - shift


def people(H, trails, finds, lines):
    out = []
    for k, p in H["person"].items():
        t, line = trails[k], lines.get(k, {}); a, b = life(t)
        out.append({**p, "from": a, "to": b, "years": line.get("years") or f"{a} to {b}", "stops": len(t["stops"]), "quotes": sum(len(s.get("quotes") or ()) for s in t["stops"]), "index": len(t["people"]) - 1,
                    "finds": len(finds[k]["places"]) if k in finds else 0, "finds_file": f"trail-{k}-finds.json" if k in finds else None, "languages": list(line.get("languages") or ()),
                    "old": [dict(id=o["id"], what=o["what"]) for o in H["old"] if o["of"] == k], "same": H["same"].get(k, {}), "words": H["look"].get(k, []), "shift": t.get("year_shift") or 0})
    n = collections.Counter(x for p in out for x in p["nations"])
    return dict(people=out, nations=[dict(name=x, n=c) for x, c in sorted(n.items(), key=lambda v: (-v[1], v[0]))], pages=H["page"])


# ---- family ------------------------------------------------------------------------------------------------------------------
def above(H, who):
    """Everyone a person descends from: id -> the steps up from the person, each (parent, child, ground)."""
    up, seen, front = collections.defaultdict(list), {who: []}, [who]
    for ps, c, g in H["child"]: up[c] += [(p, g) for p in ps]
    while front:
        nxt = []
        for x in front:
            for p, g in up[x]:
                if p not in seen: seen[p] = seen[x] + [(p, x, g)]; nxt.append(p)
        front = nxt
    return seen


def kin(H, a, b):
    who = {**H["kin"], **H["person"]}; name = lambda i: who[i]["name"]; man = lambda i, m, f: m if who[i]["sex"] == "m" else f
    A, B = above(H, a), above(H, b); shared = [x for x in A if x in B]
    if not shared: return None
    top = min(shared, key=lambda x: len(A[x]) + len(B[x])); up, down = A[top], B[top][::-1]
    steps = [dict(id=a, name=name(a), word="", ground="")] + [dict(id=p, name=name(p), word=man(c, "son of", "daughter of"), ground=g) for p, c, g in up] + [dict(id=c, name=name(c), word=man(p, "father of", "mother of"), ground=g) for p, c, g in down]
    for s in steps: s["who"] = who[s["id"]].get("who") or ""; s["great"] = s["id"] in H["person"]
    n, m = len(up), len(down)
    if not n or not m:
        old, young, far = (a, b, m) if not n else (b, a, n)
        short = f"{name(old)} is the {man(old, 'father', 'mother')} of {name(young)}" if far == 1 else f"{name(old)} is the {man(old, 'grandfather', 'grandmother')} of {name(young)}" if far == 2 else f"{name(young)} is a descendant of {name(old)}, {far} generations on"
    elif n == m == 1: short = f"{name(a)} and {name(b)} are " + {("m", "m"): "brothers", ("f", "f"): "sisters"}.get((who[a]["sex"], who[b]["sex"]), f"{man(a, 'brother', 'sister')} and {man(b, 'brother', 'sister')}")
    else: short = f"{name(a)} and {name(b)} both descend from {name(top)}"
    return dict(short=short, near=n + m, steps=steps)


def tree(H, trails):
    """The family lines between the great people, cut down to them and to the persons at whom the lines part: nodes and edges, with those passed over named on the edge."""
    great, down = set(H["person"]), collections.defaultdict(list)
    rooted = lambda x: x in great or any(p in great for p in above(H, x))
    for ps, c, _ in H["child"]:
        for p in ([p for p in ps if rooted(p)] or ps[:1]): down[p].append(c)          # a parent of whom no great person is above is left out where the other parent has one
    leads = lambda x: x in great or any(leads(c) for c in down.get(x, ()))
    kids = {p: [c for c in cs if leads(c)] for p, cs in down.items()}; stop = lambda x: x in great or len(kids.get(x, ())) > 1; who = {**H["kin"], **H["person"]}
    edges, todo = [], [x for x in H["person"]]; done = set()
    while todo:
        a = todo.pop(0)
        if a in done: continue
        done.add(a)
        for c in kids.get(a, ()):
            via = []
            while not stop(c): via.append(who[c]["name"]); c = kids[c][0]
            edges.append(dict(a=a, b=c, n=len(via) + 1, via=via)); todo.append(c)
    used = {x for e in edges for x in (e["a"], e["b"])}; order = [x for x in who if x in used]; order.sort(key=lambda x: x not in great)
    last = lambda x: int(re.findall(r"\d{3,4}", who[x]["who"])[-1])
    return dict(nodes=[dict(id=x, name=who[x]["name"], great=x in great, at=None if x in great else last(x)) for x in order], edges=edges)


# ---- people, days and places shared --------------------------------------------------------------------------------------------
def shared_people(H, trails, a, b):
    skip = lambda t: {t} | {there[t] for there in H["same"].values() if t in there}
    A, B = ({p["id"]: p for p in trails[t]["people"] if p["id"] not in skip(t)} for t in (a, b)); named = {fold(p["name"]): i for i, p in B.items()}
    (a0, a1), (b0, b1) = life(trails[a]), life(trails[b]); far = max(a0, b0) - min(a1, b1) > AGE
    pairs = {} if far else {i: named[fold(p["name"])] for i, p in A.items() if fold(p["name"]) in named}
    for x, y in H["both"]:
        for (t, i), (u, j) in ((x, y), (y, x)):
            if (t, u) == (a, b) and i in A and j in B: pairs[i] = j
    return sorted((dict(a=i, b=j, name=max(A[i]["name"], B[j]["name"], key=len), role=A[i]["role"], na=len(A[i]["seen"]), nb=len(B[j]["seen"])) for i, j in pairs.items()), key=lambda p: (-min(p["na"], p["nb"]), -p["na"] - p["nb"], p["a"]))


def shared_days(H, trails, a, b):
    if (trails[a].get("year_shift") or 0) != (trails[b].get("year_shift") or 0): return []
    held = lambda t: [s for s in trails[t]["stops"] if s.get("c") and s.get("grade") != "D" and day(s["hi"]) - day(s["lo"]) < SPAN]          # grade D: a letter that shows only where the office was
    said = lambda s: dict(zip(("words", "src", "where"), s["quotes"][0])) if s.get("quotes") else None
    out, B = [], sorted(held(b), key=lambda s: s["lo"])
    for s in held(a):
        for o in B:
            if o["lo"] > s["hi"]: break
            if o["hi"] >= s["lo"] and miles(s["c"], o["c"]) <= CLOSE: out.append(dict(kind="both", lo=max(s["lo"], o["lo"]), hi=min(s["hi"], o["hi"]), place=s["label"], a=s["id"], b=o["id"], ta=s["title"], tb=o["title"]))
    once = {}
    for d in out: once.setdefault((d["lo"], d["hi"], d["place"]), d)
    out = list(once.values())
    # the records of one that name the other, when they are not told above
    for t, u, side in ((a, b, "a"), (b, a, "b")):
        i = H["same"].get(u, {}).get(t); p = next((p for p in trails[t]["people"] if p["id"] == i), None); told = {d[side] for d in out if d["kind"] == "both"}; titles = {s["id"]: s for s in trails[t]["stops"]}
        for x in (p or dict(seen=()))["seen"]:
            if x.get("stop") in told or not x.get("lo") or day(x["hi"]) - day(x["lo"]) > 366: continue
            s = titles.get(x.get("stop")); d = dict(kind="named", lo=x["lo"], hi=x["hi"], place=x.get("place") or (s and s["label"]) or "", a=None, b=None, by=t, what=x["what"]); d[side] = x.get("stop"); out.append(d)
    return sorted(out, key=lambda d: (d["lo"], d["hi"], d["kind"]))


def links(H, trails):
    out = []
    for a, b in itertools.combinations(H["person"], 2):
        (a0, a1), (b0, b1) = life(trails[a]), life(trails[b]); lo, hi = max(a0, b0), min(a1, b1)
        out.append(dict(a=a, b=b, kin=kin(H, a, b), both_alive=[lo, hi] if lo <= hi else None, people=shared_people(H, trails, a, b), days=shared_days(H, trails, a, b)))
    return out


def by_person(L):
    """The pairs of each person, in the order of the table."""
    out = {}
    for x in L:
        for k in ("a", "b"): out.setdefault(x[k], []).append(x)
    return out


def write_by_person(L):
    to = SITE / "links"; to.mkdir(exist_ok=True); each = by_person(L)
    for f in to.glob("*.json"):
        if f.stem not in each: f.unlink()
    for k, v in each.items(): (to / f"{k}.json").write_text(json.dumps(v, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")


def main():
    J = lambda f: json.loads((SITE / f).read_text(encoding="utf-8")); igualar.main()
    H = read((ROOT / "trail" / "gente.txt").read_text(encoding="utf-8").splitlines()); aside = ROOT / "trail" / "away.json"
    here, kept = put_away(J("trails.json"), json.loads(aside.read_text(encoding="utf-8")) if aside.exists() else [], H["away"]); lines = {t["id"]: t for t in here}
    aside.write_text(json.dumps(kept, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    lost = [t for t in lines if t not in H["person"] and t not in {o["id"] for o in H["old"]}]
    if lost: sys.exit(f"gente.txt says nothing of {', '.join(lost)}, which trails.json holds: add a person or an old line")
    for o in H["old"]: lines[o["id"]]["part_of"] = o["of"]          # a study that belongs to a life: the pickers name the life once
    (SITE / "trails.json").write_text(json.dumps(list(lines.values()), ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    trails = {k: J(lines[k]["file"]) for k in H["person"] if k in lines}; check(H, trails)
    finds = {k: J(f"trail-{k}-finds.json") for k in trails if (SITE / f"trail-{k}-finds.json").exists()}
    P, L = people(H, trails, finds, lines), links(H, trails); P["tree"] = tree(H, trails)
    for f, o in (("people.json", P), ("links.json", L)): (SITE / f).write_text(json.dumps(o, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    write_by_person(L)
    print(f"{len(P['people'])} people of {len(P['nations'])} nations; {sum(bool(x['kin']) for x in L)} of {len(L)} pairs linked by family, {sum(bool(x['people']) for x in L)} by people of both indexes, {sum(bool(x['days']) for x in L)} by days or records")
    for x in L:
        if x["people"] or x["days"]: print(f"  {x['a']} and {x['b']}: {len(x['people'])} people, {sum(d['kind'] == 'both' for d in x['days'])} days at one place, {sum(d['kind'] == 'named' for d in x['days'])} more records that name the other")


if __name__ == "__main__":
    main()
