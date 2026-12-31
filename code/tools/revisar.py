"""Applies visual-review decisions to a map's names. Decisions live in piloto/revisao/<map>.json:
  {"fix": {"<index in rev/<map>-rest.json>": [text, place|null, kind]}, "drop": [...], "add": [[text, place|null, kind, x, y], ...]}
kind: town | feature (island, river, region) | unsure (town, but the modern identification is debatable)
Output: piloto/final/<map>.json; every record says who checked it.
"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ligar import gazetteer, skel, sim, ROOT


def find(G, name, lon, lat):
    k = skel(name); best = None
    for g in G:
        s = max((1.0 if g["name"] == name else 0, *(sim(k, kk) for kk in g["keys"])))
        if s < .97:
            continue
        d = math.hypot((g["lon"] - lon) * .6, g["lat"] - lat)
        if d < 2 and (best is None or d - .1 * math.log10(g["pop"] + 1) < best[0]):
            best = (d - .1 * math.log10(g["pop"] + 1), g)
    return best and best[1]


def main(name, G):
    from georef import TPS, Affine, load, merc, unmerc
    import numpy as np
    d = json.load(open(f"{ROOT}/piloto/nomes/{name}.json", encoding="utf-8"))
    rest = json.load(open(f"{ROOT}/piloto/rev/{name}-rest.json", encoding="utf-8"))
    rp = f"{ROOT}/piloto/revisao/{name}.json"
    R = json.load(open(rp, encoding="utf-8")) if os.path.exists(rp) else {}
    hi = [o for o in d["linked"] if o["conf"] == "high"]
    f = TPS(np.array([[o["x"], o["y"]] for o in hi], float), merc(np.array([o["lon"] for o in hi]), np.array([o["lat"] for o in hi])), .3)
    drop = {tuple(x) for x in R.get("drop_high", [])}
    out = [dict(o, kind="town", check="visual" if R.get("high_checked") else "auto") for o in hi if (o["x"], o["y"]) not in drop]

    def rec(text, place, kind, x, y, w, h):
        lo, la = unmerc(f(np.array([[x, y]], float)))[0]
        g = find(G, place, lo, la) if place and kind != "feature" else None
        if place and kind != "feature" and not g:
            print("  not in gazetteer:", text, "->", place)
        o = dict(text=text, x=x, y=y, w=w, h=h, kind="town" if kind == "unsure" else kind, conf={"unsure": "medium"}.get(kind, "high") if g or kind == "feature" else "unidentified", check="visual")
        if g:
            o.update(place=g["name"], gid=g["id"], lon=g["lon"], lat=g["lat"], pop=g["pop"], cc=g["cc"])
        elif kind == "feature":
            o.update(place=place)
        out.append(o)
    fx = R.get("fix", {})
    if fx:
        for i, o in enumerate(rest):
            if str(i) in fx:
                v = fx[str(i)]; rec(*v[:3], *(v[3:5] or [o["x"], o["y"]]), o["w"], o["h"])
    else:
        for o in rest:
            o = dict(o); o.setdefault("conf", "unidentified")
            if o["conf"] == "low":  # too weak to show as a link
                o = {k: o[k] for k in ("text", "x", "y", "w", "h", "ocr")}; o["conf"] = "unidentified"
            out.append(dict(o, kind="town", check="auto"))
    for a in R.get("add", []):
        rec(*a[:5], 200, 50)
    seen = {(x, y): t for x, y, t in R.get("seen", [])}; sd = {tuple(x) for x in R.get("seen_drop", [])}
    hit = 0
    for i, o in enumerate(out):  # links checked by eye: printed spelling recorded, machine reading kept in "ocr"
        if (o["x"], o["y"]) in seen:
            out[i] = dict(o, ocr=o["text"], text=seen[o["x"], o["y"]], conf="high", check="visual"); hit += 1
        elif (o["x"], o["y"]) in sd:
            out[i] = dict({k: o[k] for k in ("text", "x", "y", "w", "h", "kind")}, conf="unidentified", check="visual"); hit += 1
    if hit != len(seen) + len(sd):
        print("  WARNING: applied", hit, "of", len(seen) + len(sd), "checked links")
    os.makedirs(f"{ROOT}/piloto/final", exist_ok=True)
    json.dump(out, open(f"{ROOT}/piloto/final/{name}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    c = {}
    for o in out: c[(o["kind"], o["conf"], o["check"])] = c.get((o["kind"], o["conf"], o["check"]), 0) + 1
    print(name, len(out), c)


if __name__ == "__main__":
    G = gazetteer()
    for n in sys.argv[1:]:
        main(n, G)
