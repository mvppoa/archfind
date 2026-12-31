"""From the rows of a printed itinerary, or the dates of printed royal letters, to seal.txt of a trail and the places of its shelf.
A row: (day as 1300-05-01, place as printed, source key, words of the print, where in the book)."""
import collections, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import lugares

ROOT = lugares.ROOT; COUNTY = re.compile(r"[\s,]+(Wilts|Oxon|Berks|Kent|Middx|Midd'x|Cumb'd|N'ton|Hunt'n|Hants|Herts|Bucks|Surrey|Essex|Suffolk|Norfolk|Lincs|Notts|Yorks|Dorset|Rutland|Moray|Roxburgh|Gascony|Guienne|Saintonge|Beam|Bearn)$")


def clean(name):
    name = re.sub(r"\s+", " ", name).strip(" \"'“”„.,;:*•"); name = COUNTY.sub("", name); w = name.split(); return w[0] if len(w) == 2 and w[0] == w[1] else name


def place(rows, hand, countries=("GB", "FR", "BE", "IE"), seats=()):
    """(seals, places, lost): seals as (place id, day, key, words, where), one for each place, day and source; places new to the hand list, by id; and the rows left out."""
    A = lugares.Atlas(hand, countries); rows = sorted(rows, key=lambda r: r[0]); fixed = {lugares.plain(n) for r in hand if r[0] in seats for n in (r[1], *r[5:])}; by_id = {r[0]: r for r in hand}
    memo = {}
    def is_seat(name):
        k = lugares.plain(name)
        if k not in memo: memo[k] = k in fixed or any(lugares.fuzz.ratio(k, f) >= 80 for f in fixed if len(f) > 6 and len(k) > 6)
        return memo[k]
    home = lambda name: max(((lugares.fuzz.ratio(lugares.plain(name), lugares.plain(n)), r[0]) for r in hand if r[0] in seats for n in (r[1], *r[5:])))[1]
    names = [clean(r[1]) for r in rows]; road = [i for i, n in enumerate(names) if not is_seat(n)]
    # one name on one day counts once, however many letters bear it
    first = {}; order = []
    for i in road:
        k = (rows[i][0], names[i])
        if k not in first: first[k] = len(order); order.append(k)
    got = A.follow(order); seals, places, lost, seen, ids = [], {}, [], set(), {}
    for i, r in enumerate(rows):
        if is_seat(names[i]): p = home(names[i])
        else:
            g = got[first[r[0], names[i]]]
            if g is None: lost.append(r); continue
            p = g["key"]
            if p is None:
                if g["c"] not in ids:
                    base = n = lugares.plain(g["name"]); k = 2
                    while n in places or n in by_id: n = f"{base}{k}"; k += 1
                    ids[g["c"]] = n; places[n] = (g["name"], *g["c"], g["cc"])
                p = ids[g["c"]]
        if (p, r[0], r[2]) not in seen: seen.add((p, r[0], r[2])); seals.append((p, *[r[0]], *r[2:]))
    return seals, places, lost


NOTE = "Placed by program from the gazetteer of today: of the towns that bear the name, the one that fits the road of these days."


def shelf_places(shelf, new, hand):
    """Adds places to places.txt of a shelf and keeps what is there. Returns the ids, new names where one is taken by another town."""
    path = os.path.join(ROOT, "trail", shelf, "places.txt"); have = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f: have = {r[0]: r for l in f if l.strip() and l[0] != "#" for r in [[x.strip() for x in l.split("|")]]}
    for i, label, x, y, cc, *_ in hand: have[i] = [i, label, "the town or the house of that name", f"{x:.4f} {y:.4f}", cc, "known", "Set by hand."]
    move = {}
    for i, (label, x, y, cc) in new.items():
        same = next((n for n, r in have.items() if r[1] == label and lugares.miles([float(v) for v in r[3].split()], (x, y)) < 1.2), None)
        if same: move[i] = same; continue
        n, k = i, 2
        while n in have and have[n][3] != f"{x:.4f} {y:.4f}": n = f"{i}{k}"; k += 1
        move[i] = n; have.setdefault(n, [n, label, "the town or village of that name", f"{x:.4f} {y:.4f}", cc, "probable", NOTE])
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("# id | label | at | lon lat | cc | site | note      Written by trail/kit/itinerario.py from nomes.txt (set by hand) and the gazetteer (GeoNames).\n")
        for r in sorted(have.values()): f.write(" | ".join(r).rstrip() + "\n")
    return move


def leap(s):
    """England kept the old calendar until 1752, so 1300, 1400, 1500 and 1700 had a 29 February. The site counts without one: that day is put on 1 March, and the shelf mark says so."""
    y, md = s[1][:4], s[1][4:]
    return (s[0], f"{y}-03-01", *s[2:4], f"{s[4]}; the book has 29 February, a day that the calendar of this site does not have in {int(y)}") if md == "-02-29" and int(y) % 100 == 0 and int(y) % 400 else s


def write(id, seals, note):
    seals = [leap(s) for s in seals]
    with open(os.path.join(ROOT, "trail", id, "seal.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write(f"# {note}\n# place | day | source | words | shelf mark\n")
        for s in sorted(seals, key=lambda s: (s[1], s[0])): f.write(" | ".join(x.replace("|", "/").replace("\n", " ") for x in s) + "\n")
