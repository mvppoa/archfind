"""What the rulers of England share, by era, so that each pessoa.py holds only what is said of one person. Used through  from reinos import saxon;  CFG = saxon(name=..., ...)."""

import re

_WHY = {"A": "A writer of the time, a charter or a letter names the ruler at the place."}

_queen = lambda t: re.sub(r"\bhis\b", "her", re.sub(r"\bking\b", "queen", t))          # a party of a ruling queen


def parties(court, army, riders, funeral, family, why):
    """The kinds of party, with the miles a day of each."""
    return dict(court=dict(name="A king's household", who="The king with his men, clerks and servants, with riding horses, pack horses and carts.", per_day=court, slow="court", why=why["court"]),
                army=dict(name="An army on the march", who="Mounted lords, men on foot, and carts.", per_day=army, slow="host", why=why["army"]),
                riders=dict(name="A party riding light", who="The king with a few men on good horses.", per_day=riders, slow="riders", why=why["riders"]),
                funeral=dict(name="A funeral procession", who="A hearse, with clergy and riders.", per_day=funeral, slow="court", why="No journey of a hearse in these years is timed. The pace is that of a court."),
                household=dict(name="A household with children", who="A family with servants and carts.", per_day=family, slow="court", why="Baggage trains are reckoned at about 20 miles a day at walking pace."))


def saxon(**own):
    """A ruler before 1066. The dates of the Chronicle are kept, and where its copies differ the stop says so."""
    c = dict(base="england-saxon", texts=[], kind="king", era="900 to 1066", era_words="before 1066", roads_file=None, wide=(-7.5, 48.0, 16.0, 60.0), wide_cell=0.06, usual="court", not_alive=["burial"], misfit="he went faster than the pace taken here, or one of the days is wrong",
        why_road="Assumed. This project drew it town to town for the years 900 to 1066. It follows a road that is thought to have been in use then: a Roman line, a ridgeway or a way between two forts. It is not a survey.",
        parties=parties(20, 15, 35, 18, 18, dict(court="Baggage trains are reckoned at about 20 miles a day at walking pace. King Athelstan was at Winchester on 28 May 934 and at Nottingham on 7 June, about 150 miles in ten days, which such a pace allows.",
            army="An army with men on foot and carts is put at 15 miles a day. Harold went faster in 1066.", riders="Routine travel on horseback is put at about 35 miles a day. Harold's ride to York in 1066 comes near it.")),
        pace_note="The pace of each kind of party is an estimate. It is checked on the few journeys of these years that have two dates.", sea_finding="", knots=(4.0, "No passage of his is timed in the texts. Four knots is a common reckoning for the sailing ships of the time in fair wind, and it says nothing of waiting."),
        grades=dict(A=["Named there by a text of the time", "The Chronicle, a charter or a writer who lived then names him at the place."], B=["Named there less directly", "The text leaves the day or the place open, or it is a good writer of a later time, such as John of Worcester or William of Malmesbury."],
                    C=["Told later", "Only a writer of long after tells it, or a modern study works it out."], D=["Worked out from others", "No text names him there. It follows from what the texts say of his army, his family or his court."]),
        not_done="The charters were read in the old printed editions of Kemble and Birch. A charter that modern scholars hold to be forged is not used for a stop, or the stop says so. The manuscripts were not seen.", find_hint="Type a name: Dunstan, Edgar, Emma")
    c.update(own); c["roads_file"] = c["roads_file"] or "roads-before-1066.geojson"
    c["method"] = own.get("method", []) + [["The Chronicle and its years.", "The Anglo-Saxon Chronicle is several books, and they do not always agree on the year. The translation of Giles of 1847 is used, in a later printing. Where scholars today correct the year, the corrected year is used and the stop says so."],
        ["Charters.", "Some royal charters say where and when they were given. They put the king at a place with his bishops and lords, and they are the best evidence of his road. The scans are of old Latin print, with many slips of the machine."]]
    return c


