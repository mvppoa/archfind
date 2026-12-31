"""Fetches the one file of Roman roads that the trails use, and nothing else.
Usage: python -I tools/baixar_estradas.py
File:  itinere_roads.gpkg from "A High-Resolution Dataset of Roads of the Roman Empire: Itiner-e static version 2024",
       version 1.3, Zenodo record 17122148, doi 10.5281/zenodo.17122148. A GeoPackage: a database of lines, not a program.
Kept:  trail/roman/download/itinere_roads.gpkg, in a folder of its own with no scripts beside it.
Checks the size and the MD5 sum against the ones Zenodo publishes for the file, and that it is the kind of file it says it is.
"""
import hashlib, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, download

URL = "https://zenodo.org/api/records/17122148/files/itinere_roads.gpkg/content"
SIZE, MD5 = 33619968, "3e2d318978e42dd551301f739e0d9a16"  # as listed by Zenodo on 22 December 2026
DEST = os.path.join(ROOT, "trail", "roman", "download", "itinere_roads.gpkg")


def check(path):
    """Problems with the file at path: an empty list means it is the file Zenodo lists."""
    out, h = [], hashlib.md5()
    with open(path, "rb") as f:
        head = f.read(100)
        f.seek(0)
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    if os.path.getsize(path) != SIZE:
        out.append(f"size is {os.path.getsize(path)} bytes, Zenodo lists {SIZE}")
    if h.hexdigest() != MD5:
        out.append(f"MD5 is {h.hexdigest()}, Zenodo lists {MD5}")
    if head[:16] != b"SQLite format 3\x00":
        out.append("it does not begin as a database file")
    elif head[68:72] != b"GPKG":
        out.append("it is a database but not marked as a GeoPackage")
    return out


if __name__ == "__main__":
    if os.path.exists(DEST):
        print("already here:", DEST)
    else:
        n = download(URL, DEST, gap=1, max_bytes=SIZE + 1)
        if n is None:
            raise SystemExit("ERROR: the server sent more than the listed size; the partial file was set aside as .toobig")
        print(f"fetched {n} bytes to {DEST}")
    bad = check(DEST)
    if bad:
        os.replace(DEST, DEST + ".rejected")
        raise SystemExit("ERROR: the file is not the one Zenodo lists and was set aside as .rejected: " + "; ".join(bad))
    print(f"OK: {SIZE} bytes, MD5 {MD5}, a GeoPackage database")
