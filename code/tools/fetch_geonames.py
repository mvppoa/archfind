"""Downloads GeoNames (CC BY 4.0) places and alternate names for Britain, Ireland and neighbours.
Usage: python -I tools/fetch_geonames.py
"""
import os, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, download
G = os.path.join(ROOT, "gazetteer")
B = "https://download.geonames.org/export/dump/"
for cc in ("GB", "IE", "IM", "JE", "GG", "FR", "BE"):
    for sub, tag in (("", "places"), ("alternatenames/", "alt")):
        dest = os.path.join(G, f"{cc}-{tag}.txt")
        if os.path.exists(dest):
            continue
        z = dest + ".zip"
        download(f"{B}{sub}{cc}.zip", z, gap=1)
        with zipfile.ZipFile(z) as a, open(dest, "wb") as f:
            f.write(a.read(cc + ".txt"))
        print(cc, tag, sum(1 for _ in open(dest, encoding="utf-8")), "rows", flush=True)
