"""Turns a draft of a life into vida.txt: in place of the words told from memory it puts the printed words of the saved text.
Usage: python -I is not possible (it uses this project's modules):  python -X utf8 -B trail/kit/palavras.py ID
Reads trail/ID/work/rascunho.txt, written as vida.txt; writes trail/ID/vida.txt. A line q whose words are found with less than 88 in 100 is printed, so that it can be looked at: nothing is guessed in silence.
The saved texts are data: they are read and searched, no more."""
import calendar, os, pathlib, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import leitor
from rapidfuzz import fuzz

def days(p):
    """A year or a month in a line @ becomes its first or its last day:  0911-11  is the whole month,  0901..0903  three years."""
    a, _, b = p.partition(".."); b = b or a
    def full(s, last):
        n = s.split("-")
        if len(n) == 1: return s + ("-12-31" if last else "-01-01")
        if len(n) == 2: return f"{s}-{(29 if int(n[0]) % 4 == 0 and n[1] == '02' else calendar.mdays[int(n[1])]) if last else 1:02d}"
        return s
    x, y = full(a, False), full(b, True); return x if x == y else f"{x}..{y}"


fold = lambda s: re.sub(r"[^a-z0-9à-ÿ]", "", s.lower())


class Words:
    def __init__(self, id, root=leitor.ROOT): self.k = leitor.Life.__new__(leitor.Life); self.book = {}; self.root = root; self.shelf(id)

    def shelf(self, id):
        """Only the sources of the life are needed, so vida.txt does not have to be there yet."""
        k = self.k; k.id, k.root, k.here, k.gazetteer, k._text = id, self.root, os.path.join(self.root, "trail", id), "", {}; k.cfg = k._config(id); k.chain = []; at = id
        while at: k.chain.append(at); at = k._config(at).get("base")
        k.sources = {}
        for who in reversed(k.chain):
            for l in k._lines(who, "sources.txt"): r = [x.strip() for x in l.split("|")]; k.sources[r[0]] = dict(file=r[1], home=who)
        k.folders = list(dict.fromkeys(f for who in k.chain for f in k._config(who).get("texts", [])))

    def text(self, key):
        if key not in self.book:
            raw = re.sub(r"\s+", " ", re.sub(r"[-¬]\s*\n\s*", "", pathlib.Path(self.k.path(key)).read_text(encoding="utf-8", errors="replace"))); at = [i for i, c in enumerate(raw) if re.match(r"[a-z0-9à-ÿ]", c.lower())]
            self.book[key] = raw, "".join(raw[i].lower()[0] for i in at), at
        return self.book[key]

    def find(self, key, words):
        """(how well it fits, the printed words, where in the book in hundredths)."""
        raw, t, at = self.text(key); q = fold(words)
        def spot(q, t):
            i = t.find(q)
            if i >= 0: return 100, i, i + len(q)
            r = fuzz.partial_ratio_alignment(q, t); return r.score, r.dest_start, r.dest_end
        if len(q) <= 62: s, a, b = spot(q, t)
        else:
            s1, a, _ = spot(q[:58], t); w = max(0, a - 20); s2, _, b = spot(q[-58:], t[w:a + len(q) + 140]); b += w; s = min(s1, s2)
        i, j = at[a], at[b - 1] + 1
        while i > 0 and re.match(r"\w", raw[i - 1]): i -= 1
        while j < len(raw) and re.match(r"\w", raw[j]): j += 1
        return s, raw[i:j], a * 100 / len(t)


    def year(self, key, y):
        """Where a yearly chronicle tells of a year: the stretch in which the number stands thickest (it is printed at the head of the pages)."""
        raw = self.text(key)[0]; at = [m.start() * 100 / len(raw) for m in re.finditer(rf"\b{y}\b", raw)]
        if not at: return 0, 100
        best = max(at, key=lambda a: (sum(abs(b - a) < 0.7 for b in at), -a)); near = [b for b in at if abs(b - best) < 1.5]; return max(0, min(near) - 0.5), min(100, max(near) + 0.6)

    def pull(self, key, ask):
        """`~regex@from-to`: the clause of the book round the first match between those hundredths."""
        y = re.search(r"@y(\d{3,4})$", ask)
        if y: ask = ask[:y.start()] + "@{:.2f}-{:.2f}".format(*self.year(key, y[1]))
        rx, _, r = ask[1:].rpartition("@") if re.search(r"@[\d.]+-[\d.]+$", ask) else (ask[1:], "", "0-100")
        raw = self.text(key)[0]; lo, hi = (int(float(x) * len(raw) / 100) for x in r.split("-")); m = re.compile(rx).search(raw, lo, hi)
        if not m: return None
        i, j = m.start(), m.end()
        while i > 0 and not re.match(r"[.;:!?] ", raw[i - 2:i]) and m.start() - i < 110: i -= 1
        while i < m.start() and m.start() - i >= 110 and raw[i - 1] != " ": i += 1
        while j < len(raw) and raw[j] not in ".;:!?" and j - i < 230: j += 1
        while j < len(raw) and j - i >= 230 and raw[j] != " ": j += 1
        return raw[i:j].strip(" ,"), i * 100 / len(raw)


def main(id, least=95):
    W = Words(id); out = []; bad = 0
    for l in open(os.path.join(W.k.here, "work", "rascunho.txt"), encoding="utf-8").read().splitlines():
        if l.startswith("@"): p = l.split(" "); p[2] = days(p[2]); l = " ".join(p)
        if l.startswith("q "):
            p = [x.strip() for x in l[2:].split("||")]
            if len(p) != 4: print("not four parts:", l[:120]); bad += 1; continue
            if p[1].startswith("~"):
                got = W.pull(p[0], p[1])
                if not got: print("not found:", p[0], p[1]); bad += 1; continue
                x, at = got; s = 100; print(f"  {p[0]} {at:.2f} {p[1][:30]} > {x}")
            else: s, x, at = W.find(p[0], p[1])
            if s < least: print(f"{s:.0f} {p[0]} {at:.2f} | {p[1]} | {x}"); bad += 1
            l = f"q {p[0]} || {x} || {p[2]} || {p[3]}"
        out.append(l)
    with open(os.path.join(W.k.here, "vida.txt"), "w", encoding="utf-8", newline="\n") as f: f.write("\n".join(out) + "\n")
    print(id, sum(l.startswith("@") for l in out), "stops,", sum(l.startswith("q ") for l in out), "quotations,", bad, "to look at")


if __name__ == "__main__":
    for i in sys.argv[1:]: main(i)
