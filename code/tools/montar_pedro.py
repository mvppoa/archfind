"""Builds the trail of Dom Pedro II for the site: his journeys by sea, by carriage and by railway, hour by hour from his own diary, in English, Portuguese and French.

Reads the two hand files (trail/pedro-ii.json: sources, stations and written moments; trail/pedro-ii-paradas.json: texts, stops, people), the files of the ocean
crossings (trail/pedro/journeys/, read by tools/jornadas.py), the lines drawn by tools/linhas_pedro.py and the old maps of tools/mapas_pedro.py. Every quotation is looked for word for word on its page of the saved diary, and every stretch of
railway must have been open on the day: otherwise nothing is written. The recorded hours are hidden in turn to measure how far a worked-out hour falls.

    .venv/Scripts/python.exe -I -X utf8 -B tools/montar_pedro.py          then: python -m unittest tests.test_pedro
"""
import csv, glob, io, json, os, re, sys
from datetime import date
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jornadas as J, linhas as L, montagem, montar_achados, montar_dias_pedro as DP, montar_pessoas, oceano as O, vapor as V
from common import ROOT
from tres import LANGS, count, day, each, gaps, number, pick, segments, span
from trilha import quote_in

SITE = f"{ROOT}/site/public"
BORN, DIED = "1825-12-02", "1891-12-05"


def read(path):
    return json.load(open(f"{ROOT}/{path}", encoding="utf-8"))


H, P, W, M = read("trail/pedro-ii.json"), read("trail/pedro-ii-paradas.json"), read("trail/pedro/ways.json"), read("trail/pedro/maps.json")
TXT = P["text"]
VOYAGES = [J.read(open(f, encoding="utf-8").read()) for f in sorted(glob.glob(f"{ROOT}/trail/pedro/journeys/*.txt"))]


def merge():
    """The journeys kept as plain text join those of the two hand files, everything in the order of the days."""
    who = {p["id"]: p for p in P["people"]}
    for j in VOYAGES:
        H["sources"] = {**j["sources"], **H["sources"]}; H["runs"] += j["runs"]; H["marks"] += j["marks"]; P["groups"].append(j["group"]); P["stops"] += j["stops"]
        for p in j["people"]:
            if p["id"] in who:
                who[p["id"]]["seen"] += p["seen"]
            else:
                who[p["id"]] = p; P["people"].append(p)
    H["marks"].sort(key=lambda m: m["iso"]); P["stops"].sort(key=lambda s: s["iso"])          # a stable sort: the order inside a day is that of the files
    first = {}
    for s in P["stops"]:
        first.setdefault(s["group"], s["iso"])
    P["groups"].sort(key=lambda g: first[g["id"]])


merge()
RUN = {r["id"]: r for r in H["runs"]}
LINE = {k: L.Line(v) for k, v in W["runs"].items()}
STATION = {s[0]: s for s in H["stations"]}
MARK = {m["id"]: m for m in H["marks"]}
RIO_TO_BAHIA = V.sun_minutes(-43.1785, -38.5215)          # the clocks of Bahia were ahead of those of Rio by so many minutes


# ---- the words of the diary ----

def pages(vol):
    t = open(f"{ROOT}/documents/dom_pedro_ii/diaries/text/{vol}.txt", encoding="utf-8").read()
    q = re.split(r"^=== PDF page (\d+) ===$", t, flags=re.M)
    return {int(a): b for a, b in zip(q[1::2], q[2::2])}


TEXT = {k: pages(s["text"]) for k, s in H["sources"].items() if "text" in s}


def said(q, src, page, tr, at):
    """A quotation, checked: [words, source, page, translation]."""
    if not quote_in(q, TEXT[src][page]):
        raise SystemExit(f"{at}: these words are not on page {page} of {src}: {q}")
    if set(tr) != {"en", "fr"} or not all(tr.values()):
        raise SystemExit(f"{at}: a translation is missing: {q}")
    return {l: [q, src, f"p. {page}"] + ([tr[l]] if l != "pt" else []) for l in LANGS}


# ---- where and when each moment is ----

ROAD_SCALE = L.Line(W["runs"]["out"]).length and next(k for n, k in W["crossings"] if n == "Rio Paraíba do Sul") / 71.552          # his kilometres to those of the drawing


def spot(m, placed):
    """(kilometres along the way, point) of a moment, from what the record gives. None for a place that has to be worked out from the pace."""
    at, line = m["at"], LINE.get(m.get("run"))
    if "pace" in at:
        return None
    if "latitude" in at:
        k = O.at_latitude(line.coords, at["latitude"], max([p["km"] for p in placed.values() if p["run"] == m["run"]], default=0.0))
        return k, line.at(k)
    if "lat" in at:
        c = [round(V.west_of_greenwich(V.degrees(at["lon"]), at["meridian"]), 5), round(-V.degrees(at["lat"]), 5)]
    elif "station" in at:
        c = next(c for n, c in RAILPOINT.items() if n == at["station"])
    elif "c" in at:
        c = at["c"]
    else:
        k = placed[at["after"]]["km"] + at["nm"] * V.NM if "after" in at else at["road_km"] * ROAD_SCALE if "road_km" in at \
            else min((k for n, k in W["crossings"] if n == at["crossing"]), key=lambda k: abs(k - at["near_km"]))
        return k, line.at(k)
    if not line:
        return None, c
    k, off = line.locate(c, after=max([p["km"] for p in placed.values() if p["run"] == m["run"]], default=0.0))
    if off > {"sea": 30, "road": 1.0, "rail": 1.0}[RUN[m["run"]]["mode"]]:
        raise SystemExit(f"{m['id']} lies {off:.1f} km off the way")
    return k, line.at(k)


