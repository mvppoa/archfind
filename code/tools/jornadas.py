"""Reads the hand file of one journey of Dom Pedro II (trail/pedro/journeys/*.txt): plain lines, one thing each, three languages side by side with | between them.

    group ID || title || note                      the journey, as a group of stops
    source ID VOLUME NUMBER || title               a volume of the diary
    person ID || name || other names || role
    run ID MODE [ship] || name                     a way without a break; what follows belongs to it. ship: hours by the ship's own clock
    @ DAY HOUR ID KIND ... pPAGE [leave= ran= togo= nohour est]      a moment; HOUR is --:-- when none is written
       KIND: place LON LAT | near LON LAT | abeam LON LAT | pos LAT LON MERIDIAN | lat LAT | togo LAT NM LON LAT W|E | pace
    q / tr / pl / nt / db                          its words, their translation (en | fr), the place, a note, a doubt
    port NAME                                      the port that the miles to go (togo=) are counted to, from here on
    via LON LAT                                    a point the way goes through before the next moment
    S [title]                                      a stop at the moment above; w what, l limits, y KIND text, yq words || translation || page, late
    P PERSON with|named || what || words || translation || page      a person seen at that stop

Nothing is guessed: a line that cannot be read stops the build and is named. Tests: tests/test_jornadas.py
"""
import re, shlex
from datetime import date
import oceano, vapor as V

LANGS = ("en", "pt", "fr")
KIND = {"place": "place", "near": "near", "abeam": "abeam", "pos": "position", "lat": "latitude", "togo": "togo", "pace": "pace"}
PORTS = {          # where the miles to go were counted to, and its name
    "sao-vicente": ([-25.0, 16.89], dict(en="São Vicente", pt="São Vicente", fr="São Vicente")),
    "lisbon": ([-9.32, 38.66], dict(en="Lisbon", pt="Lisboa", fr="Lisbonne")),
    "dakar": ([-17.42, 14.67], dict(en="Dakar", pt="Dakar", fr="Dakar")),
    "fernando": ([-32.42, -3.85], dict(en="Fernando de Noronha", pt="Fernando de Noronha", fr="Fernando de Noronha")),
    "palmas": ([-15.41, 28.15], dict(en="Las Palmas", pt="Las Palmas", fr="Las Palmas")),
    "tenerife": ([-16.24, 28.46], dict(en="Tenerife", pt="Tenerife", fr="Ténérife"))}
DIARY = "https://museuimperial.museus.gov.br/wp-content/uploads/2020/09/"


def three(s):
    p = [x.strip() for x in s.split(" | ")]
    if len(p) != 3 or not all(p):
        raise ValueError("three languages are needed")
    return dict(zip(LANGS, p))


def two(s):
    p = [x.strip() for x in s.split(" | ")]
    if len(p) != 2 or not all(p):
        raise ValueError("an English and a French translation are needed")
    return {"en": p[0], "fr": p[1]}


def cut(s):
    return [x.strip() for x in s.split("||")]


def signed(text):
    """21º20’15”S as signed degrees, east and north positive."""
    m = re.fullmatch(r"(.+?)([NSEWO])", text)
    if not m:
        raise ValueError(f"no N, S, E or W: {text}")
    return V.degrees(m[1]) * (-1 if m[2] in "SWO" else 1)


def degrees_words(c):
    """A position as the pages print it, to the minute, in three languages."""
    def one(v, plus, minus):
        m = round(abs(v) * 60); return f"{m // 60}°{m % 60:02d}' {plus if v >= 0 else minus}"
    lat = one(c[1], "N", "S")
    return {"en": f"{lat} {one(c[0], 'E', 'W')}", "pt": f"{lat} {one(c[0], 'L', 'O')}", "fr": f"{lat} {one(c[0], 'E', 'O')}"}


def source(vol, number, title):
    of = {"en": "typed transcription, Museu Imperial, Petrópolis (PDF)", "pt": "transcrição datilografada, Museu Imperial, Petrópolis (PDF)", "fr": "transcription dactylographiée, Museu Imperial, Petrópolis (PDF)"}
    return dict(short={"en": f"Diary, vol. {number}", "pt": f"Diário, vol. {number}", "fr": f"Journal, vol. {number}"}, title=f"Diário do Imperador D. Pedro II, volume {number}: {title}", imprint=of,
                kind={"en": "his own diary, written on the way", "pt": "o próprio diário dele, escrito em viagem", "fr": "son propre journal, écrit en route"}, url=f"{DIARY}{vol}.pdf", edition="", text=vol)


