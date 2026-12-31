"""The ways of Dom Pedro II's journeys as lines on the ground, written to trail/pedro/ways.json for tools/montar_pedro.py.

Sea: through the noon positions of his diary, by the shortest water between them that keeps clear of the land (Natural Earth) and of the
Abrolhos shoals, whose outline is read from Laurie's chart of 1861. The three ocean crossings (trail/pedro/journeys/) go the same way,
leg by leg. Road: the ways that still carry the name União e Indústria (OpenStreetMap), joined
where today's map has lost it by the roads that lie on its course. Railway: the broad-gauge line of today, checked against the distances of the station table.

    .venv/Scripts/python.exe -I -X utf8 -B tools/linhas_pedro.py
"""
import glob, json, os, re, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import jornadas, linhas as L, vapor as V
from common import ROOT
from georef import TPS, merc, unmerc

D = f"{ROOT}/trail/pedro/download"
BOX = (-43.7, -23.5, -37.2, -12.6)
# the edge of the Abrolhos shoals on Laurie's chart, in the pixels of a crop: 9200 + x / 1.6, 5150 + y / 1.6
SHOAL = [(1440, 60), (0, 60), (0, 110), (60, 300), (90, 365), (200, 410), (345, 410), (372, 470), (385, 520), (395, 590), (410, 640), (420, 700), (500, 712), (560, 800), (615, 795), (650, 750),
         (715, 720), (790, 740), (835, 762), (800, 640), (740, 560), (735, 470), (755, 385), (790, 300), (900, 300), (1000, 320), (1080, 340), (1100, 250), (1300, 200), (1440, 180), (1440, 60)]


# out of the harbour of Rio: off the Ilha das Cobras, down the bay, and between Santa Cruz and the Sugar Loaf
HARBOUR = [[-43.1600, -22.8970], [-43.1490, -22.9250], [-43.1465, -22.9425]]


def osm(name):
    return json.load(open(f"{D}/{name}", encoding="utf-8"))["elements"]


def simple(coords, tol_km=0.012):
    """The same line with fewer points: none left out lies farther off than the tolerance (Douglas and Peucker)."""
    keep, todo = {0, len(coords) - 1}, [(0, len(coords) - 1)]
    k = np.cos(np.radians(np.mean([c[1] for c in coords]))); p = np.array([(c[0] * k, c[1]) for c in coords]) * 111.195
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        d, q = p[b] - p[a], p[a + 1:b] - p[a]; n = np.hypot(*d)
        off = np.abs(d[0] * q[:, 1] - d[1] * q[:, 0]) / n if n else np.hypot(*q.T)
        i = int(off.argmax())
        if off[i] > tol_km:
            keep.add(a + 1 + i); todo += [(a, a + 1 + i), (a + 1 + i, b)]
    return [[round(c[0], 5), round(c[1], 5)] for i, c in enumerate(coords) if i in keep]


def sea(points):
    z = zipfile.ZipFile(f"{D}/ne_10m_land.zip"); land = V.shp_rings(z.read(next(n for n in z.namelist() if n.endswith(".shp"))), BOX)
    g = json.load(open(f"{ROOT}/trail/pedro/work/laurie-grid.json")); chart = TPS(np.array(g["px"]), merc(*np.array(g["ll"]).T))
    shoal = unmerc(chart(np.array([[9200 + x / 1.6, 5150 + y / 1.6] for x, y in SHOAL], float))).round(4).tolist()
    S = V.Sea(BOX, land, shallow=[shoal], cell_nm=1.0, keep_off_nm=3)
    out = []
    for a, b in zip(points, points[1:]):
        w = [a, b] if b in HARBOUR else [list(map(float, c)) for c in S.way(a, b)]
        out += w[1:] if out else w
    return [[round(x, 5), round(y, 5)] for x, y in out], shoal, land


def ocean(points, shp, shoal):
    """A long passage, leg by leg: the straight line where the sea is clear, otherwise the shortest water three miles off the land. Legs inside a harbour are straight."""
    out = [list(points[0])]
    for a, b in zip(points, points[1:]):
        if V.nm([a, b]) < 8:
            out.append(list(b)); continue
        box = (min(a[0], b[0]) - 1.5, min(a[1], b[1]) - 1.5, max(a[0], b[0]) + 1.5, max(a[1], b[1]) + 1.5)
        out += [list(map(float, c)) for c in V.Sea(box, V.shp_rings(shp, box), shallow=[shoal], cell_nm=1.0, keep_off_nm=3).way(a, b)[1:]]
    return [[round(x, 5), round(y, 5)] for x, y in out]