def railpoints():
    """The stations named, on the line: by OpenStreetMap where it has them, by the distance of the table where it has not."""
    line, a, b = LINE["train"], STATION["São Cristóvão"], STATION["Barbacena"]
    f = line.length / (b[1] - a[1])
    return {m["at"]["station"]: line.at((STATION[m["at"]["station"]][1] - a[1]) * f) for m in H["marks"] if "station" in m["at"]}


RAILPOINT = railpoints()


def moments():
    """Every moment with its minute by the clock of Rio, its place, and what of the two is worked out."""
    out = {}
    minute = lambda m, h: L.minutes(h) - (RIO_TO_BAHIA if m.get("clock") == "Bahia" else 0)
    for m in H["marks"]:
        o = dict(id=m["id"], iso=m["iso"], run=m.get("run"), u=minute(m, m["h"]) if m.get("h") else None, leave=minute(m, m["leave"]) if m.get("leave") else None, by=m["by"], km=None, c=None)
        s = spot(m, {k: v for k, v in out.items() if v["km"] is not None})
        if s:
            o["km"], o["c"] = s
        out[m["id"]] = o
    for r in RUN:
        ms = [o for o in out.values() if o["run"] == r]; d0 = date.fromisoformat(ms[0]["iso"]).toordinal()
        for o in ms:
            o["day"] = (date.fromisoformat(o["iso"]).toordinal() - d0) * 1440
        firm = [dict(id=o["id"], km=o["km"], t=o["day"] + o["u"], leave=o["day"] + (o["leave"] or o["u"])) for o in ms if o["km"] is not None and o["u"] is not None and not MARK[o["id"]].get("nohour")]
        L.check_order(firm)
        for o in ms:
            if o["km"] is None:          # the hour is known: the place is worked out
                o["km"] = L.km_at(firm, o["day"] + o["u"]); o["c"] = LINE[r].at(o["km"])
            elif o["u"] is None:         # the place is known: the hour is worked out
                a, b = max((f for f in firm if f["km"] <= o["km"]), key=lambda f: f["km"]), min((f for f in firm if f["km"] > o["km"]), key=lambda f: f["km"])
                o["u"] = a["leave"] + (b["t"] - a["leave"]) * (o["km"] - a["km"]) / (b["km"] - a["km"]) - o["day"]
            o["t"] = o["day"] + o["u"]
    return out


AT = moments()
L.must_be_open([s[:3] for s in H["stations"]], STATION["São Cristóvão"][1], STATION["Barbacena"][1], MARK["cristovao"]["iso"])


def tested(run):
    """The hidden hours of a way: the ones he wrote at a place the record fixes, and the two ends."""
    ids = [m["id"] for m in H["marks"] if m.get("run") == run]
    ms = [AT[i] for i in ids if MARK[i].get("test") or i in (ids[0], ids[-1])]
    marks = [dict(id=o["id"], km=round(o["km"], 2), t=round(o["t"], 1), u=round(o["u"], 1), **({"leave": round(o["leave"], 1)} if o["leave"] else {})) for o in ms]
    bare = [dict(id=x["id"], km=x["km"], t=x["t"], leave=x["t"] + x.get("leave", x["u"]) - x["u"]) for x in marks]
    e, a = L.hide_each(bare), L.hide_all(bare)
    worst = max(e, key=lambda x: abs(x["off"]))["id"]
    rounded = lambda s: {k: round(v, 1) if k != "n" else v for k, v in s.items()}
    return dict(run=run, marks=marks, each=rounded(L.spread([x["off"] for x in e])), all=rounded(L.spread([x["off"] for x in a])), worst=worst,
                offs={x["id"]: round(x["off"], 1) for x in e})


ROADT, SEAT = tested("out"), tested("apa")
OUT_MIN = AT["station23"]["t"] - AT["carriage"]["leave"]          # the whole day out, stops and all
BACK_GUESS = AT["leave27"]["t"] + OUT_MIN
TRAIN_KMH = (AT["barbacena"]["km"] - AT["cristovao"]["km"]) / (AT["barbacena"]["t"] - AT["cristovao"]["t"]) * 60
WRITTEN = [m for m in H["marks"] if m["by"] not in ("nohour", "reckoned")]


