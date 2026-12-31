"""Writes the archive side of one life made with the kit, from the trail on the site and the list of saved files.
Usage: python -X utf8 -B trail/kit/arquivo.py ID          (or ID ID ID, for people who share one shelf of books: then what trail/<their base>/leia.txt says is told)
Writes documents/<folder>/<folder>_acts.csv (a row for each quotation), documents/<folder>/README.md (what trail/<id>/leia.txt says is told in it),
and ADDS one line for each saved file to documents/sources.csv. The lines already in that table are not touched, and a file that has its line gets no second one."""
import csv, io, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import leitor
IDS = sys.argv[1:]; ID = IDS[0]; K = leitor.Life(ID); D = f"{leitor.ROOT}/documents"; LOOK = {c[1].strip(): c[2].split(";")[0].strip() for c in (l.split("|") for l in open(f"{leitor.ROOT}/trail/gente.txt", encoding="utf-8")) if c[0].strip() == "look"}
FOLDER = K.cfg.get("shelf") or (LOOK.get(ID) if LOOK.get(ID) in K.folders else K.folders[0])          # a shelf holds several folders of books: the look line of the person says which is theirs
HOME = ID if len(IDS) == 1 else K.cfg["base"]
TRAILS = [(leitor.Life(i), json.load(open(f"{leitor.ROOT}/site/public/trail-{i}.json", encoding="utf-8"))) for i in IDS]; lists = f"{D}/{FOLDER}/files.json"; F = json.load(open(lists, encoding="utf-8")) if os.path.exists(lists) else dict(fetched="", files=[])
wiki = f"{D}/{FOLDER}/texts/files.json"; typed = json.load(open(wiki, encoding="utf-8")) if os.path.exists(wiki) else dict(files=[]); F["fetched"] = F["fetched"] or typed["fetched"]          # texts typed by the readers of Wikisource have a list of their own
def real(day):
    """A day of the trail as it was: a life before Christ is kept some years later in its file (tempo.py), and 331 BC is written -0330."""
    if not K.time.shift: return day
    y = int(day[:4]) - K.time.shift; return f"{'-' if y < 0 else ''}{abs(y):04d}{day[4:]}"
true = lambda day: (int(day[:4]) - K.time.shift, day[4:])          # people of one shelf may lie on both sides of the year 1: their days are compared as they were
said = lambda t: f"{'-' if t[0] < 0 else ''}{abs(t[0]):04d}{t[1]}"
rel = lambda p: str(p).replace("\\", "/").split("documents/", 1)[1]
def file_of(K, k, where):
    """The saved file a quotation comes from. The text of a PDF is kept beside the trail that read it: the table names the PDF."""
    p = str(K.path(k)).replace("\\", "/")
    if "documents/" in p: return rel(p)
    vol = re.match(r"vol\. (\w+)", where); at = f"{D}/richard_iii/pdf"; base = os.path.basename(p)[:-4]; names = [f for f in sorted(os.listdir(at)) if f[:-4] == base or (vol and f == f"{re.sub('_[^_]*$', '', base)}_{vol[1]}.pdf")]
    return f"richard_iii/pdf/{names[-1]}"
