"""Words and figures that more than one page tells, kept in one place so that the pages cannot tell them differently:
a label in the middle of a sentence, the gap between two records, the hours between two marks of time in a text,
the pace those hours need over a way drawn, and the note on a straight approach to a marker.
Nothing here knows a person or a haven. Tests: tests/test_passagem.py
"""
import dias, eras, mar

MARK = {"sunset": "sunset", "midnight": "midnight", "sunrise": "daybreak", "midday": "midday", "morning": "the morning", "watch 2 start": "the start of the second watch"}
_ORD = ["first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "tenth", "eleventh", "twelfth"]
MARK.update({f"watch {i + 1}": f"the {_ORD[i]} watch of the night" for i in range(4)})
MARK.update({f"hour {i + 1}": f"the {_ORD[i]} hour of the day" for i in range(12)})
_n = lambda x: f"{x:.1f}".rstrip("0").rstrip(".")


def mid(label):
    """A label as it stands in the middle of a sentence: "The mouth of the Dive" loses its capital, a name keeps it."""
    return label[0].lower() + label[1:] if label.startswith("The ") else label


def gap_words(most, close):
    """The days that can lie between two records, in words. Up to `close` days it is a limit, told to the day.
    Beyond that it is told in round months or years, and so as "about": a rounded figure is not a limit."""
    if most <= close:
        return f"at most {most} day{'s' if most != 1 else ''}"
    if most < 550:
        n = round(most / 30.4)
        return f"about {n} month{'s' if n != 1 else ''}"
    return f"about {round(most / 365.25)} years"


def mark_words(mark):
    """A mark of time in words, or None when it is not one the reckoning knows."""
    return MARK.get(mark)


def told_hours(tm):
    """What a text's two marks of time come to: sun (the hours the sun is up, from the day of the old calendar or the day
    of the year given) and hours [least, most], each to one decimal, which is how they are told and reckoned with."""
    if tm.get("date"):
        y, m, d = map(int, tm["date"].split("-"))
        sun = mar.daylight(tm["lat"], dias.day_no(y, m, d))
    else:
        sun = mar.sun_hours(tm["lat"], tm["sun_day"])
    lo, hi = eras.at_sea(tm["start"], tm["end"], sun)
    return dict(sun=round(sun, 1), hours=[round(lo, 1), round(hi, 1)])


def pace(sea_miles, hours):
    """[slowest, fastest] knots that make so many sea miles in the hours as they are told; no fastest when the least is nothing."""
    return list(eras.knots(sea_miles, hours))


def middle(knots):
    """The middle of a span of knots, or None when it has no upper end."""
    return None if knots[1] is None else round((knots[0] + knots[1]) / 2, 2)


def mean_pace(spans):
    """One pace from several spans of knots: the mean of their middles, to the nearest half knot."""
    mids = [middle(k) for k in spans]
    if not mids or None in mids:
        raise ValueError("no mean pace: there is no span of knots, or one of them has no upper end")
    return round(sum(mids) / len(mids) * 2) / 2


def hours_told(hours):
    lo, hi = hours
    one = lambda x: f"{_n(x)} hour{'s' if x != 1 else ''}"
    if lo <= 0:
        return f"up to {one(hi)}"
    return f"about {one(lo)}" if lo == hi else f"{_n(lo)} to {_n(hi)} hours"


def span_words(tm, told):
    """"From sunset to the third hour of the day is 14.1 to 15.1 hours when the sun is up for 11.9 hours" (no full stop)."""
    return (f"From {MARK.get(tm['start'], tm['start'])} to {MARK.get(tm['end'], tm['end'])} is {hours_told(told['hours'])} "
            f"when the sun is up for {_n(told['sun'])} hours")


def approach_note(sea_miles, label, least=4.0):
    """The note on a long straight approach from a marker to open water, or nothing when it is short."""
    if sea_miles < least:
        return ""
    return f"The {_n(round(sea_miles, 1))} sea miles nearest the marker of {mid(label)} are a straight line to open water, not a way worked out."
