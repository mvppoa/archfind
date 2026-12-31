"""Links names read on a map to modern places (GeoNames) and refines the alignment.
Usage: python tools/ligar.py <map> [...]   Output: piloto/nomes/<map>.json + printed summary
"""
import json, math, os, re, sys, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from rapidfuzz import fuzz, process
from rapidfuzz.distance import JaroWinkler
from scipy.spatial import cKDTree
from georef import Affine, TPS, load, loo, merc, unmerc
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# start points read off the printed graticule (px, py, lon, lat) for sheets without public control points
SEED = {"1896-os-201-banbury": [(x * 6.878, y * 6.878, -(1 + (97 - (x - 262) / 60.9 - 60) / 60), 52 + (12 - (y - 316) / 99.6) / 60)
                                for x, y in ((262, 316), (1640, 316), (262, 1113), (1640, 1113))]}
# tolerance in km for a match, and minimum population of candidates (small-scale maps show only larger places)
CFG = {"1570-ortelius": (60, 0), "1648-sanson": (70, 400), "1665-blaeu-westmoria": (5, 0), "1676-speed-england": (22, 0),
       "1787-cary-south-britain": (40, 500), "1896-os-201-banbury": (1.6, 0), "1895-os-london-iv-62": (.6, 0)}


# words on maps that are not towns: waters, admin words, counties, countries
STOP = set("""canal river thames trent severn sauerne saverne humber humbre tamise witham avon tone cam evre stour calder dee derwent
derowent tees tyne ouse ribble lune wharfe arun medway frent tamar exe channel strait strais ocean oceanus oceanvs german britannique britanique mer sea
shire part parts isle isles island france england angleterre scotland escosse ireland irlande lande wales galles north south east west
cumberland northumberland umberland westmoreland westmorland rutland rutiand merioneth glamorgan essex lesex sussex suffolk suffo norfolk surrey kent
middlesex cornwall devon dorset somerset wilts hants berks anglesea allemagne station smithy windmill hill farm house church chapel wood mill lodge
grand britanni britanniques septentrional orcades mainland pars parte comitatus westmoria lancastria cumbria eboracensis ducatus hundred"""
           .split())


def clean(s):
    s = re.sub(r"[^\x00-\x7f\u00c0-\u017f]+", " ", s)
    s = re.sub(r"^[^A-Za-z\u00c0-\u017f]+|[*#&\s]+$", "", s)
    s = re.sub(r"\s[A-Za-z0-9*]$", "", s)
    return re.sub(r"\s+", " ", s).strip()


def norm(s):
    s = unicodedata.normalize("NFKD", s.replace("\u017f", "s")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z]", "", s)


def skel(s):
    s = norm(s)
    for a, b in (("ff", "ss"), ("f", "s"), ("ck", "k"), ("ph", "s"), ("y", "i"), ("j", "i"), ("w", "u"), ("v", "u"), ("ll", "l"), ("nn", "n"), ("tt", "t"), ("ss", "s")):
        s = s.replace(a, b)
    return s[:-1] if len(s) > 4 and s.endswith("e") else s


def gazetteer():
    P = []
    for cc in ("GB", "IE", "IM", "JE", "GG", "FR", "BE"):
        alt = {}
        for l in open(f"{ROOT}/gazetteer/{cc}-alt.txt", encoding="utf-8"):
            c = l.rstrip("\n").split("\t")
            if c[2] not in ("link", "post", "wkdt", "iata", "icao", "unlc", "phon", "piny", "abbr"):
                alt.setdefault(c[1], set()).add(c[3])
        for l in open(f"{ROOT}/gazetteer/{cc}-places.txt", encoding="utf-8"):
            c = l.rstrip("\n").split("\t")
            la, lo, pop = float(c[4]), float(c[5]), int(c[14] or 0)
            if c[6] != "P" or c[7] in ("PPLX", "PPLH", "PPLQ", "PPLW") and pop == 0 and cc in ("FR", "BE"):
                continue
            if cc in ("FR", "BE") and (la < 48.4 or lo > 4.5):
                continue
            names = {c[1], c[2]} | alt.get(c[0], set())
            keys = {}
            for n in names:
                k = skel(n)
                if len(k) >= 3:
                    keys.setdefault(k, n)
                    k2 = skel(re.sub(r"(?i)\b(upon|on|under|by|le|the|saint|st)\b.*$", "", n)) if " " in n or "-" in n else ""
                    if len(k2) >= 4:
                        keys.setdefault(k2, n)
            P.append(dict(id=int(c[0]), name=c[1], lon=lo, lat=la, pop=pop, cc=cc, keys=keys, code=c[7]))
    return P


