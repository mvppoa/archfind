"""Fetches the files the owner said yes to on 23 December 2026 for the whole lives of Dom Pedro I and Dom Pedro II, and nothing else.
Usage: python -I -X utf8 tools/baixar_vidas.py
Maps and data go to trail/pedro/download/, the seven documents to documents/dom_pedro_i/pdf/ and documents/dom_pedro_ii/pdf/.
Each is checked for size and kind, for the sum its source lists when it lists one, and each archive for its contents; nothing is
unpacked or opened. A file that fails is set aside as .rejected. A page that asks for a check in a browser is not worked around.
Addresses, sizes, SHA-256 sums and licences are written to trail/pedro/download/files-lives.json.
"""
import datetime, hashlib, json, os, re, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, download
from baixar_pedro import HEAD, active_content, problems

MAPS = os.path.join(ROOT, "trail", "pedro", "download")
FIRST, SECOND = (os.path.join(ROOT, "documents", n, "pdf") for n in ("dom_pedro_i", "dom_pedro_ii"))
COMMONS, ATACK = "https://upload.wikimedia.org/wikipedia/commons/", "https://cdn.vanderbilt.edu/t2-my/my-prd/wp-content/uploads/sites/133/"
MUSEU = "https://museuimperial.museus.gov.br/wp-content/uploads/"
PROGRAM = re.compile(r"\.(exe|dll|scr|com|bat|cmd|ps1|vbs|js|jse|wsf|msi|lnk|jar|hta|py|sh)$", re.I)
OLD = "texts of the 19th century in the public domain; the editors' introductions and notes may not be"


def data(name, url, size, title, source, licence, kind="zip", **sums):
    return dict(kind=kind, size=size, dest=os.path.join(MAPS, name), url=url, title=title, source=source, licence=licence, **sums)


def book(folder, url, size, title, source, licence=OLD):
    return dict(kind="pdf", size=size, dest=os.path.join(folder, url.rsplit("/", 1)[1]), url=url, title=title, source=source, licence=licence)


def spain(ident, name, size, md5, what, kind="zip"):
    return data(f"spain-{name}", f"https://dataverse.csuc.cat/api/access/datafile/{ident}", size, f"Railways of Spain, 1848 to 2023: {what}",
                "Guillermo Esteban-Oliver and Jordi Martí-Henneberg, CORA repository, doi 10.34810/data917", "CC BY 4.0", kind=kind, md5=md5)


def names(name, size, what):
    return data(f"geonames-{name}", f"https://download.geonames.org/export/dump/{name}", size, f"Place names: {what}", "GeoNames", "CC BY 4.0")


FILES = [
    data("cliwoc21-data.zip", "https://www.historicalclimatology.com/downloads/cliwoc21-data.zip", 93470966, "CLIWOC 2.1, noon positions from ships' logs, 1750 to 1854",
         "Historical Climatology", "no licence shown on its page: used for research here, not to be republished"),
    data("portugal-roads-1808.jpg", COMMONS + "d/d1/Carta_militar_das_principaes_estradas_de_Portugal_LOC_2010589541.jpg", 32456319,
         "Carta militar das principaes estradas de Portugal, 1808", "Library of Congress 2010589541, by Wikimedia Commons", "public domain", kind="jpg", sha1="73c3a16f5df6d2e907c3c2ebc27d2b3673ef8799"),
    data("rio-1808.jpg", COMMONS + "0/04/Planta_da_cidade_de_S._Sebasti%C3%A3o_do_Rio_de_Janeiro_LOC_2003682766.jpg", 2285921,
         "Planta da cidade de S. Sebastião do Rio de Janeiro, 1808", "Library of Congress 2003682766, by Wikimedia Commons", "public domain", kind="jpg", sha1="a914db3d9aaf0f81c25c1472254347107b12248d"),
    data("us-railroads-1826-1911.zip", ATACK + "2024/09/RR1826-1911Modified103123.zip", 16333253, "Railroads of the United States by year, 1826 to 1911",
         "Jeremy Atack, Vanderbilt University", "no licence shown on its page, only how to cite it: used for research here, not to be republished"),
    data("us-steamboat-rivers.zip", ATACK + "2016/02/SteamboatNavigatedRiverContigUSAprojection.zip", 4801640, "Rivers of the United States navigated by steamboats",
         "Jeremy Atack, Vanderbilt University", "no licence shown on its page, only how to cite it: used for research here, not to be republished"),
    spain(60294, "IberianGauge_Lines.zip", 839537, "7860ae799d8ab0b744422db7bc199cd3", "broad gauge lines"),
    spain(60290, "IberianGauge_Stations.zip", 141423, "f85b83a17212c3add5151dd36b9ca389", "broad gauge stations"),
    spain(60282, "NarrowGauge_Lines.zip", 651069, "9bb2a1fad5b88abc152fb7e1769f3965", "narrow gauge lines"),
    spain(60285, "NarrowGauge_Stations.zip", 84196, "379a38356d5e7c6e3ff847a0e66cf4d4", "narrow gauge stations"),
    spain(60298, "Readme.txt", 8721, "6a51b8056d0310829905d529597e6959", "description", kind="txt"),
    names("BR.zip", 7182914, "Brazil"), names("PT.zip", 1167089, "Portugal"), names("EG.zip", 1859303, "Egypt"),
    names("cities500.zip", 13964447, "towns of the world with more than 500 people"),
    book(FIRST, "https://digital.bbm.usp.br/bitstream/bbm/2166/1/45000008316_Output.o.pdf", 52795877,
         "Cartas de D. Pedro, principe regente do Brasil, a seu pae D. João VI, 1821 to 1822, edited by Eugenio Egas, 1916", "Biblioteca Brasiliana Guita e José Mindlin, University of São Paulo", "the letters are in the public domain (he died in 1834); the editor's notes of 1916 may not be; the library shows only its general notice of rights"),
    book(SECOND, "https://www2.senado.leg.br/bdsf/bitstream/handle/id/562127/Falas_do_Trono_1823-1889.pdf", 4520028,
         "Falas do Trono, 1823 to 1889", "Brazilian Senate library"),
    book(SECOND, MUSEU + "2020/09/1947-Vol.-08.pdf", 6050872, "Anuário do Museu Imperial, volume 8, 1947", "Museu Imperial, Petrópolis"),
    book(SECOND, MUSEU + "2020/09/1942-Vol.-03.pdf", 10858886, "Anuário do Museu Imperial, volume 3, 1942", "Museu Imperial, Petrópolis"),
    book(SECOND, MUSEU + "2020/09/1975-Vol.36.pdf", 3346971, "Anuário do Museu Imperial, volume 36, 1975", "Museu Imperial, Petrópolis"),
    book(SECOND, MUSEU + "2022/08/Inventario-dos-documentos-do-Arquivo-da-Casa-Imperial-do-Brasil-POB-Volume-1-1.pdf", 2182307,
         "Inventário dos documentos do Arquivo da Casa Imperial do Brasil (POB), volume 1, 2022", "Museu Imperial, Petrópolis", "a modern catalogue: dates and references may be used, its text not copied"),
    book(SECOND, MUSEU + "2020/09/Indice-dos-Diarios-atualizado.pdf", 121329, "Index of the diaries of Dom Pedro II", "Museu Imperial, Petrópolis", "a modern index: dates and references may be used, its text not copied"),
]