PORTS_1200 = {"Dover": ([1.3150, 51.1230], "GB"), "Sandwich": ([1.3410, 51.2750], "GB"), "Winchelsea": ([0.76, 50.915], "GB"), "Portsmouth": ([-1.1050, 50.7900], "GB"), "Dartmouth": ([-3.565, 50.335], "GB"), "Plymouth": ([-4.14, 50.355], "GB"), "the mouth of the Orwell": ([1.32, 51.94], "GB"), "the mouth of the Avon": ([-2.75, 51.51], "GB"), "Milford Haven": ([-5.13, 51.69], "GB"), "the mouth of the Dee": ([-3.25, 53.36], "GB"),
    "Wissant": ([1.655, 50.89], "FR"), "Dieppe": ([1.08, 49.935], "FR"), "the mouth of the Seine": ([0.08, 49.44], "FR"), "Barfleur": ([-1.255, 49.67], "FR"), "Saint-Malo": ([-2.03, 48.65], "FR"), "the haven of La Rochelle": ([-1.18, 46.15], "FR"), "the mouth of the Gironde": ([-1.08, 45.60], "FR"), "Sluys": ([3.36, 51.37], "NL"),
    "Waterford Harbour": ([-6.95, 52.15], "IE"), "Dublin Bay": ([-6.10, 53.34], "IE")}


def plantagenet(**own):
    """A king from William II to Richard II. Where his letters are dated, seal.txt holds a place for each day (see trail/england-plantagenet/work/selos.py)."""
    c = dict(base="england-plantagenet", died_last=True, texts=[], kind="king", era="1087 to 1399", era_words="of the 1100s to the 1300s", roads_file="roads-1087-1399.geojson", wide=(-11.0, 41.0, 13.0, 60.0), wide_cell=0.06, ground=(42.6, 58.4, 5.0), shores=["IE"], ports=PORTS_1200, usual="court", not_alive=["burial"],
        misfit="he went faster than the pace taken here, the clerks who dated the letters were apart from him, or one of the days is wrong",
        why_road="Assumed. This project drew it town to town for the years 1087 to 1399. It follows a road that the Gough map of about 1360 to 1400 or later maps show. It is not a survey.",
        parties=parties(20, 14, 35, 18, 18, dict(court="The daily tables of John and Edward I show a court with carts that moved about 12 to 25 miles on a day of travel. 20 miles are taken.",
            army="An army with men on foot and carts is put at 14 miles a day. The marches to Falkirk in 1298 and to Crécy in 1346, which are dated day by day, were often slower.", riders="Routine travel on horseback is put at about 35 miles a day. Kings in haste did more.")),
        pace_note="The pace of each kind of party is an estimate, checked on the days of the printed tables of John and Edward I.", sea_finding="", knots=(4.0, "Few passages of these kings are timed. Four knots is a common reckoning for the ships of the time in fair wind, and it says nothing of waiting."),
        grades=dict(A=["Named there by a text of the time", "A writer of the time, or a letter, names him at the place."], B=["Named there less directly", "Letters dated there in his name, or a text that leaves the day or the place open."],
                    C=["Told later, or worked out by a historian", "Only a writer of a later time tells it, or a modern study gives the place or the day."], D=["The seat of his office", "Letters dated where his chancery had its house, on days when nothing puts him elsewhere."]),
        not_done="The rolls themselves in The National Archives were not seen, only their printed forms in old scans. Names that the reading machine spoiled were left out.", find_hint="Type a name: a queen, a bishop, an enemy")
    c.update(own); return c


def letters(what, gap=6, seats=(), seat_gap=30, abroad=(), groups=(), table=False):
    """The seal settings of a king whose place on each day is known from dated letters (what: words for one of them)."""
    where = "The table gives the place where the king's letters were dated. The clerks were mostly with him, but not always." if table else "A letter shows where the clerks of his chancery worked that day. They were often with him, but not always."
    return dict(abroad=list(abroad), gap=gap, seat=set(seats), seat_gap=seat_gap, show=3, kinds={"all": what}, under={}, body=lambda q: q[0], says="The printed table puts his letters here on {n}." if table else "", title={False: "his letters dated here", True: "letters from the seat of his office"}, groups=list(groups),
        limits={False: where + " The name was put on the map by program, so a wrong town of the same name is possible.", True: "The chancery often sat here and could work while the king was away. This is weak evidence of where he slept."},
        proves={False: "The place and the day of his letters, from the printed " + ("table." if table else "rolls."), True: "Letters dated at the seat of the office, on days when nothing puts the king elsewhere."},
        about=[(r"scotland|the scots", "Scotland"), (r"\bships?\b|mariners", "ships"), (r"men at arms|archers|array", "soldiers"), (r"\bcastle\b", "castles"), (r"oyer and terminer", "judges sent out"), (r"\bpardon", "a pardon"), (r"protection", "a safe conduct or protection"), (r"abbot|abbey|prior|convent|bishop|church", "the church"), (r"safe.conduct", "a safe conduct"), (r"merchant|wool", "merchants"), (r"sheriff", "a sheriff"), (r"alienat|mortmain", "gifts of land"), (r"forest|deer|venison", "the forest")])


