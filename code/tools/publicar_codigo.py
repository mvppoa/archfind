"""Puts the project's own code beside the public pages: publish/web/code, LICENSE, README.md and CONTRIBUTING.md. Nothing is uploaded here.
Only what LIST names goes out: never the books, the tables, the hand files of a person or the maps. Names of people who worked on it become "the owner".
Usage: python -X utf8 -B tools/publicar_codigo.py"""
import re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; TO = ROOT / "publish/web"
LIST = ("tools/*.py", "trail/kit/*.py", "trail/kit/serras.txt", "trail/france/achados_lote.py", "documents/_scripts/fetch.py", "tests/test_*.py", "tests/iberia_franca.txt", "tests/js/*.mjs",
        "site/build.mjs", "site/package.json", "site/package-lock.json", "site/src/*.js", "site/public/*.js", "site/public/*.mjs", "site/public/*.css", "site/public/*.html", "open-site.cmd")
NOT = ("mock-",)
OWNER = re.compile(r"\bMarcel" r"o\b")
BAD = dict(name=OWNER, email=re.compile(r"[\w.+-]+@(?:gmail|hotmail|outlook|yahoo|icloud)\.\w+", re.I), user=re.compile("vip" "es", re.I), path=re.compile(r"\b[A-Z]:[\\/]+(?:Users|projects)\b", re.I),
           key=re.compile(r"\bgh[pousr]_\w{30,}|\bgithub_pat_\w{20,}|\bAKIA[0-9A-Z]{16}\b|\bsk-[\w-]{20,}|BEGIN [A-Z ]*PRIVATE KEY"), secret=re.compile(r"(?i)\b(?:api[_-]?key|secret|passw(?:or)?d|access[_-]?token)\b[\"']?\s*[:=]\s*[\"'][^\"']{8,}"))
wrong = lambda t: [k for k, r in BAD.items() if r.search(t)]
LICENCE = """MIT License

Copyright (c) 2026 mvppoa

This licence covers the code only: the files in the folder "code" and the page
scripts and styles beside it (*.js, *.mjs, *.css, *.html). It does not cover the
source texts, the quotations from them, the place data, the road and terrain
data, the pictures or the map tiles. Those keep their own terms: see README.md.

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""
TEXT = ("README.md", "CONTRIBUTING.md")                                       # written by hand in publish/text
def write(to):
    done = 0
    for f in sorted({f for g in LIST for f in ROOT.glob(g) if f.is_file()}):
        if f.name.startswith(NOT): continue
        t = OWNER.sub("the owner", f.read_text(encoding="utf-8"))
        if f.name in ("package.json", "package-lock.json"): t = t.replace('"license": "ISC"', '"license": "MIT"', 1)
        if bad := wrong(t): sys.exit(f"ERROR: {f.relative_to(ROOT)} holds a {', '.join(bad)}: nothing may go out like this")
        g = to / "code" / f.relative_to(ROOT); g.parent.mkdir(parents=True, exist_ok=True); g.write_text(t, encoding="utf-8", newline="\n"); done += 1
    (to / "code/requirements.txt").write_text("numpy\nopencv-python-headless\npillow\nRapidFuzz\nscipy\n", encoding="utf-8", newline="\n")
    (to / "LICENSE").write_text(LICENCE, encoding="utf-8", newline="\n"); 
    for n in TEXT:
        x = (ROOT / "publish/text" / n).read_text(encoding="utf-8")
        if not n.startswith("README") and OWNER.search(x) or (bad := [k for k in wrong(x) if k != "name"]): sys.exit(f"ERROR: {n} holds something private")
        (to / n).write_text(x, encoding="utf-8", newline="\n")
    return done
if __name__ == "__main__": print(write(TO), "files of code in", TO / "code")
