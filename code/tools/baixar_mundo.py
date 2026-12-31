"""Fetches the texts for the nine rulers the owner asked for on 26 December 2026: Qin Shi Huang, Genghis Khan, Ögedei Khan, Alexander, Hideyoshi, Yi Sun-sin, Akbar, Cleopatra and Mansa Musa.
Usage: python -I -X utf8 -B tools/baixar_mundo.py archive [person ...]   |   python -I -X utf8 -B tools/baixar_mundo.py wikisource [person ...]
Plain text of works out of copyright, from archive.org (the machine reading of the printed page) and from Wikisource (Chinese, typed by its readers), to documents/<person>/texts/.
Each file is checked for size and kind; one that fails is set aside as .rejected. Addresses, sizes, SHA-256 sums and licences go to files.json (archive.org) and files.json in texts/ (Wikisource).
Nothing is opened or run. A page that asks for a check in a browser is not worked around.
"""
import datetime, hashlib, html, json, os, re, sys, urllib.parse
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import baixar_ricardo as R
from common import ROOT, get_json

ARCHIVE = dict(
    qin_shi_huang={"lesmemoireshisto0001edou": "chavannes_memoires_historiques_i_1895", "lesmmoireshisto03chgoog": "chavannes_memoires_historiques_iii_1898"},
    genghis_khan={"lifejenghizkhan00khgoog": "douglas_life_of_jenghiz_khan_1877", "histoiredesmongo01ohss": "dohsson_histoire_des_mongols_i_1834", "in.ernet.dli.2015.23988": "raverty_tabakat_i_nasiri_i_1881", "in.ernet.dli.2015.23989": "raverty_tabakat_i_nasiri_ii_1881",
        "historymongolss00howogoog": "SECONDARY_howorth_mongols_i_1876", "mediaevalresearc01bret": "bretschneider_mediaeval_researches_i_1888", "mediaevalresearc02bretuoft": "bretschneider_mediaeval_researches_ii_1888", "in.ernet.dli.2015.2380": "SECONDARY_barthold_turkestan_1928"},
    ogedei_khan={"histoiredesmongo02ohss": "dohsson_histoire_des_mongols_ii_1834", "journeyofwilliam00ruys": "rockhill_rubruck_and_carpini_1900", "textsversionsofj00hakluoft": "beazley_carpini_and_rubruquis_1903"},
    alexander={"cu31924026460752": "arrian_anabasis_chinnock1884", "plutarchslives07plut": "plutarch_lives_vii_perrin1919", "cu31924028252546": "mccrindle_invasion_of_india_1896", "quintuscurtiushi00curt": "curtius_history_of_alexander_1714", "historicallibra00bootgoog": "diodorus_booth_a_1814", "historicallibra01bootgoog": "diodorus_booth_b_1814",
        "b24872556_0003": "strabo_hamilton_falconer_iii_1857", "geograofstrablit02strauoft": "strabo_hamilton_falconer_ii_1856", "lifeofalexanderg00will": "SECONDARY_wheeler_alexander_1902"},
    toyotomi_hideyoshi={"lifetoyotomihid00denigoog": "dening_life_of_hideyoshi_1888", "historyofjapan00murd": "SECONDARY_murdoch_history_of_japan_to_1542_1910", "historyofjapan02murd": "SECONDARY_murdoch_yamagata_japan_1542_to_1651_1903", "transactionsasi30japagoog": "aston_invasion_of_korea_tasj_vi_1878", "in.ernet.dli.2015.70895": "aston_invasion_of_korea_tasj_ix_1881", "in.ernet.dli.2015.70897": "aston_invasion_of_korea_tasj_xi_1883",
        "histoireduchrist01char": "charlevoix_christianisme_au_japon_i_1828"},
    yi_sun_sin={"thehistoryofkore52127gut": "SECONDARY_hulbert_history_of_korea_i_1905", "thehistoryofkore52749gut": "SECONDARY_hulbert_history_of_korea_ii_1905", "storyofkorea00long": "SECONDARY_longford_story_of_korea_1911"},
    akbar={"in.ernet.dli.2015.55648": "akbarnama_i_beveridge1907", "in.ernet.dli.2015.55649": "akbarnama_ii_beveridge1907", "in.ernet.dli.2015.55650": "akbarnama_iii_beveridge", "in.ernet.dli.2015.32526": "ain_i_akbari_i_blochmann1873", "in.ernet.dli.2015.21211": "elliot_dowson_v_1873", "cu31924073036778": "elliot_dowson_a", "cu31924073036786": "elliot_dowson_b",
        "commentaryoffath00monsuoft": "monserrate_commentary_1922", "in.ernet.dli.2015.196147": "badauni_ii_lowe1884", "historyofhumayun00gulbrich": "gulbadan_humayun_nama_1902", "baburnamainengli02babuuoft": "baburnama_ii_1922", "cu31924024056503": "SECONDARY_smith_akbar_1917"},
    cleopatra={"plutarchslives09plutuoft": "plutarch_lives_ix_perrin1920", "diosromanhistory04cassuoft": "dio_iv_cary1916", "diosromanhistory05cassuoft": "dio_v_cary1917", "diosromanhistory06cassuoft": "dio_vi_cary1917", "appiansromanhist03appi": "appian_iii_white1913", "appiansromanhist04appi": "appian_iv_white1913",
        "caesarscommentar00caesrich": "caesar_commentaries_with_alexandrian_war_1870", "worksofflaviusj00joseuoft": "josephus_works_whiston1856", "suetonius01suet": "suetonius_i_rolfe1913", "b24872556_0003": "strabo_iii_hamilton_falconer1857", "plutarchslives07plut": "plutarch_lives_vii_perrin1919", "letterstoatticuswins03ciceuoft": "cicero_atticus_iii_winstedt1918", "empireofptolemi00maha": "SECONDARY_mahaffy_empire_of_the_ptolemies_1895", "lifetimesofcleop00weig": "SECONDARY_weigall_cleopatra_1914", "historyofegyptun0004edwy": "SECONDARY_bevan_ptolemaic_egypt_1927"},
    mansa_musa={"bub_gb_3dYOAAAAQAAJ": "ibn_khaldun_berberes_a_1854", "bub_gb_TXVBAAAAIAAJ": "ibn_khaldun_berberes_b_1854", "tarikhessoudanpa00sadauoft": "tarikh_es_soudan_houdas1900", "32882019262941-tarikhelfettach": "tarikh_el_fettach_1913", "bub_gb_Jc58NhYL6oMC": "ibn_batoutah_iv_1858", "india.history.resource.91094": "SECONDARY_al_omari_gaudefroy1927",
        "hautsngalnig01clozuoft": "SECONDARY_clozel_haut_senegal_niger_ii_1_1912", "hautsngalnig02clozuoft": "SECONDARY_clozel_haut_senegal_niger_ii_2_1912", "negrolandarabse01coolgoog": "SECONDARY_cooley_negroland_1841", "travelsdiscoveri41858bart": "barth_travels_iv_1857", "tropicaldependen00luga": "SECONDARY_shaw_tropical_dependency_1905", "monographiedeto00hacqgoog": "SECONDARY_hacquard_tombouctou_1900", "bub_gb_T9IOAAAAQAAJ": "ibn_khaldun_berberes_iii_1856", "bub_gb_ANcOAAAAQAAJ": "ibn_khaldun_berberes_iv_1856", "timbuctoomysteri00dubouoft": "SECONDARY_dubois_timbuctoo_1897"})
