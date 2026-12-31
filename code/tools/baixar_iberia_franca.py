"""Fetches the texts for the great people of France, Spain and Portugal, 800 to 1900. the owner said yes on 27 December 2026 to exactly the list in trail/iberia-france/people-and-books.md.
Usage: python -I -X utf8 -B tools/baixar_iberia_franca.py [shelf ...]        or: ... places
Plain text of works out of copyright, from archive.org, to documents/<shelf>/texts/, each checked for size and kind. Addresses, sizes and SHA-256 sums go to documents/<shelf>/files.json.
`places` fetches the eight place name files of GeoNames (CC BY 4.0) to gazetteer/. Nothing is opened or run."""
import io, json, os, re, sys, unicodedata, zipfile
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import baixar_mundo as M
from common import ROOT, download
SHELF = dict(fr1="france_800_to_987", fr2="france_987_to_1328", fr3="france_1328_to_1515", fr4="france_1515_to_1643", fr5="france_1643_to_1900", es1="spain_800_to_1312", es2="aragon_1035_to_1479", es3="spain_1312_to_1700", es4="spain_1700_to_1900", pt1="portugal_1139_to_1580", pt2="portugal_1640_to_1900")
C = json.load(open(os.path.join(ROOT, "trail", "iberia-france", "work", "chosen.json"), encoding="utf-8"))


def name(i, r):
    """A file name that says what the book is: words of the title, volume, year, and the archive's own name so that no two are alike."""
    t = unicodedata.normalize("NFKD", r["title"]).encode("ascii", "ignore").decode().lower(); w = [x for x in re.findall(r"[a-z0-9]+", t) if x not in "le la les de du des et a the of and el los las y en o os d l dom don".split()][:5]
    v = re.findall(r"\d+", r["volume"]); y = re.findall(r"\d{4}", r["year"]); return "_".join(w + (["v" + v[0]] if v else []) + (y[:1] or []) + [re.sub(r"[^A-Za-z0-9]", "", i)[-14:]])


def main():
    if sys.argv[1:] == ["places"]:
        for c in ("ES", "PT", "IT", "DE"):
            for kind, sub in (("places", ""), ("alt", "alternatenames/")):
                z = os.path.join(ROOT, "gazetteer", f"{c}-{kind}.txt.zip")
                if not os.path.exists(z): download(f"https://download.geonames.org/export/dump/{sub}{c}.zip", z, max_bytes=9_000_000)
                with zipfile.ZipFile(z) as f, open(z[:-4], "wb") as o: o.write(f.read(c + ".txt"))
                print("ok", os.path.getsize(z), os.path.basename(z))
        return
    for k, who in SHELF.items():
        if sys.argv[1:] and k not in sys.argv[1:]: continue
        with ThreadPoolExecutor(5) as pool: got = [f for f in pool.map(M.one, [(who, i, name(i, r)) for i, r in C.items() if r["part"] == k]) if f]
        if got: M.keep(os.path.join(ROOT, "documents", who, "files.json"), got)
        for f in got: print("PROBLEM" if "error" in f else "ok", who, f.get("bytes", ""), os.path.basename(f.get("dest", f.get("name", ""))), f.get("error", ""), flush=True)


if __name__ == "__main__": main()
