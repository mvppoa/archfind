# Archeology Mapper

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