PORTS_1500 = dict(PORTS_1200, **{"Tenby": ([-4.690, 51.672], "GB"), "the haven of Le Conquet": ([-4.795, 48.358], "FR"), "the sea off Poole": ([-1.90, 50.62], "GB"), "Calais": ([1.848, 50.972], "FR"), "Boulogne": ([1.575, 50.732], "FR"), "Le Crotoy": ([1.60, 50.215], "FR"), "Southampton": ([-1.402, 50.893], "GB"), "Greenwich": ([-0.0057, 51.4850], "GB"), "Yarmouth": ([1.75, 52.57], "GB")})


def tudor(**own):
    """A ruler from Henry IV to Elizabeth I. Where dated letters or accounts name the place, seal.txt holds a place for each day."""
    c = dict(base="england-tudor", shelf="kings_1399_to_1603", died_last=True, texts=[], kind="king", era="1400s", era_words="of the 1400s and 1500s", roads_file="roads-1399-1603.geojson", wide=(-7.5, 46.0, 9.0, 57.5), wide_cell=0.05, ports=PORTS_1500, havens={k: v[0] for k, v in PORTS_1500.items()}, usual="court", not_alive=["burial"],
        misfit="he went faster than the pace taken here, the clerks who dated the letters were apart from him, or one of the days is wrong",
        why_road="Assumed. This project drew it town to town for the years 1399 to 1603. It follows a road that later maps show, and that the Gough map of about 1360 to 1400 shows in part. It is not a survey.",
        parties=parties(20, 16, 35, 18, 18, dict(court="The privy purse of Henry VII names his stops day by day. His court moved about 10 to 20 miles on a day of travel. 20 miles are taken.",
            army="An army with carts and guns is put at 16 miles a day.", riders="Routine travel on horseback is put at about 35 miles a day.")),
        pace_note="The pace of each kind of party is an estimate, checked on the days of the privy purse of Henry VII.", sea_finding="", knots=(4.0, "Four knots is a common reckoning for the ships of the time in fair wind, and it says nothing of waiting."),
        grades=dict(A=["Named there by a text of the time", "A writer of the time, a letter or an account names the ruler at the place."], B=["Named there less directly", "Letters dated there, or a text that leaves the day or the place open."],
                    C=["Told later, or worked out by a historian", "Only a writer of a later time tells it, or a modern study gives the place or the day."], D=["The seat of the office", "Letters dated where the clerks had their house, on days when nothing puts the ruler elsewhere."]),
        not_done="The rolls and account books in The National Archives were not seen, only their printed forms in old scans. Names that the reading machine spoiled were left out.", find_hint="Type a name: a queen, a bishop, an enemy")
    c.update(own)
    if c.get("sex") == "f": c["parties"] = {k: dict(p, name=_queen(p["name"]), who=_queen(p["who"])) for k, p in c["parties"].items()}
    return c