def candidates(T):
    """single labels plus two-part labels (stacked or side by side)"""
    C = [dict(t=o["t"], x=o["x"], y=o["y"], w=o["w"], h=o["h"], s=o["s"], src=(i,)) for i, o in enumerate(T)]
    for i, a in enumerate(T):
        for j, b in enumerate(T):
            if i == j or abs(a["ang"] - b["ang"]) > 12 or abs(a["ang"]) > 25 or not .6 < a["h"] / max(b["h"], 1) < 1.7:
                continue
            h = (a["h"] + b["h"]) / 2
            dx, dy = b["x"] - a["x"], b["y"] - a["y"]
            stacked = .5 * h < dy < 1.6 * h and abs(dx) < .5 * max(a["w"], b["w"])
            side = abs(dy) < .5 * h and 0 < dx - (a["w"] + b["w"]) / 2 < 1.2 * h
            if stacked or side:
                C.append(dict(t=a["t"].rstrip("-:= ") + ("" if a["t"][-1:] in "-:=" else " ") + b["t"], x=(a["x"] + b["x"]) / 2, y=(a["y"] + b["y"]) / 2,
                              w=max(a["w"], b["w"]), h=h * 2, s=min(a["s"], b["s"]), src=(i, j)))
    return [c for c in C if len(norm(c["t"])) >= 3 and norm(c["t"]) not in STOP and not re.search(r"\d{2}", c["t"]) and re.search(r"[A-Za-z]{3}", c["t"])]


def sim(a, b):
    r = fuzz.ratio(a, b) / 100
    return .7 * r + .3 * JaroWinkler.similarity(a, b)


