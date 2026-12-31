"""Fetches the files the owner approved on 23 December 2026 for the proof of Dom Pedro II's trail, and nothing else.
Usage: python -I -X utf8 tools/baixar_pedro.py
Files: 42 diary volumes (Museu Imperial), two maps and a coast chart (Wikimedia Commons), two elevation tiles
       (Copernicus GLO-30 on Amazon's open data store) and the world's land outline (Natural Earth).
Kept:  the diaries in documents/dom_pedro_ii/diaries/pdf/, the rest in trail/pedro/download/; no scripts beside them.
Each file is checked for size and kind (and SHA-1 where Commons publishes it). One that fails is set aside as .rejected.
The list with addresses, sizes, SHA-256 sums and licences is written to trail/pedro/download/files.json.
"""
import datetime, hashlib, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, download

PDFS = os.path.join(ROOT, "documents", "dom_pedro_ii", "diaries", "pdf")
MAPS = os.path.join(ROOT, "trail", "pedro", "download")
COMMONS = "https://upload.wikimedia.org/wikipedia/commons/"
DEM = "https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_{0}_00_W044_00_DEM/Copernicus_DSM_COG_10_{0}_00_W044_00_DEM.tif"
HEAD = {"pdf": b"%PDF-", "jpg": b"\xff\xd8\xff", "zip": b"PK\x03\x04", "tif": b"II*\x00"}
ACTIVE = ["/JavaScript", "/JS", "/OpenAction", "/Launch", "/EmbeddedFile", "/RichMedia", "/AA"]

FILES = [dict(kind="pdf", dest=os.path.join(PDFS, f"VOL{n:02d}.pdf"),
              url=f"https://museuimperial.museus.gov.br/wp-content/uploads/2020/09/VOL{n:02d}.pdf",
              title=f"Diário do Imperador D. Pedro II, volume {n}", source="Museu Imperial, Petrópolis",
              licence="Pedro II's words are in the public domain (he died in 1891); the editors' notes may not be")
         for n in range(1, 43)] + [
    dict(kind="jpg", size=6463821, sha1="0ec55db5b055cfd9142631e7faed34b4737f58fe",
         dest=os.path.join(MAPS, "railways-brazil-1875.jpg"), url=COMMONS + "3/3c/Brazil_Estradas_de_Ferro.jpg",
         title="Brazil: Estradas de Ferro, 1875", source="Leibniz-Institut für Länderkunde, by Wikimedia Commons", licence="CC0"),
    dict(kind="jpg", size=17730803, sha1="688fa9bd8c63834a23c3519b9eb61a864a52095a",
         dest=os.path.join(MAPS, "rio-minas-sao-paulo-c1870.jpg"),
         url=COMMONS + "a/aa/Carta_De_Parte_Das_Provincias_Do_Rio_De_Janeiro%2C_Minas_Geraes_E_S._Paulo.jpg",
         title="Carta de parte das provincias do Rio de Janeiro, Minas Geraes e S. Paulo, about 1870",
         source="Leibniz-Institut für Länderkunde, by Wikimedia Commons", licence="CC0"),
    dict(kind="jpg", size=20874263, sha1="e7c95ad1000d95c3183d07da05094c47bb579066",
         dest=os.path.join(MAPS, "coasts-of-brasil-laurie-1861.jpg"),
         url=COMMONS + "4/4e/Laurie%27s_General_Chart_of_the_Coasts_of_Brasil_commonwealth_5138jp45w%2C_Published_1861.jpg",
         title="Laurie's General Chart of the Coasts of Brasil, by John Purdy and Alexander Findlay, 1861",
         source="Digital Commonwealth, item 5138jp45w, by Wikimedia Commons", licence="public domain"),
    dict(kind="tif", size=44626950, dest=os.path.join(MAPS, "copernicus-S22W044.tif"), url=DEM.format("S22"),
         title="Copernicus DEM GLO-30, tile S22 W044", source="Copernicus, by the AWS open data store",
         licence="free with credit to the Copernicus programme (DLR, Airbus, ESA)"),
    dict(kind="tif", size=46007904, dest=os.path.join(MAPS, "copernicus-S23W044.tif"), url=DEM.format("S23"),
         title="Copernicus DEM GLO-30, tile S23 W044", source="Copernicus, by the AWS open data store",
         licence="free with credit to the Copernicus programme (DLR, Airbus, ESA)"),
    dict(kind="zip", size=3269070, dest=os.path.join(MAPS, "ne_10m_land.zip"),
         url="https://naciscdn.org/naturalearth/10m/physical/ne_10m_land.zip",
         title="Natural Earth 1:10m land", source="Natural Earth", licence="public domain"),
]


def problems(path, f):
    """What is wrong with the file at path: an empty list means it is what was asked for."""
    with open(path, "rb") as h:
        data = h.read()
    out = []
    if not data.startswith(HEAD[f["kind"]]):
        out.append(f"it does not begin as a {f['kind']}")
    elif f["kind"] == "pdf" and b"%%EOF" not in data[-2048:]:
        out.append("the pdf is cut short")
    if f.get("size") and len(data) != f["size"]:
        out.append(f"size is {len(data)} bytes, the source lists {f['size']}")
    if f.get("sha1") and hashlib.sha1(data).hexdigest() != f["sha1"]:
        out.append("its SHA-1 sum is not the one the source lists")
    return out


def active_content(path):
    """Marks in a PDF that could start something when a viewer opens it. We never open one in a viewer."""
    with open(path, "rb") as h:
        data = h.read()
    return sorted({k for k in ACTIVE if re.search(re.escape(k.encode()) + rb"(?![A-Za-z])", data)})


def main():
    log, bad = [], 0
    for f in FILES:
        if not os.path.exists(f["dest"]):
            n = download(f["url"], f["dest"], gap=1.0, max_bytes=(f.get("size") or 5_000_000) + 1)
            if n is None:
                print("AVISO:", f["url"], "is larger than expected and was not kept", flush=True)
                bad += 1
                continue
        wrong = problems(f["dest"], f)
        if wrong:
            os.replace(f["dest"], f["dest"] + ".rejected")
            print("ERROR:", f["dest"], "was set aside as .rejected:", "; ".join(wrong), flush=True)
            bad += 1
            continue
        with open(f["dest"], "rb") as h:
            data = h.read()
        row = dict(file=os.path.relpath(f["dest"], ROOT).replace("\\", "/"), title=f["title"], source=f["source"], url=f["url"],
                   licence=f["licence"], bytes=len(data), sha256=hashlib.sha256(data).hexdigest(),
                   fetched=datetime.date.fromtimestamp(os.path.getmtime(f["dest"])).isoformat())
        if f["kind"] == "pdf":
            row["active_content"] = active_content(f["dest"])
        log.append(row)
    os.makedirs(MAPS, exist_ok=True)
    with open(os.path.join(MAPS, "files.json"), "w", encoding="utf-8") as h:
        json.dump(log, h, ensure_ascii=False, indent=1)
    print(f"{len(log)} of {len(FILES)} files kept, {sum(r['bytes'] for r in log) / 1e6:.1f} MB; {bad} failed")
    print("PDFs with anything that could start by itself:", {r["file"][-9:]: r["active_content"] for r in log if r.get("active_content")} or "none")
    return bad


if __name__ == "__main__":
    raise SystemExit(1 if main() else 0)
