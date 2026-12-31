"""The rulers of England built from one shelf of books for each age (trail/england and the shelves on it): every life keeps the rules of tests/test_york.py.
Run: .venv/Scripts/python.exe -X utf8 -B -m unittest tests.test_kings"""
import json, pathlib, sys, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from tests import test_york as york
from tests.test_york import ROOT, Life, leitor, miles, N

# id: (first record, first place), death, last stop, last place, crossings, some of the people, fewest records hidden, finds away from him because the text says that he only gave the order
QUEENS = {"mary-i", "elizabeth-i", "mary-ii", "anne", "victoria"}
KINGS = {
    "edward-the-elder": (("0880-01-01", "Winchester"), "0924-07-17", "burial", "Winchester", 0, {"alfred", "aethelflaed", "aethelwold", "athelstan"}, 25, {"witham"}),
    "athelstan": (("0898-01-01", "Winchester"), "0939-10-27", "burial", "Malmesbury", 0, {"alfred", "sihtric", "constantine", "olafg", "edmund"}, 25, set()),
    "edmund-i": (("0921-01-01", "Winchester"), "0946-05-26", "burial", "Glastonbury", 0, {"athelstan", "dunstan", "leofa"}, 12, set()),
    "eadred": (("0923-01-01", "Winchester"), "0955-11-23", "burial", "Winchester", 0, {"edmund", "dunstan", "eric", "wulfstan"}, 12, set()),
    "eadwig": (("0940-01-01", "Shaftesbury"), "0959-10-01", "burial", "Winchester", 0, {"edgar", "dunstan", "aelfgifu"}, 7, set()),
    "edgar": (("0943-01-01", "Shaftesbury"), "0975-07-08", "burial", "Glastonbury", 0, {"dunstan", "aelfthryth", "kenneth"}, 13, set()),
    "edward-the-martyr": (("0962-01-01", "Winchester"), "0978-03-18", "shaftesbury", "Shaftesbury", 0, {"edgar", "aelfthryth", "dunstan"}, 10, set()),
    "aethelred": (("0966-01-01", "Winchester"), "1016-04-23", "burial", "Saint Paul's in London", 3, {"emma", "eadric", "sweynf", "cnutc", "edmundi"}, 25, set()),
    "sweyn": (("0960-01-01", "The Isefjord, for Roskilde"), "1014-02-03", "burial", "York", 8, {"cnut", "ulfcytel", "aethelredii"}, 16, {"roskilde"}),
    "edmund-ironside": (("0990-01-01", "Winchester"), "1016-11-30", "burial", "Glastonbury", 0, {"cnut", "eadric", "aethelredii"}, 20, set()),
    "cnut": (("0995-01-01", "The Isefjord, for Roskilde"), "1035-11-12", "burial", "Winchester", 19, {"sweynf", "emma", "edmundi", "olafh"}, 40, set()),
    "harold-i": (("1016-01-01", "Northampton"), "1040-03-17", "grave", "St Clement Danes", 0, {"cnut", "emma", "alfrede", "godwin"}, 8, set()),
    "harthacnut": (("1018-01-01", "Winchester"), "1042-06-08", "burial", "Winchester", 3, {"cnut", "emma", "harold1", "tovi"}, 9, {"worcester"}),
    "edward-the-confessor": (("1003-01-01", "Islip"), "1066-01-05", "burial", "Westminster", 9, {"emma", "godwin", "edith", "harold2"}, 30, set()),
    "harold-ii": (("1022-01-01", "Bosham"), "1066-10-14", "burial", "Waltham", 14, {"tostig", "williamd", "haraldh", "edwardc"}, 40, set()),
    # 1087 to 1399
    "william-ii": (("1057-01-01", "Caen"), "1100-08-02", "burial", "Winchester", 11, {"robertc", "anselm", "flambard", "tirel"}, 40, set()),
    "stephen": (("1096-01-01", "Blois"), "1154-10-25", "faversham", "Faversham", 5, {"matilda", "queenm", "robertg", "marshal"}, 60, set()),
    "henry-ii": (("1133-03-05", "Le Mans"), "1189-07-06", "fontevraud", "Fontevraud Abbey", 25, {"eleanor", "becket", "younghenry", "marshal"}, 90, {"ewloe"}),
    "richard-i": (("1157-09-08", "Oxford"), "1199-04-06", "fontevraud99", "Fontevraud Abbey", 13, {"saladin", "philip", "john", "leopold"}, 45, set()),
    "john": (("1166-12-24", "Oxford"), "1216-10-19", "burial", "Worcester", 18, {"arthur", "langton", "marshal", "briouze"}, 2500, set()),
    "henry-iii": (("1207-10-01", "Winchester"), "1272-11-16", "burial", "Westminster", 10, {"montfort", "hubertb", "edward1", "matthew"}, 2300, set()),
    "edward-i": (("1239-06-17", "Westminster"), "1307-07-07", "burial", "Westminster", 14, {"eleanor", "wallace", "balliol", "bruce"}, 2500, set()),
    "edward-ii": (("1284-04-25", "Caernarfon"), "1327-09-21", "burial", "Gloucester", 7, {"gaveston", "isabella", "despenser", "bruce"}, 1500, set()),
    "edward-iii": (("1312-11-13", "Windsor"), "1377-06-21", "burial", "Westminster", 18, {"philippa", "blackprince", "mortimer", "chaucer"}, 2400, set()),
    "richard-ii": (("1367-01-06", "Bordeaux"), "1400-02-14", "westminster13", "Westminster", 7, {"anne", "henry4", "gaunt", "tyler"}, 400, set()),
    "edward-v": (("1470-11-02", "Westminster, the sanctuary"), "1483-10-31", "lost", "The Tower of London", 0, {"edward4", "woodville", "gloucester", "rivers", "buckingham", "york2"}, 15, set()),
    "henry-iv": (("1367-04-15", "Bolingbroke"), "1413-03-20", "burial", "Canterbury", 5, {"richard2", "hotspur", "glyndwr", "scrope", "joan", "arundelt"}, 90, set()),
    "henry-v": (("1386-09-16", "Monmouth"), "1422-08-31", "burial", "Westminster", 8, {"katherinev", "henry4", "clarence1", "hotspur", "sigismund", "charles6"}, 100, {"gracedieu"}),
    "henry-vi": (("1421-12-06", "Windsor"), "1471-05-21", "burial", "Chertsey", 2, {"margaret", "york", "warwick", "edward4", "suffolk", "cade"}, 160, set()),
    "henry-viii": (("1491-06-28", "Greenwich"), "1547-01-28", "burial", "Windsor", 10, {"catherine", "anneb", "wolsey", "cromwell", "more", "jane"}, 900, set()),
    "edward-vi": (("1537-10-12", "Hampton Court"), "1553-07-06", "burial", "Westminster", 0, {"henry8", "somerset", "northumberland", "mary1"}, 130, set()),
    "mary-i": (("1516-02-18", "Greenwich"), "1558-11-17", "burial", "Westminster", 0, {"catherine", "philip", "pole", "elizabeth1", "janegrey", "wyatt"}, 110, set()),
    "elizabeth-i": (("1533-09-07", "Greenwich"), "1603-03-24", "burial", "Westminster", 0, {"anneb", "mary1", "cecil", "dudley", "essex", "maryscots"}, 950, set()),
    "james-i": (("1566-06-19", "Edinburgh Castle"), "1625-03-27", "burial", "Westminster Abbey", 3, {"mary", "anne", "charles1", "cecil", "buckingham", "fawkes"}, 320, set()),
    "charles-i": (("1600-11-19", "Dunfermline"), "1649-01-30", "buried49", "St George's Chapel, Windsor", 4, {"james1", "henrietta", "charles2", "rupert", "fairfax", "juxon"}, 403, set()),
    "charles-ii": (("1630-05-29", "St James's"), "1685-02-06", "buried85", "Westminster Abbey", 11, {"charles1", "james2", "jane", "careless", "monck", "catherine"}, 98, set()),
    "james-ii": (("1633-10-14", "St James's"), "1701-09-05", "buried01", "The English Benedictines, rue Saint-Jacques, Paris", 16, {"charles1", "charles2", "modena", "william3", "churchill", "louis14"}, 51, set()),
    "william-iii": (("1650-11-04", "The Hague"), "1702-03-08", "buried02", "Westminster Abbey", 21, {"mary2", "james2", "louis14", "schomberg", "bentinck", "burnet"}, 70, set()),
    "mary-ii": (("1662-04-30", "St James's"), "1694-12-28", "buried95", "Westminster Abbey", 2, {"james2", "anne", "william3", "wren", "purcell", "tenison"}, 25, set()),
    "anne": (("1665-02-06", "St James's"), "1714-08-01", "buried14", "Westminster Abbey", 2, {"george", "sarah", "gloucester", "marlborough", "harley", "masham"}, 51, set()),
    "george-i": (("1660-05-28", "Hanover"), "1727-06-11", "burial", "Hanover", 6, {"george2", "melusine", "kielmansegg", "cowperm", "walpoler", "handel"}, 15, set()),
    "george-ii": (("1683-10-30", "Herrenhausen"), "1760-10-25", "burial", "Westminster Abbey", 15, {"george1", "caroline", "frederick", "walpoler", "herveyj", "suffolkh"}, 32, set()),
    "george-iii": (("1738-06-04", "Norfolk House, St James's Square"), "1820-01-29", "burial", "St George's Chapel, Windsor", 0, {"charlotte", "george4", "burneyf", "willis", "pitty", "northl"}, 205, set()),
    "george-iv": (("1762-08-12", "St James's"), "1830-06-26", "burial", "St George's Chapel, Windsor", 7, {"george3", "carolineb", "fitzherbert", "knighton", "croker", "wellington"}, 59, set()),
    "william-iv": (("1765-08-21", "Buckingham House"), "1837-06-20", "burial", "St George's Chapel, Windsor", 10, {"george4", "adelaide", "jordan", "nelson", "victoria", "grey"}, 52, set()),
    "victoria": (("1819-05-24", "Kensington"), "1901-01-22", "burial", "Frogmore", 176, {"albert", "melbourne", "leopold", "disraeli", "brown", "edward7"}, 355, set()),
    "henry-vii": (("1457-01-28", "Pembroke"), "1509-04-21", "burial", "Westminster", 8, {"margaretb", "jasper", "elizabethy", "warbeck", "stanley", "richard3"}, 400, {"elven"}),
}