def in_archive(path):
    """What is wrong inside an archive, read from its list of contents and its own sums. Nothing is unpacked to disk."""
    out = []
    with zipfile.ZipFile(path) as z:
        for n in z.namelist():
            parts = n.replace("\\", "/").split("/")
            if ".." in parts or n.startswith(("/", "\\")) or ":" in n:
                out.append(f"a path that leaves its folder: {n}")
            elif PROGRAM.search(n):
                out.append(f"a program inside: {n}")
        bad = z.testzip()
        if bad:
            out.append(f"damaged: {bad}")
    return out


def wrong(path, f):
    if f["kind"] == "txt":
        n = os.path.getsize(path); out = [] if n == f["size"] else [f"size is {n} bytes, the source lists {f['size']}"]
    else:
        out = problems(path, f)
    if f.get("md5"):
        with open(path, "rb") as h:
            if hashlib.md5(h.read()).hexdigest() != f["md5"]:
                out.append("its MD5 sum is not the one the source lists")
    if not out and f["kind"] == "zip":
        out = in_archive(path)
    return out


def main():
    log, bad = [], 0
    for f in FILES:
        try:
            if not os.path.exists(f["dest"]) and download(f["url"], f["dest"], gap=2.0, max_bytes=f["size"] + 1) is None:
                raise ValueError("it is larger than its source said and was not kept")
            faults = wrong(f["dest"], f)
            if faults:
                os.replace(f["dest"], f["dest"] + ".rejected"); raise ValueError("set aside as .rejected: " + "; ".join(faults))
        except Exception as e:
            print("ERROR:", os.path.basename(f["dest"]), "from", f["url"], "-", type(e).__name__, e, flush=True); bad += 1
            continue
        with open(f["dest"], "rb") as h:
            raw = h.read()
        row = dict(file=os.path.relpath(f["dest"], ROOT).replace("\\", "/"), title=f["title"], source=f["source"], url=f["url"], licence=f["licence"], bytes=len(raw),
                   sha256=hashlib.sha256(raw).hexdigest(), fetched=datetime.date.fromtimestamp(os.path.getmtime(f["dest"])).isoformat())
        if f["kind"] == "pdf":
            row["active_content"] = active_content(f["dest"])
        log.append(row); print("ok", row["file"], row["bytes"], row.get("active_content", ""), flush=True)
    with open(os.path.join(MAPS, "files-lives.json"), "w", encoding="utf-8") as h:
        json.dump(log, h, ensure_ascii=False, indent=1)
    print(f"{len(log)} of {len(FILES)} files kept, {sum(r['bytes'] for r in log) / 1e6:.1f} MB; {bad} failed")
    return bad


if __name__ == "__main__":
    raise SystemExit(1 if main() else 0)
