// Tests for site/public/daylogic.mjs: the name index, the old calendar (Alfred's years and William's), shares in words, what the day model says of a day,
// which trail the day view shows and what its address says, the labels of the map, and sea miles. Three tests read trail.js and day.js to see the logic is used.
// Run: node --test tests/js/
import test from 'node:test'
import assert from 'node:assert/strict'
import { fold, search, dayNo, isoOf, addDays, weekday, words, share, dayInfo, toCsv, tightest } from '../../site/public/daylogic.mjs'

test('fold: ash, ae and e are one letter', () => {
  assert.equal(fold('Æthelnoth'), fold('Ethelnoth')); assert.equal(fold('Aethelnoth'), fold('Æthelnoth'))
})
test('fold: Athel- is the same as Æthel-', () => { assert.equal(fold('Athelstan'), fold('Æthelstan')) })
test('fold: Alf- is the same as Ælf-', () => { assert.equal(fold('Alfred'), fold('Ælfred')) })
test('fold: eth and thorn are th', () => { assert.equal(fold('Guðrum'), fold('Guthrum')); assert.equal(fold('Þored'), fold('Thored')) })
test('fold: k and c, y and i are not told apart', () => { assert.equal(fold('Oskytel'), fold('Oscitel')) })
test('fold: capitals and accents do not matter', () => { assert.equal(fold('ÆTHELRED'), fold('æthelred')) })

const PEOPLE = [
  { id: 'a', name: 'Æthelnoth', also: [], role: 'dux' },
  { id: 'b', name: 'King Æthelred', also: ['Ethered', 'Ethelred'], role: 'king of the West Saxons' },
  { id: 'c', name: 'Guthrum', also: ['Godrum'], role: 'Danish king' },
  { id: 'd', name: 'Beorhtnoth', also: [], role: 'minister' }
]
test('search: a typed start finds every name that begins so, in any spelling', () => {
  assert.deepEqual(search(PEOPLE, 'ethel').map((p) => p.id), ['a', 'b'])
})
test('search: another spelling of the name is found', () => { assert.deepEqual(search(PEOPLE, 'ethered').map((p) => p.id), ['b']) })
test('search: a name that begins with the letters comes before one that only holds them', () => {
  assert.deepEqual(search(PEOPLE, 'noth').map((p) => p.id), ['a', 'd'])
  assert.deepEqual(search([PEOPLE[3], PEOPLE[0]], 'beo').map((p) => p.id), ['d'])
})
test('search: the role is searched too, after the names', () => { assert.deepEqual(search(PEOPLE, 'danish').map((p) => p.id), ['c']) })
test('search: nothing typed gives everybody, in the order given', () => { assert.equal(search(PEOPLE, '').length, 4) })
test('search: no more than the number asked for', () => { assert.equal(search(PEOPLE, '', 2).length, 2) })

test('calendar: a day number turns back into its date', () => {
  for (const d of ['0849-01-01', '0871-04-15', '0876-02-29', '0878-03-23', '0899-10-26']) assert.equal(isoOf(dayNo(d)), d)
})
test('calendar: Easter Day 878 is a Sunday', () => { assert.equal(weekday('0878-03-23'), 'Sunday') })
test('calendar: days are added across a month', () => { assert.equal(addDays('0878-05-04', 37), '0878-06-10') })
test('calendar: every fourth year has a 29 February', () => { assert.equal(addDays('0876-02-28', 1), '0876-02-29'); assert.equal(addDays('0877-02-28', 1), '0877-03-01') })
test('calendar: a day in words', () => { assert.equal(words('0878-05-06'), '6 May 878') })

test('share: a small count is said as so many in so many, in lowest terms', () => { assert.equal(share(32, 56), '4 in 7') })
test('share: all of them', () => { assert.equal(share(56, 56), 'all') })
test('share: a count out of many is said in hundredths', () => { assert.equal(share(280, 992), 'about 28 in 100') })
test('share: lowest terms come first when they are small', () => { assert.equal(share(62, 992), '1 in 16') })
test('share: a very small share is not rounded to nothing', () => { assert.equal(share(1, 992), 'under 1 in 100') })

