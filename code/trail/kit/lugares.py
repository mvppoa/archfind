"""Puts the place names of a printed itinerary on the map, all at once: of the many towns that bear a name it takes those that make the shortest road that a rider could keep.
Names come from a hand list first (id, label, lon, lat, country), then from the saved gazetteers. A slip of the reading machine is mended only towards a name of the hand list, or one that the same itinerary spells out at least three times.
A record that no choice of towns can reach in time is left out (None), and so is a word that is no known place."""
import collections, datetime, math, os, re, unicodedata
from rapidfuzz import fuzz, process

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SKIP, SPEED, FREE = 3.0, 32.0, 12.0          # the cost of leaving a record out; miles a day; miles that are never held against a name


def plain(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower().replace("saint", "st"); return re.sub(r"[^a-z]", "", s)


def miles(a, b):
    k = math.cos(math.radians((a[1] + b[1]) / 2)); return 69.1 * math.hypot(a[1] - b[1], (a[0] - b[0]) * k)


def day(d): y, m, n = map(int, d.split("-")); a = (14 - m) // 12; y2 = y + 4800 - a; k = m + 12 * a - 3; return n + (153 * k + 2) // 5 + 365 * y2 + y2 // 4 - 32083


def isle(x, y, cc):
    """The gazetteer files Ulster under GB; for ways over the water it belongs to Ireland."""
    return "IE" if cc == "GB" and x < -5.42 and 53.9 < y < 55.3 else cc


class Atlas:
    def __init__(self, hand, countries=("GB", "FR", "BE", "IE"), folder=None):  # hand: rows of hand_list
        self.hand = collections.defaultdict(list); self.gaz = collections.defaultdict(list)
        for i, label, x, y, cc, *names in hand:
            c = dict(key=i, name=label, c=(x, y), cc=cc, cost=0.0)
            for n in {label, *names}: self.hand[plain(n)].append(c)
        for cc in countries:
            with open(os.path.join(folder or os.path.join(ROOT, "gazetteer"), f"{cc}-places.txt"), encoding="utf-8") as f: lines = f.readlines()
            for l in lines:
                f = l.split("\t")
                if f[6] != "P" and f[7] not in ("CSTL", "PRK", "ABBY", "MSTY", "RUIN", "ADM4", "EST"): continue
                if f[7] in ("PPLX", "PPLQ") and cc != "GB": continue
                pop = int(f[14] or 0); c = dict(key=None, name=f[1], c=(float(f[5]), float(f[4])), cc=isle(float(f[5]), float(f[4]), cc), cost=(0.0 if pop > 3000 else 0.15 if pop or f[6] == "P" else 0.5) + (0 if cc == "GB" else 0.1))
                self.gaz[plain(f[1])].append(c)
                words = re.split(r"[\s-]+", f[1])          # Kingston upon Thames is also written Kingston
                if len(words) > 1:
                    if len(plain(words[0])) > 4 and pop > 500: self.gaz[plain(words[0])].append(dict(c, cost=c["cost"] + 0.6))
                    if words[0] in ("Great", "Little", "Kings", "King's", "Bishops", "North", "South", "East", "West", "Upper", "Lower", "Old", "La", "Le", "Les") and len(plain("".join(words[1:]))) > 3: self.gaz[plain("".join(words[1:]))].append(dict(c, cost=c["cost"] + 0.6))

    def candidates(self, raw, often):
        k = plain(re.sub(r"\(.*?\)|\bnear\b.*|\d", "", raw))
        if len(k) < 3: return []
        got = [dict(c) for c in self.hand.get(k, [])]
        if got: return got
        got = [dict(c, cost=c["cost"] + 0.3) for c in self.gaz.get(k, [])]
        if len(k) >= 6 and not any(c["cost"] < 0.5 for c in got):
            for name, score, _ in process.extract(k, often, scorer=fuzz.ratio, score_cutoff=80, limit=3):
                got += [dict(c, cost=c["cost"] + 0.4 + (100 - score) / 20) for c in (self.hand.get(name) or self.gaz.get(name, []))]
        return got

    def follow(self, rows):
        """rows: (day as 1300-05-01, name as printed), in time order. One place, or None, for each."""
        seen = collections.Counter(plain(n) for _, n in rows); often = [k for k in self.hand if len(k) > 4] + [k for k, n in seen.items() if n >= 3 and k in self.gaz and len(k) > 4]
        memo = {}; states = {None: (0.0, None, None)}          # place -> (cost, day, trail of choices)
        for d, raw in rows:
            t = day(d); key = plain(raw)
            if key not in memo: memo[key] = self.candidates(raw, often)
            new = {p: (cost + (SKIP if memo[key] else 0.0), at, (None, tr)) for p, (cost, at, tr) in states.items()}
            for c in memo[key]:
                best = None
                for p, (cost, at, tr) in states.items():
                    x = cost + c["cost"]
                    if p is not None:
                        gone = miles(p, c["c"]); room = FREE + SPEED * max(0.8, t - at); x += min(gone, 600) / 300 + max(0.0, gone - room) / 12
                    if best is None or x < best[0]: best = (x, t, (c, tr))
                if c["c"] not in new or best[0] < new[c["c"]][0]: new[c["c"]] = best
            low = min(v[0] for v in new.values()); states = dict(sorted(((p, v) for p, v in new.items() if v[0] < low + 14), key=lambda kv: kv[1][0])[:70])
        out, tr = [], min(states.values(), key=lambda v: v[0])[2]
        while tr: out.append(tr[0]); tr = tr[1]
        return out[::-1]


def hand_list(path, folder=None):
    """nomes.txt: id | label | lon lat, or = a name of the gazetteer (@lon,lat where several towns bear it) | cc | other spellings; ..."""
    out, want = [], []
    with open(path, encoding="utf-8") as f: rows = [[x.strip() for x in l.split("|")] for l in f if l.strip() and l[0] != "#"]
    gaz = {}
    for cc in {r[3] for r in rows if r[2].startswith("=")}:
        with open(os.path.join(folder or os.path.join(ROOT, "gazetteer"), f"{cc}-places.txt"), encoding="utf-8") as f:
            for l in f:
                c = l.split("\t")
                if c[6] == "P": gaz.setdefault((cc, plain(c[1])), []).append((int(c[14] or 0), float(c[5]), float(c[4])))
    for i, label, at, cc, names in rows:
        if at.startswith("="):
            name, _, near = at[1:].strip().partition("@"); got = gaz.get((cc, plain(name)))
            if not got: raise ValueError(f"{path}: {name} is not in the gazetteer of {cc}")
            x, y = min(got, key=lambda g: miles(g[1:], [float(v) for v in near.split(",")]))[1:] if near else max(got)[1:]
        else: x, y = map(float, at.split())
        out.append((i, label, x, y, cc, *[n.strip() for n in names.split(";") if n.strip()]))
    return out
