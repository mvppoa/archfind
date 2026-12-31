"""What the people of France, Spain and Portugal share, by age, so that each pessoa.py holds only what is said of one person.
Used through  from continente import person;  CFG = person("france", 900, name=..., ...)      Built with trail/kit/mundo.py."""
_S = dict(open=1.3, moor=2.2, marsh=2.2)
BOX = [-11.5, 35.0, 18.5, 56.0]          # from Lisbon to Vienna, from Gibraltar to the Eider
SHELF = dict(france=("france", "French"), spain=("spain", "Spanish"), portugal=("portugal", "Portuguese"), india=("india", "Indian"), china=("china", "Chinese"))
PACE = [  # until the year: the court, an army, riders in haste, why
    (1000, 30, 22, 55, "The annals of the Franks date few journeys at both ends. Modern studies reckon about 30 km a day for a court with carts and 20 to 25 for an army."),
    (1500, 32, 22, 60, "Dated letters of the French and Aragonese courts show days of about 25 to 40 km. An army with carts was slower."),
    (1700, 35, 22, 80, "Court books of these years show days of about 30 to 45 km for a court with coaches and carts."),
    (1840, 70, 25, 130, "On the post roads a coach with changes of horses made 60 to 100 km a day, and couriers much more."),
    (2000, 400, 25, 130, "By then most long journeys went by railway. The rails are not drawn, so the line follows the old roads.")]

_AK = "The court book of Akbar counts his marches: about 16 km a day for the court with its tents, and 19 for an army. "
INDIA = dict(box=[60.5, 7.5, 93.5, 37.2], pace=[
    (1000, 17, 18, 45, _AK + "For older times nothing better was found, so the same is taken here."),
    (1760, 17, 20, 50, _AK + "The same is taken here."),
    (1855, 22, 20, 60, "A camp with tents went 15 to 25 km a day. Travellers of these years count their stages so."),
    (2000, 450, 20, 60, "By then most long journeys went by railway, by day and by night. The rails are not drawn, so the line follows the old roads.")],
    days_note="Days are in the old (Julian) calendar. Writers of these lands dated by the moon, and a day worked out from the moon can be one day out.",
    roads_note="The brown lines are main roads and rivers that this project drew for India and its neighbours.", pace_note="The pace of each kind of party is an estimate, taken from marches that were counted.",
    not_done="Only old printed books in European languages were read, not the Persian, Sanskrit or other originals. New studies may give more days, or other ones.", find_hint="Type a name: a wife, a general, a rival")


_LI = "The Han books count 50 li a day for a ruler's party, and the code of the Tang sets 50 li a day on foot, 70 on horseback and 30 for carts. A li was about 415 m under the Han and 450 to 560 m later. "
CHINA = dict(box=[73.0, 17.5, 135.0, 51.5], pace=[
    (600, 21, 15, 55, _LI), (1650, 24, 16, 60, _LI), (1890, 26, 18, 70, _LI + "The Qing courts moved from one travelling palace to the next at about this pace."), (2000, 60, 18, 90, "By then steamers ran along the coast and on the Yangtze, and the first railways stood in the north. They are not drawn, so the line follows the old roads.")],
    days_note="The old books give the year of a reign, the month of the moon and often the day of the round of sixty. These were turned into {}. The months were worked out from the moon and the sun, so a day given by its number in the month can be a day off. A day given by its two signs is sure, if the month is.",
    roads_note="The brown lines are main roads, rivers and canals that this project drew for China and its neighbours.", pace_note="The pace of each kind of party is an estimate, taken from what old Chinese books set for a day.",
    not_done="Only texts that are free to read were used, most of them typed by the Kanseki Repository. Inscriptions, bamboo books and archives were not read, and the biographies in the history of the Qing were not at hand.", find_hint="Type a name: a wife, a general, a rival")


def zh():
    """The sources of the shelf that are in Chinese: all but the English and French books."""
    import os
    f = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "china", "sources.txt")
    with open(f, encoding="utf-8") as t: rows = [[x.strip() for x in l.split("|")] for l in t if "|" in l and l[0] != "#"]
    return {r[0]: "zh" if r[1].startswith("KR") else "French" for r in rows if r[1].startswith("KR") or "French" in r[4]}


