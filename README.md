# Archeology Mapper

**Follow historical people from birth to death on a map, stop by stop, from the words of old documents, and see where something of theirs may still be found.**

[Open the site](https://mvppoa.github.io/archfind/) · [Find a person](https://mvppoa.github.io/archfind/people.html) · [Contribute](CONTRIBUTING.md) · [Support the project on Ko-fi](https://ko-fi.com/marcelofachinelli)

![The travels of historical people drawn on a world map](preview.jpg)

## What it does

Chronicles, letters, diaries, charters and account books say where people were, and often on which day. This project reads them and puts each statement on the map. Every person has the same four views:

| View | What it shows |
|---|---|
| **Map** | The places where the documents put them, and the likely roads and sea routes between those places. |
| **Evidence** | A table of every stop: date, place, the words of the source, a link to it, and how sure the reading is. |
| **Story** | The life told in order, from the same stops. |
| **Possible finds** | Places where that life may have left something in the ground, with the reasons for and against. |

You can also pick a single day and see where the person was, or where they most likely were between two records.

On 31 December 2026 the site held:

- 482 people linked to 32 of today's countries
- 35,654 dated stops with 52,020 quotations
- 3,682 possible finds
- links to 1,983 documents

It is a personal research project. It is still growing. The lives from China were added on 31 December 2026 and are the least checked.

## How a life is made

1. **Collect.** Old texts are taken from libraries and archives. Each file is logged with its title, date, address and licence.
2. **Read.** For each stop, the date, the place, the people present and the exact words of the source are written into the working files of that person. An AI does most of this reading.
3. **Check.** A program looks up every quotation in the saved text. A life is not built until all of its quotations are found there.
4. **Lay the ways.** Another program works out the routes between stops from known roads, the ground, the coast, and how far a court, an army, a rider or a ship could go in a day.
5. **Look for finds.** Places are chosen from the records, then checked against web pages on digs and surveys. Points for and against are counted separately.
6. **Test and publish.** Tests check that every person has the same options and that the pages agree with the data.

## How sure is it?

Please read this before you use anything here.

- **Most routes are estimates.** Few documents say which road was taken. The page tells you which ways are recorded and which are assumed.
- **Many dates are worked out.** Some come from an age, from the order of a chronicle or from an old calendar. Each stop says so.
- **Every stop has a grade.** A means the source names the person there with a date. B means it names them there with a loose date. C means the place is inferred. D means the record itself is doubtful.
- **Translations are unchecked.** Most were made by an AI, and no scholar has reviewed them.
- **The program checks the words, not their meaning.** It proves that a quotation stands in the book. It cannot prove that it was understood correctly.
- **1,049 of the 3,682 possible finds have no checked source** for what is said about the place today. The site marks each of them.
- **"No dig found" means that a web search found none.** It does not mean that nobody has dug there.

If you want to cite something, open the source and check it yourself.

## Not for digging

The possible finds are leads for research. They are not permission to dig. In most countries old remains are protected by law, and searching or digging without a licence is a crime. If you find something, leave it where it is and tell the local heritage authority.

## What is in this repository

| Where | What |
|---|---|
| top folder | The public site: its pages and the data they show. |
| `code/tools/` | Search, travel model, people page, publishing, and the scripts that fetched the sources. |
| `code/trail/kit/` | The steps that turn one person's files into a trail. |
| `code/site/` | The page code with its comments, and the build of the map libraries. |
| `code/tests/` | The tests. |

The main programs in `code/trail/kit/` are:

- `leitor.py` checks the quotations.
- `mundo.py` and `construir.py` lay the routes and write the trail.
- `achados.py` weighs the possible finds.
- `arquivo.py` writes the evidence table.

**What is left out:** the saved books, the working files of each person, and the terrain data. Some of those texts may not be passed on. This means that you can read, test and reuse the code, but you cannot rebuild a trail from this repository alone.

## Running it

**The site.** It is made of static files, so any web server will do:

```
git clone https://github.com/mvppoa/archfind
cd archfind
python -m http.server 8000
```

Then open http://localhost:8000. The background map comes from the internet.

**The code.** You need Python 3.12 and Node:

```
cd code
pip install -r requirements.txt
python -m unittest tests.test_kit
node --test tests/js/*.test.mjs
```

On their own, 28 of the Python test files and 197 of the 202 JavaScript tests pass. The rest read files that are not here.

## Contributing

Corrections are as welcome as code. You can report a wrong place or date, suggest a source or a person, or improve a program. [CONTRIBUTING.md](CONTRIBUTING.md) has the ground rules.

## Licence

The [MIT licence](LICENSE) covers the code only. It does not cover what the code works on or what the pages show of it:

- **Source texts and quotations.** Each trail names its sources with a link. Some are free to use, some are for research only, and some state no licence. Ask the holder before you reuse them.
- **Place data.** Mostly [GeoNames](https://www.geonames.org/) (CC BY 4.0). Other sources are named on the trails that use them.
- **Roads.** The Roman roads come from [Itiner-e](https://doi.org/10.5281/zenodo.17122148). Other roads are the project's own estimates or come from the sources named on the trail.
- **Map tiles and style.** [OpenFreeMap](https://openfreemap.org/), [OpenMapTiles](https://openmaptiles.org/) and [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors.
- **Libraries.** MapLibre GL JS and the others in `code/site/package.json` keep their own licences.

## Support

The site is free. If it is useful to you, you can support it on [Ko-fi](https://ko-fi.com/marcelofachinelli).
