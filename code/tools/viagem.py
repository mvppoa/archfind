"""Travel: who is on the road, over what ground, by which way and in how many days.
Nothing here knows about a person. The figures (miles a day, how much slower each ground is) are given by the caller:
they are assumptions and live in the person's travel file (trail/alfred-travel.json). Tests: tests/test_viagem.py
"""
import heapq, math
import romanas
from trilha import miles

MOVES = [(i, j) for i in (-2, -1, 0, 1, 2) for j in (-2, -1, 0, 1, 2) if (i, j) != (0, 0) and (max(abs(i), abs(j)) < 2 or {abs(i), abs(j)} == {1, 2})]


def inside(p, ring):
    """Whether a point lies within a ring of (lon, lat) corners."""
    x, y = p; hit = False
    for (x1, y1), (x2, y2) in zip(ring, [*ring[1:], ring[0]]):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            hit = not hit
    return hit


def ground_at(p, areas):
    """The kind of ground at a point: that of the first area it lies in, or open country."""
    return next((a["kind"] for a in areas if inside(p, a["ring"])), "open")


class Land:
    """Whether a point is on land. No coastline is in the collection, so land is taken to be wherever a named place
    lies within `reach` miles. Water narrower than twice the reach is therefore not seen."""

    def __init__(self, points, reach=3.0):
        self.reach, self.dy = reach, reach / 69.0
        self.cos = math.cos(math.radians(51.5))
        self.dx = self.dy / self.cos
        self.cells = {}
        for p in points:
            self.cells.setdefault((int(p[0] // self.dx), int(p[1] // self.dy)), []).append(p)

    def __call__(self, p):
        cx, cy = int(p[0] // self.dx), int(p[1] // self.dy)
        k = math.ceil(self.cos / max(0.05, math.cos(math.radians(p[1]))) - 1e-9)      # north of 51.5 a cell is narrower than the reach: look two cells each side
        return any(miles([p, q]) <= self.reach for i in range(cx - k, cx + k + 1) for j in (cy - 1, cy, cy + 1) for q in self.cells.get((i, j), ()))


class Country:
    """The country as a traveller meets it: a grid of points `cell` miles apart, each on a kind of ground, with the roads
    laid over it. land(point) says where the land is, areas are rings of forest, marsh or moor, roads are lines."""

    def __init__(self, land, areas, roads=(), cell=1.0, lat=51.3):
        self.land, self.areas, self.cell = land, areas, cell
        self.dy = cell / 69.05; self.dx = self.dy / math.cos(math.radians(lat))
        self._ground, self.forced = {}, set()
        self.roads = list(roads)
        self.net = romanas.RoadNet(self.roads, step=cell / 2)
        self.at_cell = {}
        for n in self.net.adj:
            self.at_cell.setdefault(self.cell_of(n), []).append(n)

    def cell_of(self, p):
        return (round(p[0] / self.dx), round(p[1] / self.dy))

    def at(self, n):
        return (n[0] * self.dx, n[1] * self.dy) if isinstance(n[0], int) else n

    def ground(self, ij):
        """The ground of a grid point: sea, or the kind of the area it lies in, or open."""
        g = self._ground.get(ij)
        if g is None:
            p = self.at(ij)
            g = self._ground[ij] = ground_at(p, self.areas) if ij in self.forced or self.land(p) else "sea"
        return g

    def _links(self, n, slow, ok):
        """(neighbour, miles, counted miles, ground) for every step out of a node."""
        if isinstance(n[0], int):
            g, p = self.ground(n), self.at(n)
            for di, dj in MOVES:
                m = (n[0] + di, n[1] + dj); h = self.ground(m)
                if h != "sea" and ok(m):
                    mi = miles([p, self.at(m)])
                    yield m, mi, mi * (slow[g] + slow[h]) / 2, (g, h)
            for r in self.at_cell.get(n, ()):
                mi = miles([p, r]); yield r, mi, mi * slow[g], (g, g)
        else:
            for m, (mi, _) in self.net.adj[n].items():
                yield m, mi, mi * slow["road"], ("road", "road")
            c = self.cell_of(n); g = self.ground(c)
            if g != "sea":
                mi = miles([n, self.at(c)]); yield c, mi, mi * slow[g], (g, g)

    def route(self, a, b, party):
        """The way from a to b that takes the party least time. party: per_day (miles a day on a road) and slow (how many
        road miles a mile of each ground counts as). Returns the line, its miles, the miles counted, the days, the miles on
        each ground and the names of the roads used."""
        a, b, slow = tuple(a), tuple(b), party["slow"]
        ca, cb = self.cell_of(a), self.cell_of(b)
        for c in (ca, cb):
            if c not in self.forced:
                self.forced.add(c); self._ground.pop(c, None)
        far = miles([a, b]) * 1.6 + 30 * self.cell
        ok = lambda ij: miles([a, self.at(ij)]) + miles([self.at(ij), b]) <= far
        start = miles([a, self.at(ca)]) * slow[self.ground(ca)]
        cost, came, heap = {ca: start}, {}, [(start, ca)]
        while heap:
            c, u = heapq.heappop(heap)
            if c > cost[u]:
                continue
            if u == cb:
                break
            for m, mi, counted, gs in self._links(u, slow, ok):
                if c + counted < cost.get(m, math.inf):
                    cost[m], came[m] = c + counted, (u, mi, gs)
                    heapq.heappush(heap, (c + counted, m))
        if cb not in cost:
            raise ValueError(f"no way by land from {a} to {b}")
        nodes, by, names, n = [cb], {}, [], cb
        step = lambda g, road, mi, p, q: dict(ground=g, road=road, miles=mi, coords=[list(p), list(q)])
        steps = [step(self.ground(cb), None, miles([self.at(cb), b]), self.at(cb), b)]      # gathered from the far end back
        while n in came:
            u, mi, gs = came[n]
            for g in gs:
                by[g] = by.get(g, 0) + mi / 2
            name = None
            if gs[0] == "road" and not isinstance(u[0], int):
                name = self.roads[self.net.adj[u][n][1]]["name"] or None
                if name and (not names or names[-1] != name):
                    names.append(name)
            pu, pn = self.at(u), self.at(n)
            if gs[0] == gs[1]:
                steps.append(step(gs[0], name, mi, pu, pn))
            else:                                           # the ground changes on the way: half the step on each
                mid = ((pu[0] + pn[0]) / 2, (pu[1] + pn[1]) / 2)
                steps += [step(gs[1], None, mi / 2, mid, pn), step(gs[0], None, mi / 2, pu, mid)]
            nodes.append(u); n = u
        nodes.reverse(); names.reverse()
        steps.append(step(self.ground(ca), None, miles([a, self.at(ca)]), a, self.at(ca))); steps.reverse()
        for end, c in ((a, ca), (b, cb)):
            mi = miles([end, self.at(c)]); g = self.ground(c); by[g] = by.get(g, 0) + mi
        counted = cost[cb] + miles([self.at(cb), b]) * slow[self.ground(cb)]
        coords = [list(a), *[list(self.at(n)) for n in nodes], list(b)]
        return dict(coords=coords, miles=sum(by.values()), straight=miles([a, b]), counted=counted, days=counted / party["per_day"], by_ground=by, roads=names, steps=steps)

    def _field(self, a, party, limit):
        """The counted miles from a to every point and road node that lies within `limit` counted miles of it."""
        a, slow = tuple(a), party["slow"]
        ca = self.cell_of(a)
        if ca not in self.forced:
            self.forced.add(ca); self._ground.pop(ca, None)
        start = miles([a, self.at(ca)]) * slow[self.ground(ca)]
        cost, heap, anywhere = {ca: start}, [(start, ca)], lambda ij: True
        while heap:
            c, u = heapq.heappop(heap)
            if c > cost[u]:
                continue
            for m, mi, counted, gs in self._links(u, slow, anywhere):
                if c + counted <= limit and c + counted < cost.get(m, math.inf):
                    cost[m] = c + counted
                    heapq.heappush(heap, (c + counted, m))
        return cost

    def field(self, a, party, days):
        """Every grid point the party can reach from a within so many days: {(lon, lat): days on the way}."""
        return {self.at(n): c / party["per_day"] for n, c in self._field(a, party, days * party["per_day"]).items() if isinstance(n[0], int)}

    def reach(self, a, b, party, days, every=1):
        """The ground the party could be on between leaving a and reaching b `days` later: each grid point it can go to
        from a and still get to b in time, as (lon, lat, days from a, days on to b). every=3 keeps one point in three each way."""
        limit, per = days * party["per_day"], party["per_day"]
        fa, fb = self._field(a, party, limit), self._field(b, party, limit)
        return [(round(p[0], 4), round(p[1], 4), round(fa[n] / per, 2), round(fb[n] / per, 2))
                for n in fa if isinstance(n[0], int) and n in fb and fa[n] + fb[n] <= limit and n[0] % every == 0 and n[1] % every == 0
                for p in [self.at(n)]]


def days_text(days):
    """Days on the way in words: whole days, rounded up, since a party does not arrive at a fraction of a day."""
    if days < 0.75:
        return "within a day"
    n = math.ceil(days - 1e-9)
    return f"{n} day{'s' if n > 1 else ''}"


def stretches(steps, least=0.3):
    """The steps of a way gathered into stretches of one kind of ground or one road: ground, road, miles, coords.
    A scrap shorter than `least` miles is folded into the stretch before it, so the telling is not cut up by it."""
    def gather(parts):
        runs = []
        for s in parts:
            if runs and (runs[-1]["ground"], runs[-1]["road"]) == (s["ground"], s["road"]):
                runs[-1]["miles"] += s["miles"]; runs[-1]["coords"] += s["coords"][1:]
            else:
                runs.append(dict(ground=s["ground"], road=s["road"], miles=s["miles"], coords=list(s["coords"])))
        return runs

    runs = gather(steps)
    while len(runs) > 1 and min(r["miles"] for r in runs) < least:
        i = min(range(len(runs)), key=lambda k: runs[k]["miles"])
        scrap = runs.pop(i)
        if i > 0:
            runs[i - 1]["miles"] += scrap["miles"]; runs[i - 1]["coords"] += scrap["coords"][1:]
        else:
            runs[0]["miles"] += scrap["miles"]; runs[0]["coords"] = scrap["coords"][:-1] + runs[0]["coords"]
        runs = gather(runs)
    return runs


GROUND_WORDS = dict(open="over open country", forest="through forest", marsh="through marsh", moor="over moor")


def directions(runs, a, b, passed, area):
    """A way in numbered lines of words, one for each stretch: n, ground, road, miles, text, coords.
    passed(coords) gives the names of places a stretch goes by; area(point, kind) the name of the forest, marsh or moor there."""
    out = []
    for i, r in enumerate(runs):
        if r["ground"] == "road":
            how = f"along the Roman road the file calls {r['road']}" if r["road"] else "along a Roman road the file gives no name"
        else:
            name = area(r["coords"][len(r["coords"]) // 2], r["ground"])
            how = GROUND_WORDS[r["ground"]] + (f" ({name})" if name else "")
        names = passed(r["coords"])
        past = "" if not names else " past " + (names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1])
        text = (f"From {a}, " if i == 0 else "") + f"{r['miles']:.1f} miles {how}{past}" + (f" to {b}." if i == len(runs) - 1 else ".")
        out.append(dict(n=i + 1, ground=r["ground"], road=r["road"], miles=round(r["miles"], 1), text=text, coords=r["coords"]))
    return out


def raid_points(base, reach, land, step=2.5):
    """Points for a heat map of raids from a base whose targets are not recorded: every `step` miles over the land
    within `reach` miles, weighted 1 at the base and falling evenly to 0 at the reach."""
    dy = step / 69.05; dx = dy / math.cos(math.radians(base[1])); n = int(reach / step) + 1
    out = []
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            p = (base[0] + i * dx, base[1] + j * dy); d = miles([base, p])
            if d <= reach and land(p):
                out.append(dict(c=[round(p[0], 4), round(p[1], 4)], w=round(1 - d / (reach + step), 3)))
    return out
