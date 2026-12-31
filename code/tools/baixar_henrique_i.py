"""Fetches the records of King Henry I of England that the owner asked for on 25 December 2026, and nothing else.
Usage: python -I -X utf8 -B tools/baixar_henrique_i.py
Plain text of printed editions out of copyright: archive.org, to documents/henry_i/texts/. No PDF, no picture, no program.
Each file is checked for size and kind; one that fails is set aside as .rejected. Nothing is opened.
Addresses, sizes, SHA-256 sums and licences go to documents/henry_i/files.json.
Not fetched: Regesta Regum Anglo-Normannorum II (Johnson and Cronne, 1956), still in copyright.
"""
import datetime, json, os, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import baixar_ricardo as kit
from common import ROOT

HOME = os.path.join(ROOT, "documents", "henry_i")
kit.TEXTS = os.path.join(HOME, "texts")

BOOKS = {  # archive.org item: our name. SECONDARY marks a modern study.
    "outlineitinerary00farruoft": "SECONDARY_farrer_outline_itinerary_henry_i_1920",
    "magnumrotulumsca00grea": "pipe_roll_31_henry_i_hunter1833", "magnumrotulumsc00huntgoog": "pipe_roll_31_henry_i_hunter1833_second_reading",
    "regestaregumangl01daviuoft": "regesta_i_1066-1100_davis1913", "cu31924028043663": "calendar_documents_france_round1899", "ancientchartersr10grea": "ancient_charters_round1888",
    "normaninstitutio00hask_0": "SECONDARY_haskins_norman_institutions_1918", "monasticonanglic01dugd_0": "monasticon_a", "b30455832_0001": "monasticon_i_1846", "b30455832_0004": "monasticon_iv_reading_1846",
    "ecclesiasticalhi02ordeuoft": "orderic_ii_forester1854", "ecclesiasticalhi03ordeuoft": "orderic_iii_forester1854", "ecclesiasticalhi04ordeuoft": "orderic_iv_forester1856",
    "ordericivitalish03ordeuoft": "orderic_latin_iii_leprevost1845", "ordericivitalis07deligoog": "orderic_latin_iv_leprevost1852", "ordericivitalish05ordeuoft": "orderic_latin_v_leprevost1855",
    "williamofmalmesb1847will": "malmesbury_kings_giles1847", "stubdegestisregumanglorum1": "malmesbury_latin_i_stubbs1887", "stubdegestisregumanglorum2": "malmesbury_latin_ii_stubbs1889", "degestispontificumhamil": "malmesbury_gesta_pontificum_hamilton1870",
    "chroniclehenryh00foregoog": "huntingdon_forester1853", "henriciarchidia00unkngoog": "huntingdon_latin_arnold1879",
    "chronicleofflore00flor": "florence_of_worcester_forester1854", "florentiiwigorni02flor": "florence_latin_ii_thorpe1849", "thechronicleofjohnofwoweaver": "john_of_worcester_weaver1908",
    "eadmerihistoria00eadmgoog": "eadmer_rule1884", "anglosaxonchroni00gile": "anglo_saxon_chronicle_giles1914", "TheAngloSaxonChronicle": "anglo_saxon_chronicle_gomme1909",
    "anglosaxonchroni01thor": "anglo_saxon_chronicle_old_english_thorpe1861", "anglosaxonchroni02thoruoft": "anglo_saxon_chronicle_thorpe1861",
    "symeonismonachiopera1": "symeon_i_arnold1882", "symeonismonachiopera2": "symeon_ii_arnold1885", "historicalworks00simegoog": "symeon_stevenson1855",
    "historianschurc00raingoog": "historians_york_a_raine", "historianschurc01raingoog": "historians_york_b_raine", "historiaedunelme00gauf": "durham_scriptores_tres_raine1839", "prioryofhexham01rain": "hexham_i_raine1864",
    "oeuvrescompltes00sugegoog": "suger_lecoy1867", "viedelouislegros00sugeuoft": "suger_molinier1887", "lachroniquedemor00mori": "morigny_mirot1912", "histoiredumeurt01piregoog": "galbert_pirenne1891",
    "chroniclesofreig03howl": "howlett_iii_gesta_stephani1886", "chroniclesofreig04howl": "howlett_iv_torigni1889", "libermonasterii00edwagoog": "hyde_edwards1866",
    "waltermapdenugis00mapwuoft": "map_latin_james1914", "denugiscurialiummrjames": "map_james1923", "maistrewacesrom01wacegoog": "wace_rou_ii_andresen1879", "masterwacehischr00waceuoft": "wace_taylor1837",
    "lestoriedesengle02gaim": "gaimar_ii_martin1889", "brutytywysogiono00cara": "brut_y_tywysogion_williams1860", "annalescambri20will": "annales_cambriae_williams1860", "liberlandavensi00reesgoog": "liber_landavensis_rees1840",
    "annalesmonastici01luar": "annales_monastici_i_margam_luard1864", "annalesmonastici02luar": "annales_monastici_ii_winchester_waverley_luard1865", "annalesmonastici03luar": "annales_monastici_iii_dunstable_luard1866", "annalesmonastici04luar": "annales_monastici_iv_osney_worcester_luard1869",
    "chroniconmonaste02abin": "abingdon_ii_stevenson1858", "chroniconabbati00abbegoog": "ramsey_chronicle_macray1886", "cartulariummonas0001vari": "ramsey_cartulary_i_hart1884",
    "historiaetcartul01glou": "gloucester_i_hart1863", "historiaetcartul02glou": "gloucester_ii_hart1865", "chroniconmonaste00battuoft": "battle_brewer1846", "libereliensisadf01thom": "liber_eliensis_stewart1848",
    "chroniconabbatid00eves": "evesham_macray1863", "cartulariummonasteriisanctijohannisb": "colchester_cartulary_i_moore1897", "historicalworks00stubgoog": "gervase_a_stubbs", "historicalworks00offigoog": "gervase_b_stubbs",
    "radulfidedicetod01dice": "diceto_i_stubbs1876", "chronicademailro00bann": "melrose_stevenson1835", "metricalchronicl02robe": "robert_of_gloucester_ii_wright1887",
    "redbookexcheque00hallgoog": "red_book_iii_constitutio_domus_regis_hall1896", "b30538804_0001": "black_book_i_hearne1774", "bim_eighteenth-century_textus-roffensis-accedu_ernulf-bishop-of-roches_1720": "textus_roffensis_hearne1720",
    "denecessariisobs00fitzuoft": "dialogus_de_scaccario_hughes1902", "quadripartitusei00liebuoft": "quadripartitus_liebermann1892", "selectchartersot00stubuoft": "select_charters_stubbs", "placitaanglonorm00bige": "placita_anglo_normannica_bigelow1879",
    "historyantiquiti01mado": "exchequer_i_madox1769", "bim_eighteenth-century_formulare-anglicanum-or_madox-thomas_1702": "formulare_anglicanum_madox1702", "fderaconventione01ryme": "foedera_i_hague1745",
    "sanselmicantuari03anse": "anselm_a_gerberon", "sanselmicantuari04anse": "anselm_b_gerberon", "sanselmicantuari05anse": "anselm_c_gerberon", "sanselmicantuari06anse": "anselm_d_gerberon", "sanctiivoniscarn02ivos": "ivo_of_chartres_ii_migne",
    "lifeletterssermo0001unse": "losinga_letters_goulburn1878", "chartersdocument00sali": "salisbury_charters_jones1891", "vetusregistrumsa01cath": "register_st_osmund_i_jones1883", "rouleauxdesmorts00deliuoft": "rouleaux_des_morts_delisle1866",
    "earlyscottishcha00lawruoft": "early_scottish_charters_lawrie1905", "scottishannalsfr00andeuoft": "scottish_annals_anderson1908",
    "earlyyorkshirech01farruoft": "early_yorkshire_charters_i_farrer1914", "earlyyorkshirech02farruoft": "early_yorkshire_charters_ii_farrer1915", "earlyyorkshirech03farruoft": "early_yorkshire_charters_iii_farrer1916",
    "NeustriaPiaSeuDeOmnibusEtSingulis": "neustria_pia_1663", "RecueilDesHistoriensDesGaulesEtDe12": "recueil_historiens_xii", "recueildeshistor13bouq": "recueil_historiens_xiii", "recueildeshistor15bouq": "recueil_historiens_xv",
    "reignofwilliamr01free": "SECONDARY_freeman_rufus_i_1882", "reignofwilliamr02free": "SECONDARY_freeman_rufus_ii_1882", "foundationsofeng02ramsuoft": "SECONDARY_ramsay_foundations_ii_1898", "robertcurthosedu00daviuoft": "SECONDARY_david_robert_curthose_1920",
    "louisvilegrosann00luchuoft": "SECONDARY_luchaire_louis_vi_annales_1890", "englandunderange01norguoft": "SECONDARY_norgate_angevin_kings_i_1887", "geoffreydemande00rounuoft": "SECONDARY_round_geoffrey_de_mandeville_1892",
    "feudalenglandhis00rounuoft": "SECONDARY_round_feudal_england_1895", "communeoflondono00rounuoft": "SECONDARY_round_commune_of_london_1899", "studiesonredbook00rounuoft": "SECONDARY_round_red_book_1898",
    "kinghenrybeaucle00hurruoft": "SECONDARY_hurry_henry_beauclerc_reading_1917", "octocentenaryofr00hurr": "SECONDARY_hurry_octocentenary_reading_1921", "historyantiquiti00dora": "SECONDARY_doran_reading_1835", "chroniclesofroya00balluoft": "SECONDARY_ballard_woodstock_1896",
    "lifetimesofstans02ruleuoft": "SECONDARY_rule_anselm_ii_1883",
}


def main():
    os.makedirs(kit.TEXTS, exist_ok=True)
    with ThreadPoolExecutor(6) as pool:
        found = list(pool.map(kit.text_of, BOOKS.items()))
        ready = [f for f in found if "error" not in f]
        print(f"{len(ready)} files, {sum(f['size'] for f in ready) / 1e6:.0f} MB", flush=True)
        got = [f for f in found if "error" in f] + list(pool.map(kit.fetch, ready))
    json.dump(dict(fetched=datetime.date.today().isoformat(), files=got), open(os.path.join(HOME, "files.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for f in got:
        print("PROBLEM" if "error" in f else "ok", f.get("bytes", ""), os.path.basename(f.get("dest", f.get("name", ""))), "|", str(f.get("title"))[:70], f.get("error", ""))


if __name__ == "__main__":
    main()
