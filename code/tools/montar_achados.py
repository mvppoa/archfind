"""Places where finds may lie along the lives of Dom Pedro I and Dom Pedro II, from what the records themselves say of old remains and of things built for them.

Reads the hand files trail/pedro-i-achados.txt and trail/pedro-ii-achados.txt, one thing a line; the three languages stand side by side with | between them:

    page ID || url || title || opened|summary       a page read for what is known today: opened and read, or known only from the summary of a web search
    place ID DAY KIND LON LAT KM STATE              KIND: old (remains he saw or was told of), own (built for him, or his stay). KM: how wide the zone is around the point, 1 or more.
                                                    STATE: open (no dig found), near (dug or studied close by), known (still seen or protected), found (dug since, and found), lost (the ground itself is gone)
    n name / why what may lie there
    q SOURCE PAGE || words || the two other languages        SOURCE as in the days file: the volume of the diary, or the name in day-sources.txt; PAGE is "-" where the text has none
    + reasons for / - reasons against               names of trail/achados-textos.txt
    now what is known today || ID ID                the pages it rests on
    reg CODE || what it is                          a site of IPHAN's register in the zone or at its edge. Its name comes from the register; where it lies is never shown
    was STATE                                       the state told here before the register was read, when the register showed otherwise

The two counts are kept apart and are never made into a chance: they are a list of reasons. The words are looked for in the source's text, and the build stops when they are not there.
Usage: python -I tools/montar_achados.py          writes site/public/trail-<person>-finds.json and site/public/export/<person>-finds.csv and .geojson. Tests: tests/test_achados.py"""
import csv, hashlib, io, json, math, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import montagem
from common import ROOT
from tres import LANGS
from trilha import quote_in, whole as mended
from vida import cut, three

SITE = f"{ROOT}/site/public"
LIVES = {"pedro-ii": dict(docs="documents/dom_pedro_ii", own="trail/pedro"), "pedro-i": dict(docs="documents/dom_pedro_i", own="trail/pedro-i")}
STATES = ("open", "near", "known", "found", "lost")          # also the order on the page
KINDS = ("old", "own")
REGISTER = f"{ROOT}/trail/pedro/download/iphan-sitios.json"          # downloaded by tools/baixar_iphan.py; never on the site, because it tells where the sites lie
brazil = lambda c: -74 < c[0] < -32 and c[1] < 6


def texts():
    """trail/achados-textos.txt: KEY || English || Portuguese || French; a reason has its weight and side first (for 2, against 1)."""
    T, R = {}, {}
    for line in open(f"{ROOT}/trail/achados-textos.txt", encoding="utf-8"):
        if line.strip() and not line.startswith("#"):
            key, *t = [x.strip() for x in line.split("||")]
            t = dict(zip(LANGS, t, strict=True))
            if m := re.fullmatch(r"(\w+) (for|against) (\d)", key):
                R[m[1]] = dict(side=m[2], n=int(m[3]), t=t)
            else:
                T[key] = t
    return T, R


TXT, REASONS = texts()


def read(text):
    """The places of a hand file, in its order. A line that cannot be read is named; so is a place that lacks something."""
    pages, out, p = {}, [], None
    for n, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key, _, rest = line.partition(" "); rest = rest.strip()
        try:
            if key == "page":
                pid, url, title, how = cut(rest, 4)
                if how not in ("opened", "summary") or not url.startswith("https://"):
                    raise ValueError("opened or summary, and an address")
                pages[pid] = dict(url=url, title=three(title), opened=how == "opened")
            elif key == "place":
                pid, day, kind, lon, lat, km, state = rest.split()
                if kind not in KINDS or state not in STATES or float(km) < 1 or not re.fullmatch(r"\d{4}-\d\d-\d\d", day):
                    raise ValueError("kind, state, day or width of the zone")
                p = dict(id=pid, d=day, kind=kind, c=[float(lon), float(lat)], km=float(km), state=state, quotes=[], plus=[], minus=[], reg=[]); out.append(p)
            elif key in ("n", "why"):
                p[key] = three(rest)
            elif key == "q":
                head, q, tr = cut(rest, 3); src, _, page = head.partition(" "); lang = "en" if src in ENGLISH else "pt"; two = [x.strip() for x in tr.split(" | ")]
                if len(two) != 2 or not all(two):
                    raise ValueError("the two other languages are needed")
                p["quotes"].append(dict(src=src, page="" if page == "-" else page, q=q, tr=dict(zip([x for x in LANGS if x != lang], two)), **({"lang": lang} if lang != "pt" else {})))
            elif key in "+-":
                side = {"+": "for", "-": "against"}[key]; p[{"+": "plus", "-": "minus"}[key]] = [r for r in rest.split() if REASONS[r]["side"] == side or 1 / 0]
            elif key == "now":
                t, _, used = rest.partition("||"); p["now"] = three(t.strip()); p["pages"] = [pages[k] for k in used.split()]
            elif key == "reg":
                code, t = cut(rest, 2); p["reg"].append(dict(code=code, t=three(t)))
            elif key == "was":
                p["was"] = STATES[STATES.index(rest)]
            else:
                raise ValueError(f"no such line: {key}")
        except (ValueError, KeyError, TypeError, ZeroDivisionError) as e:
            raise ValueError(f"line {n}: {e!r}: {line[:120]}") from None
    for p in out:
        if missing := [k for k in ("n", "why", "now", "quotes", "plus") if not p.get(k)]:
            raise ValueError(f"{p['id']} lacks {missing}")
        if sum(k in p["plus"] for k in ("seen", "told", "built")) != 1:
            raise ValueError(f"{p['id']}: either he saw it, or was told, or the record says what was built")
        p["for"], p["against"] = (sum(REASONS[r]["n"] for r in p[k]) for k in ("plus", "minus"))
    return out


