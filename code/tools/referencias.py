"""Takes every reference to an encyclopedia that anybody can edit off the possible finds of the site (the owner's rule, 29 Dec 2026: go to what it cites instead),
and puts what was read for each statement in its place, from trail/wiki/refs.json (made by trail/wiki/monta_refs.py). Safe to run again: tools/publicar.py runs it before each copy.
Usage: python tools/referencias.py    writes site/public/trail-*-finds.json and the exports of the two Pedros. Tests: tests/test_referencias.py"""
import collections, html, json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; SITE = ROOT / "site/public"; REFS = ROOT / "trail/wiki/refs.json"
HOW = ("says", "place", "part", "around")                              # read, and says it | read, tells only of the place | search summary, a part | search summary, only the place
SPEAKS = ("says", "part", None)                                                # None: a page known from the summary of a search, or read, with nothing more to tell
HOST = r"(?:[\w-]+\.)*(?:wikipedia|wikiwand|wikimedia|wikidata|wikimapia)\.\w+|wikishire\.co\.uk"
ANY = re.compile(rf"https?://(?:{HOST})/", re.I); open_to_all = lambda url: bool(ANY.match(url))
LINK = re.compile(rf"https?://(?!commons\.wikimedia\.org/wiki/File:)(?:{HOST})/", re.I)      # what no file of the site may hold; the scan of an old map or plan kept on Commons is the document itself
READ_ON = re.compile(r"\s*The page is given to read on\.")
LIMITS = {"en": ("and only their summaries were read; the pages named were not opened.", "and from the sources that an open encyclopedia cites, which was itself taken off this list on 30 December 2026. Beside each page stands how far it was checked: read, or known only from the summary of a search. Statements without a source that was checked are marked."),
          "zh": ("只讀其摘要，所列網頁未曾打開。", "及百科所引之原始出處；百科本身已於2026年12月30日自此表移除。各頁之旁皆註明查核之程度：已讀，或只讀搜尋摘要。未經查核者亦已註明。")}

def tidy(title, url=""):
    """A title without the marks that the encyclopedia's own text puts round it."""
    t = html.unescape(title).replace("{{!}}", "|"); t = re.sub(r"\{\{.*?(?:\}\}|$)", "", t); t = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)(?:\]\]|$)", r"\1", t)
    t = re.sub(r"\[https?://\S+?(?=[\s\]]|$)", "", t); t = re.sub(r"'{2,}|[\[\]{}]", "", t); t = re.sub(r"\s+", " ", t).strip(" .,;:|")
    if not t or t.startswith("http"): t = re.sub(r"^www\.", "", url.split("/")[2]) if "//" in url else ""
    return t if len(t) <= 160 else t[:157].rsplit(" ", 1)[0] + " …"

def apply(F, refs):
    """Changes the finds of one person in place; tells how many statements ended in which way."""
    n = collections.Counter()
    for l, (old, new) in LIMITS.items():
        if l in F["limits"]: F["limits"][l] = F["limits"][l].replace(old, new)
    for p in F["places"]:
        gone = [x for x in p["pages"] if open_to_all(x["url"])]; r = refs.get(p["now"]["en"], {}) if gone else {}
        if gone:
            if r.get("now"):
                lack = set(p["now"]) - set(r["now"])
                if lack: raise ValueError(f"{p['id']}: the new text is missing in {', '.join(sorted(lack))}")
                p["now"] = {l: r["now"][l] for l in p["now"]}; n["corrected"] += 1
            kept = [x for x in p["pages"] if not open_to_all(x["url"])]; have = {x["url"] for x in kept}
            p["pages"] = [dict(x, title=dict.fromkeys(p["now"], x["title"])) for x in r.get("pages", []) if x["url"] not in have] + kept
            if not any(x.get("how") in SPEAKS for x in p["pages"]): p["unchecked"] = True
            hows = {x.get("how", "opened" if x["opened"] else "summary") for x in p["pages"]}
            n[next((h for h in ("says", "opened", "summary", "part", "place", "around") if h in hows), "nothing")] += 1
        p["now"]["en"] = READ_ON.sub("", p["now"]["en"])
    return n

def main():
    refs = json.loads(REFS.read_text(encoding="utf-8")); n = collections.Counter(); files = 0
    for f in sorted(SITE.glob("trail-*-finds.json")):
        t = f.read_text(encoding="utf-8"); F = json.loads(t); n += apply(F, refs); new = json.dumps(F, ensure_ascii=False, separators=(",", ":"))
        if new == t: continue
        f.write_text(new, encoding="utf-8", newline="\n"); files += 1
        if F["id"] in ("pedro-i", "pedro-ii"):
            sys.path.insert(0, str(ROOT / "tools")); import montar_achados; montar_achados.export(F["id"], F)
    print(files, "files changed;", ", ".join(f"{v} {k}" for k, v in n.most_common()) or "nothing left to replace")

if __name__ == "__main__": main()
