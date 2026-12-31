"""The months of the Far East between about 1200 and 1700, worked out from the moon and the sun: which day of our calendar a day of a Chinese or Korean month is.
A month begins on the day of the new moon at Peking (7 h 46 min ahead of Greenwich); the eleventh month holds the winter solstice; a month in which the sun enters no new sign is a leap month.
The sun's signs are counted as the calendar offices of the Yuan and Ming did, in equal parts of the year from solstice to solstice. New moons are found by the short series of J. Meeus, good to a few minutes, so a day can be off by one when a new moon fell near midnight.
Usage: python trail/kit/lua.py 1597-9-16 [more]      a leap month is written 1593-11L-3. Prints the day in the calendar of today and in the old one."""
import functools, math, os, sys
_TOOLS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "tools")
if _TOOLS not in sys.path: sys.path.insert(0, _TOOLS)
import dias
import tempo
EAST = 7.76 / 24; G = tempo.Tempo(gregorian=True)
sin = lambda d: math.sin(math.radians(d))


def _later(jd):
    """How far the even time of the heavens runs ahead of the clock, in days (F. R. Stephenson's figures, about 1000 to 1700)."""
    t = ((jd - 2451545) / 365.25 + 2000 - 1820) / 100; return (-20 + 32 * t * t) / 86400


@functools.lru_cache(None)
def new_moon(k):
    """The day (count of days, local) on which new moon number k falls; number 0 is that of 6 January 2000."""
    T = k / 1236.85; j = 2451550.09766 + 29.530588861 * k + 0.00015437 * T * T; E = 1 - 0.002516 * T
    M, m, F, O = 2.5534 + 29.1053567 * k, 201.5643 + 385.81693528 * k + 0.0107582 * T * T, 160.7108 + 390.67050284 * k - 0.0016118 * T * T, 124.7746 - 1.56375588 * k + 0.0020672 * T * T
    j += -0.4072 * sin(m) + 0.17241 * E * sin(M) + 0.01608 * sin(2 * m) + 0.01039 * sin(2 * F) + 0.00739 * E * sin(m - M) - 0.00514 * E * sin(m + M) + 0.00208 * E * E * sin(2 * M) - 0.00111 * sin(m - 2 * F) - 0.00057 * sin(m + 2 * F) + 0.00056 * E * sin(2 * m + M) - 0.00042 * sin(3 * m) + 0.00042 * E * sin(M + 2 * F) + 0.00038 * E * sin(M - 2 * F) - 0.00024 * E * sin(2 * m - M) - 0.00017 * sin(O)
    return math.floor(j - _later(j) + EAST + 0.5)


@functools.lru_cache(None)
def solstice(y):
    """The moment of the winter solstice of a year, local, in days (J. Meeus)."""
    t = (y - 2000) / 1000; return 2451900.05952 + 365242.74049 * t - 0.06223 * t * t - 0.00823 * t ** 3 + 0.00032 * t ** 4 - _later(2451545 + 365.2425 * (y - 2000)) + EAST + 0.5


@functools.lru_cache(None)
def months(y):
    """{(month, leap): first day} from the eleventh month of the year before to the tenth of this one."""
    a, b = solstice(y - 1), solstice(y); k = round((a - 2451550) / 29.530588861) + 1
    while new_moon(k) > math.floor(a): k -= 1
    end = round((b - 2451550) / 29.530588861) + 1
    while new_moon(end) > math.floor(b): end -= 1
    sign = lambda d: math.floor(12 * (d - a) / (b - a) + 1e-9); out, n, had = {}, 11, end - k == 12
    for i in range(k, end):
        lo, hi = new_moon(i), new_moon(i + 1); holds = any(lo <= math.floor(a + (b - a) * s / 12) < hi for s in range(13))
        if not holds and not had and i > k: out[(n - 1) or 12, True] = lo; had = True; continue
        out[n, False] = lo; n = n % 12 + 1
    return out


def first(y, m, leap=False):
    M = months(y + 1) if m >= 11 else months(y); return M[m, leap]


def leap(y):
    """The month of a year that is doubled, or None."""
    return next((m for m, l in months(y) if l and m < 11), None) or next((m for m, l in months(y + 1) if l and m >= 11), None)


def day(text):
    y, m, d = text.split("-"); return first(int(y), int(m.rstrip("L")), m.endswith("L")) + int(d) - 1


def gregorian(text): return G.iso(day(text))
def julian(text): return dias.iso(day(text))


if __name__ == "__main__":
    for t in sys.argv[1:]: print(t, "=", gregorian(t), "(today's calendar),", julian(t), "(old calendar)")