const DAYS = {
  chains: [{ id: 'c878', title: 'x', total: 56, first: '0878-03-23', last: '0878-07-05', days: { '0878-05-06': [['base', 'athelney', 'egbert', 32], ['at', 'egbert', null, 8]] } }],
  segments: [{ a: '0868-01-01', b: '0868-12-31', has: ['nottingham'], prev: 'x', next: 'y', guess: { rule: 'that year', id: 'nottingham' } },
    { a: '0869-01-01', b: '0870-12-31', has: [], prev: 'nottingham', next: 'reading', guess: { rule: 'nearest', id: 'nottingham', days_off: 1 } },
    { a: '0878-01-01', b: '0878-12-31', has: ['act'], prev: 'p', next: 'n', guess: { rule: 'that year', id: 'act' } }]
}
test('dayInfo: inside a run of tied records the shares of that day are given', () => {
  const i = dayInfo(DAYS, '0878-05-06')
  assert.equal(i.chain.id, 'c878'); assert.deepEqual(i.states[0], { kind: 'base', a: 'athelney', b: 'egbert', n: 32, total: 56 })
})
test('dayInfo: the stretch of days is given as well, for records dated only to the year', () => { assert.deepEqual(dayInfo(DAYS, '0878-05-06').seg.has, ['act']) })
test('dayInfo: outside a run there are no shares, only the stretch', () => {
  const i = dayInfo(DAYS, '0869-06-01'); assert.equal(i.chain, null); assert.equal(i.seg.prev, 'nottingham')
})
test('dayInfo: a day before the first stretch or after the last has neither', () => { assert.equal(dayInfo(DAYS, '0840-01-01').seg, null) })

test('tightest: the record with the shortest span that holds the day', () => {
  const recs = [{ id: 'wide', lo: '0865-01-01', hi: '0871-04-30' }, { id: 'year', lo: '0868-01-01', hi: '0868-12-31' }]
  assert.equal(tightest(recs, '0868-06-01').id, 'year'); assert.equal(tightest(recs, '0866-06-01').id, 'wide'); assert.equal(tightest(recs, '0880-01-01'), null)
})

test('csv: a comma or a quotation mark in a cell is kept safe', () => {
  assert.equal(toCsv([['a', 'b'], ['x, y', 'he said "no"']]), 'a,b\r\n"x, y","he said ""no"""\r\n')
})

import { easter, churchDay, parseDay, guessKind, spanDays } from '../../site/public/daylogic.mjs'
test('easter: by the rule of the old calendar, 23 March in 878 and 15 April in 871', () => {
  assert.equal(easter(878), '0878-03-23'); assert.equal(easter(871), '0871-04-15')
})
test('churchDay: Easter Day is named', () => { assert.equal(churchDay('0878-03-23'), 'Easter Day') })
test('churchDay: a day of the seventh week after Easter is said so', () => { assert.equal(churchDay('0878-05-06'), 'seventh week after Easter') })
test('churchDay: the week of Easter itself is Easter week', () => { assert.equal(churchDay('0878-03-25'), 'Easter week') })
test('churchDay: a day far from Easter has no name here', () => { assert.equal(churchDay('0878-01-10'), ''); assert.equal(churchDay('0878-09-10'), '') })
test('parseDay: a day typed in words', () => { assert.equal(parseDay('6 May 878'), '0878-05-06'); assert.equal(parseDay('6 may 878'), '0878-05-06') })
test('parseDay: a day typed in figures', () => { assert.equal(parseDay('878-05-06'), '0878-05-06'); assert.equal(parseDay('0878-5-6'), '0878-05-06') })
test('parseDay: a year alone is its first day, a month and year the first of the month', () => {
  assert.equal(parseDay('878'), '0878-01-01'); assert.equal(parseDay('May 878'), '0878-05-01')
})
test('parseDay: a short month name is understood', () => { assert.equal(parseDay('22 Mar 871'), '0871-03-22') })
test('parseDay: a day that does not exist is refused', () => { assert.equal(parseDay('31 February 878'), null); assert.equal(parseDay('the other day'), null) })
test('guessKind: the words the measured error is filed under', () => {
  assert.equal(guessKind('that year', 0), 'a record of the same year')
  assert.equal(guessKind('court', 0), 'a charter of that year, court assumed')
  assert.equal(guessKind('nearest', 20), 'the nearest record, within a month')
  assert.equal(guessKind('nearest', 200), 'the nearest record, within a year')
  assert.equal(guessKind('nearest', 900), 'the nearest record, more than a year away')
})
test('spanDays: the number of days from the earliest to the latest, both counted', () => { assert.equal(spanDays({ lo: '0878-05-04', hi: '0878-05-10' }), 7) })

