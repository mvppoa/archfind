"""Historic maps of Britain (Roman era to 1899) from Wikimedia Commons.

Crawls map categories, keeps files dated <= 1899, downloads the original
(or a 6000 px JPEG rendition for huge TIFFs) and logs provenance to maps/sources.csv.
Usage: python -I tools/fetch_commons.py [target_GB]
"""
import os, re, sys, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

TARGET = float(sys.argv[1]) * 1e9 if len(sys.argv) > 1 else 3.0e9
API = "https://commons.wikimedia.org/w/api.php?"
OUT = os.path.join(MAPS, "wikimedia_commons")
MAX_FILE = 120 * 1024 * 1024

SEEDS = [
    "Old maps of Roman Britain", "Ptolemaic Britain", "Ptolemaic Scotland",
    "Maps of ancient Roman roads in Britain", "Gough Map",
    "14th-century maps of the British Isles", "15th-century maps of the British Isles",
    "16th-century maps of the British Isles", "17th-century maps of the British Isles",
    "18th-century maps of the British Isles", "19th-century maps of the British Isles",
    "Old maps of Great Britain", "Old maps of Great Britain (island)",
    "Old maps of England", "Old maps of Scotland", "Old maps of Wales",
    "Christopher Saxton's Britannia 1583", "Old road maps of England",
    "Old maps of counties in England", "Old maps of Wales, by historic county",
    "Old maps of Scotland, by county",
    "Ordnance Survey Old/First series England and Wales 1:63360 (full sheets)",
    "Ordnance Survey Old/First series Scotland 1:63360 (full sheets)",
]
SKIP = re.compile(r"20th-century|21st-century|Goad|Details of|palaeomap|Single location|"
                  r"\(c\.1900\)|Second Edition|Revised Series|Ireland|Irish|Crown Dependencies|"
                  r"Isle of Man|Channel Islands|photograph|people|Photographs|books by", re.I)
CENT = re.compile(r"(1[0-9])th-century")


def api(**p):
    p.update(format="json", formatversion=2)
    return get_json(API + urllib.parse.urlencode(p), gap=0.5)


def members(cat, cmtype):
    cont = {}
    while True:
        r = api(action="query", list="categorymembers", cmtitle="Category:" + cat,
                cmtype=cmtype, cmlimit=500, **cont)
        yield from r["query"]["categorymembers"]
        if "continue" not in r:
            return
        cont = {"cmcontinue": r["continue"]["cmcontinue"]}


def crawl():
    """Yield (category, century_hint) breadth-first, depth <= 3."""
    seen, queue = set(), [(s, None, 0) for s in SEEDS]
    while queue:
        cat, hint, d = queue.pop(0)
        if cat in seen or SKIP.search(cat):
            continue
        seen.add(cat)
        m = CENT.search(cat)
        if m:
            hint = int(m.group(1))
            if hint > 19:
                continue
        yield cat, hint
        if d < 3:
            for sc in members(cat, "subcat"):
                queue.append((sc["title"].split(":", 1)[1], hint, d + 1))


def fileinfo(titles):
    r = api(action="query", prop="imageinfo", titles="|".join(titles),
            iiprop="url|size|mime|sha1|extmetadata", iiurlwidth=6000)
    return r["query"]["pages"]


def main():
    os.makedirs(OUT, exist_ok=True)
    rows = existing_rows()
    done = {r["original_url"] for r in rows}
    shas = set()
    got = total_bytes()
    print(f"start: {got/1e9:.2f} GB in maps/", flush=True)
    for cat, hint in crawl():
        files = [f["title"] for f in members(cat, "file")]
        if not files:
            continue
        print(f"[{got/1e9:.2f} GB] {cat}: {len(files)} files", flush=True)
        for i in range(0, len(files), 40):
            for p in fileinfo(files[i:i + 40]):
                if "imageinfo" not in p:
                    continue
                ii = p["imageinfo"][0]
                page = ii["descriptionurl"]
                if page in done or ii["sha1"] in shas:
                    continue
                if not ii["mime"].startswith("image/") or ii["mime"] == "image/svg+xml":
                    continue  # skip PDFs/djvu/SVG redraws
                md = {k: strip_html(v.get("value", "")) for k, v in ii.get("extmetadata", {}).items()}
                date = md.get("DateTimeOriginal", "")
                y = year_of(date) or year_of(p["title"])
                if y is None:
                    if hint is None or hint > 19:
                        continue
                elif y > 1899:
                    continue
                if ii["width"] < 800 and ii["height"] < 800:
                    continue
                url, note = ii["url"], ""
                if ii["mime"] == "image/tiff" or ii["size"] > MAX_FILE:
                    if "thumburl" not in ii:
                        continue
                    url, note = ii["thumburl"], f"6000px JPEG rendition of {ii['size']/1e6:.0f} MB original {ii['url']}"
                name = p["title"].split(":", 1)[1]
                base, ext = os.path.splitext(name)
                if url != ii["url"]:
                    ext = os.path.splitext(urllib.parse.urlparse(url).path)[1] or ".jpg"
                fn = safe(base, 110) + ext.lower()
                dest = os.path.join(OUT, fn)
                if os.path.exists(dest):
                    fn = safe(base, 100) + "_" + ii["sha1"][:6] + ext.lower()
                    dest = os.path.join(OUT, fn)
                try:
                    n = download(url, dest, gap=4.0, max_bytes=MAX_FILE)
                except Exception as e:
                    print(f"  ERRO {name}: {e}", flush=True)
                    continue
                if not n:
                    continue
                credit = md.get("Credit", "")
                inst = ""
                for k in ["British Library", "National Library of Scotland", "Library of Congress",
                          "David Rumsey", "Leventhal", "Bodleian", "National Library of Wales",
                          "Biblioth", "Royal Collection", "Harvard", "Yale", "Stanford", "Cambridge",
                          "Universit", "Museum", "Archive", "Library"]:
                    if k.lower() in (credit + md.get("ImageDescription", "")).lower():
                        inst = k
                        break
                append_row(dict(
                    filename=os.path.relpath(dest, MAPS).replace("\\", "/"),
                    title=(md.get("ObjectName") or base)[:300], date=date[:120], year=y or "",
                    creator=md.get("Artist", "")[:200],
                    source_institution=("Wikimedia Commons" + (f" (from {inst})" if inst else "")),
                    original_url=page, download_url=url,
                    licence=md.get("LicenseShortName", ""), bytes=n,
                    notes=("; ".join(x for x in [note, "credit: " + credit[:300] if credit else "", "category: " + cat] if x))))
                done.add(page); shas.add(ii["sha1"])
                got += n
                if got >= TARGET:
                    print(f"target reached: {got/1e9:.2f} GB", flush=True)
                    return
    print(f"crawl finished: {got/1e9:.2f} GB", flush=True)


if __name__ == "__main__":
    main()
