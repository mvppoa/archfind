"""The people around the two emperors for their trails: the rows of the documents' table (people_around_acts.csv) with the places and texts of trail/pedro/around.txt, whose head explains it.

tools/montar_pedro.py and tools/montar_pedro_i.py call join() for each language, and take the sources and the table to take away from here. Every row must be told once in each life that holds
its day, and its words must stand in the saved source, on the page named: otherwise nothing is built.

    .venv/Scripts/python.exe -I -X utf8 -B tools/montar_pessoas.py [--take]          checks all of it; --take first copies the table of the documents as it is today
"""
import calendar, csv, os, re, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT
from tres import LANGS, MONTHS, day, each
from trilha import quote_in, whole

DOCS, HERE = f"{ROOT}/documents", f"{ROOT}/trail/pedro"
YEARS = {"pedro-i": ("1798-10-12", "1834-09-24"), "pedro-ii": ("1825-12-02", "1891-12-05")}
HOW = {"near": ("approximate", "aproximado", "approximatif"), "town": ("the mark is the middle of the town", "a marca é o centro da cidade", "la marque est le centre de la ville"),
       "sea": ("the ship's position that day", "a posição do navio nesse dia", "la position du navire ce jour-là")}
HOUR = {"at": ("{h}",) * 3, "about": ("about {h}", "por volta de {h}", "vers {h}"), "by": ("by {h}", "antes de {h}", "avant {h}")}
BOOK = {"santos_memorias_reino_do_brazil_1825_vol2_excerpts": "santos2", "armitage_history_of_brazil_1836_vol1_excerpts": "armitage1", "armitage_history_of_brazil_1836_vol2_excerpts": "armitage2",
        "sisson_galeria_1861_teresa_cristina_excerpt": "sisson", "sisson_galeria_1861_jose_bonifacio_excerpt": "sissonjb", "1947-Vol.-08": "leopoldina",
        "debret_1839_vol3_excerpts": "debret", "anuario_1953_jobim_letters_excerpts": "jobim"}
SISSON = dict(imprint=dict(en="Rio de Janeiro, 1859 to 1861 (transcription of Wikisource)", pt="Rio de Janeiro, 1859 a 1861 (transcrição do Wikisource)", fr="Rio de Janeiro, 1859 à 1861 (transcription de Wikisource)"),
              lang="pt", kind=dict(en="a biography printed in his reign, years after the events", pt="biografia impressa no reinado dele, anos depois dos fatos", fr="biographie imprimée sous son règne, des années après les faits"), edition="", short=dict.fromkeys(LANGS, "Sisson, Galeria dos Brasileiros Ilustres"))
NEW = {"jobim": dict(title="Cartas do ministro Drummond ao conselheiro Jobim, 1849 e 1850, em: Anuário do Museu Imperial, vol. 14", url="https://museuimperial.museus.gov.br/wp-content/uploads/2020/09/1953-Vol.-14.pdf", lang="pt", edition="",
                     short=dict(en="Drummond, letters from Lisbon", pt="Drummond, cartas de Lisboa", fr="Drummond, lettres de Lisbonne"), imprint=dict(en="Museu Imperial, Petrópolis, 1953 (PDF)", pt="Museu Imperial, Petrópolis, 1953 (PDF)", fr="Museu Imperial, Petrópolis, 1953 (PDF)"),
                     kind=dict(en="letters of the Brazilian minister in Lisbon, written that week", pt="cartas do ministro do Brasil em Lisboa, escritas naquela semana", fr="lettres du ministre du Brésil à Lisbonne, écrites cette semaine-là")),
       "sisson": dict(SISSON, title="S. A. Sisson, Galeria dos Brasileiros Ilustres: D. Teresa Cristina Maria", url="https://pt.wikisource.org/wiki/Galeria_dos_Brasileiros_Ilustres/Teresa_Cristina_Maria"),
       "sissonjb": dict(SISSON, title="S. A. Sisson, Galeria dos Brasileiros Ilustres: José Bonifácio de Andrada e Silva", url="https://pt.wikisource.org/wiki/Galeria_dos_Brasileiros_Ilustres/Jos%C3%A9_Bonif%C3%A1cio_de_Andrada_e_Silva")}


