"""Fetches one file the owner said yes to on 24 December 2026: the register of archaeological sites of IPHAN, Brazil's heritage institute (layer SICG:sitios, 33,044 points, about 29 MB), and nothing else.
Usage: python -I -X utf8 tools/baixar_iphan.py
Kept in trail/pedro/download/iphan-sitios.json, for testing the possible finds only: the points are not shown on the pages. Address, size, SHA-256 sum and licence go to trail/pedro/download/files-iphan.json.
A page that asks for a check in a browser is not worked around: the file is then set aside as .rejected."""
import datetime, hashlib, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, download

URL = "https://geoserver.iphan.gov.br/geoserver/ows?service=WFS&version=2.0.0&request=GetFeature&typeNames=SICG%3Asitios&outputFormat=application%2Fjson"
DEST = os.path.join(ROOT, "trail", "pedro", "download", "iphan-sitios.json")
EXPECTED, LARGEST = 33044, 80_000_000


def problems(data):
    """What is wrong with the file: an empty list means it is the register."""
    if not data.lstrip().startswith(b"{"):
        return ["it is not the data asked for, perhaps a page"]
    try:
        d = json.loads(data)
    except ValueError as e:
        return [f"it is cut short or broken: {e}"]
    n = len(d.get("features", []))
    return ([] if d.get("type") == "FeatureCollection" else ["it is not a collection of places"]) + ([] if abs(n - EXPECTED) < 1500 else [f"it holds {n} places, about {EXPECTED} were expected"])


if __name__ == "__main__":
    if not os.path.exists(DEST):
        if download(URL, DEST, max_bytes=LARGEST) is None:
            raise SystemExit(f"larger than {LARGEST} bytes: set aside")
    with open(DEST, "rb") as f:
        data = f.read()
    if bad := problems(data):
        os.replace(DEST, DEST + ".rejected"); raise SystemExit("; ".join(bad))
    d = json.loads(data)
    json.dump([dict(file=os.path.basename(DEST), url=URL, bytes=len(data), sha256=hashlib.sha256(data).hexdigest(), places=len(d["features"]), title="Sítios arqueológicos, SICG", source="IPHAN, Instituto do Patrimônio Histórico e Artístico Nacional", licence="public data of the Brazilian government; no licence is stated on the layer",
                    fetched=datetime.date.today().isoformat())], open(os.path.join(os.path.dirname(DEST), "files-iphan.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(len(data), "bytes,", len(d["features"]), "places", d.get("crs"))