import { sameDay } from '../../site/public/daylogic.mjs'
const RECS = [{ id: 'iglea' }, { id: 'edington', least: 1, most: 1 }, { id: 'chippenham', least: 0, most: 0 }, { id: 'aller', least: 35, most: 35 }]
test('sameDay: two records the texts put on one day are not counted twice', () => {
  const out = sameDay([{ kind: 'base', a: 'athelney', b: 'egbert', n: 32 }, { kind: 'at', a: 'edington', n: 8 }, { kind: 'at', a: 'chippenham', n: 8 }], RECS)
  assert.deepEqual(out, [{ kind: 'base', a: 'athelney', b: 'egbert', n: 32 }, { kind: 'at', a: 'edington', n: 8, then: 'chippenham' }])
})
test('sameDay: the days he stayed on at the second place are still counted for it', () => {
  const out = sameDay([{ kind: 'at', a: 'chippenham', n: 40 }, { kind: 'at', a: 'edington', n: 8 }], RECS)
  assert.deepEqual(out, [{ kind: 'at', a: 'chippenham', n: 32 }, { kind: 'at', a: 'edington', n: 8, then: 'chippenham' }])
})
test('sameDay: records a night or more apart are left as they are', () => {
  const states = [{ kind: 'at', a: 'iglea', n: 8 }, { kind: 'at', a: 'edington', n: 8 }]
  assert.deepEqual(sameDay(states, RECS), states)
})

// ---- William's years: the same reckoning must hold after the year 1000 (each day below was worked out by hand, by the old calendar) ----
test('calendar: the battle of 14 October 1066 was fought on a Saturday', () => { assert.equal(weekday('1066-10-14'), 'Saturday') })
test('calendar: Christmas Day 1066 is a Monday and 9 September 1087 a Thursday', () => { assert.equal(weekday('1066-12-25'), 'Monday'); assert.equal(weekday('1087-09-09'), 'Thursday') })
test('calendar: a day of a year of four figures turns back into its date, and is said in words with the whole year', () => {
  for (const d of ['1066-01-01', '1066-10-14', '1068-02-29', '1087-09-09', '1087-09-30']) assert.equal(isoOf(dayNo(d)), d)
  assert.equal(words('1066-10-14'), '14 October 1066'); assert.equal(addDays('1066-09-28', 16), '1066-10-14')
})
test('easter: 16 April in 1066, 8 April in 1067 and 28 March in 1087', () => {
  assert.equal(easter(1066), '1066-04-16'); assert.equal(easter(1067), '1067-04-08'); assert.equal(easter(1087), '1087-03-28')
  for (const y of [1066, 1067, 1087]) assert.equal(weekday(easter(y)), 'Sunday')
})
// The table was made apart from the formula: the full moon of each golden number, then the Sunday after it.
test('easter: every year of William\'s trail, 1066 to 1087, falls where the table of golden numbers puts it', () => {
  const table = ['04-16', '04-08', '03-23', '04-12', '04-04', '04-24', '04-08', '03-31', '04-20', '04-05', '03-27', '04-16', '04-08', '03-24', '04-12', '04-04', '04-24', '04-09', '03-31', '04-20', '04-05', '03-28']
  table.forEach((md, i) => assert.equal(easter(1066 + i), `${1066 + i}-${md}`))
})
test('parseDay: a year of four figures typed in words', () => {
  assert.equal(parseDay('14 October 1066'), '1066-10-14'); assert.equal(parseDay('October 1066'), '1066-10-01'); assert.equal(parseDay('1066'), '1066-01-01')
  assert.equal(parseDay('1066-10-14'), '1066-10-14'); assert.equal(parseDay(words('1087-09-09')), '1087-09-09')
})
test('churchDay: Easter week is the six days after Easter Day; the second week begins on the seventh', () => {
  assert.equal(churchDay('1067-04-08'), 'Easter Day'); assert.equal(churchDay('1067-04-09'), 'Easter week'); assert.equal(churchDay('1067-04-14'), 'Easter week')
  assert.equal(churchDay('1067-04-15'), 'second week after Easter'); assert.equal(churchDay('1067-04-07'), '')
})
test('churchDay: the eighth week after Easter is the last that is named', () => { assert.equal(churchDay('1067-06-02'), 'eighth week after Easter'); assert.equal(churchDay('1067-06-03'), '') })
test('guessKind: a month is 31 days and a year 366, the last day of each counted in', () => {
  assert.equal(guessKind('nearest', 31), 'the nearest record, within a month'); assert.equal(guessKind('nearest', 32), 'the nearest record, within a year')
  assert.equal(guessKind('nearest', 366), 'the nearest record, within a year'); assert.equal(guessKind('nearest', 367), 'the nearest record, more than a year away')
})
test('search: a name that holds the letters comes before a role that holds them', () => {
  const some = [{ id: 'role', name: 'Odo', also: [], role: 'earl of Kent' }, { id: 'held', name: 'Lanfranc of Kent', also: [], role: 'archbishop' }, { id: 'begins', name: 'Entwine', also: [], role: 'monk' }]
  assert.deepEqual(search(some, 'ent').map((p) => p.id), ['begins', 'held', 'role'])
})
test('dayInfo: the first and the last day of a run of tied records belong to it, the days on either side do not', () => {
  assert.equal(dayInfo(DAYS, '0878-03-23').chain.id, 'c878'); assert.equal(dayInfo(DAYS, '0878-07-05').chain.id, 'c878')
  assert.equal(dayInfo(DAYS, '0878-03-22').chain, null); assert.equal(dayInfo(DAYS, '0878-07-06').chain, null)
})
test('dayInfo: the first and the last day of a stretch belong to it, and the next day to the next stretch', () => {
  assert.deepEqual(dayInfo(DAYS, '0868-01-01').seg.has, ['nottingham']); assert.deepEqual(dayInfo(DAYS, '0868-12-31').seg.has, ['nottingham'])
  assert.equal(dayInfo(DAYS, '0869-01-01').seg.prev, 'nottingham'); assert.equal(dayInfo(DAYS, '0870-12-31').seg.next, 'reading'); assert.equal(dayInfo(DAYS, '0871-01-01').seg, null)
})

