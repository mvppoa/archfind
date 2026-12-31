"""The shapes of the railway, of the carriage road and the points named in the diary, for Dom Pedro II's three journeys,
from OpenStreetMap through the public Overpass service. Asked for once and kept in trail/pedro/download/; an answer that is
already there is not asked for again. OpenStreetMap shows today's lines: the dates are not in it and are added by hand,
with their sources, in trail/pedro-ii.json. Data (c) OpenStreetMap contributors, ODbL 1.0.

    .venv/Scripts/python.exe -X utf8 tools/baixar_linhas_pedro.py
"""
import datetime, hashlib, json, os, sys, urllib.parse
from common import ROOT, get

OUT = f"{ROOT}/trail/pedro/download"
SERVICE = "https://overpass-api.de/api/interpreter"
BOX = "-23.0,-44.1,-21.0,-42.9"          # south, west, north, east: Rio to Barbacena
QUERIES = {
    "osm-railways.json": f"""[out:json][timeout:180];
(way["railway"~"^(rail|narrow_gauge|disused|abandoned|razed|dismantled|preserved)$"]({BOX});
 way["disused:railway"]({BOX}); way["abandoned:railway"]({BOX}); way["razed:railway"]({BOX}););
out tags geom;""",
    "osm-stations.json": f"""[out:json][timeout:180];
(nwr["railway"~"^(station|halt|stop)$"]({BOX}); nwr["disused:railway"~"^(station|halt)$"]({BOX}); nwr["abandoned:railway"~"^(station|halt)$"]({BOX});
 nwr["historic"="railway_station"]({BOX}); nwr["building"="train_station"]({BOX}););
out tags center;""",
    "osm-carriage-road.json": f"""[out:json][timeout:180];
(way["highway"]["name"~"Uni[aã]o.{{0,3}}e.{{0,3}}Ind[uú]stria",i]({BOX}); way["highway"]["alt_name"~"Uni[aã]o.{{0,3}}e.{{0,3}}Ind[uú]stria",i]({BOX});
 way["highway"]["old_name"~"Uni[aã]o.{{0,3}}e.{{0,3}}Ind[uú]stria",i]({BOX}););
out tags geom;""",
    # the stretches where today's map no longer calls the road by its old name: Posse to the Paraibuna, and the two towns at its ends
    "osm-roads.json": """[out:json][timeout:60];
(way["highway"~"^(trunk|primary|secondary|tertiary|unclassified)$"](-22.26,-43.25,-22.00,-43.03);
 way["highway"~"^(primary|secondary|tertiary|residential)$"](-22.52,-43.20,-22.46,-43.16);
 way["highway"~"^(trunk|primary|secondary|tertiary|unclassified)$"](-21.80,-43.40,-21.74,-43.33););
out tags geom;""",
    # what joins the named stretches: the motorway laid on the old road along the Piabanha, slip roads, and the streets of the small towns
    "osm-links.json": """[out:json][timeout:60];
(way["highway"~"^(motorway|motorway_link|trunk_link|primary_link|secondary_link|tertiary_link)$"](-22.48,-43.40,-21.74,-43.05);
 way["highway"~"^(primary|secondary|tertiary|residential)$"](-22.48,-43.19,-22.40,-43.12);
 way["highway"~"^(trunk|primary|secondary|tertiary|unclassified|residential)$"](-22.04,-43.34,-21.94,-43.19);
 way["highway"~"^(trunk|primary|secondary|tertiary|unclassified|residential)$"](-21.90,-43.34,-21.78,-43.30););
out tags geom;""",
    # the rivers the diary names at its bridges
    "osm-rivers.json": """[out:json][timeout:60];
way["waterway"="river"]["name"~"Piabanha|Paraibuna|Para[ií]ba do Sul|Bonsucesso|Preto"](-22.55,-43.45,-21.70,-43.00);
out tags geom;""",
    "osm-places.json": f"""[out:json][timeout:180];
node["place"~"^(city|town|village|suburb|hamlet|quarter|neighbourhood|locality)$"]["name"]({BOX});
out tags center;""",
}


def main():
    os.makedirs(OUT, exist_ok=True)
    log, bad = {}, 0
    for name, q in QUERIES.items():
        path = f"{OUT}/{name}"
        if not os.path.exists(path):
            data = get(SERVICE + "?" + urllib.parse.urlencode({"data": q}), gap=6.0, timeout=240)
            d = json.loads(data)
            if d.get("remark"):
                print(f"FAILED {name}: the service says: {d['remark']}"); bad += 1
                continue
            with open(path, "wb") as f:
                f.write(data)
        raw = open(path, "rb").read(); d = json.loads(raw)
        log[name] = dict(service=SERVICE, query=q, elements=len(d["elements"]), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
                         data_of=d.get("osm3s", {}).get("timestamp_osm_base", ""), licence="Open Database License 1.0, (c) OpenStreetMap contributors",
                         fetched=datetime.date.today().isoformat())
        print(f"{name}: {len(d['elements'])} elements, {len(raw) / 1e6:.2f} MB, data of {log[name]['data_of']}")
    json.dump(log, open(f"{OUT}/osm.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
