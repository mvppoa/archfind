"""Builds the trail of a person who lived outside Britain, from the hand files of trail/<id>/ (read and checked by leitor.py).
Usage: python -X utf8 -B trail/kit/mundo.py ID OUTFOLDER        (site/public to put it on the site; any other folder for a trial)
The difference from construir.py: kilometres, the coast of the whole world, roads drawn for the person (roads.txt: name | sure, likely or assumed | why | sources | places in order),
years before Christ or the calendar of today (pessoa.py: shift, calendar), mountains and deserts from serras.txt. A leg is a sea passage when its later stop has the party `ship`, or when
pessoa.py lists its stages under sea. In vida.txt the line `V words` says that the text brings him straight from the stop before, however long that took.
The dated letters of seal.txt, if there are any, become stops of their own (pessoa.py: seal = gap, show, one, many, title, limits).
Writes: trail-<id>.json, roads-<id>.geojson, export/<id>.csv, export/<id>.geojson and, when OUTFOLDER is site/public, the person's line in trails.json. With any problem it writes nothing."""
import csv, hashlib, json, math, os, pickle, re, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chao, dia, leitor
from leitor import ROOT
import dias, mar, viagem
from trilha import MONTHS, miles
from montagem import feature, register

MI = 1.609344
GRADES = {"A": ["Day on record", "A source gives the day, or days so close that no more than a week is open."], "B": ["Month or season on record", "A source gives the month, the season or an event whose time is known, not the day."],
          "C": ["Year or order only", "The sources give the year, or only what came before and after."], "D": ["Told later, or worked out", "A later writer tells it, or the place is worked out from what the sources say of others."]}
SITES = dict(known=["Site known", "The place is known, by its ruins or because it kept its name."], probable=["Site probable", "The place is known to within a few kilometres, not the exact spot."], area=["Area only", "The text names a country, a river or a lost place. The marker stands in it for the eye."], disputed=["Site disputed", "More than one place is claimed for it."])
HOW = dict(text="The source gives the day.", span="The source gives a span, or the days are set by what came before and after.", year="Only the year, or the order of events, is known.", guess=dia.HOW["guess"], later=dia.HOW["later"], open=dia.HOW["open"])
WORD = dict(road="on roads", open="over open country", marsh="through desert or marsh", moor="over mountains")
MON = [m[:3] for m in MONTHS]; up = lambda s: s[:1].upper() + s[1:]
n_ = lambda x: f"{round(x):,}"
said = lambda n, w: f"{n:,} {w}" + ("" if n == 1 else "s")


HERS = dict(he="she", him="her", his="her", himself="herself")
def of(text, sex): return re.sub(r"\b([Hh]e|[Hh]im|[Hh]is|[Hh]imself)\b", lambda m: HERS[m[0]] if m[0] in HERS else up(HERS[m[0].lower()]), text) if sex == "f" else text          # the builder's own sentences, for a woman's life


def gap_words(n): return "no day" if n <= 0 else said(n, "day") if n < 60 else f"about {round(n / 30.4)} months" if n < 700 else f"about {round(n / 365.25)} years"


def cities(box):
    """The towns of today inside a box, for telling what a way goes by: [(name, lon, lat, people)]. GeoNames, CC BY 4.0."""
    with zipfile.ZipFile(f"{ROOT}/trail/pedro/download/geonames-cities500.zip") as z: lines = z.read("cities500.txt").decode("utf-8").splitlines()
    out = []
    for l in lines:
        c = l.split("\t"); x, y = float(c[5]), float(c[4])
        if box[0] < x - 360 < box[2]: x -= 360          # a box that runs west of the date line
        if box[0] < x < box[2] and box[1] < y < box[3]: out.append((c[1], x, y, int(c[14] or 0)))
    return out


def shore(box):
    """The land inside a box. One that runs west of the date line (less than 180 degrees west) gets the land of the other side as well, moved round the world."""
    rings = chao.coast(box)
    return rings + [[(x - 360, y) for x, y in r] for r in chao.coast((box[0] + 360, box[1], 180, box[3]))] if box[0] < -180 else rings


def grades_of(K):
    """The grades of a life. Dated letters are held to be no better than a month, for the clerks may have worked apart from the ruler, and the legend has to say so."""
    g = dict(K.cfg.get("grades", GRADES)); note = " Dated letters stand here too, even when the day is written on them, because the clerks may have worked apart from the ruler."
    if K.seal: g["B"] = [g["B"][0], g["B"][1] + note]
    return g


