"""The calendar of a life made with this kit: the old (Julian) one or that of today, and years before Christ.
A life before Christ is kept `shift` years later in its files (a multiple of 28, so that leap years and days of the week stay right), as on Liu Bang's trail; the page takes the shift off again.
In the hand files a year before Christ is written with a b: b331-10-01 is 1 October 331 BC. Days are counted as tools/dias.py counts them."""
import os, re, sys
_TOOLS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "tools")
if _TOOLS not in sys.path: sys.path.insert(0, _TOOLS)
import dias
from trilha import MONTHS


class Tempo:
    def __init__(self, shift=0, gregorian=False):
        if shift % 28: raise ValueError("the shift must be a multiple of 28")
        self.shift, self.gregorian = shift, gregorian

    def no(self, y, m, d):
        if not self.gregorian: return dias.day_no(y, m, d)
        a = (14 - m) // 12; yy = y + 4800 - a; return d + (153 * (m + 12 * a - 3) + 2) // 5 + 365 * yy + yy // 4 - yy // 100 + yy // 400 - 32045

    def date_of(self, n):
        if not self.gregorian: return dias.date_of(n)
        a = n + 32044; h = (4 * a + 3) // 146097; c = a - 146097 * h // 4; d = (4 * c + 3) // 1461; e = c - 1461 * d // 4; m = (5 * e + 2) // 153
        return 100 * h + d - 4800 + m // 10, m + 3 - 12 * (m // 10), e - (153 * m + 2) // 5 + 1

    def span(self, a, b=None):
        """First and last day of a date of the hand files: a day, a month or a year, or from one to another."""
        def ends(x):
            y, *rest = x.split("-"); y = (1 - int(y[1:]) if y[0] == "b" else int(y)) + self.shift; rest = [int(v) for v in rest]
            if not rest: return self.no(y, 1, 1), self.no(y, 12, 31)
            if len(rest) == 1: return self.no(y, rest[0], 1), self.no(y + rest[0] // 12, rest[0] % 12 + 1, 1) - 1
            return (self.no(y, *rest),) * 2
        return ends(a)[0], ends(b or a)[1]

    def iso(self, n): return "%04d-%02d-%02d" % self.date_of(n)

    def named(self, y):
        """A year as it is told: 331 BC, AD 14, 1470."""
        if not self.shift: return str(y)
        v = y - self.shift; return f"AD {v}" if v > 0 else f"{1 - v} BC"

    def year(self, n): return self.named(self.date_of(n)[0])

    def words(self, lo, hi):
        (y1, m1, d1), (y2, m2, d2) = self.date_of(lo), self.date_of(hi); Y = self.named; one = lambda y, m, d: f"{d} {MONTHS[m - 1]} {Y(y)}"
        if lo == hi: return one(y1, m1, d1)
        if (m1, d1, m2, d2) == (1, 1, 12, 31): return f"some day in {Y(y1)}" if y1 == y2 else f"some day from {Y(y1)} to {Y(y2)}" if not self.shift else f"some day from {Y(y1).replace(' BC', '') if Y(y1).endswith('BC') and Y(y2).endswith('BC') else Y(y1)} to {Y(y2)}"
        if y1 == y2: return f"{d1} to {one(y2, m2, d2)}" if m1 == m2 else f"{d1} {MONTHS[m1 - 1]} to {one(y2, m2, d2)}"
        return f"{one(y1, m1, d1)} to {one(y2, m2, d2)}"
