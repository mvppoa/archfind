"""Roman roads: reading the published file of them, joining the roads into a network, and ways along it.
The file is itinere_roads.gpkg (Itiner-e, static version 2024; fetched by tools/baixar_estradas.py).
Nothing here knows about a person: tools/montar_romanas.py and the trail builders use it. Tests: tests/test_romanas.py
"""
import heapq, math, sqlite3, struct
from trilha import miles

_A, _E = 6378137.0, 0.0818191908426215   # the WGS 84 ellipsoid: half its longer axis in metres, and its eccentricity
SRS = 3395                                # "WGS 84 / World Mercator", the projection the file is in


def mercator(lon, lat):
    """Degrees to metres on World Mercator (EPSG:3395)."""
    p = math.radians(lat); s = _E * math.sin(p)
    return _A * math.radians(lon), _A * math.log(math.tan(math.pi / 4 + p / 2) * ((1 - s) / (1 + s)) ** (_E / 2))


def lonlat(x, y):
    """Metres on World Mercator (EPSG:3395) to degrees. This is not the projection of web maps: it allows for the
    earth's flattening, and read as a web map's coordinates a point in Wessex lands some 13 miles too far south."""
    ts = math.exp(-y / _A); p = math.pi / 2 - 2 * math.atan(ts)
    for _ in range(8):
        s = _E * math.sin(p); p = math.pi / 2 - 2 * math.atan(ts * ((1 - s) / (1 + s)) ** (_E / 2))
    return math.degrees(x / _A), math.degrees(p)


