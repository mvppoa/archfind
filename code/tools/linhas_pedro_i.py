"""The ways by sea of Dom Pedro I, written to trail/pedro-i/ways.json for tools/montar_pedro_i.py: through the positions of the record (trail/pedro-i/vida.txt) by the shortest water
that keeps clear of the land, and where the record gives nothing for weeks, along the middle course of the other ships in the same waters and at their usual pace (tools/rotas.py,
trail/pedro-i/passages.json). Every noon between two known days gets the place that this gives, with how far off such a place fell for the ships whose logbooks are known.

    .venv/Scripts/python.exe -I -X utf8 -B tools/linhas_pedro_i.py
"""
import json, os, sys, time, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from datetime import date
import cv2, numpy as np
import linhas as L, rotas as R, vapor as V, vida
from common import ROOT
from linhas_pedro import D, ocean

HERE = f"{ROOT}/trail/pedro-i"


def points(way, marks, P):
    """The points of a way: [(id or None, place, usual days since the point before)], the days None where nothing but an even pace is known. The second value: per waters, what the other ships say."""
    out, said = [], {}
    pace = lambda k: P["pace"][k]["median"]
    after = None          # the pace that holds from the last latitude of the usual course to the next known moment
    for w in way:
        if w[0] == "usual":
            _, k, lats, before, after = w; M, S = R.middle(P[k], lats), R.shares(P[k], lats)
            t = sorted(b[1] - a[1] for p in P[k] if (a := R.crossing(p["track"], lats[0])) and (b := R.crossing(p["track"], lats[-1]))); days = R.quantile(t, .5); miss = R.misses(P[k], lats)
            for i, m in enumerate(M):
                c = [round(m["lon"], 3), m["lat"]]
                out.append((None, c, V.nm([out[-1][1], c]) / pace(before) if not i else (S[i] - S[i - 1]) * days))
            said[k] = dict(ships=len(P[k]), days=round(days, 1), fastest=round(t[0], 1), slowest=round(t[-1], 1), half=round(R.quantile(miss, .5)), nine=round(R.quantile(miss, .9)), noons=len(miss),
                           band=[[round(m["west"], 2), m["lat"]] for m in M] + [[round(m["east"], 2), m["lat"]] for m in reversed(M)], first=str(min(p["start"] for p in P[k]))[:4], last=str(max(p["start"] for p in P[k]))[:4])
        elif w[0] != "pace":
            mid, c = (w[1], marks[w[1]]["c"]) if w[0] == "mark" else (w[1], w[2]) if w[0] == "call" else (None, w[1])
            out.append((mid, c, V.nm([out[-1][1], c]) / pace(after) if after and out else None))
            if w[0] == "mark":
                after = None
    return out, said


def sail(way, marks, P, shp, shoal=((0, 0), (0, .01), (.01, 0))):
    """One way: its line, the km of each known moment, the noons between them and the days worked out for the calls."""
    pts, said = points(way, marks, P); coords = ocean([p[1] for p in pts], shp, [list(c) for c in shoal]); line = L.Line(coords)
    km, last = [], 0.0
    for p in pts:
        k, off = line.locate(p[1], after=last)
        if off > 8:
            raise SystemExit(f"{p} lies {off:.1f} km off its own way")
        km.append(k); last = k
    when = lambda m: date.fromisoformat(m["iso"]).toordinal() + m["u"] / 1440
    known = [i for i, p in enumerate(pts) if p[0] and marks[p[0]]["iso"]]; noons, calls = [], {}
    for a, b in zip(known, known[1:]):
        usual, even = [0.0], all(pts[i][2] is None for i in range(a + 1, b + 1))
        for i in range(a + 1, b + 1):
            usual.append(usual[-1] + (km[i] - km[i - 1] if even else pts[i][2] if pts[i][2] is not None else V.nm([pts[i - 1][1], pts[i][1]]) / P["pace"][next(w[3] for w in way if w[0] == "usual")]["median"]))
        t0, t1 = when(marks[pts[a][0]]), when(marks[pts[b][0]]); k = "even" if even else next(w[1] for w in way if w[0] == "usual")
        for t, x in R.noons(km[a:b + 1], usual, t0, t1):
            noons.append(dict(iso=str(date.fromordinal(int(t))), km=round(x, 2), c=[round(v, 4) for v in line.at(x)], by=k))
        for i in range(a + 1, b):
            if pts[i][0]:
                t = t0 + (t1 - t0) * usual[i - a] / usual[-1]; calls[pts[i][0]] = dict(iso=str(date.fromordinal(int(t))), u=round((t - int(t)) * 1440), km=round(km[i], 2))
        if not even:
            said[k].update(usual_all=round(usual[-1], 1), took=round(t1 - t0, 1))
    return dict(coords=coords, km={p[0]: round(k, 2) for p, k in zip(pts, km) if p[0]}, noons=noons, calls=calls), said


def ashore(coords, shp):
    """Sea miles of a way that lie on land: what is left is the last stretch into a port whose shore is drawn coarsely."""
    q = V.dense(coords, 0.5); rings = [np.array(r, np.float32).reshape(-1, 1, 2) for r in V.shp_rings(shp, (min(c[0] for c in q), min(c[1] for c in q), max(c[0] for c in q), max(c[1] for c in q)))]
    boxes = [(r[:, 0, 0].min(), r[:, 0, 1].min(), r[:, 0, 0].max(), r[:, 0, 1].max()) for r in rings]
    return 0.5 * sum(any(b[0] <= x <= b[2] and b[1] <= y <= b[3] and cv2.pointPolygonTest(r, (float(x), float(y)), False) > 0 for r, b in zip(rings, boxes)) for x, y in q)


def main():
    v = vida.read(open(f"{HERE}/vida.txt", encoding="utf-8").read()); marks = {m["id"]: m for m in v["marks"]}; P = json.load(open(f"{HERE}/passages.json", encoding="utf-8"))
    with zipfile.ZipFile(f"{D}/ne_10m_land.zip") as z:
        shp = z.read(next(n for n in z.namelist() if n.endswith(".shp")))
    shoal = json.load(open(f"{ROOT}/trail/pedro/ways.json", encoding="utf-8"))["shoal"]; runs, waters = {}, {}
    for k, way in v["ways"].items():
        began = time.time()
        runs[k], said = sail(way, marks, P, shp, shoal); waters.update(said)
        print(f"{k}: {V.nm(runs[k]['coords']):.0f} sea miles, {len(runs[k]['noons'])} noons worked out, calls {runs[k]['calls']}, on land {ashore(runs[k]['coords'], shp):.1f}; {time.time() - began:.0f} s", flush=True)
    for k, s in waters.items():
        print(k, {a: b for a, b in s.items() if a != "band"})
    json.dump(dict(runs=runs, waters=waters, pace=P["pace"]), open(f"{HERE}/ways.json", "w", encoding="utf-8"))


if __name__ == "__main__":
    main()
