"""Builds the trail of Dom Pedro I for the site, in English, Portuguese and French: his stops (trail/pedro-i/vida.txt), his voyages with a place for every day at sea
(trail/pedro-i/ways.json, from tools/linhas_pedro_i.py) and every dated record of his table (tools/montar_dias_pedro.py). The pages' texts are in trail/pedro-i/textos.txt.

    .venv/Scripts/python.exe -I -X utf8 -B tools/montar_pedro_i.py          then: python -m unittest tests.test_trilha_pedro_i
"""
import csv, io, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv.append("pedro-i")          # tools/lugares_pedro.py picks the life by this word
from datetime import date
import jornadas as J, linhas as L, montagem, montar_achados, montar_dias_pedro as DP, montar_pessoas, vapor as V, vida
from common import ROOT
from tres import LANGS, count, day, each, gaps, number, pick, segments

SITE, HERE, ID = f"{ROOT}/site/public", f"{ROOT}/trail/pedro-i", "pedro-i"
BORN, DIED = "1798-10-12", "1834-09-24"
LV = vida.read(open(f"{HERE}/vida.txt", encoding="utf-8").read())
W = json.load(open(f"{HERE}/ways.json", encoding="utf-8"))
DAYS = DP.build()
SRC, RUN = LV["sources"], {r["id"]: r for r in LV["runs"]}


def texts():
    out = {}
    for x in open(f"{HERE}/textos.txt", encoding="utf-8").read().splitlines():
        if x and not x.startswith("#"):
            k, *t = [c.strip() for c in x.split(" || ")]
            if len(t) != 3 or not all(t) or k in out:
                raise SystemExit(f"textos.txt: {k} has no three languages, or stands there twice")
            out[k] = dict(zip(LANGS, t))
    return out


TXT = texts()
fill = lambda k, f: each(lambda l: TXT[k][l].format(**pick(f, l)))
none = dict.fromkeys(LANGS, "")
held = [r for r in DAYS["rows"] if DAYS["places"][r["p"]]["c"] and not r.get("soft")]          # what places him: a record with a place, and not only the word of someone far away
later = {r["row"] for r in DAYS["rows"] + DAYS["loose"] if DAYS["sources"][r["s"]].get("other") == 3}
FIG = {**{f"{k}_{a}": str(w[a]) for k, w in W["waters"].items() for a in ("ships", "half", "nine", "first", "last")}, **{f"{k}_noons": each(lambda l, k=k: count(W["waters"][k]["noons"], l)) for k in W["waters"]},
       "all_days": str(len({r["d"] for r in held})), "later_days": str(len({r["d"] for r in held if r["row"] in later} - {r["d"] for r in held if r["row"] not in later})), "all_rows": str(len(DAYS["rows"])), "later": str(len(later)), "noons": str(sum(len(r["noons"]) for r in W["runs"].values())), "gaps": each(lambda l: gaps(DAYS["rows"], BORN, DIED, l))}


def degrees(c, l):
    """A place at sea to the whole degree: worked out, it has no right to minutes."""
    lat, lon = round(c[1]), round(c[0]); west = "W" if l == "en" else "O"
    return dict(lat=f"{abs(lat)}° {'N' if lat >= 0 else 'S'}", lon=f"{abs(lon)}° {west}")


def quote(q, l):
    """[words, source, page, translation]: the last only where the page is in another language than the words."""
    return [q["q"], q["src"], q["page"]] + ([q["tr"][l]] if l in q["tr"] else [])


# ---- the moments at sea ----

FIRST = {s["id"]: s["quotes"][0] for s in LV["stops"] if s["quotes"]}
SITE_OF = {"place": "known", "near": "near", "position": "position", "course": "course"}


