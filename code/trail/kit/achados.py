"""The list of places where finds may lie along a life, for the day view. Shared by the people built after Henry I.
A person's own file (trail/<id>/achados.py) makes a Finds, calls place() for each lead and write() at the end.
Every place rests on words: those of a stop of the trail, or others that are looked up in the saved text. With any problem nothing is written.
The reasons for and against stay two lists. Nothing here joins them or makes a chance of them."""
import json, os, sys

_Z = dict(built="史文記其地所築或所為", objects="其地曾出土同時之物", fixed="文中明言方位、里程或地標", second="另有一書記同一事", lasting="石、磚、夯土、金屬或骨，能久存", town="後世城鎮壓於其上", nothing="已搜尋而所得甚少或無所得", taken="已發掘，或已被取石、盜掘、移走", water="河流或海潮沖刷", doubt="史書或後人於地點說法不一", light="營帳與隨身之物，只留一夜或數日")
_R = dict(built=("for", 2, "the record says what was built or done there"), objects=("for", 1, "objects of the time had already been found there"), fixed=("for", 1, "the words say where: a distance, a side or a landmark"), second=("for", 1, "a second record says the same"),
          lasting=("for", 1, "stone, brick, rammed earth, metal or bone, which last"), town=("against", 1, "a town has grown over it"), nothing=("against", 1, "a search has been made and found little or nothing"), taken=("against", 1, "already dug, robbed for its stone or carried off"),
          water=("against", 1, "sea, river or tide at work"), doubt=("against", 1, "the records or later writers do not agree on the spot"), light=("against", 1, "tents and gear, there for a night or a few days"))
_S = dict(open=("No dig found", "Leads for which a web search found no dig or survey. These are the ones to look at first.", "未見發掘", "網上未查到發掘或調查者，宜最先留意。"),
          near=("Studied close by", "There has been work in the same place or beside it, and it is not said that this very spot was reached, or that the question was settled.", "近處已有工作", "其地或其旁已有考古工作，但未言已及此處，或問題尚未解決。"),
          found=("Dug since, and found", "The check of the method: here digs and surveys have since found what the record speaks of.", "其後發掘，已有所得", "可驗此法：史文所記，其後之發掘或調查已有所得。"),
          lost=("The ground itself is gone", "Ruled out on land: sea or river has taken the ground.", "其地已不存", "陸上無望：其地已為水所毀。"))
_KIND = ("What this person's own stay may have left", "其人停留所遺")
_COUNT = ("The two counts are lists of reasons. They are not a chance of finding something, and they are not taken one from the other.", "兩數各為理由之數，並非得物之機率，亦不相減。")
_LIMITS = ("This list has not been tested against a register of sites, as the lists for Brazil were. What is known today comes from web searches of {day}, and only their summaries were read; the pages named were not opened. “No dig found” means that the search found none; it does not mean that nobody has dug. In {found} of the {all} places digs or surveys have since found what the record speaks of, but some of these places were chosen because their digs are well known, so this says less than it seems to.",
           "此表未如巴西之表與遺址登記冊核對。今日所知來自{day}之網上搜尋，只讀其摘要，所列網頁未曾打開。「未見發掘」只謂搜尋未得，並非無人發掘。{all}處之中，{found}處其後發掘或調查已見史文所記；然其中若干正因發掘著名而選入，故其證明之力不如表面所見。")
LAW_ENGLAND = "For research and reporting, not for digging. In England it is a crime to use a metal detector on a scheduled monument without consent, and many of these places are scheduled. Elsewhere the landowner must agree, and finds that may be treasure must be reported to the coroner within 14 days."
LAW_FRANCE = " In France nobody may search for remains of the past with a detector without leave from the prefect."
LAW_IRELAND = " In Ireland it is against the law to search for remains of the past with a detector without the consent of the state."
_HOME = "For research and reporting, not for digging. "
LAW_CHINA = _HOME + "In China everything old that lies in the ground belongs to the state. Nobody may dig or search for it without leave from the authorities, and a chance find must be reported."
LAW_WORLD = _HOME + "The places lie in today's {}. In such countries remains of the past are protected by law and digging or searching for them without leave is commonly a crime. Ask the office of antiquities of the country first."
ZONES = " The map shows zones, never exact points."


