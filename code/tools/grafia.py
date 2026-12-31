"""One spelling for the many a word is met in: Kynge, king; Clarens stays apart from Clarence, and is brought in by likeness (busca.py)."""
import functools, re, unicodedata
WORD = re.compile(r"[\u3400-\u9fff]|[^\W_]+(?:['’][^\W_]+)?", re.U)
ROMAN = re.compile(r"m{0,4}(?:cm|cd|d?c{0,4})(?:xc|xl|l?x{0,4})(?:ix|iv|v?i{0,3}[ij]?)")


@functools.lru_cache(maxsize=2_000_000)
def norm(w):
    w = w.lower().replace("ſ", "s").replace("æ", "e").replace("œ", "e").replace("þ", "th").replace("ð", "th").replace("’", "").replace("'", "")
    if not w.isascii(): w = "".join(c for c in unicodedata.normalize("NFKD", w) if not unicodedata.combining(c))
    if w and ROMAN.fullmatch(w): return w.replace("j", "i")          # a number: iii is not i
    w = re.sub(r"ae|oe", "e", w).replace("ck", "k").replace("k", "c").replace("w", "u").replace("v", "u").replace("j", "i").replace("y", "i").replace("ph", "f"); w = re.sub(r"([^\W\d])\1+", r"\1", w)
    return re.sub(r"e$", "", w) if len(w) > 3 else w


def tokens(text):
    """The words of a text: (one spelling, where it begins, where it ends)."""
    return [(norm(m[0]), m.start(), m.end()) for m in WORD.finditer(text)]
