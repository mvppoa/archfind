"""Old measures and old hours, for setting a crossing of one age beside a crossing of another.
A text of the Roman age gives a length in miles of a thousand paces or in stadia, and a time in watches of the night and
hours of the day, which were a quarter of the night and a twelfth of the day whatever the season. Nothing here knows a
person, a haven or a ship; the length of the Roman mile is given by the caller, since it is an assumption and lives in
trail/sea.json. Tests: tests/test_eras.py
"""
import re

M_PER_NM, M_PER_MILE = 1852.0, 1609.344


def to_nm(n, unit, units):
    """Sea miles in a length that a text gives in its own measure."""
    if unit == "sea miles":
        return n
    if unit == "miles":
        return n * M_PER_MILE / M_PER_NM
    if unit == "roman miles":
        return n * units["roman_mile_m"] / M_PER_NM
    if unit == "stadia":
        return n / units["stadia_per_roman_mile"] * units["roman_mile_m"] / M_PER_NM
    raise ValueError(f"unknown measure {unit!r}")


def clock(mark, sun):
    """A mark of time in a text as hours after sunset, (earliest, latest), on a day when the sun is up for `sun` hours.
    Marks: sunset, midnight, sunrise, midday, morning (sunrise to midday), 'watch 1' to 'watch 4' (or 'watch 2 start' for its first moment), 'hour 1' to 'hour 12'."""
    night = 24.0 - sun
    fixed = {"sunset": (0.0, 0.0), "midnight": (night / 2, night / 2), "sunrise": (night, night), "midday": (night + sun / 2, night + sun / 2),
             "morning": (night, night + sun / 2)}
    if mark in fixed:
        return fixed[mark]
    m = re.fullmatch(r"(watch|hour) (\d+)( start)?", mark)
    if not m or (m.group(1) == "hour" and m.group(3)):
        raise ValueError(f"unknown mark of time {mark!r}")
    kind, k = m.group(1), int(m.group(2))
    if kind == "watch":
        if not 1 <= k <= 4:
            raise ValueError("the night has four watches")
        return ((k - 1) * night / 4, (k - 1 if m.group(3) else k) * night / 4)
    if not 1 <= k <= 12:
        raise ValueError("the day has twelve hours")
    return (night + (k - 1) * sun / 12, night + k * sun / 12)


def at_sea(start, end, sun):
    """(least, most) hours between two marks of time of one night and the day after it."""
    a, b = clock(start, sun), clock(end, sun)
    if b[1] <= a[0]:
        raise ValueError(f"{end!r} does not come after {start!r}")
    return (max(0.0, b[0] - a[1]), b[1] - a[0])


def knots(sea_miles, hours):
    """(slowest, fastest) pace that makes so many sea miles in a span of hours; the fastest is None when the span starts at nothing."""
    least, most = hours
    if most <= 0:
        raise ValueError("no pace can be reckoned from no time at all")
    return (round(sea_miles / most, 1), round(sea_miles / least, 1) if least > 0 else None)


def _n(x):
    return f"{x:.1f}".rstrip("0").rstrip(".")


def hours_words(hours):
    a, b = round(hours[0]), round(hours[1])
    if b == 0:
        return "under an hour"
    if a == 0:
        return f"up to {b} hour{'s' if b != 1 else ''}"
    return f"about {a} hour{'s' if a != 1 else ''}" if a == b else f"{a} to {b} hours"


def knots_words(k):
    one = lambda n: f"{n} knot{'s' if n != '1' else ''}"
    if k[1] is None:
        return f"{one(_n(k[0]))} or more"
    a, b = _n(k[0]), _n(k[1])
    return f"about {one(a)}" if a == b else f"{a} to {b} knots"


def against(said_nm, drawn_nm, slack=0.2):
    """How a text's length stands to the way drawn: ('agrees' | 'shorter' | 'longer', the text's share of the way drawn).
    The share is judged as it is and only then rounded for telling, so 79.5 of 100 does not pass as four fifths."""
    if drawn_nm <= 0:
        raise ValueError("a way of no length cannot be set against a text")
    share = said_nm / drawn_nm
    return ("agrees" if abs(share - 1) <= slack + 1e-9 else "shorter" if share < 1 else "longer", round(share, 2))