def noons():
    """The noon positions of the ocean crossings: the runs he wrote against those the map measures, the miles to go, and each noon hidden and put back from its neighbours."""
    run_list, hidden, togo = [], [], {}
    for j in VOYAGES:
        for r in j["runs"]:
            ms = [m for m in j["marks"] if m.get("run") == r["id"] and m["by"] in ("position", "togo", "latitude") and m["h"] == "12:00"]
            day0 = lambda m: date.fromisoformat(m["iso"]).toordinal()
            for m in ms:
                if "togo" in m:
                    togo[m["id"]] = V.nm([AT[m["id"]]["c"], J.PORTS[m["port"]][0]])
            start = next(m for m in j["marks"] if m.get("run") == r["id"])          # the first run counts from the port, along the way
            for i, m in enumerate(ms):
                a = ms[i - 1] if i else start
                if "ran" in m:
                    run_list.append(dict(id=m["id"], written=m["ran"], measured=round((AT[m["id"]]["km"] - AT[a["id"]]["km"]) / V.NM, 1)))
            for a, x, b in zip(ms, ms[1:], ms[2:]):
                if all(k["by"] == "position" for k in (a, x, b)) and day0(x) - day0(a) == day0(b) - day0(x) == 1:
                    hidden += O.hide_noons([dict(id=k["id"], t=day0(k), c=AT[k["id"]]["c"]) for k in (a, x, b)])
    fit = lambda x: {k: v if k == "n" else round(v, 1) for k, v in L.spread(x).items()}
    hidden = [dict(id=x["id"], nm=round(x["nm"], 1)) for x in hidden]
    return dict(**fit([x["nm"] for x in hidden]), list=hidden, runs=fit([x["measured"] - x["written"] for x in run_list]), run_list=run_list), togo


NOONS, TOGO = noons()
DAYS_READ = sorted({s["iso"] for s in P["stops"]})

LIFE = DP.build()          # every record of the table, for the days not drawn hour by hour


FIG = each(lambda l: dict(
    all_days=count(len({r["d"] for r in LIFE["rows"] if not r.get("soft")}), l), all_rows=count(len(LIFE["rows"]), l), taken_days=count(len({r["d"] for r in LIFE["rows"] if r.get("e")} - {r["d"] for r in LIFE["rows"] if not r.get("e") and not r.get("soft")}), l), all_vols=sum(k.isdigit() for k in LIFE["sources"]), gaps=gaps(LIFE["rows"], BORN, DIED, l),
    marks=len(H["marks"]), hours=len(WRITTEN), road_n=ROADT["each"]["n"], road_med=round(ROADT["each"]["median"]), road_worst=round(ROADT["each"]["worst"]), road_all=round(ROADT["all"]["median"]),
    road_worst_at=pick(MARK[ROADT["worst"]]["place"], l), sea_n=SEAT["each"]["n"], sea_med=round(SEAT["each"]["median"]), sea_worst=round(SEAT["each"]["worst"]), sea_all=round(SEAT["all"]["median"]),
    sea_worst_at=pick(MARK[SEAT["worst"]]["place"], l), back_guess=L.clock(BACK_GUESS), back_off=round(AT["home27"]["t"] - BACK_GUESS), train_pace=round(TRAIN_KMH),
    road_km=number(LINE["out"].length, l), road_named=number(W["road_named_km"], l), road_paraiba=number(AT["paraiba"]["km"], l), rail_km=number(LINE["train"].length, l),
    rail_table=number(STATION["Barbacena"][1] - STATION["São Cristóvão"][1], l), days=len(DAYS_READ), volumes=len(TEXT), noon_n=NOONS["n"], noon_med=round(NOONS["median"]), noon_worst=round(NOONS["worst"]),
    runs_n=NOONS["runs"]["n"], runs_med=number(NOONS["runs"]["median"], l), runs_worst=round(NOONS["runs"]["worst"])))
fill = lambda x: each(lambda l: re.sub(r"\{(\w+)\}", lambda m: str(FIG[l][m[1]]), x[l]))


# ---- the parts of the file, each text as {en, pt, fr} ----

MORE = {
    "paris": {"en": "The ship counted her longitudes from Paris: {a} west of Paris is {b} west of Greenwich.", "pt": "O navio contava as longitudes a partir de Paris: {a} a oeste de Paris são {b} a oeste de Greenwich.", "fr": "Le navire comptait ses longitudes de Paris : {a} à l'ouest de Paris font {b} à l'ouest de Greenwich."},
    "ran": {"en": "He wrote a run of {a} sea miles; the way drawn measures {b}.", "pt": "Ele anotou {a} milhas andadas; o caminho desenhado mede {b}.", "fr": "Il nota {a} milles parcourus ; le chemin dessiné en mesure {b}."},
    "togo": {"en": "To {port} he wrote {a} sea miles; in a straight line there are {b}.", "pt": "Até {port} ele anotou {a} milhas; em linha reta são {b}.", "fr": "Jusqu'à {port} il nota {a} milles ; en ligne droite il y en a {b}."},
    "short": {"en": "The ship cannot have had less to go than the straight line, so one of the figures is off.", "pt": "O navio não podia ter menos a andar do que a linha reta: um dos números está errado.", "fr": "Le navire ne pouvait avoir moins à faire que la ligne droite : l'un des chiffres est faux."},
    "hidden": {"en": "Hidden and put back halfway between the noons on each side, this position was missed by {a} sea miles.", "pt": "Escondida e posta de novo a meio caminho entre os meios-dias vizinhos, esta posição foi errada em {a} milhas.", "fr": "Cachée puis remise à mi-chemin des midis voisins, cette position a été manquée de {a} milles."}}


