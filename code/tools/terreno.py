"""A trial of the laser survey of the ground: lay a path over the terrain between places and measure it.

Usage: python -I -X utf8 tools/terreno.py
Reads:  ground heights from the Environment Agency's LIDAR Composite DTM (1 m survey, asked for at about 10 m),
        kept in trail/terrain/ after the first run; gazetteer/GB-places.txt
Writes: trail/terrain/trial.json (the paths and every figure and setting used) and a picture of each stretch in trail/work/
"""
import datetime, json, math, os, sys
import numpy as np

R, E2 = 6378137.0, 0.00669437999014
MOVES = [(dr, dc) for dr in (-2, -1, 0, 1, 2) for dc in (-2, -1, 0, 1, 2) if (dr, dc) != (0, 0) and max(abs(dr), abs(dc)) < 2 or {abs(dr), abs(dc)} == {1, 2}]


def tobler_hours(dist_m, rise_m):
    """Hours a walker takes over a step: Waldo Tobler's hiking function (1993), 6 km/h times exp(-3.5 |slope + 0.05|)."""
    return dist_m / 1000 / (6 * np.exp(-3.5 * np.abs(rise_m / dist_m + 0.05)))


def wet_mask(height, below):
    """Ground lower than the given level, and ground the survey has no reading for (open water returns none)."""
    return np.isnan(height) | (np.nan_to_num(height, nan=below) < below)


