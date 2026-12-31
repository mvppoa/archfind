"""Cuts the Roman roads of Britain out of the published file and makes them ready for the site and the trail builders.
Usage: python -I -X utf8 tools/montar_romanas.py        (after tools/baixar_estradas.py has fetched the file)
Reads:  trail/roman/download/itinere_roads.gpkg (read-only), gazetteer/GB-places.txt
Writes: site/public/roman-roads.geojson: every road of the network London stands on, with what the file says of it
Prints: every check it makes (the file is the one published, the roads land on the right towns, the network is in one piece).
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import romanas as r
from baixar_estradas import DEST, MD5, SIZE, check
from montagem import feature, gazetteer
from trilha import miles

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOX = (-8.0, 49.8, 2.1, 59.0)   # Great Britain, with a strip of the French coast that the network check below removes
LONDON = 2643743
# towns that stand on Roman ones: a road named for the Roman town must pass the modern one, or the coordinates were misread
TOWNS = {"Londinium": 2643743, "Venta": 2633858, "Isca": 2649808, "Lindum": 2644487, "Calleva": 2637846}
SOURCE = dict(
    name="Itiner-e", title="A High-Resolution Dataset of Roads of the Roman Empire: Itiner-e static version 2024", version="1.3", published="15 September 2025",
    by="Pau de Soto, Adam Pažout, Tom Brughmans and 17 others", doi="10.5281/zenodo.17122148", url="https://doi.org/10.5281/zenodo.17122148", licence="CC BY 4.0",
    paper="P. de Soto, A. Pažout, T. Brughmans and others, “Itiner-e: A high-resolution dataset of roads of the Roman Empire”, Scientific Data, 6 November 2025",
    paper_url="https://doi.org/10.1038/s41597-025-06140-z", file="itinere_roads.gpkg", bytes=SIZE, md5=MD5, fetched="22 December 2026",
    period="The dataset covers roads in use at some time between about 300 BC and AD 300. It does not say which were still in use later.",
    britain="For Britain the paper says the roads rest mainly on the observations recorded by Ivan Margary (Roman Roads in Britain), with roads in the south-east Midlands "
            "conjectured by the Viatores group; both were drawn for the computer by M. C. Bishop, and some stretches were joined by straight lines to make one network. "
            "In the file the British roads cite “Margary 1955” or nothing.",
    certainty={"Certain": "Well documented and drawn to within 50 m in mountains, 200 m on plains. No road of Britain has this mark in the file.",
               "Conjectured": "A road the sources identify, drawn less exactly because the sources document its line less well.",
               "Hypothetical": "A road identified but not located, or only supposed to have existed."})

problems = check(DEST)
if problems:
    raise SystemExit("ERROR: the roads file is not the one published: " + "; ".join(problems))
print(f"FILE {DEST}\n  {SIZE} bytes, MD5 {MD5}: the file Zenodo lists")

roads = r.read(DEST, BOX)
net = r.RoadNet(roads)
geo = gazetteer(ROOT, {LONDON, *TOWNS.values()})
drawn = net.used()
start, off = net.nearest(geo[LONDON][1])
net.keep(net.joined_to(start))
kept = sorted(net.used())
stubs, apart = [x for i, x in enumerate(roads) if i not in drawn], [roads[i] for i in sorted(drawn - set(kept))]
print(f"\nROADS\n  {len(roads)} lines touch the box {BOX}; {len(kept)} are joined to the road {off:.2f} miles from London's marker")
print(f"  left out, under a metre long: {len(stubs)} lines, {sum(miles(x['line']) for x in stubs) * 1609.344:.1f} metres in all")
print(f"  left out, not joined to that network: {len(apart)} lines, {sum(miles(x['line']) for x in apart):.0f} miles, between {min(p[1] for x in apart for p in x['line']):.2f} and {max(p[1] for x in apart for p in x['line']):.2f} north, "
      f"citing {sorted({x['books'] or 'nothing' for x in apart})[:3]}")
if any(x["books"].startswith("Margary") for x in apart):
    problems.append("a road citing Margary is not joined to the network of Britain")
roads = [roads[i] for i in kept]

print("\nCHECK: a road named for a Roman town passes the town that stands there today")
for needle, gid in TOWNS.items():
    named = [x for x in roads if needle in x["name"]]
    if not named:
        problems.append(f"no road is named for {needle}")
        continue
    mi = r.RoadNet(named).nearest(geo[gid][1])[1]
    print(f"  {needle:10} {len(named):3} roads; the nearest passes {mi:.2f} miles from {geo[gid][0]}")
    if mi > 1.5:
        problems.append(f"the roads named for {needle} pass {mi:.1f} miles from {geo[gid][0]}: the coordinates may be misread")

count = lambda key: {k: dict(lines=sum(x[key] == k for x in roads), miles=round(sum(miles(x["line"]) for x in roads if x[key] == k))) for k in sorted({x[key] for x in roads})}
by_sure, by_rank, total = count("certainty"), count("rank"), round(sum(miles(x["line"]) for x in roads))
for k in by_sure:
    if k not in SOURCE["certainty"]:
        problems.append(f"the file marks roads {k!r}, a word the paper does not define")
print(f"\nNETWORK\n  {len(roads)} lines, {total} miles, in one piece\n  by certainty: {by_sure}\n  by rank: {by_rank}\n  citing: { {k: sum(x['books'] == k for x in roads) for k in sorted({x['books'] for x in roads})} }")
SOURCE["britain"] += (f" Of the {len(roads):,} lines used here, {by_sure.get('Conjectured', {}).get('lines', 0):,} are marked conjectured and {by_sure.get('Hypothetical', {}).get('lines', 0):,} hypothetical; none is marked certain."
                      f" {len(stubs)} lines under a metre long were left out.")
notes = {x["note"] for x in roads if x["certainty"] == "Hypothetical"}
if len(notes) == 1 and "" not in notes:
    SOURCE["certainty"]["Hypothetical"] += f" In Britain every such line carries the note “{notes.pop()}”."
if "Certain" in by_sure:
    problems.append("a road of Britain is marked certain, which the page says none is")

fc = [feature("LineString", [[round(v, 6) for v in p] for p in x["line"]], id=f"{x['fid']}-{x['part']}", name=x["name"], rank=x["rank"], certainty=x["certainty"], itinerary=x["itinerary"],
              drawn_by=x["by"], cites=x["books"], note=x["note"], miles=round(miles(x["line"]), 1)) for x in roads]
out = f"{ROOT}/site/public/roman-roads.geojson"
json.dump({"type": "FeatureCollection", "name": "Roman roads of Britain, from Itiner-e", "source": SOURCE, "box": BOX, "miles": total, "by_certainty": by_sure, "by_rank": by_rank, "features": fc},
          open(out, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
back = r.RoadNet([dict(name=f["properties"]["name"], certainty=f["properties"]["certainty"], line=f["geometry"]["coordinates"]) for f in json.load(open(out, encoding="utf-8"))["features"]])
if len(back.joined_to(next(iter(back.adj)))) != len(back.adj):
    problems.append("read back from the file written, the roads no longer make one network")
print(f"\nWROTE roman-roads.geojson ({os.path.getsize(out) // 1024} KB)")
print("PROBLEMS:" if problems else "No problems found.")
for p in problems:
    print("  -", p)