def run(name, G):
    T = json.load(open(f"{ROOT}/piloto/ocr/{name}.json", encoding="utf-8"))
    for o in T:
        o["t"] = clean(o["t"])
    T = [o for o in T if o["t"] and (norm(o["t"]) not in STOP or norm(o["t"]) in ("hill", "farm", "house", "wood", "lodge", "station"))]
    if name in SEED:
        s = np.array(SEED[name], float); px, ll = s[:, :2], s[:, 2:]
    else:
        px, ll = load(f"{ROOT}/piloto/anot/{name}.json")
    tol, minpop = CFG[name]
    M = merc(ll[:, 0], ll[:, 1])
    base = Affine(px, M) if len(px) < 8 else TPS(px, M, .05)
    G = [g for g in G if g["pop"] >= minpop or g["code"] in ("PPLA", "PPLA2", "PPLC") and minpop]
    lat0 = np.radians(ll[:, 1].mean()); k = math.cos(lat0)
    GX = merc(np.array([g["lon"] for g in G]), np.array([g["lat"] for g in G]))
    tree = cKDTree(GX)
    C = candidates(T)
    Q = np.array([[c["x"], c["y"]] for c in C], float)
    f, t = base, tol
    strict = tol >= 20 and name not in ("1648-sanson", "1787-cary-south-britain")
    QUAL = re.compile(r"^(hill|fields?|farm|fm|frm|grounds?|hay|sta|station|lodge|house|ho|hall|wood|castle|park|bridge|green|heath|leys|covert)$")
    quals = [o for o in T if QUAL.match(norm(o["t"]))]
    for it in range(4):
        pos = f(Q); J = f(Q + [1, 0]) - pos
        best = []
        for ci, c in enumerate(C):
            q = skel(c["t"])
            reach = t + np.linalg.norm(J[ci]) * k * c["w"] * .75
            near = tree.query_ball_point(pos[ci], reach / k)
            L = []
            for gi in near:
                g = G[gi]
                key, sc = max(((kk, sim(q, kk)) for kk in g["keys"]), key=lambda z: z[1], default=("", 0))
                if sc < .66:
                    continue
                d = np.linalg.norm(GX[gi] - pos[ci]) * k
                L.append((sc - .15 * (d / reach) ** 2 + .012 * math.log10(g["pop"] + 1), sc, d, gi, g["keys"][key]))
            L.sort(reverse=True)
            if L:
                m = L[0][0] - (L[1][0] if len(L) > 1 else 0)
                best.append((L[0][0] + .02 * (len(c["src"]) - 1), ci, *L[0][1:], m))
        best.sort(reverse=True)
        used, usedg, res = set(), set(), []
        for sc, ci, sm, d, gi, gname, marg in best:
            c = C[ci]
            if set(c["src"]) & used or gi in usedg:
                continue
            if name.startswith("18") and any(abs(q["y"] - c["y"]) < 1.6 * c["h"] and abs(q["x"] - c["x"]) < c["w"] / 2 + q["w"] / 2 + 1.5 * c["h"]
                                             and q["ang"] - T[c["src"][0]]["ang"] < 15 and (q["y"] >= c["y"] - c["h"] * .3) for q in quals):
                continue
            if name[:4] in ("1787", "1676") and len(norm(c["t"])) > 3 and re.sub("[^A-Za-z]", "", c["t"]).isupper():
                continue  # capitals are county names on this map
            used |= set(c["src"]); usedg.add(gi)
            short = len(norm(c["t"])) < 5
            # on small-scale, badly distorted maps many villages fall inside the search radius: ask for more
            hs, hm = ((.97, .08) if short else (.90, .05)) if strict and G[gi]["pop"] < 20000 else ((.93, .03) if short else (.84, .03))
            conf = "high" if sm >= hs and marg > hm else "medium" if sm >= (.85 if short else .75) else "low"
            res.append(dict(ci=ci, gi=gi, sim=sm, d=d, conf=conf, matched=gname))
        hi = [r for r in res if r["conf"] == "high"]
        if len(hi) >= 8 and it < 3:
            a, b = Q[[r["ci"] for r in hi]], GX[[r["gi"] for r in hi]]
            # drop links whose residual is out of line with their neighbours
            e = np.array([np.linalg.norm(TPS(np.delete(a, i, 0), np.delete(b, i, 0), .3)(a[i:i + 1])[0] - b[i]) * k for i in range(len(a))])
            ok = e < max(3.5 * np.median(e), 1e-3)
            A, B = np.r_[px, a[ok]], np.r_[M, b[ok]]
            f = TPS(A, B, .3)
            t = min(tol, max(4 * np.median(e[ok]), tol / 6))
    out = []
    for r in res:
        c, g = C[r["ci"]], G[r["gi"]]
        out.append(dict(text=c["t"], x=round(c["x"]), y=round(c["y"]), w=c["w"], h=c["h"], ocr=c["s"], conf=r["conf"], sim=round(r["sim"], 3),
                        off_km=round(float(r["d"]), 2), place=g["name"], matched=r["matched"], gid=g["id"], lon=g["lon"], lat=g["lat"], pop=g["pop"], cc=g["cc"]))
    seen = {i for r in res for i in C[r["ci"]]["src"]}
    un = [dict(text=o["t"], x=o["x"], y=o["y"], w=o["w"], h=o["h"], ocr=o["s"]) for i, o in enumerate(T)
          if i not in seen and o["s"] >= .75 and re.search(r"[A-Za-z][a-z]{3}", o["t"])]
    os.makedirs(f"{ROOT}/piloto/nomes", exist_ok=True)
    json.dump(dict(linked=out, unidentified=un, tol_km=round(t, 2)), open(f"{ROOT}/piloto/nomes/{name}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    n = {c: sum(o["conf"] == c for o in out) for c in ("high", "medium", "low")}
    print(f"\n== {name}: texts {len(T)}, linked {n}, unidentified {len(un)}, final tol {t:.2f} km, median offset {np.median([o['off_km'] for o in out if o['conf'] == 'high']):.2f} km")
    for c in ("high", "medium", "low"):
        print(c, "|", "; ".join(f"{o['text']}>{o['place']}" for o in out if o["conf"] == c)[:1500])


if __name__ == "__main__":
    G = gazetteer(); print("places", len(G))
    for n in sys.argv[1:]:
        run(n, G)