def stopped(why):
    raise SystemExit(f"around.txt: {why}")


def table():
    with open(f"{HERE}/people_around_acts.csv", encoding="utf-8-sig", newline="") as f:
        return [dict(r, row=n) for n, r in enumerate(csv.DictReader(f), 2)]


def three(t, what):
    p = [x.strip() for x in t.split(" | ")]
    return dict(zip(LANGS, p)) if len(p) == 3 and all(p) else stopped(f"no three languages in {what}: {t}")


def hand():
    """around.txt as {places, people, trust, stops, texts}."""
    H = dict(places={}, people={}, trust={}, stops=[], texts={}); block = None
    for x in open(f"{HERE}/around.txt", encoding="utf-8").read().splitlines():
        x = x.strip()
        if not x or x.startswith("#"):
            continue
        k, _, v = x.partition(" ")
        if k == "place":
            a, n = v.split(" || "); i, lat, lon, how = a.split(); H["places"][i] = dict(c=[float(lon), float(lat)], how=how, n=three(n, i))
        elif k == "person":
            a, *more = v.split(" || "); (life, i), name = a.split(" = ")[0].split(), a.split(" = ")[1]
            H["people"][life, name] = dict(id=i, **(dict(name=three(more[0], i), also=[t.strip() for t in more[1].split(",")], role=three(more[2], i)) if more else {}))
        elif k == "trust":
            a, t = v.split(" || "); H["trust"][a] = three(t, a)
        elif k in ("stop", "instead"):
            life, n, s = v.split(); H["stops"].append((k, life, int(n), s))
        elif k == "@":
            w = v.split(); rows = [int(t) for t in w if t.isdigit()]; place, trust, *opt = w[len(rows):]
            block = dict(place=place, trust=trust, page=next((int(o[2:]) for o in opt if o.startswith("p=")), None), hour=next((o for o in opt if o in (*HOUR, "nohour")), "nohour"))
            for n in rows:
                H["texts"][n] = block if n not in H["texts"] else stopped(f"row {n} stands there twice")
        elif k in "wqtd" and block is not None:
            block[k] = v
        else:
            stopped(f"a line that begins with {k}")
    return H


if __name__ == "__main__" and "--take" in sys.argv:          # before anything is checked: around.txt may tell rows that are new in the table
    shutil.copyfile(f"{DOCS}/dom_pedro_ii/people_around_acts.csv", f"{HERE}/people_around_acts.csv")
H, ROWS = hand(), table(); BY = {r["row"]: r for r in ROWS}


def span(r):
    """First and last day a row may stand on."""
    if m := re.match(r"range (\d{4}) to (\d{4})", r["date_exact_or_range"]):
        return f"{m[1]}-01-01", f"{m[2]}-12-31"
    p = [int(x) for x in r["date"][:10].split("-")]
    return (r["date"][:10],) * 2 if len(p) == 3 else (f"{p[0]}-{p[1]:02d}-01", f"{p[0]}-{p[1]:02d}-{calendar.monthrange(*p)[1]}") if len(p) == 2 else (f"{p[0]}-01-01", f"{p[0]}-12-31")


def lives(r):
    a, b = span(r)
    return [life for life, (born, died) in YEARS.items() if (life, r["person"]) in H["people"] and a <= died and b >= born]


def who(life, name):
    return H["people"][life, name]["id"]


def told():
    """Where each row is told: {(life, row): [(kind, stop)]}, kind being stop (a stop tells it), or row, or instead (the row, in place of what the stop said)."""
    out = {}
    for k, life, n, s in H["stops"]:
        out.setdefault((life, n), []).append((k, s))
    for n in H["texts"]:
        for life in lives(BY[n]):
            if [k for k, _ in out.get((life, n), [])] != ["instead"]:
                out.setdefault((life, n), []).append(("row", None))
    return out