// ---- which trail the day view shows, the day and the people it opens with, and what its address says ----
import { askedTrail, pickTrail, otherTrail, trailNote, present, dayRange, clampDay, opening, readDayHash, dayHash, dayExamples } from '../../site/public/daylogic.mjs'
import { readFileSync } from 'node:fs'
const TRAILS = [{ id: 'hopkins-1645', person: 'Matthew Hopkins', file: 'trail.json' }, { id: 'alfred', person: 'Alfred the Great', file: 'trail-alfred.json' }, { id: 'william', person: 'William the Conqueror', file: 'trail-william.json' }]
const ALFRED = { born: '0849-01-01', died: '0899-10-26' }                                                      // his file gives no first or last day and no opening
const WILLIAM = { first: '1066-01-01', last: '1087-09-30', born: '1066-01-01', died: '1087-09-09', start: { day: '1066-09-28', who: ['william'] } }
const inAlfred = (id) => ['alfred', 'danish-army', 'guthrum'].includes(id), inWilliam = (id) => ['william', 'matilda', 'odo', 'lanfranc', 'harold'].includes(id)

test('trail: the address names the trail to show', () => {
  assert.equal(askedTrail('#trail=william&day=1066-10-14&who=william'), 'william'); assert.equal(askedTrail('#day=0878-05-06'), null); assert.equal(askedTrail(''), null)
})
test('trail: the one asked for is opened; Alfred\'s when none is asked for, or one that is not in the list', () => {
  assert.equal(pickTrail(TRAILS, 'william').file, 'trail-william.json'); assert.equal(pickTrail(TRAILS, 'alfred').file, 'trail-alfred.json')
  assert.equal(pickTrail(TRAILS, null).id, 'alfred'); assert.equal(pickTrail(TRAILS, 'bogus').id, 'alfred')
})
test('trail: an address that comes to name another trail means the page must be loaded again', () => {
  assert.equal(otherTrail('#trail=william&day=1066-10-14&who=william', 'alfred'), true); assert.equal(otherTrail('#trail=alfred&day=0878-05-06', 'william'), true)
  assert.equal(otherTrail('#trail=bogus', 'alfred'), true)
})
test('trail: an address that names the trail on screen, or none, keeps the page', () => {
  assert.equal(otherTrail('#trail=alfred&day=0871-03-22', 'alfred'), false); assert.equal(otherTrail('#day=1066-10-14', 'william'), false); assert.equal(otherTrail('', 'william'), false)
})
test('trail: the reader is told when the trail on screen is not the one the address asked for', () => {
  assert.equal(trailNote(TRAILS, 'hopkins-1645', 'alfred', 'Alfred'), 'The trail of Matthew Hopkins has no day view. This is the day view of Alfred.')
  assert.equal(trailNote(TRAILS, 'bogus', 'alfred', 'Alfred'), 'The address asks for a trail named “bogus”. No trail of that name is here, so this is the day view of Alfred.')
})
test('trail: a study that is part of a life opens the day view of that life, and nothing is said', () => {
  const T2 = [{ id: 'hopkins-1645', person: 'Matthew Hopkins', file: 'trail.json', part_of: 'hopkins' }, { id: 'hopkins', person: 'Matthew Hopkins', file: 'trail-hopkins.json' }, ...TRAILS.slice(1)]
  assert.equal(pickTrail(T2, 'hopkins-1645').id, 'hopkins'); assert.equal(trailNote(T2, 'hopkins-1645', 'hopkins', 'Hopkins'), '')
})
test('stops: who was there is read from the index of people, by the stop named or else by the same days and place', () => {
  const s = { id: 'a', lo: '1066-10-14', hi: '1066-10-14', c: [0.48, 50.91] }, P = [{ id: 'w', name: 'William', seen: [{ stop: 'a' }] }, { id: 'odo', name: 'Odo', seen: [{ stop: 'a', what: 'fought beside him' }, { stop: 'a', what: 'again' }] }, { id: 'h', name: 'Harold', seen: [{ lo: '1066-10-13', hi: '1066-10-15', c: [0.49, 50.92], what: 'was killed' }] },
    { id: 'far', name: 'Far', seen: [{ lo: '1066-10-14', hi: '1066-10-14', c: [2, 49], what: 'x' }] }, { id: 'loose', name: 'Loose', seen: [{ lo: '1060-01-01', hi: '1070-01-01', c: [0.48, 50.91], what: 'x' }] }, { id: 'b', name: 'B', seen: [{ stop: 'b', lo: '1066-10-14', hi: '1066-10-14', c: [0.48, 50.91], what: 'x' }] }]
  assert.deepEqual(present(s, P, 'w').map((x) => [x.id, x.what]), [['odo', 'fought beside him'], ['h', 'was killed']])
})
test('trail: nothing is said when the trail asked for is the one on screen, or none was asked for', () => {
  assert.equal(trailNote(TRAILS, 'william', 'william', 'William'), ''); assert.equal(trailNote(TRAILS, null, 'alfred', 'Alfred'), '')
})

