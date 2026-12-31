"""Days: an earliest and a latest day for every record, the calendars that fit a run of tied records,
and where a person may have been on one day. Days are counted in the old (Julian) calendar, the one of the ninth century.
Pure functions; no files are read here. Tests: tests/test_dias.py
"""
from trilha import MONTHS, miles

WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
YEAR = 366          # a record dated no more loosely than this many days can stand as a guess for a day; a looser one cannot
FAR = 10 ** 9


def day_no(y, m, d):
    """A date of the old calendar as a running count of days."""
    a = (14 - m) // 12; yy = y + 4800 - a; mm = m + 12 * a - 3
    return d + (153 * mm + 2) // 5 + 365 * yy + yy // 4 - 32083


def date_of(n):
    """(year, month, day) of a running day count."""
    c = n + 32082; d = (4 * c + 3) // 1461; e = c - 1461 * d // 4; m = (5 * e + 2) // 153
    return d - 4800 + m // 10, m + 3 - 12 * (m // 10), e - (153 * m + 2) // 5 + 1


def weekday(n):
    return WEEKDAYS[n % 7]


def iso(n):
    return "%04d-%02d-%02d" % date_of(n)


def words(n):
    y, m, d = date_of(n)
    return f"{d} {MONTHS[m - 1]} {y}"


def span(first, last=None):
    """(earliest, latest) day of a date written 0871 or 0871-04-15, or of two such dates."""
    def ends(s):
        p = [int(x) for x in s.split("-")]
        return (day_no(p[0], 1, 1), day_no(p[0], 12, 31)) if len(p) == 1 else (day_no(*p),) * 2
    return ends(first)[0], ends(last or first)[1]


def span_words(lo, hi):
    """A span of days in words: one day, part of a month, a whole year, or from one day to another."""
    (y1, m1, d1), (y2, m2, d2) = date_of(lo), date_of(hi)
    if lo == hi:
        return words(lo)
    if (m1, d1, m2, d2) == (1, 1, 12, 31):
        return f"some day in {y1}" if y1 == y2 else f"some day from {y1} to {y2}"
    if y1 == y2:
        return f"{d1} to {words(hi)}" if m1 == m2 else f"{d1} {MONTHS[m1 - 1]} to {words(hi)}"
    return f"{words(lo)} to {words(hi)}"


def tighten(spans, links):
    """spans: {record: (earliest, latest)}. links: (a, b, least, most), b falls least to most days after a.
    Returns the spans narrowed until every tie holds. Raises ValueError when two dates cannot both hold."""
    s = {k: tuple(v) for k, v in spans.items()}
    changed = True
    while changed:
        changed = False
        for a, b, least, most in links:
            nb = (max(s[b][0], s[a][0] + least), min(s[b][1], s[a][1] + most))
            na = (max(s[a][0], nb[0] - most), min(s[a][1], nb[1] - least))
            if nb[0] > nb[1] or na[0] > na[1]:
                raise ValueError(f"the dates of {a} and {b} cannot both hold with {least} to {most} days between them")
            if (na, nb) != (s[a], s[b]):
                s[a], s[b], changed = na, nb, True
    return s


def _ways(chain):
    """For each record of a run, how many ways the records before it (F) and after it (B) can be dated when it falls on a day."""
    tied = lambda r, gap: r.get("least", 1) <= gap <= r.get("most", FAR)
    F = [{t: 1 for t in range(chain[0]["lo"], chain[0]["hi"] + 1)}]
    for r in chain[1:]:
        F.append({t: n for t in range(r["lo"], r["hi"] + 1) if (n := sum(v for s, v in F[-1].items() if tied(r, t - s)))})
    B = [{t: 1 for t in F[-1]}]
    for r, nxt in zip(chain[-2::-1], chain[:0:-1]):
        B.insert(0, {s: n for s in range(r["lo"], r["hi"] + 1) if (n := sum(v for t, v in B[0].items() if tied(nxt, t - s)))})
    return F, B


def calendars(chain):
    """How many calendars fit a run of records. chain: the records in order of time, each with id, lo, hi; all but the first
    may carry least and most, the days since the record before (at least one day when nothing is said)."""
    return sum(_ways(chain)[0][-1].values())