# Pairs of days that stand far apart all the same: George II drove from the beach at Lowestoft in a day, as the diaries say, and Victoria went to Scotland by steam, over the sea.
FAST = {"george-ii": [("lowestoft37", "stjames37")], "victoria": [("woolwich42", "granton42"), ("d1848-09-04", "balmoral48")]}


class King(Life):
    least, fast, last = 5, [], "burial"; narrow = {("oslo89", "kronborg90"), ("newport48", "hurst48")}
    def test_from_birth_to_grave(self):
        self.assertEqual((self.S[0]["lo"], self.S[0]["label"]), self.born); self.assertEqual((self.T["days"]["born"], self.T["days"]["died"]), (self.born[0], self.died)); self.assertEqual((self.S[-1]["id"], self.S[-1]["label"]), (self.last, self.grave))

    def test_no_day_puts_him_in_two_distant_places(self):
        """Dated letters now and then stand too far apart for one man. There are few of these pairs, and the page says at each that the records do not fit."""
        if not self.K.seal: return super().test_no_day_puts_him_in_two_distant_places()
        one = [s for s in self.S if s["days"] == 1 and s["c"]]; far = [(a["id"], b["id"]) for a, b in zip(one, one[1:]) if a["cc"] == b["cc"] == "GB" and miles([a["c"], b["c"]]) > 45 * max(1, N(b["lo"]) - N(a["lo"]))]
        told = {(l["a"], l["b"]): l["routes"][0]["travel"]["fits"] for l in self.T["legs"]}; self.assertLess(len(far), 0.07 * len(one)); self.assertEqual([x for x in far if told.get(x)], self.fast)

    def test_several_letters_of_a_stay_are_counted_in_good_english(self):
        bad = [m[0] for s in self.S for m in __import__("re").finditer(r"\b(?:[Tt]wo|[Tt]hree|[Ff]our|[Ff]ive|[Ss]ix|[Ss]even|[Ee]ight|[Nn]ine|[Tt]en|\d+) (?:meeting|entry|move|letter|signed grant|line|halt)\b[^.]{0,30}", s["what"])]; self.assertEqual(sorted(set(bad))[:5], [])

    def test_a_stay_from_a_full_table_is_not_called_a_day_unknown(self):
        whole = self.K.cfg.get("whole"); self.assertEqual({s["how"] == "lodged" for s in self.S if whole and s["lo"] >= whole and s["lo"] != s["hi"]}, {True} if whole else set()); self.assertFalse([s["id"] for s in self.S if s["how"] == "lodged" and not whole])

    def test_the_page_says_she_of_a_queen(self):
        """What the builder itself writes, beside the hand-written words, speaks of a queen as a woman."""
        if self.id not in QUEENS: return
        T = self.T; own = [l[k] for l in T["legs"] for k in ("cls_text", "note")] + [r["travel"].get(k, "") for l in T["legs"] for r in l["routes"] for k in ("check", "text")] + [T["roman"]["use_note"], T["days"]["reach_note"], *(m[1] for m in T["method"][-6:]), *(x for g in T["grades"].values() for x in g), *(p[k] for p in T["travel"]["parties"].values() for k in ("name", "who"))]
        own += [s["limits"] for s in self.S if s["limits"].startswith("It does not say how long")]; self.assertEqual([x for x in own if __import__("re").search(r"\b([Hh]e|[Hh]im|[Hh]is|himself|[Tt]he king|king's)\b", x)], []); self.assertTrue(T["lead"]["woman"])

    def test_he_reigned_in_the_years_the_register_gives(self):
        p = next(x for x in json.loads((ROOT / "site" / "public" / "people.json").read_text(encoding="utf-8"))["people"] if x["id"] == self.id)
        self.assertIn("England", p["nations"]); self.assertLessEqual(p["crown"][2], int(self.died[:4])); self.assertGreaterEqual(p["crown"][1], int(self.born[0][:4])); self.assertEqual(p["crown"][0], "England")


