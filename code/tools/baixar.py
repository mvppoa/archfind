"""Downloads maps of the collection at full resolution (IIIF image tiles from davidrumsey.com)
into piloto/img/<name>.jpg, and their public control points if Allmaps has any.
Usage: python -I tools/baixar.py <name>=<rumsey image id> [...]     e.g. 1665-blaeu-essexia=281533~90053048
The id is the last part of the catalogue's imagem_iiif column, after "RUMSEY~8~1~".
"""
import io, json, os, sys, urllib.error, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, get
from PIL import Image
Image.MAX_IMAGE_PIXELS = None

BASE = "https://www.davidrumsey.com/luna/servlet/iiif/"
P = os.path.join(ROOT, "piloto")

for arg in sys.argv[1:]:
    name, i = arg.split("=")
    rid = "RUMSEY~8~1~" + i
    ann = os.path.join(P, "anot", name + ".json")
    if not os.path.exists(ann) and not os.path.exists(ann + ".none"):
        u = "https://annotations.allmaps.org/?url=" + urllib.parse.quote(f"{BASE}m/{rid}/manifest", safe="")
        try:
            d = json.loads(get(u, gap=5, tries=2))
            with open(ann, "w", encoding="utf-8") as f:
                json.dump(d, f, indent=1)
            print(name, "public points:", [len(x["body"]["features"]) for x in d.get("items", [d])], flush=True)
        except (urllib.error.HTTPError, RuntimeError) as e:
            open(ann + ".none", "w").close()  # remember, so the API is not asked twice
            print(name, "no public points", getattr(e, "code", e), flush=True)
    dest = os.path.join(P, "img", name + ".jpg")
    if os.path.exists(dest):
        print(name, "already here", flush=True)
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
