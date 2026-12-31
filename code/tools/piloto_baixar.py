"""Downloads the 8 pilot maps at full resolution (IIIF image tiles from davidrumsey.com)
and their public control points (annotations.allmaps.org).
Usage: python -I tools/piloto_baixar.py
"""
import io, json, os, sys, urllib.error, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, get
from PIL import Image
Image.MAX_IMAGE_PIXELS = None

PILOT = {
    "1525-tabula-nova": "335973~90103743", "1570-ortelius": "275234~90048531",
    "1648-sanson": "295140~90066002", "1665-blaeu-westmoria": "281570~90053085",
    "1676-speed-england": "285199~90057872", "1787-cary-south-britain": "307240~90077241",
    "1896-os-201-banbury": "270393~90044823", "1895-os-london-iv-62": "270826~90044323",
}
BASE = "https://www.davidrumsey.com/luna/servlet/iiif/"
P = os.path.join(ROOT, "piloto")

for name, i in PILOT.items():
    rid = "RUMSEY~8~1~" + i
    ann = os.path.join(P, "anot", name + ".json")
    if not os.path.exists(ann):
        u = "https://annotations.allmaps.org/?url=" + urllib.parse.quote(f"{BASE}m/{rid}/manifest", safe="")
        try:
            d = json.loads(get(u, gap=5))
            with open(ann, "w", encoding="utf-8") as f:
                json.dump(d, f, indent=1)
            print(name, "points:", [len(x["body"]["features"]) for x in d.get("items", [d])], flush=True)
        except urllib.error.HTTPError as e:
            print(name, "no public points", e.code, flush=True)
    dest = os.path.join(P, "img", name + ".jpg")
    if os.path.exists(dest):
        continue
    info = json.loads(get(BASE + rid + "/info.json", gap=1))
    W, H, t = info["width"], info["height"], info["tiles"][0]["width"]
    im = Image.new("RGB", (W, H))
    for y in range(0, H, t):
        for x in range(0, W, t):
            w, h = min(t, W - x), min(t, H - y)
            b = Image.open(io.BytesIO(get(f"{BASE}{rid}/{x},{y},{w},{h}/{w},/0/default.jpg", gap=0.7)))
            # the server sometimes rounds an edge tile down by a pixel; anything bigger is an error
            if abs(b.width - w) > 2 or abs(b.height - h) > 2:
                raise SystemExit(f"{name}: tile {x},{y} came back {b.size}, expected {(w, h)}")
            im.paste(b, (x, y))
    im.save(dest + ".part", "JPEG", quality=92)
    os.replace(dest + ".part", dest)
    print(name, W, H, round(os.path.getsize(dest) / 1e6, 1), "MB", flush=True)
print("DONE")
