"""Ways along drawn lines, railways and roads: the way through a network, distances along it, the day a stretch opened,
and hours along a way, with the hidden-hour test. Kilometres and minutes. Pure functions; no file is read here.
Tests: tests/test_linhas.py
"""
import heapq, math

R = 6371.0


def _km(a, b):
    p = math.radians
    h = math.sin(p(b[1] - a[1]) / 2) ** 2 + math.cos(p(a[1])) * math.cos(p(b[1])) * math.sin(p(b[0] - a[0]) / 2) ** 2
    return 2 * R * math.asin(min(1, math.sqrt(h)))


def km(coords):
    return sum(_km(a, b) for a, b in zip(coords, coords[1:]))


class Line:
    """A line of [lon, lat] points measured along itself."""

    def __init__(self, coords):
        self.coords = [list(c) for c in coords]
        self.cum = [0.0]
        for a, b in zip(self.coords, self.coords[1:]):
            self.cum.append(self.cum[-1] + _km(a, b))
        self.length = self.cum[-1]

    def at(self, k):
        """The point so many kilometres along."""
        if k <= 0:
            return list(self.coords[0])
        if k >= self.length:
            return list(self.coords[-1])
        i = next(j for j in range(1, len(self.cum)) if self.cum[j] >= k)
        a, b, d = self.coords[i - 1], self.coords[i], self.cum[i] - self.cum[i - 1]
        f = (k - self.cum[i - 1]) / d if d else 0
        return [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f]

    def locate(self, p, after=0.0, before=None):
        """(kilometres along, kilometres off) of the nearest point of the line to p, looking only between the two distances."""
        kx = math.cos(math.radians(p[1])); best = (float("inf"), 0.0)
        before = self.length if before is None else before
        for i in range(1, len(self.coords)):
            if self.cum[i] < after or self.cum[i - 1] > before:
                continue
            (x1, y1), (x2, y2) = [((c[0] - p[0]) * kx, c[1] - p[1]) for c in (self.coords[i - 1], self.coords[i])]
            dx, dy = x2 - x1, y2 - y1; q = dx * dx + dy * dy
            f = max(0.0, min(1.0, -(x1 * dx + y1 * dy) / q)) if q else 0.0
            k = self.cum[i - 1] + f * (self.cum[i] - self.cum[i - 1])
            k = max(after, min(before, k)); off = _km(p, self.at(k)) if k in (after, before) else math.radians(math.hypot(x1 + f * dx, y1 + f * dy)) * R
            if off < best[0]:
                best = (off, k)
        return best[1], best[0]

    def part(self, a, b):
        """The coordinates between two distances, with every bend in between."""
        mid = [c for c, k in zip(self.coords, self.cum) if a < k < b]
        return [self.at(a)] + mid + [self.at(b)]


class Net:
    """A network of ways that share points. cost: what a kilometre of a way counts for in the search (1 when not given).
    join_km: ends of ways that lie this near each other, and share no point, are joined by a straight link."""

    def __init__(self, ways, join_km=0.0):
        self.edges, self.pts = {}, {}
        ends = []
        for w in ways:
            c = [tuple(p) for p in w["coords"]]; cost = w.get("cost", 1.0)
            for a, b in zip(c, c[1:]):
                self._add(a, b, cost)
            ends += [c[0], c[-1]]
        if join_km:
            ends = sorted(set(ends), key=lambda p: p[1])
            for i, a in enumerate(ends):
                for b in ends[i + 1:]:
                    if (b[1] - a[1]) * 111.2 > join_km:
                        break
                    if a != b and b not in self.edges[a] and _km(a, b) <= join_km:
                        self._add(a, b, 1.5)

    def _add(self, a, b, cost):
        d = _km(a, b) * cost
        for u, v in ((a, b), (b, a)):
            e = self.edges.setdefault(u, {})
            e[v] = min(d, e.get(v, float("inf")))

    def nearest(self, p):
        """(the point of the network nearest to p, kilometres off)."""
        kx = math.cos(math.radians(p[1]))
        q = min(self.edges, key=lambda c: ((c[0] - p[0]) * kx) ** 2 + (c[1] - p[1]) ** 2)
        return q, _km(p, q)

    def path(self, a, b):
        """The cheapest way between the points of the network nearest to a and b, or None."""
        s, t = self.nearest(a)[0], self.nearest(b)[0]
        dist, prev, heap = {s: 0.0}, {}, [(0.0, s)]
        while heap:
            d, u = heapq.heappop(heap)
            if u == t:
                out = [u]
                while u in prev:
                    u = prev[u]; out.append(u)
                return [list(c) for c in reversed(out)]
            if d > dist[u]:
                continue
            for v, w in self.edges[u].items():
                if d + w < dist.get(v, float("inf")):
                    dist[v] = d + w; prev[v] = u; heapq.heappush(heap, (d + w, v))
        return None

    def through(self, points):
        """One way through the places in their order. A stretch with no way is an error."""
        out = []
        for a, b in zip(points, points[1:]):
            p = self.path(a, b)
            if p is None:
                raise ValueError(f"no way from {a} to {b}")
            out += p[1:] if out and out[-1] == p[0] else p
        return out


