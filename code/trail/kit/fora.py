"""Ways by land and passages by sea beyond Britain, France and Belgium, for the lives built by construir.py (pessoa.py: wide = box and, if wanted, cell).
The coast is that of today (Natural Earth, public domain) and the ground is chao.py's, so forests are not seen there. Answers are in miles and have the shape construir.py uses."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chao, leitor          # leitor puts tools/ on the path
import mar, viagem

MI = 1.609344
WORD = dict(road="on roads", open="over open country", marsh="through desert or marsh", moor="over mountains")
r4 = lambda cs: [[round(x, 4) for x in c] for c in cs]


class Abroad:
    def __init__(self, box, roads=(), cell=0.06, straits=()):
        self.cell = cell; self.areas = [a for a in chao.rough() if any(box[0] < x < box[2] and box[1] < y < box[3] for x, y in a[2])]; self.ground = chao.Ground(box, chao.coast(box), roads, cell, self.areas, straits)

    def land(self, a, b, party, key, names):
        near = chao.km(a, b) / MI
        if near < max(1.5, 0.4 * self.cell * 69):
            days = near / party["per_day"]; line = r4([a, b])
            return dict(coords=line, miles=round(near, 1), days=round(days, 2), days_text=viagem.days_text(days), party=key, by_ground=dict(road=round(near, 1)), roads=[], text=f"{party['name']}: {near:.1f} miles in a straight line.", check="", fits=None,
                        directions=[dict(ground="road", road=None, miles=round(near, 1), coords=line, text=f"From {names[0]}, {near:.1f} miles in a straight line, to {names[1]}.", n=1)], why_way="The two places are too close together for the ground map used abroad, so the line is straight.")
        slow = dict(dict(road=1, open=1.4, moor=2.5, marsh=2.5), **{k: v for k, v in party["slow"].items() if k in ("road", "open", "moor", "marsh")}); w = self.ground.route(a, b, dict(slow=slow, per_day=party["per_day"] * MI))
        by = {k: round(v / MI, 1) for k, v in w["by"].items() if round(v / MI, 1)}; total = round(sum(by.values()), 1); dirs = []
        for i, s in enumerate(w["stretches"]):
            where = next((f" ({n})" for k, n, r in self.areas if k == s["ground"] and mar.inside(s["coords"][len(s["coords"]) // 2], r)), "") if s["ground"] in ("moor", "marsh") else ""
            text = (f"From {names[0]}, " if i == 0 else "Then ") + f"{s['km'] / MI:.0f} miles {'on ' + s['road'] if s['road'] else WORD[s['ground']] + where}" + (f", to {names[1]}." if i == len(w["stretches"]) - 1 else ".")
            dirs.append(dict(n=i + 1, ground=s["ground"], road=s["road"], miles=round(s["km"] / MI, 1), coords=r4(chao.thin(s["coords"], 25 * self.cell * 10)), text=text))
        return dict(coords=r4(w["coords"]), miles=total, days=round(w["days"], 2), days_text=viagem.days_text(w["days"]), party=key, by_ground=by, roads=w["roads"], text=f"{party['name']}: {total:.0f} miles, {viagem.days_text(w['days'])} on the way at {party['per_day']} miles a day on a road. Of the miles, {', '.join(f'{by[k]:.0f} {WORD[k]}' for k in WORD if k in by)}.",
                    check="", fits=None, directions=dirs, why_way=f"The model takes the way that costs the least time over the ground map used abroad, which knows the coast and the mountains and only the roads drawn for this page. It is {total:.0f} miles against {near:.0f} in a straight line.")

    def sea(self, a, b, names):
        w = self.ground.sail(a, b); nm = w["km"] / 1.852; runs = mar.courses(w["coords"], least=max(3.0, nm / 12)); told = mar.courses_told(runs)
        return dict(coords=r4(w["coords"]), nm=round(nm, 1), approach=[0, 0], courses=mar.courses_words(runs),
                    directions=[dict(ground="sea", road=None, miles=round(r["nm"] / mar.NM_PER_MILE, 1), coords=r4(r["coords"]), text=(f"From {names[0]}, " if i == 0 else "") + f"{told[i]} sea miles {r['point']} over the water" + (f" to {names[1]}." if i == len(runs) - 1 else ".")) for i, r in enumerate(runs)])