WIKI = dict(
    qin_shi_huang={f"史記/卷{n:03d}": f"shiji_{n:03d}" for n in (5, 6, 15, 28, 29, 73, 85, 86, 87, 88)} | {"漢書/卷036": "hanshu_036", "漢書/卷051": "hanshu_051", "水經注/19": "shuijing_19"},
    genghis_khan={"元史/卷001": "yuanshi_001", "皇元聖武親征錄": "shengwu_qinzhenglu", "長春真人西遊記/卷上": "changchun_xiyouji_1", "長春真人西遊記/卷下": "changchun_xiyouji_2", "蒙韃備錄": "mengda_beilu"} | {f"元朝秘史/卷{n:02d}": f"secret_history_{n:02d}" for n in range(1, 13)},
    ogedei_khan={"元史/卷002": "yuanshi_002", "元史/卷115": "yuanshi_115", "元史/卷146": "yuanshi_146", "黑韃事略": "heida_shilue", "金史/卷017": "jinshi_017", "金史/卷018": "jinshi_018", "元史/卷058": "yuanshi_058"},
    toyotomi_hideyoshi={"ja:川角太閤記": "kawasumi_taikoki", "ja:豊鑑": "toyokagami", "ja:柴田退治記": "shibata_taijiki", "ja:信長公記/我自刊我書": "shinchokoki", "明史/卷322": "mingshi_322", "明史/卷320": "mingshi_320"},
    yi_sun_sin={f"李忠武公全書/卷{'一 二 三 四 五 六 七 八 九 十 十一 十二 十三 十四'.split()[n - 1]}": f"chungmugong_jeonseo_{n:02d}" for n in range(1, 15)} | {f"懲毖錄/卷{'一 二'.split()[n - 1]}": f"jingbirok_{n:02d}" for n in (1, 2)} | {"懲毖錄/錄後雜記": "jingbirok_notes"})
WIKI_LICENCE = "the text is in the public domain; typed and checked by the readers of Wikisource (CC BY-SA 4.0)"