def moments():
    out = []
    for m in LV["marks"]:
        if "run" not in m:
            continue
        r = W["runs"][m["run"]]; at = r["calls"].get(m["id"]) or {}
        if m["c"] is None:          # the day is known, the place is not: that of the day worked out
            n = next(x for x in r["noons"] if x["iso"] == m["iso"]); at = dict(km=n["km"]); m["c"], m["by"] = n["c"], n["by"]
        elif m["iso"] is None:
            m["iso"], m["u"] = at["iso"], at["u"]; m["by"] = next(x["by"] for x in r["noons"] if x["iso"] == m["iso"])
        worked = "by" in m; how = usual(m["by"]) if worked else TXT[f"s_{SITE_OF[m['site']]}_p"]
        q = FIRST.get(m["id"]) or next(iter(m.get("quotes", [])), None)
        out.append(dict(m, km=at.get("km", r["km"].get(m["id"])), how=how, spot="worked" if worked and m["site"] == "course" else "record", q=q, note=m.get("note", none), doubt=m.get("doubt", none), **near(m.get("by"))))
    taken = {(m["run"], m["iso"]) for m in out if m["u"] == 720}
    for k, r in W["runs"].items():
        for n in r["noons"]:
            if (k, n["iso"]) not in taken:
                out.append(dict(id=f"n{n['iso']}", run=k, iso=n["iso"], u=720, said="", level="worked", spot="worked", site="course", c=n["c"], km=n["km"], place=each(lambda l: TXT["at"][l].format(**degrees(n["c"], l))),
                                how=usual(n["by"]), q=None, note=none, doubt=none, **near(n["by"])))
    return sorted(out, key=lambda m: (m["iso"], m["u"]))


def usual(by):
    return TXT["even"] if by == "even" else fill("usual", {a: str(W["waters"][by][a]) for a in ("ships", "first", "last", "half", "nine")})


def near(by):
    return {"near": round(W["waters"][by]["half"] * 1.852)} if by in W["waters"] else {}


MARKS = moments(); AT = {m["id"]: m for m in LV["marks"]}; KM = {m["id"]: m["km"] for m in MARKS}


def hour_mark(m, l):
    x = dict(id=m["id"], iso=m["iso"], u=m["u"], said=m["said"], clock="ship", level=m["level"], spot=m["spot"], by=m["site"], run=m["run"], km=m["km"], c=[round(v, 5) for v in m["c"]], place=m["place"][l], note=m["note"][l], doubt=m["doubt"][l], how=m["how"][l],
             q=m["q"]["q"] if m["q"] else "", src=m["q"]["src"] if m["q"] else "", page=m["q"]["page"] if m["q"] else "")
    if m["q"] and l in m["q"]["tr"]:
        x["tr"] = m["q"]["tr"][l]
    return {**x, **({"near": m["near"]} if "near" in m else {})}


# ---- his stops, the ways between them, the people ----

def stop(n, s, l):
    m = AT[s["id"]]; site, g, when = SITE_OF[m["site"]], s["grade"], day(s["iso"])[l]; group = next(x for x in LV["groups"] if x["id"] == s["group"])["title"][l]
    return dict(id=s["id"], n=n, label=m["place"][l], name=m["place"][l], title=s["title"][l], place=m["place"][l], printed_place="", c=[round(v, 5) for v in m["c"]], gids=[], abroad=False, grade=g, in_line=True, place_uncertain=site == "course", site=site,
                site_text=TXT[f"s_{site}_p"][l], site_src=[], candidates=[], group=group, year=int(s["iso"][:4]), label_date=when, date_printed="", date_note="", date_shown=when, date_exact=True, when=when, lo=s["iso"], hi=s["iso"], days=1, how_text=TXT["h" + g][l],
                days_why="", days_src=[], stay=0, chain=None, what=s["what"][l], proves=TXT["p" + g][l], limits=s["limits"][l], limits_src=[], why=[], quotes=[quote(q, l) for q in s["quotes"]], refs=[[r["src"], r["t"][l]] for r in s["refs"]])