def _between(dr, dc):
    """The cells a step passes besides its two ends, and whether it must pass through them all or may pass by either."""
    if abs(dr) == 2:
        return [(dr // 2, 0), (dr // 2, dc)], "all"
    if abs(dc) == 2:
        return [(0, dc // 2), (dr, dc // 2)], "all"
    if dr and dc:
        return [(dr, 0), (0, dc)], "either"
    return [], "all"


def _shift(a, rs, cs, dr, dc):
    return a[rs.start + dr:rs.stop + dr, cs.start + dc:cs.stop + dc]


def _step(h, slow, cell, rs, cs, dr, dc):
    """Hours for the step (dr, dc) from every cell in the slices, and the slowing applied to it."""
    cy, cx = cell if isinstance(cell, (tuple, list)) else (cell, cell)
    dist = math.hypot(dr * cy, dc * cx)
    mids, rule = _between(dr, dc)
    a, b = h[rs, cs], _shift(h, rs, cs, dr, dc)
    f = np.maximum(slow[rs, cs], _shift(slow, rs, cs, dr, dc))
    flat = lambda x: np.where(np.isnan(x), 0.0, x)  # no reading: no slope
    if rule == "all" and mids:  # a long step: climb to the ground it passes over, then down
        m = _nanmean([_shift(h, rs, cs, *m) for m in mids])
        hours = tobler_hours(dist / 2, flat(m - a)) + tobler_hours(dist / 2, flat(b - m))
        for m in mids:
            f = np.maximum(f, _shift(slow, rs, cs, *m))
    else:
        hours = tobler_hours(dist, flat(b - a))
        if mids:  # a slanting step slips between two cells: it is slowed only if both are slow
            f = np.maximum(f, np.minimum(*[_shift(slow, rs, cs, *m) for m in mids]))
    return hours * f, f, dist


def _nanmean(arrays):
    s = np.stack(arrays)
    n = (~np.isnan(s)).sum(axis=0)
    return np.where(n > 0, np.nansum(s, axis=0) / np.maximum(n, 1), np.nan)


def terrain_path(height, cell, start, goal, wet=None, wet_slow=10.0):
    """The quickest way on foot over the ground from one cell to another.
    height: metres, one value per cell, nan where the survey has no reading.
    cell: metres across one cell, or a pair (north to south, west to east) when the cells are not square.
    wet: cells that count as wet; time on them is multiplied by wet_slow. They slow a traveller, they do not stop one.
    Steps go to the 8 neighbours and the 8 knight's moves, so a straight line at any angle is measured at most 3% long."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import dijkstra
    h = np.asarray(height, float)
    rows, cols = h.shape
    start, goal = tuple(map(int, start)), tuple(map(int, goal))
    if start == goal:
        return dict(cells=[start], metres=0, hours=0.0, wet_metres=0)
    slow = np.where(wet, float(wet_slow), 1.0) if wet is not None else np.ones(h.shape)
    idx = np.arange(rows * cols).reshape(rows, cols)
    src, dst, w = [], [], []
    for dr, dc in MOVES:
        rs, cs = slice(max(0, -dr), rows - max(0, dr)), slice(max(0, -dc), cols - max(0, dc))
        if rs.stop <= rs.start or cs.stop <= cs.start:
            continue
        hours, _, _ = _step(h, slow, cell, rs, cs, dr, dc)
        src.append(idx[rs, cs].ravel()); dst.append(_shift(idx, rs, cs, dr, dc).ravel()); w.append(hours.ravel())
    g = coo_matrix((np.concatenate(w), (np.concatenate(src), np.concatenate(dst))), shape=(rows * cols, rows * cols)).tocsr()
    s, e = int(idx[start]), int(idx[goal])
    d, pred = dijkstra(g, directed=True, indices=s, return_predecessors=True)
    if not np.isfinite(d[e]):
        return None
    cells = [e]
    while cells[-1] != s:
        cells.append(int(pred[cells[-1]]))
    cells = [divmod(i, cols) for i in reversed(cells)]
    metres = wet_m = 0.0
    for (r0, c0), (r1, c1) in zip(cells, cells[1:]):
        _, f, dist = _step(h, slow, cell, slice(r0, r0 + 1), slice(c0, c0 + 1), r1 - r0, c1 - c0)
        metres += dist
        wet_m += dist if f[0, 0] > 1 else 0
    return dict(cells=cells, metres=metres, hours=float(d[e]), wet_metres=wet_m)


def relief(height, cells, wet=None, exaggerate=4.0):
    """A shaded picture of the ground, lit from the north west, as rows x columns x (red, green, blue, opacity).
    Heights are exaggerated so that gentle country shows. Wet ground is tinted blue; ground with no reading is left clear."""
    h = np.asarray(height, float)
    gone = np.isnan(h)
    d_south, d_east = np.gradient(np.where(gone, 0.0, h) * exaggerate, cells[0], cells[1])
    az, alt = math.radians(315), math.radians(45)
    light = (math.sin(az) * math.cos(alt), math.cos(az) * math.cos(alt), math.sin(alt))  # east, north, up
    lit = (-d_east * light[0] + d_south * light[1] + light[2]) / np.sqrt(d_east ** 2 + d_south ** 2 + 1)
    rgb = np.repeat((np.clip(lit, 0, 1) * 255)[..., None], 3, axis=2)
    if wet is not None:
        rgb[wet] = rgb[wet] * 0.6 + np.array([70, 130, 200]) * 0.4
    return np.dstack([rgb, np.where(gone, 0, 255)]).astype(np.uint8)


class Window:
    """A rectangle of ground held as a grid, north at the top. Kept in Web Mercator metres, the form the survey is asked in."""

    def __init__(self, x0, y0, x1, y1, shape=None):
        self.x0, self.y0, self.x1, self.y1, self.shape = x0, y0, x1, y1, shape
        lat = math.radians(self.lonlat_box()[1] / 2 + self.lonlat_box()[3] / 2)
        q = 1 - E2 * math.sin(lat) ** 2
        # true metres per map metre at the middle of the window, north to south and west to east (WGS84 ellipsoid)
        self.k = (math.cos(lat) * (1 - E2) / q ** 1.5, math.cos(lat) / math.sqrt(q))

    @staticmethod
    def _xy(lon, lat):
        return R * math.radians(lon), R * math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))

    @staticmethod
    def _ll(x, y):
        return math.degrees(x / R), math.degrees(2 * math.atan(math.exp(y / R)) - math.pi / 2)

    @classmethod
    def around(cls, lonlats, margin_m):
        xy = [cls._xy(lon, lat) for lon, lat in lonlats]
        m = margin_m / math.cos(math.radians(sum(lat for _, lat in lonlats) / len(lonlats)))
        return cls(min(x for x, _ in xy) - m, min(y for _, y in xy) - m, max(x for x, _ in xy) + m, max(y for _, y in xy) + m)

    def lonlat_box(self):
        return (*self._ll(self.x0, self.y0), *self._ll(self.x1, self.y1))

    def with_shape(self, shape):
        return Window(self.x0, self.y0, self.x1, self.y1, tuple(shape))

    def grid(self, cell_m):
        return self.with_shape((round((self.y1 - self.y0) * self.k[0] / cell_m), round((self.x1 - self.x0) * self.k[1] / cell_m)))

    @classmethod
    def of_image(cls, placing, shape):
        """The window a height image really covers, from the placing written inside it (its 4 x 4 'model transformation'),
        which is not always the window that was asked for."""
        sx, kx, _, tx, ky, sy, _, ty = placing[:8]
        if abs(kx) > 1e-9 or abs(ky) > 1e-9 or sx <= 0 or sy >= 0:
            raise ValueError(f"the image is turned or flipped on the map, which this tool does not handle: {placing[:8]}")
        return cls(tx, ty + sy * shape[0], tx + sx * shape[1], ty, tuple(shape))

    @property
    def cells_m(self):
        """True metres across one cell: (north to south, west to east)."""
        return ((self.y1 - self.y0) / self.shape[0] * self.k[0], (self.x1 - self.x0) / self.shape[1] * self.k[1])

    def cell(self, lon, lat):
        x, y = self._xy(lon, lat)
        return (min(self.shape[0] - 1, max(0, int((self.y1 - y) / (self.y1 - self.y0) * self.shape[0]))),
                min(self.shape[1] - 1, max(0, int((x - self.x0) / (self.x1 - self.x0) * self.shape[1]))))

    def lonlat(self, row, col):
        return self._ll(self.x0 + (col + 0.5) * (self.x1 - self.x0) / self.shape[1], self.y1 - (row + 0.5) * (self.y1 - self.y0) / self.shape[0])


# ---- the trial ------------------------------------------------------------------------------------------------
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERVICE = "https://environment.data.gov.uk/spatialdata/lidar-composite-digital-terrain-model-dtm-1m/wcs"
COVERAGE = "13787b9a-26a4-4775-8523-806d13af58fc__Lidar_Composite_Elevation_DTM_1m"
SOURCE = dict(name="LIDAR Composite Digital Terrain Model, 1 m", by="Environment Agency", licence="Open Government Licence v3.0",
              credit="© Environment Agency copyright and/or database right. All rights reserved.", page="https://environment.data.gov.uk/dataset/13787b9a-26a4-4775-8523-806d13af58fc")
WET_BELOW, WET_SLOW, MARGIN, MILE = 3.0, 10.0, 2500, 1609.344
# Each stretch: the places to pass in order (GeoNames ids), and what the printed survey says of it, if anything.
TRIALS = [
    dict(id="stour", title="Manningtree to Capel St Mary, across the Stour", places=[2643107, 2653845], printed_miles=None, check=12261993,
         why="No strip of 1675 covers this stretch. The Ipswich strip only marks a turning 'to Catawad Bridg'. On the trail it was a straight line."),
    dict(id="control", title="Manningtree to Colchester by Lawford and Ardleigh", places=[2643107, 2644791, 2657168, 2652618], printed_miles=9.0,
         why="A stretch the survey of 1675 did measure, to see how near a path laid by the ground alone comes to the printed miles."),
]


DETAILS = [dict(id="stour-detail", title="The crossing at Cattawade, closer", box=(1.038, 51.942, 1.074, 51.963), factor=0.5)]


def ground(name, window, factor=0.1):
    """Heights for the window, from the folder if already fetched, else from the survey's service. Returns (heights, window with its grid)."""
    from PIL import Image
    tif, meta = f"{ROOT}/trail/terrain/{name}.tif", f"{ROOT}/trail/terrain/{name}.json"
    box = [round(v, 1) for v in (window.x0, window.y0, window.x1, window.y1)]
    if not (os.path.exists(tif) and os.path.exists(meta) and json.load(open(meta))["box"] == box and json.load(open(meta)).get("factor", 0.1) == factor):
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from common import get
        crs = "http://www.opengis.net/def/crs/EPSG/0/3857"
        url = (f"{SERVICE}?service=WCS&version=2.0.1&request=GetCoverage&coverageId={COVERAGE}&format=image/tiff&subsettingCrs={crs}&outputCrs={crs}"
               f"&subset=X({box[0]},{box[2]})&subset=Y({box[1]},{box[3]})&scaleFactor={factor}")
        print(f"  asking the survey for {name} ...", flush=True)
        data = get(url, gap=2, tries=3, timeout=600)
        if data[:2] not in (b"II", b"MM"):
            raise SystemExit(f"ERROR: the survey did not send an image for {name}: {data[:300]!r}")
        open(tif, "wb").write(data)
        json.dump(dict(box=box, factor=factor, url=url, fetched=datetime.date.today().isoformat(), bytes=len(data)), open(meta, "w"), indent=1)
    im = Image.open(tif)
    if 34264 not in im.tag_v2:
        raise SystemExit(f"ERROR: {tif} does not say where it lies on the map, so it cannot be used")
    h = np.array(im, dtype=float)
    h[h < -1000] = np.nan  # the service marks 'no reading' with a huge negative number
    return h, Window.of_image(im.tag_v2[34264], h.shape), json.load(open(meta))


def picture(path, h, cells, wet, cells_list=(), marks=()):
    """The shaded ground as a picture file; with paths and place marks drawn on it when given (for checking by eye)."""
    from PIL import Image, ImageDraw
    im = Image.fromarray(relief(h, cells, wet))
    d = ImageDraw.Draw(im)
    for path_cells, col in cells_list:
        d.line([(c, r) for r, c in path_cells], fill=col, width=3)
    for (r, c), label in marks:
        d.ellipse([c - 6, r - 6, c + 6, r + 6], outline=(0, 0, 0, 255), width=3)
        d.text((c + 9, r - 6), label, fill=(0, 0, 0, 255))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.save(path)


def corners(w):
    lon0, lat0, lon1, lat1 = (round(v, 6) for v in w.lonlat_box())
    return [[lon0, lat1], [lon1, lat1], [lon1, lat0], [lon0, lat0]]


def main():
    need = {g for t in TRIALS for g in t["places"] + [t.get("check", 0)]}
    place = {}
    for l in open(f"{ROOT}/gazetteer/GB-places.txt", encoding="utf-8"):
        c = l.split("\t", 6)
        if int(c[0]) in need:
            place[int(c[0])] = (c[1], float(c[5]), float(c[4]))
    hav = lambda a, b: 2 * 6371008.8 * math.asin(math.sqrt(math.sin(math.radians(b[1] - a[1]) / 2) ** 2 + math.cos(math.radians(a[1])) * math.cos(math.radians(b[1])) * math.sin(math.radians(b[0] - a[0]) / 2) ** 2))
    out = dict(source=SOURCE, method=dict(cell_m=None, wet_below_m=WET_BELOW, wet_slow=WET_SLOW, speed="Tobler's hiking function (1993)", moves=16), trials=[])
    for t in TRIALS:
        pts = [place[g] for g in t["places"]]
        h, w, meta = ground(t["id"], Window.around([(lo, la) for _, lo, la in pts], MARGIN))
        wet = wet_mask(h, WET_BELOW)
        out["method"]["cell_m"] = [round(v, 1) for v in w.cells_m]
        print(f"\n{t['title']}: grid {h.shape[1]} x {h.shape[0]} cells of {w.cells_m[0]:.1f} m by {w.cells_m[1]:.1f} m, heights {np.nanmin(h):.1f} to {np.nanmax(h):.1f} m, no reading in {np.isnan(h).mean():.1%}, wet {wet.mean():.1%}")
        cells_of = [w.cell(lo, la) for _, lo, la in pts]
        straight = sum(hav(a[1:], b[1:]) for a, b in zip(pts, pts[1:]))
        runs, chk = {}, place.get(t.get("check"))
        for label, below, slow in [("main", WET_BELOW, WET_SLOW), ("wet level 2 m", 2.0, WET_SLOW), ("wet level 4 m", 4.0, WET_SLOW), ("wet 5 times slower", WET_BELOW, 5.0), ("wet 30 times slower", WET_BELOW, 30.0), ("wet ground ignored", None, 1.0)]:
            wm = wet_mask(h, below) if below is not None else None
            legs = [terrain_path(h, w.cells_m, a, b, wet=wm, wet_slow=slow) for a, b in zip(cells_of, cells_of[1:])]
            cells = [c for i, p in enumerate(legs) for c in p["cells"][(1 if i else 0):]]
            wetc = [c for c in cells if wm is not None and wm[c]]
            cross = w.lonlat(*wetc[len(wetc) // 2]) if wetc else None
            near = round(min(hav(w.lonlat(*c), chk[1:]) for c in cells)) if chk else None  # how near the path passes to the place it is checked against
            runs[label] = dict(metres=sum(p["metres"] for p in legs), hours=sum(p["hours"] for p in legs), wet_metres=sum(p["wet_metres"] for p in legs), cells=cells, cross=cross,
                               legs=[round(p["metres"] / MILE, 2) for p in legs], near=near)
            print(f"  {label:22} {runs[label]['metres'] / MILE:5.2f} miles, {runs[label]['wet_metres']:5.0f} m of it wet, crossing near {cross and tuple(round(v, 4) for v in cross)}  legs {runs[label]['legs']}" + (f"  passes {near} m from {chk[0]}" if chk else ""))
        m = runs["main"]
        print(f"  straight between the places {straight / MILE:.2f} miles; printed {t['printed_miles']}")
        picture(f"{ROOT}/trail/work/terrain-{t['id']}.png", h, w.cells_m, wet, [(runs["wet ground ignored"]["cells"], (90, 90, 90, 255)), (m["cells"], (200, 40, 20, 255))], [(c, p[0]) for c, p in zip(cells_of, pts)])
        picture(f"{ROOT}/site/public/terrain/{t['id']}.png", h, w.cells_m, wet)
        thin = m["cells"][::3] + [m["cells"][-1]]
        out["trials"].append(dict(id=t["id"], title=t["title"], why=t["why"], places=[p[0] for p in pts], printed_miles=t["printed_miles"], straight_miles=round(straight / MILE, 2),
                                  path_miles=round(m["metres"] / MILE, 2), walking_hours=round(m["hours"], 1), wet_metres=round(m["wet_metres"]), leg_miles=m["legs"],
                                  crossing=m["cross"] and [round(m["cross"][0], 5), round(m["cross"][1], 5)], fetched=meta["fetched"], box=[round(v, 5) for v in w.lonlat_box()],
                                  image=f"terrain/{t['id']}.png", corners=corners(w), cells_m=[round(v, 1) for v in w.cells_m],
                                  coords=[[round(v, 5) for v in w.lonlat(r, c)] for r, c in thin],
                                  check=chk and dict(place=chk[0], gid=t["check"], c=[chk[1], chk[2]], path_passes_m=m["near"]),
                                  other_settings={k: dict(miles=round(v["metres"] / MILE, 2), wet_metres=round(v["wet_metres"]), crossing=v["cross"] and [round(v["cross"][0], 5), round(v["cross"][1], 5)], path_passes_m=v["near"]) for k, v in runs.items() if k != "main"}))
    for d in DETAILS:  # a closer picture, for the eye only
        lon0, lat0, lon1, lat1 = d["box"]
        h, w, meta = ground(d["id"], Window(*Window._xy(lon0, lat0), *Window._xy(lon1, lat1)), factor=d["factor"])
        picture(f"{ROOT}/site/public/terrain/{d['id']}.png", h, w.cells_m, wet_mask(h, WET_BELOW), )
        print(f"\n{d['title']}: {h.shape[1]} x {h.shape[0]} cells of {w.cells_m[0]:.1f} m by {w.cells_m[1]:.1f} m")
        out.setdefault("details", []).append(dict(id=d["id"], title=d["title"], image=f"terrain/{d['id']}.png", corners=corners(w), cells_m=[round(v, 1) for v in w.cells_m], fetched=meta["fetched"]))
    json.dump(out, open(f"{ROOT}/trail/terrain/trial.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\nWROTE trail/terrain/trial.json")


if __name__ == "__main__":
    main()
