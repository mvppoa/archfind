"""Fetches the records of King Richard III that the owner asked for on 25 December 2026, and nothing else.
Usage: python -I -X utf8 -B tools/baixar_ricardo.py
Plain text of printed editions out of copyright: archive.org, to documents/richard_iii/texts/.
The Richard III Society's own free PDFs (the signet register Harley 433, the exchequer warrants, documents printed in The Ricardian):
to documents/richard_iii/pdf/. They are modern editions: kept here for research, dates and short words used, never republished.
Each file is checked for size and kind, each PDF for active content; one that fails is set aside as .rejected. Nothing is opened.
Addresses, sizes, SHA-256 sums and licences go to documents/richard_iii/files.json.
"""
import datetime, hashlib, json, os, sys, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, UA, download, get_json
from baixar_pedro import ACTIVE

HOME = os.path.join(ROOT, "documents", "richard_iii")
TEXTS, PDFS = os.path.join(HOME, "texts"), os.path.join(HOME, "pdf")
PD = "public domain (printed before 1931); the machine reading of the page has mistakes"
SOCIETY = "https://richardiii.net/wp-content/uploads/"
MODERN = "modern edition, copyright of the Richard III Society or the author, free to read on its site: for research here, not to be republished"

BOOKS = {  # archive.org item: our name
    "YASRS098": "york_civic_records_i_1475-1487_raine1939", "letterspapersil01gair": "letters_papers_richard_iii_i_gairdner1861",
    "letterspapersil02gair": "letters_papers_richard_iii_ii_gairdner1863", "ingulphschronicl00ingu": "croyland_chronicle_continuations_riley1854",
    "bib_fict_5751649": "croyland_latin_fulman1684", "b30517023": "rous_historia_regum_angliae_hearne1745",
    "edwardfourth00camduoft": "warkworth_chronicle_halliwell1839", "historieofarriva01brucuoft": "arrivall_of_edward_iv_bruce1838",
    "threebooksofpoly29verg": "polydore_vergil_ellis1844", "memoirsofsirthom02cayluoft": "more_history_of_richard_iii_cayley1808",
    "chroniclesoflond00kinguoft": "chronicles_of_london_kingsford1905", "newchroniclesofe00fabyuoft": "fabyan_chronicle_ellis1811",
    "cu31924027939861": "howard_household_books_1481-1490_collier1844", "privypurseexpens00nicouoft": "wardrobe_accounts_edward_iv_1480_nicolas1830",
    "excerptahistoric00bentuoft": "excerpta_historica_bentley1831", "plumptoncorrespo04plumuoft": "plumpton_correspondence_stapleton1839",
    "pastonlettersad05gairuoft": "paston_letters_v_gairdner1904", "pastonlettersad06gairuoft": "paston_letters_vi_gairdner1904",
    "stonorletterspap02king": "stonor_letters_ii_kingsford1919", "celypapersselect00malduoft": "cely_papers_malden1900",
    "documentsrelatin00atthrich": "middleham_college_documents_atthill1847", "christchurchlett00shepuoft": "christ_church_letters_sheppard1877",
    "literaecantuarie03cant": "literae_cantuarienses_iii_sheppard1889", "christchurchcant00searrich": "stone_chronicle_canterbury_searle1902",
    "originallettersi01elliuoft": "ellis_original_letters_series1_i_1825", "lettersenglihist01elliuoft": "ellis_original_letters_1846_i",
    "originallettersn3s01elliuoft": "ellis_original_letters_series3_i_1846", "letterskingseng04hallgoog": "letters_of_the_kings_i_halliwell1846",
    "cu31924007439221": "foedera_syllabus_ii_hardy1873", "fderaconventione05ryme": "foedera_v_hague1741",
    "battlebosworthf01huttgoog": "battle_of_bosworth_hutton_nichols1813", "bishoppercysfoli03percuoft": "percy_folio_iii_bosworth_ballads_1868",
    "memoirsofphilipd01comm": "commines_i_scoble1877", "memoirsofphilipd02commiala": "commines_ii_scoble1856",
    "recueildescroniq05wavr": "waurin_v_1447-1471_hardy1891", "rollsofyorfabric00yorkrich": "york_minster_fabric_rolls_raine1859",
    "registerofguildo00guilrich": "york_corpus_christi_guild_skaife1872", "historicalcollec00gairrich": "gregory_chronicle_gairdner1876",
    "threefifteenthce00gairrich": "three_fifteenth_century_chronicles_gairdner1880", "anenglishchronic00camduoft": "english_chronicle_1377-1461_davies1856",
    "materialsforhist01camp": "materials_henry_vii_i_campbell1873", "materialsforhist02camp": "materials_henry_vii_ii_campbell1877",
    "hallschronicleco00halluoft": "hall_chronicle_1809", "historyofliferei00buckuoft": "buck_history_1647",
    "grantsetcfromcro00englrich": "grants_of_edward_v_nichols1854", "recordsofborough02nott": "nottingham_records_ii_stevenson1883",
    "historiaedunelme00gauf": "durham_scriptores_tres_raine1839", "libervitaeeccles00durhrich": "durham_liber_vitae_1841",
    "gri_33125011569627": "drake_eboracum_1736", "calendarofdocume04grea": "bain_documents_scotland_iv_1888",
    "accountslordhig01offigoog": "scottish_treasurer_accounts_i_1473-1498_dickson1877", "calendarofrecord00glouuoft": "gloucester_records_stevenson1893",
    "historicaldescri00hatc": "salisbury_hatcher1834", "gwaithpoeticalwo02lewiuoft": "lewis_glyn_cothi_1837",
    "annalsofcambridg01coopuoft": "annals_of_cambridge_i_cooper1842", "gracebookaconta00englgoog": "cambridge_grace_book_a_leathes1897",
    "lifeofwilliamway00chanuoft": "waynflete_magdalen_college_chandler1811", "testamentaebora05claygoog": "testamenta_eboracensia_iii_1865",
    "testamentaebora00socigoog": "testamenta_eboracensia_iv_1869", "collectionofallw00nichuoft": "royal_wills_nichols1780",
    "recordsofborough02leic": "leicester_records_ii_bateson1901", "coventryleetboo00unkngoog": "coventry_leet_book_1907",
    "ahistorycollege00noblgoog": "college_of_arms_noble1804",
    "pastonlettersad03gairuoft": "paston_letters_iii_gairdner1904", "pastonlettersad04gairuoft": "paston_letters_iv_gairdner1904",
    "camdenmiscell01camduoft": "camden_miscellany_i_lincolnshire_rebellion_1470", "letterspapersill22stev": "wars_in_france_ii2_worcester_annals_stevenson1864",
    "chronicleoflondo00nicouoft": "chronicle_of_london_nicolas1827", "cu31924027926298": "fifteenth_century_chronicles_kingsford1913",
    "RecherchesSurLouisDeBrugesSeigneur": "louis_de_gruuthuse_van_praet1831", "lesmmoiresdemes01marcgoog": "olivier_de_la_marche_i_1825",
    "exchequerrollsof09scot": "exchequer_rolls_scotland_ix_1886", "historyofpontefr00foxg": "pontefract_fox1827",
    "antiquitiesofwar00dugd": "dugdale_warwickshire_1656", "annalsofwindsorb01tigh": "annals_of_windsor_i_1858",
    "manuscriptsofhis03greauoft": "rutland_manuscripts_1888", "englishcoronatio00legg": "coronation_records_legg1901",
    "extractsaccountr02surtuoft": "durham_account_rolls_ii", "historiescotlan02murigoog": "leslie_history_of_scotland",
    "historyofliferei00gairuoft": "SECONDARY_gairdner_life_of_richard_iii_1898", "richardiiiasduke01halsuoft": "SECONDARY_halsted_richard_iii_i_1844",
    "richardiiiasduke02halsuoft": "SECONDARY_halsted_richard_iii_ii_1844", "thelifeandreignofedwardthefo1": "SECONDARY_scofield_edward_iv_i_1923",
    "thelifeandreignofedwardthefo2": "SECONDARY_scofield_edward_iv_ii_1923",
}
PAPERS = [("2021/09/Vol_1_Introduction.pdf", "harley_433_i_introduction"), ("2021/09/Vol_1_pp1-289.pdf", "harley_433_i"),
          ("2021/09/Vol_2_Introduction.pdf", "harley_433_ii_introduction"), ("2021/09/Vol_2_pp1-230.pdf", "harley_433_ii"),
          ("2021/09/Vol_3_Introduction.pdf", "harley_433_iii_introduction"), ("2021/09/Vol_3_pp1-260.pdf", "harley_433_iii"),
          ("2021/09/Vol_4_Index.pdf", "harley_433_iv_index"),
          ("2026/12/Warrants-for-Issues-1461-85-Dec-2026.pdf", "exchequer_warrants_e404_1461-1485"),
          ("2021/08/05-64-The-Chancellors-File-Part-1.pdf", "chancellors_file_1"), ("2021/08/05-66-The-Chancellors-File-Part-2.pdf", "chancellors_file_2"),
          ("2021/08/05-67-The-Chancellors-File-Part-3-Conclusion.pdf", "chancellors_file_3")]


