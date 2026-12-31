"""The days of one of the two Pedros for the site: every row of his table (documents/dom_pedro_ii/pedro_ii_acts.csv, documents/dom_pedro_i/pedro_i_acts.csv), with the place found by tools/lugares_pedro.py.

One file for the three languages: the words are his (Portuguese, not translated), the names of places, volumes and kinds of record are given in each.
Volumes 14, 20 and 21 of the son's diary survive only in a later translation, so of those a few words at most are shown.
Usage: python -I tools/montar_dias_pedro.py [pedro-i]          writes site/public/trail-pedro-ii-days.json and site/public/export/pedro-ii-days.csv, or those of pedro-i"""
import csv, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lugares_pedro as P
from tres import MONTHS
from trilha import whole
OUT, CSV = f"{P.ROOT}/site/public/trail-{P.ID}-days.json", f"{P.ROOT}/site/public/export/{P.ID}-days.csv"
KINDS = {"stay": ("the entry of the day", "a entrada do dia", "l'entrée du jour"), "letter": ("letter", "carta", "lettre"), "departure": ("departure", "partida", "départ"), "trip": ("departure and arrival", "partida e chegada", "départ et arrivée"), "arrival": ("arrival", "chegada", "arrivée"), "passing": ("passing", "passagem", "passage"), "visit": ("visit", "visita", "visite"),
         "stop": ("stop", "parada", "arrêt"), "return": ("return", "volta", "retour"), "landing": ("landing", "desembarque", "débarquement"), "embark": ("embarking", "embarque", "embarquement"), "sea": ("at sea", "no mar", "en mer"), "ceremony": ("ceremony", "cerimônia", "cérémonie"), "note": ("noted", "anotado", "noté")}
FIRST = (("trip", r"^departure, arrival"), ("letter", r"^writes to"), ("trip", r"^goes "), ("ceremony", r"birthday|closes|opens the|relics|lighted candle|corpus christi|festival|swears|oath|carries a staff|deputation|levee|coronation"), ("stay", r"stay|lodging|at home|rest day|night at|camp$"), ("sea", r"at sea|position|distance run|sighting|lookout|in port"), ("departure", r"depart|sails|leaving|^leaves"), ("arrival", r"arriv|^comes|^back from|anchored|moored|anchorage"), ("landing", r"landing"),
         ("embark", r"embark|transfer"), ("return", r"return"), ("passing", r"passing|cross|travels|travelling"), ("stop", r"stop|change of"), ("visit", r"visit|outing|trip to|watches|attends|dinner|inaugurat|walk|attended|court|companion|receiv|station"))
