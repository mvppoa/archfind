# Contributing

Thank you for helping. You don't need to write code: a well-sourced correction is one of the most useful things you can send.

## Ways to help

- **Correct something.** Open an [issue](https://github.com/mvppoa/archfind/issues) with the person, the stop, what is wrong, and the source that shows it.
- **Suggest a source.** Give the title, date, a link, and its licence if one is stated.
- **Check a possible find.** Many still lack a checked source for what is known about the place today. A dig report, a survey or a museum page settles it.
- **Check a translation** in a language you read well.
- **Propose a person.** See below for what is needed.
- **Improve the code.** For anything larger than a small fix, open an issue first so we can agree on the approach.

## Ground rules

1. **Primary sources first.** Use charters, letters, diaries, accounts, chronicles and official registers. A dated document outranks a later story. Say so when only a later book has the information.
2. **Every claim has a source.** Give the title, the date, the page or chapter, and a link that opens.
3. **Never cite Wikipedia or its copies.** Go to the work that the article cites, open it, and cite that if it really says so.
4. **Quote exactly.** Copy the words as they stand, old spelling included, and put your translation beside them. Never fill a gap from memory.
5. **Show doubt.** Mark an estimate as an estimate. If two sources disagree, give both. Leaving a gap is better than guessing silently.
6. **Everybody gets the same.** Each person has a map, evidence, a story and at least five possible finds. A feature for one person must work for all of them.
7. **Respect rights.** Don't upload books, scans or datasets that may not be passed on. Send a link, and only short quotations from works still in copyright.
8. **Respect the ground.** Don't send the location of a site that its guardians keep secret, or of finds made without a licence. Nothing here should encourage illegal digging.
9. **Collect politely.** Follow the rules of the library or archive. Don't get around logins, limits or bot checks.
10. **Say when an AI helped.** AI help is fine, and this project relies on it. You are still responsible for having opened the source and checked every word you send.

Be kind and argue from the evidence. The people here lived in places where history is still disputed, so describe what a source says without taking sides.

## Proposing a person

Open an issue with:

- their name, their dates, and the countries they are linked to
- two or more old sources that place them somewhere on a date, with links
- a few sample stops in the form below
- what you could not find

The working files are plain text. This is what one stop looks like:

```
@fall training 1572-09-17..1572-11-14 foot B
T He falls from his horse at the examination
W His horse stumbled at the riding test and he broke his left leg.
L He failed that year. The life gives the autumn, not the day.
q hang || 馳馬跌。左脚折骨 || His galloping horse fell and the bone of his left leg broke. || Haengnok, autumn of 1572
P wongyun this line names a person who was there, and says what they did
```

- The first line has the stop's own name, the place, the date or span, how the person travelled, and the grade.
- `T` is the title, `W` what happened, and `L` how the date and place are known.
- `q` is a quotation: the source, its exact words, the English, and where it stands.
- `P` is a person who was there.

The grades are:

| Grade | Meaning |
|---|---|
| A | The source names the person there, with a date. |
| B | The source names the person there, but the date is loose. |
| C | The place is inferred. |
| D | The record itself is doubtful. |

## Sending code

1. Fork the repository and make a branch.
2. Change files under `code/`. The pages and data in the top folder are generated, so a change made only there is lost at the next publication.
3. Add a test that fails without your change, and run the tests that work without the private files (see [README.md](README.md#running-it)).
4. Keep passwords, keys, personal data and local paths out of the code.
5. Open a pull request that says what changes for the reader and how you checked it.

New libraries are added only when there is a strong reason. Scripts that download anything must list the exact files, and must log the source and licence of each one.

Some checks need files that are not in this repository. Those are run by the maintainer before merging, so a review can take a while.

## Licence of what you send

- **Code** you send is published under the [MIT licence](LICENSE).
- **Text** you write for the site, such as a correction, a translation or a stop, may be published on the site with your source. Tell us in the issue or pull request if you want to be credited by name.
- Only send what you have the right to share.