def arc(x):
    m = round(abs(x) * 60)
    return f"{m // 60}°{m % 60:02d}'"


def how(m):
    """How a moment is placed, and for a position of the ocean what the checks gave."""
    out, c = [H["placed"][m["by"]]], AT[m["id"]]["c"]
    say = lambda k, **f: out.append(each(lambda l: MORE[k][l].format(**pick(f, l))))
    if m.get("meridian") == "Paris":
        say("paris", a=arc(c[0] - V.PARIS), b=arc(c[0]))
    run = next((x for x in NOONS["run_list"] if x["id"] == m["id"]), None); hid = next((x for x in NOONS["list"] if x["id"] == m["id"]), None)
    if run:
        say("ran", a=run["written"], b=round(run["measured"]))
    if m["id"] in TOGO and m["by"] == "position":
        say("togo", port=J.PORTS[m["port"]][1], a=m["togo"], b=round(TOGO[m["id"]]))
        if round(TOGO[m["id"]]) > 1.05 * m["togo"]:
            say("short")
    if hid:
        say("hidden", a=round(hid["nm"]))
    return each(lambda l: " ".join(x[l] for x in out))


def hour_marks():
    out = []
    for m in H["marks"]:
        o = AT[m["id"]]; q = said(m["q"], m["src"], m["page"], m["tr"], m["id"])
        none = {l: "" for l in LANGS}
        x = dict(id=m["id"], iso=m["iso"], u=round(o["u"], 1) if o["u"] % 1 else int(o["u"]))
        if o["leave"]:
            x["leave"] = round(o["leave"], 1) if o["leave"] % 1 else int(o["leave"])
        x.update(said=m["h"] if m in WRITTEN else "", clock=m.get("clock", ""), level="written" if m in WRITTEN else "worked", spot="worked" if m["by"] == "pace" else "record", by=m["by"])
        if o["run"]:
            x.update(run=o["run"], km=round(o["km"], 2))
        x.update(c=[round(v, 5) for v in o["c"]], place=m["place"], note=m.get("note", none), doubt=m.get("doubt", none), how=how(m), q=m["q"], src=m["src"], page=f"p. {m['page']}")
        if m["id"] in ROADT["offs"] or m["id"] in SEAT["offs"]:
            x["off"] = {**ROADT["offs"], **SEAT["offs"]}[m["id"]]          # by how many minutes the hour, hidden, was missed
        out.append(each(lambda l: {**pick(x, l), **({"tr": q[l][3]} if l != "pt" else {})}))
    return out


LATER = {"en": "He tells of this day in a later entry of his diary.", "pt": "Ele conta este dia numa entrada posterior do diário.", "fr": "Il raconte ce jour dans une entrée ultérieure de son journal."}
NOON = {"title": {"en": "At sea: noon of {d}", "pt": "No mar: meio-dia de {d}", "fr": "En mer : midi du {d}"},
        "at": {"en": "Noon at {p}.", "pt": "Meio-dia a {p}.", "fr": "Midi par {p}."},
        "ran": {"en": "The ship had run {a} sea miles since the noon before.", "pt": "O navio tinha andado {a} milhas desde o meio-dia anterior.", "fr": "Le navire avait fait {a} milles depuis le midi précédent."},
        "togo": {"en": "{a} remained to {port}.", "pt": "Faltavam {a} até {port}.", "fr": "Il en restait {a} jusqu'à {port}."},
        "togo1": {"en": "{a} sea miles remained to {port}.", "pt": "Faltavam {a} milhas até {port}.", "fr": "Il restait {a} milles jusqu'à {port}."},
        "limits": {"en": "The position is the ship's own. Between two noons she is moved in a straight line, at an even pace.", "pt": "A posição é a do navio. Entre dois meios-dias ele segue em linha reta, em ritmo constante.", "fr": "La position est celle du navire. Entre deux midis il avance en ligne droite, à allure constante."}}


def automatic(s, m):
    """What is said of a stop when the hand file says nothing: only what the position of the day itself gives."""
    if m["by"] not in ("position", "togo", "latitude") and not all(s[k] for k in ("title", "what", "limits")):
        raise SystemExit(f"{s['id']}: only a noon position may do without a title, a text and its limits")
    if s["title"] and s["what"] and s["limits"]:
        return s
    def what(l):
        out = [NOON["at"][l].format(p=m["place"][l].split(", ", 1)[1])]
        if "ran" in m:
            out.append(NOON["ran"][l].format(a=m["ran"]))
        if "togo" in m:
            out.append(NOON["togo" if "ran" in m else "togo1"][l].format(a=m["togo"], port=J.PORTS[m["port"]][1][l]))
        return " ".join(out)
    short = {l: re.sub(r" (de )?\d{4}$", "", day(s["iso"])[l]) for l in LANGS}
    return dict(s, title=s["title"] or each(lambda l: NOON["title"][l].format(d=short[l])), what=s["what"] or each(what), limits=s["limits"] or NOON["limits"])


SITE_OF = {"position": "position", "place": "known", "near": "near", "reckoned": "near", "abeam": "course", "pace": "course", "latitude": "course", "togo": "course", "nohour": "course"}
HOW_DAY = {"en": "The entry of his diary bears this date.", "pt": "A entrada do diário tem esta data.", "fr": "L'entrée de son journal porte cette date."}
PROVES = {"en": "That he was here on this day: he writes it himself.", "pt": "Que ele esteve aqui neste dia: ele mesmo o escreve.", "fr": "Qu'il était ici ce jour-là : il l'écrit lui-même."}