# ---- the day a line opened ----

def opened(stations, k):
    """(date, station) by which the line was open so many kilometres out: the earliest opening of any station at that
    distance or beyond it, for trains could reach that station only over this stretch. None beyond the last station."""
    beyond = [(d, name) for name, at, d in stations if at >= k - 1e-9 and d]
    return min(beyond) if beyond else None


def must_be_open(stations, a, b, day):
    """Stops with an error when any stretch between two distances was opened after the day of the journey."""
    a, b = min(a, b), max(a, b)
    for k in sorted({b, *(at for _, at, _ in stations if a < at < b)}):
        o = opened(stations, k)
        if o is None:
            raise ValueError(f"no opening is known for the line {k} km out")
        if o[0] > day:
            raise ValueError(f"the line to {o[1]} opened on {o[0]}, after the journey of {day}")


# ---- hours along a way: a mark is {id, km, t, leave}, t and leave in minutes of the day ----

def minutes(hhmm):
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def clock(t):
    t = int(round(t)) % 1440
    return f"{t // 60:02d}:{t % 60:02d}"


def _leave(m):
    return m.get("leave", m["t"])


def check_order(marks):
    for a, b in zip(marks, marks[1:]):
        if b["km"] < a["km"] or b["t"] < _leave(a) or _leave(a) < a["t"]:
            raise ValueError(f"{a['id']} and {b['id']} do not follow each other: {a['km']} km at {clock(a['t'])}, {b['km']} km at {clock(b['t'])}")
    return marks


def _between(a, b, k):
    return _leave(a) + (b["t"] - _leave(a)) * (k - a["km"]) / (b["km"] - a["km"]) if b["km"] > a["km"] else _leave(a)


def hide_each(marks):
    """Each hour between the ends hidden in turn, with its leaving, and worked out again from the marks on each side."""
    return [dict(id=m["id"], told=m["t"], guess=g, off=g - m["t"])
            for a, m, b in zip(marks, marks[1:], marks[2:]) for g in [_between(a, b, m["km"])]]


def hide_all(marks):
    """All the hours between the ends hidden at once: only the setting out and the arrival are left to reckon from."""
    a, b = marks[0], marks[-1]
    return [dict(id=m["id"], told=m["t"], guess=g, off=g - m["t"]) for m in marks[1:-1] for g in [_between(a, b, m["km"])]]


def km_at(marks, t):
    """How far along he is at a minute of the day, at an even pace between two marks and standing still during a stop."""
    if t <= marks[0]["t"]:
        return marks[0]["km"]
    for a, b in zip(marks, marks[1:]):
        if t <= _leave(a):
            return a["km"]
        if t <= b["t"]:
            return a["km"] + (b["km"] - a["km"]) * (t - _leave(a)) / (b["t"] - _leave(a))
    return marks[-1]["km"]


def spread(offs):
    """n, median and worst of a list of errors, whichever way each one falls."""
    x = sorted(abs(o) for o in offs); n = len(x)
    return dict(n=n, median=(x[(n - 1) // 2] + x[n // 2]) / 2, worst=x[-1])
