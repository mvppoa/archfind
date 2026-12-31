"""A steamer's way over the sea in the nineteenth century. Between two places the ship is taken by the shortest way that keeps
off the land and off shallow ground; the straight line is kept wherever it is clear. Also: positions written in degrees and
minutes, longitudes counted from Paris, and the hour of one place told in the hour of another.
A sea mile is a minute of latitude (1,852 m). Tests: tests/test_vapor.py
"""
import heapq, math, re, struct
import cv2
import numpy as np
from linhas import km

NM = 1.852
PARIS = 2 + 20 / 60 + 14 / 3600          # degrees east of Greenwich
MERIDIANS = {"Greenwich": 0.0, "Paris": PARIS}


def degrees(text):
    """"21º 28’" as degrees; seconds may follow the minutes."""
    m = re.fullmatch(r"\s*(\d+)\s*[º°]\s*(?:(\d+)\s*[’'′]\s*(?:(\d+)\s*[”\"″])?)?\s*", text)
    if not m:
        raise ValueError(f"not a position in degrees and minutes: {text!r}")
    return int(m[1]) + int(m[2] or 0) / 60 + int(m[3] or 0) / 3600


def west_of_greenwich(lon, meridian):
    """A west longitude counted from the meridian named, as a signed longitude of today."""
    if meridian not in MERIDIANS:
        raise ValueError(f"the meridian of {meridian} is not known here")
    return -(lon - MERIDIANS[meridian])


def sun_minutes(lon_a, lon_b):
    """Minutes by which the clock of b, set by the sun, is ahead of the clock of a."""
    return (lon_b - lon_a) * 4


def nm(coords):
    return km(coords) / NM


def dense(coords, step=0.25):
    """Points along a line, no more than so many sea miles apart."""
    out = [list(coords[0])]
    for a, b in zip(coords, coords[1:]):
        n = max(1, math.ceil(nm([a, b]) / step))
        out += [[a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n] for i in range(1, n + 1)]
    return out


def _inside(pts, ring):
    r = np.asarray(ring, float); x1, y1 = r[:-1].T; x2, y2 = r[1:].T
    out = np.zeros(len(pts), bool)
    for i, (x, y) in enumerate(pts):
        c = (y1 > y) != (y2 > y)
        out[i] = np.count_nonzero(x < (x2[c] - x1[c]) * (y - y1[c]) / (y2[c] - y1[c]) + x1[c]) % 2
    return out


def over_land(coords, rings, step=0.1):
    """Sea miles of a line that lie inside any of the outlines, tried point by point against the outlines themselves
    and not against the grid the way was found on."""
    pts = np.asarray(dense(coords, step)); hit = np.zeros(len(pts), bool)
    for r in rings:
        hit |= _inside(pts, r)
    return round(float(hit.mean() * nm(coords)), 2) if hit.any() else 0


def shp_rings(data, box):
    """Rings of the polygons of a shapefile that touch the box (west, south, east, north)."""
    out, i = [], 100
    while i + 8 <= len(data):
        n = struct.unpack(">i", data[i + 4:i + 8])[0] * 2; c = data[i + 8:i + 8 + n]; i += 8 + n
        if struct.unpack("<i", c[:4])[0] != 5:
            continue
        parts, points = struct.unpack("<2i", c[36:44])
        start = list(struct.unpack(f"<{parts}i", c[44:44 + 4 * parts])) + [points]
        xy = np.frombuffer(c, "<f8", 2 * points, 44 + 4 * parts).reshape(-1, 2)
        for a, b in zip(start, start[1:]):
            r = xy[a:b]
            if r[:, 0].max() >= box[0] and r[:, 0].min() <= box[2] and r[:, 1].max() >= box[1] and r[:, 1].min() <= box[3]:
                out.append(r.tolist())
    return out


