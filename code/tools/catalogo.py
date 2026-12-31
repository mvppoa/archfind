"""Builds catalogo/mapas.csv and catalogo/mapas.sqlite from maps/sources.csv.

sources.csv is never modified. Every changed year keeps the original value and the reason.
Usage: python -I tools/catalogo.py
"""
import collections, csv, os, re, sqlite3

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "maps", "sources.csv")
OUT = os.path.join(ROOT, "catalogo")

# Commons entries whose date field needs a human reading: filename part -> (year, precision, reason)
OVERRIDES = {
    "Map_of_ancient_Britain_1685": (1685, "ano", "ano no titulo; 1319 era o codigo P1319"),
    "C._410_Britannia": (1911, "aprox", "cerca de 1911; 1480 era o codigo P1480"),
    "Brittain_410": (None, "", "410 e a epoca retratada, nao a publicacao"),
    "D541-Voies": (None, "", "541 e numero de figura"),
    "Roman.Britain.north": (None, "", "desenho moderno; 350-400 e a epoca retratada"),
    "Map_of_Roman_Britain_Johnston": (1888, "aprox", "entre 1888 e 1897"),
    "Map_of_the_British_Isles_1578": (1578, "ano", "ano no titulo; 1319 era o codigo P1319"),
    "Nautical_chart_of_the_Mediterranean_area": (1492, "seculo", "seculo XV, antes de 1492"),
    "Histoire_des_Empereurs_romains": (1750, "seculo", "seculo XVIII, sem ano exato"),
    "Turkish_-_Maritime_Atlas": (1550, "seculo", "seculo XVI, sem ano exato"),
    "Ptolemaic_Europe": (1450, "seculo", "seculo XV, sem ano exato"),
    "24_of_Scotland_before_1700": (None, "", "1700 vem do titulo do livro, nao da publicacao"),
}
NOT_MAP = re.compile(r"exports?\b.*\bimports?|national debt|price of the sack|annual revenues", re.I)
CHECK = re.compile(r"\bviews?\b|\bportrait|\btable\b|elevation|section of|sections? |diagram|profile|"
                   r"chart (shewing|showing|representing)", re.I)
HIST = re.compile(r"roman|saxon|heptarch|antiqu|ancient|ptolem|britannia et hibernia|\ben \d{3}\b|"
                  r"anglo-sax|temporibus", re.I)
FORGED = re.compile(r"MappaBritanniaeFacie", re.I)


def fix_year(r):
    y = int(r["year"]) if r["year"].isdigit() else None
    for k, v in OVERRIDES.items():
        if k in r["filename"]:
            return v
    if re.match(r"\d+ of ", r["title"]):
        return None, "", "numero de pagina do livro, nao ano"
    m = re.search(r"QS:P\d*,\+(\d{4})-\S*?/(\d+)", r["date"])
    if m:
        n, prec = int(m[1]), int(m[2])
        p = "ano" if prec >= 9 else "decada" if prec == 8 else "seculo"
        if "circa" in r["date"]:
            p = "aprox"
        return n, p, "" if n == y else "ano lido do campo Wikidata"
    return y, "ano" if y else "", ""


def kind(r, rumsey):
    t = r["title"]
    if NOT_MAP.search(t) or "Holbein" in r["filename"]:
        return "nao_mapa"
    if "Playfair" in r["creator"]:
        return "revisar"
    if re.search(r"composite", t, re.I):
        return "composite"
    if CHECK.search(t):
        return "revisar"
    return "folha" if "Ordnance Survey" in r["creator"] else "mapa"


def main():
    rows = list(csv.DictReader(open(SRC, encoding="utf-8", newline="")))
    out = []
    for i, r in enumerate(rows, 1):
        rumsey = "Rumsey Hist" in r["source_institution"]
        y, prec, why = (int(r["year"]), "ano", "") if rumsey else fix_year(r)
        m = re.search(r"IIIF (\S+/manifest)", r["notes"])
        man = m[1] if m else ""
        alerts = []
        if FORGED.search(r["filename"]):
            alerts.append("baseado no falso 'Ricardo de Cirencester' de Bertram (seculo XVIII)")
        if y and y > 1899:
            alerts.append("publicado depois de 1899")
        out.append(dict(
            id=i, arquivo=r["filename"], titulo=r["title"], ano=y or "", precisao=prec,
            ano_original=r["year"], motivo_ano=why, tipo=kind(r, rumsey),
            retrata_passado=int(bool(HIST.search(r["title"]))), autor=r["creator"],
            instituicao=r["source_institution"], pagina=r["original_url"], licenca=r["licence"],
            manifesto=man, imagem_iiif=man.replace("/iiif/m/", "/iiif/").replace("/manifest", ""),
            lista=(re.search(r"List No ([\w.\-]+)", r["notes"]) or [0, ""])[1],
            alerta="; ".join(alerts)))
    os.makedirs(OUT, exist_ok=True)
    cols = list(out[0])
    with open(os.path.join(OUT, "mapas.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, cols); w.writeheader(); w.writerows(out)
    db = sqlite3.connect(os.path.join(OUT, "mapas.sqlite"))
    db.execute("DROP TABLE IF EXISTS mapas")
    db.execute(f"CREATE TABLE mapas ({', '.join(c + (' INTEGER PRIMARY KEY' if c == 'id' else '') for c in cols)})")
    db.executemany(f"INSERT INTO mapas VALUES ({','.join('?' * len(cols))})", [list(o.values()) for o in out])
    db.commit(); db.close()
    print("total", len(out), collections.Counter(o["tipo"] for o in out))
    ch = [o for o in out if str(o["ano"]) != o["ano_original"]]
    print("anos corrigidos", len(ch), "sem ano", sum(o["ano"] == "" for o in out))
    for o in ch:
        print(" ", o["ano_original"], "->", o["ano"] or "?", o["precisao"], "|", o["titulo"][:55], "|", o["motivo_ano"])
    print("ainda <1300:", [(o["ano"], o["titulo"][:40]) for o in out if o["ano"] and o["ano"] < 1300])
    for t in ("nao_mapa", "revisar"):
        print(t, [o["titulo"][:50] for o in out if o["tipo"] == t][:25])


if __name__ == "__main__":
    main()
