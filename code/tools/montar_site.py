"""Builds site/public/data.json for the viewer from the pilot results.
Usage: .venv python tools/montar_site.py
"""
import csv, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from georef import Affine, TPS, load, loo, merc, unmerc
from ligar import SEED
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = ROOT + "/piloto"
CAT = {r["lista"]: r for r in csv.DictReader(open(ROOT + "/catalogo/mapas.csv", encoding="utf-8"))}
CAT.update({r["imagem_iiif"].split("~1~")[-1]: r for r in list(CAT.values()) if r["imagem_iiif"]})
rows = {r["imagem_iiif"].split("~1~")[-1]: r for r in csv.DictReader(open(ROOT + "/catalogo/mapas.csv", encoding="utf-8")) if r["imagem_iiif"]}
IDS = dict(re.findall(r'"([\w-]+)": "(\d+~\d+)"', open(ROOT + "/tools/piloto_baixar.py", encoding="utf-8").read()))
TITLE = {"1525-tabula-nova": ("Tabula nova Hyberniae, Angliae et Scotiae", "after Ptolemy"), "1570-ortelius": ("Angliae, Scotiae et Hiberniae descriptio", "Abraham Ortelius"),
         "1648-sanson": ("Isles Britanniques", "Nicolas Sanson"), "1665-blaeu-westmoria": ("Westmoria Comitatus", "Joan Blaeu"),
         "1676-speed-england": ("The Kingdome of England", "John Speed"), "1787-cary-south-britain": ("South Britain", "John Cary"),
         "1895-os-london-iv-62": ("London, Sheet IV.62 (Leyton)", "Ordnance Survey"), "1896-os-201-banbury": ("Sheet 201, Banbury", "Ordnance Survey")}
HOW = {"tps": "Median distance between known points and where the map puts them, leaving each point out in turn."}
Image = __import__("PIL.Image", fromlist=["Image"]); Image.MAX_IMAGE_PIXELS = None

# share of sampled automatic links that looked right when compared by eye with the map image (one AI reviewer)
SAMPLE = {"1570-ortelius": {"strong": "49 of 54", "possible": "about 4 in 10"}, "1676-speed-england": {"strong": "52 of 54", "possible": "about 2 in 3"},
          "1665-blaeu-westmoria": {"strong": "53 of 54"}, "1787-cary-south-britain": {"strong": "53 of 54"}}