# a day whose entry names no place: carried over from an entry before it, or worked out from where he lived
CARRIED, TAKEN = r"base carried over from (\d+) (\w+) (\d{4})", r"^day \[(my identification[:;]|inferred: )"
# what the table says of the date, told on the card: a pattern, then the sentence in English, Portuguese, French. The first that fits; the first six (SOFT) do not say that he was there.
NOTES = (("planned", "The words tell of something still to come; that it took place is not written here.", "As palavras falam de algo ainda por acontecer; que aconteceu, não está escrito aqui.", "Les mots parlent d'une chose encore à venir ; qu'elle ait eu lieu n'est pas écrit ici."),
         ("presence is not stated", "The letter tells of the event and does not say that he was there.", "A carta conta o acontecimento e não diz que ele estava lá.", "La lettre raconte l'événement et ne dit pas qu'il y était."),
         ("date of her letter", "The day is that of a letter his wife wrote in Rio: it tells where he was as far as she knew.", "O dia é o de uma carta que a esposa escreveu no Rio: ela diz onde ele estava, até onde ela sabia.", "Le jour est celui d'une lettre que sa femme écrivit à Rio : elle dit où il était, à sa connaissance."),
         ("does not say he was", "The plan marks the place on this day and does not say that he was there.", "A planta marca o lugar neste dia e não diz que ele estava lá.", "Le plan marque le lieu ce jour-là et ne dit pas qu'il y était."),
         ("his presence is inferred", "The words speak of the royal family without naming him; that he was there is inferred.", "As palavras falam da família real sem o nomear; que ele estava lá é dedução.", "Les mots parlent de la famille royale sans le nommer ; sa présence est déduite."),
         (r"Santos gives \d+ March|other sources give", "This source gives another day than the others, which are followed here.", "Esta fonte dá outro dia que as demais, seguidas aqui.", "Cette source donne un autre jour que les autres, suivies ici."),
         ("is not named: he is one of", "The words speak of the Prince Regent's sons or of his family; he is one of them and is not named.", "As palavras falam dos filhos ou da família do príncipe regente; ele é um deles e não é nomeado.", "Les mots parlent des fils ou de la famille du Prince régent ; il en fait partie et n'est pas nommé."),
         ("the day before the letter, computed", "The letter names the day of the week; the date is reckoned from the letter's own.", "A carta dá o dia da semana; a data foi calculada pela da própria carta.", "La lettre donne le jour de la semaine ; la date est calculée d'après celle de la lettre."),
         ("Debret gives no date", "The source gives no date; this is the day of the event it tells of, known from other records.", "A fonte não dá data; este é o dia do acontecimento que ela conta, conhecido por outros registros.", "La source ne donne pas de date ; c'est le jour de l'événement qu'elle raconte, connu par d'autres documents."),
         ("this text says the steamer sailed", "On 6 July he was expected to leave on the 8th; this book says that the steamer sailed on the 10th.", "Em 6 de julho esperava-se que partisse no dia 8; este livro diz que o vapor saiu no dia 10.", "Le 6 juillet, on attendait son départ pour le 8 ; ce livre dit que le vapeur partit le 10."),
         ("hour not known", "The hour in the print cannot be right and is not used.", "A hora do impresso não pode estar certa e não é usada.", "L'heure imprimée ne peut être juste et n'est pas employée."),
         ("^latest hour", "The hour is the latest possible: the words say before it.", "A hora é a mais tardia possível: as palavras dizem antes dela.", "L'heure est la plus tardive possible : les mots disent avant elle."),
         (r"\bcomputed\b", "The source names the feast, not the date; the day is reckoned from the calendar of that year.", "A fonte cita a festa, não a data; o dia foi calculado pelo calendário daquele ano.", "La source nomme la fête, non la date ; le jour est calculé d'après le calendrier de cette année."),
         ("month uncertain", "The month is uncertain: the heading says December, the editors and the later entries another month.", "O mês é incerto: o título diz dezembro, os editores e as entradas seguintes dizem outro mês.", "Le mois est incertain : le titre dit décembre, les éditeurs et les entrées suivantes un autre mois."),
         ("^day uncertain", "The scan does not show the day clearly; this one is likely.", "A digitalização não mostra o dia com clareza; este é o provável.", "La numérisation ne montre pas bien le jour ; celui-ci est probable."),
         (r"the Fallas do throno", "Two sources of the time give different days; this is the day of the official text.", "Duas fontes da época dão dias diferentes; este é o dia do texto oficial.", "Deux sources de l'époque donnent des jours différents ; celui-ci est le jour du texte officiel."),
         ("garbled", "The sentence is garbled in the source, and the hour may belong to another place.", "A frase está truncada na fonte, e a hora pode ser de outro lugar.", "La phrase est altérée dans la source, et l'heure peut être celle d'un autre lieu."),
         ("Wikisource title", "The letter has no date at the top; the day is that of its title in the transcription.", "A carta não tem data no alto; o dia é o do título na transcrição.", "La lettre n'a pas de date en tête ; le jour est celui de son titre dans la transcription."),
         (r"^(hour )?approximate|pouco exato|a little before the hour|^about (the hour|\d)", "The hour is given as about right, not exact.", "A hora é dada como aproximada, não exata.", "L'heure est donnée comme approximative."),
         ("^range(: | \\d)", "The words speak of several days; the record stands on one of them.", "As palavras falam de vários dias; o registro está num deles.", "Les mots parlent de plusieurs jours ; la note est placée à l'un d'eux."),
         (TAKEN, "The entry of this day names no place; it is worked out from where he lived in those months and from the days beside it.", "A entrada deste dia não cita lugar; ele foi deduzido de onde ele morava nesses meses e dos dias vizinhos.", "L'entrée de ce jour ne nomme aucun lieu ; il est déduit de l'endroit où il vivait ces mois-là et des jours voisins."),
         ("since yesterday|day after the letter|gives no date", "The day is reckoned from what is written of the day beside it.", "O dia foi deduzido do que está escrito do dia vizinho.", "Le jour est déduit de ce qui est écrit du jour voisin."),
         (r"morning|afternoon|evening|anoitecer|midday|after noon|at noon", "Only the part of the day is given.", "Só a parte do dia é dada.", "Seule la partie de la journée est donnée."))
