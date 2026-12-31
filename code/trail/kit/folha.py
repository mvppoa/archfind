"""Reads the place of every word on the scanned pages of a book (archive.org's _djvu.xml), for tables whose columns the plain text mixes up.
The file is data: it is searched with patterns, never opened as a document that could name others."""
import html, re


def pages(path):
    """[page]: every page is a list of (x, y, x2, y2, word), x and y from the top left corner."""
    out = []
    for obj in re.findall(r"<OBJECT\b.*?</OBJECT>", open(path, encoding="utf-8", errors="replace").read(), re.S):
        words = []
        for m in re.finditer(r'<WORD[^>]*coords="([\d,]+)"[^>]*>(.*?)</WORD>', obj, re.S):
            c = [int(v) for v in m[1].split(",")]; words.append((c[0], min(c[1], c[3]), c[2], max(c[1], c[3]), html.unescape(m[2]).strip()))
        out.append(words)
    return out


def rows(words, near=0.6):
    """The words of a page as lines: words whose middles lie within `near` of a letter's height of each other, from left to right."""
    out = []
    for w in sorted(words, key=lambda w: (w[1] + w[3]) / 2):
        mid, high = (w[1] + w[3]) / 2, max(8, w[3] - w[1])
        if out and mid - out[-1][0] < near * min(high, 60): out[-1][1].append(w)
        else: out.append([mid, [w]])
    return [sorted(r) for _, r in out]
