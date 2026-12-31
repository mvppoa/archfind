"""An ocean crossing told by its noon positions: from which meridian the longitudes count, what the ship ran from noon to noon, and how far off a noon falls
when it is hidden and worked out again from the noons on each side. Pure functions; no file is read here. Tests: tests/test_oceano.py
"""
import vapor as V


def meridian(noons, port, clear=2.0):
    """Which meridian agrees with the miles still to go: noons are (latitude, longitude west as written, miles to the port).
    {meridian, off: {name: mean miles missed}}; the meridian is None unless the best misses by less than half of what the next one does."""
    off = {m: sum(abs(V.nm([[V.west_of_greenwich(lon, m), lat], port]) - togo) for lat, lon, togo in noons) / len(noons) for m in V.MERIDIANS}
    best, other = sorted(off, key=off.get)[:2]
    return dict(meridian=best if off[best] * clear < off[other] else None, off=off)


def elapsed(t_a, t_b, lon_a, lon_b):
    """Minutes that went by between two hours read on clocks set by the sun of each place."""
    return t_b - t_a - V.sun_minutes(lon_a, lon_b)


def at_latitude(way, lat, after_km=0.0):
    """Kilometres along a way to where it first reaches a latitude, looking only beyond after_km."""
    k = 0.0
    for a, b in zip(way, way[1:]):
        d = V.km([a, b])
        if min(a[1], b[1]) <= lat <= max(a[1], b[1]) and a[1] != b[1]:
            at = k + d * (lat - a[1]) / (b[1] - a[1])
            if at >= after_km:
                return at
        k += d
    raise ValueError(f"the way does not reach latitude {lat}")


def by_distance(lat, port, miles, side):
    """The point of a latitude that lies so many sea miles from a port, to the west or to the east of it."""
    if V.nm([[port[0], lat], port]) > miles:
        raise ValueError(f"latitude {lat} lies more than {miles} sea miles from the port")
    lo, hi = 0.0, 60.0
    for _ in range(50):
        d = (lo + hi) / 2
        lo, hi = (d, hi) if V.nm([[port[0] - d, lat], port]) < miles else (lo, d)
    return [port[0] - lo if side == "W" else port[0] + lo, lat]


def runs(noons):
    """[{id, measured, written}] in sea miles, for each noon that gives the day's run and follows the noon of the day before in the list."""
    return [dict(id=b["id"], measured=V.nm([a["c"], b["c"]]), written=b["run"]) for a, b in zip(noons, noons[1:]) if b.get("run")]


def hide_noons(noons):
    """[{id, nm}]: each noon but the first and the last hidden in turn and put again on the line between its neighbours, at an even pace; nm is how far off it falls."""
    out = []
    for a, x, b in zip(noons, noons[1:], noons[2:]):
        f = (x["t"] - a["t"]) / (b["t"] - a["t"])
        out.append(dict(id=x["id"], nm=V.nm([[p + (q - p) * f for p, q in zip(a["c"], b["c"])], x["c"]])))
    return out
