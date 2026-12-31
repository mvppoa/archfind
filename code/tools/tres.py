"""The same text in English, Portuguese and French: what the builders of the two emperors' trails share (tools/montar_pedro.py, tools/montar_pedro_i.py)."""
from datetime import date, timedelta

LANGS = ("en", "pt", "fr")
MONTHS = {"en": "January February March April May June July August September October November December".split(),
          "pt": "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split(),
          "fr": "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()}


def pick(x, l):
    """The same thing in one language: every {en, pt, fr} in it becomes its text."""
    if isinstance(x, dict):
        return x[l] if set(x) == set(LANGS) else {k: pick(v, l) for k, v in x.items()}
    return [pick(v, l) for v in x] if isinstance(x, list) else x


def each(f):
    """{en, pt, fr} of a function of the language."""
    return {l: f(l) for l in LANGS}


def day(iso):
    y, m, d = map(int, iso.split("-"))
    return {"en": f"{d} {MONTHS['en'][m - 1]} {y}", "pt": f"{d}{'º' if d == 1 else ''} de {MONTHS['pt'][m - 1]} de {y}", "fr": f"{d}{'er' if d == 1 else ''} {MONTHS['fr'][m - 1]} {y}"}


def span(minutes):
    h, m = divmod(int(round(minutes)), 60)
    return f"{h} h {m:02d} min" if h else f"{m} min"


def number(x, l, n=1):
    s = f"{x:.{n}f}"
    return s if l == "en" else s.replace(".", ",")


def segments(stops, born, died):
    """Every day of a life once: the days of a stop, and the stretches between them. stops: [{iso, id}] in their order."""
    d, days, out, at, prev = date.fromisoformat, {}, [], born, None
    for s in stops:
        days.setdefault(s["iso"], []).append(s["id"])
    seq = sorted(days)
    add = lambda a, b, has, nxt: out.append(dict(a=a, b=b, has=has, prev=prev, next=nxt, guess={"rule": "none"}))
    for i, iso in enumerate(seq):
        if at < iso:
            add(at, str(d(iso) - timedelta(1)), [], days[iso][0])
        add(iso, iso, days[iso], days[seq[i + 1]][0] if i + 1 < len(seq) else None)
        prev, at = days[iso][-1], str(d(iso) + timedelta(1))
    if at <= died:
        add(at, died, [], None)
    return out


def gaps(rows, born, died, l):
    """The years of a life without a record of a known day, as spans."""
    have, out = {int(r["d"][:4]) for r in rows if not r.get("soft")}, []
    for y in range(int(born[:4]), int(died[:4]) + 1):
        if y not in have:
            if out and out[-1][1] == y - 1:
                out[-1][1] = y
            else:
                out.append([y, y])
    return ", ".join(str(a) if a == b else f"{a} {dict(en='to', pt='a', fr='à')[l]} {b}" for a, b in out)


def count(n, l):
    return f"{n:,}".replace(",", dict(en=",", pt=".", fr=" ")[l])
