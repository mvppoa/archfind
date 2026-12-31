"""The ground of a country as a grid: land and sea from today's coast (Natural Earth 1:10m), rough mountains and deserts, and the roads a life was given.
A way by land is the one that takes a party the least time; a way by water is the shortest over the sea. Nothing here knows about a person.
Tests: tests/test_kit_mundo.py"""
import json, math, os, struct, sys, zipfile
import cv2, numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
_TOOLS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "tools")
if _TOOLS not in sys.path: sys.path.insert(0, _TOOLS)
import vapor
ROOT = os.path.dirname(_TOOLS); KINDS = ["open", "road", "moor", "marsh", "sea"]
MOVES = [(i, j) for i in range(-2, 3) for j in range(-2, 3) if (i, j) > (0, 0) and math.gcd(i, j) == 1]
def km(a, b):
    k = math.pi / 180; x = (b[0] - a[0]) * k * math.cos((a[1] + b[1]) * k / 2); return 6371.0 * math.hypot(x, (b[1] - a[1]) * k)
def length(c): return sum(km(p, q) for p, q in zip(c, c[1:]))


def coast(box):
    """The outlines of the land that touch a box (west, south, east, north)."""
    with zipfile.ZipFile(f"{ROOT}/trail/pedro/download/ne_10m_land.zip") as z: return vapor.shp_rings(z.read(next(n for n in z.namelist() if n.endswith(".shp"))), box)


def rough(path=None):
    """The mountains and deserts drawn by hand (serras.txt): kind | name | lon,lat; lon,lat; ..."""
    out = []
    for l in open(path or os.path.join(os.path.dirname(os.path.abspath(__file__)), "serras.txt"), encoding="utf-8"):
        if l.strip() and l[0] != "#": k, n, r = [x.strip() for x in l.split("|")]; out.append((k, n, [[float(v) for v in p.split(",")] for p in r.split(";")]))
    return out


# Straits narrower than a square of a coarse map: name -> a line down the middle of the water.
STRAITS = {"Clyde": [[-4.9, 55.65], [-5.0, 55.4], [-5.5, 55.15], [-6.3, 55.4], [-7.6, 55.7]], "Malacca": [[95.0, 6.3], [98.0, 5.6], [100.3, 3.9], [101.3, 2.6], [102.6, 1.75], [103.5, 1.1], [103.85, 1.2], [104.6, 1.35], [105.6, 2.5]], "Juan de Fuca": [[-125.5, 48.45], [-123.6, 48.2], [-123.1, 48.5], [-123.3, 49.2]], "Bab el Mandeb": [[42.6, 13.9], [43.0, 13.1], [43.35, 12.6], [43.9, 12.2]], "Gibraltar": [[-6.6, 35.9], [-5.6, 35.95], [-4.6, 36.0]], "Dardanelles": [[25.6, 39.9], [26.1, 40.0], [26.4, 40.15], [26.7, 40.4], [27.3, 40.6], [28.3, 40.8], [28.95, 40.98], [29.02, 41.02]], "Hormuz": [[55.6, 26.4], [56.2, 26.65], [56.6, 26.55], [56.9, 26.0], [57.1, 25.4]], "Suez": [[32.55, 29.9], [32.6, 29.5], [33.1, 28.7], [33.9, 27.6]]}