def shares(chain, day):
    """Where the run puts him on one day: ([(state, calendars)], all calendars), the commonest first. A state is
    ("at", record), ("between", record, next), ("base", record, next) when the text says he stayed at the first until he left
    for the second, ("before", first record) or ("after", last record). A record may carry stay, the nights he remained.
    Two records the text puts on one day are both counted for it, so the counts can add up to more than the total."""
    F, B = _ways(chain)
    out = {}

    def add(key, n):
        if n:
            out[key] = out.get(key, 0) + n

    for i, r in enumerate(chain):
        stay = r.get("stay", 0)
        add(("at", r["id"]), sum(f * B[i].get(t, 0) for t, f in F[i].items() if t <= day <= t + stay))
        if i + 1 < len(chain):
            nxt = chain[i + 1]
            add(("base" if r.get("base") else "between", r["id"], nxt["id"]),
                sum(f * b for s, f in F[i].items() for t, b in B[i + 1].items()
                    if nxt.get("least", 1) <= t - s <= nxt.get("most", FAR) and s + stay < day < t))
    add(("before", chain[0]["id"]), sum(f * B[0].get(t, 0) for t, f in F[0].items() if day < t))
    add(("after", chain[-1]["id"]), sum(f for t, f in F[-1].items() if day > t + chain[-1].get("stay", 0)))
    return sorted(out.items(), key=lambda kv: -kv[1]), sum(F[-1].values())


def _narrow(records):
    return [r for r in records if r.get("c") and r["hi"] - r["lo"] < YEAR]


def guess(day, records, courts):
    """The best guess of the place on a day no run of records covers, by three rules in order:
    a record dated to a span of no more than a year that holds the day; a charter of that year whose court is assumed
    at a royal estate (courts: year, name, c, source); the record nearest in time. Records dated more loosely are not used."""
    narrow = _narrow(records)
    holds = sorted((r["hi"] - r["lo"], i) for i, r in enumerate(narrow) if r["lo"] <= day <= r["hi"])
    if holds:
        r = narrow[holds[0][1]]
        return dict(rule="that year", id=r["id"], name=None, c=r["c"], days_off=0, source=None)
    year = date_of(day)[0]
    court = next((k for k in courts if k["year"] == year), None)
    if court:
        return dict(rule="court", id=None, name=court["name"], c=court["c"], days_off=0, source=court["source"])
    if not narrow:
        return dict(rule="none", id=None, name=None, c=None, days_off=None, source=None)
    off, _, i = min((max(r["lo"] - day, day - r["hi"]), r["lo"], i) for i, r in enumerate(narrow))
    return dict(rule="nearest", id=narrow[i]["id"], name=None, c=narrow[i]["c"], days_off=off, source=None)


def segments(records, courts, first, last):
    """The days from first to last cut into stretches over which nothing changes: the records whose span holds the day (has),
    the record that ends last before it and the one that begins first after it (among those dated to a year or closer),
    and the guess. Each: a, b (first and last day), has, prev, next, guess."""
    narrow, out, key = _narrow(records), [], None
    for day in range(first, last + 1):
        has = [r["id"] for r in records if r["lo"] <= day <= r["hi"]]
        before = max(((r["hi"], -(r["hi"] - r["lo"]), r["id"]) for r in narrow if r["hi"] < day), default=None)
        after = min(((r["lo"], r["hi"] - r["lo"], r["id"]) for r in narrow if r["lo"] > day), default=None)
        g = guess(day, records, courts)
        k = (tuple(has), before and before[2], after and after[2], g["rule"], g["id"], g["name"])
        if k != key:
            out.append(dict(a=day, b=day, has=has, prev=k[1], next=k[2], guess=g)); key = k
        else:
            out[-1]["b"] = day
    return out


def leave_one_out(records, courts):
    """Hide each record dated to a year or closer, guess where he was on the middle day of its span from all the others,
    and measure from the guess to the place the record gives: id, day, rule, guess, days_off, miles."""
    out = []
    for r in _narrow(records):
        day = (r["lo"] + r["hi"]) // 2
        g = guess(day, [x for x in records if x is not r], courts)
        if g["c"]:
            out.append(dict(id=r["id"], day=day, rule=g["rule"], guess=g["id"] or g["name"], days_off=g["days_off"], miles=round(miles([g["c"], r["c"]]), 1)))
    return out


def median(xs):
    s = sorted(xs); n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2