ENGLISH = {"mins", "graham", "armitage1", "armitage2"}          # sources whose words are English; all others used here are Portuguese


def order(P):
    """The places not dug first; inside each group the most reasons for and the fewest against, then the day."""
    return sorted(P, key=lambda p: (STATES.index(p["state"]), p["against"] - p["for"], -p["for"], p["d"], p["id"]))


def check_words(P, text):
    for p in P:
        for q in p["quotes"]:
            t = text(q["src"], q["page"])
            if not quote_in(q["q"], t) and not quote_in(q["q"], mended(t)):
                raise SystemExit(f"{p['id']}: these words are not in {q['src']} {q['page']}: {q['q']}")


def register():
    """{code: (name, (longitude, latitude))} of IPHAN's register."""
    return {f["properties"]["co_iphan"]: (" ".join(f["properties"]["identificacao_bem"].split()), f["geometry"]["coordinates"]) for f in json.load(open(REGISTER, encoding="utf-8"))["features"]}


def far(a, b):
    k = math.pi / 180
    return 6371 * math.hypot((b[0] - a[0]) * k * math.cos((a[1] + b[1]) * k / 2), (b[1] - a[1]) * k)


def check_register(P, S):
    """Puts beside each place in Brazil how many sites the register has in its zone, and the names of those told by hand. A site told by hand must lie in the zone or at its edge."""
    for p in P:
        told = p.pop("reg")
        for x in told:
            if x["code"] not in S or not brazil(p["c"]) or far(p["c"], S[x["code"]][1]) > 1.3 * p["km"]:
                raise SystemExit(f"{p['id']}: {x['code']} is not in the register, or not in this zone")
        if brazil(p["c"]):
            p["reg"] = dict(n=sum(far(p["c"], c) <= p["km"] for _, c in S.values()), list=[dict(code=x["code"], name=S[x["code"]][0], t=x["t"]) for x in told])


def places(life):
    return order(read(open(f"{ROOT}/trail/{life}-achados.txt", encoding="utf-8").read()))


def key(Z):
    """What the test of the method rests on, in short: when a place in Brazil changes, the test must be run again."""
    return hashlib.sha256(json.dumps(sorted([p["id"], p["c"], p["km"], p.get("was", p["state"]), p["for"], p["against"]] for p in Z)).encode()).hexdigest()[:16]


def limits():
    """What the pages say of the test of the method, with the numbers of trail/achados-teste.json."""
    t = json.load(open(f"{ROOT}/trail/achados-teste.json", encoding="utf-8")); num = lambda n, l: f"{n:,}".replace(",", {"en": ",", "pt": ".", "fr": "\u202f"}[l])
    if t["key"] != key([p for life in LIVES for p in places(life) if brazil(p["c"])]):
        raise SystemExit("the places have changed: run tools/testar_achados.py first")
    return {l: s.format(**{k: num(v, l) for k, v in t.items() if isinstance(v, int)}) for l, s in TXT["limits"].items()}