SOFT = 6          # so many of the notes above are of days when his presence is not told
WHOSE = {"another's": 1, "official": 2, "later": 3, "museum": 3}          # whose words, when not his own; 3 is a later work, which no record of the day confirms yet
MENDED = dict(en="Some letters that the scan reads wrongly are put right here.", pt="Algumas letras que a digitalização lê errado foram corrigidas aqui.", fr="Quelques lettres que la numérisation lit mal sont corrigées ici.")
SHORT = 120          # letters shown of a later translation


def kind(place_type):
    """The kind of a record from the wording of the table: what it begins with decides, then what it holds."""
    t = place_type.lower()
    hits = [(m.start(), n, k) for n, (k, p) in enumerate(FIRST) if (m := re.search(p, t))]
    return min(hits)[2] if hits else "note"


def others():
    """day-sources.txt of his folder: the sources that are not a numbered volume of the diary."""
    out = {}
    for l in open(P.DIR + "/day-sources.txt", encoding="utf-8"):
        if l.strip() and not l.startswith("#"):
            f, _, v = l.strip().partition(" = "); k, url, *t, lang, whose = [x.strip() for x in v.split(" | ")]
            out[f] = (k, dict(url=url, short=dict(zip(("en", "pt", "fr"), t, strict=True)), **({} if lang == "pt" else {"l": lang}), **({"other": WHOSE[whose]} if whose in WHOSE else {}), **({"mute": 1} if whose == "museum" else {})))
    return out


def source(r, more):
    """The key of a row's source and what is said of it."""
    if m := re.search(r"VOL(\d+)", r["source_file"]):
        v = int(m[1]); late = {"late": 1} if "translation" in r["authenticity"] else {}
        return str(v), dict(url=f"https://museuimperial.museus.gov.br/wp-content/uploads/2020/09/VOL{v:02d}.pdf", short=dict(en=f"Diary, vol. {v}", pt=f"Diário, vol. {v}", fr=f"Journal, vol. {v}"), **late)
    f = os.path.basename(r["source_file"])
    if (k := f"{f} @ {r['drafted_by']}") in more:          # a volume that holds the letters of more than one person
        return more[k]
    if f not in more:
        raise SystemExit(f"{P.LIFE['dir']}/day-sources.txt has no line for {f}, a source of the table ({r['date']})")
    return more[f]


def words(r):
    """The words of the record on one line."""
    return " ".join((whole(r["quote"]) if "OCR" in r.get("surviving_copy", "") + r.get("authenticity", "") else re.sub(r"(?<=[a-z])-\n(?=[a-z])", "", r["quote"])).split())


def cut(q):
    return q if len(q) <= SHORT else q[:SHORT].rsplit(" ", 1)[0].rstrip(" ,;:") + "…"