class Sea:
    """The sea inside a box (west, south, east, north) as a grid of cells.
    land, shallow: outlines the ship may not enter; lakes: water inside the land; keep_off_nm: how far off she likes to stay."""

    def __init__(self, box, land, shallow=(), lakes=(), cell_nm=1.0, keep_off_nm=2.0):
        self.w, self.s, self.e, self.n = box
        self.cell, self.keep = cell_nm, keep_off_nm
        self.dy = cell_nm / 60; self.dx = self.dy / math.cos(math.radians((self.s + self.n) / 2))
        self.cols = math.ceil((self.e - self.w) / self.dx); self.rows = math.ceil((self.n - self.s) / self.dy)
        shut = np.zeros((self.rows, self.cols), np.uint8)
        for rings, v in ((land, 1), (lakes, 0), (shallow, 1)):
            for r in rings:
                p = np.array([[(x - self.w) / self.dx - .5, (self.n - y) / self.dy - .5] for x, y in r])
                p = np.clip(p, -9999, 9999)
                cv2.fillPoly(shut, [np.round(p * 16).astype(np.int32)], v, shift=4)
        self.shut = shut.astype(bool)
        self.off = cv2.distanceTransform((~self.shut).astype(np.uint8), cv2.DIST_L2, 5) * cell_nm if self.shut.any() else np.full(shut.shape, 9e9, np.float32)

    def _rc(self, p):
        return min(self.rows - 1, max(0, int((self.n - p[1]) / self.dy))), min(self.cols - 1, max(0, int((p[0] - self.w) / self.dx)))

    def _ll(self, r, c):
        return [self.w + (c + .5) * self.dx, self.n - (r + .5) * self.dy]

    def off_land(self, p):
        return float(self.off[self._rc(p)])

    def clear(self, a, b):
        """The straight line from a to b keeps off the land all the way; near an end that lies close in, it may come as close as that end."""
        oa, ob = self.off_land(a), self.off_land(b); total = nm([a, b])
        for i, p in enumerate(q := dense([a, b], self.cell / 2)):
            d = total * i / max(1, len(q) - 1)
            r = self._rc(p)
            if self.shut[r] and 0 < i < len(q) - 1 and min(d, total - d) > self.cell:
                return False
            if self.off[r] < min(self.keep, oa + d * .5, ob + (total - d) * .5) - self.cell * .75:
                return False
        return True

    def _open(self, rc, reach=4):
        """The cell itself, or the nearest open one when a port on the shore falls on a land cell."""
        r, c = rc
        if not self.shut[rc]:
            return rc
        near = [((r - i) ** 2 + (c - j) ** 2, i, j) for i in range(max(0, r - reach), min(self.rows, r + reach + 1)) for j in range(max(0, c - reach), min(self.cols, c + reach + 1)) if not self.shut[i, j]]
        if not near:
            raise ValueError(f"no open water near {self._ll(r, c)}")
        return min(near)[1:]

    def way(self, a, b):
        """The shortest safe way from a to b, as few points as it takes."""
        if self.clear(a, b):
            return [list(a), list(b)]
        s, t = self._open(self._rc(a)), self._open(self._rc(b))
        moves = [(i, j, math.hypot(i, j)) for i in range(-2, 3) for j in range(-2, 3) if (i or j) and math.gcd(i, j) == 1]
        dist, prev, heap, done = {s: 0.0}, {}, [(0.0, s)], set()
        while heap:
            _, u = heapq.heappop(heap)
            if u in done:
                continue
            done.add(u)
            if u == t:
                break
            for i, j, d in moves:
                v = (u[0] + i, u[1] + j)
                if not (0 <= v[0] < self.rows and 0 <= v[1] < self.cols) or self.shut[v] or v in done:
                    continue
                if abs(i) + abs(j) > 1 and (self.shut[u[0] + (i > 0) - (i < 0), u[1]] or self.shut[u[0], u[1] + (j > 0) - (j < 0)]):
                    continue
                o = float(self.off[v]); g = dist[u] + d * (1 if o >= self.keep else 1 + 4 * (1 - o / self.keep))
                if g < dist.get(v, 9e18):
                    dist[v] = g; prev[v] = u; heapq.heappush(heap, (g + math.hypot(v[0] - t[0], v[1] - t[1]), v))
        if t not in done:
            raise ValueError(f"no way by sea from {a} to {b}")
        cells = [t]
        while cells[-1] in prev:
            cells.append(prev[cells[-1]])
        pts = [list(a)] + [self._ll(*c) for c in reversed(cells)] + [list(b)]
        out, i = [pts[0]], 0          # pulled tight: from each point on to the farthest that can be reached in a straight line
        while i < len(pts) - 1:
            j = next((j for j in range(len(pts) - 1, i + 1, -1) if self.clear(pts[i], pts[j])), i + 1)
            out.append(pts[j]); i = j
        return out
