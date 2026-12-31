"""Search inside every saved document. Builds one index (search/documents.sqlite) of all the books of documents/, cut into passages, and answers questions of it.
Build: .venv/Scripts/python.exe -X utf8 -B tools/busca.py        (again after books are added or a trail is built; nothing is fetched and nothing leaves this PC)
What the books are comes from documents/sources.csv; whose they are, from the look lines of trail/gente.txt; which words the trails use, from the tables <folder>_acts.csv.
A book that is not free to republish is searched too, but only a few words around a find are shown, never the passage."""
import collections, csv, io, itertools, json, multiprocessing, os, pathlib, re, sqlite3, sys, urllib.parse
from rapidfuzz import process
from rapidfuzz.distance import Levenshtein
from grafia import norm, tokens
ROOT = pathlib.Path(__file__).resolve().parents[1]
DB = ROOT / "search" / "documents.sqlite"
SIZE, FEW = 1300, 13          # letters of a passage, about; words shown of a book that is not free
MARK = re.compile(r"^\s*(?:\[pp?\. ?([^\]\n]{1,14})\]|=== (?:PDF page|pp?\.) ([^=\n]{1,14}?) ===)\s*$|\[p\. ?(\d{1,4})\]", re.M)
SHUT = re.compile(r"in copyright|modern edition|not cleared|no licence stated|copyright may|may be in copyright|probably still in copyright|only headlines|personal research copy|educational/personal|^$", re.I)
OWN_WORDS, LATER = "Pedro II died 1891: his words public domain", re.compile(r"/VOL(14|20|21)\.txt$")          # the diary: his own words are free; three volumes are read here in later translations, which are not
CJK = re.compile(r"[\u3400-\u9fff]")


# ---- building ------------------------------------------------------------------------------------------------------------------
def cut(text):
    """A text in passages of about SIZE letters, never across a page mark: (where it begins, page, words)."""
    out, page, at = [], "", 0
    marks = [(m.start(), m.end(), next(g for g in m.groups() if g)) for m in MARK.finditer(text)] + [(len(text), len(text), None)]
    for a, b, label in marks:
        part, start = text[at:a], at
        while part.strip():
            n = len(part)
            if n > SIZE * 1.5:
                n = next((m.end() for m in re.finditer(r"\n\s*\n", part[:SIZE * 2]) if m.end() >= SIZE), None) or next((m.end() for m in re.finditer(r"\s", part[:SIZE * 2]) if m.end() >= SIZE), SIZE * 2)
            if part[:n].strip(): out.append((start, page, part[:n].strip()))
            part = part[n:]; start += n
        at, page = b, label or page
    return out


def one(job):
    """The passages of one book with their words in one spelling, and which of the persons each names."""
    path, names = job
    text = pathlib.Path(path).read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n"); text = re.sub(r"(?<=[^\W\d_])[-¬]\s*\n\s*(?=[^\W\d_])", "", text); whole = max(1, len(text)); out = []
    for start, page, t in cut(text):
        words = " ".join(w for w, _, _ in tokens(t)); padded = f" {words} "
        out.append((start / whole, page, t, words, sum(1 << i for i, n in names if any(x in padded for x in n)), int(len(re.findall(r"\d+", t)) > 0.2 * (words.count(" ") + 1))))          # the last says: an index or a table, more numbers than words
    return out


phrase = lambda s: " " + " ".join(w for w, _, _ in tokens(s)) + " "


def ahead(pool, f, jobs, most):
    """What f makes of each job, in order, with never more than that many read and not yet written down: the memory is not without end."""
    jobs, wait = iter(jobs), collections.deque()
    for j in itertools.islice(jobs, most): wait.append(pool.apply_async(f, (j,)))
    while wait:
        yield wait.popleft().get()
        for j in itertools.islice(jobs, 1): wait.append(pool.apply_async(f, (j,)))