for _id, (_born, _died, _last, _grave, _sea, _names, _n, _apart) in KINGS.items():
    leitor_life = leitor.Life(_id); york.LIFE[_id] = leitor_life; _c = "".join(w.title() for w in _id.split("-"))
    globals()[_c] = type(_c, (King, unittest.TestCase), dict(id=_id, born=_born, died=_died, last=_last, grave=_grave, passages=_sea, names=_names, tested=_n, apart=_apart, fast=FAST.get(_id, []), __module__=__name__))
del Life, leitor_life


class Calendars(unittest.TestCase):
    """England changed its calendar in September 1752. George II is told in the old one, and George III, born in 1738, in that of today."""
    def test_days_after_the_change_are_in_the_calendar_of_today(self):
        for i, want in {"anne": "julian", "george-ii": "julian", "george-iii": "gregorian", "victoria": "gregorian"}.items():
            T = json.loads((ROOT / "site" / "public" / f"trail-{i}.json").read_text(encoding="utf-8")); self.assertEqual(T.get("calendar", "julian"), want, i); self.assertEqual("Julian" in T["days"]["note"], want == "julian", i)


class Succession(unittest.TestCase):
    def test_no_year_from_899_on_is_without_a_king(self):
        P = [p for p in json.loads((ROOT / "site" / "public" / "people.json").read_text(encoding="utf-8"))["people"] if (p.get("crown") or [""])[0] == "England"]
        years = {y for p in P for y in range(p["crown"][1], p["crown"][2] + 1)}; self.assertEqual([y for y in range(899, 1902) if y not in years], [])


if __name__ == "__main__":
    unittest.main()