def when(r, hour):
    a, b = span(r); h = r["date"][11:16]
    if a[:4] != b[:4]:
        return dict(en=f"some time from {a[:4]} to {b[:4]}", pt=f"em algum momento de {a[:4]} a {b[:4]}", fr=f"à un moment de {a[:4]} à {b[:4]}")
    if a != b:
        y, m = a[:4], int(a[5:7]) - 1
        return dict(en=f"{MONTHS['en'][m]} {y}, day not given", pt=f"{MONTHS['pt'][m]} de {y}, sem o dia", fr=f"{MONTHS['fr'][m]} {y}, sans le jour")
    return {l: day(a)[l] + (", " + HOUR[hour][i].format(h=h) if h and hour in HOUR else "") for i, l in enumerate(LANGS)}


def source(r):
    f = r["source_file"]
    return f"d{int(m[1])}" if (m := re.search(r"VOL(\d+)\.txt$", f)) else BOOK[os.path.splitext(os.path.basename(f))[0]]


def text(r, page):
    """The saved text a row's words must stand in: the page of the diary or of the yearbook, or the whole excerpt of a book."""
    path = f"{ROOT}/trail/pedro-i/text/leopoldina.txt" if r["source_file"].endswith(".pdf") else f"{DOCS}/{r['source_file']}"; t = open(path, encoding="utf-8").read()
    if not page:
        return whole(t)
    q = re.split(r"^=== PDF page (\d+) ===$", t, flags=re.M)
    return dict(zip(map(int, q[1::2]), q[2::2])).get(page) or stopped(f"no page {page} in {path}")


def entry(n):
    """One record in the three languages."""
    r, x = BY[n], H["texts"][n]; m = re.search(r"PDF p\. (\d+)", r["source"]); page = x["page"] or (int(m[1]) if m else None); key = source(r); a, b = span(r)
    english = key.startswith("armitage"); q = x.get("q") or " ".join(whole(r["quote"]).split()); body = text(r, page)
    if not quote_in(q, body) and not quote_in(q, whole(body)):
        stopped(f"row {n}: these words are not in {r['source_file']}, page {page}: {q}")
    tr = [t.strip() for t in x["t"].split(" | ")]; p = H["places"].get(x["place"]) if x["place"] != "-" else None
    if len(tr) != 2 or not all(tr) or x["trust"] not in H["trust"] or (x["place"] != "-" and not p):
        stopped(f"row {n}: a translation, a place or a trust is missing")
    tr = dict(zip([l for l in LANGS if l != ("en" if english else "pt")], tr)); what, doubt, w = three(x["w"], n), three(x["d"], n) if "d" in x else None, when(r, x["hour"])
    where = f"{'PDF ' if key == 'leopoldina' else ''}p. {page}" if page else (re.search(r"§ \d+", r["source"]) or [""])[0]

    def said(l):
        return dict(row=n, lo=a, hi=b, when=w[l], c=p and p["c"], place=p["n"][l] if p else "", rough=HOW[p["how"]][LANGS.index(l)] if p else "", what=what[l], quote=q, src=key, where=where, trust=H["trust"][x["trust"]][l] + (f". {doubt[l]}" if doubt else ""),
                    **({"h": r["date"][11:16]} if x["hour"] in HOUR and len(r["date"]) > 10 else {}), **({"quote_tr": tr[l]} if l in tr else {}))
    return each(said)


ENTRY = {n: entry(n) for n in H["texts"]}


def check():
    T = told()
    for r in ROWS:
        for life in lives(r) or stopped(f"row {r['row']}: {r['person']} stands in no life"):
            if len(T.get((life, r["row"]), [])) != 1:
                stopped(f"row {r['row']} ({r['person']}, {r['date']}) is told {len(T.get((life, r['row']), []))} times in {life}")


check()


