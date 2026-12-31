"""Railways, for a ruler who took the train. The lines are drawn town to town by this project (railways.txt: name | year of opening | town@lon,lat; ...), so a mile here is a little short.
route(lines, a, b, year) gives the way of least time by the lines open in that year, with the roads to the first station and from the last one left to the caller; None where the road is as quick."""
import heapq, itertools, math
ROAD, RAIL, NEAR = 8.0, 30.0, 45.0          # miles an hour in a carriage with fresh horses and in a royal train, and how far off a station may stand


def miles(a, b): return 69.1 * math.hypot(a[1] - b[1], (a[0] - b[0]) * math.cos(math.radians((a[1] + b[1]) / 2)))


def read(rows):
    out = []
    for l in rows:
        name, year, towns = [x.strip() for x in l.split("|")]; out.append((name, int(year), [(t.partition("@")[0].strip(), tuple(float(v) for v in t.partition("@")[2].split(","))) for t in towns.split(";")]))
    return out


def route(lines, a, b, year):
    at, joins = {}, {}
    for name, opened, towns in lines:
        if opened > year: continue
        at.update(dict(towns))
        for (p, cp), (q, cq) in itertools.pairwise(towns):
            for u, v in ((p, q), (q, p)): joins.setdefault(u, []).append((v, miles(cp, cq), name))
    best, heap, back = {}, [], {}
    for t, c in at.items():
        if (d := miles(a, c)) <= NEAR: heapq.heappush(heap, (1.2 * d / ROAD, t, None, ""))
    end = (1.2 * miles(a, b) / ROAD, None)
    while heap:
        h, t, prev, line = heapq.heappop(heap)
        if t in best: continue
        best[t] = h; back[t] = (prev, line)
        if prev and (d := miles(at[t], b)) <= NEAR: end = min(end, (h + 1.2 * d / ROAD, t), key=lambda e: e[0])
        for v, m, name in joins.get(t, ()):
            if v not in best: heapq.heappush(heap, (h + m / RAIL, v, t, name))
    if not end[1]: return None
    way, used, t = [], [], end[1]
    while t: way.append(t); used.append(back[t][1]); t = back[t][0]
    way.reverse(); used = [u for u in reversed(used) if u]
    return dict(stations=way, coords=[list(at[t]) for t in way], miles=sum(miles(at[p], at[q]) for p, q in itertools.pairwise(way)), lines=list(dict.fromkeys(used)))
