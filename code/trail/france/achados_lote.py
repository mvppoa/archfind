"""Writes the possible finds of several people from one list.
Usage: python -X utf8 -B trail/france/achados_lote.py LIST.txt OUTFOLDER [id ...]
The list: `=== id | text over the list` and then one line for each place: `site | stop | title | why it matters for this person`, a line `use MODULE` for a module with more sites, `rules spain` for the law of the land, `date 29 December 2026` for the day of the searches, and `| elsewhere` when the site is not where the stop is. What is known of a site today stands in achados_franca.py (or in the module named by a line `use NAME`)."""
import importlib, os, sys
import achados_franca as A
sys.path[:0] = [os.path.join(A.ROOT, "trail", "kit"), *(os.path.join(A.ROOT, "trail", d) for d in ("spain", "portugal", "england", "india", "china"))]
import chao, leitor
from achados import Finds, LAW_WORLD, ZONES

LAW = LAW_WORLD.split(" The places lie")[0]
RULES = " In France nobody may search for remains of the past with a detector without leave from the prefect. In most of the other countries on this list, digging or searching for such remains without leave is a crime as well. Ask the office of antiquities first."
RULES_OF = {"france": RULES,
            "spain": " In Spain everything of archaeological worth that is found belongs to the state. Digging, or searching with a detector, needs leave from the government of the region. In most of the other countries on this list, doing either without leave is a crime as well. Ask the office of antiquities first.",
            "india": " In India digging for remains of the past needs a licence from the government, and Pakistan has a law of the same kind. In most of the other countries on this list, digging or searching without leave is a crime as well. Ask the office of antiquities first.",
            "china": " In China everything old that lies in the ground belongs to the state. Nobody may dig or search for it without leave from the authorities, and a chance find must be reported. In most of the other countries on this list, digging or searching without leave is a crime as well. Ask the office of antiquities first.",
            "portugal": " In Portugal nobody may search for remains of the past with a detector, or dig for them, without leave from the state. In most of the other countries on this list, doing either without leave is a crime as well. Ask the office of antiquities first."}


PLACE = {}
for shelf in ("france", "spain", "portugal", "india", "china"):
    if os.path.exists(x := os.path.join(A.ROOT, "trail", shelf, "places.txt")): PLACE.update({r[0]: [float(y) for y in r[3].split()] for l in open(x, encoding="utf-8") if l.strip() and l[0] != "#" for r in [[y.strip() for y in l.split("|")]]})


def main(path, out, only=()):
    S, now, F, rules, date = dict(A.S), None, {}, RULES, "27 December 2026"
    for n, l in enumerate(open(path, encoding="utf-8").read().splitlines(), 1):
        if l.startswith("use "): S.update(importlib.import_module(l[4:].strip()).S)
        elif l.startswith("date "): date = l[5:].strip()
        elif l.startswith("rules "): rules = RULES_OF[l[6:].strip()]
        elif l.startswith("==="):
            now, intro = [x.strip() for x in l[3:].split("|", 1)]; F[now] = (Finds(now, out, stands=leitor.Life(now).stands), intro) if not only or now in only else None
        elif l.strip() and not l.startswith("#") and F.get(now):
            p = [x.strip() for x in l.split("|")]
            if len(p) not in (4, 5) or p[0] not in S: sys.exit(f"{path}:{n}: not four parts, or no such site: {l[:90]}")
            s = S[p[0]]; f = F[now][0]; at = f.stop.get(p[1]); away = 0
            near = s["c"] or PLACE.get(s.get("at") or p[0])
            if at and at["c"] and near: away = chao.km(at["c"], near)
            if away > 6 and p[4:] != ["elsewhere"]: f.bad.append(f"{p[0]}: {away:.0f} km from the stop {p[1]}")
            F[now][0].place(p[0], p[1], s["km"], s["state"], p[2], p[3], s["now"], s["plus"], s["minus"], c=near if away > 6 else s["c"], pages=s["pages"])
            if s.get("mark") and not s["pages"] and F[now][0].P: F[now][0].P[-1]["unchecked"] = True          # nothing that was checked speaks of it: the site says so
    bad = 0
    for i, f in F.items():
        if not f: continue
        if len(f[0].P) < 5: print(i, "has only", len(f[0].P), "places")
        try: f[0].write(date, LAW + rules + ZONES, f[1])
        except SystemExit as e: print(i, e); bad = 1
    sys.exit(bad)


if __name__ == "__main__": main(sys.argv[1], sys.argv[2], sys.argv[3:])