class Finds:
    def __init__(self, id, out, stands=lambda q, k: False, langs=("en",), latin=(), french=()):
        """`out`: the folder with the trail. `stands(words, source)`: do these words stand in the saved text? `latin`, `french`: sources in those languages."""
        self.id, self.out, self.stands, self.langs, self.tongue, self.P = id, out, stands, langs, {**dict.fromkeys(latin, "la"), **dict.fromkeys(french, "fr")}, []
        self.T = {l: json.load(open(os.path.join(out, f"trail-{id}{'' if l == 'en' else '.' + l}.json"), encoding="utf-8")) for l in langs}
        self.stop = {s["id"]: s for s in self.T["en"]["stops"]}; self.bad = []

    def say(self, t, who):
        """A text in each language of the trail."""
        t = (t,) if isinstance(t, str) else tuple(t)
        if len(t) < len(self.langs): self.bad.append(f"{who}: a text is missing in {', '.join(self.langs[len(t):])}: {t[0][:50]}")
        return dict(zip(self.langs, t))

    def place(self, id, stop, km, state, name, why, now, plus, minus, take=1, c=None, words=(), pages=(), kind="own"):
        """`take`: how many words of the stop to show, or a list of their numbers. `words`: others, as (words, source, page[, English])."""
        s = self.stop.get(stop); plus, minus = plus.split(), minus.split()
        if not s: self.bad.append(f"{id}: no stop {stop}"); s = dict(lo="", c=c, quotes=[])
        if c is None and not s["c"]: self.bad.append(f"{id}: no spot on the map")
        if state not in _S: self.bad.append(f"{id}: unknown state {state}")
        self.bad += [f"{id}: unknown reason {x}" for x in plus + minus if x not in _R] + [f"{id}: {x} stands on the wrong side" for x, side in [(x, "for") for x in plus] + [(x, "against") for x in minus] if x in _R and _R[x][0] != side]
        if not plus: self.bad.append(f"{id}: no reason for it")
        if km < 0.3: self.bad.append(f"{id}: a zone of {km} km is too small")
        q = [s["quotes"][i] for i in (range(min(take, len(s["quotes"]))) if isinstance(take, int) else take)]
        self.bad += [f"{id}: the words are not in the saved text: {w[0][:60]}" for w in words if not self.stands(w[0], w[1])]
        self.bad += [f"{id}: the source {w[1]} is used by no stop of the trail, so the page does not know it" for w in words if w[1] not in self.T["en"]["sources"]]
        if not q and not words: self.bad.append(f"{id}: no words")
        lang = lambda k: self.tongue.get(k) or self.T["en"]["sources"].get(k, {}).get("lang") or "en"
        self.P.append(dict(id=id, d=s["lo"], kind=kind, c=c or s["c"], km=km, state=state, quotes=[dict(q=x[0], src=x[1], page=x[2] if len(x) > 2 else "", lang=lang(x[1]), tr={l: (x[3] if len(x) > 3 and l == "en" else "") for l in self.langs}) for x in [*q, *words]], plus=plus, minus=minus,
                           n=self.say(name, id), why=self.say(why, id), now=self.say(now, id), pages=[dict(url=u, title=dict.fromkeys(self.langs, t), opened=False) for u, t in pages], **{"for": sum(_R[x][1] for x in plus if x in _R), "against": sum(_R[x][1] for x in minus if x in _R)}))

    def problems(self):
        ids = [p["id"] for p in self.P]; return self.bad + [f"{i}: used twice" for i in sorted({i for i in ids if ids.count(i) > 1})]

    def write(self, searched, law, intro):
        pick = lambda *t: dict(zip(self.langs, (t[0], t[1]))) if "zh" in self.langs else dict(en=t[0])
        law, intro, day = self.say(law, "law"), self.say(intro, "intro"), self.say(searched, "searched")
        if self.problems(): sys.exit("\n".join(["PROBLEMS, nothing written:"] + self.problems()))
        order = list(_S); self.P.sort(key=lambda p: (order.index(p["state"]), p["against"] - p["for"], p["d"])); used = {q["src"] for p in self.P for q in p["quotes"]}; n = {s: sum(p["state"] == s for p in self.P) for s in _S}
        limits = pick(*_LIMITS); limits = {l: t.format(day=day[l], found=n["found"], all=len(self.P)) for l, t in limits.items()}
        out = dict(id=self.id, law=law, intro=intro, count=pick(*_COUNT), limits=limits, register=None, states={k: dict(t=pick(v[0], v[2]), p=pick(v[1], v[3])) for k, v in _S.items()}, kinds=dict(own=pick(*_KIND)),
                   reasons={k: dict(side=v[0], n=v[1], t=pick(v[2], _Z[k])) for k, v in _R.items()}, most={"for": max(p["for"] for p in self.P), "against": max(p["against"] for p in self.P)},
                   sources={k: dict(url=v["url"], short={l: self.T[l]["sources"][k]["short"] for l in self.langs}) for k, v in self.T["en"]["sources"].items() if k in used}, places=self.P)
        json.dump(out, open(os.path.join(self.out, f"trail-{self.id}-finds.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, separators=(",", ":"))
        print(self.id + ":", len(self.P), "places;", ", ".join(f"{v} {_S[k][0].lower()}" for k, v in n.items()))