def stops():
    out, title = [], {g["id"]: g["title"] for g in P["groups"]}
    for n, s in enumerate(P["stops"], 1):
        m, o, when = MARK[s["mark"]], AT[s["mark"]], day(s["iso"]); s = automatic(s, m); label = s.get("label") or m["place"]; site = s.get("site") or SITE_OF[m["by"]]
        assert m["iso"] == s["iso"], s["id"]
        qs = [said(*q, s["id"]) for q in s["q"]]
        why = [(k, w["t"], [said(*q, s["id"] + "/" + k) for q in w["q"]]) for k, w in sorted(s["why"].items(), key=lambda kv: list(P["why_rows"]).index(kv[0]))]
        out.append(each(lambda l: dict(
            id=s["id"], n=n, label=label[l], name=label[l], title=s["title"][l], place=m["place"][l], printed_place="", c=[round(v, 5) for v in o["c"]], gids=[], abroad=False, grade="A", in_line=True,
            place_uncertain=s.get("uncertain", site == "course"), site=site, site_text=H["placed"][m["by"]][l], site_src=[], candidates=[], group=title[s["group"]][l], year=int(s["iso"][:4]),
            label_date=when[l], date_printed="", date_note="", date_shown=when[l], date_exact=True, when=when[l], lo=s["iso"], hi=s["iso"], days=1, how_text=(LATER if s.get("late") else HOW_DAY)[l], days_why="", days_src=[], stay=0, chain=None,
            what=s["what"][l], proves=PROVES[l], limits=s["limits"][l], limits_src=[], why=[dict(k=k, label=P["why_rows"][k][l], text=t[l], quotes=[q[l] for q in w], silent=False) for k, t, w in why], quotes=[q[l] for q in qs])))
    return out


WITH = {"with": {"en": "With him that day", "pt": "Com ele nesse dia", "fr": "Avec lui ce jour-là"},
        "named": {"en": "Named by him; the diary does not say this person was there", "pt": "Citado por ele; o diário não diz que esta pessoa lá estivesse", "fr": "Nommé par lui ; le journal ne dit pas que cette personne y fût"}}


def people(S):
    stop = {s["en"]["id"]: s for s in S}
    lead = each(lambda l: dict(id="pedro-ii", name="Dom Pedro II", also=["Pedro II", "Pedro de Alcântara", "Imperador", "Emperor", "Empereur"], role={"en": "emperor of Brazil from 1831 to 1889", "pt": "imperador do Brasil de 1831 a 1889", "fr": "empereur du Brésil de 1831 à 1889"}[l], kind="king",
        seen=[dict(lo=s[l]["lo"], hi=s[l]["hi"], when=s[l]["when"], c=s[l]["c"], place=s[l]["label"], rough="", stop=s[l]["id"], what=s[l]["title"], n=s[l]["n"]) for s in S]))
    out = [lead]
    for p in P["people"]:
        def person(l):
            seen = []
            for sid, kind, what, q, src, page, tr, *at in p["seen"]:
                s, w = stop[sid][l], said(q, src, page, tr, p["id"])[l]; m = MARK[at[0]] if at else None
                x = dict(lo=s["lo"], hi=s["hi"], when=s["when"], c=None if kind == "named" else [round(v, 5) for v in AT[m["id"]]["c"]] if m else s["c"], place="" if kind == "named" else m["place"][l] if m else s["label"], rough="", stop=sid,
                         what=what[l], quote=q, src=src, where=w[2], trust=WITH[kind][l])
                if l != "pt":
                    x["quote_tr"] = w[3]
                seen.append(x)
            return dict(id=p["id"], name=pick(p["name"], l), also=p["also"], role=p["role"][l], kind="person", seen=seen)
        out.append(each(person))
    return out


DRAWN = {
    "sea": {"en": "By sea, {ship}: {nm} sea miles in {time} {by}, {pace} knots on average. The way on the water is modelled, not recorded.", "pt": "Por mar, {ship}: {nm} milhas marítimas em {time} {by}, {pace} nós em média. O caminho na água é calculado, não registrado.", "fr": "Par mer, {ship} : {nm} milles marins en {time} {by}, {pace} nœuds en moyenne. Le chemin sur l'eau est calculé, non consigné."},
    "road": {"en": "By carriage on the União e Indústria road: {km} km in {time} by his own entries, {pace} km an hour with the stops.", "pt": "De caleça pela estrada União e Indústria: {km} km em {time} pelas próprias anotações, {pace} km por hora com as paradas.", "fr": "En calèche par la route União e Indústria : {km} km en {time} selon ses propres notes, {pace} km à l'heure avec les arrêts."},
    "rail": {"en": "By train on the Dom Pedro II railway: {km} km in {time} by his own entries, {pace} km an hour with the stops.", "pt": "De trem pela Estrada de Ferro D. Pedro II: {km} km em {time} pelas próprias anotações, {pace} km por hora com as paradas.", "fr": "En train par le chemin de fer D. Pedro II : {km} km en {time} selon ses propres notes, {pace} km à l'heure avec les arrêts."}}
