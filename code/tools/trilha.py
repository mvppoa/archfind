"""Trail logic: dates as printed, road lengths, and routes on a network of old roads.
Pure functions and one small class; no files are read here. Tests: tests/test_trilha.py
"""
import heapq, math, re

MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
# spellings met in the 1640s pamphlets: Aprill, Iune, Iuly, Ianuary, Novemb., Decemb.
_M = r"(Ian\w*|Jan\w*|Feb\w*|Mar\w*|Apr\w*|May|Iun\w*|Jun\w*|Iul\w*|Jul\w*|Aug\w*|Sep\w*|Oct\w*|Nov\w*|Dec\w*)"
_DAY_FIRST = re.compile(r"(\d{1,2})\s*(?:st|nd|rd|th)?\.?\s*(?:day\s+)?of\s+" + _M + r"[.,]?\s*(?:An\.\s*Dom\.\s*)?(\d{4})")
_MONTH_FIRST = re.compile(r"\b" + _M + r"[.,]?\s+(\d{1,2})\.?,?\s*(\d{4})")
KM_PER_MILE = 1.609344
# how much slower a mile counts on each kind of road when routes are compared.
# "computed" is a straight link where no surveyed road is known: real tracks wind, so it is weighted up.
SLOW = {"surveyed": 1.0, "later": 1.15, "computed": 1.5}


def _month(word):
    w = word.lower().replace("i", "j", 1) if word[:1] in "Ii" and word[1:2] in "au" else word.lower()
    return next(i + 1 for i, m in enumerate(MONTHS) if m.lower().startswith(w[:3]))


def printed_date(text):
    """(year, month, day) of the first date in a printed heading, as printed. None if there is none."""
    a, b = _DAY_FIRST.search(text), _MONTH_FIRST.search(text)
    if a and (not b or a.start() <= b.start()):
        return int(a[3]), _month(a[2]), int(a[1])
    if b:
        return int(b[3]), _month(b[1]), int(b[2])
    return None


def show_date(y, m, d):
    """The English year began on 25 March until 1752: dates before it are shown with both years."""
    if (m, d) < (3, 25):
        return f"{d} {MONTHS[m - 1]} {y - 1}/{str(y)[-1] if y % 10 else str(y)[-2:]}"
    return f"{d} {MONTHS[m - 1]} {y}"


def iso(y, m, d):
    return f"{y:04d}-{m:02d}-{d:02d}"


def slip_of_the_press(year, years_of_the_book):
    """The year a misprinted year stands for: a year of the book with its figures in another order (1465 for 1645),
    when only one such year fits. None when the year is right, or wrong in some other way."""
    if year in years_of_the_book:
        return None
    fits = [y for y in years_of_the_book if sorted(str(y)) == sorted(str(year))]
    return fits[0] if len(fits) == 1 else None


def printed_miles(text):
    """A distance as printed in a strip's table, e.g. "28 1/4" -> 28.25."""
    whole, _, frac = text.strip().partition(" ")
    n, _, d = frac.partition("/")
    return int(whole) + (int(n) / int(d) if frac else 0)


_NAME = r"(?:St\.? )?[A-Z〈][\w〈…〉'-]*(?: [A-Z][\w'-]+)?"
_AT = re.compile(r"\bat (" + _NAME + r")")
_OF = re.compile(r"(?<!wife)(?<!daughter)(?<!son) of (" + _NAME + r")")
_TRADE = re.compile(r" (?:Carpenter|Gent|Clerke|Widow|Yeoman|Minister|Labourer)$")


def heading_place(heading):
    """The place a statement's printed heading names: where it was taken if printed, else where the person lived.
    The spelling is kept as printed. None if the heading names no place."""
    h = re.sub(r"\[Note:[^\]]*\]", "", heading)
    who, _, rest = h.partition(" taken ")
    at = _AT.search(rest)
    if at:
        return at[1].rstrip(".,")
    who = re.split(r",? in the (?:said )?County", who)[0]
    found = _OF.findall(who.split(" of ", 1)[1] if " of " in who else "")  # skip "The Information of <person>"
    return _TRADE.sub("", found[-1].rstrip(".,")) if found else None


def miles(coords):
    """Length in statute miles of a line of (lon, lat) points."""
    km = 0.0
    for (x1, y1), (x2, y2) in zip(coords, coords[1:]):
        p1, p2, dl = math.radians(y1), math.radians(y2), math.radians(x2 - x1)
        h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
        km += 2 * 6371.0088 * math.asin(math.sqrt(h))
    return km / KM_PER_MILE