PORTS_1600 = dict(PORTS_1500, **{"Helsingborg": ([12.690, 56.045], "SE"), "Harwich": ([1.290, 51.950], "GB"), "Margate": ([1.385, 51.393], "GB"), "Gravesend": ([0.372, 51.447], "GB"), "Brixham": ([-3.510, 50.400], "GB"), "Cowes": ([-1.300, 50.768], "GB"), "Hurst Castle": ([-1.548, 50.708], "GB"), "Yarmouth, Isle of Wight": ([-1.500, 50.709], "GB"), "Shoreham": ([-0.250, 50.828], "GB"), "Fecamp": ([0.360, 49.765], "FR"), "St Helier": ([-2.120, 49.170], "JE"), "Scilly": ([-6.310, 49.910], "GB"), "Garmouth": ([-3.090, 57.680], "GB"), "Belfast": ([-5.880, 54.640], "IE"), "Falmouth": ([-5.055, 50.150], "GB"), "Leith": ([-3.168, 55.982], "GB"), "Hoylake": ([-3.20, 53.405], "GB"),
    "Hellevoetsluis": ([4.125, 51.815], "NL"), "Scheveningen": ([4.262, 52.112], "NL"), "the Maas": ([4.080, 51.905], "NL"), "Carrickfergus": ([-5.810, 54.708], "IE"), "Kinsale": ([-8.500, 51.680], "IE"), "Brest": ([-4.500, 48.365], "FR"), "Ambleteuse": ([1.600, 50.808], "FR"), "Santander": ([-3.780, 43.470], "ES")})


def stuart(**own):
    """A ruler from James I to Anne. Days in England are of the old calendar; own["wide"] can open the map to Denmark or Spain."""
    c = dict(base="england-stuart", shelf="kings_1603_to_1714", died_last=True, texts=[], kind="king", era="1600s", era_words="of the 1600s", roads_file="roads-1603-1714.geojson", wide=(-11.0, 46.0, 9.0, 60.0), wide_cell=0.05, ground=(48.5, 58.4, 4.6), ports=PORTS_1600, havens={k: v[0] for k, v in PORTS_1600.items()}, usual="court", not_alive=["burial"],
        misfit="he went faster than the pace taken here, or one of the days is wrong",
        why_road="Assumed. This project drew it town to town for the years 1603 to 1714. It follows a post road of the time. It is not a survey.",
        parties=parties(20, 14, 40, 15, 18, dict(court="The table of the court of James I shows moves of 8 to 20 miles on a day of travel. 20 miles are taken.",
            army="An army with carts and guns is put at 14 miles a day. The diary of Richard Symonds shows the royal army of 1644 at about that pace.", riders="A small party on good horses, or in a light coach with fresh teams, is put at 40 miles a day. James rode from Edinburgh to Berwick, about 57 miles, in two days, and post riders did far more.")),
        pace_note="The pace of each kind of party is an estimate, checked on the days of the printed diaries.", sea_finding="", knots=(4.0, "Four knots is a common reckoning for the ships of the time in fair wind, and it says nothing of waiting."),
        grades=dict(A=["Named there by a text of the time", "A writer of the time, a letter or an account names the ruler at the place."], B=["Named there less directly", "Letters dated there, or a text that leaves the day or the place open."],
                    C=["Told later, or worked out by a historian", "Only a writer of a later time tells it, or a modern study gives the place or the day."], D=["Worked out from others", "No text read here names the ruler there. It follows from what the texts say of others."]),
        not_done="Only printed books were read, in old scans. The account books and letters in the archives were not seen. Names that the reading machine spoiled were left out.", find_hint="Type a name: a queen, a minister, an enemy")
    c.update(own)
    if c.get("sex") == "f": c["parties"] = {k: dict(p, name=_queen(p["name"]), who=_queen(p["who"])) for k, p in c["parties"].items()}
    return c


def luttrell(who):
    """The dated lines of the rulers whose days come from the news diary of Narcissus Luttrell."""
    s = letters("dated place", gap=60, seats=("yorkplace", "kensington"))
    s.update(says="On record here: {n}.", kinds={f"luttrell{x}": "line of Luttrell's news diary/lines of Luttrell's news diary" for x in range(1, 7)}, title={False: f"the {who}, by a dated line", True: f"the {who}, by a dated line"}, about=[],
        limits={False: "Luttrell wrote down the news as it reached London. A day can be one or two days off.", True: ""}, proves={False: "The place and the day, from the news diary of Narcissus Luttrell.", True: ""})
    return s