test('days: a trail runs from its first day to its last', () => { assert.deepEqual(dayRange(WILLIAM), ['1066-01-01', '1087-09-30']) })
test('days: where the file gives no limits the trail runs from the birth to the death, and not a day past it', () => { assert.deepEqual(dayRange(ALFRED), ['0849-01-01', '0899-10-26']) })
test('days: a day outside the trail is brought to its nearest end, a day inside is kept', () => {
  const r = dayRange(WILLIAM)
  assert.equal(clampDay('0878-05-06', r), '1066-01-01'); assert.equal(clampDay('1100-01-01', r), '1087-09-30'); assert.equal(clampDay('1066-10-14', r), '1066-10-14')
  assert.equal(clampDay('1066-01-01', r), '1066-01-01'); assert.equal(clampDay('1087-09-30', r), '1087-09-30'); assert.equal(clampDay('0899-11-15', dayRange(ALFRED)), '0899-10-26')
})

test('opening: a trail opens on its own day with its own people', () => { assert.deepEqual(opening(WILLIAM, 'william', inWilliam), { day: '1066-09-28', who: ['william'] }) })
test('opening: Alfred\'s file names no opening and keeps the day and the company first made for him', () => {
  assert.deepEqual(opening(ALFRED, 'alfred', inAlfred), { day: '0878-05-06', who: ['alfred', 'danish-army'] })
})
test('opening: another person\'s file that names no opening does not open on Alfred\'s day, nor with people it does not hold', () => {
  assert.deepEqual(opening({ ...WILLIAM, start: undefined }, 'william', inWilliam), { day: '1066-01-01', who: ['william'] })
})
test('opening: a person the file does not hold is left out, and the lead is shown when nobody is left', () => {
  assert.deepEqual(opening({ ...WILLIAM, start: { day: '1066-10-14', who: ['william', 'nobody', 'harold'] } }, 'william', inWilliam), { day: '1066-10-14', who: ['william', 'harold'] })
  assert.deepEqual(opening({ ...WILLIAM, start: { day: '1200-01-01', who: ['nobody'] } }, 'william', inWilliam), { day: '1087-09-30', who: ['william'] })
})