class World:
    """One life with its ground: works out the ways and makes the file for the site."""

    def __init__(self, K, towns=None, kept=True):
        self.K, self.C, self.time = K, K.cfg, K.time; C = self.C; self.her = lambda s: of(s, C.get("sex", "m")); self.box, self.cell = C["box"], C.get("cell", 0.1); self.stops = [dict(s) for s in K.vida]; self.stops += self.dated() if K.seal else []; self.stops.sort(key=lambda s: (s["lo"], s["hi"])); self.by = {s["id"]: s for s in self.stops}
        self.roads = [dict(id=f"m{i:02d}", name=r["name"], sure=r.get("sure", "assumed"), why=r.get("why", ""), src=r.get("src", []), line=[[round(v, 4) for v in K.town(t)] for t in r["towns"]]) for i, r in enumerate(K.roads, 1)]
        self.areas = [a for a in chao.rough() if a[1] not in C.get("no_areas", [])]; self.ground = chao.Ground(self.box, shore(self.box), self.roads, self.cell, self.areas, C.get("water", ())); self.party = {k: dict(v, slow=dict(dict(road=1, open=1.3, moor=2.5, marsh=2.5), **v.get("slow", {}))) for k, v in C["parties"].items()}
        self.near = {}; self.kept = os.path.join(K.here, "work", "ways.pickle") if kept else None; self.ways = {}
        for name, x, y, pop in (cities(self.box) if towns is None else towns): self.near.setdefault((int(x // .25), int(y // .25)), []).append((pop, name, x, y))
        self.stamp = hashlib.sha256(json.dumps([[r["line"] for r in self.roads], self.areas, self.box, self.cell, C.get("water", [])]).encode() + open(chao.__file__, "rb").read()).hexdigest()
        if self.kept and os.path.exists(self.kept):
            with open(self.kept, "rb") as f: s, w = pickle.load(f)
            self.ways = w if s == self.stamp else {}

    def dated(self):
        """The stays shown by the dated letters of seal.txt. Letters given where a told stop puts him, on the same days, are added to that stop."""
        given = {(x["words"], x["where"]): (x["place"], x["d"]) for x in self.K.seal}; tongue = self.C.get("tongues", {})
        def english(q):          # the paper has no more to say than its place and day, so these are put into English by program
            if q[3] or q[1] not in tongue: return q
            place, d = given[q[0], q[2]]; return [*q[:3], f"Given at {self.K.places[place]['label']} on {self.time.words(d, d)}."]
        S, told, out = self.C["seal"], self.stops, []; begun = sorted((s["lo"], s["group"]) for s in told); ids = {s["id"] for s in told}
        for r in self.K.runs([dict(s) for s in told], S["gap"], S.get("seat", ()), S.get("seat_gap")):
            n = len(r["quotes"]); few = [english(q) for q in r["quotes"][:S.get("show", 3)]]; more = f" The first {len(few)} are shown here." if len(few) < n else ""; one = r["lo"] == r["hi"]
            what = f"{said(n, S['one']) if n == 1 else f'{n:,} ' + S['many']} {'was' if n == 1 else 'were'} given here{' this day' if one else ' in these days'}." + more; host = next((s for s in told if s["place"] == r["place"] and s["lo"] - 1 <= r["lo"] and r["hi"] <= s["hi"] + 1), None)
            if host: host["q"] = host["q"] + few; host["what"] += " " + what; continue
            id = "d" + r["date"]; id += "" if id not in ids else "-" + r["place"]; ids.add(id)
            out.append(dict(id=id, place=r["place"], lo=r["lo"], hi=r["hi"], party=S.get("party", self.C["usual"]), grade="B", battle=0, title=f"{self.K.places[r['place']]['label']}: {S['title']}", what=what, limits=S["limits"], q=few, people=[], group=next((g for lo, g in reversed(begun) if lo <= r["lo"]), begun[0][1])))
        return out

    def keep(self):
        if self.kept:
            os.makedirs(os.path.dirname(self.kept), exist_ok=True)
            with open(self.kept, "wb") as f: pickle.dump((self.stamp, self.ways), f)

    def passed(self, coords, skip=()):
        """Up to five towns of today that a stretch goes by."""
        total = chao.length(coords); step, since, out = max(25, total / 8), 0, []
        for p, q in zip(coords, coords[1:]):
            n = max(1, math.ceil(chao.km(p, q) / 15))
            for i in range(1, n + 1):
                since += chao.km(p, q) / n
                if since < step: continue
                at = [p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n]; cx, cy = int(at[0] // .25), int(at[1] // .25)
                found = max((x for a in (cx - 1, cx, cx + 1) for b in (cy - 1, cy, cy + 1) for x in self.near.get((a, b), ()) if chao.km(at, x[2:]) < 15), default=None)
                if found and found[1] not in out and not any(found[1].lower() in k.lower() or k.lower() in found[1].lower() for k in skip): out.append(found[1]); since = 0
        return out if len(out) <= 5 else [out[round(i * (len(out) - 1) / 4)] for i in range(5)]

    def by_land(self, a, b, party, names):
        P = self.party[party]; P = dict(P, name="By land, before or after the ship") if party == "ship" else P; near = chao.km(a, b)
        if near < min(7.5, 0.65 * self.cell * 111):          # shorter than a square of the grid, so no way can be worked out
            town = near < 2.5; how = "through the town" if town else "in a straight line"; text = f"{P['name']}: {near:.1f} km {how}."; line = [[round(x, 4) for x in c] for c in (a, b)]
            return dict(coords=line, km=round(near, 1), days=near / P["per_day"], by=dict(road=near), roads=[], text=text, directions=[dict(ground="road", road=None, miles=round(near / MI, 1), km=round(near, 1), coords=line, text=f"From {names[0]}, {near:.1f} km {how}, to {names[1]}.")], why="Both places lie in one town. The line is straight, for the streets are not drawn." if town else "The two places are too close together for the ground map of this trail, so the line is straight.")
        key = ("land", tuple(a), tuple(b), json.dumps(P["slow"], sort_keys=True), P["per_day"])
        if key not in self.ways: self.ways[key] = self.ground.route(a, b, P)
        w = self.ways[key]; by = {k: v for k, v in w["by"].items() if round(v)}; dirs = []
        for i, s in enumerate(w["stretches"]):
            by_way = self.passed(s["coords"], names); road = f"on {s['road']}" if s["road"] else WORD[s["ground"]]
            if s["ground"] in ("moor", "marsh"): road += next((f" ({n})" for k, n, r in self.areas if k == s["ground"] and mar.inside(s["coords"][len(s["coords"]) // 2], r)), "")
            dirs.append(dict(ground=s["ground"], road=s["road"], miles=round(s["km"] / MI, 1), km=round(s["km"], 1), coords=[[round(x, 4) for x in c] for c in chao.thin(s["coords"], 25 * self.cell * 10)], text=(f"From {names[0]}, " if i == 0 else "then ") + f"{n_(s['km'])} km {road}" + (f", by {', '.join(by_way)}" if by_way else "") + (f", to {names[1]}." if i == len(w["stretches"]) - 1 else ".")))
        for d in dirs: d["text"] = up(d["text"])
        text = f"{P['name']}: {n_(w['km'])} km, {viagem.days_text(w['days'])} on the way at {P['per_day']:g} km a day on a road. Of the way, " + ", ".join(f"{n_(by[k])} km {WORD[k]}" for k in WORD if k in by) + "."
        return dict(coords=[[round(x, 4) for x in c] for c in w["coords"]], km=round(w["km"], 1), days=w["days"], by=by, roads=w["roads"], text=text, directions=dirs, why=f"The model takes the way that costs {'the traveller' if party == 'ship' else P['name'][:1].lower() + P['name'][1:]} the least time over the roads and the ground drawn for this page. It is {n_(w['km'])} km against {n_(chao.km(a, b))} in a straight line.")

    def by_sea(self, a, b, names):
        key = ("sea", tuple(a), tuple(b))
        if key not in self.ways: self.ways[key] = self.ground.sail(a, b)
        w = self.ways[key]; nm = w["km"] / 1.852; h = nm / self.C["knots"][0]; runs = mar.courses(w["coords"], least=max(8.0, nm / 12)); told = mar.courses_told(runs)
        dirs = [dict(ground="sea", road=None, miles=round(r["nm"] * 1.852 / MI, 1), km=round(r["nm"] * 1.852, 1), coords=[[round(x, 4) for x in c] for c in r["coords"]], text=(f"From {names[0]}, " if i == 0 else "Then ") + f"{told[i]} sea miles {r['point']} over the water" + (f", to {names[1]}." if i == len(runs) - 1 else ".")) for i, r in enumerate(runs)]
        return dict(coords=[[round(x, 4) for x in c] for c in w["coords"]], km=round(w["km"], 1), nm=round(nm, 1), hours=round(h, 2), days=h / 24, courses=mar.courses_words(runs), directions=dirs, text=f"By sea from {names[0]} to {names[1]}: {round(nm):,} sea miles, {mar.hours_text(h)} at {self.C['knots'][0]:g} knots.")

    def leg(self, a, b):
        """The way between two stops in its stages: by land, by sea, or both."""
        K, C = self.K, self.C; A, B = K.places[a["place"]], K.places[b["place"]]; stages, note = C.get("sea", {}).get((a["id"], b["id"]), ([("sea", None)], self.her("The text says that he came by ship. The way over the water is worked out.")) if b["party"] == "ship" else ([("land", None)], ""))
        party = b["party"] if b["party"] in self.party else C["usual"]; at, names, parts, dirs, by, roads, text, why, havens = A["c"], [A["label"]], [], [], {}, [], [], [note] if note else [], []; km = nm = hours = days = 0; turn = 0          # degrees to add once a ship has crossed the date line, so that its line goes on and does not run back round the world
        for i, (kind, to) in enumerate(stages):
            end, name = (B["c"], B["label"]) if i == len(stages) - 1 else (K.town(to), K.places[to]["label"] if to in K.places else to.split("@")[0])
            if kind == "sea": w = self.by_sea(at, end, (names[-1], name)); nm += w["nm"]; hours += w["hours"]; by["sea"] = by.get("sea", 0) + w["km"]; havens += [names[-1], name]; parts.append(dict(kind="sea", coords=w["coords"], nm=w["nm"], hours=w["hours"], courses=w["courses"]))
            else:
                w = self.by_land(at, end, party, (names[-1], name)); roads += w["roads"]; why.append(w["why"]); parts.append(dict(kind="land", coords=w["coords"]))
                for k, v in w["by"].items(): by[k] = by.get(k, 0) + v
            if turn: shift = lambda cs: [[round(x + turn, 4), y] for x, y in cs]; parts[-1]["coords"] = shift(parts[-1]["coords"]); w = dict(w, directions=[dict(d, coords=shift(d["coords"])) for d in w["directions"]])
            km += w["km"]; days += w["days"]; dirs += w["directions"]; text.append(w["text"]); names.append(name); at = end
            if kind == "sea" and abs(end[0]) >= 180: way = 360 if end[0] > 0 else -360; at, turn = [end[0] - way, end[1]], turn + way
        if nm: why.append("A ship went where the wind allowed, so the true track was longer than the line drawn. Wind and waiting in port are not reckoned.")
        land = days - hours / 24; days_text = viagem.days_text(days) if not nm else f"{mar.hours_text(hours)} at sea" + (f" and {viagem.days_text(land)} by land" if land > 0.01 else "")
        tv = dict(coords=[c for p in parts for c in p["coords"]], miles=round(km / MI, 1), km=round(km, 1), days=round(days, 2), days_text=days_text, party=party, by_ground={k: round(v / MI, 1) for k, v in by.items()}, roads=list(dict.fromkeys(roads)), text=" ".join(text), check="", fits=None, directions=[dict(d, n=i) for i, d in enumerate(dirs, 1)], why_way=" ".join(why))
        if nm: tv.update(parts=parts, nm=round(nm, 1), hours=round(hours, 2), havens=havens)
        return tv, note

    def legs(self):
        out, cross = [], []; C, K = self.C, self.K; apart = C.get("apart", 45)
        for a, b in zip(self.stops, self.stops[1:]):
            A, B = K.places[a["place"]], K.places[b["place"]]
            if miles([A["c"], B["c"]]) < 0.3: continue
            tv, note = self.leg(a, b); gap, most = b["lo"] - a["hi"], b["hi"] - a["lo"]; came = b.get("came", ""); assumed = gap > apart and not came; sea = "nm" in tv
            if not assumed:
                tv["fits"] = tv["days"] <= max(0.5, most) + 0.25; tv["text"] += f" The records leave {said(most, 'day') if most else 'part of a day'} at most" + (": it fits." if tv["fits"] else f". The model needs {tv['days']:.0f}, so it does not fit: {C.get('misfit', 'he went faster than the pace taken here, or a date is wrong')}.")
            text = f"Assumption. {up(gap_words(gap))} lie between these two records, and no text saved here says where he was in between." if assumed else came or "Both ends are on record and stand close in time, so he made this journey. The way itself is worked out, not recorded."
            text = text if came else self.her(text); km = round(chao.km(A["c"], B["c"]), 1); id = f"r{len(out) + 1:03d}"; said_by = b["quotes"][0]
            out.append(dict(id=id, a=a["id"], b=b["id"], cls=7 if sea and assumed else 5 if assumed else 2, cls_text=text, summary=f"{n_(tv['km'])} km, {tv['days_text']}" + (f" ({round(tv['nm']):,} sea miles)" if sea else ""), note=self.her("What would overturn it: a record that puts him somewhere else between the two.") if assumed else "",
                            time=dict(says=said_by[0], src=said_by[1], where=said_by[2], label=self.her("The words that bring him there"), days=None) if came else None, assumed=assumed, gap_years=max(0, gap) // 365, party=tv["party"], only_one=True, sea=sea, close=not assumed, most_days=most, gap_text=gap_words(most) + " can lie between the two records",
                            routes=[dict(id="v1", label="", why="", places=[A["label"], B["label"]], miles=round(km / MI, 1), km=km, coords=[A["c"], B["c"]], kinds=["assumed" if assumed else "straight"], travel=tv)]))
            if sea: h = tv.pop("havens"); cross.append(dict(id=id, year=self.time.year(b["lo"]), when=self.time.words(b["lo"], b["hi"]), a=h[0], b=h[-1], havens=note, wind="", leg=id, undrawn="", recorded=not assumed, nm=tv["nm"], hours=tv["hours"], drawn=[h[0], h[-1]], quotes=b["quotes"][:1]))
        self.keep(); return out, cross

    def days(self, died, start):
        """What the day view needs: the records day by day, the guess for the days between, and how far such guesses fall from the truth."""
        t = self.time; P = self.K.places; R = [dict(id=s["id"], lo=s["lo"], hi=s["hi"], c=P[s["place"]]["c"]) for s in self.stops]; first, last = R[0]["lo"], max(r["hi"] for r in R)
        segs = [dict(a=t.iso(x["a"]), b=t.iso(x["b"]), has=x["has"], prev=x["prev"], next=x["next"], guess={k: v for k, v in x["guess"].items() if v is not None}) for x in dias.segments(R, [], first, last)]
        loo = dias.leave_one_out([r for r in R if r["id"] not in self.C.get("not_alive", [])], []); xs = sorted(x["miles"] for x in loo); q = lambda f: xs[int(f * (len(xs) - 1))]
        kind = lambda x: "a record of the same year" if x["rule"] == "that year" else "the nearest record, within a month" if x["days_off"] <= 31 else "the nearest record, within a year" if x["days_off"] <= 366 else "the nearest record, more than a year away"
        by = [dict(rule=k, n=len(v), median=round(dias.median(v), 1), worst=max(v)) for k in dict.fromkeys(map(kind, loo)) for v in [[x["miles"] for x in loo if kind(x) == k]]]
        text = f"How far off the guess is was measured, not assumed. Each of the {len(loo)} records dated to a year or closer was hidden in turn, and its place guessed from all the others. The guess fell a median of {dias.median(xs) * MI:,.0f} km from the place on record. A quarter of them were more than {q(.75) * MI:,.0f} km off, and the worst {xs[-1] * MI:,.0f} km."
        note = "Every record has an earliest and a latest day. " + self.C["days_note"]; guess = "On a day without a record the page shows the record whose span holds the day, or else the one nearest in time. That is a guess, and it is marked as one."
        return dict(note=note, seasons="", first=t.iso(first), last=t.iso(last), born=t.iso(first), died=t.iso(self.by[died]["lo"]), how=HOW, chains=[], segments=segs, error=dict(rows=[dict(x, day=t.iso(x["day"])) for x in loo], n=len(loo), median=round(dias.median(xs), 1), q1=round(q(.25), 1), q3=round(q(.75), 1), worst=xs[-1], by=by, text=text),
                    reach_note=self.her("No ground he could have covered between two records is shaded for this trail."), close_days=self.C.get("apart", 45), start=dict(day=t.iso(self.by[start]["lo"]), who=[self.K.id]), share_note="", guess_note=guess)

    def urls(self):
        out = {}
        for d in self.K.folders + self.C.get("lists", []):
            for f in (f"{ROOT}/documents/{d}/files.json", f"{ROOT}/documents/{d}/texts/files.json"):
                if os.path.exists(f): out.update({os.path.basename(x["dest"]): x["page"] for x in json.load(open(f, encoding="utf-8"))["files"] if "dest" in x})
        return out

    def build(self):
        K, C, t = self.K, self.C, self.time; ID, PLACES, PEOPLE = K.id, K.places, K.people; legs, cross = [], []
        for s in self.stops: s["quotes"] = s["q"]
        legs, cross = self.legs(); in_leg = {i for l in legs if not l["assumed"] for i in (l["a"], l["b"])}; grades = grades_of(K); title = {g["id"]: g["title"] for g in K.groups}; stops = []
        for n, s in enumerate(self.stops, 1):
            P, lo, hi = PLACES[s["place"]], s["lo"], s["hi"]; y, m, d = t.date_of(lo); exact = one = lo == hi; when = t.words(lo, hi); kind = "text" if one else "span" if hi - lo < 180 else "year"; short = f"{d} {MON[m - 1]} {t.year(lo)}"
            if one: kind, exact, when = dia.how(when, grades[s["grade"]][1], s["limits"] or "", s["id"]); short = "about " + short if kind == "guess" else short
            why = [dict(k="with", label="Who was there", text="; ".join(f"{PEOPLE[p]['name']}, {w}" for p, w in s["people"]) + ".", quotes=[], silent=False)] if s["people"] else []
            stops.append(dict(id=s["id"], n=n, name=P["label"], label=P["label"], title=s["title"], place=up(P["at"]), printed_place=P["label"], gids=[], c=P["c"], abroad=False, cc=P["cc"], grade=s["grade"], in_line=s["id"] in in_leg, place_uncertain=P["site"] != "known", site=P["site"], site_text=(f"The marker stands at {P['at']}. " + P["note"]).strip(), site_src=[], candidates=[], group=title[s["group"]],
                              year=y, label_date=short if one else t.year(lo), date_printed="", date_src=[], date_note="", what=s["what"], quotes=s["quotes"], proves=grades[s["grade"]][1], limits=s["limits"] or self.her("It does not say how long he stayed, or by what way he came."), limits_src=[], lo=t.iso(lo), hi=t.iso(hi), days=hi - lo + 1,
                              when=when, date_shown=when, date_iso=t.iso(lo), date_exact=exact, how=kind, how_text=HOW[kind], days_why="", days_src=[], stay=0, chain=None, why=why, refs=[]))
        seen = lambda s, what: dict(lo=t.iso(s["lo"]), hi=t.iso(s["hi"]), when=next(x["when"] for x in stops if x["id"] == s["id"]), c=PLACES[s["place"]]["c"], place=PLACES[s["place"]]["label"], rough="", stop=s["id"], what=what, **next(({"set": x["how"]} for x in stops if x["id"] == s["id"] and x["how"] in ("guess", "later", "open")), {}))
        people = [dict(id=ID, name=C["person"], also=C["also"], role=C["role"], kind=C["kind"], seen=[dict(seen(s, s["title"]), n=n) for n, s in enumerate(self.stops, 1)])]
        for p in PEOPLE.values(): people.append(dict(id=p["id"], name=p["name"], also=p["also"], role=p["role"], kind=p["kind"], seen=[dict(seen(s, w), quote=s["quotes"][0][0], src=s["quotes"][0][1], where=s["quotes"][0][2]) for s in self.stops for i, w in s["people"] if i == p["id"]]))
        used = {q[1] for s in self.stops for q in s["quotes"]} | {k for r in self.roads for k in r["src"]}; url, fixed = self.urls(), C.get("urls", {}); tongue = C.get("tongues", {})
        sources = {k: dict(short=v["short"], title=v["title"], imprint=v["imprint"], kind=v["kind"], url=fixed.get(k) or url[os.path.basename(K.path(k))], edition="", **({"lang": tongue[k]} if k in tongue else {})) for k, v in K.sources.items() if k in used}
        near = [l for l in legs if not l["assumed"]]; fit = sum(l["routes"][0]["travel"]["fits"] for l in near); land = sum(l["routes"][0]["travel"]["km"] - l["routes"][0]["travel"].get("nm", 0) * 1.852 for l in legs); on = sum(l["routes"][0]["travel"]["by_ground"].get("road", 0) for l in legs) * MI
        facts = dict(stops=len(stops), exact=sum(s["date_exact"] for s in stops), crossings=len(cross), quotes=sum(len(s["quotes"]) for s in stops), km=f"{round(land):,}", people=len(PEOPLE), roads=len(self.roads)); finding = C["finding"].format(**facts); days = self.days(C["died"], C["start"])
        model = f"{len(legs)} moves are drawn. For {len(near)} the records follow each other closely or the text brings {self.her('him')} from one to the other, and {fit} of these fit into the days the records leave. {len(legs) - len(near)} are assumed, because much time lies between."
        roads_note = C["roads_note"] + f" {len(self.roads)} roads and river ways were drawn by this project, straight from place to place: whole where a text or remains prove the road, thin and dashed where it is assumed. The bends between two places are not known."
        ground = "Land and sea are those of today's coast (Natural Earth, 1:10 million). Mountains and deserts are rough outlines drawn by hand for this project; the heights of the ground are not in the model, so the ways cross ranges only by the roads drawn through them."; heading = C.get("roads_heading", "Roads of the time")
        F = [feature("LineString", r["line"], id=r["id"], sure=r["sure"], en=r["name"][:1].upper() + r["name"][1:], name=r["name"], why_en=r["why"], src=r["src"], certainty=dict(known="Certain", likely="Conjectured").get(r["sure"], "Hypothetical"), rank="Main Road", km=round(chao.length(r["line"]), 1)) for r in self.roads]; xy = [PLACES[s["place"]]["c"] for s in self.stops]
        out = dict(id=ID, person=C["person"], lead=dict(id=ID, name=C["name"], **({"woman": True} if C.get("sex") == "f" else {})), lang="en", calendar=C.get("calendar", "julian"), year_shift=C.get("shift", 0), church=False, units="km", title=C["title"], quote_note=C.get("quote_note", "Put into plain English for this page, not checked by a scholar"), words=True, scope=C["scope"], finding=finding, plain_stops=True, lines="straight",
                   lines_note=f"The thick line is the way by the travel model{'; where it is blue, it is a passage by sea' if cross else ''}. {roads_note}", marks_note="A question mark after a number means that the exact spot is not known. A dashed grey line is a way between two records that lie far apart in time: it is assumed.",
                   roman=dict(own=True, heading=heading, file=f"roads-{ID}.geojson", source=dict(name=heading, title=f"{len(F)} roads drawn for this page", version="1", published="2026", by="this project", doi="", url="", licence="", paper="", paper_url="", file=f"roads-{ID}.geojson")),
                   travel=dict(finding=model, note=C["pace_note"], sources=[], parties={k: dict(v, per_day=round(v["per_day"] / MI, 2), who=v.get("who", "")) for k, v in self.party.items()}, raids={}), ground=dict(note=ground, areas=[]),
                   heat=[dict(c=PLACES[s["place"]]["c"], w=s["battle"] / 5, kind="battle" if s["battle"] == 5 else "siege", year=t.date_of(s["lo"])[0], stop=s["id"]) for s in self.stops if s["battle"]], thanes=None, court=None, danes=None, days=days,
                   people=people, why_rows={"with": "Who was there"}, grades=grades, sites=SITES, sources=sources, stops=stops, groups=[dict(title=g["title"], note="", stops=[s["id"] for s in self.stops if s["group"] == g["id"]]) for g in K.groups], legs=legs, overlays=[],
                   crossings=dict(finding=C.get("sea_finding", ""), list=cross), sea=dict(note=f"The way by sea is the shortest line over the water on a grid of about {round(self.cell * 111)} km, a little off the shore. Straits and islands smaller than that are not seen.", havens_note="", knots=C["knots"][0], knots_why=C["knots"][1], timed=[], marks="") if cross else None,
                   method=[["Words.", "Every quotation was checked by program against the saved text. The scans have slips of the machine, and they are left as they stand."]] + [[a, b.format(**facts)] for a, b in C["method"]]
                          + [["Two marks.", "The grade says how closely a source dates the record. The site mark says how well the place is known."], ["Roads.", roads_note], ["Ways by land.", model + " " + C["pace_note"]]] + ([["Sea.", C["knots"][1]]] if cross else []) + [["Ground.", ground], ["Guess.", days["guess_note"] + " " + days["error"]["text"]], ["Not done.", C["not_done"]]],
                   exports=[[f"export/{ID}.csv", "Every quotation with its place, days and source (CSV)"], [f"export/{ID}.geojson", "Stops and ways (GeoJSON)"], [f"roads-{ID}.geojson", "The roads (GeoJSON)"]], year_range=None, grade_e_label=None, find_hint=C["find_hint"], add_hint=C.get("add_hint", C["find_hint"].replace("Type a name", "Add a person")), index_note=C["index_note"],
                   bbox=[min(x for x, _ in xy), min(y for _, y in xy), max(x for x, _ in xy), max(y for _, y in xy)])
        if os.path.exists(os.path.join(K.here, "achados.py")): out["finds"] = f"trail-{ID}-finds.json"
        return out, dict(type="FeatureCollection", name=heading, features=F)

    def real(self, n):
        """A day as other programs read it: 1 BC is the year 0000, and 331 BC the year -0330."""
        y, m, d = self.time.date_of(n); y -= self.time.shift; return f"{'-' if y < 0 else ''}{abs(y):04d}-{m:02d}-{d:02d}"

    def write(self, out, folder):
        T, roads = out; ID = self.K.id; os.makedirs(f"{folder}/export", exist_ok=True)
        def dump(name, x):
            with open(f"{folder}/{name}", "w", encoding="utf-8", newline="\n") as f: json.dump(x, f, ensure_ascii=False, separators=(",", ":"))
        dump(f"trail-{ID}.json", T); dump(T["roman"]["file"], roads); S, G = T["sources"], T["grades"]
        with open(f"{folder}/export/{ID}.csv", "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f); w.writerow("number,stop,period,title,place,marker_lon,marker_lat,site_status,grade,grade_meaning,when,earliest_day,latest_day,calendar,what,quotation,english,source,where_in_source,source_url,does_not_show,people".split(","))
            for s, r in zip(T["stops"], self.stops):
                for q in s["quotes"]: w.writerow([s["n"], s["id"], s["group"], s["title"], s["label"], *s["c"], SITES[s["site"]][0], s["grade"], G[s["grade"]][0], s["when"], self.real(r["lo"]), self.real(r["hi"]), T["calendar"], s["what"], q[0], q[3], f"{S[q[1]]['title']} ({S[q[1]]['imprint']})", q[2], S[q[1]]["url"], s["limits"], s["why"][0]["text"] if s["why"] else ""])
        fc = [feature("Point", s["c"], kind="stop", **{k: s[k] for k in ("id", "title", "label", "grade", "when", "what", "limits")}, earliest_day=self.real(r["lo"]), latest_day=self.real(r["hi"])) for s, r in zip(T["stops"], self.stops)]
        fc += [feature("LineString", p["coords"], kind="passage_by_sea" if p["kind"] == "sea" else "way_by_travel_model", line_id=l["id"], journey=" to ".join(l["routes"][0]["places"]), status="assumed" if l["assumed"] else "both ends on record; the way is modelled") for l in T["legs"] for p in (l["routes"][0]["travel"].get("parts") or [dict(kind="land", coords=l["routes"][0]["travel"]["coords"])])]
        dump(f"export/{ID}.geojson", dict(type="FeatureCollection", features=fc))


def within(K):
    """Leaves out of a shared shelf the places outside this life's box that the life never uses, and cuts the roads there."""
    b = K.cfg["box"]; inside = lambda c: b[0] < c[0] < b[2] and b[1] < c[1] < b[3]; used = {s["place"] for s in K.vida + K.seal}; keep = []
    drop = {i for i, p in K.places.items() if not inside(p["c"]) and i not in used}
    for r in K.roads:
        run = []
        for t in r["towns"] + [None]:
            if t is not None and t not in drop and inside(K.town(t)): run.append(t); continue
            if len(run) > 1: keep.append({**r, "towns": run})
            run = []
    for i in drop: del K.places[i]
    K.roads = keep


def main():
    K = leitor.Life(sys.argv[1]); out = os.path.abspath(sys.argv[2]); bad = K.problems(); box = K.cfg["box"]
    if K.cfg.get("base"): within(K)
    bad += [f"place {p['id']} lies outside the box" for p in K.places.values() if not (box[0] < p["c"][0] < box[2] and box[1] < p["c"][1] < box[3])] + [f"road {r['name']}: unknown source {k}" for r in K.roads for k in r.get("src", []) if k not in K.sources]
    if bad: sys.exit("\n".join(["PROBLEMS, nothing written:"] + bad))
    W = World(K); T = W.build(); W.write(T, out); T = T[0]
    if out == os.path.abspath(f"{ROOT}/site/public"): register(ROOT, K.cfg["order"], id=K.id, person=K.cfg["person"], years=K.cfg["years"], file=f"trail-{K.id}.json")
    print(T["finding"]); print(T["travel"]["finding"]); print(T["days"]["error"]["text"]); used = {r for l in T["legs"] for r in l["routes"][0]["travel"]["roads"]}; idle = [r["name"] for r in W.roads if r["name"] not in used]
    if idle: print("  roads no way uses:", "; ".join(idle))
    for l in T["legs"]:
        tv = l["routes"][0]["travel"]
        if tv["fits"] is False: print("  does not fit:", l["a"], l["b"], tv["km"], "km", tv["days"], "days, room", l["most_days"])
        if tv["km"] > 2.2 * max(20, l["routes"][0]["km"]): print("  long way round:", l["a"], l["b"], tv["km"], "km against", l["routes"][0]["km"])


if __name__ == "__main__": main()