BY = {True: {"en": "by his own entries", "pt": "pelas próprias anotações", "fr": "selon ses propres notes"},
      False: {"en": "with one of the two hours worked out", "pt": "com uma das duas horas calculada", "fr": "l'une des deux heures étant calculée"}}
HARBOUR = {"en": "the ship lies in the same harbour, and no way is drawn", "pt": "o navio está no mesmo porto, e nenhum caminho é desenhado", "fr": "le navire est dans le même port, et aucun chemin n'est dessiné"}
APART = {"en": "{t} lie between the two journeys, and what is recorded of them is shown day by day, without a way", "pt": "{t} separam as duas viagens, e o que há registrado desse tempo é mostrado dia a dia, sem caminho", "fr": "{t} séparent les deux voyages, et ce qui est noté de ce temps est montré jour par jour, sans chemin"}
CLS = {"sea": {"en": "His diary gives the passage and its hours.", "pt": "O diário dá a passagem e as suas horas.", "fr": "Son journal donne la traversée et ses heures."},
       "road": {"en": "His diary names the road, its stations and the hours.", "pt": "O diário cita a estrada, as estações e as horas.", "fr": "Son journal nomme la route, les relais et les heures."},
       "rail": {"en": "His diary names the stations he left and reached, and Barra do Piraí between them.", "pt": "O diário cita as estações de partida e de chegada e, entre elas, Barra do Piraí.", "fr": "Son journal nomme les gares de départ et d'arrivée et, entre elles, Barra do Piraí."},
       "gap": {"en": "No way is drawn between these two stops.", "pt": "Nenhum caminho é desenhado entre estas duas paradas.", "fr": "Aucun chemin n'est dessiné entre ces deux étapes."}}
OVERTURN = {"en": "What would change it: a log of the ship, a map of the road or a timetable of that year with other places or hours.", "pt": "O que o mudaria: um diário de bordo, um mapa da estrada ou um horário daquele ano com outros lugares ou horas.", "fr": "Ce qui le changerait : un journal de bord, une carte de la route ou un horaire de cette année avec d'autres lieux ou heures."}


def pairs():
    """What joins each stop to the next: as the hand file has it, or drawn from the ship's way between their two marks."""
    hand = {(g["a"], g["b"]): g for g in P["legs"]}
    ends = lambda r: [m["id"] for m in H["marks"] if m.get("run") == r][::len([m for m in H["marks"] if m.get("run") == r]) - 1]
    for x, y in zip(P["stops"], P["stops"][1:]):
        a, b = MARK[x["mark"]], MARK[y["mark"]]; g = dict(a=x["id"], b=y["id"]); ra, rb = a.get("run"), b.get("run")
        if (x["id"], y["id"]) in hand:
            yield hand[x["id"], y["id"]]
        elif x["group"] != y["group"]:
            t = J.between(x["iso"], y["iso"]); yield dict(g, gap=each(lambda l: APART[l].format(t=t[l])))
        else:
            run = rb or ra; first, last = ends(run)
            f, t = a["id"] if ra == run else first, b["id"] if rb == run else last
            yield dict(g, gap=HARBOUR) if f == t else dict(g, run=run, **{"from": f, "to": t})


def legs(S):
    stop, out = {s["en"]["id"]: s for s in S}, []
    for i, g in enumerate(pairs(), 1):
        a, b = stop[g["a"]], stop[g["b"]]; ends = [a["en"]["c"], b["en"]["c"]]; far = L.km(ends)
        base = lambda l, **k: dict(id=f"p{i:02d}", a=g["a"], b=g["b"], time=None, assumed=False, gap_years=0, only_one=True, **k)
        route = lambda l, tv: dict(id="v1", label="", why="", places=[a[l]["label"], b[l]["label"]], miles=round(far / 1.609344, 1), km=round(far, 1), coords=ends, kinds=[], travel=tv)
        if "gap" in g:
            out.append(each(lambda l: dict(base(l), cls=4, cls_text=CLS["gap"][l], close=False, gap_text=g["gap"][l], summary=g["gap"][l][0].upper() + g["gap"][l][1:] + ".", note="", routes=[route(l, None)])))
            continue
        A, B, mode = AT[g["from"]], AT[g["to"]], RUN[g["run"]]["mode"]
        coords = [[round(v, 5) for v in c] for c in LINE[g["run"]].part(A["km"], B["km"])]; km = B["km"] - A["km"]; mins = B["t"] - (A["t"] + (A["leave"] or A["u"]) - A["u"]) - (V.sun_minutes(A["c"][0], B["c"][0]) if MARK[g["from"]].get("clock") == "ship" else 0)
        own = MARK[g["from"]] in WRITTEN and MARK[g["to"]] in WRITTEN

        def leg(l):
            f = dict(nm=number(km / V.NM, l), km=number(km, l), time=span(mins), pace=number((km / V.NM if mode == "sea" else km) / mins * 60, l))
            f.update(ship=RUN[g["run"]]["name"][l], by=BY[own][l])
            text = re.sub(r"\{(\w+)\}", lambda m: f[m[1]], DRAWN[mode][l])
            tv = dict(coords=coords, parts=[dict(kind=mode, coords=coords, nm=round(km / V.NM, 1), hours=round(mins / 60, 1))], miles=round(km / 1.609344, 1), km=round(km, 1), days_text=span(mins), text=text, directions=None, why_way="")
            return dict(base(l), cls=2, cls_text=CLS[mode][l], close=True, gap_text="", summary=f"{f['km']} km, {f['time']}", note=OVERTURN[l], routes=[route(l, tv)])
        out.append(each(leg))
    return out