def person(shelf, year, **own):
    """`year`: an ordinary year of the life, which sets the pace, the wording of the notes and the calendar (`calendar`: gregorian from 1583 on, unless said otherwise)."""
    base, tongue = SHELF[shelf]; court, army, riders, why = next(p[1:] for p in (INDIA["pace"] if shelf == "india" else CHINA["pace"] if shelf == "china" else PACE) if year < p[0]); w = own.get("sex") == "f"
    who = "The queen and her" if w else "The king and his" if own.get("kind", "king") == "king" else "The household and its"
    parties = dict(court=dict(name="A court on the move" if own.get("kind", "king") in ("king", "queen") else "A household on the move", who=f"{who} people, with horses and carts." if year < 1700 else f"{who} people, in coaches." if year < 1840 else f"{who} people, by train and coach.", per_day=court, slow=_S, why=why),
        army=dict(name="An army on the march", who="Riders, men on foot, and carts.", per_day=army, slow=_S, why="An army goes as fast as its carts and its men on foot."),
        riders=dict(name="A party riding light", who="A few people on good horses.", per_day=riders, slow=_S, why="An estimate for riders without carts who change horses where they can."),
        household=dict(name="A child with nurses and servants", who="Nurses, servants and a guard.", per_day=min(court, 60), slow=_S, why="An estimate."),
        funeral=dict(name="A funeral procession", who="A hearse or a boat, clergy and riders.", per_day=min(court, 25), slow=_S, why="An estimate. Such processions went at walking pace."),
        captive=dict(name="Under guard", who="A prisoner and the guards.", per_day=min(court, 45), slow=_S, why="An estimate."),
        ship=dict(name="On board ship", who="Sailors and passengers.", per_day=30, slow=_S, why="On land they went as others did."))
    if shelf == "india":
        rail = year >= 1855; king = own.get("kind", "king") in ("king", "queen")
        parties["court"].update(name="The court on the move" if king else "Travelling with a household", who=("By train, carriage and cart." if rail else "Tents, elephants, carts and litters." if king else "A few people with carts, ponies or a litter."))
        parties["army"]["who"] = "Horse, foot, elephants, and a market that moved with them."; parties["household"].update(who="Nurses, servants, a guard, tents.", per_day=17); parties["ship"]["per_day"] = court if rail else 30; parties["funeral"].update(who="People walking with the bier.", per_day=15); parties["captive"]["per_day"] = min(court, 25)
        parties["foot"] = dict(name="On foot", who="Walking, alone or with a few others.", per_day=22, slow=_S, why="An estimate. Akbar walked about 24 km a day from Agra to Ajmer in 1570.")
        parties["boat"] = dict(name="By river boat", who="Boats, with halts at night.", per_day=45, slow=_S, why="In 1574 the fleet of Akbar made about 45 km on a day on the water.")
    if shelf == "china":
        king = own.get("kind", "king") in ("king", "queen"); monk = own.get("kind") == "churchman"
        parties["court"].update(name="The court on the move" if king else "Travelling with a few others" if monk else "Travelling with a household", who="Carriages, litters, horses, officials and guards." if king else "On foot, or with a horse or two." if monk else "A few people with a cart, horses or a litter."); parties["army"]["who"] = "Foot soldiers, horsemen, and carts with grain."
        parties["household"].update(who="Women, children, servants and a cart.", per_day=min(court, 24)); parties["funeral"].update(who="People walking with the coffin.", per_day=14)
        parties["foot"] = dict(name="On foot", who="Walking, alone or with a few others.", per_day=22, slow=_S, why=_LI)
        parties["boat"] = dict(name="By boat on rivers and canals", who="River boats, sailed, rowed or towed.", per_day=45, slow=_S, why="An estimate. Lu You's boat of 1170 took more than five months up the Yangtze with long halts, and others went down it in weeks.")
    new = own.pop("calendar", "gregorian" if year >= 1600 else "julian")
    c = dict(base=base, texts=[], kind="king", parties=parties, box=BOX, cell=0.1, usual="court", knots=(4.0 if year < 1800 else 7.0, "No passage of these is timed here. The speed is an ordinary one for ships of the time in fair wind, and it says nothing of waiting."), not_alive=["burial"], misfit="the pace was faster than the one taken here, or one of the days is wrong", tongues=TONGUES, urls=dict(jumi="https://archive.org/details/collectiondesmmo29guiz"),
        days_note="All days are in the calendar of today." if new == "gregorian" else "All days are in the old (Julian) calendar." + (" France and Spain took the new calendar in 1582." if 1540 <= year < 1600 else ""),
        roads_heading="Main roads", roads_note="The brown lines are main roads that this project drew for these countries.", pace_note="The pace of each kind of party is an estimate.", sea_finding="",
        not_done="Only old printed books were read, not the charters and letters in the archives. New studies may give more days, or other ones.", find_hint="Type a name: a queen, a bishop, a rival", index_note="family, friends and rivals")
    if shelf == "india":
        c.update(box=INDIA["box"], cell=0.12, roads_note=INDIA["roads_note"], pace_note=INDIA["pace_note"], not_done=INDIA["not_done"], find_hint=INDIA["find_hint"], urls={}, tongues={"ibn": "French"})
        if new != "gregorian": c["days_note"] = INDIA["days_note"]
    if shelf == "china":
        c.update(box=CHINA["box"], cell=0.12, urls={}, tongues=zh(), quote_note="Put into English for this page, not checked by a scholar", days_note=CHINA["days_note"].format("the calendar of today" if new == "gregorian" else "the old (Julian) calendar of Europe"), **{k: CHINA[k] for k in ("roads_note", "pace_note", "not_done", "find_hint")})
    if new == "gregorian": c["calendar"] = "gregorian"
    c.update(own)
    words = "The words quoted stand in old books printed before 1928 and read by machine. The slips of the machine were left as they are, so that each quotation can be found again. " + "The English under words in another tongue was made for this page."
    if shelf == "china": words = "The words quoted stand in the saved Chinese texts, with their old ways of writing a character. Notes of commentators inside a sentence were left out. The English was made for this page and was not checked by a scholar."
    c["method"] = own.get("method", []) + [["The words.", words]]
    return c