def build():
    R = P.table(); at = P.placed(R); N, doubt, did, read = P.names(), P.doubts(), P.dids(), P.reads(); places, index, rows, loose, src, more = [], {}, [], [], {}, others(); kinds = list(KINDS); used = set()
    fixed = {"sea": {"en": "at sea", "pt": "no mar", "fr": "en mer"}, "none": {"en": "place not written", "pt": "lugar não escrito", "fr": "lieu non écrit"}}
    for i in P.order(R):
        r, a = R[i], at[i]; v, about = source(r, more); src[v] = about; n = fixed.get(a["how"]) or N.get(a["name"]) or dict.fromkeys(("en", "pt", "fr"), a["name"])
        k = (n["en"], a["how"], *(a["c"] or ())); index.setdefault(k, len(index))
        if len(places) < len(index):
            places.append(dict(n=n, c=a["c"], how=a["how"]))
        x = dict(row=r["row"], **(dict(d=r["date"][:10]) if P.dated(r) else dict(zip("ab", P.span(r)))), p=index[k], t=kinds.index(kind(r["place_type"])), q="" if about.get("mute") else cut(words(r)) if about.get("late") else read.get(r["row"]) or words(r), s=v, say=r["place"])
        if k := did.pop((r["date"], r["place"], r["place_type"]), None):
            x["did"] = k
        elif len(r["place_type"].split()) > 3 and not r["place_type"].startswith(("stay (", "writes to")):
            x["did"] = r["place_type"]
        if r["authenticity"].startswith("the Senado da Câmara's own record"):
            x["o"] = 2          # printed among his letters, but the city council's own text
        if m := re.search(r"PDF p\. (\d+)", r["source"]):
            x["g"] = int(m[1])
        if len(r["date"]) > 10 and P.dated(r):
            x["u"] = int(r["date"][11:13]) * 60 + int(r["date"][14:16])
        if m := re.search(r"to (\d\d):(\d\d)$", r["date"]):
            x["w"] = int(m[1]) * 60 + int(m[2])
        if m := re.search(CARRIED, r["date_exact_or_range"]):
            x["from"] = f"{m[3]}-{MONTHS['en'].index(m[2]) + 1:02d}-{int(m[1]):02d}"
        if m or re.search(TAKEN, r["date_exact_or_range"]):
            x["e"] = 1
        elif P.assumed(r["place"]):
            x["a" if P.dated(r) else "as"] = 1          # a is the first day of a record without a day
        if (r["date"], r["place"]) in doubt:
            x["doubt"] = doubt[r["date"], r["place"]]; used.add((r["date"], r["place"]))
        if r["row"] in read:
            x["doubt"] = {l: " ".join(t for t in (x.get("doubt", {}).get(l), MENDED[l]) if t) for l in MENDED}
        if P.dated(r):
            hit = [k for k, (p, *_) in enumerate(NOTES) if re.search(p, r["date_exact_or_range"])]; away, plain = ([k for k in hit if (k < SOFT) == s][:1] for s in (True, False))
            x.update(zip(("note", "more"), away + plain))
            if away:
                x["soft"] = 1
        (rows if P.dated(r) else loose).append(x)
    if set(doubt) - used:
        raise SystemExit(f"places.txt: a doubt about no row of the table: {set(doubt) - used}")
    if did:
        raise SystemExit(f"places.txt: a description of no row of the table: {list(did)}")
    return dict(places=places, types=[dict(k=k, **dict(zip(("en", "pt", "fr"), KINDS[k]))) for k in kinds], sources=src, notes=[dict(zip(("en", "pt", "fr"), t)) for _, *t in NOTES], rows=rows, loose=loose)


def export(D):
    """The same records as a table to take away and to cite: the place as the source has it in the table, where it is drawn and how that was settled, the words, the page, the address."""
    R = P.table(); at = dict(zip((r["row"] for r in R), P.placed(R))); R = {r["row"]: r for r in R}; how = {"town": "the town named", "inside": "a spot in the town, drawn at its middle", "near": "set by hand, approximate", "sea": "at sea, from the position or the shore named", "none": "no place written"}
    with open(CSV, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f); w.writerow(["row_in_table", "day", "hour", "until", "how_dated", "place_in_table", "drawn_at", "latitude", "longitude", "how_placed", "geonames", "place_assumed", "kind", "words", "language_of_words", "source", "pdf_page", "address", "standing", "caveat"])
        for x in D["rows"] + D["loose"]:
            r, a, p, s = R[x["row"]], at[x["row"]], D["places"][x["p"]], D["sources"][x["s"]]; hour = lambda u: "" if u is None else f"{u // 60:02d}:{u % 60:02d}"
            w.writerow([x["row"], x["d"] if "d" in x else f"{x['a']} to {x['b']}", hour(x.get("u")), hour(x.get("w")), r["date_exact_or_range"], r["place"], p["n"]["en"], *([f"{p['c'][1]:.5f}", f"{p['c'][0]:.5f}"] if p["c"] else ["", ""]), how[p["how"]], a["id"], "yes" if x.get("e") or x.get("a" if "d" in x else "as") else "",
                        D["types"][x["t"]]["en"], x["q"], s.get("l", "pt"), r["source"], x.get("g", ""), s["url"], r["authenticity"], " ".join(t for t in (*(D["notes"][x[k]]["en"] for k in ("note", "more") if k in x), x.get("doubt", {}).get("en", "")) if t)])


if __name__ == "__main__":
    D = build(); export(D)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(D, f, ensure_ascii=False, separators=(",", ":"))
    print(len(D["rows"]), "rows,", len(D["loose"]), "without a day,", len({r["d"] for r in D["rows"]}), "days,", len(D["places"]), "places,", len(D["sources"]), "sources,", round(os.path.getsize(OUT) / 1e6, 2), "MB")