def corridor(a, b, road_miles, n=48):
    """Where a road of road_miles between a and b (lon, lat) could have run: every point it can touch lies
    inside the ellipse with a and b as foci. Returns the ellipse as a closed ring, or None when the road
    is given as shorter than the straight line (then one of the two figures is wrong)."""
    s = miles([a, b])
    if road_miles <= s:
        return None
    lat0 = math.radians((a[1] + b[1]) / 2)
    my = math.radians(1) * 6371.0088 / KM_PER_MILE          # miles in a degree of latitude
    mx = my * math.cos(lat0)
    ux, uy = (b[0] - a[0]) * mx / s, (b[1] - a[1]) * my / s  # unit vector from a to b, in miles
    cx, cy = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    big, small = road_miles / 2, math.sqrt((road_miles / 2) ** 2 - (s / 2) ** 2)
    ring = []
    for i in range(n):
        t = 2 * math.pi * i / n
        p, q = big * math.cos(t), small * math.sin(t)
        ring.append((round(cx + (p * ux - q * uy) / mx, 6), round(cy + (p * uy + q * ux) / my, 6)))
    return ring + ring[:1]


def days(mi, per_day):
    return mi / per_day


# ---- a life before road surveys: dates by Easter, quotations checked against the text, places whose site is disputed ----

def easter_julian(year):
    """(month, day) of Easter Sunday in the old (Julian) calendar, the one in use in the ninth century."""
    d = (19 * (year % 19) + 15) % 30
    e = (2 * (year % 4) + 4 * (year % 7) - d + 34) % 7
    return (d + e + 114) // 31, (d + e + 114) % 31 + 1


_MONTH_DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]


def _add_days(y, m, d, n):
    d += n
    while d > _MONTH_DAYS[m - 1] + (m == 2 and y % 4 == 0):  # every fourth year is a leap year in the old calendar
        d -= _MONTH_DAYS[m - 1] + (m == 2 and y % 4 == 0)
        m += 1
    return y, m, d


def add_days(date, n):
    """(year, month, day) n days later, in the old calendar."""
    return _add_days(*date, n)


def week_after_easter(year, n):
    """First and last day of the n-th week after Easter, counting the week that begins on Easter Day as the first."""
    m, d = easter_julian(year)
    return _add_days(year, m, d, 7 * (n - 1)), _add_days(year, m, d, 7 * n - 1)


def day_span(a, b):
    """Two (year, month, day) as words: "4 to 10 May 878"."""
    first = str(a[2]) if a[1] == b[1] else f"{a[2]} {MONTHS[a[1] - 1]}"
    return f"{first} to {b[2]} {MONTHS[b[1] - 1]} {b[0]}"


def _plain(text):
    return re.sub(r"\s+", " ", re.sub(r"\[\d+\]", "", text)).strip()


def whole(t):
    """The text of an old print as read by a machine: a word broken at the end of a line is made whole, and the blank set before a comma or a full stop is taken out."""
    return re.sub(r"(?<=\w) (?=[,.;:](\s|$))", "", re.sub(r"(?<=[^\W\d_])-[ \n](?=[^\W\dA-Z_])", "", t))


def quote_in(quote, text):
    """True when the quotation stands in the text word for word. Line breaks and the editor's note numbers ([124]) are ignored.
    The words must stand whole: a quotation that begins or ends inside a word of the text is not found."""
    q, t = _plain(quote), _plain(text)
    i = t.find(q) if q else -1
    while i >= 0:
        j = i + len(q)
        if not (i and t[i - 1].isalnum() and q[0].isalnum()) and not (j < len(t) and t[j].isalnum() and q[-1].isalnum()):
            return True
        i = t.find(q, i + 1)
    return False


def body(text, start, end=None, drop=(), skip=()):
    """The text of a held file without the words of whoever copied it: what stands from the one line that begins with `start`
    to the one line that begins with `end` (to the foot of the file when no end is given). A paragraph whose first line
    begins with one of `drop`, such as a summary, is left out whole. A line that begins with one of `skip`, such as a heading
    with its text straight under it, is left out alone."""
    lines = text.replace("\r\n", "\n").split("\n")

    def line_of(mark):
        hits = [i for i, l in enumerate(lines) if l.startswith(mark)]
        if len(hits) != 1:
            raise ValueError(f"{mark!r} begins {len(hits)} lines of the file, and must begin one")
        return hits[0]

    a, b = line_of(start), line_of(end) if end else len(lines)
    if b <= a:
        raise ValueError(f"{end!r} stands above {start!r}")
    kept = [l for l in lines[a:b] if not (skip and l.startswith(tuple(skip)))]
    paragraphs = [p for p in "\n".join(kept).split("\n\n") if p.strip()]
    return "\n\n".join(p for p in paragraphs if not p.lstrip("\n").startswith(tuple(drop)))


def middle(points):
    """The mean of some (lon, lat) points: where a marker goes when the site is only known to lie among them."""
    return [round(sum(p[i] for p in points) / len(points), 5) for i in (0, 1)]