def letters(one="letter", many=None, title="letters dated here", gap=5, seats=(), limits="The paper shows where the chancery or the secretary worked that day. The ruler was mostly there too, but not always. The place was put on the map by program, so a wrong town of the same name is possible."):
    """The dated papers of seal.txt."""
    return dict(gap=gap, show=2, one=one, many=many or one + "s", title=title, limits=limits, seat=set(seats), seat_gap=20 if seats else None)


# the tongue of each source, by its key; English is not named
TONGUES = {k: t for t, ks in dict(la="es20 es23 arf fuld nith flod rich1 rich2 rlot prou suger rig1 rig2 nan1 nan2 bouq21 bouq22 bouq23 proc1 proc3", fr="lotc derc pfis luch sugo deli dut8 join lan3 bout jumi gch5 gch6 del1 del2 del3 gues rsd1 rsd3 rsd5 rsd6 dou1 dou2 peti bea1 bea2 bea3 bea5 bea6 proc4 proc5 com1 com2 com3 aut1 aut2 aut3 aut4 lou1 lou2 lou3 lou4 lou5 lou6 lou7 lou8 lou9 lou10 chv1 chv2 chv3 chv4 chv5 actf actg bouf esto catx cat1 cat2 cat3 cat4 cat6 cat7 cat8 cat9 hen1 hen2 hen3 hen4 hen5 her1 her2 ric3 ric6 ric8 dan1 dan2 dan3 dan5 dan6 dan8 dan9 dan11 dan14 dan16 dan18 luy1 luy12 luy13 luy16 l16j cler mar1 mar2 mar3 nap1 nap2 cx89 lpfl rumi nou1 nou3 oeu2 sant maz1 maz9 doz1 doz4 gac1 gac2 gac3 gac4 fel1 fel2 fel3 jos6 jos7 jos10", de="bohm", es="pcg leon es35 sand rey1 rey2 mio mond sev mhe2 mhe3 fer1 fer2 zur ped4 gju aba1 aba2 aya1 col79 col82 col83 col47 bern1 bern2 pulg sca1 sca4 sca6 ing fr00 fr01 fr04 fr05 dan1c dan6c f7a f7b f7c f7d isa pin3 al12 bof1 bof2").items() for k in ks.split()}