OLD = {
    "laurie-1861": dict(title={"en": "Laurie's chart of the coasts of Brazil", "pt": "Carta das costas do Brasil, de Laurie", "fr": "Carte des côtes du Brésil, de Laurie"}, author="John Purdy, Alexander Findlay",
                        page="https://commons.wikimedia.org/wiki/File:Laurie%27s_General_Chart_of_the_Coasts_of_Brasil_commonwealth_5138jp45w,_Published_1861.jpg", owner="Digital Commonwealth"),
    "rio-minas-1870": dict(title={"en": "Map of part of Rio de Janeiro, Minas Gerais and São Paulo", "pt": "Carta de parte das províncias do Rio de Janeiro, Minas Gerais e São Paulo", "fr": "Carte d'une partie des provinces de Rio de Janeiro, Minas Gerais et São Paulo"}, author="",
                           page="https://commons.wikimedia.org/wiki/File:Carta_De_Parte_Das_Provincias_Do_Rio_De_Janeiro,_Minas_Geraes_E_S._Paulo.jpg", owner="Leibniz-Institut für Länderkunde")}
OLD_NOTE = {"en": "Fitted by its own printed lines, then checked at {n} real places: half lie within {med} km of where it prints them, the worst {max} km off.",
            "pt": "Ajustado pelas próprias linhas impressas e depois conferido em {n} lugares reais: metade fica a até {med} km de onde o mapa os põe, o pior a {max} km.",
            "fr": "Calée sur ses propres lignes imprimées, puis vérifiée en {n} lieux réels : la moitié sont à moins de {med} km de l'endroit où elle les met, le pire à {max} km."}


def overlays():
    out = []
    for k, o in OLD.items():
        m = M[k]; c = m["corners"]
        out.append(each(lambda l: dict(id=k, year=m["year"], title=o["title"][l], author=o["author"], owner=o["owner"], page=o["page"], image=m["image"], corners=c, bbox=[*c[3], *c[1]], points=m["points"], error_km=m["error_km"], error_max_km=m["error_max_km"],
                                       note=OLD_NOTE[l].format(n=m["points"], med=number(m["error_km"], l), max=number(m["error_max_km"], l)))))
    return out