def reader(life):
    """text(source, page) of a life: the page of a volume of the diary, or the whole of a shorter text."""
    L, seen, files = LIVES[life], {}, {}
    for l in open(f"{ROOT}/{L['own']}/day-sources.txt", encoding="utf-8"):
        if l.strip() and not l.startswith("#"):
            f, _, v = l.partition(" = "); files.setdefault(v.split(" | ")[0].strip(), []).append(f.split(" @ ")[0])

    def whole(src):
        if src.isdigit():
            return open(f"{ROOT}/{L['docs']}/diaries/text/VOL{int(src):02d}.txt", encoding="utf-8").read()
        found = [f for f in [f"{ROOT}/{L['docs']}/texts/{x}" for x in files[src] if x.endswith(".txt")] + [f"{ROOT}/{L['own']}/text/{src}.txt"] if os.path.exists(f)]
        if not found:
            raise SystemExit(f"no text on this computer for {src}")
        return "\n".join(open(f, encoding="utf-8").read() for f in found)

    def text(src, page):
        if src not in seen:
            t = whole(src); q = re.split(r"^=== PDF page (\d+) ===$", t, flags=re.M)
            seen[src] = {f"p. {a}": b for a, b in zip(q[1::2], q[2::2])} if len(q) > 1 else {"": t}
        return seen[src].get(page) or seen[src].get("") or ""
    return text


def zone(c, km, n=48):
    """A circle of so many kilometres, as a closed line of points."""
    k = 111.195
    return [[round(c[0] + km / (k * math.cos(math.radians(c[1]))) * math.cos(2 * math.pi * i / n), 5), round(c[1] + km / k * math.sin(2 * math.pi * i / n), 5)] for i in range(n)] + [[round(c[0] + km / (k * math.cos(math.radians(c[1]))), 5), round(c[1], 5)]]


def build(life):
    P = places(life); check_words(P, reader(life)); check_register(P, register())
    D = json.load(open(f"{SITE}/trail-{life}-days.json", encoding="utf-8")); used = {q["src"] for p in P for q in p["quotes"]}
    F = dict(id=life, law=TXT[f"law {life}"], intro=TXT[f"intro {life}"], count=TXT["count"], limits=limits(), register=dict(t=TXT["register"]), states={s: dict(t=TXT[f"state {s}"], p=TXT[f"state {s} says"]) for s in STATES}, kinds={k: TXT[f"kind {k}"] for k in KINDS},
             reasons=REASONS, most={"for": sum(r["n"] for r in REASONS.values() if r["side"] == "for") - 3, "against": sum(r["side"] == "against" for r in REASONS.values())},
             sources={s: dict(url=D["sources"][s]["url"], short=D["sources"][s]["short"]) for s in sorted(used)}, places=P)
    json.dump(F, open(f"{SITE}/trail-{life}-finds.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    export(life, F)
    return F


def export(life, F):
    f = io.StringIO(newline=""); w = csv.writer(f); en = lambda ids: "; ".join(F["reasons"][r]["t"]["en"] for r in ids)
    w.writerow(["id", "place", "day_he_was_there", "kind", "zone_centre_longitude", "zone_centre_latitude", "zone_radius_km", "state_of_knowledge", "count_for", "reasons_for", "count_against", "reasons_against", "why", "words", "english_by_claude_unchecked", "source", "source_page", "source_url", "known_today", "registered_sites_in_zone", "register_entries", "pages_read", "law"])
    feats = []
    for p in F["places"]:
        q = p["quotes"]; cites = [F["sources"][x["src"]] for x in q]
        row = [p["id"], p["n"]["en"], p["d"], F["kinds"][p["kind"]]["en"], *p["c"], p["km"], F["states"][p["state"]]["t"]["en"], p["for"], en(p["plus"]), p["against"], en(p["minus"]), p["why"]["en"], " / ".join(x["q"] for x in q), " / ".join(x["tr"].get("en", x["q"]) for x in q),
               " / ".join(c["short"]["en"] for c in cites), " / ".join(x["page"] for x in q), " / ".join(c["url"] for c in cites), p["now"]["en"], p["reg"]["n"] if "reg" in p else "", "; ".join(f"{x['name']} ({x['code']}): {x['t']['en']}" for x in p.get("reg", {}).get("list", [])), " ; ".join(x["url"] + ("" if x["opened"] else " (search summary only)") for x in p["pages"]), F["law"]["en"]]
        w.writerow(row)
        feats.append(montagem.feature("Polygon", [zone(p["c"], p["km"])], **dict(zip(("id", "place", "day", "kind"), row)), zone_radius_km=p["km"], state_of_knowledge=row[7], count_for=p["for"], reasons_for=row[9], count_against=p["against"], reasons_against=row[11], why=row[12], words=row[13], source=row[15], source_page=row[16], known_today=row[18], law=row[20]))
    open(f"{SITE}/export/{life}-finds.csv", "w", encoding="utf-8-sig", newline="").write(f.getvalue())
    json.dump({"type": "FeatureCollection", "features": feats}, open(f"{SITE}/export/{life}-finds.geojson", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    for life in LIVES:
        F = build(life); print(life, len(F["places"]), "places:", ", ".join(f"{sum(p['state'] == s for p in F['places'])} {s}" for s in STATES))
