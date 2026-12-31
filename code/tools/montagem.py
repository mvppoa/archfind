"""What the trail builders share: places from the gazetteer, an old map made ready to lay under a trail,
and the list of people the site offers. Used by tools/montar_trilha.py and tools/montar_alfred.py.
"""
import json, os, re, time
import numpy as np
from PIL import Image
from georef import TPS, load, loo, merc, unmerc
Image.MAX_IMAGE_PIXELS = None


def gazetteer(root, ids):
    """{GeoNames id: (name, [lon, lat])} for the ids asked for."""
    out = {}
    for l in open(f"{root}/gazetteer/GB-places.txt", encoding="utf-8"):
        c = l.split("\t", 6)
        if int(c[0]) in ids:
            out[int(c[0])] = (c[1], [round(float(c[5]), 5), round(float(c[4]), 5)])
    return out


def feature(geom, coords, **props):
    return {"type": "Feature", "geometry": {"type": geom, "coordinates": coords}, "properties": props}


def overlay(root, row, name, title, author):
    """An old map of the collection with public control points, ready for the site: its typical error
    (each point left out in turn) and a georeference annotation the map layer can draw."""
    W, H = Image.open(f"{root}/piloto/img/{name}.jpg").size
    px, ll = load(f"{root}/piloto/anot/{name}.json")
    d = json.load(open(f"{root}/piloto/anot/{name}.json", encoding="utf-8")); d = d.get("items", [d])[0]
    mask = [tuple(map(float, p.split(","))) for p in re.search(r'points="([^"]+)"', d["target"]["selector"]["value"])[1].split()]
    e = loo(TPS, px, ll)
    f = TPS(px, merc(ll[:, 0], ll[:, 1]))
    c = unmerc(f(np.array(mask, float)))
    ann = {"@context": ["http://iiif.io/api/extension/georef/1/context.json", "http://iiif.io/api/presentation/3/context.json"], "id": "local:" + name, "type": "Annotation", "motivation": "georeferencing",
           "target": {"type": "SpecificResource", "source": {"id": row["imagem_iiif"], "type": "ImageService2", "width": W, "height": H},
                      "selector": {"type": "SvgSelector", "value": f'<svg width="{W}" height="{H}"><polygon points="{" ".join(f"{x:.0f},{y:.0f}" for x, y in mask)}" /></svg>'}},
           "body": {"type": "FeatureCollection", "transformation": {"type": "thinPlateSpline"},
                    "features": [{"type": "Feature", "properties": {"resourceCoords": [round(float(x), 1), round(float(y), 1)]}, "geometry": {"type": "Point", "coordinates": [round(float(u), 6), round(float(v), 6)]}} for (x, y), (u, v) in zip(px, ll)]}}
    return dict(id=name, year=int(name[:4]), title=title, full_title=row["titulo"].split(" (to accompany)")[0], author=author, page=row["pagina"], list_no=row["lista"], iiif=row["imagem_iiif"],
                points=len(px), error_km=round(float(np.median(e)), 2), error_max_km=round(float(e.max()), 2), bbox=[round(float(v), 4) for v in (*c.min(0), *c.max(0))], annotation=ann)


def register(root, order, **entry):
    """Adds or renews one person in site/public/trails.json, the list the site's person picker reads. Builds that run side by side take turns by a lock file."""
    path = f"{root}/site/public/trails.json"; lock, end = path + ".lock", time.time() + 60
    while True:
        try: os.close(os.open(lock, os.O_CREAT | os.O_EXCL)); break
        except (FileExistsError, PermissionError):
            if time.time() > end: raise SystemExit(f"{lock} has been there for a minute: another build holds the list, or one died. Delete it if none is running.")
            time.sleep(0.02)
    try:
        people = []
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f: people = json.load(f)
        people = [p for p in people if p["id"] != entry["id"]] + [dict(entry, order=order)]
        people.sort(key=lambda p: p["order"])
        with open(path + ".new", "w", encoding="utf-8") as f: json.dump(people, f, ensure_ascii=False, indent=1)
        os.replace(path + ".new", path)
    finally: os.remove(lock)
    return people