def placings(stop):
    """Every spot a stop could be drawn at: its own marker first, when the marker stands for one place,
    then each candidate. A marker put in the middle of the candidates is not a placing."""
    out = []
    if stop.get("c") and stop.get("c_is") != "middle":
        out.append(dict(at=stop["place"], c=stop["c"], usual=True))
    return out + [dict(at=k["name"], c=k["c"], usual=False) for k in stop.get("candidates", [])]


def variants(a, b):
    """The lines a journey from stop a to stop b could follow, one for each placing of a disputed end.
    Each has a label that states the condition ("If Egbert's Stone was at ..."), empty when nothing is disputed."""
    pa, pb = placings(a), placings(b)
    out = []
    for x in pa:
        for y in pb:
            said = [f"{s['name']} at {p['at']}, the usual placing" if p["usual"] else f"If {s['name']} was at {p['at']}"
                    for s, p, n in ((a, x, len(pa)), (b, y, len(pb))) if n > 1]
            out.append(dict(label="; ".join(said), a=x["at"], b=y["at"], coords=[x["c"], y["c"]]))
    return out


def _seg(a, b):
    return tuple(sorted((a, b)))


def shared_segments(routes):
    """Segments that every one of the routes uses: the part of a journey that does not depend on the choice."""
    sets = [{_seg(a, b) for a, b, *_ in r["segs"]} for r in routes]
    return set.intersection(*sets) if sets else set()


class Network:
    """Places joined by stretches of road. Each stretch has a length in miles and a kind (see SLOW)."""

    def __init__(self):
        self.adj = {}

    def add(self, a, b, mi, kind, road=None):
        for u, v in ((a, b), (b, a)):
            old = self.adj.setdefault(u, {}).get(v)
            # two sources for the same stretch: keep the better-attested one
            if old is None or SLOW[kind] * mi < SLOW[old[1]] * old[0]:
                self.adj[u][v] = (mi, kind, road)

    def _path(self, a, b, penalty=None):
        if a not in self.adj or b not in self.adj:
            return None
        best, prev, heap = {a: 0.0}, {}, [(0.0, a)]
        while heap:
            c, u = heapq.heappop(heap)
            if u == b:
                break
            if c > best[u]:
                continue
            for v, (mi, kind, _) in self.adj[u].items():
                w = c + mi * SLOW[kind] * (penalty.get(_seg(u, v), 1) if penalty else 1)
                if w < best.get(v, math.inf):
                    best[v], prev[v] = w, u
                    heapq.heappush(heap, (w, v))
        if b not in best:
            return None
        p = [b]
        while p[-1] != a:
            p.append(prev[p[-1]])
        return p[::-1]

    def _route(self, places):
        segs = [(u, v, self.adj[u][v][1], self.adj[u][v][2], self.adj[u][v][0]) for u, v in zip(places, places[1:])]
        by = {}
        for _, _, kind, _, mi in segs:
            by[kind] = by.get(kind, 0) + mi
        return dict(places=places, miles=sum(s[4] for s in segs), cost=sum(s[4] * SLOW[s[2]] for s in segs), by_kind=by, segs=segs)

    def quickest(self, a, b, via=(), penalty=None):
        """The route that takes least time. via: places the route must pass, in order."""
        stops, places = [a, *via, b], [a]
        for u, v in zip(stops, stops[1:]):
            p = self._path(u, v, penalty)
            if p is None:
                return None
            places += p[1:]
        return self._route(places)

    def alternatives(self, a, b, via=(), k=3, max_share=2 / 3, max_ratio=1.5):
        """Up to k routes, best first. A further route counts only if it shares less than max_share of its
        length with each route already kept, and costs no more than max_ratio times the best."""
        first = self.quickest(a, b, via)
        if first is None:
            return []
        kept, seen, penalty = [first], {tuple(first["places"])}, {}
        for _ in range(4 * k):
            if len(kept) >= k:
                break
            for r in kept:
                for u, v, *_ in r["segs"]:
                    penalty[_seg(u, v)] = penalty.get(_seg(u, v), 1) * 2
            r = self.quickest(a, b, via, penalty)
            if r is None or tuple(r["places"]) in seen:
                break
            seen.add(tuple(r["places"]))
            mine = {_seg(u, v): mi for u, v, _, _, mi in r["segs"]}
            share = max(sum(mi for s, mi in mine.items() if s in {_seg(u, v) for u, v, *_ in o["segs"]}) / r["miles"] for o in kept)
            if share < max_share and r["cost"] <= max_ratio * first["cost"]:
                kept.append(r)
            else:
                for s in mine:
                    penalty[s] = penalty.get(s, 1) * 2
        return kept