class Ground:
    def __init__(self, box, rings, roads, cell=0.1, areas=(), water=()):
        """`water`: rings that were sea or lake then, or that the coast file leaves out. Roads: name, line."""
        self.box, self.cell, self.roads, self.areas = box, cell, list(roads), list(areas); self.w, self.s, self.e, self.n = box
        self.cos = math.cos(math.radians((self.s + self.n) / 2)); self.dx, self.dy = cell / self.cos, cell; self.cols, self.rows = math.ceil((self.e - self.w) / self.dx), math.ceil((self.n - self.s) / self.dy)
        g = np.full((self.rows, self.cols), KINDS.index("sea"), np.uint8)
        def paint(ring, v): cv2.fillPoly(g, [np.round(np.clip([[(x - self.w) / self.dx - .5, (self.n - y) / self.dy - .5] for x, y in ring], -9999, 9999) * 16).astype(np.int32)], v, shift=4)
        for r in rings: paint(r, 0)
        sea = g == KINDS.index("sea")
        for k, _, r in areas: paint(r, KINDS.index(k))
        g[sea] = KINDS.index("sea")
        for r in water: paint(r, KINDS.index("sea"))
        self.g = g; self._land(); self._cost, self._sea = {}, None

    def rc(self, p): return min(self.rows - 1, max(0, int((self.n - p[1]) / self.dy))), min(self.cols - 1, max(0, int((p[0] - self.w) / self.dx)))
    def ll(self, r, c): return [self.w + (c + .5) * self.dx, self.n - (r + .5) * self.dy]
    def land(self, p): return bool(self.g[self.rc(p)] != KINDS.index("sea"))

    def _edges(self, ok):
        """Steps between cells that may be entered, each with its two cells and its length in km."""
        R, C = np.mgrid[0:self.rows, 0:self.cols]; U, V, D = [], [], []
        for i, j in MOVES:
            r0, r1, c0, c1 = max(0, -i), self.rows - max(0, i), max(0, -j), self.cols - max(0, j)
            if r1 <= r0 or c1 <= c0: continue
            a, b = np.s_[r0:r1, c0:c1], np.s_[r0 + i:r1 + i, c0 + j:c1 + j]; good = ok[a] & ok[b]
            if abs(i) + abs(j) > 1:          # never through a neck of the other element
                for di, dj in {(int(np.sign(i)), 0), (0, int(np.sign(j)))} - {(0, 0)}: good = good & ok[r0 + di:r1 + di, c0 + dj:c1 + dj]
            lat = self.n - (R[a] + i / 2 + .5) * self.dy; d = 111.195 * np.hypot(j * self.dx * np.cos(np.radians(lat)), i * self.dy)
            U.append((R[a] * self.cols + C[a])[good]); V.append((R[b] * self.cols + C[b])[good]); D.append(d[good])
        return np.concatenate(U), np.concatenate(V), np.concatenate(D)

    def _land(self):
        ok = self.g != KINDS.index("sea"); self.u, self.v, self.d = self._edges(ok); flat = self.g.ravel(); self.gu, self.gv = flat[self.u], flat[self.v]
        N = self.rows * self.cols; self.at, U, V, D, self.road_of = [], [], [], [], {}; near = {}; join = []
        for k, r in enumerate(self.roads):          # each road is cut into points a cell or less apart, tied to the ground around them
            last = None
            for a, b in zip(r["line"], r["line"][1:]):
                n = max(1, math.ceil(km(a, b) / (111 * self.cell)))
                for i in range(0 if last is None else 1, n + 1):
                    p = [a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n]; key = (round(p[0], 4), round(p[1], 4)); m = near.get(key)
                    if m is None: m = near[key] = N + len(self.at); self.at.append(p); c = self.rc(p); join.append((m, c[0] * self.cols + c[1], max(0.5, km(p, self.ll(*c)))) if ok[c] else (m, m, 0))
                    if last is not None and last != m: U.append(last); V.append(m); D.append(km(self.place(last), p)); self.road_of[min(last, m), max(last, m)] = k
                    last = m
        self.ru, self.rv, self.rd = np.array(U, int), np.array(V, int), np.array(D, float); self.ju, self.jv, self.jd = (np.array([j[i] for j in join], t) for i, t in ((0, int), (1, int), (2, float))); self.N = N + len(self.at)

    def place(self, n): N = self.rows * self.cols; return self.at[n - N] if n >= N else self.ll(*divmod(int(n), self.cols))

    def _graph(self, slow):
        key = json.dumps(slow, sort_keys=True)
        if key not in self._cost:
            f = np.array([slow.get(k, 1.5) for k in KINDS]); o = slow.get("open", 1.5)
            w = np.concatenate([self.d * (f[self.gu] + f[self.gv]) / 2, self.rd * slow.get("road", 1), self.jd * o]); a, b = np.concatenate([self.u, self.ru, self.ju]), np.concatenate([self.v, self.rv, self.jv]); keep = a != b
            self._cost[key] = csr_matrix((w[keep], (a[keep], b[keep])), (self.N, self.N))
        return self._cost[key]

    def _near(self, p, ok, far=60):
        """The cell of a point, or the nearest one that may be entered."""
        r, c = self.rc(p)
        if ok[r, c]: return r * self.cols + c
        k = max(2, round(far / (111 * self.cell))); near = [(km(p, self.ll(i, j)), i * self.cols + j) for i in range(max(0, r - k), min(self.rows, r + k + 1)) for j in range(max(0, c - k), min(self.cols, c + k + 1)) if ok[i, j]]
        if not near: raise ValueError(f"nothing to stand on near {p}")
        return min(near)[1]

    @staticmethod
    def _trace(prev, a, b):
        out = [b]
        while out[-1] != a:
            q = prev[out[-1]]
            if q < 0: raise ValueError("no way")
            out.append(int(q))
        return out[::-1]

    def route(self, a, b, party):
        """The way by land from a to b: coords, km, days, by (km on each kind of ground), roads, stretches (ground, road, km, coords)."""
        ok = self.g != KINDS.index("sea"); s, t = self._near(a, ok), self._near(b, ok); G = self._graph(party["slow"])
        dist, prev = dijkstra(G, directed=False, indices=s, return_predecessors=True)
        if not np.isfinite(dist[t]): raise ValueError(f"no way by land from {a} to {b}")
        nodes = self._trace(prev, s, t); N = self.rows * self.cols; flat = self.g.ravel(); slow = party["slow"]; pts = [list(a)] + [self.place(n) for n in nodes] + [list(b)]; kinds = ["open"]; names = [None]
        for u, v in zip(nodes, nodes[1:]):
            k = self.road_of.get((min(u, v), max(u, v)))
            kinds.append("road" if k is not None else KINDS[flat[v]] if v < N and u < N else "open"); names.append(self.roads[k]["name"] if k is not None else None)
        kinds.append("open"); names.append(None); runs = []
        for p, q, g, n in zip(pts, pts[1:], kinds, names):
            d = km(p, q)
            if runs and (runs[-1]["ground"], runs[-1]["road"]) == (g, n): runs[-1]["km"] += d; runs[-1]["coords"].append(q)
            else: runs.append(dict(ground=g, road=n, km=d, coords=[p, q]))
        total = sum(r["km"] for r in runs); least = max(3.0, total * 0.02)          # a scrap is told with the stretch beside it
        while len(runs) > 1 and min(r["km"] for r in runs) < least:
            i = min(range(len(runs)), key=lambda k: runs[k]["km"]); j = i - 1 if i else 1; lo, hi = min(i, j), max(i, j); big = runs[j]; new = dict(ground=big["ground"], road=big["road"], km=runs[lo]["km"] + runs[hi]["km"], coords=runs[lo]["coords"] + runs[hi]["coords"][1:]); runs[lo:hi + 1] = [new]
            i = 0
            while i < len(runs) - 1:
                if (runs[i]["ground"], runs[i]["road"]) == (runs[i + 1]["ground"], runs[i + 1]["road"]): runs[i]["km"] += runs[i + 1]["km"]; runs[i]["coords"] += runs[i + 1]["coords"][1:]; del runs[i + 1]
                else: i += 1
        by = {}
        for r in runs: by[r["ground"]] = by.get(r["ground"], 0) + r["km"]
        days = sum(r["km"] * slow.get(r["ground"], 1.5) for r in runs) / party["per_day"]
        return dict(coords=thin(pts, 111 * self.cell / 4), km=total, days=days, by=by, roads=list(dict.fromkeys(r["road"] for r in runs if r["road"])), stretches=runs)

    def sail(self, a, b):
        """The shortest way over the water, kept a little off the shore where it can be."""
        ok = self.g == KINDS.index("sea")
        if self.cell > 0.1:          # the narrow straits are kept open
            wet = ok.astype(np.uint8)
            for line in STRAITS.values():
                if any(self.w < x < self.e and self.s < y < self.n for x, y in line): cv2.polylines(wet, [np.round([[(x - self.w) / self.dx - .5, (self.n - y) / self.dy - .5] for x, y in line]).astype(np.int32)], False, 1, cv2.LINE_4)
            ok = wet > 0
        if self._sea is None:
            off = cv2.distanceTransform(ok.astype(np.uint8), cv2.DIST_L2, 5).ravel(); u, v, d = self._edges(ok); f = 1 + 0.35 * (off[u] < 2.5) + 0.35 * (off[v] < 2.5); self._sea = csr_matrix((d * f, (u, v)), (self.rows * self.cols,) * 2)
        def haven(p):          # a port at the end of a narrow gulf that the cells cut off is reached from the open sea up to 90 km away
            try: return self._near(p, ok)
            except ValueError: return self._near(p, ok, 90)
        s, t = haven(a), haven(b); dist, prev = dijkstra(self._sea, directed=False, indices=s, return_predecessors=True)
        if not np.isfinite(dist[t]):          # a haven in a narrow water that the cells cut off: start again from the open sea next to it
            n, lab = cv2.connectedComponents(ok.astype(np.uint8), connectivity=4); big = ok & (np.bincount(lab.ravel(), minlength=n)[lab] >= 400); s, t = self._near(a, big, 90), self._near(b, big, 90); dist, prev = dijkstra(self._sea, directed=False, indices=s, return_predecessors=True)
        if not np.isfinite(dist[t]): raise ValueError(f"no way by sea from {a} to {b}")
        pts = [list(a)] + [self.ll(*divmod(n, self.cols)) for n in self._trace(prev, s, t)] + [list(b)]; out, i = [pts[0]], 0
        while i < len(pts) - 1:          # pulled tight: from each point on to the farthest that can be reached over open water
            j = next((j for j in range(len(pts) - 1, i + 1, -1) if self._clear(ok, pts[i], pts[j], i == 0, j == len(pts) - 1)), i + 1); out.append(pts[j]); i = j
        return dict(coords=out, km=length(out))

    def _clear(self, ok, p, q, first, last):
        n = max(2, math.ceil(km(p, q) / (111 * self.cell) * 2)); at = [ok[self.rc([p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n])] for i in range(n + 1)]
        return all(at[1:-1]) if not (first or last) else n < 4 or all(at[2 if first else 1:-2 if last else -1])


def thin(pts, eps):
    """A line with the points left out that lie within `eps` km of the line without them."""
    if len(pts) < 3: return [list(p) for p in pts]
    a, b = pts[0], pts[-1]; k = math.cos(math.radians(a[1])); ax, ay, bx, by = a[0] * k, a[1], b[0] * k, b[1]; L = math.hypot(bx - ax, by - ay) or 1e-9
    def off(p):
        x, y = p[0] * k, p[1]; t = max(0, min(1, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / L ** 2)); return 111.2 * math.hypot(x - ax - t * (bx - ax), y - ay - t * (by - ay))
    d, i = max((off(p), i) for i, p in enumerate(pts[1:-1], 1))
    return [list(a), list(b)] if d <= eps else thin(pts[:i + 1], eps)[:-1] + thin(pts[i:], eps)