def plain(wikitext):
    """The words of a wiki page without its marks: notes in the text stay, in round brackets; tables of links and headers go."""
    s = re.sub(r"<!--.*?-->|<ref[^>]*/>|<ref.*?</ref>", "", wikitext, flags=re.S); s = re.sub(r"-\{(?:[^{}|]*\|)?([^{}]*)\}-", r"\1", s)
    for _ in range(6):
        s = re.sub(r"\{\{\s*(?:\*|註|注|小註|另|sic|SIC|small|smaller|YL|SKchar|SKchar2|ruby|參|僻字|专名|專名|書名|书名|ProperNoun|BookTitle|~|\+|quote|color|Annotate|annotate|校)\s*\|([^{}]*)\}\}", lambda m: "(" + m[1].split("|")[0] + ")" if m[0].lstrip("{ ")[:1] in "*註注小" else m[1].split("|")[0], s)
    s = re.sub(r"\{\{[^{}]*\}\}", "", s); s = re.sub(r"\{\{[^{}]*\}\}", "", s)
    s = re.sub(r"\[\[(?:[^\[\]|]*\|)?([^\[\]|]*)\]\]", r"\1", s); s = re.sub(r"<[^>]+>|'{2,}|__\w+__", "", s); return html.unescape(re.sub(r"\n{3,}", "\n\n", s)).strip() + "\n"


def bare(page):
    """The words of a page as the wiki lays it out: no readings beside the signs, no numbers of notes."""
    s = re.sub(r"<!--.*?-->|<(style|script|rt|rp)\b.*?</\1>|<sup\b[^>]*reference.*?</sup>", "", page, flags=re.S); s = re.sub(r"</(?:p|div|h\d|li|tr)>|<br[^>]*>", "\n", s)
    return re.sub(r"\s*\n\s*", "\n", html.unescape(re.sub(r"<[^>]+>", "", s))).strip() + "\n"


def wiki(who, page, name, lang="zh"):
    q = urllib.parse.urlencode(dict(action="query", prop="revisions", rvprop="ids|content", rvslots="main", titles=page, redirects=1, format="json", formatversion=2)); d = get_json(f"https://{lang}.wikisource.org/w/api.php?{q}", gap=4.0)["query"]["pages"][0]
    if "revisions" not in d: return dict(id=page, name=name, error="no such page")
    r = d["revisions"][0]; text = plain(r["slots"]["main"]["content"]) if lang == "zh" else bare(get_json(f"https://{lang}.wikisource.org/w/api.php?" + urllib.parse.urlencode(dict(action="parse", oldid=r["revid"], prop="text", format="json", formatversion=2)), gap=4.0)["parse"]["text"]); dest = os.path.join(ROOT, "documents", who, "texts", name + ".txt"); os.makedirs(os.path.dirname(dest), exist_ok=True)
    if len(text) < 400: return dict(id=page, name=name, error=f"only {len(text)} signs: {text[:200]!r}")
    b = text.encode("utf-8"); open(dest, "wb").write(b)
    return dict(id=page, kind="txt", title=d["title"], year="", size=len(b), bytes=len(b), licence=WIKI_LICENCE, url=f"https://{lang}.wikisource.org/w/index.php?oldid={r['revid']}", page=f"https://{lang}.wikisource.org/wiki/{urllib.parse.quote(page)}", dest=os.path.relpath(dest, ROOT).replace("\\", "/"), sha256=hashlib.sha256(b).hexdigest())


def keep(path, got):
    """Adds what was fetched to a list, in place of older lines for the same file."""
    os.makedirs(os.path.dirname(path), exist_ok=True); old = json.load(open(path, encoding="utf-8"))["files"] if os.path.exists(path) else []; new = {f.get("dest") or f.get("name"): f for f in old if "error" not in f} | {f.get("dest") or f.get("name"): f for f in got}
    json.dump(dict(fetched=datetime.date.today().isoformat(), files=list(new.values())), open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def one(job):
    who, i, n = job; dest = os.path.join(ROOT, "documents", who, "texts", n + ".txt")
    if os.path.exists(dest): return None
    f = R.text_of((i, n))
    if "error" in f: return f
    f["dest"] = dest; return R.fetch(f)


def main():
    what, only = sys.argv[1], sys.argv[2:]
    for who, books in (ARCHIVE if what == "archive" else WIKI).items():
        if only and who not in only: continue
        if what == "archive":
            with ThreadPoolExecutor(5) as pool: got = [f for f in pool.map(one, [(who, i, n) for i, n in books.items()]) if f]
            path = os.path.join(ROOT, "documents", who, "files.json")
        else:
            got = [wiki(who, p.removeprefix("ja:"), n, "ja" if p.startswith("ja:") else "zh") for p, n in books.items() if not os.path.exists(os.path.join(ROOT, "documents", who, "texts", n + ".txt"))]; path = os.path.join(ROOT, "documents", who, "texts", "files.json")
        if got: keep(path, got)
        for f in got: print("PROBLEM" if "error" in f else "ok", who, f.get("bytes", ""), os.path.basename(f.get("dest", f.get("name", ""))), f.get("error", ""), flush=True)


if __name__ == "__main__":
    main()
