"""Reads the hand files of a life (trail/<id>/) and checks them against the saved texts. Shared by the trails built with this kit.
A folder holds pessoa.py (CFG), vida.txt, places.txt, people.txt, sources.txt, roads.txt and seal.txt. CFG['base'] names a trail whose places,
sources and roads can be used too. The saved texts are data: they are only read and searched.
vida.txt is written as in trail/richard-iii, with one line more:  Q TRAIL:STOP [N,N]  takes the checked words of a stop of another trail."""
import bisect, glob, os, pathlib, re, sys
_TOOLS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "tools")
for _p in (_TOOLS, os.path.dirname(os.path.abspath(__file__))):
    if _p not in sys.path: sys.path.insert(0, _p)
import dias, tempo
from trilha import miles

ROOT = os.path.dirname(_TOOLS)
fold = lambda s: re.sub(r"[^a-z0-9à-ÿ\u3041-\u3096\u30a1-\u30fa\u3400-\u9fff\u0621-\u063a\u0641-\u064a\u066e-\u06d3]", "", s.lower())
_GAZ = {}


def span(a, b=None):
    """First and last day of a date as written by hand: 1470-04-03, 1470-05 (a month) or 1470 (a year), or from one to another."""
    def ends(x):
        p = [int(v) for v in x.split("-")]
        if len(p) != 2: return dias.span(x)
        y, m = p; return dias.day_no(y, m, 1), dias.day_no(y + m // 12, m % 12 + 1, 1) - 1
    return ends(a)[0], ends(b or a)[1]


def towns(folder):
    """The named towns of Britain: name -> [(people, [lon, lat])]."""
    if folder not in _GAZ:
        out = _GAZ[folder] = {}
        for l in open(os.path.join(folder, "GB-places.txt"), encoding="utf-8"):
            c = l.split("\t")
            if c[6] == "P": out.setdefault(c[1], []).append((int(c[14] or 0), [float(c[5]), float(c[4])]))
    return _GAZ[folder]


class Life:
    def __init__(self, id, root=ROOT, gazetteer=None):
        self.id, self.root, self.here = id, root, os.path.join(root, "trail", id); self.gazetteer = gazetteer or os.path.join(root, "gazetteer"); self._text = {}
        self.cfg = self._config(id); chain = []; at = id
        while at: chain.append(at); at = self._config(at).get("base")
        self.chain = chain
        rows = lambda who, name: [[x.strip() for x in l.split("|")] for l in self._lines(who, name)]
        self.places, self.sources, self.roads, home = {}, {}, [], {}
        for who in reversed(chain):
            self.places.update({r[0]: dict(id=r[0], label=r[1], at=r[2], c=[float(x) for x in r[3].split()], cc=r[4], site=r[5], note=r[6] if len(r) > 6 else "") for r in rows(who, "places.txt")})
            for r in rows(who, "sources.txt"): self.sources[r[0]] = dict(file=r[1], short=r[2], title=r[3], imprint=r[4], kind=r[5], home=who)
            self.roads += [dict(name=r[0], towns=[t.strip() for t in r[-1].split(";")], drawn_for=who, **(dict(sure=r[1], why=r[2], src=r[3].split()) if len(r) > 4 else {})) for r in rows(who, "roads.txt")]
        self.people = {r[0]: dict(id=r[0], name=r[1], also=[x.strip() for x in r[2].split(";") if x.strip()], role=r[3], kind=r[4]) for r in rows(id, "people.txt")}
        self.folders = list(dict.fromkeys(f for who in chain for f in self._config(who).get("texts", [])))
        self.time = self._time(id); self.vida, self.groups = self._vida(id); self.acts = {r[0]: r[1] for r in rows(id, "acts.txt")}
        self.seal = [dict(place=r[0], d=self.time.span(r[1])[0], date=r[1], src=r[2], words=r[3], where=r[4]) for r in rows(id, "seal.txt")]

    def _config(self, id):
        f = os.path.join(self.root, "trail", id, "pessoa.py")
        if not os.path.exists(f): return dict(texts=["richard_iii"]) if id == "richard-iii" else {}
        space = {}; exec(compile(pathlib.Path(f).read_text(encoding="utf-8"), f, "exec"), space); return space["CFG"]          # our own hand file, not a saved text

    def _time(self, who):
        """The calendar the days of a life are written in: the old one, unless its pessoa.py says otherwise."""
        c = self._config(who); return tempo.Tempo(c.get("shift", 0), c.get("calendar") == "gregorian")

    def _lines(self, who, name):
        f = os.path.join(self.root, "trail", who, name)
        return [l for l in pathlib.Path(f).read_text(encoding="utf-8").splitlines() if l.strip() and l[0] != "#"] if os.path.exists(f) else []

    def _vida(self, who, words_only=False):
        out, groups = [], []; span = self._time(who).span
        for l in self._lines(who, "vida.txt"):
            if l.startswith("group "):
                i, title = [x.strip() for x in l[6:].split("||")]; groups.append(dict(id=i, title=title)); continue
            if l[0] == "@":
                i, place, date, party, grade, *more = l[1:].split(); a, _, b = date.partition(".."); lo, hi = span(a, b or None)
                out.append(dict(id=i, place=place, lo=lo, hi=hi, party=party, grade=grade, battle=int(more[1]) if more[:1] == ["x"] else 0, title="", what="", limits="", q=[], people=[], group=groups[-1]["id"])); continue
            s, (mark, rest) = out[-1], l.split(" ", 1)
            if mark in ("T", "W", "L"): s[dict(T="title", W="what", L="limits")[mark]] = rest.strip()
            elif mark == "q":
                k, q, en, where = [x.strip() for x in (rest.split("||") if rest.count("||") == 3 else re.split(r"\s\|\|(?=\s|$)", rest))]; s["q"].append([q, k, where, en])          # a badly read page can have || inside its words
            elif mark == "Q":
                if words_only: continue
                name, *pick = rest.split(); trail, stop = name.split(":"); found = next((x["q"] for x in self._other(trail) if x["id"] == stop), None)
                if found is None: raise ValueError(f"{who}: no stop {name}")
                s["q"] += [found[int(n) - 1] for n in pick[0].split(",")] if pick else found
            elif mark == "P":
                i, what = rest.split(" ", 1); s["people"].append((i, what.strip()))
            elif mark == "V": s["came"] = rest.strip()          # the text brings the person here straight from the stop before (mundo.py)
            else: raise ValueError(f"{who}/vida.txt: {l[:70]}")
        return out, groups

    def _other(self, trail):
        if not hasattr(self, "_others"): self._others = {}
        if trail not in self._others: self._others[trail] = (Life(trail, self.root, self.gazetteer).vida if self._config(trail).get("base") else self._vida(trail, True)[0])
        return self._others[trail]

    def town(self, word):
        """The place of a town of roads.txt: the one nearest to the mark written after @, or else the one with most people."""
        if self.cfg.get("box"):          # a life outside Britain names a place of places.txt, or writes name@lon,lat
            if word in self.places: return self.places[word]["c"]
            if "@" not in word: raise ValueError(f"roads: no place {word!r} in places.txt")
            return [float(x) for x in word.partition("@")[2].split(",")]
        name, _, at = word.partition("@"); found = towns(self.gazetteer).get(name.strip(), [])
        if at:
            x, y = map(float, at.split(",")); near = sorted((abs(c[0] - x) + abs(c[1] - y), c) for _, c in found); return near[0][1] if near and near[0][0] < 0.08 else [x, y]
        if not found: raise ValueError(f"roads: no town {name!r} in the gazetteer")
        return max(found)[1]

    def path(self, k):
        s = self.sources[k]; f = s["file"]
        found = glob.glob(os.path.join(self.root, "trail", s["home"], "work", "text", f[5:] + "*")) if f.startswith("work:") else [g for d in self.folders for g in sorted(glob.glob(os.path.join(self.root, "documents", d, "texts", f + "*")) + glob.glob(os.path.join(self.root, "documents", d, f + "*.txt")))]
        if not found: raise ValueError(f"no saved text for the source {k}: {f}")
        return found[0]

    def text(self, k):
        if k not in self._text and "/china/texts/KR" in self.path(k).replace("\\", "/"): import china; self._text[k] = fold(china.whole(self.path(k)))          # without the page marks and the small print of the commentators
        if k not in self._text: self._text[k] = fold(re.sub(r"[-¬]\s*\n\s*|（[中舌勒古惕]）", "", pathlib.Path(self.path(k)).read_text(encoding="utf-8", errors="replace")))          # （中）, （舌） and the like tell how a Mongol name is spoken
        return self._text[k]

    def stands(self, q, k): return len(fold(q)) >= (3 if k in self.cfg.get("tables", ()) else 4 if "一" <= q[:1] <= "鿿" else 6) and fold(q) in self.text(k)

    def runs(self, told, gap=14, seat=(), seat_gap=None):
        """The dated letters joined into stays: letters at one place that follow each other within `gap` days, with nothing on record elsewhere in between.
        `seat`: places where the office of the seal had its own house. A letter given there says less about him, so it gives way to a letter or a story
        that puts him elsewhere on the same days, or too far off to have come, and such letters are joined over a longer time (`seat_gap`)."""
        out, spent = [], set(); away = sorted((x["d"], x["place"]) for x in self.seal if x["place"] not in seat)
        D = [a for a, _ in away]
        def held(d):          # two letters at one place elsewhere within a week, on both sides of the day, or a story of that very day
            i, j = bisect.bisect_left(D, d), bisect.bisect_right(D, d); near = away[max(0, i - 1):j + 1]
            return j > i or any(a <= d <= b and b - a <= 7 and p == q for (a, p), (b, q) in zip(near, near[1:])) or any(s["place"] not in seat and s["hi"] - s["lo"] <= 5 and s["lo"] <= d <= s["hi"] and s.get("grade", "A") == "A" for s in told)
        sure = sorted(away + [(s["lo"], s["place"]) for s in told if s["lo"] == s["hi"] and s["place"] not in seat]); U = [a for a, _ in sure]
        def too_far(x):          # a record elsewhere, days away, that no rider could have reached from the seat: more than 45 miles a day
            return any(abs(x["d"] - a) < 9 and miles([self.places[x["place"]]["c"], self.places[p]["c"]]) > 45 * max(0.5, abs(x["d"] - a)) for a, p in sure[bisect.bisect_left(U, x["d"] - 9):bisect.bisect_right(U, x["d"] + 9)])
        self.gave_way = [x for x in self.seal if x["place"] in seat and (held(x["d"]) or too_far(x))] if seat else []; skip = {id(x) for x in self.gave_way}
        for x in sorted((x for x in self.seal if id(x) not in skip), key=lambda x: (x["d"], x["place"])):
            last = out[-1] if out else None
            cut = {n for n, s in enumerate(told) if n not in spent and s["place"] != x["place"] and s["hi"] - s["lo"] < 40 and last["hi"] < s["hi"] and s["lo"] < x["d"]} if last and last["hi"] < x["d"] else set()
            broken = bool(cut); spent |= cut          # a story known only to the month breaks the letters of that month once, not between every two of them
            if last and last["place"] == x["place"] and x["d"] - last["hi"] <= (seat_gap if seat_gap and x["place"] in seat else gap) and not broken: last["hi"] = x["d"]; last["days"].add(x["d"]); last["quotes"].append([x["words"], x["src"], x["where"], ""])
            else: out.append(dict(place=x["place"], lo=x["d"], hi=x["d"], date=x["date"], days={x["d"]}, quotes=[[x["words"], x["src"], x["where"], ""]]))
        return out

    def problems(self):
        bad = [f"{s['id']}: {k}: {q}" for s in self.vida for q, k, *_ in s["q"] if k not in self.sources or not self.stands(q, k)]
        bad += [f"seal {x['date']} {x['place']}: {x['src']}: {x['words'][:90]}" for x in self.seal if not self.stands(x["words"], x["src"]) or x["place"] not in self.places]
        bad += [f"{s['id']}: unknown place {s['place']}" for s in self.vida if s["place"] not in self.places] + [f"{s['id']}: unknown person {p}" for s in self.vida for p, _ in s["people"] if p not in self.people]
        bad += [f"{s['id']}: no words" for s in self.vida if not s["q"]] + [f"the name {i} is used twice" for i in {s["id"] for s in self.vida} if sum(s["id"] == i for s in self.vida) > 1]
        bad += [f"{s['id']}: does not tell what happened" for s in self.vida if not s["what"]] + [f"{s['id']}: a quotation without the place in its book" for s in self.vida if any(not q[2] for q in s["q"])]
        bad += [f"nobody meets {p}" for p in self.people if not any(p == i for s in self.vida for i, _ in s["people"])]
        for r in self.roads:
            if r.get("sure") in ("known", "likely") and not r["src"]: bad.append(f"road {r['name']}: called {r['sure']}, but no source")
            for t in r["towns"]:
                try: self.town(t)
                except ValueError as e: bad.append(str(e))
        return bad


if __name__ == "__main__":
    k = Life(sys.argv[1]); bad = k.problems(); print(len(k.vida), "told,", len(k.seal), "dated;", len(bad), "problems"); print("\n".join(b[:230] for b in bad))
