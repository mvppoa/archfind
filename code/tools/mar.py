"""The sea: the way over the water between two havens, its nautical miles, the hours a ship of a given speed takes,
and how much of the day is light. Nothing here knows about a person, an era or a ship. A caller may give the knots of a
ship under sail and under oars, and rings of ground that was water or land then; no hand file gives either yet, and the
pages built so far use the coast of today and take their pace from the texts. Wind and tide are not in the model.
Tests: tests/test_mar.py
"""
import heapq, math
from dias import date_of, day_no
from trilha import miles
from viagem import MOVES, inside

NM_PER_MILE = 1.609344 / 1.852
POINTS = ["north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west"]


def nm(coords):
    """Length in nautical miles of a line of (lon, lat) points."""
    return miles(coords) * NM_PER_MILE


def bearing(a, b):
    """The course to steer from a to b at the start, in degrees from north."""
    p1, p2, dl = math.radians(a[1]), math.radians(b[1]), math.radians(b[0] - a[0])
    return math.degrees(math.atan2(math.sin(dl) * math.cos(p2), math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl))) % 360


def compass(degrees):
    """One of the eight points of the compass for a course in degrees."""
    return POINTS[int((degrees % 360 + 22.5) // 45) % 8]


def _between(di, dj):
    """The grid points a step passes between, which must be water too, so that a way cannot slip through a neck of land."""
    if abs(di) == 2:
        return [(di // 2, 0), (di // 2, dj)]
    if abs(dj) == 2:
        return [(0, dj // 2), (di, dj // 2)]
    return [(di, 0), (0, dj)] if di and dj else []


class Water:
    """The sea as a ship meets it: a grid of points `cell` nautical miles apart. land(point) says where the land is today.
    water_then are rings that were water at the time, such as a haven since silted up; land_then are rings that were land."""

    def __init__(self, land, cell=2.0, lat=50.5, water_then=(), land_then=()):
        self.land, self.cell = land, cell
        self.dy = cell / 60.0; self.dx = self.dy / math.cos(math.radians(lat))
        self.water_then, self.land_then = list(water_then), list(land_then)
        self._wet, self._sight = {}, {}

    def cell_of(self, p):
        return (round(p[0] / self.dx), round(p[1] / self.dy))

    def at(self, ij):
        return (ij[0] * self.dx, ij[1] * self.dy)

    def wet_at(self, p):
        """Whether a point was water at the time."""
        if any(inside(p, r) for r in self.land_then):
            return False
        return any(inside(p, r) for r in self.water_then) or not self.land(p)

    def wet(self, ij):
        w = self._wet.get(ij)
        if w is None:
            w = self._wet[ij] = self.wet_at(self.at(ij))
        return w

    def _ring(self, c, r):
        if r == 0:
            return [c]
        return [(c[0] + i, c[1] + j) for i in range(-r, r + 1) for j in range(-r, r + 1) if max(abs(i), abs(j)) == r]

    def off(self, p, limit=60):
        """Nautical miles from a point to the nearest land, to the nearest grid step; `limit` when none lies that near."""
        if not self.wet_at(p):
            return 0.0
        c, best = self.cell_of(p), limit
        for r in range(int(limit / self.cell) + 2):
            if (r - 1) * self.cell > best:
                break
            for ij in self._ring(c, r):
                if not self.wet(ij):
                    best = min(best, nm([p, self.at(ij)]))
        return best

    def _rings(self, p, limit):
        """How many rings of grid points round a point must be looked at to see everything within `limit` nautical miles."""
        return int(limit / min(self.cell, nm([p, (p[0] + self.dx, p[1])]))) + 2

    def _water_near(self, p, approach):
        """(grid point, nautical miles to it) of the water nearest a point, which may stand on the land, as a port does."""
        c, best = self.cell_of(p), None
        for r in range(self._rings(p, approach)):
            if best and (r - 1) * self.cell > best[1]:
                break
            for ij in self._ring(c, r):
                if self.wet(ij):
                    d = nm([p, self.at(ij)])
                    if d <= approach and (not best or d < best[1]):
                        best = (ij, d)
        if not best:
            raise ValueError(f"no water within {approach} nautical miles of {p}")
        return best

    def _entries(self, p, approach):
        """Where a way may meet the water near a point: ({grid point: nautical miles to it}, whether the point stands in the water).
        They are the nearest water and any other no more than one step of the grid farther off, so that a port is joined on
        the side its ship is going and not on the far side of its own headland. A point in the water is joined only by
        lines that keep to the water; one in a pool cut off from the grid counts as standing on the land."""
        d0 = self._water_near(p, approach)[1]
        reach, c, found = min(approach, d0 + self.cell), self.cell_of(p), {}
        for r in range(self._rings(p, reach)):
            for ij in self._ring(c, r):
                if self.wet(ij) and nm([p, self.at(ij)]) <= reach:
                    found[ij] = nm([p, self.at(ij)])
        if self.wet_at(p):
            clear = {ij: d for ij, d in found.items() if self._clear(p, self.at(ij))}
            if clear:
                return clear, True
        return found, False

    def _taut(self, line):
        """A line over the water pulled taut: the shortest chain of clear sights from its first point to its last over its own points."""
        best, back = [0.0] + [math.inf] * (len(line) - 1), [0] * len(line)
        for k in range(1, len(line)):
            for i in range(k):
                d = best[i] + nm([line[i], line[k]])
                if d < best[k] and (i == k - 1 or self._clear(line[i], line[k])):
                    best[k], back[k] = d, i
        out, k = [line[-1]], len(line) - 1
        while k:
            k = back[k]; out.append(line[k])
        return out[::-1]

    def _clear(self, p, q):
        """Whether the straight line from p to q keeps to the water."""
        key = (p, q) if p <= q else (q, p)
        seen = self._sight.get(key)
        if seen is None:
            n = max(1, math.ceil(nm([p, q]) / (self.cell / 8)))
            seen = self._sight[key] = all(self.wet_at((p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n)) for i in range(n + 1))
        return seen

    def _way(self, a, b, ea, eb, wet_a, wet_b):
        """One search from a to b over the grid, from the ways in `ea` to the ways in `eb`, each at the cost of its line of
        approach; the line found is then pulled taut. None when there is no way by water."""
        far = max(nm([a, b]) * 2.5, nm([a, b]) + 120)
        ok = lambda ij: nm([a, self.at(ij)]) + nm([self.at(ij), b]) <= far
        cost, came, done, end, least = dict(ea), {}, set(), None, math.inf
        heap = [(d + nm([self.at(ij), b]), ij) for ij, d in ea.items()]
        heapq.heapify(heap)
        while heap:
            f, u = heapq.heappop(heap)
            if f >= least:
                break
            if u in done:
                continue
            done.add(u)
            pu, cu = self.at(u), cost[u]
            if u in eb and cu + eb[u] < least:
                least, end = cu + eb[u], u
            for di, dj in MOVES:
                v = (u[0] + di, u[1] + dj)
                if v in done or not self.wet(v) or not ok(v) or not all(self.wet((u[0] + i, u[1] + j)) for i, j in _between(di, dj)):
                    continue
                c = cu + nm([pu, self.at(v)])
                if c < cost.get(v, math.inf):
                    cost[v], came[v] = c, u
                    heapq.heappush(heap, (c + nm([self.at(v), b]), v))
        if end is None:
            return None
        nodes, n = [end], end
        while n in came:
            n = came[n]; nodes.append(n)
        line = self._taut(([a] if wet_a else []) + [self.at(n) for n in reversed(nodes)] + ([b] if wet_b else []))
        coords = ([] if wet_a else [a]) + line + ([] if wet_b else [b])
        return dict(coords=[list(p) for p in coords], nm=nm(coords), approach=(0.0 if wet_a else ea[nodes[-1]], 0.0 if wet_b else eb[end]))

    def route(self, a, b, approach=15.0):
        """The shortest way by water from a to b that this grid finds. Either may stand on the land, as a port does: it is then
        joined by a straight line to water within `approach` nautical miles, the nearest or one no more than a step of the
        grid farther off, and that line is not worked out as a way by water. Every pair of ways in is searched and the
        shortest line kept. The search is always made from the same end, so the way is the same from b to a as from a to b.
        Returns the line, its nautical miles, and the miles of the two lines of approach."""
        a, b = tuple(a), tuple(b)
        if b < a:
            r = self.route(b, a, approach)
            return dict(coords=r["coords"][::-1], nm=r["nm"], approach=r["approach"][::-1])
        (ea, wet_a), (eb, wet_b) = self._entries(a, approach), self._entries(b, approach)
        apart = lambda e, wet: [e] if wet else [{ij: e[ij]} for ij in sorted(e)]      # a point in the water starts the line itself; a port tries each way in
        best = None
        for ia in apart(ea, wet_a):
            for ib in apart(eb, wet_b):
                r = self._way(a, b, ia, ib, wet_a, wet_b)
                if r and (best is None or r["nm"] < best["nm"] - 1e-9):
                    best = r
        if best is None:
            raise ValueError(f"no way by water from {a} to {b}")
        return best


def courses(coords, least=3.0):
    """A way by water told as courses: each a point of the compass, its nautical miles and its line.
    A scrap shorter than `least` miles is folded into the course before it."""
    def gather(parts):
        runs = []
        for s in parts:
            if runs and runs[-1]["point"] == s["point"]:
                runs[-1]["nm"] += s["nm"]; runs[-1]["coords"] += s["coords"][1:]
            else:
                runs.append(dict(point=s["point"], nm=s["nm"], coords=list(s["coords"])))
        return runs

    runs = gather([dict(point=compass(bearing(p, q)), nm=nm([p, q]), coords=[list(p), list(q)]) for p, q in zip(coords, coords[1:]) if tuple(p) != tuple(q)])
    while len(runs) > 1 and min(r["nm"] for r in runs) < least:
        i = min(range(len(runs)), key=lambda k: runs[k]["nm"])
        scrap = runs.pop(i)
        if i > 0:
            runs[i - 1]["nm"] += scrap["nm"]; runs[i - 1]["coords"] += scrap["coords"][1:]
        else:
            runs[0]["nm"] += scrap["nm"]; runs[0]["coords"] = scrap["coords"][:-1] + runs[0]["coords"]
        runs = gather(runs)
    return runs


def courses_told(runs):
    """The whole sea miles told for each course: they add up to the whole way as it is told to the nearest mile,
    the longest course taking up what the rounding leaves over."""
    told = [round(r["nm"]) for r in runs]
    if told:
        told[max(range(len(runs)), key=lambda i: runs[i]["nm"])] += round(sum(r["nm"] for r in runs)) - sum(told)
    return told


def courses_words(runs):
    """Courses told in a line, "north-west for 4, then north for 33 sea miles"."""
    if not runs:
        return ""
    return ", then ".join(f"{r['point']} for {n}" for r, n in zip(runs, courses_told(runs))) + " sea miles"


def hours(sea_miles, knots):
    """Hours to make so many nautical miles at so many knots."""
    if knots <= 0:
        raise ValueError("a ship with no speed goes nowhere")
    return sea_miles / knots


def hours_text(h):
    """Hours in words, to the whole hour. A half goes up, as the page's script rounds the same figure."""
    if h < 0.75:
        return "under an hour"
    n = int(h + 0.5)
    if n <= 48:
        return f"about {n} hour{'s' if n > 1 else ''}"
    halves = round(h / 12)
    return f"about {halves // 2}{' and a half' if halves % 2 else ''} days, sailing day and night"


def passage(sea_miles, ship):
    """The hours a passage takes: (at the ship's best, at its worst) under sail, and the same under oars if it is rowed.
    ship: sail = [slowest, fastest] knots, and oars the same where there are oars."""
    span = lambda k: (hours(sea_miles, k[1]), hours(sea_miles, k[0]))
    return dict(sail=span(ship["sail"]), oars=span(ship["oars"]) if ship.get("oars") else None)


def calendar_slip(year, month=3):
    """How many days the old calendar ran behind the sun's (the Gregorian) in a month of a year: 6 in 1066, 4 in 878.
    It grew by a day at the old leap day of a hundredth year, so January and February of 900 still had the slip of 899."""
    y = year if month >= 3 else year - 1
    return y // 100 - y // 400 - 2


def daylight(lat, day):
    """Hours from sunrise to sunset at a latitude on a day of the old calendar (a running day count, as dias.day_no gives)."""
    y, month, _ = date_of(day)
    return sun_hours(lat, day - day_no(y, 1, 1) + 1 + calendar_slip(y, month))


def sun_hours(lat, n):
    """Hours from sunrise to sunset at a latitude on day n of the sun's year (1 is the first of January as the sun keeps it)."""
    g = 2 * math.pi * (n - 1) / 365
    dec = (0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g) + 0.000907 * math.sin(2 * g)
           - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g))
    p = math.radians(lat)
    x = (math.sin(math.radians(-0.833)) - math.sin(p) * math.sin(dec)) / (math.cos(p) * math.cos(dec))
    return 2 * math.degrees(math.acos(max(-1.0, min(1.0, x)))) / 15


def by_day(passage_hours, lat, day):
    """Whether a passage of so many hours can be made between sunrise and sunset of that day."""
    return passage_hours <= daylight(lat, day)
