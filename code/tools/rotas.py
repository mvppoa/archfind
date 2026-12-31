"""The usual way of sailing ships between two waters, read from the daily positions of old logbooks (CLIWOC 2.1, 1750 to 1854): the middle course, its breadth, the usual pace,
and how far off a ship falls when she is placed by the way and the pace of the others. Pure functions; tests: tests/test_rotas.py
A noon is (ship, day number, latitude, longitude); a box is (west, south, east, north); a track is [(day number, latitude, longitude)].
"""
from datetime import date
import vapor as V

HOLE, LEAP = 6, 5.0          # days without a position, degrees a day: beyond either it is another voyage, or a slip of the pen


def quantile(v, q):
    v = sorted(v); k = (len(v) - 1) * q; i = int(k)
    return v[i] + (v[min(i + 1, len(v) - 1)] - v[i]) * (k - i)


def inside(p, box):
    return box[0] <= p[2] <= box[2] and box[1] <= p[1] <= box[3]


def voyages(noons):
    """The noons of each ship cut into runs without a hole or a leap."""
    by = {}
    for s, d, la, lo in noons:
        by.setdefault(s, {}).setdefault(d, (d, la, lo))
    for s, days in by.items():
        run = []
        for d in sorted(days):
            p = days[d]
            if run and (d - run[-1][0] > HOLE or max(abs(p[1] - run[-1][1]), abs(p[2] - run[-1][2])) > LEAP * (d - run[-1][0]) + 0.5):
                yield s, run; run = []
            run.append(p)
        yield s, run


def passages(noons, start, end, months, most):
    """[{ship, track}]: from the last noon in the first waters to the first noon in the second, begun in one of the months and not longer than so many days."""
    out = []
    for s, run in voyages(noons):
        i = 0
        while (b := next((j for j in range(i, len(run)) if inside(run[j], end) and any(inside(p, start) for p in run[i:j])), None)) is not None:
            a = max(j for j in range(i, b) if inside(run[j], start))
            if run[b][0] - run[a][0] <= most and date.fromordinal(run[a][0]).month in months:
                out.append(dict(ship=s, track=run[a:b + 1]))
            i = b + 1
    return sorted(out, key=lambda p: (p["track"][0][0], p["ship"]))


def apart(P, nm=100):
    """The passages without those that sailed in company: a ship within so many sea miles of one kept, on every noon they share (five at least), says nothing new."""
    kept = []
    for p in P:
        at = {d: [lo, la] for d, la, lo in p["track"]}
        def together(k):
            both = [V.nm([at[d], [lo, la]]) for d, la, lo in k["track"] if d in at]
            return len(both) >= 5 and max(both) <= nm
        if not any(together(k) for k in kept):
            kept.append(p)
    return kept


def crossing(track, lat):
    """(longitude, day with its fraction) where a track last crosses a latitude, or None."""
    out = None
    for a, b in zip(track, track[1:]):
        if min(a[1], b[1]) <= lat <= max(a[1], b[1]) and a[1] != b[1]:
            f = (lat - a[1]) / (b[1] - a[1]); out = (a[2] + (b[2] - a[2]) * f, a[0] + (b[0] - a[0]) * f)
    return out


def middle(P, lats):
    """At each latitude the longitude half of the ships passed east of, and the two between which eight in ten passed: [{lat, lon, west, east, n}]."""
    out = []
    for la in lats:
        v = [x[0] for p in P if (x := crossing(p["track"], la))]
        out.append(dict(lat=la, lon=quantile(v, .5), west=quantile(v, .1), east=quantile(v, .9), n=len(v)))
    return out


def shares(P, lats):
    """The share of the time from the first latitude to the last that has usually gone by at each: the middle of the ships that crossed them all."""
    rows = []
    for p in P:
        t = [crossing(p["track"], la) for la in lats]
        if all(t) and t[-1][1] > t[0][1]:
            rows.append([(x[1] - t[0][1]) / (t[-1][1] - t[0][1]) for x in t])
    return [quantile([r[i] for r in rows], .5) for i in range(len(lats))]


def placed(M, S, f):
    """Where the usual way and pace put a ship after a share f of her time: (longitude, latitude)."""
    i = max(0, min(len(S) - 2, next((k for k in range(len(S) - 1) if S[k + 1] >= f), len(S) - 2)))
    g = (f - S[i]) / (S[i + 1] - S[i]) if S[i + 1] > S[i] else 0
    return [M[i]["lon"] + (M[i + 1]["lon"] - M[i]["lon"]) * g, M[i]["lat"] + (M[i + 1]["lat"] - M[i]["lat"]) * g]


def misses(P, lats):
    """Sea miles between each noon of each ship and the place given her by the others, from nothing but the days she crossed the first latitude and the last."""
    out = []
    for i, p in enumerate(P):
        a, b = crossing(p["track"], lats[0]), crossing(p["track"], lats[-1])
        if not a or not b or b[1] <= a[1]:
            continue
        rest = P[:i] + P[i + 1:]; M, S = middle(rest, lats), shares(rest, lats)
        out += [V.nm([placed(M, S, (d - a[1]) / (b[1] - a[1])), [lo, la]]) for d, la, lo in p["track"] if a[1] < d < b[1]]
    return out


def noons(km, usual, t0, t1):
    """The noons strictly between two known moments of a voyage: [(day with its fraction, km along the way)]. km: of each point of the way; usual: the days that ships usually
    needed up to each. The usual days are stretched, or drawn together, to the time she took."""
    f, out = (t1 - t0) / (usual[-1] - usual[0]), []
    t = int(t0) + 0.5 + (int(t0) + 0.5 <= t0)
    while t < t1:
        u = usual[0] + (t - t0) / f; i = max(0, next(k for k in range(len(usual)) if usual[k] >= u or k == len(usual) - 1) - 1)
        g = (u - usual[i]) / (usual[i + 1] - usual[i]) if usual[i + 1] > usual[i] else 0
        out.append((t, km[i] + (km[i + 1] - km[i]) * g)); t += 1
    return out
