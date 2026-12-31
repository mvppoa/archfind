"""Tests the choice of the possible finds (trail/<person>-achados.txt) against IPHAN's register of archaeological sites, and writes trail/achados-teste.json for tools/montar_achados.py.

The question: do the zones in Brazil hold a registered site more often than zones of the same size round other places where the two emperors are recorded? For each zone the other places are
those of the two tables of days that lie outside every zone, from just beyond it to 40 km away (80 or 160 km when fewer than five are found). Sites the register calls pre-colonial are left out:
the zones speak of forts, wharves and mills. A place counts by the state it had before the register was read (the line "was" of the hand file).
A second question: do the zones with more reasons hold a site more often? They do not, and the page says so.
What this cannot tell: many zones lie in old towns, where the register is fuller. The other places are mostly towns too, but not always the oldest part of them.
Usage: python -I -X utf8 tools/testar_achados.py          (about five seconds)"""
import hashlib, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import montar_achados as A
from common import ROOT

OUT = f"{ROOT}/trail/achados-teste.json"


def km(P, c):
    r = np.radians
    return 6371 * 2 * np.arcsin(np.sqrt(np.sin(r(P[:, 1] - c[1]) / 2) ** 2 + np.cos(r(c[1])) * np.cos(r(P[:, 1])) * np.sin(r(P[:, 0] - c[0]) / 2) ** 2))


def recorded():
    """The places of the two tables of days in Brazil, the open sea left out."""
    out = set()
    for life in A.LIVES:
        D = json.load(open(f"{A.SITE}/trail-{life}-days.json", encoding="utf-8")); out |= {tuple(p["c"]) for p in D["places"] if p["c"] and p["how"] != "sea" and A.brazil(p["c"])}
    return np.array(sorted(out))


def others(p, P, Z):
    """The places a zone is compared with."""
    far = km(P, p["c"]); near = max(3, 2 * p["km"])
    for to in (40, 80, 160):
        k = [c for c in P[(far > near) & (far <= to)] if all(km(np.array([c]), q["c"])[0] > q["km"] for q in Z)]
        if len(k) >= 5:
            break
    return k


if __name__ == "__main__":
    F = json.load(open(A.REGISTER, encoding="utf-8"))["features"]; H = np.array([f["geometry"]["coordinates"] for f in F if f["properties"]["ds_classificacao"] not in ("Pré-colonial", "Pré-contato")])
    Z = [p for life in A.LIVES for p in A.places(life) if A.brazil(p["c"])]; P = recorded(); held = lambda c, r: bool(km(H, c).min() <= r); T = [(p, held(p["c"], p["km"])) for p in Z]
    first = [(p, hit, float(np.mean([held(c, p["km"]) for c in others(p, P, Z)]))) for p, hit in T if p.get("was", p["state"]) == "open"]; hits, exp = sum(h for _, h, _ in first), sum(e for *_, e in first)
    rng = np.random.default_rng(1); luck = float((sum((rng.random(20000) < e).astype(int) for *_, e in first) >= hits).mean()); left = lambda p: p["for"] - p["against"]; few, many = [h for p, h in T if left(p) <= 1], [h for p, h in T if left(p) >= 3]
    out = dict(key=A.key(Z), register=len(F), n=len(first), hit=hits, exp=round(exp), expected=round(exp, 1), p=luck, lo=sum(few), nlo=len(few), hi=sum(many), nhi=len(many))
    json.dump(out, open(OUT, "w", encoding="utf-8"), indent=1); print(out)