def build():
    marks, S = hour_marks(), stops(); who, ways, old = people(S), legs(S), overlays()
    pts = [c for v in W["runs"].values() for c in v] + [m["en"]["c"] for m in marks] + [p["c"] for p in LIFE["places"] if p["c"]]
    bbox = [round(f(c[i] for c in pts), 5) for f in (min, max) for i in (0, 1)]
    seg, untested, error = segments(P["stops"], BORN, DIED), fill(TXT["untested_train"]), fill(TXT["error"])
    sources = {k: {a: b for a, b in s.items() if a != "text"} for k, s in H["sources"].items()}; sources.update(montar_pessoas.sources("pedro-ii", sources))

    def trail(l):
        t = lambda k: TXT[k][l]
        return dict(
            id="pedro-ii", person=t("name"), lead=dict(id="pedro-ii", name=t("name")), lang=l, calendar="gregorian", units="km", title=t("title"), scope=fill(TXT["scope"])[l], finding=fill(TXT["finding"])[l],
            lines="drawn", lines_note=t("lines_note"), marks_note=t("marks_note"), quote_note=t("quote_note"), roman=None, travel=None, ground=None, heat=None, thanes=None, court=None, danes=None, crossings=None, sea=None, year_range=None,
            find_hint=t("find_hint"), add_hint=t("add_hint"), index_note=t("index_note"), bbox=bbox,
            days=dict(note=t("note"), seasons="", first=BORN, last=DIED, born=BORN, died=DIED, chains=[], segments=seg, close_days=0, reach_note="", share_note="", guess_note=t("guess_note"), start=dict(day="1861-06-23", who=["pedro-ii"], zoom="hours"),
                      error=dict(rows=[], n=ROADT["each"]["n"] + SEAT["each"]["n"], median=None, q1=None, q3=None, worst=None, by=[], text=error[l])),
            hours=dict(runs=[dict(id=r["id"], mode=r["mode"], name=r["name"][l], coords=W["runs"][r["id"]]) for r in H["runs"]], marks=[m[l] for m in marks],
                       tests=[{k: v for k, v in x.items() if k != "offs"} for x in (SEAT, ROADT)], noons=NOONS, untested={"train": untested[l]}),
            diary="trail-pedro-ii-days.json", finds="trail-pedro-ii-finds.json", railway=dict(stations=[s[:3] for s in H["stations"]], source="guia"),
            people=montar_pessoas.join("pedro-ii", [p[l] for p in who], l), why_rows=pick(P["why_rows"], l), grades=pick(P["grades"], l), sites=pick(P["sites"], l), sources=pick(sources, l), stops=[s[l] for s in S],
            groups=[dict(title=g["title"][l], note=g["note"][l], stops=[s["id"] for s in P["stops"] if s["group"] == g["id"]]) for g in P["groups"]], legs=[w[l] for w in ways], overlays=[o[l] for o in old],
            method=[[m["h"][l], fill(m["p"])[l]] for m in P["method"]], exports=[["export/pedro-ii-days.csv", t("csv_days")], ["export/pedro-ii-finds.csv", montar_achados.TXT["csv"][l]], ["export/pedro-ii-people.csv", montar_pessoas.CSV[l]], ["export/pedro-ii-hours.csv", t("csv")], ["export/pedro-ii.geojson", t("geojson")]])

    files = {l: "trail-pedro-ii.json" if l == "en" else f"trail-pedro-ii.{l}.json" for l in LANGS}
    T = {l: trail(l) for l in LANGS}
    for l in LANGS:
        json.dump(T[l], open(f"{SITE}/{files[l]}", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    export(T); montar_pessoas.export("pedro-ii", T["en"])
    dictionaries()
    montagem.register(ROOT, 4, id="pedro-ii", person="Dom Pedro II", years="1825 to 1891", file=files["en"], languages=files)
    return T


def dictionaries():
    """The pages' own sentences, from the table that holds the three languages side by side."""
    rows = [[c.strip() for c in x.split(" | ")] for x in open(f"{ROOT}/trail/pedro-ii-paginas.txt", encoding="utf-8").read().splitlines() if x and not x.startswith("#")]
    if any(len(r) != 3 or not all(r) for r in rows):
        raise SystemExit(f"a sentence of the pages has no three languages: {[r for r in rows if len(r) != 3 or not all(r)]}")
    os.makedirs(f"{SITE}/lang", exist_ok=True)
    for i, l in (1, "pt"), (2, "fr"):
        json.dump({r[0]: r[i] for r in rows}, open(f"{SITE}/lang/{l}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)


def export(T):
    E, F = T["en"], T["fr"]; src = E["sources"]
    head = ["id", "day", "hour_as_written", "clock_of", "hour_on_the_map", "leaves_on_the_map", "clock_of_the_map", "hour_is", "place_is", "placed_by", "place", "longitude", "latitude", "way", "km_along_the_way", "minutes_missed_when_hidden",
            "words_of_the_diary", "english_by_claude_unchecked", "french_by_claude_unchecked", "source", "page", "url", "note", "doubt"]
    words = {"written": "written by him", "worked": "worked out", "record": "from the record"}
    f = io.StringIO(newline=""); w = csv.writer(f); w.writerow(head)
    for m, g in zip(E["hours"]["marks"], F["hours"]["marks"]):
        w.writerow([m["id"], m["iso"], m["said"], {"ship": "the ship"}.get(m["clock"], m["clock"]) or "Rio de Janeiro", L.clock(m["u"]), L.clock(m["leave"]) if "leave" in m else "", "the ship" if m["clock"] == "ship" else "Rio de Janeiro", words[m["level"]], words[m["spot"]], m["how"], m["place"], *m["c"], m.get("run", ""), m.get("km", ""), m.get("off", ""),
                    m["q"], m["tr"], g["tr"], src[m["src"]]["title"], m["page"], src[m["src"]]["url"], m["note"], m["doubt"]])
    open(f"{SITE}/export/pedro-ii-hours.csv", "w", encoding="utf-8-sig", newline="").write(f.getvalue())
    P_, L_ = "Point", "LineString"
    feats = [montagem.feature(P_, m["c"], kind="moment", id=m["id"], day=m["iso"], hour=L.clock(m["u"]), clock="the ship" if m["clock"] == "ship" else "Rio de Janeiro", hour_is=words[m["level"]], place_is=words[m["spot"]], place=m["place"], words=m["q"], english_by_claude_unchecked=m["tr"], source=src[m["src"]]["short"], page=m["page"]) for m in E["hours"]["marks"]] \
        + [montagem.feature(P_, s["c"], kind="stop", id=s["id"], n=s["n"], day=s["lo"], title=s["title"], what=s["what"], limits=s["limits"]) for s in E["stops"]] \
        + [montagem.feature(L_, r["coords"], kind="way", id=r["id"], mode=r["mode"], name=r["name"]) for r in E["hours"]["runs"]]
    json.dump({"type": "FeatureCollection", "features": feats}, open(f"{SITE}/export/pedro-ii.geojson", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    T = build()
    for x in T["en"]["hours"]["tests"]:
        print(x["run"], "hidden in turn", x["each"], "worst at", x["worst"], "| only the ends known", x["all"])
    print("back:", L.clock(BACK_GUESS), "by the pace of the way out, 20:00 written; train", round(TRAIN_KMH, 1), "km/h;", "clocks of Bahia", round(RIO_TO_BAHIA, 1), "minutes ahead")
    for l in LANGS:
        f = "trail-pedro-ii.json" if l == "en" else f"trail-pedro-ii.{l}.json"
        print(f, round(os.path.getsize(f"{SITE}/{f}") / 1e6, 2), "MB")
