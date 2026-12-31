"""Fetches the ground heights that Liu Bang's roads are laid over, and nothing else. Approved by the owner on 24 December 2026 (about 325 files, 30 MB).
Usage: python -I -X utf8 tools/baixar_relevo_china.py
Files: Terrain Tiles, open data on Amazon, zoom 9, "terrarium" PNG pictures whose colours are heights, for 105.5 to 118.9 E and 31.9 to 41 N.
Kept:  trail/liu_bang/heights/<x>_<y>.png, a folder with no scripts in it. Six at a time; a file already here is not fetched again.
"""
import os, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, get
URL = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/9/{}/{}.png"
DEST = os.path.join(ROOT, "trail", "liu_bang", "heights")


def one(t):
    p = os.path.join(DEST, f"{t[0]}_{t[1]}.png")
    if os.path.exists(p):
        return 0
    b = get(URL.format(*t), gap=0, timeout=30)
    if b[:8] != b"\x89PNG\r\n\x1a\n" or b[16:24] != b"\x00\x00\x01\x00\x00\x00\x01\x00" or len(b) > 400_000:
        raise SystemExit(f"{t}: not a 256 by 256 PNG of the size expected")
    with open(p + ".part", "wb") as f:
        f.write(b)
    os.replace(p + ".part", p); return len(b)


if __name__ == "__main__":
    os.makedirs(DEST, exist_ok=True); T = [(x, y) for x in range(406, 425) for y in range(192, 209)]
    with ThreadPoolExecutor(6) as ex:
        n = list(ex.map(one, T))
    print(len(T), "files,", sum(1 for v in n if v), "new,", round(sum(n) / 1e6, 1), "MB")