def road():
    seen, ways = set(), []
    for f in ("osm-carriage-road.json", "osm-roads.json", "osm-links.json"):
        for w in osm(f):
            if w["id"] in seen:
                continue
            seen.add(w["id"]); t = w["tags"]; c = [(round(p["lon"], 6), round(p["lat"], 6)) for p in w["geometry"]]
            own = re.search(r"Uni[aã]o.{0,3}(e )?Ind", " ".join(t.get(k, "") for k in ("name", "alt_name", "old_name")), re.I)
            cost = 1.0 if own else {"motorway": 1.6, "motorway_link": 2.5, "residential": 2.6, "trunk": 2.2, "primary": 1.5, "secondary": 1.4, "tertiary": 1.5}.get(t.get("highway"), 2.0)
            if cost in (1.6, 2.5) and max(p[1] for p in c) < -22.236:
                cost = 6          # south of Areal the motorway of today is another line
            ways.append(dict(coords=c, cost=cost, own=bool(own)))
    named, net = L.Net([w for w in ways if w["own"]]), L.Net(ways, join_km=0.03)
    snap = lambda *p: named.nearest(p)[0]
    line = net.through([(-43.1822, -22.5240), (-43.1785, -22.5076), snap(-43.1791, -22.4759), snap(-43.1397, -22.4426), snap(-43.1421, -22.4127), snap(-43.1335, -22.3345), snap(-43.0738, -22.2523), snap(-43.103, -22.232),
                        snap(-43.1172, -22.232), (-43.1553, -22.126), (-43.2087, -22.1168), snap(-43.207, -22.0305), snap(-43.2263, -22.0315), snap(-43.3075, -22.0185), snap(-43.3127, -21.9644), (-43.3181, -21.8692),
                        snap(-43.3181, -21.8620), (-43.3501, -21.761), (-43.3557, -21.7462)])
    own = {frozenset((a, b)) for w in ways if w["own"] for a, b in zip(w["coords"], w["coords"][1:])}
    kept = sum(L.km([a, b]) for a, b in zip(line, line[1:]) if frozenset((tuple(a), tuple(b))) in own)
    return line, kept


def crossings(line, rivers):
    """Where a line crosses each river: [river, kilometres along the line], one for each crossing (a braided bed counted once)."""
    X, out = L.Line(line), []
    side = lambda p, q, r: (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    segs = [((a["lon"], a["lat"]), (b["lon"], b["lat"]), r["tags"]["name"]) for r in rivers for a, b in zip(r["geometry"], r["geometry"][1:])]
    for i, (a, b) in enumerate(zip(line, line[1:])):
        for c, d, n in segs:
            if min(a[0], b[0]) <= max(c[0], d[0]) and max(a[0], b[0]) >= min(c[0], d[0]) and min(a[1], b[1]) <= max(c[1], d[1]) and max(a[1], b[1]) >= min(c[1], d[1]) \
                    and side(a, b, c) * side(a, b, d) < 0 and side(c, d, a) * side(c, d, b) < 0 and not any(n == m and abs(X.cum[i] - k) < 0.5 for m, k in out):
                out.append([n, round(X.cum[i], 2)])
    return out


RAIL = [[-43.2229, -22.9097], [-43.328, -22.8829], [-43.5559, -22.7161], [-43.6532, -22.6446], [-43.6771, -22.5758], [-43.6786, -22.5521], [-43.7361, -22.5318], [-43.8226, -22.4728], [-43.2905, -22.1599], [-43.2063, -22.1142],
        [-43.2073, -22.0287], [-43.3351, -22.0122], [-43.3466, -21.9199], [-43.3181, -21.8692], [-43.3447, -21.7587], [-43.4332, -21.6882], [-43.5053, -21.5953], [-43.5113, -21.5504], [-43.5523, -21.4561], [-43.6438, -21.4407],
        [-43.7467, -21.3183], [-43.7735, -21.2255]]


def rail():
    ways = [dict(coords=[(round(p["lon"], 6), round(p["lat"], 6)) for p in w["geometry"]], cost=1.3 if w["tags"].get("service") else 1.0) for w in osm("osm-railways.json")
            if w["tags"].get("railway") == "rail" and (not w["tags"].get("gauge") or "1600" in w["tags"]["gauge"])]
    return L.Net(ways, join_km=0.03).through(RAIL)


def main():
    H = json.load(open(f"{ROOT}/trail/pedro-ii.json", encoding="utf-8")); m = {x["id"]: x["at"] for x in H["marks"]}
    c = {k: v["c"] if "c" in v else [-V.degrees(v["lon"]), -V.degrees(v["lat"])] if "lat" in v else None for k, v in m.items()}
    out = {}
    out["apa"], shoal, land = sea([c["arsenal"], *HARBOUR, c["bar"], c["cabo-frio"], c["noon2"], c["noon3"], c["noon4"], c["ilheus"], c["contas"], c["morro"]])
    out["apa6"], _, _ = sea([c["morro"], c["anchor6"]])
    with zipfile.ZipFile(f"{D}/ne_10m_land.zip") as z:
        shp = z.read(next(n for n in z.namelist() if n.endswith(".shp")))
    for f in sorted(glob.glob(f"{ROOT}/trail/pedro/journeys/*.txt")):
        for k, way in jornadas.read(open(f, encoding="utf-8").read())["ways"].items():
            out[k] = ocean([c for _, c in way], shp, shoal)
    r, kept = road(); out["out"] = simple(r); out["back"] = out["out"][::-1]
    out["train"] = simple(rail())
    X = crossings(out["out"], osm("osm-rivers.json"))
    json.dump(dict(runs=out, crossings=X, road_named_km=round(kept, 1), shoal=shoal), open(f"{ROOT}/trail/pedro/ways.json", "w", encoding="utf-8"))
    for k, v in out.items():
        print(f"{k}: {len(v)} points, {L.km(v):.1f} km" + (f", {V.nm(v):.1f} sea miles, over land {V.over_land(v, land):.2f}, over the shoals {V.over_land(v, [shoal]):.2f}" if k.startswith("apa") else f", {V.nm(v):.1f} sea miles" if k not in ("out", "back", "train") else ""))
    print("road that still bears the name:", round(kept, 1), "km; crossings:", X)


if __name__ == "__main__":
    main()
