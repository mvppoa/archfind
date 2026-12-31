"""Fetches the records of Edward IV and of George, Duke of Clarence, that the owner asked for on 26 December 2026, and what is needed for the life of Matthew Hopkins.
Usage: python -I -X utf8 -B tools/baixar_eduardo.py
Plain text of printed works out of copyright, from archive.org, to documents/edward_iv/texts/, documents/george_clarence/texts/ and documents/matthew_hopkins/texts/.
Works already saved for Richard III (documents/richard_iii/texts/) are not fetched again. Each file is checked for size and kind; one that fails is set aside as .rejected.
Addresses, sizes, SHA-256 sums and licences go to files.json in each folder. Nothing is opened or run.
"""
import datetime, json, os, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import baixar_ricardo as R
from common import ROOT

WANT = dict(
    edward_iv={
        "calendarofpatent00grea": "patent_rolls_1467-1477_1900", "calendarpatentr01changoog": "patent_rolls_unsure_a", "calendarpatentr00lytegoog": "patent_rolls_unsure_b",
        "collectionofordi00soci": "household_ordinances_1790", "issuesexchequer00exchgoog": "issues_of_the_exchequer_devon1837",
        "10213333bsb": "rotuli_parliamentorum_v", "bim_eighteenth-century_rotuli-parliamentorum-u_great-britain-parliamen_1767_6": "rotuli_parliamentorum_vi",
        "chroniclesofwhit00lond": "chronicles_of_the_white_rose_1845", "registrumabbatla0001henr": "whethamstede_register_i_riley1872",
        "calendarofstatep1186brow": "state_papers_venice_i_1864", "bim_eighteenth-century_itineraria-symonis-simeo_1778": "worcestre_itineraria_nasmith1778",
        "maireofbristowei00brisrich": "ricart_maire_of_bristowe_1872", "recordsofcityofn01norwuoft": "norwich_records_i_1906", "ahistoryshrewsb00blakgoog": "shrewsbury_i_owen_blakeway1825",
        "cu31924027939820": "manners_and_household_expenses_howard_1841", "politicalpoemsso02wrig": "political_poems_ii_wright1861", "s2id13276850": "archaeologia_xxvi_1836",
        "histoiredesrgn02basi": "basin_ii_1856", "mmoiresdephili03commuoft": "commynes_dupont_iii_1847", "historyofshrewsb02owen": "shrewsbury_ii_owen_blakeway1825",
        "lancasteryorkcen02rams": "SECONDARY_ramsay_lancaster_and_york_ii_1892", "edwardthefourth00stratuoft": "SECONDARY_stratford_edward_the_fourth_1910"},
    george_clarence={
        "historyofviceroy00gilb": "SECONDARY_gilbert_viceroys_of_ireland_1865", "historyoftewkesb00benn": "SECONDARY_bennett_history_of_tewkesbury_1830", "warwickcastleits01warwuoft": "SECONDARY_warwick_castle_and_its_earls_i_1903",
        "repcityexeter00greauoft": "exeter_records_report_1916", "30081003319039": "coventry_leet_book_part_a_1907", "30081012024240": "coventry_leet_book_part_b_1907", "cu31924028282055": "winchester_archives_bailey1856"},
    matthew_hopkins={
        "ahistorywitchcr00notegoog": "SECONDARY_notestein_witchcraft_in_england_1911", "b31350586": "SECONDARY_summers_discovery_of_witches_1928", "historystowmark00hollgoog": "SECONDARY_hollingsworth_history_of_stowmarket_1844",
        "bwb_S0-BVN-434": "SECONDARY_ewen_witch_hunting_and_witch_trials_1929", "per_witchcraft-in-europe-and-america_1646": "witches_of_huntingdon_1646", "b29331110": "tracts_witchcraft_kent_essex_suffolk_1838"})


def main():
    jobs = [(who, i, n) for who, books in WANT.items() for i, n in books.items()]
    def one(job):
        who, i, n = job; f = R.text_of((i, n))
        if "error" in f:
            return who, f
        f["dest"] = os.path.join(ROOT, "documents", who, "texts", n + ".txt")
        return who, R.fetch(f)
    with ThreadPoolExecutor(6) as pool:
        got = list(pool.map(one, jobs))
    for who in WANT:
        os.makedirs(os.path.join(ROOT, "documents", who), exist_ok=True)
        json.dump(dict(fetched=datetime.date.today().isoformat(), files=[f for w, f in got if w == who]), open(os.path.join(ROOT, "documents", who, "files.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for who, f in got:
        print("PROBLEM" if "error" in f else "ok", who, f.get("bytes", ""), os.path.basename(f.get("dest", f.get("name", ""))), f.get("error", ""))


if __name__ == "__main__":
    main()