test('address: the day, the people, the band and the view are read', () => {
  assert.deepEqual(readDayHash('#trail=william&day=1066-10-14&who=william,harold&zoom=days&view=table', dayRange(WILLIAM), inWilliam), { day: '1066-10-14', who: ['william', 'harold'], zoom: 'days', view: 'table' })
})
test('address: a day typed in words is read, and a day outside the trail is brought inside it', () => {
  assert.equal(readDayHash('#day=14 October 1066', dayRange(WILLIAM), inWilliam).day, '1066-10-14'); assert.equal(readDayHash('#day=14%20October%201066', dayRange(WILLIAM), inWilliam).day, '1066-10-14')
  assert.equal(readDayHash('#trail=william&day=0878-05-06', dayRange(WILLIAM), inWilliam).day, '1066-01-01'); assert.equal(readDayHash('#day=0899-11-15', dayRange(ALFRED), inAlfred).day, '0899-10-26')
})
test('address: people the trail does not hold are left out, nobody is counted twice, and four are followed at most', () => {
  assert.deepEqual(readDayHash('#who=william,danish-army,odo,odo', dayRange(WILLIAM), inWilliam).who, ['william', 'odo'])
  assert.deepEqual(readDayHash('#who=william,matilda,odo,lanfranc,harold', dayRange(WILLIAM), inWilliam).who, ['william', 'matilda', 'odo', 'lanfranc'])
})
test('address: what it does not give, or gives badly, is left as it is on screen', () => {
  assert.deepEqual(readDayHash('#trail=william', dayRange(WILLIAM), inWilliam), {}); assert.deepEqual(readDayHash('', dayRange(WILLIAM), inWilliam), {})
  assert.deepEqual(readDayHash('#day=31 February 1066&who=alfred,guthrum&zoom=weeks&view=film', dayRange(WILLIAM), inWilliam), {})
})
test('address: the trail is written first, and what is written is read back the same', () => {
  const s = { day: '1066-10-14', who: ['william', 'harold'], zoom: 'days', view: 'story' }, h = dayHash({ trail: 'william', ...s })
  assert.equal(h, '#trail=william&day=1066-10-14&who=william,harold&zoom=days&view=story'); assert.equal(askedTrail(h), 'william'); assert.deepEqual(readDayHash(h, dayRange(WILLIAM), inWilliam), s)
})
test('address: the view of the possible finds and the place chosen in it are read and written back', () => {
  const s = { day: '1066-10-14', who: ['william'], view: 'finds', find: 'old-wall-2' }, h = dayHash({ trail: 'william', ...s })
  assert.equal(h, '#trail=william&day=1066-10-14&who=william&view=finds&find=old-wall-2'); assert.deepEqual(readDayHash(h, dayRange(WILLIAM), inWilliam), s)
  assert.deepEqual(readDayHash('#view=finds&find=<b>', dayRange(WILLIAM), inWilliam), { view: 'finds' })
})
test('address: a link to one day of a trail names the trail and the day; a link to the trail alone, or to two people, names no more', () => {
  assert.equal(dayHash({ trail: 'william', day: '1066-06-17' }), '#trail=william&day=1066-06-17'); assert.equal(dayHash({ trail: 'alfred' }), '#trail=alfred')
  assert.equal(dayHash({ trail: 'william', who: ['william', 'odo'] }), '#trail=william&who=william,odo')
})
test('trail screen: every link to the day view names the trail', () => {
  const links = readFileSync(new URL('../../site/public/trail.js', import.meta.url), 'utf8').match(/day\.html[^"]*/g)
  assert.ok(links.length >= 3)
  for (const l of links) assert.match(l, /^day\.html\$\{esc\(dayHash\(\{ trail: (T\.id|lifeOf\(st\.who\))/)
})
test('day view: an address that comes to name another trail is acted on', () => {
  const src = readFileSync(new URL('../../site/public/day.js', import.meta.url), 'utf8')
  assert.ok(/addEventListener\('hashchange', async \(\) => \{ if \(otherTrail\(location\.hash, T\.id\)\) return location\.reload\(\)/.test(src), 'day.js does not load the page again when the address names another trail')
})

test('date box: the examples are days of the trail on screen', () => {
  assert.equal(dayExamples('0878-05-06'), '6 May 878, May 878, 878 or 878-05-06'); assert.equal(dayExamples('1066-09-28'), '28 September 1066, September 1066, 1066 or 1066-09-28')
})
test('date box: every example can be typed and falls inside the trail', () => {
  for (const [start, D] of [['1066-09-28', WILLIAM], ['0878-05-06', ALFRED]]) for (const typed of dayExamples(start).split(/, | or /)) { const d = parseDay(typed)
    assert.ok(d, typed); assert.equal(clampDay(d, dayRange(D)), d, typed) }
})

// ---- the labels of the markers on the map ----
import { placeLabels } from '../../site/public/daylogic.mjs'
const LAB = { r: 13, w: 120, h: 40 }
test('labels: the label of a marker alone goes to the east of it', () => { assert.deepEqual(placeLabels([{ x: 100, y: 100, ...LAB, own: true }]), ['e']); assert.deepEqual(placeLabels([{ x: 100, y: 100, ...LAB }]), ['e']) })
test('labels: a label keeps off a neighbouring marker', () => { assert.deepEqual(placeLabels([{ x: 100, y: 100, ...LAB, own: true }, { x: 150, y: 100, r: 13 }]), ['s', null]) })
test('labels: a label goes to a free side sooner than touch a marker, however little', () => { assert.deepEqual(placeLabels([{ x: 100, y: 100, ...LAB, own: true }, { x: 249, y: 142, r: 13 }]), ['s', null]) })
test('labels: two labels at one point take different sides', () => { assert.deepEqual(placeLabels([{ x: 100, y: 100, ...LAB, own: true }, { x: 100, y: 100, ...LAB, own: true }]), ['e', 'w']) })
test('labels: the label of the place he is at on the day is placed first, whatever the order given', () => {
  assert.deepEqual(placeLabels([{ x: 100, y: 100, ...LAB }, { x: 100, y: 100, ...LAB, own: true }]), ['w', 'e'])
})
// Markers with no label on three sides of the point, so that only the east is free.
const HEMMED = [{ x: 100, y: 140, r: 13 }, { x: 40, y: 105, r: 13 }, { x: 100, y: 60, r: 13 }]
test('labels: a neighbour\'s label that would lie over the label of the day\'s own place is left out', () => {
  assert.deepEqual(placeLabels([{ x: 100, y: 100, ...LAB }, { x: 104, y: 100, ...LAB, own: true }, ...HEMMED]).slice(0, 2), [null, 'e'])
})
test('labels: the label of the day\'s own place is never left out', () => {
  const out = placeLabels([{ x: 100, y: 100, ...LAB, own: true }, { x: 104, y: 100, ...LAB, own: true }, { x: 170, y: 100, r: 13 }, ...HEMMED])
  assert.ok(out[0]); assert.ok(out[1])
})
test('labels: a neighbour\'s label goes to a side that is free before it is left out, and is left out sooner than laid over a marker', () => {
  assert.deepEqual(placeLabels([{ x: 100, y: 100, ...LAB }, ...HEMMED]), ['e', null, null, null])
  assert.deepEqual(placeLabels([{ x: 100, y: 100, ...LAB }, ...HEMMED, { x: 150, y: 100, r: 13 }]), [null, null, null, null, null])
})
test('labels: of two neighbours that want the same room, the one nearer in time keeps it', () => {
  assert.deepEqual(placeLabels([{ x: 100, y: 100, ...LAB, rank: 5 }, { x: 100, y: 100, ...LAB, rank: 1 }, ...HEMMED]).slice(0, 2), [null, 'e'])
})
test('labels: a box that lies over the map is kept clear by a neighbour\'s label', () => {
  assert.deepEqual(placeLabels([{ x: 180, y: 105, r: 0, fixed: [110, 22] }, { x: 100, y: 100, ...LAB }]), [null, 's'])
})
// The label of a way (so many calendars have him on the road) belongs to the middle of the way: it stands on that point when nothing is there.
const WAY = { r: 13, w: 110, h: 22, own: true, mid: true }
test('labels: the label of a way stands on the middle of the way when nothing is there', () => { assert.deepEqual(placeLabels([{ x: 100, y: 100, ...WAY }]), ['c']) })
test('labels: the label of a way goes beside its point sooner than lie over the number of a marker', () => {
  assert.deepEqual(placeLabels([{ x: 100, y: 100, ...WAY }, { x: 110, y: 100, r: 13 }]), ['s', null])
})
test('labels: a way has no number of its own, so the label of a place is not kept off its point; the label of the way then finds its room', () => {
  assert.deepEqual(placeLabels([{ x: 150, y: 100, ...WAY, rank: 1 }, { x: 100, y: 100, ...LAB, own: true }]), ['n', 'e'])
})
test('labels: a neighbour\'s label is kept off the label of a way', () => { assert.deepEqual(placeLabels([{ x: 180, y: 105, ...WAY }, { x: 100, y: 100, ...LAB }]), ['c', 's']) })
test('labels: a label does not go under the card that lies over the map, not even the label of the day\'s own place while another side is free', () => {
  const card = { x: 400, y: 300, r: 0, fixed: [356, 600] }
  assert.deepEqual(placeLabels([{ x: 150, y: 100, ...LAB, own: true }, { x: 150, y: 300, ...LAB }, card]), ['s', 's', null])
  assert.deepEqual(placeLabels([{ x: 150, y: 100, ...LAB, own: true }, { x: 150, y: 300, ...LAB }]), ['e', 'e'])
})
test('labels: the ring around the day\'s own place pushes a neighbour\'s label away, but a label over the ring alone is not left out', () => {
  const own = { x: 100, y: 100, r: 43, w: 120, h: 40, own: true }, near = { x: 40, y: 100, ...LAB }
  assert.deepEqual(placeLabels([own, near]), ['e', 'w']); assert.deepEqual(placeLabels([own, near, { x: -40, y: 100, r: 13 }]), ['e', 's', null])
})

// ---- sea miles on the trail screen ----
import { seaMiles } from '../../site/public/daylogic.mjs'
test('sea miles: one decimal, so that 62.5 is not 63 in one sentence and 62 in the next', () => {
  assert.equal(seaMiles(62.5), '62.5'); assert.equal(seaMiles(61.14), '61.1'); assert.equal(seaMiles(66), '66.0'); assert.equal(seaMiles('97.1'), '97.1')
})
test('trail screen: sea miles are never rounded to a whole number', () => {
  const src = readFileSync(new URL('../../site/public/trail.js', import.meta.url), 'utf8')
  assert.doesNotMatch(src, /Math\.round\(\w+\.nm\)/); assert.equal(src.match(/sea miles/g).length, src.match(/\$\{seaMiles\(\w+\.nm\)\} sea miles|'\{n\} sea miles', \{ n: amount\(\w+\.nm\) \}/g)?.length)
})

test('the error of a guess is that of its own years, when the years were measured apart', async () => {
  const { errorFor } = await import('../../site/public/daylogic.mjs')
  const by = [{ rule: 'near', to: '1483-04-30', median: 49 }, { rule: 'near', from: '1483-05-01', median: 0 }, { rule: 'far', median: 80 }]
  assert.equal(errorFor(by, 'near', '1471-03-13').median, 49)
  assert.equal(errorFor(by, 'near', '1484-05-07').median, 0)
  assert.equal(errorFor(by, 'far', '1471-03-13').median, 80)
  assert.equal(errorFor(by, 'none', '1471-03-13'), undefined)
})
test('trail screen: a life with no passage by sea opens too (Hopkins fell back to the old map)', () => {
  const src = readFileSync(new URL('../../site/public/trail.js', import.meta.url), 'utf8')
  assert.ok(src.includes('T.crossings && T.sea ?'), 'the list of crossings reads T.sea, which is empty for a life without a passage')
})

test('a day that no source gives is not called recorded, neither on the card nor on the line of time', async () => {
  const { dayTag } = await import('../../site/public/daylogic.mjs')
  assert.equal(dayTag([{ how: 'text' }]), null); assert.equal(dayTag([{ how: 'guess' }, { how: 'text' }]), null); assert.equal(dayTag([]), null)
  assert.equal(dayTag([{ how: 'guess' }]), 'Day estimated'); assert.equal(dayTag([{ set: 'later' }]), 'Day from later books'); assert.equal(dayTag([{ how: 'open' }]), 'Day not in the words')
  const src = readFileSync(new URL('../../site/public/day.js', import.meta.url), 'utf8'); assert.equal(src.split('dayTag(').length - 1, 3)
  const T = JSON.parse(readFileSync(new URL('../../site/public/trail-malikambar.json', import.meta.url), 'utf8')), s = T.stops.find((x) => x.id === 'bhatvadi')
  assert.equal(dayTag([s]), 'Day estimated'); for (const p of T.people) for (const x of p.seen) if (x.stop === 'bhatvadi') assert.equal(dayTag([x]), 'Day estimated', p.id)
})
