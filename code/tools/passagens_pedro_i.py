"""The passages of other ships over the two long waters Dom Pedro I crossed, picked from CLIWOC 2.1 (trail/pedro/download/cliwoc21-data.zip) and kept small in trail/pedro-i/passages.json
for tools/linhas_pedro_i.py. The big database is unpacked beside it once. Usage: python -I tools/passagens_pedro_i.py"""
import json, os, shutil, sqlite3, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from datetime import date
import rotas as R, vapor as V
from common import ROOT
BIG = f"{ROOT}/trail/pedro-i/work/cliwoc21.gpkg"
WATERS = {"south": dict(start=(-24, 27, -9, 40), end=(-40, -16, -28, -9.9), months=(11, 12, 1, 2), most=80),          # from Madeira and the Canaries to off Bahia, November to February
          "home": dict(start=(-46, -28, -36, -20), end=(-42, 36, -15, 44), months=range(1, 13), most=70)}          # from the waters of Rio to those of the Azores, any month: there are few

PACES = {          # sea miles a day made good by sailing ships between two waters: (first box, second box, months, days at most)
    "canaries": ((-20, 32, -14, 36), (-21, 24, -14, 28.5), (11, 12, 1), 30), "bahia": ((-34, -10, -26, -4), (-40, -16, -36.5, -10), range(1, 13), 20),
    "rio": ((-46, -26, -36, -20), (-36, -20, -20, -14), range(1, 13), 40), "channel": ((-36, 36, -22, 42), (-12, 47, -3, 51.5), range(3, 8), 60)}


def noons():
    if not os.path.exists(BIG):
        with zipfile.ZipFile(f"{ROOT}/trail/pedro/download/cliwoc21-data.zip") as z, z.open("cliwoc21.gpkg") as f, open(BIG, "wb") as o:
            shutil.copyfileobj(f, o)
    c = sqlite3.connect(f"file:{BIG}?mode=ro", uri=True)
    for s, n, y, m, d, la, lo in c.execute("select ShipName, Nationality, Year, Month, Day, avg(latitude), avg(longitude) from CLIWOC21 where latitude between -30 and 52 and longitude between -60 and 5 group by 1, 2, 3, 4, 5"):
        try:
            yield f"{s} ({(n or 'nation unknown').lower()})", date(int(y), int(m), int(d)).toordinal(), round(la, 2), round(lo, 2)
        except (TypeError, ValueError):
            continue          # a day that is no day: the logbook or its copy is wrong


if __name__ == "__main__":
    N, out = list(noons()), {}
    for k, w in WATERS.items():
        P = R.passages(N, w["start"], w["end"], w["months"], w["most"]); Q = R.apart(P)
        out[k] = [dict(ship=p["ship"], start=str(date.fromordinal(p["track"][0][0])), track=[[d - p["track"][0][0], la, lo] for d, la, lo in p["track"]]) for p in Q]
        print(k, len(P), "passages,", len(Q), "without those in company")
    pace = {}
    for k, w in PACES.items():
        v = [V.nm([p["track"][0][:0:-1], p["track"][-1][:0:-1]]) / (p["track"][-1][0] - p["track"][0][0]) for p in R.apart(R.passages(N, *w))]
        pace[k] = dict(n=len(v), **{q: round(R.quantile(v, x)) for q, x in (("low", .1), ("median", .5), ("high", .9))}); print(k, pace[k])
    with open(f"{ROOT}/trail/pedro-i/passages.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(dict(source="CLIWOC 2.1", pace=pace, **out), f, separators=(",", ":"))