def problems(path, kind, size):
    data = open(path, "rb").read()
    out = [f"size is {len(data)}, the source lists {size}"] if size and len(data) != size else []
    if kind == "pdf":
        out += [] if data.startswith(b"%PDF-") else ["it does not begin as a pdf"]
        out += [f"active content {a}" for a in ACTIVE if a != "/AA" and a != "/OpenAction" and a.encode() + b" " in data]
    elif data[:200].lstrip().lower().startswith((b"<!doctype", b"<html")) or b"\0" in data[:4000]:
        out.append("it is not plain text")
    return out


def fetch(f):
    try:
        if not os.path.exists(f["dest"]):
            os.makedirs(os.path.dirname(f["dest"]), exist_ok=True)
            download(f["url"], f["dest"], gap=0.5)
        wrong = problems(f["dest"], f["kind"], f.get("size"))
        if wrong:
            os.replace(f["dest"], f["dest"] + ".rejected")
            return dict(f, error="; ".join(wrong))
        data = open(f["dest"], "rb").read()
        return dict(f, bytes=len(data), sha256=hashlib.sha256(data).hexdigest(), dest=os.path.relpath(f["dest"], ROOT).replace("\\", "/"))
    except Exception as e:
        return dict(f, error=repr(e))


def text_of(item):
    ident, name = item
    try:
        m = get_json(f"https://archive.org/metadata/{ident}", gap=0.3)
        md, t = m["metadata"], [x for x in m["files"] if x["name"].endswith("_djvu.txt")]
        if not t:
            return dict(id=ident, name=name, error="no plain text there")
        return dict(id=ident, kind="txt", title=md.get("title"), year=md.get("year") or md.get("date"), size=int(t[0]["size"]), licence=PD,
                    url=f"https://archive.org/download/{ident}/{urllib.parse.quote(t[0]['name'])}", page=f"https://archive.org/details/{ident}",
                    dest=os.path.join(TEXTS, name + ".txt"))
    except Exception as e:
        return dict(id=ident, name=name, error=repr(e))


def paper(item):
    url = SOCIETY + item[0]
    r = urllib.request.urlopen(urllib.request.Request(url, method="HEAD", headers={"User-Agent": UA}), timeout=60)
    return dict(kind="pdf", title=item[1].replace("_", " "), url=url, size=int(r.headers.get("Content-Length") or 0), licence=MODERN,
                page="https://richardiii.net/research/ricardian-resources/", dest=os.path.join(PDFS, item[1] + ".pdf"))


def main():
    with ThreadPoolExecutor(5) as pool:
        texts = list(pool.map(text_of, BOOKS.items()))
        papers = [paper(p) for p in PAPERS]
        ready = [f for f in texts + papers if "error" not in f]
        print(f"{len(ready)} files, {sum(f['size'] for f in ready) / 1e6:.0f} MB", flush=True)
        got = [f for f in texts if "error" in f] + list(pool.map(fetch, ready))
    json.dump(dict(fetched=datetime.date.today().isoformat(), files=got), open(os.path.join(HOME, "files.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for f in got:
        print("PROBLEM" if "error" in f else "ok", f.get("bytes", ""), os.path.basename(f.get("dest", f.get("name", ""))), f.get("error", ""))


if __name__ == "__main__":
    main()