def leg(i, a, b, l):
    A, B = AT[a["id"]], AT[b["id"]]; ends = [[round(v, 5) for v in m["c"]] for m in (A, B)]; far = L.km(ends); t = J.between(a["iso"], b["iso"])[l]
    base = dict(id=f"p{i:02d}", a=a["id"], b=b["id"], time=None, assumed=False, gap_years=0, only_one=True)
    route = dict(id="v1", label="", why="", places=[A["place"][l], B["place"][l]], miles=round(far / 1.609344, 1), km=round(far, 1), coords=ends, kinds=[], travel=None)
    if A.get("run") != B.get("run") or not A.get("run"):
        g = TXT["same" if far < 1.5 else "gap"][l].format(t=t)
        return dict(base, cls=4, cls_text=TXT["clsgap"][l], close=False, gap_text=g, summary=g[0].upper() + g[1:] + ".", note="", routes=[route])
    r = W["runs"][A["run"]]; km = KM[b["id"]] - KM[a["id"]]; coords = [ends[0]] + [[round(v, 5) for v in c] for c in L.Line(r["coords"]).part(KM[a["id"]], KM[b["id"]])][1:-1] + [ends[1]]
    days = (date.fromisoformat(b["iso"]) - date.fromisoformat(a["iso"])).days + (B["u"] - A["u"]) / 1440
    text = TXT["drawn" if km / V.NM / days / 24 > 1 else "anchor"][l].format(ship=RUN[A["run"]]["name"][l], nm=count(round(km / V.NM), l), time=t, knots=number(km / V.NM / days / 24, l))
    tv = dict(coords=coords, parts=[dict(kind="sea", coords=coords, nm=round(km / V.NM, 1), hours=round(days * 24, 1))], miles=round(km / 1.609344, 1), km=round(km, 1), days_text=t, text=text, directions=None, why_way="")
    return dict(base, cls=2, cls_text=TXT["cls"][l], close=True, gap_text="", summary=f"{count(round(km), l)} km, {t}", note=TXT["overturn"][l], routes=[dict(route, travel=tv)])


def people(S, l):
    by = {s["id"]: s for s in S}
    out = [dict(id=ID, name="Dom Pedro I", also=["Pedro I", "Pedro IV", "Duque de Bragança", "Duke of Braganza", "Imperador", "Emperor", "Empereur"], role=TXT["role"][l], kind="king",
                seen=[dict(lo=s["lo"], hi=s["hi"], when=s["when"], c=s["c"], place=s["label"], rough="", stop=s["id"], what=s["title"], n=s["n"]) for s in S])]
    for p in LV["people"]:
        seen = []
        for x in p["seen"]:
            s, q, here = by[x["stop"]], quote(x["quotes"][0], l), x["kind"] == "with"
            seen.append(dict(lo=s["lo"], hi=s["hi"], when=s["when"], c=s["c"] if here else None, place=s["label"] if here else "", rough="", stop=s["id"], what=x["what"][l], quote=q[0], src=q[1], where=q[2], trust=TXT[x["kind"]][l], **({"quote_tr": q[3]} if len(q) > 3 else {})))
        out.append(dict(id=p["id"], name=p["name"], also=p["also"], role=p["role"][l], kind="person", seen=seen))
    return out


def trail(l):
    t = lambda k: TXT[k][l]; f = lambda k: fill(k, FIG)[l]
    S = [stop(n, s, l) for n, s in enumerate(LV["stops"], 1)]; marks = [hour_mark(m, l) for m in MARKS]
    pts = [c for r in W["runs"].values() for c in r["coords"]] + [s["c"] for s in S] + [p["c"] for p in DAYS["places"] if p["c"]]
    ring = lambda b: [*b, b[0]]; waters = {k: next((w[1] for w in LV["ways"][k] if w[0] == "usual"), None) for k in W["runs"]}
    return dict(
        id=ID, person="Dom Pedro I", lead=dict(id=ID, name="Dom Pedro I"), lang=l, calendar="gregorian", units="km", title=t("title"), scope=f("scope"), finding=f("finding"), lines="drawn", lines_note=t("lines_note"), marks_note=t("marks_note"), quote_note=t("quote_note"),
        roman=None, travel=None, ground=None, heat=None, thanes=None, court=None, danes=None, crossings=None, sea=None, year_range=None, find_hint=t("find_hint"), add_hint=t("add_hint"), index_note=t("index_note"),
        bbox=[round(g(c[i] for c in pts), 5) for g in (min, max) for i in (0, 1)],
        days=dict(note=t("note"), seasons="", first=BORN, last=DIED, born=BORN, died=DIED, chains=[], segments=segments(LV["stops"], BORN, DIED), close_days=0, reach_note="", share_note="", guess_note=t("guess_note"), start=dict(day="1807-12-06", who=[ID], zoom="life"),
                  error=dict(rows=[], n=W["waters"]["south"]["noons"] + W["waters"]["home"]["noons"], median=None, q1=None, q3=None, worst=None, by=[], text=f("error"))),
        hours=dict(own=False, runs=[dict(id=k, mode=RUN[k]["mode"], name=RUN[k]["name"][l], coords=r["coords"], **({"band": ring(W["waters"][waters[k]]["band"])} if waters[k] else {})) for k, r in W["runs"].items()], marks=marks, tests=[], noons=None, untested={"faial": t("untested")}),
        diary="trail-pedro-i-days.json", finds="trail-pedro-i-finds.json", railway=None, people=montar_pessoas.join(ID, people(S, l), l), why_rows={}, grades={g: [t("g" + g), t(f"g{g}_p")] for g in "ABC"}, sites={k: [t(f"s_{k}"), t(f"s_{k}_p")] for k in ("known", "near", "position", "course")},
        sources={k: {**{a: b for a, b in pick(s, l).items() if a != "grade"}} for k, s in {**SRC, **montar_pessoas.sources(ID, SRC)}.items()}, stops=S, groups=[dict(title=g["title"][l], note=g["note"][l], stops=[s["id"] for s in LV["stops"] if s["group"] == g["id"]]) for g in LV["groups"]],
        legs=[leg(i, a, b, l) for i, (a, b) in enumerate(zip(LV["stops"], LV["stops"][1:]), 1)], overlays=[], method=[[t(k), f(k + "_p")] for k in ("m_words", "m_people", "m_sea", "m_later", "m_land")],
        exports=[["export/pedro-i-days.csv", t("csv_days")], ["export/pedro-i-finds.csv", montar_achados.TXT["csv"][l]], ["export/pedro-i-people.csv", montar_pessoas.CSV[l]], ["export/pedro-i-voyages.csv", t("csv")], ["export/pedro-i.geojson", t("geojson")]])


