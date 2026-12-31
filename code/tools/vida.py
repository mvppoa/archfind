"""Reads the hand file of a life told by its stops (trail/pedro-i/vida.txt): plain lines, one thing each, three languages side by side with | between them.

    source ID LANGUAGE GRADE || url || title || short || imprint || what it is      GRADE: A his own words, B another record of the time, C a later work
    group ID || title || note                      a part of his life; what follows belongs to it
    run ID MODE || name                            a way without a break; the moments that follow lie on it, until: ashore
    @ DAY HOUR ID LON LAT SITE [worked]            a moment. HOUR is -- when only the day is known: it then stands at noon. SITE: place, near, position, course. - - for LON LAT: the place is worked out from the day
    pl place | n note | d doubt                    of the moment
    via LON LAT                                    a point the way goes through before the next moment
    usual WATERS LAT LAT ... || BEFORE AFTER       here the way and the pace are those usual in these waters (tools/rotas.py); BEFORE and AFTER name the paces used up to the first latitude and from the last
    call ID LON LAT SITE                           a place she called at on a day that is not recorded; pl, n and q follow
    S title / w what / l what it does not show     a stop at the moment above
    person ID || name || other names || role
    P PERSON with|named || what || SOURCE [PAGE] || words || translations       a person at that stop, or named in its source
    q SOURCE [PAGE] || words || translations       words of a source, and the two other languages in the order English, Portuguese, French
    ref SOURCE || what it says                     a later work told in other words, where its own are not ours to print

Nothing is guessed: a line that cannot be read stops the build and is named. Tests: tests/test_vida.py
"""
import re
from datetime import date
from tres import LANGS

SITES = ("place", "near", "position", "course")


def three(s):
    p = [x.strip() for x in s.split(" | ")]
    if len(p) != 3 or not all(p):
        raise ValueError("three languages are needed")
    return dict(zip(LANGS, p))


def cut(s, n):
    p = [x.strip() for x in s.split("||")]
    if len(p) != n:
        raise ValueError(f"{n} parts are needed")
    return p


def moment(rest, run):
    iso, h, mid, lon, lat, site, *more = rest.split()
    date.fromisoformat(iso)
    if not re.fullmatch(r"\d\d:\d\d|--", h) or site not in SITES + ("known",) or set(more) - {"worked"}:
        raise ValueError("not an hour, or not a kind of place")
    m = dict(id=mid, iso=iso, u=720 if h == "--" else int(h[:2]) * 60 + int(h[3:]), said="" if h == "--" else h, level="worked" if more else "day" if h == "--" else "written", c=None if lon == lat == "-" else [float(lon), float(lat)], site="place" if site == "known" else site)
    return dict(m, run=run["id"]) if run else m


def read(text):
    v = dict(sources={}, people=[], groups=[], runs=[], marks=[], stops=[], ways={}); run = m = stop = None; who = {}

    def words(head, q, tr):
        """The words of a source with the two other languages."""
        sid, _, page = head.partition(" "); lang = v["sources"][sid]["lang"]; two = [x.strip() for x in tr.split(" | ")]
        if len(two) != 2 or not all(two):
            raise ValueError("the two other languages are needed")
        return dict(q=q, src=sid, page=page, tr=dict(zip([x for x in LANGS if x != lang], two)))

    for n, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key, _, rest = line.partition(" "); rest = rest.strip()
        try:
            if key == "source":
                head, url, title, short, imprint, kind = cut(rest, 6); sid, lang, grade = head.split()
                if lang not in LANGS or grade not in "ABC":
                    raise ValueError("no such language or grade")
                v["sources"][sid] = dict(short=three(short), title=title, imprint=three(imprint), kind=three(kind), url=url, edition="", lang=lang, grade=grade)
            elif key == "group":
                gid, title, note = cut(rest, 3); v["groups"].append(dict(id=gid, title=three(title), note=three(note)))
            elif key == "run":
                head, name = cut(rest, 2); rid, mode = head.split(); run = dict(id=rid, mode=mode, name=three(name)); v["runs"].append(run); v["ways"][rid] = []
            elif key == "ashore":
                run = None
            elif key == "@":
                m, stop = moment(rest, run), None; v["marks"].append(m)
                if run:
                    v["ways"][run["id"]].append(("mark" if m["c"] else "pace", m["id"]))
            elif key == "call":
                cid, lon, lat, site = rest.split(); c = [float(lon), float(lat)]; m, stop = dict(id=cid, iso=None, u=None, said="", level="worked", c=c, site=site, run=run["id"]), None
                v["marks"].append(m); v["ways"][run["id"]].append(("call", cid, c))
            elif key == "person":
                pid, name, also, role = cut(rest, 4); who[pid] = dict(id=pid, name=name, also=[x.strip() for x in also.split(",") if x.strip()], role=three(role), seen=[]); v["people"].append(who[pid])
            elif key == "P":
                head, what, src, q, tr = cut(rest, 5); pid, kind = head.split()
                if kind not in ("with", "named"):
                    raise ValueError("with or named")
                who[pid]["seen"].append(dict(stop=stop["id"], kind=kind, what=three(what), quotes=[words(src, q, tr)]))
            elif key in ("pl", "n", "d"):
                m[{"pl": "place", "n": "note", "d": "doubt"}[key]] = three(rest)
            elif key == "via":
                lon, lat = map(float, rest.split()); v["ways"][run["id"]].append(("via", [lon, lat]))
            elif key == "usual":
                head, pace = cut(rest, 2); waters, *lats = head.split(); a, b = pace.split(); v["ways"][run["id"]].append(("usual", waters, [float(x) for x in lats], a, b))
            elif key == "S":
                stop = dict(id=m["id"], group=v["groups"][-1]["id"], iso=m["iso"], title=three(rest), quotes=[], refs=[]); v["stops"].append(stop)
            elif key in ("w", "l"):
                stop[{"w": "what", "l": "limits"}[key]] = three(rest)
            elif key == "q":
                (stop or m).setdefault("quotes", []).append(words(*cut(rest, 3)))
            elif key == "ref":
                sid, t = cut(rest, 2); v["sources"][sid]; stop["refs"].append(dict(src=sid, t=three(t)))
            else:
                raise ValueError(f"no such line: {key}")
        except (ValueError, TypeError, KeyError, IndexError) as e:
            raise ValueError(f"line {n}: {e!r}: {line[:120]}") from None
    for m in v["marks"]:
        if "place" not in m:
            raise ValueError(f"{m['id']} has no place in words")
    for s in v["stops"]:
        used = [v["sources"][x["src"]]["grade"] for x in s["quotes"] + s["refs"]]
        if not used or not s.get("what") or not s.get("limits"):
            raise ValueError(f"{s['id']}: a stop needs a text, its limits and a source")
        s["grade"] = min(used)
    days = [m["iso"] for m in v["marks"] if m["iso"]]
    if days != sorted(days):
        raise ValueError("the moments are not in the order of the days: " + next(b for a, b in zip(days, days[1:]) if b < a))
    return v