def join(life, people, l):
    """The people of a trail in one language, with these records among theirs in the order of the days; who had none before stands right after the lead."""
    out, new = {p["id"]: dict(p, seen=list(p["seen"])) for p in people}, []; lead = people[0]["id"]
    for (one, name), h in H["people"].items():
        if one != life:
            continue
        mine = [ENTRY[n][l] for n in H["texts"] if BY[n]["person"] == name and life in lives(BY[n])]
        if h["id"] not in out:
            if "name" not in h:
                stopped(f"{h['id']} does not stand in {life} and has no name here")
            new.append(h["id"]); out[h["id"]] = dict(id=h["id"], name=h["name"][l], also=h["also"], role=h["role"][l], kind="person", seen=[])
        p = out[h["id"]]
        for k, where, n, s in H["stops"]:
            if where == life and BY[n]["person"] == name:
                if not any(x.get("stop") == s for x in p["seen"]):
                    stopped(f"row {n}: {h['id']} is not at the stop {s} of {life}")
                if k == "instead":
                    p["seen"] = [x for x in p["seen"] if x.get("stop") != s]
        p["seen"] = sorted(p["seen"] + mine, key=lambda x: (x["lo"], x["hi"]))          # a stable sort: inside a day the order of the stops, then that of around.txt
    order = [lead, *new, *(i for i in out if i != lead and i not in new)]
    return [out[i] for i in order]


def sources(life, have):
    """The sources these records add to those a trail names already: {key: {field: text or three languages}}."""
    out = {}
    for n in H["texts"]:
        k = source(BY[n])
        if life not in lives(BY[n]) or k in have or k in out:
            continue
        if k in NEW:
            out[k] = NEW[k]; continue
        v = int(k[1:]); m = re.search(r"VOLUME \d+ (.+?)\), PDF", BY[n]["source"]) or stopped(f"row {n}: a source without a title: {BY[n]['source']}")
        out[k] = dict(lang="pt", short=dict(en=f"Diary, vol. {v}", pt=f"Diário, vol. {v}", fr=f"Journal, vol. {v}"), title=f"Diário do Imperador D. Pedro II, volume {v}: {m[1].replace('EXÍLIO - ', 'Exílio, ')}", url=f"https://museuimperial.museus.gov.br/wp-content/uploads/2020/09/VOL{v:02d}.pdf", edition="",
                      imprint=dict(en="typed transcription, Museu Imperial, Petrópolis (PDF)", pt="transcrição datilografada, Museu Imperial, Petrópolis (PDF)", fr="transcription dactylographiée, Museu Imperial, Petrópolis (PDF)"),
                      kind=dict(en="his own diary, written the same day", pt="o diário dele, escrito no mesmo dia", fr="son propre journal, écrit le jour même"))
    return out


CSV = {"en": "The people around him, with place, words and source (CSV)", "pt": "As pessoas ao redor dele, com lugar, palavras e fonte (CSV)", "fr": "Les personnes autour de lui, avec lieu, mots et source (CSV)"}


def export(life, trail):
    """The rows of one life as a table to take away: each with where it is drawn, how that was set, the words, the page and how it is known. trail: the English one, as built."""
    src, T = trail["sources"], told(); P = {p["id"]: p for p in trail["people"]}
    with open(f"{ROOT}/site/public/export/{life}-people.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f); w.writerow(["row_in_table", "person", "day", "last_possible_day", "hour", "what", "place_in_table", "place_on_the_map", "latitude", "longitude", "how_placed", "words", "english_by_claude_unchecked", "source", "page", "url", "how_known", "stop"])
        for r in sorted((r for r in ROWS if life in lives(r)), key=lambda r: (*span(r), r["row"])):
            (k, s), = T[life, r["row"]]; p = P[who(life, r["person"])]; x = next(x for x in p["seen"] if (x.get("stop") == s if k == "stop" else x.get("row") == r["row"])); o = src[x["src"]]
            w.writerow([r["row"], p["name"], x["lo"], x["hi"], x.get("h", r["date"][11:16] if k == "stop" else ""), x["what"], r["place"], x["place"], *([f"{x['c'][1]:.5f}", f"{x['c'][0]:.5f}"] if x["c"] else ["", ""]), x["rough"], x["quote"], x.get("quote_tr", ""), o["title"], x["where"], o["url"], x["trust"], s or ""])


if __name__ == "__main__":
    print(len(ROWS), "rows;", {life: sum(life in lives(r) for r in ROWS) for life in YEARS}, "in each life;", sum(k == "stop" for v in told().values() for k, _ in v), "told by a stop")