def parts(blob):
    """The lines of one GeoPackage geometry, each a list of (x, y) in the file's own coordinates. Heights are left out."""
    if blob[:2] != b"GP":
        raise ValueError("not a GeoPackage geometry")
    flags = blob[3]
    if flags & 16:
        return []
    at = 8 + (0, 32, 48, 48, 64)[(flags >> 1) & 7]   # the header may carry a bounding box of 4, 6 or 8 numbers

    def one(at):
        order = "<" if blob[at] == 1 else ">"
        kind, n = struct.unpack_from(order + "II", blob, at + 1); at += 9
        dims = 2 + (kind // 1000 in (1, 3)) + (kind // 1000 in (2, 3))
        if kind % 1000 == 2:      # a line
            v = struct.unpack_from(f"{order}{n * dims}d", blob, at)
            return [[(v[i], v[i + 1]) for i in range(0, n * dims, dims)]], at + 8 * n * dims
        if kind % 1000 == 5:      # several lines
            out = []
            for _ in range(n):
                got, at = one(at); out += got
            return out, at
        raise ValueError(f"geometry of kind {kind} is not a line")
    return one(at)[0]


def read(path, box):
    """The roads of the file that touch box (west, south, east, north, in degrees), one entry for each line drawn:
    the line in degrees and what the file says of the road. The file is opened read-only."""
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        table, = con.execute("select table_name from gpkg_contents where data_type = 'features'").fetchone()
        col, srs = con.execute("select column_name, srs_id from gpkg_geometry_columns where table_name = ?", (table,)).fetchone()
        if srs != SRS:
            raise ValueError(f"the file is on projection {srs}; this reader knows only {SRS}, World Mercator")
        (w, s), (e, n) = mercator(box[0], box[1]), mercator(box[2], box[3])
        out = []
        for fid, blob, name, rank, sure, itin, by, books, note in con.execute(f'select fid, "{col}", Name, Type, Segment_s, Itinerary, Citation, Bibliograp, Descriptio from "{table}" order by fid'):
            for i, line in enumerate(parts(blob)):
                xs, ys = [p[0] for p in line], [p[1] for p in line]
                if max(xs) < w or min(xs) > e or max(ys) < s or min(ys) > n:
                    continue
                out.append(dict(fid=fid, part=i, name=name or "", rank=rank or "", certainty=sure or "", itinerary=itin or "", by=by or "", books=books or "", note=note or "",
                                line=[list(lonlat(x, y)) for x, y in line]))
        return out
    finally:
        con.close()   # also when the file is refused: Windows keeps an open file locked


class RoadNet:
    """Roads joined into a network. A node is a (lon, lat) point of a road; adj[u][v] is (miles, index of the road).
    Each road is cut into steps of at most `step` miles, so that it can be joined or left anywhere along it.
    Points of different roads drawn within `join_m` metres of each other are one node: that is where roads meet."""

    def __init__(self, roads, step=0.25, join_m=1.0):
        self.roads, self.adj, self.join_m = roads, {}, join_m
        self._cells, self._dx, self._dy = {}, join_m / 55500, join_m / 111000   # a cell is at least join_m wide up to 60 north
        for i, road in enumerate(roads):
            last = None
            for p, q in zip(road["line"], road["line"][1:]):
                n = max(1, math.ceil(miles([p, q]) / step))
                for k in range(n + 1):
                    node = self._node((p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n))
                    if last is not None and node != last:
                        mi = miles([last, node])
                        if node not in self.adj[last] or mi < self.adj[last][node][0]:
                            self.adj[last][node] = self.adj[node][last] = (mi, i)
                    last = node

    def _node(self, p):
        p = (round(p[0], 6), round(p[1], 6))
        cx, cy = int(p[0] // self._dx), int(p[1] // self._dy)
        for i in (cx - 1, cx, cx + 1):
            for j in (cy - 1, cy, cy + 1):
                for q in self._cells.get((i, j), ()):
                    if miles([p, q]) * 1609.344 <= self.join_m:
                        return q
        self._cells.setdefault((cx, cy), []).append(p); self.adj[p] = {}
        return p

    def joined_to(self, node):
        """Every node that can be reached from node along the roads."""
        seen, todo = {node}, [node]
        while todo:
            for v in self.adj[todo.pop()]:
                if v not in seen:
                    seen.add(v); todo.append(v)
        return seen

    def nearest(self, point):
        """(node, miles): the node of the network nearest to a point."""
        node = min(self.adj, key=lambda n: (n[0] - point[0]) ** 2 * math.cos(math.radians(point[1])) ** 2 + (n[1] - point[1]) ** 2)
        return node, miles([point, node])

    def keep(self, nodes):
        """Drops every node outside the set given, with the roads that hang on them."""
        self.adj = {u: links for u, links in self.adj.items() if u in nodes}

    def used(self):
        """The roads (by index) that still have a stretch in the network."""
        return {i for links in self.adj.values() for _, i in links.values()}

    def way(self, a, b, slow=1.5):
        """The way from a to b (lon, lat) that takes least time: straight across country to a road, along the roads,
        then straight to b; or straight all the way when no road helps. A mile of open country counts as `slow` miles
        of road. The road may be joined and left anywhere, but only once: the way does not hop between roads."""
        straight = miles([a, b])
        cost, came, goal, last = {}, {}, slow * straight, None
        heap = []
        for n in self.adj:
            c = slow * miles([a, n])
            if c < goal:      # a road further off than b itself cannot help
                cost[n] = c; heap.append((c, n))
        heapq.heapify(heap)
        while heap:
            c, u = heapq.heappop(heap)
            if c > cost[u]:
                continue
            if c >= goal:
                break
            if c + slow * miles([u, b]) < goal:
                goal, last = c + slow * miles([u, b]), u
            for v, (mi, _) in self.adj[u].items():
                if c + mi < cost.get(v, math.inf):
                    cost[v], came[v] = c + mi, u
                    heapq.heappush(heap, (c + mi, v))
        nodes = [last] if last else []
        while nodes and nodes[-1] in came:
            nodes.append(came[nodes[-1]])
        nodes.reverse()
        if len(nodes) < 2:
            return dict(coords=[list(a), list(b)], miles=straight, straight=straight, on_road=0, off_a=0.0, off_b=0.0, by_certainty={}, roads=[])
        by, names = {}, []
        for u, v in zip(nodes, nodes[1:]):
            mi, i = self.adj[u][v]; road = self.roads[i]
            by[road["certainty"]] = by.get(road["certainty"], 0) + mi
            if road["name"] and (not names or names[-1] != road["name"]):
                names.append(road["name"])
        off_a, off_b, on = miles([a, nodes[0]]), miles([nodes[-1], b]), sum(by.values())
        return dict(coords=[list(a), *map(list, nodes), list(b)], miles=off_a + on + off_b, straight=straight, on_road=on, off_a=off_a, off_b=off_b, by_certainty=by, roads=names)


def steady(on_road, share=0.7):
    """Whether a way holds when the count for open country changes. on_road: the miles that stay on the roads at each
    count tried. Steady means a road is taken at all, and the smallest figure is at least `share` of the largest."""
    return max(on_road) > 0 and min(on_road) >= share * max(on_road)
