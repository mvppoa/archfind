"""Historic maps of Britain (<= 1899) from the David Rumsey Historical Map Collection.

Uses the public Luna search API, keeps records whose Country field names a part of
Great Britain, skips covers/title/text pages, downloads the Size4 JPEG.
Licence of Rumsey images: CC BY-NC-SA 3.0 (Cartography Associates).
Usage: python -I tools/fetch_rumsey.py [max_GB_total_in_maps]
"""
import os, sys, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

CAP = float(sys.argv[1]) * 1e9 if len(sys.argv) > 1 else 5.0e9
OUT = os.path.join(MAPS, "david_rumsey")
SEARCH = "https://www.davidrumsey.com/luna/servlet/as/search?"
QUERIES = ["England", "Scotland", "Wales", "Great Britain", "British Isles", "Britannia",
           "London", "Edinburgh", "Roman Britain", "Ordnance Survey", "county map England"]
BRIT = {"england", "scotland", "wales", "great britain", "british isles", "united kingdom", "britain"}
BAD_TYPES = {"covers", "title page", "text page", "index", "binding", "slipcase"}


def fv(r, key):
    for d in r.get("fieldValues", []):
        if key in d:
            return d[key]
    return []


def main():
    os.makedirs(OUT, exist_ok=True)
    done = {r["original_url"] for r in existing_rows()}
    got = total_bytes()
    print(f"start: {got/1e9:.2f} GB", flush=True)
    for q in QUERIES:
        os_ = 0
        while True:
            url = SEARCH + urllib.parse.urlencode({"q": q, "lc": "RUMSEY~8~1", "bs": 50, "os": os_})
            d = get_json(url, gap=2.0)
            res = d.get("results", [])
            if not res:
                break
            print(f"[{got/1e9:.2f} GB] '{q}' offset {os_}/{d.get('totalResults')}", flush=True)
            for r in res:
                page = "https://www.davidrumsey.com/luna/servlet/detail/" + r["id"]
                if page in done:
                    continue
                countries = {c.lower() for c in fv(r, "Country")}
                if not countries & BRIT:
                    continue
                types = {t.lower() for t in fv(r, "Type")}
                if types & BAD_TYPES:
                    continue
                date = "; ".join(fv(r, "Date") or fv(r, "Pub Date"))
                y = year_of(date)
                if y is None or y > 1899:
                    continue
                img = r.get("urlSize4") or r.get("urlSize3")
                if not img:
                    continue
                title = (fv(r, "Short Title") or [r.get("displayName", "")])[0]
                listno = (fv(r, "List No") or [r["id"].split("~")[-1]])[0]
                fn = f"{y}_{safe(title, 90)}_{safe(listno, 20)}.jpg"
                dest = os.path.join(OUT, fn)
                try:
                    n = download(img, dest, gap=2.0)
                except Exception as e:
                    print(f"  ERRO {listno}: {e}", flush=True)
                    continue
                if not n:
                    continue
                append_row(dict(
                    filename=os.path.relpath(dest, MAPS).replace("\\", "/"),
                    title=(fv(r, "Full Title") or [title])[0][:300], date=date, year=y,
                    creator="; ".join(fv(r, "Author"))[:200],
                    source_institution="David Rumsey Historical Map Collection (Stanford)",
                    original_url=page, download_url=img,
                    licence="CC BY-NC-SA 3.0 (Cartography Associates)", bytes=n,
                    notes=f"List No {listno}; countries: {', '.join(fv(r, 'Country'))}; "
                          f"publisher: {', '.join(fv(r, 'Publisher'))}; IIIF {r.get('iiifManifest','')}"))
                done.add(page)
                got += n
                if got >= CAP:
                    print(f"cap reached: {got/1e9:.2f} GB", flush=True)
                    return
            os_ += 50
    print(f"finished: {got/1e9:.2f} GB", flush=True)


if __name__ == "__main__":
    main()