PORTS_1800 = dict({k: v for k, v in PORTS_1600.items() if k not in ("Cowes", "Yarmouth, Isle of Wight")}, **{"Lowestoft": ([1.762, 52.475], "GB"), "Rye": ([0.775, 50.925], "GB"), "Cowes": ([-1.300, 50.768], "GB-WIT"), "East Cowes": ([-1.287, 50.758], "GB-WIT"), "Gosport": ([-1.122, 50.795], "GB"), "Woolwich": ([0.069, 51.495], "GB"), "Ramsgate": ([1.420, 51.328], "GB"), "Folkestone": ([1.190, 51.078], "GB"),
    "Holyhead": ([-4.620, 53.314], "GB"), "Kingstown": ([-6.130, 53.300], "IE"), "Howth": ([-6.068, 53.392], "IE"), "Ostend": ([2.918, 51.235], "BE"), "Antwerp": ([4.395, 51.225], "BE"), "Cuxhaven": ([8.710, 53.875], "DE"), "Flushing": ([3.575, 51.440], "NL"), "Rotterdam": ([4.480, 51.910], "NL"), "Le Treport": ([1.370, 50.063], "FR"), "Cherbourg": ([-1.620, 49.650], "FR"), "Greenock": ([-4.755, 55.950], "GB"), "Aberdeen": ([-2.070, 57.143], "GB"), "Dundee": ([-2.950, 56.460], "GB")})


def hanover(**own):
    """A ruler from George I to Victoria. George III and those after him are told in the calendar of today (calendar="gregorian"); trains="1842-06-13" lets a ruler take the railway from that day."""
    c = dict(base="england-hanover", shelf="kings_1714_to_1901", died_last=True, texts=[], kind="king", era="1700s", era_words="of the 1700s and 1800s", roads_file="roads-1714-1901.geojson", wide=(-11.0, 46.0, 11.5, 60.0), wide_cell=0.05, ground=(48.5, 58.4, 4.6), ports=PORTS_1800, havens={k: v[0] for k, v in PORTS_1800.items()}, usual="court", not_alive=["burial"],
        misfit="the journey went faster than the pace taken here, or one of the days is wrong",
        why_road="Assumed. This project drew it town to town for the years 1714 to 1901. It follows a turnpike or coach road of the time. It is not a survey.",
        parties=parties(60, 15, 90, 20, 40, dict(court="Coaches on turnpike roads with fresh horses waiting did 7 to 9 miles an hour. 60 miles in a day are taken for a royal party.", army="An army with carts and guns is put at 15 miles a day.", riders="A light carriage with fresh teams all the way is put at 90 miles a day.")),
        pace_note="The pace of each kind of party is an estimate.", sea_finding="", knots=(5.0, "Five knots is taken for a royal yacht under sail. It says nothing of waiting for the wind."),
        grades=dict(A=["Named there by a text of the time", "A letter, a diary or a paper of the time names the ruler at the place."], B=["Named there less directly", "Letters dated there, or a text that leaves the day or the place open."],
                    C=["Told later, or worked out by a historian", "Only a writer of a later time tells it, or a modern study gives the place or the day."], D=["Worked out from others", "No text read here names the ruler there. It follows from what the texts say of others."]),
        not_done="Only printed books were read, in old scans. The Royal Archives, the court circulars and the newspapers were not seen. Dates that the reading machine spoiled were left out.", find_hint="Type a name: a queen, a minister, a servant")
    c["parties"]["court"].update(name="A royal party in coaches", who="The king in a coach, with guards, servants and fresh horses waiting on the road.")
    c["parties"]["train"] = dict(name="A royal train", who="The king in a saloon carriage, with a pilot engine ahead.", per_day=300, slow="court", why="Royal trains were kept to about 30 to 40 miles an hour. 30 miles an hour for ten hours are taken.")
    c.update(own)
    if c.get("sex") == "f": c["parties"] = {k: dict(p, name=_queen(p["name"]), who=_queen(p["who"])) for k, p in c["parties"].items()}
    return c


def datelines(who, gap=30, seats=(), **kinds):
    """The dated letters of the rulers from George III on. kinds: source key -> singular/plural."""
    s = letters("dated letter", gap=gap, seats=seats)
    s.update(says="On record here: {n}.", kinds=kinds, title={False: f"the {who}, by a dated letter", True: f"the {who}, by a dated letter"}, about=[],
        limits={False: "The letter gives the house and the day. It does not say how long the stay was.", True: ""}, proves={False: "The place and the day at the head or the foot of a letter.", True: ""})
    return s
