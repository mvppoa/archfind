"""How sure a day is. A stop may be written with one day although no source gives that day: this project estimated it, or took it from later books.
Then the page must say so.  how(words, meaning of the grade, limits, id of the stop) -> (kind, is the day on record, words to show)
python -X utf8 -B trail/kit/dia.py FOLDER [id ...]   puts the same words into trails that are already built (page data and exports)."""
import csv, json, os, re, sys
HOW = dict(text="The source gives the day.", guess="This project estimated the day. The source gives less.", later="The day is taken from later histories, not from the words quoted here.",
           open="The words quoted here do not give the day. It was worked out, or it comes from elsewhere.")
WHEN = r"\b(?:day|days|date|dates|month|months|year|years|season)\b"
GUESS = re.compile(WHEN + r"[^.]{0,70}\b(?:estimate|estimated|guess|guessed|rough)\b|^Only the (?:year|month) is known|^The month is (?:in|that of) the book\.(?! The day is the usual)", re.I)
LATER = re.compile(r"\b(?:day|date|month)\b[^.]{0,40}\b(?:usual one|usually given|commonly given|other histories|other books|other writers|later books|later histories|later book|other lives)\b", re.I)
LESS = re.compile(r"not the day\.$|^The sources give the year")          # what these grades mean; where dated letters share a grade, its meaning says so and does not end here
DATED = re.compile(r"d\d{3,4}-")          # a stop made from a dated letter, a diary or a printed itinerary: its grade is about the place, the day is on the paper


def how(words, grade, limits, i=""):
    if GUESS.search(limits): return "guess", False, "about " + words
    if LATER.search(limits): return "later", False, words
    if LESS.search(grade) and not DATED.match(i): return "open", False, words
    return "text", True, words


def mend(folder, i):
    """Changes the stops of one built trail; returns how many."""
    f = f"{folder}/trail-{i}.json"; D = json.load(open(f, encoding="utf-8")); G = D.get("grades") or {}; new = {}
    for s in D.get("stops", []):
        if s.get("how_text") not in (HOW["text"], HOW["open"]) or not s.get("lo") or s["lo"] != s.get("hi"): continue
        k, exact, words = how(s["when"], G[s["grade"]][1], s.get("limits") or "", s["id"])
        if k == "text" or HOW[k] == s["how_text"]: continue
        if s.get("label_date") == s["when"]: s["label_date"] = words
        s.update(when=words, date_shown=words, date_exact=exact, how=k, how_text=HOW[k]); new[s["id"]] = words
    soft = {s["id"]: s["how"] for s in D.get("stops", []) if s.get("how") in ("guess", "later", "open")}; marked = 0
    for p in D.get("people", []):
        for x in p.get("seen", []):
            if x.get("stop") in soft and x.get("set") != soft[x["stop"]]: x["set"] = soft[x["stop"]]; marked += 1
    if not new and not marked: return 0
    for p in D.get("people", []):
        for x in p.get("seen", []):
            if x.get("stop") in new: x["when"] = new[x["stop"]]
    if isinstance(D.get("days", {}).get("how"), dict): D["days"]["how"].update({k: v for k, v in HOW.items() if k != "text"})
    json.dump(D, open(f, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, separators=(",", ":"))
    f = f"{folder}/export/{i}.geojson"
    if os.path.exists(f):
        X = json.load(open(f, encoding="utf-8"))
        for x in X["features"]:
            p = x["properties"]
            if p.get("kind") == "stop" and p.get("id") in new: p["when"] = new[p["id"]]
        json.dump(X, open(f, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, separators=(",", ":"))
    f = f"{folder}/export/{i}.csv"
    if os.path.exists(f):
        R = list(csv.reader(open(f, encoding="utf-8-sig", newline="")))
        if {"stop", "when"} <= set(R[0]):
            a, b = R[0].index("stop"), R[0].index("when")
            for r in R[1:]:
                if r[a] in new: r[b] = new[r[a]]
            with open(f, "w", encoding="utf-8-sig", newline="") as o: csv.writer(o).writerows(R)
    return len(new) or marked


if __name__ == "__main__":
    folder = sys.argv[1]; ids = sys.argv[2:] or sorted(m[1] for x in os.listdir(folder) if (m := re.fullmatch(r"trail-((?!.*-finds).+)\.json", x))); n = [mend(folder, i) for i in ids]
    print(f"{sum(n)} days in {sum(map(bool, n))} of {len(ids)} trails now say how they are known")