def build(folder, books, look, acts, db, workers=6):
    people = list(look); names = {p: (i, [phrase(n) for n in look[p]["names"]]) for i, p in enumerate(people)}
    db = pathlib.Path(db); db.parent.mkdir(parents=True, exist_ok=True); new = db.with_suffix(".new"); new.unlink(missing_ok=True); c = sqlite3.connect(new); c.executescript("""pragma journal_mode=off; pragma synchronous=off;
        create table person(bit integer primary key, id text); create table book(id integer primary key, file text, title text, date text, kind text, licence text, url text, open integer, passages integer, letters integer);
        create table whose(book integer, person text, own integer, named integer); create table passage(id integer primary key, book integer, at real, page text, text text, list integer); create table names(person integer, passage integer, primary key(person, passage)) without rowid;
        create table trail(person text, book integer, passage integer, date text, until text, place text, title text, quote text); create virtual table words using fts5(w, content='', tokenize="unicode61 remove_diacritics 0");""")
    c.executemany("insert into person values(?,?)", enumerate(people)); n = 0; ids = {}
    jobs = [(str(b.get("path") or folder / b["file"]), [names[p] for p in people if b["folder"] in look[p]["folders"]]) for b in books]
    pool = multiprocessing.Pool(workers) if workers > 1 else None
    for i, (b, parts) in enumerate(zip(books, (ahead(pool, one, jobs, workers * 2) if pool else map(one, jobs))), 1):
        ids[b["file"]] = i; c.execute("insert into book values(?,?,?,?,?,?,?,?,?,?)", (i, b["file"], b["title"], b["date"], b["kind"], b["licence"], b["url"], int(b["open"]), len(parts), sum(len(p[2]) for p in parts)))
        c.executemany("insert into passage values(?,?,?,?,?,?)", [(n + k, i, round(a, 4), page, t, table) for k, (a, page, t, _, _, table) in enumerate(parts, 1)]); c.executemany("insert into names values(?,?)", [(bit, n + k) for k, p in enumerate(parts, 1) for bit in range(p[4].bit_length()) if p[4] >> bit & 1]); c.executemany("insert into words(rowid,w) values(?,?)", [(n + k, p[3]) for k, p in enumerate(parts, 1)]); n += len(parts)
        for p in people:
            if b["folder"] not in look[p]["folders"]: continue
            own, named = b["folder"] == look[p]["folders"][0], sum(bool(x[4] >> names[p][0] & 1) for x in parts)
            if own or named >= 3: c.execute("insert into whose values(?,?,?,?)", (i, p, own, named))
    if pool: pool.close(); pool.join()
    c.executescript("create index of_book on passage(book); create virtual table v using fts5vocab(words, 'row'); create table vocab as select term, cnt n from v where cnt > 0; drop table v;")
    for a in acts:          # where the words of a trail stand: by five or so of them in a row
        i = ids.get(a["file"]); ws = [w for w, _, _ in tokens(a["quote"])]; hit = None; at = "p.book = ?" if i else "p.book in (select book from whose where person = ?)"          # with no file told, all the person's books are looked in
        for k in ([0] if len(ws) < 7 else [0, len(ws) // 2 - 2, len(ws) - 5]) if len(ws) > 1 else []:
            hit = c.execute(f"select p.id, p.book from words join passage p on p.id = words.rowid where words match ? and {at} order by p.id limit 1", ('"' + " ".join(ws[k:k + 5]) + '"' + ("*" if k + 5 >= len(ws) else ""), i or a["person"])).fetchone()
            if hit: break
        c.execute("insert into trail values(?,?,?,?,?,?,?,?)", (a["person"], hit[1] if hit else i, hit and hit[0], a["date"], a["to"], a["place"], a["title"], a["quote"]))
    c.executescript("create index of_passage on trail(passage); insert into words(words) values('optimize');"); c.commit(); c.close()
    try: os.replace(new, db)
    except PermissionError: os.replace(new, db.with_suffix(".ready"))          # the site is open and holds the old one: it takes this one at the next question
    return n


# ---- asking --------------------------------------------------------------------------------------------------------------------
class Search:
    def __init__(self, db):
        self.db = sqlite3.connect(f"file:{pathlib.Path(db).as_posix()}?mode=ro", uri=True, check_same_thread=False)
        try: self._open()
        except sqlite3.Error: self.db.close(); raise

    def _open(self):
        self.people = {p: b for b, p in self.db.execute("select bit, id from person")}
        self.vocab = dict(self.db.execute("select term, n from vocab where n > 1 or (select count(*) from vocab) < 5000")); self.by_first = collections.defaultdict(list)
        for w in self.vocab: self.by_first[w[:1]].append(w)
        self._books = None

    def close(self): self.db.close()

    def like(self, w):
        """Words of the books that look like a misspelling, or an older spelling, of this one."""
        if len(w) < 5 or not w.isalpha(): return []
        near = process.extract(w, [x for x in self.by_first[w[0]] if abs(len(x) - len(w)) <= 2 and not x.startswith(w)], scorer=Levenshtein.normalized_similarity, score_cutoff=0.74 if len(w) > 7 else 0.79, limit=60)
        return [x for x, *_ in sorted(near, key=lambda r: -self.vocab[r[0]])[:14]]

    def books(self):
        if self._books is None:
            who, quotes = collections.defaultdict(list), collections.defaultdict(collections.Counter)
            for b, p, own, named in self.db.execute("select book, person, own, named from whose order by own desc"): who[b].append((p, own, named))
            for b, p, n in self.db.execute("select book, person, count(*) from trail where book is not null group by book, person"): quotes[b][p] = n
            first = dict(self.db.execute("select book, min(id) from passage group by book"))
            self._books = [dict(id=i, file=f, title=t, date=d, kind=k, licence=l, url=u, open=bool(o), passages=n, letters=m, people=sorted(p for p, _, _ in who[i]), own=[p for p, own, _ in who[i] if own], named={p: n for p, _, n in who[i]}, quotes=dict(quotes[i]), first=first.get(i)) for i, f, t, d, k, l, u, o, n, m in self.db.execute("select * from book order by id")]
        return self._books

    def _ask(self, q, loose):
        """What was typed, as groups that must all be there: each a phrase, or a word with the spellings taken for it."""
        groups, also = [], {}
        for quoted, plain in re.findall(r'"([^"]+)"|([^\s"]+)', q[:300]):
            ws = [w for w, _, _ in tokens(quoted or plain)]
            if not ws: continue
            if quoted or len(ws) > 1: groups.append((ws, [])); continue
            more = self.like(ws[0]) if loose else []; groups.append((ws, more))
            if more: also[plain] = more
        return groups[:12], also

    def search(self, q, who=(), named=False, book=None, loose=True, limit=30, skip=0):
        groups, also = self._ask(q, loose); empty = dict(total=0, books=[], hits=[], also=also)
        if not groups or any(w not in self.people for w in who): return empty
        sure = lambda w: f'"{w}"' + ("*" if len(w) > 3 else ""); match = " AND ".join("(" + " OR ".join([sure(ws[0]) if len(ws) == 1 else '"' + " ".join(ws) + '"'] + [f'"{m}"' for m in more]) + ")" for ws, more in groups)
        cond, args = ["words match ?"], [match]
        if who:
            cond.append(f"p.book in (select book from whose where person in ({','.join('?' * len(who))}))"); args += who
            if named: cond.append(f"p.id in (select passage from names where person in ({','.join('?' * len(who))}))"); args += [self.people[w] for w in who]
        frm = "from words join passage p on p.id = words.rowid where " + " and ".join(cond); by = {b["id"]: b for b in self.books()}
        count = self.db.execute(f"select p.book, count(*) {frm} group by p.book order by 2 desc", args).fetchall()
        if book: cond.append("p.book = ?"); args.append(book); frm += " and p.book = ?"
        rows = self.db.execute(f"select p.id, p.book, p.at, p.page, p.text {frm} order by bm25(words) + p.list * 8 - (select count(*) > 0 from trail t where t.passage = p.id) * 2 limit ? offset ?", [*args, limit, skip]).fetchall()
        return dict(total=sum(n for b, n in count if not book or b == book), books=[dict(id=b, n=n) for b, n in count], also=also, hits=[dict(id=i, doc=dict(id=b, title=by[b]["title"], date=by[b]["date"], open=by[b]["open"], url=by[b]["url"], kind=by[b]["kind"]), at=at, page=page, **self._snippet(text, groups, by[b]["open"], by[b]["url"]), trail=self._trail(i)) for i, b, at, page, text in rows])

    def _trail(self, i): return [dict(person=p, date=d, to=u, place=pl, title=t) for p, d, u, pl, t in self.db.execute("select distinct person, date, until, place, title from trail where passage = ? order by date", (i,))]

    def _marks(self, text, groups):
        T = tokens(text); hit = {}
        for g, (ws, more) in enumerate(groups):
            k = len(ws)
            for i in range(len(T) - k + 1):
                if (k > 1 and all(T[i + j][0] == ws[j] for j in range(k))) or (k == 1 and (T[i][0] == ws[0] or (len(ws[0]) > 3 and T[i][0].startswith(ws[0])) or T[i][0] in more)): hit.update({i + j: g for j in range(k)})
        return T, hit

    def _snippet(self, text, groups, free, url):
        T, hit = self._marks(text, groups); room = 60 if free else FEW
        first = max(hit or [0], key=lambda i: (len({g for j, g in hit.items() if i <= j < i + room - 6}), -i)); a = max(0, first - (12 if free else 4)); b = min(len(T), a + room)
        while not free and b > a + 1 and len(text[T[a][1]:T[b - 1][2]].split()) > FEW: b -= 1          # a lone sign counts as a word too
        return dict(snippet=self._pieces(text, T, hit, a, b) + (self._rest(text, T, hit, b) if free else []), scan=self._scan(url, text, T, first))

    def _rest(self, text, T, hit, b):
        """A word that was asked for and stands further on in the passage, with a few words around it."""
        seen = {g for j, g in hit.items() if j < b}; far = [j for j, g in hit.items() if g not in seen]
        return [(" … ", False)] + self._pieces(text, T, hit, max(b, min(far) - 8), min(len(T), min(far) + 18)) if far else []

    @staticmethod
    def _pieces(text, T, hit, a, b):
        """The text between two of its words, in pieces: (words, whether they were asked for)."""
        out = []; at = T[a][1] if T else 0; end = T[b - 1][2] if T else 0; i = a
        while i < b:
            if i not in hit: i += 1; continue
            j = i
            while j + 1 < b and j + 1 in hit and (hit[j + 1] == hit[i] or CJK.match(text[T[j + 1][1]])): j += 1
            if T[i][1] > at: out.append((text[at:T[i][1]], False))
            out.append((text[T[i][1]:T[j][2]], True)); at = T[j][2]; i = j + 1
        if end > at: out.append((text[at:end], False))
        return [(re.sub(r"\s+", " ", t), h) for t, h in out]

    @staticmethod
    def _scan(url, text, T, i):
        """The page of the Internet Archive, opened at these words."""
        if "archive.org/details/" not in url or not T: return url
        a = max(0, i - 1); return url.split("?")[0] + "?q=" + urllib.parse.quote('"' + re.sub(r"\s+", " ", text[T[a][1]:T[min(len(T), a + 4) - 1][2]]) + '"')

    def passage(self, i, q=""):
        r = self.db.execute("select id, book, at, page, text from passage where id = ?", (i,)).fetchone()
        if not r: return None
        b = next(b for b in self.books() if b["id"] == r[1]); near = lambda j: j if (self.db.execute("select book from passage where id = ?", (j,)).fetchone() or [None])[0] == r[1] else None
        T, hit = self._marks(r[4], self._ask(q, True)[0]) if q else ([], {})
        return dict(id=i, doc=b, at=r[2], page=r[3], text=r[4] if b["open"] else None, marks=[(T[k][1], T[k][2]) for k in sorted(hit)] if b["open"] else [], prev=near(i - 1), next=near(i + 1), trail=self._trail(i), first=self.db.execute("select min(id) from passage where book = ?", (r[1],)).fetchone()[0])


# ---- the books of this project ---------------------------------------------------------------------------------------------------
def free(file, licence):
    """Whether a whole passage of the book may be shown."""
    return not LATER.search(file) and (licence.startswith(OWN_WORDS) or not SHUT.search(licence))


def collection():
    D = ROOT / "documents"; look = {}
    hand = (ROOT / "trail" / "gente.txt").read_text(encoding="utf-8").splitlines(); away = {l.split("|")[1].strip() for l in hand if l.startswith("away |")}
    for l in hand:
        if l.startswith("look |"): _, who, folders, names, *_ = [x.strip() for x in l.split("|")]; look[who] = dict(folders=[x.strip() for x in folders.split(";")], names=[x.strip() for x in names.split(";") if x.strip()])
    books = []
    for r in csv.DictReader(io.StringIO((D / "sources.csv").read_text(encoding="utf-8-sig"))):
        f = r["filename"].replace("\\", "/"); p = D / f
        if "compiled" in r["document_type"] or "derived" in r["document_type"] or r["licence"].startswith(("derived", "my compilation")): continue
        if p.suffix == ".pdf" and f.startswith("richard_iii/"): p = ROOT / "trail" / "richard-iii" / "work" / "text" / (p.stem + ".txt")          # the PDFs of modern editions were read by program; their text is searched, never shown whole
        if p.suffix != ".txt" or not p.exists(): continue
        books.append(dict(file=f, path=str(p), title=re.sub(r"\s*\(file: [^)]*\)$", "", r["title"]), date=r["date"], kind=r["document_type"], licence=r["licence"], url=r["original_url"].split()[0] if r["original_url"].startswith("http") else "", folder=f.split("/")[0], open=free(f, r["licence"])))
    acts = []
    for who in away: look.pop(who, None)          # taken off the lists of the site: the books stay, under nobody's name
    for who, l in look.items():          # the words quoted on each trail, with their days as the site writes them; the tables tell the file, and more days of the two Pedros
        T = json.loads((ROOT / "site" / "public" / f"trail-{who}.json").read_text(encoding="utf-8")); told, seen = {}, set()
        own = l["folders"][0]
        for t in (p for p in (D / own / f"{own}_acts.csv", D / own / f"{own.removeprefix('dom_')}_acts.csv", D / own / "acts" / f"{own}_acts.csv") if p.exists()):
            for r in csv.DictReader(io.StringIO(t.read_text(encoding="utf-8-sig"))): told[r["quote"]] = r
        for s in T["stops"]:
            for q, *_ in s["quotes"]: seen.add(q); acts.append(dict(person=who, file=told[q]["source_file"] if q in told else "", quote=q, date=s["lo"], to=s["hi"], place=s["label"], title=s["title"]))
        acts += [dict(person=who, file=r["source_file"], quote=q, date=r["date"][:10], to=r["date"][:10], place=r["place"], title=r["kind"]) for q, r in told.items() if q not in seen and re.match(r"1[78]\d\d-\d\d-\d\d( |$)", r["date"])]
    return D, books, look, acts


if __name__ == "__main__":
    import time
    t = time.time(); D, books, look, acts = collection(); n = build(D, books, look, acts, DB, workers=4); S = Search(DB); a, b = S.db.execute("select count(*), sum(passage is not null) from trail").fetchone()
    print(f"{len(books)} books, {sum(b['open'] for b in books)} of them free to show, in {n} passages; {b} of {a} quotations of the trails found in them; {DB.stat().st_size / 1e6:.0f} MB, {time.time() - t:.0f} s")
    for p in look: print(f"  {p}: {sum(p in x['people'] for x in S.books())} books, {sum(x['named'].get(p, 0) for x in S.books())} passages that name the person")
