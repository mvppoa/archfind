"""Makes the copy of the site that can go on the web: publish/web (never site/public itself). Nothing is uploaded here.
Left out (the owner, 29 Dec 2026: only the pages, none of the tables behind them; since 31 Dec 2026 the code goes out too, with publicar_codigo.py): the document search, the exports, the old mock-up,
the notes in the code that name the tools, and, only with --no-finds, the possible finds (the owner wants them in). The documents page becomes a list of links to the sources."""
import json, re, shutil, sqlite3, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; FROM = ROOT / "site/public"; TO = ROOT / "publish/web"
OUT = {"links.json", "documents.html", "documents.js", "documents.css", "mock-day-view.html", "trail.json"}
KEEP = {".git", "code", "LICENSE", "README.md", "CONTRIBUTING.md"}                                  # written by git and by publicar_codigo.py, not by this file
FINDS = "--no-finds" not in sys.argv
MOST = 14                                                                      # words of one quotation from a book whose rights were not cleared
site = lambda u: u.split()[0].rstrip("/") if u else ""
def cut(t):
    w = t.split(); return t if len(w) <= MOST else " ".join(w[:MOST]) + " …"
def shorten(to):
    """Quotations from the books the search calls 'not free to republish' are cut to a few words, in the pages and in the exports."""
    sys.path.insert(0, str(ROOT / "tools")); import busca
    closed = {site(u) for u, in sqlite3.connect(busca.DB).execute("select url from book where open = 0") if u}; done = 0
    for f in sorted(to.glob("trail-*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        if not isinstance(d, dict) or not isinstance(d.get("sources"), dict): continue
        keys = {k for k, v in d["sources"].items() if isinstance(v, dict) and site(v.get("url")) in closed}
        if not keys: continue
        long = set()
        def walk(o):
            if isinstance(o, list) and len(o) > 1 and isinstance(o[0], str) and isinstance(o[1], str) and o[1] in keys:
                for i in (0, *range(3, len(o))):
                    if isinstance(o[i], str) and cut(o[i]) != o[i]: long.add(o[i]); o[i] = cut(o[i])
            for v in o.values() if isinstance(o, dict) else o if isinstance(o, list) else (): walk(v)
        walk({k: v for k, v in d.items() if k != "sources"})
        if not long: continue
        done += len(long); f.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return done

def swap(name, *pairs):
    f = TO / name; t = f.read_text(encoding="utf-8")
    for a, b in pairs:
        if t.count(a) != 1: sys.exit(f"ERROR: {name} has {t.count(a)} times: {a[:70]}")
        t = t.replace(a, b)
    f.write_text(t, encoding="utf-8")
def plain():
    """No notes in the code, no downloads, no finds."""
    for f in [*TO.glob("*.js"), *TO.glob("*.mjs")]:
        t = "\n".join(l for l in f.read_text(encoding="utf-8").split("\n") if not l.lstrip().startswith("//"))
        f.write_text(re.sub(r"[ ]{2,}// .*$", "", t, flags=re.M), encoding="utf-8")
    for f in TO.glob("trail*.json"):
        d = json.loads(f.read_text(encoding="utf-8"))
        if not isinstance(d, dict): continue
        if "exports" in d: d["exports"] = []
        if "overlays" in d: d["overlays"] = []
        if not FINDS: d.pop("finds", None)
        t = json.dumps(d, ensure_ascii=False, separators=(",", ":")); t = re.sub(r"[^.\"]*\b(?:tools|trail|tests)/\w+\.py[^.\"]*\.", "", t)
        json.loads(t); f.write_text(t, encoding="utf-8")
    swap("trail.js", ("<h2>${tr('Take it with you')}</h2>", ""))
    if FINDS: return
    d = json.loads((TO / "people.json").read_text(encoding="utf-8"))
    for p in d["people"]: p["finds"] = 0; p["finds_file"] = None
    (TO / "people.json").write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    swap("people.js", (" on the map, ${n_(p.finds, 'possible find')}.", " on the map."), ('<a href="day.html#trail=${p.id}&view=finds">Possible finds</a>', ""))
PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Archeology Mapper: the documents</title>
<meta name="description" content="The sources behind the trails, and texts collected for new ones, each linked to the place where it can be read online.">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Archeology Mapper">
<meta property="og:title" content="Archeology Mapper: the documents">
<meta property="og:description" content="The sources behind the trails, and texts collected for new ones, each linked to the place where it can be read online.">
<meta property="og:url" content="https://mvppoa.github.io/archfind/documents.html">
<meta property="og:image" content="https://mvppoa.github.io/archfind/preview.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="A world map with the travels of historical figures drawn on it">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="data:,">
<link rel="stylesheet" href="people.css">
<style>#books li{margin:.45em 0}html,body{height:auto}body{display:block}#books{display:block;max-width:64em;padding:14px 20px 40px;border-top:0}#books>p,.find-one{margin:0 0 14px}</style>
</head>
<body>
<header>
  <h1>Documents</h1>
  <nav aria-label="Other pages"><a href="people.html">Great people</a><a href="day.html">Day view</a><a href="index.html#trail">Whole trails</a><a href="sea.html">Sea routes</a></nav>
</header>
<main id="books">
  <p>The sources behind the trails, and texts collected for new ones, each linked to the place where it can be read online.</p>
  <div class="find-one"><input id="person" type="search" placeholder="Whose documents: Alfred, Brazil" autocomplete="off" spellcheck="false" aria-label="Whose documents: type a name or a country"><div id="found" hidden></div>
    <input id="q" type="search" placeholder="Words of a title" aria-label="Words of a title"></div>
  <p id="chosen" hidden><b></b> <a href="#">Show everybody's</a></p>
  <p id="n" aria-live="polite"></p><ul id="list"></ul>
</main>
<script type="module">
import { finder } from './finder.mjs'
const $ = (s) => document.querySelector(s), [B, R] = await Promise.all(['documents.json', 'people.json'].map((f) => fetch(f).then((r) => r.json())))
let who = ''
const read = () => { who = (new URLSearchParams(location.hash.slice(1)).get('who') || '').split(',')[0]; draw() }
const draw = () => { const q = $('#q').value.toLowerCase(), p = R.people.find((x) => x.id === who), l = B.filter((b) => (!p || b.who.includes(who)) && b.title.toLowerCase().includes(q))
  $('#chosen').hidden = !p; $('#chosen b').textContent = p ? p.name : ''
  $('#n').textContent = `${l.length} ${l.length === 1 ? 'document' : 'documents'}`
  $('#list').replaceChildren(...l.map((b) => { const li = document.createElement('li'), a = document.createElement('a'); a.href = b.url; a.target = '_blank'; a.rel = 'noopener'; a.textContent = b.title; li.append(a, b.date ? ` (${b.date})` : ''); return li })) }
finder($('#person'), $('#found'), { people: R.people, nations: R.nations, now: () => who, href: (p) => '#who=' + p.id })
$('#q').oninput = draw; addEventListener('hashchange', read); read()
</script>
</body>
</html>
"""
def books():
    import busca
    s = busca.Search(busca.DB); seen = {}

    for b in s.books():
        u = b["url"]
        if not u.startswith("http"): continue
        x = seen.setdefault((u, b["title"]), dict(title=b["title"], date=re.sub(r"^printed ", "", b["date"] or ""), url=u, who=[])); x["who"] = sorted({*x["who"], *b["people"]})
    (TO / "documents.json").write_text(json.dumps(sorted(seen.values(), key=lambda b: b["title"].lower()), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (TO / "documents.html").write_text(PAGE, encoding="utf-8"); return len(seen)
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT / "tools")); import referencias; referencias.main()          # no reference to an encyclopedia anybody can edit
    if TO.exists(): [f.unlink() for f in TO.rglob("*") if f.is_file() and f.relative_to(TO).parts[0] not in KEEP]
    for f in sorted(FROM.rglob("*")):
        rel = f.relative_to(FROM)
        if f.is_dir() or rel.as_posix() in OUT or rel.parts[0] == "export" or (not FINDS and f.name.endswith("-finds.json")): continue
        if f.stat().st_size > 95e6: sys.exit(f"ERROR: {rel} is too big for GitHub")
        (TO / rel).parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(f, TO / rel)
    print(shorten(TO), "long quotations cut short"); plain(); print(books(), "documents linked"); (TO / ".nojekyll").write_text("")
    left = [f.name for f in TO.rglob("*") if f.suffix in (".json", ".html", ".js", ".mjs") and f.relative_to(TO).parts[0] not in KEEP and referencias.LINK.search(f.read_text(encoding="utf-8"))]
    if left: sys.exit("ERROR: these pages still point to an open encyclopedia: " + ", ".join(left))
    all_ = [f for f in TO.rglob("*") if f.is_file() and f.relative_to(TO).parts[0] not in KEEP]; print(f"{len(all_)} files, {sum(f.stat().st_size for f in all_) / 1e6:.0f} MB in {TO}")
