"""Brings the older lives (Alfred, William, Liu Bang) to the shape of the newer ones, whatever program built them. Run by tools/montar_gente.py; running it twice changes nothing.
It adds to site/public/trail-<id>.json: the name of the file of possible finds, the note under the translations, and the English of words that had none (trail/<id>-english.txt)."""
import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent; SITE = ROOT / "site" / "public"
NOTE = "Put into plain English for this page, not checked by a scholar"


def read(lines):
    out = {}
    for l in lines:
        if not l.strip() or l.startswith("#"): continue
        a, bar, b = l.partition("||")
        if not bar or not a.strip() or not b.strip(): sys.exit(f"english: not 'words || English': {l[:80]}")
        out[a.strip()] = b.strip()
    return out


def english(t, words):
    """Puts the English under every quotation that has none; gives back how many it did."""
    find = lambda q: next((e for a, e in words.items() if q.startswith(a)), ""); n = 0
    for s in t["stops"]:
        for q in s["quotes"] + [q for w in s["why"] for q in w["quotes"]]:
            e = "" if len(q) > 3 and q[3] else find(q[0])
            if e: q[3:] = [e]; n += 1
    for p in t["people"][1:]:
        for x in p["seen"]:
            e = "" if x.get("quote_tr") or not x.get("quote") else find(x["quote"])
            if e: x["quote_tr"] = e; n += 1
    return n


def main():
    for line in json.loads((SITE / "trails.json").read_text(encoding="utf-8")):
        i, files = line["id"], {line["file"], *(line.get("languages") or {}).values()}
        if not (SITE / f"trail-{i}-finds.json").exists(): continue
        for f in files:
            path = SITE / f; old = path.read_text(encoding="utf-8"); t = json.loads(old); e = ROOT / "trail" / f"{i}-english.txt"
            t["finds"] = f"trail-{i}-finds.json"; t.setdefault("quote_note", NOTE); t.get("hours") or t.setdefault("words", True)          # empty where the page speaks the language of the sources
            if e.exists(): english(t, read(e.read_text(encoding="utf-8").splitlines()))
            new = json.dumps(t, ensure_ascii=False, separators=(",", ":"))
            if new != old: path.write_text(new, encoding="utf-8", newline="\n"); print(f"{f}: brought to the shape of the others")


if __name__ == "__main__": main()