def moment(words, run, src):
    """One line that begins with @, and the point it gives to the way (None when the place has to be worked out)."""
    iso, h, mid, kind, *rest = shlex.split(words.replace("’", "\\’").replace("”", "\\”").replace("'", "\\'"))
    date.fromisoformat(iso)
    if not re.fullmatch(r"\d\d:\d\d|--:--", h) or kind not in KIND:
        raise ValueError(f"not an hour or not a kind of place: {h} {kind}")
    args = [x for x in rest if not re.fullmatch(r"p\d+|\w+=.*|nohour|est", x)]
    opt = dict(x.split("=", 1) for x in rest if "=" in x); page = [int(x[1:]) for x in rest if re.fullmatch(r"p\d+", x)]
    if len(page) != 1:
        raise ValueError("one page is needed")
    m = dict(id=mid, iso=iso, h=None if h == "--:--" else h, at=None, by=KIND[kind], src=src, page=page[0])
    if run:
        m.update(run=run["id"], **({"clock": "ship"} if run["ship"] else {}))
    c = None
    if kind in ("place", "near", "abeam"):
        c = [float(x) for x in args]
        if len(c) != 2:
            raise ValueError("a longitude and a latitude are needed")
    elif kind == "pos":
        lat, lon, mer = args; c = [round(V.west_of_greenwich(-signed(lon), mer), 5), round(signed(lat), 5)]
        m.update(meridian=mer, place={l: f"{ {'en': 'At sea', 'pt': 'No mar', 'fr': 'En mer'}[l] }, {t}" for l, t in degrees_words(c).items()})
    elif kind == "togo":
        lat, nm, x, y, side = args; c = [round(v, 5) for v in oceano.by_distance(signed(lat), [float(x), float(y)], float(nm), side)]
    m["at"] = {"c": c} if c else {"latitude": signed(args[0])} if kind == "lat" else {"pace": True}
    if "nohour" in rest:
        m.update(nohour=True, by="nohour")
    if "est" in rest:
        m["by"] = "reckoned"
    if (m["h"] is None) != ("nohour" in rest):
        raise ValueError("a moment without an hour is marked nohour, and only that one")
    for k, name, f in ("leave", "leave", str), ("ran", "ran", int), ("run", "ran", int), ("togo", "togo", int):
        if k in opt:
            m[name] = f(opt[k])
    return m, c


def read(text):
    j = dict(group=None, sources={}, people=[], runs=[], marks=[], stops=[], ways={}); src = run = m = stop = port = None; who = {}; asked = []
    for n, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key, _, rest = line.partition(" "); rest = rest.strip()
        try:
            if key == "group":
                gid, title, note = cut(rest); j["group"] = dict(id=gid, title=three(title), note=three(note))
            elif key == "source":
                head, title = cut(rest); sid, vol, number = head.split(); j["sources"][sid] = source(vol, number, title); src = sid
            elif key == "person":
                pid, name, also, role = cut(rest); who[pid] = dict(id=pid, name=three(name) if " | " in name else name, also=[x.strip() for x in also.split(",") if x.strip()], role=three(role), seen=[]); j["people"].append(who[pid])
            elif key == "run":
                head, name = cut(rest); rid, mode, *ship = head.split(); run = dict(id=rid, mode=mode, leg=rid, name=three(name), ship=ship == ["ship"]); j["runs"].append(run); j["ways"][rid] = []
            elif key == "port":
                if rest not in PORTS:
                    raise ValueError("no such port")
                port = rest
            elif key == "ashore":
                run = None
            elif key == "@":
                m, c = moment(rest, run, src); stop = None
                if "togo" in m:
                    if not port:
                        raise ValueError("miles to go, and no port named")
                    m["port"] = port
                j["marks"].append(m); asked.append((n, m))
                if run and c:
                    j["ways"][run["id"]].append([m["id"], c])
            elif key == "via":
                j["ways"][run["id"]].append([None, [float(x) for x in rest.split()]])
            elif key == "q":
                m["q"] = rest
            elif key == "tr":
                m["tr"] = two(rest)
            elif key in ("pl", "nt", "db"):
                m[{"pl": "place", "nt": "note", "db": "doubt"}[key]] = three(rest)
            elif key == "S":
                stop = dict(id=m["id"], group=j["group"]["id"], iso=m["iso"], mark=m["id"], title=three(rest) if rest else None, what=None, limits=None, why={}, q=[], late=False); j["stops"].append(stop)
            elif key == "w":
                stop["what"] = three(rest)
            elif key == "l":
                stop["limits"] = three(rest)
            elif key == "late":
                stop["late"] = True
            elif key == "y":
                kind, _, t = rest.partition(" "); stop["why"][kind] = dict(t=three(t.lstrip("| ")), q=[]); last = stop["why"][kind]
            elif key == "yq":
                q, tr, page = cut(rest); last["q"].append([q, src, int(page), two(tr)])
            elif key == "P":
                head, what, q, tr, page = cut(rest); pid, kind = head.split(); who[pid]["seen"].append([stop["id"], kind, three(what), q, src, int(page), two(tr)])
            else:
                raise ValueError(f"no such line: {key}")
        except (ValueError, TypeError, KeyError) as e:
            raise ValueError(f"line {n}: {e}: {line[:120]}") from None
    for n, m in asked:
        if not m.get("q") or not m.get("tr") or not m.get("place"):
            raise ValueError(f"line {n}: no words, no translation or no place for {m['id']}")
    mark = {m["id"]: m for m in j["marks"]}
    for s in j["stops"]:
        s["q"] = [[mark[s["mark"]][k] for k in ("q", "src", "page", "tr")]]
    return j


def between(a, b):
    """How long lies between two days, as three languages say it."""
    n = (date.fromisoformat(b) - date.fromisoformat(a)).days; months = round(n / 30.44); years = n / 365.25
    if n < 60:
        return {"en": f"{n} day{'s' * (n > 1)}", "pt": f"{n} dia{'s' * (n > 1)}", "fr": f"{n} jour{'s' * (n > 1)}"}
    if months < 36:
        return {"en": f"{months} months", "pt": f"{months} meses", "fr": f"{months} mois"}
    y = round(years); near = years < y - 0.04
    return {"en": f"{'nearly ' * near}{y} years", "pt": f"{'quase ' * near}{y} anos", "fr": f"{'près de ' * near}{y} ans"}
