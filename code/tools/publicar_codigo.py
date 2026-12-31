"""Puts the project's own code beside the public pages: publish/web/code, LICENSE and README.md. Nothing is uploaded here.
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
README = """# Archeology Mapper

Traces the lives of historical people on a map, stop by stop, from the words of old documents, and marks places where something may still be found.

Site: https://mvppoa.github.io/archfind/

## What is here

- The files at the top are the public site: the pages and the data they show.
- `code/` is the code that builds them.
  - `code/tools/`: search, travel model, people page, publishing, and the scripts that fetched the sources.
  - `code/trail/kit/`: the steps from the hand files of one person to a trail. `leitor.py` checks every quotation against the saved book, `mundo.py` and `construir.py` lay the ways, `achados.py` weighs the possible finds, `arquivo.py` writes the evidence table.
  - `code/site/`: the pages with their comments, and the build of the map libraries.
  - `code/tests/`: the tests.

## Running it

Python 3.12 with `code/requirements.txt`, and Node for `code/site` (`npm install`, `node build.mjs`).

The saved books, the hand files of each person and the terrain data are not in this repository, so a trail cannot be rebuilt from it alone. Inside `code/`, 28 of the Python test files pass on their own (`python -m unittest tests.test_kit`), and 197 of the 202 JavaScript tests (`node --test tests/js/*.test.mjs`). The others read files that are not here.


## Licence

The MIT licence in `LICENSE` covers the code only. It does not cover what the code works on, and what the pages show of it:

- **The source texts and the quotations from them.** Each trail names its sources with a link. Some are free to use, some are for research only, and for some no licence is stated. Ask the holder before you reuse them. The books themselves are not here.
- **The place data.** Mostly GeoNames (CC BY 4.0). Other sources are named on the trails that use them.
- **The roads.** The Roman roads come from Itiner-e. Other roads are the project's own estimates, or come from the sources named on the trail.
- **The map tiles and the map style.** OpenFreeMap, OpenMapTiles and OpenStreetMap contributors. They are loaded from there and are not in this repository.
- **The libraries.** MapLibre GL JS and the others in `code/site/package.json` keep their own licences.

The trails are readings made with the help of an AI. Many dates and places are estimates, and each stop says how sure it is. Check the source before you cite anything.
"""
def write(to):
    done = 0
    for f in sorted({f for g in LIST for f in ROOT.glob(g) if f.is_file()}):
        if f.name.startswith(NOT): continue
        t = OWNER.sub("the owner", f.read_text(encoding="utf-8"))
        if f.name in ("package.json", "package-lock.json"): t = t.replace('"license": "ISC"', '"license": "MIT"', 1)
        if bad := wrong(t): sys.exit(f"ERROR: {f.relative_to(ROOT)} holds a {', '.join(bad)}: nothing may go out like this")
        g = to / "code" / f.relative_to(ROOT); g.parent.mkdir(parents=True, exist_ok=True); g.write_text(t, encoding="utf-8", newline="\n"); done += 1
    (to / "code/requirements.txt").write_text("numpy\nopencv-python-headless\npillow\nRapidFuzz\nscipy\n", encoding="utf-8", newline="\n")
    (to / "LICENSE").write_text(LICENCE, encoding="utf-8", newline="\n"); (to / "README.md").write_text(README, encoding="utf-8", newline="\n"); return done
if __name__ == "__main__": print(write(TO), "files of code in", TO / "code")