maps, places = [], {}
for name, iid in IDS.items():
    W, H = Image.open(f"{P}/img/{name}.jpg").size
    r, yr = rows[iid], int(name[:4])
    m = dict(id=name, year=yr, title=TITLE[name][0], author=TITLE[name][1], iiif=r["imagem_iiif"], page=r["pagina"], list_no=r["lista"], w=W, h=H, licence=r["licenca"])
    ann = f"{P}/anot/{name}.json"
    f = None
    names = json.load(open(f"{P}/final/{name}.json", encoding="utf-8")) if os.path.exists(f"{P}/final/{name}.json") else []
    if name in SEED:
        s = np.array(SEED[name], float); px, ll = s[:, :2], s[:, 2:]
        m.update(points=4, points_from="corners read off the printed latitude and longitude scale", error_km=None)
        mask = [(1183, 1224), (11865, 1224), (11865, 8391), (1183, 8391)]
        kind = "polynomial"
    elif os.path.exists(ann):
        px, ll = load(ann)
        d = json.load(open(ann, encoding="utf-8")); d = d.get("items", [d])[0]
        mask = [tuple(map(float, p.split(","))) for p in re.search(r'points="([^"]+)"', d["target"]["selector"]["value"])[1].split()]
        kind = "thinPlateSpline" if len(px) >= 8 else "polynomial"
        e = loo(TPS if len(px) >= 8 else Affine, px, ll)
        m.update(points=len(px), points_from="public control points from Allmaps", error_km=round(float(np.median(e)), 3), error_max_km=round(float(e.max()), 3))
    if name == "1787-cary-south-britain":
        # five public points are too few: fit a smooth surface through them plus the linked town names, then resample it on a grid
        L = [o for o in names if o["conf"] == "high"]
        a = np.array([[o["x"], o["y"]] for o in L], float); b = merc(np.array([o["lon"] for o in L]), np.array([o["lat"] for o in L]))
        M = merc(ll[:, 0], ll[:, 1]); k = np.cos(np.radians(ll[:, 1])); e = []
        for i in range(len(px)):
            q = [j for j in range(len(px)) if j != i for _ in range(1)]
            e.append(np.linalg.norm(TPS(np.r_[px[q], a], np.r_[M[q], b], 3)(px[i:i + 1])[0] - M[i]) * k[i])
        g = TPS(np.r_[px, a], np.r_[M, b], 3)
        mask = [(v * 6.188, w * 6.188) for v, w in ((87, 141), (780, 139), (781, 1003), (90, 1009))]  # neatline, leaving out the atlas page
        x0, y0 = np.min(mask, 0); x1, y1 = np.max(mask, 0)
        px = np.array([(x, y) for x in np.linspace(x0, x1, 6) for y in np.linspace(y0, y1, 7)]); ll = unmerc(g(px)); kind = "thinPlateSpline"
        m.update(points=5 + len(L), points_from=f"5 public points from Allmaps plus {len(L)} linked town names", error_km=round(float(np.median(e)), 1), error_max_km=round(float(max(e)), 1))
    if name != "1525-tabula-nova":
        f = (TPS if kind == "thinPlateSpline" else Affine)(px, merc(ll[:, 0], ll[:, 1]))
        gx, gy = np.meshgrid(np.linspace(*np.array([min(p[0] for p in mask), max(p[0] for p in mask)]), 40), np.linspace(min(p[1] for p in mask), max(p[1] for p in mask), 40))
        q = np.c_[gx.ravel(), gy.ravel()]; J1, J2 = f(q + [1, 0]) - f(q), f(q + [0, 1]) - f(q)
        det = J1[:, 0] * J2[:, 1] - J1[:, 1] * J2[:, 0]
        m["folded"] = round(float((det > 0).mean()), 3)  # image y points down, so a sane map has det < 0
        m["annotation"] = {"@context": ["http://iiif.io/api/extension/georef/1/context.json", "http://iiif.io/api/presentation/3/context.json"], "id": "local:" + name, "type": "Annotation", "motivation": "georeferencing",
                           "target": {"type": "SpecificResource", "source": {"id": m["iiif"], "type": "ImageService2", "width": W, "height": H},
                                      "selector": {"type": "SvgSelector", "value": f'<svg width="{W}" height="{H}"><polygon points="{" ".join(f"{x:.0f},{y:.0f}" for x, y in mask)}" /></svg>'}},
                           "body": {"type": "FeatureCollection", "transformation": {"type": kind, **({"options": {"order": 1}} if kind == "polynomial" else {})},
                                    "features": [{"type": "Feature", "properties": {"resourceCoords": [round(float(a), 1), round(float(b), 1)]}, "geometry": {"type": "Point", "coordinates": [round(float(c), 6), round(float(d), 6)]}} for (a, b), (c, d) in zip(px, ll)]}}
        c = unmerc(f(np.array(mask, float))); m["bbox"] = [round(float(v), 4) for v in (*c.min(0), *c.max(0))]
    n = dict(confirmed=0, likely=0, unidentified=0, feature=0)
    for o in names:
        st = "feature" if o["kind"] == "feature" else {"high": "confirmed", "medium": "likely"}.get(o["conf"], "unidentified")
        n[st] += 1
        rec = [name, o["text"], round(o["x"]), round(o["y"]), round(o["w"]), st[0], o["check"][0]]
        if "gid" in o:
            places.setdefault(o["gid"], dict(id=o["gid"], n=o["place"], c=[o["lon"], o["lat"]], p=o["pop"], cc=o["cc"], m=[]))["m"].append(rec)
        else:
            c = unmerc(f(np.array([[o["x"], o["y"]]], float)))[0].round(4).tolist() if f else None
            places[f"u{len(places)}"] = dict(id=None, n=o.get("place") or None, c=c, p=0, cc="", m=[rec])
    m["counts"] = n; m["sample"] = SAMPLE.get(name)
    maps.append(m)
    print(name, m.get("error_km"), "max", m.get("error_max_km"), "folded", m.get("folded"), m.get("bbox"), n)
maps.sort(key=lambda m: m["year"])
os.makedirs(ROOT + "/site/public", exist_ok=True)
json.dump(dict(maps=maps, places=list(places.values())), open(ROOT + "/site/kept/data.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print("places", len(places), "named on 2+ maps", sum(len({x[0] for x in p["m"]}) > 1 for p in places.values()), os.path.getsize(ROOT + "/site/kept/data.json") // 1000, "KB")