kept = [x for x in F["files"] if "dest" not in x or os.path.exists(f"{D}/{rel(x['dest'])}")]          # a file taken out of the folder leaves the list too
if len(kept) != len(F["files"]):
    print("left out of the list:", ", ".join(rel(x["dest"]) for x in F["files"] if x not in kept)); F["files"] = kept; json.dump(F, open(lists, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
own = f"{leitor.ROOT}/trail/{HOME}/leia-{FOLDER}.txt"          # a shelf with several folders has a text for each
name, *notes = open(own if os.path.exists(own) else f"{leitor.ROOT}/trail/{HOME}/leia.txt", encoding="utf-8").read().strip().splitlines(); told, missing = [x for x in notes if x[:1] != "-"], [x for x in notes if x[:1] == "-"]
buf = io.StringIO(); w = csv.writer(buf, lineterminator="\r\n"); used = {}
w.writerow("person,role,pase_person,date,date_exact_or_range,place,place_type,kind,source,source_file,quote,authenticity,archive_kept_by,surviving_copy,drafted_by,witnesses".split(","))
for K, T, s in [(K, T, s) for K, T in TRAILS for s in T["stops"]]:
    SRC, who = T["sources"], name if len(IDS) == 1 else T["person"]
    for q, k, where, plain in s["quotes"]:
        f = file_of(K, k, where); u = used.setdefault(f, dict(places=[], lo=true(s["lo"]), hi=true(s["hi"]), n=0, kind=SRC[k]["kind"])); u["n"] += 1; u["lo"] = min(u["lo"], true(s["lo"])); u["hi"] = max(u["hi"], true(s["hi"]))
        if s["label"] not in u["places"]: u["places"].append(s["label"])
        w.writerow([who, "", "", real(s["lo"]) if s["lo"] == s["hi"] else f"{real(s['lo'])}/{real(s['hi'])}", "exact" if s["lo"] == s["hi"] else "range", s["place"], T["sites"][s["site"]][0].lower(), s["title"], f"{SRC[k]['title']} ({SRC[k]['imprint']}), {where}", f, q,
                    f"grade {s['grade']}: {T['grades'][s['grade']][0].lower()}; {SRC[k]['kind']}", "", "", "", s["why"][0]["text"].rstrip(".") if s["why"] else ""])
acts = f"{D}/{FOLDER}/{FOLDER}_acts.csv"; open(acts, "w", encoding="utf-8-sig", newline="").write(buf.getvalue()); rows = buf.getvalue().count("\r\n") - 1
old = open(f"{D}/sources.csv", "rb").read(); have = {r[0] for r in csv.reader(io.StringIO(old.decode("utf-8-sig")))}; add = io.StringIO(); w = csv.writer(add, lineterminator="\r\n"); n = 0
for x in [x for x in F["files"] + typed["files"] if "dest" in x]:
    f = rel(x["dest"]); base = os.path.basename(f); u = used.get(f); second = base.startswith("SECONDARY_"); year = (re.findall(r"(?<!\d)1[5-9]\d\d(?!\d)", base.rsplit(".", 1)[0]) or [str(x.get("year") or "")[:4]])[-1]
    if f in have: continue
    late = int(year or 0) > 1927          # printed so late that the rights may last somewhere
    title = "; ".join(x["title"]) if isinstance(x["title"], list) else x["title"]
    w.writerow([f, " ".join(title.split()) + f" (file: {base})", f"printed {year}" if year else "", "modern study" if second else u["kind"] if u else "printed edition of records or chronicles, or an older history", "printed book", x["page"],
                f"printed {year}, the rights were not cleared: for research here, not to be republished" if late else x["licence"], name, "; ".join(u["places"][:12]) if u else "", f"used for {u['n']} quotations on the trail, {said(u['lo'])} to {said(u['hi'])}" if u else "saved; no quotation of the trail comes from it",
                "modern work" if second else "printed text of the records, or of a later writer", f"typed by the readers of Wikisource; saved {typed['fetched']}" if x in typed["files"] else f"machine reading of the printed page as on the Internet Archive, with its mistakes; saved {F['fetched']}"]); n += 1
if n:
    if not old.endswith(b"\n"): old += b"\r\n"
    open(f"{D}/sources.csv.new", "wb").write(old + add.getvalue().encode("utf-8")); os.replace(f"{D}/sources.csv.new", f"{D}/sources.csv")
other = sorted({f.split("/")[0] for f in used if not f.startswith(FOLDER + "/")})
mine = f"{leitor.ROOT}/trail/{HOME}/readme-{FOLDER}.md"          # a folder that was described by hand keeps its own text, with the figures filled in
if os.path.exists(mine): page = open(mine, encoding="utf-8").read().replace("{rows}", f"{rows}").replace("{people}", f"{len(IDS)}").replace("{stops}", f"{sum(len(T['stops']) for _, T in TRAILS)}").replace("{files}", f"{len(used)}")
else: page = (f"""# {name}

{' '.join(told)}

- `files.json`: the {len(F['files'])} books collected on {F['fetched']}, with size, address and SHA-256. Each has a line in `../sources.csv` too.
- `texts/`: plain texts of printed books from the Internet Archive. They are machine readings and keep their mistakes. Names that start with `SECONDARY_` are later studies.
- `{FOLDER}_acts.csv`: {rows} rows, one for each quotation on the {"trail" if len(IDS) == 1 else "trails"}, with day, place, source and grade. It covers {sum(len(T['stops']) for _, T in TRAILS)} stops. The words come from {len(used)} files{', some of them kept in ' + ' and '.join(f'`../{o}`' for o in other) if other else ''}.

{'The trail is' if len(IDS) == 1 else 'The trails of ' + ', '.join(T['person'] for _, T in TRAILS) + ' are'} built from the hand files in `trail/{ID if len(IDS) == 1 else '<id>'}/`: run `trail/kit/construir.py {ID if len(IDS) == 1 else '<id>'} site/public`, then `trail/{ID if len(IDS) == 1 else '<id>'}/achados.py site/public`, then `trail/kit/arquivo.py {' '.join(IDS)}` and `tools/montar_gente.py`. The first stops when a quotation is not found in its saved text.

## Not here
""" + "\n".join(missing) + "\n")
open(f"{D}/{FOLDER}/README.md", "w", encoding="utf-8", newline="\n").write(page)
print(f"{', '.join(IDS)}: {rows} rows in the table; {n} lines added to sources.csv; {len(used)} files used on the trail")
