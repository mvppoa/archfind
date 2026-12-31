"""A crossing: a journey that goes by land to a haven, over the water to another haven, and on by land.
Which two havens were used is seldom recorded, so every pair is tried and the quickest is taken, with its rivals named.
Nothing here knows about a person, a sea or a ship: the caller gives the days by land and the hours at sea.
Wind, tide and the wait for either are not in the reckoning. Tests: tests/test_travessia.py
"""
from mar import hours_text
from viagem import days_text


def ranked(havens_a, havens_b, land_a, land_b, sea):
    """Every pair of havens with a way through it, quickest first: a, b, land_a (days to the first haven), sea (hours over
    the water), land_b (days on from the second) and days, the whole time with the hours at sea counted as parts of a day.
    land_a(haven), land_b(haven) and sea(haven, haven) give None where there is no way."""
    out = []
    for a in havens_a:
        da = land_a(a)
        if da is None:
            continue
        for b in havens_b:
            h, db = sea(a, b), land_b(b)
            if h is None or db is None:
                continue
            out.append(dict(a=a, b=b, land_a=da, sea=h, land_b=db, days=da + h / 24 + db))
    if not out:
        raise ValueError(f"no crossing can be made by any of the havens {', '.join(havens_a)} and {', '.join(havens_b)}")
    return sorted(out, key=lambda r: r["days"])


def rivals(rows, share=0.1):
    """The pairs that take no more than `share` longer than the quickest: with one of these the choice is not settled."""
    return [r for r in rows[1:] if r["days"] <= rows[0]["days"] * (1 + share) + 1e-9]


def time_text(land_a, sea, land_b):
    """The time of a crossing in words: the days by land before, the hours at sea, the days by land after."""
    land = lambda d: f"{days_text(d)} by land" if d > 0 else ""
    return ", ".join(x for x in (land(land_a), f"{hours_text(sea)} at sea", land(land_b)) if x)


def line(parts):
    """One line through the parts of a journey, each with coords. The point where two parts meet is not repeated."""
    out = []
    for p in parts:
        for c in p["coords"]:
            if not out or list(out[-1]) != list(c):
                out.append(list(c))
    return out