def export(T):
    E = T["en"]; src = E["sources"]; f = io.StringIO(newline=""); w = csv.writer(f)
    w.writerow(["id", "day", "hour_as_recorded", "day_is", "place_is", "how_placed", "place", "longitude", "latitude", "voyage", "km_along_the_way", "half_of_such_places_fell_within_km", "words_of_the_source", "english_by_claude_unchecked", "source", "page", "url", "note"])
    kind = lambda m: "worked out" if m["level"] == "worked" else "recorded"; spot = lambda m: "worked out" if m["spot"] == "worked" else "from the record"
    for m in E["hours"]["marks"]:
        s = src.get(m["src"]) or {}; w.writerow([m["id"], m["iso"], m["said"], kind(m), spot(m), m["how"], m["place"], *m["c"], m["run"], m["km"], m.get("near", ""), m["q"], m.get("tr", ""), s.get("title", ""), m["page"], s.get("url", ""), m["note"]])
    open(f"{SITE}/export/pedro-i-voyages.csv", "w", encoding="utf-8-sig", newline="").write(f.getvalue())
    F = montagem.feature
    feats = [F("Point", m["c"], kind="moment at sea", id=m["id"], day=m["iso"], day_is=kind(m), place_is=spot(m), place=m["place"], how=m["how"], words=m["q"]) for m in E["hours"]["marks"]] \
        + [F("Point", s["c"], kind="stop", id=s["id"], n=s["n"], day=s["lo"], grade=s["grade"], title=s["title"], what=s["what"], limits=s["limits"]) for s in E["stops"]] + [F("LineString", r["coords"], kind="way", id=r["id"], mode=r["mode"], name=r["name"]) for r in E["hours"]["runs"]] \
        + [F("LineString", r["band"], kind="where eight in ten of the other ships passed", id=r["id"]) for r in E["hours"]["runs"] if "band" in r]
    json.dump({"type": "FeatureCollection", "features": feats}, open(f"{SITE}/export/pedro-i.geojson", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    files = {l: "trail-pedro-i.json" if l == "en" else f"trail-pedro-i.{l}.json" for l in LANGS}; T = {l: trail(l) for l in LANGS}
    for l in LANGS:
        json.dump(T[l], open(f"{SITE}/{files[l]}", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    export(T); montar_pessoas.export(ID, T["en"]); montagem.register(ROOT, 3.5, id=ID, person="Dom Pedro I", years="1798 to 1834", file=files["en"], languages=files)
    print(len(T["en"]["stops"]), "stops,", len(T["en"]["hours"]["marks"]), "moments at sea,", sum(g["close"] for g in T["en"]["legs"]), "ways drawn;", FIG["gaps"]["en"], "without a record;", round(os.path.getsize(f"{SITE}/{files['en']}") / 1e6, 2), "MB")
