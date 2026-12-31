"""The two old maps that can lie under Dom Pedro II's trail: Laurie's chart of the coast (1861) and the map of Rio, Minas and São Paulo (about 1870).
Each is fitted to today's map by the crossings of its own printed lines of latitude and longitude (trail/pedro/work/*-grid.json), turned into a picture in the
projection of the web map, and cut to the ground of the journeys. How far it is off is not taken from those crossings, but measured at real places found on it (CHECK).

    .venv/Scripts/python.exe -I -X utf8 -B tools/mapas_pedro.py          writes site/public/terrain/pedro-*.jpg and trail/pedro/maps.json
"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2
import numpy as np
from common import ROOT
from georef import TPS, merc, unmerc
from linhas import km

D, W, OUT = f"{ROOT}/trail/pedro/download", f"{ROOT}/trail/pedro/work", f"{ROOT}/site/public/terrain"
MAPS = {
    "laurie-1861": dict(file="coasts-of-brasil-laurie-1861.jpg", grid="laurie-grid.json", box=(-43.9, -23.6, -37.0, -12.5), height=3300, quality=62, year=1861),
    "rio-minas-1870": dict(file="rio-minas-sao-paulo-c1870.jpg", grid="c1870-grid.json", box=(-44.1, -23.15, -42.75, -21.0), height=2500, quality=66, year=1870),
}
# real places found on the picture by eye: [name, lon and lat of today, lon and lat where the map prints it]
CHECK = json.load(open(f"{ROOT}/trail/pedro/map-checks.json", encoding="utf-8")) if os.path.exists(f"{ROOT}/trail/pedro/map-checks.json") else {}


def frame(m):
    """(left, top, kilometres of the projection to a pixel, width, height) of the picture."""
    (x0, y0), (x1, y1) = (merc(np.array([lon]), np.array([lat]))[0] for lon, lat in (m["box"][:2], m["box"][2:]))
    s = (y1 - y0) / m["height"]
    return x0, y1, s, int(round((x1 - x0) / s)), m["height"]


def fit(m):
    g = json.load(open(f"{W}/{m['grid']}", encoding="utf-8"))
    return TPS(merc(*np.array(g["ll"], float).T), np.array(g["px"], float), lam=0.002)


def picture(m):
    x0, y0, s, w, h = frame(m); step = 16          # the fit is worked out at every 16th pixel and read between them
    xs, ys = np.arange(0, w + step, step), np.arange(0, h + step, step)
    q = np.stack(np.meshgrid(x0 + (xs + .5) * s, y0 - (ys + .5) * s), -1).reshape(-1, 2)
    nodes = fit(m)(q).reshape(len(ys), len(xs), 2).astype(np.float32)
    X, Y = np.meshgrid(np.arange(w, dtype=np.float32) / step, np.arange(h, dtype=np.float32) / step)
    at = cv2.remap(nodes, X, Y, cv2.INTER_LINEAR)
    return cv2.remap(cv2.imread(f"{D}/{m['file']}"), at[..., 0], at[..., 1], cv2.INTER_CUBIC, borderValue=(255, 255, 255))


def corners(m):
    a, b, c, d = m["box"]
    return [[a, d], [c, d], [c, b], [a, b]]


def main():
    out = {}
    for name, m in MAPS.items():
        path = f"{OUT}/pedro-{name}.jpg"
        cv2.imwrite(path, picture(m), [cv2.IMWRITE_JPEG_QUALITY, m["quality"], cv2.IMWRITE_JPEG_PROGRESSIVE, 1])
        off = sorted(km([a, b]) for _, a, b in CHECK.get(name, []))
        out[name] = dict(image=f"terrain/pedro-{name}.jpg", corners=corners(m), year=m["year"], places=[c[0] for c in CHECK.get(name, [])], points=len(off),
                         error_km=round(float(np.median(off)), 1) if off else None, error_max_km=round(off[-1], 1) if off else None)
        print(name, frame(m)[3:], round(os.path.getsize(path) / 1e6, 2), "MB", out[name]["points"], "places, off by", out[name]["error_km"], "km, at worst", out[name]["error_max_km"])
    json.dump(out, open(f"{ROOT}/trail/pedro/maps.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
